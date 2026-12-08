"""Validator-level mutations of REAL recorded X0/X1 response bodies (run3), replayed at no cost.
For each case: mutate one recorded response body, replay the episode, and report whether each
compile was accepted, the first rejection and the number of world calls."""
import copy, json, re, sys, threading, time
from types import SimpleNamespace
sys.path.insert(0, "/tmp/oro-private-test-deps"); sys.path.insert(0, "/work/_tensor/oro/private/oro/tests")
import r16_live_worlds as r16

CALLS = "/work/_tensor/oro/private/oro/notes/submissions/r17-m0-hot2-2026-12-07/real-inference-repro/run3/calls.jsonl"
ROOT = "/work/_tensor/oro/private/oro"
ART = {"X0": ROOT + "/miners/03_mixed_adaptive/agent.py", "X1": ROOT + "/miners/03_mixed_adaptive/agent_v1.py"}
ALL = [json.loads(l) for l in open(CALLS)]


def episode_rows(slot, task):
    return [r for r in ALL if r["episode"] == f"{slot}:{task}" and not r.get("capped")]


def run(slot, task, mutations, art=None):
    """mutations: {index: fn(decoded_dict)->dict|str}  (fn may also return a raw string)"""
    rows = copy.deepcopy(episode_rows(slot, task))
    for k, fn in mutations.items():
        body = rows[k]["response"]
        msg = body["choices"][0]["message"]
        try:
            decoded = json.loads(msg["content"])
        except ValueError:
            decoded = msg["content"]
        new = fn(decoded)
        msg["content"] = new if isinstance(new, str) else json.dumps(new)
        body["choices"][0]["finish_reason"] = "stop"
    module = r16.load_engine(slot, path=art or ART[slot])
    applied = []
    if slot == "X0":
        orig = module.LivePlan.apply
        def apply(self, patch, step):
            try:
                orig(self, patch, step); applied.append(("ok", None))
            except Exception as e:
                applied.append(("rej", f"{type(e).__name__}: {str(e)[:160]}")); raise
        module.LivePlan.apply = apply
    else:
        orig = module.TransactionWorkflow.install
        def install(self, proposal):
            try:
                orig(self, proposal); applied.append(("ok", None))
            except Exception as e:
                applied.append(("rej", f"{type(e).__name__}: {str(e)[:160]}")); raise
        module.TransactionWorkflow.install = install
    world = r16.LiveWorld(task, search="complete")

    class P(r16.HarnessProxy):
        def __init__(s):
            super().__init__(world, responder=None); s.q = list(rows)
        def _inference(s, j):
            s.requests.append(j)
            if not s.q:
                return None, {"kind": "network", "status": None, "body": "no response"}
            r = s.q.pop(0)
            if r.get("status") != 200:
                return None, {"kind": "upstream", "status": r.get("status"), "body": str(r.get("response"))[:200]}
            return copy.deepcopy(r["response"]), None
    proxy = P(); module.ProxyClient = lambda **k: proxy
    clock = {"t": 1000.0}
    def mono():
        clock["t"] += 0.001; return clock["t"]
    module.time = SimpleNamespace(monotonic=mono, time=time.time, sleep=lambda s: None, perf_counter=time.perf_counter,
                                  perf_counter_ns=time.perf_counter_ns, monotonic_ns=lambda: int(mono() * 1e9), process_time=time.process_time)
    ev = []
    err = None
    try:
        module.run_episode(world.episode(), telemetry=ev)
    except Exception as e:
        err = repr(e)[:200]
    return {"applied": applied, "world_calls": [c.get("name") for c in world.calls], "orders": world.orders,
            "messages": world.messages, "outcome": next((e.get("outcome") for e in ev if e.get("event") == "episode"), None), "error": err,
            "requests": len(proxy.requests)}

# ---------------------------------------------------------------- X0 real-body variants

def steps_int(d):
    for p in d.get("procedures", []):
        if not isinstance(p.get("steps"), int): p["steps"] = 1
        if not isinstance(p.get("questions"), int): p["questions"] = 0
    return d

def drop_procs(d):
    d["procedures"] = []; return d

def complete_true(d):
    d["requirements_complete"] = True; return d

def contains_to_eq(d):
    for r in d.get("requirements", []):
        if r.get("op") == "contains": r["op"] = "eq"
    return d

def drop_contains(d):
    d["requirements"] = [r for r in d.get("requirements", []) if r.get("op") != "contains"]; return d

def close_raw(d):
    sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-mixed/mut")
    from corpus import close_truncated
    return close_truncated(d if isinstance(d, str) else json.dumps(d))

def first_object(d):
    text = d if isinstance(d, str) else json.dumps(d)
    obj, end = json.JSONDecoder().raw_decode(text.strip())
    return json.dumps(obj)

