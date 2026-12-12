import sys, json
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-3-adv')
import ld
race, agent, task = int(sys.argv[1]), sys.argv[2], sys.argv[3]
runs = [int(x) for x in sys.argv[4].split(',')] if len(sys.argv) > 4 else [0, 1]
W = int(sys.argv[5]) if len(sys.argv) > 5 else 300
for e in ld.index(race):
    if e['agent'] != agent or e['task'] != task or e['run'] not in runs: continue
    b = ld.body(race, e['eid'])
    print('=====', agent, task, 'run', e['run'], 'passed', b['passed'], b['termination_code'], 'steps', b['step_count'], b['failure_category'])
    for s in b['interaction']:
        for c in s.get('calls') or []:
            obs = json.dumps(c.get('observation'), ensure_ascii=False)
            print(f"  [{s['step_index']}] {c['tool_name']} {json.dumps(c.get('args'), ensure_ascii=False)[:200]} -> {obs[:W]}")
        if s.get('message'): print(f"      MSG: {str(s['message'])[:400]}")
        if s.get('shopper_message'): print(f"      SHOPPER: {str(s['shopper_message'])[:400]}")
