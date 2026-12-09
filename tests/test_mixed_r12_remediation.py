"""R12 native MIXED safety/liveness repairs; no provider or network calls."""
from __future__ import annotations
import ast
import copy
import json
from pathlib import Path
import subprocess
from types import SimpleNamespace
import pytest
from test_mixed_r3_remediation import target
from test_mixed_r4_remediation import P
from test_mixed_r8_remediation import PAIRS
from test_mixed_r11_remediation import kevin_modules, load
from test_mixed_specialization_common import money_episode

ROOT=Path(__file__).resolve().parents[1]

@pytest.mark.parametrize('kind',['stock','price','quantity','unchanged','wrong_target'])
def test_added_only_mutation_uses_action_bound_current_offer_without_approval(monkeypatch,kind):
    common,model,worlds=kevin_modules(monkeypatch)
    class World(worlds.RealTF6World):
        def handle(self,name,args):
            value=super().handle(name,args)
            if name=='add_to_cart' and args.get('sku')=='h1-r':
                row=self.variant('h1','h1-r')[1]
                if kind=='stock':row['in_stock']=False
                if kind=='price':row['price']=499.0
                if kind=='quantity':row['in_stock']=0
                value={'added':dict(value['added'],price=row['price'],in_stock=row['in_stock'])}
                if kind=='wrong_target':value={'added':dict(value['added'],product_id='unrelated',price=1,in_stock=True)}
            return value
    class Planner(model.IdealModel):
        def propose(self,snapshot,request):
            proposal=super().propose(snapshot,request)
            if any(row.get('effect')=='cart_insert' for row in snapshot['sources'].values()) and snapshot['actual_cart'] is None:
                proposal['next']={'tool':'inspect_cart','args':{}}
            return proposal
    module=common.load();world=World('normal');common.run(module,world,Planner(world,'plain'))
    if kind in {'stock','price','quantity'}:assert 'h1-r' not in world.orders,(world.calls,world.orders)
    else:assert world.orders==['h1-r'],world.calls
    state=module._captured[-1]
    assert state.cart_offer_floors[('h1','h1-r')]>0

@pytest.mark.parametrize('malformed',[None,[],42,'not a message'])
@pytest.mark.parametrize('thinking',[False,True])
def test_malformed_receipt_is_accounted_and_nonexecuting_before_quarantine(monkeypatch,malformed,thinking):
    module=load('alternate.py');policies=[];original=module.InferenceModelPolicy.__init__
    def init(self):original(self);policies.append(self)
    monkeypatch.setattr(module.InferenceModelPolicy,'__init__',init)
    monkeypatch.setenv('ORO_MINER_MODEL_PIN',module.InferenceModelPolicy.LIGHT)
    class Proxy:
        timeout=40
        def __init__(self):self.requests=[]
        def post_verbose(self,path,*,json_data):
            assert path=='/inference/chat/completions'
            self.requests.append(json_data)
            return SimpleNamespace(error=None,data={'model':json_data['model'],'usage':{'cost':.001,'completion_tokens_details':{'reasoning_tokens':int(thinking)}},'choices':[{'message':copy.deepcopy(malformed)}]})
    proxy=Proxy();monkeypatch.setattr(module,'ProxyClient',lambda **kw:proxy)
    assert not module.run_episode(P.CartWorld().episode())
    policy=policies[-1]
    assert policy.cost==module.Decimal('.001')*len(proxy.requests)
    assert bool(policy.disabled) is thinking
    if thinking:assert len(proxy.requests)==1

@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('answer,price,expected',[
    ('at most 32 credits',31,True),('at least 29 credits and at most 31 credits',29,True),
    ('at least 30 credits and at most 31 credits',31,True),('at most 29 credits',30,False),
    ('at least 32 credits and at most 31 credits',31,False),('at most 32 tokens',31,False),
    ('at most 32 credits and include a cable',31,False),('Yes.',29,False),
])
@pytest.mark.parametrize('metadata',[False,True])
def test_registered_approximate_target_allows_precise_new_bound_not_unowned_tail(filename,name,answer,price,expected,metadata,monkeypatch):
    world,questions,state=money_episode(filename,name,monkeypatch,answer,price=price,claim=metadata,phrase='around 30 credits',cap=30)
    assert bool(world.bought) is expected,(world.calls,questions)
    assert questions and 'spending relation' in questions[0][0]
    if expected:assert len(questions)==2 and questions[-1][0].startswith('May I buy')

