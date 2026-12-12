"""Every recorded veto action (ruled_* events) in fork_2's replica runs, with the episode verdict and the labels of
the listing acted on. Read-only on forks/fork_2/eval and the replica labels."""
import sys
sys.dont_write_bytecode = True
import json, glob, os, gzip, collections
EVAL = '/work/_tensor/oro/private/oro/forks/fork_2/eval/'
T = json.load(gzip.open('/work/_tensor/oro/private/oro/notes/qualifying-replica/data/tasks.json.gz'))
def lab(t, i):
    for k, v in T[t]['labels']['orders'].items():
        l = json.loads(k)
        if len(l) == 1 and l[0][0] == i:
            return v['category']
    return 'unlabelled'
c = collections.Counter()
for f in sorted(glob.glob(EVAL + 'run*replica*/events/*.json')):
    run = f.split('/')[-3]
    ev = json.load(open(f))
    hits = [x for x in ev if isinstance(x, dict) and str(x.get('kind', '')).startswith(('ruled', 'late_ruled'))]
    if not hits:
        continue
    slot, _, task = os.path.basename(f)[:-5].partition('-')
    plan = json.load(open(EVAL + run + '/plan.json'))
    if 'control/' in plan['artifacts'][slot][0]:
        continue
    v = next((json.loads(l)['verdict'].get('category') for l in open(EVAL + run + '/episodes.jsonl') if json.loads(l)['task'] == task and json.loads(l)['slot'] == slot), None)
    acted = sorted({i for h in hits for i in ([h['out']] if h.get('out') else (h.get('lines') or []) + ([h['line']] if h.get('line') else []))})
    print(run, task, [h['kind'] for h in hits], 'acted on', [(i, lab(task, i)) for i in acted], '| final verdict', v)
    c[v] += 1
    for i in acted:
        c[('acted-on label', lab(task, i))] += 1
print(dict(c))
