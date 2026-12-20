-- Moments & More: Add object_key to media table for S3/MinIO object storage (Phase 2)
CREATE TABLE IF NOT EXISTS media (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  mime TEXT NOT NULL,
  data BYTEA DEFAULT ''::bytea,
  object_key TEXT DEFAULT ''
);
ALTER TABLE media ADD COLUMN IF NOT EXISTS object_key TEXT DEFAULT '';
