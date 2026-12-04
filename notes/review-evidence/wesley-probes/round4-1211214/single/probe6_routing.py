"""Probe 6: model routing / provider configuration / transient failures."""
import os
from types import SimpleNamespace
from harness import *

agent = load()
QUERY = "Buy one red widget under 100 credits. Ask me for approval before you buy."
PRODUCTS = [product("w1", "Red widget", 45, material="steel"), product("w2", "Red widget pro", 60, material="plastic")]


def base(shopper_reply="Yes, that's the one."):
    world = World(PRODUCTS, QUERY, shopper=lambda m, w: shopper_reply if "May I" in m else "No preference.")
    return world, contract(world, approval="Ask me for approval before you buy")


# 1. SANDBOX_MODEL from the local harness
os.environ["SANDBOX_MODEL"] = "deepseek-ai/DeepSeek-V3.2-TEE"
world, compiled = base()
result = run(agent, world, compiled)
print("SANDBOX_MODEL=deepseek ->", result["outcome"], result["models"])
del os.environ["SANDBOX_MODEL"]

# 2. INFERENCE_PROVIDER=chutes
for value in ("chutes", "OpenRouter", " openrouter "):
    os.environ["INFERENCE_PROVIDER"] = value
    world, compiled = base()
    result = run(agent, world, compiled)
    print(f"INFERENCE_PROVIDER={value!r} ->", result["outcome"], "steps", result["steps"], "model_calls", result["model_calls"],
          [row for row in result["_events"] if row.get("event") == "episode"])
del os.environ["INFERENCE_PROVIDER"]


# 3. one transient 503 (no receipt) on the very first call; does Sonnet ever run afterwards?
def transient(status, on_calls):
    def fail(count, payload):
        if count in on_calls:
            return SimpleNamespace(data=None, error={"kind": "upstream", "status": status, "body": "busy"})
        return None
    return fail


for status in (503, 429, 502, None):
    world, compiled = base()
    model = Model(world, compiled)
    if status:
        model.fail = transient(status, {1})
    agent.ProxyClient = lambda **kwargs: model
    events = []
    agent.run_episode(world.episode(), telemetry=events)
    policy_state = [row for row in events if row.get("event") == "inference"][-1]
    print(f"first call -> {status}: outcome={world.outcome} models={dict(Counter(r['model'] for r in model.requests))} "
          f"indeterminate={policy_state['indeterminate_dispatches']} sonnet_used={any(r['model'] == agent.InferenceModelPolicy.SONNET if hasattr(agent.InferenceModelPolicy, 'SONNET') else r['model'] == 'anthropic/claude-sonnet-5' for r in model.requests)}")

# 4. a 400 on one request shape (single.reply for Haiku) -- does it quarantine other shapes?
policy = agent.InferenceModelPolicy()
calls = []
class P:
    timeout = 1
    def post_verbose(self, path, *, json_data):
        calls.append((json_data["model"], json_data["messages"][0]["content"].split("\n")[0]))
        if len(calls) == 1:
            return SimpleNamespace(data=None, error={"status": 400, "body": "bad request"})
        return SimpleNamespace(data={"model": json_data["model"], "choices": [{"message": {"content": "{}"}, "finish_reason": "stop"}], "usage": {"cost": 0}}, error=None)
proxy = P()
emit = lambda *a, **k: None
deadline = agent.time.monotonic()+270
print("observe after 400:", policy.extract(proxy, "single.observe", {}, deadline, emit))
print("relation shape:", policy.extract(proxy, "single.relation", {}, deadline, emit))
print("observe again:", policy.extract(proxy, "single.observe", {"x": 1}, deadline, emit))
print("calls:", calls)
print("incompatible:", [(m, s[:8]) for m, s in policy.incompatible])

# 5. 400 on Haiku single.observe and on Luna single.observe -> that whole task type is dead for the episode
policy = agent.InferenceModelPolicy()
calls.clear()
class Q:
    timeout = 1
    def post_verbose(self, path, *, json_data):
        task = json_data["messages"][0]["content"].split("\n")[0]
        calls.append((json_data["model"], task))
        if task == "single.observe" and len([c for c in calls if c[1] == "single.observe"]) <= 2:
            return SimpleNamespace(data=None, error={"status": 400, "body": "context or schema issue in THIS request"})
        return SimpleNamespace(data={"model": json_data["model"], "choices": [{"message": {"content": "{}"}, "finish_reason": "stop"}], "usage": {"cost": 0}}, error=None)
proxy = Q()
first = policy.extract(proxy, "single.observe", {"obs": 1}, deadline, emit)
second = policy.extract(proxy, "single.observe", {"obs": 2, "different": "content"}, deadline, emit)
print("two 400s on observe content #1 ->", first, "; later different observe content ->", second, "; calls", calls)
