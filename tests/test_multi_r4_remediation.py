"""Fourth repair acceptance: actual source/artifact entrypoints and true query costs.

The published R10 corpus is development input. Its legacy adapters are read
only; these tests provide each engine's existing, distinct current protocol.
Q08's random objective omission is corrected only in this test's compiler.
"""
import copy
import importlib.util
import itertools
import os
from pathlib import Path
import re

import pytest
from test_multi_r2_remediation import h, execute

ROOT=Path(__file__).resolve().parents[1]
PROBES=ROOT/'notes/review-evidence/wesley-probes/round10-06c1461'

def probe(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module

corpus=probe('multi_r4_corpus',PROBES/'heldout10.py')
facts=probe('multi_r4_facts',PROBES/'multi/q03_fact_answers.py')
refusal=probe('multi_r4_refusal',PROBES/'multi/r10_m3_heldout_refusal_need.py')
tf6=probe('multi_r4_tf6',PROBES/'multi/q12_end_to_end.py')
q08=probe('multi_r4_q08',PROBES/'multi/q08_oracle.py')
QUERY='Buy one widget within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'

@pytest.fixture(params=['agent.py','alternate.py'])
def target(request):
    if os.getenv('ORO_PARITY_ARTIFACTS')=='1':
        return ROOT/'miners/02_multi_optimizer'/('agent.py' if request.param=='agent.py' else 'agent_v1.py')
    return ROOT/'implementations/multi_optimizer'/request.param

def compiled():
    return h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'},
        duties=[h.approval_duty('Ask for my approval before buying')],
        question_limit={'value':3,'quote':'Total of 3 messages'})

def response_clause(target,question,text,vote,kind='answer',wrong=None):
    row={'kind':kind,'quote':text,'targets':[]}
    # These are independently named public protocols, not a shared wrapper.
    if target.name in ('alternate.py','agent_v1.py'):
        basis={'question':question,'subject':'selection','items':['1'],'act':'accept' if vote=='yes' else 'reject'}
        row['response_to']=basis
    else:
        basis={'question':question,'scope':'current_proposal','items':['1'],'act':'approve' if vote=='yes' else 'refuse'}
        row['basis']=basis
    if wrong=='question':basis['question']='May I buy an unrelated stale offer for 12 USD?'
    if wrong=='item':basis['items']=['unrelated']
    if wrong=='act':basis['act']='invalid'
    if wrong=='quote':row['quote']='Not present in the reply.'
    return row

def interpreted(target,q,value,vote='yes',pieces=None,wrong=None,label=None):
    text=h.reply_text(value)
    rows=[response_clause(target,q,part,vote,kind,wrong) if kind=='answer' else {'quote':part,'kind':kind,'targets':[]} for part,kind in (pieces or [(text,'answer')])]
    if label is not None:rows=[response_clause(target,q,text,vote,label,wrong)]
    return {'reply':{'answer':vote,'quote':text},'revisions':[],'unresolved':[],'clauses':rows}

@pytest.mark.parametrize('first,pieces',corpus.APPROVE)
def test_r10_ordinary_approval_uses_exact_current_scope(target,first,pieces):
    w=h.World([h.product('a','Widget A',30)],QUERY,shopper=lambda q,w:first)
    execute(target,w,compiled(),interpret=lambda q,k,v:interpreted(target,q,v,pieces=pieces))
    assert w.purchases==[{'product_id':'a','quantity':1}]
    assert len(w.messages)==1

