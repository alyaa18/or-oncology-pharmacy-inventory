# OR in Healthcare - Oncology Pharmacy Inventory (mini research project)

A reproduction and extension of the risk-informed inventory framework of Rojas and Castro
(*Systems* 2026, 14(4), 358) on the Zenodo oncology-pharmacy dataset (doi:10.5281/zenodo.18851842).
We recompute ABC-XYZ segmentation, the Logistic Risk Index and continuous-review (s,Q) parameters,
evaluate them with a daily Monte Carlo simulator, and add a MILP that allocates service factors
instead of using the paper's lookup table. Every number in the paper is read from `results/`.

**Current state:** Stages 0-3 are implemented (data, baseline reproduction, simulator).
Stages 4-7 exist as templates with `TODO` markers and `NotImplementedError` stubs.

## Install

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

Python 3.11 is recommended. Verify the solver:

```bash
python -c "import pulp; print(pulp.listSolvers(onlyAvailable=True))"
```

## Run order

| Step | Command | Produces |
|---|---|---|
| 1 | `python scripts/run_01_preprocess.py` | `data/processed/*` |
| 2 | `python scripts/run_02_validate_baseline.py` | `results/tables/validation_*.csv`, `items_enriched.csv` |
| 3 | `python scripts/run_03_simulate.py --reps 1000` | `results/tables/scenario_*.csv`, `run_03_results.npz` |
| 4 | `python scripts/run_04_optimize.py` | S3/S4/S5 allocation, stress and sensitivity tables |
| 5 | `python scripts/run_05_compare_export.py` | comparison tables, figures, Excel workbook |
| all | `python scripts/run_all.py` | everything, stopping at the first failure |
| tests | `python -m pytest tests/` | test results |

## File map

| File | Purpose | Owner |
|---|---|---|
| `src/orinv/config.py` | paths, modelling constants, config hash | A |
| `src/orinv/data_loading.py` | read the raw workbooks as published | A |
| `src/orinv/preprocessing.py` | build the item master, lead times, events, costs | A |
| `src/orinv/segmentation.py` | ABC-XYZ recomputation and comparison | A |
| `src/orinv/lri.py` | Logistic Risk Index components and tiers | A |
| `src/orinv/policy.py` | safety stock, reorder point, EOQ, scenario parameters | A |
| `src/orinv/simulation.py` | daily (s,Q) Monte Carlo simulator with CRN | A |
| `src/orinv/kpis.py` | KPIs, 95% CIs, paired differences, sustainability | A |
| `src/orinv/optimization.py` | MILP service-factor allocation (S3, S5) - *template* | A |
| `src/orinv/goal_programming.py` | goal-programming variant (S4) - *template* | A |
| `src/orinv/scenarios.py` | S3/S4/S5 registration - *template* | A |
| `src/orinv/stress_sensitivity.py` | stress tests and simulator sensitivities - *template* | B |
| `src/orinv/plotting.py` | every figure in `results/figures/` - *template* | B |
| `src/orinv/excel_export.py` | `excel/OR_Results_Workbook.xlsx` - *template* | B |
| `scripts/run_01_preprocess.py` | data preparation and checks | A |
| `scripts/run_02_validate_baseline.py` | descriptive-layer validation tables | A |
| `scripts/run_03_simulate.py` | S0/S1/S2 simulation | A |
| `scripts/run_04_optimize.py` | solve and simulate S3/S4/S5 - *template* | A |
| `scripts/run_05_compare_export.py` | comparison, figures, Excel - *template* | B |
| `scripts/run_all.py` | run the pipeline in order - *template* | B |
| `tests/test_policy.py` | policy formula tests - *template* | B |
| `tests/test_simulation.py` | simulator invariant tests - *template* | B |
| `tests/test_optimization.py` | solver and budget tests - *template* | A |
| `notebooks/01..03` | exploration, validation, results - *template* | B |
| `paper/build_paper.py` | build the `.docx` and `.md` from `results/` - *template* | shared |
| `paper/README.md` | section list and writing rules | shared |
| `docs/` | progress, decisions, formulation, dictionary, assumptions, discrepancies | shared |
| `data/raw/` | verbatim Zenodo dataset | - |
| `results/tables/` | generated CSV tables | - |
| `results/figures/` | generated PNG figures | B |
| `excel/OR_Results_Workbook.xlsx` | generated results workbook | B |

## Data licence

The dataset (`data/raw/`) is published under **CC BY 4.0** (doi:10.5281/zenodo.18851842).
Attribution is required: cite the dataset in the paper. The reference paper PDF in
`references/` is the authors' published article and is used for the course submission only.

## Team workflow

1. Edit only the files you own (owner A or B in the table above). Shared files (`docs/`,
   `paper/`, `README.md`) are edited by agreement.
2. `git pull` before you start work and before you push.
3. Commit in small steps with a message that names the stage; never commit `data/processed/`
   or `results/logs/` (they are git-ignored and regenerable).
4. Every number that reaches the paper must be read from `results/` - never typed by hand.
5. `python -m pytest tests/` must pass before you push.
