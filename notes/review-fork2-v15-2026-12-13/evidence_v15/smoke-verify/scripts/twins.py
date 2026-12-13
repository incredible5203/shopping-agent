import sys; sys.dont_write_bytecode=True
sys.path[:0]=['/work/_tensor/oro/private/oro/tests']
import r20_replica_world as rw, json
st=rw.Store.get()
def show(task, pid, names):
    t=st.tasks[task]; labels=t.get('labels') or {}; single=rw.single_labels(labels)
    rec=st.catalogue.get(pid)
    print('==', task, pid, 'in catalogue', rec is not None)
    rules=labels.get('rules') or {}
    print(' rules validated', rules.get('validated'), 'constraints', rules.get('constraints'), 'needs', rules.get('needs'), 'budget', rules.get('budget'), 'cheapest', rules.get('cheapest'))
    print(' hidden needs', [ (n['field']) for n in t.get('hidden_needs') or []])
    print(' rule_predict', rw.rule_predict(rules, rec, single, st.twins, st.catalogue) if rec else None)
    print(' twins of', st.twins.get(pid))
    row={k:v for k,v in (rec.get('row') or {}).items() if k!='id'}
    facts=(rec.get('detail') or {}).get('facts')
    cnt=lambda p: (labels.get('orders') or {}).get(json.dumps([[p,1]]))
    for other,cat in sorted(single.items()):
        o=st.catalogue.get(other)
        if not o: continue
        orow={k:v for k,v in (o.get('row') or {}).items() if k!='id'}
        same_row = {k:(row.get(k),orow.get(k)) for k in set(row)|set(orow) if row.get(k)!=orow.get(k) and k not in ('id',)}
        of=(o.get('detail') or {}).get('facts')
        fd = None if (facts is None or of is None) else {k:(facts.get(k),of.get(k)) for k in set(facts)|set(of) if facts.get(k)!=of.get(k)}
        if len(same_row)<=1:
            print('  vs', other, cat, 'n', (cnt(other) or {}).get('n'), '| row diffs', json.dumps(same_row)[:200], '| fact diffs', json.dumps(fd)[:400])
    print(' categories of single labels', {c: sum(1 for v in single.values() if v==c) for c in set(single.values())})
    return rec
r=show('t-fa3dff6e42','p-1984f9244b19',None)
print(json.dumps(r)[:1500])
r=show('t-dea5de2a48','p-cc114a0802db',None)
print(json.dumps(r)[:1500])
