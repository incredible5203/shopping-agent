"""How steady the first reading of a request is, and what follows a reading that differs from the commonest one.

For finding F2 of the v18 review (f2-root-cause.md). The agent reads the request once (the light model, low
effort, temperature 0) and takes the reading as the task. Paid runs repeat the same prompt many times (arms that
share the reading prompt, shopper seeds), so the readings of one prompt can be compared with each other.

Reads run folders CELL-ARM-sSEED; each run once. A prompt is one exact text of the first reading call; prompts
with fewer than four readings are left out. Arms given with --skip are left out (arms with another reading prompt).

Fields compared: the number of items; the money (the whole-order budget and each item's own limit); the pick rule
(the order's and each item's); the number of musts; the musts' wording (lower case, punctuation folded).

Parts:
  1. per field: readings that differ from the commonest reading of their prompt, and prompts with any such reading;
  2. within prompts that have both: goals met after the commonest reading and after another one, with the
     difference expected from the prompt's own rate (observed less expected, and z from the binomial variance);
  3. baskets only: prompts where a whole-order budget was read, by which amounts of the request name their item
     (u: the sentence names none; a: "on it", "on them", "for it" ...), with how often and what followed;
  4. baskets only: whether the first part states its amount before it names its item (the item's words are those
     of the first item's name in the commonest reading), against the share of first readings with a whole-order
     budget;
  5. the second readings (made when the code check finds the whole-order budget below, or equal to, an item's own
     limit): how many gave up the whole-order budget, by whether the sentences quoted to them all name no item or
     are mixed.

usage: python3 -I -B brief_stability.py [--skip ARM,ARM] ROOT [ROOT ...]
"""
import collections
import glob
import hashlib
import json
import math
import os
import re
import sys

sys.dont_write_bytecode = True
args = sys.argv[1:]
skip = set()
if '--skip' in args:
    i = args.index('--skip')
    skip = set(args[i + 1].split(','))
    del args[i:i + 2]
HEAD, AGAIN = 'You prepare a shopping task for an agent', 'A CODE CHECK OF A FIRST READING'
AMOUNT = re.compile(r'\b\d[\d,.]*\s*(?:US\s+)?cents\b', re.I)
ANCHOR = re.compile(r'\bon (it|this|them|that|these)\b|\bfor (it|this|them|that)\b', re.I)
norm = lambda s: ' '.join(re.sub(r'[^a-z0-9: ]+', ' ', str(s).lower()).split())


def fields(j):
    items = [i for i in (j.get('items') or []) if isinstance(i, dict)]
    return {'items': len(items), 'money': (j.get('budget'), tuple(i.get('budget') for i in items)), 'pick': (j.get('pick'), tuple(i.get('pick') for i in items)),
            'must count': sum(len(i.get('musts') or []) for i in items), 'musts': tuple(sorted(norm(m) for i in items for m in (i.get('musts') or [])))}


seen, groups, shape = set(), collections.defaultdict(list), {}
request_of, first_name, again = {}, collections.defaultdict(collections.Counter), collections.defaultdict(list)
for root in args:
    for run in sorted(glob.glob(root.rstrip('/') + '/*-s[0-9]*')):
        real = os.path.realpath(run)
        if real in seen or not os.path.isdir(run) or not os.path.exists(run + '/summary.json'):
            continue
        seen.add(real)
        cell, arm, seed = os.path.basename(run).rsplit('-', 2)
        if arm in skip:
            continue
        met, declined = {}, {}
        for line in open(run + '/episodes.jsonl'):
            ep = json.loads(line)
            v = ep.get('verdict') or {}
            if '+' in ep['task']:
                d = (v.get('details') or [{}])[0]
                met[ep['task']] = (sum(p['category'] == 'correct' for p in d.get('parts') or []), ep['task'].count('+') + 1)
                declined[ep['task']] = bool(d.get('declined'))
            else:
                met[ep['task']] = (int(bool(v.get('correct'))), 1)
                declined[ep['task']] = bool(ep.get('declines'))
        first = {}
        for line in open(run + '/calls.jsonl'):
            c = json.loads(line)
            m = ((c.get('request') or {}).get('messages') or [{}])[-1].get('content')
            task = c['episode'].split(':', 1)[1]
            if not (isinstance(m, str) and m.startswith(HEAD)):
                continue
            text = ((c.get('response') or {}).get('choices') or [{}])[0].get('message', {}).get('content') or ''
            try:
                j = json.loads(text[text.index('{'):text.rindex('}') + 1])
            except ValueError:
                continue
            if AGAIN in m:
                if task in first and len(again[first[task]]) < 10 ** 6:
                    quoted = re.findall(r'"([^"]*\d[^"]*cents[^"]*)"', m.split(AGAIN, 1)[1])
                    again[first[task]].append((j.get('budget') is None, ''.join('a' if ANCHOR.search(q) else 'u' for q in quoted)))
                continue
            if task in first:
                continue
            key = (cell, task, hashlib.sha256(m.encode()).hexdigest()[:10])
            first[task] = key
            if '+' in task:
                request_of.setdefault(key, m.split('REQUEST:\n', 1)[1].split('\n\nOPENING NOTE')[0])
                names = [i.get('name') for i in (j.get('items') or []) if isinstance(i, dict)]
                if names:
                    first_name[key][str(names[0]).lower()] += 1
            groups[key].append((fields(j), met.get(task, (0, 0)), declined.get(task, False)))
            if key not in shape and '+' in task:
                request = m.split('REQUEST:\n', 1)[1].split('\n\nOPENING NOTE')[0]
                sig = ''
                for part in re.split(r'\bAlso, ', request):
                    s = next((s for s in re.split(r'(?<=[.!?])\s+', part) if AMOUNT.search(s)), '')
                    sig += ('a' if ANCHOR.search(s) else 'u') if s else '-'
                shape[key] = sig
