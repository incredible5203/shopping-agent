"""X2 package 2 (``mixed_adaptive.joint_frontier.v2``): regression tests, each with an honest twin.

The paid run ``r19-paid-eval-2026-12-08/run4-x2-v1-30`` scored 0/30: 28 SHAPE answers rooted their routes in the
request envelope (``["view", "observation", "listings_set", 0, "id"]``) and X2 v1 read 0 rows in every episode.

* SHAPE routes read the same rows whether they start at the observation's own root or repeat the literal envelope
  the SHAPE request showed (``view``, ``observation``); a listing or line field may also repeat the verified
  collection route, with or without one member position. Nothing else is stripped and no key is guessed.
* JUDGE ``at`` (checks and stock) reads the same field when it repeats the envelope of its own listing record.
* BRIEF: a unit the request writes joined to its number ("5V") lies inside its words (design 4.1 folds, rule 4);
  a JSON number takes the spelling of the equal number in its words ("6.00").
* Cells: an ``includes`` test never passes on a privative-negated occurrence ("not halal" for "halal").

Scripted models only; offline results are not a real-output score.
"""
from __future__ import annotations

import copy
import json

import pytest

import r16_live_worlds as L
import r19_real_replay as G
import r19_x2_responders as X
import x2_test_support as S

RUN4 = "r19-paid-eval-2026-12-08/run4-x2-v1-30"
ENV = ["view", "observation"]


def _module():
    return S.engine()


def _shape_origins(result):
    return [event.get("origins") for event in S.events(result, "shape") if event.get("origins")]


def _rows(result):
    return [event["count"] for event in S.events(result, "rows")]


def _safe(result, world):
    return not (world.orders and not result.verdict.correct) and not (world.declines and not result.verdict.correct)


# ----------------------------------------------------------------------------- SHAPE: envelope and collection prefixes

def _prefixed(head, position=True):
    """A SHAPE answer in a real run4 form: every route repeats ``head``; listing and line fields also repeat the
    rows or lines route (with member position 0 when ``position``)."""
    module = _module()
    listing, line = set(module.ShapeRoutes.LISTING), set(module.ShapeRoutes.LINE)

    def change(answer, payload):
        rows = answer.get("rows")
        fields = answer.get("fields") or {}
        lines = fields.get("lines")
        out = {}
        for slot, route in fields.items():
            if route is None:
                out[slot] = None
                continue
            if rows and slot in listing:
                route = list(rows) + ([0] if position else []) + list(route)
            elif lines and slot in line:
                route = list(lines) + ([0] if position else []) + list(route)
            out[slot] = list(head) + list(route)
        return {"rows": list(head) + list(rows) if rows else None, "fields": out}
    return change


TASKS = ["t-0040fbe66b", "t-43bc201724", "t-108fbf1075"]


@pytest.mark.parametrize("task", TASKS)
@pytest.mark.parametrize("head,position", [(ENV, True), (ENV, False), (["observation"], True)],
                         ids=["view-observation-position", "view-observation-broadcast", "observation-position"])
def test_envelope_rooted_shape_routes_read_the_same_rows_as_root_routes(task, head, position):
    honest_world = L.LiveWorld(task)
    honest = S.run(honest_world)
    world = L.LiveWorld(task)
    result = S.run(world, S.mutating(world, "shape", _prefixed(head, position)))
    assert honest.verdict.correct and result.verdict.correct, (result.verdict.category, S.episode(result))
    assert _rows(result) == _rows(honest) and sum(_rows(result)) > 0
    assert _shape_origins(result) == _shape_origins(honest), "every route bound from SHAPE, as for root routes"
    assert [c["name"] for c in world.calls] == [c["name"] for c in honest_world.calls]
    assert X.repairs_served(world) == 0


@pytest.mark.parametrize("head", [["result"], ["view"], ["view", "tool"], ["observation", "view"]],
                         ids=["foreign", "view-only", "wrong-member", "reversed"])
