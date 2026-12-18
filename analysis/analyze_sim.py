#!/usr/bin/env python3
"""Analysis of the CR-VMC simulation campaign (results/sim/runs.csv) for Sections 6-7 of the manuscript.

Writes results/sim/analysis/:
  report.md                 all tables below, with short readings for RQ1-RQ5
  validity.csv              RQ1: observed window overload rate against the target, per method and knob (main experiment)
  matched_risk.csv          RQ2: energy and active hosts of every competitor at the risk the adaptive method delivers,
                            paired over seeds (Wilcoxon signed-rank, Holm correction, Vargha-Delaney A12)
  calibration_groups.csv    RQ3: on-policy vs random-group calibration, with and without subscription grouping
  drift.csv                 RQ4: daily overload rate of the static, rolling and adaptive variants; step-size sensitivity
  scale.csv                 RQ5: decision time against fleet size
  ram.csv, cloudsim_replay.csv   512 GB hosts, CloudSim Plus agreement
  fig_energy_risk.png, fig_drift.png, fig_alpha_trajectory.png  (600 dpi)
Usage: python analysis/analyze_sim.py [results_dir] [--experiment main]
"""
import argparse
import math
from pathlib import Path

import numpy as np
import pandas as pd

LABEL = {"hl_adaptive": "Host-level conformal, adaptive", "hl_rolling": "Host-level conformal, rolling",
         "hl_static": "Host-level conformal, static", "hl_groups_sub": "Host-level, random co-tenant groups",
         "hl_groups_rand": "Host-level, random groups (no subscriptions)", "vm_conf": "Per-VM conformal, summed",
         "gauss": "Gaussian chance constraint", "point": "Point forecast + threshold", "gamma": "Gamma-robust",
         "thr": "Static threshold (THR)", "mad": "MAD (Beloglazov-Buyya)", "lr": "Local regression (Beloglazov-Buyya)",
         "oracle": "Oracle (next window known)"}
KNOB = {"hl_adaptive": "alpha", "hl_rolling": "alpha", "hl_static": "alpha", "hl_groups_sub": "alpha", "hl_groups_rand": "alpha",
        "vm_conf": "alpha", "gauss": "alpha", "point": "theta", "gamma": "Gamma", "thr": "theta", "mad": "s", "lr": "s", "oracle": "-"}
RISK_FLOOR = 1e-5


# ------------------------------------------------------------------------------------------- statistics
def wilcoxon(d):
    """Two-sided Wilcoxon signed-rank test on paired differences d (scipy if present, else normal approximation)."""
    d = np.asarray(d, float)
    d = d[np.isfinite(d) & (d != 0)]
    n = len(d)
    if n < 5:
        return float("nan")
    try:
        from scipy.stats import wilcoxon as w
        return float(w(d).pvalue)
    except Exception:
        r = pd.Series(np.abs(d)).rank().to_numpy()
        wp = r[d > 0].sum()
        mu, sd = n * (n + 1) / 4, math.sqrt(n * (n + 1) * (2 * n + 1) / 24)
        z = (abs(wp - mu) - 0.5) / sd
        return float(math.erfc(z / math.sqrt(2)))


def a12(x, y):
    """Vargha-Delaney A12: probability that a value from x exceeds one from y (ties count half)."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    x, y = x[np.isfinite(x)], y[np.isfinite(y)]
    if len(x) == 0 or len(y) == 0:
        return float("nan")
    gt = (x[:, None] > y[None, :]).sum() + 0.5 * (x[:, None] == y[None, :]).sum()
    return float(gt / (len(x) * len(y)))


def holm(p):
    p = np.asarray(p, float)
    out = np.full_like(p, np.nan)
    ok = np.isfinite(p)
    idx = np.argsort(p[ok])
    m = ok.sum()
    adj = np.minimum(1, np.maximum.accumulate((m - np.arange(m)) * p[ok][idx]))
    tmp = np.empty(m)
    tmp[idx] = adj
    out[ok] = tmp
    return out


def ci95(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if len(x) < 2:
        return float("nan"), float("nan")
    h = 1.96 * x.std(ddof=1) / math.sqrt(len(x))
    return float(x.mean() - h), float(x.mean() + h)


def interp_at(risks, values, r):
    """Value of a method's knob curve at risk r, linear in log(risk); NaN outside the observed range."""
    o = np.argsort(risks)
    x = np.log(np.maximum(np.asarray(risks)[o], RISK_FLOOR))
    y = np.asarray(values)[o]
    lr = math.log(max(r, RISK_FLOOR))
    if lr < x.min() - 1e-12 or lr > x.max() + 1e-12:
        return float("nan")
    x, keep = np.unique(x, return_index=True)
    return float(np.interp(lr, x, y[keep]))


