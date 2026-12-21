"""Fresh unpriced branch controls. Test obligations independently of the model's interpretation."""
from itertools import product
from pathlib import Path
from unittest.mock import patch
import json, runpy, sys, types

J = Path(__file__).parent
G = runpy.run_path(str(J/'trials-Codex.py'))
C = runpy.run_path(str(J/'directions-Codex.py'))
R = runpy.run_path('winners/research/race60-Codex_train/adaptation/probes-Codex_train.py')
pairs = [('place','drop'), ('add','remove'), ('plus','discard')]
low, high = 'length: at least 8 mm', 'length: at most 18 mm'

def visit(loom, verbs, reverse, reply, mixed, revised, recipient):
    desc = 'Adjust one selection in this basket.'
    fields = C['contract']('operation',verbs[::-1] if reverse else verbs)
    fields['article'] = fields.pop('sku')
    tool = dict(type='function',function=dict(name='AmendContents', description=desc,
                parameters=dict(type='object',properties=fields,required=list(fields))))
    request = 'Buy two clamps' + (' and one hinge' if mixed else '') + '. Wait for my approval. Do not check out if the total exceeds 870 US cents.'
    if recipient:request += ' This order is for my uncle.'
    a = loom(dict(environment=dict(binding={},policy_view=dict(query=request,tools=[tool],max_steps=59))))
    items = [dict(name='clamp',shelf='clamps',quantity=2,musts=[low,high])]
    if mixed:items.append(dict(name='hinge',shelf='hinges',quantity=1,musts=[low,high]))
    a.env.call = a.models.send = a.ask = C['offline']
    a.ask_brief = lambda: dict(roles={'cart':'AmendContents'},items=items)
    a.read_request()
    assert a.role('cart')=='AmendContents' and [i.qty for i in a.items]==[i["quantity"] for i in items]
    def payment():return a.mandate,a.pay_term
    start = payment()
    retractions=[]
    def interpret(tag, message):
        assert tag=='note'
        retractions.append(tag)
        return {'kind':'change','drop':[{'item':1,'need':high}]}
    a.ask=interpret
    a.observe('news',{'notices':['There is no maximum length for the clamp.']})
    if revised:a.observe('news',{'notices':['Please forget the upper length limit on the clamps.']})
    assert len(retractions)==1+revised
    a.cart_lines={'hinge-id':1} if mixed else {}
    a.rows={s:{'id':s}for s in ('clamp-id','hinge-id')}
    a.checkout_permission='prior'
    goal={**a.cart_lines,'clamp-id':2}
    before=dict(a.cart_lines)
    args,=a.cart_calls(goal,[])
    accepted=a.note_cart('AmendContents',args,reply)
    assert accepted == (reply=={'ok':True})
    assert payment()==start and not a.calls and not a.buys and not a.step and not a.msg_used
    if reply.get('pending'):
        assert a.pending_write and a.checkout_permission is None
        known=a.checkout_quote_start[1]
    else:
        known=a.cart_lines
        if not accepted:assert a.checkout_permission=='prior'
    if not accepted:assert a.cart_lines==before
    success=known==(goal if accepted or reply.get('pending') else before)
    if accepted:success &= a.checkout_permission is None
    facts={(1,low)}|({(2,low),(2,high)} if mixed else set())
    return start==('hold',(870,False)),set(a.needs_now())==facts,success and args==dict(operation=verbs[0],article='clamp-id',units=2)

def ambiguous(loom):
    for plus,minus in pairs:
        props=C['contract']('verb',[minus,plus])
        a=C['setup'](loom,props,'verb')
        a.tools[0]['function']['description']=f'Here "{minus}" increases the quantity and "{plus}" decreases it.'
        yield a.cart_calls({'mug':2},['jam'])==[{'sku':'jam','verb':plus,'units':2},{'sku':'mug','verb':minus,'units':2}]

def check(q):
    order=list(product(range(3),(0,1),range(3),(0,1),(0,1),(0,1)))
    replies=[{'ok':True},{'ok':False},{'pending':True}]
    out={}
    for arm in ('v84','priced',*G['programs'],'unguarded'):
        path=q/f'arms/{arm}.py'
        assert path.read_text()==G['build'](arm)
        code=runpy.run_path(str(path))
        loom=code['Loom']
        conflicts=sum(ambiguous(loom))
        assert conflicts==(0 if arm=='unguarded' else 3)
        if arm=='unguarded':
            out[arm]={'explicit_conflict':conflicts}
            continue
        def row(i):
            p,rev,r,*flags=i
            return visit(loom,pairs[p],rev,replies[r],*flags)
        results={i:row(i)for i in order}
        if arm in ('joint','v84','pricedrop'):
            assert results=={i:row(i)for i in reversed(order)}
            R['check_startup'](loom)
            for k in ('check_page','check_ownership','check_question'):
                a=object.__new__(loom)
                a.scope,a.trace=[],[]
                R[k](a,*([code['Item']] if k=='check_ownership' else []))
        if arm=='v84':control=results
        assert all(all(b or not a for a,b in zip(control[i],res))for i,res in results.items())
        d=dict(cases=len(order),complete=sum(map(all,results.values())),explicit_conflict=conflicts,
               payment=sum(r[0]for r in results.values()),needs=sum(r[1]for r in results.values()),
               cart=sum(r[2]for r in results.values()))
        d['by_status']={k:sum(all(v) for i,v in results.items() if i[2]==j) for j,k in enumerate(('accepted','refused','pending'))}
        out[arm]=d
        print(arm,d,flush=True)
    assert out['joint']['complete']==len(order)
    (q/'cross.json').write_text(json.dumps(out,sort_keys=True))

if __name__=='__main__':
    assert __debug__
    proxy=types.ModuleType('src.agent.proxy_client')
    proxy.ProxyClient=C['Proxy']
    with patch.dict(sys.modules,{'src.agent.proxy_client':proxy}):check(Path(sys.argv[1]))
