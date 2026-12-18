# Step 3 - Offline coverage check

216 test hours, about 268 host-sized groups per hour (median 26 VMs, 64 allocated cores per group). Observed rate = share of groups whose realised peak exceeds the capacity the method would grant, i.e. the overload frequency of the tightest host each method accepts. Capacity saving is relative to reserving every VM's full allocation.

## All methods at alpha = 1.00%

| Method | Observed rate | 95% CI | Worst day | Capacity saving |
|---|---|---|---|---|
| Point forecast, no margin | 5.52% | 5.26% to 5.80% | 6.75% | 78.16% |
| Sum of per-VM 90% quantiles | 0.76% | 0.65% to 0.88% | 1.18% | 70.23% |
| Gaussian chance constraint | 0.98% | 0.85% to 1.12% | 1.31% | 73.29% |
| Per-VM conformal, summed (beta = alpha) | 0.07% | 0.03% to 0.13% | 0.23% | 38.26% |
| Per-VM conformal, summed (beta = alpha/k) | 0.02% | 0.00% to 0.05% | 0.11% | 2.47% |
| Host-level conformal, calibration ignores subscriptions | 2.31% | 2.13% to 2.49% | 3.40% | 76.27% |
| Host-level conformal, static | 0.84% | 0.71% to 0.98% | 1.17% | 72.86% |
| Host-level conformal, rolling | 0.93% | 0.82% to 1.06% | 1.24% | 73.12% |
| Host-level conformal, adaptive (eta = 0.01) | 0.96% | 0.83% to 1.11% | 1.43% | 73.29% |
| Host-level conformal, adaptive (eta = 0.05) | 0.97% | 0.84% to 1.12% | 1.51% | 73.39% |
| Host-level conformal, adaptive (eta = 0.2) | 1.00% | 0.86% to 1.14% | 1.23% | 73.21% |

## Host-level conformal across risk targets

| alpha | Static | Rolling | Adaptive (eta 0.01, eta 0.05, eta 0.2) | Gaussian | Per-VM summed |
|---|---|---|---|---|---|
| 0.50% | 0.44% | 0.43% | 0.45% / 0.49% / 0.50% | 0.81% | 0.05% |
| 1.00% | 0.84% | 0.93% | 0.96% / 0.97% / 1.00% | 0.98% | 0.07% |
| 2.00% | 1.82% | 1.87% | 1.91% / 1.95% / 1.99% | 1.11% | 0.13% |
| 5.00% | 4.91% | 4.84% | 4.90% / 4.95% / 4.99% | 1.44% | 0.35% |

## Readings for the research questions

* RQ1 (validity): static host-level conformal stays at or below alpha for 4 of 4 targets (0.50%, 1.00%, 2.00%, 5.00%). Theorem 1 holds only under exchangeability, so any excess here measures drift between the calibration and test days.
* RQ3 (correlation): conformal quantile with subscription-preserving groups vs groups that ignore subscriptions: alpha 0.50%: 3.07 vs 1.38; alpha 1.00%: 1.98 vs 0.70; alpha 2.00%: 0.96 vs 0.22; alpha 5.00%: 0.08 vs -0.35. Per-VM bounds summed at beta = alpha give 0.05%, 0.07%, 0.13%, 0.35% overload; with the alpha/k correction the saving drops to 0.98%, 2.47%, 4.74%, 10.41%.
* RQ4 (drift), adaptive eta 0.01: long-run rate 0.45% (Theorem 2 bound 1.19%), 0.96% (Theorem 2 bound 1.93%), 1.91% (Theorem 2 bound 3.39%), 4.90% (Theorem 2 bound 7.78%).
* RQ4 (drift), adaptive eta 0.05: long-run rate 0.49% (Theorem 2 bound 1.01%), 0.97% (Theorem 2 bound 1.56%), 1.95% (Theorem 2 bound 2.65%), 4.95% (Theorem 2 bound 5.93%).
* RQ4 (drift), adaptive eta 0.2: long-run rate 0.50% (Theorem 2 bound 0.97%), 1.00% (Theorem 2 bound 1.49%), 1.99% (Theorem 2 bound 2.51%), 4.99% (Theorem 2 bound 5.58%).

Files: summary.csv (all methods and targets), daily.csv, windows.csv, alpha_trajectory.csv, settings_and_quantiles.json.
