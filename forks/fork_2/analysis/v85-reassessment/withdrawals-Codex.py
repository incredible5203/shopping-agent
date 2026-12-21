"""Offline branch tests for a team artifact, from private/oro. Accept source paths as arguments.

The observations and dictionaries below are generated for each call. There is no
recorded model response stream, network, payment action or interaction with a shop.
Every expected active set is derived from the fixture's consumer instructions.
"""
import json
from pathlib import Path
import runpy
import sys
import types
from unittest.mock import patch
from collections import Counter


def no(*args, **kwargs):
    raise AssertionError("Unexpected external call")


class Proxy:
    def __init__(self, *args, **kwargs):
        pass
    post_verbose = no


def check(loom, spec, position, style, scenario, reverse):
    name, low, high, color = spec
    bounds = [low, high]
    if reverse:
        bounds.reverse()
    items = [dict(name=name, shelf=name, quantity=1, musts=bounds+[color])]
    if position == 2:
        items.insert(0, dict(name="vase", shelf="vases", quantity=2, musts=[low, high, color]))
    request = "Buy my selected goods, but wait for me to approve payment."
    a = loom(dict(environment=dict(binding={},policy_view=dict(query=request,tools=[],max_steps=90))))
    a.env.call = a.models.send = a.ask = no
    a.ask_brief = lambda: dict(items=items,roles={})
    a.read_request()
    assert [i.qty for i in a.items] == [i["quantity"] for i in items]
    initial = [(i, n) for i, t in enumerate(items,1) for n in t["musts"]]
    expected = set(initial)
    assert set(a.needs_now()) == expected
    initial_payment = (a.mandate, a.budget)
    target, other = (low, high) if scenario == "repeat_lower" else (high, low)
    drop_text = f"Withdraw the requirement that says {target} please."
    events, asked, outcomes = [], [], []

    def step(text, drop=(), add=(), repeat=1):
        output = {"kind": "change", "drop": [dict(item=i,need=n) for i,n in drop]*repeat,
                  "add": [dict(item=i,need=n) for i,n in add]}
        def reader(tag, prompt, *args):
            assert tag == "note" and text in prompt
            asked.append(text)
            return output
        a.ask = reader
        a.observe("status", {style: [text]})
        expected.difference_update(drop)
        expected.update(add)
        state = set(a.needs_now())
        observed = a.ledger()
        assert all(n in observed for i,n in state)
        assert not a.step and not a.calls and not a.msg_used
        assert (a.mandate, a.budget) == initial_payment
        events.append(state == expected)
        outcomes.append((sorted(state),sorted(expected)))

    subject = (position,target)
    if scenario == "overlap_add":
        a.item(position).told.append(target)
    step(drop_text, [subject], repeat=2 if scenario == "duplicate_entries" else 1)
    if scenario in ("repeat", "repeat_lower", "repeat_then_add", "different_property", "other_bound"):
        step("I no longer insist on this specific limit.", [subject])
    if scenario in ("add", "repeat_then_add", "overlap_add", "same_text_after_add", "fresh_after_add"):
        step("Apply this exact limit again to my order.", add=[subject])
    if scenario == "fresh_after_add":
        step("I have changed my mind, remove that limit once more.", [subject])
    if scenario == "same_text_after_add":
        step(drop_text, [subject])
    if scenario == "same_text":
        step(drop_text, [subject])
        assert len(asked) == 1
    if scenario == "different_property":
        step("Now withdraw my separate choice about the finish.", [(position,color)])
    if scenario == "other_bound":
        step("Also remove the other bound I had previously set.", [(position,other)])
    if scenario == "other_line":
        step("Withdraw this limit for the vase separately.", [(1,target)])
    if scenario == "replace_then_repeat":
        new = (position, target.replace("12", "13").replace("80", "82"))
        assert new != subject
        step("I now want this new limit instead.", add=[new])
        step("I confirm that my original limit no longer applies.", [subject])
    if scenario == "alternate_reader":
        step("I am restating this withdrawal in other words.", [(position,target.replace("at most","no more than"))])
        # Both structured forms intend the already withdrawn upper bound.
    return all(events), len(asked), outcomes


def evaluate(loom):
    fixtures = [("planter","height: at least 5 cm","height: at most 12 cm","color: aqua"),
                ("cable","length: at least 45 cm","length: at most 80 cm","material: textile")]
    trials = {}
    for spec in fixtures:
        for i in [1,2]:
            for style in ["refusal", "nujiti"]:
                for reverse in [False, True]:
                    for case in ["once","repeat","repeat_lower","same_text","duplicate_entries","different_property",
                                 "other_bound","add","repeat_then_add","replace_then_repeat","fresh_after_add",
                                 "overlap_add","alternate_reader","same_text_after_add"] + (["other_line"] if i == 2 else []):
                        key = case, spec[0], i, style, reverse
                        trials[key] = check(loom, spec, i, style, case, reverse)
    return trials


def main():
    if not __debug__ or len(sys.argv)<2:
        raise SystemExit("Pass one or more local team Python source paths, without optimization.")
    proxy = types.ModuleType("src.agent.proxy_client")
    proxy.ProxyClient = Proxy
    control = None
    with patch.dict(sys.modules, {"src.agent.proxy_client":proxy}):
        for name in sys.argv[1:]:
            m = runpy.run_path(name)
            trial = evaluate(m["Loom"])
            if control is None:
                control = trial
            results = {"cases":len(trial),"correct":sum(x[0] for x in trial.values()),
                       "gains":Counter(k[0] for k,v in trial.items() if not control[k][0] and v[0]),
                       "losses":Counter(k[0] for k,v in trial.items() if control[k][0] and not v[0]),
                       "remaining":Counter(k[0] for k,v in trial.items() if not v[0]),
                       "different_note_counts":sum(v[1]!=control[k][1] for k,v in trial.items())}
            print(Path(name).name, json.dumps(results,sort_keys=True))
            assert not results["losses"] and not results["different_note_counts"]


if __name__ == "__main__":
    main()
