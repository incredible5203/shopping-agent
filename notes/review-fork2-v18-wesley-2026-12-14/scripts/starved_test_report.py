"""The paid test of the change stated for finding F3: a reference arm against the same arm with the change.

Reads run folders CELL-ARM-sSEED under the roots given (each run once) and pairs the two arms on cell, seed and
basket. An episode is starved when the guard refused the loop's call (a refusal for the light model followed at
once by one for the spare model).

  1. every pair: goals met, whole baskets, declines, cost and seconds of each arm, and the pairs won and lost;
  2. the starved episodes of each arm: how many, the seconds from the first refusal to the end, refused attempts,
     whether the pass by code ran, what it opened and whether a listing it opened was put in the cart or ordered,
     and how they ended;
  3. the pairs in which either arm starved, and the pairs in which neither did.

usage: python3 -I -B starved_test_report.py REF_ARM TEST_ARM ROOT [ROOT ...]
"""
import collections
import glob
import json
import math
import os
import re
import sys

sys.dont_write_bytecode = True
ref, test, roots = sys.argv[1], sys.argv[2], sys.argv[3:]
PID = re.compile(r'p-[0-9a-f]{12}')
skipped = lambda e, name: e.get('kind') == 'spend_skip' and name in str(e.get('model'))
seen, eps = set(), {}
for root in roots:
    for run in sorted(glob.glob(root.rstrip('/') + '/*-s[0-9]*')):
        real = os.path.realpath(run)
        if real in seen or not os.path.isdir(run) or not os.path.exists(run + '/summary.json'):
            continue
        seen.add(real)
        cell, arm, seed = os.path.basename(run).rsplit('-', 2)
        if arm not in (ref, test):
            continue
        for line in open(run + '/episodes.jsonl'):
            ep = json.loads(line)
            trace = [e for e in json.load(open(f"{run}/events/{ep['slot']}-{ep['task']}.json")) if isinstance(e, dict)]
            n = ep['task'].count('+') + 1
            d = ((ep.get('verdict') or {}).get('details') or [{}])[0]
            pairs = [i for i, e in enumerate(trace[:-1]) if skipped(e, 'haiku') and skipped(trace[i + 1], 'gpt-6-luna')]
            end = next((e for e in trace if e.get('kind') == 'end'), {})
            row = dict(n=n, goals=sum(p.get('category') == 'correct' for p in d.get('parts') or []), declined=bool(d.get('declined')), cost=ep.get('cost_usd') or 0, seconds=end.get('at') or 0,
                       starved=bool(pairs), tries=len(pairs), wait=(end.get('at') or 0) - (trace[pairs[0]].get('at') or 0) if pairs else 0)
            at = next((i for i, e in enumerate(trace) if e.get('kind') == 'code_pass'), None)
            row['pass'] = at is not None
            after = trace[at + 1:] if at is not None else []
            opened = {i for e in after if e.get('kind') == 'near_open' for i in (e.get('opened') or [])}
            row['opened'] = len(opened)
            row['took'] = len(opened & ({e.get('line') for e in after if e.get('kind') == 'filled_line'} | set(PID.findall(json.dumps(ep.get('orders'))))))
            row['filled'] = sum(e.get('kind') == 'filled_line' for e in after)
            row['hunted'] = any(e.get('kind') == 'hunt_fits' for e in after)
            eps[arm, cell, seed, ep['task']] = row
keys = sorted({k[1:] for k in eps if k[0] == ref} & {k[1:] for k in eps if k[0] == test})
print(f'{ref} against {test}: {len(keys)} pairs on cell, seed and basket')


def line(label, ks):
    for arm in (ref, test):
        rs = [eps[(arm,) + k] for k in ks]
        if rs:
            print(f"   {label:26s} {arm:8s} episodes {len(rs):3d}; goals {sum(r['goals'] for r in rs):3d} of {sum(r['n'] for r in rs):3d}; whole baskets {sum(r['goals'] == r['n'] for r in rs):2d}; declined {sum(r['declined'] for r in rs):2d};"
                  f" cost ${sum(r['cost'] for r in rs) / len(rs):.4f}; seconds {sum(r['seconds'] for r in rs) / len(rs):5.1f}")
    won = sum(eps[(test,) + k]['goals'] == eps[(test,) + k]['n'] and eps[(ref,) + k]['goals'] < eps[(ref,) + k]['n'] for k in ks)
    lost = sum(eps[(ref,) + k]['goals'] == eps[(ref,) + k]['n'] and eps[(test,) + k]['goals'] < eps[(test,) + k]['n'] for k in ks)
    z = (won - lost) / math.sqrt(won + lost) if won + lost else 0.0
    print(f"   {label:26s} whole baskets only {test} has {won}, only {ref} has {lost}; z = {z:+.2f}")


print('\n1. every pair')
for cell in sorted({k[0] for k in keys}):
    line(cell, [k for k in keys if k[0] == cell])
line('all', keys)
print('\n2. the starved episodes of each arm')
for arm in (ref, test):
    rs = [eps[(arm,) + k] for k in keys if eps[(arm,) + k]['starved']]
    print(f"   {arm:8s} starved {len(rs)} of {len(keys)}; refused attempts {sorted(r['tries'] for r in rs)[len(rs) // 2] if rs else 0} (median); seconds from the first refusal to the end:"
          f" {sorted(round(r['wait']) for r in rs)}")
    print(f"            the pass by code ran in {sum(r['pass'] for r in rs)}; it opened a listing in {sum(r['opened'] > 0 for r in rs)} ({sum(r['opened'] for r in rs)} listings), of which put in the cart or ordered {sum(r['took'] for r in rs)};"
          f" the value search ran after it in {sum(r['hunted'] for r in rs)}; a line was filled after it in {sum(r['filled'] > 0 for r in rs)}")
    print(f"            ended ordered {sum(not r['declined'] for r in rs)}, declined {sum(r['declined'] for r in rs)}; goals {sum(r['goals'] for r in rs)} of {sum(r['n'] for r in rs)}; whole baskets {sum(r['goals'] == r['n'] for r in rs)}")
print('\n3. pairs by whether an arm starved')
line('either arm starved', [k for k in keys if eps[(ref,) + k]['starved'] or eps[(test,) + k]['starved']])
line('the reference starved', [k for k in keys if eps[(ref,) + k]['starved']])
line('neither starved', [k for k in keys if not eps[(ref,) + k]['starved'] and not eps[(test,) + k]['starved']])
