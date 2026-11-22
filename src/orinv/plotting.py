"""PURPOSE : All figures for the paper and the Excel workbook.
INPUTS  : results/tables/*.csv and results/run_0*_results.npz.
OUTPUTS : PNG files in results/figures/ (titles, axis labels and units on every figure).
DEPENDS ON : matplotlib, pandas, numpy.
USED BY : scripts/run_05_compare_export.py, paper/build_paper.py.
OWNER   : B
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")  # write files only, no window
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from . import config

DPI = 300
COLORS = {"S0": "#c0504d", "S1": "#4f81bd", "S2": "#2e8b57",
          "S3": "#8064a2", "S4": "#f79646", "S5": "#4bacc6"}

# fixed look so every figure is reproducible (TODO 10)
plt.rcParams.update({"figure.dpi": 100, "savefig.dpi": DPI, "font.size": 10,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": 0.3})

SEGMENT_ORDER = ["AX", "AY", "AZ", "BX", "BY", "BZ", "CX", "CY", "CZ"]


def _save(fig, name: str) -> None:
    """Save to results/figures. Say so if a file is replaced (TODO 9)."""
    path = config.FIGURES / f"{name}.png"
    if path.exists():
        print(f"[plotting] replacing existing figure {path.name}")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    print(f"[plotting] wrote {path}")


def _color(s: str) -> str:
    return COLORS.get(s, "grey")


# --------------------------------------------------------------------------
# TODO 1: ABC-XYZ heatmap (item counts)
# --------------------------------------------------------------------------
def plot_abc_xyz_heatmap(segments: pd.DataFrame, name: str = "fig_abc_xyz_heatmap") -> None:
    """Heatmap of item counts per ABC-XYZ segment.
    `segments` = validation_segments.csv (columns: segment, n_calc)."""
    counts = segments.set_index("segment")["n_calc"].reindex(SEGMENT_ORDER).fillna(0)
    grid = counts.to_numpy().reshape(3, 3)          # rows A,B,C; columns X,Y,Z
    fig, ax = plt.subplots(figsize=(5, 4))
    im = ax.imshow(grid, cmap="Blues")
    ax.grid(False)
    ax.set_xticks(range(3), ["X (stable)", "Y (variable)", "Z (erratic)"])
    ax.set_yticks(range(3), ["A (high value)", "B (medium)", "C (low value)"])
    for i in range(3):
        for j in range(3):
            v = int(grid[i, j])
            ax.text(j, i, str(v), ha="center", va="center",
                    color="white" if v > grid.max() / 2 else "black", fontsize=14)
    fig.colorbar(im, label="Number of drugs")
    ax.set_title("ABC-XYZ segmentation of the 90 modelled drugs")
    _save(fig, name)


# --------------------------------------------------------------------------
# TODO 2: LRI histogram
# --------------------------------------------------------------------------
def plot_lri_histogram(items: pd.DataFrame, name: str = "fig_lri_histogram") -> None:
    """LRI distribution with the 0.40 / 0.70 tier thresholds.
    `items` = items_enriched.csv (column: lri)."""
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.hist(items["lri"].astype(float), bins=20, color="#4f81bd", edgecolor="white")
    for x, lab in [(config.LRI_MEDIUM, "Medium starts (0.40)"), (config.LRI_HIGH, "High starts (0.70)")]:
        ax.axvline(x, color="black", linestyle="--")
        ax.text(x, ax.get_ylim()[1] * 0.95, " " + lab, rotation=90, va="top", ha="left", fontsize=8)
    ax.set_xlabel("Logistic Risk Index (0 = low risk, 1 = high risk)")
    ax.set_ylabel("Number of drugs")
    ax.set_title("Distribution of the Logistic Risk Index")
    _save(fig, name)


# --------------------------------------------------------------------------
# TODO 3: KPI bars with 95% CI
# --------------------------------------------------------------------------
KPI_PANELS = ["fill_rate", "stockout_exposure", "urgent_orders", "total_cost"]


def plot_kpi_bars(kpi_table: pd.DataFrame, name: str = "fig_kpi_bars") -> None:
    """One small bar chart per KPI, one bar per scenario, 95% CI whiskers.
    `kpi_table` = scenario_kpis.csv."""
    fig, axes = plt.subplots(1, len(KPI_PANELS), figsize=(14, 3.8))
    for ax, kpi in zip(axes, KPI_PANELS):
        d = kpi_table[kpi_table["kpi"] == kpi].reset_index(drop=True)
        err = [d["mean"] - d["ci_low"], d["ci_high"] - d["mean"]]
        ax.bar(d["scenario"], d["mean"], yerr=err, capsize=4, color=[_color(s) for s in d["scenario"]])
        ax.set_title(d["label"].iloc[0], fontsize=9)
        if kpi == "fill_rate":   # differences are small, zoom in (say so in the caption)
            ax.set_ylim(d["ci_low"].min() - 1.0, 100)
        if kpi == "total_cost":
            ax.ticklabel_format(axis="y", style="sci", scilimits=(6, 6))
    fig.suptitle("Scenario comparison (mean of 1,000 simulated years, 95% CI)", y=1.02)
    fig.tight_layout()
    _save(fig, name)


# --------------------------------------------------------------------------
# TODO 4: stockout boxplot
# --------------------------------------------------------------------------
def plot_stockout_boxplot(results: dict, name: str = "fig_stockout_boxplot") -> None:
    """Stockout exposure per scenario across replications.
    `results` = {scenario: {kpi: array}} (see load_results)."""
    scen = list(results)
    data = [np.asarray(results[s]["stockout_exposure"]) * 100 for s in scen]
    fig, ax = plt.subplots(figsize=(5.5, 4))
    bp = ax.boxplot(data, tick_labels=scen, patch_artist=True, showfliers=False)
    for patch, s in zip(bp["boxes"], scen):
        patch.set_facecolor(_color(s))
    for med in bp["medians"]:
        med.set_color("black")
    ax.set_ylabel("Stockout exposure (% of item-days)")
    ax.set_title(f"Stockout exposure over {len(data[0])} simulated years")
    _save(fig, name)


# --------------------------------------------------------------------------
# TODO 5: cost vs fill-rate scatter
# --------------------------------------------------------------------------
def plot_cost_fill_scatter(kpi_table: pd.DataFrame, name: str = "fig_cost_fill_scatter") -> None:
    """Total cost against fill rate, one point per scenario, annotated."""
    cost = kpi_table[kpi_table["kpi"] == "total_cost"].set_index("scenario")
    fill = kpi_table[kpi_table["kpi"] == "fill_rate"].set_index("scenario")
    fig, ax = plt.subplots(figsize=(5.5, 4.2))
    for s in cost.index:
        ax.errorbar(fill.loc[s, "mean"], cost.loc[s, "mean"] / 1e6,
                    xerr=[[fill.loc[s, "mean"] - fill.loc[s, "ci_low"]], [fill.loc[s, "ci_high"] - fill.loc[s, "mean"]]],
                    yerr=[[(cost.loc[s, "mean"] - cost.loc[s, "ci_low"]) / 1e6], [(cost.loc[s, "ci_high"] - cost.loc[s, "mean"]) / 1e6]],
                    fmt="o", color=_color(s), markersize=9, capsize=3)
        ax.annotate(s, (fill.loc[s, "mean"], cost.loc[s, "mean"] / 1e6), xytext=(6, 6), textcoords="offset points")
    ax.set_xlabel("Fill rate (%)  (higher is better)")
    ax.set_ylabel("Annual total logistic cost (million CLP)  (lower is better)")
    ax.set_title("Cost versus service level (bottom right is best)")
    _save(fig, name)


# --------------------------------------------------------------------------
# TODO 6: convergence
# --------------------------------------------------------------------------
def plot_convergence(conv: pd.DataFrame, name: str = "fig_convergence",
                     kpi_label: str = "fill rate (%)") -> None:
    """CI half-width against number of replications.
    `conv` = scenario_convergence_fill_rate.csv."""
    fig, ax = plt.subplots(figsize=(5.5, 4))
    ax.plot(conv["n_replications"], conv["ci_half_width"], marker="o", color=_color("S2"))
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Number of replications (log scale)")
    ax.set_ylabel(f"95% CI half-width of {kpi_label}")
    ax.set_title("Convergence of the simulation (scenario S2)")
    _save(fig, name)


# --------------------------------------------------------------------------
# TODO 7: allocation (needs A's allocation.csv)
# --------------------------------------------------------------------------
def plot_allocation(allocation: pd.DataFrame, name: str = "fig_allocation") -> None:
    """Service factor z per drug: paper rule (S2) against the MILP allocations (S3, S5).
    `allocation` = allocation.csv (columns: code, drug_name, abc, lri, lri_tier, z_S2, z_S3, z_S4, z_S5).
    S4 is not drawn separately when its allocation equals S5's (the log says it does)."""
    d = allocation.sort_values(["z_S2", "lri"]).reset_index(drop=True)
    x = np.arange(len(d))
    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.step(x, d["z_S2"], where="mid", color=_color("S2"), lw=2, label="S2 (paper rule)")
    ax.scatter(x, d["z_S3"], s=22, color=_color("S3"), label="S3 (MILP, paper sigma)", zorder=3)
    ax.scatter(x, d["z_S5"] + 0.03, s=22, marker="^", color=_color("S5"),
               label="S5 (MILP, lead-time-aware sigma)", zorder=3)
    if not np.allclose(d["z_S4"], d["z_S5"]):
        ax.scatter(x, d["z_S4"] - 0.03, s=22, marker="s", color=_color("S4"), label="S4 (goal programming)", zorder=3)
    ax.set_xlabel("Drugs (sorted by the paper's service factor, then by risk index)")
    ax.set_ylabel("Service factor z (higher = more safety stock)")
    ax.set_title("Where the optimiser moves safety stock compared with the paper's rule")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=3, fontsize=8, frameon=False)
    _save(fig, name)


