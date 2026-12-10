"""X2 package 7 (decision D25): one test of the general mechanism per root cause, each with its twin, an exact v7
pin and hygiene. Scripted models only; no paid call, no network.

Root causes (record: notes/six-candidate-r19-remediation/x2/x2-package7.md):
R1 tool roles assumed familiar verbs (roles now come from the schema's structure);
R2 observations assumed to be JSON at fixed routes (a record grammar per tool shape, wrappers removed);
R3 "buy only on a certificate, else stop" (a decision-theoretic frontier with hard vetoes as constraints);
R4 kind assumed to need a declared rule or a model yes (the store's category, found by result structure);
R5 a multi-valued field never passed and disjoint wording failed (D14 in the audited form);
R6 the compiled specification trusted as the request (one independent reading at the commit point);
R7 dialogue ignored pacing and confusion (pacing is a duty; a confused reply is asked again);
R8 the spend ceiling was not the documented share; the finish waited on model calls (fault injection);
R9 follow-up: a page assumed all-new rows; a staged cart assumed to carry every fee; continuations bound
   only by fixed cue words; a category field assumed to need groups of two rows; a qualified yes taken as
   consent, and a basket bought when the asked approval never came; a repeated entry assumed to carry no
   requirement of its own (a reply's addition can land on it).
"""
from __future__ import annotations

import ast
import json
import re
from types import SimpleNamespace

import pytest

import r16_live_worlds as L
import r17_live_worlds as H
import r20_replica_world as RW
import r20_replica_responders as RR
import x2_test_support as S

MODULE = S.engine()


def _replica(task, variants=(), responder=None):
    world = RW.ReplicaWorld(task, variants=variants)
    run = RW.run_engine(S.engine(), world, responder(world) if responder else RR.x2(world), watchdog=300)
    return world, run


def _failing(world):
    def respond(payload, proxy):
        return L.ProviderError(503, "upstream unavailable")
    return respond


def _faces(tools):
    box = MODULE.Toolbox(tools)
    return box, {(face.name, face.role): face for face in box.faces}


def _loop(query, tools=None):
    environment = {"binding": {"session_id": "p7"},
                   "policy_view": {"query": query, "tools": tools or RW.observed_tools(), "max_steps": 38}}
    return MODULE.FrontierLoop(environment, MODULE.Telemetry([]), [])


def _must(test, value, about=None, unit=None):
    return MODULE.Must("m1", "i1", about, test, value, unit, "", None, True, [])


# ----------------------------------------------------------------------------- R1: roles from schema structure

def test_r1_real_qualifying_tools_get_their_roles_from_structure_with_modes():
    box, faces = _faces(RW.observed_tools())
    assert box.unsettled() == []
    assert faces[("submit_purchase", "buy")].carted and faces[("submit_purchase", "buy")].certain
    assert faces[("decline", "decline")].slots == {"text": "explanation_note"}
    assert faces[("put_quantity", "basket_add")].preset == {"verb_type": "plus"}
    assert faces[("put_quantity", "basket_remove")].preset == {"verb_type": "discard"}
    assert faces[("trolley_contents", "basket_view")].certain
    assert faces[("contrast_products", "inspect_many")].limit == 4
    assert faces[("find_goods", "search")].slots == {"query": "free_search_for", "cursor": "token_token"}


@pytest.mark.parametrize("style", ["A", "B"])
def test_r1_renamed_contracts_keep_every_role(style):
    world = RW.ReplicaWorld("t-108fbf1075", variants=("renamed_contract",), contract_style=style)
    box, faces = _faces(world.tools)
    assert box.unsettled() == []
    roles = {face.role for face in box.faces}
    assert {"search", "inspect", "inspect_many", "message", "basket_add", "buy", "decline"} <= roles
    adder = box.first("basket_add")
    assert adder.absolute, "a count with minimum 0 sets the line's units"
    if style == "B":
        assert box.first("buy").preset == {"KindType": "commit"}
        assert box.first("decline").preset == {"KindType": "no_order"}


def test_r1_twin_a_tool_that_ends_nothing_or_states_no_order_is_never_buy():
    view = L._tool("show_bag", "your bag.", {}, [])
    leave = L._tool("purchase_exit", "End the chat with no purchase.", {"why": {"type": "string"}}, [])
    vague = L._tool("finish_now", "Finish the session.", {}, [])
    box, faces = _faces([view, leave, vague])
    assert faces[("show_bag", "basket_view")]
    assert faces[("purchase_exit", "decline")]
    assert ("finish_now", "buy") not in faces and not box.face("finish_now").certain
    assert "buy" in box.unsettled()


