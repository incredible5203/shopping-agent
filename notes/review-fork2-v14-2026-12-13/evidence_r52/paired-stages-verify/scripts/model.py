"""Verifier's own run model for race 52 (independent of the analyst's tools).
Reply classes: pool replies (30 per world, >=25 field occurrences) hand-labelled pacing/confused/nopref;
every other reply is a requirement reply (task-specific). Property of a requirement reply = earliest world key
(from listing attribute tables seen in the field) in the reply text, longest at that position.
Asked properties: parsed from 'What A, B or C would you like for the X?' style questions; other messages = 'other'.
Cart: final cart from the last cart-tool observation (per-world parsing), order placed = termination placed_order."""
import pickle, collections, re, json, sys
sys.dont_write_bytecode = True
sys.path.insert(0, __import__('os').path.dirname(__file__))
import pool as POOL
OVERRIDE = {"I'm open on that, since my mind simply has no stake in it.": 'nopref',
            "I haven't a favourite on that front, so you choose and I'll follow along.": 'nopref'}
PID = re.compile(r'p-[0-9a-f]{12}')
MSG = {'w-8e8a': ('ask_shopper', 'message'), 'w-0a1d': ('BuyerSay', 'ReplyMsg'), 'w-b8a5': ('message', 'line')}

def world_keys(runs):
    keys = collections.defaultdict(collections.Counter)
    attrs = {}
    for r in runs:
        f = r['family'][:6]
        for s in r['body']['interaction'] or []:
            for c in s.get('calls') or []:
                o = c.get('observation')
                txt = json.dumps(o)
                if f == 'w-b8a5':
                    def walk(x):
                        if isinstance(x, dict):
                            if 'attributes' in x and isinstance(x['attributes'], dict):
                                pid = x.get('ref_ref') or (PID.findall(json.dumps(c.get('args'))) or [None])[0]
                                d = {str(k).lower().replace('_', ' '): str(v).lower() for k, v in x['attributes'].items()}
                                for k in d: keys[f][k] += 1
                                if pid: attrs.setdefault(pid, {}).update(d); attrs[pid]['__title'] = str(x.get('title', attrs[pid].get('__title', ''))).lower()
                            if isinstance(x, dict) and x.get('ref_ref') and x.get('product_class'):
                                attrs.setdefault(x['ref_ref'], {})['__cat'] = str(x['product_class']).lower()
                            for v in x.values(): walk(v)
                        elif isinstance(x, list):
                            for v in x: walk(v)
                    walk(o)
                else:
                    tag = 'particulars: ' if f == 'w-8e8a' else 'details_table: '
                    for rec in re.findall(r'(?:item_product_id|item_id): (p-[0-9a-f]{12})(.*?)(?="|$)', txt):
                        pid, rest = rec
                        rest = rest.encode().decode('unicode_escape', errors='ignore') if '\\u' in rest else rest
                        m = re.search(re.escape(tag) + r'(.*?)(?: \| |$)', rest)
                        t = re.search(r'(?:product_name_text|title): (.*?)(?: \| |$)', rest)
                        cg = re.search(r'(?:category|product_group): (.*?)(?: \| |$)', rest)
                        if cg: attrs.setdefault(pid, {})['__cat'] = cg.group(1).lower()
                        if t: attrs.setdefault(pid, {})['__title'] = t.group(1).lower()
                        if m:
                            d = {}
                            for kv in m.group(1).split('; '):
                                if '=' in kv:
                                    k, v = kv.split('=', 1); k = k.strip().lower().replace('_', ' ')
                                    d[k] = v.strip().lower(); keys[f][k] += 1
                            attrs.setdefault(pid, {}).update(d)
    return keys, attrs

def ask_props(q):
    q = q.strip()
    m = re.match(r"(?i)^(?:what|which)\s+(.*?)\s+would you (?:like|prefer|want)", q)
    if not m:
        return None
    body = m.group(1)
    parts = re.split(r',\s*(?:or\s+|and\s+)?|\s+or\s+|\s+and\s+', body)
    return [p.strip().lower() for p in parts if p.strip()]

