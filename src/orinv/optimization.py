"""PURPOSE : Service-factor allocation MILP (scenarios S3 and S5), PuLP + CBC.
INPUTS  : data/processed/items_enriched.csv columns (code, price, abc, lri, lri_tier,
          d_daily, sigma_d, lt_mean_used, lt_sd_used, annual_demand, eoq, z_s2).
OUTPUTS : chosen z_i per drug; objective value; solver status.
DEPENDS ON : pulp, scipy.stats, orinv.config, orinv.policy.
USED BY : orinv.scenarios, scripts/run_04_optimize.py, tests/test_optimization.py.
OWNER   : A
"""

from __future__ import annotations

from . import config, policy

# Service-factor menu (docs/02_model_formulation.md, set K).
Z_MENU = (1.04, 1.28, 1.65, 1.96, 2.05, 2.33)


# TODO 1: build sets I = items["code"] and K = Z_MENU.
# TODO 2: sigma_i = sigma_d * sqrt(lt_mean_used); if lt_aware use L*sigma_d^2 + D^2*sigma_L^2.
# TODO 3: Q_i = policy.eoq(annual_demand, K, h) and N_i = annual_demand / Q_i.
# TODO 4: loss function G(z) = phi(z) - z*(1 - Phi(z)); ES_ik = sigma_i * G(z_k).
# TODO 5: w_i = abc_weight * (1 + lri) with A=3, B=2, C=1.
# TODO 6: budget B = sum_i price_i * z_s2_i * sigma_i (value of the S2 safety stock).
# TODO 7: binary x_ik; objective min sum_i sum_k w_i * N_i * ES_ik * x_ik.
# TODO 8: constraints sum_k x_ik == 1 for every i, and
#         sum_i sum_k price_i * z_k * sigma_i * x_ik <= B.
# TODO 9: scale monetary terms to millions of CLP before solving (CBC conditioning).
# TODO 10: assert the S2 assignment is feasible and objective_MILP <= objective_S2.
# TODO 11: read config.K / config.SEED from config, never hard-code them here.


def build_inputs(items, lri, lead_times):
    """Assemble the SOLVER parameter tables (sigma_i, Q_i, N_i, ES_ik, w_i) from items."""
    raise NotImplementedError


def solve_milp(inputs, budget, lt_aware=False):
    """Solve the allocation MILP with CBC and return z_i per drug plus status."""
    raise NotImplementedError


def z_to_policy(z, inputs):
    """Map the chosen z_i to (s, Q): s = d_daily * lt_mean_used + z * sigma_i, Q = eoq."""
    raise NotImplementedError
