"""Object storage abstraction supporting MinIO (local) and AWS S3 (production)."""
import os
import re

try:
    import boto3
    from botocore.config import Config
    from botocore.exceptions import ClientError
except ImportError:  # pragma: no cover
    boto3 = None
    Config = None
    ClientError = Exception

MAX_UPLOAD_BYTES = 8 * 1024 * 1024
ALLOWED_MIME_EXT = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
    "image/gif": "gif",
}


def get_provider() -> str:
    return os.environ.get("STORAGE_PROVIDER", "db").strip().lower()


def validate_image_signature(data: bytes, mime: str) -> bool:
    if not data or len(data) > MAX_UPLOAD_BYTES:
        return False
    if mime == "image/jpeg":
        return data.startswith(b"\xff\xd8\xff")
    if mime == "image/png":
        return data.startswith(b"\x89PNG\r\n\x1a\n")
    if mime == "image/gif":
        return data.startswith((b"GIF87a", b"GIF89a"))
    if mime == "image/webp":
        return data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    return False


def safe_object_key(user_id: str, media_id: str, mime: str) -> str:
    if mime not in ALLOWED_MIME_EXT:
        raise ValueError("Unsupported image type.")
    uid_clean = re.sub(r"[^A-Za-z0-9_-]", "", user_id)
    mid_clean = re.sub(r"[^A-Za-z0-9_-]", "", media_id)
    if not uid_clean or not mid_clean:
        raise ValueError("Invalid identifier for object key.")
    return f"uploads/{uid_clean}/{mid_clean}.{ALLOWED_MIME_EXT[mime]}"


def _client():
    if boto3 is None:
        raise RuntimeError("boto3 is required for MinIO/S3 storage. Install backend/requirements.txt.")
    provider = get_provider()
    region = os.environ.get("AWS_REGION", "us-east-1")
    if provider == "minio":
        endpoint = os.environ.get("MINIO_ENDPOINT", "http://127.0.0.1:9000")
        key = os.environ.get("MINIO_ACCESS_KEY", "moments_minio")
        secret = os.environ.get("MINIO_SECRET_KEY", "moments_minio_secret")
        return boto3.client(
            "s3",
            endpoint_url=endpoint,
            aws_access_key_id=key,
            aws_secret_access_key=secret,
            region_name=region,
            config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
        )
    return boto3.client("s3", region_name=region, config=Config(signature_version="s3v4"))


def get_bucket() -> str:
    return os.environ.get("S3_BUCKET", "moments-media")


def ensure_bucket():
    if get_provider() not in ("minio", "s3"):
        return
    cli = _client()
    bucket = get_bucket()
    try:
        cli.head_bucket(Bucket=bucket)
    except ClientError:
        if get_provider() == "minio":
            cli.create_bucket(Bucket=bucket)
        else:
            raise


def put_object(key: str, data: bytes, content_type: str):
    if ".." in key or key.startswith("/"):
        raise ValueError("Unsafe object key.")
    ensure_bucket()
    _client().put_object(Bucket=get_bucket(), Key=key, Body=data, ContentType=content_type)


def get_object(key: str) -> bytes:
    if ".." in key or key.startswith("/"):
        raise ValueError("Unsafe object key.")
    resp = _client().get_object(Bucket=get_bucket(), Key=key)
    return resp["Body"].read()


def delete_object(key: str):
    if ".." in key or key.startswith("/"):
        raise ValueError("Unsafe object key.")
    _client().delete_object(Bucket=get_bucket(), Key=key)


def presigned_get_url(key: str, expires: int = 300) -> str:
    if ".." in key or key.startswith("/"):
        raise ValueError("Unsafe object key.")
    return _client().generate_presigned_url(
        "get_object",
        Params={"Bucket": get_bucket(), "Key": key},
        ExpiresIn=expires,
    )
