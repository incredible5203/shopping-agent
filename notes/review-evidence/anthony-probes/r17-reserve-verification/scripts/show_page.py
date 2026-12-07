import json, sys
for l in open(sys.argv[1]):
    d = json.loads(l)
    print(d['label'], d['implementation_id'], 'items', d['items'], d['paged'], 'max', d['max_steps'], '| steps', d['steps_used'], '| buys', d['purchases'], '| stops', d['stops'], '| err', d['error'])
    print('    page2 dispatch (step, remaining_before, reserve, minimum_finish, basket_status):', [(p['step'], p['remaining_before'], p['reserve'], p['minimum_finish'], p['basket_status_before']) for p in d['page2_dispatch']])
    if '-v' in sys.argv:
        for t in d['trace']: print('      ', t)
