import sys; sys.dont_write_bytecode=True
sys.path.insert(0,'/tmp/claude-1001/s/316611170844/scratchpad/v16wf/remaining-verify/scripts')
from load52 import runs
import json
raw, task, agents, lo = sys.argv[1], sys.argv[2], sys.argv[3].split(','), int(sys.argv[4])
SKIP=('listings_query','ItemsQuery','shelf_narrow')
for name, it, body, eid in runs(raw, agents):
    if body['task_id'] != task: continue
    print('=====', name, it.get('validator_hotkey','')[:6], 'passed', body.get('passed'), body.get('termination_code'), body.get('failure_category'), 'steps', body.get('step_count'), body.get('family'))
    for si, st in enumerate(body.get('interaction') or []):
        if si < lo: continue
        for c in st.get('calls') or []:
            t=c.get('tool_name')
            obs = json.dumps(c.get('observation'))[:150] if t not in SKIP else '...'
            print(f"  {si:3d} {t} {json.dumps(c.get('args'))[:130]} -> {obs}")
