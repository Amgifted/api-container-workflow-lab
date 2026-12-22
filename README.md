# api-container-workflow-lab

A small, well-structured REST API for tracking **dataset QA tasks** — the
checks (schema, completeness, duplicates, ranges, labelling) that need to run
over a dataset before it is trusted. Built with FastAPI + SQLite, tested with
pytest, and packaged with Docker / Docker Compose.

> **Synthetic data only.** Every dataset name, assignee, and example in this
> repo is made up for demonstration. No employer, client, or confidential data
> is used anywhere.

## Features

- CRUD for QA tasks with filtering (`status`, `priority`, `dataset_name`) and
  pagination (`limit`/`offset`)
- Strict input validation via Pydantic: enum fields, length bounds, unknown
  fields rejected with `422`
- `GET /health` liveness endpoint (also wired to the Docker `HEALTHCHECK`)
- SQLite persistence via the standard library — zero extra DB dependencies,
  parameterised queries throughout
- Configuration from environment: `HOST`, `PORT`, `DATABASE_PATH`
- Automated API tests (10 tests: health, CRUD, filters, validation, 404s)
- `Dockerfile` (non-root user, cached dependency layer, healthcheck) +
  `docker-compose.yml` (named volume so data survives container rebuilds)
- Postman v2.1 collection in `collections/` (imports into Postman/Insomnia)
- GitHub Actions CI: installs deps, validates the collection JSON, runs tests
- Interactive OpenAPI docs at `/docs`

## Quickstart (local)

Requires Python 3.11+.

```bash
git clone https://github.com/Amgifted/api-container-workflow-lab.git
cd api-container-workflow-lab

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python -m app.main               # http://localhost:8000  (docs at /docs)
```

Optional configuration:

```bash
HOST=0.0.0.0 PORT=8000 DATABASE_PATH=data/tasks.db python -m app.main
```

## Quickstart (Docker)

```bash
docker compose up --build        # API on http://localhost:8000
docker compose down              # stop; add -v to also delete stored data
```

Or without Compose:

```bash
docker build -t api-container-workflow-lab .
docker run --rm -p 8000:8000 -v tasks-data:/data api-container-workflow-lab
```

The SQLite file lives at `/data/tasks.db` inside the container, backed by a
named volume, and the app runs as a non-root user.

## Example requests

Real output from a local run (timestamps will differ):

```bash
curl http://localhost:8000/health
```
```json
{"status":"ok","service":"api-container-workflow-lab","version":"1.0.0"}
```

```bash
curl -X POST http://localhost:8000/tasks \
  -H 'Content-Type: application/json' \
  -d '{"title":"Check for duplicate image IDs",
       "dataset_name":"synthetic-product-images-v1",
       "check_type":"duplicates","priority":"high",
       "assignee":"qa-reviewer-1"}'
# → HTTP 201
```
```json
{"id":1,"title":"Check for duplicate image IDs","dataset_name":"synthetic-product-images-v1","check_type":"duplicates","status":"pending","priority":"high","assignee":"qa-reviewer-1","notes":null,"created_at":"2026-12-21T20:55:48+00:00","updated_at":"2026-12-21T20:55:48+00:00"}
```

```bash
curl 'http://localhost:8000/tasks?status=pending'
curl -X PATCH http://localhost:8000/tasks/1 \
  -H 'Content-Type: application/json' -d '{"status":"passed"}'
curl -X DELETE http://localhost:8000/tasks/1        # → HTTP 204
curl http://localhost:8000/tasks/9999               # → HTTP 404
# {"detail":"Task 9999 not found"}
```

Full endpoint/field reference: [`docs/API.md`](docs/API.md).

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest -q
# 10 passed
```

Tests run against a throwaway SQLite file per test (via the `create_app()`
factory), so they never touch your real database.

## Architecture / design decisions

```
app/
  main.py     FastAPI routes + app factory; reads HOST/PORT when run directly
  models.py   Pydantic schemas — all input validation lives here
  db.py       TaskRepository: SQLite schema + parameterised CRUD queries
tests/
  test_api.py End-to-end tests through FastAPI's TestClient (httpx)
collections/  Postman v2.1 collection
docs/API.md   Endpoint and field reference
```

- **App factory (`create_app(db_path)`)** — production reads
  `DATABASE_PATH` from the environment; tests inject a temp file. Same code
  path, isolated state.
- **SQLite via stdlib `sqlite3`** — right-sized for a single-service lab:
  no ORM, no extra dependency, and the file-on-a-volume story makes the
  Docker persistence model explicit. A fresh connection per operation keeps
  it safe under FastAPI's thread pool.
- **Validation at the edge** — enums and length bounds in Pydantic models;
  unknown fields are rejected (`extra="forbid"`) so typos fail loudly.
  PATCH uses `exclude_unset`, so omitted fields are untouched while an
  explicit `null` can clear `assignee`/`notes`.
- **Pinned dependencies** — exact versions in `requirements.txt` /
  `requirements-dev.txt` for reproducible local, Docker, and CI installs.
- **Container hygiene** — slim base image, dependency layer cached before
  copying source, non-root `appuser`, `HEALTHCHECK` against `/health`,
  `.dockerignore` keeps tests/caches/databases out of the image.

## Limitations

- No authentication/authorisation — intended as a local/lab service, not for
  direct internet exposure.
- Single-process SQLite: fine for low write concurrency; a multi-instance
  deployment would need a client-server database (e.g. Postgres) and
  migrations.
- No schema migrations — the table is created with `CREATE TABLE IF NOT
  EXISTS`; evolving fields would need a migration tool.
- Filtering is exact-match only (no full-text search), and list ordering is
  fixed by `id`.

## License

MIT — see [LICENSE](LICENSE). © Gift Ogobene
