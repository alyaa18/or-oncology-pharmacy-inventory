 Risk-informed inventory control for a public oncology pharmacy: reproducing a published framework and testing a budget-constrained optimisation of service levels

**Author(s):** Project team   **Course:** Operations Research in Healthcare   **Instructor:** Course staff   **Date:** 22 November 2026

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

The reference policy assigns a service factor from a fixed segment-and-risk lookup. Our first modification chooses a service factor for each modelled drug from a discrete menu. Let I be the drug set and K the service-factor choices. For each drug i and choice k, x_ik is binary and equals one when that choice is selected. The expected shortage per replenishment cycle is estimated using the normal loss function G(z) = phi(z) - z[1 - Phi(z)]. We weight expected shortages by the drug-priority weight and expected annual order frequency.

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

The second modification, S4, is a goal programme on the lead-time-aware basis. It selects the same binary service-factor assignments while penalising shortfalls from the target fill rates for the ABC-A group and the full portfolio, as well as any safety-stock budget overrun. Two weight sets are reported. Since the goals can be met by multiple assignments, an exact two-stage lexicographic solve first minimises goal deviations and then minimises weighted expected shortage among those solutions. Each selected assignment is converted to a reorder point using its service factor and simulated with the same random streams as the baseline scenarios.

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

The baseline validation broadly reproduces the dataset's ABC-XYZ labels, with disagreement concentrated at the AZ/CZ boundary. The published segment counts are not reproduced (D-01). The simulation comparison below reports means and 95% confidence intervals for the portfolio KPIs; paired differences use common random numbers.

*Table 9. Portfolio results by scenario (means and 95% confidence intervals)*

| Scenario | KPI | Mean | 95% CI low | 95% CI high |
|---|---|---|---|---|
| S0 | Stockout exposure (% item-days) | 0.7019163398692809 | 0.6965239092235292 | 0.7073087705150326 |
| S0 | Fill rate (%) | 97.16475331165933 | 97.14136732634684 | 97.18813929697178 |
| S0 | Urgent orders per year | 142.331 | 141.25244376854667 | 143.4095562314533 |
| S0 | Annual total logistic cost (CLP) | 6987681.426500415 | 6982432.639117796 | 6992930.213883035 |
| S0 | Unmet demand (units/year) | 22297.622952888694 | 22111.885480189 | 22483.360425588395 |
| S1 | Stockout exposure (% item-days) | 0.2394614379084967 | 0.2360511098980335 | 0.2428717659189598 |
| S1 | Fill rate (%) | 98.67741769562777 | 98.65367490061944 | 98.70116049063608 |
| S1 | Urgent orders per year | 52.154 | 51.4416259152306 | 52.86637408476941 |
| S1 | Annual total logistic cost (CLP) | 6436777.98501701 | 6430922.84223919 | 6442633.12779483 |
| S1 | Unmet demand (units/year) | 10404.730020300378 | 10216.78395826535 | 10592.676082335403 |
| S2 | Stockout exposure (% item-days) | 0.2298483660130718 | 0.2264691042035355 | 0.2332276278226082 |
| S2 | Fill rate (%) | 98.77066367449136 | 98.7479337568743 | 98.79339359210844 |
| S2 | Urgent orders per year | 50.092 | 49.38868957475958 | 50.795310425240416 |
| S2 | Annual total logistic cost (CLP) | 6464060.431773335 | 6458492.527286223 | 6469628.336260446 |
| S2 | Unmet demand (units/year) | 9671.82844621694 | 9491.830434015406 | 9851.826458418476 |
| S3 | Stockout exposure (% item-days) | 0.1545176470588235 | 0.1517855459404189 | 0.1572497481772281 |
| S3 | Fill rate (%) | 99.0290799985235 | 99.00903833215496 | 99.04912166489204 |
| S3 | Urgent orders per year | 34.277 | 33.69146983318547 | 34.86253016681453 |
| S3 | Annual total logistic cost (CLP) | 6600041.926994868 | 6594340.026445844 | 6605743.827543891 |
| S3 | Unmet demand (units/year) | 7638.216872833204 | 7479.813353170522 | 7796.620392495886 |
| S4 | Stockout exposure (% item-days) | 0.028073202614379 | 0.0265575281215386 | 0.0295888771072195 |
| S4 | Fill rate (%) | 99.98603661565262 | 99.98465625615285 | 99.9874169751524 |
| S4 | Urgent orders per year | 6.807 | 6.465396531089669 | 7.148603468910332 |
| S4 | Annual total logistic cost (CLP) | 7488507.303313017 | 7482848.939459822 | 7494165.667166212 |
| S4 | Unmet demand (units/year) | 109.99432364557111 | 99.1063254290554 | 120.88232186208684 |
| S5 | Stockout exposure (% item-days) | 0.028073202614379 | 0.0265575281215386 | 0.0295888771072195 |
| S5 | Fill rate (%) | 99.98603661565262 | 99.98465625615285 | 99.9874169751524 |
| S5 | Urgent orders per year | 6.807 | 6.465396531089669 | 7.148603468910332 |
| S5 | Annual total logistic cost (CLP) | 7488507.303313017 | 7482848.939459822 | 7494165.667166212 |
| S5 | Unmet demand (units/year) | 109.99432364557111 | 99.1063254290554 | 120.88232186208684 |

