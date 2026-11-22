# DISCREPANCY LOG

Every place where the paper, the dataset, or our recomputation disagree. Nothing here is
"fixed" by tuning: values are recomputed from the dataset and reported.

Legend: **Paper** = value printed in [1]; **Sheet** = value stored in the dataset workbook;
**Ours** = value recomputed by this project.

---

## D-01 - ABC-XYZ segment counts (paper Table 4)

| Segment | Paper | Sheet (all 97 FO drugs) | Ours (90 selected items) |
|---|---|---|---|
| AX | 23 | 9 | 9 |
| AY | 20 | 7 | 7 |
| AZ | 35 | 4 | 3 |
| BX | 10 | 12 | 12 |
| BY | 6 | 6 | 6 |
| BZ | - | 13 | 11 |
| CX | - | 9 | 9 |
| CY | - | 8 | 8 |
| CZ | - | 29 | 24 |
| Other | 3 | - | - |
| **Total** | **97** | **97** | **90** |

**Reading.** The sheet's own labels are reproducible: recomputing ABC (80%/95% cumulative value)
and XYZ (CV 0.25/0.50) reproduces the sheet for 88 of 90 selected items (97.8%); the two
differences are one AZ/CZ boundary swap caused by the exact A-threshold. The paper's Table 4
(78 A-class items out of 97) is incompatible with any 80/20 ABC rule and cannot be reproduced.
**Consequence.** All results use the dataset's labels (`abc`, `xyz`); the paper's counts are
reported as non-reproducible.

## D-02 - Alectinib (paper: s = 394, SS = 53)

| Quantity | Paper | Sheet | Ours |
|---|---|---|---|
| Reorder point s | 394 | 709.3 | 966.7 |
| Safety stock SS | 53 | 354.7 | 536.0 |
| Segment | - | AZ | AZ |
| LRI tier | - | - | High (0.767) |
| z used (S2) | - | - | 2.05 |
| EOQ | - | - | 2,768 |

**Reading.** The sheet's `Stock de seguridad recalculado` (354.7) is about 0.76 months of demand,
not `Z*sigma_d*sqrt(L)`. Our SS uses the empirical lead time (28.84 days) and the Z-class demand
proxy, giving 536. The paper's 53 is two orders of magnitude below the sheet's own value.
**Consequence.** The paper's s/SS values are not reproducible from the dataset; ours are
consistent with the formulas and the data.

## D-03 - Dexamethasone 4 mg (paper: s = 2923, SS = 92)

| Quantity | Paper | Sheet | Ours |
|---|---|---|---|
| Reorder point s | 2,923 | 5,889 | 3,378.1 |
| Safety stock SS | 92 | 2,944.5 | 587.1 |
| Segment | - | BX | BX |
| z used (S2) | - | - | 1.96 |
| EOQ | - | - | 7,011 |

**Reading.** Our reorder point (3,378) is much closer to the paper's 2,923 than the sheet's
5,889, which is reassuring for the lead-time term; the safety stocks still differ by an order of
magnitude (587 vs 92).

## D-04 - Segment labels of two headline drugs

| Drug | Paper | Sheet | Ours |
|---|---|---|---|
| Lenalidomide 25 mg | AY | BY | BY |
| Temozolomide 140 mg | AZ | BZ | BZ |

**Reading.** Reproducible from the sheet; not from the paper.

## D-05 - Paper Table 6 sums to 91, not 97
The paper's reported total is internally inconsistent with its own item count. Nothing to
recompute; noted for the humans.

## D-06 - "28 evaluated drugs" vs 3 drugs in Tables 8-9
The paper states 28 evaluated drugs but only shows three in its results tables. We evaluate all
90 selected drugs and report portfolio plus prioritised-subset KPIs.

## D-07 - EOQ values are not reproducible

| Source | EOQ values |
|---|---|
| Paper | 12,993 / 37,075 / 201,807 |
| Ours (Alectinib / Lenalidomide 25 mg / Dexamethasone 4 mg) | 2,768 / 3,370 / 7,011 |

**Reading.** With K = 22,189.55 and h = 31.562954 and the sheet's annual consumptions, the EOQ
formula gives values roughly 3-30x smaller than the paper's. Reproducing 201,807 would require a
K around 25x larger (hence the K x 25 sensitivity) or a different annual demand basis.

