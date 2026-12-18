# CR-VMC simulation campaign - analysis

Experiment 'main': 30 seeds, 3000 VMs per run, 2070 runs. Risk = window overload rate (share of active hosts whose decided VM set exceeds capacity at some reading of the next hour). Energy is over the 9 test days.

## RQ1 - Validity (target alpha against observed rate)

| label | knob | window_overload_rate | ci95_low | ci95_high | worst_day_rate | energy_kwh | active_hosts |
|---|---|---|---|---|---|---|---|
| Gaussian chance constraint | 0.005 | 0.0007 | 0.0006 | 0.0009 | 0.0038 | 2255 | 33.6 |
| Gaussian chance constraint | 0.010 | 0.0008 | 0.0006 | 0.0010 | 0.0040 | 2240 | 33.2 |
| Gaussian chance constraint | 0.020 | 0.0010 | 0.0007 | 0.0013 | 0.0041 | 2226 | 32.7 |
| Gaussian chance constraint | 0.050 | 0.0013 | 0.0009 | 0.0017 | 0.0049 | 2204 | 32.0 |
| Gaussian chance constraint | 0.100 | 0.0014 | 0.0010 | 0.0019 | 0.0052 | 2187 | 31.4 |
| Gaussian chance constraint | 0.200 | 0.0021 | 0.0015 | 0.0028 | 0.0065 | 2169 | 30.6 |
| Gaussian chance constraint | 0.300 | 0.0023 | 0.0016 | 0.0031 | 0.0070 | 2157 | 30.1 |
| Gaussian chance constraint | 0.500 | 0.0037 | 0.0024 | 0.0049 | 0.0096 | 2140 | 29.3 |
| Host-level conformal, adaptive | 0.005 | 0.0032 | 0.0027 | 0.0037 | 0.0094 | 2136 | 28.7 |
| Host-level conformal, adaptive | 0.010 | 0.0065 | 0.0056 | 0.0074 | 0.0155 | 2115 | 27.2 |
| Host-level conformal, adaptive | 0.020 | 0.0139 | 0.0125 | 0.0153 | 0.0301 | 2109 | 26.0 |
| Host-level conformal, adaptive | 0.050 | 0.0377 | 0.0354 | 0.0399 | 0.0717 | 2117 | 24.2 |
| Host-level, random groups (no subscriptions) | 0.005 | 0.0045 | 0.0032 | 0.0058 | 0.0111 | 2127 | 28.6 |
| Host-level, random groups (no subscriptions) | 0.010 | 0.0065 | 0.0047 | 0.0083 | 0.0136 | 2115 | 27.6 |
| Host-level, random groups (no subscriptions) | 0.020 | 0.0097 | 0.0072 | 0.0123 | 0.0205 | 2108 | 26.8 |
| Host-level, random groups (no subscriptions) | 0.050 | 0.0171 | 0.0133 | 0.0210 | 0.0322 | 2106 | 25.6 |
| Host-level, random co-tenant groups | 0.005 | 0.0005 | 0.0004 | 0.0007 | 0.0032 | 2256 | 33.5 |
| Host-level, random co-tenant groups | 0.010 | 0.0009 | 0.0008 | 0.0011 | 0.0046 | 2203 | 31.8 |
| Host-level, random co-tenant groups | 0.020 | 0.0022 | 0.0017 | 0.0026 | 0.0072 | 2157 | 30.0 |
| Host-level, random co-tenant groups | 0.050 | 0.0055 | 0.0042 | 0.0068 | 0.0129 | 2117 | 27.8 |
| Host-level conformal, rolling | 0.005 | 0.0028 | 0.0022 | 0.0033 | 0.0084 | 2141 | 29.1 |
| Host-level conformal, rolling | 0.010 | 0.0050 | 0.0041 | 0.0058 | 0.0125 | 2120 | 27.8 |
| Host-level conformal, rolling | 0.020 | 0.0095 | 0.0081 | 0.0109 | 0.0213 | 2109 | 26.6 |
| Host-level conformal, rolling | 0.050 | 0.0247 | 0.0223 | 0.0271 | 0.0469 | 2110 | 25.0 |
| Host-level conformal, static | 0.005 | 0.0026 | 0.0019 | 0.0033 | 0.0080 | 2147 | 29.6 |
| Host-level conformal, static | 0.010 | 0.0042 | 0.0033 | 0.0051 | 0.0109 | 2124 | 28.2 |
| Host-level conformal, static | 0.020 | 0.0080 | 0.0067 | 0.0093 | 0.0183 | 2111 | 27.0 |
| Host-level conformal, static | 0.050 | 0.0209 | 0.0180 | 0.0238 | 0.0414 | 2108 | 25.2 |
| Per-VM conformal, summed | 0.005 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 4978 | 104.7 |
| Per-VM conformal, summed | 0.010 | 0.0000 | -0.0000 | 0.0000 | 0.0000 | 4138 | 82.8 |
| Per-VM conformal, summed | 0.020 | 0.0000 | 0.0000 | 0.0000 | 0.0002 | 3342 | 62.6 |
| Per-VM conformal, summed | 0.050 | 0.0001 | 0.0001 | 0.0002 | 0.0011 | 2717 | 46.5 |
| Per-VM conformal, summed | 0.100 | 0.0003 | 0.0002 | 0.0003 | 0.0020 | 2470 | 39.9 |
| Per-VM conformal, summed | 0.200 | 0.0007 | 0.0005 | 0.0008 | 0.0034 | 2296 | 34.9 |
| Per-VM conformal, summed | 0.300 | 0.0014 | 0.0009 | 0.0018 | 0.0049 | 2210 | 32.1 |
| Per-VM conformal, summed | 0.500 | 0.0035 | 0.0024 | 0.0047 | 0.0094 | 2139 | 29.2 |

