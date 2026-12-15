"""When a held-back property was named in a message and still not heard: where it stood in the message, how many
properties the message named, and what the shopper answered (a request to ask one thing at a time, a sign of
confusion, a generic answer, or a specific answer about another property).

Reads the run records of the race readers (runsN.pkl). Properties are read from a question as the race readers
read them; the reply kinds use the pacing and confusion patterns of the study's first_question.py.

usage: python3 -I -B named_not_heard.py CACHE RACES AGENT[,AGENT...]
"""
import collections
import pickle
import re
import sys

cache, races, agents = sys.argv[1], [int(x) for x in sys.argv[2].split(',')], sys.argv[3].split(',')
PACING = re.compile(r"one (?:at a time|thing at a time|question at a time|by one)|single file|single (?:matter|item|question|thing|query|enquiry)|(?:just|only) (?:the )?(?:one|a single|the first|the next)|one (?:enquiry|query|question|thing|matter) (?:from you|each|at once|per)|don't stack|not stack|stack your|hold (?:back )?the (?:rest|others)|hold the rest|separate your|space (?:out|them)|between questions|each as it comes|first (?:matter|question|thing)|in order|slow down|take it gently|per round|one in front|queue|too many (?:questions|sails|things)|before the second|crowded plate|too much at once|all at once|in turn|its own answer|keep the others|most important thing first", re.I)
CONFUSED = re.compile(r"haven't a clue|what you meant|what you're getting at|give it (?:me )?(?:another go|again)|puzzle out|slipped through|didn't (?:catch|follow|quite)|did not (?:catch|follow)|lost me|make (?:head|sense)|beyond me|over my head|can't make out|couldn't make out|say (?:it|that) again|run that by me|not sure what you|don't (?:follow|understand)|do not (?:follow|understand)|what do you mean|mean by that|not following|simpler", re.I)
norm = lambda t: ' '.join(re.sub(r'[^a-z0-9]+', ' ', str(t).lower()).split())


def listed(text):
    m = re.search(r'\b(?:what|which)\s+(.*?)\s+(?:would|do|should|are|is|might|could)\b', str(text), re.I)
    if not m:
        return []
    return [norm(p) for p in re.split(r',|\bor\b|\band\b|/', m.group(1)) if norm(p)]


runs = []
for n in races:
    runs += pickle.load(open(f'{cache}/runs{n}.pkl', 'rb'))
for agent in agents:
    where, size, reply, budget = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
    heard_where = collections.Counter()
    total = 0
    for r in runs:
        if r['agent'] != agent or not r['held_spread']:
            continue
        for prop in r['held_spread']:
            p = norm(prop)
            for i, m in enumerate(r['msgs']):
                props = listed(m['text'])
                if p not in props:
                    continue
                pos = 'first in its message' if props[0] == p else 'later in its message'
                if prop in r['heard_spread']:
                    heard_where[(pos, min(len(props), 4))] += 1
                    break
                total += 1
                where[pos] += 1
                size[min(len(props), 4)] += 1
                budget[r['budget']] += 1
                text = m['reply']
                kind = 'asked to ask one thing at a time' if PACING.search(text) else 'confused' if CONFUSED.search(text) else 'answered something else or generically'
                reply[kind] += 1
                break
    print(f'== {agent}: held-back properties named and not heard: {total}')
    print('   position:', dict(where))
    print('   properties in that message (4 = four or more):', dict(sorted(size.items())))
    print('   the reply to that message:', dict(reply))
    print('   by budget:', dict(budget))
    print('   for comparison, heard properties by (position, properties in the message):', dict(sorted(heard_where.items())))
