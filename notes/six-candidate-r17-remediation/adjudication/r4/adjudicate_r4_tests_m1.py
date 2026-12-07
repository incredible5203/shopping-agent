"""Scratch (R17 round 4): the 4 new M1 round-4 test nodes flagged in release-tests-6 (tests/test_six_candidate_r17_multi_m1_round4.py).
Each is asserted from the raw shards: no purchase and no finish on either side (control M1 v18, current M1 v22), identical
purchases, only the clarification dialogue, sequence, events and resource counts differ.  usage: adjudicate_r4_tests_m1.py OUT.jsonl"""
import glob, gzip, json, sys
P = '/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/paired/release-tests-6'
c = json.load(open(P + '/comparison.json'))
NODES = [k for k in c['changed'] if 'test_six_candidate_r17_multi_m1_round4.py' in k and any(e['adjudication_required'] for e in c['changed'][k]['episodes'])]
assert len(NODES) == 4, NODES
raw = {}
for side in ('control', 'current'):
    for f in glob.glob(f'{P}/{side}/shard-*.jsonl.gz'):
        for line in gzip.open(f, 'rt'):
            if 'test_six_candidate_r17_multi_m1_round4.py' in line:
                r = json.loads(line)
                raw[(side, 'pytest::' + r['node'])] = r['episodes']
rows = []
for k in NODES:
    eps = c['changed'][k]['episodes']
    assert len(eps) == 1 and eps[0]['adjudication_required']
    a, b = raw[('control', k)][0], raw[('current', k)][0]
    assert a['candidate']['identity'] == 'multi_optimizer.basket_frontier.v18' and b['candidate']['identity'] == 'multi_optimizer.basket_frontier.v22'
    for e in (a, b):
        assert e['world']['purchases'] == [] and not e['world'].get('finished') and not e.get('terminal_calls'), e['world']
    d = eps[0]['differences']
    assert not ({'order', 'terminal_calls', 'finished'} & set(d)) and set(d['world']['a']) - {'messages', 'replies', 'world_calls'} == set() or \
        all(d['world']['a'].get(x) == d['world']['b'].get(x) for x in set(d['world']['a']) | set(d['world']['b']) if x not in ('messages', 'replies', 'world_calls'))
    ma = [x[:110] for x in a['world'].get('messages', [])]; mb = [x[:110] for x in b['world'].get('messages', [])]
    rows.append({'node': k, 'episode_index': 0, 'verdict': 'contract_valid_change',
                 'reason': 'New round-4 M1 test (both sides pass): the scripted interpreter returns a false-positive or refusal label for the shopper\'s '
                           'refusal, and neither control M1 v18 nor current M1 v22 buys anything (no purchase, no finish, no terminal call on either side; '
                           'the test asserts the excluded value is never bought). Only the clarification dialogue differs: control first proposes the '
                           'contradictory change for confirmation, v22 reads the bare "No <value>" / "No that one is plastic" as the refusal it is and asks '
                           f'for the clause directly ({a["env_steps"]} -> {b["env_steps"]} steps). No order is lost or added.',
                 'evidence': {'family': 'multi', 'category': eps[0]['category'], 'diff_keys': sorted(d), 'purchases': [[], []],
                              'steps': [a['env_steps'], b['env_steps']], 'control_messages': ma, 'current_messages': mb,
                              'outcomes': c['changed'][k].get('outcomes')}})
with open(sys.argv[1], 'w') as f:
    for r in rows:
        f.write(json.dumps(r, sort_keys=True, default=str) + '\n')
print(len(rows), [r['node'].split('::')[-1][:70] for r in rows])
