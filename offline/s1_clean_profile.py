#!/usr/bin/env python3
"""Step 1 - check, clean and profile the Azure 2019 sample.

Input : data/azure2019/azure2019_sample.npz and azure2019_sample_meta.csv (from run_azure_extraction.py)
Output: data/azure2019/azure2019_clean.npz            cleaned CPU % series of the kept VMs
        results/offline_check/01_profile/profile.json  sample profile (also profile.md and profile.png)

Cleaning rules
  * CPU readings are clipped to [0, 100] %.
  * VMs with more than --max-missing of their 5-minute readings missing are dropped.
  * Gaps of at most --max-gap readings are filled by carrying the last reading forward. No smoothing or
    interpolation is applied, because either would lower the peaks the method has to bound. Longer gaps stay
    missing and every window that touches them is excluded from training and scoring.
"""
import argparse

import numpy as np
import pandas as pd

from common import (DATASET, DATA, HOURS_PER_DAY, STEPS_PER_HOUR, TOP_CORES, TOP_MEM, hourly, log, out_dir,
                    parse_bucket, save_json, try_matplotlib)


def gap_lengths(nan_mask):
    """Lengths of all runs of consecutive missing readings, row by row."""
    n, t = nan_mask.shape
    padded = np.zeros((n, t + 2), np.int8)
    padded[:, 1:-1] = nan_mask
    d = np.diff(padded, axis=1).ravel()
    starts, ends = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
    return ends - starts


def fill_short_gaps(a, max_gap, chunk=500):
    """Carry the last reading forward over gaps no longer than max_gap readings (whole gap length)."""
    out = a.copy()
    filled = 0
    t = a.shape[1]
    ar = np.arange(t, dtype=np.int32)
    for s in range(0, a.shape[0], chunk):
        x = a[s:s + chunk]
        nan = np.isnan(x)
        if not nan.any():
            continue
        last = np.where(~nan, ar, -1).astype(np.int32)
        np.maximum.accumulate(last, axis=1, out=last)
        nxt = np.where(~nan, ar, t).astype(np.int32)[:, ::-1]
        nxt = np.minimum.accumulate(nxt, axis=1)[:, ::-1]
        fill = nan & (last >= 0) & ((nxt - last - 1) <= max_gap)
        r, c = np.nonzero(fill)
        out[s + r, c] = x[r, last[r, c]]
        filled += len(r)
    return out, filled


def correlation_profile(series, sub, n_pairs, rng):
    """Pearson correlation of hourly series for VM pairs inside the same subscription and across subscriptions."""
    x = series.copy()
    mu = np.nanmean(x, axis=1, keepdims=True)
    x = np.where(np.isnan(x), mu, x)
    sd = x.std(axis=1, keepdims=True)
    ok = sd[:, 0] > 1e-6
    z = np.zeros_like(x)
    z[ok] = (x[ok] - x[ok].mean(axis=1, keepdims=True)) / sd[ok]
    h = x.shape[1]
    within = []
    for s in np.unique(sub[ok]):
        idx = np.flatnonzero((sub == s) & ok)
        if len(idx) < 2:
            continue
        c = z[idx] @ z[idx].T / h
        within.append(c[np.triu_indices(len(idx), 1)])
    within = np.concatenate(within) if within else np.array([])
    cand = np.flatnonzero(ok)
    i, j = rng.choice(cand, n_pairs), rng.choice(cand, n_pairs)
    keep = sub[i] != sub[j]
    across = (z[i[keep]] * z[j[keep]]).sum(axis=1) / h

    def stats(c):
        if len(c) == 0:
            return {}
        return {"pairs": int(len(c)), "mean": float(c.mean()), "median": float(np.median(c)),
                "share_above_0.5": float((c > 0.5).mean()), "share_above_0.8": float((c > 0.8).mean())}
    return {"within_subscription": stats(within), "across_subscriptions": stats(across)}, within, across


