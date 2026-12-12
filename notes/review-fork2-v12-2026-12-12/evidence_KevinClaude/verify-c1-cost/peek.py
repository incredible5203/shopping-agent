import json, gzip, sys, glob
raw = sys.argv[1]
sel = json.load(open(raw + '/race-selection.json'))['agents']
a = [x for x in sel if x['agent_name'] == sys.argv[2]][0]
print({k: a[k] for k in a if k != 'x'})
doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
g = doc['body']['generated_results'][0]
print('group keys', sorted(g.keys()))
it = g['items']['items'][int(sys.argv[3])]
print('item keys', it)
eid = it['episode_result_id']
p = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")[0]
fb = json.load(gzip.open(p))
b = fb['body']
print('body keys', sorted(b.keys()))
for k in sorted(b.keys()):
    if k != 'interaction':
        print(' ', k, '=', json.dumps(b[k])[:300])
inter = b['interaction']
print('steps', len(inter))
for s in inter[:60]:
    calls = s.get('calls') or []
    for c in calls:
        print('  CALL', c.get('tool_name'), json.dumps(c.get('args'))[:200], '| OBS', json.dumps(c.get('observation'))[:200])
    if s.get('shopper_message'):
        print('  SHOPPER:', s['shopper_message'][:200])
    other = {k: v for k, v in s.items() if k not in ('calls', 'shopper_message')}
    if other: print('  other step keys', json.dumps(other)[:200])