# ----------------------------------------------------------------------------- R2: record grammar per tool shape

def _detail(variants):
    world = RW.ReplicaWorld("t-108fbf1075", variants=variants, contract_style="A")
    box = MODULE.Toolbox(world.tools)
    search, inspect = box.first("search"), box.first("inspect")
    first = world.respond({"session_id": "x", "step": 1,
                           "action": {"name": search.name, "args": {search.slots["query"]: "cola"}}})["observation"]
    book = MODULE.PathBook()
    rows = book.normalise(search.name, first)
    entry = book.witnessed(search.name, rows, {"expect_rows": True})
    raw_id = entry.value("id", entry.records(rows)[0])
    observation = world.respond({"session_id": "x", "step": 2, "action": {
        "name": inspect.name, "args": {inspect.slots["item_id"]: raw_id}}})["observation"]
    record = book.normalise(inspect.name, observation)
    shape = book.witnessed(inspect.name, record, {"requested_id": raw_id})
    return {slot: shape.value(slot, record) for slot in ("id", "price", "stock", "facts")}


def test_r2_text_records_and_wrappers_read_like_json_records():
    plain = _detail(("renamed_contract",))
    for variants in (("renamed_contract", "text_records"), ("renamed_contract", "text_records", "wrapped_observations")):
        read = _detail(variants)
        assert read["id"] == plain["id"] and read["price"] == plain["price"] and read["stock"] is plain["stock"]
        assert {key: str(value) for key, value in read["facts"].items()} == \
            {key: str(value) for key, value in plain["facts"].items()}


def test_r2_twin_a_reply_sentence_is_never_read_as_a_record_and_spelling_twins_merge():
    book = MODULE.PathBook()
    reply = {"value": "Sure: pick whichever, I'm fine with it; really."}
    assert book.normalise("ask", reply) == reply
    merged = MODULE.PathBook.merge_twins({"input voltage": "5v", "input_voltage": "12v", "Input-Voltage": "5V"})
    assert merged == {"input voltage": ["5v", "12v"]}


def test_r2_a_value_holding_the_inner_separator_stays_whole():
    grammar = MODULE.RecordGrammar.learn(["id: a1 | name: Hoodie Q | details: material=70% cotton; 30% polyester; "
                                          "color=black | price: 12"])
    record = grammar.parse("id: a1 | name: Hoodie Q | details: material=70% cotton; 30% polyester; color=black | "
                           "price: 12")
    assert record["details"] == {"material": "70% cotton; 30% polyester", "color": "black"}
    assert record["price"] == 12


# ----------------------------------------------------------------------------- R3: the decision rule

def test_r3_an_unknown_requirement_ranks_and_never_blocks_the_finish():
    world, run = _replica("t-9bcd8e8a37")      # the store keys the shopper's "fabric" as material
    assert world.orders and not world.declines


def test_r3_twin_hard_vetoes_exclude_every_violator_and_the_request_is_declined():
    world = L.LiveWorld("t-58da11237f", nothing_fits=True)
    result = S.run(world)
    assert not world.orders and world.declines and result.verdict.correct


def test_r3_cheapest_aim_scores_by_expected_score_with_twins_counted_once():
    frontier = MODULE.Frontier.__new__(MODULE.Frontier)
    frontier.brief = SimpleNamespace(musts_for=lambda ref: [SimpleNamespace(ref="m1")])
    open_cell = MODULE.Cell(MODULE.Grade.OPEN, "code", note="unkeyed")

    def entry(key, price, chance, title=None, opened=False, cells=()):
        return SimpleNamespace(offer=SimpleNamespace(key=key, title=title or key, opened=opened), chance=chance,
                               price=SimpleNamespace(value=price), item=SimpleNamespace(ref="i1"), cells=list(cells))
    cheap, twin, dear = entry("a", 10, 0.3, "same"), entry("b", 10, 0.3, "same"), entry("c", 20, 0.9)
    scores = frontier.scores([cheap, twin, dear], "lowest_total")
    assert scores["a"] == pytest.approx(0.3) and scores["c"] == pytest.approx(0.9 * 0.7)
    assert frontier.scores([cheap, dear], "any")["c"] == pytest.approx(0.9)
    # v8 (R13): opened rows that share one evidence pattern are one draw, not independent rivals; rows in a
    # worse evidence tier do not discount a candidate; unread rows stay independent draws
    keyless = [entry("k%d" % n, 5 + n, 0.2, "K%d" % n, True, [("m1", open_cell)]) for n in range(8)]
    disputed = entry("d", 20, 0.9, "D", True, [("m1", open_cell)])
    assert frontier.scores(keyless + [disputed], "lowest_total")["d"] == pytest.approx(0.9 * 0.8)
    assert frontier.scores(keyless + [dear], "lowest_total")["c"] == pytest.approx(0.9)
    unread = [entry("u%d" % n, 5 + n, 0.2, "U%d" % n) for n in range(8)]
    assert frontier.scores(unread + [dear], "lowest_total")["c"] == pytest.approx(0.9 * 0.8 ** 8)


