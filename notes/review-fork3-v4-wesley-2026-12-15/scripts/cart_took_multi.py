"""fork_3 v4's cart-write check (`Cairn.cart_took`, change A2) on the recorded cart writes that name several listings
at once (a whole cart, or a list of lines), which cart_took_on_races.py leaves out. fork_3's own `cart_calls` writes a
whole cart in this form when the store's cart tool takes a list of lines.

A write counts here when its arguments name two or more listing ids, every whole number anywhere in them is above
zero, its tool's name is not a viewing or comparing one, and no argument says remove, release, delete, drop, minus or
clear. The check is copied from the frozen bytes by syntax tree and run on the same stand-in as cart_took_on_races.py
(the listing ids seen before the write; no tool schemas).

Printed: the writes the check refuses, with their answers; the shapes of the answers it calls taken; and every answer
it calls taken whose keys or text name a problem, with the next call and its answer, so each can be read.

usage: python3 -I -B cart_took_multi.py [--fail-key-extra=WORDS] AGENT_SOURCE RAW_DIR [RAW_DIR ...]
"""
import ast
import collections
import glob
import gzip
import json
import os
import re
import sys

extra = [a.split('=', 1)[1] for a in sys.argv[1:] if a.startswith('--fail-key-extra=')]
argv = [a for a in sys.argv[1:] if not a.startswith('--fail-key-extra=')]
source, raws = argv[0], argv[1:]
PID = re.compile(r'p-[0-9a-f]{12}')
tree = ast.parse(open(source, encoding='utf-8').read())
fail_key = next(n.value.value for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'FAIL_KEY')
fail_key = '|'.join([fail_key] + extra)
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


def keys(node):
    if isinstance(node, dict):
        return list(node) + [k for v in node.values() for k in keys(v)]
    if isinstance(node, list):
        return [k for v in node for k in keys(v)]
    return []


VIEW = re.compile(r'view|show|look|detail|open|compare|contrast|line_up|weigh|inspect|search|find|locate|hunt|summary|my_items|bag$', re.I)
REMOVE = re.compile(r'remove|release|delete|drop|minus|clear|subtract|decrease|take_out|out$', re.I)
PROBLEM = re.compile(r'issue|problem|fault|error|fail|warn|reject|invalid|denied|unknown|missing|absent|not_?found|no_such', re.I)
writes = 0
refused, shapes, problems = [], collections.Counter(), []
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
            words = ' '.join(strings(args))
            name = str(call.get('tool_name') or '')
            if len(ids) >= 2 and counts and all(c > 0 for c in counts) and not VIEW.search(name) and not REMOVE.search(words + ' ' + name):
                writes += 1
                where = f"{os.path.basename(raw.rstrip('/').rsplit('/raw', 1)[0])} {str(body.get('family'))[:12]} {os.path.basename(path)[:12]} call {at}"
                nxt = calls[at + 1] if at + 1 < len(calls) else {}
                follow = f"next: {nxt.get('tool_name')} {json.dumps(nxt.get('args'))[:90]} -> {json.dumps(nxt.get('observation'))[:150]}"
                if not cart_took(stand, name, args, obs):
                    refused.append((where, name, json.dumps(args)[:120], json.dumps(obs)[:200], follow))
                else:
                    if isinstance(obs, dict):
                        shape = json.dumps({k: (v if isinstance(v, (bool, type(None))) or (isinstance(v, str) and len(v) < 30 and not PID.fullmatch(v)) else type(v).__name__) for k, v in obs.items()}, sort_keys=True)
                    else:
                        shape = type(obs).__name__
                    shapes[shape] += 1
                    if any(PROBLEM.search(str(k)) for k in keys(obs)) or (isinstance(obs, str) and PROBLEM.search(obs)):
                        problems.append((where, name, json.dumps(args)[:120], json.dumps(obs)[:200], follow))
            for i in PID.findall(json.dumps(obs)):
                stand.rows[i] = True
print(f"{source}: cart_took on recorded writes that name several listings" + (f" (FAIL_KEY widened: {fail_key})" if extra else ''))
for raw in raws:
    print('   bodies from', raw)
print(f'   writes put to the check: {writes}; called refused: {len(refused)}')
for r in refused:
    print(f'      {r[0]}: {r[1]} {r[2]}\n         answer {r[3]}\n         {r[4]}')
print(f'   answers called taken: {sum(shapes.values())}, in {len(shapes)} shapes')
for shape, n in shapes.most_common(15):
    print(f'      {n:5d}  {shape[:140]}')
print(f'   answers called taken whose keys or text name a problem: {len(problems)}')
for r in problems:
    print(f'      {r[0]}: {r[1]} {r[2]}\n         answer {r[3]}\n         {r[4]}')
