"""R16 live-shape harness.

Observed-from-live (raw/free + raw/mind feedback traces, qualifying suite 160):
  find_goods(free_search_for, token_token) -> {count_count, further, listings_set:[{about_text, aisle_name, brand, id, name, price, stock_ok}]}
  detail_product(chosen_item_id) -> {about_text, aisle_name, brand, facts:{...}, id, name, price, stock_ok}
  contact_customer(note_text) -> {value}
  trolley_contents() -> {grand_total_cost, lines_lines:[]}
  Prices are bare numbers (no currency key). Goals give budgets in "US cents". max_steps 38, 3 messages.
INVENTED (never observed live; descriptions/arg names are guesses in the same randomized style):
  put_in_trolley(chosen_item_id), drop_from_trolley(chosen_item_id), settle_trolley(), report_none_found(why_text)
  trolley line keys {id, name, qty_count, price}; settle -> {order_ref, placed_bool}; descriptions of ALL tools.
Scripted model = honest ideal outputs per inference role (request/observe/relation/reply/search).
"""
import copy, json, re
from types import SimpleNamespace

DESC = {
    "find_goods": "Search the shop by free text. Returns a page of matching listings and a token for the next page.",
    "detail_product": "Open one listing to read its full facts, current price and stock.",
    "contact_customer": "Send a note to the customer and receive their reply.",
    "trolley_contents": "Show the lines currently in your trolley and the grand total.",
    "put_in_trolley": "Put one unit of a listing into the trolley.",
    "drop_from_trolley": "Remove a listing from the trolley.",
    "settle_trolley": "Check out the trolley and place the order. Ends the session.",
    "report_none_found": "Tell the customer that nothing suitable was found. Ends the session.",
}

def fn(name, props, required, desc=None):
    return {"type": "function", "function": {"name": name, "description": desc or DESC[name],
            "parameters": {"type": "object", "properties": props, "required": required}}}

def live_tools(desc=None, decline_required=True):
    d = dict(DESC, **(desc or {}))
    S = {"type": "string"}
    return [fn("find_goods", {"free_search_for": S, "token_token": S}, ["free_search_for"], d["find_goods"]),
            fn("detail_product", {"chosen_item_id": S}, ["chosen_item_id"], d["detail_product"]),
            fn("contact_customer", {"note_text": S}, ["note_text"], d["contact_customer"]),
            fn("trolley_contents", {}, [], d["trolley_contents"]),
            fn("put_in_trolley", {"chosen_item_id": S}, ["chosen_item_id"], d["put_in_trolley"]),
            fn("drop_from_trolley", {"chosen_item_id": S}, ["chosen_item_id"], d["drop_from_trolley"]),
            fn("settle_trolley", {}, [], d["settle_trolley"]),
            fn("report_none_found", {"why_text": S}, ["why_text"] if decline_required else [], d["report_none_found"])]

TOOL_ROLES = [
    {"name": "find_goods", "role": "search", "args": {}, "paths": {"query": ["free_search_for"], "cursor": ["token_token"]}},
    {"name": "detail_product", "role": "detail", "args": {}, "paths": {"id": ["chosen_item_id"]}},
    {"name": "contact_customer", "role": "message", "args": {}, "paths": {"message": ["note_text"]}},
    {"name": "trolley_contents", "role": "cart_view", "args": {}, "paths": {}},
    {"name": "put_in_trolley", "role": "cart_add", "args": {}, "paths": {"id": ["chosen_item_id"]}},
    {"name": "drop_from_trolley", "role": "cart_remove", "args": {}, "paths": {"id": ["chosen_item_id"]}},
    {"name": "settle_trolley", "role": "buy", "args": {}, "paths": {}},
    {"name": "report_none_found", "role": "decline", "args": {"why_text": "Nothing on the shelf fits your request."}, "paths": {}},
]


