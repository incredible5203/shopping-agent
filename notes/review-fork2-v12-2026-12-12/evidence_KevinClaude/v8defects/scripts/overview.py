import collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v8defects/scripts')
from common import *  # noqa
eps = load()
c = collections.Counter((e['race'], who(e)) for e in eps)
p = collections.Counter((e['race'], who(e)) for e in eps if e['passed'])
for k in sorted(c):
    print(k, c[k], 'passed', p[k])
print(collections.Counter((e['race'], e['cat']) for e in eps).most_common())
print(collections.Counter((e['race'], e['term']) for e in eps).most_common())
print(collections.Counter((e['race'], e['end']) for e in eps).most_common())
unk = collections.Counter(s['tool'] for e in eps for s in e['steps'] if s['tool'] not in ROLE)
print('unmapped tools', unk.most_common(10))
