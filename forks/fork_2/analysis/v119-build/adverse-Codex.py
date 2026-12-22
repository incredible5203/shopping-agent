"""Vary exactly one condition after a real order question. Stop at the first return to call_reply."""
import runpy,inspect,sys
from pathlib import Path
from collections import Counter
J=Path(__file__).resolve().parent
R=runpy.run_path(str(J/'resources-Codex.py'))
X,E=R['X'],R['E']
class Done(BaseException):pass
def run(q,out):
    inputs=R['archived']('challenge')['inputs']
    inputs={k:c for k,c in inputs.items() if k.startswith('missing/wait/pump/')}
    assert len(inputs)==4
    src=inspect.getsource(X['run'])
    before='        def note_reply(s,*a,**kw):'
    body="""        def call_reply(s,calls,*args):
            if key=='multiple':s.test_calls=calls=list(calls)
            result=super().call_reply(calls,*args)
            if note:raise Done()
            return result
        def decline_now(s,role):
            if note:
                note['decline']=True
                raise Done()
            return super().decline_now(role)
        def gate(s,stage):
            result=super().gate(stage)
            if stage=='order' and s.msg_used and not note:
                note.update(decline=False,reply=s.shopper_words[-1],steps=s.step,consumed=s.msg_used,limit=s.msg_limit)
                if key=='multiple':s.test_calls.extend(s.test_calls[:1])
                elif key=='extra':s.msg_limit+=1
                elif key=='no step':s.max_steps=s.step
                elif key=='different':s.shopper_words[-1]='Please switch to steel.'
                elif key=='condition':s.process[0]['conditional']='if steel'
                elif key=='extra duty':s.process+=s.process[:1]
                elif key=='request':s.request+=' Then check the alternatives.'
                elif key=='no refuse':s.can_refuse=lambda:False
                elif key=='choice':s.choice_due=lambda:True
                elif key=='no gate':s.gate_msgs=0
                elif key=='other role':s.is_refuse=lambda *a:False
                elif key in ('ahead','kept'):setattr(s.env,key,{'x':1})
                elif key in shared:setattr(s,key,{'x':1})
            return result
"""
    shared='pending_write checkout_pending checkout_quote_pending order_events queued chosen bound checkout_quote_start forbidden failed_edits'.split()
    variants=['clean','extra','no step','different','condition','extra duty','request','no refuse','choice','no gate','other role','multiple','ahead','kept',*shared]
    env=dict(X,Done=Done,shared=shared)
    exec(src.replace(before,body+before),env)
    by={};rows={}
    for arm in ('reference','blind','selected'):
        pair=R['load'](q,arm)
        results=rows[arm]={}
        cnt=by[arm]=Counter()
        for name,c in inputs.items():
            for key in variants:
                rec={}
                env.update(key=key,note=rec)
                try:env['run'](pair,c,arm)
                except Done:pass
                assert rec and rec['consumed']==rec['limit']==1,(name,key,rec)
                cnt.update(n=1,clean=int(key=='clean' and rec['decline']),early=int(key!='clean' and rec['decline']))
                results[name+'/'+key]=rec
            for count in (1,2):
                obs=X['run'](pair,dict(c,count=count,positive=True,answer='Yes, go ahead.'),arm)
                assert not obs['errors'],(arm,name,obs['errors'])
                results[name+'/approve/'+str(count)]=obs
                cnt['approved']+=1
        print(arm,cnt)
    E['save'](out,'adverse',rows,dict(by=by))
    assert by['selected']==dict(n=96,early=0,clean=4,approved=8)and by['blind']['early']>0
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
