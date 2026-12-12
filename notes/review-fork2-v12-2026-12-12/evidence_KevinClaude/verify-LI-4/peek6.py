import sys, json, collections, re
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-4')
import loadr
vid = dict(loadr.agents('r49'))['sasu_v8']
seen = set()
for val, b in loadr.episodes('r49', vid):
    for s in b.get('interaction') or []:
        for c in s.get('calls') or []:
            t = c.get('tool_name')
            if t in ('ItemsHunt', 'DataProperties', 'ExaminePage', 'WeighItems') and (val[:8], t) not in seen:
                seen.add((val[:8], t))
                print(val[:8], t, json.dumps(c.get('observation'))[:1000]); print()
