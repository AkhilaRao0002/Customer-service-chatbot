
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any


# Capture product/item text only until the next recognized field label.
FIELD_PATTERNS = {
    "order_id": re.compile(
    r"\b(?:"
    r"order\s*(?:id|number|no\.?)"
    r"|order\s*#"
    r")\s*(?:[:#-]\s*|\bis\s+)?"
    r"([A-Z0-9][A-Z0-9_-]{2,})\b",
    re.IGNORECASE,
    ),
    "date": re.compile(
    r"\b(?:invoice\s*date|order\s*date|date)\s*[:#-]?\s*"
    r"("
    r"\d{4}-\d{2}-\d{2}"
    r"|\d{1,2}[/-]\d{1,2}[/-]\d{2,4}"
    r"|\d{1,2}\s+(?:January|February|March|April|May|June|"
    r"July|August|September|October|November|December)\s+\d{4}"
    r"|(?:January|February|March|April|May|June|July|August|"
    r"September|October|November|December)\s+\d{1,2},?\s+\d{4}"
    r")\b",
    re.IGNORECASE,
),
    "product": re.compile(
        r"\b(?:product(?:\s*name)?|item(?:\s*name)?|"
        r"course(?:\s*name)?|subscription(?:\s*name)?|"
        r"learning\s*plan|study\s*material|"
        r"service(?:\s*name)?)\s*[:#-]\s*"
        r"(.*?)"
        r"(?=\s+\b(?:"
        r"order\s*(?:id|number|no\.?)|order\s*#|"
        r"invoice\s*date|order\s*date|date|"
        r"total\s*amount|amount|grand\s*total|total|"
        r"currency|error\s*code|error|code"
        r")\b\s*[:#-]|$)",
        re.IGNORECASE,
    ),
    "quantity_ordered": re.compile(
        r"\b(?:quantity\s*ordered|ordered\s*quantity|"
        r"qty\s*ordered)\s*[:#-]?\s*(\d+)\b",
        re.IGNORECASE,
    ),
    "quantity_delivered": re.compile(
        r"\b(?:quantity\s*delivered|delivered\s*quantity|"
        r"quantity\s*received|received\s*quantity|"
        r"qty\s*delivered|qty\s*received)\s*[:#-]?\s*(\d+)\b",
        re.IGNORECASE,
    ),
    "amount": re.compile(
        r"\b(?:total\s*amount|grand\s*total|amount|total)\s*[:#-]?\s*"
        r"(INR|Rs\.?|₹|USD|\$|EUR|€|GBP|£)?\s*"
        r"([\d,]+(?:\.\d{1,2})?)\b",
        re.IGNORECASE,
    ),

    "error_code": re.compile(
        r"\b(?:error\s*code|error|code)\s*"
        r"(?:(?:[:#-]\s*)|(?:is\s+))"
        r"([A-Z0-9_-]{2,})\b",
        re.IGNORECASE,
    ),

}

CURRENCY_MAP = {
    "inr": "INR",
    "rs": "INR",
    "rs.": "INR",
    "₹": "INR",
    "usd": "USD",
    "$": "USD",
    "eur": "EUR",
    "€": "EUR",
    "gbp": "GBP",
    "£": "GBP",
}


def _extract_first(pattern: re.Pattern, text: str) -> str | None:
    """Return the first labelled match, or None when not found."""
    match = pattern.search(text)
    if not match:
        return None

    return match.group(1).strip() or None


def _extract_amount(text: str) -> dict[str, Any]:
    """Extract amount and currency without assuming a missing currency."""
    match = FIELD_PATTERNS["amount"].search(text)

    if not match:
        return {"amount": None, "currency": None}

    currency_text = match.group(1)
    amount_text = match.group(2).replace(",", "")

    try:
        amount = Decimal(amount_text)
    except InvalidOperation:
        return {"amount": None, "currency": None}

    if not amount.is_finite() or amount < 0:
        return {"amount": None, "currency": None}

    currency = None
    if currency_text:
        currency = CURRENCY_MAP.get(currency_text.lower())

    return {
        "amount": str(amount),
        "currency": currency,
    }