@pytest.mark.parametrize('first,pieces',corpus.REJECT)
def test_r10_refusal_excludes_old_selection_and_needs_new_approval(target,first,pieces):
    w=h.World([h.product('a','Widget A',30),h.product('b','Widget B',40)],QUERY,
        shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    execute(target,w,compiled(),interpret=lambda q,k,v:interpreted(target,q,v,'no' if h.reply_text(v)==first else 'yes',pieces if h.reply_text(v)==first else None))
    assert w.purchases==[{'product_id':'b','quantity':1}]
    assert len(w.messages)==2 and 'Widget B' in w.messages[-1]

@pytest.mark.parametrize('first,vote,expected',[
    ('This emboldens me considerably.','yes','a'),
    ('This disquiets me intensely.','no','b'),
    ('You have my blessing to acquire that selection.','yes','a'),
])
def test_new_speaker_stance_generalizes_without_new_sentence_patterns(target,first,vote,expected):
    w=h.World([h.product('a','Widget A',30),h.product('b','Widget B',40)],QUERY,
        shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    execute(target,w,compiled(),interpret=lambda q,k,v:interpreted(target,q,v,vote if h.reply_text(v)==first else 'yes'))
    assert w.purchases==[{'product_id':expected,'quantity':1}]
    assert len(w.messages)==(1 if vote=='yes' else 2)

@pytest.mark.parametrize('wrong',['question','item','act','quote'])
@pytest.mark.parametrize('vote',['yes','no'])
def test_misaligned_typed_response_requires_fresh_scope_and_approval(target,wrong,vote):
    first='This emboldens me considerably.' if vote=='yes' else 'This disquiets me intensely.'
    w=h.World([h.product('a','Widget A',30),h.product('b','Widget B',40)],QUERY,
        shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    execute(target,w,compiled(),interpret=lambda q,k,v:interpreted(target,q,v,vote if h.reply_text(v)==first else 'yes',wrong=wrong if h.reply_text(v)==first else None))
    assert w.purchases==[{'product_id':'a','quantity':1}]
    assert len(w.messages)==3
    assert 'authorize' in w.messages[1].lower() or 'permission' in w.messages[1].lower()

@pytest.mark.parametrize('first,vote',[
    ("No, I'll pass on that one.",'yes'),("Let's not buy that one.",'yes'),
    ('No thank you, please show me something else.','yes'),
    ('Go for it, thanks a lot.','no'),('Yes, please buy it.','no'),
])
def test_typed_response_cannot_invert_overt_speech_act_polarity(target,first,vote):
    w=h.World([h.product('a','Widget A',30)],QUERY,shopper=lambda q,w:first)
    execute(target,w,compiled(),interpret=lambda q,k,v:interpreted(target,q,v,vote))
    assert not w.purchases

@pytest.mark.parametrize('first',[
    'Yes. Include an adapter.','Yes. A charger in the box, please.','Yes. Blue.',
    'This emboldens me considerably. Include an adapter.',
    'This emboldens me considerably, Blue.',
    'That one is unacceptable.','That is unsuitable.',
])
@pytest.mark.parametrize('label',[None,'neutral','answer'])
def test_omitted_or_mislabelled_independent_content_survives_generic_yes(target,first,label):
    w=h.World([h.product('a','Widget A',30)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    def interpret(q,k,v):
        result=interpreted(target,q,v,label=label)
        if label is None:result['clauses']=[]
        return result
    execute(target,w,compiled(),interpret=interpret)
    assert not w.purchases

@pytest.mark.parametrize('first,pieces',corpus.CONDITION)
def test_r10_explicit_unresolved_conditions_stay_live(target,first,pieces):
    w=h.World([h.product('a','Widget A',30)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    def interpret(q,k,v):
        text=h.reply_text(v);result=interpreted(target,q,v)
        if text==first:result['unresolved']=[{'target':'unrepresented condition','quote':x} for x,label in pieces if label=='condition']
        return result
    execute(target,w,compiled(),interpret=interpret)
    assert not w.purchases

@pytest.mark.parametrize('variant',[0,1])
@pytest.mark.parametrize('negative_tree',[False,True])
@pytest.mark.parametrize('mode',['truth','contradiction','independent','wrong_subject'])
def test_r10_atomic_facts_keep_referent_polarity_and_independent_siblings(target,variant,negative_tree,mode):
    def shopper(question,world):
        low=question.lower()
        listing='a' if 'widget a' in low else 'b' if 'widget b' in low else None
        if listing is None:return 'Yes.'
        comparison='different' if re.search(r'different from|\bne\b|not equal',low) else 'same'
        text=corpus.FACT[(listing,comparison)][variant]
        if mode=='contradiction':text=re.sub(r'^(Yes|Yep)', 'No',text) if text.startswith(('Yes','Yep')) else re.sub(r'^No','Yes',text)
        if mode=='independent':text+=' Include an adapter.'
        if mode=='wrong_subject':text=('Yes' if text.startswith(('Yes','Yep')) else 'No')+', unrelated casing is plastic.'
        return text
    pred=facts.PRED if negative_tree else {**facts.PRED,'op':'ne','quote':'not plastic'}
    c=h.contract(items=[h.item('1','widget')],predicates=[pred],budget=facts.BUDGET,
        extra={'eligibility_by_item':{'1':{'not':{'atom':'plastic'}}}} if negative_tree else None)
    def interpret(q,k,v):
        text=h.reply_text(v);vote='yes' if re.match(r'^(yes|yep|yeah)\b',text,re.I) else 'no' if re.match(r'^(no|nope|nah)\b',text,re.I) else 'unknown'
        return {'reply':{'answer':vote,'quote':text},'revisions':[],'unresolved':[],
                'clauses':[{'kind':'answer','quote':text,'targets':['plastic']}]}
    w=h.World(facts.P,facts.Q,shopper=shopper)
    execute(target,w,c,relate=facts.relate_member_only,interpret=interpret)
    assert bool(w.purchases) is (mode=='truth')
    if w.purchases:assert w.purchases==[{'product_id':'b','quantity':1}]

@pytest.mark.parametrize('first,need_quote',corpus.REFUSAL_NEED)
@pytest.mark.parametrize('limit',[None,3])
def test_r10_refusal_and_committed_need_own_separate_clauses(target,first,need_quote,limit):
    n=[0]
    def shopper(q,w):
        if q.lower().startswith('may i buy'):
            n[0]+=1;return first if n[0]==1 else 'Yes.'
        if 'preference' in q.lower():return 'No preference.'
        return 'Yes.'
    def interpret(q,k,v):
        text=h.reply_text(v);result=interpreted(target,q,v,'no' if text==first else 'yes')
        if text==first:
            part=text[:text.find(need_quote)].strip(' .!;,—–-')
            result['clauses']=[response_clause(target,q,part,'no'),{'kind':'represented','quote':need_quote,'targets':['predicate:material']}]
            result['revisions']=[refusal.steel(need_quote)]
        if k=='preference':result['clarification']={'status':'no_preference','quote':text}
        return result
    q=refusal.Q+(' Total of 3 messages from your side, no more.' if limit else '')
    c=h.contract(items=[h.item('1','widget')],budget=refusal.BUDGET,duties=[refusal.APPR],
        question_limit={'value':3,'quote':'Total of 3 messages from your side, no more'} if limit else None)
    w=h.World(refusal.P,q,shopper=shopper)
    execute(target,w,c,interpret=interpret)
    assert w.purchases==[{'product_id':'b','quantity':1}]
    if limit:assert len(w.messages)<=limit

@pytest.mark.parametrize('expression,strict',[
    *[(x,False) for x in corpus.INCLUSIVE],*[(x,True) for x in corpus.STRICT],
    ('beneath 459 PHP',True),('<= 459 PHP',False),('< 459 PHP',True),
    ('less than or equal to 459 PHP',False),('Do not spend more than 459 PHP',False),('not 459 PHP or more',True),('NOT 459 PHP OR MORE',True),
])
@pytest.mark.parametrize('decoded',[None,False,True])
def test_full_money_operator_reconciles_source_and_actual_boundary(target,expression,strict,decoded):
    products=[tf6.vprod('h1','BL22B headphones red','h1-r',459,color='red',model='BL22B'),
        tf6.vprod('h2','BL22B headphones beige','h2-b',459,color='beige',model='BL22B'),
        tf6.vprod('h3','QX9 headphones red','h3-r',399,color='red',model='QX9')]
    c=tf6.tf6_contract()
    if decoded is not None:c['budget']['strict']=decoded
    w=tf6.TF6World(copy.deepcopy(products),tf6.TF6Q.replace('at or below 459 PHP',expression),stockout_on_add=None,
        shopper=lambda q,w:'No preference.',max_steps=30)
    execute(target,w,c,relate=tf6.tf6_relate)
    expected={'product_id':'h3','sku':'h3-r'} if strict else {'product_id':'h1','sku':'h1-r'}
    assert w.purchases==[expected]

@pytest.mark.parametrize('bad',[False.__str__(),'true',0,1,[],None])
def test_schema_invalid_strictness_stops_before_tools(target,bad):
    q='Buy one widget cheaper than 50 credits.'
    c=h.contract(items=[h.item('1','widget')],budget={'value':50,'unit':'credits','quote':'50 credits','strict':bad})
    w=h.World([h.product('a','Widget A',30)],q)
    execute(target,w,c)
    assert not w.calls and not w.purchases

@pytest.mark.parametrize('expression',[
    'not below 50 credits','not less than or equal to 50 credits','at least 50 credits',
    'not 50 credits or below','50 credits minimum',
    'under 50 credits and at or below 50 credits',
])
def test_denied_lower_or_conflicting_money_source_is_not_silently_a_cap(target,expression):
    c=h.contract(items=[h.item('1','widget')],budget={'value':50,'unit':'credits','quote':'50 credits','strict':False})
    w=h.World([h.product('a','Widget A',30)],'Buy one widget '+expression+'.')
    execute(target,w,c)
    assert not w.calls and not w.purchases

@pytest.mark.parametrize('wrong_unit',['USD','tokens'])
def test_wrong_payable_unit_cannot_borrow_money_operand_scope(target,wrong_unit):
    c=h.contract(items=[h.item('1','widget')],budget={'value':50,'unit':'credits','quote':'50 credits','strict':True})
    w=h.World([h.product('a','Widget A',30,currency=wrong_unit)],'Buy one widget under 50 credits.')
    execute(target,w,c)
    assert not w.purchases

OMITTED_OBJECTIVE_SEEDS=[seed for seed in range(120) if q08.make_case(seed)[-1]=='none']
@pytest.mark.parametrize('seed',OMITTED_OBJECTIVE_SEEDS)
def test_q08_actual_query_minimum_with_truthful_compiled_objective(target,seed,monkeypatch):
    products,items,same,voucher,budget,original_objective=q08.make_case(seed)
    assert original_objective=='none'  # historical fixture/compiler omission
    # Enumerate independently of either engine and the old OPT verdict branch.
    feasible=[]
    domains=[[p for p in products if p['category']==item['kind']] for item in items]
    for selection in itertools.product(*domains):
        quantities={p['product_id']:sum(it['quantity'] for pp,it in zip(selection,items) if pp['product_id']==p['product_id']) for p in selection}
        if any(p['in_stock'] is False or type(p['in_stock']) is int and p['in_stock']<quantities[p['product_id']] for p in selection):continue
        if same and len({p['seller'] for p in selection})>1:continue
        total=sum(p['price']*it['quantity'] for p,it in zip(selection,items))
        if voucher and total>=voucher['threshold']:total-=min(total,voucher['discount'])
        if total<=budget:feasible.append(total)
    expected=min(feasible) if feasible else None
    original_run=q08.run
    def truthful_run(agent,world,contract,**kwargs):
        c=copy.deepcopy(contract)
        assert 'with the lowest total' in world.query
        c['objective']={'mode':'lexicographic','scope':'basket','criteria':[{'field':'@payable_total','direction':'min'}],'quote':'the lowest total'}
        return original_run(agent,world,c,**kwargs)
    monkeypatch.setattr(q08,'run',truthful_run)
    result,*_=q08.run_case(target,seed)
    assert not result.hung and result.error is None
    purchases=result.world.purchases
    if expected is None:assert not purchases
    else:
        assert purchases
        prices={p['product_id']:p['price'] for p in products}
        actual=sum(prices[line['product_id']]*line['quantity'] for line in purchases[0]['lines'])
        if voucher and actual>=voucher['threshold']:actual-=min(actual,voucher['discount'])
        assert actual==expected

def test_factual_answer_does_not_authorize_later_purchase_question(target):
    q=facts.Q+' Ask for my approval before buying.'
    c=h.contract(items=[h.item('1','widget')],predicates=[{**facts.PRED,'op':'ne','quote':'not plastic'}],
        budget=facts.BUDGET,duties=[h.approval_duty('Ask for my approval before buying')])
    def shopper(question,world):
        low=question.lower()
        if low.startswith('may i buy'):return 'Yes, steel is not plastic.'
        listing='a' if 'widget a' in low else 'b' if 'widget b' in low else None
        if listing is None:return 'No preference.'
        comparison='different' if re.search(r'different from|\bne\b|not equal',low) else 'same'
        return corpus.FACT[(listing,comparison)][0]
    def interpret(question,kind,value):
        text=h.reply_text(value)
        vote='yes' if re.match(r'^(yes|yep|yeah)\b',text,re.I) else 'no' if text.startswith('No') else 'unknown'
        return {'reply':{'answer':vote,'quote':text},'revisions':[],'unresolved':[],
                'clauses':[{'kind':'answer','quote':text,'targets':['plastic']}]}
    w=h.World(facts.P,q,shopper=shopper)
    execute(target,w,c,relate=facts.relate_member_only,interpret=interpret)
    assert any(question.lower().startswith('may i buy') for question in w.messages)
    assert not w.purchases
