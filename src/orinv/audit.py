"""NUMBER REGISTRY shared by the paper builder and the number-audit script.

PURPOSE : Every number printed in the paper is fetched through `Registry.get(...)`, which records
          WHERE it came from (a results table, a processed-data file, a config constant or a JSON
          file). scripts/run_07_verify_numbers.py later re-reads each source and checks that the
          paper still shows the same value, so a number can never silently drift from results/.
INPUTS  : results/tables/*.csv, data/processed/*.csv|json, orinv.config.
OUTPUTS : paper/numbers_used.json (written by build_paper.py).
DEPENDS ON : pandas, orinv.config.
USED BY : paper/build_paper.py, scripts/run_07_verify_numbers.py.
OWNER   : B
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import pandas as pd

from . import config


@lru_cache(maxsize=None)
def _table(kind: str, name: str) -> pd.DataFrame:
    base = config.TABLES if kind == "table" else config.DATA_PROCESSED
    path = base / name
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing - run the earlier pipeline stages first")
    df = pd.read_csv(path, dtype={"code": str})
    if df.columns[0].startswith("Unnamed"):
        df = df.rename(columns={df.columns[0]: "index"})
    return df


def resolve(spec: dict):
    """Re-read the source named by `spec` and return the raw value."""
    kind = spec["kind"]
    if kind == "config":
        return getattr(config, spec["name"])
    if kind == "json":
        data = json.loads((config.ROOT / spec["path"]).read_text(encoding="utf-8"))
        return data[spec["key"]]
    df = _table(kind, spec["table"])
    for col, val in spec.get("filters", {}).items():
        df = df[df[col] == val]
    agg = spec.get("agg", "first")
    if agg == "count":
        return int(len(df))
    if len(df) == 0:
        raise KeyError(f"no row in {spec['table']} for filters {spec.get('filters')}")
    if agg == "sum":
        return float(df[spec["column"]].sum())
    if len(df) > 1:
        raise KeyError(f"{len(df)} rows match in {spec['table']} for {spec.get('filters')}: refine filters")
    return df[spec["column"]].iloc[0]


class Registry:
    """Fetch numbers for the paper and remember their provenance."""

    def __init__(self) -> None:
        self.entries: list[dict] = []

    def _add(self, spec: dict, fmt: str) -> str:
        raw = resolve(spec)
        text = fmt.format(raw)
        self.entries.append({**spec, "fmt": fmt, "value": raw if isinstance(raw, str) else float(raw), "text": text})
        return text

    def table(self, name: str, column: str | None = None, fmt: str = "{:,.2f}", agg: str = "first", **filters) -> str:
        return self._add({"kind": "table", "table": name, "column": column, "agg": agg, "filters": filters}, fmt)

    def data(self, name: str, column: str | None = None, fmt: str = "{:,.0f}", agg: str = "first", **filters) -> str:
        return self._add({"kind": "data", "table": name, "column": column, "agg": agg, "filters": filters}, fmt)

    def cfg(self, name: str, fmt: str = "{}") -> str:
        return self._add({"kind": "config", "name": name}, fmt)

    def json(self, path: str, key: str, fmt: str = "{:,.2f}") -> str:
        return self._add({"kind": "json", "path": path, "key": key}, fmt)

    def save(self, path: Path) -> None:
        path.write_text(json.dumps(self.entries, indent=1, default=str), encoding="utf-8")
