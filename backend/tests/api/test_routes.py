import pytest

from tests.conftest import OWNER

QUESTION = "What is the vacation policy?"
CHUNK = "Vacation Policy: All employees receive 20 days of paid vacation per year."


@pytest.fixture
def ready_project(fake_db, fake_embedder):
    project = fake_db.collection("projects").document("p1")
    project.set({"name": "Demo", "description": "A demo", "status": "ready", "userId": OWNER["uid"]})
    project.collection("chunks").add({"content": CHUNK, "embedding": fake_embedder.embed_text(QUESTION)})
    return project


def test_trigger_processing_route_is_gone(api_client, as_user, ready_project):
    as_user(OWNER)

    response = api_client.post("/api/projects/p1/trigger-processing")

    assert response.status_code == 404


def test_project_metadata_comes_from_injected_db(api_client, ready_project):
    response = api_client.get("/api/projects/p1")

    assert response.status_code == 200
    assert response.json()["name"] == "Demo"
    assert "userId" not in response.json()


def test_missing_project_is_404(api_client):
    assert api_client.get("/api/projects/nope").status_code == 404


def test_chat_answers_and_records_message(api_client, ready_project, fake_llm):
    fake_llm.queue("All employees receive 20 days of paid vacation per year.")

    response = api_client.post("/api/chat/p1", json={"message": QUESTION})

    assert response.status_code == 200
    body = response.json()
    assert body["response"] == "All employees receive 20 days of paid vacation per year."
    saved = [s.to_dict() for s in ready_project.collection("messages").stream()]
    assert saved[0]["userMessage"] == QUESTION
    assert len(list(ready_project.collection("analytics").stream())) == 1


def test_chat_llm_error_is_not_grounded(api_client, ready_project, fake_llm):
    fake_llm.queue(RuntimeError("Groq is down"))

    response = api_client.post("/api/chat/p1", json={"message": QUESTION})

    assert response.status_code == 200
    assert response.json()["grounded"] is False
    assert "Groq is down" not in response.json()["response"]


def test_history_needs_a_token(api_client, ready_project):
    assert api_client.get("/api/projects/p1/history").status_code == 401


def test_history_is_owner_only(api_client, as_user, ready_project):
    as_user({"uid": "someone-else"})

    assert api_client.get("/api/projects/p1/history").status_code == 403
    assert api_client.delete("/api/projects/p1/history").status_code == 403
    assert api_client.get("/api/projects/p1/stats").status_code == 403


def test_owner_reads_history_in_order_and_clears_it(api_client, as_user, ready_project, fake_llm):
    fake_llm.queue("First answer about paid vacation days per year.")
    fake_llm.queue("Second answer about paid vacation days per year.")
    api_client.post("/api/chat/p1", json={"message": QUESTION})
    api_client.post("/api/chat/p1", json={"message": QUESTION + " Again?"})
    as_user(OWNER)

    history = api_client.get("/api/projects/p1/history").json()

    assert [m["userMessage"] for m in history["messages"]] == [QUESTION, QUESTION + " Again?"]
    assert api_client.delete("/api/projects/p1/history").json()["status"] == "cleared"
    assert api_client.get("/api/projects/p1/history").json()["count"] == 0


def test_owner_reads_stats(api_client, as_user, ready_project, fake_llm):
    fake_llm.queue("All employees receive 20 days of paid vacation per year.")
    api_client.post("/api/chat/p1", json={"message": QUESTION})
    as_user(OWNER)

    stats = api_client.get("/api/projects/p1/stats").json()["stats"]

    assert stats["totalMessages"] == 1
