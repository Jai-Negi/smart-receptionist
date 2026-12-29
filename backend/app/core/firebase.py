"""Firebase Admin start-up.

``init_firebase`` is called once from the app's lifespan. It is safe to call
again: an existing default app is returned instead of a second one.
"""

import threading
from pathlib import Path

import firebase_admin
from firebase_admin import credentials

from app.core.settings import Settings

_lock = threading.Lock()


class FirebaseInitError(RuntimeError):
    """Firebase Admin could not start. The message says what to fix."""


def init_firebase(settings: Settings) -> firebase_admin.App:
    with _lock:
        try:
            return firebase_admin.get_app()
        except ValueError:
            pass  # no default app yet

        path = settings.google_application_credentials
        if not path:
            raise FirebaseInitError(
                "GOOGLE_APPLICATION_CREDENTIALS is not set. Set it to the path of a "
                "Firebase service-account JSON file kept outside the repo."
            )
        if not Path(path).is_file():
            raise FirebaseInitError(
                "GOOGLE_APPLICATION_CREDENTIALS does not point to an existing file."
            )
        try:
            cred = credentials.Certificate(path)
        except (ValueError, OSError):
            # Do not chain the original error: it can quote the file's contents.
            raise FirebaseInitError(
                "The file in GOOGLE_APPLICATION_CREDENTIALS is not a valid "
                "service-account key."
            ) from None
        return firebase_admin.initialize_app(cred)
