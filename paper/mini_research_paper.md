 Risk-informed inventory control for a public oncology pharmacy: reproducing a published framework and testing a budget-constrained optimisation of service levels

**Authors:** Alyaa Abdelghani and Sohaila Aly   **Course:** Operations Research in Healthcare   **Instructors:** Dr. Reeham Hussein and Eng. Shaimaa Ahmed   **Date:** 25 November 2026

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

The reference policy assigns a service factor from a fixed segment-and-risk lookup. Our first modification chooses a service factor for each modelled drug from a discrete menu K = {1.04, 1.28, 1.65, 1.96, 2.05, 2.33}. Let I be the drug set. For each drug i and menu choice k, x_ik is binary and equals one when that choice is selected. The expected shortage per replenishment cycle is estimated using the normal loss function G(z) = phi(z) - z[1 - Phi(z)]. We weight expected shortages by the drug-priority weight and expected annual order frequency. Appendix B gives the full formulation with all sets, parameters and assertions.

```
minimise  sum_i sum_k  w_i * N_i * sigma_i * G(z_k) * x_ik
subject to  sum_k x_ik = 1                                      for every drug i
            sum_i sum_k p_i * z_k * sigma_i * x_ik <= B
            x_ik in {0, 1}

B = sum_i p_i * z_i(S2) * sigma_i
S3: sigma_i = sigma_d,i * sqrt(L_i)
S5: sigma_i = sqrt(L_i * sigma_d,i^2 + D_i^2 * sigma_L,i^2)
```

Here p_i is unit price, D_i and sigma_d,i are daily demand mean and standard deviation, L_i and sigma_L,i are empirical lead-time mean and standard deviation, N_i = Da_i / Q_i is the expected number of annual orders, and w_i combines ABC priority with the Logistic Risk Index. The budget B equals the safety-stock value under S2 on the corresponding uncertainty basis. The model checks that the S2 assignment is feasible and that the optimised objective is no worse than that assignment. S3 uses the paper's demand-uncertainty basis; S5 accounts for both demand and lead-time variability.

The second modification, S4, is a goal programme on the lead-time-aware basis. It selects the same binary service-factor assignments while penalising shortfalls from the target fill rates for the ABC-A group (97%) and the full portfolio (95%), as well as any safety-stock budget overrun. Two weight sets are reported. Since the goals can be met by multiple assignments, an exact two-stage lexicographic solve first minimises goal deviations and then minimises weighted expected shortage among those solutions. Each selected assignment is converted to a reorder point using its service factor and simulated with the same random streams as the baseline scenarios.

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

Section 7.1 checks how far the baseline reproduces the dataset's own labels and the paper's published values. Sections 7.2 to 7.5 report the simulation comparison, the stress tests, the sensitivity analyses and the sustainability proxy. All values are means over the 1,000 replications with 95% confidence intervals; paired differences use common random numbers.

## 7.1 Baseline validation

Recomputing ABC and XYZ on the 90 modelled drugs reproduces the stock sheet's own labels for 88 of 90 items (97.8%); the two differences are boundary swaps between AZ and CZ caused by the exact position of the class-A value threshold. The paper's published segment counts cannot be reproduced from the dataset (discrepancy D-01). Table 9 lists the recomputed counts against the sheet's.

*Table 9. ABC-XYZ segmentation: recomputed versus the stock sheet's own labels*

| Segment | Drugs (recomputed) | Drugs (stock sheet) | Value share (%) | Labels agree |
|---|---|---|---|---|
| AX | 9 | 9 | 24.17 | yes |
| AY | 7 | 7 | 50.05 | yes |
| AZ | 3 | 4 | 5.55 | no |
| BX | 12 | 12 | 5.85 | yes |
| BY | 6 | 6 | 2.93 | yes |
| BZ | 11 | 11 | 6.19 | yes |
| CX | 9 | 9 | 1.57 | yes |
| CY | 8 | 8 | 1.44 | yes |
| CZ | 25 | 24 | 2.23 | no |

The item-level reorder parameters of the headline drugs reproduce the sheet's recalculated values but not the paper's (D-02, D-03), and the EOQ values are 3-30 times smaller than the paper's (D-07). Table 10 compares our values with both; the paper's column is empty for drugs the paper did not report.

*Table 10. Headline drugs: reorder point s, safety stock SS and economic order quantity (units)*

