"""Part 1: every recorded pick_swap event in fork_2's local runs (eval/run*), v4..v15.

For each event: run, agent version (artifact SHA-256), episode, old line -> swapped-in listing, moved,
steps left (parsed from the model request that carries the swap text: '[Aura] step X of Y used, Z left'),
whether the model later re-added the old line (revert), the final order's content for that item
(kept the swap / old line back / other / no order), the part verdict, and the counterfactual label of the same
order with the swapped-in listing replaced by the old line (empirical label, else the replica's validated rule,
as tests/r20_replica_world.judge does).
Usage: python3 -I -B swap_events.py   (read-only on the repo)"""
import sys; sys.dont_write_bytecode = True
import collections, glob, gzip, json, os, re
REPO = '/work/_tensor/oro/private/oro'
sys.path[:0] = [REPO + '/tests']
import r20_replica_world as rw
EV = REPO + '/forks/fork_2/eval'
VERS = json.load(open('/tmp/claude-1001/s/316611170844/scratchpad/v16wf/trade/out/run_versions.json'))
TASKS = json.load(gzip.open(REPO + '/notes/qualifying-replica/data/tasks.json.gz', 'rt'))
_stores = {}

def store(task):
    if task not in _stores:
        _stores[task] = rw.ReplicaWorld(task).store
    return _stores[task]

def label(task, lid, qty=1):
    labels = (TASKS.get(task) or {}).get('labels') or {}
    key = rw.order_key([{'id': lid, 'how_many': qty}])
    f = (labels.get('orders') or {}).get(key)
    if f is not None and f.get('category') not in ('conflict', 'process_only'):
        return f['category'], 'emp'
    rules = labels.get('rules') or {}
    if rules.get('validated') and qty == 1:
        st = store(task)
        rec = st.catalogue.get(lid)
        got = rw.rule_predict(rules, rec, rw.single_labels(labels), st.twins, st.catalogue) if rec else None
        if got:
            return got[0], 'rule'
    return 'unjudged', '-'

def price(task, lid):
    rec = store(task).catalogue.get(lid) or {}
    return (rec.get('row') or {}).get('price')

def owner_of(parts, a, b):
    own = [t for t in parts if label(t, a)[1] == 'emp' and label(t, b)[1] == 'emp']
    if len(own) == 1:
        return own[0]
    own = [t for t in parts if label(t, a)[0] != 'unjudged' or label(t, b)[0] != 'unjudged']
    if len(own) == 1:
        return own[0]
    own = [t for t in parts if store(t).catalogue.get(a) and store(t).catalogue.get(b)]
    return own[0] if len(own) == 1 else None

def adds(call, lid):
    """A model cart call that puts lid in the cart: lid among the arguments, with a positive count or an add verb."""
    a = call.get('arguments', '')
    if lid not in a:
        return False
    try:
        args = json.loads(a)
    except ValueError:
        return False
    vals = list(args.values()) if isinstance(args, dict) else []
    verbs = [str(v).lower() for v in vals if isinstance(v, str) and v != lid]
    if any(v in ('discard', 'minus', 'remove', 'drop', 'delete', 'subtract', 'decrease', 'take_off') for v in verbs):
        return False
    nums = [v for v in vals if isinstance(v, (int, float)) and not isinstance(v, bool)]
    if nums and all(n <= 0 for n in nums):
        return False
    return bool(nums) or any(v in ('plus', 'add', 'increase', 'set', 'put') for v in verbs)

