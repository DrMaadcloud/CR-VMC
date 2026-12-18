#!/usr/bin/env python3
"""Power-model sensitivity: the main Azure grid re-run on a second server (plan 'power2', -Dcrvmc.power=epyc).

Usage:  python analysis/analyze_power2.py <power2 results dir> <main results dir> <sim_extra results dir>
  <power2 results dir>  runs.csv of plan 'power2' (Supermicro AS-1115SV-WTNRT, AMD EPYC 8534PN, SPECpower 20230829-01307)
  <main results dir>    runs.csv of plan 'main' (Inspur NF5180M6, SPECpower 20210630-01113), i.e. the paper's results
  <sim_extra results dir> runs.csv of plan 'tune' (calibration-day rates of the Inspur runs, for the tuning comparison)
Only seeds present in both are compared, so a partial power2 run can be analysed.
Writes <power2 results dir>/analysis/: validity.csv, matched_risk.csv, frontier.csv, tuning_summary.csv,
report_power2.md and Fig_power_model.jpg (600 dpi).
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_sim import ci95, matched_risk  # noqa: E402  (same statistics as Tables 6-7)
import analyze_extra as AX  # noqa: E402               (same tuning rule as Table 8)

ALPHAS = [0.005, 0.01, 0.02, 0.05]
SERVERS = {"inspur": "Inspur NF5180M6 (paper)", "epyc": "Supermicro AS-1115SV-WTNRT"}
RUNS_PER_SEED = 57   # plan power2: 2 conformal variants x 4 alphas + 49 competitor knob values (incl. oracle)
COMP = ["gauss", "vm_conf", "point", "gamma", "thr", "mad", "lr"]


def load(p2_dir, main_dir):
    P = pd.read_csv(Path(p2_dir) / "runs.csv"); P = P[P.experiment == "power2"].copy()
    M = pd.read_csv(Path(main_dir) / "runs.csv"); M = M[M.experiment == "main"].copy()
    # a seed counts only when all of its power2 runs are finished
    per_seed = P.groupby("seed").size(); full = per_seed[per_seed >= RUNS_PER_SEED].index
    seeds = sorted(set(full) & set(M.seed))
    keep = set(P.method)
    P = P[P.seed.isin(seeds)]; M = M[M.seed.isin(seeds) & M.method.isin(keep)]
    P["server"], M["server"] = "epyc", "inspur"
    return pd.concat([M, P], ignore_index=True), seeds


def validity(D):
    rows = []
    for (sv, m, a), g in D[D.method.isin(["hl_adaptive", "hl_static"])].groupby(["server", "method", "knob"]):
        lo, hi = ci95(g.window_overload_rate)
        rows.append({"server": sv, "method": m, "alpha": a, "seeds": len(g), "rate": g.window_overload_rate.mean(),
                     "ci95_low": lo, "ci95_high": hi, "share_fleets_above_alpha": (g.window_overload_rate > a).mean(),
                     "energy_kwh": g.energy_kwh.mean(), "active_hosts": g.active_hosts_mean.mean()})
    return pd.DataFrame(rows)


def frontier(D):
    """Per server and method: the knob value with the lowest mean energy and the risk it delivers."""
    rows = []
    agg = D.groupby(["server", "method", "knob"]).agg(r=("window_overload_rate", "mean"), e=("energy_kwh", "mean"),
                                                      h=("active_hosts_mean", "mean")).reset_index()
    for (sv, m), g in agg.groupby(["server", "method"]):
        b = g.loc[g.e.idxmin()]
        rows.append({"server": sv, "method": m, "min_energy_kwh": b.e, "at_knob": b.knob, "at_risk": b.r, "hosts_at_min": b.h,
                     "knob_values": len(g), "min_is_most_aggressive_knob": bool(b.r >= g.r.max() - 1e-12)})
    return pd.DataFrame(rows), agg


def tuning(D, work, inspur_tune):
    """Table 8 for each server: competitors tuned on the calibration days, judged on the test days.
    The paper's main runs do not record calibration-day rates; for the Inspur server they come from plan 'tune'."""
    out = []
    seeds = sorted(D.seed.unique())
    for sv in ["inspur", "epyc"]:
        d = D[D.server == sv]
        md, xd = work / sv / "main", work / sv / "extra"
        md.mkdir(parents=True, exist_ok=True); xd.mkdir(parents=True, exist_ok=True)
        m = d.copy(); m["experiment"] = "main"; m.to_csv(md / "runs.csv", index=False)
        if sv == "inspur":
            t = inspur_tune[(inspur_tune.experiment == "tune") & inspur_tune.seed.isin(seeds) & inspur_tune.method.isin(COMP)].copy()
        else:
            t = d[d.method.isin(COMP)].copy(); t["experiment"] = "tune"
        t.to_csv(xd / "runs.csv", index=False)
        AX.main(md, xd)
        s = pd.read_csv(xd / "analysis" / "tuning_transfer.csv"); s["server"] = sv
        out.append(s)
    tt = pd.concat(out, ignore_index=True)
    return (tt.assign(above=tt.window_overload_rate > tt.alpha)
              .groupby(["server", "method", "alpha"]).agg(fleets=("seed", "size"), rate=("window_overload_rate", "mean"),
                                                         share_above=("above", "mean"), energy_kwh=("energy_kwh", "mean"))
              .reset_index())


