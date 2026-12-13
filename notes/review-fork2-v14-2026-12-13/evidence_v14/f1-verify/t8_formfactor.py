"""The race-50 'form factor: 2.5' flips: show each record's category, title and the matched fact, the task's needs,
and _near_holds('2.5', value) on the matched values plus the path that matches (joined substring)."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay')
import glob, gzip, json, pickle, collections
import engine51 as E
E.PATHS.update({'v13': '/work/_tensor/oro/private/oro/forks/fork_2/agent_v13.py', 'v14': '/work/_tensor/oro/private/oro/forks/fork_2/agent.py'})
TID = 't-68a35115f7'
HARV = '/work/_tensor/oro/harvest/race50-2026-12-11'
_, P, _ = pickle.load(open('/tmp/claude-1001/s/316611170844/scratchpad/v14wf/ev/work/race50/parsed50.pkl', 'rb'))
runs = []
for f in glob.glob(HARV + '/raw/feedback/**/*.json.gz', recursive=True):
    b = json.load(gzip.open(f)).get('body') or {}
    if b.get('task_id') == TID and b.get('interaction'):
        runs.append(b)
heard = collections.Counter()
items = collections.Counter()
orders = collections.Counter()
for b in runs:
    calls = E.calls_of(b)
    for c in calls:
        x = P.get((TID, c['reply'])) if c['reply'] else None
        if x and not x.get('ref'):
            heard[f"{x['prop']}: {x['value']}"] += 1
            items[str(x.get('item'))] += 1
    k = E.final_buy(calls) if b.get('termination_code') == 'placed_order' else None
    orders[(b.get('passed'), json.dumps(sorted(E.cart_at(calls, k).items())) if k is not None else b.get('termination_code'))] += 1
print('runs', len(runs), 'heard needs', dict(heard), 'parsed items', dict(items))
print('orders', orders.most_common(6))
print('query sample:', runs[0].get('query', '')[:400] if isinstance(runs[0].get('query'), str) else str(runs[0].get('query'))[:400])
out = {}
for v in ('v13', 'v14'):
    V = E.Version(v)
    allc = [c for b in runs for c in E.calls_of(b)]
    ep, _ = V.loom(allc, 60)
    for b in runs:
        E.feed(ep, E.calls_of(b), len(E.calls_of(b)))
    ep.items = [V.m.Item('item', 'item', 1, ['form factor: 2.5'])]
    out[v] = (V.m, ep)
m, ep = out['v14']
for p in ('p-a4cc878fb0c7', 'p-54031308fc60', 'p-4663e5ccbe1e', 'p-66970e780b09'):
    r = ep.full.get(p) or {}
    blk = m._fact_block(r) or {}
    hit = {k: v for k, v in blk.items() if m._near_holds('2.5', str(v))}
    print(p, '| section', E.section_of(ep, p), '| title', str(r.get('title') or r.get('heading') or r.get('name'))[:90])
    print('    hit facts', hit, '| keys', sorted(blk)[:14])
    print('    silent_on v13', out['v13'][1].silent_on(p, 'form factor: 2.5'), 'v14', ep.silent_on(p, 'form factor: 2.5'), '| strict held', ep.need_holds(p, 'form factor: 2.5', True))
print('_near_words("2.5") =', m._near_words('2.5'), m._near_words('2.5', False))
for s in ('256-bit aes', '25°C to 70°C (13°F to 158°F)', '12.5', '256gb ssd', '2.5 inch', '3.5"'):
    print(f'  _near_holds("2.5", {s!r}) = {m._near_holds("2.5", s)}; joined words = {"".join(m._near_words(s))!r}')
