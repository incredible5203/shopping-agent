import sys, json
sys.argv=['x','../submitted/multi_optimizer.py','dbg']
import run_multi as R
h=R.h
m=h.load_agent('../submitted/multi_optimizer.py','multi_dbg')
h.ROUTER.world=R.HonestWorld('t-38edeb49f9'); resp=R.Responder([R.compile_dining('unit')]); h.ROUTER.responder=resp
tel=[]
m.run_episode(h.problem('t-38edeb49f9','unit'),telemetry=tel)
for e in tel:
    if e['event'] in ('inference',): print('INF',e.get('purpose'),e.get('model'),e.get('outcome')); continue
    print({k:v for k,v in e.items() if k not in ('family','implementation')})
for c in resp.calls: print(c)
