import collections, pickle, sys
race = int(sys.argv[1])
d = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/race{race}.pkl', 'rb'))
c = collections.Counter(); kind = {}
for r in d['runs']:
    for x in r['msgs']:
        if x['spread'] >= 5:
            k = ' '.join(x['reply'].split())
            c[k] += 1; kind[k] = x['kind']
print(f'race {race}: distinct generic replies {len(c)}; by class', collections.Counter(kind.values()))
for k, v in sorted(c.items(), key=lambda kv: (kind[kv[0]], -kv[1])):
    if kind[k] in ('generic other',) or (len(sys.argv) > 2 and kind[k] == sys.argv[2]):
        print(f'{v:4d} {kind[k]:14s} {k[:170]}')
