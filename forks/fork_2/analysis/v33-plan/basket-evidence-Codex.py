"""Classify the first local proof failure without changing the historical continuation."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
H = runpy.run_path(str(HERE / "basket-history-Codex.py"))
G, I, R = H["G"], H["I"], H["H"]["R"]
FROZEN = HERE.parents[1] / "agent_v32.py"
HISTORY = json.loads((HERE.parent / "v30-plan/history-Codex.json").read_bytes())["episodes"]
CASES = {(r["cell"], r["task"]): r for r in HISTORY if r["ending"] == "declined" or (r["n"] > 1 and r["correct"])}


def check(a, number):
    it = a.item(number)
    each, capped, cap = a.per_item_budget(), a.has_budget(), a.price_cap(number)
    needs = [s for n, s in a.needs_now() if n == number]
    named = a.named_ids(number)
    reasons, keep = Counter(), []
    for line in named:
        price = a.price_of(line)
        if line not in a.full:
            reasons["unopened"] += 1
        elif price is None:
            reasons["unpriced"] += 1
        elif not a.review_available(line, it.qty):
            reasons["unavailable"] += 1
        elif cap is not None and price > cap + 1e-9:
            reasons["item cap"] += 1
        elif capped and (price if each else price * it.qty) > a.budget + 1e-9:
            reasons["budget"] += 1
        else:
            failed = next((s for s in needs if not a.need_holds(line, s, True)), None)
            if failed is None:
                keep.append(line)
            else:
                reasons["need / " + failed] += 1
    proven = a.proven_candidates(number)
    assert sorted(keep) == sorted(proven) and sum(reasons.values()) + len(keep) == len(named)
    return dict(item=it.name, owner=number, named=len(named), active=needs, rejected=dict(sorted(reasons.items())),
                kept=len(keep), lowest=a.price_of(proven[0]) if proven else None, cap=cap)


def sample(self, method):
    a = G["shadow"](self)
    items = [check(a, n) for n in range(1, len(a.items)+1)]
    return dict(method=method, before=a.step, left=a.left(), budget=a.budget, choices=len(a.choice_due()),
                pending=len(a.checkout_pending), contacts_left=a.msg_limit - a.msg_used,
                empty=[x["owner"] for x in items if not x["kept"]], items=items)


def run(job):
    archive, cell, task = job
    native, ep, disk, rows = next(e for e in R["records"]("v29", archive, cell) if e[1]["task"] == task)
    gold, case = G["GOLD"][cell, task], CASES[cell, task]
    clock = gold["clock"] == "provider estimate"
    rows.sort(key=lambda c: c["call"])
    original = I["trace"](native, ep, disk, rows, clock)
    states = original.pop("states")
    assert original == {k:v for k,v in gold["v29"].items() if k != "observed"} and original["exact"]
    assert I["sha"](native) == G["C"]["PIN"]
    current = I["trace"](FROZEN, ep, disk, rows, clock, states)
    current.pop("states", None)
    assert current == original
    lib = I["LIB"]
    replay = lib["replay"]
    events = []
    calls = disk["calls"]

    def wrap(helper, version, records, episode):
        cls = helper["run"].__globals__["module_for"](version).Loom
        old, basket = cls.act, cls.proven_basket

        def act(self, name, args, preview=False):
            if not preview and self.step == len(calls)-1 and calls[self.step] == dict(name=name, args=args):
                events.append(sample(self, disk["canonical_calls"][self.step]["name"]))
            return old(self, name, args, preview)

        def fallback(self):
            events.append(sample(self, "proven_basket"))
            return basket(self)

        cls.act, cls.proven_basket = act, fallback
        try:
            return replay(helper, version, records, episode)
        finally:
            cls.act, cls.proven_basket = old, basket

    lib["replay"] = wrap
    try:
        measured = I["trace"](FROZEN, ep, disk, rows, clock, states)
    finally:
        lib["replay"] = replay
    measured.pop("states", None)
    changes = [k for k in current if measured.get(k) != current[k]]
    assert measured["exact"] and set(changes) <= {"events", "previews"}, (cell, task, changes)
    assert events and events[-1]["before"] == len(calls)-1 and events[-1]["method"] != "proven_basket", (cell, task)
    print("verified", cell, task[:12], flush=True, file=sys.stderr)
    return dict(cell=cell, task=task, outcome=case["outcome"], correct=case["correct"],
                requests=current["matched"], actions=current["prefix"], observer_changes=changes, events=events)


def main(root):
    assert H["C"]["source"]().encode() == FROZEN.read_bytes()
    jobs = [(root, cell, task) for cell, task in CASES]
    assert len(jobs) == 22
    with ProcessPoolExecutor(2) as pool:
        rows = list(pool.map(run, jobs))
    return dict(sha256=I["sha"](FROZEN), episodes=rows)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])), indent=1))