def figure(D, agg, out):
    MM = 1 / 25.4
    plt.rcParams.update({
        "font.family": "Liberation Sans", "font.size": 7.5, "axes.labelsize": 7.5, "xtick.labelsize": 6.8, "ytick.labelsize": 6.8,
        "legend.fontsize": 6.4, "axes.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
        "grid.color": "#e3e2de", "grid.linewidth": 0.5, "axes.axisbelow": True, "legend.frameon": False, "savefig.dpi": 600})
    INK, MUTED = "#222222", "#6b6a66"
    STY = {"hl_adaptive": ("#2a78d6", "o", "HL conformal, adaptive (proposed)"), "hl_static": ("#6250d6", "s", "HL conformal, static"),
           "gauss": ("#eb6834", "^", "Gaussian chance constraint"), "vm_conf": ("#e87ba4", "v", "Per-VM conformal, summed"),
           "point": ("#eda100", "P", "Point forecast + headroom"), "gamma": ("#008300", "X", "Γ-robust"),
           "thr": ("#e34948", "<", "THR (static threshold)"), "lr": ("#7d5a3c", ">", "LR (local regression)"), "mad": ("#8a8a85", "h", "MAD")}
    pct = matplotlib.ticker.FuncFormatter(lambda v, _: f"{100 * v:g}%")
    fig, axs = plt.subplots(1, 2, figsize=(190 * MM, 70 * MM), gridspec_kw={"width_ratios": [1, 1.35]})
    # (a) validity on both servers
    ax = axs[0]
    ax.plot([0.004, 0.06], [0.004, 0.06], color=INK, lw=0.8, ls=(0, (4, 2)))
    for sv, ls, mfc in [("inspur", "--", "white"), ("epyc", "-", None)]:
        for m in ["hl_adaptive", "hl_static"]:
            c, mk, lab = STY[m]
            g = D[(D.server == sv) & (D.method == m)].groupby("knob").window_overload_rate
            mu = g.mean(); h = 1.96 * g.std(ddof=1) / np.sqrt(g.count())
            ax.errorbar(mu.index, mu.values, yerr=h.values, color=c, marker=mk, ls=ls, lw=1.1, ms=3.6, capsize=1.8,
                        mfc=mfc or c, mec=c, label=f"{'adaptive' if m == 'hl_adaptive' else 'static'}, {'EPYC' if sv == 'epyc' else 'Inspur'}")
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(0.004, 0.06); ax.set_ylim(0.0015, 0.06)
    ax.xaxis.set_major_formatter(pct); ax.yaxis.set_major_formatter(pct)
    ax.set_xticks(ALPHAS); ax.minorticks_off(); ax.set_yticks([0.002, 0.005, 0.01, 0.02, 0.05])
    ax.set_xlabel("Requested risk α"); ax.set_ylabel("Delivered window overload rate")
    ax.legend(loc="upper left", fontsize=6.0, handlelength=2.2)
    ax.text(-0.02, 1.04, "(a)", transform=ax.transAxes, fontsize=8.5, fontweight="bold", ha="right", va="bottom")
    # (b) energy-risk trade-off on the EPYC server
    ax = axs[1]
    a = agg[agg.server == "epyc"]
    for m in ["thr", "lr", "mad", "gamma", "vm_conf", "point", "gauss", "hl_static", "hl_adaptive"]:
        c, mk, lab = STY[m]
        d = a[(a.method == m) & (a.r > 5e-5)].sort_values("r")
        lw, z = (1.8, 5) if m == "hl_adaptive" else (1.0, 3)
        ax.plot(d.r, d.e, color=c, marker=mk, lw=lw, ms=3.4, zorder=z, label=lab, mfc=c, mec="white", mew=0.4)
    o = a[a.method == "oracle"]
    if len(o):
        ax.scatter([1.1e-4], [o.e.iloc[0]], marker="*", s=40, color=INK, zorder=6, label="Oracle (next hour known)")
        ax.annotate("oracle (0 overloads)", (1.1e-4, o.e.iloc[0]), xytext=(5, -3), textcoords="offset points", fontsize=6.0, color=MUTED, va="top")
    ax.set_xscale("log"); ax.xaxis.set_major_formatter(pct); ax.set_xlim(8e-5, 0.6)
    lo, hi = ax.get_ylim(); ax.set_ylim(lo, hi + 0.42 * (hi - lo))
    ax.set_xlabel("Delivered window overload rate (log scale)"); ax.set_ylabel("Energy over the 9 test days (kWh)")
    ax.text(-0.02, 1.04, "(b)", transform=ax.transAxes, fontsize=8.5, fontweight="bold", ha="right", va="bottom")
    h, l = ax.get_legend_handles_labels()
    ax.legend(h, l, loc="upper right", fontsize=5.8, ncol=2, columnspacing=0.8, handlelength=1.6)
    fig.tight_layout(w_pad=2.0)
    fig.savefig(out / "Fig_power_model.jpg", dpi=600, pil_kwargs={"quality": 95}, bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)


