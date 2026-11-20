"""PURPOSE : Run the whole pipeline in order, stopping at the first failure.
INPUTS  : data/raw/*.xlsx.
OUTPUTS : data/processed/*, results/*, excel/OR_Results_Workbook.xlsx, console log.
DEPENDS ON : scripts/run_01 .. run_05.
USED BY : the team and the grader (single entry point).
OWNER   : B

    python scripts/run_all.py [--quick]
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

STEPS = ("run_01_preprocess.py", "run_02_validate_baseline.py", "run_03_simulate.py",
         "run_04_optimize.py", "run_05_compare_export.py")

# TODO 1: run the STEPS in order, each as a separate subprocess using sys.executable.
# TODO 2: stop immediately if a step returns a non-zero exit code and print its output.
# TODO 3: forward the --quick flag to the steps that support it.
# TODO 4: print an elapsed time per step and a total at the end.
# TODO 5: do not delete results/ automatically; leave that to the user.


def main(argv: list[str] | None = None) -> int:
    """Entry point: execute every stage script in order."""
    raise NotImplementedError


if __name__ == "__main__":
    raise SystemExit(main())
