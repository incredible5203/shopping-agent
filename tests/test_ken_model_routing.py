"""Offline integration checks for Ken-style, explicitly non-thinking routing.

Every inference and environment result is supplied in memory. Winner sources,
remote providers and paid inference are never executed by these tests.
"""

import copy
import json

import pytest

from test_mining_runtime import episode, plan, record, runtime
from test_review_runner import work


HAIKU = "anthropic/claude-haiku-5.5"
SONNET = "anthropic/claude-sonnet-5"
LUNA = "openai/gpt-6-luna"


@pytest.fixture(autouse=True)
def isolated_inference_configuration(monkeypatch):
    monkeypatch.delenv("INFERENCE_PROVIDER", raising=False)
    monkeypatch.delenv("SANDBOX_MODEL", raising=False)
    monkeypatch.setattr(runtime.time, "sleep", lambda seconds: None)


def tool_call(identifier="a"):
    return {"id": "offline-call", "type": "function", "function": {"name": "ReadItem", "arguments": json.dumps({"id": identifier})}}


class ModelProxy:
    """Record actual outgoing envelopes and answer only from local callbacks."""

    def __init__(self, *, planner=None, actor=None, environment=None, response=None):
        self.planner = planner or (lambda count, snapshot, payload: plan(work=[work()]))
        self.actor = actor or (lambda count, snapshot, payload: [tool_call()])
        self.environment = environment or (lambda count, payload: {"observation": record(), "finished": True})
        self.response = response
        self.requests = []
        self.environment_calls = []
        self.planner_count = self.actor_count = 0
        self.timeout = 45

    def post(self, path, *, json_data):
        payload = copy.deepcopy(json_data)
        if path == "/environment/call":
            self.environment_calls.append(payload)
            return self.environment(len(self.environment_calls), payload)
        assert path == "/inference/chat/completions"
        self.requests.append(payload)
        if self.response is not None:
            override = self.response(len(self.requests), payload)
            if override is not NotImplemented:
                return override
        snapshot = json.loads(payload["messages"][-1]["content"])
        if payload.get("response_format"):
            self.planner_count += 1
            message = {"content": json.dumps(self.planner(self.planner_count, snapshot, payload))}
        else:
            self.actor_count += 1
            message = {"tool_calls": self.actor(self.actor_count, snapshot, payload)}
        return {"choices": [{"message": message}], "usage": {"cost": 0, "prompt_tokens": 30, "completion_tokens": 10}}


def run(monkeypatch, proxy, *, data=None, family="single_precision"):
    monkeypatch.setattr(runtime, "ProxyClient", lambda **kwargs: proxy)
    events = []
    result = runtime.run_episode(data or episode(), family, telemetry=events)
    return result, events


def assert_non_thinking(payload):
    if payload["model"] == LUNA:
        assert payload["reasoning"]["effort"] == "none"
    else:
        assert payload["reasoning"]["enabled"] is False
    assert "extra_body" not in payload
    assert "chat_template_kwargs" not in payload


@pytest.mark.parametrize("family", ["single_precision", "multi_optimizer", "mixed_adaptive"])
@pytest.mark.parametrize("provider", [None, "", "openrouter"])
def test_default_ken_director_and_planner_are_haiku_without_thinking(monkeypatch, family, provider):
    if provider is not None:
        monkeypatch.setenv("INFERENCE_PROVIDER", provider)
    proxy = ModelProxy(planner=lambda n, c, p: plan())
    result, _ = run(monkeypatch, proxy, family=family)
    assert len(result) == len(proxy.environment_calls) == 1
    assert [payload["model"] for payload in proxy.requests] == [HAIKU, HAIKU]
    for payload in proxy.requests:
        assert_non_thinking(payload)
        assert "temperature" not in payload
        assert "parallel_tool_calls" not in payload
    assert proxy.requests[0]["response_format"] == {"type": "json_object"}
    assert "tools" not in proxy.requests[0]
    assert proxy.requests[1]["tools"]
    assert "response_format" not in proxy.requests[1]


@pytest.mark.parametrize("pinned", [HAIKU, LUNA, SONNET])
def test_known_explicit_model_pins_planner_and_actor(monkeypatch, pinned):
    monkeypatch.setenv("INFERENCE_PROVIDER", "openrouter")
    monkeypatch.setenv("SANDBOX_MODEL", pinned)
    proxy = ModelProxy(planner=lambda n, c, p: plan())
    result, _ = run(monkeypatch, proxy)
    assert len(result) == 1
    assert len(proxy.requests) == 2
    assert {payload["model"] for payload in proxy.requests} == {pinned}
    for payload in proxy.requests:
        assert_non_thinking(payload)


def test_non_openrouter_configuration_is_rejected_without_calls(monkeypatch):
    monkeypatch.setenv("INFERENCE_PROVIDER", "chutes")
    proxy = ModelProxy(planner=lambda n, c, p: plan())
    result, events = run(monkeypatch, proxy)
    assert result == []
    assert proxy.requests == proxy.environment_calls == []
    assert events[-1]["outcome"] == "inference_configuration_unresolved"
    assert "OpenRouter" in events[-1]["reason"]


