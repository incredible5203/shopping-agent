# First event where v14's and v15's traces part, for each goal/episode that changed between v14 and v15.
import json
EV = '/work/_tensor/oro/private/oro/forks/fork_2/eval/'
CASES = [('t-3254025544', 'run68-f2v14-subject-replica', 'run72-f2v15-subject-replica'),
         ('t-6fd2a792df', 'run68-f2v14-subject-replica', 'run72-f2v15-subject-replica'),
         ('t-fa3dff6e42', 'run70-f2v14-subject-replica-rerun', 'run72-f2v15-subject-replica'),
         ('t-2f74bb051d+t-3254025544+t-32cbbe307e+t-3553587b35', 'run69-f2v14-basket4-subject', 'run73-f2v15-basket4-subject'),
         ('t-b47de9595e+t-b834e3e526+t-cfa0144fb0+t-dea5de2a48', 'run71-f2v14-basket4-rerun', 'run73-f2v15-basket4-subject')]
def norm(e):
    return {k: v for k, v in e.items() if k != 'at'}
for task, a, b in CASES:
    A = [norm(e) for e in json.load(open(f'{EV}{a}/events/X0-{task}.json')) if e['kind'] != 'calls']
    B = [norm(e) for e in json.load(open(f'{EV}{b}/events/X0-{task}.json')) if e['kind'] != 'calls']
    print('=' * 110); print(task[:60], a[:5], 'vs', b[:5], 'events', len(A), len(B))
    for i, (x, y) in enumerate(zip(A, B)):
        if x != y:
            print(f'  first differing event #{i}: kind {x["kind"]} vs {y["kind"]}')
            if x['kind'] == y['kind'] == 'brief':
                bx, by = x['brief'], y['brief']
                for k in sorted(set(bx) | set(by)):
                    if bx.get(k) != by.get(k):
                        print(f'     brief.{k}: v14={json.dumps(bx.get(k))[:260]}')
                        print(f'     {" " * (len(k) + 6)} v15={json.dumps(by.get(k))[:260]}')
            else:
                print('     v14:', json.dumps(x)[:400]); print('     v15:', json.dumps(y)[:400])
            break
    # first difference in the interview (asks)
    qa = [(e['q'], e['a']) for e in A if e['kind'] == 'ask']; qb = [(e['q'], e['a']) for e in B if e['kind'] == 'ask']
    print('  v14 messages:'); [print('     ', q[:100], '->', r[:60]) for q, r in qa]
    print('  v15 messages:'); [print('     ', q[:100], '->', r[:60]) for q, r in qb]