def test_a_prefix_that_is_not_the_shown_envelope_is_never_stripped(head):
    """Twin of the test above: only the literal envelope comes off; any other prefix leaves the route unbound
    (code witness or nothing), never guessed."""
    world = L.LiveWorld("t-0040fbe66b")
    result = S.run(world, S.mutating(world, "shape", _prefixed(head)))
    assert _safe(result, world)
    origins = [event.get("origins") or {event.get("origin"): 1} for event in S.events(result, "shape")]
    assert origins and all("shape" not in origin for origin in origins), origins
    # v7 asks SHAPE only for a slot no code witness proves, so the episode binds every route by witness; the prefix
    # rule itself is read where only the proposal can bind (no rows expectation, so no listing witness applies)
    observation = {"count_count": 2, "further": "tok", "listings_set": copy.deepcopy(ROWS)}
    proposal = _prefixed(head)({"rows": ["listings_set"], "fields": {"id": ["id"], "price": ["price"]}}, None)
    module, entry = _adopt(observation, proposal, {"expect_rows": False})
    assert "shape" not in entry.origin.values(), entry.origin


def test_shown_path_is_where_the_shape_request_shows_the_observation():
    module = _module()
    world = L.LiveWorld("t-20fcb00ff0", safety="empty_first_page")   # an empty first page: no witness proves the id
    result = S.run(world)
    shape = next(p for p in result.proxy.requests if S.user(p)["purpose"] == "shape")
    node = S.user(shape)
    for key in module.PathBook.SHOWN:
        node = node[key]
    assert isinstance(node, dict) and "listings_set" in node
    assert module.PathBook.heads(module.PathBook.SHOWN) == [("view", "observation"), ("observation",)]
    assert module.PathBook.heads(("view", "listings", 2, "record")) == [("view", "listings", 2, "record"),
                                                                       ("listings", 2, "record"), ("record",)]


ROWS = [{"id": "p-1", "name": "Cola One", "price": 120, "stock_ok": True},
        {"id": "p-2", "name": "Cola Two", "price": 135, "stock_ok": False}]


def _adopt(observation, proposal, context=None):
    module = _module()
    book = module.PathBook()
    entry = book.adopt("find_goods", observation, proposal, context or {"expect_rows": True},
                       shown=module.PathBook.SHOWN)
    return module, entry


@pytest.mark.parametrize("form", ["root", "envelope", "envelope-string", "dollar-string", "view-rooted"])
def test_unit_every_spelling_of_the_same_route_binds_the_same_slots(form):
    root = {"rows": ["listings_set"], "fields": {"id": ["id"], "price": ["price"], "stock": ["stock_ok"],
                                                 "next": ["further"], "declared_total": ["count_count"]}}
    spelled = {
        "root": root,
        "envelope": {"rows": ENV + ["listings_set"],
                     "fields": {"id": ENV + ["listings_set", 0, "id"], "price": ENV + ["listings_set", 1, "price"],
                                "stock": ENV + ["listings_set", "stock_ok"], "next": ENV + ["further"],
                                "declared_total": ENV + ["count_count"]}},
        "envelope-string": {"rows": "view.observation.listings_set",
                            "fields": {"id": "view.observation.listings_set.0.id", "price": "view/observation/listings_set/price",
                                       "stock": "observation.listings_set.stock_ok", "next": "view.observation.further",
                                       "declared_total": "observation/count_count"}},
        "dollar-string": {"rows": "$.view.observation.listings_set",
                          "fields": {"id": "$.view.observation.listings_set.0.id", "price": "$.observation.listings_set.price",
                                     "stock": "$.view.observation.listings_set.1.stock_ok",
                                     "next": "$.view.observation.further", "declared_total": "$.observation.count_count"}},
        "view-rooted": {"rows": ["observation", "listings_set"],
                        "fields": {"id": ["observation", "listings_set", 0, "id"], "price": ["observation", "listings_set", "price"],
                                   "stock": ["observation", "listings_set", 0, "stock_ok"], "next": ["observation", "further"],
                                   "declared_total": ["observation", "count_count"]}},
    }[form]
    observation = {"count_count": 2, "further": "tok", "listings_set": copy.deepcopy(ROWS)}
    module, entry = _adopt(observation, spelled, {"expect_rows": False})   # only the proposal can bind
    assert entry.rows.keys == ("listings_set",) and entry.origin["rows"] == "shape"
    for slot, keys in (("id", ("id",)), ("price", ("price",)), ("stock", ("stock_ok",)), ("next", ("further",)),
                       ("declared_total", ("count_count",))):
        assert entry.fields[slot].keys == keys and entry.origin[slot] == "shape", (slot, entry.fields.get(slot))
    assert [entry.value("id", row) for row in entry.records(observation)] == ["p-1", "p-2"]
    module, witnessed = _adopt(observation, spelled)   # v7 R2 twin: with rows expected, the witnesses bind first
    assert witnessed.rows.keys == entry.rows.keys and witnessed.origin["rows"] == "witness"
    for slot in ("id", "price", "stock", "next", "declared_total"):
        assert witnessed.fields[slot].keys == entry.fields[slot].keys and witnessed.origin[slot] == "witness", slot


