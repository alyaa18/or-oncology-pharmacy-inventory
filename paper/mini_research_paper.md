 Risk-informed inventory control for a public oncology pharmacy: reproducing a published framework and testing a budget-constrained optimisation of service levels

**Author(s):** [TODO: author name(s)]   **Course:** Operations Research in Healthcare   **Instructor:** [TODO: instructor name]   **Date:** [TODO: submission date]

# Abstract

Stockouts of cancer drugs interrupt treatment and push hospital pharmacies into expensive urgent purchases. We reproduce and extend the risk-informed inventory framework of Rojas and Castro [1] using the public records of an oncology hospital [2]. 90 drugs are classified by value and demand variability, scored with a Logistic Risk Index and given (s,Q) reorder rules; policies are compared in a daily Monte Carlo simulation of 1,000 years with common random numbers. The reproduction confirms the published direction: against the hospital's current rules, the risk-informed policy (S2) raises the fill rate from 97.2% to 98.8% and cuts urgent orders from 142 to 50 per year, yet it improves little on a plain recalculation of reorder points. We then add a budget-constrained optimisation of per-drug service levels (a mixed-integer programme) and a goal-programming variant. With the same safety-stock budget, the optimised scenarios reach fill rates of 99.03% (S3) and 99.99% (S5) and cut urgent orders to 34 and 7 per year, but they cost more than S2 and obtain this by lowering service for the most expensive drugs. Stress tests show that S2 falls below the current rules, at 92.9% against 95.3%, when lead times are 50% longer.

**Keywords:** inventory management; oncology pharmacy; Monte Carlo simulation; ABC-XYZ analysis; mixed-integer linear programming; healthcare operations.

# 1 Introduction

## 1.1 The problem

A hospital oncology pharmacy has to keep dozens of expensive drugs available for patients whose treatment follows a schedule. When a drug is out of stock, a chemotherapy cycle may be delayed or changed, and the pharmacy has to place an urgent purchase at short notice. Holding large buffers is not an answer either: the drugs are costly, storage space is limited, and the hospital's own records document wastage. The hospital studied here buys through a national central purchasing agency (CENABAST) and through tenders. Replenishment is slow and uncertain: the mean waiting time is 28.8 days (standard deviation 9.0) for CENABAST orders and 36.4 days (10.2) for tender orders. Every ordering decision therefore has to anticipate about a month of demand under uncertainty.

## 1.2 Research question and objective

**Research question.** Can a budget-constrained optimisation of per-drug service levels use the same safety-stock budget better than the risk-based rule of [1], and what does the change mean for stockouts, urgent orders and cost in an oncology pharmacy?

**Objective.** (i) Reproduce the baseline policies of [1] on the public dataset [2] and measure how much they improve on the hospital's current rules; (ii) formulate and solve an optimisation model that chooses each drug's service level under a fixed safety-stock budget; (iii) compare all policies in one simulator using the same random numbers, with confidence intervals, stress tests and sensitivity analysis; and (iv) interpret the outcome from both an Operations Research and a healthcare viewpoint.

## 1.3 What [1] did and what we add

*Table 1. Reproduced versus added*

| Layer | Method in [1] | In this project |
|---|---|---|
| ABC-XYZ segmentation | Used to rank drugs by value and variability | Reproduced; disagreements with the published counts reported |
| Logistic Risk Index (LRI) | Five weighted components give a risk score per drug | Reproduced (weights, cap and tiers) |
| Reorder point and order quantity | Safety-stock formula with a service factor chosen by a lookup rule | Reproduced; lead-time-aware variant added |
| Simulation | Daily Monte Carlo, three policies | Same engine reused for all new scenarios; stress tests and sensitivities added |
| Optimisation | None: service factors come from a lookup table | Our contribution: MILP allocation and goal programming |

The rest of the paper is organised as follows. Section 2 positions the work, Section 3 defines the problem, Section 4 describes the baseline method of [1], Section 5 our modification, Section 6 the data and experimental set-up, and Sections 7 to 10 the results, discussion, comparison with [1] and conclusions.

# 2 Related work

This project is positioned against one main reference and one dataset only. We did not carry out an independent literature search, and no source other than [1] and [2] is cited. Where [1] itself relies on earlier work, we describe the technique in standard terms and do not reproduce its citations.

**Inventory theory.** The building blocks are textbook techniques: ABC analysis by consumption value, XYZ analysis by demand variability, the economic order quantity (EOQ), and continuous-review (s,Q) policies whose reorder point adds a safety stock proportional to demand variability over the lead time. Simulation is the usual way to compare such policies when demand and lead times are random.

