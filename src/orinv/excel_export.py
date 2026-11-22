"""PURPOSE : Build excel/OR_Results_Workbook.xlsx for hand review and submission.
INPUTS  : results/tables/*.csv, data/processed/items_enriched.csv, docs/05_discrepancy_log.md.
OUTPUTS : excel/OR_Results_Workbook.xlsx.
DEPENDS ON : openpyxl, pandas.
USED BY : scripts/run_05_compare_export.py.
OWNER   : B
"""

from __future__ import annotations

import shutil
import time
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from . import config

SHEETS = ("README", "Selected_Items", "Parameters", "Baseline_Validation",
          "Scenario_KPIs", "Allocation", "Stress_Sensitivity", "Discrepancy_Log")

HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
HEADER_FONT = Font(bold=True, color="FFFFFF")
INPUT_FILL = PatternFill("solid", fgColor="FFF2CC")   # yellow = editable input cell


def _write_df(ws, df: pd.DataFrame, start_row: int = 1, widths: dict | None = None) -> int:
    """Write a DataFrame with a formatted header; return the next free row."""
    for j, col in enumerate(df.columns, 1):
        c = ws.cell(row=start_row, column=j, value=str(col))
        c.fill, c.font = HEADER_FILL, HEADER_FONT
        c.alignment = Alignment(wrap_text=True, vertical="center")
    for i, row in enumerate(df.itertuples(index=False), start_row + 1):
        for j, v in enumerate(row, 1):
            if isinstance(v, float) and pd.isna(v):
                v = None
            elif hasattr(v, "item"):
                v = v.item()
            ws.cell(row=i, column=j, value=v)
    return start_row + len(df) + 1


def _finish(ws, freeze: str | None = "A2", min_w: int = 10, max_w: int = 45) -> None:
    """Freeze panes and set column widths from the content."""
    if freeze:
        ws.freeze_panes = freeze
    for col in ws.columns:
        letter = get_column_letter(col[0].column)
        longest = max((len(str(c.value)) for c in col if c.value is not None), default=min_w)
        ws.column_dimensions[letter].width = max(min_w, min(max_w, longest + 2))


def _note(ws, text: str, row: int = 1) -> None:
    ws.cell(row=row, column=1, value=text).font = Font(italic=True, color="C00000")


def _read(name: str) -> pd.DataFrame | None:
    p = config.TABLES / name
    return pd.read_csv(p) if p.exists() else None


def _discrepancy_rows() -> pd.DataFrame:
    """docs/05_discrepancy_log.md as text rows: heading, line."""
    path = config.DOCS / "05_discrepancy_log.md"
    rows, heading = [], ""
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            heading = line[3:].strip()
        elif line.strip() and not line.startswith("#"):
            rows.append({"entry": heading, "text": line.rstrip()})
    return pd.DataFrame(rows)


