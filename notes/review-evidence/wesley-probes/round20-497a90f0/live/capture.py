import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_world as L
G = {g['task_id']: g['goal_text'] for g in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'live_goals.json')))}
label, path, out = sys.argv[1], sys.argv[2], sys.argv[3]
m = L.load(path, 'cap_' + label)
w = L.LiveWorld(G['t-32cbbe307e'], 'dec573ac-93cf-440c-9e94-68378ad0ea00')
proxy, events, dialogue = L.run(m, w, lambda i, p: None)
json.dump(proxy.requests, open(out, 'w'), indent=1, ensure_ascii=False)
print(label, 'requests', len(proxy.requests), 'world calls', len(w.calls), [ (e.get('event'), e.get('reason') or e.get('outcome')) for e in events if e.get('event') not in ('inference',)][-4:])
