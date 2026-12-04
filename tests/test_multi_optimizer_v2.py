"""Independent optimizer invariants using synthetic evidence and exact arithmetic."""
import copy
import importlib.util
import sys
from decimal import Decimal
from pathlib import Path

import pytest


PRIVATE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(PRIVATE.parents[1]/'public/oro'))
spec=importlib.util.spec_from_file_location('oro_multi_v2_unit',PRIVATE/'implementations/multi_optimizer/agent.py')
multi=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=multi
spec.loader.exec_module(multi)


def tool(name,description,properties=None,required=()):
    return {'type':'function','function':{'name':name,'description':description,'parameters':{'type':'object','properties':properties or {},'required':list(required),'additionalProperties':False}}}


TOOLS=[tool('List','Returns all products in the entire catalog.',{'query':{'type':'string'}},['query']),
       tool('Read','Read the current full product attributes.',{'id':{'type':'string'}},['id']),
       tool('Ask','Send a question to the shopper.',{'message':{'type':'string'}},['message']),
       tool('Buy','Buy the exact selected products.',{'lines':{'type':'array','items':{'type':'object'}}},['lines']),
       tool('Quote','Return the final payable total including all charges for exact lines.',{'lines':{'type':'array','items':{'type':'object'}}},['lines'])]
RECORDS={'rows':[],'id':['id'],'sku':['sku'],'title':['title'],'category':['category'],'attributes':['attributes'],'units':['units'],'price':['price'],'unit':['currency'],'stock':['stock'],'seller':['seller']}
QUERY='Buy one widget and one second item, both red with capacity at least 8. Choose cheapest. Budget 100 credits. Apply the 10 percent voucher above 20 credits. Same seller. Four questions.'


def contract(**changes):
    return {'complete':True,'unresolved':[],'items':[{'key':'1','kind':'widget','quote':'widget','quantity':1,'generic':False}],
            'predicates':[{'key':'capacity','item':'1','field':'capacity','op':'ge','value':8,'unit':'','hard':True,'quote':'capacity at least 8'}],
            'budget':{'value':100,'unit':'credits','quote':'100 credits'},'same_seller':None,'question_limit':{'value':4,'quote':'Four questions'},
            'objective':{'mode':'none','scope':'item','criteria':[]},'duties':[],
            'actions':[{'role':'search','tool':'List','args':{'query':''},'item':'*','records':{**RECORDS,'rows':['items']},'scope':{'description_quote':'Returns all products in the entire catalog.','total':['total'],'has_more':['has_more']}},
                       {'role':'detail','tool':'Read','args':{},'slots':{'id':['id']},'records':copy.deepcopy(RECORDS)},
                       {'role':'message','tool':'Ask','args':{},'slots':{'message':['message']}},
                       {'role':'purchase','tool':'Buy','args':{},'slots':{'lines':['lines']}}],**changes}


def table(**changes):
    return multi.CandidateTable(QUERY,copy.deepcopy(TOOLS),contract(**changes))


def observed(t,identifier='a',step=None,**changes):
    record={'id':identifier,'title':'Red widget','category':'widgets','attributes':{'color':'red','capacity':12},'price':20,'currency':'credits','stock':5,'seller':'S',**changes}
    t.ingest(t.action('detail'),record,step=step)
    return (identifier,str(changes.get('sku','')))


def confirm(t,key,item='1'):
    source='answer-'+str(t.step)
    t.sources[source]='Yes.'
    t.source_steps[source]=t.step+1
    t.source_roles[source]='message'
    t.source_actions[source]='exact-synthetic-question'
    t.confirm_member(item,key,True,source,'exact-synthetic-question')


def exhaustive(t,keys):
    t.ingest(t.action('search'),{'items':[{'id':key[0],'sku':key[1]} for key in keys],'total':len(keys),'has_more':False})


def objective(mode='lexicographic',scope='item',criteria=None):
    return {'mode':mode,'scope':scope,'criteria':criteria or [{'field':'@price','direction':'min'}],'quote':'cheapest'}


def test_unknown_property_does_not_erase_independent_hard_failure():
    t=table(predicates=[{'key':'red','item':'1','field':'color','op':'ne','value':'red','unit':'','quote':'red','hard':True},
                        {'key':'missing','item':'1','field':'unobserved','op':'eq','value':True,'unit':'','quote':'widget','hard':True}])
    key=observed(t)
    result=t.assess('1',key)
    assert result['status']=='fail' and 'red' in result['failed'] and 'missing' in result['unknown']


