import sys, os, pickle, collections, json, re
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mybuild import Builder, gate
from carts import final_cart
B = Builder('v12'); m = B.m
for race in (int(a) for a in sys.argv[1:]):
    out = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/E2-2-verify/all{race}_v12.pkl', 'rb'))
    eps = {e['eid']: e for e in pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/E2-2-verify/my_eps{race}.pkl', 'rb'))}
    done = set()
    for r in out:
        for line, (held, reasons, owners) in r['res'].items():
            if held is not True or (r['task'], line) in done:
                continue
            done.add((r['task'], line))
            e = eps[r['eid']]
            calls = [c for s in e['body']['interaction'] for c in (s.get('calls') or [])]
            ep = B.build(race, calls, r['k'], r['items'])
            rec = ep.full[line]
            block = m._fact_block(rec) or {}
            need = reasons[0]
            prop, _, value = need.partition(':'); prop = prop.strip(); value = m._bare_value(value).strip()
            keys = set(rec) | set(block)
            named = [k for k in keys if m._names(m._spelled(prop), m._spelled(k))]
            own = ep.own_values(line, prop)
            text = json.dumps({k: v for k, v in rec.items() if k not in block}, ensure_ascii=False)
            val_words = m._near_words(value)
            in_title = m._near_holds(value, ' '.join(str(v) for k, v in rec.items() if isinstance(v, str) and k not in block))
            other_keys = [(k, v) for k, v in block.items() if k not in named and m._near_holds(value, str(v))]
            n = owners[0]
            read = [i for i in ep.named_ids(n) if i in ep.full]
            stating = [i for i in read if any(m._names(m._spelled(prop), m._spelled(k)) for k in set(ep.full[i]) | set(m._fact_block(ep.full[i]) or {}))]
            print(f'== race {race} {r["task"]} {line} need {need!r}  (agent {r["agent"]} run {r["run"]})')
            print('   keys named after prop:', named, '| own values:', own)
            print('   value held in non-fact text (title/description):', in_title, '| other fact keys holding value:', other_keys[:3])
            print('   fact block:', json.dumps(block, ensure_ascii=False)[:400])
            print('   title/heading:', next((str(v)[:160] for k, v in rec.items() if re.search('title|heading|name|label', k, re.I) and isinstance(v, str)), ''))
            print(f'   shelf: read {len(read)}, stating key {len(stating)}; shelf_states={ep.shelf_states(n, prop)}; shelf_says={ep.shelf_says(n, prop, value)}; line_proven={ep.line_proven(line, n)}')
