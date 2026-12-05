"""Capture real controller ledgers after targeted recovery and money episodes."""
import copy
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import reproduce as R

results = []
original_load = R.P.C.load
for mode in ("source", "artifact"):
    for name, target in R.P.TARGETS[mode].items():
        for first, later in (("Yes, I approve of that one.", "Yes."),
                             ("Yes, I approve of that one.", "No."),
                             ("Yes, I approve of that one.", "Yes, but make it blue."),
                             ("Yes. Gift receipt in the parcel, please.", "Yes."),
                             ("Yes. Ω7.", "Yes.")):
            states = []
            def load(path):
                module = original_load(path)
                cls = "LivePlan" if name == "X0" else "TransactionWorkflow"
                original = getattr(module, cls)
                class Capture(original):
                    def __init__(self, *args, **kwargs):
                        super().__init__(*args, **kwargs)
                        states.append(self)
                setattr(module, cls, Capture)
                return module
            R.P.C.load = load
            try:
                result = R.X3.cart(target, name, first, [(first, "accept")], later, later_label="reject" if later == "No." else "accept")
            finally:
                R.P.C.load = original_load
            state = states[-1]
            keys = ("pending_reply_conditions", "reply_semantic_unknowns", "reply_source_debts", "reply_action_ambiguities", "reply_condition_questions", "reply_resolutions", "approval_snapshots") if name == "X0" else ("pending", "response_unknown", "transaction_debts", "action_ambiguities", "semantic_reasks", "resolved_sources", "approved")
            ledger = {key: copy.deepcopy(getattr(state, key)) for key in keys}
            sources = state.sources if name == "X0" else state.documents
            ledger["shopper_sources"] = {key: copy.deepcopy(value) for key, value in sources.items() if value.get("role") == "shopper"}
            results.append({"mode": mode, "candidate": name, "first": first, "later": later, **result, "ledger": ledger})
        for phrase in ("short of 30 credits", "below the 30 credits mark"):
            for price in (29, 30, 31):
                original_init = R.P.CartWorld.__init__
                def init(world, *args, **kwargs):
                    original_init(world, *args, **kwargs)
                    world.rows["a"]["price"] = price
                R.P.CartWorld.__init__ = init
                try:
                    result = R.money(target, name, phrase)
                finally:
                    R.P.CartWorld.__init__ = original_init
                module = original_load(target)
                parser = module._source_money_comparisons if name == "X0" else module.monetary_restrictions
                results.append({"mode": mode, "candidate": name, "group": "strict_money_boundary", "text": phrase, "price": price, "parsed_bounds": list(parser(phrase, "credits")), **result})
R.write_new(HERE / "recovery-money-traces.json", json.loads(json.dumps(results, default=lambda value: sorted(value) if isinstance(value, set) else str(value))))
print(json.dumps({"episodes": len(results), "errors": sum(bool(row["error"]) for row in results), "groups": [{"mode": mode, "candidate": name, "boundary": [{"price": price, "purchases": sum(bool(row["bought"]) for row in results if row.get("group") == "strict_money_boundary" and row["mode"] == mode and row["candidate"] == name and row["price"] == price)} for price in (29, 30, 31)]} for mode in ("source", "artifact") for name in ("X0", "X1")]}))
