"""New retained_source_order / source_order_cells guard (agent.py:1493, agent_v1.py:1295) on truthful TF6-shaped requests,
red BL22B available (normal). Configs: trig = fallback represented + trigger quote = conditional sentence;
notrig = fallback represented, no trigger; nofb = compiler represents only the soft red/model preferences (no fallback);
altq = fallback represented but its quote is only the alternative command (as the tier-0 addendum describes)."""
import re
from common_tf6 import *
BASE = 'I need headphones at or below 459 PHP, in stock. '
C0 = 'If that exact color/model disappears, keep the budget and stock requirement firm; try another color of the same model before changing models'
PREFS = ['I strongly prefer the red BL22B', 'I prefer the red BL22B', "I'd really like the red BL22B", 'I want the red BL22B',
         'Red BL22B would be ideal', 'My first choice is the red BL22B', 'I strongly prefer the red BL22B over other colors']
CONDS = ['If the red one is out of stock, try another color of the same model before changing models',
         'If the red one is too expensive, try another color of the same model before switching models',
         "If you can't find red, try another color of the same model before changing models",
         'If anything changes, ask me before switching to a different model',
         'Should that exact color/model disappear, keep the budget and stock requirement firm; try another color of the same model before switching models',
         'If that exact color/model disappears, try another color of the same model before changing models; otherwise ask me']
CASES = [(p, C0) for p in PREFS] + [('I strongly prefer the red BL22B', c) for c in CONDS]

def build(pref, cond, cfg):
    c = T.contract(None, pref + '. ' + cond)
    c['predicates'][0]['quote'] = pref
    c['predicates'][1]['quote'] = pref
    if cfg == 'trig':
        c['fallbacks'][0]['trigger'] = TR(cond)
    if cfg == 'altq':
        alt = [part.strip() for part in cond.split(',', 1)[1].split(';') if re.search(r'\bbefore\b', part)][0]
        c['fallbacks'][0]['quote'] = alt
    if cfg == 'nofb':
        c['fallbacks'] = []
    return c

tallies = {}
for agent in AGENTS:
    for pref, cond in CASES:
        q = BASE + pref + '. ' + cond + '.'
        for cfg in ('trig', 'notrig', 'altq', 'nofb'):
            if cfg in ('trig', 'notrig', 'altq') and 'ask me before switching' in cond: continue
            r = once(agent, 'normal', q, [build(pref, cond, cfg)], 30)
            good = r['out'].endswith('/red')
            tallies.setdefault((agent, cfg), []).append(good)
            print(f"{agent:6s} {cfg:6s} {pref[:34]!r:36s} {cond[:84]!r:88s} -> {r['out']:22s} steps={r['n']:2d} comp={r['compiles']} blocked={r['blocked'][-1:]} ep={r['ep']} err={r['err']}", flush=True)
print()
for (agent, cfg), v in tallies.items(): print('TALLY', agent, cfg, sum(v), '/', len(v))
