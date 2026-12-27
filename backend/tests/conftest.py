from typing import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.factory import create_app
from tests.fakes.embedder import FakeEmbedder
from tests.fakes.firestore import FakeFirestore
from tests.fakes.llm import FakeLLM


@pytest.fixture
def app() -> FastAPI:
    """The app without routers, so no Firebase credentials are needed."""
    return create_app(include_routers=False)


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
