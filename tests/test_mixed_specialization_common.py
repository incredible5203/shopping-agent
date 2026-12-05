"""Bounded common correctness; synthetic development, not strategy score evidence."""
from __future__ import annotations

import copy
import importlib.util
from pathlib import Path

import pytest

from test_mixed_r3_remediation import target
from test_mixed_r4_remediation import P
from test_mixed_r8_remediation import episode, PAIRS

ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location('mixed_common_r15', ROOT/'notes/review-evidence/wesley-probes/round15-5ae4be8/heldout15.py')
R15=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(R15)


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('first,parts',R15.APPROVE)
@pytest.mark.parametrize('meaning',["Yes, that's all I meant.",'Yes, exactly.',"Yep, just my go-ahead."])
def test_fresh_runtime_meaning_proposition_accepts_natural_semantic_answers(filename,name,first,parts,meaning,monkeypatch):
    result=episode(filename,name,first,monkeypatch,meaning=meaning,parts=[(q,'accept' if role=='answer' else role) for q,role in parts])
    # R11's exact-source argument protocol supersedes these twelve old positive
    # expectations: the scripted shopper says No to actual scoped withdrawal.
    retained=first in {'Fantastic — get that one for me.','Cool, sounds like the one.'}
    assert result['bought']==([] if retained else ['a']),result
    if retained:
        assert any('withdraw exactly these unresolved arguments' in q['message'] and q['reply']=='No, keep that condition.' for q in result['questions']),result
    elif len(result['questions'])>1:
        assert len(result['questions'])==3 and result['questions'][1]['meaning'],result
        documents=result['state'].sources if name=='X0' else result['state'].documents
        response=next(row for row in documents.values() if row.get('value')==meaning)
        proposition=response.get('reply_scope' if name=='X0' else 'response_proposition')
        assert proposition and proposition['kind']=='meaning',response


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('tail',['Include a cable.','A replacement cap.','Ω7.','Deliver tomorrow.','Make it blue.','If the warranty holds.'])
def test_meaning_semantic_label_does_not_consume_an_independent_answer_tail(filename,name,tail,monkeypatch):
    result=episode(filename,name,'Yes, I approve of that one.',monkeypatch,meaning="Yes, that's all I meant. "+tail,complete=True)
    assert not result['bought'],result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('tail',['',' Include a cable.'])
def test_generic_meaning_question_registers_and_consumes_exact_fresh_explanation(filename,name,tail,monkeypatch):
    first="Mm, looks good — I'm in."+tail;answer='That was my go-ahead.'
    attach=P.attach
    def interpreted(proposal,snapshot,candidate,classify,log,**kwargs):
        attach(proposal,snapshot,candidate,classify,log,**kwargs)
        for row in proposal.get('reply_interpretations' if name=='X0' else 'responses',[]):
            source=row.get('source_id',row.get('source'));document=snapshot['sources'][source]
            pieces=row.get('parts',row.get('pieces'))
            if document.get('value')==first:
                for piece in pieces:piece['meaning']={'role':'uncertain_act'}
            elif document.get('value')==answer:
                proposition=row.get('proposition') or {}
                row['meaning_resolution']={'origin_source':proposition.get('origin_source'),'fragment':proposition.get('fragment'),'role':'permission','direction':True}
    monkeypatch.setattr(P,'attach',interpreted)
    result=episode(filename,name,first,monkeypatch,meaning=answer,first_kind='neutral')
    assert bool(result['bought']) is (not tail),result
    assert result['questions'][1]['meaning'],result


