"""Independent extraction of every recorded pick_swap event in forks/fork_2/eval (read-only).
For each event: run, version, episode, old line, best, moved, steps left after the swap (from the next turn
request's [Aura] status), the model's later cart writes on old/best, the final order, and replica labels of
old and best for the matching task."""
import json, glob, re, os, gzip, sys, collections
EV = '/work/_tensor/oro/private/oro/forks/fork_2/eval'
DATA = '/work/_tensor/oro/private/oro/notes/qualifying-replica/data'
TASKS = json.load(gzip.open(DATA + '/tasks.json.gz', 'rt'))
CAT = {}
for l in gzip.open(DATA + '/catalogue.jsonl.gz', 'rt'):
    if l.strip():
        r = json.loads(l); CAT[r['id']] = r

def label(task, pid):
    t = TASKS.get(task)
    if not t: return None
    labs = t.get('labels') or {}
    key = json.dumps([[pid, 1]], separators=(',', ':'))
    for k, v in (labs.get('orders') or {}).items():
        if json.loads(k) == [[pid, 1]]:
            return v.get('category') + '(emp)'
    rules = labs.get('rules') or {}
    return 'unlabelled' + ('' if rules.get('validated') else '/rule-unvalidated')

def cheapest_task(task):
    t = TASKS.get(task) or {}
    return bool(((t.get('labels') or {}).get('rules') or {}).get('cheapest'))

WRITE = {'put_quantity', 'stash_to_cart', 'SetToCart'}
def write_effect(call, pid):
    try: a = json.loads(call['arguments'])
    except Exception: return None
    if pid not in json.dumps(a): return None
    s = json.dumps(a).lower()
    if 'discard' in s or 'remove' in s or 'minus' in s: return 'out'
    nums = [v for v in a.values() if isinstance(v, (int, float)) and not isinstance(v, bool)]
    if nums and all(n == 0 for n in nums): return 'out'
    return 'in'

def txt(m):
    c = m.get('content')
    if isinstance(c, list):
        c = ' '.join(x.get('text', '') for x in c if isinstance(x, dict))
    return c or ''

out = []
runs = sorted(d for d in os.listdir(EV) if d.startswith('run'))
for run in runs:
    m = re.match(r'run(\d+)', run); n = int(m.group(1))
    if n < 39: continue
    vm = re.search(r'f2v(\d+)', run); ver = ('v' + vm.group(1)) if vm else '?'
    eps = {}
    p = os.path.join(EV, run, 'episodes.jsonl')
    if os.path.exists(p):
        for l in open(p):
            d = json.loads(l); eps[d['episode']] = d
    calls = collections.defaultdict(list)
    cp = os.path.join(EV, run, 'calls.jsonl')
    if os.path.exists(cp):
        for l in open(cp):
            r = json.loads(l); calls[r['episode']].append(r)
    for f in sorted(glob.glob(os.path.join(EV, run, 'events', '*.json'))):
        evs = json.load(open(f))
        idx = [i for i, x in enumerate(evs) if x.get('kind') == 'pick_swap']
        if not idx: continue
        base = os.path.basename(f)[:-5]
        slot, task = base.split('-', 1)
        epkey = slot + ':' + task
        ep = eps.get(epkey, {})
        tasks = task.split('+')
        for i in idx:
            x = evs[i]
            old, best, moved = x['line'], x['best'], x['moved']
            # map to task by labels
            owner = [t for t in tasks if label(t, old) and not label(t, old).startswith('unlabelled') or label(t, best) and not label(t, best).startswith('unlabelled')]
            if len(tasks) == 1: owner = tasks
            # steps after swap
            left = used = mx = None
            for r in sorted(calls.get(epkey, []), key=lambda r: r['call']):
                ms = r['request']['messages']
                if any(m.get('role') == 'tool' and ('Aura swapped the line' in txt(m) or 'Swap the line:' in txt(m)) and old in txt(m) and best in txt(m) for m in ms):
                    st = re.findall(r'step (\d+) of (\d+) used', txt(ms[-1]))
                    if st:
                        used, mx = int(st[-1][0]), int(st[-1][1]); left = mx - used
                    break
            # later model writes
            later = []
            for y in evs[i + 1:]:
                if y.get('kind') == 'turn':
                    for c in y.get('calls') or []:
                        if c['name'] in WRITE:
                            for pid, tag in ((old, 'old'), (best, 'best')):
                                e = write_effect(c, pid)
                                if e: later.append(tag + '-' + e)
                        if c['name'] in ('submit_purchase', 'order_item', 'pass_request', 'ConcludeTask', 'decline'):
                            later.append(c['name'])
            orders = ep.get('orders') or []
            fin = [l['id'] for l in orders[-1]['lines']] if orders else []
            holds = 'best' if best in fin else ('old' if old in fin else ('none-ordered' if orders else ('declined' if ep.get('declines') else 'no-order')))
            v = ep.get('verdict') or {}
            cat = v.get('category')
            if len(tasks) > 1:
                parts = {}
                for d in v.get('details') or []:
                    if isinstance(d, dict):
                        for pp in d.get('parts') or []:
                            parts[pp['task']] = pp['category']
                cat = '/'.join(parts.get(t, '?') for t in owner) if owner else 'basket:' + str(v.get('category'))
            row = dict(run=run, ver=ver, ep=task, owner=owner, old=old, best=best, moved=moved, used=used, max=mx,
                       left_after=left, old_price=(CAT.get(old, {}).get('row') or {}).get('price'),
                       best_price=(CAT.get(best, {}).get('row') or {}).get('price'),
                       lab_old=[label(t, old) for t in owner], lab_best=[label(t, best) for t in owner],
                       cheapest=[cheapest_task(t) for t in owner], final=holds, verdict=cat,
                       later=later, basket_declined=bool(ep.get('declines')), ordered=bool(orders))
            out.append(row)
json.dump(out, open(sys.argv[1], 'w'), indent=1)
for r in out:
    print(r['run'][:6], r['ver'], r['ep'][:14] if len(r['ep'])<20 else 'B:'+'+'.join(t[2:6] for t in r['ep'].split('+')), r['owner'], r['old'], '->', r['best'], 'mv', r['moved'],
          'left', r['left_after'], 'of', r['max'], 'p', r['old_price'], r['best_price'], 'lab', r['lab_old'], r['lab_best'], 'chp', r['cheapest'],
          'final', r['final'], 'v', r['verdict'], r['later'][:6])
print('N', len(out))
