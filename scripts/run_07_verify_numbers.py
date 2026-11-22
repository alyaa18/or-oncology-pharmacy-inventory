"""STAGE 7 - number audit: recompute every KPI table from raw arrays and diff.

PURPOSE : Guard against silent formula / pipeline drift (e.g. wrong denominators).
          Recomputes headline, paired, subset, convergence and sustainability
          tables from the per-replication arrays persisted in the .npz files,
          re-derives stockout exposure from stockout_days_item, and compares
          everything against the CSV files in results/tables.
INPUTS  : results/run_03_results.npz, results/run_04_results.npz,
          results/tables/*.csv.
OUTPUTS : console report + results/logs/stage7_verify_numbers.log; exit code 0
          iff zero mismatches.
DEPENDS ON : orinv.config, orinv.kpis, numpy, pandas.
USED BY : docs/08_owner_checklist.md item B14.

Usage
-----
    python scripts/run_07_verify_numbers.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from orinv import config, kpis  # noqa: E402
from run_03_simulate import priority_mask  # noqa: E402

RTOL, ATOL = 1e-9, 1e-9
EXPECTED_REPS = config.R_REPLICATIONS


def load_npz_as_results(path: Path) -> dict[str, dict[str, np.ndarray]]:
    """Convert {scenario}__{kpi} keys back into {scenario: {kpi: array}}."""
    z = np.load(path)
    out: dict[str, dict[str, np.ndarray]] = {}
    for key in z.files:
        if "__" not in key or key in ("priority_mask", "item_codes"):
            continue
        scenario, kpi = key.split("__", 1)
        out.setdefault(scenario, {})[kpi] = z[key]
    return out


def compare_frames(name: str, recomputed: pd.DataFrame, stored: pd.DataFrame,
                   mismatches: list[str], cols: list[str]) -> None:
    """Compare selected numeric columns of two frames row-by-row (same sort order)."""
    if len(recomputed) != len(stored):
        mismatches.append(f"{name}: row count {len(recomputed)} != {len(stored)}")
        return
    for col in cols:
        if col not in stored.columns:
            mismatches.append(f"{name}: column '{col}' missing in stored CSV")
            continue
        a = recomputed[col].to_numpy(dtype=float)
        b = stored[col].to_numpy(dtype=float)
        if not np.allclose(a, b, rtol=RTOL, atol=ATOL, equal_nan=True):
            bad = int((~np.isclose(a, b, rtol=RTOL, atol=ATOL, equal_nan=True)).sum())
            mismatches.append(f"{name}: column '{col}' differs in {bad}/{len(a)} rows")


def verify_run(npz_path: Path, tables: dict[str, str], results: dict,
               mismatch_list: list[str], log) -> None:
    """All checks for one stage's artefacts."""
    scenarios = sorted(results)
    log(f"  scenarios: {', '.join(scenarios)}")
    raw = np.load(npz_path, allow_pickle=True)

    # ---- 1. replication count ----
    for scen in scenarios:
        n = len(results[scen]["stockout_exposure"])
        if n != EXPECTED_REPS:
            mismatch_list.append(f"{npz_path.name}: {scen} has {n} replications, expected {EXPECTED_REPS}")

    # ---- 2. stockout exposure identity (bug fixed: divide by evaluation days only) ----
    for scen in scenarios:
        days = results[scen]["stockout_days_item"]
        n_items = days.shape[1]
        expected = days.sum(axis=1) / (n_items * config.EVAL_DAYS)
        if not np.allclose(expected, results[scen]["stockout_exposure"], rtol=RTOL, atol=ATOL):
            mismatch_list.append(
                f"{npz_path.name}: {scen} stockout_exposure != stockout_days_item / "
                f"(n_items * EVAL_DAYS={config.EVAL_DAYS}); denominator bug present?")
        if days.max() > config.EVAL_DAYS:
            mismatch_list.append(f"{npz_path.name}: {scen} stockout days per item exceed evaluation window")

    # ---- 3. headline KPI table ----
    stored = pd.read_csv(config.TABLES / tables["kpis"])
    recomputed = kpis.summarise(results)
    compare_frames(tables["kpis"], recomputed, stored, mismatch_list,
                   ["mean", "se", "ci_low", "ci_high"])

    # ---- 4. paired-difference table vs S2 ----
    stored = pd.read_csv(config.TABLES / tables["paired"])
    recomputed = kpis.paired_differences(results, "S2")
    compare_frames(tables["paired"], recomputed, stored, mismatch_list,
                   ["mean_diff", "se", "ci_low", "ci_high"])

    # ---- 5. subset KPI table ----
    if "subset" in tables:
        mask = raw["priority_mask"].astype(bool) if "priority_mask" in raw else None
        if mask is None:
            items = pd.read_csv(config.DATA_PROCESSED / "items_enriched.csv", dtype={"code": str})
            mask = priority_mask(items)
        stored = pd.read_csv(config.TABLES / tables["subset"])
        recomputed = kpis.subset_kpis(results, mask)
        compare_frames(tables["subset"], recomputed, stored, mismatch_list,
                       ["mean", "se", "ci_low", "ci_high"])

    # ---- 6. sustainability table ----
    stored = pd.read_csv(config.TABLES / tables["sustainability"])
    recomputed = kpis.sustainability(results, reference="S0")
    compare_frames(tables["sustainability"], recomputed, stored, mismatch_list,
                   ["mean", "se", "ci_low", "ci_high"])