@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('envelope',[
    lambda r:{'reply':r,'error':None,'sent':True},lambda r:{'reply':r,'status':'delivered'},
    lambda r:{'message':{'from':'shopper','text':r}},lambda r:{'replies':[r]},
    lambda r:{'role':'user','content':r},lambda r:{'sent':True,'reply':r,'questions_used':1},
    lambda r:{'shopper_reply':r},lambda r:{'answer':r,'from':'user'},
])
def test_unique_shopper_reply_envelope_has_typed_metadata_not_new_conditions(filename,name,envelope,monkeypatch):
    class World(P.CartWorld):
        def respond(self,call):
            result=super().respond(call)
            if call['action']['name']=='AskShopper':result['observation']=envelope(result['observation'])
            return result
    world=World();module=load(filename);monkeypatch.setattr(module,'ProxyClient',lambda **kw:(P.ScriptedProxy if name=='X0' else P.TransactionProxy)(world));module.agent_main(world.episode())
    assert world.bought==['a'],world.calls

@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('result',[{'reply':'Yes.','status':'failed'},{'reply':'Yes.','condition':'Only green.'},{'reply':'Yes.','answer':'No.'},{'replies':['Yes.','No.']},{'sent':True},{'reply':'Yes.','error':'not delivered'},{'reply':'Yes.','questions_used':True}])
def test_conflicting_unowned_error_or_ack_envelopes_never_approve(filename,name,result,monkeypatch):
    class World(P.CartWorld):
        def respond(self,call):
            value=super().respond(call)
            if call['action']['name']=='AskShopper':value['observation']=copy.deepcopy(result)
            return value
    world=World();module=load(filename);monkeypatch.setattr(module,'ProxyClient',lambda **kw:(P.ScriptedProxy if name=='X0' else P.TransactionProxy)(world));module.agent_main(world.episode())
    assert not world.bought,world.calls

@pytest.mark.parametrize('description',['Add an item to cart.','Adds the chosen SKU to the shopping cart.','Put a variant in your basket.','Add one SKU to the cart.'])
def test_x0_single_unit_semantics_cover_full_singular_declaration(description):
    module=load('agent.py');state=module.LivePlan.__new__(module.LivePlan);state.tools={'A':{'function':{'description':description,'parameters':{'properties':{'id':{'type':'string'}}}}}}
    assert state.single_unit_operation('A')

@pytest.mark.parametrize('description',['Add one item to cart, except two items are added on weekends.','Add a variant to the cart (two units).','Add a variant to the cart unless quantity changes.','Add products to the cart.'])
def test_x0_quantity_absence_or_first_clause_does_not_prove_single_unit(description):
    module=load('agent.py');state=module.LivePlan.__new__(module.LivePlan);state.tools={'A':{'function':{'description':description,'parameters':{'properties':{}}}}}
    assert not state.single_unit_operation('A')

@pytest.mark.parametrize('field',['fallbacks','relations','choice_groups','criteria','procedures','clarification_candidates'])
def test_x0_null_optional_patch_is_omission_not_commitment_erasure(field):
    module=load('agent.py');state=module.LivePlan.__new__(module.LivePlan);state.request_compiled=True
    cleaned,_=state.clean_advisory({field:None,'requirements_complete':True})
    assert field not in cleaned and cleaned['requirements_complete'] is True

