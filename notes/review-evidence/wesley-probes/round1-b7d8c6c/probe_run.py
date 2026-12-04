"""run_episode probes of the fixed bundles with a scripted proxy (offline)."""
import copy
import json
import sys

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from harness import *  # noqa

out = {}

# R1: first plan fails validation (money_unit null, common LLM output) -> episode result.
m = load('single_precision')
proxy = ScriptedProxy(lambda n, c: plan(money_unit=None), lambda n, call: {"observation": record(), "finished": False})
install(m, proxy)
dialogue = m.run_episode(episode(), 'single_precision')
out['R1_dialogue_len'] = len(dialogue)
out['R1_planner_calls'] = len(proxy.planners)
out['R1_feedback_seen_by_repair'] = proxy.planners[-1]['guard_feedback'] if proxy.planners else None

# R1b: in-loop failure: valid first plan, then every refresh returns the same invalid patch.
m = load('single_precision')
def planner_r1b(n, c):
    return plan(work=[{"kind": "verify", "tool_name": "ReadItem", "args": {"id": "a"}}]) if n == 1 else plan(budget="100")
proxy = ScriptedProxy(planner_r1b, lambda n, call: {"observation": record(), "finished": False})
install(m, proxy)
dialogue = m.run_episode(episode(max_steps=10), 'single_precision')
out['R1b_steps_taken'] = len(dialogue)
out['R1b_planner_calls'] = len(proxy.planners)
out['R1b_last_feedback'] = proxy.planners[-1]['guard_feedback'][-2:]

# R5: planner calls per environment step when each plan offers a queue of optional alternatives.
for family in ('single_precision', 'multi_optimizer', 'mixed_adaptive'):
    m = load(family)
    def planner(n, c):
        ids = [f"p{i}" for i in range(n, n + 4)]
        return plan(requirements_complete=False, procedures=[], procedure_actions=[],
                    work=[{"kind": "verify", "tool_name": "ReadItem", "args": {"id": i}, "benefit": 1} for i in ids])
    def env(n, call):
        pid = call["action"]["args"].get("id", "x")
        return {"observation": record(id=pid), "finished": False}
    proxy = ScriptedProxy(planner, env)
    install(m, proxy)
    d = m.run_episode(episode(max_steps=12), family)
    out[f'R5_{family}_steps'] = len(d)
    out[f'R5_{family}_planner_calls'] = len(proxy.planners)

# R5b: wall-clock effect: same scenario, each planner call takes 12 s of model time.
for family in ('single_precision', 'mixed_adaptive'):
    m = load(family)
    clock = Clock()
    def planner(n, c):
        return plan(requirements_complete=False, procedures=[], procedure_actions=[],
                    work=[{"kind": "verify", "tool_name": "ReadItem", "args": {"id": f"q{n}{i}"}, "benefit": 1} for i in range(4)])
    proxy = ScriptedProxy(planner, lambda n, call: {"observation": record(id=call["action"]["args"]["id"]), "finished": False},
                          planner_seconds=12.0, clock=clock)
    install(m, proxy, clock)
    d = m.run_episode(episode(max_steps=30), family)
    out[f'R5b_{family}_steps_within_270s_at_12s_per_plan'] = len(d)
    out[f'R5b_{family}_planner_calls'] = len(proxy.planners)

# R6: planner/env timeouts by phase (finish phase begins at max_steps - reserve).
m = load('single_precision')
proxy = ScriptedProxy(lambda n, c: plan(procedures=[], procedure_actions=[], work=[{"kind": "verify", "tool_name": "ReadItem", "args": {"id": "a"}}]),
                      lambda n, call: {"observation": record(), "finished": n >= 12})
install(m, proxy)
m.run_episode(episode(max_steps=12), 'single_precision')
seen = []
for path, t in proxy.timeouts:
    key = (path.split('/')[1], round(t, 1))
    if key not in seen:
        seen.append(key)
out['R6_distinct_timeouts(path,seconds)'] = seen

# R8: environment call returns None (client timeout / non-200) on a read-only search.
m = load('single_precision')
proxy = ScriptedProxy(lambda n, c: plan(procedures=[], procedure_actions=[], work=[{"kind": "retrieve", "tool_name": "FindItems", "args": {"query": "red"}}]),
                      lambda n, call: None)
install(m, proxy)
try:
    m.run_episode(episode(), 'single_precision')
    out['R8_env_none'] = 'returned'
except Exception as e:
    out['R8_env_none'] = type(e).__name__ + ': ' + str(e)
out['R8_env_calls_sent'] = len(proxy.environment_calls)

# R9: one actor inference failure (both attempts) ends the episode.
m = load('single_precision')
class FailingActor(ScriptedProxy):
    def post(self, path, *, json_data):
        if path != "/environment/call" and not json_data.get("response_format"):
            self.actors.append(1)
            return None
        return super().post(path, json_data=json_data)
proxy = FailingActor(lambda n, c: plan(procedures=[], procedure_actions=[], work=[]), lambda n, call: {"observation": record(), "finished": False})
install(m, proxy)
d = m.run_episode(episode(max_steps=12), 'single_precision')
out['R9_steps_after_actor_outage'] = len(d)
out['R9_actor_http_attempts'] = len(proxy.actors)

for k, v in out.items():
    print(f'{k}: {v}')
