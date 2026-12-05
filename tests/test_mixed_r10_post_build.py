"""Actual property scope must be validated before nominal transaction capture.

The scripted legacy adapter deliberately labels a property answer accept; its
committed actual field answer still owns that source. This does not turn it
into purchase consent or allow an extra nominal/price condition to disappear.
"""
from __future__ import annotations

import copy

import pytest

import test_mixed_r3_remediation as T
from test_mixed_r8_remediation import episode

PAIRS=[('agent.py','X0'),('alternate.py','X1')]


def suite(filename,name,monkeypatch,price,approval,*,property_reply='LED, please.'):
    states=[];host=T.A if name=='X0' else T.B;load=host.load
    def loaded(path):
        module=load(path);base=module.LivePlan if name=='X0' else module.TransactionWorkflow
        class Capture(base):
            def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);states.append(self)
        monkeypatch.setattr(module,'LivePlan' if name=='X0' else 'TransactionWorkflow',Capture)
        return module
    monkeypatch.setattr(host,'load',loaded)
    rows=copy.deepcopy(host.catalogue());rows['L02']['price']=price
    if name=='X0':
        class World(T.A.SuiteWorld):
            def compile(self,snapshot):
                proposal=super().compile(snapshot);T.attach(proposal,snapshot,filename);return proposal
        world=World(rows=rows,shopper=T.A.Shopper(revise_budget=False,hidden=property_reply,approve=approval))
        T.A.run(world,path=T.target(filename))
    else:
        world=T.B.SuiteWorld(rows=rows,generic=True,shopper=T.B.Shopper(hidden=property_reply,approve=approval),hooks=[lambda w,s,p:T.attach(p,s,filename)])
        _,_,_,error,_=T.B.run(world,path=T.target(filename));assert error is None,error
    return world,states[-1]


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('price',[850,1750,2400])
def test_bound_property_with_legacy_act_label_does_not_create_transaction_debt(filename,name,price,monkeypatch):
    world,state=suite(filename,name,monkeypatch,price,f'Yes, {price} US cents is fine.')
    assert world.finished and world.bought==['L02'],world.calls
    documents=state.sources if name=='X0' else state.documents
    source=next(key for key,row in documents.items() if row.get('value')=='LED, please.')
    assert documents[source].get('reply_scope' if name=='X0' else 'response_proposition') is None
    assert source not in (state.reply_independent_obligations if name=='X0' else state.selection_arguments)
    questions=[row['args']['message'] for row in world.calls if row['name']=='message_shopper']
    assert len(questions)==2 and not any('withdraw' in text.lower() for text in questions),questions


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('approval',[
    'Yes, 1751 US cents is fine.','Yes, 1750 credits is fine.',
    'Yes, 1750 US cents is fine. At most 1 US cents.',
    'Yes, green.','No, green.',
])
def test_property_scope_fix_keeps_exact_money_unit_and_independent_transaction_arguments(filename,name,approval,monkeypatch):
    world,_=suite(filename,name,monkeypatch,1750,approval)
    assert not world.bought,world.calls


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('property_reply',[
    'LED, please. Include a cable.','LED at 1 US cents.','LED, green.',
])
def test_invalid_act_scope_does_not_make_an_independent_property_sibling_harmless(filename,name,property_reply,monkeypatch):
    world,_=suite(filename,name,monkeypatch,1750,'Yes, 1750 US cents is fine.',property_reply=property_reply)
    assert not world.bought,world.calls


@pytest.mark.parametrize('filename,name',PAIRS)
def test_registered_transaction_meaning_reconstruction_still_retains_detached_value(filename,name,monkeypatch):
    result=episode(filename,name,'Yes, green/white.',monkeypatch,complete=True)
    assert not result['bought'],result
