# DECISIONS AND OPEN QUESTIONS

Decisions taken where the brief left a choice, with the reason. Open questions are listed at
the end and are mirrored in `docs/REVIEW_CHECKLIST.md`.

## Decisions

| # | Decision | Reason |
|---|---|---|
| 1 | Python 3.11 virtual environment | All wheels (pandas, numpy, scipy, PuLP) install cleanly; Python 3.14 is also installed but was not needed |
| 2 | Duplicate detection: files are written fresh by the pipeline | `data/processed/` is regenerable and git-ignored; no source file is ever overwritten |
| 3 | ABC thresholds 80% / 95% cumulative value | Standard 80/20 rule; reproduces the sheet's labels for 88/90 items |
| 4 | XYZ thresholds 0.25 / 0.50 | Paper section 2.1.1 (verbatim) |
| 5 | LRI percentile scaling on the 90 selected items (not on all 97) | The scaled components are only meaningful for the modelled portfolio; the 7 excluded items never enter a policy |
| 6 | Z-class CV cap = 50th percentile of the selected items' CV (0.4118) | Paper section 2.1.2 states the cap but not the reference population; the median of the modelled portfolio is the natural reading |
| 7 | `dpr` treated as a fraction (not a percentage) | Observed range -0.87 to 6.36; the paper's own text uses fractions |
| 8 | Events counted as number of register rows | Matches the paper's "number of events" wording; CENABAST shortfall rows are one per reported shortfall |
| 9 | Initial inventory = `Stock a Junio 2025` | Only stock snapshot in the dataset |
| 10 | Scenario S1 keeps the institutional order-up-to level (with the A-09 guard) | Faithful to "new s, SS, same ordering rule" |
| 11 | Scenario S2 uses EOQ as the fixed order quantity | Paper section 2.1.3 mapping (segment/LRI -> (s,Q)) |
| 12 | Urgent orders enabled in all scenarios | Paper's simulation description; they are a reaction to backorders, not a policy lever |
| 13 | Paired comparisons use common random numbers | Same demand and lead-time draws across scenarios -> far tighter CIs |
| 14 | Stress tests: LT x1.5 and 5% chance of +60 days | Tests the two failure modes that matter for oncology (systematic and sporadic delays) |
| 15 | K sensitivity multipliers 0.5 / 1 / 5 / 25 | K is the least certain parameter; x25 tests the value implied by the paper's EOQ |
| 16 | Excel workbook uses live formulas for EOQ and s | Lets the reader audit the arithmetic inside Excel |
| 17 | S4 (goal programme) uses the lead-time-aware sigma basis and budget, and a lexicographic tie-breaker | Matches S5's uncertainty basis; the expected fill-rate goals are met with zero deviation under EOQ-sized cycles, so `1e-6 * sum w_i*N_i*ES_ik*x_ik` (realised as an exact two-stage solve) deterministically selects the min-shortage allocation instead of an arbitrary solver vertex |

## Open questions (for the human authors)

1. Which exact quantity did the paper use for K? (Our K x 25 sensitivity is designed to bracket it.)
2. Is `Stock Máximo` in the sheet a target level or a maximum allowed quantity? (Affects S0/S1.)
3. Should urgent orders carry a cost premium? (Currently 0 CLP, parametrised.)
4. Are the three "sin evaluación" dPR rows meant to be zero or missing? (They are all excluded
   from the modelled set, so the choice does not affect results.)
5. Do the humans want the LRI computed on all 97 items for the paper's Table-4-style table?
   (Currently computed on the 90 selected items only.)
