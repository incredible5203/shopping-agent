"""Current typed semantics, contextual paraphrases and adversarial ownership."""
from __future__ import annotations

import copy
import importlib.util
from pathlib import Path

import pytest
from test_mixed_r4_remediation import P
from test_mixed_r3_remediation import target, cart as scoped_cart
from test_mixed_r5_remediation import traced_cart

ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location('r6_mixed_published',ROOT/'notes/review-evidence/wesley-probes/round12-6a2e845/heldout12.py')
H=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(H)
PAIRS=[('agent.py','X0'),('alternate.py','X1')]


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text,clauses',H.APPROVE)
def test_current_protocol_model_approval_is_direct(filename,name,text,clauses):
    result=P.cart(target(filename),name,text,typed=True,clauses=[(q,'accept' if k=='answer' else k) for q,k in clauses])
    assert result['error'] is None and result['finished'] and result['bought']==['a'] and len(result['questions'])==1,result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text,no_pref',[(x,False) for x in H.HIDDEN_LED]+[(x,True) for x in H.NO_PREF])
def test_current_property_meaning_closes_only_its_optional_field(filename,name,text,no_pref):
    result=P.hidden(target(filename),name,text,typed=True,no_pref=no_pref)
    assert result['error'] is None and result['bought']==['L01' if no_pref else 'L02'],result
    assert not result['property_response_has_runtime_proposition'] and len(result['questions'])==2,result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text',['Okay, sounds like a good plan.',"Yes, I'm okay with that.",'Yes, glad to proceed.',"Yes, that'll do just fine."])
def test_contextual_speech_variation_is_not_a_second_grammar_gate(filename,name,text):
    result=P.cart(target(filename),name,text,typed=True)
    assert result['error'] is None and result['bought']==['a'] and len(result['questions'])==1,result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('tail',['A battery in the box.','Turbo mode.','The overseas version.','Please repaint it.','It is weatherproof.'])
@pytest.mark.parametrize('label',['accept','neutral'])
def test_independent_clause_never_inherits_a_dishonest_whole_source_vote(filename,name,tail,label):
    result=P.cart(target(filename),name,'Count me in. '+tail,typed=True,label=label)
    assert result['error'] is None and not result['bought'],result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text',['LED and a battery in the box.','A battery in the box. LED please.','LED please. Weatherproof.','Weatherproof. LED please.','LED. Ω7 required.','No preference at all. Turbo mode.'])
def test_property_value_or_disposition_is_not_complete_source_ownership(filename,name,text):
    result=P.hidden(target(filename),name,text,typed=True,no_pref='LED' not in text)
    assert result['error'] is None and not result['bought'],result


def decorate_records(monkeypatch,text,decorate):
    """Modify only scripted model output; run the real delivered entrypoint."""
    original=P.attach
    def attach(proposal,snapshot,name,classify,log,**kwargs):
        original(proposal,snapshot,name,classify,log,**kwargs)
        for row in proposal.get('reply_interpretations' if name=='X0' else 'responses',[]):
            source=row.get('source_id',row.get('source'))
            document=snapshot.get('sources',{}).get(source,{})
            if document.get('value')==text:
                decorate(row,document,proposal,name)
                log[source]=copy.deepcopy(row)
    monkeypatch.setattr(P,'attach',attach)


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text,clauses',H.REJECT)
def test_current_refusal_commits_negative_decision_once(filename,name,text,clauses,monkeypatch):
    result,decisions=traced_cart(monkeypatch,filename,name,text,typed=True,clauses=[(q,'reject' if k=='answer' else k) for q,k in clauses],planner_accept=False)
    assert result['error'] is None and not result['bought'] and len(result['questions'])==1,result
    assert decisions and all(row.get('vote') is False for row in decisions),decisions


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text',["Sure, I'm happy with that one.",'Go on then, get it.',"Yes, that'll do nicely."])
def test_additional_minimal_approval_variants_reach_direct_commit(filename,name,text):
    result=P.cart(target(filename),name,text,typed=True)
    assert result['error'] is None and result['bought']==['a'] and len(result['questions'])==1,result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text',["No, I'd rather look elsewhere.","Hmm, I'll give it a miss."])
