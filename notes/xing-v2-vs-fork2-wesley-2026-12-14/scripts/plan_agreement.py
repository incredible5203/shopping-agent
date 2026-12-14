"""How much do two plans of the heavy model differ when the request is the same? A measure of chance for
plan_replay.py's comparisons, taken from runs already logged: where two runs of the same cell, task and seed sent
the identical question-plan request to the heavy model, their two answers are compared.

For each such pair, by the number of goals: the share of the first plan's picks found in the second, the share of
its hinted picks found among the second's hinted picks, and the share of items with the same first pick.

usage: python3 -I -B plan_agreement.py SOURCE REFERENCE_ROOT[,REFERENCE_ROOT...] OTHER_ROOT
"""
import ast
import collections
import glob
import json
import os
import re
import statistics
import sys

source, refs, other = sys.argv[1], sys.argv[2].split(','), sys.argv[3]
tree = ast.parse(open(source, encoding='utf-8').read())
consts = {n.targets[0].id: n.value.value for n in tree.body
          if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and isinstance(n.value, ast.Constant)}
HEAVY, HEAD = consts['HEAVY'], ' '.join(consts['KM_PLAN'].split())[:40]
ID = re.compile(r'toolu_[A-Za-z0-9]+|call_[A-Za-z0-9]+')


def text_of(message):
    c = message.get('content')
    if isinstance(c, list):
        c = ' '.join(str(p.get('text', '')) for p in c if isinstance(p, dict))
    return str(c or '')


def picks_of(content):
    text = content.strip()
    got = None
    for candidate in (text, text[text.find('{'):text.rfind('}') + 1] if 0 <= text.find('{') < text.rfind('}') else ''):
        try:
            got = json.loads(candidate) if candidate else None
        except ValueError:
            got = None
        if isinstance(got, dict):
            break
    if not isinstance(got, dict):
        got, end, reader = None, 0, json.JSONDecoder()
        while True:
            at = text.find('{', end)
            if at < 0:
                break
            try:
                value, end = reader.raw_decode(text, at)
            except ValueError:
                break
            got = value if isinstance(value, dict) else got
    asks = got.get('ask') if isinstance(got, dict) else None
    return [a for a in asks if isinstance(a, dict)] if isinstance(asks, list) else None


def shape(picks):
    key = lambda a: (str(a.get('item')), ' '.join(str(a.get('label') or '').lower().split()))
    first = {}
    for a in picks:
        first.setdefault(str(a.get('item')), key(a)[1])
    return {key(a) for a in picks}, {key(a) for a in picks if str(a.get('hint') or '').strip()}, first


def plans(root):
    out = {}
    for run in sorted(glob.glob(os.path.join(root, '*-s[0-9]*/'))):
        if not os.path.exists(run + 'summary.json'):
            continue
        cell = os.path.basename(run.rstrip('/')).split('-')[0]
        for line in open(run + 'calls.jsonl'):
            r = json.loads(line)
            messages = (r.get('request') or {}).get('messages') or []
            if r.get('model') == HEAVY and ' '.join(text_of(messages[0])[:200].split()).startswith(HEAD):
                resp = r.get('response') if isinstance(r.get('response'), dict) else {}
                answer = text_of(((resp.get('choices') or [{}])[0] or {}).get('message') or {})
                out[(cell, r['episode'].split(':', 1)[1])] = (ID.sub('ID', json.dumps(messages, sort_keys=True, ensure_ascii=False)), picks_of(answer))
    return out


a = {}
for root in refs:
    a.update(plans(root))
b = plans(other)
pairs = collections.defaultdict(list)
both = 0
for key in sorted(set(a) & set(b)):
    both += 1
    if a[key][0] != b[key][0] or not a[key][1] or not b[key][1]:
        continue
    x, xh, xf = shape(a[key][1])
    y, yh, yf = shape(b[key][1])
    pairs[len(key[1].split('+'))].append((len(x & y) / max(1, len(x)), len(xh & yh) / len(xh) if xh else None, sum(yf.get(i) == v for i, v in xf.items()) / max(1, len(xf)), x == y))
print(f'episodes both sets hold with a plan by the heavy model: {both}; of them with the identical plan request: {sum(len(v) for v in pairs.values())}')
print('   goals  pairs  picks in common  hinted picks in common  same first pick of an item  plans with the same picks')
mean = lambda v: f'{100 * statistics.mean(v):3.0f}%' if v else '  - '
for goals in sorted(pairs):
    v = pairs[goals]
    print(f"   {goals:5d}  {len(v):5d}  {mean([c for c, *_ in v]):>15s}  {mean([h for _, h, _, _ in v if h is not None]):>22s}  {mean([f for _, _, f, _ in v]):>26s}  {sum(e for *_, e in v):5d}")
everything = [x for v in pairs.values() for x in v]
if everything:
    print(f"   all    {len(everything):5d}  {mean([c for c, *_ in everything]):>15s}  {mean([h for _, h, _, _ in everything if h is not None]):>22s}  {mean([f for _, _, f, _ in everything]):>26s}  {sum(e for *_, e in everything):5d}")
