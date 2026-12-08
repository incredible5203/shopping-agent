import os, subprocess, sys, json, concurrent.futures as cf
P = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-mixed'
OUT = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-mixed/r17rerun'
env = dict(os.environ, PYTHONPATH='/tmp/oro-private-test-deps', PYTHONDONTWRITEBYTECODE='1')
F = P + '/fresh17'
jobs = []
for e in ('x0', 'x1'):
    for q in ('2', 'None'):
        jobs.append((F, 'f_nopref17.py', [e, q], f'f_nopref17.{e}_{q}'))
jobs.append((F, 'f_nopref17_sweep.py', [], 'f_nopref17_sweep'))
for f in ('f_conflict17c', 'f_conflict17b', 'f_conflict17', 'f_followup17'):
    for e in ('x0', 'x1'):
        jobs.append((F, f + '.py', [e + ':new'], f'{f}.{e}_new'))
for e in ('x0', 'x1'):
    jobs.append((F, 'f_search_sweep17.py', [e + ':new'], f'f_search_sweep17.{e}_new'))
    jobs.append((F, 'f_search_sweep17.py', [e + ':new', '--noevent'], f'f_search_sweep17.{e}_new_noevent'))
jobs.append((F, 'f_compare_sweep17.py', ['x0:new'], 'f_compare_sweep17.x0_new'))
jobs.append((P + '/appr', 'p_appr17.py', ['X0', 'new'], 'p_appr17.X0_new'))
jobs.append((P + '/appr', 'p_appr17.py', ['X1', 'new'], 'p_appr17.X1_new'))
for e in ('x0', 'x1'):
    for r in 'ABCD':
        jobs.append((P + '/team', 'run_team.py', [e, r], f'team_{e}_{r}'))
    jobs.append((P + '/team', 'run_vocab.py', [e], f'vocab_{e}'))
def run(job):
    d, f, args, stem = job
    o = os.path.join(OUT, stem)
    try:
        p = subprocess.run([sys.executable, f, *args], cwd=d, env=env, capture_output=True, text=True, timeout=7200)
        code, out, err = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        code, out, err = 'timeout', '', ''
    open(o + '.out', 'w').write(out); open(o + '.err', 'w').write(err)
    return stem, code
with cf.ThreadPoolExecutor(8) as ex: res = list(ex.map(run, jobs))
json.dump(res, open(OUT + '/codes.json', 'w'), indent=1)
print(res)
