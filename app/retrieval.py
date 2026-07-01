import math
import re
from collections import Counter
from typing import Any

from app.catalog import load_catalog


TOKEN_RE = re.compile(r"[a-z0-9+#.]+")

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "for", "from", "has", "have", "hiring",
    "i", "in", "is", "it", "level", "need", "of", "on", "or", "our", "role", "the",
    "to", "with", "who", "we", "want", "looking", "candidate", "candidates",
}

SYNONYMS = {
    "java": ["java", "spring", "backend", "developer", "programming", "coding", "software"],
    "python": ["python", "django", "flask", "data", "programming", "coding", "software"],
    "javascript": ["javascript", "js", "react", "node", "frontend", "web", "programming"],
    "sql": ["sql", "database", "data", "analytics", "query"],
    "devops": ["devops", "cloud", "linux", "aws", "azure", "docker", "kubernetes"],
    "cognitive": ["cognitive", "ability", "reasoning", "numerical", "verbal", "deductive", "inductive"],
    "personality": ["personality", "behavior", "behaviour", "opq", "traits", "workstyle"],
    "sales": ["sales", "account", "customer", "persuasion", "business development"],
    "manager": ["manager", "leadership", "supervisor", "people", "team", "stakeholder"],
    "graduate": ["graduate", "entry", "campus", "junior", "early career"],
    "service": ["service", "support", "contact", "call center", "customer"],
    "language": ["language", "english", "communication", "speaking", "writing"],
}


def tokenize(text: str) -> list[str]:
    return [t for t in TOKEN_RE.findall(text.lower()) if t not in STOPWORDS and len(t) > 1]


def expand_query(query: str) -> str:
    tokens = set(tokenize(query))
    additions: list[str] = []
    for key, words in SYNONYMS.items():
        if key in tokens or any(word in tokens for word in words):
            additions.extend(words)
    return query + " " + " ".join(additions)


def _idf(catalog: list[dict[str, Any]]) -> dict[str, float]:
    docs = [set(tokenize(row["search_text"])) for row in catalog]
    total = len(docs)
    df: Counter[str] = Counter()
    for doc in docs:
        df.update(doc)
    return {term: math.log((1 + total) / (1 + count)) + 1 for term, count in df.items()}


def rank(query: str, limit: int = 10, include_types: set[str] | None = None) -> list[dict[str, Any]]:
    catalog = load_catalog()
    idf = _idf(catalog)
    q_tokens = tokenize(expand_query(query))
    q_counts = Counter(q_tokens)
    scored: list[tuple[float, dict[str, Any]]] = []

    for row in catalog:
        if include_types and row.get("test_type") not in include_types:
            continue
        d_tokens = tokenize(row["search_text"])
        d_counts = Counter(d_tokens)
        score = 0.0
        for term, q_count in q_counts.items():
            if term in d_counts:
                score += (1 + math.log(d_counts[term])) * idf.get(term, 1.0) * q_count
        name = row["name"].lower()
        category = str(row.get("category", "")).lower()
        if any(term in name for term in q_counts):
            score += 3.0
        if "personality" in query.lower() and row.get("test_type") == "P":
            score += 7.0
        if "cognitive" in query.lower() and row.get("test_type") == "A":
            score += 5.0
        if "coding" in query.lower() or "developer" in query.lower():
            if row.get("test_type") == "K" and ("skill" in category or "coding" in row["search_text"]):
                score += 5.0
        if any(word in query.lower() for word in ["stakeholder", "communication", "collaboration", "team"]):
            if row.get("test_type") in {"B", "P"}:
                score += 4.0
        if score > 0:
            scored.append((score, row))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [row for _, row in scored[:limit]]
