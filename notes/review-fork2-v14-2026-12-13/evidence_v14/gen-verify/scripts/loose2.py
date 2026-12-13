"""Loose spelling probe on v14-silent (read listing, need) pairs: value letters+digits only, searched in the
listing's whole record dump with the same normalisation; also per-word presence. Rebuilds the record per pair
from one order of the task (v14 feed). cwd = work/raceR. Usage: python3 -I loose2.py R"""
import sys
sys.dont_write_bytecode = True
import pickle, re, json, collections
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay')
import engine51 as E
E.PATHS['v14'] = '/work/_tensor/oro/private/oro/forks/fork_2/agent.py'
R = int(sys.argv[1])
rows = [r for r in pickle.load(open(f'../../out/lpop2_{R}.pkl', 'rb')) if not r['strict'] and r['s14']]
EPS = pickle.load(open(f'eps{R}.pkl', 'rb'))
V = E.Version('v14'); m = V.m
by_task = collections.defaultdict(list)
for r in rows: by_task[r['task']].append(r)
norm = lambda s: re.sub('[^a-z0-9]', '', str(s).lower())
hits = []
for t, rs in by_task.items():
    need_ids = {r['listing'] for r in rs}
    recs = {}
    for e in EPS:
        b = e['body']
        if not b or b['task_id'] != t: continue
        calls = E.calls_of(b)
        ep, _ = V.loom(calls, 60); E.feed(ep, calls, len(calls))
        for i in need_ids - set(recs):
            if i in ep.full: recs[i] = ep.full[i]
        if need_ids <= set(recs): break
    for r in rs:
        rec = recs.get(r['listing'])
        if rec is None: continue
        value = m._bare_value(r['need'].split(':', 1)[1]).strip()
        if re.search(r'\b(?:at least|at most|under|over|above|below|up to|no more than|no less than|between)\b|&\s*above', value, re.I): continue
        dump = norm(json.dumps(rec))
        if norm(value) and norm(value) in dump:
            blk = m._fact_block(rec) or {}
            where = [k for k, v in list(rec.items()) + list(blk.items()) if isinstance(v, (str, int, float)) and norm(value) in norm(v)]
            hits.append((t, r['listing'], r['need'], where[:4]))
print('race', R, 'v14-silent non-bound pairs probed', sum(1 for r in rows if not re.search(r'\b(?:at least|at most|under|over|above|below|up to|no more than|no less than|between)\b|&\s*above', r['need'].split(':',1)[1], re.I)), 'loose hits', len(hits))
for h in hits: print('   ', h)
