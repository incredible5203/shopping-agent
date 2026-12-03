"""ORO shopping agent, v42.

Code drives the store; language models fill structured roles:
  record   - the shopper's conditions, rewritten in full after every message
  scout    - which search rows deserve a full read
  copy     - what each opened page states for each condition, verbatim, per place
  decide   - assess candidates on an annotated evidence table, rank, choose, claim
  quick    - a short pick when the decider is silent
  cite     - justification claims for the order
  names    - which listing is each option the shopper named
  lines    - which listings' model lines spell a named code
  spell    - search words for a model code written another way
  weigh    - the two wished things a request doubts it can have together
  confirm  - the sentence that confirms a requirement the shopper changed
  attribute - which property a second hidden requirement most plausibly concerns
  same     - which wordings on the pages state a required value in another form
Every answer from a model is cross-examined by code before it is acted on.
The decider's choice is then settled by code against the whole page: each figure stated once, in the shopper's unit.
"""
from __future__ import annotations

import json
import re
from os import getenv
from queue import Empty, Queue
from threading import Event, Lock, Thread
from time import monotonic
from typing import Any, Dict, List, Optional, Tuple

from src.agent.proxy_client import ProxyClient

# ----------------------------------------------------------------------------------------------- tools
T_SEARCH, T_FILTER, T_VIEW, T_COMPARE = "search", "filter", "view", "compare"
T_STOCK, T_CART_LOOK = "inspect_stock", "inspect_cart"
T_ADD, T_REMOVE, T_MESSAGE, T_ORDER = "add_to_cart", "remove_from_cart", "message", "place_test_order"

# ----------------------------------------------------------------------------------------------- roles
R_RECORD, R_SCOUT, R_COPY, R_DECIDE, R_QUICK, R_CITE, R_NAMES, R_LINES, R_SPELL = (
    "record", "scout", "copy", "decide", "quick", "cite", "names", "lines", "spell")
R_WEIGH = "weigh"
R_CONFIRM = "confirm"
R_ATTRIBUTE = "attribute"
R_SAME = "same"

GLM = ("z-ai/glm-5.2", "zai-org/GLM-5.2-TEE")
KIMI = ("moonshotai/kimi-k2.6", "moonshotai/Kimi-K2.6-TEE")
ROSTER = (GLM, GLM, KIMI)

#                 max output tokens, seconds to wait, temperature
ROLE_LIMITS = {
    R_RECORD: (2048, 35, 0.0),
    R_SCOUT: (768, 25, 0.0),
    R_COPY: (1792, 50, 0.0),
    R_DECIDE: (2560, 48, 0.0),
    R_QUICK: (384, 20, 0.0),
    R_CITE: (640, 20, 0.0),
    R_NAMES: (640, 25, 0.0),
    R_LINES: (640, 25, 0.0),
    R_SPELL: (256, 15, 0.0),
}
HEDGE_FRACTION = 0.75        # a second model starts when the first has used this share of its wait
MAX_PARALLEL_CALLS = 3
CLIENT_FLOOR_SECONDS = 60

EPISODE_SECONDS = 270
CLOSING_SECONDS = 235
HASTE_SECONDS = 170
EPISODE_SPEND_CAP = 0.12     # dollars of inference per episode before exploring stops

SCOUT_PICKS = 10
MAKER_FILTER_COUNT = 2
MAKER_ROW_COUNT = 3
MODEL_ROW_COUNT = 3
FIGURE_ROW_COUNT = 2
PAGES_PER_COPY = 6
COPIES_IN_PARALLEL = 3
TABLE_LIMIT = 24
VARIANTS_PER_PAGE = 6
REPLACEMENT_READS = 8
FAMILY_PRICE_ROOM = 1.1
THROTTLE_RETRIES = 3
SHELF_PRICE_STEPS = (0.7, 0.45, 0.25, 0.12, 0.85, 0.55, 0.35, 0.18, 0.06, 0.03, 0.95, 0.6)   # shares of the budget for paging a shelf
ROLE_LIMITS[R_WEIGH] = (320, 15, 0.0)
ROLE_LIMITS[R_CONFIRM] = (256, 12, 0.0)
ROLE_LIMITS[R_ATTRIBUTE] = (256, 12, 0.0)
ROLE_LIMITS[R_SAME] = (512, 15, 0.0)
STAND_IN = True                # cart a spare first and keep the only full fit for the order - a variant of the same listing only
STRICT_COLOUR = True           # the equivalence role accepts only another name for the very same colour
NEAR_WORDS = 0                 # words from the titles of the best listings read, each searched with the shopper's values
SHELF_WORDS = 4                # seller words of the shelf tried with the shopper's values, one search each
ABSTAIN = True                 # order nothing and name the closest listing when no listing meets every requirement
ABSTAIN_PAGES = 60             # listings that must have been read before 'nothing fits' is believed
CODE_RANKS = True              # when listings fit every requirement, code picks by the shopper's rule; no decide call
FIND_SAME = True               # ask which page wordings state a required value in another form
PAGES_WANTED = 0               # listings read per task: every in-budget row found is opened up to this many
SECOND_NEED_QUESTIONS = 2    # direct questions about one property each, on a request that names two purposes
TRACE_NOTES = False           # True while developing: the settle step leaves a note in the dialogue
_STORE_CLIENT = ProxyClient(timeout=90, max_retries=1)


# ----------------------------------------------------------------------------------------------- text
_QUOTE_MARKS = str.maketrans({"“": '"', "”": '"', "″": '"', "‘": "'", "’": "'", "′": "'",
                              "–": "-", "—": "-", "\\": None, "​": None, "‌": None, "‍": None,
                              "﻿": None})
_UNICODE_ESCAPE = re.compile(r"\\u([0-9a-f]{4})")
_BRACKETS = re.compile(r"[()\[\]{}\"/【】「」『』（）〈〉《》〔〕]")


def low(text: Any) -> str:
    """Lower-cased with single spaces."""
    return " ".join(str(text).casefold().split())


def normal(text: Any) -> str:
    """low() with escapes decoded and typographic marks made plain."""
    return _UNICODE_ESCAPE.sub(lambda m: chr(int(m.group(1), 16)), low(text)).translate(_QUOTE_MARKS)


def strip_place(quote: Any) -> str:
    """A quote without a leading 'title:' / 'options:' / 'facts:' label."""
    return re.sub(r"^\s*(?:title|options?|facts?)\s*:\s*", "", str(quote or ""), flags=re.I)


def letters(text: Any) -> str:
    """Only letters and digits, joined."""
    return "".join(re.findall(r"[^\W_]+", low(text)))


def word_set(text: Any) -> set:
    text = _BRACKETS.sub(" ", str(text))
    return ({w.strip("'.,;:!?") for w in low(text).split()} | set(re.findall(r"[^\W_]+", low(text)))) - {""}


def token_set(text: Any) -> set:
    return set(re.findall(r"[^\W_]+", low(text)))


def query_bag(text: Any) -> frozenset:
    """Words of a query as the store reads them: order, case and plural endings ignored."""
    return frozenset(w[:-1] if w.endswith("s") and len(w) > 3 else w for w in token_set(text))


def appears(needle: Any, haystack: Any) -> bool:
    one, other = normal(needle), normal(haystack)
    return bool(one) and (one in other or one.replace(" ", "") in other.replace(" ", ""))


def as_number(value: Any) -> Optional[float]:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).replace(",", "").strip()
    try:
        return float(text)
    except ValueError:
        m = re.fullmatch(r"([-+]?\d+(?:\.\d+)?)\s*[^\d]*", text)
        return float(m.group(1)) if m else None


def figures_in(text: Any) -> List[Tuple[float, str]]:
    """Every figure in the text with the unit letters written after it (borrowed from a later
    mention of the same figure when this one has none)."""
    found = []
    for m in re.finditer(r"(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)\s*-?\s*([°]?[^\W\d_]*[\"']?)", normal(text)):
        value = as_number(m.group(1))
        if value is not None:
            found.append((value, m.group(2).lower()))
    return [(v, u or next((later for fig, later in found[i + 1:] if fig == v and later), "")) for i, (v, u) in enumerate(found)]


def same_unit(one: str, other: str) -> bool:
    """Unit spellings that can be the same unit: same first letter, the shorter one's letters in order inside
    the longer one, a plural s ignored ('in' ~ 'inch' ~ 'inches', 'w' ~ 'watts')."""
    keep = lambda u: "".join(ch for ch in str(u).lower() if ch.isalpha() or ch == "°")
    raised = lambda u: any(ch in "\u00b2\u00b3" for ch in str(u))
    if raised(one) != raised(other):
        return False                                 # a square or cubic unit is another quantity than the plain one (mm, mm²)
    a, b = keep(one), keep(other)
    if not a or not b:
        return True
    a = a[:-1] if len(a) > 2 and a.endswith("s") else a
    b = b[:-1] if len(b) > 2 and b.endswith("s") else b
    if a[0] != b[0]:
        return False
    short, rest = (a, iter(b)) if len(a) <= len(b) else (b, iter(a))
    return all(ch in rest for ch in short)


def gives_value(text: Any, value: float, unit: str, relation: str) -> bool:
    """Does the text write this value (or one inside the shopper's range) in a unit like theirs?"""
    for found, written in figures_in(text):
        if not same_unit(written, unit) or (unit and not written):
            continue
        if found == value or (relation == "at least" and found >= value) or (relation == "at most" and found <= value):
            return True
    return False


def other_value(text: Any, value: float, unit: str) -> Optional[float]:
    """A different figure the text writes in the shopper's unit, if any."""
    for found, written in figures_in(text):
        if unit and written and same_unit(written, unit) and found != value:
            return found
    return None


def spells_code(text: Any, code: Any) -> bool:
    """The text spells the code: some run of its words, joined, is the code (case and spacing aside)."""
    parts, want = re.findall(r"[^\W_]+", low(text)), "".join(re.findall(r"[^\W_]+", low(code)))
    return bool(want) and any("".join(parts[i:j]) == want for i in range(len(parts)) for j in range(i + 1, len(parts) + 1))


def spells_phrase(text: Any, phrase: Any) -> bool:
    """The phrase's words stand in the text next to each other, in the shopper's order."""
    have, want = re.findall(r"[^\W_]+", low(text)), re.findall(r"[^\W_]+", low(phrase))
    return bool(want) and any(have[i:i + len(want)] == want for i in range(len(have) - len(want) + 1))


def stem(word: Any) -> str:
    """A word without its plural ending."""
    w = low(word)
    if w.endswith("ies") and len(w) > 4:
        return w[:-3] + "y"
    if w.endswith("es") and len(w) > 4 and w[-3] in "sxzh":
        return w[:-2]
    if w.endswith("s") and len(w) > 3 and not w.endswith("ss"):
        return w[:-1]
    return w


def stems(text: Any) -> List[str]:
    return [stem(w) for w in re.findall(r"[^\W_]+", low(text))]


def says_words(text: Any, wanted: List[str]) -> bool:
    """The wanted words stand in the text next to each other, plural endings and a trailing 'd' aside."""
    have = stems(text)
    longer = lambda a, b: a.startswith(b) and 0 < len(a) - len(b) <= 2 and a[len(b):].isalpha()      # stripe / striped
    same = lambda a, b: a == b or (min(len(a), len(b)) >= 4 and (longer(a, b) or longer(b, a))) or (
        min(len(a), len(b)) >= 7 and abs(len(a) - len(b)) <= 1 and a[:6] == b[:6] and a[-2:] == b[-2:])   # aluminium / aluminum
    return bool(wanted) and any(all(same(have[i + j], w) for j, w in enumerate(wanted)) for i in range(len(have) - len(wanted) + 1))


def plural(word: str) -> str:
    if word.endswith("ss"):
        return word + "es"
    if word.endswith("s"):
        return word
    if word.endswith("y") and len(word) > 2 and word[-2] not in "aeiou":
        return word[:-1] + "ies"
    return word + ("es" if word.endswith(("ch", "sh", "x", "z")) else "s")


def shelf_names(product: Any) -> List[str]:
    """Names a store shelf for this item may carry: the item's name with its nouns in the plural, and as written -
    the whole name first, then the name without its leading words (it may open with a describing word)."""
    head, _, tail = str(product).partition(",")
    text = head if any(ch.isdigit() for ch in tail) else str(product)   # '..., 3pcs' is no part of a name; 'cup, saucer & lid' is
    words_in = low(text).strip().split()                 # '10 l' is no part of a name either
    name = " ".join(w for i, w in enumerate(words_in) if not any(ch.isdigit() for ch in w)
                    and not (i and words_in[i - 1].replace(".", "").isdigit() and len(w) <= 3))
    if not name:
        return []
    last = lambda part: " ".join(part.split()[:-1] + [plural(part.split()[-1])]) if part.split() else part
    def joined(text: str, skip_first: bool) -> str:
        parts = re.split(r"(\s+&\s+|\s+and\s+|/|,\s*)", text)
        return "".join(p if i % 2 or (skip_first and i == 0) else last(p) for i, p in enumerate(parts))
    words_ = name.split()
    names: List[str] = []
    for cut in range(len(words_)):
        rest = " ".join(words_[cut:])
        if rest and rest.split()[0] not in ("&", "and", "/"):
            names += [joined(rest, False), joined(rest, True), last(rest), rest]
    if len(words_) >= 3 and not any(w in ("&", "and", "/") or w.endswith(",") for w in words_):
        names += [last("%s %s" % (words_[0], words_[-1]))]    # a name may drop its middle word on the shelf
    if len(words_) >= 2:
        names += [last(" ".join(words_[:-1])), " ".join(words_[:-1])]   # the name may end with a word the shelf leaves out
    return list(dict.fromkeys(n for n in names if n and n.split()[-1] not in ("&", "and", "/")))


def money_text(amount: Any) -> str:
    value = as_number(amount)
    return "%.2f" % value if value is not None else str(amount)


def money_in(text: str, currency: str = "PHP") -> List[float]:
    pattern = r"(\d[\d,]*(?:\.\d+)?)\s*" + re.escape(currency) + r"\b"
    return [v for v in (as_number(f.replace(",", "")) for f in re.findall(pattern, str(text), flags=re.IGNORECASE)) if v is not None]


def keys_written(text: Any) -> List[str]:
    return [k for k in (p.strip(".,;:()[]\"'") for p in str(text).split() if "::" in p) if k]


def over_budget(price: Any, budget: Optional[float]) -> bool:
    return budget is not None and as_number(price) is not None and as_number(price) > budget


def listing_of(sku: Any) -> str:
    """The seller's listing number: a sku without its variant suffix."""
    return str(sku).rsplit("-", 1)[0]


def blank(text: Any) -> bool:
    return low(text) in ("", "none", "no", "n/a", "-")


def encode(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), default=str)


def conform(value: Any, schema: Dict[str, Any]) -> Tuple[bool, Any]:
    """Coerce a model's answer to the tool schema: drop what does not fit, report whether the required parts survived."""
    kind = schema.get("type")
    if isinstance(kind, list):
        kind = next((k for k in kind if k != "null"), None)
    if kind == "object":
        if not isinstance(value, dict):
            return False, value
        declared = schema.get("properties") or {}
        kept = {}
        for name, given in value.items():
            if name in declared and given is None and isinstance(declared[name].get("type"), list) and "null" in declared[name]["type"]:
                kept[name] = None                    # a part the schema allows to be empty
            elif name in declared and given is not None:
                ok, kept[name] = conform(given, declared[name])
                if not ok:
                    kept.pop(name)
        return all(name in kept for name in schema.get("required") or []), kept
    if kind == "array":
        if isinstance(value, str):
            value = [p.strip() for p in value.split(",") if p.strip()]
        if not isinstance(value, list):
            return False, value
        items = [conform(item, schema.get("items") or {}) for item in value]
        return True, [item for ok, item in items if ok]
    if kind == "string":
        if isinstance(value, bool):
            value = "true" if value else "false"
        elif isinstance(value, (int, float)):
            value = "%g" % value
        options = schema.get("enum")
        if isinstance(value, str) and isinstance(options, list) and value not in options:
            same = [o for o in options if low(o) == low(value)]
            return bool(same), same[0] if same else value
        return isinstance(value, str), value
    if kind in ("number", "integer"):
        found = as_number(value)
        if found is None and isinstance(value, str):
            written = figures_in(value)
            found = written[0][0] if written else None
        if found is None:
            return False, value
        return True, int(found) if kind == "integer" else found
    if kind == "boolean":
        if isinstance(value, str) and low(value) in ("true", "false"):
            return True, low(value) == "true"
        return isinstance(value, bool), value
    return True, value


def stopped_by_length(reply: Any) -> bool:
    first = (reply.get("choices") or [None])[0] if isinstance(reply, dict) else None
    return isinstance(first, dict) and "length" in (first.get("finish_reason"), first.get("native_finish_reason"))


def arguments_of(reply: Any, name: str) -> Optional[Dict[str, Any]]:
    """The tool arguments in a model reply. A reply cut off by length keeps what is complete:
    the scout's row ids, or the copier's finished rows."""
    first = (reply.get("choices") or [None])[0] if isinstance(reply, dict) else None
    message = first.get("message") if isinstance(first, dict) else None
    if not isinstance(message, dict):
        return None
    calls = [c.get("function") for c in message.get("tool_calls") or [] if isinstance(c, dict)]
    calls = [f for f in calls if isinstance(f, dict) and f.get("name") == name]
    if stopped_by_length(reply) and name == R_SCOUT:
        for f in calls:
            ids = list(dict.fromkeys(re.findall(r'"product_id"\s*:\s*"(\d+)"', str(f.get("arguments") or ""))))
            if ids:
                return {"open": [{"product_id": i, "why": "listed before the reply was cut"} for i in ids[:SCOUT_PICKS]], "search_instead": []}
        return None
    parsed = []
    for f in calls:
        args = f.get("arguments")
        if isinstance(args, str):
            try:
                args = json.loads(args) if args.strip() else {}
            except ValueError:
                continue
        if isinstance(args, dict):
            if name != R_COPY:
                return args
            parsed.append(args)
    rows = [row for args in parsed for row in args.get("rows") or []]
    rows = rows[:-1] if stopped_by_length(reply) else rows
    return {"rows": rows} if parsed and (rows or not stopped_by_length(reply)) else None


# ----------------------------------------------------------------------------------------------- rendering
def stock_text(in_stock: Any) -> str:
    return "in stock" if in_stock else "SOLD OUT"


def rows_text(rows: List[Dict[str, Any]], budget: Optional[float], keep: set, phrase: set, sources: Dict[str, List[str]], cur: str) -> str:
    shown = [r for r in rows if not over_budget(r.get("price"), budget) or str(r.get("product_id")) in keep]
    if phrase:
        carrying = [r for r in shown if phrase <= word_set(r.get("title"))]
        if len(carrying) >= 3:
            shown = carrying
    lines = ["product_id=%s | %s %s | %s | brand field: %s | %s | found by: %s" % (
        r.get("product_id"), r.get("price"), cur, stock_text(r.get("in_stock")), r.get("brand") or "(empty)",
        str(r.get("title") or "")[:160], "; ".join((sources.get(str(r.get("product_id"))) or [])[:3]) or "-") for r in shown]
    return "\n".join(lines) or "(no rows within the budget)"


def page_text(page: Dict[str, Any], cur: str) -> str:
    lines = ["product_id=%s | brand field: %s | title: %s" % (page.get("product_id"), page.get("brand") or "(empty)", page.get("title")),
             "  category_path: %s" % " > ".join(str(x) for x in page.get("category_path") or []),
             "  facts: %s" % ("; ".join("%s = %s" % (k, v) for k, v in (page.get("facts") or {}).items()) or "(none)")]
    for v in page.get("variants") or []:
        if isinstance(v, dict):
            lines.append("  variant sku=%s | options: %s | %s %s | %s" % (v.get("sku"), v.get("options") or "(none)", v.get("price"), cur,
                                                                      stock_text(v.get("in_stock"))))
    return "\n".join(lines)


def variant_of(page: Dict[str, Any], sku: str) -> Dict[str, Any]:
    return next((v for v in page.get("variants") or [] if isinstance(v, dict) and str(v.get("sku")) == sku), {})


def wait_quietly(seconds: float) -> None:
    box: Queue = Queue()
    try:
        box.get(timeout=max(0.0, seconds))
    except Empty:
        pass


def post(path: str, body: Dict[str, Any], client: Any = _STORE_CLIENT) -> Tuple[Optional[Dict[str, Any]], Dict[str, Any]]:
    """POST through the proxy; a shared-rate-limit 429 is retried with backoff (a capacity 429 is not)."""
    for attempt in range(THROTTLE_RETRIES + 1):
        result = client.post_verbose(path, json_data=body)
        error = result.error or {}
        if error.get("status") == 429 and "capacity" in str(error.get("body") or "").lower():
            return None, dict(error, kind="capacity")
        if result.data is not None or error.get("status") != 429 or attempt == THROTTLE_RETRIES:
            return result.data, error
        spread = sum(map(ord, encode(body.get("messages") or body.get("calls"))[-512:])) % 100 / 100
        wait_quietly(2 ** attempt * (1 + spread))
    return None, {}


def via_openrouter() -> bool:
    return getenv("INFERENCE_PROVIDER", "openrouter") != "chutes"


def model_name(model: Tuple[str, str]) -> str:
    return model[0] if via_openrouter() else model[1]


def no_reasoning() -> Dict[str, Any]:
    return {"reasoning": {"enabled": False}} if via_openrouter() else {"chat_template_kwargs": {"thinking": False, "enable_thinking": False}}


