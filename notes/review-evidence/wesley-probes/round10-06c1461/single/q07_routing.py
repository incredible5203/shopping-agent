"""Model routing with the real ProxyClient failure shape: PostResult(data=None, error={kind, status, body})."""
from base7 import *
from types import SimpleNamespace
Q = "Buy one red widget under 100 credits. Ask me for approval before you buy."
def go(label, fail=None, env=None, reply="Yes, that's the one I want."):
    for which, agent in AGENTS.items():
        for k in ("SANDBOX_MODEL", "ORO_MINER_MODEL_PIN"): os.environ.pop(k, None)
        os.environ.update(env or {})
        w = World([product("w1", "Red widget", 45)], Q, shopper=lambda m, w: reply)
        model = H.Model(w, contract(w, approval="Ask me for approval before you buy"))
        model.fail = fail
        agent.ProxyClient = lambda **kw: model
        events = []
        try:
            agent.run_episode(w.episode(), telemetry=events)
        except Exception as e:
            print("ESCAPED", repr(e))
        seq = [(json.loads(json.dumps(p["messages"][0]["content"])).split("\n")[0], p["model"].split("/")[1]) for p in model.requests]
        outs = [(e.get("task"), (e.get("model") or "").split("/")[-1], e.get("outcome")) for e in events if e.get("event") == "inference"]
        print(f"[{which}] {label:58s} -> {w.outcome:10s} steps={len(w.calls)} calls={len(model.requests)}")
        print(f"      dispatch: {outs}")
        for k in ("SANDBOX_MODEL", "ORO_MINER_MODEL_PIN"): os.environ.pop(k, None)

def http(status, first_n=1, kind="upstream"):
    def f(count, payload):
        return SimpleNamespace(data=None, error={"kind": kind, "status": status, "body": "x"}) if count <= first_n else None
    return f
go("SANDBOX_MODEL=openai/gpt-4o-mini (must be ignored)", env={"SANDBOX_MODEL": "openai/gpt-4o-mini"})
go("first request: HTTP 429 (PostResult error)", fail=http(429))
go("first request: HTTP 400 (PostResult error)", fail=http(400))
go("first request: HTTP 503 (PostResult error)", fail=http(503))
def fenced(count, payload):
    if count == 1:
        return {"model": payload["model"], "choices": [{"finish_reason": "stop", "message": {"content": "```json\n{}\n```"}}], "usage": {"cost": 0.0001}}
    return None
go("first request: 200 with fenced (non-JSON) content", fail=fenced)
go("pin ORO_MINER_MODEL_PIN=anthropic/claude-haiku-5.5", env={"ORO_MINER_MODEL_PIN": "anthropic/claude-haiku-5.5"})
go("pin unapproved anthropic/claude-opus-5", env={"ORO_MINER_MODEL_PIN": "anthropic/claude-opus-5"})
for which, agent in AGENTS.items():
    src = open(PATHS[which]).read()
    print(which, "model literals:", sorted(set(re.findall(r'"((?:anthropic|openai|google|mistralai|meta-llama|x-ai|deepseek)/[\w.\-]+)"', src))), "thinking-on literal:", bool(re.search(r'"enabled":\s*True|"effort":\s*"(?:low|medium|high)"', src)))
