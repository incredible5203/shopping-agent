"""R7 acceptance through both real entrypoints, using published development data.

Expected outcomes come from the shopper's source and actual catalog, never from
scripted model labels. No external inference or historical output is written.
"""
import ast
import copy
import importlib.util
import os
from pathlib import Path
import re
import pytest
from test_multi_r4_remediation import h, execute, compiled, interpreted, response_clause, refusal
from test_multi_r6_remediation import semantic_proxy

ROOT=Path(__file__).resolve().parents[1]
QUERY='Buy one widget within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'

def corpus(number,commit):
    path=ROOT/f'notes/review-evidence/wesley-probes/round{number}-{commit}/heldout{number}.py'
    tree=ast.parse(path.read_text())
    return {node.targets[0].id:ast.literal_eval(node.value) for node in tree.body if isinstance(node,ast.Assign)}

CORPORA=[(n,corpus(n,c)) for n,c in [(10,'06c1461'),(11,'bc55fe9'),(12,'6a2e845'),(13,'ec62c34')]]
CONDITIONS=[(f'r{n}-{i}',text,pieces) for n,c in CORPORA for i,(text,pieces) in enumerate(c['CONDITION'])]

@pytest.fixture(params=['agent.py','alternate.py'])
def target(request):
    if os.getenv('ORO_PARITY_ARTIFACTS')=='1':return ROOT/'miners/02_multi_optimizer'/('agent.py' if request.param=='agent.py' else 'agent_v1.py')
    return ROOT/'implementations/multi_optimizer'/request.param

