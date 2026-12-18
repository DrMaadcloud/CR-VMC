# Step 2 - Next-hour peak forecaster

Global LightGBM quantile models (q50: 1993 trees, q90: 238 trees), trained on 1,575,827 VM-hours. Test period: hours 504-719.

| Test period | MAE (CPU %) | MAE (cores) |
|---|---|---|
| LightGBM median | 4.30 | 0.130 |
| Naive: last hour's peak | 10.67 | 0.276 |
| Naive: same hour yesterday | 5.31 | 0.165 |

* 90% quantile coverage on test: 90.1% (nominal 90%); mean q90 - q50 width 7.61 CPU points; sigma_hat at its floor for 2.8% of VM-hours.
* Pinball loss on test: q50 2.152, q90 1.424.
* Top features by gain (q50): lag_24 71%, last_max 8%, lag_23 3%, last_mean 3%, hour_of_day 2%.