| Drug | s (ours) | s (paper) | s (sheet) | SS (ours) | SS (paper) | SS (sheet) | EOQ (ours) |
|---|---|---|---|---|---|---|---|
| ALECTINIB 150MG | 966.7 | 394.0 | 709.3 | 536.0 | 53.0 | 354.7 | 2,806 |
| DEXAMETASONA FOSFATO CM 4MG VIA ORAL (BLISTER) | 3,378.1 | 2,923.0 | 5,889.0 | 587.1 | 92.0 | 2,944.5 | 6,962 |
| LENALIDOMIDA 25MG V.O. | 1,155.3 | - | 1,279.5 | 328.2 | - | 639.8 | 3,347 |
| TEMOZOLOMIDA 140 MG CAPSULA | 54.2 | - | 48.3 | 26.3 | - | 24.2 | 726 |

## 7.2 Scenario comparison

*Table 11. Portfolio results by scenario (means and 95% confidence intervals)*

| Scenario | KPI | Mean | 95% CI low | 95% CI high |
|---|---|---|---|---|
| S0 | Stockout exposure (% item-days) | 0.817 | 0.811 | 0.824 |
| S0 | Fill rate (%) | 97.16 | 97.14 | 97.19 |
| S0 | Urgent orders per year | 142.3 | 141.3 | 143.4 |
| S0 | Annual total logistic cost (CLP) | 6,987,681 | 6,982,433 | 6,992,930 |
| S0 | Unmet demand (units/year) | 22,297.6 | 22,111.9 | 22,483.4 |
| S1 | Stockout exposure (% item-days) | 0.279 | 0.275 | 0.283 |
| S1 | Fill rate (%) | 98.68 | 98.65 | 98.70 |
| S1 | Urgent orders per year | 52.2 | 51.4 | 52.9 |
| S1 | Annual total logistic cost (CLP) | 6,436,778 | 6,430,923 | 6,442,633 |
| S1 | Unmet demand (units/year) | 10,404.7 | 10,216.8 | 10,592.7 |
| S2 | Stockout exposure (% item-days) | 0.268 | 0.264 | 0.272 |
| S2 | Fill rate (%) | 98.77 | 98.75 | 98.79 |
| S2 | Urgent orders per year | 50.1 | 49.4 | 50.8 |
| S2 | Annual total logistic cost (CLP) | 6,464,060 | 6,458,493 | 6,469,628 |
| S2 | Unmet demand (units/year) | 9,671.8 | 9,491.8 | 9,851.8 |
| S3 | Stockout exposure (% item-days) | 0.180 | 0.177 | 0.183 |
| S3 | Fill rate (%) | 99.03 | 99.01 | 99.05 |
| S3 | Urgent orders per year | 34.3 | 33.7 | 34.9 |
| S3 | Annual total logistic cost (CLP) | 6,600,042 | 6,594,340 | 6,605,744 |
| S3 | Unmet demand (units/year) | 7,638.2 | 7,479.8 | 7,796.6 |
| S4 | Stockout exposure (% item-days) | 0.033 | 0.031 | 0.034 |
| S4 | Fill rate (%) | 99.99 | 99.98 | 99.99 |
| S4 | Urgent orders per year | 6.8 | 6.5 | 7.1 |
| S4 | Annual total logistic cost (CLP) | 7,488,507 | 7,482,849 | 7,494,166 |
| S4 | Unmet demand (units/year) | 110.0 | 99.1 | 120.9 |
| S5 | Stockout exposure (% item-days) | 0.033 | 0.031 | 0.034 |
| S5 | Fill rate (%) | 99.99 | 99.98 | 99.99 |
| S5 | Urgent orders per year | 6.8 | 6.5 | 7.1 |
| S5 | Annual total logistic cost (CLP) | 7,488,507 | 7,482,849 | 7,494,166 |
| S5 | Unmet demand (units/year) | 110.0 | 99.1 | 120.9 |

Table 11 shows the trade-off the policies make. Relative to S2, S3 reduces shortages and urgent orders with a modest increase in total cost; S4 and S5 achieve substantially fewer shortages and urgent orders, but at higher total cost. These are portfolio trade-offs, not evidence that one policy is universally preferable.

Because every policy is simulated on the same random draws, the paired differences in Table 12 (scenario minus S2) are far more precise than the two means alone: all of them are statistically significant, and their confidence intervals exclude zero by a wide margin.

*Table 12. Paired differences against the risk-informed policy S2 (common random numbers)*

