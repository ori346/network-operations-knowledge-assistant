"""Fetch pre-built artifacts from the S4 bucket (CPU-path bootstrap).

On a fresh no-GPU cluster this pulls the once-trained fine-tuned student
model (pre-converted GGUF), pre-generated SDG outputs, and eval fixtures so
the full demo runs without reproducing the training pipeline.
"""

import logging
import os
from pathlib import Path

from bootstrap.s4 import S4Settings, file_md5_etag, remote_etag, s4_client

logger = logging.getLogger(__name__)

# S3 key -> default local destination (relative to ARTIFACTS_DIR).
DEFAULT_ARTIFACTS = {
    "models/gpt-oss-20b.gguf": "models/gpt-oss-20b.gguf",
    "sdg/sdg_output.jsonl": "data/sdg_output.jsonl",
    "evals/noc_questions.jsonl": "data/noc_questions.jsonl",
}


def fetch_artifacts(
    settings: S4Settings | None = None,
    artifacts: dict[str, str] | None = None,
    artifacts_dir: str | Path | None = None,
    client=None,
) -> dict[str, str]:
    """Download each artifact unless the local copy already matches.

    Returns a mapping of S3 key -> local path for everything present after
    the run. Existing files with matching content are skipped (idempotent).
    """
    settings = settings or S4Settings.from_env()
    artifacts = artifacts or DEFAULT_ARTIFACTS
    artifacts_dir = Path(artifacts_dir or os.environ.get("ARTIFACTS_DIR", "artifacts"))
    client = client or s4_client(settings)

    results: dict[str, str] = {}
    for key, relative_path in sorted(artifacts.items()):
        destination = artifacts_dir / relative_path
        if _already_current(client, settings.bucket, key, destination):
            logger.info("skip (up to date): %s", key)
        else:
            destination.parent.mkdir(parents=True, exist_ok=True)
            logger.info("fetching %s -> %s", key, destination)
            client.download_file(settings.bucket, key, str(destination))
        results[key] = str(destination)
    return results


def _already_current(client, bucket: str, key: str, destination: Path) -> bool:
    """True when the local file exists and matches the remote ETag."""
    if not destination.is_file():
        return False
    etag = remote_etag(client, bucket, key)
    if etag is None:
        logger.warning("missing in S4 (keeping any local copy): %s", key)
        return True
    return etag == file_md5_etag(destination)
