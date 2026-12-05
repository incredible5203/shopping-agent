"""Offline native-entrypoint evidence, using isolated R10 fixtures per run.

Run from private/oro with the same dependencies as pytest. This records scripted
protocol behavior, not provider/model accuracy or a live competition score.
"""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests"))
import test_single_r10_remediation as fixtures


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def module_at(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def policy_ast(raw):
    tree = ast.parse(raw)
    return ast.dump(next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "InferenceModelPolicy"), include_attributes=False)


CASES = [
    ("ordinary_money_inclusive", "money", {}),
    ("ordinary_money_strict_equal", "money", {"strict": True}),
    ("ordinary_money_around", "money", {"source": "My budget is around 100 credits", "price": 99}),
    ("unchanged_fake_complete", "money", {"repair": "unchanged"}),
    ("mismatched_amount", "money", {"repair": "amount"}),
    ("independent_missing_duty", "money", {"tail": " Include a spare cable."}),
    ("finishing_reserve", "money", {"limit": 1}),
    ("permission_scoped_readback", "dialogue", {}),
    ("permission_opposite", "dialogue", {"follow": "No, that was a new request."}),
    ("permission_independent_tail", "dialogue", {"text": "Sure, you're good to go. Include a spare cable.", "follow": "No, keep that condition.", "questions": 4}),
    ("legacy_causal_context", "dialogue", {"kind": "explanation", "text": "Premium, as we work from home."}),
    ("rich_causal_context", "dialogue", {"kind": "explanation", "text": "Premium, as we work from home.", "rich": True}),
    ("rich_renamed_context", "dialogue", {"kind": "explanation", "text": "Premium, since I study at the office.", "rich": True, "field": "finish"}),
    ("rich_independent_object", "dialogue", {"kind": "explanation", "text": "Premium, as we work from home with a spare cable.", "rich": True, "follow": "No, keep that condition.", "questions": 4}),
    ("rich_wrong_question", "dialogue", {"kind": "explanation", "text": "Premium, as we work from home.", "rich": True, "ownership": "question", "follow": "No, keep that condition.", "questions": 4}),
    ("legacy_context_opposite", "dialogue", {"kind": "explanation", "text": "Premium, as we work from home.", "follow": "No, that was a new request."}),
    ("scoped_withdrawal_context", "dialogue", {"kind": "explanation", "text": "Premium, personal context.", "follow": "Yes, withdraw it — that was just context."}),
    ("withdrawal_independent_tail", "dialogue", {"kind": "explanation", "text": "Premium, personal context.", "follow": "Yes, withdraw it. Include a spare cable."}),
]


def main():
    source_paths = [ROOT / "implementations/single_precision" / name for name in ("agent.py", "alternate.py")]
    watched = source_paths + [ROOT / "tests/test_single_r10_remediation.py", Path(__file__).resolve()]
    report = {"control_commit": fixtures.CONTROL, "head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(), "network": False,
              "scope": "Independent native entrypoint runs with scripted, source-role-aware evidence adapters; no model accuracy or live score inference.",
              "before_hashes": {str(path.relative_to(ROOT)): sha(path) for path in watched}, "sources": {}, "runs": []}
    with tempfile.TemporaryDirectory(prefix="oro-single-r10-control-") as temp:
        for index, source in enumerate(source_paths):
            current = module_at(source, "single_r10_evidence_"+str(index))
            directory = Path(temp)/str(index)
            directory.mkdir()
            control = fixtures.load_control(current, directory)
            old_raw = (directory/source.name).read_bytes()
            report["sources"][source.name] = {"current_sha256": sha(source), "control_sha256": hashlib.sha256(old_raw).hexdigest(), "bytes": source.stat().st_size,
                                            "approved_model_policy_ast_equal": policy_ast(source.read_bytes()) == policy_ast(old_raw)}
            for case, kind, options in CASES:
                for label, module in (("control", control), ("current", current)):
                    with pytest.MonkeyPatch.context() as monkeypatch:
                        for key in ("ORO_MINER_MODEL_PIN", "INFERENCE_PROVIDER"):
                            monkeypatch.delenv(key, raising=False)
                        method = fixtures.money_case if kind == "money" else fixtures.dialogue_case
                        world, client, events = method(module, monkeypatch, **options)
                        contexts = [json.loads(payload["messages"][-1]["content"]) for payload in client.requests]
                        report["runs"].append({"candidate": source.name, "revision": label, "case": case, "fixture_options": options,
                                               "query": world.query, "purchases": world.purchases, "shopper_messages": world.reply_count,
                                               "tool_calls": world.calls, "request_contexts": contexts, "inference_calls": len(client.requests), "events": events})
                        print(json.dumps({"candidate": source.name, "revision": label, "case": case, "buy": bool(world.purchases), "messages": world.reply_count, "calls": len(world.calls)}, sort_keys=True))
    report["after_hashes"] = {str(path.relative_to(ROOT)): sha(path) for path in watched}
    assert report["before_hashes"] == report["after_hashes"]
    assert all(value["approved_model_policy_ast_equal"] for value in report["sources"].values())
    output = Path(__file__).with_name("native-comparison.json")
    output.write_text(json.dumps(report, indent=2, default=str)+"\n")
    print("stable_source_and_fixture_hashes=true")


if __name__ == "__main__":
    main()
