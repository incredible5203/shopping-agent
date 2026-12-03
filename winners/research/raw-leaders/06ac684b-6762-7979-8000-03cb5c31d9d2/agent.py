
import json
import re
import threading
import time

from src.agent.proxy_client import ProxyClient


GLM = "z-ai/glm-5.2"
LUNA = "openai/gpt-6-luna"

MODEL_LIMIT = 262.0
WRAP_AT = 222.0
HURRY_AT = 168.0
SPARE_FIRST = True

PARALLEL_CALLS = 3
OPEN_PER_TURN = 80
COMPARE_SIZE = 5
TABLE_LIMIT = 16
VARIANTS_PER_PAGE = 8
PRICE_BANDS = (1.0, 0.85, 0.7, 0.55, 0.45, 0.35, 0.25, 0.18, 0.12, 0.08, 0.04)
RESTATING_LINES = ("budget_change", "market_notice", "acknowledge", "other")


STRING = {"type": "string"}
PAIR_ITEM = {"type": "object",
             "properties": {"property": {"type": "string"}, "value": {"type": "string"}},
             "required": ["property", "value"]}

SPELLINGS_NOTE = (
    "other spellings of this very same value (grey/gray, cherry blossom/sakura, leather/PU leather, FHD/full hd); "
    "for a colour, the names sellers use for that same colour (beige: cream, khaki; purple: violet, lilac; pink: rose), "
    "never another colour (navy is not blue); for an item type, the retail name sellers title it with (lip tint: lip stain); "
    "other names of a standard or shape (usb c: type c; irregular: free form); and for a figure the same amount in the other "
    "unit sellers use (0.5 g/500mg, 40 cm/400mm, 25.4 cm/10 inch), and for a standard its short name and the figure sellers "
    "write for it (4K/2160p); never a nearby or related value; empty when none")

REQUIREMENT_ITEM = {
    "type": "object",
    "properties": {
        "property": {"type": "string", "description": "what the requirement is about, in the shopper's word for it when "
                                                      "they give one (colour, material, length, brand, scent...)"},
        "value": {"type": "string", "description": "the value exactly as the shopper wrote it"},
        "kind": {"type": "string", "enum": ["figure", "word"], "description": "figure for a number with a unit, word otherwise"},
        "unit": {"type": "string", "description": "the unit as written for a figure; empty otherwise"},
        "words": {"type": "string", "description": "the value as a seller writes it in a title or option ('navy', '500ml', '12pcs')"},
        "also": {"type": "array", "items": STRING, "maxItems": 3, "description": SPELLINGS_NOTE},
    },
    "required": ["property", "value", "kind", "unit", "words", "also"],
}

LINE_KINDS = ["request", "answer", "budget_change", "requirement_change", "requirement_add", "requirement_drop",
              "market_notice", "acknowledge", "other"]

RECORD_FIELDS = {
    "product": STRING,
    "category": STRING,
    "budget": {"type": ["number", "null"]},
    "musts": {"type": "array", "items": REQUIREMENT_ITEM},
    "wishes": {"type": "array", "items": PAIR_ITEM, "maxItems": 2},
    "doubt": STRING,
    "wish_chosen": {"type": "string", "enum": ["", "first", "second"]},
    "prefer": {"type": "array", "items": STRING},
    "purpose": STRING,
    "purposes": {"type": "array", "items": STRING, "maxItems": 3},
    "objective": {"type": "object",
                  "properties": {"property": STRING, "direction": {"type": "string", "enum": ["most", "least"]}, "unit": STRING},
                  "required": ["property", "direction", "unit"]},
    "survey": {"type": "integer"},
    "justify": {"type": "array", "items": STRING},
    "shortlist": {"type": "array", "items": STRING},
    "latest_line": {"type": "string", "enum": LINE_KINDS},
    "asks_confirmation": {"type": "boolean"},
    "dropped": {"type": "array", "items": STRING},
    "line_changes": {"type": "array", "items": {
        "type": "object",
        "properties": {"what": {"type": "string", "enum": ["budget", "requirement_add", "requirement_replace", "requirement_drop", "answer"]},
                       "new_value": STRING},
        "required": ["what", "new_value"]}},
    "searches": {"type": "array", "items": STRING},
}

RECORD_TOOL = {"type": "function", "function": {
    "name": "record",
    "description": "The shopper's order record after their latest line.",
    "parameters": {"type": "object", "properties": RECORD_FIELDS,
                   "required": ["product", "category", "budget", "musts", "wishes", "doubt", "wish_chosen", "prefer", "purpose",
                                "purposes", "objective", "survey", "justify", "shortlist", "latest_line", "asks_confirmation",
                                "line_changes", "dropped", "searches"]}}}

ASSESSMENT = {
    "type": "object",
    "properties": {
        "key": {"type": "string", "description": "product_id::sku as in the table"},
        "lines": {"type": "array", "items": {
            "type": "object",
            "properties": {"must": STRING, "page_value": STRING, "quote": STRING,
                           "verdict": {"type": "string", "enum": ["met", "unmet", "unknown"]}},
            "required": ["must", "page_value", "quote", "verdict"]}},
        "objective_quote": STRING,
        "objective_value": {"type": "number"},
        "fits": {"type": "boolean"},
    },
    "required": ["key", "lines", "objective_quote", "objective_value", "fits"],
}

JUDGE_TOOL = {"type": "function", "function": {
    "name": "choose",
    "description": "The choice among the candidates.",
    "parameters": {"type": "object",
                   "properties": {"assessments": {"type": "array", "maxItems": 10, "items": ASSESSMENT},
                                  "ranking": {"type": "array", "items": STRING},
                                  "none_fit": {"type": "boolean"},
                                  "searches": {"type": "array", "items": STRING},
                                  "winner": STRING},
                   "required": ["assessments", "ranking", "none_fit", "searches", "winner"]}}}

DOUBT_TOOL = {"type": "function", "function": {
    "name": "doubt",
    "description": "The shopper's doubt that one listing has both of two things.",
    "parameters": {"type": "object",
                   "properties": {"sentence": STRING, "things": {"type": "array", "maxItems": 2, "items": PAIR_ITEM}},
                   "required": ["sentence", "things"]}}}


RECORD_SYSTEM = """You keep the order record for a shopping assistant that buys exactly one item for a shopper in an online store. You read the shopper's request and every line they sent since, and write the whole record as it stands after their latest line.
Write only what the shopper said. A later line overrides an earlier one: a new budget replaces the old; a requirement they change is replaced (the old value disappears); one they drop disappears; one they add is added. A line that only repeats an old requirement never undoes a change they made explicitly (red swapped for green, then a line naming red again): the changed value stays.
Fields:
- product: the item noun as they wrote it, without colour, figures or purpose. category: the store shelf for it. When the shopper names the exact catalog category, copy that name exactly; otherwise write their item phrase the way a store names a shelf (capitalised, plural: 'a garden hose' -> 'Garden Hoses').
- budget: the latest most they will pay, a bare number.
- musts: every firm requirement on the item itself, one per entry (in '<item> with <value> as its <property>' the value is the part after 'with'): what they say it must / has to / needs to be, what they call non-negotiable, a value a later line says it has to have (an answer to your question), and the wish they say matters more once they say so. Never the budget, the stock, the price or the category. Never the objective (the most / greatest / largest of something goes in objective). Never a wish they only hope for. Write each value bare, without an article or the kind of thing it names ('fits the Acme Z200 scooter' -> 'Acme Z200'). A property they give with its value as part of the item they want is a must however it is worded ('style is retro', 'comes in navy', 'holds 2 litres', 'the event is a picnic'); a purpose is only the reason they buy it. A piece count given with the item is a must even when worded as an order ('buy 3 pcs of a mug', 'a mug - 3 pcs, please'): you always buy exactly one listing.
- wishes: when the shopper names two things and doubts one listing can have both (or a second thing they call a nice extra), the two things, each as property and value - even when they word them as needs (two firm-sounding needs followed by doubt that one item has both). They are not musts while the shopper has not said which matters more. Empty when there are no such two things. Wishes are properties of the item (colour, brand, material, form...); two purposes or uses are never wishes - they go in purpose. 'be a <Name>' or 'a <Name>' with a capitalised name is the brand.
- doubt: the shopper's sentence that doubts one listing can have both of two things, copied exactly; empty when there is none.
- wish_chosen: 'first' or 'second' once a line of theirs says which of the two wishes matters more (that one is then also in musts); otherwise empty.
- prefer: a single maker or option they would favour 'if it fits' / 'first choice' - a soft preference, never a must.
- purpose: what the purchase is for or why, in their words (a gift, replacing a broken one, restocking, matching something, a planned setup, following a list or plan someone made, hiding stains...), however it is phrased ('it is for', 'meant for', 'tied to', 'it needs to serve as'); empty when not said. A purpose is not a requirement by itself.
- purposes: each separate purpose or use they give, one entry each, copied as they wrote it (two purpose sentences give two entries); empty when none. Only reasons for buying count; an occasion, season, event or style written as '<property> is <value>' describes the item and belongs in musts, never here.
- objective: the quantity they want the most (or least) of among qualifying items ('most pieces', 'largest volume', 'greatest length', 'longest warranty', 'highest power rating', 'most storage', 'most RAM', 'highest resolution') as property and direction, and unit: the unit sellers measure that quantity in for this item (ml for a volume, mm for a length or size, gb for storage, w for power, pcs for pieces, mah for a battery, months for a warranty; another unit when the item is measured otherwise); property and unit empty when they gave none.
- survey: how many listings they ask you to look at before choosing; 0 when they did not ask.
- justify: the details they ask the order to be justified or explained with when it is placed (e.g. warranty length, price, stock, brand); empty when they did not ask for a justification. The objective is not a justification.
- shortlist: product_id::sku keys they limit the choice to; empty when open.
- latest_line: what their most recent line does: 'request' (no line yet), 'answer' (answers your question), 'budget_change', 'requirement_change' (replaces a value), 'requirement_add', 'requirement_drop', 'market_notice' (asks if an item sold out or got pricier), 'acknowledge' (thanks or restates), or 'other'. A line may do several things: pick the most specific change. A line that puts one value in place of another ('X instead of Y', 'now X, not Y') is a requirement_change even when it also asks you to confirm, repeats the budget or says nothing else changes: record X and drop Y.
- asks_confirmation: true when their latest line asks you to confirm something.
- line_changes: what their most recent line itself changes, one entry each (a new budget, a requirement added, replaced or dropped, an answer to your question that adds a requirement or says which wish matters more), with its new value. Empty when that line changes nothing - a question or notice about an item's stock or price, a thanks, or a repeat of what they said before. Judge the most recent line alone, even when it also repeats old requirements.
- dropped: the musts of the earlier record that the latest line removed or replaced, each as written there.
- searches: eight short store searches written as sellers title the item (two to five words each): the item noun with the must values, then the other names sellers use for the item and for each must value (other shade names of a colour, trade names of a material, a count written as pcs, pieces or set)."""

JUDGE_SYSTEM = """You choose the one variant a shopping assistant buys for a shopper. You get the shopper's request, their lines since, the record of their requirements, what happened (a lost item, a changed requirement), and a table of candidate variants that are in stock and within the budget, each with its page's brand field, shelf path, title, facts and this variant's own options.
A variant fits only when its own page states every must with the shopper's value. Treat each candidate as not fitting until its page shows that.
Reading a page:
- This variant's options say which variant arrives; when they state the property, they decide it. A colour word written as its own word in this variant's options states that colour, even inside a variant name ('6 pcs red star' is red); a colour fused by hyphens into a code with a figure ('2m-red-usb') states no colour. When this variant's options name a colour, a shade or a colour combination ('royal blue', 'peach', 'two-tone'), that is this variant's colour, and a colour in the title describes the listing, not this variant. A title listing several values ('5/10/15m') advertises the listing's variants, not this one. In a dimension list such as '40*30*20cm' only the last figure, the one written against the unit, is a stated length (20 cm).
- A fact whose value is 'not specified', 'none', 'n/a' or empty states nothing; the options and the title decide then.
- A fact named for the property states it. A value only the title states, plainly and once, also states it (weaker than options or facts).
- A list of the values a listing comes in does not state this variant's value. A range the item covers ('fits 20-40 cm') holds the values inside it.
- A blend or two things joined ('wool silk', 'blue/orange') is neither part alone. A shade of the named colour is that colour (dark blue is blue). A figure inside a model code states nothing. A different value is a different value (1500 W is not 1250 W); the same amount in another unit is the same value. A material written in its common trade short form is that material ('PU' is PU leather); a more specific material that the page never calls by the shopper's word is not proof of it.
- A count is met by that many pieces of the item: layers, tiers, compartments, holes or sizes of one item are not pieces.
- The shelf the shopper named decides the kind of item: a listing whose shelf path has that label fits the kind; one off that shelf does not while any on-shelf candidate fits.
- The brand field names the maker; a required maker must be in it (or in the title when the field is empty).
For the objective (the quantity the shopper wants the most or least of), read each candidate's value from its page: this variant's options, else a fact, else the title; give the quote and the number in the one unit named in the request. The number is the objective's own quantity (a volume in ml or l, a length in cm or m); a count or size that a must requires is not the objective. 0 with an empty quote when the page states none. When variants differ only by a size number and the objective is a length or a size, that size number is the measure.
Answer with the choose tool: assessments for the likely winner and its closest rivals (at most 10), each with a line per must (page value, exact quote of at most ten words, verdict met/unmet/unknown), the objective quote and number, and fits; then ranking (fitting candidates, best objective first, then the closest non-fitting), none_fit, searches (only when none fit: three searches of three or four words for listings that could meet every must) and winner."""

DOUBT_SYSTEM = """A shopper wrote a request to a shopping assistant. Find the sentence where the shopper doubts that one listing can have both of two things they want - doubt that both fit the price, unsure the pair exists together - or where they add a second thing only as a bonus on top of a first (they want X, and Y too if at all possible). Those two things are often worded as firm needs.
A plain list of needs is not a doubt sentence ('I need a lamp, and its colour must be red' has none): the sentence must itself voice the doubt or the bonus, in words of hesitation, hope or 'if possible'. Nor is a conditional preference for one maker or option ('my pick would be Acme, as long as it fits everything else'): it names one thing, not two, so it has no things. Both things must be written in the sentence you return; when the doubt sentence points back to a thing named in the sentence just before it (whether both, or the two, can be had), return the two sentences together. When no sentence qualifies, return an empty sentence and no things.
Answer with the doubt tool: sentence (copied exactly; empty when there is no such sentence) and the two things, each as property and value copied exactly from the request (the value as written, e.g. 'gummy', 'BIOGESIC')."""


class ModelJob:

    def __init__(self, instructions, tool, models, max_tokens, patience, hedge_after, accept) -> None:
        self.instructions, self.tool, self.models = instructions, tool, models
        self.max_tokens, self.patience, self.hedge_after, self.accept = max_tokens, patience, hedge_after, accept

    @property
    def tool_name(self) -> str:
        return self.tool["function"]["name"]


def usable_record(answer):
    return answer if isinstance(answer.get("musts"), list) and "category" in answer else None


def usable_judgement(answer):
    return answer if isinstance(answer.get("assessments"), list) else None


def usable_doubt(answer):
    things = answer.get("things")
    if not isinstance(things, list):
        return None
    misread = len(things) > 2 and bool(str(answer.get("sentence") or "").strip())
    return None if misread else answer


RECORD_JOB = ModelJob(RECORD_SYSTEM, RECORD_TOOL, (GLM, LUNA, GLM), 2400, 40.0, 14.0, usable_record)
DOUBT_JOB = ModelJob(DOUBT_SYSTEM, DOUBT_TOOL, (LUNA, GLM, LUNA), 400, 25.0, 10.0, usable_doubt)
JUDGE_JOB = ModelJob(JUDGE_SYSTEM, JUDGE_TOOL, (GLM, LUNA, GLM), 4200, 60.0, 30.0, usable_judgement)


WORD = re.compile(r"[^\W_]+")
LETTER_WORD = re.compile(r"[^\W\d_]+")
ALNUM_RUN = re.compile(r"[a-z0-9]+(?:\.[0-9]+)?")
HAS_DIGIT = re.compile(r"\d")
LETTERS_ONLY = re.compile(r"[a-z]+")
LONG_WORD = re.compile(r"[a-z]{4,}")
WHITESPACE = re.compile(r"\s+")
NON_ALNUM = re.compile(r"[^a-z0-9]")
SENTENCE_BREAK = re.compile(r"(?<=[.!?])\s+")
TAG_ASK = re.compile(r"[,\s]*(?:right|correct|ok(?:ay)?|yes)\?\s*$|\s*(?:can you |please )?confirm\b.*$", re.I)
CONFIRM_ASK = re.compile(r"(?:please\s+)?(?:can you\s+)?confirm\b", re.I)
QUOTE_MODE = "off"
QUOTE_SAID = 'You said: "{quote}"'
QUOTE_THAT = "You asked me to confirm this change: {quote}"
LIST_BREAK = re.compile(r"\s*[,;]\s*")
FIRST_NUMBER = re.compile(r"-?\d[\d,]*(?:\.\d+)?")
AMOUNT_WITH_UNIT = re.compile(r"(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)\s*-?\s*([°]?[^\W\d_]*[\"']?)")
GLUED_FIGURE = re.compile(r"(?<![\w.])\d+(?:\.\d+)?(?:[a-z]+)?[x×]\d+(?:\.\d+)?[a-z]*|\d+[a-z]+\d+", re.I)
INCH_MARK = re.compile(r"(\d)\s*[\"”″]")
LABEL_UNIT = re.compile(r"[a-z0-9_]*_([a-z]{1,6})")
BARE_NUMBER = re.compile(r"\d+(?:\.\d+)?")
SQUARED_OR_CUBED = re.compile(r"[²³]|[a-z][23]$")

AND_ONLY = frozenset({"and"})
COLOUR_WORDS = frozenset({"colour", "color"})

FOLD_FROM = ("àáâãäåāèéêëēìíîïī"
             "òóôõöøōùúûüūñçýÿ")
ACCENT_TABLE = str.maketrans(FOLD_FROM, "aaaaaaaeeeeeiiiiiooooooouuuuuncyy")


def squash(text) -> str:
    return " ".join(str(text or "").casefold().split())


def unaccented(text) -> str:
    return squash(text).translate(ACCENT_TABLE)


def tokens(text) -> set:
    return set(WORD.findall(squash(text)))


def collapse(value) -> str:
    return WHITESPACE.sub("", str(value))


def plain(text) -> str:
    return " ".join(ALNUM_RUN.findall(squash(text)))


def dumps(value) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), default=str)


def unglued(text) -> str:
    return GLUED_FIGURE.sub(" ", str(text or ""))


def inches_spelled(text) -> str:
    return INCH_MARK.sub(r"\1 inch", str(text))


SINGULAR_RULES = (
    (("ies",), 5, 3, "y", None),
    (("sses", "shes", "ches", "xes", "zes"), 0, 2, "", None),
    (("s",), 4, 1, "", "ss"),
)


def singular_of(word: str) -> str:
    low = word.lower()
    for endings, shortest, cut, add, unless in SINGULAR_RULES:
        if len(low) >= shortest and low.endswith(endings) and not (unless and low.endswith(unless)):
            return word[:-cut] + add
    return word


def plural_of(word: str) -> str:
    low = word.lower()
    if low.endswith("s") and not low.endswith("ss"):
        return word
    if len(low) >= 2 and low[-1] == "y" and low[-2] not in "aeiou":
        return word[:-1] + "ies"
    return word + ("es" if low.endswith(("s", "sh", "ch", "x", "z")) else "s")


def word_stems(text) -> set:
    return set(map(singular_of, tokens(text)))


def label_words(label) -> list:
    return [w for w in map(singular_of, WORD.findall(squash(str(label).replace("_", " ")))) if w]


def label_stems(label) -> set:
    return word_stems(str(label).replace("_", " "))


def with_bases(words: set) -> set:
    out = set(words)
    for w in words:
        if len(w) < 6:
            continue
        if w.endswith("en"):
            out.add(w[:-2])
        elif w.endswith("ed"):
            out.update((w[:-1], w[:-2]))
        elif w.endswith("al") and len(w) >= 7:
            out.add(w[:-2])
    return out


