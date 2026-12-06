"""Conditional source debt is latent before an owned selected-offer loss."""
import copy

import pytest
from test_multi_r11_remediation import target
from test_multi_r4_remediation import h, execute
from test_six_candidate_r14_multi_source_debt import recorded_tf6


def products(f):
    return [f.vprod('h1','BL22B headphones red','h1-r',459,color='red',model='BL22B'),
            f.vprod('h2','BL22B headphones beige','h2-b',459,color='beige',model='BL22B'),
            f.vprod('h3','QX9 headphones red','h3-r',399,color='red',model='QX9')]


@pytest.mark.parametrize('expression',[
    'strictly under 459 PHP','costing less than 459 PHP',
    'priced below 459 PHP','a price under 459 PHP',
])
def test_initial_hard_budget_failure_is_not_a_selected_offer_loss(target,expression):
    f=recorded_tf6();request=f.tf6_contract();request['budget']['strict']=True
    world=f.TF6World(products(f),f.TF6Q.replace('at or below 459 PHP',expression),max_steps=30)
    execute(target,world,request,relate=f.tf6_relate)
    assert world.purchases==[{'product_id':'h3','sku':'h3-r'}]
    assert not any(call['name']=='add_to_cart' and call['args'].get('sku')=='h1-r' for call in world.calls)
    assert world.stockout_on_add is None


def test_selected_price_change_does_not_certify_stock_loss(target):
    f=recorded_tf6();world=f.TF6World(products(f),f.TF6Q,max_steps=30)
    changed=[]
    def hook(w,name,args):
        if name=='add_to_cart' and args.get('sku')=='h1-r' and not changed:
            changed.append(True)
            w.products[0]['variants'][0]['price']=600
        return f.TF6World.hook(w,name,args)
    world.on_call=hook
    execute(target,world,f.tf6_contract(),relate=f.tf6_relate)
    assert changed and world.products[0]['variants'][0]['in_stock'] is True
    assert world.purchases and world.purchases[0]['sku'] in ('h2-b','h3-r')


@pytest.mark.parametrize('mode',['no_selection','stale_request','old_read','price_only','unknown_stock','fresh_loss'])
def test_native_loss_certificate_keeps_identity_freshness_and_unknown_separate(target,mode):
    f=recorded_tf6();module=h.load(target);is_m1=target.name in ('alternate.py','agent_v1.py')
    request=f.tf6_contract();state=(module.FrontierLedger if is_m1 else module.CandidateTable)(f.TF6Q,f.tf6_tools(),request)
    detail=state.action('detail');observation=products(f)[0]
    observation['variants'][0]['in_stock']='unknown' if mode=='unknown_stock' else mode in ('price_only',)
    if mode=='price_only':observation['variants'][0]['price']=600
    state.ingest(detail,observation,step=2)
    version=state.epoch if is_m1 else state.request_revision
    selected={'key':['h1','h1-r'],'quantity':1,'step':2 if mode=='old_read' else 1,
              'epoch' if is_m1 else 'request_revision':version-1 if mode=='stale_request' else version}
    if mode!='no_selection':
        if is_m1:state.committed_offers={'1':selected}
        else:state.selected_offer_events={'1':selected}
    guard=(state.source_branch_guards if is_m1 else state.source_order_guards)['1']
    active=(state.source_order_loss if is_m1 else state.retained_order_loss)('1')
    assert active is (mode in ('unknown_stock','fresh_loss'))
    assert bool(guard.get('loss')) is (mode=='fresh_loss')
    if mode=='fresh_loss':
        assert guard['loss']['key']==['h1','h1-r'] and guard['loss']['quantity']==1
        assert guard['loss']['observed_source']=='2'
