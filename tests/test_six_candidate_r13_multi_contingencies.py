"""Preimplementation conditional permission and source-scope R13 controls.

TF6-shaped historical adapter is development evidence, not a held-out score.
"""
import importlib.util
from pathlib import Path
import pytest
from test_multi_r11_remediation import target

ROOT=Path(__file__).resolve().parents[1]
PATH=ROOT/'notes/review-evidence/kevin-probes/r13-11fa34d/review-multi/tf6_trigger.py'
spec=importlib.util.spec_from_file_location('r13_multi_conditional_fixture',PATH)
T=importlib.util.module_from_spec(spec);spec.loader.exec_module(T)


def run_native(monkeypatch,target,world,contract):
    slot='M1' if target.name in ('alternate.py','agent_v1.py') else 'M0'
    monkeypatch.setitem(T.tp.AGENTS,slot,str(target))
    result=T.run(slot,world,[contract])
    assert result[7] is None
    assert len(world.calls)<=world.max_steps
    return result

@pytest.mark.parametrize('scenario',['normal','stockout'])
def test_unsupported_shortcut_does_not_erase_contingency_or_poison_verified_preferred_work(monkeypatch,target,scenario):
    world=T.World(scenario,'recorded')
    quote='If that exact color/model disappears'
    contract=T.contract({'kind':'selected_offer_loss','quote':quote,'from_tier':0,'to_tier':1})
    run_native(monkeypatch,target,world,contract)
    assert bool(world.orders)==(scenario=='normal')
    if world.orders:assert world.orders[0]['sku']==world.red_sku

@pytest.mark.parametrize('scenario',['normal','stockout','event_other'])
def test_complete_explicit_selected_target_contingency_has_adjacent_source_authority(monkeypatch,target,scenario):
    clause='If my chosen SKU is no longer available, then take the following option instead.'
    old='If that exact color/model disappears, keep the budget and stock requirement firm; try another color of the same model before changing models.'
    query=T.tp.PublicTF6('normal').query.replace(old,clause+' Keep the budget and stock requirement firm; try another color of the same model before changing models.')
    world=T.World(scenario,'recorded',query)
    contract=T.contract({'kind':'selected_offer_loss','quote':clause,'from_tier':0,'to_tier':1},'I strongly prefer the red BL22B')
    run_native(monkeypatch,target,world,contract)
    assert world.orders
    assert world.orders[0]['sku']!=world.red_sku if scenario=='stockout' else world.orders[0]['sku']==world.red_sku
    assert not world.violations
