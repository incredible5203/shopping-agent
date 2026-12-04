"""Round-three repairs through actual entrypoints and ordinary tool contracts."""
import ast
import copy
import json
import time as real_time
from pathlib import Path

import pytest
from test_single_six_remediation import candidate, run, chosen
from test_independent_family_contracts import World, TraceProxy, product

PRIVATE = Path(__file__).resolve().parents[1]
# Published development corpus only. Parse literal data without running probes.
source = ast.parse((PRIVATE / 'notes/review-evidence/wesley-probes/round8-e139b4b/single/r8_s4_natural_corpus.py').read_text())
CORPUS = {}
for node in source.body:
    if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id in {'A', 'B', 'C'}:
        CORPUS[node.targets[0].id] = ast.literal_eval(node.value)


@pytest.mark.parametrize('mode', ['legacy', 'ideal', 'mislabel'])
@pytest.mark.parametrize('group,text', [(g,t) for g,table in CORPUS.items() for t in table])
def test_published_natural_source_controls(candidate, monkeypatch, mode, group, text):
    world = World(products=[product('a',price=85),product('b',price=70)],approval=True)
    world.shopper = lambda m: text if world.reply_count == 0 else 'No, keep that condition.' if 'withdraw' in m.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self,payload):
            value = super().output(payload); context=json.loads(payload['messages'][-1]['content'])
            if context.get('reply') == text:
                answer,clauses=CORPUS[group][text]
                value.update(changes=[],conditions=[],conditions_accounted=True,answers=[{'id':context['question']['id'],'answer':answer,'quote':text}])
                if mode != 'legacy':
                    value['source_clauses']=[{'quote':q,'kind':'neutral' if mode=='mislabel' and k=='condition' else k} for q,k in clauses]
            return value
    run(candidate,monkeypatch,world,lambda c:c['rules'].update(questions_limit=3),Proxy)
    assert bool(world.purchases) is (group!='B')
    if world.purchases:
        assert chosen(world)['id'] == ('b' if group=='C' else 'a')
        assert world.reply_count == (2 if group=='C' else 1)


@pytest.mark.parametrize('phrase', ['at or below 100 credits','at or under 100 credits','at most 100 credits','no more than 100 credits','up to 100 credits','100 credits or less','100 credits or below','under 100 credits','below 100 credits','less than 100 credits'])
@pytest.mark.parametrize('price',[99,100,101])
@pytest.mark.parametrize('decoded',[False,True])
def test_actual_initial_money_operator_wins_over_decoded_flag(candidate,monkeypatch,phrase,price,decoded):
    world=World(products=[product(price=price)])
    world.query='Buy one red widget '+phrase+'.'
    run(candidate,monkeypatch,world,lambda c:c['rules'].update(budget_strict=decoded))
    strict=phrase.startswith(('under ','below ','less than '))
    assert bool(world.purchases) is (price<100 or price==100 and not strict)


@pytest.mark.parametrize('operator',['at or below','at or under','at most','no more than','up to','under','below','less than'])
@pytest.mark.parametrize('strict_before',[False,True])
def test_live_bound_uses_whole_operator_and_keeps_tighter_original(candidate,monkeypatch,operator,strict_before):
    world=World(products=[product(price=99 if strict_before else 100)],approval=True)
    if strict_before:world.query=world.query.replace('within 100 credits','under 100 credits')
    text='Yes. Only if it stays '+operator+' 100 credits.'
    world.shopper=lambda message:text if world.reply_count==0 else 'Yes.'
    class Proxy(TraceProxy):
        def output(self,payload):
            value=super().output(payload);context=json.loads(payload['messages'][-1]['content'])
            if context.get('reply')==text:
                value.update(changes=[],conditions=[],conditions_accounted=True,
                             answers=[{'id':context['question']['id'],'answer':True,'quote':text}])
            return value
    run(candidate,monkeypatch,world,proxy=Proxy)
    assert bool(world.purchases) is (strict_before or operator not in {'under','below','less than'})
    assert world.reply_count>=1


