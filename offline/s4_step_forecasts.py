#!/usr/bin/env python3
"""Step 4 - sliding 5-minute forecasts for the simulator, and the data export it reads.

The simulator consolidates every 300 s and plans for the next W = 12 readings (one hour). At every 5-minute step t
of the calibration and test days this script forecasts, for every VM, the peak of its max-CPU readings over
t .. t+11 from readings up to t-1 only: the median (y_hat) and the 90% quantile (q90).

Input : data/azure2019/azure2019_clean.npz (step 1), data/azure2019/azure2019_sample_meta.csv
Output: data/azure2019/sim/  demand_u16.bin, yhat_u16.bin, q90_u16.bin   (VM-major uint16, CPU % x 100, 65535 = missing)
                             vms.csv, meta.json
        results/offline_check/04_step_forecaster/report.md (also report.json, feature_importance.csv)
"""
import argparse
import json

import numpy as np
import pandas as pd

from common import DATASET, DATA, log, out_dir, save_json

K, DAY = 12, 288
FEATURES = ["last_val", "last_max", "last_mean", "last_std", "max_3h", "max_24h", "mean_24h", "lag_24", "lag_23",
            "lag_168", "lag_167", "trend", "step_of_day", "day_of_week", "cores", "mem", "category"]
CATEGORICAL = ["day_of_week", "category"]
# Representative Azure 2019 VM memory (GB) for each memory bucket of the VM table: (0,2] (2,4] (4,8] (8,32] (32,64] >64
MEM_REP = {2: 1.75, 4: 3.5, 8: 7.0, 32: 16.0, 64: 56.0, 128: 112.0}
NAN16 = 65535


def roll(df, w, how):
    r = df.rolling(w, min_periods=1)
    return getattr(r, how)().shift(1)   # window ends at t-1


