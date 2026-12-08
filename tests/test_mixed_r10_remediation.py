"""R10 source obligations and bounded money proof through real entrypoints.

Published examples are development inputs. Scripted interpretation is not a
model accuracy measurement; source ownership, reserves and purchase effects
are checked independently. The target loader honors ORO_PARITY_ARTIFACTS.
"""
from __future__ import annotations

import ast
import copy
import hashlib
from pathlib import Path
import subprocess

import pytest

from test_mixed_r3_remediation import target
from test_mixed_r4_remediation import P
from test_mixed_r6_remediation import decorate_records
from test_mixed_r8_remediation import episode, PAIRS
from test_mixed_specialization_common import money_episode

ROOT=Path(__file__).resolve().parents[1]
CONTROL='91307180f1887677429de67a94ae1bb53b814b59'


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text',['Yes, green.','Yes, blue.','No, green.','Yes, amber.','Yes, matte.','Yes, cerulean satin.','Yes, green/white.','Yes, green & white.','Yes, écru.','Yes, metal-clad.'])
@pytest.mark.parametrize('shape',['whole','split','neutral'])
def test_nominal_source_argument_survives_false_act_labels_and_meaning_yes(filename,name,text,shape,monkeypatch):
    prefix,tail=text.rstrip('.').split(', ',1)
    parts=[(text,'neutral' if shape=='neutral' else 'accept')] if shape!='split' else [(prefix,'accept'),(tail,'accept')]
    result=episode(filename,name,text,monkeypatch,parts=parts,complete=True)
    assert not result['bought'],result
    state=result['state'];documents=state.sources if name=='X0' else state.documents
    origin=next(key for key,row in documents.items() if row.get('value')==text)
    ledger=state.reply_independent_obligations if name=='X0' else state.selection_arguments
    assert origin in ledger and ledger[origin]['units'],result
    assert origin not in (state.reply_resolutions if name=='X0' else state.resolved_sources),result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text',['Yes, red.','Yes, great.',"Yes, that's the one."])
def test_entailed_value_identity_and_harmless_act_remain_usable(filename,name,text,monkeypatch):
    result=episode(filename,name,text,monkeypatch)
    assert result['bought']==['a'],result


@pytest.mark.parametrize('filename,name',PAIRS)
def test_meaning_only_confirmation_and_exact_withdrawal_are_different_authorities(filename,name,monkeypatch):
    first='Yes, green.'
    result=episode(filename,name,first,monkeypatch,parts=[('Yes','accept'),('green','condition')])
    # This helper refuses an actual withdrawal, independently of its Yes to
    # meaning questions. A real exact withdrawal is tested below.
    assert not result['bought'],result


@pytest.mark.parametrize('filename,name',PAIRS)
def test_registered_exact_withdrawal_then_fresh_consent_can_remove_pending_condition(filename,name,monkeypatch):
    first='Yes, green.';questions=[];states=[];log={}
    def classify(text,document):
        return [('Yes','accept'),('green','condition')] if text==first else [(text,'accept')]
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
        def adapt(self,proposal,snapshot):
            P.attach(proposal,snapshot,name,classify,log)
            origin=next((key for key,row in snapshot.get('sources',{}).items() if row.get('value')==first),None)
            withdrawn=any(row.get('action',{}).get('question',{}).get('kind')=='condition_withdrawal' and row.get('action',{}).get('question',{}).get('source')==origin for row in snapshot.get('sources',{}).values())
            if origin and not withdrawn:
                proposal['next']={'tool':'AskShopper','args':{'message':'Propose the exact scoped withdrawal.'},'question':{'kind':'condition_withdrawal','source':origin}}
    world=World();module=P.C.load(target(filename));base=module.LivePlan if name=='X0' else module.TransactionWorkflow
    class Capture(base):
        def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);states.append(self)
    monkeypatch.setattr(module,'LivePlan' if name=='X0' else 'TransactionWorkflow',Capture)
    monkeypatch.setattr(module,'ProxyClient',lambda **kw:(P.ScriptedProxy if name=='X0' else Proxy)(world))
    module.agent_main(world.episode())
    assert world.bought==['a'] and any('Do you withdraw this unresolved condition:' in text for text in questions),(world.calls,questions)
    assert questions[-1].startswith('May I buy'),questions



