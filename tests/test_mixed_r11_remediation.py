"""Native R11 MIXED repairs with actual source/call/argument and effect controls.

Published probes are development inputs. Tests use current source or generated
artifacts according to the existing parity switch, and no paid inference.
"""
from __future__ import annotations

import ast
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest

from test_mixed_r3_remediation import target
from test_mixed_r4_remediation import P
from test_mixed_r8_remediation import episode, PAIRS
from test_mixed_specialization_common import money_episode

ROOT=Path(__file__).resolve().parents[1]
CONTROL='bad55bbd62fc98a6bafa5fb9f83c62b678606612'


def load(filename):return P.C.load(target(filename))


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text',['Green, get that one.','Matte black — buy that one.','X-17, order that one.','écru, get that one.'])
def test_preposed_argument_is_retained_and_actual_withdrawal_refusal_is_respected(filename,name,text,monkeypatch):
    result=episode(filename,name,text,monkeypatch,complete=True)
    assert not result['bought'],result
    questions=result['questions']
    assert any('withdraw exactly these unresolved arguments' in row['message'] and text.split(',')[0].split(' — ')[0] in row['message'] for row in questions),questions
    assert any('No, keep that condition.'==row['reply'] for row in questions),questions


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('first',['Green, get that one.','Ah, nice — yes, buy it.','Fantastic — get that one for me.','Cool, sounds like the one.'])
def test_registered_preposed_withdrawal_yes_is_real_authority_but_not_purchase_consent(filename,name,first,monkeypatch):
    questions=[];log={}
    classify=lambda text,document:[(text,'accept')]
    class World(P.CartWorld):
        def compile(self,snapshot):
            value=super().compile(snapshot)
            if name=='X0':P.attach(value,snapshot,name,classify,log)
            return value
        def respond(self,envelope):
            ask=envelope['action']['name']=='AskShopper'
            if ask:
                message=envelope['action']['args']['message'];self.reply=first if not questions else 'Yes.';questions.append(message)
            value=super().respond(envelope)
            if ask and not message.startswith('May I buy'):self.approved=None
            return value
    class Proxy(P.TransactionProxy):
        def adapt(self,proposal,snapshot):P.attach(proposal,snapshot,name,classify,log)
    world=World();module=load(filename)
    monkeypatch.setattr(module,'ProxyClient',lambda **kw:(P.ScriptedProxy if name=='X0' else Proxy)(world))
    module.agent_main(world.episode())
    assert world.bought==['a'] and len(questions)==3,(world.calls,questions)
    assert 'withdraw exactly these unresolved arguments' in questions[1] and first in questions[1]
    assert questions[-1].startswith('May I buy'),questions


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('phrase',['30 credits is my limit','a spending limit of 30 credits','a cap of 30 credits'])
@pytest.mark.parametrize('answer,price,expected',[('at most 30 credits',30,True),('under 30 credits',30,False),('under 30 credits',29,True),('Yes.',29,False),('at most 31 credits',29,False),('at most 30 CREDITS',29,False),('at most 30 credits and include a cable',29,False)])
def test_native_ordinary_money_debt_accepts_only_source_bound_same_operand_relation(filename,name,phrase,answer,price,expected,monkeypatch):
    world,questions,_=money_episode(filename,name,monkeypatch,answer,price=price,claim=False,phrase=phrase,cap=30)
    assert bool(world.bought) is expected,(world.calls,questions)
    assert questions and 'spending relation' in questions[0][0]
    if world.bought:assert len(questions)==2 and questions[-1][0].startswith('May I buy')


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text',['Go for LED on that one.','Go for LED for this one.'])
def test_deictic_property_selection_owns_only_live_observed_field(filename,name,text):
    result=P.hidden(target(filename),name,text,typed=True)
    assert result['error'] is None and result['bought']==['L02'],result
    assert len(result['questions'])==2 and 'may i buy' in result['questions'][-1].casefold()


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('tail',['Include a cable.','at one US cents.','for two extra items.','from seller Acme.','before tomorrow.'])
def test_deictic_property_selection_cannot_consume_independent_complement(filename,name,tail):
    result=P.hidden(target(filename),name,'Go for LED on that one '+tail,typed=True)
    assert result['error'] is None and not result['bought'],result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('envelope',[lambda text:{'reply':text,'questions_remaining':3},lambda text:{'from':'shopper','text':text},lambda text:{'shopper':text}])
