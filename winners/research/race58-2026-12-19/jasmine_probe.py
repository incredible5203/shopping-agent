"""Offline diagnostic for the team's frozen fork_5 builds. Run from private/oro.

Race feedback shows the terminal names, arguments and outcomes of other agents.
All schema declarations, descriptions and reader outputs below are synthetic.
The probe stops at the first opportunity to shop. It tests terminal dispatch
separately. No inference, historical winner code, store or grader is needed.
"""

import copy
import hashlib
import json
from pathlib import Path
import runpy
import sys
import types
from unittest.mock import patch


DIGESTS = {
    14: "a945c3f4791db0a8d8bf80d3ef832bf71f0a7e320ebdf0b0c65e882e229daf90",
    18: "2320605e06ba780c5973c0854fb6ee658b9f10753edcb4106da8449649ee57bc",
}
DISTINCT = {
    "verbose": (
        "Buy everything currently in the basket. Ends the session.",
        "End the session without buying anything. No substitution is made.",
    ),
    "direct": ("Place the order.", "Decline the order."),
    "empty": ("", ""),
}
SHARED = {
    "verbose": "Choose commit to place the order or pass to leave without buying.",
    "direct": "Complete the transaction.",
    "empty": "",
    "control": "Choose the action.",
}


class ReachedShopping(Exception):
    pass


def shopping():
    raise ReachedShopping


def offline(*args, **kwargs):
    raise AssertionError("Unexpected external call")


class LocalProxy:
    def __init__(self, *args, **kwargs):
        pass

    post_verbose = offline


def tool(name, description, properties):
    parameters = dict(type="object", properties=properties,
                      required=list(properties), additionalProperties=False)
    return dict(type="function", function=dict(name=name, description=description,
                                               parameters=parameters))


def case(loom, buy, leave, label):
    shared = buy == leave
    if shared:
        choices = ["buy", "decline"] if label == "control" else ["commit", "pass"]
        props = {"wayChoice": dict(type="string", enum=choices)}
        tools = [tool(buy, SHARED[label], props)]
        proposals = [dict(wayChoice=value) for value in choices]
    else:
        tools = [tool(name, text, {}) for name, text in zip((buy, leave), DISTINCT[label])]
        proposals = [{}, {}]

    brief = dict(roles=dict(buy=buy, refuse=leave), buy_args=proposals[0],
                 refuse_args=proposals[1], items=[dict(name="lamp", shelf="lamp", qty=1, musts=[])])
    view = dict(query="Buy a lamp.", tools=tools, max_steps=60)
    agent = loom(dict(environment=dict(binding={}, policy_view=view)))
    agent.ask_brief = lambda: copy.deepcopy(brief)
    agent.first_moves = shopping
    agent.env.call = offline
    agent.models.send = offline
    try:
        agent.run()
    except ReachedShopping:
        opened = True
    else:
        opened = False

    resolved = [agent.ending_args(role) for role in ("buy", "refuse")]
    holds = []
    matches = []
    for name, args in zip((buy, leave), proposals):
        matches.append([agent.is_buy(name, args), agent.is_refuse(name, args)])
        if shared and label != "control" or not opened:
            assert agent.act(name, args) is None
            holds.append(agent.dispatch_hold)
    assert agent.step == agent.calls == 0
    if shared and label != "control":
        assert opened and resolved == [None, None]
        assert matches == [[True, True], [True, True]]
        assert holds == ["ambiguous ending arguments"] * 2
    elif label == "verbose":
        assert not opened and resolved == [None, None]
        assert holds == ["ambiguous terminal alias"] * 2
    elif label == "empty" and leave == "passOrder":
        assert opened and resolved == [{}, None]
    else:
        assert opened and resolved == proposals
        assert matches == [[True, False], [False, True]]
    return dict(tools=[buy, leave], descriptions=label, reached_first_moves=opened,
                blocked_aliases=sorted(agent.unassigned_end), resolved=resolved,
                proposed=proposals, matches_buy_and_refuse=matches, dispatch_holds=holds)


def main():
    report = {}
    stub = types.ModuleType("src.agent.proxy_client")
    stub.ProxyClient = LocalProxy
    for version, expected in DIGESTS.items():
        path = Path(f"forks/fork_5/agent_v{version}.py")
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Unverified local source {path}")
        with patch.dict(sys.modules, {"src.agent.proxy_client": stub}):
            loom = runpy.run_path(str(path))["Loom"]
            results = [case(loom, a, b, label)
                       for a, b in [("buy_item", "refuse_request"), ("orderSelection", "passOrder")]
                       for label in DISTINCT]
            results.extend(case(loom, "concludeOrder", "concludeOrder", label) for label in SHARED)
        report[f"v{version}"] = results
    assert report["v14"] == report["v18"]
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
