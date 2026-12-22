"""End-to-end API tests through FastAPI's TestClient (httpx transport)."""


def create(client, payload):
    response = client.post("/tasks", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "api-container-workflow-lab"
    assert body["version"]


def test_create_task_defaults_and_shape(client, sample_payload):
    task = create(client, sample_payload)
    assert task["id"] == 1
    assert task["title"] == sample_payload["title"]
    assert task["status"] == "pending"  # default
    assert task["priority"] == "high"
    assert task["created_at"] and task["updated_at"]


def test_create_minimal_task_uses_defaults(client):
    task = create(client, {"title": "Validate label set",
                           "dataset_name": "synthetic-labels-v1"})
    assert task["check_type"] == "other"
    assert task["priority"] == "medium"
    assert task["assignee"] is None


def test_get_task(client, sample_payload):
    created = create(client, sample_payload)
    response = client.get(f"/tasks/{created['id']}")
    assert response.status_code == 200
    assert response.json() == created


def test_list_tasks_and_filters(client, sample_payload):
    create(client, sample_payload)
    create(client, {**sample_payload, "title": "Check missing captions",
                    "dataset_name": "synthetic-captions-v1",
                    "check_type": "completeness", "priority": "low",
                    "status": "passed"})

    body = client.get("/tasks").json()
    assert body["total"] == 2
    assert len(body["items"]) == 2

    filtered = client.get("/tasks", params={"status": "passed"}).json()
    assert filtered["total"] == 1
    assert filtered["items"][0]["dataset_name"] == "synthetic-captions-v1"

    by_dataset = client.get(
        "/tasks", params={"dataset_name": "synthetic-product-images-v1"}
    ).json()
    assert by_dataset["total"] == 1

    page = client.get("/tasks", params={"limit": 1, "offset": 1}).json()
    assert page["total"] == 2 and len(page["items"]) == 1
    assert page["items"][0]["id"] == 2


def test_update_task_partial(client, sample_payload):
    created = create(client, sample_payload)
    response = client.patch(f"/tasks/{created['id']}",
                            json={"status": "in_progress", "assignee": None})
    assert response.status_code == 200
    updated = response.json()
    assert updated["status"] == "in_progress"
    assert updated["assignee"] is None  # explicit null clears the field
    assert updated["title"] == created["title"]  # untouched fields preserved


def test_delete_task(client, sample_payload):
    created = create(client, sample_payload)
    response = client.delete(f"/tasks/{created['id']}")
    assert response.status_code == 204
    assert client.get(f"/tasks/{created['id']}").status_code == 404
    assert client.get("/tasks").json()["total"] == 0


def test_missing_task_returns_404(client):
    for method, kwargs in (("get", {}), ("patch", {"json": {"status": "passed"}}),
                           ("delete", {})):
        response = getattr(client, method)("/tasks/9999", **kwargs)
        assert response.status_code == 404, (method, response.text)
        assert "not found" in response.json()["detail"]


def test_validation_errors(client, sample_payload):
    # Missing required field
    assert client.post("/tasks", json={"dataset_name": "x"}).status_code == 422
    # Title too short
    bad = {**sample_payload, "title": "ab"}
    assert client.post("/tasks", json=bad).status_code == 422
    # Unknown enum value
    bad = {**sample_payload, "status": "done"}
    assert client.post("/tasks", json=bad).status_code == 422
    # Unknown extra field is rejected, not silently stored
    bad = {**sample_payload, "owner_team": "secret"}
    assert client.post("/tasks", json=bad).status_code == 422
    # Bad filter value and out-of-range pagination
    assert client.get("/tasks", params={"status": "done"}).status_code == 422
    assert client.get("/tasks", params={"limit": 0}).status_code == 422
    assert client.get("/tasks", params={"limit": 500}).status_code == 422


def test_update_validation_error(client, sample_payload):
    created = create(client, sample_payload)
    response = client.patch(f"/tasks/{created['id']}", json={"priority": "urgent"})
    assert response.status_code == 422
    # Original value unchanged after a rejected update
    assert client.get(f"/tasks/{created['id']}").json()["priority"] == "high"
