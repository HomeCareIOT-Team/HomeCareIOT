# Raaey backend

The server that connects the caregiver app, Mom's app and the Raspberry Pi.
Built with FastAPI and PostgreSQL.

So far this is the base (settings, logs, error handling, health checks), the
[database](DATABASE.md), [sign-in and linking](SIGN_IN.md), and
[alerts with live updates](ALERTS.md). The apps connect to it as described
in [the app's README](../app/README.md).

## Run it

You need [Docker Desktop](https://www.docker.com/products/docker-desktop/),
on Windows, Mac or Linux.

1. Copy `.env.example` to `.env`.
2. In `.env`, replace `change-me` with your own password, in both places. Use
   letters and digits only.
3. Make a `SECRET_KEY` with the command shown in `.env`, and paste it there.
4. Run `docker compose up --build`. It creates or updates the tables by itself.

Then open:

- http://localhost:8000/docs to see and try every endpoint
- http://localhost:8000/health/ready to check that the database is reachable

Stop it with `docker compose down`. Your data is kept. The database password is
set the first time it starts, so changing it in `.env` later has no effect on an
existing database.

## Work on the code

You need Python 3.13. On Windows, use `py -3.13` instead of `python3.13` and
`.venv\Scripts\activate` instead of the `source` line.

```bash
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

Run these before committing. GitHub runs the same checks.

```bash
ruff check .
ruff format --check .
mypy raaey_api tests migrations/env.py
pytest
pip-audit -r requirements.txt
```

Tests that need a real database are skipped unless `TEST_DATABASE_URL` is set.
Give it a separate database whose name ends in `_test`. The tests erase it:

```bash
docker compose up -d db
docker compose exec db createdb -U raaey raaey_test
export TEST_DATABASE_URL=postgresql+psycopg://raaey:YOUR_PASSWORD@localhost:5432/raaey_test
```

## Settings

| Name | Needed | Meaning |
|---|---|---|
| `DATABASE_URL` | Yes | Database address, starting with `postgresql+psycopg://` |
| `SECRET_KEY` | Yes | At least 32 characters. Protects sign-ins and link codes |
| `FIREBASE_PROJECT_ID` | For sign-in | From the Firebase console. Sign-in is off without it |
| `ENVIRONMENT` | No | `development` (default), `test` or `production` |
| `LOG_LEVEL` | No | `DEBUG`, `INFO` (default), `WARNING` or `ERROR` |
| `CORS_ORIGINS` | No | Web pages allowed to call the API. Phone apps don't need it |
| `POSTGRES_PASSWORD` | Docker only | Password for the local database |

In production the server refuses to start with the example password, or with a
web page that doesn't use https. It also hides `/docs`.

## Folders

```
raaey_api/
  main.py         Builds the API
  config.py       Settings and their safety checks
  database.py     PostgreSQL connection
  models.py       The tables
  errors.py       The common error format
  logs.py         JSON logs
  middleware.py   Request IDs, request log, crash handling
  security.py     Tokens, keys and codes
  firebase.py     Checks the proof from Firebase
  limits.py       Slows down guessing
  live.py         Tells connected phones what changed
  dependencies.py Who is calling and what they may touch
  api/            Endpoints, one file per topic
migrations/       Every change to the tables, in order
tests/            Automatic tests
```

## Errors

Every error looks like this. Apps should decide what to show from `code`.

```json
{"error": {"code": "not_ready", "message": "The database is not reachable", "request_id": "7f81ca7a"}}
```

The same `request_id` is in the server log and the `X-Request-ID` header.

## Rules

- Never commit `.env`, passwords or keys.
- Never log codes, tokens, phone numbers or request bodies.
