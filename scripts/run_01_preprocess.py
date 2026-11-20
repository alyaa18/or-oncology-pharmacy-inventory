"""STAGE 1 - data preparation.

PURPOSE : Run the raw-data -> processed-table pipeline and print the validation
          checks required by the project brief.
INPUTS  : data/raw/*.xlsx
OUTPUTS : data/processed/*.csv|json, results/logs/stage1_preprocess.log,
          results/tables/stage1_exclusions.csv, results/tables/stage1_leadtime_check.csv
DEPENDS ON : orinv.preprocessing, orinv.data_loading, orinv.config
USED BY : scripts/run_all.py, the user (manual run)
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from orinv import config  # noqa: E402
from orinv import preprocessing as pp  # noqa: E402


def main() -> int:
    out = pp.save_all()
    items, exclusions = out["items"], out["exclusions"]
    records, lt_summary, lt_info = out["lead_times"], out["lead_time_summary"], out["lead_time_info"]
    match_log, costs = out["match_log"], out["costs"]

    lines: list[str] = []
    def log(msg: str = "") -> None:
        print(msg)
        lines.append(msg)

    log("=" * 78)
    log("STAGE 1 - DATA PREPARATION")
    log("=" * 78)
    log(f"FO drugs read (code not null)        : {len(items)}")
    log(f"Selected for modelling               : {int(items['selected'].sum())}")
    log(f"Excluded                             : {len(exclusions)}")
    log("")
    log("--- Exclusions ---")
    if len(exclusions):
        log(exclusions[["code", "name_es", "nonzero_months", "mean_monthly",
                        "s_inst", "max_stock", "exclusion_reason"]].to_string(index=False))
    else:
        log("(none)")

    log("")
    log("--- Lead-time validation (pooled over ALL hospital drugs, after dropping COMPRA AGIL date serials) ---")
    stats = pd.DataFrame(lt_info["channel_stats"]).T
    log(stats[["n", "mean", "sd", "median"]].to_string())
    expected = {"CENABAST": (2677, 28.8, 9.0, 29), "LICITACION": (416, 36.4, 10.2, 39)}
    ok = True
    for ch, (n, mean, sd, med) in expected.items():
        got = stats.loc[ch]
        passed = abs(got["n"] - n) == 0 and abs(got["mean"] - mean) <= 0.1 and abs(got["sd"] - sd) <= 0.1 and abs(got["median"] - med) <= 0.1
        ok &= passed
        log(f"  {ch:<11} expected n={n} mean={mean} sd={sd} median={med} -> {'PASS' if passed else 'FAIL'}")
    log(f"FO-specific lead-time observations    : {len(records)} of {lt_info['records_used']} total")
    log(f"Dropped COMPRA AGIL date serials      : {lt_info['dropped_compra_agil_date_serials']}")
    log(f"Unmatched dispatch product names      : {len(lt_info['unmatched_products'])}")
    log(f"Lead-time source mix                  : {lt_summary['lt_source'].value_counts().to_dict()}")

    log("")
    log("--- Event counts ---")
    log(f"CENABAST-linked items (via Arsenal)   : {match_log.attrs.get('n_zgen_mapped')}/{len(items)}")
    log(f"Claims register rows matched          : {int((match_log.loc[match_log.source == 'claims', 'matched_code'].notna()).sum())}"
        f" / {int((match_log.source == 'claims').sum())}")
    log(f"Waste register rows matched           : {int((match_log.loc[match_log.source == 'waste', 'matched_code'].notna()).sum())}"
        f" / {int((match_log.source == 'waste').sum())}")
    log("Ambiguous matches to review:")
    amb = match_log[match_log["method"] == "ambiguous"]
    log(amb[["source", "text", "matched_name", "score"]].to_string(index=False) if len(amb) else "(none)")
    log("")
    log("--- Costs ---")
    log(f"K (CLP per order)                     : {costs['K']:.2f}  [{costs['K_source']}]")
    log(f"h (CLP per unit-year)                 : {costs['h']:.6f}  [{costs['h_source']}]")

    # --- artefacts ---
    exclusions.to_csv(config.TABLES / "stage1_exclusions.csv", index=False)
    stats.to_csv(config.TABLES / "stage1_leadtime_check.csv")
    log("")
    log(f"Data dictionary : {config.DOCS / '03_data_dictionary.md'}")

    (config.LOGS / "stage1_preprocess.log").write_text("\n".join(lines), encoding="utf-8")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
