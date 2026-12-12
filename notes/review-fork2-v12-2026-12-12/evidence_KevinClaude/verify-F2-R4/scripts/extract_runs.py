# Independent per-run extraction: final cart, questions/replies, pid->category per world.
import sys, json, gzip, re, pickle, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F2-R4/scripts')
from loader import *
CATKEY = {'w-0e005e1ce82b': 'category', 'w-823bc041ccd4': 'kind', 'w-9f10cef41426': 'area',
          'w-211220fc0605': 'category', 'w-9cae654f0769': 'category', 'w-fd20e8e53ab7': 'item_section',
          'w-4b2b46dc392f': 'category', 'w-6000c8c0d806': 'category', 'w-796213a6028e': 'category'}
QTYKEY = {'w-0e005e1ce82b': 'item_amount', 'w-823bc041ccd4': 'count_total', 'w-9f10cef41426': 'item_amount',
          'w-211220fc0605': 'amount_total', 'w-9cae654f0769': 'item_count', 'w-fd20e8e53ab7': 'count',
          'w-4b2b46dc392f': 'pieces', 'w-6000c8c0d806': 'number', 'w-796213a6028e': 'qty_total'}
race = int(sys.argv[1])
sel = json.load(open(f"{ROOT}/{RACES[race]}/raw/race-selection.json"))['agents']
names = {a['agent_version_id']: a['agent_name'] for a in sel}
# map episode -> agent via problems.json
ep_agent = {}
for a in sel:
    doc = json.load(gzip.open(f"{ROOT}/{RACES[race]}/raw/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
    body = doc.get('body') or {}
    for g in body.get('generated_results') or []:
        for it in (g.get('items') or {}).get('items') or []:
            ep_agent[it['episode_result_id']] = (a['agent_name'], it.get('validator_hotkey'))
pidcat = collections.defaultdict(dict)
runs = []
for p in feedback_paths(race):
    b = json.load(gzip.open(p))['body']
    fam = b['family']; ck = CATKEY[fam]; qk = QTYKEY[fam]
    last_cart = None
    pairs = []
    for st in b.get('interaction') or []:
        for c in st.get('calls') or []:
            obs = c.get('observation')
            recs = list(product_records(obs))
            cart_here = []
            for rec in recs:
                pid = next((v.strip() for v in rec.values() if isinstance(v, str) and PID.match(v.strip())), None)
                if pid is None: continue
                v = rec.get(ck)
                if isinstance(v, str) and v.strip():
                    pidcat[fam][pid] = v.strip()
                if qk in rec:
                    try:
                        q = int(str(rec[qk]).strip())
                    except ValueError:
                        q = None
                    cart_here.append((pid, q))
            if cart_here:
                last_cart = cart_here
        if st.get('shopper_message'):
            q = ' '.join(str(v) for c in st.get('calls') or [] for v in (c.get('args') or {}).values() if isinstance(v, str))
            pairs.append((q, str(st['shopper_message'])))
    cart = frozenset(pid for pid, q in (last_cart or []) if q and q > 0)
    ag = ep_agent.get(b['episode_result_id'], (None, None))
    runs.append({'race': race, 'episode': b['episode_result_id'], 'task': b['task_id'], 'family': fam,
                 'agent': ag[0], 'validator': ag[1], 'passed': bool(b.get('passed')),
                 'termination': b.get('termination_code'), 'failure': b.get('failure_category'),
                 'cart': cart, 'pairs': pairs})
pickle.dump({'runs': runs, 'pidcat': {k: dict(v) for k, v in pidcat.items()}},
            open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F2-R4/runs{race}.pkl', 'wb'))
print(race, 'runs', len(runs), 'agents', len({r['agent'] for r in runs}), 'unmapped', sum(r['agent'] is None for r in runs),
      'tasks', len({r['task'] for r in runs}), 'placed', sum(r['termination'] == 'placed_order' for r in runs),
      'placed with cart', sum(r['termination'] == 'placed_order' and bool(r['cart']) for r in runs))
