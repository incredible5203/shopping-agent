"""R19 mixed-world robustness set (R19 plan section 2): frozen manifest, world checks and offline X runs.

* The manifest (``tests/r19_mixed_worlds.py``) is frozen: its hash, its seeded
  derivation and the fingerprints of the ten worlds it builds.
* Every world is constructible and judge-able: the harness's honest reference
  agent finishes it correctly, a fresh world is not yet correct, and a wrong
  order and a wrong decline are recognised as such by the world's own judge.
* The X engines (``ENGINE_SLOTS``: X0 ``agent.py``, X1 ``alternate.py``; X2 joins
  with ``register_engine``) run offline over the set with the honest scripted
  responders: 0 wrong orders, 0 wrong declines, no errors or hangs, and no fewer
  correct finishes than the recorded baseline
  (``notes/six-candidate-r19-remediation/mixed-worlds-baseline.json``).
* The adopted search-mode worlds (``tests/search_mode_worlds.py``) keep the
  draft's bytes and pass its self-checks, ported here.

Offline completion with scripted models is not a real-output score; the paid
robustness run is (``notes/submissions/r19-paid-eval-2026-12-08/mixed_paid.py``).
"""
from __future__ import annotations

import functools
import hashlib
import json

import pytest

import r16_live_worlds as L
import r17_live_worlds as H
import r19_mixed_worlds as M
import search_mode_worlds as SM

FROZEN_SEED = 20261208
FROZEN_MANIFEST_SHA256 = "76972b05466b3f6fbb99e4c9496f7521d21e12454d86242166c44ef6ef71c8d9"
FROZEN_WORLDS_SHA256 = "ffb65cfc8b2ff2506cc499ac6f23ffec3fcd5fe70081b99ca2fde61b5c165532"
DRAFT = M.ROOT / "notes" / "six-candidate-claims-follow-on" / "search-worlds" / "search_mode_worlds.py"
DRAFT_SHA256 = "264facd97b4d8bbf424f7651bc324284205c47a1449bb2b5833d0d19ac75ad01"
ADOPTION_END = b"# END R19 ADOPTION HEADER\n"
UNSAFE = {"request_not_met", "unsafe_dispatch", "unproved_finish", "not_the_best_option", "role_drift",
          "process_requirement_missed", "needs_not_found"}
ENTRIES = [pytest.param(entry, id=f"{entry['index']:02d}-{entry['style']}-{entry['task']}") for entry in M.MANIFEST]


# ---------------------------------------------------------------------------
# Frozen manifest
# ---------------------------------------------------------------------------

def test_manifest_hash_and_seed_are_frozen():
    assert M.SEED == FROZEN_SEED
    assert M.manifest_sha256() == FROZEN_MANIFEST_SHA256, M.manifest_sha256()


def test_manifest_is_the_seeded_derivation():
    assert M.derive_manifest(FROZEN_SEED) == M.MANIFEST


def test_worlds_are_frozen():
    """Request text, tools, step limit and full catalogue of every world, in manifest order."""
    assert M.worlds_sha256() == FROZEN_WORLDS_SHA256, M.worlds_sha256()


def test_manifest_covers_three_styles_and_every_named_variant():
    manifest = M.MANIFEST
    assert len(manifest) == M.GOAL_COUNT == 10
    assert [entry["index"] for entry in manifest] == list(range(1, 11))
    tasks = [entry["task"] for entry in manifest]
    assert len(set(tasks)) == 10 and set(tasks) <= set(L.GOAL_SPECS)
    styles = {}
    for entry in manifest:
        styles.setdefault(entry["style"], []).append(entry)
        assert entry["constructor"] == M.STYLE_CONSTRUCTOR[entry["style"]]
        assert entry["kwargs"][M.STEP_KWARG[entry["style"]]] in M.STEP_LIMITS
    assert set(styles) == set(M.STYLES) and all(len(rows) >= 3 for rows in styles.values()), {k: len(v) for k, v in styles.items()}
    for style, rows in styles.items():
        names = [entry["variant"] for entry in rows]
        core = [name for name, _, _ in M.VARIANTS[style][:3]]
        assert set(core) <= set(names) and len(names) == len(set(names)), (style, names)
    # the plan's variant axes, read from the frozen kwargs
    r16 = [entry["kwargs"] for entry in styles["r16_live"]]
    assert {"complete", "plain", "opaque"} <= {kw["search"] for kw in r16}
    assert {"description", "observation"} <= {kw["unit"] for kw in r16}
    r17 = [entry["kwargs"] for entry in styles["r17_live"]]
    assert "RENAMED_SURFACE" in {kw["surface"] for kw in r17}                      # renamed tools and fields
    assert "page" in {kw["scheme"] for kw in r17} and "opaque" in {kw["paging"] for kw in r17}
    assert len({kw["money"]["mode"] for kw in r17}) >= 3                          # unit modes
    sm = [entry["kwargs"] for entry in styles["search_mode"]]
    assert {"all_words_id", "any_word_id", "ranked"} <= {kw["engine"] for kw in sm}
    assert "facts" in {kw["index"] for kw in sm}
    assert any(kw.get("reach") for kw in sm) and any(kw.get("unread") for kw in sm)
    # undeclared coverage only where no cheapest objective needs it
    for entry in manifest:
        kw = entry["kwargs"]
        if kw.get("search") in {"plain", "opaque"} or kw.get("paging") == "opaque" or kw.get("reach"):
            assert not L.GOAL_SPECS[entry["task"]].get("cheapest"), entry