# ------------------------------------------------------------------------------------------- tables
def validity(d):
    rows = []
    for (m, k), g in d.groupby(["method", "knob"]):
        lo, hi = ci95(g.window_overload_rate)
        rows.append({"method": m, "label": LABEL.get(m, m), "knob_name": KNOB.get(m, ""), "knob": k, "seeds": len(g),
                     "window_overload_rate": g.window_overload_rate.mean(), "ci95_low": lo, "ci95_high": hi,
                     "worst_day_rate": g.worst_day_window_overload.mean(), "host_step_overload_rate": g.host_step_overload_rate.mean(),
                     "energy_kwh": g.energy_kwh.mean(), "active_hosts": g.active_hosts_mean.mean(),
                     "overcommit_ratio": g.overcommit_ratio.mean(), "slatah": g.slatah.mean(), "pdm": g.pdm.mean(),
                     "slav_pct": g.slav_pct.mean(), "migrations_per_hour": g.migrations_per_hour.mean(),
                     "mean_q": g.mean_q.mean(), "decision_ms": g.decision_ms_mean.mean()})
    return pd.DataFrame(rows)


def matched_risk(d, ref="hl_adaptive"):
    """For each target alpha of the reference method, every competitor's energy and hosts at the same risk, per seed."""
    rows = []
    comps = [m for m in d.method.unique() if m != ref and m != "oracle"]
    for alpha in sorted(d[d.method == ref].knob.unique()):
        for m in comps:
            de, dh = [], []
            for s, g in d.groupby("seed"):
                r = g[(g.method == ref) & (g.knob == alpha)]
                c = g[g.method == m]
                if r.empty or len(c) < 2:
                    continue
                rr = float(r.window_overload_rate.iloc[0])
                e = interp_at(c.window_overload_rate, c.energy_kwh, rr)
                h = interp_at(c.window_overload_rate, c.active_hosts_mean, rr)
                de.append((float(r.energy_kwh.iloc[0]), e))
                dh.append((float(r.active_hosts_mean.iloc[0]), h))
            if not de:
                continue
            ref_e, comp_e = np.array(de).T
            ref_h, comp_h = np.array(dh).T
            ok = np.isfinite(comp_e)
            rows.append({"alpha": alpha, "competitor": m, "label": LABEL.get(m, m), "seeds_in_range": int(ok.sum()), "seeds": len(ok),
                         "ref_energy_kwh": ref_e[ok].mean() if ok.any() else np.nan,
                         "competitor_energy_kwh": comp_e[ok].mean() if ok.any() else np.nan,
                         "energy_saving_pct": 100 * np.mean((comp_e[ok] - ref_e[ok]) / comp_e[ok]) if ok.any() else np.nan,
                         "host_saving_pct": 100 * np.nanmean((comp_h[ok] - ref_h[ok]) / comp_h[ok]) if ok.any() else np.nan,
                         "p_wilcoxon": wilcoxon(comp_e[ok] - ref_e[ok]) if ok.sum() >= 5 else np.nan,
                         "A12_competitor_gt_ref": a12(comp_e[ok], ref_e[ok]) if ok.any() else np.nan})
    t = pd.DataFrame(rows)
    if not t.empty:
        t["p_holm"] = holm(t.p_wilcoxon.to_numpy())
    return t


