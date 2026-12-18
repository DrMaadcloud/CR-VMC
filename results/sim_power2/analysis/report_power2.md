# Power-model sensitivity (30 paired fleets of 3,000 VMs)

Same fleets, seeds, controller and knob grids as the paper; only the host power curve differs.

## Validity of CR-VMC on both servers

| server | method | alpha | rate | ci95_low | ci95_high | share_fleets_above_alpha | energy_kwh | active_hosts |
|---|---|---|---|---|---|---|---|---|
| epyc | hl_adaptive | 0.005 | 0.0035 | 0.0032 | 0.0039 | 0.03 | 960 | 28.8 |
| inspur | hl_adaptive | 0.005 | 0.0032 | 0.0027 | 0.0037 | 0.13 | 2136 | 28.7 |
| epyc | hl_adaptive | 0.010 | 0.0076 | 0.0070 | 0.0082 | 0.03 | 941 | 27.5 |
| inspur | hl_adaptive | 0.010 | 0.0065 | 0.0056 | 0.0074 | 0.07 | 2115 | 27.2 |
| epyc | hl_adaptive | 0.020 | 0.0164 | 0.0155 | 0.0173 | 0.03 | 926 | 26.2 |
| inspur | hl_adaptive | 0.020 | 0.0139 | 0.0125 | 0.0153 | 0.00 | 2109 | 26.0 |
| epyc | hl_adaptive | 0.050 | 0.0441 | 0.0432 | 0.0450 | 0.00 | 907 | 24.5 |
| inspur | hl_adaptive | 0.050 | 0.0377 | 0.0354 | 0.0399 | 0.00 | 2117 | 24.2 |
| epyc | hl_static | 0.005 | 0.0020 | 0.0017 | 0.0024 | 0.00 | 975 | 30.0 |
| inspur | hl_static | 0.005 | 0.0026 | 0.0019 | 0.0033 | 0.17 | 2147 | 29.6 |
| epyc | hl_static | 0.010 | 0.0040 | 0.0033 | 0.0046 | 0.00 | 955 | 28.5 |
| inspur | hl_static | 0.010 | 0.0042 | 0.0033 | 0.0051 | 0.00 | 2124 | 28.2 |
| epyc | hl_static | 0.020 | 0.0096 | 0.0085 | 0.0107 | 0.00 | 937 | 27.1 |
| inspur | hl_static | 0.020 | 0.0080 | 0.0067 | 0.0093 | 0.00 | 2111 | 27.0 |
| epyc | hl_static | 0.050 | 0.0273 | 0.0245 | 0.0300 | 0.00 | 916 | 25.2 |
| inspur | hl_static | 0.050 | 0.0209 | 0.0180 | 0.0238 | 0.00 | 2108 | 25.2 |

## Energy at matched risk (competitor minus CR-VMC adaptive, % of competitor; Holm-corrected)

