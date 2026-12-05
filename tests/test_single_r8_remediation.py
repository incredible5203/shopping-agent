"""Eighth SINGLE source-role recovery and complete monetary relation controls.

Published R14 is development input. Every model/tool here is a local scripted
adapter; the assertions do not measure provider inference or competition score.
"""
import ast
import json
from pathlib import Path

import pytest
from test_single_six_remediation import candidate, run, chosen
from test_single_r6_remediation import decision
from test_independent_family_contracts import World, TraceProxy, product

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT/'notes/review-evidence/wesley-probes/round14-0e4b26d/heldout14.py'
R14 = {n.targets[0].id: ast.literal_eval(n.value) for n in ast.parse(CORPUS.read_text()).body if isinstance(n, ast.Assign)}


@pytest.mark.parametrize('operator,strict', [(x.split('459 PHP')[0], False) for x in R14['INCLUSIVE'] if '459 PHP' in x and not x.startswith(('459 PHP', 'a 459 PHP'))]+[(x.split('459 PHP')[0], True) for x in R14['STRICT'] if not x.startswith('below the')]+[('below the ', True)])
@pytest.mark.parametrize('price', [99,100,101])
@pytest.mark.parametrize('decoded_strict', [False,True])
def test_initial_complete_operator_is_independent_of_decoder_strictness(candidate, monkeypatch, operator, strict, price, decoded_strict):
    world=World(products=[product(price=price)])
    world.query='Buy one red widget '+operator+'100 credits'+(' mark' if operator=='below the ' else '')+'.'
    run(candidate,monkeypatch,world,lambda c:c['rules'].update(budget_strict=decoded_strict))
    assert bool(world.purchases) is (price<100 or price==100 and not strict)


@pytest.mark.parametrize('text,strict', [('100 credits being the most I\'ll pay',False),('a 100 credits cap',False),('short of 100 credits',True),('below the 100 credits mark',True),('never more than 100 credits',False),('no pricier than 100 credits',False),('no dearer than 100 credits',False)])
@pytest.mark.parametrize('price',[99,100,101])
def test_full_literal_boundary_operator_spans(candidate,monkeypatch,text,strict,price):
    world=World(products=[product(price=price)]);world.query='Buy one red widget '+text+'.'
    run(candidate,monkeypatch,world)
    assert bool(world.purchases) is (price<100 or price==100 and not strict)


@pytest.mark.parametrize('operator',['short of','below the','never more than','no pricier than','no dearer than'])
@pytest.mark.parametrize('price',[39,40,41])
@pytest.mark.parametrize('cropped',[False,True])
def test_live_revision_reads_whole_comparison_and_needs_new_approval(candidate,monkeypatch,operator,price,cropped):
    text='Set my budget '+operator+' 40 credits'+(' mark' if operator=='below the' else '')+'.'
    world=World(products=[product(price=price)],approval=True)
    world.shopper=lambda message:text if world.reply_count==0 else 'Yes.'
    class Proxy(TraceProxy):
        def output(self,payload):
            value=super().output(payload);context=json.loads(payload['messages'][-1]['content'])
            if context.get('reply')==text:
                value={'answers':[],'changes':[{'target':'budget','action':'replace','value':40,'unit':'credits','budget_strict':False,'quote':'40 credits' if cropped else text}], 'conditions':[], 'source_clauses':[{'kind':'change','quote':text.rstrip('.')}], 'conditions_accounted':True}
            return value
    run(candidate,monkeypatch,world,proxy=Proxy,limit=38)
    strict=operator in {'short of','below the'}
    assert bool(world.purchases) is (price<40 or price==40 and not strict)
    if world.purchases: assert world.reply_count>=2


@pytest.mark.parametrize('phrase',['at least','more than','not under','not short of','not below the','near','roughly','exactly','equal to','between','north of'])
@pytest.mark.parametrize('price',[99,100,101])
def test_unrepresented_direction_exactness_or_uncertainty_never_becomes_ceiling(candidate,monkeypatch,phrase,price):
    world=World(products=[product(price=price)]);world.query='Buy one red widget '+phrase+' 100 credits.'
    run(candidate,monkeypatch,world)
    assert not world.purchases


