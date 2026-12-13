"""Replica labels of each recorded pick_swap's old and new line, and v16's (run74/75) outcome on the same tasks."""
import sys, json, glob, os
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r20_replica_world as RW
st = RW.Store.get()
def label(task, ident):
    for k, v in st.tasks[task]['labels']['orders'].items():
        lines = json.loads(k)
        if len(lines) == 1 and lines[0][0] == ident:
            return v.get('category')
    return 'unlabelled'
swaps = [('run66', 't-b47de9595e', 'p-a6eb681ac7a5', 'p-10dea96f8a77'), ('run67', 't-a7cb907965b6?', 'p-a7cb907965b6', 'p-4a7c90241773'),
         ('run68', 't-b47de9595e', 'p-a6eb681ac7a5', 'p-10dea96f8a77'), ('run69', 't-32cbbe307e', 'p-b015bb8aa16a', 'p-f1dd99609db5'),
         ('run72', 't-32cbbe307e', 'p-b015bb8aa16a', 'p-f1dd99609db5'), ('run72', 't-a38af7fbd2', 'p-8eab40391457', 'p-150ab7d1f288'),
         ('run73', 't-b47de9595e', 'p-a6eb681ac7a5', 'p-10dea96f8a77')]
# basket 4's fourth task: find which task owns p-a7cb907965b6
for t in ['t-56b3551396', 't-58da11237f', 't-6d9462687c'] + [t for t in st.tasks if t.startswith('t-')]:
    pass
owner = [t for t in st.tasks if any(json.loads(k)[0][0] == 'p-a7cb907965b6' for k in st.tasks[t]['labels']['orders'] if len(json.loads(k)) == 1)]
print('tasks labelling p-a7cb907965b6:', owner)
for run, task, old, new in swaps:
    t = owner[0] if task.endswith('?') and owner else task
    print(run, t, 'old', old, label(t, old), '-> new', new, label(t, new), '| pick', st.tasks[t].get('pick') or (st.tasks[t].get('brief') or {}).get('pick'))
for r in ('run74', 'run75'):
    d = glob.glob(f'/work/_tensor/oro/private/oro/forks/fork_2/eval/{r}-*')[0]
    for line in open(d + '/episodes.jsonl'):
        row = json.loads(line)
        if any(x in row['task'] for x in ['t-b47de9595e', 't-32cbbe307e', 't-a38af7fbd2', 't-56b3551396']):
            orders = [l['id'] for o in row.get('orders') or [] for l in o.get('lines') or []]
            v = row.get('verdict') or {}
            print(r, row['task'][:60], 'orders', orders, 'verdict', v.get('category') or [p.get('category') for dd in v.get('details', []) for p in dd.get('parts', [])])
