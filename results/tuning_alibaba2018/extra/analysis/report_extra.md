# Follow-up experiments: tuning transfer and adaptive cap

## Tuning transfer (knob chosen on the calibration days, judged on the test days)

Competitors' knobs are selected per seed as the most consolidating value whose calibration-day overload rate is at most alpha; the conformal rules receive alpha directly. Violation share = fraction of the 30 seeds whose test-day rate exceeds alpha.

### alpha = 0.005

| method | admissible knob found | knob at grid edge | calibration-day rate | delivered (mean) | delivered (p90) | seeds violating alpha | energy kWh | vs adaptive | Holm p | hosts |
|---|---|---|---|---|---|---|---|---|---|---|
| Gaussian chance constraint | 77% | 43% | 0.0045 | 0.0057 | 0.0089 | 50% | 819 | -2.3% | 0.848 | 28.4 |
| Per-VM conformal (summed) | 100% | 27% | 0.0015 | 0.0025 | 0.0062 | 13% | 1100 | +31.2% | 0.181 | 53.4 |
| Point forecast + headroom | 100% | 50% | 0.0008 | 0.0012 | 0.0036 | 7% | 823 | -1.8% | 1 | 32.6 |
| Gamma-robust | 100% | 30% | 0.0023 | 0.0041 | 0.0072 | 43% | 817 | -2.5% | 1 | 29.2 |
| Static threshold (THR) | 100% | 0% | 0.0015 | 0.0024 | 0.0038 | 3% | 814 | -2.8% | 2.16e-06 | 32.7 |
| MAD | 0% | 60% | 0.0645 | 0.0672 | 0.1008 | 100% | 843 | +0.6% | 0.00367 | 26.1 |
| Local regression (LR) | 100% | 0% | 0.0015 | 0.0024 | 0.0043 | 7% | 809 | -3.5% | 0.00176 | 31.7 |
| HL conformal, static | 100% | 0% |  | 0.0053 | 0.0084 | 40% | 818 | -2.4% | 0.547 | 28.4 |
| HL conformal, rolling | 100% | 0% |  | 0.0050 | 0.0063 | 57% | 817 | -2.6% | 1 | 28.8 |
| HL conformal, adaptive (cap 2a) | 100% | 0% |  | 0.0048 | 0.0063 | 33% | 838 |  |  | 31.0 |

### alpha = 0.01

| method | admissible knob found | knob at grid edge | calibration-day rate | delivered (mean) | delivered (p90) | seeds violating alpha | energy kWh | vs adaptive | Holm p | hosts |
|---|---|---|---|---|---|---|---|---|---|---|
| Gaussian chance constraint | 97% | 10% | 0.0080 | 0.0081 | 0.0145 | 27% | 823 | -0.6% | 1 | 27.9 |
| Per-VM conformal (summed) | 100% | 10% | 0.0037 | 0.0051 | 0.0129 | 17% | 928 | +12.1% | 1 | 37.8 |
| Point forecast + headroom | 100% | 17% | 0.0036 | 0.0037 | 0.0075 | 7% | 820 | -1.0% | 0.18 | 30.0 |
| Gamma-robust | 100% | 13% | 0.0062 | 0.0088 | 0.0186 | 30% | 824 | -0.5% | 1 | 27.9 |
| Static threshold (THR) | 100% | 0% | 0.0015 | 0.0024 | 0.0038 | 0% | 814 | -1.6% | 6.71e-08 | 32.7 |
| MAD | 0% | 60% | 0.0645 | 0.0672 | 0.1008 | 100% | 843 | +1.8% | 9.86e-05 | 26.1 |
| Local regression (LR) | 100% | 0% | 0.0019 | 0.0027 | 0.0045 | 0% | 807 | -2.5% | 6.71e-08 | 31.4 |
| HL conformal, static | 100% | 0% |  | 0.0083 | 0.0122 | 23% | 824 | -0.4% | 0.0526 | 27.6 |
| HL conformal, rolling | 100% | 0% |  | 0.0077 | 0.0096 | 10% | 822 | -0.7% | 1 | 27.8 |
| HL conformal, adaptive (cap 2a) | 100% | 0% |  | 0.0081 | 0.0092 | 7% | 828 |  |  | 28.4 |

### alpha = 0.02

