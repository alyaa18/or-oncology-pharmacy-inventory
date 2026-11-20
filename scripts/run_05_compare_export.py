"""STAGE 5 - comparison tables, figures and the Excel workbook.

PURPOSE : Build every comparison table, then call the plotting and Excel modules.
INPUTS  : results/run_03_results.npz, results/run_04_results.npz, results/tables/*.csv.
OUTPUTS : results/tables/comparison_*.csv, results/figures/*.png,
          excel/OR_Results_Workbook.xlsx, results/logs/stage5_export.log.
DEPENDS ON : orinv.kpis, orinv.plotting, orinv.excel_export, orinv.config.
USED BY : scripts/run_all.py.
OWNER   : B

    python scripts/run_05_compare_export.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


# TODO 1: load run_03_results.npz and, if present, run_04_results.npz.
# TODO 2: paired differences vs S2 with 95% CI for every scenario (kpis.paired_differences).
# TODO 3: prioritised-subset comparison table (kpis.subset_kpis).
# TODO 4: sustainability table (kpis.sustainability) - per urgent order avoided.
# TODO 5: allocation table: drug, class, LRI, z in S2 vs S3 vs S4 vs S5.
# TODO 6: stress and sensitivity tables from Stage 4.
# TODO 7: call plotting.plot_* for every figure in docs/01_paper_summary.md.
# TODO 8: call excel_export.build_workbook.
# TODO 9: write results/logs/stage5_export.log with a summary of what was produced.
# TODO 10: fail loudly if an input table is missing rather than writing a partial workbook.


def main() -> int:
    """Entry point: build every comparison artefact and export it."""
    raise NotImplementedError


if __name__ == "__main__":
    raise SystemExit(main())
