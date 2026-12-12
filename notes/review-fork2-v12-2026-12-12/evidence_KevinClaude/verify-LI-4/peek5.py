import sys, json, collections, re
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-4')
import loadr, fullcount_lib as F
race, who = sys.argv[1], sys.argv[2]
vid = dict(loadr.agents(race))[who]
shown = collections.Counter()
for val, b in loadr.episodes(race, vid):
    for k, s in enumerate(b.get('interaction') or []):
        if s.get('shopper_message') or s.get('message'):
            break
        for c in s.get('calls') or []:
            recs = []
            F.records(c.get('observation'), recs)
            for ident, cat, f, fl in recs:
                if f and not cat:
                    key = (val[:8], c.get('tool_name'))
                    if shown[key] < 1:
                        shown[key] += 1
                        print(key, json.dumps(c.get('observation'))[:900])
                        print()
