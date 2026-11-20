# ASSUMPTIONS LOG

Every modelling assumption, with its ID, statement, reason, alternative considered, and how
its impact was (or will be) tested. Assumptions are numbered A-01, A-02, ... and referenced
from the code comments.

---

### A-01 - The Zenodo dataset is ground truth; the paper supplies the method only
**Statement.** All inputs come from `data/raw/`. The paper's reported numbers are used for
comparison only, never as targets.
**Reason.** The brief makes the dataset authoritative and forbids tuning.
**Alternative.** Calibrate parameters to match the paper. Rejected: it would manufacture agreement.
**Sensitivity.** Not applicable - it is a rule, not a parameter.

### A-02 - Lead time is the empirical waiting time of each purchase record
**Statement.** The lead time of a replenishment is drawn from the observed distribution of
`Tiempo de espera` (CENABAST + LICITACION). The stock sheet's `Tiempo prom. entrega` column
(30 days on every row) is a placeholder and is **not** used.
**Reason.** The column is constant, so it carries no information; the purchase register has
2,677 + 416 real observations that reproduce the published pooled statistics exactly.
**Alternative.** Use the 30-day placeholder. Rejected: constant and demonstrably not empirical.
**Sensitivity.** Stress test with all lead times x1.5 and with random +60-day delays (Stage 4).

### A-03 - Ordering cost K = 22,189.55 CLP **per order** (UNCERTAIN)
**Statement.** K is the "Valor hora Hombre" of the procurement workbook.
**Reason.** It is the only single-order number in the workbook; the full tender process costs
7,122,847 CLP for 321 staff-hours, i.e. about 22,190 CLP per hour. The paper most plausibly
used this value.
**Alternative.** K = 7,122,847 (cost of one full tender) - that is the cost of *one* tender
process, not of one replenishment order, and would make ordering dominate everything.
**Sensitivity.** K x {0.5, 1, 5, 25} (Stage 4). Because K drives the EOQ and the ordering cost,
this is the single most important uncertainty in the model.

### A-04 - Holding cost h = 31.562954 CLP per unit per year
**Statement.** Taken verbatim from the finance workbook (`hi`).
**Reason.** Only available figure; it is per **unit**, not a percentage of value.
**Alternative.** Percentage-of-value holding cost. Rejected: would require inventing a rate.
**Sensitivity.** Not varied (the brief fixes h). Consequence: holding cost is small relative to
the value of the inventory, so total-cost comparisons are dominated by ordering cost.

### A-05 - Per-item lead-time sample rule
**Statement.** An item uses its own CENABAST/LICITACION observations when it has at least 5;
otherwise the pooled empirical distribution of its dominant channel; otherwise the pooled
distribution of all channels. Pooled distributions use the whole hospital history (all drugs).
**Reason.** 5 observations is the minimum needed for a meaningful CV; pooling keeps the
distribution empirical instead of assuming normality.
**Alternative.** Always pool; or fit a distribution. Pooling loses item information, fitting
adds an assumption.
**Sensitivity.** Items using a pooled distribution are listed (`lt_source` column) - 16 of 90.

### A-06 - Free-text event matching
**Statement.** Complaints and wastage rows are matched to drugs by (1) exact normalised
molecule name, (2) unique molecule with strength disambiguation, (3) unique containment,
(4) difflib ratio >= 0.85 on molecule names. Unmatched or ambiguous rows are **not** assigned.
**Reason.** The registers are free text with inconsistent formats (brand names, missing strengths).
**Alternative.** Force every row onto the nearest drug. Rejected: it fabricates events.
**Sensitivity.** Full match log in `data/processed/event_match_log.csv`; the humans must review
the 9 ambiguous/multi-strength cases listed in `docs/REVIEW_CHECKLIST.md`.

### A-07 - Demand statistics for Z-class drugs
**Statement.** For XYZ class Z, `D = median(monthly)/30` and
`sigma_month = (P80 - median)/0.84` (then `sigma_d = sigma_month / sqrt(30)`).
For X/Y, sample mean and standard deviation of the 24 monthly totals.
**Reason.** Directly from the paper's method: the sample mean of a Z item is dominated by a few
spikes, so the median is a more stable central estimate.
**Alternative.** Use sample mean/std for every item. That is scenario S1.
**Sensitivity.** S1 vs S2 quantifies the effect of this choice.

