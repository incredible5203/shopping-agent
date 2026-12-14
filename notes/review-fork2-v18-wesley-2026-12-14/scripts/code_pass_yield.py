"""What the pass by code did in every recorded episode where it ran.

For finding F3 of the v18 review (f3-root-cause.md). Reads run folders that hold episodes.jsonl and events/ (the
matrix runs CELL-ARM-sSEED and the fork's own eval/run* folders), each real folder once. An episode counts when its
trace holds the kind code_pass. For each: the items of the task, what followed the pass (listings opened by
near_open, the value search, lines filled), how the episode ended, and the verdict where the run recorded one.

usage: python3 -I -B code_pass_yield.py [--list] ROOT [ROOT ...]     (a ROOT holds run folders)
"""
import collections
import glob
import gzip
import json
import os
import re
import sys

sys.dont_write_bytecode = True
PID = re.compile(r'p-[0-9a-f]{12}')
args = sys.argv[1:]
listing = '--list' in args
args = [a for a in args if a != '--list']
seen, rows, read = set(), [], 0
for root in args:
    for run in sorted(glob.glob(root.rstrip('/') + '/*')):
        real = os.path.realpath(run)
        if real in seen or not os.path.isdir(run) or not os.path.exists(run + '/episodes.jsonl'):
            continue
        seen.add(real)
        for line in open(run + '/episodes.jsonl'):
            ep = json.loads(line)
            path = next((p for p in (f"{run}/events/{ep.get('slot')}-{ep.get('task')}.json", f"{run}/events/{ep.get('slot')}-{ep.get('task')}.json.gz") if os.path.exists(p)), None)
            if not path:
                continue
            try:
                trace = [e for e in json.load(gzip.open(path) if path.endswith('.gz') else open(path)) if isinstance(e, dict)]
            except (OSError, ValueError):
                continue
            read += 1
            at = next((i for i, e in enumerate(trace) if e.get('kind') == 'code_pass'), None)
            if at is None:
                continue
            after = trace[at + 1:]
            n = str(ep.get('task')).count('+') + 1
            v = ep.get('verdict') or {}
            if n > 1:
                d = (v.get('details') or [{}])[0]
                goals = sum(p.get('category') == 'correct' for p in d.get('parts') or [])
            else:
                goals = int(bool(v.get('correct')))
            kinds = [e.get('kind') for e in after]
            took = {i for e in after if e.get('kind') == 'near_open' for i in (e.get('opened') or [])} & (
                {e.get('line') for e in after if e.get('kind') == 'filled_line'} | set(PID.findall(json.dumps(ep.get('orders')))))
            rows.append(dict(run=os.path.basename(run), task=str(ep.get('task'))[:12], n=n, opened=sum(len(e.get('opened') or []) for e in after if e.get('kind') == 'near_open'),
                             hunt=sum(len(e.get('opened') or []) if isinstance(e.get('opened'), list) else (e.get('opened') or 0) for e in after if e.get('kind') == 'hunt_fits'),
                             hunted='hunt_fits' in kinds, filled=kinds.count('filled_line') + kinds.count('filled_empty_cart'), short='short_cart_refused' in kinds,
                             end='ordered' if any(k in kinds for k in ('forced_buy', 'proven_order')) else 'declined' if 'forced_refuse' in kinds else 'other', goals=goals,
                             left=(trace[at].get('step'), next((e.get('steps') for e in trace if e.get('kind') == 'end'), None)), judged=bool(v), took=len(took)))
print(f"episodes read: {read}; the pass by code ran in {len(rows)}; listings it opened: {sum(r['opened'] for r in rows)}, of which later put in the cart or ordered: {sum(r['took'] for r in rows)}")
for label, pick in (('one item', lambda r: r['n'] == 1), ('baskets', lambda r: r['n'] > 1)):
    rs = [r for r in rows if pick(r)]
    print(f"   {label}: {len(rs)}; it opened a listing in {sum(r['opened'] > 0 for r in rs)} ({sum(r['opened'] for r in rs)} listings); the value search ran after it in {sum(r['hunted'] for r in rs)};"
          f" a line was filled after it in {sum(r['filled'] > 0 for r in rs)}; ended ordered {sum(r['end'] == 'ordered' for r in rs)}, declined {sum(r['end'] == 'declined' for r in rs)}"
          f" (for a short cart {sum(r['short'] and r['end'] == 'declined' for r in rs)}); whole tasks met {sum(r['goals'] == r['n'] for r in rs if r['judged'])} of {sum(r['judged'] for r in rs)} judged")
    gain = [r for r in rs if r['filled'] > 0]
    print(f"      where a line was filled after it: ordered {sum(r['end'] == 'ordered' for r in gain)}, whole tasks met {sum(r['goals'] == r['n'] for r in gain if r['judged'])} of {sum(r['judged'] for r in gain)}")
if listing:
    for r in rows:
        print(f"   {r['run'][:34]:34s} {r['task']} {r['n']} items, pass at step {r['left'][0]} of {r['left'][1]} used at the end: opened {r['opened']}, value search {'ran' if r['hunted'] else 'no'}, lines filled {r['filled']},"
              f" {r['end']}{' (short cart)' if r['short'] and r['end'] == 'declined' else ''}, goals {r['goals']}/{r['n']}{'' if r['judged'] else ' (no verdict)'}")
