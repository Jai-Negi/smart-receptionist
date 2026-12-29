import pytest
from fastapi.testclient import TestClient

from app.core.firebase import FirebaseInitError
from app.factory import create_app


def test_health_returns_ok(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.json() == {"status": "ok"}


def test_app_without_routers_has_only_health_and_docs(app):
    paths = {route.path for route in app.routes}

    assert paths == {"/health", "/openapi.json", "/docs", "/docs/oauth2-redirect", "/redoc"}


def test_lifespan_runs_on_startup_and_shutdown(app):
    assert app.state.started is False

    with TestClient(app):
        assert app.state.started is True

    assert app.state.started is False


def test_lifespan_starts_firebase_once_with_app_settings(settings):
    calls = []
    app = create_app(settings, include_routers=False, firebase_initialiser=calls.append)

    with TestClient(app):
        pass

    assert calls == [settings]


def test_firebase_failure_stops_startup(settings):
    def failing(_settings):
        raise FirebaseInitError("GOOGLE_APPLICATION_CREDENTIALS is not set.")

    app = create_app(settings, include_routers=False, firebase_initialiser=failing)

    with pytest.raises(FirebaseInitError, match="GOOGLE_APPLICATION_CREDENTIALS"):
        with TestClient(app):
            pass
