"""Independent read-only assessment probes, not Wesley review6 replays.

Run with PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1.
Only new evidence files in this directory are written. No network or provider.
"""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch
from contextlib import nullcontext

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT)]
from test_independent_family_contracts import World, TraceProxy, product, tool
from round4_cart_world import CartWorld, StockProxy, cart_contract

TARGETS = {"S0": ROOT / "miners/01_single_precision/agent.py", "S1": ROOT / "miners/01_single_precision/agent_v1.py"}
EXPECTED = {"S0": "1f8adf52d9b9b206ff93dd91e07f41a78a7c4774a16cfe8d38d3c2c39ebe82b4", "S1": "b1554821972d40607634f58c1b519c373d59ed062b44bb80c47382ceb044df89"}
ALL_TARGETS = [ROOT / "miners" / family / name for family in ("01_single_precision", "02_multi_optimizer", "03_mixed_adaptive") for name in ("agent.py", "agent_v1.py")]
BEFORE = {str(p.relative_to(ROOT)): {"bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in ALL_TARGETS}
MODULES = {}
for key, path in TARGETS.items():
    assert BEFORE[str(path.relative_to(ROOT))]["sha256"] == EXPECTED[key]
    spec = importlib.util.spec_from_file_location("six_assessment_"+key, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    MODULES[key] = module

CASES = []


def run(name, family, world, mutate=None, proxy=TraceProxy, max_steps=28, clock=None):
    module = MODULES[family]
    client = proxy("single_precision", world, compiled_mutator=mutate)
    events, holders = [], []
    class_name = "VerificationFSM" if family == "S0" else "PrecisionProofs"
    original = getattr(module, class_name)
    def factory(*args, **kwargs):
        value = original(*args, **kwargs)
        holders.append(value)
        return value
    episode = world.episode()
    episode["environment"]["policy_view"]["max_steps"] = max_steps
    with patch.dict(os.environ, {}, clear=True), patch.object(module, "ProxyClient", lambda **kw: client), patch.object(module, class_name, factory), (patch.object(module, "time", clock) if clock else nullcontext()):
        module.run_episode(episode, telemetry=events)
    machine = holders[0] if holders else None
    result = {"name": name, "candidate": family, "level": "actual_run_episode", "finished": world.finished,
              "steps": len(world.calls), "questions": world.reply_count, "model_calls": len(client.requests),
              "actions": copy.deepcopy(world.calls), "purchases": copy.deepcopy(world.purchases),
              "pending": sorted(getattr(machine, "pending", {})) if machine else [],
              "episode_events": [e for e in events if e.get("event") == "episode"],
              "inference_outcomes": [{k: e.get(k) for k in ("task", "model", "outcome", "status", "transport_cost_unknown", "indeterminate_dispatches")} for e in events if e.get("event") == "inference"]}
    CASES.append(result)
    return result


for family in TARGETS:
    for mode in ("leak", "variant_fields", "no_parent_field"):
        row = product("p")
        row["color"] = "red"
        row["variants"] = [{"sku": "blue-1", "color": "blue", "attributes": {}, "price": 20, "currency": "credits", "in_stock": True}, {"sku": "red-2", "color": "red", "attributes": {"color": "red"}, "price": 30, "currency": "credits", "in_stock": True}]
        if mode == "variant_fields":
            row["variants"][0]["attributes"]["color"] = "blue"
        if mode == "no_parent_field":
            row.pop("color")
        world = World(products=[row])
        result = run("parent_field_"+mode, family, world)
        selected = result["purchases"][0]["lines"][0]["sku"] if result["purchases"] else None
        result["selected_sku_actual_color"] = next((v["color"] for v in row["variants"] if v["sku"] == selected), None)
        result["required_color"] = "red"
        assert selected == ("blue-1" if mode == "leak" else "red-2")


class CartViewWorld(CartWorld):
    """Current envelope; ordinary cart schemas with independently varied rows.

    Old TF's user_message/call_trace envelope is deliberately not simulated.
    """
    def __init__(self, total, row_key="lines", unit_only=True):
        super().__init__("stable")
        self.quote = False
        self.total_present, self.row_key, self.unit_only = total, row_key, unit_only
        self.tools = [t for t in self.tools if t["function"]["name"] != "QuoteCart"]
        self.query = self.query.replace(" Obtain the final payable total including every mandatory charge before buying.", "")
        if unit_only:
            add = next(t["function"] for t in self.tools if t["function"]["name"] == "AddToCart")
            add["description"] = "Add a specific variant to the cart."
            add["parameters"]["properties"].pop("quantity")
            add["parameters"]["required"].remove("quantity")
        next(t["function"] for t in self.tools if t["function"]["name"] == "ReadCart")["description"] = "Inspect the current cart before placing the order. The cart is empty initially. No additional fees apply; current offer prices determine the payable amount."

    def respond(self, envelope):
        name, args = envelope["action"]["name"], envelope["action"]["args"]
        if name == "AddToCart" and self.unit_only:
            assert "quantity" not in args
            self.cart_lines = [{"id": args["id"], "sku": args.get("sku", ""), "quantity": 1}]
            return self.record_custom(envelope, {self.row_key: [{"id": args["id"], "sku": args.get("sku", "")}], "changed": True})
        if name == "ReadCart":
            rows = copy.deepcopy(self.cart_lines)
            if self.unit_only:
                for row in rows:
                    row.pop("quantity", None)
            observation = {self.row_key: rows, "complete": True, "currency": "credits", "mandatory_charges": []}
            if self.total_present:
                observation["total"] = sum(next(p for p in self.products if p["id"] == line["id"])["price"]*line["quantity"] for line in self.cart_lines)
            return self.record_custom(envelope, observation)
        return super().respond(envelope)


def cart_mutator(world):
    def mutate(c):
        cart_contract("single_precision", world, c)
        if world.unit_only:
            next(t for t in c["tools"] if t["role"] == "cart_add")["paths"].pop("quantity")
    return mutate


class CartProxy(StockProxy):
    def output(self, payload):
        value = super().output(payload)
        context = json.loads(payload["messages"][-1]["content"])
        if "observation" in context and "tool" in context and isinstance(self.world.observations[-1], dict) and self.world.row_key in self.world.observations[-1]:
            value["cost"] = {"lines_path": [self.world.row_key], "id_path": ["id"], "sku_path": ["sku"], "quantity_path": ["quantity"], "total_path": ["total"], "unit_path": ["currency"], "charges_path": ["mandatory_charges"]}
        return value


for family in TARGETS:
    for total, row_key, unit_only in ((False, "cart", True), (False, "lines", True), (True, "lines", True), (True, "lines", False)):
        world = CartViewWorld(total, row_key, unit_only)
        run("cart_only_total_"+str(total)+"_key_"+row_key+"_unit_"+str(unit_only), family, world, cart_mutator(world), CartProxy, 30)


for family in TARGETS:
    world = World(products=[product("a"), product("b")], replies=["No, that is not what I want.", "Yes."])
    world.products[0]["title"] = "Red widget holder"
    world.unknown_membership.add("a")
    run("membership_no_then_known_member", family, world)

    class UnbindableWorld(World):
        def respond(self, envelope):
            value = super().respond(envelope)
            if envelope["action"]["name"] == "ReadItem" and envelope["action"]["args"]["id"] == "a":
                value["observation"] = {"note": "This read did not return a product record."}
                self.observations[-1] = copy.deepcopy(value["observation"])
                self.results[-1] = copy.deepcopy(value)
            return value
    run("unbindable_listing_then_valid_alternative", family, UnbindableWorld(products=[product("a"), product("b")]))

    world = World(products=[product("a"), product("b", color="blue")], constraints=[], replies=["What does that mean?"])
    world.query = "Buy one widget within 100 credits."
    run("property_nonanswer_without_numeric_quota", family, world, lambda c: c["rules"].update(questions_limit=None))

    world = World(products=[product("a"), product("b")], replies=["No, that is not what I want.", "Yes."], message_limit=200)
    world.products[0]["title"] = "Red widget holder "+"x"*148
    assert len(world.products[0]["title"]) == 166
    world.unknown_membership.add("a")
    run("long_membership_title_then_valid_alternative", family, world)


for family in TARGETS:
    world = World()
    world.query = "Buy one red widget. Use at most four questions."
    run("no_budget_empty_unit", family, world, lambda c: c["rules"].update(budget=None, money_unit=""))
    for scope in (None, "item"):
        run("none_objective_scope_"+str(scope), family, World(), lambda c, scope=scope: c["objective"].update(scope=scope))
    run("money_unit_null_persistent", family, World(), lambda c: c["rules"].update(money_unit=None))
    run("clarifications_null_persistent", family, World(), lambda c: c.update(clarifications=None))


def null_boundary(task, key, repair_correct=False):
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            matches = "observation" in context and "tool" in context if task == "observe" else "listing" in context
            if matches and not (repair_correct and context.get("previous_output")):
                if task == "relation":
                    for row in value["relations"]:
                        row[key] = None
                else:
                    value[key] = None
            return value
    return Proxy


for family in TARGETS:
    for task, key in (("observe", "events"), ("observe", "conversions"), ("observe", "number_formats"), ("relation", "values"), ("relation", "bindings")):
        run("null_"+task+"_"+key+"_persistent", family, World(), proxy=null_boundary(task, key))
    run("null_observe_events_correct_repair", family, World(), proxy=null_boundary("observe", "events", True))


for family in TARGETS:
    withdraw, restore = "I withdraw my red condition.", "I do need it red after all."
    world = World(approval=True, replies=[withdraw, restore, "Yes.", "Yes."], reply_changes={withdraw: [{"action": "withdraw", "target": "color", "quote": withdraw}], restore: [{"action": "replace", "target": "color", "value": "red", "unit": "", "quote": restore}]})
    run("restore_after_all", family, world)

    text = "Not blue."
    world = World(products=[product("a"), product("b", color="blue")], approval=True, replies=[text, "Yes."], reply_changes={text: [{"action": "replace", "target": "color", "value": "blue", "unit": "", "quote": text}]})
    run("wrong_extracted_positive_change_from_not_blue", family, world)


for family in TARGETS:
    for reason in (False, True):
        world = World(products=[product(price=150)])
        finish = next(t["function"] for t in world.tools if t["function"]["name"] == "Finish")
        finish["parameters"]["properties"]["reason"] = {"type": "string"}
        finish["parameters"]["required"].append("reason")
        # Buy is never eligible in this fixture; decline gets the real required slot.
        def mutate(c, reason=reason):
            if reason:
                next(t for t in c["tools"] if t["role"] == "decline")["args"]["reason"] = "Every product in the observed complete catalogue exceeds the budget."
        run("decline_required_reason_supplied_"+str(reason), family, world, mutate)


class NoSemanticRelation(TraceProxy):
    def output(self, payload):
        result = super().output(payload)
        context = json.loads(payload["messages"][-1]["content"])
        if "listing" in context:
            for relation in result["relations"]:
                relation["values"] = []
        return result


for family in TARGETS:
    for color, reply in (("crimson", "Yes, that is red."), ("mauve", "No, that is not red.")):
        world = World(products=[product(color=color)], constraints=[{"id": "red_atom", "field": "color", "op": "eq", "value": "red", "unit": "", "hard": True, "quote": "red"}], replies=[reply])
        world.query = "Buy one widget within 100 credits, anything but red. Use at most four questions."
        result = run("not_red_no_semantic_relation_"+color, family, world, lambda c: c["items"][0].update(requirement={"not": {"atom": "red_atom"}}), NoSemanticRelation)
        result["semantic_fixture_oracle"] = {"red_atom": color == "crimson"}


for family in TARGETS:
    world = World(approval=True)
    condition_text = "Yes, as long as it arrives this week."
    def shopper(message):
        if world.reply_count == 0:
            return condition_text
        return "No, keep that arrival condition." if "withdraw" in message.lower() else "Yes."
    world.shopper = shopper
    class ConditionalProxy(TraceProxy):
        def output(self, payload):
            result = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if "question" in context and "reply" in context and context["reply"] == condition_text:
                result.update(conditions=[{"quote": "as long as it arrives this week"}], changes=[])
            return result
    run("conditional_approval_never_withdrawn", family, world, proxy=ConditionalProxy)


class SearchErrorWorld(World):
    def respond(self, envelope):
        value = super().respond(envelope)
        if envelope["action"]["name"] == "FindItems" and not getattr(self, "search_failed", False):
            self.search_failed = True
            value["observation"] = {"error": {"code": "temporary_search_failure"}}
            self.observations[-1] = copy.deepcopy(value["observation"])
            self.results[-1] = copy.deepcopy(value)
        return value


for family in TARGETS:
    for new_phrase in (False, True):
        class SearchProxy(TraceProxy):
            def output(self, payload):
                if payload["messages"][0]["content"].startswith("single.search"):
                    phrase = "red widget" if new_phrase else "widget"
                    return {"searches": [{"item": "1", "tool": "FindItems", "args": {"query": phrase}, "quote": phrase, "source": "query"}]}
                return super().output(payload)
        run("search_error_refinement_new_phrase_"+str(new_phrase), family, SearchErrorWorld(), proxy=SearchProxy)


for family in TARGETS:
    for failure in (400, 429, "fenced"):
        class InferenceProxy(TraceProxy):
            def post_verbose(self, path, *, json_data):
                if path == "/inference/chat/completions" and not getattr(self, "injected", False):
                    self.injected = True
                    self.requests.append(copy.deepcopy(json_data))
                    if failure == "fenced":
                        return SimpleNamespace(data={"model": json_data["model"], "usage": {"cost": 0}, "choices": [{"finish_reason": "stop", "message": {"content": "```json\n{}\n```"}}]}, error=None)
                    return SimpleNamespace(data=None, error={"status": failure, "message": "Definite request rejection."})
                return super().post_verbose(path, json_data=json_data)
        run("inference_delivered_failure_"+str(failure), family, World(approval=True, replies=["Certainly, please proceed."]), proxy=InferenceProxy)


for family in TARGETS:
    for first_wifi in (False, True):
        rows = [product("a"), product("b", color="blue")]
        for index, row in enumerate(rows):
            fields = {"color": "red" if index == 0 else "blue", "ports": 2+index*2, "wifi_standard": 5+index}
            row["attributes"] = {key: fields[key] for key in (("wifi_standard", "color", "ports") if first_wifi else ("color", "ports", "wifi_standard"))}
        world = World(products=rows, constraints=[], approval=True)
        world.query = "Buy one widget within 100 credits. Ask for approval before buying. Use at most three questions."
        world.shopper = lambda message: "I require wifi_standard 6." if "observed property wifi_standard" in message else "No preference." if "observed property" in message else "Yes."
        class HiddenProxy(TraceProxy):
            def output(self, payload):
                result = super().output(payload)
                context = json.loads(payload["messages"][-1]["content"])
                if "question" in context and "reply" in context and context["question"].get("field"):
                    field = context["question"]["field"]
                    return {"changes": [{"action": "add", "target": "new:1:wifi_standard", "field": "wifi_standard", "op": "eq", "value": 6, "hard": True, "unit": "", "quote": "I require wifi_standard 6."}] if field == "wifi_standard" else [], "answers": [], "conditions": [], "no_preference": field != "wifi_standard"}
                return result
        result = run("hidden_tie_wifi_first_"+str(first_wifi), family, world, lambda c: c["rules"].update(questions_limit=3), HiddenProxy)
        selected = result["purchases"][0]["lines"][0]["id"] if result["purchases"] else None
        result["latent_fixture_requirement"] = {"wifi_standard": 6}
        result["selected_wifi_standard"] = next((r["attributes"]["wifi_standard"] for r in rows if r["id"] == selected), None)


for family in TARGETS:
    rows = [product("a", price=20), product("b", price=30)]
    for index, row in enumerate(rows):
        row["attributes"]["wifi_standard"] = "WiFi5" if index == 0 else "WiFi6"
    world = World(products=rows, optimize=True, approval=True)
    world.query = world.query.replace("four questions", "three questions")+" Ask about wireless requirements."
    world.shopper = lambda message: "I require Wi-Fi 6." if "observed property wifi_standard" in message else "No, that is Wi-Fi 5." if "WiFi5" in message else "Yes."
    class SemanticHiddenProxy(TraceProxy):
        def output(self, payload):
            result = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if "question" in context and "reply" in context and context["question"].get("field") == "wifi_standard":
                return {"changes": [{"action": "add", "target": "new:1:wifi_standard", "field": "wifi_standard", "op": "eq", "value": "Wi-Fi 6", "hard": True, "unit": "", "quote": "I require Wi-Fi 6."}], "answers": [], "conditions": []}
            if "listing" in context:
                for relation in result["relations"]:
                    for value in relation.get("values", []):
                        if isinstance(value.get("actual"), str) and isinstance(value.get("expected"), str):
                            normalize = lambda s: "".join(c.lower() for c in s if c.isalnum())
                            value["relation"] = "equal" if normalize(value["actual"]) == normalize(value["expected"]) else "different"
            return result
    def hidden_cheapest(c):
        c["objective"]["global"] = False
        c["rules"]["questions_limit"] = 3
        c["clarifications"] = [{"item": "1", "field": "wifi_standard", "hint_quote": "wireless"}]
    result = run("new_semantic_condition_on_already_opened_cheapest_scope", family, world, hidden_cheapest, SemanticHiddenProxy)
    result["source_shopper_requirement"] = "I require Wi-Fi 6."


for family in TARGETS:
    class Clock:
        def __init__(self):
            self.value = 0.0
        def monotonic(self):
            return self.value
    clock = Clock()
    world = World(products=[product("a"), product("b", color="blue")], approval=True, constraints=[])
    for index, row in enumerate(world.products):
        row["attributes"]["wifi_standard"] = 5+index
    world.query = "Buy one widget within 100 credits. Ask for approval before buying. Use at most three questions."
    world.shopper = lambda message: "I require wifi_standard 6." if "observed property wifi_standard" in message else "No preference." if "observed property" in message else "Yes."
    class SlowProxy(TraceProxy):
        def output(self, payload):
            result = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if "question" in context and "reply" in context and context["question"].get("field"):
                field = context["question"]["field"]
                return {"changes": [{"action": "add", "target": "new:1:wifi_standard", "field": "wifi_standard", "op": "eq", "value": 6, "hard": True, "unit": "", "quote": "I require wifi_standard 6."}] if field == "wifi_standard" else [], "answers": [], "conditions": [], "no_preference": field != "wifi_standard"}
            return result
        def post(self, path, *, json_data):
            if path == "/inference/chat/completions":
                clock.value += 20
            return super().post(path, json_data=json_data)
    result = run("simulated_twenty_second_extractions_skip_optional_hidden_probe", family, world, lambda c: c["rules"].update(questions_limit=3), SlowProxy, clock=clock)
    result["simulated_seconds"] = clock.value
    result["latency_is_measured"] = False
    result["latent_fixture_requirement"] = {"wifi_standard": 6}


for family in TARGETS:
    for targets in ([], ["1"]):
        world = World(query_extra="Nothing found? Just say so.")
        def ledger(c, targets=targets):
            start = world.query.index("Nothing found?")
            c["clauses"] = [{"span": [0, start], "quote": world.query[:start], "kind": "hard", "targets": ["1", "color", "budget", "stock", "steps", "questions_limit"]}, {"span": [start, len(world.query)], "quote": world.query[start:], "kind": "procedure", "targets": targets}]
        result = run("no_fit_clause_targets_"+str(bool(targets)), family, world, ledger)
        assert result["finished"] is bool(targets)
    world = World()
    finish = next(t["function"] for t in world.tools if t["function"]["name"] == "Finish")
    finish["description"] = "Buy 1 of the item."
    for key in ("quantity", "lines"):
        finish["parameters"]["properties"].pop(key)
    def numeric_order(c):
        next(t for t in c["tools"] if t["role"] == "buy")["paths"] = {"id": ["id"], "sku": ["sku"]}
    run("buy_bare_numeric_one", family, world, numeric_order)


AFTER = {str(p.relative_to(ROOT)): {"bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in ALL_TARGETS}
assert AFTER == BEFORE, "Assessment must not mutate any candidate"
output = {"method": "Independent scripted offline entrypoints, no review6 scratch replay or claimed fuzz counts.", "all_six_before": BEFORE, "all_six_after": AFTER, "all_six_unchanged": True, "cases": CASES}
Path(__file__).with_suffix(".json").write_text(json.dumps(output, indent=2, ensure_ascii=False)+"\n")
print(wire if False else json.dumps({"cases": len(CASES), "all_six_unchanged": True}))
