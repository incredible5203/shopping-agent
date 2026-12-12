"""v12's dispatch at sasu_v8's (and train v1's) executed race-50 checkouts, under the requirements each run had heard
(written out by hand from the shopper replies), for several step limits. Independent of e2-veto/sim_own.py."""
import sys
sys.dont_write_bytecode = True
import os, json, pickle, re, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myh

AGENT = sys.argv[1]
EPS = pickle.load(open(sys.argv[2], 'rb'))
m, client = myh.load(AGENT)

BY_FAMILY = collections.defaultdict(list)
for e in EPS:
    BY_FAMILY[e['body']['family']].append(e['body'])
TOOLS = {f: myh.world_schemas(bs) for f, bs in BY_FAMILY.items()}

NEEDS = {
    't-7ba534058f': {"Women's Flats and Heels": ['style: moccasin']},
    't-90248eebd2': {"Women's Flats and Heels": ['style: moccasin'], 'Computer Memory': ['form factor: sodimm']},
    't-3f23344262': {'Green, Black & Classic Tea': ['tea format: loose leaf', 'pack type: large serve']},
    't-bea985d140': {'Ceiling Lights': ['light effects: flashing']},
}
CASES = [('sasu_v8', 't-7ba534058f', '5DZ'), ('sasu_v8', 't-7ba534058f', '5Et'),
         ('sasu_v8', 't-90248eebd2', '5DZ'), ('sasu_v8', 't-90248eebd2', '5Et'),
         ('sasu_v8', 't-3f23344262', '5DZ'), ('sasu_v8', 't-3f23344262', '5Et'),
         ('sasu_v8', 't-bea985d140', '5DZ'),
         ('train', 't-bea985d140', '5CA'), ('train', 't-bea985d140', '5FR')]


def cart_before(calls, j):
    cart = {}
    for c in calls[:j]:
        if c['role'] not in ('cart', 'cart_view'):
            continue
        o = c['obs']
        if isinstance(o, dict) and set(o) - {'refusal'} and len(o) == 2 and any(isinstance(v, list) and v and all(isinstance(x, str) for x in v) for v in o.values()):
            o = next(v for v in o.values() if isinstance(v, dict))
        rows = None
        for v in (o.values() if isinstance(o, dict) else []):
            if isinstance(v, list) and v and all(isinstance(r, dict) for r in v):
                rows = v
        if rows is None:
            continue
        new = {}
        for r in rows:
            ident = next((x for x in r.values() if isinstance(x, str) and myh.PID.match(x)), None)
            count = next((x for k, x in r.items() if isinstance(x, int) and not isinstance(x, bool) and re.search('count|amount|qty', k, re.I) and not re.search('price|charge|subtotal', k, re.I)), None)
            if ident and count:
                new[ident] = count
        cart = new
    return cart


def run_case(agent, task, val, limit, attempts=3, at=None):
    e = next(x for x in EPS if x['name'] == agent and x['task'] == task and x['val'].startswith(val))
    body = e['body']
    calls = myh.flat_calls(body)
    buys = [k for k, c in enumerate(calls) if c['role'] == 'buy']
    j = buys[-1] if at is None else at
    cart = cart_before(calls, j)
    fam = body['family']
    tools = TOOLS[fam]
    keys = myh.KEYS[fam]
    # sections of the cart lines, read by the agent's own category key
    ep0, _ = myh.build(m, client, body, calls, j, [], cart, limit, tools, keys)
    secs = {l: myh.section(ep0, l) for l in cart}
    order = list(dict.fromkeys(secs.values()))
    items = [(s, s, sum(q for l, q in cart.items() if secs[l] == s), NEEDS[task].get(s, [])) for s in order]
    ep, store = myh.build(m, client, body, calls, j, items, cart, limit, tools, keys)
    buy = ep.roles['buy']
    left0 = ep.left()
    stuck = ep.ruled_lines(read=True)
    out = []
    for n in range(attempts):
        before = dict(store.cart)
        log0 = len(store.log)
        text = myh.checkout(ep, buy, n)
        acts = store.log[log0:]
        out.append((text[:260].replace('\n', ' '), acts, store.ended))
        if store.ended or ep.finished or store.cart != before:
            break
    kinds = [t.get('kind') for t in ep.trace if isinstance(t, dict) and t.get('kind') in
             ('ruled_swap', 'late_ruled_decline', 'ruled_decline', 'ruled_again', 'proven_order', 'proven_order_no_room',
              'forced_refuse', 'ruling_overruled', 'line_hold', 'fit_hold', 'proven_order_held', 'proven_order_unmatched')]
    return {'agent': agent, 'task': task, 'val': val, 'passed': body['passed'], 'checkout_step': calls[j]['step'],
            'limit': limit, 'left': left0, 'cart': cart, 'items': items, 'stuck': stuck, 'attempts': out,
            'ended': store.ended, 'trace': kinds}


if __name__ == '__main__':
    limits = {'t-7ba534058f': [39, 40, 41, 42], 't-90248eebd2': [39, 40, 41], 't-3f23344262': [50],
              't-bea985d140': [40, 41, 42]}
    for agent, task, val in CASES:
        for lim in limits[task]:
            r = run_case(agent, task, val, lim)
            print(f"{agent} {task} {val} pass={r['passed']} checkout@{r['checkout_step']} limit={lim} left={r['left']} cart={r['cart']}")
            print(f"    needs={[(i[0], i[3]) for i in r['items']]} stuck={r['stuck']}")
            for k, (text, acts, ended) in enumerate(r['attempts']):
                print(f"    attempt {k + 1}: acts={acts} ended={ended}")
                print(f"       says: {text}")
            print(f"    trace={r['trace']}")
