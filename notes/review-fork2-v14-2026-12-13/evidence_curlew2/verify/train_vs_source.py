"""train (fork_2) against sasu_v8 (its source) by task shape: pass, not placed, failure categories, task signs.
Usage: python3 -I -B train_vs_source.py PKL"""
import sys, collections
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/cw/verify')
from carry import prep
runs, by, shape = prep(sys.argv[1])
print('==', sys.argv[1])
for sh in ('one', 'several'):
    for a in ('train', 'sasu_v8'):
        rs = [r for r in runs if r['agent'] == a and shape[r['task']] == sh]
        fc = collections.Counter((r['body'] or {}).get('failure_category') for r in rs if not r['passed'])
        print(f"  {sh:8s} {a:8s} pass {sum(r['passed'] for r in rs)}/{len(rs)} fails {dict(fc.most_common())}")
    more = fewer = 0
    for t, g in by.items():
        if shape[t] != sh: continue
        x = sum(r['passed'] for r in g if r['agent'] == 'train') - sum(r['passed'] for r in g if r['agent'] == 'sasu_v8')
        more += x > 0; fewer += x < 0
    print(f"  {sh}: tasks train more {more}, fewer {fewer}")
