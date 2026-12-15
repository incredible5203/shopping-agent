"""Declines after hearing, part 2: what the right line's search row and its page said about the requirement heard.

For runs of `train`, the source and the best five, races 50-54 (the builder's v21 replay folders; read only), on tasks
with a passing order, that heard a held-back requirement (the pipeline's reveal parse, `ref` reveals left out) and then
either declined with `request_not_met` or passed. For the first requirement heard, the accepted lines are the lines of
the item it names (needs file) that a passing order held. For each such line shown to the run after the hearing:
  - the row it was shown in (the dict of a search, browse or compare reply that carries its id), read against the
    requirement: the value stated, the property named with no such value, or neither;
  - its page: the first open or offer reply for it in any harvested run of the race, read the same way;
  - whether this run opened it, or compared it, after the hearing, and whether a query that showed it held the value.
Bounds ("at least 84 cm") are counted apart: their values cannot be matched as words.

usage: python3 -I -B d2_rows.py REPO_ROOT WORK_ROOT RACE [RACE ...]
"""
import collections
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

BOUND = re.compile(r'\b(at least|at most|no (?:more|less|fewer|smaller|bigger|larger|lower|higher) than|or (?:more|less|fewer|higher|lower|better|bigger|larger|smaller)|'
                   r'under|over|below|above|up to|minimum|maximum|between|less than|more than|greater than|fewer than|within)\b', re.I)
GROUPS = ('train', 'sasu_v8', 'best five')
ORDER = ('states the value', 'names the property, not the value', 'neither')


def words(text):
    return re.sub(r'[^a-z0-9]+', ' ', str(text).lower()).split()


def has(seq, sub):
    n = len(sub)
    return n > 0 and any(seq[i:i + n] == sub for i in range(len(seq) - n + 1))


def read(node, prop, value):
    """How a row or page reads against prop: value, by its whole text (keys and values)."""
    text = words(json.dumps(node, ensure_ascii=False))
    if has(text, words(value)):
        return ORDER[0]
    if has(text, words(prop)):
        return ORDER[1]
    return ORDER[2]


def row_of(node, ident):
    """The row that carries ident: the smallest dict holding it as a value, else the smallest string holding it (some
    worlds give each row as one string, "id: p-... | title: ... | description: ...")."""
    found, text = None, None
    stack = [node]
    while stack:
        x = stack.pop()
        if isinstance(x, dict):
            if any(v == ident for v in x.values() if isinstance(v, str)):
                if found is None or len(json.dumps(x)) < len(json.dumps(found)):
                    found = x
            stack.extend(v for v in x.values() if isinstance(v, (dict, list, str)))
        elif isinstance(x, list):
            stack.extend(v for v in x if isinstance(v, (dict, list, str)))
        elif isinstance(x, str) and ident in x and (text is None or len(x) < len(text)):
            text = x
    return found if found is not None else text


