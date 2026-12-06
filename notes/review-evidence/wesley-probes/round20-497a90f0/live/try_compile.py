"""Feed one handwritten compile answer to an agent on the live-shaped hoodie task; every later model call gets an error
body. Prints whether compilation was accepted, any compile_error, the next request purposes and the world calls."""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_world as L
G = {g['task_id']: g['goal_text'] for g in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'live_goals.json')))}
label, path, answer_file = sys.argv[1], sys.argv[2], sys.argv[3]
answer = json.load(open(answer_file))
m = L.load(path, 'try_' + label)
w = L.LiveWorld(G['t-32cbbe307e'], 'dec573ac-93cf-440c-9e94-68378ad0ea00')
proxy, events, dialogue = L.run(m, w, lambda i, p: answer if i == 1 else None)
ctx = []
for p in proxy.requests:
    try: ctx.append(json.loads(p['messages'][-1]['content']))
    except Exception: ctx.append({})
print(label, 'requests', len(proxy.requests), [p['messages'][0]['content'].split('\n')[0][:30] for p in proxy.requests])
for c in ctx[1:3]:
    if isinstance(c, dict) and c.get('validation_error'): print('  validation_error:', json.dumps(c['validation_error'])[:600])
print('  world calls', [c['name'] for c in w.calls])
print('  events', [(e.get('event'), e.get('reason') or e.get('outcome')) for e in events if e.get('event') not in ('inference', 'context_budget')][-6:])
