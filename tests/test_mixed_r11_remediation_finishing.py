"""Direct-buy finishing ownership; unchanged frozen matrix contract and tools."""
from __future__ import annotations

import copy
import importlib.util
from pathlib import Path
import sys

import pytest

ROOT=Path(__file__).resolve().parents[1]


def direct_buy_state(monkeypatch):
    path=ROOT/'notes/six-candidate-specialization-update/development_matrix.py'
    spec=importlib.util.spec_from_file_location('r11_finishing_matrix',path)
    matrix=importlib.util.module_from_spec(spec);sys.modules[spec.name]=matrix;spec.loader.exec_module(matrix)
    module,source=matrix.load('X1');original=module.TransactionWorkflow;states=[]
    class Capture(original):
        def safety(self,action):
            if self.step==8 and action.get('tool')=='ReadItem' and action.get('args')=={'id':'p1'} and not states:
                states.append(copy.deepcopy(self))
            return super().safety(action)
    monkeypatch.setattr(module,'TransactionWorkflow',Capture)
    case=next(row for row in matrix.scenarios() if row['case']=='C5-resources-0')
    result=matrix.run(module,source,'X1',case)
    assert states,result
    return module,states[0],result


def test_actual_direct_buy_postapproval_read_uses_its_two_reserved_steps(monkeypatch):
    module,state,result=direct_buy_state(monkeypatch)
    assert state.actual_cart is None and state.goals['requires_cart'] is False
    assert state.limit-state.step==state.reserve()['steps']==2
    assert result['correct_completion'] and result['steps']==10,result
    assert result['questions']==3 and result['reads']==5,result
    assert result['actions'][-2:]==[{'name':'ReadItem','args':{'id':'p1'}},
                                  {'name':'Finish','args':{'mode':'buy','id':'p1','quantity':1}}],result
    assert state.safety({'tool':'ReadItem','args':{'id':'p1'},'optional':False})['effect']=='inspect'


@pytest.mark.parametrize('change',['unapproved','wrong_id','wrong_sku','quantity','epoch','optional'])
def test_direct_buy_finish_reserve_cannot_be_claimed_by_an_unbound_read(monkeypatch,change):
    module,state,_=direct_buy_state(monkeypatch)
    action={'tool':'ReadItem','args':{'id':'p1'},'optional':False}
    if change=='unapproved':state.approved=None
    elif change=='wrong_id':action['args']['id']='p0'
    elif change=='wrong_sku':
        # A schema-valid extra SKU selector is not the selected/approved key.
        state.tools['ReadItem']['parameters']['properties']['sku']={'type':'string'}
        next(row for row in state.interfaces if row['tool']=='ReadItem')['slots']['sku']=['sku']
        action['args']['sku']='a different variant'
    elif change=='quantity':state.documents['s'+str(state.approved['step'])]['action']['lines'][0]['quantity']=2
    elif change=='epoch':state.cart_epoch+=1
    else:action['optional']=True
    with pytest.raises(module.ContractError,match='reserve'):
        state.safety(action)
