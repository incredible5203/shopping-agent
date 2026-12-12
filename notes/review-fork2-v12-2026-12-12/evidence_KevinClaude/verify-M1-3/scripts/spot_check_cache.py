"""Spot-check the review's cached runs against the raw harvest (independent raw read)."""
import gzip, json, glob, pickle, random, sys
RAWS = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
        51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
CACHE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/m1-review/cache'
rng = random.Random(7)
for race, raw in RAWS.items():
    runs = pickle.load(open(f'{CACHE}/runs{race}.pkl', 'rb'))
    nfb = len(glob.glob(raw + '/feedback/*/*.json.gz'))
    bad = 0
    sample = rng.sample(runs, 60)
    for r in sample:
        p = glob.glob(f"{raw}/feedback/{r['eid'][:2]}/{r['eid']}.json.gz")[0]
        b = json.load(gzip.open(p))['body']
        replies = [str(s['shopper_message']) for s in b['interaction'] if s.get('shopper_message')]
        msgs = [str(s.get('message')) for s in b['interaction'] if s.get('shopper_message')]
        ok = (b['task_id'] == r['task'] and bool(b.get('passed')) == r['passed']
              and replies == [rep for _, rep in r['pairs']]
              and all(m.strip() in cm or cm.strip() in m for m, (cm, _) in zip(msgs, r['pairs'])))
        bad += not ok
    print(race, 'cached runs', len(runs), 'feedback files', nfb, 'sampled', len(sample), 'mismatches', bad)
