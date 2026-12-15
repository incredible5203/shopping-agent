"""Judge J5 of fork_3 v7 (build-log-agent-v7.md), read as registered from the saved runs. Nothing is run. Fixed before
any v7 result is read. v6's reader (analysis/v6-build/judge5_read_v6.py), with v6's J5 runs as the baseline in place
of v5's, and the long-basket rule of the assessment of the v6 reviews (Kevin's V6: "trace every lost long basket"):
- all 153 distinct cases present;
- one-item passes (A-D) and complete baskets (K2-K5) at least 102 of 153 (as v6's bar);
- per group (one-item, K2-K3, K4-K5), gains, losses and unjudged against the baseline's own runs, paired by task; a net
  loss of 6 or more one-item passes, or 3 or more baskets in K2-K3, HOLDS the freeze until each loss is traced;
- **every basket of K2-K5 the baseline completed and the candidate did not is listed, and HOLDS the freeze until it is
  traced** (a net-loss rule cannot fire in K4-K5, where v6 completed two);
- no error, hang or episode over 300 seconds;
- every episode above the ceiling is listed with its excess and its last call's bill;
- no order after a refused cart write or after a gate's hold (traced by hand if any);
- reported: opportunity counts from the world records.

usage: python3 -I -B judge5_read_v7.py J5_ROOT ARM BASE_ROOT BASE_ARM      (e.g. f3v7, and v6's f3v6-j5 with f3v6)
"""
import collections
import glob
import gzip
import json
import math
import os
import re
import sys

