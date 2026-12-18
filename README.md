# CR-VMC: conformal risk-controlled virtual machine consolidation

Code, data and results for the article

> M. M. Khalil, *Conformal risk-controlled virtual machine consolidation: letting the operator set the overload
> risk*, submitted to the Journal of Network and Computer Applications, 2026.

CR-VMC lets a data-centre operator state the tolerated per-host overload probability α directly. A single
normalised score is calibrated on whole hosts with conformal prediction, and the resulting feasibility test bounds
the overload probability of every deployed host by α in finite samples; an adaptive variant extends the guarantee
to the delayed feedback of a real consolidation cycle. This repository contains everything needed to check the
results of the paper, re-run its simulations, or rebuild the whole study from the public traces.

## What is in this repository

| Folder | Contents |
|---|---|
| `data/azure2019/` | Identifiers and attributes of the 6,000 sampled Azure VMs (`azure2019_sample_meta.csv`) and the simulator input built from them (`sim/`: 5-minute demand, median and 90% quantile forecasts as compressed 16-bit arrays, VM list, metadata, MD5 checksums). |
| `data/alibaba2018/` | Identifiers and attributes of the 4,731 sampled Alibaba containers (`alibaba2018_sample_meta.csv`). The usage series themselves are not redistributed; `data_extraction/run_alibaba_extraction.py` rebuilds them from Alibaba's own download. |
| `results/` | Every simulation run of the paper, one row per run, and the analysis tables derived from them (see below). |
| `data_extraction/` | Streaming extraction of both samples from the public archives. |
| `offline/` | Cleaning and profile of the trace, the LightGBM quantile forecaster, the open-loop check and the simulator input. |
| `simulator/` | Java 17 simulator (source, Maven `pom.xml`, compiled `lib/crvmc-sim.jar` with the CloudSim Plus 8.5.7 libraries). |
| `analysis/` | Statistics and tables: validity, matched-risk comparison (Wilcoxon signed-rank with Holm correction, Vargha–Delaney A12), tuning transfer, calibration source, drift, decision time, CloudSim Plus agreement, power-model sensitivity. |
| `figures/` | `figures.py`, which draws Figs. 1–10 of the paper at 600 dpi from the files in `results/`. |
| `run_all.sh`, `run_all.bat` | The full pipeline in order (Linux/macOS and Windows). |

### Results and where they appear in the paper

| Folder | Runs | Paper |
|---|---|---|
| `results/offline_check/` | open-loop check, forecaster report and models | Sections 6.2 and 7.1, Fig. 3 |
| `results/sim/` | 2,283 closed-loop runs on Azure (plans `main`, `eta`, `scale`, `ram`), α trajectories, analysis | Sections 7.1–7.6, Tables 6–7, Figs. 4, 5, 7–9 |
| `results/sim_extra/` | 1,590 runs: competitors tuned on the calibration days, adaptive cap 5α | Section 7.3, Table 8, Fig. 6 |
| `results/sim_replay_full/` | 40 placements replayed as live migrations in CloudSim Plus | Section 7.6 |
| `results/sim_alibaba2018/`, `results/tuning_alibaba2018/` | 2,070 runs on Alibaba and their tuning-transfer analysis | Section 7.7, Table 11, Fig. 10 |
| `results/sim_power2/` | 1,710 runs with a second server power model | Section 7.2, Supplementary Tables S1–S3, Fig. S1 |

The columns of every `runs.csv` are documented by the code that writes them (`Sim.java`, `Campaign.java`); the
most used are `method`, `knob` (α, threshold, Γ or β), `seed` (one fleet), `window_overload_rate` (delivered risk),
`warm_window_overload_rate` (rate on the calibration days), `energy_kwh` and `active_hosts_mean`.

## Requirements

- Python 3.10 or newer: `pip install -r requirements.txt` (numpy, pandas, scipy, lightgbm, matplotlib, pillow).
- Java 17 or newer, for the simulations.
- Disk space: about 1 GB to re-run the simulations from the included data; about 40 GB to rebuild everything from
  the raw traces.

## Three ways to reproduce the results

**1. Tables and figures from the included results (minutes, Python only).**

```
python analysis/analyze_sim.py results/sim
python analysis/analyze_extra.py results/sim results/sim_extra
python analysis/analyze_sim.py results/sim_alibaba2018 --experiment second
python analysis/prepare_alibaba_tuning.py results/sim_alibaba2018 results/tuning_alibaba2018
python analysis/analyze_extra.py results/tuning_alibaba2018/main results/tuning_alibaba2018/extra
python analysis/replay_summary.py results/sim_replay_full
python analysis/analyze_power2.py results/sim_power2 results/sim results/sim_extra
python figures/figures.py --root .
```

**2. Re-run the Azure simulations from the included data (hours, Java).**

