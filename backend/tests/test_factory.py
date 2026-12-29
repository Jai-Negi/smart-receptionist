import os
import subprocess
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent


def test_cors_allows_any_origin_without_credentials(client):
    response = client.options(
        "/health",
        headers={
            "Origin": "https://example.com",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "*"
    assert "access-control-allow-credentials" not in response.headers


def test_full_app_builds_and_serves_health_without_credentials():
    # Every router is included. A fresh interpreter with credential variables
    # removed, so nothing from other tests or the shell can help the app start.
    script = (
        "import sys\n"
        "import firebase_admin\n"
        "from fastapi.testclient import TestClient\n"
        "from app.core.settings import Settings\n"
        "from app.factory import create_app\n"
        "app = create_app(Settings(), include_routers=True,\n"
        "                 firebase_initialiser=lambda settings: None)\n"
        "with TestClient(app) as client:\n"
        "    assert client.get('/health').status_code == 200\n"
        "assert not firebase_admin._apps, 'a Firebase app was started'\n"
        "assert 'app.routes.chat' in sys.modules, 'routers were not included'\n"
        "heavy = ('torch', 'sentence_transformers')\n"
        "print(','.join(m for m in sys.modules if m.startswith(heavy)))\n"
    )
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith(("GOOGLE_", "FIREBASE_", "GROQ_"))
    }
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=BACKEND_DIR,
        capture_output=True,
        text=True,
        env=env,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == ""
