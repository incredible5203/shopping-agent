"""Replay observations, never requests or inferred grades. One action left, no model."""
import copy
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
import runpy
import sys

L = runpy.run_path(str(Path(__file__).with_name("boundary-Codex.py")))
F = L["field"]


def result(ep):
    amount, _ = ep.cart_total()
    action = L["attempt"](ep)
    assert ep.env.count == 0
    assert not any(e["kind"] in ("crash", "soft_crash") for e in ep.trace)
    state = "pending" if ep.checkout_quote_pending else "receipt" if ep.payment_receipt else "no receipt"
    if action == "dispatch":
        return state + " / dispatch", amount
    if not ep.cart_lines:
        assert action == "there is no current basket"
        return "empty / block", amount
    if "is not a kind the shopper asked for" in action:
        return state + " / category veto", amount
    assert action == "the store has not refreshed the affected cart lines", action
    return state + " / block", amount


def transformed(body, field, variant):
    wire = copy.deepcopy(body)
    if variant in ("total", "plus", "both_normalized"):
        wire["total"] = wire.pop(field) + int(variant == "plus")
    if variant in ("list", "both_normalized"):
        wire["items"] = wire.pop("current_selection")
    if variant == "conflict":
        wire["total"] = wire[field] + 1
    return wire


def replay(m, records, mode):
    counts, decisions = defaultdict(Counter), []
    with L["variant"](m, mode):
        for eid, step, tool, args, body in records:
            field = L["TOOLS"][tool][4]
            trials = ["observed", "total", "plus", "conflict"]
            if tool == "stash_selection":
                trials += ["list", "both_normalized"]
            if mode != "control":
                trials = ["observed", "conflict"]
            for variant in trials:
                wire = transformed(body, field, variant)
                for pending in ([False, True] if tool == "bagList" else [False]):
                    ep = L["observe"](m, tool, args, body, wire, pending)
                    outcome, amount = result(ep)
                    name = "/".join([tool, "pending" if pending else "initial", variant])
                    counts[name][outcome] += 1
                    decisions.append((eid, step, name, outcome, amount))
    return dict(counts=counts, attempts=len(decisions),
                evidence_sha256=hashlib.sha256(json.dumps(decisions).encode()).hexdigest())


def controls(m, mode):
    # No race identifiers. A schema promise is supplied by the test only.
    out = {}
    with L["variant"](m, mode):
        for tool in ("bagList", "addItem", "stash_selection"):
            args, orig = L["sample"](tool)
            key, _, count, name, total = L["TOOLS"][tool]
            for case in ("raw", "contract", "unproved", "conflict", "wrong", "missing", "duplicate", "qty",
                         "bad_fee", "fee_included", "fee_excluded", "valid", "cap", "over", "veto", "stock"):
                body = copy.deepcopy(orig)
                row = body[name][0]
                if case == "contract":
                    # Simulate a trusted, complete schema mapping. Never infer
                    # that promise from a field name or from arithmetic.
                    body = {"items": body[name], "total": body[total]}
                elif case == "conflict":
                    body["total"] = body[total] + 1
                elif case == "wrong":
                    body[total] += 1
                elif case == "missing":
                    body[total] = None
                elif case == "duplicate":
                    body[name].append(row.copy())
                elif case == "qty":
                    row[count] += 1
                elif case == "bad_fee":
                    body["shipping_fee"] = "unknown"
                elif case == "fee_included":
                    body["shipping_fee"] = 3
                    body[total] += 3
                elif case == "fee_excluded":
                    body["shipping_fee"] = 3
                elif case in ("valid", "cap", "over", "veto", "stock"):
                    body = {"items": body[name], "total": body[total] + 3, "shipping_fee": 3}
                ep = L["observe"](m, tool, args, orig, body, tool == "bagList")
                if case in ("cap", "over", "unproved", "conflict"):
                    ep.brief["budget_unit"] = "US cents"
                    ep.pay_term = ({"cap": 109, "over": 108}.get(case, 106), False)
                if case == "veto":
                    ep.mandate = "stop"
                if case == "stock":
                    ep.checkout_pending = {row[key]: {"stock"}}
                observed = ep.cart_total()
                value = L["attempt"](ep)
                assert ep.env.count == 0
                out[tool + "/" + case] = [value, observed[0], bool(ep.payment_receipt)]
    return out


def main():
    _, runs, _ = F["data"]()
    records = [(b["episode_result_id"], st["step_index"], c["tool_name"], c["args"], F["unpack"](c))
               for _, b in runs for st in b["interaction"] for c in st["calls"] if c["tool_name"] in L["TOOLS"]]
    assert Counter(x[2] for x in records) == {"addItem": 160, "bagList": 63, "stash_selection": 248}
    result = {}
    for arm in (sys.argv[2:] or L["ARMS"]):
        m = L["load"](sys.argv[1], arm)
        modes = ("control", "subtotal", "due", "both") if arm in ("u50", "ab") else ("control",)
        result[arm] = {mode: dict(replay(m, records, mode), fresh=controls(m, mode)) for mode in modes}
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
