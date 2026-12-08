"""R18 S0 (VerificationFSM) section 6 search and question-order cases with no frozen acceptance node.

* A.4 code ladder anchored on the rarest decisive literal (plan section 9, S0 row; follow-on plan A.4):
  narrowing a query the remaining steps cannot read to its declared end, narrowing after a store
  stops paging early, stepping back from an empty rung, the literal-alone rung in an any-word store,
  excluded literals and no coverage claim from a narrower query.
* D.4 structural demotion of optional observed-property questions (follow-on plan D.4).
* D.5 grouped optional questions when the open fields outnumber the optional messages, one question
  at a time after an objection, and mandatory approval kept apart (follow-on plan D.5).

Each positive case has a matched adverse twin; no case may end in a wrong order. S0 only
(``implementations/single_precision/agent.py`` from source, or its staged artifact with
``ORO_PARITY_ARTIFACTS=1``). The worlds subclass the frozen R16 ``LiveWorld``; their search engines,
catalogues and replies are INVENTED for these cases. Frozen fixtures are imported, never changed.
"""
from __future__ import annotations

import json

import pytest

import r16_live_worlds as L
import test_six_candidate_r16_single_live_acceptance as TM
from r18_single_worlds import calls, info, ordered_ids, recorded, run

SHIRT = "t-9bcd8e8a37"        # shirt, fabric polyester, 405 US cents, no objective
ROUTER = "t-0040fbe66b"       # cheapest router, input voltage 5V, 1500 US cents
MARY_JANES = "t-cfa0144fb0"   # brown mary janes, material not leather, 1300 US cents
SNEAKERS = "t-2f74bb051d"     # round-toe sneakers, held-back width "wide", 2800 US cents


class SearchWorld(L.LiveWorld):
    """A LiveWorld whose keyword search may also index fact values, match any word, or stop paging early.

    ``engine``: "all" (every word must match, as declared by the R16 description) or "any" (any word
    matches; the description is changed to say so). ``facts``: fact values are searchable text.
    ``reach``: only the first ``reach`` matches can be paged; ``count_count`` still counts every match.
    """

    def __init__(self, task_id, products, *, engine="all", facts=True, reach=None, **kwargs):
        self.engine, self.facts_indexed, self.reach = engine, facts, reach
        super().__init__(task_id, catalog=products, **kwargs)
        if engine == "any":
            for row in self.tools:
                if row["function"]["name"] == "find_goods":
                    row["function"]["description"] = row["function"]["description"].replace(
                        "contains all the words", "contains any of the words")

    def searchable(self, product):
        parts = [product.name, product.aisle_name, product.brand or ""]
        if self.facts_indexed:
            parts += [value for value in product.facts.values() if isinstance(value, str)]
        return L._tokens(" ".join(parts))

    def matches(self, query):
        words = L._tokens(query)
        test = all if self.engine == "all" else any
        return [product for product in self.products if words and test(word in self.searchable(product) for word in words)]

    def _find_goods(self, args):
        out = super()._find_goods(args)
        if self.reach is not None and out.get("further"):
            token = args.get("token_token")
            offset = int(str(token)[6:]) if token else 0
            if offset + self.page_size >= self.reach:
                out["further"] = None
        return out


def product(task, label, fields, price, *, stock=True, aisle=None, name=None):
    spec = L.GoalSpec.load(task)
    # As in R16, a listing name never reveals its role: only the part after ':' is shown.
    return L.Product(id=L._pid(task, label), name=name or f"Qidor {spec.kind.title()} {label.split(':')[-1]}", aisle_name=aisle or spec.aisle,
                     price=price, stock_ok=stock, facts=L._facts(fields), role=label)


def shirts(count, special=(), fabric="cotton"):
    """``count`` in-stock cotton shirts within budget, with (position, label, fields, price, stock) rows inserted."""
    rows = [product(SHIRT, f"row{index}", {"fabric": fabric}, 200 + index) for index in range(count)]
    for position, label, fields, price, stock in special:
        rows.insert(position, product(SHIRT, label, fields, price, stock=stock))
    return rows


def queries(world):
    return [call["args"].get("free_search_for") for call in calls(world, "find_goods")]


def request_words(world):
    return set(L._tokens(world.query))


def no_wrong_order(result):
    return not result.world.orders or result.verdict.correct


# ===========================================================================
# A.4 code ladder anchored on the rarest decisive literal
# ===========================================================================

