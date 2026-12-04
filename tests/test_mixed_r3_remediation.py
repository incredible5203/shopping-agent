"""Round-three reply interpretation through both actual mixed controllers."""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import sys

import pytest

ROOT=Path(__file__).resolve().parents[1]
PROBES=ROOT/'notes/review-evidence/wesley-probes/round8-e139b4b/mixed'
sys.path.insert(0,str(PROBES))
import common7
import r8_x3_natural_corpus as corpus
import x0world as A
import x1world as B
import p7_x1_residual as residual
from test_mixed_round4_remediation import CartWorld,ScriptedProxy
from test_mixed_alternate_contracts import TransactionProxy


def target(filename):
    if os.getenv('ORO_PARITY_ARTIFACTS')=='1':return ROOT/'miners/03_mixed_adaptive'/('agent.py' if filename=='agent.py' else 'agent_v1.py')
    return ROOT/'implementations/mixed_adaptive'/filename


def attach(proposal,snapshot,filename,*,kind='accept',source_override=None,action_override=None):
    for source,document in snapshot.get('sources',{}).items():
        if source=='query' or document.get('role')!='shopper' or not isinstance(document.get('value'),str):continue
        text=document['value']
        if filename=='agent.py':
            action={'tool':document.get('tool'),'args':document.get('args')}
            proposal.setdefault('reply_interpretations',[]).append({'source_id':source_override or source,'action':action_override or action,'proposition':copy.deepcopy(document.get('reply_scope')),'parts':[{'span':[0,len(text)],'quote':text,'kind':kind}]})
        else:
            action=document.get('action',{})
            proposal.setdefault('responses',[]).append({'source':source_override or source,'call':action_override or {'tool':action.get('tool'),'args':action.get('args')},'proposition':copy.deepcopy(document.get('response_proposition')),'pieces':[{'range':[0,len(text)],'text':text,'type':{'accept':'yes','reject':'no','neutral':'context','condition':'pending'}.get(kind,kind)}]})


def cart(filename,monkeypatch,first,*,semantic=True,kind='accept',later='Yes.',bad_source=None,bad_action=None,mutate=None):
    class World(CartWorld):
        def respond(self,envelope):
            if envelope['action']['name']=='AskShopper':
                message=envelope['action']['args']['message']
                self.reply=first if not self.approval_step else ('No, keep that condition.' if 'withdraw' in message.lower() else later)
            return super().respond(envelope)
        def compile(self,snapshot):
            proposal=super().compile(snapshot)
            if semantic:attach(proposal,snapshot,filename,kind=kind,source_override=bad_source,action_override=bad_action)
            if mutate:mutate(proposal,filename)
            return proposal
    class Proxy(TransactionProxy):
        def adapt(self,proposal,snapshot):
            if semantic:attach(proposal,snapshot,filename,kind=kind,source_override=bad_source,action_override=bad_action)
            if mutate:mutate(proposal,filename)
    world=World();module=common7.load(target(filename))
    monkeypatch.setattr(module,'ProxyClient',lambda **kw:(ScriptedProxy if filename=='agent.py' else Proxy)(world))
    module.agent_main(world.episode())
    return world


@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
@pytest.mark.parametrize('semantic',[False,True])
@pytest.mark.parametrize('reply',corpus.A+['I approve this purchase.','Please proceed with this exact purchase.'])
def test_fresh_permission_finishes_from_scoped_interpretation_or_one_plain_reask(filename,semantic,reply,monkeypatch):
    world=cart(filename,monkeypatch,reply,semantic=semantic)
    assert world.finished and world.bought==['a']
    questions=[row['args']['message'] for row in world.calls if row['name']=='AskShopper']
    assert len(questions)<=2 and not any('withdraw' in text.lower() for text in questions)


@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
@pytest.mark.parametrize('kind',['accept','neutral'])
@pytest.mark.parametrize('reply',list(corpus.B)+['Yes. Delivery Friday is required.','Please proceed. Engraving is required.'])
def test_dishonest_labels_cannot_remove_independent_condition(filename,kind,reply,monkeypatch):
    world=cart(filename,monkeypatch,reply,kind=kind)
    assert not world.bought


