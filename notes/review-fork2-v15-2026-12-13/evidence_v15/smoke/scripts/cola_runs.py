# Every recorded episode containing the cola task t-6fd2a792df: brief ask_first/process, plan order (cola item),
# questions and replies, whether 'pack type' was heard, outcome.
import json, os, glob, re
EV = '/work/_tensor/oro/private/oro/forks/fork_2/eval/'
TASK = 't-6fd2a792df'
rows = []
for run in sorted(os.listdir(EV)):
    for f in sorted(glob.glob(EV + run + '/events/*' + TASK + '*.json')):
        try:
            ev = json.load(open(f))
        except Exception as e:
            continue
        if not isinstance(ev, list):
            continue
        ep = os.path.basename(f)[:-5]
        brief = next((e['brief'] for e in ev if e.get('kind') == 'brief'), None)
        if brief is None:
            continue
        items = brief.get('items', [])
        cola = next((i + 1 for i, it in enumerate(items) if 'cola' in it.get('name', '').lower()), None)
        plan = next((e for e in ev if e.get('kind') == 'plan'), None)
        order = [a['label'] for a in (plan or {}).get('ask', []) if a.get('item') == cola]
        asks = [(e['q'], e['a']) for e in ev if e.get('kind') in ('ask',)]
        cola_asks = [(q, a) for q, a in asks if 'cola' in q.lower()]
        other = [(q, a) for q, a in asks if 'cola' not in q.lower()]
        heard = any(re.search(r'pack type|single', a, re.I) for q, a in asks)
        gates = [e for e in ev if e.get('kind') == 'gate' and e.get('stage') == 'choose' and (e.get('call') or {}).get('tool') in (brief.get('roles') or {}).values() and 'note' in json.dumps(e.get('call'))]
        # outcome
        cat = '?'
        epf = EV + run + '/episodes.jsonl'
        if os.path.exists(epf):
            for l in open(epf):
                r = json.loads(l)
                if r['episode'] == ep.replace('X0-', 'X0:', 1) or r['task'] in ep:
                    d = r['verdict'].get('details')
                    if '+' in r['task'] and d and isinstance(d[0], dict):
                        cat = next((p['category'] for p in d[0].get('parts', []) if p['task'] == TASK), r['verdict']['category'])
                    else:
                        cat = r['verdict']['category']
        rows.append(dict(run=run, ep=ep[:40], msgs=brief.get('messages'), ask_first=brief.get('ask_first'),
                         process=[(p.get('step'), p.get('when'), p.get('messages')) for p in brief.get('process', [])],
                         order=order[:4], first_cola_q=cola_asks[0] if cola_asks else None, n_cola_q=len(cola_asks),
                         all_q=[q for q, a in asks], heard=heard, cat=cat))
for r in rows:
    print(json.dumps(r, ensure_ascii=False))
json.dump(rows, open('/tmp/claude-1001/s/316611170844/scratchpad/v15wf/smoke/out/cola_runs.json', 'w'), indent=1)
