"""Prepare the Alibaba 2018 tuning-transfer input from the 'second' campaign.

Every run of the 'second' plan already records the overload rate on calibration day 5
(warm_window_overload_rate), so no extra simulation is needed: the campaign is split into
a 'main' file (all runs) and a 'tune' file (competitor runs only), which analyze_extra.py
then reads exactly as it reads the Azure plans 'main' and 'tune'.

Usage: python analysis/prepare_alibaba_tuning.py results/sim_alibaba2018 results/tuning_alibaba2018
Then:  python analysis/analyze_extra.py results/tuning_alibaba2018/main results/tuning_alibaba2018/extra
"""
import sys
from pathlib import Path
import pandas as pd


def main(src, dst):
    runs = pd.read_csv(Path(src) / "runs.csv")
    dst = Path(dst)
    (dst / "main").mkdir(parents=True, exist_ok=True)
    (dst / "extra").mkdir(parents=True, exist_ok=True)
    m = runs.copy(); m["experiment"] = "main"
    m.to_csv(dst / "main" / "runs.csv", index=False)
    t = runs[~runs.method.str.startswith("hl_")].copy(); t["experiment"] = "tune"
    t.to_csv(dst / "extra" / "runs.csv", index=False)
    print(f"{len(m)} runs -> main, {len(t)} competitor runs -> tune")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
