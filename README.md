# DataPulse Analytics Ingestion Stack

![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat&logo=docker&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat&logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=flat&logo=postgresql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-DC382D?style=flat&logo=redis&logoColor=white)
![Nginx](https://img.shields.io/badge/Nginx-009639?style=flat&logo=nginx&logoColor=white)
[![CI](https://github.com/umair935/datapulse-docker/actions/workflows/ci.yml/badge.svg)](https://github.com/umair935/datapulse-docker/actions/workflows/ci.yml)

A containerized multi-tier web analytics ingestion service, started with one command.

## Architecture

| Service  | Image                | Network(s)        | Exposed to host |
|----------|----------------------|-------------------|-----------------|
| nginx    | nginx:1.27-alpine    | frontend          | 8080            |
| api      | built (python slim)  | frontend, backend | no              |
| worker   | built (python slim)  | backend           | no              |
| postgres | postgres:16-alpine   | backend           | no              |
| redis    | redis:7-alpine       | backend           | no              |

`backend` is an `internal` network: it has no route to the outside world.

## Quick start

```bash
cp .env.example .env
mkdir -p secrets
openssl rand -base64 24 | tr -d '\n' > secrets/postgres_password.txt
chmod 644 secrets/postgres_password.txt   # containers run as non-root, so the file must be readable
docker compose up -d --build
```

Then:

```bash
curl -X POST localhost:8080/events -H "Content-Type: application/json" \
     -d '{"site":"shop.com","page":"/home"}'
curl localhost:8080/stats
```

## Hardening

| Concern                        | Approach |
|--------------------------------|----------|
| Crashes on startup             | Healthchecks on postgres, redis and api; `depends_on: condition: service_healthy`; `restart: unless-stopped`; worker retries the DB connection |
| Images over 1.2 GB             | `python:3.12-slim` base, multi-stage builds, `--no-cache-dir`, `.dockerignore`. API ~214 MB, worker ~192 MB |
| Secrets in plaintext           | No passwords in code, compose file or images. The DB password is a Docker secret mounted at `/run/secrets/postgres_password`; `.env` and `secrets/` are git-ignored |
| Database open to host network  | No `ports:` on postgres/redis/api; `backend` network is `internal: true`; only nginx is published |
| Runs as root                   | api and worker run as non-root `appuser` (uid 1000) |

## Project layout

```
api/            FastAPI service: POST /events queues to Redis, GET /stats reads Postgres
worker/         consumes the Redis queue and writes events to Postgres
db/init.sql     events table, applied on first start
nginx/          reverse proxy, the only service published to the host
docker-compose.yml
```

Malformed events are moved to an `events:dead` list in Redis instead of crashing the worker, and the worker reconnects and re-queues the event if the database connection drops.

## Useful commands

```bash
docker compose ps                 # status + health
docker compose logs -f worker     # follow worker logs
docker compose down               # stop (data is kept in the pgdata volume)
docker compose down -v            # stop AND delete the database volume
```

## Notes

- The DB password is only applied when the `pgdata` volume is first created. To change it, run `docker compose down -v`, update `secrets/postgres_password.txt`, then start again (this wipes the data).
- Port 8080 is used instead of 80 to avoid conflicts on developer machines.
