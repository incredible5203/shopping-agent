"""Summarise the read-listing population: per world, (listing, need) pairs not strictly held; v13 silent; v14 silent;
F1 flips; flips where the matched key shares no word with the property (possible wrong-property reads); v14-silent
pairs where a single top-level text field states the value (joined-text negation blind spot).
Usage: python3 -I lpop_summary.py lpop49.pkl lpop50.pkl lpop51.pkl"""
import collections, pickle, sys
rows = []
for p in sys.argv[1:]:
    rows += pickle.load(open(p, 'rb'))
fam = collections.defaultdict(list)
for r in rows:
    fam[(r['race'], r['family'])].append(r)
print('world | pairs | not strictly held | v13 silent | v14 silent | F1 flips | flips, key shares no word with prop | v14 silent but one text field states it')
T = collections.Counter()
for k, rs in sorted(fam.items()):
    ns = [r for r in rs if not r['strict']]
    s13 = [r for r in ns if r['s13']]
    s14 = [r for r in ns if r['s14']]
    fl = [r for r in ns if r['s13'] and not r['s14']]
    odd = [r for r in fl if not r['shares']]
    neg = [r for r in s14 if r['per_field']]
    v = (len(rs), len(ns), len(s13), len(s14), len(fl), len(odd), len(neg))
    for a, b in zip(('pairs', 'ns', 's13', 's14', 'fl', 'odd', 'neg'), v):
        T[a] += b
    print(k, '|', ' | '.join(map(str, v)))
print('TOTAL |', ' | '.join(str(T[a]) for a in ('pairs', 'ns', 's13', 's14', 'fl', 'odd', 'neg')))
print()
print('F1 flips whose matched key shares no word with the property (distinct need -> keys):')
c = collections.Counter()
for r in rows:
    if not r['strict'] and r['s13'] and not r['s14'] and not r['shares']:
        c[(r['race'], r['need'], tuple(r['blk_keys']))] += 1
for k, v in sorted(c.items()):
    print('  ', v, k)
print()
print('F1 flips whose key shares a word (distinct need -> keys):')
c = collections.Counter()
for r in rows:
    if not r['strict'] and r['s13'] and not r['s14'] and r['shares']:
        c[(r['race'], r['need'], tuple(r['blk_keys']))] += 1
for k, v in sorted(c.items()):
    print('  ', v, k)
print()
print('v14 silent while a single top-level text field states the value (joined-text test rejects):')
c = collections.Counter()
for r in rows:
    if not r['strict'] and r['s14'] and r['per_field']:
        c[(r['race'], r['family'], r['need'], tuple(r['per_field']))] += 1
for k, v in sorted(c.items()):
    print('  ', v, k)
