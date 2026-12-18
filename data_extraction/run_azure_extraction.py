#!/usr/bin/env python3
"""Resumable extraction of the Paper 2 Azure sample (Azure Public Dataset V2, 2019).

Selection is identical to code/extract_azure.py (same rule, same seed 20261022): VMs that live through
the whole 30-day trace; subscriptions are visited in random order and at most CAP VMs are kept per
subscription until N VMs are reached, so co-tenant VMs stay together.

Steps (each one is skipped if its output already exists, so the script can be stopped and restarted):
  1. download the VM table and select the sample      -> azure2019_sample_meta.csv
  2. stream each of the 195 CPU-reading files and keep only the sampled VMs
                                                       -> parts/part_###.npz (one per reading file)
  3. assemble the parts                               -> azure2019_sample.npz, summary.json, DONE

Nothing large is kept on disk: reading files are decompressed on the fly and discarded.

Usage (from the Paper2_ConformalVMC folder):
    python code/run_azure_extraction.py                 # defaults: N=6000, CAP=40, 3 parallel downloads
    python code/run_azure_extraction.py --workers 4
Requires Python 3.9+ with numpy and pandas.
"""
import argparse, gzip, io, json, os, re, sys, time, urllib.request
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd

BASE = "https://github.com/Azure/AzurePublicDataset/releases/download/dataset-v2/"
VMTABLE_URL = BASE + "trace_data_vmtable_vmtable.csv.gz"
READING_URL = BASE + "trace_data_vm_cpu_readings_vm_cpu_readings-file-{k}-of-195.csv.gz"
N_FILES, T, STEP_S, SEED = 195, 8640, 300, 20261022
VM_COLS = ["vmid", "sub", "dep", "created", "deleted", "maxcpu", "avgcpu", "p95", "cat", "cores", "mem"]


def log(out, msg):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {msg}"
    print(line, flush=True)
    with open(out / "extraction_log.txt", "a", encoding="utf-8") as f:
        f.write(line + "\n")


def open_url(url, timeout=120):
    req = urllib.request.Request(url, headers={"User-Agent": "paper2-azure-extraction"})
    return urllib.request.urlopen(req, timeout=timeout)


def download(url, dest, out, tries=5):
    """Download to dest via a .tmp file; resumes a partial .tmp with an HTTP Range request."""
    if dest.exists():
        return
    tmp = dest.with_suffix(dest.suffix + ".tmp")
    for attempt in range(1, tries + 1):
        try:
            have = tmp.stat().st_size if tmp.exists() else 0
            req = urllib.request.Request(url, headers={"User-Agent": "paper2-azure-extraction",
                                                       **({"Range": f"bytes={have}-"} if have else {})})
            with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "ab" if have and r.status == 206 else "wb") as f:
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    f.write(chunk)
            tmp.replace(dest)
            return
        except Exception as e:  # network hiccup: wait and resume
            log(out, f"download {dest.name} attempt {attempt} failed: {e}")
            time.sleep(10 * attempt)
    raise RuntimeError(f"could not download {url}")


def select_sample(out, n, cap):
    meta_path = out / "azure2019_sample_meta.csv"
    if meta_path.exists():
        return pd.read_csv(meta_path)
    vt = out / "vmtable.csv.gz"
    log(out, "downloading VM table")
    download(VMTABLE_URL, vt, out)
    t = pd.read_csv(vt, names=VM_COLS, header=None)
    end = t.deleted.max()
    full = t[(t.created <= 0) & (t.deleted >= end - 300)]
    log(out, f"VM table: {len(t):,} VMs, {len(full):,} run the full 30 days")
    rng = np.random.default_rng(SEED)
    subs = np.array(full["sub"].unique().tolist(), dtype=object)  # plain array: identical shuffle on every pandas version
    rng.shuffle(subs)
    pick, total = [], 0
    for s in subs:
        g = full[full["sub"] == s]
        if len(g) > cap:
            g = g.sample(cap, random_state=int(rng.integers(1e9)))
        pick.append(g); total += len(g)
        if total >= n:
            break
    meta = pd.concat(pick).head(n).reset_index(drop=True)
    meta.drop(columns=["created", "deleted"]).to_csv(meta_path, index_label="idx")
    log(out, f"sample selected: {len(meta):,} VMs from {meta['sub'].nunique():,} subscriptions "
             f"(max {meta.groupby('sub').size().max()} per subscription)")
    return pd.read_csv(meta_path)


