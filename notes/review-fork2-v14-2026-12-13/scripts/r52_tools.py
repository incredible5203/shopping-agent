"""Race 52 (raw2, partial): tool names in harvested feedback not in engine51.ROLE (the E2 replay's fixed map),
and how many placed orders final_buy would find. Read-only."""
import sys, glob, gzip, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay')
import engine51 as E
fam = collections.defaultdict(collections.Counter); placed = collections.Counter(); found = collections.Counter(); n = 0
for p in glob.glob('/work/_tensor/oro/harvest/race52-2026-12-13/raw2/feedback/*/*.json.gz'):
    try:
        b = json.load(gzip.open(p))['body']
    except Exception:
        continue
    n += 1
    calls = E.calls_of(b)
    for c in calls:
        fam[b['family']][c['tool']] += 1
    if b['termination_code'] == 'placed_order':
        placed[b['family']] += 1
        found[b['family']] += E.final_buy(calls) is not None
print('feedback bodies read', n)
for f, c in fam.items():
    unk = {t: k for t, k in c.items() if t not in E.ROLE}
    print(f, 'placed', placed[f], 'final_buy found', found[f], '| unknown tools', unk)
