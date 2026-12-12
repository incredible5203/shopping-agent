import json, sys, collections
L = {a: json.load(open(f'out_{a}.json')) for a in ('v8', 'v12', 'v12+LN', 'v12+AN')}
key = lambda r: (r['process'], r['items'], r['limit'], r['dialect'], r['single'], r['pattern'])
I = {a: {key(r): r for r in rows} for a, rows in L.items()}
def lw(r):
    return '-' if not r['late'] else f"item{r['late'][0][0]}x{r['late'][0][1]}{'(asked)' if r['late'][0][3] else '(unasked)'}"
# Table: process, items, limit, dialect -> counts of (v8 decision/late, v12 decision/late)
tab = collections.Counter()
for k, r8 in I['v8'].items():
    r12 = I['v12'][k]
    tab[(k[0], k[1], k[2], k[3], r8['decision'], lw(r8), r8['left_for_gate'], r12['decision'], lw(r12), r12['left_for_gate'])] += 1
cur = None
for row, c in sorted(tab.items()):
    if row[0] != cur:
        cur = row[0]; print('==', cur)
    print(f"  items {row[1]} limit {row[2]} {row[3]:7s} | v8 {row[4]:9s} {row[5]:20s} gate {row[6]} | v12 {row[7]:9s} {row[8]:20s} gate {row[9]} | runs {c}")
