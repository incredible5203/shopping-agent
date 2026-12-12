import collections, json, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/scripts')
from load import *
for race in ['49', '50', '51']:
    tools = collections.Counter()
    sample = {}
    missing = 0; n = 0
    per_group = collections.Counter()
    for a, gi, it, b in episodes(race):
        n += 1
        if b is None:
            missing += 1; continue
        per_group[group(race, a['agent_version_id'])] += 1
        for s in b.get('interaction') or []:
            for c in s.get('calls') or []:
                t = c.get('tool_name'); tools[t] += 1
                if t not in sample:
                    sample[t] = (json.dumps(c.get('args'))[:160], json.dumps(c.get('observation'))[:260])
    print('== race', race, 'episodes', n, 'missing feedback', missing, dict(per_group))
    for t, k in tools.most_common():
        print(f'  {k:7d} {t:22s} args={sample[t][0]}')
        print(f'          obs={sample[t][1]}')