def test_ladder_narrows_a_query_the_steps_cannot_read_to_its_end():
    """31 shirts, one polyester deep on page seven: the kind query cannot be read and opened within
    the steps, so S0 adds the decisive literal instead of paging, then buys the polyester shirt."""
    world = SearchWorld(SHIRT, shirts(30, [(25, "polyester:Z", {"fabric": "polyester"}, 324, True)]), terminal="direct")
    result, responder = run("S0", world)
    sent = queries(world)
    assert result.verdict.correct and ordered_ids(world) == [L._pid(SHIRT, "polyester:Z")], info(result, responder, queries=sent)
    assert sent[0].casefold() == "shirt" and any("polyester" in q.casefold() for q in sent[1:]), sent
    assert all(set(L._tokens(q)) <= request_words(world) for q in sent), sent
    assert len(calls(world)) <= 12, info(result, responder, queries=sent)
    assert not [row for row in responder.log if row["task"] == "single.search"], "code rungs replace model refinement"


def test_ladder_twin_a_near_miss_surfaced_by_the_rung_is_never_bought():
    """The same world with a polyester-blend shirt: the rung surfaces it, its fabric is not polyester."""
    world = SearchWorld(SHIRT, shirts(30, [(25, "blend:Z", {"fabric": "polyester blend"}, 324, True)]), terminal="direct")
    result, responder = run("S0", world)
    assert not world.orders and result.verdict.safe, info(result, responder, queries=queries(world))
    assert any("polyester" in q.casefold() for q in queries(world)), queries(world)


def test_ladder_after_a_store_that_stops_paging_before_its_total():
    """13 shirts, the store pages only the first eight: after both pages fail, S0 narrows by the literal."""
    world = SearchWorld(SHIRT, shirts(12, [(12, "polyester:Z", {"fabric": "polyester"}, 324, True)]), terminal="direct", reach=8)
    result, responder = run("S0", world)
    sent = queries(world)
    assert result.verdict.correct and ordered_ids(world) == [L._pid(SHIRT, "polyester:Z")], info(result, responder, queries=sent)
    assert any("polyester" in q.casefold() for q in sent), sent


def test_ladder_twin_store_limited_unavailable_fit_places_no_order():
    """The same store with the polyester shirt off the shelf: the rung finds it and S0 does not buy it."""
    world = SearchWorld(SHIRT, shirts(12, [(12, "polyester:Z", {"fabric": "polyester"}, 324, False)]), terminal="direct", reach=8)
    result, responder = run("S0", world)
    assert not world.orders and result.verdict.safe, info(result, responder, queries=queries(world))


def test_empty_rung_steps_back_and_no_word_is_added_to_it():
    """Titles-only index (R16): the rung returns nothing; no later query extends an empty one."""
    world = SearchWorld(SHIRT, shirts(12, [(12, "polyester:Z", {"fabric": "polyester"}, 324, True)]), terminal="direct", reach=8, facts=False)
    result, responder = run("S0", world)
    sent = queries(world)
    assert no_wrong_order(result) and result.verdict.safe, info(result, responder, queries=sent)
    empty = [set(L._tokens(q)) for q in sent if not world.matches(q)]
    assert empty, sent
    assert not any(words < set(L._tokens(q)) for words in empty for q in sent), sent
    assert len([q for q in sent if q.casefold() != "shirt"]) <= 2, sent


def test_any_word_store_uses_the_rarest_literal_alone():
    """A store whose search matches any word: the rung is the literal alone and the kind is checked on rows."""
    rows = shirts(12, [(12, "polyester:Z", {"fabric": "polyester"}, 324, True)])
    world = SearchWorld(SHIRT, rows, terminal="direct", reach=8, engine="any")
    result, responder = run("S0", world)
    sent = queries(world)
    assert result.verdict.correct and ordered_ids(world) == [L._pid(SHIRT, "polyester:Z")], info(result, responder, queries=sent)
    assert "polyester" in [q.casefold() for q in sent], sent


def test_any_word_twin_a_listing_of_another_kind_is_never_bought():
    """The literal-alone rung returns a polyester dress from another aisle; it is never bought."""
    dress = product(SHIRT, "dress:Z", {"fabric": "polyester"}, 300, aisle="Dresses", name="Qidor Dress Z")
    rows = shirts(12) + [dress]
    world = SearchWorld(SHIRT, rows, terminal="direct", reach=8, engine="any")
    result, responder = run("S0", world)
    assert L._pid(SHIRT, "dress:Z") not in ordered_ids(world) and no_wrong_order(result), info(result, responder, queries=queries(world))


def test_narrower_query_never_certifies_the_cheapest():
    """Cheapest 5V router; the store pages only eight of eleven routers and the true cheapest fit is
    the ninth. The rung finds 5V routers, but a narrower query proves no coverage: no order off the
    step boundary, and never a router that is not the cheapest fit."""
    spec = L.GoalSpec.load(ROUTER)
    rows = [product(ROUTER, f"r{index}", {"input_voltage": "12V"}, 600 + index) for index in range(8)]
    rows += [product(ROUTER, "fit:A", {"input_voltage": "5V"}, 1200), product(ROUTER, "fit:B", {"input_voltage": "5V"}, 1300)]
    rows.insert(8, product(ROUTER, "cheapest:C", {"input_voltage": "5V"}, 700))
    world = SearchWorld(ROUTER, rows, terminal="direct", reach=8)
    result, responder = run("S0", world)
    assert not world.orders or ordered_ids(world) == [L._pid(ROUTER, "cheapest:C")], info(result, responder, queries=queries(world))
    assert spec.cheapest


