-- migrate:up
CREATE SCHEMA IF NOT EXISTS tasker;

CREATE TABLE tasker.workflows (
    id          uuid        PRIMARY KEY,
    owner       text        NOT NULL,
    name        text        NOT NULL,
    description text        NOT NULL DEFAULT '',
    cards       jsonb       NOT NULL DEFAULT '[]'::jsonb,
    connections jsonb       NOT NULL DEFAULT '[]'::jsonb,
    state       text        NOT NULL,
    version     integer     NOT NULL,
    created_at  timestamptz NOT NULL,
    updated_at  timestamptz NOT NULL,
    CONSTRAINT workflows_name_length_check CHECK (length(name) BETWEEN 1 AND 200),
    CONSTRAINT workflows_description_length_check CHECK (length(description) <= 2000),
    CONSTRAINT workflows_cards_array_check CHECK (jsonb_typeof(cards) = 'array'),
    CONSTRAINT workflows_connections_array_check CHECK (jsonb_typeof(connections) = 'array'),
    CONSTRAINT workflows_state_check CHECK (state IN ('ACTIVE', 'PAUSED', 'ARCHIVED')),
    CONSTRAINT workflows_version_check CHECK (version >= 1)
);
CREATE INDEX workflows_owner_updated_at_idx ON tasker.workflows (owner, updated_at DESC);

CREATE TABLE tasker.favorite_cards (
    id         uuid        PRIMARY KEY,
    owner      text        NOT NULL,
    name       text        NOT NULL,
    config     jsonb       NOT NULL,
    created_at timestamptz NOT NULL,
    CONSTRAINT favorite_cards_name_length_check CHECK (length(name) BETWEEN 1 AND 200),
    CONSTRAINT favorite_cards_config_object_check CHECK (jsonb_typeof(config) = 'object')
);
CREATE INDEX favorite_cards_owner_created_at_idx ON tasker.favorite_cards (owner, created_at);

CREATE TABLE tasker.schedules (
    workflow_id uuid        PRIMARY KEY REFERENCES tasker.workflows (id) ON DELETE CASCADE,
    cron        text        NOT NULL,
    timezone    text        NOT NULL,
    next_run_at timestamptz,
    last_run_at timestamptz,
    CONSTRAINT schedules_cron_length_check CHECK (length(cron) BETWEEN 1 AND 120),
    CONSTRAINT schedules_timezone_length_check CHECK (length(timezone) BETWEEN 1 AND 64)
);
CREATE INDEX schedules_due_idx ON tasker.schedules (next_run_at) WHERE next_run_at IS NOT NULL;

CREATE TABLE tasker.runs (
    id                  uuid        PRIMARY KEY,
    workflow_id         uuid,
    workflow_version    integer,
    name                text        NOT NULL,
    owner               text        NOT NULL,
    trigger             text        NOT NULL,
    status              text        NOT NULL,
    snapshot            jsonb       NOT NULL,
    output              jsonb,
    error               text,
    worker              text,
    lease_until         timestamptz,
    cancel_requested_at timestamptz,
    requested_at        timestamptz NOT NULL,
    started_at          timestamptz,
    finished_at         timestamptz,
    CONSTRAINT runs_name_length_check CHECK (length(name) BETWEEN 1 AND 200),
    CONSTRAINT runs_trigger_check CHECK (trigger IN ('manual', 'schedule')),
    CONSTRAINT runs_status_check
        CHECK (status IN ('QUEUED', 'RUNNING', 'SUCCEEDED', 'FAILED', 'CANCELLED')),
    CONSTRAINT runs_snapshot_object_check CHECK (jsonb_typeof(snapshot) = 'object')
);
CREATE INDEX runs_owner_requested_at_idx ON tasker.runs (owner, requested_at DESC);
CREATE INDEX runs_workflow_requested_at_idx ON tasker.runs (workflow_id, requested_at DESC);
CREATE INDEX runs_queued_idx ON tasker.runs (requested_at, id) WHERE status = 'QUEUED';
CREATE INDEX runs_lease_idx ON tasker.runs (lease_until) WHERE status = 'RUNNING';
CREATE INDEX runs_finished_at_idx ON tasker.runs (finished_at);

CREATE TABLE tasker.run_steps (
    run_id      uuid        NOT NULL REFERENCES tasker.runs (id) ON DELETE CASCADE,
    card_path   text        NOT NULL,
    kind        text        NOT NULL,
    label       text        NOT NULL,
    status      text        NOT NULL,
    output      jsonb,
    error       text,
    started_at  timestamptz NOT NULL,
    finished_at timestamptz,
    PRIMARY KEY (run_id, card_path),
    CONSTRAINT run_steps_status_check
        CHECK (status IN ('RUNNING', 'SUCCEEDED', 'FAILED', 'SKIPPED', 'CANCELLED'))
);

CREATE TABLE tasker.outbox (
    id            text        PRIMARY KEY,
    topic         text        NOT NULL,
    key           text,
    event         jsonb       NOT NULL,
    status        text        NOT NULL DEFAULT 'PENDING',
    attempts      integer     NOT NULL DEFAULT 0,
    last_error    text,
    trace_context jsonb       NOT NULL DEFAULT '{}'::jsonb,
    created_at    timestamptz NOT NULL DEFAULT now(),
    published_at  timestamptz,
    CONSTRAINT outbox_status_check CHECK (status IN ('PENDING', 'PUBLISHED', 'FAILED'))
);
CREATE INDEX outbox_pending_idx ON tasker.outbox (created_at, id) WHERE status = 'PENDING';
CREATE INDEX outbox_published_at_idx ON tasker.outbox (published_at) WHERE status = 'PUBLISHED';

-- migrate:down
DROP SCHEMA tasker CASCADE;
