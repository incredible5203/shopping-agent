"""Trace both sides of each changed release case, before and after the first divergent request."""
from pathlib import Path
import sys,itertools,contextlib
from copy import deepcopy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial40 import *
def one(a,p,reply,flip,tolerant):
    m=modules[a]
    stages=[]
    requests=[]
    answer=scope.h.Stub.answer
    def model(self,body):
        kind,res=answer(self,body)
        requests.append((kind,sha(json.dumps(body,sort_keys=True).encode())))
        return kind,res
    def observe(method,fn):
        def call(self,*args,**kw):
            out=fn(self,*args,**kw)
            event=dict(method=method)
            if method in ('lane_pick','next_question'):event.update(proposed=deepcopy(out),query=self.request)
            elif method=='hear_answer':
                event.update(labels=deepcopy(args[1]),receipt=deepcopy(args[3]),kind=self.reply_kind,
                    told=deepcopy(self.items[0].told),retired=sorted(self.done_labels))
            elif method=='act' and args[0]==self.roles.get('ask'):event.update(tool=args[0],args=deepcopy(args[1]))
            else:return out
            stages.append(event)
            return out
        return call
    with contextlib.ExitStack() as st:
        st.enter_context(patch.object(scope.h.Stub,'answer',model))
        for method in ('lane_pick','next_question','act','hear_answer'):
            st.enter_context(patch.object(m.Loom,method,observe(method,getattr(m.Loom,method))))
        x=scope.products.one(m,p,2,reply,flip,tolerant)
    assert [r['method'] for r in stages]==['lane_pick','next_question','act','hear_answer']
    assert stages[1]['proposed'][1]==stages[3]['labels']
    assert list(stages[2]['args'].values())==[stages[1]['proposed'][3]]
    assert len(requests)==x['calls']
    return dict(row={k:str(v) for k,v in dict(arm='K',**x).items()},stages=stages),requests
if __name__=='__main__':
    assert __debug__
    _,scope,store=setup(Path(sys.argv[1]))
    modules={a:store.load(a) for a in ('B','R')}
    rows=[]
    for args in itertools.product(scope.products.PRODUCTS,range(2),range(2),range(2)):
        b,x=one('B',*args)
        r,y=one('R',*args)
        diff=next(i for i,(l,h) in enumerate(zip(x,y),1) if l!=h)
        assert b['stages'][0]==r['stages'][0]
        rows.append(dict(B=b,R=r,first=diff,stage=x[diff-1][0],after_stage=y[diff-1][0]))
    print(len(rows),Counter((r['first'],r['stage'],r['after_stage']) for r in rows))
    (HERE/'causes.json.xz').write_bytes(lzma.compress(json.dumps(rows,sort_keys=True).encode()))
