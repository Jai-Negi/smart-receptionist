from app.core.settings import Settings
from app.layers.layer4_generation import LLMGenerator

CHUNKS = ["Office hours are 9am to 5pm, Monday to Friday.", "Parking is free on site."]


def test_prompt_contains_plain_text_chunks_and_question(fake_llm):
    fake_llm.queue("We open at 9am.")

    LLMGenerator(llm_call=fake_llm.complete).generate("When do you open?", CHUNKS)

    prompt = fake_llm.prompts[0]
    assert "[Document 1]\nOffice hours are 9am to 5pm" in prompt
    assert "[Document 2]\nParking is free on site." in prompt
    assert prompt.rstrip().endswith("Question: When do you open?\n\nAnswer:")


def test_successful_reply_is_returned(fake_llm):
    fake_llm.queue("We open at 9am.")

    result = LLMGenerator(llm_call=fake_llm.complete).generate("When do you open?", CHUNKS)

    assert result.success is True
    assert result.response == "We open at 9am."
    assert result.error is None


def test_llm_error_is_a_failure_not_an_answer(fake_llm):
    fake_llm.queue(RuntimeError("upstream said: secret-ish detail"))

    result = LLMGenerator(llm_call=fake_llm.complete).generate("When do you open?", CHUNKS)

    assert result.success is False
    assert result.response is None
    assert "secret-ish detail" not in (result.error or "")


def test_empty_reply_is_a_failure(fake_llm):
    fake_llm.queue("   ")

    result = LLMGenerator(llm_call=fake_llm.complete).generate("When do you open?", CHUNKS)

    assert result.success is False
    assert result.response is None


def test_non_text_reply_is_a_failure(fake_llm):
    fake_llm.queue(["not", "a", "string"])

    result = LLMGenerator(llm_call=fake_llm.complete).generate("When do you open?", CHUNKS)

    assert result.success is False
    assert result.response is None


def test_missing_api_key_is_a_failure(monkeypatch):
    # The default Groq call reads the key from settings; none is set here.
    monkeypatch.setattr(
        "app.layers.layer4_generation.get_settings", lambda: Settings(groq_api_key=None)
    )

    result = LLMGenerator().generate("When do you open?", CHUNKS)

    assert result.success is False
    assert result.response is None
