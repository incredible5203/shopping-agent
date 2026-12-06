"""Eighth repair: source meaning, money and independent obligations.

Published R10-R14 material is development evidence. All answers are scripted;
expectations follow actual request/proposal semantics, never extracted labels.
"""
import ast
import copy
import os
from pathlib import Path
import pytest
from test_multi_r4_remediation import h, execute, compiled, interpreted, response_clause, facts, refusal, tf6
from test_multi_r7_remediation import CORPORA

ROOT=Path(__file__).resolve().parents[1]
TREE=ast.parse((ROOT/'notes/review-evidence/wesley-probes/round14-0e4b26d/heldout14.py').read_text())
H={n.targets[0].id:ast.literal_eval(n.value) for n in TREE.body if isinstance(n,ast.Assign)}
QUERY='Buy one widget within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'

@pytest.fixture(params=['agent.py','alternate.py'])
def target(request):
    if os.getenv('ORO_PARITY_ARTIFACTS')=='1':return ROOT/'miners/02_multi_optimizer'/('agent.py' if request.param=='agent.py' else 'agent_v1.py')
    return ROOT/'implementations/multi_optimizer'/request.param

@pytest.mark.parametrize('first,pieces',H['APPROVE'])
@pytest.mark.parametrize('mode',['binary','natural','natural_scope'])
def test_published_assent_direct_or_registered_meaning_recovery(target,first,pieces,mode):
    def shopper(q,w):
        if len(w.messages)==1:return first
        if q.startswith('May I buy'):return 'Yes.'
        return 'Yes.' if mode=='binary' else 'It just answers your question: yes, please buy it. Nothing else.' if mode=='natural' else 'There is no requirement. Please buy it.'
    world=h.World([h.product('a','Widget A',30)],QUERY,shopper=shopper)
    execute(target,world,compiled(),interpret=lambda q,k,v:interpreted(target,q,v,pieces=pieces if h.reply_text(v)==first else None))
    assert world.purchases==[{'product_id':'a','quantity':1}],world.messages
    assert len(world.messages)<=3
    if len(world.messages)>1:
        assert len(world.messages)==3
        assert world.messages[-1].startswith('May I buy')
        if first=='Ah, nice — yes, buy it.':
            # R11 asks actual scoped withdrawal; these scripted answers grant
            # that authority. They still cannot grant purchase permission.
            assert first in world.messages[1] and 'withdraw' in world.messages[1].lower()
            assert any(scope in world.messages[1] for scope in ('unresolved additional selection arguments','exact unresolved selection cells'))
        else:
            assert 'meaning' in world.messages[1].lower()
            assert not any('withdraw' in q.lower() for q in world.messages)

