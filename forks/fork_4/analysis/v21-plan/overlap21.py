"""Inspect the ten older residuals and isolate timestamp and re-edit effects on the same fixtures."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy21 import v,ARM
sys.path.insert(0,str(v.HERE.parent/'v12-plan'))
import overlap as o


def run():
    report={}
    for code in ('base',ARM,'integer','extend','both'):
        label=code if code in ('base',ARM) else ARM
        a=o.p.d.f.load(v.write(label))
        act=a.Runtime.act
        def observed(q,name,args):
            r=act(q,name,args)
            if r is not None and name in (q.buy_tool,q.cart_tool) and q.step>=3:
                pending=getattr(q,'pending_lines',None)==q.cart_lines
                stale=q.stale_order==q.cart_lines
                if code in ('extend','both') and name==q.buy_tool and stale and not pending:
                    q.pending_lines=q.cart_lines.copy()
                log.append(dict(name=name,step=r.get('step'),direct=q.direct_result(r),stale=stale,
                         pending=pending,after=getattr(q,'pending_lines',None)==q.cart_lines))
            return r
        records={}
        details={}
        counts=Counter()
        residual=[]
        with patch.object(a.Runtime,'act',observed),patch.dict(o.p.d.OUTCOMES,o.cases):
            for name in o.cases:
                for mode in ('normal','missing','text_step','same','twice','renew','opaque','terms','earlier'):
                    log=[]
                    group='terms' if mode in ('terms','earlier') else 'refresh' if mode in ('same','twice','renew','opaque') else 'entry'
                    shape='missing' if mode=='earlier' else mode
                    # Supply a control with a genuine integer at the same ordinal. No input coercion in the agent.
                    if code in ('integer','both') and mode=='text_step':
                        shape='normal'
                    case=name+'/'+mode
                    r=records[case]=o.p.observe(a,(group,'probe','standard',8,name,shape))
                    actions=[x['name'] for x in r['wire']]+r['attempted']
                    allowed=name in ('permit','poll','invited') or mode=='renew'
                    positive=name in o.positive and mode in ('normal','missing','text_step','same','twice')
                    repeat=actions.count('pay_now')>1
                    if positive and repeat:
                        residual.append(case)
                    if positive or code!='base' and r!=base[case]:
                        details[case]=dict(steps=log,actions=actions,attempts=r['attempted'],finished=r['finished'])
                    counts.update(n=1,allowed=allowed,lost=allowed and not repeat,risks=positive and repeat,
                                  changed=code!='base' and r!=base[case],requests=r['calls'])
        if code=='base':
            base=records
        report[code]=dict(totals=counts,residual=residual,digest=o.p.d.digest(list(records.values())),
                          agent=a.source_digest,details=details)
    return report


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
