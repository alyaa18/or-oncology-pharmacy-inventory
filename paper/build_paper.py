"""PURPOSE : Build paper/mini_research_paper.docx and paper/mini_research_paper.md.
INPUTS  : results/tables/*.csv and results/figures/*.png ONLY (no hand-typed numbers).
OUTPUTS : paper/mini_research_paper.docx, paper/mini_research_paper.md, paper/numbers_used.json,
          paper/figures/.
DEPENDS ON : python-docx, pandas, orinv.config, orinv.audit.
USED BY : the team, scripts/run_all.py (optional final step).
OWNER   : shared (sections 1-4 and 6: B; sections 5 and 7-9: A; 10, references,
          appendices: both)

    python paper/build_paper.py

Rule: every number comes through `N` (an orinv.audit.Registry), which records its source so that
scripts/run_07_verify_numbers.py can re-check it. Sections owned by A are marked with
"[SECTION FOR A]" and are plain stubs; replace the stub text with A's content (keep using N).
"""

from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402
from docx import Document  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from docx.shared import Inches, Pt  # noqa: E402

from orinv import config  # noqa: E402
from orinv.audit import Registry  # noqa: E402

TITLE = ("Risk-informed inventory control for a public oncology pharmacy: reproducing a published "
         "framework and testing a budget-constrained optimisation of service levels")


# =====================================================================================
# tiny document model: blocks -> markdown and docx
# =====================================================================================
class Doc:
    def __init__(self) -> None:
        self.blocks: list[tuple] = []
        self.fig_n = 0
        self.tab_n = 0

    def h(self, text: str, level: int = 1) -> None:
        self.blocks.append(("h", level, text))

    def p(self, text: str) -> None:
        self.blocks.append(("p", text))

    def bullets(self, items: list[str]) -> None:
        self.blocks.append(("ul", items))

    def eq(self, lines: list[str]) -> None:
        self.blocks.append(("eq", lines))

    def table(self, df: pd.DataFrame, caption: str) -> int:
        self.tab_n += 1
        self.blocks.append(("table", df, f"Table {self.tab_n}. {caption}"))
        return self.tab_n

    def figure(self, png: Path, caption: str, width: float = 5.5) -> int:
        self.fig_n += 1
        self.blocks.append(("fig", png, f"Figure {self.fig_n}. {caption}", width))
        return self.fig_n

    # ---------------- markdown ----------------
    def to_markdown(self) -> str:
        out: list[str] = []
        for b in self.blocks:
            kind = b[0]
            if kind == "h":
                out.append("#" * b[1] + " " + b[2] + "\n")
            elif kind == "p":
                out.append(b[1] + "\n")
            elif kind == "ul":
                out.append("\n".join(f"- {i}" for i in b[1]) + "\n")
            elif kind == "eq":
                out.append("```\n" + "\n".join(b[1]) + "\n```\n")
            elif kind == "table":
                df = b[1].astype(str)
                out.append(f"*{b[2]}*\n")
                out.append("| " + " | ".join(df.columns) + " |")
                out.append("|" + "---|" * len(df.columns))
                out.extend("| " + " | ".join(r) + " |" for r in df.values.tolist())
                out.append("")
            elif kind == "fig":
                out.append(f"![{b[2]}](figures/{b[1].name})\n\n*{b[2]}*\n")
        return "\n".join(out)

    # ---------------- docx ----------------
    def to_docx(self, path: Path) -> None:
        d = Document()
        st = d.styles["Normal"]
        st.font.name, st.font.size = "Times New Roman", Pt(11)
        for b in self.blocks:
            kind = b[0]
            if kind == "h":
                if b[1] == 0:
                    t = d.add_heading(b[2], 0)
                    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
                else:
                    d.add_heading(b[2], b[1])
            elif kind == "p":
                para = d.add_paragraph()
                for part in re.split(r"(\*\*[^*]+\*\*)", b[1]):     # **bold** -> bold run
                    if part.startswith("**") and part.endswith("**"):
                        para.add_run(part[2:-2]).bold = True
                    else:
                        para.add_run(part)
                para.paragraph_format.space_after = Pt(6)
            elif kind == "ul":
                for i in b[1]:
                    d.add_paragraph(i.replace("**", ""), style="List Bullet")
            elif kind == "eq":
                for line in b[1]:
                    para = d.add_paragraph()
                    run = para.add_run(line)
                    run.font.name, run.font.size = "Consolas", Pt(10)
                    para.paragraph_format.left_indent = Inches(0.4)
                    para.paragraph_format.space_after = Pt(2)
            elif kind == "table":
                df = b[1].astype(str)
                cap = d.add_paragraph()
                cap.add_run(b[2]).italic = True
                t = d.add_table(rows=1, cols=len(df.columns))
                t.style = "Light Grid Accent 1"
                for j, c in enumerate(df.columns):
                    t.rows[0].cells[j].text = str(c)
                for row in df.values.tolist():
                    cells = t.add_row().cells
                    for j, v in enumerate(row):
                        cells[j].text = v
                for row in t.rows:
                    for cell in row.cells:
                        for para in cell.paragraphs:
                            for run in para.runs:
                                run.font.size = Pt(9)
                d.add_paragraph()
            elif kind == "fig":
                d.add_picture(str(b[1]), width=Inches(b[3]))
                d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
                cap = d.add_paragraph()
                cap.add_run(b[2]).italic = True
                cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        d.save(path)


