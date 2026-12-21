"""Repeat whole episodes in different orders and transfer a held product matrix."""
import ast
import itertools
import json
from pathlib import Path
import sys
import tempfile
from collections import Counter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trial60 as s


def products(m, path):
    f = s.HERE.parent / "v39-plan/products.py"
    tree = ast.parse(f.read_text())
    scope = dict(h=s.h, IDS=[c["id"] for c in s.scenarios], json=json)
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "one":
            exec(compile(ast.Module([node], type_ignores=[]), str(f), "exec"), scope)
        if isinstance(node, ast.Assign) and node.targets[0].id == "PRODUCTS":
            families = ast.literal_eval(node.value)

    def transplant(sc):
        s.store.contracts(sc, "B", "paraphrase")
        sc["max_steps"] = limit

    def record(module, sid, stub_class, edit):
        def change(sc):
            edit(sc)
            sc["query"] = sc["query"].replace("30 steps", f"{limit} steps")
        d = s.h.run_one(sid, source=str(path), module=module, stub_class=stub_class, edit=change, keep=True)
        assert not d["crashes"] and d["steps"] <= limit
        log = [(e["tool"], e["args"]) for e in d["log"]]
        return dict(grade=d["grade"], final=d["final"], steps=d["steps"], contacts=d["messages"],
                    disclosed=d["need_disclosed"], calls=d["model_calls"], cost=d["stub_cost"],
                    actions=s.digest(json.dumps(log, sort_keys=True).encode()))

    scope.update(alternate=transplant, record=record)
    out = {}
    for limit in (30, 10):
        for i, family in enumerate(families):
            for args in itertools.product(range(3), range(2), range(2), range(2)):
                key = "/".join(map(str, (limit, i, *args)))
                out[key] = scope["one"](m, family, *args)
    return out


def visits(arm):
    # Compare each selected visit to a fresh module, including a failed and a shared branch.
    cases = list(s.panel())
    names = [(0, "A_paraphrase"), (2, "B_basket"), (4, "other"), (7, "original_distinct"),
             (9, "B_paraphrase"), (10, "A_short"), (11, "original_shared"), (13, "fresh"),
             (16, "B_short"), (19, "fresh"), (20, "A_basket"), (22, "other")]
    sample = [next(c for c in cases if c[:3] == (s.scenarios[i]["id"], "good", label)) for i, label in names]
    isolated = {k: v for c in sample for k, v in s.play(arm, [c]).items()}
    keys = list(isolated)
    ids = list(range(len(sample)))
    orders = dict(forward=ids, reverse=ids[::-1], mixed=ids[1::2] + ids[::2], repeat=[4, 6, 9, 0] * 4)
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "visit.py"
        path.write_text(s.trial(arm))
        for order, schedule in orders.items():
            m = s.h.load_agent(path, s.h.Clock(), None)
            for i in schedule:
                assert s.run_one(m, path, sample[i]) == isolated[keys[i]], (arm, order, i)
        more = products(s.h.load_agent(path, s.h.Clock(), None), path)
    print(arm, Counter((k.split("/")[0], r["grade"], (r["final"] or {}).get("decision"), r["contacts"])
                       for k, r in more.items()), flush=True)
    return arm, dict(orders=orders, keys=keys, isolated=isolated, products=more)


if __name__ == "__main__":
    s.setup(Path(sys.argv[1]).resolve())
    s.parallel(sys.argv[3:] or s.VISITS, visits, Path(sys.argv[2]))
