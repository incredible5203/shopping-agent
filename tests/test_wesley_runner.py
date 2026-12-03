"""Offline runner delivery, recovery, dependency and evidence boundaries."""
import copy
import json
from types import SimpleNamespace

import pytest

from test_mining_runtime import approval, episode, fresh_state, plan, record, runtime
from test_review_runner import ScriptedProxy, install, work


def run(monkeypatch, proxy, *, family="single_precision", data=None):
    install(monkeypatch, proxy)
    events = []
    result = runtime.run_episode(data or episode(), family, telemetry=events)
    return result, events


def test_repair_feedback_identifies_the_invalid_critical_field(monkeypatch):
    proxy = ScriptedProxy(lambda n, c: plan(money_unit=None) if n == 1 else plan(work=[work()]), lambda n, c: {"observation": record(), "finished": True})
    result, events = run(monkeypatch, proxy)
    assert len(result) == 1 and len(proxy.planners) == 2
    feedback = " ".join(proxy.planners[1][0]["guard_feedback"]).casefold()
    assert "money" in feedback and "unit" in feedback and "literal" in feedback
    assert any(e["event"] == "plan_repair" for e in events)


def test_bad_optional_labels_do_not_discard_valid_critical_plan(monkeypatch):
    proxy = ScriptedProxy(lambda n, c: plan(labels=None, work=[work()]), lambda n, c: {"observation": record(), "finished": True})
    result, _ = run(monkeypatch, proxy)
    assert len(result) == len(proxy.planners) == 1


def test_bad_optional_work_record_is_isolated_from_valid_plan(monkeypatch):
    proxy = ScriptedProxy(lambda n, c: plan(work=[{**work(), "benefit": None}, work()], labels=[{"id": "a", "label": "kind", "evidence_fields": None}]), lambda n, c: {"observation": record(), "finished": True})
    result, _ = run(monkeypatch, proxy)
    assert len(result) == len(proxy.planners) == 1


def test_initial_failure_gets_one_schema_derived_search_then_repairs(monkeypatch):
    proxy = ScriptedProxy(lambda n, c: plan(money_unit=None) if n < 3 else plan(work=[work()]), lambda n, c: {"observation": {"results": [record()], "total": 1} if n == 1 else record(), "finished": n == 2})
    data = episode()
    data["environment"]["policy_view"]["query"] = "Find a red item."
    result, _ = run(monkeypatch, proxy, data=data)
    assert [r["tool_call"]["function"]["name"] for r in result] == ["FindItems", "ReadItem"]
    assert proxy.environment_calls[0]["action"]["args"] == {"query": "Find a red item."}
    assert len(proxy.planners) == 3
    assert proxy.planners[-1][0]["terminal_blocked_until_refresh"] is True


def test_bootstrap_is_bounded_and_never_uses_an_invented_product_id(monkeypatch):
    proxy = ScriptedProxy(lambda n, c: plan(money_unit=None), lambda n, c: {"observation": {"results": [], "total": 0}, "finished": False})
    data = episode()
    data["environment"]["policy_view"]["query"] = "Find a red item."
    result, _ = run(monkeypatch, proxy, data=data)
    assert len(result) == len(proxy.environment_calls) == 1
    assert proxy.environment_calls[0]["action"]["name"] == "FindItems"
    assert len(proxy.planners) == 4


def test_procedural_request_cannot_bootstrap_around_missing_duties(monkeypatch):
    proxy = ScriptedProxy(lambda n, c: plan(money_unit=None), lambda n, c: pytest.fail("no safe procedural bootstrap"))
    result, _ = run(monkeypatch, proxy)
    assert result == [] and len(proxy.planners) == 2


