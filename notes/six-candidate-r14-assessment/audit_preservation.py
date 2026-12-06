"""Verify that an assessment changed none of its original Git-bound inputs."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def git(*args: str, root: Path = ROOT) -> bytes:
    return subprocess.check_output(["git", "-C", str(root), *args])


def audit() -> dict:
    before = json.loads((HERE / "before.json").read_text())
    original = {row["path"] for row in before["original_files"]}
    for row in before["original_files"]:
        path = ROOT / row["path"]
        if path.is_symlink():
            data = os.readlink(path).encode()
            mode = "120000"
        else:
            data = path.read_bytes()
            mode = "100755" if path.stat().st_mode & stat.S_IXUSR else "100644"
        blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
        assert blob == row["git_blob"] and mode == row["mode"], row["path"]
    allowed = (
        "notes/six-candidate-r14-assessment/",
        "notes/six-candidate-r14-update-plan.md",
        "notes/kevin-r14-feedback.md",
    )
    visible = set(git("ls-files", "-z").decode().split("\0"))
    visible.update(git("ls-files", "--others", "--exclude-standard", "-z").decode().split("\0"))
    assert all(name.startswith(allowed[0]) or name in allowed[1:]
               for name in visible - original - {""})
    assert git("branch", "--show-current").decode().strip() == "master"
    for row in before["targets"]:
        source = (ROOT / row["source"]).read_bytes()
        artifact = (ROOT / row["artifact"]).read_bytes()
        assert source == artifact
        assert hashlib.sha256(source).hexdigest() == row["sha256"]
        assert len(source) == row["bytes"] < 900000
    public = Path(before["public"]["path"])
    assert git("rev-parse", "HEAD", root=public).decode().strip() == before["public"]["commit"]
    assert not git("status", "--porcelain", root=public).strip()
    return {
        "starting_commit": before["starting_commit"],
        "head_at_check": git("rev-parse", "HEAD").decode().strip(),
        "original_files_checked": len(original),
        "original_bytes_and_modes_unchanged": True,
        "six_source_artifact_pairs_unchanged": True,
        "model_and_native_policy_bytes_unchanged": True,
        "all_candidates_below_900000_utf8_bytes": True,
        "public_clean_and_pinned": True,
        "scope": "Assessment-only additions in the three allowed note destinations; all original files checked against immutable Git blobs.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    result = audit()
    if args.record:
        with (HERE / "preservation.json").open("x") as handle:
            json.dump(result, handle, indent=2)
            handle.write("\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
