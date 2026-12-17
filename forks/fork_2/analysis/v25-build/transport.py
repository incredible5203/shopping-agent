"""Exercise true shop retries and an intervening dispatch during the second purchase check."""
from pathlib import Path
import runpy
import sys

tests = runpy.run_path(str(Path(__file__).with_name("local_tests.py")))
fixture, routes = tests["FIX"], tests["ROUTES"]
agent = fixture["load"](str(Path(sys.argv[1]).resolve()))
module, client = agent


def retry(status):
    ep, store = tests["CHOICE"]["episode"](agent, [], duties=())
    responses = []

    def invoke(self, route, body):
        responses.append((list(body), body["step"]))
        if len(responses) == 1:
            return fixture["LIB"]["Reply"](None, {"status": status, "body": "expected 1"})
        return fixture["LIB"]["Reply"](store.respond(body))

    client.post_verbose = invoke
    if status == 422:
        ep.env.ahead = [{"name": "cart_show", "args": {}} for _ in range(2)]
        result = ep.act("cart_show", {})
        assert result is not None
        assert "actions" in responses[0][0] and "action" in responses[1][0]
    else:
        response, = ep.run_calls([tests["tool"]("cart_show", {})])
        assert "Not sent" not in response[1]
    assert len(responses) == ep.env.count == 2 and store.calls == ["cart_show"] and ep.step == 1
    print(status, "retry ok")


def intervening(shared):
    ep, store, *_ = routes["configure"](agent, shared, 1)
    ep.asked = True
    ep.checkout_pending = {tests["BLUE"]: {"stock"}}
    ep.think = lambda *a, **kw: {"tool_calls": [routes["call"](ep, ep.loop_calls)]}
    hold = ep.purchase_hold

    def dispatch():
        if ep.loop_calls == 2:
            ep.env.count += 1
        return hold()

    ep.purchase_hold = dispatch
    ep.turns(3, 1)
    assert ep.loop_calls == 3 and not store.calls
    print("shared", shared, "intervening dispatch ok")


for status in (409, 422, 503):
    retry(status)
for shared in (False, True):
    intervening(shared)