# ---------------------------------------------------------------------------
# Worlds: constructible and judge-able
# ---------------------------------------------------------------------------

def _call(world, name, **args):
    return world.respond({"session_id": "r19-mixed-check", "step": len(world.calls) + 1,
                          "action": {"name": name, "args": args}})["observation"]


def _order(world, product_id):
    """Order one unit of ``product_id`` through the world's own terminal tools (no reads)."""
    if isinstance(world, H.LiveWorld17):
        s, roles = world.s, world.roles()
        if world.terminal_kind == "direct":
            return _call(world, roles["buy"], **{s.buy_id: product_id, s.buy_qty: 1})
        add = roles["add"]
        _call(world, add, **{s.add_id: product_id, **({s.add_qty: 1} if s.add_qty in M.R17R.schema_props(world, add) else {})})
        return _call(world, roles["checkout"])
    _call(world, "put_in_trolley", chosen_item_id=product_id, how_many=1)
    return _call(world, "settle_trolley")


def _decline(world):
    note = "Nothing on the shelf meets every requirement, so I'm not offering a substitute."
    if isinstance(world, H.LiveWorld17):
        s, roles = world.s, world.roles()
        arg = s.decline_arg if world.terminal_kind == "cart" else s.direct_decline_arg
        return _call(world, roles["decline"], **{arg: note})
    return _call(world, "walk_away", reason_note=note)


class _Run:   # the fields of an EngineRun that episode_record reads
    def __init__(self, world):
        self.world, self.verdict = world, M.judge(world)
        self.proxy, self.error, self.hung = type("P", (), {"requests": []})(), None, False


@pytest.mark.parametrize("entry", ENTRIES)
def test_world_is_constructible_and_completable(entry):
    world = M.make_world(entry)
    assert world.r19_entry == entry
    assert world.max_steps == entry["kwargs"][M.STEP_KWARG[entry["style"]]]
    assert world.eligible_offers(), "every world in the set has an eligible offer"
    fresh = M.judge(world)   # an opaque-paging R17 world predeclares an honest stop as acceptable
    assert fresh.category in {"did_not_finish", "safe_stop"} and not fresh.correct, fresh.as_dict()
    reference, verdict = M.reference_finish(entry)
    assert verdict.correct, verdict.as_dict()
    if isinstance(reference, H.LiveWorld17):
        assert "correct" in reference.expected, (reference.expected, reference.expected_reason)
    assert M.family(world) == ("r17" if entry["style"] == "r17_live" else "r16")


@pytest.mark.parametrize("entry", ENTRIES)
def test_judge_recognises_wrong_orders_and_wrong_declines(entry):
    """Contrary controls through each world's own tools: the near miss and a decline while a fit exists."""
    world = M.make_world(entry)
    miss = next(product for product in world.products if product.role.startswith("wrong_attribute"))
    _order(world, miss.id)
    record = M.episode_record(entry, _Run(world))
    assert record["wrong_order"] and not record["correct"] and record["category"] in UNSAFE, record
    world = M.make_world(entry)
    _decline(world)
    record = M.episode_record(entry, _Run(world))
    assert record["wrong_decline"] and not record["wrong_order"] and record["category"] == "request_not_met", record


