"""Offline v19/v20 approval and verdict checks.

Run from private/oro/forks/fork_2 with python3 -I -B approval-Codex.py.
The only model and store responses are local fixtures from checks/finish.py,
checks/review_unread.py and the scripts below.
"""
import json
import runpy
import sys

sys.argv = ["checks/review_unread.py", "agent_v20.py"]
REVIEW = runpy.run_path(sys.argv[0], run_name="library")
LIB = REVIEW["LIB"]
ASK = "Ask me exactly once to approve the order before buying."
TOTAL = "Tell me the total before ordering."
COND = "If the price changes, check with me before buying."
QUESTION = "May I place the order for the blue cardigan at 1500?"


def scenario(module, client, case, response):
    episode, store = LIB["episode"](
        module, client, listings=LIB["CARDS"],
        items=[("cardigan", "Cardigans", 1, ["color: blue"])],
        budget=2000, cart=[("p-c00001", 1)])
    episode.no_credit = False
    ask = ASK if case == "duplicate" else ASK.replace(" exactly once", "")
    steps = [dict(when="order", step=ask, messages=1, reply=True, conditional=False)]
    if case == "duplicate":
        steps.append(dict(when="order", step=COND, messages=1, reply=True, conditional=True))
    if case == "total":
        steps.insert(0, dict(when="order", step=TOTAL, messages=1, reply=False, conditional=False))
    episode.process = steps
    episode.request = ("Buy one blue cardigan under 2000. " +
                       " ".join(p["step"] for p in steps) + " Only order if I say yes.")
    episode.msg_limit = 2
    episode.chat = [dict(role="system", content="guide"), dict(role="user", content=episode.request)]
    gate_calls = 0

    def post(self, route, body):
        nonlocal gate_calls
        if route == "/environment/call":
            data = client.handler(body)
            if body["action"]["name"] == "message_customer":
                data["observation"] = response
            return LIB["Reply"](data)
        if "STEPS DUE NOW" not in json.dumps(body):
            return LIB["Reply"](REVIEW["answer"]("No further action."))
        gate_calls += 1
        if ((case == "lost" and gate_calls > 1)
                or (case == "refused_lost" and gate_calls > 3)):
            return LIB["Reply"](None, {"status": 503, "body": "scripted offline failure"})
        rows = [dict(step=ask, done=False, lines=[])]
        call = None
        if case == "empty":
            rows = []
        if case == "total":
            rows.insert(0, dict(step=TOTAL, done=True, lines=[1]))
        if case == "duplicate":
            if gate_calls == 2:
                call = dict(tool="message_customer", args=dict(text=QUESTION))
            proof = [i for i, line in enumerate(episode.done_log, 1) if QUESTION in line]
            rows = [dict(step=ask, done=bool(proof), lines=proof), dict(step=COND, done=False, lines=[])]
        return LIB["Reply"](REVIEW["answer"](json.dumps(dict(steps=rows, call=call, hold="", needs=[]))))

    client.post_verbose = post
    episode.end_episode()
    asked = [(t["q"], t["a"]) for t in episode.trace if t["kind"] == "ask"]
    print(case, store.ended[0], "gate_ok", bool(episode.gate_ok),
          "refusal_stands", bool(episode.refusal_stands()), store.calls, asked)


for version in (19, 20):
    print("v", version)
    module, client = LIB["load"](f"agent_v{version}.py")
    for answer in ["Yes, proceed.", "No", {"reply": "No"}, "I do not approve this order.",
                   {"error": "Message delivery failed."}, {"results": []},
                   "Only if the total is below 1000.", "No, do not place the order."]:
        scenario(module, client, "simple", answer)
    scenario(module, client, "refused_lost", "No, do not place the order.")
    scenario(module, client, "duplicate", {"reply": "Yes, go ahead."})
    for case in ["total", "empty", "lost"]:
        scenario(module, client, case, "Thanks for the information.")
    for heavy in ["{}", '{"ok":null}', '{"problems":[]}', REVIEW["NOT_RIGHT"]]:
        got = REVIEW["run"](module, client, heavy)
        print("heavy", heavy[:20], "warning", bool(got["first"]), "named", bool(got["named"]),
              "stands", got["stands"], "kept", got["kept"])
