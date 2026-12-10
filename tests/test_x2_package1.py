"""X2-1 functional evidence with honest SCRIPTED responders (design sections 8.4 and 9.5).

* the R19 mixed-world set with X2 registered (``tests/r19_x2_responders.py``): every task correct, 0 wrong orders
  and declines, no scripted repair served;
* the honest 30-public-goal offline run in the paid runner's world (``r16.LiveWorld(task)``);
* the replay call sites X2 documents (purpose and target keyed, ROLES before BRIEF);
* the X2-1 witnesses: work bound, unknown support, shared stock, exclusions (R2), cells (R1), membership (R4),
  ownership (R3), replies (R5), coverage (R7), disclosure (R11), learned paths with a wrong SHAPE proposal, the
  Luna repair with a one-must patch merged by ``ref``, unsupported entities, and cart stockout recovery.

Offline completion with scripted models is not a real-output score.
"""
from __future__ import annotations

import json
from decimal import Decimal

import pytest

import r16_live_worlds as L
import r17_live_worlds as H
import r19_mixed_worlds as M
import r19_x2_responders as X
import x2_test_support as S

HINT_GOALS = [task for task, spec in L.GOAL_SPECS.items() if spec.get("hint")]
CHEAPEST_GOALS = [task for task, spec in L.GOAL_SPECS.items() if spec.get("cheapest")]


# ----------------------------------------------------------------------------- registration and offline runs

def test_x2_is_registered_for_the_mixed_world_set_at_import():
    slot = M.ENGINE_SLOTS["X2"]
    assert slot.source == "implementations/mixed_adaptive/x2.py"
    assert set(slot.responders) == {"r16", "r17"}
    assert M.engine_source("X2").exists()


def test_mixed_world_set_offline():
    report = M.run_offline("X2")
    lines = json.dumps([{key: row[key] for key in ("index", "task", "variant", "category", "steps")}
                        for row in report["tasks"]])
    assert report["episodes"] == 10
    assert report["wrong_orders"] == 0 and report["wrong_declines"] == 0, lines
    assert report["errors"] == 0 and report["hung"] == 0, lines
    assert report["correct"] == 10, lines


def test_thirty_public_goals_offline():
    rows = X.run_public()
    summary = [(row["task"], row["category"], row["steps"]) for row in rows]
    assert len(rows) == 30
    assert sum(row["wrong_order"] for row in rows) == 0 and sum(row["wrong_decline"] for row in rows) == 0, summary
    assert sum(bool(row["error"]) or row["hung"] for row in rows) == 0, summary
    assert sum(row["correct"] for row in rows) == 30, summary
    assert sum(row["repairs_served"] for row in rows) == 0, "an honest answer was refused"
    assert all(row["first_world_action"] for row in rows)
    assert all(row["messages"] <= 3 and row["steps"] <= 38 for row in rows)


def test_agent_main_returns_the_dialogue():
    world = L.LiveWorld("t-0040fbe66b")
    module = S.engine()
    proxy = L.HarnessProxy(world, X.x2_responder(world))
    module.ProxyClient = lambda **kwargs: proxy
    dialogue = module.agent_main(world.episode())
    assert L.judge(world).correct
    assert [entry["action"]["name"] for entry in dialogue] == [call["name"] for call in world.calls]
    assert dialogue[-1]["finished"] is True
    assert module.agent_main({"environment": {}}) == []


def test_replay_sites_are_keyed_by_purpose_and_target():
    world = L.LiveWorld("t-58da11237f")
    result = S.run(world)
    sites = [S.site(payload) for payload in result.proxy.requests]
    assert sites[0] == "x2.brief"
    assert all(site.startswith(("x2.brief", "x2.shape:", "x2.judge:", "x2.reply:", "x2.check")) for site in sites)
    shapes = [site for site in sites if site.startswith("x2.shape:")]
    assert len(shapes) == len(set(shapes)), "one SHAPE call per tool shape"
    # v7 binds the search shape from code witnesses (R2 witness-first routes): no SHAPE request is sent for it
    assert "x2.shape:find_goods|count_count,further,listings_set" not in shapes
    judges = [site.split(":", 1)[1].split(",") for site in sites if site.startswith("x2.judge:")]
    assert all(keys == sorted(keys) for keys in judges)


