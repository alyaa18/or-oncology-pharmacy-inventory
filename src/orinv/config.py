"""PROJECT-WIDE CONFIGURATION (single source of truth for paths and settings).

PURPOSE : Central configuration for paths, simulation settings, and modelling
          constants. Every script imports from here so that a parameter change
          is made in exactly one place and can be hashed for the experiment log.
INPUTS  : None (constants only).
OUTPUTS : Module constants.
DEPENDS ON : nothing.
USED BY : every module in src/orinv, every script in scripts/.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

# --------------------------------------------------------------------------
# Paths (repository-root relative, resolved from this file's location)
# --------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[2]
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
RESULTS = ROOT / "results"
TABLES = RESULTS / "tables"
FIGURES = RESULTS / "figures"
LOGS = RESULTS / "logs"
EXCEL_DIR = ROOT / "excel"
DOCS = ROOT / "docs"
PAPER_DIR = ROOT / "paper"

for _d in (DATA_PROCESSED, RESULTS, TABLES, FIGURES, LOGS, EXCEL_DIR, PAPER_DIR / "figures"):
    _d.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------------------------------
# Source files (ground truth: Zenodo dataset doi:10.5281/zenodo.18851842)
# --------------------------------------------------------------------------
F_STOCK = DATA_RAW / "Parametros de stock.xlsx"
F_LEAD = DATA_RAW / "Ingresos 2023 -2024 tipos y tiempos de compra.xlsx"
F_COST_IND = DATA_RAW / "Costos indirectos Unidad de Finanzas.xlsx"
F_COST_PROC = DATA_RAW / "Costos de proceso de compra.xlsx"
F_CENABAST = DATA_RAW / "IC CENABAST.xlsx"
F_CLAIMS = DATA_RAW / "Reclamos.xlsx"
F_WASTE = DATA_RAW / "Resumen mermas 2023-2024.xlsx"
F_ARSENAL = DATA_RAW / "Arsenal.xlsx"
F_STOCK_JUN2025 = DATA_RAW / "Stock fármacos junio 2025.xlsx"

# --------------------------------------------------------------------------
# Modelling constants taken from the paper / dataset (see docs/04_assumptions_log.md)
# --------------------------------------------------------------------------
ABC_A_THRESHOLD = 0.80          # cumulative value share for class A
ABC_B_THRESHOLD = 0.95          # cumulative value share for class B
XYZ_X_THRESHOLD = 0.25          # CV < 0.25 -> X
XYZ_Y_THRESHOLD = 0.50          # 0.25 <= CV <= 0.50 -> Y, CV > 0.50 -> Z

SERVICE_LEVEL_BASE = 1.65       # paper's base safety factor (95%)
LRI_HIGH = 0.70                 # LRI tier thresholds (paper section 2.1.2)
LRI_MEDIUM = 0.40

Z_HIGH_LRI = 2.05               # 97.5% - High LRI
Z_AX_AY_BX = 1.96               # 95%  - fast movers, stable or moderately variable
Z_CX_CY_LOW = 1.28              # 90%  - routine items with low risk
Z_DEFAULT = 1.65                # 95%

LRI_WEIGHTS = {                 # LRI component weights (paper section 2.1.2)
    "dpr": 0.25,
    "cv": 0.20,
    "lt_var": 0.05,
    "events": 0.25,
    "abc_xyz": 0.25,
}
PERCENTILE_CLIP = (0.05, 0.95)  # percentile min-max clipping for [0,1] scaling

# --------------------------------------------------------------------------
# Simulation settings
# --------------------------------------------------------------------------
R_REPLICATIONS = 1000
WARMUP_DAYS = 60
EVAL_DAYS = 365
BLOCK_DAYS = 30                 # monthly demand block bootstrap
URGENT_LT_DAYS = 3              # assumed lead time of an urgent order
URGENT_PREMIUM = 0.0            # CLP premium per urgent order (not in dataset)
CO2_KG_PER_UNIT_AVOIDED = 50.0  # paper's proxy, applied PER URGENT ORDER avoided
WASTE_KG_PER_UNIT_AVOIDED = 2.0 # paper's proxy, applied PER URGENT ORDER avoided
CHUNK_SIZE = 250                # replications per memory chunk
SEED = 20260401                 # master random seed

# Stage-4 stress / sensitivity switches
STRESS_LT_MULTIPLIER = 1.5
STRESS_DELAY_PROB = 0.05
STRESS_DELAY_DAYS = 60

# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def config_dict() -> dict:
    """Return the numeric config that is hashed into the experiment log."""
    return {
        "ABC_A_THRESHOLD": ABC_A_THRESHOLD,
        "ABC_B_THRESHOLD": ABC_B_THRESHOLD,
        "XYZ_X_THRESHOLD": XYZ_X_THRESHOLD,
        "XYZ_Y_THRESHOLD": XYZ_Y_THRESHOLD,
        "SERVICE_LEVEL_BASE": SERVICE_LEVEL_BASE,
        "LRI_WEIGHTS": LRI_WEIGHTS,
        "PERCENTILE_CLIP": PERCENTILE_CLIP,
        "R_REPLICATIONS": R_REPLICATIONS,
        "WARMUP_DAYS": WARMUP_DAYS,
        "EVAL_DAYS": EVAL_DAYS,
        "URGENT_LT_DAYS": URGENT_LT_DAYS,
        "URGENT_PREMIUM": URGENT_PREMIUM,
        "CO2_KG_PER_UNIT_AVOIDED": CO2_KG_PER_UNIT_AVOIDED,
        "WASTE_KG_PER_UNIT_AVOIDED": WASTE_KG_PER_UNIT_AVOIDED,
        "SEED": SEED,
    }


def config_hash() -> str:
    """Short stable hash of the modelling configuration (for the experiment log)."""
    blob = json.dumps(config_dict(), sort_keys=True).encode()
    return hashlib.sha256(blob).hexdigest()[:12]
