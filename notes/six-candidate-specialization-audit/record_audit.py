"""Bind read-only specialization findings and preserve the starting Git tree."""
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
START = "5599202efec1eb5f19e9c5d7e77cffa7372ab7c5"
DOC = ROOT / "notes/six-candidate-specialization-audit.md"


def git(*args: str, root: Path = ROOT) -> bytes:
    return subprocess.check_output(["git", "-C", str(root), *args])


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def save(name: str, obj) -> None:
    with (HERE / name).open("x", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
        f.write("\n")


def preservation() -> dict:
    rows = git("ls-tree", "-rz", START).split(b"\0")
    count = 0
    changed = []
    for row in rows:
        if not row:
            continue
        meta, name = row.split(b"\t", 1)
        mode, kind, expected = meta.decode().split()
        assert kind == "blob"
        path = ROOT / name.decode()
        try:
            data = str(path.readlink()).encode() if mode == "120000" else path.read_bytes()
            blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
            if blob != expected:
                changed.append(name.decode())
        except FileNotFoundError:
            changed.append(name.decode())
        count += 1
    public = ROOT.parents[1] / "public/oro"
    public_head = git("rev-parse", "HEAD", root=public).decode().strip()
    public_status = git("status", "--porcelain=v1", "--untracked-files=no", root=public).decode()
    assert not changed, changed
    assert public_head == "cded183d1f67b74677a2e5600734a5b1064f9e90" and not public_status
    assert git("branch", "--show-current").decode().strip() == "master"
    return {"starting_commit": START, "starting_tree": git("rev-parse", START + "^{tree}").decode().strip(),
            "authenticated_original_files": count, "changed_original_files": changed,
            "public_commit": public_head, "public_tracked_status": public_status}


def scope() -> dict:
    manifest = json.loads((ROOT / "miners/six-candidates.json").read_bytes())
    targets = []
    initial = "f85f1bc03d4b6a4bc97c2ea86907539f907003b3"
    for row in manifest["candidates"]:
        data = (ROOT / row["artifact"]).read_bytes()
        source = (ROOT / row["source"]["path"]).read_bytes()
        earlier = git("show", f"{initial}:{row['source']['path']}")
        assert data == source and sha(data) == row["source"]["sha256"] and len(data) < 900000
        targets.append({"family": row["family"], "slot": row["slot"],
                        "artifact": row["artifact"], "source": row["source"]["path"],
                        "identity": row["implementation_id"], "bytes": len(data), "sha256": sha(data),
                        "initial_independent_source_bytes": len(earlier),
                        "manifest_candidate_keys": sorted(row)})
    return {"starting_commit": START, "family_count": manifest["family_count"],
            "candidate_count": manifest["candidate_count"],
            "initial_independent_source_commit": initial,
            "implementation_history_since_initial": git("log", "--format=%H%x09%s", initial + ".." + START,
                                                         "--", "implementations").decode().splitlines(),
            "source_size_is_not_runtime_or_score_evidence": True, "targets": targets}


def files() -> list[Path]:
    return sorted([DOC] + [p for p in HERE.rglob("*") if p.is_file() and p.name != "manifest.json"])


def validation(paths: list[Path]) -> dict:
    result = {"python": 0, "json": 0, "markdown_links": 0}
    for path in paths:
        if path.suffix == ".py":
            ast.parse(path.read_bytes(), filename=str(path))
            result["python"] += 1
        if path.suffix == ".json":
            json.loads(path.read_bytes())
            result["json"] += 1
        if path.suffix == ".md":
            for dest in re.findall(r"\[[^\]]+\]\(([^)]+)\)", path.read_text()):
                if re.match(r"[a-z]+://", dest):
                    continue
                target = re.sub(r":\d+$", "", dest.split("#", 1)[0].strip("<>"))
                if not target:
                    continue
                resolved = (path.parent / target).resolve()
                assert resolved == HERE / "manifest.json" or resolved.exists(), (str(path), dest)
                result["markdown_links"] += 1
    return result


def main() -> None:
    preserved = preservation()
    if "--verify-only" in sys.argv:
        manifest_data = (HERE / "manifest.json").read_bytes()
        manifest = json.loads(manifest_data)
        for row in manifest["files"]:
            data = (ROOT / row["path"]).read_bytes()
            assert sha(data) == row["sha256"] and len(data) == row["bytes"], row["path"]
            if "--committed" in sys.argv:
                assert git("show", f"HEAD:{row['path']}") == data, row["path"]
        assert {r["path"] for r in manifest["files"]} == {str(p.relative_to(ROOT)) for p in files()}
        if "--committed" in sys.argv:
            assert git("show", f"HEAD:{(HERE / 'manifest.json').relative_to(ROOT)}") == manifest_data
        print(json.dumps({"preservation": preserved, "verified_new_files": len(manifest["files"]),
                          "committed": "--committed" in sys.argv}, indent=2))
        return
    assert git("rev-parse", "HEAD").decode().strip() == START
    assert not git("diff", "--name-only", START)
    save("scope.json", scope())
    save("preservation.json", preserved)
    paths = files()
    valid = validation(paths)
    save("manifest.json", {"starting_commit": START,
                           "scope": "New specialization audit evidence only; final Git commit binds this manifest itself.",
                           "validation": valid,
                           "files": [{"path": str(p.relative_to(ROOT)), "bytes": p.stat().st_size,
                                      "sha256": sha(p.read_bytes())} for p in paths]})
    print(json.dumps({"preservation": preserved, "new_files": len(paths), "validation": valid}, indent=2))


if __name__ == "__main__":
    main()