| Scenario | KPI | Mean difference vs S2 | 95% CI low | 95% CI high | Significant |
|---|---|---|---|---|---|
| S0 | Stockout exposure (% item-days) | 0.550 | 0.543 | 0.556 | yes |
| S0 | Fill rate (%) | -1.61 | -1.64 | -1.57 | yes |
| S0 | Urgent orders per year | 92.2 | 91.1 | 93.4 | yes |
| S0 | Annual total logistic cost (CLP) | 523,621 | 517,270 | 529,972 | yes |
| S0 | Unmet demand (units/year) | 12,625.8 | 12,376.0 | 12,875.6 | yes |
| S1 | Stockout exposure (% item-days) | 0.011 | 0.007 | 0.015 | yes |
| S1 | Fill rate (%) | -0.09 | -0.12 | -0.07 | yes |
| S1 | Urgent orders per year | 2.1 | 1.4 | 2.7 | yes |
| S1 | Annual total logistic cost (CLP) | -27,282 | -32,627 | -21,938 | yes |
| S1 | Unmet demand (units/year) | 732.9 | 518.7 | 947.1 | yes |
| S3 | Stockout exposure (% item-days) | -0.088 | -0.092 | -0.083 | yes |
| S3 | Fill rate (%) | 0.26 | 0.23 | 0.29 | yes |
| S3 | Urgent orders per year | -15.8 | -16.6 | -15.0 | yes |
| S3 | Annual total logistic cost (CLP) | 135,981 | 129,701 | 142,262 | yes |
| S3 | Unmet demand (units/year) | -2,033.6 | -2,258.5 | -1,808.7 | yes |
| S4 | Stockout exposure (% item-days) | -0.235 | -0.239 | -0.231 | yes |
| S4 | Fill rate (%) | 1.22 | 1.19 | 1.24 | yes |
| S4 | Urgent orders per year | -43.3 | -44.0 | -42.6 | yes |
| S4 | Annual total logistic cost (CLP) | 1,024,447 | 1,017,929 | 1,030,965 | yes |
| S4 | Unmet demand (units/year) | -9,561.8 | -9,741.1 | -9,382.6 | yes |
| S5 | Stockout exposure (% item-days) | -0.235 | -0.239 | -0.231 | yes |
| S5 | Fill rate (%) | 1.22 | 1.19 | 1.24 | yes |
| S5 | Urgent orders per year | -43.3 | -44.0 | -42.6 | yes |
| S5 | Annual total logistic cost (CLP) | 1,024,447 | 1,017,929 | 1,030,965 | yes |
| S5 | Unmet demand (units/year) | -9,561.8 | -9,741.1 | -9,382.6 | yes |

The optimisation buys its service improvement by moving the safety-stock budget: the highest menu factor (2.33) goes to 75 of 90 drugs under S3 and 74 under S5, while the most expensive drugs are lowered toward the bottom of the menu (Figure 4). In the reported run the S4 and S5 allocations coincide, so their simulated results are identical.

![Figure 3. Mean portfolio KPIs and 95% confidence intervals by scenario.](figures/fig_kpi_bars.png)

*Figure 3. Mean portfolio KPIs and 95% confidence intervals by scenario.*

![Figure 4. Per-drug service-factor allocations under the paper rule and optimisation.](figures/fig_allocation.png)

*Figure 4. Per-drug service-factor allocations under the paper rule and optimisation.*

## 7.3 Stress tests

The stress analysis covers S0, S2, S3 and S5 under three variants: the baseline conditions, lead times 50% longer than observed, and a 5% chance that any regular order is delayed by 60 days. Longer lead times and random long delays worsen service and increase urgent-order requirements, with the size of the effect depending on the policy.

*Table 13. Stress-test results for fill rate and urgent orders*

