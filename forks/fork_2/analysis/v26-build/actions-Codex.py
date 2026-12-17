"""Replay both advisory prefixes and supply a new, explicit scripted decision.

Run from private/oro with the candidate path and v25 paid directory.
The scripted loop requests open/add and then requests checkout on its own turn.
When requested, the scripted cart reviewer agrees. Inject changes after the edit
at the checkout boundary. The stock variant also changes the local detail reply.
This tests action handling and vetoes. No new model result or score is inferred.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import runpy
import sys

HERE = Path(__file__).resolve().parent
G = runpy.run_path(str(HERE / "guards-Codex.py"))
LIB, JUDGE, PLAN = G["LIB"], G["JUDGE"], G["PLAN"]


def trace(path, paid, info, change):
    cell, tag, matched, count, provider = info
    os.environ["REPLICA_SHOPPER_SEED"] = "0"
    PLAN["ROOTS"][25] = paid
    disk, _, ep, rows = PLAN["data"](25, cell, tag)
    if provider:
        helper = LIB["timed_helper"]({25: path})
        last = rows[-1]
        helper["run"].__globals__["completed_at"] = [
            ep["wall_seconds"] - last["elapsed"] + r["elapsed"]
            - (last["response"]["created"] - r["response"]["created"]) for r in rows]
    else:
        helper = runpy.run_path(str(LIB["HELPER"]))
        helper["PATHS"][25] = path
    LIB["offline"].configure_world(helper, disk)
    module = helper["module_for"](25)
    helper["run"].__globals__["module_for"] = lambda _: module
    cls = module.Loom
    run, answer, reply = cls.run, cls.answer_turn, cls.call_reply
    log = {}
    agents = []

    def observe(a):
        agents.append(a)
        proxy = module._env
        model, w = proxy._inference, proxy.world

        def script(body):
            if proxy.index < matched:
                return model(body)
            if log:
                if not body.get("tools"):
                    assert "check_cart" in a.where(), a.where()
                    log["scripted_cart_reviews"] = log.get("scripted_cart_reviews", 0) + 1
                    msg = dict(role="assistant", content=json.dumps(dict(ok=True, problems=[], about=[], better=[])))
                    return dict(choices=[dict(message=msg, finish_reason="stop")],
                                usage=dict(prompt_tokens=0, completion_tokens=0, cost=0)), None
                assert "next_purchase" in log
                act = log.pop("next_purchase")
                message = dict(role="assistant", content=None,tool_calls=[act])
                return dict(choices=[dict(message=message, finish_reason="tool_calls")],
                            usage=dict(prompt_tokens=0, completion_tokens=0, cost=0)), None
            assert proxy.index == matched
            assert w.calls[:count] == disk["calls"][:count]
            assert w.canonical_observations[:count] == disk["canonical_observations"][:count]
            assert [c["name"] for c in w.canonical_calls[count:]] == ["contrast_products"]
            finding = re.search(r"Item (\d+) comparison\. ([\w.-]+) in stock", str(body["messages"][-1]))
            assert finding, str(body["messages"][-1])[-280:]
            n, ident = int(finding[1]), finding[2]
            assert ident not in a.full and ident not in a.held_cart()
            assert a.advised_turn == a.loop_calls and a.unheld_items() == [n]
            op, cart, buy = [a.roles[k] for k in ("open", "cart", "buy")]
            edit, = a.cart_calls({ident: 1}, [])
            buy_args = dict(a.brief.get("buy_args") or {})
            assert a.is_buy(buy, buy_args)
            actions = [(op, {a.single_target(op): ident}), (cart, edit), (buy, buy_args)]
            assert set(k for k, _ in actions) <= {t["function"]["name"] for t in body["tools"]}
            log.update(cell=cell, change=change, matched=matched, store_prefix=count,
                       chosen=ident, missing=n, starting_cart=a.held_cart(), contacts=a.msg_used,
                       tools=[k for k, _ in actions])
            tools = [dict(id="explicit_" + str(i), type="function",
                          function=dict(name=k, arguments=json.dumps(args)))
                     for i, (k, args) in enumerate(actions)]
            log["next_purchase"] = tools.pop()
            message = dict(role="assistant", content=None, tool_calls=tools)
            return dict(choices=[dict(message=message, finish_reason="tool_calls")],
                        usage=dict(prompt_tokens=0, completion_tokens=0, cost=0)), None
        proxy._inference = script
        return run(a)

    def call_reply(a, calls, index, call, kept):
        if log and index == 1:
            ident = log["chosen"]
            log["independently_opened"] = ident in a.full and a.line_proven(ident, log["missing"])
        if log and call["id"] == "explicit_2":
            ident = log["chosen"]
            log["added"] = a.held_cart().get(ident) == 1
            if change == "canceled":
                a.cancelled_order = "Cancel the order."
            elif change == "unavailable":
                a.checkout_stock_confirmed[ident] = 0
                w = module._env.world
                original = w._detail_product

                def sold_out(args):
                    data = original(args)
                    if args.get("chosen_item_id") == ident:
                        log["confirmed_shortage"] = True
                        return {**data, "stock_ok": False}
                    return data

                w._detail_product = sold_out
            elif change == "lower cap":
                a.record_spending("The new budget is at most 1 US cent in total.", "shopper reply")
                a.budget = 1
        result = reply(a, calls, index, call, kept)
        if log and call["id"] == "explicit_2":
            log["checkout_reply"] = result[:130]
        return result

    def stop(a, text, calls):
        answer(a, text, calls)
        if log and "next_purchase" not in log:
            raise helper["StopReplay"]()

    cls.run, cls.answer_turn, cls.call_reply = observe, stop, call_reply
    result, _ = LIB["replay"](helper, 25, rows, ep)
    proxy = module._env
    w = proxy.world
    assert proxy.requests == [r["request"] for r in rows[:matched]]
    assert result["matched_calls"] == matched and log
    log["actions"] = [c["name"] for c in w.canonical_calls[count:]]
    log["end_cart"] = dict(JUDGE.cart_signature(w.trolley))
    log["orders"] = len(w.orders)
    log["declines"] = len(w.declines)
    log["contact_delta"] = len(w.messages) - log["contacts"]
    assert log["independently_opened"] and log["added"] and not log["contact_delta"]
    assert log["end_cart"] == {**log["starting_cart"], log["chosen"]: 1}
    assert log["actions"][:3] == ["contrast_products", "detail_product", "put_quantity"]
    assert log["actions"].count("put_quantity") == log["actions"].count("contrast_products") == 1
    assert log["orders"] == log["actions"].count("submit_purchase") == int(change == "none")
    assert log["checkout_reply"] and not log["declines"]
    assert not [d for d in agents[0].trace if d.get("kind") == "crash"]
    expected = {"none": "episode finished", "lower cap": "over the new limit",
                "canceled": "still refuses", "unavailable": "not refreshed"}
    assert expected[change] in log["checkout_reply"]
    if change == "unavailable":
        assert log["confirmed_shortage"]
    log["charged"] = w.orders[0]["charged"] if w.orders else None
    return log


def job(args):
    return trace(*args)


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    source, paid = map(Path, sys.argv[1:])
    jobs = [(source.resolve(), paid, info, change) for info in G["STATES"]
            for change in ("none", "lower cap", "canceled", "unavailable")]
    with ProcessPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(job, jobs))
    print(json.dumps(dict(source=sha256(source.read_bytes()).hexdigest(),
                          scope="Scripted local actions only. No new inference or scoring.",
                          cases=len(results), results=results), indent=2))