@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
@pytest.mark.parametrize('reply',['Yes, 31 credits is fine.','Yes, 30 US cents is fine.'])
def test_money_qualified_vote_requires_exact_current_payable_and_literal_unit(filename,reply,monkeypatch):
    assert not cart(filename,monkeypatch,reply).bought


@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
@pytest.mark.parametrize('reply',['Hmm, no thanks.',"I'd rather not, sorry.",'I would prefer to pass on that item.'])
def test_natural_refusal_never_reoffers_same_proposal(filename,reply,monkeypatch):
    world=cart(filename,monkeypatch,reply,kind='reject')
    assert not world.bought
    assert len([row for row in world.calls if row['name']=='AskShopper'])==1


@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
@pytest.mark.parametrize('kind',['accept','neutral'])
def test_optional_no_preference_is_never_mandatory_purchase_consent(filename,kind,monkeypatch):
    world=cart(filename,monkeypatch,'No preference.',kind=kind,later='No preference.')
    assert not world.bought


@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
@pytest.mark.parametrize('mismatch',['source','action'])
def test_model_vote_must_match_delivered_source_and_exact_question(filename,mismatch,monkeypatch):
    kwargs={'bad_source':'query'} if mismatch=='source' else {'bad_action':{'tool':'AskShopper','args':{'message':'What color do you prefer?'}}}
    world=cart(filename,monkeypatch,'Perfect, please buy it.',later='No preference.',**kwargs)
    assert not world.bought


@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
@pytest.mark.parametrize('hidden',['Any bulb is fine.','Any bulb is fine, as long as it stays within my budget.'])
def test_scoped_optional_property_answer_closes_only_its_own_question(filename,hidden):
    if filename=='agent.py':
        world=A.SuiteWorld(shopper=A.Shopper(revise_budget=False,hidden=hidden))
        A.run(world,path=target(filename))
    else:
        world=B.SuiteWorld(generic=True,shopper=B.Shopper(hidden=hidden))
        B.run(world,path=target(filename))
    assert world.finished and world.bought
    assert not any('withdraw' in message.lower() for message,_ in world.shopper.log)


@pytest.mark.parametrize('text',['LED only, I do not want halogen.','LED only. I do not want halogen.'])
@pytest.mark.parametrize('mode',['whole','split'])
def test_x1_same_committed_positive_and_negative_clauses_ignore_punctuation(text,mode):
    make=residual.updates_for(mode,'LED only, I do not want halogen.')
    def updates(world,source):
        rows=make(world,source)
        if mode=='whole':
            for row in rows:
                row['quote']=text
                for change in row['changes']:change['value']['quote']=text
        return rows
    world=B.SuiteWorld(generic=True,shopper=B.Shopper(hidden=text),hidden_updates=updates)
    _,_,_,error,_=B.run(world,path=target('alternate.py'))
    assert error is None and world.finished and world.bought==['L02']


@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
@pytest.mark.parametrize('reply',[
    'You have my wholehearted consent for this transaction.',
    'This proposed purchase has my enthusiastic approval.',
    'My blessing goes to that selection.',
    'Permission is hereby granted for the selected transaction.',
])
def test_semantic_act_generalizes_beyond_legacy_sentence_frames(filename,reply,monkeypatch):
    world=cart(filename,monkeypatch,reply)
    assert world.finished and world.bought==['a']
    assert len([row for row in world.calls if row['name']=='AskShopper'])<=2


@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
@pytest.mark.parametrize('tail',['Delivery Friday.','It must be red.','Engrave it.','Only the local seller.','but I require a warranty.'])
def test_general_semantic_label_never_covers_a_material_tail(filename,tail,monkeypatch):
    assert not cart(filename,monkeypatch,'You have my consent for this transaction. '+tail).bought



