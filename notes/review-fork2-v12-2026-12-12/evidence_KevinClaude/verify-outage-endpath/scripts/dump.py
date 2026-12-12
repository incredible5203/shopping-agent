"""Dump one episode: race, version, validator prefix, task."""
import json, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-outage-endpath/scripts')
from load import *
race, ver, valp, task = sys.argv[1:5]
width = int(sys.argv[5]) if len(sys.argv) > 5 else 260
for name, v, val, it, b in runs(race, ver):
    if b['task_id'] == task and (val or '').startswith(valp):
        print(name, b['task_id'], (val or '')[:8], 'passed', b['passed'], b['failure_category'], b['termination_code'], 'steps', b['step_count'], 'calls', b.get('tool_call_count'), 'end', b.get('end_reason'), 'issues', b.get('observable_issues'))
        for s in b['interaction']:
            for c in s['calls']:
                print(s['step_index'], c['tool_name'], json.dumps(c['args'])[:160], '|', json.dumps(c['observation'])[:width], '| err', c.get('error_code'))
            if s.get('message') or s.get('shopper_message'):
                print('   MSG', s.get('message'), '|| REPLY', s.get('shopper_message'))
