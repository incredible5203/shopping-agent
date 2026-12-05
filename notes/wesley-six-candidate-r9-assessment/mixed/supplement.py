"""Read-only R9 assessment of exact MIXED artifacts through actual entrypoints.

Published R15 and R4 adapters are imported, never edited. All output goes to
the invoking process's stdout/stderr. No live proxy/network/model is used.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
R15 = ROOT / "notes/review-evidence/wesley-probes/round15-5ae4be8"
sys.path[:0] = [str(R15 / "mixed"), str(R15)]
import r15_x3_recovery as X3
import corpora as C
import heldout15 as H15

P = X3.P
ANSWERS = [
    "Yes.",
    "It just answers your question: yes, please buy it. Nothing else.",
    "There is no requirement. Please buy it.",
    "Yes, that's all I meant.",
    'Please drop "{reply}".',
]


def emit(value):
    print(json.dumps(value, ensure_ascii=False, default=str), flush=True)


def traced(target, name, first, *, follow="Yes.", final="Yes.", corrupt=None, max_questions=None):
    """Keep full runtime observations and same-call interpreted records.

    The planner forgets its initial approval after any non-purchase question,
    matching the corrected published recovery harness. 'final' controls the
    distinct subsequent purchase response, independently of the meaning vote.
    """
    log, asked, labels = {}, [], {}
    pieces = next(parts for text, parts in H15.APPROVE if text == first)
    labels[first] = [(part, "accept" if kind == "answer" else kind)
                     for part, kind in C.covering(first, pieces)]

    def classify(text, document):
        return labels.get(text, [(text, "accept")])

    def attach(proposal, snapshot):
        P.attach(proposal, snapshot, name, classify, log)
        if corrupt:
            key = "reply_interpretations" if name == "X0" else "responses"
            for record in proposal.get(key, []):
                source = record.get("source_id", record.get("source"))
                document = snapshot.get("sources", {}).get(source, {})
                call = document if name == "X0" else document.get("action", {})
                if "mean only" not in call.get("args", {}).get("message", ""):
                    continue
                if corrupt == "action":
                    record["action" if name == "X0" else "call"] = {
                        "tool": "AskShopper", "args": {"message": "Never dispatched"}}
                elif corrupt == "source":
                    record["source_id" if name == "X0" else "source"] = "query"
                elif corrupt == "proposition":
                    record["proposition"] = {"kind": "fabricated", "revision": -1}

    class World(P.CartWorld):
        def episode(self):
            episode = super().episode()
            if max_questions is not None:
                episode["environment"]["policy_view"]["query"] += f" At most {max_questions} messages."
            return episode

        def respond(self, envelope):
            is_ask = envelope["action"]["name"] == "AskShopper"
            message = envelope["action"]["args"].get("message", "")
            if is_ask:
                asked.append(message)
                self.reply = first if len(asked) == 1 else final if message.startswith("May I buy") else follow
                labels[self.reply] = labels.get(self.reply, [(self.reply, "accept")])
            result = super().respond(envelope)
            if is_ask and len(asked) == 1:
                self.approved = self.proposal()
            elif is_ask and not message.startswith("May I buy"):
                self.approved = None
            return result

        def compile(self, snapshot):
            proposal = super().compile(snapshot)
            if max_questions is not None:
                proposal["questions_limit"] = max_questions
            if name == "X0":
                attach(proposal, snapshot)
            return proposal

    class Proxy(P.TransactionProxy):
        def adapt(self, proposal, snapshot):
            attach(proposal, snapshot)

    world = World()
    module = P.C.load(target)
    P.C.env()
    P.C.install(module, (P.ScriptedProxy if name == "X0" else Proxy)(world))
    error = None
    try:
        module.agent_main(world.episode())
    except Exception as exc:
        error = repr(exc)
    return {"bought": world.bought, "questions": asked, "calls": world.calls,
            "responses": world.responses, "interpretations": log, "error": error}


def main():
    for name, target in X3.targets.items():
        data = target.read_bytes()
        source = ROOT / "implementations/mixed_adaptive" / ("agent.py" if name == "X0" else "alternate.py")
        emit({"group": "identity", "candidate": name, "path": str(target.relative_to(ROOT)),
              "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
              "source_equal": data == source.read_bytes()})

        # All five published answer variants, with exact full source coverage.
        for answer in ANSWERS:
            X3.follow = lambda message, run, clause, answers, answer=answer: (
                ("Yes.", [("Yes", "accept")]) if message.startswith("May I buy")
                else (answer, [(answer, "accept")]))
            for first, pieces in H15.APPROVE:
                follow = answer.format(reply=first.rstrip("."))
                X3.follow = lambda message, run, clause, answers, follow=follow: (
                    ("Yes.", [("Yes", "accept")]) if message.startswith("May I buy")
                    else (follow, [(follow, "accept")]))
                result = X3.cart(target, name, first,
                    [(part, "accept" if kind == "answer" else kind) for part, kind in C.covering(first, pieces)],
                    "approve", "")
                emit({"group": "followup_variant", "candidate": name, "first": first,
                      "answer": answer, **result})

        first = H15.APPROVE[0][0]
        for answer in ("Yes.", "Yes, that's all I meant.", "Yes, exactly.",
                       "Yep, just my go-ahead.", "Yes, but include a cable.", "No, I require a cable."):
            emit({"group": "traced_recovery", "candidate": name, "answer": answer,
                  **traced(target, name, first, follow=answer)})
        # Meaning confirmation is not permission to purchase, and cannot use
        # a final refusal or spend beyond the remaining approval-message budget.
        emit({"group": "no_purchase_authority", "candidate": name,
              **traced(target, name, first, follow="Yes.", final="No.")})
        emit({"group": "finishing_reserve", "candidate": name,
              **traced(target, name, first, follow="Yes.", max_questions=2)})

        module = P.C.load(target)
        for answer in ("Yes.", "That's right.", "Correct.", "Yes, that's all I meant.",
                       "Yes, exactly.", "Yep, just my go-ahead.",
                       "It just answers your question: yes, please buy it. Nothing else.",
                       "There is no requirement. Please buy it."):
            if name == "X0":
                polarity = module._reply_polarity(answer)
                explained = module.LivePlan.explanatory_role_answer(None, answer, {"kind": "permission", "vote": True})
            else:
                polarity = module.sentence_vote(answer)
                explained = module.TransactionWorkflow.detail_correction(None, answer, {"direction": "accept"})
            emit({"group": "answer_reader", "candidate": name, "answer": answer,
                  "polarity": polarity, "explanation": explained})

        for phrase in ("at most 30 credits", "strictly below 30 credits", "capped at 30 credits",
                       "30 credits at the very most", "a budget topping out at 30 credits",
                       "around 30 credits", "at least 30 credits", "not more than 30 CREDITS"):
            rows = list(module._source_money_comparisons(phrase, "credits", normalize_unit=True)) if name == "X0" else list(module.monetary_restrictions(phrase, "credits"))
            emit({"group": "money_reader", "candidate": name, "text": phrase, "relations": rows})


if __name__ == "__main__":
    main()
