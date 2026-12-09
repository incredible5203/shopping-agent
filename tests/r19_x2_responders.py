"""X2 honest scripted responders (labelled SCRIPTED) for the R16 and R17 live worlds, and X2's registration in the
R19 mixed-world set.

X2 (``implementations/mixed_adaptive/x2.py``, hot5) sends five request purposes, each with a JSON user payload
carrying ``purpose``, ``target`` and ``view`` (plus ``repair`` for a cited repair). These responders answer them as
an honest model would, from the request text, the tool schemas and the observation in the view, plus the world's
own ground truth where a real model would read it (listing kinds, the shopper's held-back need):

* ``roles``  - the world's own tool roles;
* ``brief``  - every binding goal sentence of the goal spec in X2's BRIEF schema (verbatim words);
* ``shape``  - the world's surface keys for the observation shown;
* ``judge``  - membership from the listing's real aisle, bindings to the real fact field;
* ``reply``  - the shopper's reply read truthfully (approvals, identity answers, disclosed needs).

These are test models, not claims about any real model's output. Offline completion with them is not a
real-output score. Every request is logged on the world (``world.x2_scripted``); a request carrying ``repair``
means the engine refused an honest answer and is reported by ``repairs_served``.

Importing this module registers ``X2`` in ``r19_mixed_worlds.ENGINE_SLOTS`` (no frozen file is edited).
"""
from __future__ import annotations

import json
import re

import r16_live_worlds as L
import r17_live_worlds as H
import r19_mixed_worlds as M

X2_SOURCE = "implementations/mixed_adaptive/x2.py"
UNIT_KEYS = ("price_unit", "cost_unit", "currency", "money_unit", "denomination", "unit_of_price")
OPS = {"eq": "same", "ne": "not", "one_of": "among", "ge": "at_least"}


def surface(world):
    return world.s if isinstance(world, H.LiveWorld17) else H.RELEASED_SURFACE


def roles_of(world):
    """{tool name: X2 role} from the world's own role table."""
    if isinstance(world, H.LiveWorld17):
        table = {"search": "search", "detail": "inspect", "message": "message", "cart_view": "basket_view",
                 "add": "basket_add", "remove": "basket_remove", "checkout": "buy", "decline": "decline",
                 "buy": "buy", "quote": "price_check", "browse": "other"}
        return {name: table.get(role, "other") for name, role in world.canonical.items()}
    table = {"cart_add": "basket_add", "cart_remove": "basket_remove", "checkout": "buy", "decline": "decline",
             "buy": "buy"}
    out = {"find_goods": "search", "detail_product": "inspect", "contact_customer": "message",
           "trolley_contents": "basket_view"}
    out.update({name: table[role] for name, role in L.TERMINAL_ROLES.items()})
    return out


# ---------------------------------------------------------------------------- BRIEF

def _sentence_with(text, needle):
    for match in re.finditer(r"[^.?!]+[.?!]?", text):
        if needle in match.group(0):
            return match.group(0).strip()
    return None


def _about(world, row):
    """The shopper's own words for the property: the field's name when the goal uses it, else a word of it in
    the quote, else the value itself."""
    goal = world.query
    spaced = row["field"].replace("_", " ")
    if re.search(r"\b" + re.escape(spaced) + r"s?\b", goal, re.I):
        return re.search(r"\b" + re.escape(spaced) + r"s?\b", goal, re.I).group(0)
    for word in spaced.split():
        found = re.search(r"\b" + re.escape(word) + r"\w*", row["quote"], re.I)
        if found and len(word) > 2:
            return found.group(0)
    if re.search(r"\bcolou?r\b", goal, re.I) and row["field"] == "color":
        return re.search(r"\bcolou?r\b", goal, re.I).group(0)
    return row["value"] if isinstance(row["value"], str) else str(row["value"])


