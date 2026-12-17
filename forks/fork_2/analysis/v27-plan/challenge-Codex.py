"""Independent offline adversarial tests of a comparison and its strict proof boundary.

Run from private/oro with no arguments for the reference arms or pass trial files.
Each agent starts at an authored decision state. No archived requests, scoring,
shop service or provider calls are used. Prospective observations are optional.
An irrelevant, mixed or disputed field must never create a new suggestion.
"""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / "agent_v26.py"


def load(source):
    port = "from src.agent.proxy_client import ProxyClient"
    assert source.count(port) == 1
    m = ModuleType("local_probe")
    exec(compile(source.replace(port, "ProxyClient = lambda **kw: None"), "local_probe", "exec"), vars(m))
    return m


def fixture(m, needs):
    compare = {"type": "function", "function": {"name": "lookup_group",
        "parameters": {"type": "object", "properties": {"ids": {"type": "array", "items": {"type": "string"}}},
                       "required": ["ids"]}}}
    view = dict(query="Buy a travel pouch and a tea strainer.", max_steps=70, tools=[compare])
    a = m.Loom({"environment": {"policy_view": view, "binding": {}}})
    a.items = [m.Item("travel pouch", "Travel Pouches", 1, [*needs, "price: at most 900"]),
               m.Item("tea strainer", "Tea Strainers", 1, ["shape: oval"])]
    a.roles.update(compare="lookup_group")
    a.checkout_blocked = a.edit_hold = ""
    a.id_key, a.stock_key, a.price_key = "code", "available", "amount"
    a.rows = {i: {"code": i, "amount": amount, "available": True, "department": category}
              for i, amount, category in [("N-730", 440, "Travel Pouches"), ("N-885", 327, "Travel Pouches"),
                                           ("S-299", 105, "Tea Strainers")]}
    a.cart_lines = {"S-299": 1}
    a.full = {"S-299": {**a.rows["S-299"], "facts": {"shape": "oval", "finish": "steel"}}}
    a.seen_order = list(a.rows)
    a.rows_rev = 1
    a.cost = a.limits.spend_soft
    return a


