"""Seed a private evaluation store from an immutable S4 corpus manifest."""

import hashlib
import json
from pathlib import PurePosixPath

from common.s4 import parse_s3_uri

from bootstrap.docling_parse import parse_document, rag_chunks
from bootstrap.ogx import OgxClient
from bootstrap.seed_corpus import (
    SeedError,
    _chunk_tokenizer,
    _completed_filenames,
    _find_or_create_store,
    _seed_chunks,
)


def _verified_s4_bytes(client, uri: str, expected_sha256: str) -> bytes:
    bucket, key = parse_s3_uri(uri)
    with client.get_object(Bucket=bucket, Key=key)["Body"] as body:
        content = body.read()
    if hashlib.sha256(content).hexdigest() != expected_sha256:
        raise SeedError(f"corpus object digest mismatch: {uri}")
    return content


def _manifest_documents(client, uri: str, digest: str) -> list[dict]:
    manifest = json.loads(_verified_s4_bytes(client, uri, digest))
    if manifest["schema_version"] != 1 or not isinstance(manifest["documents"], list):
        raise SeedError("invalid evaluation corpus manifest schema")
    documents = manifest["documents"]
    if not documents:
        raise SeedError("evaluation corpus is empty")
    paths: set[str] = set()
    for entry in documents:
        path = PurePosixPath(entry["path"])
        if not path.parts or path.is_absolute() or ".." in path.parts or str(path) in paths:
            raise SeedError("evaluation corpus contains an invalid or duplicate document path")
        paths.add(str(path))
    return documents


def seed_eval_corpus(
    client, ogx: OgxClient, store_name: str, uri: str, digest: str, profile: dict
) -> None:
    documents = _manifest_documents(client, uri, digest)
    chunk_tokenizer = _chunk_tokenizer()
    store_id = _find_or_create_store(
        ogx,
        store_name,
        embedding_model=profile["embedding_model"],
        embedding_dimension=int(profile["embedding_dimension"]),
    )
    attached_files = ogx.list_store_files(store_id)
    attached = _completed_filenames(attached_files)
    expected: set[str] = set()
    for entry in documents:
        filename = entry["path"]
        content = _verified_s4_bytes(client, entry["uri"], entry["sha256"])
        chunks = rag_chunks(parse_document(filename, content), tokenizer=chunk_tokenizer)
        if not chunks:
            raise SeedError(f"no chunks for evaluation corpus document {filename}")
        expected.update(_seed_chunks(filename, chunks, ogx, store_id, attached))
    attachments = ogx.list_store_files(store_id)
    if len(attachments) != len(expected) or _completed_filenames(attachments) != expected:
        raise SeedError("evaluation corpus store has missing, duplicate or unexpected attachments")
