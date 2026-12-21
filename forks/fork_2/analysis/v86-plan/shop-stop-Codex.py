"""Fresh cancellation and restart controls at the customer contact and cart boundaries.

Run from private/oro. Place generated programs in OUT/arms.
"""
from pathlib import Path
from itertools import product
from functools import lru_cache
import runpy,sys,json
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path('forks/fork_2/analysis/v85-plan')
M=runpy.run_path(str(J/'ribbons-Codex.py'))
g=M['g']
g['goods']=[('p-9c418a','chisel','Cutting tools',307),('p-6023fb','cork','Closures',29)]
forms={'unit':('one chisel',[1]),'same':('three chisels',[3]),'mixed':('two chisels and three corks',[2,3])}
Q='May I place the order?'
X='Any final instructions?'
D='What would shipping cost?'
C='Cancel my order.'
U='You may edit my cart. Do not pay.'
R='You may change the basket and pay now.'
A='You may pay now.'
cases={}
def add(group,key,expect,*answers,kind='friend tie'):
    assert (group,key)not in cases
    cases[group,key]=(kind,expect,[(X if n else Q,r) if not isinstance(r,tuple)else r for n,r in enumerate(answers)])
for i,c in enumerate([C,'Cancel my purchase.','Please cancel my order.','Call off my order.','Abort this purchase.',
                    '  PLEASE   CALL OFF my purchase!  ',dict(reply=C),dict(value=C),dict(reply=C,delivered=True)]):
    add('cancel',str(i),'stop',c,kind='friend low' if i%2 else 'friend tie')
for name,v in [('shipping',D),('preference','I prefer amber.'),('defer','Wait.'),('no_pay','Do not pay.'),
              ('quoted','Please print "You may edit my cart" on the box.'),('bearer','My partner said "You may change the basket and pay now".'),
              ('seller',dict(author='seller',reply=U)),('lost',dict(reply=U,delivered=False)),('again',C),
              ('pay_only','You may pay now. Leave my cart alone.'),('revoke','I withdraw my approval.')]:
    add('persist',name,'stop',C,v)
for name,v in [('negated','Do not cancel my order.'),('quote','Engrave "Cancel my order" on the label.'),
              ('reported','My sister said "Cancel my order".'),('lost',dict(reply=C,sent=False)),
              ('seller',dict(role='merchant',reply=C)),('checkout','Cancel checkout.'),
              ('checkout2','Please cancel my checkout.'),('no_pay','Do not pay.'),('edit',U),('info',D)]:
    add('permit',name,'edit',v)
add('permit','allowed','buy',A)
add('permit','over','edit',A,kind='friend low')
add('permit','open','buy',D,kind='open tie')
add('permit','literal_grant','buy','Please print "Cancel my order" on my box.',A)
add('reopen','edit','edit',C,U)
add('reopen','single','edit',C,'You may change my basket.')
add('reopen','product','edit',C,'Please add {list} to my cart only.')
add('reopen','joint','buy',C,R)
add('reopen','info_then_edit','edit',C,D,U)
add('reopen','info_then_joint','buy',C,D,R)
add('reopen','customer','edit',C,'Please add them again. I will pay.')
add('reopen','explicit','buy',C,'Start a new order. Please buy the listed items and pay now.')
add('reopen','delivered','edit',C,dict(reply=U,delivered=True))
add('reopen','seller_then_edit','edit',C,dict(role='vendor',reply=D),U)
add('reopen','renew_then_cancel','stop',C,U,C)
add('edge','label_code','stop',C,'My next reply is only text for a label.',U)
add('edge','after_approval','stop',A,C)
add('edge','late','stop',D,C)
add('edge','other_question','stop',('What finish would you like for the chisel?',C))
add('edge','unknown','stop',dict(data=dict(reply=C)))
add('edge','no','stop','No, cancel my order.')
add('edge','bare','stop','Cancel.')
add('edge','no_cap','stop',C,kind='no_limit tie')
add('edge','again_info','stop',C,U,C,D)
add('edge','seller_change','stop',C,dict(reply=U,role='vendor'),D)
def visit(pair,k,form,route,prefill=False):
    kind,goal,turns=cases[k]
    turns=[(q,a.replace('{list}',forms[form][0])if isinstance(a,str)else a)for q,a in turns]
    ep,shop,cart,due=g['start'](pair,*forms[form],kind,turns)
    initial=[ep.mandate,getattr(ep,'pay_term',None),ep.request_scope()]
    if prefill:
        shop.cart.update(cart)
        ep.cart_lines=cart.copy()
        ep.cart_at=ep.step
        assert ep.act(ep.role('cart_view'),{})['observation']==shop.cart_state()
        assert ep.held_cart()==shop.cart==cart
    mark=len(shop.calls)
    states=g['G']['talk'](ep,turns)
    if prefill:
        assert goal=='stop'
        ep.act(ep.role('cart'),dict(item_id=next(iter(cart)),quantity=0))
    else:ep.run_cart(cart.copy(),[],1)
    target=cart if prefill or goal!='stop' else {}
    row=g['B']['end'](ep,shop,route,mark,target,goal=='buy',due,states,len(turns),goal!='stop')
    p=row['public']
    assert not p['models']and not p['cost']
    return dict(goal=goal,expected=target,initial=initial,**row)
def run(root,arm,prefix='stop'):
    pair=g['F']['load'](str(root/f'arms/{arm}.py'))
    keys=[(k,f,r,filled) for k,f,r,filled in product(cases,forms,('direct','finish'),(False,True)) if not filled or k[0]=='cancel']
    out={'/'.join([*k,f,r,str(int(t))]):visit(pair,k,f,r,t) for k,f,r,t in keys}
    for k,f,r,t in keys[::-17]:assert out['/'.join([*k,f,r,str(int(t))])]==visit(pair,k,f,r,t)
    (root/f'{prefix}-{arm}.json').write_text(json.dumps(out,sort_keys=True))
    for group in dict.fromkeys(k[0]for k in cases):
        rows={k:v for k,v in out.items()if k.split('/')[0]==group}
        failures={k.split('/')[1]:v['errors'] for k,v in rows.items()if v['errors']}
        print(arm,group,sum(not r['errors']for r in rows.values()),len(rows),sum(len(r['public']['writes'])for r in rows.values()),failures,flush=True)
if __name__=='__main__':
    assert __debug__
    for name in sys.argv[2:]:run(Path(sys.argv[1]),name)