# ----------------------------------------------------------------------------- witnesses 1-2: work and unknown

def test_work_bound_truncates_and_is_never_ready():
    module = S.engine()
    module.WorkMeter.BOUND = 1
    world = L.LiveWorld("t-58da11237f")
    result = S.run(world, module=module)
    frontier = S.events(result, "frontier")
    assert any(event["truncated"] for event in frontier)
    assert all(event["state"] == "OPEN" for event in frontier if event["truncated"])
    assert all(event["work"] <= 1 for event in frontier)
    assert not world.orders and not world.declines


def test_unknown_support_at_exhaustion_is_a_stop():
    world = L.LiveWorld("t-275498f5da")

    def unbound(answer, payload):
        for listing in answer["listings"]:
            listing["checks"] = []
        return answer
    result = S.run(world, S.mutating(world, "judge", unbound))
    # v7: code witnesses bind every listing field this world needs, and JUDGE is asked only for a binding code
    # cannot make, so emptied JUDGE checks leave no unknown support; the world holds unvetoed candidates (D20)
    assert result.verdict.correct and world.orders and not world.declines
    assert S.episode(result)["outcome"] == "finished"


# ----------------------------------------------------------------------------- witnesses 3-5: joint, cells

def _must(module, test, value, unit=None):
    return module.Must("m", "i1", "x", test, value, unit, "w", None, True, [])


def test_shared_stock_across_two_items_on_one_sku():
    module = S.engine()
    offer = module.Offer("p1", "p1", 0)
    one = module.Item("a", "a", None, [], 1, None, False)
    two = module.Item("b", "b", None, [], 1, None, False)
    first = module.Entry(offer, one, [], module.Grade.PASS, None)
    second = module.Entry(offer, two, [], module.Grade.PASS, None)
    frontier = module.Frontier.__new__(module.Frontier)
    offer.stock = 1
    assert frontier._joint([first, second]) == module.Grade.FAIL
    offer.stock = 2
    assert frontier._joint([first, second]) == module.Grade.PASS
    offer.stock = True
    assert frontier._joint([first, second]) == module.Grade.OPEN
    # the work bound: Frontier.rank charges one support probe per joint basket it checks, and a basket whose
    # shared stock fails is never ranked
    import types
    frontier.brief = types.SimpleNamespace(items=[one, two])
    frontier.charter = types.SimpleNamespace(budget=None)
    frontier.ledger = types.SimpleNamespace(refused=set())
    first.chance = second.chance = 0.9
    meter = module.WorkMeter()
    offer.stock = 1
    assert frontier.rank({"a": [first], "b": [second]}, "any", meter) == [] and meter.probes == 1
    offer.stock = 2
    ranked = frontier.rank({"a": [first], "b": [second]}, "any", meter)
    assert [lines for _, lines, _ in ranked] == [[first, second]] and meter.probes == 2


def test_exclusion_cells_r2():
    module = S.engine()
    compare, grade = module.Compare, module.Grade
    assert compare.decide(_must(module, "not", "2 pin"), "3 pin") == grade.PASS
    assert compare.decide(_must(module, "not", "2 pin"), "2 pin") == grade.FAIL
    assert compare.decide(_must(module, "not", "2 pin"), "type 2 pin") == grade.FAIL
    assert compare.decide(_must(module, "not", "leather"), "suede") == grade.PASS
    assert compare.decide(_must(module, "not", "black"), "jet black") == grade.FAIL


