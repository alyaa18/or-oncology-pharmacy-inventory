# REVIEW CHECKLIST - what the humans must verify before submitting

This project was built by an AI assistant from the brief. Everything that could be computed from
the data was computed; everything that could not is listed here. **Do not submit before walking
through this list.**

## 1. Blocking items (must be resolved by a human)

- [ ] **Dataset authorship.** `references/references.bib` deliberately omits the Zenodo author
      names. Copy them from https://doi.org/10.5281/zenodo.18851842.
- [ ] **K uncertainty.** The ordering cost K = 22,189.55 CLP is the staff cost *per hour* from
      `Costos de proceso de compra.xlsx`, not a documented per-order cost. Read
      `results/tables/sensitivity_K.csv`: if the ranking of scenarios changes with K, say so.
- [ ] **`Stock Máximo` semantics.** For 3 items the sheet's maximum stock is below its reorder
      point (Tamoxifen: 9,000 vs 24,500, on-hand 56,490). We imposed the guard of assumption
      A-09. Confirm with the hospital data owner whether `Stock Máximo` is an order-up-to level
      at all.
- [ ] **Free-text event matching.** Review `data/processed/event_match_log.csv`. Nine rows are
      flagged `ambiguous_multi` (mostly Lenvatinib/Lenalidomide without strength) and were left
      unassigned; two Sunitinib complaints (37.5 mg) were assigned to the 50 mg presentation
      because it is the only one in the FO list.
- [x] **Author / course / doctor placeholders** in `paper/mini_research_paper.docx`.
      Filled 2026-11-25: authors Alyaa Abdelghani and Sohaila Aly; instructors
      Dr. Reeham Hussein and Eng. Shaimaa Ahmed; course Operations Research in Healthcare.

## 2. Numbers to cross-check against `results/`

- [ ] Every number in the paper is loaded programmatically from `results/`; run
      `python scripts/run_07_verify_numbers.py` and confirm it reports 0 mismatches.
- [ ] Segment counts: our recomputation agrees with the *sheet* for 88/90 items, and disagrees
      with the paper's Table 4. This is reported, not hidden (discrepancy D-01).
- [ ] Headline drugs: Alectinib and Dexamethasone s/SS differ from the paper by an order of
      magnitude (D-02, D-03). Verify you are comfortable presenting this as a reproduction
      finding.
- [ ] EOQ values are 3-30x smaller than the paper's (D-07). The K x 25 sensitivity is the
      evidence that K cannot explain the gap.

## 3. Method choices that a reviewer may challenge

- [ ] LRI percentile scaling is computed on the 90 modelled items, not on all 97
      (`docs/00_decisions_and_questions.md`, decision 5).
- [ ] The Z-class CV cap uses the median CV of the modelled portfolio (0.4118), because the
      paper does not say which population defines the cap (decision 6).
- [ ] `dpr` is treated as a fraction. The sheet's header says "(%)" but values range from -0.87
      to 6.36 (decision 7).
- [ ] Urgent-order premium is 0 CLP (no data). Urgent lead time of 3 days is assumed.
- [ ] The sustainability proxies (50 kg CO2 and 2 kg waste per **urgent order avoided**) are the
      paper's, not measured here.
- [ ] Initial inventory is the June-2025 snapshot while demand comes from 2023-2024; the two are
      not contemporaneous.

## 4. Computational shortcuts taken

- [ ] 1,000 replications (the minimum the brief allows). Convergence curves are in
      `results/figures/fig_convergence.png` and are flat before 1,000.
- [ ] The simulator uses a Poisson block bootstrap, not the paper's (unstated) demand process.
- [ ] The MILP is solved to a 0.1% relative gap (`PULP_CBC_CMD(gapRel=0.001)`).
- [ ] Stress tests run on S0, S2, S3 and S5 only (not S1/S4).

## 5. Things that failed or are incomplete

- [ ] The paper's Table 4, Table 6 total and "28 evaluated drugs" statement could not be
      reproduced (D-01, D-05, D-06). This is a finding, not a bug.
- [ ] 20 of 54 complaints and 14 of 20 wastage rows could not be matched to an FO drug (they
      refer to drugs outside the oncology list or lack a strength). They contribute no events.
- [ ] The Excel workbook's live formulas use the same parameters as the Python code but are not
      automatically verified against it; open the file and check the EOQ and s columns.

## 6. Submission package

- [ ] `paper/mini_research_paper.docx` and `.md` are in sync (regenerate both with
      `python paper/build_paper.py`).
- [ ] `references/systems-14-00358.pdf` included as the reference paper.
- [ ] `README.md` run instructions tested on a clean environment.
- [ ] Git history contains the staged commits; nothing has been pushed.
