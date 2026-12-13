"""process_requirement_missed by task, train vs sasu vs field (race 52 cache)."""
import sys, pickle, collections
sys.dont_write_bytecode = True
d = pickle.load(open(sys.argv[1], 'rb')); runs = d['runs']; TRAIN, SASU = sys.argv[2], sys.argv[3]
def who(a): return 'train' if a == TRAIN else 'sasu' if a == SASU else 'field'
c = collections.defaultdict(lambda: collections.Counter())
fails = collections.defaultdict(collections.Counter)
for r in runs:
    a = who(r['aid'])
    fails[a][r.get('fail')] += 1
    if r.get('fail') == 'process_requirement_missed':
        c[r['task']][a] += 1
    c[r['task']][a + '_n'] += 1
    if r['verdict'] == 'passed': c[r['task']][a + '_pass'] += 1
for a in ('train', 'sasu'):
    print(a, 'failure categories', dict(fails[a]))
print('field failure categories', dict(fails['field']))
print('tasks with process_requirement_missed (train prm/pass/n | sasu prm/pass/n | field prm/pass/n):')
for t, x in sorted(c.items(), key=lambda kv: -(kv[1]['train'] + kv[1]['sasu'] + kv[1]['field'])):
    if x['train'] + x['sasu'] + x['field'] == 0: continue
    fam = next(r['fam'] for r in runs if r['task'] == t)
    print(f"  {t} {fam[:6]}  train {x['train']}/{x['train_pass']}/{x['train_n']} | sasu {x['sasu']}/{x['sasu_pass']}/{x['sasu_n']} | field {x['field']}/{x['field_pass']}/{x['field_n']}")
