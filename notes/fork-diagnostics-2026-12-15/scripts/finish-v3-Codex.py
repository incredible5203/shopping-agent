"""Replay the v3 K4 decline and probe the forced finish with the offline proxy.
Run without options for the synthetic controls only. Use --replay with the saved logs.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy
import sys

ROOT = Path(__file__).resolve().parents[3]
FORK = ROOT / "forks/fork_3"
RUN = ROOT.parents[1] / "local-runs/kevin-2026-12-15/f3v3/K4-f3v3-s0"
SHA = "58bf45d20fe4239af129956cb902f4f2ea54ed7846aea414fae63ce99bea037d"
TASK = "t-b47de9595e+t-b834e3e526+t-cfa0144fb0+t-dea5de2a48"


def tool(name, desc, **props):
    schema = dict(type="object", properties=props, required=list(props), additionalProperties=False)
    return dict(type="function", function=dict(name=name, description=desc, parameters=schema))


def fixture():
    tools = [
        tool("set_qty", "Set quantity. Returns the complete cart.",
             sku=dict(type="string"), qty=dict(type="integer", minimum=0)),
        tool("order", "Order the cart."), tool("ask", "Message the shopper.", words=dict(type="string")),
        tool("decline", "Decline the request."),
    ]
    view = dict(query="Buy a red bowl and a blue cup. If unavailable, end without buying.",
                tools=tools, max_steps=40)
    s = agent.Cairn({"environment": {"binding": {}, "policy_view": view}})
    s.items = [agent.Item("bowl", "bowl", 1, ["color: red"]), agent.Item("cup", "cup", 1, ["color: blue"])]
    s.roles = dict(cart="set_qty", buy="order", refuse="decline", ask="ask")
    s.rows = {
        "B100": dict(sku="B100", category="bowl", price=10, stock=True, properties=dict(color="red", size="large")),
        "C200": dict(sku="C200", category="cup", price=11, stock=True, properties=dict(color="blue", size="medium")),
    }
    s.full = s.rows.copy()
    s.price_key, s.stock_key, s.id_key = "price", "stock", "sku"
    s.step, s.cart_at, s.cart_lines, s.seen_order = 30, 29, {"B100": 1}, list(s.rows)
    s.env_gap, s.msg_limit = 0, 2
    proxy.SENT.clear()
    proxy.SCRIPT.clear()
    return s


def env(step, observation, finished=False):
    return proxy.Result(dict(step=step, observation=observation, finished=finished))


def finish(s, label):
    s.finish(again=True)
    names = [e["tool_call"]["name"] for e in s.dialogue]
    print(label, names, s.cart_lines, "approval due", s.gate_due("order"))
    assert not proxy.SCRIPT and names[-1] == "order"


def controls():
    for refused in (False, True):
        s = fixture()
        lines = [dict(sku="B100", qty=1)]
        obs = dict(lines=lines)
        if refused:
            obs["error"] = "Cart write refused"
        else:
            lines.append(dict(sku="C200", qty=1))
        proxy.SCRIPT.extend([env(31, obs), env(32, {}, True)])
        finish(s, f"Cart write refused={refused}")
        assert s.cart_lines["C200"] == 1

    for approved in (True, False):
        s = fixture()
        s.cart_lines["C200"] = 1
        s.request += " Ask for approval before ordering. Do not order if I refuse."
        s.process = [dict(when="order", step="Ask for approval before ordering", messages=1)]
        proposal = dict(tool="ask", args=dict(words="May I order the bowl and cup?"))
        first = dict(steps=[dict(done=False, lines=[])], call=proposal)
        answer = "Yes, proceed." if approved else "No, do not place that order."
        last = dict(steps=[dict(done=approved, lines=[1])], hold="" if approved else "Shopper denied approval. Do not order.")
        proxy.SCRIPT.extend([helpers["reply"](proxy, json.dumps(first)), env(31, dict(reply=answer)),
                             helpers["reply"](proxy, json.dumps(last)), env(32, {}, True)])
        finish(s, f"Shopper approved={approved}")
        assert s.gate_due("order") != approved


def diagnostic_match(self, ident, number):
    """Isolate a one-word exclusion on one trajectory. Only used in memory in the two simulated continuations."""
    block = agent._fact_block(self.full.get(ident) or {}) or {}

    def words(value):
        return set(re.sub("[,/;|]", " ", agent._words(value)).split())

    for owner, need in self.needs_now():
        if owner != number:
            continue
        prop, _, value = need.partition(":")
        related = [words(str(v)) for k, v in block.items() if agent._names(agent._spelled(prop), agent._spelled(k))]
        negative = re.fullmatch(r"not ([a-z]+)", value.lower().strip())
        if negative:
            exact = [words(v) for k, v in block.items() if agent._spelled(prop) == agent._spelled(k) and isinstance(v, str)]
            if not any(exact) or any(negative[1] in v for v in related):
                return False
        elif not words(value) or not any(words(value) <= v for v in related):
            return False
    return True


class Clock:
    def __init__(self):
        self.now = 1e6

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


def replay(mode):
    events = json.loads((RUN / "events" / f"X0-{TASK}.json").read_text())
    with (RUN / "calls.jsonl").open() as stream:
        calls = [r for r in map(json.loads, stream) if r["episode"] == "X0:" + TASK]
    prompt = calls[0]["request"]["messages"][0]["content"]
    tools = []
    for line in prompt[0]["text"].split("TOOLS:\n")[-1].strip().splitlines():
        name, rest = line[2:].split(": ", 1)
        desc, schema = rest.split(" | parameters: ")
        tools.append(dict(type="function", function=dict(name=name, description=desc, parameters=json.loads(schema))))
    query = prompt[1]["text"].split("REQUEST:\n")[-1].strip()
    agent.time = Clock()
    step = count = 0

    def respond(self, path, body):
        nonlocal step, count
        if not path.startswith("/environment"):
            row = calls[count]
            count += 1
            assert row["model"] == body["model"]
            assert agent._spend_kind(row["request"]["messages"]) == agent._spend_kind(body["messages"])
            agent.time.sleep(row["elapsed"])
            return proxy.Result(row["response"])

        action = body["action"]
        step += 1
        if mode == "recorded" or step <= 92:
            row = events[step - 1]
            call = row["tool_call"]
            if action["name"] != call["name"] or action["args"] != json.loads(call["arguments"]):
                raise SystemExit(f"Action diverged at {step}")
            return proxy.Result(row["environment_result"])

        if step == 93:
            assert action == dict(name="stash_to_cart", args=dict(listing_number="p-0ac9addd7253", number_wanted=1))
            old = events[85]["environment_result"]["observation"]
            item = s.rows[action["args"]["listing_number"]]
            added = {k: item[k] for k in ("sku_code", "title", "price")}
            added["line_pieces"] = 1
            obs = dict(bag_items=old["bag_items"] + [added], subtotal=old["subtotal"] + added["price"])
            if mode == "refused":
                obs = dict(error="Unable to add this listing.", **old)
            print("Synthetic response", len(obs["bag_items"]), obs["subtotal"], obs.get("error"))
            return env(step, obs)
        if action["name"] == "open":
            previous = next(e["environment_result"] for e in events if e["tool_call"]["name"] == "open"
                            and json.loads(e["tool_call"]["arguments"]) == action["args"])
            return env(step, previous["observation"])
        assert action == dict(name="order_item", args={})
        return env(step, {}, True)

    proxy.ProxyClient.post_verbose = respond
    view = dict(query=query, tools=tools, max_steps=128)
    s = agent.Cairn({"environment": {"binding": {}, "policy_view": view}})
    if mode != "recorded":
        s.states_needs = diagnostic_match.__get__(s)
    s.run()
    print(mode, step, s.dialogue[-1]["tool_call"]["name"], "model replies", count,
          "cost", round(s.cost, 9), "loop peak", s.spend_seen["loop", agent.LIGHT], "spend_out", s.spend_out)
    assert count == len(calls) == 25 and step == (93 if mode == "recorded" else 98)
    assert s.spend_out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    source = FORK / "agent.py"
    if hashlib.sha256(source.read_bytes()).hexdigest() != SHA:
        source = RUN / "artifacts/X0-58bf45d2.py"
    assert hashlib.sha256(source.read_bytes()).hexdigest() == SHA
    sys.argv = [sys.argv[0], str(source)]
    helpers = runpy.run_path(str(FORK / "analysis/v3-build/guard_fixtures_v3.py"))
    agent, proxy = helpers["load"]()
    controls()
    if args.replay:
        for case in ("recorded", "accepted", "refused"):
            replay(case)
