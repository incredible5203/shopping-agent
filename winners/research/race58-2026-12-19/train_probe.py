"""Isolate the v48 and v50 receipt check. Run from private/oro, no inference or store.

Use probe(iterable) on released train addItem calls, including args and
observation. Each is a fresh state with correct product, quantity, role and
price bindings. No shopper rules, additional charges, independent cart reader
or other vetoes are supplied. A pass here means reaching the transport boundary,
never a simulated purchase, a solved task or proof of the actual internal cause.
"""

from collections import Counter
import copy
import hashlib
import json
from pathlib import Path
import runpy
import sys
import types
from unittest.mock import patch


DIGESTS = {48: "b15e15937a5d6d3e62be1c6d6b283745cb9dc84a1a9922485e65cda5a60a5f86",
           50: "3224a3ab54c54c08ac553bf996f69de682c92d09e103add62d51725c3d36167c"}


class WouldSend(Exception):
    pass


def intercepted(name, args, *rest):
    assert name == "concludeOrder" and args == {"wayChoice": "commit"}
    raise WouldSend


class LocalProxy:
    def __init__(self, *args, **kwargs):
        pass

    def post_verbose(self, *args, **kwargs):
        raise AssertionError("Unexpected external call")


def exercise(module, args, body):
    """Call the original note_cart path and intercept the original checkout."""
    # Tools and request are absent from released feedback. Seed the observed
    # bindings directly. Every variant sees the same rows and attempted order.
    view = dict(query="", tools=[], max_steps=90)
    agent = module["Loom"](dict(environment=dict(binding={}, policy_view=view)))
    agent.roles = dict(cart="addItem", buy="concludeOrder", refuse="concludeOrder")
    agent.brief = dict(buy_args={"wayChoice": "commit"}, refuse_args={"wayChoice": "pass"})
    agent.id_key, agent.price_key = "ref", "list_price"
    agent.rows = {line["ref"]: line for line in body["selection_items"]}
    agent.env.call = intercepted
    accepted = agent.note_cart("addItem", args, body)
    assert accepted and agent.cart_lines == {line["ref"]: line["line_count"]
                                            for line in body["selection_items"]}
    assert agent.ending_action("concludeOrder", {"wayChoice": "pass"}) == "decline"
    try:
        agent.act("concludeOrder", {"wayChoice": "commit"})
    except WouldSend:
        assert agent.payment_receipt is not None and not agent.checkout_quote_pending
        return "reached_dispatch"
    if not agent.cart_lines:
        assert agent.checkout_blocked == "there is no current basket"
        return "empty_basket"
    assert agent.checkout_quote_pending and agent.payment_receipt is None
    assert agent.checkout_blocked == module["REFRESH_VETO"]
    return "quote_unverified"


def probe(calls, version=48):
    path = Path(f"forks/fork_2/agent_v{version}.py")
    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGESTS[version]:
        raise ValueError(f"Unverified local source {path}")
    stub = types.ModuleType("src.agent.proxy_client")
    stub.ProxyClient = LocalProxy
    with patch.dict(sys.modules, {"src.agent.proxy_client": stub}):
        module = runpy.run_path(str(path))
    counts = {key: Counter() for key in ("observed", "renamed_total", "renamed_plus_one")}
    n = 0
    for call in calls:
        assert call["tool_name"] == "addItem"
        body, args = call["observation"], call["args"]
        assert set(body) == {"selection_items", "subtotal_total"}
        amount = sum(line["line_count"] * line["list_price"] for line in body["selection_items"])
        assert body["subtotal_total"] == amount
        for key in counts:
            sample = copy.deepcopy(body)
            if key != "observed":
                sample["total"] = sample.pop("subtotal_total") + int(key == "renamed_plus_one")
            result = exercise(module, copy.deepcopy(args), sample)
            counts[key][result] += 1
        n += 1
    assert n > 0
    return {"calls": n, "results": {k: dict(v) for k, v in counts.items()}}


if __name__ == "__main__":
    print(json.dumps(probe(json.load(sys.stdin)), indent=2, sort_keys=True))
