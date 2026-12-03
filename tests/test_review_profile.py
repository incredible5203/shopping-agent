"""Observed-label revisions and bounded, source-grounded question retries."""

import copy
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from clarification import ClarificationLedger
from profile_support import StoreProfile


def product(identifier="a", *, title="Observed item", **attributes):
    return {"id": identifier, "title": title, "attributes": attributes or {"observedForm": "round", "surfaceTone": "blue"}}


def opened(profile, record, *, source="ReadRecord"):
    profile.ingest(record, role="detail", source=source)


def test_label_needs_an_opened_record_and_exact_actual_evidence():
    profile = StoreProfile()
    record = product()
    profile.ingest(record, role="search")
    assert not profile.set_label("a", "inferred kind", ["observedForm"])
    opened(profile, record)
    for fields in [[], ["observed form"], ["seller"], ["currency"], ["id"]]:
        assert not profile.set_label("a", "inferred kind", fields)
    assert profile.set_label("a", "inferred kind", ["observedForm"])
    assert profile.products["a"].profile_evidence == {"observedForm": "round"}
    assert profile.summary()["labels"][0]["evidence_fields"] == ["observedForm"]


def test_identical_reopen_preserves_label_and_does_not_create_a_profile_revision():
    profile = StoreProfile()
    record = product()
    opened(profile, record)
    assert profile.set_label("a", "observed kind", ["observedForm"])
    version = profile.version
    for source in ["ReadRecord", "CompareRecords", "ReadRecord"]:
        opened(profile, copy.deepcopy(record), source=source)
        assert profile.version == version
        assert profile.products["a"].profile_label == "observed kind"
        assert profile.reprofile_remaining == 0
    assert profile.set_label("a", "observed kind", ["observedForm"])
    assert profile.version == version


def test_only_changed_supporting_facts_invalidate_an_existing_label():
    profile = StoreProfile()
    opened(profile, product())
    profile.set_label("a", "observed kind", ["observedForm"])
    opened(profile, product(surfaceTone="green", observedForm="round"))
    assert profile.products["a"].profile_label == "observed kind"
    assert profile.reprofile_remaining == 0
    opened(profile, product(surfaceTone="green", observedForm="angular"))
    assert profile.products["a"].profile_label == "unknown"
    assert profile.products["a"].profile_evidence == {}
    assert profile.reprofile_remaining == 2


def test_disappearing_support_is_unknown_and_title_evidence_is_explicit():
    profile = StoreProfile()
    opened(profile, product())
    profile.set_label("a", "observed kind", ["observedForm"])
    opened(profile, product(surfaceTone="blue"))
    assert profile.products["a"].profile_label == "unknown"
    assert profile.set_label("a", "title-derived kind", ["@title"])
    opened(profile, product(title="Changed observed item", surfaceTone="blue"))
    assert profile.products["a"].profile_label == "unknown"


def test_new_domain_is_detected_when_a_supported_label_is_installed():
    profile = StoreProfile()
    for identifier in ["a", "b", "c"]:
        opened(profile, product(identifier))
        assert profile.set_label(identifier, "group alpha", ["observedForm"])
    assert not profile.reprofile_remaining
    opened(profile, product("d", observedForm="angular"))
    assert not profile.reprofile_remaining
    assert profile.set_label("d", "group beta", ["observedForm"])
    assert profile.reprofile_remaining == 2
    assert profile._known_domains == {"group alpha", "group beta"}
    opened(profile, product("d", observedForm="angular"))
    assert profile.reprofile_remaining == 2
    for identifier in ["e", "f"]:
        opened(profile, product(identifier, observedForm="angular"))
        profile.set_label(identifier, "group beta", ["observedForm"])
    assert profile.reprofile_remaining == 0
    assert profile.summary()["catalog_type"] == "mixed"


@pytest.mark.parametrize("confidence", [True, -1, 2, float("nan"), float("inf")])
def test_invalid_confidence_cannot_create_a_known_domain(confidence):
    profile = StoreProfile()
    opened(profile, product())
    assert not profile.set_label("a", "unsupported certainty", ["observedForm"], confidence=confidence)
    assert not profile._known_domains


def test_low_confidence_stays_unknown_and_evidence_snapshots_are_independent():
    profile = StoreProfile()
    record = product(markers=["first"])
    opened(profile, record)
    assert profile.set_label("a", "provisional kind", ["markers"], confidence=.3)
    assert profile.summary()["domain_counts"] == {"unknown": 1}
    assert not profile._known_domains
    record["attributes"]["markers"].append("new")
    assert profile.products["a"].profile_evidence == {"markers": ["first"]}
    opened(profile, record)
    assert profile.products["a"].profile_label == "unknown"


def test_display_names_are_grounded_while_internal_keys_remain_exact():
    ledger = ClarificationLedger()
    question = ledger.register("q", "opaque-item-19", "handle_colour", [{"handle_colour": "blue"}], item_label="the carry bag", field_label="Handle colour", display_evidence=["Please find the carry bag."])
    assert question.item == "opaque-item-19" and question.field == "handle_colour"
    text = ledger.question_text("q")
    assert "the carry bag" in text and "Handle colour" in text
    assert "opaque-item-19" not in text and "handle_colour" not in text
    rejected = ledger.register("other", "opaque-item-20", "strapLength", [{"strapLength": 12}], item_label="invented wallet", field_label="unobserved capacity")
    assert rejected.item_label == rejected.field_label == ""
    assert "strap Length" in ledger.question_text("other")
    assert "opaque-item-20" not in ledger.question_text("other")


def test_one_explicit_retry_needs_the_actual_unhelpful_response():
    ledger = ClarificationLedger()
    ledger.register("q", "1", "surfaceTone", [{"surfaceTone": "blue"}])
    original = ledger.question_text("q")
    ledger.mark_asked("q")
    assert not ledger.can_ask("q")
    assert not ledger.allow_retry("q", "reply-1")
    ledger.record_response("q", "unhelpful", "reply-1")
    assert not ledger.ranked()
    assert not ledger.allow_retry("q", "unrelated-reply")
    assert ledger.allow_retry("q", "reply-1")
    assert ledger.can_ask("q") and ledger.ranked()[0].identifier == "q"
    assert ledger.question_text("q") != original
    ledger.mark_asked("q")
    ledger.record_response("q", "unhelpful", "reply-2")
    assert not ledger.allow_retry("q", "reply-2")
    assert not ledger.can_ask("q")
    with pytest.raises(ValueError):
        ledger.mark_asked("q")
    assert ledger.questions["q"].attempts == 2


@pytest.mark.parametrize("status", ["answered", "no_preference"])
def test_resolved_or_no_preference_questions_cannot_be_retried(status):
    ledger = ClarificationLedger()
    ledger.register("q", "1", "observedField", [{"observedField": False}])
    ledger.mark_asked("q")
    ledger.record_response("q", status, "reply")
    assert not ledger.allow_retry("q", "reply")


def test_only_optimizer_prioritizes_runtime_comparison_fields_after_hints():
    for family in ["single_precision", "mixed_adaptive", "multi_optimizer"]:
        ledger = ClarificationLedger(family)
        ledger.register("popular", "1", "observedA", [{"observedA": "x"}, {"observedA": "y"}])
        ledger.register("objective", "1", "observedB", [{"observedB": "x"}], comparison_related=True)
        assert ledger.ranked()[0].identifier == ("objective" if family == "multi_optimizer" else "popular")
        ledger.register("hint", "1", "observedC", [{"observedC": "x"}], hinted=True)
        assert ledger.ranked()[0].identifier == "hint"
