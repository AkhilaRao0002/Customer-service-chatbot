from src.indic_translator import (
    translate_from_english,
    translate_to_english,
)

forward_tests = {
    "hi": "Please sign in to your account.",
    "kn": "Please sign in to your account.",
    "te": "Please sign in to your account.",
    "sa": "Please sign in to your account.",
}

reverse_tests = {
    "hi": "कृपया अपने खाते में साइन इन करें।",
    "kn": "ದಯವಿಟ್ಟು ನಿಮ್ಮ ಖಾತೆಗೆ ಸೈನ್ ಇನ್ ಮಾಡಿ.",
    "te": "దయచేసి మీ ఖాతాలో సైన్ ఇన్ చేయండి.",
    "sa": "कृपया स्वस्य खाते प्रवेशं कुर्वन्तु।",
}

print("\n========== ENGLISH TO INDIC ==========")

for language, sentence in forward_tests.items():
    result = translate_from_english(sentence, language)
    print(f"\n{language}: {result}")
    assert result and result != sentence, (
        f"Forward translation failed for {language}"
    )

print("\n========== INDIC TO ENGLISH ==========")

for language, sentence in reverse_tests.items():
    result = translate_to_english(sentence, language)
    print(f"\n{language}: {result}")
    assert result and result != sentence, (
        f"Reverse translation failed for {language}"
    )

print("\n========== STRUCTURED VALUE PRESERVATION ==========")

structured_tests = {
    "hi": "कृपया ORD-12345 की स्थिति जाँचें और support@example.com पर संपर्क करें।",
    "kn": "ದಯವಿಟ್ಟು ORD-12345 ಸ್ಥಿತಿಯನ್ನು ಪರಿಶೀಲಿಸಿ ಮತ್ತು support@example.com ಗೆ ಸಂಪರ್ಕಿಸಿ.",
    "te": "దయచేసి ORD-12345 స్థితిని తనిఖీ చేయండి మరియు support@example.com ను సంప్రదించండి.",
    "sa": "कृपया ORD-12345 स्थितिं पश्यतु तथा support@example.com सम्पर्कं करोतु।",
}

for language, sentence in structured_tests.items():
    result = translate_to_english(sentence, language)
    order_ok = "ORD-12345" in result
    email_ok = "support@example.com" in result

    print(
        f"{language}: Order ID={order_ok}, Email={email_ok}"
    )

    assert order_ok and email_ok, (
        f"Structured values were not preserved for {language}"
    )

print("\nPASS: All live translation and preservation checks passed.")
