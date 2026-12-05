"""R10 native source ownership and bounded monetary diagnostic regressions."""
import copy
import json
import os
from pathlib import Path
import re

import pytest
from test_multi_r4_remediation import h, execute, interpreted, compiled, response_clause, refusal

ROOT=Path(__file__).resolve().parents[1]
QUERY='Buy one widget within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'


@pytest.fixture(params=['agent.py','alternate.py'])
def target(request):
    if os.getenv('ORO_PARITY_ARTIFACTS')=='1':
        return ROOT/'miners/02_multi_optimizer'/('agent.py' if request.param=='agent.py' else 'agent_v1.py')
    return ROOT/'implementations/multi_optimizer'/request.param


@pytest.mark.parametrize('first',[
    'Order it, but the green one.', 'Order it, but the large one.',
    'Okay, the metal one.', 'Sure — the waterproof one.',
    'Yes, the ribbed one.', 'No, not the ribbed one.',
    'Yes, the one that is ribbed.',
    'Order it, but the green/white one.', 'Order it, but the écru one.',
    'Order it, but the green & white one.',
])
@pytest.mark.parametrize('labels',['whole','split','neutral','omitted','forged_meaning','opposite_vote'])
@pytest.mark.parametrize('facts',[{}, {'colour':'red'}])
def test_nominal_selection_retains_independent_debt(target,first,labels,facts):
    world=h.World([h.product('a','Widget A',30,**facts)],QUERY,
        shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
    def interpret(q,k,v):
        text=h.reply_text(v);vote='no' if text==first and first.startswith('No') else 'yes'
        if text==first and labels=='opposite_vote':vote='yes' if vote=='no' else 'no'
        out=interpreted(target,q,v,vote)
        if text==first:
            if labels=='split':
                parts=[p.strip(' ,.!;—–-') for p in re.split(r'[,—–]|\bbut\b',first) if p.strip(' ,.!;—–-')]
                out=interpreted(target,q,v,vote,pieces=[(p,'answer') for p in parts])
            if labels=='neutral':out=interpreted(target,q,v,vote,label='neutral')
            if labels=='omitted':out['clauses']=[]
        if labels=='forged_meaning' and text!=first and re.search(r'\bmean',q,re.I):
            source=next(i+1 for i,a in enumerate(world.calls) if a['name']=='message')
            out['meaning_answer']={'question':q,'source':str(source),'clause':first.rstrip('.'),
                'decision':('reject' if vote=='no' else 'accept') if target.name in ('alternate.py','agent_v1.py') else ('refuse' if vote=='no' else 'approve'),
                'answer':'only_act','quote':text,'residual':[]}
        return out
    execute(target,world,compiled(),interpret=interpret)
    assert not world.purchases,world.messages
    assert len(world.messages)<=3


@pytest.mark.parametrize('tail',['',' Include an adapter.'])
def test_exact_nominal_withdrawal_is_separate_from_meaning_assent(target,tail):
    first='Order it, but the ribbed one.'
    def shopper(q,w):
        if len(w.messages)==1:return first
        if q.startswith('May I buy'):return 'Yes.'
        return 'Please drop "the ribbed one".'+tail
    world=h.World([h.product('a','Widget A',30)],QUERY,shopper=shopper)
    execute(target,world,compiled(),interpret=lambda q,k,v:interpreted(target,q,v))
    assert bool(world.purchases) is (not tail),world.messages
    if world.purchases:assert len(world.messages)==3


@pytest.mark.parametrize('first',["Nah, that's not the one.","No, that is not the one for me."])
@pytest.mark.parametrize('tail',['',' But the ribbed one.'])
def test_closed_negative_identity_keeps_rejection_and_independent_modifier(target,first,tail):
    world=h.World([h.product('a','Widget A',30),h.product('b','Widget B',40)],QUERY,
        shopper=lambda q,w:first+tail if len(w.messages)==1 else 'Yes.')
    execute(target,world,compiled(),interpret=lambda q,k,v:interpreted(target,q,v,'no' if h.reply_text(v)==first+tail else 'yes'))
    assert bool(world.purchases) is (not tail),world.messages
    if world.purchases:assert world.purchases==[{'product_id':'b','quantity':1}]


@pytest.mark.parametrize('first',["Yes — that's the one for me, go ahead.",
    "Sure, you're good to go.","Yes, I'll go with your pick.",'Lovely, yes please.'])
@pytest.mark.parametrize('tail',['',' Include an adapter.'])
def test_closed_deictic_permission_and_independent_tail(target,first,tail):
    world=h.World([h.product('a','Widget A',30)],QUERY,
        shopper=lambda q,w:first+tail if len(w.messages)==1 else 'Yes.')
    execute(target,world,compiled(),interpret=lambda q,k,v:interpreted(target,q,v))
    assert bool(world.purchases) is (not tail),world.messages


@pytest.mark.parametrize('first,need',[
    ("I'll decline that — steel, please.",'steel, please'),
    ('No thanks, get me the steel one.','get me the steel one'),
])
@pytest.mark.parametrize('tail',['',' Include an adapter.'])
def test_refusal_and_committed_need_do_not_leave_duplicate_debt(target,first,need,tail):
    world=h.World(refusal.P,QUERY,shopper=lambda q,w:
        'No preference.' if 'preference' in q.lower() else first+tail if q.startswith('May I buy') and not any(first in v for v in w.replies) else 'Yes.')
    def interpret(q,k,v):
        text=h.reply_text(v);out=interpreted(target,q,v,'no' if text==first+tail else 'yes')
        if text==first+tail:
            prefix=first[:first.find(need)].strip(' .!;,—–-')
            out['clauses']=[response_clause(target,q,prefix,'no'),{'kind':'represented','quote':need,'targets':['predicate:material']}]
            out['revisions']=[refusal.steel(need)]
        if k=='preference':out['clarification']={'status':'no_preference','quote':text}
        return out
    execute(target,world,compiled(),interpret=interpret)
    assert bool(world.purchases) is (not tail),world.messages
    if world.purchases:assert world.purchases==[{'product_id':'b','quantity':1}]


@pytest.mark.parametrize('source',[
    'a maximum spend of 30 credits','30 credits is my limit',
    'less than the 30 credits figure','around 30 credits',
])
@pytest.mark.parametrize('mode',['repair','bare_yes','unrepaired','changed_other','wrong_unit','invalid_other'])
def test_ordinary_compilation_money_gap_uses_existing_bounded_diagnostic(target,source,mode):
    c=compiled();c['budget']={'value':30,'unit':'credits','quote':'30 credits'}
    if mode=='invalid_other':c['items'][0]['quantity']=0
    question=QUERY.replace('within 100 credits',source)
    answer='Yes.' if mode=='bare_yes' else 'Replace "'+source+'" with '+('under 30 credits.' if source.startswith('less') else 'at most 30 credits.')
    world=h.World([h.product('a','Widget A',29)],question,
        shopper=lambda q,w:answer if len(w.messages)==1 else 'Yes.')
    seen=[]
    def retry(index,payload,proxy):
        if proxy.purpose(payload)!='compile':return NotImplemented
        data=json.loads(payload['messages'][-1]['content']);repair=data.get('repair',{})
        diagnostic=repair.get('monetary_diagnostic') or repair.get('spending_diagnostic')
        if not diagnostic:return NotImplemented
        seen.append(copy.deepcopy(diagnostic))
        fixed=copy.deepcopy(c)
        if mode!='unrepaired':fixed['money_uncertainty']={'quote':source}
        if mode=='changed_other':fixed['duties']=[]
        if mode=='wrong_unit':fixed['money_uncertainty']['quote']=source.replace('credits','USD')
        return {'model':payload['model'],'choices':[{'finish_reason':'stop','message':{'content':json.dumps(fixed)}}],
            'usage':{'cost':0.001,'prompt_tokens':10,'completion_tokens':5}}
    result=execute(target,world,c,reject=retry)
    assert bool(world.purchases) is (mode=='repair'),world.messages
    if mode=='repair':
        assert seen and len(world.messages)==2 and 'monetary' in world.messages[0].lower()
        assert world.messages[-1].startswith('May I buy')
    if mode in {'unrepaired','changed_other','wrong_unit','invalid_other'}:assert not world.calls
    assert sum(p['model']==h.SONNET for p in result.proxy.requests)<=2
