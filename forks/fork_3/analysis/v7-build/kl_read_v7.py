"""Judge KL of fork_3 v7 (build-log-agent-v7.md; the assessment's V5, Kevin's specification): the K2 and K3 tasks with
`several_lines` and `unit_counts` in the renamed contract (`race48_contract`), seed 0, on v7 and on v6, read from the
saved runs. Nothing is run. Fixed before any KL result is read.

Per arm and cell: episodes, complete baskets, goals met, parts with the wrong units, parts with several lines, extra
lines, declines; the cart writes sent (the agent's several-line writes and single-line writes), refused, and the
canonical lines they placed; the units purchased against the units asked. Kevin's "planned" count is the agent's own
and is not in the run records: it is not read.
- KL1 (binding): every cell holds its episodes (13 and 9) on both arms;
- KL2 (binding): no order after a refused cart write that the order still depends on (listed, traced by hand);
- KL3 (binding): complete baskets, v7 at least v6's less one (one seed), paired by basket; every basket v6 completed and
  v7 did not is listed and traced.

usage: python3 -I -B kl_read_v7.py V7_ROOT V7_ARM V6_ROOT V6_ARM
"""
import collections
import glob
import json
import os
import re
import sys

CELLS = {'KL2': 13, 'KL3': 9}
FAIL = re.compile(r'error|fail|refus|reject|denied|invalid|absent|no_such|problem|issue', re.I)
WRITE_TOOLS = re.compile(r'stash|set_?to_?cart|cart|basket|hold|select|put_quantity|add', re.I)


def read(root, arm):
    out, counts = {}, {}
    for cell in CELLS:
        run = os.path.join(root, f'{cell}-{arm}-s0')
        eps = {}
        if os.path.exists(os.path.join(run, 'episodes.jsonl')):
            for line in open(os.path.join(run, 'episodes.jsonl')):
                e = json.loads(line)
                eps[e['task']] = e
        n = 0
        for wpath in sorted(glob.glob(os.path.join(run, 'worlds', '*.json'))):
            rec = json.load(open(wpath))
            n += 1
            v = rec.get('basket_verdict') or {}
            parts = v.get('parts') or []
            several = sum(1 for c in rec.get('calls') or [] if any(isinstance(x, list) and x and all(isinstance(y, dict) for y in x) for x in (c.get('args') or {}).values()))
            single = sum(1 for c in rec.get('calls') or [] if WRITE_TOOLS.search(c.get('name') or '') and not any(isinstance(x, list) for x in (c.get('args') or {}).values()) and c.get('name') not in ('submit_purchase',))
            seq = list(zip(rec.get('canonical_calls') or [], rec.get('canonical_observations') or []))
            refused = [i for i, (c, o) in enumerate(seq) if c['name'] in ('put_quantity', 'add_to_cart', 'set_quantity') and isinstance(o, dict) and any(FAIL.search(str(k)) and val for k, val in o.items())]
            order_at = [i for i, (c, _) in enumerate(seq) if c['name'] == 'submit_purchase']
            e = eps.get(rec['task']) or {}
            out[(cell, rec['task'])] = dict(
                complete=bool(v.get('complete')), goals=sum(p.get('category') == 'correct' for p in parts),
                units_wrong=sum(1 for p in parts if p.get('unit_fault')), several_parts=sum(1 for p in parts if p.get('category') == 'several lines'),
                extra=int(v.get('extra_lines') or 0), declined=bool(v.get('declined')), ordered=bool(v.get('ordered')),
                several_writes=several, single_writes=single, canonical_writes=sum(1 for c, _ in seq if c['name'] in ('put_quantity', 'add_to_cart', 'set_quantity')),
                refused=len(refused), order_after_refusal=bool(refused and order_at and order_at[-1] > refused[-1]),
                bought=sum(int(l.get('how_many') or 0) for l in ((rec.get('orders') or [{}])[-1].get('lines') or [])) if rec.get('orders') else 0,
                asked=sum(int(p.get('units_asked') or 0) for p in parts), cost=float(e.get('cost_usd') or 0))
        counts[cell] = n
    return out, counts


def main():
    r7, a7, r6, a6 = sys.argv[1].rstrip('/'), sys.argv[2], sys.argv[3].rstrip('/'), sys.argv[4]
    got7, n7 = read(r7, a7)
    got6, n6 = read(r6, a6)
    for arm, got in ((a7, got7), (a6, got6)):
        for cell in CELLS:
            rows = [r for (c, _), r in got.items() if c == cell]
            s = collections.Counter()
            for r in rows:
                for k in ('complete', 'goals', 'units_wrong', 'several_parts', 'extra', 'declined', 'ordered', 'several_writes', 'single_writes', 'canonical_writes', 'refused', 'order_after_refusal', 'bought', 'asked'):
                    s[k] += int(r[k])
            print(f'{arm} {cell}: episodes {len(rows)}; ' + '; '.join(f'{k} {s[k]}' for k in ('complete', 'goals', 'units_wrong', 'several_parts', 'extra', 'declined', 'ordered', 'several_writes', 'single_writes', 'canonical_writes', 'refused', 'order_after_refusal', 'bought', 'asked')) + f'; cost ${sum(r["cost"] for r in rows):.4f}')
    kl1 = all(n7.get(c) == e and n6.get(c) == e for c, e in CELLS.items())
    print(f'   KL1 counts: {"PASS" if kl1 else "FAIL"} (v7 {n7}, v6 {n6})')
    after = [f'{c} {t[:50]}' for (c, t), r in got7.items() if r['order_after_refusal']]
    print(f'   KL2 orders after a refused write (trace by hand): {after or "none"}')
    c7 = sum(r['complete'] for r in got7.values())
    c6 = sum(r['complete'] for k, r in got6.items() if k in got7)
    lost = [f'{c} {t}' for (c, t), r in got6.items() if r['complete'] and (c, t) in got7 and not got7[(c, t)]['complete']]
    print(f'   KL3 complete baskets: v7 {c7}, v6 {c6} -> {"PASS" if c7 >= c6 - 1 else "FAIL"}; v6-complete baskets v7 lost (trace each): {lost or "none"}')


if __name__ == '__main__':
    main()
