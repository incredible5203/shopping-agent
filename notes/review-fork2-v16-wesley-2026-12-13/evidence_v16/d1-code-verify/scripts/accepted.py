# For given race-52 tasks: which listing(s) did passing runs (any agent) end with, and were the E-3 in-and-out listings among them?
# Uses g1_race_measures.load (read-only) for cart states.
import sys
sys.dont_write_bytecode = True
import importlib.util, collections
spec = importlib.util.spec_from_file_location('g1m', '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools/g1_race_measures.py')
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
runs = g.load(sys.argv[1])
probe = {'t-268da0f9b4': 'p-e6382f3ba425', 't-a8d7a4b1c6': 'p-0153efb55614', 't-f946f4e6b3': 'p-3f5e299f4fef', 't-2a1f5b1683': 'p-0bc26d081d24', 't-d2d6d53579': 'p-0bc26d081d24'}
for t, inout in probe.items():
    rs = [r for r in runs if r['task'] == t]
    passed = collections.Counter(); failed = collections.Counter()
    for r in rs:
        last = None
        for si, ci, s in r['carts']:
            if not r['ends'] or (si, ci) < r['ends'][-1][:2]: last = s
        key = tuple(sorted(i for i, q in (last or ())))
        (passed if r['passed'] else failed)[key] += 1
    print(t, 'runs', len(rs), 'passed', sum(passed.values()), '| in-and-out listing', inout, 'in passed final carts:', sum(v for k, v in passed.items() if inout in k))
    print('   passed final carts', passed.most_common(4)); print('   failed final carts', failed.most_common(4))
