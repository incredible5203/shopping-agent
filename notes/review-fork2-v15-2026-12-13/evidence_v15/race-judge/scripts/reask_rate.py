"""How often a single-property question on a held-back property, sent right after a pool reply to a stacked question
that listed it first, hears it (all agents, by race). Also the hear rate of a strict interview question that lists a
still-missing held-back property anywhere (first or not), by world. Usage: python3 -I -B reask_rate.py PKL"""
import sys, pickle, collections, os
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ann
runs, by, budget = ann.annotate(pickle.load(open(sys.argv[1], 'rb')))
c = collections.Counter(); w = collections.defaultdict(collections.Counter)
for r in runs:
    for i in range(1, r['n']):
        a, b = r['m'][i - 1], r['m'][i]
        pa = ann.STRICT.match(a['text']); pb = ann.STRICT.match(b['text'])
        if not (pa and pb):
            continue
        la, lb = a['q_frozen'], b['q_frozen']
        if a['cls_c'] == 'pool' and len(la) >= 2 and lb == la[:1] and la[0] in r['held_c']:
            c['re-ask first label alone, held'] += 1
            c['  heard'] += bool(b['cls_c'] == 'req' and b['subj_c'] == la[0])
    heard = set()
    for i, m in enumerate(r['m']):
        if ann.STRICT.match(m['text']):
            miss = (r['held_c'] - heard) & set(m['q_frozen'])
            if miss:
                w[r['world'][:6]]['questions listing a missing held'] += 1
                w[r['world'][:6]]['  heard one'] += bool(m['cls_c'] == 'req' and m['subj_c'] in miss)
                if len(m['q_frozen']) == 1:
                    w[r['world'][:6]]['single-property questions on a missing held'] += 1
                    w[r['world'][:6]]['  single heard'] += bool(m['cls_c'] == 'req' and m['subj_c'] in miss)
        if m['cls_c'] == 'req' and m['subj_c']:
            heard.add(m['subj_c'])
print(os.path.basename(sys.argv[1]), dict(c))
for k, v in sorted(w.items()):
    print('  ', k, dict(v))
