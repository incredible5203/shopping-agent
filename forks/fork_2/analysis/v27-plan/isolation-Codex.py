"""Probe both directions of cache reuse. Only archived local inputs and synthetic shops."""
from copy import copy, deepcopy
import json
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
C = runpy.run_path(str(HERE/"challenge-Codex.py"))
E = runpy.run_path(str(HERE/"evidence-Codex.py"))
REPLAY = runpy.run_path(str(HERE/"replay-Codex.py"))
R = REPLAY["R"]
LIB = R["LIB"]
SPACE = REPLAY["ARMS"]


def inbound(m, hit, unrelated=False):
    # A previous checkout failure excludes this sibling from the current stock.
    # Its known facts are still part of the live aisle used by bound_key.
    a = C["fixture"](m, ["closure: buckle"])
    x = "X-409"
    a.rows[x] = {**a.rows["N-730"], "code":x}
    a.checkout_stock_confirmed[x] = 0
    a.seen_order.append(x)
    old = {"closure_style": "buckle" if hit else "snap", "finish":"linen"}
    new = {"closure_style":"buckle", "finish":"linen"}
    if hit:
        new["closure_type"] = "zip"
    if unrelated:
        # This label describes an example, not the closure of the product.
        # It is one word longer than "closure", which is enough for v26's
        # inferred field binding if an earlier no-match is discarded.
        assert not hit
        old = {"finish":"linen", "decoration":"dots"}
        new = {"closure_example":"buckle", "finish":"linen"}
    a.full[x] = {**a.rows[x], "facts":old}
    a.rows_rev += 1
    assert a.line_proven(x,1) == hit and not a.review_available(x,1)
    before = deepcopy((a.bindings, a.full, a.held_cart(), a.calls, a.cost, a.msg_used, a.buys))
    observed = [{**a.rows[i], "facts":dict(new)} for i in ("N-730", "N-885")]
    # Use a blank cache against the complete observed aisle as the reference.
    reference = copy(a)
    reference.bindings, reference.trace = {}, []
    reference.full = {**a.full, **{r["code"]:r for r in observed}}
    proven = reference.line_proven("N-730",1)
    assert proven != hit
    def read(route, body):
        assert route == "/environment/call"
        assert body["action"] == dict(name="lookup_group", args={"ids":["N-730","N-885"]})
        return SimpleNamespace(data=dict(observation=deepcopy(observed),step=1,finished=False), error=None)
    m._env = SimpleNamespace(post_verbose=read)
    note = a.compare_gap()
    assert a.step == 1 and not a.compare_gap() and a.step == 1
    assert before == (a.bindings, a.full, a.held_cart(), a.calls, a.cost, a.msg_used, a.buys)
    assert not any(t["kind"]=="soft_crash" for t in a.trace)
    return dict(fresh_binding_result=proven, suggested=bool(note), follows_fresh=bool(note)==proven,
                irrelevant_example=unrelated, steps=a.step)


def measured(path, ep, disk, rows, clock):
    # Observe the actual live state at entry to the copy and after the
    # temporary assessor returns. Legitimate dispatch logs precede that copy.
    original = LIB["replay"]
    captured = []
    def hook(helper, version, records, episode):
        mod = helper["run"].__globals__["module_for"](version)
        compare = mod.Loom.compare_gap
        def enter(a):
            snapshot = {k: repr(v) for k,v in vars(a).items()}
            b = copy(a)
            captured.append((snapshot,b,len(a.trace),len(getattr(a,"bindings",{}))))
            return b
        def observe(a):
            previous = len(captured)
            note = compare(a)
            if len(captured)>previous:
                snapshot,b,events,keys = captured.pop()
                current = {k:repr(v) for k,v in vars(a).items()}
                changed = sorted(k for k in current.keys()|snapshot.keys() if current.get(k)!=snapshot.get(k))
                captured.append(dict(live_cache_present="bindings" in snapshot, prior_keys=keys,
                    added_live_keys=len(getattr(a,"bindings",{}))-keys, prior_trace_length=events,
                    added_live_logs=len(a.trace)-events, changed_live_fields=changed,
                    shared_cache=getattr(a,"bindings",None) is b.bindings,
                    shared_trace=a.trace is b.trace, advisory=bool(note)))
            return note
        mod.copy = SimpleNamespace(copy=enter)
        mod.Loom.compare_gap = observe
        return original(helper,version,records,episode)
    LIB["replay"] = hook
    try:
        result = R["replay"](path,ep,disk,rows,clock)
    finally:
        LIB["replay"] = original
    assert result["summary"]["exact"] and len(captured)==1, (path, result["summary"], len(captured))
    return captured[0]