class LiveWorld:
    def __init__(self, query, products, *, max_steps=38, msg_limit=3, page=4, tools=None, shopper=None, hidden=None):
        self.query, self.products, self.max_steps, self.msg_limit, self.page = query, copy.deepcopy(products), max_steps, msg_limit, page
        self.tools = tools or live_tools()
        self.calls, self.observations, self.orders, self.declines, self.messages, self.cart = [], [], [], [], [], []
        self.finished = False
        self.hidden = hidden or {}
        self.shopper = shopper or self.default_shopper

    def default_shopper(self, text):
        t = text.lower()
        for key, answer in self.hidden.items():
            if key in t:
                return answer
        if re.search(r"\b(?:may i|shall i|should i|ok to|okay to|can i)\b.*\b(?:buy|order|purchase|place)\b", t):
            return "Yes, go ahead."
        return "No opinion from me on that one; I'm happy with whatever turns up."

    def episode(self):
        return {"environment": {"binding": {"session_id": "r16-live"}, "policy_view": {
            "query": self.query, "tools": copy.deepcopy(self.tools), "max_steps": self.max_steps, "finished": False}}}

    def row(self, p):
        return {"about_text": "", "aisle_name": p["aisle"], "brand": p.get("brand"), "id": p["id"], "name": p["name"], "price": p["price"], "stock_ok": p["stock"]}

    def by_id(self, i):
        return next((p for p in self.products if p["id"] == i), None)

    def lines(self):
        out = [{"id": l["id"], "name": self.by_id(l["id"])["name"], "qty_count": l["q"], "price": self.by_id(l["id"])["price"]} for l in self.cart]
        return {"grand_total_cost": sum(x["price"] * x["qty_count"] for x in out), "lines_lines": out}

    def handle(self, name, args):
        if self.finished:
            return {"error": "session finished"}
        if name == "find_goods":
            q = str(args.get("free_search_for", "")).lower()
            words = [w for w in re.findall(r"[a-z0-9]+", q) if len(w) > 2]
            hits = [p for p in self.products if any(w in (p["name"] + " " + p["aisle"]).lower() for w in words)] if words else []
            start = int(args.get("token_token") or 0) if str(args.get("token_token") or "0").isdigit() else 0
            chunk = hits[start:start + self.page]
            nxt = str(start + self.page) if start + self.page < len(hits) else None
            return {"count_count": len(hits), "further": nxt, "listings_set": [self.row(p) for p in chunk]}
        if name == "detail_product":
            p = self.by_id(args.get("chosen_item_id"))
            if not p:
                return {"error": "unknown listing"}
            return {**self.row(p), "about_text": p.get("about", ""), "facts": copy.deepcopy(p.get("facts", {}))}
        if name == "contact_customer":
            if len(self.messages) >= self.msg_limit:
                return {"error": "message budget exhausted"}
            self.messages.append(args.get("note_text"))
            return {"value": self.shopper(str(args.get("note_text")))}
        if name == "trolley_contents":
            return self.lines()
        if name == "put_in_trolley":
            p = self.by_id(args.get("chosen_item_id"))
            if not p:
                return {"error": "unknown listing"}
            line = next((l for l in self.cart if l["id"] == p["id"]), None)
            if line: line["q"] += 1
            else: self.cart.append({"id": p["id"], "q": 1})
            return self.lines()
        if name == "drop_from_trolley":
            self.cart = [l for l in self.cart if l["id"] != args.get("chosen_item_id")]
            return self.lines()
        if name == "settle_trolley":
            if not self.cart:
                return {"error": "trolley empty"}
            self.orders.append(copy.deepcopy(self.cart)); self.finished = True
            return {"order_ref": "o-1", "placed_bool": True}
        if name == "report_none_found":
            self.declines.append(copy.deepcopy(args)); self.finished = True
            return {"ack": True}
        return {"error": "unknown tool"}

    def respond(self, envelope):
        assert envelope["step"] == len(self.calls) + 1, (envelope["step"], len(self.calls))
        self.calls.append(copy.deepcopy(envelope["action"]))
        obs = self.handle(envelope["action"]["name"], envelope["action"]["args"])
        self.observations.append(copy.deepcopy(obs))
        return {"observation": obs, "finished": self.finished, "step": len(self.calls), "replayed": False}

    @property
    def outcome(self):
        if self.orders:
            return "BUY " + "+".join(f"{l['id']}x{l['q']}" for l in self.orders[-1])
        if self.declines:
            return "DECLINE"
        return "UNFINISHED"