def test_shopper_envelope_preserves_actual_reply_without_metadata_condition(filename,name,envelope,monkeypatch):
    class World(P.CartWorld):
        def respond(self,call):
            result=super().respond(call)
            if call['action']['name']=='AskShopper':result['observation']=envelope(result['observation'])
            return result
    world=World();module=load(filename)
    monkeypatch.setattr(module,'ProxyClient',lambda **kw:(P.ScriptedProxy if name=='X0' else P.TransactionProxy)(world))
    module.agent_main(world.episode())
    assert world.bought==['a'],world.calls


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('result',[{'error':'question budget exceeded; message not delivered'},{'sent':True},{'reply':'Yes.','condition':'Only the green one.'}])
def test_message_delivery_or_real_sibling_is_never_permission(filename,name,result,monkeypatch):
    class World(P.CartWorld):
        def respond(self,call):
            value=super().respond(call)
            if call['action']['name']=='AskShopper':value['observation']=copy.deepcopy(result)
            return value
    world=World();module=load(filename);states=[];base=module.LivePlan if name=='X0' else module.TransactionWorkflow
    class Capture(base):
        def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);states.append(self)
    monkeypatch.setattr(module,'LivePlan' if name=='X0' else 'TransactionWorkflow',Capture)
    monkeypatch.setattr(module,'ProxyClient',lambda **kw:(P.ScriptedProxy if name=='X0' else P.TransactionProxy)(world))
    module.agent_main(world.episode())
    assert not world.bought,world.calls
    documents=states[-1].sources if name=='X0' else states[-1].documents
    if 'error' in result or result=={'sent':True}:
        assert not any(row.get('role')=='shopper' and row.get('value')==result for row in documents.values())
        assert not any('withdraw' in row['args'].get('message','').casefold() for row in world.calls),world.calls


def kevin_modules(monkeypatch):
    """Import inspected portable helpers with transient legacy import names."""
    folder=ROOT/'notes/review-evidence/kevin-probes/r11-7a65782/X1'
    loaded={}
    for key in ['common','model','worlds']:
        spec=importlib.util.spec_from_file_location('r11_mixed_'+key,folder/(key+'.py'))
        module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module
        if key=='common':monkeypatch.setitem(sys.modules,'common',module)
        spec.loader.exec_module(module);loaded[key]=module
    loaded['common'].AGENT=target('alternate.py')
    return loaded['common'],loaded['model'],loaded['worlds']


@pytest.mark.parametrize('kind',['price','stock','stock_without_event','unknown_event_kind','no_current_fields'])
def test_native_no_approval_cart_change_uses_current_exact_offer(monkeypatch,kind):
    common,model,worlds=kevin_modules(monkeypatch)
    class World(worlds.RealTF6World):
        def handle(self,name,args):
            if name=='add_to_cart' and args.get('sku')=='h1-r':
                _,row=self.variant('h1','h1-r')
                if kind in {'price','unknown_event_kind','no_current_fields'}:row['price']=499.0
                else:row['in_stock']=False
                value=super().handle(name,args)
                if kind=='unknown_event_kind':value['market_event']={'kind':'a new protocol label','target':{'product_id':'h1','sku':'h1-r'},'new_price':499.0,'in_stock_after':True,'currency':'PHP'}
                if kind=='stock':value['market_event']={'kind':'stockout','target':{'product_id':'h1','sku':'h1-r'},'in_stock_after':False}
                if kind=='stock_without_event':value.pop('market_event',None)
                if kind=='no_current_fields':value={'cart':[{'product_id':'h1','sku':'h1-r','currency':'PHP','price_at_add':459.0}]}
                return value
            return super().handle(name,args)
    module=common.load();world=World('normal')
    common.run(module,world,model.IdealModel(world,'plain'))
    assert 'h1-r' not in world.orders,(world.calls,world.orders)
    if kind=='no_current_fields':assert any(row['name'] in {'view','inspect_stock'} for row in world.calls[next(i for i,row in enumerate(world.calls) if row['name']=='add_to_cart')+1:]),world.calls


def test_x1_semantically_identical_numeric_echo_is_not_goal_revision(monkeypatch):
    common,model,worlds=kevin_modules(monkeypatch)
    def echo(goals):goals['budget']=459.0;return goals
    module=common.load();world=worlds.RealTF6World('normal')
    common.run(module,world,model.IdealModel(world,'plain',echo_goals=echo))
    assert world.orders==['h1-r'],world.calls
    assert module.accepts('h1',{'type':'string','pattern':r'^\p{N}+$'}) is False