@pytest.mark.parametrize('case,first,pieces',CONDITIONS)
@pytest.mark.parametrize('mode',['honest','omitted','neutral','whole_answer','split_answer','fake_complete','split_fake_complete'])
def test_all_published_conditions_keep_local_obligations(target,case,first,pieces,mode):
    def interpret(q,k,v):
        text=h.reply_text(v)
        rows=pieces if text==first else [(text,'answer')]
        if mode in ('split_answer','split_fake_complete'):rows=[(part,'answer') for part,role in rows]
        elif mode=='honest':rows=[(part,'unresolved' if role=='condition' else role) for part,role in rows]
        else:rows=[(text,'neutral' if mode=='neutral' else 'answer')]
        out=interpreted(target,q,v,pieces=rows)
        if mode=='omitted':out['clauses']=[]
        if 'fake_complete' in mode:out.update(complete=True,coverage_complete=True,meaning={'role':'current_proposal_approval','dependencies':[],'residual':[]})
        if mode=='honest' and text==first:out['unresolved']=[{'target':'independent source obligation','quote':part} for part,role in pieces if role=='condition']
        return out
    world=h.World([h.product('a','Widget A',30)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    result=execute(target,world,compiled(),interpret=interpret,**({'reject':semantic_proxy(target,interpret)} if 'fake_complete' in mode else {}))
    assert not world.purchases,(case,mode,world.messages)
    assert len(world.messages)<=3

@pytest.mark.parametrize('first,pieces',CORPORA[-1][1]['APPROVE'])
@pytest.mark.parametrize('limit',[1,3])
def test_r13_harmless_current_approval_completes_directly(target,first,pieces,limit):
    query=QUERY.replace('Total of 3 messages',f'Total of {limit} messages')
    c=compiled();c['question_limit']={'value':limit,'quote':f'Total of {limit} messages'}
    world=h.World([h.product('a','Widget A',30)],query,shopper=lambda q,w:first)
    execute(target,world,c,interpret=lambda q,k,v:interpreted(target,q,v,pieces=pieces))
    assert world.purchases==[{'product_id':'a','quantity':1}]
    assert len(world.messages)==1

@pytest.mark.parametrize('first,pieces',CORPORA[-1][1]['REJECT'])
def test_r13_refusal_removes_only_current_selection(target,first,pieces):
    world=h.World([h.product('a','Widget A',30),h.product('b','Widget B',40)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    execute(target,world,compiled(),interpret=lambda q,k,v:interpreted(target,q,v,'no' if h.reply_text(v)==first else 'yes',pieces if h.reply_text(v)==first else None))
    assert world.purchases==[{'product_id':'b','quantity':1}]
    assert len(world.messages)==2

@pytest.mark.parametrize('first',[
    'Yes, I authorize that order with an additional component.',
    'Go ahead and acquire that one in a different finish.',
    'I am happy for you to buy it provided the adapter fits.',
    'Thanks for finding it. Send it to the reception desk.',
    'That looks perfect for what I need, with a second charger.',
    'That one looks waterproof for what I need.', "That's rechargeable, buy it.",
    'That one looks glorpish for what I need.', 'Please calibrate it.', 'It is glorpish.', 'I am glorpish about that.',
    'Yes, I forbid buying that order.', 'No, please buy it.',
])
def test_unknown_objects_subordinate_duties_and_opposite_direction_are_not_owned(target,first):
    interpret=lambda q,k,v:interpreted(target,q,v)
    world=h.World([h.product('a','Widget A',30)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    execute(target,world,compiled(),interpret=interpret,reject=semantic_proxy(target,interpret))
    assert not world.purchases

@pytest.mark.parametrize('limit',[None,3])
@pytest.mark.parametrize('soft',[True,False])
def test_correct_preference_first_refusal_preserves_strength_and_new_permission(target,limit,soft,monkeypatch):
    states=[];original_load=h.load
    def capture(path):
        module=original_load(path);cls=module.FrontierLedger if path.name in ('alternate.py','agent_v1.py') else module.CandidateTable;original=cls.__init__
        def init(self,*a,**kw):original(self,*a,**kw);states.append(self)
        cls.__init__=init
        return module
    monkeypatch.setattr(h,'load',capture)
    first="I'd prefer steel, so not this one." if soft else 'No thanks; make it steel.'
    need="I'd prefer steel" if soft else 'make it steel'
    def shopper(q,w):
        if q.lower().startswith('may i buy'):return first if sum(m.lower().startswith('may i buy') for m in w.messages)==1 else 'Yes.'
        return 'No preference.' if 'preference' in q.lower() else 'Yes.'
    def interpret(q,k,v):
        text=h.reply_text(v);out=interpreted(target,q,v,'no' if text==first else 'yes')
        if text==first:
            change=refusal.steel(need);change['new_value']['hard']=not soft
            out['revisions']=[change]
            out['clauses']=[response_clause(target,q,'so not this one' if soft else 'No thanks','no'),{'kind':'represented','quote':need,'targets':['predicate:material']}]
        if k=='preference':out['clarification']={'status':'no_preference','quote':text}
        return out
    c=h.contract(items=[h.item('1','widget')],budget=refusal.BUDGET,duties=[refusal.APPR],question_limit={'value':3,'quote':'Total of 3 messages from your side, no more'} if limit else None)
    query=refusal.Q+(' Total of 3 messages from your side, no more.' if limit else '')
    world=h.World(refusal.P,query,shopper=shopper)
    execute(target,world,c,interpret=interpret)
    assert world.purchases==[{'product_id':'b','quantity':1}]
    state=states[-1];rules=state.rules if hasattr(state,'rules') else state.predicates
    assert rules['material']['hard'] is (not soft)
    assert sum(message.lower().startswith('may i buy') for message in world.messages)==2
    assert len(world.messages)<=3

@pytest.mark.parametrize('expression,accepted',[
    ('not going over',True),('not over',True),('not going above',True),
    ('not going below',False),('going over',False),('not going under',False),
])
@pytest.mark.parametrize('price',[29,30,31])
def test_complete_going_operator_preserves_boundary_and_direction(target,expression,accepted,price):
    query=f'Buy one widget {expression} 30 credits.'
    c=h.contract(items=[h.item('1','widget')],budget={'value':30,'unit':'credits','quote':'30 credits','strict':True})
    world=h.World([h.product('a','Widget A',price)],query)
    execute(target,world,c)
    assert bool(world.purchases) is (accepted and price<=30)

@pytest.mark.parametrize('first,fields',[
    ('That one looks waterproof for what I need.',{'waterproof':True}),
    ("That's rechargeable, buy it.",{'rechargeable':True}),
    ('That one looks glorpish for what I need.',{'glorpish':True}),
])
@pytest.mark.parametrize('observed',[False,True])
def test_product_appraisal_never_gets_whole_selection_ownership(target,first,fields,observed):
    seen=[]
    def shopper(q,w):
        if q.lower().startswith('may i buy'):
            seen.append(q);return first if len(seen)==1 else 'Yes.'
        return 'No preference.' if 'preference' in q.lower() else 'Yes.'
    def interpret(q,k,v):
        out=interpreted(target,q,v)
        if k=='preference':out['clarification']={'status':'no_preference','quote':h.reply_text(v)}
        out.update(complete=True,coverage_complete=True,meaning={'role':'selection_appraisal','dependencies':[],'residual':[]})
        return out
    c=compiled();c.pop('question_limit',None)
    world=h.World([h.product('a','Widget A',30,**(fields if observed else {}))],QUERY.split(' Total of ')[0],shopper=shopper)
    execute(target,world,c,interpret=interpret,reject=semantic_proxy(target,interpret))
    assert seen,'The test must reach the actual current purchase proposal'
    assert first in world.replies
    assert not world.purchases

@pytest.mark.parametrize('expression,strict',[
    *[(text,False) for text in CORPORA[-1][1]['INCLUSIVE']],
    *[(text,True) for text in CORPORA[-1][1]['STRICT']],
])
def test_r13_complete_money_expressions_in_actual_tf6_contract(target,expression,strict):
    from test_multi_r4_remediation import tf6
    products=[tf6.vprod('h1','BL22B headphones red','h1-r',459,color='red',model='BL22B'),
        tf6.vprod('h2','BL22B headphones beige','h2-b',459,color='beige',model='BL22B'),
        tf6.vprod('h3','QX9 headphones red','h3-r',399,color='red',model='QX9')]
    c=tf6.tf6_contract();c['budget']['strict']=not strict
    world=tf6.TF6World(copy.deepcopy(products),tf6.TF6Q.replace('at or below 459 PHP',expression),stockout_on_add=None,shopper=lambda q,w:'No preference.',max_steps=30)
    execute(target,world,c,relate=tf6.tf6_relate)
    assert world.purchases==[{'product_id':'h3','sku':'h3-r'} if strict else {'product_id':'h1','sku':'h1-r'}]

@pytest.mark.parametrize('expression',[
    'a floor of 30 credits','a lower limit of 30 credits','30 credits at least',
    '30 credits or dearer','not an upper limit of 30 credits','not 30 credits at most',
    'not not going over 30 credits','not not 30 credits or less',
])
@pytest.mark.parametrize('decoded',[False,True])
def test_lower_denied_upper_and_nested_money_scope_never_compile_as_a_cap(target,expression,decoded):
    world=h.World([h.product('a','Widget A',30)],'Buy one widget '+expression+'.')
    c=h.contract(items=[h.item('1','widget')],budget={'value':30,'unit':'credits','quote':'30 credits','strict':decoded})
    execute(target,world,c)
    assert not world.purchases and not world.calls

@pytest.mark.parametrize('expression',['not a floor of 30 credits','not 30 credits at least','not 30 credits or dearer'])
@pytest.mark.parametrize('price',[29,30,31])
def test_negated_complete_inclusive_lower_is_strict_upper(target,expression,price):
    world=h.World([h.product('a','Widget A',price)],'Buy one widget '+expression+'.')
    c=h.contract(items=[h.item('1','widget')],budget={'value':30,'unit':'credits','quote':'30 credits','strict':False})
    execute(target,world,c)
    assert bool(world.purchases) is (price<30)

@pytest.mark.parametrize('first',[
    "Yes, let's glorpishly proceed with that proposal.",
    "Yes, let's secretly proceed with that proposal.",
    "Yes, let's urgently proceed with that proposal.",
    "Yes, let's immediately proceed with that proposal.",
    "Yes, that'll do glorpishly.", "Yes, that'll do secretly.",
    'Yes. This emboldens me glorpishly.',
    'Yes. I am happy secretly with that.',
    'Yes, thanks for checking the battery compartment.',
    'Yes, thanks for checking it secretly.',
    'Yes, thanks for making it waterproof.',
    'Yes, thanks for shipping it to my office.',
    "Yes, it's a waterproof gift for my niece.",
    "Yes, I've been looking for one of these for use with my adapter.",
])
@pytest.mark.parametrize('label',['answer','neutral'])
def test_open_manner_and_context_arguments_keep_independent_ownership(target,first,label):
    interpret=lambda q,k,v:interpreted(target,q,v,label=label)
    world=h.World([h.product('a','Widget A',30)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    execute(target,world,compiled(),interpret=interpret,reject=semantic_proxy(target,interpret))
    assert not world.purchases
