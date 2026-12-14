"""Every question-plan call of logged runs: which model made it, how long it took, what it cost, how its tokens
split, why it stopped and whether it returned a plan. Then every call of any kind that stopped at its token limit
or returned nothing, and, by the number of goals, how long episodes ran.

The plan's prompt is known by the head of the source's own constant (taken by syntax tree; nothing is run).

usage: python3 -I -B plan_calls.py SOURCE RUN_ROOT [RUN_ROOT ...]     (run folders named CELL-ARM-sSEED)
"""
import ast
import collections
import glob
import json
import os
import statistics
import sys

source, roots = sys.argv[1], sys.argv[2:]
tree = ast.parse(open(source, encoding='utf-8').read())
PLAN = next(n.value.value for n in tree.body if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
            and n.targets[0].id == 'KM_PLAN' and isinstance(n.value, ast.Constant))
HEAD = ' '.join(PLAN.split())[:40]


def text_of(message):
    c = message.get('content')
    if isinstance(c, list):
        c = ' '.join(str(p.get('text', '')) for p in c if isinstance(p, dict))
    return str(c or '')


def picks_of(content):
    """The plan's picks, read as the source reads a model's JSON answer: the whole text, else the span from the first
    brace to the last, else the last object of several."""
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
    return asks if isinstance(asks, list) else None


for root in roots:
    print(f'== {root}')
    plans, stopped, empty, total = [], collections.Counter(), collections.Counter(), 0
    walls = collections.defaultdict(list)
    turns = collections.defaultdict(list)
    for run in sorted(glob.glob(os.path.join(root, '*-s[0-9]*/'))):
        if not os.path.exists(run + 'summary.json'):
            continue
        cell = os.path.basename(run.rstrip('/')).split('-')[0]
        loops = collections.Counter()
        for line in open(run + 'calls.jsonl'):
            r = json.loads(line)
            total += 1
            q = r.get('request') or {}
            head = ' '.join(text_of((q.get('messages') or [{}])[0])[:200].split())
            resp = r.get('response') if isinstance(r.get('response'), dict) else {}
            choice = (resp.get('choices') or [{}])[0] or {}
            msg = choice.get('message') or {}
            content = text_of(msg)
            kind = 'loop turn' if q.get('tools') else head[:34]
            loops[r['episode']] += bool(q.get('tools'))
            if choice.get('finish_reason') == 'length':
                stopped[kind] += 1
            if not content.strip() and not msg.get('tool_calls'):
                empty[kind] += 1
            if head.startswith(HEAD):
                usage = resp.get('usage') or {}
                picks = picks_of(content)
                goals = len(r['episode'].split(':', 1)[1].split('+'))
                plans.append(dict(cell=cell, goals=goals, heavy='sonnet' in str(r.get('model')), seconds=r.get('elapsed') or 0.0, cost=r.get('cost') or 0.0,
                                  out=usage.get('completion_tokens') or 0, thought=(usage.get('completion_tokens_details') or {}).get('reasoning_tokens') or 0,
                                  limit=q.get('max_tokens'), effort=(q.get('reasoning') or {}).get('effort'), finish=choice.get('finish_reason'), chars=len(content),
                                  picks=len(picks) if picks is not None else None))
        for line in open(run + 'episodes.jsonl'):
            e = json.loads(line)
            goals = len(e['task'].split('+'))
            walls[goals].append(e.get('wall_seconds') or 0.0)
            turns[goals].append(loops.get(e['episode'], 0))
    print('   question plans, by goals and model: calls; returned a plan; stopped at the token limit; seconds (median, largest); cost (median); output tokens (median) of which thinking (median); token limit; effort asked')
    groups = collections.defaultdict(list)
    for p in plans:
        groups[(p['goals'], 'heavy' if p['heavy'] else 'light')].append(p)
    for (goals, model), g in sorted(groups.items()):
        print(f"      {goals} goals, {model:5s}: {len(g):3d}; a plan {sum(p['picks'] is not None for p in g):3d}; at the limit {sum(p['finish'] == 'length' for p in g):3d}; "
              f"{statistics.median(p['seconds'] for p in g):5.1f} s, {max(p['seconds'] for p in g):5.1f} s; ${statistics.median(p['cost'] for p in g):.4f}; "
              f"{statistics.median(p['out'] for p in g):6.0f} of which {statistics.median(p['thought'] for p in g):6.0f}; limit {sorted({p['limit'] for p in g})}; effort {sorted({str(p['effort']) for p in g})}")
    print(f"   calls of any kind: {total}; stopped at the token limit: {sum(stopped.values())} {dict(stopped)}; returned nothing: {sum(empty.values())} {dict(empty)}")
    print('   episodes by goals: seconds (median, largest), over 200 seconds; loop turns (median, largest)')
    for goals in sorted(walls):
        w, t = walls[goals], turns[goals]
        print(f"      {goals} goals ({len(w):3d}): {statistics.median(w):5.0f} s, {max(w):5.0f} s, {sum(x > 200 for x in w)} over 200 s; turns {statistics.median(t):.0f}, {max(t)}")
