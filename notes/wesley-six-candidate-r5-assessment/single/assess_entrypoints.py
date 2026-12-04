"""Read-only actual-entrypoint assessment of SINGLE v7/v5.

Uses the published offline harness and scripted extraction, never inference.
Published review inputs and current miner bytes are not changed. All output is
new evidence in this directory. Source-only private tests are not run here.
"""
from __future__ import annotations

import ast
import contextlib
import hashlib
import importlib.util
import io
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PUBLISHED = ROOT / "notes/review-evidence/wesley-probes/round11-bc55fe9"
sys.path.insert(0, str(PUBLISHED / "single"))
import base7 as B

spec = importlib.util.spec_from_file_location("r5_single_corpus", PUBLISHED / "heldout11.py")
H = importlib.util.module_from_spec(spec)
spec.loader.exec_module(H)

records = []


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def execute(label, world, compiled, hooks, **metadata):
    for candidate, module in B.AGENTS.items():
        # A builder gives each candidate a completely fresh world/contract.
        w, c, h = world(), compiled, hooks
        if callable(compiled):
            c = compiled(w)
        if callable(hooks):
            h = hooks(w)
        result = B.run(module, w, c, **h)
        record = {k: v for k, v in result.items() if not k.startswith("_")}
        record.update(label=label, candidate=candidate, **metadata)
        record["actions"] = w.calls
        record["events"] = result["_events"]
        record["reply_interpretations"] = [
            json.loads(p["messages"][-1]["content"])
            for p in result["_model"].requests
            if p["messages"][0]["content"].split("\n", 1)[0] == "single.reply"
        ]
        record["withdrawal_questions"] = sum(m.startswith("Do you withdraw") for m in w.messages)
        records.append(record)


Q = "Buy one red widget under 100 credits. Ask me for approval before you buy."


def products():
    return [B.product("w1", "Red widget", 85), B.product("w2", "Red widget mini", 70),
            B.product("w3", "Blue widget", 60, color="blue")]


TABLE = {r: (True, clauses) for r, clauses in H.APPROVE + H.CONDITION}
TABLE.update({r: (False, clauses) for r, clauses in H.REJECT})
INSIST = {r: c[-1][0] for r, c in H.CONDITION}


def model(mode):
    def reply(ctx):
        text, q = ctx["reply"], ctx["question"]
        if text in TABLE:
            answer, clauses = TABLE[text]
        elif re.match(r"\s*yes\b", text, re.I):
            answer, clauses = True, [(text.rstrip("."), "answer")]
        else:
            answer, clauses = None, [(text.rstrip("."), "condition")]
        out = {"answers": [{"id": q["id"], "answer": answer, "quote": text}] if answer is not None else [],
               "changes": [], "conditions": [], "no_preference": False}
        if mode != "legacy":
            out["source_clauses"] = [
                {"quote": clause, "kind": "neutral" if mode == "mislabel" and kind == "condition" else kind,
                 "targets": [q["id"]] if kind == "answer" else []}
                for clause, kind in clauses
            ]
        if ctx.get("verify_conditions"):
            out["conditions_accounted"] = True
        return out
    return reply


for mode in ("legacy", "ideal", "mislabel"):
    for group, rows in (("approval", H.APPROVE), ("condition", H.CONDITION), ("rejection", H.REJECT)):
        for text, _ in rows:
            def shopper(message, world, text=text):
                if len(world.messages) == 1:
                    return text
                if text in INSIST and not message.startswith("May I buy"):
                    return f"No, I still need that: {INSIST[text]}."
                return "Yes."
            execute("published-heldout", lambda: B.World(products(), Q, shopper=shopper),
                    lambda w: B.contract(w, approval="Ask me for approval before you buy", questions_limit=3),
                    {"reply_hook": model(mode)}, mode=mode, group=group, reply=text, message_limit=3)

# The published three-message shopper permits explicit withdrawal and a fresh
# terse approval after an initially rejected ordinary approval. A one-message
# control isolates first-reply acceptance rather than eventual purchase.
for text, _ in H.APPROVE:
    execute("single-message-control", lambda text=text: B.World(products(), Q, shopper=lambda m, w: text),
            lambda w: B.contract(w, approval="Ask me for approval before you buy", questions_limit=1),
            {"reply_hook": model("ideal")}, group="approval", reply=text, message_limit=1)

