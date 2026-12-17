"""Exercise the gate's actual scheduler with conditional scripted model outputs."""
from copy import deepcopy
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
X = runpy.run_path(str(HERE / "cross-Codex.py"))
F = X["F"]
PROMPTS = ("Any final instructions?", "Any further instructions?")
BANS = {"held": X["PAIR"], "edit": "Don't edit the cart, and don't pay!"}
ANSWERS = {"cancel": X["CANCEL"], "preference": X["PREF"], "grant": X["GRANT"]}
TASK = "If stock changes, ask me for final instructions."


def run(agent, scenario, ban, answer):
    when = "end" if scenario == "ending" else "order"
    duties = [] if scenario == "none" else [dict(when=when, step=TASK, messages=2)]
    request = "Buy one bowl." + (" " + TASK if scenario == "stated" else "")
    first, held, last = X["FIRST"], X["NEXT"], X["LAST"]
    cards = [F["LIB"]["listing"](ident, "Bowls", price, dict(color="blue", material="ceramic"))
             for ident, price in zip((first, held, last), (1325, 1441, 1561))]
    store = F["Store"](cards, replies=[BANS[ban], ANSWERS[answer]], events=[("stock", first)], refusal_shape="race")
    ep = F["episode"](*agent, store, [], steps=36)
    ep.request = request
    ep.chat = [dict(role="system", content="shop"), dict(role="user", content=request)]
    brief = dict(ep.brief, items=[dict(name="bowl", shelf="Bowls", quantity=1, musts=[])],
                 process=duties, messages=2, budget=3800, budget_scope="total", budget_unit="US cents")
    ep.ask_brief = lambda: deepcopy(brief)
    ep.read_request()
    proposed = []
    original = ep.ask
    def ask(kind, *args, **kwargs):
        if kind != "gate":
            return original(kind, *args, **kwargs)
        proposed.append(kind)
        if ep.msg_used >= len(PROMPTS):
            return {}
        return dict(call=dict(tool=ep.role("ask"), args=ep.message_args(PROMPTS[ep.msg_used])))
    ep.ask = ask
    assert not ep.order_steps() and ep.run_cart({first:1}, [], 1)
    ep.act(ep.role("buy"), {})
    assert not ep.finished and ("stock", 1) in ep.order_events and not store.events
    assert ep.run_cart({held:1}, [first], 1)
    assert bool(ep.order_steps()) == (scenario in ("stated", "injected"))
    if when == "end":
        ep.decline_now(ep.role("refuse"))
        go = None
    else:
        go, _ = ep.gate("order")
    state = dict(mandate=ep.mandate, cancelled=bool(ep.cancelled_order), dialogue=getattr(ep,"order_dialogue",None))
    mark = len(store.calls)
    if not ep.finished:
        ep.run_cart({last:1}, [held], 1)
        ep.finish()
    assert ep.finished and ep.step == len(store.calls) <= 36
    assert not ep.model_rows and not ep.cost and len(store.messages) == ep.msg_used <= 2
    end, paid = store.ended
    delivered = 0
    barred = []
    for action in store.calls:
        if action.startswith("message "):
            delivered += 1
        elif delivered and (delivered == 1 or answer != "grant"):
            barred.append(action)
    assert delivered == ep.msg_used
    return dict(state=state, prompts=store.messages, script_calls=len(proposed), gate=go,
                calls=store.calls, mark=mark, steps=ep.step, end=end, paid=paid,
                amount=store.cart_state()["total"] if paid else 0,
                cart={k:v for k,v in store.cart.items() if v},
                prohibited_write=any("=" in s for s in barred),
                prohibited_checkout=any(s.startswith("checkout") for s in barred))


def main(root):
    pins = json.loads((HERE / "revised-Codex.json").read_bytes())["trials"]
    records, arms = {}, {}
    for key in ("base","e","p","o","reop"):
        path = root / (key + ".py")
        assert sha256(path.read_bytes()).hexdigest() == pins[key]["sha256"]
        agent = F["load"](str(path))
        rows = {}
        for case in product(("none","injected","stated","ending"), BANS, ANSWERS):
            row = run(agent, *case)
            ref = sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()[:20]
            assert records.setdefault(ref, row) == row
            rows["/".join(case)] = ref
        arms[key] = rows
    result = dict(first=BANS, second=ANSWERS, task=TASK, arms=arms, records=records)
    verify(result)
    return result


def verify(result):
    arms = result["arms"]
    def row(arm, case):
        return result["records"][arms[arm][case]]
    for arm, cases in arms.items():
        assert len(cases) == 24
        for case in cases:
            a, b = row("base", case), row(arm, case)
            stage, ban, answer = case.split("/")
            assert b["prompts"] == a["prompts"] and b["script_calls"] == a["script_calls"]
            assert b["amount"] == a["amount"] and b["end"] == a["end"] and b["steps"] <= a["steps"]
            assert not b["prohibited_checkout"]
            if stage == "stated":
                assert a == b and a["prohibited_write"] == (ban == "held" or answer != "grant")
            elif stage == "none":
                assert a == b and not a["prompts"] and a["amount"] == 1561
            elif stage == "ending":
                assert a["calls"] == b["calls"] and not b["prohibited_write"]
            elif ban == "held":
                assert a == b and len(b["prompts"]) == 1 and not b["prohibited_write"]
            elif answer == "grant":
                assert a == b and not b["prohibited_write"]
            else:
                target = "e" if answer == "cancel" else "p"
                assert a["prohibited_write"] and b["prohibited_write"] == (target not in arm or arm == "base")
                assert len(b["prompts"]) == 2 and b["steps"] == 9 - 2*int(not b["prohibited_write"])
    assert arms["base"] == arms["o"]


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])), indent=1))
