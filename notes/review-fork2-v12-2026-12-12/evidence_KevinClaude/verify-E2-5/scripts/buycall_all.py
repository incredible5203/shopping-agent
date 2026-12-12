"""For every train executed checkout (race 51), rebuild the replay state (needs = OWN as recorded in e2-veto/steps51.jsonl)
and run fork_2 v8's own call_reply on a model buy call. Does v8 (offline, model calls failing) hold, swap or decline?"""
import sys, os, json, pickle, io, contextlib, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-veto')
import engine51 as E
from multiprocessing import Pool
BASE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-E2-5/'
ROWS = [json.loads(l) for l in open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-veto/steps51.jsonl')]
eps = pickle.load(open(BASE + 'eps.pkl', 'rb'))
ACC, _ = pickle.load(open(BASE + 'acc_mine.pkl', 'rb'))
MAXS = collections.defaultdict(int)
for x in eps: MAXS[x['task']] = max(MAXS[x['task']], x['body']['step_count'])
EPS = {(x['task'], x['val'][:8]): x for x in eps if x['agent'] == 'train'}
V = None
def init():
    global V
    V = E.Version('v8')
def one(r):
    e = EPS[(r['task'], r['val'])]
    calls = E.calls_of(e['body']); j = r['j']
    cart = E.cart_at(calls, j)
    keys, ep0 = E.keys_for(V, calls, j)
    secs = {l: (E.section_of(ep0, l) or '') for l in cart}
    order = list(dict.fromkeys(secs.values()))
    own = {k.lower(): v for k, v in (r['gate'][os.environ.get('RS', 'OWN')]['needs'] or {}).items()}
    items = [(s.lower(), s, sum(q for l, q in cart.items() if secs[l] == s), list(own.get(s.lower(), []))) for s in order]
    ep, store = E.build(V, calls, j, items, keys=keys)
    store.listings = {i: {'price': ep.price_of(i) or 0} for i in ep.rows}; store.cart = dict(cart)
    E.set_cart(ep, cart, calls[j]['step'] - 1); ep.max_steps = MAXS[r['task']]; store.step = calls[j]['step'] - 1; left0 = ep.left()
    ruled = E.safe(ep.ruled_lines, None, True)
    name = ep.roles['buy']
    call = {'id': 'c1', 'function': {'name': name, 'arguments': '{}'}}
    n0 = len(store.calls)
    with contextlib.redirect_stdout(io.StringIO()):
        try: out = ep.call_reply([call], 0, call, {})
        except Exception as ex: out = f'EXC {type(ex).__name__}: {ex}'
    kinds = [t.get('kind') for t in ep.trace]
    return dict(task=r['task'], val=r['val'], step=r['step'], left=left0, own=own, cart=cart, ruled=ruled,
                ended=store.ended, env=[str(c) for c in store.calls[n0:]], reply=str(out)[:200], kinds=kinds,
                acc=[l for l in cart if l in ACC.get(r['task'], set())], passed=r['passed'])
if __name__ == '__main__':
    todo = [r for r in ROWS if r['agent'] == 'train' and r['role'] == 'buy' and r['ok'] and r.get('gate')]
    with Pool(12, initializer=init) as p:
        res = p.map(one, todo, chunksize=1)
    c = collections.Counter()
    for x in sorted(res, key=lambda x: (x['val'], x['task'], x['step'])):
        v = 'Crucible' if x['val'] == '5CAQAgXx' else 'tao.bot'
        heard = any(x['own'].values())
        out = 'bought-as-is' if x['ended'] and x['ended'][0] == 'bought' and set(k for k, q in x['ended'][1].items() if q) == set(x['cart']) else (
              'bought-changed' if x['ended'] and x['ended'][0] == 'bought' else ('declined' if x['ended'] else 'held'))
        c[(v, 'heard' if heard else 'no-heard', out)] += 1
        if out != 'bought-as-is':
            print(f"{v:8} {x['task']} step{x['step']} left={x['left']} heard={x['own']} ruled={x['ruled']} -> {out} acc={x['acc']} passed={x['passed']} | {x['reply'][:160]} | {[k for k in x['kinds'] if k not in ('llm_fail',)][-5:]}")
    print()
    for k in sorted(c): print(k, c[k])
