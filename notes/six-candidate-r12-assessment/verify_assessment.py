"""Verify unchanged reviewed inputs and seal the new R12 assessment records."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PUBLIC = (ROOT / "../../public/oro").resolve()
SEAL = HERE / "preservation.json"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git(*args, root=ROOT):
    return subprocess.check_output(["git", "-C", str(root), *args])


def check_inputs():
    before = json.loads((HERE / "before.json").read_text())
    assert git("branch", "--show-current").decode().strip() == "master"
    for row in before["original_files"]:
        assert sha((ROOT / row["path"]).read_bytes()) == row["sha256"], row["path"]
    for row in before["targets"]:
        data = (ROOT / row["source"]).read_bytes()
        assert data == (ROOT / row["artifact"]).read_bytes()
        assert len(data) == row["bytes"] and sha(data) == row["sha256"]
        policy = [node for node in ast.parse(data.decode()).body
                  if isinstance(node, ast.ClassDef) and node.name == "InferenceModelPolicy"]
        assert len(policy) == 1
        assert sha(ast.dump(policy[0], include_attributes=False).encode()) == row["model_policy_ast_sha256"]
    assert git("rev-parse", "HEAD", root=PUBLIC).decode().strip() == before["public_reference"]
    assert not git("status", "--porcelain", root=PUBLIC).strip()
    for name in ("build-check", "history-check"):
        assert json.loads((HERE / (name + ".json")).read_text())["returncode"] == 0
    structure = json.loads((HERE / "structure.json").read_text())
    assert (structure["candidate_count"], structure["distinct_normalized_architectures"],
            structure["pair_count"]) == (6, 6, 15)
    for family in ("single", "multi", "mixed"):
        assert (HERE / family / "report.md").is_file(), family
    return before


def records():
    prefix = str(HERE.relative_to(ROOT)) + "/"
    documents = {"notes/six-candidate-r12-update-plan.md", "notes/kevin-wesley-r12-feedback.md"}
    names = set(git("ls-files", "-z").decode().split("\0"))
    names.update(git("ls-files", "--others", "--exclude-standard", "-z").decode().split("\0"))
    return [{"path": name, "bytes": len(data), "sha256": sha(data)}
            for name in sorted(names)
            if name != str(SEAL.relative_to(ROOT)) and (name in documents or name.startswith(prefix))
            for data in [(ROOT / name).read_bytes()]]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--committed", action="store_true")
    args = parser.parse_args()
    before = check_inputs()
    files = records()
    if args.record:
        result = {"starting_commit": before["starting_commit"],
                  "reviewed_delivery": before["reviewed_delivery"],
                  "original_files_checked": len(before["original_files"]),
                  "all_original_bytes_unchanged": True,
                  "six_sources_and_artifacts_unchanged": True,
                  "model_policy_asts_unchanged": True,
                  "public_clean_and_pinned": True,
                  "scope": "Assessment, focused offline reproductions and next update plan only.",
                  "records": files}
        with SEAL.open("x") as handle:
            json.dump(result, handle, indent=2)
            handle.write("\n")
    else:
        result = json.loads(SEAL.read_text())
        assert result["records"] == files, "Assessment records changed after sealing"
    if args.committed:
        for row in files + [{"path": str(SEAL.relative_to(ROOT))}]:
            assert git("show", "HEAD:" + row["path"]) == (ROOT / row["path"]).read_bytes(), row["path"]
        assert not git("status", "--porcelain").strip(), "Working tree is not clean"
    print(json.dumps({"original_files_unchanged": len(before["original_files"]),
                      "assessment_records_checked": len(files),
                      "committed": args.committed, "six_candidates_unchanged": True}))


if __name__ == "__main__":
    main()
