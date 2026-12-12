import pickle, collections, sys, re
sys.path.insert(0, '.')
from pace import key
from pacelabels import pacing_set, shapes
from width import width
def asked_properties(message):  # race_process_probe.py:79-81, for the count comparison only
    match = re.search(r'(?:what|which) (.+?) (?:would you like|should|do you)', message.split('?')[0].lower())
    return {p.strip() for p in re.split(r',| or ', match.group(1)) if p.strip()} if match else set()
for race in (49, 50, 51):
    runs = pickle.load(open(f'mine{race}.pkl', 'rb'))
    P = pacing_set(race, runs); S = shapes(runs)
    W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/'
    their_shape = pickle.load(open(f'{W}race{race}.pkl', 'rb'))['shape']
    c = collections.Counter()
    for r in runs:
        st = r['steps']
        for i in range(1, len(st)):
            if key(st[i-1][1]) in P:
                m = st[i][0]
                mine = width(m)[0]; theirs = len(asked_properties(m))
                c[('mine', S[r['task']] > 1, mine)] += 1
                c[('ap/their-shape', their_shape.get(r['task'], 0) > 1, min(theirs, 2))] += 1
    print(race, {k: v for k, v in sorted(c.items()) if k[1]})