| method | admissible knob found | knob at grid edge | calibration-day rate | delivered (mean) | delivered (p90) | seeds violating alpha | energy kWh | vs adaptive | Holm p | hosts |
|---|---|---|---|---|---|---|---|---|---|---|
| Gaussian chance constraint | 100% | 23% | 0.0164 | 0.0183 | 0.0301 | 27% | 837 | +0.7% | 0.0228 | 26.6 |
| Per-VM conformal (summed) | 100% | 33% | 0.0130 | 0.0167 | 0.0317 | 33% | 872 | +4.9% | 1 | 30.0 |
| Point forecast + headroom | 100% | 0% | 0.0120 | 0.0135 | 0.0280 | 27% | 829 | -0.2% | 1 | 27.3 |
| Gamma-robust | 100% | 53% | 0.0152 | 0.0157 | 0.0224 | 27% | 835 | +0.5% | 0.0512 | 26.7 |
| Static threshold (THR) | 100% | 0% | 0.0099 | 0.0114 | 0.0187 | 10% | 812 | -2.4% | 6.71e-08 | 30.2 |
| MAD | 0% | 60% | 0.0645 | 0.0672 | 0.1008 | 100% | 843 | +1.4% | 1.08e-07 | 26.1 |
| Local regression (LR) | 100% | 0% | 0.0068 | 0.0083 | 0.0198 | 10% | 810 | -2.5% | 6.71e-08 | 30.1 |
| HL conformal, static | 100% | 0% |  | 0.0142 | 0.0183 | 7% | 833 | +0.2% | 0.0391 | 26.8 |
| HL conformal, rolling | 100% | 0% |  | 0.0123 | 0.0162 | 3% | 830 | -0.2% | 0.0128 | 27.1 |
| HL conformal, adaptive (cap 2a) | 100% | 0% |  | 0.0134 | 0.0156 | 0% | 831 |  |  | 26.9 |

### alpha = 0.05

| method | admissible knob found | knob at grid edge | calibration-day rate | delivered (mean) | delivered (p90) | seeds violating alpha | energy kWh | vs adaptive | Holm p | hosts |
|---|---|---|---|---|---|---|---|---|---|---|
| Gaussian chance constraint | 100% | 90% | 0.0231 | 0.0288 | 0.0389 | 0% | 848 | +0.0% | 1 | 25.8 |
| Per-VM conformal (summed) | 100% | 97% | 0.0231 | 0.0299 | 0.0411 | 0% | 849 | +0.1% | 1 | 25.8 |
| Point forecast + headroom | 100% | 0% | 0.0230 | 0.0293 | 0.0411 | 0% | 848 | +0.1% | 1 | 25.8 |
| Gamma-robust | 100% | 73% | 0.0179 | 0.0176 | 0.0245 | 0% | 838 | -1.2% | 6.71e-08 | 26.5 |
| Static threshold (THR) | 100% | 0% | 0.0315 | 0.0329 | 0.0524 | 23% | 821 | -3.1% | 6.71e-08 | 27.6 |
| MAD | 37% | 57% | 0.0650 | 0.0674 | 0.1008 | 77% | 843 | -0.6% | 0.12 | 26.0 |
| Local regression (LR) | 100% | 0% | 0.0278 | 0.0269 | 0.0606 | 13% | 820 | -3.3% | 6.71e-08 | 27.5 |
| HL conformal, static | 100% | 0% |  | 0.0286 | 0.0352 | 0% | 848 | +0.1% | 1 | 25.8 |
| HL conformal, rolling | 100% | 0% |  | 0.0248 | 0.0289 | 0% | 844 | -0.4% | 5.22e-07 | 26.1 |
| HL conformal, adaptive (cap 2a) | 100% | 0% |  | 0.0275 | 0.0315 | 0% | 848 |  |  | 25.9 |

## Adaptive update: cap 2 alpha versus cap 5 alpha (30 seeds, 3,000 VMs)

| alpha | variant | delivered (mean) | delivered (max seed) | seeds violating alpha | worst day (mean) | final alpha_t | energy kWh | hosts | migrations/h |
|---|---|---|---|---|---|---|---|---|---|
| 0.005 | static | 0.0053 | 0.0123 | 40% | 0.0084 | 0.0050 | 818 | 28.4 | 341 |
| 0.005 | adaptive cap 2a | 0.0048 | 0.0087 | 33% | 0.0077 | 0.0052 | 838 | 31.0 | 390 |
| 0.01 | static | 0.0083 | 0.0159 | 23% | 0.0127 | 0.0100 | 824 | 27.6 | 272 |
| 0.01 | adaptive cap 2a | 0.0081 | 0.0137 | 7% | 0.0121 | 0.0131 | 828 | 28.4 | 294 |
| 0.02 | static | 0.0142 | 0.0224 | 7% | 0.0224 | 0.0200 | 833 | 26.8 | 220 |
| 0.02 | adaptive cap 2a | 0.0134 | 0.0198 | 0% | 0.0201 | 0.0308 | 831 | 26.9 | 225 |
| 0.05 | static | 0.0286 | 0.0447 | 0% | 0.0477 | 0.0500 | 848 | 25.8 | 188 |
| 0.05 | adaptive cap 2a | 0.0275 | 0.0349 | 0% | 0.0404 | 0.0874 | 848 | 25.9 | 184 |
