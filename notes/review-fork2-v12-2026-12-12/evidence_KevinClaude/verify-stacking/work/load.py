"""Independent loader: per run agent, task, validator, passed, category, termination, dialogue steps, order pids."""
import json, gzip, glob, sys, re, pickle, collections
PID = re.compile(r'p-[0-9a-f]{12}')
RAWS = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw',
        50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
        51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
CART_SINGLE = {'AddToCart', 'stashToBasket', 'addToCart'}
CART_WHOLE = {'StashItem', 'stashToCart', 'set_selection', 'selectionAdd', 'setToCart', 'HoldSelection'}

def qty_of(row):
    ints = [v for k, v in row.items() if isinstance(v, int) and not isinstance(v, bool)]
    # quantity-like keys
    for k, v in row.items():
        if isinstance(v, int) and re.search(r'amount|qty|volume|needed|count|number|many|line', k, re.I):
            return v
    return ints[0] if ints else 1

def load(raw):
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    runs = []
    unknown_cart = collections.Counter()
    for a in sel:
        doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
        for g in doc['body'].get('generated_results') or []:
            for it in (g.get('items') or {}).get('items') or []:
                eid = it['episode_result_id']
                ps = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
                if not ps:
                    continue
                body = json.load(gzip.open(ps[0]))['body']
                steps = []
                cart = {}
                for s in body.get('interaction') or []:
                    for c in s.get('calls') or []:
                        nm = c.get('tool_name'); args = c.get('args') or {}; obs = c.get('observation')
                        obs_s = json.dumps(obs)
                        failed = bool(re.search(r'"(error|errors|refused|failure)"', obs_s))
                        if nm in CART_SINGLE and not failed:
                            ids = PID.findall(json.dumps(args))
                            if ids:
                                q = None
                                for k, v in args.items():
                                    if isinstance(v, int) and not isinstance(v, bool):
                                        q = v
                                op = str(args.get('OperationType', 'insert')).lower()
                                if 'remov' in op or 'delete' in op or (q is not None and q <= 0):
                                    cart.pop(ids[0], None)
                                else:
                                    cart[ids[0]] = q or 1
                        elif nm in CART_WHOLE and not failed:
                            rows = None
                            for v in args.values():
                                if isinstance(v, list):
                                    rows = v
                            if rows is not None:
                                new = {}
                                for row in rows:
                                    if isinstance(row, dict):
                                        ids = PID.findall(json.dumps(row))
                                        if ids:
                                            q = qty_of(row)
                                            if q > 0:
                                                new[ids[0]] = q
                                cart = new
                    msg = s.get('message')
                    rep = s.get('shopper_message')
                    if msg is not None or rep is not None:
                        if msg is None:
                            msg = ' '.join(str(v) for c in s.get('calls') or [] for v in (c.get('args') or {}).values() if isinstance(v, str))
                        steps.append((str(msg), None if rep is None else str(rep)))
                runs.append({'agent': a['agent_name'], 'task': body['task_id'], 'validator': it.get('validator_hotkey') or g['identity'].get('validator_hotkey'),
                             'passed': bool(body.get('passed')), 'category': body.get('failure_category'),
                             'term': body.get('termination_code'), 'steps': steps, 'order': set(cart), 'eid': eid})
    return runs

if __name__ == '__main__':
    for race, raw in RAWS.items():
        runs = load(raw)
        pickle.dump(runs, open(f'mine{race}.pkl', 'wb'))
        print(race, len(runs), 'runs', len({r['task'] for r in runs}), 'tasks', collections.Counter(r['agent'] for r in runs).most_common(3))
