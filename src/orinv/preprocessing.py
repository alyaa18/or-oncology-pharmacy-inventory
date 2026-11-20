"""PREPROCESSING: turn the raw workbooks into the analysis tables.

PURPOSE : Build the item master table, the per-item empirical lead-time
          samples, the event counts used by the LRI, and the cost file.
INPUTS  : data_loading.py outputs (data/raw/*.xlsx).
OUTPUTS : data/processed/items.csv, lead_times.csv, lead_times_by_item.json,
          events.csv, costs.json, exclusions.csv.
DEPENDS ON : pandas, numpy, data_loading, config.
USED BY : scripts/run_01_preprocess.py, segmentation.py, lri.py, simulation.py.
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from . import config, data_loading as dl

UNIT_TRANSLATION = {
    "AM": "ampoule",
    "FA": "vial",
    "CM": "coated tablet",
    "CP": "tablet",
    "FY": "vial",
    "BL": "bag",
    "FR": "bottle",
    "GR": "gram",
    "ML": "millilitre",
    "UN": "unit",
}

MIN_NONZERO_MONTHS = 6
MIN_OWN_LEADTIMES = 5


def build_items() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Item master (one row per FO drug) plus the exclusion log."""
    df = dl.load_stock_table()

    df["name_es"] = df["drug_name"].str.strip()
    df["name_en"] = df["name_es"].str.title()
    df["unit_en"] = df["unit"].map(lambda u: UNIT_TRANSLATION.get(str(u).strip().upper(), str(u)))
    df["monthly"] = df[dl.MONTH_COLUMNS].astype(float).round().astype(int).values.tolist()
    df["nonzero_months"] = (df[dl.MONTH_COLUMNS] > 0).sum(axis=1)
    df["dpr_raw"] = df["dpr"].astype(str)
    df["dpr"] = pd.to_numeric(df["dpr"], errors="coerce")

    checks = pd.DataFrame(index=df.index)
    checks["nonzero_months_ge_6"] = df["nonzero_months"] >= MIN_NONZERO_MONTHS
    checks["mean_monthly_gt_0"] = df["mean_monthly"] > 0
    checks["s_inst_gt_0"] = df["s_inst"] > 0
    checks["max_stock_gt_0"] = df["max_stock"] > 0
    df["selected"] = checks.all(axis=1)
    df["exclusion_reason"] = ""
    for flag, reason in [
        ("nonzero_months_ge_6", f"fewer than {MIN_NONZERO_MONTHS} non-zero demand months"),
        ("mean_monthly_gt_0", "zero mean monthly demand"),
        ("s_inst_gt_0", "institutional reorder point missing/zero"),
        ("max_stock_gt_0", "maximum stock missing/zero"),
    ]:
        mask = (~checks[flag]) & (df["exclusion_reason"] == "")
        df.loc[mask, "exclusion_reason"] = reason

    exclusions = df.loc[~df["selected"], ["code", "name_es", "nonzero_months", "mean_monthly",
                                         "s_inst", "max_stock", "exclusion_reason"]].copy()
    return df, exclusions


def build_lead_times(items: pd.DataFrame) -> tuple[pd.DataFrame, dict, pd.DataFrame]:
    """Empirical lead times per item and the sampling arrays used by the simulator.

    Rule (docs/04 assumption A-05):
      * item with >= 5 own CENABAST/LICITACION observations -> own empirical values;
      * otherwise -> pooled empirical distribution of its dominant channel;
      * item with no observation at all -> pooled distribution of all channels.
    """
    records, info = dl.load_lead_time_records()
    records["code"] = records["code"].astype(str)
    all_records = records
    fo_codes = set(items["code"])
    records = records[records["code"].isin(fo_codes)].reset_index(drop=True)

    # Pooled distributions come from the WHOLE hospital history (all drugs),
    # which is what the published pooled statistics describe.
    pooled = all_records.groupby("channel")["days"].apply(lambda s: np.sort(s.to_numpy())).to_dict()
    pooled_all = np.sort(all_records["days"].to_numpy())

    rows, arrays = [], {}
    for _, item in items.iterrows():
        own = records.loc[records["code"] == item["code"]]
        own_std = own.loc[own["channel"].isin(["CENABAST", "LICITACION"])]
        if len(own_std) >= MIN_OWN_LEADTIMES:
            sample = np.sort(own_std["days"].to_numpy())
            source = "own"
        elif len(own) > 0:
            channel = own["channel"].value_counts().idxmax()
            sample = pooled.get(channel, pooled_all)
            source = f"pooled_{channel.lower().replace(' ', '_')}"
        else:
            sample = pooled_all
            source = "pooled_all"

        rows.append({
            "code": item["code"],
            "name_es": item["name_es"],
            "n_own_records": int(len(own)),
            "n_own_cenabast_licitacion": int(len(own_std)),
            "lt_source": source,
            "lt_mean": float(sample.mean()),
            "lt_sd": float(sample.std(ddof=1)) if len(sample) > 1 else 0.0,
            "lt_median": float(np.median(sample)),
            "lt_cv": float(sample.std(ddof=1) / sample.mean()) if len(sample) > 1 and sample.mean() > 0 else 0.0,
            "n_sample": int(len(sample)),
        })
        arrays[item["code"]] = [int(x) for x in sample]

    summary = pd.DataFrame(rows)
    with open(config.DATA_PROCESSED / "lead_times_by_item.json", "w", encoding="utf-8") as fh:
        json.dump(arrays, fh, indent=0)
    return records, info, summary


