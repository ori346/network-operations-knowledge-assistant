"""Seed-corpus unit tests (FakeS3Client + FakeOgxClient, no network)."""

from pathlib import Path

import pytest
from bootstrap.s4 import S4Settings
from bootstrap.seed_corpus import SeedError, seed_corpus

from tests.fake_ogx import FakeOgxClient
from tests.fake_s3 import FakeS3Client

BUCKET = "test-bucket"
STORE_NAME = "noc-corpus"


def make_settings() -> S4Settings:
    return S4Settings(
        endpoint="http://s4-test",
        access_key="key",
        secret_key="secret",
        bucket=BUCKET,
        secure=False,
    )


def make_clients(tmp_path: Path) -> tuple[FakeS3Client, FakeOgxClient]:
    s3 = FakeS3Client()
    s3.create_bucket(BUCKET)
    s3._put(BUCKET, "corpus/core.md", b"# core runbook")
    s3._put(BUCKET, "corpus/ran/gnb.md", b"# gnb runbook")
    s3._put(BUCKET, "models/gpt-oss-20b.gguf", b"gguf")  # not corpus — ignored
    return s3, FakeOgxClient()


def test_seed_creates_store_and_uploads_corpus(tmp_path):
    s3, ogx = make_clients(tmp_path)

    results = seed_corpus(
        settings=make_settings(), vector_store_name=STORE_NAME, ogx=ogx, client=s3
    )

    assert results == {"core.md": "completed", "ran/gnb.md": "completed"}
    assert ogx.uploads == [("core.md", b"# core runbook"), ("ran/gnb.md", b"# gnb runbook")]
    store = ogx.list_vector_stores()[0]
    assert store["name"] == STORE_NAME
    assert store["provider_id"] == "pgvector"
    assert store["embedding_dimension"] == 768


def test_seed_is_idempotent_at_file_granularity(tmp_path):
    s3, ogx = make_clients(tmp_path)

    seed_corpus(settings=make_settings(), vector_store_name=STORE_NAME, ogx=ogx, client=s3)
    results = seed_corpus(
        settings=make_settings(), vector_store_name=STORE_NAME, ogx=ogx, client=s3
    )

    assert results == {"core.md": "completed", "ran/gnb.md": "completed"}
    assert len(ogx.uploads) == 2  # nothing re-uploaded
    assert len(ogx.list_vector_stores()) == 1  # store reused, not recreated


def test_seed_retries_files_that_failed_attachment(tmp_path):
    """Files left in 'failed' state are re-uploaded and re-attached."""
    s3, ogx = make_clients(tmp_path)
    ogx.attach_status = "failed"

    with pytest.raises(SeedError, match="failed to ingest"):
        seed_corpus(settings=make_settings(), vector_store_name=STORE_NAME, ogx=ogx, client=s3)

    ogx.attach_status = "completed"
    results = seed_corpus(
        settings=make_settings(), vector_store_name=STORE_NAME, ogx=ogx, client=s3
    )

    assert results == {"core.md": "completed", "ran/gnb.md": "completed"}
    # core.md uploaded once before the failure and again on the retry
    assert [filename for filename, _ in ogx.uploads] == ["core.md", "core.md", "ran/gnb.md"]
    assert len(ogx.list_vector_stores()) == 1  # store reused, not recreated


def test_seed_reuses_existing_store_by_name(tmp_path):
    s3, ogx = make_clients(tmp_path)
    existing = ogx.create_vector_store(
        name=STORE_NAME, provider_id="pgvector", embedding_model="m", embedding_dimension=768
    )

    seed_corpus(settings=make_settings(), vector_store_name=STORE_NAME, ogx=ogx, client=s3)

    assert len(ogx.list_vector_stores()) == 1
    assert ogx.list_store_files(existing["id"])


def test_seed_raises_when_attachment_fails(tmp_path):
    s3, ogx = make_clients(tmp_path)
    ogx.attach_status = "failed"

    with pytest.raises(SeedError, match="failed to ingest"):
        seed_corpus(settings=make_settings(), vector_store_name=STORE_NAME, ogx=ogx, client=s3)


def test_seed_raises_when_ogx_never_becomes_healthy(tmp_path, monkeypatch):
    s3, ogx = make_clients(tmp_path)
    ogx.healthy_value = False
    monkeypatch.setenv("OGX_WAIT_SECONDS", "0")

    with pytest.raises(SeedError, match="not healthy"):
        seed_corpus(settings=make_settings(), vector_store_name=STORE_NAME, ogx=ogx, client=s3)
