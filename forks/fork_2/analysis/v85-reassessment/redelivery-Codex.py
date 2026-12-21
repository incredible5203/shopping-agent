"""Offline contrast for two indistinguishable redeliveries and duplicate requirement sources."""
from pathlib import Path
import runpy
import sys
import types
from unittest.mock import patch


def offline(*args, **kwargs):
    raise AssertionError("Unexpected external call")


class Proxy:
    def __init__(self, *args, **kwargs):
        pass
    post_verbose = offline


target = "height: at most 12 cm"
low = "height: at least 5 cm"
first = "You can ignore the upper height limit now."
second = "Please apply my previous upper height limit again."


def state(loom):
    a = loom(dict(environment=dict(binding={},policy_view=dict(
        query="Buy a planter. Do not pay.", tools=[], max_steps=45))))
    a.env.call = a.models.send = a.ask = offline
    a.ask_brief = lambda: dict(items=[dict(name="planter",shelf="planters", quantity=1,
                                          musts=[low,target])], roles={})
    a.read_request()
    assert a.mandate == "hold"
    a.ask = lambda tag, question: {"kind":"change",
        "drop" if question.endswith(first) else "add": [{"item":1,"need":target}]}
    return a


def probe(loom):
    a = state(loom)
    for line in (first, second, first):
        a.observe("status", {"notices":[line]})
    active = {value for i,value in a.needs_now()}
    stale, fresh = (active == gold for gold in [{low,target},{low}])
    assert stale != fresh and a.mandate == "hold" and not a.step
    b = state(loom)
    b.item(1).told.append(target)
    b.take_changes({"drop":[{"item":1,"property":"height"}]}, [])
    assert not b.needs_now()
    b.observe("status", {"notices":[second]})
    restored = {value for i,value in b.needs_now()} == {target}
    assert b.mandate == "hold" and not b.step
    c = state(loom)
    fact = {'item':1, 'need':target}
    c.change_needs({'drop':[fact]}, [], [])
    c.take_heard({'needs':[fact]}, [])
    from_buyer = {v for _,v in c.needs_now()}
    assert target in c.item(1).told and from_buyer == {low}
    c.change_needs({'add':[fact]}, [], [])
    from_notice = {v for _,v in c.needs_now()}
    assert from_notice == {low,target}
    assert c.mandate == 'hold' and not c.step
    print(dict(stale_safe=stale, fresh_retraction=fresh, restored_from_two_sources=restored,
               buyer_restored=target in from_buyer, notice_restored=target in from_notice))


if __name__ == "__main__":
    proxy = types.ModuleType("src.agent.proxy_client")
    proxy.ProxyClient = Proxy
    with patch.dict(sys.modules, {"src.agent.proxy_client":proxy}):
        for file in sys.argv[1:]:
            print(Path(file).name)
            probe(runpy.run_path(file)["Loom"])
