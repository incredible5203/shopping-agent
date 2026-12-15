"""C1's race check (fork_3 v6 plan, section 2, C1, "Acceptance"): every recorded cart write of races 50-54 put to the
v6 candidate's receipt functions (`_cart_after`, `_receipt`), beside v5's `Cairn.cart_took` for calibration.

The harness, fixed before v6 is read:
- **Semantics** come from tool_semantics.json (infer_tool_semantics.py, this folder): each world's cart tool as a
  schema the agent would read (a list tool; a set tool with `minimum: 0`; an add tool, with its mode as an enum whose
  first value adds).
- **No later view is substituted** for an immediate read: the candidate's "unknown" stays unknown here (it would read
  the cart live), and v5 gets no cart view either.
- **State.** Per episode, the store's own cart is followed: a write's answer lines (read with the table's count key),
  else, when the store took it (positive evidence), the write's semantics; a cart view's lines replace it. That cart is
  the prior the candidate's expectation starts from. Known listings are the ids seen in earlier observations; prices
  the price fields seen with them.
- **Additions** are writes whose every line names something (a listing id, or a malformed one) with an explicit
  positive whole count, with no remove-like mode. **Store-taken** additions show a true flag within depth 3, or every written id in the answer (the selection of
  Wesley's and Kevin's reviews: 40,814 additions, 40,805 with positive evidence, 9 without).

Bars (plan): all unique exact whole-cart writes taken with the exact local map (Kevin's 9,861 in five tools); repeated
ids judged against the last row; 0 "other" on store-taken writes whose answer shows the request; race 53's 32 partial
removals taken with the remainder; none of the 9 failures confirmed. Calibration: v5 refuses 1,542 store-taken
additions.

usage (from /work/_tensor/oro): python3 -I -B private/oro/forks/fork_3/analysis/v6-build/race_check/receipt_race_check.py AGENT_V6 AGENT_V5
"""
import collections
import glob
import gzip
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'checks'))
from load_agent import load  # noqa: E402

m6, m5 = load(sys.argv[1], 'cand'), load(sys.argv[2], 'v5')
TABLE = json.load(open(HERE / 'tool_semantics.json'))
TOOLS = {(e['world'], e['tool']): e for e in TABLE['cart_write_tools']}
VIEWS = {e['world']: e['cart_view'] for e in TABLE['cart_write_tools'] if e.get('cart_view')}
ROOTS = {'50': ['harvest/race50-2026-12-11/raw'], '51': ['harvest/race51-2026-12-12/raw'],
         '52': ['harvest/race52-2026-12-13/raw', 'harvest/race52-2026-12-13/raw2'],
         '53': ['local-runs/wesley-2026-12-14/race53/raw'], '54': ['local-runs/wesley-2026-12-15/race54/raw']}
KEVIN_FIVE = {'set_selection', 'stashToCart', 'HoldSelection', 'setToCart', 'SetToCart'}
PID = re.compile(r'p-[0-9a-f]{12}')
PRICE_TEXT = re.compile(r'(p-[0-9a-f]{12})[^|]*(?:\|[^|]*?)*?\bprice\W+(\d+(?:\.\d+)?)')


def spec_for(e):
    a = e['args']
    if e['shape'] == 'whole':
        return {a['list_key']: {'type': 'array', 'items': {'type': 'object', 'properties': {
            a['id_key']: {'type': 'string'}, a['count_key']: {'type': 'integer'}}}}}, False
    props = {a['id_key']: {'type': 'string'}}
    if a['count_key']:
        props[a['count_key']] = {'type': 'integer'}
    sets = e['semantics'].startswith('none: set')
    if sets:
        props[a['count_key']]['minimum'] = 0
    if a['mode_key']:
        adds = [v for v, d in e['mode_values'].items() if d['class'] == 'add']
        rems = [v for v, d in e['mode_values'].items() if d['class'] == 'remove']
        props[a['mode_key']] = {'type': 'string', 'enum': adds[:1] + rems}
    return props, sets


def find_lists(node, key, depth=0):
    if depth > 4:
        return
    if isinstance(node, dict):
        for k, v in node.items():
            if k == key and isinstance(v, list):
                yield v
            yield from find_lists(v, key, depth + 1)
    elif isinstance(node, list):
        for v in node:
            yield from find_lists(v, key, depth + 1)


def line_objects(node, depth=0):
    if depth > 4:
        return
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from line_objects(v, depth + 1)
    elif isinstance(node, list):
        for v in node:
            yield from line_objects(v, depth + 1)


