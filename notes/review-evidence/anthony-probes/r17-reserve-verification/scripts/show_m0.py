import json, sys
for l in open(sys.argv[1]):
    d = json.loads(l)
    print(d['label'], d['world'], d['implementation_id'], 'max', d['max_steps'], '| steps', d['steps_used'], '| buys', d['purchases'], '| stops', d['stops'], '| err', d['error'])
    print('   ready_after_step', d['ready_after_step'], 'at_readiness', d['at_readiness'], 'finish_steps', d['finish_steps_from_readiness'], 'rereads', d['finish_rereads_from_readiness'])
    print('   acquisitions (path, remaining, reserve, minimum_finish, status, dispatched):', [(a['path'], a['remaining'], a['reserve'], a['minimum_finish'], a['basket_status'], a['dispatched']) for a in d['acquisitions']])
    if '-v' in sys.argv:
        for t in d['trace']: print('      ', t)
