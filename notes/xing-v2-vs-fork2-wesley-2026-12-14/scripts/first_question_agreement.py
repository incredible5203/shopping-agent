"""Reading A of fork3-v0-review.md, section 8: is an agent's first question on long tasks as like the reference
agent's as the reference agent's own two runs are like each other?

Each task of a race is run on two validators. The first property of a run is the first property its first message
to the shopper names ("What X or Y would you like for the Z?" gives X). Two shares are taken, by number of items:
- within the reference: the tasks on which the reference agent's two runs name the same first property;
- between: the pairs (agent's run, reference agent's run on the same validator) that name the same first property.
  Where the two agents share no validator on a task, every run of one is paired with every run of the other.
The gap is within less between. The reading compares the gap on tasks of four items or more with the gap on
one-item tasks.

usage: python3 -I -B first_question_agreement.py CACHE RACE[,RACE...] AGENT REFERENCE
       (CACHE holds runsN.pkl as build_runs.py writes them)
"""
import collections
import pickle
import re
import sys

cache, races, agent, ref = sys.argv[1], [int(x) for x in sys.argv[2].split(',')], sys.argv[3], sys.argv[4]
runs = []
for n in races:
    runs += pickle.load(open(f'{cache}/runs{n}.pkl', 'rb'))


def first_property(run):
    if not run['msgs']:
        return None
    m = re.search(r'\b(?:what|which)\s+(.*?)\s+(?:would|do|should|are|is|might|could)\b', str(run['msgs'][0]['text']), re.I)
    if not m:
        return ''
    parts = [p for p in (x.strip(' ,.?').lower() for x in re.split(r',|\bor\b|\band\b|/', m.group(1))) if p]
    return parts[0] if parts else ''


group = lambda items: '1' if items == 1 else '2' if items == 2 else '3' if items == 3 else '4 or more'
by = collections.defaultdict(dict)
for r in runs:
    if r['agent'] in (agent, ref):
        by[(r['race'], r['task'])][(r['agent'], r['validator'])] = r
within, between, asked = collections.defaultdict(list), collections.defaultdict(list), collections.defaultdict(lambda: [0, 0, 0, 0])
how = collections.Counter()
for (race, task), cell in sorted(by.items()):
    mine = {v: r for (a, v), r in cell.items() if a == agent}
    theirs = {v: r for (a, v), r in cell.items() if a == ref}
    if not theirs:
        continue
    g = group(next(iter(theirs.values()))['items'])
    for r in theirs.values():
        asked[g][0] += 1
        asked[g][1] += first_property(r) is not None
    for r in mine.values():
        asked[g][2] += 1
        asked[g][3] += first_property(r) is not None
    firsts = [first_property(r) for r in theirs.values()]
    if len(firsts) == 2 and all(f for f in firsts):
        within[g].append(firsts[0] == firsts[1])
    shared = [v for v in mine if v in theirs]
    pairs = [(mine[v], theirs[v]) for v in shared] or [(r, t) for r in mine.values() for t in theirs.values()]
    how[bool(shared)] += bool(mine)
    for r, t in pairs:
        a, b = first_property(r), first_property(t)
        if a and b:
            between[g].append(a == b)
pct = lambda v: f'{100 * sum(v) / len(v):5.1f}% of {len(v):3d}' if v else '    -        '
print(f'races {races}; agent {agent}; reference {ref}')
print(f'   tasks paired on a validator both agents ran on: {how[True]}; tasks with no such validator, where every run of one is paired with every run of the other: {how[False]}')
print('   items       runs that asked (reference; agent)      within the reference      between agent and reference      gap in points')
gaps = {}
for g in ('1', '2', '3', '4 or more'):
    w, b = within[g], between[g]
    gap = 100 * (sum(w) / len(w) - sum(b) / len(b)) if w and b else None
    gaps[g] = gap
    a = asked[g]
    print(f"   {g:10s}  {a[1]:3d} of {a[0]:3d}; {a[3]:3d} of {a[2]:3d}                 {pct(w)}          {pct(b)}               {'%+.1f' % gap if gap is not None else '-'}")
if gaps.get('1') is not None and gaps.get('4 or more') is not None:
    print(f"   the gap on tasks of four items or more less the gap on one-item tasks: {gaps['4 or more'] - gaps['1']:+.1f} points (the review reads 15 or more as the plan missing on long tasks)")