## D-08 - The sheet's safety stock equals about one month of demand
`ss_sheet / mean_monthly` has median 1.01 (IQR 0.91-1.09) across the 90 selected items. It is
therefore not `Z*sigma_d*sqrt(L)` as in the paper's method, but simply one month of consumption.

## D-09 - Lead time column is a placeholder
`Tiempo prom. entrega (días)` equals 30 for every one of the 97 rows. It cannot be a measured
lead time, so the empirical purchase register is used instead (A-02). For reference, the
empirical means are 28.8 days (CENABAST, n=2,677) and 36.4 days (LICITACION, n=416).

## D-10 - Institutional maximum stock can be below the reorder point
For 3 items (`EXEMESTANO 25 MG`, `ANASTRAZOL 1 MG`, `TAMOXIFENO 20 MG`) the sheet's
`Stock Máximo` is *below* `Punto de repo` (e.g. Tamoxifen: max 9,000 vs s 24,500), and the
recorded stock (56,490) is far above both. The fill-to-max rule degenerates for them; handled by
assumption A-09 and quantified by the S0_raw sensitivity.

## D-11 - Discrepancy check: what does reproduce exactly
For transparency, these dataset columns are reproduced by our recomputation without error:
- `Consumo Promedio mensual` = mean of the 24 monthly values (max abs diff 0.0).
- `DST 2023-2024` = standard deviation of the 24 monthly values with `ddof=1` (max abs diff 0.0).
- `Valor Consumo Anual 2023-24` = annual consumption x weighted price (max rel diff 0.0).
- Pooled lead-time statistics: CENABAST n=2,677 mean 28.84 sd 9.04 median 29;
  LICITACION n=416 mean 36.35 sd 10.18 median 39 (exact).

## D-12 - Internal correction: CO2 / waste basis (our bug, not the paper's)

Our first implementation multiplied the reduction in **unmet units** by the paper's factors,
which are defined **per urgent order avoided**. Corrected:

| Quantity (S2 vs S0) | Earlier (wrong) | Corrected |
|---|---|---|
| CO2 avoided | 631,289.73 kg | 4,611.95 kg (95% CI 4,554.80-4,669.10) |
| Waste avoided | 25,251.59 kg | 184.48 kg (95% CI 182.19-186.76) |
| S1 CO2 avoided | 594,644.65 kg | 4,508.85 kg (95% CI 4,451.67-4,566.03) |
| S1 waste avoided | 23,785.79 kg | 180.35 kg (95% CI 178.07-182.64) |

**Reading.** Our earlier CO2 figure of 631,290 kg was a bug; corrected. The paper's definition is
`(urgent_orders_S0 - urgent_orders_scenario) * factor`. The direction of the finding is
unchanged - fewer urgent orders still means lower emissions - but the magnitude is about 137
times smaller.

## D-13 - Internal correction: stockout exposure denominator (our bug, not the paper's)

`stockout_exposure` was normalised by `n_items * (warm-up + evaluation days)` = 90 x 425
item-days, but stockout item-days are only counted during the 365-day evaluation window
(after the 60-day warm-up), so every exposure was deflated by 425/365 (~16.4%). Fixed in
`src/orinv/simulation.py` (divide by `n_items * EVAL_DAYS`, matching `kpis.subset_kpis`).
Random streams are unchanged, so all other KPIs are bit-identical; only exposure scales.

| Scenario | Earlier (wrong, /425) | Corrected (mean, 95% CI, /365) |
|---|---|---|
| S0 | 0.702 | 0.817 (0.811-0.824) |
| S1 | 0.239 | 0.279 (0.275-0.283) |
| S2 | 0.230 | 0.268 (0.264-0.272) |
| S3 | 0.155 | 0.180 (0.177-0.183) |
| S4 / S5 | 0.028 | 0.033 (0.031-0.035) |

**Reading.** All scenario rankings, paired-difference significance and paper-direction checks
are unchanged; the absolute exposure levels rise by the constant factor 425/365. Verified by
`scripts/run_07_verify_numbers.py`, which re-derives exposure from `stockout_days_item` and
asserts the evaluation-days denominator.