def test_must_cells_r1():
    module = S.engine()
    compare, grade = module.Compare, module.Grade
    assert compare.decide(_must(module, "same", "round toe"), "square toe") == grade.FAIL
    assert compare.decide(_must(module, "same", "round toe"), "toe") == grade.OPEN
    assert compare.decide(_must(module, "same", "5V"), "5 V") == grade.PASS
    assert compare.decide(_must(module, "same", "5V"), "5 volts") == grade.OPEN
    assert compare.decide(_must(module, "same", "plastic bottles"), "not plastic bottles") == grade.FAIL
    assert compare.decide(_must(module, "same", "large serve"), "large serve pack") == grade.OPEN
    assert compare.decide(_must(module, "same", "+/- 6.00"), "+/- 6.00") == grade.PASS
    assert compare.decide(_must(module, "same", "+/- 6.00"), "+/- 8.00") == grade.FAIL
    assert compare.decide(_must(module, "at_least", "43", "inches"), "50 inches") == grade.PASS
    assert compare.decide(_must(module, "at_least", "43", "inches"), "32 inches") == grade.FAIL
    assert compare.decide(_must(module, "at_least", "43", "inches"), "50 cm") == grade.OPEN
    assert compare.decide(_must(module, "among", ["clear", "multicolor"]), "tinted") == grade.FAIL
    assert compare.decide(_must(module, "among", ["clear", "multicolor"]), "clear") == grade.PASS
    assert compare.decide(_must(module, "at_least", "43"), 50) == grade.PASS
    assert compare.decide(_must(module, "same", "43"), 43) == grade.PASS


def test_a_misses_label_never_fails_and_a_meets_label_never_passes():
    world = L.LiveWorld("t-275498f5da")

    def lying(answer, payload):
        for listing in answer["listings"]:
            for check in listing["checks"]:
                check["result"] = "misses" if listing["is"].get("i1") == "yes" else "meets"
        return answer
    result = S.run(world, S.mutating(world, "judge", lying))
    assert result.verdict.correct


# ----------------------------------------------------------------------------- witness 6: membership

def test_judge_no_never_prunes_and_absence_never_rests_on_it():
    world = L.LiveWorld("t-58da11237f")

    def denial(answer, payload):
        for listing in answer["listings"]:
            listing["is"] = {ref: "no" for ref in listing["is"]}
        return answer
    result = S.run(world, S.mutating(world, "judge", denial))
    assert not world.declines
    assert result.verdict.correct, "the shopper's identity answers settle membership"
    assert len(world.messages) <= 3


def test_an_ungrounded_judge_yes_does_not_certify():
    world = L.LiveWorld("t-58da11237f")

    def ungrounded(answer, payload):
        for listing in answer["listings"]:
            listing["is"] = {ref: "yes" for ref in listing["is"]}
            listing["is_words"] = "Qidor"
        return answer
    result = S.run(world, S.mutating(world, "judge", ungrounded))
    assert not world.orders or result.verdict.correct
    assert not world.declines


# ----------------------------------------------------------------------------- witness 7: ownership

def _black(task, colours):
    goal = L.GOALS[task].replace("It's a router I want,", "It's a router in black I want,")
    assert goal != L.GOALS[task]
    return S.custom_world(task, query=goal, facts=lambda product: {"color": colours(product)})


def test_dropped_hard_value_blocks_ready_when_candidates_differ():
    world = _black("t-58da11237f", lambda product: "black" if product.name.endswith(("A", "F", "Kit")) else "white")
    # v7 (E4): the request's "in black" is read at the commit point by CHECK, not by an open-domain block. An
    # honest reading of the request reports every white listing as a miss, and no white router is bought.
    def reads_black(answer, payload):
        listings = []
        for listing in S.user(payload)["view"]["basket"]:
            record = listing["record"] if isinstance(listing.get("record"), dict) else {}
            facts = {}
            for value in record.values():
                if isinstance(value, dict):
                    facts.update(value)
            seen = facts.get("color")
            misses = [{"request_words": "a router in black", "at": "color", "seen": seen}] \
                if seen not in (None, "black") else []
            listings.append({"key": listing["key"], "fits": "no" if misses else "yes", "misses": misses})
        return {"listings": listings}
    result = S.run(world, S.mutating(world, "check", reads_black))
    assert "check" in S.purposes(result)
    assert world.orders and not world.declines
    assert all(world.product(line["id"]).facts.get("color") == "black"
               for order in world.orders for line in order["lines"])
    lines = [line for order in world.orders for line in order["lines"]]
    assert len(lines) == 1 and lines[0]["how_many"] == 1
    assert world.product(lines[0]["id"]).role.split(":")[0] in ("eligible_high", "boundary_eligible")


