"""Benefit side of v12's veto at an agent's own executed checkouts on FAILED runs: the cart holds a line v12 holds
(OWN requirements); what v12 does there (swap target class, hold/decline). A swap to an accepted listing is a possible
gain (the rest of the order must also be right). Same offline machinery as sim_own.py."""
import sys; sys.dont_write_bytecode = True
import os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
RACE = int(sys.argv[1]); FILE = sys.argv[2]
os.environ['RACE'] = str(RACE)
sys.argv = [sys.argv[0], str(RACE), FILE]
import sim_own as O
R = [json.loads(l) for l in open(FILE)]
for r in R:
    if r['role'] != 'buy' or not r['ok'] or not r.get('gate') or r['passed']: continue
    g = r['gate']['OWN']
    rl = g['ruled_lines_read'] if isinstance(g['ruled_lines_read'], list) else []
    if not rl: continue
    left = g['left']
    other_acc = [l for l in r['cart'] if g['lines'][l]['accepted']]
    a = O.room(r, left) if left > 3 else '-'
    b = O.late(r, left) if left <= 4 else '-'
    print(f"race {RACE} {r['agent']} {r['task']} run{r['run']} {r['val']} FAIL({r['category']}) checkout@{r['step']} left={left} held={[(x[0], x[2]) for x in rl]} accepted lines in cart={other_acc} -> room={a} late={b}")
