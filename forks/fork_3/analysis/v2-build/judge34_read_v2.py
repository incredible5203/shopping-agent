"""Judges 3 and 4 of fork_3 v2 (build-log-agent-v2.md), read from the paired runs: v1's judge34_read_v1.py with v1
as a fourth arm, and the bars of v2 (the light plan's effort and seconds; declined baskets with an empty cart).

The root holds run folders CELL-ARM-s0 for XING v2 unmodified (`xing2`, M0's runs), fork_3 v0 (`f3v0`), v1 (`f3v1`)
and v2 (`f3v2`), linked. Per cell, v2 is paired with XING v2, v0 and v1: passes (one-item) or goals correct
(baskets), the tasks that differ, cost. Then the bars: episodes above the ceiling; every question-plan call, by model, effort,
finish reason and whether it returned a plan; on the long baskets steps, seconds and spend. Nothing is run.

usage: python3 -I -B judge34_read_v2.py ROOT
"""
import collections
import json
import math
import os
import sys

root = sys.argv[1].rstrip('/')
CEILING = (5.0 - 0.0067 * 90) / 90
HEAVY = 'anthropic/claude-sonnet-5.5'
PLAN_HEAD = 'You choose the questions a shopping agent'
NEW = 'f3v2'


def episodes(cell, arm):
    path = os.path.join(root, f'{cell}-{arm}-s0', 'episodes.jsonl')
    out = {}
    if not os.path.exists(path):
        return out
    for line in open(path):
        e = json.loads(line)
        if 'task' not in e:
            continue
        v = e.get('verdict') or {}
        parts = [p for d in (v.get('details') if isinstance(v.get('details'), list) else []) if isinstance(d, dict) for p in d.get('parts') or []]
        goals = sum(p.get('category') == 'correct' for p in parts) if parts else None
        out[e['task']] = dict(cat=v.get('category'), passed=v.get('category') == 'correct', goals=goals, n=len(parts) or 1,
                              cost=e.get('cost_usd') or 0.0, steps=len(e.get('world_calls') or []), declined=bool(e.get('declines')),
                              seconds=e.get('wall_seconds'), error=e.get('error'), hung=e.get('hung'),
                              covered=next((d.get('items_covered') for d in (v.get('details') if isinstance(v.get('details'), list) else []) if isinstance(d, dict)), None))
    return out


def calls(cell, arm):
    path = os.path.join(root, f'{cell}-{arm}-s0', 'calls.jsonl')
    by = collections.defaultdict(list)
    if os.path.exists(path):
        for line in open(path):
            r = json.loads(line)
            by[r['episode'].split(':', 1)[1]].append(r)
    return by


def plans(rows):
    out = []
    for r in rows:
        req = r.get('request') or {}
        if PLAN_HEAD not in json.dumps((req.get('messages') or [])[:1])[:400]:
            continue
        ch = ((r.get('response') or {}).get('choices') or [{}])[0]
        text = ((ch.get('message') or {}).get('content') or '').strip()
        out.append(dict(model='heavy' if r.get('model') == HEAVY else 'light', effort=(req.get('reasoning') or {}).get('effort'),
                        finish=ch.get('finish_reason'), plan='"ask"' in text, chars=len(text), seconds=r.get('elapsed'), cost=r.get('cost')))
    return out


def pair(cell, base, label, tot):
    x, f = episodes(cell, base), episodes(cell, NEW)
    tasks = sorted(set(x) & set(f))
    if not tasks:
        return
    if cell.startswith('K'):
        gx, gf = sum(x[t]['goals'] or 0 for t in tasks), sum(f[t]['goals'] or 0 for t in tasks)
        n = sum(f[t]['n'] for t in tasks)
        wins = sum((f[t]['goals'] or 0) > (x[t]['goals'] or 0) for t in tasks)
        losses = sum((f[t]['goals'] or 0) < (x[t]['goals'] or 0) for t in tasks)
        print(f'   v2 against {label:6s}: goals {gx} -> {gf} of {n}; complete {sum(x[t]["passed"] for t in tasks)} -> {sum(f[t]["passed"] for t in tasks)}; '
              f'baskets better {wins}, worse {losses}; mean cost ${sum(x[t]["cost"] for t in tasks)/len(tasks):.4f} -> ${sum(f[t]["cost"] for t in tasks)/len(tasks):.4f}')
        tot[label, 'goals'] += gf - gx
    else:
        px, pf = sum(x[t]['passed'] for t in tasks), sum(f[t]['passed'] for t in tasks)
        wins = sum(f[t]['passed'] and not x[t]['passed'] for t in tasks)
        losses = sum(x[t]['passed'] and not f[t]['passed'] for t in tasks)
        z = (wins - losses) / math.sqrt(wins + losses) if wins + losses else 0.0
        print(f'   v2 against {label:6s}: passed {px} -> {pf} of {len(tasks)}; v2 only {wins}, {label} only {losses} (z {z:+.2f}); '
              f'mean cost ${sum(x[t]["cost"] for t in tasks)/len(tasks):.4f} -> ${sum(f[t]["cost"] for t in tasks)/len(tasks):.4f}')
        tot[label, 'wins'] += wins
        tot[label, 'losses'] += losses
        tot[label, 'base'] += px
        tot[label, 'new'] += pf