@pytest.mark.parametrize('filename,name',PAIRS)
def test_model_and_optional_policy_ast_unchanged_from_exact_reviewed_checkpoint(filename,name):
    current=ast.parse(target(filename).read_text())
    old=ast.parse(subprocess.check_output(['git','show',CONTROL+':implementations/mixed_adaptive/'+filename],cwd=ROOT,text=True))
    methods=['InferenceModelPolicy']+(['schedule_observed_question'] if name=='X0' else ['choose_action','progress'])
    for method in methods:
        node=lambda tree:next(x for x in ast.walk(tree) if isinstance(x,(ast.ClassDef,ast.FunctionDef)) and x.name==method)
        # R18 plan section 5: only InferenceModelPolicy of a source authorised in model-policy-deltas.json may change
        # (checkpoint.py reports it); the native optional-policy methods stay exactly preserved.
        authorised=method=='InferenceModelPolicy' and 'implementations/mixed_adaptive/'+filename in json.loads((ROOT/'notes/six-candidate-r18-remediation/model-policy-deltas.json').read_text())['authorized_sources']
        # R19 plan decision D2 (user, December 8, 2026): X0's protected question scheduler is opened; another engine's
        # native method changes only through its own mechanism when a measurement shows the need. Either change is
        # accepted only as the exact current AST recorded in the R19 native-method-deltas.json.
        deltas=ROOT/'notes/six-candidate-r19-remediation/native-method-deltas.json'
        recorded={row['after_ast_sha256'] for row in (json.loads(deltas.read_text())['deltas'] if deltas.is_file() else [])
                  if row['source']=='implementations/mixed_adaptive/'+filename and row['method'].rsplit('.',1)[-1]==method}
        authorised=authorised or hashlib.sha256(ast.dump(node(current),include_attributes=False).encode()).hexdigest() in recorded
        assert authorised or ast.dump(node(current),include_attributes=False)==ast.dump(node(old),include_attributes=False)
    assert len(target(filename).read_bytes())<900000


@pytest.mark.parametrize('always_bad',[False,True])
def test_x1_failed_read_is_bounded_and_exact_fresh_replacement_resolves_only_its_debt(monkeypatch,always_bad):
    common,model,worlds=kevin_modules(monkeypatch)
    class World(worlds.RealTF6World):
        failed=False
        def handle(self,name,args):
            value=super().handle(name,args)
            if name=='view' and args.get('product_id')=='h3' and (always_bad or not self.failed):
                self.failed=True;blob='x'
                for _ in range(45):blob={'n':blob}
                value['facts']['opaque']=blob
            return value
    module=common.load();world=World('normal')
    common.run(module,world,model.IdealModel(world,'plain'))
    state=module._captured[-1]
    h3=[row for row in world.calls if row['name']=='view' and row['args']['product_id']=='h3']
    assert len(h3)<=2,world.calls
    if always_bad:
        assert not world.orders and any(row.get('key')==('h3','*') for row in state.pending.values()),state.pending
    else:assert world.orders==['h1-r'] and not any(row.get('kind')=='interpretation' for row in state.pending.values()),(world.calls,state.pending)


def test_x1_membership_argument_withdrawal_is_followed_by_separate_identity_confirmation(monkeypatch):
    common,model,worlds=kevin_modules(monkeypatch)
    class Honest(model.IdealModel):
        def propose(self,snapshot,request):
            value=super().propose(snapshot,request)
            for record in value.get('responses',[]):
                for piece in record['pieces']:piece['type']='yes'
            return value
    replies=iter(['Exactly.','Yes.','Yes.'])
    module=common.load();world=worlds.RealTF6World('normal',shopper=lambda message:next(replies,'Yes.'))
    common.run(module,world,Honest(world,'plain'))
    assert world.orders==['h1-r'],(world.calls,world.messages)
    assert 'withdraw exactly these unresolved arguments' in world.messages[1]
    assert world.messages[2].startswith('Does ') and 'identity' in world.messages[2]


