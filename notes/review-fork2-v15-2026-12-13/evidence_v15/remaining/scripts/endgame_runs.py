"""Dump the last steps of the four race-52 train runs that ended at the step cap with no order, and sasu_v8's runs of the same tasks."""
import json, gzip, glob, sys, os
RAW = '/work/_tensor/oro/harvest/race52-2026-12-13/raw2'
RACE = glob.glob(RAW + '/race/*')[0]
AG = {'train': '06b1d546-b2a6-7e6d-8000-5092ead76fef', 'sasu': '06b18422-cab0-7988-8000-c61201e76116'}
TASKS = ['t-2a1f5b1683', 't-427b025a79', 't-88b1a1a9da']
def items(agent):
    p = json.load(gzip.open(f'{RACE}/{agent}/problems.json.gz'))
    b = p.get('body', p)
    for g in b['generated_results']:
        for it in g['items']['items']:
            yield it
def fb(eid):
    f = f'{RAW}/feedback/{eid[:2]}/{eid}.json.gz'
    if not os.path.exists(f):
        return None
    d = json.load(gzip.open(f))
    return d.get('body', d)
def short(x, n=300):
    s = json.dumps(x, ensure_ascii=False) if not isinstance(x, str) else x
    return s if len(s) <= n else s[:n] + '...'
for name, agent in AG.items():
    for it in items(agent):
        if it['item_id'] not in TASKS:
            continue
        b = fb(it['episode_result_id'])
        print('=' * 100)
        print(name, it['item_id'], it['validator_hotkey'][:6], it['verdict_status'], it.get('family'))
        if b is None:
            print('  no feedback'); continue
        steps = b.get('interaction') or []
        print('  keys', sorted(b.keys())[:20], 'nsteps', len(steps))
        for k in ('termination', 'termination_reason', 'outcome', 'final_order', 'result'):
            if k in b: print('  ', k, short(b[k], 400))
        n = len(steps)
        for i, s in enumerate(steps):
            if i < n - 14 and name == 'sasu':
                continue
            if i < n - 18:
                continue
            calls = s.get('calls') or []
            msg = s.get('shopper_message')
            for c in calls:
                print(f'  [{i+1}] {c.get("tool_name")} {short(c.get("args"), 220)}')
                print(f'       -> {short(c.get("observation"), 420)}')
            if msg:
                print(f'  [{i+1}] shopper: {short(msg, 300)}')
            other = {k: v for k, v in s.items() if k not in ('calls', 'shopper_message')}
            if other:
                print(f'  [{i+1}] other {short(other, 300)}')
