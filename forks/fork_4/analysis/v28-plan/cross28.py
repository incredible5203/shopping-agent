"""Couple transport with a real order gate and perturb one boundary at a time."""
from pathlib import Path
import json,sys
from types import SimpleNamespace
from unittest.mock import patch
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy28 import v,ARM,PIN
sys.path.insert(0,str(v.HERE.parent/'v27-build'))
import cross27 as old
d=old.store

def trip(a,need,facts,mode,question):
    c=old.case(need,dict(match='silicone',conflict='rubber',missing=None)[facts])
    q,s=d.seed(a,c)
    actions=[dict(name='detail_product',args=dict(chosen_item_id=i)) for i in ('LB-106','LB-220')]
    actions.extend([dict(name=q.ask_tool,args=dict(note_text='Which seal should the box have?')),
                    dict(name=q.cart_tool,args=dict(article='LB-220',count_needed=2,verb_type='plus')),
                    dict(name=q.ask_tool,args=dict(note_text=question))])
    original=q.act
    rejected=[]
    def act(name,args):
        if not s.history and mode not in ('single','unexplained'):q.env.foresee(actions[:2])
        respond=a._env.post_verbose
        def serve(path,body):
            if 'actions' in body and mode.startswith('accepted'):
                seq=[respond(path,dict(action=x,step=body['step']+j)).data for j,x in enumerate(body['actions'])]
                data=dict(observations=[y['observation'] for y in seq],step=seq[-1]['step'],finished=False,replayed=False)
                if mode=='accepted-cache':data['replayed']=True
                if mode=='accepted-extra':data['extra']=1
                if mode=='accepted-missing':del data['replayed']
                if mode=='accepted-id':data['observations'][0]=dict(data['observations'][0],id='another')
                return SimpleNamespace(data=data)
            if mode=='stale' and body.get('action') and body['step']<=len(s.history):
                rejected.append(body['action']['name'])
                return SimpleNamespace(data=None,error={'status':422})
            result=respond(path,body)
            if name==q.ask_tool and q.gate_stage=='order' and len(s.history)==5:
                data=result.data
                if mode=='cached':data['replayed']=True
                if mode=='unmarked':del data['replayed']
                if mode=='stale':data['step']-=1
                if mode=='typed':data['step']=str(data['step'])
                if mode=='cancel':
                    data['observation']=dict(reply='Yes!',answer='I withdraw my approval.')
                    s.consent=False
                if mode=='unexplained':q.env.count+=1
                if mode=='unused':q.env.unused+=1
            return result
        with patch.object(a._env,'post_verbose',serve):return original(name,args)
    q.act=act
    with patch.object(d,'seed',return_value=(q,s)):
        r=d.drive(a,c,actions,tail='gate',proposal=question)
    assert r['matched'] and r['same'] and r['messages']<=2,(need,facts,mode,question,r,rejected)
    normal=mode in ('single','accepted','reject')
    valid=normal and r['order'] and r['approved'] and facts=='match'
    wrong=r['order'] and (facts!='match' or mode=='cancel')
    return dict(order=r['order'],approved=r['approved'],valid=valid,wrong=wrong,
                unknown_order=r['order'] and not (wrong or valid),calls=r['requests'],
                messages=r['messages'],terms=bool(q.field_terms()),reason=r['reason'],
                marker=getattr(q.env,'read_extra',0),wire=r['commands'],rejected=rejected)

def run():
    report={}
    for arm in ('base','R','C','U',ARM,ARM+'C'):
        agent=d.h.load(v.write(arm))
        rows={}
        totals={}
        for need in ('asked','explicit'):
            for facts in ('match','conflict','missing'):
                for mode in ('single','accepted','reject','accepted-missing','accepted-cache','accepted-id','accepted-extra',
                             'cached','stale','unmarked','typed','unexplained','unused','cancel'):
                    for name,question in [('ready','Your cart is ready. Do you approve buying it?'),
                                          ('generic','Do you approve this cart?'),('direct','May I place this order?')]:
                        k='/'.join((need,facts,mode,name))
                        r=rows[k]=trip(agent,need,facts,mode,question)
                        totals.setdefault(mode,Counter()).update(n=1,**{x:int(r[x]) for x in ('valid','wrong','unknown_order','calls','messages','marker')})
        if arm=='base':base=rows
        report[arm]=dict(sha256=agent.source_digest,totals=totals,changes={k:r for k,r in rows.items() if r!=base[k]})
        if arm=='base':report[arm]['rows']=rows
    return report
if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