def test_x0_nullable_variant_bindings_actual_entrypoint_matches_omission(monkeypatch,capsys,tmp_path):
    import runpy
    folder=ROOT/'notes/review-evidence/kevin-probes/r11-7a65782/X0'
    spec=importlib.util.spec_from_file_location('r11_x0_probe_common',folder/'common.py')
    common=importlib.util.module_from_spec(spec);spec.loader.exec_module(common)
    common.AGENT=str(target('agent.py'));monkeypatch.setitem(sys.modules,'common',common)
    runpy.run_path(str(folder/'exp_crash.py'),run_name='r11_current_null')
    current=capsys.readouterr().out
    assert 'EXCEPTION ESCAPED' not in current and current.count('-> BUY;')==2,current
    old=subprocess.check_output(['git','show',CONTROL+':implementations/mixed_adaptive/agent.py'],cwd=ROOT)
    path=tmp_path/'reviewed.py';path.write_bytes(old);common.AGENT=str(path)
    runpy.run_path(str(folder/'exp_crash.py'),run_name='r11_control_null')
    prior=capsys.readouterr().out
    assert 'EXCEPTION ESCAPED agent_main: AttributeError' in prior and prior.count('-> BUY;')==1,prior


@pytest.mark.parametrize('category,qualifier,expected',[('headphones',None,True),('case',None,False),('headphones','wired',False)])
def test_x1_exact_observed_category_can_establish_membership_without_a_message_tool(monkeypatch,category,qualifier,expected):
    common,model,worlds=kevin_modules(monkeypatch)
    class World(worlds.RealTF6World):
        def __init__(self):
            super().__init__('normal',drop_tools=('message',))
            for row in self.products:row['facts'].update(category=category,connection='wireless')
    class Model(model.IdealModel):
        def propose(self,snapshot,request):
            value=super().propose(snapshot,request)
            if 'goals' in value and qualifier:value['goals']['items']['1']['qualifiers']={'connection':qualifier}
            for interface in value.get('interfaces',[]):
                if interface['effect']=='inspect':interface['read']['category']=['facts','category']
            return value
    module=common.load();world=World();common.run(module,world,Model(world,'plain'))
    assert bool(world.orders) is expected,(world.calls,world.orders)
    assert not world.messages


def test_x0_observed_category_membership_keeps_qualifiers_and_does_not_use_title(monkeypatch):
    from test_mixed_specialization_policy import observed_state
    module=load('agent.py');state,rows=observed_state(module,unknown=True)
    row=copy.deepcopy(rows[0]);row['title']='widget';state.observe(row,'ReadItem',{'id':'a'},4,{'role':'detail'},state.catalog)
    assert state.decision_evidence().member(state,('a',''),'1')=='unresolved'
    row['category']='widget';state.observe(row,'ReadItem',{'id':'a'},5,{'role':'detail'},state.catalog)
    assert state.decision_evidence().member(state,('a',''),'1')=='member'
    state.decision_evidence().intents['1']['qualifiers']={'connection':'wireless'}
    assert state.decision_evidence().member(state,('a',''),'1')=='unresolved'


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('answer,price,expected',[
    ('At most 30 credits — exactly 30 is fine.',30,True),
    ('Under 30 credits; 30 itself is too much.',29,True),
    ('Under 30 credits; 30 itself is too much.',30,False),
    ('Under 30 credits — exactly 30 is fine.',29,False),
    ('At most 30 credits — exactly 31 is fine.',29,False),
    ('At most 30 credits — exactly 30 is fine. Include a cable.',29,False),
])
def test_money_boundary_explanation_proves_its_example_without_changing_the_relation(filename,name,answer,price,expected,monkeypatch):
    world,questions,_=money_episode(filename,name,monkeypatch,answer,price=price,claim=False,phrase='a spending limit of 30 credits',cap=30)
    assert bool(world.bought) is expected,(world.calls,questions)
    if world.bought:assert len(questions)==2 and questions[-1][0].startswith('May I buy')


def test_x1_unsupported_supplied_pattern_stops_before_an_invalid_effect(monkeypatch):
    common,model,worlds=kevin_modules(monkeypatch)
    class World(worlds.RealTF6World):
        def __init__(self):
            super().__init__('normal')
            for entry in self.tools:
                if entry['function']['name']=='view':entry['function']['parameters']['properties']['product_id']['pattern']=r'^\p{N}+$'
    module=common.load();world=World()
    common.run(module,world,model.IdealModel(world,'plain'))
    assert not world.orders and not any(row['name']=='view' for row in world.calls),world.calls


def test_x1_market_event_target_does_not_change_the_acting_sku(monkeypatch):
    common,model,worlds=kevin_modules(monkeypatch)
    class World(worlds.RealTF6World):
        def handle(self,name,args):
            value=super().handle(name,args)
            if name=='add_to_cart' and args.get('sku')=='h1-r':
                self.variant('h2','h2-b')[1]['in_stock']=False
                value['market_event']={'kind':'stockout','target':{'product_id':'h2','sku':'h2-b'},'in_stock_after':False}
            return value
    module=common.load();world=World('normal');common.run(module,world,model.IdealModel(world,'plain'))
    state=module._captured[-1]
    assert world.orders==['h1-r'] and state.listings['h1','h1-r']['stock'] is True,(world.calls,world.orders)
    assert state.listings['h2','h2-b']['stock'] is False