groups = {k: v for k, v in groups.items() if len(v) >= 4}
NAMES = ('items', 'money', 'pick', 'must count', 'musts')
for size, pick in (('one-item requests', lambda t: '+' not in t), ('baskets', lambda t: '+' in t)):
    mine = {k: v for k, v in groups.items() if pick(k[1])}
    n = sum(len(v) for v in mine.values())
    print(f'\n{size}: {len(mine)} prompts, {n} readings')
    print(f"   {'field':11s} {'off the commonest':>17s} {'prompts with any':>17s} | within those prompts, goals met: {'commonest':>14s} {'another':>12s} {'observed less expected':>23s} {'z':>6s}")
    for f in NAMES:
        off = prompts = 0
        a = [0, 0]
        b = [0, 0]
        excess = var = 0.0
        for key, rs in mine.items():
            modal = collections.Counter(r[0][f] for r in rs).most_common(1)[0][0]
            other = [r for r in rs if r[0][f] != modal]
            if not other:
                continue
            same = [r for r in rs if r[0][f] == modal]
            off += len(other)
            prompts += 1
            g0, t0 = sum(r[1][0] for r in same), sum(r[1][1] for r in same)
            g1, t1 = sum(r[1][0] for r in other), sum(r[1][1] for r in other)
            a[0] += g0; a[1] += t0; b[0] += g1; b[1] += t1
            p = g0 / t0 if t0 else 0.0
            excess += g1 - t1 * p
            var += t1 * p * (1 - p)
        z = excess / math.sqrt(var) if var > 0 else 0.0
        rate = lambda x: f'{x[0]}/{x[1]} ({x[0] / x[1]:.0%})' if x[1] else '-'
        print(f'   {f:11s} {off:8d} {off / n:7.1%} {prompts:17d} | {"":31s} {rate(a):>14s} {rate(b):>12s} {excess:23.1f} {z:6.2f}')
print('\nbaskets where some reading gave the whole order a budget (amounts by part: u names no item, a names it)')
for key, rs in sorted(groups.items()):
    if '+' not in key[1]:
        continue
    whole = [r for r in rs if r[0]['money'][0] is not None]
    if not whole:
        continue
    rest = [r for r in rs if r[0]['money'][0] is None]
    rate = lambda xs: f"{sum(r[1][0] for r in xs)}/{sum(r[1][1] for r in xs)}" if xs else '-'
    print(f"   {key[0]} {key[1].split('+')[0]}+... amounts {shape.get(key)}: whole-order budget in {len(whole)} of {len(rs)} first readings; goals met after it {rate(whole)}, declined {sum(r[2] for r in whole)};"
          f" after the other reading {rate(rest)}, declined {sum(r[2] for r in rest)}")
quiet = [k for k, rs in groups.items() if '+' in k[1] and not any(r[0]['money'][0] is not None for r in rs)]
print(f'   no reading gave the whole order a budget on the other {len(quiet)} basket prompts')

stem = lambda w: w[:-1] if len(w) > 3 and w.endswith('s') else w
print('\nbaskets: does the first part state its amount before it names its item?')
table = collections.defaultdict(lambda: [0, 0, 0])
for key, rs in sorted(groups.items()):
    if '+' not in key[1] or key not in request_of:
        continue
    part = re.split(r'\bAlso, ', request_of[key])[0]
    sents = re.split(r'(?<=[.!?])\s+', part)
    at = next((i for i, x in enumerate(sents) if AMOUNT.search(x)), None)
    words = {stem(w) for w in re.findall(r'[a-z]{4,}', first_name[key].most_common(1)[0][0])} if first_name[key] else set()
    named = next((i for i, x in enumerate(sents) if words & {stem(w) for w in re.findall(r'[a-z]{4,}', x.lower())}), None)
    if at is None:
        continue
    early = named is None or at < named
    whole = sum(r[0]['money'][0] is not None for r in rs)
    row = table[early]
    row[0] += 1; row[1] += whole; row[2] += len(rs)
    if early or whole:
        print(f"   {key[0]} {key[1].split('+')[0]}+...: the amount is in sentence {at + 1}, the item is first named in sentence {(named + 1) if named is not None else 'none'} of the first part; whole-order budget in {whole} of {len(rs)} first readings")
for early, label in ((True, 'the amount comes first'), (False, 'the item is named first')):
    n, whole, total = table[early]
    print(f'   {label}: {n} basket prompts; whole-order budget in {whole} of {total} first readings ({whole / max(total, 1):.0%})')

print('\nsecond readings after the code check found a conflict')
by = collections.defaultdict(lambda: [0, 0])
for key, rs in sorted(again.items()):
    kinds = collections.Counter(q for _, q in rs)
    fixed = sum(ok for ok, _ in rs)
    mixed = any('a' in q and 'u' in q for _, q in rs)
    print(f"   {key[0]} {key[1].split('+')[0]}{'+...' if '+' in key[1] else ''}: {len(rs)} second readings, {fixed} without a whole-order budget; amounts quoted to them: {dict(kinds)}")
    if '+' in key[1]:
        by[mixed][0] += len(rs); by[mixed][1] += fixed
for mixed, label in ((False, 'baskets, quoted amounts all without an item'), (True, 'baskets, quoted amounts mixed (some name their item, one does not)')):
    print(f'   {label}: {by[mixed][1]} of {by[mixed][0]} second readings gave up the whole-order budget')
