"""Hidden-need density of the replica four-goal baskets that M1 names (the baskets of run65's plan.json), and v12's
process step read from them (run65 events)."""
import json, gzip
R = '/work/_tensor/oro/private/oro/notes/qualifying-replica/data'
E = '/work/_tensor/oro/private/oro/forks/fork_2/eval/run65-f2v12-basket4-subject'
rt = json.load(gzip.open(R + '/tasks.json.gz'))
jobs = json.load(open(E + '/plan.json'))['jobs']
tot = items = zero = 0
for _, b in jobs:
    ts = b.split('+'); n = [len(rt[t].get('hidden_needs') or []) for t in ts]
    tot += sum(n); items += len(ts); zero += sum(n) == 0
    print(b, n)
print(f'needs {tot} over {items} goals = {tot / items:.2f} per item; baskets with no need {zero} of {len(jobs)}')
for _, b in jobs:
    ev = json.load(open(f'{E}/events/X0-{b}.json'))
    for e in ev:
        if e.get('kind') == 'brief' and (e['brief'].get('process') or []):
            print('process steps read by v12 in', b, ':', e['brief']['process'], '| budget_scope', e['brief'].get('budget_scope'), '| fits', e['brief'].get('fits'))
        if e.get('kind') == 'ask' and b.endswith('6fd2a792df'):
            print('   ask:', e['q'], '->', e['a'])
