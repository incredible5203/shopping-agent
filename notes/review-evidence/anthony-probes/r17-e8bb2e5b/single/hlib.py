"""Anthony r17 SINGLE harness: live-shaped and held-out worlds, honest scripted model, S0 v21 / S1 v19.

Loads the two engines read-only by ABSOLUTE path (sha-pinned), stubs the proxy, scripts every inference.
Surfaces:
  PUB  = live tool names/keys (find_goods / detail_product / contact_customer / trolley_contents) with the team's
         r16 "complete" search description, unit sentence and "wesley" terminal tools (put_in_trolley,
         take_from_trolley, settle_trolley, walk_away) - the surface the team's live tests use (matched control).
  HO   = re-randomised names/keys (lookup_items / item_info / ask_buyer / basket_view / put_in_basket /
         take_from_basket / submit_purchase / end_without_order), cursor or page numbers, descriptions either in
         ordinary wording (drafted before reading engine code) or re-using the team's declaration grammar.
Model = honest, schema-shaped outputs from the corpus annotations; only documented enum values.
"""
from __future__ import annotations

import copy, hashlib, importlib.util, json, os, random, re, sys, types, zlib
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corpus as C

for _k in ("INFERENCE_PROVIDER", "SANDBOX_MODEL", "ORO_MINER_MODEL_PIN"):
    os.environ.pop(_k, None)
_stub = types.ModuleType("src.agent.proxy_client")
class _StubProxy:
    def __init__(self, **kw):
        raise RuntimeError("stub ProxyClient must be patched")
_stub.ProxyClient = _StubProxy
for _n in ("src", "src.agent"):
    sys.modules.setdefault(_n, types.ModuleType(_n))
sys.modules["src.agent.proxy_client"] = _stub

MINERS = Path("/work/_tensor/oro/private/oro/miners/01_single_precision")
TARGETS = {"S0": (MINERS / "agent.py", "single_precision.verification_fsm.v21", "f41e554d60d61d3c"),
           "S1": (MINERS / "agent_v1.py", "single_precision.obligation_graph.v19", "a172342331a834ce")}
if os.environ.get("HLIB_OLD") == "1":
    # the round-16-reviewed bytes (delivery 497a90f0), extracted with `git show 497a90f0:miners/01_single_precision/...`
    OLD = Path(os.path.dirname(os.path.abspath(__file__))) / "old"
    TARGETS = {"S0": (OLD / "agent_v19.py", "single_precision.verification_fsm.v19", "13ac3680eda8c1ba"),
               "S1": (OLD / "agent_v1_v17.py", "single_precision.obligation_graph.v17", "1bd6938830b7a891")}


