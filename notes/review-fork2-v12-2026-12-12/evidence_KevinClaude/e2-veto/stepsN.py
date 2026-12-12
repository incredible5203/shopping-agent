"""Step-by-step gate replay on one agent's own race-51 episodes (train v2 = fork_2 v8; sasu_v8 for comparison).
At every cart change, checkout and no-purchase call, v12's gates (identical to v8's) are evaluated on the run's own state
before that call, under three requirement sets:
  OWN: the requirements this run itself had heard by then (its own shopper replies, parsed with the race's templates),
  RS1: every requirement revealed to any run of the task (measured wording),
  RS2: RS1 + requirements inferred from the field's searches (inferred).
Max steps per task are inferred as the largest step count of any run on the task (34 tasks: 35)."""
import sys; sys.dont_write_bytecode = True
import os, json, pickle, collections, time
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine51 as E
RACE = int(os.environ.get('RACE', '51'))
SRC = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-replay/'
NE = pickle.load(open('needs51.pkl' if RACE == 51 else SRC + f'needs{RACE}.pkl', 'rb'))
canon, PARSED, _ = pickle.load(open('parsed51.pkl' if RACE == 51 else SRC + f'parsed{RACE}.pkl', 'rb'))
if RACE == 51:
    ACC = pickle.load(open('accepted51.pkl', 'rb'))
else:
    ACC = collections.defaultdict(set)
    for l in open(SRC + 'replay_all.jsonl'):
        r = json.loads(l)
        if r['race'] == RACE and r['ver'] == 'v8' and r['rs'] == 'RS1':
            ACC[r['task']] |= set(r['cart'])
    ACC = dict(ACC)
V = None
def init():
    global V
    V = E.Version('v12')

def home(task, item, prop, secs_now):
    secs = NE[task]['sections'] or []
    allsecs = set(secs) | {s.lower() for s in secs_now if s}
    if item:
        h = next((s for s in allsecs if s == item or s.startswith(item) or item.startswith(s)), None)
        return h
    if len(allsecs) == 1:
        return next(iter(allsecs))
    if len(secs) == 1:
        return secs[0]
    return None

def own_needs(task, calls, upto, secs_now):
    out = collections.defaultdict(list)
    for c in calls[:upto]:
        r = c['reply']
        if not r: continue
        x = PARSED.get((task, r))
        if not x or x['ref']: continue
        h = home(task, x['item'], x['prop'], secs_now)
        if h is None: continue
        need = f"{x['prop']}: {x['value']}"
        if need not in out[h]: out[h].append(need)
    return dict(out)

def evaluate(calls, j, task, cart, maxs):
    keys, ep0 = E.keys_for(V, calls, j)
    secs = {l: (E.section_of(ep0, l) or '') for l in cart}
    order = []
    for l in cart:
        if secs[l] not in order: order.append(secs[l])
    owners = {l: order.index(secs[l]) + 1 for l in cart}
    res = {}
    for rs in ('OWN', 'RS1', 'RS2'):
        src = own_needs(task, calls, j, order) if rs == 'OWN' else NE[task][rs]
        items = [(s.lower(), s, sum(q for l, q in cart.items() if secs[l] == s), list(src.get(s.lower(), []))) for s in order]
        ep, store = E.build(V, calls, j, items, keys=keys)
        E.set_cart(ep, cart, calls[j]['step'] - 1)
        ep.max_steps = maxs
        lines = {}
        for l, n in owners.items():
            ro = E.safe(ep.ruled_out, l, n, True) or ''
            lines[l] = {'ruled_out_read': ro, 'in_full': l in ep.full, 'accepted': l in ACC.get(task, set()), 'line_proven': E.safe(ep.line_proven, l, n)}
        rl = E.safe(ep.ruled_lines, None, True)
        pb = E.safe(ep.proven_basket) if isinstance(rl, list) and rl else None
        res[rs] = {'needs': {i[1]: i[3] for i in items if i[3]}, 'lines': lines, 'ruled_lines_read': rl, 'cart_sound': E.safe(ep.cart_sound),
                   'proven_basket': pb, 'left': ep.left(), 'tail': E.safe(ep.tail)}
    return res

def work(e):
    b = e['body']; task = b['task_id']
    calls = E.calls_of(b)
    maxs = MAXS[task]
    rows = []
    for j, c in enumerate(calls):
        if c['role'] not in ('buy', 'refuse', 'cart'): continue
        cart = E.cart_at(calls, j)
        after = E.cart_at(calls, j + 1) if c['role'] == 'cart' else None
        if not cart and c['role'] != 'refuse':
            continue
        row = {'agent': e['agent'], 'run': e['run'], 'val': e['val'][:8], 'task': task, 'passed': b['passed'], 'end': b['termination_code'],
               'category': b['failure_category'], 'j': j, 'step': c['step'], 'role': c['role'], 'ok': E.ok_finish(c['obs']) if c['role'] in ('buy', 'refuse') else None,
               'cart': cart, 'after': after, 'final': j == len(calls) - 1, 'maxs': maxs}
        if cart:
            row['gate'] = evaluate(calls, j, task, cart, maxs)
        rows.append(row)
    return rows

eps = pickle.load(open('eps51.pkl' if RACE == 51 else f'/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/rc3-data/eps{RACE}.pkl', 'rb'))
MAXS = collections.defaultdict(int)
for x in eps: MAXS[x['task']] = max(MAXS[x['task']], x['body']['step_count'])
if __name__ == '__main__':
    agents = sys.argv[1].split(',')
    todo = [x for x in eps if x['agent'] in agents]
    t0 = time.time(); n = 0
    with open(sys.argv[2], 'w') as fo, Pool(14, initializer=init) as pool:
        for rows in pool.imap_unordered(work, todo, chunksize=2):
            for r in rows:
                fo.write(json.dumps(r, default=str) + '\n'); n += 1
    print('episodes', len(todo), 'rows', n, 'secs', round(time.time() - t0))
