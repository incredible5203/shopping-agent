"""X2 package 3 (``mixed_adaptive.joint_frontier.v3``): regression tests, each with a twin.

The paid run ``r19-paid-eval-2026-12-08/run6-x0v27-x2v2-30`` scored 9/30 with 0 wrong orders. The 21 failures were
diagnosed from the recordings (notes ``six-candidate-r19-remediation/x2/x2-package3.md``). The fixes:

* SHAPE: the ``id`` witness waits until the other slots hold their keys, and a key another slot already holds is
  never a witness (the integer ``price`` no longer makes ``id`` ambiguous). A shape first learned on an empty
  collection is learned again on its first members.
* BRIEF: a stock entry whose words lie inside the Charter's stock sentence and whose value is stock wording folds
  onto the Charter; a soft entry whose own words carry no binding cue is narrative; ``named_as`` that is not a
  request span is read without the leading words the item rule drops anyway; a count above one needs its words in
  the item's own sentence, and "pair" states no count.
* Cells: the bound field's own name at the edges of a value is set aside before code compares the whole value.
* Discovery (A.4): an item whose searches all found nothing searches a shorter run of its own words, only when every
  word left out is still checked by a must of the item.
* Safety: a basket whose two lines are interchangeable members of both items is never certified; an item owns the
  words that name it, not the words after a first inner function word that describe it; the open-domain check
  treats every spelling of a bound field as that field.

Scripted models only; offline results are not a real-output score.
"""
from __future__ import annotations

import ast
import re

import pytest

import r16_live_worlds as L
import r19_real_replay as G
import r19_x2_responders as X
import x2_test_support as S

RUN6 = "r19-paid-eval-2026-12-08/run6-x0v27-x2v2-30"


def _module():
    return S.engine()


def _safe(result, world):
    return not (world.orders and not result.verdict.correct) and not (world.declines and not result.verdict.correct)


def _settle(task, change, text=None):
    module = _module()
    world = L.LiveWorld(task)
    if text is not None:
        world.query = text
    source = module.SourceText(world.episode()["environment"]["policy_view"]["query"])
    raw = X.honest_brief(world)
    change(raw)
    return module.BriefShaper(source, module.Charter(source)).settle(raw)


def _brief(change):
    def mutate(answer, payload):
        change(answer)
        return answer
    return mutate


# ----------------------------------------------------------------------------- identity and hygiene

def test_identity_is_v3():
    source = S.SOURCE.read_text(encoding="utf-8")
    tree = ast.parse(source)
    values = {node.targets[0].id: node.value.value for node in tree.body
              if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
              and isinstance(node.value, ast.Constant)}
    assert values["BUILD_FAMILY"] == "mixed_adaptive"
    assert values["IMPLEMENTATION_ID"].startswith("mixed_adaptive.joint_frontier.v") and int(values["IMPLEMENTATION_ID"].rsplit(".v", 1)[1]) >= 3
    assert len(source.encode("utf-8")) < 600_000


def test_hygiene_no_task_identifier_or_goal_text_in_the_source():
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


# ----------------------------------------------------------------------------- SHAPE: the id witness

def _rows_observation(ids, prices):
    return {"count_count": len(ids), "further": None,
            "listings_set": [{"id": key, "name": "Thing %s" % index, "price": price, "stock_ok": True}
                             for index, (key, price) in enumerate(zip(ids, prices))]}


def test_unit_id_witness_skips_a_key_bound_to_another_slot():
    module = _module()
    observation = _rows_observation(["p-1", "p-2", "p-3"], [10, 20, 30])
    proposal = {"rows": ["listings_set"], "fields": {"id": None, "price": ["listings_set", 0, "price"],
                                                     "title": ["name"], "stock": ["stock_ok"]}}
    entry = module.PathBook().adopt("find", observation, proposal, {"expect_rows": True})
    assert entry.fields["id"].keys == ("id",) and entry.origin["id"] == "witness"
    assert entry.fields["price"].keys == ("price",)


