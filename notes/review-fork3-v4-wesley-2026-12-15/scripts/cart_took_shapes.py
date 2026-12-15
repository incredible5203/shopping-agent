"""The other side of cart_took_on_races.py: the store answers that fork_3 v4's cart-write check (`Cairn.cart_took`,
change A2) calls taken, grouped by shape, to look for a refusal it misses.

Same additions and the same stand-in as cart_took_on_races.py. An answer's shape is its keys, with short strings,
flags and nulls kept and other values replaced by their type. Answers that carry a negative word and no success flag
are listed apart, so each can be read.

usage: python3 -I -B cart_took_shapes.py AGENT_SOURCE RAW_DIR [RAW_DIR ...]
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


VIEW = re.compile(r'view|show|look|detail|open|compare|contrast|line_up|weigh|inspect|search|find|locate|hunt|summary|my_items|bag$', re.I)
REMOVE = re.compile(r'remove|release|delete|drop|minus|clear|subtract|decrease|take_out|out$', re.I)
NEGATIVE = re.compile(r"\b(?:not|no|cannot|can't|unable|unavailable|out of stock|sold out|exceed|over|limit|cap|max|insufficient|reject|declin|false)\b", re.I)
SUCCESS = re.compile(r'"(?:accepted|went_through|worked|ok|success|done|added|placed)"\s*:\s*true')
shapes = collections.Counter()
negative = collections.Counter()
for raw in raws:
    for path in glob.glob(os.path.join(raw, 'feedback', '*', '*.json.gz')):
        body = json.load(gzip.open(path)).get('body') or {}
        calls = [c for s in body.get('interaction') or [] for c in s.get('calls') or []]
        stand = Stand()
        for call in calls:
            args = call.get('args') if isinstance(call.get('args'), dict) else {}
            obs = call.get('observation')
            ids = sorted(set(PID.findall(json.dumps(args))))
            counts = [v for v in args.values() if isinstance(v, int) and not isinstance(v, bool)]
            words = ' '.join(str(v) for v in args.values() if isinstance(v, str))
            name = str(call.get('tool_name') or '')
            if len(ids) == 1 and counts and all(c > 0 for c in counts) and not VIEW.search(name) and not REMOVE.search(words + ' ' + name):
                if cart_took(stand, name, args, obs):
                    if isinstance(obs, dict):
                        shape = json.dumps({k: (v if isinstance(v, (bool, type(None))) or (isinstance(v, str) and len(v) < 30 and not PID.fullmatch(v)) else type(v).__name__) for k, v in obs.items()}, sort_keys=True)
                    else:
                        shape = type(obs).__name__
                    shapes[shape] += 1
                    text = json.dumps(obs)
                    if NEGATIVE.search(text[:300]) and not SUCCESS.search(text):
                        negative[text[:150]] += 1
            for i in PID.findall(json.dumps(obs)):
                stand.rows[i] = True
print(f'{source}: answers to additions that cart_took calls taken: {sum(shapes.values())}, in {len(shapes)} shapes')
for shape, n in shapes.most_common(12):
    print(f'   {n:5d}  {shape[:140]}')
print(f'   other shapes: {sum(n for s, n in shapes.most_common()[12:])} answers')
print(f'answers called taken with a negative word in their first 300 characters and no success flag: {sum(negative.values())}')
for text, n in negative.most_common(12):
    print(f'   {n:3d}  {text}')
