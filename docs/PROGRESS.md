# PROGRESS LOG

Append-only log of project stages. Newest stage at the bottom.
Each entry: stage, what was done, checks passed/failed, open issues, commit.

| # | Stage | Status | Commit |
|---|-------|--------|--------|
| 0 | Setup | done | stage0 |
| 1 | Data | done | stage1 |
| 2 | Descriptive baseline | done | stage2 |
| 3 | Simulator | done | stage3 |
| 4 | Optimisation (our modification) | done | - |
| 5 | Comparison, figures, Excel | done | - |
| 6 | Paper draft | done | - |
| 7 | Final verification | done | - |

---

## Stage 0 - Inspect and set up

**Done**
- Inspected an empty git repository (`main`, no commits). Data found at `C:\ZenodoData`
  (16 files) and paper PDF at `%USERPROFILE%\Downloads\systems-14-00358.pdf`.
- Copied data to `data/raw/` (do not move) and the paper to `references/systems-14-00358.pdf`.
- Created the documented folder structure, `.gitignore`, `requirements.txt`.
- Created `.venv` with Python 3.11.9 and installed all dependencies.
- Verified the CBC solver: `pulp.listSolvers(onlyAvailable=True)` returns `['PULP_CBC_CMD']`
  (PuLP 3.3.2, which bundles CBC).

**Checks**
- PASS: all directories and files exist; `import orinv` works with `src/` on `sys.path`.
- PASS: CBC available.

**Open issues**
- Python 3.14 is also installed on the machine; 3.11 was chosen for wheel stability. Documented in README.

## Stage 1 - Data

**Done**
- `data_loading.py` reads the eight workbooks; all column names are mapped by POSITION
  because the two 12-month blocks share duplicate headers. Mojibake in the purchase
  register (`ÃCIDO...`) is repaired for matching.
- `preprocessing.py` builds `items.csv` (97 FO drugs), `lead_times.csv`,
  `lead_time_summary.csv`, `lead_times_by_item.json`, `events.csv`, `costs.json`,
  `exclusions.csv`, `event_match_log.csv`.
- Selection rule (`>=6` non-zero months, mean monthly > 0, `s_inst > 0`, `max_stock > 0`)
  keeps **90 of 97** drugs; 7 exclusions are listed in `results/tables/stage1_exclusions.csv`.
- Costs: K = 22,189.55 CLP/order ("Valor hora Hombre"), h = 31.562954 CLP/unit-year ("hi").

**Checks**
- PASS: 97 FO rows read.
- PASS: pooled lead-time statistics reproduce the brief exactly:
  CENABAST n=2677 mean 28.84 sd 9.04 median 29; LICITACION n=416 mean 36.35 sd 10.18 median 39.
- PASS: 9 COMPRA AGIL rows with Excel date serials discarded; 0 unmatched product names.
- PASS: all 97 FO codes map to a CENABAST generic code through Arsenal.

**Open issues**
- Free-text event matching: 33/54 complaints and 6/20 wastage rows matched; the rest refer to
  drugs outside the FO list or lack the strength needed to disambiguate (logged, not forced).

## Stage 2 - Paper's descriptive layer

**Done**
- `segmentation.py` recomputes ABC (80/95% cumulative value) and XYZ (CV 0.25/0.50).
  Agreement with the dataset's own labels: **88/90 items (97.8%)**. The two differences are
  on the AZ/CZ boundary (our A-threshold is slightly tighter than the sheet's).
- `lri.py` implements the five LRI components with 5th-95th percentile min-max scaling and
  the Z-class CV cap. Result: High 2, Medium 38, Low 50 items.
- `policy.py` implements `ss_paper`, `ss_lt_aware`, `reorder_point`, `eoq`, demand statistics
  and the three scenarios' (s,Q).
- `run_02` writes `results/tables/validation_*.csv` and `items_enriched.csv`.

**Checks**
- PASS: recomputed segment counts equal the sheet's (AX 9, AY 7, BX 12, BY 6, CX 9, CY 8) and
  differ from the paper's Table 4 (documented discrepancy D-01).
- PASS: headline drugs reproduce the sheet's values (Alectinib s=709.3, SS=354.7; Dexamethasone
  s=5889, SS=2944.5) but not the paper's (394/53 and 2923/92).
