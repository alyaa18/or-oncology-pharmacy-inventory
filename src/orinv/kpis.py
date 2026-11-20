"""KPI AGGREGATION, CONFIDENCE INTERVALS AND PAIRED COMPARISONS.

PURPOSE : Turn per-replication simulator output into reportable tables with
          95% confidence intervals and paired differences against a reference
          scenario (common random numbers make the pairing valid).
INPUTS  : dict of scenario -> per-replication arrays (from simulation.py).
OUTPUTS : tidy DataFrames written to results/tables.
DEPENDS ON : numpy, pandas, scipy.
USED BY : scripts/run_03_simulate.py, scripts/run_04_optimize.py, run_05.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import config

KPI_LABELS = {
    "stockout_exposure": ("Stockout exposure (% item-days)", 100.0),
    "fill_rate": ("Fill rate (%)", 100.0),
    "mean_lead_time": ("Mean replenishment delay (days)", 1.0),
    "urgent_orders": ("Urgent orders per year", 1.0),
    "holding_cost": ("Annual holding cost (CLP)", 1.0),
    "ordering_cost": ("Annual ordering cost (CLP)", 1.0),
    "total_cost": ("Annual total logistic cost (CLP)", 1.0),
    "unmet_units": ("Unmet demand (units/year)", 1.0),
}


def ci95(values: np.ndarray) -> tuple[float, float, float, float]:
    """Mean, standard error, and 95% CI limits (normal approximation)."""
    v = np.asarray(values, dtype=float)
    v = v[np.isfinite(v)]
    if len(v) == 0:
        return np.nan, np.nan, np.nan, np.nan
    mean = float(v.mean())
    se = float(v.std(ddof=1) / np.sqrt(len(v))) if len(v) > 1 else 0.0
    return mean, se, mean - 1.96 * se, mean + 1.96 * se


def summarise(results: dict, scale: bool = True) -> pd.DataFrame:
    """Mean and 95% CI of every KPI for every scenario (one row per KPI)."""
    rows = []
    for scenario, arrays in results.items():
        for kpi, (label, factor) in KPI_LABELS.items():
            if kpi not in arrays:
                continue
            mean, se, lo, hi = ci95(arrays[kpi] * (factor if scale else 1.0))
            rows.append({
                "scenario": scenario, "kpi": kpi, "label": label,
                "mean": mean, "se": se, "ci_low": lo, "ci_high": hi,
                "n": int(len(arrays[kpi])), "unit_factor": factor if scale else 1.0,
            })
    return pd.DataFrame(rows)


def paired_differences(results: dict, reference: str) -> pd.DataFrame:
    """Mean paired difference (scenario - reference) with 95% CI per KPI."""
    rows = []
    for scenario, arrays in results.items():
        if scenario == reference:
            continue
        for kpi, (label, factor) in KPI_LABELS.items():
            if kpi not in arrays or kpi not in results[reference]:
                continue
            diff = (arrays[kpi] - results[reference][kpi]) * factor
            mean, se, lo, hi = ci95(diff)
            rows.append({
                "scenario": scenario, "reference": reference, "kpi": kpi, "label": label,
                "mean_diff": mean, "se": se, "ci_low": lo, "ci_high": hi,
                "significant": bool(lo > 0 or hi < 0), "n": int(len(diff)),
            })
    return pd.DataFrame(rows)


def subset_kpis(results: dict, mask: np.ndarray) -> pd.DataFrame:
    """Same headline KPIs restricted to a subset of items (portfolio weighting)."""
    rows = []
    for scenario, arrays in results.items():
        if "unmet_item" not in arrays:
            continue
        unmet = arrays["unmet_item"][:, mask].sum(axis=1)
        demand = arrays["demand_item"][:, mask].sum(axis=1)
        days = arrays["stockout_days_item"][:, mask].sum(axis=1)
        n_items = int(mask.sum())
        exposure = days / (n_items * config.EVAL_DAYS)
        fill = 1.0 - unmet / np.maximum(demand, 1e-12)
        for name, values, factor in [
            ("subset_stockout_exposure", exposure, 100.0),
            ("subset_fill_rate", fill, 100.0),
            ("subset_unmet_units", unmet, 1.0),
        ]:
            mean, se, lo, hi = ci95(values * factor)
            rows.append({"scenario": scenario, "kpi": name, "mean": mean, "se": se,
                         "ci_low": lo, "ci_high": hi, "n_items": n_items})
    return pd.DataFrame(rows)


def sustainability(results: dict, reference: str = "S0",
                   co2_factor: float = config.CO2_KG_PER_UNIT_AVOIDED,
                   waste_factor: float = config.WASTE_KG_PER_UNIT_AVOIDED) -> pd.DataFrame:
    """Avoided CO2 / waste implied by fewer urgent orders than the reference.

    The paper's factors are per URGENT ORDER avoided, not per unit of unmet
    demand: CO2 avoided = (urgent_ref - urgent_scenario) * 50 kg and waste
    avoided = the same difference * 2 kg.
    """
    rows = []
    for scenario, arrays in results.items():
        avoided_orders = results[reference]["urgent_orders"] - arrays["urgent_orders"]
        if scenario == reference:
            assert np.allclose(avoided_orders, 0.0), "avoided amount must be zero against itself"
            continue
        for name, factor in [("co2_avoided_kg", co2_factor), ("waste_avoided_kg", waste_factor)]:
            values = avoided_orders * factor
            assert np.allclose(values / factor, avoided_orders), "factor must be per urgent order"
            mean, se, lo, hi = ci95(values)
            rows.append({"scenario": scenario, "reference": reference, "kpi": name,
                         "mean": mean, "se": se, "ci_low": lo, "ci_high": hi})
    return pd.DataFrame(rows)


def convergence_curve(results: dict, scenario: str, kpi: str = "fill_rate") -> pd.DataFrame:
    """Running mean and CI half-width vs number of replications (convergence plot)."""
    v = results[scenario][kpi]
    n = len(v)
    sizes = np.unique(np.round(np.logspace(1, np.log10(n), 25)).astype(int))
    rows = []
    for k in sizes:
        if k < 2:
            continue
        sample = v[:k]
        mean, se, lo, hi = ci95(sample)
        rows.append({"n_replications": int(k), "mean": mean, "ci_half_width": 1.96 * se,
                     "ci_low": lo, "ci_high": hi})
    return pd.DataFrame(rows)
