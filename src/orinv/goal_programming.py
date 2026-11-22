"""PURPOSE : Goal-programming alternative (scenario S4) with deviation variables.
INPUTS  : the solver tables from orinv.optimization.build_inputs (lead-time-aware
          sigma basis, as S5) and the S2 safety-stock budget on that basis.
OUTPUTS : chosen z_i per drug for a given goal-weight set; deviation values.
DEPENDS ON : pulp, orinv.config, orinv.optimization, orinv.policy.
USED BY : orinv.scenarios, scripts/run_04_optimize.py, tests/test_optimization.py.
OWNER   : A
"""

from __future__ import annotations

import numpy as np
import pulp

from . import optimization

# Two weight sets (docs/02_model_formulation.md).
WEIGHT_SETS = {
    "W1_balanced": (100.0, 100.0, 1.0),
    "W2_service_first": (1000.0, 500.0, 1.0),
}

# Fill-rate goals (docs/02_model_formulation.md, modification 2).
FILL_TARGET_A = 0.97      # G1: A-class fill rate
FILL_TARGET_ALL = 0.95    # G2: overall fill rate

# Lexicographic tie-breaker weight: the formulation adds 1e-6 * sum w_i * N_i * ES_ik * x_ik
# to the deviation objective so zero-deviation solutions are resolved deterministically
# (smallest weighted expected shortage, i.e. service to high-weight items first). CBC's
# cutoff granularity (~1e-7) cannot resolve meaningful differences of that scaled term,
# so solve_gp realises it exactly as a two-stage lexicographic solve; TIE_BREAK_WEIGHT is
# still reported in the combined objective value.
TIE_BREAK_WEIGHT = 1e-6

# Slack allowed on the stage-1 (deviation) optimum when the tie-breaker is minimised in
# stage 2, so the stage-1 solution stays feasible despite floating-point noise.
LEX_EPS = 1e-9


