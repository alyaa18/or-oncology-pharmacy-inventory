"""STAGE 2 - descriptive layer: ABC-XYZ + LRI reproduction against the paper.

PURPOSE : Recompute the segmentation and the Logistic Risk Index, derive the
          (s,Q) parameters, and write the validation tables that compare our
          values with the paper's and with the dataset's own columns.
INPUTS  : data/processed/items.csv, data/processed/costs.json
OUTPUTS : data/processed/items_enriched.csv, results/tables/validation_*.csv,
          results/logs/stage2_validation.log
DEPENDS ON : orinv.segmentation, orinv.lri, orinv.policy, orinv.config
USED BY : scripts/run_03_simulate.py, scripts/run_04_optimize.py, run_all.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from orinv import config  # noqa: E402
from orinv import lri, policy, segmentation  # noqa: E402

# Values reported by the paper (only these, nothing invented). Used for
# comparison, never for tuning.
PAPER_SEGMENT_COUNTS = {"AX": 23, "AY": 20, "AZ": 35, "BX": 10, "BY": 6}
PAPER_TOP_DRUGS = [
    {"needle": "ALECTINIB", "paper_segment": None, "paper_s": 394.0, "paper_ss": 53.0},
    {"needle": "DEXAMETASONA", "paper_segment": None, "paper_s": 2923.0, "paper_ss": 92.0},
    {"needle": "LENALIDOMIDA 25", "paper_segment": "AY", "paper_s": None, "paper_ss": None},
    {"needle": "TEMOZOLOMIDA 140", "paper_segment": "AZ", "paper_s": None, "paper_ss": None},
]
PAPER_EOQ_VALUES = [12993.0, 37075.0, 201807.0]


def _find(items: pd.DataFrame, needle: str) -> pd.Series | None:
    hit = items[items["name_es"].str.upper().str.contains(needle, regex=False)]
    return hit.iloc[0] if len(hit) else None


def main() -> int:
    items_all = pd.read_csv(config.DATA_PROCESSED / "items.csv", dtype={"code": str})
    dpr_num_all = pd.to_numeric(items_all["dpr_raw"], errors="coerce")
    n_dpr_text_all = int(items_all.loc[dpr_num_all.isna(), "dpr_raw"].astype(str).str.contains("evaluaci", case=False).sum())
    n_dpr_blank_all = int(dpr_num_all.isna().sum()) - n_dpr_text_all
    items = items_all[items_all["selected"]].reset_index(drop=True)
    items["monthly"] = items["monthly"].apply(json.loads)

    costs = json.loads((config.DATA_PROCESSED / "costs.json").read_text(encoding="utf-8"))
    items = segmentation.classify(items)
    items = lri.compute_lri(items)
    items = policy.add_policy_parameters(items, costs["K"], costs["h"])

    lines: list[str] = []
    def log(msg: str = "") -> None:
        print(msg)
        lines.append(msg)

    log("=" * 78)
    log("STAGE 2 - DESCRIPTIVE LAYER VALIDATION")
    log("=" * 78)

    # ---------- 1. segmentation vs the paper and vs the sheet ----------
    cmp_seg = segmentation.comparison(items)
    cmp_seg.to_csv(config.TABLES / "validation_segments.csv", index=False)
    agree = segmentation.agreement(items)
    pd.Series(agree).to_csv(config.TABLES / "validation_segment_agreement.csv")
    log("--- Segment counts: recomputed vs dataset sheet (paper Table 4 in brackets) ---")
    paper_counts = pd.Series(PAPER_SEGMENT_COUNTS, name="paper")
    show = cmp_seg.set_index("segment").join(paper_counts)
    show["paper"] = show["paper"].fillna(0).astype(int)
    log(show.to_string())
    log(f"Item-level agreement with sheet labels: {agree['n_same_segment']}/{agree['n_items']} "
        f"({agree['pct_same_segment']}%)")

    # ---------- 2. LRI ----------
    tiers = lri.tier_summary(items)
    tiers.to_csv(config.TABLES / "validation_lri_tiers.csv")
    log("")
    log("--- LRI tiers ---")
    log(tiers.round(3).to_string())
    log(f"CV cap used for Z-class (median CV)  : {items['cv_capped_value'].iloc[0]:.4f}")
    log(f"dPR 'sin evaluacion' / blank (all 97): {n_dpr_text_all} / {n_dpr_blank_all} (all excluded by selection criteria)")
    log(f"Items with <5 own lead times (h=0)   : {int(items['ltcv_imputed'].sum())}")

    # ---------- 3. headline drugs ----------
    rows = []
    for spec in PAPER_TOP_DRUGS:
        row = _find(items, spec["needle"])
        if row is None:
            rows.append({"drug": spec["needle"], "found": False})
            continue
        rows.append({
            "drug": row["name_es"],
            "found": True,
            "segment_calc": row["abc_xyz_calc"],
            "segment_sheet": row["abc_xyz"],
            "segment_paper": spec["paper_segment"] or "",
            "lri": round(row["lri"], 4),
            "lri_tier": row["lri_tier"],
            "z_s2": row["z_s2"],
            "s_calc": round(row["s_s2"], 1),
            "s_paper": spec["paper_s"] if spec["paper_s"] is not None else "",
            "ss_calc": round(row["ss_s2"], 1),
            "ss_paper": spec["paper_ss"] if spec["paper_ss"] is not None else "",
            "s_sheet": round(row["s_sheet_data"], 1) if pd.notna(row["s_sheet_data"]) else "",
            "ss_sheet": round(row["ss_sheet"], 1) if pd.notna(row["ss_sheet"]) else "",
            "eoq_calc": round(row["eoq"], 0),
            "d_daily": round(row["d_daily"], 3),
            "sigma_d": round(row["sigma_d"], 3),
            "lt_mean": round(row["lt_mean_used"], 2),
        })
    top = pd.DataFrame(rows)
    top.to_csv(config.TABLES / "validation_top_drugs.csv", index=False)
    log("")
    log("--- Paper's headline drugs: our (s, SS, Q) vs paper vs sheet ---")
    log(top.astype(object).fillna("").to_string(index=False))
    log(f"Paper's reported EOQ values (unattributed) : {PAPER_EOQ_VALUES}")

    # ---------- 4. lead-time stats used ----------
    lt = items.groupby("lt_source").agg(
        n_items=("code", "count"), mean_lt=("lt_mean_used", "mean"), mean_sd=("lt_sd_used", "mean")
    ).round(2)
    lt.to_csv(config.TABLES / "validation_leadtime_stats.csv")
    log("")
    log("--- Lead-time statistics fed to the policies ---")
    log(lt.to_string())

    # ---------- 5. persistence ----------
    items.drop(columns=["monthly"]).to_csv(config.DATA_PROCESSED / "items_enriched.csv", index=False)
    log("")
    log(f"Enriched items written: {config.DATA_PROCESSED / 'items_enriched.csv'} ({len(items)} rows)")

    (config.LOGS / "stage2_validation.log").write_text("\n".join(lines), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
