#!/usr/bin/env python3
"""Step 3 - offline coverage check of the host-level conformal constraint (RQ1, RQ3, RQ4).

Input : data/azure2019/azure2019_clean.npz (step 1) and data/azure2019/forecasts.npz (step 2)
Output: results/offline_check/03_coverage/report.md  summary and verdicts (also summary.csv, windows.csv,
        daily.csv, alpha_trajectory.csv, coverage.png)

Design
  * Every forecast hour is one consolidation window (W = 12 five-minute readings). VMs are packed into
    host-sized groups: the VM order is random, but VMs of one subscription are kept next to each other (as
    co-tenants are placed in practice), and a new group starts when the allocated cores reach --host-cores.
  * The group peak is Y(S) = max over the 12 readings of the summed demand (Eq. 1), demand = max CPU % x cores.
  * Each method turns the forecasts into a capacity bound B(S). A group "overloads" when Y(S) > B(S): this is the
    overload event of the tightest host that the method would accept, so the observed rate is the overload
    frequency each method actually delivers. Every bound is capped at the group's allocated cores, which no
    demand can exceed (assumption A2).
  * Calibration hours give the conformal scores; test hours give the observed rates.

Methods
  point            point forecasts only, B = sum of y_hat
  q90_sum          sum of per-VM 90% quantile forecasts
  gauss            Gaussian chance constraint (Cohen et al.): B = Y_hat + z_(1-a) * Sigma_hat / 1.2816
  vm_naive         per-VM conformal bounds at level a, summed
  vm_bonf          per-VM conformal bounds at level a/k, summed (union-bound correction, Proposition 1)
  hl_static_rand   host-level conformal, calibrated on groups that ignore subscriptions (RQ3 ablation)
  hl_static        host-level conformal, Eq. (4)-(6), calibration fixed on the calibration days
  hl_rolling       host-level conformal, calibration set = scores of the last --rolling-days of windows
  hl_adaptive_*    rolling + adaptive level a_t, Eq. (9), for each step size eta
"""
import argparse
from collections import deque
from statistics import NormalDist

import numpy as np
import pandas as pd

from common import DATA, STEPS_PER_HOUR, conformal_quantile, log, out_dir, save_json, try_matplotlib

LABELS = {
    "point": "Point forecast, no margin",
    "q90_sum": "Sum of per-VM 90% quantiles",
    "gauss": "Gaussian chance constraint",
    "vm_naive": "Per-VM conformal, summed (beta = alpha)",
    "vm_bonf": "Per-VM conformal, summed (beta = alpha/k)",
    "hl_static_rand": "Host-level conformal, calibration ignores subscriptions",
    "hl_static": "Host-level conformal, static",
    "hl_rolling": "Host-level conformal, rolling",
}


def label(m):
    if m.startswith("hl_adaptive_eta"):
        return f"Host-level conformal, adaptive (eta = {m.split('eta')[1]})"
    return LABELS[m]


