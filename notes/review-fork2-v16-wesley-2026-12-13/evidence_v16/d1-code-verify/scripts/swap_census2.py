# Own census of every recorded pick_swap (moved or not) and silent_search event in forks/fork_2/eval/run*/events.
# Old and new line judged as the replica judge would judge a single-line single-unit order of them
# (empirical label, else validated rule, else unjudged), for the goal task that owns the old line.
import sys
sys.dont_write_bytecode = True
import glob, json, os, collections
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r20_replica_world as RW
st = RW.Store.get()
def judged(task, ident, qty=1):
    labels = st.tasks[task].get('labels') or {}
    key = RW.order_key([{'id': ident, 'how_many': qty}])
    f = (labels.get('orders') or {}).get(key)
    if f is not None and f.get('category') not in ('conflict', 'process_only'):
        return f['category'], 'emp'
    rules = labels.get('rules') or {}
    if rules.get('validated') and qty == 1:
        rec = st.catalogue.get(ident)
        got = RW.rule_predict(rules, rec, RW.single_labels(labels), st.twins, st.catalogue) if rec else None
        if got: return got[0], 'rule'
    return 'unjudged', 'none'
E = '/work/_tensor/oro/private/oro/forks/fork_2/eval'
rows = []; nomove = []; tab = collections.Counter(); hint = 0; aura = collections.Counter()
for d in sorted(glob.glob(E + '/run*')):
    if not os.path.exists(d + '/episodes.jsonl'): continue
    run = os.path.basename(d)
    res = {(r.get('slot'), r['task']): r for r in map(json.loads, open(d + '/episodes.jsonl'))}
    if os.path.exists(d + '/calls.jsonl'):
        txt = open(d + '/calls.jsonl').read()
        hint += txt.count('Swap the line: p-'); aura[run] = txt.count('Aura swapped the line: p-')
    for f in sorted(glob.glob(d + '/events/*.json')):
        slot, task = os.path.basename(f)[:-5].split('-', 1)
        ev = json.load(open(f))
        if not isinstance(ev, list): continue
        for e in ev:
            if not (isinstance(e, dict) and e.get('kind') == 'pick_swap'): continue
            if not e.get('moved'):
                nomove.append((run, task, e)); continue
            parts = task.split('+')
            emp = lambda t, i: t in st.tasks and judged(t, i)[1] == 'emp'
            owner = (next((t for t in parts if emp(t, e['line'])), None) or next((t for t in parts if emp(t, e['best'])), None)
                     or next((t for t in parts if t in st.tasks and judged(t, e['line'])[0] != 'unjudged'), parts[0]))
            old, ob = judged(owner, e['line']); new, nb = judged(owner, e['best'])
            r = res.get((slot, task)) or {}
            ordered = [x['id'] for o in r.get('orders') or [] for x in o.get('lines') or []]
            fate = 'reverted' if (e['line'] in ordered and e['best'] not in ordered) else 'kept' if e['best'] in ordered else 'no_order' if not ordered else 'neither'
            kind = 'rescue' if old != 'correct' and new == 'correct' else 'neutral' if old == new == 'correct' else 'loss' if old == 'correct' and new not in ('correct', 'unjudged') else f'{old}->{new}'
            tab[(kind, fate)] += 1
            rows.append((run, slot, owner, e['line'], e['best'], f'{old}({ob})', f'{new}({nb})', kind, fate, len(parts), e.get('at')))
for r in rows: print(*r)
print('moved pick_swap events:', len(rows), '| not moved:', len(nomove), nomove[:3])
for k, v in sorted(tab.items()): print('  ', k, v)
print('reverted', sum(v for (k, f), v in tab.items() if f == 'reverted'))
print('"Swap the line: p-" in calls.jsonl:', hint, '| runs with "Aura swapped the line: p-":', sum(1 for v in aura.values() if v))
print('by owner task:', collections.Counter(r[2] for r in rows))
print('distinct run dirs with a moved swap:', len({r[0] for r in rows}))
