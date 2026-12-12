import json, collections
A = ('v8', 'v12', 'v12+LN', 'v12+AN')
L = {a: json.load(open(f'out_{a}.json')) for a in A}
key = lambda r: (r['process'], r['items'], r['limit'], r['dialect'], r['single'], r['pattern'])
I = {a: {key(r): r for r in rows} for a, rows in L.items()}
F = ('decision', 'late', 'msg_used', 'interview', 'unasked_items')
for a in A[1:]:
    dif = collections.Counter()
    for k, r in I['v8'].items():
        o = I[a][k]
        for f in F:
            if r[f] != o[f]:
                dif[f] += 1
    dec = sum(I['v8'][k]['decision'] != I[a][k]['decision'] for k in I['v8'])
    print(a, 'vs v8: runs', len(I['v8']), 'field differences', dict(dif))
# held decision flips v8 -> v12, by (process, items, limit, dialect)
flip = collections.Counter((k[0], k[1], k[2], k[3], I['v8'][k]['decision'], I['v12'][k]['decision']) for k in I['v8'] if I['v8'][k]['decision'] != I['v12'][k]['decision'])
for r, c in sorted(flip.items()): print('flip', r, c)
# reserve and gate messages
for a in A:
    rows = L[a]
    print(a, 'over-limit', sum(r['over'] for r in rows), 'reserve kept', sum(r['reserve_ok'] for r in rows), '/', len(rows),
          'min(left_for_gate - reserve)', min(r['left_for_gate'] - r['reserve'] for r in rows))
