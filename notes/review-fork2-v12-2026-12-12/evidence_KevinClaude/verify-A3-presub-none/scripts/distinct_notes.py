import collections, json, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/scripts')
from load import episodes, group
from roles import ROLE
from notes_survey import unwrap
cnt = collections.Counter()
for r, name, vid, val, b in episodes():
    for s in b.get('interaction') or []:
        for c in s.get('calls') or []:
            inner, notes, kind = unwrap(c.get('observation'))
            for n in notes:
                cnt[(r, n)] += 1
for (r, n), v in sorted(cnt.items(), key=lambda kv: (kv[0][0], -kv[1])):
    print(r, v, n[:230])
