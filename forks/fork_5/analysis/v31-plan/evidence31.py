"""Connect model proposals, page observations, edits, contacts and the final dispatch."""
from pathlib import Path
import sys,contextlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
import trial31 as testbed
from trial31 import *

CASES={
    'span31':('open/4/0/0/one','open/7/1/1/pair','open/8/1/0/pair','open/12/0/1/one',
              'yes/5/1/0/pair','yes/6/0/0/one','no/7/0/0/pair','cancel/8/1/0/one','yes/12/1/1/pair'),
    'signal31':('blank/6/yes/0/one','space/9/open/0/pair','missing/6/no/1/pair','null/6/yes/0/one',
                'permanent/9/open/0/one','price/6/yes/1/one','count/6/yes/1/one','duplicate/9/yes/1/pair',
                'clean/9/yes/0/pair','zero/6/open/0/pair','unknown/9/yes/1/one'),
    'quote31':('club/1/9/pair','wrapping/0/1/one','returns/0/9/pair','other/1/1/one','both/0/9/pair','assembly/1/1/one'),
    'charge31':('service/0/1/one','extra/0/1/pair','lookup/0/9/pair','fee/1/1/one','cent/1/9/pair','free/0/9/pair')}

def inspect_case(a,g,k):
    log=[]
    def snapshot(self):
        return dict(step=self.step,left=self.left(),reserve=self.tail(),short=None in self.page_gap,
            gap=sorted(x for x in self.page_gap if isinstance(x,str)),paid=self.page_paid or '',hold=self.dispatch_hold,
            messages=self.msg_used,edits=self.cart_touched,rows=sorted(self.rows),pages=self.pages_read,
            process=bool(self.process),pending=self.purchase_pending)
    def watch(name,fn):
        def measured(self,*args,**kwargs):
            before=snapshot(self)
            ev=dict(method=name,before=before)
            log.append(ev)
            if name in ('act','dispatch_issue'):ev.update(tool=args[0],args=deepcopy(args[1]))
            if name=='pick_pages':ev['observation']=deepcopy(args[2])
            if name=='carry_out':ev.update(tool=args[0].name,args=deepcopy(args[0].args))
            value=fn(self,*args,**kwargs)
            ev['after']=snapshot(self)
            if name=='act':
                ev['sent']=self.step!=before['step']
                if isinstance(value,dict):ev['result']=deepcopy(value.get('observation'))
            if name=='tools_kept':ev['available']=value[1] is None or self.roles.get('search') in value[1]
            if name in ('turn_open','dispatch_issue'):ev['decision']=value
            return value
        return measured
    with contextlib.ExitStack() as stack:
        for name in ('tools_kept','pick_pages','act','note_seen','turn_open','dispatch_issue','carry_out'):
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
    data={a:study(a) for a in ('v30',FINAL)}
    check('evidence.json.xz',data,'--record' in sys.argv)
    print('Verified',sum(map(len,data.values())),'instrumented episodes')