def money_episode(filename,name,monkeypatch,answer,*,price=30,messages=2,claim=True,mutate=None,later=False,phrase='around 30 credits',cap=None,metadata_quote=None):
    questions=[];states=[]
    quote=metadata_quote or phrase
    first_reply='Only if '+phrase+'.'
    class World(P.CartWorld):
        def __init__(self):super().__init__();self.rows['a']['price']=price
        def episode(self):
            value=super().episode();value['environment']['policy_view']['query']='Buy one red item, '+phrase+'. Ask for approval before buying. Add it to the cart and inspect the resulting cart.'
            if later:value['environment']['policy_view']['query']='Buy one red item, spend at most 100 credits. Ask for approval before buying. Add it to the cart and inspect the resulting cart.'
            return value
        def compile(self,snapshot):
            value=super().compile(snapshot);value['budget']=100 if later else cap;value['questions_limit']=messages
            origin=next((key for key,document in snapshot.get('sources',{}).items() if document.get('value')==first_reply),None) if later else 'query'
            if claim and origin:value['money_uncertainties']=[{'source_id':origin,'quote':quote,'value':'30','unit':'credits'}]
            return value
        def respond(self,envelope):
            action=envelope['action']
            if action['name']=='AskShopper':
                semantic=not action['args']['message'].startswith('May I buy')
                self.reply=first_reply if later and not questions else answer if semantic else 'Yes.';questions.append((action['args']['message'],self.reply))
            result=super().respond(envelope)
            if action['name']=='AskShopper' and not action['args']['message'].startswith('May I buy'):self.approved=None
            return result
    class Proxy(P.TransactionProxy):
        def adapt(self,proposal,snapshot):
            origin=next((key for key,document in snapshot.get('sources',{}).items() if document.get('value')==first_reply),None) if later else 'query'
            if claim and origin:proposal['financial_unknown']=[{'source':origin,'quote':quote,'amount':'30','currency':'credits'}]
            if later:
                # The honest scripted planner reads the public source history,
                # then obtains a new actual quote after monetary clarification.
                sources=list(snapshot.get('sources',{}).values())
                clarification=max((document.get('step',0) for document in sources if document.get('action',{}).get('question',{}).get('kind')=='financial_relation'),default=0)
                quote_step=max((document.get('step',0) for document in sources if document.get('effect')=='cart_read'),default=0)
                if clarification>quote_step:proposal['next']={'tool':'ReadCart','args':{}}
    world=World();module=P.C.load(target(filename));original=module.LivePlan if name=='X0' else module.TransactionWorkflow
    class Capture(original):
        def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);states.append(self)
    monkeypatch.setattr(module,'LivePlan' if name=='X0' else 'TransactionWorkflow',Capture)
    if mutate:
        observe=Capture.observe
        def changed(self,*args,**kwargs):
            data=args[0] if name=='X0' else args[2]
            if data==answer:mutate(self,name)
            return observe(self,*args,**kwargs)
        Capture.observe=changed
    monkeypatch.setattr(module,'ProxyClient',lambda **kw:(P.ScriptedProxy if name=='X0' else Proxy)(world))
    module.agent_main(world.episode())
    return world,questions,states[-1]


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('answer,price,expected',[
    ('at most 30 credits',29,True),('at most 30 credits',30,True),('at most 30 credits',31,False),
    ('under 30 credits',29,True),('under 30 credits',30,False),
    ('exactly 30 credits',29,False),('exactly 30 credits',30,True),
    ('at least 29 credits and at most 30 credits',29,True),
    ('at least 30 credits',31,True),('at least 30 credits',29,False),
    ('Yes.',30,False),('around 30 credits',30,False),('at most 30 CREDITS',30,False),
    ('at most 30 credits and include a cable',30,False),
])
def test_source_bound_money_question_precedes_purchase_approval(filename,name,answer,price,expected,monkeypatch):
    world,questions,state=money_episode(filename,name,monkeypatch,answer,price=price)
    assert bool(world.bought) is expected,(world.calls,questions,state.diagnostics if name=='X1' else state.advisory_diagnostics)
    assert questions and not questions[0][0].startswith('May I buy'),questions
    if world.bought:assert len(questions)==2 and questions[1][0].startswith('May I buy'),questions


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('messages',[0,1])
def test_money_question_cannot_consume_reserved_purchase_permission(filename,name,messages,monkeypatch):
    world,questions,state=money_episode(filename,name,monkeypatch,'at most 30 credits',messages=messages)
    assert not world.bought and len(questions)<=messages


