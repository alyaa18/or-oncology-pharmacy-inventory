"""LOGISTIC RISK INDEX (LRI) - paper section 2.1.2.

PURPOSE : Score every drug on five risk components and classify it into
          High / Medium / Low risk tiers.
INPUTS  : item master with dpr, cv, lead-time CV, event counts, ABC-XYZ class.
OUTPUTS : items with lri_* component columns and the final lri + lri_tier.
DEPENDS ON : pandas, numpy, config.
USED BY : policy.py, optimization.py, scripts/run_02_validate_baseline.py.

Formula (paper):  LRI = 0.25 f(dPR) + 0.20 g(CV) + 0.05 h(LTVar)
                      + 0.25 e(Events) + 0.25 c(ABCXYZ)
Each component is scaled to [0,1] with a percentile min-max (5th-95th clip).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import config


def pct_scale(values: pd.Series, clip: tuple[float, float] = config.PERCENTILE_CLIP) -> pd.Series:
    """Percentile min-max scaling to [0,1] with 5th/95th percentile clipping."""
    x = pd.to_numeric(values, errors="coerce").astype(float)
    filled = x.fillna(x.median() if x.notna().any() else 0.0)
    lo, hi = filled.quantile(clip[0]), filled.quantile(clip[1])
    if not np.isfinite(lo) or not np.isfinite(hi) or hi <= lo:
        return pd.Series(0.0, index=x.index)
    return ((filled - lo) / (hi - lo)).clip(0.0, 1.0)


def abc_xyz_score(abc: pd.Series, xyz: pd.Series) -> pd.Series:
    """c = (ABC score + XYZ score) / 2 with A=1,B=.5,C=0 and X=0,Y=.5,Z=1."""
    abc_map = {"A": 1.0, "B": 0.5, "C": 0.0}
    xyz_map = {"X": 0.0, "Y": 0.5, "Z": 1.0}
    a = abc.map(abc_map).astype(float)
    x = xyz.map(xyz_map).astype(float)
    return (a + x) / 2.0


def compute_lri(items: pd.DataFrame) -> pd.DataFrame:
    """Add LRI components, the weighted index and the risk tier."""
    df = items.copy()

    # f(dPR): |dPR|; 'sin evaluacion' -> 0 and flagged.
    dpr = pd.to_numeric(df["dpr"], errors="coerce")
    df["dpr_missing"] = dpr.isna()
    df["f_dpr"] = pct_scale(dpr.abs().fillna(0.0))

    # g(CV): capped at the 50th percentile for Z-class drugs (paper sec 2.1.2),
    # so that high variability alone cannot dominate the risk score.
    cv = pd.to_numeric(df["cv"], errors="coerce").fillna(0.0)
    cv_cap = cv.quantile(0.50)
    cv_capped = np.where(df["xyz"] == "Z", np.minimum(cv, cv_cap), cv)
    df["g_cv"] = pct_scale(pd.Series(cv_capped, index=df.index))
    df["cv_capped_value"] = cv_cap

    # h(LTVar): CV of the drug's own lead times; 0 when fewer than 5 observations.
    lt_cv = pd.to_numeric(df.get("lt_cv", 0.0), errors="coerce").fillna(0.0)
    few = pd.to_numeric(df.get("n_own_cenabast_licitacion", 0), errors="coerce").fillna(0) < 5
    df["ltcv_imputed"] = few
    df["h_ltvar"] = pct_scale(lt_cv.mask(few, 0.0))

    # e(Events): min-max of the raw event counts.
    df["e_events"] = pct_scale(df["events"].astype(float))

    # c(ABCXYZ)
    df["c_abcxyz"] = abc_xyz_score(df["abc"].reset_index(drop=True),
                                   df["xyz"].reset_index(drop=True)).values

    w = config.LRI_WEIGHTS
    df["lri"] = (w["dpr"] * df["f_dpr"] + w["cv"] * df["g_cv"] + w["lt_var"] * df["h_ltvar"]
                 + w["events"] * df["e_events"] + w["abc_xyz"] * df["c_abcxyz"])

    df["lri_tier"] = np.where(df["lri"] >= config.LRI_HIGH, "High",
                              np.where(df["lri"] >= config.LRI_MEDIUM, "Medium", "Low"))
    return df


def tier_summary(items: pd.DataFrame) -> pd.DataFrame:
    """Counts and value share per LRI tier."""
    out = items.groupby("lri_tier").agg(
        n_items=("code", "count"),
        value=("annual_value", "sum"),
        mean_lri=("lri", "mean"),
    ).reindex(["High", "Medium", "Low"]).fillna(0.0)
    out["value_share_pct"] = 100 * out["value"] / items["annual_value"].sum()
    out["item_share_pct"] = 100 * out["n_items"] / len(items)
    return out
