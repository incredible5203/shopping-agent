import pickle, collections, re, sys
rows = []
for R in (49, 50, 51): rows += pickle.load(open(f'out/lpop2_{R}.pkl', 'rb'))
print('distinct pairs', len(rows), 'unstable', sum(r.get('unstable', False) for r in rows))
print('consistency: v14 silent implies v13 silent:', all((not r['s14']) or r['s13'] for r in rows))
ns = [r for r in rows if not r['strict']]
f1 = [r for r in ns if r['s13'] and not r['s14']]
print('not strict', len(ns), 'v13 silent', sum(r['s13'] for r in ns), 'v14 silent', sum(r['s14'] for r in ns), 'F1 flips', len(f1))
def words(s): return set(re.findall('[a-z0-9]+', s.lower().replace('_', ' ')))
def stem(w): return w[:5]
unrel = []
for r in f1:
    prop = r['need'].split(':')[0]
    pw = {stem(w) for w in words(prop)}
    shared = [k for k in r['hits'] if {stem(w) for w in words(k)} & pw]
    if not shared: unrel.append(r)
print('F1 flips whose hitting keys share no word (5-char stem) with the property:', len(unrel))
for r in unrel: print('   ', r['race'], r['task'], r['listing'], repr(r['need']), r['hits'], 'in_cart' if r['in_cart'] else '', 'acc' if r['accepted'] else '')
print('F1 flips by hitting key kind:', collections.Counter('options' if any(k.lower() == 'options' for k in r['hits']) else 'other' for r in f1))
print('F1 flips in a cart:', [(r['race'], r['task'], r['listing'], r['need'], r['hits'], r['accepted']) for r in f1 if r['in_cart']])
rem = [r for r in ns if r['s14']]
print('v14 still silent among read listings:', len(rem))
bound = [r for r in rem if re.search(r'\b(?:at least|at most|under|over|above|below|up to|no more than|no less than|between)\b|&\s*above', r['need'].split(':',1)[1], re.I)]
print('  of which bound-style values:', len(bound))
prose = [r for r in rem if r['top']]
print('  of which some single top-level str field _near_holds the value (joined-text negation clash):', len(prose), collections.Counter((r['task'], r['need']) for r in prose))
