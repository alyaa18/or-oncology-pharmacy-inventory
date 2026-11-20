# PAPER SUMMARY (method only)

**Reference.** F. Rojas and E. Castro, "Risk-Informed Data Analytics for Sustainable
Pharmaceutical Supply: A Governance Framework for Public Oncology Hospitals",
*Systems* 2026, 14(4), 358, doi:10.3390/systems14040358.

This summary records **what the paper does**, so that our reproduction has an auditable
specification. It deliberately contains no numbers from the paper except where the brief quotes
them for comparison; those live in `docs/05_discrepancy_log.md`.

---

## 1. Problem

A public oncology hospital buys essential medicines through national frameworks (CENABAST) and
tenders (LICITACION). Demand is lumpy, lead times are variable, and stockouts interrupt
chemotherapy. The paper proposes a data-analytics governance framework that turns routine
purchasing records into risk-informed replenishment decisions, and argues that better inventory
decisions also reduce waste and therefore the environmental footprint of the supply chain.

## 2. Method (four layers)

### 2.1 Segmentation: ABC-XYZ
- **ABC** by annual consumption value: class A about 70-80% of cumulative value, B 15-25%,
  C 5-10%. We implement A <= 80%, B <= 95%, C the rest.
- **XYZ** by coefficient of variation of monthly demand: X < 0.25, Y 0.25-0.50, Z > 0.50.

### 2.2 Logistic Risk Index (LRI)
Five components, each scaled to [0,1] with a percentile min-max, weighted:

    LRI = 0.25 f(dPR) + 0.20 g(CV) + 0.05 h(LTVar) + 0.25 e(Events) + 0.25 c(ABCXYZ)

- `f(dPR)`: relative difference between the institutional reorder point and the data-based one.
- `g(CV)`: demand variability; for Z-class items the CV contribution is capped at its median so
  that variability alone cannot dominate.
- `h(LTVar)`: lead-time variability (CV of the item's own lead times).
- `e(Events)`: count of shortfalls, complaints and wastage mentions.
- `c(ABCXYZ)`: ABC score (A=1, B=0.5, C=0) and XYZ score (X=0, Y=0.5, Z=1), averaged.

Tiers: High >= 0.70, Medium 0.40-0.69, Low < 0.40.

### 2.3 Policy parameters
- Daily demand `D`, its standard deviation `sigma_d`, mean lead time `L`:
  `SS = Z * sigma_d * sqrt(L)`, `s = D*L + SS`, `Q = sqrt(2*K*Da/h)`, base `Z = 1.65`.
- Segment/LRI mapping (paper section 2.1.3): AX/AY/BX get a higher service factor
  (95-97.5%); AZ/BZ/CZ with High LRI get conservative buffers; CX/CY with Low LRI run routine
  service levels with bounded maximums.

### 2.4 Simulation
Daily, with empirical lead times, an explicit order pipeline, backorders,
`IP = on-hand + on-order - backorders`, at least 1,000 replications per scenario, 95%
confidence intervals, and KPIs: stockout exposure (% days), fill rate, mean replenishment delay,
urgent orders per year, holding cost, total cost, plus CO2 avoided (50 kg per urgent order
avoided) and waste avoided (2 kg per urgent order avoided).

Scenarios: **Baseline** (institutional parameters), **Adjusted** (new s and SS, same ordering
rule), **Risk-informed** (s,Q plus LRI rules).

## 3. What we reproduce vs what we add

| Layer | Reproduced | Our contribution |
|---|---|---|
| ABC-XYZ | yes | reported disagreement with the paper's Table 4 |
| LRI | yes (weights, cap, tiers) | - |
| (s,Q) parameters | yes | lead-time-aware safety stock variant (S5) |
| Simulation | yes (S0, S1, S2) | same engine for S3, S4, S5; stress and sensitivity |
| Optimisation | **no - the paper has none** | MILP service-factor allocation (S3, S5) and goal programming (S4) |
