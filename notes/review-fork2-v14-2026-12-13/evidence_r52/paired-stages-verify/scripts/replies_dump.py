import pickle, collections, sys, re
sys.dont_write_bytecode=True
runs = pickle.load(open('out/r52_all.pkl','rb'))
c = collections.defaultdict(collections.Counter)
for r in runs:
    for s in r['body']['interaction'] or []:
        if s.get('shopper_message'):
            c[r['family'][:6]][s['shopper_message']] += 1
for f in sorted(c):
    print('=====', f, 'distinct', len(c[f]), 'total', sum(c[f].values()))
    for m, n in c[f].most_common(60):
        print(f'{n:5d}  {m[:200]}')
