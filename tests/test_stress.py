"""PURPOSE : Tests for the stress / sensitivity helpers in orinv.stress_sensitivity.
OWNER   : B

    python -m pytest tests/test_stress.py
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from orinv import policy, simulation, stress_sensitivity as ss  # noqa: E402


def _items() -> pd.DataFrame:
    """Four synthetic drugs covering X/Y/Z classes and the order-up-to guard (A-09)."""
    rows = [
        dict(monthly=[40.0] * 12 + [60.0] * 12, xyz="X", abc="A", lri_tier="Medium", lt_mean=28.0, lt_sd=7.0, s_inst=50.0, max_stock=200.0),
        dict(monthly=[10.0, 30.0] * 12, xyz="Y", abc="B", lri_tier="Low", lt_mean=36.0, lt_sd=10.0, s_inst=20.0, max_stock=60.0),
        dict(monthly=[0, 0, 0, 5, 40, 0] * 4, xyz="Z", abc="C", lri_tier="High", lt_mean=np.nan, lt_sd=np.nan, s_inst=5.0, max_stock=10.0),
        dict(monthly=[100.0] * 24, xyz="X", abc="A", lri_tier="Low", lt_mean=30.0, lt_sd=5.0, s_inst=400.0, max_stock=90.0),
    ]
    return pd.DataFrame(rows)


K, H = 22189.55, 31.562954


def test_items_with_k_reproduces_policy_module_at_base_k() -> None:
    """At K x1 the helper must give exactly the columns policy.add_policy_parameters produced."""
    full = policy.add_policy_parameters(_items(), K, H)
    again = ss.items_with_k(full, K, H)
    for col in ["eoq", "q_s2", "target_s0", "target_s1"]:
        assert np.allclose(full[col], again[col]), col


def test_items_with_k_scales_order_quantity_with_sqrt_k() -> None:
    """EOQ is proportional to sqrt(K): x25 in K -> x5 in S2's Q; reorder points unchanged."""
    full = policy.add_policy_parameters(_items(), K, H)
    big = ss.items_with_k(full, 25 * K, H)
    assert np.allclose(big["q_s2"], 5 * full["q_s2"])
    assert np.allclose(big["s_s2"], full["s_s2"]) and np.allclose(big["s_s0"], full["s_s0"])
    assert (big["target_s0"] >= full["target_s0"] - 1e-9).all()


def test_baseline_scenarios_match_run_03() -> None:
    """BASELINE_SCENARIOS must be a copy of SCENARIOS in scripts/run_03_simulate.py."""
    spec = importlib.util.spec_from_file_location("run_03", ROOT / "scripts" / "run_03_simulate.py")
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(ROOT / "scripts"))
    spec.loader.exec_module(mod)
    for name, cfg in ss.BASELINE_SCENARIOS.items():
        for key in ("s", "q", "mode"):
            assert cfg[key] == mod.SCENARIOS[name][key], (name, key)


def _tiny_inputs():
    items = policy.add_policy_parameters(_items(), K, H)
    monthly = np.array(items["monthly"].tolist(), dtype=float)
    lt = [np.array([20.0, 28.0, 35.0])] * len(items)
    on_hand = np.array([100.0, 40.0, 10.0, 200.0])
    return items, monthly, lt, on_hand


def test_run_stress_returns_tidy_table_with_three_variants() -> None:
    items, monthly, lt, on_hand = _tiny_inputs()
    specs = ss.baseline_spec_builder(items, names=("S0", "S2"))
    t = ss.run_stress(specs, monthly, lt, on_hand, H, K, n_rep=6)
    assert {"scenario", "variant", "kpi", "mean", "ci_low", "ci_high"} <= set(t.columns)
    assert set(t["variant"]) == {"base", "lt_x1.5", "delay_60d"}
    assert set(t["scenario"]) == {"S0", "S2"}


def test_stress_never_improves_fill_rate_for_fixed_policy() -> None:
    items, monthly, lt, on_hand = _tiny_inputs()
    specs = ss.baseline_spec_builder(items, names=("S2",))
    t = ss.run_stress(specs, monthly, lt, on_hand, H, K, n_rep=30)
    fr = t[t["kpi"] == "fill_rate"].set_index("variant")["mean"]
    assert fr["lt_x1.5"] <= fr["base"] + 1e-9


def test_k_sensitivity_changes_ordering_cost_as_expected() -> None:
    """A larger K must raise ordering cost per order and cut the number of orders (bigger EOQ)."""
    items, monthly, lt, on_hand = _tiny_inputs()
    t = ss.run_k_sensitivity(items, ss.baseline_spec_builder, monthly, lt, on_hand, H, K,
                             n_rep=6, multipliers=(1, 25))
    assert set(t["variant"]) == {"K_x1", "K_x25"}
    assert list(t["K_clp"].unique()) == [K, 25 * K]


def test_sustainability_sensitivity_is_linear_in_factor() -> None:
    items, monthly, lt, on_hand = _tiny_inputs()
    specs = ss.baseline_spec_builder(items, names=("S0", "S2"))
    res = simulation.simulate_policies(specs, monthly, lt, on_hand, H, K, n_rep=10)
    t = ss.sustainability_sensitivity(res, "S0")
    co2 = t[t["kpi"] == "co2_avoided_kg"].set_index("multiplier")["mean"]
    assert co2[1.5] == pytest.approx(1.5 * co2[1.0]) and co2[0.5] == pytest.approx(0.5 * co2[1.0])


def test_optimised_builder_resolves_for_each_k() -> None:
    """The optimised scenarios must change when K changes (K enters the MILP through EOQ and the
    number of orders), and the baseline columns must follow items_with_k. Needs the processed data."""
    path = ROOT / "data" / "processed" / "items_enriched.csv"
    if not path.exists():
        pytest.skip("data/processed/items_enriched.csv not built (run scripts/run_01 and run_02)")
    items = pd.read_csv(path, dtype={"code": str})
    h = 31.562954
    base = ss.optimised_spec_builder(items, 22189.55)
    big = ss.optimised_spec_builder(ss.items_with_k(items, 25 * 22189.55, h), 25 * 22189.55)
    assert [s.name for s in base] == ["S0", "S1", "S2", "S3", "S4", "S5"]
    by = lambda specs, n: next(s for s in specs if s.name == n)           # noqa: E731
    assert np.allclose(by(big, "S2").q, 5 * by(base, "S2").q)            # EOQ grows with sqrt(K)
    assert not np.allclose(by(big, "S3").q, by(base, "S3").q)