rows = []
for d in sorted(glob.glob(EV + '/run*')):
    run = os.path.basename(d)
    if not os.path.exists(d + '/episodes.jsonl'):
        continue
    ver = (VERS.get(run) or {}).get('X0', '?')
    eps = {json.loads(l)['episode']: json.loads(l) for l in open(d + '/episodes.jsonl')}
    calls = collections.defaultdict(list)
    cf = d + '/calls.jsonl' if os.path.exists(d + '/calls.jsonl') else d + '/calls.jsonl.gz' if os.path.exists(d + '/calls.jsonl.gz') else None
    if cf:
        for l in (gzip.open(cf, 'rt') if cf.endswith('.gz') else open(cf)):
            r = json.loads(l)
            calls[r['episode']].append(r)
    for f in sorted(glob.glob(d + '/events/*.json')):
        ev = json.load(open(f))
        ev = ev if isinstance(ev, list) else ev.get('trace') or []
        if not any(e.get('kind') == 'pick_swap' for e in ev):
            continue
        name = os.path.basename(f)[:-5]
        epname = name.replace('-t-', ':t-', 1)
        ep = eps.get(epname) or {}
        task = ep.get('task') or name[3:]
        parts = task.split('+')
        brief = next((e['brief'] for e in ev if e.get('kind') == 'brief'), {}) or {}
        end = next((e for e in ev if e.get('kind') == 'end'), {}) or {}
        texts = [json.dumps(r['request'].get('messages') or []) for r in calls.get(epname, [])]
        for i, e in enumerate(ev):
            if e.get('kind') != 'pick_swap':
                continue
            old, new, moved = e['line'], e['best'], e.get('moved')
            tag = ('Aura swapped the line: ' if moved else 'Swap the line: ') + new + ' costs'
            left = None; used = None; total = None
            for t in texts:
                if tag in t:
                    m = re.search(r'step (\d+) of (\d+) used, (\d+) left', t[t.find(tag):])
                    if m:
                        used, total, left = map(int, m.groups())
                    break
            later = [x for x in ev[i + 1:] if x.get('kind') == 'turn']
            readd = any(adds(c, old) for x in later for c in x.get('calls') or [])
            orders = ep.get('orders') or []
            final = [r['id'] for r in orders[-1]['lines']] if orders else None
            qty = 1
            if final is None:
                held = 'no order' + (' (declined)' if ep.get('declines') else '')
            elif new in final:
                held = 'kept swap'
                qty = next(int(r.get('how_many') or 1) for r in orders[-1]['lines'] if r['id'] == new)
            elif old in final:
                held = 'old line back'
                qty = next(int(r.get('how_many') or 1) for r in orders[-1]['lines'] if r['id'] == old)
            else:
                held = 'neither'
            part = task if len(parts) == 1 else owner_of(parts, new, old)
            v = ep.get('verdict') or {}
            if len(parts) == 1:
                pv = v.get('category')
            else:
                pv = None
                for dd in v.get('details') or []:
                    if isinstance(dd, dict):
                        for p in dd.get('parts') or []:
                            if p.get('task') == part:
                                pv = p.get('category')
                pv = pv or ('declined' if ep.get('declines') else v.get('category'))
            lo = label(part, old, qty) if part else ('?', '')
            ln = label(part, new, qty) if part else ('?', '')
            pick_lab = ((TASKS.get(part) or {}).get('labels') or {}).get('rules', {}).get('cheapest') if part else None
            rows.append(dict(run=run, ver=ver, task=task, part=part, old=old, new=new, moved=moved,
                             p_old=price(part, old) if part else None, p_new=price(part, new) if part else None,
                             used=used, total=total, left_after=left, tail=None, readd=readd, final=held,
                             verdict=pv, lab_old=lo[0] + '/' + lo[1], lab_new=ln[0] + '/' + ln[1],
                             task_cheapest=pick_lab, end_steps=end.get('steps'), max_steps=brief.get('steps')))
for r in rows:
    print(' | '.join(str(r[k]) for k in ('run', 'ver', 'part', 'old', 'new', 'moved', 'p_old', 'p_new', 'used', 'total', 'left_after', 'readd', 'final', 'verdict', 'lab_old', 'lab_new', 'task_cheapest', 'end_steps', 'max_steps')))
json.dump(rows, open('/tmp/claude-1001/s/316611170844/scratchpad/v16wf/trade/out/swap_events.json', 'w'), indent=1)
print('events', len(rows), 'moved', sum(1 for r in rows if r['moved']))
