"""Where a task's held-back property first stands in an agent's questions, and whether it was heard, by budget.

For every run on a task with held-back properties (those the shopper stated to two or more harvested runs): the
first message that lists the property (by its words) and its place in that message's list; or never listed. A
property counts as heard when the run's own replies stated it (the reader's heard_spread). One-item and
several-item tasks apart.

usage: python3 -I -B held_position.py CACHE RACES AGENT[,AGENT...]
"""
import collections
import pickle
import re
import sys

cache, races, agents = sys.argv[1], [int(x) for x in sys.argv[2].split(',')], sys.argv[3].split(',')
runs = []
for n in races:
    runs += pickle.load(open(f'{cache}/runs{n}.pkl', 'rb'))
words = lambda s: set(re.findall(r'[a-z0-9]+', str(s).lower()))
pct = lambda a, b: f'{100 * a / b:3.0f}%' if b else '  - '


def listed(text):
    m = re.search(r'\b(?:what|which)\s+(.*?)\s+(?:would|do|should|are|is|might|could)\b', str(text), re.I)
    if not m:
        return []
    return [p for p in (x.strip(' ,.?').lower() for x in re.split(r',|\bor\b|\band\b|/', m.group(1))) if p]


print(f"{'agent':9s} budget shape    held-back properties | first listed: message 1 place 1 / message 1 later / message 2 / message 3+ / never | heard of all | heard when: m1 p1 / m1 later / m2 / m3+")
for a in agents:
    for budget in sorted({r['budget'] for r in runs}):
        for shape in ('one', 'several'):
            where = collections.Counter()
            heard = collections.Counter()
            for r in runs:
                if r['agent'] != a or r['budget'] != budget or r['shape'] != shape or not r['held_spread']:
                    continue
                for h in r['held_spread']:
                    hw = words(h)
                    slot = 'never'
                    for i, m in enumerate(r['msgs']):
                        props = listed(m['text'])
                        k = next((j for j, p in enumerate(props) if hw and hw <= words(p)), None)
                        if k is not None:
                            slot = ('m1 p1' if k == 0 else 'm1 later') if i == 0 else ('m2' if i == 1 else 'm3+')
                            break
                    where[slot] += 1
                    heard[slot] += h in r['heard_spread']
            n = sum(where.values())
            if not n:
                continue
            print(f"{a:9s} {budget}      {shape:7s}  {n:4d}                 | " + ' / '.join(pct(where[s], n) for s in ('m1 p1', 'm1 later', 'm2', 'm3+', 'never'))
                  + f"                                    | {pct(sum(heard.values()), n)}         | " + ' / '.join(pct(heard[s], where[s]) for s in ('m1 p1', 'm1 later', 'm2', 'm3+')))
