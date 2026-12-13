# Replica task text, hidden needs, rules and the two listings' records for the swap pairs.
import sys
sys.dont_write_bytecode = True
import json
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r20_replica_world as RW
st = RW.Store.get()
for task, ids in [('t-56b3551396', ['p-a7cb907965b6', 'p-4a7c90241773']), ('t-dea5de2a48', ['p-ae500f565d07', 'p-3d33668742cd']),
                  ('t-b47de9595e', ['p-a6eb681ac7a5', 'p-10dea96f8a77']), ('t-a9bf915ffc', ['p-4251b5126d82', 'p-6a8a72d6e843', 'p-b015bb8aa16a', 'p-eb4d46dfb609'])]:
    t = st.tasks[task]
    print('==', task, '|', (t.get('text') or t.get('goal') or '')[:600])
    print('   hidden_needs', t.get('hidden_needs'))
    print('   rules', json.dumps((t.get('labels') or {}).get('rules'))[:600])
    for i in ids:
        r = st.catalogue.get(i) or {}
        print('  ', i, json.dumps(r.get('row'))[:300]); print('      facts', json.dumps((r.get('detail') or {}).get('facts'))[:500])
