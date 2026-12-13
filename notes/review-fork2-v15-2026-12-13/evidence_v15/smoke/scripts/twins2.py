import sys
sys.dont_write_bytecode = True
import json
sys.path[:0] = ['/work/_tensor/oro/private/oro/tests']
import r20_replica_world as rw
for task, pid, keys in [('t-fa3dff6e42', 'p-1984f9244b19', ['closure', 'fastening']), ('t-dea5de2a48', 'p-cc114a0802db', ['pack type', 'pack_type'])]:
    w = rw.ReplicaWorld(task, variants=('subject_shopper',))
    cat = w.store.catalogue; labels = w.task.get('labels') or {}; lab = rw.single_labels(labels)
    print('==', task, 'task text keys', list(w.task.keys())[:20])
    print('   shopper needs', [ (n.get('field'), n.get('value')) for n in w.shopper.needs])
    for p in [pid] + sorted(lab, key=lambda x: (lab[x] != 'correct', x)):
        r = cat.get(p) or {}; f = (r.get('detail') or {}).get('facts') or {}
        kv = {k: v for k, v in f.items() if any(rw.spelled(k) == rw.spelled(x) for x in keys)}
        print('   %s %-16s price=%s stock=%s %s name=%s' % (p, lab.get(p, 'UNLABELLED'), (r.get('row') or {}).get('price'), (r.get('row') or {}).get('stock_ok'), json.dumps(kv), (r.get('row') or {}).get('name', '')[:60]))
