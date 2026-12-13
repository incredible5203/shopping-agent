# Print an episode's events compactly (skip 'calls').
import json, sys
EV = '/work/_tensor/oro/private/oro/forks/fork_2/eval/'
run, task = sys.argv[1], sys.argv[2]
lim = int(sys.argv[3]) if len(sys.argv) > 3 else 600
for e in json.load(open(EV + run + '/events/X0-' + task + '.json')):
    if e['kind'] == 'calls':
        print('calls', len(e['model'])); continue
    if e['kind'] == 'brief':
        b = e['brief']
        print('BRIEF messages', b.get('messages'), 'steps', b.get('steps'), 'ask_first', b.get('ask_first'), 'process', b.get('process'))
        print('   items', json.dumps(b.get('items'))[:lim])
        continue
    print(json.dumps(e)[:lim])