def check(work, paid):
    base = REPLAY["BASE"]
    sources = {"frozen":base, **{k:work/(k+".py") for k in SPACE["arms"]}}
    short = {}
    for label, path in sources.items():
        pin = (SPACE["control"] if label=="frozen" else SPACE["arms"][label])["sha256"]
        assert LIB["digest"](path)==pin
        result = C["evaluate"](path.read_text())
        assert not result["changed"] and not result["veto_violations"] and len(result["preserved"])==5
        errors = result["bindings"]
        mod = C["load"](path.read_text())
        inbound_rows = [inbound(mod,hit) for hit in (False,True)]
        short[label] = dict(preserved=len(result["preserved"]), unchanged=result["cases"],
            live_cache_changes=sum(r["changed_live_cache"] for r in errors),
            live_log_changes=sum("bound_key" in r["preview_trace"] for r in errors),
            proof_flips=sum(r["after"]!=r["cold"] for r in errors),
            candidate_flips=sum(r["candidates"]!=r["cold_candidates"] for r in errors),
            inbound_disagreements=sum(not t["follows_fresh"] for t in inbound_rows), inbound=inbound_rows,
            wrong_example_note=inbound(mod,False,True)["suggested"])
    for k in ("isolation","blank_numeric","reserve"):
        assert not any(short[k][key] for key in ("live_cache_changes","live_log_changes","inbound_disagreements","proof_flips"))
    assert short["cache"]["live_log_changes"]==short["trace"]["live_cache_changes"]==2
    assert short["frozen"]["inbound_disagreements"]==short["copied_cache"]["inbound_disagreements"]==2
    for k in ("isolation","blank_numeric","reserve"):
        assert short[k]["wrong_example_note"]
    for k in ("copied_cache","selected"):
        assert short[k]["inbound"]==short["frozen"]["inbound"] and not short[k]["wrong_example_note"]
        assert not any(short[k][key] for key in ("live_cache_changes","live_log_changes","proof_flips","candidate_flips"))
    assert short["copied_only"]["live_log_changes"]==2
    experiments = {}
    for key in ("marker","label","both","raw","unsafe"):
        source = E["candidate"](sources["reserve"].read_text(), key)
        trial = C["evaluate"](source)
        experiments[key] = dict(bytes=len(source.encode()), hash=trial["sha256"], cases=trial["cases"],
            retained=len(trial["preserved"]), possible_notes=trial["observations"], veto_failures=trial["veto_violations"],
            changed_strict=trial["strict_changes"], changed_reads=trial["read_changes"], wrong_target=trial["wrong_target"])
    assert experiments["both"]["veto_failures"]
    report = R["JUDGE"].read(HERE.parent/"v26-paid/impact-Codex.json")
    record, = (r for r in report["selected"] if r["attempts"])
    _,ep,disk,rows = next(t for t in R["records"]("v26", paid, record["cell"]) if t[1]["task"]==record["task"])
    observed = {label:measured(sources[label],ep,disk,rows,record["clock"]=="provider estimate")
                for label in ("frozen","copied_only","trace","blank_numeric","selected")}
    assert not observed["selected"]["changed_live_fields"]
    return dict(arms=short, adverse_advisories_on_reserve=experiments, native={ "cell":record["cell"],
                "task":record["task"], "measurements":observed})


if __name__=="__main__":
    print(json.dumps(check(*map(Path,sys.argv[1:])),indent=2))