@pytest.mark.parametrize("family,count", [("single_precision", 2), ("multi_optimizer", 3), ("mixed_adaptive", 4)])
def test_independent_optional_reads_keep_family_intervals(monkeypatch, family, count):
    data = episode()
    data["environment"]["policy_view"]["max_steps"] = 30
    def planner(n, context):
        done = 30-context["steps_left"]
        return plan(work=[{**work("FindItems", {"query": f"independent-{i}"}), "depends_on": {}} for i in range(done, 8)])
    proxy = ScriptedProxy(planner, lambda n, c: {"observation": {"results": [], "total": 0, "has_more": False}, "finished": n == 8})
    result, _ = run(monkeypatch, proxy, family=family, data=data)
    assert len(result) == 8 and len(proxy.planners) == count
    assert [c["action"]["args"]["query"] for c in proxy.environment_calls] == [f"independent-{i}" for i in range(8)]


def test_changed_candidate_invalidates_even_required_dependent_work(monkeypatch):
    stale = {**work("FindItems", {"query": "stale"}, required=True), "depends_on": {"candidates": [["a", ""]]}}
    proxy = ScriptedProxy(lambda n, c: plan(work=[work(required=True), stale]) if n == 1 else plan(work=[work("FindItems", {"query": "fresh"})]), lambda n, c: {"observation": record(), "finished": n == 2})
    result, _ = run(monkeypatch, proxy)
    assert len(result) == 2 and len(proxy.planners) == 2
    assert [c["action"]["name"] for c in proxy.environment_calls] == ["ReadItem", "FindItems"]
    assert proxy.environment_calls[-1]["action"]["args"] == {"query": "fresh"}


def test_independent_candidate_read_survives_unrelated_observation(monkeypatch):
    proxy = ScriptedProxy(lambda n, c: plan(work=[{**work(args={"id": i}), "depends_on": {"requirements": False, "cart": False}} for i in ("a", "b")]), lambda n, c: {"observation": record(id=c["action"]["args"]["id"]), "finished": n == 2})
    result, _ = run(monkeypatch, proxy)
    assert len(result) == 2 and len(proxy.planners) == 1
    assert [c["action"]["args"]["id"] for c in proxy.environment_calls] == ["a", "b"]


class VerboseProxy(ScriptedProxy):
    def __init__(self, replies):
        super().__init__(lambda n, c: plan(work=[work()]), lambda n, c: pytest.fail("verbose transport required"))
        self.replies = list(replies)

    def post_verbose(self, path, *, json_data):
        if path == "/inference/chat/completions":
            return SimpleNamespace(data=super().post(path, json_data=json_data), error=None)
        assert path == "/environment/call"
        self.environment_calls.append(copy.deepcopy(json_data))
        return self.replies.pop(0)


def test_lost_committed_response_recovers_same_envelope_and_ingests_once(monkeypatch):
    proxy = VerboseProxy([SimpleNamespace(data=None, error={"kind": "network", "status": None}), SimpleNamespace(data={"observation": record(), "finished": True, "step": 1, "replayed": True}, error=None)])
    observed = []
    original = runtime.LivePlan.observe
    def observe_once(self, *args, **kwargs):
        observed.append(args[3])
        return original(self, *args, **kwargs)
    monkeypatch.setattr(runtime.LivePlan, "observe", observe_once)
    result, _ = run(monkeypatch, proxy)
    assert len(result) == 1 and observed == [1]
    assert len(proxy.environment_calls) == 2
    assert proxy.environment_calls[0] == proxy.environment_calls[1]
    assert result[0]["environment_result"]["replayed"] is True


@pytest.mark.parametrize("status,body", [(409, {"detail": {"error": "invalid session"}}), (402, {"detail": {"error": "key exhausted"}}), (500, {"detail": {"environment_error": True, "error": "runtime quarantined"}})])
def test_permanent_delivery_errors_stop_without_new_action(monkeypatch, status, body):
    proxy = VerboseProxy([SimpleNamespace(data=None, error={"kind": "upstream", "status": status, "body": json.dumps(body)})])
    install(monkeypatch, proxy)
    with pytest.raises(RuntimeError, match="permanently"):
        runtime.run_episode(episode(), telemetry=[])
    assert len(proxy.environment_calls) == 1


