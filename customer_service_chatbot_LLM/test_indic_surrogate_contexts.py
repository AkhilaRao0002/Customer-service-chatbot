from src.indic_translator import _translate_batch, LANGUAGE_TAGS
from indicnlp.transliterate.unicode_transliterate import UnicodeIndicTransliterator

samples = [
    (
        "Please check the order reference number and contact us "
        "using the email address."
    ),
    (
        "If the order reference number is incorrect, check the "
        "order reference number again."
    ),
    (
        "Please check the product code, visit the website address, "
        "and verify the date."
    ),
    (
        "Contact us using the email address or visit the website address."
    ),
]

for language, tag in LANGUAGE_TAGS.items():
    print(f"\n{'=' * 18} {language.upper()} {'=' * 18}")

    outputs = _translate_batch(
        samples,
        [tag] * len(samples),
        "en-indic",
    )

    for index, (source, output) in enumerate(zip(samples, outputs), 1):
        if language in ("kn", "te"):
            output = UnicodeIndicTransliterator.transliterate(
                output, "hi", language
            )

        print(f"\nTEST {index}")
        print("SOURCE:", source)
        print("OUTPUT:", output)
