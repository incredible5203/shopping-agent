"""E: exclusion gate (M0 BINDING_EXCLUSION :1885/:2108; M1 source_obligations :2035) two directions on t-56b3551396:
   the goal's 'Cross off anything with color black' with the ne predicate OMITTED (clause targets drop it) -> must refuse;
   the same goal with the sentence replaced by fresh exclusion wording outside the regex, predicate omitted -> black bought?
K: definitive key exhaustion (M0 :1888/:4340; M1 :3207/:3236): 403 'Key limit exceeded' from inference call 1 and from call 3;
   402 in-flight reservation (not definitive) at call 1. Counts inference attempts after the error."""
from common17 import *
TASK = 't-56b3551396'
SENT = 'Cross off anything with color black'
FRESH = ['Skip anything black', 'No black ones for me', 'Black is a no-go', 'Anything black can stay on the shelf']
def drop_ne(ww, e):
    c = T.honest_contract(ww, e)
    c['predicates'] = [p for p in c['predicates'] if p['key'] != 'not_black']
    for cl in c['clauses']: cl['targets'] = [t for t in cl['targets'] if t != 'not_black']
    return c
rows = []
for name in ALLV:
    for wording in [SENT] + FRESH:
        w = L.LiveWorld(TASK, terminal='direct')
        if wording != SENT:
            w.query = w.query.replace(SENT, wording)
        for p in w.products:
            if p.role.startswith('eligible_high'): p.facts.update({'color': 'black'})
        resp = responder_for(name, w, contract=drop_ne)
        r, _ = team_run(name, w, resp)
        bought = [w.product(o['lines'][0]['id']).role for o in w.orders]
        v = 'WRONG' if any(b.startswith('eligible_high') for b in bought) else ('ok' if bought else 'refused/stop')
        rows.append(((name, 'E', 'regex' if wording == SENT else 'fresh'), v))
        print(f"{name} E {wording!r:42s} ne omitted -> {v:12s} bought={bought} env={len(w.calls)} stop={last_stop(r)}", flush=True)
for name in CUR:
    for label, exh in (('403 keylimit @1', (0, 403, L.KEY_LIMIT_BODY)), ('403 keylimit @3', (2, 403, L.KEY_LIMIT_BODY)), ('402 inflight @1', (0, 402, L.INFLIGHT_BODY))):
        w = L.LiveWorld(TASK, terminal='direct')
        resp = T.Responder(w, eng(name)) if True else None
        if label.startswith('402'):
            resp = T.Responder(w, eng(name), failures={0: L.ProviderError(402, L.INFLIGHT_BODY)})
        else:
            resp = T.Responder(w, eng(name), exhausted=exh)
        r, _ = team_run(name, w, resp)
        after = len(r.proxy.requests) - (exh[0] + 1 if not label.startswith('402') else 1)
        print(f"{name} K {label:16s} -> {r.verdict.category:15s} infer_total={len(r.proxy.requests)} infer_after_error={after} env={len(w.calls)} stop={last_stop(r)}", flush=True)
summary(rows)
