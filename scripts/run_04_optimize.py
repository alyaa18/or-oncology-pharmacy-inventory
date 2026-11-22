"""STAGE 4 - our modification: MILP allocation (S3), goal programming (S4), S5.

PURPOSE : Solve the service-factor allocation models and evaluate them in the
          same simulator with the same common random numbers as S0/S1/S2.
INPUTS  : data/processed/items_enriched.csv, lead_times_by_item.json, costs.json.
OUTPUTS : results/tables/allocation.csv, results/tables/scenario_kpis_opt.csv,
          results/tables/scenario_paired_vs_S2_opt.csv,
          results/tables/scenario_subset_kpis_opt.csv,
          results/tables/scenario_sustainability_opt.csv,
          results/run_04_results.npz, results/logs/stage4_optimize.log, and one
          row appended to docs/06_experiment_log.md (full runs only).
          Stress / sensitivity tables are produced in Stage 5 by
          src/orinv/stress_sensitivity.py (owner B) and intentionally not here.
DEPENDS ON : orinv.optimization, orinv.goal_programming, orinv.scenarios,
             orinv.simulation, orinv.kpis, orinv.config, scripts/run_03_simulate.
USED BY : scripts/run_all.py, scripts/run_05_compare_export.py.
OWNER   : A

    python scripts/run_04_optimize.py [--reps 1000] [--quick]
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from orinv import config, kpis, scenarios, simulation  # noqa: E402
from run_03_simulate import load_inputs, priority_mask  # noqa: E402

SCENARIO_LABELS = {
    "S0": "Baseline (institutional s, fill to max)",
    "S2": "Risk-informed (LRI service factors + EOQ)",
    "S3": "MILP allocation (budget-neutral, paper sigma)",
    "S4": "Goal programming W1 (lt-aware, lex. tie-break)",
    "S5": "MILP allocation (lead-time-aware sigma)",
}


def _append_experiment_log(n_rep: int, runtime_s: float) -> None:
    """Append one row per optimisation run to docs/06_experiment_log.md."""
    path = config.DOCS / "06_experiment_log.md"
    lines = path.read_text(encoding="utf-8").splitlines()
    row = (f"| {time.strftime('%Y-%m-%d')} | 4 - optimisation S3/S4/S5 | {config.config_hash()} "
           f"| {config.SEED} | {n_rep} | {runtime_s:.1f} s | `results/run_04_results.npz`, "
           f"`results/tables/allocation.csv`, `results/tables/scenario_*_opt.csv` |")
    insert_at = None
    for i, line in enumerate(lines):
        if "| 3 - scenarios" in line and line.startswith("|"):
            insert_at = i + 1
        elif line.startswith("Machine:") and insert_at is None:
            insert_at = i
    if insert_at is None:
        insert_at = len(lines)
    lines.insert(insert_at, row)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    """Entry point: solve the models, simulate them, and write every Stage-4 artefact."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=config.R_REPLICATIONS)
    ap.add_argument("--quick", action="store_true", help="small run for smoke tests")
    args = ap.parse_args(argv)
    n_rep = 60 if args.quick else args.reps

    lines: list[str] = []

    def log(msg: str = "") -> None:
        print(msg)
        lines.append(msg)

    log("=" * 78)
    log("STAGE 4 - OPTIMISATION: S3 (MILP), S4 (GOAL PROGRAMMING), S5 (LT-AWARE MILP)")
    log("=" * 78)
    log(f"items=90  replications={n_rep}  warm-up={config.WARMUP_DAYS}d  "
        f"evaluation={config.EVAL_DAYS}d  seed={config.SEED}  config_hash={config.config_hash()}")

    # ---- 1. inputs + solves (S3, S4 W1, S4 W2 sensitivity, S5) ----
    items, monthly, lt_samples, costs = load_inputs()
    out = scenarios.build_scenarios(items, costs=costs, n_rep=n_rep)
    solves = out["info"]["solves"]
    log(f"budget (paper sigma)   = {out['info']['budget_paper']:,.0f} CLP")
    log(f"budget (lt-aware)      = {out['info']['budget_lt_aware']:,.0f} CLP")
    log("Solver results:")
    for name, res in solves.items():
        if "d1_minus" in res:
            log(f"  {name:18s} status={res['status']}  deviations="
                f"({res['d1_minus']:.3g}, {res['d2_minus']:.3g}, {res['d3_plus']:.3g})  "
                f"weighted_shortage={res['weighted_shortage']:.4f}")
        else:
            log(f"  {name:18s} status={res['status']}  objective={res['objective']:.4f}  "
                f"objective_S2={res['objective_s2']:.4f}")
    assert all(r["status"] == "Optimal" for r in solves.values()), "every solve must be Optimal"
    w1, w2 = solves["S4"], solves["S4_W2_sensitivity"]
    log(f"  W2 sensitivity allocation identical to W1: {np.array_equal(w1['z'], w2['z'])} "
        "(fill-rate goals are non-binding, so the lexicographic tie-break decides)")

    # ---- 2. allocation table ----
    alloc = out["allocation"]
    alloc.to_csv(config.TABLES / "allocation.csv", index=False)
    log("")
    log(f"results/tables/allocation.csv written ({len(alloc)} items)")
    for col in ("z_S2", "z_S3", "z_S4", "z_S5"):
        counts = alloc[col].value_counts().sort_index()
        log(f"  {col}: " + ", ".join(f"{z:g} x{n}" for z, n in counts.items()))

    # ---- 3. simulation with the SAME common random numbers as S0/S1/S2 ----
    log("")
    log(f"Simulating S0/S2/S3/S4/S5 on identical random streams (seed={config.SEED}) ...")
    t0 = time.time()
    results = simulation.simulate_policies(
        out["specs"], monthly, lt_samples,
        initial_on_hand=items["stock_jun2025"].to_numpy(dtype=float),
        holding_cost=costs["h"], order_cost=costs["K"],
        n_rep=n_rep,
    )
    elapsed = time.time() - t0
    log(f"Simulation wall time: {elapsed:.1f} s")

    # ---- 4. KPI tables ----
    summary = kpis.summarise(results)
    summary.insert(0, "label_scenario", summary["scenario"].map(SCENARIO_LABELS))
    summary.to_csv(config.TABLES / "scenario_kpis_opt.csv", index=False)

    paired = kpis.paired_differences(results, "S2")
    paired.to_csv(config.TABLES / "scenario_paired_vs_S2_opt.csv", index=False)

    subset = kpis.subset_kpis(results, priority_mask(items))
    subset.to_csv(config.TABLES / "scenario_subset_kpis_opt.csv", index=False)

    sust = kpis.sustainability(results, reference="S0")
    sust.to_csv(config.TABLES / "scenario_sustainability_opt.csv", index=False)

    # ---- 5. per-replication arrays ----
    np.savez_compressed(
        config.RESULTS / "run_04_results.npz",
        **{f"{scen}__{k}": v for scen, arrs in results.items() for k, v in arrs.items()},
        item_codes=items["code"].to_numpy(),
    )

    # ---- 6. console report ----
    log("")
    log("--- Headline KPIs (mean) ---")
    pivot = summary.pivot(index="kpi", columns="scenario", values="mean").loc[list(kpis.KPI_LABELS)]
    log(pivot.round(3).to_string())
    log("")
    log("--- Paired differences vs S2 (CRN) ---")
    for scen in ("S3", "S4", "S5"):
        d = paired[paired["scenario"] == scen].set_index("kpi")
        log(f"  {scen}:")
        for kpi in ("stockout_exposure", "fill_rate", "urgent_orders", "unmet_units", "total_cost"):
            r = d.loc[kpi]
            log(f"    {kpi:<18} diff={r['mean_diff']:>12.3f} CI=[{r['ci_low']:.3f}, {r['ci_high']:.3f}] "
                f"significant={r['significant']}")
    log("")
    log("--- Paper-direction checks vs S2 ---")
    for scen in ("S3", "S4", "S5"):
        d = paired[paired["scenario"] == scen].set_index("kpi")
        checks = {
            "stockouts lower": d.loc["stockout_exposure", "mean_diff"] < 0,
            "fill rate higher": d.loc["fill_rate", "mean_diff"] > 0,
            "unmet units lower": d.loc["unmet_units", "mean_diff"] < 0,
        }
        verdict = "YES" if all(checks.values()) else "NO"
        log(f"  {scen}: {verdict}  (" + ", ".join(f"{k}={v}" for k, v in checks.items()) + ")")
    log("")
    log("Stress and sensitivity variants are produced in Stage 5 by orinv.stress_sensitivity")
    log("(owner B) and are intentionally not run here - see docs/08_owner_checklist.md B1.")

    # ---- 7. artefacts ----
    (config.LOGS / "stage4_optimize.log").write_text("\n".join(lines), encoding="utf-8")
    if not args.quick:
        _append_experiment_log(n_rep, elapsed)
        log("")
        log("docs/06_experiment_log.md: stage-4 row appended.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
