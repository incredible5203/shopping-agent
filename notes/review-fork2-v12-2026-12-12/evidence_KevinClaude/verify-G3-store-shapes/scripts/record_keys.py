"""Direct keys of every product record (dict with a p-id value, or 'key: value | ...' row string with a p-id) in every
observation of races 49-51, by race and tool, with value types. Also counts stock-like keys by value type."""
import collections, json, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/scripts')
from load import *
PID = re.compile(r'^p-[0-9a-f]{12}$')

def vtype(v):
    if isinstance(v, bool): return 'bool'
    if isinstance(v, int): return 'int'
    if isinstance(v, float): return 'float'
    if v is None: return 'null'
    if isinstance(v, str): return 'str'
    return type(v).__name__

def strtype(s):
    s = s.strip()
    if s in ('True', 'False'): return 'bool'
    if re.fullmatch(r'-?\d+', s): return 'int'
    if re.fullmatch(r'-?\d+\.\d+', s): return 'float'
    if s == 'None': return 'null'
    return 'str'

def records(o):
    """yield (kind, dict-of-key->type-string) for product records found anywhere in o"""
    if isinstance(o, dict):
        if any(isinstance(v, str) and PID.match(v) for v in o.values()):
            yield 'dict', {k: vtype(v) for k, v in o.items()}, o
        for v in o.values():
            yield from records(v)
    elif isinstance(o, list):
        for x in o:
            yield from records(x)
    elif isinstance(o, str) and re.search(r': p-[0-9a-f]{12}( \||$)', o[:80]):
        d = {}; raw = {}
        for p in o.split(' | '):
            m = re.match(r'([A-Za-z_][A-Za-z0-9_ -]{0,40}): (.*)$', p, re.S)
            if m:
                d[m.group(1)] = strtype(m.group(2)[:40]); raw[m.group(1)] = m.group(2)
        yield 'row', d, raw

STOCKLIKE = re.compile(r'stock|avail|on_hand|orderable|can_buy|invent|remain|left|supply|qty|quant|units|count|number|limit|max', re.I)
res = {}
for race in ['49', '50', '51']:
    keys = collections.defaultdict(collections.Counter)
    stock = collections.defaultdict(collections.Counter)
    nrec = collections.Counter()
    for a, gi, it, b in episodes(race):
        if b is None: continue
        for s in b.get('interaction') or []:
            for c in s.get('calls') or []:
                t = c.get('tool_name')
                for kind, d, raw in records(c.get('observation')):
                    nrec[(t, kind)] += 1
                    for k, ty in d.items():
                        keys[(t, kind, k)][ty] += 1
                        if STOCKLIKE.search(k):
                            stock[(t, kind, k)][ty] += 1
    res[race] = (keys, stock, nrec)
    print('== race', race)
    for (t, kind), n in sorted(nrec.items()):
        ks = sorted({k for (tt, kk, k) in keys if tt == t and kk == kind})
        print(f'  {t:18s} {kind:4s} records {n:7d} keys: {ks}')
    print('  stock-like keys:')
    for k, v in sorted(stock.items()):
        print('    ', k, dict(v))
pickle.dump(res, open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/out/record_keys.pkl', 'wb'))