def solve_gp(inputs: dict, budget: float | None = None,
             weights: str | tuple = "W1_balanced") -> dict:
    """Solve the goal programme for one weight set and return z_i per drug.

    Model (docs/02_model_formulation.md, on the LEAD-TIME-AWARE sigma basis, as S5,
    with monetary terms in millions of CLP as in optimization.solve_milp). With
    served-per-cycle coefficient c_ik = D_i * (1 - ES_ik / Q_i), ES on the lt-aware
    basis:

        x_ik binary,  sum_k x_ik = 1                       for every item i
        G1:  sum_{i in A} sum_k c_ik * x_ik + d1- >= 0.97 * sum_{i in A} D_i
        G2:  sum_i sum_k c_ik * x_ik        + d2- >= 0.95 * sum_i D_i
        G3:  sum_i sum_k (price_i/1e6) * z_k * sigma_i * x_ik - d3+ <= B/1e6
        d1-, d2-, d3+ >= 0
        min  w1 * d1-/t1 + w2 * d2-/t2 + w3 * d3+/B
             + 1e-6 * sum_i sum_k w_i * N_i * ES_ik * x_ik        (tie-breaker)
             t1 = 0.97 * D_A (target1),  t2 = 0.95 * D_all (target2)

    The tie-breaker is realised EXACTLY as a two-stage lexicographic solve (CBC's
    cutoff granularity cannot resolve the literal 1e-6 term): stage 1 minimises the
    weighted deviations; stage 2 fixes them at their optimum (+LEX_EPS slack) and
    minimises the weighted-shortage term at weight 1. Among zero-deviation solutions
    the solver therefore deterministically selects the smallest weighted expected
    shortage (service to high-risk / high-weight items first), never an arbitrary
    vertex, and never trades goal deviations for the tie-breaker.

    The group fill rate is sum_i sum_k c_ik * x_ik / sum_i D_i. `weights` is a
    key of WEIGHT_SETS or a (w1, w2, w3) tuple. `budget` defaults to the S2
    safety-stock value on the lt-aware sigma basis (budget-neutral vs S5).

    Returns a dict in the same shape as optimization.solve_milp (status, codes,
    z, k_index, objective, ss_value, budget, lt_aware) plus the weight set, the
    deviation values, the achieved fill rates, the weighted-shortage term and the
    stage-1 deviation value. Raises RuntimeError unless CBC reports Optimal in
    both stages.
    """
    # --- weight set and budget ---
    if isinstance(weights, str):
        if weights not in WEIGHT_SETS:
            raise ValueError(f"unknown weight set {weights!r}; choose from {list(WEIGHT_SETS)}")
        weights_name, w = weights, WEIGHT_SETS[weights]
    else:
        w = tuple(float(v) for v in weights)
        if len(w) != 3 or any(v < 0 for v in w):
            raise ValueError("weights must be a WEIGHT_SETS key or a (w1, w2, w3) tuple")
        weights_name = "custom"
    if budget is None:
        budget = inputs["budget_lt_aware"]
    budget = float(budget)

    sigma = inputs["sigma_lt_aware"]       # S4 shares S5's lead-time-aware basis
    es = inputs["es_lt_aware"]
    n_items = len(inputs["codes"])
    menu = inputs["z_menu"]
    n_k = len(menu)
    price_m = inputs["price"] / optimization.CLP_SCALE
    budget_m = budget / optimization.CLP_SCALE

    # --- goals: served units per day if z_k is chosen, c_ik = D_i*(1 - ES_ik/Q_i) ---
    d_daily = inputs["d_daily"]
    is_a = inputs["abc"] == "A"
    served = d_daily[:, None] * (1.0 - es / inputs["eoq"][:, None])   # (n_items, n_k)
    demand_a = float(d_daily[is_a].sum())
    demand_all = float(d_daily.sum())
    target1 = FILL_TARGET_A * demand_a
    target2 = FILL_TARGET_ALL * demand_all

    # --- PuLP model ---
    model = pulp.LpProblem("goal_programming_allocation", pulp.LpMinimize)
    x = {}
    for i in range(n_items):
        for k in range(n_k):
            x[i, k] = pulp.LpVariable(f"x_{i}_{k}", cat="Binary")
    d1_minus = pulp.LpVariable("d1_minus", lowBound=0)
    d2_minus = pulp.LpVariable("d2_minus", lowBound=0)
    d3_plus = pulp.LpVariable("d3_plus", lowBound=0)

    for i in range(n_items):
        model += pulp.lpSum(x[i, k] for k in range(n_k)) == 1, f"one_z_item_{i}"

    model += (pulp.lpSum(served[i, k] * x[i, k] for i in np.flatnonzero(is_a) for k in range(n_k))
              + d1_minus >= target1), "G1_fill_rate_A"
    model += (pulp.lpSum(served[i, k] * x[i, k] for i in range(n_items) for k in range(n_k))
              + d2_minus >= target2), "G2_fill_rate_overall"
    model += (pulp.lpSum(price_m[i] * menu[k] * sigma[i] * x[i, k]
                         for i in range(n_items) for k in range(n_k))
              - d3_plus <= budget_m), "G3_safety_stock_value"

    deviation_obj = (w[0] * d1_minus / target1 + w[1] * d2_minus / target2
                     + w[2] * d3_plus / budget_m)
    shortage_obj = pulp.lpSum(
        inputs["w"][i] * inputs["n_orders"][i] * es[i, k] * x[i, k]
        for i in range(n_items) for k in range(n_k)
    )

    # --- stage 1: minimise the weighted deviations ---
    model.setObjective(deviation_obj)
    status = pulp.LpStatus[model.solve(pulp.PULP_CBC_CMD(msg=False))]
    if status != "Optimal":
        raise RuntimeError(f"CBC returned status {status!r} for weight set {weights_name!r} (stage 1).")
    deviations_opt = float(pulp.value(deviation_obj) or 0.0)

    # --- stage 2: hold deviations at their optimum, minimise the shortage term ---
    model += (deviation_obj <= deviations_opt + LEX_EPS
              * max(1.0, abs(deviations_opt))), "deviation_optimality"
    model.setObjective(shortage_obj)
    status = pulp.LpStatus[model.solve(pulp.PULP_CBC_CMD(msg=False))]
    if status != "Optimal":
        raise RuntimeError(f"CBC returned status {status!r} for weight set {weights_name!r} (stage 2).")

    # --- extract solution ---
    z = np.zeros(n_items)
    k_index = np.zeros(n_items, dtype=int)
    for i in range(n_items):
        chosen = [k for k in range(n_k) if (x[i, k].varValue or 0.0) > 0.5]
        if len(chosen) != 1:
            raise RuntimeError(f"Item {inputs['codes'][i]} got {len(chosen)} service factors.")
        k_index[i] = chosen[0]
        z[i] = menu[chosen[0]]

    served_chosen = served[np.arange(n_items), k_index]
    weighted_shortage = float(np.sum(
        inputs["w"] * inputs["n_orders"] * es[np.arange(n_items), k_index]
    ))
    ss_value_m = float(np.sum(price_m * z * sigma))

    return {
        "status": status,
        "solver": "CBC",
        "weights_name": weights_name,
        "weights": w,
        "codes": inputs["codes"],
        "z": z,
        "k_index": k_index,
        "objective": deviations_opt + TIE_BREAK_WEIGHT * float(pulp.value(shortage_obj) or 0.0),
        "objective_deviations": deviations_opt,
        "weighted_shortage": weighted_shortage,
        "tie_break_term": TIE_BREAK_WEIGHT * weighted_shortage,
        "d1_minus": max(0.0, float(d1_minus.varValue or 0.0)),
        "d2_minus": max(0.0, float(d2_minus.varValue or 0.0)),
        "d3_plus": max(0.0, float(d3_plus.varValue or 0.0)),
        "fill_rate_a": float(served_chosen[is_a].sum() / demand_a),
        "fill_rate_all": float(served_chosen.sum() / demand_all),
        "target1": target1,
        "target2": target2,
        "ss_value": ss_value_m * optimization.CLP_SCALE,
        "budget": budget,
        "lt_aware": True,
    }