## All methods (mean over seeds)

| label | knob_name | knob | window_overload_rate | host_step_overload_rate | energy_kwh | active_hosts | slatah | pdm | slav_pct | migrations_per_hour |
|---|---|---|---|---|---|---|---|---|---|---|
| Gamma-robust | Gamma | 1 | 0.0027 | 0.00019 | 2164 | 30.4 | 0.00016 | 2.15e-05 | 3.88e-07 | 539 |
| Gamma-robust | Gamma | 2 | 0.0021 | 0.00013 | 2185 | 31.2 | 0.00011 | 2.19e-05 | 2.69e-07 | 546 |
| Gamma-robust | Gamma | 4 | 0.0010 | 0.00006 | 2217 | 32.4 | 0.00005 | 2.17e-05 | 1.08e-07 | 553 |
| Gamma-robust | Gamma | 8 | 0.0004 | 0.00003 | 2262 | 33.9 | 0.00002 | 2.15e-05 | 4.69e-08 | 562 |
| Gamma-robust | Gamma | 16 | 0.0004 | 0.00002 | 2321 | 35.7 | 0.00002 | 2.19e-05 | 5.14e-08 | 580 |
| Gaussian chance constraint | alpha | 0.005 | 0.0007 | 0.00004 | 2255 | 33.6 | 0.00003 | 2.21e-05 | 7.67e-08 | 569 |
| Gaussian chance constraint | alpha | 0.01 | 0.0008 | 0.00004 | 2240 | 33.2 | 0.00003 | 2.18e-05 | 7.56e-08 | 560 |
| Gaussian chance constraint | alpha | 0.02 | 0.0010 | 0.00005 | 2226 | 32.7 | 0.00004 | 2.12e-05 | 9.06e-08 | 547 |
| Gaussian chance constraint | alpha | 0.05 | 0.0013 | 0.00008 | 2204 | 32.0 | 0.00006 | 2.07e-05 | 1.49e-07 | 535 |
| Gaussian chance constraint | alpha | 0.1 | 0.0014 | 0.00009 | 2187 | 31.4 | 0.00007 | 2.06e-05 | 1.71e-07 | 529 |
| Gaussian chance constraint | alpha | 0.2 | 0.0021 | 0.00014 | 2169 | 30.6 | 0.00011 | 2.05e-05 | 2.57e-07 | 524 |
| Gaussian chance constraint | alpha | 0.3 | 0.0023 | 0.00017 | 2157 | 30.1 | 0.00016 | 2.07e-05 | 3.92e-07 | 526 |
| Gaussian chance constraint | alpha | 0.5 | 0.0037 | 0.00033 | 2140 | 29.3 | 0.00026 | 2.08e-05 | 6.61e-07 | 530 |
| Host-level conformal, adaptive | alpha | 0.005 | 0.0032 | 0.00024 | 2136 | 28.7 | 0.00023 | 2.16e-05 | 5.06e-07 | 540 |
| Host-level conformal, adaptive | alpha | 0.01 | 0.0065 | 0.00073 | 2115 | 27.2 | 0.00067 | 2.36e-05 | 1.54e-06 | 565 |
| Host-level conformal, adaptive | alpha | 0.02 | 0.0139 | 0.00245 | 2109 | 26.0 | 0.00235 | 2.60e-05 | 5.93e-06 | 596 |
| Host-level conformal, adaptive | alpha | 0.05 | 0.0377 | 0.01159 | 2117 | 24.2 | 0.01086 | 2.89e-05 | 2.94e-05 | 621 |
| Host-level, random groups (no subscriptions) | alpha | 0.005 | 0.0045 | 0.00040 | 2127 | 28.6 | 0.00036 | 2.16e-05 | 9.09e-07 | 540 |
| Host-level, random groups (no subscriptions) | alpha | 0.01 | 0.0065 | 0.00065 | 2115 | 27.6 | 0.00066 | 2.27e-05 | 1.71e-06 | 557 |
| Host-level, random groups (no subscriptions) | alpha | 0.02 | 0.0097 | 0.00127 | 2108 | 26.8 | 0.00107 | 2.46e-05 | 2.95e-06 | 582 |
| Host-level, random groups (no subscriptions) | alpha | 0.05 | 0.0171 | 0.00299 | 2106 | 25.6 | 0.00281 | 2.70e-05 | 8.01e-06 | 610 |
| Host-level, random co-tenant groups | alpha | 0.005 | 0.0005 | 0.00004 | 2256 | 33.5 | 0.00003 | 2.23e-05 | 6.24e-08 | 578 |
| Host-level, random co-tenant groups | alpha | 0.01 | 0.0009 | 0.00006 | 2203 | 31.8 | 0.00005 | 2.08e-05 | 9.59e-08 | 538 |
| Host-level, random co-tenant groups | alpha | 0.02 | 0.0022 | 0.00017 | 2157 | 30.0 | 0.00014 | 2.03e-05 | 2.82e-07 | 522 |
| Host-level, random co-tenant groups | alpha | 0.05 | 0.0055 | 0.00058 | 2117 | 27.8 | 0.00050 | 2.25e-05 | 1.22e-06 | 556 |
| Host-level conformal, rolling | alpha | 0.005 | 0.0028 | 0.00022 | 2141 | 29.1 | 0.00021 | 2.11e-05 | 4.43e-07 | 531 |
| Host-level conformal, rolling | alpha | 0.01 | 0.0050 | 0.00051 | 2120 | 27.8 | 0.00043 | 2.24e-05 | 9.66e-07 | 554 |
| Host-level conformal, rolling | alpha | 0.02 | 0.0095 | 0.00124 | 2109 | 26.6 | 0.00115 | 2.49e-05 | 2.87e-06 | 586 |
| Host-level conformal, rolling | alpha | 0.05 | 0.0247 | 0.00566 | 2110 | 25.0 | 0.00540 | 2.78e-05 | 1.45e-05 | 615 |
| Host-level conformal, static | alpha | 0.005 | 0.0026 | 0.00020 | 2147 | 29.6 | 0.00017 | 2.09e-05 | 3.84e-07 | 529 |
| Host-level conformal, static | alpha | 0.01 | 0.0042 | 0.00038 | 2124 | 28.2 | 0.00034 | 2.20e-05 | 7.95e-07 | 544 |
| Host-level conformal, static | alpha | 0.02 | 0.0080 | 0.00102 | 2111 | 27.0 | 0.00092 | 2.42e-05 | 2.26e-06 | 574 |
| Host-level conformal, static | alpha | 0.05 | 0.0209 | 0.00439 | 2108 | 25.2 | 0.00404 | 2.74e-05 | 1.11e-05 | 613 |
| Local regression (Beloglazov-Buyya) | s | 1 | 0.5269 | 0.17276 | 2305 | 18.0 | 0.16831 | 1.94e-05 | 4.05e-04 | 356 |
| Local regression (Beloglazov-Buyya) | s | 1.2 | 0.0483 | 0.00520 | 2169 | 21.7 | 0.00552 | 1.24e-05 | 9.69e-06 | 227 |
| Local regression (Beloglazov-Buyya) | s | 1.4 | 0.0258 | 0.00177 | 2094 | 23.5 | 0.00162 | 3.58e-05 | 7.15e-06 | 701 |
| Local regression (Beloglazov-Buyya) | s | 1.6 | 0.0117 | 0.00064 | 2073 | 26.6 | 0.00061 | 4.36e-05 | 3.21e-06 | 887 |
| Local regression (Beloglazov-Buyya) | s | 1.8 | 0.0066 | 0.00030 | 2131 | 29.8 | 0.00031 | 4.42e-05 | 1.67e-06 | 977 |
| Local regression (Beloglazov-Buyya) | s | 2 | 0.0034 | 0.00015 | 2223 | 33.0 | 0.00017 | 4.56e-05 | 9.46e-07 | 1034 |
| MAD (Beloglazov-Buyya) | s | 1 | 0.1612 | 0.02931 | 2239 | 20.2 | 0.02915 | 9.83e-06 | 3.49e-05 | 233 |
| MAD (Beloglazov-Buyya) | s | 2 | 0.1211 | 0.01957 | 2223 | 20.5 | 0.01920 | 1.38e-05 | 3.20e-05 | 321 |
| MAD (Beloglazov-Buyya) | s | 3 | 0.1018 | 0.01555 | 2207 | 20.9 | 0.01505 | 2.00e-05 | 3.70e-05 | 461 |
| MAD (Beloglazov-Buyya) | s | 4 | 0.0943 | 0.01436 | 2199 | 21.1 | 0.01364 | 2.80e-05 | 4.55e-05 | 664 |
| MAD (Beloglazov-Buyya) | s | 6 | 0.0831 | 0.01351 | 2184 | 21.6 | 0.01237 | 4.75e-05 | 6.67e-05 | 1165 |
| MAD (Beloglazov-Buyya) | s | 8 | 0.0741 | 0.01272 | 2173 | 22.1 | 0.01155 | 6.90e-05 | 8.73e-05 | 1732 |
| Oracle (next window known) | - | 1 | 0.0000 | 0.00000 | 2312 | 19.0 | 0.00000 | 1.50e-05 | 0.00e+00 | 236 |
| Point forecast + threshold | theta | 0.7 | 0.0003 | 0.00002 | 2531 | 41.7 | 0.00002 | 2.45e-05 | 4.70e-08 | 667 |
| Point forecast + threshold | theta | 0.8 | 0.0007 | 0.00005 | 2347 | 36.5 | 0.00004 | 2.30e-05 | 1.02e-07 | 612 |
| Point forecast + threshold | theta | 0.9 | 0.0016 | 0.00012 | 2220 | 32.5 | 0.00010 | 2.16e-05 | 2.37e-07 | 567 |
| Point forecast + threshold | theta | 1 | 0.0037 | 0.00033 | 2140 | 29.3 | 0.00026 | 2.08e-05 | 6.61e-07 | 530 |
| Point forecast + threshold | theta | 1.1 | 0.0079 | 0.00080 | 2104 | 26.7 | 0.00071 | 2.06e-05 | 1.69e-06 | 491 |
| Point forecast + threshold | theta | 1.2 | 0.0186 | 0.00292 | 2106 | 24.6 | 0.00264 | 1.89e-05 | 5.68e-06 | 419 |
| Point forecast + threshold | theta | 1.3 | 0.0476 | 0.01195 | 2132 | 23.0 | 0.01060 | 1.52e-05 | 1.67e-05 | 326 |
| Point forecast + threshold | theta | 1.5 | 0.2180 | 0.10341 | 2203 | 20.2 | 0.09593 | 1.29e-05 | 1.29e-04 | 266 |
| Static threshold (THR) | theta | 0.3 | 0.0005 | 0.00003 | 2922 | 51.6 | 0.00002 | 1.05e-04 | 2.75e-07 | 2486 |
| Static threshold (THR) | theta | 0.4 | 0.0016 | 0.00010 | 2492 | 40.6 | 0.00009 | 1.01e-04 | 9.58e-07 | 2420 |
| Static threshold (THR) | theta | 0.5 | 0.0043 | 0.00028 | 2225 | 33.0 | 0.00023 | 9.50e-05 | 2.40e-06 | 2221 |
| Static threshold (THR) | theta | 0.6 | 0.0107 | 0.00070 | 2090 | 27.7 | 0.00059 | 8.83e-05 | 5.71e-06 | 1991 |
| Static threshold (THR) | theta | 0.7 | 0.0229 | 0.00167 | 2081 | 24.2 | 0.00140 | 6.01e-05 | 9.99e-06 | 1344 |
| Static threshold (THR) | theta | 0.8 | 0.0354 | 0.00256 | 2136 | 22.3 | 0.00251 | 2.01e-05 | 6.42e-06 | 456 |
| Static threshold (THR) | theta | 0.9 | 0.0646 | 0.00613 | 2194 | 21.2 | 0.00637 | 9.06e-06 | 7.33e-06 | 202 |
| Per-VM conformal, summed | alpha | 0.005 | 0.0000 | 0.00000 | 4978 | 104.7 | 0.00000 | 3.49e-05 | 0.00e+00 | 936 |
| Per-VM conformal, summed | alpha | 0.01 | 0.0000 | 0.00000 | 4138 | 82.8 | 0.00000 | 3.54e-05 | 0.00e+00 | 1015 |
| Per-VM conformal, summed | alpha | 0.02 | 0.0000 | 0.00000 | 3342 | 62.6 | 0.00000 | 3.20e-05 | 2.67e-09 | 907 |
| Per-VM conformal, summed | alpha | 0.05 | 0.0001 | 0.00001 | 2717 | 46.5 | 0.00001 | 2.40e-05 | 1.35e-08 | 666 |
| Per-VM conformal, summed | alpha | 0.1 | 0.0003 | 0.00002 | 2470 | 39.9 | 0.00001 | 2.03e-05 | 2.25e-08 | 555 |
| Per-VM conformal, summed | alpha | 0.2 | 0.0007 | 0.00004 | 2296 | 34.9 | 0.00003 | 1.91e-05 | 5.38e-08 | 513 |
| Per-VM conformal, summed | alpha | 0.3 | 0.0014 | 0.00009 | 2210 | 32.1 | 0.00007 | 1.95e-05 | 1.48e-07 | 512 |
| Per-VM conformal, summed | alpha | 0.5 | 0.0035 | 0.00031 | 2139 | 29.2 | 0.00026 | 2.10e-05 | 6.34e-07 | 534 |

