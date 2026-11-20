"""PURPOSE : Build paper/mini_research_paper.docx and paper/mini_research_paper.md.
INPUTS  : results/tables/*.csv and results/figures/*.png ONLY (no hand-typed numbers).
OUTPUTS : paper/mini_research_paper.docx, paper/mini_research_paper.md, paper/figures/.
DEPENDS ON : python-docx, pandas, orinv.config.
USED BY : the team, scripts/run_all.py (optional final step).
OWNER   : shared (sections 1-4 and 6: B; sections 5 and 7-9: A; 10, references,
          appendices: both)
"""

from __future__ import annotations

# TODO  1: load every number from results/tables/ into one dict; fail if a table is missing.
# TODO  2: Abstract (150-200 words) - problem, method, headline result, contribution. [B]
# TODO  3: Keywords - 5 to 6 terms. [B]
# TODO  4: 1 Introduction - problem, research question, objective, contribution [1] vs ours. [B]
# TODO  5: 2 Related work - cite only sources in references.bib, as "cited in [1]". [B]
# TODO  6: 3 Problem definition - hospital, drugs, decisions, horizon. [B]
# TODO  7: 4 Baseline methodology - ABC-XYZ, LRI, (s,Q), simulation, labelled from [1]. [B]
# TODO  8: 5 Our modification - MILP with sets/parameters/variables/objective/constraints,
#         plus the goal programme. [A]
# TODO  9: 6 Data and experimental setup - files, cleaning, exclusions, assumptions. [B]
# TODO 10: 7 Results - validation, scenarios, stress, sensitivity, each with a table. [A]
# TODO 11: 8 Discussion - OR view, healthcare view, sustainability proxy, limitations. [A]
# TODO 12: 9 Comparison with the original paper - including the discrepancy log. [A]
# TODO 13: 10 Conclusion and future work. [both]
# TODO 14: References in IEEE numeric style from references.bib. [both]
# TODO 15: Appendices - full model, parameter table, assumptions log. [both]
# TODO 16: Insert figures and tables with captions; keep the .docx and .md in sync.


def build_paper(out_dir=None) -> None:
    """Generate the Word document and the Markdown copy from results/."""
    raise NotImplementedError


if __name__ == "__main__":
    raise NotImplementedError
