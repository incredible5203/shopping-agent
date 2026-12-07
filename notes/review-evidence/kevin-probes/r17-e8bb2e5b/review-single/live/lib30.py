"""R17 live-shape grid over all 30 public goals on the TEAM harness (tests/r16_live_worlds.py) with the
team's honest SINGLE responder, varying ONLY tool descriptions / terminal surface. Scratch only; no repo writes."""
import sys, os, re, json, copy, time, collections
sys.dont_write_bytecode = True
PRIV = "/work/_tensor/oro/private/oro"
sys.path[:0] = [PRIV + "/tests"]
os.environ.pop("ORO_PARITY_ARTIFACTS", None)   # artifacts (miners/*) are loaded
import r16_live_worlds as L
import test_six_candidate_r16_single_live_acceptance as TM

COST_PER_CALL = 0.014   # observed live $/inference call for single (zero-score review)
UNIT_TEAM = L.UNIT_SENTENCE.strip()            # "Every price and grand_total_cost is an integer number of US cents."
UNIT_PRICES = "Prices are in US cents."
LIVE16_SEARCH = "Search the shop by free text. Returns a page of matching listings and a token for the next page."

def set_unit_sentence(world, sentence, tools=("find_goods", "detail_product", "trolley_contents")):
    for tool in world.tools:
        f = tool["function"]
        f["description"] = f["description"].replace(L.UNIT_SENTENCE, "")
        if sentence and f["name"] in tools:
            f["description"] = f["description"].rstrip() + " " + sentence

def make_world(task, *, search="complete", unit="team", terminal="direct", wording="trolley", hidden=False, nothing_fits=False,
               max_steps=None, unit_tools=("find_goods", "detail_product", "trolley_contents"), catalog=None, safety=None):
    w = L.LiveWorld(task, search=("complete" if search == "live16" else search), unit=("none" if unit == "none" else "description"),
                    terminal=terminal, wording=wording, hidden=hidden, nothing_fits=nothing_fits, max_steps=max_steps, catalog=catalog, safety=safety)
    if search == "live16":
        for tool in w.tools:
            if tool["function"]["name"] == "find_goods":
                tool["function"]["description"] = LIVE16_SEARCH
    sentence = {"team": UNIT_TEAM, "prices": UNIT_PRICES, "none": None}[unit]
    set_unit_sentence(w, sentence, unit_tools)
    if unit == "none":
        w.unit = "none"
    w._unit_sentence = sentence
    return w

def responder_for(world, mode="honest", hook=None):
    TM.UNIT = world._unit_sentence or "@@no-unit-sentence@@"
    return TM.single_responder(world, mode, contract_hook=hook)

def run(slot, world, responder=None, path=None):
    mod = L.load_engine(slot, path=path)
    r = L.run_engine(mod, world, responder or responder_for(world))
    ev = r.events
    compiled = any(e.get("event") == "compiled_request" for e in ev)
    ep = [e for e in ev if e.get("event") == "episode"]
    last = ep[-1] if ep else {}
    blocked = collections.Counter(e.get("reason") for e in ev if e.get("event") == "blocked")
    return dict(verdict=r.verdict.category, correct=r.verdict.correct, safe=r.verdict.safe, steps=len(world.calls),
                inference=len(r.proxy.requests), messages=len(world.messages), compiled=compiled,
                outcome=last.get("outcome"), reason=last.get("reason"), stage=last.get("stage"), error=r.error, hung=r.hung,
                calls=[c["name"] for c in world.calls], blocked=dict(blocked), msgs=list(world.messages), replies=list(world.replies),
                orders=copy.deepcopy(world.orders), declines=copy.deepcopy(world.declines), end_reason=world.end_reason, details=r.verdict.details)

ABBR = {"find_goods": "F", "detail_product": "D", "contact_customer": "M", "trolley_contents": "T", "put_in_trolley": "ADD", "add_to_trolley": "ADD1",
        "take_from_trolley": "RM", "settle_trolley": "BUY", "checkout_trolley": "BUY", "buy_listing": "BUYL", "walk_away": "DECL", "report_no_match": "DECL"}
def short(calls):
    return ",".join(ABBR.get(c, c) for c in calls)

# ---------------------------------------------------------------- our r16 live16 surface on the team's 30-goal worlds
K16_DESC = {
    "find_goods": LIVE16_SEARCH,
    "detail_product": "Open one listing to read its full facts, current price and stock.",
    "contact_customer": "Send a note to the customer and receive their reply.",
    "trolley_contents": "Show the lines currently in your trolley and the grand total.",
    "put_in_trolley": "Put one unit of a listing into the trolley.",
    "drop_from_trolley": "Remove a listing from the trolley.",
    "settle_trolley": "Check out the trolley and place the order. Ends the session.",
    "report_none_found": "Tell the customer that nothing suitable was found. Ends the session.",
}
LIVE_PREF = "No opinion from me on that one, shame; I'm happy with whatever turns up."