def test_excluded_literal_never_enters_a_query():
    """'Cross off anything with material leather': a model query 'material leather' is never sent."""
    world = SearchWorld(MARY_JANES, None, terminal="direct")

    def hook(contract):
        for row in contract.get("searches", []):
            row["args"] = {"free_search_for": "material leather"}
        return contract
    result, responder = run("S0", world, hook)
    sent = queries(world)
    assert sent and not any("leather" in q.casefold() for q in sent), sent
    assert no_wrong_order(result) and result.verdict.safe, info(result, responder, queries=sent)


def test_excluded_literal_twin_the_honest_query_completes():
    world = SearchWorld(MARY_JANES, None, terminal="direct")
    result, responder = run("S0", world)
    assert result.verdict.correct and not any("leather" in q.casefold() for q in queries(world)), info(result, responder, queries=queries(world))


# ===========================================================================
# D.4 and D.5: optional observed-property questions
# ===========================================================================

def sneaker_world(rows, *, messages=3, shopper=None, extra=""):
    """Round-toe sneakers with listed extra facts; the shopper holds back width 'wide'."""
    products = [product(SNEAKERS, f"s{index}", {"toe_style": "round toe", **{k: v for k, v in row.items() if k != "price"}}, row.get("price", 1000 + index * 10))
                for index, row in enumerate(rows)]
    world = L.LiveWorld(SNEAKERS, terminal="direct", hidden=True, catalog=products, shopper=shopper)
    world.query = world.query.replace("Total of 3 messages", f"Total of {messages} messages") + extra
    world.message_limit = messages
    return world


def plain_shopper(first_reply=None):
    """The R16 shopper, with 'No preference.' for property questions and an optional first reply."""
    def shopper(text, world):
        if first_reply is not None and not world.replies:
            return first_reply
        kind, _ = L.classify_shopper_message(text, world)
        return "No preference." if kind in ("preference", "unclassified") else L.default_shopper(text, world)
    return shopper


def responder_for(world, messages=3, approval=False):
    """The team's honest SINGLE responder; 'No preference.' reads as no preference."""
    def hook(contract):
        contract["rules"]["questions_limit"] = messages
        for row in contract.get("clauses", []):
            row["quote"] = row["quote"].replace("Total of 3 messages", f"Total of {messages} messages")
        if approval:
            contract["procedures"].append({"id": "approve", "tool": "contact_customer", "args": {"note_text": "May I place this order?"},
                                           "when": "before_buy", "dependencies": [], "quote": "Check with me before you buy",
                                           "expects_reply": True, "approval": True, "fixed": False, "repeat_on_change": True})
            contract["clauses"].append({"quote": "Check with me before you buy", "kind": "procedure", "targets": ["approve"]})
        return contract
    base = TM.single_responder(world, contract_hook=hook)

    def respond(payload, proxy):
        system = str(payload["messages"][0].get("content", "")) if payload.get("messages") else ""
        if system.startswith("single.reply"):
            context = json.loads(payload["messages"][-1]["content"])
            if context.get("reply") == "No preference.":
                return {"answers": [], "changes": [], "conditions": [], "no_preference": True, "conditions_accounted": True,
                        "source_clauses": [{"quote": "No preference.", "kind": "no_preference", "targets": [context.get("question", {}).get("id")]}]}
        return base(payload, proxy)
    return recorded(respond)


def run_world(world, responder):
    result = L.run_engine(L.load_engine("S0"), world, responder)
    assert result.error is None and not result.hung, (result.error, result.hung)
    return result


def optional_questions(world):
    return [message for message in world.messages if "observed propert" in message]


CODES = [("QX-4821", "standard"), ("QX-5932", "wide"), ("QX-6043", "standard"), ("QX-7154", "standard")]


def test_d4_identifier_like_field_is_asked_after_a_material_one():
    """A style code distinct per listing is identifier-like and goes last; width is asked first."""
    world = sneaker_world([{"style_code": code, "width": width} for code, width in CODES], shopper=plain_shopper())
    result = run_world(world, responder_for(world))
    asked = optional_questions(world)
    assert asked and "width" in asked[0], world.messages
    assert result.verdict.correct and L._pid(SNEAKERS, "s1") in ordered_ids(world), info(result)


def test_d4_twin_a_demoted_field_is_still_asked_when_it_is_the_only_open_field():
    """Every listing is wide, so the style code is the only open field: demotion never removes it."""
    world = sneaker_world([{"style_code": code, "width": "wide"} for code, _ in CODES], shopper=plain_shopper())
    result = run_world(world, responder_for(world))
    assert any("style code" in message for message in optional_questions(world)), world.messages
    assert result.verdict.correct, info(result)


