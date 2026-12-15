"""The raw price fields of a refused line before the refusal and on its later re-reads, for a few refusals per race.

For the review of the v22 plan draft (a check of stock_reread.py's price directions). For the first refusals of each
race given whose messages carry R3's price ground, it prints the refusal's messages and, for the refused line, every
observation fragment that names it before and after the refusal, cut around the line's id. Read only; the builder's v21
replay folders.

usage: python3 -I -B price_check.py REPO_ROOT WORK_ROOT RACE [RACE ...] [--n N]
"""
import json
import os
import pickle
import runpy
import sys

sys.dont_write_bytecode = True
n_show = int(sys.argv[sys.argv.index('--n') + 1]) if '--n' in sys.argv else 3
args = [a for i, a in enumerate(sys.argv) if a != '--n' and (i == 0 or sys.argv[i - 1] != '--n')]
root, work_root = args[1], args[2]
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/v21-instruments/replay'))
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import engine51 as E  # noqa: E402
import roles_v21 as R  # noqa: E402

_argv = sys.argv
sys.argv = ['r3', root, work_root]
ground = runpy.run_path(os.path.join(root, 'forks/fork_2/analysis/v21-instruments/r3_checkout_events.py'), run_name='r3lib')['ground']
sys.argv = _argv


def around(text, key, width=170):
    i = text.find(key)
    return text[max(0, i - 40):i + width] if i >= 0 else ''


for race in [int(r) for r in args[3:]]:
    work = os.path.join(work_root, f'v21-replay{race}')
    eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
    R.load(E, os.path.join(work, f'roles{race}.json'))
    shown = 0
    for e in eps:
        b = e['body']
        if not b or shown >= n_show:
            continue
        calls = E.calls_of(b)
        for k, c in enumerate(calls):
            if c['role'] != 'buy' or R.classify(E, c['obs']) != 'refused':
                continue
            o = E.unwrap(c['obs'])
            texts = [t for t in (o.get('refusal') or []) if isinstance(t, str)] if isinstance(o, dict) else []
            if 'price' not in {ground(t) for t in texts}:
                continue
            cart = E.cart_at(calls, k)
            if len(cart) != 1:
                continue
            line = next(iter(cart))
            before = [j for j in range(k) if calls[j]['obs'] is not None and line in json.dumps(calls[j]['obs'])]
            after = [j for j in range(k + 1, len(calls)) if calls[j]['obs'] is not None and line in json.dumps(calls[j]['obs'])]
            if not after:
                continue
            shown += 1
            print(f'race {race} {b["task_id"]} {e["agent"]} run {e["run"]}: refused at call {k}; messages {texts}')
            for j in before[-1:]:
                print(f'   before (call {j}, {calls[j]["tool"]}): {around(json.dumps(calls[j]["obs"], ensure_ascii=False), line)}')
            for j in after[:2]:
                print(f'   after  (call {j}, {calls[j]["tool"]}): {around(json.dumps(calls[j]["obs"], ensure_ascii=False), line)}')
            break
    del eps
