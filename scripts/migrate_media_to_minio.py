"""Migrate existing media blobs from SQLite/PostgreSQL into MinIO/S3 without deleting originals."""
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

import db as db_mod  # noqa: E402
import storage as storage_mod  # noqa: E402


def migrate_media() -> int:
    if storage_mod.get_provider() not in ("minio", "s3"):
        raise SystemExit("Set STORAGE_PROVIDER=minio or s3 before running media migration.")
    sqlite_path = Path(os.environ.get("MOMENTS_SQLITE_PATH", ROOT / "backend" / "data" / "moments.sqlite3"))
    count = 0
    with db_mod.connect(sqlite_path) as c:
        rows = c.execute("SELECT id, user_id, mime, data, object_key FROM media").fetchall()
        for r in rows:
            if r.get("object_key") or not r.get("data"):
                continue
            key = storage_mod.safe_object_key(r["user_id"], r["id"], r["mime"])
            storage_mod.put_object(key, bytes(r["data"]), r["mime"])
            c.execute("UPDATE media SET object_key=? WHERE id=?", (key, r["id"]))
            count += 1
    return count


if __name__ == "__main__":
    migrated = migrate_media()
    print(f"Migrated {migrated} media objects to {storage_mod.get_provider()}.")
