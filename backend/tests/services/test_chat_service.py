import asyncio

from app.layers.layer3_retrieval import DocumentRetriever
from app.layers.layer4_generation import LLMGenerator
from app.services.chat_service import ChatRequest, ChatService

QUESTION = "What is the vacation policy?"
CHUNK = "Vacation Policy: All employees receive 20 days of paid vacation per year."


def _service(fake_db, fake_embedder, fake_llm):
    # The stored embedding equals the question's, so retrieval finds the chunk.
    fake_db.collection("projects").document("p1").collection("chunks").add(
        {"content": CHUNK, "embedding": fake_embedder.embed_text(QUESTION)}
    )
    retriever = DocumentRetriever(fake_db, fake_embedder)
    return ChatService(retriever, LLMGenerator(llm_call=fake_llm.complete))


def test_answer_runs_through_all_layers(fake_db, fake_embedder, fake_llm):
    fake_llm.queue("All employees receive 20 days of paid vacation per year.")

    result = _service(fake_db, fake_embedder, fake_llm).process_chat(
        ChatRequest(message=QUESTION), project_id="p1"
    )

    assert result.success is True
    assert result.response == "All employees receive 20 days of paid vacation per year."
    assert CHUNK in fake_llm.prompts[0]


def test_llm_error_is_not_a_successful_answer(fake_db, fake_embedder, fake_llm):
    fake_llm.queue(RuntimeError("Groq is down"))

    result = _service(fake_db, fake_embedder, fake_llm).process_chat(
        ChatRequest(message=QUESTION), project_id="p1"
    )

    assert result.success is False
    assert result.response is None
    assert "Groq is down" not in (result.error or "")


def test_process_message_marks_llm_error_ungrounded(fake_db, fake_embedder, fake_llm):
    fake_llm.queue(RuntimeError("Groq is down"))
    service = _service(fake_db, fake_embedder, fake_llm)

    result = asyncio.run(service.process_message(QUESTION, project_id="p1"))

    assert result["grounded"] is False
    assert result["confidence"] == 0.0
    assert "Groq is down" not in result["response"]


def test_project_without_chunks_is_not_answered(fake_db, fake_embedder, fake_llm):
    service = ChatService(DocumentRetriever(fake_db, fake_embedder), LLMGenerator(fake_llm.complete))

    result = service.process_chat(ChatRequest(message=QUESTION), project_id="empty")

    assert result.success is False
    assert fake_llm.prompts == []
