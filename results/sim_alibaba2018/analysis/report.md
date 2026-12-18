# CR-VMC simulation campaign - analysis

Experiment 'second': 30 seeds, 2000 VMs per run, 2070 runs. Risk = window overload rate (share of active hosts whose decided VM set exceeds capacity at some reading of the next hour). Energy is over the 9 test days.

## RQ1 - Validity (target alpha against observed rate)

| label | knob | window_overload_rate | ci95_low | ci95_high | worst_day_rate | energy_kwh | active_hosts |
|---|---|---|---|---|---|---|---|
| Gaussian chance constraint | 0.005 | 0.0044 | 0.0036 | 0.0052 | 0.0069 | 816 | 28.8 |
| Gaussian chance constraint | 0.010 | 0.0052 | 0.0043 | 0.0062 | 0.0081 | 818 | 28.5 |
| Gaussian chance constraint | 0.020 | 0.0064 | 0.0055 | 0.0073 | 0.0099 | 819 | 28.2 |
| Gaussian chance constraint | 0.050 | 0.0084 | 0.0073 | 0.0094 | 0.0124 | 823 | 27.7 |
| Gaussian chance constraint | 0.100 | 0.0104 | 0.0091 | 0.0117 | 0.0165 | 828 | 27.3 |
| Gaussian chance constraint | 0.200 | 0.0147 | 0.0133 | 0.0162 | 0.0237 | 834 | 26.8 |
| Gaussian chance constraint | 0.300 | 0.0184 | 0.0166 | 0.0202 | 0.0302 | 839 | 26.4 |
| Gaussian chance constraint | 0.500 | 0.0302 | 0.0276 | 0.0329 | 0.0523 | 849 | 25.8 |
| Host-level conformal, adaptive | 0.005 | 0.0048 | 0.0044 | 0.0053 | 0.0077 | 838 | 31.0 |
| Host-level conformal, adaptive | 0.010 | 0.0081 | 0.0075 | 0.0086 | 0.0121 | 828 | 28.4 |
| Host-level conformal, adaptive | 0.020 | 0.0134 | 0.0127 | 0.0142 | 0.0201 | 831 | 26.9 |
| Host-level conformal, adaptive | 0.050 | 0.0275 | 0.0262 | 0.0287 | 0.0404 | 848 | 25.9 |
| Host-level, random groups (no subscriptions) | 0.005 | 0.0060 | 0.0050 | 0.0071 | 0.0093 | 819 | 28.3 |
| Host-level, random groups (no subscriptions) | 0.010 | 0.0088 | 0.0078 | 0.0098 | 0.0141 | 825 | 27.5 |
| Host-level, random groups (no subscriptions) | 0.020 | 0.0147 | 0.0134 | 0.0161 | 0.0235 | 834 | 26.8 |
| Host-level, random groups (no subscriptions) | 0.050 | 0.0295 | 0.0275 | 0.0316 | 0.0502 | 849 | 25.8 |
| Host-level, random co-tenant groups | 0.005 | 0.0009 | 0.0006 | 0.0011 | 0.0017 | 821 | 32.5 |
| Host-level, random co-tenant groups | 0.010 | 0.0020 | 0.0015 | 0.0024 | 0.0035 | 815 | 30.3 |
| Host-level, random co-tenant groups | 0.020 | 0.0047 | 0.0040 | 0.0053 | 0.0076 | 818 | 28.6 |
| Host-level, random co-tenant groups | 0.050 | 0.0122 | 0.0108 | 0.0136 | 0.0194 | 831 | 27.0 |
| Host-level conformal, rolling | 0.005 | 0.0050 | 0.0043 | 0.0057 | 0.0080 | 817 | 28.8 |
| Host-level conformal, rolling | 0.010 | 0.0077 | 0.0068 | 0.0087 | 0.0119 | 822 | 27.8 |
| Host-level conformal, rolling | 0.020 | 0.0123 | 0.0111 | 0.0135 | 0.0201 | 830 | 27.1 |
| Host-level conformal, rolling | 0.050 | 0.0248 | 0.0234 | 0.0263 | 0.0418 | 844 | 26.1 |
| Host-level conformal, static | 0.005 | 0.0053 | 0.0043 | 0.0062 | 0.0084 | 818 | 28.4 |
| Host-level conformal, static | 0.010 | 0.0083 | 0.0073 | 0.0092 | 0.0127 | 824 | 27.6 |
| Host-level conformal, static | 0.020 | 0.0142 | 0.0130 | 0.0154 | 0.0224 | 833 | 26.8 |
| Host-level conformal, static | 0.050 | 0.0286 | 0.0265 | 0.0307 | 0.0477 | 848 | 25.8 |
| Per-VM conformal, summed | 0.005 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 1878 | 118.7 |
| Per-VM conformal, summed | 0.010 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 1647 | 100.4 |
| Per-VM conformal, summed | 0.020 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 1323 | 75.2 |
| Per-VM conformal, summed | 0.050 | 0.0000 | -0.0000 | 0.0001 | 0.0001 | 983 | 48.6 |
| Per-VM conformal, summed | 0.100 | 0.0002 | 0.0001 | 0.0003 | 0.0005 | 854 | 36.9 |
| Per-VM conformal, summed | 0.200 | 0.0030 | 0.0023 | 0.0036 | 0.0047 | 816 | 29.7 |
| Per-VM conformal, summed | 0.300 | 0.0119 | 0.0104 | 0.0134 | 0.0187 | 831 | 27.1 |
| Per-VM conformal, summed | 0.500 | 0.0304 | 0.0278 | 0.0329 | 0.0525 | 849 | 25.8 |

