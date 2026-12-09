import json, sys
S = '/tmp/claude-1001/s/316611170844'
qt = {t['task_id']: t for t in json.load(open(f'{S}/venus-problems/v10q.json'))['qualifying_tasks']}
data = {'CRUZ': json.load(open(f'{S}/cruz/feedback-problems.json')), 'VENUS': json.load(open(f'{S}/venus-problems/feedback-v10q.json'))}
def listings(obs, out):
    if isinstance(obs, dict):
        ident = next((v for k, v in obs.items() if isinstance(v, str) and k.lower() in ('id', 'item_id_code', 'item_product_id', 'product_id', 'itemid') ), None)
        if ident and isinstance(obs.get('facts') or obs.get('item_details'), dict):
            out.setdefault(ident, {}).update({k: v for k, v in obs.items() if k not in ('about_text', 'description', 'details_text')})
        for v in obs.values():
            if isinstance(v, (dict, list)): listings(v, out)
    elif isinstance(obs, list):
        for v in obs: listings(v, out)
for task in sys.argv[1:]:
    print('#' * 90, '\nTASK', task, '\nREQUEST:', qt[task]['goal_text'])
    for label, d in data.items():
        for ep, r in sorted(d.items(), key=lambda kv: kv[1]['run']):
            if r['item'] != task: continue
            fb = r.get('feedback') or {}
            seen, cart, qa, queries = {}, None, [], []
            for st in fb.get('interaction') or []:
                for c in st.get('calls') or []:
                    listings(c.get('observation'), seen)
                    n, a, o = c.get('tool_name'), c.get('args') or {}, c.get('observation')
                    s = json.dumps(a, ensure_ascii=False)
                    if isinstance(o, dict) and 'value' in o and len(o) == 1: qa.append((list(a.values())[0] if a else '', o['value']))
                    elif any(k in n.lower() for k in ('find', 'seek', 'look', 'search', 'list', 'browse')): queries.append(s)
                    if any(k in n.lower() for k in ('trolley', 'cart', 'bag', 'put', 'stash', 'hold', 'selection', 'basket')): cart = (n, a, o)
            print(f'--- {label} run {r["run"]}: {fb.get("failure_category") or "PASSED"} / {fb.get("termination_code")} / steps {fb.get("step_count")}')
            print('   searches:', '; '.join(queries)[:500])
            for q, ans in qa: print('   Q:', str(q)[:160], '\n   A:', ans[:200])
            print('   last cart action:', json.dumps(cart, ensure_ascii=False)[:400] if cart else None)
            bought = set()
            if cart:
                bought |= {v for v in json.dumps(cart).split('"') if v.startswith('p-')}
            for ident in sorted(bought):
                if ident in seen: print('   CHOSEN', ident, json.dumps(seen[ident], ensure_ascii=False)[:900])
