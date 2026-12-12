"""Load a race harvest with field_divergence.load semantics, plus the world family, item categories and per-step
message/reply positions. Reads only public harvest data; nothing downloaded is executed. Writes a pickle.

Usage: python3 -I -B load_races.py RAW_DIR OUT.pkl
"""
import collections, glob, gzip, json, pickle, re, sys
from pathlib import Path
TOOLS = Path('/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/qualifying-replica')
import race_order_probe as O  # noqa: E402

PID = re.compile(r'p-[0-9a-f]{12}')
PIDX = re.compile(r'^p-[0-9a-f]{12}$')
OPEN = re.compile(r'inspect|read|detail|view|open|look|item|product', re.I)
CATKEYS = ('category', 'area', 'item_section', 'aisle_name', 'product_department', 'department', 'section', 'aisle')


def walk(o, cat):
    if isinstance(o, dict):
        pid = next((v for v in o.values() if isinstance(v, str) and PIDX.match(v)), None)
        if pid:
            for k in CATKEYS:
                if isinstance(o.get(k), str) and o[k].strip():
                    cat[pid] = o[k].strip()
                    break
        for v in o.values():
            walk(v, cat)
    elif isinstance(o, list):
        for v in o:
            walk(v, cat)


def load(raw):
    selection = json.load(open(raw + '/race-selection.json'))['agents']
    runs = []
    for agent in selection:
        doc = json.load(gzip.open(f"{raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"))
        groups = (doc.get('body') or {}).get('generated_results') or []
        for group in groups:
            for item in (group.get('items') or {}).get('items') or []:
                paths = glob.glob(f"{raw}/feedback/{item['episode_result_id'][:2]}/{item['episode_result_id']}.json.gz")
                if not paths:
                    continue
                body = json.load(gzip.open(paths[0]))['body']
                cart, pairs, seen, opened, carted, cat = {}, [], set(), set(), set(), {}
                msg_steps = []
                for step in body.get('interaction') or []:
                    for call in step.get('calls') or []:
                        name, obs, args = str(call.get('tool_name')), call.get('observation'), call.get('args') or {}
                        walk(obs, cat)
                        seen |= set(PID.findall(json.dumps(obs)))
                        arg_ids = set(PID.findall(json.dumps(args)))
                        lines = O.M.cart_lines(obs) if isinstance(obs, dict) else None
                        if lines is not None:
                            cart = {i: q for i, q in lines}
                            carted |= {i for i, q in lines if q > 0}
                            continue
                        rows = O.whole_selection(args)
                        if rows is not None and isinstance(obs, dict) and any(v is True for v in obs.values()):
                            cart = {i: q for i, q in rows}
                            carted |= {i for i, q in rows if q > 0}
                            continue
                        update = O.line_update(obs)
                        if update:
                            cart[update[0]] = update[1]
                            if update[1] > 0:
                                carted.add(update[0])
                            continue
                        if len(arg_ids) <= 3 and OPEN.search(name):
                            opened |= arg_ids
                    if step.get('shopper_message'):
                        text = ' '.join(str(v) for c in step.get('calls') or [] for v in (c.get('args') or {}).values() if isinstance(v, str))
                        pairs.append((text, str(step['shopper_message'])))
                        msg_steps.append(step.get('step_index'))
                order = frozenset(i for i, q in cart.items() if q > 0)
                runs.append({'agent': agent['agent_name'], 'agent_id': agent['agent_version_id'], 'task': body['task_id'],
                             'family': body.get('family'), 'validator': item.get('validator_hotkey'),
                             'passed': bool(body.get('passed')), 'category': body.get('failure_category') or ('correct' if body.get('passed') else None),
                             'termination': body.get('termination_code'), 'end_reason': body.get('end_reason'),
                             'issues': body.get('observable_issues'),
                             'placed': body.get('termination_code') == 'placed_order', 'order': order,
                             'order_cats': {i: cat.get(i) for i in order}, 'carted_cats': {i: cat.get(i) for i in carted},
                             'pairs': pairs, 'msg_steps': msg_steps, 'seen': seen, 'opened': opened, 'carted': carted,
                             'steps': body.get('step_count')})
    return runs


if __name__ == '__main__':
    runs = load(sys.argv[1])
    pickle.dump(runs, open(sys.argv[2], 'wb'))
    print(sys.argv[1], 'runs', len(runs), 'agents', len({r['agent'] for r in runs}), 'tasks', len({r['task'] for r in runs}))
