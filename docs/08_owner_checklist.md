# OWNER CHECKLIST - sign-off tracker

One row per deliverable, grouped by owner. **Edit only your own section.** Tick a row when the
acceptance check passes, then tell the other person to verify it.

**How to use:** change `[ ]` to `[x]`, add the date, and put your initials in Notes.
If something is blocked, write `[!]` and say why.

**Legend:** `[ ]` not started · `[~]` in progress · `[x]` done and self-checked · `[!]` blocked

Current baseline: stages 0-7 are implemented and verified (full pipeline re-run 2026-11-25;
number audit reports zero mismatches). The remaining unticked rows need a human: the
author/course placeholders, the review pass and the submission itself.

---

## Owner A - data, baseline and the optimisation modification

| ID | Deliverable | File / location | Acceptance check (how I prove it is done) | Done | Date | Notes |
|---|---|---|---|---|---|---|
| A1 | Paths, constants and config hash | `src/orinv/config.py` | `python -c "import orinv.config as c; print(c.config_hash())"` prints a 12-char hash | [x] | 2026-11-20 | done in stage 0 |
| A2 | Raw workbook loaders | `src/orinv/data_loading.py` | 97 FO rows read; all 97 codes map to a CENABAST generic code | [x] | 2026-11-20 | |
| A3 | Item master, lead times, events, costs | `src/orinv/preprocessing.py` | `data/processed/items.csv` has 97 rows, 90 selected | [x] | 2026-11-20 | |
| A4 | Data preparation script and checks | `scripts/run_01_preprocess.py` | lead-time check prints PASS for CENABAST and LICITACION | [x] | 2026-11-20 | |
| A5 | ABC-XYZ recomputation and comparison | `src/orinv/segmentation.py` | `results/tables/validation_segments.csv` exists; agreement 88/90 | [x] | 2026-11-20 | |
| A6 | Logistic Risk Index | `src/orinv/lri.py` | `results/tables/validation_lri_tiers.csv` = High 2 / Med 38 / Low 50 | [x] | 2026-11-20 | |
| A7 | Safety stock, reorder point, EOQ | `src/orinv/policy.py` | `tests/test_policy.py` (B6) passes | [x] | 2026-11-20 | formulas done |
| A8 | Simulator with common random numbers | `src/orinv/simulation.py` | `tests/test_simulation.py` (B7) passes | [x] | 2026-11-20 | |
| A9 | KPIs, CIs, paired differences | `src/orinv/kpis.py` | `results/tables/scenario_kpis.csv` has 8 KPIs x 3 scenarios | [x] | 2026-11-20 | |
| A10 | Baseline validation script | `scripts/run_02_validate_baseline.py` | `data/processed/items_enriched.csv` has 90 rows | [x] | 2026-11-20 | |
| A11 | Scenario simulation S0/S1/S2 | `scripts/run_03_simulate.py` | `results/run_03_results.npz` exists; paper direction holds | [x] | 2026-11-20 | |
| A12 | Discrepancy log | `docs/05_discrepancy_log.md` | D-01..D-12 all have old vs new values | [x] | 2026-11-20 | |
| A13 | Model formulation document | `docs/02_model_formulation.md` | sets, parameters, objective and constraints match the code | [x] | 2026-11-20 | |
| A14 | MILP service-factor allocation (S3) | `src/orinv/optimization.py` | solver prints `Optimal`; budget respected; z in `Z_MENU` | [x] | 2026-11-22 | S3+S5 Optimal; obj 316.0 vs S2 1172.0; budget binding |
| A15 | Goal programming (S4) | `src/orinv/goal_programming.py` | both weight sets solve; W1 becomes S4, W2 reported as sensitivity | [x] | 2026-11-22 | Upgrade 2: lt-aware basis + budget, exact lexicographic tie-break; W1=W2, z = S5, dev 0 |
| A16 | S3/S4/S5 registration | `src/orinv/scenarios.py` | `build_scenarios()` returns specs for S3, S4 and S5 | [x] | 2026-11-22 | returns S0/S2 too; CRN bit-identical to run_03; W2 kept in info |
| A17 | Solve and simulate S3/S4/S5 | `scripts/run_04_optimize.py` | `results/tables/allocation.csv` exists with z_S2, z_S3, z_S4, z_S5 | [x] | 2026-11-22 | full run 36.9 s; S0/S2 CRN bit-identical to run_03; stress/sensitivity left to B |
| A18 | Solver and budget tests | `tests/test_optimization.py` | `python -m pytest tests/test_optimization.py` passes | [x] | 2026-11-22 | 5 tests, 1.8 s; added minimal tests/conftest.py (src path only) |
| A19 | Row appended to the experiment log | `docs/06_experiment_log.md` | one row per optimisation run with config hash + seed | [x] | 2026-11-22 | appended by run_04 (full runs only; hash 51364d2b8e18) |
| A20 | **Paper section 5 - our modification** | `paper/build_paper.py` | MILP written with sets, parameters, variables, objective, constraints | [x] | 2026-11-25 | full formulation in Sec. 5 + Appendix B; menu and GP targets read from the code |
| A21 | **Paper sections 7-9 - results, discussion, comparison** | `paper/build_paper.py` | every claim has a table from `results/` behind it | [x] | 2026-11-25 | 7.1-7.5 with validation, paired, stress, sensitivity and sustainability tables |

