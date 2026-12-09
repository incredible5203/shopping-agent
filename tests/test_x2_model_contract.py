"""X2 model and build contract (design section 2.1, 5.4 and 9.6): the build checks the pre-check does not run.

* the source passes ``prepare_miners.preflight_source`` and ``validate_model_contract``, has exactly one fixed
  ``BUILD_FAMILY`` and ``IMPLEMENTATION_ID`` (``prepare_six_miners.literal``), is strict UTF-8 and below 600,000
  bytes, and carries none of the class names the independent-bundle check rejects;
* every request uses an approved model with its non-thinking control, ``max_tokens`` within the purpose cap, a
  JSON user payload with ``purpose`` and ``target``; the default route is Haiku, cited Haiku, cited Luna;
* pins: an approved pin is used for every call; a Sonnet pin is capped at 2500 tokens and two dispatches;
  an unsupported pin or provider stops before any call; ``SANDBOX_MODEL`` is ignored;
* the spend guard reserves each call's upper bound against $0.05 per episode, so spend stays within it whatever
  the reported costs; a reported cost above its reservation ends inference;
* reasoning output, a served model other than the requested one, and cut or filtered answers are rejected.
"""
from __future__ import annotations

import ast
import json

import pytest

import prepare_miners as build
import prepare_six_miners as six
import r16_live_worlds as L
import x2_test_support as S

SOURCE_BYTES = S.SOURCE.read_bytes()
CONTROLS = {S.HAIKU: {"enabled": False}, S.SONNET: {"enabled": False}, S.LUNA: {"effort": "none"}}
CAPS = {"roles": 800, "brief": 1600, "shape": 600, "judge": 1200, "reply": 700}


def test_build_preflight_model_contract_and_identity():
    preflight = build.preflight_source(SOURCE_BYTES)
    assert preflight["utf8"] and preflight["single_entry_point"]
    assert len(SOURCE_BYTES) < 600_000
    SOURCE_BYTES.decode("utf-8", errors="strict")
    policy = build.validate_model_contract(SOURCE_BYTES)
    assert policy["roles"] == build.APPROVED_MODEL_ROLES
    assert six.literal(SOURCE_BYTES, "BUILD_FAMILY") == "mixed_adaptive"
    assert six.literal(SOURCE_BYTES, "IMPLEMENTATION_ID") == "mixed_adaptive.joint_frontier.v1"


def test_no_rejected_class_names_and_no_forbidden_calls():
    tree = ast.parse(SOURCE_BYTES.decode("utf-8"))
    classes = {node.name for node in ast.walk(tree) if isinstance(node, ast.ClassDef)}
    assert not classes & {"LivePlan", "StrategyEngine", "DecisionEvidence"}
    assert [node.name for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "agent_main"] == \
        ["agent_main"]
    text = SOURCE_BYTES.decode("utf-8")
    for needle in ("deepseek", "chutes", "gpt-6-sol", "import os\n", "subprocess", "import pickle", "base64"):
        assert needle not in text


def test_policy_constants_are_the_mandated_literals():
    module = S.engine()
    policy = module.InferenceModelPolicy
    assert (policy.LIGHT, policy.SPECIALIST, policy.FALLBACK) == (S.HAIKU, S.SONNET, S.LUNA)
    assert policy.OPENROUTER_CONTROLS == CONTROLS
    assert policy.EPISODE_CEILING == 0.05 and policy.CALL_CAP == 36 and policy.SPECIALIST_TOKENS == 2500
    assert policy.SPECIALIST_DISPATCHES == 2 and policy.OUTPUT_TOKENS == CAPS
    assert policy.BRIEF_LEAD == "LIGHT"
    assert callable(module.agent_main) and callable(module.run_episode)


def test_every_request_is_approved_non_thinking_and_keyed_by_purpose():
    world = L.LiveWorld("t-58da11237f")
    result = S.run(world)
    assert result.verdict.correct and result.proxy.requests
    for payload in result.proxy.requests:
        assert payload["model"] in CONTROLS
        assert payload["reasoning"] == CONTROLS[payload["model"]]
        assert "extra_body" not in payload and "chat_template_kwargs" not in payload and "tools" not in payload
        assert payload["response_format"] == {"type": "json_object"}
        body = S.user(payload)
        assert body["purpose"] in CAPS and "target" in body and "view" in body
        assert payload["max_tokens"] <= CAPS[body["purpose"]]
        assert payload["messages"][0]["role"] == "system" and len(payload["messages"][0]["content"]) >= 200


def test_default_route_is_haiku_then_cited_haiku_then_cited_luna():
    world = L.LiveWorld("t-0040fbe66b")
    broken = S.mutating(world, "brief", lambda answer, payload: dict(answer, items=[{"ref": "i1", "named_as": "gizmo"}]))
    result = S.run(world, broken)
    briefs = [payload for payload in result.proxy.requests if S.user(payload)["purpose"] == "brief"]
    assert [payload["model"] for payload in briefs] == [S.HAIKU, S.HAIKU, S.LUNA]
    assert ["repair" in S.user(payload) for payload in briefs] == [False, True, True]
    assert not world.calls, "an unusable item blocks every world action"


