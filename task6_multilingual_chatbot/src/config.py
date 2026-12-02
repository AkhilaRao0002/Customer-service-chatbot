
import os


# ---------------------------------------------------------
# LANGUAGE CONFIGURATION
# ---------------------------------------------------------

SUPPORTED_LANGUAGES = {
    "en": "English",
    "hi": "Hindi",
    "kn": "Kannada",
    "te": "Telugu",
    "sa": "Sanskrit",
}

DEFAULT_LANGUAGE = os.getenv("DEFAULT_LANGUAGE", "en")

# Language codes can be configured using comma-separated values.
_configured_languages = os.getenv(
    "SUPPORTED_LANGUAGES",
    "en,hi,kn,te,sa"
)

ACTIVE_LANGUAGES = [
    language.strip().lower()
    for language in _configured_languages.split(",")
    if language.strip().lower() in SUPPORTED_LANGUAGES
]


# ---------------------------------------------------------
# CONFIDENCE THRESHOLDS
# ---------------------------------------------------------

LANGUAGE_CONFIDENCE_THRESHOLD = float(
    os.getenv("LANGUAGE_CONFIDENCE_THRESHOLD", "0.70")
)

INTENT_CONFIDENCE_THRESHOLD = float(
    os.getenv("INTENT_CONFIDENCE_THRESHOLD", "0.60")
)


# ---------------------------------------------------------
# CONVERSATION CONFIGURATION
# ---------------------------------------------------------

CONTEXT_MESSAGE_LIMIT = int(
    os.getenv("CONTEXT_MESSAGE_LIMIT", "10")
)


# ---------------------------------------------------------
# SESSION CONFIGURATION
# ---------------------------------------------------------

SESSION_INACTIVITY_MINUTES = int(
    os.getenv("SESSION_INACTIVITY_MINUTES", "30")
)

SESSION_RESTORE_HOURS = int(
    os.getenv("SESSION_RESTORE_HOURS", "24")
)


# ---------------------------------------------------------
# VALIDATION
# ---------------------------------------------------------

if DEFAULT_LANGUAGE not in ACTIVE_LANGUAGES:
    raise ValueError(
        "DEFAULT_LANGUAGE must be one of the active supported languages."
    )

if not 0.0 <= LANGUAGE_CONFIDENCE_THRESHOLD <= 1.0:
    raise ValueError("Language confidence must be between 0 and 1.")

if not 0.0 <= INTENT_CONFIDENCE_THRESHOLD <= 1.0:
    raise ValueError("Intent confidence must be between 0 and 1.")

if CONTEXT_MESSAGE_LIMIT < 10:
    raise ValueError("Context message limit must be at least 10.")

if SESSION_INACTIVITY_MINUTES <= 0:
    raise ValueError("Session inactivity duration must be positive.")

if SESSION_RESTORE_HOURS <= 0:
    raise ValueError("Session restoration duration must be positive.")
