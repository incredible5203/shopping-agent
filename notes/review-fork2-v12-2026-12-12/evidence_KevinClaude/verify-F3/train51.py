"""Own read of race-51 raw feedback for train v2 (= fork_2 v8, choose gate present) and sasu_v8: each non-property
message with its position relative to the first cart-changing call."""
import gzip, json, os, glob, re, collections, sys
RAW = {51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw', 50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw', 49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw'}
PROP = re.compile(r'^\s*What (.+?) would you like for (?:the|your) (.+?)(?:, for example .*)?\?\s*$', re.S)
CART = re.compile(r'add|cart|bag|basket|selection|trolley|put', re.I)
NOTCART = re.compile(r'view|show|see|list|get|peek|look|bag$|contents', re.I)
race = int(sys.argv[1]); agent = sys.argv[2]
raw = RAW[race]
sel = json.load(open(os.path.join(raw, 'race-selection.json')))['agents']
av = next(a['agent_version_id'] for a in sel if a['agent_name'] == agent)
rid = os.listdir(os.path.join(raw, 'race'))[0]
p = json.load(gzip.open(os.path.join(raw, 'race', rid, av, 'problems.json.gz')))['body']
eids = [it['episode_result_id'] for g in p.get('generated_results') or [] for it in ((g.get('items') or {}).get('items') or []) if it.get('episode_result_id')]
eids += [vr['episode_result_id'] for prob in p.get('problems') or [] for vr in prob.get('validator_results') or [] if vr.get('episode_result_id')]
eids = list(dict.fromkeys(eids))
def text_of(args):
    best = ''
    def walk(x):
        nonlocal best
        if isinstance(x, str):
            if len(x) > len(best): best = x
        elif isinstance(x, dict):
            for v in x.values(): walk(v)
        elif isinstance(x, list):
            for v in x: walk(v)
    walk(args); return best
tot = collections.Counter()
for eid in eids:
    fs = glob.glob(os.path.join(raw, 'feedback', eid[:2], eid + '.json.gz'))
    if not fs: continue
    b = json.load(gzip.open(fs[0]))['body']
    first_cart = None; msgs = []
    for st in b.get('interaction') or []:
        for c in st.get('calls') or []:
            name = c.get('tool_name') or ''
            obs = c.get('observation')
            if st.get('shopper_message') is not None:
                msgs.append((st['step_index'], text_of(c.get('args')), st.get('shopper_message')))
            elif first_cart is None and CART.search(name) and isinstance(obs, dict) and obs.get('applied') is not None and not re.search(r'buy|checkout|purchase|order', name, re.I):
                first_cart = (st['step_index'], name)
    tot['runs'] += 1
    for s, t, rep in msgs:
        tot['msgs'] += 1
        if PROP.match(t or ''):
            tot['prop'] += 1; continue
        pos = 'before-first-cart' if first_cart is None or s < first_cart[0] else 'after-first-cart'
        tot[pos] += 1
        print(f"{b['task_id']} {b.get('termination_code')} passed={b.get('passed')} msg@{s} firstcart={first_cart} [{pos}] {t[:140]!r} -> {str(rep)[:70]!r}")
print(dict(tot))
