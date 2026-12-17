"""Trace cancellation and cart authority on the installed and Git control modules."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy

HERE = Path(__file__).resolve().parent
S = runpy.run_path(str(HERE / "stock-Codex.py"))
CASES = {"cancel_plain": (), "pair_then_cancellation": ("dialogue", "cart"), "pair_then_release": ("sticky",)}


def observe(agent, row, intervention):
    cls = agent[0].Interview
    original = cls.note_reply
    log = []

    def probe(self, *args):
        if len(log) == 1 and intervention == "dialogue":
            assert self.order_dialogue is False
            self.order_dialogue = True
        result = original(self, *args)
        if len(log) == 1 and intervention == "cart":
            assert self.cancelled_order and not getattr(self, "cart_cancelled", False)
            self.cart_cancelled = True
        if len(log) == 1 and intervention == "sticky":
            self.mandate = "stop"
        log.append(self.mandate)
        return result

    cls.note_reply = probe
    try:
        outcome = S["trial"](agent, row["product"], row["route"], **S["CASES"][row["case"]])
    finally:
        cls.note_reply = original
    assert len(log) == outcome["contacts"]
    return outcome


def replay(agent, key, stock):
    records, fixed, lost = {}, {"dialogue": [], "cart": []}, []
    for row in stock["rows"]:
        case = row["case"]
        if case not in CASES:
            continue
        label = "/".join([row["product"], case, row["route"]])
        before = observe(agent, row, None)
        assert before == stock["records"][row["records"][key]]
        if case == "cancel_plain":
            assert before["states"][-1]["cart_cancelled"] and not before["faults"]
        if case == "pair_then_cancellation":
            last = before["states"][-1]
            assert last["cancelled_order"] and not last["order_dialogue"] and not last["cart_cancelled"]
            assert not before["orders"] and not before["paid"]
        records[label] = {"observed": row["records"][key]}
        for mode in CASES[case]:
            result = observe(agent, row, mode)
            assert result["contacts"] == before["contacts"] and not result["cost"]
            if mode == "sticky":
                assert before["paid"] and not result["paid"] and "missed receipt" in result["faults"]
                lost.append(label)
            else:
                assert result["states"][-1]["cart_cancelled"] and not result["faults"]
                assert not any(result[k] for k in ("edits", "orders", "paid"))
                assert result["cart"] == {S["HELD"]: 1}
                if before["faults"]:
                    assert before["faults"] == ["edit"]
                    fixed[mode].append(label)
                else:
                    assert before["calls"] == result["calls"]
            records[label][mode] = dict(state=result["states"][-1], actions=result["calls"][result["before"]:],
                                        cart=result["cart"], paid=result["paid"], faults=result["faults"])
    assert len(records) == 28 and len(lost) == 8
    assert fixed["dialogue"] == fixed["cart"] and len(fixed["cart"]) == 6
    return dict(corrected=fixed, lost_to_sticky=lost, records=records)


def main():
    stock = json.loads((HERE / "stock-Codex.json").read_bytes())
    sources, pins = S["sources"]()
    assert pins == stock["pins"]
    with TemporaryDirectory() as work:
        prior = Path(work) / "base.py"
        prior.write_bytes(sources["base"])
        paths = {"base": prior, "dtos": S["FORK"] / "dist/agent.py"}
        out = {k: replay(S["F"]["load"](str(p)), k, stock) for k, p in paths.items()}
    for key in ("corrected", "lost_to_sticky"):
        assert out["base"][key] == out["dtos"][key]
    return out


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(main(), indent=1))
