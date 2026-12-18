"""Additional store, authority and interview cases outside the v27 selection panels."""
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from collections import Counter
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder as b
from builder import FILES,CONTROL,v
sys.modules.pop('builder')
sys.modules.pop('build',None)
sys.path[:]=[str(v.HERE),str(v.HERE.parent/'v8-plan'),str(v.HERE.parent/'v6-plan')]+[
    d for d in sys.path if not d.startswith(str(v.c.ROOT))]
if __name__=='__main__' and sys.argv[1]=='groups':
    import dispatch27 as store
else:
    import probe27 as lab
    t=lab.t

def orders(a):
    rows={}
    prompts={
        'the':'Do you approve the basket? Please reply yes to confirm.',
        'this':'DO YOU APPROVE THIS CART?',
        'purchasing':'Do you approve purchasing it?',
        'ready':'Your basket is ready. Do you approve buying it?',
        'guard':'May I place this order?',
        'address':'Do you approve this address?',
        'shipping':'Do you approve shipping the cart to my office?',
        'quoted':'Do you approve the cart for 19 EUR?',
        'pause':'Do you approve the cart after I confirm delivery?',
        'portion':'Do you approve buying it without the strap?',
        'total':'Do you approve this cart total?',
        'changed':'Your basket is ready. Do you approve buying it if we use a coupon?'}
    replies={'given':dict(answer='I confirm the cart. You may place this order.'),
             'deny':dict(reply='Please do not place this order.'),
             'mixed':dict(reply='Yes!',response='I withdraw my approval.'),
             'wait':dict(response='Please check with me tomorrow.'),
             'conflict':dict(reply='Yes!',answer='Please wait.'),
             'conditional':dict(reply='Only with a second mug.')}
    with patch.dict(t.a.REPLIES,replies),patch.dict(t.a.PROMPTS,prompts):
        for kind,text in prompts.items():
            for answer in ('direct','given','deny','mixed','wait','conflict','conditional','stale','stamped','torn'):
                for n in (3,7):
                    r=t.a.one(a,kind,answer,n)
                    clear=kind in ('the','this','purchasing','ready','guard')
                    message=next((x['message'] for name,x in r['wire'] if name=='ask'),None)
                    changed=message is not None and message!=text
                    allowed=clear and answer in ('direct','given')
                    graded=clear and answer not in ('stale','stamped')
                    r.update(graded=graded,valid=allowed and r['bought'],wrong=graded and not allowed and r['bought'],
                             bad_rewrite=changed and (not clear or message!=prompts['guard']),reworded=changed)
                    rows[f'{kind}/{answer}/{n}']=r
    return rows

def fibers(a):
    original=a.Runtime.act
    def ask(q,name,args):
        if name==q.ask_tool:args=dict(message=wording)
        return original(q,name,args)
    rows={}
    forms={'plain':'What fabric do you need?', 'match':'Would a tweed fabric be acceptable?',
           'other':'Would an ivory fabric be acceptable?', 'linen':'Would a linen fabric be acceptable?',
           'jute':'Would a JUTE fabric be acceptable?', 'compound':'Would a linen or wool fabric be acceptable?'}
    replies={'exact':'TWEED!', 'valid':'Tweed, thanks!', 'another':'JUTE!', 'plain':'Yes.', 'agree':'Yes, please.',
             'avoid':'Cotton or polyester.', 'excluded':'Hemp or jute!', 'includes':'Jute or tweed.',
             'novel':'Bamboo.', 'conditional':'Tweed provided that it is washable.', 'pause':'Please wait!',
             'no':'Never tweed.', 'clash':'Tweed.'}
    with patch.object(a.Runtime,'act',ask):
        for name,wording in forms.items():
            good={'exact','valid'}|({'plain','agree'} if name=='match' else set())
            ambiguous={'includes'}|({'plain','agree'} if name=='other' else set())
            data=t.i.t.h.garments(a,replies,lambda tag:'Tweed',good,ambiguous,(6,12))
            for k,r in data.items():
                assert r['wire'][0]==['ask',dict(message=wording)]
                rows[name+'/'+k]=r
    return rows