def process_file(k, out_dir, vmids, tries=5):
    """Stream reading file k and keep the sampled VMs' rows. Runs in a worker process."""
    out = Path(out_dir)
    part = out / "parts" / f"part_{k:03d}.npz"
    if part.exists():
        return k, -1, 0.0
    idx = {v: i for i, v in enumerate(vmids)}
    url = READING_URL.format(k=k)
    for attempt in range(1, tries + 1):
        t0 = time.time()
        ii, jj, mx, av = [], [], [], []
        try:
            with open_url(url, timeout=300) as r:
                text = io.TextIOWrapper(gzip.GzipFile(fileobj=r), encoding="ascii", newline="")
                for line in text:
                    ts, vm, rest = line.split(",", 2)
                    i = idx.get(vm)
                    if i is None:
                        continue
                    j = int(ts) // STEP_S
                    if j >= T:
                        continue
                    _, a, b = rest.rstrip("\r\n").split(",")  # min, max, avg
                    ii.append(i); jj.append(j); mx.append(float(a)); av.append(float(b))
            tmp = part.with_name(part.stem + ".tmp.npz")
            np.savez_compressed(tmp, i=np.array(ii, np.int32), j=np.array(jj, np.int32),
                                max=np.array(mx, np.float32), avg=np.array(av, np.float32))
            tmp.replace(part)
            return k, len(ii), time.time() - t0
        except Exception as e:
            log(out, f"file {k} attempt {attempt} failed: {e}")
            time.sleep(15 * attempt)
    raise RuntimeError(f"reading file {k} failed {tries} times")


def assemble(out, meta):
    n = len(meta)
    avg = np.full((n, T), np.nan, np.float32); mx = np.full((n, T), np.nan, np.float32)
    rows = 0
    for k in range(1, N_FILES + 1):
        p = np.load(out / "parts" / f"part_{k:03d}.npz")
        avg[p["i"], p["j"]] = p["avg"]; mx[p["i"], p["j"]] = p["max"]; rows += len(p["i"])
    np.savez_compressed(out / "azure2019_sample.npz", avg=avg, max=mx, step_s=STEP_S)
    miss = np.isnan(avg)
    summary = {
        "vms": n, "subscriptions": int(meta["sub"].nunique()),
        "max_vms_per_subscription": int(meta.groupby("sub").size().max()),
        "steps_per_vm": T, "step_seconds": STEP_S, "rows_kept": rows,
        "missing_share": round(float(miss.mean()), 6),
        "vms_with_any_gap": int(miss.any(axis=1).sum()),
        "vms_missing_over_5pct": int((miss.mean(axis=1) > 0.05).sum()),
        "seed": SEED, "finished": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    (out / "DONE").write_text("ok\n")
    log(out, "assembled: " + json.dumps(summary))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--n", type=int, default=6000)
    ap.add_argument("--cap", type=int, default=40)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--out", default=str(Path(__file__).resolve().parents[1] / "data" / "azure2019"))
    a = ap.parse_args()
    out = Path(a.out); (out / "parts").mkdir(parents=True, exist_ok=True)
    if (out / "DONE").exists():
        print("Already finished; see", out / "summary.json"); return
    meta = select_sample(out, a.n, a.cap)
    todo = [k for k in range(1, N_FILES + 1) if not (out / "parts" / f"part_{k:03d}.npz").exists()]
    log(out, f"{N_FILES - len(todo)} of {N_FILES} reading files already done; {len(todo)} to go "
             f"with {a.workers} parallel downloads")
    done, t_start = N_FILES - len(todo), time.time()
    vmids = list(meta.vmid)
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        futs = {ex.submit(process_file, k, str(out), vmids): k for k in todo}
        for f in as_completed(futs):
            k, kept, secs = f.result()
            done += 1
            rate = (time.time() - t_start) / max(1, done - (N_FILES - len(todo)))
            eta_h = rate * (N_FILES - done) / 3600
            log(out, f"file {k:3d} done ({kept:,} rows, {secs:.0f} s)  progress {done}/{N_FILES}  ETA ~{eta_h:.1f} h")
    assemble(out, meta)


if __name__ == "__main__":
    sys.exit(main())
