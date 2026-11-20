"""RAW DATA LOADERS for the Zenodo pharmaceutical-inventory dataset.

PURPOSE : Read the Excel workbooks exactly as published (no cleaning beyond
          column renaming, type coercion and documented record filters) and
          return tidy pandas objects.
INPUTS  : data/raw/*.xlsx (Zenodo doi:10.5281/zenodo.18851842, CC BY 4.0).
OUTPUTS : pandas DataFrames / dicts used by preprocessing.py and by the
          event-count builder.
DEPENDS ON : pandas, numpy, orinv.config.
USED BY : preprocessing.py, scripts/run_01_preprocess.py.
"""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path

import pandas as pd

from . import config

# --------------------------------------------------------------------------
# Column map for sheet "ABC-XYZ FO 2023-2024" (header on Excel row 3).
# The two blocks of 12 monthly columns share duplicated headers ("Ene",
# "Ene.1", ...) so they MUST be selected by position, never by name.
# --------------------------------------------------------------------------
STOCK_COLUMNS = {
    0: "product",
    1: "code",
    2: "drug_name",
    3: "unit",
    4: "price",
    5: "subunit",
    # 6..17 -> monthly_2023_01..12 ; 18..29 -> monthly_2024_01..12
    30: "annual_2023",
    31: "annual_2024",
    32: "annual_2023_24",
    33: "mean_monthly_2023",
    34: "mean_monthly_2024",
    35: "mean_monthly",
    36: "pareto_80_20",
    37: "std_monthly",
    38: "cv",
    39: "annual_value",
    40: "value_share",
    41: "value_cumshare",
    42: "abc",
    43: "xyz",
    44: "abc_xyz",
    45: "stock_jun2025",
    46: "months_of_inventory",
    47: "months_of_inventory_2",
    48: "max_stock",
    49: "s_inst",
    50: "crit_stock",
    51: "crit_condition",
    52: "d_daily_sheet",
    53: "lt_mean_sheet_days",
    54: "ss_sheet",
    55: "s_sheet_data",
    56: "dpr",
}

MONTH_COLUMNS = [f"monthly_2023_{m:02d}" for m in range(1, 13)] + [
    f"monthly_2024_{m:02d}" for m in range(1, 13)
]