def md(df, fmt):
    cols = list(fmt)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(fmt[c].format(r[c]) if isinstance(r[c], (int, float, np.floating, np.integer)) else str(r[c]) for c in cols) + " |")
    return lines


def main(p2_dir, main_dir, extra_dir):
    p2_dir = Path(p2_dir); out = p2_dir / "analysis"; out.mkdir(parents=True, exist_ok=True)
    D, seeds = load(p2_dir, main_dir)
    v = validity(D); v.to_csv(out / "validity.csv", index=False, float_format="%.6g")
    mr = pd.concat([matched_risk(D[D.server == sv]).assign(server=sv) for sv in ["inspur", "epyc"]], ignore_index=True)
    mr.to_csv(out / "matched_risk.csv", index=False, float_format="%.6g")
    fr, agg = frontier(D); fr.to_csv(out / "frontier.csv", index=False, float_format="%.6g")
    tu = tuning(D, out / "_tuning", pd.read_csv(Path(extra_dir) / "runs.csv")); tu.to_csv(out / "tuning_summary.csv", index=False, float_format="%.6g")
    figure(D, agg, out)

    R = [f"# Power-model sensitivity ({len(seeds)} paired fleets of 3,000 VMs)", "",
         "Same fleets, seeds, controller and knob grids as the paper; only the host power curve differs.", "",
         "## Validity of CR-VMC on both servers", ""]
    R += md(v.sort_values(["method", "alpha", "server"]), {"server": "{}", "method": "{}", "alpha": "{:.3f}", "rate": "{:.4f}",
            "ci95_low": "{:.4f}", "ci95_high": "{:.4f}", "share_fleets_above_alpha": "{:.2f}", "energy_kwh": "{:.0f}", "active_hosts": "{:.1f}"})
    R += ["", "## Energy at matched risk (competitor minus CR-VMC adaptive, % of competitor; Holm-corrected)", ""]
    R += md(mr.sort_values(["alpha", "competitor", "server"]), {"server": "{}", "alpha": "{:.3f}", "competitor": "{}", "seeds_in_range": "{:.0f}",
            "competitor_energy_kwh": "{:.0f}", "ref_energy_kwh": "{:.0f}", "energy_saving_pct": "{:+.2f}", "p_holm": "{:.2g}",
            "A12_competitor_gt_ref": "{:.2f}"})
    R += ["", "## Where each method reaches its lowest energy", ""]
    R += md(fr.sort_values(["method", "server"]), {"server": "{}", "method": "{}", "min_energy_kwh": "{:.0f}", "at_knob": "{:g}",
            "at_risk": "{:.4f}", "hosts_at_min": "{:.1f}", "min_is_most_aggressive_knob": "{}"})
    R += ["", "## Tuning transfer (share of fleets whose test-day rate exceeds alpha)", ""]
    R += md(tu.sort_values(["alpha", "method", "server"]), {"server": "{}", "method": "{}", "alpha": "{:.3f}", "fleets": "{:.0f}",
            "rate": "{:.4f}", "share_above": "{:.2f}", "energy_kwh": "{:.0f}"})
    (out / "report_power2.md").write_text("\n".join(R) + "\n", encoding="utf-8")
    print(f"{len(seeds)} seeds; wrote {out}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
