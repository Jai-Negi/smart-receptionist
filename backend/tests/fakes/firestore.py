"""In-memory stand-in for the parts of the Firestore client the app uses.

Covers collection and document references, subcollections, get, set,
update, add, delete, stream, order_by and limit. SERVER_TIMESTAMP is
replaced with an increasing UTC time, as the server would. Other sentinels
are stored as given.
"""

import copy
import itertools
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Iterator, List, Optional, Tuple

from google.cloud.firestore_v1.transforms import SERVER_TIMESTAMP

ASCENDING = "ASCENDING"
DESCENDING = "DESCENDING"


class FakeNotFound(LookupError):
    """Raised by update() on a missing document, like Firestore's NotFound."""


class FakeDocumentSnapshot:
    def __init__(self, reference: "FakeDocumentReference", data: Optional[dict]):
        self.reference = reference
        self.id = reference.id
        # A point-in-time copy, like a real snapshot.
        self._data = copy.deepcopy(data)

    @property
    def exists(self) -> bool:
        return self._data is not None

    def to_dict(self) -> Optional[dict]:
        return copy.deepcopy(self._data) if self._data is not None else None


class FakeDocumentReference:
    def __init__(self, client: "FakeFirestore", path: Tuple[str, ...]):
        self._client = client
        self._path = path
        self.id = path[-1]

    @property
    def path(self) -> str:
        return "/".join(self._path)

    def collection(self, name: str) -> "FakeCollectionReference":
        return FakeCollectionReference(self._client, self._path + (name,))

    def get(self) -> FakeDocumentSnapshot:
        return FakeDocumentSnapshot(self, self._client._docs.get(self._path))

    def set(self, data: dict, merge: bool = False) -> None:
        data = self._client._resolve(data)
        existing = self._client._docs.get(self._path)
        if merge and existing is not None:
            existing.update(data)
        else:
            self._client._docs[self._path] = data

    def update(self, data: dict) -> None:
        existing = self._client._docs.get(self._path)
        if existing is None:
            raise FakeNotFound(f"No document to update: {self.path}")
        existing.update(self._client._resolve(data))

    def delete(self) -> None:
        self._client._docs.pop(self._path, None)


class FakeQuery:
    def __init__(
        self,
        client: "FakeFirestore",
        path: Tuple[str, ...],
        orders: Optional[List[Tuple[str, str]]] = None,
        limit_count: Optional[int] = None,
    ):
        self._client = client
        self._path = path
        self._orders = orders or []
        self._limit = limit_count

    def order_by(self, field: str, direction: str = ASCENDING) -> "FakeQuery":
        return FakeQuery(
            self._client, self._path, self._orders + [(field, direction)], self._limit
        )

    def limit(self, count: int) -> "FakeQuery":
        return FakeQuery(self._client, self._path, self._orders, count)

    def stream(self) -> Iterator[FakeDocumentSnapshot]:
        depth = len(self._path) + 1
        refs = [
            FakeDocumentReference(self._client, path)
            for path in self._client._docs
            if len(path) == depth and path[:-1] == self._path
        ]
        snapshots = sorted((ref.get() for ref in refs), key=lambda snap: snap.id)
        # Firestore leaves out documents that lack an order_by field.
        for field, _ in self._orders:
            snapshots = [snap for snap in snapshots if field in snap._data]
        # Stable sorts, last to first, so the first order_by has priority
        # and ties fall back to document ID.
        for field, direction in reversed(self._orders):
            snapshots.sort(
                key=lambda snap: snap._data[field],
                reverse=direction == DESCENDING,
            )
        if self._limit is not None:
            snapshots = snapshots[: self._limit]
        return iter(snapshots)


class FakeCollectionReference(FakeQuery):
    def __init__(self, client: "FakeFirestore", path: Tuple[str, ...]):
        super().__init__(client, path)
        self.id = path[-1]

    def document(self, document_id: Optional[str] = None) -> FakeDocumentReference:
        if document_id is None:
            document_id = self._client._next_id()
        return FakeDocumentReference(self._client, self._path + (document_id,))

    def add(self, data: dict) -> Tuple[None, FakeDocumentReference]:
        """Store data under a new ID. Returns (update_time, ref) like Firestore."""
        ref = self.document()
        ref.set(data)
        return None, ref


class FakeFirestore:
    """A Firestore client held entirely in memory."""

    def __init__(self) -> None:
        self._docs: Dict[Tuple[str, ...], Dict[str, Any]] = {}
        self._ids = itertools.count(1)
        self._ticks = itertools.count(1)
        self._epoch = datetime(2026, 1, 1, tzinfo=timezone.utc)

    def _resolve(self, data: dict) -> dict:
        """Copy data, replacing SERVER_TIMESTAMP with a strictly later time each write."""
        resolved = copy.deepcopy(data)
        for key, value in resolved.items():
            if value is SERVER_TIMESTAMP:
                resolved[key] = self._epoch + timedelta(seconds=next(self._ticks))
        return resolved

    def _next_id(self) -> str:
        return f"auto-{next(self._ids)}"

    def collection(self, name: str) -> FakeCollectionReference:
        return FakeCollectionReference(self, (name,))
