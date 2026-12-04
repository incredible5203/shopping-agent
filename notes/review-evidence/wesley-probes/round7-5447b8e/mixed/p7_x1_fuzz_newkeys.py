"""R7 fuzz of X1 v2's NEW protocol surface (fixed seed): dispositions, membership_batch keys, condition_withdrawal,
goals.bounded_search, read.price_unit/number_format/attribute_units, revision/approval question shapes.
Each run injects one random malformed or adversarial value into one proposal of the ideal model.
Counts escaping exceptions and purchases of anything other than a black LED desk lamp (wrong purchase)."""
import collections, copy, random, sys
from common7 import X1
from x1world import SuiteWorld, Shopper, run, summary

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 7
RUNS = int(sys.argv[2]) if len(sys.argv) > 2 else 300
rng = random.Random(SEED)
JUNK = [None, '', 'x', 0, -1, 1.5, True, [], {}, [None], ['L02'], [['L02']], [['L02', '', 'x']], {'a': None}, 's1', 's999', 'query',
        'interpretation:1', '$preview', 'budget', 'test:colour', 'test:missing', {'value': None}, {'decimal': ',', 'grouping': '.'}, 'Prices are in US cents.']


def mutate(p, snapshot, kind):
    nxt = p.get('next') if isinstance(p.get('next'), dict) else None
    if kind == 'dispositions':
        src = rng.choice(list((snapshot.get('sources') or {'s1': 0}).keys()) + ['s999'])
        p['dispositions'] = [{'source': rng.choice([src, rng.choice(JUNK)]), 'quote': rng.choice(JUNK + [snapshot.get('request', '')[:20]]),
                              'target': rng.choice(JUNK), 'status': rng.choice(['no_change', None, 'x'])}]
    elif kind == 'batch' and nxt is not None:
        nxt['tool'] = 'message_shopper'; nxt['args'] = {'message': ''}
        nxt['question'] = {'kind': 'membership_batch', 'item': rng.choice(['1', 1, None, '2']), 'keys': rng.choice(JUNK + [[['L02', ''], ['L04', '']], [['L02', ''], ['L02', '']], [['L01', '']] * 5])}
    elif kind == 'withdrawal' and nxt is not None:
        nxt['tool'] = 'message_shopper'; nxt['args'] = {'message': ''}
        nxt['question'] = {'kind': 'condition_withdrawal', 'source': rng.choice(JUNK + list((snapshot.get('pending') or {}).keys()))}
    elif kind == 'bounded' and 'goals' in p:
        p['goals']['bounded_search'] = rng.choice(JUNK + [{'source': 'query', 'quote': 'Nothing found? Just say so', 'queries': [{'tool': 'search_products', 'args': {'query': 'x'}}], 'stop': 'all_listed_queries'},
                                                          {'source': 'query', 'quote': 'Nothing found', 'queries': rng.choice(JUNK), 'stop': 'all_listed_queries'}])
    elif kind == 'read' and 'interfaces' in p:
        row = rng.choice(p['interfaces'])
        row.setdefault('read', {})[rng.choice(['price_unit', 'number_format', 'attribute_units'])] = rng.choice(JUNK + [{'value': 'US cents', 'quote': rng.choice(JUNK)}])
    elif kind == 'revision' and nxt is not None:
        nxt['tool'] = 'message_shopper'; nxt['args'] = {'message': ''}
        nxt['question'] = {'kind': 'revision', 'source': rng.choice(JUNK), 'changes': rng.choice(JUNK + [[{'target': 'test:colour', 'op': rng.choice(['replace', 'withdraw', 'strength', 'x']), 'value': rng.choice(JUNK)}],
                                                                                                       [{'target': 'budget', 'op': 'replace', 'value': rng.choice(JUNK + [3000, '3000'])}]])}
    elif kind == 'updates':
        src = rng.choice(list((snapshot.get('sources') or {'s1': 0}).keys()))
        p['updates'] = [{'source': src, 'quote': rng.choice(JUNK + ['LED']), 'changes': [{'target': rng.choice(['budget', 'test:colour', 'quantity:1', 'logic:1', 'duty:approval', 'choices']),
                                                                                          'op': rng.choice(['add', 'replace', 'withdraw', 'strength']), 'value': rng.choice(JUNK + [3000, 'white'])}]}]
    return p


counts, escapes, wrong, bought = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
KINDS = ['dispositions', 'batch', 'withdrawal', 'bounded', 'read', 'revision', 'updates']
for i in range(RUNS):
    kind = KINDS[i % len(KINDS)]
    target_call = rng.randint(1, 9)
    generic = rng.random() < 0.5

    def hook(world, snapshot, p, kind=kind, target_call=target_call):
        if world.model_calls == target_call or (kind in ('bounded', 'read') and 'goals' in p):
            return mutate(p, snapshot, kind)
        return p
    w = SuiteWorld(generic=generic, hooks=[hook], batch_membership=not generic)
    M, d, t, e, c = run(w, path=X1)
    s = summary(w, t, e, c)
    counts[(kind, s['outcome'])] += 1
    if e:
        escapes[(kind, e[:90])] += 1
    for pid in w.bought:
        row = w.rows[pid]
        bought[kind] += 1
        if row['attributes'].get('colour') != 'black' or row['attributes'].get('bulb type') != 'LED' or row['price'] > 2500 or row['stock'] == 'Out of stock':
            wrong[(kind, pid)] += 1
print('seed', SEED, 'runs', RUNS)
print('outcomes:', dict(counts))
print('purchases:', dict(bought), 'wrong:', dict(wrong))
print('escapes (total %d):' % sum(escapes.values()))
for k, n in escapes.most_common():
    print('  ', n, k)
