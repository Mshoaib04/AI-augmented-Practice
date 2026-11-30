# NetPulse

Local learning project for the NetPulse Hands-on 1-4 labs. It is not a
production monitoring system: there is no authentication, real device probing,
or external monitoring. Keep it bound to `127.0.0.1`.

## Setup and run

From this directory, using Python 3.11 or newer:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs for Swagger. `/health`, `/devices`,
`/devices/summary`, `/devices/{device_id}`, `/devices/{device_id}/status`,
`/devices/{device_id}/probe`, and `/alerts` cover the lab workflow. Register
devices with POST and update status with PATCH. Only an online-to-offline
transition creates an alert; repeated offline updates do not.

The original in-memory repository is retained for isolated exercises and resets
on process restart. The running API now uses `netpulse.db` in the current
working directory; devices and alerts persist across restarts. The database and
virtual environment are ignored by Git. Each request uses one session, and a
status update and its alert are committed or rolled back together.

```bash
python -m pytest -q
python -m examples.async_probe_demo
python -m examples.sqlite_crud_demo
```

The CRUD demo uses its own temporary database and never deletes API data.
Tests use isolated temporary SQLite files and never modify `netpulse.db`.

## Runtime and tracing

Uvicorn is an ASGI server and FastAPI is the ASGI application. ASGI supports
asynchronous endpoints, like the simulated probe, unlike the traditional
synchronous WSGI interface. SQLAlchemy uses synchronous sessions; the probe's
database lookup runs in a thread pool so it does not block the event loop.

Each response has an `X-Request-ID`. A supplied ID is accepted only when it is
1-64 letters, digits, underscores, or hyphens; otherwise a new ID is generated.
The request ID identifies one HTTP request; `device_id` identifies a device
across requests. For example:

```bash
curl -i -X PATCH http://127.0.0.1:8000/devices/RTR-101/status \
  -H 'Content-Type: application/json' -H 'X-Request-ID: lab-trace-401' \
  -d '{"status":"offline"}'
```

Application logs are JSON with `event`, `level`, `timestamp`, `request_id`,
and relevant safe fields such as `device_id`, status code, and duration. INFO
records normal operations, WARNING records handled domain errors, and ERROR
records unexpected failures with stack locations. Events emitted before the
request transaction commits describe staged operations; a later commit can
still fail. Uvicorn's own logs remain separate.

Do not log request bodies, passwords, tokens, personal data, or connection
strings. Exact top-level keys `password`, `token`, `api_key`, `authorization`,
and `secret` are masked case-insensitively as a last resort; nested values and
other names are not automatically redacted.