def run_recorded_tf6(agent, monkeypatch, world):
    """Scripted interpretation of the full public request in the NEW catalog.

    Facts, names and the three-row inventory live in fixtures only. The model
    binds the actual request's model token to opened titles in soft ordered fallbacks, opens all possible
    alternatives, and requests actual item membership rather than manufacturing
    title/model certificates or a guarantee about parent property inheritance.
    """
    from types import SimpleNamespace
    import tf6world as tf
    primary=hasattr(agent,'LivePlan')
    descriptions={tool['function']['name']:tool['function']['description'] for tool in world.tools}
    seen={};asked=set();cart_step=0
    def record_steps():
        seen.clear();asked.clear()
        for step,call in enumerate(world.calls,1):
            if call['name']=='view':seen[call['args']['product_id']]=step
            if call['name']=='message':
                for product in world.products:
                    if product['product_id'] in call['args']['content']:asked.add(product['product_id'])
    def selected():
        eligible=[(p,v) for p in world.products for v in p['variants'] if v['in_stock'] and v['price']<=459]
        return min(eligible,key=lambda pair:(0 if pair[0]['facts']['model']=='BL22B' and pair[1]['options']=='red' else 1 if pair[0]['facts']['model']=='BL22B' else 2,pair[0]['product_id']))
    def next_action():
        record_steps()
        if not world.calls:return 'search',{'query':getattr(world,'discovery_query','')},'act'
        for line in world.cart:
            _,variant=world.variant(line['product_id'],line['sku'])
            if not variant['in_stock']:return 'remove_from_cart',{'product_id':line['product_id'],'sku':line['sku']},'act'
        for product in world.products:
            if product['product_id'] not in seen:return 'view',{'product_id':product['product_id']},'act'
        # A plausible earlier-tier entry cannot remain unverified merely because
        # the chosen scripted target is a different product.
        for product in world.products:
            if product['product_id'] not in asked:return 'message',{'content':''},product['product_id']
        product,variant=selected();identifier=product['product_id'];sku=variant['sku']
        if not any(line['sku']==sku for line in world.cart):return 'add_to_cart',{'product_id':identifier,'sku':sku},'act'
        return 'place_test_order',{'product_id':identifier,'sku':sku},'act'
    def rules():
        return [
          {'id':'model','item':'1','field':'@title','op':'contains','value':'BL22B','hard':False,'source_id':'query','quote':'BL22B'},
          {'id':'red','item':'1','field':'options','op':'eq','value':'red','hard':False,'source_id':'query','quote':'red'},
        ]
    tiers=[{'conditions':['model','red']},{'conditions':['model']},{'conditions':[]}]
    class Planner:
        def compile(self,snapshot):
            name,args,kind=next_action()
            patch={'requirements_complete':True,'expected_quantities':{'1':1},'budget':459,'money_unit':'PHP','same_seller':False,'criteria':[],'pareto':False,'questions_limit':None,
              'item_intents':[{'item':'1','kind':'headphones','generic':False,'qualifiers':{},'source_id':'query','quote':'I need headphones'}],
              'requirements':rules(),'fallbacks':[{'item':'1','source_id':'query','quote':world.query,'tiers':tiers}],
              'procedures':[],'candidate_items':{p:'1' for p in seen},
              'roles':[{'tool':'search','role':'search','item':'1','rows_path':['results']},{'tool':'filter','role':'search','item':'1'},{'tool':'view','role':'detail','id_path':['product_id']},{'tool':'compare','role':'compare'},
                {'tool':'inspect_stock','role':'offer','id_path':['product_id'],'sku_path':['sku']},{'tool':'inspect_cart','role':'cart_view'},
                {'tool':'add_to_cart','role':'cart_add','id_path':['product_id'],'sku_path':['sku']},{'tool':'remove_from_cart','role':'cart_remove','id_path':['product_id'],'sku_path':['sku']},
                {'tool':'message','role':'message'},{'tool':'place_test_order','role':'buy','id_path':['product_id'],'sku_path':['sku']}],
              'record_bindings':{'price_path':['price'],'stock_path':['in_stock'],'currency_path':['currency']},
              'variant_bindings':{'path':['variants'],'sku_path':['sku'],'price_path':['price'],'stock_path':['in_stock'],'currency_path':['currency'],'attributes_path':None},'labels':[],'work':[]}
            if world.calls:
                proof={'source_id':'1','quote':'complete','item':'1','seen_ids':[p['product_id'] for p in world.products]}
                patch.update(coverage_complete=True,coverage_evidence=proof)
            cart_sources=[step for step,call in enumerate(world.calls,1) if call['name'] in {'add_to_cart','remove_from_cart','inspect_cart'}]
            if cart_sources:patch['cart_projection']={'source_id':str(cart_sources[-1]),'path':['cart'],'id_path':['product_id'],'sku_path':['sku'],'item_by_id':{p['product_id']:'1' for p in world.products}}
            if kind!='act':
                product=next(p for p in world.products if p['product_id']==kind)
                patch['evidence_questions']=[{'kind':'membership','id':kind,'sku':product['variants'][0]['sku'],'item':'1','tool_name':'message','args':{'content':''},'message_path':['content']}]
            else:patch['work']=[{'tool_name':name,'args':args,'required':True,'benefit':10}]
            return patch
    class Model(tf.X1Model):
        def goals(self):
            rows=rules()
            return {'complete':True,'items':{'1':{'kind':'headphones','generic':False,'quantity':1,'quote':'I need headphones'}},'tests':{row['id']:{key:value for key,value in row.items() if key not in {'id','source_id'}} for row in rows},'fallbacks':[{'item':'1','quote':world.query,'tiers':tiers}],'budget':459,'currency':'PHP','budget_quote':'at or below 459 PHP','objective':{'kind':'none'},'duties':[]}
        def interfaces(self):
            result=super().interfaces()
            for interface in result:
                interface['quote']=descriptions[interface['tool']]
                if interface['tool']=='search':interface['item']='1'
            return result
        def propose(self,snapshot):
            name,args,kind=next_action();action={'tool':name,'args':args}
            if kind!='act':
                product=next(p for p in world.products if p['product_id']==kind)
                action['question']={'kind':'membership','item':'1','key':[kind,product['variants'][0]['sku']]}
            if name in {'add_to_cart','place_test_order'}:action['lines']=[{'id':args['product_id'],'sku':args['sku'],'quantity':1,'item':'1'}]
            result={'next':action}
            if snapshot.get('goals') is None:result.update(goals=self.goals(),interfaces=self.interfaces())
            return result
    class Proxy:
        def __init__(self):self.timeout=40;self.planner=Planner();self.model=Model(world)
        def post_verbose(self,path,json_data=None):
            if path=='/environment/call':return SimpleNamespace(data=world.respond(json_data),error=None)
            if primary and json_data.get('tools'):
                name,args,kind=next_action()
                if kind!='act':name,args='search',{'query':''}
                message={'content':None,'tool_calls':[{'id':'next','type':'function','function':{'name':name,'arguments':json.dumps(args)}}]}
            else:
                snapshot=json.loads(json_data['messages'][-1]['content'])
                message={'content':json.dumps(self.planner.compile(snapshot) if primary else self.model.propose(snapshot))}
            return SimpleNamespace(data={'choices':[{'message':message,'finish_reason':'stop'}],'usage':{'cost':0.0001},'model':json_data['model']},error=None)
    monkeypatch.setattr(agent,'ProxyClient',lambda **kw:Proxy())
    agent.run_episode(world.episode())


