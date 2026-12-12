"""Audit of planner recordings already paid for (read-only over forks/fork_2/eval): which runs hold brief/plan calls
for the control copy and for v8/v12, whether their request texts match, which model made the plan, plan_light traces,
and per-call costs. Nothing is executed; only recorded JSON is read."""
import collections, difflib, glob, gzip, json, os, statistics
EVAL = '/work/_tensor/oro/private/oro/forks/fork_2/eval'


def load(d):
    d = os.path.join(EVAL, d)
    fn = d + '/calls.jsonl' if os.path.exists(d + '/calls.jsonl') else d + '/calls.jsonl.gz'
    op = gzip.open if fn.endswith('.gz') else open
    return [json.loads(l) for l in op(fn, 'rt')]


def text(r):
    c = r['request']['messages'][-1]['content']
    if isinstance(c, list):
        c = ' '.join(x.get('text', '') for x in c if isinstance(x, dict))
    return c


def kind(t):
    return ('plan' if t.startswith('You choose the questions') else 'brief' if t.startswith('You prepare a shopping task')
            else 'forbid' if t.startswith('Read the shopper') else 'hear' if t.startswith('A shopping agent asked') else 'other')


runs = ['run03-v8-vs-f2-replica', 'run07-v8-vs-f2-longbasket4', 'run08-v8-vs-f2pg-longbasket4', 'run10-v8-vs-f2ph-replica',
        'run11-v8-vs-f2ph-longbasket4', 'run51-f2v9-longbasket4', 'run53-f2v8-subject-replica', 'run56-f2v8-basket4-subject',
        'run63-f2v11-basket4-subject', 'run64-f2v12-subject-replica', 'run65-f2v12-basket4-subject']
QUAL = ['t-0040fbe66b', 't-108fbf1075', 't-20fcb00ff0', 't-3254025544', 't-4c419a2ae3', 't-6fd2a792df', 't-e622afe641']
data = {}
for d in runs:
    rows = load(d)
    data[d] = rows
    plan = json.load(open(os.path.join(EVAL, d, 'plan.json')))
    arts = {k: v[1][:8] for k, v in plan.get('artifacts', {}).items()}
    tally = collections.defaultdict(collections.Counter)
    cost = collections.defaultdict(list)
    sentence = 0
    for r in rows:
        t = text(r)
        k = kind(t)
        slot = r['episode'].split(':')[0]
        tally[(slot, k)][r['model'].split('/')[-1]] += 1
        cost[(slot, k)].append(r.get('cost') or 0)
        if k == 'forbid' and 'Ask me one thing at a time' in t:
            sentence += 1
    light = 0
    nev = 0
    for f in glob.glob(os.path.join(EVAL, d, 'events', '*.json')):
        nev += 1
        light += 'plan_light' in open(f).read()
    print(f'{d}: artifacts {arts}; requests with the one-at-a-time sentence {sentence}; episodes {nev}, plan_light in {light}')
    for (slot, k) in sorted(tally):
        if k in ('plan', 'brief'):
            print(f'    {slot} {k}: {dict(tally[(slot, k)])}, mean cost ${statistics.mean(cost[(slot, k)]):.5f}')


def first(rows, prefix, slot, task):
    for r in rows:
        if r['episode'] == f'{slot}:{task}' and text(r).startswith(prefix):
            return text(r)


print('request-text identity, control (run03/run10) vs v12 (run64), 7 qualifying known-point tasks:')
for d in ('run03-v8-vs-f2-replica', 'run10-v8-vs-f2ph-replica'):
    same = sum(first(data[d], 'Read the shopper', 'X0', t) == first(data['run64-f2v12-subject-replica'], 'Read the shopper', 'X0', t) for t in QUAL)
    print(f'    {d}: identical {same}/7')
b65 = sorted({r['episode'].split(':', 1)[1] for r in data['run65-f2v12-basket4-subject']})
for prefix in ('You prepare a shopping task', 'You choose the questions'):
    same = sum(first(data['run56-f2v8-basket4-subject'], prefix, 'X0', t) == first(data['run65-f2v12-basket4-subject'], prefix, 'X0', t) for t in b65)
    print(f'v8 (run56) vs v12 (run65) identical {prefix[:28]!r} prompts: {same}/6')
p4 = [json.loads(l) for l in gzip.open(os.path.join(EVAL, 'probe04-planner-v2abc-13', 'calls.jsonl.gz'), 'rt')]
a = next(text(r) for r in p4 if text(r).startswith('You choose the questions') and 't-0040fbe66b' in r['episode'])
b = first(data['run64-f2v12-subject-replica'], 'You choose the questions', 'X0', 't-0040fbe66b')
print(f'probe04 (v2abc) vs v12 question-plan prompt, first 3000 chars: difflib ratio {difflib.SequenceMatcher(None, a[:3000], b[:3000]).ratio():.2f}')
for d in ('run65-f2v12-basket4-subject', 'run64-f2v12-subject-replica'):
    L = [len(text(r)) for r in data[d] if text(r).startswith('You choose the questions')]
    print(f'{d}: plan prompt chars min {min(L)} median {statistics.median(L)} max {max(L)}')
for chars in (5400, 6500, 8500, 10400, 12500):
    G = (chars * 1e-6 + 0.012) * 1.25
    print(f'  plan prompt {chars} chars: heavy guess {G:.4f}; heavy plan only if steps left <= {(0.037778 - 0.0018 - G) / 0.00015:.0f}')
