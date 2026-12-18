# Step 1 - Azure 2019 sample profile

Kept 5,972 of 6,000 VMs from 428 subscriptions over 30.0 days.

* Missing readings: 0.208% before cleaning, 0.054% after filling gaps of at most 3 readings; 28 VMs dropped for more than 5% missing.
* Median VM: mean CPU 4.1%, 95th percentile 5.9%, 99th percentile of 5-min peaks 39.3%.
* Fleet: mean utilisation of allocated cores 6.4%, hourly peak-to-mean ratio 1.28.
* Hourly peak CPU correlation: within subscription mean 0.17 (16% of pairs above 0.5) against 0.01 (2%) across subscriptions.

Core buckets are taken at their label; the open '>24' bucket is set to 32 cores.
