import collections, json, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/scripts')
from load import episodes, group
from roles import ROLE

def unwrap(o):
    """Return (inner, notes, kind) where kind in {'plain','refusal','wrapped'}."""
    if not isinstance(o, dict):
        return o, [], 'plain'
    if 'refusal' in o and 'observation' in o:
        n = o['refusal'] if isinstance(o['refusal'], list) else [o['refusal']]
        return o['observation'], n, 'refusal'
    if len(o) == 2:
        ks = list(o)
        lists = [k for k in ks if isinstance(o[k], list) and all(isinstance(x, str) for x in o[k])]
        dicts = [k for k in ks if isinstance(o[k], dict)]
        if len(lists) == 1 and len(dicts) == 1:
            return o[dicts[0]], o[lists[0]], 'wrapped'
    return o, [], 'plain'

if __name__ == '__main__':
    ex = collections.defaultdict(list)
    cnt = collections.Counter()
    for r, name, vid, val, b in episodes():
        for s in b.get('interaction') or []:
            for c in s.get('calls') or []:
                t = c.get('tool_name'); role = ROLE[r].get(t)
                inner, notes, kind = unwrap(c.get('observation'))
                if notes:
                    cnt[(r, role, kind)] += 1
                    if len(ex[(r, role, kind)]) < 12:
                        ex[(r, role, kind)].append((t, notes))
    for k in sorted(cnt):
        print(k, cnt[k])
        for t, n in ex[k]:
            print('     ', t, json.dumps(n)[:300])