def main(argv: list[str] | None = None) -> int:
    lines: list[str] = []

    def log(msg: str = "") -> None:
        print(msg)
        lines.append(msg)

    mismatches: list[str] = []
    log("=" * 78)
    log("STAGE 7 - NUMBER AUDIT: npz arrays vs results/tables CSVs")
    log("=" * 78)
    log(f"expected replications={EXPECTED_REPS}  eval_days={config.EVAL_DAYS}  "
        f"warmup={config.WARMUP_DAYS}  config_hash={config.config_hash()}")

    run3 = load_npz_as_results(config.RESULTS / "run_03_results.npz")
    log("")
    log(f"[1/3] results/run_03_results.npz (S0/S1/S2, paper scenarios)")
    verify_run(config.RESULTS / "run_03_results.npz",
               {"kpis": "scenario_kpis.csv", "paired": "scenario_paired_vs_S2.csv",
                "subset": "scenario_subset_kpis.csv",
                "sustainability": "scenario_sustainability.csv"},
               run3, mismatches, log)

    log("")
    log("[2/3] results/run_04_results.npz (S0/S2/S3/S4/S5, optimisation)")
    run4 = load_npz_as_results(config.RESULTS / "run_04_results.npz")
    verify_run(config.RESULTS / "run_04_results.npz",
               {"kpis": "scenario_kpis_opt.csv", "paired": "scenario_paired_vs_S2_opt.csv",
                "subset": "scenario_subset_kpis_opt.csv",
                "sustainability": "scenario_sustainability_opt.csv"},
               run4, mismatches, log)

    # ---- convergence table (run_03 only, S2 stockout exposure) ----
    log("")
    log("[3/3] convergence curve (S2 stockout_exposure)")
    stored = pd.read_csv(config.TABLES / "scenario_convergence_stockout.csv")
    recomputed = kpis.convergence_curve(run3, "S2", "stockout_exposure")
    compare_frames("scenario_convergence_stockout.csv", recomputed, stored,
                   mismatches, ["mean", "ci_half_width", "ci_low", "ci_high"])

    # ---- cross-file consistency ----
    log("")
    log("Cross-file consistency")
    codes3 = np.load(config.RESULTS / "run_03_results.npz", allow_pickle=True)["item_codes"]
    codes4 = np.load(config.RESULTS / "run_04_results.npz", allow_pickle=True)["item_codes"]
    if not np.array_equal(codes3, codes4):
        mismatches.append("item_codes differ between run_03 and run_04 npz")
    log(f"  item codes identical across npz files: {np.array_equal(codes3, codes4)} ({len(codes3)} items)")
    for scen in sorted(set(run3) & set(run4)):
        a, b = run3[scen]["stockout_exposure"], run4[scen]["stockout_exposure"]
        same = np.array_equal(a, b)  # same CRN seed -> must be bit-identical
        log(f"  CRN {scen}: identical exposure arrays across run_03/run_04: {same}")
        if not same:
            mismatches.append(f"{scen}: run_03 and run_04 exposure arrays differ (CRN broken?)")

    # ---- verdict ----
    log("")
    log("=" * 78)
    if mismatches:
        log(f"FAILED - {len(mismatches)} mismatch(es):")
        for m in mismatches:
            log(f"  - {m}")
        verdict = 1
    else:
        log("PASSED - zero mismatches; every table matches the raw arrays and the")
        log(f"stockout exposure uses the evaluation-days denominator ({config.EVAL_DAYS}d).")
        verdict = 0
    log("=" * 78)

    (config.LOGS / "stage7_verify_numbers.log").write_text("\n".join(lines), encoding="utf-8")
    log("results/logs/stage7_verify_numbers.log written")
    return verdict


if __name__ == "__main__":
    raise SystemExit(main())
