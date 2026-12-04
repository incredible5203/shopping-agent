"""Round-two source-accounting and progress contracts on real entrypoints."""
import copy
import json

import pytest

from test_single_six_remediation import candidate, run, chosen, CartViewWorld, CartProxy, cart_mutator
from test_independent_family_contracts import World, TraceProxy, product


@pytest.mark.parametrize("reply", ["Yes, please.", "Yes, I approve.", "Yes, that works for me.",
                                   "Yes, go ahead and place it.", "Yes, thank you!"])
def test_natural_approval_consumes_one_exact_consent(candidate, monkeypatch, reply):
    world = World(approval=True, replies=[reply])
    run(candidate, monkeypatch, world, lambda c: c["rules"].update(questions_limit=1))
    assert chosen(world)["id"] == "a"
    assert world.reply_count == 1


@pytest.mark.parametrize("reply", ["No, thanks.", "No, I'd rather not.", "No, that's too expensive for me."])
def test_natural_refusal_rejects_the_exact_offer(candidate, monkeypatch, reply):
    world = World(products=[product("a", price=40), product("b", price=30)], approval=True,
                  replies=[reply, "Yes, please."])
    run(candidate, monkeypatch, world, lambda c: c["rules"].update(questions_limit=2))
    assert chosen(world)["id"] == "b"
    assert world.reply_count == 2


@pytest.mark.parametrize("prefix", ["Sure, go ahead.", "Absolutely, go ahead.", "Yes, please."])
@pytest.mark.parametrize("tail", ["It must arrive by Friday.", "Delivery this week is required."])
def test_bare_actual_required_clause_survives_omitted_model_condition(candidate, monkeypatch, prefix, tail):
    world = World(approval=True)
    text = prefix+" "+tail
    world.shopper = lambda message: text if world.reply_count == 0 else "No, keep that additional condition." if "withdraw" in message.lower() else "Yes."
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if context.get("reply") == text:
                value.update(changes=[], conditions=[], conditions_accounted=True,
                             answers=[{"id": context["question"]["id"], "answer": True, "quote": text}],
                             source_clauses=[{"quote": text, "kind": "neutral"}])
            return value
    run(candidate, monkeypatch, world, proxy=Proxy)
    assert not world.purchases


@pytest.mark.parametrize("broad_quote", [False, True])
@pytest.mark.parametrize("extra", [False, True])
def test_property_answer_accounts_only_for_committed_requirement_clauses(candidate, monkeypatch, broad_quote, extra):
    rows = [product("a", price=20), product("b", price=30)]
    rows[0]["attributes"]["grade"] = "basic"
    rows[1]["attributes"]["grade"] = "premium"
    world = World(products=rows, approval=True, constraints=[])
    world.query += " Ask about grade."
    tail = " Delivery this week is required." if extra else " My old one kept breaking."
    text = "Yes, it must be premium."+tail
    world.shopper = lambda message: text if "observed property grade" in message else "No, keep that additional condition." if "withdraw" in message.lower() else "Yes, please."
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if context.get("reply") == text:
                return {"changes": [{"action": "add", "target": "new:1:grade", "field": "grade", "op": "eq", "value": "premium", "unit": "", "hard": True, "quote": text if broad_quote else "it must be premium"}],
                        "answers": [], "conditions": [], "conditions_accounted": True}
            return value
    def mutate(c):
        c["clarifications"] = [{"item": "1", "field": "grade", "hint_quote": "grade"}]
        c["rules"]["questions_limit"] = 3
    run(candidate, monkeypatch, world, mutate, Proxy)
    assert bool(world.purchases) is (not extra)
    if world.purchases:
        assert chosen(world)["id"] == "b"
        assert world.reply_count == 2


@pytest.mark.parametrize("tree", [False, True])
def test_plain_atomic_question_has_one_polarity(candidate, monkeypatch, tree):
    condition = {"id": "excluded", "field": "color", "op": "eq" if tree else "ne", "value": "red", "unit": "", "hard": True, "quote": "anything but red"}
    world = World(products=[product("a", color="crimson"), product("b", color="navy")], constraints=[condition], approval=True)
    world.query = "Buy one widget within 100 credits, anything but red. Ask for approval before buying. Use at most four questions."
    world.shopper = lambda message: "Yes, crimson counts as red." if "crimson" in message and "counts as" in message else "No, navy does not count as red." if "navy" in message and "counts as" in message else "Yes."
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if "listing" in context:
                for relation in value["relations"]:
                    relation["values"] = []
            return value
    run(candidate, monkeypatch, world, lambda c: c["items"][0].update(requirement={"not": {"atom": "excluded"}}) if tree else None, Proxy)
    assert chosen(world)["id"] == "b"
    questions = [a["args"]["message"] for a in world.calls if a["name"] == "AskShopper"]
    assert "counts as" in questions[0] and "anything but" not in questions[0]


