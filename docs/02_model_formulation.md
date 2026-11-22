# MODEL FORMULATION

Notation, the baseline (s,Q) model, and our MILP / goal-programming extension.
All symbols are implemented in `src/orinv/`.

---

## Sets and indices

| Symbol | Meaning |
|---|---|
| `I` | drugs in the modelled portfolio (90) |
| `K` | service-factor menu, `z_k` in {1.04, 1.28, 1.65, 1.96, 2.05, 2.33} |
| `t` | days, `t = 1..T` (`T = 60 + 365`) |

## Parameters

| Symbol | Meaning | Source |
|---|---|---|
| `D_i` | mean daily demand | `policy.demand_statistics` |
| `sigma_d,i` | daily demand standard deviation | idem |
| `L_i`, `sigma_L,i` | mean and sd of lead time | empirical purchase records |
| `p_i` | unit price (CLP) | `Precio Prom Pond` |
| `Da_i` | annual demand = 12 x mean monthly demand | idem |
| `K` | ordering cost per order (CLP) | 22,189.55 |
| `h` | holding cost per unit-year (CLP) | 31.562954 |
| `w_i` | priority weight = `abc_weight_i * (1 + LRI_i)` with A=3, B=2, C=1 | derived |
| `N_i` | orders per year = `Da_i / Q_i` | derived |
| `sigma_i` | std of demand over the replenishment cycle = `sigma_d,i * sqrt(L_i)` | derived |
| `G(z)` | standard normal loss function `phi(z) - z(1 - Phi(z))` | scipy |
| `ES_ik` | expected shortage per cycle = `sigma_i * G(z_k)` | derived |

## Baseline (paper) model - scenario S2

For each item `i` with service factor `z_i` from the segment/LRI mapping:

    SS_i = z_i * sigma_d,i * sqrt(L_i)
    s_i  = D_i * L_i + SS_i
    Q_i  = sqrt(2 * K * Da_i / h)

Decision rule each day: if `IP_it <= s_i`, order `Q_i`; when an order arrives, backorders are
served first. `IP = on-hand + on-order - backorders`.

## Our modification 1 - service-factor allocation MILP (S3, S5)

The paper fixes `z_i` by a lookup table. We instead choose `z_i` from the menu to minimise
expected shortage-weighted risk subject to keeping the safety-stock **value** within the value
the paper's rule already commits:

    min  sum_i sum_k w_i * N_i * ES_ik * x_ik
    s.t. sum_k x_ik = 1                     for all i        (one service factor per item)
         sum_i sum_k p_i * z_k * sigma_i * x_ik <= B        (budget)
         x_ik in {0,1}

with budget `B = sum_i p_i * z_i^S2 * sigma_i`, i.e. the value of the paper's own safety stock,
so the comparison is budget-neutral. All monetary quantities are scaled to millions of CLP
before solving (CBC conditioning).

- **S3** uses the paper-faithful `sigma_i = sigma_d,i * sqrt(L_i)`.
- **S5** uses the lead-time-aware variance `sigma_i^2 = L_i * sigma_d,i^2 + D_i^2 * sigma_L,i^2`.
- Assertions: the S2 assignment is feasible and the MILP objective is <= the S2 objective.

## Our modification 2 - goal programming (S4)

S4 uses the **lead-time-aware uncertainty basis** (as S5):
`sigma_i = sqrt(L_i * sigma_d,i^2 + D_i^2 * sigma_L,i^2)`, and the budget is the S2
safety-stock value under that same basis, `B = sum_i p_i z_i^S2 sigma_i`.

Deviations `d1-, d2-, d3+` (all >= 0):

    G1:  fill rate of A-class items      >= 0.97   ->  sum_{i in A} D_i*(1 - ES_i/Q_i) + d1- >= 0.97 * sum_{i in A} D_i
    G2:  overall fill rate               >= 0.95   ->  sum_i D_i*(1 - ES_i/Q_i) + d2- >= 0.95 * sum_i D_i
    G3:  safety-stock value              <= B      ->  sum_i p_i*z_i*sigma_i - d3+ <= B

Two weight sets are solved and both reported:
- **W1 (balanced):** minimise `100*d1-/target1 + 100*d2-/target2 + d3+/B`.
- **W2 (service-first):** minimise `1000*d1-/target1 + 500*d2-/target2 + d3+/B`.
The first becomes scenario S4; the second is reported as a sensitivity.

With EOQ-sized cycles the expected per-cycle fill rates are ~99.8%, so the three goals
are typically met with **zero deviation**, leaving many optimal allocations. Both weight
sets therefore carry a **lexicographic tie-breaker**, adding
`1e-6 * sum_i sum_k w_i * N_i * ES_ik * x_ik` (the S3/S5 objective, on the same lt-aware
basis) to the deviation objective. Among zero-deviation solutions the solver then
deterministically selects the allocation with the smallest weighted expected shortage
(service goes to high-risk / high-weight items first) instead of an arbitrary vertex; the
coefficient is small enough that it can never outweigh a real goal deviation. In code the
term is realised as an **exact two-stage lexicographic solve** (stage 1 minimises the
weighted deviations; stage 2 holds them at that optimum and minimises the shortage term),
because CBC's cutoff granularity (~1e-7) cannot resolve differences of the 1e-6-scaled term
in a single pass.

The safety factor is again chosen from the menu: `z_i = sum_k z_k x_ik`, `sum_k x_ik = 1`,
`x_ik in {0,1}`.

## Turning a solution into a policy and evaluating it

Every solution is mapped to `s_i = D_i*L_i + z_i*sigma_i`, `Q_i = EOQ_i` and simulated in the
**same** engine with the **same** common random numbers as S0/S1/S2, so differences are paired.

## KPIs

`stockout exposure` (% item-days with unmet demand), `fill rate` (units served immediately /
units demanded), `mean replenishment delay` (realised lead time of regular orders),
`urgent orders per year`, `annual holding cost`, `annual ordering cost`,
`annual total logistic cost`, `unmet units`, plus CO2 and waste avoided relative to S0.