def _extract_natural_language_amount(text: str) -> dict[str, Any]:
    """Extract an amount from phrases such as 'for INR 1499.00'."""
    pattern = re.compile(
        r"\b(?:for|paid|cost(?:s|ing)?|priced\s+at)\s+"
        r"(INR|Rs\.?|₹|USD|\$|EUR|€|GBP|£)?\s*"
        r"([\d,]+(?:\.\d{1,2})?)\b",
        re.IGNORECASE,
    )

    match = pattern.search(text)
    if not match:
        return {"amount": None, "currency": None}

    currency_text = match.group(1)
    amount_text = match.group(2).replace(",", "")

    try:
        amount = Decimal(amount_text)
    except InvalidOperation:
        return {"amount": None, "currency": None}

    if not amount.is_finite() or amount < 0:
        return {"amount": None, "currency": None}

    currency = CURRENCY_MAP.get(currency_text.lower()) if currency_text else None

    return {"amount": str(amount), "currency": currency}

def _extract_natural_language_date(text: str) -> str | None:
    """Extract a written date when no date label is present."""
    pattern = re.compile(
        r"\b("
        r"\d{1,2}\s+(?:January|February|March|April|May|June|"
        r"July|August|September|October|November|December)\s+\d{4}"
        r"|(?:January|February|March|April|May|June|July|August|"
        r"September|October|November|December)\s+\d{1,2},?\s+\d{4}"
        r")\b",
        re.IGNORECASE,
    )

    match = pattern.search(text)
    return match.group(1).strip() if match else None


def _extract_natural_language_product(text: str) -> str | None:
    """Extract a product name from common purchase/order phrases."""
    pattern = re.compile(
        r"\b(?:purchased|bought|ordered)\s+"
        r"(?:a|an|the)\s+"
        r"(.+?)"
        r"(?=\s+(?:for|on|at|with|using|my\s+order\b|"
        r"order\s*(?:id|number|no\.?)\b|"
        r"error\s*code\b|please\b)|[,.!?]|$)",
        re.IGNORECASE,
    )

    match = pattern.search(text)
    if not match:
        return None

    product = " ".join(match.group(1).split()).strip(" ,;")
    return product or None

def extract_evidence(ocr_text: str) -> dict[str, Any]:
    """
    Extract labelled evidence from messages or OCR text.

    Supports both education-related services and physical products.
    Missing or unrecognized values remain None.
    """
    if not isinstance(ocr_text, str):
        raise TypeError("ocr_text must be a string.")

    text = ocr_text.strip()
    amount_data = _extract_amount(text)

    if amount_data["amount"] is None:
        amount_data = _extract_natural_language_amount(text)

    product = (
        _extract_first(FIELD_PATTERNS["product"], text)
        or _extract_natural_language_product(text)
    )

    if product:
        product = " ".join(product.split()).strip(" ,;")
    return {
        "order_id": _extract_first(FIELD_PATTERNS["order_id"], text),
        "date": (
            _extract_first(FIELD_PATTERNS["date"], text)
            or _extract_natural_language_date(text)
        ),
        "product": product or None,
        "quantity_ordered": _extract_first(
            FIELD_PATTERNS["quantity_ordered"], text
        ),
        "quantity_delivered": _extract_first(
            FIELD_PATTERNS["quantity_delivered"], text
        ),
        "amount": amount_data["amount"],
        "currency": amount_data["currency"],
        "error_code": _extract_first(FIELD_PATTERNS["error_code"], text),
    }


def extract_evidence_from_file(file_path: str | Path) -> dict[str, Any]:
    """Run OCR on a supported file and extract its labelled fields."""
    from app.ocr import extract_text

    ocr_text = extract_text(file_path)
    return extract_evidence(ocr_text)
