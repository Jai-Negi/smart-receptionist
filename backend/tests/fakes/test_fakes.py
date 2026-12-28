import numpy as np
import pytest

from tests.fakes.firestore import DESCENDING, FakeNotFound


class TestFakeFirestore:
    def test_missing_document_does_not_exist(self, fake_db):
        snap = fake_db.collection("projects").document("p1").get()

        assert snap.exists is False
        assert snap.to_dict() is None

    def test_set_then_get(self, fake_db):
        ref = fake_db.collection("projects").document("p1")
        ref.set({"status": "ready"})

        snap = ref.get()
        assert snap.exists is True
        assert snap.id == "p1"
        assert snap.to_dict() == {"status": "ready"}

    def test_returned_data_is_a_copy(self, fake_db):
        ref = fake_db.collection("projects").document("p1")
        ref.set({"tags": ["a"]})

        ref.get().to_dict()["tags"].append("b")

        assert ref.get().to_dict() == {"tags": ["a"]}

    def test_set_with_merge_keeps_other_fields(self, fake_db):
        ref = fake_db.collection("projects").document("p1")
        ref.set({"a": 1, "b": 2})
        ref.set({"b": 3}, merge=True)

        assert ref.get().to_dict() == {"a": 1, "b": 3}

    def test_update_merges_fields(self, fake_db):
        ref = fake_db.collection("projects").document("p1")
        ref.set({"status": "processing", "name": "x"})
        ref.update({"status": "ready"})

        assert ref.get().to_dict() == {"status": "ready", "name": "x"}

    def test_update_missing_document_raises(self, fake_db):
        with pytest.raises(FakeNotFound):
            fake_db.collection("projects").document("nope").update({"a": 1})

    def test_add_returns_reference_with_new_id(self, fake_db):
        messages = fake_db.collection("projects").document("p1").collection("messages")

        _, first = messages.add({"text": "hi"})
        _, second = messages.add({"text": "there"})

        assert first.id != second.id
        assert first.get().to_dict() == {"text": "hi"}

    def test_stream_lists_only_direct_children(self, fake_db):
        projects = fake_db.collection("projects")
        projects.document("p1").set({"n": 1})
        projects.document("p2").set({"n": 2})
        projects.document("p1").collection("chunks").add({"text": "c"})

        ids = sorted(snap.id for snap in projects.stream())

        assert ids == ["p1", "p2"]

    def test_order_by_descending_with_limit(self, fake_db):
        messages = fake_db.collection("projects").document("p1").collection("messages")
        for ts in (2, 3, 1):
            messages.add({"timestamp": ts})

        result = messages.order_by("timestamp", direction=DESCENDING).limit(2).stream()

        assert [snap.to_dict()["timestamp"] for snap in result] == [3, 2]

    def test_order_by_defaults_to_ascending(self, fake_db):
        messages = fake_db.collection("projects").document("p1").collection("messages")
        for ts in (2, 3, 1):
            messages.add({"timestamp": ts})

        result = messages.order_by("timestamp").stream()

        assert [snap.to_dict()["timestamp"] for snap in result] == [1, 2, 3]

    def test_order_by_leaves_out_documents_missing_the_field(self, fake_db):
        messages = fake_db.collection("projects").document("p1").collection("messages")
        messages.add({"timestamp": 1})
        messages.add({"text": "no timestamp"})

        result = list(messages.order_by("timestamp").stream())

        assert [snap.to_dict() for snap in result] == [{"timestamp": 1}]

    def test_order_by_ties_fall_back_to_document_id(self, fake_db):
        messages = fake_db.collection("projects").document("p1").collection("messages")
        messages.document("b").set({"timestamp": 1})
        messages.document("a").set({"timestamp": 1})

        result = messages.order_by("timestamp").stream()

        assert [snap.id for snap in result] == ["a", "b"]

    def test_snapshot_does_not_change_after_update(self, fake_db):
        ref = fake_db.collection("projects").document("p1")
        ref.set({"status": "processing"})
        snap = ref.get()

        ref.update({"status": "ready"})

        assert snap.to_dict() == {"status": "processing"}

    def test_server_timestamp_becomes_increasing_time(self, fake_db):
        from datetime import datetime

        from google.cloud.firestore_v1.transforms import SERVER_TIMESTAMP

        messages = fake_db.collection("projects").document("p1").collection("messages")
        _, first = messages.add({"timestamp": SERVER_TIMESTAMP})
        _, second = messages.add({"timestamp": SERVER_TIMESTAMP})

        t1 = first.get().to_dict()["timestamp"]
        t2 = second.get().to_dict()["timestamp"]
        assert isinstance(t1, datetime)
        assert t2 > t1

    def test_delete_missing_document_is_a_no_op(self, fake_db):
        fake_db.collection("projects").document("nope").delete()

        assert fake_db.collection("projects").document("nope").get().exists is False

    def test_delete_through_snapshot_reference(self, fake_db):
        messages = fake_db.collection("projects").document("p1").collection("messages")
        messages.add({"text": "hi"})

        for snap in messages.stream():
            snap.reference.delete()

        assert list(messages.stream()) == []


class TestFakeEmbedder:
    def test_same_text_gives_same_vector(self, fake_embedder):
        assert fake_embedder.embed_text("hello") == fake_embedder.embed_text("hello")

    def test_different_text_gives_different_vector(self, fake_embedder):
        assert fake_embedder.embed_text("hello") != fake_embedder.embed_text("goodbye")

    def test_vector_has_model_size_and_unit_length(self, fake_embedder):
        vector = fake_embedder.embed_text("hello")

        assert len(vector) == 384
        assert np.linalg.norm(vector) == pytest.approx(1.0, abs=1e-5)

    def test_embed_chunks_adds_embedding_to_each_chunk(self, fake_embedder):
        chunks = [{"content": "a", "page": 1}, {"content": "b", "page": 2}]

        result = fake_embedder.embed_chunks(chunks)

        assert result is chunks
        assert [c["page"] for c in result] == [1, 2]
        assert result[0]["embedding"] == fake_embedder.embed_text("a")
        assert len(result[1]["embedding"]) == 384
        assert fake_embedder.calls[:2] == ["a", "b"]


class TestFakeLLM:
    def test_returns_queued_replies_in_order(self, fake_llm):
        fake_llm.queue("first")
        fake_llm.queue("second")

        assert fake_llm.complete("p1") == "first"
        assert fake_llm.complete("p2") == "second"
        assert fake_llm.prompts == ["p1", "p2"]

    def test_queued_exception_is_raised(self, fake_llm):
        fake_llm.queue(TimeoutError("slow"))

        with pytest.raises(TimeoutError):
            fake_llm.complete("p")

    def test_no_queued_reply_raises(self, fake_llm):
        from tests.fakes.llm import FakeLLMError

        with pytest.raises(FakeLLMError):
            fake_llm.complete("p")
