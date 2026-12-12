"""Print a condensed timeline of episodes of an agent on a task (read-only)."""
import json, sys, re
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v8defects/scripts')
from survey_tools import episodes  # noqa
raw, agent, task = sys.argv[1], sys.argv[2], sys.argv[3]
maxlen = int(sys.argv[4]) if len(sys.argv) > 4 else 260
for a, it, b in episodes(raw):
    if a['agent_name'] != agent or b['task_id'] != task:
        continue
    print('#', agent, task, 'validator', it.get('validator_hotkey', '')[:8], 'passed', b['passed'], b.get('failure_category'), b.get('termination_code'), 'steps', b.get('step_count'), b.get('end_reason'))
    for s in b.get('interaction') or []:
        for c in s.get('calls') or []:
            args = json.dumps(c.get('args'))[:200]
            obs = json.dumps(c.get('observation'))
            obs = re.sub(r'"search_rows": \[.*?\]\}', '"search_rows": [...]}', obs)
            print(f"  {s['step_index']:3d} {c.get('tool_name')} {args} -> {obs[:maxlen]}")