@pytest.mark.parametrize("provider,pinned", [("unknown-provider", None), ("openrouter", "anthropic/claude-sonnet-5.5"), ("openrouter", "unknown/model"), ("chutes", HAIKU), ("chutes", "deepseek-ai/DeepSeek-V3.2-TEE"), ("openrouter", "deepseek-ai/DeepSeek-V3.2-TEE"), (None, "deepseek-ai/DeepSeek-V3.2-TEE")])
def test_unsupported_configuration_stops_before_any_inference(monkeypatch, provider, pinned):
    if provider is not None:
        monkeypatch.setenv("INFERENCE_PROVIDER", provider)
    if pinned is not None:
        monkeypatch.setenv("SANDBOX_MODEL", pinned)
    proxy = ModelProxy()
    result, events = run(monkeypatch, proxy)
    assert result == []
    assert proxy.requests == proxy.environment_calls == []
    assert events and any(event.get("outcome") == "inference_configuration_unresolved" for event in events)


def test_transport_failure_uses_luna_with_off_control_intact(monkeypatch):
    proxy = ModelProxy(response=lambda n, p: None if n == 1 else NotImplemented)
    result, _ = run(monkeypatch, proxy)
    assert len(result) == 1
    assert [payload["model"] for payload in proxy.requests] == [HAIKU, LUNA]
    for payload in proxy.requests:
        assert_non_thinking(payload)


def test_missing_tool_call_gets_independent_luna_recovery_without_using_a_step(monkeypatch):
    proxy = ModelProxy(planner=lambda n, c, p: plan(), actor=lambda n, c, p: [] if n == 1 else [tool_call()])
    result, _ = run(monkeypatch, proxy)
    actors = [payload for payload in proxy.requests if "tools" in payload]
    assert len(result) == len(proxy.environment_calls) == 1
    assert [payload["model"] for payload in actors] == [HAIKU, LUNA]
    assert proxy.environment_calls[0]["step"] == 1
    for payload in actors:
        assert_non_thinking(payload)


@pytest.mark.parametrize("status", [400, 403, 422])
def test_rejected_non_thinking_model_is_not_retried_without_control(monkeypatch, status):
    def response(n, payload):
        if payload["model"] == HAIKU:
            return {"error": {"code": status, "message": "offline-control-rejection"}}
        return NotImplemented
    proxy = ModelProxy(planner=lambda n, c, p: plan(), response=response)
    result, events = run(monkeypatch, proxy)
    assert len(result) == 1
    assert [payload["model"] for payload in proxy.requests] == [HAIKU, LUNA, LUNA]
    for payload in proxy.requests:
        assert_non_thinking(payload)
    assert "offline-control-rejection" not in json.dumps(events)


@pytest.mark.parametrize("details", ["completion_tokens_details", "output_tokens_details"])
def test_reported_reasoning_tokens_discard_even_an_otherwise_valid_plan(monkeypatch, details):
    unsafe = plan(work=[work(args={"id": "unsafe"})])
    def response(n, payload):
        if n == 1:
            return {"choices": [{"message": {"content": json.dumps(unsafe)}}], "usage": {"cost": 0, details: {"reasoning_tokens": 3}}}
        return NotImplemented
    proxy = ModelProxy(response=response)
    result, events = run(monkeypatch, proxy)
    assert len(result) == 1
    assert [payload["model"] for payload in proxy.requests] == [HAIKU, LUNA]
    assert proxy.environment_calls[0]["action"]["args"] == {"id": "a"}
    assert "unsafe" not in json.dumps(events)


def test_positive_reasoning_report_is_not_hidden_by_another_zero_report(monkeypatch):
    unsafe = plan(work=[work(args={"id": "unsafe"})])
    def response(n, payload):
        if n == 1:
            return {"choices": [{"message": {"content": json.dumps(unsafe)}}], "usage": {"cost": 0, "completion_tokens_details": {"reasoning_tokens": 0}, "output_tokens_details": {"reasoning_tokens": 3}}}
        return NotImplemented
    proxy = ModelProxy(response=response)
    result, _ = run(monkeypatch, proxy)
    assert len(result) == 1
    assert [payload["model"] for payload in proxy.requests] == [HAIKU, LUNA]
    assert proxy.environment_calls[0]["action"]["args"] == {"id": "a"}


@pytest.mark.parametrize("reasoning_field", ["reasoning", "reasoning_content", "reasoning_details"])
def test_reasoning_content_discarded_even_when_usage_reports_no_reasoning(monkeypatch, reasoning_field):
    unsafe = plan(work=[work(args={"id": "unsafe"})])
    def response(n, payload):
        if n == 1:
            return {"choices": [{"message": {"content": json.dumps(unsafe), reasoning_field: "private-reasoning-marker"}}], "usage": {"cost": 0, "completion_tokens_details": {"reasoning_tokens": 0}}}
        return NotImplemented
    proxy = ModelProxy(response=response)
    result, events = run(monkeypatch, proxy)
    assert len(result) == 1
    assert [payload["model"] for payload in proxy.requests] == [HAIKU, LUNA]
    assert proxy.environment_calls[0]["action"]["args"] == {"id": "a"}
    assert "private-reasoning-marker" not in json.dumps(events)


