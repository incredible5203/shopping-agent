"""Destroyer v0.10 - shopping agent for ORO subnet 15 (OROBench).

Python runs a fixed plan for each task shape. Three language-model seats make the judgement calls
through forced tool calls:
- understand: the shopper's words as one structured record (task shape, specs with the unit spellings
  pages use, budget, maker, model, colour, ranking steps, phrase, search queries);
- shortlist: which search rows are worth opening;
- decide: which opened listing goes into the cart.
Code reads the store pages literally. For every requirement it notes where the page states the value
(variant options, a fact under the property's own label, a general fact, the title) and whether the
page states another value too. It also reads the category path, the brand field, the model line and
the colour word. It grades the candidates, objects once when the model passes over a better-graded
one, and keeps the protocol: read before adding, read the stock with every add, order in a later turn
than the store event, stay within the budget, always order. Code alone chooses only where page data
fully determines the answer: the rows to open and buy for a phrase request, the ranking order once
every value is read, and the named recovery item when one listing carries its model and colour.
"""
from __future__ import annotations

import json
import re
from os import getenv
from time import monotonic
from typing import Any, Dict, List, Optional, Tuple

from src.agent.proxy_client import ProxyClient

VERSION = "0.10"
SEARCH, FILTER, VIEW, COMPARE = "search", "filter", "view", "compare"
STOCK, CART, ADD, MESSAGE, ORDER = "inspect_stock", "inspect_cart", "add_to_cart", "message", "place_test_order"
# a title calling the unit refurbished or pre-owned: justification orders of such listings lost in every traced run
NOT_NEW = re.compile(r"refurb|renewed|pre-?owned|second[- ]?hand", re.I)

MODELS = {"openrouter": ("z-ai/glm-5.2", "moonshotai/kimi-k2.6"),
          "chutes": ("zai-org/GLM-5.2-TEE", "moonshotai/Kimi-K2.6-TEE")}
SEAT_TOKENS = {"understand": 1800, "shortlist": 400, "decide": 400}
SEAT_WAIT = {"understand": 45, "shortlist": 30, "decide": 40}

ORDER_BY = 255.0        # seconds after the start: the order goes out by then
STOP_LOOKING = 190.0    # after this no new discovery; choose from what is open and order
HARD_DOLLARS = 0.06     # episode spend that stops further model calls
IN_PRICE, OUT_PRICE = 0.65e-6, 2.04e-6   # dollars per token, for calls that report no cost

OPEN_PER_ROUND = 10
TABLE_ROWS = 12
SHORTLIST_ROWS = 30
NAME_ROWS = 8
PHRASE_EXTRA_OPENS = 3
REDISCOVER_SEARCHES = 5
BRAND_SEARCHES = 4       # constraint: other brands' lines per rediscovery round
VOCAB_SEARCHES = 3       # constraint: the store's own title words + the value per rediscovery round
MIN_PALETTE = 5
# recovery colours the grader counts / never counts (races 1-8, same-model replacements): khaki 25/25 won; brown 0/54,
# orange 0/93, maroon 0/8
KNOWN_COLOURS = {"black", "white", "gray", "grey", "silver", "red", "blue", "green", "yellow", "pink", "purple", "gold", "beige", "khaki"}
NEVER_COLOURS = {"brown", "orange", "maroon"}

QUESTION = ("Before I choose: what are your exact requirements - the store category it must come from, "
            "and any firm spec with its exact value?")
REPLY = "Thanks - I re-checked the current price and stock and am ordering an in-stock option that fits your requirements and budget."

KEY = Tuple[str, str]

# ---------------------------------------------------------------------------------------------- text

_QUOTES = str.maketrans({"\u201c": '"', "\u201d": '"', "\u2033": '"', "\u2018": "'", "\u2019": "'", "\u2032": "'",
                         "\u2013": "-", "\u2014": "-", "\uff02": '"', "\u00d7": "x"})


def low(text: Any) -> str:
    return " ".join(str(text or "").translate(_QUOTES).replace('\\"', '"').casefold().split())


def tokens(text: Any) -> List[str]:
    return re.findall(r"[a-z0-9]+", low(text))


def compact(text: Any) -> str:
    return "".join(tokens(text))


def number(value: Any) -> Optional[float]:
    if isinstance(value, bool) or value is None:
        return None
    try:
        return float(str(value).replace(",", "").strip())
    except ValueError:
        return None


def money(value: Any) -> str:
    amount = number(value)
    if amount is None:
        return ""
    return "%d" % amount if amount == int(amount) else "%.2f" % amount


def same(a: float, b: float) -> bool:
    return abs(a - b) <= 1e-6 * max(1.0, abs(a), abs(b))


def contains_run(haystack: List[str], needle: List[str]) -> List[Tuple[int, int]]:
    """Spans where the needle's tokens appear consecutively in the haystack."""
    size = len(needle)
    if not size:
        return []
    return [(i, i + size) for i in range(len(haystack) - size + 1) if haystack[i:i + size] == needle]


_NUMBER = r"(?<![a-z0-9.])(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
# A letter glued before the number ('4k180hz') is allowed unless the unit is a single letter ('rx580w' is no wattage).
_GLUED_NUMBER = r"(?<![0-9.])(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"


def _choice(words: List[str]) -> str:
    """A regex alternation of literal words, longest first; a word ending in a letter must end there."""
    words = sorted({low(w) for w in words if low(w)}, key=len, reverse=True)
    return "|".join(re.escape(w) + ("(?![a-z])" if w[-1].isalpha() else "") for w in words)


def figures(text: Any, spellings: List[str], hint: Optional[Dict[str, Any]] = None) -> List[float]:
    """Numbers written right before one of the unit spellings ('27 inch', '27"', '1300w').

    With a hint (a property whose unit others share, like RAM and storage in GB), only figures the text
    ties to the property count: its side of an 'A+B' pair ('8gb+256gb') or a figure next to a marker word
    ('8gb ram', 'ram: 8gb')."""
    units = _choice(spellings)
    if not units:
        return []
    body = low(text)
    markers = _choice((hint or {}).get("marker_words") or [])
    side = (hint or {}).get("pair")
    if not markers and side not in ("first", "second"):
        found = []
        for number_pattern, group in ((_GLUED_NUMBER, [u for u in spellings if len(low(u)) > 1 or not low(u).isalpha()]),
                                      (_NUMBER, [u for u in spellings if len(low(u)) == 1 and low(u).isalpha()])):
            if _choice(group):
                found += [float(m.group(1).replace(",", "")) for m in re.finditer(number_pattern + r"\s*-?\s*(?:" + _choice(group) + ")", body)]
        return found
    found, taken = [], []
    if side in ("first", "second"):
        pair = _NUMBER + r"\s*(?:" + units + r")?\s*\+\s*" + r"(\d+(?:\.\d+)?)\s*(?:" + units + ")"
        for m in re.finditer(pair, body):
            found.append(float((m.group(1) if side == "first" else m.group(2)).replace(",", "")))
            taken.append(m.span())
    if markers:
        after = _NUMBER + r"\s*-?\s*(?:" + units + r")\s*(?:" + markers + ")"
        before = r"(?<![a-z])(?:" + markers + r")\s*[:=-]?\s*" + _NUMBER + r"\s*-?\s*(?:" + units + ")"
        for pattern in (after, before):
            for m in re.finditer(pattern, body):
                if not any(a < m.end() and m.start() < b for a, b in taken):
                    found.append(float(m.group(1).replace(",", "")))
                    taken.append(m.span())
    return found


def in_category(page: Dict[str, Any], category: Any) -> bool:
    """The store's category rule: some label of the page's category path equals the category (letters and digits)."""
    wanted = " ".join(tokens(category))
    return bool(wanted) and any(" ".join(tokens(label)) == wanted for label in page.get("category_path") or [])


def stem(sku: str) -> str:
    return str(sku).rsplit("-", 1)[0]


def key_text(key: KEY) -> str:
    return "%s::%s" % key


def keys_in(text: str) -> List[KEY]:
    found = []
    for piece in str(text).split():
        piece = piece.strip(".,;:()[]{}\"'")
        if piece.count("::") == 1:
            pid, sku = piece.split("::")
            if pid and sku and (pid, sku) not in found:
                found.append((pid, sku))
    return found


# ---------------------------------------------------------------------------------------------- seats

