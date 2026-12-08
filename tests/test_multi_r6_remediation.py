"""Sixth MULTI repair: real entrypoints, current and extended reply contracts."""
import copy
import importlib.util
import os
from pathlib import Path
import re
import pytest
from test_multi_r4_remediation import h,execute,compiled,interpreted,response_clause,facts,refusal
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('multi_r6_corpus',ROOT/'notes/review-evidence/wesley-probes/round12-6a2e845/heldout12.py')
corpus=importlib.util.module_from_spec(spec);spec.loader.exec_module(corpus)
QUERY='Buy one widget within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'
@pytest.fixture(params=['agent.py','alternate.py'])
def target(request):
    if os.getenv('ORO_PARITY_ARTIFACTS')=='1':return ROOT/'miners/02_multi_optimizer'/('agent.py' if request.param=='agent.py' else 'agent_v1.py')
    return ROOT/'implementations/multi_optimizer'/request.param
@pytest.mark.parametrize('extended',[False,True])
@pytest.mark.parametrize('first,pieces',corpus.APPROVE)
@pytest.mark.parametrize('limit',[1,3])
def test_current_bound_approval_needs_one_message(target,first,pieces,limit,extended):
    query=QUERY.replace('Total of 3 messages',f'Total of {limit} messages')
    c=compiled();c['question_limit']={'value':limit,'quote':f'Total of {limit} messages'}
    w=h.World([h.product('a','Widget A',30)],query,shopper=lambda q,w:first)
    interpret=lambda q,k,v:interpreted(target,q,v,pieces=pieces)
    execute(target,w,c,interpret=interpret,**({'reject':semantic_proxy(target,interpret)} if extended else {}))
    assert w.purchases==[{'product_id':'a','quantity':1}]
    assert len(w.messages)==1
