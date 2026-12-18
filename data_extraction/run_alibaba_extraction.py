#!/usr/bin/env python3
"""Resumable extraction of the Paper 2 second trace: Alibaba cluster-trace-v2018 (online containers).

Selection rule (mirrors the Azure sample): containers that are present for the whole trace; deployment
units (app_du, the tenant-like grouping of the trace) are visited in random order (seed 20261022) and at
most CAP containers are kept per app_du, so co-located members of one application stay together.

Steps (each one is skipped if its output already exists, so the script can be stopped and restarted):
  1. download container_meta.tar.gz (2.4 MB) and container_usage.tar.gz (28 GB) with resume and SHA-256 check
  2. choose candidate containers from container_meta                -> candidates.csv
  3. stream container_usage once (no full extraction to disk) and keep, for every candidate, the maximum
     and the mean CPU utilisation in each 5-minute step                 -> candidates_usage.npz
  4. keep candidates with at most 5% empty steps, then select N        -> alibaba2018_sample.npz,
                                                                           alibaba2018_sample_meta.csv,
                                                                           summary.json, DONE
The 28 GB archive can be deleted afterwards (step 3 writes everything that is needed).

Usage (from the Paper2_ConformalVMC folder):
    python code/run_alibaba_extraction.py
Requires Python 3.9+ with numpy and pandas.
"""
import argparse, hashlib, io, json, sys, tarfile, time, urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

URL = "http://aliopentrace.oss-cn-beijing.aliyuncs.com/v2018Traces/"
FILES = {"container_meta.tar.gz": "febd75e693d1f208a8941395e7faa7e466e50d21c256eff12a815b7e2fa2053f",
         "container_usage.tar.gz": "b4bd3b1b82f5407c1b0dd47fe736ff5152c4b016a9c30cb26f988e2d1c5e5031"}
META_COLS = ["container_id", "machine_id", "time_stamp", "app_du", "status", "cpu_request", "cpu_limit", "mem_size"]
USAGE_COLS = ["container_id", "machine_id", "time_stamp", "cpu_util_percent", "mem_util_percent", "cpi", "mem_gps",
              "mpki", "net_in", "net_out", "disk_io_percent"]
STEP_S, T, SEED = 300, 2880, 20261022          # room for 10 days of 5-minute steps; cropped to the observed span
N_CAND_FACTOR = 2                              # candidates per final container (coverage is unknown in advance)


def log(out, msg):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {msg}"
    print(line, flush=True)
    with open(out / "extraction_log.txt", "a", encoding="utf-8") as f:
        f.write(line + "\n")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()


def download(name, out, tries=50):
    dest = out / "raw" / name
    if dest.exists():
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".tmp")
    for attempt in range(1, tries + 1):
        try:
            have = tmp.stat().st_size if tmp.exists() else 0
            hdr = {"User-Agent": "paper2-alibaba-extraction", **({"Range": f"bytes={have}-"} if have else {})}
            with urllib.request.urlopen(urllib.request.Request(URL + name, headers=hdr), timeout=120) as r:
                total = have + int(r.headers.get("Content-Length", 0))
                mode = "ab" if have and r.status == 206 else "wb"
                if mode == "wb": have = 0
                t0, last = time.time(), time.time()
                with open(tmp, mode) as f:
                    while True:
                        chunk = r.read(1 << 22)
                        if not chunk:
                            break
                        f.write(chunk); have += len(chunk)
                        if time.time() - last > 60:
                            log(out, f"  {name}: {have / 1e9:.2f} of {total / 1e9:.2f} GB")
                            last = time.time()
            log(out, f"checking {name} ...")
            if sha256(tmp) != FILES[name]:
                log(out, f"{name}: checksum mismatch, downloading again"); tmp.unlink(); continue
            tmp.replace(dest)
            log(out, f"downloaded {name}")
            return dest
        except Exception as e:
            log(out, f"{name}: attempt {attempt} interrupted ({e}); resuming in {min(300, 10 * attempt)} s")
            time.sleep(min(300, 10 * attempt))
    raise RuntimeError(f"download of {name} failed")


