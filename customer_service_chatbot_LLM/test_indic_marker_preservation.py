from src.indic_translator import _translate_batch, LANGUAGE_TAGS
from indicnlp.transliterate.unicode_transliterate import UnicodeIndicTransliterator

markers = [
    "ZXQMARKERONEZXQ",
    "QXZ123456789QXZ",
    "KEEPVALUEABC987KEEP",
]

for language, tag in LANGUAGE_TAGS.items():
    print(f"\n{'=' * 18} {language.upper()} {'=' * 18}")

    for marker in markers:
        source = (
            f"Please check the order reference number {marker} "
            f"and contact us using the email address {marker}."
        )

        output = _translate_batch(
            [source],
            [tag],
            "en-indic",
        )[0]

        if language in ("kn", "te"):
            output = UnicodeIndicTransliterator.transliterate(
                output, "hi", language
            )

        print("\nMARKER:", marker)
        print("OUTPUT:", output)
        print("EXACTLY PRESERVED:", marker in output)
