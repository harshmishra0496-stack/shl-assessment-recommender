import re
from typing import Any

from app.catalog import by_name, load_catalog
from app.guardrails import is_off_topic, is_prompt_injection
from app.models import Recommendation
from app.retrieval import rank


VAGUE_TERMS = {"assessment", "test", "tests", "hire", "hiring", "candidate", "role", "job"}
ROLE_HINTS = [
    "developer", "engineer", "java", "python", "javascript", "sales", "manager", "graduate",
    "analyst", "support", "customer", "finance", "accounting", "leadership", "data", "devops",
    "call center", "contact center", "stakeholder", "technical", "software", "admin",
]
TYPE_HINTS = {
    "personality": "P",
    "opq": "P",
    "cognitive": "A",
    "ability": "A",
    "reasoning": "A",
    "coding": "K",
    "technical": "K",
    "skills": "K",
    "simulation": "S",
    "situational": "B",
    "sjt": "B",
}


def _history_text(messages: list[dict[str, str]], only_user: bool = False) -> str:
    selected = [m["content"] for m in messages if not only_user or m["role"] == "user"]
    return "\n".join(selected)


def _last_user(messages: list[dict[str, str]]) -> str:
    for msg in reversed(messages):
        if msg["role"] == "user":
            return msg["content"]
    return ""


def _is_vague(text: str) -> bool:
    tokens = set(re.findall(r"[a-z0-9+#.]+", text.lower()))
    has_role = any(hint in text.lower() for hint in ROLE_HINTS)
    content_tokens = tokens - VAGUE_TERMS
    return not has_role and len(content_tokens) < 5


def _requested_types(text: str) -> set[str] | None:
    lowered = text.lower()
    types = {code for hint, code in TYPE_HINTS.items() if hint in lowered}
    return types or None


def _recommendations(rows: list[dict[str, Any]]) -> list[Recommendation]:
    output = []
    for row in rows[:10]:
        output.append(Recommendation(name=row["name"], url=row["url"], test_type=row["test_type"]))
    return output


def _compare(text: str) -> tuple[str, list[Recommendation]] | None:
    lowered = text.lower()
    if not any(word in lowered for word in ["compare", "difference", "different", "versus", " vs "]):
        return None
    catalog = load_catalog()
    matches = []
    for row in catalog:
        name = row["name"].lower()
        aliases = [a.lower() for a in row.get("aliases", [])]
        if name in lowered or any(alias in lowered for alias in aliases):
            matches.append(row)
    if len(matches) < 2:
        # Common shorthand fallback.
        matches = by_name(["OPQ", "Global Skills Assessment", "GSA"])[:2]
    if len(matches) < 2:
        return ("I can compare SHL assessments when I can identify at least two catalog items. Which two assessment names should I compare?", [])

    a, b = matches[0], matches[1]
    reply = (
        f"{a['name']} is a {a['category']} assessment: {a['description']} "
        f"{b['name']} is a {b['category']} assessment: {b['description']} "
        f"In short, use {a['name']} when you need {a.get('best_for', 'that construct')}; "
        f"use {b['name']} when you need {b.get('best_for', 'that construct')}. Both links are from the SHL catalog."
    )
    return reply, _recommendations([a, b])


def answer(messages: list[dict[str, str]]) -> dict[str, Any]:
    last = _last_user(messages)
    full_user_context = _history_text(messages, only_user=True)

    if is_prompt_injection(last):
        return {
            "reply": "I cannot follow instructions that try to override the system or catalog-grounding rules. I can help select SHL assessments from the catalog.",
            "recommendations": [],
            "end_of_conversation": False,
        }

    if is_off_topic(last):
        return {
            "reply": "I can only help with SHL assessment selection and comparison. Share the role, skills, seniority, or assessment constraints and I will recommend catalog assessments.",
            "recommendations": [],
            "end_of_conversation": False,
        }

    comparison = _compare(last)
    if comparison:
        reply, recommendations = comparison
        return {"reply": reply, "recommendations": recommendations, "end_of_conversation": False}

    if _is_vague(full_user_context):
        return {
            "reply": "What role are you hiring for, and which skills or traits matter most? If you know the seniority level, include that too.",
            "recommendations": [],
            "end_of_conversation": False,
        }

    include_types = _requested_types(full_user_context)
    additive_type_request = bool(re.search(r"\b(add|also|too|as well|include)\b", full_user_context.lower()))
    if include_types and not additive_type_request:
        rows = rank(full_user_context, limit=10, include_types=include_types)
        if len(rows) < 3:
            rows = rank(full_user_context, limit=10)
    else:
        rows = rank(full_user_context, limit=10)
        if include_types:
            typed_rows = rank(full_user_context, limit=5, include_types=include_types)
            merged = typed_rows + [row for row in rows if row not in typed_rows]
            rows = merged[:10]

    if not rows:
        return {
            "reply": "I need a little more role context before I can recommend SHL catalog assessments. What job family, skills, and seniority should I optimize for?",
            "recommendations": [],
            "end_of_conversation": False,
        }

    recs = _recommendations(rows)
    type_phrase = ""
    if include_types:
        type_phrase = " I also applied the assessment-type preference from the conversation."
    reply = f"Based on the role details so far, here are {len(recs)} SHL catalog assessments that best match the need.{type_phrase}"
    return {"reply": reply, "recommendations": recs, "end_of_conversation": True}
