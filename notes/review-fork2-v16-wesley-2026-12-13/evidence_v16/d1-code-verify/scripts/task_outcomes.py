# Per-run outcome of train and sasu_v8 on given race tasks (read-only).
import sys
sys.dont_write_bytecode = True
import importlib.util
spec = importlib.util.spec_from_file_location('g1m', '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools/g1_race_measures.py')
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
runs = g.load(sys.argv[1]); tasks = sys.argv[2].split(',')
for t in tasks:
    for r in runs:
        if r['task'] == t and r['agent'] in ('train', 'sasu_v8'):
            print(t, r['agent'], r['validator'], 'passed', r['passed'], r['category'], r['term'], 'steps', r['steps'], '| ends', r['ends'][:2])