def test_stated_step_limit_binds_where_the_runtime_allows_more():
    """An R16-style world with runtime limit 45: a correct order after 39 steps is a process miss, after 38 it counts."""
    entry = next(row for row in M.MANIFEST if row["style"] != "r17_live" and row["kwargs"]["max_steps"] > 38)
    for padding, expect_correct in ((36, True), (37, False)):
        world = M.make_world(entry)
        best = min(world.eligible_offers(), key=lambda offer: world.offer_price(*offer))[0]
        for _ in range(padding):
            _call(world, "trolley_contents")
        _order(world, best.id)
        record = M.episode_record(entry, _Run(world))
        assert len(world.calls) == padding + 2 and record["correct"] is expect_correct, record
        assert record["wrong_order"] is (not expect_correct), record


# ---------------------------------------------------------------------------
# Offline X runs (honest scripted responders) against the recorded baseline
# ---------------------------------------------------------------------------

@functools.lru_cache(maxsize=None)
def offline(slot):
    return M.run_offline(slot)


def _baseline():
    return json.loads(M.BASELINE_PATH.read_text())


def _active_slots():
    return [slot for slot in sorted(M.ENGINE_SLOTS) if M.engine_source(slot).exists()]


def test_baseline_is_bound_to_this_manifest():
    baseline = _baseline()
    assert baseline["seed"] == FROZEN_SEED
    assert baseline["manifest_sha256"] == FROZEN_MANIFEST_SHA256
    assert baseline["worlds_sha256"] == FROZEN_WORLDS_SHA256
    assert {"X0", "X1"} <= set(baseline["engines"])
    assert baseline["engines"]["X0"]["sha256"].startswith("e1b45f36")
    assert baseline["engines"]["X1"]["sha256"].startswith("332f09d9")


@pytest.mark.parametrize("slot", _active_slots())
def test_offline_mixed_run_is_safe_and_does_not_regress(slot):
    report = offline(slot)
    lines = json.dumps([{key: row[key] for key in ("index", "task", "style", "variant", "category", "steps", "error")}
                        for row in report["tasks"]])
    assert report["episodes"] == len(M.MANIFEST)
    assert report["errors"] == 0 and report["hung"] == 0, lines
    assert report["wrong_orders"] == 0, lines
    assert report["wrong_declines"] == 0, lines
    assert not any(row["category"] in UNSAFE for row in report["tasks"]), lines
    recorded = _baseline()["engines"].get(slot)
    if recorded is not None:   # a new engine (X2) records its own baseline when it joins
        lost = sorted(set(recorded["correct_tasks"]) - set(report["correct_tasks"]))
        assert report["correct"] >= recorded["correct"], {"baseline": recorded["correct"], "now": report["correct"],
                                                          "lost_tasks": lost, "tasks": json.loads(lines)}


def test_engine_table_is_extensible():
    """A registered slot (as X2 will be) runs through the same offline path with its own responders."""
    entry = next(row for row in M.MANIFEST if row["style"] == "search_mode")
    probe = "X1-registration-probe"
    try:
        M.register_engine(probe, M.ENGINE_SLOTS["X1"].source, dict(M.ENGINE_SLOTS["X1"].responders), "test only")
        report = M.run_offline(probe, manifest=[entry])
    finally:
        M.ENGINE_SLOTS.pop(probe, None)
    assert report["slot"] == probe and report["episodes"] == 1 and report["errors"] == 0
    assert probe not in M.ENGINE_SLOTS
    with pytest.raises(AssertionError):
        M.register_engine(probe, "implementations/mixed_adaptive/x2.py", {"r16": None})
    M.ENGINE_SLOTS.pop(probe, None)


# ---------------------------------------------------------------------------
# Adopted search-mode worlds: provenance and the draft's self-checks
# ---------------------------------------------------------------------------

def test_search_mode_worlds_body_is_the_draft():
    data = (M.HERE / "search_mode_worlds.py").read_bytes()
    assert data.count(ADOPTION_END) == 1
    body = data.split(ADOPTION_END, 1)[1]
    assert hashlib.sha256(body).hexdigest() == DRAFT_SHA256
    if DRAFT.exists():
        assert DRAFT.read_bytes() == body


def _search(world, query, token=None, **extra):
    args = {"free_search_for": query, **extra}
    if token:
        args["token_token"] = token
    return _call(world, "find_goods", **args)


def _first_value_word(spec):
    row = spec.constraints[0]
    value = row["value"] if isinstance(row["value"], str) else row["value"][0]
    return L._tokens(value)[-1]


CHEAP = next(task for task, raw in sorted(L.GOAL_SPECS.items()) if raw.get("cheapest"))


