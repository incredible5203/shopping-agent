"""Count local work while replaying the immutable observations and original clocks."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "v29-paid"
A = runpy.run_path(str(OLD / "impact-Codex.py"))
C = runpy.run_path(str(HERE / "choice-Codex.py"))
R, LIB = A["R"], A["LIB"]
EXPECTED = {(r["cell"],r["task"]):r for r in A["read"](OLD / "impact-Codex.json")["episodes"]}


def measure(path, ep, disk, rows, expected, states):
    history, counts = [], Counter()
    orig = LIB["replay"]
    old = A["SOURCES"]["v29"]

    def instrument(helper, slot, records, current):
        m = helper["run"].__globals__["module_for"](slot)
        cls = m.Loom
        spell, offer, proven = m._spelled, cls.offer_choices, cls.proven_candidates
        context = []

        def words(value):
            if context and value in context[-1]["due"]:
                f = sys._getframe(1)
                if f.f_code.co_name in ("offer_choices", "rank", "<genexpr>") and f.f_locals.get("step") == value:
                    counts["step_spellings"] += 1
            return spell(value)

        def candidates(a, n, *args, **kw):
            result = proven(a, n, *args, **kw)
            f = sys._getframe(1)
            if context and f.f_code is offer.__code__ and "match" in f.f_locals:
                nmatch = len(f.f_locals["match"])
                context[-1]["candidates"].append([n,len(result)])
                if not result and nmatch == 1:
                    counts["no_ids"] += 1
            return result

        def observe(a, lines=None):
            pending = list(a.choice_due())
            if not pending:
                return offer(a, lines)
            pre = dict(due=pending, caller=sys._getframe(1).f_code.co_name, candidates=[],
                       proposed=list(lines or []), step=a.step, revision=a.version,
                       contacts=a.msg_used, full=len(a.full), owners=[x.name for x in a.items])
            context.append(pre)
            try:
                allowed = offer(a, lines)
            finally:
                context.pop()
            pre.update(allowed=allowed, sent=a.msg_used-pre["contacts"], left=list(a.choice_due()))
            history.append(pre)
            counts["offer"] += 1
            counts["allowed"] += int(bool(allowed))
            counts["sent"] += pre["sent"]
            return allowed

        m._spelled, cls.offer_choices, cls.proven_candidates = words, observe, candidates
        return orig(helper, slot, records, current)

    LIB["replay"] = instrument
    A["SOURCES"]["v29"] = path
    try:
        result = A["trace"]("v29", ep, disk, rows, expected["clock"]=="provider estimate", states)
    finally:
        A["SOURCES"]["v29"] = old
        LIB["replay"] = orig
    recorded = result.pop("states",None)
    return result, history, counts, recorded


def group(job):
    root, locations, name, offset, parts = job
    R["PLAN"]["HISTORY"] = A["read"](OLD / "results-Codex.json")["cells"]
    for path, digest in locations.values():
        assert A["sha"](path) == digest
    out = []
    for i, (frozen, ep, disk, rows) in enumerate(R["records"]("v29",root,name)):
        if i % parts != offset:
            continue
        assert A["sha"](frozen) == C["PIN"]
        rows.sort(key=lambda r:r["call"])
        expected = EXPECTED[name,ep["task"]]
        states, arms = None, {}
        for arm,(path,pin) in locations.items():
            result, history, counts, ref = measure(path,ep,disk,rows,expected,states)
            if arm == "base":
                assert result == expected["v29"]
                before = history
                states = ref
            if arm != "unsafe":
                assert result == expected["v29"] and history == before, (arm, name, ep["task"], result)
            arms[arm] = dict(exact=result["exact"], matched=result["matched"], prefix=result["prefix"],
                             reason=result.get("reason"), operations=counts)
        for arm in ("trial","spelling","empty"):
            assert arms[arm]["operations"]["step_spellings"] <= arms["base"]["operations"]["step_spellings"]
        out.append(dict(cell=name, task=ep["task"], credit=expected["credited"], histories=before, arms=arms))
    return out


def main(root):
    with TemporaryDirectory() as work:
        sources = C["arms"]()
        locations = {}
        for name in ("base","spelling","empty","trial","unsafe"):
            path = Path(work) / (name+".py")
            path.write_text(sources[name])
            locations[name] = path, A["sha"](path)
        jobs = [(root, locations, cell, offset, s) for cell in A["CELLS"]
                for s in [3 if A["CELLS"][cell][0] == 1 else 1] for offset in range(s)]
        with ProcessPoolExecutor(max_workers=4) as pool:
            rows = sorted([r for rs in pool.map(group,jobs) for r in rs],key=lambda r:(r["cell"],r["task"]))
        assert len(rows)==len(EXPECTED)==74
        totals = {}
        for arm, (path, pin) in locations.items():
            data = [r for r in rows if r["arms"][arm]["exact"]]
            counts = sum((Counter(r["arms"][arm]["operations"]) for r in data),Counter())
            totals[arm] = dict(sha256=pin, complete=len(data), wins=sum(r["credit"] for r in data),
                               with_duty=sum(bool(r["histories"]) for r in data),
                               won_with_duty=sum(bool(r["histories"]) and r["credit"] for r in data),counts=counts)
        assert totals["trial"]["counts"]["step_spellings"] < totals["base"]["counts"]["step_spellings"]
        return dict(totals=totals, episodes=rows)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=1))
