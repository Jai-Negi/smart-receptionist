"""The real token check, with Firebase's verify_id_token replaced."""

import pytest
from fastapi import HTTPException

from app import auth
from app.auth import get_current_user, require_project_owner


def test_missing_header_is_401():
    with pytest.raises(HTTPException) as excinfo:
        get_current_user(None)

    assert excinfo.value.status_code == 401


@pytest.mark.parametrize("header", ["token-without-scheme", "Basic abc", "bearer lowercase", ""])
def test_malformed_header_is_401_without_verifying(monkeypatch, header):
    def must_not_run(token):
        raise AssertionError("verify_id_token should not be called")

    monkeypatch.setattr(auth.firebase_auth, "verify_id_token", must_not_run)

    with pytest.raises(HTTPException) as excinfo:
        get_current_user(header)

    assert excinfo.value.status_code == 401


def test_invalid_token_is_401_and_hides_the_reason(monkeypatch):
    def reject(token):
        raise ValueError("signature check failed for kid abc123")

    monkeypatch.setattr(auth.firebase_auth, "verify_id_token", reject)

    with pytest.raises(HTTPException) as excinfo:
        get_current_user("Bearer bad-token")

    assert excinfo.value.status_code == 401
    assert "abc123" not in excinfo.value.detail


def test_valid_token_returns_its_claims(monkeypatch):
    seen = []

    def accept(token):
        seen.append(token)
        return {"uid": "owner-1"}

    monkeypatch.setattr(auth.firebase_auth, "verify_id_token", accept)

    assert get_current_user("Bearer good-token ") == {"uid": "owner-1"}
    assert seen == ["good-token"]


def test_project_without_owner_field_is_refused(fake_db):
    fake_db.collection("projects").document("p1").set({"name": "No owner"})

    with pytest.raises(HTTPException) as excinfo:
        require_project_owner("p1", {"uid": "owner-1"}, fake_db)

    assert excinfo.value.status_code == 403


def test_missing_project_is_404(fake_db):
    with pytest.raises(HTTPException) as excinfo:
        require_project_owner("nope", {"uid": "owner-1"}, fake_db)

    assert excinfo.value.status_code == 404
