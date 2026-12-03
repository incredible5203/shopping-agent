"""Exercise preserved common-runtime boundaries and all bundles' static policy.

The independent replacements have separate entrypoint and model-request tests.
No provider, archived agent, credentials or paid inference is involved.
"""

import ast
import json
from types import SimpleNamespace

import pytest

import prepare_miners as delivery

from test_ken_model_routing import HAIKU, LUNA, SONNET, ModelProxy, assert_non_thinking, run, tool_call
from test_mining_runtime import plan, runtime
from test_review_runner import work


FAMILIES = ("single_precision", "multi_optimizer", "mixed_adaptive")


@pytest.fixture(autouse=True)
def isolated_inference_configuration(monkeypatch):
    monkeypatch.delenv("INFERENCE_PROVIDER", raising=False)
    monkeypatch.delenv("SANDBOX_MODEL", raising=False)
    monkeypatch.setattr(runtime.time, "sleep", lambda seconds: None)


def plan_reply(identifier="unsafe"):
    return {
        "choices": [{"message": {"content": json.dumps(plan(work=[work(args={"id": identifier})]))}}],
        "usage": {"cost": 0},
    }


def assert_safe_recovery(proxy, result):
    assert len(result) == len(proxy.environment_calls) == 1
    assert proxy.environment_calls[0]["action"]["args"] == {"id": "a"}
    assert [payload["model"] for payload in proxy.requests[:2]] == [HAIKU, LUNA]
    assert all(payload["model"] in {HAIKU, SONNET, LUNA} for payload in proxy.requests)
    for payload in proxy.requests:
        assert_non_thinking(payload)


@pytest.mark.parametrize("family", FAMILIES)
@pytest.mark.parametrize("pinned", ["deepseek/deepseek-v3.2", "deepseek-ai/DeepSeek-V3.2-TEE", "openai/gpt-6-sol"])
def test_removed_model_override_cannot_make_any_call(monkeypatch, family, pinned):
    monkeypatch.setenv("SANDBOX_MODEL", pinned)
    proxy = ModelProxy()
    result, events = run(monkeypatch, proxy, family=family)
    assert result == []
    assert proxy.requests == proxy.environment_calls == []
    assert events[-1]["outcome"] == "inference_configuration_unresolved"


@pytest.mark.parametrize("family", FAMILIES)
@pytest.mark.parametrize("error", [{"code": 400, "message": "private-error-text"}, {"code": 503}, "private-error-text"])
def test_error_envelope_cannot_smuggle_an_executable_plan(monkeypatch, family, error):
    def response(count, payload):
        if count == 1:
            return {**plan_reply(), "error": error}
        return NotImplemented

    proxy = ModelProxy(response=response)
    result, events = run(monkeypatch, proxy, family=family)
    assert_safe_recovery(proxy, result)
    assert "private-error-text" not in json.dumps(events)


@pytest.mark.parametrize("status", [400, 422, 429, 500, 503])
def test_http_error_rejects_valid_choices_in_the_response_body(monkeypatch, status):
    proxy = ModelProxy(response=lambda count, payload: plan_reply() if count == 1 else NotImplemented)

    def post_verbose(path, *, json_data):
        data = proxy.post(path, json_data=json_data)
        error = {"status": status} if path == "/inference/chat/completions" and len(proxy.requests) == 1 else None
        return SimpleNamespace(data=data, error=error)

    proxy.post_verbose = post_verbose
    result, events = run(monkeypatch, proxy)
    assert_safe_recovery(proxy, result)
    inference = [event for event in events if event["event"] == "inference"]
    assert inference[0]["status"] == status
    assert inference[0]["outcome"] != "success"


@pytest.mark.parametrize("finish_reason", ["length", "content_filter", "error"])
def test_incomplete_or_filtered_choice_cannot_execute_valid_json(monkeypatch, finish_reason):
    def response(count, payload):
        if count == 1:
            result = plan_reply()
            result["choices"][0]["finish_reason"] = finish_reason
            return result
        return NotImplemented

    proxy = ModelProxy(response=response)
    result, _ = run(monkeypatch, proxy)
    assert_safe_recovery(proxy, result)


def test_refusal_cannot_execute_a_plan_accompanying_the_refusal(monkeypatch):
    def response(count, payload):
        if count == 1:
            result = plan_reply()
            result["choices"][0]["message"]["refusal"] = "private-refusal-text"
            return result
        return NotImplemented

    proxy = ModelProxy(response=response)
    result, events = run(monkeypatch, proxy)
    assert_safe_recovery(proxy, result)
    assert "private-refusal-text" not in json.dumps(events)


@pytest.mark.parametrize("served", ["deepseek/deepseek-v3.2", "openai/gpt-6-sol", SONNET, HAIKU + "-unexpected", HAIKU + "-202612030"])
def test_wrong_served_model_is_quarantined_without_applying_its_plan(monkeypatch, served):
    def response(count, payload):
        if count == 1:
            return {**plan_reply(), "model": served}
        return NotImplemented

    proxy = ModelProxy(response=response)
    result, events = run(monkeypatch, proxy)
    assert_safe_recovery(proxy, result)
    inference = [event for event in events if event["event"] == "inference"]
    assert inference[0]["outcome"] != "success"
    assert not any(event["model"] == HAIKU for event in inference[1:])


