"""PURPOSE : Tests for the service-factor allocation models (S3, S4, S5).
INPUTS  : data/processed/items_enriched.csv via orinv.optimization.build_inputs.
OUTPUTS : pytest pass/fail.
DEPENDS ON : pytest, orinv.optimization, orinv.goal_programming.
USED BY : the team (pytest), scripts/run_all.py.
OWNER   : A

    python -m pytest tests/test_optimization.py
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from orinv import config, goal_programming, optimization

MENU = np.asarray(optimization.Z_MENU, dtype=float)
TOL = 1e-6  # relative tolerance for CBC rounding


def _z_in_menu(z: np.ndarray) -> np.ndarray:
    """Boolean mask: each z value matches exactly one Z_MENU entry."""
    return np.isclose(z[:, None], MENU[None, :]).sum(axis=1) == 1


@pytest.fixture(scope="module")
def inputs() -> dict:
    """Optimisation parameter tables for the 90 selected items (built once)."""
    items = pd.read_csv(config.DATA_PROCESSED / "items_enriched.csv", dtype={"code": str})
    return optimization.build_inputs(items)


@pytest.fixture(scope="module")
def solved(inputs) -> dict:
    """All Stage-4 solves, once per module: S3, S5, S4 (W1) and the W2 sensitivity."""
    return {
        "S3": optimization.solve_milp(inputs, lt_aware=False),
        "S5": optimization.solve_milp(inputs, lt_aware=True),
        "S4_W1": goal_programming.solve_gp(inputs, weights="W1_balanced"),
        "S4_W2": goal_programming.solve_gp(inputs, weights="W2_service_first"),
    }


def test_solver_status_optimal(solved) -> None:
    """Both solvers must report Optimal (MILP for S3/S5, goal programme for S4)."""
    for name, res in solved.items():
        assert res["status"] == "Optimal", f"{name}: solver status is {res['status']!r}"


def test_budget_respected(inputs, solved) -> None:
    """Safety-stock value must not exceed the S2 budget on the matching sigma basis."""
    cases = [
        ("S3", "sigma_paper", "budget_paper"),
        ("S5", "sigma_lt_aware", "budget_lt_aware"),
        ("S4_W1", "sigma_lt_aware", "budget_lt_aware"),
        ("S4_W2", "sigma_lt_aware", "budget_lt_aware"),
    ]
    for name, sigma_key, budget_key in cases:
        z = solved[name]["z"]
        value = float(np.sum(inputs["price"] * z * inputs[sigma_key]))
        budget = inputs[budget_key]
        assert value <= budget + max(1.0, 1e-9 * budget), f"{name}: {value:,.0f} > {budget:,.0f} CLP"


def test_milp_not_worse_than_s2(solved) -> None:
    """The MILP objective must be <= the S2 objective (S2 is feasible)."""
    for name in ("S3", "S5"):
        res = solved[name]
        assert res["objective"] <= res["objective_s2"] + TOL * max(1.0, abs(res["objective_s2"])), (
            f"{name}: objective {res['objective']:.4f} exceeds the feasible S2 "
            f"objective {res['objective_s2']:.4f}"
        )


def test_one_service_factor_per_drug(inputs, solved) -> None:
    """Exactly one z is selected per drug and it comes from Z_MENU."""
    for name, res in solved.items():
        z = np.asarray(res["z"])
        assert len(z) == len(inputs["codes"]), f"{name}: one z per drug expected"
        assert _z_in_menu(z).all(), f"{name}: z values outside Z_MENU"
        # z == menu[k_index] proves the one-hot extraction behind sum_k x_ik == 1
        assert np.array_equal(z, MENU[np.asarray(res["k_index"])]), \
            f"{name}: z does not match the extracted menu index"


def test_z_to_policy_reproduces_s_and_q(inputs, solved) -> None:
    """z_to_policy must give s = d_daily*lt_mean_used + z*sigma and Q = EOQ."""
    for name, lt_aware in (("S3", False), ("S5", True)):
        pol = optimization.z_to_policy(solved[name]["z"], inputs, lt_aware=lt_aware)
        sigma = inputs["sigma_lt_aware"] if lt_aware else inputs["sigma_paper"]
        expected_s = inputs["d_daily"] * inputs["lt_mean"] + solved[name]["z"] * sigma
        assert np.allclose(pol["s"], expected_s), f"{name}: s not reproduced"
        assert np.allclose(pol["q"], inputs["eoq"]), f"{name}: Q must be the EOQ"
        assert list(pol["code"]) == list(inputs["codes"]), f"{name}: code alignment"
