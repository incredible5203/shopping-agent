"""Q4 blind spot check: among v14-silent (read listing, need) pairs, does a looser spelling test find the value?
squash = lowercase alnum only. Hit if squash(value) is inside squash(field) for any facts-block value or top-level
string field. Prints counts per world and every distinct hit. Usage (in a replay work dir): python3 -I loose_probe.py RACE LPOP.pkl"""
import sys
sys.dont_write_bytecode = True
import collections, pickle, re
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay')
import engine51 as E
E.PATHS['v14'] = '/work/_tensor/oro/private/oro/forks/fork_2/agent.py'
RACE = int(sys.argv[1])
rows = pickle.load(open(sys.argv[2], 'rb'))
EPS = pickle.load(open(f'eps{RACE}.pkl', 'rb'))
V = E.Version('v14')
m = V.m
sq = lambda s: re.sub(r'[^a-z0-9]', '', str(s).lower())
want = collections.defaultdict(set)
fam = {}
for r in rows:
    if not r['strict'] and r['s14']:
        want[r['task']].add((r['line'], r['need']))
        fam[r['task']] = r['family']
BYT = collections.defaultdict(list)
for e in EPS:
    if e['body'] and e['body']['task_id'] in want:
        BYT[e['body']['task_id']].append(e['body'])
cnt = collections.Counter()
hits = []
for t, pairs in sorted(want.items()):
    allcalls = []
    for b in BYT[t]:
        allcalls += E.calls_of(b)
    ep, _ = V.loom(allcalls, 60)
    for b in BYT[t]:
        c = E.calls_of(b)
        E.feed(ep, c, len(c))
    for line, need in pairs:
        prop, _, value = need.partition(':')
        value = m._bare_value(value).strip()
        if re.search(r'\b(at least|at most|under|over|above|below)\b', value):
            cnt[(fam[t], 'bound value (not a text value)')] += 1
            continue
        rec = ep.full.get(line) or {}
        blk = m._fact_block(rec) or {}
        sv = sq(value)
        bh = [(k, str(v)[:50]) for k, v in blk.items() if sv and sv in sq(v)]
        th = [k for k, v in rec.items() if isinstance(v, str) and sv and sv in sq(v)]
        if bh:
            cnt[(fam[t], 'loose hit in facts block')] += 1
            hits.append((t, line, need, 'block', bh))
        elif th:
            cnt[(fam[t], 'loose hit in top-level text only')] += 1
            hits.append((t, line, need, 'text', th))
        else:
            cnt[(fam[t], 'no loose hit')] += 1
print(f'race {RACE}: v14-silent read pairs {sum(len(p) for p in want.values())}')
for k, v in sorted(cnt.items()):
    print('  ', v, k)
for h in hits:
    print('   HIT', h)