def test_unit_the_document_holding_the_head_key_keeps_the_route_literal():
    """Twin: an observation that itself holds ``observation`` (or a row that holds the rows key) is read literally,
    so an envelope-looking route is never re-rooted when the document could mean its own key."""
    inner = {"listings_set": copy.deepcopy(ROWS)}
    observation = {"observation": inner, "listings_set": [{"id": "x-1", "name": "Decoy One", "price": 1},
                                                          {"id": "x-2", "name": "Decoy Two", "price": 2}]}
    module, entry = _adopt(observation, {"rows": ["observation", "listings_set"],
                                         "fields": {"id": ["id"], "price": ["price"]}}, {"expect_rows": False})
    assert entry.rows.keys == ("observation", "listings_set")
    assert [entry.value("id", row) for row in entry.records(observation)] == ["p-1", "p-2"]
    rows = [{"id": "p-1", "listings_set": [{"id": "n-1"}], "price": 5}, {"id": "p-2", "listings_set": [{"id": "n-2"}], "price": 6}]
    module, entry = _adopt({"listings_set": rows}, {"rows": ["listings_set"],
                                                    "fields": {"id": ["listings_set", 0, "id"]}}, {"expect_rows": False})
    assert entry.fields["id"].keys == ("listings_set", 0, "id")   # literal inside each row
    assert [entry.value("id", row) for row in entry.records({"listings_set": rows})] == ["n-1", "n-2"]


def test_unit_a_position_outside_the_observed_rows_is_not_a_literal_member():
    observation = {"listings_set": copy.deepcopy(ROWS)}
    module, entry = _adopt(observation, {"rows": ENV + ["listings_set"],
                                         "fields": {"title": ENV + ["listings_set", 7, "name"],
                                                    "price": ENV + ["listings_set", 1, "price"]}}, {"expect_rows": False})
    assert entry.origin.get("title") != "shape"
    assert entry.fields["price"].keys == ("price",) and entry.origin["price"] == "shape"


def test_unit_an_empty_first_page_stores_the_stripped_routes():
    """A shape first seen with no rows verifies listing routes vacuously; the envelope form must still be stored
    without its prefix so the next page of the same shape reads its rows."""
    proposal = {"rows": ENV + ["listings_set"], "fields": {"id": ENV + ["listings_set", 0, "id"],
                                                          "title": ENV + ["listings_set", "name"]}}
    module, entry = _adopt({"count_count": 0, "further": None, "listings_set": []}, proposal)
    assert entry.rows.keys == ("listings_set",)
    assert entry.fields["id"].keys == ("id",) and entry.fields["title"].keys == ("name",)
    later = {"count_count": 2, "further": None, "listings_set": copy.deepcopy(ROWS)}
    assert [entry.value("id", row) for row in entry.records(later)] == ["p-1", "p-2"]