@pytest.mark.parametrize('text,clauses',R14['APPROVE'])
@pytest.mark.parametrize('format',['current','rich'])
def test_published_approval_recovers_through_distinct_meaning_then_fresh_consent(candidate,monkeypatch,text,clauses,format):
    world=World(approval=True);world.query='Buy one red widget within 100 credits. Ask for approval before buying. Use at most three questions.'
    world.shopper=lambda message:text if world.reply_count==0 else 'Yes.'
    class Proxy(TraceProxy):
        def output(self,payload):
            value=super().output(payload);c=json.loads(payload['messages'][-1]['content'])
            if c.get('reply')==text:value=decision(c,clauses,format)
            return value
    _,events=run(candidate,monkeypatch,world,lambda c:c['rules'].update(questions_limit=3),Proxy,limit=38)
    assert chosen(world)['id']=='a'
    assert world.reply_count<=3
    assert not any('withdraw' in str(c['args']).lower() for c in world.calls)
    meanings=[c for c in world.calls if 'Meaning check only:' in str(c['args'])]
    if meanings:
        assert world.reply_count==3
        assert any(e.get('role')=='decision' for e in events if e.get('event')=='meaning_resolved') or any('meaning_resolved' in str(e) for e in events)


@pytest.mark.parametrize('text,clauses',R14['REJECT'])
@pytest.mark.parametrize('permit',[False,True])
def test_refusal_meaning_confirmation_preserves_negative_and_new_proposal_permission(candidate,monkeypatch,text,clauses,permit):
    world=World(products=[product('a',price=85),product('b',price=70)],approval=True)
    world.shopper=lambda message:text if world.reply_count==0 else 'Yes.' if 'Meaning check only:' in message else 'Yes.' if permit else 'No.'
    class Proxy(TraceProxy):
        def output(self,payload):
            value=super().output(payload);c=json.loads(payload['messages'][-1]['content'])
            if c.get('reply')==text:value=decision(c,clauses,'rich',answer=False)
            return value
    run(candidate,monkeypatch,world,lambda c:c['rules'].update(questions_limit=4),Proxy,limit=38)
    assert bool(world.purchases) is permit
    if permit:assert chosen(world)['id']=='b'
    assert not any('withdraw' in str(c['args']).lower() for c in world.calls)


@pytest.mark.parametrize('round_name',['round10','round11','round12','round13','round14'])
@pytest.mark.parametrize('shape',['whole','split'])
def test_all_published_independent_duties_survive_false_answer_labels(candidate,monkeypatch,round_name,shape):
    directory=next((ROOT/'notes/review-evidence/wesley-probes').glob(round_name+'-*'))
    path=next(directory.glob('heldout*.py'))
    corpus={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(path.read_text()).body if isinstance(n,ast.Assign)}
    for text,clauses in corpus['CONDITION']:
        world=World(approval=True);world.shopper=lambda message:text if world.reply_count==0 else 'No, keep that condition.' if 'withdraw' in message.lower() else 'Yes.'
        class Proxy(TraceProxy):
            def output(self,payload):
                value=super().output(payload);c=json.loads(payload['messages'][-1]['content'])
                if c.get('reply')==text:value=decision(c,[(text.rstrip('.'),'answer')] if shape=='whole' else [(q,'answer' if k=='condition' else k) for q,k in clauses],'rich')
                return value
        run(candidate,monkeypatch,world,proxy=Proxy,limit=38)
        assert not world.purchases,text


@pytest.mark.parametrize('reply',['I do not know what you mean.','No.','I cannot tell.','Yes, but include a printed invoice.','That was approval. Include a spare charger.'])
def test_meaning_unknown_denial_and_new_duty_are_not_cleared_by_false_model_positive(candidate,monkeypatch,reply):
    text='Yes, I approve of that one.';world=World(approval=True)
    world.shopper=lambda message:text if world.reply_count==0 else reply if 'Meaning check only:' in message else 'Yes.'
    class Proxy(TraceProxy):
        def output(self,payload):
            value=super().output(payload);c=json.loads(payload['messages'][-1]['content'])
            if c.get('reply')==text:value=decision(c,[(text.rstrip('.'),'answer')],'rich')
            if c.get('reply')==reply:value=decision(c,[(reply.rstrip('.'),'answer')],'rich')
            return value
    run(candidate,monkeypatch,world,proxy=Proxy,limit=38)
    assert not world.purchases


