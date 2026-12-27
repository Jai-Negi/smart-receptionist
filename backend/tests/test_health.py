from fastapi.testclient import TestClient

from app.factory import create_app


def test_health_returns_ok(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.json() == {"status": "ok"}


def test_app_builds_without_firebase():
    app = create_app(include_routers=False)

    paths = {route.path for route in app.routes}
    # Only /health and FastAPI's built-in docs routes: no app routers.
    assert paths == {"/health", "/openapi.json", "/docs", "/docs/oauth2-redirect", "/redoc"}


def test_lifespan_runs_on_startup_and_shutdown(app):
    assert app.state.started is False

    with TestClient(app):
        assert app.state.started is True

    assert app.state.started is False
