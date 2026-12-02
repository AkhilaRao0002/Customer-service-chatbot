
import re


# ---------------------------------------------------------
# COMMON SPELLING CORRECTIONS
# ---------------------------------------------------------

SPELLING_CORRECTIONS = {
    "helo": "hello",
    "helllo": "hello",
    "hii": "hi",
    "plz": "please",
    "pls": "please",
    "infromation": "information",
    "informtion": "information",
    "cours": "course",
    "coures": "course",
    "recieve": "receive",
    "adress": "address",
    "ordr": "order",
    "delivary": "delivery",
    "refnd": "refund",
    "paymnt": "payment",
    "subscrption": "subscription",
}


# ---------------------------------------------------------
# TRANSLITERATION SPELLING NORMALIZATION
# ---------------------------------------------------------

TRANSLITERATION_CORRECTIONS = {
    "hindi": {
        "mujhey": "mujhe",
        "chahiye": "chahiye",
        "nhi": "nahi",
        "nai": "nahi",
        "ha": "haan",
    },
    "kannada": {
        "nanage": "nanage",
        "beku": "beku",
        "illa": "illa",
        "namaskara": "namaskara",
    },
    "telugu": {
        "naaku": "naaku",
        "kavali": "kavali",
        "kaavali": "kavali",
        "ledu": "ledu",
    },
}


LANGUAGE_CODE_MAP = {
    "hi": "hindi",
    "kn": "kannada",
    "te": "telugu",
}


# ---------------------------------------------------------
# ENTITY PROTECTION PATTERNS
# ---------------------------------------------------------

ENTITY_PATTERNS = [
    # Email addresses
    re.compile(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
    ),

    # URLs
    re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE),

    # Dates: 2026-11-01, 01/11/2026, 01-11-2026
    re.compile(
        r"\b(?:\d{4}[-/]\d{1,2}[-/]\d{1,2}|"
        r"\d{1,2}[-/]\d{1,2}[-/]\d{2,4})\b"
    ),

    # Order IDs and ticket IDs
    re.compile(
        r"\b(?:ORD|ORDER|TKT|TICKET)[-_#]?[A-Z0-9-]+\b",
        re.IGNORECASE,
    ),

    # Product codes such as ABC-123, PRD_450, SKU123
    re.compile(
        r"\b(?:SKU|PRD|PROD)[-_]?[A-Z0-9-]+|"
        r"[A-Z]{2,}[-_]\d{2,}[A-Z0-9-]*\b",
        re.IGNORECASE,
    ),

    # Phone numbers
    re.compile(
        r"(?<!\w)(?:\+?\d[\d\s().-]{7,}\d)(?!\w)"
    ),
]


# ---------------------------------------------------------
# ENTITY EXTRACTION AND PROTECTION
# ---------------------------------------------------------

def find_protected_entities(text, additional_entities=None):
    """
    Find structured entities and explicitly supplied customer names.

    Names should be supplied by the conversation manager because
    automatic name recognition can be unreliable.
    """

    entities = []

    for pattern in ENTITY_PATTERNS:
        for match in pattern.finditer(text):
            entities.append(match.group())

    for entity in additional_entities or []:
        if isinstance(entity, str) and entity.strip():
            entities.append(entity.strip())

    # Remove duplicates while preserving order.
    unique_entities = list(dict.fromkeys(entities))

    return sorted(
        unique_entities,
        key=len,
        reverse=True,
    )


def protect_entities(text, entities):
    """
    Replace protected entities with placeholders.

    Returns protected text and a placeholder mapping.
    """

    placeholders = {}
    protected_text = text

    for index, entity in enumerate(entities):
        placeholder = f"ENTITYPLACEHOLDER{index}TOKEN"

        pattern = re.compile(
            re.escape(entity),
            re.IGNORECASE,
        )

        if pattern.search(protected_text):
            protected_text = pattern.sub(
                lambda match: placeholder,
                protected_text,
            )

            placeholders[placeholder] = entity

    return protected_text, placeholders


def restore_entities(text, placeholders):
    """Restore original protected entity values."""

    for placeholder, original in placeholders.items():
        text = text.replace(placeholder, original)

    return text


# ---------------------------------------------------------
# WORD NORMALIZATION
# ---------------------------------------------------------

def normalize_words(text, language=None):
    """Correct known spelling variations without modifying unknown words."""

    corrections = dict(SPELLING_CORRECTIONS)

    language_name = LANGUAGE_CODE_MAP.get(
        language,
        language,
    )

    if language_name in TRANSLITERATION_CORRECTIONS:
        corrections.update(
            TRANSLITERATION_CORRECTIONS[language_name]
        )

    def replace_word(match):
        original = match.group()
        corrected = corrections.get(original.lower())

        if corrected is None:
            return original

        # Preserve initial capitalization.
        if original[0].isupper():
            return corrected.capitalize()

        return corrected

    return re.sub(
        r"\b[A-Za-z]+\b",
        replace_word,
        text,
    )


# ---------------------------------------------------------
# COMPLETE NORMALIZATION
# ---------------------------------------------------------

def normalize_text(
    text,
    language=None,
    protected_entities=None,
):
    """
    Normalize a message while preserving important entities.

    The original message is never modified.
    """

    if not isinstance(text, str):
        raise TypeError("Message must be a string.")

    original = text

    if not text.strip():
        return {
            "original": original,
            "normalized": original,
            "changed": False,
            "protected_entities": [],
        }

    entities = find_protected_entities(
        text,
        additional_entities=protected_entities,
    )

    protected_text, placeholders = protect_entities(
        text,
        entities,
    )

    normalized = normalize_words(
        protected_text,
        language=language,
    )

    normalized = restore_entities(
        normalized,
        placeholders,
    )

    return {
        "original": original,
        "normalized": normalized,
        "changed": normalized != original,
        "protected_entities": entities,
    }
