import json, sys
from collections import Counter, defaultdict
sys.path.insert(0,'.')
import tr, ms
def agg(inv):
    out={}
    for side in ('control','current'):
        t=tr.load(side,inv); d=defaultdict(Counter)
        for e in t['episodes']:
            c=ms.cand(e)
            if not c.startswith('M'): continue
            d[c]['eps']+=1; d[c]['steps']+=e.get('env_steps') or 0; d[c]['inf']+=e.get('inference_calls') or 0
            d[c]['orders']+= tr.order_view(e) is not None
            for k,v in (e.get('env_counts') or {}).items():
                if any(w in k for w in ('message','contact','ask','customer')): d[c]['msgs']+=v
        out[side]=d
    return out
if __name__=='__main__':
    for inv in map(int, sys.argv[1:]):
        a=agg(inv)
        s=[]
        for c in sorted(set(a['control'])|set(a['current'])):
            x,y=a['control'][c],a['current'][c]
            s.append(f"{c}: eps {x['eps']} ord {x['orders']}->{y['orders']} steps {x['steps']}->{y['steps']} ({y['steps']-x['steps']:+d}) inf {x['inf']}->{y['inf']} ({y['inf']-x['inf']:+d}) msgs {x['msgs']}->{y['msgs']}")
        print(inv, ' | '.join(s))
