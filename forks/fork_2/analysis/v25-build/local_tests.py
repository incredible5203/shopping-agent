"""Offline v25 tests for local feedback, dispatch accounting and the last checkout."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

CHECKS = Path("forks/fork_2/checks")
CHOICE = runpy.run_path(str(CHECKS / "v23_choice.py"))
ROUTES = runpy.run_path(str(CHECKS / "v22_cart_dispatch_repair.py"))
FIX = CHOICE["F"]
BLUE, BROWN = CHOICE["BLUE"], CHOICE["BROWN"]


def tool(name, args, index=0):
    return {"id": f"tool-{index}", "function": {"name": name, "arguments": json.dumps(args)}}


def edit(item, index=0):
    return tool("cart_set", {"item_id": item, "quantity": 1}, index)


def feedback(agent):
    for case, response, limit, fragment in [
        ("no display", [], 0, "options"),
        ("unrelated", ["It's sunny."], 1, "valid choice"),
        ("failed delivery", [FIX["DELIVERY_FAIL"]], 1, "valid choice"),
        ("selection conflict", ["Blue please."], 1, "selection"),
    ]:
        ep, store = CHOICE["episode"](agent, response, limit=limit)
        writes = [edit(BROWN), edit(BLUE, 1)]
        results = ep.run_calls(writes)
        assert [x[0] for x in results] == [x["id"] for x in writes]
        assert fragment in results[0][1].lower() and "network" not in results[0][1], (case, results)
        assert "previous cart change" in results[1][1] and ep.failed_edits == 1
        assert not store.writes and ep.buys == 0 and ep.env.count == len(response)
        assert "check out now" not in ep.pace_text(1, "")
        if case == "selection conflict":
            ep.run_calls([edit(BLUE)])
            assert store.cart == {BLUE: 1} and len(store.messages) == 1
            assert "check out now" in ep.pace_text(1, "")
        else:
            ep.run_calls([tool("cart_show", {})])
            assert store.calls[-1] == "cart_show"
        yield case

    ep, store = CHOICE["episode"](agent, [], limit=0)
    mixed = ep.run_calls([edit(BLUE), edit(BROWN, 1), tool("cart_show", {}, 2)])
    assert len(mixed) == 3 and not store.writes and store.calls == ["cart_show"]
    assert "check out now" in ep.pace_text(1, "")
    yield "mixed batch lets reads pass and resets the reminder"

    for consumed in (False, True):
        ep, store = CHOICE["episode"](agent, [], duties=())
        ep.pending_write = True

        def refresh():
            if consumed:
                ep.act("cart_show", {})
                ep.pending_write = False

        ep.refresh_checkout = refresh
        result, = ep.run_calls([edit(BLUE)])
        assert "earlier edit" in result[1] and "network" not in result[1]
        assert not store.writes and ep.env.count == int(consumed) and not ep.failed_edits
        assert not ep.checkout_blocked
        yield f"pending write with {int(consumed)} refreshes"

    ep, store = CHOICE["episode"](agent, [], duties=())
    ep.env.call = lambda name, args: None
    result, = ep.run_calls([edit(BLUE)])
    assert "network" in result[1] and not store.writes
    yield "actual transport failure"


def endings(agent, shared):
    def setting(left=1):
        ep, store, sent, attempted, guards = ROUTES["configure"](agent, shared, left)
        ep.asked = True
        ep.checkout_pending = {BLUE: {"stock"}}
        ep.think = lambda *a, **kw: {"tool_calls": [ROUTES["call"](ep, ep.loop_calls)]}
        return ep, store

    for source in ("review", "stock"):
        for route in ("end_episode", "bare_finish"):
            ep, store = setting()
            if source == "review":
                ep.checkout_pending.clear()
                ep.review_verdict = lambda ids, *args: False
            ep.turns(5, 1)
            assert ep.loop_calls == 2 and ep.left() == 1 and not store.calls, (source, ep.chat)
            assert [x["tool_call_id"] for x in ep.chat if x["role"] == "tool"] == ["call-1", "call-2"]
            assert "check out now" not in ep.pace_text(1, "")
            getattr(ep, route)()
            assert store.ended == ("declined", {}) and store.calls == ["end_without_buying"]
            yield f"{source} handoff via {route}"

    ep, store = setting(2)
    ep.turns(4, 1)
    assert store.ended == ("bought", {BLUE: 1}) and store.calls == ["open_item", "checkout 1500"]
    yield "earlier veto can refresh and place an order"

    ep, store = setting()
    think = ep.think

    def recover(*a, **kw):
        if ep.loop_calls == 2:
            ep.checkout_pending.clear()
        return think(*a, **kw)

    ep.think = recover
    ep.turns(4, 1)
    assert ep.loop_calls == 2 and store.ended == ("bought", {BLUE: 1})
    yield "same arguments become valid after new evidence"

    for case in ("idle", "mixed", "dispatch", "message", "cart", "revision", "budget", "stock",
                 "permission", "quote", "scope", "reason", "arguments"):
        ep, store = setting()
        think = ep.think

        def change(*a, **kw):
            call = think(*a, **kw)
            if ep.loop_calls == 2:
                if case == "idle":
                    return {"content": "Hold."}
                if case == "mixed":
                    call["tool_calls"].append(tool("cart_show", {}, 9))
                if case == "dispatch":
                    ep.env.count += 1
                if case == "message":
                    ep.msg_used += 1
                if case == "cart":
                    ep.cart_at += 1
                if case == "revision":
                    ep.version += 1
                if case == "budget":
                    ep.budget += 1
                if case == "stock":
                    ep.checkout_stock_confirmed[BLUE] = 2
                if case == "permission":
                    ep.checkout_permission = (None, False)
                if case == "quote":
                    ep.checkout_quote_checked = (ep.cart_at, ep.cart_lines.copy())
                if case == "scope":
                    ep.checkout_pending[BLUE].add("price")
                if case == "reason":
                    ep.checkout_pending.clear()
                    ep.review_verdict = lambda ids, *args: False
                if case == "arguments":
                    args = dict(ep.brief["buy_args"], text="recheck")
                    call["tool_calls"][0]["function"]["arguments"] = json.dumps(args)
            return call

        ep.think = change
        ep.turns(3, 1)
        assert ep.loop_calls == 3 and not store.calls, (case, ep.chat, store.calls)
        yield f"reset on {case}"

    for case in ("pending", "buffered", "no refusal", "notice", "exception"):
        ep, store = setting()
        if case == "pending":
            ep.pending_write = True
        if case == "buffered":
            ep.env.kept = [({"name": "cart_show", "args": {}}, {"step": ep.step + 1})]
        if case == "no refusal":
            ep.can_refuse = lambda: False
        if case == "notice":
            ep.process.append(dict(when="end", step="Give the reason.", messages=1))
        if case == "exception":
            def fault():
                raise RuntimeError("guard")
            ep.purchase_hold = fault
        ep.turns(3, 1)
        assert ep.loop_calls == 3 and not store.calls, (case, ep.chat)
        yield f"no handoff with {case}"


if __name__ == "__main__":
    path = Path(sys.argv[1]).resolve()
    agent = FIX["load"](str(path))
    results = dict(feedback=list(feedback(agent)), separate=list(endings(agent, False)),
                   shared=list(endings(agent, True)))
    print(json.dumps(dict(source=sha256(path.read_bytes()).hexdigest(),
                          passed=sum(map(len, results.values())), cases=results), indent=2))