| Scenario | Stress variant | KPI | Mean | 95% CI low | 95% CI high |
|---|---|---|---|---|---|
| S0 | baseline | fill_rate | 97.16 | 97.14 | 97.19 |
| S0 | baseline | urgent_orders | 142.3 | 141.3 | 143.4 |
| S2 | baseline | fill_rate | 98.77 | 98.75 | 98.79 |
| S2 | baseline | urgent_orders | 50.1 | 49.4 | 50.8 |
| S3 | baseline | fill_rate | 99.03 | 99.01 | 99.05 |
| S3 | baseline | urgent_orders | 34.3 | 33.7 | 34.9 |
| S5 | baseline | fill_rate | 99.99 | 99.98 | 99.99 |
| S5 | baseline | urgent_orders | 6.8 | 6.5 | 7.1 |
| S0 | lead times x1.5 | fill_rate | 95.34 | 95.31 | 95.37 |
| S0 | lead times x1.5 | urgent_orders | 299.8 | 298.0 | 301.6 |
| S2 | lead times x1.5 | fill_rate | 92.85 | 92.80 | 92.90 |
| S2 | lead times x1.5 | urgent_orders | 303.9 | 302.1 | 305.7 |
| S3 | lead times x1.5 | fill_rate | 93.64 | 93.59 | 93.69 |
| S3 | lead times x1.5 | urgent_orders | 248.3 | 246.7 | 249.9 |
| S5 | lead times x1.5 | fill_rate | 98.27 | 98.25 | 98.29 |
| S5 | lead times x1.5 | urgent_orders | 103.9 | 102.7 | 105.0 |
| S0 | 5% 60-day delays | fill_rate | 96.43 | 96.39 | 96.47 |
| S0 | 5% 60-day delays | urgent_orders | 205.6 | 203.6 | 207.5 |
| S2 | 5% 60-day delays | fill_rate | 96.92 | 96.84 | 97.00 |
| S2 | 5% 60-day delays | urgent_orders | 135.6 | 133.4 | 137.7 |
| S3 | 5% 60-day delays | fill_rate | 97.42 | 97.35 | 97.49 |
| S3 | 5% 60-day delays | urgent_orders | 112.0 | 110.1 | 114.0 |
| S5 | 5% 60-day delays | fill_rate | 99.14 | 99.11 | 99.18 |
| S5 | 5% 60-day delays | urgent_orders | 67.5 | 65.9 | 69.1 |

Under the longer-lead-time variant the ranking of policies changes: S2 falls below the current rules (S0) on fill rate, while the optimised policies keep an advantage. The stress results therefore qualify the baseline comparison: the risk-informed lookup rule is tuned to the observed lead times and degrades faster than the optimised allocation when they worsen.

![Figure 5. Fill rate under baseline and stressed lead-time conditions.](figures/fig_stress_fill_rate.png)

*Figure 5. Fill rate under baseline and stressed lead-time conditions.*

## 7.4 Sensitivity analyses

Changing K affects both the order quantity and ordering cost, and the optimiser is re-solved for each K level. The sensitivity table reports the resulting fill-rate and total-cost distributions; the uncertain interpretation of K should be resolved with the data owner before treating the cost ranking as a recommendation.

*Table 14. Sensitivity of service and total cost to ordering cost K*

