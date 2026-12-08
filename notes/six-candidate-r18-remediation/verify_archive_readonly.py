"""Verify unchanged winner bytes without replacing the historical report.

The legacy link verifier predates local file:line links. Validate that narrow
syntax by checking the real UTF-8 file and line bounds; all other links retain
the original existence check. Winner source is read as data, never imported.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
import re
import runpy

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
ORIGINAL = ROOT / "winners/verification.json"
OUTPUT = HERE / "archive-verification.json"


def main():
    original = ORIGINAL.read_bytes()
    assert not OUTPUT.exists()
    write_text, exists = Path.write_text, Path.exists
    line_links = []

    def redirected(path, data, *args, **kwargs):
        assert path.resolve() == ORIGINAL.resolve(), "Unexpected archive verifier write"
        with OUTPUT.open("x", encoding=kwargs.get("encoding") or "utf-8") as handle:
            return handle.write(data)

    def addressed_exists(path):
        if exists(path):
            return True
        match = re.fullmatch(r"(.+):([1-9][0-9]*)", str(path))
        if not match:
            return False
        source = Path(match[1])
        if not source.is_file():
            return False
        try:
            valid = int(match[2]) <= len(source.read_text(encoding="utf-8").splitlines())
        except (OSError, UnicodeError):
            return False
        if valid:
            line_links.append(str(path))
        return valid

    Path.write_text, Path.exists = redirected, addressed_exists
    try:
        runpy.run_path(str(ROOT / "winners/verify_archive.py"), run_name="__main__")
    finally:
        Path.write_text, Path.exists = write_text, exists
    assert ORIGINAL.read_bytes() == original
    print("Validated file:line links: " + str(len(line_links)))
    print("Preserved original archive report SHA-256 " + hashlib.sha256(original).hexdigest())


if __name__ == "__main__":
    main()
