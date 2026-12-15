"""A rule for cart-write answers that does not depend on how a store words its failures, put to every recorded cart
write that adds lines in races 50-54 (one listing or several), beside fork_3 v4's `Cairn.cart_took`.

The rule: an answer is positive evidence that the write was taken when it holds a true flag anywhere (to three levels),
or when every written listing id appears in it (a cart listing or an echo). Anything else is unknown, and the agent
would read the cart once before noting the line. The check is copied from the frozen bytes by syntax tree and run on
the same stand-in as cart_took_on_races.py.

A write counts when its arguments name one or more listing ids, every whole number anywhere in them is above zero,
its tool's name is not a viewing or comparing one, and no argument says remove, release, delete, drop, minus or clear.

Printed: writes by the check's verdict and the rule's verdict; every answer the rule calls unknown that the check
calls taken, with the next call and its answer, so each can be read.

usage: python3 -I -B positive_evidence.py AGENT_SOURCE RAW_DIR [RAW_DIR ...]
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
namespace = {'re': re, 'FAIL_KEY': fail_key, 'Any': object,
             '_dump': lambda v: json.dumps(v, ensure_ascii=False, separators=(',', ':'))}
exec(compile(ast.Module(body=[method], type_ignores=[]), 'cart_took', 'exec'), namespace)
cart_took = namespace['cart_took']


class Stand:
    def __init__(self):
        self.schemas, self.rows = {}, {}


def ints(node):
    if isinstance(node, bool):
        return []
    if isinstance(node, int):
        return [node]
    if isinstance(node, dict):
        return [i for v in node.values() for i in ints(v)]
    if isinstance(node, list):
        return [i for v in node for i in ints(v)]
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


VIEW = re.compile(r'view|show|look|detail|open|compare|contrast|line_up|weigh|inspect|search|find|locate|hunt|summary|my_items|bag$', re.I)
REMOVE = re.compile(r'remove|release|delete|drop|minus|clear|subtract|decrease|take_out|out$', re.I)
tally = collections.Counter()
unknown_taken = []
for raw in raws:
    for path in sorted(glob.glob(os.path.join(raw, 'feedback', '*', '*.json.gz'))):
        body = json.load(gzip.open(path)).get('body') or {}
        calls = [c for s in body.get('interaction') or [] for c in s.get('calls') or []]
        stand = Stand()
        for at, call in enumerate(calls):
            args = call.get('args') if isinstance(call.get('args'), dict) else {}
            obs = call.get('observation')
            ids = sorted(set(PID.findall(json.dumps(args))))
            counts = ints(args)
            name = str(call.get('tool_name') or '')
            if ids and counts and all(c > 0 for c in counts) and not VIEW.search(name) and not REMOVE.search(' '.join(strings(args)) + ' ' + name):
                took = cart_took(stand, name, args, obs)
                text = json.dumps(obs)
                positive = true_flag(obs) or all(i in text for i in ids)
                tally[('one listing' if len(ids) == 1 else 'several', 'taken' if took else 'refused', 'positive' if positive else 'unknown')] += 1
                if took and not positive:
                    nxt = calls[at + 1] if at + 1 < len(calls) else {}
                    unknown_taken.append((f"{os.path.basename(raw.rstrip('/').rsplit('/raw', 1)[0])} {str(body.get('family'))[:12]} {os.path.basename(path)[:12]} call {at}",
                                          name, json.dumps(args)[:110], text[:160],
                                          f"next: {nxt.get('tool_name')} {json.dumps(nxt.get('args'))[:80]} -> {json.dumps(nxt.get('observation'))[:130]}"))
            for i in PID.findall(json.dumps(obs)):
                stand.rows[i] = True
print(f'{source}: cart writes that add lines, races 50-54, by cart_took and by the positive-evidence rule')
for raw in raws:
    print('   bodies from', raw)
for key, n in sorted(tally.items()):
    print(f'   {key[0]:11s}  cart_took {key[1]:7s}  rule {key[2]:8s}: {n}')
print(f'   called taken by cart_took, unknown by the rule: {len(unknown_taken)}')
for r in unknown_taken:
    print(f'      {r[0]}: {r[1]} {r[2]}\n         answer {r[3]}\n         {r[4]}')