| Scenario | K sensitivity | KPI | Mean | 95% CI low | 95% CI high |
|---|---|---|---|---|---|
| S0 | K_x0.5 | fill_rate | 96.58 | 96.55 | 96.60 |
| S0 | K_x0.5 | total_cost | 5,288,127 | 5,284,676 | 5,291,579 |
| S1 | K_x0.5 | fill_rate | 98.54 | 98.52 | 98.56 |
| S1 | K_x0.5 | total_cost | 4,746,113 | 4,742,282 | 4,749,944 |
| S2 | K_x0.5 | fill_rate | 98.66 | 98.64 | 98.68 |
| S2 | K_x0.5 | total_cost | 4,777,760 | 4,774,015 | 4,781,505 |
| S3 | K_x0.5 | fill_rate | 98.88 | 98.87 | 98.90 |
| S3 | K_x0.5 | total_cost | 4,911,871 | 4,908,063 | 4,915,678 |
| S4 | K_x0.5 | fill_rate | 99.98 | 99.98 | 99.98 |
| S4 | K_x0.5 | total_cost | 5,788,868 | 5,784,827 | 5,792,909 |
| S5 | K_x0.5 | fill_rate | 99.98 | 99.98 | 99.98 |
| S5 | K_x0.5 | total_cost | 5,788,868 | 5,784,827 | 5,792,909 |
| S0 | K_x1 | fill_rate | 97.16 | 97.14 | 97.19 |
| S0 | K_x1 | total_cost | 6,987,681 | 6,982,433 | 6,992,930 |
| S1 | K_x1 | fill_rate | 98.68 | 98.65 | 98.70 |
| S1 | K_x1 | total_cost | 6,436,778 | 6,430,923 | 6,442,633 |
| S2 | K_x1 | fill_rate | 98.77 | 98.75 | 98.79 |
| S2 | K_x1 | total_cost | 6,464,060 | 6,458,493 | 6,469,628 |
| S3 | K_x1 | fill_rate | 99.03 | 99.01 | 99.05 |
| S3 | K_x1 | total_cost | 6,600,042 | 6,594,340 | 6,605,744 |
| S4 | K_x1 | fill_rate | 99.99 | 99.98 | 99.99 |
| S4 | K_x1 | total_cost | 7,488,507 | 7,482,849 | 7,494,166 |
| S5 | K_x1 | fill_rate | 99.99 | 99.98 | 99.99 |
| S5 | K_x1 | total_cost | 7,488,507 | 7,482,849 | 7,494,166 |
| S0 | K_x5 | fill_rate | 98.40 | 98.38 | 98.42 |
| S0 | K_x5 | total_cost | 15,619,199 | 15,601,660 | 15,636,737 |
| S1 | K_x5 | fill_rate | 99.31 | 99.30 | 99.33 |
| S1 | K_x5 | total_cost | 15,397,545 | 15,378,899 | 15,416,190 |
| S2 | K_x5 | fill_rate | 99.38 | 99.36 | 99.40 |
| S2 | K_x5 | total_cost | 15,376,436 | 15,357,508 | 15,395,364 |
| S3 | K_x5 | fill_rate | 99.50 | 99.48 | 99.51 |
| S3 | K_x5 | total_cost | 15,365,459 | 15,347,074 | 15,383,845 |
| S4 | K_x5 | fill_rate | 99.99 | 99.99 | 99.99 |
| S4 | K_x5 | total_cost | 16,172,071 | 16,154,362 | 16,189,781 |
| S5 | K_x5 | fill_rate | 99.99 | 99.99 | 99.99 |
| S5 | K_x5 | total_cost | 16,172,071 | 16,154,362 | 16,189,781 |
| S0 | K_x25 | fill_rate | 98.96 | 98.94 | 98.98 |
| S0 | K_x25 | total_cost | 44,530,639 | 44,453,327 | 44,607,951 |
| S1 | K_x25 | fill_rate | 99.66 | 99.65 | 99.67 |
| S1 | K_x25 | total_cost | 44,849,227 | 44,765,941 | 44,932,513 |
| S2 | K_x25 | fill_rate | 99.68 | 99.66 | 99.69 |
| S2 | K_x25 | total_cost | 44,730,500 | 44,646,946 | 44,814,054 |
| S3 | K_x25 | fill_rate | 99.75 | 99.74 | 99.76 |
| S3 | K_x25 | total_cost | 43,890,546 | 43,808,459 | 43,972,634 |
| S4 | K_x25 | fill_rate | 99.99 | 99.99 | 99.99 |
| S4 | K_x25 | total_cost | 43,687,359 | 43,607,467 | 43,767,251 |
| S5 | K_x25 | fill_rate | 99.99 | 99.99 | 99.99 |
| S5 | K_x25 | total_cost | 43,687,359 | 43,607,467 | 43,767,251 |

![Figure 6. Annual total cost across ordering-cost sensitivity levels.](figures/fig_sens_K_total_cost.png)

*Figure 6. Annual total cost across ordering-cost sensitivity levels.*

The urgent-order mechanism rests on one assumption without data (A-12): a 3-day lead time and no price premium. Table 15 varies the urgent lead time between 2 and 7 days. A longer urgent lead time increases the number of urgent orders triggered (backorders persist longer), but leaves the ranking of policies unchanged.

*Table 15. Sensitivity of urgent orders to the assumed urgent-order lead time*

| Scenario | Urgent-order lead time (days) | Urgent orders per year | 95% CI low | 95% CI high |
|---|---|---|---|---|
| S0 | 2 | 200.7 | 199.0 | 202.3 |
| S0 | 3 | 142.3 | 141.3 | 143.4 |
| S0 | 7 | 70.8 | 70.3 | 71.3 |
| S2 | 2 | 66.4 | 65.4 | 67.4 |
| S2 | 3 | 50.1 | 49.4 | 50.8 |
| S2 | 7 | 30.4 | 30.0 | 30.8 |
| S3 | 2 | 45.5 | 44.7 | 46.3 |
| S3 | 3 | 34.3 | 33.7 | 34.9 |
| S3 | 7 | 21.6 | 21.3 | 21.9 |
| S5 | 2 | 9.8 | 9.3 | 10.3 |
| S5 | 3 | 6.8 | 6.5 | 7.1 |
| S5 | 7 | 3.8 | 3.6 | 4.0 |