## All methods (mean over seeds)

| label | knob_name | knob | window_overload_rate | host_step_overload_rate | energy_kwh | active_hosts | slatah | pdm | slav_pct | migrations_per_hour |
|---|---|---|---|---|---|---|---|---|---|---|
| Gamma-robust | Gamma | 1 | 0.0192 | 0.00140 | 839 | 26.4 | 0.00130 | 4.00e-05 | 5.25e-06 | 204 |
| Gamma-robust | Gamma | 2 | 0.0143 | 0.00095 | 833 | 26.8 | 0.00087 | 4.35e-05 | 3.75e-06 | 230 |
| Gamma-robust | Gamma | 4 | 0.0090 | 0.00054 | 824 | 27.6 | 0.00052 | 5.33e-05 | 2.76e-06 | 273 |
| Gamma-robust | Gamma | 8 | 0.0042 | 0.00023 | 816 | 28.8 | 0.00021 | 7.27e-05 | 1.57e-06 | 374 |
| Gamma-robust | Gamma | 16 | 0.0013 | 0.00006 | 814 | 31.1 | 0.00006 | 9.67e-05 | 5.56e-07 | 484 |
| Gaussian chance constraint | alpha | 0.005 | 0.0044 | 0.00024 | 816 | 28.8 | 0.00021 | 7.16e-05 | 1.59e-06 | 369 |
| Gaussian chance constraint | alpha | 0.01 | 0.0052 | 0.00030 | 818 | 28.5 | 0.00027 | 6.61e-05 | 1.82e-06 | 344 |
| Gaussian chance constraint | alpha | 0.02 | 0.0064 | 0.00040 | 819 | 28.2 | 0.00036 | 6.27e-05 | 2.21e-06 | 320 |
| Gaussian chance constraint | alpha | 0.05 | 0.0084 | 0.00052 | 823 | 27.7 | 0.00047 | 5.55e-05 | 2.63e-06 | 282 |
| Gaussian chance constraint | alpha | 0.1 | 0.0104 | 0.00070 | 828 | 27.3 | 0.00064 | 4.75e-05 | 3.12e-06 | 245 |
| Gaussian chance constraint | alpha | 0.2 | 0.0147 | 0.00107 | 834 | 26.8 | 0.00102 | 4.37e-05 | 4.49e-06 | 222 |
| Gaussian chance constraint | alpha | 0.3 | 0.0184 | 0.00136 | 839 | 26.4 | 0.00126 | 3.95e-05 | 4.91e-06 | 201 |
| Gaussian chance constraint | alpha | 0.5 | 0.0302 | 0.00250 | 849 | 25.8 | 0.00234 | 3.54e-05 | 8.50e-06 | 187 |
| Host-level conformal, adaptive | alpha | 0.005 | 0.0048 | 0.00024 | 838 | 31.0 | 0.00019 | 7.63e-05 | 1.51e-06 | 390 |
| Host-level conformal, adaptive | alpha | 0.01 | 0.0081 | 0.00049 | 828 | 28.4 | 0.00045 | 6.00e-05 | 2.74e-06 | 294 |
| Host-level conformal, adaptive | alpha | 0.02 | 0.0134 | 0.00092 | 831 | 26.9 | 0.00086 | 4.25e-05 | 3.76e-06 | 225 |
| Host-level conformal, adaptive | alpha | 0.05 | 0.0275 | 0.00211 | 848 | 25.9 | 0.00195 | 3.42e-05 | 6.74e-06 | 184 |
| Host-level, random groups (no subscriptions) | alpha | 0.005 | 0.0060 | 0.00037 | 819 | 28.3 | 0.00033 | 6.41e-05 | 2.03e-06 | 331 |
| Host-level, random groups (no subscriptions) | alpha | 0.01 | 0.0088 | 0.00060 | 825 | 27.5 | 0.00054 | 5.35e-05 | 2.98e-06 | 271 |
| Host-level, random groups (no subscriptions) | alpha | 0.02 | 0.0147 | 0.00102 | 834 | 26.8 | 0.00096 | 4.13e-05 | 3.95e-06 | 217 |
| Host-level, random groups (no subscriptions) | alpha | 0.05 | 0.0295 | 0.00247 | 849 | 25.8 | 0.00227 | 3.44e-05 | 7.94e-06 | 185 |
| Host-level, random co-tenant groups | alpha | 0.005 | 0.0009 | 0.00004 | 821 | 32.5 | 0.00003 | 1.01e-04 | 3.62e-07 | 514 |
| Host-level, random co-tenant groups | alpha | 0.01 | 0.0020 | 0.00009 | 815 | 30.3 | 0.00008 | 9.01e-05 | 7.67e-07 | 449 |
| Host-level, random co-tenant groups | alpha | 0.02 | 0.0047 | 0.00028 | 818 | 28.6 | 0.00025 | 6.78e-05 | 1.71e-06 | 353 |
| Host-level, random co-tenant groups | alpha | 0.05 | 0.0122 | 0.00082 | 831 | 27.0 | 0.00074 | 4.60e-05 | 3.37e-06 | 238 |
| Host-level conformal, rolling | alpha | 0.005 | 0.0050 | 0.00028 | 817 | 28.8 | 0.00026 | 7.14e-05 | 1.91e-06 | 369 |
| Host-level conformal, rolling | alpha | 0.01 | 0.0077 | 0.00051 | 822 | 27.8 | 0.00046 | 5.49e-05 | 2.69e-06 | 291 |
| Host-level conformal, rolling | alpha | 0.02 | 0.0123 | 0.00079 | 830 | 27.1 | 0.00073 | 4.53e-05 | 3.38e-06 | 237 |
| Host-level conformal, rolling | alpha | 0.05 | 0.0248 | 0.00182 | 844 | 26.1 | 0.00168 | 3.67e-05 | 6.31e-06 | 188 |
| Host-level conformal, static | alpha | 0.005 | 0.0053 | 0.00030 | 818 | 28.4 | 0.00027 | 6.99e-05 | 1.88e-06 | 341 |
| Host-level conformal, static | alpha | 0.01 | 0.0083 | 0.00052 | 824 | 27.6 | 0.00049 | 5.27e-05 | 2.65e-06 | 272 |
| Host-level conformal, static | alpha | 0.02 | 0.0142 | 0.00095 | 833 | 26.8 | 0.00087 | 4.24e-05 | 3.70e-06 | 220 |
| Host-level conformal, static | alpha | 0.05 | 0.0286 | 0.00230 | 848 | 25.8 | 0.00212 | 3.76e-05 | 8.03e-06 | 188 |
| Local regression (Beloglazov-Buyya) | s | 1 | 0.7837 | 0.32831 | 911 | 19.9 | 0.31453 | 9.58e-05 | 3.02e-03 | 494 |
| Local regression (Beloglazov-Buyya) | s | 1.2 | 0.0688 | 0.00409 | 845 | 25.7 | 0.00378 | 3.33e-05 | 1.29e-05 | 157 |
| Local regression (Beloglazov-Buyya) | s | 1.4 | 0.0203 | 0.00082 | 816 | 27.7 | 0.00081 | 9.95e-05 | 8.20e-06 | 498 |
| Local regression (Beloglazov-Buyya) | s | 1.6 | 0.0027 | 0.00013 | 807 | 31.4 | 0.00011 | 1.27e-04 | 1.39e-06 | 623 |
| Local regression (Beloglazov-Buyya) | s | 1.8 | 0.0005 | 0.00003 | 832 | 35.3 | 0.00003 | 1.37e-04 | 3.54e-07 | 666 |
| Local regression (Beloglazov-Buyya) | s | 2 | 0.0001 | 0.00001 | 869 | 39.2 | 0.00001 | 1.48e-04 | 1.64e-07 | 695 |
| MAD (Beloglazov-Buyya) | s | 1 | 0.2390 | 0.04682 | 878 | 23.5 | 0.04130 | 4.90e-05 | 2.11e-04 | 204 |
| MAD (Beloglazov-Buyya) | s | 2 | 0.1524 | 0.01844 | 868 | 24.3 | 0.01605 | 3.78e-05 | 6.11e-05 | 164 |
| MAD (Beloglazov-Buyya) | s | 3 | 0.1165 | 0.01116 | 861 | 24.8 | 0.00997 | 3.82e-05 | 3.86e-05 | 181 |
| MAD (Beloglazov-Buyya) | s | 4 | 0.0948 | 0.00786 | 854 | 25.2 | 0.00711 | 4.59e-05 | 3.34e-05 | 220 |
| MAD (Beloglazov-Buyya) | s | 6 | 0.0718 | 0.00501 | 845 | 25.8 | 0.00482 | 7.60e-05 | 3.80e-05 | 362 |
| MAD (Beloglazov-Buyya) | s | 8 | 0.0589 | 0.00398 | 840 | 26.4 | 0.00367 | 1.12e-04 | 4.42e-05 | 574 |
| Oracle (next window known) | - | 1 | 0.0000 | 0.00000 | 915 | 21.7 | 0.00000 | 5.07e-05 | 0.00e+00 | 239 |
| Point forecast + threshold | theta | 0.7 | 0.0002 | 0.00001 | 832 | 35.1 | 0.00001 | 1.06e-04 | 9.41e-08 | 521 |
| Point forecast + threshold | theta | 0.8 | 0.0014 | 0.00009 | 812 | 30.8 | 0.00008 | 9.15e-05 | 7.38e-07 | 461 |
| Point forecast + threshold | theta | 0.9 | 0.0061 | 0.00048 | 821 | 27.9 | 0.00043 | 5.85e-05 | 2.49e-06 | 299 |
| Point forecast + threshold | theta | 1 | 0.0302 | 0.00250 | 849 | 25.8 | 0.00234 | 3.54e-05 | 8.50e-06 | 187 |
| Point forecast + threshold | theta | 1.1 | 0.2144 | 0.04118 | 889 | 23.1 | 0.03819 | 4.01e-05 | 1.56e-04 | 205 |
| Point forecast + threshold | theta | 1.2 | 0.6138 | 0.27268 | 898 | 21.0 | 0.25836 | 5.32e-05 | 1.38e-03 | 279 |
| Point forecast + threshold | theta | 1.3 | 0.8448 | 0.59809 | 876 | 19.2 | 0.57680 | 5.77e-05 | 3.33e-03 | 311 |
| Point forecast + threshold | theta | 1.5 | 0.9606 | 0.88042 | 789 | 16.6 | 0.86083 | 5.53e-05 | 4.77e-03 | 295 |
| Static threshold (THR) | theta | 0.3 | 0.0000 | 0.00000 | 1165 | 63.2 | 0.00000 | 3.17e-04 | 0.00e+00 | 1571 |
| Static threshold (THR) | theta | 0.4 | 0.0000 | 0.00000 | 980 | 48.7 | 0.00000 | 2.97e-04 | 1.97e-08 | 1477 |
| Static threshold (THR) | theta | 0.5 | 0.0001 | 0.00001 | 870 | 39.2 | 0.00001 | 2.71e-04 | 2.52e-07 | 1337 |
| Static threshold (THR) | theta | 0.6 | 0.0024 | 0.00009 | 814 | 32.7 | 0.00007 | 2.52e-04 | 1.89e-06 | 1246 |
| Static threshold (THR) | theta | 0.7 | 0.0172 | 0.00067 | 810 | 28.9 | 0.00057 | 1.57e-04 | 9.38e-06 | 797 |
| Static threshold (THR) | theta | 0.8 | 0.0501 | 0.00218 | 832 | 26.4 | 0.00213 | 6.07e-05 | 1.31e-05 | 285 |
| Static threshold (THR) | theta | 0.9 | 0.1100 | 0.00760 | 856 | 25.1 | 0.00695 | 3.33e-05 | 2.34e-05 | 149 |
| Per-VM conformal, summed | alpha | 0.005 | 0.0000 | 0.00000 | 1878 | 118.7 | 0.00000 | 1.61e-04 | 0.00e+00 | 886 |
| Per-VM conformal, summed | alpha | 0.01 | 0.0000 | 0.00000 | 1647 | 100.4 | 0.00000 | 1.90e-04 | 0.00e+00 | 1045 |
| Per-VM conformal, summed | alpha | 0.02 | 0.0000 | 0.00000 | 1323 | 75.2 | 0.00000 | 1.80e-04 | 0.00e+00 | 985 |
| Per-VM conformal, summed | alpha | 0.05 | 0.0000 | 0.00000 | 983 | 48.6 | 0.00000 | 1.36e-04 | 2.85e-08 | 719 |
| Per-VM conformal, summed | alpha | 0.1 | 0.0002 | 0.00001 | 854 | 36.9 | 0.00001 | 1.08e-04 | 1.01e-07 | 555 |
| Per-VM conformal, summed | alpha | 0.2 | 0.0030 | 0.00022 | 816 | 29.7 | 0.00020 | 7.76e-05 | 1.53e-06 | 400 |
| Per-VM conformal, summed | alpha | 0.3 | 0.0119 | 0.00086 | 831 | 27.1 | 0.00079 | 4.54e-05 | 3.69e-06 | 238 |
| Per-VM conformal, summed | alpha | 0.5 | 0.0304 | 0.00252 | 849 | 25.8 | 0.00236 | 3.54e-05 | 8.55e-06 | 186 |

