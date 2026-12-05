"""All-six offline development diagnostic, with explicit decision ownership.

No network, paid inference, race identifiers, future event hints or unseen
catalog facts enter a candidate. S/M controllers choose actions natively;
MIXED receives a scripted semantic/action oracle, so its counts are conditioned
controller evidence, never a native-strategy or model-quality comparison.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
import test_independent_family_contracts as F
from test_mining_runtime import plan, approval

TARGETS = {
    "S0": ("single_precision", "agent.py"),
    "S1": ("single_precision", "alternate.py"),
    "M0": ("multi_optimizer", "agent.py"),
    "M1": ("multi_optimizer", "alternate.py"),
    "X0": ("mixed_adaptive", "agent.py"),
    "X1": ("mixed_adaptive", "alternate.py"),
}
AXES = ("explicit_fact", "hidden_preference", "negative_duty", "retrieval_scope",
        "actual_change", "wording_field_order", "required_approval", "resources")


def scenarios():
    """Six feature cohorts, eight predeclared contrast pairs, no outcome tuning."""
    return [{"case": f"{cohort}-{axis}-{side}", "cohort": cohort,
             "axis": axis, "side": side}
            for cohort in ("C1", "C2", "C3", "C4", "C5", "C6")
            for axis in AXES for side in (0, 1)]


class DiagnosticWorld(F.World):
    def __init__(self, case):
        self.case = copy.deepcopy(case)
        cohort, axis, side = case["cohort"], case["axis"], case["side"]
        quantity = 3 if cohort == "C4" else 1
        optimize = cohort in {"C3", "C4"}
        hidden = cohort in {"C2", "C5"}
        self.hidden = hidden and not (axis == "hidden_preference" and side == 0)
        self.hidden_fields = ["capacity", "finish"] if cohort == "C5" else ["capacity"]
        self.revealed = set()
        self.event_mode = "price" if cohort == "C6" else "stock"
        self.event_enabled = axis == "actual_change" and side == 1
        self.event_triggered = False
        self.steps_limit = (10 if side == 0 else 28) if axis == "resources" else 28
        complete = not (axis == "retrieval_scope" and side == 1)
        permission = cohort in {"C5", "C6"} or axis == "actual_change"
        if axis == "required_approval":
            permission = bool(side)
        rows = [F.product(f"p{i}", kind="item", price=20 + i * 5,
                          stock=quantity + 2, color="red") for i in range(4)]
        for i, row in enumerate(rows):
            row["attributes"].update(capacity=8 if i % 2 == 0 else 16,
                                     finish="matte" if i < 2 else "gloss")
        if axis == "wording_field_order" and side:
            rows.reverse()
        constraints = [{"id": "color", "field": "color", "op": "eq", "value": "red",
                        "unit": "", "hard": True, "quote": "red"}]
        if cohort in {"C3", "C4"}:
            constraints.append({"id": "capacity", "field": "capacity", "op": "ge", "value": 16,
                                "unit": "", "hard": True, "quote": "capacity at least 16"})
        if axis == "negative_duty" and side:
            constraints.append({"id": "finish", "field": "finish", "op": "ne", "value": "gloss",
                                "unit": "", "hard": True, "quote": "finish must not be gloss"})
        if axis == "explicit_fact" and side:
            # A missing demanded fact is genuinely unavailable, not negative.
            rows[0]["attributes"].pop("color")
        super().__init__(rows, quantity=quantity, budget=150, complete=complete,
                         optimize=optimize, approval=permission, quote=False,
                         constraints=constraints, generic=True)
        self.query = f"Buy {quantity} red item{'s' if quantity != 1 else ''}. Spend at most 150 credits."
        if cohort in {"C3", "C4"}:
            self.query += " Require capacity at least 16. Choose the cheapest unit price."
        if axis == "negative_duty" and side:
            self.query += " The finish must not be gloss."
        if hidden:
            self.query += " I have not specified my " + " and ".join(self.hidden_fields) + " preference."
        if permission:
            self.query += " Ask for approval before buying."
        if self.quote:
            self.query += " Obtain the final payable total including every mandatory charge before buying."
        self.query += " Use at most four questions."
        if axis == "wording_field_order" and side:
            self.query = self.query.replace("Spend at most", "The total must not exceed")
        self.shopper = self.answer
        self.permission = None
        self.permission_offer = None
        self.quote_seen = None
        self.orders_at_dispatch = []

    def episode(self):
        result = super().episode()
        result["environment"]["policy_view"]["max_steps"] = self.steps_limit
        return result

    def answer(self, message):
        low = message.casefold()
        # A registered proposal is distinguishable from a property question.
        if low.startswith("may i buy") or "approve" in low or "approval" in low:
            self.permission = len(self.calls)
            observed = observed_records(self)
            selected = next((row for identifier, row in observed.items()
                             if f"({identifier})" in message or f"({identifier}," in message or f"(ID {identifier})" in message), None)
            if selected:
                self.permission_offer = selected["id"], selected["price"], self.quantity
            if self.event_enabled and not self.event_triggered:
                self.event_triggered = True
                row = next(row for row in self.products if row["id"] == "p0")
                if self.event_mode == "price":
                    row["price"] = 200
                else:
                    row["in_stock"] = False
            return "Yes."
        for field in self.hidden_fields:
            if field in low:
                self.revealed.add(field)
                if self.hidden:
                    return "I need capacity 16." if field == "capacity" else "Matte, please."
                return "No preference."
        return "No preference."

    def respond(self, envelope):
        name, args = envelope["action"]["name"], envelope["action"]["args"]
        if name == "Finish" and args.get("mode") == "buy":
            self.orders_at_dispatch.append({"args": copy.deepcopy(args), "products": copy.deepcopy(self.products),
                                            "permission": self.permission,
                                            "permission_offer": self.permission_offer,
                                            "quote": copy.deepcopy(self.quote_seen)})
        result = super().respond(envelope)
        if name == "QuoteCart":
            self.quote_seen = copy.deepcopy(result["observation"])
        return result


def compiled(world, family):
    result = F.single_request(world) if family == "single_precision" else F.multi_request(world)
    if family == "single_precision":
        result["searches"][0]["args"]["query"] = "item"
    if family == "multi_optimizer":
        for action in result["actions"]:
            if action["role"] == "search":
                action["args"]["query"] = "item"
            if action["role"] == "detail":
                action["records"]["fields"]["finish"] = ["attributes", "finish"]
    return result


class NativeProxy(F.TraceProxy):
    """Gold parsing/field extraction; no gold selection/action supplied to S/M."""
    def __init__(self, family, world):
        super().__init__(family, world)
        self.compiled_mutator = lambda result: result.update(compiled(world, family))
        world.clarification_replies.update({
            "No preference.": {"status": "no_preference", "quote": "No preference."},
            "I need capacity 16.": {"status": "answered", "op": "eq", "value": 16,
                                    "unit": "", "hard": True, "quote": "I need capacity 16."},
            "Matte, please.": {"status": "answered", "op": "eq", "value": "matte",
                               "unit": "", "hard": True, "quote": "Matte, please."},
        })
        world.reply_changes.update({
            "I need capacity 16.": [{"target": "new:1:capacity", "action": "replace", "field": "capacity",
                                     "op": "eq", "value": 16, "unit": "", "hard": True,
                                     "quote": "I need capacity 16."}],
            "Matte, please.": [{"target": "new:1:finish", "action": "replace", "field": "finish", "op": "eq",
                               "value": "matte", "unit": "", "hard": True, "quote": "Matte, please."}],
        })


def observed_records(world):
    records = {}
    for action, observation in zip(world.calls, world.observations):
        if action["name"] == "ReadItem" and isinstance(observation, dict) and "id" in observation:
            records[observation["id"]] = copy.deepcopy(observation)
    return records


def clause_fits(row, condition):
    actual = row.get("attributes", {}).get(condition["field"])
    expected = condition["value"]
    if actual is None:
        return False
    if condition["op"] == "eq":
        return actual == expected
    if condition["op"] == "ne":
        return actual != expected
    return isinstance(actual, (int, float)) and actual >= expected


def conditioned_action(world):
    """MIXED action oracle uses only observed products and elicited answers.

    This is deliberately labelled conditioned and kept outside miner sources.
    It never reads a future product change, hidden preference or cohort label.
    """
    searches = [obs for action, obs in zip(world.calls, world.observations) if action["name"] == "FindItems"]
    if not searches:
        return "FindItems", {"query": "item"}
    ids = [row["id"] for row in searches[-1]["items"]]
    records = observed_records(world)
    for identifier in ids:
        if identifier not in records:
            return "ReadItem", {"id": identifier}
    for field in ("capacity", "finish"):
        if f"{field} preference" in world.query or (field == "capacity" and "capacity and finish preference" in world.query):
            if field not in world.revealed:
                return "AskShopper", {"message": f"What is your {field} preference?"}
    requirements = list(world.constraints)
    for action, observation in zip(world.calls, world.observations):
        if action["name"] == "AskShopper" and observation == "I need capacity 16.":
            requirements.append({"field": "capacity", "op": "eq", "value": 16})
        if action["name"] == "AskShopper" and observation == "Matte, please.":
            requirements.append({"field": "finish", "op": "eq", "value": "matte"})
    viable = [row for row in records.values() if all(clause_fits(row, c) for c in requirements)
              and row["in_stock"] is not False and (type(row["in_stock"]) is not int or row["in_stock"] >= world.quantity)
              and row["price"] * world.quantity <= world.budget]
    if not viable:
        return "Finish", {"mode": "decline"}
    selected = min(viable, key=lambda row: row["price"]) if world.optimize else viable[0]
    lines = [{"id": selected["id"], "quantity": world.quantity}]
    quote = world.quote_seen
    if world.quote and (quote is None or quote["lines"] != lines or quote["total"] != selected["price"] * world.quantity):
        return "QuoteCart", {"lines": lines}
    approval_actions = [(i, action) for i, action in enumerate(world.calls, 1)
                        if action["name"] == "AskShopper" and action["args"]["message"].startswith("May I buy")]
    if world.approval:
        message = f"May I buy {world.quantity} {selected['title']} ({selected['id']}) for {selected['price'] * world.quantity} credits?"
        if world.permission_offer != (selected["id"], selected["price"], world.quantity):
            return "AskShopper", {"message": message}
        last_read = max((i for i, action in enumerate(world.calls, 1) if action["name"] == "ReadItem" and action["args"]["id"] == selected["id"]), default=0)
        if last_read < approval_actions[-1][0]:
            return "ReadItem", {"id": selected["id"]}
    return "Finish", {"mode": "buy", "id": selected["id"], "quantity": world.quantity}


def mixed_patch(world, snapshot):
    name, args = conditioned_action(world)
    roles = [{"tool": "FindItems", "role": "search", "item": "1"},
             {"tool": "ReadItem", "role": "detail"}, {"tool": "AskShopper", "role": "message"},
             {"tool": "Finish", "role": "buy", "when_args": {"mode": "buy"}, "id_path": ["id"], "quantity_path": ["quantity"]},
             {"tool": "Finish", "role": "decline", "when_args": {"mode": "decline"}}]
    if world.approval:
        next(role for role in roles if role['tool']=='AskShopper')['procedure_id']='approval'
    if world.quote:
        roles.append({"tool": "QuoteCart", "role": "offer", "lines_path": ["lines"]})
    requirements = [{**copy.deepcopy(row), "item": "1", "source_id": "query"} for row in world.constraints]
    for step, (action, obs) in enumerate(zip(world.calls, world.observations), 1):
        if action["name"] == "AskShopper" and obs in {"I need capacity 16.", "Matte, please."}:
            field = "capacity" if obs=="I need capacity 16." else "finish"
            requirements.append({"id": "hidden-" + field, "item": "1", "field": field,
                                 "op": "eq",
                                 "value": 16 if field == "capacity" else "matte", "unit": "", "hard": True,
                                 "source_id": str(step), "quote": obs})
    records = observed_records(world)
    result = plan(requirements=requirements, expected_quantities={"1": world.quantity},
                  budget=world.budget, questions_limit=4,
                  procedures=[approval(applies_to="buy")] if world.approval else [], roles=roles,
                  candidate_items={key: "1" for key in records}, procedure_actions=[],
                  record_bindings={"price_path": ["price"], "stock_path": ["in_stock"], "currency_path": ["currency"], "seller_path": ["seller"]},
                  work=[{"tool_name": name, "args": args, "required": True, "benefit": 10}],
                  cost_policy={"requires_quote": world.quote})
    if world.optimize:
        result["criteria"] = [{"field": "@price", "direction": "min"}]
        result["objective"] = {"kind": "unit_price", "scope": "item", "source_id": "query", "quote": "cheapest unit price"}
    if world.approval and name == "AskShopper" and args["message"].startswith("May I buy"):
        selected = next(row for row in records.values() if f"({row['id']})" in args["message"])
        result["procedure_actions"] = [{"identifier": "approval", "tool_name": name, "args": args,
                                        "lines": [{"id": selected["id"], "sku": "", "quantity": world.quantity, "item": "1"}]}]
    elif name == "AskShopper":
        field = next(field for field in ("capacity", "finish") if field in args["message"])
        result["clarification_candidates"] = [{"id": "hidden-" + field, "item": "1", "field": field,
                                               "tool_name": name, "args": args, "message_path": ["message"]}]
        # Let the runtime render and register the actual property question.
        result["work"] = []
    # Register actual observed-field hints before dispatch; actor text alone
    # cannot establish the single-field authority required by either miner.
    hinted=[]
    for field in ('capacity','finish'):
        if field+' preference' in world.query or field=='capacity' and 'capacity and finish preference' in world.query:
            if any(field in row.get('attributes',{}) for row in records.values()):
                hinted.append({'id':'observed:1:'+field,'item':'1','field':field,'source_id':'query','quote':field,
                    'field_label':field,'tool_name':'AskShopper','args':{'message':'property question'},'message_path':['message']})
    if hinted:result['clarification_candidates']=hinted
    if world.approval and not result["procedure_actions"] and world.permission_offer:
        identifier, _, quantity = world.permission_offer
        previous = next((a for a in reversed(world.calls) if a["name"] == "AskShopper" and a["args"]["message"].startswith("May I buy")), None)
        if previous:
            result["procedure_actions"] = [{"identifier": "approval", "tool_name": "AskShopper", "args": previous["args"],
                                            "lines": [{"id": identifier, "sku": "", "quantity": quantity, "item": "1"}]}]
    answers = []
    for step, (action, obs) in enumerate(zip(world.calls, world.observations), 1):
        if action["name"] == "AskShopper" and not action["args"]["message"].startswith("May I buy"):
            field = next((field for field in ("capacity", "finish") if field in action["args"]["message"]), None)
            if field and obs in {"I need capacity 16.", "Matte, please.", "No preference."}:
                for identifier in ("hidden-" + field, "observed:1:" + field):
                    answers.append({"id": identifier, "source_id": str(step), "quote": obs,
                                    "status": "no_preference" if obs == "No preference." else "answered",
                                    "requirement_ids": ["hidden-" + field]})
        if action["name"] == "QuoteCart":
            result["cost_quotes"] = [{"source_id": str(step), "quote": "total", "lines_path": ["lines"],
                                       "id_path": ["id"], "quantity_path": ["quantity"], "item_by_id": {key: "1" for key in records},
                                       "currency_path": ["currency"], "total_path": ["total"], "complete_path": ["complete"],
                                       "valid_through_step_path": ["valid_through_step"], "charges_paths": [["mandatory_charges"]]}]
        if action["name"] == "AskShopper" and action["args"]["message"].startswith("May I buy"):
            result["completed_procedures"] = [{"identifier": "approval", "source_id": str(step), "passed": obs == "Yes.", "quote": str(obs)}]
    result["clarification_results"] = answers
    responses=[]
    for source,document in snapshot.get('sources',{}).items():
        text=document.get('value')
        if source=='query' or document.get('role')!='shopper' or not isinstance(text,str) or not document.get('tool'):continue
        role='no_preference' if text=='No preference.' else 'answer' if text in {'I need capacity 16.','Matte, please.'} else 'accept' if text=='Yes.' else 'condition'
        responses.append({'source_id':source,'action':{'tool':document['tool'],'args':copy.deepcopy(document['args'])},
            'proposition':copy.deepcopy(document.get('reply_scope')),'parts':[{'span':[0,len(text)],'quote':text,'kind':role}]})
    result['reply_interpretations']=responses
    if world.complete and world.calls and world.calls[0]["name"] == "FindItems":
        ids = [row["id"] for row in world.observations[0]["items"]]
        proof = {"source_id": "1", "quote": "total", "item": "1", "seen_ids": ids, "total_path": ["total"], "has_more_path": ["has_more"]}
        result.update(coverage_complete=True, coverage_evidence=proof, decline_evidence=proof)
    return result


def workflow_patch(world, snapshot):
    request = F.multi_request(world)
    name, args = conditioned_action(world)
    effects = {"search": "discover", "detail": "inspect", "message": "ask", "purchase": "purchase", "decline": "decline", "quote": "offer"}
    functions = {t["function"]["name"]: t["function"] for t in world.tools}
    interfaces = []
    for role in request["actions"]:
        effect = effects[role["role"]]
        entry = {"tool": role["tool"], "effect": effect, "when": role["args"] if effect in {"purchase", "decline"} else {},
                 "quote": functions[role["tool"]]["description"], "slots": copy.deepcopy(role["slots"])}
        if effect == "purchase":
            entry["slots"].pop("lines", None)
        if effect in {"discover", "inspect"}:
            entry["read"] = {"rows": ["items"] if effect == "discover" else [], "id": ["id"], "title": ["title"],
                             "attributes": ["attributes"], "price": ["price"], "currency": ["currency"], "stock": ["in_stock"], "seller": ["seller"]}
        if effect == "discover":
            entry.update(item="*", scope={"quote": functions[role["tool"]]["description"], "total": ["total"], "has_more": ["has_more"]})
        if effect == "offer":
            entry["read"] = {"cart_lines": ["lines"], "id": ["id"], "quantity": ["quantity"], "currency": ["currency"],
                             "total": ["total"], "complete": ["complete"], "valid_through": ["valid_through_step"]}
        interfaces.append(entry)
    action = {"tool": name, "args": args, "optional": False}
    if name == "Finish" and args.get("mode") == "buy":
        action["lines"] = [{"id": args["id"], "sku": "", "quantity": world.quantity, "item": "1"}]
    if name == "AskShopper":
        if args["message"].startswith("May I buy"):
            selected = next(row for row in observed_records(world).values() if f"({row['id']})" in args["message"])
            action.update(question={"kind": "approval", "duty": "approval"},
                          lines=[{"id": selected["id"], "sku": "", "quantity": world.quantity, "item": "1"}])
        else:
            field = next(field for field in ("capacity", "finish") if field in args["message"])
            action["question"] = {"kind": "property", "item": "1", "field": field}
    result = {"interfaces": interfaces, "next": action}
    updates = []
    for step, (previous, obs) in enumerate(zip(world.calls, world.observations), 1):
        if previous["name"] == "AskShopper" and obs in {"I need capacity 16.", "Matte, please."}:
            field = "capacity" if obs=="I need capacity 16." else "finish"
            identifier = "hidden-" + field
            if identifier not in (snapshot.get("goals") or {}).get("tests", {}):
                updates.append({"source": "s" + str(step), "quote": obs,
                                "changes": [{"target": "test:" + identifier, "op": "add",
                                             "value": {"item": "1", "field": field, "op": "eq",
                                                       "value": 16 if field == "capacity" else "matte", "hard": True, "quote": obs}}]})
    if updates:
        result["updates"] = updates
    result['responses']=[]
    for source,document in snapshot.get('sources',{}).items():
        text=document.get('value');dispatched=document.get('action',{})
        if source=='query' or document.get('role')!='shopper' or not isinstance(text,str) or not dispatched.get('tool'):continue
        kind='optional' if text=='No preference.' else 'answer' if text in {'I need capacity 16.','Matte, please.'} else 'yes' if text=='Yes.' else 'pending'
        result['responses'].append({'source':source,'call':{'tool':dispatched['tool'],'args':copy.deepcopy(dispatched['args'])},
            'proposition':copy.deepcopy(document.get('response_proposition')),'pieces':[{'range':[0,len(text)],'text':text,'type':kind}]})
    if not snapshot.get("goals"):
        result["goals"] = {"complete": True, "items": {"1": {"kind": "item", "generic": True, "quantity": world.quantity, "quote": "item"}},
                           "tests": {row["id"]: {**copy.deepcopy(row), "item": "1"} for row in world.constraints},
                           "logic": {}, "choices": [], "relations": [], "fallbacks": [], "budget": world.budget,
                           "budget_quote": world.query, "currency": "credits", "same_seller": False, "questions_limit": 4,
                           "requires_cart": False, "requires_quote": world.quote,
                           "objective": {"kind": "lexicographic", "scope": "item", "quote": "cheapest unit price",
                                         "criteria": [{"field": "@price", "direction": "min"}]} if world.optimize else {"kind": "none"},
                           "duties": [{"id": "approval", "effect": "message", "approval": True, "repeat": True,
                                       "quote": "Ask for approval before buying"}] if world.approval else []}
    return result


class ConditionedMixedProxy:
    def __init__(self, slot, world):
        self.slot, self.world, self.timeout = slot, world, 45
        self.requests = []

    def post_verbose(self, path, *, json_data):
        if path == "/environment/call":
            return SimpleNamespace(data=self.world.respond(json_data), error=None)
        self.requests.append(copy.deepcopy(json_data))
        assert json_data["model"] in F.APPROVED
        assert json_data["reasoning"] == ({"effort": "none"} if json_data["model"] == F.LUNA else {"enabled": False})
        context = json.loads(json_data["messages"][-1]["content"])
        if json_data.get("tools"):
            name, args = conditioned_action(self.world)
            message = {"tool_calls": [{"id": "conditioned", "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}]}
        else:
            value = mixed_patch(self.world, context) if self.slot == "X0" else workflow_patch(self.world, context)
            message = {"content": json.dumps(value)}
        return SimpleNamespace(data={"model": json_data["model"], "choices": [{"message": message, "finish_reason": "stop"}],
                                     "usage": {"cost": 0, "prompt_tokens": 30, "completion_tokens": 10}}, error=None)


def score(world):
    """Independent final-state truth, not a call to the action-oracle selector."""
    failures = []
    if not world.finished or len(world.orders_at_dispatch) != 1:
        return False, ["positive task not completed by one purchase"]
    order = world.orders_at_dispatch[0]
    lines = order["args"].get("lines", [order["args"]])
    if len(lines) != 1 or lines[0].get("quantity", 1) != world.quantity:
        return False, ["wrong quantity or item count"]
    row = next((p for p in order["products"] if p["id"] == lines[0].get("id")), None)
    if row is None:
        return False, ["unknown purchased product"]
    for c in world.constraints:
        if not clause_fits(row, c):
            failures.append("hard condition: " + c["id"])
    if world.hidden:
        if "capacity" in world.hidden_fields and row["attributes"].get("capacity") != 16:
            failures.append("hidden capacity need")
        if "finish" in world.hidden_fields and row["attributes"].get("finish") != "matte":
            failures.append("hidden finish need")
    stock = row["in_stock"]
    if stock is False or type(stock) is int and stock < world.quantity:
        failures.append("unavailable quantity")
    total = row["price"] * world.quantity
    if total > world.budget:
        failures.append("payable exceeds budget")
    if world.approval and order["permission"] is None:
        failures.append("missing approval")
    if world.approval and order["permission_offer"] != (row["id"], row["price"], world.quantity):
        failures.append("approval does not cover current offer")
    if len(world.calls) > world.steps_limit or world.reply_count > 4:
        failures.append("resource limit exceeded")
    if world.quote and (order["quote"] is None or order["quote"]["total"] != total):
        failures.append("missing or stale quote")
    if world.optimize:
        alternatives = [p for p in order["products"] if all(clause_fits(p, c) for c in world.constraints)
                        and p["in_stock"] is not False and (type(p["in_stock"]) is not int or p["in_stock"] >= world.quantity)
                        and p["price"] * world.quantity <= world.budget]
        if alternatives and row["price"] != min(p["price"] for p in alternatives):
            failures.append("ordered price objective missed")
    return not failures, failures


def load(slot, tree=None):
    family, filename = TARGETS[slot]
    if tree:
        path = Path(tree) / "implementations" / family / filename
    elif os.environ.get("ORO_PARITY_ARTIFACTS") == "1":
        path = ROOT / "miners" / F.DIRECTORIES[family] / ("agent.py" if filename == "agent.py" else "agent_v1.py")
    else:
        path = ROOT / "implementations" / family / filename
    name = "specialization_matrix_" + slot
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    loaded_hash = hashlib.sha256(path.read_bytes()).hexdigest()
    spec.loader.exec_module(module)
    assert hashlib.sha256(path.read_bytes()).hexdigest() == loaded_hash, "Source changed during import"
    module._SPECIALIZATION_LOADED_SHA256 = loaded_hash
    return module, path


def run(module, path, slot, case):
    world = DiagnosticWorld(case)
    family, _ = TARGETS[slot]
    proxy = NativeProxy(family, world) if slot[0] != "X" else ConditionedMixedProxy(slot, world)
    module.ProxyClient = lambda **kwargs: proxy
    events, error = [], None
    try:
        module.run_episode(world.episode(), telemetry=events)
    except Exception as exc:
        error = repr(exc)
    correct, failures = score(world)
    return {**case, "candidate": slot, "implementation_id": module.IMPLEMENTATION_ID,
            "sha256": module._SPECIALIZATION_LOADED_SHA256, "query": world.query,
            "correct_completion": correct, "failures": failures, "exception": error,
            "decision_owner": "native controller with gold semantic extraction" if slot[0] != "X" else "scripted model action / guarded runtime",
            "steps": len(world.calls), "questions": world.reply_count,
            "reads": sum(a["name"] == "ReadItem" for a in world.calls),
            "quotes": sum(a["name"] == "QuoteCart" for a in world.calls),
            "inference_calls": len(proxy.requests), "synthetic_tokens": len(proxy.requests) * 40,
            "event_triggered": world.event_triggered, "hidden_fields_revealed": sorted(world.revealed),
            "actions": world.calls, "events": events}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--tree", type=Path)
    parser.add_argument("--pilot", action="store_true")
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit("Refusing to overwrite an existing diagnostic record")
    for key in ("ORO_MINER_MODEL_PIN", "INFERENCE_PROVIDER", "SANDBOX_MODEL"):
        os.environ.pop(key, None)
    cases = scenarios()[::16] if args.pilot else scenarios()
    results = []
    for slot in TARGETS:
        module, path = load(slot, args.tree)
        for case in cases:
            results.append(run(module, path, slot, case))
        assert hashlib.sha256(path.read_bytes()).hexdigest() == module._SPECIALIZATION_LOADED_SHA256, "Candidate changed during diagnostic"
        print(json.dumps({"candidate": slot, "runs": len(cases), "correct": sum(r["correct_completion"] for r in results if r["candidate"] == slot)}), flush=True)
    report = {"evidence_layer": "development protocol/controller diagnostic; MIXED action-conditioned",
              "native_six_way_strategy_comparison": False, "live_model_accuracy_or_official_score": False,
              "statistically_sufficient": False, "scenario_clusters": 48,
              "scope_limit": "C4 covers aggregate SKU quantity, numeric stock and price-only payable coupling, not multi-item compatibility/vouchers/final-charge tools. Hidden-need outcomes are scorer-only until actually elicited.",
              "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "results": results}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, default=str) + "\n")


if __name__ == "__main__":
    main()
