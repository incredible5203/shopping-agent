import sys; sys.dont_write_bytecode=True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/remaining-verify/scripts')
from load52 import runs
import json
raw, task = sys.argv[1], sys.argv[2]
agents = sys.argv[3].split(',') if len(sys.argv)>3 else None
for name, it, body, eid in runs(raw, agents):
    if body['task_id'] != task: continue
    print('=====', name, eid, it.get('validator_hotkey','')[:6], 'passed', body.get('passed'), body.get('termination_code'), body.get('failure_category'), 'steps', body.get('step_count'), body.get('family'))
    for si, st in enumerate(body.get('interaction') or []):
        for c in st.get('calls') or []:
            obs = json.dumps(c.get('observation'))[:260]
            print(f"  {si:2d} {c.get('tool_name')} {json.dumps(c.get('args'))[:160]} -> {obs}")
        if st.get('shopper_message'): print('     SHOPPER:', str(st['shopper_message'])[:200])
