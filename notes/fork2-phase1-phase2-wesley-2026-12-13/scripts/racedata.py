"""Per-run records of the public race bodies (races 49-52) with listing prices, for the phase-2 studies.

For every harvested run: each listing id with the step it was first shown in a reply and its price as that reply
gave it; the step it was first named in a non-cart call (opened); cart writes; the final cart; and the outcome.
Rows are read without tool names: a row is a dict holding a listing id, or a text record 'key: value | key: value'
holding one. The price key of a world is the row key whose values are numbers most often (printed for audit).

Results are cached per race as a pickle in the directory given. Uses fork_2's role-free cart reader
(analysis/tools/g1_race_measures.cart_of), imported read-only with no bytecode.
"""
import collections
import gzip
import json
import os
import pickle
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import g1_race_measures as G  # noqa: E402

H = '/work/_tensor/oro/harvest/'
RACES = {49: 'race49-2026-12-10/raw', 50: 'race50-2026-12-11/raw', 51: 'race51-2026-12-12/raw', 52: 'race52-2026-12-13/raw2'}
PID = re.compile(r'p-[0-9a-f]{12}')
LEADERS = {'emerald', 'Pinnacle', 'XING', 'MINATO', 'Star', 'Cooooool', 'sk8', 'Curlew2', 'kittiwake2'}
NUM = re.compile(r'^-?\d+(?:\.\d+)?$')


def group_of(a):
    return 'train' if a == 'train' else 'sasu_v8' if a == 'sasu_v8' else 'leaders' if a in LEADERS else 'field'


def rows_in(node, out):
    """Collect rows: (id, {key: value}) for dict rows and text rows."""
    if isinstance(node, dict):
        ids = [v for v in node.values() if isinstance(v, str) and PID.fullmatch(v)]
        if len(ids) == 1 and len(node) >= 3:
            out.append((ids[0], node))
            return
        for v in node.values():
            rows_in(v, out)
    elif isinstance(node, list):
        for v in node:
            rows_in(v, out)
    elif isinstance(node, str) and ' | ' in node:
        head = node[:400]
        found = PID.findall(head)
        if found:
            fields = {}
            for part in node.split(' | '):
                key, sep, value = part.partition(': ')
                if sep and re.fullmatch(r'[A-Za-z_]{2,40}', key) and key not in fields:
                    fields[key] = value.strip()
            out.append((found[0], fields))


def numeric(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str) and NUM.match(v.strip()):
        return float(v.strip())
    return None


def read(race):
    raw = H + RACES[race]
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    bodies = []
    for a in sel:
        path = f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
        if not os.path.exists(path):
            continue
        for g in json.load(gzip.open(path))['body'].get('generated_results') or []:
            for it in g['items']['items']:
                e = it.get('episode_result_id')
                f = f"{raw}/feedback/{e[:2]}/{e}.json.gz" if e else ''
                if e and os.path.exists(f):
                    bodies.append((a['agent_name'], (it.get('validator_hotkey') or '')[:6], json.load(gzip.open(f))['body']))
    # price key per world
    votes = collections.defaultdict(collections.Counter)
    seen_rows = collections.Counter()
    for _, _, b in bodies[::5]:
        for st in b.get('interaction') or []:
            for c in st.get('calls') or []:
                rows = []
                rows_in(c.get('observation'), rows)
                for _, fields in rows:
                    seen_rows[b.get('family')] += 1
                    for k, v in fields.items():
                        if numeric(v) is not None:
                            votes[b.get('family')][k] += 1
    price_key = {w: c.most_common(1)[0][0] for w, c in votes.items() if c}
    share = {w: votes[w][price_key[w]] / max(seen_rows[w], 1) for w in price_key}
    runs = []
    for agent, validator, b in bodies:
        w = b.get('family')
        pk = price_key.get(w)
        shown, opened, carted, price = {}, {}, {}, {}
        cart, calls, notes = {}, [], []
        for si, st in enumerate(b.get('interaction') or []):
            for c in st.get('calls') or []:
                args = c.get('args') or {}
                args_ids = set(PID.findall(json.dumps(args)))
                rows = []
                rows_in(c.get('observation'), rows)
                got = G.cart_of(c)
                kind = 'other'
                if got is not None:
                    kind = 'cart'
                    if '_update' in got:
                        i, q = got['_update']
                        cart = dict(cart, **{i: q})
                    else:
                        cart = got
                    cart = {i: q for i, q in cart.items() if q > 0}
                    for i in cart:
                        carted.setdefault(i, si)
                else:
                    for i in args_ids:
                        opened.setdefault(i, si)
                    if args_ids:
                        kind = 'open'
                    elif len(rows) >= 1 or (isinstance(c.get('observation'), dict) and any(isinstance(v, list) for v in c['observation'].values()) and not st.get('message')):
                        kind = 'search' if not st.get('message') else 'ask'
                    if st.get('message'):
                        kind = 'ask'
                for i, fields in rows:
                    shown.setdefault(i, si)
                    p = numeric(fields.get(pk)) if pk else None
                    if p is not None:
                        price.setdefault(i, p)
                text_args = [v for v in args.values() if isinstance(v, str) and len(v) > 25 and not PID.search(v)]
                calls.append((si, c.get('tool_name'), kind, len(rows), tuple(sorted(args))))
                if text_args and kind == 'other':
                    notes.append((si, c.get('tool_name'), text_args[0][:600]))
        msgs = [(si, st.get('message'), st.get('shopper_message')) for si, st in enumerate(b.get('interaction') or []) if st.get('message')]
        runs.append(dict(race=race, agent=agent, validator=validator, task=b['task_id'], world=w, passed=bool(b.get('passed')),
                         category=b.get('failure_category'), term=b.get('termination_code'), steps=b.get('step_count') or 0,
                         shown=shown, opened=opened, carted=carted, price=price, final=dict(cart), calls=calls, notes=notes, msgs=msgs))
    return runs, price_key, share


def load(race, cache):
    path = os.path.join(cache, f'racedata{race}.pkl')
    if os.path.exists(path):
        return pickle.load(open(path, 'rb'))
    got = read(race)
    pickle.dump(got, open(path, 'wb'))
    return got


if __name__ == '__main__':
    for race in RACES:
        runs, pk, share = load(race, sys.argv[1])
        priced = sum(len(r['price']) for r in runs) / max(sum(len(r['shown']) for r in runs), 1)
        print(f'race {race}: runs {len(runs)}; price key per world {dict(pk)}; rows carrying it {dict((w[:8], round(s, 2)) for w, s in share.items())}; shown listings with a price {priced:.0%}')
