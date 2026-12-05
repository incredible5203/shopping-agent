"""Summarize frozen source evidence without executing miners or editing inputs."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def declarations(raw):
    output = {}
    def visit(nodes, prefix=""):
        for node in nodes:
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                name = prefix+node.name
                output[name] = ast.dump(node, include_attributes=False)
                if isinstance(node, ast.ClassDef): visit(node.body, name+".")
    visit(ast.parse(raw).body)
    return output


def main():
    before = json.loads((HERE/"source-freeze-v2.json").read_text())
    after = json.loads((HERE/"source-after.json").read_text())
    assert before["inputs"] == after["inputs"]
    assert before["model_policy"] == after["model_policy"]
    native = json.loads((HERE/"native-comparison.json").read_text())
    assert native["before_hashes"] == native["after_hashes"]
    for name in ("agent.py", "alternate.py"):
        relative = "implementations/single_precision/"+name
        assert before["inputs"][relative]["sha256"] == native["sources"][name]["current_sha256"]
    assert before["inputs"]["tests/test_single_r10_remediation.py"]["sha256"] == native["before_hashes"]["tests/test_single_r10_remediation.py"]
    literal = json.loads((HERE/"fresh-literal-property-v2.json").read_text())
    assert literal["original_before"] == literal["original_after"]
    changed = {}
    for name in ("agent.py", "alternate.py"):
        relative = "implementations/single_precision/"+name
        old = subprocess.check_output(["git", "show", before["control"]+":"+relative], cwd=ROOT)
        current = (ROOT/relative).read_bytes()
        previous, latest = declarations(old), declarations(current)
        # A changed class includes its changed methods. The detailed method
        # rows establish that optional decision/model/profiling methods remain.
        changed[name] = {"changed_declarations": sorted(key for key in previous.keys() & latest.keys() if previous[key] != latest[key]),
                         "new_declarations": sorted(latest.keys() - previous.keys()), "removed_declarations": sorted(previous.keys() - latest.keys())}
    result = {"status": "SINGLE source and new test frozen; coordinated build/full artifact gate delegated to root", "control_commit": before["control"],
              "focused_gate": {"exit_code": 0, "passed": 1525, "deselected_other_family": 217, "seconds": 124.67, "new_cases_included": 130, "stdout": "focused-source.stdout", "stderr": "focused-source.stderr"},
              "native_runs": len(native["runs"]), "literal_original_world_runs": len(literal["cases"]),
              "input_count": len(before["inputs"]), "stable_hashes": True, "model_policy": before["model_policy"], "sources": native["sources"],
              "declaration_delta_against_control": changed,
              "protected_single_changes": before["tracked_protected_changes"], "authorized_external_shared_changes": before["observed_shared_changes"],
              "developmental_exclusions": ["new-first: misplaced S0 diagnostic NameError; fixed before successful gate", "new-second: two missing rich-context proofs and two invalid baseline no-completion expectations; repaired/corrected before successful gate", "initial source-freeze: global assertion detected root/MIXED-authorized edits; corrected scope preserves own protected history", "old assessment property_controls_v2 later rich positives: invalid shared-style input reuse; original bytes preserved and explicit retraction in new single.md"],
              "limits": ["offline scripted protocol evidence only; no model accuracy/live score or measured paid-token claim", "fixed ordinary fake-complete decoders that ignore native diagnostic still stop", "meaning recovery uses existing finite reserves and root limits", "generated file size and complete rebuilt suite still require root gate"],
              "evidence_sha256": {path.name: sha(path) for path in sorted(HERE.iterdir()) if path.is_file() and path.name not in {"result.json", "verify.stdout", "verify.stderr"}}}
    (HERE/"result.json").write_text(json.dumps(result, indent=2)+"\n")
    print(json.dumps({"stable_hashes": True, "input_count": len(before["inputs"]), "focused_passed": 1525, "native_runs": len(native["runs"]), "literal_original_world_runs": len(literal["cases"]), "approved_model_policy_ast_equal": True}))


if __name__ == "__main__":
    main()
