# Deployment

Nexus is deployed as one Docker Compose stack on a single Linux server:

```
Internet ──443──▶ Caddy (HTTPS) ──▶ frontend (Next.js) ──▶ backend (FastAPI) ──▶ PostgreSQL
```

Caddy obtains and renews a TLS certificate automatically. Only ports 80 and 443 are published; the
API and the database are reachable only inside the Docker network. One API instance is the intended
shape, because agent runs execute inside the API process and the rate limiter is in memory (see
[Current limitations](../README.md#current-limitations)).

> No public instance is deployed from this repository. The steps below are what is needed to run
> one.

## What you need

| Item | Notes |
| --- | --- |
| A Linux server | 2 vCPU / 2 GB RAM is enough for a small team; Docker Engine with Compose v2.24+ |
| A domain name | An `A` (and optionally `AAAA`) record pointing at the server |
| Open ports | 80 and 443 (TCP), 443 (UDP) for HTTP/3 |
| OpenAI API key | Only to run agents on a language model; otherwise the offline planner runs |
| A team webhook | A public HTTPS URL that accepts `{"text": …}`, such as a Slack incoming webhook |

## Steps

1. **Get the code on the server.**

   ```bash
   git clone https://github.com/mshoaib14/nexus-ai-agent-platform.git
   cd nexus-ai-agent-platform
   ```

2. **Create `.env`.** Start from `.env.example`, delete the lines you do not set so their defaults
   apply, and set at least:

   ```bash
   APP_DOMAIN=nexus.example.com
   POSTGRES_PASSWORD=<long random password>
   JWT_SECRET=<python -c "import secrets; print(secrets.token_urlsafe(48))">
   AI_PROVIDER=openai
   OPENAI_API_KEY=<your key>
   ```

   Keep the file readable only by the deploy user (`chmod 600 .env`).

3. **Start the stack.**

   ```bash
   docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build --wait
   ```

   The backend applies database migrations on start. The production override sets
   `ENVIRONMENT=production`, which makes the API refuse weak secrets, wildcard CORS and webhooks to
   private addresses. The development webhook sink is not started.

4. **Check it.**

   ```bash
   docker compose -f docker-compose.yml -f docker-compose.prod.yml ps
   curl -I https://nexus.example.com/login
   ```

   Then create an account in the browser and set the team webhook under **Settings**.

## Updating

```bash
git pull
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build --wait
```

Migrations run automatically. To run them as a separate step instead, set `RUN_MIGRATIONS=false`
for the backend and run `docker compose … run --rm backend alembic upgrade head` before restarting.
Runs that are in progress during a restart are marked failed and can be started again.

## Backups

All state is in the `pgdata` volume. A nightly dump is a good minimum:

```bash
docker compose exec -T db pg_dump -U nexus -Fc nexus > nexus-$(date +%F).dump
```

Restore with `pg_restore --clean -d nexus` inside the `db` container.

## Logs

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml logs -f backend
```

In production the API writes JSON log lines with a request ID that is also returned in the
`X-Request-ID` response header.

## Other platforms

The Dockerfiles work on any container platform (Render, Fly.io, Railway, AWS ECS and similar):

- Use a managed PostgreSQL 15+ database and set `DATABASE_URL`.
- Run a single backend instance.
- Set `API_BASE_URL` on the frontend to the backend's private URL, and `SESSION_COOKIE_SECURE=true`.
- Set `TRUST_PROXY_HEADERS=true` only when the backend is reachable solely through your own proxy
  or the frontend.