def build_workbook(out_path=config.EXCEL_DIR / "OR_Results_Workbook.xlsx",
                   baseline_only: bool = False) -> list[str]:
    """Write the full results workbook to out_path; return a list of notes about what is missing."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.exists():                       # TODO 10: never overwrite without a backup
        shutil.copy2(out_path, out_path.with_name(out_path.stem + f"_backup_{time.strftime('%Y%m%d_%H%M%S')}.xlsx"))

    notes: list[str] = []
    wb = Workbook()
    wb.remove(wb.active)
    ws = {name: wb.create_sheet(name) for name in SHEETS}

    # ---------------- README ----------------
    r = ws["README"]
    lines = [
        ("OR in Healthcare - results workbook", True),
        ("Purpose: hand-reviewable copy of every table behind the paper (oncology pharmacy inventory).", False),
        ("Data: Zenodo dataset doi:10.5281/zenodo.18851842 (licence CC BY 4.0). Method: Rojas & Castro, Systems 2026, 14(4), 358.", False),
        ("Run order: scripts/run_01 ... run_05 (or scripts/run_all.py). This file is rebuilt by run_05_compare_export.py.", False),
        ("Rule: numbers come from results/tables/*.csv; only the Parameters sheet contains live formulas.", False),
        ("", False),
        ("Sheet glossary", True),
        ("Selected_Items - the 90 modelled drugs with ABC, XYZ, LRI and LRI tier.", False),
        ("Parameters - editable K and h (yellow cells) drive live EOQ, safety stock and reorder point formulas.", False),
        ("Baseline_Validation - our recomputation against the dataset sheet and the paper (segments, headline drugs).", False),
        ("Scenario_KPIs - mean and 95% CI of every KPI for every scenario (1,000 simulated years).", False),
        ("Allocation - service factor z per drug: paper rule (S2) vs optimiser scenarios (S3-S5).", False),
        ("Stress_Sensitivity - lead-time stress tests, K x{0.5,1,5,25}, urgent lead time, CO2/waste factors.", False),
        ("Discrepancy_Log - every place where the paper, the dataset and our recomputation disagree.", False),
    ]
    for i, (t, bold) in enumerate(lines, 1):
        c = r.cell(row=i, column=1, value=t)
        c.font = Font(bold=bold, size=14 if i == 1 else 11)
    if baseline_only:
        r.cell(row=len(lines) + 2, column=1,
               value="STATUS: BASELINE ONLY - optimiser scenarios (S3, S4, S5) were not available when this file was built."
               ).font = Font(bold=True, color="C00000")
    r.column_dimensions["A"].width = 130

    # ---------------- Selected_Items ----------------
    items_path = config.DATA_PROCESSED / "items_enriched.csv"
    if not items_path.exists():
        raise FileNotFoundError(f"{items_path} missing - run scripts/run_01 and run_02 first")
    items = pd.read_csv(items_path, dtype={"code": str})
    sel = items[["code", "drug_name", "unit", "price", "abc", "xyz", "abc_xyz", "lri", "lri_tier",
                 "annual_demand", "lt_mean_used", "lt_source"]].rename(columns={
        "drug_name": "name", "price": "unit_price_clp", "annual_demand": "annual_demand_units",
        "lt_mean_used": "lead_time_mean_days"})
    sel["lri"] = sel["lri"].round(4)
    _write_df(ws["Selected_Items"], sel)
    _finish(ws["Selected_Items"])

    # ---------------- Parameters (live formulas) ----------------
    p = ws["Parameters"]
    costs = __import__("json").loads((config.DATA_PROCESSED / "costs.json").read_text(encoding="utf-8"))
    p["A1"], p["B1"], p["C1"] = "K (CLP per order)", costs["K"], "editable: ordering cost per order"
    p["A2"], p["B2"], p["C2"] = "h (CLP per unit-year)", costs["h"], "editable: holding cost per unit per year"
    for cell in ("B1", "B2"):
        p[cell].fill = INPUT_FILL
    p["A3"] = "Formulas: EOQ = SQRT(2*K*Da/h);  SS = z*sigma_d*SQRT(L);  s = D*L + SS  (paper, section 2.1.3)"
    p["A3"].font = Font(italic=True)
    hdr = ["code", "name", "annual_demand Da", "daily_demand D", "sigma_d (daily)", "lead_time L (days)",
           "z (S2, from LRI/segment)", "EOQ  =SQRT(2*K*Da/h)", "SS  =z*sigma_d*SQRT(L)", "s  =D*L+SS"]
    top = 5
    for j, h in enumerate(hdr, 1):
        c = p.cell(row=top, column=j, value=h)
        c.fill, c.font = HEADER_FILL, HEADER_FONT
        c.alignment = Alignment(wrap_text=True, vertical="center")
    for i, row in enumerate(items.itertuples(index=False), top + 1):
        p.cell(row=i, column=1, value=row.code)
        p.cell(row=i, column=2, value=row.drug_name)
        p.cell(row=i, column=3, value=float(row.annual_demand))
        p.cell(row=i, column=4, value=float(row.d_daily))
        p.cell(row=i, column=5, value=float(row.sigma_d))
        p.cell(row=i, column=6, value=float(row.lt_mean_used))
        p.cell(row=i, column=7, value=float(row.z_s2))
        p.cell(row=i, column=8, value=f"=IF(OR($B$2<=0,C{i}<=0),1,SQRT(2*$B$1*C{i}/$B$2))")
        p.cell(row=i, column=9, value=f"=G{i}*E{i}*SQRT(F{i})")
        p.cell(row=i, column=10, value=f"=D{i}*F{i}+I{i}")
        for col in "HIJ":
            p[f"{col}{i}"].number_format = "#,##0.0"
    p.freeze_panes = f"C{top + 1}"
    _finish(p, freeze=None)
    p.column_dimensions["A"].width = 22
    p.column_dimensions["C"].width = 22

    # ---------------- Baseline_Validation ----------------
    bv = ws["Baseline_Validation"]
    nxt = 1
    for title, fname in (("Segment counts: recomputed vs dataset sheet", "validation_segments.csv"),
                         ("Headline drugs: our (s, SS, Q) vs paper vs sheet", "validation_top_drugs.csv"),
                         ("LRI tiers", "validation_lri_tiers.csv"),
                         ("Lead-time statistics (pooled)", "stage1_leadtime_check.csv"),
                         ("Excluded drugs", "stage1_exclusions.csv")):
        df = _read(fname)
        bv.cell(row=nxt, column=1, value=title).font = Font(bold=True, size=12)
        if df is None:
            _note(bv, f"missing table {fname}", nxt + 1)
            notes.append(f"missing {fname}")
            nxt += 3
            continue
        nxt = _write_df(bv, df, start_row=nxt + 1) + 1
    _finish(bv, freeze=None)

    # ---------------- Scenario_KPIs ----------------
    sk = ws["Scenario_KPIs"]
    kt = _read("comparison_kpis.csv")           # all scenarios (S0-S5 when Stage 4 exists)
    if kt is None:
        kt = _read("scenario_kpis.csv")
    if kt is None:
        raise FileNotFoundError("scenario_kpis.csv missing - run scripts/run_03_simulate.py")
    show = kt[["scenario", "kpi", "label", "mean", "ci_low", "ci_high", "se", "n"]]
    nxt = _write_df(sk, show) + 1
    for title, fnames in (("Paired differences vs S2 (scenario - S2)", ("comparison_paired_vs_S2.csv", "scenario_paired_vs_S2.csv")),
                          ("Prioritised subset (High LRI, or Medium with dPR >= 40%)", ("comparison_subset.csv", "scenario_subset_kpis.csv")),
                          ("Sustainability proxies (per urgent order avoided vs S0)", ("comparison_sustainability.csv", "scenario_sustainability.csv")),
                          ("Fill rate (%) by ABC-XYZ segment", ("comparison_fill_by_segment.csv",))):
        df = next((x for x in (_read(f) for f in fnames) if x is not None), None)
        if df is None:
            continue
        sk.cell(row=nxt, column=1, value=title).font = Font(bold=True, size=12)
        nxt = _write_df(sk, df, start_row=nxt + 1) + 1
    if _read("scenario_kpis_opt.csv") is None:
        notes.append("scenario_kpis_opt.csv missing (S3-S5 not run yet)")
    _finish(sk)

    # ---------------- Allocation ----------------
    al = ws["Allocation"]
    alloc = _read("allocation.csv")
    if alloc is None:
        _note(al, "PENDING: allocation.csv is written by scripts/run_04_optimize.py (owner A). "
                  "Baseline z (S2) is shown from the item table; S3/S4/S5 columns will appear after Stage 4.")
        base = items[["code", "drug_name", "abc", "lri", "lri_tier", "z_s2"]].copy()
        base["lri"] = base["lri"].round(4)
        _write_df(al, base, start_row=3)
        notes.append("allocation.csv missing (S3-S5 not run yet)")
    else:
        _write_df(al, alloc)
    _finish(al, freeze=None)

    # ---------------- Stress_Sensitivity ----------------
    st = ws["Stress_Sensitivity"]
    nxt = 1
    found = False
    for path in sorted(config.TABLES.glob("stress*.csv")) + sorted(config.TABLES.glob("sensitivity*.csv")):
        df = pd.read_csv(path)
        cols = [c for c in ("scenario", "variant", "group", "kpi", "label", "mean", "ci_low", "ci_high",
                            "multiplier", "K_clp", "urgent_lt_days") if c in df.columns]
        st.cell(row=nxt, column=1, value=path.name).font = Font(bold=True, size=12)
        nxt = _write_df(st, df[cols], start_row=nxt + 1) + 1
        found = True
    if not found:
        _note(st, "No stress or sensitivity tables found - run scripts/run_06_stress_baseline.py")
        notes.append("no stress/sensitivity tables")
    _finish(st, freeze=None)

    # ---------------- Discrepancy_Log ----------------
    _write_df(ws["Discrepancy_Log"], _discrepancy_rows())
    ws["Discrepancy_Log"].column_dimensions["A"].width = 45
    ws["Discrepancy_Log"].column_dimensions["B"].width = 130

    wb.save(out_path)
    return notes