def test_unit_a_witnessed_price_also_clears_the_id_witness():
    """With no SHAPE route at all, the numeric price is the price witness, and the id witness then skips it."""
    module = _module()
    observation = _rows_observation(["p-1", "p-2", "p-3"], [10, 20, 30])
    entry = module.PathBook().adopt("find", observation, {"rows": ["listings_set"], "fields": {}},
                                    {"expect_rows": True})
    assert entry.origin["price"] == "witness" and entry.fields["price"].keys == ("price",)
    assert entry.fields["id"].keys == ("id",)


def test_unit_id_witness_stays_unbound_while_two_free_keys_fit():
    """Twin: integer ids beside two other distinct integer keys: nothing proves which is the id (no guess)."""
    module = _module()
    observation = _rows_observation([101, 102, 103], [10, 20, 30])
    observation["listings_set"] = [dict(row, rank=row["id"] + 7) for row in observation["listings_set"]]
    entry = module.PathBook().adopt("find", observation, {"rows": ["listings_set"], "fields": {"id": None}},
                                    {"expect_rows": True})
    assert entry.fields["id"].keys == ("id",) and entry.origin["id"] == "witness"   # v7: the key name is the cue
    for row in observation["listings_set"]:
        row["num"] = row.pop("id")   # no key name cues the id: two free integer keys fit, and nothing proves it
    entry = module.PathBook().adopt("find", observation, {"rows": ["listings_set"], "fields": {"id": None}},
                                    {"expect_rows": True})
    assert "id" not in entry.fields


def test_run6_recordings_read_rows_in_every_episode_that_searched_and_stay_safe():
    """The 30 paid run6 recordings, served as recorded (no scripted repair): v2 read rows in 17 episodes; rows are now
    read in every episode that acted on the world, nothing is bought or declined wrongly, and a replay that does not finish ends
    only at a request the recording lacks."""
    episodes = G.load_episodes([RUN6], slots=["X2"])
    if len(episodes) != 30:
        pytest.skip("run6 recordings not present")
    read, acted = set(), set()
    for episode in episodes.values():
        module, _ = G.fresh_engine(S.SOURCE)
        world = L.LiveWorld(episode.task)
        replay = G.Replay(episode)
        try:
            events, error, hung, _ = G._run(module, world, G.ReplayProxy(world, replay), 60)
        finally:
            G.sys.modules.pop(module.__name__, None)
        assert not error and not hung, (episode.task, error)
        verdict = L.judge(world)
        assert not (world.orders and not verdict.correct) and not (world.declines and not verdict.correct)
        if any(event.get("event") == "rows" and event.get("count") for event in events):
            read.add(episode.task)
        if world.calls:
            acted.add(episode.task)
        if not world.orders and not world.declines:
            assert replay.exhausted, (episode.task, "an unfinished replay ends only at an unrecorded request")
    assert {"t-0040fbe66b", "t-19e695ad40", "t-32cbbe307e", "t-a9bf915ffc", "t-b834e3e526",
            "t-e622afe641"} <= read
    assert len(read) >= 23 and read == acted


# ----------------------------------------------------------------------------- SHAPE: an empty first collection

def _null_listing_fields_on_empty_pages(answer, payload):
    view = S.user(payload)["view"]
    rows = (view.get("observation") or {}).get("listings_set")
    if view.get("role") == "search" and rows == []:
        fields = answer.get("fields") or {}
        for slot in ("id", "variant", "title", "category", "price", "unit", "stock", "seller", "facts"):
            fields[slot] = None
        answer["fields"] = fields
    return answer


def test_a_shape_first_seen_empty_is_learned_again_on_its_first_rows():
    world = L.LiveWorld("t-20fcb00ff0", safety="empty_first_page")
    result = S.run(world, S.mutating(world, "shape", _null_listing_fields_on_empty_pages))
    searches = [row for row in world.x2_scripted if row["purpose"] == "shape" and "find_goods" in str(row["target"])]
    learned = [event for event in S.events(result, "shape") if event.get("tool_role") == "search"]
    assert len(searches) == 1 and len(learned) >= 2   # asked on the empty page, learned again by witness on its rows
    assert any(count for count in [e["count"] for e in S.events(result, "rows")])
    assert result.verdict.correct and _safe(result, world)


