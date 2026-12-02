from src.indic_translator import _translate_batch, LANGUAGE_TAGS
from indicnlp.transliterate.unicode_transliterate import UnicodeIndicTransliterator

samples = [
    "Please check order ORD-12345.",
    "Please contact support@example.com for help.",
    "Please visit https://example.com/help.",
    "Please check SKU-12345 and product code PRD-450.",
    "Please call +91 98765 43210.",
    "Please check the date 2026-12-01.",
]

for language, tag in LANGUAGE_TAGS.items():
    print(f"\n========== {language.upper()} ==========")

    outputs = _translate_batch(
        samples,
        [tag] * len(samples),
        "en-indic",
    )

    for source, output in zip(samples, outputs):
        if language in ("kn", "te"):
            output = UnicodeIndicTransliterator.transliterate(
                output, "hi", language
            )

        print(f"\nSOURCE: {source}")
        print(f"OUTPUT: {output}")

        for value in (
            "ORD-12345",
            "support@example.com",
            "https://example.com/help",
            "SKU-12345",
            "PRD-450",
            "+91 98765 43210",
            "2026-12-01",
        ):
            if value in source:
                print(f"PRESERVED {value}: {value in output}")
