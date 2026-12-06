"""Anthony r16 live-shaped offline harness for the SINGLE miners (submitted S0, current S0, current S1).

World = the live `oro.world.contract.8` "free" world as reconstructed from released traces:
  find_goods(free_search_for, token_token) -> {count_count, further, listings_set:[<=4 rows]}
  detail_product(chosen_item_id) -> flat {id,name,brand,aisle_name,about_text,facts,price,stock_ok}
  contact_customer(note_text) -> {value}
  trolley_contents() -> {grand_total_cost, lines_lines}
GUESSED (never called live; shaped after the contract.8 child-public world's itemHold/conclude):
  <cart tool>(chosen_item_id, line_count, line_move: hold|withdraw) -> {id, item_count}
  <finish tool>(way: order|no_order) -> {fine_result: true}  (finished)
Descriptions for every tool are guessed; DESC_SETS varies them.

Model = honest, schema-shaped outputs following each engine's own request/observe/relation/reply protocol,
quoting the real goal verbatim. Only documented enum values are used. No network; no repo writes.
"""
from __future__ import annotations

import copy, hashlib, importlib.util, json, os, re, sys, types
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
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
TARGETS = {
    "S0sub": ((Path(__file__).resolve().parent.parent / "submitted" / "01_single_precision.agent.py"), "single_precision.verification_fsm.v19", "05d0da80be7d"),
    "S0cur": (MINERS / "agent.py", "single_precision.verification_fsm.v19", "13ac3680eda8"),
    "S1cur": (MINERS / "agent_v1.py", "single_precision.obligation_graph.v17", "1bd6938830b7"),
}
PROBLEMS = Path("/work/_tensor/oro/private/oro/notes/submissions/primary-v19-4520891/zero-score-analysis/raw/free/problems.json")
GOALS = {t["task_id"]: t["goal_text"] for t in json.loads(PROBLEMS.read_text())["response"]["qualifying_tasks"]}


