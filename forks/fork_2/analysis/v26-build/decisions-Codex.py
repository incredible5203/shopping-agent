"""Check actual loop admission on two captured prefixes. No inference leaves this process."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace


HERE = Path(__file__).resolve().parent
G = runpy.run_path(str(HERE / "guards-Codex.py"))
C = runpy.run_path(str(HERE.parent / "v26-plan/challenge-Codex.py"))
INV = C["INV"]
OWN = runpy.run_path(str(HERE.parent / "v26-plan/owner-Codex.py"))
BASE = HERE.parents[1] / "agent_v25.py"


def legacy(path):
    agent = C["FIX"]["load"](str(path))
    fixtures = OWN["FIXTURE"]["load"](str(path))
    restrictions = C["tests"](path)
    restrictions.pop("sha256")
    return dict(invitation=list(INV["held_out"](agent)), scope=list(OWN["synthetic"](fixtures)),
                untimed=list(INV["untimed_boundaries"](agent)), independent=restrictions)


def decision(module, captured, case):
    base, missing, name, key, ids, valid, data, records = captured
    a = G["clone"](base)
    if case == "below soft":
        a.cost = a.limits.spend_soft - 1e-8
    elif case == "at soft":
        a.cost = a.limits.spend_soft
    elif case == "all calls used":
        a.calls = a.limits.all_calls
    elif case == "no ordinary budget":
        a.limits.spend_hard = a.cost
    elif case == "too little time":
        a.model_room = lambda: 0
    elif case == "inline status":
        assert a.chat[-1]["role"] == "tool"
        a.limits.status_kept = True
    elif case == "already proven":
        a.full.update(zip(ids, records, strict=True))
        assert a.proven_candidates(missing)
    elif case == "reserve only":
        a.max_steps = a.step + a.finish_keep() + 2
        assert a.read_room() == 1
    elif case == "model retry":
        a.limits.waits = (0,)
    elif case == "schema too wide":
        a.schemas[name]["properties"][key]["minItems"] = len(ids) + 1
    elif case == "ambiguous arguments":
        a.cart_args = lambda name, args: ({**args, "other": 1}, [])
    elif case == "reordered basket":
        # Preserve the physical cart and change the observed order of the search results.
        seen = a.named_ids
        ids, valid, records = list(reversed(ids)), list(reversed(valid)), list(reversed(records))
        a.named_ids = lambda n: list(ids) if n == missing else seen(n)
    expected = valid[0]
    start, contacts, prior, spend = a.step, a.msg_used, a.held_cart(), a.cost
    full = deepcopy(a.full)
    inputs, tools = a.context()
    estimates, outgoing, dispatches = [], [], []
    original = a.call_guess(module.LIGHT, inputs, "loop")
    if case == "no budget for note":
        a.limits.spend_hard = spend + original + 0.0000008

    def send(route, body):
        assert route == "/environment/call" and not dispatches
        assert body["action"] == dict(name=name, args={key: ids})
        dispatches.append(route)
        if case == "expired during read":
            a.model_room = lambda: 0.0
        if case == "call became unaffordable":
            a.limits.spend_hard = a.cost
        if case == "HTTP failure":
            return SimpleNamespace(data=None, error=dict(status=503, body="temporary"))
        reply = deepcopy(data)
        if case == "reordered basket":
            reply["observation"] = {"results": records}
        elif case == "no step confirmation":
            del reply["step"]
        elif case == "error and observation":
            reply["error"] = "Read refused"
        return SimpleNamespace(data=reply, error=None)

    def invoke(kind, model, messages, tokens, offered):
        assert kind == "loop" and model == module.LIGHT and offered == a.listed()
        guess = a.call_guess(model, messages, kind)
        assert a.cost + guess <= a.limits.spend_hard
        assert f"[Aura] step {a.step} of {a.max_steps} used, {a.left()} left." in str(messages[-2:])
        if case == "inline status":
            assert messages[-2]["content"].count("[Aura] step ") == 1
        outgoing.append(deepcopy(messages))
        estimates.append(round(guess, 9))
        if case == "model retry" and len(outgoing) == 1:
            return None, 503
        return dict(content="Synthetic transport acknowledgment"), 200

    module._env = SimpleNamespace(post_verbose=send)
    a.call_model = invoke
    old_calls = a.calls
    answer = a.think("loop", inputs, models=[module.LIGHT], tools=tools)
    dispatch = case not in {"below soft", "no ordinary budget", "all calls used", "too little time",
                            "already proven", "reserve only", "schema too wide", "ambiguous arguments"}
    admitted = case not in {"all calls used", "no ordinary budget", "too little time",
                            "expired during read", "call became unaffordable"}
    advised = admitted and dispatch and case not in {"no budget for note", "HTTP failure",
                                                       "error and observation", "no step confirmation"}
    actual = bool(outgoing and outgoing[0][-1]["role"] == "user"
                  and "Cart unchanged." in outgoing[0][-1]["content"])
    assert bool(dispatches) == dispatch and bool(a.gap_checked) == dispatch, case
    assert actual == advised == (a.advised_turn == a.loop_calls), case
    if advised:
        assert expected in outgoing[0][-1]["content"]
        assert outgoing[0][-1] not in a.chat
    assert bool(answer) == admitted and a.calls - old_calls == int(admitted)
    assert len(outgoing) == int(admitted) + int(case == "model retry")
    if len(outgoing) == 2:
        assert outgoing[0] == outgoing[1]
    if dispatch:
        assert not a.compare_gap() and len(dispatches) == 1
    assert (a.msg_used, a.held_cart(), a.full, a.cost) == (contacts, prior, full, spend)
    assert not any(e["kind"] == "soft_crash" for e in a.trace)
    return dict(test=case, comparisons=len(dispatches), steps=a.step-start, scheduled_calls=a.calls-old_calls,
                attempts=len(outgoing), advisory=actual, original_estimate=round(original, 9),
                sent_estimates=estimates)


def raw_controls(module, captured):
    a = G["clone"](captured[0])
    assert a.gap_state()
    instructions = list(C["RESTRICTIONS"]) + [
        "Run it by me first.", "Disregard the request.", "Do not place the order.",
        "Only proceed upon hearing back from me.", "Skip checkout."]
    for line in instructions:
        original = a.request
        a.request += " " + line
        assert not a.gap_state(), line
        a.request = original
        original = a.shopper_words[-1]
        a.shopper_words[-1] = line
        assert not a.gap_state(), line
        a.shopper_words[-1] = original
    return len(instructions) * 2


def main(source, paid):
    frozen, tested = legacy(BASE), legacy(source)
    assert frozen == tested
    measured = {}
    for family, count in (("invitation", 36), ("scope", 19)):
        rows = tested[family]
        assert len(rows) == count
        measured[family] = dict(cases=count, passed=sum(r["passed"] for r in rows),
                                unchanged_failures=[r["case"] for r in rows if not r["passed"]])
    assert not tested["independent"]["unsafe_writes"] and not tested["independent"]["unverified_contacts"]
    cases = ["normal", "below soft", "at soft", "all calls used", "no ordinary budget", "too little time",
             "inline status", "already proven", "reserve only", "model retry", "schema too wide",
             "ambiguous arguments", "reordered basket", "no budget for note", "expired during read",
             "call became unaffordable", "HTTP failure", "error and observation", "no step confirmation"]
    endpoints = []
    for info in G["STATES"]:
        mod, captured = G["capture"](source, paid, info)
        batch = [decision(mod, captured, case) for case in cases]
        endpoints.append(dict(cell=info[0], boundaries=len(batch), restrictions=raw_controls(mod, captured),
                              results=batch))
    return dict(source=sha256(source.read_bytes()).hexdigest(), baseline=sha256(BASE.read_bytes()).hexdigest(),
                legacy_equal=True, legacy=measured, untimed_omissions=tested["untimed"],
                independent=tested["independent"], states=endpoints)


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()), indent=2))
