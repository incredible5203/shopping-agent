"""Independent count of the question-plan calls in logged runs (written apart from Wesley's plan_calls.py).

A plan call is one whose first user text starts with the head of the agent's KM_PLAN constant (read by syntax
tree from the agent named; nothing is run). For each, by model and number of goals (tasks joined by '+' in the
episode id): the token limit and reasoning setting sent, the finish reason, whether the answer text holds a JSON
object with an "items" or plan key, its length, completion and reasoning tokens, and seconds.

usage: python3 -I -B plan_calls_kevin.py AGENT_SOURCE RUN_ROOT [RUN_ROOT ...]
"""
import ast
import collections
import glob
import json
import os
import statistics
import sys

src, roots = sys.argv[1], sys.argv[2:]
tree = ast.parse(open(src, encoding='utf-8').read())
consts = {n.targets[0].id: n.value.value for n in tree.body
          if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
          and isinstance(n.value, ast.Constant)}
head = consts['KM_PLAN'].strip()[:60]
heavy, light = consts['HEAVY'], consts['LIGHT']


def first_text(req):
    for m in req.get('messages', []):
        c = m.get('content')
        if isinstance(c, list):
            c = ''.join(p.get('text', '') for p in c if isinstance(p, dict))
        if c:
            return c
    return ''


for root in roots:
    rows = collections.defaultdict(list)
    episodes = set()
    for f in sorted(glob.glob(os.path.join(root, '*', 'calls.jsonl'))):
        for line in open(f):
            r = json.loads(line)
            ep = (os.path.basename(os.path.dirname(f)), r['episode'])
            episodes.add(ep)
            req = r.get('request') or {}
            if not first_text(req).strip().startswith(head):
                continue
            goals = r['episode'].split(':', 1)[-1].count('+') + 1
            resp = r.get('response') or {}
            ch = (resp.get('choices') or [{}])[0]
            text = ((ch.get('message') or {}).get('content') or '').strip()
            usage = resp.get('usage') or {}
            rt = (usage.get('completion_tokens_details') or {}).get('reasoning_tokens')
            side = 'heavy' if r['model'] == heavy else 'light' if r['model'] == light else r['model']
            rows[(goals, side)].append({
                'ep': ep, 'finish': ch.get('finish_reason'), 'chars': len(text),
                'json': '{' in text and '}' in text, 'max_tokens': req.get('max_tokens') or req.get('max_completion_tokens'),
                'reasoning': json.dumps(req.get('reasoning')), 'out': usage.get('completion_tokens'), 'think': rt,
                'sec': r.get('elapsed'), 'status': r.get('status')})
    print(f'== {root}: {len(episodes)} episodes')
    for (goals, side), rs in sorted(rows.items()):
        fin = collections.Counter(x['finish'] for x in rs)
        empty = sum(1 for x in rs if x['chars'] == 0)
        nojson = sum(1 for x in rs if not x['json'])
        sec = statistics.median(x['sec'] for x in rs if x['sec'] is not None)
        outs = [x['out'] for x in rs if x['out'] is not None]
        print(f"   {goals} goals {side:5}: {len(rs):3} calls; finish {dict(fin)}; empty {empty}; no JSON object {nojson}; "
              f"seconds median {sec:.1f}; output tokens median {statistics.median(outs) if outs else '-'}; "
              f"limits {sorted(set(str(x['max_tokens']) for x in rs))}; reasoning {sorted(set(x['reasoning'] for x in rs))}")
    light_rows = [x for (g, s), rs in rows.items() if s == 'light' for x in rs]
    for x in sorted(light_rows, key=lambda x: x['ep']):
        print(f"      light plan: {x['ep'][0]} {x['ep'][1][:40]}… finish {x['finish']}, {x['chars']} chars, out {x['out']}, thinking {x['think']}, {x['sec']} s")