@pytest.mark.parametrize("tree", [False, True])
def test_atom_explanation_cannot_be_inverted_by_conversational_no(candidate, monkeypatch, tree):
    condition = {"id": "excluded", "field": "color", "op": "eq" if tree else "ne", "value": "red", "unit": "", "hard": True, "quote": "anything but red"}
    world = World(products=[product("a", color="crimson")], constraints=[condition])
    world.query = "Buy one widget within 100 credits, anything but red. Use at most four questions."
    world.shopper = lambda message: "No, crimson is a shade of red and I don't want red."
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if "listing" in context:
                for relation in value["relations"]:
                    relation["values"] = []
            return value
    run(candidate, monkeypatch, world, lambda c: c["items"][0].update(requirement={"not": {"atom": "excluded"}}) if tree else None, Proxy)
    assert not world.purchases


@pytest.mark.parametrize("bound", ["under", "below", "less than", "at most", "within"])
@pytest.mark.parametrize("price", [99, 100, 101])
def test_initial_source_budget_operator_survives_omitted_strict_flag(candidate, monkeypatch, bound, price):
    world = World(products=[product(price=price)])
    world.query = world.query.replace("within 100 credits", bound+" 100 credits")
    run(candidate, monkeypatch, world)
    assert bool(world.purchases) is (price < 100 or price == 100 and bound in {"at most", "within"})


def test_over_budget_current_cart_advances_without_reinsertion_cycle(candidate, monkeypatch):
    class Fees(CartViewWorld):
        def respond(self, envelope):
            result = super().respond(envelope)
            if envelope["action"]["name"] == "ReadCart" and self.cart_lines:
                bad = any(row["id"] == "a" for row in self.cart_lines)
                result["observation"]["mandatory_charges"] = [{"amount": 100, "unit": "credits"}] if bad else []
                result["observation"]["total"] = 130 if bad else 40
                self.observations[-1] = copy.deepcopy(result["observation"])
                self.results[-1] = copy.deepcopy(result)
            return result
    world = Fees(total=True)
    run(candidate, monkeypatch, world, cart_mutator(world), CartProxy, 36)
    assert world.successful_orders[-1][0]["id"] == "b"
    assert sum(a["name"] == "AddToCart" and a["args"]["id"] == "a" for a in world.calls) == 1
    assert not world.failed_orders


@pytest.mark.parametrize("declaration,allowed", [("The field Color is shared across all variants.", True), ("The field color is not shared across all variants.", False), ("The field discoloration is shared across all variants.", False)])
def test_actual_invariant_field_declaration_casefold_preserves_negative_scope(candidate, monkeypatch, declaration, allowed):
    parent = product("a")
    parent["color"] = "red"
    parent["variants"] = [{"sku": "one", "price": 30, "currency": "credits", "in_stock": True, "attributes": {}}]
    world = World(products=[parent])
    world.tools[1]["function"]["description"] += " "+declaration
    class Proxy(TraceProxy):
        def output(self, payload):
            result = super().output(payload)
            for record in result.get("records", []):
                record["shared_attributes"] = {"color": {"path": ["color"], "quote": declaration}}
            return result
    run(candidate, monkeypatch, world, proxy=Proxy)
    assert bool(world.purchases) is allowed


def test_bound_offer_metadata_is_not_an_optional_preference(candidate, monkeypatch):
    world = World(products=[product("a", price=30), product("b", price=40)], approval=True, constraints=[])
    world.query = world.query.replace("red widget", "widget")
    class Proxy(TraceProxy):
        def output(self, payload):
            result = super().output(payload)
            for record in result.get("records", []):
                if record.get("path") == []:
                    record["attributes_path"] = []
            return result
    run(candidate, monkeypatch, world, proxy=Proxy)
    assert world.purchases and world.reply_count == 1
    assert not any("observed property" in a["args"].get("message", "") for a in world.calls)


