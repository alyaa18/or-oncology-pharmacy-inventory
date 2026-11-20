# TASK BOARD - 2 team members

Work split for the mini-research project. Both members review the other's part before
submission.

**Ownership rule:** each person edits only their own files. Shared files (`docs/`, `paper/`,
`README.md`) are edited by agreement.

**Sign-off tracker:** tick your rows in [`docs/08_owner_checklist.md`](08_owner_checklist.md) -
that is the file the reviewer checks to see what is still missing.

**Due dates are proposals** agreed at kick-off; change them at the next team meeting rather
than letting them drift silently.

## Board

| Task | Owner | Status | Due (proposed) |
|---|---|---|---|
| Data extraction, cleaning, exclusions, data dictionary (`data_loading.py`, `preprocessing.py`) | A | done | week 1 |
| Lead-time, event and cost derivation; validation of the published statistics | A | done | week 1 |
| ABC-XYZ recomputation and comparison with the sheet and the paper (`segmentation.py`) | A | done | week 1 |
| LRI implementation (`lri.py`) | A | done | week 1 |
| (s,Q) parameter derivation and baseline validation tables (`policy.py`, `run_02`) | A | done | week 2 |
| Discrepancy log (`docs/05_discrepancy_log.md`) | A | done | week 2 |
| Simulator and KPI definitions (`simulation.py`, `kpis.py`, `run_03`) | A | done | week 3 |
| Scenario design S0/S1/S2 and common random numbers | A | done | week 3 |
| MILP service-factor allocation S3 (`optimization.py`) - *template* | A | todo | week 4 |
| Goal programming S4 (`goal_programming.py`) - *template* | A | todo | week 4 |
| S5 lead-time-aware MILP and S3/S4/S5 registration (`scenarios.py`) - *template* | A | todo | week 4 |
| Solve and simulate S3/S4/S5 (`scripts/run_04_optimize.py`) - *template* | A | todo | week 4 |
| Solver and budget tests (`tests/test_optimization.py`) - *template* | A | todo | week 4 |
| Stress tests and sensitivity analyses (`stress_sensitivity.py`) - *template* | B | todo | week 5 |
| Paper section 5, our modification - *template* | A | todo | week 5 |
| Paper sections 7-9, results / discussion / comparison - *template* | A | todo | week 6 |
| Figures (`plotting.py`) - *template* | B | todo | week 5 |
| Excel workbook (`excel_export.py`) - *template* | B | todo | week 5 |
| Comparison tables and export (`scripts/run_05_compare_export.py`) - *template* | B | todo | week 5 |
| Pipeline runner (`scripts/run_all.py`) - *template* | B | todo | week 5 |
| Policy and simulator tests (`tests/test_policy.py`, `tests/test_simulation.py`) - *template* | B | todo | week 5 |
| Notebooks 01-03 - *template* | B | todo | week 6 |
| `README.md`, `excel/README.md`, `results/figures/.gitkeep` | B | done (templates) | week 1 |
| Paper sections 1-4 and 6, intro / related work / problem / baseline / setup | B | todo | week 5 |
| Paper section 10, references, appendices | both | todo | week 6 |
| Agree on assumptions log entries (`docs/04_assumptions_log.md`) | both | done | week 1 |
| Read the paper and confirm the method summary | both | pending (human) | week 1 |
| Final number audit: every number traceable to `results/` | both | todo | week 6 |
| Fill author / course / doctor placeholders | both | pending (human) | week 6 |
| Review the other member's part | both | todo | week 6 |
| Submit: paper, code, reference paper | both | todo | week 6 |

## Notes

- A reviews the data layer and the validation output; B reviews the optimisation results and
  the allocation table.
- `docs/REVIEW_CHECKLIST.md` lists what a human must verify before submission.