def test_wrong_returned_step_never_advances_or_retries_as_another_action(monkeypatch):
    proxy = VerboseProxy([SimpleNamespace(data={"observation": record(), "finished": True, "step": 2}, error=None)])
    install(monkeypatch, proxy)
    with pytest.raises(RuntimeError, match="outstanding envelope"):
        runtime.run_episode(episode(), telemetry=[])
    assert len(proxy.environment_calls) == 1


@pytest.mark.parametrize("step", [True, 1.0, "1"])
def test_returned_step_must_be_an_exact_integer(monkeypatch, step):
    proxy = VerboseProxy([SimpleNamespace(data={"observation": record(), "finished": True, "step": step}, error=None)])
    install(monkeypatch, proxy)
    with pytest.raises(RuntimeError, match="outstanding envelope"):
        runtime.run_episode(episode(), telemetry=[])
    assert len(proxy.environment_calls) == 1


def test_unresolved_delivery_stops_after_three_identical_attempts(monkeypatch):
    proxy = VerboseProxy([SimpleNamespace(data=None, error={"kind": "network", "status": None}) for _ in range(3)])
    install(monkeypatch, proxy)
    with pytest.raises(RuntimeError, match="bounded identical-envelope"):
        runtime.run_episode(episode(), telemetry=[])
    assert len(proxy.environment_calls) == 3
    assert all(c == proxy.environment_calls[0] for c in proxy.environment_calls)


def test_actor_outage_can_recover_through_replanning(monkeypatch):
    class Outage(ScriptedProxy):
        def post(self, path, *, json_data):
            if path == "/inference/chat/completions" and not json_data.get("response_format"):
                self.actors.append((None, copy.deepcopy(json_data)))
                return None
            return super().post(path, json_data=json_data)
    proxy = Outage(lambda n, c: plan() if n == 1 else plan(work=[work(required=True)]), lambda n, c: {"observation": record(), "finished": True})
    result, _ = run(monkeypatch, proxy)
    assert len(result) == 1 and len(proxy.actors) == 2 and len(proxy.planners) == 2


def test_actor_outage_has_a_finite_consecutive_recovery_limit(monkeypatch):
    class Outage(ScriptedProxy):
        def post(self, path, *, json_data):
            if path == "/inference/chat/completions" and not json_data.get("response_format"):
                self.actors.append((None, copy.deepcopy(json_data)))
                return None
            return super().post(path, json_data=json_data)
    proxy = Outage(lambda n, c: plan(), lambda n, c: pytest.fail("no actor action"))
    result, events = run(monkeypatch, proxy)
    assert result == [] and len(proxy.actors) == 6
    assert [e["consecutive_failures"] for e in events if e["event"] == "actor_recovery"] == [1, 2, 3]


def test_telemetry_records_accounting_without_raw_request_or_observation(monkeypatch):
    proxy = ScriptedProxy(lambda n, c: plan(work=[work()]), lambda n, c: {"observation": record(description="private-observation-marker"), "finished": True})
    data = episode()
    data["environment"]["policy_view"]["query"] += " private-request-marker"
    _, events = run(monkeypatch, proxy, data=data)
    text = json.dumps(events)
    assert "private-request-marker" not in text and "private-observation-marker" not in text
    assert any(e["event"] == "context" and e["token_count"] is None for e in events)
    assert any(e["event"] == "inference" and e["payload_bytes"] > 0 and e["elapsed_seconds"] >= 0 for e in events)
    assert events[-1]["outcome"] == "finished"


