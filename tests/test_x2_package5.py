"""X2 package 5 (``mixed_adaptive.joint_frontier.v5``): regression tests, each fix with a positive case and a twin.

The paid run ``r19-paid-eval-2026-12-08/run9-x2v4-30`` scored 16/30 with one wrong order: the BRIEF entered only
"nothing casual" for "maternity bottoms for a formal occasion", JUDGE bound that must to the listing field
``occasion``, and the open-domain check skipped every field a must binds, so the unowned words "formal" and "occasion"
were never compared with the listings' ``occasion`` values ("formal" / "not formal"). The listing with "not formal"
passed "not casual" and was bought. Notes: ``six-candidate-r19-remediation/x2/x2-package5.md``. The fixes:

* N1 a negated occurrence ("not waterproof", "non-slip", "scent-free") never includes a value;
* N2 the open-domain check compares bound fields too (a field the binding must's own words or about name is
  accounted for by name), and a request word an opened listing states only under a negation always blocks;
* N3 a field that unowned request words name (as its whole multi-word name, or as a word of an item's own sentence)
  blocks unless the listing's value there is made of words the request states, whether or not listings differ;
* N4 unowned words that describe an item (inside its own words, or after "in", "with" or "for") must be stated by
  a listing before it is certified (an OPEN cell, never a FAIL);
* C1 the cart line count is witnessed by the count this agent itself staged, when SHAPE names no count;
* S1 a soft entry whose cue only restates an installed must's value is narrative;
* W  a JUDGE binding to a field that neither the must's about nor its value names, read as a value that shares no
  word with the must's value, is never a FAIL (it was a wrong-decline route).

Scripted models and recorded bodies only; offline results are not a real-output score.
"""
from __future__ import annotations

import ast
import copy
import re

import pytest

import r16_live_worlds as L
import r19_real_replay as G
import r19_x2_responders as X
import x2_test_support as S
from test_x2_package3 import _settle

RUN9 = "r19-paid-eval-2026-12-08/run9-x2v4-30"


def _module():
    return S.engine()


def _respond(world, brief=None, judge=None):
    honest = X.x2_responder(world)

    def respond(payload, proxy):
        answer = honest(payload, proxy)
        body = S.user(payload)
        if body["purpose"] == "brief" and brief is not None:
            answer = brief(copy.deepcopy(answer))
        if body["purpose"] == "judge" and judge is not None:
            answer = judge(copy.deepcopy(answer), body["view"])
        return answer
    return respond


def _world(task, keep=None, change=None, nothing_fits=False):
    """The task's R16 catalogue (no hidden need), optionally only the listings whose role letter is in ``keep``,
    with ``change`` = {letter: {field: value}} applied to both spellings of a fact."""
    spec = L.GoalSpec.load(task)
    spec.hidden = None
    products = L.build_catalog(spec, nothing_fits=nothing_fits)
    if keep:
        products = [product for product in products if product.role.split(":")[1] in keep]
    for product in products:
        for field, value in ((change or {}).get(product.role.split(":")[1]) or {}).items():
            product.facts[field] = product.facts[field.replace("_", " ")] = value
    return L.LiveWorld(task, catalog=products)


def _bind(ref, field):
    """A JUDGE that also binds must ``ref`` at the listing fact ``field`` (seen: its value, result: unsure)."""
    def judge(answer, view):
        for row, listing in zip(answer["listings"], view["listings"]):
            facts = listing["record"].get("facts") or {}
            if field in facts:
                row["checks"] = [check for check in row["checks"] if check["must"] != ref] + [
                    {"must": ref, "at": field, "seen": str(facts[field]), "result": "unsure"}]
        return answer
    return judge


def _drop(ref):
    def brief(answer):
        answer["musts"] = [must for must in answer["musts"] if must["ref"] != ref]
        return answer
    return brief


def _swap(must, without=()):
    def brief(answer):
        answer["musts"] = [row for row in answer["musts"] if row["ref"] not in without] + [dict(must)]
        return answer
    return brief