cand_root, ARM, v5_root, BASE = sys.argv[1].rstrip('/'), sys.argv[2], sys.argv[3].rstrip('/'), sys.argv[4]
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
    print(f'candidate root {cand_root} (arm {ARM}); baseline root {v5_root} (arm {BASE}); ceiling ${CEILING:.6f}')
    one5, whole5 = race_count(v5_root, BASE)
    one, whole = race_count(cand_root, ARM)
    present = {c: len({e['task'] for e in episodes(cand_root, c, ARM)}) for c in CELLS}
    print(f'\n== The race measure: baseline {one5} + {whole5} = {one5 + whole5}; candidate one-item {one} of 120, complete baskets {whole} of 33, together {one + whole} of 153')
    print(f'   BAR: all 153 distinct cases present -> {"PASS" if all(present[c] == EXPECTED[c] for c in CELLS) else "FAIL"} {present}')
    print(f'   BAR: at least 102 of 153 -> {"PASS" if one + whole >= 102 else "FAIL"} ({one + whole})')
    print('\n== Per group, paired with the baseline by task (gains, losses, unjudged)')
    hold = []
    for group, cells, limit in (('one-item', 'A B C D'.split(), 6), ('K2-K3', ['K2', 'K3'], 3), ('K4-K5', ['K4', 'K5'], 3)):
        gains = losses = unj = 0
        for cell in cells:
            a = {e['task']: e for e in episodes(v5_root, cell, BASE)}
            b = {e['task']: e for e in episodes(cand_root, cell, ARM)}
            for t in b:
                if t not in a:
                    continue
                x, y = bool((a[t]['verdict'] or {}).get('correct')), bool((b[t]['verdict'] or {}).get('correct'))
                gains += y and not x
                losses += x and not y
                unj += (b[t]['verdict'] or {}).get('category') == 'unjudged'
        flag = losses - gains >= limit
        hold += [group] if flag else []
        print(f'   {group}: gains {gains}, losses {losses}, candidate unjudged {unj} -> {"HOLD: trace each loss before freezing" if flag else "ok"}')
    print(f'   BAR: no group collapse -> {"PASS" if not hold else "HOLD " + str(hold)}')
    lost = []
    for cell in ('K2', 'K3', 'K4', 'K5'):
        a = {e['task']: e for e in episodes(v5_root, cell, BASE)}
        for e in episodes(cand_root, cell, ARM):
            t = e['task']
            if t in a and bool((a[t]['verdict'] or {}).get('correct')) and not bool((e['verdict'] or {}).get('correct')):
                lost.append(f"{cell} {t}: baseline parts {list(parts(a[t]).values())}, candidate parts {list(parts(e).values())}")
    print(f'   BAR: every lost K2-K5 basket traced -> {"PASS (none lost)" if not lost else "HOLD until each is traced: " + str(len(lost))}')
    for line in lost:
        print(f'      lost basket {line}')
    print('\n== Binding bars')
    bad = []
    for cell in CELLS:
        for e in episodes(cand_root, cell, ARM):
            if e.get('error') or e.get('hung'):
                bad.append(f'{cell} {e["task"][:30]}: error {e.get("error")!r} hung {e.get("hung")}')
    print(f'   errors, hangs: {bad or "none"}')
    slow = [(c, e['task'][:30], e['wall_seconds']) for c in CELLS for e in episodes(cand_root, c, ARM) if float(e.get('wall_seconds') or 0) > 300]
    print(f'   episodes over 300 s: {slow or "none"}')
    over = []
    for cell in CELLS:
        cs = calls(cand_root, cell, ARM)
        for e in episodes(cand_root, cell, ARM):
            cost = float(e.get('cost_usd') or 0)
            if cost > CEILING:
                rows = cs.get(e['episode']) or []
                last = float(rows[-1].get('cost') or 0) if rows else 0.0
                over.append((cell, e['task'][:30], round(cost, 6), round(cost - CEILING, 6), round(last, 6), 'estimate replay needed'))
    print(f'   episodes above the ceiling (cell, task, cost, excess, last call bill, verdict): {over or "none"}')
    after, holds, writes, shapes, gates = [], [], 0, collections.Counter(), 0
    for cell in CELLS:
        cs = calls(cand_root, cell, ARM)
        for e in episodes(cand_root, cell, ARM):
            w = world(cand_root, cell, ARM, e['task'])
            seq = list(zip(w.get('canonical_calls') or [], w.get('canonical_observations') or []))
            for c, o in seq:
                if c['name'] in ('put_quantity', 'add_to_cart', 'set_quantity'):
                    writes += 1
            for c in w.get('calls') or []:
                lists = [v for v in (c.get('args') or {}).values() if isinstance(v, list) and v and all(isinstance(x, dict) for x in v)]
                if lists:
                    shapes['several-line writes'] += 1
            refused_at = [i for i, (c, o) in enumerate(seq) if c['name'] in ('put_quantity', 'add_to_cart', 'set_quantity') and isinstance(o, dict)
                          and any(FAIL.search(str(k)) and v for k, v in o.items())]
            order_at = [i for i, (c, _) in enumerate(seq) if c['name'] == 'submit_purchase']
            if refused_at and order_at and order_at[-1] > refused_at[-1]:
                after.append((cell, e['task'][:30], 'refused write at', refused_at, 'order at', order_at[-1]))
            for row in cs.get(e['episode']) or []:
                msgs = (row.get('request') or {}).get('messages') or []
                head = str((msgs[0].get('content') if msgs else '') or '')[:200]
                if GATE_HEAD.lower() in head.lower():
                    gates += 1
                    try:
                        got = json.loads(content(row))
                    except ValueError:
                        continue
                    if isinstance(got, dict) and (str(got.get('hold') or '').strip()) and e.get('orders'):
                        holds.append((cell, e['task'][:30], str(got.get('hold'))[:80]))
    print(f'   orders after a refused cart write (trace by hand if any): {after or "none"}')
    print(f'   ordered episodes whose gate gave a hold (trace by hand if any): {holds or "none"}')
    print('\n== Reported: opportunities')
    print(f'   cart writes (canonical): {writes}; several-line writes: {shapes["several-line writes"]} (several-line receipts: covered offline only); gate prompts: {gates}')
    for cell in ('K2', 'K3', 'K4', 'K5'):
        for e in episodes(cand_root, cell, ARM):
            if not e.get('orders'):
                print(f'   declined basket {cell} {e["task"][:44]}: parts {list(parts(e).values())}, cost ${float(e["cost_usd"]):.4f}')


if __name__ == '__main__':
    main()