### A-08 - Zero median month for Z-class drugs
**Statement.** If the median monthly demand is zero, the mean monthly demand is used instead.
**Reason.** Without the fallback the policy mean would be zero while the simulated demand is
not, producing a stream of one-unit orders (observed and fixed during development).
**Alternative.** Exclude such items. Rejected: they are legitimate, low-frequency oncology drugs.
**Sensitivity.** 4 items affected; they are small-demand items.

### A-09 - Order-up-to level must exceed the reorder point
**Statement.** In the fill-to-max scenarios (S0, S1) the order-up-to level is
`max(max_stock, s + EOQ)`. This only binds when the institutional maximum stock is below the
reorder point (3 items under S0, 25 under S1).
**Reason.** An (s,S) rule with S <= s degenerates into a one-unit order every day, which is an
artefact of inconsistent data (e.g. Tamoxifen has `Stock Máximo` = 9,000 but a reorder point of
24,500 and an on-hand stock of 56,490).
**Alternative.** Keep the degenerate rule and report it. Rejected as the primary specification
because it would dominate portfolio costs; the unguarded variant is still simulated as a
sensitivity (S0_raw) so the effect can be seen.
**Sensitivity.** S0_raw vs S0 in `results/tables/sensitivity_*.csv`.

### A-10 - Initial inventory and pipeline
**Statement.** On-hand inventory starts at `Stock a Junio 2025`; no orders are in transit at
day 0. A 60-day warm-up precedes the 365-day evaluation window.
**Reason.** The stock snapshot has no pipeline information; the warm-up lets the pipeline fill.
**Alternative.** Start with an empty pipeline but evaluate from day 1 - biases the first month.

### A-11 - Demand process
**Statement.** Every 30 days each (replication, item) draws one of the 24 observed monthly
totals; daily demand is Poisson with mean `month_total/30`.
**Reason.** Preserves the observed seasonality and lumpiness without inventing a distribution.
**Alternative.** Fit a negative binomial per item. Adds an assumption and parameters.

### A-12 - Urgent orders
**Statement.** Urgent orders are enabled in every scenario: when backorders exist and no urgent
order is outstanding, an order of `backorders + D*3` units is placed with a fixed 3-day lead
time. Their premium is 0 CLP by default (no data).
**Reason.** The paper's simulation includes urgent orders in every scenario; no cost data exist.
**Alternative.** Charge a premium. Sensitivity on the urgent lead time (2, 3, 7 days) is reported.
**Sensitivity.** `URGENT_LT_DAYS` in {2, 3, 7}.

### A-13 - Priority subset
**Statement.** The "prioritised subset" is High LRI, plus Medium LRI with dPR >= 0.40
(`dpr` is a fraction in the sheet).
**Reason.** It is the paper's own prioritisation rule.
**Sensitivity.** Not varied; the subset is reported as an additional view, not as the main result.

### A-14 - Sustainability proxies
**Statement.** The factors are per **urgent order avoided**, not per unit of demand:
CO2 avoided = `(urgent_orders_S0 - urgent_orders_scenario) * 50 kg` and waste avoided = the same
difference `* 2 kg`. Both factors are the paper's proxies, not measurements.
**Reason.** The dataset contains no environmental measurements. The paper defines the factors
against the reduction in urgent orders.
**Sensitivity.** +/-50% on both factors (Stage 5).
**History.** An earlier implementation applied the factors to the drop in unmet *units*, which
overstated CO2 avoided by roughly 137x (631,290 kg instead of 4,612 kg for S2 vs S0). Corrected.

### A-15 - Simulation size
**Statement.** 1,000 replications, 60-day warm-up, 365 evaluation days, fixed seed 20260401.
**Reason.** 1,000 replications satisfy the brief's N >= 1000 and take about 30 s.
**Sensitivity.** Convergence curves are produced for fill rate and stockout exposure.

### A-16 - Fixed random streams across scenarios
**Statement.** Demand and lead-time uniforms are generated once per replication chunk and shared
by all scenarios (common random numbers). Each policy still draws a lead time only when it
places an order, so the same uniform may be used on different days by different policies.
**Reason.** CRN makes paired differences far more precise.
**Sensitivity.** The pairing is validated by the tests (identical demand across scenarios).

### A-17 - Costs annualised on 365 evaluation days
**Statement.** Holding cost accrues at h/365 per unit-day; ordering cost K per order; the
evaluation window is one year, so no rescaling is applied.
**Reason.** Keeps units consistent (CLP/year).
