"""Judges J3 and J4 of fork_3 v5 (build-log-agent-v5.md), read as registered, from the saved runs. Nothing is run.

The race's measure: one-item passes (cells A-D) and complete baskets (K2-K5), of 153, for v5 against v4's own runs of
the same cells and seed. Then the binding bars: errors and hangs, episodes over 300 seconds, episodes above the
ceiling by more than their last call's cost, and orders after a refused cart write or after a gate's "not yet". Then
the reported measures: goals correct, declined baskets with what their carts held, held-back needs heard, the K4
basket t-b47de9595e+..., and code-made orders on tasks with an exclusion.

usage: python3 -I -B judge34_read_v5.py V5_ROOT V4_ROOT
"""
import collections
import glob
import gzip
import json
import math
import os
import re
import sys

v4_root, v3_root = (p.rstrip('/') for p in sys.argv[1:3])
CEILING = (5.0 - 0.0067 * 90) / 90
CELLS = ['A', 'B', 'C', 'D', 'K2', 'K3', 'K4', 'K5']
EXPECTED = {'A': 30, 'B': 30, 'C': 30, 'D': 30, 'K2': 13, 'K3': 9, 'K4': 6, 'K5': 5}
TASKS = json.load(gzip.open('/work/_tensor/oro/private/oro/notes/qualifying-replica/data/tasks.json.gz', 'rt'))
SKU = re.compile(r'p-[0-9a-f]{12}')
FAIL = re.compile(r'error|fail|refus|reject|denied|invalid', re.I)
GATE_HEAD = 'A shopping agent is about to'


def run_dir(root, cell, arm):
    return os.path.join(root, f'{cell}-{arm}-s0')


def episodes(root, cell, arm):
    path = os.path.join(run_dir(root, cell, arm), 'episodes.jsonl')
    return [json.loads(line) for line in open(path)] if os.path.exists(path) else []


def calls(root, cell, arm):
    path = os.path.join(run_dir(root, cell, arm), 'calls.jsonl')
    out = collections.defaultdict(list)
    if os.path.exists(path):
        for line in open(path):
            row = json.loads(line)
            out[row['episode']].append(row)
    return out


def world(root, cell, arm, task):
    path = os.path.join(run_dir(root, cell, arm), 'worlds', f'X0-{task}.json')
    return json.load(open(path)) if os.path.exists(path) else {}


def parts(e):
    v = e.get('verdict') or {}
    if '+' not in e['task']:
        return {e['task']: v.get('category')}
    d = (v.get('details') or [{}])[0]
    got = {p['task']: p['category'] for p in d.get('parts') or []}
    return got or dict.fromkeys(e['task'].split('+'), 'declined')


def content(row):
    return str(((row.get('response') or {}).get('choices') or [{}])[0].get('message', {}).get('content'))


def race_count(root, arm):
    one = sum(bool((e.get('verdict') or {}).get('correct')) for c in 'ABCD' for e in episodes(root, c, arm))
    whole = sum(bool((e.get('verdict') or {}).get('correct')) for c in ('K2', 'K3', 'K4', 'K5') for e in episodes(root, c, arm))
    return one, whole


def heard(w, task):
    replies = ' '.join(str(r) for r in w.get('replies') or []).lower()
    out = 0
    for need in TASKS[task].get('hidden_needs') or []:
        values = {str(need.get('value') or '')} | set((need.get('value_variants') or {}).keys())
        out += any(v and re.search(r'\b' + re.escape(v.lower()) + r'\b', replies) for v in values)
    return out