| server | alpha | competitor | seeds_in_range | competitor_energy_kwh | ref_energy_kwh | energy_saving_pct | p_holm | A12_competitor_gt_ref |
|---|---|---|---|---|---|---|---|---|
| epyc | 0.005 | gamma | 8 | 965 | 949 | +1.67 | 0.086 | 0.59 |
| inspur | 0.005 | gamma | 9 | 2166 | 2153 | +0.57 | 1 | 0.54 |
| epyc | 0.005 | gauss | 10 | 965 | 961 | +0.45 | 0.52 | 0.57 |
| inspur | 0.005 | gauss | 11 | 2128 | 2129 | -0.06 | 1 | 0.51 |
| epyc | 0.005 | hl_static | 30 | 959 | 960 | -0.11 | 1 | 0.50 |
| inspur | 0.005 | hl_static | 22 | 2170 | 2168 | +0.09 | 1 | 0.50 |
| epyc | 0.005 | lr | 18 | 990 | 989 | -0.22 | 1 | 0.50 |
| inspur | 0.005 | lr | 19 | 2164 | 2167 | -0.22 | 1 | 0.48 |
| epyc | 0.005 | mad | 0 | nan | nan | +nan | nan | nan |
| inspur | 0.005 | mad | 0 | nan | nan | +nan | nan | nan |
| epyc | 0.005 | point | 30 | 961 | 960 | +0.11 | 1 | 0.50 |
| inspur | 0.005 | point | 30 | 2142 | 2136 | +0.25 | 1 | 0.51 |
| epyc | 0.005 | thr | 30 | 1005 | 960 | +4.16 | 0.012 | 0.61 |
| inspur | 0.005 | thr | 30 | 2231 | 2136 | +4.11 | 0.011 | 0.60 |
| epyc | 0.005 | vm_conf | 10 | 980 | 975 | +0.51 | 0.25 | 0.57 |
| inspur | 0.005 | vm_conf | 13 | 2157 | 2151 | +0.25 | 1 | 0.52 |
| epyc | 0.010 | gamma | 0 | nan | nan | +nan | nan | nan |
| inspur | 0.010 | gamma | 0 | nan | nan | +nan | nan | nan |
| epyc | 0.010 | gauss | 0 | nan | nan | +nan | nan | nan |
| inspur | 0.010 | gauss | 3 | 2232 | 2221 | +0.47 | nan | 0.78 |
| epyc | 0.010 | hl_static | 30 | 942 | 941 | +0.01 | 1 | 0.50 |
| inspur | 0.010 | hl_static | 30 | 2116 | 2115 | +0.05 | 1 | 0.50 |
| epyc | 0.010 | lr | 26 | 946 | 948 | -0.26 | 1 | 0.49 |
| inspur | 0.010 | lr | 26 | 2165 | 2155 | +0.45 | 1 | 0.53 |
| epyc | 0.010 | mad | 0 | nan | nan | +nan | nan | nan |
| inspur | 0.010 | mad | 0 | nan | nan | +nan | nan | nan |
| epyc | 0.010 | point | 30 | 935 | 941 | -0.69 | 0.0021 | 0.48 |
| inspur | 0.010 | point | 30 | 2116 | 2115 | +0.03 | 1 | 0.50 |
| epyc | 0.010 | thr | 30 | 955 | 941 | +1.26 | 1 | 0.53 |
| inspur | 0.010 | thr | 30 | 2152 | 2115 | +1.75 | 0.056 | 0.54 |
| epyc | 0.010 | vm_conf | 2 | 907 | 897 | +1.18 | nan | 0.75 |
| inspur | 0.010 | vm_conf | 2 | 2216 | 2208 | +0.34 | nan | 0.50 |
| epyc | 0.020 | gamma | 0 | nan | nan | +nan | nan | nan |
| inspur | 0.020 | gamma | 0 | nan | nan | +nan | nan | nan |
| epyc | 0.020 | gauss | 0 | nan | nan | +nan | nan | nan |
| inspur | 0.020 | gauss | 0 | nan | nan | +nan | nan | nan |
| epyc | 0.020 | hl_static | 29 | 924 | 924 | +0.00 | 1 | 0.50 |
| inspur | 0.020 | hl_static | 28 | 2090 | 2089 | +0.03 | 1 | 0.50 |
| epyc | 0.020 | lr | 30 | 915 | 926 | -1.30 | 0.011 | 0.47 |
| inspur | 0.020 | lr | 30 | 2112 | 2109 | +0.18 | 1 | 0.50 |
| epyc | 0.020 | mad | 0 | nan | nan | +nan | nan | nan |
| inspur | 0.020 | mad | 0 | nan | nan | +nan | nan | nan |
| epyc | 0.020 | point | 30 | 916 | 926 | -1.20 | 3.4e-08 | 0.46 |
| inspur | 0.020 | point | 30 | 2112 | 2109 | +0.12 | 1 | 0.51 |
| epyc | 0.020 | thr | 30 | 918 | 926 | -0.92 | 0.086 | 0.47 |
| inspur | 0.020 | thr | 29 | 2126 | 2119 | +0.36 | 1 | 0.51 |
| epyc | 0.020 | vm_conf | 0 | nan | nan | +nan | nan | nan |
| inspur | 0.020 | vm_conf | 0 | nan | nan | +nan | nan | nan |
| epyc | 0.050 | gamma | 0 | nan | nan | +nan | nan | nan |
| inspur | 0.050 | gamma | 0 | nan | nan | +nan | nan | nan |
| epyc | 0.050 | gauss | 0 | nan | nan | +nan | nan | nan |
| inspur | 0.050 | gauss | 0 | nan | nan | +nan | nan | nan |
| epyc | 0.050 | hl_static | 0 | nan | nan | +nan | nan | nan |
| inspur | 0.050 | hl_static | 0 | nan | nan | +nan | nan | nan |
| epyc | 0.050 | lr | 30 | 888 | 907 | -2.21 | 3.4e-08 | 0.44 |
| inspur | 0.050 | lr | 30 | 2152 | 2117 | +1.52 | 0.011 | 0.53 |
| epyc | 0.050 | mad | 0 | nan | nan | +nan | nan | nan |
| inspur | 0.050 | mad | 2 | 2114 | 2052 | +2.95 | nan | 1.00 |
| epyc | 0.050 | point | 30 | 895 | 907 | -1.41 | 3.4e-08 | 0.45 |
| inspur | 0.050 | point | 30 | 2130 | 2117 | +0.61 | 0.0022 | 0.52 |
| epyc | 0.050 | thr | 30 | 888 | 907 | -2.11 | 3.4e-08 | 0.44 |
| inspur | 0.050 | thr | 24 | 2152 | 2133 | +0.80 | 0.51 | 0.53 |
| epyc | 0.050 | vm_conf | 0 | nan | nan | +nan | nan | nan |
| inspur | 0.050 | vm_conf | 0 | nan | nan | +nan | nan | nan |