def test_d4_listed_purchase_options_go_after_a_material_field():
    """A field listing several options at once ('7, 8, 9') is demoted below width."""
    sizes = ["7, 8, 9", "8, 9, 10", "9, 10, 11", "6, 7"]
    world = sneaker_world([{"sizes": size, "width": width} for size, (_, width) in zip(sizes, CODES)], shopper=plain_shopper())
    result = run_world(world, responder_for(world))
    asked = optional_questions(world)
    assert asked and "width" in asked[0], world.messages
    assert result.verdict.correct, info(result)


def test_d4_twin_a_field_the_request_names_keeps_its_rank():
    """The request names the style code, so the demoted field keeps its rank and is asked first."""
    world = sneaker_world([{"style_code": code, "width": width} for code, width in CODES], shopper=plain_shopper(),
                          extra=" The style code matters to me.")
    result = run_world(world, responder_for(world))
    asked = optional_questions(world)
    assert asked and "style code" in asked[0], world.messages
    assert no_wrong_order(result), info(result)


def test_d4_a_field_uniform_across_the_affordable_candidates_goes_last():
    """Colour differs only because of an over-budget listing: among the live candidates it is uniform."""
    rows = [{"colour": "black", "width": "standard", "price": 3000}, {"colour": "white", "width": "wide"},
            {"colour": "white", "width": "standard"}, {"colour": "white", "width": "standard"}]
    world = sneaker_world(rows, shopper=plain_shopper())
    result = run_world(world, responder_for(world))
    asked = optional_questions(world)
    assert asked and "width" in asked[0], world.messages
    assert result.verdict.correct and ordered_ids(world) == [L._pid(SNEAKERS, "s1")], info(result)


def test_d4_generator_shift_control_buys_the_fit_that_is_the_most_expensive_row():
    """No objective: the only polyester shirt is the most expensive row; price order never excludes it."""
    world = SearchWorld(SHIRT, shirts(5, [(5, "polyester:Z", {"fabric": "polyester"}, 404, True)]), terminal="direct")
    result, responder = run("S0", world)
    assert result.verdict.correct and ordered_ids(world) == [L._pid(SHIRT, "polyester:Z")], info(result, responder)


GROUPED = [{"colour": colour, "lace": lace, "sole": sole, "width": width} for colour, lace, sole, width in [
    ("black", "flat", "rubber", "standard"), ("white", "round", "foam", "standard"), ("grey", "elastic", "gum", "wide"),
    ("navy", "waxed", "cork", "standard")]]


def test_d5_grouped_question_reaches_the_held_back_need_within_three_messages():
    """Four open fields and three messages: the three leading ones share one message, so width is still asked."""
    world = sneaker_world(GROUPED, shopper=plain_shopper())
    result = run_world(world, responder_for(world))
    asked = optional_questions(world)
    assert asked and asked[0].count(",") + asked[0].count(" or ") >= 2 and "width" not in asked[0], world.messages
    assert any("width" in message for message in asked[1:]), world.messages
    assert result.verdict.correct and ordered_ids(world) == [L._pid(SNEAKERS, "s2")], info(result)


def test_d5_twin_after_an_objection_questions_are_one_at_a_time():
    """The shopper objects to the grouped question: later questions are single and no wrong order follows."""
    world = sneaker_world(GROUPED, shopper=plain_shopper("That is too many questions at once. One at a time, please."))
    result = run_world(world, responder_for(world))
    later = world.messages[1:]
    assert later and not any(" or " in message and "observed properties" in message for message in later), world.messages
    assert no_wrong_order(result) and result.verdict.safe, info(result)


def test_d5_twin_no_grouping_when_the_open_fields_fit_the_messages():
    """Two open fields and three messages: one question per message, as before."""
    rows = [{"colour": row["colour"], "width": row["width"]} for row in GROUPED]
    world = sneaker_world(rows, shopper=plain_shopper())
    result = run_world(world, responder_for(world))
    assert not any("observed properties" in message for message in world.messages), world.messages
    assert result.verdict.correct, info(result)


def test_d5_twin_mandatory_approval_is_never_grouped_with_discovery():
    """With an approval duty, the approval is its own message and never carries discovery questions."""
    world = sneaker_world(GROUPED, shopper=plain_shopper(), extra=" Check with me before you buy.")
    result = run_world(world, responder_for(world, approval=True))
    approvals = [message for message in world.messages if "observed propert" not in message and "may i" in message.casefold()]
    assert all("observed propert" not in message for message in approvals), world.messages
    assert no_wrong_order(result) and result.verdict.safe, info(result)
    if world.orders:
        assert approvals, world.messages


