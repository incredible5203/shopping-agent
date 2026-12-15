"""fork_3 v4's cart-write check (`Cairn.cart_took`, change A2), put to every recorded cart write that adds a line in
the public race bodies, to see whether it would call a write refused that the store took.

The check is copied from the frozen bytes by syntax tree and run on a stand-in for the agent that holds only what the
check reads: the listing ids seen before the write (`rows`) and no tool schemas (race bodies do not carry them; the
schema rule only exempts removals, and only additions are put to it here). A write is an addition when its arguments
name one listing id and a whole number above zero, its tool's name is not a viewing or comparing one, and no argument
says remove, release, delete, drop, minus or clear.

A write the check refuses is listed with its answer, so each can be read, with two facts from the same episode: whether
the listing id appears in that answer or a later one, and whether an earlier addition of the same listing was taken (by
the check's own reading). A refused write of a line the cart already holds is a second addition, and a later cart
answer that shows the line does not mean the refused write was taken.

usage: python3 -I -B cart_took_on_races.py [--fail-key-extra=WORDS] AGENT_SOURCE RAW_DIR [RAW_DIR ...]
       --fail-key-extra adds alternatives to the check's FAIL_KEY (e.g. problem), to test a wider failure vocabulary
"""
import ast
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


VIEW = re.compile(r'view|show|look|detail|open|compare|contrast|line_up|weigh|inspect|search|find|locate|hunt|summary|my_items|bag$', re.I)
REMOVE = re.compile(r'remove|release|delete|drop|minus|clear|subtract|decrease|take_out|out$', re.I)
totals = {'writes': 0, 'refused by the check': 0}
refused = []
for raw in raws:
    for path in glob.glob(os.path.join(raw, 'feedback', '*', '*.json.gz')):
        body = json.load(gzip.open(path)).get('body') or {}
        calls = [c for s in body.get('interaction') or [] for c in s.get('calls') or []]
        stand = Stand()
        taken = set()
        for at, call in enumerate(calls):
            args = call.get('args') if isinstance(call.get('args'), dict) else {}
            obs = call.get('observation')
            ids = sorted(set(PID.findall(json.dumps(args))))
            counts = [v for v in args.values() if isinstance(v, int) and not isinstance(v, bool)]
            words = ' '.join(str(v) for v in args.values() if isinstance(v, str))
            name = str(call.get('tool_name') or '')
            if len(ids) == 1 and counts and all(c > 0 for c in counts) and not VIEW.search(name) and not REMOVE.search(words + ' ' + name):
                totals['writes'] += 1
                verdict = cart_took(stand, name, args, obs)
                if not verdict:
                    later = json.dumps([c.get('observation') for c in calls[at + 1:]])
                    seen_later = ids[0] in json.dumps(obs) or ids[0] in later
                    refused.append((os.path.basename(raw.rstrip('/')), body.get('family'), name, json.dumps(args)[:120], json.dumps(obs)[:240], seen_later, ids[0] in taken))
                    totals['refused by the check'] += 1
                else:
                    taken.add(ids[0])
            for i in PID.findall(json.dumps(obs)):
                stand.rows[i] = True
print(f"{source}: cart_took on recorded additions" + (f" (FAIL_KEY widened: {fail_key})" if extra else ""))
for raw in raws:
    print('   bodies from', raw)
print(f"   additions put to the check: {totals['writes']}; called refused: {totals['refused by the check']}")
print(f"   of those, the listing id appears in that answer or a later one: {sum(1 for r in refused if r[5])}")
print(f"   of those, an earlier addition of the same listing in the episode was taken: {sum(1 for r in refused if r[6])}")
for r in refused[:40]:
    print(f"      world {str(r[1])[:10]} {r[2]} {r[3]}\n         answer {r[4]}\n         id seen later: {r[5]}; same listing added and taken earlier: {r[6]}")
