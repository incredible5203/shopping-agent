"""Races 50-52: runs whose last end call is a decline; passes, and whether a shopper message came within the 3 steps
before it, split by pass/fail category. Shows whether any correct decline exists and whether passing declines
sent a decline-time message (a sign of an end-stage process step)."""
import sys, pickle, collections
sys.dont_write_bytecode = True
ASK = {'message', 'BuyerSay', 'ask_shopper', 'say', 'userSay', 'sayBuyer', 'buyerMessage', 'MessageBuyer'}
DECL = {'refuse', 'abstainOrder', 'orderStandDown', 'passOrder', 'refuseNow', 'RefuseNow', 'pass_request'}
ENDS = DECL | {'finalize_order', 'finalizeOrder', 'finalizeNow', 'buyItem', 'buy', 'OrderItem', 'order_item', 'TaskWrapUp', 'order_end'}
def is_decline(e):
    a = e[2] or {}
    return e[1] in DECL or (e[1] == 'TaskWrapUp' and a.get('LookupUsing') == 'no_order') or (e[1] == 'order_end' and a.get('lookup_using') == 'pass')
for path in sys.argv[1:]:
    runs = pickle.load(open(path, 'rb'))['runs']
    tab = collections.Counter(); passing_tasks = collections.defaultdict(collections.Counter)
    for r in runs:
        ends = [e for e in r['ev'] if e[1] in ENDS]
        if not ends or not is_decline(ends[-1]): continue
        last = ends[-1][0]
        msg = any(e[1] in ASK and last - 3 <= e[0] < last for e in r['ev'])
        tab[(r['verdict'], r.get('fail'), 'msg<=3 before' if msg else 'no msg')] += 1
        if r['verdict'] == 'passed': passing_tasks[r['task']]['msg' if msg else 'nomsg'] += 1
    print('==', path.split('/')[-1])
    for k, v in sorted(tab.items(), key=lambda kv: -kv[1]): print('  ', k, v)
    print('   tasks with a passing decline:', len(passing_tasks), dict(passing_tasks))