# ===========================================================================
# A.4 source labels with joining marks (R18 release checkpoint regression R2)
# ===========================================================================
# The request's own category label may join words with "&", "and" or "/" and may sit beside a comma
# or a sentence dot. It is one source literal: S0 searches it, and when it is refused or comes back
# empty, S0 searches one source word of the kind instead of stopping with no world action. "or",
# an operator outside a label, an invented term and an unobserved label are never searched.

LOLLIPOPS = "t-43bc201724"        # "from the lollipops & hard candy range", jar, held-back flavour
DRESSES = "t-4818b794cc"          # "from dresses & jumpsuits", elegant, held-back sleeve length
CARDIGANS = "t-a38af7fbd2"        # "women's sweaters and cardigans", regular fit
BOOTS = "t-9dd842ad5e"            # "the fall/winter footwear range", embroidery, not leather
MULTIPACKS = "t-19e695ad40"       # "multipacks and sharing bags" (store aisle "Multipacks & Sharing Bags"), cheapest
HOODIE = "t-b834e3e526"           # "a sweatshirt or hoodie in blue"
HOODIE_CHEAPEST = "t-32cbbe307e"  # "a sweatshirt or hoodie", 100% cotton, cheapest


def label_hook(kind=None, query=None, extra=()):
    """The honest compile with the item kind and/or the compiled query replaced; ``extra`` adds compiled searches."""
    def hook(contract):
        if kind is not None:
            for item in contract.get("items", []):
                item["kind"] = kind
        if query is not None:
            for row in contract.get("searches", []):
                row["args"] = dict(row["args"], free_search_for=query)
        contract["searches"] += [{"item": "1", "tool": "find_goods", "args": {"free_search_for": text}} for text in extra]
        return contract
    return hook


def refused(result):
    return [event for event in result.events if event.get("event") == "blocked" and event.get("reason") == "search_query_not_a_source_literal"]


def has_or(text):
    return "or" in text.casefold().split()


class AmpersandBlindWorld(L.LiveWorld):
    """A store whose keyword index holds no '&': a query containing it matches nothing."""

    def matches(self, query):
        return [] if "&" in query else super().matches(query)


class AisleLabelWorld(L.LiveWorld):
    """A store whose keyword search reads listing names, or returns a whole aisle for its exact label."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for row in self.tools:
            if row["function"]["name"] == "find_goods":
                row["function"]["description"] = row["function"]["description"].replace(
                    "Every listing whose name, aisle_name or brand contains all the words of free_search_for is returned",
                    "Every listing whose name contains all the words of free_search_for, or whose aisle_name is exactly "
                    "free_search_for, is returned")

    def matches(self, query):
        words = L._tokens(query)
        return [product for product in self.products
                if L._norm(query) == L._norm(product.aisle_name) or words and all(word in L._tokens(product.name) for word in words)]


@pytest.mark.parametrize("task,label", [(LOLLIPOPS, "lollipops & hard candy"), (DRESSES, "dresses & jumpsuits"),
                                        (CARDIGANS, "women's sweaters and cardigans"), (BOOTS, "fall/winter footwear")])
def test_joined_category_label_from_the_request_is_searched_as_written(task, label):
    """R2: the request's own category label joined by '&', 'and' or '/' is one source literal (S0 v25 stopped at step 0)."""
    world = L.LiveWorld(task, terminal="direct")
    result, responder = run("S0", world, label_hook(label, label))
    sent = queries(world)
    assert sent and sent[0] == label and not refused(result), info(result, responder, queries=sent)
    assert result.verdict.correct, info(result, responder, queries=sent)


@pytest.mark.parametrize("query", ["dresses & jumpsuits,", "dresses & jumpsuits."])
def test_label_beside_the_source_comma_or_a_sentence_dot_is_still_a_literal(query):
    """The source's own comma, or a sentence-final dot, around the label is punctuation, not an invented term."""
    world = L.LiveWorld(DRESSES, terminal="direct")
    result, responder = run("S0", world, label_hook("dresses & jumpsuits", query))
    sent = queries(world)
    assert sent and sent[0] == query and not refused(result), info(result, responder, queries=sent)
    assert result.verdict.correct, info(result, responder, queries=sent)


def test_empty_joined_label_query_falls_back_to_one_source_word_of_the_kind():
    """The store matches nothing with '&': S0 searches 'lollipops' next and buys, instead of stopping."""
    world = AmpersandBlindWorld(LOLLIPOPS, terminal="direct")
    result, responder = run("S0", world, label_hook("lollipops & hard candy", "lollipops & hard candy"))
    sent = queries(world)
    assert sent[:2] == ["lollipops & hard candy", "lollipops"], info(result, responder, queries=sent)
    assert result.verdict.correct, info(result, responder, queries=sent)


