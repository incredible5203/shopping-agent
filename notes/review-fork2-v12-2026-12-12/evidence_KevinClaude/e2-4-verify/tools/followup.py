"""(1) t-90248eebd2 run 0: if the model follows v12's hold note and carts p-1c18bb4ab855 (or the other two listings the
note names), what does v12's dispatch do at the next checkout? (2) with the request's probable CL9 need added, is
there a proven memory listing in run 1's state (the late branch's proven-order route)?"""
import sys
sys.dont_write_bytecode = True
import os, json, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myh
import cases as C
m, client = C.m, C.client
def ep_for(val, cart, needs_mem, limit, at_step=None):
    e = next(x for x in C.EPS if x['name'] == 'sasu_v8' and x['task'] == 't-90248eebd2' and x['val'].startswith(val))
    body = e['body']; calls = myh.flat_calls(body)
    j = [k for k, c in enumerate(calls) if c['role'] == 'buy'][-1]
    fam = body['family']
    items = [("Women's Flats and Heels", "Women's Flats and Heels", 3, ['style: moccasin']), ('Computer Memory', 'Computer Memory', 3, needs_mem)]
    return myh.build(m, client, body, calls, j, items, cart, limit, C.TOOLS[fam], myh.KEYS[fam])
for alt in ('p-1c18bb4ab855', 'p-667ff99bf54d', 'p-099fce8dd080'):
    ep, store = ep_for('5DZ', {'p-7342ff488efa': 3, alt: 3}, ['form factor: sodimm'], 39)
    print('run0 cart with', alt, 'left', ep.left(), 'stuck', ep.ruled_lines(read=True))
    t = myh.checkout(ep, ep.roles['buy'])
    print('    ->', t[:220].replace('\n', ' '), '| acts', store.log, '| ended', store.ended)
    rec = ep.full.get(alt) or ep.rows.get(alt) or {}
    print('    title:', str(rec.get('title'))[:120])
for needs in (['form factor: sodimm'], ['form factor: sodimm', 'cas latency: cl9']):
    ep, store = ep_for('5Et', {'p-7342ff488efa': 3, 'p-d13cf6b1722e': 3}, needs, 39)
    print('run1 needs', needs, 'left', ep.left(), 'proven memory candidates', ep.proven_candidates(2), 'stuck', ep.ruled_lines(read=True))
    t = myh.checkout(ep, ep.roles['buy'])
    print('    ->', t[:200].replace('\n', ' '), '| acts', store.log, '| ended', store.ended)
