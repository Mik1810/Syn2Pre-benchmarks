"""Locate and verify the bundled School 04 release before importing it."""
import hashlib
import json
from pathlib import Path
import sys

NOTEBOOK = Path(__file__).resolve().parents[1]
DATA = NOTEBOOK / "data"
SCHOOL = NOTEBOOK.parent / "engines" / "school04"
MANIFEST = Path(__file__).with_name("sha256.json")


def checksum(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def prepare():
    for name, digest in json.loads(MANIFEST.read_bytes()).items():
        base = NOTEBOOK if name.startswith("benchmark_support/") else SCHOOL
        if checksum(base / name) != digest:
            raise ValueError(f"Unexpected School 04 file: {name}")
    for folder in (NOTEBOOK, SCHOOL):
        path = str(folder)
        if path in sys.path:
            sys.path.remove(path)
        sys.path.insert(0, path)