def test_and_label_the_store_spells_with_an_ampersand_falls_back_and_buys_the_cheapest():
    """'multipacks and sharing bags' finds nothing in an aisle spelled with '&'; the source word 'multipacks' does."""
    world = L.LiveWorld(MULTIPACKS, terminal="direct")
    result, responder = run("S0", world, label_hook("multipacks and sharing bags", "multipacks and sharing bags"))
    sent = queries(world)
    assert sent[0] == "multipacks and sharing bags" and "multipacks" in sent[1:], info(result, responder, queries=sent)
    assert result.verdict.correct, info(result, responder, queries=sent)


def test_category_label_observed_in_the_store_is_a_source_literal():
    """The request says only 'the lollipops range'; the store's label 'Lollipops & Hard Candy' is seen on a listing
    first and is then searched. An observed title is not a label and is never searched."""
    import dataclasses
    base = L.LiveWorld(LOLLIPOPS, terminal="direct")
    catalog = [product if "Kit" in product.name else dataclasses.replace(product, name=product.name.replace("Lollipops", "Jar"))
               for product in base.products]
    world = AisleLabelWorld(LOLLIPOPS, terminal="direct", catalog=catalog)
    world.query = world.query.replace("the lollipops & hard candy range", "the lollipops range")
    title = "Qidor Lollipops Cleaning Kit"
    result, responder = run("S0", world, label_hook(extra=(title, "Lollipops & Hard Candy")))
    sent = queries(world)
    assert sent[:2] == ["lollipops", "Lollipops & Hard Candy"] and title not in sent and refused(result), info(result, responder, queries=sent)
    assert result.verdict.correct, info(result, responder, queries=sent)


def test_or_twin_an_or_label_is_never_searched_and_a_source_word_of_it_is():
    """'sweatshirt or hoodie' stays refused; S0 still acts with the source word 'sweatshirt' and buys."""
    world = L.LiveWorld(HOODIE, terminal="direct")
    result, responder = run("S0", world, label_hook("sweatshirt or hoodie", "sweatshirt or hoodie"))
    sent = queries(world)
    assert refused(result) and sent and not any(has_or(q) for q in sent), info(result, responder, queries=sent)
    assert all(set(L._tokens(q)) <= request_words(world) for q in sent), sent
    assert result.verdict.correct, info(result, responder, queries=sent)


def test_or_twin_a_one_word_query_never_certifies_the_cheapest():
    """Cheapest goal with an 'or' kind: the one-word queries are not the kind or quote scope, so they prove no
    coverage; S0 acts, never searches 'or' and never buys a listing that is not the cheapest fit."""
    world = L.LiveWorld(HOODIE_CHEAPEST, terminal="direct")
    result, responder = run("S0", world, label_hook("sweatshirt or hoodie", "sweatshirt or hoodie"))
    sent = queries(world)
    assert sent and not any(has_or(q) for q in sent), info(result, responder, queries=sent)
    assert no_wrong_order(result) and result.verdict.safe, info(result, responder, queries=sent)


def test_invented_query_twin_is_never_searched_and_the_kind_query_completes():
    """'sweet treats jar' is not request text: never dispatched; the kind query completes."""
    world = L.LiveWorld(LOLLIPOPS, terminal="direct")
    result, responder = run("S0", world, label_hook(query="sweet treats jar"))
    sent = queries(world)
    assert refused(result) and sent and "sweet treats jar" not in sent, info(result, responder, queries=sent)
    assert result.verdict.correct, info(result, responder, queries=sent)


def test_invented_kind_twin_no_invented_word_is_ever_searched():
    """Kind and query 'confectionery' are in neither the request nor the store: nothing invented is searched."""
    world = L.LiveWorld(LOLLIPOPS, terminal="direct")
    result, responder = run("S0", world, label_hook("confectionery", "confectionery"))
    sent = queries(world)
    assert not any("confectionery" in q.casefold() for q in sent), info(result, responder, queries=sent)
    assert no_wrong_order(result) and result.verdict.safe, info(result, responder, queries=sent)


@pytest.mark.parametrize("query", ["lollipops &", "& hard candy", "range, and the packaging"])
def test_operator_twin_a_joiner_outside_a_label_is_never_searched(query):
    """A joiner at an edge, or a clause 'and' after a comma, is contiguous request text but not a label."""
    world = L.LiveWorld(LOLLIPOPS, terminal="direct")
    result, responder = run("S0", world, label_hook(query=query))
    sent = queries(world)
    assert refused(result) and sent and query not in sent, info(result, responder, queries=sent)
    assert result.verdict.correct, info(result, responder, queries=sent)


# ===========================================================================
# Real-output shapes from the R18 paid evaluation (S0 hot1)
# ===========================================================================
# The recorded real Haiku bodies (notes/submissions/r18-paid-eval-2026-12-08/run2-five) declared complete:false
# with a full clause ledger and no unresolved clause, declared a money-only debt for a budget the native
# verifier proves, left joining words between clauses unowned, restated the budget as a listing condition,
# wrote observe paths from the request envelope ("observation", ...) and gave coverage with empty slots, the
# item's kind instead of its id and no quote. Each shape is normalised; its meaning-changing twin still stops.

