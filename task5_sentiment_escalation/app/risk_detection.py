import re


RISK_PATTERNS = {
    "account_compromise": [
        r"\b(account|profile)\s+(hacked|compromised|taken over)\b",
        r"\b(someone|someone else|an unknown person)\s+(accessed|logged into|entered)\s+my account\b",
        r"\b(unauthorized|unknown|unrecognised|unrecognized)\s+(login|access|sign.?in)\b",
        r"\b(account access|account takeover)\b",
        r"\bmera account hack ho gaya\b",
        r"\bkisi ne mera account access kiya\b",
    ],

    "duplicate_payment": [
        r"\b(duplicate|double|multiple)\s+(payment|charge|deduction|debit)\b",
        r"\bcharged (twice|two times|three times)\b",
        r"\bcharged more than once\b",
        r"\b(payment|amount|money)\s+(was\s+)?deducted\s+(twice|two times|three times|multiple times)\b",
        r"\bpayment deducted multiple times\b",
        r"\bpaise (do|teen|twice|three) baar kat(e| gaya| gaye)\b",
        r"\bmera payment (do|teen) baar deduct\b",
    ],

    "unauthorized_transaction": [
        r"\b(unauthorized|unrecognized|unrecognised|unknown)\s+(transaction|payment|withdrawal|purchase)\b",
        r"\btransaction(s)? i did not make\b",
        r"\bpayment i did not authorize\b",
        r"\bmoney withdrawn without my permission\b",
        r"\bsomeone used my card without permission\b",
        r"\bmaine ye transaction nahi kiya\b",
        r"\bmaine payment nahi ki\b",
    ],

    "legal_threat": [
        r"\b(sue you|sue your company|take legal action)\b",
        r"\b(legal notice|lawyer|attorney|consumer court)\b",
        r"\b(file|filing|filed) (a )?(police )?complaint\b",
        r"\b(report you to the authorities)\b",
        r"\bconsumer forum\b",
        r"\bcase karunga\b",
    ],

    "data_breach": [
        r"\b(data breach|data leaked|data leak)\b",
        r"\b(personal information|personal data)\s+(was\s+)?(exposed|leaked|stolen)\b",
        r"\b(customer data|user data)\s+(was\s+)?(exposed|leaked|stolen)\b",
        r"\bmy private information was shared\b",
        r"\bpasswords were leaked\b",
    ],
}


RISK_REASONS = {
    "account_compromise": "Possible account compromise or unauthorized account access.",
    "duplicate_payment": "Possible duplicate payment or repeated financial deduction.",
    "unauthorized_transaction": "Possible unauthorized financial transaction.",
    "legal_threat": "Customer mentioned legal action or a formal complaint.",
    "data_breach": "Possible exposure or theft of personal or customer data.",
}


def detect_high_risk(message):
    """
    Detect high-risk customer issues independently of sentiment.

    A calm or neutral message can still trigger a risk detection.
    """

    if not isinstance(message, str) or not message.strip():
        raise ValueError("Message cannot be empty.")

    normalized = message.lower()
    detected_risks = []
    matched_indicators = []

    for risk_type, patterns in RISK_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, normalized, re.IGNORECASE):
                detected_risks.append(risk_type)
                matched_indicators.append({
                    "risk_type": risk_type,
                    "matched_pattern": pattern,
                })
                break

    return {
        "is_high_risk": bool(detected_risks),
        "risk_categories": detected_risks,
        "reasons": [
            RISK_REASONS[risk]
            for risk in detected_risks
        ],
        "matched_indicators": matched_indicators,
    }
