import sys, json, collections, re
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-4')
import loadr
race, vid = sys.argv[1], sys.argv[2]
shapes = collections.defaultdict(collections.Counter)
n = 0
for val, b in loadr.episodes(race, vid):
    n += 1
    for s in b.get('interaction') or []:
        for c in s.get('calls') or []:
            obs = c.get('observation')
            t = c.get('tool_name')
            if isinstance(obs, dict):
                for k, v in obs.items():
                    if isinstance(v, list) and v and isinstance(v[0], str):
                        fields = tuple(sorted({f.split(':', 1)[0].strip() for f in v[0].split(' | ') if ':' in f}))
                        shapes[(val[:8], t, k, 'strlist')][fields] += 1
                    elif isinstance(v, list) and v and isinstance(v[0], dict):
                        shapes[(val[:8], t, k, 'dictlist')][tuple(sorted(v[0].keys()))] += 1
                    elif isinstance(v, str) and ' | ' in v and v.startswith('id:'):
                        fields = tuple(sorted({f.split(':', 1)[0].strip() for f in v.split(' | ') if ':' in f}))
                        shapes[(val[:8], t, k, 'str')][fields] += 1
                    elif isinstance(v, dict) and len(v) >= 2:
                        shapes[(val[:8], t, k, 'dict')][tuple(sorted(obs.keys()))] += 1
print(race, 'episodes', n)
for key, cnt in sorted(shapes.items()):
    for fields, c in cnt.most_common(2):
        print(key, c, fields[:16])