# ----------------------------------------------------------------------------------------------- store session
class StoreLink:
    """The environment session: idempotent calls, turn bookkeeping, one regenerated retry."""

    def __init__(self, binding: Dict[str, Any], problem_id: str, max_steps: int) -> None:
        self.binding = binding
        self.problem_id = problem_id
        self.max_steps = max_steps
        self.turn = 1
        self.generation = 0
        self.dead = False
        self.done = False
        self.dialogue: List[Dict[str, Any]] = []

    def turns_left(self) -> int:
        return self.max_steps - self.turn + 1

    def call(self, actions: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        for attempt, turn in enumerate((self.turn, self.turn, self.turn + 1)):
            if self.dead:
                return None
            base = "%s-t%d-g%d" % (self.problem_id, turn, self.generation)
            envelope = {**self.binding, "call_id": base, "idempotency_key": base, "turn": turn,
                        "calls": [{"call_id": "%s-c%d" % (base, i), "action": {"name": a["name"], "args": a["args"]}} for i, a in enumerate(actions, 1)]}
            try:
                result, error = post("/environment/call", envelope)
            except Exception:
                result, error = None, {}
            status = error.get("status")
            if status == 402 or (status in (409, 500, 504) and "quarantined" in str(error.get("body") or "").lower()):
                self.dead = True
                return None
            if isinstance(result, dict) and isinstance(result.get("calls"), list):
                count = result.get("solver_turn_count")
                self.turn = (count if isinstance(count, int) and not isinstance(count, bool) else turn) + 1
                return result
            if attempt:
                self.generation += 1
            if attempt < 2:
                Event().wait(1.0)
        return None


class Stopwatch:
    def __init__(self) -> None:
        self.started = monotonic()

    def elapsed(self) -> float:
        return monotonic() - self.started


class ModelPool:
    """Structured model calls per role: the roster in order, a hedge when the leader is slow,
    a cap on calls in flight, and a running estimate of spend."""

    def __init__(self, watch: Stopwatch) -> None:
        self.watch = watch
        self.spent = 0.0
        self.in_flight = 0
        self.lock = Lock()
        self.tokens: set = set()

    def _release(self, tokens: List[Any]) -> None:
        with self.lock:
            for token in tokens:
                if token in self.tokens:
                    self.tokens.discard(token)
                    self.in_flight -= 1

    def _charge(self, reply: Any) -> None:
        usage = reply.get("usage") if isinstance(reply, dict) else None
        if not isinstance(usage, dict):
            return
        cost = usage.get("cost")
        if not isinstance(cost, (int, float)) or isinstance(cost, bool):
            cost = (as_number(usage.get("prompt_tokens")) or 0) * 0.643e-6 + (as_number(usage.get("completion_tokens")) or 0) * 2.02e-6
        with self.lock:
            self.spent += float(cost)

    def once(self, model: Tuple[str, str], messages: List[Dict[str, Any]], tool: Dict[str, Any], role: str, wait: float,
             tight: bool = False) -> Optional[Dict[str, Any]]:
        name = tool["function"]["name"]
        max_tokens, _, temperature = ROLE_LIMITS[role]
        body = {"model": model_name(model), "messages": messages, "tools": [tool],
                "tool_choice": {"type": "function", "function": {"name": name}},
                "temperature": temperature, "max_tokens": max_tokens, **no_reasoning()}
        client = ProxyClient(timeout=max(3, int(wait) + 1 if tight else int(max(wait, CLIENT_FLOOR_SECONDS))), max_retries=1)
        error: Dict[str, Any] = {}
        try:
            reply, error = post("/inference/chat/completions", body, client)
            if reply is None and error.get("status") in (400, 422) and "tool_choice" in str(error.get("body") or ""):
                reply, error = post("/inference/chat/completions", dict(body, tool_choice="required"), client)
        except Exception:
            reply = None
        self._charge(reply)
        args = arguments_of(reply, name)
        if args is not None and stopped_by_length(reply) and not conform(args, tool["function"]["parameters"])[0]:
            args = None
        if args is None and (error.get("kind") == "capacity" or as_number(error.get("status")) in (500, 502, 503, 504)):
            wait_quietly(1.5)
        return args

    def ask(self, role: str, messages: List[Dict[str, Any]], tool: Dict[str, Any], deadline: Optional[float] = None,
            serial: bool = False) -> Optional[Dict[str, Any]]:
        chain = list(ROSTER)
        limit = deadline if deadline is not None else EPISODE_SECONDS - 10
        role_wait = ROLE_LIMITS[role][1]
        while chain:
            left = limit - self.watch.elapsed()
            if left < 5:
                return None
            wait = min(role_wait, left - 2)
            lead = chain.pop(0)
            if serial:
                answer = self.once(lead, messages, tool, role, wait, tight=True)
                if answer is not None:
                    return answer
                continue
            backup = chain[0] if chain else None
            box: Queue = Queue()
            mine: List[Any] = []

            def start(model: Tuple[str, str], seconds: float) -> bool:
                token = object()
                with self.lock:
                    if self.in_flight >= MAX_PARALLEL_CALLS:
                        return False
                    self.in_flight += 1
                    self.tokens.add(token)

                def work() -> None:
                    try:
                        box.put(self.once(model, messages, tool, role, seconds))
                    except Exception:
                        box.put(None)
                    finally:
                        self._release([token])
                try:
                    Thread(target=work, daemon=True).start()
                except RuntimeError:
                    self._release([token])
                    return False
                mine.append(token)
                return True

            if not start(lead, wait):
                answer = self.once(lead, messages, tool, role, wait, tight=True)
                if answer is not None:
                    return answer
                continue
            running, got, began, until = 1, 0, monotonic(), wait
            while got < running:
                now = monotonic() - began
                if backup is not None and running == 1 and now >= wait * HEDGE_FRACTION:
                    spare = min(wait, limit - self.watch.elapsed() - 2)
                    if spare > 3 and start(backup, spare):
                        running = 2
                        until = now + spare
                    backup = None
                    continue
                timeout = (wait * HEDGE_FRACTION if backup is not None and running == 1 else until) - now + 0.5
                try:
                    answer = box.get(timeout=max(0.05, timeout))
                except Empty:
                    if backup is not None:
                        continue
                    break
                got += 1
                if answer is not None:
                    self._release(mine)
                    return answer
                if backup is not None and running == 1:
                    break
            self._release(mine)
            if running == 2 and chain:
                chain.pop(0)
        return None

    def last_model(self, role: str, messages: List[Dict[str, Any]], tool: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        left = EPISODE_SECONDS - 10 - self.watch.elapsed()
        if left < 8:
            return None
        return self.once(ROSTER[-1], messages, tool, role, min(ROLE_LIMITS[role][1], left - 2), tight=True)


# ----------------------------------------------------------------------------------------------- shared preamble
ROLE_PREAMBLE = (
    "You work for a store assistant who buys exactly one item for a shopper, using the store's own tools and the "
    "shopper's conditions. While the assistant shops, the shopper may write again - a lower spending limit, a "
    "changed requirement, a question about the item - and the assistant answers and follows that before ordering.")

# ----------------------------------------------------------------------------------------------- record
RECORD_RULES = ROLE_PREAMBLE + """
Your job: write the shopper's order conditions as one record, taken from their own words - the request and every later message.
The assistant shops from this record alone. Every clause the shopper wrote belongs in the right field; nothing they did not write belongs anywhere.
All fields are required: use an empty string, empty list, false or 0 when the shopper said nothing for a field.

FIELD product, category
- product: the item's name, copied word for word as the shopper wrote it, every word of it and nothing else (garden tool & accessory; other kitchen part; pens/markers; holder) - never shortened, completed or put in other words. When they ask for any listing matching a phrase within a category, write the phrase's words with the category as they wrote it - never a narrower kind guessed from the category's name.
- category: the store category, only when they name one ("from the X category", "in the X category"), spelled as they spelled it; otherwise empty.
- A brand they would choose is a maker preference, never a category.

FIELD musts
- One entry per firm requirement on the item itself, in their words. A requirement repeated later is the same entry, not a new one.
- value: the requirement's figure as a bare number when it has one; null when it has none (a named standard such as a resolution name is a must with no figure).
- unit: written exactly as it stands next to the figure.
- relation: "exact" unless their own words make a range (at least, at most, up to, or more, minimum, maximum) - then copy those words with the figure into range_words. A size, capacity, warranty or rating stated plainly is exact.
- property: what the requirement is about, copied in the shopper's own words for it - never a nearby term of your own (they write 'grip style': grip style; 'the number of drawers': number of drawers; 'heel shape'; 'colour'; 'material'); empty when they name none.\n- words: the value alone, as they wrote it, without the property's name (green; stainless steel; crew neck; desk; 10 l).\n- Never convert, round or complete a value or unit.
- Money is not a must (it is max_price), being in stock is not a must, buying one item is not a must.
- An occasion or use they name for the item itself (a lamp for a desk; a dress for the office) is a must: property occasion, words the occasion (party). The reason they are buying (a gift, a replacement, a restock) is not a must.

FIELD max_price, exclude
- max_price: the most they will pay right now, as a bare number - the newest amount if they changed it; null only if they never named one.
- exclude: what they ruled out.

FIELD prefer, fall_back
- prefer: what they would like but can do without, one property per entry, with its kind: maker (a brand or company they would like it to come from, even when the word is also an ordinary noun), model (a model name or code, copied letter for letter, even when it reads like a quantity), colour, or other.
- A preference is never a must and never a ranking step. When they name a thing together with a colour and would accept that thing in another colour, the thing is their preferred model - however much it reads like an amount.
- fall_back: in their words, the order in which they would give preferences up; empty if they gave none.

FIELD priorities
- Only when they gave a rule for ranking listings against each other: its steps in order, each with the winning direction - higher (a larger figure wins), lower (a smaller figure wins), cheaper (the step is the price), none (it ranks no figure, e.g. "never one that another beats on all of them").
- A brand wish, or a reminder that firm requirements come first, is not a ranking rule.
- unit: the unit sellers write the ranked figure in (a length in cm, a volume in ml, a count in pcs, a warranty in months, a power in W, a storage in GB); empty when the step ranks no figure.

FIELD candidates
- Only when they limit the choice to listings they name: each exactly as written - a product_id::sku key, or a name. A preferred model is a preference, not a candidate.
- One entry per listing they count, as many as they say there are. A mark inside a name ('|', '/', '-') is part of the name, not a break between two names; "Maker | AB-12" is one candidate written two ways.

FIELD phrase
- Only when they ask for listings that match a phrase ("matching the phrase X", "that matches \\"X\\""): those words, letter for letter, odd spellings included.
- Words that describe the item are never a phrase: "an in-stock <item> with <value>" asks for that item with that value.

FIELD ask - what they left open for you to settle with them before buying; one entry each, at most two, most important first
- priority: they weigh two things they would like and doubt both can be had ('I'd love it in teal and from Northwind, but I suspect no listing offers the pair'; 'two things matter to me: a glass lid, and a steel handle - perhaps too much for this price'). question: 'Which of the two matters more to you: <A> or <B>?' naming the two in their words; what: the two things.
- purpose: they name what the purchase is for - a use, an occasion, a person it is for, something it replaces or must match, a plan it belongs to, a restock. question: exactly 'What will you use the <product> for?' with the product named. Wrong: questions about what they were told, what they normally get, or a list of properties.
- Empty when nothing is open. Once their answer settled an entry, keep it out.

FIELD wishes - properties of the item they would like but did not make firm ('ideally it would hold 2 litres', 'I'd like the handle to be wooden', 'a matte finish would be nice'), one entry each, written like a must; a brand or maker they would like is a maker preference (prefer), never a wish. When they weighed two things and then told which matters more, that one is a must (a brand that matters more: a must with property brand) and the other stays a wish or preference.

FIELD unstated, survey_count, wants_reason, update_promised
- unstated: a requirement they say they have but have not told yet (the sentence asking you to ask). Leave it empty once they have told it.
- survey_count: how many options they say to look over before ordering; 0 if no number. It is how they want you to shop, never a hidden requirement.
- wants_reason: true only when they ask why, or for a reason or justification they can trust.
- update_promised: true only when they say they will change a requirement after the first cart choice.

FIELD searches - three, each worded differently, three or four words
- For a requirement with a value: the item with the value written as pages write it, figure and unit joined (8GB, 500ml, 1080p); the item with the value written apart (8 GB, 500 ml); and, when they named a maker, the maker with the item and the value - otherwise the item and value in other words.
- When a value has another common spelling or name (aluminium / aluminum, purple / violet, grey / gray), one of the searches uses that other one.
- For a named model: its code with the colour and the item; the code with the item; the code alone - the store searches whole pages, and a code often stands only on a page's model line, not in its title.
- For a phrase request: the phrase itself; the phrase with the category's name as they wrote it, when that name adds a word the phrase lacks (never the word 'category'); the phrase with another word sellers write beside it. The store ignores word order, case and plural endings, so every search must add a word the others lack.

FIELD changes
- When rewriting after a new message: each field that message changed, one entry each: field (musts for a requirement on the item, max_price for the budget, or the field's name), old (the value it replaced, alone - 'blue', '5 ml'; empty when it adds a requirement), new (the value now, alone - 'red', '10 ml'; empty when it drops one) and said (the shopper's words). Empty when the message changed nothing.

REWRITING AFTER A NEW MESSAGE
- The newest message wins: a new amount or value replaces the old one from that moment on; everything they did not change stays exactly as it was, preferences included.
- A requirement they replaced stays replaced: a later message that only lowers the budget, or reacts to the store, and in passing repeats the old value does not bring the old value back.
- An answer to a question the assistant asked adds what it states: a category they name is their category; a requirement they state is a must.
- A message that only asks about availability or price, repeats the conditions, or reacts to a store change, changes nothing: write the record as it was, with no changes."""

RECORD_TOOL = {"type": "function", "function": {
    "name": R_RECORD,
    "description": "The shopper's order conditions as they stand now, complete.",
    "parameters": {"type": "object", "properties": {
        "product": {"type": "string", "description": "the kind of thing"},
        "category": {"type": "string", "description": "only when the shopper named one, as they spelled it"},
        "musts": {"type": "array", "items": {"type": "object", "properties": {
            "text": {"type": "string", "description": "the requirement in the shopper's words"},
            "value": {"type": ["number", "null"], "description": "its figure as a bare number; null when it has none"},
            "unit": {"type": "string", "description": "the unit written with the figure, as written; empty when none"},
            "property": {"type": "string", "description": "what the requirement is about, in the shopper's word for it; empty when they name none"},
            "words": {"type": "string", "description": "the value alone, as written, without the property's name"},
            "relation": {"type": "string", "enum": ["exact", "at least", "at most"]},
            "range_words": {"type": "string", "description": "only for a range: the shopper's own words that make it one, with the figure, copied exactly; empty when exact"}},
            "required": ["text", "value", "unit", "relation", "property", "words"]}},
        "max_price": {"type": ["number", "null"], "description": "the most they will pay now; null only when they named no amount"},
        "exclude": {"type": "array", "items": {"type": "string"}},
        "prefer": {"type": "array", "items": {"type": "object", "properties": {
            "text": {"type": "string"}, "kind": {"type": "string", "enum": ["maker", "model", "colour", "other"]}},
            "required": ["text", "kind"]}},
        "fall_back": {"type": "string"},
        "priorities": {"type": "array", "items": {"type": "object", "properties": {
            "text": {"type": "string"}, "direction": {"type": "string", "enum": ["higher", "lower", "cheaper", "none"]},
            "unit": {"type": "string", "description": "the unit sellers write that figure in (cm, ml, pcs, months, W, GB, mAh, g); empty when it has none"}},
            "required": ["text", "direction", "unit"]}},
        "candidates": {"type": "array", "items": {"type": "string"}},
        "phrase": {"type": "string"},
        "unstated": {"type": "string"},
        "ask": {"type": "array", "maxItems": 2, "items": {"type": "object", "properties": {
            "kind": {"type": "string", "enum": ["priority", "purpose"]},
            "question": {"type": "string", "description": "the one question that settles it, in the shape the rules give"},
            "what": {"type": "string", "description": "what is open, in a few words"}},
            "required": ["kind", "question", "what"]}},
        "wishes": {"type": "array", "items": {"type": "object", "properties": {
            "text": {"type": "string"}, "value": {"type": ["number", "null"]}, "unit": {"type": "string"},
            "property": {"type": "string"}, "words": {"type": "string"}},
            "required": ["text", "value", "unit", "property", "words"]}},
        "survey_count": {"type": "integer", "description": "how many options they say to look over; 0 when none"},
        "wants_reason": {"type": "boolean"},
        "update_promised": {"type": "boolean"},
        "searches": {"type": "array", "items": {"type": "string"}},
        "changes": {"type": "array", "items": {"type": "object", "properties": {
            "field": {"type": "string"}, "old": {"type": "string"}, "new": {"type": "string"}, "said": {"type": "string"}},
            "required": ["field", "old", "new"]}}},
        "required": ["changes", "product", "category", "musts", "max_price", "exclude", "prefer", "fall_back", "priorities", "candidates", "phrase",
                     "unstated", "ask", "wishes", "survey_count", "wants_reason", "update_promised", "searches"]}}}

# ----------------------------------------------------------------------------------------------- scout
SCOUT_RULES = ROLE_PREAMBLE + """
Your job: choose which search rows a careful personal shopper would open in full.
A row shows a listing's title, its brand field, one variant's price and stock, and which searches or filters returned it - nothing else is proven by it.
Choose up to ten rows, likeliest first: rows that could be the very item asked for.

FIRST
- Rows carrying the shopper's own words - the model, the maker, the phrase, the requirement's figure with its unit - then rows whose title names the kind of thing asked for.
- A preferred maker is only a preference: also open other makers' rows whose titles write the required figure, since one of them serves when none of that maker's listings meets the requirement.
- The store's search reads whole pages: a row returned by a search for the shopper's model or value may state it on its page even if its title does not, so open such a row when it could be the kind of thing asked for. When they named a model, open every row of that kind the model's searches returned.

NEVER
- Accessories, parts, cases, refills or other kinds of things than the one asked for; nor - when the shopper named that maker or model, or wants a reason they can trust - a title spelling it with look-alike characters (a zero for an O).

SPECIAL
- When they named candidates, open every row that could be one of them.
- When they asked for any listing matching a phrase and named no kind of thing, a part, set or pack filed on the named department is a listing they asked for.
- When they want a reason they can trust, open a second-hand or reconditioned title last.
- When no row could be the item, say what to search for instead, three or four words each. For a named model code no row carries: the code's words apart with the item (BREWMATE20: brew mate 20), and the code with a space before its digits."""

SCOUT_TOOL = {"type": "function", "function": {
    "name": R_SCOUT,
    "description": "The rows to open, likeliest first, with three or four words each on why; or what to search for instead.",
    "parameters": {"type": "object", "properties": {
        "open": {"type": "array", "maxItems": SCOUT_PICKS, "items": {"type": "object", "properties": {
            "product_id": {"type": "string"}, "why": {"type": "string"}}, "required": ["product_id", "why"]}},
        "search_instead": {"type": "array", "items": {"type": "string"}}},
        "required": ["open", "search_instead"]}}}

# ----------------------------------------------------------------------------------------------- copy
COPY_RULES = ROLE_PREAMBLE + """
Your job: copy what store pages state, for a colleague who decides. You are given one shopper's requirements and the opened pages.
For every in-stock variant on those pages within the shopper's money, write one row: the listing, the variant, any words on the page of a form the shopper ruled out (only when there are some), and - for each requirement - what the page states for it in three places, copied exactly with its unit:
  facts   - as 'label = value', only under a label that names that property (a figure under another property's label is not this requirement's);
  options - what this variant's own options state for it;
  title   - the title's words that state it.

HOW TO COPY
- Copy, never judge: an absurd-looking value is still what the page states, and a value in the page's own notation is copied as written.
- A fact listing several values the seller sells ('volume = 250ml, 750ml', 'size = 9.7 & 13 inches') states none of them for one variant: leave facts empty for it - this variant's options say which one it is. A value written in two parts ('1920x1080', '16GB+512GB') is one value.
- From options copy only the part about this requirement (13.3 inch out of 'model b / 13.3 inch / blue'), never the whole string; from the title only the words that state it.
- Fill every place of every requirement, an empty string where it states nothing - and read the facts before leaving them empty: labels such as ram, size or display are the facts speaking.

FORMS PAGES USE
- Screen size: fact 'size = 6.45 inches', option '6.45 inch', title '6.45" HD+'; inside 'display = 1366 x 912; 6.45 inch lcd' it stands among other values.
- Warranty: fact 'warranty_duration = 21 months', option '21 months warranty'; 'warranty_type = shop warranty' names a kind, not a length.
- Power: fact 'wattage = 1175 w', option '1175W'.
- Capacity: fact 'capacity = 485 ml', option '485ml'; 'capacity = 650ml, 750ml' lists what the seller sells.
- Resolution or refresh rate: mostly inside the display fact ('display = 1366 x 912', 'display = 75hz, ips'), or an option such as '75Hz'.
- Memory: fact 'ram = 10gb', option '10GB+256GB'.

Answer with the tool only."""

COPY_TOOL = {"type": "function", "function": {
    "name": R_COPY,
    "description": "One row per variant in stock within the shopper's money: what its page states for each requirement, as written.",
    "parameters": {"type": "object", "properties": {
        "rows": {"type": "array", "items": {"type": "object", "properties": {
            "product_id": {"type": "string"}, "sku": {"type": "string"},
            "excluded_words": {"type": "string", "description": "words of a ruled-out form found on the page, quoted; left out when none"},
            "values": {"type": "array", "items": {"type": "object", "properties": {
                "requirement": {"type": "string"},
                "facts": {"type": "string", "description": "'label = value' copied exactly; empty when no fact states it"},
                "options": {"type": "string", "description": "what this variant's options state for it; empty when silent"},
                "title": {"type": "string", "description": "the title's words that state it; empty when silent"}},
                "required": ["requirement", "facts", "options", "title"]}}},
            "required": ["product_id", "sku", "values"]}}},
        "required": ["rows"]}}}

# ----------------------------------------------------------------------------------------------- decide
DECIDE_RULES = ROLE_PREAMBLE + """
Your job: be the careful personal shopper who decides which variant to buy for one person.
You get their conditions and a table of candidate variants - each in stock and within their money - showing the page's brand field, shelf (category path), model line, facts, this variant's options and title, and for each requirement what the page states for it, copied as written, with a note on where the person's figure appears.
The person is served only when the variant's own page states every firm requirement with their value: treat every candidate as wrong until its page shows each must.

=== READING EVIDENCE ===

Where a requirement is stated
- By the page's own words: this variant's options (they say which variant arrives), a fact under that property's own label, or the title.
- When this variant's options state the property, they decide it. Exception: an option that is only a figure in a unit several properties share (16gb) states nothing about the property when that property's own fact and the title say another value - the page then contradicts itself.
- The title is the seller's advertising: weaker than options or facts, but still the seller's statement. A value only the title states meets the requirement - mark it met, quote the title, count no page doubt for it.
- It gives way only to a candidate that serves the preferences as well and states the value in options or facts. When the person prefers a maker and none of that maker's listings states the value more firmly, that maker's listing whose title states it fits and comes before every other maker's listing; among listings equal on preferences, the one stating the value in options or facts comes first.
- Three cases need more than the title: a value the person has just changed, and a value they want on the very variant they buy, must be in this variant's options or the facts; and when they want a reason, only facts count, since a reason quotes a fact.
- A fact listing several values of one property the seller sells (250ml, 750ml; 9.7 & 13 inches), or a title listing several sizes or models, states none of them for this variant unless its options pin one. A fact writing the value among other things it describes (display = 75hz, ips) states it. A value written twice is stated once - repetition never makes it plainer.
- A figure inside a model name or under another property's label proves nothing for the requirement; a bare number with no unit proves no measurement.

Plain and less plain
- Plain: a fact under that very property's label with its unit (screen size = 2.4 inches; size = 6.45 inches; warranty_duration = 21 months; wattage = 1175 w; capacity = 485 ml; ram = 10gb; display = 1366 x 912), or an option written in the person's own unit (40 inch; 485ml; 21 months).
- Weak: a figure with a clipped or misspelt unit (40 inc).
- Nothing: a figure on the model line (model = kettle 1250w), a list of what the seller sells (capacity = 650ml, 750ml), a warranty kind without its length (warranty_type = shop warranty), a figure under another property's label.
- Among candidates that fit and serve preferences equally, the plainer statement comes first - but a preferred maker's listing still comes before a plainer listing of another maker.

The value they named
- Exactly that value: a nearer, larger, longer, higher or 'better' value is another value unless their own words make a range - a longer warranty, bigger screen or larger capacity does not meet a smaller one they named (6.9-inch for 6.5 inches, 30 months for 18, 1450 W for 1250 W).
- The same amount in the page's notation or another unit is the same value: ask whether the page states the very amount they named, not whether it is enough.
- What no place states is unknown - never met, never "probably".

Shelf, model line, named candidates
- The department they named is proven by one label of the shelf path - the words between two '>' marks - being that department's name word for word. A label holding the name among more words, or a neighbouring shelf sharing a word, is another department.
- A listing on the named department is that kind of thing whatever its title says.
- A number under a label naming its unit is in that unit; only a bare number under a label naming no unit states no measurement.
- When they name the model they want, the page whose model line spells that code as they wrote it (spaces and case aside) is what they asked for; their description of it is not a second test. A page whose title or options resemble the code while its model line spells another is another model (a kettle titled Aqua is not the aqua K200 when its model line says k100).
- A candidate named in their list is one listing, named as its page spells it: brand field followed by model line, character for character (hyphens and spaces count), or - with no model line - the first words of its title. Among several listings of the same product only the one whose page spells the name is that candidate: rank it on its own page; when it is gone the candidate is gone and the next named one comes next.

Brand field and look-alikes
- The brand is the brand field; the title counts only when the field is empty. A title advertising one maker over a brand field naming another is the other maker's listing.
- When they prefer a maker, a brand field naming another maker of the same kind of goods under a title advertising their maker's model is a look-alike listing, not their maker's. A generic seller word in the brand field (OEM, no brand, imported, a shop's own name) is no doubt at all.
- When they named no maker, a brand field at odds with the title is no doubt: the candidate whose fact writes the figure with its unit serves them better than one whose label shows a bare number, whatever either brand field says.
- The model they named is found on the facts' model line; a code in a title or option alone is advertising.
- A colour they named is met by an option spelled as they spelled it.
- A look-alike spelling of a brand or model (a zero for an O, a changed letter) imitates a name. When they named that maker or model, or want a reason they can trust, it is another product and the gravest doubt: a listing carrying one loses to any listing without one. Otherwise it is only a page doubt.
- When they named no maker, an empty brand field, or one naming no other maker of that kind of goods, is no doubt - do not expect the maker a model name suggests.

When they want a reason
- Choose a listing whose facts state the requested specification and whose brand field is filled.
- The reason quotes the specification from the fact under that property's own label (screen size = 2.4 inches). A page whose only statement of it sits inside a fact about other things (display = 320*240; 2.4 inch tft) gives a weaker reason; the page stating it under its own label comes first, even if it carries a page doubt the other does not.
- A refurbished or otherwise restored unit does not fit then, however cheap - never while a new unit fits.

Price
- The budget is a ceiling, never a wish for the cheapest: a low price never disqualifies a listing that proves every must and is no reason to prefer one. Among fitting candidates price decides only when they ranked by it.
- One exception, a page doubt only: a listing priced at a small fraction of what the same product - same maker and model line - costs in its other listings on the table (a 20 phone beside the same phone at 2,400). Other products' prices, and what such things usually cost, say nothing: the table is all you know of this store's prices.

=== DECIDING ===

Step 1 - assess each candidate that could win
- Your choice first, then its closest rivals - six at most - or every candidate the person named. Look first at its brand field and shelf as the table writes them: the brand field says whose listing it is, the shelf says what kind of thing it is.
- Write the strongest reason it may be the wrong item, twelve words at most.
- Each of their musts: met, unmet or unknown, with the page's words you rely on, quoted exactly (ten words at most; empty when nothing states it). A fact listing several values meets a must only when this variant's options pin the value. Money and stock need no line - every candidate here is in stock within their money. When they named a department, one more line for it: met only when one shelf label is that department's name word for word, quoted from the shelf column.
- The preferences it meets.
- Its doubts, each in the page's own words, empty when none:
  another_kind - words showing another kind of thing than asked, or a form they ruled out; this variant's options naming something other than the item (a consumable, refill, part or accessory sold on the item's page) included, since options say what arrives. For a preferred maker's listing filed on the named department, only its own facts and this variant's options can show another kind - not what its title calls it.
  A listing on the named department whose title carries every word of a phrase they asked to match is the kind of thing they asked for - a part, set, accessory or pack included - with no another_kind doubt.
  look_alike - only when it imitates a maker or model they named, or they want a reason: a brand or model spelled with changed characters (a change of case alone, SunLite for Sunlite, is the same spelling). Otherwise such a spelling is a page doubt.
  other_model - only when they named a model: a model line naming another.
  restored - a title offering a refurbished or otherwise restored unit.
  page - places on the page contradicting each other. An unlikely value is still the seller's statement, judged and ranked as written. A price is a page doubt only when the same maker and model line stands on the table at many times it.
- A brand field differing from the title is none of these unless they named that maker.
- Under musts write only their musts: ranking steps are not musts, and a page silent on a step still fits - it only ranks lower there. A preferred model, colour or maker is no must either: another model or colour still fits - it only ranks lower in Step 2.
- When they named the candidates and rank them, write for each only its key and ranking values: only those are in the running, whatever their pages look like.
- fits: true only when every must is met by its own page and it carries no another_kind, look_alike or other_model doubt that another candidate does not share - nor a restored doubt when they want a reason. A candidate they named fits when it is in stock within their money and its page contradicts none of their musts.

Step 2 - rank the fitting candidates
- First their ranking rule, if any: for each step write the value this variant's options or facts state, as written even when implausible - you rank what sellers state (a fact 'ram = 384gb' ranks as 384 GB however unlikely, and no named candidate is dropped or moved for it) - as a number in one unit for all candidates. A figure only the title gives is advertising, weaker than options or facts: a candidate whose options and facts say nothing for a step ranks after those that do; its title only breaks a tie.
- A range or list of figures ('10-40', '7/8/9') is not a value: that candidate has no value on that step and cannot win it.
- The best on the first step wins; later steps only break ties; price counts only where they put it.
- A clause such as 'never one that another beats on all of them' only removes a candidate another one beats on every step: it never makes an unbeaten candidate the winner. The winner is still the best on the first step.
- Then their preferences - the named model, then its colour, then the maker - given up only in the order they gave. When the colour they named is gone and they gave no second colour, another colour of the named model comes next - the page whose model line is the same - and among those a variant whose options name one plain, common colour comes before one whose options name a pattern, an invented shade, two colours or none; among equals, the first on the table.
- Then the fewest doubts of the first four kinds; then the plainest statement of the musts; then the fewest page doubts; then the page stating the most requirements in its options or facts - never the lower price unless they ranked by price; and when nothing separates two candidates, the one earlier on the table.

Step 3 - choose
- Choose the first of that ranking.
- When they asked for listings matching a phrase, every candidate carries it; when several fit equally, the first on the table (the store's order for the phrase) comes first.
- When nothing fits, say so, give three searches of three or four words for what to look for, and still choose the closest candidate.

Step 4 - reply and claims
- When the person asked a question, write a one-line reply in plain words.
- When a reason is required, write claims about your choice, copied from its page: the requested specification under the facts' own label with its value exactly as written, the price as a bare number, in_stock true, and the brand field exactly as written (a generic word such as no brand included). Those four, each true to the page, are what the order needs; only when the brand field is empty does one more fact whose value plainly states its own property take its place."""

DECIDE_TOOL = {"type": "function", "function": {
    "name": R_DECIDE,
    "description": "Your decision among the candidate variants, with the evidence it rests on.",
    "parameters": {"type": "object", "properties": {
        "candidates": {"type": "array", "maxItems": 6, "items": {"type": "object", "properties": {
            "key": {"type": "string", "description": "product_id::sku as the table writes it"},
            "against": {"type": "string", "description": "the strongest reason this may be the wrong item, twelve words at most"},
            "musts": {"type": "array", "items": {"type": "object", "properties": {
                "must": {"type": "string"},
                "verdict": {"type": "string", "enum": ["met", "unmet", "unknown"]},
                "quote": {"type": "string", "description": "the page's words you rely on, copied exactly, ten words at most; empty when nothing states it - a fact listing several values of one property states none unless the options pin one"}},
                "required": ["must", "verdict", "quote"]}},
            "ranks": {"type": "array", "items": {"type": "object", "properties": {
                "step": {"type": "string"}, "quote": {"type": "string"}, "number": {"type": "number"}},
                "required": ["step", "quote", "number"]},
                "description": "only when the person gave a ranking rule: each step's value as this variant's options or the fact under that step's own label states it, quoted, and as a number; empty when neither states it"},
            "preferences_met": {"type": "array", "items": {"type": "string"}},
            "doubts": {"type": "object", "properties": {
                "another_kind": {"type": "string", "description": "the page's words showing another kind of thing or a ruled-out form, options naming a consumable, refill, part or accessory included; empty when none - for the preferred maker's listing on the named department, only words of its facts or options"},
                "look_alike": {"type": "string", "description": "only when it imitates a maker or model the person named, or they want a reason: a brand or model spelled with changed characters, as the page spells it; empty otherwise"},
                "other_model": {"type": "string", "description": "only when the person named a model: the model line naming another; empty otherwise"},
                "restored": {"type": "string", "description": "the title's words offering a refurbished or otherwise restored unit; empty when none"},
                "page": {"type": "string", "description": "places on this page contradicting each other, a few words; a price only when the same maker and model line stands on the table at many times it; empty when none"}},
                "required": ["another_kind", "look_alike", "other_model", "restored", "page"]},
            "fits": {"type": "boolean"}},
            "required": ["key", "against", "musts", "doubts", "fits"]}},
        "ranking": {"type": "array", "items": {"type": "string"}, "description": "the fitting keys, best first"},
        "choice": {"type": "string", "description": "product_id::sku of the variant to buy"},
        "why": {"type": "string", "description": "why this variant and no other, one sentence"},
        "none_fit": {"type": "boolean"},
        "searches": {"type": "array", "items": {"type": "string"}},
        "reply": {"type": "string"},
        "claims": {"type": "array", "items": {"type": "object", "properties": {
            "field": {"type": "string"}, "value": {"type": "string"}}, "required": ["field", "value"]}}},
        "required": ["candidates", "choice", "why"]}}}

DECIDE_TOOL_NO_CLAIMS = {"type": "function", "function": {**DECIDE_TOOL["function"], "parameters": {**DECIDE_TOOL["function"]["parameters"], "properties": {
    k: v for k, v in DECIDE_TOOL["function"]["parameters"]["properties"].items() if k != "claims"}}}}

QUICK_TOOL = {"type": "function", "function": {
    "name": R_QUICK,
    "description": "The variant to buy.",
    "parameters": {"type": "object", "properties": {
        "choice": {"type": "string", "description": "product_id::sku of the variant to buy, as the table writes it"},
        "why": {"type": "string", "description": "why, twelve words at most"}},
        "required": ["choice", "why"]}}}
QUICK_PROMPT = "Answer now with the quick tool only: the key of the variant to buy under the rules above, and why in a few words."

# ----------------------------------------------------------------------------------------------- cite
CITE_RULES = ROLE_PREAMBLE + """
Your job: write the justification for one order - short claims about the ordered variant, each copied from its page.
- A claim's field is price, in_stock, brand, or a label from the page's facts. Its value is exactly as the page or the latest reading writes it: the requested specification under the facts' own label with its value as written, the latest price as a bare number, in_stock true, and the brand field.
- The order needs the requested specification, the price, the stock and one more supported reason: write those four, each true to the page, and nothing more. The fourth is the brand field exactly as written, a generic seller word such as no brand included; only when the brand field is empty, one more fact whose value plainly states its own property (an amount with its unit for a measure - never a label whose value names something else) takes its place."""

CITE_TOOL = {"type": "function", "function": {
    "name": R_CITE,
    "description": "The claims of the order, each copied from the ordered variant's page.",
    "parameters": {"type": "object", "properties": {"claims": {"type": "array", "items": {"type": "object", "properties": {
        "field": {"type": "string"}, "value": {"type": "string"}}, "required": ["field", "value"]}}},
        "required": ["claims"]}}}

# ----------------------------------------------------------------------------------------------- model lines
LINES_RULES = ROLE_PREAMBLE + """
The person named the model they want, and perhaps its colour. Below are listings the store showed, each with its brand field, model line, this variant's options and facts.
Two questions:
1. Reading the model lines alone: which listings' model line spells the code they wrote, character for character apart from spaces and case (a model line ending in k200 spells K200)? A title or option that merely resembles the code does not make a listing that model; a model line spelling another code makes it another model; a model line naming several codes ('k200/k310') is not that one model when another listing's model line writes the code alone.
2. When they named a colour: which variants' options or colour fact write that colour as they wrote it - alone or joined to other words ('k200-blue' writes blue)?
Answer with the tool only, by keys; none when no page spells it."""

LINES_TOOL = {"type": "function", "function": {"name": R_LINES, "description": "The listings whose model line spells the named code, and the variants in the named colour.",
    "parameters": {"type": "object", "properties": {
        "model_keys": {"type": "array", "items": {"type": "string"}, "description": "product_id::sku of every variant whose page's model line writes the code, case and spaces aside"},
        "colour_keys": {"type": "array", "items": {"type": "string"}, "description": "product_id::sku of every variant whose options or colour fact write the named colour"}},
        "required": ["model_keys", "colour_keys"]}}}

# ----------------------------------------------------------------------------------------------- names
NAMES_RULES = ROLE_PREAMBLE + """
The person named, by name, the candidates they will choose among.
For each name, find in the list below the one listing that is that candidate: the listing whose page spells the whole name, character for character (a hyphen, a space or a mark such as '|' is part of it) - its brand field followed by its model line, its brand field followed by the first words of its title, or the first words of its title alone.
- A page spelling only part of the name - a model line holding some of its words, a title holding it after other words - is not the candidate while another page spells all of it. When several pages spell all of it, the one whose brand field and model line spell it comes first.
- Several listings may sell the same product under other brand fields, model lines or titles: only the one whose page spells the name is the candidate.
- When no listing spells a name, give that name no key.
Answer with the tool only."""

NAMES_TOOL = {"type": "function", "function": {
    "name": R_NAMES,
    "description": "The listing each named candidate is.",
    "parameters": {"type": "object", "properties": {"candidates": {"type": "array", "items": {"type": "object", "properties": {
        "name": {"type": "string", "description": "the name as the person wrote it"},
        "key": {"type": "string", "description": "the key of the listing whose page spells that name, or an empty string"}},
        "required": ["name", "key"]}}}, "required": ["candidates"]}}}

# ----------------------------------------------------------------------------------------------- spell
SPELL_RULES = ROLE_PREAMBLE + """
The shopper named a model code, and the store's search returned no listing for it as they wrote it. Sellers spell codes their own way: words run together or apart, a space or hyphen before the digits, the maker's name in front.
Write three short store searches, each the item with the code spelled another way: the code's words apart (BREWMATE20: brew mate 20), the code split before its digits, and the code's distinctive part alone with the item.
Answer with the tool only."""

SPELL_TOOL = {"type": "function", "function": {"name": R_SPELL, "description": "Three searches for a model code spelled as sellers write it.",
    "parameters": {"type": "object", "properties": {"searches": {"type": "array", "items": {"type": "string"}, "maxItems": 3}}, "required": ["searches"]}}}

# ----------------------------------------------------------------------------------------------- questions to the shopper
ASK_HIDDEN = "What will you use it for?"
ASK_SHELF = ("Before I choose: which store category should I look in for this, and is there any other firm requirement "
             "I should keep to?")


WEIGH_RULES = ROLE_PREAMBLE + """
You read one shopping request and look for a single thing: two properties the shopper would LIKE the item to have, said as wishes, where the shopper is unsure both can be had - or says so of the second one alone ('ideally it would be oak; a Northwind would be nice too, if that is even possible'; 'I'd love teal, and also a Northwind, but I am skeptical both fit this price'; 'the finish has to be matte - and I hope for a Northwind as well, not sure both can happen'; 'the finish is matte. Also, a Northwind would be great, though the pair may be too much to hope for'). The pair is the two properties the doubt speaks of - the one named just before the doubt and the one named with it - also when the first of them is said plainly.
- Never one of the two: the item's name, the price limit, being in stock, and what they want the most or the least of (the biggest capacity, the longest, the most pieces, the cheapest). Requirements stated elsewhere in the request, away from the doubt, are not part of the pair either.
- For each of the two give its value, copied word for word from the request, and the name of the property the value belongs to, in the request's own words when it names one (material, colour, voltage, desk design), else the plain name a shopper would use for it. A maker or brand name has the property name brand.
- weighed is true only when the request holds such a pair. With one wish, or none, weighed is false and both stay empty.
- money_words: the words or signs a shopper texting casually might put after or before an amount of the request's currency (its code, its everyday name in singular and plural, its sign), lower case, at most six.
- purposes: every separate thing the request says the purchase is for (a use, an occasion, a person it is for, something it replaces or must go with, a plan it belongs to), each copied word for word, in the order given. Most requests name one; some name two ('it is for X, and also for Y'). Empty when it names none."""

WEIGH_TOOL = {"type": "function", "function": {
    "name": R_WEIGH, "description": "The two wished properties the request doubts it can have together, if it holds such a pair.",
    "parameters": {"type": "object", "properties": {
        "weighed": {"type": "boolean"},
        "first": {"type": "object", "properties": {"property": {"type": "string"}, "value": {"type": "string"}}, "required": ["property", "value"]},
        "second": {"type": "object", "properties": {"property": {"type": "string"}, "value": {"type": "string"}}, "required": ["property", "value"]},
        "purposes": {"type": "array", "items": {"type": "string"}},
        "money_words": {"type": "array", "maxItems": 6, "items": {"type": "string"}}},
        "required": ["weighed", "first", "second", "purposes", "money_words"]}}}


CONFIRM_RULES = ROLE_PREAMBLE + """
The shopper has just written a line that changes a requirement on the item. Write the assistant's reply to that line: one plain sentence that confirms the change.
- Say what is required now and what it replaces, naming the property the way the shopper's line does and giving both values exactly as given to you ('Yes, the lid is now glass instead of steel, and everything else stays as it was.'). For a requirement that was added or dropped, say that instead.
- Begin with 'Yes,' and end by saying that everything else stays as it was. Nothing about money: no spending limit, no budget, no price.
- A statement only: no question, no request, no product, no promise, no other requirement, no price of any item."""

CONFIRM_TOOL = {"type": "function", "function": {
    "name": R_CONFIRM, "description": "The one-sentence reply that confirms the changed requirement.",
    "parameters": {"type": "object", "properties": {"reply": {"type": "string"}}, "required": ["reply"]}}}


ATTRIBUTE_RULES = ROLE_PREAMBLE + """
The shopper named two things the purchase is for. Asked about the first, they told one hidden requirement; the second one usually comes with another hidden requirement on a different property of the item, which they tell only when asked about that property by name.
You get the request, what is already required, the second purpose, and the property names that listings of this kind state (with example values).
Name up to three properties the second requirement most plausibly concerns, likeliest first, each as the plain name a shopper would use in a question (colour, material, pattern, piece count, size, voltage ...). Colour and piece count are always possible even when no listing names them.
Never a property that is already required, never the brand, the price, the stock, the model, the warranty or the condition."""

ATTRIBUTE_TOOL = {"type": "function", "function": {
    "name": R_ATTRIBUTE, "description": "The properties a second hidden requirement most plausibly concerns, likeliest first.",
    "parameters": {"type": "object", "properties": {"properties": {"type": "array", "maxItems": 3, "items": {"type": "string"}}}, "required": ["properties"]}}}


COLOUR_LOOSE = "For a colour, a wording that sellers use for that same colour family counts."
COLOUR_STRICT = "For a colour, only another name sellers use for that very colour counts (grey = gray; beige = cream); a different colour never does, however close. When the required value has several words, the wording has to carry all of them."
SAME_RULES = ROLE_PREAMBLE + """
The shopper requires one value of one property of the item. No listing read so far writes that value in the shopper's words. You get the requirement and wordings copied from the listings (fact values and variant options).
Pick the wordings that state the very same value in another form: the same amount in another unit or notation (2 litres = 2000 ml = 2 l; 12 inch = 30.48 cm), the name a seller uses for the same thing (full hd = 1080p), a spelling variant, or the value with its property word attached (single = single slot). COLOUR_RULE_HERE
For every picked amount also give one_unit_is: how many of the shopper's unit make one unit of the wording (a wording in inches for a requirement in cm: 2.54; in ml for litres: 0.001; the same unit: 1). It is checked by multiplying, so never leave it at 0 for an amount.
Strict: a different amount, a range that merely contains it, a similar but different thing, or a wording about another property does not count. When none states it, return an empty list. Copy each picked wording exactly as given.""".replace("COLOUR_RULE_HERE", COLOUR_STRICT if STRICT_COLOUR else COLOUR_LOOSE)

SAME_TOOL = {"type": "function", "function": {
    "name": R_SAME, "description": "The page wordings that state the required value in another form.",
    "parameters": {"type": "object", "properties": {"same": {"type": "array", "items": {"type": "object", "properties": {
        "wording": {"type": "string", "description": "copied exactly as given"},
        "one_unit_is": {"type": "number", "description": "for an amount: how many of the shopper's unit one unit of this wording is (1 when it is the same unit); 0 for a value that is no amount"}},
        "required": ["wording", "one_unit_is"]}}}, "required": ["same"]}}}


# =============================================================================================== episode state
Key = Tuple[str, str]


def key_text(key: Key) -> str:
    return "%s::%s" % key


class _State:
    """What the episode knows: the store's answers, the shopper's words, the cart."""

    def __init__(self, problem: Dict[str, Any]) -> None:
        env = problem["environment"]
        view = env["policy_view"]
        self.problem_id = str(problem.get("problem_id") or "problem")
        self.watch = Stopwatch()
        self.models = ModelPool(self.watch)
        self.request = str(view["query"])
        self.cur = (re.findall(r"\d\s*([A-Z]{3})\b", self.request) or ["PHP"])[0]
        self.link = StoreLink(dict(env["binding"]), self.problem_id, int(view["max_steps"]))
        self.tools: Dict[str, Dict[str, Any]] = {}
        for tool in view["tools"]:
            fn = tool.get("function") if isinstance(tool, dict) else None
            if isinstance(fn, dict) and isinstance(fn.get("name"), str):
                self.tools[fn["name"]] = fn.get("parameters") if isinstance(fn.get("parameters"), dict) else {}
        self.per_turn = max(1, min(int(view.get("max_calls_per_turn") or 1), 16))
        self.claims_needed = "justification" in (self.tools.get(T_ORDER, {}).get("required") or [])
        self.rec: Dict[str, Any] = {}
        self.request_keys = {low(k) for k in keys_written(self.request)}
        self.messages: List[str] = []
        self.read_upto = 0
        self.question_open = False
        self.asked = False
        self.asked_texts: List[str] = []
        self.owed: List[str] = []            # shopper lines since our last message that call for an answer
        self.reply_due = ""
        self.shelf_heard = ""
        self.change_notes: List[Dict[str, Any]] = []
        self.priority_pair: Tuple[str, str] = ("", "")   # the 'which matters more' question and the shopper's answer
        self.priority_sides: Tuple[str, str] = ("", "")
        self.waived: List[str] = []          # the side of a choice the shopper let go
        self.weighed: List[Tuple[str, str]] = []   # (property, value) of the two wishes the request doubts it can have together
        self.weighing: Optional[Thread] = None
        self.confirmed_text = ""           # the confirmation of their changes as it was sent
        self.weigh_answered = False
        self.weigh_checked = False           # the weighed pair was checked against what they rank by
        self.purposes: List[str] = []        # what the request says the purchase is for, in its words
        self.money_words: List[str] = []     # how a shopper may write the currency in casual text, as the weigh role gave it
        self.survey = 0                      # how many fitting options they asked to be looked over
        self.same_as: Dict[str, set] = {}    # per requirement: page wordings that state its value in another form
        self.none_fit_said = False           # the decide role said that no candidate meets every requirement
        self.told_lines: List[str] = []      # their answers to our use and property questions
        self.same_tries: Dict[str, List[int]] = {}   # per requirement: how many pages were read at each asking
        self.shelf_pages_seen = -1
        self.shelf_guess = ""
        self.vocab_cache: Dict[str, Any] = {}
        self.change_log: List[Dict[str, Any]] = []
        # store observations
        self.pages: Dict[str, Dict[str, Any]] = {}
        self.page_order: List[str] = []
        self.live: Dict[Key, Tuple[Any, Any]] = {}
        self.rows: Dict[str, Dict[str, Any]] = {}
        self.row_order: List[str] = []
        self.search_log: List[Tuple[str, List[str]]] = []
        self.sources: Dict[str, List[str]] = {}
        # rows worth reading first
        self.maker_rows: List[str] = []
        self.figure_rows: List[str] = []
        self.model_rows: List[str] = []
        self.colour_rows: List[str] = []
        self.maybe_makers: List[str] = []
        self.maker_filtered: set = set()
        self.family_query = ""
        # evidence and decisions
        self.copies: Dict[Key, Dict[str, Any]] = {}
        self.copied_pages: set = set()
        self.cart: List[Key] = []
        self.first_add: Optional[Key] = None
        self.pages_before_add = 0
        self.lost: set = set()
        self.last_answer: Optional[Dict[str, Any]] = None
        self.backups: List[Key] = []
        self.intended: Optional[Key] = None   # the listing chosen on the whole evidence, before any stand-in is carted
        self.reply = ""
        self.claims_by_key: Dict[Key, List[Any]] = {}
        self.changed: List[Dict[str, Any]] = []
        self.dropped: List[Dict[str, Any]] = []
        self.budget_fell = False
        self.price_before_add: Optional[float] = None
        self.alt_searches: List[str] = []
        self.rank_cache: Dict[Tuple[Key, str], Optional[float]] = {}
        self.rank_unit: Dict[Tuple[Key, str], str] = {}
        self.rank_converted: set = set()
        self.rank_settled: set = set()
        self.list_widened = False
        self.spelled: set = set()
        self.spelled_in_colour: set = set()
        self.shelf_found = ""
        self.widened = 0
        self.swept: List[str] = []
        self.grades: Dict[Any, float] = {}

    # ------------------------------------------------------------------------------ reading the record
    def declared(self, name: str) -> Dict[str, Any]:
        return self.tools.get(name, {}).get("properties") or {}

    def budget(self) -> Optional[float]:
        return as_number(self.rec.get("max_price"))

    def musts(self) -> List[Dict[str, Any]]:
        # being in stock, or available, is checked on every variant by the store's own reading: it is no requirement to match
        idle = lambda m: as_number(m.get("value")) is None and set(stems("%s %s" % (m.get("words") or "", m.get("text") or ""))) <= {
            "in", "stock", "instock", "available", "currently", "now", "right", "it", "is", "must", "be", "that", "s"}
        # nor is the reason for buying, which the record role sometimes copies as a requirement: a long clause of the request
        reason = lambda m: as_number(m.get("value")) is None and len(stems(self.must_words(m))) >= 5 and appears(self.must_words(m), self.request)
        # nor is a word of the item's own name ("casual" of a casual bag): the shelf already answers for it
        named = set(stems(self.shelf_found))
        naming = lambda m: as_number(m.get("value")) is None and not str(m.get("property") or "").strip() and bool(named) and bool(stems(self.must_words(m))) and set(
            stems(self.must_words(m))) <= named
        # nor the purpose of the purchase copied as an occasion: a clause of the request recorded as a use
        said_as_purpose = lambda m: (("occasion" in low(m.get("property")) or "purpose" in low(m.get("property"))) and as_number(m.get("value")) is None
                                     and len(low(self.must_words(m)).split()) >= 2 and appears(self.must_words(m), self.request))
        # nor the item itself, copied whole as a requirement ("an in-stock casual bag")
        filler = set(stems("in stock instock available currently now right a an the that s is"))
        item = set(stems(self.rec.get("product"))) - filler
        whole = lambda m: as_number(m.get("value")) is None and bool(item) and item <= set(stems(self.must_words(m))) and not (
            set(stems(self.must_words(m))) - filler - item)
        kept = [m for m in self.rec.get("musts") or [] if isinstance(m, dict) and m.get("text") and not idle(m) and not reason(m) and not naming(m)
                and not said_as_purpose(m) and not whole(m)]
        question, answer = self.priority_pair
        if question and answer:
            # they said which of the two matters more: that one is required from now on, the other one is waived
            # "4pcs" and "4 pcs" are one value: a figure and the word after it are read apart on both sides
            apart = lambda text: re.sub(r"(?<=\d)(?=[a-z])", " ", low(text))
            told = lambda words, label="": bool(stems(words)) and (says_words(apart(answer), stems(apart(words))) or (
                bool(stems(label)) and says_words(answer, stems(label))))
            asked = lambda words: bool(stems(words)) and says_words(apart(question), stems(apart(words)))
            sides = [m for m in kept if asked(self.must_words(m))]
            wished = [w for w in self.wishes() if asked(self.must_words(w)) and not any(low(self.must_words(w)) == low(self.must_words(m)) for m in kept)]
            brands = [b for b in self.preferences("maker") if asked(b) and not any(low(b) == low(self.must_words(m)) for m in kept)]
            chosen = [m for m in sides if told(self.must_words(m), m.get("property"))]
            won = [w for w in wished if told(self.must_words(w), w.get("property"))]
            named = [b for b in brands if told(b, "brand")]
            known = {low(self.must_words(x)) for x in sides + wished} | {low(b) for b in brands}
            for label, value in self.weighed:
                if low(value) in known:
                    continue
                if label == "brand":
                    brands.append(value)
                    named += [value] if told(value, "brand") else []
                else:
                    wish = {"text": value, "words": value, "property": label, "relation": "exact", "value": None, "unit": ""}
                    wished.append(wish)
                    won += [wish] if told(value, label) else []
            if 0 < len(chosen) + len(won) + len(named) < len(sides) + len(wished) + len(brands):
                kept = [m for m in kept if m not in sides or m in chosen] + won + [
                    {"text": b, "words": b, "property": "brand", "relation": "exact", "value": None, "unit": ""} for b in named]
                self.waived = [low(self.must_words(x)) for x in sides + wished if x not in chosen and x not in won] + [low(b) for b in brands if b not in named]
        soft = [as_number(next(iter(figures_in(v)), (None, ""))[0]) for _, v in self.weighed] + [as_number(w.get("value")) for w in self.rec.get("wishes") or [] if isinstance(w, dict)]
        kept = [m for m in kept if not (m.get("counted") and as_number(m.get("value")) in soft)]
        priced = lambda m: "price" in low(m.get("property")) or self.cur.lower() in low(m.get("text")).split()
        kept = [m for m in kept if not priced(m)]    # the spending limit is checked on its own, never matched on a page
        single = []
        for m in kept:
            v = as_number(m.get("value"))
            if v is not None and any(as_number(o.get("value")) == v and same_unit(low(o.get("unit")), low(m.get("unit"))) for o in single):
                continue                             # the same amount written twice (1 l, 1 liter) is one requirement
            single.append(m)
        kept = single
        for m in kept:
            if str(m.get("unit") or "").strip() in ('"', "''", "”", "″", "in", "in."):
                m["unit"] = "inch"                   # 5" is 5 inch
        return kept

    def figure_musts(self) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        for m in self.musts():
            if as_number(m.get("value")) is not None and not any(
                    as_number(o.get("value")) == as_number(m.get("value")) and low(o.get("unit")) == low(m.get("unit")) for o in out):
                out.append(m)
        return out

    @staticmethod
    def is_key(item: Any) -> bool:
        return "::" in str(item) and str(item).split("::")[0].strip().isdigit()

    def named_keys(self) -> set:
        return {low(c) for c in self.rec.get("candidates") or [] if self.is_key(c)} | self.request_keys

    def named_names(self) -> List[str]:
        return [str(c) for c in self.rec.get("candidates") or [] if not self.is_key(c)]

    def wants_reason(self) -> bool:
        return bool(self.claims_needed or self.rec.get("wants_reason"))

    def preferences(self, *kinds: str) -> List[str]:
        return [str(p.get("text")) for p in self.rec.get("prefer") or [] if isinstance(p, dict) and p.get("text") and p.get("kind") in kinds]

    def makers(self) -> List[str]:
        named = self.preferences("maker")
        others = self.preferences("maker", "model", "colour", "color", "other")
        return named or [w for w in self.maybe_makers if any(low(t) == low(w) for t in others)]

    def must_words(self, must: Dict[str, Any]) -> str:
        """The value of a requirement as the shopper wrote it."""
        if str(must.get("words") or "").strip():
            # the value alone: a verb copied in front of it ("uses honey") is no part of what a listing states
            said = str(must["words"]).strip().split()
            while len(said) > 1 and low(said[0]) in ("uses", "use", "using", "with", "has", "have", "having", "contains", "containing", "is", "are"):
                said = said[1:]
            return " ".join(said)
        if as_number(must.get("value")) is not None:
            return ("%g %s" % (as_number(must.get("value")), must.get("unit") or "")).strip()
        return str(must.get("text") or "")

    def models_named(self) -> List[str]:
        return self.preferences("model")

    def colours_named(self) -> List[str]:
        return self.preferences("colour", "color")

    def phrase_words(self) -> set:
        return token_set(self.rec.get("phrase")) if self.rec.get("phrase") else set()

    def phrase_carried(self, record: Dict[str, Any]) -> bool:
        phrase = token_set(record.get("phrase")) if record.get("phrase") else set()
        return bool(phrase) and sum(1 for row in self.rows.values() if phrase <= word_set(row.get("title"))) >= 3

    def buyable(self, key: Key) -> bool:
        in_stock, price = self.live.get(key, (None, None))
        return in_stock is not False and not over_budget(price, self.budget()) and (
            not self.named_keys() or key_text(key) in self.named_keys() or self.list_widened)

    def late(self) -> bool:
        return (self.watch.elapsed() > CLOSING_SECONDS or self.link.turns_left() <= 3 or self.link.dead
                or self.models.spent > EPISODE_SPEND_CAP)

    def shaped(self, name: str, args: Dict[str, Any], cap: Optional[float] = None) -> Dict[str, Any]:
        """A store call shaped to the tool's schema: in stock, ten rows, a price ceiling on filters."""
        declared = self.declared(name)
        args = {k: v for k, v in args.items() if k in declared and v not in (None, "")}
        if "in_stock" in declared:
            args["in_stock"] = True
        if "k" in declared:
            args["k"] = 10
        if name == T_FILTER and "max_price" in declared:
            ceiling = [v for v in (cap, self.budget()) if v is not None]
            if ceiling:
                args["max_price"] = round(min(ceiling), 2)
        return {"name": name, "args": args}

    # ------------------------------------------------------------------------------ talking to the store
    def send(self, calls: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        if self.reply_due and T_MESSAGE in self.tools and not any(c["name"] == T_ORDER for c in calls):
            # a changed requirement is answered at once, in its own terms, as a statement
            calls = [{"name": T_MESSAGE, "args": {"content": self.reply_due}}] + list(calls)
            self.reply_due = ""
        calls = [c for c in calls if c["name"] in self.tools][:self.per_turn]
        if not calls or self.link.done or self.link.turns_left() <= 0:
            return []
        turn = self.link.turn
        result = self.link.call(calls)
        if result is None:
            raise RuntimeError("the store did not answer")
        self.link.dialogue.append({"role": "environment", "turn": turn, "request": calls, "result": result})
        observations = []
        for i, call in enumerate(calls):
            outcome = result["calls"][i] if i < len(result["calls"]) and isinstance(result["calls"][i], dict) else {}
            step = outcome.get("observation") if isinstance(outcome.get("observation"), dict) else {}
            if step.get("done") is True:
                self.link.done = True
            obs = step.get("observation") if isinstance(step.get("observation"), dict) else {}
            if not step.get("error") and not obs.get("error"):
                self.absorb(call, obs)
            observations.append(obs)
        said = result.get("user_message")
        text = str(said.get("content") or "").strip() if isinstance(said, dict) else ""
        if text:
            self.messages.append(text)
            self.question_open = "?" in text
            answer = any(c["name"] == T_MESSAGE and "?" in str(c["args"].get("content") or "") for c in calls)
            asked_priority = next((str(c["args"].get("content") or "") for c in calls if c["name"] == T_MESSAGE and "matters more" in low(c["args"].get("content"))), "")
            if asked_priority:
                self.priority_pair = (asked_priority, text)
            lines = [x.strip() for x in text.split("\n") if x.strip()]
            if answer and lines and not asked_priority:
                self.told_lines.append(lines[0])     # their answer to a question of ours about the use or a property
            # a line of theirs we did not ask for is answered before the order; after the answer to a question of ours,
            # whatever else the same message carries is such a line too
            self.owed += lines[1:] if answer else lines
        return observations

    def absorb(self, call: Dict[str, Any], obs: Dict[str, Any]) -> None:
        name, args = call["name"], call["args"]
        key = (str(args.get("product_id") or ""), str(args.get("sku") or ""))
        if name in (T_SEARCH, T_FILTER):
            rows = [r for r in obs.get("results") or [] if isinstance(r, dict)]
            source = ("search %s" % encode(str(args.get("query") or "")) if name == T_SEARCH
                      else "filter %s" % encode({k: args[k] for k in ("category", "brand") if args.get(k)}))
            for row in rows:
                pid = str(row.get("product_id"))
                if pid not in self.rows:
                    self.rows[pid] = row
                    self.row_order.append(pid)
                if source not in self.sources.setdefault(pid, []):
                    self.sources[pid].append(source)
                self.note_live(pid, row.get("sku"), row.get("in_stock"), row.get("price"))
            if name == T_SEARCH:
                self.search_log.append((str(args.get("query") or ""), [str(r.get("product_id")) for r in rows]))
        elif name in (T_VIEW, T_COMPARE):
            for page in ([obs] if name == T_VIEW else obs.get("compared") or []):
                if isinstance(page, dict) and page.get("product_id"):
                    pid = str(page["product_id"])
                    if pid not in self.pages:
                        self.page_order.append(pid)
                    self.pages[pid] = page
                    for v in page.get("variants") or []:
                        if isinstance(v, dict):
                            self.note_live(pid, v.get("sku"), v.get("in_stock"), v.get("price"))
        elif name == T_STOCK:
            self.note_live(key[0], key[1], obs.get("in_stock"), obs.get("price"))
        elif name == T_ADD:
            added = obs.get("added") if isinstance(obs.get("added"), dict) else {}
            if key not in self.cart:
                self.cart.append(key)
            if self.first_add is None:
                self.pages_before_add = len(self.page_order)
            self.first_add = self.first_add or key
            self.note_live(key[0], key[1], added.get("in_stock"), added.get("price"))
        elif name == T_MESSAGE:
            self.question_open = False

    def note_live(self, pid: Any, sku: Any, in_stock: Any, price: Any) -> None:
        if pid and sku and isinstance(in_stock, bool):
            self.live[(str(pid), str(sku))] = (in_stock, price)


# =============================================================================================== the record
class _Record:
    """The shopper's conditions: written by the record role, then guarded by code."""

    def heard_words(self) -> set:
        return word_set(self.request + " " + " ".join(self.messages))

    def ungrounded(self, record: Dict[str, Any]) -> List[str]:
        """Preferences, category or phrase the shopper never wrote (no word of three letters or more in common)."""
        heard = self.heard_words()
        texts = [str(p.get("text")) for p in record.get("prefer") or [] if isinstance(p, dict) and p.get("text")]
        texts += [str(record.get("category") or ""), str(record.get("phrase") or "")]
        return [t for t in texts if t and not any(len(w) >= 3 and w in heard for w in word_set(t))]

    def sums(self, text: Any) -> List[float]:
        """Amounts of money in a line: a number with the currency's code, or with a word or sign shoppers use for it."""
        found = money_in(str(text), self.cur)
        if self.weighing is not None and not self.money_words:
            self.weighing.join(timeout=8)
        for word in self.money_words:
            if low(word) == low(self.cur):
                continue
            mark = re.escape(word)
            for m in re.finditer(r"(\d[\d,]*(?:\.\d+)?)\s*%s(?![a-z])|%s\s*(\d[\d,]*(?:\.\d+)?)" % (mark, mark), low(text)):
                value = as_number((m.group(1) or m.group(2) or "").replace(",", ""))
                if value is not None and value not in found:
                    found.append(value)
        return found

    def plain_lines(self, messages: List[str]) -> List[str]:
        """Their lines one by one. A line that lowers the spending limit says only that: whatever else it repeats of the
        request was written before any later change and changes nothing."""
        first = money_in(self.request, self.cur)
        top = max(first) if first else None
        out = []
        for message in messages:
            for line in [x.strip() for x in str(message).split("\n") if x.strip()]:
                sums = self.sums(line)
                if top is not None and len(sums) == 1 and sums[0] < top:
                    out.append("My spending limit is now %s %s." % (money_text(sums[0]), self.cur))
                else:
                    out.append(line)
        return out

    def write_record(self) -> None:
        newest = "\n".join(self.plain_lines(self.messages[self.read_upto:]))
        history = "\n".join("- " + t for t in self.plain_lines(self.messages)) or "(nothing yet)"
        before = ("\n\nThe conditions as you wrote them before the newest message: %s" % encode(self.rec)) if self.rec else ""
        prompt = [{"role": "system", "content": RECORD_RULES},
                  {"role": "user", "content": "The shopper's request:\n%s\n\nWhat the shopper said since, oldest first:\n%s%s\n\nWrite the order conditions as they stand now." % (
                      self.request, history, before)}]
        answer = self.models.ask(R_RECORD, prompt, RECORD_TOOL)
        if answer is not None and self.ungrounded(answer):
            again = self.models.ask(R_RECORD, prompt, RECORD_TOOL)
            if again is not None and not self.ungrounded(again):
                answer = again
        kinds = lambda r: {p.get("kind") for p in r.get("prefer") or [] if isinstance(p, dict) and p.get("text")}
        if answer is not None and not self.rec and kinds(answer) & {"colour", "color"} and "model" not in kinds(answer):
            hint = ("Your conditions hold a colour preference but no model preference. Read the request again: when the shopper "
                    "names the thing they want in that colour, that name - a name or code, even one that reads like an amount - "
                    "is the model they prefer, a model preference and never a must. When they named no such thing, write the "
                    "same conditions again.")
            again = self.models.ask(R_RECORD, prompt + [{"role": "user", "content": "Your answer was: %s\n\n%s Answer again with the %s tool." % (
                encode(answer)[:4000], hint, R_RECORD)}], RECORD_TOOL)
            if again is not None and not self.ungrounded(again):
                answer = again
        if answer is not None and not self.rec and not [m for m in answer.get("musts") or [] if isinstance(m, dict) and m.get("text")] and not answer.get("candidates") and not answer.get("phrase"):
            hint = ("Your conditions hold no requirement on the item. Read the request again: a size, amount, count, colour, material, "
                    "pattern, make or any other property the shopper wants the item to have is a must - also when it stands right "
                    "beside the item's name (a basket, 10 l; a screw, 3pcs; a red cup). It belongs in musts, never in product. "
                    "When they truly named none, write the same conditions again.")
            again = self.models.ask(R_RECORD, prompt + [{"role": "user", "content": "Your answer was: %s\n\n%s Answer again with the %s tool." % (
                encode(answer)[:4000], hint, R_RECORD)}], RECORD_TOOL)
            if again is not None and not self.ungrounded(again):
                answer = again
        if answer is not None and self.ungrounded(answer):
            bad = set(self.ungrounded(answer))
            answer["prefer"] = [p for p in answer.get("prefer") or [] if not (isinstance(p, dict) and str(p.get("text")) in bad)]
            for name in ("category", "phrase"):
                if str(answer.get(name) or "") in bad:
                    answer[name] = ""
        if answer is not None and isinstance(answer.get("candidates"), list):
            heard = self.heard_words()
            kept = [c for c in answer["candidates"] if self.is_key(c) or any(len(w) >= 3 and w in heard for w in word_set(c))]
            kept = [str(c).replace("::", " ") if not self.is_key(c) else c for c in kept]
            answer["candidates"] = kept if len(kept) >= 2 else []
        old = dict(self.rec)
        if answer is not None:
            _, record = conform(answer, RECORD_TOOL["function"]["parameters"])
            record = {k: v for k, v in record.items() if v not in (None, "", []) and v is not False}
        else:
            record = dict(old) if old else {"product": " ".join(self.request.split()[:8]), "musts": [], "searches": [" ".join(self.request.split()[:8])]}
            if not old:
                amounts = money_in(self.request, self.cur)
                record["max_price"] = amounts[0] if len(amounts) == 1 else None
        if old:
            # a field the newest message did not touch keeps its value
            for name in ("product", "category", "musts", "max_price", "exclude", "prefer", "fall_back", "priorities", "candidates",
                         "phrase", "wants_reason", "update_promised", "wishes"):
                if record.get(name) in (None, "", []) and old.get(name) not in (None, "", []) and not (word_set(encode(old.get(name))) & word_set(newest)):
                    record[name] = old[name]
            if self.asked and self.messages:
                record.pop("unstated", None)
            record.pop("wants_reason", None)
            if old.get("wants_reason"):
                record["wants_reason"] = True
            cut = self.lower_limit("\n".join(self.messages[self.read_upto:]), as_number(old.get("max_price")))
            if cut is not None:
                record["max_price"] = cut
        elif record.get("max_price") is None:
            amounts = money_in(self.request, self.cur)
            if len(amounts) == 1:
                record["max_price"] = amounts[0]
        if isinstance(record.get("musts"), list):
            record["musts"] = [m for m in record["musts"] if not (isinstance(m, dict) and low(m.get("unit")) == low(self.cur))]
            for m in record["musts"]:
                if isinstance(m, dict):
                    m["unit"] = str(m.get("unit") or "").strip(" -–—/.,:;")
        # an amount left inside the item's name (screw & washer, 3pcs) is a requirement of its own
        name = str(record.get("product") or "")
        for word in re.findall(r"\b(\d+(?:\.\d+)?)\s?([a-zA-Z]{1,6})\b", name):
            value, unit = as_number(word[0]), word[1]
            musts_now = [m for m in record.get("musts") or [] if isinstance(m, dict)]
            if value is not None and not any(as_number(m.get("value")) == value and same_unit(low(m.get("unit")), low(unit)) for m in musts_now):
                record["musts"] = musts_now + [{"text": "%g%s" % (value, unit), "value": value, "unit": unit, "relation": "exact", "property": "", "words": "%g%s" % (value, unit)}]
        if re.search(r"\d", name):
            record["product"] = " ".join(w for w in name.split(",")[0].split() if not any(ch.isdigit() for ch in w)) or name
        # "a <thing> of the <kind> type": the thing is the item, the kind a requirement on it
        named = re.fullmatch(r"(.+?)\s+of\s+the\s+(.+?)\s+type", str(record.get("product") or "").strip(), flags=re.IGNORECASE)
        if named and appears(named.group(0), self.request):
            record["product"] = named.group(1).strip()
            kind = named.group(2).strip()
            listed = [m for m in record.get("musts") or [] if isinstance(m, dict)]
            if not any(says_words(self.must_words(m), stems(kind)) for m in listed):
                record["musts"] = listed + [{"text": "%s type" % kind, "value": None, "unit": "", "relation": "exact", "property": "%s type" % record["product"], "words": kind}]
        # a count of pieces said with the item ("order 2 pcs of ...") is a requirement the listing has to state
        if not old:
            listed = [m for m in record.get("musts") or [] if isinstance(m, dict)]
            for value, unit in figures_in(self.request):
                if unit.startswith("pc") or unit.startswith("piece"):
                    if not any(as_number(m.get("value")) == value and (low(m.get("unit")).startswith("p") or "piece" in low(m.get("property")) or "count" in low(m.get("property"))) for m in listed):
                        listed.append({"text": "%g pcs" % value, "value": value, "unit": "pcs", "relation": "exact", "property": "piece count", "words": "%g pcs" % value, "counted": True})
                        record["musts"] = listed
        if old:
            # what they tell in answer to our question about the use or a property is a requirement, however casually it
            # is said ("gotta be grey"): a preference or wish the record made of it becomes a must
            fresh = [x.strip() for m in self.messages[self.read_upto:] for x in str(m).split("\n") if x.strip()]
            said = " ".join(x for x in fresh if x in self.told_lines and not self.sums(x))
            if said:
                listed = [m for m in record.get("musts") or [] if isinstance(m, dict)]
                have = lambda words: any(low(self.must_words(m)) == low(words) for m in listed)
                kept_prefer = []
                for pref in record.get("prefer") or []:
                    text = str(pref.get("text") or "") if isinstance(pref, dict) else ""
                    if text and pref not in (old.get("prefer") or []) and appears(text, said) and not appears(text, self.request):
                        if not have(text):
                            kind = low(pref.get("kind"))
                            listed.append({"text": text, "value": None, "unit": "", "relation": "exact", "words": text,
                                           "property": "brand" if kind == "maker" else kind if kind.startswith("colo") else ""})
                    else:
                        kept_prefer.append(pref)
                kept_wishes = []
                for wish in record.get("wishes") or []:
                    words = self.must_words(wish) if isinstance(wish, dict) else ""
                    if words and wish not in (old.get("wishes") or []) and appears(words, said) and not appears(words, self.request):
                        if not have(words):
                            listed.append(dict(wish, relation="exact"))
                    else:
                        kept_wishes.append(wish)
                record["musts"], record["prefer"], record["wishes"] = listed, kept_prefer, kept_wishes
        logged = len(self.change_log)
        self.track_must_changes(record, old, newest)
        heard = normal(self.request + " " + " ".join(self.messages))
        for m in record.get("musts") or []:
            quote = normal(m.get("range_words") or "") if isinstance(m, dict) else ""
            if isinstance(m, dict) and m.get("relation") not in (None, "exact") and not (
                    quote and quote in heard and gives_value(quote, float(as_number(m.get("value")) or 0), low(m.get("unit")), "exact")):
                m["relation"] = "exact"      # a range only where the shopper's own range words are quoted
        if self.rows and record.get("phrase") and not self.phrase_carried(record):
            record.pop("phrase")
        if self.shelf_found:
            record["category"] = self.shelf_found      # the shelf the store's own filter answers to
        self.survey = max(self.survey, int(as_number(record.get("survey_count")) or 0))
        self.rec = record
        heard_lines = self.messages[self.read_upto:]
        self.read_upto = len(self.messages)
        notes = [c for c in (answer or {}).get("changes") or [] if isinstance(c, dict) and str(c.get("new") or c.get("old") or "").strip()]
        if TRACE_NOTES:
            self.link.dialogue.append({"role": "assistant", "content": "record %s" % encode({"heard": heard_lines, "owed": self.owed, "notes": (answer or {}).get("changes"),
                                       "musts": [[low(m.get("property")), self.must_words(m)] for m in self.musts()], "prefer": self.rec.get("prefer"), "wishes": self.rec.get("wishes"),
                                       "changed": [self.must_words(m) for m in self.changed], "dropped": [self.must_words(m) for m in self.dropped], "weighed": self.weighed})})
        notes = self.requirement_notes(notes)
        if not notes and old and heard_lines:
            # the record named no change, yet the requirements differ after a line of theirs we did not ask for:
            # the confirmation is built from that difference itself
            mine = []
            for entry in self.change_log[logged:]:
                new, was = entry.get("new"), entry.get("old")
                said_new = self.must_words(new) if new else ""
                line = next((x for x in self.owed if said_new and (says_words(x, stems(said_new)) or (
                    as_number((new or {}).get("value")) is not None and any(v == as_number(new.get("value")) for v, _ in figures_in(x))))), "")
                if new and line:
                    mine.append({"field": "musts", "new": said_new, "old": self.must_words(was) if was else "", "said": line})
            notes = self.requirement_notes(mine)
        if notes:
            # a line of theirs we did not ask for changed the conditions: confirm it in the record's own terms
            self.change_notes += notes
            self.reply_due = self.confirmation_from(notes)
            self.confirmed_text = self.reply_due

    def soft_sides(self) -> List[str]:
        """The things they would like but did not make firm, each named as the request names it: a wished property
        with its name before its value, a maker as a brand. In the order the request speaks of them."""
        heard_words = set(stems(self.request))
        def heard(thing: str) -> bool:
            long = [w for w in stems(thing) if len(w) >= 3] or stems(thing)
            return bool(long) and 2 * sum(w in heard_words for w in long) > len(long)
        firm = [stems(self.must_words(x)) for x in self.rec.get("musts") or [] if isinstance(x, dict) and x.get("text") and appears(self.must_words(x), self.request)]
        sides: List[Tuple[int, str]] = []
        seen: set = set()
        def note(value: str, label: str) -> None:
            value = " ".join(str(value).split())
            if not value or low(value) in seen or not heard(value):
                return
            seen.add(low(value))
            where = low(self.request).find(low(value))
            named = label and low(label) not in low(value)
            sides.append((where if where >= 0 else len(self.request), ("the %s %s" % (label, value)) if named else value))
        for p in self.rec.get("prefer") or []:
            if isinstance(p, dict) and p.get("text") and p.get("kind") == "maker":
                note(str(p["text"]), "brand")
        weighed = " ".join(str(item.get("question") or "") + " " + str(item.get("what") or "") for item in self.rec.get("ask") or []
                           if isinstance(item, dict) and item.get("kind") == "priority")
        for m in self.rec.get("musts") or []:
            # a thing the request both insists on and doubts ("it has to be oval - and I also hope for ...; not sure both can happen")
            if isinstance(m, dict) and m.get("text") and weighed and as_number(m.get("value")) is None and says_words(weighed, stems(self.must_words(m))):
                label = " ".join(low(m.get("property")).replace("_", " ").split())
                note(self.must_words(m), label if label and (label == "brand" or heard(label)) else "")
        for w in self.wishes():
            words = self.must_words(w)
            if any(f and set(f) == set(stems(words)) for f in firm):
                continue
            label = " ".join(low(w.get("property")).replace("_", " ").split())
            note(words, label if label and heard(label) else "")
        for p in self.rec.get("prefer") or []:
            if isinstance(p, dict) and p.get("text") and p.get("kind") in ("colour", "color"):
                note(str(p["text"]), "colour")
        return [text for _, text in sorted(sides, key=lambda x: x[0])]

    def weigh(self) -> None:
        """Ask once, beside the record, whether the request weighs two wishes against each other."""
        def work() -> None:
            try:
                answer = self.models.ask(R_WEIGH, [{"role": "system", "content": WEIGH_RULES},
                                                   {"role": "user", "content": "The shopper's request:\n%s" % self.request}], WEIGH_TOOL, deadline=40)
                self.weigh_answered = isinstance(answer, dict)
                if isinstance(answer, dict):
                    self.purposes = [" ".join(str(x).split()) for x in answer.get("purposes") or [] if str(x).strip() and appears(x, self.request)][:3]
                    self.money_words = [w for w in dict.fromkeys(low(x).strip() for x in answer.get("money_words") or []) if 1 <= len(w) <= 12 and not re.search(r"\d", w)][:6]
                if isinstance(answer, dict) and answer.get("weighed") is not True and re.search(r"\bboth\b", low(self.request)):
                    answer = self.models.ask(R_WEIGH, [{"role": "system", "content": WEIGH_RULES}, {"role": "user", "content": (
                        "The shopper's request:\n%s\n\nThe request speaks of 'both': name the two properties that word means." % self.request)}],
                        WEIGH_TOOL, deadline=40) or answer
                if not (isinstance(answer, dict) and answer.get("weighed") is True):
                    return
                pair = []
                for name in ("first", "second"):
                    side = answer.get(name) if isinstance(answer.get(name), dict) else {}
                    value, label = " ".join(str(side.get("value") or "").split()), " ".join(low(side.get("property")).replace("_", " ").split())
                    if value and appears(value, self.request):
                        pair.append((label, value))
                if len(pair) == 2 and low(pair[0][1]) != low(pair[1][1]):
                    self.weighed = pair
            except Exception:
                pass
        self.weighing = Thread(target=work, daemon=True)
        self.weighing.start()

    def weighed_pair(self, answer: Any) -> List[Tuple[str, str]]:
        pair = []
        for name in ("first", "second"):
            side = answer.get(name) if isinstance(answer, dict) and isinstance(answer.get(name), dict) else {}
            value, label = " ".join(str(side.get("value") or "").split()), " ".join(low(side.get("property")).replace("_", " ").split())
            if value and appears(value, self.request):
                pair.append((label, value))
        return pair if len(pair) == 2 and low(pair[0][1]) != low(pair[1][1]) else []

    def ranking_side(self) -> str:
        """The side of the weighed pair that is what they rank the options by (the biggest capacity), if one is."""
        ranked = [set(stems(p.get("text"))) for p in self.rec.get("priorities") or [] if isinstance(p, dict) and p.get("direction") in ("higher", "lower")]
        for label, value in self.weighed:
            if label == "brand" or figures_in(value):
                continue                             # a stated amount is a wish of its own, also on the property they rank by
            if any(r and ((bool(stems(label)) and set(stems(label)) <= r) or (bool(stems(value)) and set(stems(value)) <= r)) for r in ranked):
                return value
        return ""

    def weighed_sides(self) -> List[str]:
        if self.weighing is not None:
            self.weighing.join(timeout=20)
        wrong = self.ranking_side()
        if wrong and not self.weigh_checked:
            # what they want the most or the least of is how they rank, not a wish of the pair: the role is asked once more
            self.weigh_checked = True
            again = self.models.ask(R_WEIGH, [{"role": "system", "content": WEIGH_RULES}, {"role": "user", "content": (
                "The shopper's request:\n%s\n\n'%s' is what they want the most or the least of, so it is not one of the two. Name the two "
                "properties the doubt speaks of: the one stated just before it and the one named with it." % (self.request, wrong))}],
                WEIGH_TOOL, deadline=self.watch.elapsed() + 20)
            self.weighed = self.weighed_pair(again) if isinstance(again, dict) and again.get("weighed") is True else []
            if self.ranking_side():
                self.weighed = []
        return [("the %s %s" % (label, value)) if label and low(label) not in low(value) else value for label, value in self.weighed]

    def priority_question(self, again: bool = False) -> str:
        """Which of two wished things matters more. Two soft wishes in a request are a choice however it is worded."""
        pair = self.weighed_sides()
        if not pair and not self.weigh_answered:
            pair = self.soft_sides()[:2]         # the weigh role was silent: two soft wishes in the record stand in
        if len(pair) < 2:
            return ""
        self.priority_sides = (pair[0], pair[1])
        if again:
            return "If I can only get one of them, which matters more: %s, or %s?" % (pair[0], pair[1])
        return "Which of the two matters more to you: %s or %s?" % (pair[0], pair[1])

    def second_need(self) -> None:
        """A request that names two purposes: the first hidden requirement came with the use question; the second is
        told only to a direct question about its own property. Ask about one property at a time, likeliest first."""
        if self.weighing is not None:
            self.weighing.join(timeout=10)
        if (len(self.purposes) < 2 or self.weighed or T_MESSAGE not in self.tools or self.cart or self.named_keys() or self.phrase_words()
                or not any("use" in low(t) for t in self.asked_texts) or self.link.turns_left() < 14 or self.watch.elapsed() > HASTE_SECONDS - 40):
            return
        told = [m for m in self.musts() if not appears(self.must_words(m), self.request)]
        if len(told) != 1:
            return                                   # the use question told nothing, or two things already
        labels: Dict[str, List[str]] = {}
        for pid in self.page_order[:60]:
            for lab, val in ((self.pages.get(pid) or {}).get("facts") or {}).items():
                seen = labels.setdefault(str(lab).replace("_", " "), [])
                if len(seen) < 3 and str(val)[:40] not in seen:
                    seen.append(str(val)[:40])
        shown = "\n".join("- %s: %s" % (lab, "; ".join(vals)) for lab, vals in sorted(labels.items(), key=lambda kv: -len(kv[1]))[:30]) or "(none read yet)"
        have = "; ".join("%s %s" % (low(m.get("property")), self.must_words(m)) for m in self.musts())
        answer = self.models.ask(R_ATTRIBUTE, [{"role": "system", "content": ATTRIBUTE_RULES}, {"role": "user", "content": (
            "The shopper's request:\n%s\n\nAlready required: %s\n\nThe second purpose: %s\n\nProperties that listings of this kind state:\n%s" % (
                self.request, have or "(nothing)", self.purposes[1], shown))}], ATTRIBUTE_TOOL, deadline=self.watch.elapsed() + 14)
        taken = {w for m in self.musts() for w in stems(m.get("property"))}
        names = []
        for name in (answer or {}).get("properties") or []:
            name = " ".join(low(name).replace("_", " ").split())
            if name and 1 <= len(name.split()) <= 3 and not (set(stems(name)) & taken) and name not in names:
                names.append(name)
        for name in names[:SECOND_NEED_QUESTIONS]:
            before = encode(self.musts())
            question = "What %s do you need?" % name
            calls = [{"name": T_MESSAGE, "args": {"content": question}}] + [self.shaped(T_SEARCH, {"query": q}) for q in self.item_queries()[:2]]
            self.asked_texts.append(question)
            self.sort_rows(calls, self.send(calls))
            self.watching_budget(self.listen)
            if encode(self.musts()) != before or self.link.done or self.link.dead:
                break

    def side_answered(self) -> bool:
        question, answer = self.priority_pair
        if not (question and answer):
            return False
        return bool(set(w for side in self.priority_sides for w in stems(side) if len(w) >= 3 and w not in ("the", "brand")) & set(stems(answer)))

    def next_question(self, follow: bool = False) -> str:
        """The next question the record leaves open, a single question per message, two at most: with two soft wishes
        the priority question (once more in other words when the reply named neither), else the purpose question."""
        if len(self.asked_texts) >= 2:
            return ""
        asked = {low(t) for t in self.asked_texts}
        product = " ".join(str(self.rec.get("product") or "item").split()[:6])
        first = self.priority_question()
        if first:
            if low(first) not in asked and not any("matters more" in t for t in asked):
                return first
            if follow and not self.side_answered():
                second = self.priority_question(again=True)
                return second if low(second) not in asked else ""
            return ""
        purpose = "What will you use the %s for?" % product
        if low(purpose) not in asked and (not self.asked_texts or follow) and not any("will you use the" in t for t in asked):
            return purpose                           # asked once: their answer may rename the item, the question stays the same one
        return ""

    def track_must_changes(self, record: Dict[str, Any], old: Dict[str, Any], newest: str) -> None:
        same = lambda a, b: low(a.get("text")) == low(b.get("text")) or (
            as_number(a.get("value")) is not None and as_number(a.get("value")) == as_number(b.get("value")) and same_unit(low(a.get("unit")), low(b.get("unit"))))
        now = [m for m in record.get("musts") or [] if isinstance(m, dict)]
        before = [m for m in old.get("musts") or [] if isinstance(m, dict)] if old else []
        if not (old and newest):
            return
        changed = [m for m in now if not any(same(m, b) for b in before)]
        dropped = [m for m in before if not any(same(m, n) for n in now)]
        def said(text: Any, wanted: List[str], must: Optional[Dict[str, Any]] = None) -> bool:
            # an amount is said when its number stands in the text, however the unit is written (5g, 2 pieces)
            number = as_number(must.get("value")) if isinstance(must, dict) else None
            return says_words(text, wanted) or (number is not None and any(v == number for v, _ in figures_in(text)))
        # a requirement leaves only when the newest message states the value that replaces it, about the same property
        about = lambda m: low(m.get("property"))
        replaced = lambda d: any(said(newest, stems(self.must_words(c)), c) and (
            (about(c) and about(c) == about(d)) or (as_number(c.get("value")) is not None and as_number(d.get("value")) is not None
                                                     and same_unit(low(c.get("unit")), low(d.get("unit"))))) for c in changed)
        # ... or when that message itself speaks of it (any colour is fine; it no longer needs to be plastic)
        spoken = lambda d: (bool(stems(about(d))) and says_words(newest, stems(about(d)))) or said(newest, stems(self.must_words(d)), d)
        kept = [d for d in dropped if not replaced(d) and not spoken(d)]
        if kept:
            record["musts"] = now + kept
            now, dropped = now + kept, [d for d in dropped if d not in kept]
        changed = [c for c in changed if said(newest, stems(self.must_words(c)), c) or not before]
        if not (changed or dropped):
            return
        self.changed, self.dropped = changed, dropped
        entries = [{"new": c, "old": next((d for d in dropped if low(d.get("property")) == low(c.get("property"))), None)} for c in changed]
        entries += [{"new": None, "old": d} for d in dropped if not any(e["old"] is d for e in entries)]
        self.change_log += entries

        if len(dropped) == 1 and len(changed) == 1 and same_unit(low(dropped[0].get("unit")), low(changed[0].get("unit"))):
            # one value replaced another: the copies stay, their requirement takes the new name
            for row in self.copies.values():
                for cell in row["values"]:
                    if low(cell["requirement"]) == low(dropped[0].get("text")):
                        cell["requirement"] = str(changed[0].get("text"))
        elif changed:
            self.copied_pages.clear()

    def requirement_notes(self, notes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Of the changes the record noted, those a line of theirs made to a requirement: a value replaced or dropped,
        or one added by a line we did not ask for. What an answer to our own question added is no change to confirm."""
        owed = " ".join(normal(x) for x in self.owed)
        kept = []
        for c in notes:
            field, new, old = low(c.get("field")), " ".join(str(c.get("new") or "").split()), " ".join(str(c.get("old") or "").split())
            if "price" in field or "budget" in field or "?" in new + old or not ("must" in field or "requirement" in field or "categor" in field or not field):
                continue
            unasked = bool(normal(c.get("said"))) and normal(c.get("said")).rstrip(".!? ") in owed
            if not unasked and not (new and old and any(appears(new, x) for x in self.owed)):
                continue
            # the same first words on both sides ("weigh 5 g", "weigh 20 g") are the property, not the value
            one, two = new.split(), old.split()
            while len(one) > 1 and len(two) > 1 and low(one[0]) == low(two[0]):
                one, two = one[1:], two[1:]
            label = next((" ".join(low(m.get("property")).replace("_", " ").split()) for m in self.musts()
                          if says_words(" ".join(one), stems(self.must_words(m))) or low(self.must_words(m)).replace(" ", "") == low("".join(one))), "")
            kept.append({"field": field, "new": " ".join(one), "old": " ".join(two), "said": c.get("said"), "label": label})
        return kept

    def plain_confirmation(self, notes: List[Dict[str, Any]]) -> str:
        """A statement confirming the requirement changes the record noted for their newest line; it asks nothing back."""
        said = []
        for c in notes[-3:]:
            field, new, old = low(c.get("field")), " ".join(str(c.get("new") or "").split()), " ".join(str(c.get("old") or "").split())
            if "price" in field or "budget" in field or "?" in new + old or not ("must" in field or "requirement" in field or "categor" in field or not field):
                continue
            label = " ".join(str(c.get("label") or "").split())
            if new and old and low(new) != low(old):
                said.append("it is now %s instead of %s" % (new, old))
            elif new and not old:
                said.append("%s is now required as well" % new)
            elif old and not new:
                said.append("%s is no longer needed" % old)
        said = list(dict.fromkeys(said))
        if not said:
            return ""
        return "Yes: %s, and all the rest stays as it was." % " and ".join(said[-2:])

    def confirmation_from(self, notes: List[Dict[str, Any]]) -> str:
        """The confirmation in the shopper's own terms, written by the confirm role and checked: both values of each
        change stand in it and it asks nothing. The plain sentence stands in when the role is silent or fails the check."""
        plain = self.plain_confirmation(notes)
        swaps = [(" ".join(str(c.get("new") or "").split()), " ".join(str(c.get("old") or "").split())) for c in notes[-2:]]
        if not plain or self.watch.elapsed() > HASTE_SECONDS:
            return plain
        lines = [str(c.get("said") or "") for c in notes[-2:] if str(c.get("said") or "").strip()] or self.owed[-2:]
        lines = [x for line in lines for x in self.plain_lines([line]) if not money_in(x, self.cur)] or lines
        told = "\n".join("- now: %s; before: %s" % (new or "(dropped)", old or "(not required before)") for new, old in swaps)
        answer = self.models.ask(R_CONFIRM, [{"role": "system", "content": CONFIRM_RULES}, {"role": "user", "content": (
            "The shopper's line:\n%s\n\nThe change it makes:\n%s" % ("\n".join(dict.fromkeys(lines)), told))}], CONFIRM_TOOL,
            deadline=self.watch.elapsed() + 14)
        reply = " ".join(str((answer or {}).get("reply") or "").split())
        tight = lambda t: re.sub(r"[^a-z0-9]", "", low(t))
        whole = all(tight(v) in tight(reply) for pair in swaps for v in pair if v)
        if reply and whole and "?" not in reply and 20 <= len(reply) <= 220 and low(reply).startswith("yes") and not money_in(reply, self.cur) and "limit" not in low(reply):
            return reply
        return plain

    def confirmation(self, entries: List[Dict[str, Any]]) -> str:
        """A statement confirming what their line changed, from the conditions as now recorded; it asks nothing back."""
        said = []
        for e in entries[:2]:
            new, old = e.get("new"), e.get("old")
            if new is not None and old is not None:
                said.append("it is now %s instead of %s" % (self.must_words(new), self.must_words(old)))
            elif new is not None:
                said.append("%s is now required as well" % self.must_words(new))
            elif old is not None:
                said.append("%s is no longer needed" % self.must_words(old))
        if not said:
            return ""
        return "Yes: %s, and all the rest stays as it was." % " and ".join(said)

    def lower_limit(self, text: str, current: Optional[float]) -> Optional[float]:
        """A new spending limit: the one amount in the message below the current limit that is not a cart price."""
        prices = {as_number(self.live.get(k, (None, None))[1]) for k in self.cart}
        below = {a for a in self.sums(text) if current is not None and a < current and a not in prices}
        return below.pop() if len(below) == 1 else None

    def listen(self) -> bool:
        """Re-read the conditions when the shopper wrote; say whether anything that matters changed."""
        if self.read_upto >= len(self.messages) or self.watch.elapsed() > CLOSING_SECONDS:
            return False
        fields = ("musts", "max_price", "category", "prefer", "candidates", "phrase")
        before = encode({k: self.rec.get(k) for k in fields})
        self.write_record()
        return before != encode({k: self.rec.get(k) for k in fields})

    def watching_budget(self, step: Any) -> bool:
        before = self.budget()
        changed = step()
        after = self.budget()
        if before is not None and after is not None and after < before:
            self.budget_fell = True
        return bool(changed)

    def catch_up(self) -> None:
        if self.read_upto >= len(self.messages):
            return
        if self.watch.elapsed() < CLOSING_SECONDS:
            self.watching_budget(self.listen)
            return
        cut = self.lower_limit("\n".join(self.messages[self.read_upto:]), self.budget())
        if cut is not None:
            self.rec["max_price"] = cut
            self.budget_fell = True
        self.read_upto = len(self.messages)


# =============================================================================================== searching
class _Scout:
    """Which searches and filters to send, and which rows to open."""

    def figure_words(self, must: Dict[str, Any]) -> Tuple[str, str]:
        """The figure as the record's own searches wrote it (joined, apart); else built from value and unit."""
        value = float(as_number(must.get("value")))
        heard = self.request + " " + " ".join(self.messages)
        for m in re.finditer(r"(\d+(?:\.\d+)?)[\s-]?([A-Za-z]{1,12})", heard):
            # the amount as the shopper wrote it ("3 months", "3-month"), not a unit the record shortened on its own ("3 mo")
            if as_number(m.group(1)) == value and len(m.group(2)) > 3 and same_unit(low(m.group(2)), low(must.get("unit"))):
                said = "%s %s" % (m.group(1), low(m.group(2)))
                return said, said
        for query in self.rec.get("searches") or []:
            for word in str(query).split():
                m = re.fullmatch(r"(\d+(?:\.\d+)?)([^\W\d_]+)", word)
                if m and float(m.group(1)) == value and same_unit(low(m.group(2)), low(must.get("unit"))):
                    return word, "%s %s" % (m.group(1), m.group(2))
        unit = str(must.get("unit") or "").strip("- ")
        apart = ("%g %s" % (value, unit)).strip()
        return ("%g%s" % (value, unit) if len(unit) <= 3 else apart), apart

    def says_figure(self, text: Any) -> bool:
        return any(gives_value(text, float(as_number(m.get("value"))), low(m.get("unit")), str(m.get("relation") or "exact"))
                   for m in self.figure_musts())

    def item_queries(self) -> List[str]:
        """The item with its figure, joined and apart, and the first and last item word with the figure."""
        if self.phrase_words() or self.named_keys():
            return []
        product = " ".join(low(self.rec.get("product") or "").split()[:4])
        out: List[str] = []
        must = next(iter(self.figure_musts()), None)
        if product and must is not None and must.get("unit"):
            joined, apart = self.figure_words(must)
            out += ["%s %s" % (product, joined), "%s %s" % (product, apart)]
            long_words = [w for w in product.split() if len(w) > 2]
            if len(long_words) > 1:
                out += ["%s %s" % (long_words[0], joined), "%s %s" % (long_words[-1], joined)]
        elif product:
            out.append(product)
        category = low(self.rec.get("category")) if self.rec.get("category") else ""
        if category and category != product:
            out.append(category)
        return list(dict.fromkeys(out))[:3]

    def maker_queries(self, done: List[str], maker: str = "") -> List[str]:
        maker = maker or next(iter(self.makers()), "")
        if self.phrase_words() or not maker or not self.figure_musts():
            return []
        base = "%s %s" % (maker, str(self.rec.get("product") or "").strip())
        seen = {low(q) for q in done}
        return [q for q in dict.fromkeys("%s %s" % (base, w) for w in self.figure_words(self.figure_musts()[0])) if low(q) not in seen]

    def code_spellings(self, done: List[str]) -> List[str]:
        if not self.models_named() or T_SEARCH not in self.tools:
            return []
        answer = self.models.ask(R_SPELL, [{"role": "system", "content": SPELL_RULES}, {"role": "user", "content": "The item: %s. The code: %s." % (
            self.rec.get("product") or self.request[:60], self.models_named()[0])}], SPELL_TOOL)
        seen = {low(q) for q in done}
        return [str(q) for q in (answer or {}).get("searches") or [] if str(q).strip() and low(q) not in seen][:3]

    # ------------------------------------------------------------------------------ first look
    def first_look(self) -> None:
        calls: List[Dict[str, Any]] = []
        keyed = sorted({k.split("::")[0] for k in self.named_keys()})
        if keyed and T_COMPARE in self.tools:
            calls += [{"name": T_COMPARE, "args": {"product_ids": keyed[i:i + 5]}} for i in range(0, len(keyed), 5)]
        phrase = [str(self.rec.get("phrase"))] if self.phrase_words() else []
        queries = phrase + self.item_queries() + [str(q) for q in self.rec.get("searches") or [] if str(q).strip()][:3]
        queries = [q for i, q in enumerate(queries) if low(q) and query_bag(q) not in {query_bag(o) for o in queries[:i]}][:5 if not self.phrase_words() else 3]
        if not keyed:
            names = [n for n in self.named_names() if n not in queries][:4]
            product = str(self.rec.get("product") or "").strip()
            queries += names + [("%s %s" % (n, product)).strip() for n in names if product and low(product) not in low(n)]
            queries += ["%s %s %s" % (code, colour, product) for code in self.models_named()[:1] for colour in self.colours_named()[:1]
                        if product and query_bag("%s %s %s" % (code, colour, product)) not in {query_bag(q) for q in queries}]
            queries += [code for code in self.models_named()[:1] if low(code) not in {low(q) for q in queries}]
            queries += [("%s %s" % (colour, product)).strip() for colour in self.colours_named()[:1]
                        if product and low("%s %s" % (colour, product)) not in {low(q) for q in queries}]
            if not queries:
                queries = [str(self.rec.get("product") or self.request)[:60]]
            queries = [q for i, q in enumerate(queries) if query_bag(q) not in {query_bag(o) for o in queries[:i]}]
            calls += [self.shaped(T_SEARCH, {"query": q}) for q in queries]
            calls += [dict(self.shaped(T_SEARCH, {"query": q}), tag_code=True) for q in self.code_spellings(queries)]
            calls += [dict(self.shaped(T_SEARCH, {"query": q}), tag_figure=True) for q in self.maker_queries(queries)]
            shelf = str(self.rec.get("category") or self.rec.get("product") or "")
            # 'the <kind> type is a must': a property named '<kind> type' often names the shelf itself
            kinds = [re.sub(r"\s*\btypes?\b\s*$", "", low(m.get("property"))) for m in self.musts() if re.search(r"\btypes?\s*$", low(m.get("property")))]
            own = shelf_names(self.rec.get("product"))
            names = [n for n in dict.fromkeys(([low(self.rec["category"])] if self.rec.get("category") else []) + own[:5]
                                              + [n for k in kinds if k for n in shelf_names(k)[:2]] + own[5:]) if n]
            calls = [dict(self.shaped(T_FILTER, {"category": n}), tag_shelf=True) for n in names[:8]] + calls
            for maker in self.makers()[:MAKER_FILTER_COUNT]:
                calls.append(dict(self.shaped(T_FILTER, {"category": shelf, "brand": maker}), tag_maker=True))
                calls.append(dict(self.shaped(T_FILTER, {"brand": maker}), tag_maker=True))
            if not self.makers():
                # a one-word "other" preference may be a maker: try it as a brand filter
                maybe = [str(p.get("text")) for p in self.rec.get("prefer") or [] if isinstance(p, dict) and p.get("kind") == "other"
                         and len(str(p.get("text") or "").split()) == 1 and low(p.get("text")) not in low(product)]
                calls += [dict(self.shaped(T_FILTER, {"brand": m}), tag_maybe=m) for m in maybe[:1]]
                calls += [dict(self.shaped(T_SEARCH, {"query": q}), tag_maybe_figure=True) for m in maybe[:1] for q in self.maker_queries(queries, m)]
        listed = bool(self.named_keys() or self.named_names())
        question = self.next_question() if T_MESSAGE in self.tools and not self.asked and not listed and not self.phrase_words() else ""
        if question:
            # one direct question: which of two wishes matters more, else what the item is for - the shopper tells
            # what they hold back only when asked that, and answers a single question per message
            calls.insert(0, {"name": T_MESSAGE, "args": {"content": question}})
            self.asked = True
            self.asked_texts.append(question)
        calls = calls[:self.per_turn]
        self.sort_rows(calls, self.send([{"name": c["name"], "args": c["args"]} for c in calls]))

    def follow_up(self, before: str) -> None:
        """After an answer that told us nothing new about the item: the next open question, if one is left."""
        if self.link.done or self.link.dead or not self.asked_texts or not self.messages or encode(self.musts()) != before:
            return
        question_asked, answer = self.priority_pair
        if self.side_answered():
            return                                   # they answered which matters more: nothing is left to ask
        question = self.next_question(follow=True) if T_MESSAGE in self.tools and self.link.turns_left() > 12 else ""
        # an answer that names something ('... is <name>') may name the shelf: the store's filter says whether it is one
        heard = []
        for sentence in re.split(r"(?<=[.!?])\s+|\n+", self.messages[-1]):
            tail = re.split(r"\s+is\s+", sentence.strip())[-1].strip(" .!?\"'") if re.search(r"\s+is\s+", sentence) else ""
            if tail and 1 <= len(tail.split()) <= 6 and re.search(r"[A-Za-z]", tail) and not re.search(r"\d", tail):
                heard.append(tail)
        calls = [dict(self.shaped(T_FILTER, {"category": h}), tag_heard=True) for h in heard[:2] if T_FILTER in self.tools]
        if question:
            self.asked_texts.append(question)
            calls = [{"name": T_MESSAGE, "args": {"content": question}}] + calls
        if not calls:
            return
        calls += [self.shaped(T_SEARCH, {"query": q}) for q in self.item_queries()[:3]]
        calls = calls[:self.per_turn]
        self.sort_rows(calls, self.send([{"name": c["name"], "args": c["args"]} for c in calls]))
        self.watching_budget(self.listen)

    def sort_rows(self, calls: List[Dict[str, Any]], observations: List[Dict[str, Any]]) -> None:
        """Remember which rows came from maker filters, figure searches, code searches and code-plus-colour searches."""
        budget = self.budget()
        codes = {low(c) for c in self.models_named()}

        def keep(obs: Dict[str, Any], into: List[str]) -> None:
            for row in obs.get("results") or []:
                if isinstance(row, dict) and row.get("in_stock") is not False and not over_budget(row.get("price"), budget) and str(row.get("product_id")) not in into:
                    into.append(str(row.get("product_id")))
        for call, obs in zip(calls, observations):
            # the shelf: the longest name of the item that the store's own filter answers to
            if call.get("tag_heard") and obs.get("results"):
                self.shelf_heard = str(call["args"].get("category"))
                self.shelf_found = self.shelf_heard
                self.rec["category"] = self.shelf_found
            if call.get("tag_shelf") and obs.get("results") and not self.shelf_heard and len(str(call["args"].get("category")).split()) > len(self.shelf_found.split()):
                self.shelf_found = str(call["args"].get("category"))
                self.rec["category"] = self.shelf_found
            if call["name"] == T_FILTER and call["args"].get("brand"):
                self.maker_filtered.add(low(call["args"]["brand"]))
            if call["name"] == T_SEARCH and (low(call["args"].get("query")) in codes or call.get("tag_code")):
                keep(obs, self.model_rows)
            if call.get("tag_figure"):
                keep(obs, self.figure_rows)
            query = str(call["args"].get("query") or "")
            if call["name"] == T_SEARCH and any(spells_code(query, c) for c in self.models_named()) and any(appears(col, query) for col in self.colours_named()):
                top: List[str] = []
                keep({"results": (obs.get("results") or [])[:2]}, top)
                self.colour_rows += [p for p in top if p not in self.colour_rows]
            if call.get("tag_maker") or (call.get("tag_maybe") and obs.get("results")):
                keep(obs, self.maker_rows)
                if call.get("tag_maybe") and call["tag_maybe"] not in self.maybe_makers:
                    self.maybe_makers.append(call["tag_maybe"])
        if self.maybe_makers:
            for call, obs in zip(calls, observations):
                if call.get("tag_maybe_figure"):
                    keep(obs, self.figure_rows)
        if self.figure_musts():
            self.maker_rows.sort(key=lambda pid: not self.says_figure(self.rows.get(pid, {}).get("title")))

    def shelf_words(self, limit: int = 4) -> List[str]:
        """Words the named shelf's own listings keep writing in their titles (not the shopper's): from the rows its
        filter returned and from every opened page filed on it."""
        said = word_set(self.request) | {stem(w) for w in word_set(self.request)} | {stem(w) for m in self.musts() for w in token_set(self.must_words(m))}
        shelf = normal(self.rec.get("category") or "")
        titles = {pid: row.get("title") for pid, row in self.rows.items()
                  if any(src.startswith("filter") and "brand" not in src for src in self.sources.get(pid, []))}
        for pid, page in self.pages.items():
            path = [normal(x) for x in page.get("category_path") or [] if x]
            if shelf and path and path[-1] == shelf:
                titles[pid] = page.get("title")
        counts: Dict[str, int] = {}
        for title in titles.values():
            for w in set(token_set(title)):
                if len(w) > 2 and not w.isdigit() and w not in said and stem(w) not in said and w not in ("and", "for", "with", "the", "new"):
                    counts[w] = counts.get(w, 0) + 1
        return [w for w, n in sorted(counts.items(), key=lambda item: (-item[1], item[0])) if n >= 2][:limit]

    def value_queries(self) -> List[str]:
        """Searches for the shopper's values: together with the item, in both orders, alone, with each word of the
        item's name and with the words the shelf's own listings use - the store shows ten rows a search."""
        product = " ".join(low(self.rec.get("product") or "").replace("&", " ").replace("/", " ").split()[:5])
        joined = lambda m: self.figure_words(m)[0] if as_number(m.get("value")) is not None and str(m.get("unit") or "").strip() else low(self.must_words(m))
        values = [low(joined(m)) for m in self.musts()][::-1]      # a figure as titles write it: 10l, 780ml
        if not values:
            return []
        both = " ".join(values)
        out = ["%s %s" % (both, product), "%s %s" % (" ".join(values[::-1]), product), both]
        out += ["%s %s" % (v, product) for v in values]
        out += ["%s %s" % (both, w) for w in product.split() if len(w) > 2 and w != product]
        out += ["%s %s" % (both, w) for w in self.shelf_words(SHELF_WORDS)]
        # the listings read so far that meet the most requirements show what sellers call this item: each of their
        # title words, with the values
        said = word_set(self.request) | {stem(w) for w in word_set(self.request)} | set(both.split())
        seen: Dict[str, int] = {}
        for title in self.near_titles(6):
            for w in title.split():
                w = w.strip(".,;:!?()[]\"'")
                if len(w) > 3 and not any(ch.isdigit() for ch in w) and w not in said and stem(w) not in said:
                    seen[w] = seen.get(w, 0) + 1
        out += ["%s %s" % (both, w) for w, _ in sorted(seen.items(), key=lambda item: -item[1])[:NEAR_WORDS]]
        for wish in self.wishes()[:2]:
            # a thing they would like may be what decides: look for the item that also has it
            said = low(self.must_words(wish))
            if said and said not in both:
                out[2:2] = ["%s %s %s" % (said, both, product)]
        for m in self.musts():                       # the same amount in the neighbouring unit: 1 l is sold as 1000ml
            value, unit = as_number(m.get("value")), low(m.get("unit"))
            for (frm, to), scale in METRIC_STEPS.items():
                if value is not None and unit == frm and float(value * scale).is_integer() and 1 <= value * scale <= 100000:
                    out.append("%s %d%s" % (product, value * scale, to))
                    out.append("%d%s %s" % (value * scale, to, " ".join(v for v in values if v != low(joined(m)))))
        core = " ".join([w for w in product.split() if len(w) > 2][:2])
        for m in self.musts():                       # a page may state the amount with no unit at all: the bare number
            value = as_number(m.get("value"))
            if value is not None and core:
                rest = " ".join(v for v in values if v != low(joined(m)))
                out.insert(3, " ".join(("%s %s %g" % (rest, core, value)).split()))
        return [q for q in dict.fromkeys(" ".join(q.split()[:10]) for q in out) if q.strip()]

    def worded_rows(self, limit: int = 12) -> List[str]:
        """Unopened rows for the shopper's values: those most of the value searches returned first (the store's search
        reads whole pages, so a row may state a value in its facts or options), then rows whose titles write a value."""
        budget, wanted = self.budget(), [stems(self.must_words(m)) for m in self.musts()]
        fresh = [pid for pid in self.row_order if pid not in self.pages and self.rows[pid].get("in_stock") is not False and not over_budget(self.rows[pid].get("price"), budget)]
        asked = {low(q) for q in self.value_queries()} | {low(q) for q in self.swept}
        shelf_talk = set(self.shelf_words(40))
        alike = lambda pid: len(shelf_talk & token_set(self.rows[pid].get("title")))
        hits: Dict[str, int] = {}
        place: Dict[str, int] = {}
        for q, ids in self.search_log:
            if low(q) in asked:
                for n, pid in enumerate(ids):
                    hits[pid] = hits.get(pid, 0) + 1
                    place[pid] = min(place.get(pid, 99), n)
        titled = lambda pid: sum(1 for w in wanted if says_words(self.rows[pid].get("title"), w))
        on_shelf = lambda pid: any(src.startswith("filter") and "brand" not in src for src in self.sources.get(pid, []))
        score = lambda pid: (-(hits.get(pid, 0) + 2 * titled(pid) + int(on_shelf(pid)) + min(alike(pid), 6) / 3.0), place.get(pid, 99))
        return [pid for pid in sorted(fresh, key=score) if hits.get(pid) or titled(pid) or on_shelf(pid)][:limit]

    def near_titles(self, limit: int = 4) -> List[str]:
        """Titles of opened listings on the named shelf that state the most requirements: what such items are called."""
        musts = self.musts()
        keys = [k for k in self.on_hand() if self.shelved(k)]
        met = lambda k: sum(1 for m in musts if self.grade_of(k, m) >= 1)
        best = sorted({k[0]: met(k) for k in keys if met(k) > 0}.items(), key=lambda item: -item[1])
        return [" ".join(low((self.pages.get(pid) or {}).get("title")).replace("/", " ").split()[:6]) for pid, _ in best[:limit]]

    def wide_search(self) -> None:
        """No opened page states every requirement firmly: page through the named shelf at falling price ceilings,
        search for the values in more ways - also beside the titles of the nearest listings - and read what comes."""
        if self.watch.elapsed() > HASTE_SECONDS or self.link.turns_left() <= 8 or T_SEARCH not in self.tools:
            return
        self.widened += 1
        done = {low(q) for q, _ in self.search_log}
        values = " ".join(low(self.must_words(m)) for m in self.musts()[::-1])
        seeded = ["%s %s" % (values, t) for t in self.near_titles() if t] if self.widened > 1 else []
        queries = [q for q in dict.fromkeys(self.value_queries() + seeded) if low(q) not in done]
        if self.widened > 3:
            # still nothing: the values beside each word the shelf's own listings use, a dozen a round - the store's
            # search reads facts too, and one of those words is in the title of the listing that states them
            joined = lambda m: self.figure_words(m)[0] if as_number(m.get("value")) is not None and str(m.get("unit") or "").strip() else low(self.must_words(m))
            both = " ".join(low(joined(m)) for m in self.musts()[::-1])
            noun = (low(self.rec.get("product") or "").replace("&", " ").replace("/", " ").split() or [""])[-1]
            tried = {q.split()[0] for q in self.swept}
            talk = [w for w in self.shelf_words(70) if w not in tried and w != noun][:13]
            queries = [q for q in ("%s %s %s" % (w, both, noun) for w in talk) if low(q) not in done]
            self.swept += queries
        calls = [self.shaped(T_SEARCH, {"query": q}) for q in queries][:13 if self.widened > 3 else 10]
        budget = self.budget()
        if self.rec.get("category") and budget:
            steps = SHELF_PRICE_STEPS[(self.widened - 1) * 4:self.widened * 4] if self.widened <= 3 else ()
            calls += [self.shaped(T_FILTER, {"category": str(self.rec["category"])}, cap=round(budget * f, 2)) for f in steps]
        if self.widened > 1:
            # a listing that states everything but what its options decide (a colour, a size) may have the right variant
            # among its other rows: search its title to list them
            for pid in self.near_listings()[:3]:
                title = " ".join(low((self.pages.get(pid) or {}).get("title")).split()[:12])
                if title and low(title) not in done:
                    calls.append(self.shaped(T_SEARCH, {"query": title}))
        if calls:
            self.gather(calls)
        stems_near = {listing_of(str(v.get("sku"))) for pid in self.near_listings() for v in (self.pages.get(pid) or {}).get("variants") or [] if isinstance(v, dict)}
        kin = [pid for pid in self.row_order if pid not in self.pages and listing_of(self.rows[pid].get("sku")) in stems_near
               and self.rows[pid].get("in_stock") is not False and not over_budget(self.rows[pid].get("price"), self.budget())]
        self.open_pages(list(dict.fromkeys(kin[:20] + self.worded_rows(40)))[:40])   # read by code; the copy role is kept for the first pages

    def near_listings(self) -> List[str]:
        """Opened listings on the named shelf that state every requirement but one - the listings whose other variants may fit."""
        musts = self.musts()
        if len(musts) < 2:
            return []
        missed = lambda k: sum(1 for m in musts if self.grade_of(k, m) < 1)
        keys = [k for k in self.on_hand() if self.shelved(k) and missed(k) == 1]
        return list(dict.fromkeys(k[0] for k in keys))[:6]

    def read_siblings(self, key: Key, limit: int = 30) -> None:
        """A listing's other variants and its re-listings are rows of their own: find and read those of this variant,
        the ones writing the shopper's values first."""
        if self.link.turns_left() <= 6 or T_SEARCH not in self.tools or self.watch.elapsed() > (HASTE_SECONDS + 15 if not self.changed else CLOSING_SECONDS - 40):
            return
        page = self.pages.get(key[0]) or {}
        title = [w for w in dict.fromkeys(p.strip(".,;:!?()[]\"'") for p in low(page.get("title")).split()) if w][:12]
        values = " ".join(low(self.must_words(m)) for m in self.musts())
        done = {low(q) for q, _ in self.search_log}
        worn = low(variant_of(page, key[1]).get("options") or "").replace("/", " ").split()[:5]
        queries = [q for q in dict.fromkeys([" ".join(title), " ".join(worn + title[:8]), " ".join(title[:8] + values.split()), " ".join(values.split() + title[:6])])
                   if q.strip() and low(q) not in done]
        calls = [self.shaped(T_SEARCH, {"query": q}) for q in queries]
        path = [str(x) for x in page.get("category_path") or [] if x]
        if path and page.get("brand"):
            calls.append(self.shaped(T_FILTER, {"category": path[-1], "brand": str(page["brand"])}))
        if calls:
            self.gather(calls)
        wanted = [stems(self.must_words(m)) for m in self.musts()]
        same = lambda pid: listing_of(self.rows[pid].get("sku")) == listing_of(key[1]) or low(self.rows[pid].get("title")) == low(page.get("title"))
        kin = [pid for pid in self.row_order if pid not in self.pages and same(pid) and self.rows[pid].get("in_stock") is not False
               and not over_budget(self.rows[pid].get("price"), self.budget())]
        for start in range(0, min(len(kin), limit), 20):
            self.open_pages(kin[start:start + 20][:limit - start])

    def figure_carriers(self) -> List[str]:
        """Unopened rows whose title writes the figure, and rows returned by searches that named it (interleaved)."""
        if not self.figure_musts():
            return []
        budget = self.budget()
        fresh = lambda pid: pid in self.rows and pid not in self.pages and self.rows[pid].get("in_stock") is not False and not over_budget(self.rows[pid].get("price"), budget)
        titled = [pid for pid in self.row_order if fresh(pid) and self.says_figure(self.rows[pid].get("title"))]
        found = [[pid for pid in ids if fresh(pid)] for query, ids in self.search_log if self.says_figure(query)]
        searched = [ids[i] for i in range(max((len(ids) for ids in found), default=0)) for ids in found if i < len(ids)]
        return list(dict.fromkeys(searched + titled))[:6]

    def maker_titled_rows(self) -> List[str]:
        if not self.makers():
            return []
        budget = self.budget()
        return [pid for pid in self.row_order if self.rows[pid].get("in_stock") is not False and not over_budget(self.rows[pid].get("price"), budget)
                and self.says_figure(self.rows[pid].get("title"))][:FIGURE_ROW_COUNT]

    # ------------------------------------------------------------------------------ choosing rows to open
    def scout(self, only: Optional[List[str]] = None, lead: Optional[List[str]] = None, limit: int = 0, note: str = "") -> List[str]:
        budget = self.budget()
        rows = [self.rows[pid] for pid in (self.row_order if only is None else only) if pid not in self.pages and self.rows[pid].get("in_stock") is not False]
        if not rows:
            return []
        keep = {k.split("::")[0] for k in self.named_keys()}
        phrase = self.phrase_words()
        want = limit or SCOUT_PICKS
        phrased: List[str] = []
        if phrase and only is None:
            # a phrase request opens only rows carrying the phrase, the verbatim search's order first, at most three
            want = 3
            ok = lambda pid: not over_budget(self.rows.get(pid, {}).get("price"), budget) and self.rows.get(pid, {}).get("in_stock") is not False
            verbatim = low(self.rec.get("phrase"))
            ordered = sorted(self.search_log, key=lambda item: low(item[0]) != verbatim)
            phrased = [pid for pid in dict.fromkeys(pid for _, ids in ordered for pid in ids)
                       if pid in self.rows and pid not in self.pages and phrase <= word_set(self.rows[pid].get("title")) and ok(pid)]
            titles = [low(self.rows[pid].get("title")) for pid in phrased]
            phrased = [pid for i, pid in enumerate(phrased) if titles[i] not in titles[:i]] + [pid for i, pid in enumerate(phrased) if titles[i] in titles[:i]]
            # titles writing the phrase as the shopper wrote it, word after word, come before titles holding its words apart
            phrased.sort(key=lambda pid: not spells_phrase(self.rows[pid].get("title"), self.rec.get("phrase")))
            if phrased:
                rows = [self.rows[pid] for pid in phrased]
        names = [low(n) for n in self.named_names()]
        named_rows = [pid for query, ids in self.search_log if any(low(query).startswith(n) for n in names) for pid in ids[:3]] if only is None else []
        prompt = [{"role": "system", "content": SCOUT_RULES},
                  {"role": "user", "content": "Order conditions: %s\n\n%sThe rows:\n%s" % (encode(self.rec), note + "\n\n" if note else "",
                                                                                        rows_text(rows, budget, keep, phrase, self.sources, self.cur))}]
        answer = self.models.ask(R_SCOUT, prompt, SCOUT_TOOL, deadline=HASTE_SECONDS + 20)
        picked = [str(i.get("product_id")) for i in (answer or {}).get("open") or [] if isinstance(i, dict)]
        if answer is None:
            picked = [str(r.get("product_id")) for r in rows if not over_budget(r.get("price"), budget)][:want]
        self.alt_searches = [str(q) for q in (answer or {}).get("search_instead") or [] if str(q).strip()][:3]
        if only is None:
            alone = {low("search %s" % encode(c)) for c in self.models_named()}
            model_rows = sorted(self.model_rows, key=lambda pid: (not any(low(s) in alone for s in self.sources.get(pid, [])),
                                                                 not any(s.startswith("filter") for s in self.sources.get(pid, [])),
                                                                 -sum(s.startswith("search") for s in self.sources.get(pid, []))))
            front = self.colour_rows[:4] + self.figure_rows[:FIGURE_ROW_COUNT] + self.maker_titled_rows() + self.maker_rows[:MAKER_ROW_COUNT] + model_rows[:MODEL_ROW_COUNT] + named_rows
            if not phrase and not keep and not names:
                front = self.worded_rows(10) + front
        else:
            front = list(lead or [])
        ids = [pid for pid in dict.fromkeys(front + [p for p in picked if p in self.rows]) if pid not in self.pages]
        if phrase and only is None:
            chosen = set(ids)
            ids = ([p for p in phrased if p in chosen] + [p for p in phrased if p not in chosen]) if phrased else [
                pid for pid in dict.fromkeys(list(ids) + [r for r in self.row_order if r not in self.pages])
                if phrase <= word_set(self.rows.get(pid, {}).get("title")) and not over_budget(self.rows.get(pid, {}).get("price"), budget)] or ids
            ids = sorted(dict.fromkeys(ids), key=lambda pid: not spells_phrase(self.rows.get(pid, {}).get("title"), self.rec.get("phrase")))
            written = [pid for pid in ids if spells_phrase(self.rows.get(pid, {}).get("title"), self.rec.get("phrase"))]
            ids = written or ids                   # while a title writes the phrase itself, only such titles are opened
        if not ids and only is None:
            pool = [r.get("product_id") for r in rows if not over_budget(r.get("price"), budget)]
            pool.sort(key=lambda pid: (not any(s.startswith("filter") for s in self.sources.get(pid, [])), -len(self.sources.get(pid, []))))
            ids = pool[:want]
        if only is not None:
            return ids[:want]
        return ids[:want if phrase else max(want, SCOUT_PICKS + MAKER_ROW_COUNT + MODEL_ROW_COUNT + 2 * FIGURE_ROW_COUNT)]

    def phrase_note(self) -> str:
        if not self.phrase_words():
            return ""
        shelf = "on the %s shelf" % encode(self.rec.get("category")) if self.rec.get("category") else "on the shelf they named"
        return ("The person wants any listing %s whose title carries the words %s, and every row below carries them, in the store's "
                "order for them. Pick every row that could sit on that shelf - a part, a set or a pack of that department's goods "
                "counts, since they named no narrower kind of thing - and leave out only rows whose titles show another "
                "department's goods; price, brand and pack size are no reason to pass a row over." % (shelf, encode(self.rec.get("phrase"))))

    def gather(self, calls: List[Dict[str, Any]]) -> List[str]:
        sent = [c for c in calls if c["name"] in self.tools][:self.per_turn]
        observations = self.send(sent)
        returned = [r for c, o in zip(sent, observations) if c["name"] in (T_SEARCH, T_FILTER) for r in o.get("results") or [] if isinstance(r, dict)]
        phrase = self.phrase_words()
        return [pid for pid in dict.fromkeys(str(r.get("product_id")) for r in returned if r.get("in_stock") is not False
                                             and not over_budget(r.get("price"), self.budget()) and (not phrase or phrase <= word_set(r.get("title"))))
                if pid not in self.pages]

    def look_again(self) -> None:
        """The conditions changed before any cart add: search again under them."""
        done = {low(q) for q, _ in self.search_log}
        calls = [] if self.phrase_words() else [self.shaped(T_SEARCH, {"query": str(q)}) for q in self.rec.get("searches") or [] if str(q).strip() and low(q) not in done][:3]
        must = next(iter(self.figure_musts()), None)
        if must is not None and must.get("unit") and as_number(must.get("value")) is not None and not self.phrase_words():
            joined = self.figure_words(must)[0]
            long_words = [w for w in low(self.rec.get("product") or "").split() if len(w) > 2]
            for w in ([long_words[0], long_words[-1]] if len(long_words) > 1 else long_words):
                if low("%s %s" % (w, joined)) not in done:
                    calls.append(self.shaped(T_SEARCH, {"query": "%s %s" % (w, joined)}))
        if not self.phrase_words():
            calls = [self.shaped(T_SEARCH, {"query": q}) for q in self.value_queries() if low(q) not in done][:8] + calls
        calls += [self.shaped(T_SEARCH, {"query": q}) for q in self.seller_word_queries() if low(q) not in done]
        if self.rec.get("category"):
            calls.append(self.shaped(T_FILTER, {"category": str(self.rec["category"])}))
        if not self.phrase_words():
            shelf = str(self.rec.get("category") or self.rec.get("product") or "")
            for maker in [m for m in self.makers()[:MAKER_FILTER_COUNT] if low(m) not in self.maker_filtered]:
                calls += [dict(self.shaped(T_FILTER, {"category": shelf, "brand": maker}), tag_maker=True), dict(self.shaped(T_FILTER, {"brand": maker}), tag_maker=True)]
                calls += [dict(self.shaped(T_SEARCH, {"query": q}), tag_figure=True) for q in self.maker_queries([q for q, _ in self.search_log], maker)]
        calls = [c for c in {(c["name"], encode(c["args"])): c for c in calls}.values() if c["name"] in self.tools][:self.per_turn]
        if calls:
            self.sort_rows(calls, self.send([{"name": c["name"], "args": c["args"]} for c in calls]))

    def open_pages(self, ids: List[str]) -> List[str]:
        ids = [p for p in dict.fromkeys(ids) if p not in self.pages][:5 * min(8, self.per_turn)]
        if not ids or T_COMPARE not in self.tools or self.link.turns_left() <= 3:
            return []
        self.send([{"name": T_COMPARE, "args": {"product_ids": ids[i:i + 5]}} for i in range(0, len(ids), 5)])
        return [p for p in ids if p in self.pages]

    def open_rest(self) -> None:
        """Read every in-budget row found, not only the picked ones: rows whose title writes a required value first.
        Code grades each page, so reading widely costs store calls only."""
        if self.named_keys() or self.named_names() or self.phrase_words() or not self.musts():
            return
        budget, musts = self.budget(), self.musts()
        def says(pid: str) -> int:
            title = self.rows[pid].get("title")
            return sum(1 for m in musts if says_words(title, stems(self.must_words(m))) or (
                as_number(m.get("value")) is not None and gives_value(title, float(as_number(m.get("value"))), low(m.get("unit")), "exact")))
        while len(self.pages) < PAGES_WANTED and self.link.turns_left() > 12 and self.watch.elapsed() < HASTE_SECONDS - 40:
            ids = [pid for pid in self.row_order if pid not in self.pages and self.rows[pid].get("in_stock") is not False
                   and not over_budget(self.rows[pid].get("price"), budget)]
            if not ids:
                return
            ids.sort(key=lambda pid: -says(pid))
            if not self.open_pages(ids[:min(40, PAGES_WANTED - len(self.pages))]):
                return

    def seller_word_queries(self, limit: int = 2) -> List[str]:
        """Words sellers keep writing in these titles (not the shopper's or ours), each with the figure."""
        if self.phrase_words() or self.named_keys():
            return []
        said = word_set(self.request) | word_set(" ".join(self.messages)) | {w for q, _ in self.search_log for w in word_set(q)}
        counts: Dict[str, int] = {}
        for row in self.rows.values():
            for w in set(token_set(row.get("title"))):
                if len(w) >= 3 and not w.isdigit() and w not in said:
                    counts[w] = counts.get(w, 0) + 1
        top = [w for w, _ in sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:limit] if counts[w] >= 3]
        must = next(iter(self.figure_musts()), None)
        tail = self.figure_words(must)[0] if must is not None and must.get("unit") else " ".join(low(self.rec.get("product") or "").split()[:2])
        return ["%s %s" % (w, tail) for w in top if tail]

    # ------------------------------------------------------------------------------ after a loss or a change
    def replacement_note(self) -> str:
        if self.changed and self.dropped:
            return "The person changed a requirement: it is now %s. Open rows that could state the new value." % "; ".join(encode(m.get("text")) for m in self.changed)
        titles = [str((self.pages.get(k[0]) or {}).get("title") or "")[:100] for k in self.lost]
        return "The listing carted before is gone: %s. Rows carrying its title are the same product in another listing." % "; ".join(encode(t) for t in titles) if titles else ""

    def search_for_replacement(self) -> None:
        if self.named_keys() or self.named_names() or self.watch.elapsed() > HASTE_SECONDS + 15 or self.link.turns_left() <= 5:
            return
        calls: List[Dict[str, Any]] = []
        product = " ".join(low(self.rec.get("product") or "").split()[:4])
        shelf = str(self.rec.get("category") or "")
        phrase = bool(self.phrase_words())
        if phrase:
            said = self.rec.get("phrase")
            if any(spells_phrase((self.pages.get(k[0]) or {}).get("title"), said) for k in self.candidates()):
                return
            unread = [pid for pid in self.row_order if pid not in self.pages and self.rows[pid].get("in_stock") is not False
                      and not over_budget(self.rows[pid].get("price"), self.budget()) and spells_phrase(self.rows[pid].get("title"), said)]
            if unread:
                self.copy_pages(self.open_pages(unread[:3]))
                return
            if any(self.phrase_words() <= word_set((self.pages.get(k[0]) or {}).get("title")) for k in self.candidates()):
                return
        if self.changed and not phrase:
            for must in self.changed[:2]:
                unit = str(must.get("unit") or "").strip("- ")
                apart = self.figure_words(must)[1] if as_number(must.get("value")) is not None and unit else ""
                for written in [t for t in (apart, low(must.get("text"))) if t]:
                    calls.append(self.shaped(T_SEARCH, {"query": " ".join(dict.fromkeys(("%s %s" % (product, written)).split()[:10]))}))
                joined = self.figure_words(must)[0] if apart else ""
                long_words = [w for w in product.split() if len(w) > 2]
                if joined and len(long_words) > 1 and not self.dropped:
                    calls += [self.shaped(T_SEARCH, {"query": "%s %s" % (long_words[0], joined)}), self.shaped(T_SEARCH, {"query": "%s %s" % (long_words[-1], joined)})]
                for maker in self.makers()[:1]:
                    calls.append(self.shaped(T_SEARCH, {"query": " ".join(dict.fromkeys(("%s %s %s" % (low(maker), product, apart or low(must.get("text")))).split()[:10]))}))
            if shelf or product:
                calls.append(self.shaped(T_FILTER, {"category": shelf or product}))
            # the carted listing shows how sellers name this item: its leading title words with the new value
            for k in list(dict.fromkeys(self.cart))[-1:]:
                head = [w for w in re.findall(r"[^\W\d_]{3,}", low((self.pages.get(k[0]) or {}).get("title")))][:4]
                for must in self.changed[:1]:
                    for written in dict.fromkeys(t for t in (self.figure_words(must) if as_number(must.get("value")) is not None and str(must.get("unit") or "").strip() else (low(self.must_words(must)),)) if t):
                        if head:
                            calls.append(self.shaped(T_SEARCH, {"query": " ".join(head[:3] + [written])}))
                            calls.append(self.shaped(T_SEARCH, {"query": " ".join([written] + head[:2])}))
        # sellers list one product as several listings: rows already found whose titles begin like the carted listing's
        # are read before anything else is searched
        for k in list(dict.fromkeys(self.cart))[-1:]:
            head = stems((self.pages.get(k[0]) or {}).get("title"))[:6]
            kin_rows = [pid for pid in self.row_order if pid not in self.pages and self.rows[pid].get("in_stock") is not False
                        and not over_budget(self.rows[pid].get("price"), self.budget())
                        and len(set(head) & set(stems(self.rows[pid].get("title"))[:8])) >= min(4, len(head)) and len(head) >= 3]
            if kin_rows and self.link.turns_left() > 8:
                self.open_pages(kin_rows[:15])
        lost = [k for k in self.lost if k in self.cart]
        if lost and not self.changed:
            key = lost[-1]
            page = self.pages.get(key[0]) or {}
            path = [str(x) for x in page.get("category_path") or [] if x]
            if not phrase and page.get("brand") and self.figure_musts():
                joined = self.figure_words(self.figure_musts()[0])[0]
                calls.append(self.shaped(T_SEARCH, {"query": " ".join(dict.fromkeys(("%s %s %s" % (low(page["brand"]), product, joined)).split()[:10]))}))
            if not phrase and page.get("title"):
                # the lost listing's title words, plus the figure as that variant wrote it
                title = [w for w in dict.fromkeys(p.strip(".,;:!?()[]\"'") for p in low(page.get("title")).split()) if w][:16]
                variant = variant_of(page, key[1])
                for must in self.figure_musts()[:2]:
                    written = next((p for p in ("%s %s" % (variant.get("options") or "", page.get("title") or "")).replace("/", " ").split()
                                    if re.search(r"\d", p) and gives_value(p, float(as_number(must.get("value")) or 0), low(must.get("unit")), "exact") and re.search(r"[a-zA-Z]", p)), None)
                    if written and low(written) not in title:
                        title.append(low(written).strip(".,;:()[]"))
                    elif not written and as_number(must.get("value")) is not None and must.get("unit"):
                        title += [w for w in low(self.figure_words(must)[1]).split() if w not in title]
                self.family_query = " ".join(title)
                calls.insert(0, self.shaped(T_SEARCH, {"query": self.family_query}))
            if path:
                args: Dict[str, Any] = {"category": path[-1]}
                if page.get("brand"):
                    args["brand"] = str(page["brand"])
                cap = round(self.price_before_add * FAMILY_PRICE_ROOM, 2) if self.price_before_add else None
                calls.append(self.shaped(T_FILTER, args, cap))
        done = {low(c["args"].get("query")) for c in calls if c["name"] == T_SEARCH} | {low(q) for q, _ in self.search_log}
        if not self.dropped:
            calls += [self.shaped(T_SEARCH, {"query": q}) for q in self.seller_word_queries() if low(q) not in done]
        if self.budget_fell and (shelf or product) and not any(
                c["name"] == T_FILTER and c["args"].get("category") == (shelf or product) and not c["args"].get("brand")
                and c["args"].get("max_price") == (round(self.budget(), 2) if self.budget() is not None else None) for c in calls):
            calls.append(self.shaped(T_FILTER, {"category": shelf or product}))
            for maker in self.makers()[:MAKER_FILTER_COUNT]:
                calls.append(self.shaped(T_FILTER, {"category": shelf or product, "brand": maker}))
        backups = [k for k in self.backups if k not in self.cart][:3]
        if T_STOCK in self.tools:
            calls += [{"name": T_STOCK, "args": {"product_id": k[0], "sku": k[1]}} for k in backups]
        if not calls:
            return
        maker_q = {low(c["args"].get("query")) for c in calls if c["name"] == T_SEARCH and self.makers() and low(c["args"].get("query")).startswith(low(self.makers()[0]))}
        fresh = self.gather(calls)
        maker_fresh = [pid for q, ids in self.search_log if low(q) in maker_q for pid in ids[:MAKER_ROW_COUNT] if pid in fresh] if maker_q else []
        self.maker_rows += [p for p in maker_fresh if p not in self.maker_rows]
        lost_titles = {low((self.pages.get(k[0]) or {}).get("title")) for k in self.lost}
        lead = [pid for pid in fresh if low(self.rows[pid].get("title")) in lost_titles] + maker_fresh
        now = [m for m in self.changed if as_number(m.get("value")) is not None] if self.dropped and self.makers() else []
        if now:
            reserve = [pid for pid in self.maker_rows if pid in self.rows and pid not in self.pages
                       and all(gives_value(self.rows[pid].get("title"), float(as_number(m.get("value"))), low(m.get("unit")), str(m.get("relation") or "exact")) for m in now)][:2]
            lead = reserve + [p for p in lead if p not in reserve]
            fresh = fresh + [p for p in reserve if p not in fresh]
        pool = fresh + [p for p in self.figure_carriers() if p not in fresh]
        if self.musts() and not phrase and not self.fitting():
            for gone in [k for k in self.cart if k in self.lost][-1:]:
                self.read_siblings(gone)
            self.widened = min(self.widened, 5) if self.widened > 3 else min(self.widened, 2)   # after a loss the search goes on where it stopped
        # the lost listing's other variants are listed as rows of their own, with the same listing number in their sku
        stems_lost = {listing_of(k[1]) for k in self.lost}
        kin = [pid for pid in self.row_order if pid not in self.pages and listing_of(self.rows[pid].get("sku")) in stems_lost
               and self.rows[pid].get("in_stock") is not False and not over_budget(self.rows[pid].get("price"), self.budget())]
        if kin:
            self.open_pages(kin[:15])
        opened = self.open_pages(self.scout(only=pool, lead=lead, limit=REPLACEMENT_READS + (2 if self.changed or self.budget_fell else 0) + len(lead),
                                            note=self.replacement_note()))
        self.copy_pages(opened)

    # ------------------------------------------------------------------------------ named model and colour
    def read_model_lines(self) -> None:
        if not self.models_named() or self.named_keys() or self.named_names() or self.watch.elapsed() > HASTE_SECONDS:
            return
        keys = [k for k in self.candidates() if self.buyable(k)][:TABLE_LIMIT * 2]
        if len(keys) < 2:
            return
        lines = []
        for k in keys:
            page = self.pages[k[0]]
            lines.append("key=%s | brand field: %s | model line: %s | options: %s | facts: %s" % (
                key_text(k), page.get("brand") or "(empty)", (page.get("facts") or {}).get("model") or "(none)",
                variant_of(page, k[1]).get("options") or "(none)", ("; ".join("%s = %s" % i for i in (page.get("facts") or {}).items()) or "(none)")[:300]))
        colour = (self.colours_named() or [""])[0]
        answer = self.models.ask(R_LINES, [{"role": "system", "content": LINES_RULES}, {"role": "user", "content": "The model the person wrote: %s%s\n\nThe listings:\n%s" % (
            self.models_named()[0], "; the colour they wrote: %s" % colour if colour else "", "\n".join(lines))}], LINES_TOOL, deadline=HASTE_SECONDS)
        if not answer:
            return
        found = lambda items: {k for k in (self.key_in(i, keys) for i in items or [] if isinstance(i, str)) if k is not None}
        model_line = lambda k: str((self.pages[k[0]].get("facts") or {}).get("model") or "")
        worn = lambda k: " ".join([str(variant_of(self.pages[k[0]], k[1]).get("options") or "")]
                                  + [str(v) for lab, v in (self.pages[k[0]].get("facts") or {}).items() if letters(lab) in ("colour", "color")])
        code = self.models_named()[0]
        self.spelled = {k for k in found(answer.get("model_keys")) if spells_code(model_line(k), code)}
        coloured = {k for k in found(answer.get("colour_keys")) if spells_code(worn(k), colour)} if colour else set()
        if coloured and not self.spelled & coloured and self.watch.elapsed() < HASTE_SECONDS:
            lines = ["key=%s | model line: %s" % (key_text(k), (self.pages[k[0]].get("facts") or {}).get("model") or "(none)") for k in sorted(coloured)]
            again = self.models.ask(R_LINES, [{"role": "system", "content": LINES_RULES}, {"role": "user", "content": "The model the person wrote: %s\n\nThe listings in the colour they wrote, with their model lines alone:\n%s" % (
                self.models_named()[0], "\n".join(lines))}], LINES_TOOL, deadline=HASTE_SECONDS)
            self.spelled |= {k for k in found((again or {}).get("model_keys")) if spells_code(model_line(k), code)} & coloured
        self.spelled_in_colour = self.spelled & coloured

    def pull_colour_family(self) -> None:
        """The named model is here but not in the named colour: read that listing's other variants."""
        if not (self.models_named() and self.colours_named() and self.spelled) or self.spelled_in_colour or self.cart or self.named_keys() or self.named_names():
            return
        if self.watch.elapsed() > HASTE_SECONDS - 30 or self.link.turns_left() <= 10 or T_SEARCH not in self.tools:
            return
        key = next((k for k in self.candidates() if k in self.spelled), None) or sorted(self.spelled)[0]
        page = self.pages.get(key[0]) or {}
        title = [w for w in dict.fromkeys(p.strip(".,;:!?()[]\"'") for p in low(page.get("title")).split()) if w][:16]
        calls = [self.shaped(T_SEARCH, {"query": " ".join(title)})] if title else []
        path = [str(x) for x in page.get("category_path") or [] if x]
        if path:
            price = as_number(self.live.get(key, (None, None))[1])
            calls.append(self.shaped(T_FILTER, dict({"category": path[-1]}, **({"brand": str(page["brand"])} if page.get("brand") else {})),
                                     round(price * FAMILY_PRICE_ROOM, 2) if price else None))
        listings = {listing_of(k[1]) for k in self.spelled}
        family = [pid for pid in self.gather(calls) if listing_of(self.rows[pid].get("sku")) in listings] if calls else []
        if family:
            self.copy_pages(self.open_pages(family[:REPLACEMENT_READS]))
            self.read_model_lines()


# =============================================================================================== evidence
class _Evidence:
    """What each opened page states for each condition, and how plainly."""

    def requirement_names(self) -> List[str]:
        items = [str(m.get("text")) for m in self.musts()]
        items += [str(p.get("text")) for p in self.rec.get("priorities") or [] if isinstance(p, dict) and p.get("direction") in ("higher", "lower")]
        items += [str(p.get("text")) for p in self.rec.get("prefer") or [] if isinstance(p, dict) and p.get("kind") in ("model", "colour", "color")]
        return [t for i, t in enumerate(items) if t and low(t) not in {low(o) for o in items[:i]}]

    def copy_pages(self, ids: List[str]) -> None:
        """The copy role, in parallel chunks: per variant, per requirement, the facts / options / title words."""
        fresh = [p for p in ids if p in self.pages and p not in self.copied_pages]
        if self.musts() and not self.named_keys() and not self.named_names() and not self.phrase_words() and not self.wants_reason():
            # code reads every page for the requirements; the copy role adds its reading only for the leading candidates
            lead = list(dict.fromkeys(k[0] for k in self.candidates()))[:8]
            fresh = [p for p in fresh if p in lead]
        if not fresh:
            return
        self.copied_pages |= set(fresh)
        names = self.requirement_names()
        if not names:
            return
        chunks = [fresh[i:i + PAGES_PER_COPY] for i in range(0, len(fresh), PAGES_PER_COPY)][:COPIES_IN_PARALLEL * 2]
        tool = json.loads(json.dumps(COPY_TOOL))
        shape = tool["function"]["parameters"]["properties"]["rows"]["items"]
        shape["properties"]["values"]["items"]["properties"]["requirement"]["enum"] = names
        excluded = [str(x) for x in self.rec.get("exclude") or [] if str(x).strip()]
        if not excluded:
            shape["properties"].pop("excluded_words", None)
        budget = self.budget()

        def job(chunk: List[str]) -> Optional[Dict[str, Any]]:
            pages = "\n\n".join(page_text(self.pages[p], self.cur) for p in chunk)
            prompt = [{"role": "system", "content": COPY_RULES},
                      {"role": "user", "content": "The shopper's money: at most %s %s.%s Requirements to copy: %s\n\nThe pages:\n\n%s" % (
                          budget, self.cur, " Forms they ruled out: %s." % "; ".join(excluded) if excluded else "", "; ".join(names), pages)}]
            return self.models.ask(R_COPY, prompt, tool, deadline=CLOSING_SECONDS - 25, serial=True)

        results: List[Optional[Dict[str, Any]]] = [None] * len(chunks)
        for start in range(0, len(chunks), COPIES_IN_PARALLEL):
            threads = []
            for index in range(start, min(start + COPIES_IN_PARALLEL, len(chunks))):
                def work(index: int = index) -> None:
                    try:
                        results[index] = job(chunks[index])
                    except Exception:
                        results[index] = None
                thread = Thread(target=work, daemon=True)
                try:
                    thread.start()
                    threads.append(thread)
                except RuntimeError:
                    work()
            for thread in threads:
                thread.join(timeout=max(1.0, min(60.0, EPISODE_SECONDS - 5 - self.watch.elapsed())))
        for chunk, answer in zip(chunks, results):
            for row in (answer or {}).get("rows") or []:
                if not isinstance(row, dict):
                    continue
                key = (str(row.get("product_id")), str(row.get("sku")))
                if key[0] not in chunk or key not in self.live:
                    continue
                given = {low(v.get("requirement")): v for v in row.get("values") or [] if isinstance(v, dict)}
                self.copies[key] = {"excluded_words": str(row.get("excluded_words") or ""), "values": [
                    {"requirement": n, **{place: str((given.get(low(n)) or {}).get(place) or "") for place in ("facts", "options", "title")}} for n in names]}

    # ------------------------------------------------------------------------------ candidates in table order
    def candidates(self) -> List[Key]:
        named = self.named_keys()
        moved_on = self.first_add is not None and (bool(self.changed) or bool(self.budget_fell))
        order = self.page_order[self.pages_before_add:] + self.page_order[:self.pages_before_add] if moved_on else self.page_order
        keys: List[Key] = []
        for pid in order:
            own = []
            for v in self.pages[pid].get("variants") or []:
                if not isinstance(v, dict):
                    continue
                key = (pid, str(v.get("sku")))
                if key in self.lost or not self.buyable(key) or (named and key_text(key) not in named):
                    continue
                own.append(key)
            own.sort(key=lambda k: not self.wears_colour(k))
            keys += own[:VARIANTS_PER_PAGE]
        keys.sort(key=lambda k: not self.wears_colour(k))
        musts = self.figure_musts()
        if musts:
            good = ("facts",) if self.wants_reason() else ("options", "facts")
            keys.sort(key=lambda k: (not all(self.proven(k, m, good) and self.where_stated(k, m)[2] is None for m in musts),
                                     not all(self.proven(k, m, ("options", "facts", "title")) for m in musts)))
        if self.musts() and not named and not self.named_names() and not self.phrase_words():
            fits = set(self.fitting())               # variants whose page states every requirement lead the table
            keys.sort(key=lambda k: k not in fits)
        if self.spelled and not self.lost:
            keys.sort(key=lambda k: (k not in (self.spelled_in_colour or self.spelled), k not in self.spelled))
        sold = [k for k in self.lost if self.live.get(k, (None, None))[0] is False]
        if sold and not named and not self.named_names() and not self.phrase_words() and not (self.changed and self.dropped):
            # after a stockout the same listing's other variants that prove every figure come first
            stems = {listing_of(k[1]) for k in sold}
            order_found = next((ids for q, ids in self.search_log if q == self.family_query), []) if self.family_query else []
            kin = {k for k in keys if listing_of(k[1]) in stems and all(self.where_stated(k, m)[1] is None and self.proven(k, m) for m in musts)}
            keys.sort(key=lambda k: (k not in kin, order_found.index(k[0]) if k in kin and k[0] in order_found else len(order_found)))
        return keys

    def wears_colour(self, key: Key) -> bool:
        colours = self.colours_named()
        return any(appears(c, cell.get("options")) for c in colours for cell in (self.copies.get(key) or {}).get("values", []) if cell.get("options"))

    def cell_for(self, key: Key, must: Dict[str, Any]) -> Optional[Dict[str, str]]:
        return next((v for v in (self.copies.get(key) or {}).get("values", []) if low(v.get("requirement")) == low(must.get("text"))), None)

    def where_stated(self, key: Key, must: Dict[str, Any]) -> Tuple[List[str], Optional[float], Optional[float]]:
        """Places whose copy writes the shopper's value; a different figure in this variant's options; a different
        single figure in the title (a title listing several sizes is not a clash)."""
        cell = self.cell_for(key, must)
        if cell is None:
            return [], None, None
        value, unit, relation = float(as_number(must.get("value")) or 0), low(must.get("unit")), str(must.get("relation") or "exact")
        present = [p for p in ("options", "facts", "title") if cell.get(p) and gives_value(str(cell[p]).split("=", 1)[-1], value, unit, relation)]
        if self.wants_reason() and "facts" in present and letters(str(cell["facts"]).split("=", 1)[0]) == "model":
            present = ["model line" if p == "facts" else p for p in present]
        raw = str(variant_of(self.pages.get(key[0]) or {}, key[1]).get("options") or "")
        clash = next((f for text in (str(cell.get("options") or "").split("=", 1)[-1], raw) if text for f in [other_value(text, value, unit)] if f is not None), None)
        page_title = str((self.pages.get(key[0]) or {}).get("title") or "")
        copy = str(cell.get("title") or "")
        titles = (copy or page_title, page_title)
        listed = any(len({f for f, w in figures_in(t) if w and same_unit(w, unit)}) > 1 or re.search(r"\d\s*[/&\-–~]\s*\d", t) for t in titles)
        title_clash = other_value(copy, value, unit) if present and "title" not in present and copy and not listed else None
        return present, clash, title_clash

    def whole_fact(self, key: Key, must: Dict[str, Any]) -> str:
        """The page's full fact when the copy kept only part of it."""
        copy = str((self.cell_for(key, must) or {}).get("facts") or "")
        if "=" not in copy:
            return ""
        label, kept = letters(copy.split("=", 1)[0]), normal(copy.split("=", 1)[1])
        text = next((str(v) for n, v in ((self.pages.get(key[0]) or {}).get("facts") or {}).items() if letters(n) == label), "")
        return "%s = %s" % (copy.split("=", 1)[0].strip(), text) if text and len(normal(text)) > len(kept) else ""

    def page_writes_other(self, key: Key, must: Dict[str, Any]) -> bool:
        page = self.pages.get(key[0]) or {}
        value, unit = float(as_number(must.get("value")) or 0), low(must.get("unit"))
        if not unit:
            return False
        text = " ".join([str(page.get("title") or "")] + ["%s" % f for f in (page.get("facts") or {}).values()])
        return any(f != value and w and same_unit(w, unit) and f > 0 for f, w in figures_in(text))

    def grade(self, key: Key, must: Dict[str, Any]) -> Tuple[str, str]:
        """plain | contradiction | bare | weak | other | foreign | none, with the places concerned."""
        cell = self.cell_for(key, must)
        if cell is None:
            return "none", ""
        value, unit = float(as_number(must.get("value")) or 0), low(must.get("unit"))
        present, clash, title_clash = self.where_stated(key, must)
        good = ("facts",) if self.wants_reason() else ("options", "facts")
        if set(present) & set(good):
            return ("contradiction" if clash is not None or title_clash is not None else "plain"), ", ".join(present)
        tail = lambda p: str(cell.get(p) or "").split("=", 1)[-1]
        bare = next((p for p in ("facts", "options") if cell.get(p) and any(f == value and not w for f, w in figures_in(tail(p)))), None)
        if bare:
            return "bare", bare
        if present:
            return "weak", ", ".join(present)
        other = next((p for p in ("options", "facts", "title") if cell.get(p) and other_value(tail(p), value, unit) is not None), None)
        if other:
            return "other", other
        foreign = next((p for p in ("facts", "options", "title") if cell.get(p) and any(w and not same_unit(w, unit) for _, w in figures_in(tail(p)))), None)
        return ("foreign", foreign) if foreign else ("none", "")

    def plain_everywhere(self, key: Key) -> bool:
        musts = self.figure_musts()
        return bool(musts) and all(self.grade(key, m)[0] == "plain" for m in musts) and (not self.wants_reason() or bool((self.pages.get(key[0]) or {}).get("brand")))

    def proven(self, key: Key, must: Dict[str, Any], places: Tuple[str, ...] = ("options", "facts")) -> bool:
        present, clash, _ = self.where_stated(key, must)
        return clash is None and bool(set(places) & set(present))

    def figure_note(self, key: Key, must: Dict[str, Any]) -> str:
        """A plain-words note for the decider on where the person's figure appears in this variant's copies."""
        cell = self.cell_for(key, must)
        if cell is None:
            return ""
        value, unit = float(as_number(must.get("value")) or 0), low(must.get("unit"))
        said = ("%g %s" % (value, must.get("unit") or "")).strip()
        present, clash, title_clash = self.where_stated(key, must)
        tail = lambda p: str(cell.get(p) or "").split("=", 1)[-1]
        bare = next((p for p in ("facts", "options") if cell.get(p) and any(f == value and not w for f, w in figures_in(tail(p)))), None)
        if present:
            return "the person's %s appears in: %s%s%s%s%s" % (
                said, ", ".join(present),
                " - but this variant's options write %g" % clash if clash is not None else "",
                " - but its title writes %g" % title_clash if title_clash is not None else "",
                "; the %s write the number %g with no unit after it" % (bare, value) if bare and bare not in present else "",
                " - the page's own fact reads %s in full" % encode(self.whole_fact(key, must)[:120]) if self.whole_fact(key, must) else "")
        if bare:
            return "the %s write the number %g with no unit after it (%s) - read whether its label names the unit" % (bare, value, str(cell.get(bare))[:80])
        other = next(((p, f) for p in ("options", "facts", "title") if cell.get(p) for f in [other_value(tail(p), value, unit)] if f is not None), None)
        if other:
            return "the copies write %g, not the person's %s (in %s)" % (other[1], said, other[0])
        grade, place = self.grade(key, must)
        if grade == "foreign":
            return "no copy writes %s as such; the %s write %s - whether that is the very amount they named is yours to read" % (said, place, encode(str(cell.get(place))[:80]))
        return "the person's %s appears in none of the copies" % said

    # ------------------------------------------------------------------------------ what the decider reads
    def table(self, keys: List[Key]) -> str:
        lost_titles = {low((self.pages.get(k[0]) or {}).get("title")) for k in self.lost}
        lost_listings = {listing_of(k[1]) for k in self.lost}
        steps = {low(p.get("text")) for p in self.rec.get("priorities") or [] if isinstance(p, dict) and p.get("direction") in ("higher", "lower")}
        lines = []
        for n, key in enumerate(keys[:TABLE_LIMIT], 1):
            page = self.pages[key[0]]
            variant = variant_of(page, key[1])
            facts = page.get("facts") or {}
            marks = []
            if low(page.get("title")) in lost_titles:
                marks.append("SAME TITLE AS THE LOST LISTING")
            if listing_of(key[1]) in lost_listings:
                marks.append("SAME SKU FAMILY AS THE LOST VARIANT")
            lines.append("[%d] key=%s | %s %s, in stock | brand field: %s | shelf: %s | model line: %s | this variant's options: %s%s\n    title: %s\n    facts: %s" % (
                n, key_text(key), self.live.get(key, (None, None))[1], self.cur, page.get("brand") or "(empty)",
                " > ".join(str(x) for x in page.get("category_path") or []), facts.get("model") or "(none)", variant.get("options") or "(none)",
                "".join(" | %s" % m for m in marks), str(page.get("title") or "")[:200], ("; ".join("%s = %s" % i for i in facts.items()) or "(none)")[:500]))
            copied = self.copies.get(key)
            if copied:
                for cell in copied["values"]:
                    places = "; ".join("%s: %s" % (p, cell[p][:100]) for p in ("options", "facts", "title") if cell.get(p)) or "nothing stated"
                    must = next((m for m in self.figure_musts() if low(m.get("text")) == low(cell["requirement"])), None)
                    title_only = cell.get("title") and not cell.get("options") and not cell.get("facts") and low(cell["requirement"]) in steps
                    lines.append("    %s -> %s%s" % (cell["requirement"], places, " -> " + self.figure_note(key, must) if must else
                                                   " -> only its title writes a value for this step" if title_only else ""))
                if copied["excluded_words"]:
                    lines.append("    words of a ruled-out form on the page: %s" % copied["excluded_words"])
        more = len(keys) - TABLE_LIMIT
        return "\n".join(lines) + ("\n(%d more variants of these pages not listed)" % more if more > 0 else "")

    def situation(self) -> str:
        notes = []
        for must in self.changed:
            if self.dropped:
                notes.append("The person changed a requirement: it is now %s. That value is exactly what they want now: a page stating the value "
                             "they dropped, or any other value, does not meet it, a title alone does not state it, and a preference counts only "
                             "among variants whose options or facts state the new value." % encode(must.get("text")))
            else:
                notes.append("The person's requirements now include %s: judge every candidate against it." % encode(must.get("text")))
        for key in self.lost:
            in_stock, price = self.live.get(key, (None, None))
            page = self.pages.get(key[0]) or {}
            notes.append("The variant carted before (%s, %s; shelf %s) is %s and is not a candidate; rows marked SAME TITLE or SAME SKU FAMILY "
                         "are the same product in another listing%s." % (
                             key_text(key), str(page.get("title") or "")[:80], " > ".join(str(x) for x in page.get("category_path") or []) or "(not shown)",
                             "sold out" if in_stock is False else "now %s %s, above the budget" % (price, self.cur),
                             " - but they carry the old value of a changed requirement unless their page states the new one" if self.changed and self.dropped else ""))
        if self.question_open and self.messages:
            notes.append("The person asked: %s - write your one-line reply." % encode(self.messages[-1][:200]))
        if self.wants_reason():
            notes.append("A reason is required with the order: write the claims about your choice.")
        if self.spelled and not self.lost:
            notes.append("The model lines were read on their own: the code the person wrote is spelled by the model line of %s%s." % (
                ", ".join(key_text(k) for k in sorted(self.spelled)[:4]),
                "; of these, %s is in the colour they named" % ", ".join(key_text(k) for k in sorted(self.spelled_in_colour)[:4]) if self.spelled_in_colour else ""))
        return "\n".join(notes)

    def key_in(self, text: Any, keys: List[Key]) -> Optional[Key]:
        text = low(text).strip(" .")
        if "::" in text:
            pid, _, sku = text.partition("::")
            pid, sku = pid.strip(), sku.strip()
            exact = next((k for k in keys if low(k[0]) == pid and low(k[1]) == sku), None)
            same = [k for k in keys if low(k[0]) == pid]
            return exact or (same[0] if len(same) == 1 else None)
        matches = [k for k in keys if low(k[0]) == text]
        return matches[0] if len(matches) == 1 else None


# =============================================================================================== deciding
class _Decide:
    """The decide role over the evidence table, cross-examined by code; named candidates; ranking."""

    def decide(self, keys: List[Key]) -> Tuple[Optional[Key], Optional[Dict[str, Any]]]:
        prompt = [{"role": "system", "content": DECIDE_RULES},
                  {"role": "user", "content": "The person's request:\n%s\n\nWhat they said since:\n%s\n\nOrder conditions: %s\n\n%s\n\nCandidates:\n%s" % (
                      self.request, "\n".join("- " + t for t in self.messages) or "(nothing)", encode(self.rec), self.situation(), self.table(keys))}]
        tool = self.decide_tool()
        answer = self.models.ask(R_DECIDE, prompt, tool, deadline=CLOSING_SECONDS + 10)
        steps = [p for p in self.rec.get("priorities") or [] if isinstance(p, dict)]
        for entry in (answer or {}).get("candidates") or []:
            found = self.key_in(entry.get("key"), keys) if isinstance(entry, dict) else None
            for step in steps if found else []:
                self.rank_value(found, entry, step)
        if answer is None:
            quick = self.models.ask(R_QUICK, prompt + [{"role": "user", "content": QUICK_PROMPT}], QUICK_TOOL, deadline=CLOSING_SECONDS + 10)
            if quick is None and self.watch.elapsed() < CLOSING_SECONDS:
                quick = self.models.last_model(R_QUICK, prompt + [{"role": "user", "content": QUICK_PROMPT}], QUICK_TOOL)
            key = self.key_in((quick or {}).get("choice"), keys)
            return (key, {"choice": quick.get("choice"), "why": quick.get("why")}) if key is not None and quick else (None, None)
        key, objection = self.cross_examine(answer, keys)
        if objection and self.watch.elapsed() < CLOSING_SECONDS - 20:
            prompt.append({"role": "user", "content": "Your answer was: %s\n\n%s Answer again with the %s tool." % (encode(answer)[:6000], objection, R_DECIDE)})
            second = self.models.ask(R_DECIDE, prompt, tool, deadline=CLOSING_SECONDS + 10)
            if second is not None:
                answer = second
                key, _ = self.cross_examine(second, keys, final=True)
                key = self.rank_winner(second, keys, key)
        return key, answer

    def rank_winner(self, answer: Dict[str, Any], keys: List[Key], key: Optional[Key]) -> Optional[Key]:
        """Among candidates the person named and ranked: the first by their steps on the values the decider quoted
        from the pages, when that differs from its second choice on a step both state."""
        steps = [p for p in self.rec.get("priorities") or [] if isinstance(p, dict)]
        if key is None or not steps or str(steps[0].get("direction")) not in ("higher", "lower", "cheaper") or not (self.named_keys() or self.named_names()):
            return key
        entries = {f: e for e in answer.get("candidates") or [] if isinstance(e, dict) for f in [self.key_in(e.get("key"), keys)] if f}
        if key not in entries:
            return key
        self.settle_units(entries, steps)
        ranked = self.rank(entries, steps, everyone=bool(self.named_keys()))
        return ranked[0] if ranked and ranked[0] != key and self.comparable(ranked[0], key, entries, steps) else key

    def decide_tool(self) -> Dict[str, Any]:
        tool = DECIDE_TOOL if self.wants_reason() else DECIDE_TOOL_NO_CLAIMS
        if not any(isinstance(p, dict) and p.get("direction") in ("higher", "lower") for p in self.rec.get("priorities") or []):
            return tool
        tool = json.loads(json.dumps(tool))
        item = tool["function"]["parameters"]["properties"]["candidates"]["items"]
        if self.named_keys():
            item["properties"] = {n: item["properties"][n] for n in ("key", "ranks")}
            item["required"] = ["key", "ranks"]
            return tool
        item["required"] = item["required"] + ["ranks"]
        return tool

    # ------------------------------------------------------------------------------ reading an assessment
    def line_for(self, entry: Dict[str, Any], must: Dict[str, Any]) -> Dict[str, Any]:
        for line in entry.get("musts") or []:
            if isinstance(line, dict) and (low(line.get("must")) == low(must.get("text")) or word_set(must.get("text")) <= word_set(line.get("must"))):
                return line
        return {}

    def quoted_place(self, key: Key, entry: Dict[str, Any], must: Dict[str, Any]) -> str:
        """Where on the page the decider's 'met' quote stands, if it states the value at all."""
        line = self.line_for(entry, must)
        quote = normal(strip_place(line.get("quote")))
        if line.get("verdict") != "met" or not quote:
            return ""
        if not gives_value(quote.split("=", 1)[-1], float(as_number(must.get("value")) or 0), low(must.get("unit")), str(must.get("relation") or "exact")):
            return ""
        page = self.pages.get(key[0]) or {}
        options = str(variant_of(page, key[1]).get("options") or "")
        facts = page.get("facts") or {}
        places = (("options", options), ("facts", "; ".join("%s = %s" % i for i in facts.items() if letters(i[0]) != "model")),
                  ("model line" if self.wants_reason() else "facts", "; ".join("%s = %s" % i for i in facts.items() if letters(i[0]) == "model")),
                  ("title", str(page.get("title") or "")))
        place = next((name for name, text in places if text and appears(quote, text)), "")
        return "" if place != "options" and self.where_stated(key, must)[1] is not None else place

    def identity_doubts(self, entry: Dict[str, Any]) -> List[str]:
        doubts = entry.get("doubts") if isinstance(entry.get("doubts"), dict) else {}
        named = self.makers() or self.models_named() or self.named_names() or self.wants_reason()
        kinds = ["another_kind"] + (["look_alike"] if named else []) + (["other_model"] if self.models_named() and not self.lost else []) + (["restored"] if self.wants_reason() else [])
        return ["%s: %s" % (k.replace("_", " "), doubts[k]) for k in kinds if not blank(doubts.get(k))]

    def borrowed_doubts(self, key: Key, entry: Dict[str, Any], keys: List[Key]) -> List[str]:
        """Doubt words that stand on another listing's page, not this one's."""
        doubts = entry.get("doubts") if isinstance(entry.get("doubts"), dict) else {}
        written = [str(doubts[k]) for k in ("another_kind", "look_alike", "other_model", "restored") if not blank(doubts.get(k))]
        own = page_text(self.pages.get(key[0]) or {}, self.cur)
        others = [page_text(self.pages.get(o[0]) or {}, self.cur) for o in dict.fromkeys(o for o in keys if o[0] != key[0])]
        borrowed = [t for t in written if not appears(t, own) and any(appears(t, p) for p in others)]
        met = all(self.line_for(entry, m).get("verdict", "met") == "met" for m in self.musts()) and self.on_shelf(entry)
        return borrowed if borrowed and len(borrowed) == len(written) and met else []

    def sound(self, entry: Dict[str, Any]) -> bool:
        if "fits" not in entry and entry.get("key") and self.named_keys():
            return True
        return bool(entry.get("fits")) and not self.identity_doubts(entry) and self.on_shelf(entry) and all(
            self.line_for(entry, m).get("verdict", "met") == "met" for m in self.musts())

    def on_shelf(self, entry: Dict[str, Any]) -> bool:
        shelf = str(self.rec.get("category") or "")
        if not shelf or self.named_keys() or self.named_names():
            return True
        labels = lambda quote: {normal(p) for p in re.split(r"[>/|]", str(quote or ""))}
        quoted = any(isinstance(l, dict) and str(l.get("verdict")) == "met" and normal(shelf) in labels(l.get("quote")) for l in entry.get("musts") or [])
        path = (self.pages.get(str(entry.get("key") or "").split("::")[0]) or {}).get("category_path")
        return quoted and (not path or normal(shelf) in {normal(x) for x in path})

    def preferences_met(self, entry: Dict[str, Any]) -> int:
        wanted = [word_set(p.get("text")) for p in self.rec.get("prefer") or [] if isinstance(p, dict) and p.get("text")]
        return sum(1 for said in entry.get("preferences_met") or [] if any(w & word_set(said) for w in wanted)) if wanted else 0

    def makers_listing(self, key: Key) -> bool:
        brands = {low(self.rows[o].get("brand")) for o in self.maker_rows if o in self.rows and self.rows[o].get("brand")}
        return key[0] in self.maker_rows or low((self.pages.get(key[0]) or {}).get("brand")) in brands

    def borrowed_note(self, rows: List[Key], entries: Dict[Key, Dict[str, Any]], keys: List[Key]) -> str:
        found = next(((o, w) for o in rows if o in entries for w in [self.borrowed_doubts(o, entries[o], keys)] if w), None)
        return (" Your doubt on %s (%s) is not written on its page but on another listing's: judge that page on its own words." % (
            key_text(found[0]), encode(found[1][0][:80]))) if found else ""

    def maker_note(self, key: Key, entry: Dict[str, Any], keys: List[Key], entries: Optional[Dict[Key, Dict[str, Any]]] = None) -> str:
        if not self.makers() or not self.maker_rows or self.named_keys() or self.named_names() or self.makers_listing(key) or entry.get("preferences_met"):
            return ""
        theirs = [o for o in keys if o != key and self.makers_listing(o)]
        if self.changed and self.dropped:
            theirs = [o for o in theirs if all(self.proven(o, m) for m in self.changed if as_number(m.get("value")) is not None)]
        if not theirs:
            return ""
        shelf = lambda o: " > ".join(str(x) for x in (self.pages.get(o[0]) or {}).get("category_path") or []) or "not shown"
        where = ("its facts" if self.wants_reason() else "its options or facts" if self.changed and self.dropped
                 else "its options, its facts or, when those say nothing of it, its title, which is still the seller's statement")
        return ("The person prefers %s, and their firm requirements matter most: the store's %s listings on the table are %s. Each of them on the "
                "department the person named is that kind of thing in this store, whatever its title calls it. If one of them meets every must in "
                "%s (a value written in another unit of the same amount counts), it comes before any other maker's listing - choose it; if none "
                "does, keep yours and say in why which must each of them fails.%s" % (
                    " / ".join(self.makers()[:2]), " / ".join(self.makers()[:2]), ", ".join("%s (shelf: %s)" % (key_text(o), shelf(o)) for o in theirs[:4]),
                    where, self.borrowed_note(theirs[:4], entries or {}, keys)))

    def same_family(self, key: Key, entries: Dict[Key, Dict[str, Any]], keys: List[Key], strict: bool = True) -> List[Key]:
        """After a stockout: other variants of the lost listing that prove every figure."""
        sold = [k for k in self.lost if self.live.get(k, (None, None))[0] is False]
        if not sold or self.named_keys() or self.named_names() or (self.changed and self.dropped):
            return []
        stems = {listing_of(k[1]) for k in sold}
        if listing_of(key[1]) in stems:
            return []
        kin = lambda o: listing_of(o[1]) in stems and o != key and self.buyable(o) and all(
            self.where_stated(o, m)[1] is None and self.proven(o, m) for m in self.figure_musts())
        return [o for o in keys if kin(o) and (not strict or o not in entries or self.sound(entries[o]) or self.borrowed_doubts(o, entries[o], keys))]

    def plain_unassessed(self, key: Key, entries: Dict[Key, Dict[str, Any]], keys: List[Key]) -> List[Key]:
        rows = [o for o in keys if o != key and o not in entries and self.plain_everywhere(o)]
        return sorted(rows, key=lambda o: (not self.makers_listing(o), keys.index(o)))

    # ------------------------------------------------------------------------------ cross-examination
    def cross_examine(self, answer: Dict[str, Any], keys: List[Key], final: bool = False) -> Tuple[Optional[Key], str]:
        """Check the decider's choice against the pages; return the choice and, when something is wrong, one
        specific objection to put to the decider."""
        entries: Dict[Key, Dict[str, Any]] = {}
        for entry in answer.get("candidates") or []:
            if isinstance(entry, dict):
                found = self.key_in(entry.get("key"), keys)
                if found:
                    entries[found] = entry
        order = [self.key_in(x, keys) for x in [answer.get("choice")] + list(answer.get("ranking") or [])]
        order = [k for k in dict.fromkeys(order) if k is not None]
        key = order[0] if order else None
        if key is None:
            fitting = [k for k, e in entries.items() if self.sound(e)]
            key = fitting[0] if fitting else None
        self.backups = list(dict.fromkeys(o for o in [o for o in order[1:] if o not in entries or self.sound(entries[o])]
                                          + [k for k, e in entries.items() if self.sound(e)] if o != key))
        if key is None or final:
            return key, ""
        entry = entries.get(key) or {}
        if key not in entries and entries:
            note = self.maker_note(key, {}, keys)
            troubled = ("bare", "contradiction", "other", "weak") if self.wants_reason() else ("bare", "contradiction", "other")
            weak = next((m for m in self.figure_musts() if self.grade(key, m)[0] in troubled), None)
            plainer = next((o for o in keys if o != key and self.plain_everywhere(o)), None)
            evidence = " Its copies: %s; %s states it plainly." % (self.figure_note(key, weak), key_text(plainer)) if weak is not None and plainer is not None else ""
            pool = {o for o in self.spelled_in_colour if o not in self.lost} or {o for o in self.spelled if o not in self.lost}
            spelled = [o for o in keys if o != key and o in pool and self.buyable(o)] if self.spelled and key not in self.spelled else []
            model_note = (" The model lines were read on their own: %s's model line spells %s as the person wrote it, and a code in a title or an "
                          "option alone is advertising." % (key_text(spelled[0]), encode(self.models_named()[0]))) if spelled else ""
            return key, ("Your choice %s is not among the candidates you assessed. Assess it too - its musts with the page's words quoted, its doubts - "
                         "or choose one you assessed." % key_text(key)) + evidence + model_note + (" " + note if note else "")
        good = ("facts",) if self.wants_reason() else ("options", "facts")
        changed = {low(m.get("text")) for m in self.changed} if self.dropped else set()
        mine = self.preferences_met(entry)
        index = {o: i for i, o in enumerate(keys)}
        doubted = lambda e: not blank(((e or {}).get("doubts") or {}).get("page"))
        standing = lambda o, must=None: (not self.plain_everywhere(o), must is not None and self.grade(o, must)[0] == "contradiction", doubted(entries.get(o)),
                                         self.preferences_met(entries.get(o) or {}) < mine,
                                         bool(self.wants_reason() and not (self.pages.get(o[0]) or {}).get("brand")), index.get(o, len(keys)))
        for must in self.figure_musts():
            place = self.quoted_place(key, entry, must)
            omitted = place not in good and (place == "model line" or not normal(self.line_for(entry, must).get("quote") or "")) and self.proven(key, must, good)
            if place in good or omitted:
                place = place if place in good else " or ".join(good)
                title_clash = self.where_stated(key, must)[2]
                steady = sorted([o for o, e in entries.items() if o != key and self.sound(e) and self.quoted_place(o, e, must) in good
                                 and self.where_stated(o, must)[2] is None and (low(must.get("text")) in changed or self.preferences_met(e) >= mine) and not doubted(e)
                                 and (not self.wants_reason() or (self.pages.get(o[0]) or {}).get("brand") or not (self.pages.get(key[0]) or {}).get("brand"))]
                                if title_clash is not None else [], key=lambda o: standing(o, must))
                unassessed = self.plain_unassessed(key, entries, keys) if not steady and title_clash is not None and low(must.get("text")) in changed else []
                if steady:
                    return key, ("Your choice %s writes %g in its title but %g %s in its %s: the page contradicts itself. %s states %g %s without a "
                                 "contradiction. Choose it, or say in why your page is right." % (
                                     key_text(key), title_clash, as_number(must.get("value")), must.get("unit") or "", place, key_text(steady[0]),
                                     as_number(must.get("value")), must.get("unit") or ""))
                if unassessed:
                    return key, ("Your choice %s writes %g in its title but %g %s in its %s: the page contradicts itself. Rows you did not assess state "
                                 "%g %s in their options or facts: %s. Assess them too, then choose, or say in why your page is right." % (
                                     key_text(key), title_clash, as_number(must.get("value")), must.get("unit") or "", place, as_number(must.get("value")),
                                     must.get("unit") or "", ", ".join(key_text(o) for o in unassessed[:3])))
                continue
            strict = good == ("facts",) or low(must.get("text")) in changed or not self.rec.get("prefer")
            rivals = [o for o, e in entries.items() if o != key and self.sound(e) and self.quoted_place(o, e, must) in good and (strict or self.preferences_met(e) >= mine)]
            rivals.sort(key=lambda o: standing(o, must))
            unassessed = self.plain_unassessed(key, entries, keys) if not rivals and (low(must.get("text")) in changed or place == "title") else []
            quote = self.line_for(entry, must).get("quote")
            where = {"title": "stands only in its title", "options": "stands only in its options, and a reason quotes a fact",
                     "model line": "stands only on its model line, which names a model"}
            other_unit = quote and (self.grade(key, must)[0] == "foreign" or any(
                w and not same_unit(w, low(must.get("unit"))) for _, w in figures_in(normal(strip_place(quote)).split("=", 1)[-1])))
            told = ("your quote %s %s" % (encode(quote), where[place]) if quote and place in where else
                    "your quote %s writes it in another unit - if that is the very amount they named, say so in why" % encode(quote) if other_unit else
                    "your quote %s does not write that value on its page" % encode(quote) if quote else "you quoted nothing for it")
            if rivals:
                return key, ("Your choice %s is not shown to meet %s in its own options or facts: %s. %s states %g %s there (%s). Choose that one, or "
                             "quote the words of your choice's options or facts that state that very value." % (
                                 key_text(key), encode(must.get("text")), told, key_text(rivals[0]), as_number(must.get("value")), must.get("unit") or "",
                                 self.figure_note(rivals[0], must) or "its quote"))
            if unassessed:
                return key, ("Your choice %s is not shown to meet %s in its own options or facts: %s. Rows you did not assess state %g %s in their "
                             "options or facts: %s. Assess them too, then choose, or quote the words of your choice's options or facts that state "
                             "that very value." % (key_text(key), encode(must.get("text")), told, as_number(must.get("value")), must.get("unit") or "",
                                                   ", ".join(key_text(o) for o in unassessed[:3])))
            if self.wants_reason() and not self.proven(key, must, good) and self.grade(key, must)[0] != "foreign" and any(
                    self.proven(o, must, ("facts",)) for o in keys if o != key and self.buyable(o) and (o not in entries or self.sound(entries[o]))):
                return key, ("Your choice %s states %s %s; a reason the person can trust quotes a fact written under that property's own label. "
                             "Choose a candidate whose facts state it, or say none_fit with three searches for listings whose facts do, and still "
                             "choose the closest." % (key_text(key), encode(must.get("text")), {
                                 "title": "only in its title", "options": "only in its options",
                                 "model line": "only on its model line, which names a model"}.get(place, "in none of its facts")))
        shelf = str(self.rec.get("category") or "")
        path_of = lambda o: " > ".join(str(x) for x in (self.pages.get(o[0]) or {}).get("category_path") or []) or "(not shown)"
        if shelf and not self.named_keys() and not self.named_names() and not self.on_shelf(entry):
            shelved = [o for o, e in entries.items() if o != key and self.sound(e)]
            kin = self.same_family(key, entries, keys, strict=False)
            lost = next((k for k in self.lost if kin and listing_of(k[1]) == listing_of(kin[0][1])), None)
            family = (" After a loss the same product comes before another product: %s %s the sku family of the variant carted before, %s, whose "
                      "category path was %s." % (", ".join(key_text(o) for o in kin[:3]), "is" if len(kin) == 1 else "are", key_text(lost), path_of(lost))) if kin and lost else ""
            return key, ("The person's required department is %s, and your choice %s (category path: %s) has no met line quoting that shelf label "
                         "from its category path: a listing on another shelf is not what they asked for, whatever its title or facts state. %sAnswer "
                         "again with a line for that department on every candidate - met only when one label of the shelf path - the words between "
                         "its '>' marks - is that department's name word for word, a label holding it inside more words being another department, "
                         "quoted - and choose one whose shelf is that department, or say none_fit when none is.%s" % (
                             encode(shelf), key_text(key), path_of(key), "%s quotes it and fits. " % key_text(shelved[0]) if shelved else "", family))
        kin = self.same_family(key, entries, keys)
        if kin:
            return key, ("%s %s the same product as the variant carted before - the same sku family - and %s. After a loss the same product in another "
                         "listing comes before another product, in another colour too, the first of them on the table. %s, or keep yours and say in "
                         "why yours is the same product." % (
                             ", ".join(key_text(o) for o in kin[:3]), "is" if len(kin) == 1 else "are",
                             "is in stock within their money" if len(kin) == 1 else "are in stock within their money",
                             "Choose one of them" if all(o in entries and self.sound(entries[o]) for o in kin[:3]) else
                             "Assess those you did not assess and judge each one you ruled out again on its own page's words, then choose one of them if "
                             "its own page meets every firm requirement - a colour they prefer is no firm requirement") + self.borrowed_note(kin[:3], entries, keys))
        if self.spelled and key not in self.spelled and listing_of(key[1]) not in {listing_of(k[1]) for k in self.lost}:
            pool = {o for o in self.spelled_in_colour if o not in self.lost} or {o for o in self.spelled if o not in self.lost}
            better = [o for o in keys if o != key and o in pool and self.buyable(o) and (o not in entries or self.sound(entries[o])
                      or all(self.line_for(entries[o], m).get("verdict", "met") == "met" for m in self.musts()))]
            if better:
                ruled_out = better[0] in entries and not self.sound(entries[better[0]])
                return key, ("The model lines were read on their own: %s's model line spells %s as the person wrote it, while your choice's reads %s. The "
                             "named model is the page whose model line spells it, whatever a title or an option says. %s, or keep yours and say in why "
                             "yours is that model." % (
                                 key_text(better[0]), encode(self.models_named()[0]), encode(((self.pages.get(key[0]) or {}).get("facts") or {}).get("model") or "(none)"),
                                 "Choose it" if better[0] in entries and not ruled_out else
                                 "You ruled it out: judge it again on its own page's words - its model line names the model and this variant's options say "
                                 "which colour arrives, a colour they prefer being no firm requirement - and choose it if its own page meets every firm "
                                 "requirement" if ruled_out else
                                 "Assess it too, then choose it if its own page meets every firm requirement - a colour they prefer is no firm requirement"))
        note = self.maker_note(key, entry, keys, entries)
        if note:
            return key, note
        if self.makers() and self.maker_rows and not self.makers_listing(key) and entry.get("preferences_met") and not self.named_keys() and not self.named_names():
            theirs = [o for o, e in entries.items() if o != key and self.makers_listing(o) and self.sound(e)]
            if theirs:
                return key, ("The store's filter for %s did not return your choice %s, whose brand field is %s, while %s, which that filter returned, "
                             "fits. The brand field says whose listing it is: choose it, or keep yours and say in why yours is that maker's." % (
                                 " / ".join(self.makers()[:2]), key_text(key), (self.pages.get(key[0]) or {}).get("brand") or "(empty)", key_text(theirs[0])))
        if self.wants_reason() and not blank((entry.get("doubts") or {}).get("restored")):
            fresh = sorted([o for o, e in entries.items() if o != key and self.sound(e)], key=lambda o: standing(o))
            if fresh:
                return key, ("You doubted your choice %s yourself as a restored unit (%s), while %s fits with no such doubt. A reason the person can "
                             "trust never rests on a refurbished or otherwise restored unit while a new one fits: choose it, or say in why yours is new." % (
                                 key_text(key), encode(str((entry.get("doubts") or {}).get("restored"))[:80]), key_text(fresh[0])))
        if self.wants_reason() and not (self.pages.get(key[0]) or {}).get("brand") and not self.named_keys() and not self.named_names():
            branded = sorted([o for o, e in entries.items() if o != key and self.sound(e) and (self.pages.get(o[0]) or {}).get("brand")
                              and all(self.proven(o, m, good) for m in self.figure_musts())], key=standing)
            if branded:
                return key, ("The person wants a reason they can trust, and your choice %s has an empty brand field - no maker stands behind it - while "
                             "%s fits with its brand field filled. Choose it, or keep yours and say in why a claim about it can be trusted." % (
                                 key_text(key), key_text(branded[0])))
            listed = [o for o in keys if o != key and o not in entries and (self.pages.get(o[0]) or {}).get("brand") and self.buyable(o)]
            if listed:
                return key, ("The person wants a reason they can trust, and your choice %s has an empty brand field - no maker stands behind it. The "
                             "table also holds candidates whose brand field is filled: %s. If one of them meets every requirement on its own page, "
                             "choose it; otherwise keep yours and say in why a claim about it can be trusted." % (
                                 key_text(key), ", ".join(key_text(o) for o in listed[:4])))
        if self.wants_reason() and not self.named_keys() and not self.named_names():
            for must in self.figure_musts():
                if not self.page_writes_other(key, must):
                    continue
                clean_ones = sorted([o for o, e in entries.items() if o != key and self.sound(e) and not self.page_writes_other(o, must)
                                     and self.quoted_place(o, e, must) in good and self.preferences_met(e) >= mine], key=lambda o: standing(o, must))
                if clean_ones:
                    return key, ("Your choice %s's page also writes another figure in %s than the person's %g %s, so what it states for this variant is "
                                 "in doubt, while %s states %g %s with no other figure in that unit. Choose it, or keep yours and say in why your page "
                                 "states the person's value for this variant." % (
                                     key_text(key), must.get("unit") or "that unit", as_number(must.get("value")), must.get("unit") or "",
                                     key_text(clean_ones[0]), as_number(must.get("value")), must.get("unit") or ""))
                break
        return key, self.ranking_objection(key, entries)

    # ------------------------------------------------------------------------------ ranking
    def ranking_objection(self, key: Key, entries: Dict[Key, Dict[str, Any]]) -> str:
        steps = [p for p in self.rec.get("priorities") or [] if isinstance(p, dict)]
        if not steps or str(steps[0].get("direction")) not in ("higher", "lower", "cheaper"):
            return ""
        self.settle_units(entries, steps)
        ranked = self.rank(entries, steps, everyone=bool(self.named_keys()))
        clash = self.rank_clash(ranked, key, entries, steps[0]) if key in entries else ""
        if ranked and ranked[0] != key and key in entries and self.comparable(ranked[0], key, entries, steps):
            unit = lambda o, st: self.rank_unit.get((o, low(st.get("text"))), "") if st.get("direction") != "cheaper" else self.cur
            quoted = lambda o, st: normal(strip_place(next((l.get("quote") for l in entries[o].get("ranks") or [] if isinstance(l, dict) and low(l.get("step")) == low(st.get("text"))), "")))
            titled = lambda o, st: bool(quoted(o, st)) and quoted(o, st) in normal((self.pages.get(o[0]) or {}).get("title") or "")
            told = lambda o, st, f: ("%g (your number for '%s')" % (f, quoted(o, st)) if (o, low(st.get("text"))) in self.rank_converted and quoted(o, st)
                                     else ("%g %s" % (f, unit(o, st))).strip())
            shown = lambda o: ", ".join("%s %s" % (str(st.get("text"))[:60], ("only in its title" if titled(o, st) else "not stated") if f is None else told(o, st, f))
                                        for st in steps if str(st.get("direction")) in ("higher", "lower", "cheaper") for f in [self.rank_value(o, entries[o], st)])
            lines = [(st, next((l for l in entries[ranked[0]].get("ranks") or [] if isinstance(l, dict) and low(l.get("step")) == low(st.get("text"))), {}))
                     for st in steps if str(st.get("direction")) in ("higher", "lower")]
            away = [(st, l) for st, l in lines for f in [self.rank_value(ranked[0], entries[ranked[0]], st)]
                    if f is not None and as_number(l.get("number")) != f and f in {g for g, _ in figures_in(normal(l.get("quote") or "").split("=", 1)[-1])}]
            stated = (" Its page states %s for %s: that is its value there, however implausible it looks, since you rank what the sellers state." % (
                encode(away[0][1].get("quote")), str(away[0][0].get("text"))[:40])) if away else ""
            if low(key_text(ranked[0])) in self.named_keys():
                stated += " It is one of the candidates the person named, and a candidate they named stays in the ranking whatever kind of thing its page seems to be."
            if any(titled(key, st) and self.rank_value(key, entries[key], st) is None for st in steps if str(st.get("direction")) in ("higher", "lower")):
                stated += (" A figure only a title gives is the seller's advertising, weaker than what options or facts state: a candidate whose title "
                           "alone claims one ranks after every candidate whose options or facts state one, and its title only breaks a tie.")
            return (clash + " " if clash else "") + (
                "By the person's ranking and the values you wrote from the pages, %s comes before your choice - it has %s; yours has %s.%s The first "
                "step where they differ decides, and a later step only breaks a tie; every candidate on the table is in stock within their %s %s, and "
                "the values are ranked as the pages state them. Choose it, or correct a value you wrote that is not what its page states (in one unit "
                "for every candidate)." % (key_text(ranked[0]), shown(ranked[0]), shown(key), stated,
                                            "%g" % self.budget() if self.budget() is not None else "stated", self.cur))
        return clash

    def rank_line(self, entry: Dict[str, Any], step: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        others = [p for p in self.rec.get("priorities") or [] if isinstance(p, dict) and low(p.get("text")) != low(step.get("text"))]
        own = word_set(step.get("text")) - set().union(*[word_set(p.get("text")) for p in others]) if others else word_set(step.get("text"))
        return next((l for l in entry.get("ranks") or [] if isinstance(l, dict) and (low(l.get("step")) == low(step.get("text")) or (word_set(l.get("step")) & own))), None)

    def rank_value(self, key: Key, entry: Dict[str, Any], step: Dict[str, Any]) -> Optional[float]:
        """The value this variant has on a ranking step, from the decider's quote when it is on the page;
        a title-only quote counts only through the options/facts copy; a range or list is no value."""
        if step.get("direction") == "cheaper":
            return as_number(self.live.get(key, (None, None))[1])
        page = self.pages.get(key[0]) or {}
        whole = normal(page_text(page, self.cur))
        line = self.rank_line(entry, step)
        memo = (key, low(step.get("text")))
        if memo in self.rank_settled:
            return self.rank_cache.get(memo)
        quote = normal(strip_place((line or {}).get("quote")))
        if quote and re.search(r"(?<![^\W_])\d+(?:\.\d+)?\s*(?:-|–|~|to)\s*\d", quote.split("=", 1)[-1]):
            apart = re.sub(r"(?<![^\W_])\d+(?:\.\d+)?\s*(?:-|–|~|to)\s*\d+(?:\.\d+)?", " ", quote)
            single = {f for f, _ in figures_in(apart)}
            if not (line and as_number(line.get("number")) is not None and float(as_number(line.get("number"))) in single):
                self.rank_cache[memo] = None
                return None
        if line and quote and appears(quote, whole) and as_number(line.get("number")) is not None:
            found = float(as_number(line.get("number")))
            written = figures_in(quote.split("=", 1)[-1])
            if written and found <= 0 < written[0][0]:
                found = written[0][0]
            options = str(variant_of(page, key[1]).get("options") or "")
            body = normal(options + " " + "; ".join("%s = %s" % i for i in (page.get("facts") or {}).items()))
            cell = self.cell_for(key, {"text": step.get("text")}) or {}
            said, stated = figures_in(quote), figures_in(str(cell.get("options") or cell.get("facts") or "").split("=", 1)[-1])
            if appears(quote, page.get("title")) and not appears(quote, body):
                found = stated[0][0] if said and stated and same_unit(said[0][1], stated[0][1]) else None
                title_only = True
            else:
                title_only = False
            self.rank_cache[memo] = found
            self.rank_unit[memo] = next((u for f, u in written if f == found), written[0][1] if written else "")
            if written and found is not None and found not in {f for f, _ in written} and not title_only:
                self.rank_converted.add(memo)
            else:
                self.rank_converted.discard(memo)
        return self.rank_cache.get(memo)

    def rank_clash(self, ranked: List[Key], key: Key, entries: Dict[Key, Dict[str, Any]], step: Dict[str, Any]) -> str:
        if str(step.get("direction")) not in ("higher", "lower"):
            return ""
        for o in ranked[:ranked.index(key) + 1] if key in ranked else [key]:
            found = self.rank_value(o, entries[o], step)
            quote = normal(strip_place((self.rank_line(entries[o], step) or {}).get("quote")))
            facts = normal("; ".join("%s = %s" % i for i in ((self.pages.get(o[0]) or {}).get("facts") or {}).items()))
            fact = str((self.cell_for(o, {"text": step.get("text")}) or {}).get("facts") or "")
            unit = self.rank_unit.get((o, low(step.get("text"))), "")
            own = {f for f, w in figures_in(fact.split("=", 1)[-1]) if w and unit and same_unit(w, unit)} if "=" in fact else set()
            if found is not None and quote and not appears(quote, facts) and own and found not in own and not ({f for f, _ in figures_in(quote)} & own):
                return ("For %s you ranked %s on %g from %s, while the fact under that property's own label on its page reads %s. Say which of the two "
                        "this page states for its %s - an option that is only a figure in a unit several properties share states nothing for the "
                        "property when its own fact and the title state another value - rank every candidate on what its page states there, and "
                        "choose again." % (str(step.get("text"))[:60], key_text(o), found, encode(quote), encode(fact[:80]), str(step.get("text"))[:40]))
        return ""

    def settle_units(self, entries: Dict[Key, Dict[str, Any]], steps: List[Dict[str, Any]]) -> None:
        """When one candidate's number was converted while two or more others are in the page's own unit, use its written figure."""
        for step in steps:
            if str(step.get("direction")) not in ("higher", "lower"):
                continue
            for k, e in entries.items():
                self.rank_value(k, e, step)
            memos = [((k, low(step.get("text"))), k) for k in entries]
            rewritten = [(m, k) for m, k in memos if m in self.rank_converted]
            faithful = [m for m, _ in memos if m not in self.rank_converted and self.rank_cache.get(m) is not None]
            if len(rewritten) != 1 or len(faithful) < 2:
                continue
            memo, k = rewritten[0]
            unit = self.rank_unit.get(memo, "")
            if not all(same_unit(self.rank_unit.get(o, ""), unit) and self.rank_unit.get(o, "") for o in faithful):
                continue
            line = next((l for l in entries[k].get("ranks") or [] if isinstance(l, dict) and low(l.get("step")) == low(step.get("text"))), None)
            written = figures_in(normal((line or {}).get("quote") or "").split("=", 1)[-1])
            if len(written) == 1:
                self.rank_cache[memo] = written[0][0]
                self.rank_converted.discard(memo)
                self.rank_settled.add(memo)

    def rank(self, entries: Dict[Key, Dict[str, Any]], steps: List[Dict[str, Any]], everyone: bool = False) -> List[Key]:
        fitting = [(k, e) for k, e in entries.items() if everyone or self.sound(e)]

        def order(item: Tuple[Key, Dict[str, Any]]) -> Tuple:
            parts = []
            for step in steps:
                direction = str(step.get("direction"))
                if direction not in ("higher", "lower", "cheaper"):
                    break
                f = self.rank_value(item[0], item[1], step)
                parts.append((f is None, -(f or 0) if direction == "higher" else (f or 0)))
            return tuple(parts)
        return [k for k, _ in sorted(fitting, key=order)]

    def comparable(self, one: Key, other: Key, entries: Dict[Key, Dict[str, Any]], steps: List[Dict[str, Any]]) -> bool:
        for step in steps:
            if str(step.get("direction")) not in ("higher", "lower", "cheaper"):
                break
            first, second = self.rank_value(one, entries[one], step), self.rank_value(other, entries[other], step)
            if first is None and second is None:
                return False
            if first is not None and second is not None and step.get("direction") != "cheaper":
                units = [self.rank_unit.get((k, low(step.get("text"))), "") for k in (one, other)]
                if not (bool(units[0]) == bool(units[1]) and same_unit(units[0], units[1])) and not any((k, low(step.get("text"))) in self.rank_converted for k in (one, other)):
                    return False
            if first != second:
                return True
        return False

    def fallback_choice(self, keys: List[Key]) -> Optional[Key]:
        for k in self.backups:
            if k in keys:
                return k
        if not keys:
            return None
        ruled = {f for e in (self.last_answer or {}).get("candidates") or [] if isinstance(e, dict)
                 for f in [self.key_in(e.get("key"), keys)] if f and not self.sound(e)}
        recent = [k for k in keys if k[0] in self.page_order[self.pages_before_add:]] if self.first_add else []
        order = recent + [k for k in keys if k not in recent]
        return max(order, key=lambda k: (k not in ruled, sum(self.proven(k, m) for m in self.figure_musts()), -order.index(k)))

    # ------------------------------------------------------------------------------ named candidates
    def spells_name(self, name: str, key: Key) -> bool:
        page = self.pages.get(key[0]) or {}
        text = low("%s %s %s %s" % (page.get("brand") or "", (page.get("facts") or {}).get("model") or "", page.get("title") or "",
                                    variant_of(page, key[1]).get("options") or ""))
        return all(w in text for w in low(name).split())

    def spells_by_line(self, name: str, key: Key) -> bool:
        page = self.pages.get(key[0]) or {}
        return low(normal(name)) == low(normal("%s %s" % (page.get("brand") or "", (page.get("facts") or {}).get("model") or "")))

    def spells_whole(self, name: str, key: Key) -> bool:
        page = self.pages.get(key[0]) or {}
        said, brand, title = low(normal(name)), low(normal(page.get("brand") or "")), low(normal(page.get("title") or ""))
        return self.spells_by_line(name, key) or title.startswith(said) or low(normal("%s %s" % (brand, title))).startswith(said)

    def match_names(self, names: List[str], keys: List[Key]) -> Dict[str, Key]:
        lines = []
        for k in keys[:TABLE_LIMIT * 2]:
            page = self.pages[k[0]]
            model = (page.get("facts") or {}).get("model") or ""
            lines.append("key=%s | brand field: %s | model line: %s | brand field then model line: %s | options: %s | title: %s" % (
                key_text(k), page.get("brand") or "(empty)", model or "(none)", ("%s %s" % (page.get("brand") or "", model)).strip() or "(none)",
                variant_of(page, k[1]).get("options") or "(none)", str(page.get("title") or "")[:160]))
        prompt = [{"role": "system", "content": NAMES_RULES}, {"role": "user", "content": "The names: %s\n\nThe listings:\n%s" % ("; ".join(names), "\n".join(lines))}]
        answer = self.models.ask(R_NAMES, prompt, NAMES_TOOL, deadline=HASTE_SECONDS)
        matched: Dict[str, Key] = {}
        for name in names:
            given = [self.key_in(i.get("key"), keys) for i in (answer or {}).get("candidates") or []
                     if isinstance(i, dict) and i.get("key") and low(i.get("name")) == low(name)]
            given = [g for g in given if g is not None]
            if not given:
                continue
            best = max(dict.fromkeys(given), key=lambda g: (given.count(g), -given.index(g)))
            if self.spells_name(name, best):
                matched[name] = best
        partial = {n: [o for o in keys[:TABLE_LIMIT * 2] if o != k and self.spells_whole(n, o)] for n, k in matched.items() if not self.spells_whole(n, k)}
        partial = {n: o for n, o in partial.items() if o}
        if partial and answer and self.watch.elapsed() < HASTE_SECONDS:
            note = " ".join("For %s you gave %s, whose page spells only part of it, while %s spells all of it." % (
                encode(n), key_text(matched[n]), " and ".join(key_text(o) for o in others[:2])) for n, others in partial.items())
            prompt.append({"role": "user", "content": "Your answer was: %s\n\n%s The candidate is the listing whose page spells the whole name. Answer again with the %s tool." % (
                encode(answer)[:3000], note, R_NAMES)})
            again = self.models.ask(R_NAMES, prompt, NAMES_TOOL, deadline=HASTE_SECONDS)
            for item in (again or {}).get("candidates") or []:
                name = next((n for n in partial if isinstance(item, dict) and low(item.get("name")) == low(n)), None)
                k = self.key_in(item.get("key"), keys) if name else None
                if k is not None and self.spells_name(name, k):
                    matched[name] = k
        return matched

    def resolve_named(self) -> None:
        names = self.named_names()
        keys = self.candidates()
        if not names or not keys:
            return
        matched = self.match_names(names, keys)
        missing = [n for n in names if n not in matched]
        if missing and self.watch.elapsed() < HASTE_SECONDS - 30 and self.link.turns_left() > 8 and T_SEARCH in self.tools:
            done = {low(q) for q, _ in self.search_log}
            queries: List[str] = []
            for n in missing[:3]:
                parts = low(n).split()
                code = next((p for p in reversed(parts) if re.search(r"\d", p)), parts[-1])
                queries += [q for q in (code, " ".join(parts[-2:])) if len(q) >= 3 and low(q) not in done and q not in queries]
            fresh = self.gather([self.shaped(T_SEARCH, {"query": q}) for q in queries[:4]])
            if fresh:
                self.open_pages(fresh[:10])
                matched.update(self.match_names(missing, [k for k in self.candidates() if k not in keys] + keys))
        found = list(dict.fromkeys(matched.values()))
        if len(found) >= 2:
            self.request_keys |= {key_text(k) for k in found} | {low(key_text(k)) for k in found}

    # ------------------------------------------------------------------------------ choosing
    def kept_choice(self) -> Optional[Key]:
        """After something changed: the listing chosen before, when it still fits and can still be bought - else the
        variant of that same listing that does. A choice made on the whole evidence is not thrown away for one event."""
        first = self.intended
        if first is None or not self.cart or self.named_keys() or self.named_names() or self.phrase_words():
            return None
        musts = self.musts()
        def stands(k: Key) -> bool:
            return (k not in self.lost and self.live.get(k, (None, None))[0] is True and self.buyable(k)
                    and all(self.grade_of(k, m) >= 1 for m in musts))
        if stands(first):
            return first
        was = as_number(self.live.get(first, (None, None))[1]) or 0.0
        # another variant of that listing only where they changed a requirement: the same product in the new value
        kin = [k for k in self.on_hand() if k != first and listing_of(k[1]) == listing_of(first[1]) and stands(k)] if self.changed else []
        ranked = any(isinstance(p, dict) and p.get("direction") in ("higher", "lower") for p in self.rec.get("priorities") or [])
        if not kin or (CODE_RANKS and ranked and len({listing_of(k[1]) for k in self.fitting()}) > 1):
            return None                              # several listings fit the new value: their rule decides among them
        total = lambda k: sum(self.grade_of(k, m) for m in musts)
        return max(kin, key=lambda k: (total(k), -abs((as_number(self.live.get(k, (None, None))[1]) or 0.0) - was)))

    def choose(self) -> Optional[Key]:
        kept = self.kept_choice()
        if kept is not None:
            self.intended = kept
            return kept
        return self.choose_afresh()

    def choose_afresh(self) -> Optional[Key]:
        if self.cart and not self.late():
            self.open_rest()                         # rows found since the first choice are read before the next one
        self.find_same()
        if self.watch.elapsed() < HASTE_SECONDS:
            self.copy_pages([p for p in self.page_order if any(k[0] == p for k in self.candidates())])
        if self.named_names() and not self.named_keys():
            self.resolve_named()
        if self.musts() and not self.named_keys() and not self.named_names() and not self.phrase_words() and not self.wants_reason():
            # read on until two listings state every requirement firmly (the store may sell out the one carted), or one after a loss
            while self.widened < (8 if self.fitting() == [] else 3) and not self.late() and self.link.turns_left() > (7 if self.cart else 11) and self.firm_fits() < (1 if self.cart else 2):
                before = self.widened
                self.wide_search()
                if self.widened == before:
                    break                            # the search declined to go on (time or turns)
        keys = self.candidates()
        ranked = any(isinstance(p, dict) and p.get("direction") in ("higher", "lower", "cheaper") for p in self.rec.get("priorities") or [])
        plain = (self.musts() and not self.named_keys() and not self.named_names() and not self.phrase_words() and not self.wants_reason()
                 and (CODE_RANKS or not ranked))
        if plain and ranked and CODE_RANKS and self.open_promising():
            self.find_same()
        fits = self.fitting() if plain else []
        if fits and CODE_RANKS and self.makers() and any(self.of_maker(k) for k in fits):
            fits = [k for k in fits if self.of_maker(k)]     # the maker they would like, when a listing of theirs fits
        if fits:
            self.none_fit_said = False
            # code has read every page for every requirement: the firmest fit needs no second opinion
            key = self.settle(fits[0], None, lead=True)
            if ranked:
                key = self.objective_polish(key, wide=True)   # their rule ranks the listings that fit as firmly, in code
            if not self.cart and len(fits) < 2:
                self.read_siblings(key)              # have a second listing that fits at hand before the first is carted
            if not self.cart and key is not None:
                spare = self.held_back(key) if STAND_IN else None
                if spare is not None:
                    self.intended = key
                    return spare                     # the only full fit is kept for the order itself
            self.intended = key
            return key
        if keys and self.wishes():
            # what they would like decides before any ranking: listings that fit and also have it go forward alone
            fits_now = set(self.fitting())
            best = max([self.wish_score(k) for k in keys if k in fits_now] or [0])
            if best > 0:
                keys = [k for k in keys if k not in fits_now or self.wish_score(k) == best]
        key, answer = self.decide(keys) if keys else (None, None)
        self.remember_answer(key, answer)
        assessed = {f: e for e in (answer or {}).get("candidates") or [] if isinstance(e, dict) for f in [self.key_in(e.get("key"), keys)] if f}
        weak = bool(self.lost) and key is not None and bool(self.figure_musts()) and not all(self.proven(key, m) for m in self.figure_musts()) and not any(
            self.plain_everywhere(o) and (o not in assessed or self.sound(assessed[o])) for o in keys if o != key)
        second_round = (keys == [] or (answer is not None and answer.get("none_fit")) or weak) and not self.named_keys()
        if second_round and self.watch.elapsed() < HASTE_SECONDS and self.link.turns_left() > 8:
            if self.phrase_words():
                opened = self.open_pages(self.scout(note=self.phrase_note())) if self.lost else []
            else:
                done = {low(q) for q, _ in self.search_log}
                offered = [str(q) for q in list((answer or {}).get("searches") or []) + self.alt_searches if str(q).strip() and low(q) not in done]
                queries = list(dict.fromkeys(offered + [q for q in self.seller_word_queries() if low(q) not in done]))[:4] or [str(self.rec.get("product") or "")]
                fresh = self.gather([self.shaped(T_SEARCH, {"query": q}) for q in queries])
                lead = self.figure_carriers()[:3] if self.lost or self.budget_fell else None
                opened = self.open_pages(self.scout(only=fresh + [p for p in self.figure_carriers() if p not in fresh], lead=lead,
                                                    limit=REPLACEMENT_READS + len(lead or [])))
            self.copy_pages(opened)
            again = self.candidates()
            if key is not None and key in again:
                again = [key] + [o for o in again if o != key]
            if again:
                key2, answer2 = self.decide(again)
                if key2 is not None:
                    key, answer = key2, answer2
                    self.remember_answer(key, answer)
        self.none_fit_said = bool(answer is not None and answer.get("none_fit"))   # the decide role's own verdict on the candidates
        if key is None:
            key = self.fallback_choice(self.candidates())
        key = self.objective_polish(self.settle(key, answer))
        if key is not None and not self.cart and self.musts() and not self.named_keys() and not self.named_names() and not self.phrase_words() and len(self.fitting()) < 2:
            # the store may sell out what is carted: have a second listing that fits at hand before the first is carted
            self.read_siblings(key)
        self.intended = key
        return key

    def open_promising(self) -> bool:
        """Their rule ranks by an amount (pieces, length, volume): rows not yet read whose titles state a larger amount
        than any listing that fits so far are read before the choice is made."""
        steps = [p for p in self.rec.get("priorities") or [] if isinstance(p, dict) and p.get("direction") in ("higher", "lower")]
        unit = low(steps[0].get("unit")).strip() if steps else ""
        if not unit or self.link.turns_left() <= 9 or self.late():
            return False
        sign = 1 if steps[0].get("direction") == "higher" else -1
        def stated(text: Any) -> Optional[float]:
            got = amounts(normal(text), unit)
            return sign * max(got) if got else None
        best = None
        for k in self.fitting():
            page = self.pages.get(k[0]) or {}
            for text in (variant_of(page, k[1]).get("options") or "", page.get("title") or ""):
                got = stated(text)
                if got is not None:
                    best = got if best is None else max(best, got)
                    break
        budget = self.budget()
        rows = [(stated(self.rows[pid].get("title")), pid) for pid in self.row_order if pid not in self.pages
                and self.rows[pid].get("in_stock") is not False and not over_budget(self.rows[pid].get("price"), budget)]
        rows = sorted([(v, pid) for v, pid in rows if v is not None and (best is None or v > best)], key=lambda item: -item[0])
        return bool(rows) and bool(self.open_pages([pid for _, pid in rows[:10]]))

    def objective_polish(self, key: Optional[Key], wide: bool = False) -> Optional[Key]:
        """Their ranking rule picks among the variants that fit as firmly as the choice: the longer variant over the shorter one."""
        steps = [p for p in self.rec.get("priorities") or [] if isinstance(p, dict) and p.get("direction") in ("higher", "lower")]
        if key is None or not steps or self.named_keys() or not self.musts():
            return key
        unit = low(steps[0].get("unit")).strip()
        if not unit:
            return key
        sign = 1 if steps[0].get("direction") == "higher" else -1
        musts = self.musts()
        floor = lambda k: min(self.grade_of(k, m) for m in musts)
        def measure(k: Key) -> Optional[float]:
            # the amount in the ranked unit as the first place stating one writes it: options, then facts, then title
            page = self.pages.get(k[0]) or {}
            facts = " ; ".join(str(val) for val in (page.get("facts") or {}).values())
            options = str(variant_of(page, k[1]).get("options") or "")
            for text in (options, facts, str(page.get("title") or "")):
                got = amounts(normal(text), unit)
                if got:
                    return max(got)
                if text is options and figures_in(options) and any(w for _, w in figures_in(options)) and len(page.get("variants") or []) <= 1 and listing_of(k[1]) in multi:
                    return None                      # this variant's own option gives its amount in another unit: the title's amount is not its own
            return None
        counts: Dict[str, int] = {}
        for pid in self.page_order:
            for v in self.pages[pid].get("variants") or []:
                if isinstance(v, dict):
                    counts[listing_of(str(v.get("sku")))] = counts.get(listing_of(str(v.get("sku"))), 0) + 1
        multi = {name for name, n in counts.items() if n > 1}
        mine = measure(key)
        rivals = [k for k in self.fitting() if k != key and floor(k) >= floor(key) and measure(k) is not None]
        if mine is None:
            # the choice states no amount in the ranked unit: a variant of the same listing that does is the one to rank
            same = [k for k in rivals if listing_of(k[1]) == listing_of(key[1])]
            if wide and rivals and not same and key in self.fitting():
                return max(rivals, key=lambda k: sign * measure(k))   # code is choosing: a listing that states the amount ranks above one that does not
            return max(same, key=lambda k: sign * measure(k)) if same and key in self.fitting() else key
        better = [k for k in rivals if sign * measure(k) > sign * mine]
        return max(better, key=lambda k: (sign * measure(k), listing_of(k[1]) == listing_of(key[1]))) if better else key

    def remember_answer(self, key: Optional[Key], answer: Optional[Dict[str, Any]]) -> None:
        self.last_answer = answer or self.last_answer
        if answer and answer.get("reply"):
            self.reply = str(answer["reply"])[:300]
        if key is not None and answer is not None:
            self.claims_by_key[key] = list(answer.get("claims") or [])


# =============================================================================================== settling
METRIC_STEPS = {("ml", "l"): 0.001, ("l", "ml"): 1000.0, ("g", "kg"): 0.001, ("kg", "g"): 1000.0, ("mm", "cm"): 0.1, ("cm", "mm"): 10.0,
                ("cm", "m"): 0.01, ("m", "cm"): 100.0}


def mark_of(written: str) -> str:
    return "".join(ch for ch in written if ch.isalpha())


def amounts(text: Any, unit: str, strict: bool = False) -> set:
    """Every amount the text writes in the shopper's unit. A length of time written in years or months is brought
    to theirs. strict: the written unit must begin like theirs (or theirs like it), so a chance word is no unit."""
    unit = "".join(ch for ch in low(unit) if ch.isalpha())
    found = set()
    for value, written in figures_in(text):
        mark = "".join(ch for ch in written if ch.isalpha())
        if not written or not unit:
            continue
        if any(ch in "\u00b2\u00b3" for ch in written):
            continue                                 # a square or cubic unit states another quantity
        scale = METRIC_STEPS.get((mark_of(written), unit))
        if scale is not None:
            found.add(round(value * scale, 6))
            continue
        if not mark:
            if unit.startswith("in") and written in ('"', "''"):
                found.add(value)
            continue
        a, b = (mark[:-1] if len(mark) > 2 and mark.endswith("s") else mark), (unit[:-1] if len(unit) > 2 and unit.endswith("s") else unit)
        if mark[0] == "y" and unit.startswith("mo") and a in ("y", "yr", "year"):
            found.add(value * 12)
        elif mark.startswith("mo") and unit[0] == "y" and b in ("y", "yr", "year"):
            found.add(value / 12)
        elif (a.startswith(b) or b.startswith(a)) if strict else same_unit(mark, unit):
            found.add(value)
    return found


class _Settle:
    """Code's last word on the decider's choice: the page as a whole has to state each figure, once."""

    def on_hand(self) -> List[Key]:
        keys = [(pid, str(v.get("sku"))) for pid in self.page_order for v in self.pages[pid].get("variants") or [] if isinstance(v, dict)]
        return [k for k in keys if k not in self.lost and self.buyable(k) and self.live.get(k, (None, None))[0] is True]

    def inferred_shelf(self) -> str:
        """When no shelf answered to the item's name: the shelf most opened pages sit on whose name is the item's."""
        if len(self.page_order) == self.shelf_pages_seen:
            return self.shelf_guess
        self.shelf_pages_seen = len(self.page_order)
        wanted = set(stems(self.rec.get("product")))
        counts: Dict[str, int] = {}
        for pid in self.page_order:
            path = (self.pages.get(pid) or {}).get("category_path") or []
            if path:
                counts[normal(path[-1])] = counts.get(normal(path[-1]), 0) + 1
        score = lambda leaf: len(set(stems(leaf)) & wanted) / max(1, len(set(stems(leaf))))
        best = sorted(((score(l), n, l) for l, n in counts.items() if n >= 2 and score(l) >= 0.5), reverse=True)
        self.shelf_guess = best[0][2] if best else ""
        return self.shelf_guess

    def shelved(self, key: Key) -> bool:
        shelf = normal(self.rec.get("category") or "") or self.inferred_shelf()
        path = [normal(x) for x in (self.pages.get(key[0]) or {}).get("category_path") or [] if x]
        return not shelf or not path or path[-1] == shelf or " > ".join(path).endswith("> " + shelf)

    def of_maker(self, key: Key) -> bool:
        page = self.pages.get(key[0]) or {}
        where = token_set(page.get("brand")) if page.get("brand") else token_set(page.get("title"))
        return any(token_set(m) and token_set(m) <= where for m in self.makers())

    def page_places(self, key: Key) -> Tuple[str, str, List[str]]:
        page = self.pages.get(key[0]) or {}
        facts = [normal(v) for lab, v in (page.get("facts") or {}).items() if letters(lab) != "model"]
        return normal(variant_of(page, key[1]).get("options") or ""), normal(page.get("title") or ""), facts

    def stated_grade(self, key: Key, must: Dict[str, Any]) -> int:
        """2: this variant's options or the title write the value; 1: only a fact does, or the title lists it among
        others; 0: no place writes it; -1: the page writes another amount for it."""
        value, unit, relation = float(as_number(must.get("value")) or 0), low(must.get("unit")), str(must.get("relation") or "exact")
        options, title, facts = self.page_places(key)
        if relation != "exact" or not unit:
            if gives_value(options, value, unit, relation) or gives_value(title, value, unit, relation):
                return 2
            return 1 if any(gives_value(f, value, unit, relation) for f in facts) else 0
        if value in amounts(options, unit):
            return 2
        if amounts(options, unit, strict=True):
            return -1
        in_title, in_facts = amounts(title, unit, strict=True), set().union(*[amounts(f, unit, strict=True) for f in facts]) if facts else set()
        if value in amounts(title, unit):
            if any(f != value and f not in in_title for f in in_facts) and value not in in_facts:
                return -1
            own = str((self.cell_for(key, must) or {}).get("facts") or "").split("=", 1)[-1]
            if any(f == value and w and not same_unit(w, unit) for f, w in figures_in(own)) and value not in amounts(own, unit):
                return -1                          # its own fact writes that number in another unit than the title
            return 2 if len(in_title | {value}) == 1 else 1
        if in_title:
            return -1
        verdict = self.labelled_figure(key, must)
        if verdict > 0:
            return 2                                 # the fact under the property's own label writes that amount alone
        if verdict < 0 and value not in in_facts:
            return -1                                # the property's own fact writes another amount (another amount than the one asked)
        return 1 if self.fact_alone(key, must) or self.fact_states(key, must) else 0

    def labelled_figure(self, key: Key, must: Dict[str, Any]) -> int:
        """1: a fact under a label naming the property writes the amount alone; -1: such a fact writes another amount."""
        value, unit = float(as_number(must.get("value")) or 0), low(must.get("unit"))
        words_ = [w for w in stems(must.get("property")) if len(w) >= 5]
        if not words_:
            return 0
        page = self.pages.get(key[0]) or {}
        other = False
        for lab, val in (page.get("facts") or {}).items():
            toks = re.findall(r"[a-z0-9]+", low(lab))
            if any(t == w or t.startswith(w) or t.endswith(w) for w in words_ for t in toks):
                if re.fullmatch(r"\s*\d+(?:\.\d+)?\s*", str(val)) and as_number(val) == value:
                    return 1                         # the property's own fact is that very number, written without a unit
                got = amounts(normal(val), unit, strict=True)
                if value in amounts(normal(val), unit) and not (got - {value}):
                    return 1
                if got and value not in got:
                    other = True
        return -1 if other else 0

    def fact_alone(self, key: Key, must: Dict[str, Any]) -> bool:
        """A fact whose whole value is the shopper's amount with its unit - not an amount among other things it describes."""
        value, unit = float(as_number(must.get("value")) or 0), low(must.get("unit"))
        return any(value in amounts(f, unit) and not (amounts(f, unit, strict=True) - {value})
                   and all(same_unit(w, unit) for w in re.findall(r"[^\W\d_]+", f)) for f in self.page_places(key)[2])

    def fact_states(self, key: Key, must: Dict[str, Any]) -> bool:
        """A fact, not the model line, writes the value and no other amount beside it."""
        value, unit, relation = float(as_number(must.get("value")) or 0), low(must.get("unit")), str(must.get("relation") or "exact")
        facts = self.page_places(key)[2]
        if relation != "exact" or not unit:
            return any(gives_value(f, value, unit, relation) for f in facts)
        return any(value in amounts(f, unit) and not (amounts(f, unit, strict=True) - {value}) for f in facts)

    def fact_vocab(self, marker: str) -> set:
        """The words this store's own pages use as values of one kind of fact (colours from colour facts, materials from
        material facts), read from every page opened in this episode - no word list of our own."""
        cache = self.vocab_cache
        if cache.get(marker, (-1, set()))[0] == len(self.pages):
            return cache[marker][1]
        words: set = set()
        for page in self.pages.values():
            for lab, val in ((page or {}).get("facts") or {}).items():
                if marker in low(lab):
                    for part in re.split(r"[,;/|&]", str(val)):
                        toks = re.findall(r"[a-z]+", low(part))
                        if len(toks) == 1 and len(toks[0]) >= 3:
                            words.add(toks[0])
        cache[marker] = (len(self.pages), words)
        return words

    def colour_vocab(self) -> set:
        return self.fact_vocab("colo") | {low(w) for m in self.musts() if "colo" in low(m.get("property")) for w in re.findall(r"[a-z]+", low(self.must_words(m)))}

    def material_vocab(self) -> set:
        return self.fact_vocab("material") | self.fact_vocab("fabric")

    def worded_grade(self, key: Key, must: Dict[str, Any]) -> float:
        first = self.worded_grade_as(key, must)
        if first >= 1:
            return first
        # "UK plug" under the property plug: where the page writes the property as a label, the value stands alone (uk)
        own, said = set(stems(must.get("property"))), self.must_words(must).split()
        rest = [w for w in said if not (set(stems(w)) & own)]
        if own and rest and len(rest) < len(said):
            second = self.worded_grade_as(key, dict(must, words=" ".join(rest)))
            if second >= 1:
                return second
        return first

    def worded_grade_as(self, key: Key, must: Dict[str, Any]) -> float:
        """A requirement with no figure - a colour, a material, a named property. 3: stated where that property is
        written, alone; 2: stated there among other values, or by the title when no fact speaks; 1: a fact under another
        label is that very value; 0: nowhere it counts; -1: the property's own place states another value."""
        wanted = stems(self.must_words(must))
        if len(wanted) > 1 and wanted[-1] in ("shaped", "shape", "coloured", "colored", "style", "styled", "design", "type"):
            wanted = wanted[:-1]                     # square-shaped: the value is square
        if not wanted:
            return 0
        page = self.pages.get(key[0]) or {}
        options, title = str(variant_of(page, key[1]).get("options") or ""), str(page.get("title") or "")
        facts = {str(lab): str(val) for lab, val in (page.get("facts") or {}).items()}
        parts = lambda val: [p for p in re.split(r"[,;/|]", val) if p.strip()]
        named = lambda val: any(stems(p) == wanted or says_words(p, wanted) for p in parts(val))
        alone = lambda val: any(says_words(p, wanted) and len(stems(p)) == len(wanted) for p in parts(val))
        prop = low(must.get("property"))
        if "brand" in prop or "maker" in prop:
            # a maker they require: the brand field says whose listing it is; the title only when the field is empty
            field = normal(page.get("brand") or "")
            if field:
                return 3 if field == normal(" ".join(wanted)) or stems(field) == wanted or field.replace(" ", "") == "".join(wanted) else -1
            return 2 if says_words(title, wanted) else 0
        about = set(stems(prop)) - {"key", "type", "kind", "the", "its", "it", "of", "intended", "main"}
        if "colo" in prop:
            # the colour stands in this variant's options as a word of its own (not joined to another by a hyphen),
            # and no second colour stands beside it
            marks = [t.strip(".:#*") for t in re.split(r"[\s/(),;|\[\]【】]+", low(options)) if t.strip(".:#*")]
            asked = [[w] for w in re.findall(r"[^\W_]+", low(self.must_words(must)))]
            palette = self.colour_vocab()
            spots = [i for i in range(len(marks) - len(asked) + 1) if all(marks[i + j] in names for j, names in enumerate(asked))]
            if spots:
                others = set(marks) & palette - {w for names in asked for w in names}
                return 0.5 if others else 3
            if says_words(options, wanted):
                return 0.5
            if set(marks) & palette - {w for names in asked for w in names}:
                return -1                            # this variant's options name another colour: it arrives in that colour
            # other variants of the listing carry the asked colour as their own option, this one another word in that
            # place: this variant arrives in the other colour, whatever the listing's colour fact says
            lead = lambda text: re.split(r"[\s/(),;|\[\]【】]+", low(text).strip())[0] if str(text or "").strip() else ""
            siblings = {lead(v.get("options")) for v in page.get("variants") or [] if isinstance(v, dict)}
            for pid in self.page_order:
                if pid != key[0] and listing_of(str(((self.pages[pid].get("variants") or [{}])[0] or {}).get("sku"))) == listing_of(key[1]):
                    siblings |= {lead(v.get("options")) for v in self.pages[pid].get("variants") or [] if isinstance(v, dict)}
            wanted_colour = "".join(w for names in asked for w in names)
            if wanted_colour in siblings and lead(options) and lead(options) != wanted_colour:
                return -1
            shades = [val for lab, val in facts.items() if "colo" in low(lab)]
            if any(named(val) for val in shades):
                # a colour fact naming that colour alone states it for every variant whose options name no colour
                # (a size, a pack); options naming another colour say which one arrives, and a list of colours none
                single = any(named(val) and len(parts(val)) == 1 for val in shades)
                other_shade = bool(set(marks) & palette)
                return 3 if single and not other_shade else 0.5
            return 0
        if "material" in prop or "made" in prop:
            empty = ("other", "others", "not specified", "n/a", "na", "none", "")
            firm = [val for lab, val in facts.items() if "material" in low(lab) and low(val) not in empty]
            soft = [val for lab, val in facts.items() if ("fabric" in low(lab) or "metal" in low(lab)) and "material" not in low(lab) and low(val) not in empty]
            known_materials = set(stems(" ".join(self.material_vocab()))) - set(wanted)
            if says_words(options, wanted) and not any(w in set(stems(options)) for w in known_materials):
                return 3                             # this variant's options name the material
            plain_extra = lambda val: all(w.isdigit() for w in set(stems(val)) - set(wanted))   # '100% cotton' is cotton
            if firm and any(named(val) for val in firm):
                return 3 if any((alone(val) or plain_extra(val)) and len(parts(val)) == 1 for val in firm) else 2
            worded = 0.0
            if says_words(title, wanted) or says_words(options, wanted):
                # a title naming a second material right beside it leaves open which one the item is made of
                known = known_materials
                words_ = stems(title)
                at = [i for i in range(len(words_) - len(wanted) + 1) if says_words(" ".join(words_[i:i + len(wanted)]), wanted)]
                beside = any(w in known for i in at for w in words_[max(0, i - 1):i] + words_[i + len(wanted):i + len(wanted) + 1])
                worded = 2 if says_words(options, wanted) or not (set(words_) & known) else 0.5 if beside else 1.5
            if any(named(val) for val in soft):
                return 3 if worded >= 2 else 1.8     # a fabric or metal fact names it; firmest when the title says so too
            if firm:
                return worded if worded > 0 else -1  # its material fact names another material: only a title naming it still states it
            return min(worded, 1.5) if soft else worded
        if about:
            labels = {lab: set(stems(lab.replace("_", " "))) for lab in facts}
            spelled = "_".join(w for w in re.findall(r"[^\W_]+", prop) if w not in ("key", "the", "its", "it", "of", "intended", "main"))
            own = [lab for lab in labels if low(lab) == spelled or low(lab).endswith("_" + spelled)]
            if own:
                # the fact labelled with the property's very name states it when it names the value alone; a list seldom does
                single = any(named(facts[lab]) and len(parts(facts[lab])) == 1 for lab in own)
                return (3 if single else 1) if any(named(facts[lab]) for lab in own) else -1
            raw = [w for w in re.findall(r"[a-z0-9]+", prop) if w not in ("key", "type", "kind", "the", "its", "it", "of", "intended", "main")]
            holds = lambda lab: bool(raw) and all(w in low(lab) for w in raw)
            loose = [lab for lab in facts if holds(lab)]
            exact_value = lambda val: len(parts(val)) == 1 and stems(parts(val)[0]) == wanted
            if loose and any(exact_value(facts[lab]) for lab in loose):
                return 3                             # a label holding every word of the property's name states it alone
            near = [lab for lab, words_ in labels.items() if words_ == about or about <= words_ or (words_ and words_ <= about)]
            if near:
                return 1 if any(named(facts[lab]) for lab in near) else 0
        if any(stems(p) == wanted and len(parts(val)) == 1 for val in facts.values() for p in parts(val)):
            return 1.5                               # some fact is that very value, alone
        if any(stems(p) == wanted for val in facts.values() for p in parts(val)):
            return 1
        if not about and says_words(options, wanted):
            return 1
        return 0.5 if says_words(title, wanted) or says_words(options, wanted) else 0

    def grade_of(self, key: Key, must: Dict[str, Any]) -> float:
        # a page's wording does not change during the session: each (variant, requirement) is read once
        memo = (key, str(must.get("text")), str(must.get("value")), str(must.get("unit")), str(must.get("property")), str(must.get("words")),
                bool(self.cell_for(key, must)))
        known = self.grades.get(memo)
        if known is None:
            if as_number(must.get("value")) is not None and str(must.get("unit") or "").strip():
                known = self.stated_grade(key, must)
            else:
                known = self.worded_grade(key, must)
            self.grades[memo] = known
        if known < 1:
            also = self.same_as.get(low(must.get("text")))
            if also and self.states_same(key, also):
                return 2                             # the page states the value in another form
        return known

    def states_same(self, key: Key, wordings: set) -> bool:
        page = self.pages.get(key[0]) or {}
        own = [normal(variant_of(page, key[1]).get("options") or "")] + [normal(v) for v in (page.get("facts") or {}).values()]
        parts = {p.strip() for text in own for p in re.split(r"[,;/|]", text) if p.strip()} | set(own)
        title = normal(page.get("title") or "")
        return bool(parts & wordings) or any(len(w) >= 3 and re.search(r"(?<![a-z0-9.])%s(?![a-z0-9])" % re.escape(w), title) for w in wordings)

    def find_same(self, force: bool = False) -> None:
        """For a requirement that no listing on hand states: ask once which page wordings state it in another form."""
        if not FIND_SAME or self.named_keys() or self.named_names() or self.phrase_words() or len(self.pages) < 4 or self.watch.elapsed() > HASTE_SECONDS:
            return
        hand = self.on_hand()
        for must in self.musts():
            name = low(must.get("text"))
            tried = self.same_tries.get(name, [])
            if "brand" in low(must.get("property")) or self.same_as.get(name) or len(tried) >= 3 or (
                    tried and len(self.pages) < tried[-1] + (1 if force else 15)):
                continue                             # asked already, and few pages have been read since
            if len({listing_of(k[1]) for k in hand if self.grade_of(k, must) >= 1}) >= 3:
                continue                             # enough listings write the value as the shopper did
            self.same_as[name] = set()
            self.same_tries[name] = tried + [len(self.pages)]
            about = {w for w in stems(must.get("property")) if len(w) >= 3}
            figure = as_number(must.get("value")) is not None
            seen: Dict[str, int] = {}
            for k in hand:
                page = self.pages.get(k[0]) or {}
                texts = [str(variant_of(page, k[1]).get("options") or "")]
                if figure:
                    # amounts the title writes, each with its unit ("14 inches")
                    texts += [m.group(0) for m in re.finditer(r"\d+(?:\.\d+)?\s?[A-Za-z\"']{1,8}", str(page.get("title") or ""))]

                for lab, val in (page.get("facts") or {}).items():
                    related = bool(about & set(stems(lab))) or not about
                    if related or (figure and re.search(r"\d", str(val))):
                        texts.append(str(val))
                for text in texts:
                    for part in [text] + re.split(r"[,;/|]", text):
                        part = " ".join(part.split())
                        if 1 <= len(part) <= 40 and (not figure or re.search(r"\d", part)):
                            own = figures_in(part) if figure else []
                            letters = lambda u: "".join(ch for ch in low(u) if ch.isalpha()).rstrip("s")
                            if len(own) == 1 and (not own[0][1] or (letters(own[0][1]) == letters(must.get("unit")) != ""
                                                                     and own[0][0] != as_number(must.get("value")))):
                                continue             # a bare number proves nothing, and another amount in the shopper's own unit
                                                     # is another amount: neither is the value in another form
                            seen[part] = seen.get(part, 0) + 1
            wordings = [w for w, _ in sorted(seen.items(), key=lambda kv: (len(kv[0]) > 14 if figure else False, -kv[1]))][:160 if figure else 90]
            if not wordings:
                continue
            answer = self.models.ask(R_SAME, [{"role": "system", "content": SAME_RULES}, {"role": "user", "content": (
                "The requirement: %s%s\n\nWordings from the listings:\n%s" % (
                    ("%s = " % must.get("property")) if must.get("property") else "", self.must_words(must), "\n".join("- " + w for w in wordings)))}],
                SAME_TOOL, deadline=self.watch.elapsed() + 18)
            if TRACE_NOTES:
                self.link.dialogue.append({"role": "assistant", "content": "same %s" % encode({"must": name, "wordings": wordings[:200], "answer": answer})})
            given = {normal(w) for w in wordings}
            wanted = as_number(must.get("value"))
            picked = set()
            for item in (answer or {}).get("same") or []:
                if not isinstance(item, dict) or normal(item.get("wording")) not in given or normal(item.get("wording")) in ("yes", "no"):
                    continue                         # a yes or a no under some label states no value
                if figure and wanted:
                    # an amount counts only when the wording's own number, times the unit step the role gave, is the amount asked
                    step, own = as_number(item.get("one_unit_is")), figures_in(item.get("wording"))
                    if not step or len(own) != 1 or not own[0][1] or abs(own[0][0] * step - wanted) > 0.02 * abs(wanted):
                        continue                     # also: a bare number with no unit beside it proves nothing
                picked.add(normal(item.get("wording")))
            if picked and len(picked) <= 12:
                self.same_as[name] = picked
                self.grades.clear()

    def firm_fit(self) -> bool:
        """Some variant on hand states every requirement in the firmest way."""
        musts = self.musts()
        firm = lambda k, m: self.grade_of(k, m) >= (2 if as_number(m.get("value")) is not None and str(m.get("unit") or "").strip() else 3)
        return any(all(firm(k, m) for m in musts) for k in self.fitting()) if musts else True

    def firm_fits(self) -> int:
        """How many listings on hand state every requirement in the firmest way (variants of one listing count once)."""
        musts = self.musts()
        firm = lambda k, m: self.grade_of(k, m) >= (2 if as_number(m.get("value")) is not None and str(m.get("unit") or "").strip() else 3)
        return len({k[0] for k in self.fitting() if all(firm(k, m) for m in musts)}) if musts else 9

    def wishes(self) -> List[Dict[str, Any]]:
        out = []
        for w in self.rec.get("wishes") or []:
            if isinstance(w, dict) and str(w.get("words") or w.get("text") or "").strip():
                w = dict(w, relation="exact")
                out.append(w)
        return out[:3]

    def wish_score(self, key: Key) -> int:
        """How many of the things they would like this variant's page states firmly."""
        return sum(1 for w in self.wishes() if self.grade_of(key, w) >= 2)

    def fitting(self) -> List[Key]:
        """Variants on hand, on the named shelf, whose own page states every requirement; the firmest first."""
        musts = self.musts()
        pool = [k for k in self.on_hand() if self.shelved(k)]
        grade = lambda k: min(self.grade_of(k, m) for m in musts) if musts else 0
        total = lambda k: sum(self.grade_of(k, m) for m in musts)
        return sorted([k for k in pool if musts and grade(k) >= 1], key=lambda k: (-grade(k), -self.wish_score(k), -total(k)))

    def asked_first(self) -> List[Dict[str, Any]]:
        """The requirements the request itself names, apart from those the shopper added when asked."""
        later = " ".join(self.messages)
        return [m for m in self.musts() if appears(self.must_words(m), self.request) or not appears(self.must_words(m), later)]

    def held_back(self, best: Key) -> Optional[Key]:
        """When a single variant on hand meets everything, another listing that firmly meets what the request names.

        The store may sell out whatever is carted first; carting the only full fit first would leave nothing to order.
        """
        musts, first = self.musts(), self.asked_first()
        if not first or len(first) == len(musts):
            return None
        firm = lambda k, m: self.grade_of(k, m) >= (2 if as_number(m.get("value")) is not None and str(m.get("unit") or "").strip() else 3)
        full = lambda k: all(firm(k, m) for m in musts)
        fits = self.fitting()
        if any(k != best and (full(k) or not full(best)) for k in fits):
            return None                               # a second fit as firm as the best is on hand already
        # it has to state what the request names the very way the full fit does: the value under the same fact labels
        facts = lambda k: {str(lab): str(val) for lab, val in ((self.pages.get(k[0]) or {}).get("facts") or {}).items()}
        says = lambda val, m: says_words(val, stems(self.must_words(m)))
        alike = lambda k, m: all(says(facts(k).get(lab, ""), m) for lab, val in facts(best).items() if says(val, m))
        sibling = lambda k: listing_of(k[1]) == listing_of(best[1])
        spare = [k for k in self.on_hand() if k != best and self.shelved(k) and all(firm(k, m) and alike(k, m) for m in first)]
        spare = [k for k in spare if sibling(k)]     # only another variant of the same listing: the first carted item is graded too
        total = lambda k: sum(self.grade_of(k, m) for m in musts)
        # another variant of the same listing shares its page, and so every fact the request asks for
        return max(spare, key=lambda k: (sibling(k), total(k))) if spare else None

    def settle(self, key: Optional[Key], answer: Optional[Dict[str, Any]], lead: bool = False) -> Optional[Key]:
        chosen = self.settled(key, answer, lead)
        if not TRACE_NOTES:
            return chosen
        try:
            musts = self.musts()
            graded = {key_text(k): [self.grade_of(k, m) for m in musts] for k in self.on_hand()[:400]} if musts else {}
            note = {"decided": key_text(key) if key else None, "settled": key_text(chosen) if chosen else None, "graded": graded, "same_as": {k: sorted(v) for k, v in self.same_as.items()},
                    "priorities": self.rec.get("priorities"), "budget": self.budget(),
                    "musts": [[low(m.get("property")), self.must_words(m)] for m in musts], "shelf": self.rec.get("category"),
                    "on_hand": len(self.on_hand()), "fitting": len(self.fitting()), "lost": [key_text(k) for k in self.lost],
                    "grades": [self.grade_of(chosen, m) for m in musts] if chosen else []}
            self.link.dialogue.append({"role": "assistant", "content": "settle %s" % encode(note)})
        except Exception:
            pass
        return chosen

    def settled(self, key: Optional[Key], answer: Optional[Dict[str, Any]], lead: bool = False) -> Optional[Key]:
        if key is None or self.named_keys() or self.named_names():
            return key
        pool = [k for k in self.on_hand() if self.shelved(k)]
        if self.phrase_words():
            # a phrase request is met by a title writing the phrase word after word, on the shelf they named
            exact = [k for k in pool if spells_phrase((self.pages.get(k[0]) or {}).get("title"), self.rec.get("phrase"))]
            return key if key in exact or not exact else exact[0]
        musts = self.musts()
        if not musts:
            return self.settle_replacement(key, pool)
        figured = self.figure_musts()
        index = {k: i for i, k in enumerate(pool)}
        entries = {f: e for e in (answer or {}).get("candidates") or [] if isinstance(e, dict) for f in [self.key_in(e.get("key"), pool)] if f}
        reason = self.wants_reason()
        grade = lambda k: min(self.grade_of(k, m) for m in musts) + sum(self.grade_of(k, m) for m in musts) / 100.0
        fit = lambda k: grade(k) >= 1 and (not reason or (all(self.fact_states(k, m) for m in figured) and bool((self.pages.get(k[0]) or {}).get("brand"))))
        doubted = lambda k: k in entries and bool(self.identity_doubts(entries[k]))
        judged = lambda k: k in entries and self.sound(entries[k])
        theirs = lambda k: bool(self.makers()) and self.of_maker(k)
        # after a loss: another variant of the lost listing shares its facts, and a listing with the very same options
        # and facts is the same product sold again - each as good as the lost one was
        gone = [k for k in self.cart if k in self.lost]
        same_listing = lambda k: any(listing_of(k[1]) == listing_of(g[1]) for g in gone)
        twin = lambda k: any(normal(variant_of(self.pages.get(k[0]) or {}, k[1]).get("options") or "") == normal(variant_of(self.pages.get(g[0]) or {}, g[1]).get("options") or "")
                             and (self.pages.get(k[0]) or {}).get("facts") == (self.pages.get(g[0]) or {}).get("facts") for g in gone)
        fitting = sorted([k for k in pool if fit(k)], key=lambda k: (not theirs(k), -round(grade(k)), -self.wish_score(k), not twin(k), not same_listing(k), -grade(k), doubted(k), not judged(k), index[k]))
        if not fitting:
            # nothing on hand states every requirement: the nearest listing of the named shelf, never one of another shelf
            met = lambda k: (sum(1 for m in musts if self.grade_of(k, m) >= 1), twin(k), sum(self.grade_of(k, m) for m in musts), same_listing(k), -index[k])
            # a page that states another value for a requirement (a variant in another colour than the one asked) comes last
            clean = [k for k in pool if all(self.grade_of(k, m) >= 0 for m in musts)]
            near = sorted(clean or pool, key=met, reverse=True)
            return key if not near or (key in index and met(key)[:3] >= met(near[0])[:3]) else near[0]
        if lead and fitting:
            return fitting[0]                      # code chose: the firmest fit, a twin or sibling of a lost variant first
        if key in index and fit(key):
            if self.makers() and not theirs(key) and theirs(fitting[0]):
                return fitting[0]                  # the maker they prefer has a listing whose page states every figure
            if not reason:
                firmer = [k for k in fitting if grade(k) > grade(key) and theirs(k) == theirs(key)]
                if firmer:
                    return firmer[0]               # a page stating every value more firmly than the choice's page
            return key
        # the choice's own page does not state the figures: a listing whose page does comes first, one without a kind doubt before one with
        clean = [k for k in fitting if theirs(k) or not doubted(k)]
        return clean[0] if clean else fitting[0]

    def settle_replacement(self, key: Key, pool: List[Key]) -> Key:
        """After the carted variant is lost: the same model line in one plain colour, else another model in their colour."""
        gone = [k for k in self.cart if k in self.lost]
        if not gone or not self.models_named() or (self.changed and self.dropped):
            return key
        model_line = lambda k: normal(((self.pages.get(k[0]) or {}).get("facts") or {}).get("model") or "")
        wanted = model_line(gone[0])
        if not wanted:
            return key
        plain = self.colour_vocab()

        def colours(k: Key) -> set:
            page = self.pages.get(k[0]) or {}
            shade = next((str(v) for lab, v in (page.get("facts") or {}).items() if letters(lab) in ("colour", "color")), "")
            for text in (variant_of(page, k[1]).get("options") or "", shade, page.get("title") or ""):
                found = token_set(text) & plain
                if found:
                    return {"grey" if c == "gray" else c for c in found}
            return set()
        index = {k: i for i, k in enumerate(pool)}
        same = sorted([k for k in pool if model_line(k) == wanted and len(colours(k)) == 1],
                      key=lambda k: (listing_of(k[1]) != listing_of(gone[0][1]), index[k]))
        if key in same or same:
            return key if key in same else same[0]
        named = {"grey" if c == "gray" else c for name in self.colours_named() for c in token_set(name)}
        kept = [k for k in pool if model_line(k) and colours(k) and colours(k) <= named and len(colours(k)) == 1]
        return key if key in kept or not kept else kept[0]


# =============================================================================================== the shopper
class Shopper(_Settle, _Decide, _Evidence, _Scout, _Record, _State):

    def run(self) -> None:
        self.weigh()
        self.write_record()
        self.first_look()
        if self.rec.get("phrase") and not self.phrase_carried(self.rec):
            self.rec.pop("phrase")
        before = (encode(self.musts()), self.rec.get("category"))
        self.watching_budget(self.listen)
        self.follow_up(before[0])
        if (encode(self.musts()), self.rec.get("category")) != before and not self.cart:
            self.look_again()
        self.open_pages(self.scout(note=self.phrase_note()))
        self.watching_budget(self.listen)
        before_second = encode(self.musts())
        self.second_need()
        if encode(self.musts()) != before_second and not self.cart:
            self.look_again()
            self.open_pages(self.scout(note=self.phrase_note()))
        if self.named_names() and not self.named_keys():
            self.resolve_named()
        self.open_rest()
        self.find_same()
        pages = [p for p in self.page_order if any(k[0] == p for k in self.candidates())] if self.named_keys() else self.page_order
        self.copy_pages(pages)
        if self.budget_fell and not self.candidates():
            self.search_for_replacement()
        self.read_model_lines()
        self.pull_colour_family()
        before = (encode(self.musts()), self.budget())
        self.watching_budget(self.listen)
        if (encode(self.musts()), self.budget()) != before and not self.cart:
            # a line of theirs changed the conditions while we were reading: search and read under the new ones first
            self.look_again()
            self.copy_pages(self.open_pages(self.scout(note=self.phrase_note())))
        choice = self.choose()
        if choice is not None and self.read_upto < len(self.messages) and not self.cart and not self.late():
            # they wrote while the choice was being made: what is carted first has to fit the conditions as they now stand
            before = (encode(self.musts()), self.budget())
            self.watching_budget(self.listen)
            if (encode(self.musts()), self.budget()) != before:
                self.look_again()
                self.copy_pages(self.open_pages(self.scout(note=self.phrase_note())))
                choice = self.choose()
        self.changed, self.dropped = [], []
        rounds = 0
        while choice is not None and not self.link.done and not self.late():
            heard = len(self.messages)
            if self.wants_reason() and choice not in self.cart and T_COMPARE in self.tools and self.link.turns_left() > 8:
                self.send([{"name": T_COMPARE, "args": {"product_ids": [choice[0]]}}])   # shown in full before it is carted
            self.add(choice)
            self.watching_budget(self.listen)
            if self.rec.get("update_promised") and rounds == 0 and len(self.messages) == heard and T_CART_LOOK in self.tools and self.link.turns_left() > 5:
                # the promised update may come only after another store call
                self.send([{"name": T_CART_LOOK, "args": {}}])
                self.watching_budget(self.listen)
            if (self.buyable(choice) and choice in self.cart and not self.changed) or rounds >= 2:
                break
            if not self.buyable(choice):
                self.lost.add(choice)
            rounds += 1
            if self.changed:
                # a changed requirement: the carted listing's other variants may carry the new value
                for k in list(dict.fromkeys(self.cart))[-2:]:
                    self.read_siblings(k)
            self.search_for_replacement()
            self.watching_budget(self.listen)
            nxt = self.choose()
            if nxt is not None and nxt in self.cart and self.changed and self.musts() and any(self.grade_of(nxt, m) < 1 for m in self.musts()):
                # the carted item does not state a changed requirement: set it aside and look again
                self.lost.add(nxt)
                if not self.late() and self.link.turns_left() > 6:
                    self.wide_search()
                nxt = self.choose()
            self.changed, self.dropped = [], []
            if nxt is None or nxt == choice:
                break
            choice = nxt
        self.close()

    def add(self, key: Key) -> bool:
        if key in self.cart:
            return self.buyable(key)
        before = as_number(self.live.get(key, (None, None))[1])
        calls = [{"name": T_ADD, "args": {"product_id": key[0], "sku": key[1]}}]
        if T_STOCK in self.tools:
            calls.append({"name": T_STOCK, "args": {"product_id": key[0], "sku": key[1]}})
        self.send(calls)
        self.price_before_add = before
        if not self.buyable(key):
            self.lost.add(key)
            return False
        return True

    # ------------------------------------------------------------------------------ claims
    def claims_on_page(self, key: Key, claims: List[Any]) -> List[Dict[str, Any]]:
        """Keep only claims the page and the latest reading bear out, in the page's own label and wording."""
        page = self.pages.get(key[0]) or {}
        facts = page.get("facts") or {}
        in_stock, price = self.live.get(key, (None, None))
        kept = []
        for claim in claims:
            if not isinstance(claim, dict):
                continue
            field, value = low(claim.get("field") or ""), low(claim.get("value") or "")
            if field == "price":
                amount = as_number("".join(ch for ch in value if ch.isdigit() or ch == "."))
                if amount is not None and amount == as_number(price):
                    kept.append({"field": "price", "value": str(price)})
            elif field == "in_stock":
                if value == low(in_stock) and in_stock is True:
                    kept.append({"field": "in_stock", "value": "true"})
            elif field == "brand":
                if value and normal(value) == normal(page.get("brand") or ""):
                    kept.append({"field": "brand", "value": str(page.get("brand"))})
            else:
                fact = next((str(f) for lab, f in facts.items() if letters(lab) == letters(field) and appears(value, f)), None)
                if fact is not None:
                    kept.append({"field": str(next(lab for lab in facts if letters(lab) == letters(field))), "value": fact})
        return kept

    def claims_for(self, key: Key) -> List[Dict[str, Any]]:
        page = self.pages.get(key[0]) or {}
        labels = {letters(lab) for lab in (page.get("facts") or {})}
        in_stock, price = self.live.get(key, (None, None))
        tied = {}
        for must in self.musts():
            cell = self.cell_for(key, must)
            if cell and cell.get("facts"):
                tied[low(must.get("text"))] = letters(str(cell.get("facts")).split("=", 1)[0])
        figured = lambda c, m: as_number(m.get("value")) is not None and letters(c["field"]) in labels and gives_value(
            str(c["value"]).split("=", 1)[-1], float(as_number(m.get("value")) or 0), low(m.get("unit")), str(m.get("relation") or "exact"))
        needed = lambda c: low(c["field"]) in ("price", "in_stock", "brand") or letters(c["field"]) in tied.values() or any(figured(c, m) for m in self.musts())

        def trimmed(claims: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
            core = [c for c in claims if needed(c)]
            fields = {low(c["field"]) for c in core}
            coming = int(price is not None and "price" not in fields) + int(in_stock is True and "in_stock" not in fields)
            spare = [c for c in claims if c not in core and letters(c["field"]) in labels]
            return core + spare[:max(0, 4 - len(core) - coming)]

        def complete(claims: List[Dict[str, Any]]) -> bool:
            fields = {low(c["field"]) for c in claims}
            if len(claims) + int(price is not None and "price" not in fields) + int(in_stock is True and "in_stock" not in fields) < 4 or (page.get("brand") and "brand" not in fields):
                return False
            return {"price", "in_stock"} <= fields and all(
                any(tied.get(low(m.get("text"))) == letters(c["field"]) or figured(c, m) for c in claims)
                for m in self.musts() if low(m.get("text")) in tied or as_number(m.get("value")) is not None)
        kept = trimmed(self.claims_on_page(key, self.claims_by_key.get(key) or []))
        if complete(kept) or self.watch.elapsed() > EPISODE_SECONDS - 25:
            return kept
        prompt = [{"role": "system", "content": CITE_RULES},
                  {"role": "user", "content": "The request: %s\nThe firm requirements to cite: %s\n\nThe ordered variant: sku=%s, latest price %s, in_stock %s\n%s" % (
                      self.request, "; ".join(str(m.get("text")) for m in self.musts()) or "(none)", key[1], price, encode(in_stock), page_text(page, self.cur))}]
        answer = self.models.ask(R_CITE, prompt, CITE_TOOL, deadline=EPISODE_SECONDS - 8)
        written = self.claims_on_page(key, list((answer or {}).get("claims") or []))
        merged = written + [c for c in kept if low(c["field"]) not in {low(w["field"]) for w in written}]
        if not complete(merged) and self.watch.elapsed() < EPISODE_SECONDS - 25:
            more = self.claims_on_page(key, list((self.models.last_model(R_CITE, prompt, CITE_TOOL) or {}).get("claims") or []))
            merged = more + [c for c in merged if low(c["field"]) not in {low(m["field"]) for m in more}]
        return trimmed(merged) or merged[:4]

    def look_over(self, key: Key) -> None:
        """They asked for several fitting options to be looked over first: open the listings that meet every requirement
        as it now stands, the choice among them, two to a call so that each is shown in full."""
        if self.survey <= 0 or T_COMPARE not in self.tools or self.link.turns_left() < 4:
            return
        seen, ids = set(), []
        for k in [key] + [k for k in self.fitting() if k != key]:
            if listing_of(k[1]) not in seen:
                seen.add(listing_of(k[1]))
                ids.append(k[0])
        ids = ids[:max(self.survey, 3) + 1]
        if len(ids) >= 2:
            self.send([{"name": T_COMPARE, "args": {"product_ids": ids[i:i + 2]}} for i in range(0, len(ids), 2)])
            self.catch_up()

    def plain_claims(self, key: Key, short: bool = False) -> List[Dict[str, Any]]:
        """The justification they asked for: the price, that it is in stock, and the one place of the listing that
        states the requirement they named - a fact under its own label, else this variant's options, else the title."""
        in_stock, price = self.live.get(key, (None, None))
        if as_number(price) is None or in_stock is not True:
            return []
        claims: List[Dict[str, Any]] = [{"field": "price", "value": as_number(price)}, {"field": "in_stock", "value": True}]
        named = self.asked_first() or self.musts()
        if not named:
            return claims
        must = named[0]
        page = self.pages.get(key[0]) or {}
        if short:
            # nothing is bought: the one fact cited is where this listing falls short - what it states for the first
            # requirement it does not meet, under that property's own label, else in its options, else its title
            unmet = [m for m in self.musts() if self.grade_of(key, m) < 1]
            if not unmet:
                return claims
            about = {w for w in stems(unmet[0].get("property")) if len(w) >= 3}
            brief = lambda text: " ".join(str(text or "").split()[:6])
            for label, text in (page.get("facts") or {}).items():
                if about & set(stems(label)) and brief(text):
                    return claims + [{"field": str(label), "value": brief(text)}]
            for label, text in (("options", variant_of(page, key[1]).get("options")), ("title", page.get("title"))):
                if brief(text):
                    return claims + [{"field": label, "value": brief(text)}]
            return claims
        value, unit = as_number(must.get("value")), low(must.get("unit"))
        wanted = stems(self.must_words(must))
        about = {w for w in stems(must.get("property")) if len(w) >= 3}
        def states(text: Any) -> str:
            """The words of the text that state the value, as the text writes them; empty when it does not."""
            text = str(text or "")
            if value is not None and unit:
                for m in re.finditer(r"\d+(?:\.\d+)?\s?[A-Za-z\"']*", text):
                    if gives_value(m.group(0), float(value), unit, "exact"):
                        return m.group(0).strip()
                return ""
            return self.must_words(must) if wanted and says_words(text, wanted) else ""
        places = sorted((page.get("facts") or {}).items(), key=lambda item: not (about & set(stems(item[0]))))
        for label, text in places:
            said = states(text)
            if not said and value is not None and about & set(stems(label)) and re.fullmatch(r"\s*\d+(?:\.\d+)?\s*", str(text)) and as_number(text) == value:
                said = str(text).strip()             # the property's own fact is the bare number
            if said:
                return claims + [{"field": str(label), "value": said}]
        for label, text in (("options", variant_of(page, key[1]).get("options")), ("title", page.get("title"))):
            said = states(text)
            if said:
                return claims + [{"field": label, "value": said}]
        return claims

    def nothing_fits(self, target: Optional[Key]) -> Optional[Key]:
        """When no listing read meets every requirement as it now stands - after a full search and after asking which
        page wordings state a value in another form - the listing to name as the closest one; else None."""
        musts = self.musts()
        if (not ABSTAIN or not musts or self.named_keys() or self.named_names() or self.phrase_words() or "abstain" not in self.declared(T_ORDER)
                or len(self.pages) < ABSTAIN_PAGES or self.watch.elapsed() > CLOSING_SECONDS or self.fitting()):
            return None
        if target is not None and all(self.grade_of(target, m) >= 1 for m in musts):
            return None
        if TRACE_NOTES:
            self.link.dialogue.append({"role": "assistant", "content": "nofit %s" % encode({"none_fit_said": self.none_fit_said, "pages": len(self.pages),
                                       "unstated": [self.must_words(m) for m in musts if not any(self.grade_of(k, m) >= 1 for k in self.on_hand())]})})
        if not self.none_fit_said:
            return None                              # code alone finds no fit, but the decide role did not say so: no abstention on one opinion
        open_musts = [m for m in musts if "brand" not in low(m.get("property")) and not any(self.grade_of(k, m) >= 1 for k in self.on_hand())]
        if open_musts and FIND_SAME:
            self.find_same(force=True)               # a value no page writes literally: is it written in another form, on any page read by now?
            if self.fitting():
                return None
        read = [(pid, str(v.get("sku"))) for pid in self.page_order for v in self.pages[pid].get("variants") or [] if isinstance(v, dict)]
        if any(not any(self.grade_of(k, m) >= 1 for k in read) for m in musts):
            return None                              # a value no page read states at all, sold out and dearer ones included: the
                                                     # search may have missed it or the pages write it another way, so that is no
                                                     # proof that nothing fits
        hand = [k for k in self.on_hand() if self.shelved(k)] or self.on_hand()
        if not hand:
            return None
        met = lambda k: (sum(1 for m in musts if self.grade_of(k, m) >= 1), k == target, sum(self.grade_of(k, m) for m in musts))
        return max(hand, key=met)

    def order(self, key: Key, abstain: bool = False, again: bool = False) -> None:
        heard = len(self.messages)
        if not abstain:
            self.look_over(key)
        args: Dict[str, Any] = {"product_id": key[0], "sku": key[1]}
        if abstain:
            args["abstain"] = True
        if (self.wants_reason() or abstain) and not self.link.done and self.link.turns_left() >= 2:
            # the justification is checked against what was shown: the listing is opened on its own and its price and
            # stock read once more in the turn before the order
            look = [{"name": T_COMPARE, "args": {"product_ids": [key[0]]}}] if T_COMPARE in self.tools else []
            if T_STOCK in self.tools:
                look.append({"name": T_STOCK, "args": {"product_id": key[0], "sku": key[1]}})
            if look:
                self.send(look)
            if abstain and self.live.get(key, (None, None))[0] is False:
                return                               # the named listing sold out meanwhile: no order is better than a wrong one
            claims = self.plain_claims(key, short=abstain and not self.wants_reason())
            if claims:
                args["justification"] = {"claims": claims}
        if (self.owed or self.question_open) and T_MESSAGE in self.tools and self.link.turns_left() >= 2:
            # the reply goes out a turn before the order: the shopper reads a message only when its turn ends
            reply = [{"name": T_MESSAGE, "args": {"content": self.written_reply(key, abstain)}}]
            if T_STOCK in self.tools:
                reply.append({"name": T_STOCK, "args": {"product_id": key[0], "sku": key[1]}})
            self.send(reply)
            self.owed = []
        if len(self.messages) > heard and not again and not self.link.done and self.link.turns_left() >= 4 and self.watch.elapsed() < CLOSING_SECONDS:
            # they wrote during these last turns: that line is read, and followed, before anything is ordered
            before = (encode(self.musts()), self.budget())
            self.watching_budget(self.listen)
            moved = (encode(self.musts()), self.budget()) != before or not self.buyable(key)
            if moved:
                self.search_for_replacement()
                nxt = self.choose()
                if nxt is not None and nxt != key and self.add(nxt):
                    key, abstain = nxt, False
            self.order(key, abstain=abstain and not moved, again=True)
            return
        observations = self.send([{"name": T_ORDER, "args": args}])
        for _ in range(2):
            # a refused order (a line of theirs was still waiting): hear it, answer it, order again
            refused = bool(observations) and isinstance(observations[-1], dict) and bool(observations[-1].get("error"))
            if not refused or self.link.done or self.link.turns_left() < 1:
                break
            self.catch_up()
            if (self.owed or self.question_open) and T_MESSAGE in self.tools and self.link.turns_left() >= 2:
                self.send([{"name": T_MESSAGE, "args": {"content": self.written_reply(key, abstain)}}])
                self.owed = []
            observations = self.send([{"name": T_ORDER, "args": args}])

    def written_reply(self, key: Key, abstain: bool = False) -> str:
        """The pre-order message, from the episode's own state: each requirement change confirmed, the re-checks reported,
        then what is ordered with its price and stock. It asks nothing back and lists none of the other requirements."""
        confirmed = self.confirmed_text or (self.plain_confirmation(self.change_notes) if self.change_notes else "")
        said = " ".join(p for p in (confirmed, self.statement(key, with_budget=not confirmed or "limit" not in confirmed)) if p)
        if abstain:
            # nothing is bought: say so, and name the closest listing instead of an order
            said = said.split("I am ordering the")[0].strip()
            title = " ".join(str((self.pages.get(key[0]) or {}).get("title") or "listing").split()[:8])
            said = (said + " No listing meets every requirement as it stands, so I am not ordering one; the closest is the %s." % title).strip()
        return said

    def statement(self, key: Optional[Key] = None, with_budget: bool = True) -> str:
        """What happened since their last lines, as plain statements: the new limit, what the re-check of the carted item
        found, and what is ordered."""
        parts: List[str] = []
        budget = self.budget()
        if with_budget and self.budget_fell and budget is not None:
            parts.append("Understood, your limit is now %s %s." % (money_text(budget), self.cur))
        for gone in [k for k in self.cart if k in self.lost and k != key][-1:]:
            in_stock, price = self.live.get(gone, (None, None))
            if in_stock is False:
                parts.append("I re-checked: the one I had carted is sold out now.")
            elif over_budget(price, budget):
                parts.append("I re-checked: the one I had carted now costs %s %s, above your limit, so I am not ordering it." % (money_text(price), self.cur))
        if key is not None:
            page = self.pages.get(key[0]) or {}
            title = " ".join(str(page.get("title") or "listing").split()[:8])
            price = self.live.get(key, (None, None))[1]
            parts.append("I am ordering the %s at %s %s, in stock, which meets your requirements as they stand." % (
                title, money_text(as_number(price)) if as_number(price) is not None else "its listed price", self.cur))
        else:
            parts.append("I checked the latest price and stock again, and I am ordering the listing that meets every requirement you gave.")
        return " ".join(parts).replace("?", "")

    # ------------------------------------------------------------------------------ closing
    def rows_to_try(self, keys: List[Key]) -> List[Key]:
        if self.watch.elapsed() > EPISODE_SECONDS - 30 or self.models.spent > EPISODE_SPEND_CAP:
            return []
        rows = [self.rows[k[0]] for k in keys if k[0] in self.rows][:30]
        if not rows:
            return []
        prompt = [{"role": "system", "content": SCOUT_RULES},
                  {"role": "user", "content": "Order conditions: %s\n\nNothing opened so far can be bought. Pick the rows likeliest to be the item asked for, likeliest first; one of them will be bought.\n\nThe rows:\n%s" % (
                      encode(self.rec), rows_text(rows, self.budget(), {k.split("::")[0] for k in self.named_keys()}, self.phrase_words(), self.sources, self.cur))}]
        answer = self.models.ask(R_SCOUT, prompt, SCOUT_TOOL, deadline=EPISODE_SECONDS - 12)
        ids = [str(i.get("product_id")) for i in (answer or {}).get("open") or [] if isinstance(i, dict)]
        return [k for pid in ids for k in keys if k[0] == pid]

    def last_search(self) -> None:
        if self.link.done or self.link.dead or T_SEARCH not in self.tools or self.link.turns_left() < 4:
            return
        if any(self.buyable(k) for k in self.cart) or any(s is True and not over_budget(p, self.budget()) for s, p in self.live.values()):
            return
        words_ = self.request.split()
        calls = [self.shaped(T_SEARCH, {"query": " ".join(words_[:8])}), self.shaped(T_SEARCH, {"query": str(self.rec.get("product") or " ".join(words_[3:9]))})]
        if self.rec.get("category"):
            calls.append(self.shaped(T_FILTER, {"category": str(self.rec["category"])}))
        self.send(calls)

    def close(self) -> None:
        if self.link.done or self.link.dead:
            return
        if not self.rows and not self.pages and T_SEARCH in self.tools and self.link.turns_left() >= 3:
            self.send([self.shaped(T_SEARCH, {"query": str(self.rec.get("product") or self.request)[:120]})])
        self.catch_up()
        self.last_search()
        target = next((k for k in reversed(self.cart) if self.buyable(k)), None)
        tried: set = set()
        suggested: List[Key] = []
        while target is None and not self.link.done and self.link.turns_left() >= 2:
            keys = [k for k in self.candidates() if k not in tried and k not in self.cart]
            if not keys:
                keys = [k for k in self.live if k not in tried and k not in self.cart and self.live[k][0] is True and not over_budget(self.live[k][1], self.budget())
                        and (not self.named_keys() or key_text(k) in self.named_keys())]
            if not keys and self.named_keys() and not self.list_widened:
                self.list_widened = True
                continue
            keys.sort(key=lambda k: (not any(s.startswith("filter") for s in self.sources.get(k[0], [])), -len(self.sources.get(k[0], []))))
            if keys and not suggested:
                suggested = self.rows_to_try(keys)
            keys = [k for k in suggested if k in keys] + [k for k in keys if k not in suggested]
            fits = [k for k in self.fitting() if k not in tried and k not in self.cart] if self.musts() and not self.named_keys() else []
            pick = (self.settle(fits[0], None, lead=True) if fits else None) or next((k for k in self.backups if k in keys), None) or (self.fallback_choice(keys) if keys else None)
            if pick is None:
                break
            tried.add(pick)
            view = [{"name": T_VIEW, "args": {"product_id": pick[0]}}] if pick[0] not in self.pages and T_VIEW in self.tools else []
            self.send(view + [{"name": T_ADD, "args": {"product_id": pick[0], "sku": pick[1]}}]
                      + ([{"name": T_STOCK, "args": {"product_id": pick[0], "sku": pick[1]}}] if T_STOCK in self.tools else []))
            self.catch_up()
            if pick in self.cart and self.buyable(pick):
                target = pick
        if target is None and self.cart:
            target = self.cart[-1]
        musts = self.musts()
        if (target is not None and musts and not self.named_keys() and self.link.turns_left() >= 5 and self.watch.elapsed() < CLOSING_SECONDS
                and any(self.grade_of(target, m) < 1 for m in musts)):
            # the item about to be ordered does not state a requirement as it now stands (a change heard mid-choice):
            # its other variants and the listings that do fit come first
            held, self.changed = self.changed, self.changed or musts
            self.read_siblings(target)
            self.changed = held
            alt = [k for k in self.fitting() if k != target and k not in self.lost]
            if alt:
                pick = self.objective_polish(self.settle(alt[0], None, lead=True)) or alt[0]
                if pick != target and self.add(pick):
                    target = pick
        if not self.link.done and self.link.turns_left() > 0:
            closest = self.nothing_fits(target)
            musts = self.musts()
            if closest is None and musts and not self.named_keys() and self.link.turns_left() >= 3 and (
                    target is None or any(self.grade_of(target, m) < 1 for m in musts)):
                # the last look found a listing that does fit (a value written in another form): that one is ordered
                fits = [k for k in self.fitting() if k not in self.lost]
                pick = (self.objective_polish(fits[0], wide=True) or fits[0]) if fits else None
                if pick is not None and pick != target and self.add(pick):
                    target = pick
            if closest is not None:
                self.order(closest, abstain=True)    # nothing is bought: the closest listing is named
            elif target is not None:
                self.order(target)


def agent_main(problem_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    shopper = Shopper(problem_data)
    try:
        shopper.run()
    except Exception as exc:  # never leave the session without an order attempt
        shopper.link.dialogue.append({"role": "assistant", "content": "stopped: %s" % type(exc).__name__})
        try:
            if not shopper.link.done:
                shopper.close()
        except Exception:
            pass
    return shopper.link.dialogue
