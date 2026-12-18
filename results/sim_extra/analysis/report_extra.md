# Follow-up experiments: tuning transfer and adaptive cap

## Tuning transfer (knob chosen on the calibration days, judged on the test days)

Competitors' knobs are selected per seed as the most consolidating value whose calibration-day overload rate is at most alpha; the conformal rules receive alpha directly. Violation share = fraction of the 30 seeds whose test-day rate exceeds alpha.

### alpha = 0.005

| method | admissible knob found | knob at grid edge | calibration-day rate | delivered (mean) | delivered (p90) | seeds violating alpha | energy kWh | vs adaptive | Holm p | hosts |
|---|---|---|---|---|---|---|---|---|---|---|
| Gaussian chance constraint | 100% | 70% | 0.0018 | 0.0033 | 0.0089 | 27% | 2152 | +0.8% | 0.331 | 29.8 |
| Per-VM conformal (summed) | 100% | 80% | 0.0018 | 0.0031 | 0.0071 | 20% | 2251 | +5.4% | 0.232 | 32.4 |
| Point forecast + headroom | 100% | 0% | 0.0027 | 0.0046 | 0.0089 | 37% | 2131 | -0.2% | 0.667 | 27.9 |
| Gamma-robust | 100% | 77% | 0.0013 | 0.0026 | 0.0060 | 23% | 2172 | +1.7% | 0.000144 | 30.7 |
| Static threshold (THR) | 100% | 0% | 0.0027 | 0.0048 | 0.0072 | 47% | 2197 | +2.8% | 0.597 | 30.3 |
| MAD | 0% | 73% | 0.0725 | 0.0747 | 0.1016 | 100% | 2177 | +1.9% | 0.0249 | 22.0 |
| Local regression (LR) | 90% | 33% | 0.0031 | 0.0053 | 0.0103 | 50% | 2130 | -0.3% | 1 | 28.6 |
| HL conformal, static | 100% | 0% |  | 0.0026 | 0.0053 | 17% | 2147 | +0.5% | 0.0295 | 29.6 |
| HL conformal, rolling | 100% | 0% |  | 0.0028 | 0.0046 | 3% | 2141 | +0.2% | 0.0361 | 29.1 |
| HL conformal, adaptive (cap 2a) | 100% | 0% |  | 0.0032 | 0.0050 | 13% | 2136 |  |  | 28.7 |
| HL conformal, adaptive (cap 5a) | 100% | 0% |  | 0.0037 | 0.0049 | 10% | 2134 | -0.1% | 0.307 | 28.5 |

### alpha = 0.01

| method | admissible knob found | knob at grid edge | calibration-day rate | delivered (mean) | delivered (p90) | seeds violating alpha | energy kWh | vs adaptive | Holm p | hosts |
|---|---|---|---|---|---|---|---|---|---|---|
| Gaussian chance constraint | 100% | 77% | 0.0020 | 0.0035 | 0.0093 | 3% | 2149 | +1.6% | 4.43e-07 | 29.7 |
| Per-VM conformal (summed) | 100% | 87% | 0.0022 | 0.0035 | 0.0091 | 7% | 2246 | +6.2% | 3.35e-07 | 32.2 |
| Point forecast + headroom | 100% | 0% | 0.0057 | 0.0090 | 0.0146 | 27% | 2109 | -0.3% | 0.635 | 26.0 |
| Gamma-robust | 100% | 77% | 0.0013 | 0.0026 | 0.0060 | 0% | 2172 | +2.7% | 7.45e-08 | 30.7 |
| Static threshold (THR) | 100% | 0% | 0.0049 | 0.0071 | 0.0109 | 23% | 2149 | +1.6% | 1 | 28.4 |
| MAD | 0% | 73% | 0.0725 | 0.0747 | 0.1016 | 100% | 2177 | +2.9% | 1.13e-06 | 22.0 |
| Local regression (LR) | 100% | 20% | 0.0055 | 0.0077 | 0.0129 | 30% | 2116 | +0.0% | 1 | 27.1 |
| HL conformal, static | 100% | 0% |  | 0.0042 | 0.0075 | 0% | 2124 | +0.4% | 0.000128 | 28.2 |
| HL conformal, rolling | 100% | 0% |  | 0.0050 | 0.0082 | 0% | 2120 | +0.2% | 0.0597 | 27.8 |
| HL conformal, adaptive (cap 2a) | 100% | 0% |  | 0.0065 | 0.0099 | 7% | 2115 |  |  | 27.2 |
| HL conformal, adaptive (cap 5a) | 100% | 0% |  | 0.0075 | 0.0099 | 7% | 2115 | -0.0% | 1 | 27.0 |

### alpha = 0.02