Relative to S2, S3 reduces shortages and urgent orders with a modest increase in total cost. S4 and S5 achieve substantially fewer shortages and urgent orders, but at higher total cost. The goal-programming and lead-time-aware MILP allocations coincide in the reported run; therefore their simulated results are the same. These are portfolio trade-offs, not evidence that one policy is universally preferable.

![Figure 3. Mean portfolio KPIs and 95% confidence intervals by scenario.](figures/fig_kpi_bars.png)

*Figure 3. Mean portfolio KPIs and 95% confidence intervals by scenario.*

![Figure 4. Per-drug service-factor allocations under the paper rule and optimisation.](figures/fig_allocation.png)

*Figure 4. Per-drug service-factor allocations under the paper rule and optimisation.*

The stress analysis covers S0, S2, S3 and S5. Longer lead times and random long delays worsen service and increase urgent-order requirements, with the size of the effect depending on the policy. Sensitivity results for urgent-order lead time and the sustainability proxy factors are also generated; the tables are retained in results/tables for inspection.

*Table 10. Stress-test results for fill rate and urgent orders*

| Scenario | Stress variant | KPI | Mean | 95% CI low | 95% CI high |
|---|---|---|---|---|---|
| S0 | base | fill_rate | 97.16475331165933 | 97.14136732634684 | 97.18813929697178 |
| S0 | base | urgent_orders | 142.331 | 141.25244376854667 | 143.4095562314533 |
| S2 | base | fill_rate | 98.77066571151532 | 98.74793575488438 | 98.79339566814627 |
| S2 | base | urgent_orders | 50.094 | 49.39061951596044 | 50.79738048403957 |
| S3 | base | fill_rate | 99.0290799985235 | 99.00903833215496 | 99.04912166489204 |
| S3 | base | urgent_orders | 34.277 | 33.69146983318547 | 34.86253016681453 |
| S5 | base | fill_rate | 99.98603648655842 | 99.98465611448393 | 99.98741685863293 |
| S5 | base | urgent_orders | 6.807 | 6.465396531089669 | 7.148603468910332 |
| S0 | lt_x1.5 | fill_rate | 95.34324324496396 | 95.3130571178278 | 95.37342937210016 |
| S0 | lt_x1.5 | urgent_orders | 299.798 | 297.98239318478335 | 301.61360681521666 |
| S2 | lt_x1.5 | fill_rate | 92.85385247237748 | 92.80270992784372 | 92.90499501691124 |
| S2 | lt_x1.5 | urgent_orders | 303.955 | 302.17126517411106 | 305.7387348258889 |
| S3 | lt_x1.5 | fill_rate | 93.64148271864735 | 93.59204729361784 | 93.69091814367688 |
| S3 | lt_x1.5 | urgent_orders | 248.282 | 246.66838989846948 | 249.8956101015305 |
| S5 | lt_x1.5 | fill_rate | 98.2702011399351 | 98.24712497215098 | 98.2932773077192 |
| S5 | lt_x1.5 | urgent_orders | 103.874 | 102.73191747265898 | 105.016082527341 |
| S0 | delay_60d | fill_rate | 96.4295593242411 | 96.3901989605235 | 96.46891968795867 |
| S0 | delay_60d | urgent_orders | 205.562 | 203.59763737486875 | 207.52636262513127 |
| S2 | delay_60d | fill_rate | 96.91668577103324 | 96.838084641748 | 96.99528690031846 |
| S2 | delay_60d | urgent_orders | 135.615 | 133.46809166048985 | 137.76190833951017 |
| S3 | delay_60d | fill_rate | 97.4208528153916 | 97.35089212909118 | 97.49081350169205 |
| S3 | delay_60d | urgent_orders | 112.051 | 110.1313887572423 | 113.9706112427577 |
| S5 | delay_60d | fill_rate | 99.14412792239504 | 99.1112733910942 | 99.17698245369586 |
| S5 | delay_60d | urgent_orders | 67.502 | 65.94169752764445 | 69.06230247235554 |

