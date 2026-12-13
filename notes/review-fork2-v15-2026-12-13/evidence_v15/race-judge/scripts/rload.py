"""Independent loader (race-judge lens). Per run of every agent: agent, task, world, validator, passed, verdict,
termination, failure category, steps, messages in order (step, call index, text, reply), cart-write positions.
Message and cart-write tools are mapped by name per world (survey_tools.out); nothing from the harvest is executed.
Usage: python3 -I -B rload.py RAW OUT.pkl"""
import sys, json, gzip, os, pickle, collections
sys.dont_write_bytecode = True
MSG = {'BuyerSay', 'ask_shopper', 'message', 'buyerMessage', 'MessageBuyer', 'sayBuyer', 'userSay', 'say'}
CART = {'HoldToBasket', 'hold_item', 'stash_to_basket', 'selectionAdd', 'HoldSelection', 'setToCart',
        'stashToCart', 'set_selection', 'addToCart'}

def load(raw):
    sel = json.load(open(os.path.join(raw, 'race-selection.json')))['agents']
    out = []
    for a in sel:
        p = f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
        if not os.path.exists(p):
            continue
        doc = json.load(gzip.open(p))
        for g in (doc.get('body') or {}).get('generated_results') or []:
            for it in (g.get('items') or {}).get('items') or []:
                eid = it.get('episode_result_id')
                fp = f"{raw}/feedback/{eid[:2]}/{eid}.json.gz" if eid else None
                base = {'agent': a['agent_name'], 'avid': a['agent_version_id'], 'task': it.get('item_id'),
                        'world': it.get('family'), 'validator': (it.get('validator_hotkey') or '')[:6],
                        'verdict': it.get('verdict_status'), 'eid': eid}
                if not fp or not os.path.exists(fp):
                    out.append(base | {'missing': True, 'passed': it.get('verdict_status') == 'passed', 'msgs': [], 'writes': []})
                    continue
                b = json.load(gzip.open(fp))['body']
                msgs, writes = [], []
                for si, s in enumerate(b.get('interaction') or []):
                    calls = s.get('calls') or []
                    for ci, c in enumerate(calls):
                        name = str(c.get('tool_name'))
                        args = c.get('args') or {}
                        if name in MSG:
                            text = ' '.join(str(v) for v in args.values() if isinstance(v, str)) if isinstance(args, dict) else str(args)
                            rep = s.get('shopper_message')
                            msgs.append({'step': si, 'ci': ci, 'text': text, 'reply': str(rep or ''), 'tool': name,
                                         'accepted': bool(rep)})
                        if name in CART:
                            writes.append((si, ci, name))
                out.append(base | {'missing': False, 'task': b.get('task_id') or base['task'], 'world': b.get('family') or base['world'],
                                   'passed': bool(b.get('passed')), 'term': b.get('termination_code'),
                                   'fc': b.get('failure_category'), 'steps': b.get('step_count'),
                                   'nsteps': len(b.get('interaction') or []), 'msgs': msgs, 'writes': writes})
    return out

if __name__ == '__main__':
    runs = load(sys.argv[1])
    pickle.dump(runs, open(sys.argv[2], 'wb'))
    c = collections.Counter((r['agent'], r['missing']) for r in runs)
    print(len(runs), 'runs;', sum(r['missing'] for r in runs), 'missing feedback')
    print(sorted(collections.Counter(r['agent'] for r in runs).items()))
