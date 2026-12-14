"""Two agents run on the same cells, tasks and seed: where do their model requests first differ, and why?

For each paired episode the logged calls are compared in order. A request is the model, the messages, the token
limit, the tools and the reasoning setting; tool-call identifiers, which the provider makes up, are set aside. The
first request that differs is classed by what came before it:
- "after an earlier answer differed": the two runs had already received different answers from a model (or the
  store), so the difference is the models' own variation and says nothing about the code;
- "with all earlier answers identical": the two agents built different requests from the same history. That is a
  difference of code, and each such case is printed.

usage: python3 -I -B pair_requests.py REFERENCE_ROOT[,REFERENCE_ROOT...] OTHER_ROOT
       (run folders named CELL-ARM-sSEED under each root; cells are paired by name)
"""
import collections
import glob
import json
import os
import re
import sys

refs, other = sys.argv[1].split(','), sys.argv[2]
ID = re.compile(r'toolu_[A-Za-z0-9]+|call_[A-Za-z0-9]+')
FIELDS = ('model', 'messages', 'max_tokens', 'tools', 'tool_choice', 'reasoning', 'temperature')


def request_of(row):
    q = row.get('request') or {}
    return ID.sub('ID', json.dumps({k: q.get(k) for k in FIELDS}, sort_keys=True, ensure_ascii=False))


def answer_of(row):
    resp = row.get('response') if isinstance(row.get('response'), dict) else {}
    msg = ((resp.get('choices') or [{}])[0] or {}).get('message') or {}
    calls = [((t.get('function') or {}).get('name'), (t.get('function') or {}).get('arguments')) for t in (msg.get('tool_calls') or [])]
    return json.dumps({'content': msg.get('content'), 'tool_calls': calls}, sort_keys=True, ensure_ascii=False)


def load(root):
    out = {}
    for run in sorted(glob.glob(os.path.join(root, '*-s[0-9]*/'))):
        if not os.path.exists(run + 'summary.json'):
            continue
        cell = os.path.basename(run.rstrip('/')).split('-')[0]
        for line in open(run + 'calls.jsonl'):
            r = json.loads(line)
            out.setdefault((cell, r['episode'].split(':', 1)[1]), []).append(r)
    return out


a = {}
for root in refs:
    a.update(load(root))
b = load(other)
pairs = sorted(set(a) & set(b))
kinds, where, cases = collections.Counter(), collections.defaultdict(collections.Counter), []
same_first = same_lead = 0
for key in pairs:
    x, y = a[key], b[key]
    same_first += answer_of(x[0]) == answer_of(y[0])
    verdict = None
    for i in range(min(len(x), len(y))):
        if request_of(x[i]) != request_of(y[i]):
            code = all(answer_of(x[j]) == answer_of(y[j]) for j in range(i))
            verdict = ('with all earlier answers identical' if code else 'after an earlier answer differed', i)
            if code:
                qx, qy = x[i].get('request') or {}, y[i].get('request') or {}
                cases.append((key, i, [f for f in FIELDS if f != 'messages' and qx.get(f) != qy.get(f)], x[i].get('model'), y[i].get('model')))
            break
        same_lead += 1
    verdict = verdict or ('no request differs over the calls both made', min(len(x), len(y)))
    kinds[verdict[0]] += 1
    where[verdict[0]][verdict[1]] += 1
print(f'paired episodes {len(pairs)} ({len(a)} and {len(b)} in the two sets); requests identical before the first difference: {same_lead} in all')
print(f'the first answer of an episode (the request reading) is the same in the two runs: {same_first} of {len(pairs)}')
for k, n in kinds.most_common():
    print(f'   the first differing request comes {k}: {n} episodes; at call number {sorted((i + 1, c) for i, c in where[k].items())}')
for (cell, task), i, fields, mx, my in cases:
    print(f'      {cell} {task[:60]}: call {i + 1}; fields that differ beside the messages: {fields or "none"}; models {mx} / {my}')
