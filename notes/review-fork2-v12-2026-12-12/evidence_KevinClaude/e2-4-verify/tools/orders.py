"""Final orders per run on a task: cart at final successful buy, pass/fail and category. Cart rebuilt from the
last cart-tool or cart-view observation before the final buy (independent simple rebuild)."""
import pickle, json, sys, re, collections
PID = re.compile(r'p-[0-9a-f]{12}')
eps = pickle.load(open(sys.argv[1], 'rb'))
task = sys.argv[2]
def cart_from_obs(o):
    # find list of dicts with a pid and an integer count
    best = None
    def walk(x):
        nonlocal best
        if isinstance(x, dict):
            for v in x.values(): walk(v)
        elif isinstance(x, list):
            if x and all(isinstance(r, dict) for r in x):
                lines = {}
                ok = True
                for r in x:
                    ids = [v for v in r.values() if isinstance(v, str) and PID.fullmatch(v)]
                    qs = [v for k, v in r.items() if isinstance(v, int) and not isinstance(v, bool) and re.search('count|amount|qty|quant|units|number', k, re.I) and not re.search('price|charge|cost|total_cost|subtotal', k, re.I)]
                    if len(ids) == 1 and len(qs) == 1: lines[ids[0]] = qs[0]
                    else: ok = False; break
                if ok and lines: best = lines
            for v in x: walk(v)
    walk(o)
    return best
for e in eps:
    if e['task'] != task: continue
    b = e['body']
    cart = {}
    last = None
    for s in b['interaction']:
        for c in s['calls']:
            o = c['observation']
            cl = cart_from_obs(o)
            if cl is not None and not re.search('finali|order|buy|refuse|abstain|stand', c['tool_name'], re.I):
                cart = dict(cl)
            last = (s['step_index'], c['tool_name'])
    print(f"{e['name']:12s} {e['val'][:8]} pass={b['passed']!s:5s} {b['termination_code']:12s} {str(b['failure_category']):28s} steps={b['step_count']:3d} last={last} cart={cart}")