## RQ2 - Energy at matched risk (competitor interpolated at the adaptive method's observed rate)

Positive saving = the adaptive host-level method uses less. Competitor curves are interpolated in log(risk) over their own knob values; seeds where the adaptive rate lies outside a competitor's range are left out.

| alpha | label | seeds_in_range | competitor_energy_kwh | ref_energy_kwh | energy_saving_pct | host_saving_pct | p_holm | A12_competitor_gt_ref |
|---|---|---|---|---|---|---|---|---|
| 0.005 | Host-level conformal, rolling | 14 | 816 | 827 | -1.4 | -6.0 | 0.29 | 0.47 |
| 0.005 | Host-level conformal, static | 16 | 805 | 802 | +0.4 | -2.2 | 0.0035 | 0.54 |
| 0.005 | Host-level, random co-tenant groups | 30 | 819 | 838 | -2.5 | -8.8 | 0.13 | 0.48 |
| 0.005 | Host-level, random groups (no subscriptions) | 8 | 806 | 803 | +0.4 | -2.3 | 0.13 | 0.59 |
| 0.005 | Gaussian chance constraint | 20 | 831 | 838 | -0.9 | -4.1 | 0.3 | 0.48 |
| 0.005 | Per-VM conformal, summed | 30 | 823 | 838 | -2.0 | -8.1 | 0.039 | 0.50 |
| 0.005 | Point forecast + threshold | 30 | 820 | 838 | -2.4 | -9.7 | 0.044 | 0.48 |
| 0.005 | Gamma-robust | 30 | 818 | 838 | -2.6 | -8.8 | 0.4 | 0.47 |
| 0.005 | Static threshold (THR) | 30 | 813 | 838 | -3.3 | +0.8 | 5.1e-06 | 0.42 |
| 0.005 | MAD (Beloglazov-Buyya) | 0 |  |  |  |  |  |  |
| 0.005 | Local regression (Beloglazov-Buyya) | 30 | 810 | 838 | -3.6 | -2.6 | 7.1e-08 | 0.39 |
| 0.010 | Host-level conformal, rolling | 30 | 823 | 828 | -0.6 | -2.1 | 0.26 | 0.48 |
| 0.010 | Host-level conformal, static | 29 | 825 | 829 | -0.5 | -2.8 | 0.0027 | 0.50 |
| 0.010 | Host-level, random co-tenant groups | 29 | 819 | 821 | -0.4 | -2.8 | 0.00027 | 0.51 |
| 0.010 | Host-level, random groups (no subscriptions) | 25 | 824 | 822 | +0.3 | -0.5 | 0.00038 | 0.53 |
| 0.010 | Gaussian chance constraint | 30 | 823 | 828 | -0.6 | -2.5 | 0.13 | 0.49 |
| 0.010 | Per-VM conformal, summed | 30 | 827 | 828 | -0.2 | -2.5 | 0.00011 | 0.52 |
| 0.010 | Point forecast + threshold | 30 | 827 | 828 | -0.2 | -3.3 | 0.00025 | 0.51 |
| 0.010 | Gamma-robust | 30 | 824 | 828 | -0.5 | -2.7 | 0.025 | 0.49 |
| 0.010 | Static threshold (THR) | 30 | 812 | 828 | -2.0 | +6.2 | 7.1e-08 | 0.40 |
| 0.010 | MAD (Beloglazov-Buyya) | 0 |  |  |  |  |  |  |
| 0.010 | Local regression (Beloglazov-Buyya) | 30 | 812 | 828 | -2.0 | +3.1 | 7.1e-08 | 0.40 |
| 0.020 | Host-level conformal, rolling | 30 | 832 | 831 | +0.1 | -0.0 | 0.66 | 0.51 |
| 0.020 | Host-level conformal, static | 30 | 833 | 831 | +0.2 | -0.2 | 0.24 | 0.52 |
| 0.020 | Host-level, random co-tenant groups | 7 | 809 | 809 | +0.0 | +0.2 | 1 | 0.49 |
| 0.020 | Host-level, random groups (no subscriptions) | 30 | 833 | 831 | +0.2 | -0.2 | 0.17 | 0.51 |
| 0.020 | Gaussian chance constraint | 30 | 832 | 831 | +0.1 | -0.1 | 0.51 | 0.51 |
| 0.020 | Per-VM conformal, summed | 30 | 834 | 831 | +0.3 | -0.2 | 0.00022 | 0.53 |
| 0.020 | Point forecast + threshold | 30 | 835 | 831 | +0.5 | -0.4 | 1.2e-05 | 0.54 |
| 0.020 | Gamma-robust | 29 | 825 | 824 | +0.1 | -0.1 | 0.51 | 0.51 |
| 0.020 | Static threshold (THR) | 30 | 811 | 831 | -2.5 | +8.1 | 7.1e-08 | 0.37 |
| 0.020 | MAD (Beloglazov-Buyya) | 0 |  |  |  |  |  |  |
| 0.020 | Local regression (Beloglazov-Buyya) | 30 | 814 | 831 | -2.1 | +5.3 | 7.1e-08 | 0.38 |
| 0.050 | Host-level conformal, rolling | 8 | 811 | 814 | -0.4 | +0.8 | 0.23 | 0.42 |
| 0.050 | Host-level conformal, static | 20 | 850 | 851 | -0.1 | +0.2 | 0.71 | 0.48 |
| 0.050 | Host-level, random co-tenant groups | 0 |  |  |  |  |  |  |
| 0.050 | Host-level, random groups (no subscriptions) | 21 | 849 | 850 | -0.1 | +0.3 | 0.29 | 0.48 |
| 0.050 | Gaussian chance constraint | 19 | 836 | 837 | -0.1 | +0.2 | 0.71 | 0.49 |
| 0.050 | Per-VM conformal, summed | 19 | 837 | 837 | -0.1 | +0.3 | 0.71 | 0.50 |
| 0.050 | Point forecast + threshold | 30 | 848 | 848 | +0.0 | +0.1 | 1 | 0.50 |
| 0.050 | Gamma-robust | 0 |  |  |  |  |  |  |
| 0.050 | Static threshold (THR) | 30 | 820 | 848 | -3.4 | +7.0 | 7.1e-08 | 0.36 |
| 0.050 | MAD (Beloglazov-Buyya) | 0 |  |  |  |  |  |  |
| 0.050 | Local regression (Beloglazov-Buyya) | 30 | 823 | 848 | -3.0 | +5.1 | 7.1e-08 | 0.36 |

