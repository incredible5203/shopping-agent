"""Paired entrypoint observations of eligibility, budget, read decisions and checkout."""
from pathlib import Path
import sys,contextlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
import trial30 as testbed
from trial30 import *

CASES={
    'edge30':('plain/0/1/pair','silent/1/1/one','earlier/0/0/pair','consent/1/1/pair','failed/1/0/one'),
    'gap30':('short/0/1/pair','permanent/1/0/one','drift/0/0/one','late/1/1/pair','consent/0/1/one'),
    'review30':('refused/0/0/one','consent/0/0/one','upper/1/1/pair','renewal/1/1/pair'),
    'billing30':('handling/1/1/pair','card/0/1/one','neutral/0/0/one','zero/1/0/pair','clean/1/1/one'),
    'caps30':('lower/0/0','higher/1/1','each/1/0','quoted/1/0','small/1/1','implicit/0/1')}

def inspect_case(a,g,k):
    log=[]
    def snapshot(self):
        return dict(step=self.step,left=self.left(),reserve=self.tail(),short=None in self.page_gap,
            gap=sorted(x for x in self.page_gap if isinstance(x,str)),paid=self.page_paid or '',hold=self.dispatch_hold,
            messages=self.msg_used,unit=self.brief.get('budget_unit'),edits=self.cart_touched)
    def watch(name,fn):
        def measured(self,*args,**kwargs):
            before=snapshot(self)
            ev=dict(method=name,before=before)
            log.append(ev)
            if name=='act':ev.update(tool=args[0],args=deepcopy(args[1]))
            if name=='take_fit':ev['proposal']=deepcopy(args[0])
            if name=='read_budget':
                ev['amount']=args[0].get('budget')
                ev['scope']=args[0].get('budget_scope')
            value=fn(self,*args,**kwargs)
            ev['after']=snapshot(self)
            if name=='act':ev['sent']=self.step!=before['step']
            if name=='tools_kept':ev['available']=value[1] is None or self.roles.get('search') in value[1]
            if name=='take_fit':ev['accepted']=[i for _,i in args[2]]
            if name=='turn_open':ev['continuing']=value
            return value
        return measured
    with contextlib.ExitStack() as stack:
        for name in ('tools_kept','pick_pages','act','take_fit','turn_open','read_budget','carry_out'):
            stack.enter_context(patch.object(a.Loom,name,watch(name,getattr(a.Loom,name))))
        v=normalize(testbed.one(a,g,k))
    return v,log

def study(arm):
    a=fresh(variant(arm))
    results={}
    for g,cases in CASES.items():
        rows=get(arm,g)
        for k in cases:
            v,events=inspect_case(a,g,k)
            assert v==rows[k],(arm,g,k)
            results[g+'/'+k]=dict(outcome=v['result'],actions=v['actions'],events=events)
    return results

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT and sys.argv[1:] in ([],['--record'])
    pinned()
    data={a:study(a) for a in ('v29',FINAL)}
    check('evidence.json.xz',data,'--record' in sys.argv)
    print('Verified',sum(map(len,data.values())),'instrumented episodes')
