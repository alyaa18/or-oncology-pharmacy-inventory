# EXPERIMENT LOG

Every simulation or optimisation run is appended here by the scripts: date, stage, configuration
hash, seed, number of replications, runtime, and where the outputs live. The configuration hash
is `orinv.config.config_hash()`, a SHA-256 prefix of the modelling settings, so two runs with the
same hash are comparable.

| Date | Stage | Config hash | Seed | Replications | Runtime | Outputs |
|---|---|---|---|---|---|---|
| 2026-11-20 | 3 - scenarios S0/S1/S2 | 51364d2b8e18 | 20260401 | 1000 | 27.3 s | `results/run_03_results.npz`, `results/tables/scenario_*.csv` |
| 2026-11-25 | 4 - optimisation S3/S4/S5 | 51364d2b8e18 | 20260401 | 1000 | 45.9 s | `results/run_04_results.npz`, `results/tables/allocation.csv`, `results/tables/scenario_*_opt.csv` |
| 2026-11-22 | 4 - optimisation S3/S4/S5 | 51364d2b8e18 | 20260401 | 1000 | 41.8 s | `results/run_04_results.npz`, `results/tables/allocation.csv`, `results/tables/scenario_*_opt.csv` |
| 2026-11-22 | 4 - optimisation S3/S4/S5 | 51364d2b8e18 | 20260401 | 1000 | 36.9 s | `results/run_04_results.npz`, `results/tables/allocation.csv`, `results/tables/scenario_*_opt.csv` |

Machine: Windows, Python 3.11.9, pandas / numpy / PuLP 3.3.2 (CBC).
