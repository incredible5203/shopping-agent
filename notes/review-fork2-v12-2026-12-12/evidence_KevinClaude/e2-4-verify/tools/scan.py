"""Scan every pass of the given agents in one race: at each executed checkout (final successful buy and any earlier
buy attempt), which cart lines v12's `ruled_lines(read=True)` holds under the requirements the run had heard by
then. Needs come from the shopper replies the run received, mapped by the reply-template table (`parsed*.pkl`, data
from the earlier review's template induction; the flagged cases are re-read by hand separately)."""
import sys
sys.dont_write_bytecode = True
import os, json, pickle, re, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myh

AGENT, EPS_FILE, PARSED_FILE, RACE = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
NAMES = sys.argv[5].split(',')
ONLY_PASS = (sys.argv[6] if len(sys.argv) > 6 else 'pass') == 'pass'
EPS = pickle.load(open(EPS_FILE, 'rb'))
_, PARSED, _ = pickle.load(open(PARSED_FILE, 'rb'))
m, client = myh.load(AGENT)
BY_FAMILY = collections.defaultdict(list)
for e in EPS:
    if e['body']:
        BY_FAMILY[e['body']['family']].append(e['body'])
TOOLS = {f: myh.world_schemas(bs) for f, bs in BY_FAMILY.items()}


def keys_for(fam, calls):
    """price and stock keys: the most common record keys named like a price and a stock flag."""
    if fam in myh.KEYS:
        return myh.KEYS[fam]
    pc, sc = collections.Counter(), collections.Counter()
    for c in calls:
        txt = json.dumps(c['obs'])
        for k in re.findall(r'"([A-Za-z_ ]*(?:price|charge|cost|cents)[A-Za-z_ ]*)":\s*[\d.]+', txt):
            pc[k] += 1
        for k in re.findall(r'"([A-Za-z_ ]*(?:stock|hand|avail|orderable|buyable)[A-Za-z_ ]*)":\s*(?:true|false)', txt):
            sc[k] += 1
        for k in re.findall(r'\| ([a-z_ ]*(?:price|charge|cost)[a-z_ ]*): \d', txt):
            pc[k] += 1
        for k in re.findall(r'\| ([a-z_ ]*(?:stock|hand|avail)[a-z_ ]*): (?:True|False)', txt):
            sc[k] += 1
    return (pc.most_common(1)[0][0] if pc else 'price', sc.most_common(1)[0][0] if sc else 'in_stock')


def own_needs(task, calls, upto, sections):
    out = collections.defaultdict(list)
    low = {s.lower(): s for s in sections}
    for c in calls[:upto]:
        r = c['reply']
        if not r:
            continue
        x = PARSED.get((task, r))
        if not x or x.get('ref'):
            continue
        item = (x.get('item') or '').lower()
        home = None
        if item:
            home = next((low[s] for s in low if s == item or s.startswith(item) or item.startswith(s)), None)
        elif len(low) == 1:
            home = next(iter(low.values()))
        if home is None:
            continue
        need = f"{x['prop']}: {x['value']}"
        if need not in out[home]:
            out[home].append(need)
    return dict(out)


cart_before = myh.cart_before


rows = []
KEYSEEN = {}
for e in EPS:
    if e['name'] not in NAMES or not e['body']:
        continue
    b = e['body']
    if ONLY_PASS and not b['passed']:
        continue
    calls = myh.flat_calls(b)
    buys = [k for k, c in enumerate(calls) if c['role'] == 'buy']
    if not buys:
        continue
    fam = b['family']
    tools = TOOLS[fam]
    ep_k, _ = myh.build(m, client, b, calls, len(calls) - 1, [], {}, 60, tools, (None, None))
    keys = myh.KEYS.get(fam) or myh.infer_keys(ep_k)
    KEYSEEN[fam] = keys
    limit = MAXS[b['task_id']] if 'MAXS' in globals() else None
    for j in buys:
        cart = cart_before(calls, j)
        if not cart:
            continue
        lim = max(x['body']['step_count'] for x in EPS if x['body'] and x['body']['task_id'] == b['task_id'])
        ep0, _ = myh.build(m, client, b, calls, j, [], cart, lim, tools, keys)
        secs = {l: myh.section(ep0, l) for l in cart}
        order = list(dict.fromkeys(secs.values()))
        needs = own_needs(b['task_id'], calls, j, order)
        if not any(needs.values()):
            rows.append((e['name'], b['task_id'], e['val'][:8], calls[j]['step'], j == buys[-1], cart, {}, [], None))
            continue
        items = [(s, s, sum(q for l, q in cart.items() if secs[l] == s), needs.get(s, [])) for s in order]
        ep, store = myh.build(m, client, b, calls, j, items, cart, lim, tools, keys)
        try:
            stuck = ep.ruled_lines(read=True)
        except Exception as ex:
            stuck = f'ERR {type(ex).__name__}: {ex}'
        rows.append((e['name'], b['task_id'], e['val'][:8], calls[j]['step'], j == buys[-1], cart, needs, stuck, lim - (calls[j]['step'] - 1)))

print('keys', KEYSEEN)
flag = [r for r in rows if r[7]]
print('race', RACE, 'agents', NAMES, 'pass runs scanned', len({(r[0], r[1], r[2]) for r in rows}), 'checkout rows', len(rows),
      'rows with heard needs', sum(1 for r in rows if r[6]), 'rows held', len(flag))
for r in flag:
    print('  HELD', r[0], r[1], r[2], 'checkout@', r[3], 'final' if r[4] else 'earlier', 'left(inferred)', r[8], 'cart', r[5], 'needs', r[6], 'stuck', r[7])
pickle.dump(rows, open(f'scan{RACE}_{"_".join(NAMES)}.pkl', 'wb'))