**The reference paper [1].** Rojas and Castro propose a data-analytics governance framework for public oncology hospitals. Routine purchasing records are turned into a segmentation (ABC-XYZ), a composite Logistic Risk Index and a risk-informed replenishment policy, which is evaluated by simulation and linked to a proxy for avoided waste and emissions. Its service factors come from a fixed mapping of segment and risk tier to a factor, not from an optimisation model.

**Gap addressed here.** Because the service factors are assigned by rule, nothing guarantees that the safety-stock budget the rule commits is spent where it reduces shortages most. This project keeps the budget fixed and asks whether choosing the factors by optimisation changes the outcome. The dataset [2] is the ground truth for all inputs; the paper's own numbers are used for comparison only.

# 3 Problem definition

## 3.1 Setting and decisions

The portfolio contains the oncology drugs of the hospital's stock list: 97 drugs in the data, of which 90 are modelled (Section 6.2). For each drug the pharmacy decides **when to reorder** (a reorder point s, in units) and **how much to order** (an order quantity Q). Demand is uncertain and lumpy, replenishment lead times are long and variable, and a shortage can be covered only by an urgent order with a short lead time.

## 3.2 Horizon and performance indicators

Each policy is simulated day by day for 60 warm-up days (to fill the order pipeline) followed by 365 evaluation days, in 1,000 independent replications. The indicators are:

*Table 2. Performance indicators*

| Indicator | Definition | Unit | Better |
|---|---|---|---|
| Stockout exposure | Share of item-days on which some demand was not served immediately | % of item-days | lower |
| Fill rate | Units served immediately divided by units demanded | % | higher |
| Urgent orders | Urgent purchases triggered by backorders | orders per year | lower |
| Unmet demand | Units not served on the day they were demanded | units per year | lower |
| Holding cost | Unit holding cost times on-hand inventory, accumulated daily | CLP per year | lower |
| Ordering cost | Ordering cost K times the number of regular orders | CLP per year | lower |
| Total logistic cost | Holding plus ordering cost | CLP per year | lower |
| Mean replenishment delay | Realised lead time of regular orders | days | lower |

Policies are compared with paired differences: because every policy sees the same random demand and lead-time draws, the difference between two policies in each replication is far less noisy than the two means. Differences are reported with 95% confidence intervals.

# 4 Baseline methodology (method of [1])

This section describes the method of [1] as we implemented it. Everything in it is the reference paper's method; our own contribution starts in Section 5.

## 4.1 ABC-XYZ segmentation

Drugs are ranked by annual consumption value. Class A holds the drugs up to 80% of cumulative value, class B up to 95%, and class C the rest. Demand variability is the coefficient of variation (CV) of monthly demand: X if CV < 0.25, Y if 0.25 <= CV <= 0.50, and Z if CV > 0.50. Each drug therefore falls in one of nine segments (AX to CZ).

![Figure 1. ABC-XYZ segmentation of the modelled drugs (number of drugs per segment).](figures/fig_abc_xyz_heatmap.png)

*Figure 1. ABC-XYZ segmentation of the modelled drugs (number of drugs per segment).*

## 4.2 Logistic Risk Index

Five components, each scaled to [0,1] by a percentile min-max, are combined into one score per drug:

```
LRI = 0.25*f(dPR) + 0.20*g(CV) + 0.05*h(LTVar) + 0.25*e(Events) + 0.25*c(ABCXYZ)
```

f(dPR) is the relative gap between the hospital's current reorder point and the data-based one; g(CV) is demand variability (for Z-class drugs it is capped at the median CV so that variability alone cannot dominate); h(LTVar) is lead-time variability; e(Events) counts shortfalls, complaints and wastage records; c(ABCXYZ) is the average of the ABC and XYZ scores. A drug is High risk if LRI >= 0.70, Medium if LRI >= 0.40, and Low otherwise. In our data 2 drugs are High, 38 Medium and 50 Low.

![Figure 2. Distribution of the Logistic Risk Index with the tier thresholds.](figures/fig_lri_histogram.png)

*Figure 2. Distribution of the Logistic Risk Index with the tier thresholds.*

## 4.3 Reorder point and order quantity

With mean daily demand D, its standard deviation sigma_d, mean lead time L in days, annual demand Da, ordering cost K per order and holding cost h per unit-year:

```
SS = z * sigma_d * sqrt(L)          (safety stock)
s  = D * L + SS                     (reorder point)
Q  = sqrt(2 * K * Da / h)           (economic order quantity)
```

