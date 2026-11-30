"""Bootstrap package unit tests (FakeS3Client, no network)."""

from pathlib import Path

from bootstrap.artifacts import fetch_artifacts
from bootstrap.s4 import S4Settings
from bootstrap.upload_corpus import corpus_files, upload_corpus

from tests.fake_s3 import FakeS3Client

BUCKET = "test-bucket"


def make_settings(tmp_path: Path) -> S4Settings:
    return S4Settings(
        endpoint="http://s4-test",
        access_key="key",
        secret_key="secret",
        bucket=BUCKET,
        secure=False,
    )


def test_fetch_artifacts_downloads_missing_files(tmp_path):
    client = FakeS3Client()
    client._put(BUCKET, "models/gpt-oss-20b.gguf", b"gguf-bytes")
    client._put(BUCKET, "sdg/sdg_output.jsonl", b"{}")

    results = fetch_artifacts(
        settings=make_settings(tmp_path),
        artifacts={"models/gpt-oss-20b.gguf": "models/model.gguf"},
        artifacts_dir=tmp_path,
        client=client,
    )

    downloaded = tmp_path / "models" / "model.gguf"
    assert downloaded.read_bytes() == b"gguf-bytes"
    assert results == {"models/gpt-oss-20b.gguf": str(downloaded)}


def test_fetch_artifacts_skips_up_to_date_files(tmp_path):
    client = FakeS3Client()
    client._put(BUCKET, "sdg/sdg_output.jsonl", b"same-content")
    destination = tmp_path / "data" / "sdg_output.jsonl"
    destination.parent.mkdir(parents=True)
    destination.write_bytes(b"same-content")

    fetch_artifacts(
        settings=make_settings(tmp_path),
        artifacts={"sdg/sdg_output.jsonl": "data/sdg_output.jsonl"},
        artifacts_dir=tmp_path,
        client=client,
    )

    assert client.download_calls == []


def test_fetch_artifacts_redownloads_changed_files(tmp_path):
    client = FakeS3Client()
    client._put(BUCKET, "sdg/sdg_output.jsonl", b"new-content")
    destination = tmp_path / "data" / "sdg_output.jsonl"
    destination.parent.mkdir(parents=True)
    destination.write_bytes(b"old-content")

    fetch_artifacts(
        settings=make_settings(tmp_path),
        artifacts={"sdg/sdg_output.jsonl": "data/sdg_output.jsonl"},
        artifacts_dir=tmp_path,
        client=client,
    )

    assert destination.read_bytes() == b"new-content"


def write_runbooks(tmp_path: Path) -> Path:
    corpus_dir = tmp_path / "runbooks"
    (corpus_dir / "ran").mkdir(parents=True)
    (corpus_dir / "ran" / "gnb.md").write_text("# gnb runbook")
    (corpus_dir / "core.md").write_text("# core runbook")
    return corpus_dir


def test_corpus_files_walks_domain_subdirectories(tmp_path):
    corpus_dir = write_runbooks(tmp_path)
    assert [p.name for p in corpus_files(corpus_dir)] == ["core.md", "gnb.md"]


def test_upload_corpus_uploads_and_dedupes(tmp_path):
    corpus_dir = write_runbooks(tmp_path)
    client = FakeS3Client()
    client.create_bucket(BUCKET)

    upload_corpus(settings=make_settings(tmp_path), corpus_dir=corpus_dir, client=client)
    assert len(client.upload_calls) == 2
    assert client.objects[(BUCKET, "corpus/ran/gnb.md")] == b"# gnb runbook"

    upload_corpus(settings=make_settings(tmp_path), corpus_dir=corpus_dir, client=client)
    assert len(client.upload_calls) == 2  # unchanged files are not re-uploaded

    (corpus_dir / "core.md").write_text("# core runbook v2")
    upload_corpus(settings=make_settings(tmp_path), corpus_dir=corpus_dir, client=client)
    assert len(client.upload_calls) == 3  # changed file is re-uploaded


def test_upload_corpus_creates_missing_bucket(tmp_path):
    corpus_dir = write_runbooks(tmp_path)
    client = FakeS3Client()  # bucket does not exist yet

    upload_corpus(settings=make_settings(tmp_path), corpus_dir=corpus_dir, client=client)

    assert client.create_bucket_calls == [BUCKET]
    assert len(client.upload_calls) == 2
