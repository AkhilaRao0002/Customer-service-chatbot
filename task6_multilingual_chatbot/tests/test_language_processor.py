
from src.language_processor import (
    detect_language,
    detect_mixed_language,
    detect_transliteration,
    analyze_language,
)


def test_detect_kannada():
    result = detect_language("ನನಗೆ ಕೋರ್ಸ್ ಬಗ್ಗೆ ಮಾಹಿತಿ ಬೇಕು")
    assert result["language"] == "kn"


def test_detect_hindi():
    result = detect_language("मुझे कोर्स की जानकारी चाहिए")
    assert result["language"] == "hi"


def test_detect_telugu():
    result = detect_language("నాకు కోర్సు గురించి సమాచారం కావాలి")
    assert result["language"] == "te"


def test_detect_english():
    result = detect_language("I need information about the course")
    assert result["language"] == "en"


def test_detect_mixed_script():
    result = detect_mixed_language(
        "ನನಗೆ course ಬಗ್ಗೆ ಮಾಹಿತಿ ಬೇಕು"
    )
    assert result["is_mixed"] is True


def test_detect_hindi_transliteration():
    result = detect_transliteration(
        "Mujhe course ki information chahiye"
    )
    assert result["is_transliterated"] is True
    assert result["language"] == "hi"


def test_detect_kannada_transliteration():
    result = detect_transliteration("Nanage course beku")
    assert result["language"] == "kn"


def test_detect_telugu_transliteration():
    result = detect_transliteration("Naaku course kavali")
    assert result["language"] == "te"


def test_empty_message():
    result = analyze_language("")
    assert result["needs_clarification"] is True
def test_detect_sanskrit_devanagari():
    result = analyze_language("अहम् संस्कृतम् पठामि")

    assert result["language"] == "sa"
    assert result["needs_clarification"] is False


def test_detect_sanskrit_transliteration():
    result = analyze_language("aham sanskritam pathami")

    assert result["language"] == "sa"
    assert result["is_transliterated"] is True
    assert result["is_mixed"] is False


def test_detect_sanskrit_mixed_with_english():
    result = analyze_language("aham need help")

    assert result["language"] == "sa"
    assert result["is_transliterated"] is True
    assert result["is_mixed"] is True


def test_hindi_still_detected_correctly():
    result = analyze_language("मुझे मदद चाहिए")

    assert result["language"] == "hi"
    assert result["needs_clarification"] is False

def test_namaste_is_not_misclassified_as_sanskrit():
    result = analyze_language("नमस्ते")

    assert result["language"] == "hi"