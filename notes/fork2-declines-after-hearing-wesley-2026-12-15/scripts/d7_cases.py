"""Declines after hearing, part 7: the evidence for the cases the record quotes.

Prints, from the race bodies (the builder's v21 replay folders; read only), what the record says about four tasks:
  - race 51, t-9136caae6f: both `train` runs, their questions and the replies, and what followed;
  - race 53, t-0edc8640b3 and t-55005d1b3c: `train`'s carts when it declined, each line's item and whether a passing
    order of the race held it;
  - race 50, t-7ba534058f: `train`'s declining run, the reply heard, its searches after it (with their result counts)
    and its compares that named a passing line, with that line's row as the compare showed it;
  - race 53, t-c7604a2cfb: a passing line's search row and its page, and how each run of `train` and the source ended.

usage: python3 -I -B d7_cases.py REPO_ROOT WORK_ROOT
"""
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


def load(race):
    work = os.path.join(work_root, f'v21-replay{race}')
    eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
    R.load(E, os.path.join(work, f'roles{race}.json'))
    needs = pickle.load(open(os.path.join(work, f'needs{race}.pkl'), 'rb'))
    return eps, needs


def passing_lines(eps, task):
    lines = set()
    for e in eps:
        b = e['body']
        if b and b['task_id'] == task and b.get('passed') and b.get('termination_code') == 'placed_order':
            calls = E.calls_of(b)
            k = E.final_buy(calls)
            if k is not None:
                lines |= set(E.cart_at(calls, k))
    return lines


def reply_of(x):
    obs = E.unwrap(x['obs'])
    return obs.get('value') if isinstance(obs, dict) else obs


def ending(b):
    return f'{b.get("step_count")} steps, {b.get("termination_code")}, ' + ('passed' if b.get('passed') else str(b.get('failure_category')))


eps, needs = load(51)
print('race 51, t-9136caae6f: train\'s two runs, from the first question on')
for e in eps:
    b = e['body']
    if e['agent'] == 'train' and b and b['task_id'] == 't-9136caae6f':
        calls = E.calls_of(b)
        first = min(k for k, x in enumerate(calls) if x['role'] == 'ask')
        print(f'   {e["val"][:6]}: {ending(b)}')
        for x in calls[first:first + 6]:
            if x['role'] == 'ask':
                print(f'      {x["step"]:3d} ask {json.dumps(x["args"], ensure_ascii=False)} -> {reply_of(x)}')
            else:
                print(f'      {x["step"]:3d} {x["role"]} {json.dumps(x["args"], ensure_ascii=False)[:100]}')
del eps

eps, needs = load(53)
for task in ('t-0edc8640b3', 't-55005d1b3c'):
    good = passing_lines(eps, task)
    sec = needs[task]['line_sections']
    print(f'race 53, {task}: train\'s carts when it declined (item; held by a passing order?)')
    for e in eps:
        b = e['body']
        if e['agent'] == 'train' and b and b['task_id'] == task:
            calls = E.calls_of(b)
            cart = E.cart_at(calls, len(calls))
            print(f'   {e["val"][:6]}: {ending(b)}; ' + '; '.join(f'{i} ({sec.get(i)}; {"yes" if i in good else "no"})' for i in cart))
task = 't-c7604a2cfb'
good = sorted(passing_lines(eps, task))
print(f'race 53, {task}: a passing line\'s search row and page, and how train and the source ended')
row = page = None
for e in eps:
    b = e['body']
    if not b or b['task_id'] != task:
        continue
    for x in E.calls_of(b):
        text = json.dumps(E.unwrap(x['obs']), ensure_ascii=False) if x['obs'] is not None else ''
        if row is None and x['role'] == 'search' and good[0] in text:
            for hit in E.unwrap(x['obs']).get('search_listings') or []:
                if isinstance(hit, dict) and hit.get('item_product_id') == good[0]:
                    row = hit
        if page is None and x['role'] in ('open', 'offer') and good[0] in json.dumps(x['args']):
            page = E.unwrap(x['obs'])
print(f'   {good[0]} search row, description: {str((row or {}).get("description"))[:120]}')
print(f'   {good[0]} page: facts color = {((page or {}).get("facts") or {}).get("color")}; memo: {(page or {}).get("memo_text")}')
for e in eps:
    b = e['body']
    if e['agent'] in ('train', 'sasu_v8') and b and b['task_id'] == task:
        calls = E.calls_of(b)
        opened = any(x['role'] in ('open', 'offer') and any(i in json.dumps(x['args']) for i in good) for x in calls)
        named = [f'{x["step"]} {x["role"]}' for x in calls if x['role'] in ('compare', 'cart') and any(i in json.dumps(x['args']) for i in good)]
        print(f'   {e["agent"]} {e["val"][:6]}: {ending(b)}; opened a passing line: {"yes" if opened else "no"}; '
              f'compare or cart calls naming one: {", ".join(named) or "none"}')
del eps

eps, needs = load(50)
task = 't-7ba534058f'
good = passing_lines(eps, task)
print(f'race 50, {task}: train\'s declining run after the hearing')
for e in eps:
    b = e['body']
    if e['agent'] == 'train' and b and b['task_id'] == task and b.get('termination_code') == 'declined':
        calls = E.calls_of(b)
        print(f'   {e["val"][:6]}: {ending(b)}')
        for x in calls:
            if x['role'] == 'ask':
                print(f'      {x["step"]:3d} ask -> {reply_of(x)}')
            elif x['role'] == 'search' and 'moccasin' in json.dumps(x['args']):
                ids = set(re.findall(r'p-[0-9a-f]{12}', json.dumps(x['obs'])))
                print(f'      {x["step"]:3d} search {json.dumps(x["args"], ensure_ascii=False)} -> {len(ids)} listings')
            elif x['role'] == 'compare' and any(i in json.dumps(x['args']) for i in good):
                for hit in E.unwrap(x['obs']).get('page_found_items') or []:
                    if any(i in hit for i in good):
                        at = hit.find('facts:')
                        print(f'      {x["step"]:3d} compare -> {hit[:40]} ... {hit[at:at + 70] if at >= 0 else "(no facts)"}')