## RQ2 - Energy at matched risk (competitor interpolated at the adaptive method's observed rate)

Positive saving = the adaptive host-level method uses less. Competitor curves are interpolated in log(risk) over their own knob values; seeds where the adaptive rate lies outside a competitor's range are left out.

| alpha | label | seeds_in_range | competitor_energy_kwh | ref_energy_kwh | energy_saving_pct | host_saving_pct | p_holm | A12_competitor_gt_ref |
|---|---|---|---|---|---|---|---|---|
| 0.005 | Per-VM conformal, summed | 13 | 2157 | 2151 | +0.3 | +0.9 | 1 | 0.52 |
| 0.005 | Gaussian chance constraint | 11 | 2128 | 2129 | -0.1 | +0.3 | 1 | 0.51 |
| 0.005 | Host-level, random co-tenant groups | 23 | 2164 | 2160 | +0.2 | +0.8 | 0.65 | 0.51 |
| 0.005 | Host-level conformal, static | 22 | 2170 | 2168 | +0.1 | +0.4 | 1 | 0.50 |
| 0.005 | Host-level, random groups (no subscriptions) | 15 | 2124 | 2122 | +0.1 | +0.6 | 1 | 0.51 |
| 0.005 | Host-level conformal, rolling | 23 | 2189 | 2188 | +0.1 | -0.1 | 1 | 0.50 |
| 0.005 | Point forecast + threshold | 30 | 2142 | 2136 | +0.3 | -0.0 | 1 | 0.51 |
| 0.005 | Gamma-robust | 9 | 2166 | 2153 | +0.6 | +1.7 | 1 | 0.54 |
| 0.005 | Static threshold (THR) | 30 | 2231 | 2136 | +4.1 | +8.3 | 0.017 | 0.60 |
| 0.005 | Local regression (Beloglazov-Buyya) | 19 | 2164 | 2167 | -0.2 | -2.4 | 1 | 0.48 |
| 0.005 | MAD (Beloglazov-Buyya) | 0 |  |  |  |  |  |  |
| 0.010 | Per-VM conformal, summed | 2 | 2216 | 2208 | +0.3 | +0.9 |  | 0.50 |
| 0.010 | Gaussian chance constraint | 3 | 2232 | 2221 | +0.5 | +1.9 |  | 0.78 |
| 0.010 | Host-level, random co-tenant groups | 11 | 2044 | 2039 | +0.3 | +1.5 | 0.15 | 0.55 |
| 0.010 | Host-level conformal, static | 30 | 2116 | 2115 | +0.1 | +0.3 | 1 | 0.50 |
| 0.010 | Host-level, random groups (no subscriptions) | 25 | 2134 | 2133 | +0.1 | +0.4 | 1 | 0.51 |
| 0.010 | Host-level conformal, rolling | 29 | 2125 | 2125 | +0.0 | -0.1 | 1 | 0.50 |
| 0.010 | Point forecast + threshold | 30 | 2116 | 2115 | +0.0 | -1.9 | 1 | 0.50 |
| 0.010 | Gamma-robust | 0 |  |  |  |  |  |  |
| 0.010 | Static threshold (THR) | 30 | 2152 | 2115 | +1.8 | +3.4 | 0.086 | 0.54 |
| 0.010 | Local regression (Beloglazov-Buyya) | 26 | 2165 | 2155 | +0.4 | -0.7 | 1 | 0.53 |
| 0.010 | MAD (Beloglazov-Buyya) | 0 |  |  |  |  |  |  |
| 0.020 | Per-VM conformal, summed | 0 |  |  |  |  |  |  |
| 0.020 | Gaussian chance constraint | 0 |  |  |  |  |  |  |
| 0.020 | Host-level, random co-tenant groups | 0 |  |  |  |  |  |  |
| 0.020 | Host-level conformal, static | 28 | 2090 | 2089 | +0.0 | -0.2 | 1 | 0.50 |
| 0.020 | Host-level, random groups (no subscriptions) | 18 | 2187 | 2188 | -0.1 | -0.0 | 1 | 0.50 |
| 0.020 | Host-level conformal, rolling | 30 | 2110 | 2109 | +0.1 | -0.1 | 0.58 | 0.51 |
| 0.020 | Point forecast + threshold | 30 | 2112 | 2109 | +0.1 | -4.1 | 1 | 0.51 |
| 0.020 | Gamma-robust | 0 |  |  |  |  |  |  |
| 0.020 | Static threshold (THR) | 29 | 2126 | 2119 | +0.4 | -2.0 | 1 | 0.51 |
| 0.020 | Local regression (Beloglazov-Buyya) | 30 | 2112 | 2109 | +0.2 | -3.8 | 1 | 0.50 |
| 0.020 | MAD (Beloglazov-Buyya) | 0 |  |  |  |  |  |  |
| 0.050 | Per-VM conformal, summed | 0 |  |  |  |  |  |  |
| 0.050 | Gaussian chance constraint | 0 |  |  |  |  |  |  |
| 0.050 | Host-level, random co-tenant groups | 0 |  |  |  |  |  |  |
| 0.050 | Host-level conformal, static | 0 |  |  |  |  |  |  |
| 0.050 | Host-level, random groups (no subscriptions) | 0 |  |  |  |  |  |  |
| 0.050 | Host-level conformal, rolling | 0 |  |  |  |  |  |  |
| 0.050 | Point forecast + threshold | 30 | 2130 | 2117 | +0.6 | -4.4 | 0.0032 | 0.52 |
| 0.050 | Gamma-robust | 0 |  |  |  |  |  |  |
| 0.050 | Static threshold (THR) | 24 | 2152 | 2133 | +0.8 | -6.8 | 0.7 | 0.53 |
| 0.050 | Local regression (Beloglazov-Buyya) | 30 | 2152 | 2117 | +1.5 | -8.4 | 0.017 | 0.53 |
| 0.050 | MAD (Beloglazov-Buyya) | 2 | 2114 | 2052 | +3.0 | -9.4 |  | 1.00 |