def cases():
    exact = "Buy a magnetic pouch. The closure is magnetic only. Also buy a tea strainer."
    fabric = "Buy a canvas bag. For the fabric I want canvas only. Also buy a tea strainer."
    label = "Buy a canvas bag. The material is canvas only. Also buy a tea strainer."
    resolved = {"closure": "magnetic"}
    alternate = {"material": "canvas", "bags_material_type": "canvas"}
    native = {"fabric": "canvas"}
    ordinary = "closure: magnetic"
    exclusive = "closure: magnetic only"
    cloth = "fabric: canvas only"

    def row(name, expectation, need, fields, request=exact, **changes):
        return dict(case=name, expectation=expectation, need=need, fields=fields,
                    request=request, **changes)

    # These are product requirements and observations, independent of the matcher.
    # Preserve existing positive advice and never convert an opportunity to strict proof.
    plain = "Buy a magnetic pouch. The closure is magnetic. Also buy a tea strainer."
    yield row("literal", "preserve", ordinary, resolved, plain)
    yield row("other proven property", "preserve", ordinary, resolved, plain, extra="finish: matte")
    yield row("second listing wins", "preserve", ordinary, {"closure": "twist"}, plain,
              other=resolved, target="N-885")
    yield row("literal exclusivity", "preserve", exclusive, {"closure": "magnetic only"})
    yield row("separate exact key", "preserve", "shape: round", {"shape": "round"},
              "Buy a round pouch and a tea strainer.", product="round pouch")
    yield row("native exclusive", "opportunity", exclusive, resolved)
    yield row("matching second need", "opportunity", exclusive, resolved, extra="finish: matte")
    yield row("exclusive second listing", "opportunity", exclusive, {"closure": "twist"},
              other=resolved, target="N-885")
    yield row("fabric native", "opportunity", cloth, native, fabric)
    yield row("shopper names material", "opportunity", cloth, alternate, label)
    yield row("duplicate material", "opportunity", cloth, alternate, fabric)
    yield row("alternate closure", "opportunity", "fastening: magnetic only",
              {"closure": "magnetic", "pouches_closure_type": "magnetic"}, exact)
    for value in ("magnetic plus hook", "magnetic or buckle", "magnetic/zip",
                  "magnetic; tie", "magnetic (and clasp)", "non-magnetic", "without magnetic",
                  "magnetic unavailable", "magnetic when fitted with extra strap", "not magnetic"):
        yield row("value " + value, "veto", exclusive, {"closure": value})
    for name, additions in [
        ("other fastening", {"fastening": "zip"}),
        ("secondary closure", {"secondary_closure": "snap"}),
        ("normalized collision", {"CLOSURE": "button"}),
        ("negated detail", {"description": "There is no magnetic closure"}),
        ("extra mechanism", {"mechanism": "double drawstring"}),
        ("reversed polarity", {"not_magnetic": "yes"}),
    ]:
        yield row(name, "veto", exclusive, {**resolved, **additions})
    yield row("other unmet need", "veto", exclusive, resolved, extra="finish: gloss")
    yield row("missing other need", "veto", exclusive, resolved, extra="lining: felt")
    yield row("irrelevant field", "veto", exclusive, {"theme": "magnetic"})
    yield row("broader style label", "veto", exclusive, {"closure_print": "magnetic"})
    yield row("shadowing scalar", "veto", exclusive, resolved, outer={"closure": "twist"})
    yield row("shadowing block", "veto", exclusive, resolved,
              outer={"updated": {"closure": "twist", "finish": "gilt"}})
    yield row("brand mirror", "veto", cloth, {"brand": "canvas", "bags_brand_type": "canvas"}, fabric)
    yield row("raw brand", "veto", cloth, {"brand": "canvas", "bags_brand_type": "canvas"},
              "Buy a canvas bag. My favorite brand is canvas only. Also buy a tea strainer.")
    yield row("material conflict", "veto", cloth, {**native, "material": "leather"}, fabric)
    yield row("surface conflict", "veto", cloth, {**alternate, "outer_fabric": "wool"}, fabric)
    yield row("same key wrong subject", "veto", cloth, native,
              "Buy a canvas bag. On the tea strainer, the print is canvas only.")
    yield row("wrong clause", "veto", cloth, native,
              "Buy a canvas bag. For the tea strainer the fabric is canvas only.")
    yield row("negative request", "veto", exclusive, resolved, exact.replace("is magnetic", "is not magnetic"))
    yield row("conditional request", "veto", exclusive, resolved, exact.replace("only.", "only if it is lined."))
    yield row("later rejection", "veto", exclusive, resolved, exact + " Do not get a magnetic one.")
    yield row("independent exclusion", "veto", exclusive, {**resolved, "strap": "snap"},
              exact.replace("only.", "only, no snap."))
    for change in ("withdrawn", "replacement", "told", "new reply", "wrong aisle", "changed price",
                   "changed stock", "changed requirement", "changed owner", "later budget"):
        yield row(change, "veto", exclusive, resolved, change=change)
    for change in ("wrong aisle", "changed price", "changed stock", "changed requirement",
                   "changed owner", "new reply", "later budget"):
        yield row("ordinary " + change, "veto", ordinary, resolved, plain, change=change)


