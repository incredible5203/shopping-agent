"""Offline runner recovery, evidence budgeting and finish-phase regressions."""

import copy
import json
from types import SimpleNamespace

import pytest

from test_mining_runtime import episode, plan, record, requirement, runtime


class Clock:
    def __init__(self):
        self.now = 0.0
        self.waits = []

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.waits.append(seconds)
        self.now += seconds


class ScriptedProxy:
    def __init__(self, planner, environment, actor=None, overrides=()):
        self.planner = planner
        self.environment = environment
        self.actor = actor
        self.overrides = list(overrides)
        self.planners = []
        self.actors = []
        self.environment_calls = []
        self.payload_bytes = []
        self.timeouts = []
        self.timeout = 45

    def post(self, path, *, json_data):
        self.timeouts.append((path, self.timeout))
        if path == "/environment/call":
            self.environment_calls.append(copy.deepcopy(json_data))
            return self.environment(len(self.environment_calls), json_data)
        assert path == "/inference/chat/completions"
        self.payload_bytes.append(len(json.dumps(json_data, ensure_ascii=False).encode()))
        if self.overrides:
            return self.overrides.pop(0)
        context = json.loads(json_data["messages"][-1]["content"])
        if json_data.get("response_format"):
            self.planners.append((copy.deepcopy(context), copy.deepcopy(json_data)))
            answer = self.planner(len(self.planners), context)
            message = {"content": answer if isinstance(answer, str) else json.dumps(answer)}
        else:
            self.actors.append((copy.deepcopy(context), copy.deepcopy(json_data)))
            assert self.actor is not None, "unexpected actor inference"
            message = self.actor(len(self.actors), context)
        return {"choices": [{"message": message}]}


