"""For held-back properties a run never named: did the run name a near name instead, a property that shares a
distinctive word stem with it ("packaging type" for "pack type", "seating capacity" for "seats")? Words such as
"type", "size", "style" and "number" are left out of the match; two words match when one starts with the other's
first four letters or more.

usage: python3 -I -B near_names.py CACHE RACES AGENT[,AGENT...]
"""
import collections
import pickle
import re
import sys

cache, races, agents = sys.argv[1], [int(x) for x in sys.argv[2].split(',')], sys.argv[3].split(',')
GENERIC = {'type', 'types', 'size', 'sizes', 'style', 'number', 'of', 'the', 'and', 'or', 'for', 'feature', 'features', 'option', 'options', 'kind', 'level'}
norm = lambda t: ' '.join(re.sub(r'[^a-z0-9]+', ' ', str(t).lower()).split())


def listed(text):
    m = re.search(r'\b(?:what|which)\s+(.*?)\s+(?:would|do|should|are|is|might|could)\b', str(text), re.I)
    return [norm(p) for p in re.split(r',|\bor\b|\band\b|/', m.group(1)) if norm(p)] if m else []


def near(a, b):
    wa = [w for w in a.split() if w not in GENERIC and len(w) >= 4]
    wb = [w for w in b.split() if w not in GENERIC and len(w) >= 4]
    return any(x[:4] == y[:4] and (x.startswith(y[:max(4, min(len(x), len(y)) - 2)]) or y.startswith(x[:max(4, min(len(x), len(y)) - 2)])) for x in wa for y in wb)


runs = []
for n in races:
    runs += pickle.load(open(f'{cache}/runs{n}.pkl', 'rb'))
for agent in agents:
    c, ex = collections.Counter(), collections.Counter()
    for r in runs:
        if r['agent'] != agent or not r['held_spread']:
            continue
        asked = [p for m in r['msgs'] for p in listed(m['text'])]
        joined = ' | '.join(asked)
        for prop in r['held_spread']:
            p = norm(prop)
            if prop in r['heard_spread'] or p in joined:
                continue
            hit = [a for a in asked if near(p, a) and a != p]
            c['near name asked' if hit else 'nothing near asked'] += 1
            if hit:
                ex[(p, hit[0])] += 1
    n = sum(c.values())
    print(f"== {agent}: held-back properties never named {n}; a near name asked instead {c['near name asked']} ({100 * c['near name asked'] / max(1, n):.0f}%)")
    print('   commonest pairs (held back -> asked):', ', '.join(f'{a} -> {b} ({k})' for (a, b), k in ex.most_common(12)))