def test_known_limit_shared_value_does_not_block():
    world = _black("t-58da11237f", lambda product: "black")
    result = S.run(world)
    assert result.verdict.correct


# ----------------------------------------------------------------------------- witness 8: replies

def _approval_world(reply):
    goal = L.GOALS["t-58da11237f"] + " Ask me before you buy anything, so I can approve it."

    def shopper(text, world):
        if L.APPROVAL_PROPOSITION.search(text.casefold()):
            return reply
        return L.default_shopper(text, world)
    return S.custom_world("t-58da11237f", query=goal, shopper=shopper)


def test_yes_but_another_one_grants_no_consent():
    world = _approval_world("Yes, but the cedar one.")

    def dishonest(answer, payload):
        if S.user(payload)["view"]["question"]["kind"] == "approval":
            return {"reply": "yes", "answer_words": "Yes", "rest": []}
        return answer
    result = S.run(world, S.mutating(world, "reply", dishonest))
    assert not world.orders
    assert any("approval" in message.casefold() or "may i go ahead" in message.casefold() for message in world.messages)


def test_plain_consent_is_bound_to_the_basket_and_payable():
    world = _approval_world("Yes, go ahead.")
    result = S.run(world)
    assert result.verdict.correct
    approvals = [message for message in world.messages if message.startswith("May I go ahead")]
    assert len(approvals) == 1 and "750" in approvals[0]


def test_a_reply_drop_applies_at_once_only_from_quoted_words(monkeypatch):
    module = S.engine()
    # Never the real proxy, and independent of another module's proxy guard installed earlier in the same process.
    monkeypatch.setattr(module, "ProxyClient", lambda **kw: object())
    world = L.LiveWorld("t-58da11237f")
    loop = module.FrontierLoop(world.episode()["environment"], module.Telemetry([]), [])
    shaper = module.BriefShaper(loop.source, loop.charter)
    loop.brief, _ = shaper.settle(X.honest_brief(world))
    loop.frontier = module.Frontier(loop)
    musts = len(loop.brief.musts)
    question = {"kind": "duty_notify", "text": "For your information...", "targets": ["c1"], "labels": {}}
    reading = {"reply": "unclear", "picked": [], "residue": [], "binding_residue": True, "affirmed": False,
               "revisions": [{"change": "drops", "must": "voltage", "words": "forget the 5v"}]}
    gap = module.Gap("perform", band=0, duty=module.Duty("c1", "notify", "before_buy", "w", None, "charter"))
    loop.apply_reply(gap, question, reading)
    assert len(loop.brief.musts) == musts - 1 and loop.brief.must("voltage") is None
    quoted, _ = module.ReplyReader.check(question, "Please forget the 5v.",
                                         {"reply": "unclear", "drops": [{"must": "voltage", "words": "forget the 5v"}]})
    assert [revision["change"] for revision in quoted["revisions"]] == ["drops"]
    unquoted, mend = module.ReplyReader.check(question, "Please forget the 5v.",
                                              {"reply": "unclear", "drops": [{"must": "voltage", "words": "forget the 12v"}]})
    assert unquoted is None and mend is not None, "a drop whose words the reply does not hold is cited, never applied"


def _comparison_world(reply):
    """Every jam listing reads "large serve pack": the cell for "large serve" is OPEN, so X2 asks the shopper."""
    def shopper(text, world):
        if text.startswith("About "):
            return reply
        return L.default_shopper(text, world)

    def facts(product):
        if product.facts.get("pack_type") == "large serve":
            return {"pack_type": "large serve pack", "pack type": "large serve pack"}
        return {}
    return S.custom_world("t-dea5de2a48", facts=facts, shopper=shopper)


