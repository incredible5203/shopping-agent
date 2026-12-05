"""Bind stable family source/tests and verify protected tracked inputs."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
CONTROL = "91307180f1887677429de67a94ae1bb53b814b59"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).splitlines()


def signature(raw):
    node = next(row for row in ast.parse(raw).body if isinstance(row, ast.ClassDef) and row.name == "InferenceModelPolicy")
    return ast.dump(node, include_attributes=False)


def main():
    relative = {name for name in git("ls-files", "tests") if name.endswith(".py")}
    relative.update({"tests/test_single_r10_remediation.py", "AGENTS.md", "notes/six-candidate-r10-remediation/single/seal.py", "notes/six-candidate-r10-remediation/single/replay.py"})
    sources = ["implementations/single_precision/agent.py", "implementations/single_precision/alternate.py"]
    relative.update(sources)
    report = {"control": CONTROL, "head": git("rev-parse", "HEAD")[0], "inputs": {}, "model_policy": {},
              "tracked_protected_changes": git("diff", "--name-only", "--", "tests/test_single*.py", "notes/six-candidate-r10-assessment/single"),
              "observed_shared_changes": git("diff", "--name-only", "--", "tests", "prepare_miners.py", "prepare_six_miners.py"),
              "shared_change_authority": "Root confirmed its primary/alternate version-selector edits and MIXED worker's identity-only old test update. This SINGLE worker did not edit those paths; root checks their exact transformations."}
    assert not report["tracked_protected_changes"]
    for name in sorted(relative):
        raw = (ROOT/name).read_bytes()
        report["inputs"][name] = {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}
    for name in sources:
        raw = (ROOT/name).read_bytes()
        old = subprocess.check_output(["git", "show", CONTROL+":"+name], cwd=ROOT)
        current = signature(raw)
        report["model_policy"][name] = {"equal_control": current == signature(old), "ast_sha256": hashlib.sha256(current.encode()).hexdigest()}
        assert report["model_policy"][name]["equal_control"]
    output = Path(__file__).with_name(sys.argv[1])
    output.write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps({"output": str(output.relative_to(ROOT)), "input_count": len(relative), "protected_changes": [], "model_policy_equal_control": True}))


if __name__ == "__main__":
    main()
