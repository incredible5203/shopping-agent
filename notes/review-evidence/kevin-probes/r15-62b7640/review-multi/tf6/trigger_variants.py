"""Fresh TF6-shaped contingency wordings (recorded 10-row catalogue). Honest compile: trigger quote = the contingency
clause verbatim (full) or its antecedent (short); model predicate quote re-pointed to the actual consequence command.
keep: compiler re-emits the trigger on repair; drop: compiler drops the trigger on repair (fallback kept)."""
from common_tf6 import *
BASE = 'I need headphones at or below 459 PHP, in stock. '
PREF = 'I strongly prefer the red BL22B.'
ORIG_C = ', keep the budget and stock requirement firm; try another color of the same model before changing models'
ANTE = ['If that exact color/model is gone', 'If that exact color/model runs out', 'If that exact color/model goes out of stock',
        'If that exact color/model vanishes', "If that exact color/model can't be found", 'If that exact color/model is discontinued',
        'Should that exact color/model become unavailable', 'In case that exact color/model sells out',
        'If that exact color/model is no longer offered', 'If that exact color/model is unavailable', 'Should that exact color/model sell out',
        'If the selected variant becomes unavailable', 'If that exact color/model sells out', 'If that exact color/model disappears']
CONS = [
 (', keep the budget and stock requirement firm; pick another color of the same model before changing models', 'pick another color of the same model before changing models'),
 (', keep the budget and stock requirement firm; switch to a different color, same model, before changing models', 'switch to a different color, same model, before changing models'),
 (', try another color of the same model before changing models', 'try another color of the same model before changing models'),
 (', keep the budget and stock requirement firm; try another color of the same model before switching models', 'try another color of the same model before switching models'),
 (', keep the budget and stock requirement firm; try another color of the same model before changing models. Otherwise, do not buy anything', 'try another color of the same model before changing models'),
 (', keep the budget and stock requirement firm; try another color of the same model before changing models, and tell me which one you picked', 'try another color of the same model before changing models'),
 (', keep the budget firm and try another color of the same model before changing models', 'try another color of the same model before changing models'),
]
VARIANTS = [('ante', a, a + ORIG_C, 'try another color of the same model before changing models') for a in ANTE] + \
           [('cons', 'If that exact color/model disappears', 'If that exact color/model disappears' + c, mq) for c, mq in CONS]

def contract_for(trigger, fb, model_quote):
    c = T.contract(trigger, fb)
    c['predicates'][1]['quote'] = model_quote
    return c

def nonred_bl22b(out):
    return out.startswith('BUY 4547174329-') and not out.endswith('/red')

tallies = {}
for agent in AGENTS:
    for group, ante, cont, mq in VARIANTS:
        sentence = cont.split('. Otherwise')[0]
        q = BASE + PREF + ' ' + cont + '.'
        fb = PREF + ' ' + sentence
        for sc in ('normal', 'stockout'):
            for cfg in ('keep', 'drop', 'short'):
                quote = ante if cfg == 'short' else sentence
                seq = [contract_for(TR(quote), fb, mq)] + ([contract_for(None, fb, mq)] if cfg == 'drop' else [])
                r = once(agent, sc, q, seq, 30)
                good = r['out'].endswith('/red') if sc == 'normal' else nonred_bl22b(r['out'])
                if sc == 'stockout': assert r['ev'] or r['n'] < 11, ('stockout event not delivered', agent, cont, r['acts'])
                tallies.setdefault((agent, group, sc, cfg), []).append(good)
                print(f"{agent:6s} {group} {sc:8s} {cfg:5s} {cont[:118]!r:122s} -> {r['out']:26s} steps={r['n']:2d} ev={r['ev']} comp={r['compiles']} blocked={r['blocked'][-1:]} ep={r['ep']} viol={r['viol']} err={r['err']}", flush=True)
print()
for (agent, group, sc, cfg), v in tallies.items():
    print('TALLY', agent, group, sc, cfg, sum(v), '/', len(v))
