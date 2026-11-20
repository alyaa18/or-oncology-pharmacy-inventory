"""PURPOSE : Tests for the policy formulas in orinv.policy.
INPUTS  : none (pure functions).
OUTPUTS : pytest pass/fail.
DEPENDS ON : pytest, orinv.policy.
USED BY : the team (pytest), scripts/run_all.py.
OWNER   : B

    python -m pytest tests/test_policy.py
"""

from __future__ import annotations


# TODO 1: test ss_paper(z, sigma_d, L) == 0 when sigma_d == 0 or L == 0.
# TODO 2: test reorder_point(D, L, SS) == D*L + SS for a few known values.
# TODO 3: test eoq(Da, K, h) == sqrt(2*K*Da/h) and that doubling Da multiplies Q by sqrt(2).
# TODO 4: test eoq guards against h <= 0 or Da <= 0.
# TODO 5: test ss_lt_aware >= ss_paper when sigma_L > 0.
# TODO 6: test z_for_item returns the documented factor for High LRI and for AX/AY/BX.


def test_zero_variance_gives_zero_safety_stock() -> None:
    """sigma_d = 0 must give SS = 0."""
    raise NotImplementedError


def test_reorder_point_formula() -> None:
    """s must equal D*L + SS."""
    raise NotImplementedError


def test_eoq_formula() -> None:
    """EOQ must equal sqrt(2*K*Da/h)."""
    raise NotImplementedError


def test_lt_aware_not_below_paper() -> None:
    """Lead-time-aware safety stock is never below the paper's when sigma_L > 0."""
    raise NotImplementedError
