import sys, json, gzip, random
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F2-R4/scripts')
from loader import *
race = int(sys.argv[1])
seen = set()
for p in feedback_paths(race):
    b = json.load(gzip.open(p))['body']
    if b['family'] in seen or b.get('termination_code') != 'placed_order':
        continue
    seen.add(b['family'])
    print('=== race', race, b['family'], b['task_id'], 'passed', b['passed'])
    it = b.get('interaction') or []
    names = [c.get('tool_name') for st in it for c in st.get('calls') or []]
    print('  tools:', names)
    for st in it[-4:]:
        for c in st.get('calls') or []:
            print('  ', c.get('tool_name'), json.dumps(c.get('args'))[:200])
            print('     ->', json.dumps(c.get('observation'))[:400])
