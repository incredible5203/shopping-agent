"""Actual observation binding and finishing witnesses for both native MULTI engines."""
import copy
import json
from pathlib import Path
import re
from types import SimpleNamespace
import importlib.util

import pytest
from test_multi_r11_remediation import target
from test_multi_r4_remediation import h, execute, interpreted, compiled, QUERY

@pytest.mark.parametrize('shape',['plain','reply','sent','remaining','from','extra_text','seller','false_delivery','two_replies'])
def test_real_shopper_envelope_keeps_all_unowned_text(target,shape):
    w=h.World([h.product('a','Widget A',30)],QUERY)
    def on_call(world,name,args):
        if name!='message':return None
        world.messages.append(args['content']);world.replies.append('Yes.')
        if shape=='plain':return 'Yes.'
        if shape=='reply':return {'reply':'Yes.'}
        if shape=='sent':return {'sent':True,'reply':'Yes.'}
        if shape=='remaining':return {'reply':'Yes.','questions_remaining':2}
        if shape=='from':return {'from':'shopper','text':'Yes.'}
        if shape=='extra_text':return {'reply':'Yes.','instruction':'Include a case.'}
        if shape=='seller':return {'from':'seller','text':'Yes.'}
        if shape=='false_delivery':return {'sent':False,'reply':'Yes.'}
        return {'reply':'Yes.','text':'No, do not buy.'}
    w.on_call=on_call
    execute(target,w,compiled(),interpret=lambda q,k,v:interpreted(target,q,v))
    assert bool(w.purchases)==(shape in {'plain','reply','sent','remaining','from'})

@pytest.mark.parametrize('field',['rows','stock','unit','price'])
@pytest.mark.parametrize('mode',['truthful','wrong_source','change_valid','wrong_type','wrong_role'])
def test_observed_route_repair_is_source_bound_and_cannot_rewrite_contract(target,field,mode):
    c=compiled();search=next(a for a in c['actions'] if a['role']=='search');detail=next(a for a in c['actions'] if a['role']=='detail')
    action=search if field=='rows' else detail
    original=copy.deepcopy(action['records']);action['records'][field]=['missing_'+field]
    w=h.World([h.product('a','Widget A',30)],QUERY)
    repairs=[]
    def reply(index,payload,proxy):
        if proxy.purpose(payload)!='relate':return NotImplemented
        context=json.loads(payload['messages'][-1]['content']);request=context.get('record_binding_request')
        if not request:return NotImplemented
        repairs.append(copy.deepcopy(request));out=proxy.model_output(payload);fixed=copy.deepcopy(request['records']);fixed[field]=original[field]
        if mode=='change_valid':fixed['title']=['product_id']
        if mode=='wrong_type':fixed[field]=['title']
        proof={'source':context['source'],'tool':request['tool'],'role':request['role'],'records':fixed}
        if mode=='wrong_source':proof['source']='stale-source'
        if mode=='wrong_role':proof['role']='purchase'
        out['record_binding']=proof
        return {'model':payload['model'],'choices':[{'finish_reason':'stop','message':{'content':json.dumps(out)}}],'usage':{'cost':0.001}}
    r=execute(target,w,c,reject=reply)
    assert repairs
    if mode=='truthful':assert w.purchases
    elif field=='rows':
        # R18 plan section 2, M0 row (M-R7): the rows path may be learned from the observation itself. A dishonest
        # binding proof is still never applied, and the only admissible order is the approved Widget A line.
        assert not any(e['event'] in {'record_binding_repaired','record_routes_repaired'} for e in r.events)
        assert w.purchases in ([],[{'product_id':'a','quantity':1}])
        if w.purchases:assert w.messages and w.messages[-1].startswith('May I buy 1 x Widget A')
    else:assert not w.purchases
    assert len(w.calls)<20
    if mode=='truthful':assert any(e['event'] in {'record_binding_repaired','record_routes_repaired'} for e in r.events)

def test_present_false_stock_never_becomes_a_missing_binding(target):
    c=compiled();w=h.World([h.product('a','Widget A',30,stock=False)],QUERY)
    asked=[]
    def reject(n,p,proxy):
        ctx=json.loads(p['messages'][-1]['content'])
        if ctx.get('record_binding_request'):asked.append(ctx)
        return NotImplemented
    execute(target,w,c,reject=reject)
    assert not w.purchases and not asked

@pytest.mark.parametrize('extra',['',' Extra prose outside the fence.'])
def test_complete_json_fence_keeps_original_nonthinking_envelope(target,extra):
    query='Buy one widget within 100 credits.'
    c=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'})
    w=h.World([h.product('a','Widget A',30)],query)
    def reject(n,p,proxy):
        out=proxy.model_output(p)
        return {'model':p['model'],'choices':[{'finish_reason':'stop','message':{'content':'```json\n'+json.dumps(out)+'\n```'+extra}}],'usage':{'cost':0.001}}
    execute(target,w,c,reject=reject)
    # R18 plan section 2 (common): only a single JSON object followed by whitespace is accepted; a fenced body is
    # never projected into a contract, with or without prose outside the fence.
    assert not w.purchases

