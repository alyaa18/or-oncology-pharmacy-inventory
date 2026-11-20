"""PURPOSE : Build excel/OR_Results_Workbook.xlsx for hand review and submission.
INPUTS  : results/tables/*.csv, data/processed/items_enriched.csv, docs/05_discrepancy_log.md.
OUTPUTS : excel/OR_Results_Workbook.xlsx.
DEPENDS ON : openpyxl, pandas.
USED BY : scripts/run_05_compare_export.py.
OWNER   : B
"""

from __future__ import annotations

from . import config

SHEETS = ("README", "Selected_Items", "Parameters", "Baseline_Validation",
          "Scenario_KPIs", "Allocation", "Stress_Sensitivity", "Discrepancy_Log")

# TODO 1: create the workbook with the eight sheets listed in SHEETS, in that order.
# TODO 2: README sheet: purpose, data licence CC BY 4.0, run order, sheet glossary.
# TODO 3: Selected_Items: the 90 modelled drugs with abc, xyz, lri, lri_tier.
# TODO 4: Parameters: one row per drug with LIVE formulas for EOQ (=SQRT(2*K*Da/h))
#         and for s (=D*L+z*sigma), referencing K and h cells on the same sheet.
# TODO 5: Baseline_Validation: validation_segments.csv and validation_top_drugs.csv.
# TODO 6: Scenario_KPIs: scenario_kpis.csv with means and 95% CI limits.
# TODO 7: Allocation: paper z versus MILP/GP z per drug.
# TODO 8: Stress_Sensitivity: stress and sensitivity tables.
# TODO 9: Discrepancy_Log: docs/05_discrepancy_log.md content as text rows.
# TODO 10: format headers, freeze panes and set column widths; never overwrite without backup.


def build_workbook(out_path=config.EXCEL_DIR / "OR_Results_Workbook.xlsx") -> None:
    """Write the full results workbook to out_path."""
    raise NotImplementedError
