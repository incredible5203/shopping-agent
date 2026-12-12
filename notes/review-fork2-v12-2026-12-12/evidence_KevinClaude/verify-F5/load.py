"""Independent loader for the F5 verification. Reads public race harvests only (no execution of downloaded content).
Per run: agent, task, validator, passed, placed, final order size (cart rebuilt with the repo's race_order_probe
helpers, the analysis's own definition), and (message, reply) pairs.

Usage: python3 -I load.py RAW_DIR OUT.pkl
"""
import glob, gzip, json, pickle, sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/qualifying-replica')
import race_order_probe as O  # noqa: E402


def load(raw):
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    out = []
    for a in sel:
        doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
        body0 = doc.get('body') or {}
        groups = body0.get('generated_results') or []
        for gi, g in enumerate(groups):
            for it in (g.get('items') or {}).get('items') or []:
                eid = it.get('episode_result_id')
                if not eid:
                    continue
                ps = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
                if not ps:
                    continue
                b = json.load(gzip.open(ps[0]))['body']
                cart = {}
                pairs = []
                for st in b.get('interaction') or []:
                    for c in st.get('calls') or []:
                        obs, args = c.get('observation'), c.get('args') or {}
                        lines = O.M.cart_lines(obs) if isinstance(obs, dict) else None
                        if lines is not None:
                            cart = {i: q for i, q in lines}
                            continue
                        rows = O.whole_selection(args)
                        if rows is not None and isinstance(obs, dict) and any(v is True for v in obs.values()):
                            cart = {i: q for i, q in rows}
                            continue
                        up = O.line_update(obs)
                        if up:
                            cart[up[0]] = up[1]
                    if st.get('shopper_message'):
                        msg = ' '.join(str(v) for c in st.get('calls') or [] for v in (c.get('args') or {}).values() if isinstance(v, str))
                        pairs.append((msg, str(st['shopper_message'])))
                order = [i for i, q in cart.items() if q > 0]
                out.append({'agent': a['agent_name'], 'aid': a['agent_version_id'], 'group': gi,
                            'task': b['task_id'], 'validator': it.get('validator_hotkey'),
                            'passed': bool(b.get('passed')), 'placed': b.get('termination_code') == 'placed_order',
                            'fail': b.get('failure_category'), 'nord': len(order), 'pairs': pairs})
    return out


if __name__ == '__main__':
    runs = load(sys.argv[1])
    pickle.dump(runs, open(sys.argv[2], 'wb'))
    print(sys.argv[1], 'runs', len(runs), 'agents', len({r['agent'] for r in runs}), 'tasks', len({r['task'] for r in runs}))
