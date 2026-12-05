"""Environment POST fails transiently (proxy 502 / socket timeout) twice in a row at step K,
then would succeed. Server-side replay makes a later retry of the same step safe."""
from common import *
for k, failures in [(3, 1), (3, 2), (9, 2)]:
    def patch(proxy, k=k, failures=failures):
        orig = proxy.post_verbose
        state = {"fails": 0}
        def post_verbose(path, *, json_data):
            if path == "/environment/call" and json_data["step"] == k and state["fails"] < failures:
                state["fails"] += 1
                return SimpleNamespace(data=None, error={"kind": "network", "status": None, "body": "no response (network error or timeout)"})
            return orig(path, json_data=json_data)
        proxy.post_verbose = post_verbose
    world, proxy, events = run_tf6("normal", patch_proxy=patch)
    summary(f"env failure x{failures} at step {k}", world, proxy, events)
