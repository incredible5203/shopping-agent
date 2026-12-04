"""Independent, offline probes of the exact reviewed single agent_v1 snapshot.

No Wesley scratch script is replayed. Fixture model replies are scripted, not
measurements of model reliability or live-world failure frequency. Run from the
private root with PYTHONPATH=/tmp/oro-private-test-deps and
PYTHONDONTWRITEBYTECODE=1. Only this assessment directory receives output.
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

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT)]
from test_independent_family_contracts import World, TraceProxy, product, single_request
from round4_cart_world import CartWorld, StockProxy, cart_contract

SOURCE = ROOT / "miners/01_single_precision/agent_v1.py"
EXPECTED = "4cfa75d88b2cea95643ab422e504ca1837ab8e45bd1c60af9d6427f5126a7b9b"
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == EXPECTED
spec = importlib.util.spec_from_file_location("reviewed_single_v1_independent", SOURCE)
agent = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = agent
spec.loader.exec_module(agent)
RESULTS = []


def run(name, world=None, mutate=None, proxy_type=TraceProxy):
    world = world or World()
    proxy = proxy_type("single_precision", world, compiled_mutator=mutate)
    events, holders = [], []
    original = agent.VerificationFSM
    def factory(*args, **kwargs):
        value = original(*args, **kwargs)
        holders.append(value)
        return value
    with patch.dict(os.environ, {}, clear=True), patch.object(agent, "ProxyClient", lambda **kw: proxy), patch.object(agent, "VerificationFSM", factory):
        agent.run_episode(world.episode(), telemetry=events)
    machine = holders[0] if holders else None
    result = {"name": name, "level": "actual_run_episode", "finished": world.finished,
              "steps": len(world.calls), "model_calls": len(proxy.requests),
              "actions": copy.deepcopy(world.calls), "episode_events": [e for e in events if e.get("event") == "episode"],
              "pending": sorted(machine.pending) if machine else [],
              "purchase_uncertain": machine.purchase_uncertain if machine else None,
              "blocked_reasons": [e.get("reason") for e in events if e.get("event") == "blocked"]}
    if hasattr(world, "successful_orders"):
        result["successful_orders"] = copy.deepcopy(world.successful_orders)
        result["failed_orders"] = copy.deepcopy(world.failed_orders)
    RESULTS.append(result)
    return result, machine


def helper(name, fn):
    value = fn()
    RESULTS.append({"name": name, "level": "direct_reviewed_helper", **value})
    return value


def machine(world=None):
    world = world or World()
    with patch.dict(os.environ, {}, clear=True), patch.object(agent, "ProxyClient", lambda **kw: None):
        value = agent.VerificationFSM(world.episode(), agent.InferenceModelPolicy(), [])
        assert value.compile(candidate=single_request(world))
    return value


def ledger(mode):
    def mutate(c):
        text = ledger_world.query
        end = len(text.rstrip())
        c["clauses"] = [{"span": [0, end], "quote": text[:end], "kind": "hard", "targets": ["1", "color", "budget", "stock", "steps", "questions_limit"]}]
        if mode == "offset":
            c["clauses"][0]["span"][0] += 1
        elif mode == "punctuation":
            c["clauses"][0]["span"][1] -= 1
            c["clauses"][0]["quote"] = text[:end-1]
        elif mode.startswith("alias:"):
            c["clauses"][0]["targets"] = [mode.split(":")[1]]
        elif mode == "item_target_for_decline":
            phrase = "Nothing found? Just say so."
            start = text.index(phrase)
            c["clauses"] = [{"span": [0, start], "quote": text[:start], "kind": "hard", "targets": ["1", "color", "budget"]},
                            {"span": [start, len(text)], "quote": text[start:], "kind": "hard", "targets": ["1"]}]
    return mutate


for mode in ("valid", "offset", "punctuation", "alias:in_stock", "alias:max_steps", "alias:message_limit", "item_target_for_decline"):
    ledger_world = World(query_extra="Nothing found? Just say so.") if mode == "item_target_for_decline" else World()
    result, _ = run("C1_"+mode, ledger_world, ledger(mode))
    assert result["finished"] is (mode in {"valid", "item_target_for_decline"})


for key in ("constraints", "procedures", "opening_claims", "searches", "conversions", "objective", "choice_groups", "fallbacks", "relations"):
    def null(c, key=key):
        (c["items"][0] if key == "constraints" else c)[key] = None
    result, _ = run("C2_request_null_"+key, mutate=null)
    assert not result["finished"]


def boundary_proxy(boundary, key):
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            matches = {"observe": "observation" in context and "tool" in context,
                       "relation": "listing" in context,
                       "reply": "reply" in context and "question" in context}
            if matches[boundary]:
                if boundary == "relation" and key != "relations":
                    for row in value["relations"]:
                        row[key] = None
                else:
                    value[key] = None
            return value
    return Proxy


for key in ("records", "events", "conversions", "number_formats"):
    run("C2_observe_null_"+key, proxy_type=boundary_proxy("observe", key))
for key in ("relations", "values", "bindings"):
    run("C2_relation_null_"+key, proxy_type=boundary_proxy("relation", key))
# Non-fast-path approval forces actual reply extraction; a plain exact yes can
# legitimately bypass irrelevant optional JSON fields.
for key in ("answers", "changes", "conditions", "transactions"):
    run("C2_reply_null_"+key, World(approval=True, replies=["Certainly, please proceed with this purchase."]), proxy_type=boundary_proxy("reply", key))


class RejectedWorld(CartWorld):
    def respond(self, envelope):
        result = super().respond(envelope)
        if isinstance(result.get("observation"), dict) and result["observation"].get("error"):
            result["observation"].pop("recoverable", None)
            self.observations[-1] = copy.deepcopy(result["observation"])
            self.results[-1] = copy.deepcopy(result)
        return result


class DeclaredRefusalWorld(RejectedWorld):
    def respond(self, envelope):
        result = super().respond(envelope)
        if isinstance(result.get("observation"), dict) and result["observation"].get("error"):
            result["observation"] = {"refusal": "The exact SKU is now out of stock."}
            self.observations[-1] = copy.deepcopy(result["observation"])
            self.results[-1] = copy.deepcopy(result)
        return result


def cart_mutator(c):
    cart_contract("single_precision", cart_world, c)
    if getattr(cart_world, "declared", False):
        next(t for t in c["tools"] if t["role"] == "buy")["result_contract"] = {
            "quote": "The refusal field means no order was placed.", "refusal_path": ["refusal"]}


for kind in ("flag_control", "unscoped_error", "declared_refusal", "declared_error"):
    cls = CartWorld if kind == "flag_control" else DeclaredRefusalWorld if kind == "declared_refusal" else RejectedWorld
    cart_world = cls("purchase_rejection")
    if kind.startswith("declared"):
        cart_world.declared = True
        text = "The refusal field means no order was placed." if kind == "declared_refusal" else "The error field means no order was placed."
        next(t["function"] for t in cart_world.tools if t["function"]["name"] == "Finish")["description"] += " "+text
    def mutate(c, kind=kind):
        cart_mutator(c)
        if kind == "declared_error":
            next(t for t in c["tools"] if t["role"] == "buy")["result_contract"] = {"quote": "The error field means no order was placed.", "refusal_path": ["error"]}
    r, _ = run("H1_"+kind, cart_world, mutate, StockProxy)
    assert bool(r["successful_orders"]) is (kind in {"flag_control", "declared_refusal"})


cart_world = CartWorld("stable")
add = next(t["function"] for t in cart_world.tools if t["function"]["name"] == "AddToCart")
add["parameters"]["properties"].pop("quantity")
add["parameters"]["required"].remove("quantity")
def no_quantity_cart(c):
    cart_mutator(c)
    next(t for t in c["tools"] if t["role"] == "cart_add")["paths"].pop("quantity")
r, _ = run("H2_no_quantity_cart_schema", cart_world, no_quantity_cart, StockProxy)
assert not r["finished"]


for phrase in ("Order one exact listing.", "Order a single exact listing.", "Order exactly 1 unit.", "Order this listing; quantity is always 1."):
    world = World()
    buy = next(t["function"] for t in world.tools if t["function"]["name"] == "Finish")
    buy["description"] = phrase
    buy["parameters"]["properties"].pop("quantity")
    buy["parameters"]["properties"].pop("lines")
    def id_sku_only(c):
        next(t for t in c["tools"] if t["role"] == "buy")["paths"] = {"id": ["id"], "sku": ["sku"]}
    r, _ = run("H2_"+phrase, world, id_sku_only)
    assert r["finished"] is (phrase == "Order one exact listing.")


def parent_fields():
    m = machine()
    row = product()
    row["facts"] = {"model": "M"}
    row["variants"] = [{"sku": "red", "facts": {"color": "red"}, "price": 30, "in_stock": True}]
    bindings = {"id_path": ["id"], "title_path": ["title"], "attributes_path": ["facts"], "variants_path": ["variants"], "sku_path": ["sku"], "price_path": ["price"], "stock_path": ["in_stock"], "currency_path": ["currency"]}
    m.step = 1
    m.record_product(row, bindings, "detail")
    return {"variant_attributes": {str(k): v.attributes for k, v in m.listings.items()}, "parent_facts": row["facts"]}
helper("H2_parent_fields", parent_fields)


for desc in ("Respond to the shopper.", "Chat with the shopper.", "Contact the shopper.", "Tell the shopper.", "Say something to the shopper.", "Reply to the shopper.", "Send a short message to the shopper.", "Search products to add to the cart.", "Get product details. Check these before you add an item to the cart."):
    def classify(desc=desc):
        m = machine()
        m.schemas["respond"] = m.schemas.pop("AskShopper")
        m.schemas["respond"]["name"] = "respond"
        m.schemas["respond"]["description"] = desc
        return {"description": desc, "effect": m.effect("respond", {"message": "Question?"})}
    helper("H3_effect_"+desc, classify)


def unresolved_target():
    m = machine()
    m.items["1"]["constraints"][0]["id"] = "shade"
    text = "Change color to blue."
    change = {"action": "replace", "target": "color", "value": "blue", "quote": text}
    accepted = m.apply_transaction([change], text)
    m.pending["revision:target"] = {"change": change, "quote": text}
    return {"update_accepted": accepted, "recovery_attempted": m.recover_pending(), "pending": sorted(m.pending)}
helper("H4_field_instead_of_id", unresolved_target)


def retired_target():
    m = machine()
    withdrawn = m.apply_transaction([{"action": "withdraw", "target": "color", "quote": "I withdraw my red condition."}], "I withdraw my red condition.")
    restored = m.apply_transaction([{"action": "replace", "target": "color", "value": "red", "quote": "Require red again."}], "Require red again.")
    return {"withdrawn": withdrawn, "restored": restored, "retired": sorted(m.retired), "conditions": m.items["1"]["constraints"]}
helper("H4_retired_id", retired_target)


for no_preference in (False, True):
    world = World(products=[product("a", color="red"), product("b", color="blue")], constraints=[], replies=["No preference."] if no_preference else ["What does that mean?", "Yes, go ahead."])
    world.query = "Buy one widget within 100 credits. Use at most four questions."
    class CounterProxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if "question" in context and "reply" in context and context["question"].get("field"):
                value = {"answers": [], "changes": [], "conditions": [], "no_preference": no_preference}
            return value
    run("H4_optional_nonanswer_"+str(no_preference), world, proxy_type=CounterProxy)


for hinted in (False, True):
    rows = [product("a"), product("b", color="blue")]
    rows[0]["attributes"].update(ports=2, wifi_standard=5)
    rows[1]["attributes"].update(ports=4, wifi_standard=6)
    world = World(products=rows, constraints=[])
    world.query = "Buy one widget within 100 credits. Use at most three questions."+(" Ask about wireless requirements." if hinted else "")
    world.shopper = lambda message: "I require wifi_standard 6." if "wifi_standard" in message else "No preference."
    def hidden_contract(c):
        c["rules"]["questions_limit"] = 3
        if hinted:
            c["clarifications"] = [{"item": "1", "field": "wifi_standard", "hint_quote": "wireless"}]
    class HiddenProxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload["messages"][-1]["content"])
            if "question" in context and "reply" in context and context["question"].get("field"):
                field = context["question"]["field"]
                changes = [{"action": "add", "target": "new:1:wifi_standard", "field": "wifi_standard", "op": "eq", "value": 6, "hard": True, "unit": "", "quote": "I require wifi_standard 6."}] if field == "wifi_standard" else []
                return {"answers": [], "changes": changes, "conditions": [], "no_preference": field != "wifi_standard"}
            return value
    r, _ = run("H5_hidden_oracle_hinted_"+str(hinted), world, hidden_contract, HiddenProxy)
    r["latent_fixture_requirement"] = {"wifi_standard": 6}
    r["purchased_wifi_standard"] = next((p["attributes"]["wifi_standard"] for p in rows if world.purchases and p["id"] == world.purchases[0]["lines"][0]["id"]), None)
    assert r["finished"] and r["purchased_wifi_standard"] == (6 if hinted else 5)


for action in ("add", "replace"):
    def soft_change(action=action):
        world = World(constraints=[])
        world.query = "Buy one widget within 100 credits. Use at most four questions."
        m = machine(world)
        row = product(color="blue")
        m.step = 1
        m.record_product(row, {"id_path": ["id"], "title_path": ["title"], "attributes_path": ["attributes"]}, "detail")
        quote = "I'd prefer blue if possible."
        accepted = m.apply_transaction([{"action": action, "target": "new:1:color", "value": "blue", "field": "color", "op": "eq", "hard": False, "unit": "", "quote": quote}], quote)
        return {"accepted": accepted, "constraints": m.items["1"]["constraints"]}
    helper("H6_soft_"+action, soft_change)


class RecurrentEventWorld(World):
    def respond(self, envelope):
        result = super().respond(envelope)
        if envelope["action"]["name"] == "ReadItem":
            result["observation"]["event"] = "Current prices or stock changed."
            self.observations[-1] = copy.deepcopy(result["observation"])
            self.results[-1] = copy.deepcopy(result)
        return result
run("M1_fresh_row_and_recurring_event", RecurrentEventWorld())


for exact_sku in (False, True):
    ref = product("ref", kind="reference")
    ref["variants"] = [{"sku": "R", "attributes": {"capacity": 12}, "price": 30, "currency": "credits", "in_stock": True}]
    request = "Match the reference capacity."
    world = World(products=[product(), ref], constraints=[{"id": "capacity", "field": "capacity", "op": "eq", "value": 12, "hard": True, "unit": "", "quote": request, "reference": {"id": "ref", "field": "capacity", **({"sku": "R"} if exact_sku else {})}}], query_extra=request)
    r, _ = run("M2_reference_exact_sku_"+str(exact_sku), world)
    assert r["finished"] is exact_sku


class MessageWrapperWorld(World):
    def respond(self, envelope):
        result = super().respond(envelope)
        if envelope["action"]["name"] == "AskShopper":
            result["observation"] = {"reply": "Yes."}
            self.observations[-1] = copy.deepcopy(result["observation"])
            self.results[-1] = copy.deepcopy(result)
        return result
world = MessageWrapperWorld(approval=True)
world.query = world.query.replace("four questions", "two questions")
declaration = "The reply field contains the fresh statement from the actual shopper."
world.tools[2]["function"]["description"] += " "+declaration
def wrapper_contract(c):
    c["rules"]["questions_limit"] = 2
    next(t for t in c["tools"] if t["role"] == "message")["result_contract"] = {"quote": declaration, "shopper_path": ["reply"], "shopper_quote": declaration}
run("M3_message_contract_duplicate_authority", world, wrapper_contract)


class ChangedMessageWrapperWorld(MessageWrapperWorld):
    def respond(self, envelope):
        result = super().respond(envelope)
        if envelope["action"]["name"] == "AskShopper" and self.reply_count == 1:
            self.products[0]["price"] = 31
        return result
world = ChangedMessageWrapperWorld(approval=True)
world.query = world.query.replace("four questions", "two questions")
world.tools[2]["function"]["description"] += " "+declaration
run("M3_message_contract_after_reselection", world, wrapper_contract)


for complete in (False, True):
    phrase = "Prefer product a SKU A, otherwise accept product b SKU B."
    rows = [product("a", stock=False), product("b")]
    rows[0]["sku"], rows[1]["sku"] = "A", "B"
    world = World(products=rows, complete=complete, constraints=[{"id": "preferred_product", "field": "@id", "op": "eq", "value": "a", "hard": False, "exact": True, "unit": "", "quote": "product a"}, {"id": "preferred_sku", "field": "@sku", "op": "eq", "value": "A", "hard": False, "exact": True, "unit": "", "quote": "SKU A"}], query_extra=phrase)
    world.query = "Buy one widget within 100 credits. "+phrase+" Use at most four questions."
    def fallback(c):
        c["fallbacks"] = [{"item": "1", "quote": phrase, "tiers": [{"conditions": ["preferred_product", "preferred_sku"]}, {"conditions": []}]}]
    r, _ = run("M4_exact_sku_fallback_complete_"+str(complete), world, fallback)
    assert r["finished"] is complete


for desc in ("Returns all products.", "Returns all matching products.", "Returns every matching item."):
    world = World(products=[product(price=150)])
    world.tools[0]["function"]["description"] = desc
    r, _ = run("M5_"+desc, world)
    assert r["finished"] is (desc == "Returns all products.")


def empty_pin_chain():
    with patch.dict(os.environ, {"ORO_MINER_MODEL_PIN": agent.InferenceModelPolicy.LIGHT}, clear=True):
        policy = agent.InferenceModelPolicy()
        policy.quarantined.add(policy.LIGHT)
        try:
            policy.extract(None, "single.request", {"query": "x"}, agent.time.monotonic()+50, lambda *args, **kwargs: None)
        except Exception as caught:
            return {"error": type(caught).__name__, "calls": policy.calls}
        return {"error": None, "calls": policy.calls}
helper("L1_empty_pinned_chain", empty_pin_chain)


def long_recovery():
    m = machine()
    m.schemas["AskShopper"]["parameters"]["properties"]["message"]["maxLength"] = 200
    m.pending["condition:long"] = {"quote": "x"*178, "reason": "additional actual shopper condition unresolved"}
    attempted = m.recover_pending()
    return {"attempted": attempted, "steps": m.step, "pending": sorted(m.pending), "events": m.telemetry}
helper("L2_long_recovery", long_recovery)


# These are counterexamples to the proposed blanket normalization, not changes
# to the reviewed implementation: null presently blocks. Manually substituting
# []/none in a task with explicit facts makes the omitted obligations vanish.
run("C2_unsafe_empty_constraints_counterexample", World(products=[product(color="blue")]), lambda c: c["items"][0].update(constraints=[]))
run("C2_unsafe_empty_objective_counterexample", World(products=[product("a", price=30), product("b", price=20)], optimize=True), lambda c: c.update(objective={"mode": "none"}))


class Clock:
    def __init__(self):
        self.value = 0.0
    def monotonic(self):
        return self.value


clock = Clock()
class LatencyProxy(TraceProxy):
    def output(self, payload):
        context = json.loads(payload["messages"][-1]["content"])
        if "question" in context and "reply" in context and context["question"].get("field"):
            return {"answers": [], "changes": [], "conditions": [], "no_preference": True}
        return super().output(payload)
    def post(self, path, *, json_data):
        if path == "/inference/chat/completions":
            clock.value += 20
        return super().post(path, json_data=json_data)
rows = [product("a"), product("b"), product("c")]
for index, row in enumerate(rows):
    row["attributes"]["capacity"] = 12+index
world = World(products=rows, approval=True, quote=True)
world.shopper = lambda message: "No preference." if "observed property" in message else "Yes, please proceed with this purchase."
with patch.object(agent, "time", SimpleNamespace(monotonic=clock.monotonic)):
    r, _ = run("M6_simulated_twenty_seconds_per_model_call", world, proxy_type=LatencyProxy)
r["simulated_elapsed_seconds"] = clock.value
r["clock_is_simulated"] = True


OUTPUT = {"source": str(SOURCE.relative_to(ROOT)), "sha256": EXPECTED, "bytes": SOURCE.stat().st_size,
          "method": "Independent scripted offline probes; no original review5 replay, network, inference service or archived agent execution.",
          "cases": RESULTS}
(Path(__file__).with_suffix(".json")).write_text(json.dumps(OUTPUT, indent=2, ensure_ascii=False)+"\n")
print(json.dumps({"cases": len(RESULTS), "output": str(Path(__file__).with_suffix('.json').relative_to(ROOT))}))