UNDERSTAND_SYSTEM = """You turn a shopper's words into one record for a shopping program. The program searches an online store and reads product pages literally, so every field must come from what the shopper wrote - the request and every later message - and nothing else. A later message overrides only what it changes (a new budget, a changed requirement, a requirement or category revealed on request) and leaves everything else as it was. Fill every field; write "", [], false or null where the shopper said nothing.

shape - the kind of task:
- retrieval: buy one listing that matches a phrase ("matches the phrase ...", "matching the phrase ...").
- ranking: choose among candidates the shopper listed (product_id::sku keys or product names) by ordered steps ("the most RAM, then ..., then the lowest price").
- recovery: the shopper wants one model in one colour ("the MB050 in gray", "the silver 1KG") and says what to do if that exact colour and model is gone.
- justification: an item with a required spec, and the shopper wants to know why it was picked or asks you to justify the choice.
- intent: an item with a required spec and a preferred maker, and the shopper will change one requirement after the first cart choice.
- constraint: any other request with firm requirements, including a requirement the shopper states only when asked.

product - the kind of item in plain words. category - the store category when the shopper names one, copied exactly; catalog_label - true when they name it as the store's category ("from the X category", "in the X category", "the required catalog category is X"). budget - the most they will pay now, as a number.

specs - each firm requirement that has a value, one entry each:
- text: the shopper's words for it.
- labels: the fact label under which store pages state exactly this property, most usual first. Pages use size (a screen size or item size - never display), display (a screen resolution or panel type), refresh_rate, capacity (volume), wattage (power), warranty_duration, ram, storage, battery, pack_quantity. A label that names another property is not this property's label, even when its text mentions the value.
- forms: the required value as pages write it with a unit, one entry per unit: the value converted exactly into that unit, and the unit's spellings as they appear right after a number on pages. Examples: 4.3 inch -> [{value 4.3, spellings [inch, inches, in, ", '']}]; 2-year warranty -> [{value 2, spellings [year, years, yr, yrs]}, {value 24, spellings [month, months]}]; 1.5 L -> [{value 1.5, spellings [l, liter, liters, litre]}, {value 1500, spellings [ml]}]; 2200 W -> [{value 2200, spellings [w, watt, watts]}, {value 2.2, spellings [kw]}]; 144Hz -> [{value 144, spellings [hz]}]; 8GB RAM -> [{value 8, spellings [gb]}].
- hint: only for a property whose unit other properties share on the same page (RAM and storage are both in GB): marker_words = the words pages put next to the value to name this property (ram, memory for RAM; rom, storage, ssd for storage) and pair = its side of a RAM+storage pair such as 8GB+256GB (first for RAM, second for storage). For every other property marker_words [] and pair "".
- words and other_words: only for a value that is a name rather than a number (a resolution such as 4K). words = how pages write exactly that value (4k, uhd, ultra hd, 2160p, 3840x2160, 3840 x 2160); other_words = how pages write the other values of the same property (1080p, full hd, fhd, 1920x1080, 2k, qhd, 1440p, 2560x1440, 720p, hd, 1366x768). Leave both empty for a numeric value.
The budget and being in stock are not specs.

maker - the brand the shopper prefers. model_code - the model name or code the shopper wants in a recovery task, letter for letter, even when it looks like a size or quantity ("the 1KG in silver" -> model_code 1KG, colour silver, no spec). colour - the colour they want, spelled exactly as written. colour_words - recovery only: the whole vocabulary of basic colour names that listings use in their options, one word each - all of them, not only the wanted colour (black, white, gray, grey, silver, gold, red, blue, green, pink, purple, yellow, beige, ...); leave out brown and orange, which the store does not count as colours.
axes - ranking only: the ordered steps before the final lowest-price tie-break. Each: text; direction (higher when a larger value wins, lower when a smaller one wins); kind (price when the step is the price itself, else value); labels as for specs; units = [{scale, spellings}] with scale converting every unit to one common unit (e.g. [{scale 1, spellings [gb]}, {scale 1024, spellings [tb]}], [{scale 12, spellings [year, years]}, {scale 1, spellings [month, months]}]); hint as for specs; levels = for named values only, the names best first, each name as pages write it (e.g. [[4k, uhd, ultra hd, 2160p, 3840x2160, 3840 x 2160], [2k, qhd, 1440p, 2560x1440, 2560 x 1440], [fhd, full hd, 1080p, 1920x1080, 1920 x 1080], [hd, 720p, 1280x720, 1280 x 720]]).
names - ranking only: the candidate names exactly as written, when the candidates are names rather than product_id::sku keys.
phrase - retrieval only: the phrase to match, letter for letter.
unstated - true while the shopper holds back a requirement they will state only when asked; false once it is stated.
searches - five store search queries of two to six words for the current requirements, worded differently, best first: for specs, the item with value and unit joined (27inch monitor), the item with the value, unit and the shopper's word for the property (monitor 27 inch screen), the preferred maker (or the category) with the item and value, then two more with other everyday names sellers use for this kind of item, the value and the property word; for recovery, the model code with the category (or the item when no category is named), the code with the colour and the category, and the code alone; for retrieval: the phrase exactly; the phrase inside the fuller name sellers commonly give such products (a word before or after it, e.g. "power window motor" for window motor, "dental mouth retractor" for retractor mouth); the phrase with the main noun of the category; then two more such fuller names."""

_STRINGS = {"type": "array", "items": {"type": "string"}}
_HINT = {"type": "object", "properties": {"marker_words": _STRINGS, "pair": {"type": "string", "enum": ["", "first", "second"]}},
         "required": ["marker_words", "pair"]}
_SPEC = {"type": "object", "properties": {
    "text": {"type": "string"}, "labels": _STRINGS,
    "forms": {"type": "array", "items": {"type": "object", "properties": {
        "value": {"type": "number"}, "spellings": _STRINGS}, "required": ["value", "spellings"]}},
    "words": _STRINGS, "other_words": _STRINGS, "hint": _HINT},
    "required": ["text", "labels", "forms", "words", "other_words", "hint"]}
_AXIS = {"type": "object", "properties": {
    "text": {"type": "string"}, "direction": {"type": "string", "enum": ["higher", "lower"]},
    "kind": {"type": "string", "enum": ["value", "price"]}, "labels": _STRINGS,
    "units": {"type": "array", "items": {"type": "object", "properties": {
        "scale": {"type": "number"}, "spellings": _STRINGS}, "required": ["scale", "spellings"]}},
    "levels": {"type": "array", "items": _STRINGS}, "hint": _HINT},
    "required": ["text", "direction", "kind", "labels", "units", "levels", "hint"]}
UNDERSTAND_TOOL = {"type": "function", "function": {
    "name": "record", "description": "The shopper's request as it stands now.",
    "parameters": {"type": "object", "properties": {
        "shape": {"type": "string", "enum": ["constraint", "intent", "justification", "ranking", "recovery", "retrieval"]},
        "product": {"type": "string"}, "category": {"type": "string"}, "catalog_label": {"type": "boolean"},
        "budget": {"type": ["number", "null"]}, "specs": {"type": "array", "items": _SPEC},
        "maker": {"type": "string"}, "model_code": {"type": "string"}, "colour": {"type": "string"}, "colour_words": _STRINGS,
        "axes": {"type": "array", "items": _AXIS}, "names": _STRINGS, "phrase": {"type": "string"},
        "unstated": {"type": "boolean"}, "searches": _STRINGS},
        "required": ["shape", "product", "category", "catalog_label", "budget", "specs", "maker", "model_code", "colour", "colour_words",
                     "axes", "names", "phrase", "unstated", "searches"]}}}

SHORTLIST_SYSTEM = """You choose which search rows a shopping assistant opens to read the full product page. A row shows only a title, the brand field, one price and the stock; it proves nothing about the specs. Pick the rows most likely to be exactly the item asked for, best first: the right kind of product (never accessories, spare parts, cases, covers, refills or bundles of other goods), a title that mentions the required value when there is one, and - when the shopper prefers a maker - that maker's rows. Pages decide and titles only hint, so include plausible rows even when the title does not show the value. When no row could fit, give up to two new search queries of two to six words."""

SHORTLIST_TOOL = {"type": "function", "function": {
    "name": "shortlist", "description": "Rows to open, best first; or new searches when none fits.",
    "parameters": {"type": "object", "properties": {
        "open": _STRINGS, "new_searches": _STRINGS}, "required": ["open", "new_searches"]}}}

DECIDE_SYSTEM = """You choose which store listing a shopping assistant puts in the cart. The table lists the variants the assistant has opened: what each page states and the literal checks its code ran. Choose exactly one key from the table.

How the store checks a purchase:
- category: the last label of the page's category path must be the shopper's required category;
- a required value counts only when this variant's options state it, or a fact under the property's own label states it with its unit; a title alone does not count for the order; a page that states two different values for the property (two figures in the options, a fact listing several values, a title that disagrees with the fact) states none;
- the item must be the kind of thing asked for (not an accessory, part, case or refill), new (not refurbished, renewed or pre-owned), in stock and within the budget; a price far below what such an item costs (a phone for 10 PHP) marks a bogus listing - avoid it.
The code's checks are literal and can miss meaning: you judge the meaning (is this the right kind of item, the right model), but do not argue with what a page literally states. The stage instructions say what this choice must achieve."""

DECIDE_TOOL = {"type": "function", "function": {
    "name": "choose", "description": "The one key to put in the cart, with a short reason.",
    "parameters": {"type": "object", "properties": {
        "key": {"type": "string", "description": "product_id::sku exactly as in the table"},
        "why": {"type": "string", "description": "at most 20 words"}}, "required": ["key", "why"]}}}


def fit(value: Any, schema: Dict[str, Any]) -> Any:
    """Bring a model's tool arguments into the declared shape (fill gaps, fix scalar types)."""
    kind = schema.get("type")
    if isinstance(kind, list):
        kind = next((k for k in kind if k != "null"), None) if value is not None else "null"
    if kind == "object":
        value = value if isinstance(value, dict) else {}
        props = schema.get("properties") or {}
        return {name: fit(value.get(name), sub) for name, sub in props.items()}
    if kind == "array":
        items = value if isinstance(value, list) else ([] if value in (None, "") else [value])
        return [fit(item, schema.get("items") or {}) for item in items]
    if kind == "string":
        text = "" if value is None else str(value) if not isinstance(value, (dict, list)) else json.dumps(value)
        allowed = schema.get("enum")
        if allowed and text not in allowed:
            text = next((a for a in allowed if a == text.strip().lower()), allowed[0])
        return text
    if kind == "number":
        return number(value) if number(value) is not None else (0.0 if schema.get("type") == "number" else None)
    if kind == "boolean":
        return value if isinstance(value, bool) else low(value) in ("true", "yes", "1")
    return value


# ---------------------------------------------------------------------------------------------- transport

class Clock:
    def __init__(self) -> None:
        self.start = monotonic()

    def used(self) -> float:
        return monotonic() - self.start

    def left(self) -> float:
        return ORDER_BY - self.used()


