import pickle, collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-1')
from lanes import *
for name in ('r50', 'r51'):
    runs = pickle.load(open(f'{D}/{name}.pkl', 'rb'))
    sh = shapes(runs)
    print(name, 'tasks', len({r['task'] for r in runs}), 'shape known', len(sh), collections.Counter(sh.values()))
    for ag in ('sasu_v8', 'train'):
        for v in sorted({r['validator'] for r in runs if r['agent'] == ag}):
            rs = [r for r in runs if r['agent'] == ag and r['validator'] == v]
            nq = sum(len(run_questions(r)) for r in rs)
            print('   %-8s %s passed %2d/%d  template questions %d  terms %s' % (ag, v[:8], sum(r['passed'] for r in rs), len(rs), nq,
                  dict(collections.Counter(r['term'] for r in rs).most_common(4))))
    pickle.dump(sh, open(f'{D}/{name}_shape.pkl', 'wb'))
