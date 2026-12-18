"""Paper 2 - follow-up experiments: tuning transfer and the adaptive cap (a_bar = 5 alpha).

Usage:  python analyze_extra.py <main results dir> <extra results dir>
  <main results dir>  holds runs.csv of the main campaign (experiment 'main')
  <extra results dir> holds runs.csv of the plans 'tune' and 'cap5'
Writes <extra results dir>/analysis/{tuning_transfer.csv, tuning_summary.csv, cap5.csv, report_extra.md}.

Tuning transfer. An operator who uses a competitor must choose its knob so that the delivered overload rate meets the
target alpha. The only data available for this are the calibration days, so for every seed (VM subset), target alpha and
competitor we select, among the knob values whose overload rate on the calibration days (after the first warm-up day)
is at most alpha, the one with the largest such rate, i.e. the most consolidating knob that looks admissible. If no
value is admissible, the most conservative value is used. The chosen knob is then judged on the test days. The
host-level conformal rules need no such step: alpha is their input.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

ALPHAS = [0.005, 0.01, 0.02, 0.05]
COMPETITORS = ["gauss", "vm_conf", "point", "gamma", "thr", "mad", "lr"]
LABEL = {"gauss": "Gaussian chance constraint", "vm_conf": "Per-VM conformal (summed)", "point": "Point forecast + headroom",
         "gamma": "Gamma-robust", "thr": "Static threshold (THR)", "mad": "MAD", "lr": "Local regression (LR)",
         "hl_static": "HL conformal, static", "hl_rolling": "HL conformal, rolling", "hl_adaptive": "HL conformal, adaptive (cap 2a)",
         "hl_adaptive_cap5": "HL conformal, adaptive (cap 5a)"}
METRICS = ["window_overload_rate", "energy_kwh", "active_hosts_mean", "migrations_per_hour"]


def holm(p):
    p = np.asarray(p, float); o = np.argsort(p); m = len(p); adj = np.empty(m); run = 0
    for r, i in enumerate(o):
        run = max(run, min(1.0, (m - r) * p[i])); adj[i] = run
    return adj


def choose(g, a):
    ok = g[g.warm_window_overload_rate <= a + 1e-12]
    if len(ok):
        return ok.loc[ok.warm_window_overload_rate.idxmax()], True
    return g.loc[g.warm_window_overload_rate.idxmin()], False


def main(main_dir, extra_dir):
    main_dir, extra_dir = Path(main_dir), Path(extra_dir)
    out = extra_dir / "analysis"; out.mkdir(parents=True, exist_ok=True)
    M = pd.read_csv(main_dir / "runs.csv"); M = M[M.experiment == "main"]
    X = pd.read_csv(extra_dir / "runs.csv")
    T = X[X.experiment == "tune"].copy(); C5 = X[X.experiment == "cap5"].copy()
    rep = ["# Follow-up experiments: tuning transfer and adaptive cap", ""]

    # ---------------- tuning transfer ----------------
    rows = []
    for (m, s), g in T.groupby(["method", "seed"]):
        if m not in COMPETITORS: continue
        g = g.dropna(subset=["warm_window_overload_rate"])
        for a in ALPHAS:
            r, adm = choose(g, a)
            edge = r.knob in (g.knob.min(), g.knob.max())
            rows.append(dict(method=m, alpha=a, seed=s, knob=r.knob, admissible=adm, grid_edge=edge, cal_rate=r.warm_window_overload_rate,
                             **{k: r[k] for k in METRICS}, worst_day=r.worst_day_window_overload))
    for m in ["hl_static", "hl_rolling", "hl_adaptive"]:
        for _, r in M[M.method == m].iterrows():
            rows.append(dict(method=m, alpha=r.knob, seed=r.seed, knob=r.knob, admissible=True, grid_edge=False, cal_rate=np.nan,
                             **{k: r[k] for k in METRICS}, worst_day=r.worst_day_window_overload))
    for _, r in C5.iterrows():
        rows.append(dict(method="hl_adaptive_cap5", alpha=r.knob, seed=r.seed, knob=r.knob, admissible=True, grid_edge=False, cal_rate=np.nan,
                         **{k: r[k] for k in METRICS}, worst_day=r.worst_day_window_overload))
    D = pd.DataFrame(rows); D.to_csv(out / "tuning_transfer.csv", index=False)

    S = []
    for (m, a), g in D.groupby(["method", "alpha"]):
        S.append(dict(method=m, alpha=a, seeds=len(g), knob_values=len(set(g.knob)), admissible_share=g.admissible.mean(), edge_share=g.grid_edge.mean(), cal_rate_mean=g.cal_rate.mean(),
                      delivered_mean=g.window_overload_rate.mean(), delivered_p90=g.window_overload_rate.quantile(0.9),
                      violation_share=(g.window_overload_rate > a).mean(), excess_ratio=g.window_overload_rate.mean() / a,
                      energy_kwh=g.energy_kwh.mean(), active_hosts=g.active_hosts_mean.mean(), migr_h=g.migrations_per_hour.mean()))
    S = pd.DataFrame(S)
    # paired energy comparison with the adaptive rule at the same alpha (same seeds)
    ref = D[D.method == "hl_adaptive"].set_index(["alpha", "seed"])
    pv = []
    for i, r in S.iterrows():
        if r.method == "hl_adaptive": pv.append(np.nan); continue
        g = D[(D.method == r.method) & (D.alpha == r.alpha)].set_index(["alpha", "seed"])
        j = g.index.intersection(ref.index)
        diff = g.loc[j, "energy_kwh"] - ref.loc[j, "energy_kwh"]
        S.loc[i, "energy_vs_adaptive_pct"] = 100 * diff.mean() / ref.loc[j, "energy_kwh"].mean()
        pv.append(wilcoxon(diff).pvalue if len(j) >= 6 and (diff != 0).any() else np.nan)
    S["p_energy_raw"] = pv
    mask = S.p_energy_raw.notna(); S.loc[mask, "p_energy_holm"] = holm(S.loc[mask, "p_energy_raw"])
    S.to_csv(out / "tuning_summary.csv", index=False)

    rep += ["## Tuning transfer (knob chosen on the calibration days, judged on the test days)", "",
            "Competitors' knobs are selected per seed as the most consolidating value whose calibration-day overload rate is at most alpha; "
            "the conformal rules receive alpha directly. Violation share = fraction of the 30 seeds whose test-day rate exceeds alpha.", ""]
    order = list(LABEL)
    for a in ALPHAS:
        rep += [f"### alpha = {a:g}", "", "| method | admissible knob found | knob at grid edge | calibration-day rate | delivered (mean) | delivered (p90) | seeds violating alpha | energy kWh | vs adaptive | Holm p | hosts |",
                "|---|---|---|---|---|---|---|---|---|---|---|"]
        for m in order:
            r = S[(S.method == m) & (S.alpha == a)]
            if r.empty: continue
            r = r.iloc[0]
            vs = "" if m == "hl_adaptive" or pd.isna(r.get("energy_vs_adaptive_pct")) else f"{r.energy_vs_adaptive_pct:+.1f}%"
            p = "" if pd.isna(r.get("p_energy_holm")) else f"{r.p_energy_holm:.3g}"
            cr = "" if pd.isna(r.cal_rate_mean) else f"{r.cal_rate_mean:.4f}"
            rep.append(f"| {LABEL[m]} | {100 * r.admissible_share:.0f}% | {100 * r.edge_share:.0f}% | {cr} | {r.delivered_mean:.4f} | {r.delivered_p90:.4f} | {100 * r.violation_share:.0f}% | "
                       f"{r.energy_kwh:.0f} | {vs} | {p} | {r.active_hosts:.1f} |")
        rep.append("")

    # ---------------- adaptive cap ----------------
    rows = []
    for a in ALPHAS:
        for lab, g in [("static", M[(M.method == "hl_static") & np.isclose(M.knob, a)]),
                       ("adaptive cap 2a", M[(M.method == "hl_adaptive") & np.isclose(M.knob, a)]),
                       ("adaptive cap 5a", C5[np.isclose(C5.knob, a)])]:
            if g.empty: continue
            rows.append(dict(alpha=a, variant=lab, seeds=len(g), delivered_mean=g.window_overload_rate.mean(),
                             delivered_max=g.window_overload_rate.max(), violation_share=(g.window_overload_rate > a).mean(),
                             worst_day_mean=g.worst_day_window_overload.mean(), final_alpha_t=g.final_alpha_t.mean(),
                             energy_kwh=g.energy_kwh.mean(), active_hosts=g.active_hosts_mean.mean(), migr_h=g.migrations_per_hour.mean()))
    K = pd.DataFrame(rows); K.to_csv(out / "cap5.csv", index=False)
    rep += ["## Adaptive update: cap 2 alpha versus cap 5 alpha (30 seeds, 3,000 VMs)", "",
            "| alpha | variant | delivered (mean) | delivered (max seed) | seeds violating alpha | worst day (mean) | final alpha_t | energy kWh | hosts | migrations/h |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    for _, r in K.iterrows():
        fa = "" if pd.isna(r.final_alpha_t) else f"{r.final_alpha_t:.4f}"
        rep.append(f"| {r.alpha:g} | {r.variant} | {r.delivered_mean:.4f} | {r.delivered_max:.4f} | {100 * r.violation_share:.0f}% | "
                   f"{r.worst_day_mean:.4f} | {fa} | {r.energy_kwh:.0f} | {r.active_hosts:.1f} | {r.migr_h:.0f} |")
    (out / "report_extra.md").write_text("\n".join(rep) + "\n", encoding="utf-8")
    print("written:", out / "report_extra.md")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
