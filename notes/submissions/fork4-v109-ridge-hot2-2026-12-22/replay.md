# Offline checkout comparison

Run the following block with Python 3 from the repository root containing `forks/`. It verifies each local archive or disposable trial before substituting the transport. It builds one synthetic request, fixes the roles and model answers, calls the write, view and buy boundaries and invokes finish if review remains open. Tool names and response shapes follow the public traces. The schema, values, steps, starting state and answers are synthetic. No network or provider is needed. Compare the 56 JSON lines as parsed objects in order with [probe.json](probe.json).

```python
from pathlib import Path
import types,json,hashlib,copy,re,sys
F=Path('forks/fork_4')
def sha(b):return hashlib.sha256(b).hexdigest()
def load(n):
    if n=='JNLP':
        study=F/'analysis/v110-plan'
        code=(study/'replay.md').read_bytes()
        manifest=json.loads((study/'out/verified.json').read_text())
        assert sha(code)==manifest['recipe']
        common=code.decode().split('### common\n\n'+'\x60'*3+'python\n')[1].split('\n'+'\x60'*3)[0]
        scope=dict(current=(F/'agent_v109.py').read_bytes(), digest=sha)
        exec(common[common.index('def variant(arm):'):],scope)
        b=scope['variant'](scope['chosen'])
        assert sha(b)==manifest['selected_hash']
    else:
        f=F/('agent_v'+str(n)+'.py');b=f.read_bytes()
        assert sha(b)==json.loads(f.with_suffix('.json').read_text())['artifact']['sha256']
    m=types.ModuleType('offline')
    b=b.replace(b'from src.agent.proxy_client import ProxyClient',b'ProxyClient=lambda **kwargs:object()')
    exec(compile(b,'offline','exec'),m.__dict__)
    m._PACE.wait=lambda:None
    m._EnvLane.keep_gap=lambda self:None
    return m
def probe(m,n,mode):
    from types import SimpleNamespace
    alias=mode not in ('standard','standard_pending','standard_changed','standard_recovery','standard_alias_view')
    def tool(name,props):
        return dict(type='function',function=dict(name=name,parameters=dict(type='object',properties=props,required=list(props))))
    do,view,buy,end='put_quantity','trolley_contents','submit_purchase','decline'
    arg=dict(article='item-1',count_needed=1,verb_type='plus')if alias else dict(sku='item-1',qty=1)
    props=dict(article=dict(type='string'),count_needed=dict(type='integer'),verb_type=dict(type='string',enum=['plus','discard']))if alias else dict(sku=dict(type='string'),qty=dict(type='integer'))
    tools=[tool(do,props),tool(view,{}),tool(buy,{}),tool(end,{})]
    h=m.Heron(dict(environment=dict(policy_view=dict(query='Buy one shirt.',tools=tools,max_steps=38),binding={})))
    h.roles=dict(cart=do,cart_view=view,buy=buy,refuse=end)
    brief=dict(items=[dict(name='shirt',quantity=1,musts=[])],roles=h.roles.copy())
    h.ask_brief=lambda:copy.deepcopy(brief)
    h.ask=lambda *a,**kw:{}
    h.issue=lambda *a,**kw:None
    h.read_request()
    h.price_key='price';h.id_key='id'if alias else 'sku';h.stock_key='stock_ok'if alias else 'stock'
    h.rows['item-1']=dict(id='item-1',name='shirt',price=95,stock_ok=True)if alias else dict(sku='item-1',title='shirt',price=95,stock=4,currency='USD')
    h.seen_order=['item-1'];h.money='USD'
    ack=dict(id='item-1',qty=1)
    if mode=='ok':ack.update(ok=True)
    if mode=='standard':ack=dict(ok=True,cart=[dict(sku='item-1',qty=1)],currency='USD',total=95)
    snap=dict(grand_total_cost=95,lines_lines=[dict(id='item-1',name='shirt',price=95,qty=1)])
    if (not alias and mode!='standard_alias_view') or mode=='normalized_view':snap=dict(ok=True,cart=[dict(sku='item-1',qty=1)],currency='USD',total=95)
    if mode=='standard_pending':snap.update(pending=True)
    if mode=='standard_changed':snap['cart'][0]['qty']=2
    tx=[]
    def record(url,payload):
        x=payload['action'];tx.append(x['name'])
        r={do:ack,view:snap,buy:dict(ok=True),end:dict(fine=True)}[x['name']]
        return SimpleNamespace(data=dict(step=payload['step'],observation=copy.deepcopy(r),replayed=False,finished=x['name']in (buy,end)))
    m._env=SimpleNamespace(post_verbose=record)
    def state():
        return dict(lines=dict(h.cart_lines),pending=getattr(h,'edit_pending',None),review=getattr(h,'cart_review',None)is not None,unclear=h.unclear,total=h.payable)
    projection=h.edit_plan(do,arg)if hasattr(h,'edit_plan')else None
    h.act(do,arg);s1=state()
    h.act(view,{});s2=state()
    h.act(buy,{});why=h.block_reason
    if getattr(h,'cart_review',None)is not None:h.finish()
    return dict(version=n,case=mode,projection=projection,after_edit=s1,after_view=s2,wires=tx,block=why)
for n in [83,102,103,104,105,109,'JNLP']:
    m=load(n)
    for mode in ('observed','ok','normalized_view','standard','standard_pending','standard_changed','standard_recovery','standard_alias_view'):
        r=probe(m,n,mode)
        print(json.dumps(r,separators=(',',':')),flush=True)
```
