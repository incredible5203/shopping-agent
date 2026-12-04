import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from harness import *  # noqa
out = {}
# R6: finish-phase timeouts (clock jumps to 215 s after the first environment step).
m = load('mixed_adaptive'); clock = Clock()
def env(n, call):
    if n == 1: clock.now += 215
    return {"observation": record(id=call["action"]["args"].get("id", "a")), "finished": n >= 3}
proxy = ScriptedProxy(lambda n, c: plan(procedures=[], procedure_actions=[], work=[{"kind": "verify", "tool_name": "ReadItem", "args": {"id": f"x{n}"}, "required": True}]), env, clock=clock)
install(m, proxy, clock)
m.run_episode(episode(max_steps=30), 'mixed_adaptive')
out['R6_timeouts'] = [(p.split('/')[1], round(t, 1)) for p, t in proxy.timeouts]
out['R6_planner_max_tokens_in_finish'] = None
# R1b: valid first plan, later refreshes invalid (budget as string) -> what the repair prompt sees.
m = load('mixed_adaptive')
proxy = ScriptedProxy(lambda n, c: plan(procedures=[], procedure_actions=[], work=[{"kind": "verify", "tool_name": "ReadItem", "args": {"id": f"y{n}"}, "required": True}]) if n == 1 else plan(budget="100"),
                      lambda n, call: {"observation": record(id=call["action"]["args"].get("id", "a")), "finished": n >= 6})
install(m, proxy)
d = m.run_episode(episode(max_steps=12), 'mixed_adaptive')
out['R1b_steps'] = len(d); out['R1b_planner_calls'] = len(proxy.planners)
out['R1b_feedback_last'] = proxy.planners[-1]['guard_feedback']
for k, v in out.items(): print(f'{k}: {v}')
