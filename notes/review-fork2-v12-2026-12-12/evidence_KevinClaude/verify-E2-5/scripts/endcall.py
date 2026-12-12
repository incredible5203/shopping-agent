"""What would fork_2 v8's own call handler do with a model's ending call (refuse or buy) in the replay's reconstructed
state at a real race-51 decision point? Offline: model routes refused (503), environment answered by a stub store.
Uses e2-veto/engine51.py only as a state builder; the question asked of it (call_reply on an ending call) is new.
Usage: python3 -I endcall.py TASK VALPREFIX STEP ROLE [needs-json]   (ROLE in refuse|buy)"""
import sys, os, json, pickle, io, contextlib
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-veto')
import engine51 as E
BASE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-E2-5/'
task, valp, step, role = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
extra = json.loads(sys.argv[5]) if len(sys.argv) > 5 else {}
ver = sys.argv[6] if len(sys.argv) > 6 else 'v8'
eps = pickle.load(open(BASE + 'eps.pkl', 'rb'))
e = next(x for x in eps if x['agent'] == 'train' and x['task'] == task and x['val'].startswith(valp))
calls = E.calls_of(e['body'])
j = next(k for k, c in enumerate(calls) if c['step'] == step)
maxs = max(x['body']['step_count'] for x in eps if x['task'] == task)
cart = E.cart_at(calls, j)
V = E.Version(ver)
keys, ep0 = E.keys_for(V, calls, j)
secs = {l: (E.section_of(ep0, l) or '') for l in cart}
order = list(dict.fromkeys(secs.values()))
items = [(s.lower(), s, sum(q for l, q in cart.items() if secs[l] == s), list(extra.get(s.lower(), []))) for s in order]
ep, store = E.build(V, calls, j, items, keys=keys)
store.listings = {i: {'price': ep.price_of(i) or 0} for i in ep.rows}
store.cart = dict(cart)
E.set_cart(ep, cart, calls[j]['step'] - 1)
store.step = calls[j]['step'] - 1
ep.max_steps = maxs
if os.environ.get('BUDGET'):
    ep.budget = float(os.environ['BUDGET']); ep.brief['budget_scope'] = 'total'
if os.environ.get('PICK'):
    ep.brief['pick'] = os.environ['PICK']
name = ep.roles.get('refuse') if role == 'refuse' else ep.roles.get('buy')
call = {'id': 'c1', 'function': {'name': name, 'arguments': json.dumps({'reason': 'Nothing in the store fits the request.'}) if role == 'refuse' else '{}'}}
before = dict(ep.__dict__.get('cart_lines') or {})
print(f"{task} {e['val'][:8]} step {step} real-call={calls[j]['tool']} maxs={maxs} left={ep.left()} tail={E.safe(ep.tail)} items={[(i[1], i[2], i[3]) for i in items]} cart={cart}")
print('  pre: ruled_lines(read)=', E.safe(ep.ruled_lines, None, True), ' cart_sound=', E.safe(ep.cart_sound), ' proven_basket=', E.safe(ep.proven_basket),
      ' line_proven=', {l: E.safe(ep.line_proven, l, order.index(secs[l]) + 1) for l in cart}, ' in_full=', {l: l in ep.full for l in cart})
n0 = len(store.calls)
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    try:
        out = ep.call_reply([call], 0, call, {})
    except Exception as ex:
        out = f'EXC {type(ex).__name__}: {ex}'
print('  model call:', role, '->', name)
print('  agent reply:', str(out)[:600].replace('\n', ' | '))
print('  env calls made by the agent:', store.calls[n0:], ' ended:', store.ended, ' finished:', getattr(ep, 'finished', None))
print('  trace kinds:', [t.get('kind') for t in (ep.trace or [])][-12:])
