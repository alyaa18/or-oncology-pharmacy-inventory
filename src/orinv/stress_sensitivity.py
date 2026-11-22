"""PURPOSE : Stress tests and simulator sensitivities for the evaluated scenarios.
INPUTS  : PolicySpec lists (S0..S5), monthly demand, empirical lead-time samples, initial
          on-hand and the cost parameters; for the K sensitivity also the items table and a
          function that rebuilds the specs for a new K.
OUTPUTS : tidy tables, one row per (scenario, variant, kpi), for results/tables/.
DEPENDS ON : orinv.config, orinv.simulation, orinv.kpis, orinv.policy.
USED BY : scripts/run_04_optimize.py, scripts/run_05_compare_export.py,
          scripts/run_06_stress_baseline.py.
OWNER   : B

How to plug in A's scenarios later
----------------------------------
Everything here works on whatever PolicySpec list you pass in, so S3/S4/S5 need no change:

    run_stress(specs_all, monthly, lt, on_hand, h, K)            # runs on S0, S2, S3, S5 only
    run_sensitivity(specs_all, monthly, lt, on_hand, h, K,
                    items=items, spec_builder=builder)           # builder re-solves for a new K

`spec_builder(items_k, K_k)` must return the PolicySpec list for the items table `items_k`
(whose EOQ-driven columns were already recomputed for K_k). For the baseline use
`baseline_spec_builder`; for the optimised scenarios A wraps `scenarios.build_scenarios`.
"""

from __future__ import annotations

from typing import Callable

import numpy as np
import pandas as pd

from . import config, kpis, policy, simulation

# Scenarios that get stress-tested (docs: S0, S2, S3 and S5 only). Names missing from `specs`
# are skipped, so the same code runs on the baseline (S0, S2) today and on all four later.
STRESS_SCENARIOS = ("S0", "S2", "S3", "S5")
URGENT_LT_VALUES = (2, 3, 7)
K_MULTIPLIERS = (0.5, 1, 5, 25)
FACTOR_MULTIPLIERS = (0.5, 1.0, 1.5)     # CO2 / waste factors at -50%, base, +50%

# Mirrors SCENARIOS in scripts/run_03_simulate.py (tests/test_stress.py checks they agree).
BASELINE_SCENARIOS = {
    "S0": {"s": "s_s0", "q": "target_s0", "mode": "up_to_max"},
    "S1": {"s": "s_s1", "q": "target_s1", "mode": "up_to_max"},
    "S2": {"s": "s_s2", "q": "q_s2", "mode": "fixed"},
}


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
def baseline_spec_builder(items: pd.DataFrame, K: float | None = None,
                          names: tuple[str, ...] = ("S0", "S1", "S2")) -> list:
    """PolicySpec list for the paper scenarios from an items table."""
    chosen = {n: BASELINE_SCENARIOS[n] for n in names}
    return simulation.make_policy_specs(items, chosen)


def optimised_spec_builder(items: pd.DataFrame, K: float | None = None) -> list:
    """PolicySpec list S0..S5 for the items table, RE-SOLVING the optimiser for the K in force.

    K enters the optimiser through the order quantity (EOQ) and the number of orders per year, so
    S3, S4 and S5 must be re-solved whenever K changes. `optimization.build_inputs` reads K from
    data/processed/costs.json, so for the duration of the solve we swap in the requested K with
    `mock.patch` (no change to owner A's files, and costs.json is never touched).
    S1 (not built by scenarios.build_scenarios) is added from the baseline builder, in order.
    """
    import json
    from unittest import mock

    from . import optimization, scenarios

    costs = json.loads((config.DATA_PROCESSED / "costs.json").read_text(encoding="utf-8"))
    k_used = float(costs["K"] if K is None else K)
    h_used = float(costs["h"])
    with mock.patch.object(optimization, "_load_costs", lambda: (k_used, h_used)):
        out = scenarios.build_scenarios(items)
    specs = list(out["specs"])                       # S0, S2, S3, S4, S5
    s1 = baseline_spec_builder(items, names=("S1",))
    return [specs[0], *s1, *specs[1:]]


def items_with_k(items: pd.DataFrame, K: float, h: float) -> pd.DataFrame:
    """Recompute every column that depends on the ordering cost K.

    K only enters through EOQ, so three things change: the EOQ itself (= S2's Q) and the
    order-up-to levels of S0 and S1 (they use `s + EOQ` when the institutional maximum is below
    s, assumption A-09). The reorder points do not depend on K. Mirrors
    policy.add_policy_parameters; tests/test_stress.py checks that K x1 reproduces it exactly.
    """
    df = items.copy()
    df["eoq"] = [policy.eoq(a, K, h) for a in df["annual_demand"]]
    df["q_s2"] = df["eoq"]
    eoq1 = df["eoq"].clip(lower=1.0)
    df["target_s0"] = np.maximum(df["q_s0"], df["s_s0"] + eoq1)
    df["target_s1"] = np.maximum(df["q_s0"], df["s_s1"] + eoq1)
    return df


def _tidy(results: dict, variant: str, group: str, extra: dict | None = None) -> pd.DataFrame:
    """kpis.summarise + labels for the variant, tidy: one row per (scenario, variant, kpi)."""
    t = kpis.summarise(results)
    t.insert(1, "variant", variant)
    t.insert(2, "group", group)
    for k, v in (extra or {}).items():
        t[k] = v
    return t


def _only(specs: list, names: tuple[str, ...]) -> list:
    return [s for s in specs if s.name in names]


