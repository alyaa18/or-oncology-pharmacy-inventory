"""PURPOSE : Stress tests and simulator sensitivities for the evaluated scenarios.
INPUTS  : PolicySpec lists built by orinv.scenarios.build_scenarios, monthly demand,
          empirical lead-time samples, initial on-hand and the cost parameters.
OUTPUTS : tidy tables, one row per (scenario, variant), for results/tables/.
DEPENDS ON : orinv.config, orinv.simulation, orinv.scenarios.
USED BY : scripts/run_04_optimize.py, scripts/run_05_compare_export.py.
OWNER   : B
"""

from __future__ import annotations

from . import config, simulation
from .scenarios import build_scenarios

# TODO 1: stress (a): every lead time multiplied by config.STRESS_LT_MULTIPLIER (1.5).
# TODO 2: stress (b): each regular order gets +STRESS_DELAY_DAYS (60) with probability
#         config.STRESS_DELAY_PROB (0.05) -> simulate_policies(delay_prob=..., delay_days=...).
# TODO 3: stress tests run on S0, S2, S3 and S5 only.
# TODO 4: sensitivity: URGENT_LT_DAYS in {2, 3, 7} via simulate_policies(urgent_lt=...).
# TODO 5: sensitivity: K multipliers {0.5, 1, 5, 25}; K changes eoq and ordering cost.
# TODO 6: sensitivity: CO2 and WASTE factors +/-50%.
# TODO 7: return tidy DataFrames, one row per (scenario, variant).
# TODO 8: obtain the S0/S2/S3/S5 specs from scenarios.build_scenarios (no duplicate logic).


def run_stress(specs, monthly, lt_samples, initial_on_hand, holding_cost, order_cost):
    """Simulate the stress variants and return a tidy table."""
    raise NotImplementedError


def run_sensitivity(specs, monthly, lt_samples, initial_on_hand, holding_cost, order_cost):
    """Simulate the urgent lead time, K and CO2/waste variants; return a tidy table."""
    raise NotImplementedError