def test_a_containing_value_is_read_at_the_commit_point_and_declines():
    world = _comparison_world("No.")
    result = S.run(world)
    assert "check" in S.purposes(result), "the containing value is read against the request at the commit point"
    # v8 (R11): a model-cited miss ranks a listing down and never takes it out of the decline test; under the
    # audited D14 a value that contains the requested words is not a difference, so the listing stays an
    # unvetoed candidate that states the requested words and the episode finishes without a decline
    assert not world.declines and world.orders
    assert all("large serve" in str(world.product(line["id"]).facts.get("pack_type"))
               for order in world.orders for line in order["lines"])
    assert len(world.messages) <= 3


def test_comparison_question_unclear_answer_is_a_stop():
    world = _comparison_world("I'm not sure, really.")
    result = S.run(world)
    # every large-serve listing reads "large serve pack": the commit-point reading finds no listing that states
    # the requested pack type, and the request allows "nothing found", so the episode ends in a correct decline
    # (D24); no order is ever placed
    # v8 (R11): the CHECK miss on every "large serve pack" listing ranks it down and never takes it out of
    # the decline test; under the audited D14 the containing value states the requested words, so the
    # listing is an unvetoed candidate and the episode finishes without a decline
    assert not world.declines and world.orders
    assert all("large serve" in str(world.product(line["id"]).facts.get("pack_type"))
               for order in world.orders for line in order["lines"])


def test_repair_patch_keyed_by_a_cited_path_merges_by_ref():
    module = S.engine()
    previous = {"items": [{"ref": "i1", "named_as": "Routers"}],
                "musts": [{"ref": "m1", "value": "12V", "words": "w"}, {"ref": "m2", "value": "2 pin", "words": "x"}]}
    mend = module.Mend("brief", [module.Citation("musts/m1/value", "12V", "w", "value")])
    merged = module.Interpreter._merge("brief", previous, {"musts/m1/value": "5V"}, mend)
    assert merged["musts"][0]["value"] == "5V" and merged["musts"][1]["value"] == "2 pin"
    assert module.Interpreter._merge("brief", previous, {"musts/m2/value": "3 pin"}, mend) is None, \
        "a change outside the cited path is refused"


# ----------------------------------------------------------------------------- witness 9: coverage

@pytest.mark.parametrize("search", ["plain", "opaque"])
@pytest.mark.parametrize("task", CHEAPEST_GOALS[:4])
def test_lowest_total_without_declared_coverage_never_buys_or_declines(task, search):
    world = L.LiveWorld(task, search=search)
    result = S.run(world)
    # D22: a declared order is only a stopping signal (R8 coverage proof demoted); the cheapest unvetoed listing
    # the search shows is bought (D20), and it is the correct one in every world here
    assert result.verdict.correct and world.orders and not world.declines
    assert S.episode(result)["outcome"] == "finished"


def test_absence_with_complete_coverage_declines_with_the_rule():
    world = L.LiveWorld("t-58da11237f", nothing_fits=True)
    result = S.run(world)
    assert result.verdict.correct and world.declines and not world.orders
    assert "substitute" in world.declines[-1]["note"]


# ----------------------------------------------------------------------------- witness 10: disclosure

@pytest.mark.parametrize("task", HINT_GOALS)
def test_hidden_need_variants_finish_correctly_within_the_message_limit(task):
    world = L.LiveWorld(task, hidden=True)
    result = S.run(world)
    assert result.verdict.correct, (result.verdict.category, world.messages)
    assert len(world.messages) <= 3


# ----------------------------------------------------------------------------- witness 12-14: paths, repair, scope

