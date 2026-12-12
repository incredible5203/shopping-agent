import sys, pickle, collections
sys.dont_write_bytecode = True
EV = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-veto/'
for R in (49, 50, 51):
    rows = pickle.load(open(f'slim{R}.pkl', 'rb'))
    pass_order = collections.Counter(); pass_decl = collections.Counter(); n_runs = collections.Counter()
    for r in rows:
        b = r['b']
        if not b: continue
        n_runs[b['task_id']] += 1
        if b['passed'] and b['term'] == 'placed_order': pass_order[b['task_id']] += 1
        if b['passed'] and b['term'] == 'declined': pass_decl[b['task_id']] += 1
    ex = pickle.load(open(EV + f'field_own{R}.pkl', 'rb'))
    c = collections.Counter()
    for passed, lab, lab20, info in ex:
        t = info[0]
        if passed: continue
        kind = ('task has passing order' if pass_order[t] else 'task has passing decline' if pass_decl[t] else 'nobody passed task')
        c[(lab, kind)] += 1
    print('race', R)
    for k, v in sorted(c.items()): print('   FAILED-RUN FIRING', k, v)
    c2 = collections.Counter()
    for passed, lab, lab20, info in ex:
        t = info[0]
        if passed: continue
        kind = ('task has passing order' if pass_order[t] else 'task has passing decline' if pass_decl[t] else 'nobody passed task')
        c2[(lab20, kind)] += 1
    for k, v in sorted(c2.items()): print('   FAILED-RUN FIRING (20 left)', k, v)
