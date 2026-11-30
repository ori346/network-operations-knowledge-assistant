"""Shared test fixtures. Pins env before importing the app."""

from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

TEST_ENVIRONMENT = {
    "OGX_BASE_URL": "http://ogx-test:8321",
    "OGX_MODEL": "test-model",
    "OGX_VECTOR_STORE_ID": "vs-test",
    "CORS_ORIGINS": "http://localhost:5173",
}


@pytest.fixture()
def client():
    with patch.dict("os.environ", TEST_ENVIRONMENT, clear=False):
        from noka_bff import create_app

        app = create_app()
        with TestClient(app) as test_client:
            yield test_client


def parse_sse(response_text: str) -> list[dict]:
    """Parse the BFF's SSE frames back into event dicts."""
    import json

    events = []
    for line in response_text.splitlines():
        if line.startswith("data: "):
            events.append(json.loads(line[len("data: ") :]))
    return events
