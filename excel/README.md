# Excel results workbook

**Generated - do not edit by hand.** Rebuild with `python scripts/run_05_compare_export.py`.

Planned file: `OR_Results_Workbook.xlsx`, produced by `src/orinv/excel_export.py` (OWNER: B).

| Sheet | Content |
|---|---|
| `README` | purpose, data licence (CC BY 4.0), run order, sheet glossary |
| `Selected_Items` | the 90 modelled drugs with `abc`, `xyz`, `lri`, `lri_tier` |
| `Parameters` | one row per drug; **live formulas** for `EOQ` (`=SQRT(2*K*Da/h)`) and for `s` (`=D*L+z*sigma`), referencing K and h cells on the same sheet |
| `Baseline_Validation` | `validation_segments.csv`, `validation_top_drugs.csv`, `validation_leadtime_stats.csv` |
| `Scenario_KPIs` | `scenario_kpis.csv` with means and 95% CI limits |
| `Allocation` | paper `z` versus MILP/GP `z` per drug |
| `Stress_Sensitivity` | Stage-4 stress and sensitivity tables |
| `Discrepancy_Log` | the content of `docs/05_discrepancy_log.md` |

Status: **not yet implemented** (template with TODOs in `src/orinv/excel_export.py`).

Rules for whoever implements it:
- Read every number from `results/tables/`; do not hard-code values.
- Keep the `Parameters` formulas live so a reviewer can audit EOQ and `s` inside Excel.
- Never overwrite an existing workbook without keeping a backup copy.