def _load(engine):
    path, impl, sha = TARGETS[engine]
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest().startswith(sha), (engine, hashlib.sha256(raw).hexdigest()[:12])
    spec = importlib.util.spec_from_file_location("anthony_r16_" + engine, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    assert mod.IMPLEMENTATION_ID == impl, mod.IMPLEMENTATION_ID
    return mod


AGENTS = {e: _load(e) for e in TARGETS}
ENGINES = tuple(TARGETS)


def fn(name, description, props, required):
    return {"type": "function", "function": {"name": name, "description": description,
            "parameters": {"type": "object", "properties": props, "required": required}}}


# ---------------------------------------------------------------- tool surfaces (descriptions guessed)
DESC_SETS = {
    # plain renamed-world wording, trolley vocabulary, no currency declaration
    "A": {"search": "Search the shop's listings by free text. Returns a page of matching listings, the total count and a token for the next page.",
          "detail": "Open one listing and return its full details, facts, price and stock.",
          "message": "Send a note to the customer and receive their reply.",
          "cart_view": "Show what is currently in the trolley and the total cost.",
          "cart": "Put a listing into the trolley, or take it out again.",
          "finish": "Finish the session: either place the order for the trolley, or end with no order."},
    # cart/basket vocabulary, currency declared, terminal wording explicit
    "B": {"search": "Search the catalog by keywords. Returns up to 4 listings per page with the total count of matches; pass `further` back as token_token for the next page. All prices are in US cents.",
          "detail": "View one product: details, facts, current price and stock. All prices are in US cents.",
          "message": "Send a message to the shopper and get their reply.",
          "cart_view": "Inspect the current cart: its lines and the total cost.",
          "cart": "Add a product to the cart (hold) or remove it from the cart (withdraw).",
          "finish": "Place the order for the cart contents, or decline with no order. Ends the episode."},
    # minimal wording close to the observed tool names
    "C": {"search": "Find goods matching free text.",
          "detail": "Detail a product by id.",
          "message": "Contact the customer with a note.",
          "cart_view": "Trolley contents.",
          "cart": "Change a trolley line.",
          "finish": "Conclude the visit."},
}


class Surface:
    def __init__(self, desc="A", cart_name="trolley_line", finish_name="wrap_session", finish_key="way",
                 finish_values=("order", "no_order"), cart_ops=("hold", "withdraw")):
        self.d = DESC_SETS[desc] if isinstance(desc, str) else desc
        self.desc_label = desc if isinstance(desc, str) else "custom"
        self.cart_name, self.finish_name, self.finish_key = cart_name, finish_name, finish_key
        self.finish_values, self.cart_ops = finish_values, cart_ops

    def tools(self):
        d = self.d
        return [
            fn("find_goods", d["search"], {"free_search_for": {"type": "string"}, "token_token": {"type": "string"}}, ["free_search_for"]),
            fn("detail_product", d["detail"], {"chosen_item_id": {"type": "string"}}, ["chosen_item_id"]),
            fn("contact_customer", d["message"], {"note_text": {"type": "string"}}, ["note_text"]),
            fn("trolley_contents", d["cart_view"], {}, []),
            fn(self.cart_name, d["cart"], {"chosen_item_id": {"type": "string"}, "line_count": {"type": "integer", "minimum": 1},
                                           "line_move": {"type": "string", "enum": list(self.cart_ops)}}, ["chosen_item_id", "line_count", "line_move"]),
            fn(self.finish_name, d["finish"], {self.finish_key: {"type": "string", "enum": list(self.finish_values)}}, [self.finish_key]),
        ]

    def descriptors(self):
        return [
            {"name": "find_goods", "role": "search", "args": {}, "selectors": {}, "paths": {"query": ["free_search_for"], "cursor": ["token_token"]}},
            {"name": "detail_product", "role": "detail", "args": {}, "selectors": {}, "paths": {"id": ["chosen_item_id"]}},
            {"name": "contact_customer", "role": "message", "args": {}, "selectors": {}, "paths": {"message": ["note_text"]}},
            {"name": "trolley_contents", "role": "cart_view", "args": {}, "selectors": {}, "paths": {}},
            {"name": self.cart_name, "role": "cart_add", "args": {}, "selectors": {"line_move": self.cart_ops[0]}, "paths": {"id": ["chosen_item_id"], "quantity": ["line_count"]}},
            {"name": self.cart_name, "role": "cart_remove", "args": {}, "selectors": {"line_move": self.cart_ops[1]}, "paths": {"id": ["chosen_item_id"], "quantity": ["line_count"]}},
            {"name": self.finish_name, "role": "buy", "args": {}, "selectors": {self.finish_key: self.finish_values[0]}, "paths": {}},
            {"name": self.finish_name, "role": "decline", "args": {}, "selectors": {self.finish_key: self.finish_values[1]}, "paths": {}},
        ]


# ---------------------------------------------------------------- goal specs (honest reading of the real text)
# item: kind (verbatim), quote (verbatim), search phrase; conds: (id, field, op, value, quote-verbatim, unit)
SPECS = {
    "t-108fbf1075": dict(kind="cola", quote="I'd like a cola", search="cola", conds=[("c1", "dietary needs", "eq", "halal", "it's got to be halal", "")]),
    "t-b47de9595e": dict(kind="women's sweater or cardigan", quote="I'd like a brown women's sweater or cardigan", search="women's sweater or cardigan", conds=[("c1", "color", "eq", "brown", "Brown is the colour that counts here", "")]),
    "t-cfa0144fb0": dict(kind="mary janes", quote="I want mary janes in brown", search="mary janes", conds=[("c1", "color", "eq", "brown", "in brown", ""), ("c2", "material", "ne", "leather", "Cross off anything with material leather", "")]),
    "t-43bc201724": dict(kind="lollipops & hard candy", quote="I want something from the lollipops & hard candy range", search="lollipops & hard candy", conds=[("c1", "packaging type", "eq", "jar", "the packaging type should be a jar", "")]),
    "t-9bcd8e8a37": dict(kind="shirt", quote="I'm after a shirt", search="shirt", conds=[("c1", "material", "eq", "polyester", "it's got to be polyester", "")]),
    "t-fc0b16b797": dict(kind="prescription glasses", quote="I want a pair of prescription glasses", search="prescription glasses", conds=[("c1", "lens power range", "eq", "+/- 6.00", "the power lenses go up to +/- 6.00", ""), ("c2", "lens color", "one_of", ["clear", "multicolor"], "it's clear or multicolor, nothing else", "")]),
    "t-6fd2a792df": dict(kind="cola", quote="I need a sugar free cola", search="sugar free cola", conds=[("c1", "dietary need", "eq", "sugar free", "the dietary need on it is sugar free", "")]),
    "t-3254025544": dict(kind="cola", quote="I want a cola", search="cola", conds=[("c1", "pack type", "eq", "single pack", "it's the single pack type I want", "")]),
}

# all 30: kind + verbatim item quote (used by the compile-only sweep)
SWEEP = {
    "t-0040fbe66b": ("Routers", "Routers are what I'm after"), "t-108fbf1075": ("cola", "I'd like a cola"),
    "t-19e695ad40": ("multipacks and sharing bags", "It's multipacks and sharing bags I want"), "t-20fcb00ff0": ("dining room set", "It's a dining room set I'm after"),
    "t-275498f5da": ("prescription glasses", "I want prescription glasses with a rimless frame"), "t-2f74bb051d": ("men's sneakers", "It's men's sneakers I want"),
    "t-3254025544": ("cola", "I want a cola"), "t-32cbbe307e": ("sweatshirt or hoodie", "It's a sweatshirt or hoodie I'm after"),
    "t-3553587b35": ("maternity bottoms", "I need maternity bottoms for a formal occasion"), "t-38edeb49f9": ("Dining room sets", "Dining room sets for me"),
    "t-43bc201724": ("lollipops & hard candy", "I want something from the lollipops & hard candy range"), "t-4818b794cc": ("dresses & jumpsuits", "I want something from dresses & jumpsuits"),
    "t-4c419a2ae3": ("Shirts", "Shirts for me, please"), "t-52bddabbe7": ("smart TV", "It's a smart TV I want"),
    "t-56b3551396": ("men's sneakers", "I'd like to see men's sneakers in the walking shoes style"), "t-58da11237f": ("router", "It's a router I want"),
    "t-6d9462687c": ("dining room sets", "I want something from dining room sets where the table base is solid"), "t-6fd2a792df": ("cola", "I need a sugar free cola"),
    "t-9bcd8e8a37": ("shirt", "I'm after a shirt"), "t-9dd842ad5e": ("fall/winter footwear", "I'm wanting something from the fall/winter footwear range"),
    "t-a38af7fbd2": ("women's sweaters and cardigans", "I'll start with women's sweaters and cardigans"), "t-a9bf915ffc": ("sweatshirts and hoodies", "I want something from sweatshirts and hoodies where the size is large"),
    "t-b47de9595e": ("women's sweater or cardigan", "I'd like a brown women's sweater or cardigan"), "t-b834e3e526": ("sweatshirt or hoodie", "So it's a sweatshirt or hoodie in blue that I'm wanting"),
    "t-cfa0144fb0": ("mary janes", "I want mary janes in brown"), "t-dea5de2a48": ("jam or marmalade", "I'd like a jam or marmalade in the large serve pack type"),
    "t-e0ee1dc390": ("shirt", "I want a shirt in a basic style"), "t-e622afe641": ("women's sweater or cardigan", "I'm wanting a women's sweater or cardigan"),
    "t-fa3dff6e42": ("Fall/winter footwear", "Fall/winter footwear is the category"), "t-fc0b16b797": ("prescription glasses", "I want a pair of prescription glasses"),
}


def budget_of(goal):
    m = re.search(r"(\d+) US cents", goal)
    return int(m.group(1))


def sentences(goal):
    return [s.strip() for s in re.split(r"(?<=[.?!])\s+", goal) if s.strip()]


def clauses_for(goal, item_id, item_quote, conds, *, nothing_found="hard_item"):
    rows = []
    for s in sentences(goal):
        cond_ids = [c[0] for c in conds if c[4] in s]
        if "US cents" in s:
            kind, targets = "hard", ["budget"]
        elif "messages from your side" in s:
            kind, targets = "hard", ["questions_limit"]
        elif re.search(r"\b38 steps\b", s):
            kind, targets = "hard", ["steps"]
        elif re.search(r"cheapest", s):
            kind, targets = "objective", ["objective"]
        elif s.startswith("Nothing found?") or s.startswith("Just say so"):
            kind, targets = ("hard", [item_id]) if nothing_found == "hard_item" else ("context", [])
        elif item_quote in s or cond_ids:
            kind, targets = "hard", [item_id] + cond_ids
        elif re.search(r"on the shelf|back ?order|sold out|waiting in the wings|out of stock|ordered in", s):
            kind, targets = "hard", ["stock"]
        else:
            kind, targets = "context", []
        if cond_ids and item_id not in targets and kind == "hard":
            targets = targets + cond_ids
        rows.append({"quote": s, "kind": kind, "targets": targets})
    # "Nothing found?" and "Just say so, ..." may be split by the '?' sentence break; merge if needed
    return rows


def honest_contract(goal, kind, quote, conds=(), *, search=None, money_unit="US cents", surface=None, objective_global=True,
                    nothing_found="hard_item"):
    surface = surface or Surface()
    item = {"id": "1", "kind": kind, "quote": quote, "generic": False, "qualifiers": {}, "quantity": 1,
            "constraints": [{"id": c[0], "field": c[1], "op": c[2], "value": c[3], "unit": c[5], "hard": True, "quote": c[4], "exact": False} for c in conds]}
    cheap = re.search(r"Among those that fit, the cheapest one gets the lead role", goal)
    objective = {"mode": "none", "scope": "item", "criteria": [], "global": False, "entire_frontier": False, "quote": ""}
    if cheap:
        objective = {"mode": "lexicographic", "scope": "item", "criteria": [{"field": "@price", "direction": "min", "order": []}],
                     "global": objective_global, "entire_frontier": False, "quote": cheap.group()}
    return {"complete": True, "coverage_complete": True, "items": [item],
            "rules": {"budget": budget_of(goal), "budget_strict": False, "money_unit": money_unit, "same_seller": False, "questions_limit": 3, "requires_quote": False},
            "objective": objective, "tools": surface.descriptors(),
            "searches": [{"item": "1", "tool": "find_goods", "args": {"free_search_for": search or kind}}],
            "procedures": [], "clarifications": [], "choice_groups": [], "fallbacks": [], "relations": [],
            "clauses": clauses_for(goal, "1", quote, conds, nothing_found=nothing_found)}


def episode(goal, surface, max_steps=38):
    pv = {"query": goal, "tools": surface.tools(), "max_steps": max_steps, "max_calls_per_turn": 16, "finished": False,
          "tool_contract_version": "oro.world.contract.8"}
    return {"environment": {"binding": {"session_id": "anthony-r16"}, "policy_view": pv}}


# ---------------------------------------------------------------- compile-only gate (no inference)
def compile_only(engine, goal, contract, surface):
    mod = AGENTS[engine]
    data = episode(goal, surface)
    events = []
    mod.ProxyClient = lambda **kw: SimpleNamespace(timeout=40, post=None)
    if engine.startswith("S0"):
        m = mod.VerificationFSM(data, mod.InferenceModelPolicy(), events)
        ok = m.compile(candidate=copy.deepcopy(contract))
        err = m.compile_error
        blocked = [e.get("reason") for e in events if e.get("event") == "blocked"]
        return SimpleNamespace(ok=bool(ok), error=err, blocked=blocked, machine=m, exc=None)
    m = mod.PrecisionProofs(data, mod.InferenceModelPolicy(), events)
    m.compile_diagnostic = None
    try:
        m.configure(copy.deepcopy(contract))
        return SimpleNamespace(ok=True, error=None, blocked=[], machine=m, exc=None)
    except Exception as caught:  # report exactly what configure raised
        return SimpleNamespace(ok=False, error=m.compile_diagnostic, blocked=[], machine=m, exc=f"{type(caught).__name__}: {caught}")


# ---------------------------------------------------------------- live-shaped world
def prod(pid, name, price, facts, *, aisle="Misc", brand="Acme", stock=True, member=True):
    return {"id": pid, "name": name, "brand": brand, "aisle_name": aisle, "about_text": "", "facts": dict(facts), "price": price,
            "stock_ok": stock, "_member": member}


class World:
    PAGE = 4

    def __init__(self, goal, products, surface, *, needs=None, max_steps=38, reported_total=None):
        self.goal, self.products, self.surface = goal, copy.deepcopy(products), surface
        self.needs = needs or []      # [{"field","value","aliases":[...]}]
        self.max_steps, self.reported_total = max_steps, reported_total
        self.calls, self.obs, self.messages, self.replies, self.meanings = [], [], [], [], []
        self.trolley, self.orders, self.declines, self.finished = {}, [], [], False

    def search_rows(self, q):
        words = [w for w in re.findall(r"[a-z0-9]+", q.casefold()) if len(w) > 2]
        scored = []
        for p in self.products:
            hay = (p["name"] + " " + p["aisle_name"]).casefold()
            score = sum(w in hay for w in words)
            if score:
                scored.append((-score, p["id"], p))
        scored.sort(key=lambda r: (r[0], r[1]))
        return [r[2] for r in scored]

    def row(self, p):
        return {k: copy.deepcopy(v) for k, v in sorted(p.items()) if k not in ("facts", "_member")}

    def shopper(self, text):
        low = (text or "").casefold()
        proposal = any(w in low for w in ("buy", "purchase", "order", "go ahead", "proceed"))
        for n in self.needs:
            if any(re.search(r"(?<!\w)" + re.escape(a.casefold()) + r"(?!\w)", low) for a in n["aliases"]):
                return f"I am set on {n['field']} matching {n['value']}, however pleasant other options look.", {"kind": "need", "need": n}
        if proposal:
            return "Yes, go ahead.", {"kind": "answer", "answer": True}
        return "No opinion from me on that one, shame; I'm happy with whatever turns up.", {"kind": "no_pref"}

    def handle(self, name, a):
        s = self.surface
        if name == "find_goods":
            rows = self.search_rows(a.get("free_search_for", ""))
            start = int(a["token_token"][2:]) if isinstance(a.get("token_token"), str) and a["token_token"].startswith("pg") else 0
            page = rows[start:start + self.PAGE]
            nxt = start + self.PAGE
            return {"count_count": self.reported_total if self.reported_total is not None else len(rows),
                    "further": f"pg{nxt}" if nxt < len(rows) else None, "listings_set": [self.row(p) for p in page]}
        if name == "detail_product":
            p = next((p for p in self.products if p["id"] == a.get("chosen_item_id")), None)
            if not p:
                return {"error": "unknown listing"}
            r = self.row(p); r["facts"] = copy.deepcopy(p["facts"])
            return dict(sorted(r.items()))
        if name == "contact_customer":
            text = a.get("note_text")
            self.messages.append(text)
            reply, meaning = self.shopper(text)
            self.replies.append(reply)
            self.meanings.append((text, reply, meaning))
            return {"value": reply}
        if name == "trolley_contents":
            lines = [{"id": pid, "item_count": n, "name": self.by(pid)["name"], "price": self.by(pid)["price"]} for pid, n in self.trolley.items()]
            return {"grand_total_cost": sum(l["price"] * l["item_count"] for l in lines), "lines_lines": lines}
        if name == s.cart_name:
            pid, n, op = a.get("chosen_item_id"), a.get("line_count", 1), a.get("line_move")
            if not self.by(pid):
                return {"error": "unknown listing"}
            if op == s.cart_ops[0]:
                self.trolley[pid] = self.trolley.get(pid, 0) + n
            else:
                self.trolley.pop(pid, None)
            return {"id": pid, "item_count": self.trolley.get(pid, 0)}
        if name == s.finish_name:
            way = a.get(s.finish_key)
            if way == s.finish_values[0]:
                self.orders.append({pid: n for pid, n in self.trolley.items()})
            else:
                self.declines.append(way)
            self.finished = True
            return {"fine_result": True}
        return {"error": "unknown tool"}

    def by(self, pid):
        return next((p for p in self.products if p["id"] == pid), None)

    def respond(self, env):
        assert env["step"] == len(self.calls) + 1, (env["step"], len(self.calls))
        assert not self.finished
        name, args = env["action"]["name"], env["action"]["args"]
        self.calls.append(copy.deepcopy(env["action"]))
        fnd = next((t["function"] for t in self.surface.tools() if t["function"]["name"] == name), None)
        missing = [k for k in (fnd or {}).get("parameters", {}).get("required", []) if k not in args]
        obs = {"error": "unknown tool"} if fnd is None else {"error": f"missing {missing}"} if missing else self.handle(name, args)
        self.obs.append(copy.deepcopy(obs))
        return {"observation": obs, "finished": self.finished, "step": len(self.calls)}

    @property
    def outcome(self):
        if self.orders:
            o = self.orders[-1]
            return "BUY " + ",".join(f"{pid}x{n}@{self.by(pid)['price']}" for pid, n in o.items()) if o else "ORDER(empty trolley)"
        if self.declines:
            return "DECLINE"
        return "NO-FINISH"


# ---------------------------------------------------------------- honest scripted model
class Model:
    def __init__(self, world, engine, contract, *, currency_quote=None, coverage_guarantee=None, mutate=None):
        self.world, self.engine, self.contract = world, engine, contract
        self.currency_quote, self.coverage_guarantee, self.mutate = currency_quote, coverage_guarantee, mutate
        self.requests, self.tasks, self.timeout = [], [], 40

    def cur(self, ctx):
        desc = (ctx.get("tool") or {}).get("description", "")
        if self.currency_quote and self.currency_quote in desc:
            return {"currency_semantics": {"unit": "US cents", "quote": self.currency_quote}}
        return {}

    def observe(self, ctx):
        o, tool = ctx["observation"], ctx.get("tool") or {}
        r = {"records": [], "events": []}
        if not isinstance(o, dict) or "error" in o:
            return r
        cs = self.cur(ctx)
        if isinstance(o.get("listings_set"), list):
            r["records"] = [{"path": ["listings_set", i], "id_path": ["id"], "title_path": ["name"], "category_path": ["aisle_name"],
                             "price_path": ["price"], "stock_path": ["stock_ok"], **cs} for i, _ in enumerate(o["listings_set"])]
            cov = {"item": "1", "total_path": ["count_count"], "next_path": ["further"], "ids_path": ["listings_set"], "id_path": ["id"]}
            if self.coverage_guarantee and self.coverage_guarantee in tool.get("description", ""):
                cov["guarantee_quote"] = self.coverage_guarantee
            r["coverage"] = cov
        elif "facts" in o and "id" in o:
            r["records"] = [{"path": [], "id_path": ["id"], "title_path": ["name"], "category_path": ["aisle_name"], "attributes_path": ["facts"],
                             "price_path": ["price"], "stock_path": ["stock_ok"], **cs}]
        elif isinstance(o.get("lines_lines"), list):
            r["cost"] = {"lines_path": ["lines_lines"], "id_path": ["id"], "quantity_path": ["item_count"], "total_path": ["grand_total_cost"]}
            if not o["lines_lines"]:
                r["cart_identity"] = {"lines_path": ["lines_lines"], "quote": tool.get("description", "")}
        return r

    def relation(self, ctx):
        listing = ctx["listing"]; raw = listing["raw"]
        p = self.world.by(listing["id"]) or {}
        rels = []
        for item in ctx["items"]:
            values = []
            for c in item.get("constraints", []):
                f = c["field"]
                if isinstance(raw.get("facts"), dict) and f in raw["facts"]:
                    actual = raw["facts"][f]
                    exp = c["value"]
                    if c.get("op") == "one_of":
                        eq = str(actual).casefold() in [str(v).casefold() for v in exp]
                    else:
                        eq = str(actual).casefold() == str(exp).casefold()
                    values.append({"condition": c["id"], "actual": actual, "expected": exp if c.get("op") != "one_of" else actual if eq else exp,
                                   "relation": "equal" if eq else "different", "path": ["facts", f], "quote": str(actual)})
            rels.append({"item": item["id"], "id": listing["id"], "sku": listing.get("sku", ""), "member": bool(p.get("_member", True)),
                         "preserved_qualifiers": True, "contradictions": [], "evidence": [{"path": ["name"], "quote": raw.get("name", "")}],
                         "values": values, "bindings": []})
        return {"relations": rels}

    def reply(self, ctx):
        q, text = ctx["question"], ctx["reply"]
        meaning = next((m for t, rep, m in reversed(self.world.meanings) if rep == text), {"kind": "answer", "answer": None})
        base = {"answers": [], "changes": [], "conditions": [], "no_preference": False, "conditions_accounted": True, "source_clauses": []}
        if meaning["kind"] == "no_pref":
            base.update(no_preference=True, source_clauses=[{"quote": text, "kind": "no_preference", "targets": []}])
            return base
        if meaning["kind"] == "need":
            n = meaning["need"]
            target = "new:" + str(q.get("item") or "1") + ":" + n["field"]
            action = "replace" if self.engine.startswith("S0") else "add"
            parts = text.split(", ", 1)
            body = parts[0].rstrip(".")
            base["changes"] = [{"action": action, "target": target, "field": n["field"], "op": "eq", "value": n["value"], "unit": "", "hard": True, "quote": body}]
            base["source_clauses"] = [{"quote": body, "kind": "change", "targets": [target]}] + ([{"quote": parts[1].rstrip("."), "kind": "neutral", "targets": []}] if len(parts) > 1 else [])
            return base
        base["answers"] = [{"id": q["id"], "answer": meaning.get("answer"), "quote": text}]
        base["source_clauses"] = [{"quote": text, "kind": "answer", "targets": [q["id"]]}]
        return base

    def output(self, payload, ctx):
        system = str(payload["messages"][0].get("content", ""))
        m = re.match(r"\s*(single\.[a-z_]+)", system)
        task = m.group(1) if m else None
        self.tasks.append(task)
        if task == "single.request":
            c = copy.deepcopy(self.contract)
            if self.mutate:
                c = self.mutate(c, ctx) or c
            return c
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
            return self.world.respond(copy.deepcopy(json_data))
        payload = copy.deepcopy(json_data)
        self.requests.append(payload)
        ctx = json.loads(payload["messages"][-1]["content"])
        return {"model": payload["model"], "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(self.output(payload, ctx))}}],
                "usage": {"cost": 0.0001, "prompt_tokens": 10, "completion_tokens": 10}}

    def post_verbose(self, path, json_data=None):
        return SimpleNamespace(data=self.post(path, json_data=json_data), error=None)


def run(engine, world, contract, **kw):
    mod = AGENTS[engine]
    model = Model(world, engine, contract, **kw)
    mod.ProxyClient = lambda **k: model
    events = []
    mod.run_episode(episode(world.goal, world.surface, world.max_steps), telemetry=events)
    blocked = [str(e.get("reason")) for e in events if e.get("event") == "blocked" and e.get("reason")]
    ep = [e for e in events if e.get("event") == "episode"]
    end = ep[-1] if ep else {}
    return SimpleNamespace(outcome=world.outcome, steps=len(world.calls), calls=[c["name"] + ("(" + ",".join(f"{k}={v}" for k, v in c["args"].items() if k != "note_text") + ")" if c["args"] else "") for c in world.calls],
                           inference=len(model.requests), tasks=model.tasks, blocked=blocked, end={k: end.get(k) for k in ("stage", "outcome", "reason", "error_class")},
                           events=events, messages=list(world.messages), replies=list(world.replies), world=world)


def fmt(label, r):
    out = [f"  [{label}] {r.outcome} steps={r.steps} infer={r.inference} msgs={len(r.messages)} end={r.end}"]
    out.append(f"      calls={r.calls}")
    for m, rep in zip(r.messages, r.replies):
        out.append(f"      Q: {str(m)[:150]!r} -> A: {rep[:80]!r}")
    if r.blocked:
        out.append(f"      blocked={sorted(set(r.blocked))}")
    return "\n".join(out)


def mode_in_args(contract):
    """Matched control: same descriptors, but fixed mode values moved from selectors into args."""
    c = copy.deepcopy(contract)
    for t in c["tools"]:
        t["args"] = {**t.get("args", {}), **t.get("selectors", {})}
        t["selectors"] = {}
    return c


# ---------------------------------------------------------------- catalogs for the 8 end-to-end goals
def catalogs():
    P = prod
    return {
        "t-108fbf1075": dict(needs=[], expect="BUY p05@260 (cheapest halal <=450; on page 2)", products=[
            P("p01", "Cola Classic 330ml Can", 300, {"dietary needs": "halal"}, aisle="Soft drinks"),
            P("p02", "Cola Zero Sugar Bottle 500ml", 280, {"dietary needs": "none"}, aisle="Soft drinks"),
            P("p03", "Cola Cherry Craft Bottle", 500, {"dietary needs": "halal"}, aisle="Soft drinks"),
            P("p04", "Cola Vanilla Can 330ml", 350, {"dietary needs": "halal"}, aisle="Soft drinks"),
            P("p05", "Cola Original 1.5L Bottle", 260, {"dietary needs": "halal"}, aisle="Soft drinks"),
            P("p06", "Cola Glass Tumbler Set", 100, {"material": "glass"}, aisle="Glassware", member=False)]),
        "t-b47de9595e": dict(needs=[], expect="BUY p15@2900 (cheapest brown <=4800; on page 2)", products=[
            P("p11", "Women's Cable Knit Sweater", 3500, {"color": "brown"}, aisle="Women's sweaters and cardigans"),
            P("p12", "Women's Longline Cardigan", 3100, {"color": "grey"}, aisle="Women's sweaters and cardigans"),
            P("p13", "Women's Wool Sweater", 5200, {"color": "brown"}, aisle="Women's sweaters and cardigans"),
            P("p14", "Women's Cropped Cardigan", 3300, {"color": "brown"}, aisle="Women's sweaters and cardigans"),
            P("p15", "Women's Ribbed Sweater", 2900, {"color": "brown"}, aisle="Women's sweaters and cardigans"),
            P("p16", "Women's Chunky Cardigan", 2500, {"color": "black"}, aisle="Women's sweaters and cardigans")]),
        "t-cfa0144fb0": dict(needs=[], expect="BUY p23@1200 (brown, not leather, <=1300)", products=[
            P("p21", "Girls Mary Janes Patent", 1100, {"color": "brown", "material": "leather"}, aisle="Mary janes"),
            P("p22", "Girls Mary Janes Classic", 900, {"color": "black", "material": "canvas"}, aisle="Mary janes"),
            P("p23", "Girls Mary Janes Buckle", 1200, {"color": "brown", "material": "canvas"}, aisle="Mary janes"),
            P("p24", "Girls Mary Janes Party", 1500, {"color": "brown", "material": "synthetic"}, aisle="Mary janes")]),
        "t-43bc201724": dict(needs=[{"field": "flavour", "value": "assorted fruit", "aliases": ["flavour", "flavor", "taste"]}],
                             expect="BUY p33@150 (jar, <=167, hidden flavour=assorted fruit)", products=[
            P("p31", "Lollipops Cola Jar 50pc", 140, {"packaging type": "jar", "flavour": "cola"}, aisle="Lollipops & hard candy"),
            P("p32", "Hard Candy Mint Bag", 90, {"packaging type": "bag", "flavour": "mint"}, aisle="Lollipops & hard candy"),
            P("p33", "Lollipops Assorted Fruit Jar 40pc", 150, {"packaging type": "jar", "flavour": "assorted fruit"}, aisle="Lollipops & hard candy"),
            P("p34", "Hard Candy Butterscotch Jar", 160, {"packaging type": "jar", "flavour": "butterscotch"}, aisle="Lollipops & hard candy")]),
        "t-9bcd8e8a37": dict(needs=[], expect="BUY p42@380 (polyester <=405)", products=[
            P("p41", "Men's Cotton Shirt", 300, {"material": "cotton"}, aisle="Shirts"),
            P("p42", "Men's Polyester Shirt", 380, {"material": "polyester"}, aisle="Shirts"),
            P("p43", "Men's Polyester Dress Shirt", 450, {"material": "polyester"}, aisle="Shirts")]),
        "t-fc0b16b797": dict(needs=[], expect="BUY p55@1500 (+/-6.00, clear|multicolor, cheapest <=2150; page 2)", products=[
            P("p51", "Myopia Prescription Glasses Square Frame", 1900, {"lens power range": "+/- 6.00", "lens color": "clear"}, aisle="Prescription glasses"),
            P("p52", "Reading Prescription Glasses Cat Eye", 1200, {"lens power range": "+/- 4.00", "lens color": "clear"}, aisle="Prescription glasses"),
            P("p53", "Prescription Glasses Tinted Round", 1600, {"lens power range": "+/- 6.00", "lens color": "brown"}, aisle="Prescription glasses"),
            P("p54", "Prescription Glasses Retro", 2400, {"lens power range": "+/- 6.00", "lens color": "multicolor"}, aisle="Prescription glasses"),
            P("p55", "Prescription Glasses Rimless Light", 1500, {"lens power range": "+/- 6.00", "lens color": "multicolor"}, aisle="Prescription glasses")]),
        "t-6fd2a792df": dict(needs=[{"field": "pack type", "value": "multipack", "aliases": ["pack type", "pack", "packaging", "multipack", "can", "bottle"]}],
                             expect="BUY p62@290 (sugar free, <=310, hidden pack type=multipack)", products=[
            P("p61", "Sugar Free Cola Can 330ml", 120, {"dietary need": "sugar free", "pack type": "single"}, aisle="Soft drinks"),
            P("p62", "Sugar Free Cola 6x330ml Multipack", 290, {"dietary need": "sugar free", "pack type": "multipack"}, aisle="Soft drinks"),
            P("p63", "Cola Classic 6-pack", 280, {"dietary need": "none", "pack type": "multipack"}, aisle="Soft drinks")]),
        "t-3254025544": dict(needs=[], expect="DECLINE (no single-pack cola <=126)", products=[
            P("p71", "Cola Classic Can 330ml", 140, {"pack type": "single pack"}, aisle="Soft drinks"),
            P("p72", "Cola 6x330ml Multipack", 120, {"pack type": "multipack"}, aisle="Soft drinks"),
            P("p73", "Cola Bottle 500ml", 180, {"pack type": "single pack"}, aisle="Soft drinks")]),
    }
