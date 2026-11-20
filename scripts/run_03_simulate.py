"""STAGE 3 - scenario simulation (S0 baseline, S1 adjusted, S2 risk-informed).

PURPOSE : Run the Monte-Carlo evaluation of the three paper scenarios with
          common random numbers, write KPI tables with 95% CIs, paired
          differences, prioritised-subset KPIs and convergence data.
INPUTS  : data/processed/items_enriched.csv, lead_times_by_item.json, costs.json
OUTPUTS : results/tables/scenario_*.csv, results/run_03_results.npz,
          results/logs/stage3_simulation.log
DEPENDS ON : orinv.simulation, orinv.kpis, orinv.config
USED BY : scripts/run_04_optimize.py (CRN reuse), run_05_compare_export.py, run_all.py

Usage
-----
    python scripts/run_03_simulate.py [--reps 1000] [--quick]
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from orinv import config, kpis, simulation  # noqa: E402

SCENARIOS = {
    "S0": {"s": "s_s0", "q": "target_s0", "mode": "up_to_max",
           "label": "Baseline (institutional s, fill to max)"},
    "S1": {"s": "s_s1", "q": "target_s1", "mode": "up_to_max",
           "label": "Adjusted (s = D*L + 1.65*sigma_d*sqrt(L))"},
    "S2": {"s": "s_s2", "q": "q_s2", "mode": "fixed",
           "label": "Risk-informed (LRI service factors + EOQ)"},
}


def load_inputs():
    items = pd.read_csv(config.DATA_PROCESSED / "items_enriched.csv", dtype={"code": str})
    lt_arrays = json.loads((config.DATA_PROCESSED / "lead_times_by_item.json").read_text(encoding="utf-8"))
    lt_samples = [np.asarray(lt_arrays[c], dtype=np.float64) for c in items["code"]]
    monthly = np.array([json.loads(x) for x in pd.read_csv(
        config.DATA_PROCESSED / "items.csv", dtype={"code": str}
    ).set_index("code").loc[items["code"], "monthly"]], dtype=np.float64)
    costs = json.loads((config.DATA_PROCESSED / "costs.json").read_text(encoding="utf-8"))
    return items, monthly, lt_samples, costs


def priority_mask(items: pd.DataFrame) -> np.ndarray:
    """Paper-style prioritised subset: High LRI, or Medium LRI with dPR >= 40%."""
    dpr = pd.to_numeric(items["dpr"], errors="coerce").fillna(0.0)
    return ((items["lri_tier"] == "High") | ((items["lri_tier"] == "Medium") & (dpr >= 0.40))).to_numpy()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=config.R_REPLICATIONS)
    ap.add_argument("--quick", action="store_true", help="small run for smoke tests")
    args = ap.parse_args(argv)
    n_rep = 60 if args.quick else args.reps

    items, monthly, lt_samples, costs = load_inputs()
    policies = simulation.make_policy_specs(items, SCENARIOS)
    mask = priority_mask(items)

    lines: list[str] = []
    def log(msg: str = "") -> None:
        print(msg)
        lines.append(msg)

    log("=" * 78)
    log("STAGE 3 - MONTE CARLO SCENARIO SIMULATION")
    log("=" * 78)
    log(f"items={len(items)}  replications={n_rep}  warm-up={config.WARMUP_DAYS}d  "
        f"evaluation={config.EVAL_DAYS}d  seed={config.SEED}  config_hash={config.config_hash()}")
    log(f"Prioritised subset items: {int(mask.sum())}")

    t0 = time.time()
    results = simulation.simulate_policies(
        policies, monthly, lt_samples,
        initial_on_hand=items["stock_jun2025"].to_numpy(dtype=float),
        holding_cost=costs["h"], order_cost=costs["K"],
        n_rep=n_rep,
    )
    elapsed = time.time() - t0
    log(f"Simulation wall time: {elapsed:.1f} s")

    # ---- tables ----
    summary = kpis.summarise(results)
    summary.insert(0, "label_scenario", summary["scenario"].map({k: v["label"] for k, v in SCENARIOS.items()}))
    summary.to_csv(config.TABLES / "scenario_kpis.csv", index=False)

    paired_s2 = kpis.paired_differences(results, "S2")
    paired_s2.to_csv(config.TABLES / "scenario_paired_vs_S2.csv", index=False)
    paired_s0 = kpis.paired_differences(results, "S0")
    paired_s0.to_csv(config.TABLES / "scenario_paired_vs_S0.csv", index=False)

    subset = kpis.subset_kpis(results, mask)
    subset.to_csv(config.TABLES / "scenario_subset_kpis.csv", index=False)

    sust = kpis.sustainability(results, reference="S0")
    sust.to_csv(config.TABLES / "scenario_sustainability.csv", index=False)

    conv_fill = kpis.convergence_curve(results, "S2", "fill_rate")
    conv_fill.to_csv(config.TABLES / "scenario_convergence_fill_rate.csv", index=False)
    conv_stock = kpis.convergence_curve(results, "S2", "stockout_exposure")
    conv_stock.to_csv(config.TABLES / "scenario_convergence_stockout.csv", index=False)

    # ---- persistence of per-replication arrays (for figures / paired tests) ----
    np.savez_compressed(
        config.RESULTS / "run_03_results.npz",
        **{f"{scen}__{k}": v for scen, arrs in results.items() for k, v in arrs.items()},
        priority_mask=mask, item_codes=items["code"].to_numpy(),
    )

    # ---- console report ----
    log("")
    log("--- Headline KPIs (mean [95% CI]) ---")
    pivot = summary.pivot(index="kpi", columns="scenario", values="mean").loc[list(kpis.KPI_LABELS)]
    log(pivot.round(3).to_string())
    log("")
    log("--- Paired differences vs S2 (negative = better only for cost/stockout/unmet) ---")
    for kpi in ["stockout_exposure", "fill_rate", "urgent_orders", "total_cost", "unmet_units"]:
        row = paired_s2[paired_s2["kpi"] == kpi]
        for _, r in row.iterrows():
            log(f"  {r['scenario']} {kpi:<18} diff={r['mean_diff']:>12.3f} "
                f"CI=[{r['ci_low']:.3f}, {r['ci_high']:.3f}] significant={r['significant']}")
    log("")
    log("--- Prioritised subset ---")
    log(subset.round(3).to_string(index=False))
    log("")
    log("--- Paper-direction check (S2 vs S0) ---")
    d = paired_s0[paired_s0["scenario"] == "S2"].set_index("kpi")
    checks = {
        "stockouts lower in S2": d.loc["stockout_exposure", "mean_diff"] < 0,
        "fill rate higher in S2": d.loc["fill_rate", "mean_diff"] > 0,
        "urgent orders lower in S2": d.loc["urgent_orders", "mean_diff"] < 0,
    }
    for text, passed in checks.items():
        log(f"  {text:<32}: {'YES' if passed else 'NO'}")
    log(f"  total cost difference (S2-S0)   : {d.loc['total_cost', 'mean_diff']:,.0f} CLP")

    (config.LOGS / "stage3_simulation.log").write_text("\n".join(lines), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