## RQ3 - Where the calibration scores come from

| knob | label | window_overload_rate | mean_q | energy_kwh | active_hosts |
|---|---|---|---|---|---|
| 0.005 | Host-level, random groups (no subscriptions) | 0.0060 | 1.71 | 819 | 28.3 |
| 0.005 | Host-level, random co-tenant groups | 0.0009 | 3.78 | 821 | 32.5 |
| 0.005 | Host-level conformal, static | 0.0053 | 1.78 | 818 | 28.4 |
| 0.010 | Host-level, random groups (no subscriptions) | 0.0088 | 1.19 | 825 | 27.5 |
| 0.010 | Host-level, random co-tenant groups | 0.0020 | 2.80 | 815 | 30.3 |
| 0.010 | Host-level conformal, static | 0.0083 | 1.23 | 824 | 27.6 |
| 0.020 | Host-level, random groups (no subscriptions) | 0.0147 | 0.65 | 834 | 26.8 |
| 0.020 | Host-level, random co-tenant groups | 0.0047 | 1.87 | 818 | 28.6 |
| 0.020 | Host-level conformal, static | 0.0142 | 0.69 | 833 | 26.8 |
| 0.050 | Host-level, random groups (no subscriptions) | 0.0295 | 0.01 | 849 | 25.8 |
| 0.050 | Host-level, random co-tenant groups | 0.0122 | 0.82 | 831 | 27.0 |
| 0.050 | Host-level conformal, static | 0.0286 | 0.04 | 848 | 25.8 |

