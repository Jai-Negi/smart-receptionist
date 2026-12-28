from app.layers.layer5_verification import ResponseVerifier

CHUNKS = [
    "Vacation Policy: All employees receive 20 days of paid vacation per year.",
    "Remote Work Policy: Full-time employees can work remotely up to 2 days per week.",
]


def test_grounded_answer_from_plain_strings_is_verified():
    response = "All employees receive 20 days of paid vacation per year."

    result = ResponseVerifier().verify("What is the vacation policy?", CHUNKS, response)

    assert result.grounded is True
    assert result.is_verified is True
    assert result.hallucination_risk == "low"


def test_made_up_answer_is_not_verified():
    response = "We have unlimited vacation, free flights and daily massages for everyone."

    result = ResponseVerifier().verify("What benefits do we have?", CHUNKS, response)

    assert result.grounded is False
    assert result.is_verified is False
    assert result.hallucination_risk == "high"


def test_no_chunks_is_not_verified():
    result = ResponseVerifier().verify("Anything?", [], "Some answer that is long enough.")

    assert result.is_verified is False