@pytest.mark.parametrize('filename,methods',[('agent.py',['InferenceModelPolicy','schedule_observed_question']),('alternate.py',['InferenceModelPolicy','choose_action','progress'])])
def test_fixed_native_specialization_and_model_policy_asts_are_preserved(filename,methods):
    before=ast.parse(subprocess.check_output(['git','show','690fe2a:implementations/mixed_adaptive/'+filename],cwd=ROOT,text=True));after=ast.parse(target(filename).read_text())
    for name in methods:
        find=lambda tree:next(x for x in ast.walk(tree) if isinstance(x,(ast.ClassDef,ast.FunctionDef)) and x.name==name)
        # R18 plan section 5: only InferenceModelPolicy of a source authorised in model-policy-deltas.json may change
        # (checkpoint.py reports it); the native specialisation methods stay exactly preserved.
        authorised=name=='InferenceModelPolicy' and 'implementations/mixed_adaptive/'+filename in json.loads((ROOT/'notes/six-candidate-r18-remediation/model-policy-deltas.json').read_text())['authorized_sources']
        # R19 plan decision D2 (user, December 8, 2026): X0's protected question scheduler is opened; another engine's
        # native method changes only through its own mechanism when a measurement shows the need. Either change is
        # accepted only as the exact current AST recorded in the R19 native-method-deltas.json.
        deltas=ROOT/'notes/six-candidate-r19-remediation/native-method-deltas.json'
        recorded={row['after_ast_sha256'] for row in (json.loads(deltas.read_text())['deltas'] if deltas.is_file() else [])
                  if row['source']=='implementations/mixed_adaptive/'+filename and row['method'].rsplit('.',1)[-1]==name}
        authorised=authorised or __import__('hashlib').sha256(ast.dump(find(after),include_attributes=False).encode()).hexdigest() in recorded
        assert authorised or ast.dump(find(before),include_attributes=False)==ast.dump(find(after),include_attributes=False)
    assert len(target(filename).read_bytes())<900000

@pytest.mark.parametrize('late,steps,expected',[(False,7,'h1-r'),(False,8,'h1-r'),(True,11,'h2-b'),(True,12,'h2-b')])
def test_x1_real_small_budget_chain_replaces_declined_redundant_read(monkeypatch,late,steps,expected):
    common,model,worlds=kevin_modules(monkeypatch)
    class World(worlds.RealTF6World):
        def handle(self,name,args):
            value=super().handle(name,args)
            if late and name in {'search','filter'} and not any(row['name']=='add_to_cart' for row in self.calls):value['results']=[row for row in value['results'] if row['product_id']=='h1']
            return value
    module=common.load();world=World('stockout' if late else 'normal',max_steps=steps)
    common.run(module,world,model.IdealModel(world,'plain'))
    assert world.orders==[expected],(world.calls,module._captured[-1].diagnostics)
    assert len(world.calls)<=steps

@pytest.mark.parametrize('filename,name',PAIRS)
def test_registered_withdrawal_accepts_complete_natural_no_new_condition_explanation_only(filename,name,monkeypatch):
    first='Good pick, buy that one.';questions=[];log={}
    classify=lambda text,document:[(text,'accept')]
    class World(P.CartWorld):
        def compile(self,snapshot):
            value=super().compile(snapshot)
            if name=='X0':P.attach(value,snapshot,name,classify,log)
            return value
        def respond(self,envelope):
            ask=envelope['action']['name']=='AskShopper'
            if ask:
                message=envelope['action']['args']['message']
                self.reply=first if not questions else 'Yes.' if message.startswith('May I buy') else 'It just answers your question: yes, please buy it. Nothing else.'
                questions.append(message)
            value=super().respond(envelope)
            if ask and not message.startswith('May I buy'):self.approved=None
            return value
    class Proxy(P.TransactionProxy):
        def adapt(self,proposal,snapshot):P.attach(proposal,snapshot,name,classify,log)
    world=World();module=load(filename);monkeypatch.setattr(module,'ProxyClient',lambda **kw:(P.ScriptedProxy if name=='X0' else Proxy)(world));module.agent_main(world.episode())
    assert world.bought==['a'] and len(questions)==3,(world.calls,questions)
    assert 'withdraw exactly these unresolved arguments' in questions[1]
    assert questions[-1].startswith('May I buy')