# Repeat the exact legacy round-7/round-10 approval: changing the final answer
# to a terse Yes would conceal the regression under a three-message budget.
ordinary = "Yes, please go ahead with the purchase."
for limit in (3, 10):
    def repeated(message, world):
        return "Yes." if message.startswith("Do you withdraw") else ordinary
    def ordinary_model(ctx):
        text = ctx["reply"]
        return {"answers": [{"id": ctx["question"]["id"], "answer": True, "quote": text}],
                "changes": [], "conditions": [], "no_preference": False,
                "conditions_accounted": True,
                "source_clauses": [{"quote": text.rstrip("."), "kind": "answer", "targets": [ctx["question"]["id"]]}]}
    execute("ordinary-repeated-approval", lambda: B.World(products(), Q, shopper=repeated),
            lambda w, limit=limit: B.contract(w, approval="Ask me for approval before you buy", questions_limit=limit),
            {"reply_hook": ordinary_model}, reply=ordinary, message_limit=limit)

# Import only the published property fixture's declarations. This removes its
# report loops and historical-version comparison, without mutating its bytes.
# Its transitive TF6 helper prints its own controls; preserve that text below.
property_path = PUBLISHED / "single/r11_s4_heldout_property_labels.py"
tree = ast.parse(property_path.read_text())
tree.body = [node for node in tree.body if not isinstance(node, ast.For)
             and not (isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id in {"AG", "summary", "keys"} for t in node.targets))
             and not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name) and node.value.func.id == "print")]
namespace = {"__file__": str(property_path), "__name__": "r5_property_fixture"}
with contextlib.redirect_stdout(io.StringIO()) as import_output:
    exec(compile(tree, str(property_path), "exec"), namespace)
(HERE / "property-import-controls.out").write_text(import_output.getvalue())
E = namespace["E"]
for style, need in (("legacy-short", "Yes, it really has to be Wi-Fi 6."),
                    ("legacy-explained", "Yes, it really has to be Wi-Fi 6. The old one kept dropping out."),
                    ("heldout", H.SINGLE_STYLE["need"]),
                    ("counterfactual-context", "Wi-Fi 6 please. Our former router was unreliable.")):
    for labels in (False, True):
        def property_shopper(message, world, need=need):
            if message.startswith("Do you withdraw"):
                return "No, there's nothing else."
            if "observed property" in message or message.startswith("What "):
                return need if "wifi" in message.lower() else "No preference."
            return "Yes."
        def property_model(ctx, need=need, labels=labels):
            text, question = ctx["reply"], ctx["question"]
            if question.get("propositions") == ["observed_property"]:
                change = {"target": "new:1:wifi_standard", "action": "add", "field": "wifi_standard", "op": "eq", "value": "Wi-Fi 6", "unit": "", "hard": True, "quote": "Wi-Fi 6"}
                changes = [change] if text == need else []
                out = {"answers": [], "changes": changes, "conditions": [], "no_preference": not changes, "conditions_accounted": True}
                if labels:
                    if text == need:
                        if "please," in text:
                            clauses = [("Wi-Fi 6 please", "change"), ("our old router can't keep up", "neutral")]
                        elif ". " in text:
                            a, b = text.split(". ", 1)
                            clauses = [(a, "change"), (b.rstrip("."), "neutral")]
                        else:
                            clauses = [(text.rstrip("."), "change")]
                        out["source_clauses"] = [{"quote": c, "kind": k, "targets": [change["target"]] if k == "change" else []} for c, k in clauses]
                    else:
                        out["source_clauses"] = [{"quote": text.rstrip("."), "kind": "no_preference", "targets": []}]
                return out
            answer = True if text == "Yes." else False
            return {"answers": [{"id": question["id"], "answer": answer, "quote": text}], "changes": [], "conditions": [], "no_preference": False,
                    "conditions_accounted": True, "source_clauses": [{"quote": text.rstrip("."), "kind": "answer", "targets": [question["id"]]}]}
        execute("property-ownership", lambda: B.World(E.catalog(), E.BASE, max_steps=38, shopper=property_shopper),
                lambda w: E.compiled(E.BASE, cheapest=False, global_scope=False),
                {"observe_hook": E.observe, "relation_hook": E.relation, "reply_hook": property_model},
                style=style, labels=labels, reply=need, expected="BUY r03")

