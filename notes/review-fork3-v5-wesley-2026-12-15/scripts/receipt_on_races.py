"""fork_3 v5's receipt check (`Cairn.cart_took`, change A2') put to every recorded cart write in races 50-54. v5 also
runs it on the model's own cart writes (`run_calls`), so these writes are the shapes it meets in a race.

The check is copied from the frozen bytes by syntax tree and run on a stand-in that holds what it reads:
- `rows`: the listing ids seen in earlier answers of the episode;
- no tool schemas, and a cart view under the role `cart_view`;
- `act` of the cart view returns the episode's next recorded cart-like answer (a later call whose arguments name no
  listing and whose tool name speaks of a cart, bag, basket, selection or items), or nothing when there is none;
- room for the read (`left` 100, `tail` 0).
So "cart read" below means the check asked the store for one more step; the answer it then judges is the episode's
next cart view as recorded, which may come some calls later than v5's read would.

A write is an addition when it names one or more listing ids and every whole number in its arguments is above zero,
and a removal when some whole number is zero or below or an argument says remove, release, delete, drop, minus or
clear; viewing tools are left out. Each write is also read by the positive-evidence rule of the v4 review's
`positive_evidence.py` (a true flag to three levels, or every written id in the answer), as a reference.

Printed: for additions and removals, the check's verdicts with and without a cart read; the known refusals (the five
explicit ones and the four of W3) with v5's verdict; every write the check refuses or sends to a cart read while the
reference finds positive evidence, so each can be read.

usage: python3 -I -B receipt_on_races.py AGENT_SOURCE RAW_DIR [RAW_DIR ...]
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


class Stand:
    cart_took = namespace['cart_took']

    def __init__(self, calls):
        self.schemas, self.rows, self.roles = {'VIEW': {}}, {}, {'cart_view': 'VIEW'}
        self.calls, self.at, self.reads = calls, 0, 0

    def left(self):
        return 100

    def tail(self):
        return 0

    def act(self, name, args):
        self.reads += 1
        for later in self.calls[self.at + 1:]:
            a = later.get('args') if isinstance(later.get('args'), dict) else {}
            if not PID.findall(json.dumps(a)) and CARTISH.search(str(later.get('tool_name') or '')):
                return {'observation': later.get('observation')}
        return None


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


KNOWN = {'LIMIT', 'BEYOND_CAP', 'NO_SUCH_ID', 'problem_text', 'call_issue', 'issue_text'}
tally = collections.Counter()
known, odd = [], []
for raw in raws:
    for path in sorted(glob.glob(os.path.join(raw, 'feedback', '*', '*.json.gz'))):
        body = json.load(gzip.open(path)).get('body') or {}
        calls = [c for s in body.get('interaction') or [] for c in s.get('calls') or []]
        stand = Stand(calls)
        for at, call in enumerate(calls):
            args = call.get('args') if isinstance(call.get('args'), dict) else {}
            obs = call.get('observation')
            ids = sorted(set(PID.findall(json.dumps(args))))
            counts = ints(args)
            name = str(call.get('tool_name') or '')
            words = ' '.join(strings(args)) + ' ' + name
            if ids and counts and not VIEW.search(name):
                kind = 'removal' if (any(c <= 0 for c in counts) or REMOVE.search(words)) else 'addition'
                stand.at, before = at, stand.reads
                took = stand.cart_took(name, args, obs)
                read = stand.reads > before
                text = json.dumps(obs)
                positive = true_flag(obs) or all(i in text for i in ids)
                tally[(kind, 'taken' if took else 'refused', 'after a cart read' if read else 'directly')] += 1
                where = f"{os.path.basename(raw.rstrip('/').rsplit('/raw', 1)[0])} {str(body.get('family'))[:12]} {os.path.basename(path)[:12]} call {at}"
                row = (where, kind, name, json.dumps(args)[:110], text[:170], 'taken' if took else 'refused', read)
                if any(k in text for k in KNOWN) and kind == 'addition':
                    known.append(row)
                elif positive and (not took or read):
                    odd.append(row)
            for i in PID.findall(json.dumps(obs)):
                stand.rows[i] = True
print(f'{source}: the receipt check on recorded cart writes, races 50-54')
for raw in raws:
    print('   bodies from', raw)
for key, n in sorted(tally.items()):
    print(f'   {key[0]:8s}  {key[1]:7s} {key[2]:17s}: {n}')
print(f'   additions whose answer carries a known refusal word ({", ".join(sorted(KNOWN))}): {len(known)}')
for r in known:
    print(f'      {r[0]}: {r[2]} {r[3]}\n         answer {r[4]}\n         v5: {r[5]}{" after a cart read" if r[6] else ""}')
print(f'   writes with positive evidence that the check refuses or sends to a cart read: {len(odd)}')
for r in odd[:60]:
    print(f'      {r[0]} ({r[1]}): {r[2]} {r[3]}\n         answer {r[4]}\n         v5: {r[5]}{" after a cart read" if r[6] else ""}')