@pytest.mark.parametrize('rival_price,remains',[(30,False),(20,False),(10,True),(None,True)])
def test_competitive_pruning_precedes_irrelevant_membership(rival_price,remains):
    t=table(objective=objective())
    a=observed(t,'a',price=20)
    b=observed(t,'b',price=rival_price)
    confirm(t,a)
    assert (b in t.competitive('1',a)) is remains
    assert t.member('1',b)=='unknown'


def test_complete_scope_not_created_by_bm25_false_continuation():
    tools=copy.deepcopy(TOOLS)
    tools[0]['function']['description']='Returns top BM25 products; has_more:false only ends the current result page.'
    c=contract()
    c['actions'][0]['scope']['description_quote']=tools[0]['function']['description']
    t=multi.CandidateTable(QUERY,tools,c)
    exhaustive(t,[])
    assert not t.complete_scope('1')


def test_complete_catalog_scope_supports_distinct_items_without_kind_certificate():
    t=table(items=[{'key':'1','kind':'widget','quote':'widget','quantity':1,'generic':False},{'key':'2','kind':'second item','quote':'second item','quantity':1,'generic':False}])
    exhaustive(t,[])
    assert t.complete_scope('1') and t.complete_scope('2')


def test_nonempty_arbitrary_keyword_does_not_inherit_full_catalog_guarantee():
    t=table()
    search=copy.deepcopy(t.action('search'))
    search['args']['query']='arbitrary narrow keyword'
    t.ingest(search,{'items':[],'total':0,'has_more':False})
    assert not t.complete_scope('1')


def test_membership_relation_uses_current_source_and_exact_item_scope():
    t=table()
    key=observed(t)
    t.interpret_records({'meanings':[{'item':'1','id':'a','sku':'','member':True,'source':'wrong','quote':'Red widget'}]},str(t.step))
    assert t.member('1',key)=='unknown'
    t.interpret_records({'meanings':[{'item':'1','id':'a','sku':'','member':True,'source':str(t.step),'quote':'Red widget'}]},str(t.step))
    assert t.member('1',key)=='pass'
    observed(t,price=21)
    assert t.member('1',key)=='unknown'


def test_field_meaning_cannot_rebind_matching_value_from_different_component():
    p={'key':'body','item':'1','field':'body_color','op':'eq','value':'red','unit':'','hard':True,'quote':'red'}
    t=table(predicates=[p])
    key=observed(t,attributes={'handle_color':'red','body_color':'blue'})
    t.interpret_records({'values':[{'item':'1','id':'a','sku':'','field':'handle_color','expected':'red','actual':'red','relation':'equal','source':str(t.step),'quote':'red'}]},str(t.step))
    assert 'body' in t.assess('1',key)['unknown']


def test_scoped_semantic_pair_does_not_become_a_global_synonym():
    p={'key':'color','item':'1','field':'color','op':'eq','value':'black','unit':'','hard':True,'quote':'red'}
    t=table(predicates=[p])
    a=observed(t,'a',attributes={'color':'Jet Black'})
    t.interpret_records({'values':[{'item':'1','id':'a','sku':'','field':'color','actual':'Jet Black','expected':'black','relation':'equal','source':str(t.step),'quote':'Jet Black'}]},str(t.step))
    b=observed(t,'b',attributes={'color':'Jet Black'})
    assert 'color' not in t.assess('1',a)['unknown']
    assert 'color' in t.assess('1',b)['unknown']


def test_exact_stock_is_aggregated_across_distinct_requested_items():
    t=table(items=[{'key':'1','kind':'widget','quote':'widget','quantity':2,'generic':False},{'key':'2','kind':'second item','quote':'second item','quantity':2,'generic':False}])
    a=observed(t,stock=3)
    confirm(t,a,'1');confirm(t,a,'2')
    verdict=t.basket_assessment([t.line('1',a),t.line('2',a)])
    assert verdict['status']=='fail' and 'combined stock' in verdict['failed']


def test_same_seller_applies_to_the_whole_joint_basket():
    t=table(items=[{'key':'1','kind':'widget','quote':'widget','quantity':1,'generic':False},{'key':'2','kind':'second item','quote':'second item','quantity':1,'generic':False}],same_seller={'value':True,'quote':'Same seller'})
    a=observed(t,'a',seller='A');b=observed(t,'b',seller='B')
    confirm(t,a,'1');confirm(t,b,'2')
    assert 'same seller' in t.basket_assessment([t.line('1',a),t.line('2',b)])['failed']