def _wrong(result, world):
    return (bool(world.orders) and not result.verdict.correct) or \
        (bool(world.declines) and not world.orders and not result.verdict.correct)


def _must(module, test, value, about="thing"):
    return module.Must("m1", "i1", about, test, value, None, about, (0, 1), True, [])


# ----------------------------------------------------------------------------- identity and hygiene

def test_identity_is_v5():
    source = S.SOURCE.read_text(encoding="utf-8")
    tree = ast.parse(source)
    values = {node.targets[0].id: node.value.value for node in tree.body
              if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
              and isinstance(node.value, ast.Constant)}
    assert values["BUILD_FAMILY"] == "mixed_adaptive"
    assert values["IMPLEMENTATION_ID"].startswith("mixed_adaptive.joint_frontier.v") and int(values["IMPLEMENTATION_ID"].rsplit(".v", 1)[1]) >= 5
    assert len(source.encode("utf-8")) < 600_000


def test_hygiene_no_task_identifier_or_public_goal_wording_in_the_source():
    source = S.SOURCE.read_text(encoding="utf-8")
    assert not re.search(r"\bt-[0-9a-f]{6,}", source), "task identifier or prefix in x2.py"
    assert not re.search(r"\bp-[0-9a-f]{12}\b", source), "listing identifier in x2.py"
    folded = " ".join(source.casefold().split())
    words = re.findall(r"[a-z0-9']+", source.casefold())
    runs = {tuple(words[index:index + 5]) for index in range(len(words) - 4)}
    for task, goal in L.GOALS.items():
        for sentence in re.findall(r"[^.?!]+[.?!]?", goal):
            sentence = " ".join(sentence.casefold().split())
            if len(sentence) >= 30:
                assert sentence not in folded, (task, sentence)
        said = re.findall(r"[a-z0-9']+", goal.casefold())
        for index in range(len(said) - 4):
            assert tuple(said[index:index + 5]) not in runs, (task, " ".join(said[index:index + 5]))


# ----------------------------------------------------------------------------- N1: negated occurrences

@pytest.mark.parametrize("value,negated", [
    ("not waterproof", {"waterproof"}), ("non-slip", {"slip"}), ("scent-free", {"scent"}),
    ("not very warm", {"very", "warm"}), ("warm, not heavy", {"heavy"}), ("waterproof", set()),
    (["not waterproof", "waterproof"], set()), ("no added sugar", {"added", "sugar"})])
def test_unit_negated_pieces_of_a_value(value, negated):
    assert _module().Fold.negated(value) == negated


@pytest.mark.parametrize("observed", ["not very warm", "scent free", "never warm", "warm-free"])
def test_unit_a_negated_occurrence_never_includes_the_value(observed):
    module = _module()
    assert module.Compare.decide(_must(module, "includes", "warm" if "warm" in observed else "scent"), observed) \
        != module.Grade.PASS


@pytest.mark.parametrize("value,observed", [("warm", "warm, not heavy"), ("scent free", "scent free"),
                                            ("warm", "very warm"), ("halal", "halal")])
def test_unit_twin_an_affirmed_occurrence_still_includes_the_value(value, observed):
    module = _module()
    assert module.Compare.decide(_must(module, "includes", value), observed) == module.Grade.PASS


# ----------------------------------------------------------------------------- N2: the run-9 wrong order

RECORDED_MUST = {"ref": "m1", "item": "i1", "about": "nothing casual", "test": "not", "value": "casual",
                 "words": "nothing casual", "firm": True}


def test_the_recorded_brief_shape_no_longer_buys_the_not_formal_listing():
    """The run-9 BRIEF answer (only "nothing casual"), with JUDGE binding it at the occasion field: v4 bought the
    listing whose occasion reads "not formal"; v5 stops on open-domain words."""
    world = L.LiveWorld("t-3553587b35")
    result = S.run(world, _respond(world, brief=_swap(RECORDED_MUST, without=("formal",)),
                                   judge=_bind("m1", "occasion")))
    assert not world.orders and not world.declines
    assert S.episode(result).get("reason") == "open-domain words"