@pytest.mark.parametrize("served", [HAIKU, HAIKU + "-20261203", None])
def test_expected_or_unreported_served_model_preserves_a_valid_plan(monkeypatch, served):
    def response(count, payload):
        result = plan_reply("a")
        if served is not None:
            result["model"] = served
        return result

    proxy = ModelProxy(response=response)
    result, events = run(monkeypatch, proxy)
    assert len(result) == 1
    assert len(proxy.requests) == 1
    assert proxy.requests[0]["model"] == HAIKU
    assert proxy.environment_calls[0]["action"]["args"] == {"id": "a"}
    inference = [event for event in events if event["event"] == "inference"]
    assert inference[0]["outcome"] == "success"
    assert inference[0]["served_model"] == served


@pytest.mark.parametrize("defect", ["error", "incomplete", "refusal", "wrong_model"])
def test_actor_reply_has_the_same_response_boundaries_as_planning(monkeypatch, defect):
    def response(count, payload):
        if count != 2:
            return NotImplemented
        result = {"choices": [{"message": {"tool_calls": [tool_call("unsafe")]}}], "usage": {"cost": 0}}
        if defect == "error":
            result["error"] = {"code": 503}
        elif defect == "incomplete":
            result["choices"][0]["finish_reason"] = "length"
        elif defect == "refusal":
            result["choices"][0]["message"]["refusal"] = "Refused."
        else:
            result["model"] = "deepseek/deepseek-v3.2"
        return result

    proxy = ModelProxy(planner=lambda count, snapshot, payload: plan(), response=response)
    result, _ = run(monkeypatch, proxy)
    assert len(result) == len(proxy.environment_calls) == 1
    assert proxy.environment_calls[0]["action"]["args"] == {"id": "a"}
    assert [payload["model"] for payload in proxy.requests] == [HAIKU, HAIKU, LUNA]
    for payload in proxy.requests:
        assert_non_thinking(payload)


def test_specialist_recovery_uses_luna_when_preferred_models_are_quarantined(monkeypatch):
    def response(count, payload):
        if count in {1, 3}:
            return {"error": {"code": 400}, "usage": {"cost": 0}}
        if count == 2:
            return {"choices": [{"message": {"content": json.dumps(plan(money_unit=None))}}], "usage": {"cost": 0}}
        return NotImplemented
    proxy = ModelProxy(response=response)
    result, _ = run(monkeypatch, proxy)
    assert len(result) == len(proxy.environment_calls) == 1
    assert [payload["model"] for payload in proxy.requests] == [HAIKU, LUNA, SONNET, LUNA]
    assert proxy.environment_calls[0]["action"]["args"] == {"id": "a"}
    for payload in proxy.requests:
        assert_non_thinking(payload)


@pytest.mark.parametrize("family", FAMILIES)
def test_submission_build_validates_the_actual_bundled_model_contract(family):
    delivery.validate_model_contract(delivery.bundle(family))


@pytest.mark.parametrize("defect", ["deepseek_override", "sol_override", "thinking_enabled", "wrong_role", "outside_policy", "duplicate_policy", "rebound_policy"])
def test_build_rejects_reintroduced_models_or_an_enabled_thinking_control(defect):
    tree = ast.parse(delivery.bundle("single_precision"))
    policy = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "InferenceModelPolicy")
    controls = next(node.value for node in policy.body if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "OPENROUTER_CONTROLS" for target in node.targets))
    if defect == "thinking_enabled":
        controls.values[0] = ast.Dict(keys=[ast.Constant("enabled")], values=[ast.Constant(True)])
    elif defect in {"deepseek_override", "sol_override"}:
        model = "deepseek/deepseek-v3.2" if defect == "deepseek_override" else "openai/gpt-6-sol"
        controls.keys.append(ast.Constant(model))
        controls.values.append(ast.Dict(keys=[ast.Constant("enabled")], values=[ast.Constant(False)]))
    elif defect == "wrong_role":
        light = next(node for node in policy.body if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "LIGHT" for target in node.targets))
        light.value = ast.Constant(SONNET)
    elif defect == "outside_policy":
        tree.body.append(ast.Assign(targets=[ast.Name(id="HIDDEN_MODEL", ctx=ast.Store())], value=ast.Constant("openai/gpt-6.1-sol")))
    elif defect == "rebound_policy":
        tree.body.append(ast.Assign(targets=[ast.Name(id="InferenceModelPolicy", ctx=ast.Store())], value=ast.Constant(None)))
    else:
        tree.body.append(policy)
    source = ast.unparse(ast.fix_missing_locations(tree)).encode("utf-8")
    with pytest.raises(ValueError):
        delivery.validate_model_contract(source)
