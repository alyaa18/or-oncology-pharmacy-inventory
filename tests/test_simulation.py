"""PURPOSE : Tests for the Monte Carlo simulator in orinv.simulation.
INPUTS  : tiny synthetic items (2 drugs, few days) built inside the tests.
OUTPUTS : pytest pass/fail.
DEPENDS ON : pytest, numpy, orinv.simulation.
USED BY : the team (pytest), scripts/run_all.py.
OWNER   : B

    python -m pytest tests/test_simulation.py
"""

from __future__ import annotations


# TODO 1: small fixture: 2 items, 60 warm-up + 30 evaluation days, tiny demand, fixed seed.
# TODO 2: test on-hand never goes negative (inspect via a debug hook or a KPI invariant).
# TODO 3: test stock conservation: arrivals - served + initial == final on-hand + backorders.
# TODO 4: test the same seed produces identical KPI arrays.
# TODO 5: test common random numbers: generate_demand with the same seed gives identical output.
# TODO 6: test that all scenarios in one call see the same demand (compare total demand_units).
# TODO 7: keep each test under a second of runtime.


def test_no_negative_on_hand() -> None:
    """On-hand inventory must never become negative."""
    raise NotImplementedError


def test_stock_conservation() -> None:
    """Units in must equal units out plus what remains."""
    raise NotImplementedError


def test_deterministic_with_fixed_seed() -> None:
    """Two runs with the same seed must be identical."""
    raise NotImplementedError


def test_identical_demand_across_scenarios() -> None:
    """Common random numbers must give every scenario the same demand."""
    raise NotImplementedError