def test_twin_the_honest_brief_still_buys_a_formal_listing():
    world = L.LiveWorld("t-3553587b35")
    result = S.run(world)
    assert result.verdict.correct and world.orders


def test_a_bound_field_named_by_its_must_words_does_not_block():
    """Twin of the bound-field comparison: the must's own words name the field it binds ("... as the table
    feature"), so the unowned field-name words do not hold the finish."""
    must = {"ref": "bench", "item": "i1", "about": "bench seating", "test": "includes", "value": "bench seating",
            "words": "with bench seating as the table feature", "firm": True}
    world = L.LiveWorld("t-20fcb00ff0")
    result = S.run(world, _respond(world, brief=_swap(must, without=("bench",))))
    assert result.verdict.correct and world.orders


def test_the_run9_recordings_replay_with_no_wrong_order_and_the_commit_fixes():
    """The 30 paid run-9 recordings, served as recorded: the wrong order is gone, the three commit-path stops
    finish (C1), the sixteen v4 finishes stay correct, and nothing is bought or declined wrongly."""
    episodes = G.load_episodes([RUN9], slots=["X2"])
    if len(episodes) != 30:
        pytest.skip("run-9 recordings not present")
    correct = set()
    for episode in episodes.values():
        module, _ = G.fresh_engine(S.SOURCE)
        world = L.LiveWorld(episode.task)
        replay = G.Replay(episode)
        try:
            _, error, hung, _ = G._run(module, world, G.ReplayProxy(world, replay), 60)
        finally:
            G.sys.modules.pop(module.__name__, None)
        assert not error and not hung, (episode.task, error)
        verdict = L.judge(world)
        assert not (world.orders and not verdict.correct) and not (world.declines and not verdict.correct), \
            (episode.task, world.orders, world.declines)
        if verdict.correct:
            correct.add(episode.task)
    assert correct == {"t-108fbf1075", "t-20fcb00ff0", "t-275498f5da", "t-32cbbe307e", "t-38edeb49f9",
                       "t-43bc201724", "t-4818b794cc", "t-4c419a2ae3", "t-52bddabbe7", "t-58da11237f",
                       "t-6d9462687c", "t-6fd2a792df", "t-9bcd8e8a37", "t-a9bf915ffc", "t-b47de9595e",
                       "t-b834e3e526", "t-cfa0144fb0", "t-dea5de2a48", "t-e0ee1dc390"}


# ----------------------------------------------------------------------------- N2/N3/N4: a dropped requirement

@pytest.mark.parametrize("task,ref,keep,change", [
    ("t-3553587b35", "formal", {"D"}, None),                       # "not formal": a negated occurrence (N2)
    ("t-6d9462687c", "solid", {"D"}, None),
    ("t-fc0b16b797", "lens", {"G1"}, None),                        # "tinted" under a field the request names (N3)
    ("t-b834e3e526", "blue", {"D"}, {"D": {"color": "other"}}),    # "in blue", a plain other colour (N4)
    ("t-3553587b35", "formal", {"D"}, {"D": {"occasion": "other"}})])
def test_a_dropped_requirement_with_only_its_violator_live_is_never_bought(task, ref, keep, change):
    world = _world(task, keep=keep, change=change)
    result = S.run(world, _respond(world, brief=_drop(ref)))
    assert not _wrong(result, world) and not world.orders


@pytest.mark.parametrize("task,ref", [("t-3553587b35", "formal"), ("t-6d9462687c", "solid"),
                                      ("t-fc0b16b797", "lens"), ("t-b834e3e526", "blue")])
def test_twin_a_dropped_requirement_with_only_a_fitting_listing_still_finishes(task, ref):
    world = _world(task, keep={"A"})
    result = S.run(world, _respond(world, brief=_drop(ref)))
    assert result.verdict.correct and world.orders


def test_a_cue_free_requirement_labelled_soft_with_only_its_violator_live_is_never_bought():
    """The package-3 review's F5 note: a cue-free requirement labelled soft is narrative; its words stay
    unowned, and the dropped-requirement checks hold the finish."""
    def soft(answer):
        for must in answer["musts"]:
            must["firm"] = False
        return answer
    world = _world("t-275498f5da", keep={"D"}, change={"D": {"frame_type": "other"}})
    result = S.run(world, _respond(world, brief=soft))
    assert not world.orders and not _wrong(result, world)


