"""Figures for the CR-VMC manuscript (600 dpi JPEG, Elsevier column widths)."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib.lines import Line2D
import numpy as np
import pandas as pd

# Usage: python figures/figures.py [--root PROJECT_ROOT] [figure numbers ...]   (default: current folder, figures 1-10)
# Expects the folder layout written by the scripts in this package (see README.md).
import sys
_ARGS = sys.argv[1:]
_ROOT = "."
if "--root" in _ARGS:
    i = _ARGS.index("--root"); _ROOT = _ARGS[i + 1]; del _ARGS[i:i + 2]
S = Path(_ROOT).resolve()
OUT = S / "results" / "figures"; OUT.mkdir(parents=True, exist_ok=True)
MAIN = pd.read_csv(S / "results/sim/runs.csv")
EXTRA = pd.read_csv(S / "results/sim_extra/runs.csv")
OFF = pd.read_csv(S / "results/offline_check/03_coverage/summary.csv")
TT = pd.read_csv(S / "results/sim_extra/analysis/tuning_transfer.csv")
TRAJ = S / "results/sim/trajectories"
SIMD = S / "data/azure2019/sim"

MM = 1 / 25.4
W1, W2 = 90 * MM, 190 * MM
plt.rcParams.update({
    "font.family": "Liberation Sans", "font.size": 7.5, "axes.titlesize": 8, "axes.labelsize": 7.5,
    "xtick.labelsize": 6.8, "ytick.labelsize": 6.8, "legend.fontsize": 6.6, "axes.linewidth": 0.6,
    "xtick.major.width": 0.6, "ytick.major.width": 0.6, "xtick.minor.width": 0.4, "ytick.minor.width": 0.4,
    "lines.linewidth": 1.4, "lines.markersize": 4, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#e3e2de", "grid.linewidth": 0.5, "axes.axisbelow": True,
    "legend.frameon": False, "savefig.dpi": 600, "mathtext.fontset": "dejavusans",
})
INK, MUTED = "#222222", "#6b6a66"
# fixed method -> colour/marker (colour-blind-checked categorical order; markers as secondary encoding)
STY = {
    "hl_adaptive": ("#2a78d6", "o", "-", "HL conformal, adaptive (proposed)"),
    "hl_static": ("#6250d6", "s", "-", "HL conformal, static"),
    "hl_rolling": ("#1baf7a", "D", "-", "HL conformal, rolling"),
    "cap5": ("#104281", "o", "--", "HL adaptive, cap 5α"),
    "gauss": ("#eb6834", "^", "-", "Gaussian chance constraint"),
    "vm_conf": ("#e87ba4", "v", "-", "Per-VM conformal, summed"),
    "point": ("#eda100", "P", "-", "Point forecast + headroom"),
    "gamma": ("#008300", "X", "-", "Γ-robust"),
    "thr": ("#e34948", "<", "-", "THR (static threshold)"),
    "lr": ("#7d5a3c", ">", "-", "LR (local regression)"),
    "mad": ("#8a8a85", "h", "-", "MAD"),
    "oracle": ("#222222", "*", "", "Oracle (next hour known)"),
}
ALPHAS = [0.005, 0.01, 0.02, 0.05]


def save(fig, name):
    fig.savefig(OUT / f"{name}.jpg", dpi=600, pil_kwargs={"quality": 95, "optimize": True}, bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)
    print("saved", name)


def pct_axis(ax, which="x"):
    f = matplotlib.ticker.FuncFormatter(lambda v, _: f"{100 * v:g}%")
    (ax.xaxis if which == "x" else ax.yaxis).set_major_formatter(f)


def panel(ax, letter):
    ax.text(-0.02, 1.04, f"({letter})", transform=ax.transAxes, fontsize=8.5, fontweight="bold", ha="right", va="bottom")


main = MAIN[MAIN.experiment == "main"]


# ---------------------------------------------------------------------------------------------- Fig. 1
def fig_framework():
    fig, ax = plt.subplots(figsize=(W2, 80 * MM))
    ax.set_xlim(0, 190); ax.set_ylim(0, 80); ax.axis("off")

    def box(x, y, w, h, title, body, fc="#f4f7fc", ec="#2a78d6"):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.6,rounding_size=2.2", fc=fc, ec=ec, lw=0.9))
        ax.text(x + w / 2, y + h - 3.4, title, ha="center", va="top", fontsize=7.4, fontweight="bold", color=INK)
        ax.text(x + w / 2, y + h - 9.6, body, ha="center", va="top", fontsize=6.4, color="#333333", linespacing=1.45)

    def arrow(p, q, text=None, off=(0, 1.6), color=INK, ls="-", ha="center"):
        ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=8, lw=0.9, color=color, linestyle=ls))
        if text:
            ax.text((p[0] + q[0]) / 2 + off[0], (p[1] + q[1]) / 2 + off[1], text, ha=ha, va="bottom", fontsize=6.5, color=MUTED)

    grey = dict(fc="#f6f6f4", ec="#8a8a85")
    box(2, 52, 36, 25, "Monitoring", "5-min CPU readings\nof every VM\n(trace replay)", **grey)
    box(48, 52, 40, 25, "Forecaster", "LightGBM quantile models\n$\\hat{y}$: median of next-hour peak\n$\\hat{\\sigma}=q_{90}-q_{50}$ (floor 0.5)")
    box(98, 52, 44, 25, "Host-level calibration", "scores $s=(Y-\\hat{Y})/\\hat{\\Sigma}$ of\ndeployed hosts (last 7 days)\nquantile $\\hat{q}$ at level $\\alpha_t$")
    box(152, 52, 36, 25, "Adaptive level", "$\\alpha_{t+1}=\\min\\{\\bar{\\alpha},\\ \\alpha_t$\n$+\\,\\eta(\\alpha-\\mathrm{err}_{t-d})\\}$\ndelay $d=K-1=11$")
    box(48, 4, 62, 31, "Consolidation cycle (every 300 s)",
        "1. overload check, host kept only if\n$\\hat{Y}(S)+\\hat{q}\\,\\hat{\\Sigma}(S)\\leq u_{\\max}C$   (C$_\\alpha$)\n2. MMT selection; power-aware\n    best-fit decreasing placement\n3. power-aware underload evacuation")
    box(124, 4, 40, 31, "Data centre", "placement $\\pi_t$ on active\nhosts; live migrations;\nidle hosts switched off", **grey)
    box(2, 4, 36, 31, "Operator", "sets one number:\nthe per-host overload\nrisk $\\alpha$ (e.g. 1%)", fc="#fff6ec", ec="#eb6834")

    arrow((38.6, 64.5), (47.4, 64.5), "$x_{v,t}$")
    arrow((88.6, 64.5), (97.4, 64.5), "$\\hat{y},\\hat{\\sigma}$")
    arrow((151.4, 64.5), (142.6, 64.5), "$\\alpha_t$")
    arrow((68, 51.4), (68, 35.6), "$\\hat{y},\\hat{\\sigma}$", off=(1.5, -1), ha="left")
    arrow((104, 51.4), (100, 35.6), "$\\hat{q}$", off=(2.5, -1), ha="left")
    arrow((38.6, 19.5), (47.4, 19.5), "$\\alpha$")
    arrow((110.6, 19.5), (123.4, 19.5), "$\\pi_t$")
    arrow((136, 35.6), (136, 51.4), None, color=MUTED, ls=(0, (2, 1.5)))
    ax.text(134.5, 43.5, "realised peaks\n= new scores", fontsize=6.0, color=MUTED, ha="right", va="center")
    arrow((158, 35.6), (158, 51.4), None)
    ax.text(159.5, 43.5, "$\\mathrm{err}_t$: share of active hosts\noverloaded in the next hour", fontsize=6.0, color=MUTED, ha="left", va="center")
    save(fig, "Fig1_framework")


# ---------------------------------------------------------------------------------------------- Fig. 2
def fig_workload():
    meta = json.load(open(SIMD / "meta.json"))
    n, T = meta["vms"], meta["steps"]
    vms = pd.read_csv(SIMD / "vms.csv")
    raw = np.fromfile(SIMD / "demand_u16.bin", dtype="<u2").reshape(n, T).astype(np.float32)
    raw[raw == 65535] = np.nan
    cores = vms.cores.to_numpy(np.float32)
    dem = raw * meta["scale"] / 100 * cores[:, None]       # cores
    dem = np.nan_to_num(dem)
    fleet = dem.sum(0)
    hours = T // 12
    hp = dem[:, :hours * 12].reshape(n, hours, 12).max(2)    # hourly peak per VM (cores)
    rng = np.random.default_rng(7)
    sub = vms["sub"].to_numpy()
    # correlation of hourly peaks: pairs within and across subscriptions
    z = (hp - hp.mean(1, keepdims=True)) / (hp.std(1, keepdims=True) + 1e-9)
    within, across = [], []
    bysub = pd.Series(np.arange(n)).groupby(sub).apply(list)
    for vs in bysub:
        if len(vs) < 2: continue
        vs = np.array(vs)
        for _ in range(min(60, len(vs) * (len(vs) - 1) // 2)):
            a, b = rng.choice(vs, 2, replace=False); within.append(np.mean(z[a] * z[b]))
    for _ in range(len(within)):
        a, b = rng.integers(0, n, 2)
        if sub[a] != sub[b]: across.append(np.mean(z[a] * z[b]))
    # sum of individual peaks over peak of the sum for host-sized groups (64 allocated cores)
    ratios_rand, ratios_sub = [], []
    order_sub = np.argsort(sub + rng.random(n) * 0.0, kind="stable")
    for kind, out in (("rand", ratios_rand), ("sub", ratios_sub)):
        for rep in range(40):
            if kind == "rand": order = rng.permutation(n)
            else:
                key = {s: rng.random() for s in np.unique(sub)}
                order = np.array(sorted(range(n), key=lambda i: (key[sub[i]], rng.random())))
            acc, grp = 0.0, []
            h = rng.integers(0, hours)
            for i in order:
                grp.append(i); acc += cores[i]
                if acc >= 64:
                    g = np.array(grp)
                    seg = dem[g, h * 12:(h + 1) * 12]
                    pk = seg.sum(0).max()
                    if pk > 0: out.append(seg.max(1).sum() / pk)
                    acc, grp = 0.0, []
                    h = rng.integers(0, hours)
    fig, axs = plt.subplots(1, 3, figsize=(W2, 52 * MM), gridspec_kw={"width_ratios": [1.6, 1, 1]})
    ax = axs[0]
    days = np.arange(T) / 288 + 14
    hourly = fleet[:hours * 12].reshape(hours, 12).mean(1)
    ax.plot(np.arange(hours) / 24 + 14, hourly, color="#2a78d6", lw=0.8)
    ax.axvspan(14, 21, color="#eb6834", alpha=0.08, lw=0); ax.axvspan(21, 30, color="#2a78d6", alpha=0.06, lw=0)
    ymax = hourly.max() * 1.32
    ax.text(17.5, ymax * 0.97, "calibration and warm-up\n(7 days)", ha="center", va="top", fontsize=6.3, color="#b8501f")
    ax.text(25.5, ymax * 0.97, "test\n(9 days)", ha="center", va="top", fontsize=6.3, color="#1c5cab")
    ax.set_ylim(0, ymax); ax.set_xlim(14, 30)
    ax.set_xlabel("Time since start of the trace (days)"); ax.set_ylabel("Fleet CPU demand (cores)"); panel(ax, "a")
    ax = axs[1]
    bins = np.linspace(-0.4, 1, 36)
    ax.hist(across, bins=bins, density=True, color="#8a8a85", alpha=0.55, label=f"different subscriptions\n(mean {np.mean(across):.2f})")
    ax.hist(within, bins=bins, density=True, histtype="step", color="#eb6834", lw=1.2, label=f"same subscription\n(mean {np.mean(within):.2f})")
    ax.set_yscale("log"); ax.set_ylim(3e-3, 80); ax.set_xlabel("Correlation of hourly peak CPU"); ax.set_ylabel("Density (log scale)")
    ax.legend(loc="upper center", ncol=2, fontsize=6.0, columnspacing=0.8, handlelength=1.2); panel(ax, "b")
    ax = axs[2]
    bins = np.linspace(1, 4, 31)
    ax.hist(ratios_rand, bins=bins, density=True, color="#8a8a85", alpha=0.55, label=f"random groups\n(median {np.median(ratios_rand):.2f})")
    ax.hist(ratios_sub, bins=bins, density=True, histtype="step", color="#eb6834", lw=1.2, label=f"co-tenant groups\n(median {np.median(ratios_sub):.2f})")
    ax.set_xlabel("Σ peaks of VMs / peak of Σ (one hour)"); ax.set_ylabel("Density"); ax.legend(loc="upper right"); panel(ax, "c")
    fig.tight_layout(w_pad=1.2)
    save(fig, "Fig2_workload")
    return dict(within=float(np.mean(within)), across=float(np.mean(across)), r_rand=float(np.median(ratios_rand)),
                r_sub=float(np.median(ratios_sub)), fleet_peak=float(hourly.max()), fleet_min=float(hourly.min()))


# ---------------------------------------------------------------------------------------------- Fig. 3
def fig_openloop():
    fig, axs = plt.subplots(1, 2, figsize=(W2, 62 * MM))
    sel = [("hl_adaptive_eta0.05", "hl_adaptive", "HL conformal, adaptive (η = 0.05)"), ("hl_static", "hl_static", "HL conformal, static"),
           ("hl_rolling", "hl_rolling", "HL conformal, rolling"), ("gauss", "gauss", "Gaussian chance constraint"),
           ("hl_static_rand", "mad", "HL conformal, groups ignore subscriptions"),
           ("vm_naive", "vm_conf", "Per-VM conformal, summed (β = α)"), ("q90_sum", "gamma", "Sum of per-VM 90% quantiles"),
           ("point", "point", "Point forecast, no margin")]
    ax = axs[0]
    lim = (0.003, 0.08)
    ax.plot(lim, lim, color=INK, lw=0.8, ls=(0, (4, 2)), zorder=1, label="delivered = α")
    for m, st, lab in sel:
        d = OFF[OFF.method == m].sort_values("alpha")
        if m in ("point", "q90_sum"): continue
        c, mk, ls, _ = STY[st]
        y = d.observed_rate.clip(lower=3.2e-4)
        ax.errorbar(d.alpha, y, yerr=[y - d.ci95_low.clip(lower=3e-4), d.ci95_high - y], color=c, marker=mk, ls="-", lw=1.1, ms=3.6,
                    capsize=1.5, elinewidth=0.6, label=lab, mfc=c if "rand" not in m else "white")
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(0.004, 0.06); ax.set_ylim(3e-4, 0.08)
    ax.set_xticks(ALPHAS); pct_axis(ax, "x"); pct_axis(ax, "y"); ax.minorticks_off()
    ax.set_yticks([0.0005, 0.001, 0.002, 0.005, 0.01, 0.02, 0.05])
    ax.set_xlabel("Target risk α"); ax.set_ylabel("Observed overload rate (216 test hours)")
    ax.legend(loc="lower right", fontsize=5.8, handlelength=1.6); panel(ax, "a")
    ax = axs[1]
    d = OFF[np.isclose(OFF.alpha, 0.01)].set_index("method")
    order = ["vm_bonf", "vm_naive", "hl_static", "hl_rolling", "hl_adaptive_eta0.05", "gauss", "q90_sum", "hl_static_rand", "point"]
    names = {"point": "Point forecast, no margin", "q90_sum": "Σ of per-VM 90% quantiles", "hl_static_rand": "HL conformal, groups ignore subs.",
             "gauss": "Gaussian chance constraint", "hl_adaptive_eta0.05": "HL conformal, adaptive (η = 0.05)", "hl_rolling": "HL conformal, rolling",
             "hl_static": "HL conformal, static", "vm_naive": "Per-VM conformal (β = α)", "vm_bonf": "Per-VM conformal (β = α/k)"}
    for i, m in enumerate(order):
        r = d.loc[m]; ok = r.observed_rate <= 0.01 + 1e-9
        y = max(r.observed_rate, 1.5e-4)
        ax.plot([max(r.ci95_low, 1.5e-4), r.ci95_high], [i, i], color="#2a78d6" if ok else "#e34948", lw=1.0)
        ax.scatter(y, i, s=20, color="#2a78d6" if ok else "#e34948", marker="o" if ok else "X", zorder=3, edgecolor="white", lw=0.4)
        ax.text(0.15, i, f"{100 * r.capacity_saving:.1f}%", va="center", ha="right", fontsize=6.3, color=INK)
    ax.text(0.15, len(order) - 0.2, "capacity\nsaved", va="bottom", ha="right", fontsize=6.0, color=MUTED)
    ax.axvline(0.01, color=INK, lw=0.8, ls=(0, (4, 2))); ax.text(0.0105, -0.75, "α = 1%", fontsize=6.2, color=MUTED)
    ax.set_xscale("log"); pct_axis(ax, "x"); ax.set_xlim(1e-4, 0.16); ax.set_ylim(-1, len(order) + 0.6)
    ax.set_yticks(range(len(order))); ax.set_yticklabels([names[m] for m in order], fontsize=6.3); ax.grid(axis="y", visible=False)
    ax.set_xlabel("Observed overload rate at α = 1% (95% CI)")
    panel(ax, "b")
    fig.tight_layout(w_pad=1.5)
    save(fig, "Fig3_openloop")
    return


def _unused_openloop_b(axs, d):
    ax = axs[1]
    order = ["point", "q90_sum", "hl_static_rand", "gauss", "hl_adaptive_eta0.05", "hl_rolling", "hl_static", "vm_naive", "vm_bonf"]
    names = {"point": "Point forecast, no margin", "q90_sum": "Σ per-VM 90% quantiles", "hl_static_rand": "HL, groups ignore subs.",
             "gauss": "Gaussian chance constraint", "hl_adaptive_eta0.05": "HL adaptive (η = 0.05)", "hl_rolling": "HL rolling",
             "hl_static": "HL static", "vm_naive": "Per-VM conformal (β = α)", "vm_bonf": "Per-VM conformal (β = α/k)"}
    x = d.loc[order, "capacity_saving"].to_numpy(); y = d.loc[order, "observed_rate"].to_numpy()
    for i, m in enumerate(order):
        ok = y[i] <= 0.01 * 1.0 + 1e-9
        ax.scatter(x[i] * 100, max(y[i], 1.2e-4), s=22, color="#2a78d6" if ok else "#e34948", marker="o" if ok else "X", zorder=3, edgecolor="white", lw=0.4)
        dx, ha = (1.2, "left")
        if m in ("hl_rolling",): dy = 1.25
        elif m in ("hl_adaptive_eta0.05",): dy = 1.0
        elif m == "hl_static": dy = 0.78
        elif m == "gauss": dy = 1.0
        else: dy = 1.0
        if m in ("hl_rolling", "hl_static", "hl_adaptive_eta0.05", "gauss"): dx, ha = (-1.2, "right")
        ax.text(x[i] * 100 + dx, max(y[i], 1.2e-4) * dy, names[m], fontsize=5.9, ha=ha, va="center", color=INK)
    ax.axhline(0.01, color=INK, lw=0.8, ls=(0, (4, 2))); ax.text(2, 0.0112, "α = 1%", fontsize=6.2, color=MUTED)
    ax.set_yscale("log"); pct_axis(ax, "y"); ax.set_ylim(1e-4, 0.09); ax.set_xlim(-2, 92)
    ax.set_xlabel("Capacity saved against full allocation (%)"); ax.set_ylabel("Observed overload rate at α = 1%")
    ax.legend(handles=[Line2D([], [], marker="o", ls="", color="#2a78d6", label="meets α"), Line2D([], [], marker="X", ls="", color="#e34948", label="exceeds α")],
              loc="lower right")
    panel(ax, "b")
    fig.tight_layout(w_pad=1.5)
    save(fig, "Fig3_openloop")


# ---------------------------------------------------------------------------------------------- Fig. 4
def ci(x):
    x = np.asarray(x); m = x.mean(); h = 1.96 * x.std(ddof=1) / np.sqrt(len(x)); return m, m - h, m + h


def fig_validity():
    fig, axs = plt.subplots(1, 2, figsize=(W2, 62 * MM), gridspec_kw={"width_ratios": [1, 1.25]})
    ax = axs[0]
    ax.plot([0.004, 0.06], [0.004, 0.06], color=INK, lw=0.8, ls=(0, (4, 2))); ax.text(0.024, 0.031, "delivered = α", rotation=33, fontsize=6.2, color=MUTED)
    cap5 = EXTRA[EXTRA.experiment == "cap5"].assign(method="cap5")
    data = pd.concat([main[main.method.isin(["hl_adaptive", "hl_static", "hl_rolling", "gauss", "vm_conf"])], cap5])
    for m in ["hl_adaptive", "cap5", "hl_rolling", "hl_static", "gauss", "vm_conf"]:
        c, mk, ls, lab = STY[m]
        rows = []
        for a in ALPHAS:
            v = data[(data.method == m) & np.isclose(data.knob, a)].window_overload_rate
            rows.append(ci(v))
        r = np.array(rows); y = np.clip(r[:, 0], 2e-5, None)
        ax.errorbar(ALPHAS, y, yerr=[np.clip(y - np.clip(r[:, 1], 1.5e-5, None), 0, None), np.clip(r[:, 2] - y, 0, None)], color=c, marker=mk, ls=ls, lw=1.1, ms=3.6,
                    capsize=1.5, elinewidth=0.6, label=lab.replace(" (proposed)", ""))
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(0.004, 0.06); ax.set_ylim(1.5e-5, 0.08)
    ax.set_xticks(ALPHAS); pct_axis(ax, "x"); pct_axis(ax, "y"); ax.minorticks_off()
    ax.set_yticks([1e-4, 1e-3, 0.005, 0.01, 0.02, 0.05])
    ax.set_xlabel("Requested risk α (method input)"); ax.set_ylabel("Delivered window overload rate")
    ax.legend(loc="lower right", fontsize=5.9, handlelength=1.8); panel(ax, "a")
    # (b) per-seed distribution at alpha = 1% and 2%
    ax = axs[1]
    groups = [("hl_static", "HL static"), ("hl_rolling", "HL rolling"), ("hl_adaptive", "HL adaptive"), ("cap5", "HL adaptive\ncap 5α"), ("gauss", "Gaussian")]
    rng = np.random.default_rng(3)
    for j, a in enumerate([0.01, 0.02]):
        for i, (m, lab) in enumerate(groups):
            v = data[(data.method == m) & np.isclose(data.knob, a)].window_overload_rate.to_numpy()
            xpos = i + (j - 0.5) * 0.36
            c = STY[m][0]
            bp = ax.boxplot(v, positions=[xpos], widths=0.28, showfliers=False, patch_artist=True,
                            boxprops=dict(facecolor="white", edgecolor=c, lw=0.8), whiskerprops=dict(color=c, lw=0.7),
                            capprops=dict(color=c, lw=0.7), medianprops=dict(color=c, lw=1.1))
            ax.scatter(xpos + rng.uniform(-0.08, 0.08, len(v)), v, s=4, color=c, alpha=0.6, lw=0, marker="o" if j == 0 else "s")
        ax.hlines(a, -0.6, len(groups) - 0.4, color=INK, lw=0.8, ls=(0, (4, 2)) if j == 0 else (0, (1, 1.2)))
        ax.text(len(groups) - 0.42, a, f"α = {a:.0%}", fontsize=6.2, color=MUTED, va="bottom", ha="right")
    ax.set_xticks(range(len(groups))); ax.set_xticklabels([g[1] for g in groups], fontsize=6.4)
    ax.set_xlim(-0.6, len(groups) - 0.4); pct_axis(ax, "y"); ax.set_ylim(0, 0.026)
    ax.set_ylabel("Delivered rate per VM subset (30 seeds)")
    ax.legend(handles=[Line2D([], [], marker="o", ls="", color=MUTED, ms=3, label="α = 1% (left box)"),
                       Line2D([], [], marker="s", ls="", color=MUTED, ms=3, label="α = 2% (right box)")], loc="upper left")
    panel(ax, "b")
    fig.tight_layout(w_pad=1.5)
    save(fig, "Fig4_validity")


# ---------------------------------------------------------------------------------------------- Fig. 5
def fig_frontier():
    fig, axs = plt.subplots(1, 2, figsize=(W2, 70 * MM))
    order = ["thr", "lr", "mad", "gamma", "vm_conf", "point", "gauss", "hl_static", "hl_rolling", "hl_adaptive"]
    agg = main.groupby(["method", "knob"]).agg(r=("window_overload_rate", "mean"), e=("energy_kwh", "mean"), h=("active_hosts_mean", "mean")).reset_index()
    for k, (ax, col, ylab) in enumerate([(axs[0], "e", "Energy over the 9 test days (kWh)"), (axs[1], "h", "Mean active hosts")]):
        for m in order:
            c, mk, ls, lab = STY[m]
            d = agg[agg.method == m].sort_values("r")
            d = d[d.r > 0]
            if m == "vm_conf": d = d[d.r > 5e-5]
            lw, z = (1.8, 5) if m == "hl_adaptive" else (1.0, 3)
            ax.plot(d.r, d[col], color=c, marker=mk, lw=lw, ms=3.4 if m != "hl_adaptive" else 4.2, zorder=z, label=lab, mfc=c, mec="white", mew=0.4)
        o = agg[agg.method == "oracle"].iloc[0]
        ax.scatter([1.1e-4], [o[col]], marker="*", s=40, color=INK, zorder=6, label=STY["oracle"][3])
        ax.annotate("oracle (0 overloads)", (1.1e-4, o[col]), xytext=(4, 3 if k == 0 else -8), textcoords="offset points", fontsize=6.0, color=MUTED)
        ax.set_xscale("log"); pct_axis(ax, "x"); ax.set_xlim(8e-5, 0.6)
        ax.set_xlabel("Delivered window overload rate (log scale)"); ax.set_ylabel(ylab)
        if k == 0: ax.set_ylim(2040, 2560)
        else: ax.set_ylim(16, 52)
        panel(ax, "ab"[k])
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=4, bbox_to_anchor=(0.5, -0.02), fontsize=6.3, columnspacing=1.2, handlelength=1.8)
    fig.tight_layout(rect=(0, 0.13, 1, 1), w_pad=1.6)
    save(fig, "Fig5_frontier")


# ---------------------------------------------------------------------------------------------- Fig. 6
def fig_transfer():
    fig, axs = plt.subplots(1, 2, figsize=(W2, 66 * MM), gridspec_kw={"width_ratios": [1, 1.25]})
    ax = axs[0]
    tune = EXTRA[EXTRA.experiment == "tune"]
    ax.plot([1e-4, 0.5], [1e-4, 0.5], color=INK, lw=0.8, ls=(0, (4, 2))); ax.text(0.09, 0.064, "test = calibration", rotation=37, fontsize=6.0, color=MUTED, ha="center")
    for m in ["thr", "lr", "point", "gamma", "vm_conf", "gauss"]:
        c, mk, _, lab = STY[m]
        d = tune[tune.method == m]
        ok = (d.warm_window_overload_rate > 1e-4) & (d.window_overload_rate > 1e-4)
        ax.scatter(d.warm_window_overload_rate[ok], d.window_overload_rate[ok], s=4, color=c, marker=mk, alpha=0.45, lw=0, label=lab)
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(1e-4, 0.3); ax.set_ylim(1e-4, 0.3)
    pct_axis(ax, "x"); pct_axis(ax, "y")
    ax.set_xlabel("Overload rate on calibration days 16–21"); ax.set_ylabel("Overload rate on test days 22–30")
    leg = ax.legend(loc="upper left", fontsize=5.9, markerscale=2.2, handletextpad=0.2)
    for hnd in leg.legend_handles: hnd.set_alpha(1)
    panel(ax, "a")
    ax = axs[1]
    meths = ["point", "thr", "lr", "gauss", "vm_conf", "gamma", "hl_static", "hl_rolling", "hl_adaptive"]
    labels = ["Point", "THR", "LR", "Gaussian", "Per-VM\nconf.", "Γ-robust", "HL\nstatic", "HL\nrolling", "HL\nadaptive"]
    alph = [0.005, 0.01, 0.02]
    shades = ["#9ec5f4", "#3987e5", "#104281"]
    wbar = 0.26
    for j, a in enumerate(alph):
        vals = []
        for m in meths:
            g = TT[(TT.method == m) & np.isclose(TT.alpha, a)]
            vals.append((g.window_overload_rate > a).mean() * 100)
        xs = np.arange(len(meths)) + (j - 1) * wbar
        ax.bar(xs, vals, width=wbar - 0.03, color=shades[j], label=f"α = {a:.1%}".replace(".0%", "%"), edgecolor="white", lw=0.4)
    ax.axvline(5.5, color=MUTED, lw=0.6, ls=(0, (2, 2)))
    for i in (3, 4, 5): ax.text(i, 31, "knob\nat limit†", ha="center", fontsize=5.6, color=MUTED)
    ax.text(2.5, 54, "knob tuned on calibration days", ha="center", fontsize=6.2, color=MUTED)
    ax.text(7, 54, "α given directly", ha="center", fontsize=6.2, color=MUTED)
    ax.set_xticks(range(len(meths))); ax.set_xticklabels(labels, fontsize=6.2)
    ax.set_ylabel("VM subsets whose test-day rate exceeds α (%)"); ax.set_ylim(0, 58)
    ax.legend(loc="upper right", bbox_to_anchor=(1.0, 0.9)); ax.grid(axis="x", visible=False)
    panel(ax, "b")
    fig.tight_layout(w_pad=1.5)
    save(fig, "Fig6_tuning_transfer")


# ---------------------------------------------------------------------------------------------- Fig. 7
def fig_adaptive():
    fig, axs = plt.subplots(1, 2, figsize=(W2, 62 * MM))
    ax = axs[0]
    files = [("traj__hl_adaptive__k0.01_eta0.002__n3000__s01.csv", "#2a78d6", "-", "η = 0.002, cap 2α (default)"),
             ("traj__hl_adaptive__k0.01_eta0.002_cap5__n3000__s01.csv", "#104281", "--", "η = 0.002, cap 5α"),
             ("eta__hl_adaptive__k0.01_eta0.005__n3000__s01.csv", "#eb6834", "-", "η = 0.005, cap 2α"),
             ("eta__hl_adaptive__k0.01_eta0.001__n3000__s01.csv", "#1baf7a", "-", "η = 0.001, cap 2α")]
    for f, c, ls, lab in files:
        d = pd.read_csv(TRAJ / f)
        ax.plot(d.cycle / 288, d.alpha_t, color=c, ls=ls, lw=1.0, label=lab)
    ax.axhline(0.01, color=INK, lw=0.7, ls=(0, (4, 2))); ax.text(0.1, 0.0092, "α = 1%", ha="left", va="top", fontsize=6.2, color=MUTED)
    ax.set_xlim(0, 9); pct_axis(ax, "y"); ax.set_xlabel("Test day (seed 1, α = 1%)"); ax.set_ylabel(r"Working level $\alpha_t$")
    ax.legend(loc="upper left", fontsize=6.0); panel(ax, "a")
    ax = axs[1]
    dcols = [f"day{i}_window_overload" for i in range(1, 10)]
    for a, c in zip(ALPHAS, ["#9ec5f4", "#5598e7", "#256abf", "#0d366b"]):
        for m, ls, mk in [("hl_adaptive", "-", "o"), ("hl_static", (0, (3, 1.5)), "s")]:
            v = main[(main.method == m) & np.isclose(main.knob, a)][dcols].mean().to_numpy()
            ax.plot(np.arange(1, 10), v, color=c, ls=ls, marker=mk, ms=2.6, lw=1.0)
        ax.axhline(a, color=c, lw=0.6, ls=(0, (1, 1.5)))
    ax.set_yscale("log"); pct_axis(ax, "y"); ax.set_ylim(7e-4, 0.3); ax.set_yticks([0.001, 0.002, 0.005, 0.01, 0.02, 0.05]); ax.minorticks_off()
    ax.set_xticks(range(1, 10)); ax.set_xlabel("Test day"); ax.set_ylabel("Daily overload rate (mean of 30 seeds)")
    hs = [Line2D([], [], color=c, lw=1.2, label=f"α = {a:.1%}".replace(".0%", "%")) for a, c in zip(ALPHAS, ["#9ec5f4", "#5598e7", "#256abf", "#0d366b"])]
    hs += [Line2D([], [], color=MUTED, ls="-", marker="o", ms=2.6, label="adaptive"), Line2D([], [], color=MUTED, ls=(0, (3, 1.5)), marker="s", ms=2.6, label="static"),
           Line2D([], [], color=MUTED, ls=(0, (1, 1.5)), label="target α")]
    ax.legend(handles=hs, loc="upper center", ncol=3, fontsize=5.9, bbox_to_anchor=(0.5, 1.0))
    panel(ax, "b")
    fig.tight_layout(w_pad=1.5)
    save(fig, "Fig8_adaptive")


# ---------------------------------------------------------------------------------------------- Fig. 8
def fig_calibration_source():
    fig, axs = plt.subplots(1, 2, figsize=(W2, 58 * MM))
    src = [("hl_groups_rand", "#8a8a85", "s", "Random groups (subscriptions ignored)"), ("hl_groups_sub", "#eb6834", "^", "Random co-tenant groups"),
           ("hl_static", "#6250d6", "o", "On-policy scores of deployed hosts")]
    for k, (col, ylab) in enumerate([("mean_q", "Conformal quantile q̂ (test mean)"), ("window_overload_rate", "Delivered window overload rate")]):
        ax = axs[k]
        for m, c, mk, lab in src:
            r = np.array([ci(main[(main.method == m) & np.isclose(main.knob, a)][col]) for a in ALPHAS])
            ax.errorbar(ALPHAS, r[:, 0], yerr=[r[:, 0] - r[:, 1], r[:, 2] - r[:, 0]], color=c, marker=mk, ms=3.6, lw=1.1, capsize=1.5, elinewidth=0.6, label=lab)
        ax.set_xscale("log"); ax.set_xticks(ALPHAS); pct_axis(ax, "x"); ax.minorticks_off(); ax.set_xlabel("Requested risk α")
        ax.set_ylabel(ylab)
        if k == 1:
            ax.plot([0.004, 0.06], [0.004, 0.06], color=INK, lw=0.8, ls=(0, (4, 2))); ax.set_yscale("log"); pct_axis(ax, "y")
            ax.set_ylim(3e-4, 0.07); ax.set_xlim(0.004, 0.06); ax.set_yticks([0.0005, 0.001, 0.002, 0.005, 0.01, 0.02, 0.05]); ax.minorticks_off()
        else:
            ax.axhline(0, color=MUTED, lw=0.6); ax.legend(loc="upper right", fontsize=6.0)
        panel(ax, "ab"[k])
    fig.tight_layout(w_pad=1.6)
    save(fig, "Fig7_calibration_source")


# ---------------------------------------------------------------------------------------------- Fig. 9
def fig_decision_time():
    fig, ax = plt.subplots(figsize=(W1, 62 * MM))
    sc = MAIN[MAIN.experiment == "scale"]
    for m in ["hl_adaptive", "gauss", "vm_conf"]:
        c, mk, _, lab = STY[m]
        d = sc[sc.method == m].groupby("n_vms").agg(mean=("decision_ms_mean", "mean"), mx=("decision_ms_max", "max")).reset_index()
        ax.plot(d.n_vms, d["mean"], color=c, marker=mk, label=lab.replace(" (proposed)", ""), lw=1.1)
        ax.plot(d.n_vms, d.mx, color=c, marker=mk, ls=(0, (3, 1.5)), lw=0.8, mfc="white")
    ax.set_yscale("log"); ax.set_xlabel("Fleet size (VMs)"); ax.set_ylabel("Decision time per cycle (ms)")
    ax.set_xticks([1000, 2000, 4000, 5972]); ax.set_xticklabels(["1,000", "2,000", "4,000", "5,972"])
    ax.set_ylim(0.08, 200)
    h, l = ax.get_legend_handles_labels()
    h += [Line2D([], [], color=INK, lw=1.1, label="solid: mean"), Line2D([], [], color=INK, ls=(0, (3, 1.5)), lw=0.8, label="dashed: maximum")]
    ax.legend(handles=h, loc="upper left", fontsize=5.8, ncol=1, handlelength=1.8)
    fig.tight_layout()
    save(fig, "Fig9_decision_time")


def fig_alibaba():
    A = pd.read_csv(S / "results/sim_alibaba2018/runs.csv")
    TA = pd.read_csv(S / "results/tuning_alibaba2018/extra/analysis/tuning_transfer.csv")
    fig, axs = plt.subplots(1, 3, figsize=(W2, 62 * MM), gridspec_kw={"width_ratios": [1, 1.25, 1.15]})
    ax = axs[0]
    ax.plot([0.004, 0.06], [0.004, 0.06], color=INK, lw=0.8, ls=(0, (4, 2)), label="delivered = α")
    for m in ["hl_adaptive", "hl_rolling", "hl_static", "gauss", "vm_conf"]:
        c, mk, ls, lab = STY[m]
        r = np.array([ci(A[(A.method == m) & np.isclose(A.knob, a)].window_overload_rate) for a in ALPHAS])
        y = np.clip(r[:, 0], 2e-5, None)
        ax.errorbar(ALPHAS, y, yerr=[np.clip(y - np.clip(r[:, 1], 1.5e-5, None), 0, None), np.clip(r[:, 2] - y, 0, None)],
                    color=c, marker=mk, ls=ls, lw=1.1, ms=3.4, capsize=1.5, elinewidth=0.6, label=lab.replace(" (proposed)", ""))
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(0.004, 0.06); ax.set_ylim(1.5e-5, 0.08)
    ax.set_xticks(ALPHAS); pct_axis(ax, "x"); pct_axis(ax, "y"); ax.minorticks_off()
    ax.set_yticks([1e-4, 1e-3, 0.005, 0.01, 0.02, 0.05])
    ax.set_xlabel("Requested risk α"); ax.set_ylabel("Delivered window overload rate")
    ax.legend(loc="lower right", fontsize=5.4, handlelength=1.6); panel(ax, "a")
    ax = axs[1]
    agg = A.groupby(["method", "knob"]).agg(r=("window_overload_rate", "mean"), e=("energy_kwh", "mean")).reset_index()
    for m in ["thr", "lr", "gamma", "vm_conf", "point", "gauss", "hl_static", "hl_rolling", "hl_adaptive"]:
        c, mk, ls, lab = STY[m]
        d = agg[(agg.method == m) & (agg.r > 5e-5)].sort_values("r")
        lw, z = (1.8, 5) if m == "hl_adaptive" else (1.0, 3)
        ax.plot(d.r, d.e, color=c, marker=mk, lw=lw, ms=3.2, zorder=z, label=lab.replace(" (proposed)", ""), mec="white", mew=0.4)
    ax.set_xscale("log"); pct_axis(ax, "x"); ax.set_xlim(8e-5, 0.3); ax.set_ylim(790, 900)
    ax.set_xlabel("Delivered window overload rate"); ax.set_ylabel("Energy over the 3 test days (kWh)")
    ax.legend(loc="upper left", fontsize=5.2, ncol=2, columnspacing=0.6, handlelength=1.4); panel(ax, "b")
    ax = axs[2]
    meths = ["point", "thr", "lr", "gauss", "vm_conf", "gamma", "hl_static", "hl_rolling", "hl_adaptive"]
    labels = ["Point", "THR", "LR", "Gaus-\nsian", "Per-\nVM", "Γ-\nrob.", "HL\nstat.", "HL\nroll.", "HL\nadapt."]
    shades = ["#9ec5f4", "#3987e5", "#104281"]
    for j, a in enumerate([0.005, 0.01, 0.02]):
        vals = [(TA[(TA.method == m) & np.isclose(TA.alpha, a)].window_overload_rate > a).mean() * 100 for m in meths]
        ax.bar(np.arange(len(meths)) + (j - 1) * 0.26, vals, width=0.23, color=shades[j], label=f"α = {a:.1%}".replace(".0%", "%"), edgecolor="white", lw=0.4)
    ax.axvline(5.5, color=MUTED, lw=0.6, ls=(0, (2, 2)))
    ax.set_xticks(range(len(meths))); ax.set_xticklabels(labels, fontsize=5.6)
    ax.set_ylabel("Fleets whose test-day rate exceeds α (%)"); ax.set_ylim(0, 60)
    ax.legend(loc="upper left", fontsize=5.6); ax.grid(axis="x", visible=False); panel(ax, "c")
    fig.tight_layout(w_pad=1.2)
    save(fig, "Fig10_alibaba")


if __name__ == "__main__":
    which = _ARGS or [str(k) for k in range(1, 11)]
    F = {"1": fig_framework, "2": fig_workload, "3": fig_openloop, "4": fig_validity, "5": fig_frontier, "6": fig_transfer,
         "7": fig_calibration_source, "8": fig_adaptive, "9": fig_decision_time, "10": fig_alibaba}
    for w in which:
        r = F[w]()
        if r: print(json.dumps(r))
