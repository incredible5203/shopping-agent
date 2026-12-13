import json, re
rows = json.load(open('/tmp/claude-1001/s/316611170844/scratchpad/v15wf/smoke/out/cola_runs.json'))
EV = '/work/_tensor/oro/private/oro/forks/fork_2/eval/'
import glob
def lead(q):
    m = re.match(r'What (.+?) would you like', q or '')
    if not m:
        return 'non-property message'
    first = re.split(r',| or ', m.group(1))[0].strip()
    return first
out = []
for r in rows:
    if 'subject' not in r['run']:
        continue
    f = glob.glob(EV + r['run'] + '/events/' + r['ep'].split('+')[0] + '*')
    ev = json.load(open(f[0]))
    asks = [e for e in ev if e.get('kind') in ('ask', 'late_ask')]
    cola = [(e['kind'], e['q'], e['a']) for e in asks if 'cola' in e['q'].lower() or 'pack' in e['q'].lower()]
    rev = [i for i, (k, q, a) in enumerate(cola) if 'pack type' in a.lower()]
    q1 = cola[0][1] if cola else None
    line = '%-30s %-6s Q1 lead=%-24s reveal_at_cola_msg=%s outcome=%s' % (r['run'][:30], 'basket' if '+' in r['ep'] else 'rep', lead(q1) if q1 else '(no cola msg)', [i + 1 for i in rev] or '-', r['cat'])
    print(line)
    for k, q, a in cola:
        print('      %-8s Q: %-90s A: %s' % (k, q[:90], a[:70]))