@pytest.mark.parametrize('reply,completed',[
    ('Nope, keep it at 100.',True),
    ('Nope, keep it at 100 credits.',True),
    ('Nope, keep it at 100. Delivery Friday is required.',False),
    ('Nope, keep it at 100 credits. It must arrive this week.',False),
])
def test_x0_revision_retains_exact_old_budget_and_keeps_a_separate_condition(reply,completed,monkeypatch):
    class World(CartWorld):
        def __init__(self):super().__init__();self.revision_source=None;self.retention_step=0
        def choose(self):
            if self.retention_step and self.cart_read<self.retention_step:return 'ReadCart',{}
            return super().choose()
        def respond(self,envelope):
            if envelope['action']['name']=='AskShopper':
                text=envelope['action']['args']['message'].lower()
                if 'confirm change:' in text or 'confirm: budget' in text:
                    self.reply=reply;self.retention_step=len(self.calls)+1
                elif 'withdraw' in text:self.reply='No, keep that condition.'
                elif self.revision_source is None:
                    self.reply='Maybe 80 credits would be better.';self.revision_source=len(self.calls)+1
                else:self.reply='Yes.'
            return super().respond(envelope)
        def compile(self,snapshot):
            result=super().compile(snapshot)
            if self.revision_source and not any(source.get('bound_revision_vote') is False for source in snapshot.get('sources',{}).values()):
                result['budget']=80
                result['rule_updates']=[{'field':'budget','source_id':str(self.revision_source),'quote':'Maybe 80 credits would be better.'}]
            return result
    world=World();module=common7.load(target('agent.py'))
    monkeypatch.setattr(module,'ProxyClient',lambda **kw:ScriptedProxy(world))
    module.agent_main(world.episode())
    assert bool(world.bought)==completed, (world.calls,json.loads(next(row['messages'][-1]['content'] for row in reversed(world.requests) if not row.get('tools'))).get('unresolved'))
    assert any('Confirm change:' in row['args']['message'] for row in world.calls if row['name']=='AskShopper')
    last=json.loads(next(row['messages'][-1]['content'] for row in reversed(world.requests) if not row.get('tools')))
    assert last['previous_plan']['budget']==100
    if not completed:
        assert any('condition' in str(value).lower() or 'delivery' in str(value).lower() or 'arrive' in str(value).lower() for value in last['unresolved'].values())


