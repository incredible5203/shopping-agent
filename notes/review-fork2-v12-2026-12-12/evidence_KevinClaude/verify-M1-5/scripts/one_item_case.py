import pickle, collections, sys
CACHE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/m1-review/cache'
race, task = int(sys.argv[1]), sys.argv[2]
runs, tasks = pickle.load(open(f'{CACHE}/asks{race}.pkl', 'rb'))
print('held', tasks[task]['held'], 'shape', tasks[task]['shape'])
g = [r for r in runs if r['task'] == task]
c = collections.Counter((r['passed'], tuple(sorted(r['heard']))) for r in g)
print(dict(c))
shown = 0
for r in g:
    if r['passed'] and not (tasks[task]['held'] <= r['heard']) and shown < 2:
        shown += 1
        print('--- PASS missing', r['agent'])
        for (m, rep), rc in zip(r['pairs'], r['rc']):
            print('   Q:', m[:200]); print('   A:', rep[:200], rc)
shown = 0
for r in g:
    if tasks[task]['held'] <= r['heard'] and shown < 2:
        shown += 1
        print('--- heard', r['agent'], r['passed'])
        for (m, rep), rc in zip(r['pairs'], r['rc']):
            print('   Q:', m[:200]); print('   A:', rep[:200], rc)
