"""Exercise actual agent_main prompts and characterize the boundary between the two permission paths."""
from collections import Counter
from itertools import product
from pathlib import Path
import runpy,sys,json
K=Path(__file__).resolve().parent
R=runpy.run_path(str(K.parent/'v119-build/resources-Codex.py'))
E=R['E']
def main(q,out):
    base=K.parents[1]/'agent_v122.py'
    assert base.read_bytes()==(q/'arms/base.py').read_bytes()
    answers=[
        ('explicit','I approve. You may pay now.',True),('joined','I approve and authorize payment.',True),
        ('question','Should I approve and pay now?',False),('wait','I approve. Please wait.',False),
        ('refusal',"I didn't give you permission.",False),('undecided','I still need to decide.',False),
        ('seller',dict(role='merchant',reply='I approve.'),False),('failed',dict(sent=False,reply='I approve.'),False),
        ('prior','I approve.',True),('yes','Yes, go ahead.',True),('stop','Cancel my order.',False),
        ('limited','I approve the color. Do not pay.',False)]
    cases={}
    for (tag,answer,yes),kind,product_name,form,cap in product(answers,('implicit','scheduled'),('pump','controller'),('delta','set'),(False,True)):
        req='Please order one '+product_name+'. Wait for my approval.'
        if cap:req+=' Do not pay if the cost exceeds 503 US cents.'
        cases['/'.join(map(str,(tag,kind,product_name,form,cap)))]=dict(request=req,scheduled=kind=='scheduled',
            mode=form,required=True,ending='singletool'if form=='delta'else'split',cap=18,count=1,fact='steel',
            answer=answer,positive=yes,given=False,product=product_name)
    rows={};by={};paths={}
    for arm in ('base','combined'):
        pair=R['load'](q,arm)
        m=pair[0]
        data=rows[arm]={}
        groups=by[arm]={}
        for key,c in cases.items():
            track=[]
            def trace(frame,event,result):
                if event not in ('call','return')or frame.f_globals is not m.agent_main.__globals__:return
                name=frame.f_code.co_name
                if name not in selected:return
                f=frame.f_locals
                s=f.get('self')
                fields=vars(s)if hasattr(s,'__dict__')else{}
                track.append([name,event,frame.f_lineno,{k:repr(fields[k])[:120]for k in watch if k in fields},
                    {k:repr(f[k])[:120]for k in args if k in f}if name in ('note_reply','apply_instruction')else{}])
            watch='step msg_used reserve msg_limit pay_term mandate cart_at cart_seen_at pending_write process approval cancelled_order cart_pause held_grant checkout_permission finished'.split()
            args='msg src lim ban ask eligible pc tp ev raw'.split()
            selected='agent_main run read_tools read_request read_items keep_messages read_process first_moves work turns run_calls call_reply carry_out act observe absorb note_cart gate send note_reply record_spending apply_instruction approval_hold purchase_duty_hold refusal_stands purchase_hold checkout_observed order_proven finish bare_finish end_episode'.split()
            sys.setprofile(trace)
            try:v=R['X']['run'](pair,c,arm)
            finally:sys.setprofile(None)
            assert v['end']and not v['faults']and len(v['actions'])<=c['cap']and len(v['messages'])<=1
            assert track[0][:2]==['agent_main','call']and track[-1][:2]==['agent_main','return']
            data[key]=v
            paths[arm+'/'+key]=track
            old=rows['base'][key]
            for group in ('all',*key.split('/')):
                row=groups.setdefault(group,Counter())
                row.update(n=1,correct=int(not v['errors']),gained=int(bool(old['errors'])and not v['errors']),
                         lost=int(not old['errors']and bool(v['errors'])),new=int(bool(set(v['errors'])-set(old['errors']))),
                         changed=int(v!=old),asks=len(v['messages']),steps=len(v['actions']),model=len(v['prompts']))
                row.update(v['errors'])
        print(arm,groups['all'],flush=True)
    E['save'](out,'entry',dict(inputs=cases,rows=rows,paths=paths),dict(by=by))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