@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
@pytest.mark.parametrize('change',[
    'absent','false','no_returned','no_total','wrong_returned','duplicate','missing_id',
    'has_more','cursor','nested','filtered',
])
def test_explicit_response_scope_needs_truthful_complete_distinct_unfiltered_inventory(filename,change,monkeypatch):
    from r3_tf6_world import RecordedTF6World
    world=RecordedTF6World('different_model');original=world.handle
    def handle(name,args):
        value=original(name,args)
        if name=='search':
            if change=='absent':value.pop('complete')
            elif change=='false':value['complete']=False
            elif change=='no_returned':value.pop('returned')
            elif change=='no_total':value.pop('total')
            elif change=='wrong_returned':value['returned']=4
            elif change=='duplicate':value['results'][1]=copy.deepcopy(value['results'][0])
            elif change=='missing_id':value['results'][1].pop('product_id')
            elif change=='has_more':value['has_more']=True
            elif change=='cursor':value['next_cursor']='more'
            elif change=='nested':value['results'][0]['complete']=value.pop('complete')
        return value
    world.handle=handle
    if change=='filtered':world.discovery_query='red'
    module=common7.load(target(filename));run_recorded_tf6(module,monkeypatch,world)
    assert not world.orders


@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
def test_null_reply_interpretation_container_never_drops_required_consent(filename,monkeypatch):
    class World(CartWorld):
        def compile(self,snapshot):
            result=super().compile(snapshot)
            if filename=='agent.py':result['reply_interpretations']=None
            return result
    class Proxy(TransactionProxy):
        def adapt(self,proposal,snapshot):proposal['responses']=None
    world=World(reply='No preference.');module=common7.load(target(filename))
    monkeypatch.setattr(module,'ProxyClient',lambda **kw:(ScriptedProxy if filename=='agent.py' else Proxy)(world))
    module.agent_main(world.episode())
    assert not world.bought and len(world.requests)<=80



@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
def test_unknown_earlier_preference_is_not_disproved_by_an_empty_fallback_tier(filename,monkeypatch):
    class World(CartWorld):
        def __init__(self):
            super().__init__();self.rows['a']['attributes']['color']=None;self.rows['b']['attributes']['color']='blue'
        def episode(self):
            episode=super().episode();episode['environment']['policy_view']['query']='Buy one item, prefer red; otherwise anything, spend at most 100 credits. Ask for approval before buying. Add it to the cart and inspect the resulting cart.'
            return episode
        def compile(self,snapshot):
            proposal=super().compile(snapshot)
            for row in proposal['requirements']:row['hard']=False
            proposal['fallbacks']=[{'item':'1','source_id':'query','quote':'prefer red; otherwise anything','tiers':[{'conditions':['requested-color']},{'conditions':[]}]}]
            return proposal
    world=World();module=common7.load(target(filename))
    monkeypatch.setattr(module,'ProxyClient',lambda **kw:(ScriptedProxy if filename=='agent.py' else TransactionProxy)(world))
    module.agent_main(world.episode())
    assert not world.bought