def test_r3_decline_is_a_frontier_state_on_an_infeasible_task_and_twin_buys_on_a_feasible_one():
    world, _ = _replica("t-43bc201724")
    assert world.declines and not world.orders and RW.judge(world).correct
    world, _ = _replica("t-6d9462687c")
    assert world.orders and not world.declines


# ----------------------------------------------------------------------------- R4: membership is the store's category

def test_r4_the_category_field_partitions_rows_even_when_one_query_mixes_categories():
    ledger = MODULE.Ledger(MODULE.Toolbox([]), MODULE.Charter(MODULE.SourceText("")))
    chain = SimpleNamespace(literal="shirts")
    rows = [{"id": "a", "name": "Shirt A", "aisle_name": "Shirts", "brand": "X"},
            {"id": "b", "name": "Hoodie B", "aisle_name": "Shirts", "brand": "Y"},
            {"id": "c", "name": "Hoodie C", "aisle_name": "Sweatshirts and Hoodies", "brand": "Z"},
            {"id": "d", "name": "Hoodie D", "aisle_name": "Sweatshirts and Hoodies", "brand": "W"}]
    ledger.learn_columns(chain, rows, {"id", "name"})
    assert ledger.category_key == "aisle_name" and ledger.category_provisional


def test_r4_twin_a_named_or_kept_category_vetoes_others_a_weak_result_majority_only_ranks():
    world, run = _replica("t-32cbbe307e")
    bought = [line["id"] for order in world.orders for line in order["lines"]]
    assert all(world.store.catalogue[pid]["row"]["aisle_name"] == "Sweatshirts and Hoodies" for pid in bought)
    loop = _loop("I need a widget.")
    item = MODULE.Item("i1", "widget", None, [("widget", ["widget"])], 1, None, False)
    cell = MODULE.Frontier.membership(SimpleNamespace(ledger=SimpleNamespace(category_of=lambda o: "Gadgets")),
                                      None, item, ({"Tools"}, "majority"))
    assert cell.grade == MODULE.Grade.OPEN
    cell = MODULE.Frontier.membership(SimpleNamespace(ledger=SimpleNamespace(category_of=lambda o: "Gadgets")),
                                      None, item, ({"Tools"}, "results"))
    assert cell.grade == MODULE.Grade.FAIL
    cell = MODULE.Frontier.membership(SimpleNamespace(ledger=SimpleNamespace(category_of=lambda o: "Gadgets")),
                                      None, item, ({"Tools"}, "words"))
    assert cell.grade == MODULE.Grade.FAIL and loop is not None


# ----------------------------------------------------------------------------- R5: D14 in the audited form

@pytest.mark.parametrize("test,value,observed,grade", [
    ("same", "blue", "blue, cream, dark gray, yellow", "pass"),
    ("same", "large", ["Small, Medium, Large", "small"], "pass"),
    ("same", "100% cotton", "70% cotton, 30% polyester", "fail"),
    ("same", "embroidery", "embroidered barbie name", "open"),
    ("not", "leather", "pu leather", "fail"),
])
def test_r5_a_cell_fails_only_when_every_value_differs(test, value, observed, grade):
    assert MODULE.Compare.decide(_must(test, value), observed) == grade


@pytest.mark.parametrize("test,value,observed,grade", [
    ("same", "100% cotton", "cotton", "open"),
    ("not", "leather", "canvas", "pass"),
    ("same", "blue", "navy, sky", "fail"),
])
def test_r5_twin_containment_stays_open_and_a_disjoint_list_still_fails(test, value, observed, grade):
    assert MODULE.Compare.decide(_must(test, value), observed) == grade


# ----------------------------------------------------------------------------- R6: the commit-point reading

