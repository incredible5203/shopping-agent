"""Test the frozen team entry path, using synthetic declarations and reader output.

Only terminal names and observed {} arguments come from released peer traces.
No winning agent, paid service, live store or hidden race input is used.
"""
import hashlib
from pathlib import Path
import runpy
import sys
import types
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[3] / "forks/fork_5/agent_v45.py"
SHA = "530afe96f7c84ba1ff45fe0a7c2544d5e4bd7885621454a2d2611c41ba4bc971"
PAIRS = (("FinalizeSelection", "PassRequest"), ("checkout", "passNow"))
SHORT = ("Place the order.", "Decline the order.")
LONG = ("Buy everything currently in the basket. Ends the session.",
        "End the session without buying anything. No substitution is made.")
CASES = (
    ("short", SHORT, (True, True)),
    ("long", LONG, (True, False)),
    ("paraphrase", ("Place the order and close this visit.",
                    "Decline the order and close this visit."), (False, False)),
    ("empty", ("", ""), (False, True)),
    ("mixed", (SHORT[0], LONG[1]), (True, True)),
)


class ReachedShopping(Exception):
    pass


def mark():
    raise ReachedShopping


def offline(*args, **kwargs):
    raise AssertionError("Unexpected external call")


class Proxy:
    def __init__(self, *args, **kwargs):
        pass

    post_verbose = offline


def case(loom, names, descriptions):
    buy, leave = names
    tools = []
    for name, description in zip(names, descriptions):
        params = dict(type="object", properties={}, required=[], additionalProperties=False)
        tools.append(dict(type="function", function=dict(name=name, description=description,
                                                          parameters=params)))
    # Supply correct roles on purpose. The reader and the tool descriptions are controlled.
    view = dict(query="Buy a lamp.", tools=tools, max_steps=60)
    agent = loom(dict(environment=dict(binding={}, policy_view=view)))
    agent.ask_brief = lambda: dict(roles=dict(buy=buy, refuse=leave), buy_args={}, refuse_args={},
                                   items=[dict(name="lamp", shelf="lamp", qty=1, musts=[])])
    agent.first_moves = mark
    agent.env.call = agent.models.send = offline
    try:
        agent.run()
    except ReachedShopping:
        opened = True
    else:
        opened = False
        assert agent.trace[-1]["kind"] == "end" and not agent.finished
    assert agent.step == agent.calls == 0
    assert opened == (not set(names).issubset(agent.unassigned_end))
    return opened, sorted(agent.unassigned_end)


def main():
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == SHA
    proxy = types.ModuleType("src.agent.proxy_client")
    proxy.ProxyClient = Proxy
    with patch.dict(sys.modules, {"src.agent.proxy_client": proxy}):
        loom = runpy.run_path(str(SOURCE))["Loom"]
        for label, descriptions, expected in CASES:
            for names, reaches in zip(PAIRS, expected):
                opened, blocked = case(loom, names, descriptions)
                print(label, names, "reached first_moves" if opened else "stopped", blocked)
                assert opened is reaches


if __name__ == "__main__":
    main()
