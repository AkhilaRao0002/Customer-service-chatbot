from src.indic_translator import translate_from_english

cases = {
    "single_id": (
        "Please check order reference number ORD-12345."
    ),
    "email_and_id": (
        "Please check order reference number ORD-12345 "
        "and contact support using the email address support@example.com."
    ),
    "repeated_entities": (
        "Please check reference number ORD-12345. "
        "If reference number ORD-12345 is incorrect, contact support."
    ),
    "url_and_date": (
        "Please visit the website address and check the date."
    ),
}

for language in ("hi", "kn", "te", "sa"):
    print(f"\n========== {language.upper()} ==========")

    for name, sentence in cases.items():
        result = translate_from_english(sentence, language)
        print(f"\n{name}:")
        print(result)