@pytest.mark.parametrize('filename,name',PAIRS)
def test_stale_money_revision_does_not_resolve_old_relation(filename,name,monkeypatch):
    def mutate(state,name):
        if name=='X0':state.engine.requirement_revision+=1
        else:state.revision+=1
    world,_,_=money_episode(filename,name,monkeypatch,'at most 30 credits',mutate=mutate)
    assert not world.bought,world.calls


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('answer,price,expected',[('at most 30 credits',30,True),('under 30 credits',30,False),('under 30 credits',29,True),('at most 30 CREDITS',29,False)])
def test_later_source_money_relation_recovers_without_reusing_old_consent(filename,name,answer,price,expected,monkeypatch):
    world,questions,state=money_episode(filename,name,monkeypatch,answer,price=price,messages=3,later=True)
    assert bool(world.bought) is expected,(world.calls,questions,state.diagnostics if name=='X1' else state.advisory_diagnostics)
    if world.bought:
        assert len(questions)==3 and questions[0][0].startswith('May I buy') and not questions[1][0].startswith('May I buy') and questions[2][0].startswith('May I buy'),questions


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('change',['revision','quantity','unit'])
def test_later_money_answer_keeps_changed_scope_unresolved(filename,name,change,monkeypatch):
    def mutate(state,name):
        if change=='revision':
            if name=='X0':state.engine.requirement_revision+=1
            else:state.revision+=1
        elif change=='quantity':
            if name=='X0':state.plan['expected_quantities']['1']=2
            else:state.goals['items']['1']['quantity']=2
        else:
            if name=='X0':state.plan['money_unit']='CREDITS'
            else:state.goals['currency']='CREDITS'
    world,questions,state=money_episode(filename,name,monkeypatch,'at most 30 credits',messages=3,later=True,mutate=mutate)
    assert not world.bought,(world.calls,questions)


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('later',[False,True])
@pytest.mark.parametrize('phrase,expected_prices',[
    ('no less than 30 credits',{30,31}),('not lower than 30 credits',{30,31}),('at least 30 credits',{30,31}),
    ('equal to 30 credits',{30}),('exactly 30 credits',{30}),
    ('at most 30 credits',{29,30}),('under 30 credits',{29}),
])
@pytest.mark.parametrize('price',[29,30,31])
def test_original_source_direction_survives_null_cap_and_a_weaker_plain_answer(filename,name,later,phrase,expected_prices,price,monkeypatch):
    world,questions,state=money_episode(filename,name,monkeypatch,'at most 30 credits',price=price,messages=3 if later else 2,later=later,phrase=phrase)
    assert bool(world.bought) is (price in expected_prices),(world.calls,questions,state.diagnostics if name=='X1' else state.advisory_diagnostics)


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('later',[False,True])
@pytest.mark.parametrize('answer,expected',[
    ('Replace "equal to 30 credits" with "at most 30 credits"',True),
    ('Replace "equal to 30 credits" with "at least 30 credits"',False),
    ('Replace "equal to 30 credits" with "at most 30 CREDITS"',False),
    ('Replace "equal to 31 credits" with "at most 30 credits"',False),
    ('Replace "30 credits" with "at most 30 credits"',False),
    ('Replace "equal to 30 credits" with "at most 30 credits". Include a cable.',False),
])
def test_only_exact_whole_object_correction_replaces_original_equality(filename,name,later,answer,expected,monkeypatch):
    world,questions,_=money_episode(filename,name,monkeypatch,answer,price=29,messages=3 if later else 2,later=later,phrase='equal to 30 credits')
    assert bool(world.bought) is expected,(world.calls,questions)


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('phrase,quote,price',[
    ('not equal to 30 credits','equal to 30 credits',30),
    ('not around 30 credits','around 30 credits',30),
    ('not under 30 credits','under 30 credits',29),
])
def test_partial_metadata_cannot_exclude_an_original_outer_negation(filename,name,phrase,quote,price,monkeypatch):
    world,questions,_=money_episode(filename,name,monkeypatch,'at most 30 credits',price=price,phrase=phrase,metadata_quote=quote)
    assert not world.bought,(world.calls,questions)


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('meaning',['No, that was a new request.','No, that is a separate condition.','Not at all; I meant a requirement.'])
def test_forged_meaning_accept_cannot_reverse_actual_negative_answer(filename,name,meaning,monkeypatch):
    result=episode(filename,name,'Yes, I approve of that one.',monkeypatch,meaning=meaning,complete=True)
    assert not result['bought'],result


