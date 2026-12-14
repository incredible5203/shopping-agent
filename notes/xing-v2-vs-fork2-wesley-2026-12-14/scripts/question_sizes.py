"""The number of properties each message of a run lists, as a pattern per run ("2-2-3"), by message budget and task
shape. 0 stands for a message that is not a property question (a total, an approval); 9 for nine or more.

usage: python3 -I -B question_sizes.py CACHE RACES AGENT[,AGENT...]
"""
import collections
import pickle
import re
import sys

cache, races, agents = sys.argv[1], [int(x) for x in sys.argv[2].split(',')], sys.argv[3].split(',')
runs = []
for n in races:
    runs += pickle.load(open(f'{cache}/runs{n}.pkl', 'rb'))


def listed(text):
    m = re.search(r'\b(?:what|which)\s+(.*?)\s+(?:would|do|should|are|is|might|could)\b', str(text), re.I)
    if not m:
        return []
    return [p for p in (x.strip(' ,.?').lower() for x in re.split(r',|\bor\b|\band\b|/', m.group(1))) if p]


for a in agents:
    for budget in sorted({r['budget'] for r in runs}):
        for shape in ('one', 'several'):
            g = [r for r in runs if r['agent'] == a and r['budget'] == budget and r['shape'] == shape and r['msgs']]
            if not g:
                continue
            pat = collections.Counter('-'.join(str(min(len(listed(m['text'])), 9)) for m in r['msgs']) for r in g)
            asked = sum(sum(len(listed(m['text'])) for m in r['msgs']) for r in g) / len(g)
            print(f"{a:10s} budget {budget} {shape:7s} runs {len(g):3d}  properties named per run {asked:4.1f}  patterns: " + ', '.join(f'{k}: {v}' for k, v in pat.most_common(8)))
