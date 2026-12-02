from src.indic_translator import _translate_batch, LANGUAGE_TAGS
from indicnlp.transliterate.unicode_transliterate import UnicodeIndicTransliterator

sentences = [
    (
        "Please check the order reference number. "
        "If the order reference number is incorrect, contact support."
    ),
    (
        "Please check the email address and confirm the email address "
        "before contacting support."
    ),
    (
        "Please check the website address and visit the website address."
    ),
]

for language, tag in LANGUAGE_TAGS.items():
    print(f"\n========== {language.upper()} ==========")

    outputs = _translate_batch(
        sentences,
        [tag] * len(sentences),
        "en-indic",
    )

    for index, output in enumerate(outputs, 1):
        if language in ("kn", "te"):
            output = UnicodeIndicTransliterator.transliterate(
                output, "hi", language
            )

        print(f"\nCASE {index}:")
        print(output)