@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('phrase',[
    'a maximum spend of 30 credits','30 credits and no higher',
    'as much as 30 credits but no more','30 credits is my limit',
    'a 30 credits ceiling','below a 30 credits price',
])
def test_ordinary_compiled_limit_enters_native_verification_before_consent(filename,name,phrase,monkeypatch):
    relation='under 30 credits' if phrase.startswith('below') else 'at most 30 credits'
    answer='Replace '+__import__('json').dumps(phrase)+' with '+__import__('json').dumps(relation)
    world,questions,state=money_episode(filename,name,monkeypatch,answer,price=29,claim=False,phrase=phrase,cap=30)
    assert world.bought==['a'],(world.calls,questions)
    assert len(questions)==2 and not questions[0][0].startswith('May I buy') and questions[1][0].startswith('May I buy'),questions
    ledger=state.money_uncertainties if name=='X0' else state.financial_unknown
    assert any(row.get('native_verification') for row in ledger.values()),ledger


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('answer,price',[
    ('at most 30 credits',29), # registered same-source relation; consent remains separate
    ('Yes.',29),
    ('Replace "30 credits is my limit" with "under 30 credits"',30),
    ('Replace "30 credits is my limit" with "at most 30 CREDITS"',29),
    ('Replace "30 credits is my limit" with "at most 31 credits"',31),
    ('Replace "30 credits is my limit" with "at least 30 credits"',29),
    ('Replace "30 credits is my limit" with "exactly 30 credits"',29),
    ('Replace "30 credits is my limit" with "at most 30 credits". Include a cable.',29),
])
def test_native_money_debt_cannot_default_direction_unit_or_relax_plan_restriction(filename,name,answer,price,monkeypatch):
    world,questions,state=money_episode(filename,name,monkeypatch,answer,price=price,claim=False,phrase='30 credits is my limit',cap=30)
    assert bool(world.bought) is (answer=='at most 30 credits'),(world.calls,questions)
    if world.bought:
        assert len(questions)==2 and questions[-1][0].startswith('May I buy'),questions
    assert questions and not questions[0][0].startswith('May I buy'),questions


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('messages',[0,1])
def test_native_verification_respects_real_approval_message_reserve(filename,name,messages,monkeypatch):
    world,questions,_=money_episode(filename,name,monkeypatch,'Replace "30 credits is my limit" with "at most 30 credits"',claim=False,phrase='30 credits is my limit',cap=30,messages=messages)
    assert not world.bought and len(questions)<=messages


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text',["I'll need LED.",'I will need LED.',"I'll need LED — they last longer.","I'll need LED — I'm trying to save energy."])
def test_contracted_bound_property_need_is_owned_without_losing_fresh_purchase_consent(filename,name,text):
    result=P.hidden(target(filename),name,text,typed=True)
    assert result['error'] is None and result['bought']==['L02'] and len(result['questions'])==2,result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('tail',['Include a cable.','Weatherproof.','A spare battery.','Deliver tomorrow.'])
def test_contracted_bound_answer_never_owns_independent_sibling(filename,name,tail):
    result=P.hidden(target(filename),name,"I'll need LED. "+tail,typed=True)
    assert result['error'] is None and not result['bought'],result


