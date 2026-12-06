"""R13 supplementary real delivery/variant controls, ordinary test-world tools."""
from __future__ import annotations
import copy
import pytest
from test_mixed_r11_remediation import load
from test_mixed_r3_remediation import run_recorded_tf6
from r3_tf6_world import RecordedTF6World

@pytest.mark.parametrize('case',['foreign','parent','unknown','conflict'])
def test_actual_x0_variant_event_delivery_does_not_invent_selected_loss(case,monkeypatch):
    seen=[]
    class World(RecordedTF6World):
        def handle(self,name,args):
            value=super().handle(name,args)
            if name=='add_to_cart' and args.get('sku')=='h1-r':
                event={'kind':'stockout','in_stock_after':False}
                if case=='foreign':event['target']={'product_id':'h3','sku':'h3-r'};self.variant('h3','h3-r')[1]['in_stock']=False
                if case=='parent':event['target']={'product_id':'h1'}
                if case=='unknown':event['target']={'sku':'h3-r'}
                if case=='conflict':event.update(target={'product_id':'h3','sku':'h3-r'},product_id='h1',sku='h1-r')
                value['market_event']=event;seen.append(copy.deepcopy(event))
            return value
    module=load('agent.py');states=[];original=module.LivePlan
    class Capture(original):
        def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);states.append(self)
    monkeypatch.setattr(module,'LivePlan',Capture)
    world=World('normal');run_recorded_tf6(module,monkeypatch,world)
    assert seen and any(c['name']=='add_to_cart' and c['args'].get('sku')=='h1-r' for c in world.calls),world.calls
    state=states[-1]
    assert ('h1','h1-r') not in state.stockout_evidence
    assert state.engine._field(('h1','h1-r'),'@stock')[0] is not False
    if case=='foreign':assert world.orders and world.orders[0]['sku']=='h1-r'


def test_repeated_event_invalidates_again_without_new_exact_loss_witness():
    module=load('agent.py');state=module.LivePlan('Buy one item.',[],'mixed_adaptive')
    state.engine.upsert_candidate('p',{},sku='v',in_stock=True)
    event={'kind':'stockout','target':{'product_id':'p','sku':'v'},'in_stock_after':False}
    role={'role':'cart_add','id_path':['id'],'sku_path':['sku']}
    state.record_business_error({'market_event':event},'Add',{'id':'p','sku':'v'},role,2)
    state.engine.upsert_candidate('p',{},sku='v',replace=False,in_stock=True)
    state.record_business_error({'market_event':event},'Add',{'id':'p','sku':'v'},role,5)
    assert state.stockout_evidence[('p','v')]==2
    assert state.offer_floors['p','v','in_stock']==5
    # The repeated event must invalidate cached stock, without inventing False.
    assert state.engine._field(('p','v'),'@stock')[0] is module._ABSENT
