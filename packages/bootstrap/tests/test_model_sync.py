"""Model-sync unit tests (FakeS3Client + fake downloader, no network)."""

from pathlib import Path

from bootstrap import model_sync
from bootstrap.model_sync import ModelSyncError, download_snapshot, sync_model
from bootstrap.s4 import S4Settings

from tests.fake_s3 import FakeS3Client

BUCKET = "test-bucket"
MODEL_ID = "openai/gpt-oss-20b"


def make_settings() -> S4Settings:
    return S4Settings(
        endpoint="http://s4-test",
        access_key="key",
        secret_key="secret",
        bucket=BUCKET,
        secure=False,
    )


def make_cache(tmp_path: Path, revision: str = "abc123") -> Path:
    """Build an HF-style cache: blob + snapshot symlink + refs/main."""
    repo = tmp_path / "models--openai--gpt-oss-20b"
    blob = repo / "blobs" / "blob-1"
    blob.parent.mkdir(parents=True)
    blob.write_bytes(b"model-weights")
    snapshot = repo / "snapshots" / revision
    snapshot.mkdir(parents=True)
    (snapshot / "model.safetensors").symlink_to("../../blobs/blob-1")
    (snapshot / "config.json").write_text('{"model_type": "gpt_oss"}')
    (repo / "refs").mkdir()
    (repo / "refs" / "main").write_text(revision)
    return snapshot


def make_downloader(tmp_path: Path, calls: list[str]):
    """Fake downloader: builds the HF cache and returns the snapshot dir."""

    def download(model_id: str, scratch_dir: Path) -> Path:
        calls.append(model_id)
        return make_cache(scratch_dir)

    return download


def test_sync_downloads_uploads_and_registers(tmp_path, monkeypatch):
    client = FakeS3Client()
    client.buckets.add(BUCKET)
    downloads: list[str] = []
    registrations: list[tuple[str, str]] = []
    monkeypatch.setattr(
        model_sync, "_register_mlflow", lambda name, source: registrations.append((name, source))
    )

    results = sync_model(
        settings=make_settings(),
        client=client,
        scratch_dir=tmp_path,
        downloader=make_downloader(tmp_path, downloads),
    )

    assert downloads == [MODEL_ID]
    uploaded_keys = {key for _bucket, key in client.upload_calls}
    assert uploaded_keys == {
        "models/openai/gpt-oss-20b/model.safetensors",
        "models/openai/gpt-oss-20b/config.json",
    }
    assert client.objects[(BUCKET, "models/openai/gpt-oss-20b/_complete")] == b""
    assert registrations == [(MODEL_ID, f"s3://{BUCKET}/models/openai/gpt-oss-20b")]
    expected_snapshot = str(tmp_path / "models--openai--gpt-oss-20b" / "snapshots" / "abc123")
    assert results == {f"s3://{BUCKET}/models/openai/gpt-oss-20b": expected_snapshot}


def test_sync_skips_download_when_s4_complete(tmp_path, monkeypatch):
    client = FakeS3Client()
    client.buckets.add(BUCKET)
    client._put(BUCKET, "models/openai/gpt-oss-20b/config.json", b"stale copy")
    client._put(BUCKET, "models/openai/gpt-oss-20b/_complete", b"")
    downloads: list[str] = []
    registrations: list[tuple[str, str]] = []
    monkeypatch.setattr(
        model_sync, "_register_mlflow", lambda name, source: registrations.append((name, source))
    )

    results = sync_model(
        settings=make_settings(),
        client=client,
        scratch_dir=tmp_path,
        downloader=make_downloader(tmp_path, downloads),
    )

    assert downloads == []
    assert client.upload_calls == []
    assert client.objects[(BUCKET, "models/openai/gpt-oss-20b/config.json")] == b"stale copy"
    assert registrations == []
    assert results == {f"s3://{BUCKET}/models/openai/gpt-oss-20b": "(already staged)"}


def test_sync_reuploads_after_partial_upload(tmp_path, monkeypatch):
    """A partial copy (files but no completion marker) is re-uploaded."""
    client = FakeS3Client()
    client.buckets.add(BUCKET)
    client._put(BUCKET, "models/openai/gpt-oss-20b/config.json", b"partial")
    monkeypatch.setattr(model_sync, "_register_mlflow", lambda name, source: None)
    downloads: list[str] = []

    sync_model(
        settings=make_settings(),
        client=client,
        scratch_dir=tmp_path,
        downloader=make_downloader(tmp_path, downloads),
    )

    uploaded_keys = {key for _bucket, key in client.upload_calls}
    assert uploaded_keys == {
        "models/openai/gpt-oss-20b/model.safetensors",
        "models/openai/gpt-oss-20b/config.json",
    }
    assert client.objects[(BUCKET, "models/openai/gpt-oss-20b/config.json")] == (
        b'{"model_type": "gpt_oss"}'
    )


def test_download_snapshot_excludes_duplicate_weights(monkeypatch, tmp_path):
    """The original/ and metal/ weight duplicates are excluded."""
    recorded = {}

    def fake_snapshot_download(**kwargs):
        recorded.update(kwargs)
        return kwargs["cache_dir"]

    monkeypatch.setattr("huggingface_hub.snapshot_download", fake_snapshot_download)

    download_snapshot(MODEL_ID, tmp_path)

    assert recorded["repo_id"] == MODEL_ID
    assert recorded["cache_dir"] == str(tmp_path)
    assert recorded["ignore_patterns"] == ("original/*", "metal/*")


def test_download_snapshot_returns_the_snapshot_dir(monkeypatch, tmp_path):
    """The HF snapshot_download return value (pinned snapshot path) is used."""

    def fake_snapshot_download(**kwargs):
        recorded.update(kwargs)
        return f"{kwargs['cache_dir']}/models--openai--gpt-oss-20b/snapshots/abc123"

    recorded = {}
    monkeypatch.setattr("huggingface_hub.snapshot_download", fake_snapshot_download)

    snapshot_dir = download_snapshot(MODEL_ID, tmp_path)

    assert str(snapshot_dir) == f"{tmp_path}/models--openai--gpt-oss-20b/snapshots/abc123"
    assert recorded["repo_id"] == MODEL_ID
    assert recorded["cache_dir"] == str(tmp_path)


def test_sync_raises_when_downloader_returns_missing_snapshot(tmp_path, monkeypatch):
    client = FakeS3Client()
    client.buckets.add(BUCKET)
    monkeypatch.setattr(model_sync, "_register_mlflow", lambda name, source: None)

    def missing_downloader(model_id: str, scratch_dir: Path) -> Path:
        return scratch_dir / "missing"

    try:
        sync_model(
            settings=make_settings(),
            client=client,
            scratch_dir=tmp_path,
            downloader=missing_downloader,
        )
    except ModelSyncError as error:
        assert "no snapshot directory" in str(error)
    else:
        raise AssertionError("expected ModelSyncError")