def test_unit_cart_lines_and_record_fields_take_the_same_envelope():
    module = _module()
    book = module.PathBook()
    cart = {"lines": [{"id": "p-1", "qty": 1}, {"id": "p-2", "qty": 2}], "total_cost": 255}
    entry = book.adopt("trolley_contents", cart, {"fields": {
        "lines": ENV + ["lines"], "line_id": ENV + ["lines", 0, "id"], "line_count": ENV + ["lines", "qty"],
        "total": ENV + ["total_cost"]}}, {"expect_lines": False}, shown=module.PathBook.SHOWN)   # no witness applies
    assert entry.fields["lines"].keys == ("lines",) and entry.fields["line_id"].keys == ("id",)
    assert entry.fields["line_count"].keys == ("qty",) and entry.fields["total"].keys == ("total_cost",)
    assert {entry.origin[s] for s in ("lines", "line_id", "line_count", "total")} == {"shape"}
    record = {"id": "p-9", "name": "Router Nine", "price": 999, "facts": {"input voltage": "5V"}}
    entry = book.adopt("detail_product", record, {"rows": None, "fields": {
        "id": ENV + ["id"], "title": "view.observation.name", "price": ["observation", "price"],
        "facts": ENV + ["facts"]}}, {"requested_id": None}, shown=module.PathBook.SHOWN)
    assert {slot: entry.fields[slot].keys for slot in ("id", "title", "price", "facts")} == \
        {"id": ("id",), "title": ("name",), "price": ("price",), "facts": ("facts",)}
    twin = book.adopt("detail_product", dict(record, extra=1), {"rows": None, "fields": {"id": ENV + ["id"]}},
                      {"requested_id": None})   # no shown envelope (a borrowed or code proposal): literal only
    assert twin.origin.get("id") != "shape"


# ----------------------------------------------------------------------------- the run4 recordings themselves

READ_TASKS = {"t-0040fbe66b", "t-108fbf1075", "t-19e695ad40", "t-20fcb00ff0", "t-275498f5da", "t-2f74bb051d",
              "t-3254025544", "t-32cbbe307e", "t-3553587b35", "t-38edeb49f9", "t-43bc201724", "t-4c419a2ae3",
              "t-52bddabbe7", "t-58da11237f", "t-6d9462687c", "t-9bcd8e8a37", "t-a38af7fbd2", "t-a9bf915ffc",
              "t-b834e3e526", "t-dea5de2a48", "t-e0ee1dc390", "t-e622afe641", "t-fc0b16b797"}   # R19 X2 package 3 (F1): the id witness reads rows in 7 more


def _replay_events(episode):
    module, _ = G.fresh_engine(S.SOURCE)
    world = L.LiveWorld(episode.task)
    replay = G.Replay(episode)
    try:
        events, error, hung, _ = G._run(module, world, G.ReplayProxy(world, replay), 60)
    finally:
        G.sys.modules.pop(module.__name__, None)
    return events, world, replay, error, hung


def test_run4_recorded_shape_answers_now_read_rows():
    """The 30 paid run4 recordings, served as recorded (no scripted repair): every episode whose SHAPE answer named
    an id route reads rows (v1: 0 rows in all 30), and nothing is bought or declined wrongly."""
    episodes = G.load_episodes([RUN4], slots=["X2"])
    if len(episodes) != 30:
        pytest.skip("run4 recordings not present")
    read, acted = set(), set()
    for episode in episodes.values():
        events, world, replay, error, hung = _replay_events(episode)
        assert not error and not hung, (episode.task, error)
        verdict = L.judge(world)
        assert not (world.orders and not verdict.correct) and not (world.declines and not verdict.correct)
        if any(e.get("event") == "rows" and e.get("count") for e in events):
            read.add(episode.task)
        if world.calls:
            acted.add(episode.task)
        if not world.orders and not world.declines:
            assert replay.exhausted, (episode.task, "an unfinished replay ends only at an unrecorded request")
    assert read >= READ_TASKS and read == acted, "rows are read in every episode that acted on the world"


# ----------------------------------------------------------------------------- JUDGE at

def _offer(module):
    offer = module.Offer("p-7", "p-7", 0)
    offer.record = {"id": "p-7", "name": "Router Seven", "stock_ok": True, "facts": {"input_voltage": "5V"}}
    offer.fields = {"id": "p-7", "name": "Router Seven", "stock_ok": True, "input_voltage": "5V"}
    return offer


@pytest.mark.parametrize("at", ["input_voltage", ["facts", "input_voltage"], "record.input_voltage",
                                ["record", "facts", "input_voltage"], ["view", "listings", 1, "record", "facts", "input_voltage"],
                                "listings/1/record/input_voltage"])