![Figure 5. Fill rate under baseline and stressed lead-time conditions.](figures/fig_stress_fill_rate.png)

*Figure 5. Fill rate under baseline and stressed lead-time conditions.*

Changing K affects both the order quantity and ordering cost, and the optimiser is re-solved for each K level. The sensitivity table reports the resulting fill-rate and total-cost distributions; the uncertain interpretation of K should be resolved with the data owner before treating the cost ranking as a recommendation.

*Table 11. Sensitivity of service and total cost to ordering cost K*

| Scenario | K sensitivity | KPI | Mean | 95% CI low | 95% CI high |
|---|---|---|---|---|---|
| S0 | K_x0.5 | fill_rate | 96.5769256336597 | 96.55418684470162 | 96.59966442261778 |
| S0 | K_x0.5 | total_cost | 5288127.425535473 | 5284675.856767905 | 5291578.994303041 |
| S1 | K_x0.5 | fill_rate | 98.53810856140106 | 98.51751429823018 | 98.55870282457194 |
| S1 | K_x0.5 | total_cost | 4746113.7087011365 | 4742282.583733164 | 4749944.833669109 |
| S2 | K_x0.5 | fill_rate | 98.65809135923216 | 98.63888585640008 | 98.6772968620642 |
| S2 | K_x0.5 | total_cost | 4777759.67156216 | 4774014.522685439 | 4781504.820438881 |
| S3 | K_x0.5 | fill_rate | 98.883199972728 | 98.86578500944238 | 98.90061493601364 |
| S3 | K_x0.5 | total_cost | 4911870.644988206 | 4908063.276116319 | 4915678.013860093 |
| S4 | K_x0.5 | fill_rate | 99.98300232984128 | 99.9814394895056 | 99.98456517017696 |
| S4 | K_x0.5 | total_cost | 5788867.983909437 | 5784826.7691536285 | 5792909.198665246 |
| S5 | K_x0.5 | fill_rate | 99.98300232984128 | 99.9814394895056 | 99.98456517017696 |
| S5 | K_x0.5 | total_cost | 5788867.983909437 | 5784826.7691536285 | 5792909.198665246 |
| S0 | K_x1 | fill_rate | 97.16475331165933 | 97.14136732634684 | 97.18813929697178 |
| S0 | K_x1 | total_cost | 6987681.374270212 | 6982432.586564038 | 6992930.161976386 |
| S1 | K_x1 | fill_rate | 98.6774201137454 | 98.653677369239 | 98.70116285825183 |
| S1 | K_x1 | total_cost | 6436776.5089870775 | 6430921.494368845 | 6442631.52360531 |
| S2 | K_x1 | fill_rate | 98.77066571151532 | 98.74793575488438 | 98.79339566814627 |
| S2 | K_x1 | total_cost | 6464061.809196359 | 6458493.779716088 | 6469629.838676629 |
| S3 | K_x1 | fill_rate | 99.0290799985235 | 99.00903833215496 | 99.04912166489204 |
| S3 | K_x1 | total_cost | 6600041.863868959 | 6594339.959202504 | 6605743.768535415 |
| S4 | K_x1 | fill_rate | 99.98603648655842 | 99.98465611448393 | 99.98741685863293 |
| S4 | K_x1 | total_cost | 7488507.244510802 | 7482848.88226298 | 7494165.606758625 |
| S5 | K_x1 | fill_rate | 99.98603648655842 | 99.98465611448393 | 99.98741685863293 |
| S5 | K_x1 | total_cost | 7488507.244510802 | 7482848.88226298 | 7494165.606758625 |
| S0 | K_x5 | fill_rate | 98.40221944267851 | 98.38090014784925 | 98.42353873750784 |
| S0 | K_x5 | total_cost | 15619198.803255515 | 15601660.28017559 | 15636737.32633544 |
| S1 | K_x5 | fill_rate | 99.31452468412718 | 99.29678227437805 | 99.33226709387633 |
| S1 | K_x5 | total_cost | 15397544.918540183 | 15378899.49001962 | 15416190.347060746 |
| S2 | K_x5 | fill_rate | 99.37863229264408 | 99.3608076853092 | 99.39645689997896 |
| S2 | K_x5 | total_cost | 15376436.342159877 | 15357508.75002151 | 15395363.93429824 |
| S3 | K_x5 | fill_rate | 99.49788628283405 | 99.48195513849124 | 99.51381742717685 |
| S3 | K_x5 | total_cost | 15365459.378062014 | 15347073.589802723 | 15383845.166321304 |
| S4 | K_x5 | fill_rate | 99.98946242274415 | 99.98821868240452 | 99.99070616308384 |
| S4 | K_x5 | total_cost | 16172071.326936118 | 16154362.001810985 | 16189780.652061252 |
| S5 | K_x5 | fill_rate | 99.98946242274415 | 99.98821868240452 | 99.99070616308384 |
| S5 | K_x5 | total_cost | 16172071.326936118 | 16154362.001810985 | 16189780.652061252 |
| S0 | K_x25 | fill_rate | 98.96283469951194 | 98.94184445774948 | 98.9838249412744 |
| S0 | K_x25 | total_cost | 44530639.26484679 | 44453327.37359131 | 44607951.15610226 |
| S1 | K_x25 | fill_rate | 99.66144502221108 | 99.64884167018263 | 99.67404837423952 |
| S1 | K_x25 | total_cost | 44849227.09119963 | 44765941.00990421 | 44932513.172495045 |
| S2 | K_x25 | fill_rate | 99.67571129685032 | 99.66337710414923 | 99.6880454895514 |
| S2 | K_x25 | total_cost | 44730500.20836635 | 44646946.10121431 | 44814054.31551839 |
| S3 | K_x25 | fill_rate | 99.75312183642718 | 99.74235926885872 | 99.76388440399565 |
| S3 | K_x25 | total_cost | 43890546.3421094 | 43808459.058091 | 43972633.626127794 |
| S4 | K_x25 | fill_rate | 99.98990793063852 | 99.98869161522386 | 99.9911242460532 |
| S4 | K_x25 | total_cost | 43687359.322472215 | 43607467.37008541 | 43767251.27485902 |
| S5 | K_x25 | fill_rate | 99.98990793063852 | 99.98869161522386 | 99.9911242460532 |
| S5 | K_x25 | total_cost | 43687359.322472215 | 43607467.37008541 | 43767251.27485902 |