def honest_brief(world):
    spec, goal = world.spec, world.query
    musts = []
    for row in spec.constraints:
        test = OPS[row["op"]]
        value, unit = row["value"], row["unit"] or None
        if row["op"] == "ge":
            value = str(value)
        if isinstance(value, str):
            found = re.search(re.escape(value), row["quote"], re.I)
            value = found.group(0) if found else value
        musts.append({"ref": row["id"], "item": "i1", "about": _about(world, row), "test": test, "value": value,
                      "unit": unit, "words": row["quote"], "firm": True})
    sentence = None
    for literal in ("US cents", "cents", "dollars", "$"):
        sentence = _sentence_with(goal, literal)
        if sentence:
            break
    spend = None
    if sentence:
        match = re.search(r"(\$?[\d,]+(?:\.\d+)?)\s*(US cents|cents|dollars)?", sentence)
        cut = sentence[:match.end()] if match else sentence
        unit = (match.group(2) if match and match.group(2) else ("$" if "$" in sentence else None))
        amount = match.group(1).lstrip("$").replace(",", "") if match else None
        spend = {"amount": amount, "unit": unit, "words": cut}
    aim = {"kind": "any", "by": [], "words": None}
    if spec.cheapest:
        aim = {"kind": "lowest_total", "by": [], "words": L.COMMON_RULES["cheapest_quote"]}
    duties = []
    if getattr(world, "before_search_duty", False):
        clause = next((text for text in H.DUTY_CLAUSES.values() if text.strip() in goal), None)
        if clause:
            words = clause.strip().rstrip(".")
            say = words.split("ask me", 1)[1].strip() if "ask me" in words else None
            duties.append({"ref": "d1", "kind": "authorise", "say": say, "words": words})
    return {"items": [{"ref": "i1", "named_as": spec.kind_quote, "count": 1, "count_words": None, "optional": False,
                       "group": None}],
            "musts": musts, "spend": spend, "aim": aim, "ties": [], "deal": None, "backups": [], "duties": duties,
            "unclear": []}


# ---------------------------------------------------------------------------- SHAPE

def _unit_route(record):
    if not isinstance(record, dict):
        return None
    for key in UNIT_KEYS:
        if isinstance(record.get(key), str):
            return [key]
    if isinstance(record.get("pricing_contract"), dict):
        return ["pricing_contract", "unit"]
    return None


def honest_shape(world, view):
    s, role, observation = surface(world), view["role"], view["observation"]
    fields = {}
    rows = None
    if not isinstance(observation, dict):
        return {"rows": None, "fields": {}}
    if role == "search":
        rows = [s.rows_key] if s.rows_key in observation else None
        sample = (observation.get(s.rows_key) or [{}])[0] if rows else {}
        sample = sample if isinstance(sample, dict) else {}
        fields.update({"id": [s.id_key], "title": [s.name_key], "category": [s.category_key],
                       "price": [s.price_key], "stock": [s.stock_key], "unit": _unit_route(sample)})
        for slot, key in (("next", s.next_key), ("declared_total", s.total_key), ("page", s.page_key),
                          ("pages", s.pages_key)):
            if key in observation:
                fields[slot] = [key]
    elif role == "inspect":
        fields.update({"id": [s.id_key], "title": [s.name_key], "category": [s.category_key],
                       "price": [s.price_key], "stock": [s.stock_key], "facts": [s.facts_key],
                       "unit": _unit_route(observation)})
    elif role in ("basket_add", "basket_remove", "basket_view", "buy", "price_check"):
        total = s.due_key if role == "price_check" else s.total_cost_key
        fields.update({"lines": [s.lines_key], "line_id": [s.id_key], "line_count": [s.line_qty_key],
                       "total": [total], "unit": _unit_route(observation)})
    elif role == "message":
        fields["reply"] = [s.reply_key]
    return {"rows": rows, "fields": {key: value for key, value in fields.items() if value is not None}}