@pytest.mark.parametrize('filename,name',PAIRS)
def test_recorded_model_policy_ast_matches_exact_pre_repair_git_control(filename,name):
    path='implementations/mixed_adaptive/'+filename
    old=subprocess.check_output(['git','show',CONTROL+':'+path],cwd=ROOT,text=True)
    current=target(filename).read_text()
    def policy(text):
        tree=ast.parse(text);node=next(row for row in tree.body if isinstance(row,ast.ClassDef) and row.name=='InferenceModelPolicy')
        return ast.dump(node,include_attributes=False)
    # R18 plan section 5 (user decision; notes/six-candidate-r18-remediation/model-policy-deltas.json): the InferenceModelPolicy AST may change
    # only for an authorised source, and checkpoint.py reports every such change.
    import json
    authorised=json.loads((ROOT/'notes/six-candidate-r18-remediation/model-policy-deltas.json').read_text())['authorized_sources']
    assert policy(old)==policy(current) or path in authorised
    assert len(current.encode())<900000


@pytest.mark.parametrize('filename,name',PAIRS)
def test_forced_typed_meaning_resolution_cannot_own_an_independent_original_selection(filename,name,monkeypatch):
    attach=P.attach
    def recorded(proposal,snapshot,candidate,classify,log,**kwargs):
        attach(proposal,snapshot,candidate,classify,log,**kwargs)
        for row in proposal.get('reply_interpretations' if name=='X0' else 'responses',[]):
            proposition=row.get('proposition') or {}
            if proposition.get('kind')=='meaning':
                row['meaning_resolution']={'origin_source':proposition['origin_source'],'fragment':proposition['fragment'],'role':'permission','direction':True}
    monkeypatch.setattr(P,'attach',recorded)
    result=episode(filename,name,'Yes, green/white.',monkeypatch,complete=True)
    assert not result['bought'],result


@pytest.mark.parametrize('filename,name',PAIRS)
def test_delivery_control_reproduces_the_nominal_hole_and_repaired_source_blocks_it(filename,name,monkeypatch,tmp_path):
    raw=subprocess.check_output(['git','show',CONTROL+':implementations/mixed_adaptive/'+filename],cwd=ROOT)
    expected={'agent.py':'f2f0f87b71572bf82a57c2384cccd4abb94e86734d764693cbfcfe99f6ec4d1a','alternate.py':'e3f304c27be70258bd4216fe1dc1fe3fafa841f5b8070f03af2eb9bf1835f963'}
    assert hashlib.sha256(raw).hexdigest()==expected[filename]
    path=tmp_path/filename;path.write_bytes(raw);load=P.C.load
    with monkeypatch.context() as control:
        control.setattr(P.C,'load',lambda _path:load(path))
        before=episode(filename,name,'Yes, green.',control,complete=True)
    after=episode(filename,name,'Yes, green.',monkeypatch,complete=True)
    assert before['bought']==['a'] and not after['bought'],(before,after)


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('fault',['incomplete','quantity','unit','false_cap'])
def test_omitted_money_metadata_is_not_an_escape_from_other_request_validation(filename,name,fault,monkeypatch):
    questions=[]
    class World(P.CartWorld):
        def episode(self):
            value=super().episode();value['environment']['policy_view']['query']='Buy one red item, 30 credits is my limit. Ask for approval before buying. Add it to the cart and inspect the resulting cart.'
            return value
        def compile(self,snapshot):
            value=super().compile(snapshot);value['budget']=31 if fault=='false_cap' else 30
            if fault=='incomplete':value['requirements_complete']=False
            if fault=='quantity':value['expected_quantities']={'1':0}
            if fault=='unit':value['money_unit']='foreign units'
            return value
        def respond(self,envelope):
            if envelope['action']['name']=='AskShopper':questions.append(envelope['action']['args']['message'])
            return super().respond(envelope)
    class Proxy(P.TransactionProxy):
        def adapt(self,proposal,snapshot):
            if fault=='incomplete':proposal['goals']['complete']=False
    world=World();module=P.C.load(target(filename))
    monkeypatch.setattr(module,'ProxyClient',lambda **kw:(P.ScriptedProxy if name=='X0' else Proxy)(world))
    module.agent_main(world.episode())
    assert not world.bought,world.calls
    # R18 plan section 2 (completeness comes from code-side span ownership, never from the model's flag; X0 row:
    # code-side requirement completeness instead of requirements_complete:false; frozen
    # test_x1_complete_false_with_every_span_owned_completes): with every clause owned in code the false completeness
    # flag no longer blocks, so the unresolved spending relation may be put to the shopper. No order without a
    # resolved bound stays asserted above; the other faults still block before any money question.
    assert fault=='incomplete' or not any('spending relation' in message for message in questions),questions


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('price',[29,30,31])
def test_original_equality_is_not_weakened_by_a_native_money_question(filename,name,price,monkeypatch):
    world,questions,state=money_episode(filename,name,monkeypatch,'at most 30 credits',price=price,claim=False,phrase='equal to 30 credits',cap=30)
    assert bool(world.bought) is (price==30),(world.calls,questions)
    assert questions and not questions[0][0].startswith('May I buy'),questions


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('tail',[
    'at 1 US cents','at one US cents','at zero US cents','at 1 foreign units',
    'for 2 units','one extra item','one additional unit','two extra items','from seller Acme','before tomorrow',
    'at 16 US cents','at 0 US cents and 1 other units',
])
def test_bound_value_does_not_own_price_quantity_or_secondary_scope(filename,name,tail):
    result=P.hidden(target(filename),name,"I'll need LED "+tail+'.',typed=True)
    assert result['error'] is None and not result['bought'],result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('value',[16,'24-inch'])