- PASS: EOQ values are ~2.8k / 3.4k / 7.0k, not the paper's reported 12,993 / 37,075 / 201,807.

**Open issues**
- The paper's Table 4 segment counts (AX23 AY20 AZ35...) cannot be reproduced from the dataset
  and are inconsistent with its own ABC definition. Kept as discrepancy D-01.

## Stage 3 - Simulator

**Done**
- `simulation.py`: vectorised daily (s,Q) simulator with empirical lead times, explicit order
  pipeline, backorders, urgent orders, holding/ordering costs, common random numbers across
  scenarios, chunked memory, and stress switches (lead-time multiplier, random delays).
- `kpis.py`: 95% CIs, paired differences, prioritised-subset KPIs, sustainability proxies,
  convergence curves.
- `run_03` evaluates S0 / S1 / S2 and writes `scenario_*.csv` plus `run_03_results.npz`.

**Checks**
- PASS: runtime 30 s for 1000 replications x 90 items x 425 days x 3 scenarios.
- PASS: paper's direction reproduces without tuning (S2 < S0 on stockouts, unmet units and
  urgent orders; S2 > S0 on fill rate).
- PASS: convergence curves flatten before 1000 replications.

**Open issues**
- Items whose institutional maximum stock is below their reorder point (3 items under S0,
  25 under S1) would degenerate into daily one-unit orders; the order-up-to level is raised to
  `s + EOQ` and flagged (assumption A-09). A no-guard sensitivity is reported in Stage 5.
- K is uncertain (staff hour cost); sensitivity K x {0.5, 1, 5, 25} is required in Stage 4.

## Stage 3b - Bug fix: CO2 / waste basis

**Done**
- The sustainability proxies were applied to the drop in unmet *units*. The paper applies them
  per *urgent order avoided*. kpis.sustainability now computes
  `(urgent_S0 - urgent_scenario) * factor`; config comments corrected; asserts added inside the
  function (self-comparison yields 0; value / factor equals the urgent-order difference).
- Regenerated `results/tables/scenario_sustainability.csv` from the stored per-replication arrays
  by re-running `run_03` (deterministic seed; all other tables bit-identical).

**Checks**
- PASS: both asserts fire correctly; scenario KPI and paired tables are unchanged.
- PASS: S2 vs S0 now 4,611.95 kg CO2 (95% CI 4,554.80-4,669.10) and 184.48 kg waste, versus
  the previous 631,289.73 kg / 25,251.59 kg.

**Open issues**
- The constants keep their `*_PER_UNIT_AVOIDED` names to avoid changing the config hash; their
  comments state that the factor is per urgent order.

## Templates

**Done**
- Template files created: optimization, goal_programming, scenarios, run_04, run_05, run_all,
  plotting, excel_export, the three test modules, the three notebooks, README, excel/README,
  paper/build_paper.py and paper/README.md.
- Every stub raises NotImplementedError; every module carries PURPOSE / INPUTS / OUTPUTS /
  DEPENDS ON / USED BY / OWNER and numbered TODOs. Nothing was implemented.

**Checks**
- PASS: all new Python modules import cleanly (syntax valid); notebooks parse as JSON.
- PASS: no existing source file modified (only docs/07_task_board.md and this log updated).

**Open issues**
- The requested TODO(BUG) comment in kpis.py was NOT added: the CO2/waste basis was already
  corrected in commit 644529c and the code now uses urgent orders, so the comment would be false.


## Stage 5 - Comparison, figures, Excel workbook

