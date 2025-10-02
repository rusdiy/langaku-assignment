# Daily Aggregator API

This project implements the "Daily Aggregator" assignment: ingest learning records, enforce idempotent writes, aggregate results, and expose summaries with simple moving averages.

## Table of Contents
- [Daily Aggregator API](#daily-aggregator-api)
  - [Table of Contents](#table-of-contents)
  - [Requirements](#requirements)
  - [Quick Start](#quick-start)
  - [Configuration](#configuration)
  - [API Overview](#api-overview)
    - [`GET /api/v1/users/me/`](#get-apiv1usersme)
    - [`POST /api/v1/records/`](#post-apiv1records)
    - [`GET /api/v1/users/{id}/summary/`](#get-apiv1usersidsummary)
  - [Testing](#testing)
  - [Future Improvements](#future-improvements)

## Requirements
- Python 3.10+ (3.12 used during development)
- PostgreSQL 15 (Dockerized) or SQLite fallback
- uv (https://github.com/astral-sh/uv)
- Docker / Docker Compose (optional but recommended)

## Quick Start
1. Copy `.env.example` to `.env` and adjust credentials if needed.
2. Build and launch the stack:
   ```bash
   docker compose up --build
   ```
3. The API will be available at `http://localhost:8000`. Automatic migrations run before the server starts.
4. Seed the database with mock users:
   ```bash
   curl -X POST http://localhost:8000/init_data/
   ```

## Configuration
Key environment variables:
- `POSTGRES_HOST`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_PORT` – only required when targeting PostgreSQL.
- `DJANGO_ALLOWED_HOSTS` – comma-separated allowed hosts (set in Docker Compose).

## API Overview
### `GET /api/v1/users/me/`
Bootstrap endpoint to confirm the mock authentication header, retrieve the numeric user id, and obtain a CSRF cookie for subsequent POSTs.

Headers:
- `X-User-NAME`: required; the middleware uses this value to log in the matching user.

Example:
```bash
curl -i -c cookies.txt \ 
  -H "X-User-NAME: testuser1" \ 
  http://localhost:8000/api/v1/users/me/
```

### `POST /api/v1/records/`
Create a learning record for the authenticated (mocked) user.

Headers:
- `X-User-NAME`: required; middleware uses this to authenticate the request.
- `X-CSRFToken`: required when Django’s CSRF protection is enabled.

Body fields:
- `word_count` (int, required)
- `study_minutes` (int, required)
- `idempotency_key` (string, required)
- `source` (string, optional, default "default")
- `recorded_at` (ISO-8601 datetime, optional; falls back to server time)

Behavior:
- Idempotency enforced per `(user, source, idempotency_key)`; duplicates return `200 OK` with header `X-Idempotent-Replay: true`.
- Validations reject negative counts or missing keys.

### `GET /api/v1/users/{id}/summary/`
Return aggregated study buckets for the requested user.

Headers:
- `X-User-NAME`: must match the `{id}` or request is rejected (`403`).

Query parameters:
- `from` / `to` (ISO-8601 datetimes, required)
- `granularity` (`hour`, `day`, or `month`)
- `sma_window` (int, optional, default 3, max 168)

Response fields per bucket:
- `bucket_start`, `bucket_end` (UTC datetimes)
- `word_count`, `study_minutes`, `submissions`
- `word_count_sma`, `study_minutes_sma` (null until enough buckets collected)

## Testing
```bash
DJANGO_SETTINGS_MODULE=assignment.settings .venv/bin/pytest
```

Within Docker: 
```bash
docker compose run --rm web pytest
```

## Future Improvements
1. Add pagination / filtering for `GET /records` once listing is implemented.
2. Support configurable SMA window per metric (word count vs study minutes).
3. Introduce caching / materialized views for high-traffic summary queries.