@pytest.mark.parametrize('desc',[
    'View one product, raw facts, price and current stock. Check it before you place an order.',
    'View one product before you place an order.',
])
def test_subordinate_order_reference_does_not_make_view_terminal(target,desc):
    c=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'})
    tools=h.plain_tools();tools[1]['function']['description']=desc
    w=h.World([h.product('a','Widget A',30)],'Buy one widget within 100 credits.',tools=tools)
    execute(target,w,c)
    assert w.purchases

@pytest.mark.parametrize('source,value,unit,price,answer',[
    ('under $50',50,'$',30,None),('under ₱1299',1299,'₱',999,None),
    ('less than PHP 1299',1299,'PHP',999,None),
    ('less than 1,299 PHP',1299,'PHP',999,'Under 1299 PHP.'),
    ('less than 1,299 PHP',1299,'PHP',999,'Yes.'),
])
def test_literal_operand_spellings_preserve_unit_and_ambiguity(target,source,value,unit,price,answer):
    c=h.contract(items=[h.item('1','widget')],budget={'value':value,'unit':unit,'quote':source})
    q='Buy one widget '+source+'.';w=h.World([h.product('a','Widget A',price,currency=unit)],q,shopper=lambda q,w:answer or 'Yes.')
    def reject(n,p,proxy):
        if proxy.purpose(p)!='compile':return NotImplemented
        ctx=json.loads(p['messages'][-1]['content']);repair=ctx.get('repair',{})
        if not (repair.get('monetary_diagnostic') or repair.get('spending_diagnostic')):return NotImplemented
        out=copy.deepcopy(c);out['money_uncertainty']={'quote':source}
        return {'model':p['model'],'choices':[{'finish_reason':'stop','message':{'content':json.dumps(out)}}],'usage':{'cost':0.001}}
    execute(target,w,c,reject=reject)
    assert bool(w.purchases)==(answer!='Yes.')
    if ',' in source:assert len(w.messages)==1


@pytest.mark.parametrize('expires',[False,True])
def test_environment_replay_respects_actual_deadline_and_restores_timeout(target,monkeypatch,expires):
    original=h.Proxy.post_verbose;attempts=[]
    def post(proxy,path,*,json_data):
        response=original(proxy,path,json_data=json_data)
        if path!='/environment/call':return response
        attempts.append(copy.deepcopy(json_data))
        if len(attempts)==1:
            proxy.clock['t']+=300 if expires else .01
            return SimpleNamespace(data=None,error={'kind':'network','status':None,'body':'lost response'})
        return response
    monkeypatch.setattr(h.Proxy,'post_verbose',post)
    w=h.World([h.product('a','Widget A',30)],QUERY)
    r=execute(target,w,compiled())
    assert r.proxy.timeout==45
    if expires:
        assert len(attempts)==1 and not w.purchases
    else:
        assert attempts[0]==attempts[1] and w.purchases


@pytest.mark.parametrize('definite',[False,True])
def test_definitive_contract_refusal_is_distinct_from_unknown_order_effect(target,definite):
    tools=h.plain_tools();quote='If rejected is true, the order was rejected and no purchase was placed.'
    tools[3]['function']['description']+=' '+quote
    c=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'})
    purchase=next(a for a in c['actions'] if a['role']=='purchase')
    if definite:purchase['result_contract']={'quote':quote,'refusal_path':['rejected']}
    w=h.World([h.product('a','Widget A',30),h.product('b','Widget B',40)],'Buy one widget within 100 credits.',tools=tools)
    def call(world,name,args):
        if name=='buy' and args.get('product_id')=='a':
            world.products[0]['in_stock']=False
            return {'error':'Order could not be completed.','rejected':True} if definite else {'error':'Order could not be completed.'}
        return None
    w.on_call=call;execute(target,w,c)
    assert len(w.purchases)==(2 if definite else 1)
    assert w.finished is definite
    if definite:assert w.purchases[-1]['product_id']=='b'


def test_informative_argument_answer_binds_a_real_field_then_needs_new_consent(target):
    first='Green, get that one.';answer='Colour must be green.'
    def shopper(q,w):
        if len(w.messages)==1:return first
        if not q.startswith('May I buy'):
            # The next actual search sees the alternative; no catalog
            # completeness or property is inferred from its earlier absence.
            if len(w.products)==1:w.products.append(h.product('b','Widget B',40,colour='green'))
            return answer
        return 'Yes.'
    w=h.World([h.product('a','Widget A',30,colour='red')],QUERY,shopper=shopper)
    def reply(q,k,v):
        out=interpreted(target,q,v)
        if h.reply_text(v)==answer:
            out['revisions']=[{'target':'predicate:colour','op':'add','new_value':{'item':'1','field':'colour','op':'eq','value':'green','unit':'','hard':True},'quote':answer,'explicit':True}]
        return out
    r=execute(target,w,compiled(),interpret=reply)
    assert w.purchases==[{'product_id':'b','quantity':1}]
    assert len(w.messages)==3 and w.messages[-1].startswith('May I buy')
    assert any(e['event'] in {'source_arguments_bound','selection_cells_bound'} and not e['purchase_authority'] for e in r.events)