def test_oversized_essential_source_is_explicit_unresolved_not_silently_truncated(monkeypatch):
    proxy = ScriptedProxy(lambda n, c: pytest.fail("oversized essential evidence"), lambda n, c: pytest.fail("no safe action"))
    data = episode()
    data["environment"]["policy_view"]["opening"] = {"notice": "x" * 430000}
    result, events = run(monkeypatch, proxy, data=data)
    assert result == [] and not proxy.planners
    assert any(e["event"] == "context" and e["bytes"] > 420000 for e in events)
    assert events[-1]["outcome"] == "initial_plan_unresolved"


def test_persistent_pending_records_keep_their_actual_old_source_in_bounded_context(monkeypatch):
    actual_reply = {"value": "Actually blue, and perhaps 150 credits.", "details": "shopper-evidence-" * 6000}
    original_class = runtime.LivePlan

    class SeedPending(original_class):
        def observe(self, observation, name, args, step, role, catalog):
            super().observe(observation, name, args, step, role, catalog)
            if step == 1 and name == "AskShopper":
                # Both pending records derive from this actual response, not
                # invented source ids or a planner-provided observation.
                revision = {**self.requirements["requested-color"], "value": "blue", "source_id": "1", "quote": "blue"}
                self.apply({"requirements_complete": True, "requirements": [revision], "pending_revisions": [{"id": "requested-color", "source_id": "1", "quote": "blue"}], "budget": 150, "rule_updates": [{"field": "budget", "source_id": "1", "quote": "150"}]}, 1)

    monkeypatch.setattr(runtime, "LivePlan", SeedPending)

    def planner(n, context):
        done = 30-context["steps_left"]
        reads = [{**work("FindItems", {"query": f"independent-{i}"}, required=True), "depends_on": {"requirements": False, "cart": False}} for i in range(max(0, done-1), 11)]
        if n == 1:
            reads.insert(0, work("AskShopper", {"message": "Any additional needs?"}, required=True))
        # These arrays replace the original patch fields while the actual
        # pending ledgers must retain their unresolved response provenance.
        return plan(work=reads, rule_updates=[], requirement_updates=[], pending_revisions=[])

    def environment(n, call):
        if n == 1:
            assert call["action"]["name"] == "AskShopper"
            value = actual_reply
        else:
            value = {"results": [], "total": 0, "padding": "newer-observation-" * 6000}
        return {"observation": value, "finished": n == 12}

    proxy = ScriptedProxy(planner, environment)
    data = episode()
    data["environment"]["policy_view"]["max_steps"] = 30
    result, _ = run(monkeypatch, proxy, data=data)
    assert len(result) == 12
    context = proxy.planners[-1][0]
    assert 30-context["steps_left"] > 7  # More than six later actual reads.
    assert context["previous_plan"]["rule_updates"] == []
    assert context["previous_plan"]["pending_revisions"] == []
    pending = context["unresolved"]
    assert pending["requirements"]["requested-color"]["source_id"] == "1"
    assert pending["requirements"]["requested-color"]["quote"] == "blue"
    assert pending["request_rules"]["budget"]["source_id"] == "1"
    assert pending["request_rules"]["budget"]["value"] == 150
    assert "requested-color" in pending["field_bindings"]
    assert context["sources"]["1"]["role"] == "shopper"
    assert context["sources"]["1"]["value"] == actual_reply
    assert "1" not in context["omitted_source_ids"]
    assert "2" in context["omitted_source_ids"]
    assert len(json.dumps(context, ensure_ascii=False).encode()) <= 420000


@pytest.mark.parametrize("limit,allowed", [(1, False), (2, True)])
def test_opening_confirmation_preserves_actual_approval_allowance(limit, allowed):
    state = fresh_state(procedures=[approval()], questions_limit=limit)
    state.sources["opening"] = {"role": "environment", "kind": "opening", "value": {"request": "red"}}
    assert state.grounded({"source_id": "opening", "quote": "red"}) is False
    assert state.guard("AskShopper", {"message": "Does the opening describe your requirement?"}, steps_left=12)[0] is allowed
