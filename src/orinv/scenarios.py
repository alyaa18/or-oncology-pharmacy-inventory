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


def build_scenarios(items, results_s2, costs, n_rep=config.R_REPLICATIONS):
    """Return the S3/S4/S5 PolicySpec lists plus their allocation table."""
    raise NotImplementedError