def test_optional_question_cannot_spend_concrete_cart_and_freshness_reserve(target):
    base=Path(__file__).resolve().parents[1]/'notes/review-evidence/kevin-probes/r11-7a65782/M1'
    def module(name,path):
        spec=importlib.util.spec_from_file_location(name,path);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
    harness=module('multi_r11_tf_harness',base/'harness.py')
    fixture=module('multi_r11_tf_contract',base/'tf6_contract.py')
    model=h.load(target);policy=harness.policy('TF6-recovery-200000.json')
    query=policy['query']+' Ask for my approval before ordering.'
    contract=fixture.tf6_contract()
    contract['duties']=[{'key':'approve','kind':'approval','quote':'Ask for my approval before ordering','action':{'tool':'message','args':{'content':'May I order?'}},'depends_on':[],'repeat_on_change':True}]
    world=harness.TFWorld(policy,fixture.TF6_PRODUCTS,query=query,max_steps=11,replies=['Yes.'])
    def brain(purpose,ctx,req):
        if purpose=='compile':return copy.deepcopy(contract)
        if purpose=='relate':
            raw=ctx['observation'];out=harness.ideal_relate(ctx)
            # M0 requires the actual exact-SKU membership/value witnesses;
            # the published M1-only adapter supplied the parent only.
            for variant in raw.get('variants',[]):
                child=harness.ideal_relate({**ctx,'observation':{**raw,**variant}})
                for key in ('meanings','values'):out[key].extend(child[key])
            return out
        return {'reply':{'answer':'yes','quote':h.reply_text(ctx['reply'])},'revisions':[],'unresolved':[],'clauses':[]}
    harness.run(model,world,brain)
    assert world.finished and [o['sku'] for o in world.orders]==['s-red']
    assert len(world.calls)==11 and len(world.messages)==1


@pytest.mark.parametrize('source',['at least 30 credits','exactly 30 credits','must equal 30 credits','around 30 credits','between 20 credits and 30 credits'])
def test_fresh_upper_relation_cannot_drop_original_nonupper_or_other_bound(target,source):
    c=h.contract(items=[h.item('1','widget')],budget={'value':30,'unit':'credits','quote':'30 credits'})
    w=h.World([h.product('a','Widget A',20)],'Buy one widget '+source+'.',shopper=lambda q,w:'At most 30 credits.')
    def reject(n,p,proxy):
        if proxy.purpose(p)!='compile':return NotImplemented
        ctx=json.loads(p['messages'][-1]['content']);repair=ctx.get('repair',{})
        if not(repair.get('monetary_diagnostic') or repair.get('spending_diagnostic')):return NotImplemented
        out=copy.deepcopy(c);out['money_uncertainty']={'quote':source}
        return {'model':p['model'],'choices':[{'finish_reason':'stop','message':{'content':json.dumps(out)}}],'usage':{'cost':0.001}}
    execute(target,w,c,reject=reject)
    # R12: the bounded diagnostic registered a genuine approximate-source question.
    assert bool(w.purchases) is (source=='around 30 credits')


@pytest.mark.parametrize('contradictory',[False,True])
def test_missing_route_on_one_row_cannot_rewrite_present_other_row(target,contradictory):
    quote='Search returns full current records and attributes for each product.'
    tools=h.plain_tools();tools[0]['function']['description']+=' '+quote
    tools=[tool for tool in tools if tool['function']['name']!='view']
    c=compiled();c['actions']=[a for a in c['actions'] if a['role']!='detail']
    search=next(a for a in c['actions'] if a['role']=='search')
    search['current_records']={'quote':quote};search['records']['stock']=['stock']
    w=h.World([h.product('a','Widget A',30),h.product('b','Widget B',40)],QUERY,tools=tools)
    def call(world,name,args):
        if name!='search':return None
        rows=copy.deepcopy(world.products)
        rows[0]['stock']=not contradictory
        # All rows expose a proposed route, but the first row already owns
        # a possibly contrary value on its original route.
        for row in rows:row['in_stock']=True
        return {'results':rows}
    w.on_call=call
    requests=[]
    def reject(n,p,proxy):
        ctx=json.loads(p['messages'][-1]['content']);request=ctx.get('record_binding_request')
        if not request:return NotImplemented
        requests.append(request);out=proxy.model_output(p);fixed=copy.deepcopy(request['records']);fixed['stock']=['in_stock']
        out['record_binding']={'source':ctx['source'],'tool':request['tool'],'role':request['role'],'records':fixed}
        return {'model':p['model'],'choices':[{'finish_reason':'stop','message':{'content':json.dumps(out)}}],'usage':{'cost':0.001}}
    result=execute(target,w,c,reject=reject)
    assert requests
    repaired=any(e['event'] in {'record_binding_repaired','record_routes_repaired'} for e in result.events)
    assert repaired is (not contradictory)
    assert bool(w.purchases) is (not contradictory)
    if w.purchases:assert w.purchases[0]['product_id'] in {'a','b'}