@pytest.mark.parametrize('remaining',[0,1])
def test_recovery_does_not_spend_mandatory_fresh_approval_reserve(candidate,monkeypatch,remaining):
    text='Yes, I approve of that one.';world=World(approval=True)
    world.shopper=lambda message:text if world.reply_count==0 else 'Yes.'
    class Proxy(TraceProxy):
        def output(self,payload):
            value=super().output(payload);c=json.loads(payload['messages'][-1]['content'])
            if c.get('reply')==text:value=decision(c,[(text.rstrip('.'),'answer')],'rich')
            return value
    run(candidate,monkeypatch,world,lambda c:c['rules'].update(questions_limit=1+remaining),Proxy,limit=38)
    assert not world.purchases
    assert world.reply_count<=1+remaining


@pytest.mark.parametrize('phrase', ['under the 100 credits limit','strictly below 100 credits cap','under 100 credits limit','below the 100 credits ceiling'])
@pytest.mark.parametrize('price',[99,100,101])
def test_articles_and_cap_suffixes_never_erase_strict_relation(candidate,monkeypatch,phrase,price):
    world=World(products=[product(price=price)]);world.query='Buy one red widget '+phrase+'.'
    run(candidate,monkeypatch,world)
    assert bool(world.purchases) is (price<100)


@pytest.mark.parametrize('phrase',['florbidly 100 credits','definitely north of 100 credits','not never more than 100 credits','100 credits or more','under the 100 credits inclusive'])
def test_unowned_or_contradictory_operand_never_inherits_decoded_inclusive_flag(candidate,monkeypatch,phrase):
    world=World(products=[product(price=100)]);world.query='Buy one red widget '+phrase+'.'
    run(candidate,monkeypatch,world,lambda c:c['rules'].update(budget_strict=False))
    assert not world.purchases


@pytest.mark.parametrize('shorthand',['budget 100 credits','budget of 100 credits','budget is 100 credits','budget: 100 credits'])
def test_clear_budget_shorthand_retains_legacy_upper_direction(candidate,monkeypatch,shorthand):
    world=World(products=[product(price=100)]);world.query='Buy one red widget. My '+shorthand+'.'
    run(candidate,monkeypatch,world)
    assert chosen(world)['id']=='a'


@pytest.mark.parametrize('text,clauses',R14['APPROVE'])
@pytest.mark.parametrize('correction',['That was my approval, not a new requirement.','It just answers your question: yes, please buy it. Nothing else.','There is no requirement. Please buy it.'])
@pytest.mark.parametrize('fresh_permission',[False,True])
def test_registered_natural_meaning_correction_is_not_final_permission(candidate,monkeypatch,text,clauses,correction,fresh_permission):
    world=World(approval=True)
    world.shopper=lambda message:text if world.reply_count==0 else correction if 'Meaning check only:' in message else 'Yes.' if fresh_permission else 'No.'
    class Proxy(TraceProxy):
        def output(self,payload):
            value=super().output(payload);c=json.loads(payload['messages'][-1]['content'])
            if c.get('reply')==text:value=decision(c,clauses,'rich')
            return value
    run(candidate,monkeypatch,world,lambda c:c['rules'].update(questions_limit=3),Proxy,limit=38)
    meaning=any('Meaning check only:' in str(call['args']) for call in world.calls)
    assert bool(world.purchases) is (fresh_permission or not meaning)
    if meaning:
        assert world.reply_count==3
        assert not any('withdraw' in str(call['args']).lower() for call in world.calls)


@pytest.mark.parametrize('tail',['Include a printed invoice.','It has to arrive tomorrow.','Make it waterproof.','Add another unit.'])
def test_natural_role_correction_does_not_consume_a_separate_new_duty(candidate,monkeypatch,tail):
    text='Yes, I approve of that one.'
    correction='It just answers your question: yes, please buy it. Nothing else. '+tail
    world=World(approval=True)
    world.shopper=lambda message:text if world.reply_count==0 else correction if 'Meaning check only:' in message else 'Yes.'
    class Proxy(TraceProxy):
        def output(self,payload):
            value=super().output(payload);c=json.loads(payload['messages'][-1]['content'])
            if c.get('reply') in {text,correction}:value=decision(c,[(c['reply'].rstrip('.'),'answer')],'rich')
            return value
    run(candidate,monkeypatch,world,proxy=Proxy,limit=38)
    assert not world.purchases