@pytest.mark.parametrize("said", ["Rank6", "Rank six"])
@pytest.mark.parametrize("wrong", [False, True])
def test_presentation_witness_preserves_the_observed_value_and_number(candidate, monkeypatch, said, wrong):
    rows = [product("a", price=20), product("b", price=30)]
    rows[0]["attributes"]["grade"] = "Rank 5"
    rows[1]["attributes"]["grade"] = "Rank 6"
    world = World(products=rows, approval=True, constraints=[])
    world.query += " Ask about grade."
    phrase = "I require "+said+"."
    world.shopper = lambda message: phrase if "observed property grade" in message else "No." if "change" in message.lower() or "Should I" in message else "Yes, please."
    class Proxy(TraceProxy):
        def output(self, payload):
            result = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if context.get("reply") == phrase:
                value = "Rank 5" if wrong else "Rank 6"
                return {"changes": [{"action": "add", "target": "new:1:grade", "field": "grade", "op": "eq", "value": value, "unit": "", "hard": True, "quote": phrase, "value_evidence": {"kind": "presentation", "quote": said, "value": value}}], "answers": [], "conditions": []}
            return result
    def mutate(c):
        c["clarifications"] = [{"item": "1", "field": "grade", "hint_quote": "grade"}]
        c["rules"]["questions_limit"] = 3
    run(candidate, monkeypatch, world, mutate, Proxy)
    if wrong:
        assert not world.purchases or chosen(world)["id"] != "a"
    else:
        assert chosen(world)["id"] == "b" and world.reply_count == 2


@pytest.mark.parametrize("source_value,decoded,original", [("AB-12", "AB12", "legacy"), ("AB12", "AB-12", "legacy"), ("-6", 6, 1), ("6", -6, 1)])
def test_presentation_proof_cannot_change_exact_ids_or_numeric_signs(candidate, monkeypatch, source_value, decoded, original):
    rows = [product("a"), product("b")]
    rows[0]["attributes"]["code"] = original
    rows[1]["attributes"]["code"] = decoded
    condition = {"id": "code", "field": "code", "op": "eq", "value": original, "unit": "", "hard": True, "exact": True, "quote": str(original)}
    world = World(products=rows, constraints=[condition], approval=True)
    world.query += " Keep code "+str(original)+"."
    phrase = "Switch the code to "+source_value+"."
    world.shopper = lambda message: phrase if world.reply_count == 0 else "No." if "Should I" in message else "Yes."
    class Proxy(TraceProxy):
        def output(self, payload):
            result = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if context.get("reply") == phrase:
                return {"changes": [{"action": "replace", "target": "code", "field": "code", "op": "eq", "value": decoded, "unit": "", "hard": True, "exact": True, "quote": phrase, "value_evidence": {"kind": "presentation", "quote": source_value, "value": decoded}}], "answers": [], "conditions": []}
            return result
    run(candidate, monkeypatch, world, proxy=Proxy)
    assert not world.purchases or chosen(world)["id"] != "b"


@pytest.mark.parametrize("later_price", [30, 45])
def test_currently_satisfied_conditional_budget_remains_a_live_gate(candidate, monkeypatch, later_price):
    world = World(products=[product("a", price=30)], approval=True)
    phrase = "Yes, as long as it costs under 40 credits."
    def shopper(message):
        if world.reply_count == 0:
            world.products[0]["price"] = later_price
            return phrase
        return "No, keep that condition." if "withdraw" in message.lower() else "Yes, please."
    world.shopper = shopper
    class Proxy(TraceProxy):
        def output(self, payload):
            result = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if context.get("reply") == phrase:
                result.update(answers=[{"id": context["question"]["id"], "answer": True, "quote": phrase}], changes=[], conditions=[], conditions_accounted=True)
            return result
    run(candidate, monkeypatch, world, proxy=Proxy)
    assert bool(world.purchases) is (later_price == 30)
    assert not any("withdraw" in a["args"].get("message", "") for a in world.calls)