class _Plain(io.RawIOBase):
    """Forward-only reader around a streamed tar member (pandas needs .seekable() to answer False)."""
    def __init__(self, f): self.f = f
    def readable(self): return True
    def seekable(self): return False
    def readinto(self, b):
        data = self.f.read(len(b)); n = len(data); b[:n] = data; return n


def read_tar_csv(path, names, **kw):
    """Yield DataFrame chunks of the (single) CSV inside a .tar.gz without extracting it to disk."""
    with tarfile.open(path, "r|gz") as tar:
        for m in tar:
            if not m.isfile():
                continue
            f = io.BufferedReader(_Plain(tar.extractfile(m)), 1 << 24)
            yield from pd.read_csv(f, header=None, names=names, **kw)
            return


def choose_candidates(out, n, cap):
    path = out / "candidates.csv"
    if path.exists():
        return pd.read_csv(path)
    meta = pd.concat(read_tar_csv(download("container_meta.tar.gz", out), META_COLS, chunksize=1_000_000))
    meta.to_csv(out / "container_meta_all.csv.gz", index=False)
    g = meta.sort_values("time_stamp").groupby("container_id")
    c = g.agg(app_du=("app_du", "last"), cpu_request=("cpu_request", "last"), cpu_limit=("cpu_limit", "last"),
              mem_size=("mem_size", "last"), first_ts=("time_stamp", "min"), machine_id=("machine_id", "last"),
              status=("status", "last"), n_events=("status", "size")).reset_index()
    log(out, f"container_meta time stamps: min {meta.time_stamp.min()}, median {meta.time_stamp.median()}, max {meta.time_stamp.max()}")
    c = c[c.cpu_request > 0]
    early = c[c.first_ts <= c.first_ts.min() + 3600]              # present from the start of the trace
    if len(early) >= N_CAND_FACTOR * n:
        c = early
    rng = np.random.default_rng(SEED)
    apps = np.array(sorted(c["app_du"].unique().tolist()), dtype=object)
    rng.shuffle(apps)
    keep, total = [], 0
    for a in apps:
        g = c[c["app_du"] == a].sort_values("container_id")
        take = g.iloc[rng.permutation(len(g))[:2 * cap]]          # spare members for the coverage filter
        keep.append(take); total += len(take)
        if total >= N_CAND_FACTOR * n:
            break
    cand = pd.concat(keep).reset_index(drop=True)
    cand.to_csv(path, index=False)
    log(out, f"{len(meta):,} meta rows, {len(c):,} containers present from the start in {c['app_du'].nunique():,} app_du; "
             f"{len(cand):,} candidates from {cand['app_du'].nunique():,} app_du")
    return cand