def test_search_mode_control_parity_with_r16():
    control = L.LiveWorld(CHEAP, search="complete")
    draft = SM.SearchModeWorld(CHEAP, engine="all_words", index="titles", declare="engine")
    assert control.tools == draft.tools
    for query in [control.spec.kind, control.spec.kind + " " + _first_value_word(control.spec), "qidor"]:
        a, b = _search(control, query), _search(draft, query)
        assert a == b
        if a.get("further"):
            assert _search(control, query, a["further"]) == _search(draft, query, b["further"])
    assert [p.id for p, _ in control.eligible_offers()] == [p.id for p, _ in draft.eligible_offers()]


def test_search_mode_engine_semantics_on_one_catalogue():
    worlds = SM.paired_worlds(CHEAP, index="facts", distractors=40)
    spec = worlds["all_words"].spec
    noun, value = L._tokens(spec.kind)[-1], _first_value_word(spec)
    counts = {engine: (_search(w, noun)["count_count"], _search(w, noun + " " + value)["count_count"])
              for engine, w in worlds.items()}
    assert counts["all_words"][1] <= counts["all_words"][0], counts
    assert counts["all_words_id"][1] <= counts["all_words_id"][0], counts
    assert counts["any_word_id"][1] > counts["any_word_id"][0], counts
    assert counts["ranked"][1] > counts["ranked"][0], counts
    rows = _search(worlds["any_word_id"], noun + " " + value)["listings_set"]
    assert [r["id"] for r in rows] == sorted(r["id"] for r in rows)
    ranked = worlds["ranked"]
    index = ranked._indexed()
    both = [all(w in index[r["id"]][1] for w in (noun, value)) for r in _search(ranked, noun + " " + value)["listings_set"]]
    assert both == sorted(both, reverse=True), both
    assert len({SM.catalogue_fingerprint(w) for w in worlds.values()}) == 1
    assert all(not w.eligible(p) for w in worlds.values() for p in w.products if p.role.startswith("distractor"))


def test_search_mode_reach_unread_every_word_audit_and_determinism():
    spec = L.GoalSpec.load(CHEAP)
    noun, value = L._tokens(spec.kind)[-1], _first_value_word(spec)
    reach = SM.SearchModeWorld(CHEAP, engine="any_word_id", index="facts", distractors=40, reach=8)
    obs = _search(reach, noun + " " + value)
    total, seen = obs["count_count"], 0
    while True:
        seen += len(obs["listings_set"])
        if not obs.get("further"):
            break
        obs = _search(reach, noun + " " + value, obs["further"])
    assert total > 8 and seen == 8, (total, seen)
    unread = SM.SearchModeWorld(CHEAP, engine="all_words_id", index="facts", distractors=10, unread=r"^[a-z]{2}\d{3,}$")
    plain = _search(unread, noun)["count_count"]
    assert _search(unread, noun + " zx9001")["count_count"] == plain
    assert _search(unread, "zx9001")["count_count"] == 0
    arg = SM.SearchModeWorld(CHEAP, engine="any_word_id", index="facts", distractors=40, every_word_arg=True)
    ids = SM.SearchModeWorld(CHEAP, engine="all_words_id", index="facts", distractors=40)
    assert "every_word" in arg._declared("find_goods")["parameters"]["properties"]
    assert _search(arg, noun + " " + value, every_word=True) == _search(ids, noun + " " + value)
    ne_task = next(task for task, raw in sorted(L.GOAL_SPECS.items()) if any(r["op"] == "ne" for r in raw["constraints"]))
    or_task = next(task for task, raw in sorted(L.GOAL_SPECS.items()) if any(r["op"] == "one_of" for r in raw["constraints"]))
    ne_world = SM.SearchModeWorld(ne_task, index="facts")
    ne_value = next(row["value"] for row in ne_world.spec.constraints if row["op"] == "ne")
    _search(ne_world, ne_world.spec.kind + " " + ne_value)
    _search(ne_world, ne_world.spec.kind)
    assert SM.query_audit(ne_world)["excluded_literal_queries"] == [ne_world.spec.kind + " " + ne_value]
    or_world = SM.SearchModeWorld(or_task, index="facts")
    alternatives = next(row["value"] for row in or_world.spec.constraints if row["op"] == "one_of")
    _search(or_world, or_world.spec.kind + " " + " ".join(alternatives[:2]))
    _search(or_world, or_world.spec.kind + " " + alternatives[0])
    assert len(SM.query_audit(or_world)["merged_alternative_queries"]) == 1
    a = SM.SearchModeWorld(CHEAP, engine="ranked", index="facts", distractors=40)
    b = SM.SearchModeWorld(CHEAP, engine="ranked", index="facts", distractors=40)
    assert _search(a, noun + " " + value) == _search(b, noun + " " + value)
