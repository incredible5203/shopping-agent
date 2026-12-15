"""Where in XING v2's own pipeline a held-back need is lost, on the replica's one-item tasks that hold one.

For each episode: the question plan's answer (the heavy model's list of picks, each an item, a label and a hint),
read from the call log; the held-back property, read from the replica's task data; the messages sent to the
shopper, from the world record. The need is placed in one class:
- not in the plan: no pick's label names the property;
- in the plan, rank N: the first pick that names it is the N-th pick for its item; hinted or not;
then whether a message named it, and whether the episode passed.

usage: python3 -I -B plan_rank_of_need.py SOURCE RUN_ROOT [RUN_ROOT ...]     (one-item run folders CELL-ARM-sSEED)
"""
import ast
import collections
import glob
import json
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r20_replica_world as RW  # noqa: E402

source, roots = sys.argv[1], sys.argv[2:]
tree = ast.parse(open(source, encoding='utf-8').read())
KM_PLAN = next(n.value.value for n in tree.body if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
               and n.targets[0].id == 'KM_PLAN' and isinstance(n.value, ast.Constant))
HEAD = ' '.join(KM_PLAN.split())[:40]
STORE = RW.Store.get()
norm = lambda t: ' '.join(re.sub(r'[^a-z0-9]+', ' ', str(t).lower()).split())


def held_names(task):
    out = []
    for need in STORE.tasks[task].get('hidden_needs') or []:
        text = norm(need.get('reveal') or '')
        m = re.search(r'(?:comes to|under|for|keep|on|that|answer on|firm on|as far as) ([a-z ]+?) (?:is|should|stays|locked|coming|i ll|that s|so|when|except|because)', text)
        if m:
            out.append(m.group(1).strip())
    return out


def text_of(message):
    c = message.get('content')
    if isinstance(c, list):
        c = ' '.join(str(p.get('text', '')) for p in c if isinstance(p, dict))
    return str(c or '')


def picks_of(content):
    text = content.strip()
    at, end = text.find('{'), text.rfind('}')
    for candidate in (text, text[at:end + 1] if 0 <= at < end else ''):
        try:
            got = json.loads(candidate) if candidate else None
        except ValueError:
            got = None
        if isinstance(got, dict) and isinstance(got.get('ask'), list):
            return [a for a in got['ask'] if isinstance(a, dict)]
    return None


table = collections.Counter()
rows = collections.defaultdict(collections.Counter)
for root in roots:
    for run in sorted(glob.glob(os.path.join(root, '[ABCD]-*-s[0-9]*/'))):
        plans = {}
        for line in open(run + 'calls.jsonl'):
            r = json.loads(line)
            msgs = (r.get('request') or {}).get('messages') or []
            if msgs and ' '.join(text_of(msgs[0])[:200].split()).startswith(HEAD):
                resp = r.get('response') if isinstance(r.get('response'), dict) else {}
                plans[r['episode']] = picks_of(text_of(((resp.get('choices') or [{}])[0] or {}).get('message') or {}))
        for line in open(run + 'episodes.jsonl'):
            e = json.loads(line)
            names = held_names(e['task'])
            if not names:
                continue
            picks = plans.get(e['episode'])
            world = glob.glob(os.path.join(run, 'worlds', f"*-{e['task']}.json"))
            sent = [norm(m) for m in json.load(open(world[0])).get('messages') or []] if world else []
            named = any(n in m for n in names for m in sent)
            passed = bool((e.get('verdict') or {}).get('correct'))
            if picks is None:
                cls = 'no plan read'
            else:
                ranks = [i + 1 for i, p in enumerate(picks) if any(n in norm(p.get('label')) or norm(p.get('label')) in n for n in names if norm(p.get('label')))]
                hinted = [p for p in picks if str(p.get('hint') or '').strip() and any(n in norm(p.get('label')) for n in names)]
                if not ranks:
                    cls = 'not in the plan'
                else:
                    cls = f"in the plan, rank {min(ranks[0], 4) if ranks[0] < 4 else '4+'}" + (', hinted' if hinted else ', not hinted')
            rows[cls]['episodes'] += 1
            rows[cls]['named in a message'] += named
            rows[cls]['passed'] += passed
            rows[cls]['tasks:' + e['task']] += 1
print('one-item replica episodes whose task holds a need back, by where the plan put the held-back property')
print(f"   {'class':34s} episodes  named in a message  passed   tasks")
for cls in sorted(rows):
    c = rows[cls]
    tasks = {k[6:]: v for k, v in c.items() if k.startswith('tasks:')}
    print(f"   {cls:34s} {c['episodes']:8d}  {c['named in a message']:18d}  {c['passed']:6d}   {', '.join(f'{t} {n}' for t, n in sorted(tasks.items()))}")