ALL_CONDITIONS=[(f'r{n}-{i}',s,p) for n,c in CORPORA+[(14,H)] for i,(s,p) in enumerate(c['CONDITION'])]
@pytest.mark.parametrize('case,first,pieces',ALL_CONDITIONS)
@pytest.mark.parametrize('mode',['whole','split','unknown','omitted','fake_complete'])
def test_all_published_independent_conditions_survive_scoped_generic_yes(target,case,first,pieces,mode):
    def interpret(q,k,v):
        text=h.reply_text(v)
        rows=[(text,'answer')]
        if text==first and mode=='split':rows=[(part,'answer') for part,_ in pieces]
        out=interpreted(target,q,v,pieces=rows)
        if text==first and mode=='unknown':
            out['unresolved']=[{'target':'independent source obligation','quote':part} for part,role in pieces if role=='condition']
            out['clauses']=[{'kind':'unresolved','quote':part,'targets':[]} for part,role in pieces if role=='condition']
        if text==first and mode=='omitted':out['clauses']=[]
        if mode=='fake_complete':out.update(complete=True,coverage_complete=True,meaning={'role':'current_proposal_approval','dependencies':[],'residual':[]})
        return out
    world=h.World([h.product('a','Widget A',30)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    execute(target,world,compiled(),interpret=interpret)
    assert not world.purchases,(case,mode,world.messages)
    assert len(world.messages)<=3

@pytest.mark.parametrize('expression,strict',[(s,False) for s in H['INCLUSIVE']]+[(s,True) for s in H['STRICT']])
@pytest.mark.parametrize('price',[29,30,31])
@pytest.mark.parametrize('decoded',[None,False,True])
def test_complete_initial_money_relation_not_extraction_flag_controls_boundary(target,expression,strict,price,decoded):
    expression=expression.replace('459 PHP','30 credits')
    c=h.contract(items=[h.item('1','widget')],budget={'value':30,'unit':'credits','quote':'30 credits'})
    if decoded is not None:c['budget']['strict']=decoded
    world=h.World([h.product('a','Widget A',price)],'Buy one widget '+expression+'.')
    execute(target,world,c)
    assert bool(world.purchases) is (price<30 if strict else price<=30),(expression,world.messages)

@pytest.mark.parametrize('expression',['somewhat near 30 credits','above the 30 credits threshold','at least 30 credits','exactly 30 credits','between 30 credits and 40 credits','not short of 30 credits','not below the 30 credits mark'])
@pytest.mark.parametrize('price',[29,30,31])
def test_unknown_lower_exact_range_never_becomes_an_inclusive_cap(target,expression,price):
    c=h.contract(items=[h.item('1','widget')],budget={'value':30,'unit':'credits','quote':'30 credits','strict':False})
    world=h.World([h.product('a','Widget A',price)],'Buy one widget '+expression+'.')
    execute(target,world,c)
    assert not world.purchases and not world.calls

@pytest.mark.parametrize('expression',['short of 30 credits','below the 30 credits mark','at or below 30 credits','never more than 30 credits'])
@pytest.mark.parametrize('price',[29,30,31])
@pytest.mark.parametrize('decoded',[False,True])
def test_later_budget_relation_overrides_conflicting_flag_and_reapproves(target,expression,price,decoded):
    first='Actually, my budget is '+expression+'.'
    def interpret(q,k,v):
        text=h.reply_text(v);out=interpreted(target,q,v)
        if text==first:
            out['revisions']=[{'target':'budget','op':'replace','new_value':{'value':30,'unit':'credits','strict':decoded},'quote':first,'explicit':True}]
            out['clauses']=[{'quote':first,'kind':'represented','targets':['budget']}]
        return out
    world=h.World([h.product('a','Widget A',price)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    execute(target,world,compiled(),interpret=interpret)
    strict=expression.startswith(('short of','below'))
    assert bool(world.purchases) is (price<30 if strict else price<=30),world.messages
    if world.purchases:assert sum(q.startswith('May I buy') for q in world.messages)>=2

@pytest.mark.parametrize('first,pieces',H['REJECT'])
def test_fresh_meaning_confirmation_of_rejection_excludes_only_original(target,first,pieces):
    world=h.World([h.product('a','Widget A',30),h.product('b','Widget B',40)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    execute(target,world,compiled(),interpret=lambda q,k,v:interpreted(target,q,v,'no' if h.reply_text(v)==first else 'yes',pieces if h.reply_text(v)==first else None))
    assert world.purchases==[{'product_id':'b','quantity':1}],world.messages
    assert len(world.messages)<=3

@pytest.mark.parametrize('later',['Please drop "Yes, I approve of that one".','Remove "Yes, I approve of that one".','I no longer require "Yes, I approve of that one".'])
def test_explicit_scoped_withdrawal_matches_committed_retention_witness(target,later):
    first=H['APPROVE'][7][0]
    world=h.World([h.product('a','Widget A',30)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.' if q.startswith('May I buy') else later)
    execute(target,world,compiled(),interpret=lambda q,k,v:interpreted(target,q,v))
    assert world.purchases==[{'product_id':'a','quantity':1}],world.messages

@pytest.mark.parametrize('negative',[False,True])
@pytest.mark.parametrize('style',[0,1])
def test_truthful_local_explanations_keep_eq_ne_polarity(target,negative,style):
    pred={**facts.PRED,'op':'ne' if negative else 'eq','quote':'not plastic' if negative else 'plastic'}
    query='Buy one widget that is '+('not plastic' if negative else 'plastic')+' within 100 credits.'
    c=h.contract(items=[h.item('1','widget')],predicates=[pred],budget=facts.BUDGET)
    def shopper(q,w):
        low=q.lower();listing='a' if 'widget a' in low else 'b' if 'widget b' in low else None
        if listing is None:return 'No preference.'
        sense='different' if negative else 'same'
        return H['FACT'][(listing,sense)][style]
    def interpret(q,k,v):
        text=h.reply_text(v);return interpreted(target,q,v,'yes' if text.startswith('Yes') else 'no')
    world=h.World(copy.deepcopy(facts.P),query,shopper=shopper)
    execute(target,world,c,relate=facts.relate_member_only,interpret=interpret)
    assert world.purchases==[{'product_id':'b' if negative else 'a','quantity':1}],world.messages

@pytest.mark.parametrize('first',[
    'I assent to that choice.', 'You have persuaded me.',
    'I concur with that selection.', 'This choice reassures me.',
    'I acquiesce to that proposal.', 'You have my ratification.',
])
def test_open_lexical_heads_use_registered_roles_not_an_approval_vocabulary(target,first):
    world=h.World([h.product('a','Widget A',30)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    execute(target,world,compiled(),interpret=lambda q,k,v:interpreted(target,q,v))
    assert world.purchases==[{'product_id':'a','quantity':1}],world.messages
    assert len(world.messages)<=3

@pytest.mark.parametrize('later',['No.','I do not know.','Yes. Include a printed invoice.','Yes, only permission for that exact proposal, nothing else. Deliver it to my neighbour.','It just answers your question: yes, please buy it. Nothing else. Include an invoice.','There is no requirement. Please buy it. Deliver it to my neighbour.'])
def test_meaning_no_unknown_and_independent_tail_never_grants_purchase(target,later):
    first=H['APPROVE'][7][0]
    world=h.World([h.product('a','Widget A',30)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else later if not q.startswith('May I buy') else 'Yes.')
    execute(target,world,compiled(),interpret=lambda q,k,v:interpreted(target,q,v,'no' if h.reply_text(v)=='No.' else 'unknown' if h.reply_text(v)=='I do not know.' else 'yes'))
    assert not world.purchases,world.messages

@pytest.mark.parametrize('first,pieces',H['APPROVE'])
@pytest.mark.parametrize('meaning_reply',['Yes.','It just answers your question: yes, please buy it. Nothing else.','There is no requirement. Please buy it.'])
def test_meaning_confirmation_still_needs_separate_fresh_purchase_consent(target,first,pieces,meaning_reply):
    world=h.World([h.product('a','Widget A',30)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'No.' if q.startswith('May I buy') else meaning_reply)
    execute(target,world,compiled(),interpret=lambda q,k,v:interpreted(target,q,v,'no' if h.reply_text(v)=='No.' else 'yes',pieces if h.reply_text(v)==first else None))
    # Already directly understood approvals are valid in one message; recovered
    # meanings cannot convert their later actual purchase refusal into consent.
    if len(world.messages)>1:assert not world.purchases,world.messages

@pytest.mark.parametrize('phrase,strict',[('under the 30 credits limit',True),('strictly below 30 credits cap',True),('under 30 credits limit',True),('a 30 credits cap',False)])
@pytest.mark.parametrize('price',[29,30,31])
def test_article_and_suffix_do_not_erase_complete_operator(target,phrase,strict,price):
    c=h.contract(items=[h.item('1','widget')],budget={'value':30,'unit':'credits','quote':'30 credits','strict':not strict})
    world=h.World([h.product('a','Widget A',price)],'Buy one widget '+phrase+'.')
    execute(target,world,c)
    assert bool(world.purchases) is (price<30 if strict else price<=30)

@pytest.mark.parametrize('phrase',['north of 30 credits','budget 30 credits but north of 30 credits','not a 30 credits cap','not not short of 30 credits'])
def test_unknown_full_source_cannot_be_rescued_by_cropped_budget_quote(target,phrase):
    c=h.contract(items=[h.item('1','widget')],budget={'value':30,'unit':'credits','quote':'budget 30 credits' if phrase.startswith('budget') else '30 credits'})
    world=h.World([h.product('a','Widget A',30)],'Buy one widget '+phrase+'.')
    execute(target,world,c)
    assert not world.purchases and not world.calls

@pytest.mark.parametrize('first,need',H['REFUSAL_NEED'])
@pytest.mark.parametrize('soft',[False,True])
def test_refusal_first_stated_need_preserves_strength_and_second_approval(target,first,need,soft,monkeypatch):
    states=[];original=h.load
    def capture(path):
        module=original(path);cls=module.FrontierLedger if path.name in ('alternate.py','agent_v1.py') else module.CandidateTable;init=cls.__init__
        def keep(self,*a,**kw):init(self,*a,**kw);states.append(self)
        cls.__init__=keep;return module
    monkeypatch.setattr(h,'load',capture)
    def shopper(q,w):
        if q.startswith('May I buy'):return first if sum(m.startswith('May I buy') for m in w.messages)==1 else 'Yes.'
        return 'No preference.' if 'preference' in q.lower() else 'Yes.'
    def interpret(q,k,v):
        text=h.reply_text(v);out=interpreted(target,q,v,'no' if text==first else 'yes')
        if text==first:
            revision=refusal.steel(need);revision['new_value']['hard']=not soft
            out['revisions']=[revision]
            out['clauses']=[response_clause(target,q,first[:first.index(need)].strip(' ,;—–'),'no'),{'kind':'represented','quote':need,'targets':['predicate:material']}]
        if k=='preference':out['clarification']={'status':'no_preference','quote':text}
        return out
    c=h.contract(items=[h.item('1','widget')],budget=refusal.BUDGET,duties=[refusal.APPR],question_limit={'value':3,'quote':'Total of 3 messages from your side, no more'})
    world=h.World(copy.deepcopy(refusal.P),refusal.Q+' Total of 3 messages from your side, no more.',shopper=shopper)
    execute(target,world,c,interpret=interpret)
    assert world.purchases==[{'product_id':'b','quantity':1}],world.messages
    state=states[-1];rules=state.rules if hasattr(state,'rules') else state.predicates
    assert rules['material']['hard'] is (not soft)
    assert sum(m.startswith('May I buy') for m in world.messages)==2
    assert len(world.messages)<=3

@pytest.mark.parametrize('price',[14,15,16])
@pytest.mark.parametrize('strict',[False,True])
def test_money_boundary_is_for_actual_quantity_total(target,price,strict):
    phrase='short of 30 credits' if strict else 'never more than 30 credits'
    c=h.contract(items=[h.item('1','widget',quantity=2)],budget={'value':30,'unit':'credits','quote':'30 credits','strict':not strict})
    world=h.World([h.product('a','Widget A',price)],'Buy two widget '+phrase+'.')
    execute(target,world,c)
    assert bool(world.purchases) is (2*price<30 if strict else 2*price<=30)
    if world.purchases:assert world.purchases[0]['quantity']==2

@pytest.mark.parametrize('unknown',[True,False])
def test_explicit_unknown_and_omitted_earlier_obligation_never_becomes_role_permission(target,unknown):
    first='Yes, I approve of that one. Include an invoice.'
    def interpret(q,k,v):
        text=h.reply_text(v);out=interpreted(target,q,v)
        if text==first and unknown:out['unresolved']=[{'target':'invoice duty','quote':'Include an invoice'}]
        if text!=first:out['clauses']=[]
        return out
    world=h.World([h.product('a','Widget A',30)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    execute(target,world,compiled(),interpret=interpret)
    assert not world.purchases,world.messages


def test_payable_change_after_meaning_needs_fresh_actual_purchase_consent(target):
    first=H['APPROVE'][7][0]
    def shopper(q,w):
        if len(w.messages)==1:return first
        if not q.startswith('May I buy'):
            w.products[0]['price']=45
            return 'Yes.'
        return 'No.' if '45 credits' in q else 'Yes.'
    world=h.World([h.product('a','Widget A',30)],QUERY,shopper=shopper)
    execute(target,world,compiled(),interpret=lambda q,k,v:interpreted(target,q,v,'no' if h.reply_text(v)=='No.' else 'yes'))
    assert not world.purchases,world.messages


@pytest.mark.parametrize('extra',['keep my budget florbidly 40 credits','stay north of 40 credits','stay exactly 40 credits','keep my budget within 40 credits','stay under 40 credits'])
@pytest.mark.parametrize('price',[30,40,50])
def test_differing_money_operand_requires_positive_ownership_or_all_bounds(target,extra,price):
    q='Buy one widget within 100 credits, and '+extra+'.'
    c=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'})
    world=h.World([h.product('a','Widget A',price)],q)
    execute(target,world,c)
    assert not world.purchases and not world.calls


def test_declared_voucher_threshold_is_a_positive_separate_operand_owner(target):
    q='Buy one widget within 100 credits. Apply the 10 percent voucher above 20 credits.'
    voucher={'kind':'percent','discount':10,'threshold':20,'unit':'credits','quote':'10 percent voucher above 20 credits'}
    c=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'},extra={'voucher':voucher})
    world=h.World([h.product('a','Widget A',30)],q)
    execute(target,world,c)
    assert world.purchases==[{'product_id':'a','quantity':1}]


def test_explicit_current_reference_price_keeps_its_separate_scope(target):
    q='Buy one widget within 100 credits. Its price must be no greater than reference ref. Reference ref costs 40 credits.'
    pred={'key':'price_ref','item':'1','field':'@price','op':'le','value':None,'unit':'credits','hard':True,'quote':'price must be no greater than reference ref','reference':{'id':'ref','sku':'','field':'@price'}}
    c=h.contract(items=[h.item('1','widget')],predicates=[pred],budget={'value':100,'unit':'credits','quote':'100 credits'})
    world=h.World([h.product('a','Widget A',30),h.product('ref','Reference object',40,category='reference')],q)
    execute(target,world,c)
    assert world.purchases==[{'product_id':'a','quantity':1}]


@pytest.mark.parametrize('bad_tail',[False,True])
def test_grounded_fixed_voucher_owns_only_its_declared_discount_and_threshold(target,bad_tail):
    phrase='Apply a 20 credits voucher when subtotal at least 50 credits'
    q='Buy one widget within 100 credits. '+phrase+'.'+(' Keep my budget florbidly 40 credits.' if bad_tail else '')
    voucher={'kind':'fixed','discount':20,'threshold':50,'unit':'credits','quote':phrase}
    c=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'},extra={'voucher':voucher})
    world=h.World([h.product('a','Widget A',60)],q)
    execute(target,world,c)
    assert bool(world.purchases) is (not bad_tail)
    if bad_tail:assert not world.calls


@pytest.mark.parametrize('tail',['keep the total below 20 credits','keep my budget florbidly 20 credits','include a printed invoice, and keep the total below 20 credits'])
def test_encompassing_voucher_quote_cannot_own_an_independent_same_value_operand(target,tail):
    phrase='Apply a 20 credits voucher, and '+tail
    c=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'},extra={'voucher':{'kind':'fixed','discount':20,'threshold':0,'unit':'credits','quote':phrase}})
    world=h.World([h.product('a','Widget A',60)],'Buy one widget within 100 credits. '+phrase+'.')
    execute(target,world,c)
    # The current voucher would make payable40. The independent strict20 cap
    # remains a duty even though its literal value equals the valid discount.
    assert not world.purchases and not world.calls


@pytest.mark.parametrize('tail',['keep the total below 40 credits','keep my budget florbidly 40 credits'])
def test_reference_price_assertion_owns_only_its_local_operand(target,tail):
    statement='Reference ref costs 40 credits, and '+tail
    pred={'key':'price_ref','item':'1','field':'@price','op':'le','value':None,'unit':'credits','hard':True,'quote':statement,'reference':{'id':'ref','sku':'','field':'@price'}}
    c=h.contract(items=[h.item('1','widget')],predicates=[pred],budget={'value':100,'unit':'credits','quote':'100 credits'})
    world=h.World([h.product('a','Widget A',40),h.product('ref','Reference object',40,category='reference')],'Buy one widget within 100 credits. Its price must be no greater than reference ref. '+statement+'.')
    execute(target,world,c)
    assert not world.purchases and not world.calls


@pytest.mark.parametrize('foreign_unit',['US cents','runtime-token-units'])
@pytest.mark.parametrize('tail',['keep the total under 40 {unit}','keep my budget florbidly 40 {unit}'])
def test_independent_financial_operand_in_another_literal_unit_is_unresolved(target,foreign_unit,tail):
    q='Buy one widget within 100 credits, and '+tail.format(unit=foreign_unit)+'.'
    c=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'})
    world=h.World([h.product('a','Widget A',30)],q)
    execute(target,world,c)
    assert not world.purchases and not world.calls


def test_grounded_nonfinancial_property_unit_and_message_count_keep_their_roles(target):
    quote='total capacity at least 8 mAh'
    predicate={'key':'capacity','item':'1','field':'capacity','op':'ge','value':8,'unit':'mAh','hard':True,'quote':quote}
    c=h.contract(items=[h.item('1','widget')],predicates=[predicate],budget={'value':100,'unit':'credits','quote':'100 credits'},question_limit={'value':3,'quote':'Total of 3 messages'})
    product=h.product('a','Widget A',30,capacity=12);product['units']={'capacity':'mAh'}
    next(a for a in c['actions'] if a['role']=='detail')['records']['units']=['units']
    world=h.World([product],'Buy one widget within 100 credits, '+quote+'. Total of 3 messages.')
    execute(target,world,c)
    assert world.purchases==[{'product_id':'a','quantity':1}],world.messages


def test_voucher_order_threshold_remains_a_local_source_role(target):
    phrase='A 20 credit voucher applies to orders of at least 50 credits'
    voucher={'kind':'fixed','discount':20,'threshold':50,'unit':'credits','quote':phrase[2:]}
    c=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'},extra={'voucher':voucher},exhaustive=True)
    world=h.World([h.product('a','Widget A',60,category='widget')],'Buy one widget with the lowest total within 100 credits. '+phrase+'.',exhaustive=True)
    execute(target,world,c)
    assert world.purchases==[{'product_id':'a','quantity':1}]
