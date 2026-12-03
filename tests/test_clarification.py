"""Offline question selection and source-grounded response regressions."""

import copy

import pytest

from test_mining_runtime import QUERY, TOOLS, approval, episode, install_proxy, observe, plan, record, requirement, runtime
from clarification import ClarificationLedger


def candidate(identifier, field, *, item="1", **changes):
    return {"id": identifier, "item": item, "field": field, "tool_name": "AskShopper", "args": {"message": "placeholder"}, "message_path": ["message"], **changes}


def question_state(*, procedures=(), **changes):
    state = runtime.LivePlan(QUERY + " The socketProfile worries me.", copy.deepcopy(TOOLS), "mixed_adaptive")
    state.apply(plan(procedures=list(procedures), candidate_items={"a": "1", "b": "1", "c": "1"}, **changes), 0)
    for step, identifier, attrs in [(1, "a", {"color": "red", "finish": "matte", "socketProfile": "type-a"}), (2, "b", {"color": "red", "finish": "satin"}), (3, "c", {"color": "red", "finish": "matte"})]:
        observe(state, record(id=identifier, attributes=attrs), args={"id": identifier}, step=step)
    return state


def queue_question(state, *, identifier="finish-question", field="finish", step=3):
    state.apply({"requirements_complete": True, "roles": plan()["roles"], "clarification_candidates": [candidate(identifier, field)]}, step)
    return next(task for task in state.work if task["kind"] == "question")


def answer_question(state, action, value, *, step=4):
    observe(state, {"value": value}, name=action["tool_name"], args=action["args"], step=step)


def result_patch(*, source_id="4", status="answered", quote="matte", requirement_ids=(), **changes):
    return {"requirements_complete": True, "roles": plan()["roles"], "clarification_results": [{"id": "finish-question", "source_id": source_id, "quote": quote, "status": status, "requirement_ids": list(requirement_ids)}], **changes}


def test_ledger_uses_exact_observed_keys_and_deduplicates_same_property():
    ledger = ClarificationLedger()
    assert ledger.register("guessed", "1", "body color", [{"bodyColor": "red"}]) is None
    original = ledger.register("actual", "1", "bodyColor", [{"bodyColor": "red"}, {"bodyColor": "blue"}])
    assert original.coverage == original.distinct == 2
    assert ledger.register("duplicate-id", "1", "bodyColor", [{"bodyColor": "green"}]) is None
    assert ledger.register("actual", "1", "bodyColor", [{"bodyColor": "red"}]) is original
    assert len(ledger.questions) == 1
    with pytest.raises(ValueError):
        ledger.register("actual", "other", "bodyColor", [{"bodyColor": "red"}])


def test_rare_grounded_hint_precedes_common_inventory_property():
    state = question_state()
    state.apply({"requirements_complete": True, "roles": plan()["roles"], "clarification_candidates": [candidate("common", "finish"), candidate("rare", "socketProfile", source_id="query", quote="socketProfile")]}, 3)
    ranked = state.clarifications.ranked()
    assert [(q.identifier, q.coverage, q.hinted) for q in ranked] == [("rare", 1, True), ("common", 3, False)]
    assert "socket profile" in state.work[0]["args"]["message"].casefold()
    assert set(state.requirements) == {"requested-color"}


@pytest.mark.parametrize("field", ["Finish", "currency"])
def test_runtime_rejects_unobserved_attribute_aliases_and_store_metadata(field):
    state = question_state()
    state.apply({"requirements_complete": True, "roles": plan()["roles"], "clarification_candidates": [candidate("unsupported", field, source_id="query", quote="red")]}, 3)
    assert state.work == []
    assert state.clarifications.summary() == []
    assert set(state.requirements) == {"requested-color"}


def test_item_fairness_follows_first_ask_before_inventory_frequency():
    ledger = ClarificationLedger()
    ledger.register("first", "item-a", "field-a", [{"field-a": "x"}])
    ledger.register("second-same-item", "item-a", "field-b", [{"field-b": "x"}, {"field-b": "y"}])
    ledger.register("other-item", "item-b", "field-c", [{"field-c": "only observed value"}])
    ledger.mark_asked("first")
    assert [q.identifier for q in ledger.ranked()] == ["other-item", "second-same-item"]
    ledger.record_response("first", "unhelpful", "actual-response-1")
    assert ledger.questions["first"].status == "unhelpful"
    assert ledger.questions["first"].status != "answered"


def test_compiled_question_is_queued_as_one_property_without_approval_tag():
    state = question_state(procedures=[approval()])
    task = queue_question(state)
    assert task["tool_name"] == "AskShopper" and task["required"] is False
    assert "finish" in task["args"]["message"]
    assert "socketProfile" not in task["args"]["message"]
    assert "color" not in task["args"]["message"]
    assert "procedure_id" not in task
    role = state.role(task["tool_name"], task["args"])
    assert role == {"tool": "AskShopper", "role": "message"}
    assert state.guard(task["tool_name"], task["args"], steps_left=12)[0] is True
    answer_question(state, task, "matte")
    assert "approval" not in state.procedure_attempts
    assert not state.engine.completed


