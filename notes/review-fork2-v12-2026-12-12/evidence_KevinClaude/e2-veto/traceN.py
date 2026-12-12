"""Condensed timeline of one race episode: step, tool, args, observation summary, messages and replies."""
import sys; sys.dont_write_bytecode = True
import os, json, pickle, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine51 as E
eps = pickle.load(open(sys.argv[6] if len(sys.argv) > 6 else 'eps51.pkl', 'rb'))
task, agent, run = sys.argv[1], sys.argv[2], int(sys.argv[3])
start = int(sys.argv[4]) if len(sys.argv) > 4 else 0
W = int(sys.argv[5]) if len(sys.argv) > 5 else 400
e = [x for x in eps if x['task'] == task and x['agent'] == agent and x['run'] == run][0]
b = e['body']
print(task, agent, run, e['val'][:8], 'passed', b['passed'], b['termination_code'], b['failure_category'], 'steps', b['step_count'])
calls = E.calls_of(b)
for j, c in enumerate(calls):
    if c['step'] < start: continue
    o = c['obs']
    print(f"[{c['step']}] {c['tool']}({json.dumps(c['args'])[:200]}) -> {json.dumps(o)[:W]}")
    if c['reply']: print('      SHOPPER:', c['reply'][:400])
    if c['role'] in ('cart', 'cart_view', 'buy', 'refuse'):
        print('      cart after:', E.cart_at(calls, j + 1))