# ---------------------------------------------------------------------------- JUDGE

def _facts(record, world):
    s = surface(world)
    facts = record.get(s.facts_key) if isinstance(record, dict) else None
    return facts if isinstance(facts, dict) else {}


def honest_judge(world, view):
    s = surface(world)
    constraints = {row["id"]: row for row in world.spec.constraints}
    hidden = world.spec.hidden
    out = []
    for listing in view["listings"]:
        key, record = listing["key"], listing["record"]
        product = world.product(key)
        if product is None:
            continue
        member = product.aisle_name == world.spec.aisle
        category = str(record.get(s.category_key) or "")
        title = str(record.get(s.name_key) or "")
        named = [str(item["named_as"]) for item in view["items"]]
        heads = [re.sub(r"\b(a|an|the|some)\b", " ", name, flags=re.I).strip() for name in named]
        words = category
        if not any(_contains(category, head) for head in heads):
            words = title if any(_contains(title, head) for head in heads) else category
        checks = []
        facts = _facts(record, world)
        for must in view["musts"]:
            row = constraints.get(must["ref"])
            field = row["field"] if row else (hidden["field"] if hidden else None)
            if row is None and not str(must["ref"]).startswith("r"):
                continue
            target = row["field"] if row else (hidden["field"] if hidden else None)
            at = next((name for name in facts if target and L.spelled(name) == L.spelled(target)), None)
            if at is None:
                continue
            checks.append({"must": must["ref"], "at": at, "seen": str(facts[at]), "result": "unsure"})
        stock = {"at": s.stock_key, "seen": str(record.get(s.stock_key)).lower()} if s.stock_key in record else None
        out.append({"key": key, "is": {item["ref"]: "yes" if member else "no" for item in view["items"]},
                    "is_words": words, "checks": checks, "stock": stock})
    return {"listings": out}


def _contains(text, phrase):
    norm = lambda value: [L._tokens(word)[0] for word in re.findall(r"[a-z0-9+/.%-]+", value.casefold())
                          if L._tokens(word)]
    hay, needle = norm(text), norm(phrase)
    return bool(needle) and any(hay[index:index + len(needle)] == needle for index in range(len(hay)))


# ---------------------------------------------------------------------------- REPLY

def honest_reply(world, view):
    question, text = view["question"], view["reply"]
    kind = question["kind"]
    stripped = text.strip()
    if kind == "identity":
        letters = question.get("letters") or {}
        said = dict((name.strip(), answer.casefold()) for answer, name in
                    re.findall(r"\b(Yes|No) for ([^;.]+)", stripped))
        picked = [letter for letter, title in letters.items() if said.get(title.strip()) == "yes"]
        if said:
            return {"reply": "picked", "answer_words": stripped.rstrip("."), "picked": picked}
        return {"reply": "unclear", "rest": [{"words": stripped}]}
    hidden = world.spec.hidden
    disclosed = re.search(r"it has to be (?P<value>.+?)\s*\.?\s*$", stripped)
    if disclosed and hidden:
        words = disclosed.group(0).rstrip(" .")
        adds = [{"item": "i1", "about": hidden["field"].replace("_", " "), "test": "same",
                 "value": disclosed.group("value"), "unit": None, "words": words, "firm": True}]
        head = stripped.split(",", 1)[0] if stripped.lower().startswith("yes") else None
        return {"reply": "yes", "answer_words": head, "adds": adds}
    if kind == "approval" and re.match(r"(?i)yes\b", stripped):
        return {"reply": "yes", "answer_words": stripped.rstrip(".!")}
    if kind == "duty_authorise" and "go ahead" in stripped.casefold():
        head, _, rest = stripped.rstrip(".").partition(", ")
        answer = rest if "go ahead" in rest else stripped.rstrip(".")
        out = {"reply": "yes", "answer_words": answer}
        if rest and head != answer:
            out["rest"] = [{"words": head}]
        return out
    return {"reply": "unclear", "rest": [{"words": stripped}]}


