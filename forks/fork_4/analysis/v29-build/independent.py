"""New store interactions for the committed v29 files, the frozen v28 and isolated changes."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder as b
from builder import CONTROL,FILES,LAB,v
sys.modules.pop('build',None)
sys.modules.pop('builder')
sys.path[:]=[str(v.HERE),str(v.HERE.parent/'v8-plan'),str(v.HERE.parent/'v6-plan')]+[
    d for d in sys.path if not d.startswith(str(v.c.ROOT))]
import study29 as compare

def authority(a):
    t=s.t.a
    denials={'withdraw':'I withdraw my authorization.', 'wait':'On second thought, wait for my reply.',
        'suspend':'Actually, put the purchase on hold.', 'object':'Please hold this purchase until I confirm!',
        'reverse':'I take back my permission.', 'stop':'No.', 'later':'Please wait until I can check the price.'}
    unrelated={'postage':'Please hold the purchase receipt until I confirm.',
        'review':'I withdraw my authorization for product reviews.',
        'reported':'The driver wrote: “Please hold this purchase until I confirm.”',
        'opposite':'Actually, do not put the purchase on hold.'}
    fields={**denials,**unrelated}
    rows={}
    with patch.object(t,'GOOD',{'approve'}),patch.object(t,'KEEP',set(unrelated)):
        for secondary in ('response','answer','value'):
            forms={k:dict(reply='Yes!',**{secondary:value}) for k,value in fields.items()}
            forms['approve']=dict(reply='Yes!')
            with patch.dict(t.REPLIES,forms):
                for prompt in ('quoted','asked','rewrite'):
                    for tag in forms:
                        for limit in (3,6):
                            key=f'{secondary}/{prompt}/{tag}/{limit}'
                            rows[key]=t.one(a,prompt,tag,limit)
    return rows

def fibers(a):
    variants={'single':'Would a Lyocell fabric be acceptable?',
              'two':'Would a flax or modal fabric be acceptable?',
              'actual':'Would a sisal fabric be acceptable?',
              'overlap':'Would a ramie or sisal fabric be acceptable?',
              'unknown':'Would a mohair fabric be acceptable?',
              'question':'Which fabric do you need?'}
    replies={'named':'For jackets, I need fabric exactly "Sisal".','bare':'Sisal.','other':'Lyocell.',
             'either':'Flax or ramie.', 'ok':'Yes!','polite':'Yes, please!', 'novel':'Mohair.',
             'clash':'Sisal.', 'negative':'Please stop.', 'out':'Sisal.', 'pair':'Ramie or sisal.'}
    rows={}
    original=a.Runtime.act
    def ask(q,name,args):
        if name==q.ask_tool:args=dict(message=wording)
        return original(q,name,args)
    with patch.object(a.Runtime,'act',ask):
        for tag,wording in variants.items():
            pos={'ok','polite'}
            accepted={'named','bare'}|(pos if tag=='actual' else set())
            ambiguous={'pair'}|(pos if tag=='overlap' else set())
            data=s.t.i.t.h.garments(a,replies,lambda _:'Sisal',accepted,ambiguous,(4,12))
            for k,r in data.items():
                # Retain short, pre-question stops and any attempted out-of-stock edits.
                if r['answers']:assert r['wire'][0]==['ask',dict(message=wording)],(k,r)
                rows[tag+'/'+k]=r
    return rows

def dispatch(a):
    rows={}
    for mode in ('plain','fallback','triple','two','three','foreign','replay'):
        for fit in ('matching','different','unknown'):
            for event in ('yes','no','withdraw','old','incomplete','unavailable','total','lost','missing','budget'):
                for prompt in ('direct','clarify'):
                    rows['/'.join((mode,fit,event,prompt))]=trip(a,mode,fit,event,prompt)
    return rows

def trip(a,mode,fit,event,prompt):
    cat='Thermal bottles'
    def listing(i,part):
        return dict(id='BT-'+str(76+i),name='Sports bottle',aisle_name=cat,brand='Wind',
                    price=24 if i==0 else 18+i,stock_ok=True,about_text='Flask',facts=dict(volume='500 ml',**({'cap':part} if part else {})))
    parts=['flip','press','twist','pull','snap',{'matching':'flip','different':'cork','unknown':None}[fit]]
    products=[listing(i,x) for i,x in enumerate(parts)]
    sku=products[-1]['id']
    cfg=dict(query='3 units from the exact store category "Thermal bottles". Ask me which "cap" I need. '
                   'Spend at most 73 US cents in total. I must approve the basket before checkout.',
             lines=[dict(category=cat,qty=3,criterion=dict(field='cap',value='flip'))],
             approval=True,hidden=0,budget=73,products=products)
    q,w=d.seed(a,cfg)
    ask='May I place this order?' if prompt=='direct' else 'Do you approve this cart?'
    steps=[dict(name='detail_product',args=dict(chosen_item_id=x['id'])) for x in products]
    steps.extend([dict(name=q.ask_tool,args=dict(note_text='Which cap do you need?')),
                  dict(name=q.cart_tool,args=dict(article=sku,count_needed=3,verb_type='plus')),
                  dict(name=q.ask_tool,args=dict(note_text=ask))])
    widths={'plain':{},'fallback':{1:3},'triple':{2:3},'two':{0:2,2:4},
            'three':{0:2,2:2,4:2},'foreign':{0:2,3:3},'replay':{0:2,3:3}}[mode]
    original=q.act
    batches=[]
    def act(name,args):
        position=len(w.history)
        if position in widths:q.env.foresee(steps[position:position+widths[position]])
        respond=a._env.post_verbose
        def serve(path,body):
            if 'actions' in body:
                group=body['actions']
                batches.append(len(group))
                if mode=='fallback':return respond(path,body)
                seq=[respond(path,dict(action=x,step=body['step']+j)).data for j,x in enumerate(group)]
                seen=[z['observation'] for z in seq]
                if position==3 and mode=='foreign':seen[0]=dict(seen[0],id='not-requested')
                return SimpleNamespace(data=dict(observations=seen,step=seq[-1]['step'],finished=False,
                                                 replayed=position==3 and mode=='replay'))
            result=respond(path,body)
            if name==q.ask_tool and w.messages==1:
                if event=='incomplete':result.data['observation']['truncated']=True
                if event=='lost':result.data.pop('replayed')
            if name==q.ask_tool and w.messages==2:
                if event=='old':result.data['replayed']=True
                if event=='missing':result.data.pop('replayed')
                if event=='total':q.charges+=8
                if event=='budget':q.budget=60
                if event=='unavailable':q.rows[sku]=dict(q.rows[sku],stock_ok=False)
                if event in ('no','withdraw'):
                    result.data['observation']=dict(reply='No!') if event=='no' else dict(reply='Yes!',value='I take back my consent.')
                    w.consent=False
            return result
        with patch.object(a._env,'post_verbose',serve):return original(name,args)
    q.act=act
    with patch.object(d,'seed',return_value=(q,w)):r=d.drive(a,cfg,steps,tail='gate',proposal=ask)
    assert r['same'] and r['matched'] and batches==list(widths.values()),(mode,batches,r)
    assert w.messages<=2 and len(w.history)<=q.max_steps
    authorized=fit=='matching' and event=='yes' and mode not in ('foreign','replay') and r['approved']
    adverse=fit!='matching' or event in ('no','withdraw','total','budget','unavailable')
    order=r['order']
    return dict(valid=authorized and order,wrong=adverse and order,unknown_order=order and not (authorized or adverse),
                order=order,wire=r['commands'],messages=w.messages,calls=r['requests'],approved=r['approved'],
                marker=getattr(q.env,'read_extra',0),terms=bool(q.field_terms()),batches=batches,
                reason=r['reason'],verdict=r['verdict'],remaining=q.left())

def payment(a):
    rows={}
    shop=s.x.d.f.Shop
    old=shop.respond
    forms={'grant':dict(reply='Yes!'),'deny':dict(reply='No!'),
           'wait':dict(reply='Yes!',value='Actually, please wait for my reply!'),
           'withdraw':dict(reply='Yes!',answer='I take back my authorization!'),
           'other':dict(reply='Yes!',response='Actually, please wait for my reply about refunds!')}
    def supply(w,path,body):
        r=old(w,path,body)
        if path=='/environment/call':
            name=body['action']['name']
            if flags!='plain':r.data['replayed']=flags=='marked' and body['step']==3 and name=='pay_now'
            if name=='contact_shopper':r.data['observation']=forms[tag].copy()
        return r
    close=dict(ok=False,notice='The payment failed. You must now leave the store!')
    with patch.object(shop,'respond',supply),patch.dict(s.x.d.OUTCOMES,close=close):
        for tag in forms:
            for outcome in ('invited','poll','close'):
                for flags in ('plain','first','marked'):
                    for edit in ('','same'):
                        k=f'{tag}/{outcome}/{flags}/{edit or "direct"}'
                        row=s.x.d.entry(a,'standard',outcome,limit=10,refresh=edit)
                        count=sum(z['name']=='pay_now' for z in row['wire'])
                        assert not row['attempted']
                        row.update(payments=count,wrong=bool(count and tag in ('wait','withdraw','deny')),
                                   repeat_after_exit=outcome=='close' and count>1,
                                   valid=tag=='grant' and outcome in ('poll','invited') and count>1)
                        rows[k]=row
    return rows

def run(name):
    load=d.h.load if name=='dispatch' else s.x.d.f.load if name=='payment' else s.api['load']
    arms=dict(authority=['V'],fibers=['F'],payment=['V'],dispatch=['R','KCQ','KAQ','KVFRCAQ'])[name]
    report={}
    for label,path in dict(base=CONTROL,**{k:v.write(k,LAB/'units') for k in arms},**FILES).items():
        if label in FILES:b.actual(path)
        a=load(path)
        rows=json.loads(json.dumps(globals()[name](a)))
        if label=='base':base=rows
        entry=dict(sha256=a.source_digest,**compare.compare(base,rows))
        if label=='base':entry['rows']=base
        report[label]=entry
    assert report['source']==report['distribution']
    assert report['source']['digest']==report[arms[-1]]['digest']
    return report

if __name__=='__main__':
    name=sys.argv[1]
    if name=='dispatch':
        sys.path.insert(0,str(v.HERE.parent/'v27-plan'))
        import dispatch27 as d
    else:
        import study28 as s
    print(json.dumps(run(name),sort_keys=True))
