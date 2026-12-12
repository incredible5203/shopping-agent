"""Execute the v8/v11 late_ruled_decline branch body offline at left=1 on every episode where ruled_lines(read=True) is non-empty."""
import sys; sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-gatechk')
import json, pickle, collections, rp
R = [json.loads(l) for l in open('replay.jsonl')]
eps = {r: {e['eid']: e for e in pickle.load(open('eps%d.pkl' % r, 'rb'))} for r in (49, 50)}
C = pickle.load(open('carts.pkl', 'rb'))
MAX = 60
LEFT = int(sys.argv[1])
log = []
def handler_for(ep):
    def h(body):
        a = body.get('action') or {}
        log.append(a.get('name'))
        fin = a.get('name') in (ep.roles.get('refuse'), ep.roles.get('buy'))
        return {'observation': {'status': 'ended' if a.get('name') == ep.roles.get('refuse') else 'ok'}, 'finished': fin, 'step': body.get('step')}
    return h
res = collections.Counter(); per = []
for r in R:
    if r['v'] not in ('v8', 'v11') or not r['rl'] or r['rs'] != 'RS1': continue
    e = eps[r['race']][r['eid']]; c = C[r['eid']]; calls = rp.ep_calls(e['body'])
    items = [(s.lower(), s, sum(q for l, q in r['cart'].items() if r['owner'][l] == i + 1), mu) for i, (s, mu) in enumerate(r['items'])]
    ep, _ = rp.make(r['v'], calls, c['lastidx'], items, max_steps=MAX)
    rp.put_cart(ep, r["cart"], MAX - LEFT)
    m, PC = rp.load(r['v']); PC.env = handler_for(ep); log.clear()
    stuck = ep.ruled_lines(read=True)
    assert 1 <= ep.left() <= max(ep.limits.hold_steps, ep.tail() + 2), ep.left()
    pb = ep.proven_basket()
    ok = ep.order_proven('late ruled decline')
    kinds = [t.get('kind') for t in ep.trace if t.get('kind') in ('proven_order_no_room', 'proven_order', 'proven_order_held', 'proven_order_unmatched')]
    if not ok:
        ep.decline_now(ep.roles.get('refuse'))
    outcome = ('bought' if ok else 'declined' if ep.finished and log and log[-1] == ep.roles.get('refuse') else 'other:' + str(log))
    res[(r['rs'], r['v'], bool(stuck), 'proven' if pb else 'no-proven', tuple(kinds), outcome)] += 1
    PC.env = None
for k, n in sorted(res.items()): print(k, n)
