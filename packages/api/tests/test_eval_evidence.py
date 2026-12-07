"""The private evaluator receives only approved same-request passages."""

import json
from unittest.mock import AsyncMock
from uuid import uuid4

from httpx import ASGITransport, AsyncClient, Response
from noka_bff import create_app
from noka_bff.config import Settings
from noka_bff.routes.chat import EVAL_REQUEST_HEADER
from respx import mock

from tests.conftest import parse_sse

OGX_URL = "http://eval-ogx:8321"
PASSAGE = "Identify the flapping BGP peer."
ANSWER = "Check the BGP peer."


def _ogx_completion(results: list[dict] | None) -> str:
    return "\n".join(
        f"data: {json.dumps(event)}"
        for event in (
            {"type": "response.output_text.delta", "delta": ANSWER},
            {
                "type": "response.completed",
                "response": {
                    "output": [
                        {"type": "file_search_call", "status": "completed", "results": results},
                        {"type": "message", "content": []},
                    ],
                },
            },
        )
    )


@mock
async def test_eval_evidence_uses_completed_response_and_private_opt_in():
    upstream = mock.post(f"{OGX_URL}/v1/responses")
    upstream.mock(return_value=Response(200, text=_ogx_completion([{"text": PASSAGE}])))
    app = create_app(
        Settings(
            ogx_base_url=OGX_URL,
            ogx_model="candidate",
            ogx_vector_store_id="store",
            guardrails_enabled=True,
            eval_evidence_enabled=True,
        )
    )
    moderation = app.state.guardrails
    moderation.moderate_text = AsyncMock(side_effect=lambda value: value)
    request_id = str(uuid4())
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            eval_response = await client.post(
                "/api/chat",
                json={"message": "BGP incident"},
                headers={EVAL_REQUEST_HEADER: request_id},
            )
            normal_response = await client.post("/api/chat", json={"message": "BGP incident"})
    assert eval_response.status_code == normal_response.status_code == 200
    assert upstream.call_count == 2
    events = parse_sse(eval_response.text)
    assert events[-2] == {
        "type": "eval_evidence",
        "request_id": request_id,
        "retrieved_contexts": [PASSAGE],
    }
    assert events[-1]["request_id"] == request_id
    assert events[-1]["eval_status"] == "ok"
    assert PASSAGE not in normal_response.text
    moderation.moderate_text.assert_any_await(PASSAGE)


@mock
async def test_eval_evidence_moderation_blocks_publication_of_the_draft():
    mock.post(f"{OGX_URL}/v1/responses").mock(
        return_value=Response(200, text=_ogx_completion([{"text": PASSAGE}]))
    )
    app = create_app(
        Settings(
            ogx_base_url=OGX_URL,
            ogx_model="candidate",
            ogx_vector_store_id="store",
            guardrails_enabled=True,
            eval_evidence_enabled=True,
        )
    )
    app.state.guardrails.moderate_text = AsyncMock(
        side_effect=lambda value: None if value == PASSAGE else value
    )
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            reply = await client.post(
                "/api/chat", json={"message": "BGP"}, headers={EVAL_REQUEST_HEADER: str(uuid4())}
            )
    assert PASSAGE not in reply.text
    assert ANSWER not in reply.text
    assert parse_sse(reply.text)[-1]["deps"] == {
        "status": "degraded",
        "unavailable": ["guardrails"],
    }