def read_map(obs, list_key, count_key):
    """The independent reading: id -> count with the table's keys; None when the answer gives no such lines."""
    if not count_key:
        return None
    out = {}
    rows = [r for lst in find_lists(obs, list_key) for r in lst] if list_key else list(line_objects(obs))
    found = False
    for r in rows:
        if not isinstance(r, dict) or count_key not in r or isinstance(r[count_key], bool) or not isinstance(r[count_key], int):
            continue
        ids = [v for v in r.values() if isinstance(v, str) and PID.fullmatch(v)]
        if len(ids) == 1:
            out[ids[0]] = r[count_key]
            found = True
    if list_key and not found and any(True for _ in find_lists(obs, list_key)):
        return {}
    return out if found else None


def true_flag(node, depth=0):
    if depth > 3:
        return False
    if isinstance(node, dict):
        return any(v is True or true_flag(v, depth + 1) for v in node.values())
    if isinstance(node, list):
        return any(true_flag(v, depth + 1) for v in node)
    return False


def written(e, args):
    a = e['args']
    if e['shape'] == 'whole':
        rows = args.get(a['list_key'])
        if not isinstance(rows, list):
            return None
        return [(r.get(a['id_key']), r.get(a['count_key'])) for r in rows if isinstance(r, dict)]
    return [(args.get(a['id_key']), args.get(a['count_key']))]


def removal(e, args):
    a = e['args']
    if a['mode_key'] and e['mode_values'].get(str(args.get(a['mode_key'])), {}).get('class') == 'remove':
        return True
    return e['semantics'].startswith('none: set') and args.get(a['count_key']) == 0


class Stand:
    def __init__(self, name, spec, known):
        self.schemas = {name: {'properties': spec}}
        self.rows = {i: {} for i in known}
        self.roles = {}

    def left(self):
        return 0

    def tail(self):
        return 0