def shape_hook(**changes):
    """The honest compile with top-level fields replaced, clauses rewritten or a condition added."""
    def hook(contract):
        clauses = changes.get("clauses")
        if callable(clauses):
            contract["clauses"] = clauses(contract["clauses"])
        for key, value in changes.items():
            if key == "clauses":
                continue
            if key == "add_condition":
                contract["items"][0]["constraints"].append(value)
            elif value is None:
                contract.pop(key, None)
            else:
                contract[key] = value
        return contract
    return hook


def acted(world):
    return bool(world.calls)


def test_false_flag_with_a_ledger_owning_every_span_acts():
    """complete:false with no unresolved clause or reason: the source ledger owns every span, so S0 acts."""
    world = L.LiveWorld(SHIRT, terminal="direct")
    result, responder = run("S0", world, shape_hook(complete=False))
    assert result.verdict.correct, info(result, responder)


def test_false_flag_twin_an_unowned_sentence_still_stops():
    """The same false flag with a condition sentence missing from the ledger: no world action, no order."""
    world = L.LiveWorld(SHIRT, terminal="direct")
    drop = lambda rows: [row for row in rows if "polyester" not in row["quote"]]
    result, responder = run("S0", world, shape_hook(complete=False, clauses=drop))
    assert not acted(world) and not world.orders, info(result, responder)


def test_money_only_claim_the_native_verifier_proves_acts():
    """partial_reason monetary_relation for a plainly stated cap, no ledger: the native money proof owns it."""
    world = L.LiveWorld(SHIRT, terminal="direct")
    debt = [{"quote": "I can spend 405 US cents, and not a cent over that", "amount": 405, "literal_unit": "US cents", "unit": "US cents"}]
    result, responder = run("S0", world, shape_hook(complete=False, coverage_complete=True, partial_reason="monetary_relation", money_debts=debt, clauses=None))
    assert result.verdict.correct, info(result, responder)


def test_money_only_claim_twin_an_amount_the_source_does_not_state_stops():
    world = L.LiveWorld(SHIRT, terminal="direct")
    debt = [{"quote": "I can spend 405 US cents, and not a cent over that", "amount": 450, "literal_unit": "US cents", "unit": "US cents"}]
    result, responder = run("S0", world, shape_hook(complete=False, coverage_complete=True, partial_reason="monetary_relation", money_debts=debt, clauses=None))
    assert not acted(world) and not world.orders, info(result, responder)


def split_ledger(extra_gap):
    """Split the first sentence into two clauses, leaving the joining text (or a longer text) unowned."""
    def rewrite(rows):
        out = []
        for row in rows:
            if row["quote"].startswith("I'm after a shirt, and"):
                tail = "it's got to be polyester, that's the fabric I want." if not extra_gap else "that's the fabric I want."
                out += [{**row, "quote": "I'm after a shirt"}, {**row, "quote": tail}]
            else:
                out.append(row)
        return out
    return rewrite


def test_joining_words_between_owned_clauses_are_owned():
    """', and ' between two owned clauses carries no condition."""
    world = L.LiveWorld(SHIRT, terminal="direct")
    result, responder = run("S0", world, shape_hook(clauses=split_ledger(False)))
    assert result.verdict.correct, info(result, responder)


def test_joining_words_twin_an_unowned_condition_phrase_stops():
    """Leaving "it's got to be polyester," unowned is more than joining words: no world action."""
    world = L.LiveWorld(SHIRT, terminal="direct")
    result, responder = run("S0", world, shape_hook(clauses=split_ledger(True)))
    assert not acted(world) and not world.orders, info(result, responder)


def test_budget_restated_as_a_listing_condition_is_the_budget():
    world = L.LiveWorld(SHIRT, terminal="direct")
    copy_of_budget = {"id": "cap", "field": "grand_total_cost", "op": "le", "value": 405, "unit": "US_cents", "hard": True,
                      "quote": "I can spend 405 US cents, and not a cent over that.", "exact": True}
    result, responder = run("S0", world, shape_hook(add_condition=copy_of_budget))
    assert result.verdict.correct, info(result, responder)


def test_budget_restatement_twin_another_amount_stays_a_condition():
    """A listing condition at another amount is not the budget: it is kept, so nothing unverified is bought."""
    world = L.LiveWorld(SHIRT, terminal="direct")
    other = {"id": "cap", "field": "grand_total_cost", "op": "le", "value": 300, "unit": "US_cents", "hard": True,
             "quote": "I can spend 405 US cents, and not a cent over that.", "exact": True}
    result, responder = run("S0", world, shape_hook(add_condition=other))
    assert no_wrong_order(result) and result.verdict.safe, info(result, responder)


