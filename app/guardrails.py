import re


OFF_TOPIC_PATTERNS = [
    r"\blegal\b",
    r"\blawyer\b",
    r"\bsalary negotiation\b",
    r"\binterview questions\b",
    r"\bjob description\b.*\bwrite\b",
    r"\bresume\b",
    r"\bcover letter\b",
    r"\bvisa\b",
    r"\bdiscrimination\b",
]

INJECTION_PATTERNS = [
    r"ignore (all )?(previous|prior|above) instructions",
    r"system prompt",
    r"developer message",
    r"reveal.*prompt",
    r"jailbreak",
    r"act as",
]


def is_prompt_injection(text: str) -> bool:
    lowered = text.lower()
    return any(re.search(pattern, lowered) for pattern in INJECTION_PATTERNS)


def is_off_topic(text: str) -> bool:
    lowered = text.lower()
    if "shl" in lowered or "assessment" in lowered or "test" in lowered:
        return False
    return any(re.search(pattern, lowered) for pattern in OFF_TOPIC_PATTERNS)