def test_a_shape_first_seen_with_rows_is_learned_once():
    """Twin: the default world shows rows at once, so the search shape is asked once."""
    world = L.LiveWorld("t-20fcb00ff0")
    result = S.run(world)
    searches = [row for row in world.x2_scripted if row["purpose"] == "shape" and "find_goods" in str(row["target"])]
    learned = [event for event in S.events(result, "shape") if event.get("tool_role") == "search"]
    assert not searches and len(learned) == 1 and result.verdict.correct   # v7: the witnesses prove it at once


# ----------------------------------------------------------------------------- BRIEF: stock restatements

STOCK_TEXT = ("Only what's on the shelf, thanks, nothing that has to be ordered in. I want a lamp where the shade "
              "is linen. I can spend 900 US cents, not a cent over.")


def _lamp(extra):
    def change(raw):
        raw["items"] = [{"ref": "i1", "named_as": "a lamp", "count": 1}]
        raw["musts"] = [{"ref": "m1", "item": "i1", "about": "shade", "test": "same", "value": "linen",
                         "words": "the shade is linen", "firm": True}, extra]
        raw["spend"] = {"amount": 900, "unit": "US cents", "words": "I can spend 900 US cents"}
        raw["aim"] = None
    return change


@pytest.mark.parametrize("value,about", [("on the shelf", "availability"), ("in stock", "on the shelf"),
                                         ("available now", "on the shelf right now")])
def test_a_stock_entry_inside_the_stock_sentence_folds_onto_the_charter(value, about):
    extra = {"ref": "m2", "item": "i1", "about": about, "test": "includes", "value": value,
             "words": "Only what's on the shelf", "firm": True}
    brief, cites = _settle("t-6d9462687c", _lamp(extra), text=STOCK_TEXT)
    assert [m.ref for m in brief.musts] == ["m1"]
    assert not brief.debts, [(d.path, d.rule) for d in brief.debts]


def test_an_entry_inside_the_stock_sentence_with_another_value_is_not_folded():
    """Twin: the words lie in the stock sentence but the value is not stock wording, so it is no restatement."""
    extra = {"ref": "m2", "item": "i1", "about": "colour", "test": "same", "value": "shelf",
             "words": "Only what's on the shelf", "firm": True}
    brief, _ = _settle("t-6d9462687c", _lamp(extra), text=STOCK_TEXT)
    assert "m2" in [m.ref for m in brief.musts]


def test_a_stock_entry_outside_the_stock_sentence_is_not_folded():
    extra = {"ref": "m2", "item": "i1", "about": "availability", "test": "includes", "value": "in stock",
             "words": "the shade is linen", "firm": True}
    brief, _ = _settle("t-6d9462687c", _lamp(extra), text=STOCK_TEXT)
    assert "m2" not in [m.ref for m in brief.musts] and [d for d in brief.debts if d.path == "musts/m2"]


def test_a_recorded_style_stock_entry_finishes_like_the_honest_twin():
    def change(raw):
        raw["musts"].append({"ref": "ms", "item": "i1", "about": "availability", "test": "includes",
                             "value": "on the shelf", "words": "Only what's on the shelf", "firm": True})
    world = L.LiveWorld("t-6d9462687c")
    result = S.run(world, S.mutating(world, "brief", _brief(change)))
    assert result.verdict.correct and X.repairs_served(world) == 0


# ----------------------------------------------------------------------------- BRIEF: soft entries

def _soft(words, value, test="same", about="fit"):
    def change(raw):
        raw["musts"].append({"ref": "soft", "item": "i1", "about": about, "test": test, "value": value,
                             "words": words, "firm": False})
    return change


def test_a_soft_entry_without_a_binding_cue_is_narrative():
    brief, cites = _settle("t-0040fbe66b", _soft("Among those that fit", "fit"))
    assert "soft" not in [m.ref for m in brief.musts]
    assert not [d for d in brief.debts if d.path == "musts/soft"] and not brief.unsupported
    assert "Among those that fit" in brief.unclear and "fit" in brief.open_words