@pytest.mark.parametrize("pin", [S.HAIKU, S.LUNA])
def test_an_approved_pin_is_used_for_every_call(pin):
    world = L.LiveWorld("t-58da11237f")
    result = S.run(world, environment={"ORO_MINER_MODEL_PIN": pin})
    assert result.verdict.correct
    assert {payload["model"] for payload in result.proxy.requests} == {pin}


def test_sonnet_pin_is_capped_at_two_dispatches_and_2500_tokens():
    world = L.LiveWorld("t-58da11237f")
    result = S.run(world, environment={"ORO_MINER_MODEL_PIN": S.SONNET})
    models = [payload["model"] for payload in result.proxy.requests]
    assert models and set(models) == {S.SONNET} and len(models) <= 2
    assert all(payload["max_tokens"] <= 2500 for payload in result.proxy.requests)
    assert not world.orders and not world.declines


@pytest.mark.parametrize("env", [{"ORO_MINER_MODEL_PIN": "deepseek/deepseek-v3.2"},
                                 {"ORO_MINER_MODEL_PIN": "openai/gpt-6-sol"},
                                 {"INFERENCE_PROVIDER": "chutes"}])
def test_unsupported_pin_or_provider_stops_before_any_call(env):
    world = L.LiveWorld("t-58da11237f")
    result = S.run(world, environment=env)
    assert result.proxy.requests == [] and world.calls == []
    assert S.episode(result)["reason"].startswith("inference_configuration_unresolved")


def test_sandbox_model_is_ignored():
    world = L.LiveWorld("t-58da11237f")
    result = S.run(world, environment={"SANDBOX_MODEL": "deepseek-ai/DeepSeek-V3.2-TEE", "INFERENCE_PROVIDER": "openrouter"})
    assert result.verdict.correct
    assert {payload["model"] for payload in result.proxy.requests} <= {S.HAIKU, S.LUNA}


def test_spend_guard_reserves_each_calls_upper_bound():
    policy = S.engine().InferenceModelPolicy()
    assert policy.configure() is None
    small = {"model": S.HAIKU, "max_tokens": 1600, "messages": [{"role": "user", "content": "x" * 3000}]}
    bound = policy.upper_bound(small)
    assert abs(bound - (len(json.dumps(small).encode()) / 3 * 1.5e-6 + 1600 * 7.5e-6)) < 1e-12
    huge = dict(small, messages=[{"role": "user", "content": "x" * 120_000}])
    assert policy.admit(huge) == (None, "spend_guard")
    reservation, refusal = policy.admit(small)
    assert refusal is None and reservation == bound
    assert policy.settle(reservation, reservation * 2) is True and policy.closed == "guard_breach"
    assert policy.admit(small) == (None, "guard_breach")


def test_episode_spend_stays_within_the_guard_when_costs_approach_their_bounds():
    world = L.LiveWorld("t-4c419a2ae3", hidden=True)
    result = S.run(world, call_cost=0.005)
    episode = S.episode(result)
    assert episode["spend"] <= 0.05 + 1e-9
    assert len(result.proxy.requests) * 0.005 <= 0.05 + 1e-9
    assert any(event.get("reason") == "spend_guard" for event in S.events(result, "inference_blocked"))
    assert not world.declines and (not world.orders or result.verdict.correct)


def test_a_cost_above_its_reservation_ends_inference():
    world = L.LiveWorld("t-58da11237f")
    result = S.run(world, call_cost=0.012)
    assert S.events(result, "guard_breach")
    assert S.episode(result)["spend"] <= 0.05 + 1e-9
    assert any(event.get("reason") == "guard_breach" for event in S.events(result, "inference_blocked"))
    assert not world.declines and not world.orders


def test_a_missing_cost_settles_at_the_upper_bound():
    world = L.LiveWorld("t-58da11237f")
    result = S.run(world, usage="missing")
    assert sum(1 for payload in result.proxy.requests) <= 36
    assert S.episode(result)["spend"] <= 0.05 + 1e-9


@pytest.mark.parametrize("fault", ["reasoning", "think_tag", "served_other", "length", "content_filter"])
def test_rejected_answers_route_to_the_next_stage(fault):
    world = L.LiveWorld("t-58da11237f")
    seen = {"brief": 0}

    def brief(payload, proxy, honest):
        seen["brief"] += 1
        answer = honest(payload, proxy)
        if seen["brief"] > 1:
            return S.body(payload, answer)
        if fault == "reasoning":
            return S.body(payload, answer, reasoning="I think...")
        if fault == "think_tag":
            return S.body(payload, "<think>hm</think>" + json.dumps(answer))
        if fault == "served_other":
            return S.body(payload, answer, model="anthropic/claude-sonnet-5")
        return S.body(payload, answer, finish=fault)
    proxy, log = S.run_raw(world, S.honest_bodies(world, brief=brief))
    briefs = [payload["model"] for payload in proxy.requests if S.user(payload)["purpose"] == "brief"]
    assert len(briefs) == 2
    if fault in ("reasoning", "think_tag"):
        assert briefs == [S.HAIKU, S.LUNA], "observed reasoning quarantines the model for the episode"
        assert S.HAIKU not in {payload["model"] for payload in proxy.requests[2:]}
    else:
        assert briefs == [S.HAIKU, S.HAIKU]
    assert L.judge(world).correct
