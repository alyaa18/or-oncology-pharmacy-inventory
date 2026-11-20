"""STAGE 4 - our modification: MILP allocation (S3), goal programming (S4), S5.

PURPOSE : Solve the service-factor allocation models and evaluate them in the
          same simulator with the same common random numbers as S0/S1/S2.
INPUTS  : data/processed/items_enriched.csv, lead_times_by_item.json, costs.json,
          results/run_03_results.npz.
OUTPUTS : results/tables/allocation.csv, results/tables/scenario_kpis_opt.csv,
          results/tables/stress_*.csv, results/tables/sensitivity_*.csv,
          results/run_04_results.npz, results/logs/stage4_optimize.log.
DEPENDS ON : orinv.optimization, orinv.goal_programming, orinv.scenarios,
             orinv.simulation, orinv.kpis, orinv.config.
USED BY : scripts/run_all.py, scripts/run_05_compare_export.py.
OWNER   : A

    python scripts/run_04_optimize.py [--reps 1000] [--quick]
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


# TODO 1: load items_enriched.csv, lead_times_by_item.json and costs.json (reuse run_03 helpers).
# TODO 2: build inputs (optimization.build_inputs) and solve S3 with the S2 safety-stock budget.
# TODO 3: solve S5 (lt_aware=True) and S4 (goal_programming.solve_gp, W1_balanced).
# TODO 4: write results/tables/allocation.csv: drug, abc, lri, z_S2, z_S3, z_S4, z_S5.
# TODO 5: simulate S3/S4/S5 alongside S0/S2 with identical CRN (scenarios.build_scenarios).
# TODO 6: write KPI tables with 95% CIs and paired differences vs S2 (kpis module).
# TODO 7: run stress and sensitivity variants (scenarios.run_stress / run_sensitivity).
# TODO 8: save per-replication arrays to results/run_04_results.npz.
# TODO 9: append a row to docs/06_experiment_log.md (date, config_hash, seed, reps, runtime).
# TODO 10: print solver status for every solve and assert all are Optimal.


def main(argv: list[str] | None = None) -> int:
    """Entry point: solve the models, simulate them, and write every Stage-4 artefact."""
    raise NotImplementedError


if __name__ == "__main__":
    raise SystemExit(main())