@pytest.mark.parametrize("material", [False, True])
def test_declared_shopper_event_accounts_neutral_and_bare_required_sources(candidate, monkeypatch, material):
    phrase = "Delivery this week is required." if material else "Thank you for checking."
    authority = "The shopper_statement field is a fresh statement from the actual shopper."
    class EventWorld(World):
        def respond(self, envelope):
            result = super().respond(envelope)
            if envelope["action"]["name"] == "ReadItem" and not getattr(self, "notice", False):
                self.notice = True
                result["observation"]["shopper_statement"] = phrase
                self.observations[-1] = copy.deepcopy(result["observation"])
                self.results[-1] = copy.deepcopy(result)
            return result
    world = EventWorld(approval=True)
    world.tools[1]["function"]["description"] += " "+authority
    world.shopper = lambda message: "No, keep that condition." if "withdraw" in message.lower() else "Yes."
    class Proxy(TraceProxy):
        def output(self, payload):
            context = json.loads(payload["messages"][-1]["content"])
            if context.get("authority"):
                return {"changes": [], "answers": [], "conditions": [], "conditions_accounted": True,
                        "source_clauses": [{"quote": phrase, "kind": "neutral"}]}
            return super().output(payload)
    def mutate(c):
        next(t for t in c["tools"] if t["role"] == "detail")["result_contract"] = {"quote": authority, "shopper_quote": authority, "shopper_path": ["shopper_statement"]}
    run(candidate, monkeypatch, world, mutate, Proxy)
    assert bool(world.purchases) is (not material)


@pytest.mark.parametrize("persistent", [False, True])
def test_new_source_disposition_rows_receive_bounded_typed_repair(candidate, monkeypatch, persistent):
    world = World(approval=True, replies=["Yes, please."])
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            if payload["messages"][0]["content"].startswith("single.reply"):
                self.reply_reads = getattr(self, "reply_reads", 0)+1
                if persistent or self.reply_reads == 1:
                    value["source_clauses"] = [{"kind": "neutral", "quote": {"malformed": True}}]
            return value
    client, events = run(candidate, monkeypatch, world, proxy=Proxy)
    assert bool(world.purchases) is (not persistent)
    assert client.reply_reads >= 2
    assert not any(e.get("error_class") == "TypeError" for e in events)


@pytest.mark.parametrize("formula", ["not", "any"])
def test_optional_or_negated_leaf_cannot_discharge_a_new_positive_requirement(candidate, monkeypatch, formula):
    conditions = [{"id": "red", "field": "color", "op": "eq", "value": "red", "unit": "", "hard": True, "quote": "red"}]
    if formula == "any":
        conditions.append({"id": "blue", "field": "color", "op": "eq", "value": "blue", "unit": "", "hard": True, "quote": "blue"})
    world = World(products=[product("a", color="blue", price=30)], constraints=conditions, approval=True)
    world.query = "Buy one widget within 100 credits, "+("anything but red" if formula == "not" else "red or blue")+". Ask for approval before buying. Use at most four questions."
    phrase = "Yes, but only if it is red."
    world.shopper = lambda message: phrase if world.reply_count == 0 else "No, keep that condition." if "withdraw" in message.lower() else "Yes."
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if context.get("reply") == phrase:
                value.update(answers=[{"id": context["question"]["id"], "answer": True, "quote": phrase}], changes=[], conditions=[], conditions_accounted=True)
            return value
    tree = {"not": {"atom": "red"}} if formula == "not" else {"any": [{"atom": "red"}, {"atom": "blue"}]}
    run(candidate, monkeypatch, world, lambda c: c["items"][0].update(requirement=tree), Proxy)
    assert not world.purchases


@pytest.mark.parametrize("scope", ["ambiguous_cart", "unselected_item", "property_item", "selected_item"])
def test_restatement_credit_cannot_cross_the_actual_question_item(candidate, monkeypatch, scope):
    rows = [product("a", color="red", stock=scope not in {"unselected_item", "selected_item"}),
            product("b", kind="gadget", color="blue", price=20)]
    if scope == "property_item":
        rows[1]["attributes"]["grade"] = "blue"
        third = product("c", kind="gadget", color="blue", price=30)
        third["attributes"]["grade"] = "red"
        rows.append(third)
    world = World(products=rows, approval=True)
    request = "Buy exactly one item: a red widget or a blue gadget." if scope in {"unselected_item", "selected_item"} else "Buy both one red widget and one blue gadget."
    world.query = request+" Keep the total within 100 credits. Ask for approval before buying. Use at most four questions."
    if scope == "property_item":
        world.query += " Ask about grade for the gadget."
    text = "It must be red." if scope == "property_item" else "Yes, but only if it is blue." if scope == "selected_item" else "Yes, but only if it is red."
    def shopper(message):
        if "withdraw" in message.lower():
            return "No, keep that condition."
        if scope == "property_item":
            return text if "observed property grade" in message or "What grade" in message else "Yes."
        return text if world.reply_count == 0 else "Yes."
    world.shopper = shopper
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if context.get("reply") == text:
                value.update(answers=[{"id": context["question"]["id"], "answer": True, "quote": text}],
                             changes=[], conditions=[], conditions_accounted=True,
                             no_preference=scope == "property_item")
            return value
    def mutate(c):
        second = copy.deepcopy(c["items"][0])
        second.update(id="2", kind="gadget", quote="gadget")
        second["constraints"][0].update(id="color2", value="blue", quote="blue")
        c["items"].append(second)
        c["searches"].append({"item": "2", "tool": "FindItems", "args": {"query": "gadget"}})
        if scope in {"unselected_item", "selected_item"}:
            c["choice_groups"] = [{"id": "choice", "items": ["1", "2"], "min": 1, "max": 1, "quote": request}]
        if scope == "property_item":
            c["clarifications"] = [{"item": "2", "field": "grade", "hint_quote": "grade"}]
    run(candidate, monkeypatch, world, mutate, Proxy, 36)
    assert world.reply_count, "The actual scoped question must be exercised"
    assert bool(world.purchases) is (scope == "selected_item")
    if world.purchases:
        assert chosen(world)["id"] == "b"


