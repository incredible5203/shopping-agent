"""Why fork_3 v5's receipt check (`Cairn.cart_took`) refuses recorded cart writes that the store took, races 50-54.

Same writes, stand-in and reference as receipt_on_races.py. Two changes to the stand-in, both to stay on v5's side of
any doubt:
- removals: race bodies carry no tool schemas, so a removal told by a word ("change": "remove") is given a schema in
  which that word is an enum value past the first, as v5 reads a removal from a schema;
- the verdict is taken from the frozen function, and the check's inner values (the count it wants, the counts it reads
  per listing) are recomputed beside it by the same walk, for the breakdown only.

A write counts as taken by the store when the reference finds positive evidence (a true flag to three levels, or
every written id in the answer). For each write the check refuses with such evidence, the cause is read from its inner
values:
- "count from a non-count argument": the count it wants is the first whole number of the arguments, and that number
  sits under a key that is not a quantity (a line number, a position, an index);
- "first line's count for every line": a write of several lines with different counts, where a later line holds less
  than the first line's count;
- "count read from a price or other number": the answer's line for the listing holds the count asked, but the check
  read another number of that line first;
- "other": none of these.
These labels read the argument's key name only. In the five race worlds behind most refusals the keys it calls
non-count ("lineNumber", "NumberNeeded", "volume", "LineNumber") are in fact those stores' quantity fields (the answers
echo them as counts), so every one of those refusals is a write of several lines with different counts, as the next
label describes.

Printed also: per race, the tasks with a write the check refuses although the store took it, and the runs (of any
version) that hold one.

Printed: refusals with positive evidence by kind and cause, by world and tool, with one example each.

usage: python3 -I -B receipt_breakdown.py AGENT_SOURCE RAW_DIR [RAW_DIR ...]
"""
import ast
import collections
import glob
import gzip
import json
import os
import re
import sys

source, raws = sys.argv[1], sys.argv[2:]
PID = re.compile(r'p-[0-9a-f]{12}')
tree = ast.parse(open(source, encoding='utf-8').read())
fail_key = next(n.value.value for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'FAIL_KEY')
method = next(m for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'Cairn' for m in n.body if isinstance(m, ast.FunctionDef) and m.name == 'cart_took')
method.returns = None
for a in method.args.args:
    a.annotation = None
namespace = {'re': re, 'FAIL_KEY': fail_key, 'Any': object, '_shape': lambda *a, **k: {},
             '_dump': lambda v: json.dumps(v, ensure_ascii=False, separators=(',', ':'))}
exec(compile(ast.Module(body=[method], type_ignores=[]), 'cart_took', 'exec'), namespace)
CARTISH = re.compile(r'cart|bag|basket|selection|items|summary|my_', re.I)
VIEW = re.compile(r'view|show|look|detail|open|compare|contrast|line_up|weigh|inspect|search|find|locate|hunt|summary|my_items|bag$|list(?!ing)', re.I)
REMOVE = re.compile(r'remove|release|delete|drop|minus|clear|subtract|decrease|take_out|out$', re.I)
COUNT_KEY = re.compile(r'qty|quant|count|unit|piece|number|amount', re.I)
NOT_COUNT = re.compile(r'price|cost|stock|left|avail', re.I)
QTY_ARG = re.compile(r'qty|quant|count|unit|piece|amount|how_?many|total|num(?!ber)', re.I)


class Stand:
    cart_took = namespace['cart_took']

    def __init__(self, calls):
        self.schemas, self.rows, self.roles = {'VIEW': {}}, {}, {'cart_view': 'VIEW'}
        self.calls, self.at = calls, 0

    def left(self):
        return 100

    def tail(self):
        return 0

    def act(self, name, args):
        for later in self.calls[self.at + 1:]:
            a = later.get('args') if isinstance(later.get('args'), dict) else {}
            if not PID.findall(json.dumps(a)) and CARTISH.search(str(later.get('tool_name') or '')):
                return {'observation': later.get('observation')}
        return None


def walk_ints(node, key=''):
    if isinstance(node, bool):
        return []
    if isinstance(node, int):
        return [(key, node)]
    if isinstance(node, dict):
        return [x for k, v in node.items() for x in walk_ints(v, k)]
    if isinstance(node, list):
        return [x for v in node for x in walk_ints(v, key)]
    return []


def strings(node):
    if isinstance(node, str):
        return [node]
    if isinstance(node, dict):
        return [s for v in node.values() for s in strings(v)]
    if isinstance(node, list):
        return [s for v in node for s in strings(v)]
    return []


def true_flag(node, depth=0):
    if node is True:
        return True
    if depth >= 3:
        return False
    if isinstance(node, dict):
        return any(true_flag(v, depth + 1) for v in node.values())
    if isinstance(node, list):
        return any(true_flag(v, depth + 1) for v in node)
    return False


