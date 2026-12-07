"""Content identity shared by checkpoint production, serving and promotion."""

import hashlib
import json
import re
from pathlib import Path, PurePosixPath

MANIFEST_NAME = "_manifest.json"
COMPLETE_MARKER = "_complete"
SHA256_PATTERN = re.compile(r"[0-9a-f]{64}")
COMMIT_PATTERN = re.compile(r"[0-9a-f]{40}")


def write_manifest(directory: Path) -> None:
    files = []
    for path in sorted(directory.rglob("*"), key=lambda entry: entry.as_posix()):
        if path == directory / MANIFEST_NAME:
            continue
        if path.is_file():
            if path.is_symlink():
                raise ValueError(f"checkpoint file cannot be a symlink: {path}")
            with path.open("rb") as source:
                digest = hashlib.file_digest(source, "sha256").hexdigest()
            files.append(
                {
                    "path": path.relative_to(directory).as_posix(),
                    "size": path.stat().st_size,
                    "sha256": digest,
                }
            )
    manifest = json.dumps({"schema_version": 1, "files": files}, sort_keys=True)
    (directory / MANIFEST_NAME).write_text(manifest + "\n", encoding="utf-8")


def read_manifest(payload: bytes) -> dict[str, tuple[int, str]]:
    manifest = json.loads(payload)
    if not isinstance(manifest, dict) or type(manifest.get("schema_version")) is not int:
        raise ValueError("unsupported checkpoint manifest")
    if manifest["schema_version"] != 1:
        raise ValueError("unsupported checkpoint manifest")
    if not isinstance(manifest.get("files"), list) or not manifest["files"]:
        raise ValueError("checkpoint manifest contains no files")
    files = {}
    for entry in manifest["files"]:
        if not isinstance(entry, dict):
            raise ValueError("checkpoint manifest file entry must be an object")
        name, size, digest = entry.get("path"), entry.get("size"), entry.get("sha256")
        if not isinstance(name, str) or not _safe_path(name) or name in files:
            raise ValueError("invalid or duplicate checkpoint manifest path")
        if type(size) is not int or size < 0:
            raise ValueError(f"invalid checkpoint size for {name}")
        if not isinstance(digest, str) or not SHA256_PATTERN.fullmatch(digest):
            raise ValueError(f"invalid checkpoint digest for {name}")
        files[name] = (size, digest)
    if list(files) != sorted(files):
        raise ValueError("checkpoint manifest files must be sorted")
    return files


def _safe_path(name: str) -> bool:
    path = PurePosixPath(name)
    return (
        name not in {"", ".", MANIFEST_NAME, COMPLETE_MARKER}
        and not path.is_absolute()
        and ".." not in path.parts
        and name == path.as_posix()
        and not any(character in name for character in ("\\", "\x00"))
    )