## RQ3 - Where the calibration scores come from

| knob | label | window_overload_rate | mean_q | energy_kwh | active_hosts |
|---|---|---|---|---|---|
| 0.005 | Host-level, random groups (no subscriptions) | 0.0045 | -0.39 | 2127 | 28.6 |
| 0.005 | Host-level, random co-tenant groups | 0.0005 | 1.82 | 2256 | 33.5 |
| 0.005 | Host-level conformal, static | 0.0026 | 0.09 | 2147 | 29.6 |
| 0.010 | Host-level, random groups (no subscriptions) | 0.0065 | -0.87 | 2115 | 27.6 |
| 0.010 | Host-level, random co-tenant groups | 0.0009 | 1.05 | 2203 | 31.8 |
| 0.010 | Host-level conformal, static | 0.0042 | -0.61 | 2124 | 28.2 |
| 0.020 | Host-level, random groups (no subscriptions) | 0.0097 | -1.34 | 2108 | 26.8 |
| 0.020 | Host-level, random co-tenant groups | 0.0022 | 0.26 | 2157 | 30.0 |
| 0.020 | Host-level conformal, static | 0.0080 | -1.28 | 2111 | 27.0 |
| 0.050 | Host-level, random groups (no subscriptions) | 0.0171 | -2.00 | 2106 | 25.6 |
| 0.050 | Host-level, random co-tenant groups | 0.0055 | -0.80 | 2117 | 27.8 |
| 0.050 | Host-level conformal, static | 0.0209 | -2.32 | 2108 | 25.2 |

