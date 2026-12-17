"""Offline v24 field expansion experiment. Run in private/oro. Only stdout is written."""
import collections
import hashlib
import json
from pathlib import Path
import runpy

fork = Path("forks/fork_2")
source = fork / "agent.py"
pin = "cb4b60fca53bc26ae2543d6bebd5edfa5d51a2fe82db4fe567af2eddc094b926"
assert hashlib.sha256(source.read_bytes()).hexdigest() == pin
lib = runpy.run_path(str(fork / "checks/vocab_binding.py"))
fixture = lib["LIB"]
audit = runpy.run_path(str(fork / "analysis/v24-build/binding_audit.py"))
store = lib["RW"].Store.get()


def experiment(m, mode):
    original = m.Loom.bound_key
    if mode == "control":
        return

    def replacement(ep, ident, prop, value):
        direct = original(ep, ident, prop, value)
        terms = m._words(prop).split()
        if direct or len(terms) != 2 or not ep.category_key():
            return direct
        root, modifier = terms
        keys = original(ep, ident, root, value)
        if not keys or len({m._spelled(k) for k in keys}) != 1:
            return []
        shelf = ep.category_key()
        aisle = ep.full[ident].get(shelf)
        if not aisle:
            return []
        chosen = m._spelled(keys[0])
        alternate = m._words(keys[0]).split()[-1]
        target = ep.fact_keys(ident)
        if any(m._spelled(k) in (chosen, m._spelled(modifier)) and not
               m._near_holds(value, v, m._ignored(prop, k), True) for k, v in target.items()):
            return []
        cache = ep.__dict__.setdefault("_probe", {})
        mark = (aisle, prop, value, ep.rows_rev, ep.version, chosen)
        if mark in cache:
            return cache[mark]
        cache[mark] = []
        rows = [ep.fact_keys(i) for i in ep.full if ep.full[i].get(shelf) == aisle]
        if any(m._spelled(k) == m._spelled(prop) for row in rows for k in row):
            return []
        # The proposed field must be used with other subjects in this aisle.
        if not any(m._words(k).endswith(" " + alternate) and m._spelled(k) != chosen
                   for row in rows for k in row):
            return []
        support = sum(any(m._spelled(k) == chosen and m._near_holds(value, v, m._ignored(prop, k), True)
                          for k, v in row.items()) for row in rows)
        if support < 2:
            return []
        if mode == "paired":
            # Require co-observed agreement of the two endings on another subject.
            observed = set()
            for row in rows:
                by_key = {m._words(k): m._words(v) for k, v in row.items()}
                for key, v in by_key.items():
                    stem, _, suffix = key.rpartition(" ")
                    if stem and stem != root and suffix == modifier and stem + " " + alternate in by_key:
                        if by_key[stem + " " + alternate] != v:
                            return []
                        observed.add(v)
            if len(observed) < 2:
                return []
        cache[mark] = keys
        return keys

    m.Loom.bound_key = replacement


def episode(m, c, goods, need, name="widget", shelf="Widgets", cart=None, budget=10**9):
    ep, shop = fixture["episode"](m, c, goods, [(name, shelf, 1, [need])], budget=budget)
    ep.request = f"Buy one {name} with {need}."
    if cart:
        assert ep.set_cart({cart: 1}, 0) and shop.cart == {cart: 1}
    return ep, shop


def observe(ep, shop, ids, need):
    strict = [i for i in ids if ep.need_holds(i, need, True)]
    candidates = ep.proven_candidates(1)
    basket = ep.proven_basket()
    ep.finish()
    return dict(strict=strict, candidates=candidates, basket=basket, end=shop.ended,
                calls=shop.calls, model_calls=len(ep.model_rows),
                bounds=[x["reason"] for x in ep.trace if x.get("kind") == "proven_basket_bound"])


def record(mode, **fields):
    print(json.dumps(dict(arm=mode, **fields)), flush=True)


