"""Collect the recorded BRIEF readings (event kind 'brief') per replica task from fork_2's paid replica runs."""
import sys; sys.dont_write_bytecode = True
import json, glob, os, collections, pickle
EVAL = '/work/_tensor/oro/private/oro/forks/fork_2/eval/'
out = collections.defaultdict(list)   # task -> [(run, slot, brief)]
for d in sorted(glob.glob(EVAL + 'run*replica*')):
    run = os.path.basename(d)
    plan = json.load(open(d + '/plan.json'))
    arts = plan.get('artifacts') or {}
    for f in sorted(glob.glob(d + '/events/*.json')):
        slot, _, task = os.path.basename(f)[:-5].partition('-')
        if slot not in arts or 'control/agent_v8' in arts[slot][0]:
            continue
        try:
            ev = json.load(open(f))
        except Exception as ex:
            print('unreadable', f, ex); continue
        if not isinstance(ev, list):
            continue
        b = [x for x in ev if isinstance(x, dict) and x.get('kind') == 'brief']
        prom = [x for x in ev if isinstance(x, dict) and x.get('kind') in ('promote', 'items_merged', 'qty_fixed', 'price_is_budget')]
        if b:
            out[task].append((run, slot, arts[slot][1][:8], b[0]['brief'], prom))
pickle.dump(dict(out), open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v13-veto/briefs.pkl', 'wb'))
for t in sorted(out):
    readings = collections.Counter(json.dumps([(i.get('name'), i.get('musts')) for i in (b.get('items') or [])]) for _, _, _, b, _ in out[t])
    v12 = [json.dumps([(i.get('name'), i.get('musts')) for i in (b.get('items') or [])]) for r, _, _, b, _ in out[t] if r.startswith('run64')]
    print(t, 'runs', len(out[t]), 'distinct readings', len(readings), '| v12(run64):', v12)
