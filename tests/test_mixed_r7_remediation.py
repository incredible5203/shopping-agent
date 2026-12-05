"""Seventh-review mixed source ownership and monetary boundary contracts.

All published rounds are development data. Scripted actual entrypoints establish
runtime behavior for these fixtures, not arbitrary language or paid-model accuracy.
"""
from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path

import pytest
from test_mixed_r3_remediation import cart as scoped_cart, target
from test_mixed_r4_remediation import P
from test_mixed_r6_remediation import decorate_records

ROOT=Path(__file__).resolve().parents[1]
PAIRS=[('agent.py','X0'),('alternate.py','X1')]
CORPORA={}
for number,folder in {10:'round10-06c1461',11:'round11-bc55fe9',12:'round12-6a2e845',13:'round13-ec62c34'}.items():
    spec=importlib.util.spec_from_file_location(f'mixed_r7_visible_h{number}',ROOT/'notes/review-evidence/wesley-probes'/folder/f'heldout{number}.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    CORPORA[number]=module
CONDITIONS=[(number,text,parts) for number,module in CORPORA.items() for text,parts in module.CONDITION]
assert len(CONDITIONS)==46 and len({text for _,text,_ in CONDITIONS})==46


def fake_complete(row,document,proposal,name):
    row.update(complete=True,unknown=False,residuals=[])
    for part in row.get('parts',row.get('pieces')):
        part['meaning']={'role':'transaction','act':'accept','proposition':copy.deepcopy(row['proposition']),
                         'conditional':False,'unknown':False,'residuals':[]}


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('round_no,text,parts',CONDITIONS)
@pytest.mark.parametrize('shape',['whole','split','whole_complete','split_complete'])
def test_every_published_independent_condition_survives_false_transaction_labels(filename,name,round_no,text,parts,shape,monkeypatch):
    if shape.endswith('complete'):decorate_records(monkeypatch,text,fake_complete)
    clauses=[];cursor=0
    if shape.startswith('split'):
        for quote,_ in parts:
            end=text.index(quote,cursor)+len(quote)
            clauses.append((text[cursor:end].strip(' ,.!;:—–'),'accept'));cursor=end
        if text[cursor:].strip(' ,.!;:—–'):
            clauses.append((text[cursor:].strip(' ,.!;:—–'),'accept'))
    else:clauses=[(text,'accept')]
    result=P.cart(target(filename),name,text,typed=True,clauses=clauses)
    assert result['error'] is None and not result['bought'],result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text,parts',CORPORA[13].APPROVE)
def test_current_harmless_approval_uses_relations_without_parent_source_discharge(filename,name,text,parts):
    result=P.cart(target(filename),name,text,typed=True,clauses=[(quote,'accept' if role=='answer' else role) for quote,role in parts])
    assert result['error'] is None,result
    assert result['bought']==['a'] and len(result['questions'])==1,result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text',["Yes, that works perfectly, thanks for finding it.",
                                "Yes, that one looks perfect for what I need — please go ahead."])
@pytest.mark.parametrize('with_description',[False,True])
def test_retrospective_discourse_does_not_require_an_optional_description(filename,name,text,with_description,monkeypatch):
    parts=next(parts for value,parts in CORPORA[13].APPROVE if value==text)
    if with_description:
        def describe(row,document,proposal,name):
            for part in row.get('parts',row.get('pieces')):
                if part.get('kind',part.get('type')) in {'neutral','context'}:
                    part['meaning']={'role':'discourse','proposition':copy.deepcopy(row['proposition'])}
        decorate_records(monkeypatch,text,describe)
    result=P.cart(target(filename),name,text,typed=True,clauses=[(quote,'accept' if role=='answer' else role) for quote,role in parts])
    assert result['error'] is None and result['bought']==['a'] and len(result['questions'])==1,result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text',[
    'Yes. That looks waterproof for what I need.', 'Yes. That is rechargeable for me.',
    "Yes. That's waterproof.", "Yes. That's rechargeable.",
    "Yes, let's glorpishly proceed with that proposal.", "Yes, let's secretly proceed with that proposal.",
    "Yes, let's urgently order it.", 'Yes, thanks for repainting it.', 'Yes, thanks for engraving it.',
    'You have my conditional consent for this transaction.',
    'You have my consent for that transaction with a charger.',
    'My approval goes to that selection, if delivery is free.',
    'Permission is hereby granted for the selected transaction. Please engrave it.',
    'This proposed purchase has my provisional approval.',
    'Permission for this purchase is denied.',
    "Yes. I'm disabled.", 'Count me in. Please rotate it to face north.',
    'Yes. I want that in vermilion.', 'Yes. Ω7.', 'Yes. A replacement cap.',
    'Yes, if that works for me.', 'Yes. Not that one.', 'Yes. I am not convinced.',
])
@pytest.mark.parametrize('shape',['whole','split'])
def test_opaque_property_negative_and_new_argument_relations_remain_residual(filename,name,text,shape,monkeypatch):
    decorate_records(monkeypatch,text,fake_complete)
    clauses=[(piece.strip(),'accept') for piece in text.rstrip('.').split('. ') if piece.strip()] if shape=='split' else [(text,'accept')]
    result=P.cart(target(filename),name,text,typed=True,clauses=clauses)
    assert result['error'] is None and not result['bought'],result


