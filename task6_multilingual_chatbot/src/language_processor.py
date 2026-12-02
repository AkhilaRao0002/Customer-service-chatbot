
import re

from langdetect import detect_langs, LangDetectException

from .config import (
    ACTIVE_LANGUAGES,
    LANGUAGE_CONFIDENCE_THRESHOLD,
)


# ---------------------------------------------------------
# SCRIPT DETECTION
# ---------------------------------------------------------

SCRIPT_PATTERNS = {
    "hi": re.compile(r"[\u0900-\u097F]"),
    "kn": re.compile(r"[\u0C80-\u0CFF]"),
    "te": re.compile(r"[\u0C00-\u0C7F]"),
}

# Sanskrit and Hindi share Devanagari.
# These vocabulary indicators help distinguish Sanskrit.
SANSKRIT_DEVANAGARI_HINTS = {
    "नमस्कारः", "अस्ति", "भवति", "भवन्ति",
    "अहम्", "त्वम्", "वयम्", "किम्", "कथम्",
    "धन्यवादः", "मम", "तव", "विद्यालयः",
    "पुस्तकम्", "जलम्", "भोजनम्", "संस्कृतम्",
}

SANSKRIT_LATIN_HINTS = {
    "namaskarah", "asti", "bhavati",
    "bhavanti", "aham", "tvam", "vayam", "kim",
    "katham", "dhanyavadah", "mama",
    "tava", "vidyalayah", "pustakam", "jalam",
    "bhojanam", "sanskritam","pathami",
}


def detect_script_languages(text: str) -> set:
    """Identify Indian languages from native-script indicators."""

    detected = set()

    for language, pattern in SCRIPT_PATTERNS.items():
        if pattern.search(text):
            detected.add(language)

    words = set(text.split())

    if words.intersection(SANSKRIT_DEVANAGARI_HINTS):
        detected.add("sa")

    return detected


def _detect_sanskrit_devanagari(text: str) -> bool:
    """Check for known Sanskrit vocabulary in Devanagari text."""

    words = set(text.split())
    return bool(words.intersection(SANSKRIT_DEVANAGARI_HINTS))


# ---------------------------------------------------------
# TRANSLITERATION INDICATORS
# ---------------------------------------------------------

TRANSLITERATION_HINTS = {
    "hi": {
        "namaste", "mujhe", "chahiye", "kaise", "hai",
        "nahi", "haan", "mera", "aap", "kya",
    },
    "kn": {
        "namaskara", "nanage", "beku", "illa", "hege",
        "hogi", "sari", "enu", "nanna", "nimma",
    },
    "te": {
        "namaskaram", "naaku", "kaavali", "ledu", "ela",
        "meeru", "nenu", "avunu", "kavali",
    },
    "sa": SANSKRIT_LATIN_HINTS,
}


def detect_transliteration(text: str) -> dict:
    """Identify possible transliterated Indian-language words."""

    words = set(re.findall(r"[a-zA-Z]+", text.lower()))

    matches = {}

    for language, hints in TRANSLITERATION_HINTS.items():
        found = words.intersection(hints)

        if found:
            matches[language] = sorted(found)

    if not matches:
        return {
            "is_transliterated": False,
            "language": None,
            "matched_words": [],
        }

    language = max(
        matches,
        key=lambda key: len(matches[key])
    )

    return {
        "is_transliterated": True,
        "language": language,
        "matched_words": matches[language],
    }


# ---------------------------------------------------------
# LANGUAGE DETECTION
# ---------------------------------------------------------

