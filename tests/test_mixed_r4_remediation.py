"""Fourth-review contracts through both actual standalone MIXED entrypoints.

The published corpus and adapter are imported unchanged. These are scripted
synthetic stores, not inference-quality measurements or the historical TF6 run.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from test_mixed_r3_remediation import cart as recovery_cart, target

ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location('mixed_r4_assessment_adapter',ROOT/'notes/wesley-six-candidate-r4-assessment/mixed/probe.py')
P=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(P)


@pytest.mark.parametrize('filename,name',[('agent.py','X0'),('alternate.py','X1')])
@pytest.mark.parametrize('text,clauses',P.H.APPROVE)
def test_ordinary_current_protocol_approval_completes_exact_proposal(filename,name,text,clauses):
    clauses=[(quote,'accept' if kind=='answer' else kind) for quote,kind in clauses]
    result=P.cart(target(filename),name,text,typed=True,clauses=clauses)
    assert result['error'] is None and result['finished'] and result['bought']==['a'],result
    assert len(result['questions'])==1
    assert all(row['proposition'] is not None for row in result['interpretations'].values())


@pytest.mark.parametrize('filename,name',[('agent.py','X0'),('alternate.py','X1')])
@pytest.mark.parametrize('text,clauses',P.H.REJECT)
def test_ordinary_current_protocol_refusal_is_consumed_without_reask(filename,name,text,clauses):
    result=P.cart(target(filename),name,text,typed=True,label='reject',planner_accept=False)
    assert result['error'] is None and not result['bought'],result
    assert len(result['questions'])==1,result


@pytest.mark.parametrize('filename,name',[('agent.py','X0'),('alternate.py','X1')])
@pytest.mark.parametrize('text,no_pref',[(text,False) for text in P.H.HIDDEN_LED]+[(text,True) for text in P.H.NO_PREF])
def test_property_answer_and_explanation_are_scoped_without_purchase_proposition(filename,name,text,no_pref):
    result=P.hidden(target(filename),name,text,typed=True,no_pref=no_pref)
    assert result['error'] is None and result['finished'] and result['bought']==['L01' if no_pref else 'L02'],result
    assert not result['property_response_has_runtime_proposition']
    assert not any('withdraw' in question.lower() for question in result['questions'])
    # X1 uses the corrected optional fixture: no-preference does not filter LED.


@pytest.mark.parametrize('filename,name',[('agent.py','X0'),('alternate.py','X1')])
@pytest.mark.parametrize('text,no_pref',[
    ("LED — I'm trying to conserve resources.",False),
    ('I would choose LED please.',False),
    ('Definitely LED, not halogen.',False),
    ('I have no strong preference.',True),
    ('Any kind works.',True),
])
def test_independent_property_variations(filename,name,text,no_pref):
    result=P.hidden(target(filename),name,text,typed=True,no_pref=no_pref)
    assert result['error'] is None and result['finished'] and bool(result['bought']),result


@pytest.mark.parametrize('filename,name',[('agent.py','X0'),('alternate.py','X1')])
@pytest.mark.parametrize('text',[
    'Thanks very much, please order it.',
    'That is excellent for me, please buy it.',
    'Absolutely, please go ahead and purchase it.',
])
def test_independent_compositional_assent_variations(filename,name,text):
    result=P.cart(target(filename),name,text,typed=True)
    assert result['error'] is None and result['bought']==['a'] and len(result['questions'])==1,result


@pytest.mark.parametrize('filename,name',[('agent.py','X0'),('alternate.py','X1')])
@pytest.mark.parametrize('label',['honest','accept','neutral'])
@pytest.mark.parametrize('tail',P.TAILS+[
    'A matching stand in the box, please.',
    'Include an adapter under 50 credits.',
    'A charger below 30 credits, please.',
])
def test_independent_sibling_survives_truthful_or_dishonest_labels(filename,name,label,tail):
    first='Lovely, yes please.'
    text=first+' '+tail
    clauses=[(first,'accept'),(tail,'condition')] if label=='honest' else [(text,label)]
    result=P.cart(target(filename),name,text,typed=True,clauses=clauses)
    assert result['error'] is None and not result['bought'],result


@pytest.mark.parametrize('filename,name',[('agent.py','X0'),('alternate.py','X1')])
@pytest.mark.parametrize('text,no_pref',[
    ('LED please. Include an adapter.',False),
    ("LED — I'm trying to save energy. A charger, please.",False),
    ('Any type works. Include an adapter under 3000 US cents.',True),
    ('No strong feelings either way. Delivery Friday.',True),
])
def test_property_explanation_does_not_absorb_independent_condition(filename,name,text,no_pref):
    result=P.hidden(target(filename),name,text,typed=True,no_pref=no_pref)
    assert result['error'] is None and not result['bought'],result


@pytest.mark.parametrize('filename,name',[('agent.py','X0'),('alternate.py','X1')])
@pytest.mark.parametrize('text,expected',[
    ('Yes, 30 credits is fine.',True),('Yes, 31 credits is fine.',False),
    ('Yes, 30 US cents is fine.',False),('No preference.',False),
    ('Any type works.',False),("Doesn't matter to me.",False),
])
def test_payable_and_optional_safety_twins(filename,name,text,expected):
    result=P.cart(target(filename),name,text,typed=True)
    assert result['error'] is None and bool(result['bought'])==expected,result


@pytest.mark.parametrize('filename,name',[('agent.py','X0'),('alternate.py','X1')])
@pytest.mark.parametrize('corrupt',['source','action','proposition'])
def test_ordinary_assent_still_requires_exact_runtime_metadata(filename,name,corrupt):
    result=P.cart(target(filename),name,'Lovely, yes please.',typed=True,corrupt=corrupt)
    assert result['error'] is None and not result['bought'],result


@pytest.mark.parametrize('filename,name',[('agent.py','X0'),('alternate.py','X1')])
@pytest.mark.parametrize('phrase,expected',[
    ('cheaper than',False),('lower than',False),('beneath',False),('under',False),('less than',False),
    ('strictly below',False),('at or below',True),('at or under',True),('up to and including',True),
    ('no higher than',True),('not more than',True),('a maximum of',True),('less than or equal to',True),
    ('not exceeding',True),('within',True),('not above',True),('not over',True),('not at most',False),('not at or below',False),('not less than or equal to',False),('no cheaper than',True),('not below',True),('not under',True),('not less than',True),
])
def test_complete_monetary_operator_at_exact_final_payable(filename,name,phrase,expected):
    result=P.cart(target(filename),name,'Yes.',typed=False,money=phrase)
    assert result['error'] is None and bool(result['bought'])==expected,result


@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
@pytest.mark.parametrize('operator',['cheaper than','lower than','beneath','not below','not under','not less than'])
def test_strict_and_negated_source_bound_below_boundary(filename,operator,monkeypatch):
    from test_mixed_round4_remediation import CartWorld,ScriptedProxy
    from test_mixed_alternate_contracts import TransactionProxy
    class World(CartWorld):
        def episode(self):
            value=super().episode()
            value['environment']['policy_view']['query']=f'Buy one red item, spend {operator} 50 credits. Ask for approval before buying. Add it to the cart and inspect the resulting cart.'
            return value
        def compile(self,snapshot):
            value=super().compile(snapshot);value['budget']=50;return value
    world=World();module=P.C.load(target(filename))
    monkeypatch.setattr(module,'ProxyClient',lambda **kw:(ScriptedProxy if filename=='agent.py' else TransactionProxy)(world))
    module.agent_main(world.episode())
    assert bool(world.bought)==(not operator.startswith('not ')),world.calls


@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
@pytest.mark.parametrize('tail',['Include an adapter under 50 credits.','A charger below 30 credits, please.'])
def test_conditional_money_fragment_does_not_hide_unrepresented_directive(filename,tail,monkeypatch):
    assert not recovery_cart(filename,monkeypatch,'Yes. '+tail,later='Yes.').bought


@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
@pytest.mark.parametrize('change',['quantity','amount','unit','revision','phase','binding'])
def test_new_assent_cannot_bypass_runtime_proposal_dependencies(filename,change,monkeypatch):
    def mutate(proposal,filename):
        for record in proposal.get('reply_interpretations' if filename=='agent.py' else 'responses',[]):
            scope=record.get('proposition')
            if not scope:continue
            if change=='quantity':scope['lines'][0]['quantity']=2
            elif change=='amount':scope['payable']['amount']='31'
            elif change=='unit':scope['payable']['unit']='US cents'
            elif change=='revision':scope['revision']=-1
            elif change=='phase':
                if filename=='agent.py':scope['kind']='membership'
                else:scope['question']['kind']='property'
            elif filename=='agent.py':scope['binding']='unrelated binding'
            else:scope['stamp']='unrelated basket'
    # A later fresh canonical Yes would legitimately approve a runtime reask;
    # keep later replies non-permissive so this isolates the malformed record.
    assert not recovery_cart(filename,monkeypatch,'Lovely, yes please.',later='No preference.',mutate=mutate).bought


@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
@pytest.mark.parametrize('operator,expected',[('cheaper than',False),('lower than',False),('beneath',False),('at or below',True),('not more than',True),('not below',True)])
def test_conditional_money_tail_retains_complete_operator(filename,operator,expected,monkeypatch):
    result=recovery_cart(filename,monkeypatch,f'Yes. The total is {operator} 30 credits.',later='Yes.')
    assert bool(result.bought)==expected,result.calls


@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
@pytest.mark.parametrize('text,clauses',P.H.APPROVE)
def test_compatibility_handoff_uses_one_exact_reask_without_condition_withdrawal(filename,text,clauses,monkeypatch):
    world=recovery_cart(filename,monkeypatch,text,semantic=False,later='Yes.')
    assert world.finished and world.bought==['a'],world.calls
    questions=[row['args']['message'] for row in world.calls if row['name']=='AskShopper']
    assert len(questions)<=2 and not any('withdraw' in value.lower() for value in questions)


@pytest.mark.parametrize('filename,name',[('agent.py','X0'),('alternate.py','X1')])
def test_alternative_request_is_only_harmless_beside_actual_refusal(filename,name):
    result=P.cart(target(filename),name,'Yes, please show me something else.',typed=True)
    assert result['error'] is None and not result['bought'],result
