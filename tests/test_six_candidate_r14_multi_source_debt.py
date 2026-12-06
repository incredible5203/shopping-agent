"""Late R14 actual-source omissions; native entrypoints, no archived execution."""
import copy
import importlib.util
from pathlib import Path

import pytest
from test_multi_r11_remediation import target
from test_multi_r4_remediation import h, execute


@pytest.mark.parametrize('mode',['omitted','unit','payable','wrong_field','wrong_direction','wrong_quote','wrong_rank'])
@pytest.mark.parametrize('exhaustive',[False,True])
def test_cheapest_source_is_not_first_fit_when_extraction_omits_it(target,mode,exhaustive):
    query='Buy the cheapest widget within 100 credits.'
    objective=None
    if mode!='omitted':
        objective={'mode':'lexicographic','scope':'item','criteria':[{
            'field':'weight' if mode=='wrong_field' else '@payable_total' if mode=='payable' else '@price',
            'direction':'max' if mode=='wrong_direction' else 'min'}],
            'quote':'100 credits' if mode=='wrong_quote' else 'cheapest'}
        if mode=='wrong_rank':objective['criteria'][0]['order']=[40,30]
    request=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'},
                       objective=objective,exhaustive=exhaustive)
    world=h.World([h.product('a','Widget A',40,weight=1,category='widget'),
                   h.product('b','Widget B',30,weight=5,category='widget')],query,exhaustive=exhaustive)
    execute(target,world,request)
    allowed=mode in ('unit','payable') and exhaustive
    assert bool(world.purchases) is allowed
    if allowed:assert world.purchases==[{'product_id':'b','quantity':1}]


def recorded_tf6():
    # The inspected probe's __main__ loop is not executed. Its fixture uses
    # scripted local tools/model replies; no winner or live service is loaded.
    source=Path(__file__).resolve().parents[1]/'notes/review-evidence/wesley-probes/round10-06c1461/multi/q12_end_to_end.py'
    spec=importlib.util.spec_from_file_location('r14_retained_tf6_fixture',source)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize('compiled_fallback',[False,True])
@pytest.mark.parametrize('stockout',[False,True])
@pytest.mark.parametrize('exhaustive',[False,True])
def test_omitted_same_model_before_model_change_keeps_actual_branch_order(target,compiled_fallback,stockout,exhaustive):
    f=recorded_tf6()
    products=[f.vprod('h1','BL22B headphones red','h1-r',459,color='red',model='BL22B'),
              f.vprod('h2','BL22B headphones beige','h2-b',459,color='beige',model='BL22B'),
              f.vprod('h3','QX9 headphones red','h3-r',399,color='red',model='QX9')]
    world=f.TF6World(copy.deepcopy(products),f.TF6Q,stockout_on_add='h1-r' if stockout else None,
                     shopper=lambda text,w:'No preference.',max_steps=30)
    request=f.tf6_contract()
    if compiled_fallback:
        request['fallbacks']=[{'item':'1','quote':f.TF6Q.split('. ',1)[1],
                              'tiers':[{'conditions':['red','model']},{'conditions':['model']},{'conditions':[]}]}]
    if exhaustive:
        desc='Return all products in the entire catalog.'
        world.tools[0]['function']['description']=desc
        action=request['actions'][0];action['args']={'query':''}
        action['scope']={'description_quote':desc,'total':['total'],'has_more':['has_more']}
        def full_call(w,name,args):
            if name=='search':
                rows=[{'product_id':p['product_id'],'sku':v['sku'],'title':p['title'],'price':v['price'],
                       'currency':'PHP','in_stock':v['in_stock']} for p in w.products for v in p['variants']]
                return {'results':rows,'total':len(rows),'has_more':False}
            return f.TF6World.hook(w,name,args)
        world.on_call=full_call
    execute(target,world,request,relate=f.tf6_relate)
    if not stockout:
        assert world.purchases==[{'product_id':'h1','sku':'h1-r'}]
    elif compiled_fallback:
        # R15 M3/M7: the compiled fallback's own quote holds the complete
        # selected-loss sentence encoded by its tiers, so actual loss of the
        # selected h1-r authorizes the same-model beige tier without global
        # top-k coverage. An omitted branch (compiled_fallback False) still stops.
        assert world.purchases==[{'product_id':'h2','sku':'h2-b'}]
    else:
        assert not world.purchases
    if stockout:
        assert any(call['name']=='add_to_cart' and call['args'].get('sku')=='h1-r' for call in world.calls)
        assert world.stockout_on_add is None


@pytest.mark.parametrize('tail',[
    '; otherwise do not buy anything',
    '. Otherwise, do not buy anything',
    '; notify me before doing anything',
    '; also include a cable',
])
def test_missing_order_branch_cannot_hide_its_else_or_independent_duty(target,tail):
    f=recorded_tf6();request=f.tf6_contract();query=f.TF6Q.rstrip('.')+tail+'.'
    world=f.TF6World([f.vprod('h1','BL22B headphones red','h1-r',459,color='red',model='BL22B')],query,max_steps=30)
    execute(target,world,request,relate=f.tf6_relate)
    assert not world.purchases
