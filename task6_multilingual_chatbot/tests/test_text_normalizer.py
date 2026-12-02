
from src.text_normalizer import (
    normalize_text,
    find_protected_entities,
)


def test_correct_common_spelling():
    result = normalize_text(
        "helo i need infromation about my cours"
    )

    assert result["normalized"] == (
        "hello i need information about my course"
    )


def test_preserve_order_id():
    result = normalize_text(
        "helo check order ORDR-12345"
    )

    assert "hello" in result["normalized"]
    assert "ORDR-12345" in result["normalized"]


def test_preserve_date():
    result = normalize_text(
        "plz check my order dated 01/11/2026"
    )

    assert "please" in result["normalized"]
    assert "01/11/2026" in result["normalized"]


def test_preserve_product_code():
    result = normalize_text(
        "helo check product SKU-ABC123"
    )

    assert "SKU-ABC123" in result["normalized"]


def test_preserve_customer_name():
    result = normalize_text(
        "helo contact Akhila about my order",
        protected_entities=["Akhila"],
    )

    assert "hello" in result["normalized"]
    assert "Akhila" in result["normalized"]


def test_preserve_email():
    result = normalize_text(
        "plz contact user.test@example.com"
    )

    assert "please" in result["normalized"]
    assert "user.test@example.com" in result["normalized"]


def test_hindi_transliteration_normalization():
    result = normalize_text(
        "mujhey cours chahiye",
        language="hi",
    )

    assert result["normalized"] == "mujhe course chahiye"


def test_telugu_transliteration_normalization():
    result = normalize_text(
        "naaku course kaavali",
        language="te",
    )

    assert result["normalized"] == "naaku course kavali"


def test_original_message_is_preserved():
    message = "helo i need infromation"

    result = normalize_text(message)

    assert result["original"] == message
    assert result["normalized"] != message


def test_empty_message():
    result = normalize_text("")

    assert result["normalized"] == ""
    assert result["changed"] is False


def test_unknown_words_are_preserved():
    result = normalize_text(
        "helo my customword is ABCxyz"
    )

    assert "customword" in result["normalized"]
    assert "ABCxyz" in result["normalized"]


def test_entity_extraction():
    entities = find_protected_entities(
        "Order ORD-12345 was placed on 01/11/2026"
    )

    assert "ORD-12345" in entities
    assert "01/11/2026" in entities
