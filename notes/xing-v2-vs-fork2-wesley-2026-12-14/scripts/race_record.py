"""Race record of named agents from the public race index: raw passes, the anchor, the delta in runs, the weighted
score and rank, and whether the version was carried into the next race. Also, per race, the cut: the lowest raw
score carried and the highest not carried.

usage: python3 -I -B race_record.py AGENT[,AGENT...] FIRST_RACE RACE_JSON [RACE_JSON ...]
A RACE_JSON is the body of GET /v1/public/races/<race id> (plain or gzip, with or without the harvest's envelope).
"""
import gzip
import json
import sys

names = sys.argv[1].split(',')
first = int(sys.argv[2])
races = {}
for p in sys.argv[3:]:
    d = json.load(gzip.open(p) if p.endswith('.gz') else open(p))
    d = d.get('body', d)
    if d.get('race', {}).get('status') == 'RACE_COMPLETE' and d['race']['race_number'] >= first:
        races[d['race']['race_number']] = d
print('race  anchor  scored  carried  cut: lowest raw carried / highest not carried (runs against the anchor)   raw max   top-50 mean')
for n in sorted(races):
    qs = [q for q in races[n]['qualifiers'] if q.get('race_score') is not None]
    anchor = next(w['anchor'] for q in qs for w in q['window'] if w['race_number'] == n)
    kept = [q for q in qs if not q['eliminated_at']]
    lost = [q for q in qs if q['eliminated_at']]
    raws = sorted((q['race_score'] for q in qs), reverse=True)
    lo = min(q['race_score'] for q in kept)
    # the reigning top is carried whatever it scores; show the lowest carried among the others too
    lo2 = sorted(q['race_score'] for q in kept)[1] if len(kept) > 1 else lo
    hi = max((q['race_score'] for q in lost), default=0)
    print(f"{n:4d}  {anchor:.4f}  {len(qs):5d}  {len(kept):6d}   {(lo - anchor) * 180:+5.1f} (second lowest {(lo2 - anchor) * 180:+5.1f}) / {(hi - anchor) * 180:+5.1f}"
          f"                                    {raws[0]:.4f}    {sum(raws[:50]) / 50:.4f}")
print()
print(f"{'agent':10s} " + ''.join(f"| race {n}: passes, delta (runs), rank, carried   " for n in sorted(races)) + '| mean delta of the races run')
for a in names:
    cells, deltas = [], []
    for n in sorted(races):
        qs = [q for q in races[n]['qualifiers'] if q.get('agent_name') == a and q.get('race_score') is not None]
        if not qs:
            cells.append(f"| {'-':^42s} ")
            continue
        q = max(qs, key=lambda q: q['version_number'])
        anchor = next(w['anchor'] for w in q['window'] if w['race_number'] == n)
        d = (q['race_score'] - anchor) * 180
        deltas.append(d)
        cells.append(f"| v{q['version_number']:<3d} {round(q['race_score'] * 180):3d}  {d:+6.1f}  rank {q['race_rank']:3d}  {'carried' if not q['eliminated_at'] else 'not carried':11s}   ")
    print(f'{a:10s} ' + ''.join(cells) + (f'| {sum(deltas) / len(deltas):+5.1f} over {len(deltas)}' if deltas else '|'))
