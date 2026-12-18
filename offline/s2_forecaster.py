#!/usr/bin/env python3
"""Step 2 - per-VM forecaster of the next-hour peak CPU (median and 90% quantile).

Input : data/azure2019/azure2019_clean.npz (step 1)
Output: data/azure2019/forecasts.npz                       forecasts for the calibration and test periods
        results/offline_check/02_forecaster/report.md      accuracy against naive baselines (also .json)
        results/offline_check/02_forecaster/model_q50.txt, model_q90.txt, feature_importance.csv, examples.png

Target   y = peak of the 5-minute max-CPU readings of the VM over one clock hour (window W = 12 readings), in %.
Forecast made at the start of the hour from readings up to the end of the previous hour only.
Model    one global LightGBM model per quantile (0.5 and 0.9) for all VMs; y_hat = q50 and
         sigma_hat = max(q90 - q50, floor), as defined in Section 3 of the manuscript.
Split    days 1..train (the last --valid-days for early stopping), the next --cal-days for calibration,
         the remaining whole days for test. Defaults reproduce the plan: 14 / 7 / 9 days.
"""
import argparse

import numpy as np
import pandas as pd

from common import DATA, HOURS_PER_DAY, hourly, log, out_dir, save_json, try_matplotlib

FEATURES = ["last_max", "last_mean", "last_std", "max_3h", "max_24h", "mean_24h", "lag_24", "lag_23",
            "lag_168", "lag_167", "trend", "hour_of_day", "day_of_week", "cores", "mem", "category"]
CATEGORICAL = ["hour_of_day", "day_of_week", "category"]


def lag(a, k):
    out = np.full_like(a, np.nan)
    if k < a.shape[1]:
        out[:, k:] = a[:, :-k]
    return out


def rolling(a, w, fn):
    """fn over the previous w hours (h-w .. h-1) for every hour h."""
    n, h = a.shape
    p = np.concatenate([np.full((n, w), np.nan, a.dtype), a], axis=1)
    sw = np.lib.stride_tricks.sliding_window_view(p, w, axis=1)[:, :h]
    return fn(sw, axis=2).astype(np.float32)