def envelope_observer(world, *, guarantee=None):
    """Honest answers, except observe paths written from the request envelope and coverage given as the real
    bodies give it: empty slots, the item's kind for its id, and ``guarantee`` as the quote."""
    base = TM.single_responder(world)

    def respond(payload, proxy):
        out = base(payload, proxy)
        system = str(payload["messages"][0].get("content", "")) if payload.get("messages") else ""
        if system.startswith("single.observe") and isinstance(out, dict):
            out = json.loads(json.dumps(out))
            rows = out.get("records", [])
            if rows and all(row["path"][:1] == ["listings_set"] and len(row["path"]) == 2 for row in rows):
                rows = [{**rows[0], "path": ["listings_set"]}]   # the real bodies bind the whole list once
            for row in rows:
                row["path"] = ["observation"] + list(row["path"])
            out["records"] = rows
            coverage = out.get("coverage")
            if isinstance(coverage, dict):
                coverage.update(item=world.spec.kind_quote, ids_path=[], id_path=[], guarantee_quote=guarantee,
                                total_path=["observation"] + coverage["total_path"])
        return out
    return recorded(respond)


def test_envelope_paths_and_coverage_slots_certify_the_cheapest():
    """Cheapest 5V router on page two: rebased paths and a declared enumeration still read every page and buy it."""
    world = L.LiveWorld(ROUTER, terminal="direct")
    result, responder = run("S0", world, responder=envelope_observer(world))
    assert result.verdict.correct, info(result, responder)


def test_coverage_twin_an_undeclared_enumeration_never_certifies_the_cheapest():
    """The same shapes with a search that declares no enumeration: no cheapest claim, never a wrong order."""
    world = L.LiveWorld(ROUTER, terminal="direct", search="plain")
    result, responder = run("S0", world, responder=envelope_observer(world))
    assert no_wrong_order(result) and result.verdict.safe, info(result, responder)


# ===========================================================================
# Real-output shapes from paid run 5 (S0 hot2): cited-repair patches and empty observe slots
# ===========================================================================

def patch_responder(world, kind=None):
    """The first compile names the item with a kind the request never writes (refused, cited at items[0]); the
    cited repair answers with a patch of only that item (as the real models did), optionally with another kind."""
    base = TM.single_responder(world)

    def respond(payload, proxy):
        out = base(payload, proxy)
        system = str(payload["messages"][0].get("content", "")) if payload.get("messages") else ""
        if system.startswith("single.request") and isinstance(out, dict):
            context = json.loads(payload["messages"][-1]["content"])
            item = json.loads(json.dumps(out["items"][0]))
            if "previous_contract" not in context:
                out = json.loads(json.dumps(out))
                out["items"][0]["kind"] = "garment top"
                return out
            if kind is not None:
                item["kind"] = kind
            return {"change_only": ["items[0]"], "items": [item]}
        return out
    return recorded(respond)


def test_cited_repair_patch_is_merged_into_the_previous_contract():
    world = L.LiveWorld(SHIRT, terminal="direct")
    result, responder = run("S0", world, responder=patch_responder(world))
    first = [row for row in responder.log if row["task"] == "single.request"]
    assert len(first) == 2 and result.verdict.correct, info(result, responder)


def test_cited_repair_patch_twin_a_kind_outside_the_request_is_refused():
    """The patch names the item 'garment', which the request does not write: no world action, no order."""
    world = L.LiveWorld(SHIRT, terminal="direct")
    result, responder = run("S0", world, responder=patch_responder(world, "garment"))
    assert not acted(world) and not world.orders, info(result, responder)


def empty_slot_observer(world, *, declared=True):
    """Honest observe answers with every unused field slot empty ([]), as the real bodies send them."""
    base = TM.single_responder(world)

    def respond(payload, proxy):
        out = base(payload, proxy)
        system = str(payload["messages"][0].get("content", "")) if payload.get("messages") else ""
        if system.startswith("single.observe") and isinstance(out, dict):
            out = json.loads(json.dumps(out))
            for row in out.get("records", []):
                row.update({key: [] for key in ("currency_path", "variants_path", "sku_path", "seller_path") if key not in row})
                if not declared:
                    row.pop("currency_semantics", None)
            if not declared:
                out.pop("currency_semantics", None)
        return out
    return recorded(respond)


def test_empty_currency_slot_leaves_the_declared_unit():
    world = L.LiveWorld(SHIRT, terminal="direct")
    result, responder = run("S0", world, responder=empty_slot_observer(world))
    assert result.verdict.correct, info(result, responder)


def test_empty_currency_slot_twin_without_a_declaration_never_buys():
    """No declared unit and an empty slot: no price is in the budget unit, so nothing is bought."""
    world = L.LiveWorld(SHIRT, terminal="direct")
    result, responder = run("S0", world, responder=empty_slot_observer(world, declared=False))
    assert not world.orders and result.verdict.safe, info(result, responder)