def build(runs):
    pool = json.load(open('out/pool_labels.json')); pool.update(OVERRIDE)
    keys, attrs = world_keys(runs)
    keys['w-0a1d']['form factor'] += 5
    klist = {f: sorted([k for k, n in c.items() if n >= 3 and 2 < len(k) < 40], key=len, reverse=True) for f, c in keys.items()}
    out = []
    for r in runs:
        f = r['family'][:6]; b = r['body']
        tool, argk = MSG[f]
        msgs = []
        cart = {}
        refusals = []
        for s in b['interaction'] or []:
            for c in s.get('calls') or []:
                n = c['tool_name']; a = c.get('args') or {}; o = c.get('observation')
                if n == tool:
                    q = str(a.get(argk, ''))
                    rep = s.get('shopper_message') or (o or {}).get('value') if isinstance(o, dict) else s.get('shopper_message')
                    rep = str(rep or '')
                    cls = pool.get(rep) or ('requirement' if rep else 'none')
                    prop = None
                    if cls == 'requirement':
                        low = rep.lower()
                        # strip cross-reference clauses (they describe another listing's attributes)
                        low = re.sub(r'whatever the (?:page|listing) for .*?(?:another listing|a listing it names)', ' XREF ', low)
                        low = low.replace('memory foam', 'VALUE')
                        best = None
                        for k in sorted(set(klist.get(f, [])) | set(ask_props(q) or []), key=len, reverse=True):
                            mm = re.search(r'(?<![a-z])' + re.escape(k) + r'(?![a-z])', low)
                            if mm and (best is None or mm.start() < best[0] or (mm.start() == best[0] and len(k) > len(best[1]))):
                                best = (mm.start(), k)
                        prop = best[1] if best else '?'
                    msgs.append({'step': s['step_index'], 'q': q, 'asked': ask_props(q), 'reply': rep, 'cls': cls, 'prop': prop})
                if isinstance(o, dict) and 'refusal' in o:
                    refusals.append((s['step_index'], n, o['refusal']))
                # cart tracking
                oo = o
                if isinstance(o, dict) and 'refusal' in o: oo = o.get('observation')
                elif isinstance(o, dict) and len(o) <= 2 and any(isinstance(v, dict) for v in o.values()) and not any(k in o for k in ('contents_lines', 'selection', 'your_trolley', 'was_fine')):
                    oo = [v for v in o.values() if isinstance(v, dict)][0]
                if not isinstance(oo, dict): continue
                if f == 'w-8e8a' and 'contents_lines' in oo:
                    cart = {x['item_product_id']: x['line_count'] for x in oo['contents_lines']}
                elif f == 'w-b8a5' and 'selection' in oo and isinstance(oo['selection'], list):
                    cart = {x['ref_ref']: x.get('item_pieces', 1) for x in oo['selection']}
                elif f == 'w-0a1d' and 'your_trolley' in oo:
                    cart = {x['item_id']: x.get('qty_total', 1) for x in oo['your_trolley']}
                elif f == 'w-0a1d' and n == 'HoldToBasket' and oo.get('was_fine') is True:
                    cart = {x.get('ChosenListingId'): x.get('QtyWanted', 1) for x in a.get('FullPicks', [])}
        out.append({'agent': r['agent'], 'task': r['task'], 'family': f, 'validator': r['validator'], 'passed': bool(b['passed']),
                    'cat': b['failure_category'], 'term': b['termination_code'], 'end': b.get('end_reason'), 'steps': b['step_count'],
                    'msgs': msgs, 'cart': {k: v for k, v in cart.items() if v}, 'refusals': refusals})
    return out, attrs, klist

if __name__ == '__main__':
    runs = pickle.load(open('out/r52_all.pkl', 'rb'))
    M, attrs, klist = build(runs)
    pickle.dump((M, attrs, klist), open('out/r52_model.pkl', 'wb'))
    c = collections.Counter((m['family'], x['cls']) for m in M for x in m['msgs'])
    print(sorted(c.items()))
    print('unknown-prop requirement replies', sum(1 for m in M for x in m['msgs'] if x['prop'] == '?'))
    for m in M:
        for x in m['msgs']:
            if x['prop'] == '?': print('  ?', m['family'], x['reply'][:150])
    print('unparsed questions (sample)', collections.Counter((m['agent'] in ('train', 'sasu_v8'), x['asked'] is None) for m in M for x in m['msgs']))
    print('placed with empty cart', collections.Counter(m['family'] for m in M if m['term'] == 'placed_order' and not m['cart']))
