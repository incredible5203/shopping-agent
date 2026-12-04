"""Model-routing probes of the shipped bundles (scripted proxy; no network, no inference)."""
import copy
import importlib.util
import io
import contextlib
import json
import os
import sys
from types import SimpleNamespace

import os as _os
from pathlib import Path as _Path
_HERE = _Path(__file__).resolve().parent
_REPO = next(p for p in _HERE.parents if (p / "prepare_miners.py").is_file())
# ORO_PRIVATE_ROOT may point at an extracted historical commit (see README.md).
PRIVATE = _Path(_os.environ.get("ORO_PRIVATE_ROOT") or _REPO)
PUBLIC = _Path(_os.environ.get("ORO_PUBLIC_ROOT") or _REPO.parents[1] / "public" / "oro")
sys.path[:0] = [str(PRIVATE / 'tests'), str(PRIVATE), str(PUBLIC)]
from test_mining_runtime import TOOLS, plan, record, episode  # noqa: E402

DIRS = {'single_precision': '01_single_precision', 'multi_optimizer': '02_multi_optimizer', 'mixed_adaptive': '03_mixed_adaptive'}


def load(family):
    path = f'{PRIVATE}/miners/{DIRS[family]}/agent.py'
    spec = importlib.util.spec_from_file_location('route_' + family, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class Clock:
    now = 0.0
    def monotonic(self): return self.now
    def sleep(self, s): self.now += s


class Proxy:
    """post_verbose stub: per-model behaviour for planner (no tools) and actor (tools) requests."""
    def __init__(self, behaviour):
        self.behaviour, self.requests, self.env_calls, self.timeout = behaviour, [], [], 45

    def post_verbose(self, path, json_data=None):
        if path == '/environment/call':
            self.env_calls.append(json_data)
            return SimpleNamespace(data={"observation": record(), "finished": len(self.env_calls) >= 3, "step": json_data["step"], "replayed": False}, error=None)
        model, kind = json_data['model'], ('actor' if json_data.get('tools') else 'planner')
        self.requests.append((kind, model))
        outcome = self.behaviour(kind, model, len(self.requests))
        if outcome == 'ok_plan':
            body = {"model": model, "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(plan(work=[{"kind": "verify", "tool_name": "ReadItem", "args": {"id": "a"}}]))}}], "usage": {"cost": 0.0001}}
            return SimpleNamespace(data=body, error=None)
        if outcome == 'ok_plan_nowork':
            body = {"model": model, "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(plan(work=[]))}}], "usage": {"cost": 0.0001}}
            return SimpleNamespace(data=body, error=None)
        if outcome == 'ok_tool':
            body = {"model": model, "choices": [{"finish_reason": "tool_calls", "message": {"content": "", "tool_calls": [{"id": "t1", "type": "function", "function": {"name": "ReadItem", "arguments": "{\"id\": \"a\"}"}}]}}], "usage": {"cost": 0.0001}}
            return SimpleNamespace(data=body, error=None)
        return SimpleNamespace(data=None, error={"status": outcome})

    def post(self, path, json_data=None):
        return self.post_verbose(path, json_data).data


def run(family, behaviour, env=None, max_steps=8):
    B = load(family)
    proxy, clock, events = Proxy(behaviour), Clock(), []
    B.ProxyClient = lambda **kw: proxy
    B.time = SimpleNamespace(monotonic=clock.monotonic, sleep=clock.sleep)
    saved = {k: os.environ.get(k) for k in ('SANDBOX_MODEL', 'INFERENCE_PROVIDER')}
    try:
        for k in saved:
            os.environ.pop(k, None)
        os.environ.update(env or {})
        data = episode()
        data['environment']['policy_view']['max_steps'] = max_steps
        with contextlib.redirect_stderr(io.StringIO()):
            dialogue = B.run_episode(data, family, telemetry=events)
    finally:
        for k, v in saved.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
    outcome = [e for e in events if e.get('event') == 'episode' or e.get('outcome') in ('inference_configuration_unresolved',)]
    return {'env_calls': len(proxy.env_calls), 'model_requests': proxy.requests, 'episode_events': [{k: e.get(k) for k in ('outcome', 'reason')} for e in outcome][:3]}


for family in ['mixed_adaptive']:
    print('=====', family)
    always_ok = lambda kind, model, n: 'ok_plan' if kind == 'planner' else 'ok_tool'
    print('R1 local default SANDBOX_MODEL=deepseek-ai/DeepSeek-V3.2-TEE:', run(family, always_ok, {'SANDBOX_MODEL': 'deepseek-ai/DeepSeek-V3.2-TEE'}))
    print('R2 INFERENCE_PROVIDER=chutes:', run(family, always_ok, {'INFERENCE_PROVIDER': 'chutes'}))
    pinned = run(family, lambda kind, model, n: 503 if n == 1 else ('ok_plan' if kind == 'planner' else 'ok_tool'), {'SANDBOX_MODEL': 'anthropic/claude-haiku-5.5'})
    print('R3 pinned Haiku (the only way to run locally), first call 503:', {'models_used': sorted({m for _, m in pinned['model_requests']}), 'env_calls': pinned['env_calls']})
    unpinned = run(family, lambda kind, model, n: 503 if n == 1 else ('ok_plan' if kind == 'planner' else 'ok_tool'))
    print('R3b default chain, first call 503:', {'models_used': sorted({m for _, m in unpinned['model_requests']}), 'env_calls': unpinned['env_calls']})
    # R4: actor path gets a 400 from Haiku (e.g. a world tool schema Anthropic rejects); planner calls are fine.
    def schema_400(kind, model, n):
        if kind == 'actor' and 'claude' in model:
            return 400
        return 'ok_plan_nowork' if kind == 'planner' else 'ok_tool'
    r4 = run(family, schema_400, max_steps=6)
    planner_models = [m for k, m in r4['model_requests'] if k == 'planner']
    actor_models = [m for k, m in r4['model_requests'] if k == 'actor']
    print('R4 actor 400 on Haiku -> later planner requests use:', planner_models[-3:], '| actor:', actor_models[:4])