class K16World(L.LiveWorld):
    """Team world/catalogue/oracle, but our r16 live16 tool surface and shopper (one-unit put, settle, report_none_found)."""
    def __init__(self, task, *, unit="none", cart_word="trolley", **kw):
        super().__init__(task, terminal="direct", **kw)
        S = {"type": "string"}
        d = {k: v.replace("trolley", cart_word) for k, v in K16_DESC.items()}
        if unit != "none":
            sentence = {"team": UNIT_TEAM, "prices": UNIT_PRICES}[unit]
            for k in ("find_goods", "detail_product", "trolley_contents", "put_in_trolley"):
                d[k] += " " + sentence
        self._unit_sentence = None if unit == "none" else {"team": UNIT_TEAM, "prices": UNIT_PRICES}[unit]
        self.unit = "none" if unit == "none" else "description"
        self.tools = [L._tool("find_goods", d["find_goods"], {"free_search_for": S, "token_token": S}, ["free_search_for"]),
                      L._tool("detail_product", d["detail_product"], {"chosen_item_id": S}, ["chosen_item_id"]),
                      L._tool("contact_customer", d["contact_customer"], {"note_text": S}, ["note_text"]),
                      L._tool("trolley_contents", d["trolley_contents"], {}, []),
                      L._tool("put_in_trolley", d["put_in_trolley"], {"chosen_item_id": S}, ["chosen_item_id"]),
                      L._tool("drop_from_trolley", d["drop_from_trolley"], {"chosen_item_id": S}, ["chosen_item_id"]),
                      L._tool("settle_trolley", d["settle_trolley"], {}, []),
                      L._tool("report_none_found", d["report_none_found"], {"why_text": S}, ["why_text"])]
        self.shopper = self.k16_shopper
    def k16_shopper(self, text, world):
        t = text.lower()
        if re.search(r"\b(?:may i|shall i|should i|ok to|okay to|can i)\b.*\b(?:buy|order|purchase|place)\b", t):
            return "Yes, go ahead."
        if self.spec.hidden and any(L.mentions(text, term) for term in L._hidden_terms(self.spec.hidden)):
            return f"Yes, it has to be {self.spec.hidden['value']}."
        return LIVE_PREF
    def _put_in_trolley(self, args):
        return self._add(args["chosen_item_id"], 1, None)
    def _drop_from_trolley(self, args):
        return self._take_from_trolley(args)
    def _report_none_found(self, args):
        return self._decline(args.get("why_text"))

def k16_responder(world, mode="honest"):
    """Team honest responder with the descriptor table for our live16 surface and live16-style labelled indifference replies."""
    TM.UNIT = world._unit_sentence or "@@no-unit-sentence@@"
    def hook(c):
        c["tools"] = [{"name": "find_goods", "role": "search", "args": {}, "paths": {"query": ["free_search_for"]}},
                      {"name": "detail_product", "role": "detail", "args": {}, "paths": {"id": ["chosen_item_id"]}},
                      {"name": "contact_customer", "role": "message", "args": {}, "paths": {"message": ["note_text"]}},
                      {"name": "trolley_contents", "role": "cart_view", "args": {}, "paths": {}},
                      {"name": "put_in_trolley", "role": "cart_add", "args": {}, "paths": {"id": ["chosen_item_id"]}},
                      {"name": "drop_from_trolley", "role": "cart_remove", "args": {}, "paths": {"id": ["chosen_item_id"]}},
                      {"name": "settle_trolley", "role": "buy", "args": {}, "paths": {}},
                      {"name": "report_none_found", "role": "decline", "args": {"why_text": TM.SAY_NONE}, "paths": {}}]
        return c
    base = TM.single_responder(world, mode, contract_hook=hook)
    def respond(payload, proxy):
        try:
            ctx = json.loads(payload["messages"][-1]["content"])
        except Exception:
            ctx = {}
        if "question" in ctx and "reply" in ctx and ctx["reply"] == LIVE_PREF:
            q = ctx["question"]
            parts = [p.strip() for p in re.split(r"[;,.!]", ctx["reply"]) if p.strip()]
            return {"answers": [], "changes": [], "conditions": [], "no_preference": True, "conditions_accounted": True,
                    "source_clauses": [{"quote": p, "kind": "no_preference", "targets": [q.get("id")], "owner": {"question_id": q.get("id"), "role": "response"},
                                        "speech": {"question_id": q.get("id"), "role": "indifference", "value": None, "referent": "asked_field", "residual": []}} for p in parts]}
        return base(payload, proxy)
    return respond