@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('case,expected',[('selected_loss',True),('global',False),('forged_global_trigger',False),('visible_preferred',False),('no_actual_loss',False)])
def test_source_typed_selected_offer_loss_does_not_assert_global_tier_exhaustion(filename,name,case,expected,monkeypatch):
    selected='If that exact offer disappears'
    conditional=selected if case!='forged_global_trigger' else 'If no red offers remain anywhere'
    query='Buy one item, spend at most 100 credits. I prefer red. '+conditional+', try another colour. Ask for approval before buying. Add it to the cart and inspect the resulting cart.'
    class World(P.CartWorld):
        def __init__(self):
            super().__init__('cart_stockout');self.rows['b']['attributes']['color']='blue'
            if case=='visible_preferred':self.rows['c']=dict(copy.deepcopy(self.rows['a']),id='c',price=45)
            self.tools[1]['function']['description']='Search the catalog. Returns up to 10 items.'
        def episode(self):
            value=super().episode();value['environment']['policy_view']['query']=query;return value
        def compile(self,snapshot):
            patch=super().compile(snapshot)
            for row in patch['requirements']:row['hard']=False
            fallback={'item':'1','source_id':'query','quote':query,'tiers':[{'conditions':[patch['requirements'][0]['id']]},{'conditions':[]}]}
            if case!='global':fallback['trigger']={'kind':'selected_offer_loss','source_id':'query','quote':conditional,'from_tier':0,'to_tier':1}
            patch['fallbacks']=[fallback]
            return patch
        def respond(self,envelope):
            value=super().respond(envelope)
            if case=='no_actual_loss' and envelope['action']['name']=='AddToCart' and envelope['action']['args']['id']=='a':
                self.rows['a']['in_stock']=5;self.known['a']['in_stock']=5;value['observation'].pop('market_event',None)
                # Force the fixture planner toward b without forging runtime
                # product proof; its attempted lower tier must be rejected.
                self.known['a']['price']=150
            return value
    world=World();module=load(filename);monkeypatch.setattr(module,'ProxyClient',lambda **kw:(P.ScriptedProxy if name=='X0' else P.TransactionProxy)(world));module.agent_main(world.episode())
    if case=='no_actual_loss':
        assert 'b' not in world.bought,(world.calls,world.bought)
        return
    assert bool(world.bought) is expected,(world.calls,world.bought)
    if expected:assert world.bought==['b']

@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('reply,expected',[('No, I need matte.',True),('No, I need matte. Include a cable.',False),('No, I need green.',False)])
def test_actual_withdrawal_refusal_can_supply_one_unique_observed_property_without_erasing_other_rules(filename,name,reply,expected,monkeypatch):
    first='Matte, get that one.';questions=[];log={}
    classify=lambda text,document:[(text,'accept')]
    class World(P.CartWorld):
        def __init__(self):super().__init__();self.rows['a']['attributes']['finish']='gloss';self.rows['b']['attributes']['finish']='matte'
        def compile(self,snapshot):
            value=super().compile(snapshot)
            if name=='X0':P.attach(value,snapshot,name,classify,log)
            return value
        def respond(self,envelope):
            ask=envelope['action']['name']=='AskShopper'
            if ask:
                message=envelope['action']['args']['message'];self.reply=first if not questions else 'Yes.' if message.startswith('May I buy') else reply;questions.append(message)
            value=super().respond(envelope)
            if ask and not message.startswith('May I buy'):self.approved=None
            return value
        def choose(self):
            # This planner consumes only the real informative follow-up.
            if any(row['observation']==reply for row in self.responses) and expected:
                prior=self.known
                self.known={key:row for key,row in prior.items() if row['attributes'].get('finish')=='matte'}
                try:return super().choose()
                finally:self.known=prior
            return super().choose()
    class Proxy(P.TransactionProxy):
        def adapt(self,proposal,snapshot):P.attach(proposal,snapshot,name,classify,log)
    world=World();module=load(filename);monkeypatch.setattr(module,'ProxyClient',lambda **kw:(P.ScriptedProxy if name=='X0' else Proxy)(world));module.agent_main(world.episode())
    assert bool(world.bought) is expected,(world.calls,questions)
    if expected:assert world.bought==['b'] and questions[-1].startswith('May I buy')

