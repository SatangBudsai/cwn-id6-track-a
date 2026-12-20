-- CoolerCheck schema (DESIGN หัวข้อ 2) · idempotent: รันซ้ำได้
CREATE TABLE IF NOT EXISTS users (
  id            SERIAL PRIMARY KEY,
  username      TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  role          TEXT NOT NULL CHECK (role IN ('submitter','reviewer','admin')),
  unit          TEXT CHECK (unit IS NULL OR unit IN ('U1','U2'))
);

CREATE TABLE IF NOT EXISTS batches (
  id           BIGSERIAL PRIMARY KEY,
  submitted_by INT NOT NULL REFERENCES users(id),
  unit         TEXT NOT NULL,
  urgent       BOOLEAN NOT NULL DEFAULT false,
  item_count   INT NOT NULL,
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS items (
  id              BIGSERIAL PRIMARY KEY,
  batch_id        BIGINT NOT NULL REFERENCES batches(id) ON DELETE CASCADE,
  item_name       TEXT NOT NULL,
  unit            TEXT NOT NULL,
  urgent          BOOLEAN NOT NULL DEFAULT false,
  image           BYTEA,
  mime            TEXT,
  status          TEXT NOT NULL DEFAULT 'QUEUED',
  original_status TEXT,
  seq             INT,
  attempts        INT NOT NULL DEFAULT 0,
  upstream        TEXT,
  request_id      TEXT,
  raw             JSONB,
  answer          JSONB,
  error           TEXT,
  submitted_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  picked_at       TIMESTAMPTZ,
  finished_at     TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS overrides (
  id          BIGSERIAL PRIMARY KEY,
  item_id     BIGINT NOT NULL REFERENCES items(id) ON DELETE CASCADE,
  reviewer_id INT NOT NULL REFERENCES users(id),
  from_status TEXT NOT NULL,
  to_status   TEXT NOT NULL,
  reason      TEXT NOT NULL,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS dispatcher_state (
  id            INT PRIMARY KEY CHECK (id = 1),
  paused        BOOLEAN NOT NULL DEFAULT false,
  last_seq      INT NOT NULL DEFAULT 0,
  urgent_streak INT NOT NULL DEFAULT 0
);
INSERT INTO dispatcher_state (id) VALUES (1) ON CONFLICT (id) DO NOTHING;

CREATE TABLE IF NOT EXISTS upstream_stats (
  upstream     TEXT PRIMARY KEY,
  answer_count INT NOT NULL DEFAULT 0,
  last_ok_at   TIMESTAMPTZ,
  last_fail_at TIMESTAMPTZ
);

-- G4: หยิบตาม status + urgent + เวลาส่ง · รายงาน/กรองตามหน่วยงาน
CREATE INDEX IF NOT EXISTS idx_items_status_urgent_submitted ON items (status, urgent, submitted_at);
CREATE INDEX IF NOT EXISTS idx_items_unit_submitted ON items (unit, submitted_at);
CREATE INDEX IF NOT EXISTS idx_items_batch ON items (batch_id);
CREATE INDEX IF NOT EXISTS idx_overrides_item ON overrides (item_id);
