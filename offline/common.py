"""Shared paths and helpers for the Paper 2 offline analysis (steps 1-3)."""
import json
import os
import time
import warnings
from pathlib import Path

import numpy as np

ROOT = Path(os.environ.get("CRVMC_ROOT", Path(__file__).resolve().parents[1]))   # package root (holds data/ and results/)
DATASET = os.environ.get("CRVMC_DATASET", "azure2019")    # azure2019 (main trace) or alibaba2018 (second trace)
DATA = ROOT / "data" / DATASET
RESULTS = ROOT / "results" / ("offline_check" if DATASET == "azure2019" else f"offline_check_{DATASET}")
STEPS_PER_HOUR = 12                                   # 5-minute readings
HOURS_PER_DAY = 24

# The Azure V2 VM table reports cores and memory in buckets. Values are taken at the bucket label;
# the open-ended top bucket (">24" cores, ">64" GB) is set to the values below and stated in every report.
TOP_CORES, TOP_MEM = 32, 128

warnings.filterwarnings("ignore", message="All-NaN slice encountered")
warnings.filterwarnings("ignore", message="Mean of empty slice")
warnings.filterwarnings("ignore", message="Degrees of freedom <= 0")


def log(msg):
    print(f"{time.strftime('%H:%M:%S')}  {msg}", flush=True)


def parse_bucket(series, top):
    s = series.astype(str).str.strip()
    return np.where(s.str.startswith(">"), top, np.floor(s.str.replace(">", "", regex=False).astype(float))).astype(np.float32)


def out_dir(name):
    d = RESULTS / name
    d.mkdir(parents=True, exist_ok=True)
    return d


def save_json(obj, path):
    def conv(o):
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, (np.floating,)):
            return float(o)
        if isinstance(o, np.ndarray):
            return o.tolist()
        raise TypeError(type(o))
    Path(path).write_text(json.dumps(obj, indent=2, default=conv))


def hourly(a, how):
    """Aggregate an (N, T) step series to (N, T // 12) hours with nan-aware max, mean or std."""
    n, t = a.shape
    h = a[:, : t // STEPS_PER_HOUR * STEPS_PER_HOUR].reshape(n, -1, STEPS_PER_HOUR)
    return {"max": np.nanmax, "mean": np.nanmean, "std": np.nanstd}[how](h, axis=2).astype(np.float32)


def conformal_quantile(scores, alpha):
    """Split-conformal quantile: the ceil((n+1)(1-alpha))-th smallest score; +inf when that rank exceeds n."""
    if alpha <= 0:
        return np.inf
    n = len(scores)
    r = int(np.ceil((n + 1) * (1 - alpha)))
    if r > n:
        return np.inf
    if r < 1:
        return -np.inf
    return float(np.partition(scores, r - 1)[r - 1])


def try_matplotlib():
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        plt.rcParams.update({"font.family": "serif", "font.size": 9, "axes.spines.top": False,
                             "axes.spines.right": False, "savefig.bbox": "tight"})
        return plt
    except Exception:
        log("matplotlib not available: figures skipped, tables still written")
        return None