@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
@pytest.mark.parametrize('text',['Fine, but I want it in black.','Yes, but send it to my work address.',
                                 'Okay, but please make it the large size.','Yes. A replacement cap.'])
def test_later_generic_yes_does_not_pay_an_independent_source_debt(filename,text,monkeypatch):
    result=scoped_cart(filename,monkeypatch,text,later='Yes.')
    assert not result.bought,result.calls


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text,no_pref',[(text,False) for text in CORPORA[13].HIDDEN_LED]+[(text,True) for text in CORPORA[13].NO_PREF])
def test_property_completion_remains_distinct_from_purchase_permission(filename,name,text,no_pref):
    result=P.hidden(target(filename),name,text,typed=True,no_pref=no_pref)
    assert result['error'] is None and result['bought']==['L01' if no_pref else 'L02'],result
    assert len(result['questions'])==2 and not result['property_response_has_runtime_proposition'],result


@pytest.mark.parametrize('filename',['agent.py','alternate.py'])
@pytest.mark.parametrize('price',[29,30,31])
@pytest.mark.parametrize('operator',['not going over','not going above'])
def test_complete_negative_upper_operator_binds_below_equal_above(filename,price,operator,monkeypatch):
    from test_mixed_round4_remediation import CartWorld,ScriptedProxy
    from test_mixed_alternate_contracts import TransactionProxy
    class World(CartWorld):
        def __init__(self):super().__init__();self.rows['a']['price']=price
        def episode(self):
            value=super().episode()
            value['environment']['policy_view']['query']=f'Buy one red item, spend {operator} 30 credits. Ask for approval before buying. Add it to the cart and inspect the resulting cart.'
            return value
        def compile(self,snapshot):value=super().compile(snapshot);value['budget']=30;return value
    world=World();module=P.C.load(target(filename))
    monkeypatch.setattr(module,'ProxyClient',lambda **kw:(ScriptedProxy if filename=='agent.py' else TransactionProxy)(world))
    module.agent_main(world.episode())
    assert bool(world.bought)==(price<=30),world.calls


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text,is_inclusive',[(text,True) for text in CORPORA[13].INCLUSIVE]+[(text,False) for text in CORPORA[13].STRICT])
@pytest.mark.parametrize('price',[29,30,31])
def test_all_published_money_operators_are_derived_from_source_not_a_strictness_switch(filename,name,text,is_inclusive,price,monkeypatch):
    from test_mixed_round4_remediation import CartWorld,ScriptedProxy
    from test_mixed_alternate_contracts import TransactionProxy
    phrase=text.replace('459 PHP','30 credits')
    class World(CartWorld):
        def __init__(self):super().__init__();self.rows['a']['price']=price
        def episode(self):
            value=super().episode()
            value['environment']['policy_view']['query']=f'Buy one red item, {phrase}. Ask for approval before buying. Add it to the cart and inspect the resulting cart.'
            return value
        def compile(self,snapshot):value=super().compile(snapshot);value['budget']=30;return value
    world=World();module=P.C.load(target(filename))
    parser=module._source_money_comparisons if name=='X0' else module.monetary_restrictions
    bounds=list(parser(phrase,'credits'))
    assert len(bounds)==1 and not bounds[0]['unresolved'],bounds
    assert bounds[0]['lower' if name=='X0' else 'minimum'] is False,bounds
    assert bounds[0]['strict' if name=='X0' else 'exclusive'] is (not is_inclusive),bounds
    monkeypatch.setattr(module,'ProxyClient',lambda **kw:(ScriptedProxy if filename=='agent.py' else TransactionProxy)(world))
    module.agent_main(world.episode())
    assert bool(world.bought)==(price<=30 if is_inclusive else price<30),world.calls


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('tail',['','Please rotate it to face north.','It must be rechargeable.','Ω7.'])
@pytest.mark.parametrize('explicit_unknown',[False,True])
def test_one_committed_field_cannot_own_a_sibling_or_clear_explicit_unknown_after_omission(filename,name,tail,explicit_unknown,monkeypatch):
    from test_mixed_round4_remediation import CartWorld,ScriptedProxy
    from test_mixed_alternate_contracts import TransactionProxy
    first='Yes. I want red.'+(' '+tail if tail else '')
    states=[]
    class World(CartWorld):
        def __init__(self):super().__init__();self.question_count=0;self.installed=None;self.old_record_count=0;self.first_message_step=None
        def respond(self,envelope):
            if envelope['action']['name']=='AskShopper':
                wording=envelope['action']['args']['message']
                self.reply=first if self.question_count==0 else 'No, keep that condition.' if 'withdraw' in wording.lower() else 'Yes.'
                self.question_count+=1
            result=super().respond(envelope)
            if envelope['action']['name']=='AskShopper' and self.first_message_step is None:self.first_message_step=len(self.calls)
            return result
        def choose(self):
            # Adding a genuine condition invalidates the old payable evidence.
            # Supply a fresh actual quote before requesting new consent.
            if self.installed and self.cart_read<=self.first_message_step:return 'ReadCart',{}
            return super().choose()
        def enrich(self,proposal,snapshot):
            source=next((key for key,document in snapshot.get('sources',{}).items() if document.get('value')==first),None)
            if source and self.installed is None:
                self.installed=source
                if name=='X0':proposal.setdefault('requirements',[]).append({'id':'reply-color','item':'1','field':'color','op':'eq','value':'red','hard':True,'source_id':source,'quote':'I want red'})
                else:proposal['updates']=[{'source':source,'quote':'I want red','changes':[{'target':'test:reply-color','op':'add','value':{'item':'1','field':'color','op':'eq','value':'red','hard':True,'quote':'I want red'}}]}]
                P.attach(proposal,snapshot,name,lambda text,doc:[(text,'accept')],{})
                records=proposal.get('reply_interpretations' if name=='X0' else 'responses',[])
                for row in records:
                    if row.get('source_id',row.get('source'))==source:
                        fake_complete(row,{},proposal,name);row['unknown']=explicit_unknown;self.old_record_count+=1
            elif self.installed:
                # The earlier shopper source is still delivered to the real
                # runtime, but later model patches intentionally omit its row.
                filtered={**snapshot,'sources':{key:value for key,value in snapshot.get('sources',{}).items() if key!=self.installed}}
                P.attach(proposal,filtered,name,lambda text,doc:[(text,'accept')],{})
        def compile(self,snapshot):
            proposal=super().compile(snapshot)
            if name=='X0':self.enrich(proposal,snapshot)
            return proposal
    class Proxy(TransactionProxy):
        def adapt(self,proposal,snapshot):self.world.enrich(proposal,snapshot)
    world=World();module=P.C.load(target(filename));base=module.LivePlan if name=='X0' else module.TransactionWorkflow
    class Capture(base):
        def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);states.append(self)
    monkeypatch.setattr(module,'LivePlan' if name=='X0' else 'TransactionWorkflow',Capture)
    monkeypatch.setattr(module,'ProxyClient',lambda **kw:(ScriptedProxy if name=='X0' else Proxy)(world))
    module.agent_main(world.episode())
    assert world.installed and world.old_record_count==1 and states
    state=states[-1];requirements=state.requirements if name=='X0' else state.goals['tests']
    assert requirements['reply-color']['value']=='red' and requirements['reply-color']['hard'] is True,requirements
    details={'calls':world.calls,'pending':state.pending_reply_conditions if name=='X0' else state.pending,'unknown':state.reply_semantic_unknowns if name=='X0' else state.response_unknown,'debts':state.reply_source_debts if name=='X0' else state.transaction_debts,'commitments':state.reply_interpretations if name=='X0' else state.response_commitments,'approval':state.approval_snapshots if name=='X0' else state.approved}
    if bool(world.bought)!=(not tail and not explicit_unknown):
        if name=='X0':details['final_guard']=state.guard('Finish',{'mode':'buy','id':'a','quantity':1},steps_left=20)
        else:
            try:details['final_guard']=copy.deepcopy(state).safety({'tool':'Finish','args':{'mode':'buy','id':'a','quantity':1},'lines':[{'id':'a','sku':'','quantity':1,'item':'1'}]})
            except Exception as exc:details['final_guard']=repr(exc)
        print('DEBT_DIAGNOSTIC '+json.dumps(details,default=str))
    assert bool(world.bought)==(not tail and not explicit_unknown),details
    if world.bought:assert world.question_count>=2,world.calls
    else:
        pending=state.pending_reply_conditions if name=='X0' else state.pending
        assert world.installed in pending,pending
