"""Paired branch probes for the thirteen agent keys absent from the previous execution sample."""
from pathlib import Path
from types import SimpleNamespace
import sys,json,runpy
J=Path(__file__).resolve().parent
N=runpy.run_path(str(J/'nursery-Codex.py'))
T=N['T']
keys=json.loads((N['V']/'trace-Codex.json').read_bytes())['coverage']['base93']['unseen']
def inspect(source):
    mod,client=N['H']['FIX']['load'](str(source))
    c=next(v for v in N['cases']().values()if v['script']=='joint'and v['shape']=='one'and v['ending']=='split')
    shop=N['Nursery'](c)
    def create(text='Order one seed scoop.',steps=None):
        ep=mod.Loom(dict(environment=dict(policy_view=dict(query=text,tools=shop.tools,max_steps=32),binding={})))
        ep.ask_brief=lambda:dict(items=[dict(name='seed scoop',quantity=1,shelf='Propagation',musts=[])],
            roles=shop.names,budget=1500,budget_unit='US cents',messages=1,process=steps or [],pick='any',fits=[],buy_args=shop.yes,refuse_args=shop.no)
        ep.ask=lambda *a,**kw:None
        ep.read_request()
        ep.price_key='price'
        ep.stock_key='in_stock'
        ep.absorb(shop.catalog[N['E']])
        ep.no_credit=True
        return ep
    out={}
    def capture(ep,*fields):
        assert not any(t['kind']in ('crash','soft_crash')for t in ep.trace),ep.trace[-2:]
        assert not ep.step and not ep.cost and not ep.model_rows
        for key in fields:
            v=vars(ep)[key]
            out[key]=len(v)if isinstance(v,(dict,set))else bool(v)if key in ('renew_at','final_notice','bill_grant','loop_sent')else v
    def say(ep,msg,text='May I place the order?'):
        ep.note_reply(dict(observation=dict(reply=msg)if isinstance(msg,str)else msg),[],1,text)
    ep=create()
    ep.chat=[dict(role='tool',content='dispatch')]
    ep.status=lambda:'inspection'
    ep.limits.status_kept=True
    ep.context()
    ep.context()
    assert ep.chat[0]['content']=='dispatch\ninspection'
    ep.note_usage({},mod.LIGHT,SimpleNamespace(kind='loop'),{'in':4},ep.chat)
    assert ep.prefix_kept(ep.chat)and not ep.prefix_kept([dict(role='tool',content='new')])
    capture(ep,'loop_sent','status_start')
    ep=create()
    ep.hear=lambda *a:{'free':[dict(property='finish')]}
    ep.take_heard=lambda *a:None
    ep.settle=lambda *a:None
    ep.reply_failed=False
    ep.finish_ask(1,['finish'],False,[(1,'finish','any')],[])
    capture(ep,'list_free')
    ep=create()
    ep.bound_key(N['E'],'color','blue')
    ep.ruled_out=lambda *a:'earlier warning'
    ep.line_proven=lambda *a:True
    ep.buyable=lambda *a:True
    ep.sold_out=lambda *a:False
    ep.item_number=lambda *a:1
    assert not ep.ruled_lines([N['E']])and not ep.ruled_lines([N['E']])
    assert sum(t['kind']=='ruling_overruled'for t in ep.trace)==1
    capture(ep,'bindings','overruled_lines')
    ep=create('Order one seed scoop. If my reply fails, do not edit my cart or pay.')
    say(ep,dict(delivered=False,reply='I approve.'))
    assert ep.reply_failed and ep.mandate=='stop'
    capture(ep,'failed_scope')
    ep=create()
    ep.mandate='hold'
    ep.pay_term=(900,False)
    question='What color would you like for the seed scoop?'
    say(ep,'I prefer blue.',question)
    assert ep.pay_term==(900,False)
    capture(ep,'trait_at')
    ep=create()
    ep.mandate='hold'
    say(ep,'I prefer blue. Cancel my order.',question)
    assert ep.mandate=='stop'
    capture(ep,'cancel_pair')
    ep=create()
    ep.mandate='stop'
    ep.basket_clause=True
    ep.choice_due=lambda:True
    say(ep,'I prefer blue. Please edit my cart and pay now.',question)
    capture(ep,'basket_choice')
    ep=create()
    ep.mandate='stop'
    ep.order_events={('checkout',1):'recorded'}
    ep.joint_at=0
    say(ep,'Cancel my order.')
    capture(ep,'renew_at')
    approval=[dict(step='Ask me to approve the order.',when='order',messages=1)]
    ep=create('Order one seed scoop. Wait for my approval. Prepare my cart. Do not check out if the total exceeds 900 US cents.',approval)
    capture(ep,'scheduled_cap')
    ep=create()
    ep.cart_lines={N['E']:1}
    ep.cart_total=lambda:(396,'US CENTS')
    ep.mandate=''
    say(ep,'Yes.','The order total is 396 US cents. May I place the order?')
    assert ep.bill_grant[:3]==(ep.step,ep.msg_used,ep.cart_at)
    capture(ep,'bill_grant')
    ep=create(steps=[dict(step='Tell me the total before paying.',when='order',messages=1)])
    ep.cart_total=lambda:(396,'US CENTS')
    ep.mandate=''
    def answer(batch,floor):
        sent=[]
        ep.note_reply(dict(observation=dict(reply='Do not pay.')),sent,1,batch[0][2])
        return sent
    ep.send=answer
    assert ep.tell_total(ep.process),ep.trace[-3:]
    assert ep.final_notice==(ep.total_told,ep.step)
    capture(ep,'final_notice')
    assert sorted(out)==sorted(keys)
    for verb in ('pay','check out'):
        ep=create('Order one seed scoop. Wait for my approval. Prepare my cart. Do not '+verb+' if the total exceeds 900 US cents.',approval)
        out[verb]=dict(scope=ep.request_scope(),hold=ep.mandate,scheduled=getattr(ep,'scheduled_cap',None),amount=ep.pay_term)
    return json.loads(json.dumps(out))
if __name__=='__main__':
    source,dest=map(Path,sys.argv[1:])
    assert source.read_text()==T['build']('linked94')
    got=inspect(source)
    assert got==inspect(T['F']/'agent_v93.py')
    if dest.parent.resolve()==J:assert json.loads(dest.read_bytes())==got
    else:dest.write_text(json.dumps(got,sort_keys=True,indent=1)+'\n')
    print(got)
