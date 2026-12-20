-- Moments & More: Initial PostgreSQL Schema (Phase 1)

CREATE TABLE IF NOT EXISTS users (
  id TEXT PRIMARY KEY,
  email TEXT NOT NULL,
  name TEXT NOT NULL,
  password TEXT NOT NULL,
  avatar TEXT DEFAULT ''
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email_lower ON users (LOWER(email));

CREATE TABLE IF NOT EXISTS sessions (
  token TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  expires BIGINT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions (user_id);

CREATE TABLE IF NOT EXISTS events (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  type TEXT NOT NULL,
  date TEXT NOT NULL,
  time TEXT DEFAULT '',
  venue TEXT DEFAULT '',
  theme TEXT DEFAULT '',
  palette TEXT DEFAULT '',
  budget DOUBLE PRECISION DEFAULT 0,
  guest_target INTEGER DEFAULT 0,
  description TEXT DEFAULT '',
  photo TEXT DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_events_user_id ON events (user_id);

CREATE TABLE IF NOT EXISTS boards (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  event_id TEXT REFERENCES events(id) ON DELETE CASCADE,
  name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS saved_ideas (
  id TEXT PRIMARY KEY,
  board_id TEXT NOT NULL REFERENCES boards(id) ON DELETE CASCADE,
  idea_id TEXT NOT NULL,
  UNIQUE (board_id, idea_id)
);

CREATE TABLE IF NOT EXISTS guests (
  id TEXT PRIMARY KEY,
  event_id TEXT NOT NULL REFERENCES events(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  email TEXT DEFAULT '',
  rsvp TEXT DEFAULT 'Pending',
  notes TEXT DEFAULT '',
  title TEXT DEFAULT '',
  phone TEXT DEFAULT '',
  category TEXT DEFAULT '',
  group_name TEXT DEFAULT '',
  side TEXT DEFAULT '',
  relationship TEXT DEFAULT '',
  dietary TEXT DEFAULT '',
  accessibility TEXT DEFAULT '',
  seating_pref TEXT DEFAULT '',
  locked INTEGER DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_guests_event_id ON guests (event_id);

CREATE TABLE IF NOT EXISTS guest_groups (
  id TEXT PRIMARY KEY,
  event_id TEXT NOT NULL REFERENCES events(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  placement TEXT DEFAULT 'Prefer together'
);

CREATE TABLE IF NOT EXISTS tables (
  id TEXT PRIMARY KEY,
  event_id TEXT NOT NULL REFERENCES events(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  kind TEXT NOT NULL,
  capacity INTEGER NOT NULL,
  x DOUBLE PRECISION DEFAULT 20,
  y DOUBLE PRECISION DEFAULT 20
);

CREATE TABLE IF NOT EXISTS seats (
  guest_id TEXT PRIMARY KEY REFERENCES guests(id) ON DELETE CASCADE,
  table_id TEXT NOT NULL REFERENCES tables(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS tasks (
  id TEXT PRIMARY KEY,
  event_id TEXT NOT NULL REFERENCES events(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  done INTEGER DEFAULT 0,
  cost DOUBLE PRECISION DEFAULT 0
);

CREATE TABLE IF NOT EXISTS invitations (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  event_id TEXT REFERENCES events(id) ON DELETE CASCADE,
  design TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS gift_lists (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  event_id TEXT REFERENCES events(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  kind TEXT DEFAULT 'Gift list',
  share_token TEXT UNIQUE,
  max_participants INTEGER DEFAULT 0,
  event_date TEXT DEFAULT '',
  category TEXT DEFAULT '',
  budget TEXT DEFAULT '',
  deadline TEXT DEFAULT '',
  description TEXT DEFAULT '',
  venue TEXT DEFAULT '',
  person TEXT DEFAULT '',
  status TEXT DEFAULT 'Open'
);

CREATE TABLE IF NOT EXISTS gifts (
  id TEXT PRIMARY KEY,
  list_id TEXT NOT NULL REFERENCES gift_lists(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  recipient TEXT DEFAULT '',
  price DOUBLE PRECISION DEFAULT 0,
  description TEXT DEFAULT '',
  image TEXT DEFAULT '',
  status TEXT DEFAULT 'Ideas',
  surprise INTEGER DEFAULT 0,
  quantity INTEGER DEFAULT 1,
  purchase_link TEXT DEFAULT '',
  priority TEXT DEFAULT 'Medium',
  reserved_by TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS contributions (
  id TEXT PRIMARY KEY,
  gift_id TEXT NOT NULL REFERENCES gifts(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  amount DOUBLE PRECISION NOT NULL
);

CREATE TABLE IF NOT EXISTS participants (
  id TEXT PRIMARY KEY,
  list_id TEXT NOT NULL REFERENCES gift_lists(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  wishlist TEXT DEFAULT '',
  user_id TEXT DEFAULT '',
  phone TEXT DEFAULT '',
  email TEXT DEFAULT '',
  interests TEXT DEFAULT '',
  preferences TEXT DEFAULT '',
  avoid TEXT DEFAULT '',
  opt_in INTEGER DEFAULT 1,
  help_with TEXT DEFAULT '',
  idea TEXT DEFAULT '',
  contribution DOUBLE PRECISION DEFAULT 0
);

CREATE TABLE IF NOT EXISTS assignments (
  giver_id TEXT PRIMARY KEY REFERENCES participants(id) ON DELETE CASCADE,
  recipient_id TEXT UNIQUE NOT NULL REFERENCES participants(id) ON DELETE CASCADE,
  CHECK (giver_id <> recipient_id)
);

CREATE TABLE IF NOT EXISTS event_categories (
  name TEXT PRIMARY KEY
);

CREATE TABLE IF NOT EXISTS event_themes (
  id TEXT PRIMARY KEY,
  details TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS invitation_templates (
  id TEXT PRIMARY KEY,
  details TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS notifications (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  message TEXT NOT NULL,
  created BIGINT NOT NULL
);
