import json, collections
A = ('v8', 'v12', 'v12+LN', 'v12+AN')
L = {a: json.load(open(f'out_{a}.json')) for a in A}
key = lambda r: (r['process'], r['items'], r['limit'], r['dialect'], r['single'], r['pattern'])
I = {a: {key(r): r for r in rows} for a, rows in L.items()}
def lw(r):
    return '-' if not r['late'] else f"i{r['late'][0][0]}x{r['late'][0][1]}{'a' if r['late'][0][3] else 'u'}"
tab = collections.Counter()
for k in I['v8']:
    if k[1] == 1: continue
    tab[k[:4] + tuple(f"{I[a][k]['decision'][:9]}/{lw(I[a][k])}" for a in A)] += 1
print('process items limit dialect |', ' | '.join(A))
for row, c in sorted(tab.items()):
    if len(set(row[4:])) > 1:
        print(row[:4], '|', ' | '.join(row[4:]), '| runs', c)
