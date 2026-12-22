"""File storage behind one small interface.

The rest of the app only calls `get_storage()`. Locally, files live in `media_dir`
(git-ignored) and are served by `/media/{key}` with a short-lived signature, so they are
never publicly listable. Online, `SupabaseStorage` keeps them in a private Supabase bucket
and hands out Supabase's own short-lived signed links (D-020).
"""

import hashlib
import hmac
import shutil
import threading
import time
from functools import lru_cache
from pathlib import Path
from typing import Protocol
from urllib.parse import quote, urlencode

import httpx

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


class StorageError(RuntimeError):
    pass


class SupabaseStorage:
    """Files in a private Supabase Storage bucket, through its REST API.

    Signed links are kept until 10 minutes before they expire, so pages that list many photos
    don't ask Supabase for a new link on every load, and a playing video keeps the same link.
    """

    RENEW_BEFORE_S = 600

    def __init__(self, url: str, key: str, bucket: str, client: httpx.Client | None = None):
        if not url or not key:
            raise RuntimeError("STORAGE_BACKEND=supabase needs SUPABASE_URL and SUPABASE_SERVICE_KEY")
        headers = {"apikey": key}
        if key.startswith("eyJ"):  # legacy service_role JWT; new sb_secret_ keys go in apikey only
            headers["Authorization"] = f"Bearer {key}"
        self.base = url.rstrip("/") + "/storage/v1"
        self.bucket = bucket
        self.http = client or httpx.Client(headers=headers, timeout=httpx.Timeout(30, write=300))
        if client:
            self.http.headers.update(headers)
        self._links: dict[str, tuple[str, float]] = {}
        self._lock = threading.Lock()
        self._ensure_bucket()

    def _object(self, key: str) -> str:
        if not key or key.startswith("/") or ".." in key.split("/"):
            raise ValueError("Invalid storage key")
        return f"{self.base}/object/{self.bucket}/{quote(key)}"

    @staticmethod
    def _check(resp: httpx.Response, action: str) -> httpx.Response:
        if resp.status_code >= 400:
            raise StorageError(f"Supabase storage {action} failed: {resp.status_code} {resp.text[:200]}")
        return resp

    def _ensure_bucket(self) -> None:
        """Create the private bucket on first start, so nobody has to make it by hand."""
        if self.http.get(f"{self.base}/bucket/{self.bucket}").status_code == 200:
            return
        resp = self.http.post(f"{self.base}/bucket", json={"id": self.bucket, "name": self.bucket, "public": False})
        if resp.status_code >= 400 and "already exists" not in resp.text.lower():
            self._check(resp, "create bucket")

    def save(self, key: str, data: bytes, content_type: str) -> None:
        headers = {"Content-Type": content_type, "x-upsert": "true"}
        self._check(self.http.post(self._object(key), content=data, headers=headers), "upload")
        self._forget(key)

    def save_file(self, key: str, source: Path, content_type: str) -> None:
        """Upload a large local file without loading it into memory, then remove the local copy."""
        headers = {"Content-Type": content_type, "x-upsert": "true", "Content-Length": str(source.stat().st_size)}
        with source.open("rb") as f:
            self._check(self.http.post(self._object(key), content=f, headers=headers), "upload")
        source.unlink(missing_ok=True)
        self._forget(key)

    def read(self, key: str) -> bytes:
        return self._check(self.http.get(self._object(key)), "download").content

    def delete(self, key: str) -> None:
        self._object(key)  # validates the key
        resp = self.http.request("DELETE", f"{self.base}/object/{self.bucket}", json={"prefixes": [key]})
        self._check(resp, "delete")
        self._forget(key)

    def signed_url(self, key: str) -> str:
        if not key:
            return ""
        now = time.time()
        with self._lock:
            cached = self._links.get(key)
            if cached and cached[1] - now > self.RENEW_BEFORE_S:
                return cached[0]
        ttl = get_settings().media_url_ttl_seconds
        sign = self._object(key).replace("/object/", "/object/sign/", 1)
        path = self._check(self.http.post(sign, json={"expiresIn": ttl}), "sign").json()["signedURL"]
        url = self.base + (path if path.startswith("/") else "/" + path)
        with self._lock:
            self._links[key] = (url, now + ttl)
        return url

    def _forget(self, key: str) -> None:
        with self._lock:
            self._links.pop(key, None)


@lru_cache
def get_storage() -> Storage:
    settings = get_settings()
    if settings.storage_backend == "local":
        return LocalStorage(settings.media_dir)
    if settings.storage_backend == "supabase":
        return SupabaseStorage(settings.supabase_url, settings.supabase_service_key, settings.supabase_bucket)
    raise RuntimeError(f"Unsupported STORAGE_BACKEND: {settings.storage_backend}")