def test_r6_a_miss_the_listing_states_is_a_veto_and_twins_only_doubt():
    loop = _loop("I want a hoodie, and the material must be 100% cotton, nothing blended. "
                 "Cross off anything with color black.")
    loop.brief = MODULE.BriefShaper(loop.source, loop.charter).fallback()
    span = loop.source.find("the material must be 100% cotton, nothing blended")
    assert loop.contradicts(span, ("material",), "70% cotton, 30% polyester")
    assert not loop.contradicts(span, ("material",), "100% cotton")
    assert not loop.contradicts(span, ("colour",), "red")
    crossed = loop.source.find("Cross off anything with color black")
    assert loop.contradicts(crossed, ("color",), "black, white")
    assert not loop.contradicts(crossed, ("color",), "navy")


def test_r6_the_reading_runs_once_before_the_first_cart_step():
    world, run = _replica("t-dea5de2a48")
    purposes = [S.user(payload)["purpose"] for payload in run.proxy.requests]
    assert purposes.count("check") >= 1 and world.orders


# ----------------------------------------------------------------------------- R7: pacing and confusion

def test_r7_a_pacing_request_is_a_duty_and_questions_then_carry_one_property():
    world, run = _replica("t-6fd2a792df", variants=("pacing_shopper",))
    assert MODULE.Charter(MODULE.SourceText(world.query)).duties[-1].kind == "pace"
    assert "pacing" not in [entry["kind"] for entry in world.shopper_log]
    assert all(RW.named_count(text) == 1 for text in world.messages)


def test_r7_twin_without_pacing_a_question_may_name_two_properties():
    world, run = _replica("t-6fd2a792df")
    assert any(" or the " in text for text in world.messages)


def test_r7_code_reads_a_reply_that_names_an_asked_property_and_one_of_its_values():
    question = {"fields": [("pack type", ["single", "multipack"])], "item": "i1"}
    read = MODULE.ReplyReader.coded(question, "Please keep pack type locked to single, because that part isn't "
                                              "up for debate.")
    assert [(row["about"], row["value"]) for row in read["revisions"]] == [("pack type", "single")]
    assert MODULE.ReplyReader.coded(question, "Pick whichever you like.")["revisions"] == []


# ----------------------------------------------------------------------------- R8: budget and fault injection

def test_r8_the_spend_ceiling_is_the_documented_share():
    assert MODULE.InferenceModelPolicy.EPISODE_CEILING == pytest.approx(min((0.8 * 2.0 - 30 * 0.0067) / 30, (0.8 * 5.0 - 90 * 0.0067) / 90))


def test_r8_with_every_model_call_failing_the_finish_still_happens():
    world, run = _replica("t-108fbf1075", responder=_failing)
    assert world.orders or world.declines
    assert run.error is None and not run.hung


def test_r8_twin_with_no_item_the_code_can_read_nothing_is_ordered():
    loop = _loop("Total of 3 messages from your side, no more.")
    assert MODULE.BriefShaper(loop.source, loop.charter).fallback().items == []


# ----------------------------------------------------------------------------- R9: follow-up pass

def test_r9_a_search_page_is_worth_only_the_rows_it_adds():
    """Two literals that return one list: once the second chain serves only rows already seen, its next page is
    worth less than an equally long page of a chain that still brings new rows."""
    loop = _loop("I'd like a lamp.")
    face = SimpleNamespace(name="find", role="search", scheme="token", ordered=None, slots={"cursor": "cursor"})
    shape = SimpleNamespace(records=lambda observation: observation["rows"],
                            value=lambda slot, row: row.get("id") if slot == "id" else MODULE.NOTHING, fields={})
    ledger = loop.ledger
    first, second = ledger.chain("i1", "lamp", face), ledger.chain("i1", "lamps", face)
    ids = ["k%d" % index for index in range(4)]
    for chain in (first, second):
        ledger.learn_columns = lambda *args: None
        ledger.ingest_rows(face, shape, {"rows": [{"id": key} for key in ids]}, {"i1"}, chain, {}, 1)
    assert first.novel == 4 and second.novel == 0


def test_r9_a_store_that_names_fees_is_quoted_before_the_buy():
    for task in ("t-58da11237f", "t-275498f5da"):
        world = H.LiveWorld17(task, fee=50)
        S.run(world)
        assert not any(order["charged"] > world.spec.budget for order in world.orders), task
        assert any("quote" in call["name"] or "price_check" in call["name"] for call in world.calls) or \
            not world.orders, task


@pytest.mark.parametrize("surface", ["RENAMED_SURFACE", "RENAMED_CURSOR_SURFACE"])
def test_r9_a_renamed_continuation_is_followed(surface):
    world = H.LiveWorld17("t-58da11237f", surface=getattr(H, surface))
    assert S.run(world).verdict.correct


