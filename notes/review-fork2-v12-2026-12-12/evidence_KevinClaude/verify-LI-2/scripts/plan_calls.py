# Independent re-read of fork_2 paid-run call logs: per episode, the plan call(s), model, prompt chars, cost,
# and the reported spend of the episode's calls before the first plan call. Read only.
import json, os, sys, gzip, statistics, collections
BASE = '/work/_tensor/oro/private/oro/forks/fork_2/eval'
PLAN_HEAD = 'You choose the questions a shopping agent sends to a shopper.'

def rows(run):
    p = f'{BASE}/{run}/calls.jsonl'
    fh = open(p) if os.path.exists(p) else gzip.open(p + '.gz', 'rt')
    with fh:
        for line in fh:
            line = line.strip()
            if line:
                yield json.loads(line)

def is_plan(x):
    msgs = (x.get('request') or {}).get('messages') or []
    for m in msgs:
        c = m.get('content')
        if isinstance(c, str) and c.startswith(PLAN_HEAD):
            return len(c)
    return 0

def per_episode(run):
    eps = collections.OrderedDict()
    for x in rows(run):
        ep = str(x.get('episode'))
        e = eps.setdefault(ep, {'calls': [], 'plans': []})
        n = is_plan(x)
        cost = x.get('cost') or 0.0
        if n:
            e['plans'].append({'model': (x.get('model') or '').split('/')[-1], 'chars': n, 'cost': cost, 'status': x.get('status'),
                               'before': round(sum(c for c in e['calls']), 5), 'call': x.get('call')})
        e['calls'].append(cost)
    return eps

if __name__ == '__main__':
    for run in sys.argv[1:]:
        eps = per_episode(run)
        plan_path = f'{BASE}/{run}/plan.json'
        arts = json.load(open(plan_path)).get('artifacts') if os.path.exists(plan_path) else {}
        print('==', run, {k: (v[0], v[1][:8]) for k, v in (arts or {}).items()})
        by_slot = collections.defaultdict(list)
        for ep, e in eps.items():
            slot = ep.split(':')[0]
            by_slot[slot].append((ep, e))
        for slot, lst in by_slot.items():
            firsts = [e['plans'][0] for _, e in lst if e['plans']]
            models = collections.Counter(p['model'] for p in firsts)
            allp = [p for _, e in lst for p in e['plans']]
            print(f'  slot {slot}: episodes {len(lst)}, with a plan {len(firsts)}, first-plan model {dict(models)}, all plan calls {len(allp)} {dict(collections.Counter(p["model"] for p in allp))}')
            if firsts:
                ch = [p['chars'] for p in firsts]; co = [p['cost'] for p in firsts]; be = [p['before'] for p in firsts]
                print(f'     first plan chars {min(ch)}-{max(ch)} (median {statistics.median(ch)}), cost {min(co):.4f}-{max(co):.4f} (median {statistics.median(co):.4f}), spend before {min(be):.4f}-{max(be):.4f}, statuses {dict(collections.Counter(p["status"] for p in firsts))}')