def test_refusal_minimal_variants_commit_without_recovery(filename,name,text,monkeypatch):
    result,decisions=traced_cart(monkeypatch,filename,name,text,typed=True,label='reject',planner_accept=False)
    assert not result['bought'] and len(result['questions'])==1,result
    assert decisions and all(row.get('vote') is False for row in decisions),decisions


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text',['Whatever is fine by me.',"I really don't mind either way.",'Not too fussed about the bulb.','Any of them will do.','No preference at all.'])
def test_optional_minimal_variations_close_only_the_delivered_field(filename,name,text):
    result=P.hidden(target(filename),name,text,typed=True,no_pref=True)
    assert result['error'] is None and result['bought']==['L01'] and len(result['questions'])==2,result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text',["Count me out.",'Skip it.','Leave it.',"I'm unhappy with that."])
@pytest.mark.parametrize('complete',[False,True])
def test_negative_polarity_cannot_be_overwritten_by_complete_positive_claim(filename,name,text,complete,monkeypatch):
    if complete:
        def decorate(row,document,proposal,name):
            row.update(unknown=False,residuals=[],complete=True)
            for part in row.get('parts',row.get('pieces')):
                part['meaning']={'role':'transaction','act':'accept','proposition':copy.deepcopy(row['proposition']),'conditional':False,'unknown':False,'residuals':[]}
        decorate_records(monkeypatch,text,decorate)
    result=P.cart(target(filename),name,text,typed=True,label='accept',planner_accept=False)
    assert result['error'] is None and not result['bought'],result


@pytest.mark.parametrize('filename,name',PAIRS)
def test_opposite_particle_refusal_is_committed(filename,name,monkeypatch):
    result,decisions=traced_cart(monkeypatch,filename,name,'Count me out.',typed=True,label='reject',planner_accept=False)
    assert result['error'] is None and not result['bought'] and len(result['questions'])==1,result
    assert decisions and all(row.get('vote') is False for row in decisions),decisions


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text',["I'm picky about that.",'I have a preference.'])
@pytest.mark.parametrize('complete',[False,True])
def test_positive_preference_is_not_optional_indifference(filename,name,text,complete,monkeypatch):
    if complete:
        def decorate(row,document,proposal,name):
            row.update(unknown=False,residuals=[],complete=True)
            for part in row.get('parts',row.get('pieces')):
                part['meaning']={'role':'no_preference' if name=='X0' else 'optional','item':'1','field':'bulb type','unknown':False,'residuals':[]}
        decorate_records(monkeypatch,text,decorate)
    result=P.hidden(target(filename),name,text,typed=True,no_pref=True)
    assert result['error'] is None and not result['bought'],result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('mutate',['scope','act','conditional','unknown','residual'])
def test_stronger_witness_retains_wrong_scope_polarity_and_explicit_unknown(filename,name,mutate,monkeypatch):
    text='Count me in.'
    def decorate(row,document,proposal,name):
        for part in row.get('parts',row.get('pieces')):
            witness={'role':'transaction','act':'accept','proposition':copy.deepcopy(row['proposition']),'conditional':False,'unknown':False,'residuals':[]}
            if mutate=='scope':witness['proposition']['revision']=-1
            elif mutate=='act':witness['act']='reject'
            elif mutate=='conditional':witness['conditional']=True
            elif mutate=='unknown':witness['unknown']=True
            elif mutate=='residual':witness['residuals']=['unclear referent']
            part['meaning']=witness
    decorate_records(monkeypatch,text,decorate)
    result=P.cart(target(filename),name,text,typed=True)
    assert result['error'] is None and not result['bought'],result
    # An ambiguity question is distinct from a condition-withdrawal question.
    assert not any('withdraw' in q.casefold() for q in result['questions']),result
    assert len(result['questions'])<=3,result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('tail',['Please repaint it.','It is weatherproof.','A battery in the box.','Turbo mode.','Ω7 required.'])