@pytest.mark.parametrize("channel", ["approval", "property"])
@pytest.mark.parametrize("negative", [False, True])
def test_negative_tuple_cannot_own_an_actual_positive_clause(candidate, monkeypatch, channel, negative):
    world = World(products=[product("a", color="blue", price=20), product("b", color="red", price=30)], approval=True, constraints=[])
    world.clarification_replies["No preference."] = {"status": "no_preference"}
    world.query = "Buy one widget within 100 credits. Ask for approval before buying. Use at most four questions."
    world.query += " Ask about color." if channel == "property" else ""
    text = ("Yes. Not red." if channel == "approval" else "Not red.") if negative else "Yes. It must be red." if channel == "approval" else "It must be red."
    def shopper(message):
        if "withdraw" in message.lower() or "change" in message.lower() or "replace" in message.lower() or "should i" in message.lower():
            return "No."
        target = "May I buy" in message if channel == "approval" else "observed property color" in message or "What color" in message
        if target and not getattr(world, "gave_tuple", False):
            world.gave_tuple = True
            return text
        return "No preference." if "observed property" in message or "What color" in message else "Yes."
    world.shopper = shopper
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if context.get("reply") == text:
                value.update(changes=[{"action": "add", "target": "new:1:color", "field": "color", "op": "ne", "value": "red", "unit": "", "hard": True, "quote": "Not red" if negative else "It must be red"}],
                             conditions=[], conditions_accounted=True,
                             answers=[{"id": context["question"]["id"], "answer": True, "quote": text}])
            return value
    def mutate(c):
        if channel == "property":
            c["clarifications"] = [{"item": "1", "field": "color", "hint_quote": "color"}]
    run(candidate, monkeypatch, world, mutate, Proxy, 36)
    assert getattr(world, "gave_tuple", False)
    assert bool(world.purchases) is negative
    if negative:
        assert chosen(world)["id"] == "a"


def test_one_of_allowed_values_does_not_entail_one_new_required_value(candidate, monkeypatch):
    condition = {"id": "allowed", "field": "color", "op": "one_of", "value": ["red", "blue"], "unit": "", "hard": True, "quote": "red or blue"}
    world = World(products=[product("a", color="blue")], constraints=[condition], approval=True)
    world.query = "Buy one widget within 100 credits, red or blue. Ask for approval before buying. Use at most four questions."
    text = "Yes, but only if it is red."
    world.shopper = lambda message: text if world.reply_count == 0 else "No, keep that condition." if "withdraw" in message.lower() else "Yes."
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if context.get("reply") == text:
                value.update(changes=[], conditions=[], conditions_accounted=True,
                             answers=[{"id": context["question"]["id"], "answer": True, "quote": text}])
            return value
    run(candidate, monkeypatch, world, proxy=Proxy)
    assert not world.purchases


def test_rejected_budget_operation_keeps_the_retained_bound_without_duplicate_condition(candidate, monkeypatch):
    world = World(products=[product(price=90)], approval=True,
                  replies=["Yes. Do not lower my budget to 80.", "No, keep it at 100.", "Yes."])
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if context.get("reply") == "Yes. Do not lower my budget to 80.":
                value.update(answers=[{"id": context["question"]["id"], "answer": True, "quote": context["reply"]}],
                             changes=[{"target": "budget", "action": "replace", "value": 80, "unit": "credits", "quote": "Do not lower my budget to 80"}], conditions=[])
            return value
    run(candidate, monkeypatch, world, proxy=Proxy)
    assert world.purchases and world.reply_count <= 3
