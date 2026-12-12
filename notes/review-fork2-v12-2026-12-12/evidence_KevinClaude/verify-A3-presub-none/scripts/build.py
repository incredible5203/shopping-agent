"""Compact extraction (my own) of races 49-51 into a pickle: meta + steps; view/search observations reduced."""
import collections, json, pickle, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/scripts')
from load import episodes, group
from roles import ROLE
from notes_survey import unwrap

ID = re.compile(r'p-[0-9a-f]{12}')
PRICE_KEYS = {'price', 'cost_amount', 'charge_cents', 'fee', 'unit_charge', 'list_price', 'price_cents', 'charge_amount'}
CAT_KEYS = {'area', 'category', 'item_section', 'kind'}
STOCK_RE = re.compile(r'(stock|on_hand|orderable|can_buy|avail|invent|units_left|remaining|qty_avail|quantity_avail)', re.I)

def reduce_listing(d, acc, stock):
    pid = None
    for k, v in d.items():
        if isinstance(v, str) and ID.fullmatch(v):
            pid = v; break
    if not pid:
        return
    rec = acc.setdefault(pid, {})
    for k, v in d.items():
        if k in PRICE_KEYS and isinstance(v, (int, float)) and not isinstance(v, bool):
            rec['price'] = v
        if k in CAT_KEYS and isinstance(v, str):
            rec.setdefault('cat', v)
        if STOCK_RE.search(k):
            stock[(k, type(v).__name__ if not isinstance(v, str) else ('str:' + v[:10]))] += 1

def reduce_text(t, acc, stock):
    for part in re.split(r'(?=(?:id|pid_ref): p-[0-9a-f]{12})', t):
        m = re.match(r'(?:id|pid_ref): (p-[0-9a-f]{12})', part)
        if not m:
            continue
        rec = acc.setdefault(m.group(1), {})
        for f in part.split(' | '):
            if ': ' not in f:
                continue
            k, v = f.split(': ', 1)
            k = k.strip(); v = v.strip()
            if k in PRICE_KEYS and re.fullmatch(r'-?\d+(\.\d+)?', v):
                rec['price'] = float(v)
            if k in CAT_KEYS and v not in ('None', ''):
                rec.setdefault('cat', v)
            if STOCK_RE.search(k):
                stock[(k, 'textbool' if v in ('True', 'False') else ('textint' if re.fullmatch(r'-?\d+', v) else 'text:' + v[:10]))] += 1

def walk_obs(o, acc, stock):
    if isinstance(o, dict):
        reduce_listing(o, acc, stock)
        for v in o.values():
            walk_obs(v, acc, stock)
    elif isinstance(o, list):
        for x in o:
            walk_obs(x, acc, stock)
    elif isinstance(o, str) and ('id: p-' in o or 'pid_ref: p-' in o):
        reduce_text(o, acc, stock)

rows = []
stock_all = collections.defaultdict(collections.Counter)
for r, name, vid, val, b in episodes():
    steps = []
    listings = {}
    for s in b.get('interaction') or []:
        for c in s.get('calls') or []:
            t = c.get('tool_name'); role = ROLE[r].get(t, 'other')
            inner, notes, kind = unwrap(c.get('observation'))
            st = {'i': s.get('step_index'), 'tool': t, 'role': role, 'args': c.get('args') or {}, 'notes': notes, 'kind': kind,
                  'err': c.get('error_code')}
            if role in ('search', 'view'):
                walk_obs(inner, listings, stock_all[r])
                st['obs'] = None
            else:
                st['obs'] = inner
                if role in ('cart', 'cartview'):
                    walk_obs(inner, listings, collections.Counter())
            if role == 'message':
                st['msg'] = s.get('message'); st['reply'] = s.get('shopper_message')
            steps.append(st)
    rows.append({'race': r, 'agent': name, 'vid': vid, 'grp': group(vid), 'val': val, 'task': b.get('task_id'),
                 'passed': bool(b.get('passed')), 'cat': b.get('failure_category') or ('correct' if b.get('passed') else None),
                 'term': b.get('termination_code'), 'nsteps': b.get('step_count'), 'steps': steps, 'listings': listings})
pickle.dump({'rows': rows, 'stock': {k: dict(v) for k, v in stock_all.items()}}, open(sys.argv[1], 'wb'))
print('episodes', len(rows))
