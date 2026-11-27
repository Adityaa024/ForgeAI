"""CSV lookup tool — safe structured queries, sorting, and aggregation against CSV data."""
from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from forgeai.tools.registry import ToolSchema

CSV_LOOKUP_SCHEMA = ToolSchema(
    tool_id="csv_lookup",
    name="CSV Lookup",
    description="Query a CSV/catalogue file using structured filters, sorting, and aggregation (count, sum, avg, min, max).",
    category="data_lookup",
    input_schema={
        "type": "object",
        "properties": {
            "file_path": {"type": "string"},
            "filters": {"type": "object"},
            "columns": {"type": "array", "items": {"type": "string"}},
            "sort_by": {"type": "string"},
            "sort_desc": {"type": "boolean", "default": False},
            "aggregate": {"type": "object", "description": "e.g. {'op': 'sum', 'column': 'unit_price_usd'}"},
            "max_rows": {"type": "integer", "default": 10},
        },
        "required": ["file_path"],
    },
    capabilities=["csv", "catalogue", "catalog", "lookup", "search", "spares", "parts", "inventory", "tabular", "sku"],
    risk_level="low",
    requires_data=True,
)


def csv_lookup_tool(
    file_path: str,
    filters: dict[str, str] | None = None,
    columns: list[str] | None = None,
    sort_by: str | None = None,
    sort_desc: bool = False,
    aggregate: dict[str, str] | None = None,
    max_rows: int = 10,
) -> dict[str, Any]:
    """Execute a CSV lookup with safe structured filters, sorting, and aggregation."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {file_path}")
    if path.suffix.lower() != ".csv":
        raise ValueError(f"Not a CSV file: {file_path}")

    filters = filters or {}
    max_rows = max(1, min(max_rows, 100))

    raw_bytes = path.read_bytes()
    text = None
    for enc in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            text = raw_bytes.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        text = raw_bytes.decode("utf-8", errors="replace")

    import io
    reader = csv.DictReader(io.StringIO(text))
    headers = [h for h in (reader.fieldnames or []) if h]
    all_matches: list[dict[str, str]] = []

    for row in reader:
        match = all(
            col in row and str(value).lower() in (row[col] or "").lower()
            for col, value in filters.items()
        )
        if match:
            all_matches.append(dict(row))

    total_matches = len(all_matches)

    if sort_by and sort_by in headers:
        def _sort_key(r: dict[str, str]) -> tuple[int, Any]:
            v = r.get(sort_by, "")
            try:
                return (0, float(v))
            except (ValueError, TypeError):
                return (1, str(v).lower())

        all_matches.sort(key=_sort_key, reverse=sort_desc)

    agg_result = None
    if aggregate:
        op = str(aggregate.get("op", "")).lower()
        col = aggregate.get("column", "")
        if op == "count":
            agg_result = {"op": "count", "value": total_matches}
        elif op in ("sum", "avg", "min", "max") and col in headers:
            nums = []
            for r in all_matches:
                try:
                    nums.append(float(r[col]))
                except (ValueError, TypeError, KeyError):
                    continue
            if nums:
                val = {
                    "sum": sum(nums),
                    "avg": sum(nums) / len(nums),
                    "min": min(nums),
                    "max": max(nums),
                }[op]
                agg_result = {"op": op, "column": col, "value": round(val, 4), "count": len(nums)}

    sliced = all_matches[:max_rows]
    if columns:
        sliced = [{k: v for k, v in r.items() if k in columns} for r in sliced]

    result: dict[str, Any] = {
        "rows": sliced,
        "total_matches": total_matches,
        "headers": headers,
        "returned": len(sliced),
    }
    if agg_result is not None:
        result["aggregate"] = agg_result
    return result
