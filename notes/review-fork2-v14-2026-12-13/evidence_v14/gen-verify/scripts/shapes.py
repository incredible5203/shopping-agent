"""Per world: (a) do search-role rows carry a fact block once passed through the agent's own unspelled/records_in?
(b) for carted lines at the final checkout: in full? fact block present? block's source key; raw text form?
cwd = work/raceR. Usage: python3 -I shapes.py R"""
import sys
sys.dont_write_bytecode = True
import collections, pickle, re, json
from multiprocessing import Pool
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay')
import engine51 as E
E.PATHS['v14'] = '/work/_tensor/oro/private/oro/forks/fork_2/agent.py'
R = int(sys.argv[1])
EPS = pickle.load(open(f'eps{R}.pkl', 'rb'))
V = None
def init():
    global V
    V = E.Version('v14')
def work(e):
    b = e['body']; m = V.m
    calls = E.calls_of(b); k = E.final_buy(calls)
    if k is None: return None
    cart = E.cart_at(calls, k)
    ep, _ = V.loom(calls, 60)
    E.feed(ep, calls, k)
    srows = collections.Counter()
    for c in calls[:k]:
        if c['role'] == 'search' and c['obs'] is not None:
            try:
                recs = ep.records_in(ep.unspelled(c['tool'], c['obs']))
            except Exception:
                recs = []
            for ident, rec in recs:
                srows['rows'] += 1
                if m._fact_block(rec) is not None: srows['rows with block'] += 1
                if any(isinstance(v, str) and re.search(r'(?:^|\b)(?:facts|features_map)\s*:', v) for v in rec.values()): srows['rows with facts text'] += 1
    lines = {}
    for line in cart:
        rec = ep.full.get(line)
        blk = m._fact_block(rec or {})
        src = None
        if blk:
            src = next((kk for kk, v in rec.items() if isinstance(v, dict) and {a: c for a, c in v.items() if isinstance(c, (str, int, float)) and not isinstance(c, bool)} == blk), None)
        lines[line] = (rec is not None, blk is not None, src)
    return b['family'], srows, lines
if __name__ == '__main__':
    todo = [e for e in EPS if e['body'] and e['body']['termination_code'] == 'placed_order']
    srch = collections.defaultdict(collections.Counter)
    lines = collections.defaultdict(dict)
    with Pool(15, initializer=init) as pool:
        for r in pool.imap_unordered(work, todo, chunksize=4):
            if not r: continue
            f, s, ls = r
            srch[f].update(s)
            for line, v in ls.items():
                old = lines[f].get(line)
                # a line counts as read with a block if any order saw it so
                lines[f][line] = v if old is None else (old[0] or v[0], old[1] or v[1], old[2] or v[2])
    for f in sorted(lines):
        ls = lines[f]
        print(R, f, 'search rows', dict(srch[f]), '| distinct carted lines', len(ls), 'read', sum(v[0] for v in ls.values()),
              'with block', sum(v[1] for v in ls.values()), 'block keys', dict(collections.Counter(v[2] for v in ls.values() if v[1])),
              'unread', sum(not v[0] for v in ls.values()))
