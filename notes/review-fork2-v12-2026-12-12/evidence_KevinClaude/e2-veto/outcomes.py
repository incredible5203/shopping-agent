import sys; sys.dont_write_bytecode = True
import os, json, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine51 as E
eps = pickle.load(open('eps51.pkl', 'rb'))
R = [json.loads(l) for l in open('replay51.jsonl')]
acc = collections.defaultdict(set)
for r in R:
    if r['ver'] == 'v12' and r['rs'] == 'RS1':
        for l in r['cart']: acc[r['task']].add(l)
pickle.dump(dict(acc), open('accepted51.pkl', 'wb'))
tasks = sys.argv[1].split(',')
for t in tasks:
    print('==', t, 'accepted listings', sorted(acc[t]))
    for e in eps:
        if e['task'] != t or e['agent'] not in ('train', 'sasu_v8'): continue
        b = e['body']; calls = E.calls_of(b)
        ends = [(c['step'], c['role'], E.ok_finish(c['obs'])) for c in calls if c['role'] in ('buy', 'refuse')]
        k = len(calls)
        final_cart = E.cart_at(calls, k)
        carted = set()
        for j in range(1, k + 1):
            carted |= set(E.cart_at(calls, j))
        print(f"   {e['agent']:8s} run{e['run']} val {e['val'][:8]} {('PASS' if b['passed'] else 'FAIL'):4s} {b['termination_code']:12s} cat={b['failure_category']} steps={b['step_count']} ends={ends} final_cart={final_cart} accepted_carted={sorted(carted & acc[t])}")
