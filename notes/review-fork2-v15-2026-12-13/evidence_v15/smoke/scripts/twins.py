# Compare the unjudged orders' listing records with the task's labelled-correct listings (record contents).
import sys
sys.dont_write_bytecode = True
import json
ROOT = '/work/_tensor/oro/private/oro'
sys.path[:0] = [ROOT + '/tests']
import r20_replica_world as rw
def single(labels):
    return rw.single_labels(labels)
for task, pid in [('t-fa3dff6e42', 'p-1984f9244b19'), ('t-dea5de2a48', 'p-cc114a0802db')]:
    w = rw.ReplicaWorld(task, variants=('subject_shopper',))
    cat = w.store.catalogue
    labels = w.task.get('labels') or {}
    lab = single(labels)
    rules = labels.get('rules') or {}
    print('=' * 100)
    print(task, 'ordered', pid, '| rules:', json.dumps({k: rules.get(k) for k in ('validated', 'budget', 'constraints', 'needs', 'cheapest')}))
    needs = w.task.get('shopper', {}).get('needs') or w.task.get('needs')
    print('hidden needs (shopper):', json.dumps([{k: n.get(k) for k in ('field', 'value')} for n in (getattr(w.shopper, 'needs', None) or [])]))
    counts = {}
    for key, e in (labels.get('orders') or {}).items():
        counts[key] = (e.get('category'), e.get('n'))
    corr = [p for p, c in lab.items() if c == 'correct']
    print('labelled single-unit categories:', {c: sum(1 for x in lab.values() if x == c) for c in set(lab.values())})
    print('correct-labelled ids:', [(p, counts.get(json.dumps([[p, 1]]).replace(' ', ''), counts.get(rw.canon([[p, 1]])))) for p in corr])
    def show(p):
        r = cat.get(p) or {}
        print('  ', p, 'label', lab.get(p, '-'), 'twins', sorted(w.store.twins.get(p, ())))
        print('     row', json.dumps(r.get('row'), sort_keys=True)[:600])
        print('     facts', json.dumps((r.get('detail') or {}).get('facts'), sort_keys=True)[:900])
    show(pid)
    for p in corr:
        show(p)
    # field-level diff against each correct one
    a = cat.get(pid) or {}
    fa = (a.get('detail') or {}).get('facts') or {}
    for p in corr:
        b = cat.get(p) or {}
        fb = (b.get('detail') or {}).get('facts') or {}
        rowdiff = {k: (a.get('row', {}).get(k), b.get('row', {}).get(k)) for k in set(a.get('row', {})) | set(b.get('row', {})) if a.get('row', {}).get(k) != b.get('row', {}).get(k)}
        factdiff = {k: (fa.get(k), fb.get(k)) for k in set(fa) | set(fb) if fa.get(k) != fb.get(k)}
        print('  DIFF', pid, 'vs', p, '| row:', json.dumps(rowdiff)[:500], '| facts:', json.dumps(factdiff)[:700])
    got = rw.rule_predict(rules, a, lab, w.store.twins, cat) if rules.get('validated') else 'rules not validated'
    print('  rule_predict on ordered listing:', got)
