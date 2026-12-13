"""Independent loader (verifier). Per run: agent, task, world, validator, passed, messages (step, text, reply),
cart-write steps, final cart lines. Usage: python3 -I -B vload.py RAW OUT.pkl [agent names comma]"""
import sys, json, gzip, os, pickle, re, collections
sys.dont_write_bytecode = True
MSG = {'ask_shopper': 'message', 'BuyerSay': 'ReplyMsg', 'message': None, 'userSay': 'bodyBody', 'say': 'bodyText',
       'buyerMessage': 'textBody', 'MessageBuyer': 'BodyText', 'sayBuyer': 'chatWords'}
CART = {'hold_item', 'HoldToBasket', 'stash_to_basket', 'stashToCart', 'set_selection', 'addToCart', 'selectionAdd', 'HoldSelection', 'setToCart'}
PID = re.compile(r'p-[0-9a-f]{12}')

def msg_text(name, args):
    if not isinstance(args, dict):
        return None
    if name in MSG:
        vs = [v for v in args.values() if isinstance(v, str)]
        return ' '.join(vs) if vs else ''
    # fallback: any message-like tool
    if re.match(r'(?i)^(ask|say|tell|chat|reply|buyer|message)', name or ''):
        vs = [v for v in args.values() if isinstance(v, str)]
        return ' '.join(vs) if vs else None
    return None

def load(raw, names=None):
    sel = json.load(open(os.path.join(raw, 'race-selection.json')))['agents']
    out = []
    for a in sel:
        if names and a['agent_name'] not in names:
            continue
        p = f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
        if not os.path.exists(p):
            continue
        doc = json.load(gzip.open(p))
        for g in (doc.get('body') or {}).get('generated_results') or []:
            for it in (g.get('items') or {}).get('items') or []:
                eid = it.get('episode_result_id')
                fp = f"{raw}/feedback/{eid[:2]}/{eid}.json.gz" if eid else None
                if not fp or not os.path.exists(fp):
                    out.append({'agent': a['agent_name'], 'task': it['item_id'], 'world': it['family'], 'validator': (it.get('validator_hotkey') or '')[:6],
                                'passed': it.get('verdict_status') == 'passed', 'missing': True, 'verdict': it.get('verdict_status')})
                    continue
                b = json.load(gzip.open(fp))['body']
                msgs, writes, tools = [], [], []
                cart_final = None
                for si, s in enumerate(b.get('interaction') or []):
                    for c in s.get('calls') or []:
                        name = str(c.get('tool_name')); args = c.get('args') or {}; obs = c.get('observation')
                        tools.append((si, name))
                        t = msg_text(name, args)
                        if t is not None:
                            rep = s.get('shopper_message')
                            if rep is None and isinstance(obs, dict):
                                rep = obs.get('value')
                            msgs.append({'step': si, 'text': t, 'reply': str(rep or ''), 'tool': name})
                        if name in CART:
                            writes.append((si, name, args, obs))
                out.append({'agent': a['agent_name'], 'task': b['task_id'], 'world': b.get('family') or it['family'],
                            'validator': (it.get('validator_hotkey') or '')[:6], 'passed': bool(b.get('passed')),
                            'verdict': it.get('verdict_status'), 'fc': b.get('failure_category'), 'term': b.get('termination_code'),
                            'steps': b.get('step_count'), 'msgs': msgs, 'writes': writes, 'tools': tools, 'eid': eid, 'missing': False})
    return out

if __name__ == '__main__':
    names = set(sys.argv[3].split(',')) if len(sys.argv) > 3 else None
    runs = load(sys.argv[1], names)
    pickle.dump(runs, open(sys.argv[2], 'wb'))
    c = collections.Counter((r['agent'], r['missing']) for r in runs)
    print(len(runs), sorted(c.items()))