@pytest.mark.parametrize('text',['Go with an LED bulb.','Go with an LED bulb. Include a cable.'])
def test_alternate_property_complement_is_question_owned(text):
    result=P.hidden(target('alternate.py'),'X1',text,typed=True)
    assert result['error'] is None,result
    assert bool(result['bought']) is (text=='Go with an LED bulb.'),result


def test_alternate_profile_revalidates_only_actual_supporting_fields():
    module=P.C.load(target('alternate.py'));world=P.CartWorld();state=module.TransactionWorkflow(world.episode()['environment']['policy_view'])
    from test_mixed_alternate_contracts import converted
    state.install(converted(world,state.snapshot()))
    state.listings[('z','')]={'opened':True,'attributes':{'shape':'rounded','power':7},'source':'s0'}
    state.install({'profile':[{'id':'z','label':'observed rounded form','fields':['shape'],'confidence':.8}]})
    witness=copy.deepcopy(state.profile_labels['z']);state.listings[('z','')]['attributes']['power']=9
    assert state.snapshot()['profile']['z']['label_witness']==witness
    state.listings[('z','')]['attributes']['shape']='square'
    assert state.snapshot()['profile']['z']['label']=='unknown'
    assert state.snapshot()['profile']['z']['confidence']==0
    state.install({'profile':[{'id':'z','label':'new observed form','fields':['shape'],'confidence':.6}]})
    assert state.snapshot()['profile']['z']['label']=='new observed form'
    assert state.snapshot()['store_profile']['advisory_only'] is True
    assert not any(test.get('source')=='s0' for test in state.goals['tests'].values())


def test_alternate_actual_observation_retires_changed_profile_and_keeps_mixed_unknown_state():
    module=P.C.load(target('alternate.py'));world=P.CartWorld();state=module.TransactionWorkflow(world.episode()['environment']['policy_view'])
    from test_mixed_alternate_contracts import converted
    state.install(converted(world,state.snapshot()))
    interface=next(row for row in state.interfaces if row['effect']=='inspect')
    action={'tool':interface['tool'],'args':{'id':'a'}}
    data=copy.deepcopy(world.rows['a'])
    state.observe(action,interface,data,False)
    fields=list(data['attributes']);field=fields[0]
    state.install({'profile':[{'id':'a','label':'observed form','fields':[field],'confidence':.8}]})
    initial=copy.deepcopy(state.profile_labels['a'])
    changed=copy.deepcopy(data);changed['price']=data['price']+1
    state.observe(action,interface,changed,False)
    assert state.profile_labels['a']['label']==initial['label']
    changed['attributes'][field]='new supporting value'
    state.observe(action,interface,changed,False)
    assert 'a' not in state.profile_labels
    profile=state.snapshot()['store_profile']
    assert profile['catalog_type']=='unknown' and profile['requires_resampling'] and profile['resample_samples_remaining']==2
    state.install({'profile':[{'id':'a','label':'revised form','fields':[field],'confidence':.6}]})
    state.listings[('z','')]={'opened':True,'attributes':{'novel':'round'},'source':'s0'}
    state.install({'profile':[{'id':'z','label':'other observed form','fields':['novel'],'confidence':.7}]})
    assert state.snapshot()['store_profile']['catalog_type']=='mixed'
    state.listings[('u','')]={'opened':True,'attributes':{},'source':'s0'}
    assert 'unknown' in state.snapshot()['store_profile']['categories']