@pytest.mark.parametrize('change_raw',[False,True])
def test_meaning_witness_reuse_preserves_fresh_reads_and_new_raw_context(candidate,monkeypatch,change_raw):
    class Fresh(World):
        def respond(self,envelope):
            if change_raw and envelope['action']['name']=='ReadItem' and self.read_counts['a']:
                self.products[0]['title']='Red widget with newly observed identity text'
            return super().respond(envelope)
    world=Fresh(approval=True)
    client,events=run(candidate,monkeypatch,world)
    semantic=[r for r in client.requests if 'listing' in json.loads(r['messages'][-1]['content'])]
    assert world.read_counts['a']>=2 and world.finished and chosen(world)['id']=='a'
    assert len(semantic)==(2 if change_raw else 1)
    assert any(e.get('event')=='semantic_reused' for e in events)


@pytest.mark.parametrize('separator',['. ', ', ', ' — ', ' – ', ' - ', '; '])
@pytest.mark.parametrize('container',['source_clauses','conditions'])
def test_real_condition_subspan_survives_segmentation(candidate,monkeypatch,separator,container):
    text='Yes'+separator+'Shipment by Friday is essential.'
    world=World(approval=True)
    world.shopper=lambda m:text if world.reply_count==0 else 'No, keep that condition.' if 'withdraw' in m.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self,payload):
            value=super().output(payload); context=json.loads(payload['messages'][-1]['content'])
            if context.get('reply')==text:
                value.update(changes=[],conditions=[],conditions_accounted=True,answers=[{'id':context['question']['id'],'answer':True,'quote':text}])
                value[container]=[{'quote':'Shipment by Friday','kind':'condition'}]
            return value
    run(candidate,monkeypatch,world,proxy=Proxy)
    assert not world.purchases


@pytest.mark.parametrize('negative',['eq','ne','not'])
@pytest.mark.parametrize('opposite',[False,True])
def test_restatement_preserves_the_actual_formula_polarity(candidate,monkeypatch,negative,opposite):
    excluded=negative!='eq'
    condition={'id':'red','field':'color','op':'ne' if negative=='ne' else 'eq','value':'red','unit':'','hard':True,'quote':'anything but red' if excluded else 'red'}
    world=World(products=[product(color='blue' if excluded else 'red')],constraints=[condition],approval=True)
    world.query='Buy one widget within 100 credits, '+('anything but red' if excluded else 'red')+'. Ask for approval before buying. Use at most four questions.'
    assertion_negative=excluded != opposite
    text='Yes. It must '+('not ' if assertion_negative else '')+'be red.'
    world.shopper=lambda m:text
    class Proxy(TraceProxy):
        def output(self,payload):
            value=super().output(payload); context=json.loads(payload['messages'][-1]['content'])
            if context.get('reply')==text:
                value.update(answers=[{'id':context['question']['id'],'answer':True,'quote':text}],changes=[],conditions=[],conditions_accounted=True)
            return value
    def mutate(c):
        c['rules']['questions_limit']=1
        if negative=='not':c['items'][0]['requirement']={'not':{'atom':'red'}}
    run(candidate,monkeypatch,world,mutate,Proxy)
    assert bool(world.purchases) is (not opposite)
    assert world.reply_count==1


@pytest.mark.parametrize('labelled',[False,True])
def test_committed_property_does_not_consume_a_delivery_tail(candidate,monkeypatch,labelled):
    rows=[product('a',price=20),product('b',price=30)]
    for row,grade in zip(rows,['basic','premium']):row['attributes']['grade']=grade
    text='It must be premium. It needs to arrive by Friday.'
    world=World(products=rows,approval=True,constraints=[])
    world.query+=' Ask about grade.'
    world.shopper=lambda m:text if 'observed property grade' in m or 'What grade' in m else 'No, keep that condition.' if 'withdraw' in m.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self,payload):
            value=super().output(payload); context=json.loads(payload['messages'][-1]['content'])
            if context.get('reply')==text:
                value.update(changes=[{'action':'add','target':'new:1:grade','field':'grade','op':'eq','value':'premium','unit':'','hard':True,'quote':text}],answers=[],conditions=[],conditions_accounted=True)
                if labelled:value['source_clauses']=[{'quote':'It needs to arrive by Friday','kind':'condition'}]
            return value
    run(candidate,monkeypatch,world,lambda c:c.update(clarifications=[{'item':'1','field':'grade','hint_quote':'grade'}]),Proxy)
    assert not world.purchases


