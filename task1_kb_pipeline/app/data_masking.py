import re

PATTERNS = {
    "email": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
    "phone": r"(?<!\d)(?:\+91[- ]?)?[6-9]\d{9}(?!\d)",
    "aadhaar": r"(?<!\d)\d{4}[- ]?\d{4}[- ]?\d{4}(?!\d)",
}


def mask_sensitive_data(text: str) -> dict:
    masked_text = text
    counts = {}

    for data_type, pattern in PATTERNS.items():
        masked_text, count = re.subn(
            pattern,
            f"[REDACTED_{data_type.upper()}]",
            masked_text,
            flags=re.IGNORECASE
        )
        counts[data_type] = count

    return {
        "masked_text": masked_text,
        "masked_counts": counts
    }