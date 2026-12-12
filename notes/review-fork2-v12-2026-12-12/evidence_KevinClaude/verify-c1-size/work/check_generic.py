import pickle, sys, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work')
import labels as L
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-size/work')
import indep as I
for race in (49, 50, 51):
    runs, gen, held = I.build(race, None)
    d = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/race{race}.pkl', 'rb'))
    theirs = {}
    for r in d['runs']:
        for x in r['msgs']:
            if x['spread'] >= 5:
                theirs[I.key(x['reply'])] = L.cls(x)
    cm = collections.Counter()
    bad = []
    for k, c in gen.items():
        t = theirs.get(k)
        cm[(c, t)] += 1
        tt = {'no preference': 'nopref'}.get(t, t)
        if c != tt:
            bad.append((c, t, k))
    print(race, 'generic texts mine', len(gen), 'theirs', len(theirs), dict(cm))
    for b in bad:
        print('   DIFF', b)
