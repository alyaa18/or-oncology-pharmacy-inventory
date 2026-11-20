"""PURPOSE : All figures for the paper and the Excel workbook.
INPUTS  : results/tables/*.csv and results/run_0*_results.npz.
OUTPUTS : PNG files in results/figures/ (titles, axis labels and units on every figure).
DEPENDS ON : matplotlib, pandas, numpy.
USED BY : scripts/run_05_compare_export.py, paper/build_paper.py.
OWNER   : B
"""

from __future__ import annotations

from . import config

# TODO 1: ABC-XYZ heatmap (9 cells, item counts) from validation_segments.csv.
# TODO 2: LRI histogram with the 0.40 / 0.70 tier lines from items_enriched.csv.
# TODO 3: KPI bar chart per scenario with 95% CI error bars from scenario_kpis.csv.
# TODO 4: stockout-exposure boxplot by scenario from run_03_results.npz.
# TODO 5: cost vs fill-rate scatter, one point per scenario, annotated.
# TODO 6: convergence plot (running CI half-width vs replications).
# TODO 7: S2 vs MILP z allocation chart from allocation.csv.
# TODO 8: stress-test chart from stress_*.csv.
# TODO 9: save every figure to config.FIGURES; never overwrite an existing file silently.
# TODO 10: use a fixed matplotlib style and dpi so figures are reproducible.


def plot_abc_xyz_heatmap(segments) -> None:
    """Heatmap of item counts per ABC-XYZ segment."""
    raise NotImplementedError


def plot_lri_histogram(items) -> None:
    """LRI distribution with tier thresholds."""
    raise NotImplementedError


def plot_kpi_bars(kpi_table) -> None:
    """Grouped KPI bars with 95% confidence intervals."""
    raise NotImplementedError


def plot_stockout_boxplot(results) -> None:
    """Stockout exposure per scenario as Box and whiskers."""
    raise NotImplementedError


def plot_cost_fill_scatter(kpi_table) -> None:
    """Total cost against fill rate, one point per scenario."""
    raise NotImplementedError


def plot_allocation(allocation) -> None:
    """Paper z allocation versus MILP z allocation per drug."""
    raise NotImplementedError