| method | admissible knob found | knob at grid edge | calibration-day rate | delivered (mean) | delivered (p90) | seeds violating alpha | energy kWh | vs adaptive | Holm p | hosts |
|---|---|---|---|---|---|---|---|---|---|---|
| Gaussian chance constraint | 100% | 77% | 0.0020 | 0.0035 | 0.0093 | 0% | 2149 | +1.9% | 8.61e-07 | 29.7 |
| Per-VM conformal (summed) | 100% | 87% | 0.0022 | 0.0035 | 0.0091 | 0% | 2246 | +6.5% | 3.35e-07 | 32.2 |
| Point forecast + headroom | 100% | 0% | 0.0113 | 0.0154 | 0.0258 | 27% | 2107 | -0.1% | 1 | 24.7 |
| Gamma-robust | 100% | 77% | 0.0013 | 0.0026 | 0.0060 | 0% | 2172 | +3.0% | 1.38e-07 | 30.7 |
| Static threshold (THR) | 100% | 3% | 0.0114 | 0.0129 | 0.0175 | 7% | 2133 | +1.2% | 0.137 | 25.9 |
| MAD | 3% | 73% | 0.0725 | 0.0747 | 0.1016 | 97% | 2177 | +3.2% | 7.45e-08 | 22.0 |
| Local regression (LR) | 100% | 0% | 0.0117 | 0.0141 | 0.0232 | 23% | 2109 | +0.0% | 1 | 25.1 |
| HL conformal, static | 100% | 0% |  | 0.0080 | 0.0123 | 0% | 2111 | +0.1% | 1 | 27.0 |
| HL conformal, rolling | 100% | 0% |  | 0.0095 | 0.0147 | 0% | 2109 | -0.0% | 1 | 26.6 |
| HL conformal, adaptive (cap 2a) | 100% | 0% |  | 0.0139 | 0.0192 | 0% | 2109 |  |  | 26.0 |
| HL conformal, adaptive (cap 5a) | 100% | 0% |  | 0.0153 | 0.0192 | 0% | 2110 | +0.1% | 0.342 | 25.8 |

### alpha = 0.05

| method | admissible knob found | knob at grid edge | calibration-day rate | delivered (mean) | delivered (p90) | seeds violating alpha | energy kWh | vs adaptive | Holm p | hosts |
|---|---|---|---|---|---|---|---|---|---|---|
| Gaussian chance constraint | 100% | 77% | 0.0020 | 0.0035 | 0.0093 | 0% | 2149 | +1.5% | 0.00782 | 29.7 |
| Per-VM conformal (summed) | 100% | 87% | 0.0022 | 0.0035 | 0.0091 | 0% | 2246 | +6.1% | 0.000699 | 32.2 |
| Point forecast + headroom | 100% | 3% | 0.0246 | 0.0344 | 0.0581 | 17% | 2122 | +0.2% | 1 | 23.4 |
| Gamma-robust | 100% | 77% | 0.0013 | 0.0026 | 0.0060 | 0% | 2172 | +2.6% | 9.76e-06 | 30.7 |
| Static threshold (THR) | 100% | 20% | 0.0303 | 0.0287 | 0.0403 | 0% | 2133 | +0.8% | 0.425 | 23.1 |
| MAD | 20% | 80% | 0.0753 | 0.0764 | 0.1016 | 83% | 2177 | +2.8% | 7.45e-08 | 22.0 |
| Local regression (LR) | 100% | 0% | 0.0297 | 0.0296 | 0.0456 | 7% | 2136 | +0.9% | 0.0886 | 22.9 |
| HL conformal, static | 100% | 0% |  | 0.0209 | 0.0322 | 0% | 2108 | -0.4% | 5.05e-05 | 25.2 |
| HL conformal, rolling | 100% | 0% |  | 0.0247 | 0.0331 | 0% | 2110 | -0.3% | 0.000144 | 25.0 |
| HL conformal, adaptive (cap 2a) | 100% | 0% |  | 0.0377 | 0.0445 | 0% | 2117 |  |  | 24.2 |
| HL conformal, adaptive (cap 5a) | 100% | 0% |  | 0.0413 | 0.0450 | 0% | 2119 | +0.1% | 0.0259 | 24.1 |

## Adaptive update: cap 2 alpha versus cap 5 alpha (30 seeds, 3,000 VMs)

| alpha | variant | delivered (mean) | delivered (max seed) | seeds violating alpha | worst day (mean) | final alpha_t | energy kWh | hosts | migrations/h |
|---|---|---|---|---|---|---|---|---|---|
| 0.005 | static | 0.0026 | 0.0079 | 17% | 0.0080 | 0.0050 | 2147 | 29.6 | 529 |
| 0.005 | adaptive cap 2a | 0.0032 | 0.0053 | 13% | 0.0094 | 0.0082 | 2136 | 28.7 | 540 |
| 0.005 | adaptive cap 5a | 0.0037 | 0.0053 | 10% | 0.0109 | 0.0120 | 2134 | 28.5 | 542 |
| 0.01 | static | 0.0042 | 0.0094 | 0% | 0.0109 | 0.0100 | 2124 | 28.2 | 544 |
| 0.01 | adaptive cap 2a | 0.0065 | 0.0104 | 7% | 0.0155 | 0.0162 | 2115 | 27.2 | 565 |
| 0.01 | adaptive cap 5a | 0.0075 | 0.0106 | 7% | 0.0184 | 0.0232 | 2115 | 27.0 | 570 |
| 0.02 | static | 0.0080 | 0.0138 | 0% | 0.0183 | 0.0200 | 2111 | 27.0 | 574 |
| 0.02 | adaptive cap 2a | 0.0139 | 0.0198 | 0% | 0.0301 | 0.0339 | 2109 | 26.0 | 596 |
| 0.02 | adaptive cap 5a | 0.0153 | 0.0198 | 0% | 0.0340 | 0.0446 | 2110 | 25.8 | 600 |
| 0.05 | static | 0.0209 | 0.0337 | 0% | 0.0414 | 0.0500 | 2108 | 25.2 | 613 |
| 0.05 | adaptive cap 2a | 0.0377 | 0.0454 | 0% | 0.0717 | 0.0885 | 2117 | 24.2 | 621 |
| 0.05 | adaptive cap 5a | 0.0413 | 0.0466 | 0% | 0.0774 | 0.0957 | 2119 | 24.1 | 623 |