class LiveModel:
    """Honest ideal outputs. contract: dict or callable(ctx)->dict. conditions: {cond_id: (fact_key, predicate)}."""

    def __init__(self, world, contract, conditions, kind_words, *, declare_currency=None, reply=None, repair_contract=None):
        self.world, self.contract, self.conditions, self.kind_words = world, contract, conditions, kind_words
        self.declare_currency = declare_currency
        self.reply = reply
        self.repair_contract = repair_contract
        self.requests, self.roles, self.timeout = [], [], 40
        self.compile_errors = []

    def output(self, payload, context):
        if "previous_searches" in context:
            self.roles.append("search"); return {"searches": []}
        if "query" in context and "tools" in context:
            self.roles.append("request" if "previous_contract" not in context else "request-repair")
            if "previous_contract" in context:
                self.compile_errors.append(context.get("validation_error"))
                if self.repair_contract is not None:
                    return copy.deepcopy(self.repair_contract)
            return copy.deepcopy(self.contract(context) if callable(self.contract) else self.contract)
        if "observation" in context and "tool" in context:
            self.roles.append("observe")
            o = context["observation"]; r = {"records": [], "events": []}
            if isinstance(o, dict) and isinstance(o.get("listings_set"), list):
                r["records"] = [{"path": ["listings_set", i], "id_path": ["id"], "title_path": ["name"], "category_path": ["aisle_name"],
                                 "price_path": ["price"], "stock_path": ["stock_ok"]} for i, _ in enumerate(o["listings_set"])]
            if isinstance(o, dict) and isinstance(o.get("facts"), dict):
                r["records"] = [{"path": [], "id_path": ["id"], "title_path": ["name"], "category_path": ["aisle_name"], "attributes_path": ["facts"],
                                 "price_path": ["price"], "stock_path": ["stock_ok"]}]
            if self.declare_currency and r["records"]:
                desc = context["tool"].get("description", "")
                if self.declare_currency in desc:
                    for rec in r["records"]:
                        rec["currency_semantics"] = {"unit": "US cents", "quote": self.declare_currency}
                    r["currency_semantics"] = {"unit": "US cents", "quote": self.declare_currency}
            if isinstance(o, dict) and isinstance(o.get("lines_lines"), list):
                r["cost"] = {"lines_path": ["lines_lines"], "id_path": ["id"], "quantity_path": ["qty_count"], "total_path": ["grand_total_cost"]}
                if not o["lines_lines"]:
                    r["cart_identity"] = {"lines_path": ["lines_lines"], "quote": context["tool"].get("description", "")}
            return r
        if "listing" in context:
            self.roles.append("relation")
            listing = context["listing"]; raw = listing["raw"]
            title = str(raw.get("name", "")); aisle = str(raw.get("aisle_name", ""))
            text = (title + " " + aisle).lower()
            member = any(w in text for w in self.kind_words)
            facts = raw.get("facts", {}) if isinstance(raw.get("facts"), dict) else {}
            values = []
            for item in context.get("items", []):
                for c in item.get("constraints", []):
                    spec = self.conditions.get(c["id"])
                    if not spec:
                        continue
                    key, same = spec   # same(actual) -> honest judgement that actual EQUALS the expected value (not predicate satisfaction)
                    if same is None:
                        continue           # numeric comparison: left to the native verifier
                    if key == "@title":
                        values.append({"condition": c["id"], "actual": title, "expected": c.get("value"), "relation": "equal" if same(title) else "different", "path": ["name"], "quote": title})
                    elif key in facts:
                        values.append({"condition": c["id"], "actual": facts[key], "expected": c.get("value"), "relation": "equal" if same(facts[key]) else "different", "path": ["facts", key], "quote": str(facts[key])})
            return {"relations": [{"item": item["id"], "id": listing["id"], "sku": listing["sku"], "member": member, "preserved_qualifiers": True, "contradictions": [],
                                   "evidence": [{"path": ["name"], "quote": title}], "values": values} for item in context.get("items", [])[:1]]}
        if "question" in context and "reply" in context:
            self.roles.append("reply")
            if self.reply:
                out = self.reply(context)
                if out is not None:
                    return out
            reply = context["reply"]; q = context["question"]
            yes = bool(re.match(r"\s*(?:yes|yep|sure|ok|okay)\b", reply, re.I))
            nopref = bool(re.search(r"no opinion|whatever|happy with|no preference|either is fine|doesn't matter|not fussy|fussed", reply, re.I))
            parts = [p.strip() for p in re.split(r"[;,.!]", reply) if p.strip()]
            if nopref:
                return {"answers": [], "changes": [], "conditions": [], "no_preference": True, "conditions_accounted": True,
                        "source_clauses": [{"quote": p, "kind": "no_preference", "targets": [q["id"]], "owner": {"question_id": q["id"], "role": "response"},
                                            "speech": {"question_id": q["id"], "role": "indifference", "value": None, "referent": "asked_field", "residual": []}} for p in parts]}
            return {"answers": [{"id": q["id"], "answer": True if yes else None, "quote": reply}], "changes": [], "conditions": [], "no_preference": False,
                    "conditions_accounted": True, "source_clauses": [{"quote": p, "kind": "answer", "targets": [q["id"]], "owner": {"question_id": q["id"], "role": "response"},
                                                                      "speech": {"question_id": q["id"], "role": "decision", "value": True if yes else None, "referent": "proposal", "residual": []}} for p in parts]}
        self.roles.append("other:" + ",".join(sorted(context))[:60])
        return {}

    def post(self, path, json_data=None):
        if path == "/environment/call":
            return self.world.respond(copy.deepcopy(json_data))
        payload = copy.deepcopy(json_data)
        self.requests.append(payload)
        context = json.loads(payload["messages"][-1]["content"])
        return {"model": payload["model"], "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(self.output(payload, context))}}],
                "usage": {"cost": 0.0001, "prompt_tokens": 10, "completion_tokens": 10}}

    def post_verbose(self, path, json_data=None):
        return SimpleNamespace(data=self.post(path, json_data=json_data), error=None)


def run(world, model, agent):
    agent.ProxyClient = lambda **kw: model
    events = []
    dialogue = agent.run_episode(world.episode(), telemetry=events)
    blocked = [e.get("reason") for e in events if e.get("event") == "blocked"]
    return SimpleNamespace(outcome=world.outcome, steps=len(world.calls), calls=[c["name"] for c in world.calls], inference=len(model.requests),
                           roles=list(model.roles), blocked=blocked, events=events, dialogue=dialogue, messages=list(world.messages))


def clauses_for(query, labelled):
    """labelled: list of (exact sentence quote, kind, targets). Asserts full coverage of the source."""
    covered = set()
    out = []
    for quote, kind, targets in labelled:
        assert query.count(quote) == 1, quote
        s = query.index(quote)
        covered.update(range(s, s + len(quote)))
        out.append({"span": [s, s + len(quote)], "quote": quote, "kind": kind, "targets": targets})
    missing = "".join(c for i, c in enumerate(query) if i not in covered and not c.isspace() and c not in ".,;:?!")
    assert not missing, missing
    return out


def sentences(query):
    return [s.strip() for s in re.findall(r"[^.?!]+[.?!]", query)]
