from src.indic_translator import _translate_batch, LANGUAGE_TAGS
from indicnlp.transliterate.unicode_transliterate import UnicodeIndicTransliterator

surrogates = [
    "Please check the order reference number.",
    "Please contact support using the email address.",
    "Please visit the website address.",
    "Please check the date.",
    "Please contact the phone number.",
    "Please check the product code.",
]

for language, tag in LANGUAGE_TAGS.items():
    print(f"\n========== {language.upper()} ==========")

    results = _translate_batch(
        surrogates,
        [tag] * len(surrogates),
        "en-indic",
    )

    for source, result in zip(surrogates, results):
        if language in ("kn", "te"):
            result = UnicodeIndicTransliterator.transliterate(
                result, "hi", language
            )

        print(f"\nEN: {source}")
        print(f"IN: {result}")
