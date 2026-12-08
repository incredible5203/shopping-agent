"""Replay X0 glasses with recorded responses; snapshot LivePlan state and gate answers after the last recorded response."""
import copy, json, re, sys, threading, time
from types import SimpleNamespace
sys.path.insert(0, "/tmp/oro-private-test-deps"); sys.path.insert(0, "/work/_tensor/oro/private/oro/tests")
import r16_live_worlds as r16
art, task, calls = sys.argv[1], sys.argv[2], sys.argv[3]
rec = [json.loads(l) for l in open(calls)]
rec = [r for r in rec if r['episode'] == 'X0:' + task and not r.get('capped')]
module = r16.load_engine('X0', path=art)
plans = []
orig = module.LivePlan.__init__
def init(self, *a, **k):
    orig(self, *a, **k); plans.append(self)
module.LivePlan.__init__ = init
world = r16.LiveWorld(task, search='complete')
snap = {}
class P(r16.HarnessProxy):
    def __init__(s): super().__init__(world, responder=None); s.q = list(rec)
    def _inference(s, j):
        s.requests.append(j)
        if not s.q:
            if 'state' not in snap: snap['state'] = probe()
            return None, {"kind": "network", "status": None, "body": "no response"}
        r = s.q.pop(0); return copy.deepcopy(r['response']), None
def probe():
    p = plans[-1]; out = {}
    out['requirements_complete'] = p.plan.get('requirements_complete')
    out['request_compiled'] = p.request_compiled
    out['constraint_diagnostics'] = list(p.constraint_diagnostics)[:5] if p.constraint_diagnostics else p.constraint_diagnostics
    out['clause_unresolved'] = str(p.clause_unresolved)[:300]
    out['requirements'] = [(r.get('id'), r.get('field'), r.get('op'), r.get('value'), r.get('unit')) for r in p.plan.get('requirements', [])]
    out['steps_left'] = world.max_steps - len(world.calls)
    for pid in ['p-52125033e305', 'p-91605d0676b2', 'p-eb04cd94f374', 'p-d71890ec6e22']:
        try:
            out['guard_add_' + pid] = p.guard('put_in_trolley', {'chosen_item_id': pid, 'how_many': 1}, steps_left=out['steps_left'])
        except Exception as e: out['guard_add_' + pid] = repr(e)[:200]
    r0=p.role('put_in_trolley',{'chosen_item_id':'p-52125033e305','how_many':1}); a={'chosen_item_id':'p-52125033e305','how_many':1}
    out['lines_nolines']=str(p.terminal_lines(a,{**r0,'lines_path':None})); out['lines_clean']=str(p.terminal_lines(a,{**r0,'lines_path':None,'sku_path':None}))
    out['role_add']=p.role('put_in_trolley',{'chosen_item_id':'p-52125033e305','how_many':1}); out['lines']=str(p.terminal_lines({'chosen_item_id':'p-52125033e305','how_many':1}, out['role_add'])); out['cand']=p.plan.get('candidate_items'); out['eq']=p.plan.get('expected_quantities'); out['record_bindings']=p.plan.get('record_bindings'); out['catalog_roles']=dict(p.catalog.roles); out['adv']=list(p.advisory_diagnostics)[-6:]
    try: out['guard_buy'] = p.guard('settle_trolley', {}, steps_left=out['steps_left'])
    except Exception as e: out['guard_buy'] = repr(e)[:200]
    try:
        ass = p.item_assessments('glasses', 1)
        out['assess'] = {str(k): (getattr(v, 'status', None), [str(x)[:80] for x in (getattr(v, 'unknown', []) or [])][:4], [str(x)[:80] for x in (getattr(v, 'failed', []) or getattr(v,'failures',[]) or [])][:4]) for k, v in ass.items()}
    except Exception as e: out['assess'] = repr(e)[:300]
    try: out['finishing_candidate'] = str(p.finishing_candidate())[:200]
    except Exception as e: out['finishing_candidate'] = repr(e)[:200]
    return out
proxy = P(); module.ProxyClient = lambda **k: proxy
clock = {"t": 1000.0}
def mono():
    clock["t"] += 0.001; return clock["t"]
module.time = SimpleNamespace(monotonic=mono, time=time.time, sleep=lambda s: None, perf_counter=time.perf_counter, perf_counter_ns=time.perf_counter_ns, monotonic_ns=lambda: int(mono() * 1e9), process_time=time.process_time)
ev = []
module.run_episode(world.episode(), telemetry=ev)
print(json.dumps(snap, indent=1, default=str))
for e in ev:
    if e.get('event') in ('plan_repair', 'actor_recovery', 'episode'): print(json.dumps(e, default=str)[:700])