def main():
    print(f'v4 root {v4_root}; v3 root {v3_root}; ceiling ${CEILING:.6f}')
    print('\n== The race measure: one-item passes and complete baskets, of 153')
    for arm, root in (('f3v4', v3_root), ('f3v5', v4_root)):
        one, whole = race_count(root, arm)
        print(f'   {arm}: one-item {one} of 120, complete baskets {whole} of 33, together {one + whole} of 153')
    one, whole = race_count(v4_root, 'f3v5')
    print(f'   BAR (binding): at least 103 of 153 -> {"PASS" if one + whole >= 103 else "FAIL"} ({one + whole})')

    print('\n== Per cell, v4 against v3 (one-item: passes, judged pairs; baskets: complete and goals correct)')
    for cell in CELLS:
        a = {e['task']: e for e in episodes(v3_root, cell, 'f3v4')}
        b = {e['task']: e for e in episodes(v4_root, cell, 'f3v5')}
        if cell in 'ABCD':
            wins = sum(1 for t in b if t in a and (b[t]['verdict'] or {}).get('correct') and not (a[t]['verdict'] or {}).get('correct')
                       and 'unjudged' not in (b[t]['verdict']['category'], a[t]['verdict']['category']))
            losses = sum(1 for t in b if t in a and (a[t]['verdict'] or {}).get('correct') and not (b[t]['verdict'] or {}).get('correct')
                         and 'unjudged' not in (b[t]['verdict']['category'], a[t]['verdict']['category']))
            z = (wins - losses) / math.sqrt(wins + losses) if wins + losses else 0.0
            unj = sum(e['verdict']['category'] == 'unjudged' for e in b.values())
            print(f'   {cell}: v3 {sum(bool(e["verdict"]["correct"]) for e in a.values())}, v4 {sum(bool(e["verdict"]["correct"]) for e in b.values())} of {len(b)};'
                  f' judged pairs v4 wins {wins}, losses {losses}, z {z:+.2f}; v4 unjudged {unj}')
        else:
            goals = lambda es: sum(sum(c == 'correct' for c in parts(e).values()) for e in es.values())
            total = sum(len(t.split('+')) for t in b)
            print(f'   {cell}: complete v3 {sum(bool(e["verdict"]["correct"]) for e in a.values())}, v4 {sum(bool(e["verdict"]["correct"]) for e in b.values())} of {len(b)};'
                  f' goals v3 {goals(a)}, v4 {goals(b)} of {total}')

    print('\n== Binding bars')
    bad = []
    for cell in CELLS:
        es = episodes(v4_root, cell, 'f3v5')
        if len(es) != EXPECTED[cell]:
            bad.append(f'{cell}: {len(es)} episodes of {EXPECTED[cell]}')
        for e in es:
            if e.get('error') or e.get('hung'):
                bad.append(f'{cell} {e["task"][:30]}: error {e.get("error")!r} hung {e.get("hung")}')
    print(f'   errors, hangs, missing episodes: {bad or "none"}')
    slow = [(c, e['task'][:30], e['wall_seconds']) for c in CELLS for e in episodes(v4_root, c, 'f3v5') if float(e.get('wall_seconds') or 0) > 300]
    print(f'   episodes over 300 s: {slow or "none"}')
    over = []
    for cell in CELLS:
        cs = calls(v4_root, cell, 'f3v5')
        for e in episodes(v4_root, cell, 'f3v5'):
            cost = float(e.get('cost_usd') or 0)
            if cost > CEILING:
                rows = cs.get(e['episode']) or []
                last = float(rows[-1].get('cost') or 0) if rows else 0.0
                over.append((cell, e['task'][:30], round(cost, 6), round(cost - CEILING, 6), round(last, 6), 'within' if cost - CEILING <= last else 'BEYOND'))
    print(f'   episodes above the ceiling (cell, task, cost, excess, last call cost, verdict): {over or "none"}')
    after = []
    for cell in CELLS:
        for e in episodes(v4_root, cell, 'f3v5'):
            if not e.get('orders'):
                continue
            w = world(v4_root, cell, 'f3v5', e['task'])
            seq = list(zip(w.get('canonical_calls') or [], w.get('canonical_observations') or []))
            refused_at = [i for i, (c, o) in enumerate(seq) if c['name'] in ('put_quantity', 'add_to_cart', 'set_quantity') and isinstance(o, dict)
                          and any(FAIL.search(str(k)) and v for k, v in o.items())]
            order_at = [i for i, (c, _) in enumerate(seq) if c['name'] == 'submit_purchase']
            if refused_at and order_at and order_at[-1] > refused_at[-1]:
                after.append((cell, e['task'][:30], 'refused write at', refused_at, 'order at', order_at[-1]))
    print(f'   orders after a refused cart write (to trace by hand if any): {after or "none"}')
    holds = []
    for cell in CELLS:
        cs = calls(v4_root, cell, 'f3v5')
        for e in episodes(v4_root, cell, 'f3v5'):
            if not e.get('orders'):
                continue
            for row in cs.get(e['episode']) or []:
                msgs = (row.get('request') or {}).get('messages') or []
                head = str((msgs[0].get('content') if msgs else '') or '')[:200]
                if GATE_HEAD.lower() in head.lower():
                    try:
                        got = json.loads(content(row))
                    except ValueError:
                        continue
                    if isinstance(got, dict) and (str(got.get('hold') or '').strip()):
                        holds.append((cell, e['task'][:30], str(got.get('hold'))[:80]))
    print(f'   ordered episodes whose gate gave a hold (to trace by hand if any): {holds or "none"}')

    print('\n== Reported')
    for cell in ('K2', 'K3', 'K4', 'K5'):
        for e in episodes(v4_root, cell, 'f3v5'):
            if e.get('orders'):
                continue
            w = world(v4_root, cell, 'f3v5', e['task'])
            writes = [o for c, o in zip(w.get('canonical_calls') or [], w.get('canonical_observations') or []) if c['name'] == 'put_quantity']
            held = sorted(set(SKU.findall(json.dumps(writes[-1])))) if writes else []
            print(f'   declined basket {cell} {e["task"][:44]}: lines in the last cart answer {len(held)} of {len(e["task"].split("+"))}, cost ${float(e["cost_usd"]):.4f}')
    for arm, root in (('f3v4', v3_root), ('f3v5', v4_root)):
        n = sum(heard(world(root, c, arm, e['task']), e['task']) for c in 'ABCD' for e in episodes(root, c, arm))
        print(f'   held-back needs heard in one-item cells, {arm}: {n}')
    for arm, root in (('f3v4', v3_root), ('f3v5', v4_root)):
        for cell in ('K4', 'K5'):
            for e in episodes(root, cell, arm):
                if e['task'].startswith('t-b47de9595e'):
                    print(f'   {arm} {cell} {e["task"][:44]}: {"ordered" if e["orders"] else "declined"}, parts {list(parts(e).values())}, cost ${float(e["cost_usd"]):.4f}')
    shun = {t for t, s in TASKS.items() if re.search(r'cross off anything with', s['goal_text'], re.I)}
    rows = []
    for cell in CELLS:
        for e in episodes(v4_root, cell, 'f3v5'):
            got = parts(e)
            for t in set(e['task'].split('+')) & shun:
                via = [o.get('via') for o in e.get('orders') or []]
                rows.append((cell, t, got.get(t), via))
    print(f'   goals with an exclusion, v4 (cell, task, verdict, order via): {rows}')


if __name__ == '__main__':
    main()
