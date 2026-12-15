"""Reproduce the v19 review's synthetic cases on the frozen artifact.

Run with python3 -I -B PATH_TO_THIS_FILE. The proxy is the in-process fixture
from checks/finish.py. No environment or inference service is contacted.
"""
import hashlib
import json
from pathlib import Path
import runpy
import sys

fork = Path(__file__).resolve().parents[3] / "forks/fork_2"
artifact = fork / "agent_v19.py"
assert hashlib.sha256(artifact.read_bytes()).hexdigest() == (
    "23d81f9c26caa4abba3177b448acdafd4f2784c0a6c20f6b663b899f620e360c"
)
sys.argv = [str(fork / "checks/review_unread.py"), str(artifact)]
review = runpy.run_path(sys.argv[0], run_name="library")
store_helpers = review["LIB"]
agent, proxy = store_helpers["load"](str(artifact))

for name, text in [("unread", review["UNREADABLE"]), ("empty", "{}"), ("read", review["NOT_RIGHT"])]:
    result = review["run"](agent, proxy, text)
    print(name, {k: result[k] for k in ("stands", "kept", "judged_again")})
    assert result["judged_again"] == (name == "unread")


def finish(label, listings, items, cap, held, request, approval=False):
    module, client = store_helpers["load"](str(artifact))
    ep, store = store_helpers["episode"](
        module, client, listings=listings, items=items, budget=cap, cart=list(held.items())
    )
    ep.no_credit = False
    ep.request = request
    if approval:
        task = "Ask me to approve the order before buying."
        ep.request += " " + task
        ep.process = [dict(when="order", step=task, messages=1, reply=True, conditional=False)]
        ep.msg_limit = 2

        def post(self, route, body):
            if route == "/environment/call":
                return store_helpers["Reply"](client.handler(body))
            verdict = {"steps": [{"step": task, "done": False, "lines": []}], "call": None}
            return store_helpers["Reply"](review["answer"](json.dumps(verdict)))
        client.post_verbose = post
    else:
        # Simulate the high model rate from checks/starved_loop.py.
        ep.in_rate[module.LIGHT] = 1e-3
        ep.cost = ep.limits.spend_hard - 0.006
        ep.chat = [{"role": "system", "content": "guide"}, {"role": "user", "content": ep.request}]
        ep.turns(ep.limits.loop_calls, ep.limits.spend_hard)
        assert ep.starved
    ep.end_episode()
    assert ep.calls == (2 if approval else 0)
    events = [row["kind"] for row in ep.trace if row["kind"] in {
        "starved", "code_pass", "gate_unproven", "gate", "forced_buy", "short_cart_refused", "forced_refuse"
    }]
    if approval:
        assert "gate_unproven" in events and "message_customer" not in store.calls
    print(label, store.ended, store.calls, events)
    return store.ended


blue, brown, cheap = "p-c00001", "p-c00002", "p-c00009"
cards = store_helpers["CARDS"]
for name, qty, cap, start in [
    ("correct", 1, 2000, blue), ("wrong color", 1, 2000, brown),
    ("over budget", 1, 1200, blue), ("short", 2, 3500, blue),
    ("empty", 1, 2000, None), ("approval", 1, 2000, blue),
]:
    outcome = finish(
        name, cards, [("cardigan", "Cardigans", qty, ["color: blue"])],
        cap, {start: 1} if start else {}, f"Buy {qty} blue cardigan(s) for at most {cap} in total.",
        approval=name == "approval",
    )
    assert outcome == ("bought", {start or blue: 1})

both = cards + [
    store_helpers["listing"]("p-h00002", "Hoodies", 900, {"color": "black", "material": "cotton"}),
    store_helpers["listing"](cheap, "Cardigans", 1000, {"color": "blue", "material": "cotton"}),
]
for start in (None, blue, cheap):
    outcome = finish(
        f"joint held {start}", both, store_helpers["TWO"], 2000,
        {start: 1} if start else {}, "Buy one blue cardigan and one black hoodie for at most 2000 in total.",
    )
    if start == blue:
        assert outcome[0] == "declined"
    else:
        assert outcome == ("bought", {cheap: 1, "p-h00002": 1})
