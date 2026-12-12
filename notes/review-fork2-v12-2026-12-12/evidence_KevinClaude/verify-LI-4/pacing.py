import pickle, collections, re, sys
d = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-4/dialogues.pkl', 'rb'))
PACE = re.compile(r"one at a|one by one|in sequence|in turn|one question|single|each answered|first (?:one|question|thing|matter|bit|of those|part)|"
                  r"slow|pace|too many|several questions|lot of questions|lot at once|one thing|a time|piece by piece|apiece|step by step|"
                  r"just the first|most pressing|leave the rest|its own turn|separately|separate|one item|one matter|own turn|singly|"
                  r"each in|one after|bundle|all at once|all in one|at once|in one go|at a go|one go|batch|stack|pile", re.I)
race = sys.argv[1]
for who in ('sasu_v8', 'train'):
    runs = d.get((race, who))
    if not runs:
        continue
    c = collections.Counter()
    tot = 0
    for r in runs:
        for m, a, w in r['seq']:
            if w and w[0] >= 2:
                tot += 1
                if a and PACE.search(a):
                    c[a.strip()] += 1
    print(race, who, 'stacked', tot, 'pacing-like replies', sum(c.values()), 'distinct', len(c))
    for t, n in c.most_common(400):
        print('  ', n, t[:230])
