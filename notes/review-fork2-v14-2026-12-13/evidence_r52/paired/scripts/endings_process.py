"""Item 4: runs lost to steps/messages running out, and to the order/approval process (failure_category), train vs
sasu_v8. Also message use (property questions vs other messages) and injected end-time events.
Usage: python3 -I -B endings_process.py RAW_DIR [--validator PREFIX]"""
import argparse, collections, os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runs as R  # noqa: E402
P = R.P

ap = argparse.ArgumentParser(); ap.add_argument('raw'); ap.add_argument('--validator', default='')
args = ap.parse_args()
runs = R.load(args.raw)
by_task, vocab, held, shape, budget, accepted, passable, family = R.annotate(runs)
AG = ('train', 'sasu_v8')
mine = [r for r in runs if r['agent'] in AG and r['validator'].startswith(args.validator)]
print(f'== {os.path.basename(os.path.dirname(args.raw.rstrip("/")))}' + (f' on {args.validator}' if args.validator else ' (all runs)'))
UNANSWERED = {'pacing', 'confused', 'generic other', 'unclassed', 'none'}
for a in AG:
    g = [r for r in mine if r['agent'] == a]
    c = collections.Counter()
    for r in g:
        c['runs'] += 1
        c['passed'] += r['passed']
        if not r['passed']:
            c['failed'] += 1
            c[f"failed: {r['termination']} / {r['category']}"] += 1
            if r['termination'] not in ('placed_order', 'declined'):
                c['LOST: no final order (steps / agent stopped)'] += 1
                c['LOST: no final order, after an injected event'] += r['events'] > 0
            used = len(r['pairs'])
            if used >= budget[r['task']] and r['classes'] and r['classes'][-1] in UNANSWERED and passable[r['task']]:
                c['LOST (passable task): message budget used up, last reply unanswered'] += 1
            if r['category'] == 'process_requirement_missed':
                c['LOST: process_requirement_missed'] += 1
                c['LOST: process_requirement_missed on a passable task'] += passable[r['task']]
                c['LOST: process missed, heard every held-back property, passable'] += passable[r['task']] and held[r['task']] <= r['heard']
        props = [m for m, _ in r['pairs'] if P.asked_properties(m)]
        other = [m for m, _ in r['pairs'] if not P.asked_properties(m)]
        c['messages'] += len(r['pairs'])
        c['property questions'] += len(props)
        c['other messages'] += len(other)
        c['runs with an unused message'] += len(r['pairs']) < budget[r['task']]
        c['runs with a non-property message'] += bool(other)
        c['runs with an injected event'] += r['events'] > 0
        c['passed, with an injected event'] += r['events'] > 0 and r['passed']
    print(f'-- {a}')
    for k in ['runs', 'passed', 'failed', 'messages', 'property questions', 'other messages', 'runs with an unused message',
              'runs with a non-property message', 'runs with an injected event', 'passed, with an injected event']:
        print(f'   {k:60s} {c[k]}')
    for k in sorted(k for k in c if k.startswith('LOST')):
        print(f'   {k:60s} {c[k]}')
    for k in sorted(k for k in c if k.startswith('failed:')):
        print(f'   {k:60s} {c[k]}')

# paired on shared validators: process miss vs pass
va = {r['validator'] for r in mine if r['agent'] == 'train'} & {r['validator'] for r in mine if r['agent'] == 'sasu_v8'}
idx = {(r['agent'], r['task'], r['validator']): r for r in mine}
pc = collections.Counter()
for (a, t, v), r in idx.items():
    if a != 'train' or v not in va or ('sasu_v8', t, v) not in idx:
        continue
    s = idx[('sasu_v8', t, v)]
    pc[(r['category'], s['category'])] += 1
if pc:
    print('-- shared-validator task pairs, (train category, sasu category) where they differ:')
    for (x, y), n in sorted(pc.items(), key=lambda kv: -kv[1]):
        if x != y:
            print(f'   train {str(x):28s} sasu {str(y):28s} {n}')