@pytest.mark.parametrize('strict,price,expected',[(False,20,Decimal('18')),(True,20,Decimal('20')),(True,30,Decimal('27'))])
def test_percent_voucher_threshold_semantics(strict,price,expected):
    t=table(voucher={'kind':'percent','discount':10,'threshold':20,'strict_threshold':strict,'unit':'credits','quote':'10 percent voucher above 20 credits'})
    a=observed(t,price=price)
    assert t.payable([t.line('1',a)])[0]==expected


def test_voucher_subset_and_cap_do_not_discount_other_products():
    t=table(items=[{'key':'1','kind':'widget','quote':'widget','quantity':1,'generic':False},{'key':'2','kind':'second item','quote':'second item','quantity':1,'generic':False}],
            voucher={'kind':'percent','discount':50,'threshold':0,'cap':7,'eligible_keys':[['a','']],'unit':'credits','quote':'10 percent voucher above 20 credits'})
    a=observed(t,'a',price=20);b=observed(t,'b',price=50)
    assert t.payable([t.line('1',a),t.line('2',b)])[0]==63


def test_required_voucher_with_unknown_or_unmet_applicability_stays_pending():
    t=table(voucher={'kind':'fixed','discount':10,'threshold':50,'must_apply':True,'unit':'credits','quote':'10 percent voucher above 20 credits'})
    a=observed(t,price=20)
    assert t.payable([t.line('1',a)])[0] is None


def test_parent_summary_cannot_be_bought_and_variants_keep_exact_prices():
    t=table()
    detail=copy.deepcopy(t.action('detail'))
    detail['records']['variants']={'rows':['variants'],'sku':['sku'],'price':['price'],'stock':['stock'],'attributes':['attributes']}
    t.ingest(detail,{'id':'p','title':'Red widget','category':'widgets','attributes':{'capacity':12},'currency':'credits','seller':'S','variants':[{'sku':'small','price':10,'stock':2,'attributes':{'color':'red'}},{'sku':'large','price':70,'stock':0,'attributes':{'color':'blue'}}]})
    assert t.offers[('p','')].parent
    assert t.assess('1',('p',''))['status']=='unknown'
    assert t.offers[('p','small')].price==10
    assert t.offers[('p','small')].values=={'capacity':12,'color':'red'}
    assert t.assess('1',('p','large'))['status']=='fail'


def test_actual_numeric_format_and_conversion_evidence_are_required():
    p={'key':'capacity','item':'1','field':'capacity','op':'ge','value':1,'unit':'runtime-major','hard':True,'quote':'capacity at least 8'}
    t=table(predicates=[p])
    detail=copy.deepcopy(t.action('detail'))
    detail['records'].update({'number_format':['number_format'],'conversions':{'rows':['conversions'],'from':['from'],'to':['to'],'factor':['factor'],'dimension':['dimension']}})
    raw={'id':'a','title':'Red widget','attributes':{'capacity':'1.250,5'},'units':{'capacity':'runtime-minor'},'number_format':{'decimal_separator':',','group_separator':'.'},'price':20,'currency':'credits','stock':True}
    t.ingest(detail,raw)
    assert 'capacity' in t.assess('1',('a',''))['unknown']
    raw['conversions']=[{'from':'runtime-minor','to':'runtime-major','factor':'0.001','dimension':'runtime-capacity'}]
    t.ingest(detail,raw)
    assert 'capacity' not in t.assess('1',('a',''))['unknown']
    assert t.value(t.offers[('a','')],'capacity')[0]==Decimal('1250.5')


def test_reference_value_waits_for_exact_opened_reference():
    p={'key':'capacity','item':'1','field':'capacity','op':'ge','value':None,'unit':'','hard':True,'quote':'capacity at least 8','reference':{'id':'ref','sku':'','field':'capacity'}}
    t=table(predicates=[p])
    a=observed(t,attributes={'capacity':12})
    assert 'capacity' in t.assess('1',a)['unknown']
    observed(t,'ref',attributes={'capacity':10})
    assert 'capacity' not in t.assess('1',a)['unknown']


def test_pareto_membership_is_distinct_from_lexicographic_best():
    criteria=[{'field':'@price','direction':'min'},{'field':'capacity','direction':'max'}]
    t=table(objective=objective('pareto',criteria=criteria))
    a=observed(t,'a',price=10,attributes={'capacity':10})
    b=observed(t,'b',price=20,attributes={'capacity':20})
    assert t.compare([t.line('1',a)],[t.line('1',b)]) is None
    t.objective['mode']='lexicographic'
    assert t.compare([t.line('1',a)],[t.line('1',b)])==-1


