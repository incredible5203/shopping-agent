import collections, json, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/scripts')
from load import episodes
from roles import ROLE
top = collections.Counter(); linek = collections.Counter(); wrap = collections.Counter(); argk = collections.Counter()
buyobs = collections.Counter()
for r, name, vid, val, b in episodes():
    for s in b.get('interaction') or []:
        for c in s.get('calls') or []:
            t = c.get('tool_name'); role = ROLE[r].get(t)
            o = c.get('observation')
            if role in ('cart', 'cartview', 'buy', 'decline'):
                if isinstance(o, dict):
                    top[(r, role, t, tuple(sorted(o.keys())))] += 1
                    inner = o.get('observation', o) if 'refusal' in o else o
                    if isinstance(inner, dict):
                        for k, v in inner.items():
                            if isinstance(v, list):
                                for x in v:
                                    if isinstance(x, dict):
                                        linek[(r, t, k, tuple(sorted(x.keys())))] += 1
                            if isinstance(v, dict):
                                wrap[(r, t, k, tuple(sorted(v.keys())))] += 1
                else:
                    top[(r, role, t, type(o).__name__)] += 1
            if role == 'cart':
                a = c.get('args') or {}
                for k, v in a.items():
                    if isinstance(v, list):
                        for x in v:
                            if isinstance(x, dict):
                                argk[(r, t, k, tuple(sorted(x.keys())))] += 1
                    else:
                        argk[(r, t, k, type(v).__name__)] += 1
for name, C in [('top', top), ('line', linek), ('wrapped', wrap), ('args', argk)]:
    print('==', name)
    for k, v in sorted(C.items()):
        print('  ', k, v)