## Where each method reaches its lowest energy

| server | method | min_energy_kwh | at_knob | at_risk | hosts_at_min | min_is_most_aggressive_knob |
|---|---|---|---|---|---|---|
| epyc | gamma | 981 | 1 | 0.0026 | 30.4 | True |
| inspur | gamma | 2164 | 1 | 0.0027 | 30.4 | True |
| epyc | gauss | 964 | 0.5 | 0.0035 | 29.3 | True |
| inspur | gauss | 2140 | 0.5 | 0.0037 | 29.3 | True |
| epyc | hl_adaptive | 907 | 0.05 | 0.0441 | 24.5 | True |
| inspur | hl_adaptive | 2109 | 0.02 | 0.0139 | 26.0 | False |
| epyc | hl_static | 916 | 0.05 | 0.0273 | 25.2 | True |
| inspur | hl_static | 2108 | 0.05 | 0.0209 | 25.2 | True |
| epyc | lr | 811 | 1 | 0.5456 | 18.0 | True |
| inspur | lr | 2073 | 1.6 | 0.0117 | 26.6 | False |
| epyc | mad | 818 | 1 | 0.4629 | 18.2 | True |
| inspur | mad | 2173 | 8 | 0.0741 | 22.1 | False |
| epyc | oracle | 836 | 1 | 0.0000 | 19.0 | True |
| inspur | oracle | 2312 | 1 | 0.0000 | 19.0 | True |
| epyc | point | 845 | 1.5 | 0.2553 | 19.9 | True |
| inspur | point | 2104 | 1.1 | 0.0079 | 26.7 | False |
| epyc | thr | 841 | 0.9 | 0.2338 | 19.2 | True |
| inspur | thr | 2081 | 0.7 | 0.0229 | 24.2 | False |
| epyc | vm_conf | 962 | 0.5 | 0.0036 | 29.2 | True |
| inspur | vm_conf | 2139 | 0.5 | 0.0035 | 29.2 | True |

## Tuning transfer (share of fleets whose test-day rate exceeds alpha)