def partition(valid, sub, cores, budget, rng, keep_subs):
    idx = np.flatnonzero(valid)
    if keep_subs:
        rank = rng.permutation(int(sub.max()) + 1)[sub[idx]]
        order = idx[np.lexsort((rng.random(len(idx)), rank))]
    else:
        order = rng.permutation(idx)
    c = cores[order]
    gid = ((np.cumsum(c) - c) // budget).astype(np.int64)
    starts = np.flatnonzero(np.r_[True, np.diff(gid) != 0])
    return order, starts


def groups(order, starts, d, yh, sg, cores):
    y = np.add.reduceat(d[order], starts, axis=0).max(axis=1)
    yhat = np.add.reduceat(yh[order], starts)
    sig = np.sqrt(np.add.reduceat(sg[order] ** 2, starts))
    alloc = np.add.reduceat(cores[order], starts)
    k = np.diff(np.r_[starts, len(order)])
    return y, yhat, sig, alloc, k


def cq_sorted(s, a):
    """Conformal quantile from an already sorted score array."""
    if a <= 0:
        return np.inf
    r = int(np.ceil((len(s) + 1) * (1 - a)))
    return np.inf if r > len(s) else (-np.inf if r < 1 else float(s[r - 1]))


def main():
    ap = argparse.ArgumentParser(description="Step 3: offline coverage check")
    ap.add_argument("--alphas", default="0.005,0.01,0.02,0.05")
    ap.add_argument("--host-cores", type=float, default=64, help="allocated cores per host-sized group")
    ap.add_argument("--cal-reps", type=int, default=3, help="random groupings per calibration hour")
    ap.add_argument("--rolling-days", type=float, default=7)
    ap.add_argument("--etas", default="0.01,0.05,0.2", help="step sizes of the adaptive update")
    ap.add_argument("--cap-mult", type=float, default=5, help="cap a_bar = min(0.5, cap_mult * alpha)")
    ap.add_argument("--delay", type=int, default=0, help="feedback delay d in windows (0 for hourly windows)")
    ap.add_argument("--bootstrap", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=20261022)
    a = ap.parse_args()
    alphas = [float(x) for x in a.alphas.split(",")]
    etas = [float(x) for x in a.etas.split(",")]
    rng = np.random.default_rng(a.seed)
    res = out_dir("03_coverage")

    log("loading data and forecasts")
    c = np.load(DATA / "azure2019_clean.npz", allow_pickle=True)
    f = np.load(DATA / "forecasts.npz", allow_pickle=True)
    pmax, cores, sub = c["pct_max"], c["cores"].astype(np.float64), c["sub"]
    hours, split = f["hours"], f["split"]
    yhat_p, sig_p, q90_p = f["yhat"], f["sigma"], f["q90"]
    scale = cores / 100.0

    def window(i):
        h = int(hours[i])
        d = pmax[:, h * STEPS_PER_HOUR:(h + 1) * STEPS_PER_HOUR].astype(np.float64) * scale[:, None]
        valid = np.isfinite(d).all(axis=1) & np.isfinite(yhat_p[:, i])
        return d, valid, yhat_p[:, i] * scale, sig_p[:, i] * scale, q90_p[:, i] * scale

    # ---- calibration --------------------------------------------------------------------------------------
    cal = np.flatnonzero(split == "calibration")
    test = np.flatnonzero(split == "test")
    roll_n = int(round(a.rolling_days * 24))
    log(f"calibration: {len(cal)} hours x {a.cal_reps} groupings; test: {len(test)} hours")
    host_sub, host_rand, vm_scores, buffer = [], [], [], deque(maxlen=roll_n)
    for i in cal:
        d, valid, yh, sg, _ = window(i)
        yv = d.max(axis=1)
        vm_scores.append(((yv - yh) / sg)[valid])
        for r in range(a.cal_reps):
            for keep, store in ((True, host_sub), (False, host_rand)):
                order, starts = partition(valid, sub, cores, a.host_cores, rng, keep)
                y, yhat, sig, alloc, k = groups(order, starts, d, yh, sg, cores)
                s = (y - yhat) / sig
                store.append(s)
                if keep and r == 0:
                    buffer.append(s)
    host_sub, host_rand = np.concatenate(host_sub), np.concatenate(host_rand)
    vm_sorted = np.sort(np.concatenate(vm_scores))
    q_sub = {al: conformal_quantile(host_sub, al) for al in alphas}
    q_rand = {al: conformal_quantile(host_rand, al) for al in alphas}
    q_vm = {al: cq_sorted(vm_sorted, al) for al in alphas}
    z = {al: NormalDist().inv_cdf(1 - al) for al in alphas}
    log(f"host-level scores: {len(host_sub):,}; per-VM scores: {len(vm_sorted):,}")

    # ---- test -------------------------------------------------------------------------------------------
    methods = ["point", "q90_sum", "gauss", "vm_naive", "vm_bonf", "hl_static_rand", "hl_static", "hl_rolling"]
    methods += [f"hl_adaptive_eta{e:g}" for e in etas]
    state = {(al, e): al for al in alphas for e in etas}
    hist = {(al, e): [] for al in alphas for e in etas}
    pending = deque()
    rows, traj, ksizes = [], [], []
    for t, i in enumerate(test):
        d, valid, yh, sg, q90 = window(i)
        order, starts = partition(valid, sub, cores, a.host_cores, rng, True)
        y, yhat, sig, alloc, k = groups(order, starts, d, yh, sg, cores)
        ksizes.append(k)
        yho, sgo = yh[order], sg[order]
        kv = np.repeat(k, k)
        buf = np.sort(np.concatenate(buffer))
        q90_sum = np.add.reduceat(q90[order], starts)
        for al in alphas:
            qk = {kk: cq_sorted(vm_sorted, al / kk) for kk in np.unique(k)}
            qkv = np.array([qk[kk] for kk in kv])
            bounds = {
                "point": (yhat, np.nan), "q90_sum": (q90_sum, np.nan),
                "gauss": (yhat + z[al] * sig / 1.2816, z[al] / 1.2816),
                "vm_naive": (np.add.reduceat(yho + q_vm[al] * sgo, starts), q_vm[al]),
                "vm_bonf": (np.add.reduceat(yho + qkv * sgo, starts), float(np.median(qkv))),
                "hl_static_rand": (yhat + q_rand[al] * sig, q_rand[al]),
                "hl_static": (yhat + q_sub[al] * sig, q_sub[al]),
            }
            qr = cq_sorted(buf, al)
            bounds["hl_rolling"] = (yhat + qr * sig, qr)
            for e in etas:
                at = state[(al, e)]
                qa = cq_sorted(buf, at)
                bounds[f"hl_adaptive_eta{e:g}"] = (yhat + qa * sig, qa)
                traj.append((t, int(hours[i]), al, e, at, qa))
            for m, (b, q) in bounds.items():
                be = np.minimum(b, alloc)
                err = float(np.mean(y > be + 1e-9))
                rows.append((t, int(hours[i]), m, al, err, be.sum(), alloc.sum(), y.sum(), q))
                if m.startswith("hl_adaptive_eta"):
                    e = float(m.split("eta")[1])
                    hist[(al, e)].append(err)
            for e in etas:                                   # Eq. (9) with delay d
                h_ = hist[(al, e)]
                past = h_[-1 - a.delay] if len(h_) > a.delay else al
                state[(al, e)] = min(min(0.5, a.cap_mult * al), state[(al, e)] + e * (al - past))
        pending.append((y - yhat) / sig)
        while len(pending) > a.delay:
            buffer.append(pending.popleft())

    w = pd.DataFrame(rows, columns=["window", "hour", "method", "alpha", "err", "bound", "alloc", "peak", "q"])
    w["day"] = w["hour"] // 24
    w.to_csv(res / "windows.csv", index=False, float_format="%.6g")
    pd.DataFrame(traj, columns=["window", "hour", "alpha", "eta", "alpha_t", "q_hat"]).to_csv(
        res / "alpha_trajectory.csv", index=False, float_format="%.6g")
    daily = w.groupby(["method", "alpha", "day"])["err"].mean().reset_index()
    daily.to_csv(res / "daily.csv", index=False, float_format="%.6g")

    T = len(test)
    summ = []
    for (m, al), g in w.groupby(["method", "alpha"], sort=False):
        e = g["err"].to_numpy()
        boot = rng.choice(e, (a.bootstrap, len(e))).mean(axis=1)
        dd = g.groupby("day")["err"].mean()
        row = {"method": m, "label": label(m), "alpha": al, "observed_rate": e.mean(),
               "ci95_low": np.percentile(boot, 2.5), "ci95_high": np.percentile(boot, 97.5),
               "worst_day_rate": dd.max(), "rate_over_alpha": e.mean() / al,
               "capacity_saving": 1 - g["bound"].sum() / g["alloc"].sum(),
               "bound_over_peak": g["bound"].sum() / g["peak"].sum(), "mean_q": g["q"].replace([np.inf], np.nan).mean()}
        if m.startswith("hl_adaptive_eta"):
            eta = float(m.split("eta")[1])
            row["theorem2_bound"] = al + (al + (a.delay + 1) * eta) / (eta * T)
        summ.append(row)
    s = pd.DataFrame(summ)
    s.to_csv(res / "summary.csv", index=False, float_format="%.6g")
    kk = np.concatenate(ksizes)
    meta = {"test_windows": T, "groups_per_window": float(len(kk) / T), "vms_per_group_median": float(np.median(kk)),
            "vms_per_group_p10_p90": [float(np.percentile(kk, 10)), float(np.percentile(kk, 90))],
            "host_cores": a.host_cores, "calibration_scores": int(len(host_sub)), "q_host_subscription": q_sub,
            "q_host_random": q_rand, "q_per_vm": q_vm, "delay": a.delay, "rolling_windows": roll_n}
    save_json(meta, res / "settings_and_quantiles.json")

    # ---- report -----------------------------------------------------------------------------------------
    pc = lambda v: f"{100 * v:.2f}%"
    main_a = 0.01 if 0.01 in alphas else alphas[0]
    md = ["# Step 3 - Offline coverage check", "",
          f"{T} test hours, about {meta['groups_per_window']:.0f} host-sized groups per hour "
          f"(median {meta['vms_per_group_median']:.0f} VMs, {a.host_cores:g} allocated cores per group). "
          "Observed rate = share of groups whose realised peak exceeds the capacity the method would grant, "
          "i.e. the overload frequency of the tightest host each method accepts. Capacity saving is relative to "
          "reserving every VM's full allocation.", "",
          f"## All methods at alpha = {pc(main_a)}", "",
          "| Method | Observed rate | 95% CI | Worst day | Capacity saving |", "|---|---|---|---|---|"]
    for _, r in s[s.alpha == main_a].iterrows():
        md.append(f"| {r['label']} | {pc(r['observed_rate'])} | {pc(r['ci95_low'])} to {pc(r['ci95_high'])} | "
                  f"{pc(r['worst_day_rate'])} | {pc(r['capacity_saving'])} |")
    md += ["", "## Host-level conformal across risk targets", "",
           "| alpha | Static | Rolling | Adaptive (" + ", ".join(f"eta {e:g}" for e in etas) + ") | Gaussian | Per-VM summed |",
           "|---|---|---|---|---|---|"]
    for al in alphas:
        g = s[s.alpha == al].set_index("method")["observed_rate"]
        ad = " / ".join(pc(g[f"hl_adaptive_eta{e:g}"]) for e in etas)
        md.append(f"| {pc(al)} | {pc(g['hl_static'])} | {pc(g['hl_rolling'])} | {ad} | {pc(g['gauss'])} | {pc(g['vm_naive'])} |")
    md += ["", "## Readings for the research questions", ""]
    st = s[s.method == "hl_static"].set_index("alpha")
    ok = [al for al in alphas if st.loc[al, "observed_rate"] <= al]
    md.append(f"* RQ1 (validity): static host-level conformal stays at or below alpha for {len(ok)} of {len(alphas)} "
              f"targets ({', '.join(pc(x) for x in ok) or 'none'}). Theorem 1 holds only under exchangeability, "
              "so any excess here measures drift between the calibration and test days.")
    md.append("* RQ3 (correlation): conformal quantile with subscription-preserving groups vs groups that ignore "
              "subscriptions: " + "; ".join(f"alpha {pc(al)}: {q_sub[al]:.2f} vs {q_rand[al]:.2f}" for al in alphas)
              + ". Per-VM bounds summed at beta = alpha give " + ", ".join(
                  pc(s[(s.method == "vm_naive") & (s.alpha == al)]["observed_rate"].iloc[0]) for al in alphas)
              + " overload; with the alpha/k correction the saving drops to " + ", ".join(
                  pc(s[(s.method == "vm_bonf") & (s.alpha == al)]["capacity_saving"].iloc[0]) for al in alphas) + ".")
    for e in etas:
        g = s[s.method == f"hl_adaptive_eta{e:g}"].set_index("alpha")
        md.append(f"* RQ4 (drift), adaptive eta {e:g}: long-run rate " + ", ".join(
            f"{pc(g.loc[al, 'observed_rate'])} (Theorem 2 bound {pc(g.loc[al, 'theorem2_bound'])})" for al in alphas) + ".")
    md += ["", "Files: summary.csv (all methods and targets), daily.csv, windows.csv, alpha_trajectory.csv, "
               "settings_and_quantiles.json."]
    (res / "report.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    plt = try_matplotlib()
    if plt is not None:
        show = ["gauss", "vm_naive", "vm_bonf", "hl_static_rand", "hl_static", "hl_rolling", f"hl_adaptive_eta{etas[len(etas) // 2]:g}"]
        col = dict(zip(show, ["#7f7f7f", "#e1a03a", "#b07aa1", "#9c755f", "#3b6ea5", "#59a14f", "#c0504d"]))
        fig, ax = plt.subplots(1, 3, figsize=(11, 3.2))
        for m in show:
            g = s[s.method == m].sort_values("alpha")
            ax[0].plot(g.alpha * 100, g.observed_rate * 100, marker="o", ms=3, color=col[m], label=label(m))
            ax[2].plot(g.observed_rate * 100, g.capacity_saving * 100, marker="o", ms=3, color=col[m])
        lim = [min(alphas) * 100 * 0.7, max(alphas) * 100 * 1.4]
        ax[0].plot(lim, lim, "k--", lw=0.8)
        ax[0].set(xscale="log", yscale="log", xlabel="Target alpha (%)", ylabel="Observed overload rate (%)",
                  title="(a) Validity")
        from matplotlib.ticker import MaxNLocator, NullFormatter
        ax[0].set_xticks([al * 100 for al in alphas], [f"{al * 100:g}" for al in alphas])
        ax[0].xaxis.set_minor_formatter(NullFormatter())
        ax[1].xaxis.set_major_locator(MaxNLocator(integer=True))
        for m in ["gauss", "hl_static", "hl_rolling", f"hl_adaptive_eta{etas[len(etas) // 2]:g}"]:
            g = daily[(daily.method == m) & (daily.alpha == main_a)]
            ax[1].plot(g.day - g.day.min() + 1, g.err * 100, marker="o", ms=3, color=col[m])
        ax[1].axhline(main_a * 100, color="k", ls="--", lw=0.8)
        ax[1].set(xlabel="Test day", ylabel="Daily overload rate (%)", title=f"(b) Drift at alpha = {pc(main_a)}")
        ax[2].set(xscale="log", xlabel="Observed overload rate (%)", ylabel="Capacity saving (%)",
                  title="(c) Saving against delivered risk")
        fig.legend(*ax[0].get_legend_handles_labels(), loc="lower center", ncol=4, frameon=False, fontsize=7,
                   bbox_to_anchor=(0.5, -0.08))
        fig.tight_layout()
        fig.savefig(res / "coverage.png", dpi=300)
        plt.close(fig)
    log(f"done: {res / 'report.md'}")


if __name__ == "__main__":
    main()