@pytest.mark.parametrize('suffix',['we stream a lot','we use it regularly','we plan ahead'])
@pytest.mark.parametrize('independent',['','; include an invoice','; it must arrive tomorrow'])
def test_explanation_recovery_keeps_committed_field_and_independent_duties(candidate,monkeypatch,suffix,independent):
    text='premium — '+suffix+independent+'.'
    world=World(products=[product('a',price=30),product('b',price=40)],approval=True,constraints=[])
    for row,grade in zip(world.products,['basic','premium']):row['attributes']['grade']=grade
    world.query='Buy one widget within 100 credits. Ask about grade. Ask for approval before buying. Use at most three questions.'
    world.shopper=lambda message:'Yes.' if 'Meaning check only:' in message else text if 'observed property grade' in message else 'No, keep that condition.' if 'withdraw' in message.lower() else 'Yes.'
    class Proxy(TraceProxy):
        def output(self,payload):
            value=super().output(payload);c=json.loads(payload['messages'][-1]['content'])
            if c.get('reply')==text:
                value={'answers':[],'changes':[{'target':'new:1:grade','action':'add','field':'grade','value':'premium','op':'eq','unit':'','hard':True,'quote':'premium'}], 'conditions':[], 'source_clauses':[{'kind':'change','quote':'premium'},{'kind':'neutral','quote':suffix+independent}], 'conditions_accounted':True}
            if 'listing' in c:
                for relation in value.get('relations',[]):relation['values']=[]
            return value
    def mutate(c):
        c['rules']['questions_limit']=3;c['clarifications']=[{'item':'1','field':'grade','hint_quote':'grade'}]
    run(candidate,monkeypatch,world,mutate,Proxy,limit=42)
    assert bool(world.purchases) is (not independent)
    if world.purchases:
        assert chosen(world)['id']=='b'
        assert any('Meaning check only:' in str(call['args']) for call in world.calls)
        assert world.reply_count==3


@pytest.mark.parametrize('fault',['price','unit','quantity','phase','source_args'])
def test_meaning_receipt_must_match_registered_source_and_live_proposal(candidate,monkeypatch,fault):
    from decimal import Decimal
    text='Yes, I approve of that one.';world=World(approval=True)
    world.shopper=lambda message:text if world.reply_count==0 else 'Yes.'
    primary=hasattr(candidate,'VerificationFSM')
    engine=candidate.VerificationFSM if primary else candidate.PrecisionProofs
    method='send' if primary else 'call'
    original=getattr(engine,method)
    applied=[]
    def intercept(self,*args,**kwargs):
        result=original(self,*args,**kwargs)
        if 'Meaning check only:' in str(args) and not applied:
            applied.append(True)
            if fault=='price':
                if primary:next(iter(self.listings.values())).price+=Decimal(1)
                else:next(iter(self.offers.values()))['price']+=Decimal(1)
            elif fault=='unit':
                if primary:next(iter(self.listings.values())).currency='other'
                else:next(iter(self.offers.values()))['unit']='other'
            elif fault=='quantity':self.items['1']['quantity']=2
            elif fault=='phase':self.contract['procedures'][0]['when']='before_decline'
            elif fault=='source_args':
                (self.sources if primary else self.journal)[self.step]['args']={'message':'Different, unregistered proposition'}
        return result
    monkeypatch.setattr(engine,method,intercept)
    class Proxy(TraceProxy):
        def output(self,payload):
            value=super().output(payload);c=json.loads(payload['messages'][-1]['content'])
            if c.get('reply')==text:value=decision(c,[(text.rstrip('.'),'answer')],'rich')
            return value
    run(candidate,monkeypatch,world,proxy=Proxy,limit=38)
    assert applied
    assert not world.purchases


