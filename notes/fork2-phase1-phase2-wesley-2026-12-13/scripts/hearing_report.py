"""Hearing in the prototype experiments: held-back needs heard, per cell and arm, paired on cell, seed, task and need.

Reads run folders CELL-ARM-sSEED (made by run_cell.sh) under the root given. A need counts as heard when a reply
is one of the task's recorded reveal texts for it or states its value. Per cell and arm: needs heard of needs,
episodes passed, the kinds of reply the shopper gave (the replica's own log), questions asked again, one-property
questions. Then each arm against the first arm: needs heard by one and not the other.

usage: python3 -I -B hearing_report.py RUN_ROOT ARM [ARM ...]      (the first arm is the reference)
"""
import collections
import glob
import json
import math
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r20_replica_world as RW  # noqa: E402

root, arms = sys.argv[1].rstrip('/'), sys.argv[2:]
STORE = RW.Store.get()
rows = {}
for run in sorted(glob.glob(root + '/*-s[0-9]*')):
    if not os.path.isdir(run) or not os.path.exists(run + '/episodes.jsonl'):
        continue
    cell, arm, seed = os.path.basename(run).rsplit('-', 2)
    if arm not in arms:
        continue
    for line in open(run + '/episodes.jsonl'):
        ep = json.loads(line)
        task = ep['task']
        wp = f"{run}/worlds/{ep['slot']}-{task}.json"
        if not os.path.exists(wp) or '+' in task:
            continue
        w = json.load(open(wp))
        trace = [e for e in json.load(open(f"{run}/events/{ep['slot']}-{task}.json")) if isinstance(e, dict)]
        kinds = collections.Counter(e.get('kind') for e in trace)
        needs = STORE.tasks[task].get('hidden_needs') or []
        heard = {}
        for need in needs:
            texts = {need.get('reveal', '')} | set((need.get('reveals') or {}).keys())
            value = str(need.get('value') or '').lower()
            heard[need['field']] = any(r in texts or (value and value in str(r).lower()) for r in w.get('replies') or [])
        log = collections.Counter(e.get('kind') for e in w.get('shopper_log') or [])
        singles = sum(1 for q in w.get('messages') or [] if len(RW.listed_properties(q)) <= 1)
        rows[(cell, arm, seed, task)] = dict(heard=heard, correct=bool(ep['verdict'].get('correct')), category=ep['verdict'].get('category'), log=log, msgs=len(w.get('messages') or []),
                                             again=kinds['ask_again'], single_mode=kinds['single_asks'], singles=singles, soft=kinds['soft_crash'], cost=ep.get('cost_usd') or 0.0)
cells = sorted({k[0] for k in rows})
print(f'episodes {len(rows)}; soft crashes {sum(r["soft"] for r in rows.values())}')
print('\ncell   arm     episodes   needs heard          passed     messages   replies: reveal-kind / pacing / confused / other   asked again   one-property questions   cost')
for cell in cells + ['ALL']:
    for arm in arms:
        rs = [r for k, r in rows.items() if (cell == 'ALL' or k[0] == cell) and k[1] == arm]
        if not rs:
            continue
        n = sum(len(r['heard']) for r in rs)
        h = sum(sum(r['heard'].values()) for r in rs)
        log = sum((r['log'] for r in rs), collections.Counter())
        tot = max(sum(log.values()), 1)
        rev = log['hidden_need'] + log['recorded']
        print(f"{cell:5s}  {arm:6s}  {len(rs):5d}      {h:3d} of {n:3d} ({h / max(n, 1):4.0%})     {sum(r['correct'] for r in rs):3d} ({sum(r['correct'] for r in rs) / len(rs):4.0%})    {sum(r['msgs'] for r in rs) / len(rs):4.2f}"
              f"        {rev / tot:4.0%} / {log['pacing'] / tot:4.0%} / {log['confused'] / tot:4.0%} / {(tot - rev - log['pacing'] - log['confused']) / tot:4.0%}                {sum(r['again'] for r in rs):3d}            {sum(r['singles'] for r in rs) / max(sum(r['msgs'] for r in rs), 1):4.0%}             {sum(r['cost'] for r in rs) / len(rs):.4f}")
ref = arms[0]
print(f'\neach arm against {ref}: the same cell, seed, task and need')
for arm in arms[1:]:
    for group, pick in (('each cell', None), ('all cells', lambda c: True)):
        for cell in (cells if pick is None else ['ALL']):
            win = loss = both = pw = pl = pairs = 0
            for (c, a, seed, task), r in rows.items():
                if a != arm or (cell != 'ALL' and c != cell):
                    continue
                o = rows.get((c, ref, seed, task))
                if not o:
                    continue
                pairs += 1
                pw += r['correct'] and not o['correct']
                pl += o['correct'] and not r['correct']
                for field, got in r['heard'].items():
                    both += 1
                    win += got and not o['heard'].get(field, False)
                    loss += o['heard'].get(field, False) and not got
            if not pairs:
                continue
            z = (win - loss) / math.sqrt(win + loss) if win + loss else 0.0
            print(f"   {arm:6s} {cell:5s}: needs paired {both:3d}; heard by {arm} only {win:3d}, by {ref} only {loss:3d}; net {win - loss:+3d}; z = {z:+.2f}   | episodes paired {pairs}: passed by {arm} only {pw}, by {ref} only {pl}")