def build_features(c):
    pmax, pavg = c["pct_max"], c["pct_avg"]
    hmax, hmean, hstd = hourly(pmax, "max"), hourly(pavg, "mean"), hourly(pavg, "std")
    n, h = hmax.shape
    complete = hourly(np.isfinite(pmax).astype(np.float32), "mean") == 1.0
    y = np.where(complete, hmax, np.nan).astype(np.float32)
    hours = np.broadcast_to(np.arange(h), (n, h))
    cat_code = pd.factorize(c["cat"])[0].astype(np.float32)
    f = {
        "last_max": lag(hmax, 1), "last_mean": lag(hmean, 1), "last_std": lag(hstd, 1),
        "max_3h": rolling(hmax, 3, np.nanmax), "max_24h": rolling(hmax, 24, np.nanmax),
        "mean_24h": rolling(hmean, 24, np.nanmean),
        "lag_24": lag(hmax, 24), "lag_23": lag(hmax, 23), "lag_168": lag(hmax, 168), "lag_167": lag(hmax, 167),
        "trend": lag(hmean, 1) - lag(hmean, 2),
        "hour_of_day": (hours % 24).astype(np.float32), "day_of_week": ((hours // 24) % 7).astype(np.float32),
        "cores": np.broadcast_to(c["cores"][:, None], (n, h)).astype(np.float32),
        "mem": np.broadcast_to(c["mem"][:, None], (n, h)).astype(np.float32),
        "category": np.broadcast_to(cat_code[:, None], (n, h)),
    }
    x = np.stack([f[k] for k in FEATURES], axis=2).astype(np.float32)   # (N, H, F)
    return x, y


def metrics(y, q50, q90, naive_last, naive_day, cores):
    m = np.isfinite(y) & np.isfinite(naive_last) & np.isfinite(naive_day)
    y, q50, q90, nl, nd, w = y[m], q50[m], q90[m], naive_last[m], naive_day[m], cores[m]
    pin = lambda q, t: float(np.mean(np.maximum(t * (y - q), (t - 1) * (y - q))))
    return {
        "rows": int(m.sum()),
        "mae_pct": {"lightgbm_q50": float(np.mean(np.abs(y - q50))), "naive_last_hour_peak": float(np.mean(np.abs(y - nl))),
                    "naive_same_hour_yesterday": float(np.mean(np.abs(y - nd)))},
        "mae_cores_weighted": {"lightgbm_q50": float(np.mean(np.abs(y - q50) * w / 100)),
                               "naive_last_hour_peak": float(np.mean(np.abs(y - nl) * w / 100)),
                               "naive_same_hour_yesterday": float(np.mean(np.abs(y - nd) * w / 100))},
        "pinball_q50": pin(q50, 0.5), "pinball_q90": pin(q90, 0.9),
        "coverage_q90": float(np.mean(y <= q90)),
        "mean_interval_width_pct": float(np.mean(q90 - q50)),
    }


def main():
    ap = argparse.ArgumentParser(description="Step 2: next-hour peak CPU forecaster")
    ap.add_argument("--train-days", type=int, default=14)
    ap.add_argument("--valid-days", type=int, default=2)
    ap.add_argument("--cal-days", type=int, default=7)
    ap.add_argument("--floor", type=float, default=0.5, help="lower bound on sigma_hat, CPU percentage points")
    ap.add_argument("--max-train-rows", type=int, default=3_000_000)
    ap.add_argument("--threads", type=int, default=0, help="LightGBM threads (0 = all cores)")
    ap.add_argument("--seed", type=int, default=20261022)
    a = ap.parse_args()
    import lightgbm as lgb

    res = out_dir("02_forecaster")
    log("loading cleaned data")
    c = dict(np.load(DATA / "azure2019_clean.npz", allow_pickle=True))
    log("building hourly features")
    x, y = build_features(c)
    n, h, nf = x.shape
    d = HOURS_PER_DAY
    tr_end, va_start = a.train_days * d, (a.train_days - a.valid_days) * d
    ca_end = tr_end + a.cal_days * d
    te_end = h // d * d
    if te_end <= ca_end:
        raise SystemExit(f"only {h // d} days of data: not enough for {a.train_days}+{a.cal_days} days plus a test period")
    log(f"{n:,} VMs, {h} hours: train hours 24-{va_start - 1}, early-stopping {va_start}-{tr_end - 1}, "
        f"calibration {tr_end}-{ca_end - 1}, test {ca_end}-{te_end - 1}")

    def rows(h0, h1, cap=None, rng=None):
        xs, ys = x[:, h0:h1].reshape(-1, nf), y[:, h0:h1].reshape(-1)
        m = np.isfinite(ys)
        xs, ys = xs[m], ys[m]
        if cap and len(ys) > cap:
            pick = rng.choice(len(ys), cap, replace=False)
            xs, ys = xs[pick], ys[pick]
        return xs, ys

    rng = np.random.default_rng(a.seed)
    xtr, ytr = rows(24, va_start, a.max_train_rows, rng)
    xva, yva = rows(va_start, tr_end, a.max_train_rows // 4, rng)
    log(f"training rows {len(ytr):,}, early-stopping rows {len(yva):,}")
    cat_idx = [FEATURES.index(k) for k in CATEGORICAL]
    models, importance = {}, {}
    for q in (0.5, 0.9):
        params = {"objective": "quantile", "alpha": q, "learning_rate": 0.05, "num_leaves": 63,
                  "min_data_in_leaf": 500, "feature_fraction": 0.9, "bagging_fraction": 0.8, "bagging_freq": 1,
                  "lambda_l2": 1.0, "verbose": -1, "num_threads": a.threads, "seed": a.seed}
        dtr = lgb.Dataset(xtr, ytr, feature_name=FEATURES, categorical_feature=cat_idx, free_raw_data=False)
        dva = lgb.Dataset(xva, yva, reference=dtr)
        log(f"training quantile {q}")
        m = lgb.train(params, dtr, num_boost_round=2000, valid_sets=[dva],
                      callbacks=[lgb.early_stopping(50, verbose=False), lgb.log_evaluation(0)])
        log(f"  quantile {q}: {m.best_iteration} trees")
        m.save_model(str(res / f"model_q{int(q * 100)}.txt"), num_iteration=m.best_iteration)
        models[q] = m
        importance[f"gain_q{int(q * 100)}"] = m.feature_importance("gain", iteration=m.best_iteration)

    imp = pd.DataFrame(importance, index=FEATURES)
    imp = (imp / imp.sum()).sort_values("gain_q50", ascending=False)
    imp.to_csv(res / "feature_importance.csv", float_format="%.4f")

    log("forecasting the calibration and test periods")
    hrs = np.arange(tr_end, te_end)
    xe = x[:, tr_end:te_end].reshape(-1, nf)
    q50 = models[0.5].predict(xe, num_iteration=models[0.5].best_iteration).reshape(n, -1)
    q90 = models[0.9].predict(xe, num_iteration=models[0.9].best_iteration).reshape(n, -1)
    q50 = np.clip(q50, 0, 100).astype(np.float32)
    q90 = np.clip(np.maximum(q90, q50), 0, 100).astype(np.float32)
    sig = np.maximum(q90 - q50, a.floor).astype(np.float32)
    ye = y[:, tr_end:te_end]
    split = np.where(hrs < ca_end, "calibration", "test")
    np.savez_compressed(DATA / "forecasts.npz", hours=hrs, split=split, yhat=q50, q90=q90, sigma=sig, y=ye,
                        floor=a.floor, train_days=a.train_days, cal_days=a.cal_days)

    cores = np.broadcast_to(c["cores"][:, None], ye.shape)
    nl, nd = x[:, tr_end:te_end, FEATURES.index("last_max")], x[:, tr_end:te_end, FEATURES.index("lag_24")]
    rep = {"split_hours": {"train": [24, va_start - 1], "early_stopping": [va_start, tr_end - 1],
                           "calibration": [tr_end, ca_end - 1], "test": [ca_end, te_end - 1]},
           "trees": {"q50": models[0.5].best_iteration, "q90": models[0.9].best_iteration},
           "sigma_floor_pct": a.floor, "training_rows": int(len(ytr))}
    for name, sel in (("calibration", split == "calibration"), ("test", split == "test")):
        rep[name] = metrics(ye[:, sel], q50[:, sel], q90[:, sel], nl[:, sel], nd[:, sel], cores[:, sel])
    rep["sigma_at_floor_share"] = float(np.mean(sig[np.isfinite(ye)] <= a.floor + 1e-6))
    save_json(rep, res / "report.json")

    t = rep["test"]
    md = ["# Step 2 - Next-hour peak forecaster", "",
          f"Global LightGBM quantile models (q50: {rep['trees']['q50']} trees, q90: {rep['trees']['q90']} trees), "
          f"trained on {len(ytr):,} VM-hours. Test period: hours {ca_end}-{te_end - 1}.", "",
          "| Test period | MAE (CPU %) | MAE (cores) |", "|---|---|---|"]
    for k, lab in (("lightgbm_q50", "LightGBM median"), ("naive_last_hour_peak", "Naive: last hour's peak"),
                   ("naive_same_hour_yesterday", "Naive: same hour yesterday")):
        md.append(f"| {lab} | {t['mae_pct'][k]:.2f} | {t['mae_cores_weighted'][k]:.3f} |")
    md += ["", f"* 90% quantile coverage on test: {t['coverage_q90']:.1%} (nominal 90%); mean q90 - q50 width "
               f"{t['mean_interval_width_pct']:.2f} CPU points; sigma_hat at its floor for "
               f"{rep['sigma_at_floor_share']:.1%} of VM-hours.",
           f"* Pinball loss on test: q50 {t['pinball_q50']:.3f}, q90 {t['pinball_q90']:.3f}.",
           "* Top features by gain (q50): " + ", ".join(f"{k} {v:.0%}" for k, v in imp["gain_q50"].head(5).items()) + "."]
    (res / "report.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    plt = try_matplotlib()
    if plt is not None:
        te = np.flatnonzero(split == "test")[:48]
        level = np.nanmean(ye[:, te], axis=1)
        spread = np.nanstd(ye[:, te], axis=1)
        picks = [int(np.nanargmin(np.abs(level - np.nanpercentile(level, 50)))),
                 int(np.nanargmin(np.abs(level - np.nanpercentile(level, 90)))),
                 int(np.nanargmax(np.where(np.isfinite(spread), spread, -1)))]
        fig, ax = plt.subplots(1, 3, figsize=(10.5, 2.7), sharex=True)
        for k, (i, title) in enumerate(zip(picks, ["(a) Median VM", "(b) Busy VM (90th pct.)", "(c) Burstiest VM"])):
            hh = np.arange(len(te))
            ax[k].fill_between(hh, q50[i, te], q90[i, te], color="#3b6ea5", alpha=0.25, lw=0, label="q50-q90")
            ax[k].plot(hh, q50[i, te], color="#3b6ea5", lw=1, label="Forecast q50")
            ax[k].plot(hh, ye[i, te], color="black", lw=0.8, marker=".", ms=2, label="Observed peak")
            ax[k].set(title=title, xlabel="Test hour", ylabel="Peak CPU (%)" if k == 0 else None)
        ax[0].legend(frameon=False, fontsize=7)
        fig.tight_layout()
        fig.savefig(res / "examples.png", dpi=300)
        plt.close(fig)
    log(f"done: {res / 'report.md'}")


if __name__ == "__main__":
    main()
