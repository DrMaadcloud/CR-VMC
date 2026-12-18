@echo off
rem Reproduces the whole study (Windows). Each stage resumes if restarted.
rem Requirements: Python 3.10+ (numpy, pandas, scipy, lightgbm, matplotlib, pillow), Java 17+ on PATH.
cd /d "%~dp0"
set PY=python
where python >nul 2>nul || set PY=py
set "CP=simulator\lib\*"

rem 1. Traces (downloaded from the public archives, streamed; nothing large is kept)
%PY% data_extraction\run_azure_extraction.py || goto :fail
%PY% data_extraction\run_alibaba_extraction.py || goto :fail

rem 2. Offline stage: cleaning, forecaster, open-loop check, simulator input
%PY% offline\s1_clean_profile.py || goto :fail
%PY% offline\s2_forecaster.py || goto :fail
%PY% offline\s3_coverage_check.py || goto :fail
%PY% offline\s4_step_forecasts.py || goto :fail
set "CRVMC_DATASET=alibaba2018"
%PY% offline\s1_clean_profile.py || goto :fail
%PY% offline\s4_step_forecasts.py --train-days 3 --valid-days 1 --cal-days 2 || goto :fail
set "CRVMC_DATASET="

rem 3. Closed-loop simulation, Azure 2019
java -Xmx8g -cp "%CP%" org.crvmc.Campaign main,eta,scale,ram data\azure2019\sim results\sim || goto :fail
java -Xmx8g -cp "%CP%" org.crvmc.Campaign tune,cap5 data\azure2019\sim results\sim_extra || goto :fail
java -Xmx4g -cp "%CP%" org.crvmc.TrajCap data\azure2019\sim results\sim\trajectories || goto :fail

rem 4. Closed-loop simulation, Alibaba 2018 (2 TB hosts)
java -Xmx8g -Dcrvmc.hostRamGb=2048 -cp "%CP%" org.crvmc.Campaign second data\alibaba2018\sim results\sim_alibaba2018 || goto :fail

rem 4b. Power-model sensitivity: the main grid on a second server (Supermicro AS-1115SV-WTNRT, AMD EPYC 8534PN)
java -Xmx8g -Dcrvmc.power=epyc -cp "%CP%" org.crvmc.Campaign power2 data\azure2019\sim results\sim_power2 || goto :fail

rem 5. CloudSim Plus replay: 10 fleets x 9 test days (args: data out testDays fleetSize fleets firstSeed)
java -Xmx4g -cp "%CP%" org.crvmc.Replay data\azure2019\sim results\sim_replay_full\fleets_from_1 9 1000 5 1 || goto :fail
java -Xmx4g -cp "%CP%" org.crvmc.Replay data\azure2019\sim results\sim_replay_full\fleets_from_6 9 1000 5 6 || goto :fail

rem 6. Statistics, tables and figures
%PY% analysis\analyze_sim.py results\sim || goto :fail
%PY% analysis\analyze_extra.py results\sim results\sim_extra || goto :fail
%PY% analysis\prepare_alibaba_tuning.py results\sim_alibaba2018 results\tuning_alibaba2018 || goto :fail
%PY% analysis\analyze_extra.py results\tuning_alibaba2018\main results\tuning_alibaba2018\extra || goto :fail
%PY% analysis\replay_summary.py results\sim_replay_full results\sim_replay_full\summary.json || goto :fail
%PY% analysis\analyze_power2.py results\sim_power2 results\sim results\sim_extra || goto :fail
%PY% figures\figures.py --root . || goto :fail

echo All stages finished.
exit /b 0
:fail
echo Stopped with an error.
exit /b 1
