"""Desired behavior for independently assessed multi repairs, using current source."""
import copy
import importlib.util
import json
from pathlib import Path
import sys

import pytest
import test_independent_family_contracts as f
from round4_cart_world import CartWorld,cart_contract

ROOT=Path(__file__).resolve().parents[1]


def load(name='agent.py'):
    spec=importlib.util.spec_from_file_location('multi_review_repair_'+name.replace('.','_'),ROOT/'implementations/multi_optimizer'/name)
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
    return module


class EvidenceProxy(f.TraceProxy):
    def __init__(self,*args,respond=None,**kwargs):super().__init__(*args,**kwargs);self.respond=respond
    def output(self,payload):
        value=super().output(payload);context=json.loads(payload['messages'][-1]['content']);system=payload['messages'][0]['content']
        if 'Extract a shopping constraint-table contract' in system:
            for action in value['actions']:
                if action['role']=='detail':action['records'].update(attributes=['attributes'],units=['units']);action.pop('item',None)
        if context.get('kind')=='preference':
            value.update(reply={'answer':'unknown','quote':context['reply']},clarification={'status':'no_preference','quote':context['reply']},revisions=[],unresolved=[])
        return self.respond(context,value,system) if self.respond else value


def execute(monkeypatch,world,mutate=None,respond=None,module=None,**options):
    for key in ('INFERENCE_PROVIDER','SANDBOX_MODEL','ORO_MINER_MODEL_PIN'):monkeypatch.delenv(key,raising=False)
    module=module or load();proxy=EvidenceProxy('multi_optimizer',world,compiled_mutator=mutate,respond=respond,**options)
    monkeypatch.setattr(module,'ProxyClient',lambda **kw:proxy)
    events=[];module.run_episode(world.episode(),telemetry=events)
    assert len(world.calls)<=world.episode()['environment']['policy_view']['max_steps']
    assert len(proxy.requests)<=80
    assert all(r['model'] in f.APPROVED for r in proxy.requests)
    assert sum(r['model']==f.SONNET for r in proxy.requests)<=2
    return proxy,events


def condition(name,field,value,quote,op='eq',**kw):return {'id':name,'field':field,'value':value,'op':op,'unit':'','hard':True,'quote':quote,**kw}


@pytest.mark.parametrize(('reply','messages'),[
    ('Yes, but please be quick.',3),
    ('Yes, if it is still in stock.',3),
    ('Yes. It must be in stock, of course.',1),
])
def test_qualified_approval_preserves_exact_stock_and_consent_scope(monkeypatch,reply,messages):
    world=f.World(approval=True,replies=[reply,'Yes.'])
    execute(monkeypatch,world)
    assert world.purchases and sum(r['name']=='AskShopper' for r in world.calls)==messages
    assert max(n for n,action in enumerate(world.calls) if action['name']=='ReadItem')>max(n for n,action in enumerate(world.calls) if action['name']=='AskShopper')


def test_as_long_as_unmet_price_cannot_be_authorized_by_boolean_or_following_yes(monkeypatch):
    reply='Yes, as long as it costs under 25 credits.'
    world=f.World(approval=True,replies=[reply,'Yes.'])
    def wrong(context,value,system):
        if context.get('reply')==reply:value['reply']={'answer':'yes','quote':reply}
        return value
    execute(monkeypatch,world,respond=wrong)
    assert not world.purchases


def test_ordered_meaning_answer_is_effective_and_not_repeated(monkeypatch):
    world=f.World(products=[f.product(attributes={'capacity':'20000mAh'})],constraints=[condition('cap','capacity',10000,'at least 10000 mAh',op='ge',unit='mAh')],query_extra='Require at least 10000 mAh.',replies=['Yes.'])
    execute(monkeypatch,world)
    assert world.purchases and sum(r['name']=='AskShopper' for r in world.calls)==1


def test_parent_identity_cannot_authorize_or_repeat_parent_purchase(monkeypatch):
    world=f.World(products=[f.product(parent_record=True)])
    def mutate(c):next(a for a in c['actions'] if a['role']=='detail')['records']['parent']=['parent_record']
    execute(monkeypatch,world,mutate)
    assert not world.purchases and not any(r['name']=='AskShopper' for r in world.calls)