| server | method | alpha | fleets | rate | share_above | energy_kwh |
|---|---|---|---|---|---|---|
| epyc | gamma | 0.005 | 30 | 0.0025 | 0.20 | 985 |
| inspur | gamma | 0.005 | 30 | 0.0026 | 0.23 | 2172 |
| epyc | gauss | 0.005 | 30 | 0.0031 | 0.23 | 970 |
| inspur | gauss | 0.005 | 30 | 0.0033 | 0.27 | 2152 |
| epyc | hl_adaptive | 0.005 | 30 | 0.0035 | 0.03 | 960 |
| inspur | hl_adaptive | 0.005 | 30 | 0.0032 | 0.13 | 2136 |
| epyc | hl_static | 0.005 | 30 | 0.0020 | 0.00 | 975 |
| inspur | hl_static | 0.005 | 30 | 0.0026 | 0.17 | 2147 |
| epyc | lr | 0.005 | 30 | 0.0058 | 0.53 | 954 |
| inspur | lr | 0.005 | 30 | 0.0053 | 0.50 | 2130 |
| epyc | mad | 0.005 | 30 | 0.2492 | 1.00 | 855 |
| inspur | mad | 0.005 | 30 | 0.0747 | 1.00 | 2177 |
| epyc | point | 0.005 | 30 | 0.0048 | 0.43 | 951 |
| inspur | point | 0.005 | 30 | 0.0046 | 0.37 | 2131 |
| epyc | thr | 0.005 | 30 | 0.0044 | 0.40 | 992 |
| inspur | thr | 0.005 | 30 | 0.0048 | 0.47 | 2197 |
| epyc | vm_conf | 0.005 | 30 | 0.0036 | 0.27 | 969 |
| inspur | vm_conf | 0.005 | 30 | 0.0031 | 0.20 | 2251 |
| epyc | gamma | 0.010 | 30 | 0.0025 | 0.00 | 985 |
| inspur | gamma | 0.010 | 30 | 0.0026 | 0.00 | 2172 |
| epyc | gauss | 0.010 | 30 | 0.0031 | 0.00 | 970 |
| inspur | gauss | 0.010 | 30 | 0.0035 | 0.03 | 2149 |
| epyc | hl_adaptive | 0.010 | 30 | 0.0076 | 0.03 | 941 |
| inspur | hl_adaptive | 0.010 | 30 | 0.0065 | 0.07 | 2115 |
| epyc | hl_static | 0.010 | 30 | 0.0040 | 0.00 | 955 |
| inspur | hl_static | 0.010 | 30 | 0.0042 | 0.00 | 2124 |
| epyc | lr | 0.010 | 30 | 0.0078 | 0.33 | 942 |
| inspur | lr | 0.010 | 30 | 0.0077 | 0.30 | 2116 |
| epyc | mad | 0.010 | 30 | 0.2492 | 1.00 | 855 |
| inspur | mad | 0.010 | 30 | 0.0747 | 1.00 | 2177 |
| epyc | point | 0.010 | 30 | 0.0081 | 0.27 | 933 |
| inspur | point | 0.010 | 30 | 0.0090 | 0.27 | 2109 |
| epyc | thr | 0.010 | 30 | 0.0076 | 0.27 | 952 |
| inspur | thr | 0.010 | 30 | 0.0071 | 0.23 | 2149 |
| epyc | vm_conf | 0.010 | 30 | 0.0036 | 0.03 | 969 |
| inspur | vm_conf | 0.010 | 30 | 0.0035 | 0.07 | 2246 |
| epyc | gamma | 0.020 | 30 | 0.0025 | 0.00 | 985 |
| inspur | gamma | 0.020 | 30 | 0.0026 | 0.00 | 2172 |
| epyc | gauss | 0.020 | 30 | 0.0031 | 0.00 | 970 |
| inspur | gauss | 0.020 | 30 | 0.0035 | 0.00 | 2149 |
| epyc | hl_adaptive | 0.020 | 30 | 0.0164 | 0.03 | 926 |
| inspur | hl_adaptive | 0.020 | 30 | 0.0139 | 0.00 | 2109 |
| epyc | hl_static | 0.020 | 30 | 0.0096 | 0.00 | 937 |
| inspur | hl_static | 0.020 | 30 | 0.0080 | 0.00 | 2111 |
| epyc | lr | 0.020 | 30 | 0.0128 | 0.20 | 923 |
| inspur | lr | 0.020 | 30 | 0.0141 | 0.23 | 2109 |
| epyc | mad | 0.020 | 30 | 0.2492 | 1.00 | 855 |
| inspur | mad | 0.020 | 30 | 0.0747 | 0.97 | 2177 |
| epyc | point | 0.020 | 30 | 0.0146 | 0.20 | 919 |
| inspur | point | 0.020 | 30 | 0.0154 | 0.27 | 2107 |
| epyc | thr | 0.020 | 30 | 0.0116 | 0.10 | 932 |
| inspur | thr | 0.020 | 30 | 0.0129 | 0.07 | 2133 |
| epyc | vm_conf | 0.020 | 30 | 0.0036 | 0.00 | 969 |
| inspur | vm_conf | 0.020 | 30 | 0.0035 | 0.00 | 2246 |
| epyc | gamma | 0.050 | 30 | 0.0025 | 0.00 | 985 |
| inspur | gamma | 0.050 | 30 | 0.0026 | 0.00 | 2172 |
| epyc | gauss | 0.050 | 30 | 0.0031 | 0.00 | 970 |
| inspur | gauss | 0.050 | 30 | 0.0035 | 0.00 | 2149 |
| epyc | hl_adaptive | 0.050 | 30 | 0.0441 | 0.00 | 907 |
| inspur | hl_adaptive | 0.050 | 30 | 0.0377 | 0.00 | 2117 |
| epyc | hl_static | 0.050 | 30 | 0.0273 | 0.00 | 916 |
| inspur | hl_static | 0.050 | 30 | 0.0209 | 0.00 | 2108 |
| epyc | lr | 0.050 | 30 | 0.0251 | 0.00 | 906 |
| inspur | lr | 0.050 | 30 | 0.0296 | 0.07 | 2136 |
| epyc | mad | 0.050 | 30 | 0.2492 | 1.00 | 855 |
| inspur | mad | 0.050 | 30 | 0.0764 | 0.83 | 2177 |
| epyc | point | 0.050 | 30 | 0.0309 | 0.13 | 903 |
| inspur | point | 0.050 | 30 | 0.0344 | 0.17 | 2122 |
| epyc | thr | 0.050 | 30 | 0.0289 | 0.00 | 901 |
| inspur | thr | 0.050 | 30 | 0.0287 | 0.00 | 2133 |
| epyc | vm_conf | 0.050 | 30 | 0.0036 | 0.00 | 969 |
| inspur | vm_conf | 0.050 | 30 | 0.0035 | 0.00 | 2246 |
