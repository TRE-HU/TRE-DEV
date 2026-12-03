"""Soft-WORM ObjectStorage abstraction (A5 ObjectStorage: putNew write-once + read-only get)."""

from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from app.core.config import Settings, get_settings
from app.core.exceptions import DomainValidationError, NotFoundError, OverwriteRejectedError

SAFE_OBJECT_ID_RE = re.compile(r"^[A-Za-z0-9._/\-]{1,200}$")


@dataclass(frozen=True)
class StoredObject:
    object_id: str
    sha256: str
    size_bytes: int


def compute_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def validate_object_id(object_id: str) -> str:
    clean = (object_id or "").strip().lstrip("/")
    if not clean or ".." in clean or not SAFE_OBJECT_ID_RE.match(clean):
        raise DomainValidationError("Invalid object_id format")
    return clean


class ObjectStorage(Protocol):
    """Soft WORM vault contract: put_new rejects any existing key; get is read-only."""

    def put_new(self, object_id: str, data: bytes) -> StoredObject: ...
    def get(self, object_id: str) -> bytes: ...
    def exists(self, object_id: str) -> bool: ...
    def sha256(self, object_id: str) -> str: ...


class InMemoryWormStorage:
    """Deterministic in-memory Soft-WORM storage double for fast unit tests."""

    def __init__(self) -> None:
        self._objects: dict[str, bytes] = {}
        self.put_calls: int = 0
        self.get_calls: list[str] = []

    def put_new(self, object_id: str, data: bytes) -> StoredObject:
        key = validate_object_id(object_id)
        if key in self._objects:
            raise OverwriteRejectedError(
                f"Soft WORM violation: object '{key}' already exists and cannot be overwritten"
            )
        self._objects[key] = bytes(data)
        self.put_calls += 1
        return StoredObject(object_id=key, sha256=compute_sha256(data), size_bytes=len(data))

    def get(self, object_id: str) -> bytes:
        key = validate_object_id(object_id)
        self.get_calls.append(key)
        if key not in self._objects:
            raise NotFoundError(f"Vault object '{key}' not found")
        return self._objects[key]

    def exists(self, object_id: str) -> bool:
        key = validate_object_id(object_id)
        return key in self._objects

    def sha256(self, object_id: str) -> str:
        return compute_sha256(self.get(object_id))