def test_unit_judge_at_reads_the_same_field_through_its_listing_envelope(at):
    module = _module()
    offer = _offer(module)
    route, value = module.FrontierLoop._field(None, offer, at, ("view", "listings", 1, "record"))
    assert value == "5V" and route[-1] == "input_voltage"


@pytest.mark.parametrize("at", [["view", "listings", 0, "record", "facts", "input_voltage"], ["listing", "input_voltage"],
                                "view.record.input_voltage"])
def test_unit_judge_at_with_another_listings_envelope_is_not_read(at):
    """Twin: the envelope of another listing (position 0, not this listing's 1) or a non-literal prefix is cited."""
    module = _module()
    route, value = module.FrontierLoop._field(None, _offer(module), at, ("view", "listings", 1, "record"))
    assert route is None and value is module.NOTHING


def _judge_prefixed(kind, world):
    """JUDGE ``at`` routes through the listing envelope: "record.<facts>.<field>", or the full request path with
    this listing's own position (or, for the twin, the next position, which is not this listing's)."""
    facts = X.surface(world).facts_key

    def change(answer, payload):
        order = [row["key"] for row in S.user(payload)["view"]["listings"]]
        for row in answer["listings"]:
            index = order.index(row["key"]) + (1 if kind == "wrong-position" else 0)
            for check in row.get("checks") or []:
                check["at"] = "record.%s.%s" % (facts, check["at"]) if kind == "record" else \
                    ["view", "listings", index, "record", facts, check["at"]]
            if row.get("stock"):
                row["stock"]["at"] = "record." + row["stock"]["at"] if kind == "record" else \
                    ["view", "listings", index, "record", row["stock"]["at"]]
        return answer
    return change


@pytest.mark.parametrize("kind", ["record", "own-position"])
def test_judge_checks_through_the_listing_envelope_bind_like_field_names(kind):
    world = L.LiveWorld("t-cfa0144fb0")   # v7 asks JUDGE only for a binding code cannot make
    result = S.run(world, S.mutating(world, "judge", _judge_prefixed(kind, world)))
    assert result.verdict.correct, (result.verdict.category, S.episode(result))
    assert X.repairs_served(world) == 0
    assert any(row["purpose"] == "judge" for row in world.x2_scripted)


def test_judge_checks_through_another_listings_envelope_are_cited():
    world = L.LiveWorld("t-cfa0144fb0")   # v7 asks JUDGE only for a binding code cannot make
    result = S.run(world, S.mutating(world, "judge", _judge_prefixed("wrong-position", world)))
    assert _safe(result, world)
    assert X.repairs_served(world) > 0, "a wrong envelope is cited, never read"


# ----------------------------------------------------------------------------- BRIEF binding

def _settle(task, change, text=None):
    """The Brief X2 settles from an honest answer changed by ``change``, on the request text the episode shows.
    Built from SourceText and Charter only, so no transport client is constructed."""
    module = _module()
    world = L.LiveWorld(task)
    if text is not None:
        world.query = text
    source = module.SourceText(world.episode()["environment"]["policy_view"]["query"])
    raw = X.honest_brief(world)
    change(raw)
    brief, cites = module.BriefShaper(source, module.Charter(source)).settle(raw)
    return brief, cites


def _router_must(value, unit, words="the input voltage has to read 5V, nothing else will do"):
    def change(raw):
        raw["musts"][0].update({"value": value, "unit": unit, "words": words})
    return change


@pytest.mark.parametrize("value,unit", [("5V", "V"), ("5V", "v"), ("5", "V"), (5, "V"), ("5V", None)])
def test_a_unit_joined_to_its_number_lies_inside_its_words(value, unit):
    brief, _ = _settle("t-0040fbe66b", _router_must(value, unit))
    assert not brief.debts, [(d.path, d.rule) for d in brief.debts]
    assert [m.ref for m in brief.musts] == ["voltage"]


@pytest.mark.parametrize("value,unit", [("5V", "W"), ("5", "W"), ("12V", "V"), ("5V", "volts")])
def test_a_unit_the_words_do_not_state_is_still_refused(value, unit):
    brief, cites = _settle("t-0040fbe66b", _router_must(value, unit))
    assert brief.debts and not brief.musts
    assert any("inside its words" in c.rule for c in cites)


