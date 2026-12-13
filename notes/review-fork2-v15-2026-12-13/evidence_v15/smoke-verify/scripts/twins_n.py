import sys; sys.dont_write_bytecode=True
sys.path[:0]=['/work/_tensor/oro/private/oro/tests']
import r20_replica_world as rw, json
st=rw.Store.get()
for task, pids in [('t-fa3dff6e42',['p-0bebc2462d68','p-ee497ff6a7cc','p-1984f9244b19']),('t-dea5de2a48',['p-61a91e6814bb','p-cc114a0802db'])]:
    labels=st.tasks[task]['labels']
    for key, e in labels['orders'].items():
        lines=json.loads(key)
        if len(lines)==1 and lines[0][0] in pids: print(task, lines, e.get('category'), e.get('n'))
    # large serve listings
    if task=='t-dea5de2a48':
        single=rw.single_labels(labels)
        for pid,cat in single.items():
            f=((st.catalogue.get(pid) or {}).get('detail') or {}).get('facts') or {}
            print('  ', pid, cat, 'pack type', f.get('pack_type') or f.get('pack type'))
