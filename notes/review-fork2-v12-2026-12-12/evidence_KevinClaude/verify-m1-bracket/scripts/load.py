"""Independent loader for the race harvests (verify-m1-bracket). Read-only on the harvest.
Writes a pickle per race: list of runs {race, agent, task, passed, term, pairs[(msg, reply)], basket_n}."""
import json, gzip, os, sys, re, pickle, collections

PID = re.compile(r'^p-[0-9a-f]{6,}$')
BASKET_KEY = re.compile(r'bag|basket|trolley|selection|lines|cart', re.I)

def ids_in_line(d):
    out = []
    for k, v in d.items():
        if isinstance(v, str) and PID.match(v):
            out.append(v)
    return out

def qty_in_line(d):
    for k, v in d.items():
        if isinstance(v, int) and not isinstance(v, bool) and re.search(r'amount|count|number|qty|quant|total|volume|how|needed|many|units|line', k, re.I) and 'price' not in k.lower() and 'cost' not in k.lower() and 'charge' not in k.lower():
            return v
    return 1

def basket_from_list(lst):
    b = {}
    for d in lst:
        if not isinstance(d, dict):
            continue
        ids = ids_in_line(d)
        if len(ids) != 1:
            continue
        q = qty_in_line(d)
        if q and q > 0:
            b[ids[0]] = q
    return b

def load(raw):
    agent_of = {}
    for rid in os.listdir(os.path.join(raw, 'race')):
        for av in os.listdir(os.path.join(raw, 'race', rid)):
            p = os.path.join(raw, 'race', rid, av, 'problems.json.gz')
            if not os.path.exists(p):
                continue
            b = json.load(gzip.open(p))['body']
            for g in b.get('generated_results') or []:
                for it in (g.get('items') or {}).get('items') or []:
                    agent_of[it['episode_result_id']] = (av, g['identity'].get('validator_hotkey'))
    runs = []
    for e, (av, hk) in agent_of.items():
        body = json.load(gzip.open(os.path.join(raw, 'feedback', e[:2], e + '.json.gz')))['body']
        pairs = []
        basket = {}
        for st in body['interaction']:
            if st.get('message') is not None or st.get('shopper_message') is not None:
                pairs.append((st.get('message') or '', st.get('shopper_message') or ''))
            for c in st.get('calls') or []:
                args = c.get('args') or {}
                obs = c.get('observation')
                # full-set calls: an arg that is a list of dicts carrying listing ids
                for k, v in args.items():
                    if isinstance(v, list) and v and all(isinstance(x, dict) for x in v):
                        nb = basket_from_list(v)
                        if nb or all(len(ids_in_line(x)) == 1 for x in v):
                            basket = nb
                # incremental calls: one listing id and an int quantity
                sid = [v for v in args.values() if isinstance(v, str) and PID.match(v)]
                ints = [v for v in args.values() if isinstance(v, int) and not isinstance(v, bool)]
                if len(sid) == 1 and ints:
                    ops = [v.lower() for v in args.values() if isinstance(v, str) and not PID.match(v)]
                    if any(o in ('remove', 'delete', 'drop', 'take_out', 'subtract') for o in ops) or ints[0] <= 0:
                        basket.pop(sid[0], None)
                    else:
                        basket[sid[0]] = ints[0]
                # authoritative basket listings in observations
                if isinstance(obs, dict):
                    for k, v in obs.items():
                        if BASKET_KEY.search(k) and isinstance(v, list):
                            basket = basket_from_list(v)
        runs.append({'episode': e, 'agent': av, 'validator': hk, 'task': body['task_id'], 'passed': bool(body.get('passed')),
                     'term': body.get('termination_code'), 'failure': body.get('failure_category'),
                     'pairs': pairs, 'basket_n': len(basket) if body.get('termination_code') == 'placed_order' else None})
    return runs

if __name__ == '__main__':
    raw, out = sys.argv[1], sys.argv[2]
    runs = load(raw)
    pickle.dump(runs, open(out, 'wb'))
    print(raw, len(runs), 'runs', len({r['task'] for r in runs}), 'tasks', sum(len(r['pairs']) for r in runs), 'messages')
