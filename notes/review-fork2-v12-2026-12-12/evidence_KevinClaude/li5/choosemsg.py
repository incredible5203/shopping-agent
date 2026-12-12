# Proxy for choose-stage message duties (v12 reserves them during the interview; the source does not): tasks where
# >= K field agents (not train / sasu_v8) sent a non-question message before their first cart change.
import json, gzip, glob, collections, re
RAW = {'r49': '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 'r50': '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
       'r51': '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
CART = re.compile(r'cart|basket|bag|trolley|selection|add', re.I)
IQ = re.compile(r"(?:what|which)\b[^?]*\b(?:would you like|do you (?:want|prefer|need)|should (?:it|they|the|your|this|these)\b[^?]*\bhave|are you after|matters?|preference)", re.I)
for race, raw in RAW.items():
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    pre = collections.defaultdict(set)
    nag = 0
    for a in sel:
        if a['agent_name'] in ('train', 'sasu_v8'):
            continue
        nag += 1
        doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
        for g in doc['body'].get('generated_results') or []:
            for it in (g.get('items') or {}).get('items') or []:
                p = glob.glob(f"{raw}/feedback/{it['episode_result_id'][:2]}/{it['episode_result_id']}.json.gz")
                if not p:
                    continue
                b = json.load(gzip.open(p[0]))['body']
                for s in b.get('interaction') or []:
                    if any(CART.search(str(c.get('tool_name'))) and re.search(r'p-[0-9a-f]{12}', json.dumps(c.get('args'))) for c in s.get('calls') or []):
                        break
                    m = s.get('message')
                    if m and not IQ.search(str(m)):
                        pre[b['task_id']].add(a['agent_name'])
                        break
    for k in (2, 3, 4):
        print(f'{race} ({nag} field agents): tasks with >= {k} field agents sending a pre-cart message that is not an interview question: {sum(len(v) >= k for v in pre.values())}')
