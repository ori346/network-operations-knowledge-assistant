"""Seed the OGX vector store with the demo corpus from S4.

Creates (or reuses) the vector store by name, then uploads each corpus
object to OGX and attaches it — OGX chunks and embeds on attach. The
attach request stamps the source filename into the file's attributes;
files whose attachment already reached ``completed`` are skipped, so
re-running the seed is idempotent at file granularity. Attachments left
in ``failed`` (e.g. by a server-side processing error) are re-uploaded
and re-attached on the next run.
"""

import logging
import os
import time

from bootstrap.ogx import OgxClient
from bootstrap.s4 import CORPUS_S3_PREFIX, S4Settings, s4_client

logger = logging.getLogger(__name__)

DEFAULT_OGX_BASE_URL = "http://ogx-ai:8321"
DEFAULT_VECTOR_STORE_NAME = "noc-corpus"
DEFAULT_PROVIDER_ID = "pgvector"
DEFAULT_EMBEDDING_MODEL = "sentence-transformers/nomic-ai/nomic-embed-text-v1.5"
EMBEDDING_DIMENSION = 768
FILE_COMPLETED = "completed"
FILE_FAILED = "failed"
POLL_INTERVAL_SECONDS = 2
DEFAULT_WAIT_TIMEOUT_SECONDS = 900


class SeedError(Exception):
    """Seeding failed (store attachment error or timeout)."""


def seed_corpus(
    settings: S4Settings | None = None,
    vector_store_name: str | None = None,
    ogx: OgxClient | None = None,
    client=None,
) -> dict:
    """Seed OGX from the S4 corpus; returns per-file statuses.

    Waits for OGX health first (the pod downloads the embedding model on
    first start), so this is safe to run as a post-install Job.
    """
    settings = settings or S4Settings.from_env()
    ogx = ogx or OgxClient(os.environ.get("OGX_BASE_URL", DEFAULT_OGX_BASE_URL))
    vector_store_name = vector_store_name or os.environ.get(
        "OGX_VECTOR_STORE_NAME", DEFAULT_VECTOR_STORE_NAME
    )
    client = client or s4_client(settings)

    _wait_for_ogx(ogx)
    store_id = _find_or_create_store(ogx, vector_store_name)
    attached = _completed_filenames(ogx, store_id)

    results: dict[str, str] = {}
    for key in _corpus_keys(client, settings.bucket):
        filename = key.removeprefix(f"{CORPUS_S3_PREFIX}/")
        if filename in attached:
            logger.info("skip (already attached): %s", filename)
            results[filename] = FILE_COMPLETED
            continue
        results[filename] = _seed_file(client, settings.bucket, key, filename, ogx, store_id)
    logger.info("seeded %d files into store %s", len(results), store_id)
    return results


def _wait_for_ogx(ogx: OgxClient, timeout_seconds: int | None = None) -> None:
    timeout_seconds = timeout_seconds or int(
        os.environ.get("OGX_WAIT_SECONDS", DEFAULT_WAIT_TIMEOUT_SECONDS)
    )
    deadline = time.monotonic() + timeout_seconds
    while not ogx.healthy():
        if time.monotonic() > deadline:
            raise SeedError(f"OGX not healthy after {timeout_seconds}s")
        logger.info("waiting for OGX health ...")
        time.sleep(5)


def _completed_filenames(ogx: OgxClient, store_id: str) -> set[str]:
    """Filenames already ingested, from the attach-time attributes.

    Only ``completed`` attachments count: a ``failed`` entry (or one
    from a pre-attributes seed run) is re-uploaded and re-attached.
    """
    return {
        file_object.get("attributes", {}).get("filename")
        for file_object in ogx.list_store_files(store_id)
        if file_object.get("status") == FILE_COMPLETED
    }


def _find_or_create_store(ogx: OgxClient, name: str) -> str:
    for store in ogx.list_vector_stores():
        if store.get("name") == name:
            logger.info("reusing vector store %s (%s)", name, store["id"])
            return store["id"]
    store = ogx.create_vector_store(
        name=name,
        provider_id=DEFAULT_PROVIDER_ID,
        embedding_model=DEFAULT_EMBEDDING_MODEL,
        embedding_dimension=EMBEDDING_DIMENSION,
    )
    logger.info("created vector store %s (%s)", name, store["id"])
    return store["id"]


def _corpus_keys(client, bucket: str) -> list[str]:
    response = client.list_objects_v2(Bucket=bucket, Prefix=f"{CORPUS_S3_PREFIX}/")
    return [item["Key"] for item in response.get("Contents", [])]


def _seed_file(client, bucket: str, key: str, filename: str, ogx: OgxClient, store_id: str) -> str:
    content = client.get_object(Bucket=bucket, Key=key)["Body"].read()
    logger.info("uploading %s (%d bytes) to OGX", filename, len(content))
    file_id = ogx.upload_file(filename, content)
    ogx.attach_file(store_id, file_id, attributes={"filename": filename})
    return _wait_for_file(ogx, store_id, file_id, filename)


def _wait_for_file(ogx: OgxClient, store_id: str, file_id: str, filename: str) -> str:
    deadline = time.monotonic() + DEFAULT_WAIT_TIMEOUT_SECONDS
    while True:
        status = ogx.store_file_status(store_id, file_id)
        if status in (FILE_COMPLETED, FILE_FAILED):
            if status == FILE_FAILED:
                raise SeedError(f"OGX failed to ingest {filename} (file {file_id})")
            return status
        if time.monotonic() > deadline:
            raise SeedError(f"timed out waiting for {filename} (file {file_id})")
        time.sleep(POLL_INTERVAL_SECONDS)