## 7.5 Sustainability proxy

Following the paper's proxy (assumption A-14), every urgent order avoided saves 50 kg of CO2 and 2 kg of waste. Table 16 applies those factors to the reduction in urgent orders relative to S0. The factors are the paper's own linear proxies, not measurements, so the table scales with the urgent-order differences of Section 7.2 and inherits their uncertainty.

*Table 16. Avoided CO2 and waste relative to S0 under the paper's per-urgent-order proxies*

| Scenario | CO2 avoided (kg/year) | 95% CI | Waste avoided (kg/year) | 95% CI |
|---|---|---|---|---|
| S1 | 4,509 | [4,452, 4,566] | 180.4 | [178.1, 182.6] |
| S2 | 4,612 | [4,555, 4,669] | 184.5 | [182.2, 186.8] |
| S3 | 5,403 | [5,345, 5,460] | 216.1 | [213.8, 218.4] |
| S4 | 6,776 | [6,723, 6,830] | 271.0 | [268.9, 273.2] |
| S5 | 6,776 | [6,723, 6,830] | 271.0 | [268.9, 273.2] |

# 8 Discussion

From an Operations Research perspective, the optimisation makes the allocation trade-off explicit: a fixed safety-stock value can be redistributed toward drugs with higher expected shortage impact. The simulation indicates that lower unmet demand and fewer urgent orders can require higher holding and total logistics cost. The goal programme's service targets are policy choices, not clinical thresholds established by this dataset.

From a healthcare perspective, fewer stockout days and urgent purchases may support more reliable availability of oncology medicines. The model does not observe patient outcomes or treatment delays, so availability metrics cannot be interpreted as measured clinical benefit. The CO2 and waste results are linear proxies based on urgent orders avoided, not measured environmental impacts: under the paper's factors, S5 avoids about 6,776 kg of CO2 per year relative to S0 (Section 7.5), which says nothing about the hospital's actual emissions.

Important limitations include uncertain ordering-cost interpretation; incomplete free-text event matching; the mismatch between the June 2025 inventory snapshot and 2023-2024 demand; proxy assumptions for demand and urgent replenishment; and discrepancies between the source paper and dataset. The results are therefore a reproducible decision-support comparison, not a validated operational prescription.

# 9 Comparison with the original paper

The project reproduces pooled lead-time statistics and most dataset segment labels, but several published portfolio counts and item-level parameter values cannot be reconstructed from the supplied workbooks using the documented formulas. We report these differences rather than calibrating inputs to force agreement. The full discrepancy log is summarised below.

*Table 17. Summary of discrepancies between the paper, dataset, and recomputation*

