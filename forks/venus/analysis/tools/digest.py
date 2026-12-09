import json, sys, collections
S = '/tmp/claude-1001/s/316611170844'
tasks = {t['task_id']: t for t in json.load(open(f'{S}/venus-problems/v10q.json'))['qualifying_tasks']}
cruz = json.load(open(f'{S}/cruz/feedback-problems.json'))
venus = json.load(open(f'{S}/venus-problems/feedback-v10q.json'))
def short(o, n=230):
    s = json.dumps(o, ensure_ascii=False)
    return s if len(s) <= n else s[:n] + '…'
def obs_view(name, obs):
    if isinstance(obs, dict):
        for k, v in obs.items():
            if isinstance(v, list) and v and isinstance(v[0], dict):
                rows = []
                for r in v[:8]:
                    keep = {kk: vv for kk, vv in r.items() if not isinstance(vv, (dict, list)) and kk not in ('details_text', 'description', 'about_text')}
                    nested = {kk: vv for kk, vv in r.items() if isinstance(vv, dict)}
                    rows.append(short({**keep, **{kk: vv for kk, vv in nested.items()}}, 260))
                extra = {kk: vv for kk, vv in obs.items() if kk != k}
                return f'{k}[{len(v)}] ' + short(extra, 120) + '\n          ' + '\n          '.join(rows)
    return short(obs, 400)
def episode(r):
    fb = r.get('feedback') or {}
    lines = [f"  outcome={fb.get('failure_category') or 'passed'} end={fb.get('termination_code')} steps={fb.get('step_count')} issues={fb.get('observable_issues')}"]
    for st in fb.get('interaction') or []:
        for c in st.get('calls') or []:
            lines.append(f"   {st.get('step_index')}: {c.get('tool_name')} {short(c.get('args'), 160)}\n        -> {obs_view(c.get('tool_name'), c.get('observation'))}")
    return '\n'.join(lines)
want = sys.argv[1:]
for task in want:
    print('#' * 100); print('TASK', task); print('REQUEST:', tasks.get(task, {}).get('goal_text'))
    for label, data in (('CRUZ', cruz), ('VENUS', venus)):
        for ep, r in sorted(data.items(), key=lambda kv: kv[1]['run']):
            if r['item'] == task:
                print(f'--- {label} run {r["run"]}'); print(episode(r))
