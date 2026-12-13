import sys; sys.dont_write_bytecode=True
sys.path.insert(0,'/tmp/claude-1001/s/316611170844/scratchpad/v16wf/remaining-verify/scripts')
from load52 import runs
import json
raw=sys.argv[1]; tasks=set(sys.argv[2].split(','))
for name,it,body,eid in runs(raw):
    if body['task_id'] in tasks and name in ('train','sasu_v8'):
        steps=body.get('interaction') or []
        last=[ (si,c.get('tool_name'),json.dumps(c.get('args'))[:80], json.dumps(c.get('observation'))[:200]) for si,st in enumerate(steps) for c in st.get('calls') or []][-3:]
        print(body['task_id'], name, it.get('validator_hotkey','')[:6], body.get('passed'), body.get('termination_code'), body.get('failure_category'), body.get('step_count'))
        for l in last: print('    ', *l)
