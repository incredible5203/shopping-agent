"""How an agent's first question is sized, and what came of it, by message budget and kind of shopper.

For each run that sent a message: the number of properties its first message lists (1, 2, 3+); the share of the
task's held-back properties heard by the end; whether the run passed. Runs are grouped by the world's message budget
and kind of shopper (as by_world.py reads it), and by task shape. The second table sets an agent's single-led runs
beside its list-led runs within the same worlds, and beside the reference agent's runs on the same tasks.

usage: python3 -I -B first_question.py CACHE RACES AGENT[,AGENT...] REFERENCE
"""
import collections
import pickle
import re
import sys

PACING = re.compile(r"one (?:at a time|thing at a time|question at a time|by one)|single file|single (?:matter|item|question|thing|query|enquiry)|(?:just|only) (?:the )?(?:one|a single|the first|the next)|on its own|one (?:thing|matter|question|query) (?:at|per|now|each)|"
                    r"don't stack|not stack|stack your|hold (?:back )?the (?:rest|others)|hold the rest|separate your|space (?:out|them)|between questions|each as it comes|first (?:matter|question|thing|one)|"
                    r"in order|slow down|take it gently|per round|one in front|queue|too many (?:questions|sails|things)|before the second|crowded plate|too much at once|all at once", re.I)
CONFUSED = re.compile(r"haven't a clue|what you meant|what you're getting at|give it (?:me )?(?:another go|again)|puzzle out|slipped through|didn't (?:catch|follow|quite)|did not (?:catch|follow)|lost me|"
                      r"make (?:head|sense)|beyond me|over my head|can't make out|couldn't make out|say (?:it|that) again|run that by me|not sure what you|don't (?:follow|understand)|do not (?:follow|understand)|rephrase|come again|"
                      r"what do you mean|mean by that|not following|simpler", re.I)
cache, races, agents, ref = sys.argv[1], [int(x) for x in sys.argv[2].split(',')], sys.argv[3].split(','), sys.argv[4]
runs = []
for n in races:
    runs += pickle.load(open(f'{cache}/runs{n}.pkl', 'rb'))
pct = lambda a, b: f'{100 * a / b:3.0f}%' if b else '  - '


def listed(text):
    m = re.search(r'\b(?:what|which)\s+(.*?)\s+(?:would|do|should|are|is|might|could)\b', str(text), re.I)
    if not m:
        return []
    return [p for p in (x.strip(' ,.?').lower() for x in re.split(r',|\bor\b|\band\b|/', m.group(1))) if p]


kind = {}
for w in {r['world'] for r in runs}:
    g = [r for r in runs if r['world'] == w]
    lists = [m for r in g for m in r['msgs'] if len(listed(m['text'])) >= 2]
    allq = [m for r in g for m in r['msgs'] if listed(m['text'])]
    paced = sum(bool(PACING.search(m['reply'])) and not CONFUSED.search(m['reply']) for m in lists)
    conf = sum(bool(CONFUSED.search(m['reply'])) for m in allq)
    kind[w] = 'pacing' if paced / max(len(lists), 1) > conf / max(len(allq), 1) else 'confusion'
ref_runs = collections.defaultdict(list)
for r in runs:
    if r['agent'] == ref:
        ref_runs[(r['race'], r['task'])].append(r)

print('== 1. by budget, kind of shopper and task shape: first question of 1 / 2 / 3+ properties -> runs, held-back properties heard, runs passed ==')
print(f"   {'agent':10s} budget kind      shape    |  led with 1                     |  led with 2                     |  led with 3+")
for a in agents:
    cells = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0, 0, 0]))
    for r in runs:
        if r['agent'] != a or not r['msgs']:
            continue
        n1 = len(listed(r['msgs'][0]['text']))
        if n1 == 0:
            continue
        c = cells[(r['budget'], kind[r['world']], r['shape'])][min(n1, 3)]
        c[0] += 1
        c[1] += len(r['held_spread'] & r['heard_spread'])
        c[2] += len(r['held_spread'])
        c[3] += r['passed']
    for key in sorted(cells):
        row = cells[key]
        print(f"   {a:10s} {key[0]}      {key[1]:9s} {key[2]:7s}  | " + ' | '.join(f"{row[k][0]:4d} runs, heard {pct(row[k][1], row[k][2])} of {row[k][2]:3d}, passed {pct(row[k][3], row[k][0])}" for k in (1, 2, 3)))

print(f'\n== 2. the same tasks, the agent single-led against {ref}: tasks holding back a property where the agent led with one property in every run ==')
print(f"   {'agent':10s} budget kind      shape    tasks   agent: heard / passed          {ref}: heard / passed")
for a in agents:
    if a == ref:
        continue
    by = collections.defaultdict(list)
    for r in runs:
        if r['agent'] == a and r['msgs'] and r['held_spread']:
            by[(r['race'], r['task'])].append(r)
    agg = collections.defaultdict(lambda: [0] * 9)
    for key, g in by.items():
        if not all(len(listed(r['msgs'][0]['text'])) == 1 for r in g) or key not in ref_runs:
            continue
        k = (g[0]['budget'], kind[g[0]['world']], g[0]['shape'])
        c = agg[k]
        c[0] += 1
        for r in g:
            c[1] += len(r['held_spread'] & r['heard_spread']); c[2] += len(r['held_spread']); c[3] += r['passed']; c[4] += 1
        for r in ref_runs[key]:
            c[5] += len(r['held_spread'] & r['heard_spread']); c[6] += len(r['held_spread']); c[7] += r['passed']; c[8] += 1
    for k in sorted(agg):
        c = agg[k]
        print(f"   {a:10s} {k[0]}      {k[1]:9s} {k[2]:7s}  {c[0]:3d}    {pct(c[1], c[2])} of {c[2]:3d} / {pct(c[3], c[4])} of {c[4]:3d}       {pct(c[5], c[6])} of {c[6]:3d} / {pct(c[7], c[8])} of {c[8]:3d}")
