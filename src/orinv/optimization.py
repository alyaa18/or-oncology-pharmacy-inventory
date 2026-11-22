"""PURPOSE : Service-factor allocation MILP (scenarios S3 and S5), PuLP + CBC.
INPUTS  : data/processed/items_enriched.csv columns (code, price, abc, lri, lri_tier,
          d_daily, sigma_d, lt_mean_used, lt_sd_used, annual_demand, eoq, z_s2)
          and data/processed/costs.json (K, h).
OUTPUTS : chosen z_i per drug; objective value; solver status.
DEPENDS ON : pulp, scipy.stats, orinv.config, orinv.policy.
USED BY : orinv.scenarios, orinv.goal_programming, scripts/run_04_optimize.py,
          tests/test_optimization.py.
OWNER   : A
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pulp
from scipy.stats import norm

from . import config, policy

# Service-factor menu (docs/02_model_formulation.md, set K).
Z_MENU = (1.04, 1.28, 1.65, 1.96, 2.05, 2.33)

# ABC priority weights (docs/02_model_formulation.md, parameter w_i = weight * (1 + LRI)).
ABC_WEIGHTS = {"A": 3.0, "B": 2.0, "C": 1.0}

# Monetary terms are scaled to millions of CLP before solving (CBC conditioning).
CLP_SCALE = 1_000_000.0


def loss_g(z) -> np.ndarray:
    """Standard normal loss function G(z) = phi(z) - z * (1 - Phi(z))."""
    z = np.asarray(z, dtype=float)
    return norm.pdf(z) - z * (1.0 - norm.cdf(z))


def _load_costs() -> tuple[float, float]:
    """Order cost K and holding cost h (single source: data/processed/costs.json)."""
    costs = json.loads((config.DATA_PROCESSED / "costs.json").read_text(encoding="utf-8"))
    return float(costs["K"]), float(costs["h"])


def build_inputs(items: pd.DataFrame, lri: dict | None = None,
                 lead_times: dict | None = None) -> dict:
    """Assemble the SOLVER parameter tables (sigma_i, Q_i, N_i, ES_ik, w_i) from items.

    `items` is the enriched item table (data/processed/items_enriched.csv) with the
    columns listed in the module header. `lri` may be a {code: LRI} mapping and
    `lead_times` a {code: {"mean": L, "sd": sigma_L}} mapping; both override the
    corresponding table columns when given, otherwise the columns are used.

    Both sigma bases of docs/02_model_formulation.md are produced so that S3
    (paper-faithful) and S5 (lead-time-aware) share one parameter table:
        sigma_paper     = sigma_d * sqrt(L)
        sigma_lt_aware  = sqrt(L * sigma_d^2 + D^2 * sigma_L^2)
    The ES matrices are (n_items, len(Z_MENU)); ES_ik = sigma_i * G(z_k).

    Returns a dict of aligned numpy arrays (codes align every vector) including the
    budget under each sigma basis: the S2 safety-stock value
    B = sum_i price_i * z_s2_i * sigma_i.
    """
    df = items.reset_index(drop=True)
    codes = df["code"].astype(str).to_numpy()
    pos = {c: i for i, c in enumerate(codes)}

    lri_vec = df["lri"].to_numpy(dtype=float)
    lt_mean = df["lt_mean_used"].to_numpy(dtype=float)
    lt_sd = df["lt_sd_used"].to_numpy(dtype=float)
    if lri is not None:
        for code, value in lri.items():
            lri_vec[pos[str(code)]] = float(value)
    if lead_times is not None:
        for code, stats in lead_times.items():
            lt_mean[pos[str(code)]] = float(stats["mean"])
            lt_sd[pos[str(code)]] = float(stats["sd"])

    price = df["price"].to_numpy(dtype=float)
    abc = df["abc"].astype(str).to_numpy()
    d_daily = df["d_daily"].to_numpy(dtype=float)
    sigma_d = df["sigma_d"].to_numpy(dtype=float)
    annual = df["annual_demand"].to_numpy(dtype=float)
    z_s2 = df["z_s2"].to_numpy(dtype=float)

    # --- sigma_i over the replenishment cycle (both bases) ---
    sigma_paper = sigma_d * np.sqrt(np.maximum(lt_mean, 0.0))
    sigma_lt = np.sqrt(np.maximum(lt_mean * sigma_d ** 2 + d_daily ** 2 * lt_sd ** 2, 0.0))

    # --- Q_i = EOQ(annual demand, K, h) and N_i = annual demand / Q_i ---
    order_cost, holding_cost = _load_costs()
    q_eoq = np.array([policy.eoq(a, order_cost, holding_cost) for a in annual])
    n_orders = annual / np.maximum(q_eoq, 1e-12)
    if "eoq" in df.columns:  # consistency with the enriched table (same K, h)
        np.testing.assert_allclose(q_eoq, df["eoq"].to_numpy(dtype=float),
                                   rtol=1e-6, atol=1e-9,
                                   err_msg="EOQ mismatch vs items_enriched.csv (costs.json changed?)")

    # --- expected shortage per cycle: ES_ik = sigma_i * G(z_k) ---
    menu = np.asarray(Z_MENU, dtype=float)
    g_z = loss_g(menu)
    es_paper = np.outer(sigma_paper, g_z)
    es_lt = np.outer(sigma_lt, g_z)

    # --- priority weight w_i = abc_weight * (1 + LRI) ---
    w = np.array([ABC_WEIGHTS[a] for a in abc]) * (1.0 + lri_vec)

    # --- budget: the S2 safety-stock value under each sigma basis ---
    budget_paper = float(np.sum(price * z_s2 * sigma_paper))
    budget_lt = float(np.sum(price * z_s2 * sigma_lt))

    return {
        "codes": codes,
        "abc": abc,
        "lri": lri_vec,
        "price": price,
        "d_daily": d_daily,
        "sigma_d": sigma_d,
        "lt_mean": lt_mean,
        "lt_sd": lt_sd,
        "annual_demand": annual,
        "z_s2": z_s2,
        "z_menu": menu,
        "loss_g": g_z,
        "sigma_paper": sigma_paper,
        "sigma_lt_aware": sigma_lt,
        "es_paper": es_paper,
        "es_lt_aware": es_lt,
        "eoq": q_eoq,
        "n_orders": n_orders,
        "w": w,
        "budget_paper": budget_paper,
        "budget_lt_aware": budget_lt,
        "order_cost": order_cost,
        "holding_cost": holding_cost,
    }


def _s2_reference(inputs: dict, sigma: np.ndarray, es: np.ndarray) -> tuple[float, float]:
    """S2 objective (weighted expected shortage) and safety-stock value, in solver scale."""
    es_s2 = sigma * loss_g(inputs["z_s2"])
    objective_s2 = float(np.sum(inputs["w"] * inputs["n_orders"] * es_s2))
    ss_value_s2 = float(np.sum(inputs["price"] / CLP_SCALE * inputs["z_s2"] * sigma))
    return objective_s2, ss_value_s2


def solve_milp(inputs: dict, budget: float | None = None, lt_aware: bool = False) -> dict:
    """Solve the allocation MILP with CBC and return z_i per drug plus status.

    Model (docs/02_model_formulation.md, scaled to millions of CLP):
        min  sum_i sum_k w_i * N_i * ES_ik * x_ik
        s.t. sum_k x_ik = 1                    for every item i
             sum_i sum_k (price_i/1e6) * z_k * sigma_i * x_ik <= B/1e6
             x_ik binary

    `budget` defaults to the S2 safety-stock value under the matching sigma basis,
    so the comparison against the paper's rule is budget-neutral. The S2
    assignment must be feasible for the given budget (asserted), and because it is
    a feasible solution its objective bounds the MILP optimum from above
    (objective <= objective_S2, asserted).

    Returns a dict with keys: status, z (n_items array aligned with
    inputs["codes"]), k_index, objective, objective_s2, ss_value, budget,
    lt_aware. Raises RuntimeError if CBC does not report Optimal, ValueError if
    the S2 assignment violates the budget.
    """
    sigma = inputs["sigma_lt_aware"] if lt_aware else inputs["sigma_paper"]
    es = inputs["es_lt_aware"] if lt_aware else inputs["es_paper"]
    if budget is None:
        budget = inputs["budget_lt_aware"] if lt_aware else inputs["budget_paper"]
    budget = float(budget)

    n_items = len(inputs["codes"])
    menu = inputs["z_menu"]
    n_k = len(menu)
    price_m = inputs["price"] / CLP_SCALE
    budget_m = budget / CLP_SCALE
    w = inputs["w"]
    n_orders = inputs["n_orders"]

    # --- S2 reference: must be feasible, and bounds the optimum from above ---
    objective_s2, ss_value_s2 = _s2_reference(inputs, sigma, es)
    tol = 1e-9 * max(1.0, abs(budget_m))
    if ss_value_s2 > budget_m + tol:
        raise ValueError(
            f"S2 assignment infeasible: S2 safety-stock value {ss_value_s2 * CLP_SCALE:,.0f} CLP "
            f"exceeds budget {budget:,.0f} CLP (lt_aware={lt_aware})."
        )

    # --- PuLP model ---
    model = pulp.LpProblem("service_factor_allocation", pulp.LpMinimize)
    x = {}
    for i in range(n_items):
        for k in range(n_k):
            x[i, k] = pulp.LpVariable(f"x_{i}_{k}", cat="Binary")

    model += pulp.lpSum(
        w[i] * n_orders[i] * es[i, k] * x[i, k] for i in range(n_items) for k in range(n_k)
    ), "weighted_expected_shortage"

    for i in range(n_items):
        model += pulp.lpSum(x[i, k] for k in range(n_k)) == 1, f"one_z_item_{i}"

    model += pulp.lpSum(
        price_m[i] * menu[k] * sigma[i] * x[i, k] for i in range(n_items) for k in range(n_k)
    ) <= budget_m, "safety_stock_budget"

    # --- solve ---
    status = pulp.LpStatus[model.solve(pulp.PULP_CBC_CMD(msg=False))]
    if status != "Optimal":
        raise RuntimeError(f"CBC returned status {status!r} (lt_aware={lt_aware}).")

    # --- extract solution ---
    z = np.zeros(n_items)
    k_index = np.zeros(n_items, dtype=int)
    for i in range(n_items):
        chosen = [k for k in range(n_k) if (x[i, k].varValue or 0.0) > 0.5]
        if len(chosen) != 1:
            raise RuntimeError(f"Item {inputs['codes'][i]} got {len(chosen)} service factors.")
        k_index[i] = chosen[0]
        z[i] = menu[chosen[0]]

    objective = float(pulp.value(model.objective))
    ss_value_m = float(np.sum(price_m * z * sigma))

    assert ss_value_m <= budget_m + 1e-6 * max(1.0, abs(budget_m)), "budget violated by solution"
    assert objective <= objective_s2 + 1e-6 * max(1.0, abs(objective_s2)), \
        "MILP objective above the feasible S2 objective"

    return {
        "status": status,
        "solver": "CBC",
        "codes": inputs["codes"],
        "z": z,
        "k_index": k_index,
        "objective": objective,
        "objective_s2": objective_s2,
        "ss_value": ss_value_m * CLP_SCALE,
        "budget": budget,
        "lt_aware": bool(lt_aware),
    }


def z_to_policy(z, inputs: dict, lt_aware: bool = False) -> pd.DataFrame:
    """Map the chosen z_i to (s, Q): s = d_daily * lt_mean_used + z * sigma_i, Q = EOQ.

    `z` is an array aligned with inputs["codes"] (e.g. the "z" entry of
    solve_milp's result). The sigma basis must match the model that chose z
    (lt_aware=True for S5). Returns a DataFrame with code, z, ss, s, q.
    """
    z = np.asarray(z, dtype=float)
    sigma = inputs["sigma_lt_aware"] if lt_aware else inputs["sigma_paper"]
    ss = z * sigma
    return pd.DataFrame({
        "code": inputs["codes"],
        "z": z,
        "sigma": sigma,
        "ss": ss,
        "s": inputs["d_daily"] * inputs["lt_mean"] + ss,
        "q": inputs["eoq"],
    })
