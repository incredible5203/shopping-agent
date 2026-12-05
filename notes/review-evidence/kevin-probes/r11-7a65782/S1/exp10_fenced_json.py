"""Model wraps valid JSON in a markdown fence (common for Claude-family output when
json_object is not enforced upstream). obtain() does json.loads(content) only."""
from common import *
from collections import Counter
for fenced_models in [set(), {"anthropic/claude-haiku-5.5"}, {"anthropic/claude-haiku-5.5", "openai/gpt-6-luna", "anthropic/claude-sonnet-5"}]:
    def patch(proxy, fenced_models=fenced_models):
        orig = proxy.post
        def post(path, *, json_data):
            value = orig(path, json_data=json_data)
            if path == "/inference/chat/completions" and json_data["model"] in fenced_models:
                msg = value["choices"][0]["message"]
                msg["content"] = "```json\n" + msg["content"] + "\n```"
            return value
        proxy.post = post
    world, proxy, events = run_tf6("normal", patch_proxy=patch)
    outcomes = Counter(e.get("outcome") for e in events if e.get("event") == "inference")
    summary(f"fenced={sorted(fenced_models)}", world, proxy, events)
    print("   inference outcomes:", dict(outcomes))
