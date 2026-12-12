"""Independent loader: raw harvest -> compact run records (pickle). Read-only on the harvest."""
import json, gzip, glob, collections, sys, pickle, time
RAWS = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
        51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
OUT = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-2/cache'
QTY = {'item_amount', 'count_total', 'amount_total', 'item_count', 'count', 'qty_total', 'number', 'pieces'}
SEARCHY = {'on_hand', 'orderable', 'can_buy', 'in_stock', 'description', 'write_up', 'item_desc'}
IDK = ('id', 'catalog_pid', 'pid_ref', 'catalog_product_id', 'key')
import os
os.makedirs(OUT, exist_ok=True)
for race, raw in RAWS.items():
    t0 = time.time()
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    runs = []
    seen_eids = set()
    for a in sel:
        doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))['body']
        for g in doc.get('generated_results') or []:
            ident = g.get('identity') or {}
            for it in (g.get('items') or {}).get('items') or []:
                eid = it.get('episode_result_id')
                if not eid or eid in seen_eids:
                    continue
                p = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
                if not p:
                    continue
                seen_eids.add(eid)
                b = json.load(gzip.open(p[0]))['body']
                pairs = []
                last_cart = None
                for s in b.get('interaction') or []:
                    msg, rep = s.get('message'), s.get('shopper_message')
                    if msg or rep:
                        pairs.append((s.get('step_index'), msg, rep))
                    for c in s.get('calls') or []:
                        obs = c.get('observation')
                        if isinstance(obs, dict):
                            for k, v in obs.items():
                                if isinstance(v, list) and isinstance(v, list) and (not v or isinstance(v[0], dict)):
                                    keys = set(v[0].keys()) if v else set()
                                    if v and keys & QTY and not keys & SEARCHY:
                                        ids = set()
                                        for line in v:
                                            for ik in IDK:
                                                if ik in line:
                                                    ids.add(str(line[ik])); break
                                        last_cart = len(ids)
                                    elif not v and ('bag' in k or 'basket' in k or 'trolley' in k or 'selection' in k):
                                        last_cart = 0
                runs.append({'race': race, 'agent': a['agent_name'], 'agent_id': a['agent_version_id'],
                             'validator': it.get('validator_hotkey') or ident.get('validator_hotkey'),
                             'eid': eid, 'task': b['task_id'], 'family': b.get('family'), 'passed': bool(b.get('passed')),
                             'fc': b.get('failure_category'), 'term': b.get('termination_code'),
                             'steps': b.get('step_count'), 'pairs': pairs, 'ncart': last_cart})
    pickle.dump(runs, open(f'{OUT}/runs{race}.pkl', 'wb'))
    print(race, 'runs', len(runs), 'agents', len({r['agent'] for r in runs}), 'tasks', len({r['task'] for r in runs}),
          'families', collections.Counter(r['family'] for r in runs), f'{time.time()-t0:.0f}s')