def features_chunk(pmax, pavg, cores, mem, cat):
    """Features (T, n, F) and target (T, n) for a chunk of VMs; time-major to use pandas rolling."""
    dm, da = pd.DataFrame(pmax.T), pd.DataFrame(pavg.T)
    y = dm[::-1].rolling(K, min_periods=K).max()[::-1].to_numpy(np.float32)       # max over t .. t+K-1, needs all K
    t_, n = y.shape
    f = {
        "last_val": dm.shift(1).to_numpy(np.float32),
        "last_max": roll(dm, K, "max").to_numpy(np.float32),
        "last_mean": roll(da, K, "mean").to_numpy(np.float32),
        "last_std": roll(da, K, "std").to_numpy(np.float32),
        "max_3h": roll(dm, 3 * K, "max").to_numpy(np.float32),
        "max_24h": roll(dm, DAY, "max").to_numpy(np.float32),
        "mean_24h": roll(da, DAY, "mean").to_numpy(np.float32),
    }
    yd = pd.DataFrame(y)
    for name, lag in (("lag_24", DAY), ("lag_23", DAY - K), ("lag_168", 7 * DAY), ("lag_167", 7 * DAY - K)):
        f[name] = yd.shift(lag).to_numpy(np.float32)
    m1 = roll(da, K, "mean")
    f["trend"] = (m1 - m1.shift(K)).to_numpy(np.float32)
    steps = np.arange(t_)[:, None]
    f["step_of_day"] = np.broadcast_to((steps % DAY).astype(np.float32), (t_, n))
    f["day_of_week"] = np.broadcast_to(((steps // DAY) % 7).astype(np.float32), (t_, n))
    f["cores"] = np.broadcast_to(cores[None, :], (t_, n)).astype(np.float32)
    f["mem"] = np.broadcast_to(mem[None, :], (t_, n)).astype(np.float32)
    f["category"] = np.broadcast_to(cat[None, :], (t_, n)).astype(np.float32)
    x = np.stack([f[k] for k in FEATURES], axis=2)
    return x, y


def to_u16(a):
    out = np.full(a.shape, NAN16, np.uint16)
    ok = np.isfinite(a)
    out[ok] = np.clip(np.rint(a[ok] * 100), 0, 10000).astype(np.uint16)
    return out


def main():
    ap = argparse.ArgumentParser(description="Step 4: sliding 5-minute forecasts and simulator data export")
    ap.add_argument("--train-days", type=int, default=14)
    ap.add_argument("--valid-days", type=int, default=2)
    ap.add_argument("--cal-days", type=int, default=7)
    ap.add_argument("--train-rows", type=int, default=3_000_000)
    ap.add_argument("--chunk", type=int, default=400, help="VMs per feature chunk (memory)")
    ap.add_argument("--learning-rate", type=float, default=0.1)
    ap.add_argument("--threads", type=int, default=0)
    ap.add_argument("--seed", type=int, default=20261022)
    a = ap.parse_args()
    import lightgbm as lgb

    res = out_dir("04_step_forecaster")
    simdir = DATA / "sim"
    simdir.mkdir(parents=True, exist_ok=True)
    c = np.load(DATA / f"{DATASET}_clean.npz", allow_pickle=True)
    pmax, pavg = c["pct_max"], c["pct_avg"]
    n, T = pmax.shape
    cores, mem_label = c["cores"].astype(np.float32), c["mem"].astype(np.float32)
    mem = np.array([MEM_REP[int(v)] for v in mem_label], np.float32) if DATASET == "azure2019" else mem_label.copy()
    cat_names, cat = np.unique(c["cat"], return_inverse=True)
    cat = cat.astype(np.float32)
    tr_end, va_start = a.train_days * DAY, (a.train_days - a.valid_days) * DAY
    first = tr_end                                  # first forecast step (start of calibration)
    S = T - first
    rng = np.random.default_rng(a.seed)
    log(f"{n:,} VMs x {T:,} steps; training steps {DAY}-{va_start - K}, early stopping {va_start}-{tr_end - K}, "
        f"forecasts for steps {first}-{T - 1}")

    # ---- training sample (stratified over VM chunks) -------------------------------------------------------
    chunks = [np.arange(s, min(n, s + a.chunk)) for s in range(0, n, a.chunk)]
    per_chunk = a.train_rows // len(chunks)
    xs, ys, xv, yv = [], [], [], []
    for ci, idx in enumerate(chunks):
        x, y = features_chunk(pmax[idx], pavg[idx], cores[idx], mem[idx], cat[idx])
        for (t0, t1, cap, X, Y) in ((DAY, va_start - K + 1, per_chunk, xs, ys), (va_start, tr_end - K + 1, per_chunk // 5, xv, yv)):
            tt = rng.integers(t0, t1, cap * 2)
            vv = rng.integers(0, len(idx), cap * 2)
            ok = np.isfinite(y[tt, vv])
            tt, vv = tt[ok][:cap], vv[ok][:cap]
            X.append(x[tt, vv]); Y.append(y[tt, vv])
        if ci % 5 == 0:
            log(f"  training sample: chunk {ci + 1}/{len(chunks)}")
    xtr, ytr, xva, yva = np.concatenate(xs), np.concatenate(ys), np.concatenate(xv), np.concatenate(yv)
    del xs, ys, xv, yv
    log(f"training rows {len(ytr):,}, early-stopping rows {len(yva):,}")
    cat_idx = [FEATURES.index(k) for k in CATEGORICAL]
    models, imp = {}, {}
    for q in (0.5, 0.9):
        params = {"objective": "quantile", "alpha": q, "learning_rate": a.learning_rate, "num_leaves": 63,
                  "min_data_in_leaf": 500, "feature_fraction": 0.9, "bagging_fraction": 0.8, "bagging_freq": 1,
                  "lambda_l2": 1.0, "verbose": -1, "num_threads": a.threads, "seed": a.seed}
        dtr = lgb.Dataset(xtr, ytr, feature_name=FEATURES, categorical_feature=cat_idx, free_raw_data=False)
        dva = lgb.Dataset(xva, yva, reference=dtr)
        m = lgb.train(params, dtr, num_boost_round=1500, valid_sets=[dva],
                      callbacks=[lgb.early_stopping(50, verbose=False), lgb.log_evaluation(0)])
        log(f"quantile {q}: {m.best_iteration} trees")
        m.save_model(str(res / f"model_q{int(q * 100)}.txt"), num_iteration=m.best_iteration)
        models[q] = m
        imp[f"gain_q{int(q * 100)}"] = m.feature_importance("gain", iteration=m.best_iteration)
    del xtr, ytr, xva, yva
    impdf = pd.DataFrame(imp, index=FEATURES)
    (impdf / impdf.sum()).sort_values("gain_q50", ascending=False).to_csv(res / "feature_importance.csv", float_format="%.4f")

    # ---- forecasts at every step of the calibration and test days -----------------------------------------
    fy = np.lib.format.open_memmap(simdir / "yhat_tmp.npy", "w+", np.float32, (n, S))
    fq = np.lib.format.open_memmap(simdir / "q90_tmp.npy", "w+", np.float32, (n, S))
    ty = np.full((n, S), np.nan, np.float32)
    naive_last, naive_day = np.full((n, S), np.nan, np.float32), np.full((n, S), np.nan, np.float32)
    for ci, idx in enumerate(chunks):
        x, y = features_chunk(pmax[idx], pavg[idx], cores[idx], mem[idx], cat[idx])
        xe = np.ascontiguousarray(x[first:].transpose(1, 0, 2)).reshape(-1, len(FEATURES))
        p50 = models[0.5].predict(xe, num_iteration=models[0.5].best_iteration).reshape(len(idx), S)
        p90 = models[0.9].predict(xe, num_iteration=models[0.9].best_iteration).reshape(len(idx), S)
        p50 = np.clip(p50, 0, 100)
        fy[idx] = p50
        fq[idx] = np.clip(np.maximum(p90, p50), 0, 100)
        ty[idx] = y[first:].T
        naive_last[idx] = x[first:, :, FEATURES.index("last_max")].T
        naive_day[idx] = x[first:, :, FEATURES.index("lag_24")].T
        log(f"  forecasts: chunk {ci + 1}/{len(chunks)}")
    fy.flush(); fq.flush()

    # ---- accuracy report ----------------------------------------------------------------------------------
    cal_s = a.cal_days * DAY
    rep = {"trees": {"q50": models[0.5].best_iteration, "q90": models[0.9].best_iteration},
           "first_forecast_step": first, "steps": S, "window_readings": K}
    for name, sl in (("calibration", slice(0, cal_s)), ("test", slice(cal_s, S))):
        yy, p5, p9, nl, nd = ty[:, sl], fy[:, sl], fq[:, sl], naive_last[:, sl], naive_day[:, sl]
        m = np.isfinite(yy) & np.isfinite(nl) & np.isfinite(nd)
        yy, p5, p9, nl, nd = yy[m], p5[m], p9[m], nl[m], nd[m]
        rep[name] = {"rows": int(m.sum()), "mae_q50": float(np.mean(np.abs(yy - p5))),
                     "mae_naive_last_hour_peak": float(np.mean(np.abs(yy - nl))),
                     "mae_naive_same_window_yesterday": float(np.mean(np.abs(yy - nd))),
                     "coverage_q90": float(np.mean(yy <= p9)), "mean_q90_minus_q50": float(np.mean(p9 - p5))}
    save_json(rep, res / "report.json")
    t = rep["test"]
    (res / "report.md").write_text("\n".join([
        "# Step 4 - Sliding 5-minute forecaster (simulator input)", "",
        f"Forecasts at every 5-minute step from step {first} (start of calibration) for the peak of the next {K} readings.",
        f"LightGBM q50: {rep['trees']['q50']} trees, q90: {rep['trees']['q90']} trees.", "",
        "| Test period | MAE (CPU %) |", "|---|---|",
        f"| LightGBM median | {t['mae_q50']:.2f} |", f"| Naive: last hour's peak | {t['mae_naive_last_hour_peak']:.2f} |",
        f"| Naive: same window yesterday | {t['mae_naive_same_window_yesterday']:.2f} |", "",
        f"90% quantile coverage on test: {t['coverage_q90']:.1%}; mean q90 - q50 width {t['mean_q90_minus_q50']:.2f} CPU points."]) + "\n",
        encoding="utf-8")

    # ---- export for the Java simulator --------------------------------------------------------------------
    log("writing simulator data")
    to_u16(pmax[:, first:]).tofile(simdir / "demand_u16.bin")
    to_u16(np.asarray(fy)).tofile(simdir / "yhat_u16.bin")
    to_u16(np.asarray(fq)).tofile(simdir / "q90_u16.bin")
    del fy, fq
    (simdir / "yhat_tmp.npy").unlink()
    (simdir / "q90_tmp.npy").unlink()
    pd.DataFrame({"vm": np.arange(n), "vmid": c["vmid"], "sub": c["sub"], "cores": cores, "mem_gb": mem,
                  "mem_bucket_gb": mem_label, "category": cat_names[cat.astype(int)]}).to_csv(simdir / "vms.csv", index=False)
    meta = {"vms": int(n), "steps": int(S), "first_step_of_trace": int(first), "step_seconds": 300, "window_readings": K,
            "calibration_steps": int(cal_s), "test_steps": int(S - cal_s), "scale": 0.01, "missing_code": NAN16,
            "layout": "uint16 little-endian, VM-major: value[vm * steps + step]",
            "demand": "5-minute max CPU % of the VM's cores", "forecasts": "median and 90% quantile of the peak over steps t..t+11"}
    (simdir / "meta.json").write_text(json.dumps(meta, indent=2))
    log(f"done: {simdir}")


if __name__ == "__main__":
    main()
