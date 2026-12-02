
import re
from decimal import Decimal, InvalidOperation
from typing import Any
from datetime import datetime

MESSAGE_PATTERNS = {
    "order_id": re.compile(
        r"\b(?:order\s*(?:id|number|no\.?)|order\s*#)"
        r"\s*(?:is\s*)?[:#-]?\s*"
        r"([A-Z0-9][A-Z0-9_-]{2,})\b",
        re.IGNORECASE,
    ),

    "date": re.compile(
        r"\b(?:(?:invoice\s*date|order\s*date|date)"
        r"\s*(?:is\s*)?[:#-]?\s*|on\s+)"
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
        r"([^,\r\n]+?)"
        r"(?=\s+\b(?:amount|total|grand\s*total|currency|"
        r"error\s*code|error|code|order\s*(?:id|number|no\.?)|"
        r"date)\b\s*[:#-]|[,.\r\n]|$)",
        re.IGNORECASE,
    ),
    "natural_product": re.compile(
    r"\b(?:ordered|purchased|bought|received|got)\s+"
    r"(?:a|an|the)?\s*"
    r"(.+?)"
    r"(?=\s+\b(?:while|but|whereas|however|"
    r"order\s*(?:id|number|no\.?)|"
    r"on\s+\d{4}-\d{2}-\d{2}|"
    r"for\s+(?:INR|USD|EUR|GBP|Rs\.?|\$)|"
    r"amount|error\s*code)\b|[,.\r\n]|$)",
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
        r"\b(?:(?:total\s*amount|amount|total|grand\s*total)"
        r"\s*[:#-]?\s*|for\s+)"
        r"(INR|Rs\.?|₹|USD|\$|EUR|€|GBP|£)?\s*"
        r"([\d,]+(?:\.\d{1,2})?)\b",
        re.IGNORECASE,
    ),
    "currency": re.compile(
        r"(?:\b(INR|USD|EUR|GBP)\b|"
        r"(?<!\w)(Rs\.?|₹|\$|€|£))",
        re.IGNORECASE,
    ),
    "error_code": re.compile(
        r"\b(?:error\s*code|error|code)"
        r"\s*(?:is\s*)?[:#-]?\s*"
        r"([A-Z][A-Z0-9_-]{1,})\b",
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


COMPARABLE_FIELDS = (
    "order_id",
    "date",
    "product",
    "quantity_ordered",
    "quantity_delivered",
    "amount",
    "currency",
    "error_code",
)

def _extract_first(pattern: re.Pattern, text: str) -> str | None:
    match = pattern.search(text)
    if not match:
        return None

    value = match.group(1).strip()
    return value or None


def _extract_message_amount(message: str) -> tuple[str | None, str | None]:
    match = MESSAGE_PATTERNS["amount"].search(message)

    if not match:
        return None, None

    currency_text = match.group(1)
    amount_text = match.group(2).replace(",", "")

    try:
        amount = Decimal(amount_text)
    except InvalidOperation:
        return None, None

    if not amount.is_finite() or amount < 0:
        return None, None

    currency = CURRENCY_MAP.get(currency_text.lower()) if currency_text else None
    return str(amount), currency


def extract_message_evidence(message: str) -> dict[str, Any]:
    """Extract labelled and clearly stated customer-message evidence."""
    if not isinstance(message, str):
        raise TypeError("message must be a string.")

    result = {
        "order_id": _extract_first(MESSAGE_PATTERNS["order_id"], message),
        "date": _extract_first(MESSAGE_PATTERNS["date"], message),
        "product": _extract_first(MESSAGE_PATTERNS["product"], message),
        "quantity_ordered": _extract_first(
            MESSAGE_PATTERNS["quantity_ordered"], message
        ),
        "quantity_delivered": _extract_first(
            MESSAGE_PATTERNS["quantity_delivered"], message
        ),
        "amount": None,
        "currency": None,
        "error_code": _extract_first(MESSAGE_PATTERNS["error_code"], message),
    }

    if result["product"] is None:
        result["product"] = _extract_first(
            MESSAGE_PATTERNS["natural_product"], message
        )

    if result["product"]:
        result["product"] = " ".join(result["product"].split()).strip(" :;")

    result["amount"], result["currency"] = _extract_message_amount(message)

    # A currency can be explicitly mentioned even if no amount was found.
    if result["currency"] is None:
        currency_match = MESSAGE_PATTERNS["currency"].search(message)
        if currency_match:
            currency_text = next(
                (group for group in currency_match.groups() if group),
                None,
            )
            if currency_text:
                result["currency"] = CURRENCY_MAP.get(currency_text.lower())

    return result


def _normalize(field: str, value: Any) -> Any:
    """Normalize formatting differences before comparing values."""
    if value is None:
        return None
    if field in {"quantity_ordered", "quantity_delivered"}:
        try:
            return int(str(value).strip())
        except (ValueError, TypeError):
            return str(value).strip()

    if field in {"order_id", "error_code"}:
        return str(value).strip().upper()

    if field == "product":
        return " ".join(str(value).casefold().split()).strip(" .,;:")

    if field == "amount":
        try:
            return Decimal(str(value).replace(",", ""))
        except InvalidOperation:
            return str(value).strip()


    if field == "date":
        text = str(value).strip()

        for date_format in (
            "%Y-%m-%d",
            "%d/%m/%Y",
            "%m/%d/%Y",
            "%d-%m-%Y",
            "%m-%d-%Y",
            "%d %B %Y",
            "%d %b %Y",
            "%B %d %Y",
            "%B %d, %Y",
            "%b %d %Y",
            "%b %d, %Y",
        ):
            try:
                return datetime.strptime(
                    text, date_format
                ).date().isoformat()
            except ValueError:
                continue

        # Keep unrecognized or ambiguous dates unchanged.
        return text


    if field == "currency":
        text = str(value).strip()
        return CURRENCY_MAP.get(text.lower(), text.upper())

    return value


def compare_evidence(
    customer_message: str,
    document_evidence: dict[str, Any],
) -> dict[str, Any]:
    """
    Compare customer-provided values with document evidence.

    Only fields explicitly mentioned by the customer are compared.
    Document-internal discrepancies are checked separately.
    """
    message_evidence = extract_message_evidence(customer_message)

    matches = []
    conflicts = []
    unverified = []

    # Compare only fields explicitly mentioned by the customer.
    for field in COMPARABLE_FIELDS:
        message_value = message_evidence.get(field)
        document_value = document_evidence.get(field)

        # The customer did not mention this field.
        # It should not be treated as missing information.
        if message_value is None:
            continue

        # Customer mentioned it, but the document has no corresponding value.
        if document_value is None:
            unverified.append({
                "field": field,
                "message_value": message_value,
                "document_value": None,
                "reason": "Value not found in the document.",
            })
            continue

        if _normalize(field, message_value) == _normalize(field, document_value):
            matches.append({
                "field": field,
                "message_value": message_value,
                "document_value": document_value,
            })
        else:
            conflicts.append({
                "field": field,
                "message_value": message_value,
                "document_value": document_value,
                "reason": "Customer message and document disagree.",
                "comparison_type": "message_vs_document",
            })

    # Check for quantity discrepancies within the document itself.
    ordered = document_evidence.get("quantity_ordered")
    delivered = document_evidence.get("quantity_delivered")

    if ordered is not None and delivered is not None:
        try:
            ordered_quantity = int(ordered)
            delivered_quantity = int(delivered)

            if ordered_quantity != delivered_quantity:
                conflicts.append({
                    "field": "quantity_delivered",
                    "ordered_value": ordered_quantity,
                    "delivered_value": delivered_quantity,
                    "reason": (
                        "Delivered quantity differs from the ordered quantity."
                    ),
                    "comparison_type": "document_internal",
                })
        except (ValueError, TypeError):
            pass

    if conflicts:
        status = "conflict"
        clarification_required = True
    elif unverified or not matches:
        status = "incomplete"
        clarification_required = True
    else:
        status = "consistent"
        clarification_required = False

    return {
        "status": status,
        "clarification_required": clarification_required,
        "message_evidence": message_evidence,
        "document_evidence": document_evidence,
        "matches": matches,
        "conflicts": conflicts,
        "unverified": unverified,
    }