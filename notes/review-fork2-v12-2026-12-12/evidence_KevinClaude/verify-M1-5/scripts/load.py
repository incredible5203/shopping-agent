"""Independent loader for races 49-51 (read-only on the harvest). Caches compact run dicts.
Order = final cart (my own tracker: cart-view lists, whole-selection args, single-line updates), only for placed runs."""
import json, gzip, glob, pickle, re, sys, collections
RAWS = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
        51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
OUT = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-5/cache'
PID = re.compile(r'^p-[0-9a-f]{12}$')
QTY_KEYS = ('count_total', 'item_amount', 'count', 'amount_total', 'item_count', 'qty_total', 'pieces', 'number', 'Volume',
            'itemNumber', 'NumberNeeded', 'volume', 'howManyTotal', 'itemQty')

def unwrap(obs):
    if isinstance(obs, dict) and len(obs) == 2:
        vals = list(obs.values())
        d = [v for v in vals if isinstance(v, dict)]
        l = [v for v in vals if isinstance(v, list) and all(isinstance(x, str) for x in v)]
        if len(d) == 1 and len(l) == 1:
            return d[0]
    return obs

def line_of(d):
    """(pid, qty) from a dict line, else None"""
    if not isinstance(d, dict):
        return None
    pid = [v for v in d.values() if isinstance(v, str) and PID.match(v)]
    if len(pid) != 1:
        return None
    q = None
    for k in QTY_KEYS:
        if k in d and isinstance(d[k], (int, float)) and not isinstance(d[k], bool):
            q = d[k]; break
    if q is None:
        # whole-selection args without quantity (e.g. LineNumber/lineNumber are quantities in some worlds)
        for k in ('LineNumber', 'lineNumber'):
            if k in d and isinstance(d[k], (int, float)):
                q = d[k]; break
    if q is None:
        return None
    return pid[0], q

CART_VIEW_KEYS = ('your_trolley', 'selection_items', 'current_selection', 'basket_lines', 'selection', 'trolley_lines', 'your_bag')

def track(calls_seq):
    cart = {}
    for name, args, obs in calls_seq:
        o = unwrap(obs)
        if not isinstance(o, dict):
            continue
        if 'refusal' in o or 'observation' in o:
            continue
        hit = False
        for k in CART_VIEW_KEYS:
            if k in o and isinstance(o[k], list):
                lines = [line_of(x) for x in o[k]]
                if all(lines):
                    cart = {p: q for p, q in lines}
                    hit = True
                    break
        if hit:
            continue
        # whole-selection args with success flag
        ok = any(v is True for v in o.values())
        if ok and isinstance(args, dict):
            lists = [v for v in args.values() if isinstance(v, list) and v and all(isinstance(x, dict) for x in v)]
            if len(lists) == 1:
                lines = [line_of(x) for x in lists[0]]
                if all(lines):
                    cart = {p: q for p, q in lines}
                    continue
        # single line update: obs has one pid and a quantity
        ln = line_of(o)
        if ln:
            cart[ln[0]] = ln[1]
    return {p for p, q in cart.items() if q and q > 0}

def load(race):
    raw = RAWS[race]
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    runs = []
    for a in sel:
        doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))['body']
        groups = (doc.get('generated_results') or []) + (doc.get('validator_results') or [])
        for g in groups:
            for it in g['items']['items']:
                eid = it['episode_result_id']
                p = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
                if not p:
                    continue
                body = json.load(gzip.open(p[0]))['body']
                pairs, seq = [], []
                for s in body.get('interaction') or []:
                    for c in s.get('calls') or []:
                        seq.append((c.get('tool_name'), c.get('args'), c.get('observation')))
                    if s.get('shopper_message') is not None or s.get('message') is not None:
                        if s.get('shopper_message'):
                            pairs.append((str(s.get('message') or ''), str(s.get('shopper_message'))))
                placed = body.get('termination_code') == 'placed_order'
                runs.append({'agent': a['agent_name'], 'aid': a['agent_version_id'], 'task': body['task_id'], 'eid': eid,
                             'validator': it.get('validator_hotkey'), 'passed': bool(body.get('passed')),
                             'category': body.get('failure_category') or ('correct' if body.get('passed') else 'none'),
                             'term': body.get('termination_code'), 'placed': placed,
                             'order': frozenset(track(seq)) if placed else frozenset(), 'pairs': pairs,
                             'tools': [x[0] for x in seq]})
    return runs

if __name__ == '__main__':
    for race in (49, 50, 51):
        runs = load(race)
        pickle.dump(runs, open(f'{OUT}/runs{race}.pkl', 'wb'))
        placed = [r for r in runs if r['placed']]
        print(race, 'runs', len(runs), 'tasks', len({r['task'] for r in runs}), 'passed', sum(r['passed'] for r in runs),
              'placed', len(placed), 'placed with empty order', sum(1 for r in placed if not r['order']),
              'runs with pairs', sum(1 for r in runs if r['pairs']))
