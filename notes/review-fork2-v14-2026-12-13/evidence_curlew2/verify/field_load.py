"""Slim field-wide loader: per run agent, task, family, passed, placed, final-cart size, (message, reply) pairs.
Usage: python3 -I -B field_load.py RAW_DIR OUT.pkl"""
import gzip, json, glob, os, sys, pickle
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import event_probe as E
raw, out = sys.argv[1], sys.argv[2]
sel = json.load(open(raw + '/race-selection.json'))['agents']
runs = []
for a in sel:
    ps = glob.glob(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz")
    if not ps: continue
    doc = json.load(gzip.open(ps[0]))
    for g in doc['body'].get('generated_results') or []:
        for it in (g.get('items') or {}).get('items') or []:
            eid = it['episode_result_id']; fp = f"{raw}/feedback/{eid[:2]}/{eid}.json.gz"
            if not os.path.exists(fp): continue
            b = json.load(gzip.open(fp))['body']
            pairs = []
            for st in b.get('interaction') or []:
                if not st.get('shopper_message'): continue
                text = ' '.join(str(v) for c in st.get('calls') or [] for v in (c.get('args') or {}).values() if isinstance(v, str))
                pairs.append((text, str(st['shopper_message'])))
            calls = [(s['step_index'], c, False) for s in b.get('interaction') or [] for c in s.get('calls') or []]
            cart = {i for i, q in E.cart_until(calls).items() if q > 0}
            runs.append(dict(agent=a['agent_name'], task=b['task_id'], family=b.get('family'), passed=bool(b.get('passed')),
                             placed=b.get('termination_code') == 'placed_order', ncart=len(cart), pairs=pairs,
                             validator=it['validator_hotkey'][:8], cat=b.get('failure_category')))
pickle.dump(runs, open(out, 'wb'))
print(raw, len(runs))