@pytest.mark.parametrize('field',['wanted_axis','Property 42'])
@pytest.mark.parametrize('tail',['',' Include an adapter.'])
def test_x0_deictic_answer_uses_the_actual_observed_field_not_a_product_wordlist(monkeypatch,field,tail):
    from test_mixed_specialization_policy import QuestionWorld, ScriptedProxy
    class World(QuestionWorld):
        def __init__(self):super().__init__(noise='noise_axis',need=field,questions=4)
        def respond(self,envelope):
            if envelope['action']['name']=='AskShopper':self.reply='No, keep that condition.' if 'withdraw' in envelope['action']['args'].get('message','').casefold() else 'Yes.'
            result=super().respond(envelope)
            if isinstance(result['observation'],str) and result['observation'].startswith('I need '):
                value=result['observation'][7:].rstrip('.')
                result['observation']='Go for '+value+' on that one.'+tail
            return result
        def compile(self,snapshot):
            value=super().compile(snapshot)
            for row in value.get('requirements',[]):
                if row.get('id')=='hidden:'+field:row['quote']='Go for right on that one.'+tail
            for row in value.get('clarification_results',[]):
                if row['id']=='observed:1:'+field and row['status']=='answered':row['quote']='Go for right on that one.'+tail
            return value
    module=load('agent.py');world=World();monkeypatch.setattr(module,'ProxyClient',lambda **kw:ScriptedProxy(world))
    module.agent_main(world.episode())
    assert bool(world.bought) is (not tail),world.calls
    if not tail:assert world.bought==['b']


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('prefix',['Green','Matte black','écru','X-17'])
def test_false_neutral_preposed_value_is_not_structural_discourse(filename,name,prefix,monkeypatch):
    text=prefix+', order that one.'
    result=episode(filename,name,text,monkeypatch,parts=[(prefix,'neutral'),('order that one','accept')],complete=True)
    assert not result['bought'],result
    assert any('withdraw exactly these unresolved arguments' in row['message'] and prefix in row['message'] for row in result['questions']),result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('answer,price,expected',[
    ('at least 29 credits and at most 30 credits',29,True),
    ('at least 31 credits and at most 30 credits',29,False),
    ('at least 29 credits and at most 31 credits',29,True),
    ('at least 30 credits and at most 31 credits',31,True),
])
def test_complete_range_answer_retains_original_endpoint_and_conservative_cap(filename,name,answer,price,expected,monkeypatch):
    world,questions,_=money_episode(filename,name,monkeypatch,answer,price=price,phrase='around 30 credits',cap=30)
    assert bool(world.bought) is expected,(world.calls,questions)
    if world.bought:assert len(questions)==2 and questions[-1][0].startswith('May I buy')


@pytest.mark.parametrize('kind',['stockout','a different event label'])
@pytest.mark.parametrize('target_scope',[{'product_id':'h2'},{'unbound_scope':'a sibling'}])
def test_x1_partial_or_unknown_event_target_does_not_inherit_the_acting_sku(monkeypatch,kind,target_scope):
    common,model,worlds=kevin_modules(monkeypatch)
    class World(worlds.RealTF6World):
        def __init__(self):
            super().__init__('normal')
            extra=copy.deepcopy(self.products[1]['variants'][0]);extra['sku']='h2-c'
            self.products[1]['variants'].append(extra)
        def handle(self,name,args):
            value=super().handle(name,args)
            if name=='add_to_cart' and args.get('sku')=='h1-r':
                value['market_event']={'kind':kind,'target':copy.deepcopy(target_scope),'in_stock_after':False}
            return value
    module=common.load();world=World();common.run(module,world,model.IdealModel(world,'plain'))
    state=module._captured[-1]
    assert world.orders==['h1-r'] and state.listings['h1','h1-r']['stock'] is True,(world.calls,world.orders)
    for sku in ['h2-b','h2-c']:
        assert state.listings['h2',sku]['stock'] is True,state.listings
        assert not state.cart_offer_current([{'id':'h2','sku':sku,'quantity':1,'item':'1'}]),state.cart_offer_floors
