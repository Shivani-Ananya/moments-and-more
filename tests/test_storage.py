"""Automated tests for Phase 2 object storage (MinIO / S3-compatible)."""
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

import storage  # noqa: E402

PNG_1X1 = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00"
    b"\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
)
JPEG_MIN = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00\xff\xd9"


class StorageTests(unittest.TestCase):
    def test_signature_validation_and_size_limit(self):
        self.assertTrue(storage.validate_image_signature(PNG_1X1, "image/png"))
        self.assertTrue(storage.validate_image_signature(JPEG_MIN, "image/jpeg"))
        self.assertFalse(storage.validate_image_signature(b"not-an-image", "image/png"))
        self.assertFalse(storage.validate_image_signature(PNG_1X1, "image/jpeg"))
        self.assertFalse(storage.validate_image_signature(b"x" * (storage.MAX_UPLOAD_BYTES + 1), "image/png"))

    def test_safe_object_key_prevents_traversal(self):
        key = storage.safe_object_key("../user_1", "../../media_2", "image/png")
        self.assertEqual(key, "uploads/user_1/media_2.png")
        self.assertNotIn("..", key)

    def test_minio_roundtrip_and_missing_object(self):
        if os.environ.get("STORAGE_PROVIDER") != "minio":
            self.skipTest("STORAGE_PROVIDER=minio not set")
        key = storage.safe_object_key("test_user", "test_png_1", "image/png")
        storage.put_object(key, PNG_1X1, "image/png")
        fetched = storage.get_object(key)
        self.assertEqual(fetched, PNG_1X1)
        url = storage.presigned_get_url(key, expires=60)
        self.assertIn("X-Amz-Signature", url)
        storage.delete_object(key)
        with self.assertRaises(Exception):
            storage.get_object(key)


if __name__ == "__main__":
    unittest.main()