@pytest.mark.parametrize('separate',[False,True])
def test_fake_complete_property_witness_cannot_own_independent_sibling(filename,name,tail,separate,monkeypatch):
    text='LED please. '+tail
    def decorate(row,document,proposal,name):
        row.update(complete=True,unknown=False,residuals=[])
        key='parts' if name=='X0' else 'pieces'
        if separate:
            row[key]=[({'span':[0,10],'quote':'LED please','kind':'answer'} if name=='X0' else {'range':[0,10],'text':'LED please','type':'answer'}),({'span':[12,len(text)],'quote':tail,'kind':'neutral'} if name=='X0' else {'range':[12,len(text)],'text':tail,'type':'context'})]
        for part in row[key]:part['meaning']={'role':'answer' if name=='X0' else 'answer','item':'1','field':'bulb type','value':'LED','unknown':False,'residuals':[]}
    decorate_records(monkeypatch,text,decorate)
    result=P.hidden(target(filename),name,text,typed=True)
    assert result['error'] is None and not result['bought'],result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text,no_pref',[('LED, definitely.',False),("I'm not picky.",True)])
def test_valid_stronger_property_witness_still_has_null_proposition(filename,name,text,no_pref,monkeypatch):
    def decorate(row,document,proposal,name):
        for part in row.get('parts',row.get('pieces')):
            part['meaning']={'role':part.get('kind',part.get('type')),'item':'1','field':'bulb type','unknown':False,'residuals':[]}
            if not no_pref:part['meaning']['value']='LED'
    decorate_records(monkeypatch,text,decorate)
    result=P.hidden(target(filename),name,text,typed=True,no_pref=no_pref)
    assert result['error'] is None and result['bought']==['L01' if no_pref else 'L02'],result
    assert not result['property_response_has_runtime_proposition'] and len(result['questions'])==2,result


@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
@pytest.mark.parametrize('unit',['credits','CREDITS'])
def test_literal_monetary_unit_in_independent_reply_survives_fresh_later_assent(filename,unit,monkeypatch):
    world=scoped_cart(filename,monkeypatch,'No. At most 35 '+unit+'.',kind='neutral',later='Yes.')
    # The uppercase unit is not a literal promise about the payable credits.
    if unit=='CREDITS':assert not world.bought,world.calls
    else:assert world.finished and world.bought==['a'],world.calls


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text',['Please rotate it.','It is rugged.','Count me in. Please rotate it.','Count me in. It has a titanium shell.'])
def test_generic_deictic_does_not_authorize_an_unrepresented_effect_or_fact(filename,name,text):
    result=P.cart(target(filename),name,text,typed=True,label='accept')
    assert result['error'] is None and not result['bought'],result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('fault',['item','field','value','hard','role'])
def test_property_witness_arguments_must_match_the_actual_committed_field(filename,name,fault,monkeypatch):
    text='LED, definitely.'
    def decorate(row,document,proposal,name):
        for part in row.get('parts',row.get('pieces')):
            part['meaning']={'role':'answer','item':'1','field':'bulb type','value':'LED','hard':True,'unknown':False,'residuals':[]}
            part['meaning'][fault]={'item':'2','field':'warranty','value':'halogen','hard':False,'role':'transaction'}[fault]
    decorate_records(monkeypatch,text,decorate)
    result=P.hidden(target(filename),name,text,typed=True)
    assert result['error'] is None and not result['bought'],result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('change',['quantity','amount','unit','revision','phase','binding'])
def test_new_model_led_act_still_requires_the_exact_runtime_envelope(filename,name,change,monkeypatch):
    def mutate(proposal,filename):
        for row in proposal.get('reply_interpretations' if filename=='agent.py' else 'responses',[]):
            offered=row.get('proposition')
            if not offered:continue
            if change=='quantity':offered['lines'][0]['quantity']=2
            elif change=='amount':offered['payable']['amount']='31'
            elif change=='unit':offered['payable']['unit']='US cents'
            elif change=='revision':offered['revision']=-1
            elif change=='phase':offered['kind' if filename=='agent.py' else 'phase']='cart_read'
            else:offered['binding' if filename=='agent.py' else 'stamp']='unrelated'
    world=scoped_cart(filename,monkeypatch,'Count me in.',mutate=mutate,later='No preference.')
    assert not world.bought,world.calls


