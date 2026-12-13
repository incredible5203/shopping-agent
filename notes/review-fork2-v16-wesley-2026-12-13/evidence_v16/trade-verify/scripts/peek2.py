import json, re, sys
run, key = sys.argv[1], sys.argv[2]
rows = [json.loads(l) for l in open(run + '/calls.jsonl')]
rows = [r for r in rows if key in r['episode']]
def txt(m):
    c = m.get('content')
    if isinstance(c, list):
        c = ' '.join(x.get('text', '') for x in c if isinstance(x, dict))
    return c or ''
for r in rows:
    ms = r['request']['messages']
    if len(ms) < 3: continue
    last = txt(ms[-1])
    st = re.findall(r'step (\d+) of (\d+) used', last)
    print(r['call'], len(ms), ms[-1]['role'], st, last[:80].replace('\n',' '))
