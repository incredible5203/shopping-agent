"""Failed orders after hearing, part 1: the eight runs of race 54, one by one, and the evidence quoted for them.

The eight are `train`'s runs of race 54 that heard a held-back requirement (`ref` reveals left out), on a task with a
passing order, and then ordered and failed. For each: the held-back properties the reveal parse knows for the task
(`ref` reveals marked), the run's questions with their replies (a stated requirement and a pacing reply marked; the
pacing words are those of f3_pacing.py), its order (each line's item, and whether a passing order of the race held
it), and for an item whose ordered line no passing order held, whether a passing line of that item ever appeared in
the run's search, browse or compare replies. Then the extra evidence for three tasks:
  - t-077611ada1: for every order placed on the task, the RAM ordered and whether its searches had shown the passing
    RAM, and the query that first showed it;
  - t-2233597b60: `train`'s searches after it heard the plug type, and the plug type on the pages of the line it
    ordered and of the passing lines;
  - t-0754c1a2ff and t-39425e5b8d: the orders that held the RAM `train` ordered, and the reply that the one passing
    run of t-39425e5b8d heard.
Read only: the builder's v21 replay folders.

usage: python3 -I -B f1_cases.py REPO_ROOT WORK_ROOT
"""
import collections
import importlib.util
import json
import os
import pickle
import re
import sys

sys.dont_write_bytecode = True
root, work_root = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/v21-instruments/replay'))
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import engine51 as E  # noqa: E402
import roles_v21 as R  # noqa: E402

# the pacing words, read from f3_pacing.py's text (this folder's own script; it is not run)
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'f3_pacing.py')).read()
_m = re.search(r'^PACING = (re\.compile\(.*?, re\.I\))$', _src, re.M | re.S)
PACING = eval(_m.group(1), {'re': re})

race = 54
work = os.path.join(work_root, f'v21-replay{race}')
eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
R.load(E, os.path.join(work, f'roles{race}.json'))
_, parsed, _ = pickle.load(open(os.path.join(work, f'parsed{race}.pkl'), 'rb'))
needs = pickle.load(open(os.path.join(work, f'needs{race}.pkl'), 'rb'))


def reply_of(x):
    obs = E.unwrap(x['obs'])
    reply = obs.get('value') if isinstance(obs, dict) else obs
    return reply if isinstance(reply, str) else ''


accepted = collections.defaultdict(set)
for e in eps:
    b = e['body']
    if b and b.get('passed') and b.get('termination_code') == 'placed_order':
        calls = E.calls_of(b)
        k = E.final_buy(calls)
        if k is not None:
            accepted[b['task_id']] |= set(E.cart_at(calls, k))
held = collections.defaultdict(set)
for (t, _), x in parsed.items():
    held[t].add((str(x.get('item')), str(x.get('prop')), 'ref' if x.get('ref') else 'stated'))

print('=== the eight runs')
for e in eps:
    b = e['body']
    if e['agent'] != 'train' or not b or b['task_id'] not in accepted or b.get('passed') or b.get('termination_code') != 'placed_order':
        continue
    t = b['task_id']
    calls = E.calls_of(b)
    heard = [parsed.get((t, reply_of(x))) for x in calls if x['role'] == 'ask']
    if not any(p and not p.get('ref') for p in heard):
        continue
    sec = {i: str(s).lower() for i, s in needs[t]['line_sections'].items()}
    print(f'{t} {e["val"][:6]}: {b.get("step_count")} steps, {b.get("failure_category")}; items {needs[t]["sections"]}')
    print('   held back on the task (item, property, kind): ' + '; '.join(', '.join(h) for h in sorted(held[t])))
    for x in calls:
        if x['role'] != 'ask':
            continue
        reply = reply_of(x)
        p = parsed.get((t, reply))
        tag = (f' [states {p["prop"]}: {p["value"]}{" (ref)" if p.get("ref") else ""}]' if p else ' [pacing]' if PACING.search(reply) else '')
        print(f'   {x["step"]:3d} asks: {" ".join(str(v) for v in x["args"].values() if isinstance(v, str))[:120]}')
        print(f'        reply: {reply[:120]}{tag}')
    k = E.final_buy(calls)
    cart = E.cart_at(calls, k) if k is not None else {}
    for line, qty in cart.items():
        ok = line in accepted[t]
        note = ''
        if not ok:
            item = sec.get(line)
            good = [i for i in accepted[t] if sec.get(i) == item]
            shown = any(x['role'] in ('search', 'browse', 'compare') and x['obs'] is not None and any(i in json.dumps(x['obs']) for i in good) for x in calls)
            note = f'; a passing line of this item shown to the run: {"yes" if shown else "no"}'
        print(f'   ordered {line} x{qty} ({sec.get(line)}): {"held by a passing order" if ok else "held by no passing order"}{note}')

