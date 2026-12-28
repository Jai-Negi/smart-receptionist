"""Code paths removed in Phase 0 must not come back.

These search the source tree, so they cover the frontend too.
"""

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SOURCE_DIRS = ["backend/app", "backend/main.py", "frontend/app", "frontend/components", "frontend/lib"]
SOURCE_SUFFIXES = {".py", ".js", ".jsx", ".ts", ".tsx"}

BANNED = [
    "requests.get",  # server-side URL download (SSRF)
    "pdfUrl",  # Storage download URL on the project
    "firebase/storage",  # Storage needs the paid plan
    "trigger-processing",  # route that downloaded the URL
    "axios",  # replaced by fetch through frontend/lib/apiClient.js
]


def _source_files():
    for entry in SOURCE_DIRS:
        path = REPO_ROOT / entry
        files = [path] if path.is_file() else path.rglob("*")
        for file in files:
            if file.suffix in SOURCE_SUFFIXES and "__pycache__" not in file.parts:
                yield file


def test_source_tree_is_found():
    assert any(_source_files())


@pytest.mark.parametrize("banned", BANNED)
def test_banned_text_is_absent(banned):
    hits = [
        str(file.relative_to(REPO_ROOT))
        for file in _source_files()
        if banned in file.read_text(encoding="utf-8")
    ]

    assert hits == []


def test_pdf_queue_module_is_gone():
    assert not (REPO_ROOT / "backend/app/services/pdf_queue.py").exists()
