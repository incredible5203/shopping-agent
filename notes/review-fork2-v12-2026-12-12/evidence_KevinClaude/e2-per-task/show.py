import sys, json
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-per-task')
from load import *
def short(x, n=300):
    s = json.dumps(x, ensure_ascii=False) if not isinstance(x, str) else x
    return s if len(s) <= n else s[:n] + '...'
def show(race, eid, n=300, steps=None):
    b = feedback(race, eid)
    print('task', b['task_id'], 'passed', b['passed'], 'term', b['termination_code'], 'fail', b['failure_category'], 'steps', b['step_count'], 'end', b['end_reason'])
    for st in b['interaction']:
        si = st.get('step_index')
        if steps and not (steps[0] <= si <= steps[1]):
            continue
        for c in st.get('calls') or []:
            print(f"[{si}] {c.get('tool_name')} {short(c.get('args'), 200)}")
            obs = c.get('observation')
            print('     ->', short(obs, n))
        for k in st:
            if k not in ('step_index', 'calls', 'turn'):
                print('     ', k, short(st[k], n))
if __name__ == '__main__':
    race = int(sys.argv[1]); eid = sys.argv[2]
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 300
    steps = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else None
    show(race, eid, n, steps)
