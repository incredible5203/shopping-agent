"""Fifth-review MIXED contracts through actual standalone entrypoints.

Published R11 is development evidence. Compositional and contradictory twins
test scope and ownership; these scripted worlds do not measure live inference.
"""
from __future__ import annotations

import copy
import importlib.util
from pathlib import Path

import pytest

from test_mixed_r3_remediation import cart as scoped_cart, target
from test_mixed_r4_remediation import P

ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location('mixed_r5_visible_corpus',ROOT/'notes/review-evidence/wesley-probes/round11-bc55fe9/heldout11.py')
H=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(H)
PAIRS=[('agent.py','X0'),('alternate.py','X1')]


def traced_cart(monkeypatch,filename,name,text,**kwargs):
    """Observe committed runtime state without supplying any decision to it."""
    states=[];original_load=P.C.load
    def load(path):
        module=original_load(path)
        attribute='LivePlan' if filename=='agent.py' else 'TransactionWorkflow'
        original=getattr(module,attribute)
        class Capture(original):
            def __init__(self,*args,**values):super().__init__(*args,**values);states.append(self)
        setattr(module,attribute,Capture)
        return module
    monkeypatch.setattr(P.C,'load',load)
    result=P.cart(target(filename),name,text,**kwargs)
    assert states
    state=states[-1]
    sources=state.sources if filename=='agent.py' else state.documents
    commitments=state.reply_interpretations if filename=='agent.py' else state.response_commitments
    decisions=[commitments[source] for source,document in sources.items() if document.get('value')==text and source in commitments]
    return result,decisions


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text,clauses',H.APPROVE)
def test_current_bound_approval_is_direct_not_withdrawal_recovery(filename,name,text,clauses):
    parts=[(quote,'accept' if kind=='answer' else kind) for quote,kind in clauses]
    result=P.cart(target(filename),name,text,typed=True,clauses=parts)
    assert result['error'] is None and result['finished'] and result['bought']==['a'],result
    assert len(result['questions'])==1,result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text,clauses',H.REJECT)
def test_current_refusal_is_consumed_once_without_reoffering(filename,name,text,clauses,monkeypatch):
    parts=[(quote,'reject' if kind=='answer' else kind) for quote,kind in clauses]
    result,decisions=traced_cart(monkeypatch,filename,name,text,typed=True,clauses=parts,planner_accept=False)
    assert result['error'] is None and not result['bought'] and len(result['questions'])==1,result
    assert decisions and all(row.get('vote') is False for row in decisions),decisions


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('prefix',['Please ','Kindly ','Well, please '])
@pytest.mark.parametrize('command',['do that','get this one for me','order that purchase','go ahead with that one'])
def test_commands_compose_with_courtesy_and_deictic_current_object(filename,name,prefix,command):
    result=P.cart(target(filename),name,prefix+command+'.',typed=True)
    assert result['error'] is None and result['bought']==['a'] and len(result['questions'])==1,result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text',['Skip it.','Leave it.',"I'm unhappy with that.","I'm uncomfortable with that purchase.","Don't buy it.",'I am not satisfied with that.'])
@pytest.mark.parametrize('label',['accept','reject'])
def test_negative_act_never_becomes_acceptance_from_a_dishonest_label(filename,name,text,label,monkeypatch):
    result,decisions=traced_cart(monkeypatch,filename,name,text,typed=True,label=label,planner_accept=False)
    assert result['error'] is None and not result['bought'],result
    assert not any(row.get('vote') is True for row in decisions),decisions
    if label=='reject':
        assert len(result['questions'])==1,result
        assert decisions and all(row.get('vote') is False for row in decisions),decisions


@pytest.mark.parametrize('filename,name',PAIRS)
def test_verified_clause_ownership_is_committed_before_raw_source_is_discharged(filename,name,monkeypatch):
    text="Sure, I'm happy with that. Please do it."
    parts=[("Sure, I'm happy with that",'accept'),('Please do it','accept')]
    result,decisions=traced_cart(monkeypatch,filename,name,text,typed=True,clauses=parts)
    assert result['bought']==['a'] and len(result['questions'])==1,result
    assert decisions and all(row.get('vote') is True for row in decisions),decisions
    assert all(row.get('ownership' if name=='X0' else 'journal') for row in decisions),decisions


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text',H.HIDDEN_LED[:2]+H.HIDDEN_LED[3:]+[
    'Please choose LED.', 'LED please — they run quieter.',
    'Make that LED, please.', 'I would want an LED bulb.',
])
def test_property_choice_and_scoped_rationale_need_separate_fresh_purchase_consent(filename,name,text):
    result=P.hidden(target(filename),name,text,typed=True)
    assert result['error'] is None and result['finished'] and result['bought']==['L02'],result
    assert not result['property_response_has_runtime_proposition'],result
    assert len(result['questions'])==2 and not any('withdraw' in q.casefold() for q in result['questions']),result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text',H.NO_PREF+['Either one is fine.','Anything works for me.'])
def test_optional_indifference_is_question_scoped_and_creates_no_purchase_vote(filename,name,text):
    result=P.hidden(target(filename),name,text,typed=True,no_pref=True)
    assert result['error'] is None and result['finished'] and result['bought']==['L01'],result
    assert not result['property_response_has_runtime_proposition'],result
    assert len(result['questions'])==2 and not any('withdraw' in q.casefold() for q in result['questions']),result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('label',['accept','neutral','honest','omitted'])