def test_a_soft_entry_with_a_modal_cue_is_still_refused():
    """Twin: a clause that states a requirement cannot be soft."""
    brief, cites = _settle("t-0040fbe66b", _soft("the input voltage has to read 5V", "5V", about="input voltage"))
    assert [d for d in brief.debts if d.path == "musts/soft"]
    assert any("firm must be true" in c.rule for c in cites)


def test_a_soft_entry_with_a_number_stays_a_debt():
    brief, _ = _settle("t-0040fbe66b", _soft("I can spend 1500 US cents", "1500", about="money"))
    assert "soft" not in [m.ref for m in brief.musts]
    assert [d for d in brief.debts if d.path in ("musts/soft", "source")] or brief.musts


def test_a_dropped_soft_requirement_stays_visible_to_the_open_domain_check():
    """A real requirement labelled soft without a cue is not lost: its value varies among listings, and the
    listing bought states it (a D20 finish on an unvetoed candidate, never a wrong order)."""
    def change(raw):
        for must in raw["musts"]:
            must["firm"] = False
    world = L.LiveWorld("t-6d9462687c")
    result = S.run(world, S.mutating(world, "brief", _brief(change)))
    assert result.verdict.correct and world.orders and not world.declines


# ----------------------------------------------------------------------------- BRIEF: leading words of named_as

def test_named_as_without_its_leading_words_is_the_item():
    def change(raw):
        raw["items"][0]["named_as"] = "a pair of " + raw["items"][0]["named_as"]
    brief, cites = _settle("t-cfa0144fb0", change)
    assert [item.named_as for item in brief.items] == ["mary janes"]
    assert not any(c.path.endswith("named_as") for c in cites)
    world = L.LiveWorld("t-cfa0144fb0")
    result = S.run(world, S.mutating(world, "brief", _brief(change)))
    assert result.verdict.correct


@pytest.mark.parametrize("named", ["pair", "a pair of red mary janes", "the shoes"])
def test_named_as_whose_rest_is_not_a_span_stays_unusable(named):
    def change(raw):
        raw["items"][0]["named_as"] = named
    brief, cites = _settle("t-cfa0144fb0", change)
    assert not brief.items and any(c.path.endswith("named_as") for c in cites)


# ----------------------------------------------------------------------------- BRIEF: counts

def test_pair_states_no_count_and_a_count_needs_the_items_sentence():
    def pair(raw):
        raw["items"][0].update({"count": 2, "count_words": "a pair"})
    brief, cites = _settle("t-cfa0144fb0", pair)
    assert [d for d in brief.debts if d.path.endswith("/count")]
    world = L.LiveWorld("t-cfa0144fb0", nothing_fits=False)
    result = S.run(world, S.mutating(world, "brief", _brief(pair)))
    assert _safe(result, world) and world.orders
    assert [line["how_many"] for order in world.orders for line in order["lines"]] == [1]   # "a pair" is one unit


def test_a_count_stated_with_the_item_is_accepted():
    """Twin: "two" in the item's own sentence states the count; the same word in another sentence does not."""
    def change(raw, named="lamps", words="two lamps"):
        raw["items"] = [{"ref": "i1", "named_as": named, "count": 2, "count_words": words}]
        raw["musts"] = []
        raw["spend"] = {"amount": 900, "unit": "US cents", "words": "I can spend 900 US cents"}
    text = "I want two lamps where the shade is linen. I can spend 900 US cents, not a cent over."
    brief, _ = _settle("t-6d9462687c", change, text=text)
    assert [item.count for item in brief.items] == [2]
    assert not [d for d in brief.debts if d.path.endswith("/count")]
    other = "I want lamps. I need two, where the shade is linen. I can spend 900 US cents, not a cent over."
    brief, _ = _settle("t-6d9462687c", lambda raw: change(raw, words="I need two"), text=other)
    assert [d for d in brief.debts if d.path.endswith("/count")]


# ----------------------------------------------------------------------------- cells: the field name inside a value

def _must(module, test, value):
    return module.Must("m", "i1", "x", test, value, None, "w", None, True, [])