def detect_language(text: str, previous_language: str = "en") -> dict:
    """Detect the primary language of a message."""

    if not isinstance(text, str) or not text.strip():
        return {
            "language": None,
            "confidence": 0.0,
            "detected_languages": [],
            "is_mixed": False,
            "is_transliterated": False,
            "needs_clarification": True,
            "reason": "Empty or invalid message.",
        }

    text = text.strip()

    script_languages = detect_script_languages(text)

    has_devanagari = bool(SCRIPT_PATTERNS["hi"].search(text))

    # Sanskrit-specific native vocabulary takes precedence
    # over the shared Devanagari script classification.
    if has_devanagari and _detect_sanskrit_devanagari(text):
        script_languages.discard("hi")
        script_languages.add("sa")

    if len(script_languages) > 1:
        return {
            "language": previous_language,
            "confidence": 0.0,
            "detected_languages": sorted(script_languages),
            "is_mixed": True,
            "is_transliterated": False,
            "needs_clarification": True,
            "reason": "Multiple language indicators detected.",
        }

    if len(script_languages) == 1:
        language = next(iter(script_languages))

        if language not in ACTIVE_LANGUAGES:
            return {
                "language": None,
                "confidence": 1.0,
                "detected_languages": [language],
                "is_mixed": False,
                "is_transliterated": False,
                "needs_clarification": True,
                "reason": "Detected language is not enabled.",
            }

        return {
            "language": language,
            "confidence": 0.95 if language == "sa" else 1.0,
            "detected_languages": [language],
            "is_mixed": False,
            "is_transliterated": False,
            "needs_clarification": False,
            "reason": (
                "Possible Sanskrit identified using vocabulary."
                if language == "sa"
                else "Language identified using native script."
            ),
        }

    transliteration = detect_transliteration(text)

    if transliteration["is_transliterated"]:
        language = transliteration["language"]

        if language in ACTIVE_LANGUAGES:
            return {
                "language": language,
                "confidence": 0.75,
                "detected_languages": [language],
                "is_mixed": False,
                "is_transliterated": True,
                "needs_clarification": False,
                "reason": "Possible transliteration identified using vocabulary.",
            }

    try:
        predictions = detect_langs(text)
    except LangDetectException:
        predictions = []

    supported_predictions = [
        prediction
        for prediction in predictions
        if prediction.lang in ACTIVE_LANGUAGES
    ]

    if supported_predictions:
        best = supported_predictions[0]

        return {
            "language": best.lang,
            "confidence": float(best.prob),
            "detected_languages": [
                prediction.lang
                for prediction in supported_predictions
            ],
            "is_mixed": False,
            "is_transliterated": False,
            "needs_clarification": (
                best.prob < LANGUAGE_CONFIDENCE_THRESHOLD
            ),
            "reason": "Language identified using statistical detection.",
        }

    return {
        "language": previous_language,
        "confidence": 0.0,
        "detected_languages": [previous_language],
        "is_mixed": False,
        "is_transliterated": False,
        "needs_clarification": False,
        "reason": "Insufficient text for detection; retaining conversation language.",
    }


# ---------------------------------------------------------
# MIXED-LANGUAGE DETECTION
# ---------------------------------------------------------

def detect_mixed_language(text: str) -> dict:
    """Detect messages containing multiple language indicators."""

    languages = detect_script_languages(text)

    if _detect_sanskrit_devanagari(text):
        languages.discard("hi")
        languages.add("sa")

    if len(languages) > 1:
        return {
            "is_mixed": True,
            "languages": sorted(languages),
        }

    if len(languages) == 1:
        language = next(iter(languages))
        has_latin = bool(re.search(r"[A-Za-z]", text))

        return {
            "is_mixed": has_latin,
            "languages": (
                [language, "en"] if has_latin else [language]
            ),
        }

    transliteration = detect_transliteration(text)

    if transliteration["is_transliterated"]:
        language = transliteration["language"]

        english_indicators = {
            "my", "order", "please", "help", "refund",
            "payment", "account", "working", "where",
            "when", "how", "the", "and", "your",
        }

        words = set(re.findall(r"[a-zA-Z]+", text.lower()))
        has_english = bool(words.intersection(english_indicators))

        return {
            "is_mixed": has_english,
            "languages": (
                [language, "en"] if has_english else [language]
            ),
        }

    return {
        "is_mixed": False,
        "languages": [],
    }
# ---------------------------------------------------------
# COMPLETE MESSAGE ANALYSIS
# ---------------------------------------------------------

def analyze_language(text: str, previous_language: str = "en") -> dict:
    """Combine language, mixed-language and transliteration analysis."""

    result = detect_language(text, previous_language)

    mixed = detect_mixed_language(text)
    transliteration = detect_transliteration(text)

    result["is_mixed"] = mixed["is_mixed"]
    result["transliterated_languages"] = (
        transliteration["matched_words"]
    )

    if transliteration["is_transliterated"]:
        result["is_transliterated"] = True

        if result["needs_clarification"]:
            result["language"] = transliteration["language"]
            result["needs_clarification"] = False
            result["confidence"] = 0.75
            result["reason"] = (
                "Possible transliteration identified using known words."
            )

    return result
