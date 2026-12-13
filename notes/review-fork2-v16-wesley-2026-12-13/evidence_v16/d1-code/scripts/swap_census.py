"""Every recorded pick_swap (eval/run*/events), labelled with the replica labels of its old and new line for the task
that labels the old line, and whether the final order kept the new line, reverted to the old one, or neither."""
import glob, json, os, sys, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r20_replica_world as RW
st = RW.Store.get()
def lab(task, ident):
    for k, v in st.tasks[task]['labels']['orders'].items():
        lines = json.loads(k)
        if len(lines) == 1 and lines[0][0] == ident:
            return v.get('category')
    return 'unlabelled'
E = '/work/_tensor/oro/private/oro/forks/fork_2/eval'
tab = collections.Counter(); rows = []
for d in sorted(glob.glob(E + '/run*'), key=lambda p: int(os.path.basename(p).split('-')[0][3:])):
    run = os.path.basename(d).split('-')[0]
    if not os.path.exists(d + '/episodes.jsonl'): continue
    res = {(r.get('slot'), r['task']): r for r in map(json.loads, open(d + '/episodes.jsonl'))}
    for f in glob.glob(d + '/events/*.json'):
        slot, task = os.path.basename(f)[:-5].split('-', 1)
        ev = json.load(open(f))
        for e in ev if isinstance(ev, list) else []:
            if isinstance(e, dict) and e.get('kind') == 'pick_swap' and e.get('moved'):
                parts = task.split('+')
                owner = next((t for t in parts if t in st.tasks and lab(t, e['line']) != 'unlabelled'), parts[0])
                old, new = lab(owner, e['line']), lab(owner, e['best'])
                kind = 'rescue' if old != 'correct' and new == 'correct' else 'neutral' if old == new == 'correct' else 'harmful' if old == 'correct' and new != 'correct' else f'{old}->{new}'
                r = res.get((slot, task)) or {}
                ordered = [x['id'] for o in r.get('orders') or [] for x in o.get('lines') or []]
                fate = 'reverted' if e['line'] in ordered and e['best'] not in ordered else 'kept' if e['best'] in ordered else 'neither'
                tab[(kind, fate)] += 1
                rows.append((run, owner, e['line'], e['best'], old, new, kind, fate, 'basket' if len(parts) > 1 else 'single'))
for r in rows: print(*r)
print('by label kind and fate:')
for k, v in sorted(tab.items()): print('  ', k, v)
print('total', sum(tab.values()), '| reverted', sum(v for (k, f), v in tab.items() if f == 'reverted'))
print('distinct tasks:', collections.Counter(r[1] for r in rows))
