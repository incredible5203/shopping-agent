import random, runpy, sys
S = runpy.run_path('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-4/scripts/sim_g2.py', run_name='lib')
lib = S['lib']
for path in sys.argv[1:]:
    m, client = lib['load'](path)
    for shopper in ('plan_pacing', 'plan_one', 'overpace'):
        task = S['make_task'](random.Random('task|0.4|3|1'), 3, 0.4)
        shelves, points, decoys = task
        # instrument: capture sent texts by wrapping run_case internals
        rng = random.Random('x')
        res = S['run_case'](m, client, shelves, points, decoys, 3, shopper, rng)
        print(path.split('/')[-1], shopper, 'points', {k: sorted(v) for k, v in points.items()}, res)
