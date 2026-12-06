"""Run the unchanged archive verifier, redirecting its sole report to this repair."""
from __future__ import annotations

import hashlib
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
ORIGINAL = ROOT / "winners/verification.json"
OUTPUT = HERE / "archive-verification.json"
WRITE_TEXT = Path.write_text


def main():
    original = ORIGINAL.read_bytes()
    assert not OUTPUT.exists()

    def redirected(path, data, *args, **kwargs):
        assert path.resolve() == ORIGINAL.resolve(), "Unexpected archive verifier write"
        with OUTPUT.open("x", encoding=kwargs.get("encoding") or "utf-8") as handle:
            return handle.write(data)

    Path.write_text = redirected
    try:
        runpy.run_path(str(ROOT / "winners/verify_archive.py"), run_name="__main__")
    finally:
        Path.write_text = WRITE_TEXT
    assert ORIGINAL.read_bytes() == original
    print("Preserved original archive report SHA-256 " + hashlib.sha256(original).hexdigest())


if __name__ == "__main__":
    main()
