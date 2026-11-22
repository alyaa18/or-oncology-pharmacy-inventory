"""STAGE 5 - comparison tables, figures and the Excel workbook.

PURPOSE : Build every comparison table, then call the plotting and Excel modules.
INPUTS  : results/run_03_results.npz, results/run_04_results.npz, results/tables/*.csv.
OUTPUTS : results/tables/comparison_*.csv, results/figures/*.png,
          excel/OR_Results_Workbook.xlsx, results/logs/stage5_export.log.
DEPENDS ON : orinv.kpis, orinv.plotting, orinv.excel_export, orinv.config.
USED BY : scripts/run_all.py.
OWNER   : B

    python scripts/run_05_compare_export.py [--baseline-only]

By default the script FAILS if Stage 4 (optimiser) outputs are missing, so a partial workbook is
never produced by accident. `--baseline-only` builds everything that exists without them and says
so in the log and in the workbook README.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from orinv import config, excel_export, kpis, plotting  # noqa: E402

REQUIRED_TABLES = ("scenario_kpis.csv", "validation_segments.csv", "scenario_convergence_fill_rate.csv")
STAGE4_FILES = ("run_04_results.npz", "allocation.csv", "scenario_kpis_opt.csv")


def load_npz(path: Path) -> dict:
    z = np.load(path, allow_pickle=True)
    out: dict = {}
    for key in z.files:
        if "__" in key:
            scen, k = key.split("__", 1)
            out.setdefault(scen, {})[k] = z[key]
    return out


def fill_by_segment(results: dict, segments: np.ndarray) -> pd.DataFrame:
    """Portfolio fill rate (%) per ABC-XYZ segment and scenario (units-weighted over replications)."""
    order = [s for s in plotting.SEGMENT_ORDER if s in set(segments)]
    rows = []
    for seg in order:
        mask = segments == seg
        row = {"segment": seg, "n_items": int(mask.sum())}
        for scen, arr in results.items():
            unmet, dem = arr["unmet_item"][:, mask].sum(), arr["demand_item"][:, mask].sum()
            row[scen] = 100.0 * (1.0 - unmet / max(dem, 1e-12))
        rows.append(row)
    return pd.DataFrame(rows)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline-only", action="store_true",
                    help="allow missing Stage-4 (S3-S5) outputs; the log and workbook say so")
    args = ap.parse_args(argv)

    log: list[str] = []

    def say(msg: str = "") -> None:
        print(msg)
        log.append(msg)

    say("=" * 78)
    say("STAGE 5 - COMPARISON TABLES, FIGURES, EXCEL WORKBOOK")
    say("=" * 78)

    # TODO 10: fail loudly on missing inputs
    missing = [t for t in REQUIRED_TABLES if not (config.TABLES / t).exists()]
    if not (config.RESULTS / "run_03_results.npz").exists():
        missing.append("results/run_03_results.npz")
    if missing:
        say(f"ERROR: missing inputs: {missing}. Run scripts/run_01..run_03 first.")
        return 1
    stage4_missing = [f for f in STAGE4_FILES
                      if not ((config.RESULTS / f).exists() or (config.TABLES / f).exists())]
    if stage4_missing and not args.baseline_only:
        say(f"ERROR: Stage 4 outputs missing: {stage4_missing}. Run scripts/run_04_optimize.py, "
            "or pass --baseline-only to build the baseline artefacts.")
        return 1
    baseline_only = bool(stage4_missing)
    if baseline_only:
        say(f"NOTE: BASELINE ONLY (missing {stage4_missing}); S3-S5 will not appear.")

    # ---- TODO 1: results (S0-S2 plus S3-S5 if present) ----
    results = load_npz(config.RESULTS / "run_03_results.npz")
    items = pd.read_csv(config.DATA_PROCESSED / "items_enriched.csv", dtype={"code": str})
    codes = np.load(config.RESULTS / "run_03_results.npz", allow_pickle=True)["item_codes"].astype(str)
    assert list(items["code"]) == list(codes), "item order differs between items_enriched.csv and the simulation"
    mask = np.load(config.RESULTS / "run_03_results.npz", allow_pickle=True)["priority_mask"]
    p4 = config.RESULTS / "run_04_results.npz"
    if p4.exists():
        for scen, arr in load_npz(p4).items():
            if scen in results:                      # S0/S2 are re-simulated in run_04: they must be identical (CRN)
                for k in ("fill_rate", "urgent_orders", "total_cost"):
                    assert np.allclose(results[scen][k], arr[k]), f"{scen}/{k} differs between run_03 and run_04"
            else:
                results[scen] = arr
        results = {s: results[s] for s in sorted(results)}
    scenarios = list(results)
    say(f"Scenarios in comparison: {scenarios}")

    # ---- TODO 2-4: comparison tables ----
    summary = kpis.summarise(results)
    summary.to_csv(config.TABLES / "comparison_kpis.csv", index=False)
    wide = summary.pivot(index="kpi", columns="scenario", values="mean").loc[list(kpis.KPI_LABELS)]
    wide.insert(0, "label", [kpis.KPI_LABELS[k][0] for k in wide.index])
    wide.to_csv(config.TABLES / "comparison_kpis_wide.csv")
    kpis.paired_differences(results, "S2").to_csv(config.TABLES / "comparison_paired_vs_S2.csv", index=False)
    kpis.paired_differences(results, "S0").to_csv(config.TABLES / "comparison_paired_vs_S0.csv", index=False)
    kpis.subset_kpis(results, mask).to_csv(config.TABLES / "comparison_subset.csv", index=False)
    sust = kpis.sustainability(results, reference="S0")
    sust.to_csv(config.TABLES / "comparison_sustainability.csv", index=False)
    seg_fill = fill_by_segment(results, items["abc_xyz"].to_numpy())
    seg_fill.to_csv(config.TABLES / "comparison_fill_by_segment.csv", index=False)
    say("Tables: comparison_kpis_wide, comparison_paired_vs_S0/S2, comparison_subset, "
        "comparison_sustainability, comparison_fill_by_segment")

    # ---- TODO 5: allocation table (A's output) ----
    alloc_path = config.TABLES / "allocation.csv"
    if alloc_path.exists():
        alloc = pd.read_csv(alloc_path)
        alloc.to_csv(config.TABLES / "comparison_allocation.csv", index=False)
        say("Table: comparison_allocation (copied from allocation.csv)")

    # ---- TODO 6: stress / sensitivity tables ----
    for path in sorted(config.TABLES.glob("stress*.csv")) + sorted(config.TABLES.glob("sensitivity*.csv")):
        say(f"Found Stage-4 table: {path.name}")

    # ---- TODO 7: figures ----
    plotting.make_baseline_figures()
    plotting.plot_segment_fill_heatmap(seg_fill)
    stress_files = sorted(config.TABLES.glob("stress*.csv"))     # stress_tests.csv
    if stress_files:
        stress = pd.concat([pd.read_csv(f) for f in stress_files], ignore_index=True)
        stress = stress.drop_duplicates(["scenario", "variant", "kpi"])
        for kpi in ("fill_rate", "urgent_orders"):
            plotting.plot_stress(stress, kpi, name=f"fig_stress_{kpi}")
    sens_files = sorted(config.TABLES.glob("sensitivity*.csv"))
    if sens_files:
        sens = pd.concat([pd.read_csv(f) for f in sens_files], ignore_index=True)
        sens = sens.drop_duplicates(["scenario", "variant", "kpi"])
        plotting.plot_sensitivity_lines(sens, "K", "multiplier", "total_cost",
                                        "Ordering cost K (multiple of base)", "fig_sens_K_total_cost", logx=True)
        plotting.plot_sensitivity_lines(sens, "K", "multiplier", "fill_rate",
                                        "Ordering cost K (multiple of base)", "fig_sens_K_fill_rate", logx=True)
        plotting.plot_sensitivity_lines(sens, "urgent_lt", "urgent_lt_days", "urgent_orders",
                                        "Urgent-order lead time (days)", "fig_sens_urgent_orders")
    if alloc_path.exists():
        plotting.plot_allocation(pd.read_csv(alloc_path))
        plotting.plot_allocation_by_group(pd.read_csv(alloc_path))

    # ---- TODO 8: workbook ----
    notes = excel_export.build_workbook(baseline_only=baseline_only)
    say(f"Workbook: {config.EXCEL_DIR / 'OR_Results_Workbook.xlsx'}")
    for n in notes:
        say(f"  note: {n}")

    # ---- TODO 9: log ----
    figs = sorted(p.name for p in config.FIGURES.glob("*.png"))
    say(f"Figures written ({len(figs)}): {', '.join(figs)}")
    (config.LOGS / "stage5_export.log").write_text("\n".join(log), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
