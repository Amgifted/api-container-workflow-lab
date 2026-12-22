# API reference

Base URL (local / Docker): `http://localhost:8000`
Interactive OpenAPI docs are served at `/docs`; the raw schema at `/openapi.json`.
A ready-to-import Postman v2.1 collection (also importable into Insomnia) lives
at [`collections/postman_collection.json`](../collections/postman_collection.json).

## Endpoints

| Method | Path | Description | Success | Errors |
| --- | --- | --- | --- | --- |
| `GET` | `/health` | Liveness probe: service name + version | `200` | — |
| `GET` | `/` | Service info and links | `200` | — |
| `POST` | `/tasks` | Create a dataset QA task | `201` | `422` validation |
| `GET` | `/tasks` | List tasks (filters + pagination) | `200` | `422` bad filter/page |
| `GET` | `/tasks/{id}` | Fetch one task | `200` | `404` |
| `PATCH` | `/tasks/{id}` | Partial update (only sent fields change) | `200` | `404`, `422` |
| `DELETE` | `/tasks/{id}` | Delete a task | `204` | `404` |

## Task fields

| Field | Type | Required on create | Notes |
| --- | --- | --- | --- |
| `id` | integer | — (server-assigned) | |
| `title` | string, 3–120 chars | yes | |
| `dataset_name` | string, 1–80 chars | yes | |
| `check_type` | `schema` \| `completeness` \| `duplicates` \| `ranges` \| `labelling` \| `other` | no (default `other`) | |
| `status` | `pending` \| `in_progress` \| `passed` \| `failed` | no (default `pending`) | |
| `priority` | `low` \| `medium` \| `high` | no (default `medium`) | |
| `assignee` | string ≤ 80 chars or `null` | no | Explicit `null` on PATCH clears it |
| `notes` | string ≤ 1000 chars or `null` | no | Explicit `null` on PATCH clears it |
| `created_at`, `updated_at` | ISO 8601 UTC strings | — (server-assigned) | |

Unknown fields are rejected (`422`) rather than silently ignored.

## List query parameters

`status`, `priority`, `dataset_name` (exact-match filters),
`limit` (1–200, default 50), `offset` (≥ 0, default 0).
Response: `{"items": [...], "total": N, "limit": L, "offset": O}` where
`total` counts all matches before pagination.

## Errors

- `404` — `{"detail": "Task {id} not found"}`
- `422` — FastAPI/Pydantic field-level detail, e.g. a too-short title or an
  unknown `status` value. The offending field and reason are named in
  `detail[].loc` / `detail[].msg`.
