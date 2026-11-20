"""ORM package for the OR-in-Healthcare mini-research project.

PURPOSE : Reusable library code (data preparation, segmentation, LRI, inventory
          policies, simulation, optimisation, plotting, Excel export).
INPUTS  : Files under data/raw (Zenodo dataset).
OUTPUTS : Processed CSV/JSON artefacts and result tables.
DEPENDS ON : pandas, numpy, scipy, matplotlib, pulp, python-docx.
USED BY : scripts/run_*.py, notebooks/, tests/.
"""

__version__ = "1.0.0"

import sys
from pathlib import Path

# Allow `import orinv` without an editable install: expose src/ on sys.path.
_SRC = Path(__file__).resolve().parents[1]
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))