def plot_allocation_by_group(allocation: pd.DataFrame, name: str = "fig_allocation_by_abc") -> None:
    """Mean service factor per ABC class for S2, S3, S5: does the optimiser favour cheap or costly drugs?"""
    g = allocation.groupby("abc")[["z_S2", "z_S3", "z_S5"]].mean()
    fig, ax = plt.subplots(figsize=(5.5, 4))
    w = 0.27
    for j, (col, scen) in enumerate((("z_S2", "S2"), ("z_S3", "S3"), ("z_S5", "S5"))):
        ax.bar(np.arange(len(g)) + (j - 1) * w, g[col], width=w, color=_color(scen), label=scen)
    ax.set_xticks(range(len(g)), [f"{a} (n={int((allocation['abc'] == a).sum())})" for a in g.index])
    ax.set_xlabel("ABC class (A = highest annual spending)")
    ax.set_ylabel("Mean service factor z")
    ax.set_title("Mean service factor by ABC class")
    ax.legend()
    _save(fig, name)


# --------------------------------------------------------------------------
# TODO 8: stress (needs your stress_sensitivity.py output)
# --------------------------------------------------------------------------
def plot_stress(stress: pd.DataFrame, kpi: str = "fill_rate", name: str = "fig_stress") -> None:
    """Grouped bars: KPI per scenario under each stress variant.
    ASSUMED tidy columns: scenario, variant, kpi, mean (one row per scenario/variant/kpi)."""
    d = stress[stress["kpi"] == kpi]
    order = [v for v in ("base", "lt_x1.5", "delay_60d") if v in set(d["variant"])]
    p = d.pivot(index="variant", columns="scenario", values="mean").loc[order]
    lo = d.pivot(index="variant", columns="scenario", values="ci_low").loc[order]
    hi = d.pivot(index="variant", columns="scenario", values="ci_high").loc[order]
    p.index = [{"base": "No stress", "lt_x1.5": "Lead times x1.5",
                "delay_60d": "5% of orders +60 days"}.get(v, v) for v in p.index]
    fig, ax = plt.subplots(figsize=(7, 4))
    w = 0.8 / len(p.columns)
    for j, s in enumerate(p.columns):
        x = np.arange(len(p)) + j * w
        ax.bar(x, p[s], width=w, color=_color(s), label=s,
               yerr=[(p[s].to_numpy() - lo[s].to_numpy()), (hi[s].to_numpy() - p[s].to_numpy())], capsize=3)
    ax.set_xticks(np.arange(len(p)) + w * (len(p.columns) - 1) / 2, p.index)
    label = d["label"].iloc[0]
    ax.set_ylabel(label)
    ax.set_title(f"Stress test: {label} (mean, 95% CI)")
    if kpi == "fill_rate":
        ax.set_ylim(max(0, lo.min().min() - 2), 100)
    ax.legend()
    _save(fig, name)


