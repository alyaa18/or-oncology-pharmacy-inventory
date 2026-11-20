"""PURPOSE : Register S3/S4/S5 and run stress tests and simulator sensitivities.
INPUTS  : items_enriched.csv, lead_times_by_item.json, costs.json, run_03_results.npz.
OUTPUTS : scenario dicts for simulation.make_policy_specs; stress and sensitivity tables.
DEPENDS ON : orinv.config, orinv.optimization, orinv.goal_programming, orinv.simulation.
USED BY : scripts/run_04_optimize.py, scripts/run_05_compare_export.py.
OWNER   : A
"""

from __future__ import annotations

from . import config, goal_programming, optimization, simulation

# TODO 1: S3 = MILP allocation (solve_milp) evaluated with s = D*L + z*sigma, q = eoq.
# TODO 2: S4 = goal programming (solve_gp with WEIGHT_SETS["W1_balanced"]).
# TODO 3: S5 = MILP with lt_aware=True (lead-time-aware sigma_i).
# TODO 4: reuse simulation.make_policy_specs and the SAME common random numbers as S0/S1/S2.
# TODO 5: stress (a): every lead time multiplied by config.STRESS_LT_MULTIPLIER (1.5).
# TODO 6: stress (b): each regular order gets +STRESS_DELAY_DAYS (60) with probability
#         config.STRESS_DELAY_PROB (0.05) -> simulate_policies(delay_prob=..., delay_days=...).
# TODO 7: stress tests run on S0, S2, S3 and S5 only.
# TODO 8: sensitivity: URGENT_LT_DAYS in {2, 3, 7} via simulate_policies(urgent_lt=...).
# TODO 9: sensitivity: K multipliers {0.5, 1, 5, 25}; K changes eoq and ordering cost.
# TODO 10: sensitivity: CO2 and WASTE factors +/-50%.
# TODO 11: return tidy DataFrames, one row per (scenario, variant).


def build_scenarios(items, results_s2, costs, n_rep=config.R_REPLICATIONS):
    """Return the S3/S4/S5 PolicySpec lists plus their allocation table."""
    raise NotImplementedError


def run_stress(specs, monthly, lt_samples, initial_on_hand, holding_cost, order_cost):
    """Simulate the stress variants and return a tidy table."""
    raise NotImplementedError


def run_sensitivity(specs, monthly, lt_samples, initial_on_hand, holding_cost, order_cost):
    """Simulate the urgent lead time, K and CO2/waste variants; return a tidy table."""
    raise NotImplementedError
