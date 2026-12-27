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


def test_no_routers_or_firebase_loaded_without_routers():
    # A fresh interpreter, so modules imported by other tests do not count.
    script = (
        "import sys\n"
        "from app.factory import create_app\n"
        "create_app(include_routers=False)\n"
        "prefixes = ('app.routes', 'app.services', 'app.layers',\n"
        "            'firebase_admin', 'google.cloud')\n"
        "print(','.join(m for m in sys.modules if m.startswith(prefixes)))\n"
    )
    # Strip credential variables so the build cannot lean on them.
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
