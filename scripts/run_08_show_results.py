"""STAGE 8 - print the key results tables to the terminal.

PURPOSE : Show ONLY the tables needed for the TA discussion, formatted for
          reading in the console (no figures, no raw CSV digging).
INPUTS  : results/tables/comparison_kpis_wide.csv.
OUTPUTS : console output (nothing is written).
DEPENDS ON : orinv.config (paths), pandas.
USED BY : scripts/run_all.py (final step) - or run directly after any change.
OWNER   : shared

    python scripts/run_08_show_results.py

Shows ONLY the headline KPI table: every scenario side by side (S0 = current
practice). Everything else lives in results/tables/ and the Excel workbook.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from orinv import config  # noqa: E402

SCENARIOS = ["S0", "S1", "S2", "S3", "S4", "S5"]
RULE = "=" * 86


def _load(name: str) -> pd.DataFrame | None:
    path = config.TABLES / name
    if not path.exists():
        print(f"  (missing: {name} - run the pipeline first)")
        return None
    return pd.read_csv(path)


def _fmt(kpi: str, v: float) -> str:
    if kpi in ("fill_rate", "stockout_exposure"):
        return f"{v:8.2f}"
    if kpi == "urgent_orders":
        return f"{v:8.1f}"
    if kpi in ("total_cost", "holding_cost", "ordering_cost"):
        return f"{v / 1e6:8.2f}M"
    if kpi == "unmet_units":
        return f"{v:8.0f}"
    return f"{v:8.2f}"


def headline(df: pd.DataFrame) -> None:
    keep = ["fill_rate", "stockout_exposure", "urgent_orders", "total_cost", "unmet_units"]
    labels = {
        "fill_rate": "Fill rate (%)",
        "stockout_exposure": "Stockout exposure (% item-days)",
        "urgent_orders": "Urgent orders per year",
        "total_cost": "Annual total cost (CLP, millions)",
        "unmet_units": "Unmet demand (units/year)",
    }
    d = df[df["kpi"].isin(keep)].set_index("kpi")
    print("  MAIN COMPARISON - scenario means  (S0 = current institutional practice)")
    print(f"  {'KPI':<34}" + "".join(f"{s:>9}" for s in SCENARIOS))
    for k in keep:
        row = d.loc[k]
        cells = "".join(f"{_fmt(k, float(row[s])):>9}" for s in SCENARIOS)
        print(f"  {labels[k]:<34}{cells}")


def main() -> int:
    print(RULE)
    print(" KEY RESULTS - tables: results/tables/  workbook: excel/OR_Results_Workbook.xlsx")
    print(RULE)

    wide = _load("comparison_kpis_wide.csv")
    if wide is not None:
        headline(wide)

    print(RULE)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