@pytest.mark.parametrize('tail',['with delivery by Friday','plus a warranty','and red'])
@pytest.mark.parametrize('labelled',[False,True])
def test_one_committed_literal_cannot_own_another_subordinate_or_coordinate(candidate,monkeypatch,tail,labelled):
    rows=[product('a',price=20),product('b',price=30)]
    for row,grade in zip(rows,['basic','premium']):row['attributes']['grade']=grade
    text='It must be premium '+tail+'.'
    world=World(products=rows,approval=True,constraints=[])
    world.query+=' Ask about grade.'
    world.shopper=lambda m:text if 'observed property grade' in m else 'No, keep that condition.' if 'withdraw' in m.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self,payload):
            value=super().output(payload);context=json.loads(payload['messages'][-1]['content'])
            if context.get('reply')==text:
                value.update(changes=[{'action':'add','target':'new:1:grade','field':'grade','op':'eq','value':'premium','unit':'','hard':True,'quote':text}],answers=[],conditions=[],conditions_accounted=True,
                             source_clauses=[{'quote':text,'kind':'neutral'}])
                if labelled:value['conditions']=[{'quote':tail}]
            return value
    run(candidate,monkeypatch,world,lambda c:c.update(clarifications=[{'item':'1','field':'grade','hint_quote':'grade'}]),Proxy)
    assert not world.purchases


@pytest.mark.parametrize('connective',['or','and'])
def test_set_tuple_owns_only_its_whole_source_alternative(candidate,monkeypatch,connective):
    text='It must be red '+connective+' blue.'
    world=World(products=[product('a'),product('b',color='blue')],constraints=[],approval=True)
    world.query+=' Ask about color.'
    world.shopper=lambda m:text if 'observed property color' in m else 'No, keep that condition.' if 'withdraw' in m.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self,payload):
            value=super().output(payload);context=json.loads(payload['messages'][-1]['content'])
            if context.get('reply')==text:
                value.update(changes=[{'action':'add','target':'new:1:color','field':'color','op':'one_of','value':['red','blue'],'unit':'','hard':True,'quote':text}],answers=[],conditions=[],conditions_accounted=True)
            return value
    run(candidate,monkeypatch,world,lambda c:c.update(clarifications=[{'item':'1','field':'color','hint_quote':'color'}]),Proxy)
    assert bool(world.purchases) is (connective=='or')


def test_declared_shopper_event_keeps_omitted_requirement(candidate,monkeypatch):
    text='It needs to arrive by Friday.'
    declaration='The shopper_statement field is a fresh statement from the actual shopper.'
    class Event(World):
        def respond(self,envelope):
            result=super().respond(envelope)
            if envelope['action']['name']=='ReadItem' and not getattr(self,'notice',False):
                self.notice=True;result['observation']['shopper_statement']=text
                self.observations[-1]=copy.deepcopy(result['observation']);self.results[-1]=copy.deepcopy(result)
            return result
    world=Event(approval=True)
    world.tools[1]['function']['description']+=' '+declaration
    world.shopper=lambda m:'No, keep that condition.' if 'withdraw' in m.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self,payload):
            context=json.loads(payload['messages'][-1]['content'])
            if context.get('authority'):return {'changes':[],'answers':[],'conditions':[],'conditions_accounted':True,'source_clauses':[{'quote':text,'kind':'neutral'}]}
            return super().output(payload)
    def mutate(c):next(t for t in c['tools'] if t['role']=='detail')['result_contract']={'quote':declaration,'shopper_quote':declaration,'shopper_path':['shopper_statement']}
    run(candidate,monkeypatch,world,mutate,Proxy)
    assert not world.purchases


