"""Create or verify an authenticated manifest for this update's final records."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUTPUT = HERE / "records-manifest.json"


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def files():
    before = json.loads((HERE / "before.json").read_text())
    old = {row["path"]: row["git_blob"] for row in before["original_files"]}
    names = set(git("ls-files", "-z").decode().split("\0"))
    names.update(git("ls-files", "--others", "--exclude-standard", "-z").decode().split("\0"))
    rows = []
    for name in sorted(names - {"", str(OUTPUT.relative_to(ROOT))}):
        path = ROOT / name
        data = path.read_bytes()
        blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
        if name not in old or old[name] != blob:
            rows.append({"path": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    return rows


def validate_final_gates():
    for stage in ("common", "final"):
        label = "common-artifact-suite-tests-2.json" if stage == "common" else "final-artifact-suite-tests.json"
        report = json.loads((HERE / label).read_text())
        assert report["returncode"] == 0
        assert report["before"] == report["after"], stage + " artifact inputs changed during tests"
    common = json.loads((HERE / "common-checkpoint.json").read_text())
    final = json.loads((HERE / "final-checkpoint.json").read_text())
    assert len(common["targets"]) == len(final["targets"]) == 6
    assert common["starting_commit"] == final["starting_commit"]
    comparison = json.loads((HERE / "matrix-comparison.json").read_text())
    assert len(comparison["cells"]) == 36
    for label in ("matrix-common-2.json", "matrix-final.json"):
        matrix = json.loads((HERE / label).read_text())
        assert len(matrix["results"]) == 576
    subprocess.check_call(["python3", str(HERE / "checkpoint.py"), "final"], cwd=ROOT)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument("--committed", action="store_true")
    args = parser.parse_args()
    validate_final_gates()
    rows = files()
    if args.verify_only:
        record = json.loads(OUTPUT.read_text())
        assert rows == record["files"], "New or changed task records after final seal"
    else:
        if OUTPUT.exists():
            raise SystemExit("Refusing to overwrite an existing final record manifest")
        record = {"starting_commit": json.loads((HERE / "before.json").read_text())["starting_commit"],
                  "built_from_commit": json.loads((ROOT / "miners/six-candidates.json").read_text())["source_commit"],
                  "scope": "All new tracked/unignored task files and changed original files; manifest self-binding is supplied by its Git commit.",
                  "files": rows}
        with OUTPUT.open("x") as handle:
            json.dump(record, handle, indent=2)
            handle.write("\n")
    if args.committed:
        for row in record["files"] + [{"path": str(OUTPUT.relative_to(ROOT))}]:
            assert git("show", "HEAD:" + row["path"]) == (ROOT / row["path"]).read_bytes(), "Uncommitted sealed input: " + row["path"]
        assert not git("status", "--porcelain").strip(), "Working tree is not clean"
    print(json.dumps({"records_checked": len(rows), "committed": args.committed, "six_candidates": True}))


if __name__ == "__main__":
    main()
