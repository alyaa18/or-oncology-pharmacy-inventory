"""ABC-XYZ SEGMENTATION (paper section 2.1.1) and comparison with the sheet labels.

PURPOSE : Recompute the ABC (value) and XYZ (demand variability) classes with
          the paper's published rules and compare them with the classes already
          stored in the dataset (to expose reproduction discrepancies).
INPUTS  : data/processed/items.csv (annual_value, cv).
OUTPUTS : items with columns abc_calc, xyz_calc, abc_xyz_calc; comparison table.
DEPENDS ON : pandas, numpy, config.
USED BY : lri.py, policy.py, scripts/run_02_validate_baseline.py.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import config


def abc_class(values: pd.Series) -> pd.Series:
    """Class A/B/C by descending cumulative value share (A<=80%, B<=95%, else C)."""
    values = values.fillna(0.0).astype(float)
    order = values.sort_values(ascending=False)
    total = order.sum()
    if total <= 0:
        return pd.Series("C", index=values.index)
    cum = order.cumsum() / total
    labels = pd.Series("C", index=order.index)
    labels[cum <= config.ABC_B_THRESHOLD] = "B"
    labels[cum <= config.ABC_A_THRESHOLD] = "A"
    return labels.reindex(values.index)


def xyz_class(cv: pd.Series) -> pd.Series:
    """Class X/Y/Z by coefficient of variation."""
    cv = cv.astype(float)
    labels = pd.Series("Z", index=cv.index)
    labels[cv <= config.XYZ_Y_THRESHOLD] = "Y"
    labels[cv < config.XYZ_X_THRESHOLD] = "X"
    return labels


def classify(items: pd.DataFrame) -> pd.DataFrame:
    """Add recomputed segmentation columns to the item master."""
    df = items.copy()
    df["abc_calc"] = abc_class(df["annual_value"])
    df["xyz_calc"] = xyz_class(df["cv"])
    df["abc_xyz_calc"] = df["abc_calc"] + df["xyz_calc"]
    return df


def segment_summary(items: pd.DataFrame, segment_col: str, value_col: str = "annual_value") -> pd.DataFrame:
    """Count items and value share per segment."""
    total_value = items[value_col].sum()
    out = (items.groupby(segment_col)
           .agg(n_items=("code", "count"), value=(value_col, "sum"))
           .reindex([a + x for a in "ABC" for x in "XYZ"]))
    out["n_items"] = out["n_items"].fillna(0).astype(int)
    out["value"] = out["value"].fillna(0.0)
    out["value_share_pct"] = 100 * out["value"] / total_value if total_value else 0.0
    out["item_share_pct"] = 100 * out["n_items"] / len(items)
    return out


def comparison(items: pd.DataFrame) -> pd.DataFrame:
    """Segment counts / value shares: our recomputation vs the dataset labels."""
    ours = segment_summary(items, "abc_xyz_calc")
    sheet = segment_summary(items, "abc_xyz")
    cmp = pd.DataFrame({
        "segment": ours.index,
        "n_calc": ours["n_items"].values,
        "n_sheet": sheet["n_items"].values,
        "value_share_calc_pct": ours["value_share_pct"].round(2).values,
        "value_share_sheet_pct": sheet["value_share_pct"].round(2).values,
    })
    cmp["n_diff"] = cmp["n_calc"] - cmp["n_sheet"]
    cmp["label_agrees"] = cmp["n_diff"] == 0
    return cmp


def agreement(items: pd.DataFrame) -> dict:
    """Item-level agreement between recomputed and sheet segment labels."""
    same = (items["abc_xyz_calc"] == items["abc_xyz"])
    return {
        "n_items": int(len(items)),
        "n_same_segment": int(same.sum()),
        "pct_same_segment": round(100 * same.mean(), 2),
        "n_same_abc": int((items["abc_calc"] == items["abc"]).sum()),
        "n_same_xyz": int((items["xyz_calc"] == items["xyz"]).sum()),
    }