rows = []
for race in [int(r) for r in sys.argv[3:]]:
    work = os.path.join(work_root, f'v21-replay{race}')
    eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
    R.load(E, os.path.join(work, f'roles{race}.json'))
    _, parsed, _ = pickle.load(open(os.path.join(work, f'parsed{race}.pkl'), 'rb'))
    needs = pickle.load(open(os.path.join(work, f'needs{race}.pkl'), 'rb'))
    passes = collections.Counter(e['agent'] for e in eps if e['body'] and e['body'].get('passed'))
    best = {a for a, _ in sorted(((a, n) for a, n in passes.items() if a not in ('train', 'sasu_v8')), key=lambda x: -x[1])[:5]}
    accepted = collections.defaultdict(set)
    pages = {}
    for e in eps:
        b = e['body']
        if not b:
            continue
        calls = E.calls_of(b)
        if b.get('passed') and b.get('termination_code') == 'placed_order':
            k = E.final_buy(calls)
            if k is not None:
                accepted[b['task_id']] |= set(E.cart_at(calls, k))
        for x in calls:
            if x['role'] in ('open', 'offer') and x['obs'] is not None:
                for i in set(re.findall(r'p-[0-9a-f]{12}', json.dumps(x['args']))):
                    page = E.unwrap(x['obs'])
                    if i not in pages and isinstance(page, dict) and i in json.dumps(page)[:2000]:
                        pages[i] = page
    for e in eps:
        b = e['body']
        if not b or b['task_id'] not in accepted:
            continue
        group = 'train' if e['agent'] == 'train' else 'sasu_v8' if e['agent'] == 'sasu_v8' else 'best five' if e['agent'] in best else None
        if not group:
            continue
        if b.get('passed'):
            end = 'passed'
        elif b.get('termination_code') == 'declined' and b.get('failure_category') == 'request_not_met':
            end = 'declined'
        else:
            continue
        t = b['task_id']
        calls = E.calls_of(b)
        first = None
        for k, x in enumerate(calls):
            if x['role'] == 'ask':
                obs = E.unwrap(x['obs'])
                reply = obs.get('value') if isinstance(obs, dict) else obs if isinstance(obs, str) else ''
                p = parsed.get((t, reply)) if isinstance(reply, str) else None
                if p and not p.get('ref'):
                    first = (k, p)
                    break
        if not first:
            continue
        k0, p0 = first
        prop, value = str(p0.get('prop') or ''), str(p0.get('value') or '')
        nd = needs.get(t) or {}
        sections = [s.lower() for s in nd.get('sections') or []]
        line_sec = {i: str(s).lower() for i, s in (nd.get('line_sections') or {}).items()}
        sec = str(p0.get('item')).lower() if p0.get('item') else (sections[0] if len(sections) == 1 else None)
        acc = sorted(i for i in accepted[t] if sec is None or line_sec.get(i) == sec)
        shown, opened, compared, by_value = {}, set(), set(), set()
        for x in calls[k0 + 1:]:
            ids_args = set(re.findall(r'p-[0-9a-f]{12}', json.dumps(x['args'])))
            obs = E.unwrap(x['obs'])
            for i in acc:
                if x['role'] in ('open', 'offer') and i in ids_args:
                    opened.add(i)
                elif x['role'] == 'compare' and i in ids_args:
                    compared.add(i)
                if x['role'] in ('search', 'browse', 'compare') and obs is not None and i in json.dumps(obs):
                    row = row_of(obs, i)
                    if row is not None and i not in shown:
                        shown[i] = row
                    if x['role'] in ('search', 'browse') and has(words(json.dumps(x['args'])), words(value)):
                        by_value.add(i)
        bound = bool(BOUND.search(value))
        row_state = page_state = None
        if shown and not bound:
            states = [read(shown[i], prop, value) for i in shown]
            row_state = min(states, key=ORDER.index)
            page_states = [read(pages[i], prop, value) for i in shown if i in pages]
            page_state = min(page_states, key=ORDER.index) if page_states else 'no page read by any run'
        rows.append({'race': race, 'group': group, 'agent': e['agent'], 'task': t, 'end': end, 'acc': len(acc),
                     'shown': bool(shown), 'opened': bool(opened & set(shown) or opened), 'compared': bool(compared),
                     'by_value': bool(by_value), 'bound': bound, 'row': row_state, 'page': page_state,
                     'prop': prop, 'value': value})
    del eps

pickle.dump(rows, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out', 'd2_rows.pkl'), 'wb'))
print('Runs on tasks with a passing order that heard a held-back requirement, races ' + ', '.join(sys.argv[3:]) + '; the first requirement heard')
for g in GROUPS:
    for end in ('declined', 'passed'):
        rs = [r for r in rows if r['group'] == g and r['end'] == end]
        if not rs:
            continue
        sh = [r for r in rs if r['shown']]
        print(f'   {g:9s} {end:8s} runs {len(rs):4d}; an accepted line of that item shown after hearing {len(sh)} '
              f'(opened {sum(r["opened"] for r in sh)}, compared {sum(r["compared"] for r in sh)}, neither {sum(not r["opened"] and not r["compared"] for r in sh)}; '
              f'shown by a query holding the value {sum(r["by_value"] for r in sh)}; the value a bound {sum(r["bound"] for r in sh)})')
        plain = [r for r in sh if not r['bound']]
        for state in ORDER:
            sub = [r for r in plain if r['row'] == state]
            if not sub:
                continue
            pages = collections.Counter(r['page'] for r in sub)
            print(f'      its row {state:34s} {len(sub):4d}: opened or compared {sum(r["opened"] or r["compared"] for r in sub):4d}; '
                  f'its page: ' + '; '.join(f'{k} {v}' for k, v in sorted(pages.items(), key=lambda kv: (ORDER + ("no page read by any run",)).index(kv[0]))))