## RQ4 - Drift: overall and worst-day rate; step size of the adaptive update

| method | knob | eta | seeds | overall | worst_day |
|---|---|---|---|---|---|
| gauss | 0.005 |  | 30 | 0.0044 | 0.0069 |
| hl_adaptive | 0.005 | 0.002 | 30 | 0.0048 | 0.0077 |
| hl_rolling | 0.005 |  | 30 | 0.0050 | 0.0080 |
| hl_static | 0.005 |  | 30 | 0.0053 | 0.0084 |
| gauss | 0.010 |  | 30 | 0.0052 | 0.0081 |
| hl_adaptive | 0.010 | 0.002 | 30 | 0.0081 | 0.0121 |
| hl_rolling | 0.010 |  | 30 | 0.0077 | 0.0119 |
| hl_static | 0.010 |  | 30 | 0.0083 | 0.0127 |
| gauss | 0.020 |  | 30 | 0.0064 | 0.0099 |
| hl_adaptive | 0.020 | 0.002 | 30 | 0.0134 | 0.0201 |
| hl_rolling | 0.020 |  | 30 | 0.0123 | 0.0201 |
| hl_static | 0.020 |  | 30 | 0.0142 | 0.0224 |
| gauss | 0.050 |  | 30 | 0.0084 | 0.0124 |
| hl_adaptive | 0.050 | 0.002 | 30 | 0.0275 | 0.0404 |
| hl_rolling | 0.050 |  | 30 | 0.0248 | 0.0418 |
| hl_static | 0.050 |  | 30 | 0.0286 | 0.0477 |
| gauss | 0.100 |  | 30 | 0.0104 | 0.0165 |
| gauss | 0.200 |  | 30 | 0.0147 | 0.0237 |
| gauss | 0.300 |  | 30 | 0.0184 | 0.0302 |
| gauss | 0.500 |  | 30 | 0.0302 | 0.0523 |
