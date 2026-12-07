import json
exec(open('explore1.py').read().split("c = json.load")[0])
for o in (7,10,15,18,26,29,34,37):
    x = eps['current'][o]
    print(o, [(s[0], s[2][:12]) for s in x['env_sequence'] if s[0]=='trolley_contents'], x['inference_counts'])
# results.json check
R = json.load(open('/work/_tensor/oro/private/oro/notes/six-candidate-r17-assessment/single/results.json'))['results']
bad = 0
for o, r in enumerate(R):
    e = eps['control'][o]
    ok = (r['world_steps'] == e['env_steps'] and r['inference_calls'] == e['inference_calls'] and r['orders'] == e['world']['orders'] and r['declines'] == e['world']['declines'])
    if not ok: bad += 1; print('MISMATCH', o, r['world_steps'], e['env_steps'], r['inference_calls'], e['inference_calls'])
print('results.json vs RT3 control mismatches', bad)
