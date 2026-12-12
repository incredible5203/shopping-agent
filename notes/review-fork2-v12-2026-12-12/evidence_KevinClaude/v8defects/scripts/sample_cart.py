import collections, json, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v8defects/scripts')
from common import *  # noqa
eps = load()
seen = collections.Counter()
for e in eps:
    for s in e['steps']:
        r = ROLE.get(s['tool'])
        if r in ('cart', 'cartview') and seen[(e['race'], s['tool'])] < 2 and isinstance(s['obs'], dict) and s['obs']:
            seen[(e['race'], s['tool'])] += 1
            print(e['race'], r, s['tool'], json.dumps(s['args'])[:200], '->', json.dumps(s['obs'])[:400])
            print('   parsed:', cart_lines(s['obs']))
