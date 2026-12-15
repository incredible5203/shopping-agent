"""Why the same write shape triggers fork_3 v5's V1 in some race worlds and not in others: for every world tool of
races 50-54 that wrote several lines in one call with the larger count first, the form of the store's answers and
v5's verdict on them; and, for removals of some units, what the store did.

Part 1. Each such write (two or more line objects, each with one listing id and one whole number, the first number
above a later one) is put to v5's receipt check, copied by syntax tree, on a stand-in holding the ids seen before
(no schemas, no cart view). Its answer is classed by its data, not by key names:
- flag: no answer line names a known listing, and the answer holds a true flag;
- count first: in every answer line, the first count-like key v5 reads (its own pattern, line 8804) holds the count
  written for that listing;
- other number first: in some answer line, v5's first count-like key holds another number, while a later key of the
  same line holds the written count (a price, in the worlds found);
- other.
The verdict is repeated with each answer line's keys reordered so that the key holding the written count comes first.

Part 2. Removals told by a word in the arguments ("remove", "delete", …) of one listing, answered with that line still
listed with a count above zero: the drop from the count the episode's previous answer showed for that line.

usage: python3 -I -B answer_forms.py AGENT_SOURCE RACE=RAW_DIR[,RAW_DIR] ...
"""
import ast
import collections
import glob
import gzip
import json
import os
import re
import sys

source, specs = sys.argv[1], sys.argv[2:]
PID = re.compile(r'p-[0-9a-f]{12}')
tree = ast.parse(open(source, encoding='utf-8').read())
fail_key = next(n.value.value for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'FAIL_KEY')
method = next(m for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'Cairn' for m in n.body if isinstance(m, ast.FunctionDef) and m.name == 'cart_took')
method.returns = None
for a in method.args.args:
    a.annotation = None
namespace = {'re': re, 'FAIL_KEY': fail_key, 'Any': object, '_shape': lambda *a, **k: {}}
exec(compile(ast.Module(body=[method], type_ignores=[]), 'cart_took', 'exec'), namespace)
COUNT_KEY = re.compile(r'qty|quant|count|unit|piece|number|amount', re.I)
NOT_COUNT = re.compile(r'price|cost|stock|left|avail', re.I)
REMOVE = re.compile(r'^\s*(?:remove|delete|drop|release|minus|decrease|subtract)', re.I)


class Stand:
    cart_took = namespace['cart_took']

    def __init__(self):
        self.schemas, self.rows, self.roles = {}, {}, {}

    def left(self):
        return 100

    def tail(self):
        return 0


def write_lines(args):
    out = []
    for value in args.values():
        if isinstance(value, list):
            for one in value:
                if isinstance(one, dict):
                    ids = PID.findall(json.dumps(one))
                    counts = [v for v in one.values() if isinstance(v, int) and not isinstance(v, bool)]
                    if len(ids) == 1 and len(counts) == 1:
                        out.append((ids[0], counts[0]))
    return out


def answer_lines(node, known, out=None):
    out = [] if out is None else out
    if isinstance(node, dict):
        if any(isinstance(v, str) and v in known for v in node.values()):
            out.append(node)
        for v in node.values():
            answer_lines(v, known, out)
    elif isinstance(node, list):
        for v in node:
            answer_lines(v, known, out)
    return out


def v5_first(line):
    return next((v for k, v in line.items() if isinstance(v, int) and not isinstance(v, bool) and COUNT_KEY.search(str(k)) and not NOT_COUNT.search(str(k))), None)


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


def reorder(node, written):
    if isinstance(node, dict):
        node = {k: reorder(v, written) for k, v in node.items()}
        pid = next((v for v in node.values() if isinstance(v, str) and v in written), None)
        if pid is not None:
            first = [k for k, v in node.items() if v == written[pid] and isinstance(v, int) and not isinstance(v, bool) and COUNT_KEY.search(str(k)) and not NOT_COUNT.search(str(k))]
            if first:
                node = {first[0]: node[first[0]], **{k: v for k, v in node.items() if k != first[0]}}
        return node
    if isinstance(node, list):
        return [reorder(v, written) for v in node]
    return node


print('Part 1. several-line writes with the larger count first: world, tool, answer form; writes; v5 takes; v5 takes with the count key first')
removals = collections.defaultdict(collections.Counter)
for spec in specs:
    race, dirs = spec.split('=', 1)
    table = collections.defaultdict(collections.Counter)
    for raw in dirs.split(','):
        for path in glob.glob(os.path.join(raw, 'feedback', '*', '*.json.gz')):
            body = json.load(gzip.open(path)).get('body') or {}
            world = str(body.get('family'))[:12]
            calls = [c for s in body.get('interaction') or [] for c in s.get('calls') or []]
            stand, last = Stand(), {}
            for c in calls:
                args = c.get('args') if isinstance(c.get('args'), dict) else {}
                obs = c.get('observation')
                name = str(c.get('tool_name') or '')
                lines = write_lines(args)
                if len(lines) >= 2 and all(q > 0 for _, q in lines) and any(lines[0][1] > q for _, q in lines[1:]):
                    written = dict(lines)
                    got = answer_lines(obs, {i for i in written if i in stand.rows})
                    if not got:
                        form = 'flag' if true_flag(obs) else 'other'
                    else:
                        forms = set()
                        for line in got:
                            pid = next(v for v in line.values() if isinstance(v, str) and v in written)
                            first = v5_first(line)
                            if first == written[pid]:
                                forms.add('count first')
                            elif any(v == written[pid] for v in line.values() if isinstance(v, int) and not isinstance(v, bool)):
                                forms.add('other number first')
                            else:
                                forms.add('other')
                        form = 'other number first' if 'other number first' in forms else 'count first' if forms == {'count first'} else 'other'
                    row = table[(world, name, form)]
                    row['writes'] += 1
                    row['taken'] += bool(stand.cart_took(name, args, obs))
                    row['reordered'] += bool(stand.cart_took(name, args, reorder(obs, written)))
                words = [v for v in args.values() if isinstance(v, str) and REMOVE.search(v)]
                ids = [v for v in args.values() if isinstance(v, str) and PID.fullmatch(v)]
                if words and len(ids) == 1:
                    for line in answer_lines(obs, {ids[0]}):
                        now = v5_first(line)
                        if now and now > 0:
                            before = last.get(ids[0])
                            removals[(race, world, name)]['unknown' if before is None else before - now] += 1
                for line in answer_lines(obs, set(PID.findall(json.dumps(obs)))):
                    pid = next((v for v in line.values() if isinstance(v, str) and PID.fullmatch(v)), None)
                    count = v5_first(line)
                    if pid and count is not None:
                        last[pid] = count
                for i in PID.findall(json.dumps(obs)):
                    stand.rows[i] = True
    print(f'   race {race}:')
    for (world, name, form), row in sorted(table.items()):
        print(f"      {world} {name:16s} {form:18s} writes {row['writes']:4d}; v5 takes {row['taken']:4d}; with the count key first {row['reordered']:4d}")
print('\nPart 2. removals told by a word, answered with the line still listed with a count: the drop from the previous count')
for (race, world, name), drops in sorted(removals.items()):
    print(f'   race {race} {world} {name}: {sum(drops.values())} removals; drops {dict(sorted(drops.items(), key=str))}')
