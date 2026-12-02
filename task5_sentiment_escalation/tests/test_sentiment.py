from app.sentiment import analyze_sentiment


def test_negative_english_message():
    result = analyze_sentiment(
        "I have been waiting for days and nobody has helped me."
    )

    assert result["sentiment"] == "negative"
    assert 0 <= result["sentiment_confidence"] <= 1


def test_positive_message():
    result = analyze_sentiment(
        "Thank you so much! Your support was excellent."
    )

    assert result["sentiment"] == "positive"


def test_hindi_message():
    result = analyze_sentiment(
        "Mera payment teen baar deduct ho gaya hai, please help karo!"
    )

    assert result["sentiment"] == "negative"
    assert isinstance(result["language"], str)


def test_sarcastic_message():
    result = analyze_sentiment(
        "Wow, amazing support! Only took five days to ignore my problem."
    )

    assert result["sentiment"] == "negative"
    assert result["sarcasm_detected"] is True


def test_conversation_history_is_accepted():
    history = [
        {"role": "customer", "content": "My payment is missing."},
        {"role": "assistant", "content": "I will check that for you."},
    ]

    result = analyze_sentiment(
        "I have already explained this twice!",
        conversation_history=history,
    )

    assert result["sentiment"] in {
        "positive", "neutral", "negative"
    }