@pytest.mark.parametrize('tail',[
    'A matching lead.', 'A battery in the box.', 'Turbo mode.',
    'The overseas version.', 'Engrave it.', 'It must arrive tomorrow.',
    'Add insurance.', 'A charger under 40 credits, please.',
])
def test_independent_sibling_does_not_inherit_the_valid_approval_owner(filename,name,label,tail):
    first="Sure, I'm happy with that."
    text=first+' '+tail
    pieces=[(first,'accept'),(tail,'condition')] if label=='honest' else [(text,label if label!='omitted' else 'accept')]
    result=P.cart(target(filename),name,text,typed=label!='omitted',clauses=pieces)
    assert result['error'] is None and not result['bought'],result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text,no_pref',[
    ('LED for sure. A matching lead.',False),
    ('LED — they last longer. Add insurance.',False),
    ('Whatever is fine. A battery in the box.',True),
    ("I don't mind either way. The overseas version.",True),
    ('Not fussed about warranty.',True),
])
def test_property_owner_never_consumes_independent_tail_or_another_field(filename,name,text,no_pref):
    result=P.hidden(target(filename),name,text,typed=True,no_pref=no_pref)
    assert result['error'] is None and not result['bought'],result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text',H.NO_PREF)
def test_optional_disposition_is_not_required_approval(filename,name,text):
    result=P.cart(target(filename),name,text,typed=True,label='accept')
    assert result['error'] is None and not result['bought'],result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('corrupt',['source','action','proposition'])
def test_new_speech_production_requires_the_exact_delivered_metadata(filename,name,corrupt):
    result=P.cart(target(filename),name,'Please do that.',typed=True,corrupt=corrupt)
    assert result['error'] is None and not result['bought'],result


@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
@pytest.mark.parametrize('change',['quantity','amount','unit','revision','phase','binding'])
def test_new_act_retains_runtime_dependency_binding(filename,change,monkeypatch):
    def mutate(proposal,filename):
        rows=proposal.get('reply_interpretations' if filename=='agent.py' else 'responses',[])
        for row in rows:
            offered=row.get('proposition')
            if not offered:continue
            if change=='quantity':offered['lines'][0]['quantity']=2
            elif change=='amount':offered['payable']['amount']='31'
            elif change=='unit':offered['payable']['unit']='US cents'
            elif change=='revision':offered['revision']=-1
            elif change=='phase':offered['kind' if filename=='agent.py' else 'phase']='cart_read'
            else:offered['binding' if filename=='agent.py' else 'stamp']='unrelated'
    world=scoped_cart(filename,monkeypatch,'Please do that.',mutate=mutate,later='No preference.')
    assert not world.bought,world.calls


@pytest.mark.parametrize('filename,name',PAIRS)
def test_conditional_property_source_is_not_silently_hardened_by_the_fixture(filename,name):
    result=P.hidden(target(filename),name,'LED if you can — they last longer.',typed=True)
    # This particular published decoder emits hard=True. Keeping that conflict
    # unresolved is correct; its preferred value does not prove hard strength.
    assert result['error'] is None and not result['bought'],result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('tail',['',' Add insurance.',' A battery in the box.'])
def test_truthful_soft_conditional_keeps_its_strength_through_actual_entrypoint(filename,name,tail,monkeypatch):
    import x0world as W0
    import x1world as W1
    text='LED if possible — they last longer.'+tail
    saved=[];log={}
    def classify(actual,document):return [(actual,'answer' if actual==text else 'accept')]
    module=P.C.load(target(filename))
    if name=='X0':
        class World(W0.SuiteWorld):
            def compile(self,snapshot):
                proposal=super().compile(snapshot)
                for row in proposal.get('requirements',[]):
                    if row.get('id')=='bulb-led':row['hard']=False
                P.attach(proposal,snapshot,name,classify,log)
                return proposal
        world=World(shopper=W0.Shopper(revise_budget=False,hidden=text))
        original=module.LivePlan
        class Capture(original):
            def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);saved.append(self)
        monkeypatch.setattr(module,'LivePlan',Capture)
        proxy=W0.Proxy(world)
    else:
        class World(W1.SuiteWorld):
            def updates(self,snapshot):
                rows=super().updates(snapshot)
                for row in rows:
                    for change in row.get('changes',[]):
                        if change.get('target')=='test:bulb':change['value']['hard']=False
                return rows
            def propose(self,snapshot):
                proposal=super().propose(snapshot);P.attach(proposal,snapshot,name,classify,log);return proposal
        world=World(generic=True,shopper=W1.Shopper(hidden=text))
        original=module.TransactionWorkflow
        class Capture(original):
            def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);saved.append(self)
        monkeypatch.setattr(module,'TransactionWorkflow',Capture)
        clock=P.C.Clock();proxy=W1.Proxy(world,0.0,clock)
    P.C.env();P.C.install(module,proxy)
    module.agent_main(world.episode())
    assert saved
    rows=saved[-1].requirements.values() if name=='X0' else saved[-1].goals['tests'].values()
    property_rows=[row for row in rows if row.get('field')=='bulb type']
    assert property_rows and all(row.get('hard') is False for row in property_rows),property_rows
    if tail:assert not world.bought,world.calls
    else:assert world.finished and world.bought,world.calls
    assert not any(row.get('proposition') for row in log.values() if (row.get('parts') or row.get('pieces'))[0].get('quote',(row.get('parts') or row.get('pieces'))[0].get('text'))==text)
