"""Bounded common correctness before competition-specific MULTI tuning.

Published R15 material is development evidence. Expectations are source/shopper
semantics; false extraction labels are deliberately not the correctness oracle.
"""
import ast
import copy
import os
from pathlib import Path
import pytest
from test_multi_r4_remediation import h, execute, interpreted, compiled, facts, refusal

ROOT=Path(__file__).resolve().parents[1]
TREE=ast.parse((ROOT/'notes/review-evidence/wesley-probes/round15-5ae4be8/heldout15.py').read_text())
H={n.targets[0].id:ast.literal_eval(n.value) for n in TREE.body if isinstance(n,ast.Assign)}
QUERY='Buy one widget within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'

@pytest.fixture(params=['agent.py','alternate.py'])
def target(request):
    if os.getenv('ORO_PARITY_ARTIFACTS')=='1':return ROOT/'miners/02_multi_optimizer'/('agent.py' if request.param=='agent.py' else 'agent_v1.py')
    return ROOT/'implementations/multi_optimizer'/request.param

@pytest.mark.parametrize('first,pieces',H['APPROVE'])
@pytest.mark.parametrize('followup',['Yes.','There is no requirement. Please buy it.'])
def test_unknown_role_recovers_through_fresh_meaning_then_order(target,first,pieces,followup):
    world=h.World([h.product('a','Widget A',30)],QUERY,
        shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.' if q.startswith('May I buy') else followup)
    execute(target,world,compiled(),interpret=lambda q,k,v:interpreted(target,q,v,pieces=pieces if h.reply_text(v)==first else None))
    assert world.purchases==[{'product_id':'a','quantity':1}],world.messages
    assert len(world.messages)<=3
    if len(world.messages)>1:
        assert 'meaning' in world.messages[1].lower()
        assert world.messages[-1].startswith('May I buy')

@pytest.mark.parametrize('bad',['none','wrong_source','wrong_question','wrong_direction','new_duty','detached_nominal','opposite_natural','positive_natural','independent_natural'])
def test_fresh_typed_meaning_supports_new_language_without_erasing_source(target,bad):
    first='Sure, I concur with that selection.'
    natural='That was simply my affirmative response to the proposal you gave.'
    if bad=='opposite_natural':natural='No, that was a new request.'
    if bad=='positive_natural':natural='Yes, that was merely my answer to your proposal.'
    if bad=='independent_natural':natural='Yes, that was merely my answer to your proposal. I want another cable.'
    if bad=='new_duty':natural+=' Include an adapter.'
    if bad=='detached_nominal':natural+=' Blue.'
    world=h.World([h.product('a','Widget A',30)],QUERY,
        shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.' if q.startswith('May I buy') else natural)
    def interpret(q,k,v):
        out=interpreted(target,q,v)
        if h.reply_text(v)==natural:
            origin=next(i+1 for i,a in enumerate(world.calls) if a['name']=='message')
            row={'question':q,'source':str(origin),'clause':first.rstrip('.'),'decision':'accept' if target.name in ('alternate.py','agent_v1.py') else 'approve','answer':'only_act','quote':natural,'residual':[]}
            if bad=='wrong_source':row['source']='stale-source'
            if bad=='wrong_question':row['question']='An unrelated question.'
            if bad=='wrong_direction':row['decision']='reject' if row['decision']=='accept' else 'refuse'
            out['meaning_answer']=row
        return out
    execute(target,world,compiled(),interpret=interpret)
    assert bool(world.purchases) is (bad in {'none','positive_natural'}),world.messages
    if world.purchases:assert len(world.messages)==3

@pytest.mark.parametrize('first',[
    'Yes. Blue.','Yes. Include an adapter.','Yes, but in the 2-pack.',
    'Sure — with a carrying pouch.','Okay. Ship it by courier.',
    'Yes. An opaque-Z requirement.', 'Sure, as long as it is the blue one.',
])
@pytest.mark.parametrize('labels',['whole','split','omitted','forged_complete'])
def test_material_source_survives_false_roles_and_bare_meaning_yes(target,first,labels):
    def interpret(q,k,v):
        text=h.reply_text(v);out=interpreted(target,q,v)
        if text==first and labels=='split':
            parts=[p.strip(' ,.!;—–-') for p in __import__('re').split(r'[.!;—–]|\bbut\b',first) if p.strip(' ,.!;—–-')]
            out=interpreted(target,q,v,pieces=[(p,'answer') for p in parts])
        if text==first and labels=='omitted':out['clauses']=[]
        if labels=='forged_complete':out.update(complete=True,coverage_complete=True,meaning={'role':'approval','residual':[],'dependencies':[]})
        return out
    world=h.World([h.product('a','Widget A',30,colour='red')],QUERY,
        shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    execute(target,world,compiled(),interpret=interpret)
    assert not world.purchases,world.messages

@pytest.mark.parametrize('price',[29,30,31])
@pytest.mark.parametrize('reply,strict',[('At most 30 credits.',False),('Under 30 credits.',True)])
def test_explicit_partial_upper_debt_recovers_without_using_compile_strict_flag(target,price,reply,strict):
    source='capped at 30 credits'
    c=compiled();c['budget']={'value':30,'unit':'credits','quote':'30 credits','strict':not strict}
    c['money_uncertainty']={'quote':source}
    world=h.World([h.product('a','Widget A',price)],QUERY.replace('within 100 credits',source),
        shopper=lambda q,w:reply if len(w.messages)==1 else 'Yes.')
    execute(target,world,c)
    assert bool(world.purchases) is (price<30 if strict else price<=30),world.messages
    assert world.messages and 'monetary' in world.messages[0].lower()
    if world.purchases:
        assert len(world.messages)==2 and world.messages[-1].startswith('May I buy')

@pytest.mark.parametrize('source',['around 30 credits','at least 30 credits','exactly 30 credits','between 30 credits and 40 credits'])
@pytest.mark.parametrize('correction',[False,True])
def test_nonupper_meaning_requires_exact_source_correction(target,source,correction):
    answer='Replace "'+source+'" with at most 30 credits.' if correction else 'At most 30 credits.'
    c=compiled();c['budget']={'value':30,'unit':'credits','quote':'30 credits'};c['money_uncertainty']={'quote':source}
    world=h.World([h.product('a','Widget A',30)],QUERY.replace('within 100 credits',source),
        shopper=lambda q,w:answer if len(w.messages)==1 else 'Yes.')
    execute(target,world,c)
    # R12: pure approximation has no established hard upper/lower endpoint.
    allowed=correction or source=='around 30 credits'
    assert bool(world.purchases) is allowed,world.messages
    if world.purchases:
        assert len(world.messages)==2 and world.messages[-1].startswith('May I buy')

@pytest.mark.parametrize('reply',['Yes.','No.','I do not know.','At most 30 CREDITS.','At most 29 credits.','At most 30 credits. Include a cable.','At least 30 credits.','Around 30 credits.'])
def test_monetary_answer_cannot_default_or_discard_residuals(target,reply):
    c=compiled();c['budget']={'value':30,'unit':'credits','quote':'30 credits'};c['money_uncertainty']={'quote':'capped at 30 credits'}
    world=h.World([h.product('a','Widget A',30)],QUERY.replace('within 100 credits','capped at 30 credits'),shopper=lambda q,w:reply)
    execute(target,world,c)
    assert not world.purchases
    assert len(world.messages)==1

@pytest.mark.parametrize('mode',['no_message','no_allowance','no_reserve','dishonest_complete','invalid_other'])
def test_partial_money_never_bypasses_capability_or_other_contract_validation(target,mode):
    c=compiled();c['budget']={'value':30,'unit':'credits','quote':'30 credits'};c['money_uncertainty']={'quote':'capped at 30 credits'}
    world=h.World([h.product('a','Widget A',30)],QUERY.replace('within 100 credits','capped at 30 credits'),shopper=lambda q,w:'At most 30 credits.',max_steps=4 if mode=='no_reserve' else 28)
    if mode=='no_message':
        c['actions']=[a for a in c['actions'] if a['role']!='message'];c['duties']=[]
    if mode=='no_allowance':c['question_limit']['value']=1;c['question_limit']['quote']='Total of 3 messages'
    if mode=='dishonest_complete':c.pop('money_uncertainty')
    if mode=='invalid_other':c['items'][0]['quantity']=0
    execute(target,world,c)
    # R18 plan section 1 (terminal and cart roles from the schema and description) and the frozen real-body control
    # test_real_normalised_body_control_meets_the_shared_expectation[M1-dining-haiku] (that real Haiku body binds no
    # message action): an engine may derive the store's one shopper-message tool when the contract omits it, so an
    # omitted message action no longer proves that the capability is missing. The partial money bound still never
    # authorises an order, and an engine that acts must put the monetary source to the shopper.
    assert not world.purchases
    assert not world.calls or mode=='no_message' and any('capped at 30 credits' in message for message in world.messages),(world.calls,world.messages)

@pytest.mark.parametrize('first',['Actually, my budget is capped at 30 credits.','Actually, my budget is around 30 credits.'])
@pytest.mark.parametrize('correction',[False,True])
def test_later_money_debt_keeps_old_order_unapproved_until_fresh_bound(target,first,correction):
    def shopper(q,w):
        if len(w.messages)==1:return first
        if 'monetary' in q.lower():return 'Replace "'+first+'" with at most 30 credits.' if correction else 'At most 30 credits.'
        return 'Yes.'
    def interpret(q,k,v):
        text=h.reply_text(v);out=interpreted(target,q,v)
        if text==first:
            out['revisions']=[{'target':'budget','op':'replace','new_value':{'value':30,'unit':'credits','strict':False},'quote':first,'explicit':True}]
            out['money_uncertainty']={'quote':first}
            out['clauses']=[{'quote':first,'kind':'represented','targets':['budget']}]
        return out
    c=compiled()
    world=h.World([h.product('a','Widget A',30)],QUERY,shopper=shopper)
    execute(target,world,c,interpret=interpret)
    # R12: the actual financial answer resolves either scoped uncertain source.
    allowed=True
    assert bool(world.purchases) is allowed,world.messages
    if world.purchases:
        assert len(world.messages)==3 and world.messages[-1].startswith('May I buy')

@pytest.mark.parametrize('source,quote',[
    ('capped at 30 credits and at least 20 credits','capped at 30 credits'),
    ('capped at 30 credits; the total is 5 TOKENS','capped at 30 credits'),
])
def test_partial_debt_cannot_omit_another_monetary_operand(target,source,quote):
    c=compiled();c['budget']={'value':30,'unit':'credits','quote':'30 credits'};c['money_uncertainty']={'quote':quote}
    world=h.World([h.product('a','Widget A',30)],QUERY.replace('within 100 credits',source),shopper=lambda q,w:'At most 30 credits.')
    execute(target,world,c)
    assert not world.purchases and not world.calls

@pytest.mark.parametrize('source',[
    'no less than 30 credits','not lower than 30 credits','equal to 30 credits',
    'never less than 30 credits','not capped at 30 credits',
    'not 30 credits as my upper bound','unclassified relation to 30 credits',
    'between 30 credits and 40 credits',
])
@pytest.mark.parametrize('correction',[False,True])
def test_plain_upper_readback_needs_original_upper_direction_proof(target,source,correction):
    c=compiled();c['budget']={'value':30,'unit':'credits','quote':'30 credits'};c['money_uncertainty']={'quote':source}
    response='Replace "'+source+'" with at most 30 credits.' if correction else 'At most 30 credits.'
    world=h.World([h.product('a','Widget A',29)],QUERY.replace('within 100 credits',source),
        shopper=lambda q,w:response if len(w.messages)==1 else 'Yes.')
    execute(target,world,c)
    assert bool(world.purchases) is correction,world.messages
    assert 'relation' in world.messages[0].lower() or 'direction' in world.messages[0].lower()

@pytest.mark.parametrize('source',[
    'capped at 30 credits','within a 30 credits limit','not to exceed 30 credits',
    'at the very most 30 credits','nothing beyond 30 credits',
    'a budget topping out at 30 credits','30 credits as my upper bound',
])
def test_complete_upper_direction_proof_permits_scoped_readback(target,source):
    c=compiled();c['budget']={'value':30,'unit':'credits','quote':'30 credits'};c['money_uncertainty']={'quote':source}
    world=h.World([h.product('a','Widget A',30)],QUERY.replace('within 100 credits',source),
        shopper=lambda q,w:'At most 30 credits.' if len(w.messages)==1 else 'Yes.')
    execute(target,world,c)
    assert world.purchases==[{'product_id':'a','quantity':1}],world.messages

@pytest.mark.parametrize('source',[
    'no less than 30 credits and at most 40 credits',
    'equal to 30 credits; the total is 5 TOKENS',
])
def test_nonupper_compound_or_foreign_operand_is_not_lost(target,source):
    c=compiled();c['budget']={'value':30,'unit':'credits','quote':'30 credits'};c['money_uncertainty']={'quote':source}
    world=h.World([h.product('a','Widget A',29)],QUERY.replace('within 100 credits',source),shopper=lambda q,w:'At most 30 credits.')
    execute(target,world,c)
    assert not world.purchases

@pytest.mark.parametrize('first,pieces',H['REJECT'])
def test_unknown_rejection_excludes_original_after_meaning_recovery(target,first,pieces):
    world=h.World([h.product('a','Widget A',30),h.product('b','Widget B',40)],QUERY,
        shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    execute(target,world,compiled(),interpret=lambda q,k,v:interpreted(target,q,v,'no' if h.reply_text(v)==first else 'yes',pieces if h.reply_text(v)==first else None))
    assert world.purchases==[{'product_id':'b','quantity':1}],world.messages

@pytest.mark.parametrize('negative',[False,True])
@pytest.mark.parametrize('style',[0,1])
def test_local_category_explanation_has_no_permanent_alias(target,negative,style):
    pred={**facts.PRED,'op':'ne' if negative else 'eq','quote':'not plastic' if negative else 'plastic'}
    query='Buy one widget that is '+('not plastic' if negative else 'plastic')+' within 100 credits.'
    c=h.contract(items=[h.item('1','widget')],predicates=[pred],budget=facts.BUDGET)
    def shopper(q,w):
        key='a' if 'widget a' in q.lower() else 'b' if 'widget b' in q.lower() else None
        return H['FACT'][(key,'different' if negative else 'same')][style] if key else 'No preference.'
    world=h.World(copy.deepcopy(facts.P),query,shopper=shopper)
    execute(target,world,c,relate=facts.relate_member_only,
        interpret=lambda q,k,v:interpreted(target,q,v,'yes' if h.reply_text(v).startswith('Yes') else 'no'))
    assert world.purchases==[{'product_id':'b' if negative else 'a','quantity':1}],world.messages

@pytest.mark.parametrize('tail',['','. Include a cable.'])
def test_exact_punctuation_spanning_withdrawal_does_not_consume_sibling(target,tail):
    first='That one, yes. Please order.'
    world=h.World([h.product('a','Widget A',30)],QUERY,
        shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.' if q.startswith('May I buy') else 'Please drop "'+first+'"'+tail)
    execute(target,world,compiled(),interpret=lambda q,k,v:interpreted(target,q,v))
    # R12: the actual first reply is complete consent to the current order.
    # The hypothetical later tail is never delivered; no extra question is due.
    assert world.purchases and len(world.messages)==1,world.messages

@pytest.mark.parametrize('first,need',H['REFUSAL_NEED'])
@pytest.mark.parametrize('limited',[False,True])
def test_refusal_with_committed_need_preserves_three_message_finish(target,first,need,limited):
    query=refusal.Q+(' Total of 3 messages from your side, no more.' if limited else '')
    c=h.contract(items=[h.item('1','widget')],budget=refusal.BUDGET,duties=[refusal.APPR],
        question_limit={'value':3,'quote':'Total of 3 messages from your side, no more'} if limited else None)
    def shopper(q,w):
        return 'No preference.' if 'preference' in q.lower() else first if 'widget a' in q.lower() else 'Yes.'
    def interpret(q,k,v):
        text=h.reply_text(v);out=interpreted(target,q,v,'no' if text==first else 'yes' if text=='Yes.' else 'unknown')
        if text==first:
            out['revisions']=[refusal.steel(need)]
            prefix=text[:text.index(need)].strip(' .!;,—–-')
            out=interpreted(target,q,v,'no',pieces=[(prefix,'answer'),(need,'represented')])
            out['revisions']=[refusal.steel(need)]
        if k=='preference' and text=='No preference.':out['clarification']={'status':'no_preference','quote':text}
        return out
    world=h.World(copy.deepcopy(refusal.P),query,shopper=shopper)
    execute(target,world,c,interpret=interpret)
    assert world.purchases==[{'product_id':'b','quantity':1}],world.messages
    if limited:assert len(world.messages)<=3


@pytest.mark.parametrize('labels',['whole','split'])
@pytest.mark.parametrize('first',[
    'Yes, as long as it arrives this week and includes a cable.',
    'Yes, as long as it arrives this week. Include a cable.',
    'Yes, include a cable, as long as it arrives this week.',
    'Include a cable if it arrives this week.',
])
def test_short_conditional_withdrawal_cannot_discharge_independent_cable(target,labels,first):
    withdrawal='I withdraw the condition "it arrives this week".'
    world=h.World([h.product('a','Widget A',30)],QUERY,
        shopper=lambda q,w:first if len(w.messages)==1 else withdrawal if len(w.messages)==2 else 'Yes.')
    def interpret(q,k,v):
        text=h.reply_text(v)
        pieces=[(part.strip(' .!;,'),'answer') for part in __import__('re').split(r'[.!;]|\band\b',text) if part.strip(' .!;,')] if labels=='split' and text==first else None
        return interpreted(target,q,v,pieces=pieces)
    execute(target,world,compiled(),interpret=interpret)
    assert not world.purchases,world.messages


@pytest.mark.parametrize('tail',['','. Include a cable.'])
def test_short_conditional_withdrawal_has_exact_owner_and_needs_new_purchase_consent(target,tail):
    first='Okay, as long as it arrives this week.'
    withdrawal='I withdraw the condition "it arrives this week".'+tail
    world=h.World([h.product('a','Widget A',30)],QUERY,
        shopper=lambda q,w:first if len(w.messages)==1 else withdrawal if len(w.messages)==2 else 'Yes.')
    execute(target,world,compiled(),interpret=lambda q,k,v:interpreted(target,q,v))
    assert bool(world.purchases) is (not tail),world.messages
    if world.purchases:
        assert len(world.messages)==3
        assert 'unresolved' in world.messages[1] or 'cannot establish' in world.messages[1]
        assert world.messages[-1].startswith('May I buy')


@pytest.mark.parametrize('first',[
    "That's self-cleaning, order it.",
    'It is refillable, purchase that.',
    'Yes, I prohibit purchasing that selection.',
    'Yes, thanks for turning it translucent.',
])
@pytest.mark.parametrize('labels',['whole','split'])
def test_owned_final_command_does_not_consume_unowned_predicate_or_complement(target,first,labels):
    world=h.World([h.product('a','Widget A',30)],QUERY,
        shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    def interpret(q,k,v):
        text=h.reply_text(v)
        pieces=[(part.strip(' .!;,'),'answer') for part in text.split(',') if part.strip(' .!;,')] if labels=='split' and text==first else None
        return interpreted(target,q,v,pieces=pieces)
    execute(target,world,compiled(),interpret=interpret)
    assert not world.purchases,world.messages


@pytest.mark.parametrize('labels',['whole','split'])
@pytest.mark.parametrize('first,allowed',[
    ("Yes, that's plainly the one — go on.",True),
    ('It is certainly the one, order it.',True),
    ('It is unusually stable, order it.',False),
    ("Yes, let's surreptitiously proceed with that proposal.",False),
])
def test_closed_identity_modifier_is_distinct_from_unowned_purchase_manner(target,labels,first,allowed):
    world=h.World([h.product('a','Widget A',30)],QUERY,
        shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    def interpret(q,k,v):
        text=h.reply_text(v)
        pieces=[(part.strip(' .!;,'),'answer') for part in __import__('re').split(r'[,—–]',text) if part.strip(' .!;,')] if labels=='split' and text==first else None
        return interpreted(target,q,v,pieces=pieces)
    execute(target,world,compiled(),interpret=interpret)
    assert bool(world.purchases) is allowed,world.messages
    if world.purchases and len(world.messages)>1:
        assert len(world.messages)==3
        assert 'meaning' in world.messages[1].lower()
        assert world.messages[-1].startswith('May I buy')
