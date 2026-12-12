"""Calibration of the Part-3 reveal model on the observed race-50 multi-item dialogues of train and sasu_v8:
expected reveals from the (width, first-held-position) rates vs reveals observed in the replies (round-1 'revealed')."""
import sys; sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/rc2-attr')
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v11mech')
import pickle, collections, re
from shop import asked
RC = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/'
import importlib.util
spec = importlib.util.spec_from_file_location('p3', RC + 'r2-v11mech/p3_schedule.py')
eps = pickle.load(open(RC + 'rc2-attr/r50.pkl', 'rb'))
H = pickle.load(open(RC + 'r2-v11mech/data/r50_held_rerun.pkl', 'rb'))
heldS, shop_item, vocab = H['heldS'], H['shop_item'], H['vocab']
multi = pickle.load(open(RC + 'rc1-data/r50_multi.pkl', 'rb'))
NEG = re.compile(r"one subject|one question|after i've answered|one at a time|answered (it|this)|don't stack|singly|in sequence|what did you mean|didn't register|lost (me|you|my place)|greek|come again|run that past|easier way|more coffee|can't follow|technical bits|maths exam|holiday mode|try again|another way|explain it|what was that|year (four|six)|don't mind|no opinion|leave (that|it) open|no say|happy with the lot|take it or leave|whatever's usual|no bother|which would you reckon|anything'll do|nowt in my head|haven't really thought", re.I)
def held_for(t, ai):
    si = shop_item.get((t, ai))
    if si is None:
        for (t2, a2), s2 in shop_item.items():
            if t2 == t and a2.rstrip('s') == ai.rstrip('s'): si = s2; break
    return heldS.get((t, si), set()) if si else set()
RATE = {(1, 1): 280 / 350, (2, 1): (280 + 38) / (334 + 64), (2, 2): 133 / 208, (3, 1): (113 + 4 + 6) / (141 + 10 + 9), (3, 2): 43 / 88, (3, 3): 21 / 64}
def rate(w, k):
    if w >= 4: return {1: 0.85, 2: 0.53, 3: 0.41, 4: 0.33}.get(k, 0.13)
    return RATE.get((w, k), 0.0)
for ag in ('train', 'sasu_v8'):
    exp = obs = props = named = 0; n = 0; per_task = collections.defaultdict(lambda: [0.0, 0])
    for e in eps:
        if e['agent'] != ag or e['task'] not in multi: continue
        n += 1; told = collections.defaultdict(set)
        for m, r in e['pairs']:
            a = asked(m)
            if not a: continue
            ps, it = a; Hs = held_for(e['task'], it) - told[it]
            props += len(ps); named += sum(1 for p in ps if p in Hs)
            k = next((i for i, p in enumerate(ps) if p in Hs), None)
            if k is not None:
                exp += rate(len(ps), k + 1); per_task[e['task']][0] += rate(len(ps), k + 1)
            low = (r or '').lower()
            if r and not NEG.search(r):
                hit = [p for p in ps if p in Hs and re.search(r'\b' + re.escape(p) + r'\b', low)]
                if hit:
                    obs += 1; per_task[e['task']][1] += 1; told[it].add(hit[0])
    print(f'{ag}: multi episodes {n}; props/ep {props / n:.2f}; held labels named {named}; expected reveals (rate model) {exp:.1f}; observed reveals of asked held labels {obs}')
