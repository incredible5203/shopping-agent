"""Summarise population pickles: per world, (line, need) pairs by silent_on part; F1's acting set; v14's remaining
silent set with where the value is. Usage: python3 -I pop_summary.py pop49.pkl pop50.pkl pop51.pkl"""
import collections, pickle, sys
SHAPE = {
    'w-0e005e1ce82b': 'R49 nested dict (properties_table)', 'w-823bc041ccd4': 'R49 text (features_map: a=b; ...)',
    'w-9f10cef41426': 'R49 nested dict (facts)', 'w-211220fc0605': 'R50 nested dict (item_properties)',
    'w-9cae654f0769': 'R50 text (facts: a=b; ...)', 'w-fd20e8e53ab7': 'R50 nested dict (facts)',
    'w-4b2b46dc392f': 'R51 text (features_map: a=b; ...)', 'w-6000c8c0d806': 'R51 flat search + nested attributes_table on TechnicalData',
    'w-796213a6028e': 'R51 nested dict (facts)'}
rows = []
for p in sys.argv[1:]:
    rows += pickle.load(open(p, 'rb'))
print('pairs', len(rows), 'agent silent_on == recomputed s14:', sum(r['agent14'] == r['s14'] for r in rows), '/', len(rows))
print()
hdr = ('world', 'pairs', 'not strictly held', 'pre (no named/bound key)', 'v13 silent', 'v14 silent', 'F1 acts', 'F1 acts on passed', 'F1 acts, line accepted', 'distinct (task,line,need) F1')
print(' | '.join(hdr))
fam = collections.defaultdict(list)
for r in rows:
    fam[(r['race'], r['family'])].append(r)
tot = collections.Counter()
for (race, f), rs in sorted(fam.items()):
    ns = [r for r in rs if not r['strict']]
    pre = [r for r in ns if r['pre']]
    s13 = [r for r in ns if r['s13']]
    s14 = [r for r in ns if r['s14']]
    f1 = [r for r in ns if r['s13'] and not r['s14']]
    vals = (len(rs), len(ns), len(pre), len(s13), len(s14), len(f1), sum(r['passed'] for r in f1), sum(r['accepted'] for r in f1), len({(r['task'], r['line'], r['need']) for r in f1}))
    for k, v in zip(hdr[1:], vals):
        tot[k] += v
    print(SHAPE.get(f, f), f, '|', ' | '.join(str(v) for v in vals))
print('TOTAL |', ' | '.join(str(tot[k]) for k in hdr[1:]))
print()
print('F1 acting pairs, by task / line / need / key holding the value (blk_near) / passed / accepted:')
f1 = [r for r in rows if not r['strict'] and r['s13'] and not r['s14']]
c = collections.Counter((r['race'], r['task'], r['line'], r['need'], tuple(r['where']['blk_near']), r['passed'], r['accepted']) for r in f1)
for k, v in sorted(c.items()):
    print('  ', v, k)
print()
print('v14 still silent (not strictly held, pre true, neither test hits): where an independent substring test finds the value:')
rem = [r for r in rows if not r['strict'] and r['s14']]
cat = collections.Counter()
ex = collections.defaultdict(list)
for r in rem:
    w = r['where']
    if w['blk_sub']:
        k = 'value substring in facts block, _near_holds rejects'
    elif w['top_sub']:
        k = 'value substring in a top-level text field, joined-text _near_holds rejects'
    elif w['other_dict'] or w['lists']:
        k = 'value in another nested dict or list'
    elif not w['in_full']:
        k = 'line never read (search row only), value absent'
    else:
        k = 'value absent from the stored record (substring test)'
    cat[(r['race'], k)] += 1
    ex[(r['race'], k)].append(r)
for k, v in sorted(cat.items()):
    print('  ', v, k)
    seen = set()
    for r in ex[k]:
        key = (r['task'], r['line'], r['need'])
        if key in seen:
            continue
        seen.add(key)
        if len(seen) > 6:
            break
        w = r['where']
        print('       ', r['task'], r['line'], repr(r['need']), 'passed' if r['passed'] else 'failed', 'acc' if r['accepted'] else '-', 'blk_sub', w['blk_sub'], 'top_sub', w['top_sub'], 'other', w['other_dict'] + w['lists'])
