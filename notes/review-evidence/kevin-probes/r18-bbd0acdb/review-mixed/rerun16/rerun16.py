import os, subprocess, sys, json, concurrent.futures as cf
R16 = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-mixed'
AN = '/work/_tensor/oro/private/oro/notes/review-evidence/anthony-probes/r15-62b7640/mixed'
OUT = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-mixed/rerun16'
env = dict(os.environ, PYTHONPATH='/tmp/oro-private-test-deps', PYTHONDONTWRITEBYTECODE='1')
jobs = []
F = R16 + '/fresh'
for f in ('f_another', 'f_conflict_read', 'f_conflict_sweep', 'f_followup'):
    for a in ('x0:new', 'x1:new'):
        jobs.append((F, f + '.py', [a], 'fresh/%s.%s' % (f, a.replace(':', '_'))))
for e in ('x0', 'x1'):
    for q in ('1', '2', 'None'):
        jobs.append((F, 'f_nopref.py', [e, q], 'fresh/f_nopref.%s_q%s' % (e, q)))
for e in ('X0', 'X1'):
    jobs.append((F, 'f_scalar.py', [e, 'new'], 'fresh/f_scalar.%s_new' % e))
jobs.append((F, 'f_conflict_cause.py', [], 'fresh/f_conflict_cause'))
for f in sorted(os.listdir(AN)):
    if f.startswith('p0') and f.endswith('.py'):
        jobs.append((AN, f, [], 'anthony/' + f[:-3]))
def run(job):
    d, f, args, stem = job
    o = os.path.join(OUT, stem); os.makedirs(os.path.dirname(o), exist_ok=True)
    try:
        p = subprocess.run([sys.executable, f, *args], cwd=d, env=env, capture_output=True, text=True, timeout=2400)
        code, out, err = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        code, out, err = 'timeout', '', ''
    open(o + '.out', 'w').write(out); open(o + '.err', 'w').write(err)
    return stem, code
with cf.ThreadPoolExecutor(6) as ex: res = list(ex.map(run, jobs))
json.dump(res, open(OUT + '/codes.json', 'w'), indent=1)
print(res)
