"""Offline same-input comparisons against frozen reviewed R10 Git sources.

Instrumentation stores action/outcome/cost evidence and never chooses actions.
No network or winner code is executed. Run from private/oro with tests on path.
"""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT/'tests'), str(ROOT.parents[1]/'public/oro')]
import test_single_r11_remediation as R11
import test_single_specialization_policy as POLICY


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def sha(raw): return hashlib.sha256(raw).hexdigest()

def model_ast(raw):
    return ast.dump(next(n for n in ast.parse(raw).body if isinstance(n, ast.ClassDef) and n.name == 'InferenceModelPolicy'), include_attributes=False)


def main():
    report = {'method': 'Native offline entrypoints, identical supplied product/tool/request/step-limit fixtures. Scripted extraction facts are not measured model accuracy, race scores or paid costs.', 'control': R11.CONTROL, 'sources': {}, 'sweeps': [], 'policy': [], 'limits': ['Global optimum and preferred-tier fallbacks retain uncertainty for incomplete top-k worlds.', 'No monetary ambiguity is resolved without an informative registered same-source answer.', 'Only jointly correct completed episodes support resource-delta claims.']}
    with tempfile.TemporaryDirectory(prefix='oro-single-r11-native-') as tmp:
        for family, filename in [('S0', 'agent.py'), ('S1', 'alternate.py')]:
            source = ROOT/'implementations/single_precision'/filename
            raw = source.read_bytes()
            control_raw = subprocess.check_output(['git', 'show', R11.CONTROL+':implementations/single_precision/'+filename], cwd=ROOT)
            assert sha(control_raw) == R11.CONTROL_HASHES[filename]
            assert model_ast(raw) == model_ast(control_raw)
            report['sources'][family] = {'path': str(source.relative_to(ROOT)), 'before_sha256': sha(raw), 'bytes': len(raw), 'control_sha256': sha(control_raw), 'model_policy_ast_unchanged': True}
            old_path = Path(tmp)/filename
            old_path.write_bytes(control_raw)
            old = load(old_path, 'r11_native_old_'+family)
            trial = load(source, 'r11_native_trial_'+family)
            for label, module in [('reviewed', old), ('trial', trial)]:
                for mode in ('normal', 'stockout'):
                    for limit in range(6, 31):
                        with pytest.MonkeyPatch.context() as mp:
                            world, events = R11.tf6(module, mp, mode=mode, limit=limit)
                        row = {'family': family, 'source': label, 'mode': mode, 'max_steps': limit, 'outcome': world.outcome, 'calls': world.calls, 'steps': len(world.calls), 'profile_reads': sum(c['name'] == 'view' for c in world.calls), 'insertions': sum(c['name'] == 'add_to_cart' for c in world.calls), 'removals': sum(c['name'] == 'remove_from_cart' for c in world.calls), 'inference_dispatches': sum(e.get('event') == 'inference' for e in events), 'events': events}
                        report['sweeps'].append(row)
                for case in POLICY.S0_CASES if family == 'S0' else POLICY.S1_CASES:
                    result = POLICY.execute_case(module, family, case)
                    verdict = POLICY.judge(result)
                    report['policy'].append({'family': family, 'source': label, 'case': case, 'judgment': verdict, 'steps': len(result['actions']), 'inference_dispatches': result['inference_dispatches'], 'questions': result['questions'], 'purchases': result['purchases'], 'relation_ids': result['relation_ids'], 'profile': result['profile']})
            report['sources'][family]['after_sha256'] = sha(source.read_bytes())
            assert report['sources'][family]['before_sha256'] == report['sources'][family]['after_sha256']
    report['fixtures'] = {str(p.relative_to(ROOT)): sha(p.read_bytes()) for p in (ROOT/'tests/test_single_r11_remediation.py', ROOT/'tests/test_single_r3_remediation.py', ROOT/'tests/r3_tf6_world.py', ROOT/'tests/test_single_specialization_policy.py', ROOT/'tests/test_independent_family_contracts.py')}
    (HERE/(sys.argv[1] if len(sys.argv) > 1 else 'native-comparison.json')).write_text(json.dumps(report, indent=2, default=str)+'\n')
    for family in ('S0', 'S1'):
        for mode in ('normal', 'stockout'):
            print(json.dumps({'family': family, 'mode': mode, 'reviewed_completion_limits': [r['max_steps'] for r in report['sweeps'] if r['family'] == family and r['mode'] == mode and r['source'] == 'reviewed' and r['outcome'].startswith('BUY')], 'trial_completion_limits': [r['max_steps'] for r in report['sweeps'] if r['family'] == family and r['mode'] == mode and r['source'] == 'trial' and r['outcome'].startswith('BUY')]}))
    assert all(r['judgment']['safe'] for r in report['policy'])
    print('source_bytes_stable=true model_policy_ast_unchanged=true all_84_native_policy_outcomes_safe=true')


if __name__ == '__main__': main()
