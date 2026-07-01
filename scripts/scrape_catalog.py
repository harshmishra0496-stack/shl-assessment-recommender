"""Refresh SHL catalog seed from public SHL product pages.

The assignment's legacy product-catalog URL currently redirects to /products/.
This script keeps the checked-in catalog usable, then enriches/validates URLs
from SHL pages that are reachable at scrape time. It intentionally uses only
the Python standard library so it works on free hosts and clean machines.
"""

from __future__ import annotations

import html
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path


ROOT = "https://www.shl.com"
START_URLS = [
    "https://www.shl.com/solutions/products/product-catalog/?type=1",
    "https://www.shl.com/products/",
    "https://www.shl.com/products/assessments/",
    "https://www.shl.com/products/assessments/skills-and-simulations/",
    "https://www.shl.com/products/assessments/cognitive-assessments/",
    "https://www.shl.com/products/assessments/personality-assessment/",
    "https://www.shl.com/products/assessments/behavioral-assessments/",
]

OUT = Path(__file__).resolve().parents[1] / "data" / "catalog.json"


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as response:
        return response.read().decode("utf-8", "ignore")


def clean_text(value: str) -> str:
    value = re.sub(r"<script[\s\S]*?</script>", " ", value, flags=re.I)
    value = re.sub(r"<style[\s\S]*?</style>", " ", value, flags=re.I)
    value = re.sub(r"<[^>]+>", " ", value)
    return html.unescape(re.sub(r"\s+", " ", value)).strip()


def links(page: str, base_url: str) -> list[tuple[str, str]]:
    found = []
    for match in re.finditer(r'<a[^>]+href="([^"]+)"[^>]*>([\s\S]*?)</a>', page, flags=re.I):
        href = html.unescape(match.group(1))
        label = clean_text(match.group(2))
        url = urllib.parse.urljoin(base_url, href)
        if url.startswith(ROOT) and "/products/" in url and label:
            found.append((url.split("#")[0], label))
    return found


def infer_type(name: str, url: str) -> str:
    text = f"{name} {url}".lower()
    if "personality" in text or "opq" in text or "motivation" in text:
        return "P"
    if "cognitive" in text or "reasoning" in text or "verify" in text:
        return "A"
    if "simulation" in text or "coding" in text or "call-center" in text:
        return "S"
    if "behavioral" in text or "situation" in text or "judgment" in text:
        return "B"
    return "K"


def main() -> int:
    existing = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else []
    by_url_name = {(row["url"], row["name"]): row for row in existing}

    queue = list(START_URLS)
    visited: set[str] = set()
    discovered: list[tuple[str, str]] = []

    while queue and len(visited) < 40:
        url = queue.pop(0)
        if url in visited:
            continue
        visited.add(url)
        try:
            page = fetch(url)
        except Exception as exc:
            print(f"skip {url}: {exc}", file=sys.stderr)
            continue
        for href, label in links(page, url):
            if href not in visited and any(part in href for part in ["/assessments/", "/products/"]):
                if href not in queue and len(queue) < 80:
                    queue.append(href)
            if "/products/assessments/" in href and len(label) <= 90:
                discovered.append((href, label))

    for url, name in discovered:
        key = (url, name)
        if key in by_url_name:
            continue
        by_url_name[key] = {
            "name": name,
            "aliases": [],
            "url": url,
            "test_type": infer_type(name, url),
            "category": "SHL Assessment",
            "description": f"SHL catalog page for {name}.",
            "skills": name,
            "job_families": "general",
            "keywords": name,
            "best_for": "catalog-grounded assessment selection",
        }

    merged = sorted(by_url_name.values(), key=lambda row: (row["name"].lower(), row["url"]))
    OUT.write_text(json.dumps(merged, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {len(merged)} catalog rows to {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
