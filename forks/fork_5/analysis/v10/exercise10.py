"""Replay each decision using the supplied source bytes and the isolated store transport."""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'v10-plan')]
import build10 as build
import verify10 as plan

SOURCES = ('agent.py', 'dist/agent.py', 'agent_v10.py')
PRIOR = tuple(plan.PRIOR)
CURRENT = ('read', 'stock', 'terms', 'edges')
SUITES = PRIOR + CURRENT + ('additional',)

def load(code):
    agent = plan.d.load(code)
    models = set(json.loads((HERE/'allowlist.json').read_bytes())['models'])
    assert {agent.LIGHT,agent.HEAVY,agent.SPARE} == {
        'anthropic/claude-haiku-5.5','anthropic/claude-sonnet-5.5','openai/gpt-6-luna'} <= models
    assert agent._Limits().spend_hard == 0.048855
    return agent

def expected(suite):
    if suite in CURRENT:
        return plan.data(suite)[plan.FINAL]
    trial = plan.read('comparison.json')['sha256']
    record = json.loads(plan.obs.encode(plan.read(suite+'.json')).replace(trial, build.SHA))
    if suite == 'earlier':
        v7 = dict(plan.read('../v7/additional.json'), sha256=build.SHA)
        v5 = plan.read('../v5/raw.json')
        v5['client']['candidate'] = build.SHA
        record['restored']['extra_records'] = plan.prior.digest(v7)
        record['restored']['preserved']['previous']['public_digest'] = plan.prior.digest(v5)
    return record

def exercise(suite, source):
    code = build.source(source)
    if suite == 'additional':
        import extra10
        return extra10.run(load(code))
    ref = expected(suite)
    if suite in PRIOR:
        with patch.object(plan.history.t, 'trial', lambda _: code):
            result = plan.d.e.normalized(plan.history.run(suite))
    else:
        agent = load(code)
        driver = plan.edge if suite == 'edges' else plan.MODULES[suite]
        result = driver.sweep(agent)
    assert result == ref, (suite, [k for k in set(result)|set(ref) if result.get(k) != ref.get(k)][:8])
    if suite in CURRENT:
        n = len(ref) if suite != 'edges' else sum(map(len,ref.values()))
        return dict(sha256=build.SHA, matched=n, digest=plan.prior.digest(result))
    return result

if __name__ == '__main__':
    assert __debug__
    arguments = argparse.ArgumentParser()
    arguments.add_argument('suite', choices=SUITES)
    arguments.add_argument('--source', choices=SOURCES, default='agent.py')
    args = arguments.parse_args()
    print(plan.obs.encode(exercise(args.suite, args.source)), end='')
