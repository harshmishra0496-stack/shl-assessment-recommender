import json
from functools import lru_cache
from pathlib import Path
from typing import Any


CATALOG_PATH = Path(__file__).resolve().parents[1] / "data" / "catalog.json"


@lru_cache(maxsize=1)
def load_catalog() -> list[dict[str, Any]]:
    with CATALOG_PATH.open("r", encoding="utf-8") as f:
        rows = json.load(f)
    seen: set[tuple[str, str]] = set()
    clean: list[dict[str, Any]] = []
    for row in rows:
        key = (row["name"].strip().lower(), row["url"].strip())
        if key in seen:
            continue
        seen.add(key)
        row["search_text"] = " ".join(
            str(row.get(k, ""))
            for k in ["name", "test_type", "category", "description", "skills", "job_families", "keywords"]
        ).lower()
        clean.append(row)
    return clean


def by_name(names: list[str]) -> list[dict[str, Any]]:
    catalog = load_catalog()
    lowered = [n.lower() for n in names]
    return [row for row in catalog if any(n in row["name"].lower() for n in lowered)]
