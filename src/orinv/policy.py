"""INVENTORY POLICY PARAMETERS (paper section 2.1.3) and classical formulas.

PURPOSE : Convert demand / lead-time statistics into reorder points and order
          quantities for the three simulated scenarios, and expose the safety
          stock formulas used for validation.
INPUTS  : item master (monthly demand, lead-time stats, ABC-XYZ, LRI tier).
OUTPUTS : items with demand and policy parameter columns.
DEPENDS ON : numpy, pandas, config.
USED BY : simulation.py, optimization.py, scripts/run_03_simulate.py.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import config


# --------------------------------------------------------------------------
# Classical formulas
# --------------------------------------------------------------------------
def ss_paper(z: float, sigma_d: float, lead_time: float) -> float:
    """Paper's safety stock: SS = Z * sigma_d * sqrt(L)."""
    return float(z * sigma_d * np.sqrt(max(lead_time, 0.0)))


def ss_lt_aware(z: float, demand_mean: float, sigma_d: float,
                lead_time: float, sigma_lt: float) -> float:
    """Safety stock with lead-time variability:
    SS = Z * sqrt(L * sigma_d^2 + D^2 * sigma_L^2)."""
    var = max(lead_time, 0.0) * sigma_d ** 2 + (demand_mean ** 2) * (sigma_lt ** 2)
    return float(z * np.sqrt(max(var, 0.0)))


def reorder_point(demand_mean: float, lead_time: float, safety_stock: float) -> float:
    """s = D * L + SS."""
    return float(demand_mean * lead_time + safety_stock)


def eoq(annual_demand: float, order_cost: float, holding_cost: float) -> float:
    """Classical EOQ: Q = sqrt(2 * K * Da / h)."""
    if holding_cost <= 0 or annual_demand <= 0:
        return 1.0
    return float(np.sqrt(2.0 * order_cost * annual_demand / holding_cost))


# --------------------------------------------------------------------------
# Demand statistics
# --------------------------------------------------------------------------
def demand_statistics(monthly: list[float], xyz: str) -> dict:
    """Daily demand mean and standard deviation.

    For Z-class drugs the sample mean/std are distorted by zero months, so the
    paper-faithful proxy is used (docs/04 assumption A-07):
        D      = median(monthly) / 30
        sigma  = (P80(monthly) - median(monthly)) / 0.84 / sqrt(30)
    If the median month is zero the mean is used instead (A-08), otherwise the
    policy mean would be zero while the simulated demand is not.
    For X/Y drugs: D = mean(monthly)/30, sigma_d = std(monthly)/sqrt(30).

    `annual_demand` is always 12 * mean(monthly): that is the expected annual
    demand under the simulator's block bootstrap, and it is what the EOQ needs.
    """
    m = np.asarray(monthly, dtype=float)
    mean_monthly = float(m.mean())
    if xyz == "Z":
        median = float(np.median(m))
        if median <= 0:
            median = mean_monthly
        p80 = float(np.percentile(m, 80))
        sigma_month = max((p80 - median) / 0.84, 0.0)
        daily_mean = median / 30.0
        method = "z_proxy"
    else:
        daily_mean = mean_monthly / 30.0
        sigma_month = float(m.std(ddof=1)) if len(m) > 1 else 0.0
        method = "sample"
    return {
        "d_daily": daily_mean,
        "sigma_month": sigma_month,
        "sigma_d": sigma_month / np.sqrt(30.0),
        "annual_demand": mean_monthly * 12.0,
        "demand_method": method,
    }


# --------------------------------------------------------------------------
# Paper risk-informed service factor
# --------------------------------------------------------------------------
def z_for_item(abc: str, xyz: str, lri_tier: str) -> float:
    """Service factor of the paper's risk-informed scenario (S2)."""
    if lri_tier == "High":
        return config.Z_HIGH_LRI
    if abc + xyz in ("AX", "AY", "BX"):
        return config.Z_AX_AY_BX
    if abc + xyz in ("CX", "CY") and lri_tier == "Low":
        return config.Z_CX_CY_LOW
    return config.Z_DEFAULT


def add_policy_parameters(items: pd.DataFrame, order_cost: float, holding_cost: float) -> pd.DataFrame:
    """Add demand statistics, the three scenarios' (s, Q) and the EOQ baseline."""
    df = items.copy()
    stats = [demand_statistics(row["monthly"], row["xyz"]) for _, row in df.iterrows()]
    for key in stats[0]:
        df[key if key != "annual_demand" else "annual_demand_mean"] = [s[key] for s in stats]

    df["annual_demand"] = df["annual_demand_mean"]
    df["lt_mean_used"] = df["lt_mean"].fillna(30.0)
    df["lt_sd_used"] = df["lt_sd"].fillna(0.0)
    df["z_s2"] = [z_for_item(a, x, t) for a, x, t in zip(df["abc"], df["xyz"], df["lri_tier"])]

    df["ss_paper_base"] = [ss_paper(config.SERVICE_LEVEL_BASE, s, L)
                           for s, L in zip(df["sigma_d"], df["lt_mean_used"])]
    df["ss_s2"] = [ss_paper(z, s, L) for z, s, L in zip(df["z_s2"], df["sigma_d"], df["lt_mean_used"])]
    df["ss_lt_aware"] = [ss_lt_aware(z, d, s, L, sl)
                         for z, d, s, L, sl in zip(df["z_s2"], df["d_daily"], df["sigma_d"],
                                                   df["lt_mean_used"], df["lt_sd_used"])]

    # S0 baseline: the institution's own point and "fill up to max" quantity.
    df["s_s0"] = df["s_inst"].clip(lower=1.0)
    df["q_s0"] = df["max_stock"].clip(lower=1.0)

    # S1 adjusted: paper's classical formula with Z = 1.65.
    df["s_s1"] = [reorder_point(d, L, ss) for d, L, ss in
                  zip(df["d_daily"], df["lt_mean_used"], df["ss_paper_base"])]
    df["q_s1"] = df["q_s0"]

    # S2 risk-informed: (s,Q) with the LRI-dependent service factor and EOQ.
    df["s_s2"] = [reorder_point(d, L, ss) for d, L, ss in
                  zip(df["d_daily"], df["lt_mean_used"], df["ss_s2"])]
    df["q_s2"] = [eoq(a, order_cost, holding_cost) for a in df["annual_demand"]]
    df["eoq"] = df["q_s2"]

    # Order-up-to levels for the fill-to-max scenarios. An (s,S) rule needs
    # S > s; for items whose institutional maximum stock is below the reorder
    # point (inconsistent data) we order one EOQ above s instead of triggering
    # a one-unit order every day (assumption A-09).
    df["target_s0"] = np.maximum(df["q_s0"], df["s_s0"] + df["eoq"].clip(lower=1.0))
    df["target_s1"] = np.maximum(df["q_s0"], df["s_s1"] + df["eoq"].clip(lower=1.0))
    df["oul_guarded_s0"] = df["target_s0"] > df["q_s0"]
    df["oul_guarded_s1"] = df["target_s1"] > df["q_s0"]
    return df