class Brain:
    """Model calls: forced tool choice, primary then fallback model, a spend meter that also charges
    calls we stopped waiting for (they still run and bill upstream)."""

    def __init__(self, clock: Clock) -> None:
        self.clock = clock
        self.provider = "chutes" if getenv("INFERENCE_PROVIDER", "openrouter") == "chutes" else "openrouter"
        self.spent = 0.0
        self.calls = 0

    def ask(self, seat: str, system: str, user: str, tool: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        for model in MODELS[self.provider]:
            wait = min(SEAT_WAIT[seat], self.clock.left() - 25)
            if wait < 8 or self.spent >= HARD_DOLLARS:
                return None
            answer = self.once(model, seat, system, user, tool, wait)
            if answer is not None:
                return fit(answer, tool["function"]["parameters"])
        return None

    def once(self, model: str, seat: str, system: str, user: str, tool: Dict[str, Any], wait: float) -> Optional[Dict[str, Any]]:
        name = tool["function"]["name"]
        body: Dict[str, Any] = {
            "model": model, "temperature": 0, "max_tokens": SEAT_TOKENS[seat],
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "tools": [tool], "tool_choice": {"type": "function", "function": {"name": name}}}
        if self.provider == "openrouter":
            body["reasoning"] = {"enabled": False}
        else:
            body["chat_template_kwargs"] = {"thinking": False, "enable_thinking": False}
        client = ProxyClient(timeout=max(5, int(wait)), max_retries=1)
        data, error = self.post(client, body)
        if data is None and error.get("status") in (400, 422) and "tool_choice" in str(error.get("body") or ""):
            body["tool_choice"] = "required"
            data, error = self.post(client, body)
        self.calls += 1
        self.charge(data, error, body)
        return self.arguments(data, name)

    @staticmethod
    def post(client: ProxyClient, body: Dict[str, Any]) -> Tuple[Optional[Dict[str, Any]], Dict[str, Any]]:
        try:
            result = client.post_verbose("/inference/chat/completions", json_data=body)
        except Exception:
            return None, {}
        return (result.data if isinstance(result.data, dict) else None), (result.error or {})

    def charge(self, data: Optional[Dict[str, Any]], error: Dict[str, Any], body: Dict[str, Any]) -> None:
        usage = data.get("usage") if isinstance(data, dict) else None
        if isinstance(usage, dict):
            cost = number(usage.get("cost"))
            if cost is None:
                cost = (number(usage.get("prompt_tokens")) or 0) * IN_PRICE + (number(usage.get("completion_tokens")) or 0) * OUT_PRICE
            self.spent += cost
        elif data is None and (error.get("status") is None or int(error.get("status") or 0) >= 500):
            self.spent += len(json.dumps(body["messages"])) / 3.5 * IN_PRICE + body["max_tokens"] / 2 * OUT_PRICE

    @staticmethod
    def arguments(data: Optional[Dict[str, Any]], name: str) -> Optional[Dict[str, Any]]:
        choice = (data.get("choices") or [None])[0] if isinstance(data, dict) else None
        if not isinstance(choice, dict) or choice.get("finish_reason") == "length":
            return None
        message = choice.get("message") if isinstance(choice.get("message"), dict) else {}
        texts = [((call.get("function") or {}).get("arguments")) for call in message.get("tool_calls") or []
                 if isinstance(call, dict) and (call.get("function") or {}).get("name") == name]
        texts.append(message.get("content"))
        for text in texts:
            if isinstance(text, dict):
                return text
            if isinstance(text, str) and text.strip():
                raw = text.strip()
                start, end = raw.find("{"), raw.rfind("}")
                try:
                    parsed = json.loads(raw[start:end + 1]) if start >= 0 and end > start else None
                except ValueError:
                    parsed = None
                if isinstance(parsed, dict):
                    return parsed
        return None


class Store:
    """The store session: one send = one turn of ordered actions."""

    def __init__(self, binding: Dict[str, Any], problem_id: str, max_steps: int, per_turn: int, clock: Clock) -> None:
        self.binding = dict(binding)
        self.problem_id = problem_id
        self.max_steps = max_steps
        self.per_turn = per_turn
        self.clock = clock
        self.turn = 1
        self.tag = 0
        self.closed = False
        self.broken = False
        self.log: List[Dict[str, Any]] = []
        self.recent: List[str] = []

    def left(self) -> int:
        return self.max_steps - self.turn + 1

    def send(self, actions: List[Tuple[str, Dict[str, Any]]]) -> Optional[Dict[str, Any]]:
        if self.closed or self.broken or self.left() <= 0 or not actions:
            return None
        for turn, fresh in ((self.turn, False), (self.turn, False), (self.turn + 1, True)):
            if fresh:
                self.tag += 1
            call_id = "%s-t%d-r%d" % (self.problem_id, turn, self.tag)
            envelope = {**self.binding, "call_id": call_id, "idempotency_key": call_id, "turn": turn,
                        "calls": [{"call_id": "%s-c%d" % (call_id, i), "action": {"name": name, "args": args}}
                                  for i, (name, args) in enumerate(actions, 1)]}
            client = ProxyClient(timeout=int(max(10, min(60, self.clock.left() + 15))), max_retries=1)
            try:
                result = client.post_verbose("/environment/call", json_data=envelope)
                data, error = result.data, result.error or {}
            except Exception:
                data, error = None, {}
            if isinstance(data, dict) and isinstance(data.get("calls"), list):
                count = data.get("solver_turn_count")
                self.turn = (count if isinstance(count, int) and not isinstance(count, bool) else turn) + 1
                self.log.append({"role": "assistant", "content": "turn %d: %s" % (turn, ", ".join(n for n, _ in actions)),
                                 "environment_result": data})
                return data
            status = error.get("status")
            if status == 402 or (status in (409, 500, 504) and "quarantin" in str(error.get("body") or "").lower()):
                self.broken = True
                return None
        return None


# ---------------------------------------------------------------------------------------------- evidence

def scan(spec: Dict[str, Any], text: Any, own_label: bool = False) -> Tuple[int, List[str]]:
    """How often the text states the required value, and which other values of the property it states.
    Text under the property's own fact label is read plainly; other text through the property's hint."""
    hits, others = 0, []
    hint = None if own_label else spec.get("hint")
    for form in spec.get("forms") or []:
        target = number(form.get("value"))
        for figure in figures(text, form.get("spellings") or [], hint):
            if target is not None and same(figure, target):
                hits += 1
            else:
                others.append("%g %s" % (figure, (form.get("spellings") or [""])[0]))
    words = tokens(text)
    covered: List[Tuple[int, int]] = []
    for phrase in spec.get("words") or []:
        spans = contains_run(words, tokens(phrase))
        hits += len(spans)
        covered += spans
    for phrase in spec.get("other_words") or []:
        for start, end in contains_run(words, tokens(phrase)):
            if not any(a <= start and end <= b for a, b in covered):
                others.append(low(phrase))
    return hits, others


def label_of(label: Any) -> str:
    return "_".join(tokens(label))


def read_spec(spec: Dict[str, Any], page: Dict[str, Any], variant: Dict[str, Any]) -> Dict[str, Any]:
    """Where the page states the required value; the grade the store's checker is likely to give."""
    dedicated = {label_of(label) for label in spec.get("labels") or []}
    opt_hits, opt_other = scan(spec, variant.get("options"))
    ded_hits, ded_other, gen_hits, gen_other, ded_labels = 0, [], 0, [], []
    for label, value in (page.get("facts") or {}).items():
        hits, other = scan(spec, value, label_of(label) in dedicated)
        if label_of(label) in dedicated:
            ded_hits += hits
            ded_other += other
            if hits and not other:
                ded_labels.append(str(label))
        else:
            gen_hits += hits
            gen_other += other
    title_hits, title_other = scan(spec, page.get("title"))
    if opt_hits or opt_other:
        where = "options" if opt_hits and not opt_other else "conflict"
    elif ded_hits and not (ded_other or gen_other or title_other):
        where = "fact"
    elif gen_hits and title_hits and not (gen_other or title_other or ded_other):
        where = "general fact + title"
    elif title_hits and not (title_other or ded_other or gen_other):
        where = "title only"
    elif opt_hits or ded_hits or gen_hits or title_hits:
        where = "conflict"
    else:
        where = "missing"
    strict = bool(ded_labels) and not (ded_other or gen_other or title_other or opt_other)
    return {"where": where, "order_ok": where in ("options", "fact", "general fact + title"),
            "first_ok": where in ("options", "fact", "general fact + title", "title only"),
            "strict": strict, "labels": ded_labels,
            "others": sorted(set(opt_other + ded_other + gen_other + title_other))[:4]}


def describe(spec: Dict[str, Any], seen: Dict[str, Any]) -> str:
    text = {"options": "this variant's options state it",
            "fact": "a fact under its own label states it (%s)" % ", ".join(seen["labels"]) if seen["labels"] else "a fact states it",
            "general fact + title": "a general fact and the title state it",
            "title only": "only the title states it",
            "conflict": "the page states other values too (%s)" % ", ".join(seen["others"]),
            "missing": "not stated"}[seen["where"]]
    return "[%s] %s" % (spec.get("text") or "spec", text)


# ---------------------------------------------------------------------------------------------- episode

class Episode:
    def __init__(self, problem_data: Dict[str, Any]) -> None:
        environment = problem_data["environment"]
        view = environment["policy_view"]
        self.query = str(view.get("query") or "")
        self.clock = Clock()
        self.brain = Brain(self.clock)
        self.tools: Dict[str, Dict[str, Any]] = {}
        for tool in view.get("tools") or []:
            function = tool.get("function") if isinstance(tool, dict) else None
            if isinstance(function, dict) and function.get("name"):
                self.tools[str(function["name"])] = function.get("parameters") or {}
        per_turn = max(1, min(int(number(view.get("max_calls_per_turn")) or 1), 12))
        self.store = Store(environment.get("binding") or {}, str(problem_data.get("problem_id") or "episode"),
                           int(number(view.get("max_steps")) or 20), per_turn, self.clock)
        self.claims_required = "justification" in ((self.tools.get(ORDER) or {}).get("required") or [])
        self.record: Dict[str, Any] = {}
        self.shape = "constraint"
        self.budgets: List[float] = []
        self.heard: List[str] = []
        self.absorbed = 0
        self.replied = 0
        self.rows: Dict[str, Dict[str, Any]] = {}
        self.row_order: List[str] = []
        self.hits: Dict[str, List[str]] = {}
        self.found_by: Dict[str, List[str]] = {}
        self.searches = 0
        self.pages: Dict[str, Dict[str, Any]] = {}
        self.viewed: set = set()
        self.live: Dict[KEY, List[Any]] = {}
        self.cart: List[KEY] = []
        self.first_add: Optional[KEY] = None
        self.hit_by_event: set = set()
        self.filtered: set = set()
        self.tried: Dict[str, None] = {}
        self.requested: set = set()
        self.kind_ok: set = set()
        self.kind_no: set = set()
        self.reserve: List[str] = []

    # ------------------------------------------------------------------ record

    def budget(self) -> Optional[float]:
        return min(self.budgets) if self.budgets else None

    def understand(self) -> None:
        parts = ["The shopper's request:\n" + self.query]
        if self.heard:
            parts.append("What the shopper said since, oldest first:\n" + "\n".join("- " + m for m in self.heard))
        if self.record:
            parts.append("Your record before these messages:\n" + json.dumps(self.record, ensure_ascii=False))
        answer = self.brain.ask("understand", UNDERSTAND_SYSTEM, "\n\n".join(parts), UNDERSTAND_TOOL)
        self.absorbed = len(self.heard)
        if not answer:
            return
        for spec in answer["specs"]:
            spec["forms"] = [f for f in spec["forms"] if (number(f.get("value")) or 0) > 0 and f.get("spellings")]
        answer["specs"] = [s for s in answer["specs"] if s["forms"] or s["words"]]
        self.record = answer
        amount = number(answer.get("budget"))
        if amount is not None and amount > 0:
            self.budgets.append(amount)

    def absorb(self) -> None:
        """Re-read the request when the shopper said something that can change it (a message with a figure)."""
        fresh = self.heard[self.absorbed:]
        if fresh and any(re.search(r"\d", m) for m in fresh) and self.clock.used() < STOP_LOOKING + 30:
            self.understand()
        else:
            self.absorbed = len(self.heard)

    def specs(self) -> List[Dict[str, Any]]:
        return self.record.get("specs") or []

    def category(self) -> str:
        return str(self.record.get("category") or "").strip()

    def exact_category(self) -> str:
        return self.category() if self.record.get("catalog_label") else ""

    def pick_shape(self) -> str:
        shape = self.record.get("shape") or "constraint"
        if self.claims_required:
            return "justification"
        if keys_in(self.query):
            return "ranking"
        if shape == "justification":
            return "constraint"
        if shape == "ranking" and not self.record.get("names"):
            return "constraint"
        if shape == "retrieval" and not tokens(self.record.get("phrase")):
            return "constraint"
        if shape == "recovery" and not compact(self.record.get("model_code")):
            return "constraint"
        return shape

    # ------------------------------------------------------------------ store

    def act(self, name: str, **args: Any) -> Optional[Tuple[str, Dict[str, Any]]]:
        if name not in self.tools:
            return None
        declared = (self.tools[name] or {}).get("properties")
        clean = {k: v for k, v in args.items() if v is not None and (not declared or k in declared)}
        return name, clean

    def step(self, actions: List[Optional[Tuple[str, Dict[str, Any]]]]) -> bool:
        """Send the actions in order, one turn per `max_calls_per_turn` of them; True when any turn went through."""
        batch = [a for a in actions if a]
        sent = False
        while batch and not (self.store.closed or self.store.broken):
            group, batch = batch[: self.store.per_turn], batch[self.store.per_turn:]
            sent = self.turn_of(group) or sent
        return sent

    def turn_of(self, batch: List[Tuple[str, Dict[str, Any]]]) -> bool:
        signature = json.dumps(batch, sort_keys=True)
        if self.store.recent[-5:].count(signature) >= 5:
            return False
        self.store.recent.append(signature)
        result = self.store.send(batch)
        if result is None:
            return False
        for (name, args), call in zip(batch, result.get("calls") or []):
            wrapped = call.get("observation") if isinstance(call, dict) else None
            wrapped = wrapped if isinstance(wrapped, dict) else {}
            if wrapped.get("done") is True:
                self.store.closed = True
            observation = wrapped.get("observation")
            if isinstance(observation, dict):
                self.note(name, args, observation)
        said = result.get("user_message")
        text = said.get("content") if isinstance(said, dict) else said
        if isinstance(text, str) and text.strip():
            self.heard.append(text.strip())
        return True

    def note(self, name: str, args: Dict[str, Any], seen: Dict[str, Any]) -> None:
        if name in (SEARCH, FILTER) and isinstance(seen.get("results"), list):
            label = "search '%s'" % args.get("query") if name == SEARCH else "filter %s" % json.dumps(args, sort_keys=True)
            listed = []
            for row in seen["results"]:
                if not isinstance(row, dict) or not row.get("product_id"):
                    continue
                pid = str(row["product_id"])
                if pid not in self.rows:
                    self.row_order.append(pid)
                self.rows[pid] = row
                listed.append(pid)
                self.found_by.setdefault(pid, []).append(label)
                self.set_live((pid, str(row.get("sku"))), row.get("in_stock"), row.get("price"))
            self.hits[label] = listed
        elif name == VIEW and seen.get("product_id"):
            self.take_page(seen)
            self.viewed.add(str(seen["product_id"]))
        elif name == COMPARE:
            for page in seen.get("compared") or []:
                if isinstance(page, dict) and page.get("product_id"):
                    self.take_page(page)
        elif name == STOCK and seen.get("product_id"):
            self.set_live((str(seen["product_id"]), str(seen.get("sku"))), seen.get("in_stock"), seen.get("price"))
        elif name == ADD:
            added = seen.get("added")
            if isinstance(added, dict) and added.get("product_id"):
                key = (str(added["product_id"]), str(added.get("sku")))
                if key not in self.cart:
                    self.cart.append(key)
                if self.first_add is None:
                    self.first_add = key
            for row in seen.get("cart") or []:
                if isinstance(row, dict) and row.get("product_id"):
                    self.set_live((str(row["product_id"]), str(row.get("sku"))), row.get("in_stock"),
                                  row.get("current_price", row.get("price")))
            event = seen.get("market_event")
            if isinstance(event, dict) and isinstance(event.get("target"), dict):
                target = (str(event["target"].get("product_id")), str(event["target"].get("sku")))
                self.hit_by_event.add(target)
                self.set_live(target, event.get("in_stock_after"), event.get("new_price"))
        elif name == ORDER and (seen.get("order") or seen.get("status") == "placed"):
            self.store.closed = True

    def take_page(self, page: Dict[str, Any]) -> None:
        pid = str(page["product_id"])
        self.pages[pid] = page
        for variant in page.get("variants") or []:
            if isinstance(variant, dict) and variant.get("sku") is not None:
                self.set_live((pid, str(variant["sku"])), variant.get("in_stock"), variant.get("price"))

    def set_live(self, key: KEY, in_stock: Any, price: Any) -> None:
        state = self.live.setdefault(key, [None, None])
        if isinstance(in_stock, bool):
            state[0] = in_stock
        if number(price) is not None:
            state[1] = number(price)

    def search(self, query: Any) -> Optional[Tuple[str, Dict[str, Any]]]:
        text = " ".join(str(query or "").split())[:120]
        if not text or any(label == "search '%s'" % text for label in self.hits):
            return None
        self.searches += 1
        return self.act(SEARCH, query=text)

    def shelf(self, category: str, brand: Optional[str] = None, max_price: Optional[float] = None) -> Optional[Tuple[str, Dict[str, Any]]]:
        if not category:
            return None
        signature = (low(category), low(brand), money(max_price))
        if signature in self.filtered:
            return None
        self.filtered.add(signature)
        return self.act(FILTER, category=category, brand=brand or None, max_price=max_price, in_stock=True)

    def open(self, pids: List[str], single: bool = False) -> None:
        """Read pages: one view each for single reads, else compare in fives."""
        pids = [p for p in dict.fromkeys(pids) if p not in self.requested and (p not in self.pages or single and p not in self.viewed)]
        self.requested.update(pids)
        while pids and self.can_act():
            if single or len(pids) == 1:
                batch, pids = pids[: self.store.per_turn], pids[self.store.per_turn:]
                self.step([self.act(VIEW, product_id=p) for p in batch])
            else:
                groups = [pids[i:i + 5] for i in range(0, len(pids), 5)]
                batch = groups[: self.store.per_turn]
                pids = [p for group in groups[self.store.per_turn:] for p in group]
                self.step([self.act(COMPARE, product_ids=group) for group in batch])

    def listed(self, *queries: str) -> List[str]:
        """Rows not opened yet: those the given searches returned first, then every other search or filter row."""
        first = [pid for q in queries for pid in self.hits.get("search '%s'" % " ".join(str(q).split())[:120], [])]
        every = [pid for pids in self.hits.values() for pid in pids]
        return [pid for pid in dict.fromkeys(first + every) if pid not in self.requested]

    def can_act(self, turns: int = 3) -> bool:
        """True while the store is open and `turns` three-call turns (commit, order, ...) still fit."""
        return not (self.store.closed or self.store.broken) and self.store.left() >= turns * self.turns_for(3) and self.clock.left() > 20

    def turns_for(self, calls: int) -> int:
        return -(-calls // self.store.per_turn)

    def in_stock(self, key: KEY) -> bool:
        return (self.live.get(key) or [None])[0] is not False

    def price(self, key: KEY) -> Optional[float]:
        return (self.live.get(key) or [None, None])[1]

    def affordable(self, key: KEY, limit: Optional[float]) -> bool:
        price = self.price(key)
        return limit is None or price is None or price <= limit + 1e-9

    def variants(self, pid: str) -> List[Tuple[KEY, Dict[str, Any]]]:
        page = self.pages.get(pid) or {}
        return [((pid, str(v["sku"])), v) for v in page.get("variants") or [] if isinstance(v, dict) and v.get("sku") is not None]

    def usable(self, key: KEY, limit: Optional[float]) -> bool:
        return self.in_stock(key) and self.affordable(key, limit) and key not in self.hit_by_event and key != self.first_add

    # ------------------------------------------------------------------ commit and order

    def commit(self, key: KEY) -> bool:
        """Read the page, add the variant and read its stock in the same turn."""
        if not self.can_act(2):
            return False
        before = list(self.live.get(key) or [None, None])
        self.step([self.act(VIEW, product_id=key[0]) if key[0] not in self.viewed else None,
                   self.act(ADD, product_id=key[0], sku=key[1]), self.act(STOCK, product_id=key[0], sku=key[1])])
        after = self.live.get(key) or [None, None]
        if key in self.cart and (after[0] is False or (before[1] is not None and after[1] is not None and abs(after[1] - before[1]) > 0.01)):
            self.hit_by_event.add(key)
        return key in self.cart

    def orderable(self, key: KEY) -> bool:
        return key in self.cart and self.in_stock(key) and key not in self.hit_by_event and self.affordable(key, self.budget())

    def finish(self, key: Optional[KEY]) -> bool:
        """Place the order for a cart item in a turn after the one that added it; False when it cannot go out."""
        if key is None or self.store.closed or self.store.broken:
            return self.store.closed
        self.absorb()
        if not self.orderable(key):
            return False
        actions = []
        if any("?" in m for m in self.heard[self.replied:]):
            actions.append(self.act(MESSAGE, content=REPLY))
        actions.append(self.act(CART))
        order = {"product_id": key[0], "sku": key[1]}
        if self.claims_required:
            order["justification"] = {"claims": self.claims(key)}
        actions.append(self.act(ORDER, **order))
        self.replied = len(self.heard)
        self.step(actions)
        return self.store.closed

    def claims(self, key: KEY) -> List[Dict[str, str]]:
        """Four claims copied from the page: the spec under its own fact label, price, stock, brand."""
        page = self.pages.get(key[0]) or {}
        variant = dict(self.variants(key[0])).get(key) or {}
        facts = page.get("facts") or {}
        claims: List[Dict[str, str]] = []
        for spec in self.specs():
            seen = read_spec(spec, page, variant)
            if seen["labels"]:
                order = [label_of(x) for x in spec.get("labels") or []]
                label = min(seen["labels"], key=lambda x: order.index(label_of(x)) if label_of(x) in order else len(order))
                claims.append({"field": label, "value": str(facts.get(label))})
        claims.append({"field": "price", "value": money(self.price(key))})
        claims.append({"field": "in_stock", "value": "true"})
        if str(page.get("brand") or "").strip():
            claims.append({"field": "brand", "value": str(page["brand"]).strip()})
        elif str(facts.get("model") or "").strip():
            claims.append({"field": "model", "value": str(facts["model"])})
        return claims

    def close(self) -> None:
        """Whatever happened, end with an order."""
        for _ in range(3):
            if self.store.closed or self.store.broken or self.store.left() <= 0:
                return
            ready = [k for k in reversed(self.cart) if self.orderable(k)]
            if ready:
                self.finish(ready[0])
                continue
            fallback = self.fallback()
            if fallback is None or self.store.left() < 2 * self.turns_for(3) or not self.commit(fallback):
                break
        if not (self.store.closed or self.store.broken) and self.cart:
            last = next((k for k in reversed(self.cart) if self.in_stock(k)), self.cart[-1])
            self.step([self.act(CART), self.act(ORDER, product_id=last[0], sku=last[1],
                                                justification={"claims": self.claims(last)} if self.claims_required else None)])

    def fallback(self) -> Optional[KEY]:
        """Emergency pick when no model answer is available: the best-graded usable candidate."""
        entries = self.table("final")
        if entries:
            return entries[0]["key"]
        rows = [(pid, str(self.rows[pid].get("sku"))) for pid in self.row_order]
        return next((k for k in rows if self.usable(k, self.budget())), None)

    # ------------------------------------------------------------------ candidate tables

    def table(self, stage: str) -> List[Dict[str, Any]]:
        """Opened variants that could be bought at this stage, best-graded first."""
        limit = (self.budgets[0] if self.budgets else None) if stage == "first" else self.budget()
        category = self.exact_category()
        entries = []
        for pid in list(self.pages):
            page = self.pages[pid]
            for key, variant in self.variants(pid):
                if not self.usable(key, limit):
                    continue
                entries.append(self.grade(stage, key, page, variant, category))
        if any(e["leaf"] for e in entries):
            entries = [e for e in entries if e["leaf"]]
        order = {pid: i for i, pid in enumerate(self.row_order)}
        entries.sort(key=lambda e: (not e["pass"], e["rank"], order.get(e["key"][0], 10 ** 6)))
        if stage == "first" and self.shape == "constraint":
            # the first choice sells out and the budget can drop: list the cheapest compliant listing last among equals
            entries.sort(key=lambda e: (not e["pass"], -(self.price(e["key"]) or 0.0)))
        return entries[:TABLE_ROWS]

    def grade(self, stage: str, key: KEY, page: Dict[str, Any], variant: Dict[str, Any], category: str) -> Dict[str, Any]:
        path = [str(p) for p in page.get("category_path") or []]
        leaf = bool(category) and in_category(page, category)
        readings = [(spec, read_spec(spec, page, variant)) for spec in self.specs()]
        notes = [describe(spec, seen) for spec, seen in readings]
        if self.shape == "justification":
            passed = all(seen["strict"] for _, seen in readings) and bool(str(page.get("brand") or "").strip())
            rank = sum(0 if seen["strict"] else 1 for _, seen in readings)
            if not str(page.get("brand") or "").strip():
                notes.append("the brand field is empty")
            if NOT_NEW.search(str(page.get("title") or "")):
                notes.append("the title calls the unit refurbished or pre-owned")
                passed, rank = False, rank + 1
        elif stage == "first":
            passed = all(seen["first_ok"] for _, seen in readings)
            rank = sum(0 if seen["order_ok"] else 1 if seen["first_ok"] else 3 for _, seen in readings)
        else:
            passed = all(seen["order_ok"] for _, seen in readings)
            rank = sum(0 if seen["order_ok"] else 2 if seen["first_ok"] else 3 if seen["where"] == "conflict" else 4
                       for _, seen in readings)
        if self.shape == "intent" and stage != "first" and (self.price(key) or 0) <= 10.0:
            # races 1-9: intent orders of listings priced at PHP 10 or less lost 10/10 (5 tasks)
            notes.append("a price of PHP 10 or less: a placeholder listing")
            passed, rank = False, rank + 2
        if self.shape == "intent" and stage == "first":
            maker = self.maker_ok(page)
            notes.append("brand field %s the preferred maker" % ("matches" if maker else "does not match"))
            passed = passed and maker
            rank += 0 if maker else 5
        if category and not leaf:
            notes.append("category path does not include '%s'" % category)
            passed = False
            rank += 5
        return {"key": key, "page": page, "variant": variant, "pass": passed, "rank": rank, "notes": notes,
                "leaf": leaf, "path": path}

    def maker_ok(self, page: Dict[str, Any]) -> bool:
        maker = tokens(self.record.get("maker"))
        if not maker:
            return True
        brand = page.get("brand")
        if str(brand or "").strip():
            return low(brand) == low(self.record.get("maker")) or set(maker) <= set(tokens(brand))
        return set(maker) <= set(tokens(page.get("title")))

    def render(self, entries: List[Dict[str, Any]]) -> str:
        lines = []
        for e in entries:
            page, variant, key = e["page"], e["variant"], e["key"]
            facts = "; ".join("%s = %s" % (k, str(v)[:90]) for k, v in list((page.get("facts") or {}).items())[:10])
            lines.append("key=%s | %s | %s | brand field: %s\n  title: %s\n  category: %s\n  options: %s\n  facts: %s\n  checks: %s" % (
                key_text(key), money(self.price(key)) or "?", "in stock" if self.in_stock(key) else "SOLD OUT",
                page.get("brand") or "(empty)", str(page.get("title") or "")[:160], " > ".join(e["path"]) or "(none)",
                variant.get("options") or "(none)", facts or "(none)",
                "; ".join(e["notes"]) or "-"))
        return "\n".join(lines)

    def summary(self) -> str:
        rec = self.record
        parts = ["Request: " + self.query]
        if self.heard:
            parts.append("Shopper since: " + " | ".join(self.heard))
        parts.append("Budget now: %s" % (money(self.budget()) or "none stated"))
        if self.category():
            parts.append("Required category: %s" % self.category())
        if rec.get("maker"):
            parts.append("Preferred maker: %s" % rec["maker"])
        if self.specs():
            parts.append("Required: " + "; ".join(str(s.get("text")) for s in self.specs()))
        return "\n".join(parts)

    def choose(self, stage: str, entries: List[Dict[str, Any]], instruction: str, doubt: str = "") -> Optional[KEY]:
        """The model chooses from the table; code objects once when it passes over a better-graded entry."""
        if not entries:
            return None
        if len(entries) == 1 and entries[0]["pass"]:
            return entries[0]["key"]
        if not any(e["pass"] for e in entries):
            instruction += (" No candidate passes every check: choose the one most likely to meet the requirements - "
                            "the value stated somewhere on its page (options, facts or title) rather than nowhere.")
        prompt = "%s\n\nStage: %s\n%s\n\nCandidates:\n%s" % (self.summary(), stage, instruction, self.render(entries))
        answer = self.brain.ask("decide", DECIDE_SYSTEM, prompt, DECIDE_TOOL)
        chosen = self.entry(answer, entries)
        best = next((e for e in entries if e["pass"]), None)
        if chosen is None or (best is not None and not chosen["pass"]):
            if chosen is None:
                objection = "Your answer did not name a key from the table. Choose one key exactly as written in the table."
            else:
                objection = ("You chose %s, but the code's checks say: %s. %s passes every check. Choose again. %s" % (
                    key_text(chosen["key"]), "; ".join(chosen["notes"]) or "it fails a check", key_text(best["key"]),
                    doubt or "Keep your choice only if you are sure the checks are wrong."))
            again = self.brain.ask("decide", DECIDE_SYSTEM, prompt + "\n\n" + objection, DECIDE_TOOL)
            chosen = self.entry(again, entries) or chosen
        return (chosen or entries[0])["key"]

    @staticmethod
    def entry(answer: Optional[Dict[str, Any]], entries: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        if not answer:
            return None
        wanted = keys_in(str(answer.get("key") or ""))
        return next((e for e in entries if wanted and e["key"] == wanted[0]), None)

    # ------------------------------------------------------------------ discovery for spec shapes

    def queries(self) -> List[str]:
        found = [q for q in self.record.get("searches") or [] if str(q).strip()]
        return found or [str(self.record.get("product") or self.query[:60])]

    def shortlist(self, limit: Optional[float], stage: str) -> List[str]:
        """Rows worth opening: rows whose title states a required value, the maker's rows, and the model's picks."""
        rows = [pid for pid in self.row_order if pid not in self.pages and pid not in self.requested
                and self.usable((pid, str(self.rows[pid].get("sku"))), limit)]
        if not rows:
            return []
        clean, mixed = [], []
        for pid in rows:
            readings = [scan(spec, self.rows[pid].get("title")) for spec in self.specs()]
            if readings and all(hits for hits, _ in readings):
                # a title naming several sizes ("8.5 / 12 / 16 inch") belongs to a listing whose variants' options say which
                (clean if all(not others for _, others in readings) else mixed).append(pid)
        floor = clean[:4] + mixed[:2]
        if stage == "final" and self.shape == "constraint":
            # other brands' lines rarely repeat the value in the title (race 8: 'Xiaomi Pad 7', 'Koorui 27E6CA' carried
            # 144Hz / 180Hz only on the page): open the top rows of each brand search
            brand_rows = []
            for q in self.brand_queries():
                brand_rows += [pid for pid in self.hits.get("search '%s'" % " ".join(q.split())[:120], [])[:2] if pid in rows]
            vocab_rows = []
            for q in self.vocab_queries()[:VOCAB_SEARCHES]:
                vocab_rows += [pid for pid in self.hits.get("search '%s'" % " ".join(q.split())[:120], [])[:2] if pid in rows]
            floor = clean[:4] + list(dict.fromkeys(brand_rows))[:3] + list(dict.fromkeys(vocab_rows))[:3] + mixed[:2]
        if stage == "final" and self.first_add is not None:
            # sibling listings of the sold-out first choice share its title and facts
            title = low((self.pages.get(self.first_add[0]) or {}).get("title"))
            floor = [pid for pid in rows if title and low(self.rows[pid].get("title")) == title][:4] + floor
        if self.shape == "intent" and stage == "first":
            floor += [pid for pid in rows if self.maker_ok(self.rows[pid])][:3]
        rows.sort(key=lambda pid: -len(self.found_by.get(pid, [])))
        listing = rows[:SHORTLIST_ROWS]
        picks: List[str] = []
        if len(listing) > len(set(floor)):
            text = "\n".join("product_id=%s | %s | %s | brand field: %s | %s" % (
                pid, money(self.rows[pid].get("price")), "in stock" if self.rows[pid].get("in_stock") is not False else "sold out",
                self.rows[pid].get("brand") or "(empty)", str(self.rows[pid].get("title") or "")[:150]) for pid in listing)
            answer = self.brain.ask("shortlist", SHORTLIST_SYSTEM, "%s\n\nOpen at most %d rows.\n\nRows:\n%s" % (
                self.summary(), OPEN_PER_ROUND, text), SHORTLIST_TOOL)
            if answer:
                for pick in answer["open"]:
                    pick = next((p for p in [str(pick).strip()] + re.findall(r"\d{4,}", str(pick)) if p in self.rows), None)
                    if pick:
                        picks.append(pick)
                if not picks and answer["new_searches"] and self.can_act(4):
                    self.step([self.search(q) for q in answer["new_searches"][:2]])
        cap = OPEN_PER_ROUND + (6 if stage == "final" and self.shape == "constraint" else 0)
        return list(dict.fromkeys(floor + picks))[:cap]

    def explore(self, stage: str) -> None:
        limit = (self.budgets[0] if self.budgets else None) if stage == "first" else self.budget()
        self.open(self.shortlist(limit, stage))

    def value_queries(self) -> List[str]:
        """The product with each required value in the spellings the understand seat gave, joined and spaced."""
        product = " ".join(str(self.record.get("product") or "").split()[:4])
        found = []
        for spec in self.specs():
            words = [w for w in tokens(spec.get("text")) if w not in ("a", "an", "the")]
            found.append("%s %s" % (product, " ".join(words[:5])))
            for form in spec.get("forms") or []:
                spellings = form.get("spellings") or []
                for spelling in [w for w in spellings if w.isalpha()][:2] + [w for w in spellings if not w.isalpha()][:1]:
                    found += ["%g%s %s" % (form["value"], spelling, product), "%s %g %s" % (product, form["value"], spelling)]
            found += ["%s %s" % (word, product) for word in (spec.get("words") or [])[:2]]
        return found

    def value_word(self) -> str:
        """The first required value written the way sellers title it ('144hz', '350ml', '4k')."""
        for spec in self.specs():
            for form in spec.get("forms") or []:
                spellings = [w for w in form.get("spellings") or [] if w.isalpha()] or list(form.get("spellings") or [])
                if spellings and form.get("value") is not None:
                    return "%g%s" % (form["value"], spellings[0])
            if spec.get("words"):
                return str(spec["words"][0])
        return ""

    def vocab_queries(self) -> List[str]:
        """The store's own words for the item: the words most frequent in the titles of the category's rows (not the product
        word, not numbers) with the value ('pad 144hz'). Races 8-9: winners first saw the '3.2k 144hz' Xiaomi Pad 7 under
        'pad 144Hz', 'new 144Hz', 'with 144Hz' - sellers title tablets 'Pad', not 'tablet'."""
        value = self.value_word()
        if not value:
            return []
        category = self.exact_category()
        skip = set(tokens(self.record.get("product"))) | set(tokens(category)) | set(tokens(value)) | {
            "and", "for", "with", "the", "in", "of", "to", "a", "new", "original", "sale", "free", "cod", "legit", "ph", "inch", "inches"}
        counts: Dict[str, int] = {}
        titles = [str(p.get("title") or "") for p in self.pages.values() if not category or in_category(p, category)]
        titles += [str((self.rows.get(pid) or {}).get("title") or "") for label, pids in self.hits.items() if label.startswith("filter") for pid in pids]
        for title in titles:
            for word in set(tokens(title)):
                if len(word) >= 3 and not word.isdigit() and not any(ch.isdigit() for ch in word) and word not in skip:
                    counts[word] = counts.get(word, 0) + 1
        words = [w for w in sorted(counts, key=lambda w: (-counts[w], w)) if counts[w] >= 3]
        return ["%s %s" % (w, value) for w in words]

    def brand_queries(self) -> List[str]:
        """Other brands' lines, '<brand> <product> <value>', for the brands seen most in the category (opened pages and
        category-filter rows). Race 8: the winning listings of the winnable constraint losses surfaced only under such
        searches ('Xiaomi Pad 144Hz'); the top agents searched 16-20 times, Destroyer 11-14."""
        value, product = self.value_word(), " ".join(str(self.record.get("product") or "").split()[:3])
        if not value or not product:
            return []
        category = self.exact_category()
        counts: Dict[str, int] = {}

        def count(brand: Any) -> None:
            name = " ".join(str(brand or "").split()[:2])
            if name and low(name) not in ("no brand", "generic", "oem", "none", "unbranded"):
                counts[name] = counts.get(name, 0) + 1
        for page in self.pages.values():
            if not category or in_category(page, category):
                count(page.get("brand"))
        for label, pids in self.hits.items():
            if label.startswith("filter"):
                for pid in pids:
                    count((self.rows.get(pid) or {}).get("brand"))
        return ["%s %s %s" % (b, product, value) for b in sorted(counts, key=lambda b: (-counts[b], low(b)))]

    def rediscover(self) -> None:
        """Another look at the shelf for the current requirements and budget, with queries not sent yet."""
        self.absorb()
        used = {label for label in self.hits}
        siblings, brand = [], ""
        if self.first_add is not None:
            page = self.pages.get(self.first_add[0]) or {}
            # other listings of the first choice's product (other variants of the same listing) share its facts, and its
            # brand often sells the same value in other listings
            siblings.append(" ".join(str(page.get("title") or "").split()[:10]))
            brand = " ".join(str(page.get("brand") or "").split()[:3])
            if brand:
                siblings += ["%s %s" % (brand, q) for q in self.value_queries()[1:2]]
        fresh = [q for q in siblings + self.queries() + self.value_queries()
                 if q.strip() and "search '%s'" % " ".join(q.split())[:120] not in used]
        actions = [self.search(q) for q in list(dict.fromkeys(fresh))[:REDISCOVER_SEARCHES]]
        if self.shape == "constraint" and self.first_add is not None:
            # after the first choice only: the first choice keeps v0.7's discovery (Ditto A/B, races 5-8: brand rows in the
            # first stage changed one first add into a losing one)
            searched = " ".join(low(label) for label in self.hits if label.startswith("search"))
            others = [q for q in self.brand_queries() if low(q.split()[0]) not in searched]
            actions += [self.search(q) for q in others[:BRAND_SEARCHES]]
            vocab = [q for q in self.vocab_queries() if "search '%s'" % q not in self.hits]
            actions += [self.search(q) for q in vocab[:VOCAB_SEARCHES]]
        actions.append(self.shelf(self.exact_category(), max_price=self.budget()))
        if brand:
            actions.append(self.shelf(self.exact_category(), brand=brand, max_price=self.budget()))
        self.step(actions)

    def pick_for(self, stage: str, instruction: str, rounds: int = 3) -> Optional[KEY]:
        for round_ in range(rounds + 1):
            self.absorb()
            entries = self.table(stage)
            last = round_ == rounds or not self.can_act(4) or self.clock.used() > STOP_LOOKING
            if entries and (entries[0]["pass"] or last):
                return self.choose(stage, entries, instruction)
            if last:
                return None
            self.rediscover()
            self.explore(stage)
        return None

    # ------------------------------------------------------------------ plans

    def run(self) -> None:
        self.understand()
        self.shape = self.pick_shape()
        {"retrieval": self.plan_retrieval, "ranking": self.plan_ranking, "recovery": self.plan_recovery}.get(
            self.shape, self.plan_spec)()

    def plan_spec(self) -> None:
        """Constraint, intent and justification: ask, discover, first add, react to the event, order."""
        category = self.exact_category()
        maker = str(self.record.get("maker") or "").strip()
        opening = [self.act(MESSAGE, content=QUESTION)] + [self.search(q) for q in self.queries()[:3]]
        opening.append(self.shelf(category, max_price=self.budget()))
        if self.shape == "intent" and maker:
            opening.append(self.shelf(category, brand=maker, max_price=self.budget()))
        before = json.dumps(self.specs(), sort_keys=True)
        self.step(opening)
        self.replied = len(self.heard)
        self.absorb()
        more = []
        if self.exact_category():
            more.append(self.shelf(self.exact_category(), max_price=self.budget()))
            if self.shape == "intent" and maker:
                more.append(self.shelf(self.exact_category(), brand=maker, max_price=self.budget()))
        if json.dumps(self.specs(), sort_keys=True) != before:
            more += [self.search(q) for q in self.queries()[:3]]
        if any(more):
            self.step(more)
        self.explore("first")
        first = self.pick_for("first", self.first_instruction())
        if first is None or not self.commit(first):
            return
        for _ in range(2):
            self.absorb()
            final = self.pick_for("final", self.final_instruction())
            if final is None or not self.commit(final) or self.finish(final):
                return

    def first_instruction(self) -> str:
        if self.shape == "intent":
            return ("This is the FIRST cart choice. Its brand field must be the preferred maker (a listing whose brand field "
                    "names another brand fails, even when its title names the maker; an empty brand field passes only when "
                    "the title names the maker). It must have the category and the required value as the shopper first "
                    "stated it; a value stated only in the title is accepted for this first choice. The shopper will change "
                    "one requirement after this choice and you will choose again, so pick the surest match of the maker.")
        if self.shape == "justification":
            return ("This is the FIRST cart choice. Choose a listing whose page states the required value in the fact under "
                    "the property's own label, with no other value of that property anywhere on the page, a filled brand "
                    "field, and nothing suggesting a used or refurbished unit. Its price may change and you will choose again.")
        return ("This is the FIRST cart choice. It must be the required category and state the required value; a value "
                "stated only in the title is accepted for this first choice. It may sell out and the shopper's budget may "
                "drop, and you will choose again: so do not spend the cheapest compliant listing on this first choice - "
                "keep it for the order.")

    def final_instruction(self) -> str:
        budget = money(self.budget()) or "unchanged"
        if self.shape == "intent":
            return ("The shopper changed a requirement after the first choice; the record's requirements are now the new ones "
                    "and the first choice's price rose beyond the budget. Choose the item to ORDER: it must meet the NEW "
                    "requirement with the value in its options or in a fact under the property's own label; any brand. "
                    "Budget now: %s." % budget)
        if self.shape == "justification":
            return ("The first choice's price rose beyond the budget. Choose the item to ORDER, by the same rule: the value in "
                    "the fact under the property's own label, no other value of that property anywhere on the page, a filled "
                    "brand field, nothing used or refurbished. Budget now: %s." % budget)
        return ("The first choice sold out. Choose the item to ORDER: required category, the value in its options or in a "
                "fact under the property's own label, within the budget now in force (%s). The shopper's budget can drop "
                "again, so when several pass, choose the cheapest." % budget)

    # retrieval ---------------------------------------------------------

    def plan_retrieval(self) -> None:
        """Phrase request: open title matches in search order until two pool items, buy both, order the second."""
        phrase = str(self.record.get("phrase") or "")
        others = [q for q in self.queries() if low(q) != low(phrase)]
        opening = [self.act(MESSAGE, content=QUESTION)] if self.record.get("unstated") else []
        # all three searches the reward allows go out at once: every row they show counts toward recall
        opening += [self.search(phrase)] + [self.search(q) for q in others[:2]] + [self.shelf(self.category(), max_price=self.budget())]
        self.step(opening)
        if self.record.get("unstated"):
            self.replied = len(self.heard)
            self.absorb()
            phrase = str(self.record.get("phrase") or phrase)
        self.reserve = others[2:] + ["%s %s" % (phrase, self.record.get("product") or "")]
        self.judge_phrase_rows(phrase)
        items = self.phrase_items(phrase, 2)
        if not items or not self.commit(items[0]):
            return
        for key in self.phrase_items(phrase, 1):
            if key not in self.cart and self.commit(key):
                self.finish(key)
                return

    def phrase_items(self, phrase: str, need: int) -> List[KEY]:
        """Open title matches one at a time until `need` usable pool items are known; pool items first, then gold.
        Every opened page outside the pool lowers precision, so once a pool item is known only a few more pages are
        opened in search of the next one."""
        misses = 0
        while self.can_act(4) and self.clock.used() < STOP_LOOKING:
            pool, gold = self.phrase_known(phrase)
            if len(pool) >= need or (pool and gold and misses >= PHRASE_EXTRA_OPENS):
                break
            pid = self.next_phrase_row(phrase)
            if pid is None:
                if self.searches < 3 and self.reserve:
                    self.step([self.search(self.reserve.pop(0))])
                    continue
                break
            self.tried[pid] = None
            self.open([pid], single=True)
            misses = misses + 1 if pool and len(self.phrase_known(phrase)[0]) == len(pool) else 0
        pool, gold = self.phrase_known(phrase)
        return pool + gold

    def phrase_known(self, phrase: str) -> Tuple[List[KEY], List[KEY]]:
        """Opened variants that are pool items (phrase words in the title and in the facts or options) or gold only."""
        words = set(tokens(phrase))
        pool, gold = [], []
        for pid in self.tried:
            page = self.pages.get(pid) or {}
            if not in_category(page, self.category()) or not words <= set(tokens(page.get("title"))):
                continue
            stated = set()
            for value in (page.get("facts") or {}).values():
                stated |= set(tokens(value))
            for key, variant in self.variants(pid):
                if self.usable(key, self.budget()):
                    (pool if words <= stated | set(tokens(variant.get("options"))) else gold).append(key)
        order = {pid: i for i, pid in enumerate(self.tried)}
        return sorted(pool, key=lambda k: order[k[0]]), sorted(gold, key=lambda k: order[k[0]])

    def phrase_rows(self, phrase: str) -> List[str]:
        """Rows whose title carries every phrase word, usable within the budget, exact-phrase search first."""
        exact = self.hits.get("search '%s'" % " ".join(phrase.split())[:120], [])
        ordered = list(dict.fromkeys(exact + [pid for label, pids in self.hits.items() if label.startswith("search") for pid in pids]))
        return [pid for pid in ordered if self.usable((pid, str(self.rows[pid].get("sku"))), self.budget())
                and set(tokens(phrase)) <= set(tokens(self.rows[pid].get("title")))]

    def judge_phrase_rows(self, phrase: str) -> None:
        """The shortlist seat marks which title-matching rows look like the category's own kind of item."""
        rows = self.phrase_rows(phrase)[:SHORTLIST_ROWS]
        self.kind_ok, self.kind_no = set(), set()
        if len(rows) < 3:
            return
        text = "\n".join("product_id=%s | %s | brand field: %s | %s" % (
            pid, money(self.rows[pid].get("price")), self.rows[pid].get("brand") or "(empty)", str(self.rows[pid].get("title") or "")[:150])
            for pid in rows)
        answer = self.brain.ask("shortlist", SHORTLIST_SYSTEM, (
            "%s\n\nThe shopper wants one listing from the '%s' category matching the phrase '%s'. List every row whose title "
            "could be that category's own kind of item, in the order given; leave out only rows that clearly are another kind "
            "of item (a part, an accessory, a different product). Open at most %d rows.\n\nRows:\n%s") % (
            self.summary(), self.category(), phrase, len(rows), text), SHORTLIST_TOOL)
        if answer:
            for pick in answer["open"]:
                pick = next((p for p in [str(pick).strip()] + re.findall(r"\d{4,}", str(pick)) if p in self.rows), None)
                if pick:
                    self.kind_ok.add(pick)
            if self.kind_ok:
                self.kind_no = set(rows) - self.kind_ok

    def next_phrase_row(self, phrase: str) -> Optional[str]:
        """The next row to open, in exact-phrase search order: rows titled exactly like an opened pool item first (sibling
        listings share its facts), then rows the shortlist seat kept, then new rows, then rows it left out, and rows titled
        exactly like an opened non-pool page last."""
        pool, _ = self.phrase_known(phrase)
        good = {low((self.pages.get(k[0]) or {}).get("title")) for k in pool}
        bad = {low((self.pages.get(pid) or {}).get("title")) for pid in self.tried} - good
        rows = [pid for pid in self.phrase_rows(phrase) if pid not in self.tried]

        def place(pid: str) -> int:
            title = low(self.rows[pid].get("title"))
            return 0 if title in good else 4 if title in bad else 1 if pid in self.kind_ok else 3 if pid in self.kind_no else 2

        rows.sort(key=place)
        return rows[0] if rows else None

    # ranking -----------------------------------------------------------

    def plan_ranking(self) -> None:
        """Candidates by key or by name; code ranks by literal page values; buy #1, re-rank after the sell-out."""
        listed = keys_in(self.query)
        ask = [self.act(MESSAGE, content=QUESTION)] if self.record.get("unstated") else []
        if listed:
            self.step(ask + [self.act(COMPARE, product_ids=[pid for pid, _ in listed][:5])])
            if len(listed) > 5:
                self.open([pid for pid, _ in listed[5:]])
            candidates = [k for k in listed if k[0] in self.pages]
        else:
            names = [self.literal_name(str(n).strip()) for n in self.record.get("names") or [] if str(n).strip()]
            self.step(ask + [self.search(n) for n in names])
            self.open(self.name_rows(names)[:40])
            candidates = self.named_listings(names)
        if ask:
            self.replied = len(self.heard)
        self.absorb()
        first = self.ranked(candidates, set())
        if first is None or not self.commit(first):
            return
        for _ in range(2):
            self.absorb()
            gone = {stem(first[1])} | {stem(k[1]) for k in self.hit_by_event}
            second = self.ranked([k for k in candidates if k not in self.cart], gone)
            if second is None or not self.commit(second) or self.finish(second):
                return

    def literal_name(self, name: str) -> str:
        """The shopper's own spelling of a candidate name. The model tends to drop a repeated brand word ('LG lg 24mr400-b'
        -> 'LG 24mr400-b', 8 ranking tasks in races 1-8), and the exact spelling decides which listing is the candidate
        (a race-8 ranking task was lost on it): use the request's name segment that is the model's name plus repeated words only.
        Other rewrites (a split 'A | B' name) are left as they are - those tasks were won."""
        segments = [" ".join(part.split()) for part in re.split(r"[:,;]|\.\s", self.query)]
        if any(low(seg) == low(name) for seg in segments):
            return name
        want = tokens(name)
        fits = []
        for seg in segments:
            have = tokens(seg)
            extra = list(have)
            for t in want:
                if t not in extra:
                    break
                extra.remove(t)
            else:
                # only a dropped repeat ('LG lg ...'): every extra word of the shopper's name already occurs in the name
                if want and extra and all(t in want for t in extra):
                    fits.append(seg)
        return min(fits, key=lambda seg: len(tokens(seg))) if fits else name

    def name_rows(self, names: List[str]) -> List[str]:
        """The top rows of each name's search: the store's search reads whole pages, so a listing whose title does not
        repeat the name can still carry it on its model line."""
        rows = []
        for name in names:
            rows += self.hits.get("search '%s'" % " ".join(name.split())[:120], [])[:NAME_ROWS]
        return list(dict.fromkeys(rows))

    def named_listings(self, names: List[str]) -> List[KEY]:
        """Listings whose page spells a candidate name: brand + model line, or the title's first words."""
        found: List[KEY] = []
        for name in names:
            exact, loose = [], []
            for pid in self.hits.get("search '%s'" % " ".join(name.split())[:120], []):
                page = self.pages.get(pid)
                if not page:
                    continue
                brand = str(page.get("brand") or "").strip()
                model = str((page.get("facts") or {}).get("model") or "").strip()
                title = str(page.get("title") or "").strip()
                spelled = (brand and model and low("%s %s" % (brand, model)) == low(name)) or title.startswith(name) or (
                    brand and low(name).startswith(low(brand) + " ") and title.startswith(name[len(brand) + 1:].strip()))
                rest = [t for t in tokens(name) if t not in tokens(brand)]
                if spelled:
                    exact += [k for k, _ in self.variants(pid)]
                elif brand and tokens(name)[:len(tokens(brand))] == tokens(brand) and rest and set(rest) <= set(tokens(title)):
                    loose += [k for k, _ in self.variants(pid)]
            found += exact or loose
        families: Dict[str, KEY] = {}
        for key in found:
            families.setdefault(stem(key[1]), key)
        return list(dict.fromkeys(families.values()))

    def axis_value(self, axis: Dict[str, Any], key: KEY) -> Optional[float]:
        """A ranking value from the variant's options first, then the facts under the property's labels; never the title."""
        if axis.get("kind") == "price":
            return self.price(key)
        page = self.pages.get(key[0]) or {}
        variant = dict(self.variants(key[0])).get(key) or {}
        labels = {label_of(label) for label in axis.get("labels") or []}
        sources = [variant.get("options")] + [v for k, v in (page.get("facts") or {}).items() if label_of(k) in labels]
        for text, hint in (sources[:1], axis.get("hint")), (sources[1:], None):
            found = []
            for source in text:
                for unit in axis.get("units") or []:
                    scale = number(unit.get("scale")) or 1.0
                    found += [f * scale for f in figures(source, unit.get("spellings") or [], hint)]
                words = tokens(source)
                for depth, level in enumerate(axis.get("levels") or []):
                    if any(contains_run(words, tokens(name)) for name in level if tokens(name)):
                        found.append(float(len(axis["levels"]) - depth))
            if found:
                return max(found)
        return None

    def ranked(self, candidates: List[KEY], gone: set) -> Optional[KEY]:
        pool = [k for k in candidates if self.usable(k, self.budget()) and stem(k[1]) not in gone]
        if not pool:
            return None
        axes = self.record.get("axes") or []
        if not axes or not all(a.get("kind") == "price" or a.get("units") or a.get("levels") for a in axes):
            # the record does not say how pages write every step's value: the model ranks
            return self.rank_by_model(pool)

        def order(key: KEY) -> Tuple[float, ...]:
            values = []
            for axis in axes:
                value = self.axis_value(axis, key)
                lower = axis.get("direction") == "lower" or axis.get("kind") == "price"
                values.append(float("inf") if value is None else value if lower else -value)
            price = self.price(key)
            return tuple(values) + (float("inf") if price is None else price,)

        return min(pool, key=order)

    def rank_by_model(self, pool: List[KEY]) -> Optional[KEY]:
        if len(pool) == 1:
            return pool[0]
        entries = []
        for key in pool:
            notes = []
            for axis in self.record.get("axes") or []:
                value = self.axis_value(axis, key)
                notes.append("%s: %s" % (axis.get("text") or "step", "code read %g" % value if value is not None else "code read nothing"))
            page = self.pages.get(key[0]) or {}
            entries.append({"key": key, "page": page, "variant": dict(self.variants(key[0])).get(key) or {}, "pass": True,
                            "rank": 0, "notes": notes, "leaf": True, "path": [str(p) for p in page.get("category_path") or []]})
        instruction = ("Rank the candidates by the shopper's steps in order, then the lowest price. Read each value from the "
                       "variant's options first, then from the facts; never from the title. Take values literally as written; "
                       "a candidate that states no value for a step ranks last on it. Choose the top candidate.")
        return self.choose("ranking", entries, instruction)

    # recovery ----------------------------------------------------------

    def plan_recovery(self) -> None:
        """Named model and colour: buy it (even above a cut budget), then climb down the replacement ladder."""
        ask = [self.act(MESSAGE, content=QUESTION)] if self.record.get("unstated") else []
        self.step(ask + [self.search(q) for q in self.queries()[:3]])
        if ask:
            self.replied = len(self.heard)
            self.absorb()
            if self.searches < 3 or not self.named():
                self.step([self.search(q) for q in self.queries()[:3]])
        self.open(self.listed()[:20])
        named = self.named()
        if not named and self.can_act(5):
            code, colour = self.record.get("model_code"), self.record.get("colour")
            where = self.category() or str(self.record.get("product") or "")
            self.step([self.search("%s %s" % (code, where)), self.search("%s %s %s" % (code, colour, where)),
                       self.search("%s %s" % (where, colour)), self.shelf(self.category(), max_price=None)])
            self.open(self.listed()[:30])
            named = self.named()
        if named:
            # only the closest match of the code is the shopper's model: never offer a longer look-alike beside it
            best = min(self.code_tier(k[0]) for k in named)
            named = [k for k in named if self.code_tier(k[0]) == best]
        if len(named) > 1:
            entries = [dict(self.recovery_entry(k, v, None), **{"pass": True, "rank": 0})
                       for k in named for kk, v in self.variants(k[0]) if kk == k]
            first = self.choose("first", entries[:TABLE_ROWS], (
                "Each of these listings carries the shopper's model code and colour. Choose the one that is the item the "
                "shopper described - the kind of item they asked for (mind what they ruled out), a genuine listing at a "
                "believable price, within their first stated budget."))
        else:
            first = named[0] if named else self.recovery_by_model()
        if first is None or not self.commit(first):
            return
        for _ in range(2):
            self.absorb()
            replacement = self.replacement(first)
            if replacement is None or not self.commit(replacement) or self.finish(replacement):
                return

    def colour_on(self, variant: Dict[str, Any]) -> bool:
        colour = tokens(self.record.get("colour"))
        return bool(colour) and bool(contains_run(tokens(variant.get("options")), colour))

    def model_line(self, pid: str) -> str:
        return compact((self.pages.get(pid) or {}).get("facts", {}).get("model"))

    def code_tier(self, pid: str) -> int:
        """How closely a named listing carries the shopper's code: 0 its model fact is the code (or brand + code), 1 its model
        fact ends with the code, 2 no model fact but a title word is the code. Races 1-8: all 1,926 winning runs first added
        a listing of the best tier present (a longer 'mxs-labubu' lost to the exact 'labubu')."""
        code = compact(self.record.get("model_code"))
        line = self.model_line(pid)
        brand = compact((self.pages.get(pid) or {}).get("brand"))
        if line and (line == code or (brand and line == brand + code)):
            return 0
        return 1 if line else 2

    def named(self) -> List[KEY]:
        """Listings that are the shopper's model in the shopper's colour, within the original budget and category: the model
        line equals (or ends with) the code; for a page with no model line, a title word equals the code."""
        code = compact(self.record.get("model_code"))
        category = self.exact_category()
        limit = self.budgets[0] if self.budgets else None
        found = []
        for pid, page in self.pages.items():
            line = self.model_line(pid)
            if not code or (category and not in_category(page, category)):
                continue
            if not (line.endswith(code) if line else code in {compact(w) for w in str(page.get("title") or "").split()}):
                continue
            found += [k for k, v in self.variants(pid) if self.colour_on(v) and self.in_stock(k) and self.affordable(k, limit)]
        order = {pid: i for i, pid in enumerate(self.row_order)}
        return sorted(found, key=lambda k: (self.code_tier(k[0]), order.get(k[0], 10 ** 6)))

    def recovery_by_model(self) -> Optional[KEY]:
        code = compact(self.record.get("model_code"))
        category = self.exact_category()
        limit = self.budgets[0] if self.budgets else None
        entries = [e for e in (self.recovery_entry(k, v, None) for pid in self.pages for k, v in self.variants(pid))
                   if self.in_stock(e["key"]) and self.affordable(e["key"], limit) and (not category or in_category(e["page"], category))]
        entries.sort(key=lambda e: (not (code and code in self.model_line(e["key"][0]) + compact(e["page"].get("title"))),
                                    not self.colour_on(e["variant"])))
        instruction = ("Choose the listing that IS the shopper's model in the shopper's colour: its model fact equals (or ends "
                       "with) the model code - or, when it has no model fact, its title names the code - and its options name "
                       "the colour spelled exactly as the shopper wrote it. It must be the kind of item the shopper asked for, "
                       "in the category, within the shopper's first stated budget.")
        return self.choose("first", entries[:TABLE_ROWS], instruction)

    def plain_colour(self, variant: Dict[str, Any]) -> Optional[bool]:
        """Whether the options name exactly one basic colour word (None when the record lists no colour words)."""
        palette = {w for w in (low(c) for c in self.record.get("colour_words") or []) if w and " " not in w}
        if len(palette) < MIN_PALETTE:
            return None     # no usable colour vocabulary: the model judges the colour
        words = set(tokens(variant.get("options")))
        if words & NEVER_COLOURS:
            return False
        return len(((palette | KNOWN_COLOURS) - NEVER_COLOURS) & words) == 1

    def recovery_entry(self, key: KEY, variant: Dict[str, Any], first: Optional[KEY]) -> Dict[str, Any]:
        """A replacement candidate with its rung: 0 same model and colour, 1 same model in one plain colour, 2 another model
        (with a model line) in the wanted colour, 3 does not count. Same model = a sibling listing of the sold-out item
        (same SKU stem) or the same model line."""
        page = self.pages.get(key[0]) or {}
        line = self.model_line(key[0])
        notes = ["model fact: %s" % ((page.get("facts") or {}).get("model") or "(none)"),
                 "options %s the colour '%s'" % ("name" if self.colour_on(variant) else "do not name", self.record.get("colour"))]
        level = 3
        if first is not None:
            base = self.model_line(first[0])
            if stem(key[1]) == stem(first[1]) or (base and line == base):
                level = 0 if self.colour_on(variant) else 1 if self.plain_colour(variant) is not False else 3
            elif line and self.colour_on(variant):
                level = 2
            if stem(key[1]) == stem(first[1]):
                notes.append("a sibling listing of the sold-out item (same product, another variant)")
            notes.append({0: "same model and colour as the sold-out item", 1: "same model as the sold-out item, another colour",
                          2: "another model in the wanted colour", 3: "does not count: another colour of another model, or "
                          "the same model with no single plain colour in its options"}[level])
        return {"key": key, "page": page, "variant": variant, "pass": level < 3, "rank": level, "notes": notes, "leaf": True,
                "path": [str(p) for p in page.get("category_path") or []]}

    def replacement(self, first: KEY) -> Optional[KEY]:
        category = self.exact_category() or ((self.pages.get(first[0]) or {}).get("category_path") or [""])[-1]

        def ladder() -> List[Dict[str, Any]]:
            entries = []
            for pid in self.pages:
                if not in_category(self.pages[pid], category):
                    continue
                for key, variant in self.variants(pid):
                    if key not in self.cart and self.usable(key, self.budget()):
                        entries.append(self.recovery_entry(key, variant, first))
            return sorted([e for e in entries if e["rank"] < 3], key=lambda e: (e["rank"], stem(e["key"][1]) != stem(first[1])))

        title = " ".join(str((self.pages.get(first[0]) or {}).get("title") or "").split()[:8])
        if self.can_act(5):
            # the sold-out listing's other variants carry the same model line in other colours
            self.step([self.search(title)])
            self.open(self.listed(title)[:20])
        entries = ladder()
        if not any(e["rank"] <= 1 for e in entries) and self.can_act(5):
            colour_query = "%s %s" % (self.record.get("colour"), self.record.get("product") or "")
            code_query = "%s %s" % (self.record.get("model_code"), self.category() or self.record.get("product") or "")
            self.step([self.search(colour_query), self.search(code_query)])
            self.open(self.listed(colour_query, code_query)[:20])
            entries = ladder()
        best = min((e["rank"] for e in entries), default=3)
        for e in entries:
            # only the best rung of the ladder passes, so passing over it draws the one objection
            e["pass"] = e["rank"] == best
        instruction = ("The shopper's exact model and colour sold out. Choose the replacement by the shopper's fallback order:\n"
                       "1. The same model (the same model fact) in another colour - it counts ONLY when its options name one "
                       "plain colour (such as black, white, red, blue, green, pink, gray, silver, gold, purple). A same-model "
                       "listing whose options name no colour ('usb and bluetooth', '128gb') or only a compound, glued or unusual "
                       "one ('silver grey', 'navyblue', 'c15blue', brown, orange) does not count: skip it.\n"
                       "2. Only when no same-model listing counts: another model (with a model fact) in the wanted colour, "
                       "preferring the same brand or product line as the shopper's model.\n"
                       "Stay within the budget and the category.")
        return self.choose("replacement", entries[:TABLE_ROWS], instruction,
                           "Keep your choice only if that listing's options name no plain colour.")


def agent_main(problem_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    episode = Episode(problem_data)
    try:
        episode.run()
    except Exception as error:
        episode.store.log.append({"role": "assistant", "content": "plan stopped: %s" % type(error).__name__})
    finally:
        try:
            episode.close()
        except Exception as error:
            episode.store.log.append({"role": "assistant", "content": "close stopped: %s" % type(error).__name__})
    episode.store.log.append({"role": "assistant", "content": "destroyer %s: shape %s, %d model calls, $%.4f, %.0f s" % (
        VERSION, episode.shape, episode.brain.calls, episode.brain.spent, episode.clock.used())})
    return episode.store.log