def test_full_frontier_is_not_replaced_by_one_pareto_member():
    t=table(objective=objective('frontier'))
    a=observed(t,'a',price=10);b=observed(t,'b',price=20)
    confirm(t,a);confirm(t,b);exhaustive(t,[a,b])
    decision=t.best_basket()
    assert decision['status']=='unknown'
    assert len(decision['frontier'])==1


def test_budget_revision_invalidates_approval_but_preserves_unrelated_predicate():
    t=table()
    a=observed(t);confirm(t,a)
    lines=[t.line('1',a)]
    t.approved=t.approval_key(lines)
    t.sources['reply']='Actually my budget is now 80 credits.';t.source_steps['reply']=t.step+1
    t.source_roles['reply']='message'
    t.revise('budget',{'value':80,'unit':'credits'},'reply',t.sources['reply'])
    assert t.approved is None and t.budget['value']==80
    assert t.predicates['capacity']['op']=='ge' and t.predicates['capacity']['value']==8


def test_profile_steers_work_order_and_revises_when_store_is_mixed():
    t=table()
    observed(t,'a',category='observed category A')
    observed(t,'b',category='observed category B')
    t.ingest(t.action('search'),{'items':[{'id':'c','category':'observed category A'},{'id':'d','category':'new observed category'}],'total':2,'has_more':False})
    # Actual summary category bindings, never identifier or seller semantics.
    t.offers[('c','')].category='observed category A'
    t.offers[('d','')].category='new observed category'
    assert t.profile()['strategy_mode']=='scoped_frontiers'
    assert t.acquisition_priority(('d',''),'1')<t.acquisition_priority(('c',''),'1')


@pytest.mark.parametrize('rejection_cost', [None, 0])
def test_failed_response_cost_and_unknown_success_have_distinct_effects(monkeypatch, rejection_cost):
    monkeypatch.delenv('INFERENCE_PROVIDER',raising=False);monkeypatch.delenv('ORO_MINER_MODEL_PIN',raising=False)
    p=multi.InferenceModelPolicy()
    receipt = {'error':{'code':429}}
    if rejection_cost is not None:
        receipt['usage'] = {'cost':rejection_cost}
    p.account(receipt,'explicit_rejection')
    assert (p.SPECIALIST in p.choices('interpret','shape')) is (rejection_cost is not None)
    assert p.rejected_cost_unknown == int(rejection_cost is None) and p.transport_cost_unknown == 0
    p.account({'choices':[{'message':{'content':'{}'}}]},'successful')
    assert p.SPECIALIST not in p.choices('interpret','shape')


def test_cost_telemetry_never_invents_missing_token_counts(monkeypatch):
    monkeypatch.delenv('INFERENCE_PROVIDER',raising=False);monkeypatch.delenv('ORO_MINER_MODEL_PIN',raising=False)
    p=multi.InferenceModelPolicy()
    row=p.account({'usage':{'cost':0.02,'prompt_tokens':17,'completion_tokens':8,'prompt_tokens_details':{'cached_tokens':5}}},'successful')
    assert row['prompt_tokens']==17 and row['completion_tokens']==8 and row['cached_tokens']==5
    assert row['reasoning_tokens'] is None


@pytest.mark.parametrize('bad_terms',[
    {'threshold':-1},{'kind':'percent','discount':101},{'kind':'fraction','discount':'1.1'},
    {'cap':-1},{'threshold':'NaN'},{'discount':-1},{'must_apply':'false'},
    {'eligible_keys':[['a']]},
])
def test_invalid_voucher_terms_are_rejected_even_when_threshold_is_not_met(bad_terms):
    voucher={'kind':'fixed','discount':1,'threshold':1000,'unit':'credits','quote':'10 percent voucher above 20 credits',**bad_terms}
    with pytest.raises(ValueError,match='voucher'):
        table(voucher=voucher)
    t=table()
    key=observed(t)
    t.voucher=voucher
    assert t.listed_payable([t.line('1',key)])[0] is None