**Done**
- `run_05_compare_export.py` builds every `comparison_*.csv` from the npz arrays
  (kpis.summarise / paired_differences / subset / sustainability / fill-by-segment),
  copies the allocation table, and calls `plotting` (14 figures) and `excel_export`
  (workbook with a backup of any previous file).
- `run_06_stress.py` + `stress_sensitivity.py`: stress tests (base, lead time x1.5,
  5% chance of a 60-day delay) on S0/S2/S3/S5 and sensitivities (K x {0.5,1,5,25} with
  the optimiser re-solved per level, urgent lead time 2/3/7 days, sustainability factors).

**Checks**
- PASS: `python scripts/run_all.py --tests` runs stages 01-07 end to end (pytest 6.8 s,
  full pipeline 639 s) and stops on nothing.
- PASS: run_05 asserts S0/S2 CRN bit-identity between run_03 and run_04 npz arrays.

**Open issues**
- The stress script re-simulates the base variant, so its base rows can differ from
  `scenario_kpis.csv` in the 6th decimal (CRN chunking); both come from results and the
  paper rounds them to the same value.

## Stage 6 - Paper draft

**Done**
- `paper/build_paper.py` generates the full paper (`.docx` + `.md`, 21 tables, 6 figures,
  86 audited numbers). Sections 1-10, IEEE references and Appendices A-C: assumptions log,
  full model formulation (sets, parameters, MILP, goal programme) and a parameter table.
- Section 7 restructured: 7.1 baseline validation (segment agreement + headline drugs),
  7.2 scenario comparison (portfolio KPIs + paired differences vs S2), 7.3 stress,
  7.4 sensitivity (K + urgent lead time), 7.5 sustainability proxy. All result numbers
  are rounded per KPI but read verbatim from `results/tables/`.
- S4/S5 coincidence is stated only when the allocation table actually coincides
  (it does in the reported run).

**Checks**
- PASS: docx opens (python-docx: 184 paragraphs, 21 tables, 6 images); md and docx are
  regenerated together by one script.
- PASS: every printed number is either fetched through the audit Registry (recorded in
  `paper/numbers_used.json`) or read directly from a results table.

**Open issues**
- Author / course / instructor placeholders still need a human (B15).

## Stage 7 - Final verification

**Done**
- Found and fixed a stale-artifact problem: commit 3cc8b32 held pre-D-13 comparison /
  stress / sensitivity tables and a pre-D-13 paper, so the paper's Table 11 showed the old
  425-day exposure denominator while its own D-13 note claimed the corrected 365-day basis.
- Full regeneration via `scripts/run_all.py --tests`; every table, figure, workbook and
  both paper files rebuilt from `data/raw/` in one deterministic pass (seed 20260401).
- `run_07_verify_numbers.py` extended with a `[4/4]` check that recomputes
  `comparison_kpis`, `comparison_paired_vs_S0/S2` and `comparison_sustainability` from the
  npz arrays, so the comparison layer can no longer drift silently.

**Checks**
- PASS: `python scripts/run_07_verify_numbers.py` exits 0: zero mismatches across stage-3,
  stage-4, convergence and comparison tables; exposure denominator asserted (365 days).
- PASS: `python -m pytest tests/` (all test modules) passes.
- PASS: Table 11 now shows S0 exposure 0.817% (was 0.702%), consistent with D-13.

**Open issues**
- Human items from `docs/REVIEW_CHECKLIST.md` remain: Zenodo author names in
  `references.bib`, the K unit question, and the author/course/instructor placeholders.

## Stage 7 - addendum (2026-11-25)

- Title block filled in: authors Alyaa Abdelghani and Sohaila Aly, instructors Dr. Reeham
  Hussein and Eng. Shaimaa Ahmed (course unchanged). Appendices A-C now precede the
  References section, which is the last section of the paper. Regenerated docx + md.
- Remaining human items: Zenodo dataset author names in `references.bib` (item 1 of
  `docs/REVIEW_CHECKLIST.md`), the K-unit question, and the final review pass.
