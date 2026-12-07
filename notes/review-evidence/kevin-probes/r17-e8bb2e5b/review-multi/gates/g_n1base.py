import sys
sys.path.insert(0, __import__('os').path.dirname(__file__))
from rc17 import *
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-multi/tf6')
import common_tf6 as CT
for n, p in ALL: CT.tp.AGENTS[n] = str(p)
BASE = 'I need headphones at or below 459 PHP, in stock. '
PREF = 'I strongly prefer the red BL22B'
c0 = CT.T.contract(None, PREF)
print('predicates:', [(p['key'], p['field'], p['op'], p['value'], p.get('hard')) for p in c0['predicates']])
for name, _ in ALL:
    for label, q, fb in (('pref-only', BASE + PREF + '.', False), ('pref-only+fallback', BASE + PREF + '.', True), ('real TF6 query nofb', CT.REAL_Q, False)):
        for scen in ('normal', 'stockout'):
            c = CT.T.contract(None, PREF) if not label.startswith('real') else CT.T.contract(None)
            c['predicates'][0]['quote'] = PREF if not label.startswith('real') else c['predicates'][0]['quote']
            c['predicates'][1]['quote'] = c['predicates'][0]['quote']
            if not fb: c['fallbacks'] = []
            else: c['fallbacks'][0]['quote'] = PREF
            try:
                r = CT.once(name, scen, q, [c], 30)
                print(name, label, scen, '->', r['out'], 'steps', r['n'], 'comp', r['compiles'], r['blocked'][-1:], r['ep'], 'ev', r['ev'], flush=True)
            except Exception as e:
                print(name, label, scen, 'ERR', repr(e)[:200])
