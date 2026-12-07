import subprocess, sys, os, concurrent.futures as cf
env = dict(os.environ, PYTHONPATH='/tmp/oro-private-test-deps', PYTHONDONTWRITEBYTECODE='1')
jobs = [(e, r) for r in 'ABCD' for e in ('x0', 'x1')] + [(e, r) for r in 'ABC' for e in ('x0prev', 'x1prev')] + [('x0sub', r) for r in 'AB'] + [('x0', 'E'), ('x1', 'E'), ('x0', 'H'), ('x1', 'H')]
def go(j):
    e, r = j
    with open('%s_%s.jsonl' % (e, r), 'w') as out, open('%s_%s.err' % (e, r), 'w') as err:
        p = subprocess.run([sys.executable, 'run_team.py', e, r], stdout=out, stderr=err, env=env, timeout=10800)
    return j, p.returncode
with cf.ThreadPoolExecutor(7) as ex:
    for res in ex.map(go, jobs): print(res, flush=True)
