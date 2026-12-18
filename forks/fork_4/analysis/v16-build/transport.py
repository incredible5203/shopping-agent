"""Hold the scripted shop fixed and vary only the availability of grouped reads."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import fresh as f
from builder import CONTROL, FILES, actual


def run():
    report={}
    for label,path in dict(base=CONTROL,**FILES).items():
        if label!='base':
            actual(path)
        a=f.r.show['load'](path)
        env=a.Runtime.act.__globals__['_EnvLane']
        original=env.foresee
        act=a.Runtime.act
        def monitor(q,name,args):
            data=act(q,name,args)
            if data and name in (q.buy_tool,q.roles.get('open')):
                steps.append(dict(tool=name,ordinal=q.step,calls=q.env.count,rows=len(q.step_rows),
                    kept=len(q.env.kept),groups=q.env.grouped,held=bool(getattr(q,'supply_hold',None)),
                    stale=q.stale_order==q.cart_lines))
            return data
        out={}
        for grouping in (False,True):
            rows={}
            t=Counter()
            trace=Counter()
            for name in f.CASES:
                steps=[]
                with patch.object(env,'foresee',original if grouping else lambda q,actions:None), \
                        patch.object(a.Runtime,'act',monitor):
                    x=f.episode(a,('stock',name,21),act.__code__.co_filename)
                rows[name]=dict(decisions=x,steps=steps)
                trace.update(x['trace'])
                t.update(n=1,requests=x['requests'],microdollars=x['microdollars'],completed=x['finished'],
                         repeats=x['actions'].count('checkout')>1,
                         unsupported=name in ('stale','twice','alternate') and x['bought'])
            print(label,grouping,t,trace,file=sys.stderr,flush=True)
            out['grouped' if grouping else 'single']=dict(rows=rows,totals=t,trace=trace)
        report[label]=dict(**out,sha256=a.source_digest)
    assert report['source']==report['distribution']
    return report


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
