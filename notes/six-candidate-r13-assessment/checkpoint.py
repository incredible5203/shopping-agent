"""Verify that this assessment changes no original tracked repository bytes."""
from __future__ import annotations

import ast
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def main():
    before = json.loads((HERE / "before.json").read_text())
    for row in before["original_files"]:
        path = ROOT / row["path"]
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode):
            data, mode = os.readlink(path).encode(), "120000"
        else:
            assert stat.S_ISREG(info.st_mode), row["path"]
            data = path.read_bytes()
            mode = "100755" if info.st_mode & 0o111 else "100644"
        digest = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
        assert (len(data), digest, mode) == (row["bytes"], row["git_blob"], row["mode"]), row["path"]
    for target in before["targets"]:
        source, artifact = ROOT / target["source"], ROOT / target["artifact"]
        data = source.read_bytes()
        assert data == artifact.read_bytes() and len(data) < 900000
        assert hashlib.sha256(data).hexdigest() == target["sha256"]
        policy = next(node for node in ast.parse(data).body
                      if isinstance(node, ast.ClassDef) and node.name == "InferenceModelPolicy")
        assert hashlib.sha256(ast.dump(policy, include_attributes=False).encode()).hexdigest() == target["model_policy_ast_sha256"]
    public = ROOT.parents[1] / "public/oro"
    assert subprocess.check_output(["git", "-C", str(public), "rev-parse", "HEAD"], text=True).strip() == before["public_reference"]
    assert not subprocess.check_output(["git", "-C", str(public), "status", "--porcelain"], text=True).strip()
    assert git("branch", "--show-current").decode().strip() == "master"
    print(json.dumps({"starting_commit": before["starting_commit"],
                      "original_files_unchanged": len(before["original_files"]),
                      "six_sources_artifacts_policies_unchanged": True,
                      "public_clean_and_pinned": True, "branch": "master"}))


if __name__ == "__main__":
    main()
