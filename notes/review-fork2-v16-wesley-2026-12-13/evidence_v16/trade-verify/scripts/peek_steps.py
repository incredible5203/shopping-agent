import json, re, sys
run, key = sys.argv[1], sys.argv[2]
rows = [json.loads(l) for l in open(run + '/calls.jsonl')]
rows = [r for r in rows if key in r['episode']]
# take longest turn transcript
best = max(rows, key=lambda r: len(r['request']['messages']))
for m in best['request']['messages']:
    c = m.get('content')
    if isinstance(c, list):
        c = ' '.join(x.get('text', '') for x in c if isinstance(x, dict))
    c = c or ''
    calls = [ (t['function']['name'], t['function']['arguments'][:90]) for t in (m.get('tool_calls') or [])]
    st = re.findall(r'\[Aura\] step (\d+) of (\d+) used', c)
    flag = 'SWAP' if ('Aura swapped the line' in c or 'Swap the line:' in c) else ''
    print(m['role'][:4], st, flag, calls, c[:160].replace('\n', ' ') if m['role'] == 'tool' else '')
