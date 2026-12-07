import json, subprocess, sys, os, itertools, concurrent.futures as cf
HERE = os.path.dirname(os.path.abspath(__file__))
env = dict(os.environ, PYTHONPATH='/tmp/oro-private-test-deps', PYTHONDONTWRITEBYTECODE='1')
cfgs = []
for agent in ('x0', 'x0prev', 'x0sub', 'x1', 'x1prev'):
    for task in ('t-4c419a2ae3', 't-9bcd8e8a37', 't-0040fbe66b'):
        for du in (False, True):
            for vocab in ('trolley', 'cart'):
                cfgs.append(dict(agent=agent, task=task, enc='cents', declared=du, vocab=vocab))
        for enc in ('usd', 'nounit'):
            cfgs.append(dict(agent=agent, task=task, enc=enc, declared=False, vocab='cart'))
            cfgs.append(dict(agent=agent, task=task, enc=enc, declared=True, vocab='cart'))
        cfgs.append(dict(agent=agent, task=task, enc='cents', declared=True, vocab='cart', optional_q=True))
        cfgs.append(dict(agent=agent, task=task, enc='cents', declared=True, vocab='cart', optional_q=True, nopref='No preference.'))
def go(c):
    p = subprocess.run([sys.executable, 'one.py', json.dumps(c)], cwd=HERE, env=env, capture_output=True, text=True, timeout=1200)
    line = (p.stdout.strip().splitlines() or [''])[-1]
    try: return json.loads(line)
    except Exception: return dict(c, error=(p.stderr[-800:] or p.stdout[-400:]))
with cf.ThreadPoolExecutor(6) as ex: res = list(ex.map(go, cfgs))
with open(os.path.join(HERE, 'matrix.jsonl'), 'w') as f:
    for r in res: f.write(json.dumps(r) + '\n')
print(len(res), 'runs;', sum('error' in r for r in res), 'errors')