def test_structured_plan_repair_uses_bounded_non_thinking_specialist(monkeypatch):
    proxy = ModelProxy(planner=lambda n, c, p: plan(money_unit=None) if n == 1 else plan(work=[work()]))
    result, _ = run(monkeypatch, proxy)
    assert len(result) == 1
    assert [payload["model"] for payload in proxy.requests] == [HAIKU, SONNET]
    assert proxy.requests[1]["max_tokens"] <= 2500
    assert_non_thinking(proxy.requests[1])


def test_fresh_shopper_answer_uses_specialist_then_returns_to_light_planner(monkeypatch):
    def planner(n, snapshot, payload):
        if n == 1:
            return plan(work=[work("AskShopper", {"message": "Any additional needs?"}, required=True)])
        return plan(work=[work(args={"id": "a" if n == 2 else "b"}, required=True)])
    def environment(n, payload):
        return {"observation": "No additional needs." if n == 1 else record(id=payload["action"]["args"]["id"]), "finished": n == 3}
    proxy = ModelProxy(planner=planner, environment=environment)
    result, _ = run(monkeypatch, proxy)
    assert len(result) == 3
    assert [payload["model"] for payload in proxy.requests] == [HAIKU, SONNET, HAIKU]
    for payload in proxy.requests:
        assert_non_thinking(payload)


def test_optional_specialist_stops_after_two_http_calls(monkeypatch):
    data = episode()
    data["environment"]["policy_view"]["max_steps"] = 30
    def planner(n, snapshot, payload):
        if n <= 4:
            return plan(questions_limit=8, work=[work("AskShopper", {"message": f"Any additional needs, question {n}?"}, required=True)])
        return plan(questions_limit=8, work=[work()])
    proxy = ModelProxy(planner=planner, environment=lambda n, p: {"observation": f"No additional needs, answer {n}." if n < 5 else record(), "finished": n == 5})
    result, _ = run(monkeypatch, proxy, data=data)
    assert len(result) == 5
    models = [payload["model"] for payload in proxy.requests]
    assert models == [HAIKU, SONNET, SONNET, HAIKU, HAIKU]
    assert all(payload["max_tokens"] <= 2500 for payload in proxy.requests if payload["model"] == SONNET)


def test_unknown_actual_cost_disables_optional_specialist(monkeypatch):
    def response(n, payload):
        if n == 1:
            compiled = plan(work=[work("AskShopper", {"message": "Any additional needs?"}, required=True)])
            return {"choices": [{"message": {"content": json.dumps(compiled)}}]}
        return NotImplemented
    proxy = ModelProxy(response=response, environment=lambda n, p: {"observation": "No additional needs." if n == 1 else record(), "finished": n == 2})
    result, _ = run(monkeypatch, proxy)
    assert len(result) == 2
    assert [payload["model"] for payload in proxy.requests] == [HAIKU, HAIKU]


def test_finishing_never_promotes_a_repair_to_optional_specialist(monkeypatch):
    data = episode()
    data["environment"]["policy_view"]["max_steps"] = 3
    proxy = ModelProxy(planner=lambda n, c, p: plan(money_unit=None) if n == 1 else plan(work=[work()]))
    _, _ = run(monkeypatch, proxy, data=data)
    assert len(proxy.requests) >= 2
    assert all(payload["model"] != SONNET for payload in proxy.requests)
    assert all(payload["max_tokens"] <= 2500 for payload in proxy.requests)


def test_usage_metadata_is_recorded_without_model_or_shopper_text(monkeypatch):
    def response(n, payload):
        if n == 1:
            compiled = plan(work=[work()])
            compiled["notes"] = "private-model-output-marker"
            return {"choices": [{"message": {"content": json.dumps(compiled)}}], "usage": {"cost": 0.0007, "prompt_tokens": 91, "completion_tokens": 17}}
        return NotImplemented
    proxy = ModelProxy(response=response)
    data = episode()
    data["environment"]["policy_view"]["query"] += " private-shopper-marker"
    result, events = run(monkeypatch, proxy, data=data)
    assert len(result) == 1
    serialized = json.dumps(events)
    assert "private-model-output-marker" not in serialized
    assert "private-shopper-marker" not in serialized
    inference = [event for event in events if event["event"] == "inference"]
    assert inference and inference[0]["model"] == HAIKU
    assert any(event.get("prompt_tokens") == 91 and event.get("completion_tokens") == 17 for event in inference)
    assert any(event.get("cost_usd") == 0.0007 for event in inference)
