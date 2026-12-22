"""FastAPI application: CRUD for dataset QA tasks.

Run locally:
    uvicorn app.main:app --host 0.0.0.0 --port 8000
or:
    python -m app.main          # reads $HOST / $PORT / $DATABASE_PATH
"""

from __future__ import annotations

import os

from fastapi import FastAPI, HTTPException, Query, Response, status

from . import __version__
from .db import TaskRepository
from .models import HealthOut, Priority, Status, TaskCreate, TaskList, TaskOut, TaskUpdate

SERVICE_NAME = "api-container-workflow-lab"


def create_app(database_path: str | None = None) -> FastAPI:
    """App factory — tests pass a temp database path for isolation."""
    repo = TaskRepository(database_path)
    app = FastAPI(
        title="Dataset QA Tasks API",
        description="Track quality-assurance checks over (synthetic) datasets.",
        version=__version__,
    )
    app.state.repository = repo

    @app.get("/health", response_model=HealthOut, tags=["meta"])
    def health() -> HealthOut:
        return HealthOut(status="ok", service=SERVICE_NAME, version=__version__)

    @app.get("/", tags=["meta"])
    def root() -> dict[str, str]:
        return {"service": SERVICE_NAME, "docs": "/docs", "health": "/health"}

    @app.post("/tasks", response_model=TaskOut,
              status_code=status.HTTP_201_CREATED, tags=["tasks"])
    def create_task(payload: TaskCreate) -> dict:
        return repo.create(payload.model_dump(mode="json"))

    @app.get("/tasks", response_model=TaskList, tags=["tasks"])
    def list_tasks(
        status_filter: Status | None = Query(default=None, alias="status"),
        priority: Priority | None = None,
        dataset_name: str | None = Query(default=None, max_length=80),
        limit: int = Query(default=50, ge=1, le=200),
        offset: int = Query(default=0, ge=0),
    ) -> dict:
        items, total = repo.list(
            status=status_filter.value if status_filter else None,
            priority=priority.value if priority else None,
            dataset_name=dataset_name,
            limit=limit,
            offset=offset,
        )
        return {"items": items, "total": total, "limit": limit, "offset": offset}

    @app.get("/tasks/{task_id}", response_model=TaskOut, tags=["tasks"])
    def get_task(task_id: int) -> dict:
        task = repo.get(task_id)
        if task is None:
            raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
        return task

    @app.patch("/tasks/{task_id}", response_model=TaskOut, tags=["tasks"])
    def update_task(task_id: int, payload: TaskUpdate) -> dict:
        # exclude_unset: only fields the client actually sent are changed,
        # so an explicit null can still clear assignee/notes.
        changes = payload.model_dump(mode="json", exclude_unset=True)
        task = repo.update(task_id, changes)
        if task is None:
            raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
        return task

    @app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT,
                tags=["tasks"])
    def delete_task(task_id: int) -> Response:
        if not repo.delete(task_id):
            raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host=os.environ.get("HOST", "0.0.0.0"),
        port=int(os.environ.get("PORT", "8000")),
    )