class LocalWormStorage:
    """Filesystem Soft-WORM adapter using atomic O_CREAT|O_EXCL so existing files can never be overwritten."""

    def __init__(self, root_dir: str | Path) -> None:
        self.root = Path(root_dir).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _resolve_path(self, object_id: str) -> Path:
        key = validate_object_id(object_id)
        target = (self.root / key).resolve()
        if not str(target).startswith(str(self.root)):
            raise DomainValidationError("Object path escapes vault root")
        return target

    def put_new(self, object_id: str, data: bytes) -> StoredObject:
        key = validate_object_id(object_id)
        target = self._resolve_path(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(str(target), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o440)
        except FileExistsError as exc:
            raise OverwriteRejectedError(
                f"Soft WORM violation: object '{key}' already exists and cannot be overwritten"
            ) from exc
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
        except Exception:
            if target.exists():
                target.chmod(0o600)
                target.unlink()
            raise
        return StoredObject(object_id=key, sha256=compute_sha256(data), size_bytes=len(data))

    def get(self, object_id: str) -> bytes:
        target = self._resolve_path(object_id)
        if not target.is_file():
            raise NotFoundError(f"Vault object '{object_id}' not found")
        return target.read_bytes()

    def exists(self, object_id: str) -> bool:
        return self._resolve_path(object_id).is_file()

    def sha256(self, object_id: str) -> str:
        return compute_sha256(self.get(object_id))


class S3WormStorage:
    """MinIO / Amazon S3 Soft-WORM storage adapter (guards overwrite via HeadObject + IfNoneMatch='*')."""

    def __init__(self, settings: Settings, *, client: Any | None = None) -> None:
        import boto3
        from botocore.config import Config
        from botocore.exceptions import ClientError

        self._ClientError = ClientError
        self.bucket = settings.s3_bucket
        self.region = settings.s3_region
        endpoint = (settings.s3_endpoint_url or "").strip()
        if settings.require_https_externals and endpoint and not endpoint.startswith("https://"):
            raise DomainValidationError("Object storage endpoint must use HTTPS")

        if client is not None:
            self.client = client
        else:
            # MinIO / custom S3-compatible endpoints require path-style addressing inside Docker networks
            use_path_style = bool(endpoint) and settings.s3_force_path_style
            boto_cfg = Config(s3={"addressing_style": "path" if use_path_style else "auto"})
            client_kwargs: dict[str, Any] = {
                "region_name": settings.s3_region,
                "config": boto_cfg,
            }
            if endpoint:
                client_kwargs["endpoint_url"] = endpoint
            # When keys are omitted, boto3 falls back to EC2 IAM Instance Role / default AWS credential chain
            if settings.s3_access_key and settings.s3_secret_key:
                client_kwargs["aws_access_key_id"] = settings.s3_access_key
                client_kwargs["aws_secret_access_key"] = settings.s3_secret_key
            self.client = boto3.client("s3", **client_kwargs)
        self._ensure_bucket()

    def _ensure_bucket(self) -> None:
        try:
            self.client.head_bucket(Bucket=self.bucket)
        except self._ClientError:
            create_kwargs: dict[str, Any] = {"Bucket": self.bucket}
            if self.region and self.region != "us-east-1":
                create_kwargs["CreateBucketConfiguration"] = {"LocationConstraint": self.region}
            try:
                self.client.create_bucket(**create_kwargs)
            except self._ClientError as exc:
                code = exc.response.get("Error", {}).get("Code", "")
                if code not in {"BucketAlreadyOwnedByYou", "BucketAlreadyExists"}:
                    raise

    def exists(self, object_id: str) -> bool:
        key = validate_object_id(object_id)
        try:
            self.client.head_object(Bucket=self.bucket, Key=key)
            return True
        except self._ClientError as exc:
            code = exc.response.get("Error", {}).get("Code", "")
            if code in {"404", "NoSuchKey", "NotFound"}:
                return False
            raise

    def put_new(self, object_id: str, data: bytes) -> StoredObject:
        key = validate_object_id(object_id)
        if self.exists(key):
            raise OverwriteRejectedError(
                f"Soft WORM violation: object '{key}' already exists and cannot be overwritten"
            )
        try:
            self.client.put_object(
                Bucket=self.bucket,
                Key=key,
                Body=data,
                IfNoneMatch="*",
            )
        except self._ClientError as exc:
            code = exc.response.get("Error", {}).get("Code", "")
            if code in {"PreconditionFailed", "412"}:
                raise OverwriteRejectedError(
                    f"Soft WORM violation: object '{key}' already exists and cannot be overwritten"
                ) from exc
            raise
        return StoredObject(object_id=key, sha256=compute_sha256(data), size_bytes=len(data))

    def get(self, object_id: str) -> bytes:
        key = validate_object_id(object_id)
        try:
            resp = self.client.get_object(Bucket=self.bucket, Key=key)
            return resp["Body"].read()
        except self._ClientError as exc:
            code = exc.response.get("Error", {}).get("Code", "")
            if code in {"404", "NoSuchKey", "NotFound"}:
                raise NotFoundError(f"Vault object '{key}' not found") from exc
            raise

    def sha256(self, object_id: str) -> str:
        return compute_sha256(self.get(object_id))


def build_storage(settings: Settings | None = None) -> ObjectStorage:
    cfg = settings or get_settings()
    if cfg.storage_backend == "memory":
        return InMemoryWormStorage()
    if cfg.storage_backend == "s3":
        return S3WormStorage(cfg)
    return LocalWormStorage(cfg.local_storage_dir)
