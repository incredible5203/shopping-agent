"""fork_2's replica losses by what the agent had: was a listing the replica labels correct in front of it, and did
that listing state every stated requirement (provable from its record)? Control slots (forks/fork_2/control) excluded.
Usage: python3 -I loss_classes.py FORK2_DIR"""
import json, gzip, glob, os, collections, sys
sys.path.insert(0, os.path.join(sys.argv[1], '..', '..', 'tests'))
import r20_replica_world as RW
st = RW.Store.get()
def facts(i): return ((st.catalogue.get(i) or {}).get('detail') or {}).get('facts') or {}
def val(i, field):
    f = facts(i); return f.get(field, f.get(field.replace('_', ' ')))
tot = collections.Counter(); per_task = collections.defaultdict(list); runs = []
for d in sorted(glob.glob(os.path.join(sys.argv[1], 'eval', 'run*-replica'))):
    if not os.path.exists(os.path.join(d, 'calls.jsonl.gz')):
        continue
    plan = json.load(open(os.path.join(d, 'plan.json')))
    slots = {s for s, (path, _) in plan['artifacts'].items() if 'fork_2' in path and 'control' not in path}
    prompts = collections.defaultdict(str)
    for line in gzip.open(os.path.join(d, 'calls.jsonl.gz'), 'rt'):
        x = json.loads(line); s, t = x['episode'].split(':', 1)
        if s in slots: prompts[t] += json.dumps(x.get('request'))
    runs.append(os.path.basename(d))
    for line in open(os.path.join(d, 'episodes.jsonl')):
        e = json.loads(line)
        if e['slot'] not in slots: continue
        t, cat = e['task'], e['verdict']['category']
        per_task[t].append(cat == 'correct'); tot['episodes'] += 1
        if cat == 'correct': continue
        rules = st.tasks[t]['labels'].get('rules') or {}
        correct = [json.loads(k)[0][0] for k, v in st.tasks[t]['labels']['orders'].items() if v.get('category') == 'correct']
        seen = [c for c in correct if c in prompts[t]]
        provable = [c for c in seen if all(val(c, k['field']) is not None for k in rules.get('constraints') or [])]
        lines = [x['id'] for x in ((e.get('orders') or [{}])[-1].get('lines') or [])]
        ending = 'no order' if not lines else ('ordered a line silent on a stated requirement' if any(val(lines[0], k['field']) is None for k in rules.get('constraints') or []) else 'ordered a line stating the requirements')
        had = 'a correct listing stating every stated requirement was in its prompts' if provable else ('a correct listing was in its prompts' if seen else 'no correct listing ever in its prompts')
        tot[(cat, had, ending)] += 1
print('runs', len(runs), 'episodes', tot.pop('episodes'))
for k, v in sorted(tot.items(), key=lambda kv: -kv[1]): print(f'  {v:3d}  {k[0]} | {k[1]} | {k[2]}')
some = sorted(((sum(v), len(v), t) for t, v in per_task.items() if 0 < sum(v) < len(v)), key=lambda x: x[0] / x[1])
print('tasks', len(per_task), '| always right', sum(all(v) for v in per_task.values()), '| always wrong', sum(not any(v) for v in per_task.values()),
      '| sometimes right', len(some), [(t, f'{a}/{n}') for a, n, t in some])