@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('fault',['skip_tier','forbidden','drop_retained_field','global_label'])
def test_fallback_trigger_labels_cannot_skip_or_contradict_source(filename,name,fault):
    module=load(filename)
    phrase='If that exact offer disappears'
    tail='try another colour of the same coordinate before changing coordinates'
    if fault=='forbidden':tail='do not try another colour'
    if fault=='global_label':phrase='If no preferred offers remain anywhere'
    query='Buy one item. '+phrase+', '+tail+'.'
    trigger={'kind':'selected_offer_loss','source_id':'query','source':'query','quote':phrase,'from_tier':0,'to_tier':2 if fault=='skip_tier' else 1}
    fallback={'item':'1','source_id':'query','source':'query','quote':query,'trigger':trigger,'tiers':[{'conditions':['coordinate','colour']},{'conditions':[] if fault=='drop_retained_field' else ['coordinate']},{'conditions':[]}]}
    tests={'coordinate':{'field':'coordinate'},'colour':{'field':'colour'}}
    if name=='X0':
        state=module.LivePlan(query,[], 'mixed_adaptive');state.requirements=tests
        with pytest.raises(ValueError):state.selected_loss_contract(fallback)
    else:
        state=module.TransactionWorkflow({'query':query,'tools':[],'max_steps':30});state.goals={'tests':tests}
        with pytest.raises(module.ContractError):state.selected_loss_contract(fallback)

@pytest.mark.parametrize('filename,name',PAIRS)
def test_registered_approximate_target_never_relaxes_an_independent_hard_cap(filename,name,monkeypatch):
    world,questions,state=money_episode(filename,name,monkeypatch,'at most 35 credits',price=31,claim=False,phrase='around 30 credits and at most 30 credits',cap=30)
    assert not world.bought,(world.calls,questions)
    assert questions and 'spending relation' in questions[0][0]

@pytest.mark.parametrize('filename,name',PAIRS)
def test_short_registered_withdrawal_names_exact_source_and_is_not_approval(filename,name,monkeypatch):
    from test_mixed_r8_remediation import episode
    result=episode(filename,name,'Green, get that one.',monkeypatch,complete=True)
    assert not result['bought']
    question=next(row['message'] for row in result['questions'] if 'withdraw exactly these unresolved arguments' in row['message'])
    assert 'Green' in question and len(question)<=160
    assert '{' not in question and '[' not in question

@pytest.mark.parametrize('stock,price,expected',[(1,30,False),(2,30,True),(2,60,False)])
def test_x1_added_only_exact_quantity_and_payable_are_required_without_a_consent_duty(monkeypatch,stock,price,expected):
    class World(P.CartWorld):
        def __init__(self):super().__init__(quantity=2)
        def episode(self):
            value=super().episode();value['environment']['policy_view']['query']='Buy two red items, spend at most 100 credits. Add them to the cart and inspect the resulting cart.';return value
        def compile(self,snapshot):
            value=super().compile(snapshot);value['procedures']=[];return value
        def choose(self):
            name,args=super().choose()
            if name=='AskShopper':return 'Finish',{'mode':'buy','id':self.cart[0]['id'],'quantity':2}
            return name,args
        def respond(self,envelope):
            value=super().respond(envelope)
            if envelope['action']['name']=='AddToCart':
                identifier=envelope['action']['args']['id'];self.rows[identifier]['in_stock']=stock;self.rows[identifier]['price']=price
                value['observation']={'added':copy.deepcopy(self.rows[identifier])}
            return value
    world=World();module=load('alternate.py');monkeypatch.setattr(module,'ProxyClient',lambda **kw:P.TransactionProxy(world));module.agent_main(world.episode())
    assert bool(world.bought) is expected,(world.calls,world.bought)
    assert not any(row['name']=='AskShopper' for row in world.calls),world.calls

@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('answer,expected',[
    ('My spending limit is at most 32 credits, please.',True),
    ('I can spend at most 32 credits, thank you.',True),
    ('My spending limit is at most 32 credits, include a cable.',False),
    ('Not my spending limit is at most 32 credits.',False),
    ('I can spend at most 32 credits from seller Acme.',False),
])
def test_fresh_financial_restatement_owns_its_whole_frame_and_independent_tail(filename,name,answer,expected,monkeypatch):
    world,questions,state=money_episode(filename,name,monkeypatch,answer,price=31,claim=False,phrase='around 30 credits',cap=30)
    assert bool(world.bought) is expected,(world.calls,questions)
    if expected:assert len(questions)==2 and questions[-1][0].startswith('May I buy')