The base service factor is z = 1.65 (about 95% service). In the risk-informed policy z depends on the drug:

*Table 3. Service factor of the risk-informed policy (rules applied top to bottom)*

| Drug group | Service factor z | Approx. service level |
|---|---|---|
| High LRI | 2.05 | 97.5% |
| AX, AY or BX (not High) | 1.96 | 95-97.5% (fast movers) |
| CX or CY with Low LRI | 1.28 | 90% (routine items) |
| All other drugs | 1.65 | 95% |

For Z-class drugs the sample mean and standard deviation are distorted by a few spikes, so the median month and the 80th percentile are used instead (assumptions A-07 and A-08).

## 4.4 Simulation

- **Demand.** Every 30 days each drug draws one of its 24 observed monthly totals; daily demand is Poisson with that month's daily mean (block bootstrap, assumption A-11).
- **Lead times.** A regular order arrives after a lead time drawn from the drug's empirical purchase records (or from the pooled records of its channel when it has fewer than 5, assumption A-05).
- **Inventory position.** IP = on-hand + on-order - backorders; a regular order is placed when IP <= s.
- **Urgent orders.** When backorders exist and no urgent order is outstanding, an urgent order covering the backorders plus 3 days of demand arrives after 3 days (A-12).
- **Replications and randomness.** 1,000 replications per scenario, seed 20260401, and common random numbers: all policies see the same demand and lead-time draws.

## 4.5 Baseline scenarios

*Table 4. Baseline scenarios (S3-S5 are defined in Section 5)*

