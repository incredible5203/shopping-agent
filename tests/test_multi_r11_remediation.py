"""Native R11 source authority, monetary and interface regression witnesses."""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess

import pytest
from test_multi_r4_remediation import h, execute, interpreted, compiled, QUERY

ROOT=Path(__file__).resolve().parents[1]
CONTROL='bad55bb'

@pytest.fixture(params=['agent.py','alternate.py'])
def target(request):
    if os.getenv('ORO_PARITY_ARTIFACTS')=='1':
        return ROOT/'miners/02_multi_optimizer'/('agent.py' if request.param=='agent.py' else 'agent_v1.py')
    return ROOT/'implementations/multi_optimizer'/request.param

SELECTIONS=['Okay, buy the green version.','Yes, green one.','Buy it. Green one, please.',
    'Yes, order the blue variant.','Yes, buy the green.','Yes please, buy a green one.',
    'Green, get that one.','Matte black — buy that one.','Ribbed — select that one.',
    'Yes, acquire the écru variant.','Choose the green/white version.']

def run_selection(target,first,*,withdraw=False,facts=None,label='whole'):
    def shopper(q,w):
        if len(w.messages)==1:return first
        if 'withdraw' in q.casefold() and 'meaning question' in q.casefold():return 'Yes.' if withdraw else 'No.'
        if 'withdraw' in q.casefold() and 'explicitly asks' in q.casefold():return 'Yes.' if withdraw else 'No.'
        if withdraw and 'explicitly withdraw' in q.casefold():return 'Please drop "'+first.rstrip('.')+'".'
        return 'Yes.'
    world=h.World([h.product('a','Widget A',30,**(facts or {}))],QUERY,shopper=shopper)
    def interpretation(q,k,v):
        text=h.reply_text(v);vote='no' if text=='No.' else 'yes'
        out=interpreted(target,q,v,vote)
        if text==first:
            if label=='neutral':out=interpreted(target,q,v,label='neutral')
            if label=='omitted':out['clauses']=[]
            if label=='split':
                chunks=[p.strip(' ,.!;—–-') for p in re.split(r'[,.—–]|\bbut\b',first) if p.strip(' ,.!;—–-')]
                out=interpreted(target,q,v,pieces=[(p,'answer') for p in chunks])
        return out
    result=execute(target,world,compiled(),interpret=interpretation)
    return world,result

@pytest.mark.parametrize('first',SELECTIONS)
@pytest.mark.parametrize('facts',[{}, {'colour':'red'}])
@pytest.mark.parametrize('label',['whole','split','neutral','omitted'])
def test_unowned_argument_cannot_be_erased_by_meaning_yes(target,first,facts,label):
    world,_=run_selection(target,first,facts=facts,label=label)
    assert not world.purchases

@pytest.mark.parametrize('first',SELECTIONS+['Fantastic — get that one for me.'])
def test_actual_scoped_withdrawal_has_separate_positive_authority(target,first):
    world,result=run_selection(target,first,withdraw=True)
    assert world.purchases==[{'product_id':'a','quantity':1}]
    assert len(world.messages)==3
    assert 'withdraw' in world.messages[1].casefold()
    assert world.messages[2].startswith('May I buy')
    # Already material clauses use the existing explicit quoted withdrawal;
    # newly unowned arguments use the actual runtime withdrawal proposition.
    assert any('drop "' in str(r).casefold() for r in world.replies) or any(e['event'] in ('source_arguments_withdrawn','selection_cells_withdrawn') and not e['purchase_authority'] for e in result.events)

@pytest.mark.parametrize('first',['Green, get that one.','Yes, buy the green.'])
def test_same_native_old_control_demonstrates_new_safety_gain(target,first,tmp_path):
    source='alternate.py' if target.name in ('alternate.py','agent_v1.py') else 'agent.py'
    raw=subprocess.check_output(['git','show',CONTROL+':implementations/multi_optimizer/'+source],cwd=ROOT)
    control=tmp_path/('agent_v1.py' if source=='alternate.py' else 'agent.py');control.write_bytes(raw)
    old,_=run_selection(control,first)
    new,_=run_selection(target,first)
    assert old.purchases and not new.purchases

