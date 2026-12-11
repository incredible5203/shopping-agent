"""How often the three v8 rules can act: approval duties, replies to approval questions, and a silent check model.

Three sources, read only:
1. The qualifying record (notes/qualifying-replica/data/episodes.jsonl.gz, 4,453 episodes, many agents): agent
   messages that ask to place the order, and the shopper's reply class (approval_replies.py's classes).
2. The qualifying requests (tasks.json.gz, 30): wording that sets an approval duty.
3. fork_2's own paid runs (forks/fork_2/eval/run*/events): the procedure steps the agent read, by stage and kind; and
   the episodes whose check model gave no verdict or whose ceiling refused a call, with their labels.

The race record is read by approval_replies.py (races 49 and 50, outside the repository).

Usage: python3 -I rules_exposure.py REPO_ROOT
"""
import collections
import glob
import gzip
import json
import os
import re
import runpy
import sys

ROOT = sys.argv[1]
A = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'approval_replies.py'), run_name='lib')

print('1. The qualifying record: approval questions and the shopper reply')
classes, after, examples = collections.Counter(), collections.defaultdict(collections.Counter), collections.defaultdict(list)
total = 0
for line in gzip.open(f'{ROOT}/notes/qualifying-replica/data/episodes.jsonl.gz', 'rt'):
    e = json.loads(line)
    total += 1
    pairs = []
    for s in e.get('steps') or []:
        if s.get('shopper_message'):
            args = s.get('args') if isinstance(s.get('args'), dict) else {}
            text = ' '.join(v if isinstance(v, str) else ' '.join(map(str, v)) if isinstance(v, list) else '' for v in args.values())
            pairs.append((text, str(s['shopper_message'])))
    asks = [(q, a) for q, a in pairs if A['ASK'].search(q)]
    if asks:
        q, a = asks[-1]
        c = A['reply_class'](a)
        classes[c] += 1
        after[c][e.get('failure_category') or ('correct' if e.get('passed') else '-')] += 1
        if len(examples[c]) < 3:
            examples[c].append((q[:80], a[:90]))
print(f'   episodes {total}; with an approval question {sum(classes.values())}: {dict(classes)}')
for c, rows in examples.items():
    for q, a in rows:
        print(f'   [{c}] Q {q!r} | A {a!r}')
for c, row in after.items():
    print(f'   {c}: {dict(row.most_common())}')

print('\n2. The qualifying requests: approval wording')
tasks = json.load(gzip.open(f'{ROOT}/notes/qualifying-replica/data/tasks.json.gz'))
pat = re.compile(r"(approv|okay|ok'd|confirm|check with me|sign[- ]off|green light|go-ahead|run it by me|before (you|placing|ordering) (order|buy|place))", re.I)
print(f'   {sum(1 for t in tasks.values() if pat.search(t.get("goal_text") or ""))} of {len(tasks)} requests')

print("\n3. fork_2's paid runs: procedure steps read, and the check model")
steps, kinds_seen = collections.Counter(), {}
tot = collections.Counter()
for r in sorted(glob.glob(f'{ROOT}/forks/fork_2/eval/run*')):
    labels = {}
    p = os.path.join(r, 'episodes.jsonl')
    if os.path.exists(p):
        for line in open(p):
            e = json.loads(line)
            labels[e['episode'].split(':', 1)[1]] = (e.get('verdict') or {}).get('category')
    for f in glob.glob(os.path.join(r, 'events', '*.json')):
        try:
            ev = json.load(open(f))
        except Exception:
            continue
        tot['episodes'] += 1
        brief = next((x.get('brief') for x in ev if x.get('kind') == 'brief'), None) or {}
        for s in brief.get('process') or []:
            if isinstance(s, dict):
                text = s.get('step', '').lower()
                kind = ('approval' if re.search(r'approv|\bok(ay)?\b|confirm|permission|go-ahead|sign', text) else
                        'tell or show' if re.search(r'\b(tell|give|inform|let .* know|share|report|state|show|send)\b', text) else
                        'ask' if re.search(r'\bask\b', text) else 'other')
                key = (s.get('when'), kind)
                steps[key] += 1
                kinds_seen.setdefault(key, text[:90])
        key = os.path.basename(f)[3:-5]
        if any(x.get('kind') == 'check' and not isinstance(x.get('got'), dict) for x in ev):
            tot[f'check without a verdict -> {labels.get(key)}'] += 1
        if any(x.get('kind') == 'spend_skip' for x in ev):
            tot['ceiling refused a call'] += 1
print(f'   episodes {tot.pop("episodes")}')
for (when, kind), n in steps.most_common():
    print(f'   step {when:7s} {kind:13s} {n:4d}  e.g. {kinds_seen[(when, kind)]!r}')
for k, n in tot.items():
    print(f'   {k}: {n}')