![Figure 6. Annual total cost across ordering-cost sensitivity levels.](figures/fig_sens_K_total_cost.png)

*Figure 6. Annual total cost across ordering-cost sensitivity levels.*

# 8 Discussion

From an Operations Research perspective, the optimisation makes the allocation trade-off explicit: a fixed safety-stock value can be redistributed toward drugs with higher expected shortage impact. The simulation indicates that lower unmet demand and fewer urgent orders can require higher holding and total logistics cost. The goal programme's service targets are policy choices, not clinical thresholds established by this dataset.

From a healthcare perspective, fewer stockout days and urgent purchases may support more reliable availability of oncology medicines. The model does not observe patient outcomes or treatment delays, so availability metrics cannot be interpreted as measured clinical benefit. The CO2 and waste results are linear proxies based on urgent orders avoided, not measured environmental impacts.

Important limitations include uncertain ordering-cost interpretation; incomplete free-text event matching; the mismatch between the June 2025 inventory snapshot and 2023-2024 demand; proxy assumptions for demand and urgent replenishment; and discrepancies between the source paper and dataset. The results are therefore a reproducible decision-support comparison, not a validated operational prescription.

# 9 Comparison with the original paper

The project reproduces pooled lead-time statistics and most dataset segment labels, but several published portfolio counts and item-level parameter values cannot be reconstructed from the supplied workbooks using the documented formulas. We report these differences rather than calibrating inputs to force agreement. The full discrepancy log is summarised below.

*Table 12. Summary of discrepancies between the paper, dataset, and recomputation*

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

# References

[1] F. Rojas and E. Castro, "Risk-Informed Data Analytics for Sustainable Pharmaceutical Supply: A Governance Framework for Public Oncology Hospitals," Systems, vol. 14, no. 4, p. 358, 2026, doi: 10.3390/systems14040358.

[2] F. Rojas, "Dataset and Code for Risk-Informed Data Analytics for Sustainable Pharmaceutical Supply: A Governance Framework for Public Oncology Hospitals," Zenodo, 2026. [Dataset]. doi: 10.5281/zenodo.18851842. Licence: CC BY 4.0.

# Appendix A - Assumptions log

*Table 13. Modelling assumptions (full statements)*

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
