import sys, json, collections
sys.path.insert(0, '/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/multi-work')
from common import *
rows = load_rows()
cl = collections.defaultdict(list)
for r in rows:
    if r['node'].startswith('pytest::'): cl[(fn(r), r['cat'])].append(r)
for k, rs in sorted(cl.items()):
    c = collections.Counter()
    for r in rs:
        o = r.get('order')
        if o is None: oc = 'same'
        else:
            a, b = norm_order(o.get('a')), norm_order(o.get('b'))
            oc = 'NEW' if a is None else 'LOST' if b is None else ('same_norm' if a == b else 'DIFF')
        d = deltas(r)
        rc = 'nores' if d is None else ('s%+d' % d[0]) + ('i%+d' % d[1])
        dl = 'dlg' if 'dlg_a' in r else ''
        c[(oc, rc, dl)] += 1
    print(len(rs), k)
    for kk, v in sorted(c.items()): print('     ', v, kk)
