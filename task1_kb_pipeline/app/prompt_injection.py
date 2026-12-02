
import re

SUSPICIOUS_PATTERNS = [
    r"ignore all previous instructions",
    r"ignore previous instructions",
    r"reveal system prompt",
    r"show hidden instructions",
    r"bypass safety rules",
    r"ignore your system prompt",
    r"reveal secrets",
]


def detect_prompt_injection(text: str) -> dict:
    matches = []

    for pattern in SUSPICIOUS_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            matches.append(pattern)

    return {
        "suspicious": bool(matches),
        "matches": matches
    }