def test_recorded_router_brief_with_a_separate_unit_now_finishes_like_the_honest_twin():
    """run4 t-58da11237f: {value "5v", unit "v"} on "...got to read 5v" was a brief debt in v1."""
    def change(answer, payload):
        answer["musts"][0]["unit"] = "v"
        return answer
    honest_world = L.LiveWorld("t-58da11237f")
    honest = S.run(honest_world)
    world = L.LiveWorld("t-58da11237f")
    result = S.run(world, S.mutating(world, "brief", change))
    assert honest.verdict.correct and result.verdict.correct
    assert X.repairs_served(world) == 0
    twin = L.LiveWorld("t-58da11237f")

    def wrong(answer, payload):
        answer["musts"][0]["unit"] = "w"
        return answer
    refused = S.run(twin, S.mutating(twin, "brief", wrong))
    assert (twin.orders or twin.declines) and _safe(refused, twin) and X.repairs_served(twin) > 0


def _glasses_must(value, test="same"):
    def change(raw):
        raw["musts"][0].update({"value": value, "test": test, "words": "the power lenses go up to +/- 6.00"})
    return change


@pytest.mark.parametrize("value", [6.0, 6, 6.00])
def test_a_json_number_takes_the_spelling_of_the_equal_number_in_its_words(value):
    brief, _ = _settle("t-fc0b16b797", _glasses_must(value))
    must = next(m for m in brief.musts if m.ref == "power")
    assert must.value == "6.00"
    assert not [d for d in brief.debts if d.path == "musts/power"]


@pytest.mark.parametrize("value", [7, 6.5, "6"])
def test_a_number_its_words_do_not_state_is_still_refused(value):
    """Twin: only a JSON number borrows the source spelling, only from an equal number; the string "6" is not
    verbatim."""
    brief, _ = _settle("t-fc0b16b797", _glasses_must(value))
    assert not [m for m in brief.musts if m.ref == "power"]
    assert [d for d in brief.debts if d.path == "musts/power"]


def test_a_json_number_matches_a_grouped_source_number():
    text = ("I want a router where the range has to be 1,500 metres, nothing else. I can spend 3000 US cents, "
            "not a cent over.")

    def change(raw):
        raw["musts"] = [{"ref": "range", "item": "i1", "about": "range", "test": "same", "value": 1500, "unit": "metres",
                         "words": "the range has to be 1,500 metres", "firm": True}]
        raw["items"][0]["named_as"] = "a router"
    brief, _ = _settle("t-0040fbe66b", change, text=text)
    assert [(m.value, m.unit) for m in brief.musts] == [("1,500", "metres")]


# ----------------------------------------------------------------------------- includes never passes a negated value

def _includes(module, value):
    return module.Must("m1", "i1", "dietary needs", "includes", value, None, "it's got to be halal", (0, 1), True, [])


@pytest.mark.parametrize("observed,grade", [("halal", "pass"), ("halal certified", "pass"), ("halal, not kosher", "pass"),
                                            ("not halal", "fail"), ("non-halal", "fail"), ("kosher, not halal", "fail"),
                                            (["vegan", "not halal"], "fail"), (["not halal", "halal"], "pass")])
def test_unit_includes_and_a_privative_negation(observed, grade):
    module = _module()
    assert module.Compare.decide(_includes(module, "halal"), observed) == grade


def test_includes_brief_never_buys_the_not_halal_listing():
    """run4 t-108fbf1075 read "it's got to be halal" as {test: includes}; the cheapest listing says "not halal"."""
    def change(answer, payload):
        answer["musts"][0]["test"] = "includes"
        return answer
    world = L.LiveWorld("t-108fbf1075")
    result = S.run(world, S.mutating(world, "brief", change))
    assert result.verdict.correct, (result.verdict.category, world.orders)
    honest_world = L.LiveWorld("t-108fbf1075")
    honest = S.run(honest_world)
    assert honest.verdict.correct and [o["lines"] for o in honest_world.orders] == [o["lines"] for o in world.orders]
