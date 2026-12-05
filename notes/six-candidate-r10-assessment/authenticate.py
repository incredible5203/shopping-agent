"""Create-only original-byte authentication for the round-ten assessment."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import stat
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def original_files():
    rows = []
    for entry in git("ls-files", "--stage", "-z").decode().split("\0"):
        if not entry:
            continue
        metadata, name = entry.split("\t", 1)
        mode, blob, stage = metadata.split()
        assert stage == "0"
        path = ROOT / name
        data = path.read_bytes()
        actual = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
        actual_mode = "100755" if path.stat().st_mode & stat.S_IXUSR else "100644"
        assert actual == blob and actual_mode == mode, "Original local edit: " + name
        rows.append({"path": name, "git_blob": blob, "mode": mode,
                     "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    return rows


def targets():
    result = []
    manifest = json.loads((ROOT / "miners/six-candidates.json").read_text())
    for row in manifest["candidates"]:
        source = ROOT / row["source"]["path"]
        artifact = ROOT / row["artifact"]
        data = source.read_bytes()
        assert data == artifact.read_bytes() and 0 < len(data) < 900000
        result.append({"identity": row["implementation_id"], "source": str(source.relative_to(ROOT)),
                       "artifact": row["artifact"], "bytes": len(data),
                       "sha256": hashlib.sha256(data).hexdigest()})
    assert len(result) == 6
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("before", "after"))
    args = parser.parse_args()
    if args.stage == "before":
        record = {"review_commit": git("rev-parse", "HEAD").decode().strip(),
                  "reviewed_delivery": git("rev-parse", "9130718").decode().strip(),
                  "branch": git("branch", "--show-current").decode().strip(),
                  "original_files": original_files(), "targets": targets()}
        assert record["branch"] == "master"
    else:
        before = json.loads((HERE / "before.json").read_text())
        for row in before["original_files"]:
            path = ROOT / row["path"]
            data = path.read_bytes()
            mode = "100755" if path.stat().st_mode & stat.S_IXUSR else "100644"
            assert hashlib.sha256(data).hexdigest() == row["sha256"] and mode == row["mode"], row["path"]
        assert targets() == before["targets"]
        record = {"review_commit": before["review_commit"],
                  "original_files_checked": len(before["original_files"]),
                  "all_original_bytes_and_modes_preserved": True,
                  "all_six_source_artifact_pairs_unchanged": True, "targets": targets()}
    with (HERE / (args.stage + ".json")).open("x") as handle:
        json.dump(record, handle, indent=2)
        handle.write("\n")
    print(json.dumps({"stage": args.stage, "files": len(record.get("original_files", [])) or record["original_files_checked"], "targets": 6}))


if __name__ == "__main__":
    main()