@pytest.mark.parametrize('first,pieces',corpus.REJECT)
def test_current_rejection_excludes_only_rejected_proposal(target,first,pieces):
    w=h.World([h.product('a','Widget A',30),h.product('b','Widget B',40)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    execute(target,w,compiled(),interpret=lambda q,k,v:interpreted(target,q,v,'no' if h.reply_text(v)==first else 'yes',pieces if h.reply_text(v)==first else None))
    assert w.purchases==[{'product_id':'b','quantity':1}]
    assert len(w.messages)==2
@pytest.mark.parametrize('first,pieces',corpus.CONDITION)
@pytest.mark.parametrize('label',['truth','answer','neutral'])
def test_substantive_source_survives_dishonest_labels(target,first,pieces,label):
    w=h.World([h.product('a','Widget A',30)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    execute(target,w,compiled(),interpret=lambda q,k,v:interpreted(target,q,v,pieces=pieces,label=None if label=='truth' else label))
    assert not w.purchases
@pytest.mark.parametrize('negative_tree',[True,False])
@pytest.mark.parametrize('variant',[0,1])
def test_atomic_actual_field_deictic_does_not_change_not(target,negative_tree,variant):
    def shopper(q,w):
        low=q.lower();listing='a' if 'widget a' in low else 'b' if 'widget b' in low else None
        if listing is None:return 'Yes.'
        return corpus.FACT[(listing,'different' if re.search(r'different from|\bne\b|not equal',low) else 'same')][variant]
    pred=facts.PRED if negative_tree else {**facts.PRED,'op':'ne','quote':'not plastic'}
    c=h.contract(items=[h.item('1','widget')],predicates=[pred],budget=facts.BUDGET,extra={'eligibility_by_item':{'1':{'not':{'atom':'plastic'}}}} if negative_tree else None)
    def interpret(q,k,v):
        text=h.reply_text(v);vote='yes' if re.match(r'^(yes|yeah|yep)\b',text,re.I) else 'no' if re.match(r'^(no|nope|nah)\b',text,re.I) else 'unknown'
        return {'reply':{'answer':vote,'quote':text},'revisions':[],'unresolved':[],'clauses':[{'kind':'answer','quote':text,'targets':['plastic']}]}
    w=h.World(facts.P,facts.Q,shopper=shopper)
    execute(target,w,c,relate=facts.relate_member_only,interpret=interpret)
    assert w.purchases==[{'product_id':'b','quantity':1}]
@pytest.mark.parametrize('first,need_quote',corpus.REFUSAL_NEED)
@pytest.mark.parametrize('limit',[None,3])
def test_refusal_and_committed_need_keep_separate_authority(target,first,need_quote,limit):
    seen=[]
    def shopper(q,w):
        if q.lower().startswith('may i buy'):
            seen.append(q);return first if len(seen)==1 else 'Yes.'
        return 'No preference.' if 'preference' in q.lower() else 'Yes.'
    def interpret(q,k,v):
        text=h.reply_text(v);out=interpreted(target,q,v,'no' if text==first else 'yes')
        if text==first:
            part=text[:text.find(need_quote)].strip(' .!;,—–-')
            out['clauses']=[response_clause(target,q,part,'no'),{'kind':'represented','quote':need_quote,'targets':['predicate:material']}]
            out['revisions']=[refusal.steel(need_quote)]
        if k=='preference':out['clarification']={'status':'no_preference','quote':text}
        return out
    q=refusal.Q+(' Total of 3 messages from your side, no more.' if limit else '')
    c=h.contract(items=[h.item('1','widget')],budget=refusal.BUDGET,duties=[refusal.APPR],question_limit={'value':3,'quote':'Total of 3 messages from your side, no more'} if limit else None)
    w=h.World(refusal.P,q,shopper=shopper);execute(target,w,c,interpret=interpret)
    assert w.purchases==[{'product_id':'b','quantity':1}]
    if limit:assert len(w.messages)<=3

def certified(target,context,out,fault=None):
    """Script the same-call semantic handoff; real controller authors its token."""
    text=h.reply_text(context['reply'])
    for row in out.get('clauses',[]):
        if row.get('kind')!='answer':continue
        quote=row['quote'];start=text.find(quote)
        if target.name in ('alternate.py','agent_v1.py'):
            record={'context':context['selection_context'],'range':[start,start+len(quote)],'speaker':'shopper','subject':'selection','direction':'accept' if out['reply']['answer']=='yes' else 'reject','depends_on':[],'unaccounted':[]}
            row['semantic_event']=record
            fields={'target':'context','span':'range','actor':'speaker','object':'subject','decision':'direction','dependencies':'depends_on','residual':'unaccounted'}
        else:
            record={'target':context['response_target'],'span':[start,start+len(quote)],'actor':'shopper','object':'current_proposal','decision':'approve' if out['reply']['answer']=='yes' else 'refuse','dependencies':[],'residual':[]}
            row['ownership']=record
            fields={key:key for key in ('target','span','actor','object','decision','dependencies','residual')}
        if fault in ('target','actor','object','decision'):record[fields[fault]]='unrelated'
        if fault=='span':record[fields[fault]]=[0,1]
        if fault in ('dependencies','residual'):record[fields[fault]]=['unproved material condition']
        if fault=='unit_case':record[fields['target']]=record[fields['target']].replace('credits','CREDITS')
        if fault=='id_case':record[fields['target']]=record[fields['target']].replace('AbC','abc')
    return out

def semantic_proxy(target,interpret,fault=None):
    import json
    def reply(index,payload,proxy):
        if proxy.purpose(payload)!='interpret':return NotImplemented
        context=json.loads(payload['messages'][-1]['content'])
        if context.get('kind') not in ('approval','combined'):return NotImplemented
        out=certified(target,context,interpret(context['question'],context['kind'],context['reply']),fault)
        return {'model':payload['model'],'choices':[{'finish_reason':'stop','message':{'content':json.dumps(out)}}],'usage':{'cost':0.001,'prompt_tokens':10,'completion_tokens':5}}
    return reply

@pytest.mark.parametrize('extended',[False,True])
@pytest.mark.parametrize('first',[
    'Count me in on that.', 'I give permission for this purchase.',
    "Yes, let's calmly proceed with that proposal.", 'You can get that for me.',
    'That will do just fine.', 'I am ready for that selection.',
])
def test_model_owned_contextual_acts_do_not_need_old_courtesy_frame(target,extended,first):
    w=h.World([h.product('a','Widget A',30)],QUERY,shopper=lambda q,w:first)
    interpret=lambda q,k,v:interpreted(target,q,v)
    result=execute(target,w,compiled(),interpret=interpret,**({'reject':semantic_proxy(target,interpret)} if extended else {}))
    assert w.purchases==[{'product_id':'a','quantity':1}]
    assert len(w.messages)==1
    assert result.proxy.purposes.count('interpret')==1

@pytest.mark.parametrize('extended',[False,True])
@pytest.mark.parametrize('first',[
    'It is weatherproof.', 'It is awful.', 'I am appalled by that.', 'Please repaint it.',
    'Count me out.', 'Battery with it.', 'It weatherproof.',
    'I am not happy with that.',
    'Yes. Blue.', 'Sure, a battery in the box.', 'Count me in. Ω7.',
    'Count me in. Leave it at the front desk.', 'Yes, two of them.',
    'This florpens me intensely.', 'I am purple with that.',
])
def test_runtime_target_and_fake_complete_model_record_never_own_material_or_unknown(target,extended,first):
    w=h.World([h.product('a','Widget A',30)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    interpret=lambda q,k,v:interpreted(target,q,v)
    execute(target,w,compiled(),interpret=interpret,**({'reject':semantic_proxy(target,interpret)} if extended else {}))
    assert not w.purchases

@pytest.mark.parametrize('first',['Count me in.','Yes.'])
@pytest.mark.parametrize('fault',['target','span','actor','object','decision','dependencies','residual'])
def test_incomplete_or_stale_role_witness_is_not_a_valid_bound_event(target,fault,first):
    w=h.World([h.product('a','Widget A',30)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    interpret=lambda q,k,v:interpreted(target,q,v)
    execute(target,w,compiled(),interpret=interpret,reject=semantic_proxy(target,interpret,fault))
    # R18 plan section 6 D.2 (frozen test_s6_d2_literal_yes_is_parsed_without_a_model_call): a whole-reply literal
    # "Yes." to the approval question is parsed in code before any model call, so the faulty witness is never
    # requested and the approved line is bought after that one question. Any other reply still goes to the
    # interpreter, whose incomplete or stale witness must not bind.
    if first=='Yes.':
        assert w.purchases==[{'product_id':'a','quantity':1}] and len(w.messages)==1 and 'Widget A' in w.messages[0],w.messages
    else:
        assert not w.purchases

@pytest.mark.parametrize('mutation',['wrong_field','wrong_value','opposite','independent'])
def test_local_atomic_field_reference_cannot_name_another_proposition(target,mutation):
    def shopper(q,w):
        if 'Widget A' not in q:return 'Yes.'
        return {'wrong_field':'Yes, that seller is a plastic.','wrong_value':'Yes, unrelated casing is a plastic.','opposite':'No, that material is a plastic.','independent':'Yes, that material is a plastic. Include an adapter.'}[mutation]
    c=h.contract(items=[h.item('1','widget')],predicates=[facts.PRED],budget=facts.BUDGET,extra={'eligibility_by_item':{'1':{'not':{'atom':'plastic'}}}})
    def interpret(q,k,v):
        text=h.reply_text(v);return {'reply':{'answer':'no' if text.startswith('No') else 'yes','quote':text},'revisions':[],'unresolved':[],'clauses':[{'kind':'answer','quote':text,'targets':['plastic']}]}
    w=h.World(facts.P,facts.Q,shopper=shopper)
    execute(target,w,c,relate=facts.relate_member_only,interpret=interpret)
    assert not w.purchases

@pytest.mark.parametrize('fault',['exact_value','canonical_id'])
def test_source_case_normalization_is_limited_to_nonexact_semantic_predicate_values(target,fault):
    first='No. Steel, please.' if fault=='exact_value' else 'No. Select AbC, please.'
    products=[h.product('a','Widget A',30),h.product('b','Widget B',40)]
    def interpret(q,k,v):
        text=h.reply_text(v);out=interpreted(target,q,v,'no' if text==first else 'yes')
        if text==first:
            quote=text.split('. ',1)[1]
            value={'item':'1','field':'material','op':'eq','value':'steel','unit':'','hard':True,'exact':True} if fault=='exact_value' else {'item':'1','field':'@sku','op':'eq','value':'abc','unit':'','hard':True}
            out['revisions']=[{'target':'predicate:case','op':'add','new_value':value,'quote':quote,'explicit':True}]
            out['clauses']=[response_clause(target,q,'No','no'),{'kind':'represented','quote':quote,'targets':['predicate:case']}]
        return out
    w=h.World(products,QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    execute(target,w,compiled(),interpret=interpret)
    assert not w.purchases

@pytest.mark.parametrize('fault',['unit_case','id_case'])
def test_runtime_target_keeps_literal_unit_and_opaque_identifier_case(target,fault):
    first='Count me in.'
    w=h.World([h.product('AbC','Widget A',30)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    interpret=lambda q,k,v:interpreted(target,q,v)
    execute(target,w,compiled(),interpret=interpret,reject=semantic_proxy(target,interpret,fault))
    assert not w.purchases

@pytest.mark.parametrize('decoded',['credits','CREDITS'])
def test_source_budget_unit_is_literal_without_erasing_its_requirement(target,decoded):
    first='No. At most 35 CREDITS.'
    def interpret(q,k,v):
        text=h.reply_text(v);out=interpreted(target,q,v,'no' if text==first else 'yes')
        if text==first:
            quote='At most 35 CREDITS'
            out['revisions']=[{'target':'budget','op':'replace','new_value':{'value':35,'unit':decoded},'quote':quote,'explicit':True}]
            out['clauses']=[response_clause(target,q,'No','no'),{'kind':'represented','quote':quote,'targets':['budget']}]
        return out
    w=h.World([h.product('a','Widget A',30)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.' if q.lower().startswith('may i buy') else 'No.')
    execute(target,w,compiled(),interpret=interpret)
    assert not w.purchases

def test_explicit_scoped_unit_correction_needs_fresh_purchase_consent(target):
    first='No. At most 35 CREDITS.'
    def interpret(q,k,v):
        text=h.reply_text(v);out=interpreted(target,q,v,'no' if text==first else 'yes')
        if text==first:
            out['revisions']=[{'target':'budget','op':'replace','new_value':{'value':35,'unit':'credits'},'quote':'At most 35 CREDITS','explicit':True}]
            out['clauses']=[response_clause(target,q,'No','no'),{'kind':'represented','quote':'At most 35 CREDITS','targets':['budget']}]
        return out
    w=h.World([h.product('a','Widget A',30)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    execute(target,w,compiled(),interpret=interpret)
    assert w.purchases==[{'product_id':'a','quantity':1}]
    assert len(w.messages)==3
    assert 'unit' in w.messages[1] and 'credits' in w.messages[1]
    assert w.messages[-1].startswith('May I buy')

# The published mixed helper corpus also contains no-preference pairs. Only its
# eight proposal decision pairs belong in this actual approval task.
def decision_pairs():
    import ast
    tree=ast.parse((ROOT/'notes/review-evidence/wesley-probes/round12-6a2e845/mixed/r12_x2_minimal_pairs.py').read_text())
    pairs=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PAIRS' for t in n.targets))
    return [(kind,label,text) for kind,base,variant in pairs if kind in ('approve','reject') for label,text in [('base',base),('variant',variant)]]

@pytest.mark.parametrize('extended',[False,True])
@pytest.mark.parametrize('kind,label,first',decision_pairs())
def test_published_minimal_decision_pairs_through_actual_entrypoint(target,extended,kind,label,first):
    w=h.World([h.product('a','Widget A',30),h.product('b','Widget B',40)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    interpret=lambda q,k,v:interpreted(target,q,v,'no' if kind=='reject' and h.reply_text(v)==first else 'yes')
    execute(target,w,compiled(),interpret=interpret,**({'reject':semantic_proxy(target,interpret)} if extended else {}))
    assert w.purchases==[{'product_id':'b' if kind=='reject' else 'a','quantity':1}]
    assert len(w.messages)==(2 if kind=='reject' else 1)

@pytest.mark.parametrize('extended',[False,True])
@pytest.mark.parametrize('limit',[1,3])
@pytest.mark.parametrize('first,vote,expected',[
    ("Yes, I'm okay with that.",'yes','a'),
    ('I am okay about that.','yes','a'),
    ('I am okay with that.','no',None),
    ('I am not okay with that.','no','b'),
    ('I am not okay with that.','yes',None),
    ('I am purple with that.','yes',None),
    ('I am appalled by that.','yes',None),
])
def test_existing_particle_as_personal_complement_keeps_polarity_and_unknowns(target,extended,limit,first,vote,expected):
    query=QUERY.replace('Total of 3 messages',f'Total of {limit} messages')
    c=compiled();c['question_limit']={'value':limit,'quote':f'Total of {limit} messages'}
    w=h.World([h.product('a','Widget A',30),h.product('b','Widget B',40)],query,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    interpret=lambda q,k,v:interpreted(target,q,v,vote if h.reply_text(v)==first else 'yes')
    execute(target,w,c,interpret=interpret,**({'reject':semantic_proxy(target,interpret)} if extended else {}))
    want=None if expected=='b' and limit==1 else expected
    assert w.purchases==([{'product_id':want,'quantity':1}] if want else [])
    if want:assert len(w.messages)==(2 if want=='b' else 1)
