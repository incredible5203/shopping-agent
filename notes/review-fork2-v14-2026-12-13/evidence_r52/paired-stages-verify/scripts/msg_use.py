"""P5 check: non-property messages, unused messages, property-question counts, train vs sasu, by world and validator."""
import pickle, collections, sys
sys.dont_write_bytecode = True
M, attrs, klist = pickle.load(open('out/r52_model.pkl', 'rb'))
budget = collections.defaultdict(int)
for m in M: budget[m['task']] = max(budget[m['task']], sum(1 for x in m['msgs'] if x['cls'] != 'none'))
print('budget per world', collections.Counter((m['family'], budget[m['task']]) for m in M if m['agent'] == 'train' and m['validator'] == '5FRa6j'))
c = collections.Counter(); others = collections.defaultdict(list)
for m in M:
    a = m['agent']
    if a not in ('train', 'sasu_v8'): continue
    for v in ('all', m['validator'] if m['validator'] == '5FRa6j' else None):
        if v is None: continue
        prop = [x for x in m['msgs'] if x['asked']]
        oth = [x for x in m['msgs'] if not x['asked']]
        c[(a, v, 'property questions')] += len(prop)
        c[(a, v, 'properties named')] += sum(len(x['asked']) for x in prop)
        c[(a, v, 'runs with a non-property message')] += bool(oth)
        c[(a, v, 'non-property messages')] += len(oth)
        unused = max(0, budget[m['task']] - len(m['msgs']))
        c[(a, v, 'runs with unused messages')] += unused > 0
        c[(a, v, 'unused messages')] += unused
        if v == 'all':
            c[(a, m['family'], 'non-property messages')] += len(oth); c[(a, m['family'], 'unused messages')] += unused
            c[(a, m['family'], 'property questions')] += len(prop)
            for x in oth: others[a].append((m['task'], m['family'], m['passed'], x['q'][:110], x['cls']))
for k in sorted(c): print(k, c[k])
for a in others:
    print('==', a, 'non-property messages')
    for o in others[a]: print('   ', o)
