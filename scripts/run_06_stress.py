"""STAGE 4b - stress tests and sensitivities for every scenario that exists.

PURPOSE : Run orinv.stress_sensitivity on S0-S5. If Stage 4 has not been run (no allocation.csv),
          it falls back to the baseline scenarios S0-S2 and says so. The K sensitivity re-solves the
          MILP / goal programme for every K (orinv.stress_sensitivity.optimised_spec_builder).
INPUTS  : data/processed/items_enriched.csv, items.csv, lead_times_by_item.json, costs.json.
OUTPUTS : results/tables/stress_tests.csv, results/tables/sensitivity.csv,
          results/logs/stage4b_stress.log
DEPENDS ON : orinv.stress_sensitivity, orinv.simulation.
OWNER   : B

    python scripts/run_06_stress.py [--reps 1000] [--quick]

--quick uses 15 replications: the stress/sensitivity tables keep their full
structure (the paper reads them) but with wide CIs. Final numbers: full run.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd  # noqa: E402

from orinv import config, stress_sensitivity as ss  # noqa: E402
from run_03_simulate import load_inputs  # noqa: E402  (reuse A's loader: no duplicate logic)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=config.R_REPLICATIONS)
    ap.add_argument("--quick", action="store_true", help="small run for smoke tests")
    args = ap.parse_args(argv)
    n_rep = 15 if args.quick else args.reps   # quick: fewer reps, same table structure

    items, monthly, lt_samples, costs = load_inputs()
    on_hand = items["stock_jun2025"].to_numpy(dtype=float)
    K, h = costs["K"], costs["h"]
    optimised = (config.TABLES / "allocation.csv").exists()
    if optimised:
        builder = ss.optimised_spec_builder
        specs = builder(items)
        print("Scenarios: S0-S5 (Stage 4 found; the optimiser is re-solved for each K)")
    else:
        builder = ss.baseline_spec_builder
        specs = builder(items)
        print("WARNING: allocation.csv not found - baseline scenarios S0-S2 only")

    t0 = time.time()
    print(f"Stress tests on {[s.name for s in specs if s.name in ss.STRESS_SCENARIOS]} ({n_rep} reps)")
    stress = ss.run_stress(specs, monthly, lt_samples, on_hand, h, K, n_rep=n_rep)
    stress.to_csv(config.TABLES / "stress_tests.csv", index=False)

    print("Sensitivities: urgent lead time, K multipliers, CO2/waste factors")
    sens = ss.run_sensitivity(specs, monthly, lt_samples, on_hand, h, K, items=items,
                              spec_builder=builder,
                              n_rep=n_rep)
    sens.to_csv(config.TABLES / "sensitivity.csv", index=False)

    # short console report: fill rate and urgent orders per variant
    for title, table in (("STRESS", stress), ("SENSITIVITY", sens)):
        sub = table[table["kpi"].isin(["fill_rate", "urgent_orders", "total_cost"])]
        print(f"\n--- {title} (mean) ---")
        print(sub.pivot_table(index=["group", "variant", "kpi"], columns="scenario",
                              values="mean").round(2).to_string())
    log = f"reps={n_rep} runtime={time.time() - t0:.1f}s config_hash={config.config_hash()}"
    print("\n" + log)
    (config.LOGS / "stage4b_stress.log").write_text(log + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