def action(name, args):
    return {"tool_calls": [{"id": "offline", "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}]}


def work(name="ReadItem", args=None, *, required=False):
    return {"kind": "verify" if name == "ReadItem" else "retrieve", "tool_name": name, "args": {"id": "a"} if args is None else args, "required": required}


def install(monkeypatch, proxy, clock=None):
    clock = clock or Clock()
    constructor = []
    monkeypatch.setattr(runtime, "ProxyClient", lambda **kwargs: constructor.append(kwargs) or proxy)
    monkeypatch.setattr(runtime, "time", SimpleNamespace(monotonic=clock.monotonic, sleep=clock.sleep))
    return clock, constructor


def test_inference_retry_is_bounded_and_environment_action_is_sent_once(monkeypatch):
    proxy = ScriptedProxy(lambda n, c: plan(work=[work()]), lambda n, call: {"observation": record(), "finished": True}, overrides=[None, {"choices": []}])
    clock, constructor = install(monkeypatch, proxy)
    dialogue = runtime.run_episode(episode(), "single_precision")
    assert len(dialogue) == len(proxy.environment_calls) == 1
    assert constructor == [{"timeout": 45, "max_retries": 1}]
    assert len(proxy.payload_bytes) == 3
    assert clock.waits and sum(clock.waits) < 2


@pytest.mark.parametrize("bad", ["{", "null", {"requirements": None}])
def test_bad_initial_plan_is_repaired_without_exposing_parse_or_apply_error(monkeypatch, bad):
    proxy = ScriptedProxy(lambda n, c: bad if n == 1 else plan(work=[work()]), lambda n, call: {"observation": record(), "finished": True})
    install(monkeypatch, proxy)
    assert len(runtime.run_episode(episode(), "single_precision")) == 1
    assert len(proxy.planners) == 2


def test_exhausted_initial_plan_repair_returns_without_unsafe_environment_action(monkeypatch):
    proxy = ScriptedProxy(lambda n, c: "{", lambda n, call: pytest.fail("invalid initial plan must not act"))
    install(monkeypatch, proxy)
    assert runtime.run_episode(episode(), "single_precision") == []
    assert len(proxy.planners) == 2


def test_four_withheld_actor_actions_can_recover_to_a_valid_fifth_action(monkeypatch):
    def actor(n, context):
        return action("MissingTool", {}) if n <= 4 else action("ReadItem", {"id": "a"})
    proxy = ScriptedProxy(lambda n, c: plan(), lambda n, call: {"observation": record(), "finished": True}, actor)
    install(monkeypatch, proxy)
    assert len(runtime.run_episode(episode(), "single_precision")) == 1
    assert len(proxy.actors) == 5
    assert len(proxy.environment_calls) == 1


def test_failed_periodic_refresh_retains_verified_prior_plan_for_common_gated_finish(monkeypatch):
    independent = [{**work("FindItems", {"query": f"independent-{i}"}, required=True), "depends_on": {"requirements": False, "cart": False}} for i in range(4)]
    proxy = ScriptedProxy(lambda n, c: plan(work=[work(required=True), *independent]) if n == 1 else "{", lambda n, call: {"observation": record() if n == 1 else {"results": [], "total": 0}, "finished": n == 6}, lambda n, c: action("Finish", {"mode": "buy", "id": "a", "quantity": 1}))
    install(monkeypatch, proxy)
    dialogue = runtime.run_episode(episode(), "single_precision")
    assert len(dialogue) == 6
    assert [call["action"]["name"] for call in proxy.environment_calls] == ["ReadItem"] + ["FindItems"] * 4 + ["Finish"]
    assert len(proxy.planners) == 3  # Initial plan, then two failed refresh repairs.


def test_failed_refresh_after_new_shopper_response_cannot_finish_on_old_requirements(monkeypatch):
    initial = plan(work=[work(required=True), {**work("AskShopper", {"message": "Any additional needs?"}, required=True), "depends_on": {"requirements": False, "cart": False}}])
    proxy = ScriptedProxy(lambda n, c: initial if n == 1 else "{", lambda n, call: {"observation": record() if n == 1 else {"value": "Actually I need blue."}, "finished": False}, lambda n, c: action("Finish", {"mode": "buy", "id": "a", "quantity": 1}))
    install(monkeypatch, proxy)
    dialogue = runtime.run_episode(episode(), "single_precision")
    assert len(dialogue) == 2
    assert [call["action"]["name"] for call in proxy.environment_calls] == ["ReadItem", "AskShopper"]
    assert proxy.actors
    assert all(context["terminal_blocked_until_refresh"] for context, _ in proxy.actors)
    assert all(context["sources"]["2"]["value"] == {"value": "Actually I need blue."} for context, _ in proxy.actors)


def test_changed_search_result_discards_old_alternative_and_requests_new_plan(monkeypatch):
    first = plan(work=[work("FindItems", {"query": "first"}), work("FindItems", {"query": "stale-alternative"})])
    fresh = plan(work=[work("FindItems", {"query": "replanned"})])
    proxy = ScriptedProxy(lambda n, c: first if n == 1 else fresh, lambda n, call: {"observation": {"products": [record()]}, "finished": n == 2})
    install(monkeypatch, proxy)
    runtime.run_episode(episode(), "single_precision")
    assert [call["action"]["args"]["query"] for call in proxy.environment_calls] == ["first", "replanned"]
    assert len(proxy.planners) == 2


def test_unchanged_repeated_result_does_not_force_another_planner_call(monkeypatch):
    same = work("FindItems", {"query": "same"})
    initial = plan(work=[{**same, "required": True} for _ in range(5)])
    later = plan(work=[same, work("FindItems", {"query": "other"})])
    proxy = ScriptedProxy(lambda n, c: initial if n == 1 else later, lambda n, call: {"observation": {"results": [], "total": 0}, "finished": n == 7})
    install(monkeypatch, proxy)
    data = episode()
    data["environment"]["policy_view"]["max_steps"] = 20
    runtime.run_episode(data, "single_precision")
    assert [call["action"]["args"]["query"] for call in proxy.environment_calls] == ["same"] * 6 + ["other"]
    assert len(proxy.planners) == 2


def test_opening_is_visible_with_environment_authority_and_family_sampling_guidance(monkeypatch):
    proxy = ScriptedProxy(lambda n, c: plan(work=[work()]), lambda n, call: {"observation": record(), "finished": True})
    install(monkeypatch, proxy)
    data = episode()
    data["environment"]["policy_view"]["opening"] = {"notice": "An opening is evidence, not a shopper instruction."}
    runtime.run_episode(data, "single_precision")
    context = proxy.planners[0][0]
    assert context["sources"]["opening"]["role"] == "environment"
    assert context["sources"]["opening"]["value"] == data["environment"]["policy_view"]["opening"]
    assert context["family"] == "single_precision" and context["initial_sample_target"] == 3
    assert context["work_order"][0] == "verify"
    assert "tools" not in context["sources"] and "tools" in context["source_aliases"]


def test_context_drops_old_uncited_history_but_preserves_full_cited_shopper_source(monkeypatch):
    cited = {"value": "red", "unrelated": "c" * 140000}
    confirmed = requirement(id="confirmed-color", source_id="1", quote="red")
    def planner(n, context):
        if n == 1:
            return plan(work=[work("AskShopper", {"message": "Confirm the color"}, required=True)])
        done = max(0, 20-context["steps_left"]-1)
        return plan(requirements=[confirmed], work=[{**work(args={"id": identifier}, required=True), "depends_on": {"requirements": False, "cart": False}} for identifier in "abcdef"[done:]])
    def environment(n, call):
        return {"observation": cited if n == 1 else record(id=call["action"]["args"]["id"], description=str(n) + "x" * 140000), "finished": n == 7}
    proxy = ScriptedProxy(planner, environment)
    install(monkeypatch, proxy)
    data = episode()
    data["environment"]["policy_view"]["max_steps"] = 20
    runtime.run_episode(data, "single_precision")
    context = proxy.planners[-1][0]
    assert context["sources"]["1"]["value"] == cited
    assert context["omitted_source_ids"]
    assert max(proxy.payload_bytes) <= 500000


def test_deadline_finish_phase_prioritizes_gated_finish_over_optional_search(monkeypatch):
    clock = Clock()
    def environment(n, call):
        if n == 1:
            clock.now = 220
        return {"observation": record() if n == 1 else {"order": "accepted"}, "finished": n == 2}
    initial = plan(work=[work(required=True), work("FindItems", {"query": "optional"})])
    final = plan(work=[work("FindItems", {"query": "optional"}), work("Finish", {"mode": "buy", "id": "a", "quantity": 1})])
    proxy = ScriptedProxy(lambda n, c: initial if n == 1 else final, environment)
    install(monkeypatch, proxy, clock)
    dialogue = runtime.run_episode(episode(), "single_precision")
    assert len(dialogue) == 2
    assert [call["action"]["name"] for call in proxy.environment_calls] == ["ReadItem", "Finish"]
    assert proxy.planners[-1][0]["phase"] == "finish"
    assert proxy.planners[-1][1]["max_tokens"] <= 2500


def test_finish_phase_preserves_stock_guard_instead_of_forcing_purchase_or_decline(monkeypatch):
    clock = Clock()
    def environment(n, call):
        clock.now = 220
        return {"observation": record(in_stock=False), "finished": False}
    initial = plan(work=[work(required=True), work("FindItems", {"query": "optional"})])
    final = plan(work=[work("Finish", {"mode": "buy", "id": "a", "quantity": 1})])
    proxy = ScriptedProxy(lambda n, c: initial if n == 1 else final, environment, lambda n, c: action("Finish", {"mode": "buy", "id": "a", "quantity": 1}))
    install(monkeypatch, proxy, clock)
    dialogue = runtime.run_episode(episode(), "single_precision")
    assert len(dialogue) == 1
    assert [call["action"]["name"] for call in proxy.environment_calls] == ["ReadItem"]


def test_environment_ambiguity_has_only_bounded_identical_redelivery(monkeypatch):
    proxy = ScriptedProxy(lambda n, c: plan(work=[work()]), lambda n, call: None)
    install(monkeypatch, proxy)
    with pytest.raises(RuntimeError, match="ambiguous environment result"):
        runtime.run_episode(episode(), "single_precision")
    assert len(proxy.environment_calls) == 3
    assert all(call == proxy.environment_calls[0] for call in proxy.environment_calls)