def exercise(m, spec):
    need = spec["need"]
    changes = spec.get("change")
    extras = [spec["extra"]] if "extra" in spec else []
    a = fixture(m, [need, *extras])
    a.request = spec["request"]
    item = a.items[0]
    item.name, item.shelf = (("canvas bag", "Bags") if need.startswith("fabric:")
                             else (spec.get("product", "magnetic pouch"), "Pouches"))
    for i in ("N-730", "N-885"):
        a.rows[i]["department"] = item.shelf
    if changes == "withdrawn":
        item.dropped.append(need)
        item.told.append("closure: twist")
    if changes == "replacement":
        a.shopper_words.append("I need a twist closure instead of magnetic.")
        a.msg_used += 1
    if changes == "told":
        item.told.append("closure: button only")
    other = spec.get("other", {"texture": "soft"})
    observed = [{**a.rows[i], "facts": {"finish": "matte", "size": "small", **facts}}
                for i, facts in zip(("N-730", "N-885"), [spec["fields"], other])]
    observed[0].update(spec.get("outer", {}))
    if changes == "wrong aisle":
        observed[0]["department"] = "Tea Strainers"
    elif changes == "changed price":
        observed[0]["amount"] += 1
    elif changes == "changed stock":
        observed[0]["available"] = False

    # Independent open-details control. Never preload a preview record into a live decision.
    b = fixture(m, [need, *extras])
    b.items, b.rows, b.request = deepcopy(a.items), deepcopy(a.rows), a.request
    b.full.update({record["code"]: deepcopy(record) for record in observed})
    strict = [i for i in ("N-730", "N-885") if b.line_proven(i, 1)]
    dispatch = []

    def store(route, payload):
        assert route == "/environment/call" and not dispatch
        assert payload["action"] == dict(name="lookup_group", args={"ids": ["N-730", "N-885"]})
        dispatch.append(payload["action"])
        if changes == "changed requirement":
            item.musts[0] = "closure: zipper"
            a.version += 1
        elif changes == "new reply":
            a.shopper_words.append("Actually, the pouch must have a zipper.")
            a.msg_used += 1
        elif changes == "changed owner":
            a.items.reverse()
        elif changes == "later budget":
            a.budget = 1
        return SimpleNamespace(data=dict(observation=deepcopy(observed), step=1, finished=False), error=None)

    m._env = SimpleNamespace(post_verbose=store)
    state = deepcopy((a.full, a.rows, a.cart_lines, a.buys, a.cost, a.calls, a.opened))
    note = a.compare_gap() or ""
    assert state == (a.full, a.rows, a.cart_lines, a.buys, a.cost, a.calls, a.opened)
    assert a.msg_used == int(changes in ("replacement", "new reply"))
    assert not [ev for ev in a.trace if ev["kind"] in ("crash", "soft_crash")], a.trace
    assert a.step == len(dispatch) <= 1, (spec["case"], a.step)
    if not dispatch:
        assert spec["case"] == "replacement" and not note
    prior = a.step
    assert not a.compare_gap() and len(dispatch) == prior == a.step
    return dict(case=spec["case"], expectation=spec["expectation"], strict=strict, note=note, reads=a.step,
                target=spec.get("target", "N-730"))


def bindings_probe(m, polarity, warm):
    need = "closure: buckle"
    a = fixture(m, [need])
    ident = "X-409"
    a.rows[ident] = {**a.rows["N-730"], "code": ident}
    a.checkout_stock_confirmed[ident] = 0
    a.seen_order.append(ident)
    old = {"closure_style": "buckle", "finish": "linen"}
    if polarity == "positive":
        old["closure_type"] = "snap"
        new = {"closure_style": "buckle", "type": "saddle"}
    else:
        new = {"closure_type": "zip", "finish": "wool"}
    a.full[ident] = {**a.rows[ident], "facts": old}
    a.rows_rev += 1
    if warm:
        a.bound_key(ident, "fabric", "linen")
    initial = deepcopy(getattr(a, "bindings", {}))
    before = deepcopy(initial)
    prior = a.line_proven(ident, 1)
    if warm:
        a.bindings = before
    else:
        a.__dict__.pop("bindings", None)
    a.trace.clear()

    def read(route, body):
        assert route == "/environment/call"
        assert body["action"] == dict(name="lookup_group", args={"ids": ["N-730", "N-885"]})
        observed = [{**a.rows[i], "facts": dict(new)} for i in body["action"]["args"]["ids"]]
        return SimpleNamespace(data=dict(observation=observed, step=1, finished=False), error=None)
    m._env = SimpleNamespace(post_verbose=read)
    note = a.compare_gap()
    assert a.step == 1
    leaked = getattr(a, "bindings", {}) != initial
    logs = [ev["kind"] for ev in a.trace]
    after = a.line_proven(ident, 1)
    # Synthetic revalidation changes only available quantity, with no row or request revision.
    assert not a.review_available(ident, 1)
    a.checkout_stock_confirmed[ident] = 1
    selected = a.proven_candidates(1)
    a.bindings = {}
    isolated = a.line_proven(ident, 1)
    return dict(direction=polarity, warm=warm, before=prior, after=after, cold=isolated,
                candidates=selected, cold_candidates=a.proven_candidates(1), changed_live_cache=leaked,
                preview_trace=logs, note=note)


def scratch(source):
    """Test local proof with a fresh binding dictionary and a private trace."""
    anchor = "        trial = copy.copy(self)\n        trial.full = {**self.full,**dict(pairs)}"
    assert source.count(anchor) == 1
    return source.replace(anchor, anchor.replace("        trial.full =",
                          "        trial.bindings = {}\n        trial.trace = []\n        trial.full ="))