def drift(d):
    days = [c for c in d.columns if c.startswith("day") and c.endswith("_window_overload")]
    rows = []
    for (m, k, e), g in d[d.method.isin(["hl_static", "hl_rolling", "hl_adaptive", "gauss"])].groupby(["method", "knob", "eta"]):
        row = {"method": m, "knob": k, "eta": e if m == "hl_adaptive" else np.nan, "seeds": len(g),
               "overall": g.window_overload_rate.mean(), "worst_day": g.worst_day_window_overload.mean()}
        for c in days:
            row[c.replace("_window_overload", "")] = g[c].mean()
        rows.append(row)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------- figures
def plt_setup():
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        plt.rcParams.update({"font.family": "serif", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                             "savefig.bbox": "tight"})
        return plt
    except Exception:
        return None


def fig_energy_risk(v, out, plt):
    show = ["hl_adaptive", "hl_static", "gauss", "gamma", "point", "vm_conf", "thr", "lr"]
    col = dict(zip(show, ["#c0504d", "#3b6ea5", "#7f7f7f", "#9c755f", "#59a14f", "#b07aa1", "#e1a03a", "#76b7b2"]))
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.4))
    for m in show:
        g = v[v.method == m].sort_values("window_overload_rate")
        if g.empty:
            continue
        x = np.maximum(g.window_overload_rate * 100, RISK_FLOOR * 100)
        ax[0].plot(x, g.energy_kwh, marker="o", ms=3, color=col[m], label=LABEL[m])
        ax[1].plot(x, g.active_hosts, marker="o", ms=3, color=col[m])
    o = v[v.method == "oracle"]
    if not o.empty:
        for a, y in ((ax[0], o.energy_kwh.iloc[0]), (ax[1], o.active_hosts.iloc[0])):
            a.axhline(y, color="k", ls=":", lw=0.8)
    for a in ax:
        a.set_xscale("log")
        a.set_xlabel("Observed window overload rate (%)")
    ax[0].set(ylabel="Energy over the test days (kWh)", title="(a) Energy against delivered risk")
    ax[1].set(ylabel="Mean active hosts", title="(b) Active hosts against delivered risk")
    fig.legend(*ax[0].get_legend_handles_labels(), loc="lower center", ncol=4, frameon=False, fontsize=7, bbox_to_anchor=(0.5, -0.1))
    fig.tight_layout()
    fig.savefig(out / "fig_energy_risk.png", dpi=600)
    plt.close(fig)


def fig_drift(dr, out, plt):
    days = [c for c in dr.columns if c.startswith("day")]
    g = dr[(dr.knob == 0.01) & ((dr.method != "hl_adaptive") | (dr.eta.round(4) == 0.002))]
    if g.empty or not days:
        return
    fig, ax = plt.subplots(figsize=(5, 3))
    for _, r in g.iterrows():
        ax.plot(range(1, len(days) + 1), [100 * r[c] for c in days], marker="o", ms=3, label=LABEL.get(r.method, r.method))
    ax.axhline(1.0, color="k", ls="--", lw=0.8)
    ax.set(xlabel="Test day", ylabel="Window overload rate (%)", title="Daily overload at alpha = 1%")
    ax.legend(frameon=False, fontsize=7)
    fig.tight_layout()
    fig.savefig(out / "fig_drift.png", dpi=600)
    plt.close(fig)


def fig_alpha(res, out, plt):
    files = sorted((res / "trajectories").glob("main__hl_adaptive__k0.01*__s01.csv"))
    if not files:
        return
    t = pd.read_csv(files[0])
    fig, ax = plt.subplots(2, 1, figsize=(6, 3.8), sharex=True)
    hrs = t.cycle / 12
    ax[0].plot(hrs, 100 * t.alpha_t, lw=0.8, color="#c0504d")
    ax[0].axhline(1.0, color="k", ls="--", lw=0.6)
    ax[0].set(ylabel="alpha_t (%)", title="Adaptive level and conformal quantile (alpha = 1%, seed 1)")
    ax[1].plot(hrs, t.q_hat.replace([np.inf], np.nan), lw=0.8, color="#3b6ea5")
    ax[1].set(xlabel="Test hour", ylabel="q_hat")
    fig.tight_layout()
    fig.savefig(out / "fig_alpha_trajectory.png", dpi=600)
    plt.close(fig)


