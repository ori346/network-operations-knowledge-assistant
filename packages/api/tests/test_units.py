"""Unit tests for OGX payload parsing and the session store."""

from noka_bff.services.ogx_client import extract_citations
from noka_bff.services.sessions import SessionStore

COMPLETED_RESPONSE = {
    "output": [
        {
            "type": "reasoning",
            "content": [],
        },
        {
            "type": "message",
            "content": [
                {
                    "type": "output_text",
                    "annotations": [
                        {
                            "type": "file_citation",
                            "file_citation": {"file_id": "file-1", "quote": "quote A"},
                        },
                        {
                            "type": "file_citation",
                            "file_citation": {"file_id": "file-1", "quote": "quote A"},
                        },
                        {"type": "url_citation", "url": "https://example.com"},
                    ],
                },
                {
                    "type": "output_text",
                    "annotations": [
                        {
                            "type": "file_citation",
                            "file_citation": {
                                "file_id": "file-2",
                                "filename": "bgp-flap-runbook.md",
                            },
                        },
                    ],
                },
            ],
        },
    ]
}


def test_extract_citations_dedupes_and_ignores_other_annotation_types():
    citations = extract_citations(COMPLETED_RESPONSE)
    assert citations == [
        {"file_id": "file-1", "filename": None, "quote": "quote A"},
        {"file_id": "file-2", "filename": "bgp-flap-runbook.md", "quote": None},
    ]


def test_extract_citations_handles_empty_response():
    assert extract_citations({}) == []


def test_session_store_caps_history_and_evicts_oldest():
    store = SessionStore(max_sessions=2, max_messages=3)
    first = store.create()
    second = store.create()
    third = store.create()
    assert not store.exists(first)
    assert store.exists(second)
    assert store.exists(third)

    for index in range(5):
        store.append(third, {"role": "user", "content": f"m{index}"})
    history = store.history(third)
    assert [m["content"] for m in history] == ["m2", "m3", "m4"]