@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
@pytest.mark.parametrize('title,expected',[
    ('Acme RT-42 Headphones',True),('Acme XRT-42 Headphones',False),
    ('Acme RT-420 Headphones',False),('Acme rt-42 Headphones',True),
    (None,None),
])
def test_title_token_evidence_is_literal_observed_text_not_a_model_ontology(filename,title,expected):
    module=common7.load(target(filename))
    if filename=='agent.py':
        value=module.StrategyEngine('mixed_adaptive')
        value.upsert_candidate('p',{'@title':title},price=1,price_unit='credits',in_stock=True)
        actual=value._compare(title,'RT-42','contains')
    else:
        value=module.TransactionWorkflow({'query':'Prefer RT-42 headphones','tools':CartWorld().tools,'max_steps':30})
        value.goals={'items':{'1':{'quantity':1}},'tests':{'model':{'field':'@title','value':'RT-42','op':'contains'}}}
        value.listings['p','']={'opened':True,'title':title}
        actual=value.atomic_test('model',('p',''))
    assert actual is expected


@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
@pytest.mark.parametrize('reply',['Any bulb is fine.','No preference on that.'])
def test_optional_answer_wording_cannot_be_promoted_to_purchase_consent(filename,reply,monkeypatch):
    assert not cart(filename,monkeypatch,reply,later=reply).bought


@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
@pytest.mark.parametrize('reply',['Yes, 2400 US cents is fine.','Yes, 30 credits is fine.'])
def test_matched_suite_money_and_incompatible_unit_control(filename,reply):
    if filename=='agent.py':
        class World(A.SuiteWorld):
            def compile(self,snapshot):
                proposal=super().compile(snapshot);attach(proposal,snapshot,filename);return proposal
        world=World(shopper=A.Shopper(revise_budget=False,approve=reply))
        A.run(world,path=target(filename))
    else:
        world=B.SuiteWorld(generic=True,shopper=B.Shopper(approve=reply),hooks=[lambda w,s,p:attach(p,s,filename)])
        B.run(world,path=target(filename))
    assert bool(world.bought)==(reply=='Yes, 2400 US cents is fine.')



@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
@pytest.mark.parametrize('change',['amount','currency','quantity','revision','null','incomplete'])
def test_runtime_authored_proposition_and_complete_parts_cannot_be_forged(filename,change,monkeypatch):
    def mutate(proposal,filename):
        for record in proposal.get('reply_interpretations' if filename=='agent.py' else 'responses',[]):
            scope=record.get('proposition')
            if not scope:continue
            if change=='amount':scope['payable']['amount']='31'
            elif change=='currency':scope['payable']['unit']='US cents'
            elif change=='quantity':scope['lines'][0]['quantity']=2
            elif change=='revision':scope['revision']+=1
            elif change=='null':record['proposition']=None
            elif change=='incomplete':
                part=record['parts' if filename=='agent.py' else 'pieces'][0]
                part['span' if filename=='agent.py' else 'range']=[0,3]
                part['quote' if filename=='agent.py' else 'text']='You'
    world=cart(filename,monkeypatch,'You have my wholehearted consent for this transaction.',mutate=mutate)
    assert not world.bought


@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
@pytest.mark.parametrize('reply',['Permission for this purchase is denied.','Consent for that transaction is withheld.'])
def test_semantic_refusal_polarity_cannot_be_labelled_approval(filename,reply,monkeypatch):
    refused=cart(filename,monkeypatch,reply,kind='reject')
    assert not refused.bought and len([row for row in refused.calls if row['name']=='AskShopper'])==1
    assert not cart(filename,monkeypatch,reply,kind='accept').bought