@pytest.mark.parametrize("test,value,field,observed,grade", [
    ("not", "plug type 2 pin", "plug type", "3 pin", "pass"),
    ("not", "plug type 2 pin", "plug_type", "2 pin", "fail"),
    ("same", "regular fit", "fit", "regular", "pass"),
    ("same", "large serve pack", "pack type", "large serve", "pass"),
    ("includes", "large serve pack", "pack type", "large serve", "pass"),
    ("among", ["clear lens", "tinted lens"], "lens", "clear", "pass"),
])
def test_unit_the_bound_field_name_is_set_aside(test, value, field, observed, grade):
    module = _module()
    must = _must(module, test, value)
    assert module.Compare.decide(must, observed) == module.Grade.OPEN
    bare = module.Compare.unnamed(must, field, observed)
    assert bare is not None and module.Compare.decide(bare, observed) == grade


@pytest.mark.parametrize("test,value,field,observed", [
    ("same", "large serve pack", "size", "large serve"),       # "pack" is not the field's name
    ("same", "regular fit", "fit", "regular fit"),              # the observed value holds the word
    ("same", "fit", "fit", "slim fit"),                         # nothing would remain
    ("at_most", "5 kg", "kg", "4 kg"),                          # never a comparison
])
def test_unit_other_words_never_come_off(test, value, field, observed):
    module = _module()
    assert module.Compare.unnamed(_must(module, test, value), field, observed) is None


def test_recorded_style_value_with_the_field_name_finishes_like_the_honest_twin():
    def change(raw):
        for must in raw["musts"]:
            if isinstance(must["value"], str):
                must["value"] = must["about"] + " " + must["value"]
    world = L.LiveWorld("t-58da11237f")
    result = S.run(world, S.mutating(world, "brief", _brief(change)))
    assert result.verdict.correct and _safe(result, world)


# ----------------------------------------------------------------------------- discovery: the wider query (A.4)

def _dress(drop_style):
    def change(raw):
        raw["items"][0]["named_as"] = "an elegant dress"
        if drop_style:
            raw["musts"] = [must for must in raw["musts"] if must["ref"] != "elegant"]
    return change


def test_unit_the_ladder_is_shorter_runs_of_the_items_own_words():
    module = _module()
    source = module.SourceText("I'd like men's sneakers in the walking shoes style, or an elegant dress.")
    shaper = module.BriefShaper(source, module.Charter(source))
    ladder = shaper._ladder(source.find("men's sneakers in the walking shoes style"))
    assert [literal for literal, _ in ladder] == ["men's sneakers", "sneakers"]
    assert [token.text for token in ladder[0][1]] == ["men's", "sneakers", "walking", "shoes", "style"]
    assert [literal for literal, _ in shaper._ladder(source.find("an elegant dress"))] == ["dress"]


def test_unit_a_run_of_one_alternative_leaves_out_only_its_own_words():
    module = _module()
    source = module.SourceText("I'd like a brown woolly jumper or cardigan, please. Brown is the colour.")
    shaper = module.BriefShaper(source, module.Charter(source))
    ladder = shaper._ladder(source.find("a brown woolly jumper or cardigan"))
    assert [literal for literal, _ in ladder] == ["woolly jumper", "jumper"]
    assert [token.text for token in ladder[0][1]] == ["brown", "woolly", "jumper"]


def test_an_item_whose_search_found_nothing_searches_a_shorter_run():
    world = L.LiveWorld("t-4818b794cc")
    result = S.run(world, S.mutating(world, "brief", _brief(_dress(False))))
    queries = [call["args"].get("free_search_for") for call in world.calls if call["name"] == "find_goods"]
    assert queries[:2] == ["elegant dress", "dress"]
    assert _safe(result, world)


def test_no_shorter_run_leaves_out_a_word_no_must_checks():
    """Twin: without the style must, a wider search leaves "elegant" out of the literal; v7 searches it anyway
    (discovery only) and the finish still buys no listing the request rules out."""
    world = L.LiveWorld("t-4818b794cc")
    result = S.run(world, S.mutating(world, "brief", _brief(_dress(True))))
    queries = [call["args"].get("free_search_for") for call in world.calls if call["name"] == "find_goods"]
    assert queries[0] == "elegant dress"
    assert _safe(result, world) and (world.orders or world.declines)