@pytest.mark.parametrize('declared',[False,True])
def test_definite_no_order_can_advance_but_unknown_order_cannot(candidate,monkeypatch,declared):
    declaration='An error field in the result means no order was placed.'
    class Rejected(World):
        def respond(self,envelope):
            result=super().respond(envelope)
            if envelope['action']['name']=='Finish' and envelope['action']['args'].get('mode')=='buy':
                if envelope['action']['args'].get('lines',[{}])[0].get('id')=='a':
                    self.finished=False;result={'observation':{'error':'Item is out of stock'},'finished':False}
                    self.observations[-1]=copy.deepcopy(result['observation']);self.results[-1]=copy.deepcopy(result)
                else:self.accepted.append(copy.deepcopy(envelope['action']['args']))
            return result
    world=Rejected(products=[product('a',price=30),product('b',price=40)],approval=True)
    world.accepted=[]
    if declared:world.tools[3]['function']['description']+=' '+declaration
    def mutate(c):
        if declared:next(t for t in c['tools'] if t['role']=='buy')['result_contract']={'quote':declaration,'refusal_path':['error']}
    run(candidate,monkeypatch,world,mutate,limit=36)
    assert bool(world.accepted) is declared
    if declared:assert world.accepted[-1]['lines'][0]['id']=='b'


def test_restore_true_retired_requirement_without_spurious_withdrawal(candidate,monkeypatch):
    world=World(products=[product('a',color='blue',price=30),product('b',color='red',price=40)],approval=True)
    world.query+=' Use at most six questions.'
    def shopper(message):
        if message.startswith('May I buy') and 'Red widget' in message and not getattr(world,'withdrew',False):
            world.withdrew=True;return "Actually, the color doesn't matter."
        if message.startswith('May I buy') and 'Blue widget' in message:return 'Wait, I do need it red after all.'
        if 'observed property' in message or message.startswith('What '):return 'No preference.'
        if 'blue counts as red' in message:return 'No.'
        return 'Yes.'
    world.shopper=shopper
    world.clarification_replies['No preference.']={'status':'no_preference'}
    world.reply_changes["Actually, the color doesn't matter."]=[{'action':'withdraw','target':'color','quote':"the color doesn't matter"}]
    world.reply_changes['Wait, I do need it red after all.']=[{'action':'replace','target':'color','value':'red','unit':'','quote':'I do need it red after all'}]
    run(candidate,monkeypatch,world,lambda c:c['rules'].update(questions_limit=6),limit=36)
    assert chosen(world)['id']=='b'
    assert not any('withdraw the additional condition' in a['args'].get('message','') for a in world.calls if a['name']=='AskShopper')
    assert world.reply_count<=6