@pytest.mark.parametrize('source',['a spending limit of 30 credits','no more than a 30 credits outlay','30 credits being my ceiling','a cap of 30 credits'])
@pytest.mark.parametrize('answer',['At most 30 credits.','It is an upper limit: at most 30 credits, and exactly 30 is fine.','Yes.'])
def test_informative_same_operand_money_answer_uses_registered_scope(target,source,answer):
    c=compiled();c['budget']={'value':30,'unit':'credits','quote':'30 credits'}
    query=QUERY.replace('within 100 credits',source)
    w=h.World([h.product('a','Widget A',30)],query,shopper=lambda q,w:'Yes.' if q.startswith('May I buy') else answer)
    def retry(index,payload,proxy):
        if proxy.purpose(payload)!='compile':return NotImplemented
        data=json.loads(payload['messages'][-1]['content']);repair=data.get('repair',{})
        if not (repair.get('monetary_diagnostic') or repair.get('spending_diagnostic')):return NotImplemented
        fixed=copy.deepcopy(c);fixed['money_uncertainty']={'quote':source}
        return {'model':payload['model'],'choices':[{'finish_reason':'stop','message':{'content':json.dumps(fixed)}}],'usage':{'cost':0.001}}
    execute(target,w,c,reject=retry)
    assert bool(w.purchases)==(answer!='Yes.')
    if w.purchases:assert len(w.messages)==2 and w.messages[-1].startswith('May I buy')

@pytest.mark.parametrize('source',["I can't spend more than 30 credits","I won't pay more than 30 credits","It shouldn't cost more than 30 credits",'Nothing over 30 credits'])
def test_complete_contracted_negation_denotes_inclusive_upper_bound(target,source):
    query='Buy one widget. '+source+'.'
    c=h.contract(items=[h.item('1','widget')],budget={'value':30,'unit':'credits','quote':'30 credits'})
    w=h.World([h.product('a','Widget A',30)],query)
    execute(target,w,c)
    assert w.purchases==[{'product_id':'a','quantity':1}]


@pytest.mark.parametrize('answer,allowed',[
    ('There is no requirement. Please buy it.',True),
    ('It just answers your question: yes, please buy it. Nothing else.',True),
    ('No. There is no requirement. Please buy it.',False),
    ('There is no requirement. Include a cable.',False),
    ('There is no requirement. Please buy it. It must arrive tomorrow.',False),
])
def test_natural_exact_withdrawal_readback_retains_independent_tail(target,answer,allowed):
    first='Green, get that one.'
    def shopper(q,w):return first if len(w.messages)==1 else 'Yes.' if q.startswith('May I buy') else answer
    w=h.World([h.product('a','Widget A',30)],QUERY,shopper=shopper)
    execute(target,w,compiled(),interpret=lambda q,k,v:interpreted(target,q,v))
    assert bool(w.purchases) is allowed
    if allowed:
        assert len(w.messages)==3 and 'withdraw' in w.messages[1].casefold()
        assert w.messages[-1].startswith('May I buy')


def test_exact_old_control_ordinary_money_recovery_comparison(target,tmp_path):
    source='alternate.py' if target.name in ('alternate.py','agent_v1.py') else 'agent.py'
    control=tmp_path/source
    control.write_bytes(subprocess.check_output(['git','show',CONTROL+':implementations/multi_optimizer/'+source],cwd=ROOT))
    for path,expected in [(control,False),(target,True)]:
        c=compiled();c['budget']={'value':30,'unit':'credits','quote':'30 credits'}
        origin='a spending limit of 30 credits'
        w=h.World([h.product('a','Widget A',30)],QUERY.replace('within 100 credits',origin),
            shopper=lambda q,w:'Yes.' if q.startswith('May I buy') else 'At most 30 credits.')
        def retry(index,payload,proxy):
            if proxy.purpose(payload)!='compile':return NotImplemented
            data=json.loads(payload['messages'][-1]['content']);repair=data.get('repair',{})
            if not (repair.get('monetary_diagnostic') or repair.get('spending_diagnostic')):return NotImplemented
            fixed=copy.deepcopy(c);fixed['money_uncertainty']={'quote':origin}
            return {'model':payload['model'],'choices':[{'finish_reason':'stop','message':{'content':json.dumps(fixed)}}],'usage':{'cost':0.001}}
        execute(path,w,c,reject=retry)
        assert bool(w.purchases) is expected