```
python data/unpack_data.py                       # decompresses data/azure2019/sim and checks the MD5 sums
java -cp "simulator/lib/*" org.crvmc.Campaign smoke data/azure2019/sim results/smoke        # 4 runs, a few minutes
java -Xmx8g -cp "simulator/lib/*" org.crvmc.Campaign main,eta,scale,ram data/azure2019/sim results/sim_rerun
java -Xmx8g -cp "simulator/lib/*" org.crvmc.Campaign tune,cap5 data/azure2019/sim results/sim_extra_rerun
java -Xmx8g -Dcrvmc.power=epyc -cp "simulator/lib/*" org.crvmc.Campaign power2 data/azure2019/sim results/sim_power2_rerun
```

Runs take about 9 s each on one core; the campaigns are multi-threaded and resume where they stopped. With the
default power model the simulator reproduces the archived runs exactly (for example, CR-VMC adaptive at α = 1% on
fleet 1: 1890.3303 kWh and a delivered rate of 0.010364).

**3. Rebuild everything from the raw public traces (days).** Run `run_all.sh` or `run_all.bat`. The stages are:

1. **Traces.** Azure days 1–30 and Alibaba days 1–8, 5-minute maximum and mean CPU.
2. **Offline stage.** Azure: days 1–14 train the forecaster (the last two for early stopping), days 15–21
   calibrate and warm up, days 22–30 are the test period. Alibaba: days 1–3, 4–5 and 6–8.
3. **Azure campaign:** 30 fleets of 3,000 VMs, hosts of 64 cores and 1 TB, α ∈ {0.5, 1, 2, 5}%, every baseline
   over its knob grid; then the tuning-transfer and cap plans.
4. **Alibaba campaign:** 30 fleets of 2,000 containers, hosts of 64 cores and 2 TB; and the power-model study.
5. **CloudSim Plus replay:** 10 fleets of 1,000 VMs over the 9 test days.
6. **Analysis and figures.**

## Simulator

| Class | Role |
|---|---|
| `Sim` | Controller and accounting: 300 s cycle, overload test of each method, MMT selection, power-aware best-fit decreasing placement, power-aware underload evacuation, host-level conformal calibration (static, rolling, adaptive), energy, SLA and migration accounting. |
| `Spec` | One run: method, knob (α, β, threshold, Γ), seed, fleet size, step size η, cap multiplier, host memory (`-Dcrvmc.hostRamGb`). |
| `Campaign` | Experiment plans and the resumable multi-threaded runner. Plans: `main`, `eta`, `scale`, `ram`, `tune`, `cap5`, `power2` (Azure), `second` (Alibaba), `smoke` and `pilot`. |
| `Data` | Reader for the simulator input written by `offline/s4_step_forecasts.py`. |
| `HostPower` | SPECpower_ssj2008 power curves, chosen with `-Dcrvmc.power`: `inspur` (default; Inspur NF5180M6, 2 × Intel Xeon Platinum 8352Y, result 20210630-01113) or `epyc` (Supermicro AS-1115SV-WTNRT, 1 × AMD EPYC 8534PN, result 20230829-01307). |
| `Replay` | Executes the engine's placements as CloudSim Plus 8.5.7 live migrations and reports both accountings. |
| `TrajCap` | Writes the α_t trajectories with caps 2α and 5α used in Fig. 8. |

Methods: `hl_adaptive`, `hl_static`, `hl_rolling` (CR-VMC variants), `hl_groups_sub`, `hl_groups_rand`
(calibration on co-tenant or random groups), `gauss` (Gaussian chance constraint), `vm_conf` (summed per-VM
conformal bounds), `point` (point forecast with headroom), `gamma` (Γ-robust), `thr`, `mad`, `lr` (reactive
detectors) and `oracle`.

Fixed settings: u_max = 1, 300 s cycle, one-hour window (K = 12 readings), adaptive step η = 0.002, cap
ᾱ = min(0.5, 2α), delay d = K − 1 = 11, calibration scores from the deployed hosts of the last 7 days, memory as a
hard limit, migration time = memory / 5 Gbit/s, PDM degradation 10%. The CloudSim Plus replay gives hosts four
times their memory (`Replay.RAM_HEADROOM`), because CloudSim Plus holds a migrating VM's memory on both hosts; the
engine has already enforced the real limit.

To rebuild the jar: `cd simulator && mvn package` and copy `target/crvmc-sim.jar` into `lib/`.

## Licences

- **Code** (everything outside `data/` and `results/`): GNU General Public License v3.0, see `LICENSE`. The
  bundled CloudSim Plus libraries are also GPL-3.0.
- **Data and results**: see `LICENSE-DATA.md`. Results are released under CC BY 4.0; the Azure-derived data keep the
  CC BY 4.0 licence of the Azure Public Dataset; the Alibaba files contain identifiers only.

## Data sources

- Microsoft Azure Public Dataset V2 (2019): https://github.com/Azure/AzurePublicDataset (CC BY 4.0).
- Alibaba cluster-trace v2018: https://github.com/alibaba/clusterdata
- SPECpower_ssj2008 results 20210630-01113 and 20230829-01307: https://www.spec.org/power_ssj2008/results/

## How to cite

Please cite the article (see `CITATION.cff`). Contact: Maad Modher Khalil, Department of Computer Science,
University of Diyala, Iraq, maadalomar@gmail.com.
