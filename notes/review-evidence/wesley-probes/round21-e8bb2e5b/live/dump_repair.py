"""Print the repair request (second compile call) an agent sends after a given first compile answer on the live-shaped
hoodie task: its validation_error and the system-prompt text that differs from the first call."""
import json, sys, os, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_world as L
H = os.path.dirname(os.path.abspath(__file__))
G = {g['task_id']: g['goal_text'] for g in json.load(open(os.path.join(H, 'live_goals.json')))}
path, label, answer_file, mutate = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
ans = json.load(open(os.path.join(H, answer_file)))
if mutate == 'nf_unresolved': ans['clauses'][9].update(kind='unresolved', targets=[])
if mutate == 'complete_false_steps': ans.update(complete=False, unresolved=["Wrap up inside 38 steps, otherwise it doesn't count"])
m = L.load(path, 'dr_' + label)
w = L.LiveWorld(G['t-32cbbe307e'], 'dec573ac-93cf-440c-9e94-68378ad0ea00')
proxy, events, _ = L.run(m, w, lambda i, p: copy.deepcopy(ans) if i <= 2 else None)
if len(proxy.requests) > 1:
    a, b = proxy.requests[0], proxy.requests[1]
    print(label, 'second request model', b['model'])
    ctx = json.loads(b['messages'][-1]['content'])
    print('  validation_error:', json.dumps(ctx.get('validation_error'))[:900] if isinstance(ctx, dict) else '')
    s0, s1 = a['messages'][0]['content'], b['messages'][0]['content']
    print('  system same as first call:', s0 == s1, len(s0), len(s1))
    if s0 != s1: print('  second system head:', s1[:700])
print('  world calls', len(w.calls), [(e.get('event'), e.get('reason') or e.get('outcome')) for e in events if e.get('event') in ('blocked', 'episode')][-1:])
