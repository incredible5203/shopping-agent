"""Exercise the local jasmine v3 startup gate with synthetic schemas, offline.

Only the terminal names and observed empty argument objects come from Race 60.
The descriptions, schema details, query, and brief below are hypotheses.
"""
import hashlib
from pathlib import Path
import runpy
import sys
import types
from unittest.mock import patch


class Shopping(Exception):
    pass


def shopping():
    raise Shopping


def offline(*args, **kwargs):
    raise AssertionError("Unexpected external call")


class Proxy:
    def __init__(self, *args, **kwargs):
        pass

    post_verbose = offline


def case(loom, buy, leave, descriptions):
    schema = dict(type="object", properties={}, required=[], additionalProperties=False)
    tools = [dict(type="function", function=dict(name=name, description=text, parameters=schema.copy()))
             for name, text in zip((buy, leave), descriptions)]
    view = dict(query="Buy a lamp.", tools=tools, max_steps=60)
    agent = loom(dict(environment=dict(binding={}, policy_view=view)))
    agent.ask_brief = lambda: dict(roles=dict(buy=buy, refuse=leave), buy_args={}, refuse_args={},
                                   items=[dict(name="lamp", shelf="lamp", qty=1, musts=[])])
    agent.first_moves = shopping
    agent.env.call = agent.models.send = offline
    try:
        agent.run()
    except Shopping:
        opened = True
    else:
        opened = False
        assert agent.trace[-1]["kind"] == "end"
    assert agent.step == agent.calls == 0
    return opened, sorted(agent.unassigned_end)


def main():
    source = Path(__file__).resolve().parents[3] / "forks/fork_5/agent_v45.py"
    assert hashlib.sha256(source.read_bytes()).hexdigest() == (
        "530afe96f7c84ba1ff45fe0a7c2544d5e4bd7885621454a2d2611c41ba4bc971")
    stub = types.ModuleType("src.agent.proxy_client")
    stub.ProxyClient = Proxy
    with patch.dict(sys.modules, {"src.agent.proxy_client": stub}):
        loom = runpy.run_path(str(source))["Loom"]
        for pair in [("checkout", "passNow"), ("FinalizeSelection", "PassRequest")]:
            for label, descriptions in [
                ("short", ("Place the order.", "Decline the order.")),
                ("long", ("Buy everything currently in the basket. Ends the session.",
                          "End the session without buying anything. No substitution is made.")),
                ("paraphrase", ("Complete your purchase and close the shopping session.",
                                "Leave the shop without placing this order.")),
                ("absent", ("", "")),
            ]:
                opened, blocked = case(loom, *pair, descriptions)
                expected = {
                    "short": [],
                    "long": sorted(pair) if pair[0] == "checkout" else [],
                    "paraphrase": sorted(pair),
                    "absent": ["passNow"] if pair[0] == "checkout" else sorted(pair),
                }[label]
                assert blocked == expected and opened == (len(expected) < 2)
                print(pair, label, "reached first_moves", opened, "unresolved", blocked)


if __name__ == "__main__":
    main()
