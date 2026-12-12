# MEASURED from fork_2's own paid-run call logs (read only; no new call): model used by plan and hear calls per run,
# and plan-call cost by model and prompt size for v12's smoke and the control-slot basket runs.
import json, collections, os, gzip, statistics
BASE = '/work/_tensor/oro/private/oro/forks/fork_2/eval'
HEADS = {'You choose the questions a shopping agent sends': 'plan', 'A shopping agent asked a shopper some questions': 'hear'}


def calls(run):
    p = f'{BASE}/{run}/calls.jsonl'
    fh = open(p) if os.path.exists(p) else gzip.open(p + '.gz', 'rt')
    for line in fh:
        yield json.loads(line)


def kind_of(x):
    for m in (x.get('request') or {}).get('messages') or []:
        c = m.get('content')
        if isinstance(c, str):
            for h, k in HEADS.items():
                if c.startswith(h):
                    return k, len(c)
    return None, 0


for run in sorted(os.listdir(BASE)):
    if not (os.path.exists(f'{BASE}/{run}/calls.jsonl') or os.path.exists(f'{BASE}/{run}/calls.jsonl.gz')):
        continue
    c = collections.Counter(); cost = collections.defaultdict(list)
    for x in calls(run):
        k, n = kind_of(x)
        if k:
            slot = str(x.get('episode', '')).split(':')[0] if run.startswith('run') else 'probe'
            model = (x.get('model') or '?').split('/')[-1].replace('claude-', '')
            c[(slot, k, model)] += 1
            if k == 'plan':
                cost[(slot, model)].append((n, x.get('cost') or 0))
    if c:
        print(run, dict(sorted(c.items())))
        for key, v in sorted(cost.items()):
            print(f'     plan {key}: calls {len(v)} prompt chars median {statistics.median(a for a, _ in v):.0f} cost median ${statistics.median(b for _, b in v):.4f}')
