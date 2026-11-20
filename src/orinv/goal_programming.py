"""PURPOSE : Goal-programming alternative (scenario S4) with deviation variables.
INPUTS  : the same tables as orinv.optimization.build_inputs (items, LRI, lead times).
OUTPUTS : chosen z_i per drug for a given goal-weight set; deviation values.
DEPENDS ON : pulp, orinv.config, orinv.optimization, orinv.policy.
USED BY : orinv.scenarios, scripts/run_04_optimize.py.
OWNER   : A
"""

from __future__ import annotations

from . import config, optimization

# Two weight sets (docs/02_model_formulation.md).
WEIGHT_SETS = {
    "W1_balanced": (100.0, 100.0, 1.0),
    "W2_service_first": (1000.0, 500.0, 1.0),
}


# TODO 1: build inputs via optimization.build_inputs so both models share parameters.
# TODO 2: declare deviation variables d1_minus, d2_minus, d3_plus, all >= 0.
# TODO 3: G1 - A-class fill rate >= 0.97: sum over A of d_daily*(1 - ES_ik/Q_i) + d1_minus
#         >= 0.97 * sum over A of d_daily.
# TODO 4: G2 - overall fill rate >= 0.95: same expression over all items, with d2_minus.
# TODO 5: G3 - safety-stock value <= B: sum_i price_i*z_k*sigma_i*x_ik - d3_plus <= B.
# TODO 6: group fill rate = sum_i d_daily*(1 - ES_ik/Q_i)*x_ik / sum_i d_daily.
# TODO 7: objective uses the weight set: w1*d1_minus/target1 + w2*d2_minus/target2
#         + w3*d3_plus/B, with targets 0.97*A_demand and 0.95*total_demand.
# TODO 8: solve both WEIGHT_SETS; return the first as S4 and keep the second as sensitivity.
# TODO 9: assert solver status is Optimal.
# TODO 10: return z_i per drug in the same shape as optimization.solve_milp.


def solve_gp(inputs, budget, weights):
    """Solve the goal programme for one weight set and return z_i per drug."""
    raise NotImplementedError