# ------------------------------------------------------------------------------------------- main
def md_table(df, cols, fmt):
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(fmt.get(c, "{}").format(r[c]) if pd.notna(r[c]) else "" for c in cols) + " |")
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("results", nargs="?", default=str(Path(__file__).resolve().parents[2] / "results" / "sim"))
    ap.add_argument("--experiment", default="main")
    a = ap.parse_args()
    res = Path(a.results)
    out = res / "analysis"
    out.mkdir(parents=True, exist_ok=True)
    runs = pd.read_csv(res / "runs.csv")
    d = runs[runs.experiment == a.experiment].copy()
    md = ["# CR-VMC simulation campaign - analysis", "",
          f"Experiment '{a.experiment}': {d.seed.nunique()} seeds, {d.n_vms.median():.0f} VMs per run, "
          f"{len(d)} runs. Risk = window overload rate (share of active hosts whose decided VM set exceeds capacity "
          "at some reading of the next hour). Energy is over the 9 test days.", ""]

    v = validity(d)
    v.to_csv(out / "validity.csv", index=False, float_format="%.6g")
    md += ["## RQ1 - Validity (target alpha against observed rate)", ""]
    vv = v[v.knob_name == "alpha"].sort_values(["method", "knob"])
    md += md_table(vv, ["label", "knob", "window_overload_rate", "ci95_low", "ci95_high", "worst_day_rate", "energy_kwh", "active_hosts"],
                   {"knob": "{:.3f}", "window_overload_rate": "{:.4f}", "ci95_low": "{:.4f}", "ci95_high": "{:.4f}",
                    "worst_day_rate": "{:.4f}", "energy_kwh": "{:.0f}", "active_hosts": "{:.1f}"})
    md += ["", "## All methods (mean over seeds)", ""]
    md += md_table(v.sort_values(["method", "knob"]), ["label", "knob_name", "knob", "window_overload_rate", "host_step_overload_rate", "energy_kwh",
                                                      "active_hosts", "slatah", "pdm", "slav_pct", "migrations_per_hour"],
                   {"knob": "{:g}", "window_overload_rate": "{:.4f}", "host_step_overload_rate": "{:.5f}", "energy_kwh": "{:.0f}",
                    "active_hosts": "{:.1f}", "slatah": "{:.5f}", "pdm": "{:.2e}", "slav_pct": "{:.2e}", "migrations_per_hour": "{:.0f}"})

    mr = matched_risk(d)
    mr.to_csv(out / "matched_risk.csv", index=False, float_format="%.6g")
    md += ["", "## RQ2 - Energy at matched risk (competitor interpolated at the adaptive method's observed rate)", "",
           "Positive saving = the adaptive host-level method uses less. Competitor curves are interpolated in log(risk) "
           "over their own knob values; seeds where the adaptive rate lies outside a competitor's range are left out.", ""]
    if not mr.empty:
        md += md_table(mr, ["alpha", "label", "seeds_in_range", "competitor_energy_kwh", "ref_energy_kwh", "energy_saving_pct",
                            "host_saving_pct", "p_holm", "A12_competitor_gt_ref"],
                       {"alpha": "{:.3f}", "competitor_energy_kwh": "{:.0f}", "ref_energy_kwh": "{:.0f}", "energy_saving_pct": "{:+.1f}",
                        "host_saving_pct": "{:+.1f}", "p_holm": "{:.2g}", "A12_competitor_gt_ref": "{:.2f}"})

    cg = v[v.method.isin(["hl_static", "hl_groups_sub", "hl_groups_rand"])].sort_values(["knob", "method"])
    cg.to_csv(out / "calibration_groups.csv", index=False, float_format="%.6g")
    md += ["", "## RQ3 - Where the calibration scores come from", ""]
    md += md_table(cg, ["knob", "label", "window_overload_rate", "mean_q", "energy_kwh", "active_hosts"],
                   {"knob": "{:.3f}", "window_overload_rate": "{:.4f}", "mean_q": "{:.2f}", "energy_kwh": "{:.0f}", "active_hosts": "{:.1f}"})

    dr = pd.concat([drift(d), drift(runs[runs.experiment == "eta"])], ignore_index=True)
    dr.to_csv(out / "drift.csv", index=False, float_format="%.6g")
    md += ["", "## RQ4 - Drift: overall and worst-day rate; step size of the adaptive update", ""]
    md += md_table(dr.sort_values(["knob", "method", "eta"]), ["method", "knob", "eta", "seeds", "overall", "worst_day"],
                   {"knob": "{:.3f}", "eta": "{:g}", "overall": "{:.4f}", "worst_day": "{:.4f}"})

    sc = runs[runs.experiment == "scale"]
    if not sc.empty:
        st = sc.groupby(["method", "n_vms"]).agg(seeds=("seed", "count"), active_hosts=("active_hosts_mean", "mean"),
                                                 window_overload_rate=("window_overload_rate", "mean"),
                                                 decision_ms_mean=("decision_ms_mean", "mean"), decision_ms_max=("decision_ms_max", "max")).reset_index()
        st.to_csv(out / "scale.csv", index=False, float_format="%.6g")
        md += ["", "## RQ5 - Decision time against fleet size (BFD engine)", ""]
        md += md_table(st, ["method", "n_vms", "seeds", "active_hosts", "window_overload_rate", "decision_ms_mean", "decision_ms_max"],
                       {"n_vms": "{:.0f}", "active_hosts": "{:.1f}", "window_overload_rate": "{:.4f}", "decision_ms_mean": "{:.2f}", "decision_ms_max": "{:.1f}"})

    rm = runs[runs.experiment == "ram"]
    if not rm.empty:
        r = rm.groupby(["method", "knob"]).agg(seeds=("seed", "count"), window_overload_rate=("window_overload_rate", "mean"),
                                               energy_kwh=("energy_kwh", "mean"), active_hosts=("active_hosts_mean", "mean")).reset_index()
        r.to_csv(out / "ram.csv", index=False, float_format="%.6g")
        md += ["", "## Sensitivity: 512 GB hosts (memory binds more often)", ""]
        md += md_table(r, ["method", "knob", "seeds", "window_overload_rate", "energy_kwh", "active_hosts"],
                       {"knob": "{:g}", "window_overload_rate": "{:.4f}", "energy_kwh": "{:.0f}", "active_hosts": "{:.1f}"})

    rp = res / "cloudsim_replay.csv"
    if rp.exists():
        c = pd.read_csv(rp)
        p = c.pivot_table(index=["method", "knob", "seed"], columns="source", values=["energy_kwh", "active_hosts_mean", "migrations"]).reset_index()
        p.columns = ["_".join([x for x in col if x]) for col in p.columns]
        p["energy_diff_pct"] = 100 * (p.energy_kwh_cloudsim - p.energy_kwh_engine) / p.energy_kwh_engine
        p.to_csv(out / "cloudsim_replay.csv", index=False, float_format="%.6g")
        md += ["", "## CloudSim Plus replay check", "",
               f"Energy difference CloudSim Plus vs engine: mean {p.energy_diff_pct.mean():+.2f}%, "
               f"range {p.energy_diff_pct.min():+.2f}% to {p.energy_diff_pct.max():+.2f}% over {len(p)} runs."]

    plt = plt_setup()
    if plt is not None:
        fig_energy_risk(v, out, plt)
        fig_drift(dr, out, plt)
        fig_alpha(res, out, plt)
    (out / "report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"written: {out / 'report.md'}")


if __name__ == "__main__":
    main()
