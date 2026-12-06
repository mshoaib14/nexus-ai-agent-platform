# Nexus

**AI operations agents for support teams, with people in charge of sensitive actions.**

Nexus runs AI agents that work through customer complaints: they classify each one, check for an
existing issue, log new issues, plan follow-ups for the team and ask for approval before alerting
the team channel. Every decision, tool call and approval is stored, so you can see exactly what an
agent did and why.

It is not a chatbot. An agent can only act through the tools you allow, every tool performs a real
operation on your workspace's records, and protected actions wait for an owner or admin to decide.

[![CI](https://github.com/mshoaib14/nexus-ai-agent-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/mshoaib14/nexus-ai-agent-platform/actions/workflows/ci.yml)
![Python 3.13](https://img.shields.io/badge/python-3.13-blue)
![Next.js 16](https://img.shields.io/badge/next.js-16-black)
![License: MIT](https://img.shields.io/badge/license-MIT-green)

> **Status.** A complete, tested MVP that runs locally with Docker Compose. No public instance is
> deployed. Without an OpenAI key, agents run an offline rule-based planner that is clearly
> labelled in the app; the tools, approvals and records are real either way.

## Screenshots

All screenshots come from a real run of the end-to-end flow against the Docker stack
(`frontend/e2e/screenshots.spec.ts`). The customers in them are fictional.

| A run waiting for approval | The finished run |
| --- | --- |
| ![Task waiting for approval](docs/screenshots/task-awaiting-approval.png) | ![Completed task](docs/screenshots/task-completed.png) |

| Dashboard | Approvals |
| --- | --- |
| ![Dashboard](docs/screenshots/dashboard.png) | ![Approvals](docs/screenshots/approvals.png) |

| Issues | Follow-ups | Agent configuration |
| --- | --- | --- |
| ![Issues](docs/screenshots/issues.png) | ![Follow-ups](docs/screenshots/follow-ups.png) | ![Agent form](docs/screenshots/agent-form.png) |

| Tablet | Mobile |
| --- | --- |
| ![Dashboard on a tablet](docs/screenshots/dashboard-tablet.png) | ![Approvals on a phone](docs/screenshots/approvals-mobile.png) |

## The problem

Support teams spend a lot of time on repetitive triage: reading each complaint, deciding how urgent
it is, checking whether it is already known, writing it down and making sure someone follows up. AI
can do much of this, but teams need to trust it. They need to see what it did, limit what it may
do, and keep the final say on anything that reaches people outside the tool.

## Features

- **Agents with explicit permissions.** Each agent has instructions and a list of allowed tools.
  Calls to any other tool are refused and recorded as failed steps.
- **Real tools.** `search_issues`, `log_issue` and `create_follow_up` read and write the workspace's
  records. `notify_team` posts a Slack-compatible message to the workspace's webhook.
- **Human approval.** `notify_team` is protected: the run pauses, an approval request appears, and
  only an owner or admin can approve or reject it. Approved calls run; rejected ones are reported
  back to the agent with the reviewer's comment, and the run continues.
- **Full execution history.** Every agent message and tool call is stored with its arguments,
  result or error, duration and approval. The task page shows it as a live timeline.
- **Results people act on.** Logged issues can be filtered by status and urgency, and resolved or
  reopened. Follow-ups are ordered by due date and marked done.
- **Dashboard.** Real counts: task outcomes over 30 days, approvals waiting, open issues by
  urgency, open and overdue follow-ups, active agents and recent tasks.
- **Workspaces and roles.** Every record belongs to a workspace. Owners and admins manage agents,
  members and the team webhook, and decide on approvals; members run tasks.
- **Two agent runtimes.** OpenAI function calling, or an offline rule-based triage planner that
  needs no key and labels everything it writes.

## Architecture

```mermaid
flowchart LR
    Browser -->|"pages, /api/*"| Next["Next.js app<br/>(BFF, httpOnly session cookie)"]
    Next -->|"Bearer JWT"| API["FastAPI<br/>routes → services → repositories"]
    API --> DB[("PostgreSQL 17")]
    API -->|"background task"| Runner["Agent runner"]
    Runner --> Provider{"Provider"}
    Provider -->|"function calling"| OpenAI["OpenAI API"]
    Provider -->|"no key"| Planner["Offline triage planner"]
    Runner --> Tools["Tool registry"]
    Tools --> DB
    Tools -->|"approved only"| Webhook["Team webhook<br/>(Slack-compatible)"]
```

- **Frontend.** Next.js 16 (App Router, React 19, Tailwind CSS 4). The browser never sees the
  access token: login stores it in an httpOnly cookie and `/api/backend/*` forwards calls to the API
  with it. State-changing requests must come from the app's own origin.
- **Backend.** FastAPI with a layered structure: thin routes, services for business rules,
  repositories for all database access, and an `agents` package for the runtime.
- **Agent runs.** Submitting a task stores it as `queued` and returns `202`. A background task
  claims it atomically (`UPDATE … WHERE status = 'queued'`), so a task never runs twice.

### How a run works

```mermaid
sequenceDiagram
    participant U as User
    participant API
    participant R as Agent runner
    participant P as Provider
    participant T as Tools
    U->>API: POST /tasks (agent, input)
    API-->>U: 202 queued
    API->>R: run in background
    loop until a final answer, a pause or the step limit
        R->>P: transcript rebuilt from stored steps + allowed tools
        P-->>R: message and tool calls
        R->>T: run each allowed call (in a savepoint)
        T-->>R: result or error, stored as a step
    end
    Note over R: notify_team → step waits, approval created, task awaiting_approval
    U->>API: POST /approvals/{id}/decision
    API->>R: resume: run approved call, or record the rejection
```

The conversation sent to the provider is rebuilt from the stored steps each turn, so a run can
stop for an approval and resume later, in another process, from the database alone. Tool arguments
are validated with Pydantic before anything runs. Invalid arguments, unknown tools and tool errors
become failed steps whose error the agent sees, so it can correct itself. A run fails cleanly if the
provider errors or the step limit (`MAX_AGENT_STEPS`, default 25) is reached.

### The offline planner

With `AI_PROVIDER=offline` (the default), a deterministic planner stands in for the language model.
It splits the input into complaints by blank lines (or bullets), reads `From:` / `Customer:` lines
as the customer name, and classifies category and urgency with keyword rules. For each complaint it
searches for an open issue from the same customer, logs a new issue if there is none, creates a
follow-up for high (due tomorrow) and critical (due today) complaints, and asks to alert the team
about critical ones. Its summaries start with `[Offline triage planner: rule-based, no language
model]`, and the app shows an "Offline mode" notice.

## Technology stack

| Layer | Choice |
| --- | --- |
| Frontend | Next.js 16, React 19, TypeScript, Tailwind CSS 4, zod |
| Backend | Python 3.13, FastAPI, SQLAlchemy 2, Pydantic 2, Alembic, psycopg 3 |
| Agents | OpenAI SDK (function calling), offline rule-based planner |
| Database | PostgreSQL 17 |
| Auth | Argon2 password hashing, JWT access tokens in an httpOnly cookie |
| Quality | pytest, Vitest + Testing Library, Playwright, Ruff, mypy (strict), ESLint, Prettier |
| Delivery | Docker, Docker Compose, Caddy, GitHub Actions |

## Project structure

```text
backend/
  app/
    api/v1/endpoints/   HTTP routes (no business logic)
    agents/
      orchestration/    the run loop and transcript rebuilding
      providers/        OpenAI provider, offline planner and its keyword rules
      tools/            tool base class, registry and the four support tools
      prompts.py        system prompt and task message
    core/               settings, errors, security, logging, rate limiting
    db/                 engine, session, declarative base
    models/             SQLAlchemy models
    repositories/       all database queries
    schemas/            request and response models
    services/           business rules (tasks, approvals, workspaces, webhooks, …)
    workers/            background task entry points
    middleware/         request ID and request logging
  migrations/           Alembic migrations
  tests/                pytest suite
frontend/
  src/
    app/                routes (thin pages) and the BFF route handlers
    features/           agents, tasks, approvals, support, dashboard, workspaces, auth
                        (components, services, schemas and types per feature)
    components/         shared UI and layout
    hooks/ lib/         data loading, polling, form submission, the typed API client
  e2e/                  Playwright end-to-end tests
webhook-sink/           development stand-in for a team chat webhook
deploy/                 Caddy configuration for production
```

## Database design

```mermaid
erDiagram
    users ||--o{ workspace_members : "belongs to"
    workspaces ||--o{ workspace_members : has
    workspaces ||--o{ agents : has
    workspaces ||--o{ tasks : has
    agents ||--o{ tasks : runs
    tasks ||--o{ execution_steps : records
    tasks ||--o{ approval_requests : raises
    execution_steps ||--o| approval_requests : "waits on"
    tasks ||--o{ support_issues : creates
    tasks ||--o{ follow_ups : creates
    support_issues ||--o{ follow_ups : "followed up by"
```

- Tasks reference their agent with a composite foreign key `(agent_id, workspace_id)`, and approval
  requests reference their task the same way, so a record can never point across workspaces.
- Statuses and enums are enforced with check constraints; agent names are unique per workspace.
- `execution_steps` keeps a sequential `position` per task and stores tool arguments and results as
  JSONB.

## API

Interactive documentation is served at `http://localhost:8000/docs`. Errors share one shape:
`{"error": {"code", "message", "details"}}`, and every response carries an `X-Request-ID` header.

| Method | Path | Who |
| --- | --- | --- |
| `POST` | `/api/v1/auth/register`, `/api/v1/auth/login` | anyone (rate limited) |
| `GET` | `/api/v1/auth/me` | signed in |
| `GET` | `/api/v1/system/info` | signed in |
| `GET`, `POST` | `/api/v1/workspaces` | signed in |
| `GET`, `PATCH` | `/api/v1/workspaces/{id}` | member; `PATCH` owner/admin |
| `GET`, `POST` | `/api/v1/workspaces/{id}/members` | member; `POST` owner/admin |
| `DELETE` | `/api/v1/workspaces/{id}/members/{member_id}` | owner/admin |
| `GET` | `/api/v1/workspaces/{id}/tools` | member |
| `GET`, `POST` | `/api/v1/workspaces/{id}/agents` | member; `POST` owner/admin |
| `GET`, `PATCH` | `/api/v1/workspaces/{id}/agents/{agent_id}` | member; `PATCH` owner/admin |
| `GET`, `POST` | `/api/v1/workspaces/{id}/tasks` | member (`POST` returns `202`) |
| `GET` | `/api/v1/workspaces/{id}/tasks/{task_id}` | member |
| `POST` | `/api/v1/workspaces/{id}/tasks/{task_id}/cancel` | creator or owner/admin |
| `POST` | `/api/v1/workspaces/{id}/tasks/{task_id}/rerun` | member |
| `GET` | `/api/v1/workspaces/{id}/approvals` | member |
| `POST` | `/api/v1/workspaces/{id}/approvals/{approval_id}/decision` | owner/admin |
| `GET` | `/api/v1/workspaces/{id}/issues`, `/issues/{issue_id}` | member |
| `PATCH` | `/api/v1/workspaces/{id}/issues/{issue_id}` | member |
| `GET` | `/api/v1/workspaces/{id}/follow-ups` | member |
| `PATCH` | `/api/v1/workspaces/{id}/follow-ups/{follow_up_id}` | member |
| `GET` | `/api/v1/workspaces/{id}/dashboard` | member |
| `GET` | `/health`, `/ready` | anyone |

Requests to a workspace you do not belong to return `404`, so workspace IDs cannot be probed.

## Quick start with Docker

Requirements: Docker with Compose v2.24 or newer.

```bash
git clone https://github.com/mshoaib14/nexus-ai-agent-platform.git
cd nexus-ai-agent-platform
docker compose up -d --build --wait
```

Then open <http://localhost:3000> and:

1. Create an account. You become the owner of a new workspace.
2. In **Settings → Team channel**, set the webhook to `http://webhook-sink:8080/hooks/team`. This
   is the bundled development sink; approved alerts appear at <http://localhost:8080>.
3. In **Agents**, create an agent. "Start from the support triage template" fills in instructions;
   tick all four tools.
4. In **Tasks → New task**, paste a few complaints separated by blank lines, for example
   `From: <name>` followed by the message, and start the task.
5. Watch the steps appear, approve or reject the team alert, then look at **Issues**,
   **Follow-ups** and the **Dashboard**.

To use a language model instead of the offline planner, create a `.env` file with
`AI_PROVIDER=openai` and `OPENAI_API_KEY=…` and run `docker compose up -d` again.

## Local development

```bash
# Database
docker compose up -d db

# Backend (http://localhost:8000)
cd backend
uv sync
uv run alembic upgrade head
ALLOW_PRIVATE_WEBHOOK_HOSTS=true uv run uvicorn app.main:app --reload

# Frontend (http://localhost:3000)
cd frontend
npm install
npm run dev
```

## Configuration

All settings are environment variables; `.env.example` lists every name. The most important:

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | local Postgres on port 5434 | SQLAlchemy URL (`postgresql+psycopg://…`) |
| `JWT_SECRET` | development value | Required, 32+ characters, in production |
| `AI_PROVIDER` | `offline` | `offline` or `openai` |
| `OPENAI_API_KEY`, `OPENAI_MODEL` | none, `gpt-4o-mini` | Needed for `openai` |
| `OPENAI_BASE_URL` | OpenAI | Any OpenAI-compatible endpoint |
| `MAX_AGENT_STEPS` | `25` | Agent turns per run (2–50) |
| `MAX_TASK_INPUT_CHARS` | `20000` | Longest task input |
| `ALLOW_PRIVATE_WEBHOOK_HOSTS` | `false` | Allow webhooks to private addresses (dev only; refused in production) |
| `RATE_LIMIT_AUTH_PER_MINUTE` | `10` | Login and registration attempts per IP |
| `RATE_LIMIT_TASKS_PER_MINUTE` | `20` | Task submissions per user |
| `CORS_ORIGINS` | `http://localhost:3000` | Comma-separated |
| `API_BASE_URL` | `http://localhost:8000` | Where the Next.js server reaches the API |
| `SESSION_COOKIE_SECURE` | `false` | Set `true` behind HTTPS |

## Testing

```bash
# Backend: needs the database from `docker compose up -d db`; uses a separate nexus_test database
cd backend
uv run ruff check . && uv run ruff format --check . && uv run mypy
uv run pytest

# Frontend
cd frontend
npm run lint && npm run format:check && npm run typecheck && npm test

# End-to-end: against the running Docker stack
RATE_LIMIT_AUTH_PER_MINUTE=1000 docker compose up -d --build --wait
cd frontend && npx playwright install chromium && npx playwright test
```

What the suites cover, as of the latest run:

- **Backend, 76 passed and 1 skipped.** Auth, workspaces, roles and isolation; tool validation and
  real database writes; webhook delivery to a real local HTTP server, including failures and the
  SSRF guard; the run loop with a scripted provider (invalid arguments, unknown tools, bad JSON,
  provider errors, empty answers, the step limit, mixed safe and protected calls, resume after
  approval); the offline planner; the OpenAI provider against a local fake chat-completions server;
  issues, follow-ups and the dashboard. The skipped test calls the real OpenAI API and only runs
  when `OPENAI_API_KEY` is set; it was not run for this release because no key was available.
- **Frontend, 25 Vitest tests.** Schemas and validation, formatting, the API client's query
  building, safe redirects, the approval form, the step timeline and the new-task form.
- **End-to-end, 2 Playwright tests** on the Docker stack: sign up, sign out and in, create and
  configure an agent, set the webhook, submit a task, follow the steps, approve (and check the
  webhook received the alert), run again and reject from the approvals page, resolve issues,
  complete follow-ups, check the task history and dashboard; and a second test showing that members
  can run tasks but only owners and admins can decide on approvals.

CI runs all three on every push and pull request.

## Deployment

[docs/deployment.md](docs/deployment.md) describes running Nexus on a single server with
`docker-compose.prod.yml`, which adds Caddy for HTTPS, hides the API and database, enforces
production settings and leaves out the development webhook sink.

## Security

- Passwords are hashed with Argon2; login takes the same time whether or not the e-mail exists.
- The access token lives in an httpOnly, SameSite=Lax cookie; the BFF rejects cross-origin
  state-changing requests.
- Every query is scoped to the caller's workspace, and composite foreign keys keep records from
  crossing workspaces.
- Agents can only call tools on their allow list; tool arguments are validated before use.
- Task input is treated as data in the system prompt, and protected actions always need a person.
- Team webhooks must be HTTPS to public addresses in production; redirects are not followed.
- Provider and tool errors shown to users never include upstream response bodies.

## Current limitations

- **One API process.** Runs are FastAPI background tasks inside the API process, and the rate
  limiter is in memory. Run a single backend instance. If the API restarts mid-run, those tasks are
  marked failed on startup and can be started again with "Run again".
- **Offline planner reach.** It makes one tool call per step, so with the default 25-step limit
  one task handles about six critical complaints; raise `MAX_AGENT_STEPS` (up to 50) for larger
  inboxes. Its keyword rules are simple and English-only.
- **Repeated runs.** Running the same input again reuses existing open issues from the same
  customer, but creates new follow-ups, because each run plans its own replies.
- **Dates.** Due dates and "overdue" use the database server's calendar day (UTC in the Docker
  setup), not each user's time zone.
- **Webhooks.** Only Slack-compatible JSON (`{"text": …}`) is sent. The address check happens
  before each request; DNS rebinding between the check and the request is not prevented.
- **Accounts.** No e-mail verification, password reset or invitations by e-mail; members are added
  by the e-mail of an existing account.

## Roadmap

- A job queue (for example a Postgres-backed queue) so runs survive restarts and scale out.
- More tools: e-mail drafts for customer replies, ticketing-system integrations.
- Per-tool approval policies and approval by e-mail or chat.
- Time-zone aware due dates.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE) © 2026 Muhammad Shoaib