def inner(rows, args, seen):
    """The check's own values: the flat arguments, the count it wants, and the counts it reads per listing."""
    flat = []
    for key, value in args.items():
        for one in value if isinstance(value, list) else [value]:
            flat.extend(one.items() if isinstance(one, dict) else [(key, one)])
    named = [v for _, v in flat if isinstance(v, str) and v in rows]
    want_kv = next(((k, v) for k, v in flat if isinstance(v, int) and not isinstance(v, bool) and v > 0), (None, 0))
    per_line = {}
    for one in (v for value in args.values() for v in (value if isinstance(value, list) else [value]) if isinstance(v, dict)):
        ids = [x for x in one.values() if isinstance(x, str) and x in rows]
        qty = [x for k, x in one.items() if isinstance(x, int) and not isinstance(x, bool) and x > 0]
        for i in ids:
            if qty:
                per_line[i] = qty
    lines, first_read, all_counts, stack = {}, {}, {}, [(seen, 0)]
    while stack:
        node, depth = stack.pop()
        if isinstance(node, dict):
            ids = [v for v in node.values() if isinstance(v, str) and v in rows]
            counts = [c for k, c in node.items() if isinstance(c, int) and not isinstance(c, bool) and COUNT_KEY.search(str(k)) and not NOT_COUNT.search(str(k))]
            for i in ids:
                if counts:
                    lines[i] = max(lines.get(i, 0), counts[0])
                    all_counts.setdefault(i, []).extend(counts)
            kids = node.values()
        elif isinstance(node, list):
            kids = node
        else:
            continue
        if depth < 4:
            stack += [(k, depth + 1) for k in kids if isinstance(k, (dict, list))]
    return flat, named, want_kv, per_line, lines, all_counts


causes = collections.Counter()
per_race = collections.defaultdict(lambda: [set(), set(), set()])
by_place = collections.Counter()
example = {}
totals = collections.Counter()
for raw in raws:
    for path in sorted(glob.glob(os.path.join(raw, 'feedback', '*', '*.json.gz'))):
        body = json.load(gzip.open(path)).get('body') or {}
        calls = [c for s in body.get('interaction') or [] for c in s.get('calls') or []]
        stand = Stand(calls)
        for at, call in enumerate(calls):
            args = call.get('args') if isinstance(call.get('args'), dict) else {}
            obs = call.get('observation')
            ids = sorted(set(PID.findall(json.dumps(args))))
            ints_ = [v for _, v in walk_ints(args)]
            name = str(call.get('tool_name') or '')
            if ids and ints_ and not VIEW.search(name):
                removal = any(c <= 0 for c in ints_) or bool(REMOVE.search(' '.join(strings(args)) + ' ' + name))
                kind = 'removal' if removal else 'addition'
                word_keys = {k: v for k, v in args.items() if isinstance(v, str) and REMOVE.search(v)}
                stand.schemas[name] = {'properties': {k: {'enum': ['add', v]} for k, v in word_keys.items()}}
                stand.at = at
                took = stand.cart_took(name, args, obs)
                text = json.dumps(obs)
                positive = true_flag(obs) or all(i in text for i in ids)
                totals[(kind, positive, took)] += 1
                race = os.path.basename(raw.rstrip('/').rsplit('/raw', 1)[0])
                if kind == 'addition':
                    per_race[race][0].add(str(body.get('task_id')))
                    if positive and not took:
                        per_race[race][1].add(str(body.get('task_id')))
                        per_race[race][2].add(os.path.basename(path))
                if positive and not took:
                    flat, named, (wkey, want), per_line, lines, all_counts = inner(stand.rows, args, obs)
                    short = [i for i in named if (lines.get(i) or 0) < max(want, 1)] if kind == 'addition' else [i for i in named if (lines.get(i) or 0) > 0]
                    if kind == 'removal':
                        cause = 'removal: the line still listed with a count' if short else 'removal: other'
                    elif wkey is not None and not QTY_ARG.search(str(wkey)):
                        cause = f'count from a non-count argument ("{wkey}")'
                    elif len(named) >= 2 and len({tuple(v) for v in per_line.values()}) > 1:
                        cause = "first line's count for every line"
                    elif short and any(want in all_counts.get(i, []) for i in short):
                        cause = 'count read from a price or other number'
                    else:
                        cause = 'other'
                    causes[(kind, cause)] += 1
                    place = (kind, cause, str(body.get('family'))[:12], name)
                    by_place[place] += 1
                    example.setdefault(place, f"{json.dumps(args)[:140]}\n            answer {text[:200]}")
            for i in PID.findall(json.dumps(obs)):
                stand.rows[i] = True
print(f'{source}: the receipt check against the store, races 50-54')
for raw in raws:
    print('   bodies from', raw)
print('   writes by kind, the reference (positive evidence) and the check (taken):')
for (kind, positive, took), n in sorted(totals.items()):
    print(f"      {kind:8s} reference {'positive' if positive else 'no evidence':11s} check {'taken' if took else 'refused':7s}: {n}")
print('   by race: tasks with recorded additions; tasks with an addition the check refuses although the store took it; runs (any version) with one')
for race, (t_all, t_bad, r_bad) in sorted(per_race.items()):
    print(f'      {race}: {len(t_all)} tasks; {len(t_bad)} tasks; {len(r_bad)} runs')
print('   refused by the check with positive evidence, by cause:')
for (kind, cause), n in causes.most_common():
    print(f'      {kind:8s} {cause}: {n}')
print('   by world and tool (count, kind, cause), with one example each:')
for (kind, cause, fam, tool), n in by_place.most_common(25):
    print(f'      {n:5d}  {kind} | {cause} | {fam} {tool}\n            {example[(kind, cause, fam, tool)]}')