@pytest.mark.parametrize('explanation',[False,True])
def test_not_material_atom_keeps_factual_polarity_and_full_explanation(monkeypatch,explanation):
    rows=[f.product('a',price=20,attributes={'material':'Tritan copolyester'}),f.product('b',price=30,attributes={'material':'steel'})]
    world=f.World(products=rows,constraints=[condition('plastic','material','plastic','not plastic')])
    world.query='Buy one widget within 100 credits, not plastic. Use at most four questions.'
    world.shopper=lambda message:"No, that violates my negative requirement; Tritan is plastic." if explanation and 'Tritan' in message else 'Yes.' if 'Tritan' in message else 'No.'
    def respond(context,value,system):
        if 'actually opened listing' in system:value['values']=[]
        return value
    execute(monkeypatch,world,lambda c:c.update(eligibility_by_item={'1':{'not':{'atom':'plastic'}}}),respond)
    assert all(line['id']!='a' for purchase in world.purchases for line in purchase['lines'])
    if not explanation:assert world.purchases[0]['lines'][0]['id']=='b'


def test_observed_distinctions_steer_first_hidden_field(monkeypatch):
    rows=[f.product('a',attributes={'color':'red','brand':'A','sugar':'regular'}),f.product('b',attributes={'color':'red','brand':'B','sugar':'none'}),f.product('c',attributes={'color':'red','brand':'B','sugar':'low'})]
    world=f.World(products=rows,approval=True)
    world.shopper=lambda message:'Sugar must be none.' if 'sugar' in message else 'No preference.' if 'preference' in message else 'Yes.'
    def reply(context,value,system):
        if context.get('kind')=='preference' and 'sugar' in context['question']:
            value['clarification']={'status':'answered','op':'eq','value':'none','unit':'','hard':True,'quote':context['reply']}
        return value
    execute(monkeypatch,world,respond=reply)
    assert world.purchases[0]['lines'][0]['id']=='b'
    assert 'sugar' in next(r['args']['message'] for r in world.calls if r['name']=='AskShopper')


def test_title_backed_new_need_can_be_bound_without_inventing_missing_attribute(monkeypatch):
    text='It has to be dishwasher-safe.'
    world=f.World(products=[f.product('a'),f.product('b',title='Red dishwasher-safe widget')],approval=True,replies=[text,'Yes.'])
    def reply(context,value,system):
        if context.get('reply')==text:
            value.update(reply={'answer':'unknown','quote':text},revisions=[{'target':'predicate:ds','op':'add','new_value':{'item':'1','field':'dishwasher_safe','op':'eq','value':True,'unit':'','hard':True},'quote':text,'explicit':True}],unresolved=[])
        if 'actually opened listing' in system and 'ds' in context['predicates'] and 'dishwasher-safe' in context['observation'].get('title',''):
            raw=context['observation'];value['facts']=[{'predicate':'ds','id':raw['id'],'sku':raw.get('sku',''),'field':'dishwasher_safe','value':True,'unit':'','quote':'dishwasher-safe','request_quote':text,'source':context['source']}]
        return value
    execute(monkeypatch,world,respond=reply)
    assert world.purchases and world.purchases[0]['lines'][0]['id']=='b'
    assert sum(r['name']=='AskShopper' for r in world.calls)>=2


@pytest.mark.parametrize('label,reading,allowed',[('In stock',True,True),('Only 2 left',2,True),('Not in stock',True,False),('Usually available',True,False),('Only 1 left',1,False)])
def test_grounded_stock_reading_preserves_negatives_uncertainty_and_quantity(monkeypatch,label,reading,allowed):
    world=f.World(quantity=2,products=[f.product(stock=label)])
    def relate(context,value,system):
        if 'actually opened listing' in system:
            raw=context['observation'];value['availability']=[{'id':raw['id'],'sku':raw.get('sku',''),'source':context['source'],'quote':label,'value':reading}]
        return value
    execute(monkeypatch,world,respond=relate)
    assert bool(world.purchases) is allowed


@pytest.mark.parametrize('extra',[{'turn':1},{'sent':True},{'condition':'but not red'}])
def test_declared_reply_metadata_does_not_hide_material_sibling(monkeypatch,extra):
    world=f.World(approval=True,replies=[{'reply':'Yes.',**extra}])
    description='Send a message to the shopper. reply contains the shopper answer. turn and sent are transport metadata.'
    world.tools[2]['function']['description']=description
    def mutate(c):next(a for a in c['actions'] if a['role']=='message')['reply_contract']={'quote':description,'path':['reply'],'metadata':[['turn'],['sent']]}
    execute(monkeypatch,world,mutate)
    assert bool(world.purchases) is ('condition' not in extra)


def test_unique_quote_span_is_recovered_without_dropping_coverage(monkeypatch):
    world=f.World()
    def mutate(c):c.update(coverage_complete=True,clauses=[{'span':[1,len(world.query)],'quote':world.query,'kind':'item','targets':['1','budget','question_limit']}])
    execute(monkeypatch,world,mutate)
    assert world.purchases