def quote_table(*,nested=False,single=False):
    c=contract()
    quote={'role':'quote','tool':'Quote','args':{},'slots':{'lines':['lines']},
           'payable':{'description_quote':TOOLS[-1]['function']['description'],'lines':['lines'],'id':['id'],'sku':['sku'],'quantity':['quantity'],'total':['total'],'unit':['currency'],'complete':['complete'],'charges':['charges']}}
    tools=copy.deepcopy(TOOLS)
    if nested:
        quote.update(slots={'lines':['request','cart']},line_slots={'id':['offer','id'],'sku':['offer','sku'],'quantity':['count']})
        tools[-1]['function']['parameters']={'type':'object','properties':{'request':{'type':'object','properties':{'cart':{'type':'array','items':{'type':'object'}}},'required':['cart']}},'required':['request']}
    if single:
        quote['slots']={'id':['request','id'],'sku':['request','sku'],'quantity':['request','count']}
        tools[-1]['function']['parameters']={'type':'object','properties':{'request':{'type':'object','properties':{'id':{'type':'string'},'sku':{'type':'string'},'count':{'type':'integer'}},'required':['id','count']}},'required':['request']}
    c['actions'].append(quote)
    t=multi.CandidateTable(QUERY,tools,c)
    key=observed(t)
    return t,quote,[t.line('1',key)]


@pytest.mark.parametrize('nested,single',[(False,False),(True,False),(False,True)])
@pytest.mark.parametrize('wrong_argument', [False,True])
def test_final_quote_requires_actual_dispatched_basket_not_only_internal_lines(nested,single,wrong_argument):
    t,quote,lines=quote_table(nested=nested,single=single)
    concrete=t.instantiate(quote,lines=lines)
    assert concrete
    if wrong_argument:
        if single:
            concrete['args']['request']['count']=2
        elif nested:
            concrete['args']['request']['cart'][0]['count']=2
        else:
            concrete['args']['lines'][0]['quantity']=2
    observation={'lines':[{'id':'a','sku':'','quantity':1}],'total':20,'currency':'credits','complete':True,'charges':[]}
    t.ingest({**quote,**concrete,'_lines':lines},observation)
    assert (t.payable(lines)[0]==20) is (not wrong_argument)


@pytest.mark.parametrize('kind,actual_tool', [('read','Ask'),('message','Read'),('approval','Read')])
def test_procedure_kind_cannot_relabel_the_actual_interface_effect(kind,actual_tool):
    action={'tool':actual_tool,'args':{'message':'Ready?'} if actual_tool=='Ask' else {'id':'a'}}
    c=contract(duties=[{'key':'required','kind':kind,'quote':'widget','action':action,'repeat_on_change':True,'depends_on':[]}])
    if actual_tool=='Read':
        # A compiler's false message role cannot make a read into an actual
        # shopper-response channel, even when its schema is valid.
        c['actions'].append({'tool':'Read','role':'message','args':{},'slots':{'message':['id']}})
    with pytest.raises(ValueError,match='read|shopper'):
        multi.CandidateTable(QUERY,TOOLS,c)


def isolated_episode(monkeypatch,proxy):
    monkeypatch.delenv('INFERENCE_PROVIDER',raising=False)
    monkeypatch.delenv('ORO_MINER_MODEL_PIN',raising=False)
    monkeypatch.setattr(multi,'ProxyClient',lambda **kwargs:proxy)
    problem={'environment':{'binding':{},'policy_view':{'query':QUERY,'tools':TOOLS,'max_steps':28}}}
    events=[]
    return multi.OptimizerEpisode(problem,events),events


def test_nonverbose_none_response_is_transport_unknown_not_success(monkeypatch):
    class NoBody:
        def __init__(self):self.requests=[]
        def post(self,path,*,json_data):
            self.requests.append(json_data)
            return None
    proxy=NoBody()
    episode,events=isolated_episode(monkeypatch,proxy)
    with pytest.raises(ValueError,match='inference'):
        episode.infer('compile',{'request':QUERY})
    assert len(proxy.requests)==2
    assert episode.model.transport_cost_unknown==2
    assert episode.model.success_cost_unknown==0
    assert all(row['outcome']=='transport_unknown' for row in events if row['event']=='inference')


def test_generic_403_quarantines_only_request_shape(monkeypatch):
    class ByShape:
        def __init__(self):self.requests=[]
        def post(self,path,*,json_data):
            self.requests.append(json_data)
            if len(self.requests)==1:return {'error':{'code':403}}
            return {'model':json_data['model'],'choices':[{'finish_reason':'stop','message':{'content':'{}'}}],'usage':{'cost':0}}
    proxy=ByShape()
    episode,_=isolated_episode(monkeypatch,proxy)
    episode.infer('compile',{'request':QUERY})
    episode.infer('relate',{'observation':{}})
    assert [row['model'] for row in proxy.requests]==[episode.model.LIGHT,episode.model.FALLBACK,episode.model.LIGHT]
    assert episode.model.LIGHT not in episode.model.global_disabled


