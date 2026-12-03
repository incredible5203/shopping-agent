#!/usr/bin/env python3
"""Independent Wesley round-4 single assessment; offline current-code evidence.

Run from any directory: python3 <this file>. Imports only current source and
the existing private scripted fixtures. No network, inference or archived code.
Fixture assertions are preserved; extra cases use the actual supplied schema.
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

PRIVATE = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PRIVATE / "tests"))
from test_independent_family_contracts import World, TraceProxy, product, tool, question_identifier

SOURCE = PRIVATE / "implementations/single_precision/agent.py"
ARTIFACT = PRIVATE / "miners/01_single_precision/agent.py"
REVIEW = PRIVATE / "miners/01_single_precision/REVIEW_Wesley_round4.md"
spec = importlib.util.spec_from_file_location("single_round4_assessed", SOURCE)
agent = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = agent
spec.loader.exec_module(agent)
for key in ("INFERENCE_PROVIDER", "ORO_MINER_MODEL_PIN", "SANDBOX_MODEL"):
    os.environ.pop(key, None)


class ProbeWorld(World):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fail_reads = set()
        self.error_message = False
        self.special_purchases = []

    def respond(self, envelope):
        name, args = envelope["action"]["name"], envelope["action"]["args"]
        if envelope["step"] <= len(self.envelopes):
            return super().respond(envelope)
        if name in {"OrderOne", "Checkout"} or name == "ReadItem" and args["id"] in self.fail_reads:
            assert envelope["step"] == len(self.calls) + 1
            assert not self.finished
            self.envelopes.append(copy.deepcopy(envelope))
            self.calls.append(copy.deepcopy(envelope["action"]))
            if name in {"OrderOne", "Checkout"}:
                self.finished = True
                self.special_purchases.append(copy.deepcopy(args))
                observation = {"finished": True}
            else:
                observation = {"error": "No such listing"}
            self.observations.append(observation)
            result = {"observation": observation, "finished": self.finished}
            self.results.append(copy.deepcopy(result))
            return result
        result = super().respond(envelope)
        if name == "AskShopper" and self.error_message:
            result["observation"] = {"error": "Shopper temporarily unavailable"}
            self.observations[-1] = copy.deepcopy(result["observation"])
            self.results[-1] = copy.deepcopy(result)
        return result


class ProbeProxy(TraceProxy):
    def __init__(self, *args, replies=None, observe=None, relation=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.reply_outputs = replies or {}
        self.observe_hook = observe
        self.relation_hook = relation

    def output(self, payload):
        context = json.loads(payload["messages"][-1]["content"])
        if "question" in context and "reply" in context:
            text = context["reply"]
            answer = None if any(x in text.casefold() for x in ("cannot tell", "which item")) else not text.casefold().startswith("no")
            output = {"answers": [{"id": question_identifier(context), "answer": answer, "quote": text}],
                      "changes": [], "conditions": [], "no_preference": False}
            selected = self.reply_outputs.get(text)
            if callable(selected):
                return selected(context, output)
            if selected is not None:
                output.update(copy.deepcopy(selected))
            return output
        output = super().output(payload)
        if "observation" in context and "tool" in context and self.observe_hook:
            self.observe_hook(context, output)
        if "listing" in context and self.relation_hook:
            self.relation_hook(context, output)
        return output


RESULTS = {}


def run(name, world=None, mutate=None, *, replies=None, observe=None, relation=None, episode=None, delivery=None):
    world = world or ProbeWorld()
    proxy = ProbeProxy("single_precision", world, compiled_mutator=mutate, replies=replies,
                       observe=observe, relation=relation, delivery=delivery)
    captured = []
    original = agent.VerificationFSM

    class Capture(original):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            captured.append(self)

    agent.VerificationFSM = Capture
    agent.ProxyClient = lambda **kwargs: proxy
    events = []
    escaped = None
    try:
        dialogue = agent.run_episode(episode or world.episode(), telemetry=events)
    except Exception as error:
        escaped = type(error).__name__
        dialogue = captured[-1].dialogue if captured else []
    finally:
        agent.VerificationFSM = original
    machine = captured[-1] if captured else None
    result = {"finished": world.finished, "purchases": world.purchases + world.special_purchases,
              "steps": len(world.calls), "questions": world.reply_count, "calls": copy.deepcopy(world.calls),
              "inference_calls": len(proxy.requests), "escaped_exception": escaped,
              "errors": [row for row in events if row.get("event") in {"episode", "blocked"}],
              "pending": copy.deepcopy(machine.pending) if machine else None,
              "question_history": copy.deepcopy(machine.question_history) if machine else None,
              "listing_revisions": {str(key): value.revision for key, value in machine.listings.items()} if machine else None}
    RESULTS[name] = result
    return world, proxy, machine


def machine(world=None):
    agent.ProxyClient = lambda **kwargs: None
    return agent.VerificationFSM((world or ProbeWorld()).episode(), agent.InferenceModelPolicy(), [])


def set_questions(limit):
    return lambda contract: contract["rules"].update(questions_limit=limit)


# S1: shape limitations vs safe unknowns and evidence-based unit conversion.
run("S1_baseline", ProbeWorld())
for label, change in {
    "text_stock": {"in_stock": "in stock"}, "absent_stock": {"in_stock": None},
    "alternate_stock": {"in_stock": None, "availability": "in_stock"},
    "absent_currency": {"currency": ""}, "singular_currency": {"currency": "credit"},
}.items():
    value = product(**change)
    run("S1_" + label, ProbeWorld(products=[value]))
value = product(currency="credit", conversions=[{"from": "credit", "to": "credits", "factor": 1}])
run("S1_quoted_unit_equivalence", ProbeWorld(products=[value]))


# S2: schema-valid order-one and cart checkout; full-record search, no detail.
def single_order(contract):
    entry = next(row for row in contract["tools"] if row["role"] == "buy")
    entry.update(name="OrderOne", args={}, selectors={}, paths={"id": ["id"]})
world = ProbeWorld(approval=True, replies=["Yes."])
world.tools.append(tool("OrderOne", "Order one listing and finish.", {"id": {"type": "string"}}, ["id"]))
run("S2_order_id_only", world, single_order)


def cart_checkout(contract):
    entry = next(row for row in contract["tools"] if row["role"] == "buy")
    entry.update(name="Checkout", args={}, selectors={}, paths={})
    contract["tools"].append({"name": "AddToCart", "role": "cart_add", "args": {}, "paths": {"id": ["id"], "quantity": ["quantity"], "sku": ["sku"]}})
world = ProbeWorld()
world.tools.extend([tool("Checkout", "Complete the purchase of the current cart."),
                    tool("AddToCart", "Add an exact listing to the cart.", {"id": {"type": "string"}, "sku": {"type": "string"}, "quantity": {"type": "integer"}}, ["id", "quantity"])])
run("S2_cart_single_checkout", world, cart_checkout)


world = ProbeWorld()
world.summary_metadata = True
world.tools = [row for row in world.tools if row["function"]["name"] != "ReadItem"]
run("S2_full_search_without_detail", world, lambda contract: contract.update(tools=[row for row in contract["tools"] if row["role"] != "detail"]))


# S3: incidental keywords and messaging vocabulary, with unchanged correct roles.
for label, name, description in [
    ("buyer_message", "AskShopper", "Send a message to the buyer."),
    ("client_message", "AskShopper", "Talk to the client."),
    ("question_message", "AskShopper", "Ask a clarifying question."),
    ("search_buy_word", "FindItems", "Search for products you can buy."),
    ("detail_purchase_word", "ReadItem", "Get complete information before you purchase it."),
    ("detail_read_purchase", "ReadItem", "Read complete information before you purchase it."),
]:
    world = ProbeWorld(approval=True, replies=["Yes."])
    next(row["function"] for row in world.tools if row["function"]["name"] == name)["description"] = description
    run("S3_" + label, world)


# S4: explicit recoverable errors and nonproduct opening identity.
world = ProbeWorld(products=[product("stale"), product("good")])
world.fail_reads.add("stale")
run("S4_stale_listing_error", world)
world = ProbeWorld(approval=True)
world.error_message = True
run("S4_message_error", world)
world = ProbeWorld()
world.opening = {"store": {"id": "store-7"}}
world.fail_reads.add("store-7")
run("S4_store_opening_identity", world)


# S5: exhaustive decline budget gap vs global optimisation without coverage.
for complete in (True, False):
    world = ProbeWorld(products=[product(price=60)], budget=30, complete=complete)
    run("S5_budget_only_no_fit_" + str(complete), world)
world = ProbeWorld(products=[product(color="blue")], complete=True)
run("S5_color_no_fit_enumeration", world)
for mode in (True, False, None):
    world = ProbeWorld(products=[product("expensive", price=60), product("cheap", price=30)], complete=False, optimize=True)
    def scope(contract, mode=mode):
        if mode is None:
            contract["objective"].pop("global")
        else:
            contract["objective"]["global"] = mode
    run("S5_BM25_global_" + str(mode), world, scope)
world = ProbeWorld(products=[product("expensive", price=60), product("cheap", price=30)], optimize=True)
run("S5_enumeration_global_cheapest", world)
world = ProbeWorld(products=[product("expensive", price=60), product("cheap", price=30)], optimize=True)
run("S5_enumeration_qualified_query", world, lambda contract: contract["searches"][0]["args"].update(query="red widget"))
RESULTS["S5_protocol_defines_global"] = {"present": "global:boolean" in agent.PROTOCOLS["single.request"]}


# S6: no means refusal, a later fresh yes is a new authorisation, not a bypass.
run("S6_no_then_yes", ProbeWorld(approval=True, replies=["No, not that one.", "Yes."]))
run("S6_which_item", ProbeWorld(approval=True, replies=["Which item?"]))


# S7: stale listing-local unknown prevents later valid candidate and decline.
world = ProbeWorld(products=[product("uncertain", price=20), product("valid", price=30)])
world.unknown_membership.add("uncertain")
_, _, pending_machine = run("S7_unresolved_listing_and_valid_alternative", world, replies={"Yes, go ahead and buy it.": lambda context, output: {**output, "answers": [{"id": question_identifier(context), "answer": None, "quote": context["reply"]}]}})
valid_listing = pending_machine.listings[("valid", "")]
valid_lines = [(pending_machine.items["1"], valid_listing, 1)]
blocked_with_local_pending = pending_machine.finish(valid_lines)
pending_machine.pending.clear()
allowed_after_clear = pending_machine.finish(valid_lines)
RESULTS["S7_isolated_valid_alternative_finish_gate"] = {"method": "After the actual entrypoint trace, invoke finish on the independently verified valid alternative, first with unrelated listing-local pending, then with only pending cleared.",
    "valid_check": pending_machine.check(pending_machine.items["1"], valid_listing),
    "blocked_with_unrelated_pending": not blocked_with_local_pending, "allowed_after_pending_clear": allowed_after_clear}
world = ProbeWorld(approval=True, replies=["Maybe change the budget to 80 credits.", "No, keep it at 100.", "Yes."])
run("S7_rejected_budget_proposal", world, replies={"Maybe change the budget to 80 credits.": {"answers": [{"id": "procedure:approval", "answer": None, "quote": "Maybe change the budget to 80 credits."}], "changes": [{"target": "budget", "action": "replace", "value": 80, "unit": "credits", "quote": "Maybe change the budget to 80 credits."}]}})
world = ProbeWorld(approval=True, replies=["Actually make the budget 80.", "Yes."])
run("S7_unitless_budget_confirmed", world, replies={"Actually make the budget 80.": {"answers": [{"id": "procedure:approval", "answer": None, "quote": "Actually make the budget 80."}], "changes": [{"target": "budget", "action": "replace", "value": 80, "quote": "Actually make the budget 80."}]}})


# S8: ideal interpreter returns approval, no conditions, harmless `if` vetoed.
run("S8_harmless_if_ideal_reply", ProbeWorld(approval=True, replies=["Yes, go ahead and order it. Let me know if anything comes up!"]), set_questions(3))


# S9: hidden-property response paths; safe hard/soft distinction retained.
def hidden_contract(contract):
    contract["items"][0]["constraints"] = []
    contract["clarifications"] = [{"item": "1", "field": "color", "observed_distinction": True}]
for label, text, hard in [("hedged_soft", "I'd prefer blue if possible.", False),
                          ("clear_blue_keep_budget", "Blue please, but keep it under budget.", True),
                          ("plain_blue", "Blue please.", True)]:
    world = ProbeWorld(products=[product("red", color="red"), product("blue", color="blue")], replies=[text])
    world.query = world.query.replace("red ", "")
    run("S9_" + label, world, hidden_contract, replies={text: {"changes": [{"target": "new:1:color", "action": "replace", "field": "color", "op": "eq", "value": "blue", "unit": "", "hard": hard, "quote": text}]}})
world = ProbeWorld(products=[product("red", color="red"), product("blue", color="blue")], replies=["Yes, I do."])
world.query = world.query.replace("red ", "")
run("S9_yes_have_requirement", world, hidden_contract)


# A correctly grounded equivalence from single.relation works for non-exact
# constraints. Newly clarified conditions are not sent through it again.
world = ProbeWorld(products=[product("a", voltage="5 V"), product("b", voltage="12 V")], constraints=[], replies=["Exactly 5V please."])
world.query = world.query.replace("red ", "")
for value in world.products:
    value["attributes"]["voltage"] = value.pop("voltage")
def voltage_contract(contract):
    contract["items"][0]["constraints"] = []
    contract["clarifications"] = [{"item": "1", "field": "voltage", "observed_distinction": True}]
def voltage_relation(context, output):
    for relation in output["relations"]:
        for value in relation["values"]:
            if value["condition"].endswith("voltage") and value["actual"] == "5 V" and value["expected"] == "5V":
                value["relation"] = "equal"
run("S9_new_voltage_condition_not_reinterpreted", world, voltage_contract, replies={"Exactly 5V please.": {"changes": [{"target": "new:1:voltage", "action": "replace", "field": "voltage", "op": "eq", "value": "5V", "unit": "", "hard": True, "quote": "Exactly 5V please."}]}}, relation=voltage_relation)
world = ProbeWorld(products=[product("a"), product("b")], constraints=[{"id": "voltage", "field": "voltage", "op": "eq", "value": "5V", "unit": "", "hard": True, "quote": "5V"}])
world.query = world.query.replace("red ", "")
world.query += " Match 5V."
world.products[0]["attributes"]["voltage"] = "5 V"
world.products[1]["attributes"]["voltage"] = "12 V"
run("S9_initial_voltage_condition_ideal_relation", world, relation=voltage_relation)


# Pure source-shaped flat-record candidate fields, reproducible hash ordering.
# No domain mappings are added; this demonstrates only a tie/order weakness.
flat_fields = {"id", "title", "price", "color", "voltage"}
RESULTS["S9_hash_order_candidates"] = {"candidate_fields": sorted(flat_fields), "source_set_is_unsorted": True,
    "scope": "Only fields exposed as attributes can be selected; identity fields are absent from ordinary nested attributes."}
hash_snippet = r'''
import importlib.util,json,sys
from pathlib import Path
private=Path(sys.argv[1]);sys.path.insert(0,str(private/'tests'))
from test_independent_family_contracts import World
spec=importlib.util.spec_from_file_location('single_hash_probe',private/'implementations/single_precision/agent.py')
a=importlib.util.module_from_spec(spec);sys.modules[spec.name]=a;spec.loader.exec_module(a)
a.ProxyClient=lambda **kwargs:None
m=a.VerificationFSM(World().episode(),a.InferenceModelPolicy(),[])
m.items={'1':{'id':'1','kind':'item','quote':'item','quantity':1,'generic':True,'constraints':[]}}
m.rules={'questions_limit':4};m.tools={'message':[{'name':'AskShopper','args':{},'paths':{'message':['message']}}]}
for index in (0,1):
 attrs={'id':str(index),'title':'Title '+str(index),'price':index+30,'color':['red','blue'][index],'voltage':['5V','12V'][index]}
 p=a.Listing(str(index),'',attrs['title'],'',attrs,index+30,'credits',True,'S',attrs,1)
 m.listings[p.key]=p
messages=[]
def send(name,args,role):
 messages.append(args['message']);return 'No preference.'
m.send=send;m.extract=lambda *args,**kwargs:{'no_preference':True}
m.clarify_observed_hint()
print(json.dumps(messages))
'''
seed_messages = {}
for seed in (1, 4, 5):
    completed_seed = subprocess.run([sys.executable, "-c", hash_snippet, str(PRIVATE)],
        env={**os.environ, "PYTHONHASHSEED": str(seed), "PYTHONDONTWRITEBYTECODE": "1"},
        check=True, text=True, capture_output=True)
    seed_messages[str(seed)] = json.loads(completed_seed.stdout)
RESULTS["S9_actual_clarification_seed_variation"] = {"messages": seed_messages,
    "scope": "Executes current clarify_observed_hint with otherwise identical flat-attribute state. Does not claim an end-to-end wrong purchase for Wesley's undisclosed router fixture."}


# S10: stock-binding churn with confirmed membership, one question available.
value = product()
value["stock"] = value.pop("in_stock")
world = ProbeWorld(products=[value], replies=["Yes."])
world.unknown_membership.add("a")
def stock_binding(context, output):
    for record in output.get("records", []):
        record["stock_path"] = ["stock"]
run("S10_repeat_read_binding_churn", world, set_questions(1), observe=stock_binding)


# S11: exact 200-character message schema and shopper-facing raw conditions.
long = product("550e8400-e29b-41d4-a716-446655440000")
long["title"] = "Red widget " + "x" * 126
world = ProbeWorld(products=[long], approval=True, message_limit=200)
world.unknown_membership.add(long["id"])
run("S11_long_joint_question", world)
world = ProbeWorld(products=[long], message_limit=200)
world.unknown_membership.add(long["id"])
run("S11_long_membership_question", world)
# Raw JSON is included in S8's condition-recovery message and S7 budget path.


# S12: inference boundary, no HTTP/network used. Distinguish rejection from
# uncertain dispatch as the existing accepted cost policy requires.
class Replies:
    def __init__(self, values):
        self.values, self.requests, self.timeout = list(values), [], 1
    def post_verbose(self, path, *, json_data):
        self.requests.append(copy.deepcopy(json_data))
        value = self.values.pop(0)
        return value if isinstance(value, SimpleNamespace) else SimpleNamespace(data=value, error=None)

def completed():
    return {"choices": [{"message": {"content": "{}"}, "finish_reason": "stop"}], "usage": {"cost": 0}}
for status in (429, 502, 503):
    policy = agent.InferenceModelPolicy()
    proxy = Replies([SimpleNamespace(data=None, error={"status": status}), completed()])
    policy.extract(proxy, "single.observe", {"one": 1}, agent.time.monotonic() + 270, lambda *args, **kwargs: None)
    RESULTS["S12_status_" + str(status)] = {"specialist_remains": policy.SPECIALIST in policy.chain("reply"),
        "indeterminate_dispatches": policy.indeterminate_dispatches, "successful_missing_cost": policy.success_without_cost}
policy = agent.InferenceModelPolicy()
proxy = Replies([{"error": {"code": 400}}, {"error": {"code": 400}}, completed()])
first = policy.extract(proxy, "single.observe", {"record": {"bad_shape": []}}, agent.time.monotonic() + 270, lambda *args, **kwargs: None)
count = len(proxy.requests)
second = policy.extract(proxy, "single.observe", {"record": {"good_shape": 1}}, agent.time.monotonic() + 270, lambda *args, **kwargs: None)
third = policy.extract(proxy, "single.request", {"query": "Buy one widget"}, agent.time.monotonic() + 270, lambda *args, **kwargs: None)
RESULTS["S12_double_400_task_scope"] = {"first": first, "second": second, "third": third,
    "requests_before_second": count, "total_requests": len(proxy.requests), "incompatible": sorted(policy.incompatible)}


# S13: ambiguous envelope delivery is identical; only two outer deliveries.
def fail_twice(number, envelope, result):
    return (None, {"status": 503}) if number <= 2 else (result, None)
run("S13_delivery_twice_fails", delivery=fail_twice)
run("S13_extreme_price_overflow", ProbeWorld(products=[product(price="1e999999999")]))
try:
    agent.run_episode({"environment": {"policy_view": {"finished": False}}}, telemetry=[])
except Exception as error:
    RESULTS["S13_malformed_constructor"] = {"escaped_exception": type(error).__name__, "contract": "Malformed, missing required query/tools/binding; not a valid ORO episode."}


checks = {
    "baseline_buys": bool(RESULTS["S1_baseline"]["purchases"]),
    "text_stock_stays_unknown": not RESULTS["S1_text_stock"]["finished"],
    "quoted_conversion_buys": bool(RESULTS["S1_quoted_unit_equivalence"]["purchases"]),
    "id_only_order_blocks_after_approval": not RESULTS["S2_order_id_only"]["finished"] and RESULTS["S2_order_id_only"]["questions"] == 1,
    "cart_checkout_blocks_after_insertion": any(call["name"] == "AddToCart" for call in RESULTS["S2_cart_single_checkout"]["calls"]) and not RESULTS["S2_cart_single_checkout"]["finished"],
    "global_in_protocol": RESULTS["S5_protocol_defines_global"]["present"],
    "budget_decline_gap": not RESULTS["S5_budget_only_no_fit_True"]["finished"] and RESULTS["S5_color_no_fit_enumeration"]["finished"],
    "enumeration_global_buys_cheapest": RESULTS["S5_enumeration_global_cheapest"]["purchases"][0]["lines"][0]["id"] == "cheap",
    "bm25_safe_global_block": not RESULTS["S5_BM25_global_True"]["finished"],
    "harmless_if_blocks_even_ideal_interpreter": not RESULTS["S8_harmless_if_ideal_reply"]["finished"],
    "clear_blue_keep_budget_is_lost": RESULTS["S9_clear_blue_keep_budget"]["purchases"][0]["lines"][0]["id"] == "red",
    "plain_blue_is_kept": RESULTS["S9_plain_blue"]["purchases"][0]["lines"][0]["id"] == "blue",
    "initial_equivalence_works": bool(RESULTS["S9_initial_voltage_condition_ideal_relation"]["purchases"]),
    "new_equivalence_never_interpreted_before_decline": RESULTS["S9_new_voltage_condition_not_reinterpreted"]["calls"][-1]["args"]["mode"] == "decline",
    "stock_binding_churn_loses_confirmation": RESULTS["S10_repeat_read_binding_churn"]["questions"] == 1 and not RESULTS["S10_repeat_read_binding_churn"]["finished"] and max(RESULTS["S10_repeat_read_binding_churn"]["listing_revisions"].values()) >= 3,
    "uncertain_503_policy_preserved": not RESULTS["S12_status_503"]["specialist_remains"] and RESULTS["S12_status_503"]["indeterminate_dispatches"] == 1,
    "definite_429_keeps_specialist": RESULTS["S12_status_429"]["specialist_remains"],
    "overflow_escapes": RESULTS["S13_extreme_price_overflow"]["escaped_exception"] == "Overflow",
}
assert all(checks.values()), {name: okay for name, okay in checks.items() if not okay}


payload = {"source": str(SOURCE.relative_to(PRIVATE)), "sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
    "generated_identical": SOURCE.read_bytes() == ARTIFACT.read_bytes(), "review_sha256": hashlib.sha256(REVIEW.read_bytes()).hexdigest(),
    "method": "Only current single source and existing private scripted fixtures imported; no paid inference or archived source execution.",
    "checks": checks, "results": RESULTS}
output = Path(__file__).with_name("single-results.json")
output.write_text(json.dumps(payload, indent=2, ensure_ascii=False, default=str) + "\n")
print(json.dumps({"path": str(output), "probes": len(RESULTS), "source_sha256": payload["sha256"],
    "summary": {name: {key: value for key, value in row.items() if key in {"finished", "steps", "purchases", "escaped_exception", "specialist_remains", "present"}} for name, row in RESULTS.items()}}, indent=2))
