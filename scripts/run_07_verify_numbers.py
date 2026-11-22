"""STAGE 7 - number audit: does every number in the outputs still match results/ ?

PURPOSE : Independent re-check of (1) the KPI tables against the raw per-replication arrays,
          (2) the sustainability arithmetic, (3) the Excel workbook against the CSV tables,
          (4) every number printed in the paper against its recorded source, and
          (5) leftover placeholders (reported, not counted as mismatches unless --strict).
INPUTS  : results/run_0*_results.npz, results/tables/*.csv, excel/OR_Results_Workbook.xlsx,
          paper/numbers_used.json, paper/mini_research_paper.md.
OUTPUTS : console report; exit code 0 only if there are zero mismatches.
DEPENDS ON : numpy, pandas, openpyxl, orinv.audit, orinv.kpis.
OWNER   : B

    python scripts/run_07_verify_numbers.py [--strict]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from orinv import audit, config, kpis  # noqa: E402

PLACEHOLDER = re.compile(r"TODO|PENDING|\[SECTION FOR")
mismatches: list[str] = []
checks = 0


def check(name: str, reported, recomputed, rel: float = 1e-9, abs_: float = 1e-9) -> None:
    global checks
    checks += 1
    if not np.isclose(float(reported), float(recomputed), rtol=rel, atol=abs_):
        mismatches.append(f"{name}: reported {reported} vs recomputed {recomputed}")


def load(path: Path) -> dict:
    z = np.load(path, allow_pickle=True)
    out: dict = {}
    for key in z.files:
        if "__" in key:
            s, k = key.split("__", 1)
            out.setdefault(s, {})[k] = z[key]
    return out


def audit_kpi_tables(results: dict) -> None:
    """scenario_kpis.csv vs means and CI limits recomputed from the raw replications."""
    tabs = [pd.read_csv(config.TABLES / "scenario_kpis.csv")]
    if (config.TABLES / "scenario_kpis_opt.csv").exists():
        tabs.append(pd.read_csv(config.TABLES / "scenario_kpis_opt.csv"))
    tab = pd.concat(tabs, ignore_index=True)
    for r in tab.itertuples():
        if r.scenario not in results:
            continue
        v = np.asarray(results[r.scenario][r.kpi], dtype=float) * r.unit_factor
        se = v.std(ddof=1) / np.sqrt(len(v))
        check(f"scenario_kpis {r.scenario}/{r.kpi} mean", r.mean, v.mean(), rel=1e-8)
        check(f"scenario_kpis {r.scenario}/{r.kpi} ci_low", r.ci_low, v.mean() - 1.96 * se, rel=1e-8)
        check(f"scenario_kpis {r.scenario}/{r.kpi} n", r.n, len(v))


def audit_sustainability(results: dict) -> None:
    """CO2 / waste avoided must equal factor x (urgent orders avoided vs S0), per urgent ORDER."""
    path = config.TABLES / "comparison_sustainability.csv"
    if not path.exists():
        return
    tab = pd.read_csv(path)
    for r in tab.itertuples():
        factor = config.CO2_KG_PER_UNIT_AVOIDED if r.kpi == "co2_avoided_kg" else config.WASTE_KG_PER_UNIT_AVOIDED
        avoided = results["S0"]["urgent_orders"] - results[r.scenario]["urgent_orders"]
        check(f"sustainability {r.scenario}/{r.kpi}", r.mean, factor * avoided.mean(), rel=1e-8)


def audit_exposure(results: dict) -> None:
    """Stockout exposure denominators: compare the stored KPI with item-days over EVAL_DAYS."""
    global checks
    for scen, arr in results.items():
        n_items = arr["stockout_days_item"].shape[1]
        expected = (arr["stockout_days_item"].sum(axis=1) / (n_items * config.EVAL_DAYS)).mean()
        checks += 1
        if not np.isclose(arr["stockout_exposure"].mean(), expected, rtol=1e-6):
            mismatches.append(
                f"stockout_exposure {scen}: stored {arr['stockout_exposure'].mean():.6f} vs "
                f"{expected:.6f} when item-days are divided by {config.EVAL_DAYS} evaluation days "
                f"(stored value uses warm-up + evaluation days: simulation.py issue, owner A)")


def audit_workbook() -> None:
    from openpyxl import load_workbook
    path = config.EXCEL_DIR / "OR_Results_Workbook.xlsx"
    if not path.exists():
        mismatches.append("excel/OR_Results_Workbook.xlsx missing")
        return
    wb = load_workbook(path, data_only=False)
    if len(wb.sheetnames) != 8:
        mismatches.append(f"workbook has {len(wb.sheetnames)} sheets, expected 8")
    ws = wb["Scenario_KPIs"]
    tab = pd.read_csv(config.TABLES / ("comparison_kpis.csv" if (config.TABLES / "comparison_kpis.csv").exists() else "scenario_kpis.csv"))
    rows = {(r[0], r[1]): r[3] for r in ws.iter_rows(min_row=2, max_row=len(tab) + 1, values_only=True)}
    for r in tab.itertuples():
        check(f"workbook Scenario_KPIs {r.scenario}/{r.kpi}", rows[(r.scenario, r.kpi)], r.mean)


def audit_paper() -> None:
    reg_path, md_path = ROOT / "paper" / "numbers_used.json", ROOT / "paper" / "mini_research_paper.md"
    if not reg_path.exists() or not md_path.exists():
        mismatches.append("paper not built: run python paper/build_paper.py")
        return
    text = md_path.read_text(encoding="utf-8")
    global checks
    for e in json.loads(reg_path.read_text(encoding="utf-8")):
        checks += 1
        fresh = audit.resolve({k: e[k] for k in ("kind", "table", "column", "agg", "filters", "name", "path", "key") if k in e})
        formatted = e["fmt"].format(fresh)
        if formatted != e["text"]:
            mismatches.append(f"paper number changed: {e.get('table') or e.get('name') or e.get('key')} "
                              f"{e.get('filters', '')} was '{e['text']}', results now give '{formatted}' (rebuild the paper)")
        if e["text"] not in text:
            mismatches.append(f"paper text does not contain registered number '{e['text']}'")
    left = sorted(set(m.group(0) for m in PLACEHOLDER.finditer(text)))
    print(f"Placeholders still in the paper: {len(PLACEHOLDER.findall(text))} {left}")
    return len(PLACEHOLDER.findall(text))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true", help="count leftover placeholders as failures")
    args = ap.parse_args(argv)

    results = load(config.RESULTS / "run_03_results.npz")
    p4 = config.RESULTS / "run_04_results.npz"
    if p4.exists():
        for s, a in load(p4).items():
            results.setdefault(s, a)
    print(f"Auditing scenarios: {list(results)}")
    audit_kpi_tables(results)
    audit_sustainability(results)
    audit_exposure(results)
    audit_workbook()
    left = audit_paper()

    print(f"\nChecks run: {checks}   mismatches: {len(mismatches)}")
    for m in mismatches:
        print("  MISMATCH:", m)
    if args.strict and left:
        print(f"STRICT: {left} placeholders remain")
        return 1
    return 1 if mismatches else 0


if __name__ == "__main__":
    raise SystemExit(main())
