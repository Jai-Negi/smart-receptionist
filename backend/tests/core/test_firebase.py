import json

import firebase_admin
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from app.core.firebase import FirebaseInitError, init_firebase
from app.core.settings import Settings


@pytest.fixture(autouse=True)
def no_firebase_apps():
    """Each test starts and ends with no Firebase app."""
    for app in list(firebase_admin._apps.values()):
        firebase_admin.delete_app(app)
    yield
    for app in list(firebase_admin._apps.values()):
        firebase_admin.delete_app(app)


@pytest.fixture
def fake_key_file(tmp_path):
    """A well-formed service-account file with a throwaway key. Never valid online."""
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pem = key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode()
    path = tmp_path / "sa.json"
    path.write_text(
        json.dumps(
            {
                "type": "service_account",
                "project_id": "test-project",
                "private_key_id": "test",
                "private_key": pem,
                "client_email": "test@test-project.iam.gserviceaccount.com",
                "client_id": "1",
                "token_uri": "https://oauth2.googleapis.com/token",
            }
        )
    )
    return path


def test_missing_setting_gives_clear_error():
    with pytest.raises(FirebaseInitError, match="GOOGLE_APPLICATION_CREDENTIALS is not set"):
        init_firebase(Settings(google_application_credentials=None))


def test_missing_file_gives_clear_error(tmp_path):
    settings = Settings(google_application_credentials=str(tmp_path / "nope.json"))

    with pytest.raises(FirebaseInitError, match="does not point to an existing file"):
        init_firebase(settings)


def test_invalid_file_does_not_echo_contents(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text('{"type": "service_account", "private_key": "SECRET-LOOKING-TEXT"}')

    with pytest.raises(FirebaseInitError) as excinfo:
        init_firebase(Settings(google_application_credentials=str(path)))

    assert "SECRET-LOOKING-TEXT" not in str(excinfo.value)
    assert excinfo.value.__cause__ is None
    assert excinfo.value.__suppress_context__ is True


def test_valid_file_starts_one_app(fake_key_file):
    settings = Settings(google_application_credentials=str(fake_key_file))

    first = init_firebase(settings)
    second = init_firebase(settings)

    assert first is second
    assert first.project_id == "test-project"
    assert len(firebase_admin._apps) == 1


def test_existing_app_is_reused_without_reading_settings(fake_key_file):
    existing = init_firebase(Settings(google_application_credentials=str(fake_key_file)))

    assert init_firebase(Settings(google_application_credentials=None)) is existing