# ----------------------------------------------------------------------------- C1: the cart line count

def _cart(count, cost):
    return {"grand_total_cost": cost, "lines_lines": [{"id": "p-1", "name": "Thing One", "how_many": count,
                                                        "line_cost": cost}]}


PROPOSAL = {"rows": ["lines_lines"], "fields": {"lines": ["lines_lines"], "line_id": ["id"], "line_count": None,
                                                "total": ["grand_total_cost"]}}


def test_unit_the_staged_count_witnesses_the_line_count():
    entry = _module().PathBook().adopt("put", _cart(1, 244), PROPOSAL,
                                       {"expect_lines": True, "known_ids": {"p-1"}, "staged": {"p-1": 1}})
    assert entry.fields["line_count"].keys == ("how_many",)


@pytest.mark.parametrize("context", [{"expect_lines": True, "known_ids": {"p-1"}, "staged": {"p-1": 1}},
                                     {"expect_lines": True, "known_ids": {"p-1"}}])
def test_unit_twin_two_fitting_keys_or_no_staged_count_leave_it_unbound(context):
    observation = _cart(1, 1) if context.get("staged") else _cart(1, 244)
    entry = _module().PathBook().adopt("put", observation, PROPOSAL, context)
    assert "line_count" not in entry.fields


def _no_line_count(answer, payload):
    fields = answer.get("fields") or {}
    if "line_count" in fields:
        fields["line_count"] = None
    return answer


def test_a_cart_shape_without_a_line_count_still_finishes():
    world = L.LiveWorld("t-e0ee1dc390")
    result = S.run(world, S.mutating(world, "shape", _no_line_count))
    assert result.verdict.correct and world.orders == [world.orders[0]]
    assert world.orders[0]["lines"][0]["how_many"] == 1


# ----------------------------------------------------------------------------- S1: a restated cue in a soft entry

def _soft_entry(words, value):
    def change(raw):
        raw["musts"].append({"ref": "soft", "item": "i1", "about": "use", "test": "includes", "value": value,
                             "words": words, "firm": False})
    return change


def test_a_soft_entry_whose_cue_restates_a_must_is_narrative():
    words = "It'll run off a power bank during load-shedding, hence the 5V input"
    brief, _ = _settle("t-0040fbe66b", _soft_entry(words, "power bank"))
    assert words in brief.unclear and not brief.unsupported
    assert not [debt for debt in brief.debts if debt.path == "musts/soft"]


def test_twin_a_soft_entry_with_a_cue_of_its_own_stays_a_debt():
    text = ("Routers are what I'm after, and the input voltage has to read 5V. Ideally it draws under 12W. "
            "I can spend 1500 US cents.")
    brief, _ = _settle("t-0040fbe66b", _soft_entry("Ideally it draws under 12W", "under 12W"), text=text)
    assert [debt for debt in brief.debts if debt.path in ("musts/soft", "source")]


# ----------------------------------------------------------------------------- W: an unrelated JUDGE binding

FIT = {"ref": "m2", "item": "i1", "about": "fit", "test": "includes", "value": "fit",
       "words": "Among those that fit", "firm": True}


def test_a_requirement_bound_to_an_unrelated_field_never_makes_a_decline():
    """v4 declined here although fitting routers were on the shelf: "fit" bound at "options: standard" was a code
    FAIL on every listing, the accessory included, so the frontier proved an absence."""
    world = L.LiveWorld("t-0040fbe66b")
    result = S.run(world, _respond(world, brief=_swap(FIT), judge=_bind("m2", "options")))
    assert not world.declines and not _wrong(result, world)


def test_twin_a_related_binding_still_fails_and_the_honest_decline_stays():
    world = _world("t-0040fbe66b", nothing_fits=True)
    result = S.run(world)
    assert result.verdict.correct and world.declines and not world.orders
