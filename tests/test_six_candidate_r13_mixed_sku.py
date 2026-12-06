"""Fresh search SKU under an already observed parent remains a live rival."""
from __future__ import annotations
import copy,json
import pytest
from test_mixed_r3_remediation import run_recorded_tf6
from test_mixed_r11_remediation import load
from r3_tf6_world import RecordedTF6World

@pytest.mark.parametrize('refresh',[False,True])
def test_fresh_search_sibling_sku_is_not_discharged_by_older_parent_detail(refresh,monkeypatch):
    class World(RecordedTF6World):
        def handle(self,name,args):
            value=super().handle(name,args)
            if name in {'search','filter'}:value={'action':name,'results':value['results']}
            if name=='add_to_cart' and args.get('sku')=='h1-r' and not any(v['sku']=='h1-r2' for v in self.products[0]['variants']):
                self.products[0]['variants'].append({'sku':'h1-r2','price':459,'currency':'PHP','in_stock':True,'options':'red'})
            return value
    world=World('stockout');module=load('agent.py');states=[];original_state=module.LivePlan
    class Capture(original_state):
        def __init__(self,*args,**kw):super().__init__(*args,**kw);states.append(self)
    monkeypatch.setattr(module,'LivePlan',Capture)
    class Binding:
        def setattr(self,obj,name,value):
            if obj is not module or name!='ProxyClient':return monkeypatch.setattr(obj,name,value)
            def factory(**kw):
                proxy=value(**kw);post=proxy.post_verbose
                def interpret(path,json_data=None):
                    if path=='/environment/call':return post(path,json_data)
                    # Deliberately imperfect inference ignores the new SKU;
                    # the real delivered search/stock/cart data is never hidden.
                    variants=world.products[0]['variants'];world.products[0]['variants']=[v for v in variants if v['sku']!='h1-r2']
                    try:result=post(path,json_data)
                    finally:world.products[0]['variants']=variants
                    mutation=max((i for i,c in enumerate(world.calls) if c['name']=='add_to_cart' and c['args'].get('sku')=='h1-r'),default=-1)
                    searches=[i for i,c in enumerate(world.calls) if c['name']=='search' and i>mutation]
                    action=None
                    if mutation>=0 and not searches:action=('search',{'query':'BL22B headphones'})
                    elif mutation>=0 and refresh and not any(c['name']=='view' and c['args'].get('product_id')=='h1' for c in world.calls[searches[-1]+1:]):action=('view',{'product_id':'h1'})
                    message=result.data['choices'][0]['message']
                    if json_data.get('tools'):
                        if action:message['tool_calls'][0]['function'].update(name=action[0],arguments=json.dumps(action[1]))
                    else:
                        patch=json.loads(message['content'])
                        patch['requirements'][0].update(field='model',op='eq')
                        patch['fallbacks'][0]['trigger']={'kind':'selected_offer_loss','source_id':'query','quote':'If that exact color/model disappears','from_tier':0,'to_tier':1}
                        if action:patch['evidence_questions']=[];patch['work']=[{'tool_name':action[0],'args':action[1],'required':True}]
                        message['content']=json.dumps(patch)
                    return result
                proxy.post_verbose=interpret;return proxy
            monkeypatch.setattr(obj,name,factory)
    run_recorded_tf6(module,Binding(),world)
    assert any(c['name']=='search' for c in world.calls[8:]),world.calls
    assert world.variant('h1','h1-r2')[1]['in_stock'] is True
    assert not world.orders,world.orders
    state=states[-1]
    assert ('h1','h1-r2') in state.visible_offer_keys
    assert (('h1','h1-r2') in state.engine.candidates) is refresh