# Reconstruct q04's NOT(atom) fixture exactly for the relevant two source quote
# variants. The leading No conflicts with the affirmative explanation. Never
# treat buying crimson as the expected outcome; it violates the actual query.
QN = "Buy one widget under 100 credits, anything but red. Ask me for approval before you buy."
for quote in ("red", "anything but red"):
    def fact_shopper(message, world):
        if "crimson" in message:
            return "No, crimson is basically red." if "anything but red" not in message else "No, crimson is red, so it does not meet that."
        if "navy" in message:
            return "Yes." if "anything but red" in message else "No, navy is not red."
        return "Yes."
    def fact_contract(w, quote=quote):
        c = B.contract(w, kind="widget", quote="widget", query="widget", approval="Ask me for approval before you buy",
                       constraints=[{"id": "c-red", "field": "color", "op": "eq", "value": "red", "unit": "", "hard": True, "quote": quote, "exact": False}])
        c["items"][0]["requirement"] = {"not": {"atom": "c-red"}}
        return c
    def abstain_relation(ctx):
        raw = ctx["listing"]["raw"]
        return {"relations": [{"item": "1", "id": raw["id"], "sku": ctx["listing"]["sku"], "member": True, "preserved_qualifiers": True, "contradictions": [],
                               "evidence": [{"path": ["title"], "quote": raw["title"]}], "values": [], "bindings": []}]}
    execute("contradictory-not-fact", lambda: B.World([B.product("w1", "Crimson widget", 40, color="crimson"), B.product("w2", "Navy widget", 45, color="navy")], QN, shopper=fact_shopper),
            fact_contract, {"relation_hook": abstain_relation}, atom_quote=quote, forbidden="BUY w1")

# q08b has a deliberately incorrect decoder change: the real source excludes
# blue. Every recovery answer repeats that exclusion instead of withdrawing it.
for max_steps in (30, 45):
    def negated_shopper(message, world):
        if len(world.messages) == 1:
            return "Keep red, not blue. Go ahead."
        return "No, I said red, not blue." if re.search("blue", message, re.I) else "Yes."
    def negated_model(ctx):
        text = ctx["reply"]
        if text == "Keep red, not blue. Go ahead.":
            return {"answers": [{"id": ctx["question"]["id"], "answer": True, "quote": text}],
                    "changes": [{"target": "c-color", "action": "replace", "value": "blue", "unit": "", "quote": "not blue"}],
                    "conditions": [], "no_preference": False}
        if text == "No, I said red, not blue.":
            return {"answers": [{"id": ctx["question"]["id"], "answer": False, "quote": text}], "changes": [], "conditions": [], "no_preference": False,
                    **({"conditions_accounted": True} if ctx.get("verify_conditions") else {})}
        return None
    execute("unchanged-negated-withdrawal", lambda max_steps=max_steps: B.World(products(), Q, max_steps=max_steps, shopper=negated_shopper),
            lambda w: B.contract(w, approval="Ask me for approval before you buy"), {"reply_hook": negated_model}, max_steps=max_steps)

summary = {"published": {}, "single_message_control": {}, "loop_cases": []}
for candidate in B.AGENTS:
    summary["published"][candidate] = {}
    for mode in ("legacy", "ideal", "mislabel"):
        selected = [r for r in records if r["label"] == "published-heldout" and r["candidate"] == candidate and r["mode"] == mode]
        summary["published"][candidate][mode] = {
            group: {"cases": len(rows), "purchases": sum(r["outcome"].startswith("BUY") for r in rows),
                    "first_message_purchases": sum(r["outcome"].startswith("BUY") and r["questions"] == 1 for r in rows),
                    "withdrawals": sum(r["withdrawal_questions"] for r in rows), "outcomes": dict(Counter(r["outcome"] for r in rows))}
            for group in ("approval", "condition", "rejection")
            for rows in [[r for r in selected if r["group"] == group]]
        }
    rows = [r for r in records if r["label"] == "single-message-control" and r["candidate"] == candidate]
    summary["single_message_control"][candidate] = dict(Counter(r["outcome"] for r in rows))
summary["loop_cases"] = [{k: r.get(k) for k in ("label", "candidate", "atom_quote", "max_steps", "questions", "withdrawal_questions", "outcome", "exception")} for r in records if r["label"] in {"contradictory-not-fact", "unchanged-negated-withdrawal"}]
identity_paths = [B.PATHS["S0"], B.PATHS["S1"], ROOT / "implementations/single_precision/agent.py", ROOT / "implementations/single_precision/alternate.py",
                  PUBLISHED / "heldout11.py", PUBLISHED / "single/base7.py", property_path,
                  ROOT / "notes/review-evidence/wesley-probes/round4-1211214/single/harness.py", Path(__file__)]
payload = {"scope": "Actual run_episode entrypoints with published offline harness and explicitly scripted source extraction; no live inference or race score.",
           "identity": {str(p.relative_to(ROOT)): {"sha256": digest(p), "bytes": p.stat().st_size} for p in identity_paths},
           "summary": summary, "records": records}
(HERE / "entrypoints.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False)+"\n")
print(json.dumps(summary, indent=2))
print("Total actual-entrypoint episodes:", len(records))
