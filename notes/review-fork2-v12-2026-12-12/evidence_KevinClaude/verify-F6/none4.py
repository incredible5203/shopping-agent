import json
W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/diff-review/work/'
V = json.load(open(W + 'late_v12.json')); E = json.load(open(W + 'late_v8.json'))
key = lambda r: (r['process'], r['items'], r['limit'], r['dialect'], r['single'], r['pattern'])
Ei = {key(r): r for r in E}
for r in V:
    if r['process'] == 'none' and r['limit'] == 4 and 'late_ask' in r['trace']:
        e = Ei[key(r)]
        print(key(r), '\n   v12', r['text'], r['trace'], '\n   v8 ', e['text'], e['trace'])
