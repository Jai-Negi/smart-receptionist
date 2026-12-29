"""Firestore client provider.

Routes get the client through ``Depends(get_db)``. Tests replace it with
``app.dependency_overrides[get_db]``. Nothing creates a client at import.
"""

from firebase_admin import firestore


def get_db():
    """The Firestore client for the default Firebase app.

    Firebase Admin caches the client per app, so this is cheap to call.
    """
    return firestore.client()