## RQ4 - Drift: overall and worst-day rate; step size of the adaptive update

| method | knob | eta | seeds | overall | worst_day |
|---|---|---|---|---|---|
| gauss | 0.005 |  | 30 | 0.0007 | 0.0038 |
| hl_adaptive | 0.005 | 0.001 | 10 | 0.0034 | 0.0089 |
| hl_adaptive | 0.005 | 0.002 | 30 | 0.0032 | 0.0094 |
| hl_adaptive | 0.005 | 0.005 | 10 | 0.0029 | 0.0072 |
| hl_rolling | 0.005 |  | 30 | 0.0028 | 0.0084 |
| hl_static | 0.005 |  | 30 | 0.0026 | 0.0080 |
| gauss | 0.010 |  | 30 | 0.0008 | 0.0040 |
| hl_adaptive | 0.010 | 0.001 | 10 | 0.0065 | 0.0150 |
| hl_adaptive | 0.010 | 0.002 | 30 | 0.0065 | 0.0155 |
| hl_adaptive | 0.010 | 0.005 | 10 | 0.0063 | 0.0148 |
| hl_rolling | 0.010 |  | 30 | 0.0050 | 0.0125 |
| hl_static | 0.010 |  | 30 | 0.0042 | 0.0109 |
| gauss | 0.020 |  | 30 | 0.0010 | 0.0041 |
| hl_adaptive | 0.020 | 0.001 | 10 | 0.0132 | 0.0269 |
| hl_adaptive | 0.020 | 0.002 | 30 | 0.0139 | 0.0301 |
| hl_adaptive | 0.020 | 0.005 | 10 | 0.0137 | 0.0268 |
| hl_rolling | 0.020 |  | 30 | 0.0095 | 0.0213 |
| hl_static | 0.020 |  | 30 | 0.0080 | 0.0183 |
| gauss | 0.050 |  | 30 | 0.0013 | 0.0049 |
| hl_adaptive | 0.050 | 0.001 | 10 | 0.0345 | 0.0588 |
| hl_adaptive | 0.050 | 0.002 | 30 | 0.0377 | 0.0717 |
| hl_adaptive | 0.050 | 0.005 | 10 | 0.0390 | 0.0677 |
| hl_rolling | 0.050 |  | 30 | 0.0247 | 0.0469 |
| hl_static | 0.050 |  | 30 | 0.0209 | 0.0414 |
| gauss | 0.100 |  | 30 | 0.0014 | 0.0052 |
| gauss | 0.200 |  | 30 | 0.0021 | 0.0065 |
| gauss | 0.300 |  | 30 | 0.0023 | 0.0070 |
| gauss | 0.500 |  | 30 | 0.0037 | 0.0096 |

