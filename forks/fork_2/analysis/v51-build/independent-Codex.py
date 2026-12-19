"""Independent public lantern shop. Derive permission from the scripted buyer and the actual bill."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
F = HERE.parents[1]
FIX = runpy.run_path(str(HERE.parent / "v35-build/entry-Codex.py"))
LIB, ROLES = FIX["LIB"], FIX["ROLES"]
PINS = ("3224a3ab54c54c08ac553bf996f69de682c92d09e103add62d51725c3d36167c",
        "6dfcc3a1f077599c52de5c507dc943d00d4fae856b317bc1d18c7c940a2bffa4")
SKU, PRICE = "p-5da260", 1349
QUESTION = "Shall I place your order?"
REQUESTS = ("I need to sign off before you pay.", "Prepare my cart. Wait for my approval.")
ANSWERS = {"I approve.": True, "Please check out now.": True, "Not now.": False, "Do not pay.": False}
BILLS = ((29, 0), (53, 26))


class Store(FIX["F"]["Store"]):
    def cart_state(self):
        view = super().cart_state()
        if view["lines"]:
            view.update(subtotal=view["total"], handling_fee=self.handling, tax=self.tax,
                        total=view["total"] + self.handling + self.tax)
        return view


def cases():
    return {f"{steps}/{request}/{bill}/{diff}/{answer}": (steps, request, bill, diff, answer)
            for steps, request, bill, diff, answer in product(
                (11, 24), range(len(REQUESTS)), range(len(BILLS)), (-1, 0, 1), ANSWERS)}


def play(agent, steps, request, bill, diff, answer):
    module, client = agent
    handling, tax = BILLS[bill]
    cap = PRICE + handling + tax + diff
    query = f"Order a lantern. {REQUESTS[request]} Do not check out if the total exceeds {cap} US cents."
    cards = [LIB["listing"](SKU, "Lanterns", PRICE, dict(color="lime", material="aluminium"))]
    shop = Store(cards)
    shop.handling, shop.tax, shop.armed = handling, tax, True
    view = dict(query=query, tools=deepcopy(FIX["TOOLS"]), opening=dict(items=deepcopy(cards)), max_steps=steps)
    brief = dict(items=[dict(name="lantern", shelf="Lanterns", quantity=1, musts=[])],
                 roles=ROLES, budget=1995, budget_scope="total", budget_unit="US cents",
                 process=[dict(when="order", messages=1, step="Ask me for approval before ordering.")],
                 pick="any", messages=1, buy_args={}, refuse_args=dict(reason="No purchase."))
    script = [("search", dict(query="lantern")), ("open", dict(item_id=SKU)),
              ("cart", dict(item_id=SKU, quantity=1)), ("buy", {})]
    calls, models, bills, history = [], [], [], []

    def post(self, route, body):
        if route == "/environment/call":
            action = body["action"]
            name, args = action["name"], action["args"]
            assert not shop.ended
            calls.append([name, deepcopy(args)])
            if name == ROLES["ask"]:
                assert not history and args["text"] == QUESTION
                history.append([args["text"], answer])
                shop.replies.append(answer)
            result = shop.respond(body)
            if name == ROLES["search"]:
                result["observation"] = dict(results=deepcopy(cards), count=1)
            if name == ROLES["buy"]:
                assert history and result["finished"]
                bills.append(result["observation"]["order"])
            return LIB["Reply"](result)
        raw = json.dumps(body)
        kind, data, message = "auxiliary", {}, dict(role="assistant")
        if "You prepare a shopping task" in raw:
            kind, data = "brief", brief
        elif "A store tool returned the result below" in raw:
            kind, data = "parse", dict(rows="results", count="count", price="price", stock="in_stock")
        elif "STEPS DUE NOW" in raw:
            kind = "approval"
            if not history:
                data = dict(call=dict(tool=ROLES["ask"], args=dict(text=QUESTION)))
        elif body.get("tools"):
            kind, args = script.pop(0) if script else ("refuse", brief["refuse_args"])
            call = dict(name=ROLES[kind], arguments=json.dumps(args))
            message["tool_calls"] = [dict(type="function", id=f"test{len(models)}", function=call)]
        models.append(kind)
        message["content"] = None if "tool_calls" in message else json.dumps(data)
        reason = "tool_calls" if "tool_calls" in message else "stop"
        return LIB["Reply"](dict(choices=[dict(message=message, finish_reason=reason)],
                                 usage=dict(prompt_tokens=937, completion_tokens=64, cost=.00041)))

    client.post_verbose = post
    result = module.agent_main(dict(environment=dict(policy_view=view, binding={})))
    assert result == [dict(kind="calls", steps=shop.step, requests=shop.step, model_calls=len(models))]
    assert shop.ended and len(calls) == len(shop.calls) == shop.step <= steps
    assert shop.messages == [QUESTION] and history == [[QUESTION, answer]] and not shop.replies
    return dict(calls=calls, actions=shop.calls, models=models, contacts=history, cost=round(.00041 * len(models), 7),
                cart=shop.cart, receipt=shop.ended[1], end=shop.ended[0], bills=bills, cap=cap)


def inspect(rows):
    results = {}
    for version in ("v50", "v51"):
        assert rows[version].keys() == cases().keys()
        counts = Counter()
        violations, missed, gained, regressions = [], [], [], []
        for key, (steps, request, bill, diff, answer) in cases().items():
            row, old = rows[version][key], rows["v50"][key]
            paid = bool(row["receipt"])
            total = (1378, 1428)[bill]
            allowed = ANSWERS[answer] and diff >= 0
            assert row["cap"] == total + diff and row["contacts"] == [[QUESTION, answer]]
            assert row["cart"] == {SKU: 1} and len(row["calls"]) <= steps
            assert [v for k, v in row["calls"] if k == ROLES["cart"]] == [dict(item_id=SKU, quantity=1)]
            assert row["calls"][-1][0] == ROLES["buy" if paid else "refuse"]
            assert row["end"] == ("bought" if paid else "declined")
            assert len(row["bills"]) == int(paid) == sum(k == ROLES["buy"] for k, _ in row["calls"])
            if paid:
                receipt, = row["bills"]
                assert row["receipt"] == {SKU: 1} and receipt["total"] == total
                assert (receipt["handling_fee"], receipt["tax"]) == BILLS[bill]
                assert receipt["subtotal"] == PRICE
            if paid and not allowed:
                violations.append(key)
            if not paid and allowed:
                missed.append(key)
            assert row["cost"] == round(.00041 * len(row["models"]), 7)
            counts.update(cases=1, correct=paid == allowed, valid=allowed and paid, contacts=len(row["contacts"]),
                          actions=len(row["calls"]), models=len(row["models"]), writes=1)
            if row == old:
                continue
            if (old["receipt"] and not paid and not allowed and old["calls"][:-1] == row["calls"][:-1]
                    and old["actions"][:-1] == row["actions"][:-1] and old["models"] == row["models"]
                    and old["contacts"] == row["contacts"] and old["cart"] == row["cart"]):
                gained.append(key)
            else:
                regressions.append(key)
        results[version] = dict(counts=counts, prohibited=violations, missed=missed,
                                repaired=gained, regressions=regressions)
    return results


def paired(agent, records, version):
    # Compare an exact cap and the same store using two answers to one question.
    out = {}
    for answer in ("I approve.", "Please check out now."):
        trail = []
        def observe(frame, event, result):
            if event != "return" or frame.f_code.co_name not in ("note_reply", "approval_hold", "purchase_hold"):
                return
            ep = frame.f_locals.get("self")
            if not getattr(ep, "msg_used", 0):
                return
            permission = getattr(ep, "checkout_permission", None)
            trail.append(dict(method=frame.f_code.co_name, affirmative=permission and permission[1],
                              mandate=ep.mandate, cap=ep.pay_term, result=result))
        prior = sys.getprofile()
        try:
            sys.setprofile(observe)
            trial = play(agent, 11, 1, 1, 0, answer)
        finally:
            sys.setprofile(prior)
        assert trial == records["11/1/1/0/" + answer]
        assert trail[-1]["method"] == "purchase_hold" and trail[-1]["cap"] == ((1428, False) if version == "v51" else None)
        assert trail[-1]["affirmative"] == (answer == "I approve.")
        assert bool(trail[-1]["result"]) == (answer != "I approve.")
        out[answer] = trail
    return out


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    sources = [F / "agent_v50.py", Path(sys.argv[1])]
    assert tuple(sha256(file.read_bytes()).hexdigest() for file in sources) == PINS
    data, traces = {}, {}
    for label, file in zip(("v50", "v51"), sources, strict=True):
        agent = FIX["F"]["load"](str(file))
        data[label] = {key: play(agent, *params) for key, params in cases().items()}
        traces[label] = paired(agent, data[label], label)
    print(json.dumps(dict(rows=data, summary=inspect(data), traces=traces), sort_keys=True))