def build_events(items: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Event counts per drug: CENABAST shortfalls + complaints + wastage mentions.

    Returns (events_df, match_log). match_log lists every free-text match so
    ambiguous ones can be audited by hand (see docs/REVIEW_CHECKLIST.md).
    """
    codes = items["code"].tolist()
    names = dict(zip(items["code"], items["name_es"]))
    candidates = {dl.normalize_drug_name(v): k for k, v in names.items()}

    # ---- 1. CENABAST shortfalls (Arsenal CODIGO INC <-> CODIGO ZGEN) ----
    shortfalls = dl.load_cenabast_shortfalls()
    arsenal = dl.load_arsenal_code_map()
    code_to_zgen = dict(zip(arsenal["code"], arsenal["zgen_code"]))
    zgen_counts = shortfalls["zgen_code"].value_counts().to_dict()
    cenabast = {code: int(zgen_counts.get(code_to_zgen.get(code, ""), 0)) for code in codes}
    n_zgen_mapped = sum(1 for c in codes if code_to_zgen.get(c))

    # ---- 2. Complaints ----
    claims = dl.load_claims()
    claim_counts = {c: 0 for c in codes}
    log = []
    for _, row in claims.iterrows():
        code, score, method = dl.match_drug_text(row["drug_text"], candidates)
        if code is not None:
            claim_counts[code] += 1
        log.append({"source": "claims", "text": row["drug_text"], "matched_code": code,
                    "matched_name": names.get(code, ""), "score": round(score, 3), "method": method})

    # ---- 3. Wastage mentions ----
    waste = dl.load_waste_summary()
    waste_counts = {c: 0 for c in codes}
    for _, row in waste.iterrows():
        code, score, method = dl.match_drug_text(row["drug_text"], candidates)
        if code is not None:
            waste_counts[code] += 1
        log.append({"source": "waste", "text": row["drug_text"], "matched_code": code,
                    "matched_name": names.get(code, ""), "score": round(score, 3), "method": method})

    events = pd.DataFrame({
        "code": codes,
        "n_cenabast_shortfall": [cenabast[c] for c in codes],
        "n_complaints": [claim_counts[c] for c in codes],
        "n_waste": [waste_counts[c] for c in codes],
    })
    events["events"] = events[["n_cenabast_shortfall", "n_complaints", "n_waste"]].sum(axis=1)

    match_log = pd.DataFrame(log)
    match_log.attrs["n_zgen_mapped"] = n_zgen_mapped
    return events, match_log


def save_all() -> dict:
    """Run the whole preprocessing chain and write data/processed/*."""
    items, exclusions = build_items()
    records, lt_info, lt_summary = build_lead_times(items)
    events, match_log = build_events(items)
    costs = dl.load_costs()

    items = items.merge(lt_summary.drop(columns=["name_es"]), on="code", how="left")
    items = items.merge(events, on="code", how="left")
    event_cols = ["n_cenabast_shortfall", "n_complaints", "n_waste", "events"]
    items[event_cols] = items[event_cols].fillna(0).astype(int)

    items.to_csv(config.DATA_PROCESSED / "items.csv", index=False)
    records.to_csv(config.DATA_PROCESSED / "lead_times.csv", index=False)
    lt_summary.to_csv(config.DATA_PROCESSED / "lead_time_summary.csv", index=False)
    events.to_csv(config.DATA_PROCESSED / "events.csv", index=False)
    exclusions.to_csv(config.DATA_PROCESSED / "exclusions.csv", index=False)
    match_log.to_csv(config.DATA_PROCESSED / "event_match_log.csv", index=False)
    with open(config.DATA_PROCESSED / "costs.json", "w", encoding="utf-8") as fh:
        json.dump(costs, fh, indent=2)

    return {"items": items, "exclusions": exclusions, "lead_times": records,
            "lead_time_summary": lt_summary, "lead_time_info": lt_info,
            "events": events, "match_log": match_log, "costs": costs}
