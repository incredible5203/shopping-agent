"""Round-five MULTI source and generated-artifact behavioral acceptance.

Uses actual independent entrypoints and synthetic scripted inference. Published
review corpora are development evidence; adverse twins preserve source duties.
"""
import copy
import importlib.util
import os
from pathlib import Path
import re

import pytest
from test_multi_r4_remediation import h,execute,compiled,interpreted,response_clause,facts,refusal

ROOT=Path(__file__).resolve().parents[1]
path=ROOT/'notes/review-evidence/wesley-probes/round11-bc55fe9/heldout11.py'
spec=importlib.util.spec_from_file_location('multi_r5_published',path)
corpus=importlib.util.module_from_spec(spec);spec.loader.exec_module(corpus)
QUERY='Buy one widget within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'

@pytest.fixture(params=['agent.py','alternate.py'])
def target(request):
    if os.getenv('ORO_PARITY_ARTIFACTS')=='1':return ROOT/'miners/02_multi_optimizer'/('agent.py' if request.param=='agent.py' else 'agent_v1.py')
    return ROOT/'implementations/multi_optimizer'/request.param

@pytest.mark.parametrize('first,pieces',corpus.APPROVE)
@pytest.mark.parametrize('limit',[1,3])
def test_bound_approval_is_direct_one_message(target,first,pieces,limit):
    query=QUERY.replace('Total of 3 messages',f'Total of {limit} messages')
    c=compiled();c['question_limit']={'value':limit,'quote':f'Total of {limit} messages'}
    w=h.World([h.product('a','Widget A',30)],query,shopper=lambda q,w:first)
    execute(target,w,c,interpret=lambda q,k,v:interpreted(target,q,v,pieces=pieces))
    assert w.purchases==[{'product_id':'a','quantity':1}]
    assert len(w.messages)==1