@pytest.mark.parametrize('tail',['',' at 1 US cents'])
def test_actual_numeric_bound_field_operand_remains_owned_but_not_its_other_amount(filename,name,value,tail):
    import x0world as W0
    import x1world as W1
    text="I'll need "+str(value)+tail+'.';log={}
    def classify(actual,document):return [(actual,'answer' if actual==text else 'accept')]
    def catalogue():
        rows=copy.deepcopy(W0.catalogue())
        for row in rows.values():row['attributes']['bulb type']=value if row['attributes'].get('bulb type')=='LED' else 'other'
        return rows
    if name=='X0':
        class World(W0.SuiteWorld):
            def eligible(self):return [key for key in super().eligible() if not self.bulb_answer or self.rows[key]['attributes'].get('bulb type')==value]
            def compile(self,snapshot):
                proposal=super().compile(snapshot)
                if self.bulb_answer:
                    source=str(self.asked_bulb)
                    proposal['requirements']=[row for row in proposal['requirements'] if row['id']!='bulb-led']+[{'id':'numeric-answer','item':'1','field':'bulb type','op':'eq','value':value,'hard':True,'source_id':source,'quote':text}]
                    proposal['clarification_results']=[{'id':'bulb','source_id':source,'quote':text,'status':'answered','requirement_ids':['numeric-answer']}]
                P.attach(proposal,snapshot,name,classify,log)
                return proposal
        world=World(rows=catalogue(),shopper=W0.Shopper(revise_budget=False,hidden=text,withdraw='No, I still want that.'))
        W0.run(world,path=target(filename))
    else:
        class World(W1.SuiteWorld):
            def eligible(self,budget):
                actual=self.bulb_answer;self.bulb_answer=None
                try:choices=super().eligible(budget)
                finally:self.bulb_answer=actual
                return [key for key in choices if not actual or self.rows[key]['attributes'].get('bulb type')==value]
            def propose(self,snapshot):
                proposal=super().propose(snapshot);P.attach(proposal,snapshot,name,classify,log);return proposal
        def updates(world,source):return [{'source':source,'quote':text,'changes':[{'target':'test:bulb','op':'add','value':{'item':'1','field':'bulb type','op':'eq','value':value,'hard':True,'quote':text}}]}]
        world=World(rows=catalogue(),generic=True,shopper=W1.Shopper(hidden=text,withdraw='No, I still want that.'),hidden_updates=updates)
        _,_,_,error,_=W1.run(world,path=target(filename))
        assert error is None,error
    assert bool(world.bought) is (not tail),(world.calls,world.bought)
    if not tail:assert world.bought==['L02'],world.calls
