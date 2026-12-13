"""Private resume storage.

Files are stored under random server-generated keys, never under user-supplied filenames.
Buckets are private and every download goes through the backend, so ownership is checked
in one place. No public or presigned URLs are issued.
"""
import logging
import os
import secrets
from abc import ABC, abstractmethod
from pathlib import Path

logger = logging.getLogger(__name__)


class StorageError(Exception):
    pass


def new_object_key(owner_id: int, extension: str) -> str:
    """Build a random key such as 'resumes/42/9f2c...e1.pdf'. The original filename is never used."""
    ext = extension.lower().lstrip(".")
    if ext not in {"pdf", "docx"}:
        raise StorageError("Unsupported file extension for storage.")
    return f"resumes/{int(owner_id)}/{secrets.token_urlsafe(24)}.{ext}"


class ObjectStorage(ABC):
    @abstractmethod
    def put(self, key: str, data: bytes, content_type: str) -> None: ...

    @abstractmethod
    def get(self, key: str) -> bytes: ...

    @abstractmethod
    def delete(self, key: str) -> None: ...


class LocalStorage(ObjectStorage):
    """Development only. Files live on local disk with owner-only permissions."""

    def __init__(self, root: str):
        self.root = Path(root).resolve()

    def _path(self, key: str) -> Path:
        path = (self.root / key).resolve()
        if not path.is_relative_to(self.root):
            raise StorageError("Invalid storage key.")
        return path

    def put(self, key: str, data: bytes, content_type: str) -> None:
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)

    def get(self, key: str) -> bytes:
        try:
            return self._path(key).read_bytes()
        except FileNotFoundError as exc:
            raise StorageError("Object not found.") from exc

    def delete(self, key: str) -> None:
        try:
            self._path(key).unlink()
        except FileNotFoundError:
            pass


class S3Storage(ObjectStorage):
    """S3-compatible storage (AWS S3, Cloudflare R2, Backblaze B2, and similar)."""

    def __init__(self, client, bucket: str):
        self.client = client
        self.bucket = bucket

    def put(self, key: str, data: bytes, content_type: str) -> None:
        self.client.put_object(
            Bucket=self.bucket,
            Key=key,
            Body=data,
            ContentType=content_type,
            ACL="private",
            ServerSideEncryption="AES256",
        )

    def get(self, key: str) -> bytes:
        try:
            response = self.client.get_object(Bucket=self.bucket, Key=key)
        except self.client.exceptions.NoSuchKey as exc:
            raise StorageError("Object not found.") from exc
        return response["Body"].read()

    def delete(self, key: str) -> None:
        self.client.delete_object(Bucket=self.bucket, Key=key)


def build_storage(config) -> ObjectStorage:
    backend = config["STORAGE_BACKEND"]
    if backend == "local":
        return LocalStorage(config["LOCAL_STORAGE_DIR"])
    if backend == "s3":
        import boto3

        client = boto3.client(
            "s3",
            endpoint_url=config["S3_ENDPOINT_URL"],
            aws_access_key_id=config["S3_ACCESS_KEY_ID"],
            aws_secret_access_key=config["S3_SECRET_ACCESS_KEY"],
            region_name=config["S3_REGION"],
        )
        return S3Storage(client, config["S3_BUCKET"])
    raise StorageError(f"Unknown storage backend '{backend}'.")