| ID | Discrepancy | Finding |
|---|---|---|
| D-01 | ABC-XYZ segment counts (paper Table 4) | The sheet's own labels are reproducible: recomputing ABC (80%/95% cumulative value) and XYZ (CV 0.25/0.50) reproduces the sheet for 88 of 90 selected items (97.8%); the two differences are one AZ/CZ boundary swap caused by the exact A-threshold. The paper's Table 4 (78 A-class items out of 97) is incompatible with any 80/20 ABC rule and cannot be reproduced. All results use the dataset's labels (`abc`, `xyz`); the paper's counts are reported as non-reproducible. |
| D-02 | Alectinib (paper: s = 394, SS = 53) | The sheet's `Stock de seguridad recalculado` (354.7) is about 0.76 months of demand, not `Z*sigma_d*sqrt(L)`. Our SS uses the empirical lead time (28.84 days) and the Z-class demand proxy, giving 536. The paper's 53 is two orders of magnitude below the sheet's own value. The paper's s/SS values are not reproducible from the dataset; ours are consistent with the formulas and the data. |
| D-03 | Dexamethasone 4 mg (paper: s = 2923, SS = 92) | Our reorder point (3,378) is much closer to the paper's 2,923 than the sheet's 5,889, which is reassuring for the lead-time term; the safety stocks still differ by an order of magnitude (587 vs 92). |
| D-04 | Segment labels of two headline drugs | Reproducible from the sheet; not from the paper. |
| D-05 | Paper Table 6 sums to 91, not 97 | See the discrepancy log for details. |
| D-06 | "28 evaluated drugs" vs 3 drugs in Tables 8-9 | See the discrepancy log for details. |
| D-07 | EOQ values are not reproducible | With K = 22,189.55 and h = 31.562954 and the sheet's annual consumptions, the EOQ formula gives values roughly 3-30x smaller than the paper's. Reproducing 201,807 would require a K around 25x larger (hence the K x 25 sensitivity) or a different annual demand basis. |
| D-08 | The sheet's safety stock equals about one month of demand | See the discrepancy log for details. |
| D-09 | Lead time column is a placeholder | See the discrepancy log for details. |
| D-10 | Institutional maximum stock can be below the reorder point | See the discrepancy log for details. |
| D-11 | Discrepancy check: what does reproduce exactly | See the discrepancy log for details. |
| D-12 | Internal correction: CO2 / waste basis (our bug, not the paper's) | Our earlier CO2 figure of 631,290 kg was a bug; corrected. The paper's definition is `(urgent_orders_S0 - urgent_orders_scenario) * factor`. The direction of the finding is unchanged - fewer urgent orders still means lower emissions - but the magnitude is about 137 times smaller. |
| D-13 | Internal correction: stockout exposure denominator (our bug, not the paper's) | All scenario rankings, paired-difference significance and paper-direction checks are unchanged; the absolute exposure levels rise by the constant factor 425/365. Verified by `scripts/run_07_verify_numbers.py`, which re-derives exposure from `stockout_days_item` and asserts the evaluation-days denominator. |

# 10 Conclusion and future work

The study reproduces the broad direction that risk-informed replenishment improves on the institutional baseline: mean fill rate rises from 97.16% under S0 to 98.77% under S2. Budget-constrained service-factor allocation can further reduce urgent orders (from 50.1 under S2 to 6.8 under S5), but the total cost also rises (from 6,464,060 CLP to 7,488,507 CLP in the reported run). Thus the modification uses the budget differently and can improve service, but it does not dominate the baseline policy on every objective.

Future work should verify the meaning and unit of the procurement cost with the hospital, resolve the source-data discrepancies and event matches, test the proposed policies against operational inventory and patient-flow records, and evaluate clinical and environmental outcomes using measured data rather than proxies.

# Appendix A - Assumptions log

*Table 18. Modelling assumptions (full statements)*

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

# Appendix B - Full model formulation

## B.1 Sets and indices

*Table 19. Sets and indices*

| Symbol | Meaning |
|---|---|
| I | modelled drugs (90 of the 97 on the stock sheet) |
| K | service-factor menu, z_k in {1.04, 1.28, 1.65, 1.96, 2.05, 2.33} |
| t | simulation days, t = 1..T with T = 60 warm-up + 365 evaluation days |

## B.2 Parameters

*Table 20. Parameters of the allocation models*

| Symbol | Meaning | Source |
|---|---|---|
| D_i, sigma_d,i | mean and standard deviation of daily demand | monthly stock sheet (Z-class: A-07) |
| L_i, sigma_L,i | mean and standard deviation of the replenishment lead time | empirical purchase records (A-05) |
| p_i | unit price (CLP) | stock sheet, Precio Prom Pond |
| Da_i | annual demand (units) | 12 x mean monthly demand |
| K | ordering cost per order (CLP) | procurement cost workbook (22,189.55 CLP, A-03) |
| h | holding cost per unit-year (CLP) | finance unit workbook (31.56 CLP, A-04) |
| w_i | priority weight = abc_weight_i * (1 + LRI_i), with A=3, B=2, C=1 | derived (ABC class and LRI) |
| N_i | expected orders per year = Da_i / Q_i | derived (EOQ cycle length) |
| sigma_i | demand uncertainty over the cycle (two bases, B.3) | derived |
| G(z) | standard normal loss function phi(z) - z(1 - Phi(z)) | closed form |
| ES_ik | expected shortage per cycle = sigma_i * G(z_k) | derived |

## B.3 Service-factor allocation MILP (S3, S5)

```
min  sum_i sum_k  w_i * N_i * ES_ik * x_ik
s.t. sum_k x_ik = 1                              for every drug i
     sum_i sum_k p_i * z_k * sigma_i * x_ik <= B  (safety-stock budget, CLP)
     x_ik in {0,1}

B = sum_i p_i * z_i(S2) * sigma_i          ES_ik = sigma_i * G(z_k)
```

- S3 uses the paper's uncertainty basis sigma_i = sigma_d,i * sqrt(L_i).
- S5 uses the lead-time-aware basis sigma_i = sqrt(L_i * sigma_d,i^2 + D_i^2 * sigma_L,i^2).
- The budget B is the safety-stock value the paper's own S2 rule commits on the same basis, so the comparison is budget-neutral.
- Assertions checked at solve time: the S2 assignment is feasible, and the optimised objective is no worse than the S2 objective.
- All monetary quantities are scaled to millions of CLP before solving (CBC conditioning).

## B.4 Goal programme (S4)

S4 works on the lead-time-aware basis of S5 with the same budget B. Deviations d1-, d2-, d3+ >= 0 measure the shortfall from two service targets and the overrun of the budget:

```
G1: fill rate of A-class drugs >= 0.97:  sum_{i in A} D_i (1 - ES_i/Q_i) + d1- >= 0.97 * sum_{i in A} D_i
G2: overall fill rate >= 0.95:  sum_i D_i (1 - ES_i/Q_i) + d2- >= 0.95 * sum_i D_i
G3: safety-stock value <= B:  sum_i p_i z_i sigma_i - d3+ <= B

W1 (balanced):        minimise 100*d1-/t1 + 100*d2-/t2 + d3+/B
W2 (service-first):   minimise 1000*d1-/t1 + 500*d2-/t2 + d3+/B   (sensitivity)

t1 = 0.97 * sum_{i in A} D_i    t2 = 0.95 * sum_i D_i
```

With EOQ-sized cycles the expected per-cycle fill rates are already about 99.8%, so the three goals are met with zero deviation and many allocations remain optimal. Both weight sets therefore carry an exact two-stage lexicographic solve: stage 1 minimises the weighted deviations; stage 2 holds them at that optimum and minimises the weighted expected shortage (the S3/S5 objective on the same basis). Among zero-deviation solutions the solver then deterministically sends service to high-risk, high-weight drugs first instead of stopping at an arbitrary vertex. W1 becomes scenario S4; W2 is reported as a sensitivity (the two coincide in the reported run).

## B.5 From solution to policy

Every solution is mapped back to a reorder point s_i = D_i * L_i + z_i * sigma_i with the EOQ order quantity Q_i, and simulated in the same engine on the same common random numbers as S0/S1/S2, so all comparisons in Section 7 are paired.

# Appendix C - Parameter values

*Table 21. Model constants used throughout the study*

| Parameter | Value | Source |
|---|---|---|
| Ordering cost K (CLP per order) | 22,189.55 | Costos de proceso de compra.xlsx (A-03) |
| Holding cost h (CLP per unit-year) | 31.56 | Costos indirectos Unidad de Finanzas.xlsx (A-04) |
| Service-factor menu | {1.04, 1.28, 1.65, 1.96, 2.05, 2.33} | our design choice |
| Base service factor z | 1.65 | paper's 95% base |
| Risk-lookup factors (High LRI / fast movers / routine / default) | 2.05 / 1.96 / 1.28 / 1.65 | paper's lookup rule |
| LRI weights (dPR, CV, LTVar, Events, ABCXYZ) | 0.25, 0.20, 0.05, 0.25, 0.25 | paper section 2.1.2 |
| LRI tier thresholds (High / Medium) | 0.70 / 0.40 | paper section 2.1.2 |
| ABC value thresholds (A / B) | 80% / 95% | paper's ABC rule |
| XYZ CV thresholds (X / Y) | 0.25 / 0.50 | paper's XYZ rule |
| Replications | 1,000 | A-15 |
| Warm-up / evaluation days | 60 / 365 | A-10, A-15 |
| Master seed | 20260401 | A-16 |
| Urgent-order lead time / premium | 3 days / 0 CLP | A-12 (no data) |
| CO2 / waste per urgent order avoided | 50 kg / 2 kg | paper's proxies (A-14) |
| Demand block length | 30 days | A-11 |

# References

[1] F. Rojas and E. Castro, "Risk-Informed Data Analytics for Sustainable Pharmaceutical Supply: A Governance Framework for Public Oncology Hospitals," Systems, vol. 14, no. 4, p. 358, 2026, doi: 10.3390/systems14040358.

[2] F. Rojas, "Dataset and Code for Risk-Informed Data Analytics for Sustainable Pharmaceutical Supply: A Governance Framework for Public Oncology Hospitals," Zenodo, 2026. [Dataset]. doi: 10.5281/zenodo.18851842. Licence: CC BY 4.0.
