import sys; sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/cw/beh")
"""Condensed timeline of the three agents' runs on given tasks.
Usage: python3 -I -B tl.py RUNS.pkl TASK [TASK ...] [--agents A B] [--w N]"""
import json, re
from common import *
args = sys.argv[1:]
w = 160
if '--w' in args:
    i = args.index('--w'); w = int(args[i + 1]); del args[i:i + 2]
agents = AG
if '--agents' in args:
    i = args.index('--agents'); agents = args[i + 1:]; args = args[:i]
path, tasks = args[0], args[1:]
runs, by_task, vocab, spread, held, shape, accepted = prepare(path)
PID = re.compile(r'p-[0-9a-f]{12}')


def short_obs(role, obs):
    s = json.dumps(obs, ensure_ascii=False)
    if role in ('search',):
        ids = PID.findall(s)
        return f'{len(set(ids))} ids'
    return s[:w]


for t in tasks:
    print('=' * 120)
    print(t, shape[t], 'held', sorted(held[t]), 'accepted', sorted(accepted[t]), 'field pass', f"{sum(r['passed'] for r in by_task[t])}/{len(by_task[t])}")
    for r in by_task[t]:
        if r['agent'] not in agents: continue
        print(f"--- {r['agent']} [{r['validator'][:6]}] passed={r['passed']} cat={r['category']} end={r['termination']} steps={r['steps']} order={sorted(r['order'])} cart={r['cart']} heard={sorted(r['heard'])}")
        mi = 0; lastq = None
        for role, name, a, obs, msg, rep in r['calls']:
            if role == 'message':
                k = r['classes'][mi] if mi < len(r['classes']) else '?'
                mi += 1
                print(f"   MSG  {str(msg)[:w]}")
                print(f"     <- [{k}] {str(rep)[:w]}")
                lastq = None
            elif role == 'search':
                q = json.dumps(a, ensure_ascii=False)
                print(f"   FIND {q[:110]} -> {short_obs(role, obs)}")
            elif role in ('view', 'compare'):
                print(f"   {role.upper()[:4]} {' '.join(PID.findall(json.dumps(a)))}")
            else:
                print(f"   {role.upper()} {name} {json.dumps(a, ensure_ascii=False)[:120]} -> {json.dumps(obs, ensure_ascii=False)[:w]}")
