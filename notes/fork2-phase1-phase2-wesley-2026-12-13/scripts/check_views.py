"""What the cart judge was shown about the accepted cheaper listing, and what it said. Read from recorded check calls.

Written to settle one question (phase 1 plan, sections 4.3 and 4.6.1, corrected on December 14): on the cheapest-rule
tasks that an arm under the ceiling loses, did the fork's code keep the accepted listing out of the judge's view, or
did the judge see it and pass over it?

Reads run folders CELL-ARM-sSEED under roots given as ROOT:ARM[:LABEL]. A check call is a model call whose prompt
holds the fork's heading for the other listings ("OTHER LISTINGS THAT COULD CHANGE THE VERDICT") or the source's
("OTHER LISTINGS SEEN"). For each of the tasks named (default: the three cheapest-rule tasks of the triage), with
the accepted listing taken from the replica's labels:
   check calls; those whose cart is the accepted listing; those that list other listings; of them, those that list
   the accepted one; of those, how many give it with a category field in its record; and how many replies then
   name the accepted listing as better.

usage: python3 -I -B check_views.py ROOT:ARM[:LABEL] [ROOT:ARM[:LABEL] ...] [--tasks T1,T2,...]
"""
import collections
import glob
import json
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r20_replica_world as RW  # noqa: E402

args = sys.argv[1:]
TASKS = ['t-b47de9595e', 't-32cbbe307e', 't-a9bf915ffc']
if '--tasks' in args:
    i = args.index('--tasks')
    TASKS = args[i + 1].split(',')
    del args[i:i + 2]
NAMES = {'t-b47de9595e': 'cardigan', 't-32cbbe307e': 'jogger', 't-a9bf915ffc': 'sleeves "not short"'}
STORE = RW.Store.get()
PID = re.compile(r'p-[0-9a-f]{12}')
HEADS = ('OTHER LISTINGS THAT COULD CHANGE THE VERDICT', 'OTHER LISTINGS SEEN')
good = {}
for t in TASKS:
    orders = STORE.tasks[t]['labels']['orders']
    good[t] = {pid for k, v in orders.items() if v.get('category') == 'correct' for pid, _ in json.loads(k)}
print('accepted listings: ' + '; '.join(f"{NAMES.get(t, t)} {sorted(good[t])}" for t in TASKS))
print('arm                               task                  check calls   cart is the accepted listing   list other listings   the accepted one among them   with a category in its record   '
      'the reply names it as better   | episodes   passed')
for spec in args:
    parts = spec.split(':')
    root, arm, label = parts[0], parts[1], (parts[2] if len(parts) > 2 else parts[1])
    c = collections.defaultdict(collections.Counter)
    for run in sorted(glob.glob(f'{root.rstrip("/")}/[A-D]-{arm}-s[0-9]')):
        if not os.path.exists(run + '/calls.jsonl'):
            continue
        for line in open(run + '/episodes.jsonl'):
            ep = json.loads(line)
            if ep['task'] in good:
                c[ep['task']]['episodes'] += 1
                c[ep['task']]['passed'] += bool((ep.get('verdict') or {}).get('correct'))
        for line in open(run + '/calls.jsonl'):
            if 'OTHER LISTINGS' not in line and 'CART:' not in line:
                continue
            r = json.loads(line)
            task = str(r.get('episode', '')).split(':')[-1]
            if task not in good:
                continue
            try:
                prompt = r['request']['messages'][-1]['content']
                if isinstance(prompt, list):
                    prompt = ' '.join(str(p.get('text') or '') for p in prompt if isinstance(p, dict))
                reply = r['response']['choices'][0]['message'].get('content') or ''
            except Exception:
                continue
            head = next((h for h in HEADS if h in prompt), None)
            if head is None and 'RECORDS OF THE CART' not in prompt:
                continue
            k = c[task]
            k['check calls'] += 1
            at = prompt.find(head) if head else len(prompt)
            start = prompt.find('CART:')
            stop = prompt.find("RECORDS OF THE CART", start)
            cart_ids = set(PID.findall(prompt[start:stop if stop > start else start + 400])) if start >= 0 else set()
            k['cart is accepted'] += bool(cart_ids) and cart_ids <= good[task]
            block = prompt[at:] if head else ''
            shown = {}
            for l in block.split('\n')[1:]:
                first = PID.match(l.strip()) or re.search(r'"(?:id|sku_code|[a-z_]*id[a-z_]*)":\s*"(p-[0-9a-f]{12})"', l)
                if first:
                    shown.setdefault(first.group(first.lastindex or 0), l)
            k['lists others'] += bool(shown)
            hit = [i for i in shown if i in good[task]]
            k['accepted among them'] += bool(hit)
            if hit:
                record = shown[hit[0]]
                k['with a category'] += bool(re.search(r'(?:\| |")[a-z_ ]*(?:aisle|shelf|categor|department|group|section)[a-z_ ]*"?: ?', record, re.I))
                try:
                    got = json.loads(reply[reply.find('{'):reply.rfind('}') + 1])
                    better = [str(b) for b in got.get('better') or []]
                except Exception:
                    better = PID.findall(reply)
                k['named better'] += any(b in good[task] for b in better)
    for t in TASKS:
        k = c[t]
        if k['episodes']:
            print(f"{label:33s} {NAMES.get(t, t):20s} {k['check calls']:6d}              {k['cart is accepted']:6d}                      {k['lists others']:6d}                 {k['accepted among them']:6d}                        "
                  f"{k['with a category']:6d}                           {k['named better']:6d}                 | {k['episodes']:5d}     {k['passed']:5d}")