## RQ5 - Decision time against fleet size (BFD engine)

| method | n_vms | seeds | active_hosts | window_overload_rate | decision_ms_mean | decision_ms_max |
|---|---|---|---|---|---|---|
| gauss | 1000 | 10 | 11.9 | 0.0017 | 0.16 | 11.0 |
| gauss | 2000 | 10 | 23.3 | 0.0013 | 0.33 | 6.7 |
| gauss | 4000 | 10 | 43.8 | 0.0006 | 0.81 | 19.9 |
| gauss | 5972 | 1 | 67.3 | 0.0007 | 1.21 | 12.6 |
| hl_adaptive | 1000 | 10 | 10.2 | 0.0052 | 0.19 | 4.5 |
| hl_adaptive | 2000 | 10 | 19.7 | 0.0072 | 0.42 | 9.6 |
| hl_adaptive | 4000 | 10 | 35.8 | 0.0074 | 1.02 | 22.3 |
| hl_adaptive | 5972 | 1 | 55.2 | 0.0078 | 1.37 | 10.8 |
| vm_conf | 1000 | 10 | 28.0 | 0.0000 | 0.13 | 3.5 |
| vm_conf | 2000 | 10 | 55.9 | 0.0000 | 0.31 | 10.9 |
| vm_conf | 4000 | 10 | 110.8 | 0.0000 | 0.93 | 21.8 |
| vm_conf | 5972 | 1 | 167.6 | 0.0000 | 1.63 | 13.4 |

## Sensitivity: 512 GB hosts (memory binds more often)

| method | knob | seeds | window_overload_rate | energy_kwh | active_hosts |
|---|---|---|---|---|---|
| gauss | 0.01 | 10 | 0.0003 | 2313 | 35.7 |
| hl_adaptive | 0.01 | 10 | 0.0008 | 2266 | 34.0 |
| hl_static | 0.01 | 10 | 0.0006 | 2270 | 34.1 |
| vm_conf | 0.01 | 10 | 0.0000 | 4151 | 83.3 |

## CloudSim Plus replay check

Energy difference CloudSim Plus vs engine: mean -1.88%, range -6.35% to +0.02% over 12 runs.