def test_r9_a_three_row_page_still_shows_the_category_field():
    world = S.custom_world("t-0040fbe66b", keep=lambda product: product.role.startswith(
        ("boundary", "over_budget", "accessory")))
    S.run(world)
    roles = {product.id: product.role for product in world.products}
    assert not any(roles[line["id"]].startswith("accessory") for order in world.orders for line in order["lines"])


def test_r9_a_qualified_yes_is_no_consent_and_no_consent_is_no_order():
    goal = L.GOALS["t-0040fbe66b"] + " Ask me before you buy anything, so I can approve it."

    def shopper(text, world):
        if L.APPROVAL_PROPOSITION.search(text.casefold()):
            return "Yes, but the other one."
        return L.default_shopper(text, world)
    world = S.custom_world("t-0040fbe66b", query=goal, shopper=shopper)

    def reads_yes(answer, payload):
        if S.user(payload)["view"].get("question", {}).get("kind") == "approval":
            return {"reply": "yes", "answer_words": "Yes", "rest": []}
        return answer
    S.run(world, S.mutating(world, "reply", reads_yes))
    assert not world.orders


def test_r9_twin_a_plain_yes_still_buys():
    goal = L.GOALS["t-0040fbe66b"] + " Ask me before you buy anything, so I can approve it."

    def shopper(text, world):
        if L.APPROVAL_PROPOSITION.search(text.casefold()):
            return "Yes, go ahead."
        return L.default_shopper(text, world)
    world = S.custom_world("t-0040fbe66b", query=goal, shopper=shopper)
    assert S.run(world).verdict.correct


def test_r9_a_reply_requirement_on_a_repeated_entry_joins_the_one_item():
    """The Brief names the item twice and moves its requirements to the second entry; the revealed need lands on
    the first. One line is bought, and it meets the revealed need."""
    world = L.LiveWorld("t-2f74bb051d", hidden=True)

    def twice(answer, payload):
        answer["items"].append(dict(answer["items"][0], ref="i2"))
        for must in answer["musts"]:
            must["item"] = "i2"
        return answer

    def first(answer, payload):
        for change in ("adds",):
            rows = answer.get(change)
            for row in (rows if isinstance(rows, list) else [rows] if isinstance(rows, dict) else []):
                row["item"] = "i1"
        return answer
    honest = S.mutating(world, "brief", twice)

    def respond(payload, proxy):
        answer = honest(payload, proxy)
        return first(answer, payload) if S.user(payload)["purpose"] == "reply" else answer
    result = S.run(world, respond)
    assert result.verdict.correct
    assert [len(order["lines"]) for order in world.orders] == [1]


# ----------------------------------------------------------------------------- pin and hygiene

def test_identity_is_exactly_v7():
    source = S.SOURCE.read_text(encoding="utf-8")
    tree = ast.parse(source)
    values = {node.targets[0].id: node.value.value for node in tree.body
              if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
              and isinstance(node.value, ast.Constant)}
    assert values["BUILD_FAMILY"] == "mixed_adaptive"
    assert values["IMPLEMENTATION_ID"].startswith("mixed_adaptive.joint_frontier.v") and \
        int(values["IMPLEMENTATION_ID"].rsplit(".v", 1)[1]) >= 7
    assert len(source.encode("utf-8")) < 900_000


def test_hygiene_no_task_identifier_or_goal_wording_or_replica_value_in_the_source():
    source = S.SOURCE.read_text(encoding="utf-8")
    assert not re.search(r"\bt-[0-9a-f]{6,}", source), "task identifier or prefix in x2.py"
    assert not re.search(r"\bp-[0-9a-f]{12}\b", source), "listing identifier in x2.py"
    folded = " ".join(source.casefold().split())
    words = re.findall(r"[a-z0-9']+", source.casefold())
    runs = {tuple(words[index:index + 5]) for index in range(len(words) - 4)}
    goals = dict(L.GOALS)
    goals.update({task: RW.Store.get().tasks[task]["goal_text"] for task in RW.tasks()})
    for task, goal in goals.items():
        for sentence in re.findall(r"[^.?!]+[.?!]?", goal):
            sentence = " ".join(sentence.casefold().split())
            if len(sentence) >= 30:
                assert sentence not in folded, (task, sentence)
        said = re.findall(r"[a-z0-9']+", goal.casefold())
        for index in range(len(said) - 4):
            assert tuple(said[index:index + 5]) not in runs, (task, " ".join(said[index:index + 5]))
    for label in ("Sweatshirts and Hoodies", "aisle_name", "find_goods", "put_quantity", "submit_purchase",
                  "ConcludeTask", "listings_set"):
        assert label not in source, label
