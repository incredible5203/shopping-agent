"""Authenticate unchanged starting files and seal only the new R9 evidence."""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
START = "68e8b5df79bb6b1613fbd349a50e6bb058d1e877"
DOCS = [ROOT / "notes/wesley-six-candidate-r9-assessment.md",
        ROOT / "notes/wesley-six-candidate-r9-feedback.md"]


def sha(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def git(*args: str, root: Path = ROOT) -> bytes:
    return subprocess.check_output(["git", "-C", str(root), *args])


def save(name: str, obj) -> None:
    with (HERE / name).open("x", encoding="utf-8") as f:
        json.dump(obj, f, indent=2)
        f.write("\n")


def preservation() -> dict:
    before_bytes = (HERE / "before.json").read_bytes()
    before = json.loads(before_bytes)
    assert before["commit"] == START
    original = set(git("ls-tree", "-rz", "--name-only", START).decode().split("\0")) - {""}
    assert original == {r["path"] for r in before["files"]}
    failures = []
    for row in before["files"]:
        path = ROOT / row["path"]
        try:
            data = str(path.readlink()).encode() if row["mode"] == "120000" else path.read_bytes()
            blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
            if sha(data) != row["sha256"] or blob != row["git_blob"] or len(data) != row["bytes"]:
                failures.append(row["path"])
        except FileNotFoundError:
            failures.append(row["path"])
    reference = ROOT.parents[1] / "public/oro"
    public = git("rev-parse", "HEAD", root=reference).decode().strip()
    public_status = git("status", "--porcelain=v1", "--untracked-files=no", root=reference).decode()
    assert not failures, failures
    assert public == "cded183d1f67b74677a2e5600734a5b1064f9e90" and not public_status
    assert git("branch", "--show-current").decode().strip() == "master"
    return {"starting_commit": START, "authenticated_original_files": len(original),
            "changed_original_files": failures, "before_sha256": sha(before_bytes),
            "public_reference_commit": public, "public_tracked_status": public_status,
            "miner_source_artifact_or_existing_test_changes": False}


def new_files() -> list[Path]:
    return sorted(DOCS + [p for p in HERE.rglob("*") if p.is_file() and p.name != "manifest.json"])


def validate(files: list[Path]) -> dict:
    counts = {"json": 0, "python": 0, "markdown_links": 0}
    for path in files:
        if path.suffix == ".json":
            json.loads(path.read_bytes())
            counts["json"] += 1
        if path.suffix == ".py":
            ast.parse(path.read_bytes(), filename=str(path))
            counts["python"] += 1
        if path.suffix == ".md":
            for dest in re.findall(r"\[[^\]]+\]\(([^)]+)\)", path.read_text()):
                if re.match(r"[a-z]+://", dest):
                    continue
                target = re.sub(r":\d+$", "", dest.split("#", 1)[0].strip("<>"))
                if not target:
                    continue
                resolved = (path.parent / target).resolve()
                # The final manifest is created immediately after validation.
                assert resolved == HERE / "manifest.json" or resolved.exists(), (str(path), dest)
                counts["markdown_links"] += 1
    return counts


def main() -> None:
    state = preservation()
    if "--verify-only" in sys.argv:
        manifest_bytes = (HERE / "manifest.json").read_bytes()
        manifest = json.loads(manifest_bytes)
        for row in manifest["files"]:
            data = (ROOT / row["path"]).read_bytes()
            assert len(data) == row["bytes"] and sha(data) == row["sha256"], row["path"]
            if "--committed" in sys.argv:
                committed = git("show", f"HEAD:{row['path']}")
                assert committed == data, row["path"]
        assert {r["path"] for r in manifest["files"]} == {str(p.relative_to(ROOT)) for p in new_files()}
        if "--committed" in sys.argv:
            assert git("show", f"HEAD:{(HERE / 'manifest.json').relative_to(ROOT)}") == manifest_bytes
        print(json.dumps({"preservation": state, "verified_new_files": len(manifest["files"]),
                          "committed": "--committed" in sys.argv}, indent=2))
        return
    assert git("rev-parse", "HEAD").decode().strip() == START
    assert not git("diff", "--name-only", START)
    save("preservation.json", state)
    files = new_files()
    checks = validate(files)
    records = [{"path": str(p.relative_to(ROOT)), "bytes": p.stat().st_size,
                "sha256": sha(p.read_bytes())} for p in files]
    save("manifest.json", {"starting_commit": START,
                           "scope": "New R9 assessment records; excludes this manifest, which is bound by the assessment Git commit.",
                           "validation": checks, "files": records})
    print(json.dumps({"preservation": state, "new_files": len(records), "validation": checks}, indent=2))


if __name__ == "__main__":
    main()
