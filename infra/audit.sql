-- Prefect's own database lives next to the audit tables.
CREATE DATABASE prefect;

-- One row per bot run, one per step: who, what, when, outcome, screenshot. Append-only by convention.
CREATE TABLE runs (
  id           uuid PRIMARY KEY,
  flow         text NOT NULL,
  started_at   timestamptz NOT NULL DEFAULT now(),
  finished_at  timestamptz,
  status       text NOT NULL DEFAULT 'running' CHECK (status IN ('running', 'succeeded', 'failed', 'partial')),
  stats        jsonb NOT NULL DEFAULT '{}'
);
CREATE TABLE steps (
  id           bigserial PRIMARY KEY,
  run_id       uuid NOT NULL REFERENCES runs(id),
  item_key     text,
  name         text NOT NULL,
  attempt      int NOT NULL DEFAULT 1,
  status       text NOT NULL CHECK (status IN ('ok', 'retry', 'failed', 'fallback', 'skipped')),
  locator      text,
  detail       text,
  screenshot   text,
  duration_ms  int,
  at           timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX steps_run ON steps (run_id, id);
-- Idempotency: a business item (invoice number, CSV row hash, case ref) is done once per flow.
CREATE TABLE done_items (
  flow         text NOT NULL,
  item_key     text NOT NULL,
  run_id       uuid NOT NULL REFERENCES runs(id),
  result       jsonb NOT NULL DEFAULT '{}',
  done_at      timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (flow, item_key)
);
