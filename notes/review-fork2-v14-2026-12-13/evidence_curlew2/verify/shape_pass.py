"""Pass and declines by task shape (modal final-cart size among placed runs of Curlew2/sasu_v8/train), with per-task
sign counts. Usage: python3 -I -B shape_pass.py PKL"""
import sys, collections
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/cw/verify')
from carry import prep
runs, by, shape = prep(sys.argv[1])
print('==', sys.argv[1])
for a in ('Curlew2', 'sasu_v8', 'train'):
    for sh in ('one', 'several'):
        rs = [r for r in runs if r['agent'] == a and shape[r['task']] == sh]
        dec = sum(1 for r in rs if (r['body'] or {}).get('termination_code') != 'placed_order')
        print(f"  {a:8s} {sh:8s} pass {sum(r['passed'] for r in rs)}/{len(rs)} not-placed {dec}")
for b in ('sasu_v8', 'train'):
    for sh in ('one', 'several', 'all'):
        more = fewer = 0
        for t, g in by.items():
            if sh != 'all' and shape[t] != sh: continue
            x = sum(r['passed'] for r in g if r['agent'] == 'Curlew2') - sum(r['passed'] for r in g if r['agent'] == b)
            more += x > 0; fewer += x < 0
        print(f"  Curlew2 vs {b} {sh}: tasks more {more} fewer {fewer}")
