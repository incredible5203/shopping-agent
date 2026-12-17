"""Offline v2 crash census and isolated replay of each matching empty trolley read.

Run with python3 -IB repro.py /path/to/paid. No model completion is replayed.
A fresh agent takes just one recorded read at its original step and tool mapping.
The matched shop observation is sufficient to trigger the error. This does not
reconstruct earlier reasoning or show that the error changed a final decision.
"""
from collections import Counter
import inspect
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[2]
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1] / 'v1-build'),
                str(FORK.parents[1] / 'tests'), str(FORK.parent / 'fork_1')]
import run as spec
from offline import check, load
import r20_replica_world as replica
from replica_basket import ReplicaBasket

ERROR = "TypeError: unsupported operand type(s) for -: 'NoneType' and 'float'"
READ = {'name': 'trolley_contents', 'args': {}}
EMPTY = {'grand_total_cost': 0, 'lines_lines': []}


class SingleRead:
    """Reject any other action, any additional request and all inference calls."""
    def __init__(self, expected, observation):
        self.expected, self.observation, self.used = expected, observation, False

    def respond(self, path, body):
        if self.used or path != '/environment/call' or body != self.expected:
            raise SystemExit('Aborting at unexpected request')
        self.used = True
        return SimpleNamespace(error=None, data=dict(step=body['step'], observation=self.observation, finished=False))


def reproduce(agent, world, brief, step):
    i = step - 1
    action = world['calls'][i]
    assert action == world['canonical_calls'][i] == READ and not world['contract_style']
    assert brief['roles']['cart_view'] == action['name'] and world['canonical_observations'][i] == EMPTY
    tasks = world['task'].split('+')
    local = ReplicaBasket(tasks, variants=world['variants']) if len(tasks) > 1 else (
        replica.ReplicaWorld(world['task'], variants=world['variants']))
    assert local.max_steps == world['max_steps']
    problem = local.episode()
    expected = dict(problem['environment']['binding'], step=step, action=action)
    check.OfflineProxy.case = transport = SingleRead(expected, world['canonical_observations'][i])
    q = agent.Heron(problem)
    q.brief, q.roles, q.env.step = brief, brief['roles'], i
    try:
        q.act(action['name'], action['args'])
    except TypeError as exc:
        assert transport.used and q.step == step and 'TypeError: ' + str(exc) == ERROR
        tb, frames = exc.__traceback__, []
        while tb:
            if tb.tb_frame.f_globals is vars(agent):
                frames.append([tb.tb_frame.f_code.co_name, tb.tb_lineno])
            tb = tb.tb_next
        assert frames[-1] == ['basket_effect', 10416]
        assert q.cart_lines == {} and q.unclear is False and q.cart_total() is None
        assert isinstance(q.payable, float) and q.payable == 0.0
        return frames
    raise AssertionError('The recorded view did not reproduce the fault')


def census(base):
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    manifest = spec.read(base / 'manifest.json')
    assert manifest['paid'] and manifest['seed'] == 0 and manifest['hashes']['v2'] == spec.PINS['v2']
    os.environ['REPLICA_SHOPPER_SEED'] = '0'
    assert spec.digest(FORK / 'agent_v2.py') == spec.PINS['v2']
    agent = load(FORK / 'agent_v2.py')
    v1 = (FORK / 'agent_v1.py').read_text()
    same = [method.__name__ for method in (agent.Heron.cart_total, agent.Heron.basket_effect)
            if inspect.getsource(method) in v1]
    counts, matches, frames, context = {}, [], None, []
    for folder in sorted(base.glob('*-v2-s0')):
        plan = spec.read(folder / 'plan.json')
        assert plan['artifacts']['X0'][1] == agent.source_digest and not plan['dry']
        logs = sorted((folder / 'events').glob('*.json'))
        expected = {f'{slot}-{task}.json' for slot, task in plan['jobs']}
        assert {log.name for log in logs} == expected, 'Run the census once all episodes are recorded'
        counts[folder.name] = dict(recorded=len(logs), planned=len(expected), crashes=0, empty_reads=0)
        for log in logs:
            events = spec.read(log)
            world = spec.read(folder / 'worlds' / log.name)
            assert log.stem == 'X0-' + world['task']
            crashes = [e for e in events if e['kind'] == 'crash']
            counts[folder.name]['crashes'] += len(crashes)
            pending = Counter(e['at'] for e in crashes if e['error'] == ERROR)
            steps = {s[0]: s for e in events if e['kind'] == 'calls' for s in e['steps'] if s[3] == READ['name']}
            calls = zip(world['canonical_calls'], world['canonical_observations'], strict=True)
            for step, (call, obs) in enumerate(calls, 1):
                if call != READ or obs != EMPTY:
                    continue
                counts[folder.name]['empty_reads'] += 1
                if step not in steps or not pending[steps[step][1]]:
                    continue
                at = steps[step][1]
                pending[at] -= 1
                brief = next(e['brief'] for e in events if e['kind'] == 'brief')
                stack = reproduce(agent, world, brief, step)
                assert frames is None or frames == stack
                frames = stack
                matches.append(dict(cell=folder.name, task=world['task'], step=step, at=at))
                if at == min(e['at'] for e in crashes):
                    before = events[:events.index(crashes[0])]
                    reasons = Counter(e['reason'] for e in before if e['kind'] == 'blocked')
                    assert set(reasons) <= {'choice pending', 'choice incomplete or cancelled'}
                    names = Counter(c['name'] for c in world['canonical_calls'])
                    context.append(dict(cell=folder.name, task=world['task'], blocks_before_first_crash=reasons,
                                        forced_refuse_after_last_crash=events[events.index(crashes[-1])+1]['kind'] == 'forced_refuse',
                                        cart_writes=names['put_quantity'], checkouts=names['submit_purchase'],
                                        declines=names['decline']))
    assert frames and len(counts) == len(manifest['cells'])
    return dict(sha256=agent.source_digest, counts=counts, matched_reads=matches,
                unmatched_crashes=sum(c['crashes'] for c in counts.values()) - len(matches),
                affected_episodes=len({(m['cell'], m['task']) for m in matches}), recorded_context=context,
                isolated_v2_stack=frames, exception=ERROR, receipt=EMPTY,
                reproduced_state=dict(cart_lines={}, unclear=False, cart_total=None, payable=0.0),
                identical_functions_in_v1=same,
                scope='One recorded shop read per match. No inference or earlier turns replayed. '
                      'The impact on the final decisions is unknown.')


if __name__ == '__main__':
    print(json.dumps(census(Path(sys.argv[1])), indent=2))