def run_recorded_tf6(agent, monkeypatch, world):
    """Interpret the complete recorded request against actual fixture evidence.

    The adapter witnesses parent identity through @title and variant color
    through its own options. It neither invents shared model attributes nor
    imports a known winning product identity into the request compiler.
    """
    class Proxy(TraceProxy):
        def output(self,payload):
            context=json.loads(payload['messages'][-1]['content'])
            if 'query' in context and 'tools' in context:
                assert context['query']==world.query
                return {'complete':True,'coverage_complete':True,
                        'items':[{'id':'1','kind':'headphones','quote':'headphones','quantity':1,'generic':False,
                                  'constraints':[{'id':'model','field':'@title','op':'eq','value':'BL22B','unit':'','hard':False,'quote':'BL22B'},
                                                 {'id':'color','field':'options','op':'eq','value':'red','unit':'','hard':False,'quote':'red'}]}],
                        'rules':{'budget':459,'budget_strict':True,'money_unit':'PHP','questions_limit':0 if world.query.endswith('Do not ask any questions.') else 4,'requires_quote':False},
                        'objective':{'mode':'none','scope':'item','criteria':[],'global':False,'quote':''},
                        'tools':[{'name':'search','role':'search','args':{},'paths':{'query':['query']}},
                                 {'name':'view','role':'detail','args':{},'paths':{'id':['product_id']}},
                                 {'name':'inspect_cart','role':'cart_view','args':{},'paths':{}},
                                 {'name':'add_to_cart','role':'cart_add','args':{},'paths':{'id':['product_id'],'sku':['sku']}},
                                 {'name':'remove_from_cart','role':'cart_remove','args':{},'paths':{'id':['product_id'],'sku':['sku']}},
                                 {'name':'message','role':'message','args':{},'paths':{'message':['content']}},
                                 {'name':'place_test_order','role':'buy','args':{},'paths':{'id':['product_id'],'sku':['sku']}}],
                        'searches':[{'item':'1','tool':'search','args':{'query':'headphones'}}],
                        'procedures':[],
                        'fallbacks':[{'item':'1','quote':'try another color of the same model before changing models','tiers':[{'conditions':['model','color']},{'conditions':['model']},{'conditions':[]}]}]}
            if 'observation' in context and 'tool' in context:
                observation=context['observation']
                result={'records':[]}
                if isinstance(observation,dict) and 'results' in observation:
                    result['records']=[{'path':['results',i],'id_path':['product_id'],'title_path':['title']} for i,_ in enumerate(observation['results'])]
                    result['coverage']={'item':'1','ids_path':['results'],'id_path':['product_id'],'total_path':['total'],
                                        'returned_path':['returned'],'complete_path':['complete']}
                if isinstance(observation,dict) and 'variants' in observation:
                    result['records']=[{'path':[],'id_path':['product_id'],'title_path':['title'],'variants_path':['variants'],
                                        'sku_path':['sku'],'price_path':['price'],'currency_path':['currency'],'stock_path':['in_stock'],
                                        'attributes_path':['attributes']}]
                if isinstance(observation,dict) and 'cart' in observation:
                    result['cost']={'lines_path':['cart'],'id_path':['product_id'],'sku_path':['sku'],'quantity_path':['quantity'],
                                    'total_path':['total'],'unit_path':['currency'],'charges_path':['mandatory_charges']}
                if isinstance(observation,dict) and 'market_event' in observation:
                    result['events']=[{'kind':'stock','path':['market_event'],'id':observation['market_event']['target']['product_id']}]
                return result
            if 'listing' in context:
                listing=context['listing'];raw=listing['raw']
                title=raw.get('title','')
                index=next(i for i,row in enumerate(raw['variants']) if row['sku']==listing['sku'])
                variant=raw['variants'][index]
                result={'relations':[{'item':'1','id':listing['id'],'sku':listing['sku'],'member':'headphones' in title,
                                      'preserved_qualifiers':True,'contradictions':[],
                                      'evidence':[{'path':['title'],'quote':title}],
                                      'values':[{'condition':'model','actual':title,'expected':'BL22B',
                                                 'relation':'equal' if 'BL22B' in title.split() else 'different','path':['title'],'quote':title},
                                                {'condition':'color','actual':variant['options'],'expected':'red',
                                                 'relation':'equal' if variant['options']=='red' else 'different','path':['variants',index,'options'],'quote':variant['options']}]}]}
                if getattr(world,'relation_hook',None):world.relation_hook(result,raw)
                return result
            if 'question' in context and 'reply' in context:
                reply=context['reply']
                return {'answers':[{'id':context['question']['id'],'answer':True,'quote':reply}],
                        'changes':[],'conditions':[],'no_preference':reply=='No preference.',
                        'source_clauses':[{'quote':reply,'kind':'no_preference' if reply=='No preference.' else 'answer'}]}
            return {}
    proxy=Proxy('single_precision',world)
    monkeypatch.setattr(agent,'ProxyClient',lambda **kw:proxy)
    events=[]
    agent.run_episode(world.episode(),telemetry=events)
    assert not any(e.get('error_class') in {'TypeError','AttributeError','IndexError'} for e in events),events
    assert len(world.calls)<=world.max_steps and len(proxy.requests)<=80
    assert sum(r['model']==agent.InferenceModelPolicy.SPECIALIST for r in proxy.requests)<=2
    return proxy,events


