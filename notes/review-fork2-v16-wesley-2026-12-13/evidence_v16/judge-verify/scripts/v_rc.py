"""Own late-swap scan (RC and kin), races 50-52, every agent. Empty-aware cart states (frozen cart_of + empty writes).
Prices: any listing record (dict or 'key: value | ...' text) with a price-like key. Signature only: bodies do not show who wrote.
Swap: listing A leaves and B enters, in one write or two writes at consecutive steps. left = task limit - step index (0-based)
of the swap's first write, as in the analyst's scan; late = left < 13 (also report left <= tail-ish bands).
RC = late, B cheaper than A, A back in the cart before the first finishing call."""
import sys, re, json, collections, pickle
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge-verify/scripts')
import g1load as L
G = L.G
PID = re.compile(r'p-[0-9a-f]{12}')
PRICE_TOK = {'price', 'fee', 'charge', 'cost', 'amount'}
BAD_TOK = {'total', 'due', 'count', 'qty', 'pieces', 'units', 'line', 'running', 'order', 'cart', 'sub', 'subtotal'}
def toks(k):
    return {t for t in re.split(r'[^a-z]+', re.sub(r'([a-z])([A-Z])', r'\1 \2', k).lower()) if t}
def pricekey(k, race, world):
    t = toks(k)
    if not (t & PRICE_TOK) or (t & BAD_TOK): return False
    if 'amount' in t and not (t & {'price', 'fee', 'charge', 'cost'}) and not (race == 52 and k == 'item_amount'): return False
    return True
TXT = re.compile(r'([A-Za-z_]+): (-?\d+(?:\.\d+)?)(?= \||$)')
def prices(r, race):
    p = {}
    for s in r['steps']:
        for t, a, o in s['calls']:
            st = [o]
            while st:
                x = st.pop()
                if isinstance(x, dict):
                    pid = next((v for v in x.values() if isinstance(v, str) and re.fullmatch(r'p-[0-9a-f]{12}', v)), None)
                    if pid:
                        for k, v in x.items():
                            if isinstance(v, (int, float)) and not isinstance(v, bool) and pricekey(k, race, r['world']):
                                p.setdefault(pid, v); break
                    st.extend(v for v in x.values() if isinstance(v, (dict, list, str)))
                elif isinstance(x, list):
                    st.extend(v for v in x if isinstance(v, (dict, list, str)))
                elif isinstance(x, str) and 'p-' in x:
                    for rec in re.split(r'(?=(?:item_id|item_product_id|id|ref|listing_id|product_id|code)[a-z_]*: p-)', x):
                        m = PID.search(rec)
                        if not m: continue
                        for k, v in TXT.findall(rec):
                            if pricekey(k, race, r['world']):
                                p.setdefault(m.group(0), float(v)); break
    return p
def empty_write(a, o):
    o2 = G.E.unwrap(o)
    if isinstance(o2, dict) and 'refusal' in o2 and not isinstance(o2.get('observation'), dict): return False
    inner = o2.get('observation') if isinstance(o2, dict) and isinstance(o2.get('observation'), dict) else o2
    if not isinstance(inner, dict): return False
    for v in (a or {}).values():
        if isinstance(v, list) and not v and (any(x is True for x in inner.values()) or any(isinstance(x, list) and not x for x in inner.values())):
            return True
    if PID.search(json.dumps(a or {})):
        for k, v in inner.items():
            if isinstance(v, list) and not v and len(inner) <= 2: return True
    return False
def states(r):
    cart = {}; out = []; ends = []
    for si, s in enumerate(r['steps']):
        for ci, (t, a, o) in enumerate(s['calls']):
            call = {'tool_name': t, 'args': a, 'observation': o}
            got = G.cart_of(call)
            if got is not None:
                if '_update' in got:
                    i, q = got['_update']; cart = dict(cart, **{i: q})
                else: cart = got
                out.append((si, ci, frozenset(i for i, q in cart.items() if q > 0)))
            elif empty_write(a, o):
                cart = {}; out.append((si, ci, frozenset()))
            rl = G.role_of(call)
            if rl in ('buy', 'refuse'): ends.append((si, ci, rl, G.has_note(o)))
    return out, ends
def swaps(r, limit, race, pr):
    seq, ends = states(r)
    if not ends: return [], seq, ends
    first = ends[0]
    seq2 = [x for x in seq if (x[0], x[1]) < first[:2]]
    res = []
    for j in range(1, len(seq2)):
        left = seq2[j-1][2] - seq2[j][2]
        if not left: continue
        entered = seq2[j][2] - seq2[j-1][2]; start = seq2[j][0]
        if not entered and j >= 2 and seq2[j][0] - seq2[j-1][0] == 1:
            entered = seq2[j-1][2] - seq2[j-2][2]; start = seq2[j-1][0]
        if not entered: continue
        back = any(left & s for _, _, s in seq2[j+1:])
        pa = [pr.get(i) for i in left]; pb = [pr.get(i) for i in entered]
        rel = 'unknown' if None in pa + pb else ('cheaper' if sum(pb) < sum(pa) else 'dearer/equal')
        res.append({'step': start + 1, 'left': limit - start, 'A': sorted(left), 'B': sorted(entered), 'back': back, 'rel': rel, 'first': first[0] + 1})
    return res, seq, ends
if __name__ == '__main__':
    for race in (50, 51, 52):
        runs = L.load(race)
        limit = collections.defaultdict(int)
        for r in runs: limit[r['task']] = max(limit[r['task']], r['steps'])
        per = collections.defaultdict(collections.Counter); rel_unknown = collections.Counter(); flagged = []
        for r in runs:
            pr = prices(r['_raw'], race)
            sw, seq, ends = swaps(r['_raw'], limit[r['task']], race, pr)
            late = [s for s in sw if s['left'] < 13]
            a = r['agent']
            per[a]['runs'] += 1
            for s in late: rel_unknown[(a == 'train', s['rel'])] += 1
            rc = any(s['rel'] == 'cheaper' and s['back'] for s in late)
            rcu = any(s['rel'] in ('cheaper', 'unknown') and s['back'] for s in late)
            kc = any(s['rel'] == 'cheaper' and not s['back'] for s in late)
            per[a]['RC'] += rc; per[a]['RC+unknown'] += rcu; per[a]['late swap'] += bool(late); per[a]['late reverted any price'] += any(s['back'] for s in late)
            per[a]['kept cheaper'] += kc; per[a]['kept cheaper passed'] += kc and r['passed']
            if a in ('train', 'sasu_v8') and (rc or rcu):
                flagged.append((a, r['task'], r['validator'], r['world'][:8], r['passed'], r['category'], r['term'], [(s['step'], s['left'], s['rel'], s['back'], s['A'], s['B']) for s in late if s['back']]))
        print(f'== race {race}')
        print('   late-swap price relation (train?, rel):', dict(rel_unknown))
        keys = ['RC', 'RC+unknown', 'late reverted any price', 'late swap', 'kept cheaper', 'kept cheaper passed']
        for a in sorted(per, key=str.lower):
            print(f'   {a:22s} ' + ' '.join(f'{k} {per[a][k]}' for k in keys))
        field = [per[a] for a in per if a not in ('train', 'sasu_v8')]
        for k in keys:
            v = sorted(p[k] for p in field)
            print(f'   field {k}: {v} median {v[len(v)//2]} max {v[-1]}')
        for f in flagged: print('   flagged', f)
