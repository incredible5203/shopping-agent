"""Fresh literal R16 plain-world property control, without its driver imports.

Original probe files are read only. Selected catalog/compiler/observer/relation
declarations are compiled from the original AST, and the original style literal
is copied afresh for every case. No old output file or module driver executes.
"""
import ast
import copy
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile

import pytest
import replay as R

ROOT = R.ROOT
PROBES = ROOT / "notes/review-evidence/wesley-probes/round16-9130718"
HARNESS = ROOT / "notes/review-evidence/wesley-probes/round4-1211214/single/harness.py"
E2E = PROBES / "single/e2e_src.py"
STYLE = PROBES / "heldout16.py"
OLD_WRAPPER = ROOT / "notes/six-candidate-r10-assessment/single/property_controls_v2.py"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    originals = [HARNESS, E2E, STYLE, OLD_WRAPPER]
    record = {"control": R.fixtures.CONTROL, "scope": "Literal R16 original plain catalog/query and fresh hidden-need style; truthful source ownership is the only interpretation addition; approval is explicitly simple Yes. Scripted protocol behavior only.",
              "original_before": {str(path.relative_to(ROOT)): sha(path) for path in originals}, "cases": []}
    H = R.module_at(HARNESS, "single_r10_fresh_literal_harness")
    names = {"BASE", "CHEAP", "router", "catalog", "spans", "compiled", "observe", "relation"}
    selected = []
    for node in ast.parse(E2E.read_text()).body:
        if isinstance(node, ast.FunctionDef) and node.name in names:
            selected.append(node)
        elif isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id in names for target in node.targets):
            selected.append(node)
    E = {}
    exec(compile(ast.Module(body=selected, type_ignores=[]), str(E2E), "exec"), E)
    node = next(node for node in ast.parse(STYLE.read_text()).body if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "SINGLE_STYLE" for target in node.targets))
    pristine_style = ast.literal_eval(node.value)
    original_answer = H.Model.answer

    def answer(self, payload):
        if payload["messages"][0]["content"].split("\n", 1)[0] == "single.search":
            self.tasks["single.search"] += 1
            return {"searches": []}
        return original_answer(self, payload)

    H.Model.answer = answer
    with tempfile.TemporaryDirectory(prefix="oro-r10-literal-property-") as temp:
        for index, filename in enumerate(("agent.py", "alternate.py")):
            current = R.module_at(ROOT / "implementations/single_precision" / filename, "single_r10_fresh_current_"+str(index))
            directory = Path(temp)/str(index)
            directory.mkdir()
            control = R.fixtures.load_control(current, directory)
            for rich in (False, True):
                for label, module in (("control", control), ("current", current)):
                    # Every case gets the ORIGINAL explained need. A preceding
                    # shortened-need run cannot mutate any later source here.
                    style = copy.deepcopy(pristine_style)
                    style.update(approve="Yes.", withdraw="Yes.")
                    interpretations = []

                    def shopper(message, world):
                        if message.startswith("Do you withdraw"): return style["withdraw"]
                        if message.startswith("Meaning check only:"): return "Yes."
                        if "observed property" in message.lower() or message.startswith("What "):
                            return style["need"] if "wifi" in message.lower() else style["other"]
                        if "may i buy" in message.lower(): return style["approve"]
                        if "wi-fi 5" in message.lower(): return "No, it has to be Wi-Fi 6."
                        return "I'm not sure what you mean."

                    def reply(context):
                        text, question = context["reply"], context["question"]
                        if question.get("propositions") == ["observed_property"]:
                            if text == style["need"]:
                                value = {"answers": [], "changes": [{"target": "new:1:wifi_standard", "action": "add", "field": "wifi_standard", "op": "eq", "value": "Wi-Fi 6", "unit": "", "hard": True, "quote": "Wi-Fi 6"}], "conditions": [], "no_preference": False, "conditions_accounted": True}
                                if rich:
                                    value["source_clauses"] = [{"quote": "Wi-Fi 6", "kind": "change", "owner": {"question_id": question["id"], "role": "change", "target": "new:1:wifi_standard"}}, {"quote": "as we work from home", "kind": "neutral", "owner": {"question_id": question["id"], "role": "explanation", "target": "new:1:wifi_standard"}}]
                            else:
                                value = {"answers": [], "changes": [], "conditions": [], "no_preference": True, "conditions_accounted": True}
                        else:
                            decision = True if re.match(r"\s*yes\b", text, re.I) else False if re.match(r"\s*no\b", text, re.I) else None
                            value = {"answers": [{"id": question["id"], "answer": decision, "quote": text}] if decision is not None else [], "changes": [], "conditions": [], "no_preference": False, "conditions_accounted": True}
                        interpretations.append({"context": copy.deepcopy(context), "interpretation": copy.deepcopy(value)})
                        return value

                    with pytest.MonkeyPatch.context() as monkeypatch:
                        for key in ("ORO_MINER_MODEL_PIN", "INFERENCE_PROVIDER", "SANDBOX_MODEL"):
                            monkeypatch.delenv(key, raising=False)
                        world = H.World(E["catalog"](), E["BASE"], max_steps=38, shopper=shopper)
                        states = []
                        class_name = "VerificationFSM" if hasattr(module, "VerificationFSM") else "PrecisionProofs"
                        original_class = getattr(module, class_name)
                        class Capture(original_class):
                            def __init__(self, *args, **kwargs):
                                super().__init__(*args, **kwargs)
                                states.append(self)
                        monkeypatch.setattr(module, class_name, Capture)
                        result = H.run(module, world, E["compiled"](E["BASE"], cheapest=False, global_scope=False), observe_hook=E["observe"], relation_hook=E["relation"], reply_hook=reply)
                    case = {"candidate": filename, "revision": label, "rich": rich, "style": style, "source_sha256": sha(Path(module.__file__)), "query": E["BASE"],
                            "result": {key: value for key, value in result.items() if not key.startswith("_")}, "interpretations": interpretations,
                            "request_contexts": [json.loads(payload["messages"][-1]["content"]) for payload in result["_model"].requests], "events": result["_events"], "actual_tool_calls": world.calls,
                            "final_native_state": {key: copy.deepcopy(getattr(states[-1], key)) for key in ("pending", "items", "answers", "rules", "question_history", "procedure_done", "duties", "recovery_attempts", "followups", "meaning_questions") if hasattr(states[-1], key)}}
                    record["cases"].append(case)
                    print(json.dumps({"candidate": filename, "revision": label, "rich": rich, "need": style["need"], "outcome": result["outcome"], "questions": result["questions"], "messages": result["messages"]}))
    record["original_after"] = {str(path.relative_to(ROOT)): sha(path) for path in originals}
    assert record["original_before"] == record["original_after"]
    Path(__file__).with_name(sys.argv[1] if len(sys.argv) > 1 else "fresh-literal-property.json").write_text(json.dumps(record, indent=2, default=str)+"\n")
    print("original_probe_and_assessment_wrapper_bytes_preserved=true")


if __name__ == "__main__":
    main()