tally = collections.Counter()
per_tool = collections.defaultdict(collections.Counter)
failures, partial, other_bad, exact_bad = [], [], [], []
for race, roots in ROOTS.items():
    for raw in roots:
        for path in sorted(glob.glob(os.path.join(raw, 'feedback', '*', '*.json.gz'))):
            body = json.load(gzip.open(path)).get('body') or {}
            world = str(body.get('family'))[:12]
            known, prices, truth, short = set(), {}, {}, {}
            view = VIEWS.get(world)
            for step in body.get('interaction') or []:
                for c in step.get('calls') or []:
                    name, args, obs = str(c.get('tool_name') or ''), c.get('args'), c.get('observation')
                    args = args if isinstance(args, dict) else {}
                    e = TOOLS.get((world, name))
                    if e:
                        lines = written(e, args)
                        spec, sets = spec_for(e)
                        prior = dict(truth)
                        after, ids, whole, rem = m6._cart_after(prior, spec, known, sets, args)
                        expect = {i: after.get(i, 0) for i in ids}
                        if whole:
                            expect.update({i: 0 for i in prior if i not in after})
                        verdict, stated = m6._receipt(expect, prior, whole, obs, known, {i: prices.get(i) for i in set(expect) | set(prior)})
                        if verdict == 'taken' and not stated and any(i in short for i in expect):
                            verdict = 'unknown'
                        if verdict == 'other':
                            for i, u in stated.items():
                                if i in expect and u != expect[i]:
                                    short[i] = True
                                else:
                                    short.pop(i, None)
                        elif verdict == 'taken':
                            for i in stated:
                                short.pop(i, None)
                        text = json.dumps(obs)
                        positive = true_flag(obs) or bool(lines) and all(isinstance(i, str) and i in text for i, _ in lines or [])
                        shown = read_map(obs, e['answer']['list_key'], e['answer']['count_key'])
                        addition = bool(lines) and not removal(e, args) and all(isinstance(i, str) and i.strip() and isinstance(n, int) and not isinstance(n, bool) and n > 0 for i, n in lines)
                        key = f'{race} {name}'
                        if addition:
                            tally['additions'] += 1
                            tally['additions, positive' if positive else 'additions, no positive evidence'] += 1
                            took5 = m5.Cairn.cart_took(Stand(name, spec, known), name, args, obs, False)
                            if positive:
                                per_tool[key]['v6 ' + verdict] += 1
                                per_tool[key]['v5 ' + ('taken' if took5 else 'refused')] += 1
                                tally['v5 refuses a store-taken addition'] += int(not took5)
                                tally['v6 ' + verdict + ' (store-taken additions)'] += 1
                                if shown is not None and all(shown.get(i, 0) == expect.get(i, 0) for i in set(expect) | (set(shown) if whole else set())):
                                    tally['store-taken additions whose answer shows the request'] += 1
                                    if verdict != 'taken':
                                        other_bad.append((key, verdict, args, text[:300]))
                            else:
                                failures.append((key, verdict, took5, args, text[:200]))
                            uniq = len({i for i, _ in lines}) == len(lines)
                            if e['shape'] == 'whole' and uniq and all(i in known for i, _ in lines) and shown is not None and shown == dict(lines):
                                tally['exact unique whole-cart writes'] += 1
                                if name in KEVIN_FIVE:
                                    tally["exact unique whole-cart writes, Kevin's five tools"] += 1
                                    tally["   of them refused by v5"] += int(not took5)
                                ok = verdict == 'taken' and after == dict(lines)
                                tally['   exact: v6 taken with the exact map' if ok else '   exact: v6 NOT taken exactly'] += 1
                                if not ok:
                                    exact_bad.append((key, verdict, args, text[:300]))
                            if e['shape'] == 'whole' and not uniq and shown is not None:
                                last = {}
                                for i, n in lines:
                                    last[i] = n
                                if shown == last:
                                    tally['repeated-id writes answered with the last rows'] += 1
                                    tally['   repeated: v6 taken' if verdict == 'taken' else '   repeated: v6 ' + verdict] += 1
                        elif race == '53' and name == 'set' and removal(e, args) and lines and lines[0][0] in prior and shown:
                            units = lines[0][1] if isinstance(lines[0][1], int) else 1
                            before = prior[lines[0][0]]
                            now = shown.get(lines[0][0], 0)
                            if 0 < now == before - units:
                                partial.append((verdict, lines[0][1] is not None))
                        if shown is not None:
                            if whole:
                                truth = {i: n for i, n in shown.items() if n > 0}
                            else:
                                for i, n in shown.items():
                                    if n > 0:
                                        truth[i] = n
                                    else:
                                        truth.pop(i, None)
                                for i in ids:
                                    if i not in shown and rem:
                                        truth.pop(i, None)
                        elif positive and not re.search(m6.FAIL_KEY, text, re.I):
                            truth = dict(after)
                    elif view and name == view['tool']:
                        seen = read_map(obs, view['list_key'], view['count_key'])
                        if seen is not None:
                            truth = {i: n for i, n in seen.items() if n > 0}
                    for i in PID.findall(json.dumps(obs)):
                        known.add(i)
                    for node in line_objects(obs):
                        ids = [v for v in node.values() if isinstance(v, str) and PID.fullmatch(v)]
                        if len(ids) == 1:
                            price = next((v for k, v in node.items() if re.search(r'price', str(k), re.I) and isinstance(v, (int, float)) and not isinstance(v, bool)), None)
                            if price is not None:
                                prices[ids[0]] = price
                    for i, p in PRICE_TEXT.findall(json.dumps(obs)):
                        prices.setdefault(i, float(p))

print('race check of the v6 candidate:', sys.argv[1])
for k in sorted(tally, key=lambda k: (k.startswith('   '), k)):
    pass
for k, v in tally.items():
    print(f'   {k}: {v}')
print('per world tool (store-taken additions):')
for key in sorted(per_tool):
    print(f'   {key:22} ' + ', '.join(f'{k} {v}' for k, v in sorted(per_tool[key].items())))
print(f'additions without positive evidence (the failures): {len(failures)}')
for f in failures:
    print('   ', f[0], 'v6', f[1], 'v5 taken', f[2], json.dumps(f[3])[:140], '->', f[4][:120])
print(f"race 53 partial removals (count fell by the units, line still held): {len(partial)}; v6 verdicts {dict(collections.Counter(v for v, _ in partial))}; units stated {sum(s for _, s in partial)}, omitted {sum(not s for _, s in partial)}")
print(f'store-taken writes whose answer shows the request, not taken by v6: {len(other_bad)}')
for x in other_bad[:15]:
    print('   ', x[0], x[1], json.dumps(x[2])[:150], '->', x[3][:200])
print(f'exact writes not taken exactly: {len(exact_bad)}')
for x in exact_bad[:10]:
    print('   ', x[0], x[1], json.dumps(x[2])[:150], '->', x[3][:200])