def _norm_code(value) -> str | None:
    """Normalise a code cell to a digit string (drops Excel's '.0' suffix)."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    text = str(value).strip()
    if not text or text.lower() == "nan":
        return None
    if re.fullmatch(r"\d+\.0+", text):
        text = text.split(".")[0]
    return text


def repair_mojibake(text: str) -> str:
    """Undo the UTF-8-read-as-latin-1 corruption present in some source sheets."""
    if not isinstance(text, str):
        return text
    try:
        fixed = text.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return text
    return fixed


def load_stock_table() -> pd.DataFrame:
    """Load the 97 FO drugs of sheet 'ABC-XYZ FO 2023-2024' with English headers.

    Rows where `code` is null are dropped (they are totals / blank spacer rows).
    The far-right duplicate block (columns 57+) is discarded.
    """
    raw = pd.read_excel(config.F_STOCK, sheet_name="ABC-XYZ FO 2023-2024", header=2)
    raw = raw.iloc[:, :57]

    def _position_name(i: int) -> str:
        if i in STOCK_COLUMNS:
            return STOCK_COLUMNS[i]
        if 6 <= i <= 17:
            return MONTH_COLUMNS[i - 6]
        return MONTH_COLUMNS[i - 6]  # 18..29 -> monthly_2024_01..12

    df = raw.copy()
    df.columns = [_position_name(i) for i in range(df.shape[1])]
    df["code"] = df["code"].map(_norm_code)
    df = df[df["code"].notna()].reset_index(drop=True)

    numeric = [c for c in df.columns if c not in ("product", "code", "drug_name", "unit", "subunit", "abc", "xyz", "abc_xyz", "crit_condition", "dpr")]
    for col in numeric:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    for col in MONTH_COLUMNS:
        df[col] = df[col].fillna(0.0)

    for col in ("product", "drug_name", "unit", "subunit", "abc", "xyz", "abc_xyz"):
        df[col] = df[col].astype(str).str.strip()
    return df


def load_lead_time_records() -> tuple[pd.DataFrame, dict]:
    """Individual purchase lead times with the drug code attached.

    COMPRA AGIL rows hold Excel date serials (~45,000) in the waiting-time
    column; they are discarded (9 rows) as documented in docs/04.
    """
    dispatch = pd.read_excel(
        config.F_LEAD,
        sheet_name="Calculo tiempo de despacho",
        usecols=["producto", "tipo_compra", "Tiempo de espera"],
    )
    dispatch = dispatch.dropna(subset=["producto", "tipo_compra"])
    dispatch["product_key"] = dispatch["producto"].map(repair_mojibake).str.strip()

    types = pd.read_excel(
        config.F_LEAD, sheet_name="Tipos de compras unidas 2023-24", header=1,
        usecols=["Cod", "Producto"],
    )
    types = types.dropna(subset=["Cod"])
    types["product_key"] = types["Producto"].map(repair_mojibake).str.strip()
    types["code"] = types["Cod"].map(_norm_code)
    name_to_code = types.drop_duplicates("product_key").set_index("product_key")["code"]

    dispatch["code"] = dispatch["product_key"].map(name_to_code)
    unmatched_products = sorted(dispatch.loc[dispatch["code"].isna(), "product_key"].unique())

    records = pd.DataFrame({
        "code": dispatch["code"],
        "channel": dispatch["tipo_compra"].str.strip().str.upper(),
        "days": pd.to_numeric(dispatch["Tiempo de espera"], errors="coerce"),
    }).dropna(subset=["code", "days"])

    n_before = len(records)
    bad = (records["channel"] == "COMPRA AGIL") & (records["days"] > 365)
    n_agil_date_serials = int(bad.sum())
    records = records[~bad & records["days"].between(1, 365)].reset_index(drop=True)

    info = {
        "records_raw": int(n_before),
        "records_used": int(len(records)),
        "dropped_compra_agil_date_serials": n_agil_date_serials,
        "unmatched_products": unmatched_products,
        "channel_stats": records.groupby("channel")["days"].agg(
            n="count", mean="mean", sd=lambda s: s.std(ddof=1), median="median"
        ).round(4).to_dict(orient="index"),
    }
    return records, info


def load_costs() -> dict:
    """Purchase-order cost K and annual unit holding cost h, with provenance."""
    proc = pd.read_excel(config.F_COST_PROC, header=None)
    hours_value = None
    total_process = None
    total_hours = None
    for _, row in proc.iterrows():
        label = str(row[2]) if pd.notna(row[2]) else ""
        if "Valor hora Hombre" in label:
            hours_value = float(row[5])
        if "COSTO TOTAL DEL PROCESO" in label:
            total_process = float(row[6])
            total_hours = float(row[5])
    if hours_value is None:
        raise ValueError("Could not locate 'Valor hora Hombre' in the procurement cost workbook")

    ind = pd.read_excel(config.F_COST_IND, header=None)
    holding = None
    for _, row in ind.iterrows():
        if str(row[0]).strip().lower() == "hi":
            holding = float(row[1])
    if holding is None:
        raise ValueError("Could not locate 'hi' in the finance indirect-cost workbook")

    return {
        "K": hours_value,
        "K_source": "Costos de proceso de compra.xlsx / 'Valor hora Hombre' (CLP per staff hour)",
        "K_note": (
            "The workbook's only single-order number is the staff cost per hour; "
            "the full tender process costs "
            f"{total_process:,.0f} CLP for {total_hours:.0f} h. K is UNCERTAIN - see docs/04."
        ),
        "procurement_total_process_clp": total_process,
        "procurement_total_hours": total_hours,
        "h": holding,
        "h_source": "Costos indirectos Unidad de Finanzas.xlsx / row 'hi' (CLP per unit per year)",
    }


def load_arsenal_code_map() -> pd.DataFrame:
    """Map clinical codes (CODIGO INC) to CENABAST generic codes (CODIGO ZGEN)."""
    arsenal = pd.read_excel(config.F_ARSENAL, sheet_name="Arsenal", header=2)
    arsenal = arsenal.rename(columns={
        "PRODUCTO": "product",
        "CÓDIGO INC": "code",
        "CÓDIGO ZGEN": "zgen_code",
        "ESPECIALIDAD FARMACEUTICA": "drug_name",
        "SUBUNIDAD": "subunit",
    })
    arsenal["code"] = arsenal["code"].map(_norm_code)
    arsenal["zgen_code"] = arsenal["zgen_code"].map(_norm_code)
    return arsenal[["product", "code", "zgen_code", "drug_name", "subunit"]].dropna(subset=["code"])


def load_cenabast_shortfalls() -> pd.DataFrame:
    """One row per reported CENABAST shortfall (IC 0%) with generic code."""
    df = pd.read_excel(config.F_CENABAST, sheet_name="IC 0% 2023-2025")
    df = df.rename(columns={
        "CODIGO GENERICO": "zgen_code",
        "NOMBRE GENERICO": "generic_name",
        "Q FALTANTE": "q_short",
    })
    df["zgen_code"] = df["zgen_code"].map(_norm_code)
    return df.dropna(subset=["zgen_code"])[["zgen_code", "generic_name", "q_short"]]


def load_claims() -> pd.DataFrame:
    """Complaint register (one row per claim) - 'Reclamos.xlsx'."""
    raw = pd.read_excel(config.F_CLAIMS, header=None)
    rows = []
    for _, row in raw.iterrows():
        n_rec = pd.to_numeric(row[0], errors="coerce")
        name = row[1]
        if pd.notna(n_rec) and isinstance(name, str) and name.strip():
            rows.append({
                "claim_no": int(n_rec),
                "drug_text": name.strip(),
                "date": row[2],
                "reason": row[3],
            })
    return pd.DataFrame(rows)


def load_waste_summary() -> pd.DataFrame:
    """Top wasted medicines by amount (2023-2024) - 'Resumen mermas'."""
    raw = pd.read_excel(config.F_WASTE, header=None)
    rows = []
    for _, row in raw.iterrows():
        name = row[8]
        value = pd.to_numeric(row[9], errors="coerce")
        if isinstance(name, str) and name.strip() and pd.notna(value):
            rows.append({"year": row[7], "drug_text": name.strip(), "amount": float(value)})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------
# Name matching (for free-text complaint / wastage registers)
# --------------------------------------------------------------------------
_FORM_TOKENS = {
    "FA", "FY", "AM", "CM", "CP", "SOL", "INY", "INYECTABLE", "REC", "RECUBIERTO",
    "POLVO", "LIOF", "LIOFILIZADO", "MG", "ML", "GR", "UI", "IV", "IM", "SC",
    "CAJA", "FRASCO", "AMPOLLA", "BOLSA", "COMPRIMIDO", "CAPSULA", "SUSPENSION",
    "CONCENTRADO", "PARA", "SOLUCION", "DE", "DEL", "LA", "EL",
}


def normalize_drug_name(text: str) -> str:
    """Uppercase, accent-free, form-token-free representation for matching."""
    if not isinstance(text, str):
        return ""
    text = repair_mojibake(text)
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = re.sub(r"[^A-Za-z0-9%\.]+", " ", text.upper())
    tokens = [t for t in text.split() if t and t not in _FORM_TOKENS]
    # numeric strength tokens ("150MG", "1,5") are not distinctive -> drop pure numbers
    tokens = [t for t in tokens if not re.fullmatch(r"[0-9\.,%]+", t)]
    return " ".join(tokens)


def _strengths(text: str) -> set[str]:
    """Numeric strength tokens such as {'25', '100'} from a drug label."""
    if not isinstance(text, str):
        return set()
    text = repair_mojibake(text).upper().replace(",", ".")
    return set(re.findall(r"(\d+(?:\.\d+)?)\s*(?:MG|G|MCG|UI|ML|%)", text))


def _base_key(text: str) -> str:
    """Molecule name: normalised, with pure numeric tokens removed."""
    base = normalize_drug_name(text)
    return " ".join(t for t in base.split() if not re.fullmatch(r"[0-9\.%]+", t))


def match_drug_text(text: str, candidates: dict[str, str], threshold: float = 0.85):
    """Match a free-text drug name to an item code.

    Strategy (docs/04 assumption A-06):
      1. exact molecule-name match;
      2. unique molecule match -> accept; when several strengths of the same
         molecule exist, use the strength in the text to pick one, otherwise
         return 'ambiguous_multi' and DO NOT assign the event;
      3. unique containment of one name inside the other;
      4. difflib ratio >= threshold on molecule names.
    Returns (code, score, method) with code=None when no confident match.
    """
    import difflib

    target = _base_key(text)
    if not target:
        return None, 0.0, "empty"

    exact = [code for key, code in candidates.items() if key == target]
    if len(exact) == 1:
        return exact[0], 1.0, "exact"

    molecule = target.split(" ")[0]
    same_molecule = [(key, code) for key, code in candidates.items() if key.split(" ")[0] == molecule]
    if len(same_molecule) == 1:
        return same_molecule[0][1], 0.95, "molecule"
    if len(same_molecule) > 1:
        strengths = _strengths(text)
        hits = [code for key, code in same_molecule if strengths and (_strengths(key) & strengths)]
        if len(hits) == 1:
            return hits[0], 0.95, "molecule+strength"
        return None, 0.9, "ambiguous_multi"

    contained = [(key, code) for key, code in candidates.items() if target in key or key in target]
    if len(contained) == 1:
        return contained[0][1], 0.9, "containment"
    if len(contained) > 1:
        return None, 0.85, "ambiguous_multi"

    best, best_score = None, 0.0
    for key, code in candidates.items():
        score = difflib.SequenceMatcher(None, target, key).ratio()
        if score > best_score:
            best, best_score = code, score
    if best_score >= threshold:
        return best, best_score, "fuzzy"
    return None, best_score, "unmatched"
