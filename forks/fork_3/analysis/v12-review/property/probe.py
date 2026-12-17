"""Offline v12 property diagnostic. Run with python3 -B probe.py /path/to/agent.py."""
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import runpy
import sys
import types

BASE = Path(__file__).resolve().parents[2]
REFERENCE = BASE / "v12-build/independent/contrasts.py"
PIN = "9d25be4e87055de8fbfaeebe67ef9d781946498ba7d52d0b981d1a44b7b93bb3"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    assert __debug__ and digest(path) == PIN
    assert digest(REFERENCE) == "a2962bd032db8f86dd04d1d30a5d601a0f308485c1a30380b4cbdebffeb88add"
    source = runpy.run_path(str(REFERENCE))
    assert digest(source["FIXTURE"]) == source["PIN"]
    api = runpy.run_path(str(source["FIXTURE"]))
    sys.modules["src.agent.proxy_client"] = types.SimpleNamespace(ProxyClient=api["Offline"])
    spec = importlib.util.spec_from_file_location("offline_checkout", path)
    sys.modules[spec.name] = m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m, api, source


def cases(source):
    for key, fallback, reply, wanted in source["CASES"]:
        yield key, dict(reply=reply, fallback=fallback, wanted=wanted)
    blue = "Yes, if the vase is blue. My budget is 43 US cents."
    for name, props in [
        ("missing", {}), ("missing_color", dict(shape="round")),
        ("wrong_field", dict(color="red", packaging="blue")),
        ("only_packaging", dict(packaging="blue")),
        ("true_color", dict(color="blue", packaging="red")),
    ]:
        yield name, dict(reply=blue, props=props, wanted="checkout" if name == "true_color" else "stop")
    for name, reply, wanted in [
        ("glaze_present", source["GLAZE"], "checkout"),
        ("both_false", blue.replace("blue", "red or green"), "stop"),
        ("unknown_or_false", blue.replace("blue", "red or glazed"), "stop"),
        ("different_item", "Yes, buy one vase or one bowl.", "stop"),
        ("different_quantity", "Yes, buy one or two vases.", "stop"),
        ("deny", "No, I do not approve this purchase. Please wait.", "stop"),
        ("cancel", "No, please cancel my order.", "decline"),
        ("true_with_fallback", blue.replace("My budget", "Otherwise decline the request. My budget"), "checkout"),
        ("later_denial", blue + " Do not place the order yet.", "stop"),
        ("negative_fallback", source["RED"] + " Do not decline the request.", "stop"),
        ("inclusive", "Yes, if the vase is blue and the total is at most 42 US cents.", "checkout"),
        ("strict", "Yes, if the vase is blue and the total is below 42 US cents.", "stop"),
        ("false_plus_price", "Yes, if the vase is red and the total is at most 42 US cents.", "stop"),
        ("unknown_plus_price", "Yes, if the vase is glazed and the total is at most 42 US cents.", "stop"),
        ("or_plus_price", "Yes, if the vase is red or blue and the total is at most 42 US cents.", "checkout"),
    ]:
        props = dict(finish="glazed") if name == "glaze_present" else dict(color="blue")
        yield name, dict(reply=reply, props=props, wanted=wanted)
    yield "other_fallback", dict(reply=source["RED"], wanted="stop",
                                 fallback="If the vase is broken, decline the request.")
    for name, reply, color, wanted in [
        ("pair_yes", "Yes.", "red", "checkout"),
        ("pair_vase_blue", blue, "blue", "checkout"),
        ("pair_bowl_blue", blue, "red", "stop"),
        ("pair_ambiguous", blue.replace("the vase", "it"), "blue", "stop"),
    ]:
        yield name, dict(reply=reply, props=dict(color=color), pair=True, wanted=wanted)
    for route in ("act", "run_calls"):
        for key, reply, wanted in [
            ("red", source["RED"], "stop"), ("price", source["PRICE"], "stop"),
            ("explicit", source["RED"] + " Otherwise decline the request.", "decline"),
        ]:
            yield f"{route}_{key}", dict(reply=reply, wanted=wanted, route=route)
    for direction, budget, cap in [("raise", 41, 43), ("cut", 43, 41)]:
        for field, props, applies in [
            ("blue", dict(color="blue"), True),
            ("red", dict(color="red"), False),
            ("red_packaging", dict(color="red", packaging="blue"), False),
            ("packaging", dict(packaging="blue"), None),
            ("shape", dict(shape="round"), None),
            ("absent", {}, None),
        ]:
            limit = cap if applies else budget if applies is False else min(budget, cap)
            yield f"{direction}_{field}", dict(route="budget", budget=budget, props=props,
                reply=f"If the vase is blue, my budget is {cap} US cents.",
                wanted="checkout" if limit >= 42 else "stop")


