import sys, json, collections, re
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-4')
import loadr
race = sys.argv[1]
fields_eq = collections.Counter()
strrec = collections.Counter()
for name, vid in loadr.agents(race):
    if name not in ('train', 'sasu_v8'):
        continue
    for val, b in loadr.episodes(race, vid):
        for s in b.get('interaction') or []:
            for c in s.get('calls') or []:
                obs = c.get('observation')
                def walk(x, depth=0):
                    if depth > 6: return
                    if isinstance(x, str):
                        if ' | ' in x and re.match(r'\s*\w+:\s', x):
                            parts = x.split(' | ')
                            strrec[(val[:8], c.get('tool_name'))] += 1
                            for f in parts:
                                if ':' in f:
                                    k, v = f.split(':', 1)
                                    if v.count('=') >= 2:
                                        fields_eq[(val[:8], k.strip())] += 1
                    elif isinstance(x, dict):
                        for v in x.values(): walk(v, depth + 1)
                    elif isinstance(x, list):
                        for v in x: walk(v, depth + 1)
                walk(obs)
print(race)
for k, v in sorted(strrec.items()): print(' strrec', k, v)
for k, v in sorted(fields_eq.items()): print(' eqfield', k, v)
