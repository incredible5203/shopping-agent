"""What an agent asks next after a shopper refuses a list ("one at a time"), and whether the refused list held the
held-back property.

For each run: each message naming two or more properties whose reply asks to ask one thing at a time, and the next
message of the run. The next message is placed as: the refused list's first property again; another property of the
refused list; properties not in the refused list; no next message. Beside it: whether the refused list held a
held-back property of the task and where (first or later), and whether the run heard it in the end.

usage: python3 -I -B after_pacing.py CACHE RACES AGENT[,AGENT...]
"""
import collections
import pickle
import re
import sys

cache, races, agents = sys.argv[1], [int(x) for x in sys.argv[2].split(',')], sys.argv[3].split(',')
PACING = re.compile(r"one (?:at a time|thing at a time|question at a time|by one)|single file|single (?:matter|item|question|thing|query|enquiry)|(?:just|only) (?:the )?(?:one|a single|the first|the next)|one (?:enquiry|query|question|thing|matter) (?:from you|each|at once|per)|don't stack|not stack|stack your|hold (?:back )?the (?:rest|others)|hold the rest|separate your|space (?:out|them)|between questions|each as it comes|first (?:matter|question|thing)|in order|slow down|take it gently|per round|one in front|queue|too many (?:questions|sails|things)|before the second|crowded plate|too much at once|all at once|in turn|its own answer|keep the others|most important thing first", re.I)
norm = lambda t: ' '.join(re.sub(r'[^a-z0-9]+', ' ', str(t).lower()).split())


def listed(text):
    m = re.search(r'\b(?:what|which)\s+(.*?)\s+(?:would|do|should|are|is|might|could)\b', str(text), re.I)
    return [norm(p) for p in re.split(r',|\bor\b|\band\b|/', m.group(1)) if norm(p)] if m else []


runs = []
for n in races:
    runs += pickle.load(open(f'{cache}/runs{n}.pkl', 'rb'))
for agent in agents:
    nxt, held_where, heard = collections.Counter(), collections.Counter(), collections.Counter()
    for r in runs:
        if r['agent'] != agent:
            continue
        held = {norm(p) for p in r['held_spread'] or set()}
        heard_names = {norm(p) for p in r['heard_spread'] or set()}
        for i, m in enumerate(r['msgs']):
            props = listed(m['text'])
            if len(props) < 2 or not PACING.search(m['reply']):
                continue
            later = listed(r['msgs'][i + 1]['text']) if i + 1 < len(r['msgs']) else None
            if later is None:
                kind = 'no next message'
            elif props[0] in later:
                kind = "the refused list's first property again"
            elif set(later) & set(props[1:]):
                kind = 'another property of the refused list'
            else:
                kind = 'properties not in the refused list'
            nxt[kind] += 1
            where = 'first' if props[0] in held else 'later' if set(props[1:]) & held else 'not in the list'
            held_where[(where, kind)] += 1
            if where == 'later':
                heard['later: heard in the end' if set(props[1:]) & held & heard_names else 'later: not heard'] += 1
    n = sum(nxt.values())
    print(f'== {agent}: lists refused with "one at a time": {n}')
    for k, v in nxt.most_common():
        print(f'   next message: {k:42s} {v:4d} ({100 * v / max(1, n):.0f}%)')
    print('   where the held-back property stood in the refused list, by what came next:')
    for (w, k), v in sorted(held_where.items()):
        print(f'      {w:16s} {k:42s} {v:4d}')
    print('   held-back property later in the refused list:', dict(heard))
