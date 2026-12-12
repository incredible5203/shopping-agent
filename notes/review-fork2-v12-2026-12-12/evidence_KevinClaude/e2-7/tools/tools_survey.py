import sys, json, gzip, pickle, collections
race = int(sys.argv[1])
H = {49: 'race49-2026-12-10', 50: 'race50-2026-12-11', 51: 'race51-2026-12-12'}[race]
root = '/work/_tensor/oro/harvest/' + H + '/raw/'
meta = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-7/meta{race}.pkl', 'rb'))
names = collections.Counter(); samples = {}
for r in meta[:400]:
    eid = r[5]
    b = json.load(gzip.open(root + 'feedback/' + eid[:2] + '/' + eid + '.json.gz'))['body']
    for s in b['interaction']:
        for c in s.get('calls') or []:
            names[c['tool_name']] += 1
            if c['tool_name'] not in samples:
                samples[c['tool_name']] = (json.dumps(c['args'])[:200], json.dumps(c['observation'])[:300])
print(names)
for k, v in samples.items(): print(k, v)
