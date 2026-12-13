"""Race 52: is there any sign of an end-stage (decline-time) process step with a message? For runs whose last end call
is a decline: verdict/failure by whether a shopper message was sent within the 3 steps before the decline."""
import sys, pickle, collections
sys.dont_write_bytecode = True
d = pickle.load(open(sys.argv[1], 'rb')); runs = d['runs']
ASK = {'message', 'BuyerSay', 'ask_shopper'}
def is_decline(e):
    a = e[2] or {}
    return (e[1] == 'TaskWrapUp' and a.get('LookupUsing') == 'no_order') or (e[1] == 'order_end' and a.get('lookup_using') == 'pass') or e[1] == 'pass_request'
tab = collections.Counter(); tasks = collections.defaultdict(collections.Counter)
for r in runs:
    if r.get('term') == 'no_final_order': continue
    ends = [e for e in r['ev'] if e[1] in ('TaskWrapUp', 'order_end', 'order_item', 'pass_request')]
    if not ends or not is_decline(ends[-1]): continue
    last = ends[-1][0]
    msg = any(e[1] in ASK and last - 3 <= e[0] < last for e in r['ev'])
    tab[(msg, r['verdict'], r.get('fail'))] += 1
    tasks[r['task']][(msg, r['verdict'])] += 1
for k, v in sorted(tab.items(), key=lambda kv: -kv[1]): print(k, v)
print('decline tasks with a passing decline:')
for t, c in tasks.items():
    if any(k[1] == 'passed' for k in c): print('  ', t, dict(c))
