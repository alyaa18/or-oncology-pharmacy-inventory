"""PURPOSE : Register S3/S4/S5 as simulated policies from their solved allocations.
INPUTS  : items_enriched.csv columns (z_s2, s_s2, q_s2, eoq, ...), optionally the
          run_03 S2 per-replication arrays and the costs.json parameters.
OUTPUTS : PolicySpec list for S0/S2/S3/S4/S5, the allocation table and solve info.
DEPENDS ON : orinv.config, orinv.optimization, orinv.goal_programming, orinv.simulation.
USED BY : scripts/run_04_optimize.py, scripts/run_05_compare_export.py,
          orinv.stress_sensitivity (owner B).
OWNER   : A

Notes
-----
* Stress tests and simulator sensitivities live in `orinv.stress_sensitivity`
  (owner B); this module only solves and registers the optimised scenarios so
  every consumer shares one allocation.
* Common random numbers: every spec returned here is evaluated through
  `simulation.simulate_policies`, whose per-chunk demand / lead-time streams are
  seeded from `config.SEED` exactly as in `scripts/run_03_simulate.py`, so
  S3/S4/S5 see the same randomness as S0/S1/S2 and differences stay paired.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import config, goal_programming, optimization, simulation

# S0/S2 mirror run_03's scenario definitions (identical columns and modes) so the
# S3/S4/S5 comparison is against the very same baselines.
_BASE_SCENARIOS = {
    "S0": {"s": "s_s0", "q": "target_s0", "mode": "up_to_max"},
    "S2": {"s": "s_s2", "q": "q_s2", "mode": "fixed"},
}

# Optimised scenarios: z solved on the matching sigma basis, s = D*L + z*sigma,
# Q = EOQ (fixed quantity), exactly as docs/02_model_formulation.md prescribes.
_OPT_SCENARIOS = {
    "S3": {"z": "z_s3", "s": "s_s3", "q": "q_s3", "mode": "fixed", "lt_aware": False},
    "S4": {"z": "z_s4", "s": "s_s4", "q": "q_s4", "mode": "fixed", "lt_aware": True},
    "S5": {"z": "z_s5", "s": "s_s5", "q": "q_s5", "mode": "fixed", "lt_aware": True},
}


def build_scenarios(items: pd.DataFrame, results_s2: dict | None = None,
                    costs: dict | None = None, n_rep: int | None = None) -> dict:
    """Solve S3/S4/S5 and return the PolicySpec list plus the allocation table.

    `items` is the enriched item table (data/processed/items_enriched.csv) with
    the run_02 policy columns. `results_s2` may be the per-replication arrays of
    S2 stored by run_03 (used only to infer `n_rep` when it is not given);
    `costs` may be the parsed costs.json (checked against the values
    build_inputs loads). `n_rep` defaults to config.R_REPLICATIONS.

    Returns a dict with:
      * "specs"       - PolicySpec list for S0, S2, S3, S4, S5 (in that order),
                        built by simulation.make_policy_specs, ready for
                        simulate_policies with the common random numbers;
      * "allocation"  - DataFrame: code, drug_name, abc, lri, lri_tier,
                        z_S2, z_S3, z_S4, z_S5 (the Stage-4 allocation table);
      * "info"        - solve results per model (incl. the W2 sensitivity),
                        both budgets, n_rep and the shared solver inputs.
    """
    df = items.reset_index(drop=True).copy()
    inputs = optimization.build_inputs(df)

    if costs is not None:
        if (not np.isclose(float(costs["K"]), inputs["order_cost"])
                or not np.isclose(float(costs["h"]), inputs["holding_cost"])):
            raise ValueError("costs disagree with data/processed/costs.json (single source of truth)")
    if n_rep is None:
        n_rep = int(len(results_s2["fill_rate"])) if results_s2 is not None else config.R_REPLICATIONS

    # --- solve the three models (S4 also carries the W2 sensitivity) ---
    solves = {
        "S3": optimization.solve_milp(inputs, lt_aware=False),
        "S4": goal_programming.solve_gp(inputs, weights="W1_balanced"),
        "S4_W2_sensitivity": goal_programming.solve_gp(inputs, weights="W2_service_first"),
        "S5": optimization.solve_milp(inputs, lt_aware=True),
    }
    for res in solves.values():
        if res["status"] != "Optimal":
            raise RuntimeError(f"solver status {res['status']!r} for a Stage-4 model")

    # --- map every z to (s, Q) on the matching sigma basis ---
    for name, spec in _OPT_SCENARIOS.items():
        pol = optimization.z_to_policy(solves[name]["z"], inputs, lt_aware=spec["lt_aware"])
        pol = pol.set_index("code").loc[df["code"].astype(str)]   # alignment guard
        df[spec["z"]] = pol["z"].to_numpy()
        df[spec["s"]] = pol["s"].to_numpy()
        df[spec["q"]] = pol["q"].to_numpy()

    scenario_cols = {name: {"s": cfg["s"], "q": cfg["q"], "mode": cfg["mode"]}
                     for name, cfg in {**_BASE_SCENARIOS, **_OPT_SCENARIOS}.items()}
    specs = simulation.make_policy_specs(df, scenario_cols)

    allocation = pd.DataFrame({
        "code": df["code"].astype(str),
        "drug_name": df["drug_name"],
        "abc": df["abc"],
        "lri": df["lri"],
        "lri_tier": df["lri_tier"],
        "z_S2": inputs["z_s2"],
        "z_S3": solves["S3"]["z"],
        "z_S4": solves["S4"]["z"],
        "z_S5": solves["S5"]["z"],
    })

    return {
        "specs": specs,
        "allocation": allocation,
        "info": {
            "n_rep": n_rep,
            "budget_paper": inputs["budget_paper"],
            "budget_lt_aware": inputs["budget_lt_aware"],
            "solves": solves,
            "inputs": inputs,
        },
    }