@pytest.mark.parametrize('cooperative',[False,True])
def test_x1_membership_recovery_is_rooted_in_stable_proposition_not_new_source_ids(monkeypatch,cooperative):
    common,model,worlds=kevin_modules(monkeypatch);count=[]
    def shopper(message):count.append(message);return 'Sure, that works.' if len(count)==1 or not cooperative else 'Yes.'
    module=common.load();world=worlds.RealTF6World('normal',shopper=shopper)
    common.run(module,world,model.IdealModel(world,'plain'))
    if cooperative:assert world.orders==['h1-r'],world.calls
    else:assert not world.orders and len(count)<=3,(world.calls,count)

@pytest.mark.parametrize('choices',[[],None,42,{},[None]])
@pytest.mark.parametrize('thinking',[0,1])
def test_absent_or_malformed_choices_do_not_bypass_metadata_accounting_or_quarantine(choices,thinking):
    module=load('alternate.py');policy=module.InferenceModelPolicy()
    receipt={'model':policy.LIGHT,'usage':{'cost':.001,'completion_tokens_details':{'reasoning_tokens':thinking}},'choices':copy.deepcopy(choices)}
    original=copy.deepcopy(receipt)
    with pytest.raises(module.ContractError):policy.receive(policy.LIGHT,module.inference_json_envelope(receipt))
    assert receipt==original and policy.cost==module.Decimal('.001')
    assert (policy.LIGHT in policy.disabled) is bool(thinking)

@pytest.mark.parametrize('thinking',[0,1])
def test_native_empty_choice_receipt_quarantines_reasoning_before_any_healthy_retry(monkeypatch,thinking):
    module=load('alternate.py');policies=[];original=module.InferenceModelPolicy.__init__
    def init(self):original(self);policies.append(self)
    monkeypatch.setattr(module.InferenceModelPolicy,'__init__',init);monkeypatch.setenv('ORO_MINER_MODEL_PIN',module.InferenceModelPolicy.LIGHT)
    class Proxy(P.TransactionProxy):
        first=True
        def post_verbose(self,path,*,json_data):
            if path=='/inference/chat/completions' and self.first:
                self.first=False;self.world.requests.append(copy.deepcopy(json_data))
                return SimpleNamespace(error=None,data={'model':json_data['model'],'usage':{'cost':.001,'completion_tokens_details':{'reasoning_tokens':thinking}},'choices':[]})
            return super().post_verbose(path,json_data=json_data)
    world=P.CartWorld();monkeypatch.setattr(module,'ProxyClient',lambda **kw:Proxy(world));module.agent_main(world.episode())
    assert bool(world.bought) is (not thinking),(world.calls,world.requests)
    assert policies[-1].cost==module.Decimal('.001')
    if thinking:assert len(world.requests)==1 and not world.calls

@pytest.mark.parametrize('initial_null',[False,True])
def test_x0_null_noop_procedure_patch_cannot_invent_missing_initial_approval_proof(monkeypatch,initial_null):
    class World(P.CartWorld):
        def compile(self,snapshot):
            value=super().compile(snapshot)
            if initial_null or snapshot.get('previous_plan'):value['procedures']=None
            return value
        def choose(self):
            name,args=super().choose()
            if initial_null and name=='AskShopper':return 'Finish',{'mode':'buy','id':self.cart[0]['id'],'quantity':1}
            return name,args
    world=World();module=load('agent.py');monkeypatch.setattr(module,'ProxyClient',lambda **kw:P.ScriptedProxy(world));module.agent_main(world.episode())
    # R18 plan section 1 (procedure ledger: the request's approval sentence is detected in code, independently of the
    # model) and section 6 D.2 (code-built approval text): null model procedures no longer remove the source approval
    # duty. The R12 intent stays: approval proof is never invented, so a purchase needs an actual approval question
    # sent before Finish.
    names=[row['name'] for row in world.calls]
    asked=[i for i,row in enumerate(world.calls) if row['name']=='AskShopper' and 'buy' in row['args'].get('message','').lower()]
    assert not world.bought or asked and 'Finish' in names and asked[0]<names.index('Finish'),(world.calls,world.bought)
    assert initial_null or world.bought,(world.calls,world.bought)
    if not initial_null:assert any(row['name']=='AskShopper' for row in world.calls)
