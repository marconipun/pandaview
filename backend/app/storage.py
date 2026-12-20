"""File storage behind one small interface.

The rest of the app only calls `get_storage()`. Locally, files live in `media_dir`
(git-ignored) and are served by `/media/{key}` with a short-lived signature, so they are
never publicly listable. For deployment a Supabase Storage backend with its own signed
URLs implements the same interface (planned for M9).
"""

import hashlib
import hmac
import shutil
import time
from functools import lru_cache
from pathlib import Path
from typing import Protocol
from urllib.parse import urlencode

from app.config import get_settings


class Storage(Protocol):
    def save(self, key: str, data: bytes, content_type: str) -> None: ...
    def save_file(self, key: str, source: Path, content_type: str) -> None: ...
    def read(self, key: str) -> bytes: ...
    def delete(self, key: str) -> None: ...
    def signed_url(self, key: str) -> str: ...


def _signature(key: str, expires: int) -> str:
    secret = get_settings().jwt_secret.encode()
    return hmac.new(secret, f"{key}:{expires}".encode(), hashlib.sha256).hexdigest()


def verify_signature(key: str, expires: int, sig: str) -> bool:
    if expires < int(time.time()):
        return False
    return hmac.compare_digest(_signature(key, expires), sig)


class LocalStorage:
    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        path = (self.root / key).resolve()
        if not path.is_relative_to(self.root):  # no "../" escapes
            raise ValueError("Invalid storage key")
        return path

    def save(self, key: str, data: bytes, content_type: str) -> None:
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def save_file(self, key: str, source: Path, content_type: str) -> None:
        """Move a (possibly large) local file into storage without loading it into memory."""
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(source, path)

    def path_of(self, key: str) -> Path:
        return self._path(key)

    def read(self, key: str) -> bytes:
        return self._path(key).read_bytes()

    def exists(self, key: str) -> bool:
        return self._path(key).is_file()

    def delete(self, key: str) -> None:
        path = self._path(key)
        path.unlink(missing_ok=True)
        try:
            path.parent.rmdir()  # tidy up the folder once it is empty
        except OSError:
            pass

    def signed_url(self, key: str) -> str:
        settings = get_settings()
        expires = int(time.time()) + settings.media_url_ttl_seconds
        query = urlencode({"exp": expires, "sig": _signature(key, expires)})
        return f"{settings.api_base_url}/media/{key}?{query}"


@lru_cache
def get_storage() -> Storage:
    settings = get_settings()
    if settings.storage_backend == "local":
        return LocalStorage(settings.media_dir)
    raise RuntimeError(f"Unsupported STORAGE_BACKEND: {settings.storage_backend}")
