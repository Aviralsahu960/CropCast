"""Photo storage adapter interface.

Supports:
- SupabaseStorageAdapter: private Supabase Storage bucket with signed URLs (recommended free tier)
- LocalStorageAdapter: local disk storage for offline development & unit tests

Switching providers later (e.g. to Backblaze B2) only requires adding one adapter class.
"""

from pathlib import Path
from typing import Protocol
from urllib.parse import quote

import httpx

from app.config import Settings, get_settings


class StorageError(RuntimeError):
    """Raised when a photo storage operation fails."""


class StorageAdapter(Protocol):
    """Minimal contract for CropCast private photo storage."""

    backend_name: str

    def upload_bytes(self, storage_key: str, data: bytes, content_type: str = "image/jpeg") -> str:
        """Persist binary image data under `storage_key` and return the stored key."""

    def get_access_url(self, storage_key: str, expires_in: int = 3600) -> str:
        """Return a temporary signed URL (or local relative reference) to view the photo."""

    def delete_object(self, storage_key: str) -> None:
        """Delete the stored photo (supports proposal privacy deletion safeguard)."""


class LocalStorageAdapter:
    """Stores photos under a local directory (for offline dev and automated tests)."""

    backend_name = "local"

    def __init__(self, root_dir: str | Path) -> None:
        self.root_dir = Path(root_dir).resolve()
        self.root_dir.mkdir(parents=True, exist_ok=True)

    def _safe_path(self, storage_key: str) -> Path:
        cleaned = storage_key.lstrip("/\\")
        target = (self.root_dir / cleaned).resolve()
        if not str(target).startswith(str(self.root_dir)):
            raise StorageError("Invalid storage key path.")
        return target

    def upload_bytes(self, storage_key: str, data: bytes, content_type: str = "image/jpeg") -> str:
        target = self._safe_path(storage_key)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return storage_key.replace("\\", "/")

    def get_access_url(self, storage_key: str, expires_in: int = 3600) -> str:
        return f"local://{storage_key.replace('\\', '/')}"

    def delete_object(self, storage_key: str) -> None:
        target = self._safe_path(storage_key)
        if target.exists():
            target.unlink()


class SupabaseStorageAdapter:
    """Stores photos in a private Supabase Storage bucket via REST API."""

    backend_name = "supabase"

    def __init__(
        self,
        supabase_url: str,
        service_role_key: str,
        bucket: str,
        default_signed_seconds: int = 3600,
    ) -> None:
        if not supabase_url or not service_role_key or not bucket:
            raise StorageError(
                "Supabase Storage requires SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, and SUPABASE_STORAGE_BUCKET."
            )
        self.base_url = supabase_url.rstrip("/")
        self.bucket = bucket
        self.default_signed_seconds = default_signed_seconds
        # New Supabase `sb_secret_...` keys are non-JWTs and belong only in `apikey`.
        # Legacy JWT `service_role` keys (`eyJ...`) use both `apikey` and `Authorization: Bearer`.
        self.headers = {"apikey": service_role_key}
        if not service_role_key.startswith("sb_"):
            self.headers["Authorization"] = f"Bearer {service_role_key}"

    def upload_bytes(self, storage_key: str, data: bytes, content_type: str = "image/jpeg") -> str:
        key_clean = storage_key.lstrip("/")
        encoded_key = quote(key_clean, safe="/")
        url = f"{self.base_url}/storage/v1/object/{self.bucket}/{encoded_key}"
        headers = {**self.headers, "Content-Type": content_type, "x-upsert": "true"}

        response = httpx.post(url, headers=headers, content=data, timeout=30.0)
        if response.status_code >= 400:
            raise StorageError(f"Supabase upload failed ({response.status_code}): {response.text}")
        return key_clean

    def get_access_url(self, storage_key: str, expires_in: int | None = None) -> str:
        key_clean = storage_key.lstrip("/")
        encoded_key = quote(key_clean, safe="/")
        ttl = expires_in or self.default_signed_seconds
        url = f"{self.base_url}/storage/v1/object/sign/{self.bucket}/{encoded_key}"

        response = httpx.post(url, headers=self.headers, json={"expiresIn": ttl}, timeout=15.0)
        if response.status_code >= 400:
            raise StorageError(f"Supabase signed URL failed ({response.status_code}): {response.text}")

        signed_path = response.json().get("signedURL")
        if not signed_path:
            raise StorageError("Supabase signed URL response did not contain signedURL.")
        if signed_path.startswith("http"):
            return signed_path
        return f"{self.base_url}/storage/v1{signed_path}"

    def delete_object(self, storage_key: str) -> None:
        key_clean = storage_key.lstrip("/")
        url = f"{self.base_url}/storage/v1/object/{self.bucket}"
        response = httpx.request(
            "DELETE",
            url,
            headers=self.headers,
            json={"prefixes": [key_clean]},
            timeout=15.0,
        )
        if response.status_code >= 400 and response.status_code != 404:
            raise StorageError(f"Supabase delete failed ({response.status_code}): {response.text}")


def build_storage_adapter(settings: Settings | None = None) -> StorageAdapter:
    """Instantiate the configured storage adapter."""
    cfg = settings or get_settings()
    backend = cfg.storage_backend.strip().lower()
    if backend == "supabase":
        return SupabaseStorageAdapter(
            supabase_url=cfg.supabase_url,
            service_role_key=cfg.supabase_service_role_key,
            bucket=cfg.supabase_storage_bucket,
            default_signed_seconds=cfg.supabase_signed_url_seconds,
        )
    if backend == "local":
        return LocalStorageAdapter(cfg.local_storage_dir)
    raise StorageError(f"Unsupported STORAGE_BACKEND: {cfg.storage_backend!r}. Use 'local' or 'supabase'.")
