import pickle, collections, sys
sys.path.insert(0, '.')
from pace import key
from pacelabels import pacing_set, shapes
from width import width
for race in (49, 50, 51):
    runs = pickle.load(open(f'mine{race}.pkl', 'rb'))
    P = pacing_set(race, runs); S = shapes(runs)
    imm = collections.Counter(); later = collections.Counter(); runs_paced = 0; runs_restack = collections.Counter()
    for r in runs:
        if S[r['task']] <= 1: continue
        st = r['steps']; seen = False; first_after = True
        for i in range(len(st)):
            if seen:
                w = width(st[i][0])[0]
                if w:
                    (imm if first_after else later)['w>=2' if w >= 2 else 'w=1'] += 1
                    first_after = False
                    if w >= 2: runs_restack[r['agent']] += 1
            if key(st[i][1]) in P:
                if not seen: runs_paced += 1
                seen = True; first_after = True
    print(race, 'several-item runs with a pacing reply', runs_paced, '| first property question after a pacing reply', dict(imm), '| later ones', dict(later), '| restack by agent', dict(runs_restack))
