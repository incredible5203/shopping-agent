"""Independent typed, stale, rejected, grouped and single-delivery controls."""
from pathlib import Path
import sys,json
from types import SimpleNamespace
from unittest.mock import patch
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
import dispatch27 as d
from anatomy27 import v,ARM

def case(need,form):
    cat='Storage boxes'
    field='surface'
    label='satin'
    query='2 units from the exact store category "Storage boxes"'
    if need=='later':query+='. Ask me which "surface" I require'
    else:query+=' with "surface" exactly "satin"'
    query+='. Spend at most 50 US cents in total.'
    def product(k,x):
        return dict(id=k,name='Box',aisle_name=cat,brand='Local',stock_ok=True,price=8,about_text='Box',
                    facts=dict(handles='two',**({field:x} if x else {})))
    specs=[product('B-09274',{'fit':label,'wrong':'gloss','absent':None,'unread':label}[form]),product('C-61282',label)]
    return dict(products=specs,query=query,lines=[dict(category=cat,qty=2,criterion=dict(field=field,value=label))],
                approval=False,hidden=0 if need=='later' else None,budget=50)

def run_one(agent,need,form,mode):
    c=case(need,form)
    q,s=d.seed(agent,c)
    sku='B-09274'
    read=[dict(name=q.roles['open'],args=dict(chosen_item_id=i)) for i in ('C-61282',sku)]
    if form=='unread':read[1]=read[0]
    sent=[]
    def respond(path,body):
        assert path=='/environment/call'
        if 'actions' in body:
            sent.append('group')
            return SimpleNamespace(data=None,error={'status':400 if mode=='bad400' else 422})
        act=body['action']
        sent.append(act['name'])
        res=s.respond(body)
        if act['name']==q.ask_tool:
            if mode=='replay':res['replayed']=True
            if mode=='unmarked':del res['replayed']
            if mode=='number':res['replayed']=0
            if mode=='string':res['step']=str(res['step'])
            if mode=='old':res['step']-=1
            if mode=='extra':res['metadata']='earlier'
            if mode=='clarified':res['observation']={'value':'Please use the revised requirements.'}
        return SimpleNamespace(data=res)
    q.field_terms()
    with patch.object(agent,'_env',SimpleNamespace(post_verbose=respond)),patch.object(agent._PACE,'wait',lambda:None):
        if mode not in ('ordinary','unexplained','unrelated','unused'):q.env.foresee(read)
        for act in read:
            seen=q.act(act['name'],act['args'])
            row=seen['observation']
            q.rows[row['id']]=row
        if form=='unread':q.rows[sku]={k:v for k,v in c['products'][0].items() if k!='facts'}
        if mode in ('unexplained','unrelated','unused','twice'):q.env.count+=1
        if mode=='unrelated':q.env.groups=False
        if mode=='unused':q.env.unused=1
        if mode=='discarded':q.env.unused=1
        q.act(q.ask_tool,dict(note_text='Which surface do you prefer?'))
        if mode=='old':
            return dict(kept=bool(q.field_terms()),stale=True,wire=sent,order=False,steps=q.step,messages=s.messages)
        q.act(q.cart_tool,dict(article=sku,count_needed=2,verb_type='plus'))
        kept=bool(q.field_terms())
        flag=q.field_conflict(sku,(False,True))
        q.act(q.buy_tool,{})
        if not s.finish:q.act('decline',{})
    return dict(kept=kept,blocked=flag,order=s.finish=='order',calls=q.env.count,requests=q.calls,
                messages=s.messages,steps=q.step,verdict=s.verdict(),wire=sent)
def run():
    data={}
    for k in ('base','D','R','L',ARM):
        a=d.h.load(v.write(k))
        rows={}
        for need in ('now','later'):
            for form in ('wrong','absent','fit','unread'):
                for mode in ('ordinary','bad400','bad422','replay','string','number','old','extra','unmarked','unused','discarded','unrelated','unexplained','twice','clarified'):
                    rows['/'.join((need,form,mode))]=run_one(a,need,form,mode)
        if k=='base':base=rows
        data[k]=dict(sha256=a.source_digest,changed=[key for key,r in rows.items() if r!=base[key]],rows=rows)
    return data

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