def plot_sensitivity_lines(sens: pd.DataFrame, group: str, xcol: str, kpi: str,
                           xlabel: str, name: str, logx: bool = False) -> None:
    """KPI (mean, 95% CI band) against a sensitivity parameter, one line per scenario.
    `sens` = sensitivity_*.csv rows; `group` is the value of its `group` column."""
    d = sens[(sens["group"] == group) & (sens["kpi"] == kpi)]
    fig, ax = plt.subplots(figsize=(5.5, 4))
    for s, g in d.groupby("scenario"):
        g = g.sort_values(xcol)
        ax.plot(g[xcol], g["mean"], marker="o", color=_color(s), label=s)
        ax.fill_between(g[xcol], g["ci_low"], g["ci_high"], color=_color(s), alpha=0.2)
    if logx:
        ax.set_xscale("log")
        ax.set_xticks(sorted(d[xcol].unique()), [f"x{v:g}" for v in sorted(d[xcol].unique())])
    ax.set_xlabel(xlabel)
    ax.set_ylabel(d["label"].iloc[0])
    ax.set_title(f"{d['label'].iloc[0]} versus {xlabel.lower()}")
    ax.legend()
    _save(fig, name)


def plot_segment_fill_heatmap(seg_fill: pd.DataFrame, name: str = "fig_fill_by_segment") -> None:
    """Fill rate (%) per ABC-XYZ segment (rows) and scenario (columns).
    `seg_fill` = comparison_fill_by_segment.csv (columns: segment, then one column per scenario)."""
    t = seg_fill.set_index("segment").reindex([s for s in SEGMENT_ORDER if s in set(seg_fill["segment"])])
    fig, ax = plt.subplots(figsize=(5, 5))
    im = ax.imshow(t.values, cmap="RdYlGn", aspect="auto", vmin=max(80, np.nanmin(t.values) - 2), vmax=100)
    ax.grid(False)
    ax.set_xticks(range(t.shape[1]), t.columns)
    ax.set_yticks(range(t.shape[0]), t.index)
    for i in range(t.shape[0]):
        for j in range(t.shape[1]):
            ax.text(j, i, f"{t.values[i, j]:.1f}", ha="center", va="center", fontsize=9)
    fig.colorbar(im, label="Fill rate (%)")
    ax.set_title("Fill rate by ABC-XYZ segment and scenario")
    _save(fig, name)


# --------------------------------------------------------------------------
# Loaders + one call that builds everything that already exists
# --------------------------------------------------------------------------
def load_results(npz_path=None) -> dict:
    """Turn run_03_results.npz back into {scenario: {kpi: array}}."""
    z = np.load(npz_path or config.RESULTS / "run_03_results.npz", allow_pickle=True)
    out: dict = {}
    for key in z.files:
        if "__" in key:
            s, k = key.split("__", 1)
            out.setdefault(s, {})[k] = z[key]
    return out


def make_baseline_figures() -> None:
    """Every figure that only needs the baseline (S0-S2) outputs."""
    t = config.TABLES
    plot_abc_xyz_heatmap(pd.read_csv(t / "validation_segments.csv"))
    items_path = config.DATA_PROCESSED / "items_enriched.csv"
    if items_path.exists():
        plot_lri_histogram(pd.read_csv(items_path))
    kt = pd.read_csv(t / "scenario_kpis.csv")
    plot_kpi_bars(kt)
    plot_stockout_boxplot(load_results())
    plot_cost_fill_scatter(kt)
    plot_convergence(pd.read_csv(t / "scenario_convergence_fill_rate.csv"))
