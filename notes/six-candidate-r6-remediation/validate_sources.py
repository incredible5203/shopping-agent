"""Preflight all six standalone sources before committing build inputs."""
import argparse
import ast
import json
from pathlib import Path
import subprocess
import sys
import re

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import prepare_miners as build
import prepare_six_miners as six


def policy_ast(payload):
    tree = ast.parse(payload)
    return ast.dump(next(node for node in tree.body if isinstance(node, ast.ClassDef)
                         and node.name == "InferenceModelPolicy"), include_attributes=False)


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--label", default="source-preflight-final")
args = parser.parse_args()
assert re.fullmatch(r"[a-z0-9_-]+", args.label)
destination = OUT / (args.label + ".json")
assert not destination.exists(), "Preserve the previous preflight before a justified rerun."
rows = []
for family, descriptor in build.IMPLEMENTATIONS.items():
    for filename, expected in (("agent.py", descriptor["id"]),
                               ("alternate.py", six.ALTERNATE_IDS[family])):
        path = ROOT / "implementations" / family / filename
        payload = path.read_bytes()
        previous = subprocess.check_output(["git", "show", "cdfa78b946406d4d9f07f0a38734bb13f665d81a:" + str(path.relative_to(ROOT))], cwd=ROOT)
        assert six.literal(payload, "BUILD_FAMILY") == family
        assert six.literal(payload, "IMPLEMENTATION_ID") == expected
        assert policy_ast(payload) == policy_ast(previous)
        rows.append({"path": str(path.relative_to(ROOT)), "implementation_id": expected,
                     "preflight": build.preflight_source(payload),
                     "inference_policy": build.validate_model_contract(payload),
                     "inference_model_policy_ast_unchanged": True})
assert len(rows) == 6
assert len({row["preflight"]["sha256"] for row in rows}) == 6
report = {"valid": True, "scope": "Standalone source AST, size, entrypoint, family/identity and approved non-thinking model contract. No inference or archived-agent execution.", "candidates": rows}
destination.write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps({"valid": True, "candidates": 6,
                  "largest_source_bytes": max(row["preflight"]["bytes"] for row in rows)}))
