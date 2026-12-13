"""Dump train and sasu runs of given tasks: messages/replies, cart writes, order/decline call, verdict."""
import pickle, sys, json, re
sys.dont_write_bytecode=True
runs = pickle.load(open('out/r52_all.pkl','rb'))
PID = re.compile(r'p-[0-9a-f]{12}')
tasks = sys.argv[1].split(',')
agents = sys.argv[2].split(',') if len(sys.argv)>2 else ['train','sasu_v8']
CART = re.compile(r'hold|basket|stash|cart|pick', re.I)
END = re.compile(r'order|wrap|end|pass_request|finish|checkout', re.I)
MSG = re.compile(r'ask_shopper|BuyerSay|^message$')
# particulars index from all observations of the field
part = {}
for r in runs:
    if r['task'] not in tasks: continue
    for s in r['body']['interaction'] or []:
        for c in s.get('calls') or []:
            txt = json.dumps(c.get('observation'))
            for m in re.finditer(r'(?:item_product_id|ItemRef|item_ref|listing_id|id)[^p]{0,8}(p-[0-9a-f]{12})([^"]*)', txt):
                pid, rest = m.group(1), m.group(2)
                if len(rest) > len(part.get(pid, '')): part[pid] = rest[:600]
for t in tasks:
    for a in agents:
        for r in sorted([x for x in runs if x['task']==t and x['agent']==a], key=lambda x: x['validator']):
            b = r['body']
            print(f"=== {t} {r['family'][:6]} {a} {r['validator']} passed={b['passed']} cat={b['failure_category']} term={b['termination_code']} steps={b['step_count']}")
            for s in b['interaction'] or []:
                for c in s.get('calls') or []:
                    n = c['tool_name']
                    if MSG.search(n):
                        print(f"  [{s['step_index']}] Q: {json.dumps(c.get('args'))[:400]}")
                        print(f"       A: {str(s.get('shopper_message'))[:300]}")
                    elif CART.search(n) or END.search(n):
                        print(f"  [{s['step_index']}] {n} {json.dumps(c.get('args'))[:300]} -> {json.dumps(c.get('observation'))[:250]}")
            print()
    # ordered items' particulars
    print('--- particulars of carted ids')
    ids=set()
    for r in runs:
        if r['task']==t and r['agent'] in agents:
            for s in r['body']['interaction'] or []:
                for c in s.get('calls') or []:
                    if CART.search(c['tool_name']): ids |= set(PID.findall(json.dumps(c.get('args'))))
    for i in sorted(ids): print('  ', i, part.get(i,'?')[:500])
    print('#'*100)
