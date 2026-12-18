"""Supply the bytes from the requested file to every selected-program run in the plan."""
import argparse
import json
import lzma
from copy import deepcopy
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build13 as build
import exclusion13
from build13 import FINAL, source, read, ex
from core13 import sha, encode, base
import verify13 as plan
from verify13 import (anatomy13, spacing13, study13, checks13, projection13,
                      decision13, regress13, legacy13, residual13)

def run_one(task):
    target, key = task
    code = source(target)
    called = []
    def lookup(arm):
        if arm == FINAL:
            called.append(arm)
            return code
        return build.variant(arm)
    with ExitStack() as context:
        for module in (anatomy13, spacing13, study13, checks13, projection13,
                       decision13, regress13, legacy13, residual13):
            context.enter_context(patch.object(module, 'variant', lookup))
        if key == 'exclusions':
            rows = exclusion13.run(lookup(FINAL))
        elif key == 'crossed':
            _, rows = decision13.crossed(FINAL)
        elif key == 'projection':
            rows = projection13.run(['v12','A','UC','UCA','F',FINAL])
        elif key == 'spacing':
            rows = spacing13.run()
        elif key == 'legacy':
            rows = legacy13.run()
        elif key == 'traces':
            rows = anatomy13.traces()
        elif key == 'residual':
            rows = residual13.run()
        else:
            _, rows = regress13.measure((FINAL,key))
    assert called, key
    print('Replayed', key, flush=True)
    return key,rows

def evidence(reg, cross, special):
    history = reg[FINAL]
    study = history['study']
    plan.validate(reg, cross, read('pilot.json.xz'), read('checks.json.xz'))
    effects, groups = plan.table(reg, cross)
    assert effects == (build.HERE.parent/'v13-plan/effects.csv').read_text()
    assert groups == read('summary.json')['groups']
    assert history['independent'] == reg['v12']['independent']
    assert special['legacy'][FINAL]['additional'] == history['additional']
    assert special['legacy'][FINAL]['legacy']['actions'] == ['put','contact','pay']
    assert len(special['projection']) == 137
    assert len(special['spacing'][FINAL]) == 33
    assert len(special['traces'][FINAL]) == 30
    assert len(special['residual']['older']) == 3
    old = set(read('../v12/behavior.json')['history'])
    assert {k for k in old if not history[k]['matched']} == {'earlier','edges'}
    digests = {k:base.prior.digest(v) for k,v in {**history, **special, 'crossed':cross[FINAL]}.items()}
    assert len(digests) == len(history)+len(special)+1
    excluded = special['exclusions']
    assert excluded['guarded']['sha256'] == build.SHA and excluded['planned']['sha256'] == build.TRIAL
    return dict(sha256=build.SHA, trial=build.TRIAL, reference=build.PREVIOUS, plan=build.PLAN,
                exclusions={k:v['stats'] for k,v in excluded.items()},
                selected=FINAL, pairs=len(effects.splitlines())-1, effects=sha(effects.encode()),
                groups=groups, schedules={k:len(v) for k,v in history.items() if k.startswith('panel/')},
                history={k:history[k] for k in old}, study={k:len(v) for k,v in study.items()},
                independent=len(history['independent']), tail=history['tail'],
                spacing=read('summary.json')['separate_spacing'],
                projection=dict(simplified=sum(r['outcome'][FINAL]['literal']=='simplified'
                                               for r in special['projection'].values()),total=137),
                digests=digests)

def references():
    special = {key:read(key+suffix) for key,suffix in [
        ('traces','.json.xz'), ('spacing','.json.xz'), ('projection','.json'),
        ('legacy','.json'), ('residual','.json')]}
    special['exclusions'] = json.loads(lzma.decompress((HERE/'exclusions.json.xz').read_bytes()))
    return read('regression.json.xz'), read('crossed.json.xz'), special

def rebind(expected, actual):
    # The strict archived drivers assert their original outcomes before returning
    # a digest that includes the bytes of the program under test.
    for key in read('../v12/behavior.json')['history']:
        if expected[key]['matched']:
            assert actual[key]['matched'] and set(actual[key]) == {'matched','digest'}
            expected[key]['digest'] = actual[key]['digest']
    expected['legacy'][FINAL]['additional'] = expected['additional']
    expected['tail']['digests']['previous'] = actual['tail']['digests']['previous']
    original = build.variant(FINAL)
    anchor = original[:original.index(exclusion13.POINT)].count(chr(10))+1
    for case in expected['traces'][FINAL].values():
        for event in case['trace']:
            if event['line'] >= anchor:
                event['line'] += exclusion13.GUARD.count(chr(10))

def replay(target, workers, write=False):
    code = source(target)
    assert code == build.amend(build.variant(FINAL))
    ex.load(code)
    reg, cross, special = references()
    tasks = ['restored','study','crossed','panel','tail','projection','read','legacy','spacing','traces','residual','exclusions']
    tasks.extend(k for k in sorted(reg[FINAL]) if k not in tasks)
    expected = {**reg[FINAL], **special, 'crossed':cross[FINAL]}
    assert len(tasks) == len(set(tasks)) == len(expected) and set(tasks)==set(expected)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        results = dict(pool.map(run_one, [(target,key) for key in tasks]))
    comparison = deepcopy(expected)
    rebind(comparison, results)
    ex.compare('artifact', results, comparison)
    reg[FINAL] = {k:results[k] for k in reg[FINAL]}
    cross[FINAL] = results['crossed']
    actual = evidence(reg, cross, {k:results[k] for k in special})
    assert source(target) == code
    raw = encode(actual)
    path = HERE/'behavior.json'
    if write:
        assert target == 'dist/agent.py'
        path.write_text(raw)
    assert raw == path.read_text()
    print('Reproduced',target,len(tasks),'suites',actual['pairs'],'pairs',build.SHA,flush=True)

if __name__ == '__main__':
    assert __debug__
    arg = argparse.ArgumentParser()
    arg.add_argument('--source', choices=build.SOURCES, default='agent_v13.py')
    arg.add_argument('--workers', type=int, default=4)
    arg.add_argument('--write', action='store_true')
    args = arg.parse_args()
    replay(args.source,args.workers,args.write)
