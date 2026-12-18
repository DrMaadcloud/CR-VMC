# Licences for the data and results

## Results (`results/`)

The simulation results, analysis tables, forecaster reports and trajectories in `results/` were produced by the
author and are released under the Creative Commons Attribution 4.0 International licence (CC BY 4.0,
https://creativecommons.org/licenses/by/4.0/). Please cite the article when you use them.

## Azure sample (`data/azure2019/`)

The VM identifiers, attributes and 5-minute CPU series are derived from the Microsoft Azure Public Dataset V2
(https://github.com/Azure/AzurePublicDataset), which is licensed under CC BY 4.0. The derived files are released
under the same licence. Attribution: Microsoft Azure Public Dataset V2 (2019 VM trace); E. Cortez et al.,
"Resource Central: Understanding and predicting workloads for improved resource management in large cloud
platforms", SOSP 2017. The forecasts in `sim/` were produced by the author with the code in `offline/`.

## Alibaba sample (`data/alibaba2018/`)

Only the identifiers and static attributes of the 4,731 sampled containers are included (container, application
and machine identifiers, CPU and memory limits). The usage series are not redistributed. They are rebuilt from the
Alibaba cluster-trace v2018 (https://github.com/alibaba/clusterdata), which Alibaba Group provides for research
use, with `data_extraction/run_alibaba_extraction.py`.

## SPECpower data

The power curves in `simulator/src/main/java/org/crvmc/HostPower.java` are taken from published
SPECpower_ssj2008 results 20210630-01113 and 20230829-01307 (https://www.spec.org/power_ssj2008/results/).
