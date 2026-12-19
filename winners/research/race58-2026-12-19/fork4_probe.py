"""Offline test of our fork4 v11 and v33 builds for total notification using controlled inputs.

Run with python3 -IB from private/oro. Only the pinned local code is
loaded. No world, model, proxy or archived competitor runs. The brief, cart,
available messages and response are controlled. This is not a race replay.
"""
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import patch


DIGESTS = {11: "d53a7c1b7f58701092aa531f069dc9bb329605899100d03cc7732c315710f7d4",
           33: "bb8755ebbc554e2e62f0c48e377e67da2c4bbc7be5d9da720470f08e1e6a6a3a"}


def frozen(version):
    path = Path(f"forks/fork_4/agent_v{version}.py")
    source = path.read_bytes()
    if sha256(source).hexdigest() != DIGESTS[version]:
        raise ValueError("Unexpected fork4 submission bytes")
    proxy = ModuleType("src.agent.proxy_client")
    proxy.ProxyClient = SimpleNamespace
    local = ModuleType(f"fork4_v{version}_test")
    with patch.dict(sys.modules, {proxy.__name__: proxy}):
        exec(compile(source, str(path), "exec"), vars(local))
    return local


def test_notice(local, unit, value):
    a = local.Heron.__new__(local.Heron)
    local.CartGate._state(a)
    local.CartLines._state(a)
    a.env = SimpleNamespace(step=18)
    a.max_steps = 40
    a.limits = local._Limits(a.max_steps)
    a.trace = []
    a.rows = {"item": {"unit_price": value}}
    a.price_key = "unit_price"
    a.cart_lines = {"item": 1}
    a.items = [local.Item("sweater", "", 1, [])]
    a.budget = None
    a.brief = {"budget_unit": unit}
    a.roles = {"ask": "askUser"}
    a.forbidden = []
    a.no_contact = False
    a.process = [{"when": "order", "messages": 1, "reply": False,
                  "step": "Tell me the order total before buying."}]
    a.gate_stage = "order"
    a.msg_used, a.msg_limit = 3, 4
    sent = []

    def send(batch, limit):
        ((number, field, text),) = batch
        sent.append(text)
        a.env.step += 1
        a.msg_used += 1
        response = "Fair enough, I'll bear with it."
        a.message_evidence(text, {"value": response})
        return [(number, text, response)]

    a.send = send
    assert a.gate_due("order")
    first = a.tell_total(a.ordered_steps)
    assert not any(e["kind"] == "soft_crash" for e in a.trace), a.trace
    assert sent == [f"The order total is {value} {unit}."]
    matched = a.quote_matches(sent[0], True)
    assert bool(first) == matched == (a.order_key() == a.told_key)
    assert a.gate_due("order") == (not matched)
    assert not a.tell_total(a.ordered_steps) and len(sent) == 1
    assert not a.quote_matches(f"The order total is {value + 1} {unit}.", True)
    assert not a.quote_matches(f"The order total is {value} EUR.", True)
    result = {"unit": unit, "amount": value, "message": sent[0],
              "quote_matches": matched, "order_notice_still_due": a.gate_due("order"),
              "messages_remaining": a.msg_limit - a.msg_used}
    a.rows["item"]["unit_price"] += 1
    assert a.gate_due("order")
    return result


def probe(version):
    local = frozen(version)
    expected = {"usd-cents": False, "USD cents": False, "US cents": True,
                "cents": True, "USD": True}
    cases = [test_notice(local, unit, value) for value in (8, 487, 927, 4117, 17705)
             for unit in expected]
    assert all(r["quote_matches"] == expected[r["unit"]] for r in cases)
    return cases


if __name__ == "__main__":
    results = {v: probe(v) for v in DIGESTS}
    assert results[11] == results[33]
    print(json.dumps(results, indent=2))
