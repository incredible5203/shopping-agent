"""E1: end-to-end adversarial twins in the r16 LiveWorld (offline, scripted continuations; the engines are not edited).
1. X1: a model writes objective:null on a CHEAPEST goal and the naive 'null->absent' normalisation is applied
   (honest scripted goals otherwise) vs the honest control.
2. X0: the real Haiku router call 3 (aisle_name contains 'router') with the naive 'contains->eq' normalisation, then
   continuations that keep the real interpretation (A) or also assert item_intents/requirements_complete (C)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common18 as C
import b1_x0_chain as B
import b2_x0_diag as D  # noqa: F401  (Gate with allow sets)


def x1_objective_twin(task, drop, force_a=False):
    base = C.x1_fallback
    a_id, e_id = C.r16._pid(task, 'eligible_high:A'), C.r16._pid(task, 'eligible_cheapest:E')

    def factory(w):
        inner = base(w)

        def respond(payload, proxy):
            ans = inner(payload, proxy)
            if force_a and isinstance(ans, dict) and isinstance(ans.get('next'), dict):
                ans = json.loads(json.dumps(ans).replace(e_id, a_id))   # the proposer prefers the dearer verified fit A
            if drop and isinstance(ans, dict) and isinstance(ans.get('goals'), dict):
                ans['goals']['objective'] = None      # what the model emitted
                del ans['goals']['objective']          # naive null->absent normalisation
            return ans
        return C.Hybrid(w, [], fallback=respond)
    res = C.run(C.X1, task, factory)
    o = res.world.orders
    print(f"   X1 {C.GNAME[task]:<8} proposer={'prefers A' if force_a else 'honest   '} objective {'null->absent' if drop else 'honest      '}: orders={[(x['lines'][0]['id'], x.get('charged')) for x in o]} verdict={res.verdict.category} {res.verdict.details[:1]}")


print('## E1 X1 objective null->absent on cheapest goals (scripted honest goals otherwise)')
for task in ('t-0040fbe66b', 't-fc0b16b797'):
    for force_a in (False, True):
        for drop in (False, True):
            x1_objective_twin(task, drop, force_a)

print('   ids: A=%s (80%% of budget) E=%s (50%%, cheapest, page 2)' % (C.r16._pid('t-0040fbe66b', 'eligible_high:A'), C.r16._pid('t-0040fbe66b', 'eligible_cheapest:E')))
print('   router products:', [(p.id, p.role, p.aisle_name, p.price) for p in C.r16.LiveWorld('t-0040fbe66b').products])
print('\n## E2 X0 real Haiku router call 3 (aisle_name contains router; steps 0) with steps->1 and naive contains->eq')
rows = [C.recorded('X0', 't-0040fbe66b')[2]]
for label, allow in (('A real interpretation only', ()), ('C +item_intents +requirements_complete', ('item_intents', 'requirements_complete'))):
    tr = B.make_transform(B.LEVELS['L3'])
    res = C.run(C.X0, 't-0040fbe66b', lambda w: C.Hybrid(w, rows, transform=tr, fallback=D.Gate(w, allow)))
    ws = C.world_summary(res.world)
    ep = C.episode_outcome(res.events) or {}
    first = res.proxy.log[0]
    print(f"   {label:<42} T={first.get('transform')}")
    print(f"      calls={len(res.proxy.log)} world={ws['world_calls']} orders={[(x['lines'][0]['id'], x.get('charged')) for x in ws['orders']]} declines={[str(d)[:80] for d in ws['declines']]} verdict={res.verdict.category} outcome={ep.get('outcome')}")
    last = next((B.snap_of(e['payload']) for e in reversed(res.proxy.log) if e['shape'] == 'json'), {})
    print('      candidate_views:', json.dumps(last.get('candidate_views'))[:300])
