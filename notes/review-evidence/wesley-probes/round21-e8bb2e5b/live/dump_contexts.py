import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_world as L
H = os.path.dirname(os.path.abspath(__file__))
G = {g['task_id']: g['goal_text'] for g in json.load(open(os.path.join(H, 'live_goals.json')))}
ans = json.load(open(os.path.join(H, sys.argv[3])))
m = L.load(sys.argv[1], 'dc_' + sys.argv[2])
w = L.LiveWorld(G['t-32cbbe307e'], 'dec573ac-93cf-440c-9e94-68378ad0ea00')
proxy, events, _ = L.run(m, w, lambda i, p: ans if i == 1 else None)
for p in proxy.requests[1:3]:
    print('SYSTEM:', p['messages'][0]['content'][:1800]); print('USER:', p['messages'][-1]['content'][:2500]); print('-----')