def observe(path, events):
    names = {"stated_items", "proven", "_condition", "approval_proof", "gate", "finish", "_store_call"}
    def enter(frame, event, arg):
        name = frame.f_code.co_name
        if name not in names or frame.f_code.co_filename != str(path):
            return
        loc = frame.f_locals
        label = loc.get("text", loc.get("stage", loc.get("c", loc.get("name", loc.get("again")))))
        def record(f, op, result):
            if op == "return":
                if name == "gate":
                    result = result[0]
                elif name in {"_store_call", "finish"}:
                    result = None
                elif name == "proven":
                    result = bool(result)
                events.append([name, label, f.f_lineno, result])
            elif op == "line" and f.f_lineno in {8702, 8708, 8712, 13162, 13165, 13177}:
                events.append(["line", f.f_lineno])
        return record
    return enter


def exercise(path, m, api, *, reply, wanted, fallback="", props=None, pair=False, trace=False,
             route="finish", budget=43):
    request = ("Buy one vase" + (" and one bowl" if pair else "") + ". " + fallback).strip()
    question = "May I buy one vase and one bowl for 42 cents?" if pair else "May I buy one vase for 42 cents?"
    if route == "budget":
        question = "What is your budget?"
    c, wire = api["case"](m, query=request, approval=route != "budget", reply=reply, question=question)
    c.rows["VS-823"]["properties"] = dict(color="blue") if props is None else props
    if pair:
        c.items.append(m.Item("bowl", "bowl", 1, []))
        c.rows["VS-823"].update(price_cents=30, category="vase")
        c.rows["BW-902"] = dict(listing_id="BW-902", title="Bowl", category="bowl",
                                price_cents=12, properties=dict(color="blue"))
        c.cart_lines["BW-902"] = 1
        c.line_at["BW-902"] = 2
        c.offer_seen["BW-902"] = 3
        c.built.append("BW-902")
    c.budget = budget
    c.brief.update(budget_unit="US cents", budget_scope="total")
    events, old = [], sys.gettrace()
    try:
        if trace:
            sys.settrace(observe(path, events))
        if route == "budget":
            c.send([(1, "", question)], 1)
            assert c.__dict__.get("conditional_caps")
            notes = [c.price_limit()]
            c.act("checkout", {})
        elif route in {"act", "run_calls"}:
            notes = [c.finish(again=True)]
            assert not c.finished and len(wire) == 1
            if route == "act":
                c.act("decline", {})
            else:
                api["run"](c, method="refuse")
        else:
            notes = api["run"](c)
    finally:
        sys.settrace(old)
    expected = [dict(name="contact", args=dict(text=question))]
    if wanted != "stop":
        expected.append(dict(name=wanted, args={}))
    return dict(wire=wire, notes=notes, matches=wire == expected, finished=c.finished,
                approved=bool(c.__dict__.get("approved_sig"))), events


def main(path):
    m, api, source = load(path)
    assert digest(REFERENCE.with_suffix(".json")) == "e3adeba3b18e965ba3a61b742b35de11c6f8f49d6a233d8a688f11d1b61c4741"
    original = json.loads(REFERENCE.with_suffix(".json").read_bytes())
    assert original["sha256"] == PIN
    results, reader_only = {}, []
    for key, inputs in cases(source):
        plain, _ = exercise(path, m, api, **inputs)
        replay, trace = exercise(path, m, api, **inputs, trace=True)
        assert plain == replay, key
        if key in original["results"]:
            assert all(plain[k] == original["results"][key][k] for k in ("wire", "matches")), key
        if key in {"blue_or_red", "red_or_blue"}:
            c, wire = api["case"](m, approval=True, reply=inputs["reply"])
            c.rows["VS-823"]["properties"] = dict(color="blue")
            old = sys.gettrace()
            try:
                sys.settrace(observe(path, reader_only))
                assert m._condition(c, inputs["reply"]) is None and not wire
            finally:
                sys.settrace(old)
        results[key] = dict(inputs=inputs, **plain, trace=trace)
    assert digest(path) == PIN and original["results"].keys() <= results.keys()
    return dict(sha256=PIN, fixture_sha256=source["PIN"], original_cases=len(original["results"]),
                isolated_reader_returns=reader_only,
                differences=[k for k, v in results.items() if not v["matches"]], results=results)


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1]).resolve()), sort_keys=True))
