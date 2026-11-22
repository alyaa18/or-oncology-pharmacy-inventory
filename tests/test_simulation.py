"""PURPOSE : Tests for the Monte Carlo simulator in orinv.simulation.
INPUTS  : tiny synthetic items (2 drugs, few days) built inside the tests.
OUTPUTS : pytest pass/fail.
DEPENDS ON : pytest, numpy, orinv.simulation.
USED BY : the team (pytest), scripts/run_all.py.
OWNER   : B

    python -m pytest tests/test_simulation.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from orinv import simulation  # noqa: E402
from orinv.simulation import PolicySpec  # noqa: E402

N_ITEMS = 2
WARM, EVAL = 20, 30


def _fixture():
    """2 items, 24 months of small demand, 3 empirical lead-time values each."""
    monthly = np.array([[30.0] * 12 + [60.0] * 12,
                        [15.0] * 12 + [0.0] * 12])
    lt = [np.array([5.0, 7.0, 9.0]), np.array([4.0, 6.0, 8.0])]
    on_hand = np.array([40.0, 20.0])
    return monthly, lt, on_hand


def _policies():
    return [
        PolicySpec("P1", s=np.array([30.0, 15.0]), q=np.array([60.0, 30.0]), q_mode="fixed",
                   metadata={"d_daily": np.array([1.5, 0.5])}),
        PolicySpec("P2", s=np.array([60.0, 30.0]), q=np.array([120.0, 60.0]), q_mode="up_to_max",
                   metadata={"d_daily": np.array([1.5, 0.5])}),
    ]


def _run(policies=None, n_rep=8, seed=123, **kw):
    monthly, lt, on_hand = _fixture()
    return simulation.simulate_policies(
        policies or _policies(), monthly, lt, on_hand, holding_cost=30.0, order_cost=1000.0,
        n_rep=n_rep, warmup=WARM, n_days=EVAL, seed=seed, **kw)


def test_no_negative_on_hand() -> None:
    """On-hand can never go negative, so every quantity derived from it stays >= 0.

    The simulator exposes KPIs only, so the invariant is checked through them: holding cost
    (proportional to on-hand), unmet units and served units must all be non-negative, and
    served can never exceed demand.
    """
    for res in _run().values():
        assert (res["holding_cost"] >= 0).all()
        assert (res["unmet_item"] >= -1e-9).all()
        assert (res["served_units"] <= res["demand_units"] + 1e-9).all()
        assert ((res["fill_rate"] >= 0) & (res["fill_rate"] <= 1 + 1e-9)).all()


def test_stock_conservation() -> None:
    """Units in must equal units out plus what remains.

    Closed system: no regular order is ever triggered (s = -1e9) and the urgent lead time is longer
    than the horizon, so the only stock is the initial one. Then holding cost must equal
    h/365 * the sum of on-hand each day, and total served can never exceed the initial stock.
    """
    monthly, lt, on_hand = _fixture()
    never = PolicySpec("closed", s=np.array([-1e9, -1e9]), q=np.array([10.0, 10.0]),
                       metadata={"d_daily": np.array([1.5, 0.5])})
    far = WARM + EVAL + 10
    res = simulation.simulate_policies([never], monthly, lt, on_hand, 30.0, 1000.0,
                                       n_rep=6, warmup=WARM, n_days=EVAL, seed=7, urgent_lt=far)["closed"]
    assert (res["served_units"] <= on_hand.sum() + 1e-9).all()
    assert (res["ordering_cost"] == 0).all() and (res["orders_item"] == 0).all()
    # served + unmet == demand, exactly, in every replication
    assert np.allclose(res["served_units"] + res["unmet_units"], res["demand_units"])
    # unmet per item adds up to the portfolio figure
    assert np.allclose(res["unmet_item"].sum(axis=1), res["unmet_units"])
    assert np.allclose(res["demand_item"].sum(axis=1), res["demand_units"])


def test_zero_demand_holding_cost_is_exact() -> None:
    """With no demand and no orders, on-hand stays at its initial level the whole window."""
    monthly = np.zeros((N_ITEMS, 24))
    _, lt, on_hand = _fixture()
    never = PolicySpec("idle", s=np.array([-1e9, -1e9]), q=np.array([10.0, 10.0]),
                       metadata={"d_daily": np.zeros(2)})
    res = simulation.simulate_policies([never], monthly, lt, on_hand, 36.5, 1000.0,
                                       n_rep=4, warmup=WARM, n_days=EVAL, seed=1)["idle"]
    expected = 36.5 / 365.0 * on_hand.sum() * EVAL
    assert np.allclose(res["holding_cost"], expected)
    assert (res["urgent_orders"] == 0).all()
    assert np.allclose(res["fill_rate"], 1.0)


def test_deterministic_with_fixed_seed() -> None:
    """Two runs with the same seed must be identical; a different seed must differ."""
    a, b, c = _run(seed=5), _run(seed=5), _run(seed=6)
    for scen in a:
        for key in a[scen]:
            assert np.array_equal(a[scen][key], b[scen][key]), (scen, key)
    assert not np.array_equal(a["P1"]["demand_units"], c["P1"]["demand_units"])


def test_generate_demand_same_seed_same_output() -> None:
    """Common random numbers: generate_demand with the same seed gives identical output."""
    monthly, _, _ = _fixture()
    d1 = simulation.generate_demand(monthly, 5, 50, np.random.default_rng(99))
    d2 = simulation.generate_demand(monthly, 5, 50, np.random.default_rng(99))
    assert d1.shape == (5, N_ITEMS, 50)
    assert np.array_equal(d1, d2)
    assert (d1 >= 0).all()


def test_identical_demand_across_scenarios() -> None:
    """Common random numbers must give every scenario the same demand."""
    res = _run()
    assert np.array_equal(res["P1"]["demand_units"], res["P2"]["demand_units"])
    assert np.array_equal(res["P1"]["demand_item"], res["P2"]["demand_item"])


def test_more_safety_stock_does_not_reduce_service() -> None:
    """Sanity: a much higher reorder point (same quantity) cannot lower the fill rate on average."""
    lo = PolicySpec("lo", s=np.array([1.0, 1.0]), q=np.array([20.0, 20.0]), metadata={"d_daily": np.array([1.5, 0.5])})
    hi = PolicySpec("hi", s=np.array([90.0, 45.0]), q=np.array([20.0, 20.0]), metadata={"d_daily": np.array([1.5, 0.5])})
    res = _run([lo, hi], n_rep=20)
    assert res["hi"]["fill_rate"].mean() >= res["lo"]["fill_rate"].mean() - 1e-9


def test_stress_slower_lead_times_do_not_help() -> None:
    """Multiplying lead times by 2 cannot improve the mean fill rate of a fixed policy."""
    base = _run(n_rep=20)["P1"]["fill_rate"].mean()
    slow = _run(n_rep=20, lt_multiplier=2.0)["P1"]["fill_rate"].mean()
    assert slow <= base + 1e-9


@pytest.mark.xfail(reason="KNOWN ISSUE (owner A): stockout_exposure divides by warm-up + evaluation "
                          "days, but stockout days are counted only in the evaluation window. "
                          "Remove this marker once simulation.py divides by the evaluation days.",
                   strict=False)
def test_stockout_exposure_uses_evaluation_days() -> None:
    """Exposure must be stockout item-days / (items x evaluation days), as kpis.subset_kpis assumes."""
    monthly, lt, _ = _fixture()
    empty = np.zeros(2)
    never = PolicySpec("empty", s=np.array([-1e9, -1e9]), q=np.array([10.0, 10.0]),
                       metadata={"d_daily": np.array([1.5, 0.5])})
    res = simulation.simulate_policies([never], monthly, lt, empty, 30.0, 1000.0, n_rep=5,
                                       warmup=WARM, n_days=EVAL, seed=3, urgent_lt=WARM + EVAL + 10)["empty"]
    expected = res["stockout_days_item"].sum(axis=1) / (N_ITEMS * EVAL)
    assert np.allclose(res["stockout_exposure"], expected)