def test_explicit_incomplete_coverage_stays_blocking_with_actionable_repair(monkeypatch):
    world=f.World()
    proxy,_=execute(monkeypatch,world,lambda c:c.update(coverage_complete=False))
    # R18 plan section 3: a bounded same-model repair that cites the failed check with the previous output, then at
    # most one cross-model fallback; explicit incomplete coverage stays blocking (no world action, no order).
    assert not world.purchases and not world.calls
    models=[r['model'] for r in proxy.requests]
    assert 2<=len(models)<=4 and models[1]==models[0] and all(m==models[0] for m in models[:-1])
    for request in proxy.requests[1:]:
        repair=json.loads(request['messages'][-1]['content'])['repair']
        assert 'incomplete' in json.dumps(repair) and 'previous' in repair


def test_full_current_search_records_work_without_detail_tool(monkeypatch):
    world=f.World();world.summary_metadata=True
    description='Enumerate all products in the requested catalogue; results exhaust that catalogue when has_more is false. Returns full current product facts including price, stock and attributes.'
    world.tools[0]['function']['description']=description
    def mutate(c):
        detail=next(a for a in c['actions'] if a['role']=='detail');c['actions'].remove(detail)
        search=next(a for a in c['actions'] if a['role']=='search');search['records']={**detail['records'],'rows':['items'],'attributes':['attributes']};search['current_records']={'quote':description}
    execute(monkeypatch,world,mutate)
    assert world.purchases and not any(r['name']=='ReadItem' for r in world.calls)


def test_counterquestion_with_one_remaining_message_combines_facts_and_fresh_consent(monkeypatch):
    world=f.World(approval=True,products=[f.product('a',attributes={'color':'red','brand':'A'}),f.product('b',attributes={'color':'red','brand':'B'})])
    world.query=world.query.replace('four questions','3 questions');count=[0]
    def shopper(message):
        if 'preference' in message:return 'No preference.'
        count[0]+=1;return 'What is the total price?' if count[0]==1 else 'Yes.'
    world.shopper=shopper
    execute(monkeypatch,world,lambda c:c.update(question_limit={'value':3,'quote':'3 questions'}))
    assert world.purchases and sum(r['name']=='AskShopper' for r in world.calls)==3


def test_malformed_detail_is_local_and_not_repeated_until_deadline(monkeypatch):
    class Broken(f.World):
        def respond(self,envelope):
            result=super().respond(envelope)
            if envelope['action']['name']=='ReadItem' and envelope['action']['args']['id']=='a':
                result['observation']='unstructured';self.observations[-1]='unstructured';self.results[-1]=copy.deepcopy(result)
            return result
    world=Broken(products=[f.product('a'),f.product('b')])
    execute(monkeypatch,world)
    assert world.read_counts['a']==1 and world.purchases[0]['lines'][0]['id']=='b'


@pytest.mark.parametrize('reply',['Yes.','No.'])
def test_reference_brand_label_question_uses_exact_components(monkeypatch,reply):
    world=f.World(products=[f.product('a',attributes={'color':'red','brand':'Samsung Electronics'}),f.product('ref',kind='gadget',attributes={'color':'red','brand':'Samsung'})],replies=[reply])
    world.query='Buy one widget within 100 credits. Its brand must match ref. Use at most four questions.'
    def mutate(c):c['relations']=[{'id':'brand','left':{'item':'1','field':'brand'},'op':'eq','reference':{'id':'ref','sku':'','field':'brand'},'quote':'Its brand must match ref','hard':True}]
    execute(monkeypatch,world,mutate)
    assert bool(world.purchases) is (reply=='Yes.')
    question=next(r['args']['message'] for r in world.calls if r['name']=='AskShopper')
    assert 'Samsung Electronics' in question and 'Samsung' in question and 'brand' in question and 'ref' in question


def test_simple_price_bound_proves_large_cart_without_arbitrary_relaxation():
    module=load();world=f.World(optimize=True,products=[f.product(str(i),price=i+1,stock=100) for i in range(16)])
    c=f.multi_request(world);c['items']=[{**c['items'][0],'key':str(i)} for i in range(1,4)];c['predicates']=[]
    table=module.CandidateTable(world.query,world.tools,c)
    search=next(a for a in c['actions'] if a['role']=='search');table.ingest(search,{'items':[{'id':p['id'],'title':p['title']} for p in world.products],'total':16,'has_more':False},'1')
    detail=next(a for a in c['actions'] if a['role']=='detail')
    for i,raw in enumerate(world.products):
        source=str(i+2);table.ingest({**detail,'args':{'id':raw['id']}},raw,source)
        table.interpret_records({'meanings':[{'item':item,'id':raw['id'],'sku':'','source':source,'member':True,'quote':raw['title']} for item in table.items]},source)
    result=table.best_basket()
    assert result['status']=='ready' and {l['id'] for l in result['lines']}=={'0'}
