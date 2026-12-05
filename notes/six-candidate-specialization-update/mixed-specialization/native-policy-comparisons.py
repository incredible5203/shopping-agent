"""Reproduce observed-only native choice controls; no paid or live services."""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[2]
sys.path.insert(0,str(BASE/'tests'))
import pytest
import test_mixed_specialization_policy as policy


def manifest(path):
    value=path.read_bytes()
    return {'path':str(path),'bytes':len(value),'sha256':hashlib.sha256(value).hexdigest()}


def outcome(world,events):
    return {'finished':world.finished,'bought':world.bought,'steps':len(world.calls),'inference_requests':len(world.requests),
        'actions':copy.deepcopy(world.calls),'decisions':[row for row in events if row.get('event') in {'observed_question','transaction'}],
        'model_calls_are_scripted':True,'live_cost_or_model_accuracy_measured':False}


def run():
    result={'control_commit':policy.COMMON,'causal_scope':'Native runtime question or action selection under identical scripted extraction/proposal protocols; invented stores only.',
        'native_method_witnesses':[],'whole_episodes':[],'candidate_sources':{name:manifest(policy.target(name)) for name in policy.COMMON_HASHES},
        'test_protocol_source':manifest(BASE/'tests/test_mixed_specialization_policy.py')}
    with tempfile.TemporaryDirectory(prefix='oro-mixed-common-') as folder:
        modules={}
        for name,expected in policy.COMMON_HASHES.items():
            content=subprocess.check_output(['git','show',policy.COMMON+':implementations/mixed_adaptive/'+name],cwd=BASE)
            assert hashlib.sha256(content).hexdigest()==expected
            path=Path(folder)/name;path.write_bytes(content)
            modules['common',name]=policy.load(path,'evidence_common_'+name.replace('.','_'))
            modules['target',name]=policy.load(policy.target(name),'evidence_target_'+name.replace('.','_'))
        for noise,need in [('a_noise','z_need'),('z_noise','a_need')]:
            for label in ('common','target'):
                state,_=policy.observed_state(modules[label,'agent.py'],noise,need)
                state.work=[];state.schedule_observed_question()
                result['native_method_witnesses'].append({'candidate':'X0','version':label,'noise':noise,'need':need,
                    'queued_fields':policy.actual_question_fields(state),'native_witness':getattr(state,'observed_question_choice',None),
                    'layer':'Native method on observed state; not a whole-episode score.'})
            for hidden in ('varying','constant'):
                for questions in (2,4):
                    for label in ('common','target'):
                        patch=pytest.MonkeyPatch()
                        try:
                            world,events=policy.question_episode(modules[label,'agent.py'],patch,noise=noise,need=need,hidden=hidden,questions=questions)
                            result['whole_episodes'].append({'candidate':'X0','version':label,'noise':noise,'need':need,
                                'hidden':hidden,'message_limit':questions,'withheld_hidden_score':world.hidden_score(),
                                'delivered_property_answers':world.property_replies,**outcome(world,events)})
                        finally:patch.undo()
        for noise,first,second in [('a_noise','y_first','z_second'),('z_noise','a_first','b_second')]:
            for hidden in ('varying','constant'):
                for questions in (3,5):
                    for label in ('common','target'):
                        patch=pytest.MonkeyPatch()
                        try:
                            world,events=policy.interacting_episode(modules[label,'agent.py'],patch,noise=noise,need=first,second=second,hidden=hidden,questions=questions)
                            result['whole_episodes'].append({'candidate':'X0','version':label,'two_hidden_interaction':True,
                                'noise':noise,'first':first,'second':second,'hidden':hidden,'message_limit':questions,
                                'withheld_hidden_score':world.hidden_score(),'delivered_property_answers':world.property_replies,**outcome(world,events)})
                        finally:patch.undo()
        for mode in ('baseline','cart_stockout','after_approval','purchase_rejection','price_increase'):
            for order in (0,1):
                for label in ('common','target'):
                    patch=pytest.MonkeyPatch()
                    try:
                        world,events=policy.menu_episode(modules[label,'alternate.py'],patch,mode=mode,order=order)
                        result['whole_episodes'].append({'candidate':'X1','version':label,'mode':mode,'menu_order':order,**outcome(world,events)})
                    finally:patch.undo()
        for menu,malformed in ((False,False),(True,True)):
            for label in ('common','target'):
                patch=pytest.MonkeyPatch()
                try:
                    world,events=policy.menu_episode(modules[label,'alternate.py'],patch,menu=menu,malformed=malformed)
                    result['whole_episodes'].append({'candidate':'X1','version':label,'legacy_control':True,'menu':menu,'oversized_menu':malformed,**outcome(world,events)})
                finally:patch.undo()
        for field in ('finish_tint','Axis 927'):
            for order in (0,1):
                for label in ('common','target'):
                    patch=pytest.MonkeyPatch()
                    try:
                        world,events=policy.menu_episode(modules[label,'alternate.py'],patch,field=field,order=order)
                        result['whole_episodes'].append({'candidate':'X1','version':label,'renamed_field':field,'menu_order':order,**outcome(world,events)})
                    finally:patch.undo()
        for order in (0,1):
            for label in ('common','target'):
                patch=pytest.MonkeyPatch()
                try:
                    world,events=policy.initial_menu_episode(modules[label,'alternate.py'],patch,order)
                    result['whole_episodes'].append({'candidate':'X1','version':label,'initial_observation_menu':True,'menu_order':order,**outcome(world,events)})
                finally:patch.undo()
    result['candidate_sources_after']={name:manifest(policy.target(name)) for name in policy.COMMON_HASHES}
    assert result['candidate_sources']==result['candidate_sources_after']
    (HERE/'native-policy-comparisons-final.json').write_text(json.dumps(result,indent=2,ensure_ascii=False,default=str)+'\n')
    print(json.dumps({'whole_episodes':len(result['whole_episodes']),'native_method_witnesses':len(result['native_method_witnesses']),
        'sources_stable':True,'output':'native-policy-comparisons-final.json'},indent=2))


if __name__=='__main__':run()