def main():
    ap = argparse.ArgumentParser(description="Step 1: clean and profile the Azure 2019 sample")
    ap.add_argument("--max-missing", type=float, default=0.05, help="drop VMs missing more than this share")
    ap.add_argument("--max-gap", type=int, default=3, help="longest gap (5-min readings) filled forward")
    ap.add_argument("--corr-pairs", type=int, default=50000)
    ap.add_argument("--seed", type=int, default=20261022)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    res = out_dir("01_profile")

    log("loading sample")
    z = np.load(DATA / f"{DATASET}_sample.npz")
    avg, mx = z["avg"].astype(np.float32), z["max"].astype(np.float32)
    meta = pd.read_csv(DATA / f"{DATASET}_sample_meta.csv")
    n, t = avg.shape
    days = t / (STEPS_PER_HOUR * HOURS_PER_DAY)
    log(f"{n:,} VMs x {t:,} readings ({days:.1f} days)")
    np.clip(avg, 0, 100, out=avg)
    np.clip(mx, 0, 100, out=mx)
    bad_order = int(np.nansum(mx < avg - 1e-3))

    nan = np.isnan(avg) | np.isnan(mx)
    miss_vm = nan.mean(axis=1)
    gl = gap_lengths(nan)
    gap_hist = {"1": int((gl == 1).sum()), "2-3": int(((gl >= 2) & (gl <= 3)).sum()),
                "4-12": int(((gl >= 4) & (gl <= 12)).sum()), "13-288": int(((gl >= 13) & (gl <= 288)).sum()),
                ">288": int((gl > 288).sum())}
    keep = miss_vm <= a.max_missing
    log(f"missing readings {nan.mean():.4%}; {(~keep).sum()} VMs above {a.max_missing:.0%} missing are dropped")

    avg, mx, meta = avg[keep], mx[keep], meta[keep].reset_index(drop=True)
    avg, f1 = fill_short_gaps(avg, a.max_gap)
    mx, f2 = fill_short_gaps(mx, a.max_gap)
    mx = np.where(np.isnan(avg), np.nan, mx)            # keep the two series aligned
    avg = np.where(np.isnan(mx), np.nan, avg)
    still = np.isnan(mx).mean()
    log(f"filled {f1:,} short-gap readings; {still:.4%} of readings remain missing (long gaps)")

    cores = parse_bucket(meta["cores"], TOP_CORES)
    if DATASET == "azure2019":
        mem = parse_bucket(meta["mem"], TOP_MEM)
    else:   # Alibaba reports memory as % of a machine's memory; a 512 GB machine is assumed (2 GB per requested core)
        mem = (meta["mem"].to_numpy(np.float32) / 100.0 * 512.0).astype(np.float32)
    sub_codes, sub_names = pd.factorize(meta["sub"])

    # ---- profile ----------------------------------------------------------------------------------------
    log("profiling")
    mean_avg = np.nanmean(avg, axis=1)
    p95_avg = np.nanpercentile(avg, 95, axis=1)
    p99_max = np.nanpercentile(mx, 99, axis=1)
    pct = lambda v: {f"p{q}": float(np.nanpercentile(v, q)) for q in (10, 25, 50, 75, 90)}
    dem_avg = avg * cores[:, None] / 100
    fleet = np.nansum(dem_avg, axis=0)
    fleet_h = fleet[: t // 12 * 12].reshape(-1, 12).mean(axis=1)
    hod = np.arange(len(fleet_h)) % 24
    diurnal = [float(fleet_h[hod == h].mean()) for h in range(24)]
    h_mean, h_max = hourly(avg, "mean"), hourly(mx, "max")
    corr_mean, w_mean, x_mean = correlation_profile(h_mean, sub_codes, a.corr_pairs, rng)
    corr_peak, w_peak, x_peak = correlation_profile(h_max, sub_codes, a.corr_pairs, rng)
    vms_per_sub = meta.groupby("sub").size()

    profile = {
        "input": {"vms": int(n), "readings_per_vm": int(t), "days": round(days, 2)},
        "missing": {"share_of_readings": float(nan.mean()), "gap_count_by_length": gap_hist,
                    "vms_with_any_gap": int((miss_vm > 0).sum()),
                    "vms_dropped_over_max_missing": int((~keep).sum()),
                    "readings_filled_forward": int(f1), "share_still_missing_after_fill": float(still),
                    "readings_with_max_below_avg": bad_order},
        "cleaning": {"max_missing": a.max_missing, "max_gap_filled_readings": a.max_gap,
                     "top_bucket_cores": TOP_CORES, "top_bucket_mem_gb": TOP_MEM},
        "kept": {"vms": int(len(meta)), "subscriptions": int(len(sub_names)),
                 "vms_per_subscription": {"min": int(vms_per_sub.min()), "median": float(vms_per_sub.median()),
                                          "max": int(vms_per_sub.max())},
                 "category": meta["cat"].value_counts().to_dict(),
                 "cores": meta["cores"].astype(str).value_counts().to_dict(),
                 "allocated_cores_total": float(cores.sum())},
        "utilisation_percent": {"mean_of_avg": pct(mean_avg), "p95_of_avg": pct(p95_avg),
                                "p99_of_max": pct(p99_max),
                                "fleet_mean_utilisation": float(np.nanmean(fleet) / cores.sum() * 100),
                                "fleet_peak_to_mean": float(np.nanmax(fleet_h) / np.nanmean(fleet_h))},
        "diurnal_fleet_demand_cores_by_hour": diurnal,
        "correlation_hourly_mean_cpu": corr_mean,
        "correlation_hourly_peak_cpu": corr_peak,
    }
    save_json(profile, res / "profile.json")

    w, x = corr_peak["within_subscription"], corr_peak["across_subscriptions"]
    md = [
        "# Step 1 - Azure 2019 sample profile", "",
        f"Kept {len(meta):,} of {n:,} VMs from {len(sub_names)} subscriptions over {days:.1f} days.", "",
        f"* Missing readings: {nan.mean():.3%} before cleaning, {still:.3%} after filling gaps of at most "
        f"{a.max_gap} readings; {(~keep).sum()} VMs dropped for more than {a.max_missing:.0%} missing.",
        f"* Median VM: mean CPU {np.nanmedian(mean_avg):.1f}%, 95th percentile {np.nanmedian(p95_avg):.1f}%, "
        f"99th percentile of 5-min peaks {np.nanmedian(p99_max):.1f}%.",
        f"* Fleet: mean utilisation of allocated cores {profile['utilisation_percent']['fleet_mean_utilisation']:.1f}%, "
        f"hourly peak-to-mean ratio {profile['utilisation_percent']['fleet_peak_to_mean']:.2f}.",
        f"* Hourly peak CPU correlation: within subscription mean {w.get('mean', float('nan')):.2f} "
        f"({w.get('share_above_0.5', 0):.0%} of pairs above 0.5) against {x.get('mean', float('nan')):.2f} "
        f"({x.get('share_above_0.5', 0):.0%}) across subscriptions.", "",
        f"Core buckets are taken at their label; the open '>24' bucket is set to {TOP_CORES} cores.",
    ]
    (res / "profile.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    plt = try_matplotlib()
    if plt is not None:
        fig, ax = plt.subplots(1, 3, figsize=(10.5, 2.9))
        ax[0].hist(mean_avg, bins=np.linspace(0, 60, 61), color="#3b6ea5")
        ax[0].set(xlabel="Mean CPU utilisation of VM (%)", ylabel="VMs", title="(a) Per-VM utilisation")
        ax[1].plot(range(24), diurnal, color="#3b6ea5", marker="o", ms=3)
        ax[1].set(xlabel="Hour of trace day", ylabel="Fleet demand (cores)", title="(b) Diurnal fleet demand")
        bins = np.linspace(-1, 1, 41)
        ax[2].hist(x_peak, bins=bins, density=True, alpha=0.6, color="#999999", label="Across subscriptions")
        ax[2].hist(w_peak, bins=bins, density=True, alpha=0.6, color="#c0504d", label="Within subscription")
        ax[2].set(xlabel="Correlation of hourly peak CPU", ylabel="Density", title="(c) Co-tenant correlation")
        ax[2].legend(frameon=False, fontsize=7)
        fig.tight_layout()
        fig.savefig(res / "profile.png", dpi=300)
        plt.close(fig)

    log("saving cleaned data")
    np.savez_compressed(DATA / f"{DATASET}_clean.npz", pct_avg=avg, pct_max=mx, cores=cores, mem=mem,
                        sub=sub_codes.astype(np.int32), cat=meta["cat"].astype(str).to_numpy(),
                        vmid=meta["vmid"].astype(str).to_numpy(), orig_idx=meta["idx"].to_numpy(np.int32))
    log(f"done: {res / 'profile.md'}")


if __name__ == "__main__":
    main()
