"""Checkout/decline refusals: what the store says (read-only)."""
import collections, glob, gzip, json, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v8defects/scripts')
from survey_tools import episodes  # noqa

def norm(t):
    t = re.sub(r'p-[0-9a-f]{12}', 'P', t)
    t = re.sub(r'\d+(\.\d+)?', 'N', t)
    return t[:160]

for raw in sys.argv[1:]:
    c = collections.Counter()
    ex = {}
    for a, it, b in episodes(raw):
        for s in b.get('interaction') or []:
            for call in s.get('calls') or []:
                o = call.get('observation')
                if isinstance(o, dict) and 'refusal' in o:
                    t = json.dumps(o)[:400]
                    k = (call.get('tool_name'), norm(str(o.get('refusal'))))
                    c[k] += 1
                    ex.setdefault(k, (a['agent_name'], b['task_id'], t))
    print('==', raw)
    for k, n in c.most_common(40):
        print(f'{n:5d} {k[0]} | {k[1]}')
        print('       e.g.', ex[k][0], ex[k][1], ex[k][2][:300])
