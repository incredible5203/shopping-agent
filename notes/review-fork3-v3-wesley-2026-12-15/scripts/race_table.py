"""A race's public standing from the status records of its qualifiers (as fetched by the readout: one status per
agent version). For each version: raw score of the race and its runs (raw x 180), delta against the anchor, the
weighted score, how many seed races its window holds, and whether it was eliminated in that race. Then the line
between carried and eliminated, for versions with two seed races (new versions) and for the others.

usage: python3 -I -B race_table.py STATUS_JSON RACE_NUMBER [AGENT ...]
"""
import json
import sys

path, race, names = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
rows = []
for vid, s in json.load(open(path)).items():
    w = s.get('window') or []
    this = next((y for y in w if y.get('race_number') == race), None)
    if not this or this.get('raw_score') is None:
        continue
    rows.append(dict(name=s.get('agent_name'), v=s.get('version_number'), raw=this['raw_score'], delta=this['delta'], weighted=s.get('race_score'),
                     seeds=sum(1 for y in w if y.get('is_seed')), elim=s.get('eliminated_in_race_number') == race,
                     window=[(y.get('race_number'), None if y.get('raw_score') is None else round(y['raw_score'] * 180)) for y in w]))
rows.sort(key=lambda r: -r['raw'])
anchor = rows[0]['raw'] - rows[0]['delta']
print(f'race {race}: {len(rows)} versions with a raw score; anchor {anchor:.4f} ({anchor * 180:.1f} runs); carried {sum(not r["elim"] for r in rows)}, eliminated {sum(r["elim"] for r in rows)}')
print('rank  name             runs  delta (runs)  weighted  seed races  carried   window (race, runs)')
for i, r in enumerate(rows, 1):
    if names and r['name'] not in names and i > 3:
        continue
    print(f"{i:4d}  {str(r['name'])[:16]:16s} {r['raw'] * 180:4.0f}  {r['delta'] * 180:+6.1f}        {r['weighted']:.4f}   {r['seeds']}           {'no' if r['elim'] else 'yes':7s}   {r['window']}")
for label, g in (('two seed races (new versions)', [r for r in rows if r['seeds'] == 2]), ('no seed race', [r for r in rows if r['seeds'] == 0])):
    by = {}
    for r in g:
        d = round(r['delta'] * 180)
        by.setdefault(d, [0, 0])[0 if not r['elim'] else 1] += 1
    print(f'{label}: by delta in runs, carried / eliminated: ' + ', '.join(f'{d:+d}: {c}/{e}' for d, (c, e) in sorted(by.items(), reverse=True)))
