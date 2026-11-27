"""Shared text normalization, boilerplate filtering, and naming helpers."""
from __future__ import annotations

import re

BOILERPLATE_SUBSTRINGS = (
    "synthetic data",
    "generated for forgeai demo",
    "fictional entities only",
    "oceanai assignment",
    "csv file ",
    "[source:",
)


def is_boilerplate_sentence(text: str) -> bool:
    """Return True if a sentence is synthetic-data metadata, table separator, or decorative header."""
    s = text.strip()
    if len(s) < 20:
        return True
    low = s.lower()
    if any(marker in low for marker in BOILERPLATE_SUBSTRINGS):
        return True
    if s.startswith(("===", "---", "| ---", "|---")):
        return True
    return False


def extract_clean_sentences(text: str) -> list[str]:
    """Split text into meaningful, non-boilerplate sentences."""
    out: list[str] = []
    for raw in re.split(r"(?<=[.!?])\s+|\n", text):
        s = raw.strip()
        if not is_boilerplate_sentence(s):
            out.append(s)
    return out


def derive_agent_name(purpose: str) -> str:
    """Derive a clean, word-boundary agent title from a natural-language brief."""
    clean = " ".join(purpose.split()).split(".")[0].strip()
    # Pattern 1: "I need an assistant that answers X for Y"
    m1 = re.search(r"assistant\s+that\s+answers\s+([a-zA-Z0-9\s-]{3,35}?)(?:\s+across|\s+from|\s+and|$)", clean, re.I)
    if m1:
        topic = re.sub(r"\s+for\s+.*$", "", m1.group(1)).strip(" ,;:-")
        if "assistant" not in topic.lower():
            topic += " Assistant"
        return topic[0].upper() + topic[1:]

    # Pattern 2: "I need a <role> assistant for <audience>"
    m2 = re.search(r"need\s+(?:an?\s+)?([a-zA-Z0-9\s-]{3,40}?assistant)(?:\s+for\s+([a-zA-Z0-9\s-]{3,25}?))?(?:\s+(?:to|covering|looking|answering)|$)", clean, re.I)
    if m2:
        role = m2.group(1).strip()
        aud = (m2.group(2) or "").strip()
        title = f"{role} ({aud})" if aud else role
        return title[0].upper() + title[1:]

    if len(clean) <= 44:
        return clean or "ForgeAI Assistant"
    words = clean[:46].rsplit(" ", 1)[0].strip(" ,;:-")
    return words or "ForgeAI Assistant"


def infer_csv_columns(row: dict[str, object]) -> tuple[str | None, str | None, str | None]:
    """Infer (id_col, name_col, price_col) generically from an arbitrary CSV row schema."""
    keys = [str(k) for k in row.keys()]
    if not keys:
        return None, None, None

    id_col = next(
        (k for k in keys if re.search(r"(^|_)(id|sku|code|ref|key)($|_)", k.lower())),
        keys[0],
    )
    name_col = next(
        (k for k in keys if k != id_col and re.search(r"(name|title|device|item|product|desc|label)", k.lower())),
        next((k for k in keys if k != id_col), None),
    )
    price_col = next(
        (
            k for k in keys
            if k != id_col and re.search(r"(price|cost|usd|rate|fee|amount)", k.lower())
            and extract_csv_price({k: row[k]}) is not None
        ),
        None,
    )
    return id_col, name_col, price_col


def extract_csv_price(row: dict[str, object]) -> float | None:
    """Extract numeric unit price/cost from a CSV row dict regardless of column naming."""
    priority = ("unit_price_usd", "price", "unit_price", "cost_usd", "unit_cost", "cost", "amount")
    for k in priority:
        if k in row:
            try:
                return float(str(row[k]).replace("$", "").replace(",", "").strip())
            except (ValueError, TypeError):
                pass
    for k, val in row.items():
        if re.search(r"(price|cost|usd|rate|fee|amount)", str(k).lower()):
            try:
                return float(str(val).replace("$", "").replace(",", "").strip())
            except (ValueError, TypeError):
                pass
    return None
