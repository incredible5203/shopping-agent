"""Two consecutive transient /environment/call failures (e.g. 502 from proxy) on one step end the episode."""
from types import SimpleNamespace
from harness import World, ScriptedModel, tf6_contract, run

class Flaky(ScriptedModel):
    def __init__(self, *a, fail_step=2, failures=2, status=502, **k):
        super().__init__(*a, **k); self.fail_step, self.left, self.status = fail_step, failures, status
        self.env_attempts = []
    def post_verbose(self, path, json_data=None):
        if path == "/environment/call":
            self.env_attempts.append(json_data["step"])
            if json_data["step"] == self.fail_step and self.left > 0:
                self.left -= 1
                return SimpleNamespace(data=None, error={"kind": "upstream", "status": self.status, "body": "bad gateway"})
        return super().post_verbose(path, json_data)

for failures, status in [(1, 502), (2, 502), (1, 409)]:
    w = World(); m = Flaky(w, tf6_contract(w), failures=failures, status=status)
    r = run(w, m)
    print(f"failures={failures} status={status}: outcome={r.outcome} used={r.steps} env_attempts={m.env_attempts[:6]} episode={r.episode}")