# --------------------------------------------------------------------------
# stress tests  (TODO 1-3)
# --------------------------------------------------------------------------
def run_stress(specs, monthly, lt_samples, initial_on_hand, holding_cost, order_cost,
               n_rep: int = config.R_REPLICATIONS, scenarios: tuple[str, ...] = STRESS_SCENARIOS,
               seed: int = config.SEED) -> pd.DataFrame:
    """Simulate the stress variants and return a tidy table.

    Variants: `base` (no stress, for reference), `lt_x1.5` (every lead time multiplied by
    config.STRESS_LT_MULTIPLIER) and `delay_60d` (each regular order gets +60 days with
    probability 5%). Same seed, so the base row equals the headline simulation.
    """
    use = _only(specs, scenarios)
    if not use:
        raise ValueError(f"none of {scenarios} found in specs {[s.name for s in specs]}")
    common = dict(monthly=monthly, lt_samples=lt_samples, initial_on_hand=initial_on_hand,
                  holding_cost=holding_cost, order_cost=order_cost, n_rep=n_rep, seed=seed)
    variants = {
        "base": {},
        f"lt_x{config.STRESS_LT_MULTIPLIER}": {"lt_multiplier": config.STRESS_LT_MULTIPLIER},
        f"delay_{config.STRESS_DELAY_DAYS}d": {"delay_prob": config.STRESS_DELAY_PROB,
                                              "delay_days": config.STRESS_DELAY_DAYS},
    }
    frames = []
    for name, kw in variants.items():
        res = simulation.simulate_policies(use, **common, **kw)
        frames.append(_tidy(res, name, "stress"))
    return pd.concat(frames, ignore_index=True)


# --------------------------------------------------------------------------
# sensitivities  (TODO 4-6)
# --------------------------------------------------------------------------
def run_k_sensitivity(items: pd.DataFrame, spec_builder: Callable, monthly, lt_samples,
                      initial_on_hand, holding_cost, base_order_cost,
                      n_rep: int = config.R_REPLICATIONS,
                      multipliers: tuple[float, ...] = K_MULTIPLIERS,
                      seed: int = config.SEED) -> pd.DataFrame:
    """K x {0.5, 1, 5, 25}: K changes EOQ (so order sizes) and the ordering cost per order."""
    frames = []
    for m in multipliers:
        K = base_order_cost * m
        items_k = items_with_k(items, K, holding_cost)
        specs = spec_builder(items_k, K)
        res = simulation.simulate_policies(specs, monthly, lt_samples, initial_on_hand,
                                           holding_cost=holding_cost, order_cost=K,
                                           n_rep=n_rep, seed=seed)
        frames.append(_tidy(res, f"K_x{m:g}", "K", {"multiplier": m, "K_clp": K}))
    return pd.concat(frames, ignore_index=True)


def run_urgent_sensitivity(specs, monthly, lt_samples, initial_on_hand, holding_cost, order_cost,
                           n_rep: int = config.R_REPLICATIONS, values: tuple[int, ...] = URGENT_LT_VALUES,
                           seed: int = config.SEED) -> pd.DataFrame:
    """Urgent-order lead time in {2, 3, 7} days (assumption A-12)."""
    frames = []
    for days in values:
        res = simulation.simulate_policies(specs, monthly, lt_samples, initial_on_hand,
                                           holding_cost, order_cost, n_rep=n_rep, seed=seed,
                                           urgent_lt=days)
        frames.append(_tidy(res, f"urgent_lt_{days}d", "urgent_lt", {"urgent_lt_days": days}))
    return pd.concat(frames, ignore_index=True)


def sustainability_sensitivity(results: dict, reference: str = "S0",
                               multipliers: tuple[float, ...] = FACTOR_MULTIPLIERS) -> pd.DataFrame:
    """CO2 / waste proxies at -50%, base and +50% (assumption A-14). No new simulation needed:
    the avoided amounts are linear in the factor, so this reuses the base run's urgent orders."""
    frames = []
    for m in multipliers:
        t = kpis.sustainability(results, reference,
                                co2_factor=config.CO2_KG_PER_UNIT_AVOIDED * m,
                                waste_factor=config.WASTE_KG_PER_UNIT_AVOIDED * m)
        t.insert(1, "variant", f"factors_x{m:g}")
        t.insert(2, "group", "sustainability")
        t["multiplier"] = m
        frames.append(t)
    return pd.concat(frames, ignore_index=True)


def run_sensitivity(specs, monthly, lt_samples, initial_on_hand, holding_cost, order_cost,
                    items: pd.DataFrame | None = None, spec_builder: Callable | None = None,
                    n_rep: int = config.R_REPLICATIONS, seed: int = config.SEED) -> pd.DataFrame:
    """Simulate the urgent lead time, K and CO2/waste variants; return one tidy table.

    The K variants need `items` and `spec_builder`; without them they are skipped and a warning
    is printed, so a partial table is never mistaken for a complete one.
    """
    frames = [run_urgent_sensitivity(specs, monthly, lt_samples, initial_on_hand, holding_cost,
                                     order_cost, n_rep, seed=seed)]
    base = simulation.simulate_policies(specs, monthly, lt_samples, initial_on_hand, holding_cost,
                                        order_cost, n_rep=n_rep, seed=seed)
    ref = "S0" if "S0" in base else specs[0].name
    frames.append(sustainability_sensitivity(base, reference=ref))
    if items is not None and spec_builder is not None:
        frames.append(run_k_sensitivity(items, spec_builder, monthly, lt_samples, initial_on_hand,
                                        holding_cost, order_cost, n_rep, seed=seed))
    else:
        print("[stress_sensitivity] WARNING: K sensitivity skipped (pass items= and spec_builder=).")
    return pd.concat(frames, ignore_index=True)
