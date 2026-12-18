#!/usr/bin/env bash
# Reproduces the whole study (Linux/macOS). Each stage resumes if restarted.
# Requirements: Python 3.10+ (numpy, pandas, scipy, lightgbm, matplotlib, pillow), Java 17+.
# Runtime: data download and extraction several hours; Azure campaign about 1-2 days on 8 cores.
set -euo pipefail
cd "$(dirname "$0")"
CP="simulator/lib/*"
PY=${PY:-python3}

# 1. Traces (downloaded from the public archives, streamed; nothing large is kept)
$PY data_extraction/run_azure_extraction.py
$PY data_extraction/run_alibaba_extraction.py

# 2. Offline stage: cleaning, forecaster, open-loop check, simulator input
$PY offline/s1_clean_profile.py
$PY offline/s2_forecaster.py
$PY offline/s3_coverage_check.py
$PY offline/s4_step_forecasts.py
CRVMC_DATASET=alibaba2018 $PY offline/s1_clean_profile.py
CRVMC_DATASET=alibaba2018 $PY offline/s4_step_forecasts.py --train-days 3 --valid-days 1 --cal-days 2

# 3. Closed-loop simulation, Azure 2019
java -Xmx8g -cp "$CP" org.crvmc.Campaign main,eta,scale,ram data/azure2019/sim results/sim
java -Xmx8g -cp "$CP" org.crvmc.Campaign tune,cap5 data/azure2019/sim results/sim_extra
java -Xmx4g -cp "$CP" org.crvmc.TrajCap data/azure2019/sim results/sim/trajectories

# 4. Closed-loop simulation, Alibaba 2018 (2 TB hosts)
java -Xmx8g -Dcrvmc.hostRamGb=2048 -cp "$CP" org.crvmc.Campaign second data/alibaba2018/sim results/sim_alibaba2018

# 4b. Power-model sensitivity: the main grid on a second server (Supermicro AS-1115SV-WTNRT, AMD EPYC 8534PN)
java -Xmx8g -Dcrvmc.power=epyc -cp "$CP" org.crvmc.Campaign power2 data/azure2019/sim results/sim_power2

# 5. CloudSim Plus replay: 10 fleets x 9 test days (args: data out testDays fleetSize fleets firstSeed)
java -Xmx4g -cp "$CP" org.crvmc.Replay data/azure2019/sim results/sim_replay_full/fleets_from_1 9 1000 5 1
java -Xmx4g -cp "$CP" org.crvmc.Replay data/azure2019/sim results/sim_replay_full/fleets_from_6 9 1000 5 6

# 6. Statistics, tables and figures
$PY analysis/analyze_sim.py results/sim
$PY analysis/analyze_extra.py results/sim results/sim_extra
$PY analysis/prepare_alibaba_tuning.py results/sim_alibaba2018 results/tuning_alibaba2018
$PY analysis/analyze_extra.py results/tuning_alibaba2018/main results/tuning_alibaba2018/extra
$PY analysis/replay_summary.py results/sim_replay_full results/sim_replay_full/summary.json
$PY analysis/analyze_power2.py results/sim_power2 results/sim results/sim_extra
$PY figures/figures.py --root .
