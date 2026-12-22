import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture()
def client(tmp_path):
    """A client backed by a throwaway SQLite file per test."""
    app = create_app(str(tmp_path / "test-tasks.db"))
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def sample_payload():
    return {
        "title": "Check for duplicate image IDs",
        "dataset_name": "synthetic-product-images-v1",
        "check_type": "duplicates",
        "priority": "high",
        "assignee": "qa-reviewer-1",
        "notes": "Synthetic fixture data only.",
    }
