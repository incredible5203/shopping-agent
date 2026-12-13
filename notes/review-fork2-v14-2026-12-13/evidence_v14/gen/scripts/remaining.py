"""All distinct (task, line, need) where v14's silent_on still says silent (not strictly held), with the independent
placement of the value. Usage: python3 -I remaining.py pop49.pkl pop50.pkl pop51.pkl"""
import collections, pickle, sys
rows = []
for p in sys.argv[1:]:
    rows += pickle.load(open(p, 'rb'))
rem = collections.defaultdict(list)
for r in rows:
    if not r['strict'] and r['s14']:
        rem[(r['race'], r['family'], r['task'], r['line'], r['need'])].append(r)
for k, rs in sorted(rem.items()):
    w = rs[0]['where']
    print(len(rs), 'orders', sum(r['passed'] for r in rs), 'passed |', k, '| in_full', w['in_full'], '| accepted', rs[0]['accepted'],
          '| top_sub', w['top_sub'], 'top_near', w['top_near'], 'blk_sub', w['blk_sub'], 'other', w['other_dict'] + w['lists'], '| blk keys', w['blk_keys'][:14])
