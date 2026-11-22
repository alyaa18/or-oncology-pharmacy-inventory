"""PURPOSE : Tests for the policy formulas in orinv.policy.
INPUTS  : none (pure functions).
OUTPUTS : pytest pass/fail.
DEPENDS ON : pytest, orinv.policy.
USED BY : the team (pytest), scripts/run_all.py.
OWNER   : B

    python -m pytest tests/test_policy.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from orinv import config, policy  # noqa: E402


def test_zero_variance_gives_zero_safety_stock() -> None:
    """sigma_d = 0 or L = 0 must give SS = 0."""
    assert policy.ss_paper(1.65, 0.0, 30.0) == 0.0
    assert policy.ss_paper(1.65, 12.0, 0.0) == 0.0
    # a negative lead time is clipped to zero, never a complex number
    assert policy.ss_paper(1.65, 12.0, -5.0) == 0.0


def test_safety_stock_formula() -> None:
    """SS = z * sigma_d * sqrt(L) for a known case."""
    assert policy.ss_paper(2.0, 3.0, 25.0) == pytest.approx(2.0 * 3.0 * 5.0)


@pytest.mark.parametrize("d, L, ss", [(10.0, 30.0, 50.0), (0.5, 28.0, 0.0), (100.0, 7.0, 12.5)])
def test_reorder_point_formula(d, L, ss) -> None:
    """s must equal D*L + SS."""
    assert policy.reorder_point(d, L, ss) == pytest.approx(d * L + ss)


def test_eoq_formula() -> None:
    """EOQ must equal sqrt(2*K*Da/h), and doubling Da multiplies Q by sqrt(2)."""
    K, h, da = 22189.55, 31.562954, 5000.0
    assert policy.eoq(da, K, h) == pytest.approx(np.sqrt(2 * K * da / h))
    assert policy.eoq(2 * da, K, h) == pytest.approx(policy.eoq(da, K, h) * np.sqrt(2))


def test_eoq_scales_with_sqrt_of_ordering_cost() -> None:
    """The K sensitivity relies on Q growing with sqrt(K): x25 in K means x5 in Q."""
    base = policy.eoq(1000.0, 22189.55, 31.562954)
    assert policy.eoq(1000.0, 25 * 22189.55, 31.562954) == pytest.approx(5 * base)


def test_eoq_guards_bad_inputs() -> None:
    """h <= 0 or Da <= 0 returns the documented fallback of 1 unit (never divides by zero)."""
    assert policy.eoq(1000.0, 100.0, 0.0) == 1.0
    assert policy.eoq(1000.0, 100.0, -1.0) == 1.0
    assert policy.eoq(0.0, 100.0, 5.0) == 1.0
    assert policy.eoq(-3.0, 100.0, 5.0) == 1.0


def test_lt_aware_not_below_paper() -> None:
    """Lead-time-aware safety stock is never below the paper's when sigma_L > 0."""
    for z, D, sd, L, sL in [(1.65, 10, 4, 30, 5), (2.05, 0.5, 1, 28, 9), (1.28, 100, 20, 36, 1)]:
        assert policy.ss_lt_aware(z, D, sd, L, sL) >= policy.ss_paper(z, sd, L) - 1e-9
    # and it is strictly larger when both D and sigma_L are positive
    assert policy.ss_lt_aware(1.65, 10, 4, 30, 5) > policy.ss_paper(1.65, 4, 30)


def test_lt_aware_equals_paper_when_lead_time_is_fixed() -> None:
    """With sigma_L = 0 the two formulas coincide."""
    assert policy.ss_lt_aware(1.65, 10, 4, 30, 0.0) == pytest.approx(policy.ss_paper(1.65, 4, 30))


def test_z_for_item_documented_factors() -> None:
    """High LRI -> 2.05; AX/AY/BX -> 1.96; CX/CY with Low LRI -> 1.28; otherwise 1.65."""
    assert policy.z_for_item("A", "Z", "High") == config.Z_HIGH_LRI == 2.05
    for abc, xyz in [("A", "X"), ("A", "Y"), ("B", "X")]:
        assert policy.z_for_item(abc, xyz, "Medium") == config.Z_AX_AY_BX == 1.96
    assert policy.z_for_item("C", "X", "Low") == config.Z_CX_CY_LOW == 1.28
    assert policy.z_for_item("C", "Y", "Low") == 1.28
    assert policy.z_for_item("C", "Z", "Low") == config.Z_DEFAULT == 1.65
    assert policy.z_for_item("C", "X", "Medium") == 1.65


def test_high_lri_overrides_segment_rule() -> None:
    """A High LRI item gets 2.05 even if its segment would give 1.96."""
    assert policy.z_for_item("A", "X", "High") == 2.05


def test_demand_statistics_x_class() -> None:
    """X/Y items: daily mean = mean(monthly)/30; annual demand = 12 * mean(monthly)."""
    monthly = [30.0, 60.0, 90.0, 60.0]
    out = policy.demand_statistics(monthly, "X")
    assert out["d_daily"] == pytest.approx(60.0 / 30.0)
    assert out["annual_demand"] == pytest.approx(12 * 60.0)
    assert out["sigma_d"] == pytest.approx(np.std(monthly, ddof=1) / np.sqrt(30.0))


def test_demand_statistics_zero_median_fallback() -> None:
    """Assumption A-08: a Z item with a zero median month uses the mean, so D is not zero."""
    monthly = [0, 0, 0, 0, 0, 0, 10, 20, 0, 0, 0, 90]
    out = policy.demand_statistics(monthly, "Z")
    assert out["d_daily"] > 0
    assert out["d_daily"] == pytest.approx(np.mean(monthly) / 30.0)