| Scenario | Name | Definition |
|---|---|---|
| S0 | Hospital's current rules | Institutional reorder point; order up to the institutional maximum stock |
| S1 | Adjusted rules | s = D*L + 1.65*sigma_d*sqrt(L), same order-up-to rule as S0 |
| S2 | Risk-informed (paper's policy) | s with the LRI-dependent z of Table 3; Q = EOQ |

# 5 Our modification

[SECTION FOR A] MILP for the allocation of service factors (sets, parameters, variables, objective, budget constraint, assertions) and the goal programme. The formulation is already written in docs/02_model_formulation.md; the code is in src/orinv/optimization.py and goal_programming.py; the allocation is in results/tables/allocation.csv.

# 6 Data and experimental set-up

## 6.1 Data sources

All inputs come from the public Zenodo dataset [2] (CC BY 4.0). The published numbers of [1] are used for comparison only and never as calibration targets (assumption A-01). The files used are:

*Table 5. Dataset files used*

| File | Used for |
|---|---|
| Parametros de stock.xlsx | Stock parameters: institutional reorder points, maximum stock, ABC-XYZ labels |
| Ingresos 2023 -2024 tipos y tiempos de compra.xlsx | Purchase records 2023-2024: type and waiting time of each delivery |
| Costos de proceso de compra.xlsx | Cost of the purchasing process (source of K) |
| Costos indirectos Unidad de Finanzas.xlsx | Indirect costs from the finance unit (source of h) |
| IC CENABAST.xlsx | CENABAST shortfall register |
| Reclamos.xlsx | Complaint register (events for the LRI) |
| Resumen mermas 2023-2024.xlsx | Wastage register 2023-2024 (events for the LRI) |
| Arsenal.xlsx | Hospital formulary: links drugs to CENABAST generic codes |
| Stock fármacos junio 2025.xlsx | Stock on hand in June 2025 (initial inventory) |

## 6.2 Drug selection and exclusions

The stock sheet lists 97 oncology drugs. We model 90 of them and exclude 7, because the model needs an institutional reorder point to compare against and at least six months with non-zero demand to estimate variability:

*Table 6. Excluded drugs*

| Code | Drug | Months with demand | Reason |
|---|---|---|---|
| 101065 | CRIZOTINIB 250MG VIA ORAL CAPSULAS | 11 | institutional reorder point missing/zero |
| 209040 | OXALIPLATINO FA 50 MG/10 ML SOLUCION INYECTABLE | 17 | institutional reorder point missing/zero |
| 201039 | CLADRIBRINA 10 MG / 5 ML (5 FA), | 2 | fewer than 6 non-zero demand months |
| 209135 | TEMOZOLOMIDA 250 MG CP | 8 | institutional reorder point missing/zero |
| 201043 | CABAZITAXEL 60MG/1.5ML FA | 2 | fewer than 6 non-zero demand months |
| 101103 | DEGARELIX 80 MG POLVO LIOFILIZADO PARA SOLUCION INYECTABLE | 7 | institutional reorder point missing/zero |
| 101104 | DEGARELIX 120 MG POLVO LIOFILIZADO PARA SOLUCION INYECTABLE | 1 | fewer than 6 non-zero demand months |

## 6.3 Lead times

*Table 7. Empirical lead times pooled over all hospital drugs (they match the statistics published with [1])*

| Channel | Observations | Mean (days) | SD (days) | Median (days) |
|---|---|---|---|---|
| CENABAST | 2,677 | 28.84 | 9.04 | 29 |
| LICITACION | 416 | 36.35 | 10.18 | 39 |

Each drug uses its own purchase records when it has at least five (74 drugs). Otherwise it uses the pooled distribution of its dominant channel (7 drugs CENABAST, 6 tender) or of all channels (3 drugs) (assumption A-05).

## 6.4 Cost parameters

The ordering cost is K = 22,189.55 CLP per order and the holding cost is h = 31.56 CLP per unit-year. K is taken from the hourly staff cost of the purchasing workbook and is the least certain parameter of the model (assumption A-03); we therefore vary it by factors 0.5, 1, 5 and 25 in the sensitivity analysis. h is per unit, not a percentage of value, so holding costs are small relative to inventory value and total-cost differences are driven mostly by ordering costs (assumption A-04). Urgent orders carry no price premium because the dataset has none (A-12).

## 6.5 Simulation settings

1,000 replications, 60 warm-up days, 365 evaluation days, master seed 20260401. Initial on-hand inventory is the June 2025 stock with an empty pipeline (A-10). All scripts run from one entry point (scripts/run_all.py) and the configuration is hashed into the experiment log for reproducibility.

## 6.6 Assumptions

The project records 17 modelling assumptions; Table 8 lists them and Appendix A gives each statement and reason.

*Table 8. Assumptions log (summary)*

| ID | Assumption |
|---|---|
| A-01 | The Zenodo dataset is ground truth; the paper supplies the method only |
| A-02 | Lead time is the empirical waiting time of each purchase record |
| A-03 | Ordering cost K = 22,189.55 CLP **per order** |
| A-04 | Holding cost h = 31.562954 CLP per unit per year |
| A-05 | Per-item lead-time sample rule |
| A-06 | Free-text event matching |
| A-07 | Demand statistics for Z-class drugs |
| A-08 | Zero median month for Z-class drugs |
| A-09 | Order-up-to level must exceed the reorder point |
| A-10 | Initial inventory and pipeline |
| A-11 | Demand process |
| A-12 | Urgent orders |
| A-13 | Priority subset |
| A-14 | Sustainability proxies |
| A-15 | Simulation size |
| A-16 | Fixed random streams across scenarios |
| A-17 | Costs annualised on 365 evaluation days |

# 7 Results

[SECTION FOR A] Validation, scenario comparison with confidence intervals, stress tests and sensitivity, each with a table. Tables already available in results/tables: scenario_kpis, comparison_paired_vs_S2, comparison_subset, comparison_sustainability, comparison_fill_by_segment, allocation, stress_tests, sensitivity (all scenarios S0-S5). Figures already available in results/figures: fig_kpi_bars, fig_stockout_boxplot, fig_cost_fill_scatter, fig_convergence, fig_fill_by_segment, fig_allocation, fig_allocation_by_abc, fig_stress_*, fig_sens_*.

# 8 Discussion

[SECTION FOR A] Operations Research view (service versus cost trade-off), healthcare view (treatment continuity, urgent orders, sustainability proxy) and limitations.

# 9 Comparison with the original paper

[SECTION FOR A] What reproduces, what does not, and the discrepancy log (docs/05_discrepancy_log.md) as a table.

# 10 Conclusion and future work

[SECTION FOR BOTH] Answer the research question of Section 1.2 honestly, including where the modification does not help.

# References

[1] F. Rojas and E. Castro, "Risk-Informed Data Analytics for Sustainable Pharmaceutical Supply: A Governance Framework for Public Oncology Hospitals," Systems, vol. 14, no. 4, p. 358, 2026, doi: 10.3390/systems14040358.

[2] [TODO: copy the author names from the Zenodo record], "Dataset accompanying: Risk-Informed Data Analytics for Sustainable Pharmaceutical Supply - oncology pharmacy inventory, consumption, purchasing lead times and wastage (2023--2024)," Zenodo, 2025. [Dataset]. doi: 10.5281/zenodo.18851842. Licence: CC BY 4.0.

# Appendix A - Assumptions log

*Table 9. Modelling assumptions (full statements)*

| ID | Statement | Reason |
|---|---|---|
| A-01 | All inputs come from `data/raw/`. The paper's reported numbers are used for comparison only, never as targets. | The brief makes the dataset authoritative and forbids tuning. |
| A-02 | The lead time of a replenishment is drawn from the observed distribution of `Tiempo de espera` (CENABAST + LICITACION). The stock sheet's `Tiempo prom. entrega` column (30 days on every row) is a placeholder and is **not** used. | The column is constant, so it carries no information; the purchase register has 2,677 + 416 real observations that reproduce the published pooled statistics exactly. |
| A-03 | K is the "Valor hora Hombre" of the procurement workbook. | It is the only single-order number in the workbook; the full tender process costs 7,122,847 CLP for 321 staff-hours, i.e. about 22,190 CLP per hour. The paper most plausibly used this value. |
| A-04 | Taken verbatim from the finance workbook (`hi`). | Only available figure; it is per **unit**, not a percentage of value. |
| A-05 | An item uses its own CENABAST/LICITACION observations when it has at least 5; otherwise the pooled empirical distribution of its dominant channel; otherwise the pooled distribution of all channels. Pooled distributions use the whole hospital history (all drugs). | 5 observations is the minimum needed for a meaningful CV; pooling keeps the distribution empirical instead of assuming normality. |
| A-06 | Complaints and wastage rows are matched to drugs by (1) exact normalised molecule name, (2) unique molecule with strength disambiguation, (3) unique containment, (4) difflib ratio >= 0.85 on molecule names. Unmatched or ambiguous rows are **not** assigned. | The registers are free text with inconsistent formats (brand names, missing strengths). |
| A-07 | For XYZ class Z, `D = median(monthly)/30` and `sigma_month = (P80 - median)/0.84` (then `sigma_d = sigma_month / sqrt(30)`). For X/Y, sample mean and standard deviation of the 24 monthly totals. | Directly from the paper's method: the sample mean of a Z item is dominated by a few spikes, so the median is a more stable central estimate. |
| A-08 | If the median monthly demand is zero, the mean monthly demand is used instead. | Without the fallback the policy mean would be zero while the simulated demand is not, producing a stream of one-unit orders (observed and fixed during development). |
| A-09 | In the fill-to-max scenarios (S0, S1) the order-up-to level is `max(max_stock, s + EOQ)`. This only binds when the institutional maximum stock is below the reorder point (3 items under S0, 25 under S1). | An (s,S) rule with S <= s degenerates into a one-unit order every day, which is an artefact of inconsistent data (e.g. Tamoxifen has `Stock Máximo` = 9,000 but a reorder point of 24,500 and an on-hand stock of 56,490). |
| A-10 | On-hand inventory starts at `Stock a Junio 2025`; no orders are in transit at day 0. A 60-day warm-up precedes the 365-day evaluation window. | The stock snapshot has no pipeline information; the warm-up lets the pipeline fill. |
| A-11 | Every 30 days each (replication, item) draws one of the 24 observed monthly totals; daily demand is Poisson with mean `month_total/30`. | Preserves the observed seasonality and lumpiness without inventing a distribution. |
| A-12 | Urgent orders are enabled in every scenario: when backorders exist and no urgent order is outstanding, an order of `backorders + D*3` units is placed with a fixed 3-day lead time. Their premium is 0 CLP by default (no data). | The paper's simulation includes urgent orders in every scenario; no cost data exist. |
| A-13 | The "prioritised subset" is High LRI, plus Medium LRI with dPR >= 0.40 (`dpr` is a fraction in the sheet). | It is the paper's own prioritisation rule. |
| A-14 | The factors are per **urgent order avoided**, not per unit of demand: CO2 avoided = `(urgent_orders_S0 - urgent_orders_scenario) * 50 kg` and waste avoided = the same difference `* 2 kg`. Both factors are the paper's proxies, not measurements. | The dataset contains no environmental measurements. The paper defines the factors against the reduction in urgent orders. |
| A-15 | 1,000 replications, 60-day warm-up, 365 evaluation days, fixed seed 20260401. | 1,000 replications satisfy the brief's N >= 1000 and take about 30 s. |
| A-16 | Demand and lead-time uniforms are generated once per replication chunk and shared by all scenarios (common random numbers). Each policy still draws a lead time only when it places an order, so the same uniform may be used on different days by different policies. | CRN makes paired differences far more precise. |
| A-17 | Holding cost accrues at h/365 per unit-day; ordering cost K per order; the evaluation window is one year, so no rescaling is applied. | Keeps units consistent (CLP/year). |
