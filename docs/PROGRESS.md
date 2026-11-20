# PROGRESS LOG

Append-only log of project stages. Newest stage at the bottom.
Each entry: stage, what was done, checks passed/failed, open issues, commit.

| # | Stage | Status | Commit |
|---|-------|--------|--------|
| 0 | Setup | done | stage0 |
| 1 | Data | done | stage1 |
| 2 | Descriptive baseline | done | stage2 |
| 3 | Simulator | done | stage3 |
| 4 | Optimisation (our modification) | in progress | - |
| 5 | Comparison, figures, Excel | pending | - |
| 6 | Paper draft | pending | - |
| 7 | Final verification | pending | - |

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

