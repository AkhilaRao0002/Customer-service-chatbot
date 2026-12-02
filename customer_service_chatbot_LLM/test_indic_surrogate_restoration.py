from src.indic_translator import _translate_batch, LANGUAGE_TAGS
from indicnlp.transliterate.unicode_transliterate import UnicodeIndicTransliterator

entities = {
    "ORD-12345": "order reference number",
    "support@example.com": "email address",
    "https://example.com/help": "website address",
    "SKU-12345": "product code",
    "2026-12-01": "date",
}

source = (
    "Please check the order reference number and email address. "
    "If the order reference number is incorrect, visit the website address. "
    "Also verify the product code and date."
)

print("SOURCE:", source)

for language, tag in LANGUAGE_TAGS.items():
    print(f"\n{'=' * 18} {language.upper()} {'=' * 18}")

    translated = _translate_batch(
        [source],
        [tag],
        "en-indic",
    )[0]

    if language in ("kn", "te"):
        translated = UnicodeIndicTransliterator.transliterate(
            translated, "hi", language
        )

    print("TRANSLATED:", translated)

    restored = translated

    # Restore the original values in reverse phrase-length order.
    for original, surrogate in sorted(
        entities.items(),
        key=lambda item: len(item[1]),
        reverse=True,
    ):
        restored = restored.replace(surrogate, original)

    print("RESTORED:", restored)

    print("ALL VALUES RESTORED:", all(
        original in restored for original in entities
    ))

    print("ORDER REFERENCE COUNT:", restored.count("ORD-12345"))
