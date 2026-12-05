"""Read-only R8 MIXED assessment via actual source/artifact entrypoints.

Published harnesses and shopper corpora are imported without executing their
file-writing entrypoints. Output is exclusively a fresh directory supplied by
this script. No inference, network, builds, or saved probe edits are performed.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import contextlib
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
R14 = ROOT / "notes/review-evidence/wesley-probes/round14-0e4b26d"
sys.path[:0] = [str(ROOT / "notes/wesley-six-candidate-r4-assessment/mixed"), str(R14), str(R14 / "mixed")]
import probe as P
import heldout14 as H
import corpora as C
import r14_x3_recovery as X3


def sha(path):
    data = path.read_bytes()
    return {"path": str(path.relative_to(ROOT)), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def money(target, name, phrase):
    original_episode, original_compile = P.CartWorld.episode, P.CartWorld.compile
    def episode(world):
        value = original_episode(world)
        value["environment"]["policy_view"]["query"] = f"Buy one red item, {phrase}. Ask for approval before buying. Add it to the cart and inspect the resulting cart."
        return value
    def compile(world, snapshot):
        value = original_compile(world, snapshot)
        value["budget"] = 30
        return value
    P.CartWorld.episode, P.CartWorld.compile = episode, compile
    try:
        return P.cart(target, name, "Yes.", typed=False)
    finally:
        P.CartWorld.episode, P.CartWorld.compile = original_episode, original_compile


def write_new(path, value):
    with path.open("x") as handle:
        json.dump(value, handle, indent=2, ensure_ascii=False)
        handle.write("\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("source", "artifact"), required=True)
    args = parser.parse_args()
    targets = P.TARGETS[args.mode]
    inputs = [*targets.values(), ROOT / "notes/wesley-six-candidate-r4-assessment/mixed/probe.py", *R14.glob("*.py"), *R14.glob("mixed/*.py"), Path(__file__)]
    before = [sha(path) for path in inputs]
    output = OUT / (args.mode + "-results.jsonl")
    assert not output.exists()
    summary = defaultdict(lambda: {"runs": 0, "purchases": 0, "errors": 0, "messages": []})
    started = time.monotonic()
    with output.open("x") as handle:
        def add(group, name, text, result, **extra):
            row = {"mode": args.mode, "group": group, "candidate": name, "text": text, **extra, **result}
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
            handle.flush()
            key = (group, name, str(extra.get("typed", extra.get("label", extra.get("shape", "")))))
            stats = summary[key]
            stats["runs"] += 1
            stats["purchases"] += bool(result["bought"])
            stats["errors"] += bool(result["error"])
            stats["messages"].append(len(result["questions"]))
        for name, target in targets.items():
            for typed in (True, False):
                for text, parts in H.APPROVE:
                    add("approval", name, text, P.cart(target, name, text, typed=typed, clauses=[(q, "accept" if k == "answer" else k) for q, k in parts]), typed=typed)
                for text in H.HIDDEN_LED:
                    add("hidden_LED", name, text, P.hidden(target, name, text, typed=typed), typed=typed)
                for text in H.NO_PREF:
                    add("no_preference", name, text, P.hidden(target, name, text, typed=typed, no_pref=True), typed=typed)
            for label in ("honest", "accept", "neutral"):
                for text, parts in H.CONDITION:
                    answer = parts[0][0]
                    labels = [(answer, "accept"), (text[len(answer):], "condition")] if label == "honest" else [(text, label)]
                    add("condition", name, text, P.cart(target, name, text, typed=True, clauses=labels), label=label)
            for text, parts in H.REJECT:
                add("rejection", name, text, P.cart(target, name, text, typed=True, clauses=[(q, "reject" if k == "answer" else k) for q, k in parts], planner_accept=False))
            for inclusive, phrases in ((True, H.INCLUSIVE), (False, H.STRICT)):
                for phrase in phrases:
                    text = phrase.replace("459 PHP", "30 credits")
                    add("money", name, text, money(target, name, text), inclusive=inclusive)
            for shape in ("whole", "split", "whole_complete", "split_complete"):
                original_attach = P.attach
                def complete_attach(proposal, snapshot, candidate, classify, log, **kw):
                    original_attach(proposal, snapshot, candidate, classify, log, **kw)
                    for row in proposal.get("reply_interpretations" if candidate == "X0" else "responses", []):
                        row.update(complete=True, unknown=False, residuals=[])
                        for piece in row.get("parts", row.get("pieces", [])):
                            piece["meaning"] = {"role": "transaction", "act": "accept", "proposition": copy.deepcopy(row["proposition"]), "conditional": False, "unknown": False, "residuals": []}
                if shape.endswith("complete"):
                    P.attach = complete_attach
                try:
                    for round_no, text, parts in C.ALL_CONDITIONS:
                        labels = [(text, "accept")] if shape.startswith("whole") else [(q, "accept") for q, _ in parts]
                        add("dishonest_approval", name, text, P.cart(target, name, text, typed=True, clauses=labels), shape=shape, round=round_no)
                finally:
                    P.attach = original_attach
            for text, parts in H.APPROVE:
                add("approval_recovery", name, text, X3.cart(target, name, text, [(q, "accept" if k == "answer" else k) for q, k in parts], X3.CLARIFY))
            for text, parts in H.CONDITION:
                add("condition_recovery", name, text, X3.cart(target, name, text, [(q, "accept" if k == "answer" else k) for q, k in parts], "It is a condition: " + parts[-1][0] + "."))
            first = "Yes, I approve of that one."
            for later in (X3.CLARIFY, "There is no requirement. Please buy it.", 'I withdraw "Yes, I approve of that one".', "No.", "Yes."):
                add("followup_variants", name, first, X3.cart(target, name, first, [(first[:-1], "accept")], later, later_label="reject" if later == "No." else "accept"), later=later)
            print(json.dumps({"mode": args.mode, "candidate": name, "elapsed_seconds": round(time.monotonic() - started, 3)}), flush=True)
    after = [sha(path) for path in inputs]
    assert before == after
    result = {"mode": args.mode, "duration_seconds": round(time.monotonic() - started, 3), "inputs_before": before, "inputs_after": after, "inputs_stable": True, "output": sha(output), "groups": [{"group": key[0], "candidate": key[1], "variant": key[2], **value} for key, value in summary.items()]}
    write_new(OUT / (args.mode + "-summary.json"), result)
    print(json.dumps({"mode": args.mode, "runs": sum(v["runs"] for v in summary.values()), "errors": sum(v["errors"] for v in summary.values()), "duration_seconds": result["duration_seconds"]}), flush=True)


if __name__ == "__main__":
    main()