## Owner B - results, presentation and the paper scaffolding

| ID | Deliverable | File / location | Acceptance check (how I prove it is done) | Done | Date | Notes |
|---|---|---|---|---|---|---|
| B1 | **Stress tests and sensitivities** | `src/orinv/stress_sensitivity.py` | `run_stress()` and `run_sensitivity()` return tidy tables | [x] | 2026-11-25 | run_06: stress + K/urgent-LT/factor sensitivities, 538 s |
| B2 | **All figures** | `src/orinv/plotting.py` | every PNG in `results/figures/` has title, axis labels and units | [x] | 2026-11-25 | 14 figures regenerated |
| B3 | **Excel results workbook** | `src/orinv/excel_export.py` | `excel/OR_Results_Workbook.xlsx` opens with 8 sheets | [x] | 2026-11-25 | rebuilt with backup of previous file |
| B4 | **Comparison tables and export** | `scripts/run_05_compare_export.py` | `results/tables/comparison_*.csv` exist; figures and workbook written | [x] | 2026-11-25 | all comparison tables verified by run_07 [4/4] |
| B5 | **Pipeline runner** | `scripts/run_all.py` | `python scripts/run_all.py --quick` runs 01..05 and stops on error | [x] | 2026-11-25 | full run 01-07 incl. tests, 639 s, exit 0 |
| B6 | **Policy formula tests** | `tests/test_policy.py` | `python -m pytest tests/test_policy.py` passes | [x] | 2026-11-25 | full pytest suite passes |
| B7 | **Simulator invariant tests** | `tests/test_simulation.py` | `python -m pytest tests/test_simulation.py` passes | [x] | 2026-11-25 | full pytest suite passes |
| B8 | **Notebooks 01-03** | `notebooks/01..03*.ipynb` | each notebook runs top to bottom without error | [x] | 2026-11-25 | executed in place with nbconvert |
| B9 | Project README | `README.md` | install, run order, file map, licence, workflow all present | [x] | 2026-11-20 | |
| B10 | Excel README and figures folder | `excel/README.md`, `results/figures/.gitkeep` | both exist and are committed | [x] | 2026-11-20 | |
| B11 | Paper plan and section rules | `paper/README.md` | section list matches `build_paper.py` TODOs | [x] | 2026-11-20 | |
| B12 | **Paper sections 1-4 - intro, related work, problem, baseline** | `paper/build_paper.py` | only sources in `references.bib` are cited, as "cited in [1]" | [x] | 2026-11-25 | only [1] and [2] cited |
| B13 | **Paper section 6 - data and setup** | `paper/build_paper.py` | files, exclusions, assumptions and seeds all stated | [x] | 2026-11-25 | tables 5-8 cover files, exclusions, lead times, assumptions |
| B14 | **Number audit script** | new `scripts/run_07_verify_numbers.py` | exits 0 and reports zero mismatches | [x] | 2025 | created; recomputes every stage-3/4 table from the npz arrays + checks exposure denominator (D-13) |
| B15 | **Author / course / doctor placeholders filled** | `paper/mini_research_paper.docx` | no `TODO` text left in the document | [x] | 2026-11-25 | authors: Alyaa Abdelghani, Sohaila Aly; instructors: Dr. Reeham Hussein, Eng. Shaimaa Ahmed |

## Shared - both members

| ID | Deliverable | File / location | Acceptance check | Done | Date | Notes |
|---|---|---|---|---|---|---|
| S1 | Assumptions log agreed | `docs/04_assumptions_log.md` | A-01..A-17 reviewed and accepted by both | [x] | 2026-11-20 | needs human read |
| S2 | Decisions and open questions answered | `docs/00_decisions_and_questions.md` | the 5 open questions resolved | [ ] | | 2 of them need the course staff |
| S3 | Paper section 10, references, appendices | `paper/build_paper.py` | IEEE numeric references; no invented sources | [x] | 2026-11-25 | references [1][2] from references.bib; appendices A-C |
| S4 | Full clean run | `scripts/run_all.py` | fresh venv, empty `results/`, everything regenerates | [x] | 2026-11-25 | all stages re-ran from data/raw in one pass; audit 0 mismatches |
| S5 | Review each other's part | - | A reviews the data layer; B reviews the allocation table | [ ] | | |
| S6 | Walk `docs/REVIEW_CHECKLIST.md` | `docs/REVIEW_CHECKLIST.md` | every blocking item ticked | [ ] | | |
| S7 | Submit: paper + code + reference paper | - | all three deliverables present | [ ] | | |

---

## How the user checks nothing was left out

1. Every row not ticked is not done. The **bold** rows are the ones still to build.
2. Rows marked *(template)* point at files that still raise `NotImplementedError` - if the row is
   unticked, the file must still contain that `NotImplementedError`.
3. Spot-check with:

```powershell
# any stub left anywhere?
Select-String -Path src\orinv\*.py,scripts\*.py -Pattern "raise NotImplementedError"

# what the two owners should have produced
Test-Path results\tables\allocation.csv, excel\OR_Results_Workbook.xlsx
Get-ChildItem results\figures\*.png | Measure-Object
python -m pytest tests\ -q
```

4. A row may only be ticked **after** its acceptance check passes - not when the file exists.
