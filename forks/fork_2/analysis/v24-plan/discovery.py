"""Bound the utility of one more listing read without granting new evidence authority."""
import json
from pathlib import Path
import runpy

tools = runpy.run_path(str(Path(__file__).with_name("alias_probe.py")))
fixture, widget = tools["fixture"], tools["widget"]
m, c = fixture["load"](str(tools["source"]))

for label, root, modifier, alternate, value in (
        ("unseen related phrasing", "glaze", "kind", "category", "crackle"),
        ("wrong part", "valve", "housing", "spring", "bronze"),
        ("sample versus supplied", "model", "shipped", "shown", "raven")):
    prop = f"{root} {modifier}"
    need = f"{prop}: {value}"
    facts = {f"{root} {alternate}": value, f"other {alternate}": "mist"}
    for answer in ("unchanged", "explicit match", "explicit conflict", "no reserve"):
        a = widget("p-a", facts)
        b = widget("p-b", facts, price=180)
        ep, store = tools["episode"](m, c, [a, b], need, budget=120)
        if answer == "no reserve":
            ep.max_steps = ep.step + 1
        direct = ep.proven_candidates(1)
        assert not direct
        # The shorter property is tried only to choose a read. The active requirement never changes.
        hints = [i for i in ep.named_ids(1) if ep.price_of(i) <= ep.budget
                 and ep.need_holds(i, f"{root}: {value}", True)]
        assert hints == ["p-a"]
        if answer in ("explicit match", "explicit conflict"):
            changed = value if answer == "explicit match" else "other"
            store.listings[hints[0]] = widget(hints[0], {**facts, prop: changed})
        if ep.left() > ep.tail() + 2:
            reply = ep.act(ep.roles["open"], {"item_id": hints[0]})
            ep.observe(ep.roles["open"], reply["observation"])
        result = tools["observe"](ep, store, ["p-a"], need)
        print(json.dumps(dict(case=label, answer=answer, hints=hints, **result)))
        assert (result["end"][0] == "bought") == (answer == "explicit match")
