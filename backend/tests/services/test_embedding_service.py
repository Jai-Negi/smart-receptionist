from app.services import embedding_service


def test_get_embedder_returns_one_shared_instance(monkeypatch):
    created = []

    class CountingEmbedder:
        def __init__(self):
            created.append(self)

    monkeypatch.setattr(embedding_service, "EmbeddingService", CountingEmbedder)
    embedding_service.get_embedder.cache_clear()
    try:
        first = embedding_service.get_embedder()
        second = embedding_service.get_embedder()
    finally:
        embedding_service.get_embedder.cache_clear()

    assert first is second
    assert len(created) == 1

