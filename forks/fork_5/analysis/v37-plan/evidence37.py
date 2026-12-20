"""Connect model proposals, page observations, edits, contacts and the final dispatch."""
from pathlib import Path
import sys,contextlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
import trial37 as testbed
from trial37 import *

import extra37
CASES={**stores37.TRACES, 'extra37':('inactive/yes/0/4/one/revise','empty/open/1/4/pair/revise',
        'opaque/yes/0/4/one/revise','concealed/yes/0/4/one/revise','hidden/open/1/4/pair/revise',
        'decimal/yes/0/4/one/revise','multi/yes/0/4/one/revise','statement/yes/1/4/pair/revise')}

def inspect_case(a,g,k):
    log=[]
    def snapshot(self):
        return dict(vetoes=getattr(self,'vetoes',0),ranked=getattr(self,"ranked",False),step=self.step,left=self.left(),reserve=self.tail(),short=None in self.page_gap,
            gap=sorted(x for x in self.page_gap if isinstance(x,str)),paid=self.page_paid or '',hold=self.dispatch_hold,
            messages=self.msg_used,edits=self.cart_touched,rows=sorted(self.rows),pages=self.pages_read,
            process=bool(self.process),pending=self.purchase_pending,terms=repr(self.field_terms),fields=repr(self.field_rows),cart=sorted(self.cart_ids()),cancelled=self.order_cancelled,loops=self.loop_calls)
    def watch(name,fn):
        def measured(self,*args,**kwargs):
            before=snapshot(self)
            ev=dict(method=name,before=before)
            log.append(ev)
            if name in ('act','dispatch_issue'):ev.update(tool=args[0],args=deepcopy(args[1]))
            if name=='pick_pages':ev['observation']=deepcopy(args[2])
            if name=='read_shape':ev['observation']=deepcopy(args[1])
            if name=='property_conflict':
                ev.update(row=deepcopy(self.full.get(args[0]) or self.rows.get(args[0])),query=self.request,brief=deepcopy(self.brief))
            if name=='unspelled':ev['raw']=deepcopy(args[1])
            if name in ('reshape_call','answer_known','carry_out'):ev.update(tool=args[0].name,args=deepcopy(args[0].args))
            if name in ('property_conflict','states_needs','stated_fit','value_fit','eligible_price','opening_search','proven_basket','cart_writes','order_basket'):ev['input']=deepcopy(args)
            value=fn(self,*args,**kwargs)
            ev['after']=snapshot(self)
            if name in ('reshape_call','answer_known'):ev['resolved']=deepcopy(args[0].args)
            if name=='read_shape':ev['shape']=deepcopy(value)
            if name=='unspelled':ev['processed']=deepcopy(value)
            if name=='act':
                ev['sent']=self.step!=before['step']
                if isinstance(value,dict):ev['result']=deepcopy(value.get('observation'))
            if name=='tools_kept':ev['available']=value[1] is None or self.roles.get('search') in value[1]
            if name in ('turn_open','dispatch_issue','field_issue','check_cart','reconsider_edit','basket_issue','property_conflict','states_needs','stated_fit','value_fit','eligible_price','opening_search','proven_basket','due_finish','cart_writes','order_basket','carry_out'):ev['decision']=deepcopy(value)
            return value
        return measured
    with contextlib.ExitStack() as stack:
        for name in ('unspelled','page_limits','search_note','finish','tools_kept','reshape_call','answer_known','read_shape','pick_pages','act','note_seen','turn_open','dispatch_issue','carry_out','field_requests','field_issue','check_cart','reconsider_edit','basket_issue','property_conflict','states_needs','stated_fit','value_fit','eligible_price','opening_search','proven_basket','due_finish','cart_writes','order_basket'):
            if not hasattr(a.Loom,name):continue
            stack.enter_context(patch.object(a.Loom,name,watch(name,getattr(a.Loom,name))))
        v=normalize(extra37.one(a,'facts37',k) if g=='extra37' else testbed.one(a,g,k))
    return v,log

def study(arm):
    a=fresh(variant(arm))
    results={}
    for g,cases in CASES.items():
        rows=read('cross/extra-'+arm+'.json.xz') if g=='extra37' else get(arm,g)
        for k in cases:
            v,events=inspect_case(a,g,k)
            assert v==rows[k],(arm,g,k)
            results[g+'/'+k]=dict(outcome=v['result'],actions=v['actions'],events=events)
    return results

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT and sys.argv[1:] in ([],['--record'])
    pinned()
    data={a:study(a) for a in ('v36','XPSF',FINAL)}
    check('evidence.json.xz',data,'--record' in sys.argv)
    print('Verified',sum(map(len,data.values())),'instrumented episodes')