def permissive(source):
    """Deliberately bad control. Strip exclusivity and reuse any field containing the value."""
    anchor = "        pairs = self.prop_pairs(ident, prop, strict)\n        if strict and not pairs:"
    assert source.count(anchor) == 1
    return source.replace(anchor, """        if strict and value.lower().endswith(" only"):
            needle = value[:-5].lower().strip()
            if needle and any(needle in v.lower() for v in self.fact_keys(ident).values()):
                return True
""" + anchor)


def evaluate(source):
    """Return one trial and per-case differences from the pinned unmodified agent."""
    base = BASE.read_text()
    assert sha256(base.encode()).hexdigest() == "11dd9b19c0b06ebb5de83baff9fe1bcd2d4bcbc4818a196cdbebe90dd969e221"
    control, trial = load(base), load(source)
    rows = []
    for case in cases():
        a, b = exercise(control, case), exercise(trial, case)
        category = a["expectation"]
        assert bool(a["note"]) == (category == "preserve")
        if category == "preserve":
            assert a["target"] in a["note"] and a["target"] in a["strict"]
        if category != "preserve" and not case["case"].startswith("ordinary "):
            assert not a["strict"]
        changed = {}
        for key in ("strict", "note", "reads"):
            if a[key] != b[key]:
                changed[key] = [a[key], b[key]]
        rows.append((b, changed))
    caches = [bindings_probe(trial, direction, warm)
              for direction in ("positive", "negative") for warm in (False, True)]
    for event in caches:
        assert event["before"] == event["cold"] == (event["direction"] == "negative")
        assert "soft_crash" not in event["preview_trace"]
    return dict(sha256=sha256(source.encode()).hexdigest(), cases=len(rows),
                partition={k: sum(row["expectation"] == k for row, _ in rows)
                           for k in ("preserve", "opportunity", "veto")},
                reads=sum(row["reads"] for row, _ in rows),
                preserved=[r["case"] for r, diff in rows if r["expectation"] == "preserve" and not diff],
                lost_or_changed=[r["case"] for r, diff in rows if r["expectation"] == "preserve" and diff],
                observations=[r["case"] for r, _ in rows if r["expectation"] == "opportunity"
                              and r["target"] in r["note"]],
                veto_violations=[r["case"] for r, _ in rows if r["expectation"] == "veto" and r["note"]],
                wrong_target=[r["case"] for r, _ in rows if r["note"] and r["target"] not in r["note"]],
                strict_changes=[r["case"] for r, diff in rows if "strict" in diff],
                read_changes=[r["case"] for r, diff in rows if "reads" in diff],
                changed={r["case"]: diff for r, diff in rows if diff},
                bindings=caches)


def main(paths):
    base = BASE.read_text()
    arms = {"frozen": base, "private_cache_and_trace": scratch(base), "permissive": permissive(base)}
    for path in paths:
        path = Path(path)
        assert path.name not in arms
        arms[path.name] = path.read_text()
    results = {label: evaluate(source) for label, source in arms.items()}
    for key in ("frozen", "private_cache_and_trace"):
        assert not results[key]["changed"]
        for event in results[key]["bindings"]:
            contaminated = key == "frozen" and event["warm"]
            assert event["changed_live_cache"] == contaminated
            assert (event["before"] != event["after"]) == contaminated
            assert (event["candidates"] != event["cold_candidates"]) == contaminated
            assert ("bound_key" in event["preview_trace"]) == (key == "frozen" and event["direction"] == "positive")
    assert set(results["permissive"]["veto_violations"]) >= {"value magnetic/zip", "brand mirror"}
    assert "irrelevant field" in results["permissive"]["strict_changes"]
    return dict(scope="Synthetic decision states only. No scored or inferred continuation.",
                method="Each trial uses the same authored requirements, listings and scripted comparison. "
                       "Direct strict checks open both listings separately before any late change. "
                       "The cache probes revalidate an existing sibling's stock after the preview.",
                reference_cases={group: [s["case"] for s in cases() if s["expectation"] == group]
                                 for group in ("preserve", "opportunity", "veto")},
                results=results)


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1:]), indent=2))
