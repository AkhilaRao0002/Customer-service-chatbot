import re
import pytest

from src.response_translator import translate_response


@pytest.mark.parametrize(
    "language",
    ["hi", "kn", "te", "sa"],
)
def test_supported_language_translation(language):
    result = translate_response(
        "Your request has been received.",
        language,
        lambda prompt: "Translated response",
    )

    assert result == "Translated response"


def test_english_response_is_not_translated():
    result = translate_response(
        "Your request has been received.",
        "en",
        lambda prompt: pytest.fail("Translator should not be called"),
    )

    assert result == "Your request has been received."


def test_empty_response_is_preserved():
    result = translate_response(
        "",
        "hi",
        lambda prompt: pytest.fail("Translator should not be called"),
    )

    assert result == ""


def test_unsupported_language_preserves_response():
    original = "Your order is being processed."

    result = translate_response(
        original,
        "fr",
        lambda prompt: pytest.fail("Translator should not be called"),
    )

    assert result == original


def test_entity_placeholders_are_restored():
    original = "Your order ORD-12345 will arrive on 2026-11-01."

    captured_prompt = {}

    def fake_translator(prompt):
        captured_prompt["value"] = prompt

        placeholders = re.findall(
            r"ENTITYPLACEHOLDER\d+TOKEN",
            prompt,
        )

        assert placeholders

        return "Order " + " ".join(placeholders) + " is confirmed."

    result = translate_response(
        original,
        "hi",
        fake_translator,
    )

    assert "ORD-12345" in result
    assert "2026-11-01" in result
    assert "ENTITYPLACEHOLDER" not in result


def test_missing_placeholder_returns_original():
    original = "Your order ORD-12345 is confirmed."

    result = translate_response(
        original,
        "kn",
        lambda prompt: "Your order is confirmed.",
    )

    assert result == original


def test_translation_failure_returns_original():
    original = "Your refund is being processed."

    def failing_translator(prompt):
        raise RuntimeError("Translation service unavailable")

    result = translate_response(
        original,
        "te",
        failing_translator,
    )

    assert result == original


def test_empty_translation_returns_original():
    original = "Your ticket has been created."

    result = translate_response(
        original,
        "sa",
        lambda prompt: "   ",
    )

    assert result == original