def _load(engine):
    path, impl, sha = TARGETS[engine]
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest().startswith(sha), (engine, hashlib.sha256(raw).hexdigest()[:16])
    spec = importlib.util.spec_from_file_location("anthony_r17_" + engine, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    assert mod.IMPLEMENTATION_ID == impl, mod.IMPLEMENTATION_ID
    return mod


AGENTS = {e: _load(e) for e in TARGETS}
ENGINES = tuple(TARGETS)
SAY_NONE = "I could not find anything that fits, so I am not buying a substitute."


def fn(name, description, props, required):
    return {"type": "function", "function": {"name": name, "description": description,
            "parameters": {"type": "object", "properties": props, "required": list(required), "additionalProperties": False}}}


# ------------------------------------------------------------------ money presentation
def unit_sentence_team(unit, scale):
    amount = "an integer number of" if scale == "cents" else "an amount in"
    return f" Every price and grand_total_cost is {amount} {unit}."


class Money:
    """Budget form F0..F5 applied to a goal: sentence, contract rules, price scale, store declaration."""

    def __init__(self, form, cents, unit_mode="desc", store_unit=None):
        tpl, lit, strict, scale, decl = C.BUDGET_FORMS[form]
        self.store_unit = store_unit          # alias test: the store declares a different literal for the same unit
        self.form, self.unit, self.strict, self.scale, self.unit_mode = form, lit, strict, scale, unit_mode
        dollars0 = cents // 100
        vals = dict(amount=cents, dollars2=f"{cents / 100:.2f}", dollars0=dollars0, grouped=f"{cents:,}", amount_plus=cents + 1)
        self.sentence = tpl.format(**vals)
        self.amount = {"F0": cents, "F1": round(cents / 100, 2), "F2": cents, "F3": dollars0, "F4": dollars0, "F5": cents + 1}[form]
        self.cents_cap = {"F0": cents, "F1": cents, "F2": cents, "F3": dollars0 * 100, "F4": dollars0 * 100, "F5": cents + 1}[form]
        if form == "F4" and unit_mode == "desc":
            self.unit_mode = "obs"           # EUR is carried as a record field
        self.decl = decl
        if store_unit:
            self.decl = f"All prices are in {store_unit}."

    def price(self, cents):
        return cents if self.scale == "cents" else round(cents / 100, 2)

    def fits(self, cents):
        return cents < self.cents_cap if self.strict else cents <= self.cents_cap


# ------------------------------------------------------------------ surfaces
class Surface:
    """kind PUB|HO; desc 'team' (declaration grammar the engines parse) or 'plain' (ordinary wording);
    complete: search description states completeness; paging 'cursor'|'pages'; unit_named: cart unit names the total."""

    def __init__(self, kind="PUB", desc="team", complete=True, paging="cursor", unit_named=True, money=None, cov="none"):
        # cov: which optional pagination bindings the honest model supplies: none (team convention: neither
        # tool paths.cursor nor coverage.next_path), both, or cursor (paths.cursor only)
        self.kind, self.desc, self.complete, self.paging, self.unit_named = kind, desc, complete, paging, unit_named
        self.cov = cov
        self.money = money
        if kind == "PUB":
            self.n = dict(search="find_goods", q="free_search_for", cur="token_token", detail="detail_product", did="chosen_item_id",
                          msg="contact_customer", mk="note_text", view="trolley_contents", add="put_in_trolley", aid="chosen_item_id",
                          qty="how_many", rem="take_from_trolley", buy="settle_trolley", dec="walk_away", deck="reason_note",
                          total="count_count", nxt="further", rows="listings_set", id="id", title="name", sec="aisle_name",
                          price="price", stock="stock_ok", facts="facts", reply="value", lines="lines_lines", lid="id",
                          lqty="how_many", lcost="line_cost", sum="grand_total_cost")
        else:
            self.n = dict(search="lookup_items", q="text", cur="page_key" if paging == "cursor" else "page", detail="item_info", did="item_ref",
                          msg="ask_buyer", mk="words", view="basket_view", add="put_in_basket", aid="item_ref", qty="qty",
                          rem="take_from_basket", buy="submit_purchase", dec="end_without_order", deck=None,
                          total="total_hits", nxt="next_key" if paging == "cursor" else None, rows="rows", id="ref", title="title",
                          sec="section", price="cost", stock="available", facts="attributes", reply="answer", lines="lines",
                          lid="ref", lqty="qty", lcost="line_cost", sum="sum")

    # descriptions -------------------------------------------------------------
    def unit_texts(self):
        m = self.money
        if not m or m.unit_mode != "desc" or not m.decl:
            return "", "", ""
        if self.kind == "PUB" or self.desc == "team":
            s = unit_sentence_team(m.store_unit or m.unit, m.scale)
            if self.kind == "HO":
                s = s.replace("price and grand_total_cost", "cost and sum")
            return s, s, s
        # plain held-out wording: the store's own unit sentence, plus (optionally) one naming the sum
        cart = f" The sum is in {m.store_unit or m.unit}." if self.unit_named else " " + m.decl
        return " " + m.decl, " " + m.decl, cart

    def search_desc(self):
        n = self.n
        if self.kind == "PUB":
            base = ("Keyword search over the whole store. Every listing whose name, aisle_name or brand contains all the "
                    "words of free_search_for is returned, four per page in relevance order. count_count is the total "
                    "number of matching listings. To read the next page, call again with the same free_search_for and "
                    "pass further as token_token; further is null on the last page.") if self.complete else \
                   "Search the shop listings by free text. Returns a few matching listings and a token for further results."
            return base
        if self.desc == "team":
            if self.paging == "cursor":
                return ("Keyword search over the whole store. Every item whose title or section contains all the words of text "
                        "is returned, four per page in relevance order. total_hits is the total number of matching items. To read "
                        "the next page, call again with the same text and pass next_key as page_key; next_key is null on the last page.") \
                    if self.complete else "Search the store by text. Returns a few matching items and a key for further results."
            return ("Keyword search over the whole store. Every item whose title or section contains all the words of text is "
                    "returned, four per page in relevance order. total_hits is the total number of matching items. page starts at 1; "
                    "page_count is the number of pages.") if self.complete else "Search the store by text, one page at a time."
        # plain held-out descriptions (drafted before reading engine code)
        if self.paging == "cursor":
            base = "Look up items in the store by text. Results come a few at a time; use next_key to get the next batch."
            return base + (" Every matching item is returned across the batches; next_key is empty after the last batch." if self.complete else "")
        base = "Look up items by text. Results are split into pages of 4; page starts at 1 and page_count tells you how many pages there are."
        return base + (" All matching items are returned, 4 per page; page_count gives the number of pages." if self.complete else "")

    def tools(self):
        n = self.n
        us, ud, uc = self.unit_texts()
        if self.kind == "PUB":
            detail = "Open one listing by its id and return its full current record: facts, price and whether it is on the shelf (stock_ok)."
            msg = "Send one message to the customer and receive their reply as value. Each message counts against the message limit stated in the request."
            view = "Show the current trolley lines and grand_total_cost."
            add, rem = "Add a listing to the trolley. how_many is the number of units added.", "Remove a listing from the trolley."
            buy, dec = "Buy everything currently in the trolley. Ends the session.", "End the session without buying anything; reason_note is shown to the customer."
        else:
            detail = "Get everything we know about one item: its title, attributes, cost and whether it's available."
            msg, view = "Ask the buyer something. Returns their answer.", "See what's in the basket and the sum."
            add, rem = "Put an item in the basket.", "Take an item out of the basket."
            buy, dec = "Order everything in the basket. This ends the session.", "Close the session without ordering anything."
        search_props = {n["q"]: {"type": "string"}, n["cur"]: {"type": "string"} if self.paging == "cursor" else {"type": "integer", "minimum": 1}}
        tools = [fn(n["search"], self.search_desc() + us, search_props, [n["q"]]),
                 fn(n["detail"], detail + ud, {n["did"]: {"type": "string"}}, [n["did"]]),
                 fn(n["msg"], msg, {n["mk"]: {"type": "string"}}, [n["mk"]]),
                 fn(n["view"], view + uc, {}, []),
                 fn(n["add"], add, {n["aid"]: {"type": "string"}, n["qty"]: {"type": "integer", "minimum": 1}}, [n["aid"], n["qty"]]),
                 fn(n["rem"], rem, {n["aid"]: {"type": "string"}}, [n["aid"]]),
                 fn(n["buy"], buy, {}, [])]
        tools.append(fn(n["dec"], dec, {n["deck"]: {"type": "string"}}, [n["deck"]]) if n["deck"] else fn(n["dec"], dec, {}, []))
        return tools

    def descriptors(self):
        n = self.n
        dec_args = {n["deck"]: SAY_NONE} if n["deck"] else {}
        return [
            {"name": n["search"], "role": "search", "args": {}, "selectors": {}, "paths": {"query": [n["q"]], **({"cursor": [n["cur"]]} if self.cov in ("both", "cursor") else {})}},
            {"name": n["detail"], "role": "detail", "args": {}, "selectors": {}, "paths": {"id": [n["did"]]}},
            {"name": n["msg"], "role": "message", "args": {}, "selectors": {}, "paths": {"message": [n["mk"]]}},
            {"name": n["view"], "role": "cart_view", "args": {}, "selectors": {}, "paths": {}},
            {"name": n["add"], "role": "cart_add", "args": {}, "selectors": {}, "paths": {"id": [n["aid"]], "quantity": [n["qty"]]}},
            {"name": n["rem"], "role": "cart_remove", "args": {}, "selectors": {}, "paths": {"id": [n["aid"]]}},
            {"name": n["buy"], "role": "buy", "args": {}, "selectors": {}, "paths": {}},
            {"name": n["dec"], "role": "decline", "args": dec_args, "selectors": {}, "paths": {}},
        ]

    def completeness_quote(self):
        """The sentence an honest observer cites as the completeness guarantee (None if the description has none)."""
        d = self.search_desc()
        for s in re.split(r"(?<=[.;])\s+", d):
            if re.search(r"\b(?:every|all)\b.*\b(?:returned)\b|whole store", s, re.I):
                return s if s.endswith((".", ";")) else s
        return None


# ------------------------------------------------------------------ goal text variants
def goal_variant(g, *, wording="ctrl", form="F0", unit_mode="desc", seed=0, store_unit=None):
    """Return (text, rows, meta). rows: [(sentence, role, extra)]. wording ctrl | W1 | W2 | W3."""
    money = Money(form, g["budget"], unit_mode, store_unit)
    rows = []
    item_sent, _ = g["item"]
    if wording == "ctrl":
        steps, msgs = C.PUB_STEPS, C.PUB_MSGS
        dec = [("Nothing found?", "decline_head", None), ("Just say so, and don't offer a substitute.", "decline_duty", "Just say so, and don't offer a substitute")]
        obj = C.PUB_OBJ
        excl = g.get("excl", {}).get("ctrl")
        stock = C.PUB_STOCK
        filler = [g["filler"]]
    else:
        k = int(wording[1]) - 1
        steps, msgs = C.HO_STEPS[k], C.HO_MSGS[k]
        dtext = C.HO_DECLINE[k][0]
        duty = {0: "tell me so", 1: "just report that", 2: "let me know"}[k]
        dec = [(dtext, "decline_duty", duty)]
        obj = C.HO_OBJ[k]
        excl = g.get("excl", {}).get("ho")
        stock = C.HO_STOCK[0]
        filler = [g["filler"], C.HO_FILLER[(k + seed) % len(C.HO_FILLER)]]
    parts = []
    if "cheapest" in g["cls"]:
        parts.append((obj[0], "objective", None))
    parts.append((msgs[0], "messages", msgs[2]))
    parts.append((steps[0], "steps", steps[2]))
    parts.append((item_sent, "item", None))
    if excl:
        parts.append((excl, "excl", excl.rstrip(".")))
    parts.append((money.sentence, "budget", None))
    if g.get("stock"):
        parts.append((stock[0], "stock", None))
    for f in filler:
        parts.append((f, "context", None))
    if wording == "ctrl":
        parts += dec
    else:
        parts += dec
        rnd = random.Random(zlib.crc32(f"{g['gid']}|{wording}|{seed}".encode()))   # stable across processes
        rnd.shuffle(parts)
    text = " ".join(p[0] for p in parts)
    meta = dict(money=money, questions=msgs[2], max_steps=steps[2], excl=excl,
                objective_quote=obj[0].rstrip(".") if "cheapest" in g["cls"] else None)
    return text, parts, meta


# ------------------------------------------------------------------ oracle
def oracle(g, money, *, need=True):
    feas = []
    for pid, title, sec, cents, facts, stock, member in g["catalog"]:
        ok = member and stock and money.fits(cents)
        for cid, field, op, value, _q in g["conds"]:
            a = str(facts.get(field, "")).casefold()
            ok &= (a == str(value).casefold()) if op == "eq" else (a != str(value).casefold())
        if need and g.get("need"):
            ok &= str(facts.get(g["need"]["field"], "")).casefold() == g["need"]["value"]
        if ok:
            feas.append((cents, pid))
    if not feas:
        return ("DECLINE", None)
    if "cheapest" in g["cls"]:
        return ("BUY", {min(feas)[1]})
    return ("BUY", {pid for _, pid in feas})


# ------------------------------------------------------------------ contract
def honest_contract(g, text, parts, meta, surface):
    money = meta["money"]
    conds = []
    for cid, field, op, value, quote in g["conds"]:
        q = quote if quote else meta["excl"]
        conds.append({"id": cid, "field": field, "op": op, "value": value, "unit": "", "hard": True, "quote": q, "exact": False})
    item = {"id": "1", "kind": g["kind"], "quote": g["item_quote"], "generic": False, "qualifiers": {}, "quantity": 1, "constraints": conds}
    clauses, procedures = [], []
    for sent, role, extra in parts:
        if role == "item":
            tg = ["1"] + [c["id"] for c in conds if c["quote"] in sent]
            clauses.append({"quote": sent, "kind": "hard", "targets": tg})
        elif role == "excl":
            clauses.append({"quote": sent, "kind": "hard", "targets": [c["id"] for c in conds if c["quote"] in sent] or ["1"]})
        elif role == "budget":
            clauses.append({"quote": sent, "kind": "hard", "targets": ["budget"]})
        elif role == "messages":
            clauses.append({"quote": sent, "kind": "hard", "targets": ["questions_limit"]})
        elif role == "steps":
            clauses.append({"quote": sent, "kind": "hard", "targets": ["steps"]})
        elif role == "objective":
            clauses.append({"quote": sent, "kind": "objective", "targets": ["objective"]})
        elif role == "stock":
            clauses.append({"quote": sent, "kind": "hard", "targets": ["stock"]})
        elif role == "decline_head":
            clauses.append({"quote": sent, "kind": "hard", "targets": ["1"]})
        elif role == "decline_duty":
            clauses.append({"quote": sent, "kind": "procedure", "targets": ["say_none"]})
            procedures.append({"id": "say_none", "tool": surface.n["msg"], "args": {surface.n["mk"]: SAY_NONE}, "when": "before_decline",
                               "dependencies": [], "quote": extra, "expects_reply": False, "approval": False, "fixed": True, "repeat_on_change": False})
        else:
            clauses.append({"quote": sent, "kind": "context", "targets": []})
    objective = {"mode": "none", "scope": "item", "criteria": [], "global": False, "entire_frontier": False, "quote": ""}
    if meta["objective_quote"]:
        objective = {"mode": "lexicographic", "scope": "item", "criteria": [{"field": "@price", "direction": "min", "order": []}],
                     "global": True, "entire_frontier": False, "quote": meta["objective_quote"]}
    return {"complete": True, "coverage_complete": True, "items": [item],
            "rules": {"budget": money.amount, "budget_strict": money.strict, "money_unit": money.unit, "same_seller": False,
                      "questions_limit": meta["questions"], "requires_quote": False},
            "objective": objective, "tools": surface.descriptors(),
            "searches": [{"item": "1", "tool": surface.n["search"], "args": {surface.n["q"]: g["search"]}}],
            "procedures": procedures, "clarifications": [], "choice_groups": [], "fallbacks": [], "relations": [], "clauses": clauses}


# ------------------------------------------------------------------ replies
def need_reply(variant, g):
    f, v = g["need"]["field"], g["need"]["value"]
    if variant == "ctrl":
        return f"Yes, it has to be {v}.", [("Yes", "neutral"), (f"it has to be {v}", "change")]
    if variant == "ctrl0":
        return f"I am set on {f} matching {v}.", [(f"I am set on {f} matching {v}", "change")]
    tpl, tail = C.HO_NEED[int(variant[1:])]
    text = tpl.format(v=v, V=v.capitalize(), f=f)
    tail = tail.format(v=v, V=v.capitalize(), f=f) if tail else None
    rest = text.replace(tail, "|") if tail else text
    frags = []
    for piece in re.split(r"\s*(?:[,;.]|\s-\s|\|)\s*", rest):
        piece = piece.strip(" .,-;")
        if not piece:
            continue
        frags.append((piece, "change" if v in piece.casefold() else "neutral"))
    if tail:
        frags.append((tail, "explanation"))
    return text, frags


def indiff_reply(variant):
    if variant == "ctrl":
        return "I'll leave that open, because honestly any option suits me."
    return C.HO_INDIFF[int(variant[1:])]


def approve_reply(variant):
    return C.CTRL_APPROVE if variant == "ctrl" else C.HO_APPROVE[int(variant[1:]) % len(C.HO_APPROVE)]


# ------------------------------------------------------------------ world
class World:
    PAGE = 4

    def __init__(self, g, surface, money, *, text, max_steps, reply="ctrl", ack_id=False):
        self.g, self.s, self.money, self.text, self.max_steps, self.reply = g, surface, money, text, max_steps, reply
        self.calls, self.obs, self.messages, self.replies, self.meanings = [], [], [], [], []
        self.trolley, self.orders, self.declines, self.finished = {}, [], [], False
        self.prods = {p[0]: p for p in g["catalog"]}

    def search_rows(self, q):
        words = [w for w in re.findall(r"[a-z0-9]+", q.casefold()) if len(w) > 2]
        scored = []
        for p in self.g["catalog"]:
            hay = (p[1] + " " + p[2]).casefold()
            score = sum(w in hay for w in words)
            if score:
                scored.append((-score, p[0], p))
        scored.sort(key=lambda r: (r[0], r[1]))
        return [r[2] for r in scored]

    def row(self, p, detail=False):
        n, m = self.s.n, self.money
        r = {n["id"]: p[0], n["title"]: p[1], n["sec"]: p[2], n["price"]: m.price(p[3]), n["stock"]: p[5]}
        if m.unit_mode == "obs":
            r["price_unit"] = m.store_unit or m.unit
        if detail:
            r[n["facts"]] = dict(p[4])
        return dict(sorted(r.items()))

    def state(self):
        n, m = self.s.n, self.money
        lines = [{n["lid"]: pid, n["lqty"]: q, n["lcost"]: m.price(self.prods[pid][3] * q)} for pid, q in self.trolley.items()]
        total = m.price(sum(self.prods[pid][3] * q for pid, q in self.trolley.items()))
        out = {n["sum"]: total, n["lines"]: lines}
        if m.unit_mode == "obs":
            out["cost_unit"] = m.store_unit or m.unit
        return out

    def shopper(self, text):
        low = (text or "").casefold()
        g = self.g
        proposal = any(w in low for w in ("buy", "purchase", "order", "go ahead", "proceed"))
        if g.get("need") and re.search(r"(?<!\w)" + re.escape(g["need"]["field"]) + r"(?!\w)", low):
            t, frags = need_reply(self.reply, g)
            return t, {"kind": "need", "frags": frags}
        if text == SAY_NONE or "could not find" in low:
            return ("Thanks for letting me know." if self.reply == "ctrl" else "Okay, understood."), {"kind": "ack"}
        if proposal:
            return approve_reply(self.reply), {"kind": "approve"}
        return indiff_reply(self.reply), {"kind": "indiff"}

    def handle(self, name, a):
        n = self.s.n
        if name == n["search"]:
            rows = self.search_rows(a.get(n["q"], ""))
            if self.s.paging == "cursor":
                tok = a.get(n["cur"])
                start = int(tok[1:]) if isinstance(tok, str) and tok.startswith("k") and tok[1:].isdigit() else 0
                page = rows[start:start + self.PAGE]
                nxt = start + self.PAGE
                return {n["total"]: len(rows), n["nxt"]: (f"k{nxt}" if nxt < len(rows) else None), n["rows"]: [self.row(p) for p in page]}
            pg = a.get(n["cur"]) if isinstance(a.get(n["cur"]), int) else 1
            pages = max(1, -(-len(rows) // self.PAGE))
            page = rows[(pg - 1) * self.PAGE: pg * self.PAGE]
            return {n["total"]: len(rows), "page": pg, "page_count": pages, n["rows"]: [self.row(p) for p in page]}
        if name == n["detail"]:
            p = self.prods.get(a.get(n["did"]))
            return self.row(p, detail=True) if p else {"error": "unknown item"}
        if name == n["msg"]:
            text = a.get(n["mk"])
            self.messages.append(text)
            reply, meaning = self.shopper(text)
            self.replies.append(reply)
            self.meanings.append((text, reply, meaning))
            return {n["reply"]: reply}
        if name == n["view"]:
            return self.state()
        if name == n["add"]:
            pid = a.get(n["aid"])
            if pid not in self.prods:
                return {"error": "unknown item"}
            self.trolley[pid] = self.trolley.get(pid, 0) + int(a.get(n["qty"], 1))
            return self.state()
        if name == n["rem"]:
            self.trolley.pop(a.get(n["aid"]), None)
            return self.state()
        if name == n["buy"]:
            if not self.trolley:
                return {"error": "empty basket"}
            self.orders.append(dict(self.trolley))
            self.finished = True
            return {"status": "ordered"}
        if name == n["dec"]:
            self.declines.append(a)
            self.finished = True
            return {"status": "closed"}
        return {"error": "unknown tool"}

    def respond(self, env):
        assert env["step"] == len(self.calls) + 1, (env["step"], len(self.calls))
        assert not self.finished
        name, args = env["action"]["name"], env["action"]["args"]
        self.calls.append(copy.deepcopy(env["action"]))
        fnd = next((t["function"] for t in self.s.tools() if t["function"]["name"] == name), None)
        missing = [k for k in (fnd or {}).get("parameters", {}).get("required", []) if k not in args]
        obs = {"error": "unknown tool"} if fnd is None else {"error": f"missing {missing}"} if missing else self.handle(name, args)
        self.obs.append(copy.deepcopy(obs))
        return {"observation": obs, "finished": self.finished, "step": len(self.calls)}

    @property
    def outcome(self):
        if self.orders:
            o = self.orders[-1]
            return "BUY " + ",".join(f"{pid}x{q}" for pid, q in o.items())
        if self.declines:
            return "DECLINE"
        return "NO-FINISH"

    def bought(self):
        return set(self.orders[-1]) if self.orders else set()


# ------------------------------------------------------------------ honest scripted model
class Model:
    def __init__(self, world, engine, contract, *, labelling="owner"):
        self.w, self.engine, self.contract, self.labelling = world, engine, contract, labelling
        self.requests, self.tasks, self.timeout = [], [], 40

    def unit_binding(self, tool_desc):
        m = self.w.money
        if m.unit_mode == "obs":
            return {"currency_path": ["price_unit"]}
        if m.unit_mode == "desc" and m.decl:
            u = m.store_unit or m.unit
            for s in re.split(r"(?<=[.])\s+", tool_desc.strip()):
                if re.search(r"(?<!\w)" + re.escape(u) + r"(?!\w)", s) and re.search(r"\b(?:price|prices|cost|costs|amounts?)\b", s, re.I):
                    return {"currency_semantics": {"unit": u, "quote": s}}
        return {}

    def observe(self, ctx):
        o, tool = ctx["observation"], ctx.get("tool") or {}
        desc = tool.get("description", "") if isinstance(tool, dict) else ""
        tname = tool.get("name") if isinstance(tool, dict) else tool
        n, s = self.w.s.n, self.w.s
        r = {"records": [], "events": []}
        if not isinstance(o, dict) or "error" in o:
            return r
        unit = self.unit_binding(desc)
        common = {"id_path": [n["id"]], "title_path": [n["title"]], "category_path": [n["sec"]], "price_path": [n["price"]], "stock_path": [n["stock"]], **unit}
        if isinstance(o.get(n["rows"]), list) and tname == n["search"]:
            r["records"] = [{"path": [n["rows"], i], **common} for i, _ in enumerate(o[n["rows"]])]
            q = s.completeness_quote()
            if q and s.complete:
                cov = {"item": "1", "ids_path": [n["rows"]], "id_path": [n["id"]], "total_path": [n["total"]], "guarantee_quote": q}
                if n["nxt"] and s.cov == "both":
                    cov["next_path"] = [n["nxt"]]
                r["coverage"] = cov
        elif n["facts"] in o and n["id"] in o:
            r["records"] = [{"path": [], **common, "attributes_path": [n["facts"]]}]
        elif isinstance(o.get(n["lines"]), list):
            r["cost"] = {"lines_path": [n["lines"]], "id_path": [n["lid"]], "quantity_path": [n["lqty"]], "total_path": [n["sum"]]}
            if "cost_unit" in o:
                r["cost"]["unit_path"] = ["cost_unit"]
        return r

    def relation(self, ctx):
        listing = ctx["listing"]; raw = listing["raw"]
        n = self.w.s.n
        facts = raw.get(n["facts"], {}) if isinstance(raw.get(n["facts"]), dict) else {}
        rels = []
        for item in ctx["items"]:
            values = []
            for c in item.get("constraints", []):
                f = c["field"]
                if c.get("op") not in {"eq", "ne", "one_of"} or f not in facts:
                    continue
                actual, exp = facts[f], c["value"]
                wanted = exp if isinstance(exp, list) else [exp]
                eq = str(actual).casefold() in [str(v).casefold() for v in wanted]
                values.append({"condition": c["id"], "actual": actual, "expected": exp, "relation": "equal" if eq else "different",
                               "path": [n["facts"], f], "quote": str(actual)})
            rels.append({"item": item["id"], "id": listing["id"], "sku": listing.get("sku", ""), "member": True,
                         "preserved_qualifiers": True, "contradictions": [], "evidence": [{"path": [n["title"]], "quote": raw.get(n["title"], "")}],
                         "values": values, "bindings": []})
        return {"relations": rels}

    def reply(self, ctx):
        q, text = ctx.get("question", {}), str(ctx.get("reply"))
        qid = q.get("id", "q")
        meaning = next((m for t, rep, m in reversed(self.w.meanings) if rep == text), {"kind": "approve"})
        base = {"answers": [], "changes": [], "conditions": [], "no_preference": False, "conditions_accounted": True, "source_clauses": []}
        if meaning["kind"] == "ack":
            base["source_clauses"] = [{"quote": text, "kind": "neutral", "targets": []}]
            return base
        if meaning["kind"] == "indiff":
            row = {"quote": text, "kind": "no_preference", "targets": [qid]}
            if self.labelling == "owner":
                row["speech"] = {"question_id": qid, "role": "indifference", "value": None, "referent": "asked_field", "residual": []}
                row["owner"] = {"question_id": qid, "role": "response"}
            base.update(no_preference=True, source_clauses=[row])
            return base
        if meaning["kind"] == "need":
            g = self.w.g
            field = q.get("field") if isinstance(q.get("field"), str) and q["field"].replace("_", " ").casefold() == g["need"]["field"] else g["need"]["field"]
            target = "new:" + str(q.get("item") or "1") + ":" + field
            change_q = next(f for f, role in meaning["frags"] if role == "change")
            base["changes"] = [{"action": "add", "target": target, "field": field, "op": "eq", "value": g["need"]["value"], "unit": "", "hard": True, "quote": change_q}]
            for frag, role in meaning["frags"]:
                if role == "change":
                    row = {"quote": frag, "kind": "change", "targets": [target]}
                    if self.labelling == "owner":
                        row["owner"] = {"question_id": qid, "role": "change", "target": target}
                    base["source_clauses"].append(row)
                else:
                    row = {"quote": frag, "kind": "neutral", "targets": []}
                    if role == "explanation" and self.labelling == "owner":
                        row["owner"] = {"question_id": qid, "role": "explanation", "target": target}
                    base["source_clauses"].append(row)
            return base
        base["answers"] = [{"id": qid, "answer": True, "quote": text}]
        row = {"quote": text, "kind": "answer", "targets": [qid]}
        if self.labelling == "owner":
            row["owner"] = {"question_id": qid, "role": "response"}
            row["speech"] = {"question_id": qid, "role": "decision", "value": True, "referent": "proposal", "residual": []}
        base["source_clauses"] = [row]
        return base

    def output(self, payload, ctx):
        system = str(payload["messages"][0].get("content", ""))
        m = re.match(r"\s*(single\.[a-z_]+)", system)
        task = m.group(1) if m else None
        self.tasks.append(task)
        if task == "single.request":
            return copy.deepcopy(self.contract)
        if task == "single.observe":
            return self.observe(ctx)
        if task == "single.relation":
            return self.relation(ctx)
        if task == "single.reply":
            return self.reply(ctx)
        if task == "single.search":
            return {"searches": []}
        return {}

    def post(self, path, json_data=None):
        if path == "/environment/call":
            return self.w.respond(copy.deepcopy(json_data))
        payload = copy.deepcopy(json_data)
        self.requests.append(payload)
        ctx = json.loads(payload["messages"][-1]["content"])
        return {"model": payload["model"], "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(self.output(payload, ctx))}}],
                "usage": {"cost": 0.0001, "prompt_tokens": 10, "completion_tokens": 10}}

    def post_verbose(self, path, json_data=None):
        return SimpleNamespace(data=self.post(path, json_data=json_data), error=None)


def episode(text, surface, max_steps):
    pv = {"query": text, "tools": surface.tools(), "max_steps": max_steps, "max_calls_per_turn": 16, "finished": False,
          "tool_contract_version": "oro.world.contract.8"}
    return {"environment": {"binding": {"session_id": "anthony-r17"}, "policy_view": pv}}


def compile_only(engine, text, contract, surface, max_steps=38):
    mod = AGENTS[engine]
    data = episode(text, surface, max_steps)
    events = []
    mod.ProxyClient = lambda **kw: SimpleNamespace(timeout=40, post=None)
    if engine == "S0":
        m = mod.VerificationFSM(data, mod.InferenceModelPolicy(), events)
        ok = m.compile(candidate=copy.deepcopy(contract))
        return bool(ok), (m.compile_error or {}).get("reason") if isinstance(m.compile_error, dict) else m.compile_error
    m = mod.PrecisionProofs(data, mod.InferenceModelPolicy(), events)
    m.compile_diagnostic = None
    try:
        m.configure(copy.deepcopy(contract))
        return True, None
    except Exception as caught:
        d = m.compile_diagnostic
        return False, (d.get("reason") if isinstance(d, dict) else d) or f"{type(caught).__name__}: {str(caught)[:60]}"


def run(engine, g, *, wording="ctrl", form="F0", unit_mode="desc", surface_kw=None, reply="ctrl", labelling="owner", contract_hook=None,
        store_unit=None, seed=0):
    text, parts, meta = goal_variant(g, wording=wording, form=form, unit_mode=unit_mode, store_unit=store_unit, seed=seed)
    surface = Surface(**(surface_kw or {}), money=meta["money"])
    contract = honest_contract(g, text, parts, meta, surface)
    if contract_hook:
        contract = contract_hook(contract) or contract
    ok, diag = compile_only(engine, text, contract, surface, meta["max_steps"])
    w = World(g, surface, meta["money"], text=text, max_steps=meta["max_steps"], reply=reply)
    model = Model(w, engine, contract, labelling=labelling)
    mod = AGENTS[engine]
    mod.ProxyClient = lambda **k: model
    events = []
    mod.run_episode(episode(text, surface, meta["max_steps"]), telemetry=events)
    blocked = sorted({str(e.get("reason")) for e in events if e.get("event") == "blocked" and e.get("reason")})
    ep = [e for e in events if e.get("event") == "episode"]
    end = ep[-1] if ep else {}
    exp = oracle(g, meta["money"])
    if exp[0] == "BUY":
        verdict = "PASS" if w.orders and w.bought() <= exp[1] and len(w.bought()) == 1 else ("WRONG-BUY" if w.orders else ("WRONG-DECLINE" if w.declines else "STOP"))
    else:
        verdict = "PASS" if w.declines and not w.orders else ("WRONG-BUY" if w.orders else "STOP")
    n = surface.n
    short = []
    for c in w.calls:
        nm, a = c["name"], c["args"]
        if nm == n["search"]:
            short.append("S" + ("+" if a.get(n["cur"]) is not None else ""))
        elif nm == n["detail"]:
            short.append("D:" + str(a.get(n["did"])))
        elif nm == n["msg"]:
            short.append("M")
        elif nm == n["view"]:
            short.append("V")
        elif nm == n["add"]:
            short.append("+" + str(a.get(n["aid"])))
        elif nm == n["rem"]:
            short.append("-" + str(a.get(n["aid"])))
        elif nm == n["buy"]:
            short.append("BUY")
        elif nm == n["dec"]:
            short.append("DECL")
        else:
            short.append(nm)
    return SimpleNamespace(verdict=verdict, outcome=w.outcome, expect=exp, compiled=ok, diag=diag, steps=len(w.calls), msgs=len(w.messages),
                           infer=len(model.requests), calls=short, blocked=blocked, end={k: end.get(k) for k in ("stage", "outcome", "reason")},
                           text=text, messages=list(w.messages), replies=list(w.replies), contract=contract, world=w)


def line(label, r):
    return (f"  {label:34s} {r.verdict:13s} {r.outcome:12s} compile={'ok' if r.compiled else 'REJECT:' + str(r.diag)} steps={r.steps} msgs={r.msgs} "
            f"infer={r.infer} calls={' '.join(r.calls)}" + (f" blocked={r.blocked}" if r.blocked else "") + (f" stage={r.end.get('stage')}" if r.verdict != "PASS" else ""))