def aggregate_usage(out, cand):
    path = out / "candidates_usage.npz"
    if path.exists():
        return dict(np.load(path))
    usage = download("container_usage.tar.gz", out)
    n = len(cand)
    idx = pd.Series(np.arange(n), index=cand.container_id.values)
    mx = np.full((n, T), -1, np.int16); sm = np.zeros((n, T), np.float32); cnt = np.zeros((n, T), np.uint16)
    rows = kept = 0; t0 = time.time(); last = t0; tmax = 0.0
    for ch in read_tar_csv(usage, USAGE_COLS, usecols=["container_id", "time_stamp", "cpu_util_percent"],
                           chunksize=5_000_000, dtype={"container_id": str, "time_stamp": np.float64, "cpu_util_percent": np.float32}):
        rows += len(ch)
        i = ch["container_id"].map(idx)
        ok = i.notna().to_numpy() & ch["cpu_util_percent"].notna().to_numpy()
        if ok.any():
            ii = i.to_numpy()[ok].astype(np.int64)
            ts = ch["time_stamp"].to_numpy()[ok]
            tmax = max(tmax, float(ts.max()))
            jj = (ts // STEP_S).astype(np.int64)
            u = np.clip(ch["cpu_util_percent"].to_numpy()[ok], 0, 100)
            m = (jj >= 0) & (jj < T)
            ii, jj, u = ii[m], jj[m], u[m]
            np.maximum.at(mx, (ii, jj), u.astype(np.int16))
            np.add.at(sm, (ii, jj), u); np.add.at(cnt, (ii, jj), 1)
            kept += len(ii)
        if time.time() - last > 120:
            log(out, f"  usage: {rows / 1e6:,.0f} M rows read, {kept / 1e6:,.1f} M kept, {(time.time() - t0) / 60:.0f} min")
            last = time.time()
    avg = np.where(cnt > 0, sm / np.maximum(cnt, 1), np.nan).astype(np.float32)
    mxf = np.where(mx >= 0, mx, np.nan).astype(np.float32)
    np.savez_compressed(path, max=mxf, avg=avg, samples=cnt)
    log(out, f"usage aggregated: {rows:,} rows, {kept:,} kept, last time stamp {tmax:.0f} s, {(time.time() - t0) / 60:.0f} min")
    return {"max": mxf, "avg": avg, "samples": cnt}


def finalise(out, cand, U, n, cap):
    cov = (~np.isnan(U["max"])).mean(axis=0)                     # share of candidates observed in each step
    on = np.flatnonzero(cov >= 0.5 * cov.max())
    j0 = int(on[0]); days = (int(on[-1]) + 1 - j0) // 288
    j1 = j0 + 288 * days
    U = {k: v[:, j0:j1] for k, v in U.items()}
    log(out, f"observed span: steps {j0}..{j1 - 1} ({days} whole days)")
    miss = np.isnan(U["max"]).mean(axis=1)
    ok = cand.assign(miss=miss)[miss <= 0.05]
    rng = np.random.default_rng(SEED + 1)
    apps = np.array(sorted(ok["app_du"].unique().tolist()), dtype=object); rng.shuffle(apps)
    sel = []
    for a in apps:
        g = ok[ok["app_du"] == a].sort_values("container_id")
        sel.append(g.iloc[rng.permutation(len(g))[:cap]])
        if sum(len(x) for x in sel) >= n:
            break
    s = pd.concat(sel).iloc[:n]
    rows = s.index.to_numpy()
    meta = pd.DataFrame({"vmid": s.container_id.values, "sub": s.app_du.values,
                         "cores": s.cpu_request.values / 100.0, "cpu_limit_cores": s.cpu_limit.values / 100.0,
                         "mem": s.mem_size.values, "cat": "container", "machine_id": s.machine_id.values})
    meta.to_csv(out / "alibaba2018_sample_meta.csv", index_label="idx")
    np.savez_compressed(out / "alibaba2018_sample.npz", max=U["max"][rows], avg=U["avg"][rows], step_s=STEP_S)
    summary = {"containers": int(len(meta)), "app_du": int(meta["sub"].nunique()),
               "max_per_app_du": int(meta.groupby("sub").size().max()), "steps": j1 - j0, "step_seconds": STEP_S,
               "candidates": int(len(cand)), "candidates_with_coverage": int(len(ok)),
               "missing_share": round(float(np.isnan(U["max"][rows]).mean()), 6),
               "first_step": j0, "days": days,
               "cores_distribution": {str(k): int(v) for k, v in meta.cores.value_counts().sort_index().items()},
               "request_equals_limit_share": round(float((meta.cores == meta.cpu_limit_cores).mean()), 4),
               "seed": SEED, "finished": time.strftime("%Y-%m-%d %H:%M:%S")}
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    (out / "DONE").write_text("ok\n")
    log(out, "finished: " + json.dumps(summary))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--n", type=int, default=6000)
    ap.add_argument("--cap", type=int, default=40)
    ap.add_argument("--out", default=str(Path(__file__).resolve().parents[1] / "data" / "alibaba2018"))
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / "DONE").exists():
        print("Already finished; see", out / "summary.json"); return
    log(out, "start")
    cand = choose_candidates(out, a.n, a.cap)
    U = aggregate_usage(out, cand)
    finalise(out, cand, U, a.n, a.cap)


if __name__ == "__main__":
    sys.exit(main())