# =====================================================================================
# helpers
# =====================================================================================
def parse_assumptions() -> pd.DataFrame:
    """docs/04_assumptions_log.md -> ID, title, statement, reason."""
    text = (config.DOCS / "04_assumptions_log.md").read_text(encoding="utf-8")
    rows = []
    for block in re.split(r"\n### ", text)[1:]:
        head, _, body = block.partition("\n")
        m = re.match(r"(A-\d+)\s*-\s*(.*)", head.strip())
        if not m:
            continue
        stmt = re.search(r"\*\*Statement\.\*\*(.*?)(?=\n\*\*|\Z)", body, re.S)
        reason = re.search(r"\*\*Reason\.\*\*(.*?)(?=\n\*\*|\Z)", body, re.S)
        clean = lambda s: " ".join(s.group(1).split()) if s else ""   # noqa: E731
        rows.append({"ID": m.group(1), "Assumption": m.group(2).replace("(UNCERTAIN)", "").strip(),
                     "Statement": clean(stmt), "Reason": clean(reason)})
    return pd.DataFrame(rows)


def parse_bib() -> list[dict]:
    text = (ROOT / "references" / "references.bib").read_text(encoding="utf-8")
    entries = []
    for m in re.finditer(r"@(\w+)\{(\w+),(.*?)\n\}", text, re.S):
        fields = {k.lower(): " ".join(v.split()) for k, v in re.findall(r"(\w+)\s*=\s*\{(.*?)\}", m.group(3), re.S)}
        entries.append({"type": m.group(1), "key": m.group(2), **fields})
    return entries


def ieee(e: dict, n: int) -> str:
    if e["type"] == "article":
        authors = " and ".join(f"{a.split(',')[1].strip()[0]}. {a.split(',')[0].strip()}" for a in e["author"].split(" and "))
        return (f"[{n}] {authors}, \"{e['title']},\" {e['journal']}, vol. {e['volume']}, no. {e['number']}, "
                f"p. {e['pages']}, {e['year']}, doi: {e['doi']}.")
    return (f"[{n}] [TODO: copy the author names from the Zenodo record], \"{e['title']},\" "
            f"{e['publisher']}, {e['year']}. [Dataset]. doi: {e['doi']}. Licence: {e.get('note', '')}.")


