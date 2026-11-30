"""Session REST endpoint tests: list, get, delete, 404s."""


def test_sessions_lifecycle(client):
    store = client.app.state.sessions
    session_id = store.create()
    store.append(session_id, {"role": "user", "content": "hi"})
    store.append(session_id, {"role": "assistant", "content": "hello"})

    listed = client.get("/api/sessions").json()
    entry = next(item for item in listed if item["id"] == session_id)
    assert entry["message_count"] == 2
    assert entry["created_at"] > 0

    fetched = client.get(f"/api/sessions/{session_id}")
    assert fetched.status_code == 200
    body = fetched.json()
    assert body["session_id"] == session_id
    assert [message["role"] for message in body["messages"]] == ["user", "assistant"]

    deleted = client.delete(f"/api/sessions/{session_id}")
    assert deleted.status_code == 200
    assert deleted.json()["status"] == "deleted"
    assert client.get(f"/api/sessions/{session_id}").status_code == 404
    assert client.delete(f"/api/sessions/{session_id}").status_code == 404


def test_list_sessions_empty(client):
    assert client.get("/api/sessions").json() == []


def test_get_unknown_session_returns_404(client):
    assert client.get("/api/sessions/does-not-exist").status_code == 404
