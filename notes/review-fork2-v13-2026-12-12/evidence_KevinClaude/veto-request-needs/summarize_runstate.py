"""Summary of run_state.py output. Usage: python3 -I summarize_runstate.py runstate_<tag>.jsonl"""
import sys
sys.dont_write_bytecode = True
import json, collections
rows = [json.loads(l) for l in open(sys.argv[1])]
per = collections.defaultdict(collections.Counter)
tot = collections.Counter()
for r in rows:
    key = (r['run'], r['sha'])
    c = per[key]
    c['episodes'] += 1
    c['ledger'] += r['ledger']
    if not r['line']:
        c['no single-line order'] += 1
        continue
    good = r['verdict'] == 'correct'
    ruled = bool(r.get('ruled'))
    tag = ('correct' if good else 'wrong') + (' ruled' if ruled else ' not ruled')
    c[tag] += 1
    tot[tag] += 1
    if ruled:
        cl = r['clause'][0]
        g = 'key-absent' if cl.startswith('KEY-ABSENT') else 'own-value' if cl.startswith('OWN-VALUE') else cl
        tot[(tag, g)] += 1
        if r.get('pick'):
            o = 'swap->' + str(r['pick_label'])
        elif r.get('note_open'):
            o = 'hold note naming ' + ','.join(l for _, l in r['note_open'])
        else:
            o = 'hold note, no read replacement -> decline (' + r['decline_label'] + ') unless the model finds one'
        tot[(tag, 'outcome', o)] += 1
for k in sorted(per):
    c = per[k]
    print(k[0][:34].ljust(34), k[1], dict(c))
print('TOTAL')
for k, v in sorted(tot.items(), key=lambda z: str(z[0])):
    print('  ', k, v)
print('ruled episodes:')
for r in rows:
    if r.get('ruled'):
        print('  ', r['run'][:30], r['task'], r['verdict'], r['line'], r['clause'][0], '|', r['clause'][1][:50], '| pick', r.get('pick'), r.get('pick_label'), '| open', r.get('note_open'))