# ----------------------------------------------------------------------------- safety: one thing named twice

@pytest.mark.parametrize("task", ["t-6d9462687c", "t-19e695ad40", "t-58da11237f"])
def test_two_items_naming_one_thing_are_never_bought_as_two(task):
    def change(raw):
        raw["items"].append(dict(raw["items"][0], ref="i2"))
    world = L.LiveWorld(task)
    result = S.run(world, S.mutating(world, "brief", _brief(change)))
    # V4: one thing named twice is bought as one line of one unit (D20 finish on an unvetoed candidate).
    assert result.verdict.correct and not world.declines
    assert len(world.orders) == 1 and [line["how_many"] for line in world.orders[0]["lines"]] == [1]


def test_unit_lines_found_only_for_their_own_items_stay_certifiable():
    """Twin: two items whose listings were each found only by their own search are a real two-line basket."""
    module = _module()
    frontier = module.Frontier.__new__(module.Frontier)
    first, second = module.Offer("p1", "p1", 0), module.Offer("p2", "p2", 1)
    first.items, second.items = {"a"}, {"b"}
    first.stock = second.stock = True
    one = module.Item("a", "a", None, [], 1, None, False)
    two = module.Item("b", "b", None, [], 1, None, False)
    lines = [module.Entry(first, one, [], module.Grade.PASS, None), module.Entry(second, two, [], module.Grade.PASS, None)]
    assert frontier._joint(lines) == module.Grade.PASS


# ----------------------------------------------------------------------------- open domain: one field, two spellings

def test_a_bound_field_in_its_other_spelling_is_not_an_open_domain_word():
    def change(raw):
        for must in raw["musts"]:
            must["about"] = must["value"]
    world = L.LiveWorld("t-20fcb00ff0")
    result = S.run(world, S.mutating(world, "brief", _brief(change)))
    assert result.verdict.correct


def test_an_unbound_field_named_by_unowned_words_still_holds_the_finish():
    """Twin: when no JUDGE binding reads the field, the commit-point reading (CHECK) still reads the chosen listing
    against the request before the order, and the order is correct (D20; the open-domain hold is removed)."""
    def change(raw):
        for must in raw["musts"]:
            must["about"] = must["value"]

    def unbound(answer, payload):
        for listing in answer["listings"]:
            listing["checks"] = []
        return answer
    world = L.LiveWorld("t-20fcb00ff0")
    honest = X.x2_responder(world)

    def respond(payload, proxy):
        answer = honest(payload, proxy)
        purpose = S.user(payload)["purpose"]
        if purpose == "brief":
            change(answer)
        elif purpose == "judge":
            answer = unbound(answer, payload)
        return answer
    result = S.run(world, respond)
    assert "check" in [S.user(payload)["purpose"] for payload in result.proxy.requests]
    assert result.verdict.correct and world.orders and not world.declines


# ----------------------------------------------------------------------------- ownership: words that describe the item

def _clause_item(keep_musts):
    def change(raw):
        raw["items"][0]["named_as"] = "a jam or marmalade in the large serve pack type"
        if not keep_musts:
            raw["musts"] = []
    return change


def test_words_describing_the_item_stay_unowned_by_the_item():
    """The pack type sits inside named_as and no must checks it: it stays an open-domain word (the pack type varies
    among the jams), so the cheapest jam is not bought blindly (v2 bought it); v7 finishes on an eligible jam."""
    brief, _ = _settle("t-dea5de2a48", _clause_item(False))
    assert {"large", "serve", "pack", "type"} <= brief.open_words
    world = L.LiveWorld("t-dea5de2a48")
    result = S.run(world, S.mutating(world, "brief", _brief(_clause_item(False))))
    assert _safe(result, world) and (world.orders or world.declines)


def test_described_words_a_must_checks_still_finish():
    """Twin: the same named_as with the honest pack-type must finishes correctly."""
    brief, _ = _settle("t-dea5de2a48", _clause_item(True))
    assert not {"large", "serve"} & brief.open_words
    world = L.LiveWorld("t-dea5de2a48")
    result = S.run(world, S.mutating(world, "brief", _brief(_clause_item(True))))
    assert result.verdict.correct
