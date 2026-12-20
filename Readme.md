# tasker-service

Stores Tasker's workflows and favorite cards with the user who owns them, starts their runs by hand or on a schedule, and runs them itself: a pool of run workers claims queued runs from PostgreSQL, walks each workflow's cards wave by wave and records every step. Notification cards go out as Kafka events that notification-service delivers; Python code runs in a sandbox container beside the service.

**[Using tasker-service](#using-tasker-service)** — run it, connect to it, configure it.
**[Working on tasker-service](#working-on-tasker-service)** — how it is built and how to extend it.

```text
  homelab-ui ──► /api/tasker ──► REST /v1/* ──► tasker-service ──► PostgreSQL tasker.*
                                           │   │   │
                     run workers ◄─────────┘   │   └──► outbox ──► relay ──► Kafka "notifications"
                          │                    │                                   │
                          ├──► HTTP calls      │                                   ▼
                          │    (APIs, agents)  │                         notification-service
                          └──► sandbox ◄───────┘
                               127.0.0.1:8090 (same pod)
```

---

## Using tasker-service

### Run it

```bash
cp .env.example .env    # then fill in the database and Kafka values
make install_dev
make sandbox            # uv run granian … on 127.0.0.1:8090, in its own terminal
make run                # uv run granian … on <host>:8003
```

It needs PostgreSQL with the `tasker` schema (`DATABASE_URL=… uv run pycraftcore-migrate migrations` creates it; in the homelab the app chart runs it before each version) and a Kafka broker with the `notifications` topic.

| Endpoint | What it does |
|---|---|
| `GET /v1/cards` | The card catalog: every kind with its ports, its fields and their choices. The UI builds its palette and forms from it |
| `GET /v1/workflows?state=` | Your workflows (`ACTIVE`, `PAUSED`, `ARCHIVED`), newest first, with their next and last scheduled run |
| `GET /v1/workflows/{id}` | One workflow with its cards, connections, schedule and the problems that keep it from running |
| `PUT /v1/workflows/{id}` | Save (create or revise) a workflow: `{"name", "description", "cards", "connections"}`. An unfinished workflow is saved; its `problems` say what is missing |
| `DELETE /v1/workflows/{id}` | Delete a workflow; its queued and running runs are cancelled first, its past runs stay |
| `POST /v1/workflows/{id}/runs` | Run it now (`202`), or `409` with `problems` when it cannot run |
| `POST /v1/workflows/{id}/pause`, `…/resume` | Stop planning scheduled runs, or plan the next one again from now |
| `POST /v1/workflows/{id}/archive` | Make it read-only for good: no more runs, queued and running ones cancelled |
| `POST /v1/runs` | Run a draft without saving it: `{"name", "cards", "connections"}` (`202`) |
| `GET /v1/runs?workflow_id=&status=&limit=` | Your runs, newest first |
| `GET /v1/runs/{id}` | One run with the cards it ran and every step, by card path (`group/inner`, `each[2]/inner`) |
| `POST /v1/runs/{id}/cancel` | Cancel a queued or running run (`409` once it has settled) |
| `GET /v1/favorites`, `POST /v1/favorites`, `DELETE /v1/favorites/{id}` | Your favorite cards: `{"name", "config": {"kind", …}}` |
| `GET /v1/admin/owners` | Admins: every owner with their workflows, runs, active runs and last run |
| `GET /v1/admin/workflows?owner=&state=`, `GET /v1/admin/runs?owner=&workflow_id=&status=&limit=` | Admins: one owner's workflows or runs |
| `/actuator/health`, `/actuator/health/readiness`, `/actuator/info` | Health and version |

`/v1/*` needs a Keycloak access token for the audience `homelab-api`, with the realm role in `APP_REQUIRED_ROLE` (`app:tasker` in the homelab). The owner is the token's `preferred_username`, or its subject without one; an admin is a token whose `groups` holds `ADMIN_GROUP`. In the homelab the routes sit under `https://homelab.<tailnet>/api/tasker`.

| Status | When |
|---|---|
| `403` | Not allowed (an admin revising someone else's workflow, a user on `/v1/admin/*`) |
| `404` | Not found, or not yours |
| `409` | The run or workflow cannot change that way, or the workflow cannot run (`problems` lists why) |
| `422` | A card or connection is malformed: an unknown kind, a field of the wrong type, a loop |

### Who may do what

| | The owner | An admin (`ADMIN_GROUP` in the token's `groups`) | Anyone else |
|---|---|---|---|
| See a workflow or a run | yes | yes | `404` |
| Delete, pause, resume, archive, cancel | yes | yes | `404` |
| Revise a workflow, run it now | yes | `403` | `404` |
| `/v1/admin/*` | `403` | yes | `403` |

A run always acts for its owner, whoever started it.

### Workflows and cards

A workflow is a graph of cards. Exactly one **Trigger** card starts it: `manual`, or `schedule` with a five-field `cron` and a `timezone`. Each card has input and output ports; a connection goes from a card's port (`out` unless named) to the next card's input.

Cards are examples of one model, `Card`; the catalog at `GET /v1/cards` is the full list. Some of them:

| Kind | What it does | Ports out |
|---|---|---|
| `http` | Calls a URL, an agent included; passes on `{status, body}`. A status of 400 or more fails it | `out` |
| `code` | Runs Python in the sandbox: reads `input`, sets `result` | `out` |
| `condition` | Compares a path of its input to a value | `true`, `false` |
| `notification` | Posts a message through notification-service: `channel`, `to`, `subject`, `body`, `format` | `out` |
| `group` | Cards folded into one; its `inputIds` receive the input, its `outputIds` give the result | `out` |
| `for_each` | Runs its cards once per item of a list, in order (at most 100) | `out` |
| `output` | Names a value as the run's result | none |

- Text fields take placeholders: `{{ input.path }}` reads this card's input, `{{ <card id>.path }}` an earlier card's output. An unknown placeholder stays as written.
- A card runs once every card before it has settled and at least one fed it through an active port. Several feeders arrive as `{card id: value}`.
- A failed card stops only what comes after it; the run then ends `FAILED`.
- Saving checks two things. A malformed card is refused (`422`). A card that is merely unfinished (an empty URL, a dangling port, no trigger) is saved, and listed in `problems` until it is fixed.

### Call an agent

An agent answers A2A's `SendMessage`, a JSON-RPC `POST`, so an HTTP card calls it:

| Field | Value |
|---|---|
| Method | `POST` |
| URL | `http://agent-<name>.apps.svc/a2a` in the homelab |
| Headers | `Content-Type: application/json` and `A2A-Version: 1.0` |
| Sign in | `service`: the call carries tasker-service's own access token, whose service account holds every `agent:*` role in the homelab. Only a host ending in `SIGNED_CALL_HOSTS` receives it |
| Timeout | up to 600 seconds: an agent that plans and delegates takes minutes |
| Body | the message below |

```json
{"jsonrpc": "2.0", "id": 1, "method": "SendMessage", "params": {"message": {
  "messageId": "tasker", "role": "ROLE_USER",
  "parts": [{"text": "Summarise these logs: {{ input.body }}"}],
  "metadata": {"<turn-options>/autoApprove": true, "<turn-options>/model": "<model>"}}}}
```

- With `Content-Type: application/json`, placeholders inside the body's strings are escaped, so a value with quotes or line breaks keeps the JSON valid. A body that is not JSON until it is filled in is filled in as text.
- `<turn-options>` is the turn-options extension's URI, and `<model>` one of its `models`, both listed in the agent's card at `GET /.well-known/agent-card.json`. Without a model the agent uses its default; without `autoApprove` it stops to ask before running a plan, which a workflow cannot answer.
- The answer is `{{ <card id>.body.result.task.artifacts.0.parts.0.text }}`. The task's state is `{{ <card id>.body.result.task.status.state }}`: a Condition card that checks it `equals` `TASK_STATE_COMPLETED` keeps a question or a failure (`{{ <card id>.body.result.task.status.message.parts.0.text }}`) from being sent on as the answer.

### Run statuses

```text
  QUEUED ──► RUNNING ──► SUCCEEDED
     │          │
     ├──────────┼──────► FAILED
     │          │
     └──────────┴──────► CANCELLED
```

| Status | Meaning |
|---|---|
| `QUEUED` | Waiting for a run worker |
| `RUNNING` | A worker holds its lease and walks its cards |
| `SUCCEEDED` | Every card settled without failing; `output` holds the Output cards' values |
| `FAILED` | A card failed, the run passed its timeout, or its worker vanished; `error` says why |
| `CANCELLED` | Cancelled by its owner or an admin, or by deleting or archiving its workflow |

Steps report `RUNNING`, `SUCCEEDED`, `FAILED`, `SKIPPED` or `CANCELLED`. A run is never run twice: a run whose worker stops renewing its lease is failed, not retried.

### Notification events

A Notification card writes one CloudEvents JSON event to `notifications`, through the outbox:

| Field | Value |
|---|---|
| `type` | `notification.requested` |
| `id`, `subject`, key | The notification id: the same for the same run and card path, so a replay is recognised |
| `data` | `channel`, `to`, `subject`, `body`, `format`, `owner`, `correlation` (`run_id`, `card_path`, `workflow_id`) |

The channels a card offers come from `NOTIFICATION_CHANNELS`; notification-service decides how each one is delivered.

### Configure it

Configuration is pycraftcore YAML in `config/` with values from the environment (`.env` locally, the Helm values in the cluster).

| Variable | What it sets |
|---|---|
| `APP_ENV` | The folder of `config/` to read: `debug` locally, `deploy` in the homelab, where the image copies `config/debug` to `config/deploy` |
| `OIDC_ISSUER`, `OIDC_JWKS_URL`, `OIDC_AUDIENCE`, `APP_REQUIRED_ROLE` | Who signs the tokens, the audience they must carry (default `homelab-api`) and the realm role a caller needs (empty: none) |
| `OIDC_TOKEN_URL`, `OIDC_CLIENT_ID`, `OIDC_CLIENT_SECRET` | The service account that signs HTTP cards with `Sign in: service`; the homelab gives it from the Secret `tasker-service-oidc` |
| `SIGNED_CALL_HOSTS` | The host endings a signed call may go to (default `.svc,.svc.cluster.local`) |
| `APP_ROOT_PATH` | The path prefix in front of the app, `/api/tasker` in the homelab |
| `DATABASE_HOST`, `DATABASE_PORT`, `DATABASE_NAME`, `DATABASE_USER`, `DATABASE_PASSWORD`, `DATABASE_URL` | The database holding the `tasker` tables; the homelab gives them from the Secret `tasker-service-postgres` |
| `KAFKA_SERVERS`, `NOTIFICATIONS_TOPIC` | The broker and the topic notification events go to |
| `KAFKA_AUTH`, `KAFKA_MECHANISM`, `KAFKA_USERNAME`, `KAFKA_PASSWORD` | `none` or `basic`, and the SASL mechanism and account; the homelab uses `basic` with SCRAM-SHA-512 from the Secret `tasker-service-kafka` |
| `ADMIN_GROUP` | The Keycloak group that makes a user an admin (default `homelab-admins`) |
| `RUN_WORKERS` | How many runs one replica walks at a time (default 4) |
| `RUN_TIMEOUT_SECONDS` | How long a run may take (default 1800) |
| `RUN_LEASE_SECONDS` | How long a worker's claim on a run lasts without renewal (default 30) |
| `RUN_RETENTION_DAYS` | How long finished runs and their steps are kept (default 30) |
| `SCHEDULE_TICK_SECONDS` | How often due schedules are checked (default 30) |
| `RELAY_BATCH_SIZE`, `RELAY_INTERVAL`, `RELAY_MAX_ATTEMPTS`, `OUTBOX_RETENTION_DAYS` | The outbox relay's batch, idle wait and attempts per event, and how long published rows are kept |
| `SANDBOX_URL` | Where the code sandbox listens (default `http://127.0.0.1:8090`) |
| `SANDBOX_CODE_TIMEOUT`, `SANDBOX_MAX_MEMORY_MB`, `SANDBOX_MAX_CONCURRENCY` | The sandbox's own ceiling per run, memory per run and runs at a time |
| `NOTIFICATION_CHANNELS` | The channels Notification cards offer (default `slack,email`) |
| `WEB_BASE_PATH`, `WEB_DOCS` | A path prefix for every route, and whether `/docs` serves the OpenAPI page |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | The OpenTelemetry collector; empty sends nothing |

In the cluster the pod has two containers from the same image: the service on `8003`, and the sandbox on `127.0.0.1:8090` with no secrets, a read-only root file system and its own memory limit.

---

## Working on tasker-service

### Layout

```text
src/
  tasker_service/
    domain/
      model/card/        Card (Base) and one module per kind (TriggerCard, HttpCallCard, …),
                         CardSpec (the catalog entry), CardSettings, CardScope, CardWork,
                         CardGraph, CardBody, Connection, CardPath
      model/workflow/    Workflow (states and revisions), WorkflowSchedule, WorkflowSummary
      model/run/         Run (statuses and transitions), RunStep, RunDetail, RunSummary
      model/favorite/    FavoriteCard
      model/access/      Requester
      service/           CardCatalog (kinds ► specs and cards), WorkflowRules (problems),
                         RunPlanner (the next wave), AccessPolicy
      constant/          card and workflow limits
      exception/         one module per exception
    application/
      port/inbound/      one Protocol per use case
      port/outbound/     repositories, ScheduleBook, HttpCaller, CodeSandbox,
                         NotificationOutbox, Clock, Sleeper
      service/           CardGraphRunner, CardActionPerformer, WorkflowKeeper, RunCanceller,
                         WorkflowAccess, ExecutionSettings
      use_case/          one class per use case
    adapter/
      inbound/worker/    RunWorker (drains the queue)
      outbound/          postgres (repositories, row mappers), http (httpx), code (remote
                         sandbox), notification (outbox), clock
  bootstrap/
    application/         tasker_application.py, sandbox_application.py, fastapi/ (routers, schemas)
    configuration/       ProcessSettings, ServerParameters, SandboxSettings
    di/                  BaseDI, StorageDI, MessagingDI, TaskerDI
    container/           TaskerContainer: the use cases, boot() and stop()
config/                  root.yml and debug/ (connector, operation, server)
migrations/              SQL files, run in order by pycraftcore-migrate
devops/docker/Dockerfile the image, for the service and the sandbox
devops/helm/values.yml   the app's values for the app chart: port, env, migrations, the sandbox sidecar
```

Generic pieces come from pycraftcore: `dag` (graph order), `templating` (placeholders), `scheduling` (cron, `PeriodicJob`), `work_queue` (`PostgresWorkQueue`), `outbox`, `runtime` (the sandbox server and its remote client).

### How a run moves

```text
POST …/runs ─────────┐
ScheduleBook.fire ───┴─► runs row QUEUED
                               │
        RunWorker ─► PostgresWorkQueue.claim (SKIP LOCKED, lease) ─► RUNNING
                               │
                        ExecuteRun races three things:
                          walk:    CardGraphRunner ─► RunPlanner wave ─► cards at once
                          watch:   cancel requested? (1 s) · renew the lease (10 s)
                          timeout: RUN_TIMEOUT_SECONDS
                               │
                        settle ─► SUCCEEDED / FAILED / CANCELLED
```

1. A manual run, a draft run or a due schedule writes a `QUEUED` run with a snapshot of the cards. A schedule moves `next_run_at` and inserts the run in one transaction, only if nobody moved it first.
2. A run worker claims the oldest queued run and takes a lease on it.
3. `CardGraphRunner` asks `RunPlanner` for the next wave, runs its cards at once, records each step, and goes on until nothing is left. Groups and loops run their own graphs with a longer card path.
4. The watcher stops the walk when the run is cancelled or the lease is lost; the timeout stops it too.
5. `ReapLostRuns` fails runs whose lease expired; `PurgeOldRuns` removes old ones.

Background work started by `TaskerContainer.boot()`: the outbox relay, the schedule ticker, `RUN_WORKERS` run workers, the lease reaper and two retention jobs.

### Add a card kind

1. Add the kind to `CardKind` and write its module in `domain/model/card/`: a `Card` subclass with its `spec()`, `from_settings()`, `settings()`, `problems()` and `work()`.
2. If it needs the outside world, add a `Work` type, an outbound port and its adapter, and let `CardActionPerformer` dispatch it.
3. Register it in `CARD_KINDS` (`bootstrap/di/tasker_di.py`) and in `tests/cards.py`. The UI picks it up from `GET /v1/cards`.

### Add a REST route

1. Write the use case in `application/use_case/` and its port in `application/port/inbound/`.
2. Expose it from `TaskerContainer` as a `cached_property` typed as its port.
3. Add the route to its router in `bootstrap/application/fastapi/router/`, its schema in `fastapi/schema/`, and wire the router in `fastapi_api.py`.
4. Map any new domain exception in `fastapi/exception_handlers.py`.

### Tests and checks

```bash
make check
```

`make check` runs `uv run ruff format --check .`, `uv run ruff check .`, `uv run lint-imports .importlinter`, `uv run ty check` and `uv run pytest --disable-warnings`.

The tests need no PostgreSQL, Kafka or sandbox: the domain is tested directly, the use cases against in-memory ports (`tests/fakes.py`), the adapters against a recording repository and `httpx.MockTransport`, the routes through `httpx.ASGITransport`. The import rules between layers are import-linter contracts in `.importlinter`, at the project's root, run by `make imports` (`uv run lint-imports .importlinter`), pre-commit and CI: adapter, application and domain in that order; a domain and an application free of frameworks, using only pycraftcore's `dag`, `templating`, `scheduling` and, in the application, `work_queue`; web frameworks only in `bootstrap/application/`. A new rule is one more `[importlinter:contract:<id>]` section in that file.

### Release

1. Bump `version` in `pyproject.toml`, then `uv lock`.
2. Merge develop into main, then tag main:

   ```bash
   git fetch origin && git tag vX.Y.Z origin/main && git push origin vX.Y.Z
   ```

3. CI builds, scans and signs the image and the chart on GHCR, then starts homelab-infra's promote workflow, which deploys the version.

A `vX.Y.Z-snapshot.N` tag on develop publishes a snapshot without deploying it. pycraftcore comes from PyPI: a change there is released first, then `uv lock --upgrade-package pycraftcore` here.