print()
print('=== t-077611ada1: the RAM each order held, and whether its searches had shown the passing RAM')
good, bad = 'p-0426aa472e85', 'p-0386fcb3a214'
table = collections.Counter()
first_query = collections.Counter()
for e in eps:
    b = e['body']
    if not b or b['task_id'] != 't-077611ada1' or b.get('termination_code') != 'placed_order':
        continue
    calls = E.calls_of(b)
    k = E.final_buy(calls)
    cart = E.cart_at(calls, k) if k is not None else {}
    shown = next((json.dumps(x['args'], ensure_ascii=False) for x in calls if x['role'] in ('search', 'browse') and x['obs'] is not None and good in json.dumps(x['obs'])), None)
    ram = 'passing RAM' if good in cart else 'other RAM' if bad in cart else 'neither'
    table[(ram, 'shown' if shown else 'never shown', 'passed' if b.get('passed') else str(b.get('failure_category')))] += 1
    if shown:
        first_query[shown] += 1
    if e['agent'] in ('train', 'sasu_v8'):
        queries = [json.dumps(x['args'], ensure_ascii=False) for x in calls if x['role'] in ('search', 'browse')]
        print(f'   {e["agent"]} {e["val"][:6]}: ordered {ram}; RAM queries: ' + ', '.join(q for q in queries if re.search(r'ram|ddr5', q, re.I))[:300])
for key, n in sorted(table.items()):
    print(f'   {n:3d} orders: {key[0]}, passing RAM {key[1]} in the run\'s searches, {key[2]}')
print('   the query that first showed the passing RAM: ' + '; '.join(f'{q} x{n}' for q, n in first_query.most_common(4)))

print()
print('=== t-2233597b60: train\'s searches after hearing the plug type, and the plug type on the pages')
for e in eps:
    b = e['body']
    if e['agent'] != 'train' or not b or b['task_id'] != 't-2233597b60':
        continue
    calls = E.calls_of(b)
    at = next(x['step'] for x in calls if x['role'] == 'ask' and parsed.get(('t-2233597b60', reply_of(x))))
    texts = [str(x['args'].get('Text')) for x in calls if x['role'] == 'search' and x['step'] > at and x['args'].get('Text')]
    print(f'   {e["val"][:6]} ({b.get("termination_code")}): heard at step {at}; later search texts: ' + ', '.join(texts))
pages = {}
for e in eps:
    b = e['body']
    if not b:
        continue
    for x in E.calls_of(b):
        if x['role'] in ('open', 'offer') and x['obs'] is not None:
            page = E.unwrap(x['obs'])
            for i in ('p-0588af78cb16', 'p-b6123bf79a80', 'p-f84ef26a0e99'):
                if i not in pages and i in json.dumps(x['args']) and isinstance(page, dict):
                    pages[i] = (page.get('facts') or {}).get('plug type')
print('   plug type on the page: ' + '; '.join(f'{i} {v}' + (' (train\'s order)' if i == 'p-0588af78cb16' else ' (a passing line)') for i, v in pages.items()))
passers = collections.Counter()
for e in eps:
    b = e['body']
    if b and b['task_id'] == 't-2233597b60' and b.get('passed'):
        texts = [str(v).lower() for x in E.calls_of(b) if x['role'] in ('search', 'browse') for v in x['args'].values() if isinstance(v, str)]
        passers['passing runs'] += 1
        passers['searched "us" without "xlr"'] += any(re.search(r'\bus\b', q) and 'xlr' not in q for q in texts)
print('   ' + '; '.join(f'{k} {v}' for k, v in passers.items()))

print()
print('=== t-0754c1a2ff: the orders that held the RAM train ordered (p-4db280fafc6c)')
c = collections.Counter()
for e in eps:
    b = e['body']
    if not b or b['task_id'] != 't-0754c1a2ff' or b.get('termination_code') != 'placed_order':
        continue
    calls = E.calls_of(b)
    k = E.final_buy(calls)
    if k is not None and 'p-4db280fafc6c' in E.cart_at(calls, k):
        c['passed' if b.get('passed') else str(b.get('failure_category'))] += 1
print('   ' + ', '.join(f'{k} {v}' for k, v in c.items()))

print()
print('=== t-39425e5b8d: the replies the one passing run got')
for e in eps:
    b = e['body']
    if b and b['task_id'] == 't-39425e5b8d' and b.get('passed'):
        for x in E.calls_of(b):
            if x['role'] == 'ask':
                p = parsed.get(('t-39425e5b8d', reply_of(x)))
                print(f'   {e["agent"]} {x["step"]}: {reply_of(x)[:150]}' + (f' [{p["prop"]}{" (ref)" if p.get("ref") else ""}]' if p else ''))
