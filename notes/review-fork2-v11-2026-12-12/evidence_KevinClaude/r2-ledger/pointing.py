"""Pointing-exclusion replies ('anything but the value for <shop>'s ...'): reply template vs outcome, all agents, race 50.
Template key = the words before 'anything but'. MEASURED; per-agent replies are fixed, so count tasks x agents."""
import pickle, re, collections, os
HERE = os.path.dirname(os.path.abspath(__file__))
E = pickle.load(open(os.path.join(HERE, 'compact50.pkl'), 'rb'))
tab = collections.defaultdict(lambda: collections.Counter())
for e in E:
    rv = [r for si, m, r in e['msgs'] if r and 'anything but the value for' in r]
    if not rv: continue
    r = rv[0]
    head = r.split('anything but')[0]
    head = re.sub(r"\b(material|plate type|shape|color|colour|style|[a-z]+ [a-z]+)\b", 'X', head.lower()) if False else head
    key = re.sub(r'\s+', ' ', head.strip())[:45]
    tab[key][('pass' if e['passed'] else 'fail')] += 1
    tab[key]['tasks:' + e['task']] += 0
for k, c in sorted(tab.items(), key=lambda kv: -sum(v for kk, v in kv[1].items() if not kk.startswith('tasks'))):
    print('%-47s pass %2d fail %2d' % (k, c['pass'], c['fail']), sorted({kk[6:] for kk in c if kk.startswith('tasks')}))
