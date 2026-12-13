"""Part 1 control: every recorded run (v0..v16, sasu_v8 where recorded) of the tasks where pick_swap fired,
with the listing bought for that task's item, its verdict, and whether pick_swap / silent_search fired on it.
Single-task runs: the final order. Basket runs: the part's verdict and the final-order line labelled under that task.
Usage: python3 -I -B task_history.py"""
import sys; sys.dont_write_bytecode = True
import collections, glob, gzip, json, os
REPO = '/work/_tensor/oro/private/oro'
sys.path[:0] = [REPO + '/tests']
import r20_replica_world as rw
EV = REPO + '/forks/fork_2/eval'
VERS = json.load(open('/tmp/claude-1001/s/316611170844/scratchpad/v16wf/trade/out/run_versions.json'))
TASKS = json.load(gzip.open(REPO + '/notes/qualifying-replica/data/tasks.json.gz', 'rt'))
TARGET = ['t-b47de9595e', 't-32cbbe307e', 't-a9bf915ffc', 't-cfa0144fb0', 't-dea5de2a48', 't-a38af7fbd2', 't-56b3551396']
_st = {}
def cat(t):
    if t not in _st:
        _st[t] = rw.ReplicaWorld(t).store.catalogue
    return _st[t]
def lab(t, lid):
    f = ((TASKS[t].get('labels') or {}).get('orders') or {}).get(rw.order_key([{'id': lid, 'how_many': 1}]))
    return f['category'] if f else '-'
hist = collections.defaultdict(list)
for d in sorted(glob.glob(EV + '/run*')):
    run = os.path.basename(d)
    if not os.path.exists(d + '/episodes.jsonl'):
        continue
    vers = VERS.get(run) or {}
    for l in open(d + '/episodes.jsonl'):
        ep = json.loads(l)
        task = ep.get('task', '')
        parts = task.split('+')
        ver = vers.get(ep.get('slot'), '?')
        f = d + '/events/' + ep['episode'].replace(':', '-', 1) + '.json'
        ev = json.load(open(f)) if os.path.exists(f) else []
        ev = ev if isinstance(ev, list) else ev.get('trace') or []
        for t in TARGET:
            if t not in parts:
                continue
            orders = ep.get('orders') or []
            lines = [r['id'] for r in orders[-1]['lines']] if orders else []
            mine = [i for i in lines if lab(t, i) != '-'] or [i for i in lines if i in cat(t)]
            if len(parts) == 1:
                verdict = (ep.get('verdict') or {}).get('category')
                mine = lines
            else:
                verdict = None
                for dd in (ep.get('verdict') or {}).get('details') or []:
                    if isinstance(dd, dict):
                        for p in dd.get('parts') or []:
                            if p.get('task') == t:
                                verdict = p.get('category')
                verdict = verdict or ('declined' if ep.get('declines') else 'no order' if not orders else '?')
            swaps = [e['kind'] + ':' + e['line'] + '>' + e['best'] for e in ev if e.get('kind') in ('pick_swap', 'silent_search') and e.get('moved') and (lab(t, e['line']) != '-' or lab(t, e['best']) != '-' or (e['line'] in cat(t) and e['best'] in cat(t)))]
            hist[t].append((run, ver, 'single' if len(parts) == 1 else 'basket', ','.join(mine) or '-', verdict, ' '.join(swaps)))
for t in TARGET:
    r = (TASKS[t].get('labels') or {}).get('rules') or {}
    print('=====', t, 'cheapest' if r.get('cheapest') else 'not-cheapest', '| goal:', TASKS[t]['goal_text'][:160].replace('\n', ' '))
    for h in hist[t]:
        print('   ', ' | '.join(h))