@pytest.mark.parametrize('first,pieces',corpus.REJECT)
def test_bound_rejection_selects_alternative_with_fresh_consent(target,first,pieces):
    w=h.World([h.product('a','Widget A',30),h.product('b','Widget B',40)],QUERY,
       shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    execute(target,w,compiled(),interpret=lambda q,k,v:interpreted(target,q,v,'no' if h.reply_text(v)==first else 'yes',pieces if h.reply_text(v)==first else None))
    assert w.purchases==[{'product_id':'b','quantity':1}]
    assert len(w.messages)==2 and 'Widget B' in w.messages[-1]

@pytest.mark.parametrize('first',["No, I'll pass on that one.",'No, I do not think so.'])
def test_legacy_scope_yes_preserves_original_negative_decision(target,first):
    w=h.World([h.product('a','Widget A',30),h.product('b','Widget B',40)],QUERY,
       shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    def interpret(q,k,v):
        text=h.reply_text(v)
        return {'reply':{'answer':'no' if text==first else 'yes','quote':text},'revisions':[],'unresolved':[]}
    execute(target,w,compiled(),interpret=interpret)
    assert w.purchases==[{'product_id':'b','quantity':1}]
    assert len(w.messages)==3
    assert 'authorize' in w.messages[1].lower() or 'permission' in w.messages[1].lower()
    assert 'Widget B' in w.messages[-1]

@pytest.mark.parametrize('first',["No, I'll pass on that one.",'Do it.'])
def test_meta_confirmation_is_not_consent(target,first):
    def shopper(q,w):return first if len(w.messages)==1 else 'Yes.' if len(w.messages)==2 else 'No.'
    w=h.World([h.product('a','Widget A',30),h.product('b','Widget B',40)],QUERY,shopper=shopper)
    def interpret(q,k,v):
        text=h.reply_text(v);vote='no' if text.startswith('No') else 'yes'
        return {'reply':{'answer':vote,'quote':text},'revisions':[],'unresolved':[]}
    execute(target,w,compiled(),interpret=interpret)
    assert not w.purchases
    assert len(w.messages)<=3

@pytest.mark.parametrize('first',[
    'Yes. Blue.','Do it. A matching cable in the carton, please.',
    'Sure, a battery in the box.','Yes, weatherproof.','Do it, Ω7 required.',
    'I am happy with that. Include an adapter.','Please take that one; it must arrive Friday.',
    'Please go ahead with that one, blue.',
])
@pytest.mark.parametrize('label',[None,'neutral','answer'])
def test_bound_speech_act_never_consumes_unknown_sibling(target,first,label):
    w=h.World([h.product('a','Widget A',30)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    def interpret(q,k,v):
        out=interpreted(target,q,v,label=label)
        if label is None:out['clauses']=[]
        return out
    execute(target,w,compiled(),interpret=interpret)
    assert not w.purchases

@pytest.mark.parametrize('negative_tree',[True,False])
@pytest.mark.parametrize('variant',[0,1])
@pytest.mark.parametrize('mutation',['truth','opposite_vote','independent','wrong_subject','opposite_conclusion'])
def test_atomic_fact_explanations_keep_operator_subject_and_tail(target,negative_tree,variant,mutation):
    def shopper(q,w):
        low=q.lower();listing='a' if 'widget a' in low else 'b' if 'widget b' in low else None
        if listing is None:return 'Yes.'
        comparison='different' if re.search(r'different from|\bne\b|not equal',low) else 'same'
        text=corpus.FACT[(listing,comparison)][variant]
        if mutation=='opposite_vote':
            text=re.sub(r'^(Yes|Yeah)', 'No',text) if text.startswith(('Yes','Yeah')) else re.sub(r'^(No|Nope)','Yes',text)
        if mutation=='independent':text+=' Include an adapter.'
        if mutation=='wrong_subject':text=('Yes' if text.startswith(('Yes','Yeah')) else 'No')+', unrelated casing is plastic.'
        if mutation=='opposite_conclusion':text=re.sub(r'so no','so yes',text) if 'so no' in text else text+'; must be gift wrapped.'
        return text
    pred=facts.PRED if negative_tree else {**facts.PRED,'op':'ne','quote':'not plastic'}
    c=h.contract(items=[h.item('1','widget')],predicates=[pred],budget=facts.BUDGET,
      extra={'eligibility_by_item':{'1':{'not':{'atom':'plastic'}}}} if negative_tree else None)
    def interpret(q,k,v):
        text=h.reply_text(v);vote='yes' if re.match(r'^(yes|yeah|yep)\b',text,re.I) else 'no' if re.match(r'^(no|nope|nah)\b',text,re.I) else 'unknown'
        return {'reply':{'answer':vote,'quote':text},'revisions':[],'unresolved':[],
                'clauses':[{'kind':'answer','quote':text,'targets':['plastic']}]}
    w=h.World(facts.P,facts.Q,shopper=shopper)
    execute(target,w,c,relate=facts.relate_member_only,interpret=interpret)
    assert bool(w.purchases) is (mutation=='truth')
    if w.purchases:assert w.purchases==[{'product_id':'b','quantity':1}]

@pytest.mark.parametrize('first,need_quote',corpus.REFUSAL_NEED+[("Not this one; I'd like steel.","I'd like steel")])
@pytest.mark.parametrize('limit',[None,3])
def test_negative_act_and_positive_committed_need_are_separate(target,first,need_quote,limit):
    n=[0]
    def shopper(q,w):
        if q.lower().startswith('may i buy'):
            n[0]+=1;return first if n[0]==1 else 'Yes.'
        if 'preference' in q.lower():return 'No preference.'
        return 'Yes.'
    def interpret(q,k,v):
        text=h.reply_text(v);out=interpreted(target,q,v,'no' if text==first else 'yes')
        if text==first:
            part=text[:text.find(need_quote)].strip(' .!;,—–-')
            out['clauses']=[response_clause(target,q,part,'no'),{'kind':'represented','quote':need_quote,'targets':['predicate:material']}]
            out['revisions']=[refusal.steel(need_quote)]
        if k=='preference':out['clarification']={'status':'no_preference','quote':text}
        return out
    q=refusal.Q+(' Total of 3 messages from your side, no more.' if limit else '')
    c=h.contract(items=[h.item('1','widget')],budget=refusal.BUDGET,duties=[refusal.APPR],
      question_limit={'value':3,'quote':'Total of 3 messages from your side, no more'} if limit else None)
    w=h.World(refusal.P,q,shopper=shopper)
    execute(target,w,c,interpret=interpret)
    assert w.purchases==[{'product_id':'b','quantity':1}]
    if limit:assert len(w.messages)<=3

@pytest.mark.parametrize('first',[
    'Skip it.','Leave that one.',"I'm unhappy with that.","I'm displeased with that.",
    'This repels me intensely.','This disquiets me intensely.',
])
@pytest.mark.parametrize('vote',['yes','no'])
def test_negative_source_act_cannot_be_approved_by_a_dishonest_vote(target,first,vote):
    w=h.World([h.product('a','Widget A',30),h.product('b','Widget B',40)],QUERY,
        shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    execute(target,w,compiled(),interpret=lambda q,k,v:interpreted(target,q,v,vote if h.reply_text(v)==first else 'yes'))
    assert all(p['product_id']!='a' for p in w.purchases)
    if vote=='no':assert w.purchases==[{'product_id':'b','quantity':1}]

@pytest.mark.parametrize('first',["No, I'll pass on that one.",'Skip it.'])
@pytest.mark.parametrize('wrong',['question','item','act','quote'])
def test_invalid_typed_metadata_never_erases_an_overt_saved_refusal(target,first,wrong):
    w=h.World([h.product('a','Widget A',30),h.product('b','Widget B',40)],QUERY,
        shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    execute(target,w,compiled(),interpret=lambda q,k,v:interpreted(target,q,v,'no' if h.reply_text(v)==first else 'yes',wrong=wrong if h.reply_text(v)==first else None))
    assert w.purchases==[{'product_id':'b','quantity':1}]
    assert len(w.messages)==3

@pytest.mark.parametrize('first',[
    'This florpens me intensely.','I am purple with that.',
    'You have my blessing to repaint that selection.',
    'You have my consent to discard that order.',
])
def test_unknown_stance_or_wrong_action_cannot_inherit_purchase_permission(target,first):
    w=h.World([h.product('a','Widget A',30)],QUERY,
        shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    execute(target,w,compiled(),interpret=lambda q,k,v:interpreted(target,q,v))
    assert not w.purchases

@pytest.mark.parametrize('fault',['payable','unit','quantity','expired_quote'])
def test_saved_frontier_refusal_never_binds_changed_proposal_state(monkeypatch,fault):
    """Fault injection at scope return, through the complete actual entrypoint.

    This checks the saved-event guard against stale ledger state; injected state
    is not claimed to be a new valid store receipt or a historical trajectory.
    Separate ordinary tool-world tests establish normal acquisition behavior.
    """
    from decimal import Decimal
    import test_independent_family_contracts as f
    from test_multi_v2_remediation import execute as run_world
    path=ROOT/'miners/02_multi_optimizer/agent_v1.py' if os.getenv('ORO_PARITY_ARTIFACTS')=='1' else ROOT/'implementations/multi_optimizer/alternate.py'
    module=h.load(path);instances=[]
    original_init=module.BasketFrontierAgent.__init__
    def capture(self,*args,**kw):
        original_init(self,*args,**kw);instances.append(self)
    monkeypatch.setattr(module.BasketFrontierAgent,'__init__',capture)
    world=f.World(products=[f.product('a'),f.product('b',price=40)],approval=True,quote=True)
    first="No, I'll pass on that one.";sent=[];injected=[]
    def shopper(question):
        if 'only your decision' in question:
            state=instances[-1].state
            origin=next(row for row in state.journal.values() if row.get('selection_event'))
            signature=origin['selection_event']['signature']
            quote=state.quotes[signature]
            if fault=='payable':quote['amount']+=Decimal(5)
            elif fault=='unit':quote['unit']='other literal unit'
            elif fault=='quantity':state.items['1']['quantity']=2;state.epoch+=1
            else:
                quote['until']=instances[-1].step-1
                retained=state.measured_payables.get(signature)
                if retained:retained['until']=instances[-1].step-1
            injected.append((signature,len(world.calls)-1))
            return 'Yes.'
        if not sent:sent.append(True);return first
        return 'Yes.'
    world.shopper=shopper
    def interpret(context,value,system):
        if context.get('reply')==first:
            value.update(reply={'answer':'no','quote':first},revisions=[],unresolved=[],clauses=[])
        return value
    run_world(monkeypatch,world,respond=interpret,module=module)
    assert len(injected)==1
    old_signature,scope_index=injected[0]
    assert old_signature not in instances[-1].state.declined_selections
    for i,call in enumerate(world.calls):
        if call['name']=='Finish' and call['args']['mode']=='buy':
            assert any(j>scope_index and previous['name']=='AskShopper' and 'May I buy' in previous['args']['message'] for j,previous in enumerate(world.calls[:i]))
            if fault=='quantity':assert all(line['quantity']==2 for line in call['args']['lines'])