def test_selected_model_context_output_reserve_blocks_before_dispatch(monkeypatch):
    class NeverCalled:
        def post(self,*args,**kwargs):raise AssertionError('over-context inference was dispatched')
    episode,events=isolated_episode(monkeypatch,NeverCalled())
    monkeypatch.setattr(episode.model,'CONTEXT_TOKENS',{key:100 for key in episode.model.OPENROUTER_CONTROLS})
    with pytest.raises(ValueError,match='context'):
        episode.infer('compile',{'request':QUERY})
    blocked=[row for row in events if row['event']=='inference_budget_blocked']
    assert len(blocked)==2 and episode.calls==0
    assert all(not row['estimated_context_fits'] and row['output_reserve_tokens']==5000 for row in blocked)
    assert all('prompt_tokens' not in row for row in blocked)


@pytest.mark.parametrize('quantity,valid',[(2,True),(1,False),(5,False),('2',False)])
def test_local_schema_reference_enforces_nested_exclusive_numeric_bounds(quantity,valid):
    schema={'type':'object','properties':{'request':{'$ref':'#/$defs/request'}},'required':['request'],'additionalProperties':False,
            '$defs':{'request':{'type':'object','properties':{'quantity':{'$ref':'#/$defs/quantity'}},'required':['quantity'],'additionalProperties':False},
                     'quantity':{'type':'integer','exclusiveMinimum':1,'exclusiveMaximum':5}}}
    assert multi.schema_valid({'request':{'quantity':quantity}},schema) is valid
    assert not multi.schema_valid({'request':{'quantity':2,'undeclared':True}},schema)


def test_reference_pointer_escaping_and_unsupported_references_fail_closed():
    schema={'$defs':{'a/b~c':{'type':'string','minLength':2}},'$ref':'#/$defs/a~1b~0c'}
    assert multi.schema_valid('ok',schema)
    assert not multi.schema_valid('x',schema)
    assert not multi.schema_valid({}, {'$ref':'https://example.invalid/schema'})
    assert not multi.schema_valid({}, {'$ref':'#/$defs/missing','$defs':{}})


@pytest.mark.parametrize('fault',[None,'changed_total','changed_scope','missing_cursor','repeated_cursor'])
def test_paginated_scope_keeps_contradictions_across_middle_and_final_pages(fault):
    tools=copy.deepcopy(TOOLS)
    tools[0]['function']['parameters']['properties']['cursor']={'type':'string'}
    c=contract()
    search=c['actions'][0]
    search['scope'].update(cursor_arg=['cursor'],next=['next_cursor'],args=['scope'])
    t=multi.CandidateTable(QUERY,tools,c)
    for index,key in enumerate('abc'):
        action=copy.deepcopy(search)
        if index:
            action['args']['cursor']=str(index)
        raw={'items':[{'id':key}],'total':3,'has_more':index<2,'scope':copy.deepcopy(action['args'])}
        if index<2:
            raw['next_cursor']=str(index+1)
        if index==1 and fault=='changed_total':raw['total']=4
        if index==1 and fault=='changed_scope':raw['scope']['query']='another catalog'
        if index==1 and fault=='missing_cursor':raw.pop('next_cursor')
        if index==1 and fault=='repeated_cursor':raw['next_cursor']='1'
        t.ingest(action,raw)
    assert t.complete_scope('1') is (fault is None)
    if fault:
        assert t.scopes['*']['invalid']


@pytest.mark.parametrize('block_type',['thinking','reasoning','redacted_thinking'])
def test_explicit_thinking_content_blocks_quarantine_model_globally(monkeypatch,block_type):
    monkeypatch.delenv('INFERENCE_PROVIDER',raising=False)
    monkeypatch.delenv('ORO_MINER_MODEL_PIN',raising=False)
    policy=multi.InferenceModelPolicy()
    body={'model':policy.LIGHT,'choices':[{'finish_reason':'stop','message':{'content':[{'type':block_type,'text':'unexpected reasoning'}]}}],'usage':{'cost':0}}
    with pytest.raises(ValueError,match='non-thinking'):
        policy.validate(body,policy.LIGHT)
    assert policy.LIGHT in policy.global_disabled
