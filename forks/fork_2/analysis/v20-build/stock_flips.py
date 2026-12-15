"""Why a held line is 'sold out' in the end-path replay: the boolean field of its record that turned from True to
False while the run's observations were replayed (the agent's `absorb` marks a listing unavailable on such a flip
when the world's stock key is not known). Offline; built on finish_replay.py's rebuild.

Usage (in a replay work directory):  python3 -I -B stock_flips.py RACE ARM=PATH TASK:AGENT:RUN:LINE [...]
"""
import os
import pickle
import sys

sys.dont_write_bytecode = True
V17 = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'v17-build')
sys.path.insert(0, V17)
sys.path.insert(0, os.path.join(V17, '..', 'e2-judge', 'replay'))
import decline_replay as D  # noqa: E402
import engine51 as E  # noqa: E402
import finish_replay as F  # noqa: E402

race = int(sys.argv[1])
arm, path = sys.argv[2].split('=', 1)
E.PATHS[arm] = path
G = F.G
G['ver'], G['task_items'] = arm, False
G['ne'] = pickle.load(open(f'needs{race}.pkl', 'rb'))
_, G['parsed'], _ = pickle.load(open(f'parsed{race}.pkl', 'rb'))
eps = pickle.load(open(f'eps{race}.pkl', 'rb'))
E.learn_roles([e['body'] for e in eps if e['body']])
D._init()
cls = G['V'].m.Loom
orig = cls.absorb
watch = set()
seen = []


def absorb(self, observation):
    before = {i: {k: v for k, v in (self.rows.get(i) or {}).items() if isinstance(v, bool)} for i in watch}
    orig(self, observation)
    for i in watch:
        after = {k: v for k, v in (self.rows.get(i) or {}).items() if isinstance(v, bool)}
        flips = {k: 'True -> False' for k, v in after.items() if before[i].get(k) is True and v is False}
        if flips:
            seen.append((i, flips, self.stock_key))


cls.absorb = absorb
for spec in sys.argv[3:]:
    task, agent, run, line = spec.split(':')
    watch.clear(); watch.add(line); seen.clear()
    e = next(e for e in eps if e['body'] and e['body']['task_id'] == task and e['agent'] == agent and str(e['run']) == run)
    b = e['body']
    calls = E.calls_of(b)
    k = E.final_buy(calls)
    if k is None:
        ks = [i for i, c in enumerate(calls) if c['role'] == 'refuse']
        k = ks[0] if ks else len(calls) - 1
    keys, ep0 = E.keys_for(G['V'], calls, k)
    print(f"race {race} {task} {agent} {run}: the run ended {b['termination_code']} (passed {b['passed']}); replayed to call {k}; "
          f"{line} unavailable to the agent: {line in ep0.unavailable}; flips: {seen}")
