import os
import boto3
import pytest
from moto import mock_aws

from app.services.storage import LocalStorage, S3Storage, StorageError, build_storage, new_object_key


def test_keys_are_random_and_never_contain_filenames():
    first = new_object_key(7, "pdf")
    second = new_object_key(7, "pdf")

    assert first.startswith("resumes/7/") and first.endswith(".pdf")
    assert first != second
    assert ".." not in first


def test_unsupported_extension_is_rejected():
    with pytest.raises(StorageError):
        new_object_key(1, "exe")


def test_local_storage_round_trip_and_delete(tmp_path):
    storage = LocalStorage(str(tmp_path))
    key = new_object_key(1, "docx")

    storage.put(key, b"resume-bytes", "application/octet-stream")
    assert storage.get(key) == b"resume-bytes"

    storage.delete(key)
    with pytest.raises(StorageError):
        storage.get(key)


def test_local_storage_blocks_path_traversal(tmp_path):
    storage = LocalStorage(str(tmp_path / "root"))
    with pytest.raises(StorageError):
        storage.put("../escape.pdf", b"x", "application/pdf")


@pytest.mark.skipif(os.name == "nt", reason="Windows does not enforce Unix file permissions")
def test_local_storage_files_are_owner_only(tmp_path):
    storage = LocalStorage(str(tmp_path))
    key = new_object_key(1, "pdf")
    storage.put(key, b"x", "application/pdf")

    mode = (tmp_path / key).stat().st_mode & 0o777
    assert mode == 0o600


@mock_aws
def test_s3_storage_writes_private_encrypted_objects():
    client = boto3.client("s3", region_name="us-east-1")
    client.create_bucket(Bucket="talentiq-test")
    storage = S3Storage(client, "talentiq-test")
    key = new_object_key(3, "pdf")

    storage.put(key, b"pdf-bytes", "application/pdf")

    assert storage.get(key) == b"pdf-bytes"
    head = client.head_object(Bucket="talentiq-test", Key=key)
    assert head["ServerSideEncryption"] == "AES256"
    acl = client.get_object_acl(Bucket="talentiq-test", Key=key)
    public = [g for g in acl["Grants"] if "AllUsers" in str(g.get("Grantee", {}))]
    assert public == []

    storage.delete(key)
    with pytest.raises(StorageError):
        storage.get(key)


@mock_aws
def test_build_storage_selects_backend(tmp_path):
    local = build_storage({"STORAGE_BACKEND": "local", "LOCAL_STORAGE_DIR": str(tmp_path)})
    assert isinstance(local, LocalStorage)

    s3_config = {
        "STORAGE_BACKEND": "s3", "S3_ENDPOINT_URL": None, "S3_REGION": "us-east-1",
        "S3_ACCESS_KEY_ID": "test", "S3_SECRET_ACCESS_KEY": "test", "S3_BUCKET": "talentiq-test",
    }
    assert isinstance(build_storage(s3_config), S3Storage)
