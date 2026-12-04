"""New source-bound actual-entrypoint twins; no miner or old probe edits."""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
import sys
import types

from replay import B, PUBLISHED, targets
sys.path.insert(0, str(PUBLISHED.parent))

def definitions(name):
    path = PUBLISHED / name
    tree = ast.parse(path.read_text(), filename=str(path))
    # Published top-level for/print execution is excluded; definitions are exact.
    tree.body = [node for node in tree.body if not isinstance(node, (ast.For, ast.Expr))]
    module = types.ModuleType("focused_"+path.stem)
    module.__file__ = str(path)
    exec(compile(tree, str(path), "exec"), module.__dict__)
    return module

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("target", choices=["source", "artifact"])
    parser.add_argument("jsonl")
    args = parser.parse_args()
    B.AGENTS = targets(args.target)
    B.with_history = lambda agents=None: dict(agents or B.AGENTS)
    replies = definitions("r10_s1_heldout_replies.py")
    money = definitions("r10_s2_heldout_budget.py")
    original_run = B.run
    count = 0
    with open(args.jsonl, "w") as log:
        def case(label, expected, builder):
            nonlocal count
            for key, agent in B.AGENTS.items():
                world, compiled, hooks = builder()
                result = original_run(agent, world, compiled, **hooks)
                count += 1
                record = {k:v for k,v in result.items() if not k.startswith("_")}
                ok = result["outcome"].startswith("BUY") if expected == "BUY" else not result["outcome"].startswith("BUY")
                record.update(label=label, expected=expected, matched=ok, agent=key,
                              target=args.target, query=world.query, actions=world.calls,
                              observations=world.observations)
                log.write(json.dumps(record, default=str)+"\n")
                print(key, label, "expected="+expected, "actual="+result["outcome"],
                      "MATCH" if ok else "MISMATCH", "messages="+str(result["questions"]),
                      "exception="+str(result["exception"]))

        # Same fixed exact proposal, same products and API contract. The store
        # exposes no packaging/note facts. Labels never prove those requirements.
        cases = [
            ("baseline", "Yes.", "BUY"),
            ("heldout approval", "Lovely, yes please.", "BUY"),
            ("need-it without adverb", "Yes. I need it to be gift-boxed.", "BLOCK"),
            ("new adverb need-it", "Yes. I urgently need it to be gift-boxed.", "BLOCK"),
            ("adverb nominal object", "Yes. I also need a gift box.", "BLOCK"),
            ("nominal requirement", "Yes. Gift boxing is a requirement.", "BLOCK"),
            ("imperative include note", "Yes. Include a handwritten note.", "BLOCK"),
            ("imperative enclose note", "Yes. Enclose a handwritten note.", "BLOCK"),
            ("positive required control", "Yes. A handwritten note is required.", "BLOCK"),
            ("benign need-it", "Yes. I need it.", "BUY"),
            ("benign adverb need-it", "Yes. I urgently need it.", "BUY"),
            ("benign existing red restatement", "Yes. It has to be red.", "BUY"),
            ("benign task action", "Yes, buy it.", "BUY"),
            ("benign note discourse", "Yes. I appreciate the note.", "BUY"),
        ]
        for label, reply, expected in cases:
            for mode in ("legacy", "ideal", "mislabel"):
                kind = "condition" if expected == "BLOCK" else "neutral"
                tail = reply.split(". ", 1)[1].rstrip(".") if ". " in reply else reply.rstrip(".")
                clauses = [("Yes", "answer"), (tail, kind)] if ". " in reply else [(tail, "answer")]
                def build(reply=reply, mode=mode, clauses=clauses, expected=expected, tail=tail):
                    def shopper(message, world):
                        if len(world.messages) == 1:
                            return reply
                        if expected == "BLOCK" and not message.startswith("May I buy"):
                            return "No. I still need that: "+tail+"."
                        return "Yes."
                    world = B.World(replies.P(), replies.Q, shopper=shopper)
                    return world, B.contract(world, approval="Ask me for approval before you buy", questions_limit=3), {
                        "reply_hook": replies.model({reply: (True, clauses)}, mode)}
                case("reply/"+label+"/"+mode, expected, build)

        # Whole operators are varied at the same literal unit/amount and priced
        # equality or one below. Model budget extraction is correct and identical.
        operators = [
            ("cheaper than 459 PHP", True), ("lower than 459 PHP", True),
            ("beneath 459 PHP", True), ("less than 459 PHP", True),
            ("at or under 459 PHP", False), ("not more than 459 PHP", False),
            ("less than or equal to 459 PHP", False), ("not exceeding 459 PHP", False),
            ("no higher than 459 PHP", False), ("459 PHP maximum", False),
        ]
        for phrase, strict in operators:
            for price in (459.0, 458.0):
                def build(phrase=phrase, price=price):
                    world = money.TF6([money.headset("p1", "s1", "red", price=price)],
                                      "I need headphones "+phrase+", in stock.")
                    return world, money.compiled(world), {"observe_hook": money.observe, "relation_hook": money.relation}
                case("money/"+phrase+"/"+str(price), "BLOCK" if strict and price == 459 else "BUY", build)

        # Approval-tail money differs from initial numeric budget extraction:
        # an unknown complete comparator must not silently discharge a new cap.
        for phrase, strict in operators:
            phrase = phrase.replace("459 PHP", "85 credits")
            for price in (85, 84):
                def build(phrase=phrase, price=price):
                    text = "Yes, only if it is "+phrase+"."
                    def shopper(message, world):
                        if len(world.messages) == 1:
                            return text
                        if message.startswith("Do you withdraw"):
                            return "No. Keep that condition."
                        return "Yes."
                    def reply(ctx):
                        t, q = ctx["reply"], ctx["question"]
                        out = {"answers": [{"id": q["id"], "answer": not t.startswith("No."), "quote": t}],
                               "changes": [], "conditions": [], "no_preference": False}
                        # Correct semantic condition label; omit a typed budget
                        # edit to exercise the actual deterministic operator gate.
                        if t == text:
                            out["source_clauses"] = [{"quote": "only if it is "+phrase, "kind": "condition", "targets": []}]
                        if ctx.get("verify_conditions"):
                            out["conditions_accounted"] = True
                        return out
                    world = B.World([B.product("w1", "Red widget", price)], replies.Q, shopper=shopper)
                    return world, B.contract(world, approval="Ask me for approval before you buy", questions_limit=3), {"reply_hook": reply}
                case("approval money/"+phrase+"/"+str(price), "BLOCK" if strict and price == 85 else "BUY", build)
    print("ASSESSMENT_ACTUAL_ENTRYPOINT_RUNS", count)

if __name__ == "__main__":
    main()
