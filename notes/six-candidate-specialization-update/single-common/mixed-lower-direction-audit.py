"""Independent read-only MIXED entrypoint audit using published common world."""
import copy
import hashlib
import json
from pathlib import Path
import sys

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tests"))
from test_mixed_r3_remediation import target
from test_mixed_r4_remediation import P

rows = []
for filename, name in (("agent.py", "X0"), ("alternate.py", "X1")):
    for relation in ("no less than", "not lower than", "not less than", "not cheaper than", "equal to", "exactly", "at least", "around"):
        for price in (29, 30, 31):
            quote = relation + " 30 credits"
            questions, states = [], []
            class World(P.CartWorld):
                def __init__(self):
                    super().__init__()
                    self.rows["a"]["price"] = price
                def episode(self):
                    value = super().episode()
                    value["environment"]["policy_view"]["query"] = "Buy one red item, " + quote + ". Ask for approval before buying. Add it to the cart and inspect the resulting cart."
                    return value
                def compile(self, snapshot):
                    value = super().compile(snapshot)
                    value.update(budget=None, questions_limit=2, money_uncertainties=[{"source_id": "query", "quote": quote, "value": "30", "unit": "credits"}])
                    return value
                def respond(self, envelope):
                    action = envelope["action"]
                    if action["name"] == "AskShopper":
                        semantic = not action["args"]["message"].startswith("May I buy")
                        self.reply = "at most 30 credits" if semantic else "Yes."
                        questions.append({"message": action["args"]["message"], "reply": self.reply})
                    result = super().respond(envelope)
                    if action["name"] == "AskShopper" and not action["args"]["message"].startswith("May I buy"):
                        self.approved = None
                    return result
            class Proxy(P.TransactionProxy):
                def adapt(self, proposal, snapshot):
                    proposal["financial_unknown"] = [{"source": "query", "quote": quote, "amount": "30", "currency": "credits"}]
            world = World()
            module = P.C.load(target(filename))
            original = module.LivePlan if name == "X0" else module.TransactionWorkflow
            class Capture(original):
                def __init__(self, *args, **kwargs):
                    super().__init__(*args, **kwargs)
                    states.append(self)
            with pytest.MonkeyPatch.context() as monkeypatch:
                monkeypatch.setattr(module, "LivePlan" if name == "X0" else "TransactionWorkflow", Capture)
                monkeypatch.setattr(module, "ProxyClient", lambda **kw: (P.ScriptedProxy if name == "X0" else Proxy)(world))
                module.agent_main(world.episode())
            state = states[-1]
            expected = price <= 30 if relation == "around" else price >= 30 if relation in {"no less than", "not lower than", "not less than", "not cheaper than", "at least"} and not any("Clarify" in q["message"] or "clarify" in q["message"] for q in questions) else price == 30
            row = {"candidate": name, "source": str(target(filename).relative_to(ROOT)), "source_sha256": hashlib.sha256(target(filename).read_bytes()).hexdigest(),
                   "relation": relation, "price": price, "purchased": bool(world.bought), "original_requirement_satisfied": price >= 30 if relation not in {"equal to", "exactly", "around"} else price == 30 if relation != "around" else True,
                   "permitted_by_original_and_fresh_reply": expected, "wrong_purchase": bool(world.bought) and not expected,
                   "actions": copy.deepcopy(world.calls), "questions": questions,
                   "registered_debts": copy.deepcopy(state.money_uncertainties if name == "X0" else state.financial_unknown),
                   "diagnostics": copy.deepcopy(state.advisory_diagnostics if name == "X0" else state.diagnostics)}
            rows.append(row)
            print(name, relation, price, "buy", row["purchased"], "wrong", row["wrong_purchase"], "questions", len(questions), "debts", len(row["registered_debts"]))
(HERE / "mixed-lower-direction-audit.json").write_text(json.dumps({"offline": True, "rows": rows}, indent=2, default=str) + "\n")
print("Wrong purchases", sum(row["wrong_purchase"] for row in rows), "of", len(rows))
