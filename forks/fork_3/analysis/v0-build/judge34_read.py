"""Judges 3 and 4 of fork_3 v0, read from the paired runs (fork3-plan.md, section 7).

The root holds run folders CELL-ARM-s0 for XING v2 unmodified (`xing2`, M0's runs, linked) and fork_3 v0 (`f3v0`).
Per cell: episodes, passes (one-item) or goals correct (baskets), the episodes that differ between the arms, cost.
Then the guard's bars on v0: no episode above the ceiling, and on the long baskets which model planned, the steps
left and whether the loop's end came while the episode still had money. Then the episodes the plan names to be read
one by one. Nothing is run; the run folders are read.

usage: python3 -I -B judge34_read.py ROOT
"""
import collections
import glob
import json
import math
import os
import sys

root = sys.argv[1].rstrip('/')
CEILING = (5.0 - 0.0067 * 90) / 90
HEAVY = 'anthropic/claude-sonnet-5.5'
NAMED = [('A', 't-19e695ad40'), ('A', 't-43bc201724'), ('B', 't-43bc201724'), ('C', 't-19e695ad40'), ('C', 't-43bc201724'),
         ('D', 't-19e695ad40'), ('D', 't-43bc201724'), ('A', 't-a9bf915ffc'), ('B', 't-a9bf915ffc'), ('B', 't-b47de9595e'),
         ('C', 't-a9bf915ffc'), ('D', 't-32cbbe307e'), ('D', 't-a9bf915ffc'), ('C', 't-6fd2a792df'), ('D', 't-6fd2a792df'),
         ('K2', 't-cfa0144fb0+t-dea5de2a48'), ('K3', 't-a38af7fbd2+t-a9bf915ffc+t-cfa0144fb0')]


def episodes(cell, arm):
    path = os.path.join(root, f'{cell}-{arm}-s0', 'episodes.jsonl')
    out = {}
    if not os.path.exists(path):
        return out
    for line in open(path):
        e = json.loads(line)
        v = e.get('verdict') or {}
        parts = [p for d in (v.get('details') if isinstance(v.get('details'), list) else []) if isinstance(d, dict) for p in d.get('parts') or []]
        goals = sum(p.get('category') == 'correct' for p in parts) if parts else None
        out[e['task']] = dict(cat=v.get('category'), passed=v.get('category') == 'correct', goals=goals, n=len(parts) or 1,
                              cost=e.get('cost_usd') or 0.0, steps=len(e.get('world_calls') or []), declined=bool(e.get('declines')),
                              seconds=e.get('wall_seconds'), error=e.get('error'), hung=e.get('hung'))
    return out


def calls(cell, arm):
    path = os.path.join(root, f'{cell}-{arm}-s0', 'calls.jsonl')
    by = collections.defaultdict(list)
    if os.path.exists(path):
        for line in open(path):
            r = json.loads(line)
            by[r['episode'].split(':', 1)[1]].append(r)
    return by


def plan_model(rows):
    for r in rows:
        msgs = (r.get('request') or {}).get('messages') or []
        text = json.dumps(msgs[:1])[:400]
        if 'You choose the questions a shopping agent' in text:
            return 'heavy' if r.get('model') == HEAVY else 'light'
    return 'none'


