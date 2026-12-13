"""Does silent_on's per-value test (F1) handle 'X or Y' values and compound values the way need_stated does?"""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay')
import harness as H
m, client = H.load('/work/_tensor/oro/private/oro/forks/fork_2/agent.py')
for want, have in [('kids or twin', 'twin'), ('twin', 'twin'), ('one can or one bottle', 'one bottle'),
                   ('formal, not casual', 'formal'), ('light blue', 'blue'), ('flashing', 'flashing, dimmable')]:
    print(repr(want), 'vs', repr(have), '-> _near_holds', m._near_holds(m._bare_value(want).strip(), have))
# full silent_on on an offline episode: record states 'twin' under key 'bed_size'; need 'size: kids or twin'
L = H.listing('p-000000000001', 'Bed Sheets', 20, {'bed_size': 'twin', 'pattern': 'character', 'material': 'cotton'})
L2 = H.listing('p-000000000002', 'Bed Sheets', 25, {'size': 'queen', 'pattern': 'plain', 'material': 'cotton'})
ep, store = H.episode(m, client, [L, L2], [('bed sheets', 'Bed Sheets', 1, ['size: kids or twin'])], cart={'p-000000000001': 1})
print('silent_on(size: kids or twin) on a record with bed_size=twin:', ep.silent_on('p-000000000001', 'size: kids or twin'))
print('silent_on(size: twin) on the same record:', ep.silent_on('p-000000000001', 'size: twin'))
L = H.listing('p-000000000003', 'Bed Sheets', 20, {'bedding_fit': 'twin', 'pattern': 'character', 'material': 'cotton'})
L2 = H.listing('p-000000000004', 'Bed Sheets', 25, {'size': 'queen', 'pattern': 'plain', 'material': 'cotton'})
ep, store = H.episode(m, client, [L, L2], [('bed sheets', 'Bed Sheets', 1, ['size: kids or twin'])], cart={'p-000000000003': 1})
print('key bedding_fit=twin: prop_pairs', ep.prop_pairs('p-000000000003', 'size'), 'bound_pairs', ep.bound_pairs('p-000000000003', 'size', 'kids or twin'))
print('  silent_on(size: kids or twin):', ep.silent_on('p-000000000003', 'size: kids or twin'), '| silent_on(size: twin):', ep.silent_on('p-000000000003', 'size: twin'))
print('  need_holds strict (size: kids or twin):', ep.need_holds('p-000000000003', 'size: kids or twin', True))