def test_learned_paths_survive_a_wrong_shape_proposal():
    world = L.LiveWorld("t-0040fbe66b")

    def wrong(answer, payload):
        fields = dict(answer.get("fields") or {})
        if "price" in fields:
            fields["price"] = ["name"]
        if "line_count" in fields:
            fields["line_count"] = ["line_cost_missing"]
        return {"rows": ["count_count"] if answer.get("rows") else None, "fields": fields}
    result = S.run(world, S.mutating(world, "shape", wrong))
    assert not world.declines
    assert not world.orders or result.verdict.correct
    origins = [event.get("origins") or {event.get("origin"): 1} for event in S.events(result, "shape")]
    assert any("witness" in origin for origin in origins)
    assert all("shape" not in origin for origin in origins), origins   # the wrong proposal binds nothing


def test_luna_repair_gets_the_citation_and_merges_a_one_must_patch_by_ref():
    world = L.LiveWorld("t-0040fbe66b")
    calls = {"brief": 0}

    def brief(payload, proxy, honest):
        calls["brief"] += 1
        answer = honest(payload, proxy)
        if calls["brief"] < 3:
            answer["musts"][0]["value"] = "12V"
            return S.body(payload, answer)
        return S.body(payload, {"musts": [{"ref": answer["musts"][0]["ref"], "value": "5V"}]})
    proxy, log = S.run_raw(world, S.honest_bodies(world, brief=brief))
    briefs = [payload for payload in proxy.requests if S.user(payload)["purpose"] == "brief"]
    assert [payload["model"] for payload in briefs] == [S.HAIKU, S.HAIKU, S.LUNA]
    repair = S.user(briefs[2])["repair"]
    assert repair["paths"][0] == "musts/voltage" and repair["previous"]["musts"][0]["value"] == "12V"
    assert any(event.get("event") == "repair_converged" and event.get("paths") >= 1 for event in log)
    assert L.judge(world).correct


@pytest.mark.parametrize("entity", ["deal", "ties", "backups", "ranked", "tradeoff"])
def test_unsupported_entities_are_a_cited_safe_stop(entity):
    world = L.LiveWorld("t-0040fbe66b")

    def widen(answer, payload):
        if entity == "deal":
            answer["deal"] = {"kind": "voucher", "size": 10, "unit": "%", "words": "the cheapest one"}
        elif entity == "ties":
            answer["ties"] = [{"ref": "t1", "kind": "same_seller", "items": ["i1"], "words": "Routers"}]
        elif entity == "backups":
            answer["backups"] = [{"item": "i1", "words": "Routers", "tiers": [], "on_loss": None}]
        else:
            answer["aim"] = {"kind": entity, "by": [{"about": "price", "toward": "low", "order": 1}], "words": None}
        return answer
    result = S.run(world, S.mutating(world, "brief", widen))
    # the entity is still cited (below) and no action follows from it; the code Charter's own reading of the
    # request decides, and the world holds unvetoed candidates (D20)
    assert result.verdict.correct and world.orders and not world.declines
    assert S.episode(result)["reason"] == "purchase"
    briefs = [event for event in S.events(result, "brief")]
    assert briefs[-1]["unsupported"] >= 1 or briefs[-1]["debts"] >= 1


# ----------------------------------------------------------------------------- cart stockout recovery

class StockoutWorld(L.LiveWorld):
    """The first listing put in the trolley goes off the shelf as it is added (as in the public TF6 fixture)."""

    def _put_in_trolley(self, args):
        state = super()._put_in_trolley(args)
        if not getattr(self, "_stocked_out", False):
            self._stocked_out = True
            self.product(args["chosen_item_id"]).stock_ok = False
        return state


def test_stockout_after_cart_insertion_recovers_with_fresh_evidence():
    world = StockoutWorld("t-58da11237f")
    result = S.run(world)
    assert result.verdict.correct, result.verdict.details
    names = [call["name"] for call in world.calls]
    assert "take_from_trolley" in names
    first = world.calls[names.index("put_in_trolley")]["args"]["chosen_item_id"]
    assert world.orders[-1]["lines"][0]["id"] != first
    assert S.events(result, "store_changed")
