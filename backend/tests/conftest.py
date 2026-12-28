from typing import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.settings import Settings
from app.factory import create_app
from tests.fakes.embedder import FakeEmbedder
from tests.fakes.firestore import FakeFirestore
from tests.fakes.llm import FakeLLM


def no_firebase(settings: Settings) -> None:
    """Stands in for Firebase start-up in tests."""


@pytest.fixture
def settings() -> Settings:
    return Settings(environment="test", google_application_credentials=None, groq_api_key=None)


@pytest.fixture
def app(settings: Settings) -> FastAPI:
    """The app without routers or Firebase."""
    return create_app(settings, include_routers=False, firebase_initialiser=no_firebase)


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    """A test client that runs the app's lifespan."""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def fake_db() -> FakeFirestore:
    return FakeFirestore()


@pytest.fixture
def fake_embedder() -> FakeEmbedder:
    return FakeEmbedder()


@pytest.fixture
def fake_llm() -> FakeLLM:
    return FakeLLM()


OWNER = {"uid": "owner-1"}


@pytest.fixture
def api_app(settings: Settings, fake_db, fake_embedder, fake_llm) -> FastAPI:
    """The full app with every router, wired to the fakes. No credentials needed."""
    from app.layers.layer3_retrieval import DocumentRetriever
    from app.layers.layer4_generation import LLMGenerator
    from app.repositories.firestore_client import get_db
    from app.routes.chat import get_chat_service
    from app.services.chat_service import ChatService
    from app.services.embedding_service import get_embedder

    app = create_app(settings, include_routers=True, firebase_initialiser=no_firebase)
    app.dependency_overrides[get_db] = lambda: fake_db
    app.dependency_overrides[get_embedder] = lambda: fake_embedder
    app.dependency_overrides[get_chat_service] = lambda: ChatService(
        DocumentRetriever(fake_db, fake_embedder), LLMGenerator(llm_call=fake_llm.complete)
    )
    return app


@pytest.fixture
def api_client(api_app: FastAPI) -> Iterator[TestClient]:
    with TestClient(api_app) as test_client:
        yield test_client


@pytest.fixture
def as_user(api_app: FastAPI):
    """Call as_user(user_dict) to sign requests in as that user."""
    from app.auth import get_current_user

    def sign_in(user: dict) -> None:
        api_app.dependency_overrides[get_current_user] = lambda: user

    return sign_in
