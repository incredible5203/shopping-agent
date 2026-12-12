import collections, json, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/scripts')
from load import episodes
cnt = collections.Counter()
ex = {}
neps = collections.Counter()
for r, name, vid, val, b in episodes():
    neps[r] += 1
    for s in b.get('interaction') or []:
        for c in s.get('calls') or []:
            k = (r, c.get('tool_name'))
            cnt[k] += 1
            if k not in ex:
                ex[k] = (json.dumps(c.get('args'))[:200], json.dumps(c.get('observation'))[:400], bool(s.get('message')), bool(s.get('shopper_message')))
print(neps)
for k in sorted(cnt):
    print(k, cnt[k])
    print('    args', ex[k][0])
    print('    obs ', ex[k][1])
    print('    msg/reply', ex[k][2], ex[k][3])