def main():
    print(f'root {root}; ceiling ${CEILING:.4f}')
    tot = collections.Counter()
    worst = []
    for cell in ('A', 'B', 'C', 'D', 'K2', 'K3', 'K4', 'K5'):
        x, f = episodes(cell, 'xing2'), episodes(cell, 'f3v0')
        if not f:
            print(f'{cell}: no f3v0 run')
            continue
        tasks = sorted(set(x) & set(f))
        basket = cell.startswith('K')
        if basket:
            gx, gf = sum(x[t]['goals'] or 0 for t in tasks), sum(f[t]['goals'] or 0 for t in tasks)
            n = sum(f[t]['n'] for t in tasks)
            wins = sum((f[t]['goals'] or 0) > (x[t]['goals'] or 0) for t in tasks)
            losses = sum((f[t]['goals'] or 0) < (x[t]['goals'] or 0) for t in tasks)
            print(f'{cell}: {len(tasks)} baskets; goals correct xing2 {gx} / f3v0 {gf} of {n}; complete {sum(x[t]["passed"] for t in tasks)} / {sum(f[t]["passed"] for t in tasks)}; '
                  f'baskets f3v0 better {wins}, worse {losses}; declined {sum(x[t]["declined"] for t in tasks)} / {sum(f[t]["declined"] for t in tasks)}; '
                  f'mean cost ${sum(x[t]["cost"] for t in tasks)/len(tasks):.4f} / ${sum(f[t]["cost"] for t in tasks)/len(tasks):.4f}')
            tot['basket_wins'] += wins
            tot['basket_losses'] += losses
        else:
            px, pf = sum(x[t]['passed'] for t in tasks), sum(f[t]['passed'] for t in tasks)
            wins = sum(f[t]['passed'] and not x[t]['passed'] for t in tasks)
            losses = sum(x[t]['passed'] and not f[t]['passed'] for t in tasks)
            z = (wins - losses) / math.sqrt(wins + losses) if wins + losses else 0.0
            print(f'{cell}: {len(tasks)} tasks; passed xing2 {px} / f3v0 {pf}; f3v0 only {wins}, xing2 only {losses} (z {z:+.2f}); '
                  f'mean cost ${sum(x[t]["cost"] for t in tasks)/len(tasks):.4f} / ${sum(f[t]["cost"] for t in tasks)/len(tasks):.4f}')
            tot['wins'] += wins
            tot['losses'] += losses
        for t in tasks:
            if x[t]['cat'] != f[t]['cat'] or (basket and x[t]['goals'] != f[t]['goals']):
                print(f'     {t}: xing2 {x[t]["cat"]}{" " + str(x[t]["goals"]) + "/" + str(x[t]["n"]) if basket else ""} -> f3v0 {f[t]["cat"]}{" " + str(f[t]["goals"]) + "/" + str(f[t]["n"]) if basket else ""}')
        for t in f:
            worst.append((f[t]['cost'], cell, t))
            if f[t]['error'] or f[t]['hung']:
                print(f'     ERROR or HUNG in f3v0: {t} {f[t]["error"]} {f[t]["hung"]}')
    z = (tot['wins'] - tot['losses']) / math.sqrt(tot['wins'] + tot['losses']) if tot['wins'] + tot['losses'] else 0.0
    print(f'one-item cells together: f3v0 only {tot["wins"]}, xing2 only {tot["losses"]} (z {z:+.2f}); baskets better {tot["basket_wins"]}, worse {tot["basket_losses"]}')
    worst.sort(reverse=True)
    above = [w for w in worst if w[0] > CEILING]
    print(f'f3v0 episodes above the ceiling: {len(above)} {above[:5]}; dearest {worst[:3]}')

    print('\nthe long baskets (judge 4): which model planned, steps used, seconds, spend')
    for cell in ('K3', 'K4', 'K5'):
        for arm in ('xing2', 'f3v0'):
            eps, by = episodes(cell, arm), calls(cell, arm)
            for t in sorted(eps):
                e = eps[t]
                print(f'   {cell} {arm:5s} plan {plan_model(by.get(t, [])):5s} goals {e["goals"]}/{e["n"]} {"complete" if e["passed"] else "":8s} steps {e["steps"]:3d} '
                      f'seconds {e["seconds"]} spend ${e["cost"]:.4f} {"declined" if e["declined"] else ""}')

    print('\nthe episodes the plan names, one by one (M0 xing2 -> f3v0)')
    for cell, t in NAMED:
        x, f = episodes(cell, 'xing2').get(t), episodes(cell, 'f3v0').get(t)
        if x and f:
            print(f'   {cell:3s} {t:45s} {x["cat"]} ${x["cost"]:.4f} -> {f["cat"]} ${f["cost"]:.4f}')


if __name__ == '__main__':
    main()
