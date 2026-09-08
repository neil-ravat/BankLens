"""Storage boundary for uploaded bank statements.

The first concrete backend is local disk, but the rest of the application talks
to it as object storage: a file is saved under a generated key and retrieved
through the same service. That makes a later S3/GCS implementation a contained
change instead of a rewrite of upload, parsing, and download routes.
"""

from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from app.config import settings


class StorageError(Exception):
    """Raised when uploaded statement storage cannot complete."""


class StorageBackendNotConfigured(StorageError):
    """Raised when a cloud storage backend is selected but not wired yet."""


@dataclass(frozen=True)
class StoredObject:
    """Metadata returned after saving an uploaded object."""

    key: str
    uri: str
    local_path: str
    size_bytes: int
    backend: str


class StatementStorage:
    """Interface used by routes and operational checks."""

    backend: str

    async def put_bytes(self, content: bytes, case_id: str, filename: str) -> StoredObject:
        raise NotImplementedError

    def local_path_for(self, object_ref: str) -> str:
        raise NotImplementedError

    async def health(self) -> dict[str, str]:
        raise NotImplementedError


class LocalStatementStorage(StatementStorage):
    """Object-storage-like adapter backed by the local filesystem."""

    backend = "local"

    def __init__(self, root_dir: str):
        self.root_dir = Path(root_dir).expanduser().resolve()

    async def put_bytes(self, content: bytes, case_id: str, filename: str) -> StoredObject:
        safe_filename = Path(filename or "statement.csv").name
        key = f"cases/{case_id}/documents/{uuid4()}-{safe_filename}"
        destination = self.root_dir / key
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(content)
        except OSError as exc:
            raise StorageError(f"Failed to store uploaded statement: {exc}") from exc

        return StoredObject(
            key=key,
            uri=f"file://{destination}",
            local_path=str(destination),
            size_bytes=len(content),
            backend=self.backend,
        )

    def local_path_for(self, object_ref: str) -> str:
        path = Path(object_ref)
        if path.is_absolute():
            return str(path)
        return str((self.root_dir / object_ref).resolve())

    async def health(self) -> dict[str, str]:
        try:
            self.root_dir.mkdir(parents=True, exist_ok=True)
            probe = self.root_dir / ".banklens-storage-health"
            probe.write_text("ok", encoding="utf-8")
            probe.unlink(missing_ok=True)
        except OSError as exc:
            return {"status": "unhealthy", "backend": self.backend, "detail": str(exc)}
        return {"status": "healthy", "backend": self.backend}


class CloudStoragePlaceholder(StatementStorage):
    """Explicit placeholder for future S3/GCS providers."""

    def __init__(self, backend: str):
        self.backend = backend

    async def put_bytes(self, content: bytes, case_id: str, filename: str) -> StoredObject:
        raise StorageBackendNotConfigured(
            f"{self.backend} storage is configured but no provider client is implemented yet."
        )

    def local_path_for(self, object_ref: str) -> str:
        raise StorageBackendNotConfigured(
            f"{self.backend} objects are not readable by the local parser yet."
        )

    async def health(self) -> dict[str, str]:
        return {
            "status": "unconfigured",
            "backend": self.backend,
            "detail": "Provider adapter is a documented starter path, not an implemented cloud deployment.",
        }


def get_statement_storage() -> StatementStorage:
    """Build a storage adapter from current settings."""
    if settings.storage_backend == "local":
        return LocalStatementStorage(settings.uploads_dir)
    return CloudStoragePlaceholder(settings.storage_backend)