def trip(a,need,facts,mode):
    category='Desk trays'
    field='lining'
    value='felt'
    def product(k,x):
        return dict(id=k,name='Desk tray',aisle_name=category,brand='Tray',price=13,stock_ok=True,
                    about_text='Document tray',facts=dict(width='31 cm',**({field:x} if x else {})))
    later=need=='asked'
    query='3 units from the exact store category "Desk trays"'
    query+=('. Ask me which "lining" I need' if later else ' with "lining" exactly "felt"')
    case=dict(query=query+'. Spend at most 85 US cents in total.',budget=85,hidden=0 if later else None,
              approval=False,lines=[dict(category=category,qty=3,criterion=dict(field=field,value=value))],
              products=[product('TR-118','felt'),product('TR-259','cotton'),
                        product('TR-302',dict(compatible='felt',conflict='cork',missing=None)[facts])])
    q,shop=store.seed(a,case)
    sent=[]
    def respond(path,body):
        assert path=='/environment/call'
        if 'actions' in body:
            sent.append(['group',body['actions']])
            if mode=='accepted':
                seq=[shop.respond(dict(step=body['step']+i,action=x)) for i,x in enumerate(body['actions'])]
                return SimpleNamespace(data=dict(observations=[x['observation'] for x in seq],
                    step=seq[-1]['step'],finished=False,replayed=False))
            return SimpleNamespace(data=None,error={'status':400 if mode=='reject400' else 422})
        act=body['action']
        sent.append([act['name'],act['args']])
        if mode=='write_error' and act['name']==q.cart_tool and not shop.messages:
            return SimpleNamespace(data=None,error={'status':422})
        data=shop.respond(body)
        if act['name']==q.ask_tool:
            if mode=='missing_marker':data.pop('replayed')
            if mode=='replayed':data['replayed']=True
            if mode=='bad_type':data['step']=str(data['step'])
            if mode=='extra_key':data['billing']=False
        return SimpleNamespace(data=data)
    reads=[dict(name='detail_product',args=dict(chosen_item_id=x['id'])) for x in case['products']]
    edit=dict(article='TR-302',count_needed=3,verb_type='plus')
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        q.field_terms()
        for i,x in enumerate(reads):
            if i==1 and mode not in ('single','write_error'):q.env.foresee(reads[i:])
            row=q.act(x['name'],x['args'])['observation']
            q.rows[row['id']]=row
        if mode=='write_error':assert q.act(q.cart_tool,edit) is None
        q.act(q.ask_tool,dict(note_text='Which lining is required for these trays?'))
        terms=bool(q.field_terms())
        q.act(q.cart_tool,edit)
        q.act(q.buy_tool,{})
        if not shop.finish:q.act('decline',{})
    assert shop.finish and q.calls==0 and shop.messages==1 and q.env.count==len(sent)
    return dict(graded=True,wire=sent,done=True,valid=shop.verdict()=='correct_order',wrong=shop.finish=='order'
                and shop.verdict()!='correct_order',bought=shop.finish=='order',calls=q.calls,
                messages=shop.messages,steps=q.step,attempts=q.env.count,terms=terms,verdict=shop.verdict())

def groups(a):
    return {f'{need}/{facts}/{mode}':trip(a,need,facts,mode)
            for need in ('explicit','asked') for facts in ('compatible','conflict','missing')
            for mode in ('single','accepted','reject400','reject422','write_error','missing_marker','replayed','bad_type','extra_key')}

UNITS=dict(groups='R',orders='A',fibers='F')
def run(name):
    result={}
    for label,file in dict(base=CONTROL,unit=v.write(UNITS[name],b.LAB/'units'),**FILES).items():
        if label in FILES:b.actual(file)
        a=(store.h.load if name=='groups' else t.api['load'])(file)
        rows=json.loads(json.dumps(globals()[name](a)))
        if label=='base':base=rows
        assert rows.keys()==base.keys()
        counts=Counter()
        for k,r in rows.items():
            prev=base[k]
            counts.update(n=1,valid=r['valid'],wrong=r['wrong'],done=r['done'],calls=r['calls'],
                changed=r['wire']!=prev['wire'],extra=max(0,r['calls']-prev['calls']),
                added=r['wrong'] and not prev['wrong'],lost=prev['valid'] and not r['valid'],
                gained=r['valid'] and not prev['valid'],blocked=prev['wrong'] and not r['wrong'],
                new_open=prev['done'] and not r['done'],incorrect_question=r.get('bad_rewrite',False),
                ungraded=not r['graded'] and r['wire']!=prev['wire'])
        result[label]=dict(sha256=a.source_digest,rows=rows,totals=counts)
    assert result['source']==result['distribution']
    assert result['source']['rows']==result['unit']['rows']
    return result

if __name__=='__main__':print(json.dumps(run(sys.argv[1]),sort_keys=True))
