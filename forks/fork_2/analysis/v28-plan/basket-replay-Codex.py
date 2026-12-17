"""Trace v27 checkout holds on the native v26 and v27 recordings with strict stop rules."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
import runpy
import sys
import tempfile


HERE = Path(__file__).resolve().parent
TRIAL = runpy.run_path(str(HERE / "basket-Codex.py"))
P = runpy.run_path(str(HERE.parent / "v27-paid/impact-Codex.py"))
R = P["R"]


def observe(path, ep, disk, rows, states):
    events = []
    def summary(a):
        return dict(step=a.step, turn=a.loop_calls, contacts=a.msg_used, cart_at=a.cart_at,
                    pending=len(a.checkout_pending), quote=bool(a.checkout_quote_pending),
                    attempts=len(a.checkout_reads), version=a.version)

    def wrap(original, name):
        def track(a, *args, **kwargs):
            before = summary(a)
            value = original(a, *args, **kwargs)
            after = summary(a)
            if name in ("refresh_checkout", "checkout_refused", "purchase_hold") or before != after:
                events.append(dict(method=name, before=before, after=after,
                                   reason=value if name == "purchase_hold" else None))
            return value
        return track
    helper_lib = P["LIB"]
    orig = helper_lib["replay"]
    def instrument(helper, version, records, episode):
        cls = helper["run"].__globals__["module_for"](version).Loom
        for name in ("refresh_checkout", "checkout_observed", "checkout_refused", "purchase_hold"):
            setattr(cls, name, wrap(getattr(cls, name), name))
        return orig(helper, version, records, episode)
    helper_lib["replay"] = instrument
    try:
        baseline = P["trace"](path, ep, disk, rows, False, states)
    finally:
        helper_lib["replay"] = orig
    assert baseline["exact"]
    assert Counter(e["reason"] for e in events if e["method"] == "purchase_hold" and e["reason"]) == baseline["vetoes"]
    return events


def measure(job):
    root, version, name, selected, paths = job
    R["PLAN"]["HISTORY"] = P["read"](HERE.parent / (version+"-paid/results-Codex.json"))["cells"]
    report = []
    for path, ep, disk, rows in R["records"](version, root, name):
        if ep["task"] not in selected:
            continue
        rows.sort(key=lambda r:r["call"])
        assert [r["call"] for r in rows] == list(range(1,ep["inference_calls"]+1))
        native = P["trace"](path, ep, disk, rows, False)
        assert native["exact"] and native["vetoes"] == selected[ep["task"]]
        states = native["states"]
        events = observe(TRIAL["BASE"], ep, disk, rows, states)
        tests = {}
        for mode, source in paths.items():
            reply = P["trace"](source, ep, disk, rows, False, states)
            tests[mode] = {k:reply.get(k) for k in ("exact","matched","prefix","reason")}
        report.append(dict(version=version, cell=name, task=ep["task"], win=ep["verdict"]["correct"],
                           calls=len(rows), store_steps=len(disk["calls"]), contacts=len(disk["messages"]),
                           terminal=disk["termination_code"], charged_cents=[o["charged"] for o in disk["orders"]],
                           holds=native["vetoes"], calls_to_checkout=events, tests=tests))
    return report


def main(older, latest):
    assert P["sha"](TRIAL["BASE"]) == TRIAL["PIN"]
    jobs=[]
    with tempfile.TemporaryDirectory() as work:
        paths={}
        for arm in ("two","all"):
            temp = Path(work)/(arm+".py")
            temp.write_text(TRIAL["trial"](TRIAL["BASE"].read_text(), arm))
            paths[arm] = temp
        for v, root in (("v26", older),("v27", latest)):
            facts = P["read"](HERE.parent / (v+"-paid/impact-Codex.json"))
            cases = facts.get("selected",facts.get("episodes"))
            for name in P["CELLS"]:
                selected = {c["task"]:c.get("native",c)["vetoes"] for c in cases
                            if c["cell"]==name and c.get("native",c).get("vetoes")}
                if selected:
                    jobs.append((root,v,name,selected,paths))
        with ProcessPoolExecutor(max_workers=3) as pool:
            result = [r for group in pool.map(measure,jobs) for r in group]
    for v in ("v26","v27"):
        assert sum(sum(r["holds"].values()) for r in result if r["version"]==v)==27
    return dict(control=TRIAL["PIN"], selected="All episodes with local checkout vetoes on either recorded version",
                cases=result)


if __name__ == "__main__":
    print(json.dumps(main(*map(Path,sys.argv[1:])), indent=2))
