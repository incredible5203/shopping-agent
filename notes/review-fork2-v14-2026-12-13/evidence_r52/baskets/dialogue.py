"""Print the dialogue (message, reply class, reply) of train / sasu_v8 / Curlew2 runs on the given tasks.
Usage: python3 -I -B dialogue.py runs52.pkl TASK [TASK ...]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C, hear as H
D, runs, by, tasks = C.load(sys.argv[1])
held, _ = H.attach(runs, by, tasks, D['cat'])
for t in sys.argv[2:]:
    print('=====', t, tasks[t]['family'][:6], 'shape', tasks[t]['shape'], 'held', sorted(held[t]))
    for r in sorted(by[t], key=lambda r: (r['agent'] != 'train', r['agent'] != 'sasu_v8', r['agent'])):
        if r['agent'] not in ('train', 'sasu_v8', 'Curlew2'):
            continue
        print(f"-- {r['agent']} {r['validator'][:6]} {'PASS' if r['passed'] else 'fail'} {r['category']} steps {r['steps']}")
        for s, m, rep, k, p in r['replies']:
            print(f"   [{s}] Q: {m[:150]}")
            print(f"        A({k}{'' if not p else ':' + ','.join(sorted(p))}): {rep[:150]}")
