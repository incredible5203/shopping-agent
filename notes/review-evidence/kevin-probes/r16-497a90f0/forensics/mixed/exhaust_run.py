import json, sys, types, time
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/forensics/scripts')
import harness as h
AGENT, N = sys.argv[1], int(sys.argv[2])
state = {"ok": 0, "after": 0, "env_after": 0}
src = open('/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/forensics/mixed/run_mixed.py').read()
# reuse the honest responder/world from run_mixed by exec'ing its definitions without running the episode
head = src.split('h.ROUTER.responder = respond')[0]
sys.argv = ['x', AGENT, 't-38edeb49f9', 'unit', 'US cents']
ns = {'__name__': 'rm'}
exec(head, ns)
honest = ns['respond']
def post_verbose(self, path, json_data=None, **k):
    if 'chat/completions' in path:
        if state["ok"] >= N:
            state["after"] += 1
            return types.SimpleNamespace(data=None, error={"status": 403, "body": '{"error":{"message":"Key limit exceeded"}}'}, status=403)
        state["ok"] += 1
        return types.SimpleNamespace(data=honest(json_data), error=None)
    if state["ok"] >= N:
        state["env_after"] += 1
    return types.SimpleNamespace(data=h.ROUTER.world.call(json_data), error=None)
h.FakeProxyClient.post_verbose = post_verbose
h.ROUTER.world = h.World('t-38edeb49f9')
mod = h.load_agent(AGENT, 'mixed_exhaust')
tele = []
t0 = time.monotonic()
d = mod.run_episode(h.problem('t-38edeb49f9', 'unit'), telemetry=tele)
print(json.dumps({"agent": AGENT.split('/')[-1], "successful_calls_before_limit": state["ok"], "inference_attempts_after_limit": state["after"],
                  "env_calls_after_limit": state["env_after"], "world_steps": h.ROUTER.world.steps, "elapsed_s": round(time.monotonic() - t0, 1),
                  "last_events": [e for e in tele if e.get('event') in ('episode', 'plan_repair', 'actor_recovery')][-6:]}, indent=1))