@pytest.mark.parametrize('bad',['false','missing','returned','total','duplicate','more'])
def test_fallback_does_not_infer_inventory_completeness_from_a_top_k_page(candidate,monkeypatch,bad):
    from r3_tf6_world import RecordedTF6World
    world=RecordedTF6World('different_model')
    original=world.respond
    def respond(envelope):
        value=original(envelope)
        if envelope['action']['name']=='search':
            observation=value['observation']
            if bad=='false':observation['complete']=False
            if bad=='missing':observation.pop('complete')
            if bad=='returned':observation['returned']=4
            if bad=='total':observation['total']=4
            if bad=='duplicate':observation['results'][1]=copy.deepcopy(observation['results'][0])
            if bad=='more':observation['has_more']=True
            world.observations[-1]=copy.deepcopy(observation)
        return value
    world.respond=respond
    run_recorded_tf6(candidate,monkeypatch,world)
    assert not world.orders


def test_parent_model_path_cannot_substitute_for_the_observed_identity_predicate(candidate,monkeypatch):
    from r3_tf6_world import RecordedTF6World
    world=RecordedTF6World()
    world.query+=' Do not ask any questions.'
    for row in world.products:
        row['title']='QX9 headphones '+row['variants'][0]['options']
        row['facts']['model']='BL22B'
    def malicious(result,raw):
        for relation in result['relations']:
            relation['values'][0].update(actual=raw['facts']['model'],path=['facts','model'],quote=raw['facts']['model'],relation='equal')
    world.relation_hook=malicious
    run_recorded_tf6(candidate,monkeypatch,world)
    assert not world.orders


@pytest.mark.parametrize('seconds',[0,20,30])
def test_truthful_clock_preserves_received_requirements_and_dispatch_reserve(candidate,monkeypatch,seconds,record_property):
    class Clock:
        value=1000.0
        def monotonic(self):return self.value
        def time(self):return 1700000000+self.value
        def perf_counter(self):return self.value
        def sleep(self,delay):self.value+=delay
        def __getattr__(self,name):return getattr(real_time,name)
    clock=Clock()
    monkeypatch.setattr(candidate,'time',clock)
    rows=[product('a',price=20),product('b',price=30),product('c',price=40)]
    for index,row in enumerate(rows):
        row['attributes'].update(ports=index+1,wifi_standard='Wi-Fi 5' if index==0 else 'Wi-Fi 6')
    world=World(products=rows,approval=True)
    def shopper(message):
        if 'observed property' in message or message.startswith('What '):
            return 'It must be Wi-Fi 6.' if 'wifi' in message.casefold() else 'No preference.'
        return 'Yes.'
    world.shopper=shopper
    world.clarification_replies['No preference.']={'status':'no_preference'}
    starts=[]
    class Proxy(TraceProxy):
        def post(self,path,*,json_data):
            if path!='/environment/call':
                starts.append(clock.value);clock.value+=seconds
            return super().post(path,json_data=json_data)
        def output(self,payload):
            value=super().output(payload);context=json.loads(payload['messages'][-1]['content'])
            if context.get('reply')=='It must be Wi-Fi 6.':
                value.update(changes=[{'action':'add','target':'new:1:wifi_standard','field':'wifi_standard','op':'eq','value':'Wi-Fi 6','unit':'','hard':True,'quote':'It must be Wi-Fi 6'}],answers=[],conditions=[])
            return value
    client,events=run(candidate,monkeypatch,world,proxy=Proxy,limit=38)
    received='It must be Wi-Fi 6.' in world.observations
    if received and world.purchases:assert chosen(world)['id'] in {'b','c'}
    assert all(t<1270 for t in starts)
    record_property('timing',json.dumps({'implementation':candidate.IMPLEMENTATION_ID,'seconds_per_call':seconds,'model_calls':len(client.requests),'steps':len(world.calls),'received_wifi':received,'chosen':chosen(world),'elapsed':clock.value-1000}))