def fence(d): return "```json\n" + json.dumps(d) + "\n```"
def prefix(d): return "Here is the JSON patch:\n" + json.dumps(d)
def compose(*fs):
    def f(d):
        for g in fs: d = g(d)
        return d
    return f

# ---------------------------------------------------------------- X1 real-body variants

OPS = {"==": "eq", "=": "eq", "<=": "le", ">=": "ge", "<": "lt", ">": "gt", "!=": "ne", "in": "one_of"}
def x1_norm_ops(d):
    for t in ((d.get("goals") or {}).get("tests") or {}).values():
        if t.get("op") in OPS: t["op"] = OPS[t["op"]]
    return d
def x1_norm_objective(d):
    g = d.get("goals") or {}
    o = g.get("objective")
    if isinstance(o, dict) and o.get("kind", o.get("type")) not in ("none", "payable_total", "lexicographic", "pareto", None):
        g["objective"] = {"kind": "payable_total", "quote": o.get("quote")}
    return d
def x1_complete_true(d):
    if isinstance(d.get("goals"), dict): d["goals"]["complete"] = True
    return d
def x1_profile_list(d):
    if isinstance(d.get("profile"), dict): d["profile"] = []
    return d

CASES = {
    "X0": {
        "t-fc0b16b797": {"V0 as recorded": {}, "V1 call0 steps->int": {0: steps_int}, "V2 call0 procedures dropped": {0: drop_procs},
                          "V3 call0 steps->int + complete:true": {0: compose(steps_int, complete_true)},
                          "V4 call2 complete:true": {2: complete_true}, "V5 call2 fenced": {2: fence}, "V6 call2 prose prefix": {2: prefix},
                          "V7 calls 2,6,7 complete:true": {2: complete_true, 6: complete_true, 7: complete_true},
                          "T1 call1 Sonnet truncation closed": {1: close_raw}},
        "t-0040fbe66b": {"V0 as recorded": {}, "V1 call0 steps->int": {0: steps_int}, "V2 call0 procedures dropped": {0: drop_procs},
                          "V8 call2 contains->eq": {2: contains_to_eq}, "V9 call2 contains dropped": {2: drop_contains},
                          "V10 call2 contains->eq + steps int": {2: compose(contains_to_eq, steps_int)},
                          "T1 call1 Sonnet truncation closed": {1: close_raw}},
        "t-20fcb00ff0": {"V0 as recorded": {}, "V1 call0 steps->int": {0: steps_int}, "V8 call0 contains->eq + steps int": {0: compose(contains_to_eq, steps_int)},
                          "V9 call0 contains dropped + steps int": {0: compose(drop_contains, steps_int)},
                          "V11 call2 contains->eq + steps int": {2: compose(contains_to_eq, steps_int)}},
    },
    "X1": {
        "t-0040fbe66b": {"V0 as recorded": {}, "W1 call1 ops normalized": {1: x1_norm_ops}, "T2 call2 Luna length: first object only": {2: first_object}, "T3 call5 Luna 2-object: first object only": {5: first_object},
                          "W2 call1 ops+objective normalized": {1: compose(x1_norm_ops, x1_norm_objective)},
                          "W3 call0 ops+objective+complete": {0: compose(x1_norm_ops, x1_norm_objective, x1_complete_true)}},
        "t-20fcb00ff0": {"V0 as recorded": {}, "W2 call1 ops+objective normalized": {1: compose(x1_norm_ops, x1_norm_objective)},
                          "W3 call0 ops+objective+complete": {0: compose(x1_norm_ops, x1_norm_objective, x1_complete_true)}},
        "t-fc0b16b797": {"V0 as recorded": {}, "W2 call1 ops+objective normalized": {1: compose(x1_norm_ops, x1_norm_objective)}, "W1 call1 ops normalized only": {1: x1_norm_ops}, "T3 call4 Luna+commentary: first object only": {4: first_object},
                          "W3 call0 ops+objective+complete": {0: compose(x1_norm_ops, x1_norm_objective, x1_complete_true)}},
    },
}

if __name__ == "__main__":
    slot = sys.argv[1]
    art = sys.argv[2] if len(sys.argv) > 2 else None
    out = {}
    for task, cases in CASES[slot].items():
        for name, muts in cases.items():
            r = run(slot, task, muts, art=art)
            out[f"{task} {name}"] = r
            first_rej = next((a[1] for a in r["applied"] if a[0] == "rej"), None)
            print(f"{slot} {task} {name:40s} applied={[a[0] for a in r['applied']]} world={len(r['world_calls'])} {r['world_calls'][:6]} orders={len(r['orders'])} outcome={r['outcome']} req={r['requests']} first_rej={first_rej}", flush=True)
    json.dump(out, open(f"/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-mixed/mut/v_real_{slot}{'_' + art.split('/')[-1] if art else ''}.json", "w"), indent=1, default=str)
