"""PURPOSE : Tests for the service-factor allocation models (S3, S4, S5).
INPUTS  : data/processed/items_enriched.csv via orinv.optimization.build_inputs.
OUTPUTS : pytest pass/fail.
DEPENDS ON : pytest, orinv.optimization, orinv.goal_programming.
USED BY : the team (pytest), scripts/run_all.py.
OWNER   : A

    python -m pytest tests/test_optimization.py
"""

from __future__ import annotations


# TODO 1: fixture loading items_enriched.csv and building optimisation inputs once.
# TODO 2: test solver status is "Optimal" for solve_milp and solve_gp.
# TODO 3: test the budget is respected: sum price*z*sigma <= B (with a small tolerance).
# TODO 4: test objective_MILP <= objective_S2 (the S2 assignment is feasible).
# TODO 5: test every drug has exactly one service factor (sum_k x_ik == 1).
# TODO 6: test every chosen z_i belongs to Z_MENU.
# TODO 7: test z_to_policy reproduces s = d_daily*lt_mean_used + z*sigma and Q = eoq.


def test_solver_status_optimal() -> None:
    """Both solvers must report Optimal."""
    raise NotImplementedError


def test_budget_respected() -> None:
    """Safety-stock value must not exceed the S2 budget."""
    raise NotImplementedError


def test_milp_not_worse_than_s2() -> None:
    """The MILP objective must be <= the S2 objective."""
    raise NotImplementedError


def test_one_service_factor_per_drug() -> None:
    """Exactly one z is selected per drug and it comes from Z_MENU."""
    raise NotImplementedError
