"""Template-sentence handling on the submitted S0 (live-shaped hoodie task), counting model calls before the first world
call. The careful answer targets the steps sentence at the reserved 'steps' target and the nothing-found sentence at item 1."""
import json, copy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import live_world as L
H = os.path.dirname(os.path.abspath(__file__))
G = {g['task_id']: g['goal_text'] for g in json.load(open(os.path.join(H, 'live_goals.json')))}
base = json.load(open(os.path.join(H, 'careful_S0.json')))
def v(name, f):
    a = copy.deepcopy(base); f(a); return name, a
NONE_I, STEPS_I = 9, 8
V = [v('as written (steps -> "steps", nothing-found -> item 1)', lambda a: None),
     v('nothing-found as context', lambda a: a['clauses'][NONE_I].update(kind='context', targets=[])),
     v('nothing-found as procedure, no targets', lambda a: a['clauses'][NONE_I].update(kind='procedure', targets=[])),
     v('nothing-found as unresolved', lambda a: a['clauses'][NONE_I].update(kind='unresolved', targets=[])),
     v('steps as context', lambda a: a['clauses'][STEPS_I].update(kind='context', targets=[])),
     v('steps as procedure, no targets', lambda a: a['clauses'][STEPS_I].update(kind='procedure', targets=[])),
     v('complete:false (nothing else changed)', lambda a: a.update(complete=False)),
     v('no clause ledger', lambda a: a.pop('clauses'))]
m = L.load(sys.argv[1], 'pt_' + sys.argv[2])
for name, ans in V:
    w = L.LiveWorld(G['t-32cbbe307e'], 'dec573ac-93cf-440c-9e94-68378ad0ea00')
    proxy, events, _ = L.run(m, w, lambda i, p, ans=ans: ans if p['messages'][0]['content'].startswith('single.request') else None)
    first = next((i for i, p in enumerate(proxy.requests) if not p['messages'][0]['content'].startswith('single.request')), len(proxy.requests))
    print(json.dumps({'target': sys.argv[2], 'variant': name, 'reached_world': bool(w.calls), 'compile_calls': sum(p['messages'][0]['content'].startswith('single.request') for p in proxy.requests),
                      'models': [p['model'].split('/')[1] for p in proxy.requests[:first]], 'stop': [(e.get('event'), e.get('reason') or e.get('outcome')) for e in events if e.get('event') in ('blocked', 'episode')][-1:]}, ensure_ascii=False), flush=True)