# =====================================================================================
# the paper
# =====================================================================================
def build_paper(out_dir=None) -> None:
    """Generate the Word document and the Markdown copy from results/."""
    out_dir = Path(out_dir) if out_dir else ROOT / "paper"
    figdir = out_dir / "figures"
    figdir.mkdir(parents=True, exist_ok=True)
    N = Registry()
    d = Doc()

    def fig(name: str, caption: str, width: float = 5.5) -> None:
        src = config.FIGURES / f"{name}.png"
        if not src.exists():
            raise FileNotFoundError(f"{src} missing - run scripts/run_05_compare_export.py first")
        shutil.copy2(src, figdir / src.name)
        d.figure(figdir / src.name, caption, width)

    # shortcuts to numbers --------------------------------------------------------------
    kpi = lambda scen, k, fmt="{:,.1f}": N.table("scenario_kpis.csv", "mean", fmt, scenario=scen, kpi=k)   # noqa: E731
    lt = lambda ch, col, fmt="{:.1f}": N.table("stage1_leadtime_check.csv", col, fmt, index=ch)            # noqa: E731
    n_all = N.data("items.csv", None, "{:,.0f}", agg="count")
    n_sel = N.data("items_enriched.csv", None, "{:,.0f}", agg="count")
    n_excl = N.table("stage1_exclusions.csv", None, "{:,.0f}", agg="count")
    K_ = N.json("data/processed/costs.json", "K", "{:,.2f}")
    h_ = N.json("data/processed/costs.json", "h", "{:,.2f}")
    reps = N.cfg("R_REPLICATIONS", "{:,}")
    warm, evald = N.cfg("WARMUP_DAYS"), N.cfg("EVAL_DAYS")

    # ---------------- title + abstract ----------------
    d.h(TITLE, 0)
    d.p("**Author(s):** [TODO: author name(s)]   **Course:** Operations Research in Healthcare   "
        "**Instructor:** [TODO: instructor name]   **Date:** [TODO: submission date]")
    d.h("Abstract", 1)
    kpo = lambda scen, k, fmt="{:,.1f}": N.table("comparison_kpis.csv", "mean", fmt, scenario=scen, kpi=k)   # noqa: E731
    stress_fill = lambda scen: N.table("stress_tests.csv", "mean", "{:.1f}", scenario=scen, variant="lt_x1.5", kpi="fill_rate")   # noqa: E731
    d.p(
        "Stockouts of cancer drugs interrupt treatment and push hospital pharmacies into expensive urgent "
        "purchases. We reproduce and extend the risk-informed inventory framework of Rojas and Castro [1] "
        f"using the public records of an oncology hospital [2]. {n_sel} drugs are classified by value and "
        "demand variability, scored with a Logistic Risk Index and given (s,Q) reorder rules; policies are "
        f"compared in a daily Monte Carlo simulation of {reps} years with common random numbers. The "
        "reproduction confirms the published direction: against the hospital's current rules, the "
        f"risk-informed policy (S2) raises the fill rate from {kpi('S0', 'fill_rate')}% to {kpi('S2', 'fill_rate')}% "
        f"and cuts urgent orders from {kpi('S0', 'urgent_orders', '{:,.0f}')} to {kpi('S2', 'urgent_orders', '{:,.0f}')} "
        "per year, yet it improves little on a plain recalculation of reorder points. We then add a "
        "budget-constrained optimisation of per-drug service levels (a mixed-integer programme) and a "
        "goal-programming variant. With the same safety-stock budget, the optimised scenarios reach fill rates of "
        f"{kpo('S3', 'fill_rate', '{:.2f}')}% (S3) and {kpo('S5', 'fill_rate', '{:.2f}')}% (S5) and cut urgent orders to "
        f"{kpo('S3', 'urgent_orders', '{:,.0f}')} and {kpo('S5', 'urgent_orders', '{:,.0f}')} per year, but they cost more "
        "than S2 and obtain this by lowering service for the most expensive drugs. Stress tests show that S2 "
        f"falls below the current rules, at {stress_fill('S2')}% against {stress_fill('S0')}%, when lead times are 50% longer.")
    d.p("**Keywords:** inventory management; oncology pharmacy; Monte Carlo simulation; ABC-XYZ analysis; "
        "mixed-integer linear programming; healthcare operations.")

    # ---------------- 1 Introduction ----------------
    d.h("1 Introduction", 1)
    d.h("1.1 The problem", 2)
    d.p(
        "A hospital oncology pharmacy has to keep dozens of expensive drugs available for patients whose "
        "treatment follows a schedule. When a drug is out of stock, a chemotherapy cycle may be delayed or "
        "changed, and the pharmacy has to place an urgent purchase at short notice. Holding large buffers "
        "is not an answer either: the drugs are costly, storage space is limited, and the hospital's own "
        "records document wastage. The hospital studied here buys through a national central purchasing "
        f"agency (CENABAST) and through tenders. Replenishment is slow and uncertain: the mean waiting time "
        f"is {lt('CENABAST', 'mean')} days (standard deviation {lt('CENABAST', 'sd')}) for CENABAST orders and "
        f"{lt('LICITACION', 'mean')} days ({lt('LICITACION', 'sd')}) for tender orders. Every ordering decision "
        "therefore has to anticipate about a month of demand under uncertainty.")
    d.h("1.2 Research question and objective", 2)
    d.p("**Research question.** Can a budget-constrained optimisation of per-drug service levels use the same "
        "safety-stock budget better than the risk-based rule of [1], and what does the change mean for "
        "stockouts, urgent orders and cost in an oncology pharmacy?")
    d.p("**Objective.** (i) Reproduce the baseline policies of [1] on the public dataset [2] and measure how "
        "much they improve on the hospital's current rules; (ii) formulate and solve an optimisation model that "
        "chooses each drug's service level under a fixed safety-stock budget; (iii) compare all policies in one "
        "simulator using the same random numbers, with confidence intervals, stress tests and sensitivity "
        "analysis; and (iv) interpret the outcome from both an Operations Research and a healthcare viewpoint.")
    d.h("1.3 What [1] did and what we add", 2)
    d.table(pd.DataFrame([
        ["ABC-XYZ segmentation", "Used to rank drugs by value and variability", "Reproduced; disagreements with the published counts reported"],
        ["Logistic Risk Index (LRI)", "Five weighted components give a risk score per drug", "Reproduced (weights, cap and tiers)"],
        ["Reorder point and order quantity", "Safety-stock formula with a service factor chosen by a lookup rule", "Reproduced; lead-time-aware variant added"],
        ["Simulation", "Daily Monte Carlo, three policies", "Same engine reused for all new scenarios; stress tests and sensitivities added"],
        ["Optimisation", "None: service factors come from a lookup table", "Our contribution: MILP allocation and goal programming"],
    ], columns=["Layer", "Method in [1]", "In this project"]), "Reproduced versus added")
    d.p("The rest of the paper is organised as follows. Section 2 positions the work, Section 3 defines the "
        "problem, Section 4 describes the baseline method of [1], Section 5 our modification, Section 6 the data "
        "and experimental set-up, and Sections 7 to 10 the results, discussion, comparison with [1] and conclusions.")

    # ---------------- 2 Related work ----------------
    d.h("2 Related work", 1)
    d.p("This project is positioned against one main reference and one dataset only. We did not carry out an "
        "independent literature search, and no source other than [1] and [2] is cited. Where [1] itself relies "
        "on earlier work, we describe the technique in standard terms and do not reproduce its citations.")
    d.p("**Inventory theory.** The building blocks are textbook techniques: ABC analysis by consumption value, "
        "XYZ analysis by demand variability, the economic order quantity (EOQ), and continuous-review (s,Q) "
        "policies whose reorder point adds a safety stock proportional to demand variability over the lead "
        "time. Simulation is the usual way to compare such policies when demand and lead times are random.")
    d.p("**The reference paper [1].** Rojas and Castro propose a data-analytics governance framework for public "
        "oncology hospitals. Routine purchasing records are turned into a segmentation (ABC-XYZ), a composite "
        "Logistic Risk Index and a risk-informed replenishment policy, which is evaluated by simulation and "
        "linked to a proxy for avoided waste and emissions. Its service factors come from a fixed mapping of "
        "segment and risk tier to a factor, not from an optimisation model.")
    d.p("**Gap addressed here.** Because the service factors are assigned by rule, nothing guarantees that the "
        "safety-stock budget the rule commits is spent where it reduces shortages most. This project keeps the "
        "budget fixed and asks whether choosing the factors by optimisation changes the outcome. The dataset [2] "
        "is the ground truth for all inputs; the paper's own numbers are used for comparison only.")

    # ---------------- 3 Problem definition ----------------
    d.h("3 Problem definition", 1)
    d.h("3.1 Setting and decisions", 2)
    d.p(f"The portfolio contains the oncology drugs of the hospital's stock list: {n_all} drugs in the data, of which "
        f"{n_sel} are modelled (Section 6.2). For each drug the pharmacy decides **when to reorder** (a reorder "
        "point s, in units) and **how much to order** (an order quantity Q). Demand is uncertain and lumpy, "
        "replenishment lead times are long and variable, and a shortage can be covered only by an urgent order "
        "with a short lead time.")
    d.h("3.2 Horizon and performance indicators", 2)
    d.p(f"Each policy is simulated day by day for {warm} warm-up days (to fill the order pipeline) followed by "
        f"{evald} evaluation days, in {reps} independent replications. The indicators are:")
    d.table(pd.DataFrame([
        ["Stockout exposure", "Share of item-days on which some demand was not served immediately", "% of item-days", "lower"],
        ["Fill rate", "Units served immediately divided by units demanded", "%", "higher"],
        ["Urgent orders", "Urgent purchases triggered by backorders", "orders per year", "lower"],
        ["Unmet demand", "Units not served on the day they were demanded", "units per year", "lower"],
        ["Holding cost", "Unit holding cost times on-hand inventory, accumulated daily", "CLP per year", "lower"],
        ["Ordering cost", "Ordering cost K times the number of regular orders", "CLP per year", "lower"],
        ["Total logistic cost", "Holding plus ordering cost", "CLP per year", "lower"],
        ["Mean replenishment delay", "Realised lead time of regular orders", "days", "lower"],
    ], columns=["Indicator", "Definition", "Unit", "Better"]), "Performance indicators")
    d.p("Policies are compared with paired differences: because every policy sees the same random demand and "
        "lead-time draws, the difference between two policies in each replication is far less noisy than the "
        "two means. Differences are reported with 95% confidence intervals.")

    # ---------------- 4 Baseline methodology ----------------
    d.h("4 Baseline methodology (method of [1])", 1)
    d.p("This section describes the method of [1] as we implemented it. Everything in it is the reference "
        "paper's method; our own contribution starts in Section 5.")
    d.h("4.1 ABC-XYZ segmentation", 2)
    a_t, b_t = N.cfg("ABC_A_THRESHOLD", "{:.0%}"), N.cfg("ABC_B_THRESHOLD", "{:.0%}")
    x_t, y_t = N.cfg("XYZ_X_THRESHOLD", "{:.2f}"), N.cfg("XYZ_Y_THRESHOLD", "{:.2f}")
    d.p(f"Drugs are ranked by annual consumption value. Class A holds the drugs up to {a_t} of cumulative value, "
        f"class B up to {b_t}, and class C the rest. Demand variability is the coefficient of variation (CV) of "
        f"monthly demand: X if CV < {x_t}, Y if {x_t} <= CV <= {y_t}, and Z if CV > {y_t}. Each drug therefore falls "
        "in one of nine segments (AX to CZ).")
    fig("fig_abc_xyz_heatmap", "ABC-XYZ segmentation of the modelled drugs (number of drugs per segment).", 4.2)
    d.h("4.2 Logistic Risk Index", 2)
    wts = config.LRI_WEIGHTS
    d.p("Five components, each scaled to [0,1] by a percentile min-max, are combined into one score per drug:")
    d.eq([f"LRI = {wts['dpr']:.2f}*f(dPR) + {wts['cv']:.2f}*g(CV) + {wts['lt_var']:.2f}*h(LTVar) "
          f"+ {wts['events']:.2f}*e(Events) + {wts['abc_xyz']:.2f}*c(ABCXYZ)"])
    d.p("f(dPR) is the relative gap between the hospital's current reorder point and the data-based one; g(CV) is "
        "demand variability (for Z-class drugs it is capped at the median CV so that variability alone cannot "
        "dominate); h(LTVar) is lead-time variability; e(Events) counts shortfalls, complaints and wastage "
        f"records; c(ABCXYZ) is the average of the ABC and XYZ scores. A drug is High risk if LRI >= "
        f"{N.cfg('LRI_HIGH', '{:.2f}')}, Medium if LRI >= {N.cfg('LRI_MEDIUM', '{:.2f}')}, and Low otherwise. "
        f"In our data {N.table('validation_lri_tiers.csv', 'n_items', '{:.0f}', lri_tier='High')} drugs are High, "
        f"{N.table('validation_lri_tiers.csv', 'n_items', '{:.0f}', lri_tier='Medium')} Medium and "
        f"{N.table('validation_lri_tiers.csv', 'n_items', '{:.0f}', lri_tier='Low')} Low.")
    fig("fig_lri_histogram", "Distribution of the Logistic Risk Index with the tier thresholds.", 4.6)
    d.h("4.3 Reorder point and order quantity", 2)
    d.p("With mean daily demand D, its standard deviation sigma_d, mean lead time L in days, annual demand Da, "
        "ordering cost K per order and holding cost h per unit-year:")
    d.eq(["SS = z * sigma_d * sqrt(L)          (safety stock)",
          "s  = D * L + SS                     (reorder point)",
          "Q  = sqrt(2 * K * Da / h)           (economic order quantity)"])
    d.p("The base service factor is z = " + N.cfg("SERVICE_LEVEL_BASE", "{:.2f}") + " (about 95% service). "
        "In the risk-informed policy z depends on the drug:")
    d.table(pd.DataFrame([
        ["High LRI", N.cfg("Z_HIGH_LRI", "{:.2f}"), "97.5%"],
        ["AX, AY or BX (not High)", N.cfg("Z_AX_AY_BX", "{:.2f}"), "95-97.5% (fast movers)"],
        ["CX or CY with Low LRI", N.cfg("Z_CX_CY_LOW", "{:.2f}"), "90% (routine items)"],
        ["All other drugs", N.cfg("Z_DEFAULT", "{:.2f}"), "95%"],
    ], columns=["Drug group", "Service factor z", "Approx. service level"]),
        "Service factor of the risk-informed policy (rules applied top to bottom)")
    d.p("For Z-class drugs the sample mean and standard deviation are distorted by a few spikes, so the median "
        "month and the 80th percentile are used instead (assumptions A-07 and A-08).")
    d.h("4.4 Simulation", 2)
    d.bullets([
        "**Demand.** Every 30 days each drug draws one of its 24 observed monthly totals; daily demand is Poisson "
        "with that month's daily mean (block bootstrap, assumption A-11).",
        "**Lead times.** A regular order arrives after a lead time drawn from the drug's empirical purchase records "
        "(or from the pooled records of its channel when it has fewer than 5, assumption A-05).",
        "**Inventory position.** IP = on-hand + on-order - backorders; a regular order is placed when IP <= s.",
        f"**Urgent orders.** When backorders exist and no urgent order is outstanding, an urgent order covering the "
        f"backorders plus {N.cfg('URGENT_LT_DAYS')} days of demand arrives after {N.cfg('URGENT_LT_DAYS')} days (A-12).",
        f"**Replications and randomness.** {reps} replications per scenario, seed {N.cfg('SEED')}, and common random "
        "numbers: all policies see the same demand and lead-time draws.",
    ])
    d.h("4.5 Baseline scenarios", 2)
    d.table(pd.DataFrame([
        ["S0", "Hospital's current rules", "Institutional reorder point; order up to the institutional maximum stock"],
        ["S1", "Adjusted rules", "s = D*L + 1.65*sigma_d*sqrt(L), same order-up-to rule as S0"],
        ["S2", "Risk-informed (paper's policy)", "s with the LRI-dependent z of Table 3; Q = EOQ"],
    ], columns=["Scenario", "Name", "Definition"]), "Baseline scenarios (S3-S5 are defined in Section 5)")

    # ---------------- 5 (A) ----------------
    d.h("5 Our modification", 1)
    d.p("[SECTION FOR A] MILP for the allocation of service factors (sets, parameters, variables, objective, budget "
        "constraint, assertions) and the goal programme. The formulation is already written in "
        "docs/02_model_formulation.md; the code is in src/orinv/optimization.py and goal_programming.py; the "
        "allocation is in results/tables/allocation.csv.")

    # ---------------- 6 Data and set-up ----------------
    d.h("6 Data and experimental set-up", 1)
    d.h("6.1 Data sources", 2)
    d.p("All inputs come from the public Zenodo dataset [2] (CC BY 4.0). The published numbers of [1] are used "
        "for comparison only and never as calibration targets (assumption A-01). The files used are:")
    d.table(pd.DataFrame([
        [config.F_STOCK.name, "Stock parameters: institutional reorder points, maximum stock, ABC-XYZ labels"],
        [config.F_LEAD.name, "Purchase records 2023-2024: type and waiting time of each delivery"],
        [config.F_COST_PROC.name, "Cost of the purchasing process (source of K)"],
        [config.F_COST_IND.name, "Indirect costs from the finance unit (source of h)"],
        [config.F_CENABAST.name, "CENABAST shortfall register"],
        [config.F_CLAIMS.name, "Complaint register (events for the LRI)"],
        [config.F_WASTE.name, "Wastage register 2023-2024 (events for the LRI)"],
        [config.F_ARSENAL.name, "Hospital formulary: links drugs to CENABAST generic codes"],
        [config.F_STOCK_JUN2025.name, "Stock on hand in June 2025 (initial inventory)"],
    ], columns=["File", "Used for"]), "Dataset files used")
    d.h("6.2 Drug selection and exclusions", 2)
    d.p(f"The stock sheet lists {n_all} oncology drugs. We model {n_sel} of them and exclude {n_excl}, because the "
        "model needs an institutional reorder point to compare against and at least six months with non-zero demand "
        "to estimate variability:")
    excl = pd.read_csv(config.TABLES / "stage1_exclusions.csv")
    for code in excl["code"].astype(str):       # register every printed row as a traced number
        N.table("stage1_exclusions.csv", "nonzero_months", "{:.0f}", code=str(code))
    d.table(excl[["code", "name_es", "nonzero_months", "exclusion_reason"]].rename(columns={
        "code": "Code", "name_es": "Drug", "nonzero_months": "Months with demand", "exclusion_reason": "Reason"}),
        "Excluded drugs")
    d.h("6.3 Lead times", 2)
    ltt = pd.read_csv(config.TABLES / "stage1_leadtime_check.csv", index_col=0)
    rows = []
    for ch in ltt.index:
        rows.append([ch, lt(ch, "n", "{:,.0f}"), lt(ch, "mean", "{:.2f}"), lt(ch, "sd", "{:.2f}"), lt(ch, "median", "{:.0f}")])
    d.table(pd.DataFrame(rows, columns=["Channel", "Observations", "Mean (days)", "SD (days)", "Median (days)"]),
            "Empirical lead times pooled over all hospital drugs (they match the statistics published with [1])")
    src = {s: N.data("items_enriched.csv", None, "{:,.0f}", agg="count", lt_source=s)
           for s in ("own", "pooled_cenabast", "pooled_licitacion", "pooled_all")}
    d.p(f"Each drug uses its own purchase records when it has at least five ({src['own']} drugs). Otherwise it uses the "
        f"pooled distribution of its dominant channel ({src['pooled_cenabast']} drugs CENABAST, "
        f"{src['pooled_licitacion']} tender) or of all channels ({src['pooled_all']} drugs) (assumption A-05).")
    d.h("6.4 Cost parameters", 2)
    d.p(f"The ordering cost is K = {K_} CLP per order and the holding cost is h = {h_} CLP per unit-year. K is taken "
        "from the hourly staff cost of the purchasing workbook and is the least certain parameter of the model "
        "(assumption A-03); we therefore vary it by factors 0.5, 1, 5 and 25 in the sensitivity analysis. h is "
        "per unit, not a percentage of value, so holding costs are small relative to inventory value and total-cost "
        "differences are driven mostly by ordering costs (assumption A-04). Urgent orders carry no price premium "
        "because the dataset has none (A-12).")
    d.h("6.5 Simulation settings", 2)
    d.p(f"{reps} replications, {warm} warm-up days, {evald} evaluation days, master seed {N.cfg('SEED')}. Initial "
        "on-hand inventory is the June 2025 stock with an empty pipeline (A-10). All scripts run from one entry "
        "point (scripts/run_all.py) and the configuration is hashed into the experiment log for reproducibility.")
    d.h("6.6 Assumptions", 2)
    ass = parse_assumptions()
    d.p(f"The project records {len(ass)} modelling assumptions; Table {d.tab_n + 1} lists them and Appendix A gives "
        "each statement and reason.")
    d.table(ass[["ID", "Assumption"]], "Assumptions log (summary)")

    # ---------------- 7-9 (A) ----------------
    d.h("7 Results", 1)
    d.p("[SECTION FOR A] Validation, scenario comparison with confidence intervals, stress tests and sensitivity, "
        "each with a table. Tables already available in results/tables: scenario_kpis, comparison_paired_vs_S2, "
        "comparison_subset, comparison_sustainability, comparison_fill_by_segment, allocation, stress_tests, "
        "sensitivity (all scenarios S0-S5). Figures already available in results/figures: fig_kpi_bars, "
        "fig_stockout_boxplot, fig_cost_fill_scatter, fig_convergence, fig_fill_by_segment, fig_allocation, "
        "fig_allocation_by_abc, fig_stress_*, fig_sens_*.")
    d.h("8 Discussion", 1)
    d.p("[SECTION FOR A] Operations Research view (service versus cost trade-off), healthcare view (treatment "
        "continuity, urgent orders, sustainability proxy) and limitations.")
    d.h("9 Comparison with the original paper", 1)
    d.p("[SECTION FOR A] What reproduces, what does not, and the discrepancy log (docs/05_discrepancy_log.md) as a table.")
    d.h("10 Conclusion and future work", 1)
    d.p("[SECTION FOR BOTH] Answer the research question of Section 1.2 honestly, including where the modification "
        "does not help.")

    # ---------------- references + appendix ----------------
    d.h("References", 1)
    for i, e in enumerate(parse_bib(), 1):
        d.p(ieee(e, i))
    d.h("Appendix A - Assumptions log", 1)
    d.table(ass[["ID", "Statement", "Reason"]], "Modelling assumptions (full statements)")

    # ---------------- write ----------------
    md_path, docx_path = out_dir / "mini_research_paper.md", out_dir / "mini_research_paper.docx"
    md_path.write_text(d.to_markdown(), encoding="utf-8")
    d.to_docx(docx_path)
    N.save(out_dir / "numbers_used.json")
    print(f"Wrote {md_path.name}, {docx_path.name}, numbers_used.json ({len(N.entries)} traced numbers)")


if __name__ == "__main__":
    build_paper()
