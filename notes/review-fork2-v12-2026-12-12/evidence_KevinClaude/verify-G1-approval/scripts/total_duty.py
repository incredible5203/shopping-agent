"""Race 49: tasks where the shopper acknowledged a total statement. Within task, process-miss and pass rates of placed
orders that stated the total in a message vs not. Also races 50/51: whether total statements draw acknowledgements."""
import sys, re, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G1-approval/scripts')
from common2 import *
ACKS = ["Ta very much, that's logged", "Smashing, taken on board", "Right you are, love", "Understood, and I'll carry on",
        "Ah, good to know, cheers", "Fine, that lands neatly"]
TOTAL = re.compile(r'\b(order )?total\b|\bcomes to\b|\bin all\b|\bin total\b', re.I)
eps = load()
for race in '49 50 51'.split():
    E = [e for e in eps if e['race'] == race]
    acktasks = set()
    told_reply = collections.Counter()
    for e in E:
        for s in e['steps']:
            if role(s['tool']) == 'msg' and s['reply']:
                if any(s['reply'].startswith(a) for a in ACKS):
                    acktasks.add(e['task'])
                if TOTAL.search(msg_text(s)) and re.search(r'\d', msg_text(s)):
                    told_reply[s['reply'][:60]] += 1
    print(f'== race {race}: tasks with an acknowledgement reply {len(acktasks)}; replies to total statements (top):')
    for k, v in told_reply.most_common(8):
        print('     ', v, k)
    if not acktasks:
        continue
    agg = collections.Counter(); per = []
    for t in sorted(acktasks):
        runs = [e for e in E if e['task'] == t and e['term'] == 'placed_order']
        told = lambda e: any(role(s['tool']) == 'msg' and TOTAL.search(msg_text(s)) and re.search(r'\d', msg_text(s)) for s in e['steps'])
        a = [e for e in runs if told(e)]; b = [e for e in runs if not told(e)]
        if not a or not b:
            continue
        pa = sum(e['cat'] == 'process_requirement_missed' for e in a); pb = sum(e['cat'] == 'process_requirement_missed' for e in b)
        sa = sum(bool(e['passed']) for e in a); sb = sum(bool(e['passed']) for e in b)
        per.append((t, len(a), pa, sa, len(b), pb, sb))
        agg['told'] += len(a); agg['told_pm'] += pa; agg['told_pass'] += sa
        agg['not'] += len(b); agg['not_pm'] += pb; agg['not_pass'] += sb
    print('   tasks with both', len(per), dict(agg))
    print(f"   told: process miss {agg['told_pm']}/{agg['told']}, passed {agg['told_pass']}/{agg['told']}; not told: process miss {agg['not_pm']}/{agg['not']}, passed {agg['not_pass']}/{agg['not']}")
    better = sum(1 for x in per if x[2] / x[1] < x[5] / x[4]); worse = sum(1 for x in per if x[2] / x[1] > x[5] / x[4])
    print('   per task: told has lower process-miss share in', better, 'tasks, higher in', worse, 'tasks')
    for x in per: print('     ', x)