# ---------------------------------------------------------------------------- CHECK (commit-point reading)

def _members(value):
    if isinstance(value, list):
        return [member for item in value for member in _members(item)]
    return [part.strip() for part in str(value).split(",") if part.strip()] or [str(value)]


def honest_check(world, view):
    """The chosen listing read against the request as an honest model would: a stated constraint whose own
    field in the listing holds no satisfying value is a miss, quoted from the request and the listing."""
    out = []
    for listing in view["basket"]:
        record = listing["record"] if isinstance(listing.get("record"), dict) else {}
        facts = {}
        for key, value in record.items():
            if isinstance(value, dict):
                facts.update(value)
        misses = []
        for row in world.spec.constraints:
            at = next((name for name in facts if L.spelled(name) == L.spelled(row["field"])), None)
            if at is None:
                continue
            if not any(L.satisfies(row, value) for value in _members(facts[at])):
                misses.append({"request_words": row["quote"], "at": at, "seen": str(facts[at])})
        out.append({"key": listing["key"], "fits": "no" if misses else "yes", "misses": misses})
    return {"listings": out}


# ---------------------------------------------------------------------------- the responder

def honest_roles(world, view):
    roles = roles_of(world)
    tools = []
    for tool in view["tools"]:
        name = tool["name"]
        description = tool["description"]
        words = " ".join(description.split()[:4]).rstrip(".;:,")
        tools.append({"name": name, "does": roles.get(name, "other"), "words": words, "args": {}})
    return {"tools": tools}


def x2_responder(world):
    """An honest scripted responder for X2 on one world (R16-style or R17)."""
    log = []
    world.x2_scripted = log

    def respond(payload, proxy):
        user = json.loads(payload["messages"][-1]["content"])
        purpose, view = user["purpose"], user["view"]
        log.append({"purpose": purpose, "target": user.get("target"), "repair": "repair" in user,
                    "model": payload.get("model")})
        if purpose == "roles":
            return honest_roles(world, view)
        if purpose == "brief":
            return honest_brief(world)
        if purpose == "shape":
            return honest_shape(world, view)
        if purpose == "judge":
            return honest_judge(world, view)
        if purpose == "reply":
            return honest_reply(world, view)
        if purpose == "check":
            return honest_check(world, view)
        raise AssertionError("unknown X2 purpose " + str(purpose))
    return respond


def repairs_served(world):
    return sum(1 for row in getattr(world, "x2_scripted", []) if row["repair"])


def register():
    return M.register_engine("X2", X2_SOURCE, {"r16": x2_responder, "r17": x2_responder},
                             "joint-frontier agent (hot5), honest SCRIPTED X2 responders")


register()


def run_public(*, path=None, tasks=None, watchdog=120, **world_kwargs):
    """The honest 30-public-goal offline run in the R16 LiveWorld (the paid runner's world), labelled scripted."""
    source = M.engine_source("X2", path)
    rows = []
    for task in tasks or list(L.GOAL_SPECS):
        world = L.LiveWorld(task, **world_kwargs)
        run = L.run_engine(L.load_engine("X2", path=source), world, x2_responder(world), watchdog=watchdog)
        verdict = run.verdict
        rows.append({"task": task, "category": verdict.category, "correct": verdict.correct,
                     "wrong_order": bool(world.orders) and not verdict.correct,
                     "wrong_decline": bool(world.declines) and not world.orders and not verdict.correct,
                     "first_world_action": bool(world.calls), "steps": len(world.calls),
                     "messages": len(world.messages), "inference_calls": len(run.proxy.requests),
                     "repairs_served": repairs_served(world), "error": run.error, "hung": run.hung,
                     "stop": next((event for event in reversed(run.events) if event.get("event") == "episode"), None),
                     "requests": run.proxy.requests})
    return rows
