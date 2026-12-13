"""P6 check: failure categories, process_requirement_missed on passable tasks, and with every held-back property heard."""
import pickle, collections, sys
sys.dont_write_bytecode = True
M, attrs, klist = pickle.load(open('out/r52_model.pkl', 'rb'))
by_task = collections.defaultdict(list)
for m in M: by_task[m['task']].append(m)
def heard(m): return {x['prop'] for x in m['msgs'] if x['cls'] == 'requirement'}
held = {t: {p for p, n in collections.Counter(p for m in g for p in heard(m)).items() if n >= 2} for t, g in by_task.items()}
passable = {t: any(m['passed'] for m in g) for t, g in by_task.items()}
for v in ('all', '5FRa6j'):
    for a in ('train', 'sasu_v8'):
        sel = [m for m in M if m['agent'] == a and (v == 'all' or m['validator'] == v)]
        cat = collections.Counter(m['cat'] for m in sel if not m['passed'])
        prm = [m for m in sel if m['cat'] == 'process_requirement_missed']
        prm_p = [m for m in prm if passable[m['task']]]
        prm_ph = [m for m in prm_p if held[m['task']] <= heard(m)]
        dec = sum(m['term'] == 'declined' and not m['passed'] for m in sel if m['cat'] == 'request_not_met')
        print(f'{v:6s} {a:8s} cats {dict(cat.most_common())}  PRM {len(prm)} passable {len(prm_p)} passable&heard-all {len(prm_ph)}  request_not_met declines {dec}')
# shared paired: train PRM & sasu passed vs reverse
R = {(m['agent'], m['validator'], m['task']): m for m in M}
a = b = 0
for t in by_task:
    x = R[('train', '5FRa6j', t)]; y = R[('sasu_v8', '5FRa6j', t)]
    if x['cat'] == 'process_requirement_missed' and y['passed']: a += 1
    if y['cat'] == 'process_requirement_missed' and x['passed']: b += 1
print('shared pairs: train PRM & sasu passed', a, '; sasu PRM & train passed', b)
