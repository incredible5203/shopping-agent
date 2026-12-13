"""v15 smoke against v16 smoke (run72/run74 replica, run73/run75 baskets): tasks whose verdict changed, and the
pick_swap events (D1) in v15's run of each. Run: python3 -I -B smoke_diff.py <forks/fork_2/eval>"""
import glob, json, os, sys
E = sys.argv[1]


def verdicts(run):
    return {json.loads(l)['task']: (json.loads(l).get('verdict') or {}).get('category') for l in open(os.path.join(E, run, 'episodes.jsonl'))}


for a, b in (('run72-f2v15-subject-replica', 'run74-f2v16-subject-replica'), ('run73-f2v15-basket4-subject', 'run75-f2v16-basket4-subject')):
    va, vb = verdicts(a), verdicts(b)
    for t in sorted(set(va) | set(vb)):
        if va.get(t) == vb.get(t):
            continue
        swaps = []
        for f in glob.glob(os.path.join(E, a, 'events', '*' + t + '.json')):
            swaps = [(x['line'], x['best'], x['moved']) for x in json.load(open(f)) if x.get('kind') == 'pick_swap']
        print(f'{t[:52]:52s} v15 {va.get(t)!s:20s} v16 {vb.get(t)!s:20s} v15 pick_swap {swaps}')