def main():
    print(f'root {root}; ceiling ${CEILING:.4f}')
    tot = collections.Counter()
    worst, problems = [], []
    for cell in ('A', 'B', 'C', 'D', 'K2', 'K3', 'K4', 'K5'):
        f = episodes(cell, NEW)
        if not f:
            print(f'{cell}: no {NEW} run')
            continue
        print(f'{cell}: {len(f)} episodes of v2')
        pair(cell, 'xing2', 'XING v2', tot)
        pair(cell, 'f3v0', 'v0', tot)
        pair(cell, 'f3v1', 'v1', tot)
        for t, e in f.items():
            worst.append((round(e['cost'], 6), cell, t))
            if e['error'] or e['hung']:
                problems.append((cell, t, e['error'], e['hung']))
    for label in ('XING v2', 'v0', 'v1'):
        w, l = tot[label, 'wins'], tot[label, 'losses']
        z = (w - l) / math.sqrt(w + l) if w + l else 0.0
        print(f'one-item cells together, v2 against {label}: {tot[label, "base"]} -> {tot[label, "new"]} of 120; v2 only {w}, {label} only {l} (z {z:+.2f}); basket goals {tot[label, "goals"]:+d}')
    worst.sort(reverse=True)
    print(f'v2 episodes above the ceiling: {[w for w in worst if w[0] > CEILING]}; dearest {worst[:3]}')
    print(f'errors or hangs: {problems}')

    print('\nquestion-plan calls of v2, by cell: model, effort, finish, plan returned')
    for cell in ('A', 'B', 'C', 'D', 'K2', 'K3', 'K4', 'K5'):
        rows = [p for t, rs in calls(cell, NEW).items() for p in plans(rs)]
        if not rows:
            continue
        kinds = collections.Counter((p['model'], p['effort'], p['finish'], p['plan']) for p in rows)
        print(f'   {cell}: {len(rows)} calls; ' + '; '.join(f'{m} effort {e} finish {fi} plan {pl}: {c}' for (m, e, fi, pl), c in sorted(kinds.items(), key=str)))
        for p in rows:
            if p['model'] == 'light':
                flag = '' if p['effort'] == 'low' and p['plan'] and (p['seconds'] or 0) <= 20 else '   <- FAILS the light-plan bar'
                print(f'      light plan: effort {p["effort"]}, finish {p["finish"]}, plan {p["plan"]}, {p["chars"]} chars, {p["seconds"]} s, ${p["cost"]:.4f}{flag}')
    print('\nbaskets declined, by arm (items covered at the end; spend)')
    for cell in ('K2', 'K3', 'K4', 'K5'):
        for arm in ('xing2', 'f3v0', 'f3v1', NEW):
            for t, e in sorted(episodes(cell, arm).items()):
                if e['declined']:
                    print(f'   {cell} {arm:5s} {t[:60]:60s} covered {e["covered"]}, spend ${e["cost"]:.4f}, steps {e["steps"]}')
    print('\nthe long baskets: which model planned, goals, steps, seconds, spend (XING v2 / v0 / v1)')
    for cell in ('K3', 'K4', 'K5'):
        for arm in ('xing2', 'f3v0', 'f3v1', NEW):
            eps, by = episodes(cell, arm), calls(cell, arm)
            for t in sorted(eps):
                e = eps[t]
                ps = plans(by.get(t, []))
                pm = ps[0]['model'] + ('' if ps[0]['plan'] else '(empty)') if ps else 'none'
                print(f'   {cell} {arm:5s} plan {pm:12s} goals {e["goals"]}/{e["n"]} {"complete" if e["passed"] else "":8s} steps {e["steps"]:3d} '
                      f'seconds {e["seconds"]} spend ${e["cost"]:.4f} {"declined" if e["declined"] else ""}')


if __name__ == '__main__':
    main()
