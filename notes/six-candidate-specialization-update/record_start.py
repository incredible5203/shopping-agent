"""Record immutable starting Git bindings before the authorized six-agent update."""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
START = "60a87941def714bf34c98b15005ea7e0083bbe3d"


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def main():
    assert git("rev-parse", "HEAD").decode().strip() == START
    rows = []
    for raw in git("ls-tree", "-rz", START).split(b"\0"):
        if not raw:
            continue
        meta, name = raw.split(b"\t", 1)
        mode, kind, blob = meta.decode().split()
        assert kind == "blob"
        rows.append({"path": name.decode(), "mode": mode, "git_blob": blob})
    manifest = json.loads(git("show", f"{START}:miners/six-candidates.json"))
    targets = []
    for row in manifest["candidates"]:
        source = row["source"]["path"]
        data = git("show", f"{START}:{source}")
        policy = next(n for n in ast.walk(ast.parse(data)) if isinstance(n, ast.ClassDef) and n.name == "InferenceModelPolicy")
        targets.append({"artifact": row["artifact"], "source": source,
                        "implementation_id": row["implementation_id"], "bytes": len(data),
                        "sha256": hashlib.sha256(data).hexdigest(),
                        "model_policy_ast_sha256": hashlib.sha256(ast.dump(policy, include_attributes=False).encode()).hexdigest()})
    record = {"starting_commit": START, "starting_tree": git("rev-parse", START + "^{tree}").decode().strip(),
              "scope": "Immutable Git starting inventory; family implementation may already be underway when recorded. Not a claimed pre-edit filesystem snapshot.",
              "original_files": rows, "targets": targets}
    with (HERE / "before.json").open("x") as f:
        json.dump(record, f, indent=2)
        f.write("\n")
    print(json.dumps({"starting_commit": START, "original_paths": len(rows), "targets": len(targets)}))


if __name__ == "__main__":
    main()