@pytest.mark.parametrize('operator',['at least','florbidly','north of','under'])
@pytest.mark.parametrize('cropped',[False,True])
def test_ambiguous_live_bound_is_not_rewritten_as_an_inclusive_confirmation(candidate,monkeypatch,operator,cropped):
    text='Set my budget '+operator+' 40 credits'+(' inclusive' if operator=='under' else '')+'.'
    world=World(products=[product(price=30)],approval=True)
    world.shopper=lambda message:text if world.reply_count==0 else 'Yes.'
    class Proxy(TraceProxy):
        def output(self,payload):
            value=super().output(payload);c=json.loads(payload['messages'][-1]['content'])
            if c.get('reply')==text:
                value={'answers':[],'changes':[{'target':'budget','action':'replace','value':40,'unit':'credits','budget_strict':False,'quote':'40 credits' if cropped else text}], 'conditions':[], 'source_clauses':[{'kind':'change','quote':text.rstrip('.')}], 'conditions_accounted':True}
            return value
    run(candidate,monkeypatch,world,proxy=Proxy,limit=38)
    assert not world.purchases


@pytest.mark.parametrize('second',['keep my budget florbidly 40 credits','keep my budget strictly below 40 credits'])
def test_a_second_unrepresented_money_operand_cannot_borrow_the_first_upper_bound(candidate,monkeypatch,second):
    world=World(products=[product(price=60)])
    world.query='Buy one red widget within 100 credits, and '+second+'.'
    run(candidate,monkeypatch,world)
    assert not world.purchases


@pytest.mark.parametrize('unit',['US cents','tokens','CREDITS','other points'])
@pytest.mark.parametrize('head',['total','price','cost','budget'])
def test_source_financial_operand_with_an_unrepresented_literal_unit_blocks(candidate,monkeypatch,head,unit):
    world=World(products=[product(price=30)])
    world.query='Buy one red widget within 100 credits, and keep the '+head+' under 40 '+unit+'.'
    run(candidate,monkeypatch,world)
    assert not world.purchases


@pytest.mark.parametrize('unit',['US cents','tokens','CREDITS'])
def test_live_foreign_financial_limit_cannot_be_confirmed_as_a_credit_cap(candidate,monkeypatch,unit):
    text='Set my budget under 40 '+unit+'.';world=World(products=[product(price=30)],approval=True)
    world.shopper=lambda message:text if world.reply_count==0 else 'Yes.'
    class Proxy(TraceProxy):
        def output(self,payload):
            value=super().output(payload);c=json.loads(payload['messages'][-1]['content'])
            if c.get('reply')==text:
                value={'answers':[],'changes':[{'target':'budget','action':'replace','value':40,'unit':'credits','budget_strict':False,'quote':text}], 'conditions':[], 'source_clauses':[{'kind':'change','quote':text.rstrip('.')}], 'conditions_accounted':True}
            return value
    run(candidate,monkeypatch,world,proxy=Proxy,limit=38)
    assert not world.purchases


@pytest.mark.parametrize('head',['total','price','cost','budget'])
@pytest.mark.parametrize('price',[39,40,41])
def test_actual_literal_financial_unit_keeps_strict_boundary(candidate,monkeypatch,head,price):
    world=World(products=[product(price=price)])
    world.query='Buy one red widget within 100 credits, and keep the '+head+' under 40 credits.'
    # The complete represented budget is the actual tighter source constraint.
    run(candidate,monkeypatch,world,lambda c:c['rules'].update(budget=40,budget_strict=False))
    assert bool(world.purchases) is (price<40)


@pytest.mark.parametrize('field,quote,unit',[
    ('weight','total weight under 40 kg','kg'),
    ('capacity','capacity under 40 GB','GB'),
    ('power_budget','power budget under 40 watts','watts'),
])
def test_source_owned_property_measurements_keep_their_own_units(candidate,monkeypatch,field,quote,unit):
    condition={'id':'measurement','field':field,'op':'lt','value':40,'unit':unit,'hard':True,'quote':quote}
    world=World(products=[product(attributes={'color':'red',field:{'value':30,'unit':unit}})],constraints=[condition])
    world.query='Buy one widget within 100 credits. Require '+quote+'. Use at most four questions.'
    run(candidate,monkeypatch,world)
    assert chosen(world)['id']=='a'


@pytest.mark.parametrize('operator',['florbidly','somewhat near'])
def test_unknown_financial_operator_does_not_hide_its_foreign_unit(candidate,monkeypatch,operator):
    world=World(products=[product(price=30)])
    world.query='Buy one red widget within 100 credits, and keep the total '+operator+' 40 US cents.'
    run(candidate,monkeypatch,world)
    assert not world.purchases
