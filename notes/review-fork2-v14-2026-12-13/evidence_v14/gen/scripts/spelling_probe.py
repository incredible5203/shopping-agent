"""Q4 blind spot 'value spelled differently': among v14-silent (listing, need) pairs, the block keys that share a word
with the property and their values, so a reader can tell a conflicting value from a re-spelling of the same value.
Re-reads the agent state per task as listing_pop.py. Usage (in a replay work dir): python3 -I spelling_probe.py RACE LPOP.pkl"""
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
def words(s):
    return {w[:5] for w in re.findall(r'[a-z0-9]+', re.sub(r'([a-z])([A-Z])', r'\1 \2', str(s)).lower()) if len(w) >= 3}
want = collections.defaultdict(set)
for r in rows:
    if not r['strict'] and r['s14']:
        want[r['task']].add((r['line'], r['need']))
BYT = collections.defaultdict(list)
for e in EPS:
    if e['body'] and e['body']['task_id'] in want:
        BYT[e['body']['task_id']].append(e['body'])
agg = collections.Counter()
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
        blk = m._fact_block(ep.full.get(line) or {}) or {}
        syn = tuple(sorted((k, str(v)[:40]) for k, v in blk.items() if words(k) & words(prop)))
        agg[(t, need.strip(), syn)] += 1
n_syn = sum(v for k, v in agg.items() if k[2])
print(f'race {RACE}: v14-silent pairs {sum(agg.values())}, with a block key sharing a word with the property {n_syn}')
for k, v in sorted(agg.items()):
    if k[2]:
        print('  ', v, k)