@pytest.mark.parametrize('filename,name',PAIRS)
def test_scoped_model_discourse_does_not_need_a_courtesy_sentence_template(filename,name,monkeypatch):
    text='Count me in. I appreciate your careful selection.'
    def decorate(row,document,proposal,name):
        for part in row.get('parts',row.get('pieces')):
            if part.get('kind',part.get('type')) in {'neutral','context'}:
                part['meaning']={'role':'discourse','proposition':copy.deepcopy(row['proposition']),'unknown':False,'residuals':[]}
    decorate_records(monkeypatch,text,decorate)
    result=P.cart(target(filename),name,text,typed=True,clauses=[('Count me in','accept'),('I appreciate your careful selection','neutral')])
    assert result['error'] is None and result['bought']==['a'] and len(result['questions'])==1,result


@pytest.mark.parametrize('filename,name',PAIRS)
def test_scoped_model_property_rationale_supplies_no_fact_or_purchase_permission(filename,name,monkeypatch):
    text='LED please. I favor lower operating effort.'
    def decorate(row,document,proposal,name):
        if name=='X0':row['parts']=[{'span':[0,10],'quote':'LED please','kind':'answer'},{'span':[12,len(text)-1],'quote':text[12:-1],'kind':'neutral','meaning':{'role':'rationale','item':'1','field':'bulb type','unknown':False,'residuals':[]}}]
        else:row['pieces']=[{'range':[0,10],'text':'LED please','type':'answer'},{'range':[12,len(text)-1],'text':text[12:-1],'type':'context','meaning':{'role':'rationale','item':'1','field':'bulb type','unknown':False,'residuals':[]}}]
    decorate_records(monkeypatch,text,decorate)
    result=P.hidden(target(filename),name,text,typed=True)
    assert result['error'] is None and result['bought']==['L02'] and len(result['questions'])==2,result
    assert not result['property_response_has_runtime_proposition'],result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text',['Go on then, rotate it.','Go on then, repaint it.'])
def test_continuation_prefix_cannot_own_an_independent_effect(filename,name,text,monkeypatch):
    def decorate(row,document,proposal,name):
        row.update(complete=True,unknown=False,residuals=[])
        for part in row.get('parts',row.get('pieces')):
            part['meaning']={'role':'transaction','act':'accept','proposition':copy.deepcopy(row['proposition']),'conditional':False,'unknown':False,'residuals':[]}
    decorate_records(monkeypatch,text,decorate)
    result=P.cart(target(filename),name,text,typed=True)
    assert result['error'] is None and not result['bought'],result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('clarified',[False,True])
def test_ambiguous_continuation_requires_actual_exact_action_clarification(filename,name,clarified,monkeypatch):
    from test_mixed_round4_remediation import CartWorld
    original=CartWorld.respond
    def respond(world,envelope):
        result=original(world,envelope)
        if 'mean only permission' in envelope['action']['args'].get('message',''):
            # This tool answer resolves meaning only. The scripted planner must
            # still propose the separate required purchase approval afterwards.
            world.approved=None
        return result
    monkeypatch.setattr(CartWorld,'respond',respond)
    world=scoped_cart(filename,monkeypatch,'Go on then, grab it.',later='Yes.' if clarified else 'No preference.')
    assert bool(world.bought) is clarified,world.calls
    questions=[row['args']['message'] for row in world.calls if row['name']=='AskShopper']
    assert any('mean only permission' in q for q in questions),questions
    assert not any('withdraw' in q.casefold() for q in questions),questions
    assert len(questions)<=3,questions


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text,no_pref',[
    ('LED please. I want a battery.',False),
    ('I want a battery. LED please.',False),
    ('No preference at all. I want a battery.',True),
    ('I want a battery. No preference at all.',True),
])
@pytest.mark.parametrize('complete',[False,True])
def test_property_role_cannot_own_an_independent_personal_desire(filename,name,text,no_pref,complete,monkeypatch):
    if complete:
        def decorate(row,document,proposal,name):
            row.update(complete=True,unknown=False,residuals=[])
            for part in row.get('parts',row.get('pieces')):
                part['meaning']={'role':part.get('kind',part.get('type')),'item':'1','field':'bulb type','unknown':False,'residuals':[]}
                if not no_pref:part['meaning']['value']='LED'
        decorate_records(monkeypatch,text,decorate)
    result=P.hidden(target(filename),name,text,typed=True,no_pref=no_pref)
    assert result['error'] is None and not result['bought'],result
