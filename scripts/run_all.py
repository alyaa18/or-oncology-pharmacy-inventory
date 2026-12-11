"""PURPOSE : Run the whole pipeline in order, stopping at the first failure.
INPUTS  : data/raw/*.xlsx.
OUTPUTS : data/processed/*, results/*, excel/OR_Results_Workbook.xlsx, console log.
DEPENDS ON : scripts/run_01 .. run_07 (+ run_08 console summary).
USED BY : the team and the grader (single entry point).
OWNER   : B

    python scripts/run_all.py [--quick] [--skip 04 06] [--tests]

--quick   forwards --quick (60 replications) to the steps that support it.
--skip    skip steps by their number (or "paper"), e.g. --skip 04 while the optimiser is unfinished.
--tests   also run pytest (tests/) before the pipeline.
--verbose print each stage's full console output. Default is one status line per
          stage; the full output is always written to results/logs/stage*.log.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

# (script, supports --quick)
STEPS = (
    ("run_01_preprocess.py", False),
    ("run_02_validate_baseline.py", False),
    ("run_03_simulate.py", True),
    ("run_04_optimize.py", True),
    ("run_06_stress.py", True),
    ("run_05_compare_export.py", False),
    ("../paper/build_paper.py", False),        # rebuild the paper from the fresh tables
    ("run_07_verify_numbers.py", True),
    ("run_08_show_results.py", False),   # print the key tables to the terminal
)


def _number(script: str) -> str:
    return "paper" if "build_paper" in script else script.split("_")[1]


def main(argv: list[str] | None = None) -> int:
    """Execute every stage script in order; stop immediately if one fails."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--skip", nargs="*", default=[], help="step numbers to skip, e.g. 04 06")
    ap.add_argument("--tests", action="store_true", help="run pytest first")
    ap.add_argument("--verbose", action="store_true",
                    help="print each stage's full output (default: one line per stage)")
    args = ap.parse_args(argv)
    skip = {s.zfill(2) for s in args.skip}

    t_all = time.time()
    timings: list[tuple[str, float]] = []

    if args.tests:
        cmd = [sys.executable, "-m", "pytest", "-q", "--ignore=tests/test_optimization.py"
               if "04" in skip else "tests"]
        print("$ " + " ".join(cmd))
        t0 = time.time()
        r = subprocess.run(cmd, cwd=ROOT)
        timings.append(("pytest", time.time() - t0))
        if r.returncode != 0:
            print("STOPPED: tests failed")
            return r.returncode

    for script, quick_ok in STEPS:
        if _number(script) in skip:
            print(f"--- skipping {script}")
            continue
        cmd = [sys.executable, str((ROOT / "scripts" / script).resolve())]
        if args.quick and quick_ok:
            cmd.append("--quick")
        if script.startswith("run_05") and "04" in skip:
            cmd.append("--baseline-only")      # S3-S5 do not exist yet: say so, do not fail
        print(f"  run   {script:<34}", end="", flush=True)   # live: name appears while running
        t0 = time.time()
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        elapsed = time.time() - t0
        timings.append((script, elapsed))
        if r.returncode != 0:
            print("FAILED")
            print(r.stdout)
            print(r.stderr)
            print(f"STOPPED: {script} failed with exit code {r.returncode} after {elapsed:.1f}s")
            return r.returncode
        if args.verbose:
            print(f"{elapsed:>7.1f} s")
            print("=" * 78 + f"\n$ {' '.join(Path(c).name if c.endswith('.py') else c for c in cmd)}\n" + "=" * 78)
            print(r.stdout)
        else:
            print(f"{elapsed:>7.1f} s  ok")
            if script.startswith("run_08"):
                print(r.stdout)      # the key-results tables are the point of the run

    print("=" * 78)
    print(f"  ALL STAGES PASSED in {time.time() - t_all:.1f} s")
    print("  details: results/logs/   tables: results/tables/   workbook: excel/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
