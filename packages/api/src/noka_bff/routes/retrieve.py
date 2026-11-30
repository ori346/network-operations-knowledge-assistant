"""Retrieval endpoint exposing OGX vector search for eval tooling.

The RAGAS runner uses this to collect retrieved contexts per question.
Returns HTTP 200 with a degraded envelope when retrieval is unavailable —
eval tooling should treat degraded responses as zero-context, not retry.
"""

from fastapi import APIRouter, Request

from noka_bff.schemas.chat import RetrieveRequest
from noka_bff.services.chat_service import build_deps
from noka_bff.services.ogx_client import OgxUnavailableError

router = APIRouter(prefix="/api")


@router.post("/retrieve")
async def retrieve(retrieve_request: RetrieveRequest, request: Request) -> dict:
    app = request.app
    settings = app.state.settings
    checks = {"vector-store": settings.vector_store_configured}
    if not checks["vector-store"]:
        return {"chunks": [], "deps": build_deps(checks)}

    try:
        chunks = await app.state.ogx.search(
            query=retrieve_request.query, top_k=retrieve_request.top_k
        )
    except OgxUnavailableError:
        checks["ogx"] = False
        return {"chunks": [], "deps": build_deps(checks)}

    checks["ogx"] = True
    return {"chunks": chunks, "deps": build_deps(checks)}
