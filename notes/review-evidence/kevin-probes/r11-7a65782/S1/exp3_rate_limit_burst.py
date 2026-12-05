"""First N inference HTTP attempts get HTTP 429 (OpenRouter per-model rate limit)."""
from common import *
for n in [0, 2, 3, 4]:
    def patch(proxy, n=n):
        orig = proxy.post_verbose
        count = {"i": 0}
        def post_verbose(path, *, json_data):
            if path == "/inference/chat/completions":
                count["i"] += 1
                if count["i"] <= n:
                    proxy.requests.append(json_data)
                    return SimpleNamespace(data=None, error={"kind": "upstream", "status": 429, "body": "rate limited"})
            return orig(path, json_data=json_data)
        proxy.post_verbose = post_verbose
    import time
    t0 = time.monotonic()
    world, proxy, events = run_tf6("normal", patch_proxy=patch)
    summary(f"429 x{n} (wall {time.monotonic()-t0:.2f}s)", world, proxy, events)