def test_optional_question_cannot_consume_last_reserved_approval_question():
    state = question_state(procedures=[approval()])
    task = queue_question(state)
    state.questions_used = 2
    assert state.guard(task["tool_name"], task["args"], steps_left=12)[0] is False
    assert state.clarifications.questions["finish-question"].attempts == 0
    assert state.guard("AskShopper", {"message": "May I buy this exact cart?"}, steps_left=12)[0] is True


def test_compiled_question_is_an_actual_environment_action_after_sampled_products(monkeypatch):
    reads = [{"kind": "verify", "tool_name": "ReadItem", "args": {"id": identifier}} for identifier in ("a", "b")]
    compiled = plan(candidate_items={"a": "1", "b": "1"}, work=reads)
    proxy = install_proxy(monkeypatch, compiled, [
        {"observation": record(attributes={"color": "red", "finish": "matte"}), "finished": False},
        {"observation": record(id="b", attributes={"color": "red", "finish": "satin"}), "finished": False},
        {"observation": {"value": "matte"}, "finished": True},
    ])
    original_post = proxy.post

    def scripted_post(path, *, json_data):
        result = original_post(path, json_data=json_data)
        if path == "/environment/call":
            if len(proxy.environment_calls) == 1:
                # Reconfirm the second sample after the first actual result.
                proxy.compiled = plan(candidate_items={"a": "1", "b": "1"}, work=[reads[1], {"kind": "retrieve", "tool_name": "FindItems", "args": {"query": "red"}}])
            elif len(proxy.environment_calls) == 2:
                proxy.compiled = plan(candidate_items={"a": "1", "b": "1"}, clarification_candidates=[candidate("finish-question", "finish")])
        return result

    monkeypatch.setattr(proxy, "post", scripted_post)
    dialogue = runtime.run_episode(episode(), "mixed_adaptive")
    assert len(dialogue) == 3
    actions = [call["action"] for call in proxy.environment_calls]
    assert [action["name"] for action in actions] == ["ReadItem", "ReadItem", "AskShopper"]
    assert "finish" in actions[-1]["args"]["message"]
    assert "color" not in actions[-1]["args"]["message"]
    assert [call["step"] for call in proxy.environment_calls] == [1, 2, 3]
    assert len(proxy.inference_calls) == 3  # Initial plan and a refresh after each new sample.


def test_only_actual_response_and_new_same_field_requirement_marks_answered():
    state = question_state()
    task = queue_question(state)
    answer_question(state, task, "matte")
    new = requirement(id="finish-answer", field="finish", value="matte", source_id="4", quote="matte")
    state.apply(result_patch(requirement_ids=["finish-answer"], requirements=[new]), 4)
    question = state.clarifications.questions["finish-question"]
    assert question.status == "answered" and question.response_source == "4"
    assert state.requirements["finish-answer"] == new
    assert state.guard(task["tool_name"], task["args"], steps_left=12)[0] is False


@pytest.mark.parametrize("rewrite", [{"field": "texture"}, {"item": "other"}, {"source_id": "query", "quote": "red", "value": "red"}])
def test_unrelated_requirement_cannot_answer_a_different_property_question(rewrite):
    state = question_state()
    task = queue_question(state)
    answer_question(state, task, "matte")
    new = requirement(**{"id": "different-answer", "field": "finish", "value": "matte", "source_id": "4", "quote": "matte", **rewrite})
    state.apply(result_patch(requirement_ids=["different-answer"], requirements=[new]), 4)
    assert state.clarifications.questions["finish-question"].status == "awaiting_response"


def test_another_message_source_cannot_impersonate_question_response():
    state = question_state()
    task = queue_question(state)
    answer_question(state, task, "matte")
    observe(state, {"value": "matte"}, name="AskShopper", args={"message": "Unrelated question"}, step=5)
    new = requirement(id="different-message", field="finish", value="matte", source_id="5", quote="matte")
    state.apply(result_patch(source_id="5", requirement_ids=["different-message"], requirements=[new]), 5)
    assert state.clarifications.questions["finish-question"].status == "awaiting_response"


def test_ambiguous_response_retains_uncertainty_without_making_a_requirement():
    state = question_state()
    task = queue_question(state)
    answer_question(state, task, "I am not sure what that means.")
    state.apply(result_patch(status="unhelpful", quote="not sure"), 4)
    assert state.clarifications.questions["finish-question"].status == "unhelpful"
    assert set(state.requirements) == {"requested-color"}


def test_unresolved_requirement_value_cannot_turn_ambiguous_reply_into_answered():
    state = question_state()
    task = queue_question(state)
    answer_question(state, task, "I am not sure.")
    unresolved = requirement(id="unresolved-finish", field="finish", value=None, source_id="4", quote="not sure")
    state.apply(result_patch(quote="not sure", requirement_ids=["unresolved-finish"], requirements=[unresolved]), 4)
    assert state.clarifications.questions["finish-question"].status != "answered"


@pytest.mark.parametrize("attempt_drop", [False, True])
def test_no_preference_response_does_not_remove_existing_hard_requirement(attempt_drop):
    state = question_state()
    task = queue_question(state)
    answer_question(state, task, "I have no preference.")
    patch = result_patch(status="no_preference", quote="no preference")
    if attempt_drop:
        patch["drops"] = [{"id": "requested-color", "source_id": "4", "quote": "no preference"}]
    state.apply(patch, 4)
    assert state.clarifications.questions["finish-question"].status == "no_preference"
    assert state.requirements["requested-color"] == requirement()