def number(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    found = FIRST_NUMBER.search(str(value or ""))
    if found is None:
        return None
    try:
        return float(found.group(0).replace(",", ""))
    except ValueError:
        return None


def figures(text) -> list:
    pairs = ((number(m.group(1)), m.group(2)) for m in AMOUNT_WITH_UNIT.finditer(squash(text)))
    return [(amount, unit) for amount, unit in pairs if amount is not None]


def figure_of(value) -> list:
    return [(amount, squash(unit)) for amount, unit in figures(value) if LETTERS_ONLY.fullmatch(squash(unit) or "-")]


def is_figure_must(must) -> bool:
    return str(must.get("kind")) == "figure" or bool(HAS_DIGIT.search(str(must.get("value"))))


COUNT_SPELLINGS = frozenset({"pc", "pcs", "piece", "pieces"})
UNIT_NAMES = {"watt": "w", "volt": "v", "litre": "l", "liter": "l", "metre": "m", "meter": "m", "gram": "g"}
METRIC_SYMBOLS = {"ml": ("v", 1.0), "l": ("v", 1000.0), "mm": ("d", 1.0), "cm": ("d", 10.0), "m": ("d", 1000.0),
                  "g": ("w", 1.0), "kg": ("w", 1000.0), "inch": ("d", 25.4),
                  "month": ("t", 1.0), "year": ("t", 12.0)}
METRIC_NAMES = {"liter": "l", "litre": "l", "milliliter": "ml", "millilitre": "ml", "meter": "m", "metre": "m",
                "centimeter": "cm", "centimetre": "cm", "millimeter": "mm", "millimetre": "mm", "gram": "g",
                "kilogram": "kg", "inche": "inch", "yr": "year", "yrs": "year"}


def unit_letters(unit) -> str:
    return "".join(filter(str.isalpha, str(unit or "").lower()))


def unit_word(unit) -> str:
    one = singular_of(squash(unit))
    return "pc" if one in COUNT_SPELLINGS else UNIT_NAMES.get(one, one)


def metric(amount, unit):
    if SQUARED_OR_CUBED.search(str(unit or "").lower()):
        return None
    letters = unit_letters(unit)
    if len(letters) > 3 and letters.endswith("s"):
        letters = letters[:-1]
    known = METRIC_SYMBOLS.get(METRIC_NAMES.get(letters, letters))
    if known is None or amount is None:
        return None
    return known[0], amount * known[1]


def same_dimension(one, other) -> bool:
    a, b = metric(*one), metric(*other)
    return bool(a and b and a[0] == b[0])


def same_amount(one, other, tolerance: float = 1e-6) -> bool:
    a, b = metric(*one), metric(*other)
    return bool(a and b and a[0] == b[0] and abs(a[1] - b[1]) <= tolerance)


def quotable(value) -> bool:
    text = str(value or "").strip()
    return bool(tokens(text)) and not text.endswith(("…", "..."))


def search_mark(query) -> str:
    return "search:" + " ".join(sorted(tokens(query)))


def dice(a: str, b: str) -> float:
    def pairs(s):
        return {s[i:i + 2] for i in range(len(s) - 1)} or {s}
    left, right = pairs(a), pairs(b)
    return 2 * len(left & right) / (len(left) + len(right))


def over_budget(price, budget) -> bool:
    amount = number(price)
    return bool(budget and amount and amount > budget + 1e-6)


def split_key(key: str):
    return tuple(key.split("::", 1))


def pid_of(key: str) -> str:
    return key.split("::")[0]


def family_of(key: str) -> str:
    return str(key).split("::", 1)[-1].rsplit("-", 1)[0]


def compare_calls(pids: list) -> list:
    return [("compare", {"product_ids": pids[at:at + COMPARE_SIZE]}) for at in range(0, len(pids), COMPARE_SIZE)]


def colour_spelling(words) -> set:
    return {"colour" if w == "color" else w for w in words}


SHELF_JOIN = r"(\s*(?:&|/|,| and )\s*)"


def shelf_spellings(name, limit: int = 6) -> list:
    text = " ".join(str(name or "").split())
    if not text:
        return []
    pieces = re.split(SHELF_JOIN, text)
    parts = [i for i, piece in enumerate(pieces) if piece.strip() and not re.fullmatch(SHELF_JOIN, piece)][:4]

    def inflected(change) -> str:
        out = list(pieces)
        for i in parts:
            head, _, last = out[i].rpartition(" ")
            out[i] = (head + " " if _ else "") + change(last)
        return "".join(out)

    plural = inflected(plural_of)
    titled = " ".join(w[:1].upper() + w[1:] for w in plural.split(" "))
    return list(dict.fromkeys([text, plural, inflected(singular_of), titled]))[:limit]


def same_shelf(name, label) -> bool:
    wanted = squash(label)
    return bool(wanted) and wanted in {squash(s) for s in shelf_spellings(name, 12)}


def fact_says(fact, value: set, drop: set, items: bool = True) -> bool:
    value = set(value) - AND_ONLY
    keep_digits = any(HAS_DIGIT.search(v) for v in value)

    def own(text) -> list:
        words = []
        for raw in WORD.findall(squash(text)):
            w = singular_of(raw)
            if w in drop or w in AND_ONLY or (not keep_digits and HAS_DIGIT.search(w)):
                continue
            folded = [v for v in sorted(value) if v != w and v in with_bases({w})]
            words.append(folded[0] if folded else w)
        return words

    def opens_with_value(text) -> bool:
        every = [singular_of(w) for w in WORD.findall(squash(text))]
        if every and every[-1] in drop:
            return False
        words = own(text)
        return bool(value) and len(words) > len(value) and set(words[:len(value)]) == value

    if set(own(fact)) == value:
        return True
    if not items:
        return False
    if opens_with_value(fact):
        return True
    if "material" not in drop:
        return False
    return any(set(own(item)) == value or opens_with_value(item) for item in LIST_BREAK.split(str(fact)) if item.strip())


LABEL_SPLIT = re.compile(r"[:=]")
BRACKETED = re.compile(r"\s*\([^)]*\)")
QUOTE_PIECES = re.compile(r"\s*;\s*|\.\.\.")


def quoted(quote, page) -> bool:
    text = str(quote or "").strip()
    if not text:
        return True
    haystack = plain(page)

    def present(segment: str) -> bool:
        segment = segment.strip(" .")
        if not plain(segment):
            return True
        tries = [segment] + ([LABEL_SPLIT.split(segment, maxsplit=1)[1]] if LABEL_SPLIT.search(segment) else [])
        return any(plain(t) and plain(t) in haystack for t in tries)

    if present(text):
        return True
    trimmed = BRACKETED.sub("", text)
    if trimmed != text and plain(trimmed) and present(trimmed):
        return True
    pieces = [p for p in QUOTE_PIECES.split(text) if plain(p)]
    return len(pieces) > 1 and all(map(present, pieces))


class Clock:
    def __init__(self) -> None:
        self.start = time.monotonic()

    def elapsed(self) -> float:
        return time.monotonic() - self.start


def tool_arguments(reply, name: str):
    try:
        message = reply["choices"][0]["message"]
    except (KeyError, IndexError, TypeError):
        return None
    if not isinstance(message, dict):
        return None
    for call in message.get("tool_calls") or []:
        function = call.get("function") if isinstance(call, dict) else None
        if not isinstance(function, dict) or function.get("name") not in (name, None):
            continue
        raw = function.get("arguments")
        try:
            decoded = json.loads(raw) if isinstance(raw, str) else raw
        except ValueError:
            continue
        if isinstance(decoded, dict) and decoded:
            return decoded
    return None


class Inference:

    COMPLETIONS = "/inference/chat/completions"

    def __init__(self, clock: Clock) -> None:
        self.clock = clock
        self.slots = threading.BoundedSemaphore(PARALLEL_CALLS)

    def _post(self, body: dict, timeout: float):
        client = ProxyClient(timeout=max(3, int(timeout)), max_retries=1)
        for retry in (0, 1, 2):
            try:
                if hasattr(client, "post_verbose"):
                    result = client.post_verbose(self.COMPLETIONS, json_data=body)
                    reply, error = getattr(result, "data", None), dict(getattr(result, "error", None) or {})
                else:
                    reply, error = client.post(self.COMPLETIONS, json_data=body), {}
            except Exception:
                reply, error = None, {}
            if reply is not None:
                return reply, error
            rate_limited = error.get("status") == 429 and "capacity" not in str(error.get("body") or "").lower()
            if not rate_limited or retry == 2 or MODEL_LIMIT - self.clock.elapsed() <= 25:
                return None, error
            time.sleep(1.5 * (retry + 1))
        return None, {}

    def attempt(self, model: str, job: ModelJob, prompt: str, timeout: float):
        body = {"model": model,
                "messages": [{"role": "system", "content": job.instructions}, {"role": "user", "content": prompt}],
                "tools": [job.tool],
                "tool_choice": {"type": "function", "function": {"name": job.tool_name}},
                "max_tokens": job.max_tokens, "temperature": 0, "reasoning": {"enabled": False}}
        if not self.slots.acquire(timeout=max(0.5, timeout / 2)):
            return None
        try:
            reply, error = self._post(body, timeout)
            if reply is None and error.get("status") in (400, 422) and "tool_choice" in str(error.get("body") or ""):
                reply, error = self._post({**body, "tool_choice": "required"}, timeout)
        finally:
            self.slots.release()
        return tool_arguments(reply, job.tool_name)

    def ask(self, job: ModelJob, prompt: str, deadline=None):
        horizon = min(deadline or MODEL_LIMIT, MODEL_LIMIT)
        answers, arrived = [], threading.Semaphore(0)

        def worker(model: str, timeout: float) -> None:
            try:
                answer = self.attempt(model, job, prompt, timeout)
                if answer is not None and job.accept is not None:
                    answer = job.accept(answer)
            except Exception:
                answer = None
            answers.append(answer)
            arrived.release()

        waiting = list(job.models)
        running = 0
        next_launch = 0.0
        while True:
            left = horizon - self.clock.elapsed()
            if left < 4:
                return None
            moment = time.monotonic()
            if waiting and (running == 0 or moment >= next_launch):
                threading.Thread(target=worker, args=(waiting.pop(0), min(job.patience, left - 2)), daemon=True).start()
                running += 1
                next_launch = moment + job.hedge_after
            if running == 0:
                return None
            if not arrived.acquire(timeout=0.25):
                continue
            running -= 1
            answer = answers.pop(0)
            if answer is not None:
                return answer


class Turn:

    def __init__(self, calls: list, results: list, lines: list) -> None:
        self.calls, self.results, self.lines = calls, results, lines


class StoreSession:

    def __init__(self, problem: dict) -> None:
        env = problem.get("environment")
        env = env if isinstance(env, dict) else {}
        self.view = env.get("policy_view") if isinstance(env.get("policy_view"), dict) else {}
        self.binding = env.get("binding") if isinstance(env.get("binding"), dict) else {}
        self.label = str(problem.get("problem_id") or "problem")
        self.max_turns = int(number(self.view.get("max_steps")) or 30)
        self.per_turn = max(1, min(int(number(self.view.get("max_calls_per_turn")) or 16), 16))
        self.schemas = {}
        for tool in self.view.get("tools") or []:
            spec = tool.get("function") if isinstance(tool, dict) else None
            if isinstance(spec, dict) and isinstance(spec.get("name"), str):
                self.schemas[spec["name"]] = spec.get("parameters") or {}
        self.turn = 0
        self.attempt_group = 0
        self.done = False
        self.dead = False
        self.client = ProxyClient(timeout=65, max_retries=2)

    def left(self) -> int:
        return self.max_turns - self.turn

    def offers(self, tool: str) -> bool:
        return tool in self.schemas

    def accepts_argument(self, tool: str, argument: str) -> bool:
        return argument in ((self.schemas.get(tool) or {}).get("properties") or {})

    def trimmed(self, calls: list) -> list:
        kept = []
        for name, args in calls:
            if name not in self.schemas:
                continue
            declared = (self.schemas[name] or {}).get("properties") or {}
            if declared:
                args = {k: v for k, v in args.items() if k in declared and v is not None and v != ""}
            kept.append((name, args))
        return kept[:self.per_turn]

    def _post(self, calls: list):
        if not calls or self.done or self.dead or self.left() <= 0:
            return None
        for step in (1, 1, 2):
            turn = self.turn + step
            group = f"{self.label}-t{turn}-g{self.attempt_group}"
            envelope = dict(self.binding)
            envelope.update({"call_id": group, "idempotency_key": group, "turn": turn,
                             "calls": [{"call_id": f"{group}-c{n}", "action": {"name": name, "args": args}}
                                       for n, (name, args) in enumerate(calls, 1)]})
            try:
                reply = self.client.post("/environment/call", json_data=envelope)
            except Exception:
                reply = None
            if isinstance(reply, dict) and isinstance(reply.get("calls"), list):
                count = reply.get("solver_turn_count")
                self.turn = count if isinstance(count, int) and not isinstance(count, bool) else turn
                return reply
            self.attempt_group += 1
            time.sleep(0.8)
        return None

    def play(self, calls: list):
        calls = self.trimmed(calls)
        reply = self._post(calls)
        if reply is None:
            return None
        replies = reply["calls"]
        results = []
        for at in range(min(len(calls), self.per_turn)):
            item = replies[at] if at < len(replies) and isinstance(replies[at], dict) else {}
            step = item.get("observation") if isinstance(item.get("observation"), dict) else {}
            if step.get("done"):
                self.done = True
            body = step.get("observation") if isinstance(step.get("observation"), dict) else {}
            results.append((body, step.get("error") or body.get("error")))
        message = reply.get("user_message")
        said = message.get("content") if isinstance(message, dict) else None
        lines = [line.strip() for line in str(said or "").split("\n") if line.strip()]
        return Turn(calls, results, lines)


class Variant:

    def __init__(self, key: str, page: dict, options: str) -> None:
        self.key, self.page, self.options = key, page, options

    @property
    def facts(self) -> dict:
        return self.page.get("facts") or {}

    @property
    def title(self) -> str:
        return str(self.page.get("title") or "")

    @property
    def text(self) -> str:
        return " ".join([self.title, dumps(self.facts), self.options, str(self.page.get("brand") or "")])

    @property
    def strong(self) -> str:
        return self.options + " " + dumps(self.facts)


class Catalog:

    def __init__(self) -> None:
        self.rows = {}
        self.discovered = []
        self.sources = {}
        self.positions = {}
        self.pages = {}
        self.opened = []
        self.live = {}
        self.cart = []
        self.lost = set()
        self.planned = set()
        self.filter_answers = {}
        self.events = 0

    def remember(self, pid, sku, in_stock, price) -> None:
        if pid and sku and isinstance(in_stock, bool):
            self.live[f"{pid}::{sku}"] = (in_stock, price)

    def observe(self, tool: str, args: dict, body: dict) -> None:
        if tool == "filter" and isinstance(body.get("results"), list):
            answered = [r for r in body["results"] if isinstance(r, dict)]
            self.filter_answers.setdefault((squash(args.get("category")), squash(args.get("brand"))), []).append(
                (number(args.get("max_price")), len(answered), self.events, int(number(args.get("k")) or 10)))
        if tool in ("search", "filter"):
            self._take_rows(f"{tool}:{args.get('query') or args.get('category') or ''}", body.get("results") or [])
        elif tool in ("view", "compare"):
            self._take_pages([body] if tool == "view" else body.get("compared") or [])
        elif tool == "inspect_stock":
            self.remember(args.get("product_id"), args.get("sku"), body.get("in_stock"), body.get("price"))
        elif tool == "add_to_cart":
            key = f"{args.get('product_id')}::{args.get('sku')}"
            added = body.get("added") if isinstance(body.get("added"), dict) else {}
            if key not in self.cart:
                self.cart.append(key)
            self.remember(args.get("product_id"), args.get("sku"), added.get("in_stock"), added.get("price"))
        event = body.get("market_event")
        if isinstance(event, dict):
            self.events += 1
            target = event.get("target") or {}
            self.remember(target.get("product_id"), target.get("sku"), event.get("in_stock_after"),
                          event.get("new_price") or event.get("old_price"))

    def _take_rows(self, source: str, rows: list) -> None:
        for at, row in enumerate(rows):
            if not isinstance(row, dict) or not row.get("product_id"):
                continue
            pid = str(row["product_id"])
            placed = self.positions.setdefault(pid, {})
            placed[source] = min(at, placed.get(source, at))
            if pid not in self.rows:
                self.rows[pid] = row
                self.discovered.append(pid)
            seen = self.sources.setdefault(pid, [])
            if source not in seen:
                seen.append(source)
            self.remember(pid, row.get("sku"), row.get("in_stock"), row.get("price"))

    def _take_pages(self, pages: list) -> None:
        for page in pages:
            if not isinstance(page, dict) or not page.get("product_id"):
                continue
            pid = str(page["product_id"])
            if pid not in self.pages:
                self.opened.append(pid)
            self.pages[pid] = page
            for entry in page.get("variants") or []:
                if isinstance(entry, dict):
                    self.remember(pid, entry.get("sku"), entry.get("in_stock"), entry.get("price"))

    def variant(self, key: str) -> Variant:
        pid, sku = key.split("::", 1)
        page = self.pages.get(pid) or {}
        options = next((entry.get("options") for entry in page.get("variants") or [] if str(entry.get("sku")) == sku), "")
        return Variant(key, page, str(options or ""))

    def page_of(self, pid: str) -> dict:
        return self.pages.get(pid) or {}

    def title_of(self, pid: str) -> str:
        return str(self.page_of(pid).get("title") or "")

    def state_of(self, key: str):
        return self.live.get(key, (None, None))

    def filter_answered(self, args: dict) -> bool:
        cap = number(args.get("max_price"))
        for wide, count, events, asked in self.filter_answers.get((squash(args.get("category")), squash(args.get("brand"))), []):
            if events == self.events and (wide is None or (cap is not None and wide >= cap)) and count < asked:
                return True
        return False

    def from_filter(self, pid: str) -> bool:
        return any(source.startswith("filter:") for source in self.sources.get(pid, []))

    def issued(self) -> set:
        return {source for seen in self.sources.values() for source in seen}

    def all_seen(self) -> list:
        return list(self.rows.values()) + list(self.pages.values())


FRAME_WORDS = frozenset({"stock", "price", "category", "availability", "available"})
NOT_A_SIDE = frozenset({"price", "budget", "stock", "availability", "available"})
SLOT_OF_CHOICE = {"first": 0, "second": 1}
PHP_AMOUNT = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*PHP")
WRITTEN_WORD = re.compile(r"[A-Za-z][\w&'.-]*")
LEAD_IN = re.compile(r"^(?:\w+(?: \w+)?\s*[,:\u2013\u2014-]\s*)(?=\w)")


def requirement(prop, value, kind: str = "word") -> dict:
    return {"property": prop, "value": value, "kind": kind, "unit": "", "words": value, "also": []}


class Inquiry:

    def __init__(self) -> None:
        self.asked = []
        self.reply_at = []
        self.disclosed = set()
        self.answer_index = None
        self.answered_at = set()

    def kinds(self) -> list:
        return [kind for kind, _ in self.asked]

    def last_kind(self):
        return self.asked[-1][0] if self.asked else None

    def note_asked(self, kind: str, text: str, next_line: int) -> None:
        self.asked.append((kind, text))
        self.reply_at.append(next_line)
        self.answer_index = next_line


class OwedNotes:

    def __init__(self) -> None:
        self.groups = []
        self.scanned = 0
        self.quotes = []
        self.early = 0
        self.followups = []

    def values(self) -> set:
        return {squash(value) for group in self.groups for _, value in group}

    def flat(self) -> list:
        return [note for group in self.groups for note in group]

    def take(self) -> list:
        notes, self.groups, self.early = self.flat(), [], 0
        return notes

    def take_quote(self, notes=()) -> str:
        lines, self.quotes = list(dict.fromkeys(self.quotes)), []
        olds, news = set(), set()
        for _, value in notes:
            if " instead of " in str(value):
                new, old = str(value).rsplit(" instead of ", 1)
                news.add(squash(new.split(" to ", 1)[-1]))
                olds.add(squash(old))
        kept = []
        for line in lines:
            for part in SENTENCE_BREAK.split(str(line)):
                part = TAG_ASK.sub("", part.strip()).strip()
                if not part or "?" in part or CONFIRM_ASK.match(part):
                    continue
                said = squash(part)
                if any(o and o in said for o in olds) and not any(n and n in said for n in news):
                    continue
                kept.append(part)
        return " ".join(kept)[:220].strip()

    def fresh_notes(self) -> list:
        notes = [note for group in self.groups[self.early:] for note in group]
        self.early = len(self.groups)
        return notes

    def scan(self, lines: list, musts: list) -> None:
        owed = self.values()
        while self.scanned < len(lines):
            line = lines[self.scanned]
            self.scanned += 1
            if "confirm" not in tokens(line) or any(v and v in squash(line) for v in owed) \
                    or any(n and n in squash(line) for n in owed_news(owed)):
                continue
            kept = [s.strip() for s in SENTENCE_BREAK.split(line)
                    if s.strip() and "?" not in s and "confirm" not in tokens(s)]
            statement = LEAD_IN.sub("", " ".join(kept)).strip().rstrip(".")
            said = word_stems(line)
            named = [str(m.get("value")) for m in musts
                     if word_stems(m.get("value")) and word_stems(m.get("value")) <= said and squash(m.get("value")) not in owed]
            self.quotes.append(line)
            if statement:
                self.groups.append([("noted that", statement[:1].lower() + statement[1:200])])
            elif named:
                self.groups.append([("keeping", value) for value in named])
            elif not self.groups:
                self.groups.append([("keeping", "everything else as you said")])


class Shopper:

    def __init__(self, request: str) -> None:
        self.request = request
        self.lines = []
        self.record = {}
        self.shelf_label = ""
        self.request_purposes = []
        self.abandoned = set()
        self.had_choice = False
        self.moved = False
        self.heard = 0
        self.heard_before = 0
        self.current = -1
        self.inquiry = Inquiry()
        self.owed = OwedNotes()

    def budget(self):
        return number(self.record.get("budget"))

    def musts(self) -> list:
        return [m for m in self.record.get("musts") or [] if isinstance(m, dict) and str(m.get("value") or "").strip()]

    def product(self) -> str:
        return str(self.record.get("product") or "item").split("<", 1)[0].strip() or "item"

    def category(self) -> str:
        return self.shelf_label or str(self.record.get("category") or "").strip()

    def goal(self) -> dict:
        found = self.record.get("objective")
        return found if isinstance(found, dict) else {}

    def objective(self):
        goal = self.goal()
        return str(goal.get("property") or "").strip(), str(goal.get("direction") or "most")

    def objective_unit(self) -> str:
        unit = self.goal().get("unit") or ""
        return unit_word(unit) if str(unit).strip() else ""

    def survey(self) -> int:
        return int(number(self.record.get("survey")) or 0)

    def justify(self) -> list:
        return [str(x) for x in self.record.get("justify") or [] if str(x).strip()]

    def shortlist(self) -> set:
        return {collapse(k) for k in self.record.get("shortlist") or [] if "::" in str(k)}

    def preferred(self) -> list:
        return self.record.get("prefer") or []

    def latest(self):
        return self.record.get("latest_line")

    def line_now(self):
        return self.lines[self.current] if 0 <= self.current < len(self.lines) else None

    def everything_written(self) -> str:
        return " ".join([self.request] + list(self.lines))

    def wishes(self, record=None) -> list:
        record = self.record if record is None else record
        goal_words = tokens(self.objective()[0])
        written = tokens(unaccented(self.everything_written()))
        purposes = [squash(p) for p in [record.get("purpose")] + list(record.get("purposes") or []) + list(self.request_purposes)]
        budget = self.budget()

        def side(wish: dict) -> bool:
            value = wish.get("value")
            if {singular_of(t) for t in tokens(f"{wish.get('property')} {value}")} & NOT_A_SIDE:
                return False
            if squash(wish.get("property")) == squash(value):
                return False
            if goal_words and goal_words <= tokens(wish.get("property")) and not HAS_DIGIT.search(str(value or "")):
                return False
            amount = number(value)
            if amount is not None and budget is not None and abs(amount - budget) < 0.01:
                return False
            text = squash(value)
            if len(text.split()) >= 3 and any(p and (text in p or p in text) for p in purposes):
                return False
            return bool(tokens(unaccented(value)) & written)

        sides = [w for w in record.get("wishes") or [] if isinstance(w, dict) and str(w.get("value") or "").strip() and side(w)]
        return sides[:2] if len(sides) >= 2 else []

    def enforced_by_code(self, item: dict, disclosed: bool = False) -> bool:
        record = self.record
        shelf = record.get("category") if record else ""
        words = {singular_of(w) for w in tokens(item.get("property")) | tokens(item.get("value"))}
        value_words = word_stems(item.get("value"))
        if not disclosed and words and value_words and value_words <= word_stems(shelf):
            return True
        if words & FRAME_WORDS:
            return True
        value = squash(item.get("value"))
        budget = number(record.get("budget")) if record else None
        if budget is not None and number(item.get("value")) == budget and "php" in value:
            return True
        return bool(value) and not disclosed and value == squash(shelf)


PURPOSE_PROPERTY = re.compile(r"^(it for|use case|use|usage|purpose|intended use|used for|reason)$")
OBJECTIVE_ONLY = re.compile(r"^(the )?(largest|biggest|most|highest|greatest|maximum|max|longest|lowest|least|smallest|"
                            r"cheapest|minimum|min|shortest)$")
DOWNWARD = ("lowest", "least", "smallest", "cheapest", "minimum", "min", "shortest")
BRAND_ANSWER = re.compile(r"\bbrand\b.{0,60}?\b(?:has to be|must be|need|needs to be|want)\s+(?:a |an |the )?"
                          r"([A-Z][\w&'.-]*(?: [A-Z][\w&'.-]*)*)")
NOT_A_PROPERTY = ("it", "this", "that", "purpose", "reason", "one", "what", "which")


def by_property(record: dict) -> dict:
    return {squash(m.get("property")): m for m in record.get("musts") or [] if isinstance(m, dict)}


def fix_flags(fresh, before, who) -> None:
    if fresh.get("wish_chosen") not in ("first", "second"):
        fresh["wish_chosen"] = ""
    fresh["asks_confirmation"] = fresh.get("asks_confirmation") is True


def purpose_named_musts_to_purposes(fresh, before, who) -> None:
    entries = fresh.get("musts") or []
    moving = [m for m in entries if isinstance(m, dict) and PURPOSE_PROPERTY.match(squash(m.get("property")))]
    if moving:
        fresh["musts"] = [m for m in entries if not any(m is x for x in moving)]
        moved = [str(m.get("value") or "") for m in moving]
        fresh["purposes"] = list(fresh.get("purposes") or []) + [v for v in moved if v.strip()]


def objective_words_to_objective(fresh, before, who) -> None:
    remaining = []
    for m in fresh.get("musts") or []:
        if not (isinstance(m, dict) and OBJECTIVE_ONLY.match(squash(m.get("value")))):
            remaining.append(m)
            continue
        goal = fresh.get("objective") if isinstance(fresh.get("objective"), dict) else {}
        if not str(goal.get("property") or "").strip():
            downward = squash(m.get("value")).split()[-1] in DOWNWARD
            fresh["objective"] = {**goal, "property": str(m.get("property") or ""), "direction": "least" if downward else "most"}
    fresh["musts"] = remaining


def brand_answer_binds(fresh, before, who) -> None:
    line = who.line_now()
    if line is None:
        return
    found = BRAND_ANSWER.search(str(line))
    brand = found.group(1).strip(" .") if found else ""
    if not brand or squash(brand) not in squash(who.request):
        return
    entries = list(fresh.get("musts") or [])
    if any(isinstance(m, dict) and squash(m.get("value")) == squash(brand) for m in entries):
        return
    entries = [m for m in entries if not (isinstance(m, dict) and squash(m.get("property")) == "brand")]
    fresh["musts"] = entries + [requirement("brand", brand)]


def stated_properties_from_purposes(fresh, before, who) -> None:
    request = squash(who.request)
    purposes = list(fresh.get("purposes") or [])
    entries = list(fresh.get("musts") or [])
    staying = []
    for entry in purposes:
        core = re.sub(r"^(?:an?|the)\s+", "", squash(entry))
        found = re.search(r"\b([a-z]+(?: [a-z]+)?) is (?:an? |the )?" + re.escape(core) + r"\b", request) if core else None
        if not found or len(core.split()) > 3 or found.group(1).split()[-1] in NOT_A_PROPERTY:
            staying.append(entry)
            continue
        if not any(isinstance(m, dict) and squash(m.get("value")) == core for m in entries):
            entries.append(requirement(re.sub(r"^(?:the|an?)\s+", "", found.group(1)), core))
    if len(staying) == len(purposes):
        return
    fresh["purposes"], fresh["musts"] = staying, entries
    purpose = squash(fresh.get("purpose"))
    if purpose and all(purpose != squash(s) for s in staying):
        fresh["purpose"] = staying[0] if staying else ""


def purposes_are_not_musts(fresh, before, who) -> None:
    purposes = [p for p in map(squash, [fresh.get("purpose")] + list(fresh.get("purposes") or [])) if p]
    if not purposes:
        return

    def restates(m) -> bool:
        value = squash(m.get("value"))
        return bool(value) and any(value == p or p in value or (len(value.split()) >= 3 and value in p) for p in purposes)

    fresh["musts"] = [m for m in fresh.get("musts") or [] if not (isinstance(m, dict) and restates(m))]


def drop_frame_musts(fresh, before, who) -> None:
    held = {squash(m.get("value")) for m in (before or {}).get("musts") or [] if isinstance(m, dict)}
    disclosing = fresh.get("latest_line") in ("answer", "requirement_add", "requirement_change")
    fresh["musts"] = [m for m in fresh.get("musts") or []
                      if isinstance(m, dict) and str(m.get("value") or "").strip()
                      and not who.enforced_by_code(m, disclosed=squash(m.get("value")) in held or disclosing)]


def unit_into_value(fresh, before, who) -> None:
    for m in fresh["musts"]:
        value, unit = str(m.get("value") or "").strip(), str(m.get("unit") or "").strip()
        if value and unit and HAS_DIGIT.search(value) and not LETTERS_ONLY.search(value.lower()):
            m["value"] = f"{value} {unit}"


def whole_brand_name(fresh, before, who) -> None:
    text = who.everything_written()
    for m in fresh["musts"]:
        value = str(m.get("value") or "").strip()
        if not value or tokens(m.get("property")) != {"brand"}:
            continue
        found = re.search(re.escape(value) + r"((?:\s+(?!I\b)[A-Z][\w&'-]+)+)", text)
        if found:
            tail = found.group(1).strip()
            m["value"] = f"{value} {tail}"
            fresh["musts"] = [x for x in fresh["musts"] if x is m or squash(x.get("value")) != squash(tail)]
            return


WITH_SPLIT = re.compile(r"\s+with\s+", re.I)


def value_after_with(fresh, before, who) -> None:
    for m in fresh["musts"]:
        if " with " in f" {squash(m.get('value'))} ":
            m["value"] = WITH_SPLIT.split(str(m.get("value")))[-1].strip() or m["value"]


def restore_silent_losses(fresh, before, who) -> None:
    if not before.get("musts"):
        return
    dropped = [d for d in map(squash, fresh.get("dropped") or []) if d]
    pairs = {(squash(m.get("property")), squash(m.get("value"))) for m in fresh["musts"]}
    props = {prop for prop, _ in pairs}
    for old in before["musts"]:
        prop, value = squash(old.get("property")), squash(old.get("value"))
        if prop in props or (prop, value) in pairs or any(value in d or prop in d for d in dropped):
            continue
        fresh["musts"].append(old)
    if before.get("budget") is not None and fresh.get("budget") is None:
        fresh["budget"] = before["budget"]


def unwritten_values_revert(fresh, before, who) -> None:
    if fresh.get("latest_line") not in RESTATING_LINES or not before.get("musts"):
        return
    previous = by_property(before)
    written = word_stems(unaccented(" ".join(who.lines[who.heard_before:who.current + 1])))
    product = word_stems(who.product())
    for at, m in enumerate(fresh["musts"]):
        old = previous.get(squash(m.get("property")))
        if not old or same_value(old.get("value"), m.get("value")):
            continue
        new_words = word_stems(unaccented(m.get("value"))) - product - word_stems(m.get("property"))
        glued = re.sub(r"\s+", "", unaccented(m.get("value")).lower())
        changed = any(squash(c.get("property") if isinstance(c, dict) else c) == squash(m.get("property")) or squash(m.get("value")) in squash(c)
                      for c in fresh.get("line_changes") or [])
        if changed or (glued and glued in re.sub(r"\s+", "", unaccented(" ".join(who.lines[who.heard_before:who.current + 1])).lower())):
            continue
        if new_words and not new_words <= written:
            fresh["musts"][at] = old


def no_revival(fresh, before, who) -> None:
    if not before.get("musts"):
        return
    previous = by_property(before)
    product = word_stems(who.product())

    def core(value, prop) -> frozenset:
        return frozenset(word_stems(value) - product - word_stems(prop))

    restating = fresh.get("latest_line") in RESTATING_LINES
    survivors = []
    for m in fresh["musts"]:
        prior = previous.get(squash(m.get("property")))
        value = squash(m.get("value"))
        cores = {core(a, m.get("property")) for a in who.abandoned} - {frozenset()}
        revived = value in who.abandoned or core(value, m.get("property")) in cores or any(same_value(value, a) for a in who.abandoned)
        if revived and prior and value != squash(prior.get("value")):
            survivors.append(prior)
        elif not (revived and not prior and restating):
            survivors.append(m)
    fresh["musts"][:] = survivors
    for m in survivors:
        prior = previous.get(squash(m.get("property")))
        if prior and squash(prior.get("value")) != squash(m.get("value")):
            who.abandoned.add(squash(prior.get("value")))
    if fresh.get("latest_line") in ("requirement_change", "requirement_drop") or fresh.get("dropped"):
        still = {squash(m.get("value")) for m in survivors}
        for old in before.get("musts") or []:
            gone = squash(old.get("value")) if isinstance(old, dict) else ""
            if gone and gone not in still:
                who.abandoned.add(gone)


def listed_changes_land(fresh, before, who) -> None:
    line = who.line_now()
    if line is None:
        return
    said = word_stems(line)
    entries = fresh["musts"]
    for change in fresh.get("line_changes") or []:
        if not isinstance(change, dict):
            continue
        what = str(change.get("what"))
        text = BRACKETED.sub("", str(change.get("new_value") or ""))
        if ("replace" not in what and "add" not in what) or ":" not in text:
            continue
        prop, value = (part.strip() for part in text.split(":", 1))
        if not prop or not value or not word_stems(value) or not word_stems(value) <= said:
            continue
        if any(squash(m.get("value")) == squash(value) for m in entries):
            continue
        if fresh.get("latest_line") in RESTATING_LINES and any(same_value(value, a) for a in who.abandoned):
            continue
        entry = requirement(prop, value, "figure" if HAS_DIGIT.search(value) else "word")
        if who.enforced_by_code(entry):
            continue
        slot = next((at for at, m in enumerate(entries) if squash(m.get("property")) == squash(prop)), None)
        if slot is None:
            entries.append(entry)
        else:
            entries[slot] = entry


def wishes_are_properties(fresh, before, who) -> None:
    fresh["wishes"] = [w for w in fresh.get("wishes") or [] if isinstance(w, dict) and not who.enforced_by_code(w)]


def wishes_in_shopper_words(fresh, before, who) -> None:
    request = who.request
    capitalised = {w for w in WRITTEN_WORD.findall(request) if w[:1].isupper()}
    for wish in fresh["wishes"]:
        value = str(wish.get("value") or "")
        if not value or squash(value) in squash(request) or not capitalised:
            continue
        score, word = max((dice(squash(w), squash(value)), w) for w in capitalised)
        if score >= 0.5:
            wish["value"] = word


def wishes_come_in_pairs(fresh, before, who) -> None:
    if len(fresh["wishes"]) < 2 and not before.get("wishes"):
        fresh["wishes"] = []
    if len(before.get("wishes") or []) == 2 and len(fresh.get("wishes") or []) < 2:
        fresh["wishes"] = before["wishes"]


def choice_stands(fresh, before, who) -> None:
    if not before.get("wish_chosen") or fresh.get("wish_chosen"):
        return
    slot = SLOT_OF_CHOICE.get(str(before["wish_chosen"]))
    pair = before.get("wishes") or []
    chosen = pair[slot] if slot is not None and len(pair) == 2 else None
    if isinstance(chosen, dict):
        dropped = [d for d in map(squash, fresh.get("dropped") or []) if d]
        if any(squash(chosen.get("value")) in d for d in dropped):
            return
    fresh["wish_chosen"] = before["wish_chosen"]


def answer_naming_one_side(fresh, before, who) -> None:
    pair = [w for w in fresh.get("wishes") or [] if isinstance(w, dict)][:2]
    flagged = any(isinstance(c, dict) and c.get("what") == "answer" for c in fresh.get("line_changes") or [])
    inquiry = who.inquiry
    replying = (inquiry.last_kind() == "priority" and inquiry.answer_index is not None and who.current == inquiry.answer_index)
    line = who.line_now()
    if len(pair) != 2 or not (flagged or replying) or line is None:
        return
    said, flat = word_stems(line), collapse(squash(line))
    named = [at for at, w in enumerate(pair)
             if tokens(w.get("value")) and (word_stems(w.get("value")) <= said or collapse(squash(w.get("value"))) in flat)]
    if len(named) == 1:
        fresh["wish_chosen"] = "first" if named[0] == 0 else "second"


def chosen_wish_binds(fresh, before, who) -> None:
    pair = [w for w in fresh.get("wishes") or [] if isinstance(w, dict)][:2]
    if len(pair) != 2:
        return
    slot = SLOT_OF_CHOICE.get(str(fresh.get("wish_chosen") or ""))
    released = {squash(w.get("value")) for at, w in enumerate(pair) if at != slot}
    fresh["musts"] = [m for m in fresh["musts"] if squash(m.get("value")) not in released]
    if slot is None:
        return
    chosen = pair[slot]
    if not any(squash(m.get("value")) == squash(chosen.get("value")) or squash(m.get("property")) == squash(chosen.get("property"))
               for m in fresh["musts"]):
        fresh["musts"].append(requirement(chosen.get("property"), chosen.get("value")))


def remember_choice(fresh, before, who) -> None:
    if len(who.wishes(fresh)) == 2:
        who.had_choice = True


def spoken_parts(notes) -> list:
    by_verb = {}
    for verb, value in notes:
        if verb == "budget":
            by_verb.setdefault("your budget is now", []).append(f"{number(value):.2f} PHP")
        else:
            by_verb.setdefault(verb, []).append(value)
    return [f"{verb} {' and '.join(dict.fromkeys(values))}" for verb, values in by_verb.items()]


SWITCH_NOTE = re.compile(r"^the (?P<prop>.+?) to (?P<new>.+) instead of (?P<old>.+)$")


def compound_replies(notes) -> list:
    budget = next((number(value) for verb, value in notes if verb == "budget"), None)
    switch = next((SWITCH_NOTE.match(str(value)) for verb, value in notes if verb == "switching" and SWITCH_NOTE.match(str(value))), None)
    if budget is None or switch is None:
        return []
    prop, new, old, cap = switch.group("prop"), switch.group("new"), switch.group("old"), f"{budget:.2f}"
    return [f"Yes, {new} instead of {old}, and everything else stays the same, within {cap} PHP.",
            f"Confirmed: {new} instead of {old}, everything else the same, in stock, and within the new {cap} PHP budget.",
            f"Yes, that's right: {new} instead of {old}, up to {cap} PHP, in stock, and everything else unchanged.",
            f"Yes, the {prop} changes to {new} instead of {old}, yes, everything else stays the same, and yes, I will keep it in stock and within {cap} PHP.",
            f"Yes, that's right: it no longer needs to be {old}; the {prop} is now {new}, your budget is now up to {cap} PHP, it stays in stock, and everything else stays the same."]


def owed_news(values) -> set:
    return {squash(str(v).rsplit(" instead of ", 1)[0].split(" to ", 1)[-1]) for v in values if " instead of " in str(v)}


SWAP_FORMS = (
    re.compile(r"(?:chang\w*|switch\w*)\s+(?:the\s+)?[a-z ]{1,30}?\s+to\s+(?P<new>[^,.;?]+?)\s+instead of\s+(?P<old>[^,.;?]+)", re.I),
    re.compile(r"forget\s+(?:about\s+)?(?P<old>[^,.;:]+?)[,;:]\s*it\s+(?:has|needs)\s+to\s+(?:have|be)\s+(?P<new>[^,.;?]+?)\s*(?=[,.;]|$)", re.I),
)
SWAP_TRIM = re.compile(r"^(?:the|a|an)\s+|\s+(?:instead|now|as (?:its|the) [a-z ]+)$", re.I)


def stated_swaps_land(fresh, before, who) -> None:
    line = who.line_now()
    fresh["musts"] = list(fresh.get("musts") or [])
    if line is None or not (fresh["musts"] or before.get("musts")):
        return
    text = " ".join(str(line).split())
    said = word_stems(unaccented(text))
    for form in SWAP_FORMS:
        for match in form.finditer(text):
            old, new = match.group("old").strip(), match.group("new").strip()
            for _ in range(3):
                new = SWAP_TRIM.sub("", new).strip()
            if not new or not word_stems(new) or not word_stems(new) <= said or same_value(old, new):
                continue
            held = {squash(m.get("property")) for m in fresh["musts"] if isinstance(m, dict)}
            for m in before.get("musts") or []:
                if not isinstance(m, dict) or squash(m.get("property")) in held:
                    continue
                value = str(m.get("value") or "")
                core = word_stems(value) - word_stems(m.get("property"))
                if not (same_value(value, old) or (core and core <= word_stems(old))) or core & word_stems(new):
                    continue
                cut = " ".join(w for w in new.split() if word_stems(w) - word_stems(m.get("property")) or HAS_DIGIT.search(w))
                entry = dict(m, value=cut or new, words=cut or new)
                if who.enforced_by_code(entry):
                    continue
                fresh["musts"].append(entry)
                held.add(squash(m.get("property")))
                fresh["dropped"] = list(fresh.get("dropped") or []) + [value]
                if fresh.get("latest_line") in RESTATING_LINES or fresh.get("latest_line") == "requirement_drop":
                    fresh["latest_line"] = "requirement_change"
            for at, m in enumerate(fresh["musts"]):
                value = str(m.get("value") or "")
                core = word_stems(value) - word_stems(m.get("property"))
                if not (same_value(value, old) or (core and core <= word_stems(old))) or core & word_stems(new):
                    continue
                cut = " ".join(w for w in new.split() if word_stems(w) - word_stems(m.get("property")) or HAS_DIGIT.search(w))
                entry = dict(m, value=cut or new, words=cut or new)
                if who.enforced_by_code(entry):
                    continue
                fresh["musts"][at] = entry
                fresh.setdefault("dropped", [])
                fresh["dropped"] = list(fresh["dropped"] or []) + [value]
                if fresh.get("latest_line") in RESTATING_LINES:
                    fresh["latest_line"] = "requirement_change"


NORMALISATION = (
    fix_flags,
    purpose_named_musts_to_purposes,
    objective_words_to_objective,
    brand_answer_binds,
    stated_properties_from_purposes,
    purposes_are_not_musts,
    drop_frame_musts,
    unit_into_value,
    whole_brand_name,
    value_after_with,
    restore_silent_losses,
    unwritten_values_revert,
    stated_swaps_land,
    no_revival,
    listed_changes_land,
    wishes_are_properties,
    wishes_in_shopper_words,
    wishes_come_in_pairs,
    choice_stands,
    answer_naming_one_side,
    chosen_wish_binds,
    remember_choice,
)


def same_value(a, b) -> bool:
    a, b = squash(a), squash(b)
    if not a or not b:
        return False
    if collapse(a) == collapse(b):
        return True
    fa, fb = figure_of(a), figure_of(b)
    if not fa or not fb or fa[0][0] != fb[0][0]:
        return False
    ua, ub = fa[0][1], fb[0][1]
    return not ua or not ub or unit_word(ua) == unit_word(ub)


STEERING_FIELDS = ("budget", "musts", "wish_chosen", "category", "shortlist", "survey", "justify")
KEPT_ON_CHATTER = ("budget", "musts", "wishes", "wish_chosen", "objective", "survey", "justify", "shortlist")
SHOWN_BEFORE = ("budget", "musts", "wishes", "wish_chosen", "category")
CHANGE_KINDS = frozenset({"requirement_add", "requirement_change", "requirement_drop"})


ARRAY_FIELDS = frozenset(field for field, spec in RECORD_FIELDS.items() if spec.get("type") == "array")


def entry_value(field: str, value):
    if field == "latest_line":
        return value if isinstance(value, str) else ""
    if field not in ARRAY_FIELDS or isinstance(value, list):
        return value
    return [value] if isinstance(value, (str, dict)) and value else []


def line_kinds(record: dict) -> set:
    kinds = {record.get("latest_line")} | {str(c.get("what")) for c in record.get("line_changes") or [] if isinstance(c, dict)}
    replaced = [k for k in kinds if "replace" in k]
    return kinds | ({"requirement_change"} if replaced else set())


def change_notes(old: dict, new: dict, kinds: set) -> list:
    adding = bool(kinds & {"requirement_add", "requirement_change"})
    dropping = bool(kinds & {"requirement_drop", "requirement_change"})
    notes = []
    for prop, must in new.items():
        was = old.get(prop)
        if was is not None and squash(was.get("value")) != squash(must.get("value")):
            notes.append(("switching", f"the {must.get('property')} to {must.get('value')} instead of {was.get('value')}"))
        elif was is None and adding:
            notes.append(("adding", str(must.get("value"))))
    notes += [("no longer requiring", f"{m.get('property')} {m.get('value')}".strip()) for prop, m in old.items() if prop not in new and dropping]
    return notes


def budget_note(was, now) -> list:
    return [("budget", f"{now:.2f}")] if was is not None and now is not None and now != was else []


class RecordKeeper:

    def __init__(self, shopper: Shopper, models: Inference, clock: Clock, log: list) -> None:
        self.shopper = shopper
        self.models = models
        self.clock = clock
        self.log = log

    def _prompt(self, upto: int) -> str:
        who = self.shopper
        shown = "\n".join(f"- {line}" for line in who.lines[:upto]) or "(none yet)"
        earlier = ""
        if who.record:
            earlier = "\n\nThe record before their latest line: " + dumps({k: who.record.get(k) for k in SHOWN_BEFORE})
        return f"The shopper's request:\n{who.request}\n\nTheir lines since, in order:\n{shown}{earlier}"

    def _stand_in(self) -> dict:
        request = self.shopper.request
        amounts = [number(x) for x in PHP_AMOUNT.findall(request)]
        return {"product": " ".join(request.split()[:5]), "category": "", "budget": amounts[-1] if amounts else None,
                "musts": [], "wishes": [], "wish_chosen": "", "prefer": [], "purpose": "",
                "objective": {"property": "", "direction": "most"}, "survey": 0, "justify": [], "shortlist": [],
                "latest_line": "request", "asks_confirmation": False, "dropped": [], "searches": [request[:60]]}

    def read(self, upto=None) -> None:
        who = self.shopper
        upto = len(who.lines) if upto is None else upto
        prompt = self._prompt(upto)
        before = dict(who.record)
        answer = self.models.ask(RECORD_JOB, prompt, deadline=WRAP_AT)
        who.heard_before = min(who.heard, upto - 1) if upto > 0 else 0
        who.heard = upto
        who.current = upto - 1
        if answer is None:
            if not who.record:
                who.record = self._stand_in()
            return
        fresh = {field: entry_value(field, answer.get(field)) for field in RECORD_FIELDS}
        for step in NORMALISATION:
            step(fresh, before, who)
        who.record = fresh
        if who.current < 0:
            request = squash(who.request)
            who.request_purposes = [str(x) for x in fresh.get("purposes") or [] if squash(x) and squash(x)[:12] in request]
        self._owe_differences(before)
        summary = {"line": who.current, "latest": fresh.get("latest_line"), "changes": fresh.get("line_changes"),
                   "musts": [(m.get("property"), m.get("value")) for m in who.musts()], "budget": fresh.get("budget"),
                   "wish_chosen": fresh.get("wish_chosen"), "wishes": [(w.get("property"), w.get("value")) for w in who.wishes()],
                   "owed": len(who.owed.groups)}

    def _owe_differences(self, before: dict) -> None:
        who = self.shopper
        if not before:
            return
        record, inquiry = who.record, who.inquiry
        old, new = by_property(before), {squash(m.get("property")): m for m in who.musts()}
        kinds = line_kinds(record)
        notes = change_notes(old, new, kinds) + budget_note(number(before.get("budget")), who.budget())
        if record.get("wish_chosen") and before.get("wish_chosen") != record.get("wish_chosen"):
            inquiry.disclosed.add("priority")
        at = inquiry.answer_index
        latest = record.get("latest_line")
        replying = at is not None and at <= who.current <= at + 1
        if set(new) - set(old) and inquiry.asked and (latest == "answer" or (latest == "requirement_add" and replying)):
            inquiry.disclosed.add(inquiry.last_kind())
            inquiry.answered_at = inquiry.answered_at | {len(inquiry.asked)}
        if notes:
            who.moved = True
            answering = at is not None and who.current == at
            held_changes = any(verb != "adding" for verb, _ in notes)
            if (not answering or held_changes) and (record.get("asks_confirmation") or kinds & CHANGE_KINDS):
                who.owed.groups.append(notes)
                if who.line_now():
                    who.owed.quotes.append(who.line_now())

    def _grounded(self, kept: dict, index: int) -> bool:
        who = self.shopper
        line = who.lines[index] if index < len(who.lines) else ""
        held = {str(m.get("value")).lower() for m in kept.get("musts") or [] if isinstance(m, dict)}
        fresh = [str(m.get("value")) for m in who.musts()
                 if str(m.get("value")).lower() not in held and not any(same_value(m.get("value"), old) for old in held)]
        budget_moved = number(who.record.get("budget")) != number(kept.get("budget"))
        if not fresh and not budget_moved:
            return False
        if budget_moved and number(who.record.get("budget")) not in {amount for amount, _ in figures(line)}:
            return False
        said = word_stems(line)
        return all(word_stems(v) <= said and tokens(v) for v in fresh)

    def catch_up(self) -> bool:
        who = self.shopper
        if who.heard >= len(who.lines) or self.clock.elapsed() > WRAP_AT:
            return False
        fingerprint = dumps({k: who.record.get(k) for k in STEERING_FIELDS})
        while who.heard < len(who.lines) and self.clock.elapsed() <= WRAP_AT:
            kept = {k: who.record.get(k) for k in KEPT_ON_CHATTER}
            owed_mark, moved = len(who.owed.groups), who.moved
            index = who.heard
            self.read(upto=index + 1)
            who.heard = max(who.heard, index + 1)
            chatter = not who.record.get("line_changes") and kept.get("musts") is not None and not self._grounded(kept, index)
            if chatter:
                who.record.update(kept)
                del who.owed.groups[owed_mark:]
                who.moved = moved
        return fingerprint != dumps({k: who.record.get(k) for k in STEERING_FIELDS})

    def look_for_doubt(self) -> None:
        self._take_doubt(self.models.ask(DOUBT_JOB, f"The shopper's request:\n{self.shopper.request}", deadline=WRAP_AT))

    def _take_doubt(self, answer) -> None:
        who = self.shopper
        pair = doubt_pair(answer, who.request, unaccented(who.record.get("purpose")),
                          [m for m in who.record.get("musts") or [] if isinstance(m, dict)], who.enforced_by_code)
        if pair is None or len(who.wishes({**who.record, "wishes": pair})) < 2:
            return
        record = who.record
        record["wishes"] = pair
        sides = {squash(t.get("value")) for t in pair}
        record["musts"] = [m for m in record.get("musts") or [] if squash(m.get("value")) not in sides]
        who.had_choice = True


def doubt_pair(answer, request: str, purpose: str, held: list, enforced):
    if not answer:
        return None
    sentence = unaccented(answer.get("sentence"))
    if not sentence or sentence[:30] not in unaccented(request):
        return None
    sentences = [unaccented(s) for s in SENTENCE_BREAK.split(str(request)) if s.strip()]
    at = next((i for i, s in enumerate(sentences) if sentence[:30] in s), None)
    before = sentences[at - 1] if at else ""
    things = []
    for thing in answer.get("things") or []:
        value = unaccented(thing.get("value")) if isinstance(thing, dict) else ""
        if value and (value in sentence or (before and value in before)) and not (purpose and value in purpose) \
                and not enforced({"property": thing.get("property"), "value": thing.get("value")}):
            things.append(thing)
    if not any(unaccented(t.get("value")) in sentence for t in things):
        return None
    if len(things) == 1 and before:
        alone = unaccented(things[0].get("value"))
        for must in reversed(held):
            value = unaccented(must.get("value"))
            if value and value in before and value != alone:
                things = [{"property": must.get("property"), "value": must.get("value")}, things[0]]
                break
    if len(things) != 2:
        return None
    return [{"property": t.get("property"), "value": t.get("value")} for t in things]


class QuestionPolicy:

    def __init__(self, shopper: Shopper) -> None:
        self.shopper = shopper

    def opening(self):
        who = self.shopper
        asked = who.inquiry.asked
        disclosed = who.inquiry.disclosed
        kinds = [kind for kind, _ in asked]
        wishes = who.wishes()
        if len(wishes) == 2 and not who.record.get("wish_chosen") and "priority" not in disclosed:
            a, b = (self._wish_words(w) for w in wishes)
            if kinds.count("priority") == 0:
                return "priority", f"Which matters more to you: {a} or {b}?"
            if str(who.record.get("purpose") or "").strip() and kinds.count("purpose") == 0:
                return "purpose", f"What will you be using the {who.product()} for?"
            if kinds.count("priority") == 1 and "purpose" not in disclosed and kinds.count("purpose") == 0:
                return "priority", f"Would you prefer {a} or {b}?"
        purpose_given = bool(str(who.record.get("purpose") or "").strip())
        opened_by_purpose = "purpose" in kinds and "purpose" not in disclosed
        if (wishes or who.had_choice) and not opened_by_purpose:
            return self.use_question() if self.purposes() and self.priority_settled() else None
        if self.purposes():
            use = self.use_question()
            if use or not self.needs_left():
                return use
        two_purposes = len([p for p in who.request_purposes or [] if str(p).strip()]) >= 2
        purpose_due = kinds.count("attribute") >= 3 or wishes or who.had_choice or two_purposes
        if purpose_given and "purpose" not in disclosed and kinds.count("purpose") == 0 and purpose_due and not self.purposes():
            return "purpose", f"What will you be using the {who.product()} for?"
        kinds_after = kinds[1:]
        if two_purposes and kinds[:1] == ["purpose"] and len(kinds) <= 2 and not who.had_choice and "purpose" in disclosed \
                and "attribute" not in disclosed and kinds_after.count("attribute") == len(kinds_after):
            stated, asked_about = self._stated_properties(), self._asked_about()
            if asked_about & {"material", "colour"} & stated:
                return None
            return self._unasked(("material", "colour"), stated, asked_about)
        return None

    def _measured_dimensions(self) -> set:
        who = self.shopper
        held = {dim for m in who.musts() for dim, _ in map(measure_dimension, figures(m.get("value")))}
        goal = word_stems(f"{who.objective()[0]} {who.objective_unit()}")
        held |= {dim for dim, (word, _) in MEASURE_QUESTIONS.items() if word_stems(word) & goal}
        held |= {dim for dim, words in MEASURE_GOALS.items() if word_stems(words) & goal}
        return held

    def _stated_properties(self) -> set:
        return {w for m in self.shopper.musts() for w in word_stems(str(m.get("property") or "").replace("color", "colour"))}

    def _asked_about(self) -> set:
        who = self.shopper
        asked = set()
        for at, (kind, text) in enumerate(who.inquiry.asked):
            if kind not in ("attribute", "use"):
                continue
            words = word_stems(text.rsplit(",", 1)[-1] if kind == "use" else text)
            spoken = {w.replace("color", "colour") for w in words if len(w) >= 4 and w not in QUESTION_FILLER}
            reply = who.lines[who.inquiry.reply_at[at]] if who.inquiry.reply_at[at] < len(who.lines) else ""
            heard = {w.replace("color", "colour") for w in word_stems(reply)}
            if reply and not PRICE_WORDS.search(reply) and spoken and not spoken & heard:
                continue
            asked |= words
        return asked

    @staticmethod
    def _unasked(order, stated: set, asked_about: set):
        attribute = next((a for a in order if a not in stated and a not in asked_about), None)
        return ("attribute", f"What {attribute} does it need to be?") if attribute else None

    def priority_settled(self) -> bool:
        who = self.shopper
        return bool(who.record.get("wish_chosen")) or "priority" in who.inquiry.disclosed

    def purposes(self) -> list:
        return list(dict.fromkeys(str(p).strip() for p in self.shopper.request_purposes or [] if str(p).strip()))[:2]

    def revealed_purposes(self) -> list:
        lines = [line for line in self.shopper.lines if not PRICE_WORDS.search(line)]
        return [p for p in self.purposes()
                if any(len(content_stems(p) & content_stems(line)) >= 2 for line in lines)]

    def open_purposes(self) -> list:
        shown = self.revealed_purposes()
        return [p for p in self.purposes() if p not in shown]

    def use_question(self):
        who = self.shopper
        used = [text for kind, text in who.inquiry.asked if kind == "use"]
        waiting = [p for p in self.open_purposes() if not any(since(p) in text for text in used)]
        if not waiting or len(used) >= len(self.purposes()):
            return None
        stated = self._stated_properties() | self._asked_about()
        attribute = next((a for a in USE_ATTRIBUTES if a not in stated and not any(f" {a} " in text for text in used)),
                         USE_ATTRIBUTES[-1])
        if not any(f"{since(waiting[0])}, {OPENING_FORM}" == text for _, text in who.inquiry.asked):
            attribute = "colour"
        return "use", f"{since(waiting[0])}, what {attribute} should it be?"

    def empty_answers(self) -> int:
        who = self.shopper
        count = 0
        for at in range(len(who.inquiry.asked)):
            idx = who.inquiry.reply_at[at]
            reply = who.lines[idx] if idx < len(who.lines) else ""
            count += bool(reply) and bool(PRICE_WORDS.search(reply))
        return count

    def needs_left(self) -> bool:
        who = self.shopper
        inquiry = who.inquiry
        if self.empty_answers() >= FREE_ZONE:
            return True
        if self.purposes() and (not who.had_choice or self.priority_settled()):
            return max(len(self.revealed_purposes()), len(inquiry.answered_at)) < len(self.purposes())
        two_purposes = len([p for p in who.request_purposes or [] if str(p).strip()]) >= 2
        return "purpose" in inquiry.disclosed and not who.had_choice and two_purposes and len(inquiry.answered_at) < 2

    def _wish_words(self, wish: dict) -> str:
        prop, value = str(wish.get("property") or "").strip(), str(wish.get("value") or "").strip()
        request = self.shopper.request
        if value and re.search(r"\bbe an? " + re.escape(value) + r"\b", request, re.I):
            return f"the brand {value}"
        rest = request
        for other in self.shopper.wishes() or [wish]:
            said = str(other.get("value") or "").strip()
            if said:
                rest = re.sub(re.escape(said), " ", rest, flags=re.I)
        written = tokens(rest.replace("color", "colour"))
        if prop and {t for t in tokens(prop.replace("color", "colour")) if len(t) > 2} & written:
            return f"the {prop} {value}"
        closing = re.search(re.escape(value) + r"\s+([A-Za-z]{3,})(?=[,.;:!?—-]|$)", request, re.I) if value else None
        if closing and closing.group(1).lower() not in tokens(value):
            return f"the {value} {closing.group(1)}"
        return f"the {prop} {value}" if prop else value

    def repeated(self, found) -> bool:
        return bool(found) and any(found[1] == text for _, text in self.shopper.inquiry.asked)

    def next_late(self, pages: list):
        found = self.opening()
        found = None if self.repeated(found) else found
        found = found or self.from_shelf(pages)
        if self.repeated(found):
            return None
        if found:
            return found
        who = self.shopper
        if self.purposes():
            return None
        kinds = who.inquiry.kinds()
        deferred_purpose = not who.inquiry.disclosed and "purpose" not in kinds and str(who.record.get("purpose") or "").strip()             and not (who.wishes() or who.had_choice) and sum(1 for kind in kinds if kind in ("attribute", "purpose")) < 4
        return ("purpose", f"What will you be using the {who.product()} for?") if deferred_purpose else None

    def from_shelf(self, pages: list):
        found = self._from_shelf(pages)
        open_ones = self.open_purposes() if found and self.purposes() else []
        if not open_ones:
            return found
        asked = [text for _, text in self.shopper.inquiry.asked]
        purpose = min(open_ones, key=lambda p: sum(since(p) in text for text in asked))
        kind, text = found
        if not any(since(purpose) in t for t in asked):
            return kind, f"{since(purpose)}, {OPENING_FORM}"
        text = should_form(text)
        return kind, f"{since(purpose)}, {text[:1].lower()}{text[1:]}"

    def _from_shelf(self, pages: list):
        who = self.shopper
        inquiry = who.inquiry
        kinds = inquiry.kinds()
        asked_about, stated = self._asked_about(), self._stated_properties()
        purpose_given = bool(str(who.record.get("purpose") or "").strip())
        by_use = bool(self.purposes()) and (not (who.wishes() or who.had_choice) or self.priority_settled())
        if (not by_use and "purpose" not in kinds and purpose_given and (who.wishes() or who.had_choice)) \
                or (inquiry.disclosed & {"purpose", "attribute", "use"} and not self.needs_left()):
            return None
        attributes = kinds.count("attribute")
        second_need = "purpose" in inquiry.disclosed and not by_use
        if by_use:
            if attributes >= USE_ATTRIBUTE_LIMIT or len(kinds) >= USE_QUESTION_LIMIT:
                return None
        elif attributes >= USE_ATTRIBUTE_LIMIT or sum(1 for kind in kinds if kind in ("attribute", "purpose")) >= USE_QUESTION_LIMIT \
                or (attributes >= 3 and "purpose" not in kinds and purpose_given) or (second_need and attributes >= 3):
            return None
        product = word_stems(who.product()) | word_stems(who.category())
        heads = word_stems((label_words(who.product()) or [""])[-1]) | word_stems((label_words(who.category()) or [""])[-1])
        profile = ShelfProfile(pages, product, stated)
        held = {w for m in who.musts() for w in word_stems(str(m.get("property") or ""))} - {"type", "of"}

        def item_named(name) -> bool:
            part = set(name.split()) - {"type"}
            return bool(part) and part <= product and bool(part & heads)

        scores = {}
        for name, count in profile.usage.items():
            if len(profile.values[name]) < 2 or not (set(name.split()) - {"type"}) - asked_about \
                    or (name == "material" and "material" in stated):
                continue
            kind_label = kind_of_item(name)
            if second_need and (not ("type" in name.split() and kind_label) or (set(name.split()) - {"type"}) & held):
                continue
            if name != "material" and not kind_label and profile.lists[name] * 2 >= count:
                continue
            scores[name] = count / profile.size + (KIND_BONUS if kind_label else 0) \
                + (ITEM_BONUS if set(name.split()) & product - {"type"} else 0) + (MATERIAL_BONUS if name == "material" else 0)
        measured = self._measured_dimensions()
        for dim, count in profile.dims.items():
            word = MEASURE_QUESTIONS[dim][0]
            if len(profile.dim_values[dim]) < 2 or dim in measured or word_stems(word) & asked_about:
                continue
            scores["#" + dim] = count / profile.size + MEASURE_BONUS
        colour_open = "colour" not in asked_about | stated and not second_need
        if colour_open and profile.pages:
            share = profile.coloured / profile.size
            scores["colour"] = share + (10.0 if share >= COLOUR_SHARE and profile.coloured >= 2 else COLOUR_FLOOR)
        if not scores:
            if second_need:
                return None
            if colour_open:
                return "attribute", "What colour does it need to be?"
            return ("attribute", "What material does it need to be?") if "material" not in asked_about | stated else None
        best = max(scores, key=lambda name: (scores[name], name))
        if best.startswith("#"):
            return "attribute", MEASURE_QUESTIONS[best[1:]][1]
        if best in ("colour", "material"):
            return "attribute", f"What {best} does it need to be?"
        if not (kind_of_item(best) and "type" in best.split()):
            return "attribute", f"What {best} does it need to have?"
        noun = label_words(who.product()) if who.product() != "item" else []
        if noun and item_named(best) and "type" not in stated:
            part = [w for w in best.split() if w != "type"]
            if part and set(part) <= set(noun) and noun[-1] in part:
                return "attribute", f"What {' '.join(part)} type does it need to be?"
            return "attribute", f"What {' '.join(noun)} type does it need to be?"
        return "attribute", f"What {' '.join(w for w in best.split() if w != 'type')} type does it need to be?"


KIND_BONUS, ITEM_BONUS, MATERIAL_BONUS = 0.4, 0.4, 0.2
COLOUR_SHARE = 0.17
COLOUR_FLOOR = 1.5
USE_ATTRIBUTES = ("colour", "material", "type")
OPENING_FORM = "what colour should it be?"
COLOUR_KEY_STEMS = frozenset({"colour", "color", "family"})
DESCRIPTIVE_LABEL = re.compile(r"descri|highlight|detail|note|about|overview", re.I)
QUESTION_FILLER = frozenset({"what", "which", "does", "need", "have", "should", "since", "that", "this", "with"})


def measurable_values(facts: dict) -> list:
    return [str(v) for label, v in facts.items() if not DESCRIPTIVE_LABEL.search(str(label))]
OPTION_BREAK = re.compile(r"\s*[/,;|]\s*")
FIGURE_BAND = re.compile(r"\d\s*(?:-|~|to)\s*\d")
SHADE_BREAK = re.compile(r"\s*/\s*")
MEASURE_BONUS = 1.0
MEASURE_QUESTIONS = {"weight": ("weight", "What weight does it need to be?"), "volume": ("volume", "What volume does it need to be?"),
                     "count": ("pieces", "How many pieces does it need to have?"),
                     "voltage": ("voltage", "What voltage does it need to be?"), "wattage": ("wattage", "What wattage does it need to have?")}
MEASURE_GOALS = {"weight": "weight heavy heaviest g kg", "volume": "volume capacity ml litre liter l",
                 "count": "pieces piece pcs pc count pack", "voltage": "voltage volt v", "wattage": "power watt wattage w"}
USE_ATTRIBUTE_LIMIT, USE_QUESTION_LIMIT = 10, 12
FREE_ZONE = 5
ADD_RESERVE = 12
PIECE_GOAL = frozenset({"piece", "pc", "pcs", "count"})
PRICE_WORDS = re.compile(r"\b(?:php|pesos?)\b|\d+\.\d\d", re.I)
PURPOSE_SUBJECT = re.compile(r"^(?:(?:and|also|mainly|so|but)\s+)*(?:(?:it|this|that|these|they|the\s+[\w'’-]+(?:\s+[\w'’-]+)?)"
                             r"(?:[’']s|[’']re|\s+is|\s+are|\s+will\s+be|\s+would\s+be)"
                             r"|(?:i|we)(?:[’']ll|\s+will|[’']m|\s+am|\s+are)\s+(?:be\s+)?using\s+(?:it|this|them))\s+", re.I)
PURPOSE_LEAD = re.compile(r"^(?:(?:meant|intended|supposed|going|needed|used|bought|mainly|also|really|being|purely|just)\s+)*"
                          r"(?:to\s+be\s+)?(?:(?:for|as)\s+)?", re.I)
PERSON_SWAP = ((r"\bI[’']m\b", "you're"), (r"\bI am\b", "you are"), (r"\bI[’']ve\b", "you've"), (r"\bI[’']ll\b", "you'll"),
               (r"\bI[’']d\b", "you'd"), (r"\bmyself\b", "yourself"), (r"\bmine\b", "yours"), (r"\bmy\b", "your"),
               (r"\bme\b", "you"), (r"\bI\b", "you"), (r"\bour\b", "your"), (r"\bours\b", "yours"), (r"\bwe\b", "you"),
               (r"\bus\b", "you"))


def measure_dimension(figure):
    amount, unit = figure
    if amount is None:
        return None, None
    if unit_word(unit) == "pc":
        return "count", amount
    letters = unit_letters(unit)
    if letters in ("v", "volt", "volts"):
        return "voltage", amount
    if letters in ("w", "watt", "watts"):
        return "wattage", amount
    known = metric(amount, unit)
    if known and known[0] in ("w", "v"):
        return ("weight" if known[0] == "w" else "volume"), round(known[1], 3)
    return None, None


def since(purpose: str) -> str:
    return addressed(purpose)


def should_form(question: str) -> str:
    for tail, form in (("does it need to be?", "should it be?"), ("does it need to have?", "should it have?")):
        if question.endswith(tail):
            return question[:-len(tail)] + form
    return question


def content_stems(text) -> set:
    return {w for w in word_stems(text) if len(w) >= 4}


def addressed(purpose: str) -> str:
    text = PURPOSE_LEAD.sub("", PURPOSE_SUBJECT.sub("", " ".join(str(purpose).split()).rstrip(" .!;,")))
    for pattern, swap in PERSON_SWAP:
        text = re.sub(pattern, swap, text)
    if re.match(r"to\s+\w", text, re.I):
        return "To " + text[3:].lstrip()
    return "For " + (text[:1].lower() + text[1:] if text[:2] != text[:2].upper() else text)
BOOKKEEPING = frozenset({"brand", "model", "condition", "warranty", "pack", "packaging", "shipping", "delivery", "description",
                         "short", "unit", "hb", "series", "origin", "country", "place", "policy", "period", "dangerous",
                         "text", "align", "indent", "margin", "sku", "code"})
LETTERED = re.compile(r"[A-Za-z]{3,}")


def kind_of_item(name: str) -> bool:
    return bool(set(name.split()) & {"type", "form", "make", "surface"}) and name != "type"


def lettered_option(options) -> bool:
    text = str(options or "").strip()
    return bool(text) and not HAS_DIGIT.search(text) and bool(LETTERED.search(text))


class ShelfProfile:

    def __init__(self, pages: list, product: set, stated: set) -> None:
        own = stated - product - {"type", "of"}
        self.usage, self.values, self.lists = {}, {}, {}
        self.dims, self.dim_values = {}, {}
        self.pages = self.coloured = 0
        for page in pages:
            self.pages += 1
            facts = page.get("facts") or {}
            texts = [str(v.get("options") or "") for v in page.get("variants") or [] if isinstance(v, dict)] + [str(page.get("title") or "")]                 + [str(v) for k, v in facts.items() if not DESCRIPTIVE_LABEL.search(str(k))]
            found = {(dim, amount) for text in texts for dim, amount in map(measure_dimension, figures(text)) if dim}
            for dim in {dim for dim, _ in found}:
                self.dims[dim] = self.dims.get(dim, 0) + 1
            for dim, amount in found:
                self.dim_values.setdefault(dim, set()).add(amount)
            if any(lettered_option(v.get("options")) for v in page.get("variants") or [] if isinstance(v, dict)) \
                    or any("colour" in label_stems(str(k).replace("color", "colour")) and str(v).strip() for k, v in facts.items()):
                self.coloured += 1
            for label, value in facts.items():
                spelled = str(label).replace("color", "colour")
                words = word_stems(spelled.replace("_", " ")) - {"of", "fa"}
                core = words - product - {"type"}
                if not words or words & FRAME_WORDS or (core and core <= own) or HAS_DIGIT.search(str(label)) \
                        or words & BOOKKEEPING or "colour" in words:
                    continue
                name = " ".join(dict.fromkeys(w for w in label_words(spelled) if w in words))
                if "material" in name.split():
                    name = "material"
                self.usage[name] = self.usage.get(name, 0) + 1
                self.values.setdefault(name, set()).add(squash(value))
                self.lists[name] = self.lists.get(name, 0) + ("," in str(value))
        self.size = max(1, self.pages)


FUNCTION_WORDS = frozenset({"and", "the", "for", "with", "from", "other"})
DIGIT_THEN_LETTER = re.compile(r"(\d)\s*([^\W\d_])")
DIGIT_THEN_WORD = re.compile(r"(\d)\s*([^\W\d_]{2,})")
DIGIT_SPACE_WORD = re.compile(r"(\d)\s+([^\W\d_]{2,})")
COUNT_GLUED = re.compile(r"(\d)\s+(pcs|pc|pieces|piece)\b", re.I)
COUNT_SPACED = re.compile(r"(\d)\s*(pcs|pc|pieces|piece)\b", re.I)


VALUE_LIST = re.compile(r"(\d+(?:\.\d+)?(?:\s*/\s*\d+(?:\.\d+)?)+)\s*([a-z]*)", re.I)
SELLER_COUNT = re.compile(r"(\d+)\s*(pcs|pc|pieces|piece|pack|count)\b", re.I)


def interleave(sources: list) -> list:
    out = []
    for depth in range(max((len(s) for s in sources), default=0)):
        out += [s[depth] for s in sources if depth < len(s)]
    return out


def search_call(query: str) -> tuple:
    return "search", {"query": query, "in_stock": True, "k": 10}


WIDE_FORMS = (("values", "noun"), ("noun", "values"), ("spelled", "lead_noun"), ("values", "noun_word"))


def expand(forms, vocabulary: dict) -> list:
    out = []
    for form in forms:
        combos = [[]]
        for slot in form:
            combos = [combo + [entry] for combo in combos for entry in vocabulary[slot]]
        out += [" ".join(combo) for combo in combos]
    return out


def title_usage(titles, words_of) -> dict:
    usage = {}
    for title in titles:
        for word in words_of(title):
            usage[word] = usage.get(word, 0) + 1
    return usage


class ShelfScore(tuple):
    written = property(lambda self: self[0])
    on_phrase = property(lambda self: self[1])
    cover = property(lambda self: self[2])
    verbatim = property(lambda self: self[3])
    ratio = property(lambda self: self[4])
    seen = property(lambda self: self[6])


class ShelfTerms:

    def __init__(self, wanted: set, shelf_words: set, joined: str, request: str, request_words: set) -> None:
        self.wanted, self.shelf_words, self.joined, self.request, self.request_words = wanted, shelf_words, joined, request, request_words

    @classmethod
    def of(cls, who):
        recorded = who.record.get("category")
        shelf_words = word_stems(recorded)
        return cls(word_stems(who.product()) | shelf_words, shelf_words,
                   NON_ALNUM.sub("", squash(who.product()) + squash(recorded)), squash(who.request), word_stems(who.request))

    def score(self, label: str, depth: int, previous) -> ShelfScore:
        have = word_stems(label)
        shared = len(self.wanted & have)
        cover = shared / max(1, len(self.wanted))
        letters = NON_ALNUM.sub("", squash(label))
        if letters and letters in self.joined:
            cover = max(cover, 1.0)
        on_phrase = round(len(self.shelf_words & have) / max(1, len(self.shelf_words)), 3) if self.shelf_words else 0.0
        return ShelfScore((len(have) if have and have <= self.request_words else 0, on_phrase, round(cover, 3),
                           len(have) >= 2 and squash(label) in self.request, shared / max(1, len(have)), depth,
                           previous.seen + 1 if previous else 1))

    def adopts(self, label: str, score: ShelfScore, filtered: int) -> bool:
        phrase = score.written >= 2 or (bool(self.shelf_words) and word_stems(label) <= self.shelf_words and score.on_phrase >= 0.5)
        exact = score.cover >= 1.0 and score.ratio >= 1.0
        return exact or phrase or (score.verbatim and score.cover >= 1.0) or (filtered < 3 and score.cover >= 0.5)


class Scout:

    def __init__(self, shopper: Shopper, catalog: Catalog, store: StoreSession, log: list) -> None:
        self.shopper = shopper
        self.catalog = catalog
        self.store = store
        self.log = log

    def _values(self, limit=None) -> list:
        found = [v for v in (str(m.get("words") or m.get("value") or "").strip() for m in self.shopper.musts()) if v]
        return found if limit is None else found[:limit]

    def _nouns(self) -> list:
        who = self.shopper
        return [n for n in dict.fromkeys([who.product(), who.category()]) if n and n != "item"]

    def spellings(self) -> list:
        out = []
        for m in self.shopper.musts():
            for spelling in [m.get("words"), m.get("value")] + list(m.get("also") or []):
                spelling = str(spelling or "").strip()
                if spelling:
                    out += [spelling, DIGIT_THEN_LETTER.sub(r"\1 \2", spelling)]
        return list(dict.fromkeys(out))

    def hits(self, text) -> int:
        present = tokens(text)
        count = 0
        for m in self.shopper.musts():
            signal = {w for spelling in [m.get("value"), m.get("words")] + list(m.get("also") or [])
                      for w in tokens(spelling) if len(w) >= 4 or any(ch.isdigit() for ch in w)}
            wanted = {(amount, unit[:1]) for amount, unit in figure_of(m.get("value"))}
            if signal & present:
                count += 1
            elif wanted and wanted & {(amount, squash(unit)[:1]) for amount, unit in figures(text) if unit}:
                count += 1
        return count

    def on_shelf(self, pid: str) -> bool:
        shelf = self.shopper.category()
        if not shelf:
            return True
        seen = self.catalog.pages.get(pid) or self.catalog.rows.get(pid) or {}
        return any(same_shelf(shelf, label) for label in seen.get("category_path") or [])

    def shelf_rows(self) -> list:
        catalog = self.catalog
        return [catalog.rows[pid] for pid in catalog.discovered if catalog.from_filter(pid)] + \
               [catalog.pages[pid] for pid in catalog.opened if self.on_shelf(pid)]

    def learn_shelf(self) -> None:
        who, catalog = self.shopper, self.catalog
        if who.shelf_label or not catalog.rows:
            return
        terms = ShelfTerms.of(who)
        scores = {}
        for seen in catalog.all_seen():
            for depth, label in enumerate(str(x) for x in seen.get("category_path") or [] if str(x).strip()):
                scores[label] = terms.score(label, depth, scores.get(label))
        if not scores:
            return
        label, score = max(scores.items(), key=lambda item: item[1])
        filtered = sum(1 for seen in catalog.sources.values() if any(s.startswith("filter:") for s in seen))
        if terms.adopts(label, score, filtered):
            who.shelf_label = label


    def _spelling_in_use(self):
        issued = self.catalog.issued()
        return next((s for s in shelf_spellings(self.shopper.category(), 4) if f"filter:{s}" in issued), None)

    def brand_filter(self, maker: str, budget):
        shelf = self._spelling_in_use() or self.shopper.category()
        args = {"category": shelf, "brand": maker, "in_stock": True, "k": 10}
        if budget:
            args["max_price"] = budget
        return f"filter:brand:{squash(maker)}:{squash(shelf)}:{budget}", ("filter", args)

    def _shelf_filters(self, budget) -> list:
        working = self._spelling_in_use()
        spellings = [working] if working else shelf_spellings(self.shopper.category(), 4)
        planned = []
        for spelling in spellings:
            for band in (PRICE_BANDS if working else (1.0,)):
                args = {"category": spelling, "in_stock": True, "k": 10}
                if budget:
                    args["max_price"] = round(budget * band, 2)
                planned.append((f"filter:{squash(spelling)}:{band}:{budget}", ("filter", args)))
        return planned

    def _maker_filters(self, budget):
        who, catalog = self.shopper, self.catalog
        named = [str(m.get("value")) for m in who.musts() if squash(m.get("property")) == "brand"]
        named += [str(x) for x in who.preferred()]
        first = [self.brand_filter(maker, budget) for maker in reversed(list(dict.fromkeys(n for n in named if n.strip())))]
        counts = {}
        for pid in catalog.discovered:
            brand = str((catalog.rows.get(pid) or {}).get("brand") or "").strip()
            if brand and catalog.from_filter(pid):
                counts[brand] = counts.get(brand, 0) + 1
        later = [self.brand_filter(maker, budget) for maker in sorted(counts, key=lambda b: -counts[b])[:6]]
        return first, later

    def combined_queries(self) -> list:
        who = self.shopper
        product, values = who.product(), self._values()
        if not values:
            return []
        phrasings = [values]
        words_only = [v for v in values if not HAS_DIGIT.search(v)]
        if words_only and len(words_only) < len(values):
            phrasings.append(words_only)
        written = [v for v in (str(m.get("value") or "").strip() for m in who.musts()) if v]
        if any(HAS_DIGIT.search(v) for v in written):
            phrasings.append([DIGIT_THEN_WORD.sub(r"\1 \2", v) for v in written])
            phrasings.append([DIGIT_SPACE_WORD.sub(r"\1\2", v) for v in written])
        queries = [" ".join([product] + p) for p in phrasings]
        valued = [m for m in who.musts() if str(m.get("words") or m.get("value") or "").strip()]
        seller = [str(m.get("words") or m.get("value")).strip() for m in valued]
        for at, m in enumerate(valued):
            if not HAS_DIGIT.search(str(m.get("value") or "")):
                names = [a for a in (str(x).strip() for x in m.get("also") or [] if str(x or "").strip()) if not HAS_DIGIT.search(a)]
                queries += [" ".join([product, name] + seller[:at] + seller[at + 1:]).strip() for name in names[:2]]
        return list(dict.fromkeys(queries))

    def _ranked_shelf_rows(self) -> list:
        catalog = self.catalog
        rows = [catalog.rows[pid] for pid in catalog.discovered if catalog.from_filter(pid) or self.on_shelf(pid)]
        return sorted(rows, key=lambda r: -self.hits(r.get("title")))

    def wide_queries(self) -> list:
        values = self._values(3)
        if not values:
            return []
        both = " ".join(values)
        nouns = self._nouns()
        vocabulary = {"values": [both], "noun": nouns, "lead_noun": nouns[:1],
                      "spelled": [s for v in values for s in dict.fromkeys([v, COUNT_GLUED.sub(r"\1\2", v), COUNT_SPACED.sub(r"\1 pieces", v)])],
                      "noun_word": list(dict.fromkeys([w for n in nouns for w in WORD.findall(n.lower()) if len(w) >= 3][:4]))}
        rows = self._ranked_shelf_rows()
        planned = self.catalog.planned
        titles = [" ".join(WORD.findall(str(row.get("title") or ""))[:9]) for row in rows]
        echoes = [q for q in (f"{both} {t}".strip() for t in titles if t) if search_mark(q) not in planned][:4]
        skip = tokens(self.shopper.product()) | tokens(self.shopper.category()) | tokens(both)
        usage = title_usage((row.get("title") for row in rows[:12]),
                            lambda t: [w for w in dict.fromkeys(x.lower() for x in WORD.findall(str(t or "")))
                                       if len(w) >= 3 and not w.isdigit() and w not in skip])
        mined = [q for q in (f"{w} {both}" for w in sorted(usage, key=lambda w: -usage[w])) if search_mark(q) not in planned][:10]
        return expand(WIDE_FORMS, vocabulary) + echoes + mined

    def shelf_phrases(self, limit: int = 4) -> list:
        catalog = self.catalog
        titles = [str((catalog.rows.get(pid) or {}).get("title") or "") for pid in catalog.discovered if catalog.from_filter(pid)]
        titles += [str(page.get("title") or "") for pid, page in catalog.pages.items() if self.on_shelf(pid)]
        skip = FUNCTION_WORDS | {w for m in self.shopper.musts()
                                 for spelling in [m.get("value"), m.get("words")] + list(m.get("also") or []) for w in tokens(spelling)}

        def pairs(title) -> set:
            words = [w.lower() for w in WORD.findall(title)]
            return {f"{a} {b}" for a, b in zip(words, words[1:])
                    if len(a) >= 3 and len(b) >= 3 and a != b and not HAS_DIGIT.search(a + b) and not {a, b} & skip}

        usage = title_usage(dict.fromkeys(squash(t) for t in titles if str(t).strip()), pairs)
        return sorted((p for p, n in usage.items() if n >= 2), key=lambda p: (-usage[p], p))[:limit]

    def phrase_queries(self) -> list:
        values = self._values(3)
        if not values:
            return []
        forms = list(dict.fromkeys([" ".join(values), " ".join(DIGIT_THEN_WORD.sub(r"\1 \2", v) for v in values)]))
        queries = [f"{form} {phrase}" for phrase in self.shelf_phrases() for form in forms]
        if len(forms) > 1:
            words = [w for n in self._nouns() for w in WORD.findall(n.lower()) if len(w) >= 3 and w not in FUNCTION_WORDS][:4]
            queries += expand((("spaced", "word"),), {"spaced": forms[1:], "word": list(dict.fromkeys(words))})
        return queries

    def mined_queries(self, limit: int = 4) -> list:
        who, catalog = self.shopper, self.catalog
        shelf = self.shelf_rows()
        if len(shelf) < 5:
            return []
        on = {id(r) for r in shelf}
        rest = [catalog.rows[pid] for pid in catalog.discovered if id(catalog.rows[pid]) not in on and not self.on_shelf(pid)]
        skip = tokens(who.product()) | tokens(who.category()) | {w for m in who.musts() for w in tokens(m.get("value"))}

        def stems(title) -> list:
            return list(dict.fromkeys(singular_of(w) for w in LONG_WORD.findall(squash(title))))

        here = {w: n / len(shelf) for w, n in title_usage((r.get("title") for r in shelf), stems).items()}
        there = {w: n / len(rest) for w, n in title_usage((r.get("title") for r in rest), stems).items()} if len(rest) >= 5 else {}
        lift = {w: s - there.get(w, 0.0) for w, s in here.items()
                if w not in skip and s * len(shelf) >= 2 and s > there.get(w, 0.0) + 0.1}
        prefix = " ".join(str(m.get("words") or m.get("value")) for m in who.musts()[:3])
        return [f"{prefix} {w}".strip() for w in sorted(lift, key=lambda w: -lift[w])[:limit]]

    def _search_plan(self, extra) -> list:
        who = self.shopper
        product = who.product()
        combined = self.combined_queries()
        sources = [list(extra or []), combined, self.phrase_queries(), self.wide_queries(), self.mined_queries(12),
                   [str(q) for q in who.record.get("searches") or []], [f"{w} {product}" for w in self.spellings()[:4]], [product]]
        budget_tag = f":{who.budget()}"
        plan = []
        for query in (" ".join(str(q).split())[:80] for source in sources for q in source):
            if query:
                plan.append((search_mark(query) + (budget_tag if query in combined else ""), search_call(query)))
        return plan


    def discovery(self, extra=None, limit=None) -> list:
        self.learn_shelf()
        budget = self.shopper.budget()
        first, later = self._maker_filters(budget)
        plan = first + self._shelf_filters(budget) + later + self._search_plan(extra) + self.coverage(budget)
        cap = limit or self.store.per_turn
        chosen, marks = [], []
        for mark, call in plan:
            if mark in self.catalog.planned or mark in marks:
                continue
            if len(chosen) >= cap:
                break
            if call[0] == "filter" and self.catalog.filter_answered(call[1]):
                self.catalog.planned.add(mark)
                continue
            marks.append(mark)
            chosen.append(call)
        self.catalog.planned.update(marks)
        return chosen

    def coverage(self, budget) -> list:
        shelf = [pid for pid in self.catalog.discovered if self.catalog.from_filter(pid) or self.on_shelf(pid)]
        sources = [self._variant_probes(shelf), self._maker_snowball(shelf, budget), self._need_searches(), self._title_phrases(shelf)]
        return interleave([s for s in sources if s is not None])

    def _variant_probes(self, shelf: list) -> list:
        catalog, who = self.catalog, self.shopper
        values = self._values()
        value_words = {w for v in values for w in tokens(v) if len(w) >= 3 or HAS_DIGIT.search(w)}
        unit = who.objective_unit() if who.objective()[1] != "least" else ""
        largest = self._largest_amounts(shelf, unit)[:1] if unit else []
        visible = list(dict.fromkeys([pid for pid in catalog.discovered if catalog.from_filter(pid)]
                                     + [pid for pid in catalog.opened if self.on_shelf(pid)]))
        listings, families = [], set()
        for at, pid in enumerate(visible):
            seen = catalog.pages.get(pid) or catalog.rows.get(pid) or {}
            family = str(seen.get("sku") or (catalog.rows.get(pid) or {}).get("sku") or pid).rsplit("-", 1)[0]
            if family not in families:
                families.add(family)
                title = str(seen.get("title") or "")
                listings.append((-len(tokens(title) & value_words), at, title))
        queries = []
        for _, _, title in sorted(listings)[:12]:
            head = " ".join(WORD.findall(title)[:8])
            wanted = list(values) + [max(m.group(1).split("/"), key=lambda x: float(x.strip())).strip() + (m.group(2) or "")
                                     for m in VALUE_LIST.finditer(title)] + largest
            queries += [f"{head} {v}" for v in list(dict.fromkeys(w for w in wanted if w))[:3]]
        return [(search_mark(q), search_call(q)) for q in dict.fromkeys(queries)]

    def _largest_amounts(self, shelf: list, unit: str) -> list:
        pattern = re.compile(r"(\d+(?:\.\d+)?)\s*" + re.escape(unit) + r"(?![a-z])", re.I)
        found = {}
        for pid in shelf:
            for hit in pattern.finditer(str((self.catalog.rows.get(pid) or {}).get("title") or "")):
                found[float(hit.group(1))] = hit.group(1) + unit
        return [found[x] for x in sorted(found, reverse=True)]

    def _maker_snowball(self, shelf: list, budget):
        if not self.shopper.category():
            return None
        makers = [str((self.catalog.rows.get(pid) or {}).get("brand") or "").strip() for pid in reversed(shelf)]
        return [self.brand_filter(m, budget) for m in dict.fromkeys(m for m in makers if m)]

    def _need_searches(self):
        product = self.shopper.product()
        if product == "item":
            return None
        values = self._values()
        queries = []
        for v in values:
            queries.append(f"{v} {product}")
            count = SELLER_COUNT.search(v)
            if count:
                queries += [f"{count.group(1)} pcs {product}", f"{count.group(1)}pcs {product}", f"{count.group(1)} pieces {product}"]
        queries += [f"{a} {b} {product}" for at, a in enumerate(values) for b in values[at + 1:]]
        goal = word_stems(f"{self.shopper.objective()[0]} {self.shopper.objective_unit()}")
        if goal & PIECE_GOAL:
            head = ([w for w in WORD.findall(product.lower()) if len(w) >= 3] or [product])[-1]
            words = [v for v in values if not HAS_DIGIT.search(v)]
            queries = [" ".join(words + [head, "pcs"]), " ".join(words[:1] + [head, "pcs"])] + queries
        return [(search_mark(q), search_call(q)) for q in dict.fromkeys(queries)]

    def _title_phrases(self, shelf: list) -> list:
        product = self.shopper.product()
        wanted = {w for v in self._values() for w in tokens(v) if len(w) >= 3 or HAS_DIGIT.search(w)}
        noun = [w for w in WORD.findall(product.lower()) if len(w) >= 3][-1:] if product != "item" else []
        counts, first = {}, {}
        for at, pid in enumerate(shelf):
            words = [w.lower() for w in WORD.findall(str((self.catalog.rows.get(pid) or {}).get("title") or ""))]
            for place, (a, b) in enumerate(dict.fromkeys(zip(words, words[1:]))):
                if a == b or {a, b} & FUNCTION_WORDS or any(len(w) < 3 and not HAS_DIGIT.search(w) for w in (a, b)):
                    continue
                counts[(a, b)] = counts.get((a, b), 0) + 1
                first.setdefault((a, b), (at, place))
        ranked = sorted(counts, key=lambda p: (-bool(set(p) & wanted), -bool(HAS_DIGIT.search(p[0] + p[1])), -counts[p],
                                               -first[p][0], first[p][1], p))
        queries = [" ".join([a, b] + [n for n in noun if n not in (a, b)]) for a, b in ranked[:40]]
        return [(search_mark(q), search_call(q)) for q in queries]

    def openings(self, limit: int = OPEN_PER_TURN) -> list:
        catalog = self.catalog
        budget = self.shopper.budget()

        wanted = set().union(*[word_stems(v) for v in self._values() if not HAS_DIGIT.search(v)] or [set()])

        def top_hit(pid: str) -> bool:
            return bool(wanted) and any(source.startswith("search:") and at < 3 and wanted <= word_stems(source[7:])
                                        for source, at in catalog.positions.get(pid, {}).items())

        def rank(pid: str):
            shown = self.hits((catalog.rows.get(pid) or {}).get("title"))
            shelf = catalog.from_filter(pid) or top_hit(pid)
            return (0 if shown and shelf else 1 if shelf else 2 if shown else 3, -shown, -len(catalog.sources.get(pid, [])))

        pending = [pid for pid in catalog.discovered if pid not in catalog.pages
                   and catalog.rows[pid].get("in_stock") is not False and not over_budget(catalog.rows[pid].get("price"), budget)]
        if self.shopper.shortlist():
            named = {k.split("::")[0] for k in self.shopper.shortlist()}
            pending = [pid for pid in named if pid not in catalog.pages] + [pid for pid in pending if pid in named]
        return compare_calls(sorted(dict.fromkeys(pending), key=rank)[:limit])

    def sibling_searches(self, keys: list, rare=()) -> list:
        who, catalog = self.shopper, self.catalog
        queries = []
        prefix = " ".join(str(m.get("words") or m.get("value")) for m in who.musts()[:2])
        for key in keys:
            words = WORD.findall(catalog.title_of(pid_of(key)))
            if words:
                queries += [" ".join(words[:9]), f"{prefix} {' '.join(words[:6])}".strip()]
        queries += self._larger_sizes(keys)
        queries += self._rare_word_queries([k for k in keys if k in catalog.lost or k in rare])
        makers = []
        for key in keys:
            page = catalog.page_of(pid_of(key))
            words = WORD.findall(str(page.get("title") or ""))
            option_words = [w for w in LETTER_WORD.findall(catalog.variant(key).options) if len(w) > 1]
            if option_words:
                queries.append(f"{' '.join(option_words[:3])} {' '.join(words[:6])}".strip())
            if page.get("brand"):
                makers.append(str(page["brand"]))
        calls = [search_call(q) for q in dict.fromkeys(queries) if search_mark(q) not in catalog.planned]
        catalog.planned.update(search_mark(q) for q in queries)
        for maker in dict.fromkeys(makers):
            mark, call = self.brand_filter(maker, who.budget())
            if who.category() and mark not in catalog.planned:
                catalog.planned.add(mark)
                calls.append(call)
        return calls

    def _larger_sizes(self, keys: list) -> list:
        who, catalog = self.shopper, self.catalog
        goal = who.objective_unit()
        if not goal or who.objective()[1] == "least":
            return []
        dim = (metric(1.0, goal) or (None,))[0]

        def fits(amount, unit) -> bool:
            found = metric(amount, unit)
            return unit_word(unit) == goal or bool(dim and found and found[0] == dim)

        def size(amount, unit) -> float:
            found = metric(amount, unit)
            return found[1] if found else amount

        seen = {}
        for page in catalog.pages.values():
            for entry in page.get("variants") or []:
                for amount, unit in figures(str(entry.get("options") or "")):
                    if unit and fits(amount, unit):
                        seen.setdefault(size(amount, unit), f"{amount:g}{squash(unit)}")
        words_only = [str(m.get("words") or m.get("value")) for m in who.musts() if not HAS_DIGIT.search(str(m.get("value") or ""))][:2]
        out = []
        for key in keys[:2]:
            mine = [size(amount, unit) for amount, unit in figures(catalog.variant(key).options) if unit and fits(amount, unit)]
            if not mine:
                continue
            head = " ".join(WORD.findall(catalog.title_of(pid_of(key)))[:5])
            for s in sorted(s for s in seen if s > max(mine))[-3:]:
                out.append(" ".join(x for x in [head] + words_only + [seen[s]] if x))
        return out

    def _rare_word_queries(self, lost: list) -> list:
        if not lost:
            return []
        catalog = self.catalog
        frequency = title_usage((seen.get("title") for seen in catalog.all_seen()),
                                lambda title: {x.lower() for x in WORD.findall(str(title or ""))})
        noun = [w for w in WORD.findall(self.shopper.product()) if len(w) >= 3][-1:]
        noun_low = {n.lower() for n in noun}
        out = []
        for words in ([w for w in dict.fromkeys(WORD.findall(catalog.title_of(pid_of(key))))
                       if len(w) >= 3 and not w.isdigit() and w.lower() not in noun_low] for key in lost):
            if words:
                at = min(range(len(words)), key=lambda i: frequency.get(words[i].lower(), 0))
                out += [" ".join(words[at:at + 1] + noun)] + ([" ".join(words[at:at + 2])] if at + 1 < len(words) else [])
        return out

    def sibling_opens(self, keys: list, stems: set) -> list:
        catalog = self.catalog
        known = [(tokens(catalog.title_of(pid_of(k))), number(catalog.state_of(k)[1])) for k in keys if k]

        def relisting(row: dict) -> bool:
            words, price = tokens(row.get("title")), number(row.get("price"))
            return any(words and t and len(words & t) >= 0.8 * len(words | t) and price and p and abs(price - p) <= 0.01 * p
                       for t, p in known)

        budget = self.shopper.budget()
        pids = [pid for pid in catalog.discovered if pid not in catalog.pages
                and (str(catalog.rows[pid].get("sku", "")).rsplit("-", 1)[0] in stems or relisting(catalog.rows[pid]))
                and not over_budget(catalog.rows[pid].get("price"), budget)]
        return compare_calls(pids[:OPEN_PER_TURN])


OPTION_SPLIT = re.compile(r"[\s/,;()\[\]+|*:【】（），]+|(?<!\d)\.|\.(?!\d)")
COLOUR_SPLIT = re.compile(r"[\s/,;()\[\]|【】（），]+")
COLOUR_GLUE = re.compile(r"[-:+*]")
VALUE_SPLIT = re.compile(r"[/,;|]")
SLASHED_FIGURES = re.compile(r"\d\s*/\s*\d")
DIMENSION_HINT = re.compile(r"\d\s*[*x×]\s*\d")
DIMENSION_LAST = re.compile(r"\d+(?:\.\d+)?(?:\s*[*x×]\s*\d+(?:\.\d+)?)*\s*[*x×]\s*(\d+(?:\.\d+)?)\s*[a-z]")
DIMENSION_SIGN = re.compile(r"\s*[*x×]\s*")
TITLE_VALUE_LIST = re.compile(r"\d+(?:\.\d+)?(?:\s*/\s*\d+(?:\.\d+)?)+\s*[a-z]+")
UNDECIDED = object()


def labelled_amount(label, value):
    suffix = LABEL_UNIT.fullmatch(str(label).lower())
    return suffix.group(1) if suffix and BARE_NUMBER.fullmatch(str(value).strip()) else None


def last_stem(text) -> str:
    words = [singular_of(w) for w in WORD.findall(squash(text))]
    return words[-1] if words else ""


def label_names(label, prop: set) -> bool:
    have, wanted = colour_spelling(label_stems(label)), colour_spelling(prop)
    if have and (have <= wanted or wanted <= have):
        return True
    return any(len(a) >= 7 and len(b) >= 7 and a[:7] == b[:7] for a in have for b in wanted)


class Reading:

    def __init__(self, variant: Variant, alone: set, fused: set, text: str, stated: set, noun: set) -> None:
        self.variant, self.alone, self.fused, self.text, self.stated, self.noun = variant, alone, fused, text, stated, noun


class Evidence:

    def __init__(self, shopper: Shopper, catalog: Catalog) -> None:
        self.shopper = shopper
        self.catalog = catalog

    def _tokens_of_options(self, options: str):
        parts = [t for t in OPTION_SPLIT.split(options.casefold()) if t]
        alone = set(map(singular_of, parts))
        fused = {singular_of(w) for t in parts if "-" in t and HAS_DIGIT.search(t) for w in t.split("-")}
        return alone, fused

    def _figure_text(self, variant: Variant):
        facts = variant.facts
        labelled = []
        for label, value in facts.items():
            unit = labelled_amount(label, value)
            if unit and not DESCRIPTIVE_LABEL.search(str(label)):
                labelled.append(f"{str(value).strip()} {unit}")
        title = unglued(inches_spelled(variant.title))
        decisive = " ; ".join(unglued(inches_spelled(part)) for part in [variant.options] + measurable_values(facts) + labelled)
        stated = {(amount, unit_word(unit)) for amount, unit in figures(decisive) if unit}
        by_unit = {}
        for amount, unit in figures(title):
            if unit:
                by_unit.setdefault(unit_word(unit), set()).add(amount)
        stated |= {(next(iter(amounts)), unit) for unit, amounts in by_unit.items() if len(amounts) == 1}
        return decisive + " ; " + title, stated

    def reading(self, key: str) -> Reading:
        variant = self.catalog.variant(key)
        alone, fused = self._tokens_of_options(variant.options)
        text, stated = self._figure_text(variant)
        return Reading(variant, alone, fused, text, stated, word_stems(self.shopper.product()))

    def _shelf_values(self, prop: set) -> set:
        values = set()
        for page in self.catalog.pages.values():
            for label, value in (page.get("facts") or {}).items():
                if label_names(label, prop):
                    values |= {squash(x) for x in VALUE_SPLIT.split(str(value)) if squash(x)}
        return values

    def _facts_for(self, facts: dict, prop: set, value: set) -> list:
        named = [(label, str(v)) for label, v in facts.items() if label_names(label, prop)]
        facet = [(label, v) for label, v in named if str(label).lower().startswith("fa_")]
        if facet and len(facet) < len(named):
            named = facet
        if len(named) <= 1:
            return [v for _, v in named]
        wanted = colour_spelling(prop)
        exact = [v for label, v in named if colour_spelling(label_stems(label)) == wanted]
        if exact:
            return exact

        def coverage(label) -> int:
            words = colour_spelling(label_stems(label))
            return sum(1 for p in wanted if p in words or any(len(p) >= 7 and w[:7] == p[:7] for w in words))

        top = max(coverage(label) for label, _ in named)
        named = [(label, v) for label, v in named if coverage(label) == top]
        if len(named) <= 1:
            return [v for _, v in named]
        anchor = set(value) | word_stems(self.shopper.product()) | word_stems(self.shopper.category())

        def anchored(label) -> bool:
            words = label_stems(label) - prop
            return bool(words & anchor) or any(len(a) >= 7 and len(b) >= 7 and a[:7] == b[:7] for a in words for b in anchor)

        tied = [v for label, v in named if anchored(label)]
        return tied or [v for _, v in named]

    def verdicts(self, key: str) -> list:
        reading = self.reading(key)
        return [self.verdict(must, reading) for must in self.shopper.musts()]

    def verdict(self, must: dict, reading: Reading):
        for step in (self._page_field, self._figure, self._word):
            found = step(must, reading)
            if found is not UNDECIDED:
                return found
        return None

    @staticmethod
    def _page_field(must, reading):
        page = reading.variant.page
        field, raw = squash(must.get("property")), str(must.get("value") or "")
        if field in page and field != "facts" and page.get(field):
            if field == "brand":
                return f" {' '.join(WORD.findall(squash(raw)))} " in f" {' '.join(WORD.findall(squash(page.get(field))))} "
            return squash(page.get(field)) == squash(raw)
        if field == "brand" and not page.get("brand"):
            said = word_stems(raw)
            return bool(said) and any(word_stems(str(v)) == said for v in reading.variant.facts.values())
        return UNDECIDED

    @staticmethod
    def _usable_spelling(spelling, amount, unit) -> bool:
        if unit_word(unit) == "pc" and not HAS_DIGIT.search(str(spelling)):
            return False
        found = figure_of(spelling)
        if not found or not found[0][1]:
            return True
        mine, theirs = metric(amount, unit), metric(found[0][0], found[0][1])
        if mine and theirs:
            return mine[0] == theirs[0]
        return squash(found[0][1])[:1] == squash(unit)[:1]

    def _figure(self, must, reading):
        raw = str(must.get("value") or "")
        measured = figure_of(raw)
        if not measured:
            return UNDECIDED
        amount, unit = measured[0]
        want, mine = unit_word(unit), metric(amount, unit)
        options, facts = reading.variant.options, reading.variant.facts

        def comparable(pair) -> bool:
            found = metric(*pair)
            return pair[1] == want or bool(mine and found and found[0] == mine[0])

        own = set()
        for part in SHADE_BREAK.split(options):
            own = {pair for pair in {(v, unit_word(u)) for v, u in figures(unglued(inches_spelled(part))) if u} if comparable(pair)}
            if own:
                break
        if not own:
            from_facts = {(v, unit_word(u)) for v, u in figures(unglued(inches_spelled(" ".join(measurable_values(facts))))) if u}
            own = {pair for pair in from_facts if comparable(pair)}
        if not own and any(u and SQUARED_OR_CUBED.search(u.lower()) and unit_letters(u) == unit_letters(unit) and v == amount
                           for v, u in figures(options)):
            return False
        stated = own or reading.stated
        for pair in stated:
            if pair == (amount, want):
                return True
            found = metric(*pair)
            if mine and found and mine[0] == found[0] and abs(mine[1] - found[1]) < 1e-6:
                return True
        flat = f" {plain(reading.text)} "
        spellings = [plain(a) for a in list(must.get("also") or []) if self._usable_spelling(a, amount, unit)]
        in_title = {v for v, u in figures(reading.variant.title) if u and unit_word(u) == want}
        if len(in_title) < 2 and any(a and not a.replace(".", "").replace(" ", "").isdigit() and f" {a} " in flat for a in spellings):
            return True
        if any(comparable(pair) for pair in stated):
            return False
        return False

    def _word(self, must, reading):
        prop = word_stems(must.get("property"))
        raw = str(must.get("value") or "")
        value = word_stems(raw) - prop
        if not value or HAS_DIGIT.search(raw):
            return None
        variant, noun, alone = reading.variant, reading.noun, reading.alone
        facts = variant.facts
        also = list(must.get("also") or [])
        named_all = [str(v) for label, v in facts.items() if label_names(label, prop)]
        named = self._facts_for(facts, prop, value)
        shared = []
        if not named_all and len(prop) >= 2:
            counts = {label: len(label_stems(label) & prop) for label in facts if not DESCRIPTIVE_LABEL.search(str(label))}
            best = max(counts.values(), default=0)
            if best >= 2:
                shared = [str(v) for label, v in facts.items() if counts.get(label) == best]
        if not (value - noun):
            if any(last_stem(part) in value and value <= word_stems(part) for v in named for part in [v] + LIST_BREAK.split(v)):
                return True
            return False if named and not any(value <= word_stems(v) for v in named) else None
        label_vocab = {w for label in facts if label_names(label, prop) for w in label_stems(label)}
        if (value - noun) - label_vocab:
            value = (value - label_vocab) | (value & noun)
        core = value - noun
        is_material = "material" in prop
        is_colour = "colour" in colour_spelling(prop)
        if is_material and core and core <= alone:
            return True
        if is_colour and core:
            found = self._colour(must, reading, prop, value, core, also, named_all)
            if found is not UNDECIDED:
                return found
            keyed = [str(v) for label, v in facts.items() if label_stems(label) <= COLOUR_KEY_STEMS]
            return any(fact_says(v, core, prop | noun, items=False) for v in keyed)

        def says(text, words=core, items=True) -> bool:
            return fact_says(text, words, prop | noun, items=items)

        if shared:
            return any(says(v) for v in shared)

        if len(named) > 1 and len(prop) == 1 and len(named) == len(named_all):
            return True if any(says(v) for v in named) else None
        if named:
            agreeing = [says(v) for v in named]
            if is_material and len(named) > 1 and any(agreeing) and not all(agreeing):
                return False
            if any(agreeing):
                segments = {squash(x) for x in VALUE_SPLIT.split(variant.options) if squash(x)}
                rivals = {x for x in segments & self._shelf_values(prop) if word_stems(x) != core}
                return None if rivals and not core <= alone else True
            if any(says(str(v), items=False) for label, v in facts.items()
                   if not label_names(label, prop) and squash(str(label)) not in ("brand", "model")):
                return True
            alternatives = [word_stems(a) - prop - noun for a in also if str(a or "").strip() and not HAS_DIGIT.search(str(a))]
            if any(alt and says(v, alt) for v in named for alt in alternatives):
                return True
            return False
        title_words = word_stems(variant.title)
        if core and not named_all:
            if is_material and core <= title_words:
                return True
            if not is_material and is_colour and core <= title_words and not core <= alone \
                    and not any(core <= word_stems(str(v)) for v in facts.values()):
                return False
            if any(says(str(v), items=False) for v in facts.values()):
                return True
            if not is_material:
                for v in facts.values():
                    items = LIST_BREAK.split(str(v))
                    if len(items) > 1 and any(item.strip() and word_stems(item) - prop - noun - AND_ONLY == core for item in items):
                        return False
        if value <= alone:
            return True
        if value <= reading.fused:
            return False
        if core and not named_all and not is_material and not is_colour and not HAS_DIGIT.search(raw) and self._shelf_values(prop):
            return False
        return None

    def _colour(self, must, reading, prop, value, core, also, named_all):
        alone, noun = reading.alone, reading.noun
        colours = {x for x in self._shelf_values(prop) if len(x.split()) == 1} \
            | {squash(a) for a in self.shopper.abandoned if len(squash(a).split()) == 1}
        same_colour = {singular_of(w) for a in also for w in word_stems(a)} - noun
        others = {singular_of(c) for c in colours if not HAS_DIGIT.search(c)} & alone - value - same_colour
        if core <= alone or any(word_stems(a) and word_stems(a) <= alone for a in also):
            return not others
        if others:
            return False
        facts = reading.variant.facts
        if reading.variant.options.strip() and not any(fact_says(str(v), core, prop | noun, items=False)
                                                      for label, v in facts.items() if label_names(label, prop)):
            return False
        written = word_stems(" ".join([reading.variant.title, reading.variant.options, " ".join(map(str, facts.values()))]))
        names = [core] + [name for name in (word_stems(a) - noun for a in also) if name]
        if not any(name <= written for name in names):
            return False
        return UNDECIDED

    def facts_agree(self, key: str, scope=None) -> bool:
        variant = self.catalog.variant(key)
        option_words = word_stems(variant.options)
        return not any(self._fact_contradicts(must, variant, option_words) for must in self._musts(scope))

    def _musts(self, scope):
        return self.shopper.musts() if scope is None else scope

    def _fact_contradicts(self, must: dict, variant: Variant, option_words: set) -> bool:
        prop = word_stems(must.get("property"))
        if not prop or str(must.get("kind")) == "figure" or HAS_DIGIT.search(str(must.get("value"))) \
                or any(squash(k) == squash(must.get("property")) for k in variant.page if k != "facts"):
            return False
        value = word_stems(must.get("value")) - prop
        if not value or value <= option_words:
            return False
        facts = variant.facts
        here = self._facts_for(facts, prop, value)
        if here:
            if len(here) > 1 and len(prop) == 1 and len(here) == sum(1 for k in facts if label_names(k, prop)):
                return False
            noun = word_stems(self.shopper.product())
            if not (value - noun):
                return not any(last_stem(part) in value for v in here for part in [v] + LIST_BREAK.split(v))
            vocab = {w for k in facts if label_names(k, prop) for w in label_stems(k)}
            core = (value - noun) - vocab or (value - noun)
            return not any(fact_says(v, core, prop | noun) for v in here)
        if tokens(must.get("property")) & COLOUR_WORDS:
            colour_facts = [v for k, v in facts.items() if tokens(str(k).replace("_", " ")) & COLOUR_WORDS]
            return not any(fact_says(v, value, prop, items=False) for v in colour_facts)
        if value <= with_bases(word_stems(variant.title + " " + variant.options)):
            return False
        carriers = [p for p in self.catalog.pages.values() if any(label_names(k, prop) for k in (p.get("facts") or {}))]
        return len(carriers) >= 3

    def figures_present(self, key: str, scope=None) -> bool:
        variant = self.catalog.variant(key)
        text, stated = self._figure_text(variant)
        in_options = {(v, unit_word(u)) for v, u in figures(inches_spelled(variant.options)) if u}
        return all(self._figure_stated(must, text, stated, in_options) for must in self._musts(scope))

    def _figure_stated(self, must: dict, text: str, stated: set, in_options: set) -> bool:
        measured = figure_of(must.get("value"))
        if not measured:
            return True
        amount, unit = measured[0]
        want, mine = unit_word(unit), metric(amount, unit)

        def close_to_mine(found) -> bool:
            return bool(found and mine and found[0] == mine[0] and abs(found[1] - mine[1]) <= 0.01 * mine[1])

        def equal(pair) -> bool:
            return pair == (amount, want) or (bool(mine) and close_to_mine(metric(*pair)))

        same_kind = [pair for pair in in_options if pair[1] == want or (mine and metric(*pair) and metric(*pair)[0] == mine[0])]
        if same_kind:
            return any(map(equal, in_options))
        if any(map(equal, stated)):
            return True
        flat = f" {plain(text)} "
        spellings = (plain(a) for a in [must.get("words")] + list(must.get("also") or []) if self._usable_spelling(a, amount, unit))
        if any(a and not a.replace(".", "").replace(" ", "").isdigit() and f" {a} " in flat for a in spellings):
            return True
        return bool(mine) and any(close_to_mine(metric(v, u)) for v, u in figures(text) if u)

    def glued_only(self, key: str, scope=None) -> bool:
        options = self.catalog.variant(key).options
        alone, fused = self._tokens_of_options(options)
        parts = [t for t in COLOUR_SPLIT.split(options.casefold()) if t]
        colour_alone = {singular_of(t) for t in parts if not COLOUR_GLUE.search(t)}
        colour_fused = {singular_of(w) for t in parts if COLOUR_GLUE.search(t) for w in COLOUR_GLUE.split(t) if w}
        for must in self.shopper.musts() if scope is None else scope:
            if is_figure_must(must):
                continue
            words = {singular_of(w) for w in str(must.get("value") or "").casefold().split() if w}
            if not words:
                continue
            if not words <= alone and words <= fused:
                return True
            if tokens(must.get("property")) & COLOUR_WORDS and not words <= colour_alone and words <= colour_fused:
                return True
        return False

    def passes_vetoes(self, key: str, scope=None) -> bool:
        return not self.glued_only(key, scope) and self.facts_agree(key, scope) and self.figures_present(key, scope)

    def concerns_a_must(self, line: dict) -> bool:
        said = word_stems(line.get("must"))
        return any(word_stems(m.get("value")) <= said or word_stems(m.get("property")) & said
                   for m in self.shopper.musts() if tokens(m.get("value")))

    def range_quote(self, line: dict, key: str) -> bool:
        if not SLASHED_FIGURES.search(str(line.get("quote") or "")):
            return False
        return not any(unit for _, unit in figures(self.catalog.variant(key).options))

    def quote_carries_value(self, line: dict) -> bool:
        def stems(text) -> set:
            return {singular_of(w) for w in tokens(text) if len(w) >= 3}

        said = stems(line.get("must")) | tokens(line.get("must"))
        musts = self.shopper.musts()
        about = [m for m in musts if (stems(m.get("value")) or tokens(m.get("value")))
                 and (stems(m.get("value")) or tokens(m.get("value"))) <= said]
        if not about:
            about = [m for m in musts if stems(m.get("property"))
                     and (len(stems(m.get("property")) & said) >= 2 or stems(m.get("property")) <= said)]
        for must in about:
            if is_figure_must(must):
                if not HAS_DIGIT.search(str(line.get("quote") or "")):
                    return False
            elif "brand" not in tokens(must.get("property")):
                quote = with_bases(stems(line.get("quote")))
                return any(stems(s) <= quote for s in [must.get("value"), must.get("words")] + list(must.get("also") or []) if stems(s))
        return True

    def strength(self, key: str, entry: dict) -> int:
        strong = self.catalog.variant(key).strong
        return sum(1 for line in entry.get("lines") or []
                   if isinstance(line, dict) and line.get("verdict") == "met" and line.get("quote")
                   and self.concerns_a_must(line) and quoted(line.get("quote"), strong))

    def worded(self, key: str) -> bool:
        text = squash(self.catalog.variant(key).text)
        for must in self.shopper.musts():
            if is_figure_must(must):
                continue
            spellings = [squash(w) for w in [must.get("value"), must.get("words")] + list(must.get("also") or []) if str(w or "").strip()]
            if spellings and not any(re.search(r"(?<![a-z0-9])" + re.escape(singular_of(w)) + r"(?:s|es|en)?(?![a-z0-9])", text)
                                     for w in spellings):
                return False
        return True

    def exact_count(self, key: str) -> int:
        variant = self.catalog.variant(key)
        facts = [str(v) for v in variant.facts.values()]
        first = OPTION_BREAK.split(str(variant.options or ""))[0]
        shade = next((part for part in SHADE_BREAK.split(str(variant.options or "")) if lettered_option(part)), "")
        count = 0
        for must in self.shopper.musts():
            if is_figure_must(must):
                continue
            prop = word_stems(must.get("property"))
            value = word_stems(must.get("value")) - prop
            in_shade = bool(tokens(must.get("property")) & COLOUR_WORDS) and bool(value) and value <= word_stems(shade)
            count += bool(value and (in_shade or any(fact_says(v, value, prop, items=False) for v in facts + [first])))
        return count

    def facts_stating(self, key: str) -> int:
        facts = [str(v) for v in self.catalog.variant(key).facts.values()]
        count = 0
        for must in self.shopper.musts():
            if is_figure_must(must):
                continue
            prop = word_stems(must.get("property"))
            value = word_stems(must.get("value")) - prop
            count += bool(value and any(fact_says(v, value, prop) for v in facts))
        return count

    @staticmethod
    def judged_amount(entry: dict, text: str):
        value = number(entry.get("objective_value"))
        quote = str(entry.get("objective_quote") or "")
        if not quoted(entry.get("objective_quote"), text):
            return None
        if value is not None and DIMENSION_HINT.search(quote):
            last = DIMENSION_LAST.search(quote.lower())
            if last:
                value = number(last.group(1))
        return value

    def unit_for(self, keys: list, judged: dict, objective: str) -> str:
        return self.shopper.objective_unit() or self.voted_unit(keys, judged, objective)

    def voted_unit(self, keys: list, judged: dict, objective: str) -> str:
        strong_votes, weak_votes = [], []
        for key in keys:
            entry = judged.get(key) or {}
            said = number(entry.get("objective_value"))
            quote = str(entry.get("objective_quote") or "")
            found = [(v, u) for v, u in figures(DIMENSION_SIGN.sub(" * ", quote)) if u]
            if not found:
                continue
            matching = [u for v, u in found if said is not None and abs(v - said) < 1e-9]
            unit = squash(matching[0] if matching else found[-1][1])
            (strong_votes if quoted(quote, self.catalog.variant(key).strong) else weak_votes).append(unit)
        goal = word_stems(objective)
        required = {squash(u) for m in self.shopper.musts() for _, u in figures(m.get("value"))
                    if u and not (word_stems(m.get("property")) & goal)}
        votes = [u for u in (strong_votes or weak_votes) if u not in required]
        return max(dict.fromkeys(votes), key=votes.count) if votes else ""

    def measure(self, key: str, unit: str):
        variant = self.catalog.variant(key)
        facts = variant.facts
        goal = word_stems(self.shopper.objective()[0])
        dimension = (METRIC_SYMBOLS.get(unit) or (None,))[0]

        def for_goal(label) -> bool:
            suffix = LABEL_UNIT.fullmatch(str(label).lower())
            same_kind = bool(suffix and dimension and (METRIC_SYMBOLS.get(suffix.group(1)) or (None,))[0] == dimension)
            return bool(goal and label_names(label, goal)) or same_kind or (suffix is not None and suffix.group(1) == unit)

        def shown(label, value) -> str:
            suffix = LABEL_UNIT.fullmatch(str(label).lower())
            return str(value) + (f" {suffix.group(1)}" if suffix and BARE_NUMBER.fullmatch(str(value).strip()) else "")

        own = " ".join(shown(k, v) for k, v in facts.items() if for_goal(k))
        other = " ".join(str(v) for k, v in facts.items() if not for_goal(k))
        title = TITLE_VALUE_LIST.sub(" ", squash(variant.page.get("title")))
        hinted = bool(self.shopper.objective_unit()) and unit == self.shopper.objective_unit()
        base = metric(1.0, unit) if hinted else None

        def amounts(text) -> list:
            out = []
            for v, u in figures(text):
                if not u:
                    continue
                if squash(u) == unit or (hinted and unit_word(u) == unit):
                    out.append(v)
                elif base:
                    found = metric(v, u)
                    if found and found[0] == base[0]:
                        out.append(found[1] / base[1])
            return out

        found = amounts(variant.options)
        if found:
            return max(found)
        if base and any(metric(v, u) for v, u in figures(variant.options) if u):
            return None
        for text in (own, title):
            found = amounts(text)
            if found:
                return max(found)
        found = amounts(other)
        return min(found) if found else None

    def objective_band(self, key: str, objective: str) -> bool:
        prop = word_stems(objective)
        return bool(prop) and any(label_names(label, prop) and FIGURE_BAND.search(str(value))
                                  for label, value in self.catalog.variant(key).facts.items())

    def option_amount(self, key: str, unit: str = "") -> float:
        found = [v for v, u in figures(self.catalog.variant(key).options) if not unit or squash(u) == unit]
        return max(found) if found else 0.0


def sku_stem(key: str) -> str:
    return key.split("::")[1].rsplit("-", 1)[0]


def ranked_keys(keys: list, answer) -> list:
    by_key = {collapse(k): k for k in keys}
    listed = (answer.get("ranking") or []) if isinstance(answer, dict) else []
    return [by_key[collapse(k)] for k in listed if collapse(k) in by_key]


def flattened(obj) -> str:
    if isinstance(obj, dict):
        return " ".join(f"{k} {flattened(v)}" for k, v in obj.items())
    if isinstance(obj, list):
        return " ".join(flattened(v) for v in obj)
    return str(obj)


def requirement_line(must: dict) -> str:
    line = f"{must.get('property')}: {must.get('value')}"
    if must.get("also"):
        line += f" (the same as {', '.join(map(str, must.get('also')))})"
    return line


class Selection:

    def __init__(self, shopper, catalog, scout, evidence, models, store, clock, log, exchange) -> None:
        self.shopper = shopper
        self.catalog = catalog
        self.scout = scout
        self.evidence = evidence
        self.models = models
        self.store = store
        self.clock = clock
        self.log = log
        self.exchange = exchange
        self.judged = {}
        self.backups = []
        self.ranked_value = {}
        self.fit_count = 0
        self.closest = None
        self.strength = {}
        self.code_fit = set()

    def orderable(self, key: str) -> bool:
        in_stock, price = self.catalog.state_of(key)
        if in_stock is False:
            return False
        budget, amount = self.shopper.budget(), number(price)
        if budget and amount is not None and amount > budget + 1e-6:
            return False
        named = self.shopper.shortlist()
        return not named or key in named

    def candidates(self) -> list:
        catalog = self.catalog
        keys = []
        for pid in catalog.opened:
            entries = catalog.page_of(pid).get("variants") or []
            own = [f"{pid}::{entry.get('sku')}" for entry in entries if isinstance(entry, dict)]
            keys += [k for k in own if k not in catalog.lost and self.orderable(k)][:VARIANTS_PER_PAGE]
        keys = [k for k in keys if self.scout.on_shelf(pid_of(k))] or keys
        hits = self.scout.hits
        return sorted(keys, key=lambda k: (-hits(catalog.variant(k).strong), -hits(catalog.variant(k).text)))

    def unmet_by_judge(self, key: str) -> bool:
        lines = (self.judged.get(key) or {}).get("lines") or []
        return any(isinstance(l, dict) and l.get("verdict") == "unmet" and self.evidence.concerns_a_must(l) for l in lines)

    def clean(self, key: str) -> bool:
        if key in self.catalog.lost or not self.orderable(key) or False in self.evidence.verdicts(key):
            return False
        return not self.unmet_by_judge(key) and self.evidence.passes_vetoes(key)

    def disclosed_needs(self) -> list:
        who = self.shopper
        request, noun = word_stems(unaccented(who.request)), word_stems(who.product())
        needs = []
        for must in who.musts():
            words = word_stems(unaccented(must.get("value"))) - noun
            if not is_figure_must(must) and words and not words <= request:
                needs.append(must)
        return needs

    def values_nowhere(self) -> list:
        seen = [word_stems(flattened(x)) for x in self.catalog.all_seen()]
        missing = []
        for must in self.shopper.musts():
            value = str(must.get("value") or "")
            stems, named = word_stems(value), word_stems(must.get("property"))
            if stems and seen and not any(ch.isdigit() for ch in value) and len(value.split()) <= 2 \
                    and not any(stems <= s for s in seen) and named and any(named & s for s in seen):
                missing.append(value)
        return missing

    def better(self, new, old) -> bool:
        a, b = self.ranked_value.get(new), self.ranked_value.get(old)
        if a is None:
            return False
        if b is None:
            return bool(self.shopper.objective()[0]) and old in self.backups
        return a < b

    def situation(self) -> str:
        who, catalog = self.shopper, self.catalog
        notes = []
        goal, direction = who.objective()
        if goal:
            notes.append(f"Objective: the {direction} {goal}.")
        chosen = who.record.get("wish_chosen")
        if chosen and len(who.wishes()) == 2:
            wish = who.wishes()[0 if chosen == "first" else 1]
            notes.append(f"The shopper chose: {wish['property']} {wish['value']} matters more (it is a must); the other wish is not required.")
        if who.preferred():
            notes.append(f"Their pick if it fits (rank a fitting candidate with it first): {', '.join(map(str, who.preferred()))}.")
        for key in sorted(catalog.lost):
            gone = catalog.state_of(key)[0] is False
            notes.append(f"Lost: {key} ({'sold out' if gone else 'now above the budget'}).")
        if who.lines:
            notes.append(f"Their latest line: {who.lines[-1]}")
        return "\n".join(notes) or "Nothing has changed."

    def row(self, key: str) -> str:
        variant = self.catalog.variant(key)
        page = variant.page
        price = self.catalog.state_of(key)[1]
        about = {w for m in self.shopper.musts() for w in word_stems(m.get("property"))}

        def shown(label, value) -> str:
            suffix = LABEL_UNIT.fullmatch(str(label).lower())
            unit = suffix.group(1) if suffix else ""
            if unit and (metric(1.0, unit) or unit_word(unit) in ("w", "v")) and BARE_NUMBER.fullmatch(str(value).strip()):
                return f"{value} {unit}"
            return str(value)

        ordered = sorted(variant.facts.items(), key=lambda kv: not (label_stems(kv[0]) & about))
        facts = "; ".join(f"{k} = {shown(k, v)}" for k, v in ordered)[:900]
        path = " > ".join(map(str, page.get("category_path") or []))
        return (f"key={key} | {price} PHP | brand field: {page.get('brand') or '(empty)'} | shelf: {path} | "
                f"this variant's options: {variant.options or '(none)'}"
                f"\n    title: {variant.title[:220]}\n    facts: {facts or '(none)'}")

    def _prompt(self, keys: list) -> str:
        who = self.shopper
        musts = "; ".join(map(requirement_line, who.musts())) or "(none beyond the shelf)"
        said = "\n".join(f"- {line}" for line in who.lines) or "(none)"
        table = "\n".join(f"[{at}] {self.row(key)}" for at, key in enumerate(keys[:TABLE_LIMIT], 1))
        return (f"The shopper's request:\n{who.request}\n\nTheir lines since:\n{said}"
                f"\n\nMusts now: {musts}\nShelf: {who.category() or '(not named)'}\nBudget: {who.budget()} PHP\n{self.situation()}"
                f"\n\nCandidates:\n{table}")

    def consult(self, keys: list):
        verdicts = {k: self.evidence.verdicts(k) for k in keys}
        keys = [k for k in keys if False not in verdicts[k]] or keys
        keys = self._largest_first(keys)
        keys = sorted(keys, key=lambda k: -sum(1 for v in verdicts[k] if v is True))
        keys = sorted(keys, key=lambda k: 0 if (self.judged.get(k) or {}).get("fits") else 1 if k not in self.judged else 2)
        self.code_fit = {k for k in keys if verdicts[k] and all(v is True for v in verdicts[k]) and self.evidence.passes_vetoes(k)}
        answer = self.models.ask(JUDGE_JOB, self._prompt(keys), deadline=WRAP_AT + 12)
        if answer is None:
            return None, None
        return self.settle(answer, keys), answer

    def _largest_first(self, keys: list) -> list:
        goal, direction = self.shopper.objective()
        unit = self.shopper.objective_unit()
        if not goal or not unit or direction == "least":
            return keys

        def amount(key) -> float:
            try:
                return self.evidence.measure(key, unit) or 0.0
            except Exception:
                return 0.0

        stated = {key: amount(key) for key in keys}
        return sorted(keys, key=lambda key: -stated[key])

    def _veto(self, key: str, met: list, text: str):
        tag = key[-14:]
        missing = [str(line.get("quote"))[:60] for line in met if not quoted(line.get("quote"), text)]
        if missing:
            return tag, "unquoted", missing[:2]
        if any(self.evidence.range_quote(line, key) for line in met) or not all(map(self.evidence.quote_carries_value, met)):
            return tag, "list/value"
        if self.evidence.glued_only(key):
            return tag, "glued"
        if not self.evidence.facts_agree(key):
            return tag, "fact"
        if not self.evidence.figures_present(key):
            return tag, "figure"
        return None

    def _screen(self, answer: dict, by_key: dict):
        fitting, dropped, seen_now = [], [], set()
        for entry in answer.get("assessments") or []:
            if not isinstance(entry, dict):
                continue
            key = by_key.get(collapse(entry.get("key") or ""))
            if key is None:
                continue
            self.judged[key] = entry
            seen_now.add(key)
            if not entry.get("fits"):
                continue
            text = self.catalog.variant(key).text + " " + self.row(key)
            met = [line for line in entry.get("lines") or []
                   if isinstance(line, dict) and line.get("verdict") == "met" and self.evidence.concerns_a_must(line)]
            reason = self._veto(key, met, text)
            if reason is not None:
                dropped.append(reason)
                continue
            self.strength[key] = self.evidence.strength(key, entry)
            fitting.append((key, self.evidence.judged_amount(entry, text)))
        return fitting, dropped, seen_now

    def _measured(self, fitting: list, objective: str):
        if not objective:
            return "", {}
        evidence, keys = self.evidence, [k for k, _ in fitting]
        unit = evidence.unit_for(keys, self.judged, objective)
        amounts = {k: evidence.measure(k, unit) for k in keys} if unit else {}
        if fitting and all(v is None for v in amounts.values()) and unit == self.shopper.objective_unit():
            unit = evidence.voted_unit(keys, self.judged, objective)
            amounts = {k: evidence.measure(k, unit) for k in keys} if unit else {}
        return unit, amounts

    def settle(self, answer: dict, keys: list):
        by_key = {collapse(k): k for k in keys}
        objective, direction = self.shopper.objective()
        fitting, dropped, seen_now = self._screen(answer, by_key)
        admitted = {k for k, _ in fitting}
        listed = set(by_key.values())
        for key in keys:
            if key in self.code_fit and key in listed and key not in admitted and self.orderable(key):
                self.strength[key] = len(self.shopper.musts())
                fitting.append((key, None))
                admitted.add(key)
        mapped = [by_key.get(collapse(k)) for k in answer.get("ranking") or []]
        judge_order = {k: at for at, k in enumerate([k for k in mapped if k])}
        sign = 1 if direction == "least" else -1
        unit, amounts = self._measured(fitting, objective)
        if any(v is not None for v in amounts.values()):
            fitting = [(k, amounts.get(k)) for k, _ in fitting]
        liked = [x for x in map(squash, self.shopper.preferred()) if x]
        lost_families = {family_of(k) for k in self.catalog.lost}
        evidence = self.evidence

        def picked_by_shopper(key: str) -> bool:
            variant = self.catalog.variant(key)
            where = squash(" ".join([str(variant.page.get("brand") or ""), variant.options, variant.title]))
            return any(x in where for x in liked)

        needs = self.disclosed_needs() if self.catalog.lost else []

        def needs_proven(key) -> int:
            if not needs:
                return 0
            return sum(1 for m, v in zip(self.shopper.musts(), evidence.verdicts(key)) if v is True and m in needs)

        def order(item):
            key, value = item
            return (not evidence.worded(key),
                    -needs_proven(key),
                    -evidence.exact_count(key),
                    (value is None) if objective else False,
                    evidence.objective_band(key, objective) if objective else False,
                    sign * (value or 0) if objective else 0,
                    -evidence.facts_stating(key),
                    -self.strength.get(key, 0),
                    (not picked_by_shopper(key)) if liked else False,
                    family_of(key) not in lost_families,
                    sign * evidence.option_amount(key, unit) if objective else 0,
                    judge_order.get(key, 99))

        fitting.sort(key=order)
        self.ranked_value = {k: sign * v for k, v in fitting if objective and v is not None}
        chosen = [k for k, _ in fitting]
        self.fit_count = len(chosen)
        self.backups = chosen[1:]
        self.closest = by_key.get(collapse(answer.get("winner") or ""))
        return chosen[0] if chosen else None

    def choose(self):
        keys = self.candidates()
        if not keys:
            return None
        keys, key, answer = self._research_until_fit(keys)
        key, answer = self._second_look(keys, key, answer)
        closest = self.closest if self.closest and self.clean(self.closest) else None
        return key or self._first_clean(keys, answer) or closest or self._least_bad(keys, answer)

    def _research_until_fit(self, keys: list):
        key, answer = self.consult(keys)
        until = WRAP_AT - 25.0 if self.catalog.lost else HURRY_AT
        for rounds in range(4):
            unfit = answer is not None and (answer.get("none_fit") or key is None)
            if not unfit or rounds >= (4 if self.catalog.lost else 2) or self.clock.elapsed() >= until or self.store.left() < 6:
                break
            wider = self._research_round(keys, answer)
            if wider is None or len(wider) <= len(keys):
                break
            keys = wider
            key, answer = self.consult(keys)
        return keys, key, answer

    def _research_round(self, keys: list, answer):
        scout, per_turn = self.scout, self.store.per_turn
        calls = scout.discovery([str(q) for q in answer.get("searches") or []][:3])
        near = self._near_misses(keys, answer)
        if near:
            calls += scout.sibling_searches(near)
        if calls:
            self.exchange(calls[:per_turn])
        opens = scout.openings()
        if near:
            family = scout.sibling_opens(near, {sku_stem(k) for k in near})
            opens = family + [o for o in opens if o not in family]
        if not opens:
            return None
        self.exchange(opens[:per_turn])
        return self.candidates()

    def _second_look(self, keys: list, key, answer):
        weak = key and answer is not None and key not in self.code_fit and self.strength.get(key, 0) < len(self.shopper.musts())
        if not weak or self.clock.elapsed() >= HURRY_AT:
            return key, answer
        first = self.strength.get(key, 0)
        again, second = self.consult(keys)
        if again and self.strength.get(again, 0) > first:
            return again, second
        return self.settle(answer, keys) or key, answer

    def _near_misses(self, keys: list, answer) -> list:
        ranked = ranked_keys(keys, answer)
        if self.closest and self.closest not in ranked:
            ranked.append(self.closest)
        return [k for k in ranked if not (self.judged.get(k) or {}).get("fits") and k not in self.catalog.lost][:2]

    def variant_misses(self, limit: int = 2) -> list:
        musts = self.shopper.musts()
        option_words = set()
        for page in self.catalog.pages.values():
            for entry in page.get("variants") or []:
                option_words |= word_stems(str(entry.get("options") or ""))
        product = word_stems(self.shopper.product())
        found = []
        for key, entry in self.judged.items():
            if entry.get("fits") or key in self.catalog.lost or not self.orderable(key):
                continue
            unmet = [l for l in entry.get("lines") or []
                     if isinstance(l, dict) and l.get("verdict") == "unmet" and self.evidence.concerns_a_must(l)]
            if len(unmet) != 1 or len(musts) < 2:
                continue
            said = word_stems(str(unmet[0].get("must") or ""))
            must = next((m for m in musts if word_stems(m.get("value")) and word_stems(m.get("value")) <= said), None)
            if must is None:
                continue
            value = word_stems(must.get("value")) - product
            if "colour" in colour_spelling(word_stems(must.get("property"))) or (value and value <= option_words):
                found.append(key)
        position = {k: at for at, k in enumerate(self.backups)}
        return sorted(found, key=lambda k: position.get(k, 99))[:limit]

    def _shelf_first(self, keys: list) -> list:
        return sorted(keys, key=lambda k: not self.scout.on_shelf(pid_of(k)))

    def _first_clean(self, keys: list, answer):
        return next((k for k in self._shelf_first(list(dict.fromkeys(ranked_keys(keys, answer) + list(keys)))) if self.clean(k)), None)

    def _least_bad(self, keys: list, answer):
        lead = [self.closest] if self.closest else []
        order = self._shelf_first(list(dict.fromkeys(lead + ranked_keys(keys, answer) + list(keys))))
        open_keys = [k for k in order
                     if k not in self.catalog.lost and self.orderable(k) and False not in self.evidence.verdicts(k)]
        return next((k for k in open_keys if not self.unmet_by_judge(k)), None) or (open_keys[0] if open_keys else None) \
            or self.closest or (keys[0] if keys else None)


class Courier:

    def __init__(self, shopper, catalog, store, clock, exchange, orderable) -> None:
        self.shopper = shopper
        self.catalog = catalog
        self.store = store
        self.clock = clock
        self.exchange = exchange
        self.orderable = orderable
        self.reported = set()

    def confirmation(self, key=None) -> list:
        owed = self.shopper.owed
        if not owed.groups or not self.store.offers("message"):
            return []
        notes = owed.take()
        parts = spoken_parts(notes)
        budget = self.shopper.budget()
        quote = owed.take_quote(notes)
        if parts:
            head = "Yes, confirmed: " + ", ".join(parts) + "; everything else stays as you said"
            if quote and QUOTE_MODE != "off":
                head = (QUOTE_SAID if QUOTE_MODE == "said" else QUOTE_THAT).format(quote=quote.rstrip(".") + ".") + " " + head
        elif budget:
            head = f"Yes, confirmed: switching to your {budget:.2f} PHP budget"
        else:
            head = "Yes, confirmed: noted"
        price = number((self.catalog.live.get(key) or (None, None))[1]) if key else None
        tail = "" if price is None else f", and the one I picked is {price:.2f} PHP and in stock"
        if budget and parts and not any(verb == "budget" for verb, _ in notes):
            tail += f", within your {budget:.2f} PHP budget"
        return [("message", {"content": (head + tail + ".")[:400]})]

    def early_confirmation(self) -> list:
        owed = self.shopper.owed
        if not self.store.offers("message"):
            return []
        if owed.followups and (not owed.groups or owed.early >= len(owed.groups)):
            return [("message", {"content": owed.followups.pop(0)[:400]})]
        if not owed.groups or owed.early >= len(owed.groups):
            return []
        notes = owed.fresh_notes()
        replies = compound_replies(notes)
        if replies:
            owed.followups = replies[1:]
            return [("message", {"content": replies[0][:400]})]
        parts = spoken_parts(notes)
        if not parts:
            return []
        return [("message", {"content": ("Yes, that's right: " + "; ".join(parts) + "; everything else stays the same as you said.")[:400]})]

    def market_note(self, target: str) -> list:
        if not self.store.offers("message"):
            return []
        parts = []
        for key in self.catalog.cart:
            if key == target or key in self.reported:
                continue
            pid, sku = key.split("::", 1)
            seen = next((number(entry.get("price")) for entry in self.catalog.page_of(pid).get("variants") or []
                         if isinstance(entry, dict) and str(entry.get("sku")) == sku), None)
            in_stock, price = self.catalog.state_of(key)
            price = number(price)
            if in_stock is False:
                parts.append("an earlier pick sold out")
            elif seen is not None and price is not None and abs(price - seen) > 0.009:
                parts.append(f"an earlier pick changed from {seen:.2f} to {price:.2f} PHP")
            else:
                continue
            self.reported.add(key)
        if not parts:
            return []
        return [("message", {"content": f"Noted: {' and '.join(list(dict.fromkeys(parts))[:2])}, so I picked another one."})]

    def before_order(self, target: str, spares=()) -> bool:
        pid, sku = target.split("::", 1)
        who = self.shopper
        for _ in range(3):
            who.owed.scan(who.lines, who.musts())
            pending, lines_before = who.owed.flat(), len(who.lines)
            self.exchange(self._last_calls(target, pid, sku, spares))
            if not self.orderable(target):
                return False
            unread = pending and len(who.lines) > lines_before and who.latest() != "acknowledge"
            if not unread or self.store.left() < 3 or self.clock.elapsed() > WRAP_AT:
                return True
            who.owed.groups.insert(0, pending)
        return True

    def _last_calls(self, target: str, pid: str, sku: str, spares) -> list:
        said = self.confirmation(target)
        others = [k for k in dict.fromkeys(list(self.catalog.cart) + list(spares)) if "::" in k and k != target]
        pages = [p for p in dict.fromkeys(pid_of(k) for k in others) if p != pid][:3 * COMPARE_SIZE]
        checks = [("inspect_stock", {"product_id": pid, "sku": sku})] + compare_calls(pages)
        note = self.market_note(target)
        if said and note:
            said = [("message", {"content": " ".join(str(c[1].get("content") or "") for c in said + note if c and c[0] == "message")})]
        return (said or note) + checks


def justification(catalog: Catalog, shopper: Shopper, key: str) -> list:
    variant = catalog.variant(key)
    page = variant.page
    facts = {label: value for label, value in variant.facts.items()
             if quotable(value) and squash(label.replace("_", " ")) not in ("brand", "category")}
    in_stock, price = catalog.state_of(key)
    asked = [f for f in shopper.justify() if not ({"price", "stock", "brand"} & tokens(squash(f)))]
    musts = shopper.musts()
    order = [m for f in asked for m in musts if tokens(squash(f).replace("_", " ")) & tokens(squash(m.get("property")))] + list(musts)

    def states(text, must, label: str) -> bool:
        value = str(must.get("value") or "")
        measured = figure_of(value)
        if not measured:
            said = word_stems(value) - word_stems(must.get("property"))
            return bool(said) and said <= word_stems(text)
        amount, unit = measured[0]
        found = figures(inches_spelled(str(text)))
        if tokens(label.replace("_", " ")) & tokens(squash(must.get("property"))) and re.fullmatch(r"\s*[0-9][0-9.,]*\s*", str(text)):
            suffix = label.rsplit("_", 1)[-1] if "_" in label else ""
            found = [(float(str(text).strip().replace(",", "")), suffix if suffix and metric(1.0, suffix) else unit)]
        return any((v == amount and u and unit_word(u) == unit_word(unit)) or (u and same_amount((amount, unit), (v, u)))
                   for v, u in found)

    fields = list(facts.items()) + [("options", variant.options), ("title", variant.title)]
    cited = None
    for must in order:
        hits = [(label, text) for label, text in fields if str(text).strip() and states(text, must, label)
                and (label != "title" or quotable(text))]
        if hits:
            prop = tokens(squash(must.get("property")))
            cited = min(hits, key=lambda h: (h[0] in ("options", "title"), -len(tokens(h[0].replace("_", " ")) & prop)))
            break
    if cited is None:
        for field in asked + [str(m.get("property")) for m in musts]:
            want = tokens(squash(field).replace("_", " "))
            scored = sorted((-len(tokens(label.replace("_", " ")) & want), len(label), label) for label in facts
                            if tokens(label.replace("_", " ")) & want)
            if scored:
                cited = (scored[0][2], facts[scored[0][2]])
                break
    if cited is None:
        cited = ("options", variant.options) if tokens(variant.options) else ("title", variant.title) if quotable(variant.title) else None
    claims = [{"field": cited[0], "value": cited[1]}] if cited else []
    if page.get("brand"):
        claims.append({"field": "brand", "value": page.get("brand")})
    if price is not None:
        claims.append({"field": "price", "value": number(price)})
    if in_stock is True:
        claims.append({"field": "in_stock", "value": True})
    return claims


RETRY, STOP = object(), object()


class Episode:

    def __init__(self, problem: dict) -> None:
        self.clock = Clock()
        self.models = Inference(self.clock)
        self.store = StoreSession(problem)
        self.dialogue = []
        self.shopper = Shopper(str(self.store.view.get("query") or ""))
        self.keeper = RecordKeeper(self.shopper, self.models, self.clock, self.dialogue)
        self.questions = QuestionPolicy(self.shopper)
        self.catalog = Catalog()
        self.scout = Scout(self.shopper, self.catalog, self.store, self.dialogue)
        self.evidence = Evidence(self.shopper, self.catalog)
        self.selection = Selection(self.shopper, self.catalog, self.scout, self.evidence, self.models, self.store,
                                   self.clock, self.dialogue, self.exchange)
        self.courier = Courier(self.shopper, self.catalog, self.store, self.clock, self.exchange, self.selection.orderable)
        self.probed = set()

    def send(self, calls: list) -> list:
        turn = self.store.play(calls)
        if turn is None:
            return []
        self.dialogue.append({"role": "environment", "turn": self.store.turn,
                              "calls": [{"name": name, "args": args} for name, args in turn.calls]})
        bodies = []
        for (name, args), (body, error) in zip(turn.calls, turn.results):
            if error:
                bodies.append({"error": error})
            else:
                self.catalog.observe(name, args, body)
                bodies.append(body)
        self.shopper.lines.extend(turn.lines)
        return bodies

    def listen(self) -> None:
        if self.keeper.catch_up():
            self.shopper.moved = True

    def exchange(self, calls: list) -> list:
        if not any(name == "message" for name, _ in calls):
            early = self.courier.early_confirmation()
            if early:
                calls = early + list(calls)[:max(0, self.store.per_turn - 1)]
        bodies = self.send(calls)
        self.listen()
        return bodies

    def _ask(self, question, calls: list) -> None:
        kind, text = question
        self.shopper.inquiry.note_asked(kind, text, len(self.shopper.lines))
        self.exchange([("message", {"content": text})] + calls)

    def run(self) -> None:
        choice = None
        for phase in self.PLAN:
            choice = phase(self, choice)
        self.close(choice)

    def read_request(self, choice):
        who = self.shopper
        self.keeper.read()
        if len(who.wishes()) < 2 and not who.had_choice and self.clock.elapsed() < HURRY_AT:
            self.keeper.look_for_doubt()
        return choice

    def question_turn(self) -> None:
        question = self.questions.opening()
        if question and self.store.offers("message") and not self.questions.repeated(question):
            self._ask(question, self.scout.discovery(limit=self.store.per_turn - 1)[:self.store.per_turn - 1])
            return
        calls = self.scout.discovery(limit=self.store.per_turn)
        if calls:
            self.exchange(calls[:self.store.per_turn])

    def opening_questions(self, choice):
        self.question_turn()
        for _ in range(3):
            if self.questions.opening() is None or self.store.left() < 8 or self.clock.elapsed() > HURRY_AT:
                break
            self.question_turn()
        return choice

    def first_search(self, choice):
        found = self.scout.discovery()
        if found:
            self.exchange(found)
        return choice

    def shelf_pages(self) -> list:
        return [self.catalog.pages.get(pid) or {} for pid in self.catalog.opened if self.scout.on_shelf(pid)]

    def first_pages(self, choice):
        for second_round in (False, True):
            opens = self.scout.openings()
            if not opens or self.store.left() < 10:
                break
            late = self.questions.next_late(self.shelf_pages()) if second_round else None
            if late and self.store.offers("message"):
                self._ask(late, opens[:self.store.per_turn - 1])
            else:
                self.exchange(opens[:self.store.per_turn])
        return choice

    def later_questions(self, choice):
        for _ in range(8):
            late = self.questions.next_late(self.shelf_pages())
            if not late or not self.store.offers("message") or self.store.left() < 12 or self.clock.elapsed() > HURRY_AT - 45.0:
                break
            self.shopper.inquiry.note_asked(*late, len(self.shopper.lines))
            ride = self.scout.discovery() or self.scout.openings()
            self.exchange([("message", {"content": late[1]})] + ride[:self.store.per_turn - 1])
        return choice

    def research(self, choice):
        for _ in range(3):
            if self.store.left() < 14 or self.clock.elapsed() > HURRY_AT - 45.0:
                break
            found = self.scout.discovery()
            if not found:
                break
            self.exchange(found)
            opens = self.scout.openings()
            if not opens:
                break
            self.exchange(opens[:self.store.per_turn])
        return choice

    def survey(self, choice):
        need = self.shopper.survey()
        for _ in range(2):
            if not need or self.store.left() <= 6 or self.listings_opened() >= need + 1:
                break
            opens = self.scout.openings(limit=max(need + 2, 10))
            if not opens:
                self.send(self.scout.discovery()[:self.store.per_turn])
                opens = self.scout.openings(limit=max(need + 2, 10))
            if not opens:
                break
            self.exchange(opens[:self.store.per_turn])
        self.shopper.moved = False
        return choice

    def first_choice(self, choice):
        return self.selection.choose()

    def widen(self, choice):
        who, selection = self.shopper, self.selection
        if not self.catalog.cart and self.store.left() < ADD_RESERVE:
            return choice
        if choice and who.objective()[0] and self.sibling_round([choice] + selection.backups[:1]):
            choice = selection.choose() or choice
        goal = who.objective()[0]
        early = lambda: self.store.left() >= 14 and self.clock.elapsed() < HURRY_AT
        if choice and goal and not any(selection.ranked_value.values()) and early():
            values = " ".join(str(m.get("words") or m.get("value") or "").strip() for m in who.musts())
            found = self.scout.discovery([f"{who.product()} {values} {goal}".strip(), f"{goal} {who.product()}".strip()])
            if found:
                self.exchange(found[:self.store.per_turn])
                opens = self.scout.openings()
                if opens:
                    self.exchange(opens[:self.store.per_turn])
                choice = selection.choose() or choice
        if choice and not goal and selection.fit_count == 1 and not self.catalog.cart and early() \
                and self.sibling_round([choice], rare=[choice]):
            choice = selection.choose() or choice
        if selection.fit_count < 2 and early():
            near = selection.variant_misses()
            if near and self.sibling_round(near):
                choice = selection.choose() or choice
        return choice

    def first_add_gate(self, choice):
        selection, scout = self.selection, self.scout
        if choice and not self.catalog.cart and (not self.evidence.worded(choice) or selection.fit_count < 2
                                                 or not scout.on_shelf(pid_of(choice))) \
                and self.clock.elapsed() < HURRY_AT and self.store.left() >= ADD_RESERVE:
            self.refresh_after_change()
            choice = selection.choose() or choice
        if choice and not self.catalog.cart and not scout.on_shelf(pid_of(choice)):
            choice = next((k for k in [choice] + selection.backups if scout.on_shelf(pid_of(k)) and selection.orderable(k)), choice)
        return choice

    def spare_first(self, choice):
        spare = self._spare_for(choice)
        if spare and self.add(spare) and self.shopper.moved and self.store.left() >= 9:
            self.shopper.moved = False
            self.refresh_after_change()
            choice = self.selection.choose() or choice
        return choice

    def cart_pick(self, choice):
        who, selection = self.shopper, self.selection
        for _ in range(4):
            if choice is None or self.store.done or self.store.left() <= 3 or self.clock.elapsed() >= WRAP_AT:
                break
            if choice not in self.catalog.cart and not self.add(choice):
                spare = None if who.moved else next((k for k in selection.backups if k not in self.catalog.lost
                                                     and selection.orderable(k) and selection.clean(k)), None)
                choice = self.rechoose() or spare
                continue
            if who.moved:
                who.moved = False
                self.refresh_after_change()
                fresh = selection.choose()
                if fresh and fresh != choice and who.objective()[0] and selection.ranked_value.get(fresh) is None                         and pid_of(fresh) not in self.probed and self.store.left() >= 9 and self.clock.elapsed() < WRAP_AT - 40.0:
                    self.probed.add(pid_of(fresh))
                    if self.sibling_round([fresh]):
                        fresh = selection.choose()
                if self._replaces(fresh, choice, extra=not selection.orderable(choice)):
                    choice = fresh
                    continue
            break
        return choice

    PLAN = (read_request, opening_questions, first_search, first_pages, later_questions, research, survey, first_choice, widen,
            first_add_gate, spare_first, cart_pick)

    def _replaces(self, fresh, carted, extra: bool = False) -> bool:
        selection = self.selection
        unfit = False in self.evidence.verdicts(carted)
        kept = selection.orderable(carted) and not unfit and carted in selection.backups and not selection.better(fresh, carted)
        return bool(fresh and fresh != carted and not kept and (selection.fit_count > 0 or unfit or extra))

    def listings_opened(self) -> int:
        seen = set()
        for pid in self.catalog.opened:
            if not self.scout.on_shelf(pid):
                continue
            page = self.catalog.page_of(pid)
            skus = [str(v.get("sku")) for v in page.get("variants") or [] if isinstance(v, dict) and v.get("sku")]
            seen.add(str(page.get("source_listing_id") or (skus[0].rsplit("-", 1)[0] if skus else pid)))
        return len(seen)

    def sibling_round(self, keys: list, rare=()) -> bool:
        until = WRAP_AT - 30.0 if any(k in self.catalog.lost for k in keys) else HURRY_AT
        if self.store.left() < 9 or self.clock.elapsed() > until:
            return False
        stems = {sku_stem(k) for k in keys if k}
        probes = self.scout.sibling_searches(keys, rare)
        if probes:
            self.exchange(probes[:self.store.per_turn])
        batches = self.scout.sibling_opens(keys, stems)
        if not batches:
            return False
        self.exchange(batches)
        return True

    def refresh_after_change(self) -> None:
        extra = []
        if self.catalog.lost:
            for must in self.selection.disclosed_needs()[:2]:
                value = str(must.get("words") or must.get("value") or "").strip()
                extra += [f"{value} {self.shopper.product()}".strip(), f"{value} {self.shopper.category()}".strip()]
        extra = self._objective_queries() + extra
        found = self.scout.discovery(extra or None)
        if found and self.store.left() > 5:
            self.exchange(found[:self.store.per_turn])
        opens = self.scout.openings()
        if opens and self.store.left() > 5:
            self.exchange(opens[:self.store.per_turn])
        families = list(dict.fromkeys(sorted(self.catalog.lost) + list(reversed(self.catalog.cart))))[:2]
        if families:
            self.sibling_round(families)

    def _objective_queries(self) -> list:
        who = self.shopper
        goal, unit = who.objective()[0], who.objective_unit()
        if not goal or self.clock.elapsed() > WRAP_AT - 40.0:
            return []
        product = who.product() if who.product() != "item" else who.category()
        if not product:
            return []
        values = " ".join(v for v in self.scout._values() if not HAS_DIGIT.search(v))
        queries = [f"{values} {product} {unit or goal}"]
        if word_stems(f"{goal} {unit}") & PIECE_GOAL:
            head = ([w for w in WORD.findall(product.lower()) if len(w) >= 3] or [product])[-1]
            queries.insert(0, f"{values} {head} pcs")
        return [" ".join(q.split()) for q in queries]

    def rechoose(self):
        if self.clock.elapsed() > WRAP_AT or self.store.left() < 5:
            return None
        self.refresh_after_change()
        return self.selection.choose()

    def add(self, key: str) -> bool:
        pid, sku = key.split("::", 1)
        self.exchange([("add_to_cart", {"product_id": pid, "sku": sku}), ("inspect_stock", {"product_id": pid, "sku": sku})])
        if self.selection.orderable(key):
            return True
        self.catalog.lost.add(key)
        return False

    def _spare_for(self, choice):
        selection, evidence = self.selection, self.evidence
        if not SPARE_FIRST or not choice or self.catalog.cart or self.store.left() < 6 or self.clock.elapsed() > WRAP_AT - 10:
            return None
        for key in (selection.backups[:3] if self.clock.elapsed() <= HURRY_AT else []):
            proven = key in selection.code_fit and evidence.worded(key) and selection.clean(key)
            if key != choice and proven and self.scout.on_shelf(pid_of(key)) and selection.orderable(key):
                return key
        who = self.shopper
        musts = who.musts()
        request, noun = word_stems(unaccented(who.request)), word_stems(who.product())
        offered = {squash(w.get("value")) for w in who.wishes()}
        stated = []
        for m in musts:
            own = word_stems(unaccented(m.get("value"))) - noun
            stated.append(bool(own) and own <= request)
        firm = [s and squash(m.get("value")) not in offered for m, s in zip(musts, stated)]
        for mask in ([stated, firm] if firm != stated else [stated]):
            key = self._proven_on(choice, musts, mask)
            if key:
                return key
        return None

    def _proven_on(self, choice, musts: list, mask: list):
        if not any(mask):
            return None
        scope = [m for m, keep in zip(musts, mask) if keep]
        leader = family_of(choice)
        selection, evidence = self.selection, self.evidence
        for key in sorted(selection.candidates(), key=lambda k: family_of(k) == leader):
            if key == choice or key in self.catalog.lost or not selection.orderable(key) or not self.scout.on_shelf(pid_of(key)):
                continue
            verdicts = evidence.verdicts(key)
            if all(v is True for v, keep in zip(verdicts, mask) if keep) and False not in verdicts and evidence.facts_agree(key, scope) \
                    and not evidence.glued_only(key, scope) and evidence.figures_present(key, scope):
                return key
        return None

    def _order_target(self, choice):
        cart = self.catalog.cart
        if choice in cart and self.selection.orderable(choice):
            return choice
        return next((k for k in reversed(cart) if self.selection.orderable(k)), None)

    def _abstains(self, target: str) -> bool:
        selection, store = self.selection, self.store
        if not store.accepts_argument("place_test_order", "abstain"):
            return False
        if selection.fit_count == 0 and target not in selection.judged and target not in selection.code_fit \
                and self.clock.elapsed() < WRAP_AT:
            try:
                selection.consult([target])
            except Exception:
                pass
        return selection.fit_count == 0 and target not in selection.code_fit and target in selection.judged \
            and not (selection.judged.get(target) or {}).get("fits") \
            and not self.shopper.abandoned and (bool(selection.values_nowhere()) or False in self.evidence.verdicts(target))

    def close(self, choice) -> None:
        for _ in range(3):
            if self.store.done or self.store.dead or self.store.left() <= 0:
                return
            target = self._target_for_order(choice)
            if target is STOP:
                break
            if target is not RETRY:
                target = self._last_turn(target)
            if target is RETRY or target is None:
                choice = None
                continue
            if self._place(target):
                return
            choice = target
        self._bare_order()

    def _target_for_order(self, choice):
        target = self._order_target(choice)
        if target is not None:
            return target
        selection = self.selection
        open_keys = [k for k in selection.backups + selection.candidates() if k not in self.catalog.lost and selection.orderable(k)]
        unrefuted = [k for k in open_keys if False not in self.evidence.verdicts(k)]
        pick = next((k for k in open_keys if selection.clean(k)), None) or next(iter(unrefuted or open_keys), None)
        if pick is None or self.store.left() < 2:
            return STOP
        return pick if self.add(pick) else RETRY

    def _last_turn(self, target):
        store, selection, courier = self.store, self.selection, self.courier
        if store.left() < 2:
            return target
        if not courier.before_order(target, selection.backups + selection.candidates()):
            self.catalog.lost.add(target)
            return None
        if not (self.shopper.moved and store.left() >= 4 and self.clock.elapsed() < WRAP_AT):
            return target
        self.shopper.moved = False
        if store.left() >= 7:
            self.refresh_after_change()
        fresh = selection.choose()
        if self._replaces(fresh, target) and self.add(fresh):
            target = fresh
        if self.shopper.owed.groups and store.left() >= 2 and not courier.before_order(target, selection.backups + selection.candidates()):
            self.catalog.lost.add(target)
            return None
        return target

    def _over_budget_fit(self):
        catalog, budget = self.catalog, self.shopper.budget()
        if not budget:
            return None
        best = None
        for pid in catalog.opened:
            if not self.scout.on_shelf(pid):
                continue
            for entry in catalog.page_of(pid).get("variants") or []:
                key = f"{pid}::{entry.get('sku')}" if isinstance(entry, dict) else None
                in_stock, price = catalog.state_of(key) if key else (None, None)
                amount = number(price)
                if in_stock is not True or amount is None or amount <= budget + 1e-6 or key in catalog.lost:
                    continue
                verdicts = self.evidence.verdicts(key)
                if verdicts and all(v is True for v in verdicts) and (best is None or amount < best[0]):
                    best = (amount, key)
        return best[1] if best else None

    def _probe_over_budget(self) -> None:
        if self.store.left() < 4:
            return
        shelf = self.scout._spelling_in_use() or self.shopper.category()
        before = set(self.catalog.discovered)
        self.send([("filter", {"category": shelf, "in_stock": True, "k": 10})])
        budget = self.shopper.budget() or 0
        fresh = [pid for pid in self.catalog.discovered if pid not in before or pid not in self.catalog.pages]
        dear = sorted((number(self.catalog.rows[pid].get("price")) or 0, pid) for pid in fresh
                      if pid in self.catalog.rows and (number(self.catalog.rows[pid].get("price")) or 0) > budget)
        ids = [pid for _, pid in dear[:5]]
        if ids and self.store.left() >= 3:
            self.send([("compare", {"product_ids": ids})])

    def _place(self, target: str) -> bool:
        abstaining = self._abstains(target)
        if abstaining:
            target = self._over_budget_fit() or (self._probe_over_budget() or self._over_budget_fit()) or target
        pid, sku = target.split("::", 1)
        args = {"product_id": pid, "sku": sku, "justification": {"claims": justification(self.catalog, self.shopper, target)}}
        if abstaining:
            args["abstain"] = True
            self.dialogue.append({"role": "assistant", "content": f"abstain naming {target[-16:]}"})
        result = self.send([("place_test_order", args)])
        if self.store.done:
            return True
        self.listen()
        refused = bool(result) and isinstance(result[0], dict) and bool(result[0].get("error"))
        return not refused

    def _bare_order(self) -> None:
        if self.catalog.cart and not self.store.done and self.store.left() > 0:
            pid, sku = self.catalog.cart[-1].split("::", 1)
            self.send([("place_test_order", {"product_id": pid, "sku": sku})])


def agent_main(problem_data: dict) -> list:
    episode = Episode(problem_data)
    try:
        episode.run()
    except Exception as exc:
        episode.dialogue.append({"role": "assistant", "content": f"stopped: {type(exc).__name__}"})
        try:
            if not episode.store.done:
                episode.close(None)
        except Exception:
            pass
    return episode.dialogue