def recorded(m, c, mode):
    task, name, _ = next(triple for triple in lib["readings"]() if triple[2] == ("frame style: rimless",))
    labels = store.tasks[task]["labels"]["orders"]
    grades = {json.loads(k)[0][0]: v["category"] for k, v in labels.items() if len(json.loads(k)) == 1}
    correct = sorted(i for i, grade in grades.items() if grade == "correct")
    shelf = store.catalogue[correct[0]]["detail"]["aisle_name"]
    goods = []
    for row in store.catalogue.values():
        d = row.get("detail") or {}
        if d.get("aisle_name") == shelf and d.get("id"):
            listing = fixture["listing"](d["id"], shelf, d.get("price") or 0, d.get("facts") or {})
            listing["title"] = d.get("name") or listing["title"]
            goods.append(listing)
    for need in ("frame style: rimless", "frame: rimless", "frame type: rimless"):
        ep, shop = episode(m, c, goods, need, name, shelf)
        result = observe(ep, shop, correct, need)
        categories = collections.Counter(grades.get(i, "unlabelled") for i in result["candidates"])
        end = shop.ended
        picked = next((k for k, v in end[1].items() if v), None) if end else None
        record(mode, group="archive", need=need, correct=len(correct), shelf_rows=len(goods),
               candidate_categories=categories, chosen_label=grades.get(picked), **result)
    for held in (correct[0],):
        need = "frame style: rimless"
        ep, shop = episode(m, c, goods, need, name, shelf, held)
        record(mode, group="held_archive", held=held, **observe(ep, shop, [held], need))


def widget(i, facts, shelf="Widgets", price=100, stock=True):
    return dict(fixture["listing"](i, shelf, price, {"origin": "local", **facts}, stock), title="Shop widget")


def probes(m, c, mode):
    for case, need, facts, expected in audit["cases"]:
        ep, shop = episode(m, c, [widget("p-a", facts)], need)
        record(mode, group="old", case=case, expected=expected, actual=ep.need_holds("p-a", need, True))
    for label, root, first, second, value, valid in (
            ("new related phrasing", "weave", "style", "type", "twill", True),
            ("unseen related phrasing", "glaze", "kind", "category", "crackle", True),
            ("wrong part", "valve", "housing", "spring", "bronze", False),
            ("wrong property", "tile", "material", "finish", "copper", False),
            ("sample versus supplied", "model", "shipped", "shown", "raven", False)):
        need = f"{root} {first}: {value}"
        key = f"{root} {second}"
        paired = f"other {first}"
        sibling = f"other {second}"
        for event in ("ordinary", "coincidental pairs", "direct conflict", "twin conflict",
                      "competing key", "missing support", "other aisle", "sold out", "over cap"):
            facts = {key: value, sibling: "mist"}
            other = {key: value, sibling: "slate"}
            if event == "coincidental pairs":
                facts[paired], other[paired] = "mist", "slate"
            if event == "direct conflict":
                facts[f"{root} {first}"] = "elsewhere"
            if event == "twin conflict":
                facts[key.replace(" ", "_")] = "elsewhere"
            if event == "competing key":
                facts[f"{root} sample"] = "elsewhere"
            target = widget("p-a", facts, stock=event != "sold out")
            support = widget("p-b", other, "Supplies" if event == "other aisle" else "Widgets", price=180)
            goods = [target] if event == "missing support" else [target, support]
            ep, shop = episode(m, c, goods, need, budget=90 if event == "over cap" else 120)
            result = observe(ep, shop, ["p-a"], need)
            record(mode, group="transfer", case=label, event=event, need=need, valid=valid, **result)
    need = "weave style: twill"
    base = {"weave type": "twill", "other type": "mist", "other style": "mist"}
    b = {"weave type": "twill", "other type": "slate", "other style": "slate"}
    ep, shop = episode(m, c, [widget("p-a", base), widget("p-b", b, price=180)], need, budget=120)
    for event, changes in (("initial", {}), ("same ID conflict", {"weave style": "plain"}),
                           ("restored", {}), ("changed", {"weave type": "plain"}), ("repaired", {})):
        ep.absorb(widget("p-a", {**base, **changes}))
        record(mode, group="revision", event=event, strict=ep.need_holds("p-a", need, True),
               candidates=ep.proven_candidates(1), seen=len(ep.full))


if __name__ == "__main__":
    for arm in ("control", "repeat", "paired"):
        module, client = fixture["load"](str(source))
        experiment(module, arm)
        probes(module, client, arm)
        recorded(module, client, arm)
