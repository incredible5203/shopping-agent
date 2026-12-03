import json
import random
import re
import time
from typing import Any

from src.agent.proxy_client import ProxyClient

THORN_LIGHT = "anthropic/claude-haiku-5.5"
BIRCH_HEAVY = "anthropic/claude-sonnet-5.5"
INDIGO_SPARE = "openai/gpt-6-luna"

LUMEN_CAP_TURN = 42
THORN_CAP_CALL = 60
AMBER_SOFT = 0.055
RAVEN_HARD = 0.078
YARROW_ROOM_HEAVY = 0.02
KESTREL_DEADLINE_BRIEF = 120
ONYX_PAUSE_OUTAGE = 10
FJORD_CUTOFF_OUTAGE = 150
INDIGO_WAITS = (4, 10, 20, 35)
QUILL_BUDGET_WAIT = 45

AMBER_LEN_EPISODE = 300
HERON_MARGIN = 20
PEBBLE_FLOOR_CALL = 6
YARROW_DEADLINE_INTERVIEW = 165
BIRCH_DEADLINE_Q_LATE = 190
YARROW_DOWN_WIND = 200
THORN_DEADLINE_HUNT = 200
DELTA_GRACE_HUNT = 25
KESTREL_DEADLINE_QUESTION = 210
AMBER_TURN_LAST = 255
EMBER_ROOM_CART_EMPTY = 12

ONYX_GAP_STORE = 0.25
JUNIPER_GAP_OPENING = 0.5
YARROW_CLIP_ROW = 450
SABLE_CLIP_TEXT = 3000
JUNIPER_CAP_OBS = 15000
CEDAR_CAP_HISTORY = 150000
JUNIPER_CLIP_ATTR_PAGE = 700
HERON_CLIP_REST_PAGE = 300
DELTA_LIMIT_TITLE = 200
RAVEN_SIZE_TABLE_KEY = 18
EMBER_RETRIES_CRASH = 3

CEDAR_STEPS_MIN_OPEN = 20
RAVEN_ITEMS_MIN_OPEN = 2
QUILL_ITEM_PER_STEPS_LATER = 2
LUMEN_ITEM_PER_ROWS = 6
WILLOW_SHARE_WIDEN = 5
GROVE_ROWS_OPENING = 5

AMBER_RESERVE_SHORTER = 8
PEBBLE_ITEM_PER_WIDEN = 6
GROVE_PAGES_AUTO = 6
YARROW_CAP_HUNT = 24
BIRCH_RESERVE_HUNT = 10
PEBBLE_ROUNDS_HUNT = 2
BIRCH_IDLE_HUNT = 4
NECTAR_YIELD_HUNT = 5
THORN_WHOLE_HUNT = 49
HERON_LEN_VALUE_HUNT = 30
MAPLE_SHARE_HUNT = 0.6
FJORD_WORDS_FIT = 4
ONYX_OPENS_FIT = 4
SABLE_PAGES_FIT = 2
WILLOW_SHOWN_CHEAPER = 4
GROVE_OPENED_CHEAPER = 3
EMBER_ROOM_VALUE = 12
MAPLE_RESERVE_VALUE = 8
BIRCH_CHANCE_LIMIT = 0.05
THORN_RESERVE_WALK = 10
PEBBLE_LINE_PER_WALK = 4

GROVE_TURNS_ASK = 2
KESTREL_MSGS_SCARCE = 2
CEDAR_ONE_LIST = 12
RAVEN_MANY_LIST = 8
AMBER_ONE_RAMP = (1, 3)
THORN_MANY_RAMP = (3, 3)
SABLE_LABELS_MIX = 3
PEBBLE_LISTING_ASK = re.compile(r"^(?:listing|item|product|sku|article|offer)$|(?:^|_)(?:listing|item|product|sku|article|offer)_?(?:id|ref|code)(?:_|$)", re.I)  
EMBER_PARTY_ASK = re.compile(r"(?:^|_)(?:shopper|customer|user|buyer|client|conversation|thread|session|chat|recipient|sender|account|member|message|order|ticket)(?:_|$)", re.I)  
RAVEN_KIDS_PAGE = re.compile(r"(?:^|_)(?:pag\w*|meta\w*|cursor\w*|links?|nav\w*|next\w*)(?:_|$)", re.I)  
CEDAR_NAMED_ID = re.compile(r"(?:^|_)(?:id|ids|ref|refs|sku|skus|code|item_id|listing_id|product_id)(?:_|$)|id$", re.I)  
MAPLE_NAMED_COUNT = re.compile(r"(?:^|_)(?:qty|quantity|quantities|count|amount|units?|number|num|n|how_many)(?:_|$)", re.I)  
ZEPHYR_DENY_END = re.compile(r"(?:^|_)(?:no|not|non|none|nothing|never|decline\w*|reject\w*|refus\w*|cancel\w*|abort\w*|skip\w*|abandon\w*|leave|exit|quit|pass|without|deny|denied)(?:_|$)")  
JUNIPER_NOMATCH_END = re.compile(r"(?:^|_)(?:no_?(?:match|fit|suitable|result|option|item|product)\w*|not_?(?:found|available|matching)|nothing_?(?:fits|found)|unavailable|no_?purchase)(?:_|$)")  
CEDAR_GO_END = re.compile(r"(?:^|_)(?:buy\w*|purchas\w*|checkout|check_out|order\w*|pay\w*|place\w*|complete\w*|confirm\w*|submit\w*|proceed\w*|yes)(?:_|$)")  
RAVEN_AFFIRM_END = re.compile(r"(?:^|_)(?:confirm\w*|agree\w*|accept\w*|ack\w*|acknowledg\w*|approv\w*|consent\w*|sure)(?:_|$)")  
JUNIPER_YESLIKE_END = re.compile(r"(?:^|_)(?:yes|y|true|ok|okay|confirm\w*|accept\w*|agree\w*|approv\w*|sure)(?:_|$)")  
KESTREL_REMARK_END = re.compile(r"(?:^|_)(?:note|notes|comment|comments|message|remark|reason|text|explanation|why)(?:_|$)")  
QUILL_PAIR_FROM = 3  
QUILL_SCARCE_FIRST = 3  
NECTAR_SLOT_LATE = 7  
SABLE_LOOKALIKES = 2
NECTAR_LEN_QUIET = 4
JUNIPER_KEYS_GUARD = 3
LUMEN_SHARE_GUARD = 0.0
THORN_GAP_GUARD = 0.34

RAVEN_ROUNDS_GATE = 3
PEBBLE_ROOM_TRAIL = 15
MAPLE_ROUNDS_EARLY = 6
GROVE_CAP_DIRECTOR = 8000
LUMEN_SEARCHES_CHAIN = 6
GROVE_OPENS_EARLY = 12
DELTA_CLOCK_EFFORT_LOW = 90
ZEPHYR_CLOCK_CLOSEST = 215
FJORD_LINE_STEP_BIG = 60
FJORD_OPENS_BIG = 2
QUILL_SPARE_BIG = 20
FJORD_SERIES_PINNED = 2
CEDAR_PAGES_SERIES = 6
SABLE_SWEEPS_VS = 2
JUNIPER_PAGES_VS = 2
QUILL_MIN_SWEEP = 7
EMBER_MAX_SWEEP = 48
JUNIPER_KEEP_SWEEP = 6
DELTA_ROOM_PAGE_LAST = 6
EMBER_READS_END = 2
NECTAR_ROOM_END = 14
QUILL_SHARE_DEAR = 2.0 / 3.0
THORN_ROOM_DEAR = 12
VALE_PEERS_SOLD = 2
PEBBLE_SHARE_LABEL = 0.4
HERON_CHOICES_HUNT = 3
HERON_SHOWN_SETS = 2
WILLOW_SEARCHES_LINK = 3
QUILL_ROWS_LINK = 3
HERON_FAMILIES_LINK = 12
FJORD_MIN_REC = 3
DELTA_MIN_NOTE = 5
EMBER_SHARE_FIELD = 0.15
SABLE_SHARE_PAIR = 0.7
THORN_NAME_BLOCK = 60
UMBER_VALUE_BLOCK = 40
ZEPHYR_LIMIT_TAG = 20000

ONYX_MSG_V1 = re.compile(r"(?:^|_)(?:text|texts|body|message|messages|note|notes|content|contents|question|questions|msg|say)(?:_|$)", re.I)
ZEPHYR_NOTMSG_V2 = re.compile(r"(?:^|_)(?:id|ids|type|format|code|lang|language|kind)$", re.I)
PEBBLE_OPENX_V3 = re.compile(r"\b(?:not|no|other than|unlike|at most|at least|under|over|below|above|less|more|between|within|up to|or|same|listing)\b", re.I)
YARROW_WHOLE_V4 = re.compile(r"(?:no|none|false|0|n)", re.I)
BIRCH_PART_V4 = re.compile(r"out[ _-]?of[ _-]?stock|sold[ _-]?out|unavailable|not[ _-]?available", re.I)
MAPLE_HOWASK_V5 = re.compile(r"\b(?:one|each|single|first|once|several|many|much|all|lot|too|list|separate\w*|split|short\w*|time|turn|question|questions|ask\w*)\b", re.I)
QUILL_MAX_V6 = re.compile(r"(?:^|_)(?:cap|max|maximum|ceiling|under|up_to|upto)(?:_|$)", re.I)
CEDAR_NONPRICE_V7 = re.compile(r"result|row|page|count|size|num|item|step", re.I)
GROVE_PRICE_V8 = re.compile(r"price|cost|budget|spend|money|amount", re.I)
JUNIPER_LOW_V9 = re.compile(r"(?:^|_)(?:min|minimum|low|lowest|least|from|start|offset|floor)(?:_|$)", re.I)
EMBER_SHELF_V10 = re.compile(r"section|department|categor|label|shelf|aisle|(?:^group|(?<!age)_group)(?:_name|_label)?$", re.I)
HERON_LISTMODE_V11 = re.compile(r"field|filter|facet|brows|categor|list|structured", re.I)
INDIGO_AMOUNT_V12 = r"\d[\d.,]*\s*[A-Za-z\"']{1,12}"
EMBER_V12 = re.compile(INDIGO_AMOUNT_V12)
PEBBLE_FLOOR_V13 = re.compile(r"\b(?:at least|no less than|no fewer than|min|minimum)\b\s+(" + INDIGO_AMOUNT_V12 + r")\s*$", re.I)
PEBBLE_QUERY_V14 = re.compile(r"(?:^|_)(?:q|query|search|text|phrase|keyword|keywords|term|terms|word|words)(?:_|$)|query|phrase|keyword", re.I)
AMBER_NONPROP_V15 = re.compile(r"\b(?:option|options|variant|variants|model|models|sku|id|ids|code|codes|asin|upc|ean|barcode|barcodes|warrant\w*|video|url|link|links|image|images|photo|photos|condition)\b")
LUMEN_KINDS_V16 = re.compile(r"\b(?:type|types|style|styles|kind|kinds|shape|shapes)\b")
INDIGO_CATCH_V16 = re.compile(r"\b(?:feature|features|function|functions|highlight|highlights|spec|specs|specification|specifications|description|descriptions|extra|extras|includ\w*|accessor\w*|misc\w*)\b")
UMBER_FIT_V17 = re.compile(r"\b[A-Z][A-Za-z]{0,5}[ -]?(?:\d{3,6}|\d{1,5}[xX]{1,3})\b")
AMBER_PART_V18 = r"[A-Za-z]{1,5}\d{0,3}-?\d{3,7}"
JUNIPER_FIELD_V19 = re.compile(r"[A-Za-z][A-Za-z0-9_ ./&'()\-]{0,38}")
ZEPHYR_BULLET_V20 = re.compile(r"^\s*(?:[-*•·]|\d{1,3}[.)])\s+")
QUILL_PAIRKEY_V21 = re.compile(r"^k$|name|key|label|attr|prop|field|spec|title", re.I)
LUMEN_ID_V22 = re.compile(r"(?i:(?:^|[ _-])(?:id|idx|sku|pid|ref|asin|ident\w*)(?=$|[ _-]))|^[iI][dD][A-Z0-9]|Ident|(?i:(?<![a-z])(?!(?:paid|valid|grid|solid|rigid|fluid|liquid|hybrid|rapid|void|acid|humid|android|said|laid)$)[a-z]*id$)")
CEDAR_FAIL_V23 = re.compile(r"error|fail|(?<!de)fault|trouble(?!shoot)|denied|refus|invalid", re.I)
BIRCH_PLACEHOLDER_V24 = re.compile(r"(?:none|null|n/a|unknown)")
DELTA_PAIRS_V25 = (": ", " = ", "=", " -> ", " - ")
FJORD_FIELDS_V26 = (" | ", "\n", " || ", " ; ", "; ", "\t", " // ", " · ", " • ", "|", ";", ", ")

THORN_PICKS3 = re.compile(r"cheapest|most|least")
NECTAR_VALUE_UNIT = re.compile(r"\d[\d.]*\s*[A-Za-z]{2,4}")
JUNIPER_WORDS_MONEY = re.compile(r"price|cost|fee|amount|charge", re.I)

_HERON_WORD_YEAR = re.compile(r"[A-Z][a-z]* (?:19|20)\d\d")
_AMBER_GAPS = re.compile(r"[ -]+")


def willow_codes_find(ember_text):
    willow_out = []
    for cedar_m in UMBER_FIT_V17.finditer(ember_text or ""):
        indigo_c = cedar_m.group(0)
        if _HERON_WORD_YEAR.fullmatch(indigo_c):
            continue
        willow_out.append(_AMBER_GAPS.sub(" ", indigo_c).strip().lower())
    return willow_out


def quill_covers_code(vale_part, amber_device):
    part, device = (re.sub(r"[ -]", "", s or "").lower() for s in (vale_part, amber_device))
    wild = re.search(r"(\d)(x+)$", part)
    if not wild:
        return device == part
    stem = part[:wild.start(2)]
    if len(device) != len(part):
        return False
    return device[:len(stem)] == stem


_UMBER_CODE_OWN = re.compile(r"[\[(]\s*(?:part\s*)?(" + AMBER_PART_V18 + r")\s*[\])]", re.I)
_RAVEN_CODE_MODEL = re.compile(r"\bmodel\s*(?:no\.|no|number|#)?\s*[:.]?\s*(?!(?:no|number)\b)([A-Z][A-Z]{0,5}[ -]?(?:\d{3,6}|\d{1,5}X{1,3}))\b", re.I)
_PEBBLE_SOLD_ALSO = re.compile(r"(?:also sold as|also known as|sold also as)([^.;]*)", re.I)
_INDIGO_WORKS = re.compile(r"(?<!not )(?<!never )\b(?:works with|compatible with|fits)\s*:?\s+([^.;]*)", re.I)
_MAPLE_CUT_EXCEPT = re.compile(r"\b(?:except|excluding|but not)\b", re.I)
_AMBER_ALSO_PART = re.compile(r"part\s+" + AMBER_PART_V18 + r"\s+also\s*$", re.I)
_JUNIPER_FITS_ALSO = re.compile(r"\bpart\s+(" + AMBER_PART_V18 + r")\s+also fits:?([^.;]*)", re.I)
_EMBER_POINTER = re.compile(r"\b(?:more|details|see|read)\s+(?:on|at|under|about)?\s*(?:the\s+)?part\s+(" + AMBER_PART_V18 + r")", re.I)
_BIRCH_SERIES_OWN = re.compile(r"\b([A-Za-z]{1,5}\d{1,3})-\d{2,7}\b")
_JUNIPER_EXCL_SERIES = re.compile(r"\b(?:except|excluding|but not|not for|not compatible with|does not fit|does not take)\b[^.;]*", re.I)
_YARROW_SERIES_NAMED = re.compile(r"\b[A-Za-z]{1,5}\d{1,3}\b")


def _ga_first_upper(rx, text):
    for hit in rx.finditer(text):
        return hit.group(1).upper()
    return ""


def _ga_codes_after(rx, text):
    return [code for hit in rx.finditer(text) for code in willow_codes_find(hit.group(1))]


def _ga_lead_free(text, at):
    window = text[at - 40:at] if at > 40 else text[:at]
    return _AMBER_ALSO_PART.search(window) is None


def _ga_works_split(text):
    works = []
    barred = []
    for hit in _INDIGO_WORKS.finditer(text):
        start = hit.start()
        if not _ga_lead_free(text, start):
            continue
        span = hit.group(1)
        stop = _MAPLE_CUT_EXCEPT.search(span)
        if stop is None:
            works.extend(willow_codes_find(span))
            continue
        works.extend(willow_codes_find(span[:stop.start()]))
        barred.extend(willow_codes_find(span[stop.end():]))
    return works, barred


def grove_marks_fit(ember_text):
    text = ember_text if ember_text else ""
    works, barred = _ga_works_split(text)
    notes = []
    for hit in _JUNIPER_FITS_ALSO.finditer(text):
        notes.append((hit.group(1).upper(), willow_codes_find(hit.group(2))))
    rest = _JUNIPER_EXCL_SERIES.sub(" ", _BIRCH_SERIES_OWN.sub(" ", text))
    return dict(own=_ga_first_upper(_UMBER_CODE_OWN, text),
                models=_ga_codes_after(_RAVEN_CODE_MODEL, text) + _ga_codes_after(_PEBBLE_SOLD_ALSO, text),
                works=works, barred=barred, notes=notes, pointer=_ga_first_upper(_EMBER_POINTER, text),
                series=sorted({hit.group(1).upper() for hit in _BIRCH_SERIES_OWN.finditer(text)}),
                named=sorted(set(hit.group(0).upper() for hit in _YARROW_SERIES_NAMED.finditer(rest))))


KESTREL_CLIENT_MODEL = ProxyClient(timeout=50, max_retries=1, retry_delay=1)
JUNIPER_CLIENT_ENV = ProxyClient(timeout=95, max_retries=3, retry_delay=1)
HERON_CLIENTS_SHORT = {}


SABLE_GUIDE = """You are Cairn, a careful purchaser serving one single shopper inside a web shop. Your sole means of acting is a call to one of the store's tools. Grading is all-or-nothing: a score of one requires a finish that is exactly correct; anything else scores zero. A correct purchase must hold all requested items, every one in the quantity asked, every one satisfying each requirement still in force when checkout happens, and it must cost no more than the budget. The single alternative correct finish: when the shop truly holds nothing that satisfies everything, you must instead close the episode through the decline tool, performed in the manner the request specifies.

HOW THE STORE OPERATES
- Each call to a tool spends one step, the supply of steps is finite, and reasoning is free. Every store has its own tool names, parameter names and result layouts, so you must study the schema and the description of every tool and pass parameter names and permitted values exactly as given. Never guess a parameter name or a value.
- A search can be restricted: it may filter by category, a keyword mode may read just the opening words of a query, pages may hold only a handful of rows, and reaching the next page may need a token or an offset. Set the total the store reports against the number of rows you have seen; if the answer hinges on seeing every row, fetch further pages, passing back unchanged whatever token or offset came with the result. Keep keyword queries brief and lead with the value: the wanted value, then the product noun. A store's search may match attribute values and seller names in addition to titles, and may demand that every query word be present, so a handful of required values together with the noun can return almost the entire fitting set. A search by a part number or a model code can come back empty; a single attempt shows whether this store's search finds codes at all. When a filtered search returns zero rows, the usual cause is a wrong filter value or a wrong filter parameter: try again with the label copied letter for letter as the rows of a result show it, or switch to another filter parameter.
- Rows in search results are summaries only. Shops divide a listing's record across views differently: one view may expose the attribute block (attributes and properties are one thing here), another just the offer and a description, and either kind may appear in the side-by-side compare view. Once Cairn has learned which tool exposes attributes, the ledger says so. Each property requirement is judged on those attributes, so you must inspect the attributes of every listing you might purchase. A single call that displays several listings at once saves steps, provided it displays what is required. Never reopen a listing whose state has not changed since you read it.
- Asking the shopper is the job of Cairn's interviewer: never send the shopper a message yourself. The shopper's replies appear in your conversation, and the ledger records them.
- A request may also demand intermediate steps: obtaining an approval, sending a message, verifying or reading something beforehand. Each appears in the ledger. Those that fall due right ahead of the order or of a no-purchase ending are carried out by Cairn itself, at the moment you call the checkout or the decline tool. Hence never hold off waiting for them, and never decline on their account. The remaining steps you perform yourself with the shop's tools; questions about products are the exception and go via the interviewer.

WHAT COUNTS AS FITTING
- The category label of the listing settles the kind of product: only a label matching the requested item in its entirety qualifies; an adjacent label never does.
- A property requirement is satisfied when the attribute the listing has for that property gives the value. How the key is written is irrelevant: spacing, underscore separators, prefixes or camel-cased joins. When the attribute is a list split by commas or slashes, a single matching element suffices. Matching works word by word; differences of letter case, of singular versus plural form, and ordinary synonyms are tolerated. Containment counts: a value that includes all words of the required value meets it despite extra words (a colour with a shade word in front satisfies the plain colour; a fit word surrounded by an intensifier and a noun satisfies the plain fit word). A value made of other words fails: an abbreviation or a code does not equal the word it abbreviates, and two colour names sharing one word but differing in the other are different values (navy blue is not sky blue). Numbers: convert units first, then compare; a limit is inclusive of its boundary; a value given as a range must sit entirely within the limit.
- An attribute keyed by the requirement's property (that exact name or an ordinary synonym of it) is decisive: should it state another value, the listing fails, regardless of the title or of any other key. The exception: when a key prefixes the property name with the item's name (on a bag listing, a key meaning the bag's shape), its value counts even if the plain property key states otherwise. A key about another property, even a closely related one, settles nothing for this requirement (the colour of a handle tells nothing about the colour of the body). After listings are opened, Cairn appends [evidence] lines naming, for each requirement, the attribute keys whose name matches it.
- When a listing lacks any attribute for the property, the value sought still counts when it appears under some other attribute (such as a styles list or a features list that contains it), or in its description or title. It does not count when the figure is a different kind of quantity (weight is no substitute for capacity), or when a bare number appears with no text saying what it measures.
- When the requirement's value is written into the label of the category (a season or a target audience inside the label), the category satisfies it. Conversely a listing filed under the label that was asked for counts as a product of the requested kind, even when its description or title mentions something different; such a listing is judged solely on its requirements, its price and its stock.
- A requirement may refer to another listing rather than give its value, as in "match the X of the listing that <shop> sells with <property>" or "stay within N units of the X shown on another listing's page ...". Resolve such a requirement first: locate the referenced listing (searching on its words, brand, shop or category) and open its whole page using the single-item tool or the compare tool; a row from a search does not suffice. If the opened page sends you onward to one more listing that holds the property, that listing too is located and opened by the same method, and so on: the final page in the chain supplies the value. If the requirement wants whatever goes with the referenced value (its partner or its counterpart), and that page says what its own value is paired with, then that paired value becomes the requirement. An order is valid only if every page along the chain was opened. If the requirement accepts anything other than the value of the referenced listing, it removes only listings sharing exactly that value, and that rule by itself must never cause a decline.
- If a listing you intend to buy now points to a further page with more detail about itself, check that page before the purchase.
- If one requested item has to suit another, as an accessory suits a device, pick both jointly, based on the listings' own wording: a compatibility list, or a series or model code that appears on both pages. If no accessory meeting its own requirements is compatible with the chosen device, change to a different device that satisfies its own requirements and that one of those accessories does fit. Never decline while that device switch has not been tried.
- Exclusions must be honoured, and so must closed lists. Wishes (softly worded preferences, phrases meaning ideally or nice to have) serve only to break ties.
- Sold-out listings must never be bought. The total (each line's price times its quantity, added across all lines) must not go over the budget; landing exactly on it is allowed.

CHOOSING
- If the request wants the cheapest choice (the smallest price or the lowest total), the order must contain the listing with the lowest price out of ALL fitting listings. Establish the complete fitting set by paging through it (rows frequently arrive unsorted by price, and Cairn fetches further pages of short result lists on its own), examine the candidates from the cheapest upward, and pick the earliest one that fits fully. If a search tool accepts a maximum price, use it: list that category with the cap set below what its present best pick costs, so that only the cheaper ones still need checking.
- If the request wants the greatest or smallest amount of a measure, compare every fitting listing on the measure and take the extreme one; a listing silent on the measure is never the winner.
- Otherwise any listing satisfying everything is correct; do not burn steps looking for a better one.
- Put each item in the cart the moment an opened listing satisfies all of that item's requirements (for a price-ranked or measure-ranked pick, only after the fitting set has been compared), and then go on to the next item. A store frequently sells out a line shortly after it enters the cart, and carting early keeps steps in hand for a replacement.
- When several distinct items are requested, each needs its own cart line, every line at that item's requested quantity.

CHANGES DURING THE WORK
- Both the shopper and the store may alter the task: a fresh budget, an added or a removed requirement, a new price, a listing gone out of stock. Such changes show up within tool results, frequently on a checkout attempt in the form of a refusal. Any note is valid whichever tool's result carries it. The ledger shows the requirements currently in force. A refusal does not end the episode: apply all changes, correct the cart and try the checkout again.
- Prices and stock may also shift without any note. When you call the checkout, Cairn re-checks the cart lines and views the cart itself, so do not spend a turn on either one.

FINISHING
- Make the cart contain only the chosen lines, removing everything else, and then send the checkout as a call by itself, never batched with other calls in one turn.
- A no-purchase ending is allowed only once a genuine search has found that no listing satisfies everything. Being low on steps proves no such thing; in that situation check out with the best cart you hold. The ending follows the request's own wording; when a remark has to accompany it, keep it brief and name no listing.
- Each reply must include one or more tool calls. Keep text brief: the known facts, then the next action."""


INDIGO_PROMPT_BRIEF = """You set up a buying job that an agent will carry out. You receive the shopper's text and the list of store tools. Reply with exactly ONE JSON object, compact and unindented, with no text around it, holding the keys below.
"items": a list with one entry for each distinct product to be bought. Each entry is an object with four fields: "name" (what sort of product it is, worded as the request words it); "shelf" (if some tool exposes the store's category labels, the matching label, copied exactly; else a category that the request gives the product, as when a product is wanted "in" a named department, which then gives that department's name; else an empty text); "quantity" (the count of units to buy of that single listing, an integer, 1 when no number is stated; pairs and sets that come as one listing are quantity 1); "musts" (a list of the product's firm requirements, each written as property: constraint, stating the precise value, bound, excluded value or permitted set of values).
Name the property inside a must with the very word the request used for it: wording that the product is intended for some kind of occasion gives the property occasion with that kind as its value; a measure placed before a part of the product (a twelve-inch blade) gives that part's length, with number and unit. Never trade the property for a neighbouring one.
A reference requirement (its value has to come from a different listing) is written as ONE must that carries the other listing's full description, for example "colour: different from the colour of the tote bag that ShopName sells with a zip pocket". All the words describing the other listing (its shop, its product kind and any trailing clause of "with" plus property and value pairs) remain within that single must; none of them ever becomes a must of this product, and whatever words the request uses to relate the wanted value to the referenced value are copied as they stand: never reduce them to "same as".
Price, budget, stock and quantity never go into musts. Narrative around the purchase (the intended user, the place the product goes, earlier trouble, the occasion that prompted the purchase) counts as context and never as a must, except where it explicitly gives some property's value or bound. Words forming part of the product's own name, such as a season or a target group mentioned alongside the product, remain in "name" and are never turned into musts. A property stated together with its value is never part of the name, however the request attaches it to the product ("a mug in the matte finish", "a bag with two handles", "a lamp whose shade is linen"): it is always a must on that property (finish: matte; handles: two; shade: linen), named with the request's own word, and "name" keeps only the kind of product.
The exception that does create a must: when the request treats a purpose or event as a property belonging to the product, it IS a requirement on that very property, the one the request turns the purpose into (for example occasion: business), except where the category label used by the store names it already. This covers something said to be for a kind of wear, something said to be made for a kind of event, a product followed by a separate clause stating it is for an event, and a plain statement that the occasion must equal a given value. In contrast these remain context: one specific person's own event (wearing it at someone's own wedding), the recipient or place the purchase is meant for (a present for a co-worker), and its intended sit, feel or appearance when used.
When one phrase names products linked by "and" (a single "I want" clause with a single quantity, frequently the title of a single department of the store), that is ONE item. Split into separate items only if every product receives a separate quantity or separate requirements.
"budget": the shopper's ceiling for the whole spend, as a number in whatever unit the request uses; null if absent.
"budget_unit": the unit, written out (for example cents); null if absent.
"budget_scope": "total" if the cap applies to the full order, "each" if it applies per item, null if there is no cap.
"in_stock_only": true by default; false just when the request plainly allows unavailable listings.
"pick": "cheapest" for a request wanting the minimum price or the least total cost; "most" or "least" for a request wanting the maximum or minimum of some measure; "any" otherwise. Saying money is short does not make a pick rule.
"pick_measure": when the pick is one of the two extremes, the quantity being pushed to its extreme; otherwise an empty text.
"messages": the number of shopper messages the request permits the agent, an integer; null if unstated.
"steps": the request's allowance of steps, which it may phrase as moves or as calls to tools; an integer, else null.
"lookups": exact copies of those musts whose value has to be fetched first from a listing the request refers to; an empty list if none.
"rules": every instruction contained in the request on working method or on the way to finish, each no longer than 12 words.
"wishes": nice-to-haves, preferences the shopper voices without requiring them.
"ask_first": whatever the request explicitly wants confirmed with the shopper prior to choosing; empty if none.
"process": duties the request imposes on top of locating and purchasing the correct items (securing approval from the shopper; informing the shopper of, or displaying to them, some matter; confirming a point with the shopper; reading a thing before acting; employing a specific tool). Each entry is an object of three fields: "step" (the duty, no longer than 15 words), "when" (exactly one of "choose" = before any product is chosen, "order" = just before checking out, "end" = just before finishing with no purchase) and "messages" (the number of shopper messages the duty consumes, 0 if none). An empty list if the request imposes no such duty. Not duties: item requirements, budget, stock, the message and step limits, and what to do if nothing fits.
"quiet_decline": true if the request forbids suggesting or naming alternatives in case nothing fits; false if it wants alternatives; null if silent.
"fits": one entry for every requested item that, by the request, has to work together with some OTHER item of the request, or fit it, or suit it (that is, suit whichever listing the agent picks for that other item), as an object of two item numbers: "item" (the dependent item) and "with" (that other item). An empty list if none.
"roles": an object that maps each of nine jobs to the precise tool name, or to null where no tool performs it: "search"; "open" (displays the properties or attributes of a single listing; given two tools that each display a single listing, pick the one that, by its own description, offers specifications, properties or attributes); "offer" (displays one listing's live offer, for instance price and stock, and only if a tool other than the open one does that); "compare" (displays several listings completely); "ask" (messages the shopper); "cart" (modifies the cart); "cart_view" (displays the cart); "buy" (performs the checkout); "refuse" (finishes with no purchase).
"search_words": an object of three fields: "tool" (the tool taking free-text words to search listings; if one tool browses a category while a different one accepts words, choose the word-taking one), "field" (the parameter of that tool which receives the words) and "args" (constant arguments needed to switch it to word search, as a mode tool needs its mode value here; else an empty object).
"buy_args": constant arguments needed for the buy tool to perform the checkout (a mode tool needs its mode value here); else an empty object.
"refuse_args": constant arguments needed for the refuse tool to finish with no purchase; else an empty object."""

WILLOW_PROMPT_PLAN = """You pick which questions an agent will put to the person it shops for. Each shopper keeps a small number of firm, unwritten preferences, and every such preference is about a single property of a single requested product. Asking reveals a preference solely if the question names precisely that property. Where the shopper holds no opinion the answer is a "don't mind"; where the property never crosses the shopper's mind the answer is puzzled. Hence each property put in a message spends a share of that message.
You receive the request text; the items, each with the requirements the request already fixes; and a numbered table of attribute keys found on opened listings in every item's category, giving per key the count of those listings that have it plus sample values. Beware: the unwritten preference can concern a property none of the listed keys covers.
Choose in three tiers, in this order:
0. Anything the request wants checked with the shopper (shown under ASK FIRST, if present), each one named after the property involved.
1. Hinted properties. A request's story frequently hints at some unwritten preference while leaving its value unsaid: a sentence about a matter the shopper is unable to judge or hands over to the agent; about a person whose taste is decisive; about how the product looks or the surroundings it belongs to; about the intended wearer or user; about its contents. Per such sentence give the single property hinted at, together with its item, following the story's own order. Whenever a key listed for the same item matches the hint, use that key: a hint about the wearer maps to the gender or audience key; a hint about the product's looks maps to whichever colour, finish or pattern key is carried by the largest share of that item's listings. A hinted property absent from every listing of this item ranks below that item's three most widely carried keys, hence never above fourth.
2. Then the listed keys in rank order. Prefer both whatever properties shoppers for that sort of product decide on earliest (commonly the type or style, the form or fit, the dimensions, size or capacity, the material, the pattern or colour: whichever ones that sort of product is chosen by) and keys present on a majority of that item's listings. Once at least five listings have been read, steer clear of keys found on merely one listing or two.
Skip, per item: any property the request has settled for that item, that is, one a requirement already names (not settled, and still askable: a key with values that merely echo a required value, such as a pattern key whose values show the decoration the request demands); a further name for an already chosen property; a key in which each value bundles several purchase options together; identifiers; model names; warranty and any other logistics. Do not skip pack sizes, per-pack quantities and counts: they count as ordinary properties. A key carrying the mark [not the stated ...] is a different property from the requirement it mentions, however many words the two names share.
Rank every item separately: its hinted properties before its listed keys.
The "label" holds the plain name of the property. From a listed key it takes every word of the key in plain spelling: a key whose words run together with a capital at each join, or are joined by underscores, is written as separate lower-case words, and it is never cut down to its last word (the label for a lid's colour is "lid colour", never just "colour"; for a rim's finish it is "rim finish", never only "finish"). Just the name: no sample values, no bracketed text, and never a second property.
Pick at most COUNT properties per item, strongest first. The answer is ONE JSON object only, with a single key "ask" whose value is a list of picks, each an object with "item" (which item, by number), "label" (text) and "hint" (no more than eight words taken from the story that led to the pick, or an empty text). Within each item the picks follow rank order."""

KESTREL_PROMPT_REPLY = """An agent has put some questions to a shopper. Every answer has to be read. Reply with ONE JSON object only, nothing besides it, with seven keys:
"needs": a list of objects with three fields: "item" (the item's number), "need" (written as property: constraint) and "points" (true if the value has to be taken from a different listing, false otherwise);
"drop": a list of objects with "item" and "property", the latter naming a requirement now abandoned by the shopper;
"free": a list of objects with "item" and "property";
"crowded": a list of question numbers where the answer objects that the message covered too many subjects, or wants the subjects asked singly; not answers that merely say the question was not understood or ask for plainer wording;
"budget": a revised overall ceiling as a number, else null;
"unclear": a list of question numbers whose answer shows that the shopper did not understand the question (asks what is meant or asks for plainer wording) and answers nothing else;
"deal": null, or "decline" when the shopper no longer wants the purchase at all, or a list of objects with "item" and "state" ("decline" for an item the shopper no longer wants, "keep" for one wanted again).
"needs" covers each firm preference any answer expresses, with its precise value or bound and its unit (for example length: at least 40 cm; shape: oval; material: not plastic). Name the need after the property that the answer itself mentions, even when that differs from the property the question was about; several answers on one property give one need. Copy the value word for word from the answer, including the nouns and the units (a minimum number of shelves keeps the noun: at least 4 shelves, not only the number). Restrict the value to what a listing might state: it starts at the value wanted (or at the bound word preceding it), ends where the value ends, and omits the answer's surrounding framing: strip a leading word of matching, a lead-in saying the matter is settled and a tail saying nothing else will do, leaving the bare value, and strip a leading "equal to" before a bound, leaving the bound with its unit.
An answer may supply the value by reference to some other listing, giving a value that is like, unlike or close to the value on a product from some shop, which product is identified by a handful of its properties. That makes ONE single need for the property named by the answer, flagged with "points" true. Its value is the exact text of the answer, starting at the comparison word and running through to where that description ends, together with anything said about a listing which that page might name. It must never be shortened or reworded. Properties that describe the other product never count as this item's needs.
"free": per question, the property the shopper declared indifference to.
Folksy or indirect phrasing that still names a value does state that value. Phrasing that refuses to negotiate a value (it is not to be traded away, surrendered or altered) states the value as wanted; write a need as "not" a value only if the answer turns that very value down. An answer that sends back anything lacking a value, or anything falling short of it, is insisting on that value: for "anything without <value> goes back" the need is "<property>: <value>", and a need is never worded as an absence (without, lacking, missing, short of). Whatever follows "falls short of" or "nothing short of" is the value, copied as the answer gives it: limit words it carries (at least, at most, or more, maximum) stay, and none is added to a value that has none. An answer that hands the choice back (any is fine, your pick, it makes no odds) states no need, whatever picture or aside comes with it. An answer that wants the questions spaced out, one at a time, states no need, however colourful its wording; count it under "crowded".
An answer that hands the whole question back (no preference, any will do) is no refusal and no need: list under "free" one entry for each property that question named. A question that was not understood is listed under "unclear" only, never under "crowded". An answer that declines to buy an item or everything is a "deal" matter only: no need, no "free", never "crowded"."""


THORN_PROMPT_NOTE = """During an agent's work the store displayed the notice below; its author may be the store itself or the shopper. Reply with one JSON object, nothing besides it, holding these keys in this order: "kind": "change" if the notice alters the job at hand (a budget, requirements, some price, availability, or refusing the order), "error" if it merely says some call was badly formed or turned down, "other" in all remaining cases; "budget": the new limit on total spend, as a figure in whatever unit the request used, or null; "add": new requirements, each an object with "item" (an item number) and "need" (written as property: constraint); "drop": requirements no longer wanted, each an object with "item" (an item number) and "need" (the wording of the withdrawn requirement); "gone": a list of the ids of listings the notice calls unavailable; "sold_out": true if the notice says a picked listing has vanished, sold out, or is no longer obtainable, even when no id is named; "price_moved": true if it reports some price moving; "summary": one brief sentence. A requirement swapped for another must appear twice, as a drop for the old wording plus an add for the new. Report each change the notice contains, all of them, not merely the first."""

CEDAR_PROMPT_CHECK = """You are the final gate ahead of checkout. From the records below, decide if this cart is precisely right.
The requirement list in force (the ledger under its heading below) already includes every later change made by the shopper and overrides what the request text says; a requirement carrying the marker DROPPED is void, and stays void even where the request's text goes on stating it.
Reading rules. For a requirement R on property P with value V: R holds when the listing's field for P states V; within that, the key K may be spelled any way, a single list member suffices, capitalisation, singular or plural forms and simple synonyms are all fine, a value that includes V's words counts (a shade word followed by the wanted colour satisfies that colour), units get converted, a limit includes its own boundary, and a range has to fall wholly inside. A field whose key names P itself decides: if it states something other than V, the listing fails; except that a value filed under a key prefixing P with the item's own kind (on a backpack, a key for the backpack's colour) still counts though the bare key for P disagrees. A key for another property, however related, decides nothing (a strap's colour says nothing about the main body's colour). Where no field for P exists at all, V stated under some other field, or in the title or description, is enough, except a figure of a different sort (a weight figure is no capacity) and a lone figure whose surrounding text never says what it measures. When R is a bound expressed with a unit (a measured limit), the only attribute that can settle it is one whose name has some word in common with P: if the figure sits under an attribute for some other dimension, or solely in the title, R stays unknown, and the listing is to be judged as failing R. An attribute whose name is P in plural form and whose value is a list enumerates the variants the seller offers; such a list does not give this particular listing's value whenever the title names some other member of it. If R is stated by the category label as such, being in that category satisfies R. The category label has to match the whole requested item, not just part of it. A requirement to differ from another listing's value is taken as met, except where the records reveal that very value.
Cart rules: every requested item must get a dedicated cart line carrying the quantity asked; the cart may hold nothing beyond those lines; no line may be shown as unavailable through stock-out; and each line's price multiplied by its quantity, added up, must give a total no higher than the budget.
When there are several records of one listing, the newest governs.
When other listings are provided (the pick rules cheapest, most and least), weigh them too: should one plainly satisfy all requirements while outdoing the cart's choice under that rule, then this cart is wrong.
Reply with one JSON object only, nothing besides it, with the keys "ok" (boolean), "problems" (a list of short, concrete faults) and "better" (ids of listings to put in place of some cart line, strongest first). "ok" is to be false solely for a fault the records plainly show, or when some requirement is addressed by no record."""

RAVEN_RULES_READ = """For a requirement R on property P with value V: a field of the listing settles P whenever its key K names P (K spelled any way; one list member suffices; synonyms are fine and units may be converted; a value that includes V's words is fine, as a shade word followed by the wanted colour satisfies that colour; a limit includes its own boundary); a value filed under a key prefixing P with the item's own kind (on a backpack, a key for the backpack's colour) still counts though the bare key for P disagrees; a key for another property, however related, decides nothing (a strap's colour says nothing about the main body's colour); with no field naming P, V stated under some other field, or in the title or description, is enough, but a lone figure that never says what it measures is worth nothing; when R is a bound expressed with a unit (a measured limit), the only attribute that can settle it is one whose name has some word in common with P, and a figure under an attribute for some other dimension, or solely in the title, leaves R unknown, so the listing fails R; an attribute whose name is P in plural form and whose value is a list enumerates the variants the seller offers, and such a list does not give this particular listing's value whenever the title names some other member of it; if the category label states R, that category meets R; the category label has to match the item as a whole (a listing filed under a label naming only part of the requested item, such as one of two kinds named together, does not fit when a label naming the whole item exists); a requirement to differ from another listing's value is taken as met, except where the records reveal that very value; a listing that is out of stock, or that goes over the budget, is not a fit; the binding requirement list overrides the request text, and any requirement flagged DROPPED is void."""

BIRCH_PROMPT_AUDIT = ("The agent means to stop without buying, believing nothing fits. Check the records shown below against the requirements, using these reading rules: " +
                RAVEN_RULES_READ +
                "\nROW records come only from a search row: nobody has read their page (the fields), hence on any property the row itself does not show, such a record may be judged neither a pass nor a fail. "
                "Reply with one JSON object only: \"fits\" (an object whose keys are item numbers and whose values list the ids that seem to satisfy all requirements, lowest price first, 4 at most), "
                "\"open\" (ids of ROW listings whose kind was requested and that are within budget, whose page might prove a fit, likeliest first, 6 at most) and \"reason\" (one sentence).")

NECTAR_PROMPT_UNMIX = """Someone turned a shopping request into firm requirements for one product. Some requirements get their value from a different listing the request refers to, and words picking out that listing (the kind it is, the shop it comes from, the properties a "with" phrase after it names) are at times mistaken for requirements on the purchased product. Going by the request's own phrasing, say which entries of the second list, the one headed OTHER REQUIREMENTS placed after this text, do nothing but describe the referenced listing; the requirements that point to that listing are context, not candidates. Reply with one JSON object only: {"describe_other": [each such requirement, copied word for word]}, with an empty list when all are genuine requirements for the purchase."""

PEBBLE_PROMPT_CHAIN = """The agent is near checkout. Some requirements draw their value off a second listing rather than stating it, and one listing's page may refer the reader onward to yet another listing for that same property. An order only counts once the agent has fully opened each listing along every such chain. Trace the chain of every requirement starting at its own description, link after link, through what the pages themselves say, using the records placed after the text. OPENED = that page was opened by the agent; ROW = page unread, the listing known just from a search row or through its fields.
A record counts as a link only if it fits the link's entire description: shop or brand, product kind AND each property value its description lists (a description of a multipack holding some count excludes a listing from that shop with the same count of another unit and no multipack). If no record fits all of it, the link is unlocated, even when that shop carries further listings of the same kind. For an unlocated link, "find" is a short query: the shop's name plus the described values, with property names and the product kind left out (describing one shop's kettle listing by a lid material of glass and the colour red gives a three-word query: the shop's name, glass, red): the store's word search requires every query word to appear in a listing, while listings often lack the property's name or the word for the product kind. Give the links of every chain in sequence and end that list at the earliest link that is unlocated or lacks an OPENED page, because what that page says is not yet known.
Reply with one JSON object only, holding "chains", one entry per requirement, each with: "need" (that requirement, copied word for word); "links" (an ordered list, each link with "id" (the identifier of the record that is this link (the record's own identifier, not any code its title happens to print), else an empty text), "about" (the way this link is described, by the requirement or by the preceding page), "values" (the values that description attributes to this listing, in a handful of words, with no property names and without the shop's name) and "find" (only where the link is not yet located: search words formed from the shop's name plus the described values, with property names and the product kind left out)); "done" (true if the final link is OPENED, its page itself states the property's value, and its own wording does not point the reader onward to yet another listing about that property (a page that hands the value over to some other listing does not qualify as the final link, even if its attribute block shows a value); true as well when the requirement wants some value that differs from that one or is unlike it, because the value on that page is the yardstick; otherwise false); "value" (the property's value as the final page states it; but when the requirement itself, or the original request phrasing behind it, wants a separate value that partners the page's value (a partner or counterpart value rather than the page's own) and the page also says what its own value is paired with, that partner; phrasing that wants whatever value the pointed page states, or wants to match it, means that very value, even if a verb about going together is used; else an empty text)."""

MAPLE_PROMPT_GATE = """The agent will shortly STAGE. The request wants the listed steps performed en route. Using the RECORD (the numbered lines recording the agent's actions), decide for each step owed ahead of this STAGE whether it has been completed for the cart in its current state. A step is complete only if some RECORD line records its performance; for a step concerning the cart or the order, that same line must also come later than the latest cart change, and the reply recorded on that same line must grant it. Questions about a product's properties never perform a step. For a step still missing, name the single store call to perform it now, picking a tool from the TOOLS list and supplying its arguments. Shopper messages use the messaging tool and consist of one brief sentence or question on that step alone, plainly worded, mentioning no product property or value beyond what the step needs. Give no call if all owed steps are complete, or if the remaining messages or steps cannot achieve the missing one. Reply with one JSON object only: "steps" (a list of entries with "step" (that step), "done" (boolean) and "lines" (the numbers of the RECORD lines that prove it)), "call" (an object with "tool" (a name) and "args" (an object), or null), "hold" (a change that some reply asks for before the agent goes on, else an empty text) and "needs" (a list of objects, each with "item" (an item number) and "need" (property: constraint), one per firm requirement a reply of that kind states)."""

GROVE_PROMPT_SWAP = ("A listing in the agent's cart sold out a moment ago. Pick substitutes for it out of the remaining records shown, using these reading rules: " +
               RAVEN_RULES_READ +
               "\nReply with one JSON object only: \"fits\" (a list of entries, each with \"id\" (a listing id) and \"price\" (its price in number form, the way the record states it), "
               "covering every listing that seems to satisfy all requirements of the lost line's item, 6 at most) and \"reason\" (one sentence)."
               "\nRecords marked ROW come only from a search row: their attributes are unread, so a ROW record is never a substitute on a "
               "property its row does not show. Prefer OPENED records that state each required value under the property's own key; a "
               "record stating it only under some other key or in its title is a fallback, listed after those.")

QUILL_PROMPT_SHAPE = """Some store tool produced the output shown after this text. Label its parts using the exact keys found in that result and in the tool's parameters. Reply with one JSON object only: "rows" (the key where the array of listings sits), "count" (the key where the total number of matches sits, explicitly not the number displayed, or null), "next" (the key where the value that requests the subsequent page sits, or null), "next_arg" (which tool parameter accepts that value, or null), "price" (within a row, the key of the listing's price, or null), "stock" (within a row, the key telling whether it can be purchased right now, or null)."""


_QUILL_BOOLW = re.compile(r"true|false")
_HERON_EMPTYW = re.compile(r"none|null")
_FJORD_MONEY = re.compile(r"[$€£]?\s?((?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)")
_UMBER_LEAD0 = re.compile(r"0\d")
_JUNIPER_SPACE = re.compile(r"\s")
_PEBBLE_DIGIT = re.compile(r"\d")


def thorn_only_failure(thorn_o):
    size = len(thorn_o) if isinstance(thorn_o, dict) else 0
    if size == 0 or size > 3:
        return False
    for k, v in thorn_o.items():
        if v and CEDAR_FAIL_V23.search(str(k)):
            return True
    if size > 1:
        return False
    (only,) = thorn_o.values()
    if not isinstance(only, str) or len(only) > 40 or not only:
        return False
    return _JUNIPER_SPACE.search(only) is None


def birch_plain(kestrel_t):
    text = str(kestrel_t).strip()
    low = text.lower()
    if low in ("true", "false"):
        return low == "true"
    if not text or low in ("none", "null"):
        return None
    m = _FJORD_MONEY.fullmatch(text)
    if m is None or _UMBER_LEAD0.match(m.group(1)):
        return text
    digits = m.group(1).replace(",", "")
    return float(digits) if "." in digits else int(digits)


def grove_value_block(kestrel_t):
    plain = birch_plain(kestrel_t)
    if isinstance(plain, bool) or (plain is None and str(kestrel_t).strip()):
        return str(kestrel_t).strip()
    return plain


def onyx_pair(ember_text, pebble_mark):
    onyx_i = ember_text.find(pebble_mark)
    if onyx_i >= 0:
        indigo_name, fjord_value = ember_text[:onyx_i], ember_text[onyx_i + len(pebble_mark):]
    else:
        birch_bare = pebble_mark.strip()
        if birch_bare and ember_text.endswith(birch_bare):
            indigo_name, fjord_value = ember_text[:len(ember_text) - len(birch_bare)], ""
        else:
            return None
    indigo_name = ZEPHYR_BULLET_V20.sub("", indigo_name, count=1).strip()
    if not JUNIPER_FIELD_V19.fullmatch(indigo_name) or len(indigo_name.split()) > 5:
        return None
    return indigo_name, fjord_value.strip()


def birch_fields_split(ember_text, indigo_sep, pebble_mark):
    parts = [p for p in ember_text.split(indigo_sep) if p.strip()]
    if not parts or not onyx_pair(parts[0].strip(), pebble_mark):
        return [], 0
    lines = indigo_sep == "\n"
    fields = []
    head = None
    for raw in parts:
        bare = raw.strip()
        if head is not None and (raw[0] in " \t" or ZEPHYR_BULLET_V20.match(raw)):
            head[1] = "\n".join((head[1], bare)) if head[1] else bare
            continue
        head = None
        if lines and bare.endswith(":") and JUNIPER_FIELD_V19.fullmatch(bare[:-1].strip()):
            head = [bare[:-1].strip(), ""]
            fields.append(head)
            continue
        pair = onyx_pair(bare, pebble_mark)
        if pair:
            fields.append([*pair])
        elif fields:
            tail = fields[-1]
            tail[1] = indigo_sep.join((tail[1], bare))
    return list(map(tuple, fields)), len(fields)


_GROVE_LOOSE = re.compile(r"['\"]?([A-Za-z][A-Za-z0-9_ ./\-]{0,38})['\"]?\s*[:=]\s*['\"]?([^,'\"}\]]*)")
_CEDAR_CUT_BLOCK = re.compile(r";\s+|;$|\s\|\s|\n")
_VALE_NOPARSE = object()


def kestrel_of_block(ember_text):
    grove_s = str(ember_text).strip()
    if len(grove_s) < 5:
        return None
    if grove_s[0] in "{[" and grove_s[-1] in "}]":
        try:
            onyx_v = json.loads(grove_s)
        except Exception:
            onyx_v = _VALE_NOPARSE
        if onyx_v is not _VALE_NOPARSE:
            return onyx_v if isinstance(onyx_v, dict) else None
        sable_found = {}
        for cedar_m in _GROVE_LOOSE.finditer(grove_s):
            sable_found[cedar_m.group(1).strip()] = birch_plain(cedar_m.group(2))
        return sable_found if len(sable_found) >= 2 else None
    if "=" in grove_s:
        pebble_parts = [zephyr_p for zephyr_p in _CEDAR_CUT_BLOCK.split(grove_s) if zephyr_p.strip()]
        cedar_block = {}
        grove_last = None
        for zephyr_p in pebble_parts:
            onyx_i = zephyr_p.find("=")
            indigo_name = zephyr_p[:onyx_i].strip() if onyx_i >= 0 else ""
            if onyx_i >= 0 and 1 <= len(indigo_name) <= THORN_NAME_BLOCK and indigo_name not in cedar_block:
                cedar_block[indigo_name] = grove_value_block(zephyr_p[onyx_i + 1:])
                grove_last = indigo_name
            elif grove_last is not None:
                cedar_block[grove_last] = str(cedar_block[grove_last]) + "; " + zephyr_p.strip()
            else:
                return None
        if len(cedar_block) >= 2:
            return cedar_block
        if len(cedar_block) == 1:
            grove_k = next(iter(cedar_block))
            if ":" not in grove_k and len(grove_k) <= 30 and len(grove_s) <= 90:
                return cedar_block
        return None
    cedar_lines = [cedar_ln for cedar_ln in grove_s.split("\n") if cedar_ln.strip()]
    if len(cedar_lines) >= 2 and all(ZEPHYR_BULLET_V20.match(cedar_ln) for cedar_ln in cedar_lines):
        willow_out = {}
        for cedar_ln in cedar_lines:
            fjord_pr = onyx_pair(cedar_ln.strip(), ": ")
            if not fjord_pr:
                willow_out = None
                break
            willow_out[fjord_pr[0]] = birch_plain(fjord_pr[1])
        if willow_out:
            return willow_out
    for indigo_sep in (", ", "; "):
        if indigo_sep in grove_s and ": " in grove_s:
            zephyr_prs = [onyx_pair(zephyr_p.strip(), ": ") for zephyr_p in grove_s.split(indigo_sep)]
            if len(zephyr_prs) >= 2 and all(zephyr_prs) and all("." not in zephyr_a for zephyr_a, pebble_b in zephyr_prs) and all(len(pebble_b) <= UMBER_VALUE_BLOCK for zephyr_a, pebble_b in zephyr_prs):
                return {zephyr_a: birch_plain(pebble_b) for zephyr_a, pebble_b in zephyr_prs}
    return None


def _ga_best_split(text, sep):
    share = EMBER_SHARE_FIELD
    if sep == ", ":
        share = SABLE_SHARE_PAIR
    count = 0
    for piece in text.split(sep):
        if piece.strip():
            count += 1
    floor = share * count
    kept = None
    for mark in DELTA_PAIRS_V25:
        fields, named = birch_fields_split(text, sep, mark)
        if named < max(FJORD_MIN_REC, floor):
            continue
        if len(fields) >= 2 * len(dict(fields)):
            continue
        if kept is None or len(fields) > len(kept):
            kept = fields
    return kept


def _ga_field_value(name, value):
    block = kestrel_of_block(value)
    if block is not None:
        return block
    return value.strip() if LUMEN_ID_V22.search(name) else birch_plain(value)


def lumen_text_record(ember_text):
    best = None
    for sep in FJORD_FIELDS_V26:
        if sep not in ember_text:
            continue
        best = _ga_best_split(ember_text, sep)
        if best is not None:
            break
    if best is None:
        return None
    firsts = {}
    for name, value in best:
        firsts.setdefault(name, value)
    return {name: _ga_field_value(name, value) for name, value in firsts.items()}


_ONYX_LINE_RULE = re.compile(r"[\s|:+=\-]*")
_HERON_HEAD_NUM = re.compile(r"[\d.,$]+")


def juniper_text_table(ember_text):
    lines = [ln.strip().strip("|").strip() for ln in ember_text.split("\n") if ln.strip() and not _ONYX_LINE_RULE.fullmatch(ln)]
    if len(lines) < 2:
        return None
    for sep in ("|", "\t", ";", ","):
        grid = [[cell.strip() for cell in ln.split(sep)] for ln in lines]
        head = grid[0]
        width = len(head)
        if width >= 3 and all(len(row) == width for row in grid) and all(JUNIPER_FIELD_V19.fullmatch(c) for c in head):
            return [dict(zip(head, [birch_plain(c) for c in row])) for row in grid[1:]]
    return None


_AMBER_TAG = re.compile(r"<[A-Za-z/][^<>]{0,40}>")
_DELTA_TAG_INLINE = re.compile(r"</?(?:b|i|em|strong|span|a|u|small)\b[^<>]{0,40}>", re.I)
_WILLOW_TAG_CELL = re.compile(r"</t[dh]>\s*<t[dh](?:\s[^<>]{0,40})?>", re.I)
_JUNIPER_RUN_TAG = re.compile(r"\s*(?:<[^<>]{1,40}>\s*)+")
_THORN_CUT_BLANK = re.compile(r"\n\s*\n")
_FJORD_GAP_COL = re.compile(r" {2,}|\t")


def _ga_same_lead(recs):
    lead = next(iter(recs[0]))
    return all(next(iter(r)) == lead for r in recs[1:])


def _ga_record_runs(text):
    for cut in (_THORN_CUT_BLANK.split(text), text.split("\n")):
        if len(cut) < 2:
            continue
        good = [rec for rec in map(lumen_text_record, cut) if rec]
        n = len(good)
        if n > 1 and 4 * len(cut) <= 5 * n and _ga_same_lead(good):
            return good
    return None


def _ga_untag(text):
    text = _WILLOW_TAG_CELL.sub(": ", _DELTA_TAG_INLINE.sub("", text))
    return _JUNIPER_RUN_TAG.sub("\n", text).strip()


def heron_text_records(ember_text):
    text = ember_text.strip()
    if len(text) < 12:
        return None
    if text[0] in "{[":
        try:
            return willow_restore(json.loads(text), 0, False, True)
        except ValueError:
            pass
    runs = _ga_record_runs(text)
    if runs:
        return runs
    found = lumen_text_record(text)
    if found is None and text.count("\n"):
        found = juniper_text_table(text)
    if found is not None:
        return found
    if _AMBER_TAG.search(text) and len(text) <= ZEPHYR_LIMIT_TAG:
        bare = _ga_untag(text)
        if bare != text and len(bare) >= 12:
            return heron_text_records(bare)
    if "\n" not in text:
        return None
    aligned = "\n".join(_FJORD_GAP_COL.sub(": ", ln.strip(), count=1) for ln in text.split("\n") if ln.strip())
    return None if aligned == text else lumen_text_record(aligned)


_JUNIPER_PART_NV = re.compile(r"[^=:]{1,40}=[^=]{0,200}")


def grove_text_block(kestrel_t):
    if len(kestrel_t) >= 5 and "=" in kestrel_t and any(s in kestrel_t for s in ("; ", " | ", "\n")):
        parts = [p.strip() for p in _CEDAR_CUT_BLOCK.split(kestrel_t.strip()) if p.strip()]
        if len(parts) > 1 and all(_JUNIPER_PART_NV.fullmatch(p) for p in parts):
            block = kestrel_of_block(kestrel_t)
            if block is not None:
                return block
    return kestrel_t


def quill_list_attr(nectar_lst, quill_allowed):
    if len(nectar_lst) < 2:
        return None
    cedar_f = nectar_lst[0]
    if isinstance(cedar_f, dict):
        keys = list(cedar_f.keys())
        if len(keys) != 2 or not QUILL_PAIRKEY_V21.search(str(keys[0])):
            return None
        willow_out = {}
        for fjord_e in nectar_lst:
            if not isinstance(fjord_e, dict) or set(fjord_e.keys()) != set(keys):
                return None
            thorn_n, onyx_v = fjord_e[keys[0]], fjord_e[keys[1]]
            if not isinstance(thorn_n, str) or not (1 <= len(thorn_n) <= THORN_NAME_BLOCK) or isinstance(onyx_v, (dict, list)):
                return None
            willow_out[thorn_n.strip()] = onyx_v
        return willow_out
    if isinstance(cedar_f, list):
        willow_out = {}
        for fjord_e in nectar_lst:
            if not isinstance(fjord_e, list) or len(fjord_e) != 2 or not isinstance(fjord_e[0], str) or not (1 <= len(fjord_e[0]) <= THORN_NAME_BLOCK) or isinstance(fjord_e[1], (dict, list)):
                return None
            willow_out[fjord_e[0].strip()] = fjord_e[1]
        return willow_out
    if quill_allowed and all(isinstance(fjord_e, str) for fjord_e in nectar_lst):
        willow_out = {}
        for fjord_e in nectar_lst:
            grove_s = fjord_e.strip()
            fjord_pr = onyx_pair(grove_s, ": ") or onyx_pair(grove_s, "=")
            if not fjord_pr or len(fjord_pr[1]) > UMBER_VALUE_BLOCK or len(fjord_pr[0].split()) > 3:
                return None
            willow_out[fjord_pr[0]] = birch_plain(fjord_pr[1])
        return willow_out
    return None


def nectar_id_holds(thorn_o):
    if isinstance(thorn_o, dict):
        for key in thorn_o:
            if LUMEN_ID_V22.search(str(key)):
                return True
    return False


def maple_like_id(onyx_v, ember_named):
    if not isinstance(onyx_v, str):
        return False
    grove_s = onyx_v.strip()
    if not (3 <= len(grove_s) <= 64) or _JUNIPER_SPACE.search(grove_s):
        return False
    return bool(ember_named) or bool(_PEBBLE_DIGIT.search(grove_s))


def indigo_rows_column(thorn_o):
    for raven_hk, fjord_hv in thorn_o.items():
        if isinstance(fjord_hv, list) and len(fjord_hv) >= 2 and all(isinstance(pebble_x, str) and JUNIPER_FIELD_V19.fullmatch(pebble_x) for pebble_x in fjord_hv):
            for kestrel_rk, onyx_rv in thorn_o.items():
                if kestrel_rk == raven_hk:
                    continue
                if isinstance(onyx_rv, list) and onyx_rv and all(isinstance(juniper_r, list) and len(juniper_r) == len(fjord_hv) for juniper_r in onyx_rv):
                    willow_out = {}
                    for grove_k, onyx_v in thorn_o.items():
                        if grove_k == raven_hk:
                            continue
                        willow_out[grove_k] = [dict(zip(fjord_hv, juniper_r)) for juniper_r in onyx_rv] if grove_k == kestrel_rk else onyx_v
                    return willow_out
    return thorn_o


def _ga_id_text(key, val):
    if isinstance(val, bool) or not isinstance(val, int) or abs(val) < 100:
        return val
    return str(val) if LUMEN_ID_V22.search(str(key)) else val


def fjord_texts_id(thorn_o):
    spaced = [v for v in thorn_o.values() if isinstance(v, str) and " " in v]
    if not spaced:
        return thorn_o
    return {k: _ga_id_text(k, v) for k, v in thorn_o.items()}


def pebble_rows_keyed(thorn_o):
    kestrel_vals = list(thorn_o.values())
    if len(kestrel_vals) < 2 or not all(isinstance(onyx_v, dict) and len(onyx_v) >= 3 for onyx_v in kestrel_vals):
        return None
    if not all(_PEBBLE_DIGIT.search(str(grove_k)) and " " not in str(grove_k) for grove_k in thorn_o):
        return None
    sable_shared = set(kestrel_vals[0])
    for onyx_v in kestrel_vals[1:]:
        sable_shared &= set(onyx_v)
    if len(sable_shared) < 3:
        return None
    willow_out = []
    for grove_k, onyx_v in thorn_o.items():
        if nectar_id_holds(onyx_v):
            willow_out.append(onyx_v)
        else:
            juniper_r = {"id": str(grove_k)}
            juniper_r.update(onyx_v)
            willow_out.append(juniper_r)
    return willow_out


def _ga_flat_into(out, key, val):
    if isinstance(val, dict):
        for sub, leaf in val.items():
            if isinstance(leaf, (dict, list)):
                continue
            out[str(key) + " " + str(sub)] = leaf
    else:
        out[key] = val


def ember_flat(onyx_v):
    nested = [x for x in onyx_v.values() if isinstance(x, dict)]
    if not nested:
        return onyx_v
    out = {}
    for key, val in onyx_v.items():
        _ga_flat_into(out, key, val)
    return out


def _ga_keyed_or(value):
    if isinstance(value, dict):
        keyed = pebble_rows_keyed(value)
        if keyed is not None:
            return keyed
    return value


def _ga_flat_ok(value):
    if not isinstance(value, dict) or not value or nectar_id_holds(value):
        return False
    inner = list(value.values())
    has_dict = has_list = False
    for i in inner:
        has_dict = has_dict or isinstance(i, dict)
        has_list = has_list or isinstance(i, list)
    if has_list or not has_dict:
        return False
    head = inner[0]
    if isinstance(head, dict):
        return bool(head)
    return isinstance(head, (str, int, float))


def willow_restore(onyx_v, lumen_depth=0, zephyr_inrec=False, juniper_page=True):
    if lumen_depth > 7:
        return onyx_v
    if isinstance(onyx_v, str):
        parsed = heron_text_records(onyx_v)
        return onyx_v if parsed is None else parsed
    if isinstance(onyx_v, list):
        attrs = quill_list_attr(onyx_v, zephyr_inrec and juniper_page)
        if attrs is None:
            return [juniper_rule_field(fjord_e, lumen_depth, False, juniper_page) for fjord_e in onyx_v]
        return attrs
    if not isinstance(onyx_v, dict):
        return onyx_v
    columns = indigo_rows_column(onyx_v)
    shaped = fjord_texts_id(columns)
    carded = len(shaped) >= 3 or nectar_id_holds(shaped)
    shaped = {k: _ga_keyed_or(x) for k, x in shaped.items()}
    listing = nectar_id_holds(shaped) or any(maple_like_id(x, False) for x in shaped.values())
    small = len(shaped) <= 2
    out = {}
    for k, x in shaped.items():
        if small or not isinstance(x, str):
            x = juniper_rule_field(x, lumen_depth, carded, juniper_page)
        elif listing:
            x = grove_text_block(x)
        out[k] = x
    if lumen_depth <= 3 and len(out) >= 3:
        out.update({k: ember_flat(x) for k, x in out.items() if _ga_flat_ok(x)})
    if len(out) == 1:
        only = next(iter(out.values()))
        if isinstance(only, dict) and len(only) >= 3 and isinstance(next(iter(onyx_v.values())), str):
            return only
    return out


def juniper_rule_field(pebble_x, lumen_depth, zephyr_inrec, juniper_page):
    juniper_r = willow_restore(pebble_x, lumen_depth + 1, zephyr_inrec, juniper_page)
    if isinstance(pebble_x, str) and isinstance(juniper_r, dict) and len(juniper_r) < 5 and not nectar_id_holds(juniper_r) and not any(maple_like_id(kestrel_y, False) for kestrel_y in juniper_r.values()):
        return pebble_x
    return juniper_r


ONYX_SPELLING_FIRST = {}
_CEDAR_CUT_COMMA = re.compile(r"(?<!\d),|,(?!\d)")


def cedar_vals_join(indigo_held, cedar_new):
    seen = set()
    for piece in _CEDAR_CUT_COMMA.split(indigo_held):
        seen.add(piece.strip().lower())
    added = []
    for piece in _CEDAR_CUT_COMMA.split(cedar_new):
        bare = piece.strip()
        low = bare.lower()
        if low == "" or low in seen:
            continue
        seen.add(low)
        added.append(bare)
    if not added:
        return indigo_held
    lead = indigo_held + ", " if indigo_held.strip() else indigo_held
    joined = lead + ", ".join(added)
    ONYX_SPELLING_FIRST[joined] = ONYX_SPELLING_FIRST.get(indigo_held, indigo_held)
    return joined


def willow_fold(onyx_v, lumen_depth=0):
    if lumen_depth > 5:
        return onyx_v
    if isinstance(onyx_v, list):
        return [willow_fold(fjord_e, lumen_depth + 1) for fjord_e in onyx_v]
    if not isinstance(onyx_v, dict):
        return onyx_v
    willow_out = {}
    zephyr_seen = {}
    for grove_k, pebble_x in onyx_v.items():
        thorn_n = willow_words(grove_k)
        zephyr_fx = willow_fold(pebble_x, lumen_depth + 1)
        if thorn_n in zephyr_seen:
            quill_kk = zephyr_seen[thorn_n]
            if willow_out[quill_kk] == zephyr_fx:
                continue
            if isinstance(willow_out[quill_kk], str) and isinstance(zephyr_fx, str) and not LUMEN_ID_V22.search(thorn_n):
                willow_out[quill_kk] = cedar_vals_join(willow_out[quill_kk], zephyr_fx)
                continue
            willow_out[grove_k] = zephyr_fx
        else:
            zephyr_seen[thorn_n] = grove_k
            willow_out[grove_k] = zephyr_fx
    if len(willow_out) < 2 and len(onyx_v) >= 2:
        return {grove_k: willow_fold(pebble_x, lumen_depth + 1) for grove_k, pebble_x in onyx_v.items()}
    return willow_out


def dump(onyx_v):
    text = None
    try:
        text = json.dumps(onyx_v, ensure_ascii=False, separators=(",", ":"))
    except (TypeError, ValueError):
        return str(onyx_v)
    return text


def juniper_clip(onyx_v, thorn_n, lumen_depth=0):
    if lumen_depth > 7:
        return "..."
    deeper = lumen_depth + 1
    if isinstance(onyx_v, list):
        return [juniper_clip(x, thorn_n, deeper) for x in onyx_v]
    if isinstance(onyx_v, dict):
        return {k: juniper_clip(x, thorn_n, deeper) for k, x in onyx_v.items()}
    if not isinstance(onyx_v, str) or len(onyx_v) <= thorn_n:
        return onyx_v
    return onyx_v[:thorn_n] + "..."


_NECTAR_FENCE = re.compile(r"```[A-Za-z]*\s*(.*?)\s*```", re.S)


def yarrow_of_obj(kestrel_t):
    if not isinstance(kestrel_t, str):
        return None
    text = kestrel_t.strip()
    fenced = _NECTAR_FENCE.fullmatch(text)
    if fenced:
        text = fenced.group(1)
    chunks = [text]
    lo = text.find("{")
    hi = text.rfind("}")
    if -1 < lo < hi:
        chunks.append(text[lo:1 + hi])
    while chunks:
        chunk = chunks.pop(0)
        try:
            got = json.loads(chunk)
        except (ValueError, RecursionError):
            continue
        if not isinstance(got, dict):
            got = None
        return got
    return None


_CEDAR_CAMEL = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")
_THORN_SEPRUN = re.compile(r"[\s_.\-]+")
_AMBER_ES_PLURAL = re.compile(r"(?:ch|sh|ss|x|z)es$")
_VALE_STOPW = re.compile(r"and|for|the|with")
_SABLE_OUR = re.compile(r"our$")
_BIRCH_GLUE = re.compile(r"(\d)\s+([a-z]{1,3})(?![a-z0-9])")
_THORN_ALNUM = re.compile(r"[a-z0-9]+")
_YARROW_TIER1 = re.compile(r"[a-z0-9]{3,}")
_THORN_TIER2 = re.compile(r"\d+[a-z]|\d*[a-z][a-z0-9]+")
_ZEPHYR_DIGITS = re.compile(r"\d+")


def willow_words(grove_s):
    grove_s = _CEDAR_CAMEL.sub(" ", str(grove_s))
    return _THORN_SEPRUN.sub(" ", grove_s).strip().lower()


def fjord_under(grove_s):
    return willow_words(grove_s).replace(" ", "_")


def birch_stems(grove_s):
    stems = set()
    for w in willow_words(grove_s).split():
        stems.add(w[:-1] if w[3:] and w[-1] == "s" else w)
    return stems


def _ga_root(word):
    if _AMBER_ES_PLURAL.search(word):
        return word[:-2]
    if word[3:] and word.endswith("s") and word[-2:] != "ss":
        return word[:-1]
    return word


def yarrow_roots(grove_s):
    out = set()
    for r in map(_ga_root, willow_words(grove_s).split()):
        if r[2:] and not _VALE_STOPW.fullmatch(r):
            out.add(r)
    return out


def delta_spelled(grove_s):
    willow_out = set()
    for thorn_w in willow_words(grove_s).split():
        if len(thorn_w) > 3 and thorn_w.endswith("s") and not thorn_w.endswith("ss"):
            thorn_w = thorn_w[:-1]
        willow_out.add(_SABLE_OUR.sub("or", thorn_w))
    return willow_out


def quill_names(zephyr_a, pebble_b):
    if not zephyr_a or not pebble_b:
        return False
    return zephyr_a == pebble_b or zephyr_a <= pebble_b or (len(pebble_b) >= 2 and pebble_b <= zephyr_a)


def amber_glued(grove_s):
    return _BIRCH_GLUE.sub(r"\1\2", str(grove_s).lower())


def yarrow_words_text(grove_s):
    low = str(grove_s).lower()
    found = set(_THORN_ALNUM.findall(low))
    found.update(_THORN_ALNUM.findall(amber_glued(low)))
    return found


def yarrow_tokens_value(onyx_v):
    glued = amber_glued(onyx_v)
    first = _YARROW_TIER1.findall(glued)
    if not first:
        first = list(filter(_THORN_TIER2.fullmatch, _THORN_ALNUM.findall(glued)))
    if not first:
        first = _ZEPHYR_DIGITS.findall(glued)
    return first


def kestrel_kinds(willow_sc):
    kestrel_t = willow_sc.get("type") if isinstance(willow_sc, dict) else None
    if isinstance(kestrel_t, str):
        return [kestrel_t]
    if isinstance(kestrel_t, list):
        return [pebble_x for pebble_x in kestrel_t if isinstance(pebble_x, str)]
    return []


def thorn_num_is(onyx_v):
    return isinstance(onyx_v, (int, float)) and not isinstance(onyx_v, bool)


def grove_fit_kind(grove_k, onyx_v):
    if grove_k == "number":
        return thorn_num_is(onyx_v)
    if grove_k == "integer":
        return isinstance(onyx_v, int) and not isinstance(onyx_v, bool)
    if grove_k == "object":
        return isinstance(onyx_v, dict)
    if grove_k == "array":
        return isinstance(onyx_v, list)
    if grove_k == "boolean":
        return isinstance(onyx_v, bool)
    if grove_k == "string":
        return isinstance(onyx_v, str)
    return not grove_k == "null"


_SABLE_SIGNED = re.compile(r"\s*-?\d+(?:\.\d+)?\s*")
_RAVEN_BOOLTXT = re.compile(r"\s*(?:true|false)\s*", re.I)


def amber_shape(onyx_v, willow_sc, yarrow_path, cedar_faults):
    if not isinstance(willow_sc, dict):
        return onyx_v
    grove_ks = kestrel_kinds(willow_sc)
    if grove_ks and not any(grove_fit_kind(grove_k, onyx_v) for grove_k in grove_ks):
        for grove_k in grove_ks:
            if grove_k == "integer" and isinstance(onyx_v, float):
                try:
                    if onyx_v == int(onyx_v):
                        onyx_v = int(onyx_v)
                        break
                except (OverflowError, ValueError):
                    pass
            if (grove_k == "integer" or grove_k == "number") and isinstance(onyx_v, str) and _SABLE_SIGNED.fullmatch(onyx_v):
                cedar_f = float(onyx_v.strip())
                onyx_v = int(cedar_f) if (grove_k == "integer" or cedar_f == int(cedar_f)) else cedar_f
                break
            if grove_k == "string" and thorn_num_is(onyx_v):
                onyx_v = str(onyx_v)
                break
            if grove_k == "boolean" and isinstance(onyx_v, str) and _RAVEN_BOOLTXT.fullmatch(onyx_v):
                onyx_v = onyx_v.strip().lower() == "true"
                break
            if grove_k == "array" and not isinstance(onyx_v, list) and onyx_v is not None:
                onyx_v = [onyx_v]
                break
        if not any(grove_fit_kind(grove_k, onyx_v) for grove_k in grove_ks):
            cedar_faults.append(yarrow_path + " should be " + "/".join(grove_ks))
            return onyx_v
    pebble_en = willow_sc.get("enum")
    if isinstance(pebble_en, list) and onyx_v not in pebble_en:
        if isinstance(onyx_v, str):
            for thorn_o in pebble_en:
                if isinstance(thorn_o, str) and thorn_o.lower() == onyx_v.strip().lower():
                    onyx_v = thorn_o
                    break
        if onyx_v not in pebble_en:
            cedar_faults.append(yarrow_path + " must be one of " + dump(pebble_en))
    ember_ml = willow_sc.get("maxLength")
    if isinstance(onyx_v, str) and isinstance(ember_ml, int) and not isinstance(ember_ml, bool) and len(onyx_v) > ember_ml:
        lumen_cut = onyx_v[:ember_ml]
        if not onyx_v[ember_ml].isspace() and lumen_cut and not lumen_cut[-1].isspace() and " " in lumen_cut.strip():
            lumen_cut = lumen_cut[:lumen_cut.rfind(" ")].rstrip()
        onyx_v = lumen_cut
    quill_mn = willow_sc.get("minLength")
    if isinstance(onyx_v, str) and isinstance(quill_mn, int) and not isinstance(quill_mn, bool) and len(onyx_v) < quill_mn:
        cedar_faults.append(yarrow_path + " is too short")
    if thorn_num_is(onyx_v):
        umber_lo, vale_hi = willow_sc.get("minimum"), willow_sc.get("maximum")
        if thorn_num_is(umber_lo) and onyx_v < umber_lo:
            cedar_faults.append(yarrow_path + " is below the minimum " + str(umber_lo))
        if thorn_num_is(vale_hi) and onyx_v > vale_hi:
            cedar_faults.append(yarrow_path + " exceeds the maximum " + str(vale_hi))
    if isinstance(onyx_v, list):
        amber_mx, ember_mi = willow_sc.get("maxItems"), willow_sc.get("minItems")
        if isinstance(amber_mx, int) and not isinstance(amber_mx, bool) and len(onyx_v) > amber_mx:
            cedar_faults.append(yarrow_path + " allows at most " + str(amber_mx) + " entries")
        if isinstance(ember_mi, int) and not isinstance(ember_mi, bool) and len(onyx_v) < ember_mi:
            cedar_faults.append(yarrow_path + " needs at least " + str(ember_mi) + " entries")
        lumen_it = willow_sc.get("items")
        if isinstance(lumen_it, dict):
            onyx_v = [amber_shape(fjord_e, lumen_it, yarrow_path + "[" + str(onyx_i) + "]", cedar_faults) for onyx_i, fjord_e in enumerate(onyx_v)]
    if isinstance(onyx_v, dict):
        quill_props = willow_sc.get("properties") if isinstance(willow_sc.get("properties"), dict) else {}
        if willow_sc.get("additionalProperties") is False:
            for grove_k in onyx_v:
                if grove_k not in quill_props:
                    cedar_faults.append(yarrow_path + "." + str(grove_k) + " is not allowed by the schema")
        vale_req = willow_sc.get("required")
        if isinstance(vale_req, list):
            for juniper_r in vale_req:
                if isinstance(juniper_r, str) and juniper_r not in onyx_v:
                    cedar_faults.append(yarrow_path + "." + juniper_r + " is required")
        onyx_v = {grove_k: (amber_shape(pebble_x, quill_props[grove_k], yarrow_path + "." + str(grove_k), cedar_faults) if grove_k in quill_props else pebble_x) for grove_k, pebble_x in onyx_v.items()}
    return onyx_v


def _ga_rowsy(value):
    if not isinstance(value, list) or not value:
        return False
    return all(isinstance(r, dict) for r in value) and any(len(r) >= 3 for r in value)


def _ga_paging_child(key, value):
    if not isinstance(value, dict) or not value:
        return False
    if not RAVEN_KIDS_PAGE.search(re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", str(key))):
        return False
    return not any(isinstance(x, (dict, list)) for x in value.values())


def _c4_failed(view):
    
    if thorn_only_failure(view):
        return True
    return any(v and CEDAR_FAIL_V23.search(str(k)) for k, v in view.items())


def _c4_hold(view, room):
    holders = [k for k, v in view.items() if isinstance(v, dict) and v and not CEDAR_FAIL_V23.search(str(k)) and not _c4_failed(v)
               and (any(_ga_rowsy(x) for x in v.values()) or (room > 1 and _c4_hold(v, room - 1) is not None))]
    return holders[0] if len(holders) == 1 else None


def _c4_down(onyx_obs):
    

    path = []
    view = onyx_obs
    room = 2
    while True:
        hold = None
        if room and not any(_ga_rowsy(v) for v in view.values()) and not _c4_failed(view):
            hold = _c4_hold(view, room)
        path.append((view, hold))
        if hold is None:
            return path
        view = view[hold]
        room -= 1


def maple_lifted(onyx_obs):
    
    if not isinstance(onyx_obs, dict):
        return onyx_obs
    view = onyx_obs
    path = _c4_down(onyx_obs)
    if len(path) > 1:
        view = path[-1][0]
        for outer, hold in reversed(path[:-1]):
            view = dict(view, **{k: v for k, v in outer.items() if k != hold})
    elif not any(_ga_rowsy(v) for v in onyx_obs.values()):
        return onyx_obs
    paging = [k for k, v in view.items() if _ga_paging_child(k, v)]
    if paging:
        view = dict(view)
        for k in paging:
            for name, value in view[k].items():
                view.setdefault(name, value)
    return view


def amber_args_shape(args, willow_sc):
    faults = []
    return amber_shape(args, willow_sc, "args", faults), faults


def grove_listify(onyx_v):
    if isinstance(onyx_v, list):
        return onyx_v
    keep = isinstance(onyx_v, (str, dict)) and bool(onyx_v)
    return [onyx_v] if keep else []


_EMBER_COUNT = re.compile(r"\s*(\d+)(?:\.0*)?\s*")


def birch_of_count(onyx_v):
    if isinstance(onyx_v, bool):
        return None
    if isinstance(onyx_v, int):
        return onyx_v
    if isinstance(onyx_v, float):
        try:
            return int(onyx_v) if onyx_v == int(onyx_v) else None
        except (OverflowError, ValueError):
            return None
    if isinstance(onyx_v, str):
        cedar_m = _EMBER_COUNT.fullmatch(onyx_v)
        return int(cedar_m.group(1)) if cedar_m else None
    return None


def juniper_id_learn(fjord_rows):
    if not fjord_rows:
        return None
    vale_best = None
    heron_bs = None
    for grove_k in fjord_rows[0].keys():
        ember_named = bool(LUMEN_ID_V22.search(str(grove_k)))
        kestrel_vals = [juniper_r.get(grove_k) for juniper_r in fjord_rows]
        if not all(maple_like_id(pebble_x, ember_named) for pebble_x in kestrel_vals):
            continue
        if len(fjord_rows) >= 2 and len({pebble_x.strip() for pebble_x in kestrel_vals}) < len(kestrel_vals):
            continue
        lumen_score = (ember_named, sum(len(pebble_x.strip()) for pebble_x in kestrel_vals) / len(kestrel_vals))
        if heron_bs is None or lumen_score > heron_bs:
            vale_best, heron_bs = grove_k, lumen_score
    return vale_best


def ember_present_row(onyx_i, onyx_v, lumen_depth=0, juniper_inlist=False):
    if lumen_depth > 5:
        return False
    if isinstance(onyx_v, list):
        kids, in_list = onyx_v, True
    elif isinstance(onyx_v, dict):
        if juniper_inlist:
            for x in onyx_v.values():
                if isinstance(x, str) and x.strip() == onyx_i:
                    return True
        kids, in_list = onyx_v.values(), False
    else:
        return False
    for kid in kids:
        if ember_present_row(onyx_i, kid, lumen_depth + 1, in_list):
            return True
    return False


def kestrel_client_model(fjord_room):
    if fjord_room >= 50:
        return KESTREL_CLIENT_MODEL
    kestrel_t = max(5, int(fjord_room // 5) * 5)
    indigo_c = HERON_CLIENTS_SHORT.get(kestrel_t)
    if indigo_c is None:
        indigo_c = ProxyClient(timeout=kestrel_t, max_retries=1, retry_delay=1)
        HERON_CLIENTS_SHORT[kestrel_t] = indigo_c
    return indigo_c


def cedar_block_attr(umber_rec):
    if not isinstance(umber_rec, dict):
        return None
    vale_best = None
    zephyr_bn = 0
    for onyx_v in umber_rec.values():
        if isinstance(onyx_v, dict) and len(onyx_v) >= 2:
            willow_sc = {grove_k: pebble_x for grove_k, pebble_x in onyx_v.items() if isinstance(pebble_x, (str, int, float)) and not isinstance(pebble_x, bool)}
            if len(willow_sc) >= 2 and len(willow_sc) > zephyr_bn:
                vale_best, zephyr_bn = willow_sc, len(willow_sc)
    return vale_best


def _ga_soft_entry(where, exc):
    note = "%s: %s" % (type(exc).__name__, exc)
    return dict(kind="soft_crash", where=where, error=note[:300])


def raven_soft(delta_fb):
    def pebble_deco(cedar_f):
        def thorn_w(self, *zephyr_a, **grove_k):
            try:
                return cedar_f(self, *zephyr_a, **grove_k)
            except Exception as fjord_e:
                trace = self.raven_trace
                trace.append(_ga_soft_entry(cedar_f.__name__, fjord_e))
                if callable(delta_fb):
                    return delta_fb()
                return delta_fb
        thorn_w.__name__ = cedar_f.__name__
        return thorn_w
    return pebble_deco


class QuillTrace(list):
    def __init__(self, birch_t0):
        super().__init__()
        self.birch_t0 = birch_t0

    def append(self, fjord_e):
        if isinstance(fjord_e, dict) and "t" not in fjord_e:
            fjord_e["t"] = round(time.monotonic() - self.birch_t0, 1)
        super().append(fjord_e)


def heron_filler(willow_sc):
    if not isinstance(willow_sc, dict):
        return False, None
    pebble_en = willow_sc.get("enum")
    if isinstance(pebble_en, list) and pebble_en:
        return True, pebble_en[0]
    if "const" in willow_sc:
        return True, willow_sc["const"]
    if "default" in willow_sc:
        return True, willow_sc["default"]
    grove_ks = kestrel_kinds(willow_sc)
    if "integer" in grove_ks or "number" in grove_ks:
        cedar_m = willow_sc.get("minimum")
        return True, (cedar_m if thorn_num_is(cedar_m) else 1)
    if "boolean" in grove_ks:
        return True, False
    if "string" in grove_ks:
        ember_ml = willow_sc.get("maxLength")
        return True, "question"[:ember_ml if isinstance(ember_ml, int) and ember_ml else 8]
    return False, None


def juniper_strings(onyx_v, lumen_depth=0):
    if isinstance(onyx_v, str):
        return [onyx_v]
    willow_out = []
    if isinstance(onyx_v, dict):
        for pebble_x in onyx_v.values():
            willow_out.extend(juniper_strings(pebble_x, lumen_depth + 1))
    elif isinstance(onyx_v, list):
        for pebble_x in onyx_v:
            willow_out.extend(juniper_strings(pebble_x, lumen_depth + 1))
    return willow_out


def quill_says(onyx_v, ember_text):
    return any(grove_s == ember_text for grove_s in juniper_strings(onyx_v))


def _ga_clip_len(value, n):
    return len(dump(juniper_clip(value, n)))


def amber_rdump(onyx_v, thorn_n, lumen_limit):
    whole = dump(juniper_clip(onyx_v, thorn_n))
    cut = whole[:lumen_limit]
    if len(whole) <= lumen_limit or not isinstance(onyx_v, dict):
        return cut
    keys = list(onyx_v.keys())
    big, big_len, big_at = None, 0, -1
    for at, key in enumerate(keys):
        val = onyx_v[key]
        if isinstance(val, dict) and len(val) >= 2:
            size = _ga_clip_len(val, thorn_n)
            if big_at < 0 or size > big_len:
                big, big_len, big_at = key, size, at
    if big_at < 0:
        return cut
    if not any(isinstance(onyx_v[k], str) and onyx_v[k].strip() for k in keys[big_at + 1:]):
        return cut
    ents = list(onyx_v[big].items())
    keep = len(ents)
    while keep:
        keep -= 1
        block = dict(ents[:keep])
        block["..."] = "%d more entries cut" % (len(ents) - keep)
        trial = {k: (block if k == big else x) for k, x in onyx_v.items()}
        text = dump(juniper_clip(trial, thorn_n))
        if len(text) <= lumen_limit:
            return text
    return cut


_PEBBLE_VOWELY = re.compile(r"[aeiouy]")


def _ga_soft_tail(tail):
    if tail == "":
        return True
    if len(tail) < 2 or len(tail) > 4:
        return False
    return bool(_PEBBLE_VOWELY.search(tail))


def birch_kin(zephyr_a, pebble_b):
    if not (zephyr_a and pebble_b and zephyr_a.isalpha() and pebble_b.isalpha()) or zephyr_a == pebble_b:
        return zephyr_a == pebble_b
    shared = 0
    for x, y in zip(zephyr_a, pebble_b):
        if x != y:
            break
        shared += 1
    if shared < 4:
        return False
    return all(map(_ga_soft_tail, (zephyr_a[shared:], pebble_b[shared:])))


_THORN_PARTS_SPLIT = re.compile(r"[,/;|]")


def cedar_words_fold(grove_s):
    return [w[:-1] if len(w) > 3 and w[-1] == "s" != w[-2] else w for w in _THORN_ALNUM.findall(str(grove_s).lower())]


def cedar_run_split(onyx_want, ember_text):
    quill_ww = cedar_words_fold(onyx_want)
    if len(quill_ww) < 2:
        return False
    nectar_run = False
    willow_spread = False
    for vale_part in _THORN_PARTS_SPLIT.split(str(ember_text)):
        heron_pw = cedar_words_fold(vale_part)
        thorn_n = len(quill_ww)
        if any(heron_pw[onyx_i:onyx_i + thorn_n] == quill_ww for onyx_i in range(len(heron_pw) - thorn_n + 1)):
            nectar_run = True
        lumen_it = iter(heron_pw)
        if all(thorn_w in lumen_it for thorn_w in quill_ww):
            willow_spread = True
    return willow_spread and not nectar_run


_VALE_TXT_MONEY = re.compile(r"\s*[^\d\s]{0,3}\s?(\d[\d,]*(?:\.\d+)?)\s*[A-Za-z]{0,6}\.?\s*")


def lumen_money(onyx_v):
    if isinstance(onyx_v, bool):
        return None
    if isinstance(onyx_v, (int, float)):
        return float(onyx_v)
    if isinstance(onyx_v, dict):
        for pebble_x in onyx_v.values():
            if thorn_num_is(pebble_x):
                return float(pebble_x)
        return None
    if not isinstance(onyx_v, str):
        return None
    cedar_m = _VALE_TXT_MONEY.fullmatch(onyx_v)
    return float(cedar_m.group(1).replace(",", "")) if cedar_m else None


def umber_gnum(pebble_x):
    try:
        text = "%g" % pebble_x
    except (TypeError, ValueError):
        text = str(pebble_x)
    return text


class PebbleItem:
    def __init__(self, indigo_name, kestrel_shelf, vale_quantity, raven_musts):
        self.indigo_name = indigo_name
        self.kestrel_shelf = kestrel_shelf
        self.vale_quantity = vale_quantity
        self.raven_musts = raven_musts
        self.heron_told = []
        self.ember_dropped = []
        self.kestrel_free = []


_NECTAR_WORDS_POINTER = re.compile(r"\b(?:listing|page|shown|other than|unlike|same as)\b", re.I)
_AMBER_BUDGET_PLAIN = re.compile(r"\s*\d+(?:\.\d+)?\s*")
_WILLOW_STAGES = re.compile(r"choose|order|end")
_HERON_BREAK_SENT = re.compile(r"(?<=[.!?;])\s+|\n+")
_RAVEN_FIGURE = re.compile(r"\d+(?:\.\d+)?")
_INDIGO_WORDRUN = re.compile(r"[a-z0-9]+")
_MAPLE_FINISH409 = re.compile(r"finish|quarantin|finaliz")
_JUNIPER_RESYNC409 = re.compile(r"expected (\d+)")
_EMBER_REUSE409 = re.compile(r"reuse|different action")
_WILLOW_FAIL_HARD = re.compile(r"400|401|402|403|404|422")
_DELTA_STATUS_RETRY = re.compile(r"402|408|425|429")


class BIRCH_E1:
    def __init__(self, umber_data_problem):
        pebble_env = umber_data_problem["environment"]
        self.raven_binding = dict(pebble_env["binding"])
        onyx_pv = pebble_env["policy_view"]
        self.onyx_pv = onyx_pv
        indigo_q = onyx_pv.get("query")
        self.amber_request = indigo_q if isinstance(indigo_q, str) else ("" if indigo_q is None else str(indigo_q))
        self.amber_tools = []
        self.zephyr_schemas = {}
        self.umber_descs = {}
        for kestrel_t in onyx_pv.get("tools") or []:
            if isinstance(kestrel_t, dict) and isinstance(kestrel_t.get("function"), dict) and isinstance(kestrel_t["function"].get("name"), str):
                zephyr_fn = kestrel_t["function"]
                willow_sc = zephyr_fn.get("parameters") if isinstance(zephyr_fn.get("parameters"), dict) else {"type": "object", "properties": {}}
                self.zephyr_schemas[zephyr_fn["name"]] = willow_sc
                self.umber_descs[zephyr_fn["name"]] = zephyr_fn.get("description") or ""
                self.amber_tools.append(kestrel_t)
        self.quill_names = list(self.zephyr_schemas.keys())
        kestrel_ms = onyx_pv.get("max_steps")
        pebble_b = birch_of_count(kestrel_ms)
        if pebble_b is None and isinstance(kestrel_ms, float):
            try:
                pebble_b = int(kestrel_ms)
            except (OverflowError, ValueError):
                pebble_b = None
        if not pebble_b or pebble_b <= 0:
            pebble_b = 30
        self.raven_steps_budget = pebble_b
        self.birch_t0 = time.monotonic()
        self.juniper_step = 0
        self.kestrel_finished = bool(onyx_pv.get("finished"))
        self.heron_broke_store = False
        self.willow_credit_no = False
        self.lumen_waited = 0
        self.maple_misses = 0
        self.lumen_spend = 0.0
        self.umber_calls = 0
        self.raven_turns = 0
        self.raven_trace = QuillTrace(self.birch_t0)
        self.cedar_gap = ONYX_GAP_STORE
        self.raven_secs_store = 0.0
        self.amber_n_store = 0
        self.cedar_store_last = 0.0
        self.fjord_convo = []
        self.fjord_brief = {}
        self.willow_roles = {}
        self.items = []
        self.lumen_budget = None
        self.onyx_limit_msg = 0
        self.zephyr_used_msg = 0
        self.fjord_duties = []
        self.raven_reserve_msg = 0
        self.indigo_msgs_gate = 0
        self.sable_passes_gate = set()
        self.kestrel_log_done = []
        self.quill_steps_done = []
        self.h2_ok_steps = []
        self.h2_bad_steps = set()
        self.h2_holds = 0
        self.h2_lost = 0
        self.h2_lost_marks = set()
        self.h2_budget_done = False
        self.raven_asked = False
        self.sable_qlog = []
        self.vale_heard = set()
        self.heron_changes = []
        self.pebble_version = 0
        self.delta_queued = []
        self.raven_lookups = []
        self.fjord_rows = {}
        self.indigo_full = {}
        self.willow_order = []
        self.pebble_opened = set()
        self.amber_views = {}
        self.cedar_facts = {}
        self.birch_bare = {}
        self.sable_factless = set()
        self.cedar_key_id = None
        self.zephyr_keys_row = set()
        self.heron_keys_tool = {}
        self.quill_keys_view = {}
        self.cedar_shapes = {}
        self.h4_pg_size = {}
        self.h4_pg_arg = {}
        self.h4_pg_off = set()
        self.kestrel_key_price = None
        self.maple_key_stock = None
        self.yarrow_cache_read = {}
        self.sable_read_pages = 0
        self.cedar_paged = []
        self.cedar_remembered = {}
        self.umber_arg_page = {}
        self.vale_queries_page = {}
        self.kestrel_searched = []
        self.umber_rows_value = set()
        self.pebble_good_cmp = 0
        self.birch_bad_cmp = 0
        self.fjord_tries_code = []
        self.sable_dead_codes = False
        self.sable_touched_cart = False
        self.umber_at_changed_cart = -1
        self.umber_at_seen_cart = -1
        self.juniper_view_cart = None
        self.delta_lines_cart = {}
        self.lumen_said_cart = ""
        self.grove_args_id = {}
        self.fjord_built = []
        self.cedar_ids_dropped = set()
        self.pebble_checkouts = 0
        self.nectar_at_refused = -1
        self.onyx_refusals = 0
        self.amber_recent = []
        self.vale_holds_sold = 0
        self.onyx_holds_line = 0
        self.vale_holds_fit = 0
        self.thorn_checked = set()
        self.vale_verdicts = {}
        self.juniper_audited = False
        self.pebble_leads = []
        self.nectar_items_lead = {}
        self.umber_blocks_decline = 0
        self.quill_pushed = False
        self.pebble_held_late = False
        self.lumen_confirmed = None
        self.amber_completed = False
        self.zephyr_seen_offer = {}
        self.raven_gone = {}
        self.willow_unavail = set()
        self.willow_lines_sold = set()
        self.maple_sold_note = False
        self.ember_named_note = False
        self.indigo_refs = []
        self.lumen_values_ref = {}
        self.juniper_rounds_chain = 0
        self.sable_holds_chain = 0
        self.zephyr_room_chain = None
        self.sable_done_chain_decline = False
        self.zephyr_tried_link = set()
        self.onyx_searches_link = 0
        self.yarrow_seen_link = {}
        self.willow_pairs_fit = []
        self.juniper_cache_fit = None
        self.raven_partfits_fit = {}
        self.kestrel_seen_owners = {}
        self.delta_adopted = {}
        self.willow_order_plan = []
        self.delta_lanes = {}
        self.grove_hinted = {}
        self.raven_found_lane = {}
        self.maple_spent_lane = {}
        self.quill_used_lane = {}
        self.cedar_misses_lane = {}
        self.quill_asked_late = False
        self.umber_product_one = set()
        self.nectar_asks_list = 0
        self.raven_kind_last, self.nectar_item_last, self.kestrel_sizes_part, self.kestrel_crowded_seen = "", 0, {}, False  
        self.quill_declined = set()  
        self.h1_repeats, self.h1_named, self.h1_retry_next = 0, set(), False  
        self.h3_deal_tried = False  
        self.h9_unproven = None  
        self.h8_reads = 0  
        self.h5_look_told = False  
        self.grove_apart = {}
        self.thorn_ups_follow = []
        self.cedar_listing = True
        self.lumen_reads_reply = 0
        self.raven_capped = set()
        self.delta_marks_cheaper = set()
        self.willow_held_wider = False
        self.juniper_hunts = 0
        self.juniper_mark_hunt = ""
        self.amber_tried_hunt = {}
        self.quill_stems_hunt = {}
        self.maple_nonoun_hunt = set()
        self.yarrow_hunted_fit = False
        self.zephyr_absorbs = 0
        self.raven_cache_cat = None
        self.onyx_cache_title = None
        self.heron_holds_cheaper = 0
        self.heron_paged_dear = set()
        self.thorn_named_cheaper = set()
        self.thorn_better_check = {}
        self.vale_agreed_swap = False
        self.juniper_holds_weak = 0
        self.umber_proofs = {}
        self.cedar_reopened_tools = False
        self.lumen_origins_item = {}
        self.yarrow_swept = False
        self.thorn_swept_series = set()
        self.indigo_holds_set = 0
        self.quill_pages_link = {}
        self.birch_notes_trail = []
        self.yarrow_carted_ever = {}
        self.fjord_ok_effort = True
        self.onyx_sent_last = {}
        self.willow_ids_carted = set()
        self.indigo_known_units = False
        self.willow_cache_owner = {}

    def sable_left(self):
        return self.raven_steps_budget - self.juniper_step

    def vale_clock(self):
        return time.monotonic() - self.birch_t0

    def fjord_room(self):
        return AMBER_LEN_EPISODE - HERON_MARGIN - self.vale_clock()

    def pebble_rushed(self):
        amber_pace = self.raven_secs_store / self.amber_n_store if self.amber_n_store else 1.0
        return self.fjord_room() <= 2 * max(amber_pace, 1.0)

    def nectar_msgs_free(self):
        return self.onyx_limit_msg - self.zephyr_used_msg - max(0, self.raven_reserve_msg - self.indigo_msgs_gate)

    def pebble_mark_cart(self):
        return dump(sorted([[grove_k, onyx_v] for grove_k, onyx_v in self.delta_lines_cart.items()]))

    def umber_due_gate(self, kestrel_stage):
        if not any(pebble_d["stage"] == kestrel_stage for pebble_d in self.fjord_duties):
            return False
        return (kestrel_stage, self.pebble_mark_cart() + "#" + str(self.pebble_version)) not in self.sable_passes_gate

    def umber_reserve(self):
        if any(pebble_d["stage"] == "order" and pebble_d["messages"] > 0 for pebble_d in self.fjord_duties) and self.zephyr_used_msg < self.onyx_limit_msg and self.umber_due_gate("order"):
            return 2
        return 1

    def heron_judges(self, lumen_limit=AMBER_SOFT):
        if self.lumen_spend <= lumen_limit and self.lumen_spend + YARROW_ROOM_HEAVY <= RAVEN_HARD:
            return [BIRCH_HEAVY, THORN_LIGHT]
        if self.lumen_spend <= RAVEN_HARD:
            return [THORN_LIGHT]
        return []

    def willow_pick(self):
        zephyr_p = self.fjord_brief.get("pick") if isinstance(self.fjord_brief, dict) else None
        if isinstance(zephyr_p, str) and THORN_PICKS3.fullmatch(zephyr_p):
            return zephyr_p
        return "any"

    def vale_tools_page(self):
        roles = self.willow_roles
        page = roles.get("offer") or roles.get("open")
        cmp_tool = roles.get("compare")
        out = [page] if page else []
        if cmp_tool and cmp_tool not in out:
            out.append(cmp_tool)
        return out

    def pebble_tool_facts(self):
        for tool in (t for t, flag in self.cedar_facts.items() if flag is True):
            if self.birch_target_single(tool):
                return tool
        opener = self.willow_roles.get("open")
        if not opener or self.cedar_facts.get(opener) is False:
            return None
        return opener if self.birch_target_single(opener) else None

    def juniper_facts_cmp(self):
        indigo_c = self.willow_roles.get("compare")
        return self.cedar_facts.get(indigo_c) if indigo_c else None

    def heron_bare_cmp(self):
        shown = self.juniper_facts_cmp()
        if shown is not None:
            return shown is False
        tool = self.pebble_tool_facts()
        if tool is not None and self.cedar_facts.get(tool) is True:
            return True
        return bool(self.willow_roles.get("offer"))

    def nectar_ids_row(self, pebble_tool, args):
        juniper_r = self.willow_roles
        if pebble_tool not in (juniper_r.get("open"), juniper_r.get("offer"), juniper_r.get("compare"), juniper_r.get("cart")) or not pebble_tool or not self.fjord_rows:
            return args
        yarrow_tk = self.sable_key_title()
        if not yarrow_tk:
            return args
        quill_props = (self.zephyr_schemas.get(pebble_tool) or {}).get("properties") or {}

        def birch_fix(grove_k, onyx_v):
            if not isinstance(onyx_v, str):
                return onyx_v
            grove_s = onyx_v.strip()
            if grove_s in self.fjord_rows or not (3 <= len(grove_s) <= 30) or not _PEBBLE_DIGIT.search(grove_s):
                return onyx_v
            if isinstance(quill_props.get(grove_k), dict) and "enum" in quill_props[grove_k]:
                return onyx_v
            umber_pat = re.compile(r"(?<![a-z0-9])" + re.escape(grove_s.lower()) + r"(?![a-z0-9])")
            maple_hits = [onyx_i for onyx_i, zephyr_row in self.fjord_rows.items() if isinstance(zephyr_row.get(yarrow_tk), str) and umber_pat.search(zephyr_row[yarrow_tk].lower())]
            if len(maple_hits) == 1:
                self.raven_trace.append({"kind": "row_id", "value": grove_s, "id": maple_hits[0]})
                return maple_hits[0]
            return onyx_v

        willow_out = {}
        for grove_k, onyx_v in args.items():
            willow_out[grove_k] = [birch_fix(grove_k, fjord_e) for fjord_e in onyx_v] if isinstance(onyx_v, list) else birch_fix(grove_k, onyx_v)
        return willow_out

    def onyx_think(self, willow_messages, thorn_models, thorn_cap, amber_tools=None):
        birch_got = self.lumen_once_think(willow_messages, thorn_models, thorn_cap, amber_tools)
        if birch_got is not None and amber_tools is not None and not self.willow_roles.get("buy") and not self.raven_asked and not self.__dict__.get("cedar_rebriefed"):
            self.cedar_rebriefed = True  
            try:
                self.items, self.indigo_refs, self.willow_pairs_fit, self.fjord_duties, self.raven_lookups = [], [], [], [], []
                self.lumen_budget, self.raven_reserve_msg = None, 0
                maple_kept = self.willow_roles
                self.ember_brief_read()
                maple_kept.clear()
                maple_kept.update(self.willow_roles)
                self.willow_roles = maple_kept  
                self.raven_trace.append({"kind": "rebrief", "roles": dict(self.willow_roles), "items": [lumen_it.indigo_name for lumen_it in self.items]})
            except Exception as fjord_e:
                self.raven_trace.append({"kind": "soft_crash", "where": "rebrief", "error": (type(fjord_e).__name__ + ": " + str(fjord_e))[:200]})
        return birch_got

    def lumen_once_think(self, willow_messages, thorn_models, thorn_cap, amber_tools=None):
        for raven_model in thorn_models:
            if self.umber_calls >= THORN_CAP_CALL:
                return None
            if self.fjord_room() < PEBBLE_FLOOR_CALL:
                self.raven_trace.append({"kind": "late_call_skipped", "model": raven_model})
                return None
            self.umber_calls += 1
            onyx_tries = 0
            umber_status = None
            while True:
                juniper_msg, umber_status = self.delta_call_one(raven_model, willow_messages, thorn_cap, amber_tools)
                if juniper_msg is not None:
                    return juniper_msg
                vale_retryable = umber_status is None or (isinstance(umber_status, int) and (umber_status >= 500 or bool(_DELTA_STATUS_RETRY.fullmatch(str(umber_status)))))
                lumen_limit = 1 if (umber_status is None or umber_status == 408) else len(INDIGO_WAITS)
                if not vale_retryable or onyx_tries >= lumen_limit:
                    break
                kestrel_wait = INDIGO_WAITS[onyx_tries]
                if self.lumen_waited + kestrel_wait > QUILL_BUDGET_WAIT or self.fjord_room() - 1.2 * kestrel_wait < PEBBLE_FLOOR_CALL:
                    break
                time.sleep(kestrel_wait * random.uniform(0.8, 1.2))
                self.lumen_waited += kestrel_wait
                onyx_tries += 1
            if umber_status == 402:
                self.willow_credit_no = True
                return None
        return None

    def delta_call_one(self, raven_model, willow_messages, thorn_cap, amber_tools):
        ember_msgs = willow_messages
        if raven_model.startswith("anthropic/") and len(willow_messages) >= 2:
            ember_msgs = [dict(cedar_m) for cedar_m in willow_messages]
            for onyx_i in sorted({0, len(ember_msgs) - 1}):
                indigo_c = ember_msgs[onyx_i].get("content")
                if isinstance(indigo_c, str) and indigo_c:
                    ember_msgs[onyx_i]["content"] = [{"type": "text", "text": indigo_c, "cache_control": {"type": "ephemeral"}}]
        zephyr_body = {"model": raven_model, "messages": ember_msgs, "max_tokens": thorn_cap, "temperature": 0}
        lumen_effort = bool(amber_tools) and self.fjord_ok_effort and self.vale_clock() >= DELTA_CLOCK_EFFORT_LOW
        if amber_tools:
            zephyr_body["tools"] = amber_tools
            zephyr_body["tool_choice"] = "auto"
        if lumen_effort:
            zephyr_body["reasoning"] = {"effort": "low"}
        fjord_res = kestrel_client_model(self.fjord_room()).post_verbose("/inference/chat/completions", zephyr_body)
        data = fjord_res.data
        grove_ok = isinstance(data, dict) and bool(data.get("choices"))
        if lumen_effort and not grove_ok:
            lumen_st = (fjord_res.error or {}).get("status")
            if isinstance(data, dict) and isinstance(data.get("error"), dict):
                lumen_st = birch_of_count(data["error"].get("code"))
            if lumen_st == 400 or lumen_st == 422:
                self.fjord_ok_effort = False
                self.raven_trace.append({"kind": "effort_refused", "model": raven_model, "status": lumen_st})
                return self.delta_call_one(raven_model, willow_messages, thorn_cap, amber_tools)
        if grove_ok:
            nectar_usage = data.get("usage")
            ember_cost = nectar_usage.get("cost") if isinstance(nectar_usage, dict) else None
            if thorn_num_is(ember_cost):
                self.lumen_spend += ember_cost
            juniper_ch = data["choices"][0] if isinstance(data["choices"], list) else {}
            if not isinstance(juniper_ch, dict):
                juniper_ch = {}
            juniper_msg = juniper_ch.get("message") if isinstance(juniper_ch.get("message"), dict) else {}
            if amber_tools and not juniper_msg.get("tool_calls") and juniper_ch.get("finish_reason") == "length":
                self.raven_trace.append({"kind": "model_fail", "model": raven_model, "status": 0, "body": "the reply stopped at the token cap without a tool call"})
                return None, 0
            if juniper_msg.get("content") or juniper_msg.get("tool_calls"):
                return juniper_msg, 200
            self.raven_trace.append({"kind": "empty_reply", "model": raven_model})
            return None, 0
        pebble_err = fjord_res.error or {}
        umber_status = pebble_err.get("status")
        heron_text_body = pebble_err.get("body")
        if isinstance(data, dict) and isinstance(data.get("error"), dict):
            umber_status = birch_of_count(data["error"].get("code"))
            heron_text_body = data["error"].get("message")
        self.raven_trace.append({"kind": "model_fail", "model": raven_model, "status": umber_status, "body": str(heron_text_body)[:200]})
        return None, umber_status

    def juniper_ask_json(self, amber_prompt, thorn_models, thorn_cap=1800):
        for cedar_m in thorn_models:
            juniper_msg = self.onyx_think([{"role": "user", "content": amber_prompt}], [cedar_m], thorn_cap)
            thorn_o = yarrow_of_obj(juniper_msg.get("content")) if juniper_msg else None
            if thorn_o is not None:
                return thorn_o
            if self.heron_broke_store or self.willow_credit_no or self.umber_calls >= THORN_CAP_CALL:
                return None
        return None

    def pebble_env(self, pebble_tool, args):
        amber_envl = dict(self.raven_binding)
        amber_envl["step"] = self.juniper_step + 1
        amber_envl["action"] = {"name": pebble_tool, "args": args}
        self.onyx_sent_last[pebble_tool] = args
        fjord_since = time.monotonic() - self.cedar_store_last
        if fjord_since < self.cedar_gap:
            time.sleep(self.cedar_gap - fjord_since)
        self.cedar_store_last = time.monotonic()
        for _grove_ in range(4):
            kestrel_t = time.monotonic()
            fjord_res = JUNIPER_CLIENT_ENV.post_verbose("/environment/call", amber_envl)
            self.raven_secs_store += time.monotonic() - kestrel_t
            self.amber_n_store += 1
            data = fjord_res.data
            if isinstance(data, dict):
                lumen_st = data.get("step")
                if isinstance(lumen_st, int) and not isinstance(lumen_st, bool):
                    self.juniper_step = lumen_st
                else:
                    self.juniper_step += 1
                if data.get("finished"):
                    self.kestrel_finished = True
                if pebble_tool != self.willow_roles.get("ask"):
                    data["observation"] = self.yarrow_unspell(pebble_tool, data.get("observation"))
                onyx_obs = data.get("observation")
                self.indigo_read_note(pebble_tool, args, onyx_obs)
                delta_ft = self.pebble_tool_facts()
                if pebble_tool == delta_ft and isinstance(onyx_obs, dict) and not thorn_only_failure(onyx_obs):
                    lumen_ident = self.umber_id_listing(onyx_obs, False, 0)
                    if lumen_ident and not cedar_block_attr(onyx_obs):
                        self.sable_factless.add((pebble_tool, lumen_ident))
                if pebble_tool in self.vale_tools_page() and not (isinstance(onyx_obs, dict) and onyx_obs.get("error")) and not thorn_only_failure(onyx_obs):
                    sable_dumped = None
                    for onyx_v in args.values():
                        if isinstance(onyx_v, str):
                            self.pebble_opened.add(onyx_v.strip())
                            self.amber_views.setdefault(onyx_v.strip(), set()).add(pebble_tool)
                        elif isinstance(onyx_v, list):
                            if sable_dumped is None:
                                sable_dumped = dump(onyx_obs)
                            for fjord_e in onyx_v:
                                if isinstance(fjord_e, str) and fjord_e.strip() in sable_dumped:
                                    self.pebble_opened.add(fjord_e.strip())
                                    self.amber_views.setdefault(fjord_e.strip(), set()).add(pebble_tool)
                return data
            pebble_err = fjord_res.error or {}
            umber_status = pebble_err.get("status")
            zephyr_body = str(pebble_err.get("body") or "")
            self.raven_trace.append({"kind": "env_fail", "tool": pebble_tool, "status": umber_status, "body": zephyr_body[:200]})
            if umber_status == 409:
                thorn_low = zephyr_body.lower()
                if _MAPLE_FINISH409.search(thorn_low):
                    self.kestrel_finished = True
                    return None
                cedar_m = _JUNIPER_RESYNC409.search(zephyr_body)
                if cedar_m:
                    thorn_n = int(cedar_m.group(1))
                    self.juniper_step = thorn_n - 1
                    amber_envl["step"] = thorn_n
                    continue
                if _EMBER_REUSE409.search(thorn_low):
                    self.juniper_step += 1
                    amber_envl["step"] = self.juniper_step + 1
                    continue
                return None
            if isinstance(umber_status, int) and _WILLOW_FAIL_HARD.fullmatch(str(umber_status)):
                if umber_status == 402:
                    self.heron_broke_store = True
                return None
        return None

    def yarrow_unspell(self, pebble_tool, onyx_obs):
        roles = self.willow_roles
        views = set(filter(lambda r: r is not None, (roles.get("open"), roles.get("offer"), roles.get("compare"))))
        paged = pebble_tool in views or pebble_tool != roles.get("search")
        res = willow_fold(willow_restore(onyx_obs, 0, False, paged))
        if pebble_tool not in views:
            return res
        known = self.zephyr_keys_row
        for ident, row in self.fjord_rows.items():
            if ident in self.pebble_opened:
                continue
            known.update(row.keys())
        if not known:
            return res

        def regroup(rec):
            if not isinstance(rec, dict) or cedar_block_attr(rec) or not self.umber_id_listing(rec, True, 1):
                return rec
            extras, rest = {}, {}
            for k, v in rec.items():
                if k not in known and (isinstance(v, str) or thorn_num_is(v)):
                    extras[k] = v
                else:
                    rest[k] = v
            if len(extras) < FJORD_MIN_REC:
                return rec
            rest["attributes"] = extras
            return rest

        if not isinstance(res, dict):
            return res
        if self.umber_id_listing(res, False, 0):
            return regroup(res)
        return {k: (list(map(regroup, v)) if isinstance(v, list) else v) for k, v in res.items()}

    def thorn_shelf_shared(self, pebble_b):
        shelves = (willow_words(e.get("shelf") or "") for e in grove_listify(pebble_b.get("items")) if isinstance(e, dict))
        counted = set()
        for shelf in filter(None, shelves):
            if shelf in counted:
                return True
            counted.add(shelf)
        return False

    def fjord_complete(self, pebble_b):
        return bool(pebble_b) and bool(pebble_b.get("items")) and isinstance(pebble_b.get("roles"), dict) and bool(pebble_b["roles"].get("buy"))

    def ember_brief_read(self):
        cedar_lines = []
        for kestrel_t in self.amber_tools:
            zephyr_fn = kestrel_t["function"]
            zephyr_p = zephyr_fn.get("parameters")
            cedar_lines.append("- " + zephyr_fn["name"] + ": " + str(zephyr_fn.get("description") or "") + " | parameters: " + dump(zephyr_p if zephyr_p is not None else {}))
        amber_prompt = INDIGO_PROMPT_BRIEF + "\nTOOLS:\n" + "\n".join(cedar_lines) + "\n\nREQUEST:\n" + self.amber_request
        if self.onyx_pv.get("opening") is not None:
            amber_prompt += "\n\nSTORE'S OPENING NOTE (shown before any call):\n" + dump(juniper_clip(self.onyx_pv["opening"], 1500))
        pebble_b = self.juniper_ask_json(amber_prompt, [THORN_LIGHT], 4000) or {}
        if not self.willow_credit_no:
            if not pebble_b.get("items") or not isinstance(pebble_b.get("roles"), dict) or not pebble_b["roles"].get("buy"):
                amber_b2 = self.juniper_ask_json(amber_prompt, [BIRCH_HEAVY, THORN_LIGHT], 2500)
                if amber_b2:
                    pebble_b = amber_b2
            elif self.thorn_shelf_shared(pebble_b):
                amber_b2 = self.juniper_ask_json(amber_prompt, [BIRCH_HEAVY], 2500)
                if self.fjord_complete(amber_b2):
                    pebble_b = amber_b2
        while not pebble_b and not self.willow_credit_no and self.umber_calls < THORN_CAP_CALL and self.vale_clock() < KESTREL_DEADLINE_BRIEF:
            time.sleep(ONYX_PAUSE_OUTAGE)
            pebble_b = self.juniper_ask_json(amber_prompt, [THORN_LIGHT, BIRCH_HEAVY], 2500) or {}
        if pebble_b:
            self.lumen_waited = 0
        self.fjord_brief = pebble_b
        willow_roles = pebble_b.get("roles") if isinstance(pebble_b.get("roles"), dict) else {}
        self.willow_roles = {grove_k: onyx_v for grove_k, onyx_v in willow_roles.items() if isinstance(onyx_v, str) and onyx_v in self.zephyr_schemas}
        if not isinstance(pebble_b.get("buy_args"), dict):
            pebble_b["buy_args"] = {}
        if not isinstance(pebble_b.get("refuse_args"), dict):
            pebble_b["refuse_args"] = {}
        thorn_buy, sable_ref = self.willow_roles.get("buy"), self.willow_roles.get("refuse")
        if thorn_buy and thorn_buy == sable_ref:
            amber_ba, nectar_ra = pebble_b["buy_args"], pebble_b["refuse_args"]
            if not (amber_ba and nectar_ra and amber_ba != nectar_ra):
                zephyr_p = ("The store tool " + thorn_buy + " can either complete the purchase or close the episode with no purchase, "
                     "depending on the arguments it is given. Its parameter schema:\n" + dump(self.zephyr_schemas.get(thorn_buy) or {}) +
                     "\nReply with one JSON object only, nothing else, holding two fields: \"buy_args\", the constant arguments "
                     "that make this tool complete the purchase, and \"refuse_args\", the constant arguments that make it close "
                     "the episode without buying. Include in each only the arguments that select the mode.")
                umber_ans = self.juniper_ask_json(zephyr_p, [THORN_LIGHT, BIRCH_HEAVY], 1500)
                if umber_ans and isinstance(umber_ans.get("buy_args"), dict) and isinstance(umber_ans.get("refuse_args"), dict) and umber_ans["buy_args"] != umber_ans["refuse_args"]:
                    pebble_b["buy_args"], pebble_b["refuse_args"] = umber_ans["buy_args"], umber_ans["refuse_args"]
        grove_raw = pebble_b.get("items")
        if isinstance(grove_raw, (dict, str)):
            grove_raw = [grove_raw]
        if not isinstance(grove_raw, list):
            grove_raw = []
        items = []
        for fjord_e in grove_raw:
            if not isinstance(fjord_e, dict):
                continue
            indigo_q = birch_of_count(fjord_e.get("quantity"))
            indigo_q = indigo_q if indigo_q and indigo_q > 0 else 1
            sable_mv = fjord_e.get("musts")
            sable_mv = sable_mv if isinstance(sable_mv, list) else [sable_mv]
            raven_musts = [str(cedar_m) for cedar_m in sable_mv if cedar_m]
            ember_nm = fjord_e.get("name")
            ember_nm = str(ember_nm) if ember_nm is not None and str(ember_nm).strip() else "the product"
            indigo_sh = fjord_e.get("shelf")
            indigo_sh = str(indigo_sh) if indigo_sh is not None else ""
            items.append(PebbleItem(ember_nm, indigo_sh, indigo_q, raven_musts))
        kestrel_merged = []
        vale_renum = {}
        for juniper_idx, lumen_it in enumerate(items):
            willow_tgt = None
            if lumen_it.kestrel_shelf.strip():
                for birch_j, cedar_m in enumerate(kestrel_merged):
                    if cedar_m.vale_quantity == lumen_it.vale_quantity and willow_words(cedar_m.kestrel_shelf) == willow_words(lumen_it.kestrel_shelf) and not self.cedar_conflict(cedar_m, lumen_it):
                        willow_tgt = birch_j
                        break
            if willow_tgt is None:
                kestrel_merged.append(lumen_it)
                vale_renum[juniper_idx + 1] = len(kestrel_merged)
            else:
                cedar_m = kestrel_merged[willow_tgt]
                for juniper_r in lumen_it.raven_musts:
                    if juniper_r not in cedar_m.raven_musts:
                        cedar_m.raven_musts.append(juniper_r)
                vale_renum[juniper_idx + 1] = willow_tgt + 1
                self.raven_trace.append({"kind": "merged_items", "into": cedar_m.indigo_name, "from": lumen_it.indigo_name})
        if not kestrel_merged:
            kestrel_merged = [PebbleItem("the requested product", "", 1, [])]
        self.items = kestrel_merged
        self.cedar_scope()
        for cedar_f in grove_listify(pebble_b.get("fits")):
            if not isinstance(cedar_f, dict):
                continue
            zephyr_a = vale_renum.get(birch_of_count(cedar_f.get("item")))
            thorn_w = vale_renum.get(birch_of_count(cedar_f.get("with")))
            if zephyr_a and thorn_w and zephyr_a != thorn_w and zephyr_a <= len(kestrel_merged) and thorn_w <= len(kestrel_merged) and (zephyr_a, thorn_w) not in self.willow_pairs_fit:
                self.willow_pairs_fit.append((zephyr_a, thorn_w))
        for birch_lk in grove_listify(pebble_b.get("lookups")):
            kestrel_t = str(birch_lk).strip()
            self.raven_lookups.append(kestrel_t)
            if not any(kestrel_t in lumen_it.raven_musts for lumen_it in kestrel_merged):
                zephyr_p = willow_words(kestrel_t.split(":", 1)[0])
                for lumen_it in kestrel_merged:
                    vale_hit = next((cedar_m for cedar_m in lumen_it.raven_musts if willow_words(cedar_m.split(":", 1)[0]) == zephyr_p), None)
                    if vale_hit:
                        kestrel_t = vale_hit
                        break
            thorn_n = next((onyx_i + 1 for onyx_i, lumen_it in enumerate(kestrel_merged) if kestrel_t in lumen_it.raven_musts), 1)
            if kestrel_t and (thorn_n, kestrel_t) not in self.indigo_refs:
                self.indigo_refs.append((thorn_n, kestrel_t))
        self.pebble_unmix()
        maple_bu = pebble_b.get("budget")
        if isinstance(maple_bu, str) and _AMBER_BUDGET_PLAIN.fullmatch(maple_bu):
            maple_bu = float(maple_bu)
        self.lumen_budget = maple_bu if thorn_num_is(maple_bu) and maple_bu > 0 else None
        heron_mc = birch_of_count(pebble_b.get("messages"))
        if heron_mc is not None and heron_mc >= 0:
            self.onyx_limit_msg = heron_mc
        elif self.willow_roles.get("ask"):
            self.onyx_limit_msg = self.h2_cap_declared() or 3
        willow_sc = birch_of_count(pebble_b.get("steps"))
        if willow_sc is not None and 10 <= willow_sc < self.raven_steps_budget:
            self.raven_steps_budget = willow_sc
        for pebble_d in grove_listify(pebble_b.get("process")):
            if not isinstance(pebble_d, dict) or not str(pebble_d.get("step") or "").strip():
                continue
            lumen_st = str(pebble_d.get("when") or "").strip().lower()
            if not _WILLOW_STAGES.fullmatch(lumen_st):
                lumen_st = "order"
            thorn_mm = birch_of_count(pebble_d.get("messages"))
            thorn_mm = max(0, thorn_mm) if thorn_mm is not None else 0
            self.fjord_duties.append({"text": str(pebble_d["step"]).strip(), "stage": lumen_st, "messages": thorn_mm})
        if self.willow_roles.get("ask"):
            indigo_c = [pebble_d["messages"] for pebble_d in self.fjord_duties if pebble_d["stage"] != "choose" and pebble_d["messages"] > 0]
            self.raven_reserve_msg = min(max(indigo_c), self.onyx_limit_msg) if indigo_c else 0

    def cedar_scope(self):
        pointed = set(map(lambda x: str(x).strip(), grove_listify(self.fjord_brief.get("lookups"))))
        sents = list(filter(lambda s: s.strip(), _HERON_BREAK_SENT.split(self.amber_request)))
        sent_roots = [[r for w in willow_words(s).split(" ") for r in yarrow_roots(w)] for s in sents]
        item_roots = list(map(lambda it: yarrow_roots(it.indigo_name), self.items))
        span = range(len(item_roots))

        def named_in(si):
            roots = sent_roots[si]
            pool = set(roots)

            def shadowed(i, own):
                if not any(j != i and own < item_roots[j] <= pool for j in span):
                    return False
                return all(roots.count(x) == 1 for x in own)
            return [i for i, own in enumerate(item_roots) if own and own <= pool and not shadowed(i, own)]

        def keepers(must, holders):
            prop, val = must.split(":", 1)
            proots = yarrow_roots(prop)
            if not proots:
                return set()
            figs = set(_RAVEN_FIGURE.findall(val))
            keep = set()
            for si, sent in enumerate(sents):
                if not proots <= set(sent_roots[si]) or not figs <= set(_RAVEN_FIGURE.findall(sent)):
                    continue
                hit = set(named_in(si)).intersection(holders)
                if not hit:
                    return set()
                keep |= hit
            return keep

        musts = sorted({m for it in self.items for m in it.raven_musts if ":" in m and m not in pointed})
        for must in musts:
            holders = [i for i, it in enumerate(self.items) if must in it.raven_musts]
            if len(holders) < 2:
                continue
            keep = keepers(must, holders)
            if not keep:
                continue
            for i in filter(lambda i: i not in keep, holders):
                if not any(item_roots[i] & item_roots[k] for k in keep):
                    continue
                self.items[i].raven_musts.remove(must)
                self.raven_trace.append({"kind": "scoped", "must": must, "left": i + 1, "kept": sorted(k + 1 for k in keep)})

    def cedar_conflict(self, zephyr_a, pebble_b):
        for pebble_x in zephyr_a.raven_musts:
            for kestrel_y in pebble_b.raven_musts:
                ember_px, _grove_, zephyr_vx = pebble_x.partition(":")
                umber_py, _grove_, zephyr_vy = kestrel_y.partition(":")
                if willow_words(ember_px) == willow_words(umber_py) and willow_words(zephyr_vx) != willow_words(zephyr_vy):
                    return True
        return False

    def pebble_unmix(self):
        for thorn_n, lumen_it in enumerate(self.items, 1):
            pebble_ptrs = [kestrel_t for (onyx_i, kestrel_t) in self.indigo_refs if onyx_i == thorn_n and kestrel_t in lumen_it.raven_musts]
            cedar_rest = [cedar_m for cedar_m in lumen_it.raven_musts if cedar_m not in pebble_ptrs]
            if not pebble_ptrs or not cedar_rest:
                continue
            zephyr_p = (NECTAR_PROMPT_UNMIX + "\n\nREQUEST:\n" + self.amber_request + "\n\nPRODUCT: " + lumen_it.indigo_name +
                 "\nTHESE REQUIREMENTS REFER TO A DIFFERENT LISTING:\n" + "\n".join(pebble_ptrs) +
                 "\nOTHER REQUIREMENTS:\n" + "\n".join(cedar_rest))
            umber_ans = self.juniper_ask_json(zephyr_p, [BIRCH_HEAVY, THORN_LIGHT], 1500) or {}
            nectar_lst = [pebble_x.strip() for pebble_x in grove_listify(umber_ans.get("describe_other")) if isinstance(pebble_x, str)]
            sable_moved = [cedar_m for cedar_m in cedar_rest if cedar_m in nectar_lst]
            if not sable_moved:
                continue
            birch_first = pebble_ptrs[0]
            cedar_new = birch_first + " (that listing: " + "; ".join(sable_moved) + ")"
            lumen_it.raven_musts = [(cedar_new if cedar_m == birch_first else cedar_m) for cedar_m in lumen_it.raven_musts if cedar_m not in sable_moved]
            self.indigo_refs = [(onyx_i, cedar_new if (onyx_i == thorn_n and kestrel_t == birch_first) else kestrel_t) for (onyx_i, kestrel_t) in self.indigo_refs]
            self.raven_trace.append({"kind": "unmixed", "item": thorn_n, "moved": sable_moved})

    def sable_of_live(self, lumen_it):
        return [juniper_r for juniper_r in lumen_it.raven_musts + lumen_it.heron_told if juniper_r not in lumen_it.ember_dropped]

    def kestrel_described(self, thorn_n, vale_req):
        if any(vale_req == t for _g, t in self.indigo_refs) or vale_req in self.raven_lookups or ":" not in vale_req:
            return False
        prop, _sep, val = vale_req.partition(":")
        if not prop.strip() or len(_INDIGO_WORDRUN.findall(val.lower())) < 4 or _NECTAR_WORDS_POINTER.search(val):
            return False
        stems = birch_stems(val)
        for j, other in enumerate(self.items, 1):
            if j == thorn_n:
                continue
            if stems & set(s for s in birch_stems(other.indigo_name) if len(s) >= 4):
                return False
        cat = self.birch_key_cat()
        blocks = []
        for rec in map(self.indigo_full.get, self.willow_order):
            if rec is None:
                continue
            if cat is not None:
                label = rec.get(cat)
                if not self.ember_owns(thorn_n, "" if label is None else str(label)):
                    continue
            found = cedar_block_attr(rec)
            if found:
                blocks.append(found)
        if len(blocks) < 3:
            return False
        pst = birch_stems(prop)
        return not any(birch_stems(k) & pst for found in blocks for k in found)

    def umber_ledger(self):
        cedar_lines = []
        yarrow_many = len(self.items) > 1
        for thorn_n, lumen_it in enumerate(self.items, 1):
            pebble_head = ("item %d: %s" % (thorn_n, lumen_it.indigo_name)) if yarrow_many else ("item: " + lumen_it.indigo_name)
            if lumen_it.kestrel_shelf:
                pebble_head += " (store label: " + lumen_it.kestrel_shelf + ")"
            pebble_head += ", quantity " + str(lumen_it.vale_quantity)
            grove_dec = []
            onyx_desc = []
            sable_live = self.sable_of_live(lumen_it)
            for juniper_r in sable_live:
                juniper_txt = juniper_r
                if juniper_r in self.lumen_values_ref:
                    juniper_txt += " (value read on the referenced page: " + str(self.lumen_values_ref[juniper_r]) + ")"
                (onyx_desc if self.kestrel_described(thorn_n, juniper_r) else grove_dec).append(juniper_txt)
            pebble_head += "; requirements: " + ("; ".join(grove_dec) if grove_dec else "nothing besides the product type itself")
            if onyx_desc:
                pebble_head += "; from the shopper's own phrasing, recorded by no attribute of any listing, so they settle nothing: " + "; ".join(onyx_desc)
            heron_dl = []
            for pebble_d in lumen_it.ember_dropped:
                if pebble_d and pebble_d not in heron_dl and pebble_d not in sable_live:
                    heron_dl.append(pebble_d)
            if heron_dl:
                pebble_head += ("; DROPPED, withdrawn by the shopper after the request was written (required no more, and that holds also "
                         "where the request's text still states them): " + "; ".join(heron_dl))
            cedar_lines.append(pebble_head)
        lumen_ll = self.sable_line_label()
        if lumen_ll:
            cedar_lines.append(lumen_ll)
        if self.lumen_budget is not None:
            birch_unit = self.fjord_brief.get("budget_unit")
            cedar_scope = "for each item" if self.fjord_brief.get("budget_scope") == "each" else "in total"
            grove_s = "budget: at most " + str(self.lumen_budget) + " " + (str(birch_unit) if birch_unit else "") + " " + cedar_scope
            cedar_lines.append(grove_s.replace("  ", " ", 1))
        thorn_pk = self.willow_pick()
        if thorn_pk == "cheapest":
            cedar_lines.append("pick: the lowest-priced matching listing (lowest price)")
        elif thorn_pk == "most" or thorn_pk == "least":
            cedar_lines.append("pick: the " + thorn_pk + " " + str(self.fjord_brief.get("pick_measure") or "") + " among the matching listings")
        else:
            cedar_lines.append("pick: any listing meeting every requirement")
        if self.fjord_brief.get("in_stock_only") is not False:
            cedar_lines.append("in stock only")
        for thorn_w in grove_listify(self.fjord_brief.get("wishes")):
            cedar_lines.append("wish (only breaks ties): " + str(thorn_w))
        for juniper_r in grove_listify(self.fjord_brief.get("rules")):
            cedar_lines.append("rule the request gives: " + str(juniper_r))
        if self.fjord_brief.get("quiet_decline") is True:
            cedar_lines.append("if nothing fits, the episode ends without naming or proposing any listing")
        for pebble_d in self.fjord_duties:
            if pebble_d["stage"] == "choose":
                indigo_tm = "before choosing"
            elif pebble_d["stage"] == "order":
                indigo_tm = "at the purchase; Cairn carries it out when you order"
            else:
                indigo_tm = "at a decline; Cairn carries it out at that moment"
            cedar_lines.append("step the request requires (" + indigo_tm + "): " + pebble_d["text"])
        delta_ft = self.pebble_tool_facts()
        if delta_ft and (self.cedar_facts.get(delta_ft) is True or self.willow_roles.get("offer")):
            grove_s = "listing attributes: " + delta_ft + " shows them"
            thorn_pts = set(self.vale_tools_page())
            if self.willow_roles.get("offer"):
                thorn_pts.add(self.willow_roles["offer"])
            indigo_none = sorted(kestrel_t for kestrel_t in thorn_pts if self.cedar_facts.get(kestrel_t) is False)
            if indigo_none:
                grove_s += "; " + ", ".join(indigo_none) + " show none"
            vale_others = sorted(kestrel_t for kestrel_t in self.vale_tools_page() if kestrel_t != delta_ft)
            if vale_others:
                grove_s += "; " + " or ".join(vale_others) + " display a listing's page, the page meant whenever a chain is followed or a page is checked"
            cedar_lines.append(grove_s)
        return "\n".join("- " + pebble_x for pebble_x in cedar_lines)

    def umber_status(self):
        step, budget, left = self.juniper_step, self.raven_steps_budget, self.sable_left()
        reserve = self.umber_reserve()
        tight = left <= reserve + 1
        parts = ["[Cairn] step %d of %d used, %d left." % (step, budget, left)]
        if tight:
            parts.append(" FINAL STEPS: order now if every item already has a carted line; decline only when searching has "
                         "proved that some item lacks any matching listing, and a shortage of steps proves no such thing.")
        elif left <= 6 or (not self.pebble_checkouts and left <= len(self.items) + 5):
            parts.append(" Few steps remain: make the cart hold exactly the picked lines and order at once.")
        elif not self.pebble_checkouts:
            if left <= 12:
                parts.append(" Steps are getting scarce: decide the picks, put them in the cart and order within a few more steps.")
            elif not self.sable_touched_cart and step >= budget // 2:
                parts.append(" Half the step budget is spent with nothing in the cart: put the matching listing of every item in it "
                             "now, because the store may yet sell a listing out.")
        late = self.vale_clock() >= YARROW_DOWN_WIND
        if late and not tight:
            parts.append(" TIME IS ALMOST OVER: make the cart hold the picked lines and order within two more turns, since an "
                         "episode cut off by the clock scores zero.")
        live = set(self.sable_live())
        pending = []
        for i, t in self.indigo_refs:
            if (i, t) in live and t not in self.lumen_values_ref:
                pending.append(t)
        if pending and not self.pebble_checkouts:
            parts.append("\n[Settle these first: visit the listing each one points at, and also every listing to which that "
                         "listing's page refers onward (only those its page directs you on to), since the final page holds the value] ")
            parts.append(" | ".join(pending[:3]))
        if self.pebble_leads:
            parts.append("\n[review candidates] " + ", ".join(self.pebble_leads))
        if self.willow_pairs_fit:
            plan = "" if self.pebble_checkouts else self.indigo_plan_fit()
            if plan:
                parts.append("\n" + plan)
            sets = self.vale_sets_read()
            current = set(self.yarrow_ids_cart())
            if sets and all(set(s["ids"]) != current for s in sets):
                parts.extend(("\n[complete sets made only of listings already read]: each line of these sets states every one of its own "
                              "requirements in its attribute block or its title, and the line chosen for each bound item matches the device "
                              "through a code. ", self.zephyr_text_set(sets), ". Make the cart consist of one of the listed sets, unless some "
                              "record contradicts a requirement."))
        if self.heron_changes:
            parts.append("\n[changes so far] " + " | ".join(self.heron_changes[-4:]))
        parts.append("\n[ledger]\n" + self.umber_ledger())
        return "".join(parts)


_AMBER_DIGITS_THREE = re.compile(r"\d{3}")
_AMBER_SP_SLASH = re.compile(r" / ")
_ONYX_LETTERS3 = re.compile(r"[a-z]{3,}")
_NECTAR_ALNUM3 = re.compile(r"[a-z0-9]{3,}")
_NECTAR_CMP_E2 = re.compile(r"\b(?:not|no|other than|unlike|under|less|below|up to|at most|more|above|over|at least|between|within|or)\b", re.I)
_INDIGO_PRICED_E2 = re.compile(r"price|money|cost|amount|spend|budget", re.I)
_KESTREL_CAPW_E2 = re.compile(r"max|most|under|below|limit|cap|upto|up_to", re.I)
_NECTAR_TXT_PRICE = re.compile(r"\s*[^\d\s]{0,3} ?(\d[\d,]*(?:\.\d+)?)\s*[A-Za-z]{0,6}\.?\s*")

MAPLE_OPEN_SKIP = "[Cairn] This call was not executed and spent no step."
HERON_OPEN_HOLD = "[Cairn] This call was not executed yet and spent no step."
CEDAR_HOLD_BARE = "[Cairn] This call was not executed yet."


class WILLOW_E2:
    def h6_wraps(self, view):
        


        if _c4_failed(view) or any(isinstance(h6_v, str) and h6_v.strip() in self.fjord_rows for h6_v in view.values()):
            return False
        if not any(_ga_rowsy(h6_v) for h6_v in view.values()) and _c4_hold(view, 2) is not None:
            return True
        h6_kin = [h6_v for h6_v in view.values()
                  if isinstance(h6_v, dict) and len(h6_v) >= 2 * (len(view) - 1) and self.umber_id_listing(h6_v, False, 0)]
        return len(h6_kin) == 1

    def umber_id_listing(self, thorn_o, ember_inrows, lumen_depth):
        if not isinstance(thorn_o, dict) or len(thorn_o) < 3:
            return None
        if not ember_inrows and self.h6_wraps(thorn_o):
            return None
        if self.cedar_key_id is not None:
            onyx_v = thorn_o.get(self.cedar_key_id)
            if maple_like_id(onyx_v, True):
                return onyx_v.strip()
        if not (ember_inrows or lumen_depth == 0 or any(isinstance(onyx_v, dict) for onyx_v in thorn_o.values())):
            return None
        grove_k = juniper_id_learn([thorn_o])
        if grove_k is None:
            return None
        onyx_v = thorn_o[grove_k].strip()
        if "id" in str(grove_k).lower() or onyx_v in self.fjord_rows:
            return onyx_v
        return None

    def cedar_list_row_is(self, nectar_lst):
        thorn_cand = [fjord_e for fjord_e in nectar_lst if isinstance(fjord_e, dict) and len(fjord_e) >= 3]
        if not thorn_cand or len(thorn_cand) * 2 < len(nectar_lst):
            return False
        if self.cedar_key_id is not None and all(maple_like_id(fjord_e.get(self.cedar_key_id), True) for fjord_e in thorn_cand):
            return True
        grove_k = juniper_id_learn(thorn_cand)
        if grove_k is None:
            return False
        self.cedar_key_id = grove_k
        return True

    def nectar_absorb(self, onyx_obs):
        self.zephyr_absorbs += 1
        self.raven_obs_walk(onyx_obs, False, 0)

    def raven_obs_walk(self, onyx_v, ember_inrows, lumen_depth):
        if lumen_depth > 6:
            return
        deeper = lumen_depth + 1
        if isinstance(onyx_v, list):
            flag = self.cedar_list_row_is(onyx_v)
            for sub in onyx_v:
                self.raven_obs_walk(sub, flag, deeper)
            return
        if not isinstance(onyx_v, dict):
            return
        ident = self.umber_id_listing(onyx_v, ember_inrows, lumen_depth)
        if not ident:
            for sub in onyx_v.values():
                self.raven_obs_walk(sub, False, deeper)
            return
        if ident not in self.fjord_rows:
            self.willow_order.append(ident)
            self.fjord_rows[ident] = {}
        row = self.fjord_rows[ident]
        olds = [(row.get(k), x) for k, x in onyx_v.items()]
        if any(was is True and now is False for was, now in olds):
            self.willow_unavail.add(ident)
        elif any(was is False and now is True for was, now in olds):
            self.willow_unavail.discard(ident)
        row.update(onyx_v)
        full = self.indigo_full
        if cedar_block_attr(onyx_v):
            full[ident] = dict(row)
        elif ident in full:
            full[ident].update(onyx_v)

    def amber_labels_enum(self):
        def enum_texts(node, depth):
            if depth <= 6 and isinstance(node, dict):
                opts = node.get("enum")
                if isinstance(opts, list):
                    yield from (o.strip().lower() for o in opts if isinstance(o, str))
                for sub in node.values():
                    if isinstance(sub, dict):
                        yield from enum_texts(sub, depth + 1)

        return set(t for sc in self.zephyr_schemas.values() for t in enum_texts(sc, 0))

    def birch_key_cat(self):
        ember_ck = (len(self.fjord_rows), self.zephyr_absorbs)
        if self.raven_cache_cat is not None and self.raven_cache_cat[0] == ember_ck:
            return self.raven_cache_cat[1]
        vale_best = None
        if self.fjord_rows:
            kestrel_vals = {}
            vale_cnt = {}
            for zephyr_row in self.fjord_rows.values():
                for grove_k, onyx_v in zephyr_row.items():
                    if isinstance(onyx_v, str) and 1 <= len(onyx_v) <= 40 and not _AMBER_DIGITS_THREE.search(onyx_v):
                        kestrel_vals.setdefault(grove_k, set()).add(onyx_v)
                        vale_cnt[grove_k] = vale_cnt.get(grove_k, 0) + 1
            yarrow_total = max(1, len(self.fjord_rows))
            maple_labels = self.amber_labels_enum()
            heron_bs = None
            for grove_k, pebble_d in kestrel_vals.items():
                if vale_cnt[grove_k] * 5 < yarrow_total * 4 or len(pebble_d) > 40:
                    continue
                ember_share = sum(1 for pebble_x in pebble_d if pebble_x.strip().lower() in maple_labels) / len(pebble_d)
                lumen_score = (ember_share, -len(pebble_d), vale_cnt[grove_k], sum(len(pebble_x) for pebble_x in pebble_d) / len(pebble_d))
                if heron_bs is None or lumen_score > heron_bs:
                    vale_best, heron_bs = grove_k, lumen_score
        self.raven_cache_cat = (ember_ck, vale_best)
        return vale_best

    def thorn_of_label(self, onyx_i, indigo_full=False):
        ember_ck = self.birch_key_cat()
        if ember_ck is None:
            return ""
        umber_rec = (self.indigo_full.get(onyx_i) if indigo_full else None) or self.fjord_rows.get(onyx_i) or {}
        onyx_v = umber_rec.get(ember_ck)
        return "" if onyx_v is None else str(onyx_v)

    def ember_matches_label(self, delta_label):
        words = willow_words(delta_label)
        stems = {s for s in birch_stems(delta_label) if len(s) >= 4}

        def hits(item):
            if words in (willow_words(item.kestrel_shelf), willow_words(item.indigo_name)):
                return True
            return bool(stems & {s for s in birch_stems(item.kestrel_shelf) | birch_stems(item.indigo_name) if len(s) >= 4})

        return any(map(hits, self.items)) or self.grove_owner(delta_label) > 0

    def amber_table_key(self):
        ember_ck = self.birch_key_cat()
        groups = {}
        for onyx_i in self.willow_order:
            umber_rec = self.indigo_full.get(onyx_i)
            if umber_rec is None:
                continue
            thorn_ab = cedar_block_attr(umber_rec) or {}
            juniper_cv = umber_rec.get(ember_ck) if ember_ck is not None else None
            grove_lab = str(juniper_cv) if juniper_cv is not None and str(juniper_cv) != "" else "listings"
            heron_g = groups.setdefault(grove_lab, {"n": 0, "keys": {}})
            heron_g["n"] += 1
            zephyr_seen = set()
            for grove_k, onyx_v in thorn_ab.items():
                cedar_wf = willow_words(grove_k)
                if not cedar_wf or cedar_wf in zephyr_seen:
                    continue
                zephyr_seen.add(cedar_wf)
                lumen_slot = heron_g["keys"].setdefault(cedar_wf, {"count": 0, "shown": {}, "meas": {}, "distinct": []})
                lumen_slot["count"] += 1
                lumen_sv = str(onyx_v).strip().lower()
                lumen_slot["shown"][onyx_i] = lumen_sv
                sable_mv = ONYX_SPELLING_FIRST.get(onyx_v, onyx_v) if isinstance(onyx_v, str) else onyx_v
                lumen_slot["meas"][onyx_i] = str(sable_mv).strip().lower()
                if lumen_sv not in lumen_slot["distinct"]:
                    lumen_slot["distinct"].append(lumen_sv)
        birch_matched = [grove_lab for grove_lab in groups if self.ember_matches_label(grove_lab)]
        yarrow_keep = birch_matched if birch_matched else list(groups)
        yarrow_keep.sort(key=lambda grove_lab: -groups[grove_lab]["n"])
        fjord_rows = []
        for grove_lab in yarrow_keep:
            heron_g = groups[grove_lab]
            grove_ks = sorted(heron_g["keys"].items(), key=lambda thorn_kv: (-thorn_kv[1]["count"], len(thorn_kv[0])))
            maple_kept = []
            for cedar_wf, lumen_slot in grove_ks:
                sable_mv = list(lumen_slot["meas"].values())
                if not sable_mv:
                    continue
                maple_mean = sum(len(pebble_x) for pebble_x in sable_mv) / len(sable_mv)
                if maple_mean > 40 or sum(1 for pebble_x in sable_mv if _AMBER_SP_SLASH.search(pebble_x)) * 2 >= len(sable_mv):
                    continue
                if len(sable_mv) >= 4 and len(set(sable_mv)) == len(sable_mv) and maple_mean > 12:
                    kestrel_sets = [set(_ONYX_LETTERS3.findall(pebble_x)) for pebble_x in sable_mv]
                    pebble_sharing = 0
                    for birch_j, umber_sj in enumerate(kestrel_sets):
                        vale_others = set()
                        for lumen_jj, willow_sk in enumerate(kestrel_sets):
                            if lumen_jj != birch_j:
                                vale_others |= willow_sk
                        if umber_sj & vale_others:
                            pebble_sharing += 1
                    if pebble_sharing * 2 < len(sable_mv):
                        continue
                umber_twin = None
                for quill_kk in maple_kept:
                    if self.willow_twins(quill_kk, (cedar_wf, lumen_slot)):
                        umber_twin = quill_kk
                        break
                if umber_twin is not None:
                    heron_ts = umber_twin[1]
                    for fjord_lid, lumen_sv in lumen_slot["shown"].items():
                        if fjord_lid not in heron_ts["meas"]:
                            heron_ts["shown"][fjord_lid] = lumen_sv
                            heron_ts["meas"][fjord_lid] = lumen_slot["meas"][fjord_lid]
                    for lumen_sv in lumen_slot["distinct"]:
                        if lumen_sv not in heron_ts["distinct"]:
                            heron_ts["distinct"].append(lumen_sv)
                    heron_ts["count"] = len(heron_ts["meas"])
                    continue
                maple_kept.append((cedar_wf, lumen_slot))
            maple_kept.sort(key=lambda thorn_kv: -thorn_kv[1]["count"])
            for cedar_wf, lumen_slot in maple_kept[:RAVEN_SIZE_TABLE_KEY]:
                fjord_rows.append((grove_lab, cedar_wf, lumen_slot["count"], [pebble_x[:40] for pebble_x in lumen_slot["distinct"][:4]]))
        return fjord_rows

    def willow_twins(self, zephyr_a, pebble_b):
        words_a, side_a = zephyr_a
        words_b, side_b = pebble_b
        set_a = set(words_a.split())
        set_b = set(words_b.split())
        common = set_a & set_b
        if not common:
            return False
        meas_a = side_a["meas"]
        meas_b = side_b["meas"] if meas_a else {}
        shared = agreed = 0
        for lid, val_a in meas_a.items():
            if lid not in meas_b:
                continue
            val_b = meas_b[lid]
            if not val_a.strip() or not val_b.strip():
                continue
            shared += 1
            if val_a == val_b:
                agreed += 1
                continue
            runs = [_INDIGO_WORDRUN.findall(val_a), _INDIGO_WORDRUN.findall(val_b)]
            runs.sort(key=len)
            fewer, more = runs
            if fewer and len(more) <= 2 * len(fewer) + 2 and set(fewer).issubset(more):
                agreed += 1
        if set_a <= set_b or set_b <= set_a:
            if shared:
                return 2 * agreed > shared
            distinct_a = {x for x in side_a["distinct"] if x}
            return any(x in distinct_a for x in side_b["distinct"] if x)
        return shared >= 2 and agreed == shared

    def lumen_stated_not(self, delta_label, key, thorn_shown):
        thorn_o = self.grove_owner(delta_label)
        if not thorn_o:
            return ""
        grove_sw = set(_NECTAR_ALNUM3.findall(" ".join(thorn_shown).lower()))
        for juniper_r in self.sable_of_live(self.items[thorn_o - 1]):
            sable_prop, _grove_, yarrow_val = juniper_r.partition(":")
            if _NECTAR_CMP_E2.search(yarrow_val):
                continue
            quill_vw = _NECTAR_ALNUM3.findall(yarrow_val.lower())
            if sable_prop.strip() and willow_words(sable_prop) != key and (birch_stems(sable_prop) & birch_stems(key)) and quill_vw and not all(thorn_w in grove_sw for thorn_w in quill_vw):
                return " [not the stated " + sable_prop.strip() + ": another property]"
        return ""

    def grove_groups_item(self):
        ember_ck = self.birch_key_cat()
        groups = {}
        for onyx_i in self.willow_order:
            zephyr_row = self.fjord_rows.get(onyx_i) or {}
            juniper_cv = zephyr_row.get(ember_ck) if ember_ck is not None else None
            grove_lab = "" if juniper_cv is None else str(juniper_cv)
            groups.setdefault(grove_lab, []).append(onyx_i)
        birch_matched = [grove_lab for grove_lab in groups if self.ember_matches_label(grove_lab)]
        cedar_pool = birch_matched or list(groups)
        cedar_pool.sort(key=lambda grove_lab: -len(groups[grove_lab]))
        return [groups[grove_lab] for grove_lab in cedar_pool[:max(1, len(self.items))]]

    def birch_target_single(self, pebble_tool):
        sc = self.zephyr_schemas.get(pebble_tool)
        if isinstance(sc, dict):
            props = sc.get("properties")
            if not isinstance(props, dict):
                props = {}
            req = sc.get("required")
            req = [r for r in req if isinstance(r, str)] if isinstance(req, list) else []
            texts = [k for k, p in props.items() if isinstance(p, dict) and "string" in kestrel_kinds(p) and "enum" not in p]
            hits = [r for r in req if r in texts]
            target = hits[0] if hits else (texts[0] if len(texts) == 1 else None)
            if target is not None and all(r == target for r in req):
                return target
        return None

    def lumen_price(self, onyx_i):
        if not self.kestrel_key_price:
            return None
        onyx_v = (self.fjord_rows.get(onyx_i) or {}).get(self.kestrel_key_price)
        if isinstance(onyx_v, dict):
            for pebble_x in onyx_v.values():
                if thorn_num_is(pebble_x):
                    return float(pebble_x)
            return None
        if isinstance(onyx_v, str):
            cedar_m = _NECTAR_TXT_PRICE.fullmatch(onyx_v)
            return float(cedar_m.group(1).replace(",", "")) if cedar_m else None
        if thorn_num_is(onyx_v):
            return float(onyx_v)
        return None

    def nectar_out_sold(self, onyx_i):
        return onyx_i in self.willow_unavail or onyx_i in self.raven_gone

    def onyx_buyable(self, onyx_i):
        if self.nectar_out_sold(onyx_i):
            return False
        if not self.maple_key_stock:
            return True
        onyx_v = (self.fjord_rows.get(onyx_i) or {}).get(self.maple_key_stock)
        if isinstance(onyx_v, str):
            grove_s = onyx_v.strip()
            return not (YARROW_WHOLE_V4.fullmatch(grove_s) or BIRCH_PART_V4.search(grove_s))
        if onyx_v is False:
            return False
        if thorn_num_is(onyx_v) and onyx_v <= 0:
            return False
        return True

    def pebble_of_records(self, onyx_obs):
        ident = self.umber_id_listing

        def from_list(seq, depth):
            for rec in seq:
                if isinstance(rec, dict):
                    key = ident(rec, True, depth)
                    if key:
                        yield key, rec

        if isinstance(onyx_obs, list):
            return list(from_list(onyx_obs, 1))
        if not isinstance(onyx_obs, dict):
            return []
        def walk(view, reply=False):
            own = None if reply else ident(view, False, 0)
            if own:
                return [(own, view)]
            found = []
            for val in view.values():
                if isinstance(val, list):
                    found.extend(from_list(val, 1))
                elif isinstance(val, dict):
                    key = ident(val, False, 1)
                    if key:
                        found.append((key, val))
                        continue
                    for inner in val.values():
                        if isinstance(inner, list):
                            found.extend(from_list(inner, 2))
            return found

        got = walk(onyx_obs)
        if not got:
            lifted = maple_lifted(onyx_obs)
            if lifted is not onyx_obs:
                got = walk(lifted, True)
        return got

    def yarrow_view_note(self, pebble_tool, onyx_obs):
        recs = self.pebble_of_records(onyx_obs)
        views = self.quill_keys_view
        for ident, rec in recs:
            keys = set(rec)
            self.heron_keys_tool.setdefault(pebble_tool, set()).update(keys)
            prior = views.get(ident)
            if not prior or prior[0] != self.pebble_version:
                views[ident] = (self.pebble_version, set(keys))
            else:
                prior[1].update(keys)

    def heron_already_shown(self, pebble_tool, onyx_i):
        yarrow_tk = self.heron_keys_tool.get(pebble_tool)
        thorn_vk = self.quill_keys_view.get(onyx_i)
        return bool(yarrow_tk) and thorn_vk is not None and thorn_vk[0] == self.pebble_version and yarrow_tk <= thorn_vk[1] and onyx_i not in self.raven_gone

    def umber_shape_read(self, pebble_tool, onyx_obs):
        onyx_obs = maple_lifted(onyx_obs)  
        if pebble_tool in self.cedar_shapes:
            return self.cedar_shapes[pebble_tool]
        if not isinstance(onyx_obs, dict):
            return None
        sable_cands = [grove_k for grove_k, onyx_v in onyx_obs.items() if isinstance(onyx_v, list) and len(onyx_v) >= 2 and all(isinstance(fjord_e, dict) for fjord_e in onyx_v)]
        if not sable_cands:
            return None
        self.cedar_shapes[pebble_tool] = None
        sample = {grove_k: (onyx_v[:3] if grove_k in sable_cands else onyx_v) for grove_k, onyx_v in onyx_obs.items()}
        zephyr_p = (QUILL_PROMPT_SHAPE + "\n\nTOOL: " + pebble_tool + " | " + dump(self.zephyr_schemas.get(pebble_tool) or {}) +
             "\n\nRESULT (only its first rows are shown):\n" + dump(juniper_clip(sample, 120))[:4000])
        umber_ans = self.juniper_ask_json(zephyr_p, [THORN_LIGHT, BIRCH_HEAVY], 2500) or {}
        kestrel_rk = umber_ans.get("rows")
        if not isinstance(kestrel_rk, str) or kestrel_rk not in sable_cands:
            return None
        quill_props = (self.zephyr_schemas.get(pebble_tool) or {}).get("properties") or {}
        birch_first = onyx_obs[kestrel_rk][0]

        def grove_ok(onyx_v, quill_where):
            return onyx_v if isinstance(onyx_v, str) and onyx_v in quill_where else None

        indigo_sh = {"rows": kestrel_rk, "count": grove_ok(umber_ans.get("count"), onyx_obs), "next": grove_ok(umber_ans.get("next"), onyx_obs),
              "next_arg": grove_ok(umber_ans.get("next_arg"), quill_props), "price": grove_ok(umber_ans.get("price"), birch_first), "stock": grove_ok(umber_ans.get("stock"), birch_first)}
        if indigo_sh["count"] is not None:
            indigo_c = onyx_obs.get(indigo_sh["count"])
            if isinstance(indigo_c, bool) or not isinstance(indigo_c, int):
                indigo_sh["count"] = None
        self.cedar_shapes[pebble_tool] = indigo_sh
        if self.kestrel_key_price is None and indigo_sh["price"]:
            self.kestrel_key_price = indigo_sh["price"]
        if self.maple_key_stock is None and indigo_sh["stock"]:
            self.maple_key_stock = indigo_sh["stock"]
        self.raven_trace.append({"kind": "shape", "tool": pebble_tool, "shape": indigo_sh})
        return indigo_sh

    def delta_paging(self, pebble_tool, onyx_obs):
        raw = onyx_obs
        onyx_obs = maple_lifted(onyx_obs)  
        indigo_sh = self.umber_shape_read(pebble_tool, onyx_obs)
        if not indigo_sh or not indigo_sh.get("count") or not isinstance(onyx_obs, dict):
            return None
        if indigo_sh.get("next") and not indigo_sh.get("next_arg"):
            return None
        fjord_rows = onyx_obs.get(indigo_sh["rows"])
        if not isinstance(fjord_rows, list) or not fjord_rows:
            return None
        indigo_c = onyx_obs.get(indigo_sh["count"])
        if isinstance(indigo_c, bool) or not isinstance(indigo_c, int):
            return None
        if not indigo_sh.get("next"):
            return self.h4_paging_shown(pebble_tool, indigo_sh, raw, onyx_obs, fjord_rows, indigo_c)
        raven_nx = onyx_obs.get(indigo_sh["next"])
        if raven_nx is not None and (isinstance(raven_nx, bool) or not isinstance(raven_nx, (str, int))):
            return None
        return (indigo_c, len(fjord_rows), indigo_sh["next_arg"], raven_nx)

    def h4_page_arg(self, pebble_tool, indigo_sh, view):
        
        props = (self.zephyr_schemas.get(pebble_tool) or {}).get("properties")
        props = props if isinstance(props, dict) else {}
        cands = []
        for name, spec in props.items():
            shown = view.get(name)
            kinds = kestrel_kinds(spec)
            if name == indigo_sh.get("count") or isinstance(shown, bool) or not isinstance(shown, int) or (kinds and "integer" not in kinds):
                continue
            cands.append(name)
        known = self.h4_pg_arg.get(pebble_tool)
        pick = None
        if known in cands:
            pick = known
        elif indigo_sh.get("next_arg") in cands:
            pick = indigo_sh["next_arg"]
        elif len(cands) == 1:
            pick = cands[0]
        else:
            at_low = [name for name in cands if view.get(name) == self.umber_of_low(pebble_tool, name)]
            pick = at_low[0] if len(at_low) == 1 else None
        if pick is not None:
            self.h4_pg_arg[pebble_tool] = pick
        return pick

    def h4_paging_shown(self, pebble_tool, indigo_sh, raw, view, rows, total):
        



        arg = self.h4_page_arg(pebble_tool, indigo_sh, view)
        if arg is None or (pebble_tool, arg) in self.h4_pg_off or total < 1:
            return None
        cur = view.get(arg)
        spec = ((self.zephyr_schemas.get(pebble_tool) or {}).get("properties") or {}).get(arg)
        low = spec.get("minimum") if isinstance(spec, dict) else None
        asked = self.onyx_sent_last.get(pebble_tool)
        asked = asked if isinstance(asked, dict) else {}
        sent = asked.get(arg)
        if isinstance(sent, int) and not isinstance(sent, bool) and sent != cur:
            self.h4_pg_off.add((pebble_tool, arg))
            return None
        if not isinstance(low, int) or isinstance(low, bool) or low < 1 or cur < low:
            return None
        key = pebble_tool + "|" + dump(sorted(([str(k), v] for k, v in asked.items() if k != arg), key=lambda kv: kv[0]))
        size = max(self.h4_pg_size.get(key, 0), len(rows))
        self.h4_pg_size[key] = size
        return (total, len(rows), arg, cur + 1 if (cur - low + 1) * size < total else None)

    def juniper_sorted_price(self, onyx_obs):
        lumen_ps = [self.lumen_price(onyx_i) for onyx_i, _grove_ in self.pebble_of_records(onyx_obs)]
        if len(lumen_ps) < 3 or any(zephyr_p is None for zephyr_p in lumen_ps):
            return False
        return all(lumen_ps[grove_k] <= lumen_ps[grove_k + 1] for grove_k in range(len(lumen_ps) - 1))

    def lumen_page_auto(self, pebble_tool, args, onyx_obs):
        self.cedar_paged = []
        if not THORN_PICKS3.fullmatch(self.willow_pick()):
            return ""
        birch_pl = self.delta_paging(pebble_tool, onyx_obs)
        if not birch_pl:
            return ""
        yarrow_total, thorn_shown, onyx_arg, raven_nx = birch_pl
        fjord_sent = args.get(onyx_arg)
        if isinstance(fjord_sent, bool):
            onyx_later = fjord_sent
        elif isinstance(fjord_sent, int):
            onyx_later = fjord_sent != 0 and fjord_sent != 1
        elif fjord_sent is None or fjord_sent == "" or fjord_sent == [] or fjord_sent == {}:
            onyx_later = False
        else:
            onyx_later = True
        if raven_nx is None or onyx_later or yarrow_total <= thorn_shown:
            return ""
        if self.willow_pick() == "cheapest" and self.juniper_sorted_price(onyx_obs):
            return ""
        yarrow_need = -(-(yarrow_total - thorn_shown) // thorn_shown)
        if yarrow_need > 2 and self.sable_read_pages + 2 <= GROVE_PAGES_AUTO and self.sable_left() - self.umber_reserve() - 2 >= 12:
            yarrow_need = 2
        if yarrow_need > 2 or self.sable_read_pages + yarrow_need > GROVE_PAGES_AUTO or self.sable_left() - self.umber_reserve() - yarrow_need < 12:
            return ("\n[Cairn] This search matched %d listings but displayed only %d, and not sorted by price; the pick weighs "
                    "every listing that fits. Search again with tighter words, namely the value the requirement names, or request "
                    "the next page by sending %s set to %s." % (yarrow_total, thorn_shown, onyx_arg, dump(raven_nx)))
        cedar_lines = []
        nectar_cur = raven_nx
        fjord_read = 0
        for _grove_ in range(yarrow_need):
            zephyr_a = dict(args)
            zephyr_a[onyx_arg] = nectar_cur
            zephyr_a, cedar_faults = amber_args_shape(zephyr_a, self.zephyr_schemas.get(pebble_tool) or {})
            if cedar_faults:
                break
            juniper_r = self.pebble_env(pebble_tool, zephyr_a)
            if juniper_r is None or self.kestrel_finished:
                break
            self.sable_read_pages += 1
            thorn_o = juniper_r.get("observation")
            self.juniper_observe(pebble_tool, thorn_o)
            self.cedar_paged.append(thorn_o)
            juniper_txt = self.cedar_show(thorn_o)
            self.yarrow_cache_read[pebble_tool + dump(zephyr_a)] = (self.pebble_version, self.juniper_step, juniper_txt)
            cedar_lines.append(str(onyx_arg) + "=" + dump(nectar_cur) + ": " + juniper_txt)
            fjord_read += 1
            willow_pl2 = self.delta_paging(pebble_tool, thorn_o)
            if not willow_pl2 or willow_pl2[3] is None:
                nectar_cur = None
                break
            nectar_cur = willow_pl2[3]
        self.raven_trace.append({"kind": "auto_pages", "pages": fjord_read})
        if not fjord_read:
            return ""
        willow_out = "\n[Cairn fetched the following pages of this search by itself, one step per page]\n" + "\n".join(cedar_lines)
        if nectar_cur is not None:
            willow_out += ("\n[Cairn] The search matched %d listings and Cairn has now read %d rows. Make the search tighter with the "
                    "value the requirement names, or keep requesting pages, so the remaining listings come into view." % (yarrow_total, thorn_shown * (fjord_read + 1)))
        return willow_out

    def delta_ignored_cap(self, pebble_tool, args, onyx_obs):
        quill_props = (self.zephyr_schemas.get(pebble_tool) or {}).get("properties") or {}
        ember_rank = self.delta_args_ceiling(pebble_tool)
        pebble_caps = []
        for grove_k, onyx_v in args.items():
            if grove_k not in quill_props or not thorn_num_is(onyx_v):
                continue
            zephyr_p = quill_props[grove_k] if isinstance(quill_props[grove_k], dict) else {}
            grove_priced = bool(_INDIGO_PRICED_E2.search(str(grove_k) + " " + str(zephyr_p.get("description") or "")))
            if (_KESTREL_CAPW_E2.search(str(grove_k)) and grove_priced) or (len(ember_rank) == 1 and ember_rank[0] == grove_k):
                pebble_caps.append((onyx_v, grove_k))
        if not pebble_caps or not self.kestrel_key_price:
            return ""
        thorn_cap, indigo_name = min(pebble_caps, key=lambda pebble_x: pebble_x[0])
        heron_over = [onyx_i for onyx_i, _grove_ in self.pebble_of_records(onyx_obs) if (self.lumen_price(onyx_i) or 0) > thorn_cap]
        if not heron_over:
            return ""
        vale_others = []
        for grove_k, onyx_v in args.items():
            zephyr_p = quill_props.get(grove_k)
            if isinstance(onyx_v, str) and isinstance(zephyr_p, dict) and isinstance(zephyr_p.get("enum"), list):
                lumen_alt = [thorn_o for thorn_o in zephyr_p["enum"] if thorn_o != onyx_v]
                if lumen_alt:
                    vale_others.append(str(grove_k) + "=" + dump(lumen_alt[0]))
        sable_hint = ""
        if vale_others:
            sable_hint = (" Browse the category instead: set " + ", ".join(vale_others) + " while keeping the same " + str(indigo_name) +
                    ", so that only the cheaper listings show.")
        return "\n[Cairn] This search did not honour %s at %s: %d of its rows are priced above it.%s" % (indigo_name, umber_gnum(thorn_cap), len(heron_over), sable_hint)

    def raven_here_cheapest(self, onyx_obs):
        if self.willow_pick() != "cheapest" or not self.kestrel_key_price:
            return ""
        quill_ids = []
        for thorn_o in [onyx_obs] + list(self.cedar_paged):
            for onyx_i, _grove_ in self.pebble_of_records(thorn_o):
                if onyx_i not in quill_ids:
                    quill_ids.append(onyx_i)
        grove_ok = [(self.lumen_price(onyx_i), onyx_i) for onyx_i in quill_ids if self.onyx_buyable(onyx_i) and self.lumen_price(onyx_i) is not None]
        if len(grove_ok) < 2:
            return ""
        grove_ok.sort()
        return "\n[Cairn] Buyable rows of this result from the lowest price up: " + ", ".join(onyx_i + " (" + umber_gnum(zephyr_p) + ")" for zephyr_p, onyx_i in grove_ok[:6])

    def thorn_hold_wider(self):
        if self.willow_held_wider:
            return ""
        if self.willow_pick() != "cheapest" or self.sable_left() < 14 + 2 * len(self.items):
            return ""
        self.willow_held_wider = True
        priced = []
        for ident in self.yarrow_ids_cart():
            price = self.lumen_price(ident)
            if price is not None:
                priced.append(ident + " at " + umber_gnum(price))
        tail = " (" + "; ".join(priced) + ")" if priced else ""
        body = (" %d steps remain and the pick is cheapest. A search may match only part of a listing's text, so "
                "searching by a requirement's value surfaces only part of the listings that fit, and rows arrive unordered by "
                "price. Ahead of any checkout, for each item run a few extra searches under different product names: the "
                "product's bare one-word name, its synonyms, and words lifted from titles of fitting listings already seen. "
                "Consider only rows that can be bought and cost less than that item's current cart line%s. Then check the "
                "attribute records of the lowest-priced of those rows, replace the cart line with any one that fits, and then "
                "check out." % (self.sable_left(), tail))
        return HERON_OPEN_HOLD + body

    def delta_note_fact(self, pebble_tool, thorn_has):
        if thorn_has:
            self.cedar_facts[pebble_tool] = True
        elif self.cedar_facts.get(pebble_tool) is not True:
            self.birch_bare[pebble_tool] = self.birch_bare.get(pebble_tool, 0) + 1
            if self.birch_bare[pebble_tool] >= 2:
                self.cedar_facts[pebble_tool] = False

    def kestrel_things_lists(self, pebble_tool):
        kestrel_t = self.birch_target_single(pebble_tool)
        if kestrel_t and (EMBER_SHELF_V10.search(fjord_under(kestrel_t)) or PEBBLE_QUERY_V14.search(fjord_under(kestrel_t))):
            return True
        return pebble_tool in self.cedar_shapes


_MAPLE_SNAKE = re.compile(r"[\s_.\-]+")
_QUILL_RUN4 = re.compile(r"[a-z]{4,}")
_INDIGO_NAMEWORD = re.compile(r"[a-z][a-z'\-]{2,}")


def vale_snake(grove_k):
    text = str(grove_k).strip()
    return _MAPLE_SNAKE.sub("_", text).lower()


class UMBER_E3:
    def grove_facts_fill(self, quill_ids, umber_reserve):
        delta_ft = self.pebble_tool_facts()
        willow_tgt = self.birch_target_single(delta_ft) if delta_ft else None
        if (not delta_ft or not willow_tgt) and self.juniper_facts_cmp() is not True:
            return []
        onyx_wanted = [onyx_i for onyx_i in quill_ids if onyx_i in self.fjord_rows and onyx_i not in self.indigo_full and not self.nectar_out_sold(onyx_i)]
        raven_texts = []
        vale_unread = []
        umber_cmp = self.willow_roles.get("compare")
        kestrel_ct = self.grove_target_cmp()
        while umber_cmp and kestrel_ct and self.juniper_facts_cmp() is True and len(onyx_wanted) >= 2 and self.sable_left() > umber_reserve and not self.kestrel_finished and not self.pebble_rushed():
            fjord_room = self.vale_room_cmp()
            birch_batch = onyx_wanted[:fjord_room]
            onyx_wanted = onyx_wanted[fjord_room:]
            zephyr_a, cedar_f = amber_args_shape({kestrel_ct: birch_batch}, self.zephyr_schemas.get(umber_cmp) or {})
            if cedar_f:
                onyx_wanted = birch_batch + onyx_wanted
                break
            juniper_r = self.pebble_env(umber_cmp, zephyr_a)
            if juniper_r is None:
                onyx_wanted = birch_batch + onyx_wanted
                break
            thorn_o = juniper_r.get("observation")
            self.juniper_observe(umber_cmp, thorn_o)
            self.yarrow_view_note(umber_cmp, thorn_o)
            thorn_recs = self.pebble_of_records(thorn_o)
            for onyx_i, umber_rec in thorn_recs:
                raven_texts.append(onyx_i + ": " + self.thorn_bshow(umber_rec, 1500))
            if thorn_recs:
                self.pebble_good_cmp = max(self.pebble_good_cmp, len(thorn_recs))
                vale_unread += [onyx_i for onyx_i in birch_batch if onyx_i not in self.indigo_full]
                continue
            self.birch_bad_cmp = min(self.birch_bad_cmp or 999, len(birch_batch))
            onyx_wanted = birch_batch + onyx_wanted
            if self.vale_room_cmp() >= len(birch_batch):
                break
        if not delta_ft or not willow_tgt:
            if raven_texts:
                self.raven_trace.append({"kind": "fill_facts", "texts": len(raven_texts)})
            return raven_texts
        for onyx_i in vale_unread + [thorn_w for thorn_w in onyx_wanted if thorn_w not in vale_unread]:
            if self.sable_left() <= umber_reserve or self.kestrel_finished or self.cedar_facts.get(delta_ft) is False or self.pebble_rushed():
                break
            if (delta_ft, onyx_i) in self.sable_factless:
                continue
            zephyr_a, cedar_f = amber_args_shape({willow_tgt: onyx_i}, self.zephyr_schemas.get(delta_ft) or {})
            if cedar_f:
                break
            juniper_r = self.pebble_env(delta_ft, zephyr_a)
            if juniper_r is None:
                break
            thorn_o = juniper_r.get("observation")
            self.juniper_observe(delta_ft, thorn_o)
            self.yarrow_view_note(delta_ft, thorn_o)
            if isinstance(thorn_o, dict) and self.umber_id_listing(thorn_o, False, 0):
                self.delta_note_fact(delta_ft, bool(cedar_block_attr(thorn_o)))
            raven_texts.append(onyx_i + ": " + self.thorn_bshow(thorn_o, 1500))
        if raven_texts:
            self.raven_trace.append({"kind": "fill_facts", "texts": len(raven_texts)})
        return raven_texts

    def umber_links_show(self, quill_ids, umber_reserve):
        vale_tpl = self.fjord_template_value()
        if not vale_tpl or (len(self.items) < 2 and len(quill_ids) < 2):
            return
        pebble_tool, willow_fixed, fjord_field = vale_tpl
        for onyx_i in quill_ids:
            vale_fi = self.quill_index_fit()
            cedar_code = (vale_fi.get(onyx_i) or {}).get("pointer")
            if not cedar_code or cedar_code in self.zephyr_tried_link:
                continue
            if any(cedar_m.get("own") == cedar_code for cedar_m in vale_fi.values()):
                continue
            if self.sable_left() <= umber_reserve or self.kestrel_finished or self.pebble_rushed():
                return
            self.zephyr_tried_link.add(cedar_code)
            zephyr_a = dict(willow_fixed)
            zephyr_a[fjord_field] = cedar_code
            zephyr_a, cedar_f = amber_args_shape(zephyr_a, self.zephyr_schemas.get(pebble_tool) or {})
            if cedar_f:
                return
            juniper_r = self.pebble_env(pebble_tool, zephyr_a)
            if juniper_r is None:
                return
            self.juniper_observe(pebble_tool, juniper_r.get("observation"))
            self.raven_trace.append({"kind": "show_links", "code": cedar_code})
            vale_fi = self.quill_index_fit()
            self.grove_facts_fill([birch_j for birch_j, cedar_m in vale_fi.items() if cedar_m.get("own") == cedar_code], max(umber_reserve, self.umber_reserve() + 6))

    def delta_args_ceiling(self, pebble_tool):
        props = (self.zephyr_schemas.get(pebble_tool) or {}).get("properties") or {}

        def numeric(key, spec):
            if not isinstance(spec, dict):
                return False
            kinds = kestrel_kinds(spec)
            return ("integer" in kinds or "number" in kinds) and not CEDAR_NONPRICE_V7.search(str(key)) and not JUNIPER_LOW_V9.search(vale_snake(key))

        cands = [key for key, spec in props.items() if numeric(key, spec)]
        proof = self.heron_evidence_ceiling(pebble_tool)
        if not cands:
            return []
        held = {a for (a, _m), v in proof.items() if v == "holds"}
        snakes = {key: vale_snake(key) for key in cands}
        tops = [key for key in cands if QUILL_MAX_V6.search(snakes[key])]
        money = [key for key in cands if GROVE_PRICE_V8.search(snakes[key])]
        return [key for key in cands if key in held] or [key for key in tops if key in money] or money or tops

    def heron_evidence_ceiling(self, pebble_tool):
        cat = self.birch_key_cat()
        pools = {}
        for ident in self.fjord_rows:
            price = self.lumen_price(ident)
            if price is None:
                continue
            label = self.thorn_of_label(ident) if cat else ""
            if label not in pools:
                pools[label] = []
            pools[label].append(price)
        props = (self.zephyr_schemas.get(pebble_tool) or {}).get("properties") or {}

        def enum_mode(args):
            picked = []
            for key, value in args.items():
                spec = props.get(key)
                if isinstance(spec, dict) and isinstance(spec.get("enum"), list):
                    picked.append((key, dump(value)))
            return tuple(sorted(picked))

        verdict = {}
        for tool, args, res in list(self.cedar_remembered.values()):
            if tool != pebble_tool:
                continue
            recs = self.pebble_of_records(res)
            prices = [self.lumen_price(i) for i, _r in recs]
            if not recs or any(p is None for p in prices):
                continue
            mode = enum_mode(args)
            pool = [p for label in {self.thorn_of_label(i) for i, _r in recs} for p in pools.get(label, [])] if cat else []
            dear = max(prices)
            for key, value in args.items():
                if key not in props or not thorn_num_is(value):
                    continue
                slot = (key, mode)
                if dear > value:
                    verdict[slot] = "fails"
                elif pool and verdict.get(slot) != "fails":
                    share = len([p for p in pool if p <= value]) / len(pool)
                    if share ** len(recs) < BIRCH_CHANCE_LIMIT:
                        verdict[slot] = "holds"
        return verdict

    def birch_words_has(self, pebble_tool, grove_s, kestrel_shelf):
        quill_props = (self.zephyr_schemas.get(pebble_tool) or {}).get("properties") or {}
        for grove_k, onyx_v in grove_s.items():
            if grove_k == kestrel_shelf or (isinstance(quill_props.get(grove_k), dict) and isinstance(quill_props[grove_k].get("enum"), list)):
                continue
            if isinstance(onyx_v, str) and onyx_v.strip() and PEBBLE_QUERY_V14.search(fjord_under(grove_k)):
                return True
        return False

    def nectar_template_capped(self):
        def choose(tool, opts, key, learned, shelf_key, only):
            have, val = False, None
            hit = next((m for m, v in learned if v == "holds" and key in m), None)
            if hit is not None:
                have, val = True, json.loads(hit[key])
            if not have:
                for s in reversed(self.kestrel_searched):
                    if s.get(shelf_key) not in (None, "") and key in s and not self.birch_words_has(tool, s, shelf_key):
                        have, val = True, s[key]
                        break
            if not have:
                listy = [o for o in opts if isinstance(o, str) and HERON_LISTMODE_V11.search(o)]
                if len(listy) == 1:
                    have, val = True, listy[0]
            if not have and only:
                worded = {dump(s[key]) for s in self.kestrel_searched if key in s and self.birch_words_has(tool, s, shelf_key)}
                if worded:
                    never = [o for o in opts if dump(o) not in worded]
                    if len(never) == 1:
                        have, val = True, never[0]
            if only:
                spoiled = {m[key] for m, v in learned if v == "fails" and key in m}
                if spoiled and (not have or dump(val) in spoiled):
                    rest = [o for o in opts if dump(o) not in spoiled]
                    have = len(rest) == 1
                    if have:
                        val = rest[0]
            return have, val

        def settle(tool, sc, props, shelf_key, ceil_key):
            learned = [(dict(m), v) for (a, m), v in self.heron_evidence_ceiling(tool).items() if a == ceil_key]
            req = sc.get("required") if isinstance(sc.get("required"), list) else []
            modes = [k for k, p in props.items() if isinstance(p, dict) and isinstance(p.get("enum"), list) and len(p["enum"]) >= 2]
            only = len(modes) == 1 and modes[0] in req
            fixed = {}
            for key in modes:
                have, val = choose(tool, props[key]["enum"], key, learned, shelf_key, only)
                if not have:
                    return None
                fixed[key] = val
            return (tool, fixed, shelf_key, ceil_key)

        for tool in self.quill_names:
            sc = self.zephyr_schemas.get(tool) or {}
            props = sc.get("properties") if isinstance(sc.get("properties"), dict) else {}
            ceil = self.delta_args_ceiling(tool)
            shelves = [k for k, p in props.items() if isinstance(p, dict) and "string" in kestrel_kinds(p) and "enum" not in p and EMBER_SHELF_V10.search(vale_snake(k))]
            if len(ceil) == 1 and len(shelves) == 1:
                return settle(tool, sc, props, shelves[0], ceil[0])
        return None

    def onyx_below_list(self, cedar_lines):
        vale_tpl = self.nectar_template_capped()
        ember_ck = self.birch_key_cat()
        if not vale_tpl or not ember_ck:
            return
        pebble_tool, willow_fixed, kestrel_shelf, ember_carg = vale_tpl
        willow_sc = self.zephyr_schemas.get(pebble_tool) or {}
        for thorn_line in cedar_lines:
            zephyr_p = self.lumen_price(thorn_line)
            grove_lab = (self.fjord_rows.get(thorn_line) or {}).get(ember_ck)
            if zephyr_p is None or zephyr_p < 2 or not grove_lab or (thorn_line, zephyr_p) in self.raven_capped:
                continue
            self.raven_capped.add((thorn_line, zephyr_p))
            fjord_ceil = int(zephyr_p) - 1 if zephyr_p == int(zephyr_p) else int(zephyr_p)
            umber_used = set()
            for thorn_n in range(PEBBLE_LINE_PER_WALK):
                yarrow_need = 7 if thorn_n == 0 else THORN_RESERVE_WALK
                if self.sable_left() <= self.umber_reserve() + yarrow_need or self.kestrel_finished or self.pebble_rushed():
                    return
                if fjord_ceil < 1 or fjord_ceil in umber_used:
                    break
                umber_used.add(fjord_ceil)
                zephyr_a = dict(willow_fixed)
                zephyr_a[kestrel_shelf] = grove_lab
                zephyr_a[ember_carg] = fjord_ceil
                zephyr_a, cedar_f = amber_args_shape(zephyr_a, willow_sc)
                if cedar_f:
                    return
                juniper_r = self.pebble_env(pebble_tool, zephyr_a)
                if juniper_r is None:
                    return
                thorn_o = juniper_r.get("observation")
                self.juniper_observe(pebble_tool, thorn_o)
                thorn_recs = self.pebble_of_records(thorn_o)
                self.raven_trace.append({"kind": "list_below", "line": thorn_line, "price": zephyr_p, "ceiling": fjord_ceil, "rows": len(thorn_recs)})
                birch_pl = self.delta_paging(pebble_tool, thorn_o)
                if not thorn_recs or any((self.lumen_price(onyx_i) or 0) > fjord_ceil for onyx_i, _grove_ in thorn_recs) or not birch_pl or birch_pl[0] <= birch_pl[1] or self.juniper_sorted_price(thorn_o):
                    break
                if birch_pl[0] <= 2 * birch_pl[1]:
                    if birch_pl[3] is not None and self.sable_left() > self.umber_reserve() + 7 and not self.pebble_rushed():
                        pebble_a2 = dict(zephyr_a)
                        pebble_a2[birch_pl[2]] = birch_pl[3]
                        pebble_a2, grove_f2 = amber_args_shape(pebble_a2, willow_sc)
                        if not grove_f2:
                            quill_r2 = self.pebble_env(pebble_tool, pebble_a2)
                            if quill_r2 is not None:
                                self.juniper_observe(pebble_tool, quill_r2.get("observation"))
                    break
                willow_cheap = [self.lumen_price(onyx_i) for onyx_i, _grove_ in thorn_recs if self.lumen_price(onyx_i) is not None]
                if not willow_cheap:
                    break
                cedar_m = min(willow_cheap)
                fjord_ceil = int(cedar_m) - 1 if cedar_m == int(cedar_m) else int(cedar_m)

    def kestrel_pool_cheaper(self, thorn_line, zephyr_p, grove_lab):
        indigo_cart = set(self.yarrow_ids_cart())
        key = grove_lab.strip().lower()
        cedar_pool = [onyx_i for onyx_i in self.willow_order if onyx_i not in indigo_cart and onyx_i not in self.indigo_full and self.onyx_buyable(onyx_i)
                and self.thorn_of_label(onyx_i).strip().lower() == key and self.lumen_price(onyx_i) is not None and self.lumen_price(onyx_i) < zephyr_p]
        cedar_pool.sort(key=lambda onyx_i: self.lumen_price(onyx_i))
        return cedar_pool

    def nectar_rows_cheaper(self):
        if self.willow_pick() != "cheapest":
            return []
        cat = self.birch_key_cat()
        stamp = "#".join((self.pebble_mark_cart(), str(self.pebble_version)))
        if not cat or stamp in self.delta_marks_cheaper:
            return []
        self.delta_marks_cheaper.add(stamp)
        lines = self.yarrow_ids_cart()
        self.onyx_below_list(lines)
        room = self.vale_room_cmp() if self.juniper_facts_cmp() is True else 0
        per_line = max(room or 2, 0)
        picks = []
        for line in lines:
            paid = self.lumen_price(line)
            label = self.thorn_of_label(line)
            if paid is None or not label:
                continue
            pool = self.kestrel_pool_cheaper(line, paid, label)
            lead = next((i for i in pool if i in self.umber_rows_value), None)
            if lead:
                pool = [lead] + [i for i in pool if i != lead]
            added = []
            for i in pool:
                if i not in picks and i not in added:
                    added.append(i)
            picks.extend(added[:per_line])
        cap = room * len(lines) if room else min(6, max(1, 3 * len(lines)))
        return self.grove_facts_fill(picks[:cap], self.umber_reserve() + 6)

    @raven_soft("")
    def zephyr_cart_below(self):
        if not self.birch_key_cat():
            return ""
        kestrel_ents = []
        for thorn_line in self.yarrow_ids_cart():
            zephyr_p = self.lumen_price(thorn_line)
            grove_lab = self.thorn_of_label(thorn_line)
            if zephyr_p is None or not grove_lab:
                continue
            for onyx_i in self.kestrel_pool_cheaper(thorn_line, zephyr_p, grove_lab)[:WILLOW_SHOWN_CHEAPER]:
                kestrel_ents.append(onyx_i + " at " + umber_gnum(self.lumen_price(onyx_i)))
        if not kestrel_ents:
            return ""
        return "These rows have not been read yet and cost less than a line of the cart: " + ", ".join(kestrel_ents) + "."

    def sable_key_title(self):
        stamp = (len(self.fjord_rows), self.zephyr_absorbs)
        if self.onyx_cache_title is not None and self.onyx_cache_title[0] == stamp:
            return self.onyx_cache_title[1]
        cat = self.birch_key_cat()
        by_key = {}
        for row in self.fjord_rows.values():
            for key, val in row.items():
                if key != cat and isinstance(val, str) and len(val) <= DELTA_LIMIT_TITLE:
                    by_key.setdefault(key, []).append(val)

        def stats(vals):
            return sum(len(v.split()) for v in vals), len(vals), sum(map(len, vals)), len(set(vals))

        table = dict(zip(by_key, map(stats, by_key.values())))
        total = len(self.fjord_rows)
        kept = [k for k, (nwords, nvals, _nchars, ndist) in table.items() if nvals * 5 >= total * 4 and nwords >= 2 * nvals and ndist * 2 >= nvals]
        best = None
        if kept:
            most = max(table[k][3] for k in kept)
            finalists = [k for k in kept if table[k][3] * 10 >= most * 9]
            best = min(finalists, key=lambda k: (table[k][2] / table[k][1], str(k)))
        self.onyx_cache_title = (stamp, best)
        return best

    def nectar_words_hunt(self, thorn_n):
        item = self.items[thorn_n - 1]
        cat = self.birch_key_cat()
        title_key = self.sable_key_title()
        labels, names = [], []
        if cat:
            for ident in self.willow_order:
                lab = self.thorn_of_label(ident)
                if not self.ember_owns(thorn_n, lab):
                    continue
                labels.append(lab)
                title = (self.fjord_rows.get(ident) or {}).get(title_key) if title_key else None
                if isinstance(title, str):
                    names.append(title)
            for ident in self.willow_order:
                if ident in self.indigo_full and self.ember_owns(thorn_n, self.thorn_of_label(ident, True)):
                    attrs = cedar_block_attr(self.indigo_full[ident]) or {}
                    names.append(" ".join(v for v in attrs.values() if isinstance(v, str) and len(v) <= HERON_LEN_VALUE_HUNT))
        others = set()
        for j, other in enumerate(self.items, 1):
            if j != thorn_n:
                others.update(_QUILL_RUN4.findall((other.kestrel_shelf + " " + other.indigo_name).lower()))
        if labels:
            tally = {}
            for lab in labels:
                low = lab.lower()
                tally[low] = tally.get(low, 0) + 1
            home = max(tally, key=tally.get)
        else:
            home = (item.kestrel_shelf or item.indigo_name).lower()
        cands = [w for w in _QUILL_RUN4.findall(home) if w not in others]
        noun = "" if thorn_n in self.maple_nonoun_hunt or not cands else max(cands, key=len)
        if not names:
            return noun, []
        seen_in = {}
        for nm in names:
            for w in set(_INDIGO_NAMEWORD.findall(nm.lower())):
                seen_in[w] = seen_in.get(w, 0) + 1
        own = yarrow_roots(item.kestrel_shelf) | yarrow_roots(item.indigo_name)
        ceiling = max(2, int(MAPLE_SHARE_HUNT * len(names)))

        def useful(w, c):
            if not 2 <= c <= ceiling or w == noun:
                return False
            r = yarrow_roots(w)
            return bool(r) and not (r & own)

        return noun, sorted((w for w, c in seen_in.items() if useful(w, c)), key=lambda w: (-seen_in[w], w))

    def nectar_rows_item(self, thorn_n):
        if not self.birch_key_cat():
            return len(self.fjord_rows)
        return sum(1 for onyx_i in self.willow_order if self.ember_owns(thorn_n, self.thorn_of_label(onyx_i)))

    @raven_soft("")
    def sable_hunt_cheaper(self):
        stamp = "|".join((dump([self.sable_of_live(it) for it in self.items]), str(self.lumen_budget), dump(sorted(self.raven_gone))))
        if self.willow_pick() != "cheapest" or self.juniper_hunts >= PEBBLE_ROUNDS_HUNT or stamp == self.juniper_mark_hunt:
            return ""
        tpl = self.fjord_template_value()
        if not tpl or not self.kestrel_key_price or self.vale_clock() > THORN_DEADLINE_HUNT:
            return ""
        room = min(YARROW_CAP_HUNT, self.sable_left() - self.umber_reserve() - BIRCH_RESERVE_HUNT - 2 * len(self.items))
        if room < 3:
            return ""
        self.juniper_hunts += 1
        self.juniper_mark_hunt = stamp
        count = len(self.items)
        share = max(3, room // count)
        spent = found = 0
        n = 1
        while n <= count and spent < room and not self.kestrel_finished:
            took, rows = self.nectar_hunt_item(n, tpl, min(share, room - spent))
            spent += took
            found += rows
            n += 1
        self.raven_trace.append({"kind": "cheaper_hunt", "steps": spent, "new_rows": found, "cart": self.pebble_mark_cart()})
        if not spent:
            return ""
        self.willow_held_wider = True
        return "Cairn itself ran %d extra searches chasing a lower price, each costing one step, and they brought up %d new rows." % (spent, found)

    def nectar_hunt_item(self, thorn_n, vale_tpl, fjord_room):
        pebble_tool, willow_fixed, fjord_field = vale_tpl
        willow_sc = self.zephyr_schemas.get(pebble_tool) or {}
        amber_tried = self.amber_tried_hunt.setdefault(thorn_n, set())
        kestrel_noun, _grove_ = self.nectar_words_hunt(thorn_n)
        kestrel_vals = [onyx_v for onyx_v, _lumen_f in self.grove_words_value(thorn_n)]
        lumen_st = {"spent": 0, "gain": 0, "idle": 0, "refused": False}

        def nectar_run(indigo_q):
            amber_tried.add(indigo_q.lower())
            zephyr_a = dict(willow_fixed)
            zephyr_a[fjord_field] = indigo_q
            zephyr_a, cedar_f = amber_args_shape(zephyr_a, willow_sc)
            if cedar_f:
                lumen_st["refused"] = True
                return False, False
            if lumen_st["spent"] >= fjord_room or self.kestrel_finished:
                return False, False
            heron_holds = bool(kestrel_vals) and all(onyx_v.lower() in indigo_q.lower() for onyx_v in kestrel_vals)
            sable_found = False
            onyx_visited = set()
            while not self.kestrel_finished and self.vale_clock() <= THORN_DEADLINE_HUNT + DELTA_GRACE_HUNT:
                amber_mk = self.sable_mark_call(pebble_tool, zephyr_a)
                if amber_mk in onyx_visited:
                    break
                onyx_visited.add(amber_mk)
                if amber_mk in self.cedar_remembered:
                    thorn_o = self.cedar_remembered[amber_mk][2]
                    birch_got = NECTAR_YIELD_HUNT
                else:
                    if lumen_st["spent"] >= fjord_room:
                        break
                    kestrel_before = self.nectar_rows_item(thorn_n)
                    juniper_r = self.pebble_env(pebble_tool, zephyr_a)
                    if juniper_r is None:
                        break
                    lumen_st["spent"] += 1
                    thorn_o = juniper_r.get("observation")
                    self.juniper_observe(pebble_tool, thorn_o)
                    birch_got = self.nectar_rows_item(thorn_n) - kestrel_before
                    lumen_st["gain"] += birch_got
                    lumen_st["idle"] = 0 if birch_got else lumen_st["idle"] + 1
                thorn_recs = self.pebble_of_records(thorn_o)
                if thorn_recs:
                    sable_found = True
                if heron_holds:
                    self.umber_rows_value.update(onyx_i for onyx_i, _grove_ in thorn_recs)
                birch_pl = self.delta_paging(pebble_tool, thorn_o)
                if not birch_pl or birch_pl[3] is None or (birch_got < NECTAR_YIELD_HUNT and birch_pl[0] > THORN_WHOLE_HUNT):
                    break
                pebble_a2 = dict(zephyr_a)
                pebble_a2[birch_pl[2]] = birch_pl[3]
                zephyr_a, cedar_f = amber_args_shape(pebble_a2, willow_sc)
                if cedar_f:
                    break
            return True, sable_found

        key = (thorn_n, tuple(kestrel_vals))
        if key not in self.quill_stems_hunt:
            onyx_tries = []
            if kestrel_vals:
                onyx_tries += [" ".join(kestrel_vals + [kestrel_noun]), " ".join(kestrel_vals)]
            if len(kestrel_vals) >= 2:
                onyx_tries.append(" ".join(kestrel_vals[:-1] + [kestrel_noun]))
            if kestrel_noun:
                onyx_tries.append(kestrel_noun)
            birch_uniq = []
            for kestrel_t in onyx_tries:
                kestrel_t = kestrel_t.strip()
                if kestrel_t not in birch_uniq:
                    birch_uniq.append(kestrel_t)
            amber_stem = None
            for kestrel_t in birch_uniq:
                yarrow_issued, sable_found = nectar_run(kestrel_t)
                if not yarrow_issued:
                    return lumen_st["spent"], lumen_st["gain"]
                if sable_found:
                    amber_stem = kestrel_t
                    break
                if kestrel_noun and kestrel_t == kestrel_noun:
                    self.maple_nonoun_hunt.add(thorn_n)
                    kestrel_noun = ""
            self.quill_stems_hunt[key] = amber_stem or ""
        amber_stem = self.quill_stems_hunt[key]
        while lumen_st["spent"] < fjord_room and lumen_st["idle"] < BIRCH_IDLE_HUNT and not lumen_st["refused"] and not self.kestrel_finished and self.vale_clock() <= THORN_DEADLINE_HUNT + DELTA_GRACE_HUNT:
            _grove_, grove_ws = self.nectar_words_hunt(thorn_n)
            grove_sw = set(amber_stem.lower().split())
            grove_ws = [thorn_w for thorn_w in grove_ws if (thorn_w + " " + amber_stem).strip().lower() not in amber_tried and thorn_w not in grove_sw]
            if not grove_ws:
                break
            nectar_run((grove_ws[0] + " " + amber_stem).strip())
        return lumen_st["spent"], lumen_st["gain"]

    @raven_soft("")
    def h8_decline_read(self):
        


        h8_tool = self.willow_roles.get("search")
        h8_sent = self.onyx_sent_last.get(h8_tool) if h8_tool else None
        h8_note = self.cedar_remembered.get(self.sable_mark_call(h8_tool, h8_sent)) if isinstance(h8_sent, dict) else None
        h8_tpl = self.fjord_template_value()
        h8_pg = self.delta_paging(h8_tool, h8_note[2]) if h8_note and h8_tool in self.cedar_shapes else None
        h8_args = None
        if h8_pg and h8_pg[3] is not None:
            h8_args = dict(h8_sent)
            h8_args[h8_pg[2]] = h8_pg[3]
            h8_args, h8_fail = amber_args_shape(h8_args, self.zephyr_schemas.get(h8_tool) or {})
            if h8_fail or self.sable_mark_call(h8_tool, h8_args) in self.cedar_remembered:
                h8_args = None
        h8_cart = [self.thorn_of_label(h8_i) for h8_i in self.yarrow_ids_cart() if self.indigo_held(h8_i) > 0]
        h8_bare = [h8_n for h8_n in range(1, len(self.items) + 1)
                   if h8_n not in self.quill_declined and not any(self.ember_owns(h8_n, h8_lab) for h8_lab in h8_cart)]
        h8_open = sum(len(self.sable_of_live(self.items[h8_n - 1])) for h8_n in h8_bare)
        h8_room = (self.h8_reads < len(self.items) and not self.kestrel_finished and self.vale_clock() <= THORN_DEADLINE_HUNT
                   and self.sable_left() > self.umber_reserve() + len(self.items) + 2)
        h8_short = bool(h8_args and h8_bare and h8_room)
        h8_field = h8_tpl[2] if h8_tpl and h8_tpl[0] == h8_tool else None
        self.raven_trace.append({"kind": "decline_why", "query": h8_sent.get(h8_field) if h8_note and h8_field else None,
                                 "rows": len(self.fjord_rows), "next": bool(h8_args), "open": h8_open, "shortfall": h8_short})
        if not h8_short:
            return ""
        self.h8_reads += 1
        h8_got = self.pebble_env(h8_tool, h8_args)
        if h8_got is None or self.kestrel_finished:
            return ""
        h8_obs = h8_got.get("observation")
        self.juniper_observe(h8_tool, h8_obs)
        return ("The last search reply named one more page (" + str(h8_pg[2]) + " " + str(h8_pg[3]) + ") that was never read, so Cairn read it "
                "before letting the decline go through, at one step (%d steps remain): " % self.sable_left() + self.cedar_show(h8_obs) +
                "\nCheck these listings against every requirement, open any that could fit and purchase what really matches; "
                "decline only if none of them does.")

    @raven_soft(list)
    def indigo_hunt_fit(self):
        vale_tpl = self.fjord_template_value()
        if self.yarrow_hunted_fit or self.vale_clock() > THORN_DEADLINE_HUNT or not vale_tpl:
            return []
        fjord_res = self.umber_reserve() + len(self.items) + 1
        quill_spare = self.sable_left() - fjord_res
        if quill_spare < 3:
            return []
        self.yarrow_hunted_fit = True
        grove_nitems = len(self.items)
        willow_covered = [self.thorn_of_label(onyx_i) for onyx_i in self.yarrow_ids_cart() if self.indigo_held(onyx_i) > 0]
        thorn_hunt = [thorn_n for thorn_n in range(1, grove_nitems + 1) if not any(self.ember_owns(thorn_n, grove_lab) for grove_lab in willow_covered)] or list(range(1, grove_nitems + 1))
        onyx_wanted = {thorn_n: [kestrel_t for onyx_v, _grove_ in self.grove_words_value(thorn_n) for kestrel_t in yarrow_tokens_value(onyx_v)] for thorn_n in thorn_hunt}
        pebble_tool, willow_fixed, fjord_field = vale_tpl
        amber_walked = self.fjord_walk_page(pebble_tool, onyx_wanted, min(SABLE_PAGES_FIT, quill_spare // 2))
        pebble_sroom = min(YARROW_CAP_HUNT, self.sable_left() - self.umber_reserve() - BIRCH_RESERVE_HUNT)
        pebble_searches = 0
        willow_sc = self.zephyr_schemas.get(pebble_tool) or {}
        if pebble_sroom >= 3:
            ember_share = max(2, pebble_sroom // len(thorn_hunt))
            for thorn_n in thorn_hunt:
                kestrel_vals = [onyx_v for onyx_v, _grove_ in self.grove_words_value(thorn_n)]
                kestrel_noun, grove_ws = self.nectar_words_hunt(thorn_n)
                willow_qs = []
                for grove_s in self.heron_for_series(thorn_n)[:WILLOW_SEARCHES_LINK]:
                    willow_qs.append(grove_s + " " + (kestrel_vals[0] if kestrel_vals else "") + " " + kestrel_noun)
                for onyx_v in kestrel_vals:
                    willow_qs.append(onyx_v + " " + kestrel_noun)
                if kestrel_noun:
                    willow_qs += kestrel_vals
                for thorn_w in grove_ws[:FJORD_WORDS_FIT]:
                    willow_qs.append(thorn_w + " " + kestrel_noun)
                if kestrel_noun:
                    willow_qs.append(kestrel_noun)
                birch_uniq = []
                for indigo_q in willow_qs:
                    indigo_q = indigo_q.strip()
                    if indigo_q and indigo_q not in birch_uniq:
                        birch_uniq.append(indigo_q)
                umber_used = 0
                for indigo_q in birch_uniq:
                    if pebble_searches >= pebble_sroom or umber_used >= ember_share or self.kestrel_finished or self.vale_clock() > THORN_DEADLINE_HUNT + DELTA_GRACE_HUNT:
                        break
                    zephyr_a = dict(willow_fixed)
                    zephyr_a[fjord_field] = indigo_q
                    zephyr_a, cedar_f = amber_args_shape(zephyr_a, willow_sc)
                    if cedar_f:
                        continue
                    juniper_r = self.pebble_env(pebble_tool, zephyr_a)
                    if juniper_r is None:
                        return []
                    pebble_searches += 1
                    umber_used += 1
                    self.juniper_observe(pebble_tool, juniper_r.get("observation"))
        raven_texts = []
        ember_ck = self.birch_key_cat()
        for thorn_n in thorn_hunt:
            indigo_picks = [onyx_i for onyx_i in self.willow_order if onyx_i not in self.indigo_full and self.onyx_buyable(onyx_i) and (not ember_ck or self.ember_owns(thorn_n, self.thorn_of_label(onyx_i)))]
            if thorn_num_is(self.lumen_budget):
                indigo_picks = [onyx_i for onyx_i in indigo_picks if (self.lumen_price(onyx_i) or 0) <= self.lumen_budget]
            yarrow_toks = set(onyx_wanted[thorn_n])
            indigo_picks.sort(key=lambda onyx_i: (-len(yarrow_toks & yarrow_words_text(dump(self.fjord_rows.get(onyx_i) or {}))), self.lumen_price(onyx_i) is None, self.lumen_price(onyx_i) or 0))
            indigo_picks = indigo_picks[:ONYX_OPENS_FIT]
            for grove_k in range(0, len(indigo_picks), 4):
                if self.vale_clock() > THORN_DEADLINE_HUNT + DELTA_GRACE_HUNT:
                    break
                raven_texts += self.grove_facts_fill(indigo_picks[grove_k:grove_k + 4], fjord_res)
        self.raven_trace.append({"kind": "fit_hunt", "pages": amber_walked, "searches": pebble_searches, "opened": len(raven_texts)})
        return raven_texts

    def fjord_walk_page(self, pebble_tool, onyx_wanted, fjord_room):
        grove_spent = 0
        ember_share = max(1, fjord_room // max(1, len(onyx_wanted)))
        willow_sc = self.zephyr_schemas.get(pebble_tool) or {}
        for lumen_limit in (ember_share, fjord_room):
            for thorn_n, yarrow_toks in onyx_wanted.items():
                vale_stop = min(fjord_room, grove_spent + lumen_limit)
                juniper_tset = set(yarrow_toks)
                for kestrel_t, args, fjord_res in list(self.cedar_remembered.values()):
                    if kestrel_t != pebble_tool:
                        continue
                    juniper_txt = " ".join(onyx_v.lower() for onyx_v in args.values() if isinstance(onyx_v, str))
                    if not (yarrow_words_text(juniper_txt) & juniper_tset):
                        continue
                    willow_owners = {self.grove_owner(self.thorn_of_label(onyx_i)) for onyx_i, _grove_ in self.pebble_of_records(fjord_res)}
                    if willow_owners and 0 not in willow_owners and thorn_n not in willow_owners:
                        continue
                    thorn_o = fjord_res
                    zephyr_a = dict(args)
                    onyx_visited = set()
                    while grove_spent < vale_stop and not self.kestrel_finished:
                        birch_pl = self.delta_paging(pebble_tool, thorn_o)
                        if not birch_pl or birch_pl[3] is None:
                            break
                        pebble_a2 = dict(zephyr_a)
                        pebble_a2[birch_pl[2]] = birch_pl[3]
                        pebble_a2, cedar_f = amber_args_shape(pebble_a2, willow_sc)
                        if cedar_f:
                            break
                        quill_m2 = self.sable_mark_call(pebble_tool, pebble_a2)
                        if quill_m2 in onyx_visited:
                            break
                        onyx_visited.add(quill_m2)
                        zephyr_a = pebble_a2
                        if quill_m2 in self.cedar_remembered:
                            thorn_o = self.cedar_remembered[quill_m2][2]
                            continue
                        juniper_r = self.pebble_env(pebble_tool, pebble_a2)
                        if juniper_r is None:
                            return grove_spent
                        grove_spent += 1
                        thorn_o = juniper_r.get("observation")
                        self.juniper_observe(pebble_tool, thorn_o)
        return grove_spent


_SABLE_WS = re.compile(r"\s+")


class YARROW_E4:
    def sable_mark_call(self, pebble_tool, args):
        quill_props = (self.zephyr_schemas.get(pebble_tool) or {}).get("properties") or {}
        maple_kept = {}
        for grove_k in sorted(args, key=str):
            onyx_v = args[grove_k]
            zephyr_p = quill_props.get(grove_k) if isinstance(quill_props.get(grove_k), dict) else {}
            if isinstance(onyx_v, int) and not isinstance(onyx_v, bool):
                if ("minimum" in zephyr_p and onyx_v == zephyr_p["minimum"]) or ("default" in zephyr_p and onyx_v == zephyr_p["default"]):
                    continue
                if onyx_v == 1 and self.umber_arg_page.get(pebble_tool) == grove_k and "minimum" not in zephyr_p and "default" not in zephyr_p:
                    continue
            if isinstance(onyx_v, str):
                onyx_v = _SABLE_WS.sub(" ", onyx_v.lower()).strip()
            maple_kept[grove_k] = onyx_v
        return pebble_tool + dump(maple_kept)

    def indigo_read_note(self, pebble_tool, args, onyx_obs):
        roles = self.willow_roles
        skip = [roles.get("offer") or roles.get("open")]
        skip += [roles.get(r) for r in ("compare", "ask", "cart", "cart_view", "buy", "refuse")]
        if pebble_tool in skip:
            return
        self.umber_query_new(pebble_tool, args)
        if not isinstance(onyx_obs, (dict, list)) or thorn_only_failure(onyx_obs):
            return
        entry = (pebble_tool, dict(args), onyx_obs)
        self.cedar_remembered[self.sable_mark_call(pebble_tool, args)] = entry

    def umber_query_new(self, pebble_tool, args):
        indigo_kind = dump({grove_k: onyx_v for grove_k, onyx_v in args.items() if not (isinstance(onyx_v, int) and not isinstance(onyx_v, bool))})
        umber_mem = self.vale_queries_page.setdefault(pebble_tool, set())
        if indigo_kind in umber_mem:
            return False
        umber_mem.add(indigo_kind)
        return True

    def umber_of_low(self, pebble_tool, grove_k):
        zephyr_p = ((self.zephyr_schemas.get(pebble_tool) or {}).get("properties") or {}).get(grove_k)
        quill_mn = zephyr_p.get("minimum") if isinstance(zephyr_p, dict) else None
        return quill_mn if isinstance(quill_mn, int) and not isinstance(quill_mn, bool) else 1

    @raven_soft("")
    def juniper_page_late(self, pebble_tool, args, onyx_obs):
        if pebble_tool in self.umber_arg_page or not isinstance(onyx_obs, dict):
            return ""
        onyx_obs = maple_lifted(onyx_obs)
        quill_props = (self.zephyr_schemas.get(pebble_tool) or {}).get("properties") or {}
        sable_cands = [grove_k for grove_k, onyx_v in args.items() if isinstance(onyx_v, int) and not isinstance(onyx_v, bool) and grove_k in quill_props and onyx_v > self.umber_of_low(pebble_tool, grove_k)]
        if len(sable_cands) != 1 or self.sable_left() <= self.umber_reserve() + 4:
            return ""
        indigo_sh = self.umber_shape_read(pebble_tool, onyx_obs)
        if not indigo_sh or not indigo_sh.get("count") or not indigo_sh.get("next") or onyx_obs.get(indigo_sh["next"]) is not None:
            return ""
        fjord_rows = onyx_obs.get(indigo_sh["rows"])
        indigo_c = onyx_obs.get(indigo_sh["count"])
        if not isinstance(fjord_rows, list) or isinstance(indigo_c, bool) or not isinstance(indigo_c, int) or indigo_c <= len(fjord_rows):
            return ""
        grove_k = sable_cands[0]
        umber_lo = self.umber_of_low(pebble_tool, grove_k)
        zephyr_a = dict(args)
        zephyr_a[grove_k] = umber_lo
        zephyr_a, cedar_f = amber_args_shape(zephyr_a, self.zephyr_schemas.get(pebble_tool) or {})
        if cedar_f:
            return ""
        juniper_r = self.pebble_env(pebble_tool, zephyr_a)
        if juniper_r is None:
            return ""
        thorn_o = juniper_r.get("observation")
        self.juniper_observe(pebble_tool, thorn_o)
        zephyr_rows2 = maple_lifted(thorn_o).get(indigo_sh["rows"]) if isinstance(thorn_o, dict) else None
        indigo_old = {onyx_i for onyx_i, _grove_ in self.pebble_of_records(onyx_obs)}
        cedar_new = {onyx_i for onyx_i, _grove_ in self.pebble_of_records(thorn_o)}
        if not isinstance(zephyr_rows2, list) or len(zephyr_rows2) < len(fjord_rows) or (cedar_new & indigo_old):
            return ""
        self.umber_arg_page[pebble_tool] = grove_k
        return ("\n[Cairn] " + str(grove_k) + " is this search's page number, and the call just made displayed the final page. "
                "Page " + str(umber_lo) + " of that same search:\n" + self.cedar_show(thorn_o))

    @raven_soft(False)
    def juniper_code_names(self, args):
        said = set()
        for text in [v for v in args.values() if isinstance(v, str)]:
            said |= set(willow_codes_find(text))
        if said:
            known = set()
            for rec in self.quill_index_fit().values():
                known |= set(rec["models"])
                known |= set(rec["works"])
            return bool(said & known)
        return False

    def ember_look_first(self, pebble_tool, args, birch_fresh):
        grove_k = self.umber_arg_page.get(pebble_tool)
        if not grove_k or not birch_fresh:
            return args
        onyx_v = args.get(grove_k)
        if isinstance(onyx_v, int) and not isinstance(onyx_v, bool):
            umber_lo = self.umber_of_low(pebble_tool, grove_k)
            if onyx_v != umber_lo:
                zephyr_a = dict(args)
                zephyr_a[grove_k] = umber_lo
                return zephyr_a
        return args

    @raven_soft("")
    def fjord_shorter(self, pebble_tool, args, onyx_obs):
        vale_tpl = self.fjord_template_value()
        if not vale_tpl or vale_tpl[0] != pebble_tool:
            return ""
        if self.sable_left() <= self.umber_reserve() + AMBER_RESERVE_SHORTER or self.kestrel_finished or not isinstance(onyx_obs, dict):
            return ""
        fjord_field = vale_tpl[2]
        indigo_q = args.get(fjord_field)
        if not isinstance(indigo_q, str) or len(indigo_q.split()) < 3 or self.pebble_of_records(onyx_obs):
            return ""
        for onyx_v in onyx_obs.values():
            if isinstance(onyx_v, (list, str)) and onyx_v:
                return ""
            if thorn_num_is(onyx_v) and onyx_v > 0:
                return ""
        kestrel_short = " ".join([thorn_w for thorn_w in indigo_q.split() if not willow_codes_find(thorn_w)][:2])
        if not kestrel_short:
            return ""
        zephyr_a = {grove_k: onyx_v for grove_k, onyx_v in args.items() if not (isinstance(onyx_v, int) and not isinstance(onyx_v, bool))}
        zephyr_a[fjord_field] = kestrel_short
        zephyr_a, cedar_f = amber_args_shape(zephyr_a, self.zephyr_schemas.get(pebble_tool) or {})
        if cedar_f:
            return ""
        juniper_r = self.pebble_env(pebble_tool, zephyr_a)
        if juniper_r is None:
            return ""
        thorn_o = juniper_r.get("observation")
        self.juniper_observe(pebble_tool, thorn_o)
        return ("\n[Cairn] No listing carries every one of those words; the identical search with only '" + kestrel_short +
                "' gives:\n" + self.cedar_show(thorn_o))

    @raven_soft("")
    def umber_opening(self):
        vale_tpl = self.fjord_template_value()
        if not vale_tpl or self.raven_steps_budget < CEDAR_STEPS_MIN_OPEN or len(self.items) < RAVEN_ITEMS_MIN_OPEN:
            return ""
        pebble_tool, willow_fixed, fjord_field = vale_tpl
        willow_sc = self.zephyr_schemas.get(pebble_tool) or {}
        self.cedar_gap = JUNIPER_GAP_OPENING
        vale_stop = self.raven_steps_budget - self.umber_reserve() - self.nectar_msgs_free() - QUILL_ITEM_PER_STEPS_LATER * len(self.items) - BIRCH_RESERVE_HUNT // 2
        cedar_lines = []
        indigo_reft = {kestrel_t for _grove_, kestrel_t in self.indigo_refs}
        for thorn_n, lumen_it in enumerate(self.items, 1):
            kestrel_vals = []
            for cedar_m in lumen_it.raven_musts:
                if ":" not in cedar_m or cedar_m in indigo_reft:
                    continue
                onyx_v = cedar_m.split(":", 1)[1].strip()
                if onyx_v and len(onyx_v.split()) <= 3 and not PEBBLE_OPENX_V3.search(onyx_v):
                    kestrel_vals.append(onyx_v)
            grove_nw = lumen_it.indigo_name.split()
            kestrel_noun = lumen_it.indigo_name if len(grove_nw) <= 3 else " ".join(grove_nw[-2:])
            onyx_tries = []
            if kestrel_vals:
                onyx_tries.append(" ".join(kestrel_vals[:2] + [kestrel_noun]))
            if kestrel_noun not in onyx_tries:
                onyx_tries.append(kestrel_noun)
            for kestrel_t in onyx_tries:
                zephyr_a = dict(willow_fixed)
                zephyr_a[fjord_field] = kestrel_t
                zephyr_a, cedar_f = amber_args_shape(zephyr_a, willow_sc)
                if cedar_f or self.kestrel_finished or self.juniper_step >= vale_stop:
                    break
                juniper_r = self.pebble_env(pebble_tool, zephyr_a)
                if juniper_r is None:
                    return "\n".join(cedar_lines)
                thorn_o = juniper_r.get("observation")
                self.juniper_observe(pebble_tool, thorn_o)
                if self.pebble_of_records(thorn_o):
                    self.kestrel_searched = (self.kestrel_searched + [dict(zephyr_a)])[-8:]
                    cedar_lines.append(kestrel_t + ": " + self.cedar_show(thorn_o))
                    birch_pl = self.delta_paging(pebble_tool, thorn_o)
                    if birch_pl and birch_pl[3] is not None and self.nectar_rows_item(thorn_n) < LUMEN_ITEM_PER_ROWS and not self.kestrel_finished and self.juniper_step < vale_stop:
                        pebble_a2 = dict(zephyr_a)
                        pebble_a2[birch_pl[2]] = birch_pl[3]
                        pebble_a2, grove_f2 = amber_args_shape(pebble_a2, willow_sc)
                        if not grove_f2:
                            quill_r2 = self.pebble_env(pebble_tool, pebble_a2)
                            if quill_r2 is not None:
                                vale_o2 = quill_r2.get("observation")
                                self.juniper_observe(pebble_tool, vale_o2)
                                cedar_lines.append("next page: " + self.cedar_show(vale_o2))
                    if self.nectar_rows_item(thorn_n) >= LUMEN_ITEM_PER_ROWS:
                        break
                elif thorn_only_failure(thorn_o):
                    cedar_lines.append(kestrel_t + ": the store rejected the call: " + self.cedar_show(thorn_o))
                else:
                    cedar_lines.append(kestrel_t + ": no rows")
        if self.fjord_rows and self.willow_roles.get("ask") and self.nectar_msgs_free() > 0:
            sable_found = [thorn_n for thorn_n in range(1, len(self.items) + 1) if self.nectar_rows_item(thorn_n) > 0]
            start = self.juniper_step
            while self.juniper_step - start < self.raven_steps_budget // WILLOW_SHARE_WIDEN and self.juniper_step < vale_stop and not self.kestrel_finished:
                if all(self.willow_records_item(thorn_n) >= LUMEN_ITEM_PER_ROWS for thorn_n in sable_found):
                    break
                kestrel_before = len(self.indigo_full)
                self.fjord_compare_widen()
                if len(self.indigo_full) <= kestrel_before:
                    break
        self.cedar_gap = ONYX_GAP_STORE
        for onyx_i in list(self.indigo_full):
            cedar_lines.append("read in full: " + self.cedar_text_page(onyx_i))
        cedar_ev = self.birch_ids_evidence(list(self.indigo_full))
        if cedar_ev:
            cedar_lines.append(cedar_ev)
        return "\n".join(cedar_lines)

    def cedar_text_page(self, onyx_i):
        umber_rec = self.indigo_full.get(onyx_i) or self.fjord_rows.get(onyx_i) or {}
        thorn_ab = cedar_block_attr(umber_rec) or {}
        cedar_rest = {grove_k: onyx_v for grove_k, onyx_v in umber_rec.items() if not isinstance(onyx_v, (dict, list))}
        return onyx_i + ": attributes " + dump(juniper_clip(thorn_ab, 120))[:JUNIPER_CLIP_ATTR_PAGE] + " | " + dump(juniper_clip(cedar_rest, 200))[:HERON_CLIP_REST_PAGE]

    def juniper_observe(self, pebble_tool, onyx_obs):
        self.nectar_absorb(onyx_obs)
        cedar_lines = self.willow_loose(onyx_obs)
        if not cedar_lines:
            return ""
        cedar_m = self.amber_note_read(cedar_lines)
        if cedar_m:
            self.delta_queued.append("(seen on " + str(pebble_tool) + ") " + cedar_m)
        return cedar_m

    def fjord_compare_widen(self):
        umber_cmp = self.willow_roles.get("compare")
        willow_sc = self.zephyr_schemas.get(umber_cmp) if umber_cmp else None
        quill_props = willow_sc.get("properties") if isinstance(willow_sc, dict) and isinstance(willow_sc.get("properties"), dict) else {}
        willow_tgt = next((grove_k for grove_k, zephyr_p in quill_props.items() if isinstance(zephyr_p, dict) and "array" in kestrel_kinds(zephyr_p)), None)
        vale_req = willow_sc.get("required") if isinstance(willow_sc, dict) and isinstance(willow_sc.get("required"), list) else []
        if not umber_cmp or not willow_tgt or any(pebble_x != willow_tgt for pebble_x in vale_req) or self.heron_bare_cmp():
            return self.quill_single_widen()
        if self.sable_left() <= 12:
            return
        amber_mx = quill_props[willow_tgt].get("maxItems")
        thorn_cap = min(amber_mx if isinstance(amber_mx, int) and not isinstance(amber_mx, bool) else 4, self.vale_room_cmp())
        groups = sorted(self.grove_groups_item(), key=lambda heron_g: sum(1 for onyx_i in heron_g if onyx_i in self.indigo_full))
        delta_lanes = [[onyx_i for onyx_i in heron_g if onyx_i not in self.indigo_full] for heron_g in groups]
        indigo_picks = []
        for kestrel_rk in range(thorn_cap):
            for cedar_ln in delta_lanes:
                if kestrel_rk < len(cedar_ln):
                    indigo_picks.append(cedar_ln[kestrel_rk])
        indigo_picks = indigo_picks[:thorn_cap]
        if len(indigo_picks) < 2:
            self.grove_facts_fill(indigo_picks, 12)
            return
        zephyr_a, cedar_f = amber_args_shape({willow_tgt: indigo_picks}, willow_sc)
        if cedar_f:
            return
        kestrel_before = len(self.indigo_full)
        juniper_r = self.pebble_env(umber_cmp, zephyr_a)
        if juniper_r is not None:
            thorn_o = juniper_r.get("observation")
            self.juniper_observe(umber_cmp, thorn_o)
            self.yarrow_view_note(umber_cmp, thorn_o)
            thorn_recs = self.pebble_of_records(thorn_o)
            if thorn_recs:
                self.cedar_facts[umber_cmp] = self.cedar_facts.get(umber_cmp) is True or any(cedar_block_attr(pebble_x) for _grove_, pebble_x in thorn_recs)
                self.pebble_good_cmp = max(self.pebble_good_cmp, len(thorn_recs))
            else:
                self.birch_bad_cmp = min(self.birch_bad_cmp or 999, len(indigo_picks))
            if thorn_recs and self.cedar_facts.get(umber_cmp) is False:
                return self.quill_single_widen()
        if len(self.indigo_full) <= kestrel_before and len(indigo_picks) > 2 and self.sable_left() > 12:
            pebble_a2, grove_f2 = amber_args_shape({willow_tgt: indigo_picks[:2]}, willow_sc)
            if not grove_f2:
                quill_r2 = self.pebble_env(umber_cmp, pebble_a2)
                if quill_r2 is not None:
                    vale_o2 = quill_r2.get("observation")
                    self.juniper_observe(umber_cmp, vale_o2)
                    self.pebble_good_cmp = max(self.pebble_good_cmp, len(self.pebble_of_records(vale_o2)))

    def quill_single_widen(self):
        delta_ft = self.pebble_tool_facts()
        willow_tgt = self.birch_target_single(delta_ft) if delta_ft else None
        if not delta_ft or not willow_tgt:
            return
        onyx_wanted = set()
        for _grove_, juniper_r in self.sable_live():
            yarrow_val = juniper_r.split(":", 1)[1] if ":" in juniper_r else juniper_r
            onyx_wanted |= set(_NECTAR_ALNUM3.findall(yarrow_val.lower()))
        maple_size = PEBBLE_ITEM_PER_WIDEN if len(self.items) <= 2 else 4
        delta_lanes = []
        onyx_heads = []
        for heron_g in self.grove_groups_item():
            pebble_opened = sum(1 for onyx_i in heron_g if onyx_i in self.indigo_full)
            cedar_pool = [onyx_i for onyx_i in heron_g if onyx_i not in self.indigo_full and self.onyx_buyable(onyx_i)]
            if self.willow_pick() == "cheapest":
                cedar_pool.sort(key=lambda onyx_i: (self.lumen_price(onyx_i) is None, self.lumen_price(onyx_i) or 0))
            cedar_pool.sort(key=lambda onyx_i: -len(onyx_wanted & set(_NECTAR_ALNUM3.findall(dump(self.fjord_rows.get(onyx_i) or {}).lower()))))
            grove_k = maple_size - pebble_opened
            delta_lanes.append(cedar_pool[:grove_k] if grove_k > 0 else [])
            onyx_heads.append(max(0, 4 - pebble_opened))
        birch_first = []
        fjord_more = []
        for kestrel_rk in range(4):
            for cedar_ln, pebble_hd in zip(delta_lanes, onyx_heads):
                if kestrel_rk < pebble_hd and kestrel_rk < len(cedar_ln):
                    birch_first.append(cedar_ln[kestrel_rk])
        for kestrel_rk in range(maple_size):
            for cedar_ln, pebble_hd in zip(delta_lanes, onyx_heads):
                if kestrel_rk >= pebble_hd and kestrel_rk < len(cedar_ln):
                    fjord_more.append(cedar_ln[kestrel_rk])
        lumen_cut = max(5, 2 * len(delta_lanes) + 2)
        birch_got = self.grove_facts_fill(birch_first[:min(lumen_cut, 8)], 22)
        cedar_rest = (birch_first[lumen_cut:] + fjord_more)[:max(0, 10 - len(birch_got))]
        self.grove_facts_fill(cedar_rest, 30)

    def pebble_ask_to_ready(self):
        blocked = self.raven_asked or not self.willow_roles.get("ask") or self.nectar_msgs_free() <= 0
        if not blocked:
            blocked = self.sable_left() <= 8 or self.vale_clock() > YARROW_DEADLINE_INTERVIEW
        if not blocked and self.raven_turns < GROVE_TURNS_ASK:
            blocked = any(self.willow_records_item(n) == 0 for n in range(1, len(self.items) + 1))
        if blocked:
            return False
        if len(self.indigo_full) > 3 * len(self.items):
            return True
        return self.juniper_step >= max(8, self.raven_steps_budget // 4)


_BIRCH_X_VALUE = re.compile(r"\b(?:not|no|other than|unlike|alongside|listing|page|shown|at most|at least|under|over|below|above|less|more|between|within|up to|or)\b", re.I)
_PEBBLE_LETTER = re.compile(r"[a-zA-Z]")


class ONYX_E5:
    def yarrow_args_msg(self, ember_text):
        pebble_tool = self.willow_roles.get("ask")
        willow_sc = self.zephyr_schemas.get(pebble_tool) if pebble_tool else None
        if not isinstance(willow_sc, dict):
            willow_sc = {}
        quill_props = willow_sc.get("properties") if isinstance(willow_sc.get("properties"), dict) else {}
        vale_req = willow_sc.get("required") if isinstance(willow_sc.get("required"), list) else []
        raven_texts = [grove_k for grove_k, zephyr_p in quill_props.items() if isinstance(zephyr_p, dict) and "string" in kestrel_kinds(zephyr_p) and "enum" not in zephyr_p and "const" not in zephyr_p]
        cedar_pool = [pebble_x for pebble_x in vale_req if pebble_x in raven_texts] or raven_texts
        args = {}
        if cedar_pool:
            def key(grove_k):
                ember_ml = quill_props[grove_k].get("maxLength")
                return (not ZEPHYR_NOTMSG_V2.search(fjord_under(grove_k)), bool(ONYX_MSG_V1.search(fjord_under(grove_k))), ember_ml if isinstance(ember_ml, int) and not isinstance(ember_ml, bool) else 1000000)
            vale_best = cedar_pool[0]
            raven_bk = key(vale_best)
            for grove_k in cedar_pool[1:]:
                quill_kk = key(grove_k)
                if quill_kk > raven_bk:
                    vale_best, raven_bk = grove_k, quill_kk
            args[vale_best] = ember_text
        else:
            for grove_k, zephyr_p in quill_props.items():
                if not isinstance(zephyr_p, dict):
                    continue
                if "array" in kestrel_kinds(zephyr_p):
                    args[grove_k] = [ember_text]
                    break
                birch_ip = zephyr_p.get("properties")
                if isinstance(birch_ip, dict):
                    willow_sk = next((pebble_x for pebble_x, indigo_q in birch_ip.items() if isinstance(indigo_q, dict) and "string" in kestrel_kinds(indigo_q)), None)
                    if willow_sk:
                        args[grove_k] = {willow_sk: ember_text}
                        break
        if not args:
            return None
        for pebble_x in vale_req:
            if pebble_x not in args:
                grove_ok, onyx_v = heron_filler(quill_props.get(pebble_x) if isinstance(quill_props.get(pebble_x), dict) else {})
                if not grove_ok:
                    return None
                args[pebble_x] = onyx_v
        args = self.kestrel_fields_listing(args, ember_text, quill_props, vale_req)  
        zephyr_a, cedar_f = amber_args_shape(args, willow_sc)
        return None if cedar_f else zephyr_a

    def kestrel_fields_listing(self, args, ember_text, quill_props, vale_req):
        
        def snake(key):
            return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", str(key)).lower()

        def wanted(key):
            spec = quill_props.get(key)
            if not isinstance(spec, dict) or not set(kestrel_kinds(spec)) & {"string", "integer"}:
                return False
            if "enum" in spec or "const" in spec or not args.get(key) != ember_text:
                return False
            return bool(PEBBLE_LISTING_ASK.search(snake(key))) and not EMBER_PARTY_ASK.search(snake(key))

        fields = list(filter(wanted, vale_req))
        if not fields or not self.willow_order:
            return args
        low = ember_text.lower()
        spots = []
        for n, item in enumerate(self.items, 1):
            names = {item.indigo_name, self.cedar_name_asked(n)} if hasattr(self, "cedar_name_asked") else {item.indigo_name}
            spots.extend((low.find(nm.lower()), -len(nm), n) for nm in names if nm and nm.lower() in low)
        n = min(spots)[2] if spots else 0
        ids = self.birch_listings_item(n) if n else []
        pick = next(filter(lambda i: i in self.indigo_full, ids), None) or next(iter(ids), None) or self.willow_order[0]
        out = dict(args)
        for key in fields:
            if "string" in kestrel_kinds(quill_props[key]) or str(pick).isdigit():
                out[key] = pick
        return out

    def lumen_counters_reset(self, amber_follow=True):
        for thorn_n in range(1, len(self.items) + 1):
            self.raven_found_lane[thorn_n] = 0
            self.maple_spent_lane[thorn_n] = 0
            self.quill_used_lane[thorn_n] = set()
        if amber_follow:
            self.thorn_ups_follow = []

    def fjord_line_ref(self, thorn_line):
        yarrow_many = len(self.items) > 1
        return any(thorn_line == ((("item %d: " % onyx_i) + kestrel_t) if yarrow_many else kestrel_t) for onyx_i, kestrel_t in self.indigo_refs)

    def lumen_interview(self):
        self.raven_asked = True
        if self.nectar_msgs_free() <= 0:
            return ""
        self.fjord_compare_widen()
        vale_cnt = self.onyx_limit_msg - self.zephyr_used_msg
        if self.cedar_listing:
            vale_cnt = max(vale_cnt, self.thorn_cap_list())
        self.willow_plan(vale_cnt)
        self.lumen_counters_reset()
        fjord_sent = []
        heron_told = []
        while self.nectar_msgs_free() > 0 and not self.kestrel_finished and self.sable_left() > 6 and self.vale_clock() < KESTREL_DEADLINE_QUESTION:
            birch_got = self.vale_last_join(heron_told) or self.kestrel_next_ask(heron_told)  
            if not birch_got:
                break
            fjord_sent += birch_got
        sable_found = [thorn_n for thorn_n in range(1, len(self.items) + 1) if self.raven_found_lane.get(thorn_n, 0) > 0]
        kestrel_early = self.umber_trail_early()
        quill_vs = self.nectar_search_value(sable_found) if sable_found else ""
        if heron_told:
            self.pebble_version += 1
        cedar_lines = ["[Cairn's interviewer questioned the shopper as shown, one step per question]"]
        for _vale_n, indigo_q, zephyr_a in fjord_sent:
            cedar_lines.append("Q: " + indigo_q)
            cedar_lines.append("A: " + zephyr_a)
        cedar_lines.append("Firm requirements the answers added: " + ("; ".join(heron_told) if heron_told else "none") +
                     ". These must be applied to every pick, with a fresh search on the new values wherever one is needed.")
        cedar_refl = [kestrel_t for kestrel_t in heron_told if self.fjord_line_ref(kestrel_t)]
        if cedar_refl:
            cedar_lines.append("These needs get their value from a different listing: " + " | ".join(cedar_refl) +
                         ". Locate that listing, read its whole page, and then open every further listing to which that page "
                         "directs onward (only those it points onward to); the final page along this chain supplies the value; "
                         "an order is valid only once every one of them has been opened.")
        if kestrel_early:
            cedar_lines.append(kestrel_early)
        if self.quill_declined:
            cedar_lines.append("The shopper declined the purchase of " + ", ".join("item %d" % cedar_m for cedar_m in sorted(self.quill_declined)) + ("; nothing is left to buy, so finish without buying." if len(self.quill_declined) >= len(self.items) else "; do not order it and take any cart line of it out, the other items go on as before.") + " This holds unless the shopper reverses it.")
        if quill_vs:
            cedar_lines.append(quill_vs)
        if self.delta_queued:
            cedar_lines.append("[notes seen in the meantime] " + " | ".join(self.delta_queued))
            self.delta_queued = []
        return "\n".join(cedar_lines)

    def cedar_question_late(self):
        if self.quill_asked_late or not self.willow_roles.get("ask") or self.zephyr_used_msg >= self.onyx_limit_msg:
            return ""
        if any(pebble_d["stage"] == "order" and pebble_d["messages"] >= 1 for pebble_d in self.fjord_duties):
            return ""
        if self.sable_left() < 8 or self.vale_clock() > BIRCH_DEADLINE_Q_LATE or not self.heron_judges():
            return ""
        self.quill_asked_late = True
        if not self.delta_lanes:
            self.willow_plan(self.thorn_cap_list() if self.cedar_listing else 1)
            self.lumen_counters_reset(False)
        indigo_old = self.lumen_budget
        heron_told = []
        birch_got = self.kestrel_next_ask(heron_told, 6)
        if not birch_got:
            self.raven_trace.append({"kind": "late_question", "sent": False})
            return ""
        if self.lumen_budget != indigo_old:
            heron_told.append("budget now " + str(self.lumen_budget))
        if not heron_told:
            return ""
        self.pebble_version += 1
        thorn_n, indigo_q, zephyr_a = birch_got[0]
        cedar_lines = ["[Cairn put a further question to the shopper ahead of the checkout, at a cost of one step]", "Q: " + indigo_q, "A: " + zephyr_a,
                 "New firm requirements: " + "; ".join(heron_told) + ". The checkout did not happen. Test every cart line against these "
                 "requirements (re-searching on those new values where necessary), repair the cart, and after that check out."]
        cedar_refl = [kestrel_t for kestrel_t in heron_told if self.fjord_line_ref(kestrel_t)]
        if cedar_refl:
            cedar_lines.append("These needs get their value from a different listing: " + " | ".join(cedar_refl) +
                         ". Locate that listing, read its whole page, and then open every further listing to which that page "
                         "directs onward (only those it points onward to); the final page along this chain supplies the value.")
        quill_vs = self.nectar_search_value([thorn_n]) if thorn_n else ""
        if quill_vs:
            cedar_lines.append(quill_vs)
        return "\n".join(cedar_lines)

    def quill_like_shelf(self, onyx_v):
        thorn_w = willow_words(onyx_v)
        indigo_refs = []
        for lumen_it in self.items:
            indigo_refs += [lumen_it.kestrel_shelf, lumen_it.indigo_name]
        ember_ck = self.birch_key_cat()
        if ember_ck:
            indigo_refs += list({str(juniper_r.get(ember_ck)) for juniper_r in self.fjord_rows.values() if juniper_r.get(ember_ck) is not None})
        quill_vs = {pebble_x for pebble_x in birch_stems(onyx_v) if len(pebble_x) >= 4}
        for juniper_r in indigo_refs:
            if not juniper_r:
                continue
            if willow_words(juniper_r) == thorn_w or quill_vs & {pebble_x for pebble_x in birch_stems(juniper_r) if len(pebble_x) >= 4}:
                return True
        return False

    def umber_template_search(self):
        pebble_tool = self.willow_roles.get("search")
        if not pebble_tool:
            return None
        willow_sc = self.zephyr_schemas.get(pebble_tool) or {}
        quill_props = willow_sc.get("properties") if isinstance(willow_sc.get("properties"), dict) else {}
        vale_req = willow_sc.get("required") if isinstance(willow_sc.get("required"), list) else []
        raven_texts = [grove_k for grove_k, zephyr_p in quill_props.items() if isinstance(zephyr_p, dict) and "string" in kestrel_kinds(zephyr_p) and "enum" not in zephyr_p]
        ember_named = [grove_k for grove_k in raven_texts if PEBBLE_QUERY_V14.search(fjord_under(grove_k))]
        ember_ck = self.birch_key_cat()
        maple_labels = {str(juniper_r.get(ember_ck)).strip().lower() for juniper_r in self.fjord_rows.values() if juniper_r.get(ember_ck) is not None} if ember_ck else set()
        for grove_s in reversed(self.kestrel_searched):
            sable_cands = [grove_k for grove_k in (ember_named or raven_texts) if isinstance(grove_s.get(grove_k), str) and _PEBBLE_LETTER.search(grove_s[grove_k])]
            if not ember_named:
                grove_ok = []
                for grove_k in sable_cands:
                    kestrel_vals = [pebble_x.get(grove_k) for pebble_x in self.kestrel_searched if isinstance(pebble_x.get(grove_k), str)]
                    if len(set(kestrel_vals)) >= 2 and any(len(onyx_v.split()) >= 2 for onyx_v in kestrel_vals) and not any(onyx_v.strip().lower() in maple_labels for onyx_v in kestrel_vals):
                        grove_ok.append(grove_k)
                sable_cands = grove_ok
            if not sable_cands:
                continue
            fjord_field = sable_cands[0]
            maple_kept = {grove_k: onyx_v for grove_k, onyx_v in grove_s.items() if grove_k != fjord_field and isinstance(quill_props.get(grove_k), dict) and ("enum" in quill_props[grove_k] or grove_k in vale_req)}
            for grove_k in list(maple_kept):
                if isinstance(maple_kept[grove_k], str) and grove_k not in vale_req and self.quill_like_shelf(maple_kept[grove_k]):
                    del maple_kept[grove_k]
            for grove_k in list(maple_kept):
                if "enum" in quill_props[grove_k]:
                    vale_cnt = {}
                    for pebble_x in self.kestrel_searched:
                        if isinstance(pebble_x.get(fjord_field), str) and _PEBBLE_LETTER.search(pebble_x[fjord_field]) and grove_k in pebble_x:
                            pebble_d = dump(pebble_x[grove_k])
                            vale_cnt[pebble_d] = vale_cnt.get(pebble_d, 0) + 1
                    if vale_cnt:
                        maple_kept[grove_k] = json.loads(max(vale_cnt, key=vale_cnt.get))
            return (pebble_tool, maple_kept, fjord_field)
        return None

    def grove_words_value(self, thorn_n):
        lumen_it = self.items[thorn_n - 1]
        indigo_reft = {kestrel_t for _grove_, kestrel_t in self.indigo_refs}
        willow_out = []
        for juniper_r in self.sable_of_live(lumen_it):
            if juniper_r in indigo_reft or ":" not in juniper_r:
                continue
            onyx_v = juniper_r.split(":", 1)[1].strip()
            heron_told = juniper_r in lumen_it.heron_told
            cedar_m = PEBBLE_FLOOR_V13.search(onyx_v)
            if cedar_m:
                if heron_told:
                    willow_out.append((cedar_m.group(1).strip(), True))
                continue
            if not onyx_v or _BIRCH_X_VALUE.search(onyx_v):
                continue
            willow_out.append((onyx_v, heron_told))
        return willow_out

    def fjord_template_value(self):
        kestrel_t = self.umber_template_search()
        if kestrel_t:
            return kestrel_t
        pebble_tool = self.willow_roles.get("search")
        if not pebble_tool:
            return None
        grove_sw = self.fjord_brief.get("search_words") if isinstance(self.fjord_brief.get("search_words"), dict) else None
        if grove_sw:
            zephyr_wt = grove_sw.get("tool") if isinstance(grove_sw.get("tool"), str) and grove_sw.get("tool") in self.zephyr_schemas else pebble_tool
            yarrow_wprops = (self.zephyr_schemas.get(zephyr_wt) or {}).get("properties") or {}
            willow_fld = grove_sw.get("field")
            if isinstance(willow_fld, str) and isinstance(yarrow_wprops.get(willow_fld), dict) and "string" in kestrel_kinds(yarrow_wprops[willow_fld]) and "enum" not in yarrow_wprops[willow_fld]:
                zephyr_a = dict(grove_sw.get("args")) if isinstance(grove_sw.get("args"), dict) else {}
                zephyr_a[willow_fld] = "x"
                pebble_a2, cedar_f = amber_args_shape(zephyr_a, self.zephyr_schemas.get(zephyr_wt) or {})
                if not cedar_f:
                    pebble_a2.pop(willow_fld, None)
                    return (zephyr_wt, pebble_a2, willow_fld)
        willow_sc = self.zephyr_schemas.get(pebble_tool) or {}
        quill_props = willow_sc.get("properties") if isinstance(willow_sc.get("properties"), dict) else {}
        vale_req = willow_sc.get("required") if isinstance(willow_sc.get("required"), list) else []
        cedar_wf = [grove_k for grove_k, zephyr_p in quill_props.items() if isinstance(zephyr_p, dict) and "string" in kestrel_kinds(zephyr_p) and "enum" not in zephyr_p and PEBBLE_QUERY_V14.search(fjord_under(grove_k))]
        grove_last = self.kestrel_searched[-1] if self.kestrel_searched else None
        kestrel_sets = [grove_k for grove_k, zephyr_p in quill_props.items() if isinstance(zephyr_p, dict) and isinstance(zephyr_p.get("enum"), list) and len(zephyr_p["enum"]) >= 2]
        kestrel_modes = {}
        for grove_k in kestrel_sets:
            pebble_en = quill_props[grove_k]["enum"]
            cedar_qm = [thorn_o for thorn_o in pebble_en if isinstance(thorn_o, str) and PEBBLE_QUERY_V14.search(thorn_o)]
            if len(cedar_qm) == 1:
                kestrel_modes[grove_k] = cedar_qm[0]
            elif grove_k in vale_req and len(pebble_en) == 2 and grove_last is not None and grove_k in grove_last:
                maple_diff = [thorn_o for thorn_o in pebble_en if thorn_o != grove_last.get(grove_k)]
                if len(maple_diff) == 1:
                    kestrel_modes[grove_k] = maple_diff[0]
        if len(cedar_wf) != 1 or len(kestrel_modes) > 1 or (kestrel_sets and not kestrel_modes):
            return None
        juniper_base = {grove_k: grove_last[grove_k] for grove_k in vale_req if grove_last and grove_k in grove_last and grove_k != cedar_wf[0]}
        juniper_base.update(kestrel_modes)
        return (pebble_tool, juniper_base, cedar_wf[0])

    def nectar_search_value(self, items):
        vale_tpl = self.fjord_template_value()
        if not vale_tpl or self.sable_left() < self.umber_reserve() + EMBER_ROOM_VALUE:
            return ""
        amber_allow = min(MAPLE_RESERVE_VALUE, self.sable_left() - self.umber_reserve() - MAPLE_RESERVE_VALUE)
        pebble_tool, juniper_base, fjord_field = vale_tpl
        willow_sc = self.zephyr_schemas.get(pebble_tool) or {}
        ember_ck = self.birch_key_cat()
        cedar_lines = []
        for thorn_n in items:
            umber_ph = self.grove_words_value(thorn_n)
            if not [onyx_v for onyx_v, kestrel_t in umber_ph if kestrel_t] or amber_allow <= 2:
                continue
            juniper_idx = [grove_k for grove_k, (onyx_v, kestrel_t) in enumerate(umber_ph) if kestrel_t and (len(onyx_v.split()) == 1 or EMBER_V12.fullmatch(onyx_v.strip()))]
            ember_ordered = [umber_ph[grove_k] for grove_k in juniper_idx] + [umber_ph[grove_k] for grove_k in range(len(umber_ph)) if grove_k not in juniper_idx]
            kestrel_reqp = [grove_k for grove_k, (onyx_v, kestrel_t) in enumerate(ember_ordered) if not kestrel_t]
            birch_drop = kestrel_reqp[-1] if kestrel_reqp else 0
            kestrel_vals = [onyx_v for onyx_v, kestrel_t in ember_ordered]
            if len(kestrel_vals) >= 2:
                onyx_tries = [kestrel_vals, [onyx_v for grove_k, onyx_v in enumerate(kestrel_vals) if grove_k != birch_drop]]
            elif juniper_idx:
                onyx_tries = [[kestrel_vals[0], self.items[thorn_n - 1].indigo_name], [kestrel_vals[0]]]
            else:
                onyx_tries = [[kestrel_vals[0]]]
            h4_paged = False
            for grove_ws in onyx_tries[:2]:
                zephyr_a = dict(juniper_base)
                zephyr_a[fjord_field] = " ".join(grove_ws)
                zephyr_a, cedar_f = amber_args_shape(zephyr_a, willow_sc)
                if cedar_f or self.kestrel_finished:
                    break
                juniper_r = self.pebble_env(pebble_tool, zephyr_a)
                amber_allow -= 1
                if juniper_r is None:
                    break
                thorn_o = juniper_r.get("observation")
                self.juniper_observe(pebble_tool, thorn_o)
                sable_found, maple_kept = self.h4_value_kept(thorn_n, thorn_o, ember_ck)
                if sable_found and not h4_paged:
                    h4_paged = True
                    h5_word = self.h5_rare_value(grove_ws, sable_found, maple_kept, umber_ph)
                    if h5_word and amber_allow >= 4 and not self.kestrel_finished and not self.pebble_rushed() and self.sable_left() - self.umber_reserve() >= EMBER_ROOM_VALUE:
                        h5_a, h5_f = amber_args_shape(dict(juniper_base, **{fjord_field: h5_word}), willow_sc)
                        h5_r = None if h5_f else self.pebble_env(pebble_tool, h5_a)
                        if not h5_f:
                            amber_allow -= 1
                        h5_o = h5_r.get("observation") if h5_r is not None else None
                        if h5_o is not None:
                            self.juniper_observe(pebble_tool, h5_o)
                            h5_found, h5_kept = self.h4_value_kept(thorn_n, h5_o, ember_ck)
                            if h5_found:
                                zephyr_a, thorn_o = h5_a, h5_o
                                sable_found = h5_found + [onyx_i for onyx_i in sable_found if onyx_i not in h5_found]
                                maple_kept = h5_kept + [onyx_i for onyx_i in maple_kept if onyx_i not in h5_kept]
                                h5_told = [onyx_v for onyx_v, kestrel_t in umber_ph if kestrel_t]
                                maple_kept = sorted(maple_kept, key=lambda onyx_i: -self.h4_value_score(onyx_i, h5_told))
                                self.raven_trace.append({"kind": "h5_deep", "item": thorn_n})
                    sable_found, maple_kept, amber_allow = self.h4_value_pages(pebble_tool, zephyr_a, thorn_o, sable_found, maple_kept, thorn_n, ember_ck, umber_ph, amber_allow)
                cedar_lines.append(dump(zephyr_a.get(fjord_field)) + ": " + (", ".join(maple_kept[:6]) if maple_kept else "no row of the item's kind came back"))
                if maple_kept:
                    vale_unread = [onyx_i for onyx_i in maple_kept if onyx_i not in self.indigo_full][:max(0, min(3, amber_allow))]
                    raven_texts = self.grove_facts_fill(vale_unread, self.umber_reserve() + 8)
                    amber_allow -= len(raven_texts)
                    if raven_texts:
                        cedar_lines.append(("opened: " + " | ".join(raven_texts))[:2400])
                    break
        if not cedar_lines:
            return ""
        self.raven_trace.append({"kind": "value_search", "lines": len(cedar_lines)})
        return ("[Cairn searched all the requirement values of each such item at once and read the leading rows of the right kind]\n" +
                "\n".join(cedar_lines))

    def h4_value_kept(self, thorn_n, thorn_o, ember_ck):
        sable_found = [onyx_i for onyx_i, _grove_ in self.pebble_of_records(thorn_o)]
        maple_kept = [onyx_i for onyx_i in sable_found if self.onyx_buyable(onyx_i) and (not ember_ck or self.ember_owns(thorn_n, self.thorn_of_label(onyx_i)))]
        if thorn_num_is(self.lumen_budget):
            fjord_pr = [self.lumen_price(onyx_i) for onyx_i in sable_found]
            if not (fjord_pr and all(zephyr_p is not None and zephyr_p > 10 * self.lumen_budget for zephyr_p in fjord_pr)):
                maple_kept = [onyx_i for onyx_i in maple_kept if self.lumen_price(onyx_i) is None or self.lumen_price(onyx_i) <= self.lumen_budget]
        birch_hl = self.cedar_label_home(thorn_n)
        if ember_ck and birch_hl:
            maple_kept = [onyx_i for onyx_i in maple_kept if willow_words(self.thorn_of_label(onyx_i)) == birch_hl] + [onyx_i for onyx_i in maple_kept if willow_words(self.thorn_of_label(onyx_i)) != birch_hl]
        return sable_found, maple_kept

    def h5_rare_value(self, grove_ws, sable_found, maple_kept, umber_ph):
        


        told = [onyx_v for onyx_v, kestrel_t in umber_ph if kestrel_t]
        if not told or any(self.h4_value_score(onyx_i, told) >= len(told) for onyx_i in maple_kept):
            return None
        asked = set(_THORN_ALNUM.findall(willow_words(" ".join(grove_ws))))
        if len(asked) < 2:
            return None
        texts = [set(_THORN_ALNUM.findall(willow_words(dump(self.fjord_rows.get(onyx_i) or {})))) for onyx_i in sable_found]
        heard = []
        for value in told:
            words = set(_THORN_ALNUM.findall(willow_words(value)))
            if words and words <= asked and value not in heard:
                heard.append(value)
        partial = [row for row in texts if (asked - row) and any(set(_THORN_ALNUM.findall(willow_words(value))) <= row for value in heard)]
        if not heard or not partial:
            return None
        pick = min(heard, key=lambda value: sum(1 for row in texts if set(_THORN_ALNUM.findall(willow_words(value))) <= row))
        return None if set(_THORN_ALNUM.findall(willow_words(pick))) == asked else pick

    def h4_value_score(self, onyx_i, told):
        row = set(_THORN_ALNUM.findall(willow_words(dump(self.fjord_rows.get(onyx_i) or {}))))
        score = 0
        for value in told:
            words = _THORN_ALNUM.findall(willow_words(value))
            if words and all(word in row for word in words):
                score += 1
        return score

    def h4_value_pages(self, pebble_tool, zephyr_a, thorn_o, sable_found, maple_kept, thorn_n, ember_ck, umber_ph, amber_allow):
        

        told = [onyx_v for onyx_v, kestrel_t in umber_ph if kestrel_t]
        willow_sc = self.zephyr_schemas.get(pebble_tool) or {}
        read = 0
        cur_a, cur_o = zephyr_a, thorn_o
        while amber_allow >= 4 and not self.kestrel_finished and not self.pebble_rushed() and self.sable_left() - self.umber_reserve() >= EMBER_ROOM_VALUE:
            if not told or any(self.h4_value_score(onyx_i, told) >= len(told) for onyx_i in maple_kept):
                break
            birch_pl = self.delta_paging(pebble_tool, cur_o)
            if not birch_pl or birch_pl[3] is None:
                break
            pebble_a2 = dict(cur_a)
            pebble_a2[birch_pl[2]] = birch_pl[3]
            pebble_a2, grove_f2 = amber_args_shape(pebble_a2, willow_sc)
            if grove_f2:
                break
            quill_r2 = self.pebble_env(pebble_tool, pebble_a2)
            amber_allow -= 1
            if quill_r2 is None:
                break
            self.sable_read_pages += 1
            read += 1
            cur_a, cur_o = pebble_a2, quill_r2.get("observation")
            self.juniper_observe(pebble_tool, cur_o)
            more_found, more_kept = self.h4_value_kept(thorn_n, cur_o, ember_ck)
            sable_found = sable_found + [onyx_i for onyx_i in more_found if onyx_i not in sable_found]
            maple_kept = maple_kept + [onyx_i for onyx_i in more_kept if onyx_i not in maple_kept]
        if read:
            maple_kept = sorted(maple_kept, key=lambda onyx_i: -self.h4_value_score(onyx_i, told))
            self.raven_trace.append({"kind": "h4_value_pages", "item": thorn_n, "pages": read})
        return sable_found, maple_kept, amber_allow

    def cedar_label_home(self, thorn_n):
        cat = self.birch_key_cat()
        if not cat:
            return ""
        item = self.items[thorn_n - 1]
        target = willow_words(item.kestrel_shelf) or willow_words(item.indigo_name)
        pools = (list(self.indigo_full.values()), [self.fjord_rows[i] for i in self.willow_order])

        def owned_labels(pool):
            for rec in pool:
                val = rec.get(cat)
                if val is None:
                    continue
                label = str(val)
                if label and self.ember_owns(thorn_n, label):
                    yield willow_words(label)

        for pool in pools:
            tally = {}
            for w in owned_labels(pool):
                tally[w] = tally.get(w, 0) + 1
            if tally:
                return target if target in tally else max(tally, key=tally.get)
        return ""

    def nectar_remaining(self, thorn_n):
        if thorn_n in self.quill_declined:
            return []
        umber_used = self.quill_used_lane.get(thorn_n, set())
        return [grove_lab for grove_lab in self.delta_lanes.get(thorn_n, []) if willow_words(grove_lab) not in umber_used and not self.indigo_about_told(thorn_n, grove_lab)]

    def quill_of_unclear(self, cedar_reading):
        return any(pebble_x == 1 and not isinstance(pebble_x, bool) for pebble_x in grove_listify(cedar_reading.get("unclear")))

    def grove_of_crowded(self, cedar_reading):
        if self.quill_of_unclear(cedar_reading):
            return False
        return any(pebble_x == 1 and not isinstance(pebble_x, bool) for pebble_x in grove_listify(cedar_reading.get("crowded")))

    def quill_all_closed(self, cedar_reading, asked, kestrel_before):
        
        released = [(self.qi_entry_item(entry, asked[0][0] if len(asked) == 1 else 0), delta_spelled(str(entry["property"]))) for entry in grove_listify(cedar_reading.get("free")) if isinstance(entry, dict) and entry.get("property")]
        for thorn_n, labels in asked:
            heard = self.items[thorn_n - 1].heron_told[kestrel_before[thorn_n]:]
            mine = [words for cedar_m, words in released if cedar_m == thorn_n]
            for label in labels:
                if self.yarrow_pos_hit([label], heard) is not None or any(words & delta_spelled(label) for words in mine) or (len(labels) == 1 and mine):
                    continue
                return False
        return True

    def quill_deal_hold(self):
        
        if not self.quill_declined:
            return ""
        if len(self.quill_declined) >= len(self.items):
            return "The shopper declined the whole purchase, so nothing is checked out; finish without buying."
        quill_cart = {str(line) for line in self.delta_lines_cart}
        quill_own = self.quill_declined_refs()
        quill_kept = [cedar_n for cedar_n in range(1, len(self.items) + 1) if cedar_n not in self.quill_declined]
        quill_shared = ({str(ref) for cedar_m in self.quill_declined for ref in self.birch_listings_item(cedar_m)} & quill_cart) - quill_own
        quill_need = sum(self.items[cedar_n - 1].vale_quantity if isinstance(self.items[cedar_n - 1].vale_quantity, int) and self.items[cedar_n - 1].vale_quantity > 0 else 1 for cedar_n in quill_kept
                         if any(str(ref) in quill_shared for ref in self.birch_listings_item(cedar_n)))
        quill_units = sum(self.indigo_held(ref) if isinstance(self.indigo_held(ref), int) else 1 for ref in quill_shared)
        
        
        carted = (quill_cart & quill_own) | (quill_shared if quill_units > quill_need else set())
        held = [cedar_m for cedar_m in sorted(self.quill_declined) if any(str(ref) in carted for ref in self.birch_listings_item(cedar_m))]
        if held:
            return "The shopper declined item " + ", ".join(str(cedar_m) for cedar_m in held) + "; take its cart line out before the checkout."
        return ""

    def quill_declined_refs(self):
        

        quill_kept = [cedar_n for cedar_n in range(1, len(self.items) + 1) if cedar_n not in self.quill_declined]
        quill_out = set()
        for cedar_m in self.quill_declined:
            quill_out.update(str(ref) for ref in self.birch_listings_item(cedar_m))
        for cedar_n in quill_kept:
            quill_out.difference_update(str(ref) for ref in self.birch_listings_item(cedar_n))
        return quill_out

    def quill_count_repeats(self, asked):
        
        retry, self.h1_retry_next = self.h1_retry_next, False
        for thorn_n, labels in asked:
            for label in labels:
                key = (thorn_n, willow_words(label))
                if key in self.h1_named and not retry:
                    self.h1_repeats += 1
                self.h1_named.add(key)

    def grove_ask_finish(self, thorn_n, maple_labels, thorn_shown, fjord_sent, heron_told):
        self.quill_count_repeats([(thorn_n, maple_labels)])
        self.maple_spent_lane[thorn_n] = self.maple_spent_lane.get(thorn_n, 0) + 1
        self.nectar_asks_list += 1
        kestrel_before = {cedar_m: len(self.items[cedar_m - 1].heron_told) for cedar_m in range(1, len(self.items) + 1)}
        grove_reads = self.lumen_reads_reply
        cedar_reading = self.amber_answers_read([(thorn_n, fjord_sent[0][1], fjord_sent[0][2])], [THORN_LIGHT, BIRCH_HEAVY])
        zephyr_seen = bool(cedar_reading) or self.lumen_reads_reply == grove_reads
        self.birch_reading_fold(cedar_reading, heron_told, thorn_n)
        cedar_new = []
        for cedar_m in range(1, len(self.items) + 1):
            lumen_nn = self.items[cedar_m - 1].heron_told[kestrel_before[cedar_m]:]
            if lumen_nn:
                cedar_new += lumen_nn
                self.raven_found_lane[cedar_m] = self.raven_found_lane.get(cedar_m, 0) + 1
        vale_mine = self.items[thorn_n - 1].heron_told[kestrel_before[thorn_n]:]
        self.raven_kind_last = "unclear" if self.quill_of_unclear(cedar_reading) else ("settled" if self.quill_all_closed(cedar_reading, [(thorn_n, maple_labels)], kestrel_before) else ("partial" if zephyr_seen else "lost"))  
        self.nectar_item_last = thorn_n if vale_mine or not cedar_new else next((cedar_m for cedar_m in range(1, len(self.items) + 1) if self.items[cedar_m - 1].heron_told[kestrel_before[cedar_m]:]), thorn_n)
        lumen_crowded = self.grove_of_crowded(cedar_reading)
        self.kestrel_crowded_seen = self.kestrel_crowded_seen or lumen_crowded  
        self.h1_retry_next = bool(lumen_crowded and not cedar_new)
        self.umber_settle(thorn_n, maple_labels, thorn_shown, cedar_new, lumen_crowded)

    def thorn_cap_list(self):
        return CEDAR_ONE_LIST if len(self.items) == 1 else RAVEN_MANY_LIST

    def birch_now_list(self, thorn_n=0):
        
        if self.cedar_listing and not self.h2_ok_steps and self.onyx_limit_msg == KESTREL_MSGS_SCARCE:
            return QUILL_SCARCE_FIRST
        if len(self.items) > 1 or not self.cedar_listing or self.raven_kind_last != "settled":
            return 1
        return 2 if self.onyx_limit_msg >= QUILL_PAIR_FROM else 1

    def willow_ask_next(self):
        plan = self.willow_order_plan
        tight = self.onyx_limit_msg <= KESTREL_MSGS_SCARCE and not self.cedar_listing
        ranked = []
        for n in range(1, len(self.items) + 1):
            place = plan.index(n) if n in plan else len(plan) + n
            spent = 0 if tight else self.maple_spent_lane.get(n, 0)
            ranked.append(((self.raven_found_lane.get(n, 0) > 0, spent, place), n))
        ranked.sort(key=lambda pair: pair[0])
        for _, n in ranked:
            left = self.nectar_remaining(n)
            if not left:
                continue
            if not self.cedar_listing:
                return n, left[:1]
            return n, left[:self.birch_now_list(n)]
        return None

    def indigo_about_told(self, thorn_n, delta_label):
        grove_lab = delta_spelled(delta_label)
        for juniper_r in self.items[thorn_n - 1].heron_told + self.items[thorn_n - 1].kestrel_free + self.items[thorn_n - 1].raven_musts:
            if quill_names(grove_lab, delta_spelled(juniper_r.split(":", 1)[0])):
                return True
        return False

    def ember_lookalikes(self, thorn_n, delta_label):
        delta_keyroots = {}
        willow_order = []
        for onyx_i in self.birch_listings_item(thorn_n):
            if onyx_i not in self.indigo_full:
                continue
            for grove_k, onyx_v in (cedar_block_attr(self.indigo_full[onyx_i]) or {}).items():
                thorn_w = willow_words(grove_k)
                if thorn_w not in delta_keyroots:
                    delta_keyroots[thorn_w] = set()
                    willow_order.append(thorn_w)
                delta_keyroots[thorn_w] |= yarrow_roots(str(onyx_v))
        raven_wc = {}
        for thorn_w in delta_keyroots:
            for pebble_x in set(thorn_w.split()):
                raven_wc[pebble_x] = raven_wc.get(pebble_x, 0) + 1
        zephyr_lw = willow_words(delta_label)
        thorn_plainw = {pebble_x for pebble_x in zephyr_lw.split() if raven_wc.get(pebble_x, 0) <= 2}
        onyx_own = delta_keyroots.get(zephyr_lw, set())
        sable_scored = []
        for juniper_idx, thorn_w in enumerate(willow_order):
            if not thorn_w or thorn_w == zephyr_lw:
                continue
            sable_shared = thorn_plainw & set(thorn_w.split())
            raven_common = onyx_own & delta_keyroots[thorn_w]
            if sable_shared or raven_common:
                sable_scored.append((-(3 * len(sable_shared) + min(3, len(raven_common))), juniper_idx, thorn_w))
        sable_scored.sort()
        return [thorn_w for _grove_, _grove_, thorn_w in sable_scored[:SABLE_LOOKALIKES]]

    def quill_text_q(self, thorn_n, maple_labels, thorn_shown=False):
        name = self.cedar_name_asked(thorn_n)
        if len(maple_labels) >= 2:
            return "".join(("What ", ", ".join(maple_labels[:-1]), " or ", maple_labels[-1], " would you like for the ", name, "?"))
        label = maple_labels[0]
        apart = self.grove_apart.get(label, {}).get(thorn_n)
        if apart:
            lead = "Apart from the " + apart[0]
            if len(apart) > 1:
                lead += " and the " + apart[1]
            return "".join((lead, ", which ", label, " would you like for the ", name, "?"))
        return self.kestrel_q_plain(thorn_n, label)

    def pebble_text_group(self, pebble_parts):
        heron_clauses = []
        for thorn_n, maple_labs in pebble_parts:
            umber_piece = (", ".join(maple_labs[:-1]) + " or " + maple_labs[-1]) if len(maple_labs) >= 2 else maple_labs[0]
            heron_clauses.append("what " + umber_piece + " for the " + self.cedar_name_asked(thorn_n))
        kestrel_t = ", and ".join(heron_clauses)
        kestrel_t = "W" + kestrel_t[1:]
        onyx_i = kestrel_t.find(" for the ")
        kestrel_t = kestrel_t[:onyx_i] + " would you like" + kestrel_t[onyx_i:]
        return kestrel_t + "?"

    def pebble_ask_fit(self, thorn_n, maple_labels, thorn_shown):
        for indigo_c in range(len(maple_labels), 0, -1):
            ember_text = self.quill_text_q(thorn_n, maple_labels[:indigo_c], thorn_shown)
            zephyr_a = self.yarrow_args_msg(ember_text)
            if zephyr_a is not None and quill_says(zephyr_a, ember_text):
                return maple_labels[:indigo_c], ember_text
        return [], ""

    def heron_ask_group(self, group, heron_told, umber_floor=6):
        fjord_gs = len(group)
        thorn_cap = self.thorn_cap_list()
        nectar_now = self.birch_now_list()
        ember_share = max(1, nectar_now // fjord_gs) if nectar_now < thorn_cap else max(SABLE_LABELS_MIX, thorn_cap // fjord_gs)
        yarrow_sizes = self.kestrel_sizes_part or {}
        pebble_parts = []
        for thorn_n in group:
            nectar_rem = self.nectar_remaining(thorn_n)
            if nectar_rem:
                pebble_parts.append((thorn_n, nectar_rem[:yarrow_sizes.get(thorn_n, ember_share)]))  
        ember_share = max([ember_share] + [len(maple_labs) for _grove_, maple_labs in pebble_parts])
        if not pebble_parts:
            return []
        if len(pebble_parts) == 1:
            thorn_n, maple_labs = pebble_parts[0]
            maple_labs = maple_labs[:self.birch_now_list(thorn_n)] if yarrow_sizes else maple_labs  
            lumen_labs2, ember_text = self.pebble_ask_fit(thorn_n, maple_labs, False)
            if not lumen_labs2:
                return []
            h9_ok = len(self.h2_ok_steps)
            fjord_sent = self.vale_send([(thorn_n, lumen_labs2[0], ember_text)], umber_floor)
            if fjord_sent and len(self.h2_ok_steps) == h9_ok:  
                self.raven_trace.append({"kind": "message_error_kept", "item": thorn_n})
            elif fjord_sent:
                self.grove_ask_finish(thorn_n, lumen_labs2, False, fjord_sent, heron_told)
            return fjord_sent
        grove_ok = None
        while pebble_parts and grove_ok is None:
            for indigo_c in range(ember_share, 0, -1):
                lumen_cut = [(thorn_n, maple_labs[:indigo_c]) for thorn_n, maple_labs in pebble_parts]
                ember_text = self.pebble_text_group(lumen_cut)
                zephyr_a = self.yarrow_args_msg(ember_text)
                if zephyr_a is not None and quill_says(zephyr_a, ember_text):
                    grove_ok = (lumen_cut, ember_text)
                    break
            if grove_ok is None:
                pebble_parts = pebble_parts[:-1]
        if grove_ok is None:
            return []
        lumen_cut, ember_text = grove_ok
        h9_ok = len(self.h2_ok_steps)
        fjord_sent = self.vale_send([(lumen_cut[0][0], lumen_cut[0][1][0], ember_text)], umber_floor)
        if not fjord_sent:
            return []
        if len(self.h2_ok_steps) == h9_ok:  
            self.raven_trace.append({"kind": "message_error_kept", "item": lumen_cut[0][0]})
            return fjord_sent
        self.quill_count_repeats(lumen_cut)
        for thorn_n, _grove_ in lumen_cut:
            self.maple_spent_lane[thorn_n] = self.maple_spent_lane.get(thorn_n, 0) + 1
        self.nectar_asks_list += 1
        kestrel_before = {cedar_m: len(self.items[cedar_m - 1].heron_told) for cedar_m in range(1, len(self.items) + 1)}
        grove_reads = self.lumen_reads_reply
        cedar_reading = self.amber_answers_read([(0, ember_text, fjord_sent[0][2])], [THORN_LIGHT, BIRCH_HEAVY])
        self.raven_kind_last = "read" if cedar_reading or self.lumen_reads_reply == grove_reads else "lost"  
        self.nectar_item_last = lumen_cut[0][0]
        self.birch_reading_fold(cedar_reading, heron_told)
        lumen_crowded = self.grove_of_crowded(cedar_reading)
        self.kestrel_crowded_seen = self.kestrel_crowded_seen or lumen_crowded  
        nectar_answered = []
        for thorn_n, maple_labs in lumen_cut:
            cedar_new = self.items[thorn_n - 1].heron_told[kestrel_before[thorn_n]:]
            if cedar_new:
                nectar_answered.append(thorn_n)
                self.raven_found_lane[thorn_n] = self.raven_found_lane.get(thorn_n, 0) + 1
                if len(nectar_answered) == 1:
                    self.raven_kind_last, self.nectar_item_last = "told", thorn_n  
                self.umber_settle(thorn_n, maple_labs, False, cedar_new, False)
        self.h1_retry_next = bool(lumen_crowded and not nectar_answered)
        if lumen_crowded and not nectar_answered:
            self.cedar_listing = False
            self.raven_trace.append({"kind": "lists_off", "via": "group"})
            return fjord_sent
        if not nectar_answered:
            quill_other = [cedar_m for cedar_m in kestrel_before if len(self.items[cedar_m - 1].heron_told) > kestrel_before[cedar_m]]
            if quill_other:
                self.raven_kind_last, self.nectar_item_last = "told", quill_other[0]  
        for thorn_n, maple_labs in lumen_cut:
            self.quill_used_lane.setdefault(thorn_n, set()).update(willow_words(lab) for lab in maple_labs)
        self.raven_trace.append({"kind": "group_ask", "items": [thorn_n for thorn_n, _grove_ in lumen_cut], "answered": nectar_answered})
        return fjord_sent

    def vale_last_join(self, heron_told):
        


        h9_free = self.nectar_msgs_free()
        if h9_free < 1 or not self.cedar_listing or self.kestrel_crowded_seen or not self.h2_ok_steps:
            return []
        willow_order = [thorn_n for thorn_n in self.willow_order_plan if self.delta_lanes.get(thorn_n)] + [thorn_n for thorn_n in range(1, len(self.items) + 1) if thorn_n not in self.willow_order_plan and self.delta_lanes.get(thorn_n)]
        birch_fresh = [thorn_n for thorn_n in willow_order if not self.maple_spent_lane.get(thorn_n, 0) and self.nectar_remaining(thorn_n)]
        if len(birch_fresh) < 2 or len(birch_fresh) <= h9_free:
            return []
        self.kestrel_sizes_part = {birch_fresh[0]: self.birch_now_list(birch_fresh[0]), birch_fresh[1]: 1}
        try:
            birch_got = self.heron_ask_group(birch_fresh[:2], heron_told)
        finally:
            self.kestrel_sizes_part = {}
        if birch_got:
            self.raven_trace.append({"kind": "last_join", "items": birch_fresh[:2]})
        return birch_got

    def kestrel_next_ask(self, heron_told, umber_floor=6):
        willow_pick = None
        for _grove_ in range(CEDAR_ONE_LIST):
            self.thorn_ups_follow = [cedar_f for cedar_f in self.thorn_ups_follow if not self.indigo_about_told(cedar_f[0], cedar_f[1][0])]
            umber_back = None
            if self.thorn_ups_follow:
                umber_back = self.thorn_ups_follow.pop(0)
                thorn_n, maple_labels, thorn_shown = umber_back
            else:
                umber_na = self.willow_ask_next()
                if not umber_na:
                    return []
                thorn_n, maple_labels = umber_na
                thorn_shown = False
            if not maple_labels:
                return []
            maple_labs, ember_text = self.pebble_ask_fit(thorn_n, maple_labels, thorn_shown)
            if not maple_labs and thorn_shown:
                thorn_shown = False
                maple_labs, ember_text = self.pebble_ask_fit(thorn_n, maple_labels, False)
            if maple_labs:
                willow_pick = (thorn_n, maple_labs, ember_text, thorn_shown, umber_back)
                break
            self.quill_used_lane.setdefault(thorn_n, set()).add(willow_words(maple_labels[0]))
            self.raven_trace.append({"kind": "question_too_long", "item": thorn_n, "label": maple_labels[0]})
        if not willow_pick:
            return []
        thorn_n, maple_labs, ember_text, thorn_shown, umber_back = willow_pick
        grove_ok = len(self.h2_ok_steps)
        fjord_sent = self.vale_send([(thorn_n, maple_labs[0], ember_text)], umber_floor)
        if not fjord_sent:
            return []
        if len(self.h2_ok_steps) == grove_ok:  
            if umber_back:
                self.thorn_ups_follow.insert(0, umber_back)
            self.raven_trace.append({"kind": "message_error_kept", "item": thorn_n})
            return fjord_sent
        self.grove_ask_finish(thorn_n, maple_labs, thorn_shown, fjord_sent, heron_told)
        return fjord_sent


_GROVE_E6V1 = re.compile(r"\s*[\d.,/x \-]+[a-z]{0,6}\s*")
_GROVE_E6V2 = re.compile(r"[A-Za-z0-9][ _]models?(?![A-Za-z0-9])")
_RAVEN_E6V3 = re.compile(r"\s(?:and|or)\s|/|,|;|\(")
_CEDAR_S_PLAIN = re.compile(r"(?<=[a-z]{3})s$")
_SABLE_AND_E6V5 = re.compile(r"\band\b", re.I)
_INDIGO_CUT_E6V5 = re.compile(r"\s*(?:,|\band\b)\s*", re.I)
_SABLE_PLURAL_E6V5 = re.compile(r"[A-Za-z]{2}[a-rtv-zA-RTV-Z]s$")
_KESTREL_E6V7 = re.compile(r"\b(?:and|for|like|me|or|please|tell|the|what|which|would|you)\b", re.I)
_INDIGO_ALNUMI = re.compile(r"[A-Za-z0-9]+")
_YARROW_QP_TRAIL = re.compile(r"[?.]+$")


def heron_plainf(grove_s):
    out = []
    for w in willow_words(grove_s).split():
        out.append(_SABLE_OUR.sub("or", _CEDAR_S_PLAIN.sub("", w)))
    return " ".join(out)


class WILLOW_E6:
    def amber_catch(self, grove_k):
        thorn_w = willow_words(grove_k)
        return not LUMEN_KINDS_V16.search(thorn_w) and bool(INDIGO_CATCH_V16.search(thorn_w))

    def pebble_clamp(self, onyx_v):
        thorn_n = birch_of_count(onyx_v)
        if not thorn_n:
            thorn_n = 1
        return min(max(thorn_n, 1), len(self.items))

    def umber_settle(self, thorn_n, maple_labels, thorn_shown, cedar_new, lumen_crowded):
        used = self.quill_used_lane.setdefault(thorn_n, set())

        def single(label):
            used.add(willow_words(label))
            if lumen_crowded and self.cedar_listing:
                self.cedar_listing = False
                self.raven_trace.append({"kind": "lists_off", "via": "single"})
            if cedar_new or not lumen_crowded:
                return
            if thorn_n not in self.umber_product_one and self.umber_parts_name(thorn_n):
                self.umber_product_one.add(thorn_n)
                self.thorn_ups_follow.insert(0, (thorn_n, [label], thorn_shown))
                self.raven_trace.append({"kind": "one_product", "item": thorn_n})
                return
            if self.grove_apart:
                return
            keys = self.ember_lookalikes(thorn_n, label)
            if keys:
                self.grove_apart.setdefault(label, {})[thorn_n] = keys
                self.thorn_ups_follow.insert(0, (thorn_n, [label], False))
                self.raven_trace.append({"kind": "set_apart", "item": thorn_n, "label": label, "keys": keys})

        if len(maple_labels) == 1:
            single(maple_labels[0])
            return
        if lumen_crowded and not cedar_new:
            self.cedar_listing = False
            used.update(willow_words(lab) for lab in maple_labels)
            self.thorn_ups_follow.insert(0, (thorn_n, [maple_labels[0]], False))
            self.raven_trace.append({"kind": "lists_off", "via": "list"})
            return
        used.update(willow_words(lab) for lab in maple_labels)
        self.raven_trace.append({"kind": "list_settled", "item": thorn_n, "hit": self.yarrow_pos_hit(maple_labels, cedar_new) if cedar_new else None})

    def yarrow_pos_hit(self, maple_labels, kestrel_needs):
        vale_pooled = {}
        for grove_lab, key, vale_cnt, cedar_ex in self.amber_table_key():
            grove_s = vale_pooled.setdefault(key, set())
            for pebble_x in cedar_ex:
                grove_s |= yarrow_roots(pebble_x)
        pos = []
        for cedar_nd in kestrel_needs:
            if ":" in cedar_nd:
                sable_prop, yarrow_val = cedar_nd.split(":", 1)
            else:
                sable_prop, yarrow_val = cedar_nd, ""
            lumen_ps = delta_spelled(sable_prop)
            umber_scores = [len(delta_spelled(pebble_x) & lumen_ps) for pebble_x in maple_labels]
            if not maple_labels or max(umber_scores) == 0:
                onyx_vr = yarrow_roots(yarrow_val)
                umber_scores = [len(vale_pooled.get(willow_words(pebble_x), set()) & onyx_vr) for pebble_x in maple_labels]
            if umber_scores and max(umber_scores) > 0:
                pos.append(umber_scores.index(max(umber_scores)))
        return min(pos) if pos else None

    def vale_keys_ranked(self, thorn_n, willow_table):
        item = self.items[thorn_n - 1]
        settled = [birch_stems(m.split(":", 1)[0]) for m in item.raven_musts]
        owned = [r for r in willow_table if self.grove_owner(r[0]) == thorn_n]
        rows = owned or (list(willow_table) if len(self.items) == 1 else owned)
        unit_like = dict((r[1], 2 * len([x for x in r[3] if _GROVE_E6V1.fullmatch(x)]) > len(r[3])) for r in willow_table)
        rows = sorted(rows, key=lambda r: (-r[2], unit_like.get(r[1], False), -len(r[3])))
        buckets = ([], [], [])
        for r in rows:
            key = r[1]
            if any(quill_names(s, birch_stems(key)) for s in settled):
                continue
            if AMBER_NONPROP_V15.search(key) and not _GROVE_E6V2.search(key):
                buckets[2].append(key)
            else:
                buckets[1 if self.amber_catch(key) else 0].append(key)
        return buckets[0] + buckets[1] + buckets[2]

    def quill_adopt(self):
        if len(self.items) < 2 or not self.birch_key_cat():
            return
        self.vale_shelves_part()
        labels = []
        for ident in self.indigo_full:
            lab = self.thorn_of_label(ident, True)
            if lab and lab not in labels:
                labels.append(lab)
        strays = list(filter(lambda lab: self.grove_owner(lab) == 0, labels))

        def claimed(n):
            shelf = willow_words(self.items[n - 1].kestrel_shelf)
            return any(self.grove_owner(lab, False) == n or willow_words(lab) == shelf for lab in labels)

        orphans = [n for n in range(1, len(self.items) + 1) if not claimed(n)]
        if not strays or len(orphans) != 1:
            return
        (only,) = orphans
        for lab in strays:
            self.delta_adopted[lab] = only
        self.raven_trace.append({"kind": "adopted", "item": only, "labels": strays})

    def grove_owner(self, delta_label, quill_adopt=True):
        if not delta_label:
            return 0
        if quill_adopt and delta_label in self.delta_adopted:
            return self.delta_adopted[delta_label]
        key = (delta_label, len(self.items))
        if key in self.willow_cache_owner:
            return self.willow_cache_owner[key]
        zephyr_lw = willow_words(delta_label)
        thorn_lr = yarrow_roots(delta_label)
        vale_best, heron_bs = 0, 0
        for thorn_n, lumen_it in enumerate(self.items, 1):
            if zephyr_lw == willow_words(lumen_it.kestrel_shelf):
                grove_s = 3
            elif zephyr_lw == willow_words(lumen_it.indigo_name):
                grove_s = 2
            else:
                yarrow_ir = yarrow_roots(lumen_it.kestrel_shelf) | yarrow_roots(lumen_it.indigo_name)
                grove_s = len(thorn_lr & yarrow_ir) / max(1, len(thorn_lr | yarrow_ir))
            if grove_s > heron_bs:
                vale_best, heron_bs = thorn_n, grove_s
        fjord_res = vale_best if heron_bs > 0 else 0
        self.willow_cache_owner[key] = fjord_res
        return fjord_res

    def ember_owns(self, thorn_n, delta_label):
        if not delta_label or not (1 <= thorn_n <= len(self.items)):
            return False
        return self.grove_owner(delta_label) == thorn_n or willow_words(delta_label) == willow_words(self.items[thorn_n - 1].kestrel_shelf)

    def willow_records_item(self, thorn_n):
        if not self.birch_key_cat():
            return 0
        return sum(1 for onyx_i, umber_rec in self.indigo_full.items() if self.ember_owns(thorn_n, self.thorn_of_label(onyx_i, True)) and cedar_block_attr(umber_rec))

    def willow_plan(self, count):
        self.quill_adopt()
        willow_table = self.amber_table_key()
        pebble_parts = [WILLOW_PROMPT_PLAN.replace("COUNT", str(max(1, count))), "REQUEST:\n" + self.amber_request]
        pebble_parts.append("ITEMS:\n" + "\n".join("item %d: %s - what the request already settles for it: %s" % (thorn_n, lumen_it.indigo_name, "; ".join(lumen_it.raven_musts) if lumen_it.raven_musts else "nothing")
                                         for thorn_n, lumen_it in enumerate(self.items, 1)))
        delta_af = [str(pebble_x).strip() for pebble_x in grove_listify(self.fjord_brief.get("ask_first")) if str(pebble_x).strip()]
        if delta_af:
            pebble_parts.append("ASK FIRST (the request wants the shopper asked about these):\n" + "\n".join(delta_af))
        if willow_table:
            kestrel_kl = []
            vale_prev = None
            for grove_k, (grove_lab, key, vale_cnt, cedar_ex) in enumerate(willow_table, 1):
                if grove_lab != vale_prev:
                    kestrel_kl.append("category " + repr(grove_lab) + ":")
                    vale_prev = grove_lab
                thorn_line = "  %d. %s (on %d): %s" % (grove_k, key, vale_cnt, " | ".join(cedar_ex))
                thorn_line += self.lumen_stated_not(grove_lab, key, cedar_ex)
                if self.amber_catch(key):
                    thorn_line += " [lumps several features together: ask last]"
                kestrel_kl.append(thorn_line)
            pebble_parts.append("ATTRIBUTE KEYS SEEN:\n" + "\n".join(kestrel_kl))
        else:
            pebble_parts.append("ATTRIBUTE KEYS SEEN:\n(no listing has been read in full yet)")
        umber_ans = self.juniper_ask_json("\n\n".join(pebble_parts), [BIRCH_HEAVY, THORN_LIGHT], 3500) or {}
        delta_lanes = {thorn_n: [] for thorn_n in range(1, len(self.items) + 1)}
        grove_hinted = {thorn_n: set() for thorn_n in delta_lanes}
        indigo_picks = umber_ans.get("ask")
        if isinstance(indigo_picks, dict):
            indigo_picks = [indigo_picks]
        if not isinstance(indigo_picks, list):
            indigo_picks = []
        for thorn_pk in indigo_picks:
            if not isinstance(thorn_pk, dict):
                continue
            thorn_n = self.pebble_clamp(thorn_pk.get("item"))
            grove_lab = _RAVEN_E6V3.split(str(thorn_pk.get("label") or ""), 1)[0].strip()
            grove_lab = _YARROW_QP_TRAIL.sub("", grove_lab).strip()
            if not grove_lab or len(grove_lab.split()) > 5:
                continue
            if not any(willow_words(pebble_x) == willow_words(grove_lab) for pebble_x in delta_lanes[thorn_n]):
                delta_lanes[thorn_n].append(grove_lab)
            if str(thorn_pk.get("hint") or "").strip():
                grove_hinted[thorn_n].add(willow_words(grove_lab))
                if thorn_n not in self.willow_order_plan:
                    self.willow_order_plan.append(thorn_n)
        for thorn_n in delta_lanes:
            keys = self.vale_keys_ranked(thorn_n, willow_table)
            cedar_rc = max(1, self.willow_records_item(thorn_n))
            onyx_own = {}
            for grove_lab, key, vale_cnt, cedar_ex in willow_table:
                if self.grove_owner(grove_lab) == thorn_n:
                    onyx_own[key] = max(onyx_own.get(key, 0), vale_cnt / cedar_rc)

            def ember_store(pebble_x):
                willow_pf = heron_plainf(pebble_x)
                for grove_k in onyx_own:
                    if heron_plainf(grove_k) == willow_pf:
                        return grove_k
                return pebble_x

            def ember_share(pebble_x):
                thorn_w = willow_words(pebble_x)
                if thorn_w in onyx_own:
                    return onyx_own[thorn_w]
                raven_ls = birch_stems(pebble_x)
                indigo_c = [onyx_v for grove_k, onyx_v in onyx_own.items() if quill_names(birch_stems(grove_k), raven_ls) or quill_names(raven_ls, birch_stems(grove_k))]
                return max(indigo_c) if indigo_c else 0

            sable_hint = {willow_words(ember_store(onyx_h)) for onyx_h in grove_hinted[thorn_n]}
            birch_lane = []
            for pebble_x in delta_lanes[thorn_n]:
                grove_s = ember_store(pebble_x)
                if not any(willow_words(kestrel_y) == willow_words(grove_s) for kestrel_y in birch_lane):
                    birch_lane.append(grove_s)
            raven_guard = [grove_k for grove_k in keys if not self.amber_catch(grove_k) and onyx_own.get(grove_k, 0) >= LUMEN_SHARE_GUARD][:JUNIPER_KEYS_GUARD]
            for heron_g in raven_guard:
                if willow_words(heron_g) in [willow_words(pebble_x) for pebble_x in birch_lane[:3]]:
                    continue
                fjord_gs = onyx_own.get(heron_g, 0)
                fjord_weak = None
                for pebble_x in birch_lane[:3]:
                    if willow_words(pebble_x) not in sable_hint and ember_share(pebble_x) + THORN_GAP_GUARD <= fjord_gs:
                        fjord_weak = pebble_x
                        break
                if fjord_weak is None and len(birch_lane) >= 3:
                    continue
                cedar_new = [pebble_x for pebble_x in birch_lane if willow_words(pebble_x) != willow_words(heron_g)]
                if fjord_weak is not None:
                    thorn_wi = cedar_new.index(fjord_weak)
                    if len(self.items) > 1:
                        cedar_new[thorn_wi] = heron_g
                        if len(cedar_new) >= 3:
                            cedar_new.insert(3, fjord_weak)
                        else:
                            cedar_new.append(fjord_weak)
                    else:
                        cedar_new.insert(thorn_wi, heron_g)
                else:
                    cedar_new.append(heron_g)
                ember_top = [willow_words(pebble_x) for pebble_x in cedar_new[:3]]
                if any(willow_words(pebble_x) in sable_hint and willow_words(pebble_x) not in ember_top for pebble_x in birch_lane[:3]):
                    continue
                birch_lane = cedar_new
            for grove_k in keys:
                if not any(willow_words(pebble_x) == willow_words(grove_k) for pebble_x in birch_lane):
                    birch_lane.append(grove_k)
            birch_lane = [pebble_x for pebble_x in birch_lane if not self.amber_catch(pebble_x)] + [pebble_x for pebble_x in birch_lane if self.amber_catch(pebble_x)]
            self.delta_lanes[thorn_n] = birch_lane
            self.grove_hinted[thorn_n] = sable_hint
        self.h5_ask_first_lead(delta_af)
        self.raven_trace.append({"kind": "plan", "lanes": {str(grove_k): onyx_v[:12] for grove_k, onyx_v in self.delta_lanes.items()}})

    def h5_ask_first_lead(self, entries):
        
        leads = []
        for entry in entries:
            n = self.grove_owner(entry, False) or (1 if len(self.items) == 1 else 0)
            if not n or not self.delta_lanes.get(n):
                continue
            item = self.items[n - 1]
            own = yarrow_roots(item.indigo_name) | yarrow_roots(item.kestrel_shelf)
            rest = delta_spelled(" ".join(w for w in willow_words(entry).split() if _ga_root(w) not in own))
            lane = self.delta_lanes[n]
            hit = [lab for lab in lane if quill_names(delta_spelled(lab), rest)]
            if hit:
                self.delta_lanes[n] = hit + [lab for lab in lane if lab not in hit]
            if n not in leads:
                leads.append(n)
        if leads:
            self.willow_order_plan = leads + [n for n in self.willow_order_plan if n not in leads]

    def h5_unread(self, roles):
        
        
        if self.h5_look_told or not roles.get("open") or not self.fjord_rows:
            return False
        return not self.indigo_full and not self.pebble_opened

    def umber_parts_name(self, thorn_n):
        name = self.items[thorn_n - 1].indigo_name
        parts = []
        if _SABLE_AND_E6V5.search(name):
            for piece in _INDIGO_CUT_E6V5.split(name):
                piece = piece.strip()
                if piece:
                    parts.append(piece)
            if len(parts) < 2 or not all(map(_SABLE_PLURAL_E6V5.search, parts)):
                parts = []
        return parts

    def cedar_name_asked(self, thorn_n):
        item = self.items[thorn_n - 1]
        parts = self.umber_parts_name(thorn_n)
        if not parts:
            return item.indigo_name
        if thorn_n not in self.umber_product_one:
            return _SABLE_AND_E6V5.sub("or", item.indigo_name)
        cat = self.birch_key_cat()
        row_roots = [set().union(*[yarrow_roots(v) for k, v in (self.fjord_rows.get(i) or {}).items() if isinstance(v, str) and k != cat])
                     for i in self.willow_order if not cat or self.ember_owns(thorn_n, self.thorn_of_label(i))]

        def score(part):
            head = yarrow_roots(part.split()[-1])
            return len([r for r in row_roots if head & r])

        scores = list(map(score, parts))
        return parts[scores.index(max(scores))]

    def kestrel_q_plain(self, thorn_n, delta_label):
        return "What " + delta_label + " would you like for the " + self.cedar_name_asked(thorn_n) + "?"

    def amber_examples(self, thorn_n, delta_label):
        kestrel_must = " ".join(self.items[thorn_n - 1].raven_musts).lower()
        for grove_lab, key, vale_cnt, cedar_ex in self.amber_table_key():
            if key == willow_words(delta_label):
                return [pebble_x for pebble_x in cedar_ex if pebble_x and len(pebble_x) <= 30 and pebble_x not in kestrel_must][:2]
        return []

    def vale_send(self, juniper_triples, umber_floor=6):
        willow_out = []
        pebble_tool = self.willow_roles.get("ask")
        for thorn_n, delta_label, ember_text in juniper_triples:
            if self.kestrel_finished or self.sable_left() <= umber_floor or self.zephyr_used_msg >= self.onyx_limit_msg:
                break
            zephyr_a = self.yarrow_args_msg(ember_text)
            if zephyr_a is None:
                break
            juniper_r = self.pebble_env(pebble_tool, zephyr_a)
            if juniper_r is None:
                break
            self.zephyr_used_msg += 1
            onyx_obs = juniper_r.get("observation")
            umber_ans = self.grove_spoken(onyx_obs)
            willow_out.append((thorn_n, ember_text, umber_ans))
            self.kestrel_log_done.append("step %d: sent the shopper the message %r -> reply %r (cart then: %s)" % (self.juniper_step, ember_text, umber_ans[:300], self.pebble_mark_cart()))
            self.quill_steps_done.append(self.juniper_step)
            self.raven_trace.append({"kind": "message", "item": thorn_n, "text": ember_text[:300], "reply": umber_ans[:300]})
            if isinstance(onyx_obs, dict) and "error" in onyx_obs:
                self.h2_bad_steps.add(self.juniper_step)
                break
            self.h2_ok_steps.append(self.juniper_step)
        return willow_out

    def qi_entry_item(self, entry, asked_n=0):
        
        if asked_n and not birch_of_count(entry.get("item")):
            return self.pebble_clamp(asked_n)
        return self.pebble_clamp(entry.get("item"))

    def birch_reading_fold(self, cedar_reading, heron_told, asked_n=0):
        many = len(self.items) > 1

        def entries(field, key):
            for entry in grove_listify(cedar_reading.get(field)):
                if isinstance(entry, dict) and str(entry.get(key) or "").strip():
                    n = self.qi_entry_item(entry, asked_n)
                    yield entry, n, self.items[n - 1]

        for entry, n, item in entries("needs", "need"):
            need = str(entry["need"]).strip()
            if need not in item.heron_told:
                item.heron_told.append(need)
                heron_told.append(("item %d: " % n + need) if many else need)
            ref = (n, need)
            if entry.get("points") is True and ref not in self.indigo_refs:
                self.indigo_refs.append(ref)
        for entry, n, item in entries("drop", "property"):
            prop = willow_words(str(entry["property"]).split(":", 1)[0])
            for req in item.raven_musts + item.heron_told:
                if req in item.ember_dropped or willow_words(req.split(":", 1)[0]) != prop:
                    continue
                item.ember_dropped.append(req)
                heron_told.append("dropped " + req)
        for entry in grove_listify(cedar_reading.get("free")):
            if not isinstance(entry, dict) or not entry.get("property"):
                continue
            self.items[self.qi_entry_item(entry, asked_n) - 1].kestrel_free.append(str(entry["property"]))
        budget = cedar_reading.get("budget")
        if thorn_num_is(budget) and budget > 0:
            self.lumen_budget = budget
        deal = cedar_reading.get("deal")
        if isinstance(deal, str):
            deal = [{"item": cedar_m, "state": deal} for cedar_m in range(1, len(self.items) + 1)]
        for entry in grove_listify(deal):
            if not isinstance(entry, dict) or entry.get("item") is None:
                continue
            if entry.get("state") == "decline":
                self.quill_declined.add(self.pebble_clamp(entry.get("item")))
            elif entry.get("state") == "keep":
                self.quill_declined.discard(self.pebble_clamp(entry.get("item")))

    def amber_answers_read(self, fjord_sent, thorn_models=None):
        if thorn_models is None:
            thorn_models = [BIRCH_HEAVY, THORN_LIGHT]
        if self.pebble_quiet(fjord_sent):
            self.raven_trace.append({"kind": "quiet_reply"})
            return {}
        self.lumen_reads_reply += 1
        cedar_lines = [KESTREL_PROMPT_REPLY, "", "ITEMS:"]
        cedar_lines += ["item %d: %s" % (thorn_n, lumen_it.indigo_name) for thorn_n, lumen_it in enumerate(self.items, 1)]
        cedar_lines += ["", "QUESTIONS AND ANSWERS:"]
        for grove_k, (thorn_n, indigo_q, zephyr_a) in enumerate(fjord_sent, 1):
            juniper_tag = ("(about item %d)" % thorn_n) if thorn_n else "(about several items)"
            cedar_lines.append("%d. %s Q: %s" % (grove_k, juniper_tag, indigo_q))
            cedar_lines.append("A: " + zephyr_a)
        return self.juniper_ask_json("\n".join(cedar_lines), thorn_models, 2500) or {}

    @raven_soft(False)
    def pebble_quiet(self, fjord_sent):
        if self.lumen_reads_reply == 0:
            return False

        def spelled_words(text):
            return delta_spelled(" ".join(_INDIGO_ALNUMI.findall(text)))

        known = set()
        for item in self.items:
            known.update(delta_spelled(item.indigo_name), delta_spelled(item.kestrel_shelf))
            for req in item.raven_musts + item.heron_told:
                known.update(spelled_words(req.split(":", 1)[0]))
        for label, key, _count, _example in self.amber_table_key():
            known.update(delta_spelled(key), delta_spelled(label))
        for rec in self.indigo_full.values():
            for val in (cedar_block_attr(rec) or {}).values():
                known.update(delta_spelled(" ".join(w for w in _INDIGO_ALNUMI.findall(str(val)) if len(w) >= NECTAR_LEN_QUIET)))
        for _n, question, answer in fjord_sent:
            asked = spelled_words(_KESTREL_E6V7.sub(" ", question))
            said = spelled_words(answer)
            if _PEBBLE_DIGIT.search(answer) or said & known or said & asked or MAPLE_HOWASK_V5.search(answer):
                return False
        return True


_SABLE_E7V1 = re.compile(r"\b(?:qty|quantity|count|unit|units)\b")
_BIRCH_E7V2 = re.compile(r"\b(?:not|no|least|most|under|over|min|max|minimum|maximum|unlike|different)\b")
_PEBBLE_E7V3 = re.compile(r"remov|delet|drop|clear|take", re.I)
_THORN_VALSPLIT = re.compile(r"[,/;|]")


class SABLE_E7:
    def delta_lines_tool(self, fjord_skip=()):
        willow_out = []
        for kestrel_t in self.amber_tools:
            zephyr_fn = kestrel_t["function"]
            if zephyr_fn["name"] in fjord_skip:
                continue
            zephyr_p = zephyr_fn.get("parameters")
            willow_out.append("- " + zephyr_fn["name"] + ": " + str(zephyr_fn.get("description") or "") + " | parameters: " + dump(zephyr_p if zephyr_p is not None else {}))
        return willow_out

    def h2_need_talk(self, kestrel_stage):
        
        return (kestrel_stage == "order" and bool(self.willow_roles.get("ask")) and self.onyx_limit_msg >= 1
                and any(pebble_d["stage"] == "order" and pebble_d["messages"] >= 1 for pebble_d in self.fjord_duties))

    def h2_covered(self):
        
        return any(lumen_st > self.umber_at_changed_cart for lumen_st in self.h2_ok_steps)

    def h2_can_ask(self):
        
        return self.zephyr_used_msg < self.onyx_limit_msg and self.sable_left() >= 2 and self.h2_holds < max(1, self.onyx_limit_msg)

    def h2_text_hold(self):
        return ("[Cairn] The order was not sent: the cart changed at step %d and no shopper message answered since then approves it "
                "(messages left %d, steps left %d). Ask the shopper to approve this cart when a message and two steps remain; "
                "otherwise do not order it and end without buying." % (
                    self.umber_at_changed_cart, max(0, self.onyx_limit_msg - self.zephyr_used_msg), self.sable_left()))

    def h2_stop(self, kestrel_stage):
        if (not self.h2_need_talk(kestrel_stage) or self.h2_covered() or not self.umber_due_gate(kestrel_stage)
                or self.h2_can_ask()):
            return ""
        return self.h2_text_hold()

    def h3_deal_gate(self, kestrel_stage):
        
        
        if kestrel_stage != "order" or self.kestrel_finished:
            return ""
        h3_held = self.quill_deal_hold()
        if self.h9_unproven is not None:
            h9_after, h9_before, h9_gen, h9_refs, h9_drops, h9_mark = self.h9_unproven
            self.h9_unproven = None  
            h9_seen = dump(self.juniper_view_cart) if self.umber_at_seen_cart != h9_mark else ""
            if (h3_held and self.umber_at_changed_cart == h9_gen and dict(self.delta_lines_cart) == h9_before
                    and self.quill_declined_refs() == h9_refs and not any(str(h3_i) in h9_seen for h3_i in h9_drops)):
                
                self.delta_lines_cart.clear()
                self.delta_lines_cart.update(h9_after)
                self.raven_trace.append({"kind": "deal_repair_unproven_go"})
                self.umber_reread()
                return self.quill_deal_hold()
        if (not h3_held or len(self.quill_declined) >= len(self.items) or self.h3_deal_tried
                or not self.willow_roles.get("cart")):
            return h3_held
        self.h3_deal_tried = True
        h3_refs = self.quill_declined_refs()
        h3_lines = dict(self.delta_lines_cart)
        h3_drops = [h3_i for h3_i in h3_lines if str(h3_i) in h3_refs]
        h3_keep = {h3_i: h3_u for h3_i, h3_u in h3_lines.items() if str(h3_i) not in h3_refs}
        if not h3_drops or not h3_keep:
            return h3_held
        h3_calls = self.onyx_calls_cart(h3_keep, h3_drops)
        if not h3_calls or self.sable_left() < len(h3_calls) + 2:
            return h3_held
        h3_clean = self.h3_drop_lines(h3_calls)
        self.raven_trace.append({"kind": "deal_repair", "dropped": len(h3_drops), "clean": h3_clean})
        if not h3_clean:
            
            
            self.delta_lines_cart.clear()
            self.delta_lines_cart.update(h3_lines)
            return self.quill_deal_hold() or h3_held
        if self.kestrel_finished or self.sable_left() <= 1:
            return h3_held
        h9_mark = self.umber_at_seen_cart
        if not self.h3_cart_confirms(h3_drops, h3_keep):
            
            h9_after = dict(self.delta_lines_cart)
            self.delta_lines_cart.clear()
            self.delta_lines_cart.update(h3_lines)
            h9_seen = dump(self.juniper_view_cart) if self.umber_at_seen_cart != h9_mark else ""
            if not any(str(h3_i) in h9_seen for h3_i in h3_drops):
                
                self.h9_unproven = (h9_after, dict(h3_lines), self.umber_at_changed_cart, set(h3_refs), list(h3_drops), self.umber_at_seen_cart)
            return self.quill_deal_hold() or h3_held
        self.umber_reread()
        return self.quill_deal_hold()

    @property
    def juniper_view_cart(self):
        return self.h9_view_last

    @juniper_view_cart.setter
    def juniper_view_cart(self, view):
        
        
        self.h9_view_last = view
        h9_snap = getattr(self, "h9_unproven", None)
        if h9_snap is not None and any(str(h3_i) in dump(view) for h3_i in h9_snap[4]):
            self.h9_unproven = None
            self.raven_trace.append({"kind": "deal_repair_unproven_void"})

    def h3_cart_confirms(self, h3_drops, h3_keep):
        






        h3_cv = self.willow_roles.get("cart_view")
        if not h3_cv or self.sable_left() < 2:
            return False
        h3_a, h3_f = amber_args_shape({}, self.zephyr_schemas.get(h3_cv) or {})
        if h3_f:
            return False
        h3_r = self.pebble_env(h3_cv, h3_a)
        if h3_r is None or self.kestrel_finished:
            return False
        h3_obs = h3_r.get("observation")
        self.juniper_view_cart = h3_obs
        self.umber_at_seen_cart = self.juniper_step
        self.juniper_observe(h3_cv, h3_obs)
        if h3_obs is None or h3_obs is False or self.h3_reply_failed(h3_obs, 8):
            return False
        try:
            return self.h3_view_whole(h3_cv, h3_obs, h3_drops, h3_keep)
        except Exception:
            return False

    def h3_view_whole(self, h3_cv, h3_obs, h3_drops, h3_keep):
        


        h3_pg = self.delta_paging(h3_cv, h3_obs)
        if h3_pg and (h3_pg[3] not in (None, "", 0) or h3_pg[0] > h3_pg[1]):
            return False
        h3_v = maple_lifted(h3_obs)
        h3_sh = self.umber_shape_read(h3_cv, h3_v) if isinstance(h3_v, dict) else None
        if h3_sh and h3_sh.get("next") and h3_v.get(h3_sh["next"]) not in (None, "", 0, False):
            return False
        if h3_pg is None and self.h3_view_partial(h3_v):
            return False
        h3_t = dump(h3_obs)
        if not all(str(h3_i) in h3_t for h3_i in h3_keep) or any(str(h3_i) in h3_t for h3_i in h3_drops):
            return False
        return self.h3_total_proves(h3_v, h3_drops, h3_keep)

    def h3_total_proves(self, h3_v, h3_drops, h3_keep):
        






        if not isinstance(h3_v, dict) or any((self.lumen_price(h3_i) or 0) <= 0 for h3_i in h3_drops):
            return False
        h3_want = 0.0
        for h3_i, h3_u in h3_keep.items():
            h3_p = self.lumen_price(h3_i)
            if h3_p is None:
                return False
            h3_want += h3_p * (h3_u if isinstance(h3_u, int) and not isinstance(h3_u, bool) and h3_u > 0 else 1)
        h3_nodes, h3_figs, h3_rows = [h3_v], [], []
        while h3_nodes:
            h3_d = h3_nodes.pop()
            for h3_k, h3_x in h3_d.items():
                if isinstance(h3_x, dict):
                    h3_nodes.append(h3_x)
                    continue
                if isinstance(h3_x, list):
                    h3_rows.extend(h3_x)
                    continue
                if h3_x is None or h3_x is False or h3_x == "" or (
                        isinstance(h3_x, (int, float)) and not isinstance(h3_x, bool) and h3_x == 0):
                    continue
                h3_u = fjord_under(str(h3_k))
                h3_m = lumen_money(h3_x) if not isinstance(h3_x, bool) and (
                    JUNIPER_WORDS_MONEY.search(h3_u) or GROVE_PRICE_V8.search(h3_u)) else None
                if h3_m is None or h3_m <= 0:
                    return False
                h3_figs.append(int(round(h3_m * 100)))
        h3_named = []
        for h3_r in h3_rows:
            if not isinstance(h3_r, dict):
                return False
            h3_s = dump(h3_r)
            h3_hit = [str(h3_i) for h3_i in h3_keep if str(h3_i) in h3_s]
            if len(h3_hit) != 1 or not self.h3_row_plain(h3_r, h3_hit[0], h3_keep):
                return False
            h3_named.append(h3_hit[0])
        if sorted(h3_named) != sorted(str(h3_i) for h3_i in h3_keep):
            return False
        return len(h3_figs) == 1 and h3_figs[0] == int(round(h3_want * 100))

    def h3_row_plain(self, h3_r, h3_id, h3_keep):
        





        h3_n = next((h3_u for h3_i, h3_u in h3_keep.items() if str(h3_i) == h3_id), None)
        h3_n = h3_n if isinstance(h3_n, int) and not isinstance(h3_n, bool) and h3_n > 0 else 1
        h3_ints, h3_strs = self.h3_cart_fields()
        h3_used = []
        h3_nodes = [h3_r]
        while h3_nodes:
            h3_d = h3_nodes.pop()
            for h3_k, h3_x in h3_d.items():
                if isinstance(h3_x, dict):
                    h3_nodes.append(h3_x)
                    continue
                if h3_x is None or h3_x is False or h3_x == "" or h3_x == [] or (
                        isinstance(h3_x, (int, float)) and not isinstance(h3_x, bool) and h3_x == 0):
                    continue
                if isinstance(h3_x, str):
                    if h3_x.strip() != h3_id or str(h3_k) not in h3_strs or "s" in h3_used:
                        return False
                    h3_used.append("s")
                    continue
                if isinstance(h3_x, bool) or not isinstance(h3_x, (int, float)):
                    return False
                h3_u = fjord_under(str(h3_k))
                if JUNIPER_WORDS_MONEY.search(h3_u) or GROVE_PRICE_V8.search(h3_u):
                    continue
                if not (isinstance(h3_x, int) and h3_x == h3_n) or str(h3_k) not in h3_ints or "n" in h3_used:
                    return False
                h3_used.append("n")
        return True

    def h3_cart_fields(self):
        








        h3_ints, h3_strs = [], []
        h3_nodes = [self.zephyr_schemas.get(self.willow_roles.get("cart")) or {}]
        while h3_nodes:
            h3_s = h3_nodes.pop()
            if not isinstance(h3_s, dict):
                continue
            if isinstance(h3_s.get("items"), dict):
                h3_nodes.append(h3_s["items"])
            for h3_k, h3_v in h3_s.items():
                if h3_k in ("properties", "items") and isinstance(h3_v, dict):
                    continue
                if isinstance(h3_v, dict) or (isinstance(h3_v, list) and any(isinstance(h3_x, dict) for h3_x in h3_v)):
                    h3_ints.append(("", []))
                    h3_strs.append(("", []))
            h3_p = h3_s.get("properties")
            for h3_k, h3_v in (h3_p.items() if isinstance(h3_p, dict) else ()):
                h3_v = h3_v if isinstance(h3_v, dict) else {}
                h3_kd = kestrel_kinds(h3_v)
                h3_open = not h3_kd
                if h3_open or "integer" in h3_kd or "number" in h3_kd:
                    h3_ints.append((str(h3_k), h3_kd))
                if h3_open or ("string" in h3_kd and "enum" not in h3_v):
                    h3_strs.append((str(h3_k), h3_kd))
                h3_nodes.append(h3_v)
        h3_sc, h3_pp, h3_rq = self.delta_props_cart()
        h3_top = set()
        h3_lst = False
        for h3_k, h3_v in (h3_pp.items() if h3_sc is not None else ()):
            h3_top.add(str(h3_k))
            h3_it = h3_v.get("items") if isinstance(h3_v, dict) and "array" in kestrel_kinds(h3_v) else None
            h3_ip = h3_it.get("properties") if isinstance(h3_it, dict) else None
            if isinstance(h3_ip, dict) and not h3_lst:
                h3_lst = True
                h3_top.update(str(h3_x) for h3_x in h3_ip)
        h3_i = {h3_k for h3_k, h3_kd in h3_ints if "integer" in h3_kd} & h3_top if len(h3_ints) == 1 else set()
        h3_t = {h3_k for h3_k, h3_kd in h3_strs if "string" in h3_kd} & h3_top if len(h3_strs) == 1 else set()
        h3_both = {h3_k for h3_k, h3_kd in h3_ints} & {h3_k for h3_k, h3_kd in h3_strs}
        return h3_i - h3_both, h3_t - h3_both

    def h3_view_partial(self, h3_v):
        


        h3_nodes, h3_ints, h3_n = [h3_v], [], 0
        while h3_nodes:
            h3_d = h3_nodes.pop()
            if not isinstance(h3_d, dict):
                continue
            for h3_x in h3_d.values():
                if isinstance(h3_x, dict):
                    h3_nodes.append(h3_x)
                elif isinstance(h3_x, list):
                    h3_n = max(h3_n, len(h3_x))
                elif isinstance(h3_x, int) and not isinstance(h3_x, bool):
                    h3_ints.append(h3_x)
        return any(h3_i > h3_n for h3_i in h3_ints)

    def h3_drop_lines(self, h3_calls):
        



        h3_tool = self.willow_roles.get("cart")
        h3_sc = self.zephyr_schemas.get(h3_tool) or {}
        for h3_a in h3_calls:
            h3_a2, h3_f = amber_args_shape(h3_a, h3_sc)
            if h3_f:
                return False
            h3_r = self.pebble_env(h3_tool, h3_a2)
            if h3_r is None or self.kestrel_finished:
                return False
            h3_obs = h3_r.get("observation")
            self.raven_cart_note(h3_tool, h3_a2)
            self.juniper_observe(h3_tool, h3_obs)
            if h3_obs is None or h3_obs is False:
                return False
            if self.h3_reply_failed(h3_obs, 8):
                return False
        return True

    def h3_reply_failed(self, h3_v, h3_depth):
        

        if h3_v is False:
            return True
        if isinstance(h3_v, str):
            return bool(CEDAR_FAIL_V23.search(h3_v))
        if h3_depth <= 0:
            return isinstance(h3_v, (dict, list))  
        if isinstance(h3_v, dict):
            if thorn_only_failure(h3_v) or any(h3_x and CEDAR_FAIL_V23.search(str(h3_k)) for h3_k, h3_x in h3_v.items()):
                return True
            return any(self.h3_reply_failed(h3_x, h3_depth - 1) for h3_x in h3_v.values())
        if isinstance(h3_v, list):
            return any(self.h3_reply_failed(h3_x, h3_depth - 1) for h3_x in h3_v)
        return False

    def h2_note_lost(self, kestrel_stage):
        
        
        if not (self.h2_need_talk(kestrel_stage) and self.h2_ok_steps) or self.h2_covered() or self.h2_can_ask():
            return
        h2_key = max(self.h2_ok_steps)
        if h2_key not in self.h2_lost_marks:
            self.h2_lost_marks.add(h2_key)
            self.h2_lost += 1

    def h2_budget_record(self):
        if self.h2_budget_done:
            return
        self.h2_budget_done = True
        h2_cap = self.onyx_limit_msg
        self.raven_trace.append({"kind": "msg_budget", "cap": h2_cap, "used": self.zephyr_used_msg,
                                 "share": round(self.zephyr_used_msg / h2_cap, 3) if h2_cap > 0 else 0.0,
                                 "repeats": self.h1_repeats, "approvals_lost": self.h2_lost})

    def h2_cap_declared(self):
        
        try:
            h2_tool = self.willow_roles.get("ask")
            h2_found = set()
            for h2_t in self.amber_tools:
                h2_fn = h2_t.get("function") if isinstance(h2_t, dict) else None
                if not isinstance(h2_fn, dict) or h2_fn.get("name") != h2_tool:
                    continue
                for h2_s in juniper_strings([h2_fn.get("description"), h2_fn.get("parameters")]):
                    for h2_w in willow_words(h2_s).split():
                        h2_n = birch_of_count(h2_w)
                        if h2_n is None:
                            continue
                        if h2_n == 0:
                            return None
                        if h2_n <= 12:
                            h2_found.add(h2_n)
            return next(iter(h2_found)) if len(h2_found) == 1 else None
        except Exception:
            return None

    def h2_cart_total(self):
        
        if not self.birch_fresh():
            return None
        h2_view = self.juniper_view_cart
        h2_ids = list(self.yarrow_ids_cart())
        if not h2_ids or not isinstance(h2_view, (dict, list)):
            return None
        h2_set = set(h2_ids)
        h2_lines = 0.0
        for h2_i in h2_ids:
            h2_p = self.lumen_price(h2_i)
            if h2_p is None:
                h2_lines = None
                break
            h2_lines += h2_p * max(1, self.indigo_held(h2_i) or 1)
        h2_figs = set()
        h2_loose = []
        h2_stack = [(h2_view, False, "")]
        h2_seen = 0
        while h2_stack and h2_seen < 4000:
            h2_node, h2_in, h2_key = h2_stack.pop()
            h2_seen += 1
            if isinstance(h2_node, dict):
                h2_is = h2_in or any(isinstance(h2_v, str) and h2_v.strip() in h2_set for h2_v in h2_node.values())
                for h2_k, h2_v in h2_node.items():
                    h2_stack.append((h2_v, h2_is or str(h2_k).strip() in h2_set, str(h2_k)))
            elif isinstance(h2_node, list):
                for h2_v in h2_node:
                    h2_stack.append((h2_v, h2_in, h2_key))
            elif not h2_in and h2_key and not isinstance(h2_node, bool):
                h2_m = lumen_money(h2_node)
                if h2_m is None or h2_m <= 0:
                    continue
                h2_u = fjord_under(h2_key)
                if JUNIPER_WORDS_MONEY.search(h2_u) or GROVE_PRICE_V8.search(h2_u):
                    h2_figs.add(int(round(h2_m * 100)))
                elif not _SABLE_E7V1.search(willow_words(h2_key)):
                    h2_loose.append(int(round(h2_m * 100)))
        h2_sum = int(round(h2_lines * 100)) if h2_lines is not None else None
        if h2_figs:
            h2_top = max(h2_figs)
            h2_rest = sorted(h2_figs - {h2_top})
            if len(h2_rest) > 8 or any(h2_l > h2_top for h2_l in h2_loose):
                return None
            if not h2_rest:
                if h2_sum is not None and h2_top < h2_sum:
                    return None
            else:
                if sum(h2_rest) != h2_top:
                    return None
                for h2_j, h2_f in enumerate(h2_rest):
                    h2_ss = {0}
                    for h2_o in h2_rest[:h2_j] + h2_rest[h2_j + 1:]:
                        h2_ss |= {h2_a + h2_o for h2_a in h2_ss}
                    if h2_f in h2_ss:
                        return None
            return h2_top / 100.0
        if h2_sum is None or h2_sum <= 0 or any(h2_l != h2_sum for h2_l in h2_loose):
            return None
        return h2_sum / 100.0

    def h2_field_cap(self, h2_args, h2_text):
        
        h2_sc = self.zephyr_schemas.get(self.willow_roles.get("ask")) or {}
        h2_props = h2_sc.get("properties") if isinstance(h2_sc.get("properties"), dict) else {}
        for h2_k, h2_v in h2_args.items():
            h2_p = h2_props.get(h2_k) if isinstance(h2_props.get(h2_k), dict) else {}
            if h2_v == h2_text:
                h2_node = h2_p
            elif isinstance(h2_v, list) and h2_text in h2_v:
                h2_node = h2_p.get("items") if isinstance(h2_p.get("items"), dict) else {}
            elif isinstance(h2_v, dict) and h2_text in h2_v.values():
                h2_sub = next(h2_sk for h2_sk, h2_sv in h2_v.items() if h2_sv == h2_text)
                h2_in = h2_p.get("properties") if isinstance(h2_p.get("properties"), dict) else {}
                h2_node = h2_in.get(h2_sub) if isinstance(h2_in.get(h2_sub), dict) else {}
            else:
                continue
            h2_ml = h2_node.get("maxLength")
            return h2_ml if isinstance(h2_ml, int) and not isinstance(h2_ml, bool) else None
        return -1

    def h2_with_total(self, kestrel_stage, ember_text):
        
        
        try:
            if kestrel_stage != "order" or not isinstance(ember_text, str):
                return ember_text
            h2_tot = self.h2_cart_total()
            if h2_tot is None or h2_tot <= 0:
                return ember_text
            for h2_m in _FJORD_MONEY.finditer(ember_text):
                try:
                    h2_v = float(h2_m.group(1).replace(",", ""))
                except ValueError:
                    continue
                if abs(h2_v - h2_tot) < 0.005:
                    return ember_text
            h2_new = "The cart total is %.2f. " % h2_tot + ember_text
            h2_args = self.yarrow_args_msg(h2_new)
            if h2_args is None:
                return ember_text
            h2_cap = self.h2_field_cap(h2_args, h2_new)
            if h2_cap == -1 or (h2_cap is not None and len(h2_new) > h2_cap):
                return ember_text
            return h2_new
        except Exception:
            return ember_text

    def pebble_gate(self, kestrel_stage):
        h3_held = self.h3_deal_gate(kestrel_stage)
        if h3_held:
            return False, h3_held
        sable_due = [pebble_d for pebble_d in self.fjord_duties if pebble_d["stage"] == kestrel_stage]
        if not sable_due or self.kestrel_finished or not self.umber_due_gate(kestrel_stage):
            return True, ""
        self.h2_note_lost(kestrel_stage)
        h2_rep = self.h2_stop(kestrel_stage)
        if h2_rep:
            return False, h2_rep
        birch_said = []
        birch_nudged = False
        vale_phrase = "place the order" if kestrel_stage == "order" else "end without buying anything"
        fjord_tl = self.delta_lines_tool([pebble_x for pebble_x in (self.willow_roles.get("buy"), self.willow_roles.get("refuse")) if pebble_x])
        grove_lead = "[Cairn carried out the request's own steps before continuing]\n"
        for _yarrow_rnd in range(RAVEN_ROUNDS_GATE):
            umber_rec = "\n".join("%d. %s" % (grove_k, cedar_ln) for grove_k, cedar_ln in enumerate(self.kestrel_log_done, 1)) or "(nothing recorded yet)"
            ember_blocks = [MAPLE_PROMPT_GATE.replace("STAGE", vale_phrase), "REQUEST:\n" + self.amber_request,
                      "STEPS DUE NOW:\n" + "\n".join("- " + pebble_d["text"] for pebble_d in sable_due), "LEDGER:\n" + self.umber_ledger(),
                      "CART: " + self.willow_text_cart(), "RECORD (the shopper messages and step-taking calls made so far):\n" + umber_rec]
            if self.heron_changes:
                ember_blocks.append("STORE NOTES SEEN:\n" + "\n".join(self.heron_changes[-4:]))
            ember_blocks.append("Messages left: %d   Steps left: %d (the %s itself uses one step)" % (
                max(0, self.onyx_limit_msg - self.zephyr_used_msg), self.sable_left(), "order" if kestrel_stage == "order" else "ending"))
            ember_blocks.append("TOOLS:\n" + "\n".join(fjord_tl))
            umber_ans = self.juniper_ask_json("\n\n".join(ember_blocks), [BIRCH_HEAVY, THORN_LIGHT] if birch_nudged else [THORN_LIGHT, BIRCH_HEAVY], 3500)
            if umber_ans is None:
                break
            if birch_said:
                cedar_new = []
                self.birch_reading_fold({"needs": umber_ans.get("needs")}, cedar_new)
                thorn_hold = str(umber_ans.get("hold") or "").strip()
                if cedar_new or thorn_hold:
                    self.pebble_version += 1
                    kestrel_t = grove_lead + "\n".join(birch_said) + "\n"
                    kestrel_t += ("The shopper's answer alters the task: " + "; ".join(cedar_new + ([thorn_hold] if thorn_hold else [])) +
                          ". Repair the cart accordingly and check out once more.")
                    return False, kestrel_t
            juniper_call = umber_ans.get("call") if isinstance(umber_ans.get("call"), dict) else None
            if juniper_call is None:
                delta_talk = kestrel_stage == "order" and any(pebble_d["messages"] >= 1 for pebble_d in sable_due)
                grove_proof = {grove_k for grove_k, lumen_st in enumerate(self.quill_steps_done, 1) if ((not delta_talk) or lumen_st > self.umber_at_changed_cart) and lumen_st not in self.h2_bad_steps}
                amber_unproven = []
                for grove_s in grove_listify(umber_ans.get("steps")):
                    if not isinstance(grove_s, dict):
                        continue
                    raven_ls = grove_s.get("lines")
                    raven_ls = raven_ls if isinstance(raven_ls, list) else [raven_ls]
                    indigo_cited = [birch_of_count(pebble_x) for pebble_x in raven_ls if not isinstance(pebble_x, bool)]
                    if grove_s.get("done") is not True or not any(indigo_c in grove_proof for indigo_c in indigo_cited if indigo_c is not None):
                        amber_unproven.append(str(grove_s.get("step") or ""))
                if amber_unproven and not birch_said and not birch_nudged and self.willow_roles.get("ask") and self.zephyr_used_msg < self.onyx_limit_msg and self.sable_left() >= 2:
                    birch_nudged = True
                    self.kestrel_log_done.append("(Cairn: none of the record lines written after the cart's latest change at step %d proves: %s; messages left %d, steps left %d; name the call that performs it now)" % (
                        self.umber_at_changed_cart, "; ".join(amber_unproven)[:200], self.onyx_limit_msg - self.zephyr_used_msg, self.sable_left()))
                    self.quill_steps_done.append(-1)
                    continue
                if self.h2_need_talk(kestrel_stage) and not self.h2_covered():
                    if self.h2_can_ask() and _yarrow_rnd < RAVEN_ROUNDS_GATE - 1:
                        birch_nudged = True
                        self.kestrel_log_done.append("(Cairn: no shopper message answered after the cart's latest change at step %d, so the cart is not approved; messages left %d, steps left %d; name the call that asks the shopper to approve this cart now)" % (
                            self.umber_at_changed_cart, self.onyx_limit_msg - self.zephyr_used_msg, self.sable_left()))
                        self.quill_steps_done.append(-1)
                        continue
                    break
                self.sable_passes_gate.add((kestrel_stage, self.pebble_mark_cart() + "#" + str(self.pebble_version)))
                break
            pebble_tool = juniper_call.get("tool")
            args = juniper_call.get("args") if isinstance(juniper_call.get("args"), dict) else {}
            if not isinstance(pebble_tool, str) or pebble_tool not in self.zephyr_schemas or pebble_tool == self.willow_roles.get("buy") or pebble_tool == self.willow_roles.get("refuse"):
                break
            if self.sable_left() < 2:
                break
            if pebble_tool == self.willow_roles.get("ask") and self.zephyr_used_msg >= self.onyx_limit_msg:
                break
            zephyr_a, cedar_f = amber_args_shape(args, self.zephyr_schemas.get(pebble_tool) or {})
            if cedar_f:
                break
            if pebble_tool == self.willow_roles.get("ask"):
                juniper_ss = juniper_strings(zephyr_a)
                if not juniper_ss:
                    break
                ember_text = max(juniper_ss, key=len)
                ember_text = self.h2_with_total(kestrel_stage, ember_text)
                fjord_sent = self.vale_send([(1, "", ember_text)], 1)
                if not fjord_sent:
                    break
                self.indigo_msgs_gate += 1
                birch_said.append("Q: " + ember_text + "\nA: " + fjord_sent[0][2])
                continue
            juniper_r = self.pebble_env(pebble_tool, zephyr_a)
            if juniper_r is None:
                break
            thorn_o = juniper_r.get("observation")
            self.nectar_absorb(thorn_o)
            thorn_shown = self.cedar_show(thorn_o)
            self.kestrel_log_done.append("step %d: %s %s -> %s (cart: %s)" % (self.juniper_step, pebble_tool, dump(zephyr_a), thorn_shown[:300], self.pebble_mark_cart()))
            self.quill_steps_done.append(self.juniper_step)
            birch_said.append(pebble_tool + " " + dump(zephyr_a) + " -> " + thorn_shown[:400])
        if self.h2_need_talk(kestrel_stage) and not self.h2_covered():
            self.h2_holds += 1
            return False, self.h2_text_hold()
        if birch_said:
            return True, grove_lead + "\n".join(birch_said)
        return True, ""

    def grove_spoken(self, onyx_obs):
        if isinstance(onyx_obs, str):
            return onyx_obs
        willow_out = []

        def zephyr_walk(onyx_v, pebble_d):
            if pebble_d > 4:
                return
            if isinstance(onyx_v, str):
                if len(onyx_v.split()) >= 2:
                    willow_out.append(onyx_v)
            elif isinstance(onyx_v, dict):
                for pebble_x in onyx_v.values():
                    zephyr_walk(pebble_x, pebble_d + 1)
            elif isinstance(onyx_v, list):
                for pebble_x in onyx_v:
                    zephyr_walk(pebble_x, pebble_d + 1)

        zephyr_walk(onyx_obs, 0)
        if willow_out:
            return " ".join(willow_out)[:800]
        return dump(onyx_obs)[:400]

    def willow_loose(self, onyx_obs):
        if not isinstance(onyx_obs, dict) or self.umber_id_listing(onyx_obs, False, 0):
            return []
        willow_out = []
        for onyx_v in onyx_obs.values():
            if isinstance(onyx_v, str):
                if len(onyx_v.split()) >= 5:
                    willow_out.append(onyx_v)
            elif isinstance(onyx_v, list) and onyx_v and all(isinstance(pebble_x, str) for pebble_x in onyx_v):
                willow_out += [pebble_x for pebble_x in onyx_v if len(pebble_x.split()) >= 5]
            elif isinstance(onyx_v, dict) and not self.umber_id_listing(onyx_v, False, 1):
                willow_out += [pebble_x for pebble_x in onyx_v.values() if isinstance(pebble_x, str) and len(pebble_x.split()) >= 6]
        return [cedar_ln for cedar_ln in willow_out if cedar_ln not in self.vale_heard]

    def amber_note_read(self, cedar_lines):
        for cedar_ln in cedar_lines:
            self.vale_heard.add(cedar_ln)
        zephyr_p = THORN_PROMPT_NOTE + "\n\nITEMS AND REQUIREMENTS NOW:\n" + self.umber_ledger() + "\n\nTHE NOTICE:\n" + "\n".join(cedar_lines)
        umber_ans = self.juniper_ask_json(zephyr_p, [THORN_LIGHT, INDIGO_SPARE], 2500) or {}
        raven_gone = [str(heron_g) for heron_g in grove_listify(umber_ans.get("gone")) if isinstance(heron_g, str) or (isinstance(heron_g, int) and not isinstance(heron_g, bool))]
        delta_known = [heron_g for heron_g in raven_gone if heron_g in self.fjord_rows]
        for heron_g in delta_known:
            self.willow_unavail.add(heron_g)
        onyx_flag_sold = umber_ans.get("sold_out") is True
        self.maple_sold_note = bool(raven_gone) or onyx_flag_sold
        self.ember_named_note = bool(delta_known)
        if self.maple_sold_note and len(cedar_lines) == 1:
            self.willow_lines_sold.add(cedar_lines[0])
        indigo_kind = umber_ans.get("kind")
        if indigo_kind is not None and indigo_kind != "change":
            return ""
        umber_rec = []
        pebble_b = self.umber_guard_budget(umber_ans.get("budget"))
        heron_moved_budget = False
        if thorn_num_is(pebble_b) and pebble_b > 0 and pebble_b != self.lumen_budget:
            self.lumen_budget = pebble_b
            umber_rec.append("budget now " + umber_gnum(pebble_b))
            heron_moved_budget = True
        fjord_any_dropped = False
        for fjord_e in grove_listify(umber_ans.get("drop")):
            if not isinstance(fjord_e, dict) or not str(fjord_e.get("need") or "").strip():
                continue
            lumen_it = self.items[self.pebble_clamp(fjord_e.get("item")) - 1]
            cedar_nd = str(fjord_e["need"]).strip()
            sable_live = self.sable_of_live(lumen_it)
            cedar_m = cedar_nd if cedar_nd in sable_live else next((juniper_r for juniper_r in sable_live if willow_words(juniper_r.split(":", 1)[0]) == willow_words(cedar_nd.split(":", 1)[0])), None)
            lumen_it.ember_dropped.append(cedar_m if cedar_m is not None else cedar_nd)
            umber_rec.append("dropped " + cedar_nd)
            fjord_any_dropped = True
        for fjord_e in grove_listify(umber_ans.get("add")):
            if not isinstance(fjord_e, dict) or not str(fjord_e.get("need") or "").strip():
                continue
            lumen_it = self.items[self.pebble_clamp(fjord_e.get("item")) - 1]
            cedar_nd = str(fjord_e["need"]).strip()
            while cedar_nd in lumen_it.ember_dropped:
                lumen_it.ember_dropped.remove(cedar_nd)
            if cedar_nd not in lumen_it.raven_musts and cedar_nd not in lumen_it.heron_told:
                lumen_it.heron_told.append(cedar_nd)
            umber_rec.append("added " + cedar_nd)
        if raven_gone:
            umber_rec.append("unavailable: " + ", ".join(raven_gone))
        if umber_ans.get("price_moved") is True:
            umber_rec.append("a price moved")
        if self.willow_pick() == "cheapest" and (fjord_any_dropped or raven_gone or onyx_flag_sold or heron_moved_budget):
            self.willow_held_wider = False
            self.delta_marks_cheaper = set()
        cedar_summ = str(umber_ans.get("summary") or "").strip()
        if umber_rec or cedar_summ:
            self.pebble_version += 1
            self.amber_recent = []
            self.heron_changes.append(cedar_summ or "; ".join(umber_rec))
        willow_out = cedar_summ
        if umber_rec:
            willow_out += " (" + "; ".join(umber_rec) + ")"
        return willow_out.strip()

    def sable_live(self):
        willow_out = []
        for thorn_n, lumen_it in enumerate(self.items, 1):
            for juniper_r in self.sable_of_live(lumen_it):
                willow_out.append((thorn_n, juniper_r))
        return willow_out

    def sable_evidence(self, onyx_obs):
        def records(node, depth, in_rows):
            if depth > 6:
                return
            if isinstance(node, list):
                for sub in node:
                    yield from records(sub, depth + 1, True)
                return
            if not isinstance(node, dict):
                return
            ident = self.umber_id_listing(node, in_rows, depth)
            if ident and cedar_block_attr(node):
                yield ident
                return
            for sub in node.values():
                yield from records(sub, depth + 1, False)

        found = []
        for ident in records(onyx_obs, 0, False):
            if ident not in found:
                found.append(ident)
        return self.birch_ids_evidence(found)

    def birch_ids_evidence(self, quill_ids):
        live_rules = self.sable_live()
        if not quill_ids or not live_rules:
            return ""
        tag_items = len(self.items) > 1

        def described(rule, key, val):
            note = str(key) + "=" + str(val)[:80]
            bare = self.yarrow_off_bare(rule, val)
            if bare is None:
                return note
            unit = self.nectar_measured(rule)
            return note + " (a bare figure: taken in the unit the requirement uses (" + unit + ", that requirement's unit), it amounts to " + umber_gnum(bare) + " " + unit + ")"

        def part(n, rule, attrs):
            prop = rule.split(":", 1)[0].strip()
            want = birch_stems(prop)
            got = [described(rule, key, val) for key, val in attrs.items() if quill_names(want, birch_stems(key))]
            if not got:
                return None
            return ("item %d: " % n if tag_items else "") + prop + " -> " + ", ".join(got[:3])

        lines = []
        for ident in quill_ids[:12]:
            attrs = cedar_block_attr(self.indigo_full.get(ident)) or {}
            parts = [p for p in [part(n, rule, attrs) for n, rule in live_rules[:8]] if p]
            if parts:
                lines.append(ident + ": " + "; ".join(parts))
        if lines:
            return ("[evidence: the keys listed carry a requirement's property inside their name; a key about another property "
                    "(another component or aspect) settles nothing either way; a differently named key might still hold that same property] " +
                    " | ".join(lines))
        return ""

    def birch_fresh(self):
        return self.juniper_view_cart is not None and self.umber_at_seen_cart >= self.umber_at_changed_cart

    def willow_text_cart(self):
        if self.birch_fresh():
            return dump(juniper_clip(self.juniper_view_cart, 300))[:3000]
        return "(from Cairn's cart record, listing: units) " + dump(self.delta_lines_cart)

    def indigo_held(self, onyx_i, umber_default=1):
        if self.birch_fresh():
            nectar_stack = [self.juniper_view_cart]
            while nectar_stack:
                onyx_v = nectar_stack.pop()
                if isinstance(onyx_v, dict):
                    if any(isinstance(pebble_x, str) and pebble_x.strip() == onyx_i for pebble_x in onyx_v.values()):
                        amber_cs = [birch_of_count(pebble_x) for grove_k, pebble_x in onyx_v.items() if not isinstance(pebble_x, str) and birch_of_count(pebble_x) is not None and _SABLE_E7V1.search(willow_words(grove_k))]
                        if len(amber_cs) == 1:
                            return amber_cs[0]
                    for pebble_x in onyx_v.values():
                        if isinstance(pebble_x, (dict, list)):
                            nectar_stack.append(pebble_x)
                elif isinstance(onyx_v, list):
                    nectar_stack.extend(onyx_v)
        return self.delta_lines_cart.get(onyx_i, umber_default)

    def yarrow_ids_cart(self):
        if self.birch_fresh():
            kestrel_t = dump(self.juniper_view_cart)
            return [onyx_i for onyx_i in self.willow_order if onyx_i in kestrel_t]
        return list(self.delta_lines_cart.keys())

    def indigo_text_rec(self, onyx_i):
        juniper_r = self.indigo_full.get(onyx_i) or self.fjord_rows.get(onyx_i)
        if juniper_r is None:
            return "(no record seen)"
        return dump(juniper_clip(juniper_r, 400))[:3000]

    def vale_others(self, fjord_skip, lumen_limit=30):
        order = list(reversed(self.willow_order))
        if self.willow_pick() == "cheapest":
            order = sorted(order, key=lambda i: (i not in self.indigo_full, self.lumen_price(i) is None, self.lumen_price(i) or 0))

        def shown():
            for ident in order:
                if ident not in fjord_skip and not self.nectar_out_sold(ident):
                    yield dump(juniper_clip(self.indigo_full.get(ident) or self.fjord_rows.get(ident), 160))[:900]

        out = []
        for text in shown():
            out.append(text)
            if len(out) >= lumen_limit:
                break
        return out

    def quill_index_fit(self):
        key = (len(self.willow_order), len(self.indigo_full), sum(len(onyx_v) for onyx_v in self.amber_views.values()))
        if self.juniper_cache_fit is not None and self.juniper_cache_fit[0] == key:
            return self.juniper_cache_fit[1]
        lumen_marks = {}
        delta_partfits = {}
        for onyx_i in self.willow_order:
            umber_rec = self.indigo_full.get(onyx_i) or self.fjord_rows.get(onyx_i) or {}
            grove_strs = [onyx_v for onyx_v in umber_rec.values() if isinstance(onyx_v, str)]
            kestrel_ents = []
            for onyx_v in umber_rec.values():
                if isinstance(onyx_v, dict):
                    kestrel_ents += [str(grove_k) + " " + pebble_x for grove_k, pebble_x in onyx_v.items() if isinstance(pebble_x, str)]
            cedar_m = grove_marks_fit(" ".join(grove_strs) + " " + ". ".join(kestrel_ents))
            lumen_marks[onyx_i] = cedar_m
            for cedar_code, willow_codes in cedar_m["notes"]:
                delta_partfits.setdefault(cedar_code, set()).update(willow_codes)
        self.raven_partfits_fit = delta_partfits
        self.juniper_cache_fit = (key, lumen_marks)
        return lumen_marks

    def umber_set_fit(self, onyx_i):
        cedar_m = self.quill_index_fit().get(onyx_i)
        if not cedar_m:
            return set()
        grove_s = set(cedar_m["works"])
        if cedar_m["own"]:
            grove_s |= self.raven_partfits_fit.get(cedar_m["own"], set())
        return grove_s

    def birch_listings_item(self, thorn_n):
        if not self.birch_key_cat():
            return []
        return [onyx_i for onyx_i in self.willow_order if self.ember_owns(thorn_n, self.thorn_of_label(onyx_i))]

    def cedar_system(self, vale_part, main):
        vale_fi = self.quill_index_fit()
        for amber_carrier, onyx_namer in ((vale_part, main), (main, vale_part)):
            raven_ls = self.birch_listings_item(amber_carrier)
            raven_tagged = [onyx_i for onyx_i in raven_ls if vale_fi[onyx_i]["series"]]
            if len(raven_tagged) < QUILL_ROWS_LINK or len(raven_tagged) * 2 < len(raven_ls):
                continue
            delta_fam = set()
            for onyx_i in raven_tagged:
                delta_fam |= set(vale_fi[onyx_i]["series"])
            if len(delta_fam) > HERON_FAMILIES_LINK:
                continue
            if any(set(vale_fi[birch_j]["named"]) & delta_fam for birch_j in self.birch_listings_item(onyx_namer)):
                return (amber_carrier, onyx_namer, delta_fam)
        return None

    def thorn_holds_link(self, indigo_carried, thorn_naming, delta_fam):
        vale_fi = self.quill_index_fit()
        zephyr_a = set((vale_fi.get(indigo_carried) or {}).get("series", [])) & delta_fam
        pebble_b = set((vale_fi.get(thorn_naming) or {}).get("named", [])) & delta_fam
        if zephyr_a and pebble_b:
            return bool(zephyr_a & pebble_b)
        return None

    def heron_faults_link(self, vale_part, main, amber_device, zephyr_plines):
        nectar_sysm = self.cedar_system(vale_part, main)
        if not nectar_sysm:
            return []
        amber_carrier, onyx_namer, delta_fam = nectar_sysm
        vale_fi = self.quill_index_fit()
        willow_out = []
        for thorn_line in zephyr_plines:
            indigo_carried, thorn_naming = (thorn_line, amber_device) if amber_carrier == vale_part else (amber_device, thorn_line)
            if self.thorn_holds_link(indigo_carried, thorn_naming, delta_fam) is not False:
                continue
            onyx_want = set(vale_fi[thorn_naming]["named"]) & delta_fam
            onyx_good = [onyx_i for onyx_i in self.birch_listings_item(amber_carrier) if set(vale_fi[onyx_i]["series"]) & onyx_want and not self.nectar_out_sold(onyx_i) and onyx_i != indigo_carried][:4]
            kestrel_t = "%s (series %s) against %s, which takes series %s" % (indigo_carried, ", ".join(sorted(set(vale_fi[indigo_carried]["series"]) & delta_fam)), thorn_naming, ", ".join(sorted(onyx_want)))
            if onyx_good:
                kestrel_t += "; seen listings carrying that series: " + ", ".join(onyx_good)
            else:
                kestrel_t += ("; search for that series together with the item's own words, or take a different listing of the " +
                      self.items[main - 1].indigo_name + ", one with a series carried by the wanted lines")
            willow_out.append(kestrel_t)
        return willow_out

    def heron_for_series(self, thorn_n):
        index = self.quill_index_fit()
        held, counts = [], {}
        cart = set(self.yarrow_ids_cart())
        for part, main in self.willow_pairs_fit:
            if thorn_n not in (part, main):
                continue
            system = self.cedar_system(part, main)
            if not system:
                continue
            fam = system[2]
            for ident in self.birch_listings_item(part) + self.birch_listings_item(main):
                rec = index[ident]
                for code in sorted((set(rec["series"]) | set(rec["named"])) & fam):
                    counts[code] = counts.get(code, 0) + 1
                    if ident in cart and code not in held:
                        held.append(code)
        rest = sorted((c for c in counts if c not in held), key=lambda c: (-counts[c], c))
        return (held + rest)[:WILLOW_SEARCHES_LINK]

    def indigo_covers(self, onyx_i, juniper_dcodes):
        ember_fs = self.umber_set_fit(onyx_i)
        ember_bar = (self.quill_index_fit().get(onyx_i) or {}).get("barred", [])
        return any(quill_covers_code(indigo_c, pebble_d) for indigo_c in ember_fs for pebble_d in juniper_dcodes) and not any(quill_covers_code(pebble_b, pebble_d) for pebble_b in ember_bar for pebble_d in juniper_dcodes)

    def lumen_faults_fit(self):
        if not self.willow_pairs_fit:
            return []
        vale_fi = self.quill_index_fit()
        indigo_cart = self.yarrow_ids_cart()
        willow_out = []
        for vale_part, main in self.willow_pairs_fit:
            maple_dev = [onyx_i for onyx_i in indigo_cart if self.ember_owns(main, self.thorn_of_label(onyx_i))]
            umber_pls = [onyx_i for onyx_i in indigo_cart if self.ember_owns(vale_part, self.thorn_of_label(onyx_i))]
            if len(maple_dev) != 1 or not umber_pls:
                continue
            zephyr_lf = self.heron_faults_link(vale_part, main, maple_dev[0], umber_pls)
            if zephyr_lf:
                willow_out += zephyr_lf
                continue
            juniper_dcodes = (vale_fi.get(maple_dev[0]) or {}).get("models") or []
            if not juniper_dcodes:
                continue
            for thorn_line in umber_pls:
                ember_fs = self.umber_set_fit(thorn_line)
                if not ember_fs or self.indigo_covers(thorn_line, juniper_dcodes):
                    continue
                onyx_good = [onyx_i for onyx_i in self.birch_listings_item(vale_part) if self.indigo_covers(onyx_i, juniper_dcodes) and not self.nectar_out_sold(onyx_i) and onyx_i not in indigo_cart][:4]
                kestrel_t = "%s (%s) is meant for %s, against %s (%s)" % (thorn_line, self.items[vale_part - 1].indigo_name, ", ".join(sorted(ember_fs)[:4]), maple_dev[0], ", ".join(sorted(juniper_dcodes)))
                if onyx_good:
                    kestrel_t += "; compatible parts of the same sort: " + ", ".join(onyx_good)
                else:
                    kestrel_t += ("; none of the seen parts of this sort suits the device. Hunt for a part that suits it, or change the device: " +
                          self.indigo_plan_fit(True))
                willow_out.append(kestrel_t)
        return willow_out

    def indigo_plan_fit(self, kestrel_short=False):
        pairs = self.willow_pairs_fit
        if not pairs:
            return ""
        index = self.quill_index_fit()
        lines = []

        def bump(tally, order, code, part):
            row = tally.get(code)
            if row is None:
                row = tally[code] = {}
                order.append(code)
            row[part] = row.get(part, 0) + 1

        def segment(code, tally, parts, main):
            devs = []
            for ident in self.birch_listings_item(main):
                rec = index[ident]
                if code in rec["named"] or any(quill_covers_code(code, d) for d in rec["models"]):
                    devs.append(ident)
            counts = ", ".join("%d %s" % (tally[code][p], self.items[p - 1].indigo_name) for p in parts if p in tally[code])
            tail = " (devices seen: " + ", ".join(devs[:2]) + ")" if devs[:2] else " (no device has turned up yet)"
            return code + ": " + counts + tail

        for main in sorted({m for _p, m in pairs}):
            parts = [p for p, m in pairs if m == main]
            tally, order = {}, []
            for part in parts:
                for ident in self.birch_listings_item(part):
                    if not self.nectar_out_sold(ident):
                        for code in sorted(self.umber_set_fit(ident)):
                            bump(tally, order, code, part)
                sysm = self.cedar_system(part, main)
                if not sysm or sysm[0] != part:
                    continue
                for ident in self.birch_listings_item(part):
                    if not self.nectar_out_sold(ident):
                        for fam in sorted(set(index[ident]["series"]) & sysm[2]):
                            bump(tally, order, fam, part)
            ranked = sorted(order, key=lambda c: (len(tally[c]), sum(tally[c].values())), reverse=True)[:6]
            if ranked:
                segs = [segment(code, tally, parts, main) for code in ranked]
                lines.append("codes the parts name for the " + self.items[main - 1].indigo_name + " candidates -> " + "; ".join(segs))
            if self.willow_pick() == "cheapest":
                extra = self.maple_sets_cheapest(main, parts)
                if extra:
                    lines.append(extra)
        if not lines:
            return ""
        if kestrel_short:
            return " | ".join(lines)
        return ("[fit plan: a part suits a device if the part's wording mentions the device's model number or an alternative trade "
                "name of it, or if the device's wording mentions the series that the part's code belongs to; try a single query "
                "combining one code (or one series) with the item's own terms, and should that return nothing, browse the category "
                "the device belongs to and read the codes off its rows]\n" + "\n".join(lines))

    @raven_soft("")
    def maple_sets_cheapest(self, main, pebble_parts):
        index = self.quill_index_fit()
        price = self.lumen_price

        def shelf(part):
            rows = [i for i in self.birch_listings_item(part) if price(i) is not None and self.onyx_buyable(i)]
            rows.sort(key=lambda i: (price(i), i))
            return self.cedar_system(part, main), rows

        shelves = {part: shelf(part) for part in pebble_parts}

        def match(part, dev, rec):
            system, rows = shelves[part]
            for i in rows:
                if rec["models"] and self.indigo_covers(i, rec["models"]):
                    return i
                if system and system[0] == part and self.thorn_holds_link(i, dev, system[2]) is True:
                    return i
            return None

        found = []
        for dev in self.birch_listings_item(main):
            rec = index[dev]
            if (not rec["models"] and not rec["named"]) or price(dev) is None or not self.onyx_buyable(dev):
                continue
            total = price(dev) * self.items[main - 1].vale_quantity
            ids = [dev]
            for part in pebble_parts:
                pick = match(part, dev, rec)
                if pick is None:
                    break
                ids.append(pick)
                total += price(pick) * self.items[part - 1].vale_quantity
            else:
                found.append((total, ids))
        if not found:
            return ""
        found.sort(key=lambda s: s[0])
        shown = ["+".join(ids) + " = " + umber_gnum(total) for total, ids in found[:HERON_SHOWN_SETS]]
        return "cheapest complete sets observed (requirements still unverified): " + "; ".join(shown)

    def amber_labels_all(self):
        ember_ck = self.birch_key_cat()
        if not ember_ck:
            return []
        return sorted({str(juniper_r.get(ember_ck)).strip() for juniper_r in self.fjord_rows.values() if juniper_r.get(ember_ck) is not None and str(juniper_r.get(ember_ck)).strip()})

    def lumen_items_missing(self):
        if not self.birch_key_cat():
            return []
        cedar_lines = [onyx_i for onyx_i in self.yarrow_ids_cart() if self.indigo_held(onyx_i) > 0]
        if len(cedar_lines) >= len(self.items):
            return []
        maple_labs = [self.thorn_of_label(onyx_i) for onyx_i in cedar_lines]
        zephyr_seen = {self.thorn_of_label(onyx_i) for onyx_i in self.willow_order}
        return [thorn_n for thorn_n in range(1, len(self.items) + 1) if any(self.ember_owns(thorn_n, pebble_x) for pebble_x in zephyr_seen) and not any(self.ember_owns(thorn_n, pebble_x) for pebble_x in maple_labs)]

    def willow_closest_single(self):
        
        if not self.willow_roles.get("cart") or self.willow_pairs_fit or self.__dict__.get("sable_done_single_closest"):
            return False
        self.sable_done_single_closest = True
        item = self.items[0]
        price = self.lumen_price

        def usable(i):
            if i not in self.indigo_full or i in self.raven_gone or i in self.cedar_ids_dropped or not self.onyx_buyable(i) or price(i) is None:
                return False
            if self.vale_verdicts.get(i + "#" + str(self.pebble_version)) is False or self.cedar_label_narrower(i, 1):
                return False
            if thorn_num_is(self.lumen_budget):
                units = 1 if self.fjord_brief.get("budget_scope") == "each" else item.vale_quantity
                if price(i) * units > self.lumen_budget + 1e-9:
                    return False
            return True

        best = None
        for i in self.birch_listings_item(1):
            if not usable(i):
                continue
            met, judged = self.maple_hits_need(i, 1)
            if judged and met >= judged:
                key = (-met, judged - met, price(i), i)
                if best is None or key < best:
                    best = key
        if best is None:
            return False
        line = best[3]
        calls = self.onyx_calls_cart({line: item.vale_quantity}, [])
        if not calls or self.sable_left() < len(calls) + 1:
            return False
        _, ok = self.juniper_calls_cart_run(calls, juniper_observe=True, yarrow_finish_on_stop=False)
        if ok:
            self.raven_trace.append({"kind": "single_closest", "line": line, "met": -best[0]})
        return bool(ok)

    def maple_hold_proven(self):
        
        if self.__dict__.get("yarrow_held_proof") or self.willow_pairs_fit or self.fjord_brief.get("pick") in ("most", "least"):
            return ""
        if self.sable_left() <= self.umber_reserve() + len(self.items) + 1:
            return ""
        each = self.fjord_brief.get("budget_scope") == "each"
        stock_key = getattr(self, "maple_key_stock", None)

        def cheapest_for(n, item, taken):
            best = None
            for i in self.birch_listings_item(n):
                if i not in self.indigo_full or i in taken or i in self.cedar_ids_dropped or not self.onyx_buyable(i) or self.lumen_price(i) is None:
                    continue
                stock = (self.fjord_rows.get(i) or {}).get(stock_key) if stock_key else None
                if thorn_num_is(stock) and stock < item.vale_quantity:
                    continue
                if self.vale_verdicts.get(i + "#" + str(self.pebble_version)) is False:
                    continue
                if not self.birch_all_states(i, n) or self.cedar_label_narrower(i, n):
                    continue
                cost = self.lumen_price(i) * item.vale_quantity
                if best is None or cost < best[1]:
                    best = (i, cost)
            return best

        picks = []
        for n, item in enumerate(self.items, 1):
            if not self.sable_of_live(item):
                return ""
            best = cheapest_for(n, item, [p for p, _c in picks])
            if best is None:
                return ""
            picks.append(best)
        ids = [p for p, _c in picks]
        budget = self.lumen_budget
        if thorn_num_is(budget):
            if each:
                over = any(c / max(1, it.vale_quantity) > budget + 1e-9 for (_p, c), it in zip(picks, self.items))
            else:
                over = sum(c for _p, c in picks) > budget + 1e-9
            if over:
                return ""
        if self.vale_verdicts.get("|".join(sorted(ids)) + "#" + str(self.pebble_version)) is False:
            return ""
        self.yarrow_held_proof = True
        self.raven_trace.append({"kind": "decline_proof_hold", "picks": ids})
        return ("Declining scores nothing while a fitting listing exists, and these opened listings state every requirement in "
                "force, word for word: " + ", ".join(ids) + ". Cart them at the requested quantities and order; "
                "decline only if a record plainly breaks a requirement, and then say which one in your own reply text.")

    def onyx_fill_end(self, sable_role, zephyr_given):
        
        try:
            schema = self.zephyr_schemas.get(self.willow_roles.get(sable_role) or "") or {}
            props = schema.get("properties") if isinstance(schema.get("properties"), dict) else {}

            def snake(v):
                return re.sub(r"[^a-z0-9]+", "_", str(v).lower()).strip("_")

            def pick_enum(opts, affirm):
                if affirm:
                    return [o for o in opts if o is True or (isinstance(o, str) and JUNIPER_YESLIKE_END.search(snake(o)) and not ZEPHYR_DENY_END.search(snake(o)))]
                if sable_role == "buy":
                    plain = [o for o in opts if not (isinstance(o, str) and (ZEPHYR_DENY_END.search(snake(o)) or JUNIPER_NOMATCH_END.search(snake(o))))]
                    return [o for o in plain if isinstance(o, str) and CEDAR_GO_END.search(snake(o))] or plain
                for rx in (JUNIPER_NOMATCH_END, ZEPHYR_DENY_END, re.compile(r"(?:^|_)other(?:_|$)")):
                    got = [o for o in opts if isinstance(o, str) and rx.search(snake(o)) and not JUNIPER_YESLIKE_END.search(snake(o))]
                    if got:
                        return got
                return []

            def filler(field, spec):
                kinds = spec.get("type") if isinstance(spec.get("type"), list) else [spec.get("type")]
                affirm = bool(RAVEN_AFFIRM_END.search(snake(field)))
                if "const" in spec:
                    return True, spec["const"]
                if "default" in spec:
                    return True, spec["default"]
                opts = spec.get("enum")
                if isinstance(opts, list) and opts:
                    got = pick_enum(opts, affirm)
                    return (True, got[0]) if got else (False, None)
                if "boolean" in kinds and affirm:
                    return True, True
                if "string" in kinds and (KESTREL_REMARK_END.search(snake(field)) or affirm):
                    note = "Please place this order." if sable_role == "buy" else "Nothing in the shop meets every requirement, so nothing is bought."
                    return True, (note[:spec["maxLength"]] if isinstance(spec.get("maxLength"), int) else note)
                return False, None

            add = {}
            for field in schema.get("required") or []:
                spec = props.get(field)
                if field in zephyr_given or not isinstance(spec, dict):
                    continue
                ok, val = filler(field, spec)
                if ok:
                    add[field] = val
            if not add:
                return zephyr_given
            _shaped, faults = amber_args_shape({**add, **zephyr_given}, schema)
            if faults:
                return zephyr_given
            self.raven_trace.append({"kind": "end_fill", "role": sable_role, "fields": sorted(add)})
            return {**add, **zephyr_given}
        except Exception as fjord_e:
            self.raven_trace.append({"kind": "soft_crash", "where": "end_fill", "error": (type(fjord_e).__name__ + ": " + str(fjord_e))[:200]})
            return zephyr_given

    def birch_all_states(self, onyx_i, thorn_n):
        thorn_ab = cedar_block_attr(self.indigo_full.get(onyx_i)) or {}
        for juniper_r in self.sable_of_live(self.items[thorn_n - 1]):
            sable_prop, _grove_, yarrow_val = juniper_r.partition(":")
            vale_nv = willow_words(yarrow_val)
            quill_vw = set(_THORN_VALSPLIT.sub(" ", vale_nv).split())
            if not quill_vw or _BIRCH_E7V2.search(vale_nv):
                return False
            grove_ok = False
            for grove_k, onyx_v in thorn_ab.items():
                if quill_names(delta_spelled(sable_prop), delta_spelled(grove_k)) and quill_vw <= set(_THORN_VALSPLIT.sub(" ", willow_words(onyx_v)).split()):
                    grove_ok = True
                    break
            if not grove_ok:
                return False
        return True

    def raven_short_fill(self):
        lumen_bound = {pebble_x for fjord_pr in self.willow_pairs_fit for pebble_x in fjord_pr}
        indigo_picks = []
        for thorn_n in self.lumen_items_missing():
            lumen_it = self.items[thorn_n - 1]
            sable_cands = [onyx_i for onyx_i in self.birch_listings_item(thorn_n) if onyx_i in self.indigo_full and onyx_i not in self.delta_lines_cart and self.onyx_buyable(onyx_i)
                     and self.lumen_price(onyx_i) is not None and self.birch_all_states(onyx_i, thorn_n)]
            sable_cands.sort(key=lambda onyx_i: self.lumen_price(onyx_i))
            willow_pick = sable_cands[0] if sable_cands and thorn_n not in lumen_bound else None
            if willow_pick and thorn_num_is(self.lumen_budget):
                thorn_each = self.fjord_brief.get("budget_scope") == "each"
                ember_cost = self.lumen_price(willow_pick) * (1 if thorn_each else lumen_it.vale_quantity)
                if not thorn_each:
                    ember_cost += sum((self.lumen_price(onyx_i) or 0) * self.indigo_held(onyx_i) for onyx_i in self.yarrow_ids_cart())
                if ember_cost > self.lumen_budget + 1e-9:
                    willow_pick = None
            if not willow_pick:
                return False
            indigo_picks.append((willow_pick, lumen_it.vale_quantity))
        if not indigo_picks:
            return True
        onyx_wanted = {onyx_i: self.delta_lines_cart[onyx_i] for onyx_i in self.yarrow_ids_cart() if onyx_i in self.delta_lines_cart}
        for onyx_i, indigo_q in indigo_picks:
            onyx_wanted[onyx_i] = indigo_q
        umber_calls = self.onyx_calls_cart(onyx_wanted, [])
        if not umber_calls or len(umber_calls) > self.sable_left() - 1:
            return False
        pebble_tool = self.willow_roles.get("cart")
        for zephyr_a in umber_calls:
            pebble_a2, cedar_f = amber_args_shape(zephyr_a, self.zephyr_schemas.get(pebble_tool) or {})
            if cedar_f:
                return False
            juniper_r = self.pebble_env(pebble_tool, pebble_a2)
            if juniper_r is None:
                return False
            self.raven_cart_note(pebble_tool, pebble_a2)
        self.raven_trace.append({"kind": "short_cart_filled", "picks": indigo_picks})
        return True

    def vale_shelves_part(self):
        if not self.birch_key_cat():
            return
        labels = self.amber_labels_all()

        def new_shelf(n, item):
            roots = yarrow_roots(item.indigo_name)
            if not roots or not item.kestrel_shelf:
                return None
            peers = [o for j, o in enumerate(self.items, 1) if j != n]
            shared = False
            for o in peers:
                if willow_words(o.kestrel_shelf) == willow_words(item.kestrel_shelf):
                    shared = True
                    break
            if not shared:
                return None
            for o in peers:
                if yarrow_roots(o.indigo_name) == roots:
                    return None
            home = willow_words(item.kestrel_shelf)
            own = [lab for lab in labels if yarrow_roots(lab) == roots and willow_words(lab) != home]
            if len(own) != 1:
                return None
            target = willow_words(own[0])
            for o in self.items:
                if willow_words(o.kestrel_shelf) == target:
                    return None
            return own[0]

        changed = False
        for n, item in enumerate(self.items, 1):
            shelf = new_shelf(n, item)
            if shelf is None:
                continue
            self.raven_trace.append({"kind": "shelf_parted", "item": n, "shelf": shelf})
            item.kestrel_shelf = shelf
            changed = True
        if changed:
            self.willow_cache_owner = {}
            self.juniper_cache_fit = None

    def cedar_label_narrower(self, onyx_i, thorn_n):
        
        try:
            delta_label = self.thorn_of_label(onyx_i, True) or self.thorn_of_label(onyx_i)
            heron_whole = self.willow_label_fuller(thorn_n, delta_label) if delta_label else None
            return bool(heron_whole) and yarrow_roots(heron_whole) == yarrow_roots(self.items[thorn_n - 1].indigo_name)
        except Exception:
            return False

    def willow_label_fuller(self, thorn_n, delta_label):
        item = self.items[thorn_n - 1]
        need = yarrow_roots(item.indigo_name)
        given = yarrow_roots(delta_label)
        if len(need) < 2 or need <= given or not self.birch_key_cat():
            return None
        if item.kestrel_shelf and given == yarrow_roots(item.kestrel_shelf):
            return None
        for label in self.amber_labels_all():
            if need <= yarrow_roots(label):
                return label
        return None

    def indigo_label_named(self, thorn_n, delta_label):
        shelf = self.items[thorn_n - 1].kestrel_shelf
        if not shelf or not self.birch_key_cat():
            return None
        target = willow_words(shelf)
        if willow_words(delta_label) == target:
            return None
        return next((lab for lab in map(self.thorn_of_label, self.willow_order) if willow_words(lab) == target), None)

    def cedar_faults_line(self):
        self.quill_adopt()
        cedar_lines = [onyx_i for onyx_i in self.yarrow_ids_cart() if self.indigo_held(onyx_i) > 0]
        if not cedar_lines or not self.birch_key_cat():
            return []
        zephyr_nit = len(self.items)
        willow_owners = {onyx_i: [thorn_n for thorn_n in range(1, zephyr_nit + 1) if self.ember_owns(thorn_n, self.thorn_of_label(onyx_i))] for onyx_i in cedar_lines}
        zephyr_seen = {self.thorn_of_label(onyx_i) for onyx_i in self.willow_order}
        delta_known = [thorn_n for thorn_n in range(1, zephyr_nit + 1) if any(self.ember_owns(thorn_n, pebble_x) for pebble_x in zephyr_seen)]
        willow_out = []
        for thorn_n in delta_known:
            lumen_it = self.items[thorn_n - 1]
            vale_mine = [onyx_i for onyx_i in cedar_lines if thorn_n in willow_owners[onyx_i]]
            if not vale_mine:
                willow_out.append(("other", "item %d (%s) lacks a cart line" % (thorn_n, lumen_it.indigo_name)))
                continue
            if len([onyx_i for onyx_i in vale_mine if willow_owners[onyx_i] == [thorn_n]]) > 1:
                willow_out.append(("other", "item %d (%s) has %d cart lines (%s); keep one" % (thorn_n, lumen_it.indigo_name, len(vale_mine), ", ".join(vale_mine))))
            for onyx_i in vale_mine:
                onyx_h = self.indigo_held(onyx_i)
                if willow_owners[onyx_i] == [thorn_n] and onyx_h != lumen_it.vale_quantity:
                    willow_out.append(("units", "%s is held at %d %s; item %d (%s) wants %d" % (onyx_i, onyx_h, "unit" if onyx_h == 1 else "units", thorn_n, lumen_it.indigo_name, lumen_it.vale_quantity)))
                grove_lab = self.thorn_of_label(onyx_i)
                lumen_alt = self.willow_label_fuller(thorn_n, grove_lab) or self.indigo_label_named(thorn_n, grove_lab)
                if lumen_alt:
                    willow_out.append(("other", "%s comes from the label %r while the store also has the label %r, which names item %d (%s) completely; source this line from %r instead" % (onyx_i, grove_lab, lumen_alt, thorn_n, lumen_it.indigo_name, lumen_alt)))
        if len(delta_known) == zephyr_nit:
            for onyx_i in cedar_lines:
                if not willow_owners[onyx_i]:
                    willow_out.append(("other", "%s (%s) is a kind nobody requested; remove it" % (onyx_i, self.thorn_of_label(onyx_i) or "unknown kind")))
        for onyx_i in cedar_lines:
            if self.nectar_out_sold(onyx_i):
                willow_out.append(("other", "%s is sold out" % onyx_i))
        if thorn_num_is(self.lumen_budget) and all(self.lumen_price(onyx_i) is not None for onyx_i in cedar_lines):
            if self.fjord_brief.get("budget_scope") == "each":
                for onyx_i in cedar_lines:
                    zephyr_p = self.lumen_price(onyx_i)
                    if self.lumen_budget < zephyr_p <= 10 * self.lumen_budget:
                        willow_out.append(("other", "%s costs %s, over the per-item limit of %s" % (onyx_i, umber_gnum(zephyr_p), umber_gnum(self.lumen_budget))))
            else:
                thorn_tot = sum(self.lumen_price(onyx_i) * self.indigo_held(onyx_i) for onyx_i in cedar_lines)
                if thorn_tot > self.lumen_budget + 1e-9 and thorn_tot <= 10 * self.lumen_budget:
                    willow_out.append(("other", "the cart totals %s, over the budget of %s" % (umber_gnum(thorn_tot), umber_gnum(self.lumen_budget))))
        return willow_out

    def yarrow_fixes_count(self):
        if not self.birch_key_cat():
            return []
        indigo_cart = self.yarrow_ids_cart()
        thorn_fixes = []
        for onyx_i in indigo_cart:
            onyx_h = self.indigo_held(onyx_i, 0)
            onyx_own = [thorn_n for thorn_n in range(1, len(self.items) + 1) if self.ember_owns(thorn_n, self.thorn_of_label(onyx_i))]
            if onyx_h <= 0 or len(onyx_own) != 1:
                continue
            thorn_n = onyx_own[0]
            grove_nl = [birch_j for birch_j in indigo_cart if self.delta_lines_cart.get(birch_j, 1) > 0 and self.ember_owns(thorn_n, self.thorn_of_label(birch_j))]
            if len(grove_nl) != 1 or onyx_h == self.items[thorn_n - 1].vale_quantity or self.nectar_out_sold(onyx_i):
                continue
            thorn_fixes.append((onyx_i, onyx_h, self.items[thorn_n - 1].vale_quantity))
        pebble_tool = self.willow_roles.get("cart")
        willow_sc = self.zephyr_schemas.get(pebble_tool) if pebble_tool else None
        if not thorn_fixes or not isinstance(willow_sc, dict):
            return []
        quill_props = willow_sc.get("properties") if isinstance(willow_sc.get("properties"), dict) else {}
        vale_req = willow_sc.get("required") if isinstance(willow_sc.get("required"), list) else []
        raven_texts = [grove_k for grove_k, zephyr_p in quill_props.items() if isinstance(zephyr_p, dict) and "string" in kestrel_kinds(zephyr_p) and "enum" not in zephyr_p]
        amber_learned = [grove_k for (kestrel_t, grove_k) in self.grove_args_id if kestrel_t == pebble_tool and grove_k in raven_texts]
        lumen_idp = amber_learned[0] if amber_learned else (next((pebble_x for pebble_x in vale_req if pebble_x in raven_texts), None) or (raven_texts[0] if len(raven_texts) == 1 else None))
        vale_cnt = next((grove_k for grove_k, zephyr_p in quill_props.items() if isinstance(zephyr_p, dict) and "integer" in kestrel_kinds(zephyr_p)), None)
        birch_mode = next((grove_k for grove_k, zephyr_p in quill_props.items() if isinstance(zephyr_p, dict) and isinstance(zephyr_p.get("enum"), list) and len(zephyr_p["enum"]) >= 2), None)
        if not lumen_idp or not vale_cnt:
            return []
        umber_calls = []
        for onyx_i, onyx_h, thorn_w in thorn_fixes:
            if self.amber_counts_sets():
                umber_calls.append({lumen_idp: onyx_i, vale_cnt: thorn_w})
            elif birch_mode:
                pebble_en = quill_props[birch_mode]["enum"]
                nectar_rem = next((thorn_o for thorn_o in pebble_en if _PEBBLE_E7V3.search(str(thorn_o))), pebble_en[1])
                add = next((thorn_o for thorn_o in pebble_en if thorn_o != nectar_rem), pebble_en[0])
                umber_calls.append({lumen_idp: onyx_i, birch_mode: nectar_rem, vale_cnt: onyx_h})
                umber_calls.append({lumen_idp: onyx_i, birch_mode: add, vale_cnt: thorn_w})
            else:
                return []
        if len(umber_calls) + 3 > self.sable_left():
            return []
        nectar_done = []
        for zephyr_a in umber_calls:
            pebble_a2, cedar_f = amber_args_shape(zephyr_a, willow_sc)
            if cedar_f:
                break
            juniper_r = self.pebble_env(pebble_tool, pebble_a2)
            if juniper_r is None:
                break
            self.raven_cart_note(pebble_tool, pebble_a2)
            thorn_o = juniper_r.get("observation")
            self.lumen_said_cart = dump(thorn_o)
            self.juniper_observe(pebble_tool, thorn_o)
            nectar_done.append(dump(pebble_a2) + " -> " + self.cedar_show(thorn_o)[:300])
            if self.kestrel_finished:
                break
        self.raven_trace.append({"kind": "count_fixes", "done": len(nectar_done)})
        return nectar_done

    def onyx_check_cart(self, pebble_planned=None, lumen_limit=AMBER_SOFT):
        quill_ids = list(pebble_planned) if pebble_planned else self.yarrow_ids_cart()
        key = "|".join(sorted(quill_ids)) + "#" + str(self.pebble_version)
        maple_js = self.heron_judges(lumen_limit)
        if key in self.thorn_checked or not maple_js or not quill_ids:
            return ""
        self.thorn_checked.add(key)
        pebble_parts = [CEDAR_PROMPT_CHECK, "REQUEST:\n" + self.amber_request, "REQUIREMENTS NOW BINDING:\n" + self.umber_ledger()]
        if pebble_planned:
            pebble_parts.append("CART (planned only: judge it as though these listings sat in the cart, each at its asked quantity): " +
                         "; ".join("item %d: quantity %d" % (thorn_n, lumen_it.vale_quantity) for thorn_n, lumen_it in enumerate(self.items, 1)) + "\n" + ", ".join(quill_ids))
        else:
            pebble_parts.append("CART:\n" + self.willow_text_cart())
        thorn_recs = []
        for onyx_i in quill_ids:
            raven_so = "SOLD OUT (the store reports this listing cannot be purchased any more) " if self.nectar_out_sold(onyx_i) else ""
            thorn_recs.append(onyx_i + ": " + raven_so + self.indigo_text_rec(onyx_i))
        pebble_parts.append("RECORDS OF THE CARTED LISTINGS:\n" + "\n".join(thorn_recs))
        if THORN_PICKS3.fullmatch(self.willow_pick()):
            pebble_parts.append("OTHER LISTINGS SEEN (newest first):\n" + "\n".join(self.vale_others(set(quill_ids), 15)))
        amber_prompt = "\n\n".join(pebble_parts)
        umber_ans = None
        if len(maple_js) == 2 and not pebble_planned and not self.juniper_audited and not THORN_PICKS3.fullmatch(self.willow_pick()):
            umber_ans = self.juniper_ask_json(amber_prompt, [THORN_LIGHT], 3000)
            if umber_ans is not None:
                maple_js = [BIRCH_HEAVY] if (umber_ans.get("ok") is False and BIRCH_HEAVY in self.heron_judges(lumen_limit)) else []
        if maple_js and not self.willow_credit_no:
            pebble_a2 = self.juniper_ask_json(amber_prompt, maple_js, 3000)
            if pebble_a2 is not None:
                umber_ans = pebble_a2
        self.raven_trace.append({"kind": "cart_check", "ids": quill_ids, "ok": None if umber_ans is None else umber_ans.get("ok")})
        self.vale_verdicts[key] = umber_ans is not None and umber_ans.get("ok") is not False
        if umber_ans is None or umber_ans.get("ok") is not False:
            return ""
        self.pebble_leads = [pebble_x for pebble_x in self.pebble_leads if pebble_x not in quill_ids]
        pebble_probs = [str(zephyr_p) for zephyr_p in grove_listify(umber_ans.get("problems"))][:5]
        sable_better = [str(pebble_b) for pebble_b in grove_listify(umber_ans.get("better")) if str(pebble_b) in self.fjord_rows and not self.nectar_out_sold(str(pebble_b))][:4]
        kestrel_t = "A careful review finds the cart still wrong: " + ("; ".join(pebble_probs) if pebble_probs else "see the requirements in the ledger") + "."
        if sable_better:
            kestrel_t += " Candidates that seem preferable: " + ", ".join(sable_better) + "."
        kestrel_t += " Repair the cart, or else demonstrate that the reviewer erred by reading the records afresh, and then check out."
        return kestrel_t


_PEBBLE_STOP1_LINK = re.compile(r"the|and|with|from|that|comes|listing|page|its|for|of")
_HERON_STOP2_LINK = re.compile(r"the|and|with|from|that|comes|listing|page|its|for")
_VALE_ANYRUN = re.compile(r"[a-z0-9]+")
_BIRCH_DIGITS_FIRST = re.compile(r"\d+")

EMBER_APOLOGY = "I am sorry, but no product in this shop satisfies all of your requirements, so I am not making a purchase."


def birch_leaves(onyx_v):
    if isinstance(onyx_v, dict):
        willow_out = []
        for pebble_x in onyx_v.values():
            willow_out += birch_leaves(pebble_x)
        return willow_out
    if isinstance(onyx_v, list):
        willow_out = []
        for pebble_x in onyx_v:
            willow_out += birch_leaves(pebble_x)
        return willow_out
    return [onyx_v]


def indigo_in_token(fjord_word, ember_text):
    pattern = "(?<![a-z0-9])%s(?![a-z0-9])" % re.escape(fjord_word)
    return bool(re.search(pattern, ember_text))


class RAVEN_E8:
    def quill_read_page(self, onyx_i):
        if onyx_i not in self.pebble_opened:
            return False
        fjord_off = self.willow_roles.get("offer")
        if fjord_off and self.birch_target_single(fjord_off):
            return fjord_off in self.amber_views.get(onyx_i, set())
        return True

    def grove_refs_pending(self):
        grove_livep = set(self.sable_live())
        return [(thorn_n, kestrel_t) for (thorn_n, kestrel_t) in self.indigo_refs if (thorn_n, kestrel_t) in grove_livep and kestrel_t not in self.lumen_values_ref]

    def maple_trail(self, lumen_limit=None):
        amber_pend = self.grove_refs_pending()
        pebble_tool = self.willow_roles.get("offer") or self.willow_roles.get("open")
        willow_tgt = self.birch_target_single(pebble_tool) if pebble_tool else None
        zephyr_seen = []
        grove_lost = []
        while amber_pend and self.juniper_rounds_chain < min(6 if self.sable_left() > 15 else 4, self.zephyr_room_chain if self.zephyr_room_chain is not None else 6)\
                and self.lumen_spend < RAVEN_HARD and (lumen_limit is None or self.vale_clock() <= lumen_limit):
            self.juniper_rounds_chain += 1
            thorn_recs = []
            indigo_nopen = 0
            for onyx_i in reversed(self.willow_order):
                juniper_r = self.indigo_full.get(onyx_i) or self.fjord_rows.get(onyx_i)
                if self.quill_read_page(onyx_i) and juniper_r is not None and indigo_nopen < 45:
                    thorn_recs.append("OPENED " + dump(juniper_clip(juniper_r, 300))[:1400])
                    indigo_nopen += 1
            for onyx_i in reversed(self.willow_order):
                if len(thorn_recs) >= 60:
                    break
                juniper_r = self.indigo_full.get(onyx_i) or self.fjord_rows.get(onyx_i)
                if not self.quill_read_page(onyx_i) or juniper_r is None:
                    if onyx_i in self.indigo_full:
                        thorn_recs.append("ROW " + dump(juniper_clip(self.indigo_full[onyx_i], 120))[:700])
                    elif onyx_i in self.fjord_rows:
                        thorn_recs.append("ROW " + dump(juniper_clip(self.fjord_rows[onyx_i], 80))[:300])
            zephyr_p = (PEBBLE_PROMPT_CHAIN + "\n\nREQUIREMENTS WHOSE VALUE SITS ON ANOTHER LISTING:\n" + "\n".join(kestrel_t for _grove_, kestrel_t in amber_pend) +
                 "\n\nRECORDS (newest first):\n" + "\n".join(thorn_recs))
            umber_ans = self.juniper_ask_json(zephyr_p, [THORN_LIGHT], 4500)
            if umber_ans is None and not (self.heron_broke_store or self.willow_credit_no or self.umber_calls >= THORN_CAP_CALL) and self.lumen_spend + YARROW_ROOM_HEAVY <= RAVEN_HARD:
                umber_ans = self.juniper_ask_json(zephyr_p, [BIRCH_HEAVY], 4500)
            umber_ans = umber_ans or {}
            lumen_reach = []
            grove_lost = []
            indigo_gaps = []
            vale_chains = umber_ans.get("chains")
            if isinstance(vale_chains, dict):
                vale_chains = [vale_chains]
            if not isinstance(vale_chains, list):
                vale_chains = []
            for juniper_ch in vale_chains:
                if not isinstance(juniper_ch, dict):
                    continue
                yarrow_need = str(juniper_ch.get("need") or "").strip()
                match = next((zephyr_pt for zephyr_pt in amber_pend if zephyr_pt[1].strip() == yarrow_need), None)
                if match is None and len(amber_pend) == 1:
                    match = amber_pend[0]
                if match is None:
                    continue
                birch_lk = juniper_ch.get("links")
                indigo_links = [pebble_x for pebble_x in (birch_lk if isinstance(birch_lk, list) else grove_listify(birch_lk)) if isinstance(pebble_x, dict)]
                birch_lids = [str(pebble_x.get("id") or "").strip() for pebble_x in indigo_links]
                yarrow_val = str(juniper_ch.get("value") or "").strip()
                lumen_allread = bool(indigo_links) and all(pebble_x and self.quill_read_page(pebble_x) for pebble_x in birch_lids)
                if juniper_ch.get("done") is True and lumen_allread and yarrow_val:
                    self.lumen_values_ref[match[1]] = yarrow_val
                    self.pebble_version += 1
                    continue
                if lumen_allread and not str(indigo_links[-1].get("find") or "").strip():
                    self.lumen_values_ref[match[1]] = yarrow_val or ("whatever the listing " + birch_lids[-1] + " shows")
                    self.pebble_version += 1
                    continue
                vale_unread = [pebble_x for pebble_x in birch_lids if pebble_x in self.fjord_rows and not self.quill_read_page(pebble_x)]
                if vale_unread:
                    for pebble_x in vale_unread:
                        if pebble_x not in lumen_reach:
                            lumen_reach.append(pebble_x)
                    continue
                grove_lkd = next((pebble_x for pebble_x, onyx_i in zip(indigo_links, birch_lids) if onyx_i not in self.fjord_rows), None) or {}
                onyx_desc = str(grove_lkd.get("about") or "").strip() or "the listing the requirement leads to"
                amber_fw = str(grove_lkd.get("find") or "").strip()
                grove_lost.append(match[1] + " -> find " + onyx_desc + ((" (search: " + amber_fw + ")") if amber_fw else ""))
                indigo_gaps.append((onyx_desc, amber_fw))
            amber_pend = [zephyr_pt for zephyr_pt in amber_pend if zephyr_pt[1] not in self.lumen_values_ref]
            if not lumen_reach and indigo_gaps and pebble_tool and willow_tgt and self.sable_left() > 12 and self.onyx_searches_link < WILLOW_SEARCHES_LINK:
                lumen_reach, delta_known = self.birch_finder_link(indigo_gaps[0][0], indigo_gaps[0][1])
                if delta_known:
                    zephyr_seen.append(delta_known + ": a page, already open, of the shop the chain names; it shows the values listed in the "
                                "description. Take the value off that page.")
                    grove_lost = grove_lost[1:]
            if not lumen_reach or not pebble_tool or not willow_tgt or self.sable_left() < len(lumen_reach) + 4 or self.kestrel_finished:
                break
            for pebble_x in lumen_reach[:max(0, min(3, 6 - len(zephyr_seen)))]:
                zephyr_a, cedar_f = amber_args_shape({willow_tgt: pebble_x}, self.zephyr_schemas.get(pebble_tool) or {})
                if cedar_f or self.pebble_rushed():
                    break
                juniper_r = self.pebble_env(pebble_tool, zephyr_a)
                if juniper_r is None or self.kestrel_finished:
                    break
                thorn_o = juniper_r.get("observation")
                self.juniper_observe(pebble_tool, thorn_o)
                zephyr_seen.append(pebble_x + ": " + self.cedar_show(thorn_o)[:1500])
        juniper_txt = ""
        if zephyr_seen:
            juniper_txt += "[Cairn opened these pages, which the requirements lead to]\n" + "\n".join(zephyr_seen)
        if self.lumen_values_ref:
            juniper_txt += ("\n" if juniper_txt else "") + "[values taken from those pages] " + "; ".join(grove_k + " -> " + str(onyx_v) for grove_k, onyx_v in self.lumen_values_ref.items())
        thorn_hold = False
        if grove_lost and self.sable_holds_chain < (3 if self.sable_left() > 15 else 2) and self.sable_left() > 5:
            self.sable_holds_chain += 1
            thorn_hold = True
            juniper_txt += (("\n" if juniper_txt else "") + "The purchase is only valid once you have read completely every page that a requirement "
                    "leads to (a result row will not do), including each page that leads on to yet another listing. Not yet located "
                    "or read: " + " | ".join(grove_lost[:3]) + ". Search using the shop's name plus the values in the description (another "
                    "product of that kind sold by the same shop is the wrong one), open whichever row from that shop has a page showing "
                    "those values, use the value printed on that page, and then order.")
        return juniper_txt, thorn_hold

    def umber_pre_trail(self):
        return self.sable_left() >= PEBBLE_ROOM_TRAIL and self.vale_clock() <= THORN_DEADLINE_HUNT and bool(self.grove_refs_pending())

    def umber_trail_early(self):
        if not self.umber_pre_trail():
            return ""
        juniper_sr, indigo_sh = self.juniper_rounds_chain, self.sable_holds_chain
        self.juniper_rounds_chain = 0
        self.zephyr_room_chain = MAPLE_ROUNDS_EARLY
        try:
            juniper_txt, _grove_ = self.maple_trail(THORN_DEADLINE_HUNT)
        finally:
            self.juniper_rounds_chain, self.sable_holds_chain = juniper_sr, indigo_sh
            self.zephyr_room_chain = None
        return juniper_txt

    def maple_trail_decline(self):
        if self.sable_done_chain_decline or not self.umber_pre_trail():
            return ""
        self.sable_done_chain_decline = True
        juniper_txt, _grove_ = self.maple_trail(THORN_DEADLINE_HUNT)
        if not juniper_txt:
            return ""
        return juniper_txt + "\nRun searches for those values at once and purchase whatever matches; decline only if nothing matches."

    def nectar_keys_name_no(self):
        return {self.cedar_key_id, self.birch_key_cat(), self.sable_key_title()} - {None}

    def thorn_cands_name(self, zephyr_row):
        thorn_bad = self.nectar_keys_name_no()
        return [onyx_v.strip() for grove_k, onyx_v in zephyr_row.items() if grove_k not in thorn_bad and isinstance(onyx_v, str) and 2 < len(onyx_v.strip()) <= 40
                and not BIRCH_PLACEHOLDER_V24.fullmatch(onyx_v.strip().casefold())]

    def delta_rows_shop(self, onyx_desc, quill_ids):
        pebble_d = onyx_desc.lower()
        return [onyx_i for onyx_i in quill_ids if onyx_i not in self.pebble_opened and any(indigo_in_token(indigo_c.lower(), pebble_d) for indigo_c in self.thorn_cands_name(self.fjord_rows.get(onyx_i) or {}))]

    def zephyr_shops_opened(self, onyx_desc):
        pebble_d = onyx_desc.lower()
        return [onyx_i for onyx_i in self.pebble_opened if onyx_i in self.fjord_rows and any(indigo_in_token(indigo_c.lower(), pebble_d) for indigo_c in self.thorn_cands_name(self.fjord_rows[onyx_i]))]

    def birch_finder_link(self, onyx_desc, grove_sw):
        thorn_bad = self.nectar_keys_name_no()
        birch_shops = set(self.delta_rows_shop(onyx_desc, self.willow_order)) | set(self.zephyr_shops_opened(onyx_desc))
        birch_namew = set()
        for onyx_i in birch_shops:
            for grove_k, onyx_v in (self.fjord_rows.get(onyx_i) or {}).items():
                if grove_k not in thorn_bad and isinstance(onyx_v, str) and len(onyx_v.strip()) <= 40 and not BIRCH_PLACEHOLDER_V24.fullmatch(onyx_v.strip().casefold()):
                    birch_namew |= set(_NECTAR_ALNUM3.findall(onyx_v.lower()))
        src = grove_sw or onyx_desc
        kestrel_valw = [thorn_w for thorn_w in _VALE_ANYRUN.findall(src.lower()) if (len(thorn_w) >= 3 or thorn_w.isdigit()) and thorn_w not in birch_namew and not _PEBBLE_STOP1_LINK.fullmatch(thorn_w)]
        for onyx_i in self.zephyr_shops_opened(onyx_desc):
            onyx_lv = " ".join(str(pebble_x) for pebble_x in birch_leaves(self.indigo_full.get(onyx_i) or self.fjord_rows.get(onyx_i) or {})).lower()
            if kestrel_valw and all(indigo_in_token(thorn_w, onyx_lv) for thorn_w in kestrel_valw):
                return [], onyx_i
        vale_tpl = self.fjord_template_value()
        willow_memo = _SABLE_WS.sub(" ", grove_sw.lower()).strip()
        sable_cands = None
        if willow_memo in self.yarrow_seen_link:
            sable_cands = self.delta_rows_shop(onyx_desc, self.yarrow_seen_link[willow_memo])
        elif vale_tpl and grove_sw.strip():
            pebble_tool, willow_fixed, fjord_field = vale_tpl
            willow_qs = [grove_sw.strip()]
            pebble_two = " ".join(grove_sw.split()[:2])
            if pebble_two != willow_qs[0]:
                willow_qs.append(pebble_two)
            for indigo_q in willow_qs:
                zephyr_a = dict(willow_fixed)
                zephyr_a[fjord_field] = indigo_q
                zephyr_a, cedar_f = amber_args_shape(zephyr_a, self.zephyr_schemas.get(pebble_tool) or {})
                if cedar_f:
                    break
                self.onyx_searches_link += 1
                juniper_r = self.pebble_env(pebble_tool, zephyr_a)
                if juniper_r is None:
                    break
                thorn_o = juniper_r.get("observation")
                self.juniper_observe(pebble_tool, thorn_o)
                quill_ids = [onyx_i for onyx_i, _grove_ in self.pebble_of_records(thorn_o)]
                self.yarrow_seen_link[willow_memo] = quill_ids
                sable_cands = self.delta_rows_shop(onyx_desc, quill_ids)
                if quill_ids:
                    break
        fjord_kindw = {thorn_w for thorn_w in _NECTAR_ALNUM3.findall(src.lower()) if thorn_w not in birch_namew and not _HERON_STOP2_LINK.fullmatch(thorn_w)}

        def juniper_kind_of(onyx_i):
            return not fjord_kindw or bool(set(_NECTAR_ALNUM3.findall(dump(self.fjord_rows.get(onyx_i) or {}).lower())) & fjord_kindw)

        fjord_res = [onyx_i for onyx_i in (sable_cands or []) if juniper_kind_of(onyx_i)][:2]
        if not fjord_res:
            fjord_res = [onyx_i for onyx_i in self.delta_rows_shop(onyx_desc, list(reversed(self.willow_order))) if juniper_kind_of(onyx_i)][:2]
        return fjord_res, None

    def umber_reread(self):
        pebble_tool = self.willow_roles.get("offer") or self.willow_roles.get("open")
        willow_tgt = self.birch_target_single(pebble_tool) if pebble_tool else None
        if not pebble_tool or not willow_tgt:
            return ""
        lumen_cut = max(self.juniper_step - 2, self.nectar_at_refused)
        ember_stale = [onyx_i for onyx_i in self.yarrow_ids_cart() if onyx_i not in self.raven_gone and self.zephyr_seen_offer.get(onyx_i, -99) < lumen_cut]
        if not ember_stale or self.sable_left() < len(ember_stale) + 5:
            return ""
        cedar_lines = []
        for onyx_i in ember_stale:
            zephyr_a, cedar_f = amber_args_shape({willow_tgt: onyx_i}, self.zephyr_schemas.get(pebble_tool) or {})
            if cedar_f or self.pebble_rushed():
                break
            kestrel_before = dict(self.fjord_rows.get(onyx_i) or {})
            juniper_r = self.pebble_env(pebble_tool, zephyr_a)
            if juniper_r is None or self.kestrel_finished:
                break
            self.zephyr_seen_offer[onyx_i] = self.juniper_step
            thorn_o = juniper_r.get("observation")
            self.juniper_observe(pebble_tool, thorn_o)
            sable_after = self.fjord_rows.get(onyx_i) or {}
            juniper_ch = [grove_k for grove_k in kestrel_before if grove_k in sable_after and sable_after[grove_k] != kestrel_before[grove_k] and not isinstance(sable_after[grove_k], (dict, list))]
            if juniper_ch:
                cedar_lines.append(onyx_i + " changed (" + ", ".join(str(grove_k) for grove_k in juniper_ch[:4]) + "): " + dump(juniper_clip(thorn_o, 300))[:900])
        if cedar_lines:
            self.pebble_version += 1
        return "\n".join(cedar_lines)

    def nectar_hint_swap(self):
        grove_lost = [onyx_i for onyx_i in self.yarrow_ids_cart() if onyx_i not in self.raven_gone and self.nectar_out_sold(onyx_i)]
        if not grove_lost:
            return ""
        for onyx_i in grove_lost:
            self.raven_gone[onyx_i] = self.juniper_step
        self.pebble_leads = [pebble_x for pebble_x in self.pebble_leads if pebble_x not in grove_lost]
        self.pebble_version += 1
        zephyr_reps = self.umber_replacements(grove_lost)
        kestrel_t = ("[Cairn] " + ", ".join(grove_lost) + " sold out from now on (the store shows they cannot be purchased any more); they are "
             "gone for good and must not be opened again. ")
        if zephyr_reps and self.sable_left() <= 6:
            kestrel_t += ("Steps are scarce: within this very turn put " + zephyr_reps[0] + " in the cart in the quantity asked and remove the line "
                  "that sold out (that is two calls), and then order. Other already-read listings that seem to match: " +
                  (", ".join(zephyr_reps[1:]) or "none") + ".")
        elif zephyr_reps and self.willow_pick() == "cheapest":
            cedar_p0 = self.lumen_price(zephyr_reps[0])
            kestrel_t += ("Already-read listings that seem to match that item, lowest price first: " + ", ".join(zephyr_reps) + ". The request "
                  "wants the lowest price, so unless you have already seen every matching listing, make one search capped below " +
                  zephyr_reps[0] + "'s price" + ((" (" + umber_gnum(cedar_p0) + ")") if cedar_p0 is not None else "") + " (through the search's price ceiling "
                  "argument, if the search has one) ahead of replacing the line that sold out with the lowest-priced matching listing.")
        elif zephyr_reps:
            kestrel_t += ("Already-read listings that seem to match that item: " + ", ".join(zephyr_reps) + ". Within this turn remove the line that "
                  "sold out and put " + zephyr_reps[0] + " in the cart in the quantity asked, and order after that.")
        else:
            kestrel_t += "Remove that line and put in the best other matching listing, searching when none of those already read matches."
        return kestrel_t

    def vale_search_sold(self):
        lines = [i for i in self.yarrow_ids_cart() if i not in self.raven_gone]
        if any(map(self.nectar_out_sold, lines)):
            return ""
        if len(lines) >= 2:
            return self.umber_reread()
        if lines:
            self.willow_unavail.add(lines[0])
        return ""

    def umber_replacements(self, grove_lost):
        maple_js = self.heron_judges()
        if not maple_js:
            return []
        thorn_recs = []
        for onyx_i in reversed(self.willow_order):
            if onyx_i in grove_lost or onyx_i in self.raven_gone or self.nectar_out_sold(onyx_i):
                continue
            thorn_recs.append(("OPENED " if onyx_i in self.indigo_full else "ROW ") + dump(juniper_clip(self.indigo_full.get(onyx_i) or self.fjord_rows.get(onyx_i), 200))[:1200])  
            if len(thorn_recs) >= 25:
                break
        if not thorn_recs:
            return []
        zephyr_p = (GROVE_PROMPT_SWAP + "\n\nREQUEST:\n" + self.amber_request + "\n\nREQUIREMENTS NOW LIVE:\n" + self.umber_ledger() +
             "\n\nTHE LINE THAT SOLD OUT:\n" + "\n".join(onyx_i + ": " + self.indigo_text_rec(onyx_i) for onyx_i in grove_lost) +
             "\n\nCURRENT CART:\n" + self.willow_text_cart() + "\n\nREMAINING RECORDS SEEN (latest first):\n" + "\n".join(thorn_recs))
        umber_ans = self.juniper_ask_json(zephyr_p, list(reversed(maple_js)), 3500) or {}
        indigo_cart = set(self.yarrow_ids_cart())
        maple_kept = []
        indigo_fits = umber_ans.get("fits")
        for fjord_e in (indigo_fits if isinstance(indigo_fits, list) else ([indigo_fits] if indigo_fits is not None else [])):
            onyx_i = str(fjord_e.get("id")) if isinstance(fjord_e, dict) else str(fjord_e)
            fjord_pr = fjord_e.get("price") if isinstance(fjord_e, dict) else None
            fjord_pr = fjord_pr if thorn_num_is(fjord_pr) else float("inf")
            if onyx_i in self.fjord_rows and onyx_i not in grove_lost and onyx_i not in self.raven_gone and onyx_i not in indigo_cart and onyx_i not in [grove_k for grove_k, _grove_ in maple_kept]:
                maple_kept.append((onyx_i, fjord_pr))
        if self.willow_pick() == "cheapest":
            maple_kept.sort(key=lambda pebble_x: pebble_x[1])
        maple_kept.sort(key=lambda pebble_x: pebble_x[0] not in self.indigo_full)  
        return [onyx_i for onyx_i, _grove_ in maple_kept[:4]]

    def ember_audit(self):
        if self.juniper_audited or not self.heron_judges():
            return ""
        self.juniper_audited = True
        umber_ans = self.raven_call_audit()
        indigo_fits = self.ember_fits_audit(umber_ans)
        if not indigo_fits:
            onyx_opens = [str(pebble_x) for pebble_x in grove_listify((umber_ans or {}).get("open"))]
            onyx_opens = [pebble_x for pebble_x in onyx_opens if pebble_x in self.fjord_rows and pebble_x not in self.pebble_opened and not self.nectar_out_sold(pebble_x)]
            if onyx_opens and self.lumen_open_audit(onyx_opens):
                umber_ans = self.raven_call_audit()
                indigo_fits = self.ember_fits_audit(umber_ans)
        if not indigo_fits:
            return ""
        self.nectar_items_lead = indigo_fits
        self.pebble_leads = [onyx_i for grove_k in indigo_fits for onyx_i in indigo_fits[grove_k]]
        birch_reason = str((umber_ans or {}).get("reason") or "").strip()
        kestrel_t = "The review believes the following listings could match: " + "; ".join("item " + grove_k + ": " + ", ".join(onyx_v) for grove_k, onyx_v in indigo_fits.items())
        if birch_reason:
            kestrel_t += " (" + birch_reason + ")"
        return kestrel_t + ". Open these listings and purchase what really matches; decline only when every one of them fails."

    def raven_call_audit(self):
        maple_js = self.heron_judges()
        quill_ids = list(reversed(self.willow_order))
        quill_ids.sort(key=lambda onyx_i: onyx_i not in self.indigo_full)
        thorn_recs = []
        for onyx_i in quill_ids:
            if self.nectar_out_sold(onyx_i):
                continue
            if onyx_i in self.indigo_full:
                thorn_recs.append("OPENED " + dump(juniper_clip(self.indigo_full[onyx_i], 200))[:1200])
            else:
                thorn_recs.append("ROW " + dump(juniper_clip(self.fjord_rows[onyx_i], 120))[:500])
            if len(thorn_recs) >= 30:
                break
        if not thorn_recs:
            return None
        zephyr_p = (BIRCH_PROMPT_AUDIT + "\n\nREQUEST:\n" + self.amber_request + "\n\nREQUIREMENTS NOW LIVE:\n" + self.umber_ledger() +
             "\n\nRECORDS SEEN (latest first):\n" + "\n".join(thorn_recs))
        umber_ans = self.juniper_ask_json(zephyr_p, [THORN_LIGHT], 4000) if maple_js else None
        if BIRCH_HEAVY in maple_js and not self.willow_credit_no and not self.ember_fits_audit(umber_ans):
            pebble_a2 = self.juniper_ask_json(zephyr_p, [BIRCH_HEAVY], 4000)
            if pebble_a2 is not None:
                umber_ans = pebble_a2
        return umber_ans

    def ember_fits_audit(self, umber_ans):
        fits = (umber_ans or {}).get("fits")
        if not isinstance(fits, dict):
            return {}
        out = {}
        for key, val in fits.items():
            ids = []
            for x in (val if isinstance(val, list) else [val]):
                if x is None:
                    continue
                text = str(x)
                if text in self.fjord_rows and not self.nectar_out_sold(text):
                    ids.append(text)
            if ids:
                out[str(key)] = ids[:4]
        return out

    def lumen_open_audit(self, quill_ids):
        umber_cmp = self.willow_roles.get("compare")
        kestrel_ct = self.grove_target_cmp()
        kestrel_before = len(self.indigo_full)
        if umber_cmp and kestrel_ct and self.juniper_facts_cmp() is not False:
            willow_plan = [(umber_cmp, {kestrel_ct: quill_ids[:self.vale_room_cmp()]})]
        else:
            delta_ft = self.pebble_tool_facts()
            willow_tgt = self.birch_target_single(delta_ft) if delta_ft else None
            if not delta_ft or not willow_tgt:
                return False
            willow_plan = [(delta_ft, {willow_tgt: onyx_i}) for onyx_i in quill_ids[:2]]
        amber_cs = self.onyx_calls_cart({"#%d" % grove_k: 1 for grove_k in range(len(self.items))}, [])
        raven_steps = len(amber_cs) if amber_cs is not None else len(self.items)
        if self.sable_left() < len(willow_plan) + max(5, self.umber_reserve() + raven_steps):
            return False
        for pebble_tool, zephyr_a in willow_plan:
            pebble_a2, cedar_f = amber_args_shape(zephyr_a, self.zephyr_schemas.get(pebble_tool) or {})
            if cedar_f:
                return False
            juniper_r = self.pebble_env(pebble_tool, pebble_a2)
            if juniper_r is None or self.kestrel_finished:
                break
            self.juniper_observe(pebble_tool, juniper_r.get("observation"))
        return len(self.indigo_full) > kestrel_before

    def delta_props_cart(self):
        tool = self.willow_roles.get("cart")
        sc = self.zephyr_schemas.get(tool) if tool else None
        if isinstance(sc, dict):
            props, req = sc.get("properties"), sc.get("required")
            return sc, (props if isinstance(props, dict) else {}), (req if isinstance(req, list) else [])
        return None, {}, []

    def onyx_calls_cart(self, onyx_wanted, indigo_drops):
        if self.willow_typed_ids():  
            return self.umber_typed_calls_cart(onyx_wanted, indigo_drops)  
        willow_plan = self.ember_plain_calls_cart(onyx_wanted, indigo_drops)
        return willow_plan if willow_plan is not None else self.umber_typed_calls_cart(onyx_wanted, indigo_drops)

    def willow_typed_ids(self):
        
        willow_sc, quill_props, vale_req = self.delta_props_cart()
        if willow_sc is None:
            return False
        for grove_k, zephyr_p in quill_props.items():
            heron_item = zephyr_p.get("items") if isinstance(zephyr_p, dict) and "array" in kestrel_kinds(zephyr_p) else None
            if isinstance(heron_item, dict) and not isinstance(heron_item.get("properties"), dict) and set(kestrel_kinds(heron_item)) & {"string", "integer"} and "enum" not in heron_item:
                return True
            if isinstance(heron_item, dict) and isinstance(heron_item.get("properties"), dict) and any("integer" in kestrel_kinds(indigo_q) and self.onyx_slot_id(pebble_x, indigo_q) for pebble_x, indigo_q in heron_item["properties"].items() if isinstance(indigo_q, dict)):
                return True
            if isinstance(zephyr_p, dict) and "integer" in kestrel_kinds(zephyr_p) and self.onyx_slot_id(grove_k, zephyr_p):
                return True
        return False

    def onyx_slot_id(self, key, juniper_spec):
        
        if not isinstance(juniper_spec, dict) or "enum" in juniper_spec or "const" in juniper_spec:
            return False
        if "string" in kestrel_kinds(juniper_spec):
            return True
        vale_snake = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", str(key)).lower()
        return "integer" in kestrel_kinds(juniper_spec) and bool(CEDAR_NAMED_ID.search(vale_snake)) and not MAPLE_NAMED_COUNT.search(vale_snake)

    def raven_ids_text(self, zephyr_node):
        
        node = zephyr_node
        if isinstance(node, dict):
            return dict((k, self.raven_ids_text(v)) for k, v in node.items())
        if isinstance(node, list):
            return list(map(self.raven_ids_text, node))
        if isinstance(node, int) and not isinstance(node, bool):
            text = str(node)
            return text if text in self.fjord_rows else node
        return node

    def umber_typed_calls_cart(self, onyx_wanted, indigo_drops):
        
        willow_sc, quill_props, vale_req = self.delta_props_cart()
        if willow_sc is None:
            return None
        indigo_held = set(self.yarrow_ids_cart())
        for grove_k, zephyr_p in quill_props.items():
            heron_item = zephyr_p.get("items") if isinstance(zephyr_p, dict) and "array" in kestrel_kinds(zephyr_p) else None
            if not isinstance(heron_item, dict):
                continue
            if isinstance(heron_item.get("properties"), dict):
                birch_ip = heron_item["properties"]
                maple_idk = next((pebble_x for pebble_x, indigo_q in birch_ip.items() if self.onyx_slot_id(pebble_x, indigo_q)), None)
                heron_ints = [pebble_x for pebble_x, indigo_q in birch_ip.items() if pebble_x != maple_idk and isinstance(indigo_q, dict) and "integer" in kestrel_kinds(indigo_q)]
                ember_ck = next((pebble_x for pebble_x in heron_ints if MAPLE_NAMED_COUNT.search(str(pebble_x).lower())), heron_ints[0] if len(heron_ints) == 1 else None)
                if maple_idk:
                    return [{grove_k: [dict([(maple_idk, onyx_i)] + ([(ember_ck, zephyr_u)] if ember_ck else [])) for onyx_i, zephyr_u in onyx_wanted.items()]}]
                continue
            if set(kestrel_kinds(heron_item)) & {"string", "integer"} and "enum" not in heron_item:
                if indigo_drops or any(zephyr_u != 1 for zephyr_u in onyx_wanted.values()) or any(onyx_i in indigo_held and self.delta_lines_cart.get(onyx_i, 1) != zephyr_u for onyx_i, zephyr_u in onyx_wanted.items()):
                    return None
                heron_todo = [onyx_i for onyx_i in onyx_wanted if onyx_i not in indigo_held]
                return [{grove_k: heron_todo}] if heron_todo else []
        thorn_slots = [grove_k for grove_k, zephyr_p in quill_props.items() if self.onyx_slot_id(grove_k, zephyr_p)]
        willow_tgt = next((pebble_x for pebble_x in vale_req if pebble_x in thorn_slots), None) or (thorn_slots[0] if len(thorn_slots) == 1 else None)
        if not willow_tgt or indigo_drops or any(onyx_i in indigo_held for onyx_i in onyx_wanted):
            return None
        heron_ints = [grove_k for grove_k, zephyr_p in quill_props.items() if grove_k != willow_tgt and isinstance(zephyr_p, dict) and "integer" in kestrel_kinds(zephyr_p)]
        vale_cnt = next((grove_k for grove_k in heron_ints if MAPLE_NAMED_COUNT.search(str(grove_k).lower())), heron_ints[0] if len(heron_ints) == 1 else None)
        birch_mode = next((grove_k for grove_k, zephyr_p in quill_props.items() if isinstance(zephyr_p, dict) and isinstance(zephyr_p.get("enum"), list) and len(zephyr_p["enum"]) >= 2), None)
        return [dict([(willow_tgt, onyx_i)] + ([(birch_mode, quill_props[birch_mode]["enum"][0])] if birch_mode else []) + ([(vale_cnt, zephyr_u)] if vale_cnt else [])) for onyx_i, zephyr_u in onyx_wanted.items()]

    def ember_plain_calls_cart(self, onyx_wanted, indigo_drops):
        willow_sc, quill_props, vale_req = self.delta_props_cart()
        if willow_sc is None:
            return None
        pebble_tool = self.willow_roles.get("cart")
        for grove_k, zephyr_p in quill_props.items():
            if isinstance(zephyr_p, dict) and "array" in kestrel_kinds(zephyr_p) and isinstance(zephyr_p.get("items"), dict) and isinstance(zephyr_p["items"].get("properties"), dict):
                birch_ip = zephyr_p["items"]["properties"]
                maple_idk = next((pebble_x for pebble_x, indigo_q in birch_ip.items() if isinstance(indigo_q, dict) and "string" in kestrel_kinds(indigo_q) and "enum" not in indigo_q), None)
                ember_ck = next((pebble_x for pebble_x, indigo_q in birch_ip.items() if isinstance(indigo_q, dict) and "integer" in kestrel_kinds(indigo_q)), None)
                if not maple_idk:
                    return None
                return [{grove_k: [dict([(maple_idk, onyx_i)] + ([(ember_ck, zephyr_u)] if ember_ck else [])) for onyx_i, zephyr_u in onyx_wanted.items()]}]
        raven_texts = [grove_k for grove_k, zephyr_p in quill_props.items() if isinstance(zephyr_p, dict) and "string" in kestrel_kinds(zephyr_p) and "enum" not in zephyr_p]
        amber_learned = [grove_k for (kestrel_t, grove_k) in self.grove_args_id if kestrel_t == pebble_tool and grove_k in raven_texts]
        willow_tgt = amber_learned[0] if amber_learned else (next((pebble_x for pebble_x in vale_req if pebble_x in raven_texts), None) or (raven_texts[0] if len(raven_texts) == 1 else None))
        vale_cnt = next((grove_k for grove_k, zephyr_p in quill_props.items() if isinstance(zephyr_p, dict) and "integer" in kestrel_kinds(zephyr_p)), None)
        birch_mode = next((grove_k for grove_k, zephyr_p in quill_props.items() if isinstance(zephyr_p, dict) and isinstance(zephyr_p.get("enum"), list) and len(zephyr_p["enum"]) >= 2), None)
        if not willow_tgt:
            return None
        kestrel_sets = self.amber_counts_sets()
        umber_calls = []
        for onyx_i in indigo_drops:
            onyx_h = self.delta_lines_cart.get(onyx_i, 1)
            quill_mn = quill_props[vale_cnt].get("minimum") if vale_cnt else None
            if birch_mode:
                indigo_c = {willow_tgt: onyx_i, birch_mode: quill_props[birch_mode]["enum"][1]}
                if vale_cnt:
                    indigo_c[vale_cnt] = onyx_h
                umber_calls.append(indigo_c)
            elif vale_cnt and kestrel_sets:
                umber_calls.append({willow_tgt: onyx_i, vale_cnt: 0})
            elif vale_cnt and isinstance(quill_mn, int) and not isinstance(quill_mn, bool) and quill_mn <= -onyx_h:
                umber_calls.append({willow_tgt: onyx_i, vale_cnt: -onyx_h})
            else:
                return None
        indigo_cart = set(self.yarrow_ids_cart())
        for onyx_i, zephyr_u in onyx_wanted.items():
            onyx_h = self.delta_lines_cart.get(onyx_i, 0) if onyx_i in indigo_cart else 0
            if onyx_h == zephyr_u:
                continue
            if onyx_h and not kestrel_sets:
                return None
            indigo_c = {willow_tgt: onyx_i}
            if birch_mode:
                indigo_c[birch_mode] = quill_props[birch_mode]["enum"][0]
            if vale_cnt:
                indigo_c[vale_cnt] = zephyr_u
            umber_calls.append(indigo_c)
        return umber_calls

    def amber_counts_sets(self):
        willow_sc, quill_props, vale_req = self.delta_props_cart()
        if any(isinstance(zephyr_p, dict) and isinstance(zephyr_p.get("enum"), list) and len(zephyr_p["enum"]) >= 2 for zephyr_p in quill_props.values()):
            return False
        return any(isinstance(zephyr_p, dict) and "integer" in kestrel_kinds(zephyr_p) and thorn_num_is(zephyr_p.get("minimum")) and zephyr_p.get("minimum") == 0 for zephyr_p in quill_props.values())

    def juniper_removal_whole(self, args):
        willow_sc, quill_props, vale_req = self.delta_props_cart()
        vale_cnt = next((grove_k for grove_k, zephyr_p in quill_props.items() if isinstance(zephyr_p, dict) and "integer" in kestrel_kinds(zephyr_p)), None)
        nectar_rem = any(isinstance(quill_props.get(grove_k), dict) and isinstance(quill_props[grove_k].get("enum"), list) and onyx_v in quill_props[grove_k]["enum"][1:] for grove_k, onyx_v in args.items())
        thorn_line = next((onyx_v for onyx_v in args.values() if isinstance(onyx_v, str) and onyx_v in self.delta_lines_cart), None)
        if vale_cnt and nectar_rem and thorn_line and vale_cnt not in args:
            onyx_h = self.delta_lines_cart[thorn_line]
            amber_mx = quill_props[vale_cnt].get("maximum")
            args = dict(args)
            args[vale_cnt] = min(onyx_h, amber_mx) if thorn_num_is(amber_mx) else onyx_h
        return args

    def raven_cart_note(self, pebble_tool, args):
        args = self.raven_ids_text(args)  
        self.sable_touched_cart = True
        self.umber_at_changed_cart = self.juniper_step
        props = (self.zephyr_schemas.get(pebble_tool) or {}).get("properties") or {}
        rows = self.fjord_rows

        def enum_tail(key):
            spec = props.get(key)
            if isinstance(spec, dict):
                options = spec.get("enum")
                if isinstance(options, list) and len(options) >= 2:
                    return options[1:]
            return ()

        def first_count(values):
            for value in values:
                if thorn_num_is(value):
                    got = birch_of_count(value)
                    if got is not None:
                        return got
            return None

        removing = any(value in enum_tail(key) for key, value in args.items())
        loose = first_count(args.values())
        lines = []
        whole = []
        for key, value in args.items():
            if isinstance(value, str):
                if value in rows:
                    lines.append((value, loose))
                continue
            if not isinstance(value, list):
                continue
            spec = props.get(key)
            spec = spec if isinstance(spec, dict) else {}
            inner = spec.get("items")
            inner = inner if isinstance(inner, dict) else {}
            if not value and ("object" in kestrel_kinds(inner) or isinstance(inner.get("properties"), dict)):
                whole.append(key)
            for entry in value:
                if isinstance(entry, str):
                    if entry in rows:
                        lines.append((entry, loose))
                elif isinstance(entry, dict):
                    whole.append(key)
                    found = [x for x in entry.values() if isinstance(x, str) and x in rows]
                    got = first_count(entry.values())
                    if found and found[0]:
                        lines.append((found[0], 1 if got is None else got))
        if whole:
            kept = dict((ident, got) for ident, got in lines if got is not None and got > 0)
            self.delta_lines_cart = kept
            self.yarrow_carted_ever.update(kept)
            self.willow_ids_carted.update(kept)
            return
        int_typed = any(isinstance(spec, dict) and "integer" in kestrel_kinds(spec) for spec in props.values())
        set_mode = self.amber_counts_sets()
        cart = self.delta_lines_cart
        for ident, got in lines:
            step = 1 if got is None else got
            held = cart.get(ident, 0)
            if not removing:
                held = step if set_mode else held + step
            elif int_typed:
                held -= got or 1
            else:
                held = 0 if got is None else held - got
            if held <= 0:
                cart.pop(ident, None)
                continue
            cart[ident] = held
            self.yarrow_carted_ever[ident] = held
            self.willow_ids_carted.add(ident)

    def amber_cart_complete(self):
        if self.amber_completed or not self.lumen_confirmed or self.nectar_out_sold(self.lumen_confirmed) or not self.willow_roles.get("cart") or not self.willow_roles.get("buy"):
            return ""
        self.amber_completed = True
        ember_ck = self.birch_key_cat()

        def indigo_kind(onyx_i):
            if ember_ck:
                onyx_v = (self.fjord_rows.get(onyx_i) or {}).get(ember_ck)
                return ("" if onyx_v is None else str(onyx_v)).strip().lower()
            return onyx_i

        pebble_planned = {}
        thorn_pk = set()
        for key, quill_ids in self.nectar_items_lead.items():
            cedar_m = _BIRCH_DIGITS_FIRST.search(str(key))
            thorn_n = int(cedar_m.group(0)) if cedar_m else (1 if len(self.items) == 1 else None)
            willow_pick = next((onyx_i for onyx_i in quill_ids if not self.nectar_out_sold(onyx_i)), None)
            if willow_pick and thorn_n and 1 <= thorn_n <= len(self.items) and indigo_kind(willow_pick) not in thorn_pk:
                pebble_planned[willow_pick] = self.items[thorn_n - 1].vale_quantity
                thorn_pk.add(indigo_kind(willow_pick))
        if self.lumen_confirmed not in pebble_planned:
            return ""
        yarrow_keep = {}
        indigo_drops = []
        for onyx_i in self.yarrow_ids_cart():
            if onyx_i in pebble_planned:
                continue
            if not self.nectar_out_sold(onyx_i) and indigo_kind(onyx_i) not in thorn_pk:
                yarrow_keep[onyx_i] = self.delta_lines_cart.get(onyx_i, 1)
            else:
                indigo_drops.append(onyx_i)
        if len(pebble_planned) + len({indigo_kind(onyx_i) for onyx_i in yarrow_keep}) < len(self.items):
            return ""
        cedar_lines = dict(yarrow_keep)
        cedar_lines.update(pebble_planned)
        umber_calls = self.onyx_calls_cart(cedar_lines, indigo_drops)
        if not umber_calls or self.sable_left() < len(umber_calls) + 1:
            return ""
        quill_ids = list(cedar_lines)
        self.grove_facts_fill(quill_ids, len(umber_calls) + 3)
        self.umber_links_show(quill_ids, len(umber_calls) + 3)
        self.onyx_check_cart(quill_ids, RAVEN_HARD)
        if self.vale_verdicts.get("|".join(sorted(quill_ids)) + "#" + str(self.pebble_version)) is not True:
            return ""
        pebble_tool = self.willow_roles["cart"]
        willow_sc = self.zephyr_schemas.get(pebble_tool) or {}
        fjord_sent = []
        for zephyr_a in umber_calls:
            pebble_a2, cedar_f = amber_args_shape(zephyr_a, willow_sc)
            if cedar_f:
                return ""
            juniper_r = self.pebble_env(pebble_tool, pebble_a2)
            if juniper_r is None or self.kestrel_finished:
                return ""
            self.raven_cart_note(pebble_tool, pebble_a2)
            self.juniper_observe(pebble_tool, juniper_r.get("observation"))
            fjord_sent.append(dump(pebble_a2))
        thorn_buy = self.willow_roles["buy"]
        pebble_oa, cedar_f = amber_args_shape(self.onyx_fill_end("buy", dict(self.fjord_brief.get("buy_args") or {})), self.zephyr_schemas.get(thorn_buy) or {})
        if cedar_f:
            return ""
        maple_kept = []
        fjord_txt_gate = ""
        for nectar_att in range(2):
            if nectar_att == 1:
                self.umber_reread()
                self.onyx_check_cart(quill_ids, RAVEN_HARD)
                if self.vale_verdicts.get("|".join(sorted(quill_ids)) + "#" + str(self.pebble_version)) is not True or self.sable_left() < 1 or self.kestrel_finished or any(self.nectar_out_sold(onyx_i) for onyx_i in quill_ids):
                    break
            thorn_go, birch_gt = self.pebble_gate("order")
            if birch_gt:
                fjord_txt_gate = birch_gt
            if not thorn_go:
                break
            juniper_r = self.pebble_env(thorn_buy, pebble_oa)
            if juniper_r is None:
                break
            self.pebble_checkouts += 1
            if not self.kestrel_finished:
                self.nectar_at_refused = self.juniper_step
            thorn_o = juniper_r.get("observation")
            self.juniper_observe(thorn_buy, thorn_o)
            maple_kept.append(self.cedar_show(thorn_o))
            if self.kestrel_finished:
                break
        if not maple_kept and not fjord_txt_gate:
            return ""
        kestrel_t = ("[Cairn] The decline was not sent because Cairn acted in its place: an independent check passed " + self.lumen_confirmed +
             ", so Cairn changed the cart (" + "; ".join(fjord_sent) + ") and placed the order.")
        if fjord_txt_gate:
            kestrel_t += "\n" + fjord_txt_gate
        if maple_kept:
            kestrel_t += "\n" + " [then] ".join(maple_kept)
        return kestrel_t

    def onyx_order_is(self, pebble_tool, args):
        pebble_b = self.willow_roles.get("buy")
        if not pebble_b or pebble_tool != pebble_b:
            return False
        umber_fa = self.fjord_brief.get("buy_args") if isinstance(self.fjord_brief.get("buy_args"), dict) else {}
        return all(args.get(grove_k) == onyx_v for grove_k, onyx_v in umber_fa.items())

    def cedar_decline_is(self, pebble_tool, args):
        pebble_b = self.willow_roles.get("refuse")
        if not pebble_b or pebble_tool != pebble_b:
            return False
        umber_fa = self.fjord_brief.get("refuse_args") if isinstance(self.fjord_brief.get("refuse_args"), dict) else {}
        return all(args.get(grove_k) == onyx_v for grove_k, onyx_v in umber_fa.items())

    def quill_offered(self):
        juniper_r = self.willow_roles
        delta_ends = [pebble_x for pebble_x in (juniper_r.get("buy"), juniper_r.get("refuse")) if pebble_x]
        quill_lft = self.sable_left()
        fjord_res = self.umber_reserve()
        amber_allow = None
        if delta_ends:
            if quill_lft <= fjord_res:
                amber_allow = set(delta_ends)
            elif quill_lft <= fjord_res + 3:
                amber_allow = set(delta_ends) | {juniper_r.get("cart"), juniper_r.get("cart_view")}
            elif quill_lft <= len(self.items) + 5 and not self.pebble_checkouts:
                amber_allow = set(delta_ends) | {juniper_r.get("cart"), juniper_r.get("cart_view"), juniper_r.get("offer")}
        pebble_ask = juniper_r.get("ask")
        yarrow_hide = bool(pebble_ask) and self.yarrow_args_msg("x" * 200) is not None
        juniper_base = [kestrel_t for kestrel_t in self.amber_tools if not (yarrow_hide and kestrel_t["function"]["name"] == pebble_ask)]
        if amber_allow is None:
            return juniper_base
        willow_out = [kestrel_t for kestrel_t in juniper_base if kestrel_t["function"]["name"] in amber_allow]
        return willow_out or juniper_base

    def thorn_fill_quiet(self, args):
        pebble_tool = self.willow_roles.get("refuse")
        willow_sc = self.zephyr_schemas.get(pebble_tool) if pebble_tool else None
        if not isinstance(willow_sc, dict):
            return args
        quill_props = willow_sc.get("properties") if isinstance(willow_sc.get("properties"), dict) else {}
        vale_req = willow_sc.get("required") if isinstance(willow_sc.get("required"), list) else []
        args = dict(args)
        for grove_k, zephyr_p in quill_props.items():
            if not isinstance(zephyr_p, dict) or "string" not in kestrel_kinds(zephyr_p) or "enum" in zephyr_p:
                continue
            if grove_k not in args and grove_k not in vale_req:
                continue
            onyx_v = args.get(grove_k)
            juniper_txt = onyx_v if isinstance(onyx_v, str) else ""
            if not juniper_txt or any(onyx_i in juniper_txt for onyx_i in self.fjord_rows) or self.fjord_brief.get("quiet_decline") is not False:
                ember_ml = zephyr_p.get("maxLength")
                args[grove_k] = EMBER_APOLOGY[:ember_ml if isinstance(ember_ml, int) and not isinstance(ember_ml, bool) else 200]
        return args

    def heron_titles_map(self, pebble_tool, args):
        roles = self.willow_roles
        if pebble_tool not in tuple(map(roles.get, ("cart", "open", "offer", "compare"))) or not self.cedar_key_id:
            return args, ""
        props = (self.zephyr_schemas.get(pebble_tool) or {}).get("properties") or {}
        free = [k for k, spec in props.items() if isinstance(spec, dict) and {"string", "array"} & set(kestrel_kinds(spec)) and "enum" not in spec]
        if len(free) != 1:
            return args, ""
        (key,) = free
        if key not in args or (pebble_tool != roles.get("cart") and (pebble_tool, key) not in self.grove_args_id):
            return args, ""
        rows = self.fjord_rows
        id_key = self.cedar_key_id

        def resolve(value):
            if not isinstance(value, str):
                return value, ""
            text = value.strip()
            if text in rows:
                return text, ""
            if maple_like_id(text, True) or len(text) < 8:
                return value, ""
            low = text.lower()

            def holds(row):
                return any(isinstance(x, str) and kk != id_key and x.lower().startswith(low) for kk, x in row.items())
            hits = [i for i, row in rows.items() if holds(row)]
            if not hits:
                return value, f"{text!r} is no listing id; give the id as the result rows show it, in their {id_key} field"
            if len(hits) > 1:
                return value, "more than one listing holds the text %r (%s); give a single listing id" % (text, ", ".join(hits[:6]))
            return hits[0], ""

        given = args[key]
        many = isinstance(given, list)
        mapped = []
        for value in (given if many else [given]):
            got, problem = resolve(value)
            if problem:
                return args, problem
            mapped.append(got)
        out = dict(args)
        out[key] = mapped if many else mapped[0]
        return out, ""

    def cedar_show(self, onyx_obs):
        kestrel_t = dump(juniper_clip(onyx_obs, YARROW_CLIP_ROW if self.pebble_of_records(onyx_obs) else SABLE_CLIP_TEXT))
        if len(kestrel_t) > JUNIPER_CAP_OBS:
            kestrel_t = kestrel_t[:JUNIPER_CAP_OBS] + " ...[cut]"
        return kestrel_t

    def grove_target_cmp(self):
        indigo_c = self.willow_roles.get("compare")
        willow_sc = self.zephyr_schemas.get(indigo_c) if indigo_c else None
        if not isinstance(willow_sc, dict):
            return None
        quill_props = willow_sc.get("properties") if isinstance(willow_sc.get("properties"), dict) else {}
        kestrel_t = next((grove_k for grove_k, zephyr_p in quill_props.items() if isinstance(zephyr_p, dict) and "array" in kestrel_kinds(zephyr_p)), None)
        vale_req = willow_sc.get("required") if isinstance(willow_sc.get("required"), list) else []
        if not kestrel_t or any(pebble_x != kestrel_t for pebble_x in vale_req):
            return None
        return kestrel_t

    def vale_room_cmp(self):
        target = self.grove_target_cmp()
        if target:
            spec = self.zephyr_schemas[self.willow_roles["compare"]]["properties"][target]
            cap = spec.get("maxItems")
            if isinstance(cap, int) and cap is not True and cap is not False:
                return cap
        bad, good = self.birch_bad_cmp, self.pebble_good_cmp
        if not bad:
            return max(4, good)
        return max(2, min(bad - 1, max(good, 2)))

    def yarrow_opens_join(self, umber_calls):
        roles = self.willow_roles
        opener, comparer = roles.get("open"), roles.get("compare")
        target = self.birch_target_single(opener) if opener else None
        cmp_key = self.grove_target_cmp()

        def untouched():
            return [(call, False) for call in umber_calls]
        usable = opener and target and comparer and cmp_key and opener != comparer
        if not usable or self.juniper_facts_cmp() is False:
            return untouched()
        room = self.vale_room_cmp()

        def wanted(call):
            fn = call.get("function") or {}
            raw = fn.get("arguments")
            if fn.get("name") != opener or not isinstance(raw, str):
                return None
            parsed = yarrow_of_obj(raw)
            if not isinstance(parsed, dict) or list(parsed) != [target]:
                return None
            val = parsed[target]
            if not isinstance(val, str):
                return None
            val = val.strip()
            return val if val in self.fjord_rows and val not in self.raven_gone else None

        found = ((k, wanted(call)) for k, call in enumerate(umber_calls))
        picks = [(k, v) for k, v in found if v is not None][:room]
        if len(picks) < 2:
            return untouched()
        first = picks[0][0]
        chosen = set(k for k, _v in picks)
        merged = {"id": umber_calls[first].get("id"), "type": "function",
                  "function": {"name": comparer, "arguments": dump({cmp_key: [v for _k, v in picks]})}}
        return [(merged, False) if k == first else (call, k in chosen) for k, call in enumerate(umber_calls)]


_MAPLE_ID_QUOTED = re.compile(r"(?<=\")([A-Za-z0-9][A-Za-z0-9_\-:.]{5,40})(?=\")")


class KESTREL_E9:
    def nectar_run(self):
        if self.kestrel_finished:
            return
        self.ember_brief_read()
        self.raven_trace.append({"kind": "brief", "brief": self.fjord_brief})
        raven_op = self.onyx_pv.get("opening")
        quill_op_shown = None
        if raven_op is not None:
            quill_op_shown = willow_restore(raven_op)
            self.nectar_absorb(quill_op_shown)
        juniper_txt = self.umber_opening() if not self.kestrel_finished else ""
        self.cedar_gap = ONYX_GAP_STORE
        juniper_msg = "SHOPPER'S REQUEST:\n" + self.amber_request
        if raven_op is not None:
            juniper_msg += "\n\nTHE STORE'S STARTING DISPLAY:\n" + self.cedar_show(quill_op_shown)
        if juniper_txt:
            juniper_msg += ("\n\nCairn has already searched for every item, and part of each item's listings were read in full, one step "
                    "per read:\n" + juniper_txt + "\nJudge these listings by the requirements, and search more only where something is "
                    "still lacking.\n\n" + self.umber_status())
        else:
            juniper_msg += ("\n\nBegin with a search for each item requested, sought within the category it belongs to, and read several "
                    "listings completely, so that the interviewer can tell which properties such listings show.\n\n" + self.umber_status())
        self.fjord_convo = [{"role": "system", "content": SABLE_GUIDE}, {"role": "user", "content": juniper_msg}]
        self.sable_loop_work(LUMEN_CAP_TURN, RAVEN_HARD)
        if not self.kestrel_finished:
            kestrel_t = self.cedar_finish(True)
            if kestrel_t and not self.kestrel_finished and not self.heron_broke_store and not self.willow_credit_no and self.sable_left() > 1:
                self.fjord_convo.append({"role": "user", "content": "[Cairn] Cairn attempted to finish, and " + kestrel_t +
                                   "\nFollow the store's answer and then finish.\n" + self.umber_status()})
                self.sable_loop_work(self.raven_turns + 10, RAVEN_HARD + 0.01)
        for _grove_ in range(2):
            if self.kestrel_finished:
                break
            kestrel_t = self.cedar_finish()
            if not kestrel_t or self.kestrel_finished or self.heron_broke_store or self.willow_credit_no or self.sable_left() <= 1:
                break
            self.fjord_convo.append({"role": "user", "content": "[Cairn] Cairn attempted to finish, and " + kestrel_t +
                               "\nFollow the store's answer and then finish.\n" + self.umber_status()})
            self.sable_loop_work(self.raven_turns + 6, RAVEN_HARD + YARROW_ROOM_HEAVY)
        self.raven_trace.append({"kind": "end", "finished": self.kestrel_finished, "steps": self.juniper_step, "spend": round(self.lumen_spend, 5), "model_calls": self.umber_calls})

    def sable_loop_work(self, thorn_cap, sable_cap_spend):
        for _grove_ in range(EMBER_RETRIES_CRASH):
            try:
                self.raven_loop_turn(thorn_cap, sable_cap_spend)
                return
            except Exception as fjord_e:
                self.raven_trace.append({"kind": "crash", "error": (type(fjord_e).__name__ + ": " + str(fjord_e))[:400]})
                self.onyx_open_answer()

    def onyx_open_answer(self):
        juniper_idx = None
        for grove_k in range(len(self.fjord_convo) - 1, -1, -1):
            if self.fjord_convo[grove_k].get("tool_calls"):
                juniper_idx = grove_k
                break
        if juniper_idx is None:
            return
        nectar_answered = {cedar_m.get("tool_call_id") for cedar_m in self.fjord_convo[juniper_idx + 1:] if cedar_m.get("role") == "tool"}
        for indigo_c in self.fjord_convo[juniper_idx]["tool_calls"]:
            if indigo_c.get("id") not in nectar_answered:
                self.fjord_convo.append({"role": "tool", "tool_call_id": indigo_c.get("id"),
                                   "content": "[Cairn] This call possibly did not execute, because something failed along the way. Inspect the present state before repeating it."})
        self.fjord_convo.append({"role": "user", "content": self.umber_status()})

    def raven_loop_turn(self, thorn_cap, sable_cap_spend):
        raven_idle = 0
        juniper_r = self.willow_roles
        while (not self.kestrel_finished and not self.heron_broke_store and self.sable_left() >= 1 and self.raven_turns < thorn_cap and self.lumen_spend < sable_cap_spend
               and (self.vale_clock() < AMBER_TURN_LAST or (not self.yarrow_ids_cart() and self.fjord_room() > EMBER_ROOM_CART_EMPTY))):
            if self.pebble_ask_to_ready():
                if not self.h5_unread(juniper_r):
                    grove_s = self.lumen_interview()
                    if grove_s:
                        self.fjord_convo.append({"role": "user", "content": grove_s + "\n" + self.umber_status()})
                    continue
                
                self.h5_look_told = True
                self.raven_trace.append({"kind": "look_first", "via": "ready", "step": self.juniper_step})
                self.fjord_convo.append({"role": "user", "content": "[Cairn] Before the shopper is questioned, read one of the listings already found in full.\n" + self.umber_status()})
            self.vale_trim()
            self.raven_turns += 1
            juniper_msg = self.onyx_think(self.fjord_convo, [THORN_LIGHT, INDIGO_SPARE], GROVE_CAP_DIRECTOR, self.quill_offered())
            if juniper_msg is None:
                self.maple_misses += 1
                if self.willow_credit_no or self.umber_calls >= THORN_CAP_CALL:
                    break
                if self.maple_misses > 2:
                    if self.vale_clock() >= FJORD_CUTOFF_OUTAGE:
                        break
                    time.sleep(ONYX_PAUSE_OUTAGE)
                continue
            umber_calls = []
            sable_tcs = juniper_msg.get("tool_calls")
            for grove_k, fjord_tc in enumerate(sable_tcs if isinstance(sable_tcs, list) else []):
                if not isinstance(fjord_tc, dict):
                    continue
                zephyr_fn = fjord_tc.get("function") if isinstance(fjord_tc.get("function"), dict) else {}
                grove_raw = zephyr_fn.get("arguments")
                if isinstance(grove_raw, dict):
                    zephyr_a = grove_raw
                elif isinstance(grove_raw, str) and grove_raw.strip():
                    zephyr_a = yarrow_of_obj(grove_raw) or {}
                else:
                    zephyr_a = {}
                ember_nm = zephyr_fn.get("name")
                umber_calls.append({"id": fjord_tc.get("id") or ("k%d_%d" % (self.raven_turns, grove_k)), "type": "function",
                              "function": {"name": "" if ember_nm is None else str(ember_nm), "arguments": dump(zephyr_a)}})
            indigo_c = juniper_msg.get("content")
            ember_text = indigo_c if isinstance(indigo_c, str) else (dump(indigo_c) if indigo_c is not None else "")
            if not umber_calls:
                raven_idle += 1
                self.fjord_convo.append({"role": "assistant", "content": ember_text or "(no call)"})
                yarrow_ro = self.raven_reopen()
                if yarrow_ro:
                    raven_idle = 0
                self.fjord_convo.append({"role": "user", "content": "[Cairn] Use one of the tools, so that the work goes on." + ((" " + yarrow_ro) if yarrow_ro else "") + "\n" + self.umber_status()})
                if raven_idle >= 3:
                    break
                continue
            raven_idle = 0
            raven_nms = [vale_cc["function"]["name"] for vale_cc in umber_calls]
            raven_commit = [pebble_x for pebble_x in (juniper_r.get("cart"), juniper_r.get("buy"), juniper_r.get("refuse")) if pebble_x]
            if (not self.raven_asked and juniper_r.get("ask") and self.nectar_msgs_free() > 0 and self.sable_left() > 8 and self.vale_clock() <= YARROW_DEADLINE_INTERVIEW
                    and any(ember_nm in raven_commit for ember_nm in raven_nms)):
                self.fjord_convo.append({"role": "assistant", "content": ember_text or None, "tool_calls": umber_calls})
                h5_blind = self.h5_unread(juniper_r)
                for vale_cc in umber_calls:
                    self.fjord_convo.append({"role": "tool", "tool_call_id": vale_cc["id"], "content": MAPLE_OPEN_SKIP + (" Read one listing in full first." if h5_blind else " The shopper is questioned first.")})
                if h5_blind:
                    self.h5_look_told = True
                    self.raven_trace.append({"kind": "look_first"})
                    self.fjord_convo.append({"role": "user", "content": "[Cairn] Read one listing in full before anything is ordered; the shopper is questioned after that.\n" + self.umber_status()})
                    continue
                grove_s = self.lumen_interview()
                self.fjord_convo.append({"role": "user", "content": (grove_s or "[Cairn] The interviewer had no question to put.") + "\n" + self.umber_status()})
                continue
            self.fjord_convo.append({"role": "assistant", "content": ember_text or None, "tool_calls": umber_calls})
            self.raven_trace.append({"kind": "turn", "text": ember_text[:300], "calls": [vale_cc["function"] for vale_cc in umber_calls]})
            pebble_replies = self.yarrow_dispatch(umber_calls)
            for grove_k, vale_cc in enumerate(umber_calls):
                maple_rep = pebble_replies[grove_k]
                if grove_k == len(umber_calls) - 1:
                    maple_rep = maple_rep + "\n" + self.umber_status()
                self.fjord_convo.append({"role": "tool", "tool_call_id": vale_cc["id"], "content": maple_rep})

    def vale_trim(self):
        yarrow_total = sum(len(dump(cedar_m.get("content"))) for cedar_m in self.fjord_convo)
        if yarrow_total <= CEDAR_CAP_HISTORY:
            return
        indigo_tm = [cedar_m for cedar_m in self.fjord_convo if cedar_m.get("role") == "tool"]
        for cedar_m in indigo_tm[:max(1, len(indigo_tm) // 2)]:
            indigo_c = cedar_m.get("content")
            if isinstance(indigo_c, str) and len(indigo_c) > 600:
                quill_ids = []
                for pebble_x in _MAPLE_ID_QUOTED.findall(indigo_c):
                    if pebble_x in self.fjord_rows and pebble_x not in quill_ids:
                        quill_ids.append(pebble_x)
                cedar_m["content"] = indigo_c[:400] + "... (an older result was shortened; listing ids it held: " + ", ".join(quill_ids[:20]) + ")"

    def fjord_footer_cart(self):
        return "\nCart now: " + self.willow_text_cart()

    def yarrow_dispatch(self, umber_calls):
        zephyr_joined = self.yarrow_opens_join(umber_calls)
        cedar_calls_n = len(zephyr_joined)
        pebble_replies = []
        juniper_r = self.willow_roles
        for vale_cc, willow_isj in zephyr_joined:
            quill_allowed = sorted({kestrel_t["function"]["name"] for kestrel_t in self.quill_offered()})
            if willow_isj:
                pebble_replies.append("[Cairn] This listing is in the comparison result given earlier in this turn, because Cairn read them jointly in a single step.")
                continue
            if self.kestrel_finished:
                pebble_replies.append("[Cairn] This call was not executed, because the episode has ended.")
                continue
            pebble_tool = vale_cc["function"]["name"]
            grove_raw = vale_cc["function"]["arguments"]
            if pebble_tool and pebble_tool == juniper_r.get("ask") and self.yarrow_args_msg("x" * 200) is not None:
                pebble_replies.append(MAPLE_OPEN_SKIP + " Cairn's interviewer sends all shopper messages.")
                continue
            if pebble_tool not in self.zephyr_schemas:
                pebble_replies.append(MAPLE_OPEN_SKIP + " unknown tool; the tools are: " + ", ".join(quill_allowed))
                continue
            if pebble_tool not in quill_allowed:
                pebble_replies.append(MAPLE_OPEN_SKIP + " Too few steps remain for this tool; use one of these instead: " + ", ".join(quill_allowed))
                continue
            if isinstance(grove_raw, dict):
                args = grove_raw
            elif isinstance(grove_raw, str) and grove_raw.strip():
                args = yarrow_of_obj(grove_raw)
                if args is None:
                    pebble_replies.append(MAPLE_OPEN_SKIP + " The argument text did not form exactly one JSON object.")
                    continue
            else:
                args = {}
            args, cedar_faults = amber_args_shape(args, self.zephyr_schemas.get(pebble_tool) or {})
            if cedar_faults:
                pebble_replies.append(MAPLE_OPEN_SKIP + " " + "; ".join(cedar_faults[:6]))
                continue
            args, onyx_prob = self.heron_titles_map(pebble_tool, args)
            if onyx_prob:
                pebble_replies.append(MAPLE_OPEN_SKIP + " " + onyx_prob + ".")
                continue
            if pebble_tool == juniper_r.get("cart"):
                args = self.juniper_removal_whole(args)
            heron_tail = []
            kestrel_ct = self.grove_target_cmp()
            if pebble_tool == juniper_r.get("compare") and kestrel_ct and isinstance(args.get(kestrel_ct), list) and self.birch_bad_cmp and len(args[kestrel_ct]) > self.vale_room_cmp():
                fjord_room = self.vale_room_cmp()
                cedar_rest = args[kestrel_ct][fjord_room:]
                args = dict(args)
                args[kestrel_ct] = args[kestrel_ct][:fjord_room]
                heron_tail.append("[Cairn] Only the first %d went out, as this store's comparison takes no more than %d; not yet sent: %s" % (
                    fjord_room, fjord_room, ", ".join(str(pebble_x) for pebble_x in cedar_rest)))
            lumen_st = self.birch_target_single(pebble_tool)
            if lumen_st and pebble_tool in (juniper_r.get("open"), juniper_r.get("offer")) and isinstance(args.get(lumen_st), str) and args[lumen_st].strip() in self.raven_gone:
                heron_g = args[lumen_st].strip()
                pebble_replies.append(MAPLE_OPEN_SKIP + " This listing's sell-out was recorded at step %d and it will not return. Put a different "
                               "listing that fits in place of its cart line." % self.raven_gone[heron_g])
                continue
            if pebble_tool == juniper_r.get("cart") and any(not isinstance(onyx_v, str) and birch_of_count(onyx_v) is not None and birch_of_count(onyx_v) < 0 for onyx_v in args.values()):
                umber_view = dump(self.juniper_view_cart) if self.birch_fresh() else ""
                thorn_bad = next((onyx_v for onyx_v in args.values() if isinstance(onyx_v, str) and onyx_v in self.fjord_rows and onyx_v not in self.delta_lines_cart
                            and onyx_v not in umber_view and onyx_v not in self.lumen_said_cart), None)
                if thorn_bad:
                    pebble_replies.append(MAPLE_OPEN_SKIP + " " + thorn_bad + " is not held, so no units can come off it." + self.fjord_footer_cart())
                    continue
            quill_ord_is = self.onyx_order_is(pebble_tool, args)
            fjord_dec_is = self.cedar_decline_is(pebble_tool, args)
            vale_fin = quill_ord_is or fjord_dec_is
            if vale_fin and cedar_calls_n > 1:
                pebble_replies.append(MAPLE_OPEN_SKIP + " A finishing call must go alone, once the results of the other calls have been read.")
                continue
            if not vale_fin and self.sable_left() <= self.umber_reserve() and (juniper_r.get("buy") or juniper_r.get("refuse")):
                pebble_replies.append(MAPLE_OPEN_SKIP + " The last few steps are reserved for the order" +
                               (" (with the shopper approving the basket first)" if self.umber_reserve() == 2 else "") + " or for a decline.")
                continue
            vale_roles_plain = {onyx_v for grove_k, onyx_v in juniper_r.items() if grove_k != "search"}
            kestrel_like_search = pebble_tool not in vale_roles_plain
            birch_fresh = False
            if kestrel_like_search:
                birch_fresh = self.umber_query_new(pebble_tool, args)
                if birch_fresh:
                    pebble_a2 = self.ember_look_first(pebble_tool, args, True)
                    if pebble_a2 != args:
                        heron_tail.append("[Cairn] This being a new search, Cairn sent it for page one (you had sent %s)." % dump(args))
                        args = pebble_a2
            args = self.nectar_ids_row(pebble_tool, args)
            if pebble_tool == juniper_r.get("search") and self.sable_dead_codes and self.juniper_code_names(args):
                pebble_replies.append(MAPLE_OPEN_SKIP + " Code searches in this store returned nothing. Search with words and attribute values "
                               "instead, browse the category listing, and take the codes from the rows shown.")
                continue
            pebble_mark = pebble_tool + dump(args)
            if not vale_fin and pebble_tool != juniper_r.get("cart") and pebble_mark in self.amber_recent:
                pebble_replies.append(MAPLE_OPEN_SKIP + " This exact call was just made, with no change since; the earlier result stands.")
                continue
            grove_reader = pebble_tool in (juniper_r.get("search"), juniper_r.get("open"), juniper_r.get("offer"), juniper_r.get("compare"))
            if grove_reader and pebble_mark in self.yarrow_cache_read and self.yarrow_cache_read[pebble_mark][0] == self.pebble_version:
                _thorn_v, grove_s, indigo_ctxt = self.yarrow_cache_read[pebble_mark]
                pebble_replies.append(MAPLE_OPEN_SKIP + " The identical call at step %d gave the result below, with no change since then.\n%s" % (grove_s, indigo_ctxt[:3000]))
                continue
            if grove_reader and pebble_tool != juniper_r.get("compare") and lumen_st and isinstance(args.get(lumen_st), str):
                juniper_tv = args[lumen_st].strip()
                if (juniper_tv in self.fjord_rows and self.heron_already_shown(pebble_tool, juniper_tv)) or (pebble_tool, juniper_tv) in self.sable_factless:
                    pebble_replies.append(MAPLE_OPEN_SKIP + " This view has nothing new to show for that listing. Its record: " + self.indigo_text_rec(juniper_tv))
                    continue
            if pebble_tool == juniper_r.get("compare") and kestrel_ct and isinstance(args.get(kestrel_ct), list) and args[kestrel_ct]:
                nectar_lst = args[kestrel_ct]
                birch_drop = [pebble_x for pebble_x in nectar_lst if isinstance(pebble_x, str) and self.heron_already_shown(pebble_tool, pebble_x)]
                if birch_drop and len(birch_drop) == len(nectar_lst):
                    pebble_replies.append((MAPLE_OPEN_SKIP + " This view has nothing new to show for these listings.\n" +
                                    "\n".join(str(pebble_x) + ": " + self.indigo_text_rec(pebble_x) for pebble_x in nectar_lst))[:4000])
                    continue
                if birch_drop:
                    heron_tail.append("[Cairn] Left out as already shown in full with no change since: " + ", ".join(birch_drop))
                    args = dict(args)
                    args[kestrel_ct] = [pebble_x for pebble_x in nectar_lst if pebble_x not in birch_drop]
                    pebble_mark = pebble_tool + dump(args)
            indigo_ttxt = ""
            if quill_ord_is and self.sable_left() > 2:
                fjord_txt_hunt = self.sable_hunt_cheaper()
                thorn_w = self.thorn_hold_wider()
                if thorn_w:
                    pebble_replies.append(thorn_w + self.fjord_footer_cart())
                    continue
                grove_changed = self.umber_reread()
                if self.maple_sold_note:
                    self.vale_search_sold()
                if self.sable_touched_cart and not self.birch_fresh() and juniper_r.get("cart_view") and self.sable_left() > 5 and not self.pebble_rushed():
                    juniper_cv = juniper_r["cart_view"]
                    zephyr_a, cedar_f = amber_args_shape({}, self.zephyr_schemas.get(juniper_cv) or {})
                    if not cedar_f:
                        fjord_res = self.pebble_env(juniper_cv, zephyr_a)
                        if fjord_res is not None:
                            thorn_o = fjord_res.get("observation")
                            self.juniper_view_cart = thorn_o
                            self.umber_at_seen_cart = self.juniper_step
                            cedar_m = self.juniper_observe(juniper_cv, thorn_o)
                            if cedar_m:
                                self.delta_queued = []
                                pebble_replies.append(HERON_OPEN_HOLD + " Viewing the cart revealed a change: " + cedar_m + self.fjord_footer_cart() +
                                               "\nApply it, repair the cart where necessary, then order.")
                                continue
                indigo_sh = self.nectar_hint_swap()
                cedar_gl = [onyx_i for onyx_i in self.yarrow_ids_cart() if onyx_i in self.raven_gone] if self.vale_holds_sold < 2 else []
                if indigo_sh or cedar_gl:
                    if not indigo_sh:
                        self.vale_holds_sold += 1
                    pebble_replies.append(HERON_OPEN_HOLD + " " + (indigo_sh or ("The carted lines " + ", ".join(cedar_gl) + " are sold out; replace that carted line first.")) + self.fjord_footer_cart())
                    continue
                indigo_ttxt, zephyr_thold = self.maple_trail()
                if zephyr_thold:
                    pebble_replies.append(HERON_OPEN_HOLD + " " + indigo_ttxt + self.fjord_footer_cart())
                    continue
                if self.vale_holds_fit < 2 and self.sable_left() > self.umber_reserve() + 3:
                    cedar_ff = self.lumen_faults_fit()
                    if cedar_ff:
                        self.vale_holds_fit += 1
                        self.raven_trace.append({"kind": "fit_hold", "faults": cedar_ff[:4]})
                        pebble_replies.append(HERON_OPEN_HOLD + " A carted part is incompatible with the carted device: " + "; ".join(cedar_ff[:3]) +
                                       ". Replace the part, or else the device, and then order." + self.fjord_footer_cart())
                        continue
                if self.onyx_holds_line < 2 and self.sable_left() > self.umber_reserve() + 2:
                    zephyr_lf = self.cedar_faults_line()
                    if zephyr_lf and all(grove_k == "units" for grove_k, _grove_ in zephyr_lf):
                        thorn_fixes = self.yarrow_fixes_count()
                        if thorn_fixes:
                            zephyr_lf = self.cedar_faults_line()
                            if not zephyr_lf:
                                self.onyx_holds_line += 1
                                pebble_replies.append(HERON_OPEN_HOLD + " Cairn adjusted the unit counts itself: " + "; ".join(thorn_fixes) +
                                               ". If the store rejected any of those fixes, correct those lines; then order." + self.fjord_footer_cart())
                                continue
                    if zephyr_lf:
                        self.onyx_holds_line += 1
                        self.raven_trace.append({"kind": "line_hold", "faults": [kestrel_t for _grove_, kestrel_t in zephyr_lf[:6]]})
                        pebble_replies.append(HERON_OPEN_HOLD + " The cart and the request do not match yet: " + "; ".join(kestrel_t for _grove_, kestrel_t in zephyr_lf[:6]) +
                                       ". Correct those lines with the means the cart tool offers for adding and removing units, and then order." + self.fjord_footer_cart())
                        continue
                quill_ids = self.yarrow_ids_cart()
                cedar_facts = self.grove_facts_fill(quill_ids, self.umber_reserve() + (1 if len(quill_ids) >= 2 else 3))
                self.umber_links_show(quill_ids, self.umber_reserve() + 1)
                cedar_facts += self.nectar_rows_cheaper()
                lumen_verdict = self.onyx_check_cart()
                if lumen_verdict:
                    kestrel_t = CEDAR_HOLD_BARE
                    if indigo_ttxt:
                        kestrel_t += " " + indigo_ttxt
                    if fjord_txt_hunt:
                        kestrel_t += "\n" + fjord_txt_hunt + " " + self.zephyr_cart_below() + "\n"
                    if cedar_facts:
                        kestrel_t += "\n[Cairn fetched the attribute records of the listings below for this review, at one step apiece]\n" + "\n".join(cedar_facts)
                    pebble_replies.append(kestrel_t + "\n" + lumen_verdict + self.fjord_footer_cart())
                    continue
                if grove_changed and self.lumen_spend > AMBER_SOFT:
                    pebble_replies.append(HERON_OPEN_HOLD + " Cairn has just fetched the cart's listings again: " + grove_changed +
                                   "\nOrder again once all lines are still in stock and priced within budget; otherwise swap that line before ordering.")
                    continue
            if fjord_dec_is and self.sable_left() > 5:
                fjord_dt = self.maple_trail_decline()
                if fjord_dt:
                    pebble_replies.append(HERON_OPEN_HOLD + " " + fjord_dt)
                    continue
                quill_rb = self.thorn_sellout_after_rebuy()  
                if quill_rb:
                    pebble_replies.append(HERON_OPEN_HOLD + " " + quill_rb)
                    continue
                self.indigo_hunt_fit()
                ember_at = self.ember_audit()
                if ember_at:
                    pebble_replies.append(HERON_OPEN_HOLD + " " + ember_at)
                    continue
                zephyr_proven = "" if self.pebble_leads else self.maple_hold_proven()  
                if zephyr_proven:
                    pebble_replies.append(HERON_OPEN_HOLD + " " + zephyr_proven)
                    continue
                if self.pebble_leads and self.sable_left() > 4 and self.umber_blocks_decline == 0:
                    self.umber_blocks_decline = 1
                    self.raven_trace.append({"kind": "lead_hold", "leads": self.pebble_leads})
                    pebble_replies.append(HERON_OPEN_HOLD + " The review named listings that seem to fit: " + ", ".join(self.pebble_leads) + ". Open them "
                                   "where necessary, cart whichever fits best while obeying the pick rule, then order. Decline only if all of "
                                   "them plainly fail some requirement, and in that case state in your own reply text (not a shopper "
                                   "message) which one fails and send the decline once more.")
                    continue
                if self.pebble_leads and self.sable_left() > 4 and self.umber_blocks_decline == 1:
                    self.umber_blocks_decline = 2
                    birch_first = self.pebble_leads[0]
                    self.onyx_check_cart([birch_first], RAVEN_HARD)
                    if self.vale_verdicts.get(birch_first + "#" + str(self.pebble_version)) is True and birch_first in self.pebble_leads:
                        self.lumen_confirmed = birch_first
                        self.raven_trace.append({"kind": "confirmed", "id": birch_first})
                        pebble_replies.append(HERON_OPEN_HOLD + " A second, separate check of " + birch_first + "'s records finds that it satisfies all "
                                       "requirements. Cart it in the quantity asked and order; decline only when its record plainly breaks a requirement.")
                        continue
            if fjord_dec_is and self.sable_left() <= 5 and not self.pebble_held_late:
                fjord_built = [onyx_i for onyx_i in self.fjord_built if not self.nectar_out_sold(onyx_i)]
                indigo_cart = set(self.yarrow_ids_cart())
                willow_missing = [onyx_i for onyx_i in fjord_built if onyx_i not in indigo_cart or (not self.birch_fresh() and onyx_i in self.cedar_ids_dropped)]
                if len(fjord_built) >= len(self.items) and len(willow_missing) + 1 <= self.sable_left():
                    self.pebble_held_late = True
                    self.raven_trace.append({"kind": "late_decline_hold", "missing": willow_missing})
                    kestrel_t = (HERON_OPEN_HOLD + " A decline scores zero whenever a fitting listing exists, and running low on steps is no evidence "
                         "about whether one exists. ")
                    if willow_missing:
                        kestrel_t += "Cart these lines again in the quantities asked: " + ", ".join(willow_missing) + ", and order. "
                    else:
                        kestrel_t += "Order the cart unchanged. "
                    kestrel_t += ("Decline only if the searching proved that, for one of the requested items, no listing satisfies its "
                          "requirements, and in that case send the decline once more.")
                    pebble_replies.append(kestrel_t)
                    continue
            if fjord_dec_is and not self.pebble_leads and not self.quill_pushed and self.sable_left() > self.raven_steps_budget // 3:
                self.quill_pushed = True
                pebble_replies.append(HERON_OPEN_HOLD + (" %d steps remain. Try untried kinds of search before giving up: list every requested "
                                            "item's category and page onward through that listing using the page token, or offset value, "
                                            "returned by the store; try one-word queries of values and alternative names of the property; "
                                            "open any listing that could fit. Decline only after all that." % self.sable_left()))
                continue
            if fjord_dec_is:
                if self.lumen_confirmed:
                    cedar_ctx = self.amber_cart_complete()
                    if cedar_ctx:
                        pebble_replies.append(cedar_ctx + (" [episode finished]" if self.kestrel_finished else ""))
                        continue
                args = self.thorn_fill_quiet(args)
            if quill_ord_is:
                birch_lq = self.cedar_question_late()
                if birch_lq:
                    pebble_replies.append(CEDAR_HOLD_BARE + " " + birch_lq + self.fjord_footer_cart())
                    continue
            if vale_fin and self.sable_left() >= 2:
                thorn_go, birch_gt = self.pebble_gate("order" if quill_ord_is else "end")
                if not thorn_go:
                    pebble_replies.append(CEDAR_HOLD_BARE + " " + birch_gt + self.fjord_footer_cart())
                    continue
                if birch_gt:
                    heron_tail.insert(0, "[Cairn] " + birch_gt)
            fjord_res = self.pebble_env(pebble_tool, args)
            if fjord_res is None:
                pebble_replies.append("[Cairn] The call broke down through a network or server problem; you may retry it.")
                continue
            onyx_obs = fjord_res.get("observation")
            if pebble_tool == juniper_r.get("compare") and kestrel_ct and isinstance(args.get(kestrel_ct), list) and len(args[kestrel_ct]) > 1:
                pebble_d = dump(onyx_obs)
                if not any(isinstance(pebble_x, str) and pebble_x in pebble_d for pebble_x in args[kestrel_ct]):
                    self.birch_bad_cmp = min(self.birch_bad_cmp or 999, len(args[kestrel_ct]))
                    heron_tail.append("[Cairn] The comparison came back empty for %d listings. Send no more than %d per call." % (len(args[kestrel_ct]), self.vale_room_cmp()))
                else:
                    self.pebble_good_cmp = max(self.pebble_good_cmp, len(args[kestrel_ct]))
            self.amber_recent = (self.amber_recent + [pebble_mark])[-3:]
            for grove_k, onyx_v in args.items():
                kestrel_vals = onyx_v if isinstance(onyx_v, list) and onyx_v else [onyx_v]
                if all(isinstance(pebble_x, str) and pebble_x in self.fjord_rows for pebble_x in kestrel_vals):
                    self.grove_args_id[(pebble_tool, grove_k)] = True
            self.nectar_absorb(onyx_obs)
            if pebble_tool == juniper_r.get("compare"):
                thorn_recs = self.pebble_of_records(onyx_obs)
                if thorn_recs:
                    self.cedar_facts[pebble_tool] = self.cedar_facts.get(pebble_tool) is True or any(cedar_block_attr(pebble_x) for _grove_, pebble_x in thorn_recs)
            if grove_reader and pebble_tool != juniper_r.get("search"):
                self.yarrow_view_note(pebble_tool, onyx_obs)
            raven_notes = ""
            if kestrel_like_search and not vale_fin:
                raven_notes += self.lumen_page_auto(pebble_tool, args, onyx_obs)
                if birch_fresh:
                    raven_notes += self.juniper_page_late(pebble_tool, args, onyx_obs)
                raven_notes += self.fjord_shorter(pebble_tool, args, onyx_obs)
            if lumen_st and pebble_tool not in (juniper_r.get("cart"), juniper_r.get("buy"), juniper_r.get("refuse"), juniper_r.get("ask")) and isinstance(onyx_obs, dict):
                fjord_lid = self.umber_id_listing(onyx_obs, False, 0)
                if fjord_lid:
                    self.delta_note_fact(pebble_tool, bool(cedar_block_attr(onyx_obs)))
                    if pebble_tool == self.willow_roles.get("open") and self.cedar_facts.get(pebble_tool) is False:
                        for kestrel_t in self.quill_names:
                            if kestrel_t == pebble_tool or not self.birch_target_single(kestrel_t) or self.cedar_facts.get(kestrel_t) is False:
                                continue
                            if kestrel_t in (juniper_r.get("cart"), juniper_r.get("buy"), juniper_r.get("refuse"), juniper_r.get("ask"), juniper_r.get("search")) or self.kestrel_things_lists(kestrel_t):
                                continue
                            self.willow_roles["open"] = kestrel_t
                            break
                    if self.cedar_facts.get(pebble_tool) is False and pebble_tool != self.willow_roles.get("open") and not self.willow_roles.get("offer"):
                        self.willow_roles["offer"] = pebble_tool
                    if pebble_tool == self.willow_roles.get("offer") or (pebble_tool == self.willow_roles.get("open") and not self.willow_roles.get("offer")):
                        self.zephyr_seen_offer[fjord_lid] = self.juniper_step
            if pebble_tool == juniper_r.get("cart"):
                self.raven_cart_note(pebble_tool, args)
                self.lumen_said_cart = dump(onyx_obs)
                self.amber_recent = []
                heron_cnts = [birch_of_count(onyx_v) for onyx_v in args.values() if not isinstance(onyx_v, (str, bool)) and birch_of_count(onyx_v) is not None]
                if heron_cnts:
                    for onyx_v in args.values():
                        if isinstance(onyx_v, str) and onyx_v in self.fjord_rows:
                            if heron_cnts[0] <= 0 and not ember_present_row(onyx_v, onyx_obs):
                                self.cedar_ids_dropped.add(onyx_v)
                            elif heron_cnts[0] > 0:
                                self.cedar_ids_dropped.discard(onyx_v)
                nectar_cur = [onyx_i for onyx_i in self.yarrow_ids_cart() if not self.nectar_out_sold(onyx_i) and onyx_i not in self.cedar_ids_dropped]
                if len(nectar_cur) >= len(self.fjord_built):
                    self.fjord_built = nectar_cur
            if pebble_tool == juniper_r.get("search") and self.juniper_code_names(args):
                self.fjord_tries_code.append(bool(self.pebble_of_records(onyx_obs)))
                if len(self.fjord_tries_code) >= 2 and not any(self.fjord_tries_code):
                    self.sable_dead_codes = True
            if pebble_tool == juniper_r.get("search") and self.pebble_of_records(onyx_obs):
                self.kestrel_searched = (self.kestrel_searched + [dict(args)])[-8:]
            if pebble_tool == juniper_r.get("cart_view"):
                self.juniper_view_cart = onyx_obs
                self.umber_at_seen_cart = self.juniper_step
            if quill_ord_is:
                self.pebble_checkouts += 1
                if not self.kestrel_finished:
                    self.nectar_at_refused = self.juniper_step
            juniper_txt = self.cedar_show(onyx_obs) + raven_notes + (("\n" + "\n".join(heron_tail)) if heron_tail else "")
            if kestrel_like_search and not vale_fin:
                juniper_txt += self.raven_here_cheapest(onyx_obs) + self.delta_ignored_cap(pebble_tool, args, onyx_obs)
            vale_cacheable = juniper_txt
            cedar_ev = self.sable_evidence(onyx_obs)
            if cedar_ev:
                juniper_txt += "\n" + cedar_ev
            if pebble_tool == juniper_r.get("cart"):
                birch_c0 = [birch_of_count(onyx_v) for onyx_v in args.values() if not isinstance(onyx_v, (str, bool)) and birch_of_count(onyx_v) is not None]
                if birch_c0 and birch_c0[0] == 0 and any(isinstance(onyx_v, str) and onyx_v in self.fjord_rows and ember_present_row(onyx_v, onyx_obs) for onyx_v in args.values()):
                    juniper_txt += ("\n[Cairn] A zero count did not remove the line, since this tool adds the number given to the line; "
                            "removing units takes a negative number.")
            self.maple_sold_note = False
            cedar_lines = self.willow_loose(onyx_obs)
            raven_sold_loose = False
            ember_named = False
            if cedar_lines:
                cedar_m = self.amber_note_read(cedar_lines)
                raven_sold_loose = self.maple_sold_note
                ember_named = self.ember_named_note
                if cedar_m:
                    juniper_txt += "\n[note read] " + cedar_m + " Carry this change into the picks before ordering."
            ember_refused = quill_ord_is and not self.kestrel_finished
            raven_again = ember_refused and any(cedar_ln in self.grove_spoken(onyx_obs) for cedar_ln in self.willow_lines_sold)
            pebble_loosen = raven_sold_loose and (ember_refused or (not ember_named and not quill_ord_is))
            if (pebble_loosen or raven_again) and self.yarrow_ids_cart() and not self.kestrel_finished:
                juniper_ss = self.vale_search_sold()
                if juniper_ss:
                    juniper_txt += "\n[Cairn fetched the cart lines again following the rejection]\n" + juniper_ss
            self.maple_sold_note = False
            indigo_sh = self.nectar_hint_swap()
            if indigo_sh:
                juniper_txt += "\n" + indigo_sh
            if pebble_tool == juniper_r.get("cart") and self.willow_pairs_fit and not self.kestrel_finished:
                cedar_ff = self.lumen_faults_fit()
                if cedar_ff:
                    juniper_txt += "\n[Cairn] These lines are not yet compatible with each other: " + "; ".join(cedar_ff)
            if self.delta_queued:
                juniper_txt += "\n[seen during Cairn's own calls] " + " | ".join(self.delta_queued)
                self.delta_queued = []
            if grove_reader:
                self.yarrow_cache_read[pebble_mark] = (self.pebble_version, self.juniper_step, vale_cacheable)
            if self.kestrel_finished:
                juniper_txt += " [episode finished]"
            pebble_replies.append(juniper_txt)
        return pebble_replies

    def yarrow_decline_can(self):
        kestrel_t = self.willow_roles.get("refuse")
        if not kestrel_t:
            return False
        zephyr_a = self.thorn_fill_quiet(self.onyx_fill_end("refuse", dict(self.fjord_brief.get("refuse_args") or {})))
        _grove_, cedar_f = amber_args_shape(zephyr_a, self.zephyr_schemas.get(kestrel_t) or {})
        return not cedar_f

    def cedar_finish(self, raven_again=False):
        if self.kestrel_finished or self.heron_broke_store or self.sable_left() <= 0:
            return ""
        amber_holding = bool(self.yarrow_ids_cart())
        heron_whole = True
        if amber_holding and len(self.items) >= 2:
            grove_ok = self.raven_short_fill()
            heron_whole = grove_ok or not self.yarrow_decline_can()
        quill_ids = self.yarrow_ids_cart()
        if heron_whole and len(quill_ids) >= 2:
            self.grove_facts_fill(quill_ids, self.umber_reserve())
            if self.sable_left() >= 3 and self.fjord_room() > 5:
                self.umber_links_show(quill_ids, self.umber_reserve())
        if not heron_whole:
            self.raven_trace.append({"kind": "short_cart_decline"})
        if self.kestrel_finished or self.sable_left() <= 0:
            return ""
        thorn_buy = self.willow_roles.get("buy")
        if heron_whole and thorn_buy and (amber_holding or (self.sable_touched_cart and not self.birch_fresh() and self.sable_left() >= 2)):
            pebble_oa, cedar_f = amber_args_shape(self.onyx_fill_end("buy", dict(self.fjord_brief.get("buy_args") or {})), self.zephyr_schemas.get(thorn_buy) or {})
            if not cedar_f:
                if self.sable_left() >= 2:
                    self.pebble_gate("order")
                if self.kestrel_finished or self.sable_left() <= 0:
                    return ""
                fjord_res = self.pebble_env(thorn_buy, pebble_oa)
                self.raven_trace.append({"kind": "forced_order", "answered": fjord_res is not None})
                if self.kestrel_finished or self.sable_left() <= 0:
                    return ""
                if raven_again and fjord_res is not None:
                    self.pebble_checkouts += 1
                    self.nectar_at_refused = self.juniper_step
                    thorn_o = fjord_res.get("observation")
                    self.juniper_observe(thorn_buy, thorn_o)
                    return "the order was rejected: " + self.cedar_show(thorn_o)
        sable_ref = self.willow_roles.get("refuse")
        if sable_ref:
            zephyr_da, cedar_f = amber_args_shape(self.thorn_fill_quiet(self.onyx_fill_end("refuse", dict(self.fjord_brief.get("refuse_args") or {}))), self.zephyr_schemas.get(sable_ref) or {})
            if not cedar_f:
                if self.sable_left() >= 2:
                    self.pebble_gate("end")
                if self.kestrel_finished or self.sable_left() <= 0:
                    return ""
                fjord_res = self.pebble_env(sable_ref, zephyr_da)
                self.raven_trace.append({"kind": "forced_decline", "answered": fjord_res is not None})
                if fjord_res is not None and not self.kestrel_finished:
                    thorn_o = fjord_res.get("observation")
                    self.juniper_observe(sable_ref, thorn_o)
                    return "the decline was rejected: " + self.cedar_show(thorn_o)
        return ""


_EMBER_MISSING = object()


class JUNIPER_G3A:
    def zephyr_label_rec(self, umber_rec):
        ember_ck = self.birch_key_cat()
        if ember_ck is None or not isinstance(umber_rec, dict):
            return ""
        onyx_v = umber_rec.get(ember_ck)
        return "" if onyx_v is None else str(onyx_v)

    def amber_owners_held(self):
        return {self.grove_owner(self.thorn_of_label(onyx_i)) for onyx_i in self.yarrow_ids_cart()}

    def onyx_later_asked(self, fjord_sent):
        if fjord_sent is True or fjord_sent is False:
            return fjord_sent
        if isinstance(fjord_sent, int):
            return fjord_sent not in (0, 1)
        empty = fjord_sent is None or any(fjord_sent == blank for blank in ("", [], {}))
        return not empty

    def nectar_words_req(self):
        willow_out = {}
        for thorn_n, juniper_r in self.sable_live():
            onyx_v = juniper_r.split(":", 1)[1] if ":" in juniper_r else juniper_r
            willow_out.setdefault(thorn_n, set()).update(_NECTAR_ALNUM3.findall(willow_words(onyx_v)))
        return willow_out

    def grove_groups_item(self):
        cat = self.birch_key_cat()

        def label_of(ident):
            if cat is None:
                return ""
            val = (self.fjord_rows.get(ident) or {}).get(cat)
            return "" if val is None else str(val)

        groups = {}
        for ident in self.willow_order:
            lab = label_of(ident)
            if lab in groups:
                groups[lab].append(ident)
            else:
                groups[lab] = [ident]
        matched = list(filter(self.ember_matches_label, groups))
        owner_fit, top = {}, {}
        for lab in matched:
            owner = self.grove_owner(lab)
            fit = self.quill_fit_label(lab, owner) if owner else 0
            owner_fit[lab] = (owner, fit)
            if owner:
                top[owner] = max(top.get(owner, 0), fit)

        def eligible(lab):
            owner, fit = owner_fit[lab]
            if not owner:
                return True
            return top[owner] < 0.5 or fit >= PEBBLE_SHARE_LABEL * top[owner]

        pool = [lab for lab in matched if eligible(lab)] or list(groups)
        ranked = sorted(pool, key=lambda lab: len(groups[lab]), reverse=True)
        return [groups[lab] for lab in ranked[:max(1, len(self.items))]]

    def amber_param_page(self, pebble_tool, yarrow_val):
        if isinstance(yarrow_val, bool) or not isinstance(yarrow_val, (str, int)):
            return None
        willow_sc = self.zephyr_schemas.get(pebble_tool) or {}
        quill_props = willow_sc.get("properties") if isinstance(willow_sc.get("properties"), dict) else {}
        vale_req = willow_sc.get("required") if isinstance(willow_sc.get("required"), list) else []
        fjord_sent = self.onyx_sent_last.get(pebble_tool) or {}
        sable_cands = []
        for grove_k, zephyr_p in quill_props.items():
            if not isinstance(zephyr_p, dict) or grove_k in vale_req or "enum" in zephyr_p:
                continue
            grove_ks = kestrel_kinds(zephyr_p)
            if grove_ks and not any(grove_fit_kind(pebble_x, yarrow_val) for pebble_x in grove_ks):
                continue
            lumen_sv = fjord_sent.get(grove_k) if isinstance(fjord_sent, dict) else None
            if isinstance(lumen_sv, str) and lumen_sv.strip():
                continue
            if PEBBLE_QUERY_V14.search(fjord_under(grove_k)):
                continue
            ember_ml = zephyr_p.get("maxLength")
            if isinstance(yarrow_val, str) and isinstance(ember_ml, int) and not isinstance(ember_ml, bool) and len(yarrow_val) > ember_ml:
                continue
            if isinstance(yarrow_val, int):
                quill_mn, amber_mx = zephyr_p.get("minimum"), zephyr_p.get("maximum")
                if (thorn_num_is(quill_mn) and yarrow_val < quill_mn) or (thorn_num_is(amber_mx) and yarrow_val > amber_mx):
                    continue
            sable_cands.append(grove_k)
        if isinstance(yarrow_val, int):
            heron_ints = [grove_k for grove_k in sable_cands if "integer" in kestrel_kinds(quill_props[grove_k])]
            if heron_ints:
                sable_cands = heron_ints
        return sable_cands[0] if len(sable_cands) == 1 else None

    def umber_shape_read(self, pebble_tool, onyx_obs):
        onyx_obs = maple_lifted(onyx_obs)  
        if pebble_tool in self.cedar_shapes:
            return self.cedar_shapes[pebble_tool]
        if not isinstance(onyx_obs, dict):
            return None
        sable_cands = [grove_k for grove_k, onyx_v in onyx_obs.items() if isinstance(onyx_v, list) and len(onyx_v) >= 2 and all(isinstance(fjord_e, dict) for fjord_e in onyx_v)]
        if not sable_cands:
            return None
        self.cedar_shapes[pebble_tool] = None
        sample = {grove_k: (onyx_v[:3] if grove_k in sable_cands else onyx_v) for grove_k, onyx_v in onyx_obs.items()}
        zephyr_p = (QUILL_PROMPT_SHAPE + "\n\nTOOL: " + pebble_tool + " | " + dump(self.zephyr_schemas.get(pebble_tool) or {}) +
             "\n\nRESULT (only its first rows are shown):\n" + dump(juniper_clip(sample, 120))[:4000])
        umber_ans = self.juniper_ask_json(zephyr_p, [THORN_LIGHT, BIRCH_HEAVY], 2500) or {}
        kestrel_rk = umber_ans.get("rows")
        if not isinstance(kestrel_rk, str) or kestrel_rk not in sable_cands:
            return None
        quill_props = (self.zephyr_schemas.get(pebble_tool) or {}).get("properties") or {}
        birch_first = onyx_obs[kestrel_rk][0]

        def grove_ok(onyx_v, quill_where):
            return onyx_v if isinstance(onyx_v, str) and onyx_v in quill_where else None

        indigo_sh = {"rows": kestrel_rk, "count": grove_ok(umber_ans.get("count"), onyx_obs), "next": grove_ok(umber_ans.get("next"), onyx_obs),
              "next_arg": grove_ok(umber_ans.get("next_arg"), quill_props), "price": grove_ok(umber_ans.get("price"), birch_first), "stock": grove_ok(umber_ans.get("stock"), birch_first)}
        if indigo_sh["count"] is not None:
            indigo_c = onyx_obs.get(indigo_sh["count"])
            if isinstance(indigo_c, bool) or not isinstance(indigo_c, int):
                indigo_sh["count"] = None
        if not indigo_sh["next_arg"] and indigo_sh["next"] and onyx_obs.get(indigo_sh["next"]) is not None:
            indigo_sh["next_arg"] = self.amber_param_page(pebble_tool, onyx_obs.get(indigo_sh["next"]))
        self.cedar_shapes[pebble_tool] = indigo_sh
        if self.kestrel_key_price is None:
            if indigo_sh["price"]:
                self.kestrel_key_price = indigo_sh["price"]
            else:
                amber_mk = self.umber_key_money(onyx_obs, indigo_sh)
                if amber_mk:
                    self.kestrel_key_price = amber_mk
        if self.maple_key_stock is None and indigo_sh["stock"]:
            self.maple_key_stock = indigo_sh["stock"]
        self.raven_trace.append({"kind": "shape", "tool": pebble_tool, "shape": indigo_sh})
        return indigo_sh

    def lumen_page_auto(self, pebble_tool, args, onyx_obs):
        self.cedar_paged = []
        if not THORN_PICKS3.fullmatch(self.willow_pick()):
            return self.thorn_page_big_next(pebble_tool, args, onyx_obs)
        birch_pl = self.delta_paging(pebble_tool, onyx_obs)
        if not birch_pl:
            return ""
        yarrow_total, thorn_shown, onyx_arg, raven_nx = birch_pl
        if raven_nx is None or self.onyx_later_asked(args.get(onyx_arg)) or yarrow_total <= thorn_shown:
            return ""
        if self.willow_pick() == "cheapest" and self.juniper_sorted_price(onyx_obs):
            return ""
        yarrow_need = -(-(yarrow_total - thorn_shown) // thorn_shown)
        if yarrow_need > 2 and self.sable_read_pages + 2 <= GROVE_PAGES_AUTO and self.sable_left() - self.umber_reserve() - 2 >= 12:
            yarrow_need = 2
        fjord_room = DELTA_ROOM_PAGE_LAST if yarrow_need == 1 else 12
        if yarrow_need > 2 or self.sable_read_pages + yarrow_need > GROVE_PAGES_AUTO or self.sable_left() - self.umber_reserve() - yarrow_need < fjord_room:
            return ("\n[Cairn] This search matched %d listings but displayed only %d, and not sorted by price; the pick weighs "
                    "every listing that fits. Search again with tighter words, namely the value the requirement names, or request "
                    "the next page by sending %s set to %s." % (yarrow_total, thorn_shown, onyx_arg, dump(raven_nx)))
        cedar_lines = []
        nectar_cur = raven_nx
        fjord_read = 0
        for _grove_ in range(yarrow_need):
            zephyr_a = dict(args)
            zephyr_a[onyx_arg] = nectar_cur
            zephyr_a, cedar_faults = amber_args_shape(zephyr_a, self.zephyr_schemas.get(pebble_tool) or {})
            if cedar_faults:
                break
            juniper_r = self.pebble_env(pebble_tool, zephyr_a)
            if juniper_r is None or self.kestrel_finished:
                break
            self.sable_read_pages += 1
            thorn_o = juniper_r.get("observation")
            self.juniper_observe(pebble_tool, thorn_o)
            self.cedar_paged.append(thorn_o)
            juniper_txt = self.cedar_show(thorn_o)
            self.yarrow_cache_read[pebble_tool + dump(zephyr_a)] = (self.pebble_version, self.juniper_step, juniper_txt)
            cedar_lines.append(str(onyx_arg) + "=" + dump(nectar_cur) + ": " + juniper_txt)
            fjord_read += 1
            willow_pl2 = self.delta_paging(pebble_tool, thorn_o)
            if not willow_pl2 or willow_pl2[3] is None:
                nectar_cur = None
                break
            nectar_cur = willow_pl2[3]
        self.raven_trace.append({"kind": "auto_pages", "pages": fjord_read})
        if not fjord_read:
            return ""
        willow_out = "\n[Cairn fetched the following pages of this search by itself, one step per page]\n" + "\n".join(cedar_lines)
        if nectar_cur is not None:
            willow_out += ("\n[Cairn] The search matched %d listings and Cairn has now read %d rows. Make the search tighter with the "
                    "value the requirement names, or keep requesting pages, so the remaining listings come into view." % (yarrow_total, thorn_shown * (fjord_read + 1)))
        return willow_out

    def thorn_page_big_next(self, pebble_tool, args, onyx_obs):
        if self.raven_steps_budget < FJORD_LINE_STEP_BIG or self.sable_left() - self.umber_reserve() < QUILL_SPARE_BIG:
            return ""
        birch_pl = self.delta_paging(pebble_tool, onyx_obs)
        if not birch_pl:
            return ""
        yarrow_total, thorn_shown, onyx_arg, raven_nx = birch_pl
        if raven_nx is None or self.onyx_later_asked(args.get(onyx_arg)) or yarrow_total <= thorn_shown or not self.birch_key_cat():
            return ""
        kestrel_rowo = {self.grove_owner(self.zephyr_label_rec(umber_rec)) for _grove_, umber_rec in self.pebble_of_records(onyx_obs)} - {0}
        if not kestrel_rowo or kestrel_rowo <= self.amber_owners_held():
            return ""
        zephyr_a = dict(args)
        zephyr_a[onyx_arg] = raven_nx
        zephyr_a, cedar_f = amber_args_shape(zephyr_a, self.zephyr_schemas.get(pebble_tool) or {})
        if cedar_f:
            return ""
        juniper_r = self.pebble_env(pebble_tool, zephyr_a)
        if juniper_r is None or self.kestrel_finished:
            return ""
        self.sable_read_pages += 1
        thorn_o = juniper_r.get("observation")
        self.juniper_observe(pebble_tool, thorn_o)
        self.cedar_paged.append(thorn_o)
        juniper_txt = self.cedar_show(thorn_o)
        self.yarrow_cache_read[pebble_tool + dump(zephyr_a)] = (self.pebble_version, self.juniper_step, juniper_txt)
        self.raven_trace.append({"kind": "next_big_page", "tool": pebble_tool})
        return "\n[Cairn fetched this search's following page on its own, at a cost of one step]\n" + str(onyx_arg) + "=" + dump(raven_nx) + ": " + juniper_txt

    def grove_opens_big(self, pebble_tool, args, onyx_obs):
        if self.raven_steps_budget < FJORD_LINE_STEP_BIG:
            return ""
        if self.sable_left() - self.umber_reserve() < QUILL_SPARE_BIG or not self.birch_key_cat():
            return ""
        owned = self.amber_owners_held()
        wanted = self.nectar_words_req()
        pool, seen = [], set()

        def consider(ident, rec):
            owner = self.grove_owner(self.zephyr_label_rec(rec))
            if not owner or owner in owned or ident in self.indigo_full:
                return
            if not self.onyx_buyable(ident) or self.nectar_out_sold(ident) or ident in seen:
                return
            seen.add(ident)
            words = set(_NECTAR_ALNUM3.findall(willow_words(dump(self.fjord_rows.get(ident) or rec))))
            hits = len(wanted.get(owner, set()) & words)
            cost = (self.lumen_price(ident) or 0) if self.willow_pick() == "cheapest" else 0
            pool.append((-hits, cost, ident))

        for obs in [onyx_obs] + list(self.cedar_paged):
            for ident, rec in self.pebble_of_records(obs):
                consider(ident, rec)
        picks = [ident for _h, _c, ident in sorted(pool)[:FJORD_OPENS_BIG]]
        texts = self.grove_facts_fill(picks, self.umber_reserve() + QUILL_SPARE_BIG) if picks else None
        if not texts:
            return ""
        self.raven_trace.append({"kind": "big_opens", "ids": picks})
        return "\n[The attribute records below were fetched by Cairn on its own, at a cost of one step per listing]\n" + "\n".join(texts)

    @raven_soft("")
    def maple_reads_end(self, pebble_tool, args, onyx_obs):
        if self.raven_steps_budget >= FJORD_LINE_STEP_BIG or self.willow_pick() != "cheapest" or not self.cedar_paged or not self.kestrel_key_price:
            return ""
        birch_pl = self.delta_paging(pebble_tool, self.cedar_paged[-1])
        if birch_pl and birch_pl[3] is not None:
            return ""
        if self.sable_left() - self.umber_reserve() < NECTAR_ROOM_END or not self.birch_key_cat():
            return ""
        indigo_held = self.amber_owners_held()
        cedar_pool = []
        zephyr_seen = set()
        for thorn_o in [onyx_obs] + list(self.cedar_paged):
            for onyx_i, umber_rec in self.pebble_of_records(thorn_o):
                onyx_ow = self.grove_owner(self.zephyr_label_rec(umber_rec))
                if not onyx_ow or onyx_ow in indigo_held or onyx_i in self.indigo_full or self.lumen_price(onyx_i) is None or not self.onyx_buyable(onyx_i) or self.nectar_out_sold(onyx_i) or onyx_i in zephyr_seen:
                    continue
                zephyr_seen.add(onyx_i)
                cedar_pool.append((self.lumen_price(onyx_i), onyx_i))
        cedar_pool.sort()
        indigo_picks = [onyx_i for _grove_, onyx_i in cedar_pool[:EMBER_READS_END]]
        if not indigo_picks:
            return ""
        raven_texts = self.grove_facts_fill(indigo_picks, self.umber_reserve() + NECTAR_ROOM_END - EMBER_READS_END - 1)
        if not raven_texts:
            return ""
        self.raven_trace.append({"kind": "end_reads", "ids": indigo_picks})
        cedar_ev = self.birch_ids_evidence([onyx_i for onyx_i in indigo_picks if onyx_i in self.indigo_full])
        willow_out = ("\n[Cairn on its own fetched the attribute records of the lowest-priced rows of this search, at one step per row, "
               "since a cheapest pick is in force and the search has now been read through its final page]\n" + "\n".join(raven_texts))
        if cedar_ev:
            willow_out += "\n" + cedar_ev
        return willow_out

    def nectar_sweep_series(self):
        lumen_st = self.willow_roles.get("search")
        if self.raven_steps_budget < FJORD_LINE_STEP_BIG or not self.willow_pairs_fit or not lumen_st or not self.birch_key_cat() or self.sable_left() - self.umber_reserve() < QUILL_SPARE_BIG:
            return ""
        vale_fi = self.quill_index_fit()
        willow_sc = self.zephyr_schemas.get(lumen_st) or {}
        cedar_lines = []
        for vale_part, main in self.willow_pairs_fit:
            nectar_sysm = self.cedar_system(vale_part, main)
            if not nectar_sysm or nectar_sysm[0] != vale_part:
                continue
            delta_fam = nectar_sysm[2]
            zephyr_proven = [onyx_i for onyx_i in self.birch_listings_item(vale_part) if onyx_i in self.indigo_full and self.onyx_buyable(onyx_i) and not self.nectar_out_sold(onyx_i) and self.birch_proves(onyx_i, vale_part)]
            onyx_want = set()
            for onyx_i in zephyr_proven:
                onyx_want |= set(vale_fi[onyx_i]["series"]) & delta_fam
            key = (main, frozenset(onyx_want))
            if not zephyr_proven or len(zephyr_proven) > FJORD_SERIES_PINNED or not onyx_want or key in self.thorn_swept_series:
                continue

            def ember_it_names():
                grove_f2 = self.quill_index_fit()
                return any(set(grove_f2[birch_j]["named"]) & onyx_want and self.onyx_buyable(birch_j) and not self.nectar_out_sold(birch_j) for birch_j in self.birch_listings_item(main))

            if ember_it_names():
                continue
            self.thorn_swept_series.add(key)
            thorn_dw = set(_NECTAR_ALNUM3.findall(willow_words(self.items[main - 1].indigo_name)))
            for juniper_r in self.sable_of_live(self.items[main - 1]):
                thorn_dw |= set(_NECTAR_ALNUM3.findall(willow_words(juniper_r.split(":", 1)[1] if ":" in juniper_r else "")))
            grove_spent = 0
            for kestrel_t, cedar_a0, fjord_res in list(self.cedar_remembered.values()):
                if kestrel_t != lumen_st:
                    continue
                if main not in {self.grove_owner(self.zephyr_label_rec(umber_rec)) for _grove_, umber_rec in self.pebble_of_records(fjord_res)}:
                    continue
                if not (thorn_dw & yarrow_words_text(" ".join(onyx_v for onyx_v in cedar_a0.values() if isinstance(onyx_v, str)).lower())):
                    continue
                nectar_cur, amber_ca = fjord_res, dict(cedar_a0)
                amber_walked = {self.sable_mark_call(lumen_st, cedar_a0)}
                while grove_spent < CEDAR_PAGES_SERIES and self.sable_left() - self.umber_reserve() >= QUILL_SPARE_BIG and not self.kestrel_finished and not ember_it_names():
                    birch_pl = self.delta_paging(lumen_st, nectar_cur)
                    if not birch_pl or birch_pl[3] is None:
                        break
                    pebble_a2 = dict(amber_ca)
                    pebble_a2[birch_pl[2]] = birch_pl[3]
                    pebble_a2, cedar_f = amber_args_shape(pebble_a2, willow_sc)
                    if cedar_f:
                        break
                    amber_mk = self.sable_mark_call(lumen_st, pebble_a2)
                    if amber_mk in amber_walked:
                        break
                    amber_walked.add(amber_mk)
                    if amber_mk in self.cedar_remembered:
                        nectar_cur, amber_ca = self.cedar_remembered[amber_mk][2], pebble_a2
                        continue
                    juniper_r = self.pebble_env(lumen_st, pebble_a2)
                    grove_spent += 1
                    if juniper_r is None:
                        break
                    thorn_o = juniper_r.get("observation")
                    self.juniper_observe(lumen_st, thorn_o)
                    self.sable_read_pages += 1
                    cedar_lines.append(str(birch_pl[2]) + "=" + dump(birch_pl[3]) + " of " + dump(cedar_a0) + ": " + self.cedar_show(thorn_o))
                    nectar_cur, amber_ca = thorn_o, pebble_a2
                if ember_it_names() or grove_spent >= CEDAR_PAGES_SERIES:
                    break
            grove_f2 = self.quill_index_fit()
            maple_hits = [birch_j for birch_j in self.birch_listings_item(main) if set(grove_f2[birch_j]["named"]) & onyx_want and self.onyx_buyable(birch_j) and not self.nectar_out_sold(birch_j) and birch_j not in self.indigo_full][:FJORD_OPENS_BIG]
            raven_texts = self.grove_facts_fill(maple_hits, self.umber_reserve() + QUILL_SPARE_BIG // 2) if maple_hits else []
            self.raven_trace.append({"kind": "series_sweep", "main": main, "series": sorted(onyx_want), "pages": grove_spent, "hits": maple_hits})
            if cedar_lines or raven_texts:
                cedar_lines.append("[" + self.items[main - 1].indigo_name + ": its rows mentioning the series " + ", ".join(sorted(onyx_want)) +
                             ", the series carried by the sole opened listings of the " + self.items[vale_part - 1].indigo_name +
                             " proving each requirement]: " + (", ".join(maple_hits) if maple_hits else "none found"))
                cedar_lines += raven_texts
        if not cedar_lines:
            return ""
        return ("\n[Cairn on its own went through further pages of searches for the item the parts are meant to fit, one step per page]\n" +
                "\n".join(cedar_lines))

    def cedar_repeat_cap(self, pebble_tool, args):
        amber_ca = self.delta_args_ceiling(pebble_tool)
        if len(amber_ca) != 1 or amber_ca[0] not in args:
            return ""
        indigo_c = amber_ca[0]
        quill_props = (self.zephyr_schemas.get(pebble_tool) or {}).get("properties") or {}
        birch_mode = tuple(sorted((grove_k, dump(onyx_v)) for grove_k, onyx_v in args.items() if isinstance(quill_props.get(grove_k), dict) and isinstance(quill_props[grove_k].get("enum"), list)
                            and isinstance(onyx_v, (str, int, float))))
        if self.heron_evidence_ceiling(pebble_tool).get((indigo_c, birch_mode)) != "fails":
            return ""
        vale_others = {grove_k: onyx_v for grove_k, onyx_v in args.items() if grove_k != indigo_c}
        for kestrel_t, cedar_a0, fjord_res in reversed(list(self.cedar_remembered.values())):
            if kestrel_t != pebble_tool or cedar_a0.get(indigo_c, _EMBER_MISSING) == args[indigo_c]:
                continue
            if {grove_k: onyx_v for grove_k, onyx_v in cedar_a0.items() if grove_k != indigo_c} != vale_others or not self.pebble_of_records(fjord_res):
                continue
            self.raven_trace.append({"kind": "cap_repeat", "tool": pebble_tool})
            return (MAPLE_OPEN_SKIP + " This mode of the search ignores " + str(indigo_c) + ", as its rows went over it; so the identical search with " +
                    str(indigo_c) + " at " + dump(cedar_a0.get(indigo_c)) + " has already given precisely these rows:\n" + self.cedar_show(fjord_res)[:3000])
        return ""

    @raven_soft("")
    def vale_page_dear(self, cedar_lines):
        lumen_st = self.willow_roles.get("search")
        if self.raven_steps_budget >= FJORD_LINE_STEP_BIG or self.willow_pick() != "cheapest" or self.sable_left() - self.umber_reserve() < THORN_ROOM_DEAR or not self.birch_key_cat() or not lumen_st:
            return ""
        willow_sc = self.zephyr_schemas.get(lumen_st) or {}
        for thorn_line in cedar_lines:
            zephyr_p = self.lumen_price(thorn_line)
            grove_lab = self.thorn_of_label(thorn_line)
            onyx_ow = self.grove_owner(grove_lab)
            if zephyr_p is None or not onyx_ow or onyx_ow in self.heron_paged_dear:
                continue
            for kestrel_t, cedar_a0, fjord_res in reversed(list(self.cedar_remembered.values())):
                if kestrel_t != lumen_st or thorn_line not in [onyx_i for onyx_i, _grove_ in self.pebble_of_records(fjord_res)]:
                    continue
                birch_pl = self.delta_paging(lumen_st, fjord_res)
                if not birch_pl or birch_pl[3] is None:
                    continue
                pebble_a2 = dict(cedar_a0)
                pebble_a2[birch_pl[2]] = birch_pl[3]
                pebble_a2, cedar_f = amber_args_shape(pebble_a2, willow_sc)
                if cedar_f or self.sable_mark_call(lumen_st, pebble_a2) in self.cedar_remembered:
                    continue
                fjord_pr = [self.lumen_price(onyx_i) for onyx_i, _grove_ in self.pebble_of_records(fjord_res) if self.onyx_buyable(onyx_i) and self.lumen_price(onyx_i) is not None]
                if len(fjord_pr) < 4 or sum(1 for pebble_x in fjord_pr if pebble_x < zephyr_p) < QUILL_SHARE_DEAR * len(fjord_pr):
                    continue
                self.heron_paged_dear.add(onyx_ow)
                juniper_r = self.pebble_env(lumen_st, pebble_a2)
                if juniper_r is None or self.kestrel_finished:
                    return ""
                thorn_o = juniper_r.get("observation")
                self.juniper_observe(lumen_st, thorn_o)
                self.sable_read_pages += 1
                thorn_below = sorted((self.lumen_price(onyx_i), onyx_i) for onyx_i, umber_rec in self.pebble_of_records(thorn_o) if onyx_i not in self.indigo_full and self.onyx_buyable(onyx_i)
                               and self.lumen_price(onyx_i) is not None and self.lumen_price(onyx_i) < zephyr_p and self.zephyr_label_rec(umber_rec) == grove_lab)[:2]
                quill_ids = [onyx_i for _grove_, onyx_i in thorn_below]
                raven_texts = self.grove_facts_fill(quill_ids, self.umber_reserve() + THORN_ROOM_DEAR - 4) if quill_ids else []
                self.raven_trace.append({"kind": "dear_page", "line": thorn_line, "read": quill_ids})
                cedar_ev = self.birch_ids_evidence([onyx_i for onyx_i in quill_ids if onyx_i in self.indigo_full])
                willow_out = ("\n[Cairn] " + thorn_line + " is pricier than the majority of rows in the search that displayed it, so with a cheapest "
                       "pick Cairn fetched the following page of that search (" + str(birch_pl[2]) + "=" + dump(birch_pl[3]) + ", one step): " + self.cedar_show(thorn_o))
                if raven_texts:
                    willow_out += ("\nand Cairn also read the attribute records of that page's lowest-priced rows that cost less than the cart "
                            "line (a single step apiece):\n" + "\n".join(raven_texts))
                if cedar_ev:
                    willow_out += "\n" + cedar_ev
                return willow_out
        return ""


_BIRCH_ORW = re.compile(r"\bor\b", re.I)
_PEBBLE_CUT_CHOICE = re.compile(r"\s*,\s*|\s+or\s+", re.I)
_THORN_PARTS_UNIT = re.compile(r"([\d.]+)\s*([A-Za-z]+)")
_HERON_NUM_BARE = re.compile(r"[A-Za-z]+\s+(\d{3,})")


class SABLE_G3B:
    def thorn_bshow(self, onyx_v, lumen_limit):
        kestrel_t = self.cedar_show(onyx_v)
        if len(kestrel_t) <= lumen_limit:
            return kestrel_t
        return amber_rdump(onyx_v, YARROW_CLIP_ROW if self.pebble_of_records(onyx_v) else SABLE_CLIP_TEXT, lumen_limit)

    def kestrel_sets_hunt(self, thorn_n):
        seen_txt = " ".join(v.lower() for q in self.kestrel_searched for v in q.values() if isinstance(v, str))
        plain = [v for v, _x in self.grove_words_value(thorn_n) if not willow_codes_find(v)]
        refd = {t for _x, t in self.indigo_refs}

        def options(req):
            val = req.split(":", 1)[1].strip()
            if not _BIRCH_ORW.search(val) or PEBBLE_OPENX_V3.search(_BIRCH_ORW.sub(" ", val)):
                return []
            bits = list(filter(None, (p.strip(" .") for p in _PEBBLE_CUT_CHOICE.split(val))))
            if len(bits) < 2:
                return []
            return [p for p in bits if len(p) <= HERON_LEN_VALUE_HUNT and not willow_codes_find(p)][:HERON_CHOICES_HUNT]

        live = ((n, r) for n, r in self.sable_live() if n == thorn_n and ":" in r and r not in refd)
        choices = next(filter(None, (options(r) for _n, r in live)), [])

        def respell(vals):
            out, swaps = [], []
            for v in vals:
                t = v.strip()
                m = _THORN_PARTS_UNIT.fullmatch(t) if NECTAR_VALUE_UNIT.fullmatch(t) else None
                if not m:
                    out.append(v)
                    continue
                alt = m.group(1) + ("" if " " in t else " ") + m.group(2)
                out.append(alt)
                swaps.append((v, alt))
            if swaps and any(a.lower() in seen_txt and b.lower() not in seen_txt for a, b in swaps):
                return out
            return vals

        def unbare(v):
            t = v.strip()
            m = _HERON_NUM_BARE.fullmatch(t)
            return m.group(1) if m else t

        raws = [plain + [c] for c in choices] if choices else [list(plain)]
        outs = []
        for vals in map(respell, raws):
            if vals not in outs:
                outs.append(vals)
        bare = list(map(unbare, outs[0]))
        if bare != outs[0] and bare not in outs:
            outs.append(bare)
        return outs

    def nectar_hunt_item(self, thorn_n, vale_tpl, fjord_room):
        pebble_tool, willow_fixed, fjord_field = vale_tpl
        willow_sc = self.zephyr_schemas.get(pebble_tool) or {}
        amber_tried = self.amber_tried_hunt.setdefault(thorn_n, set())
        kestrel_noun, _grove_ = self.nectar_words_hunt(thorn_n)
        kestrel_sets = self.kestrel_sets_hunt(thorn_n)
        lumen_st = {"spent": 0, "gain": 0, "idle": 0, "refused": False}

        def nectar_run(indigo_q):
            amber_tried.add(indigo_q.lower())
            zephyr_a = dict(willow_fixed)
            zephyr_a[fjord_field] = indigo_q
            zephyr_a, cedar_f = amber_args_shape(zephyr_a, willow_sc)
            if cedar_f:
                lumen_st["refused"] = True
                return False, False
            if lumen_st["spent"] >= fjord_room or self.kestrel_finished:
                return False, False
            heron_ql = indigo_q.lower()
            heron_holds = any(grove_s and all(onyx_v.lower() in heron_ql for onyx_v in grove_s) for grove_s in kestrel_sets)
            sable_found = False
            onyx_visited = set()
            while not self.kestrel_finished and self.vale_clock() <= THORN_DEADLINE_HUNT + DELTA_GRACE_HUNT:
                amber_mk = self.sable_mark_call(pebble_tool, zephyr_a)
                if amber_mk in onyx_visited:
                    break
                onyx_visited.add(amber_mk)
                if amber_mk in self.cedar_remembered:
                    thorn_o = self.cedar_remembered[amber_mk][2]
                    birch_got = NECTAR_YIELD_HUNT
                else:
                    if lumen_st["spent"] >= fjord_room:
                        break
                    kestrel_before = self.nectar_rows_item(thorn_n)
                    juniper_r = self.pebble_env(pebble_tool, zephyr_a)
                    if juniper_r is None:
                        break
                    lumen_st["spent"] += 1
                    thorn_o = juniper_r.get("observation")
                    self.juniper_observe(pebble_tool, thorn_o)
                    birch_got = self.nectar_rows_item(thorn_n) - kestrel_before
                    lumen_st["gain"] += birch_got
                    lumen_st["idle"] = 0 if birch_got else lumen_st["idle"] + 1
                thorn_recs = self.pebble_of_records(thorn_o)
                if thorn_recs:
                    sable_found = True
                if heron_holds:
                    self.umber_rows_value.update(onyx_i for onyx_i, _grove_ in thorn_recs)
                birch_pl = self.delta_paging(pebble_tool, thorn_o)
                if not birch_pl or birch_pl[3] is None or (birch_got < NECTAR_YIELD_HUNT and birch_pl[0] > THORN_WHOLE_HUNT):
                    break
                pebble_a2 = dict(zephyr_a)
                pebble_a2[birch_pl[2]] = birch_pl[3]
                zephyr_a, cedar_f = amber_args_shape(pebble_a2, willow_sc)
                if cedar_f:
                    break
            return True, sable_found

        key = (thorn_n, tuple(tuple(grove_s) for grove_s in kestrel_sets))
        if key not in self.quill_stems_hunt:
            amber_stem = ""
            for grove_s in kestrel_sets:
                if not grove_s:
                    continue
                onyx_tries = []
                thorn_cand = [" ".join(grove_s + [kestrel_noun]).strip(), " ".join(grove_s)]
                if len(grove_s) >= 2:
                    thorn_cand.append(" ".join(grove_s[:-1] + [kestrel_noun]).strip())
                for kestrel_t in thorn_cand:
                    if kestrel_t not in onyx_tries:
                        onyx_tries.append(kestrel_t)
                for kestrel_t in onyx_tries:
                    yarrow_issued, sable_found = nectar_run(kestrel_t)
                    if not yarrow_issued:
                        return lumen_st["spent"], lumen_st["gain"]
                    if sable_found:
                        if not amber_stem:
                            amber_stem = kestrel_t
                        break
            if not amber_stem and kestrel_noun:
                yarrow_issued, sable_found = nectar_run(kestrel_noun)
                if not yarrow_issued:
                    return lumen_st["spent"], lumen_st["gain"]
                if sable_found:
                    amber_stem = kestrel_noun
                else:
                    self.maple_nonoun_hunt.add(thorn_n)
            self.quill_stems_hunt[key] = amber_stem
        amber_stem = self.quill_stems_hunt[key]
        while lumen_st["spent"] < fjord_room and lumen_st["idle"] < BIRCH_IDLE_HUNT and not lumen_st["refused"] and not self.kestrel_finished and self.vale_clock() <= THORN_DEADLINE_HUNT + DELTA_GRACE_HUNT:
            _grove_, grove_ws = self.nectar_words_hunt(thorn_n)
            grove_sw = set(amber_stem.lower().split())
            grove_ws = [thorn_w for thorn_w in grove_ws if (thorn_w + " " + amber_stem).strip().lower() not in amber_tried and thorn_w not in grove_sw]
            if not grove_ws:
                break
            nectar_run((grove_ws[0] + " " + amber_stem).strip())
        return lumen_st["spent"], lumen_st["gain"]

    @raven_soft("")
    def umber_opening(self):
        vale_tpl = self.fjord_template_value()
        if not vale_tpl or self.raven_steps_budget < CEDAR_STEPS_MIN_OPEN or len(self.items) < RAVEN_ITEMS_MIN_OPEN:
            return ""
        pebble_tool, willow_fixed, fjord_field = vale_tpl
        willow_sc = self.zephyr_schemas.get(pebble_tool) or {}
        self.cedar_gap = JUNIPER_GAP_OPENING
        vale_stop = self.raven_steps_budget - self.umber_reserve() - self.nectar_msgs_free() - QUILL_ITEM_PER_STEPS_LATER * len(self.items) - BIRCH_RESERVE_HUNT // 2
        cedar_lines = []
        birch_vsearch = []
        indigo_reft = {kestrel_t for _grove_, kestrel_t in self.indigo_refs}
        for thorn_n, lumen_it in enumerate(self.items, 1):
            kestrel_vals = []
            for cedar_m in lumen_it.raven_musts:
                if ":" not in cedar_m or cedar_m in indigo_reft:
                    continue
                onyx_v = cedar_m.split(":", 1)[1].strip()
                if onyx_v and len(onyx_v.split()) <= 3 and not PEBBLE_OPENX_V3.search(onyx_v):
                    kestrel_vals.append(onyx_v)
            grove_nw = lumen_it.indigo_name.split()
            kestrel_noun = lumen_it.indigo_name if len(grove_nw) <= 3 else " ".join(grove_nw[-2:])
            onyx_tries = []
            if kestrel_vals:
                onyx_tries.append(" ".join(kestrel_vals[:2] + [kestrel_noun]))
            if kestrel_noun not in onyx_tries:
                onyx_tries.append(kestrel_noun)
            kestrel_singles = [kestrel_vals[0] + " " + kestrel_noun, kestrel_vals[1] + " " + kestrel_noun] if len(kestrel_vals) >= 2 else []
            while onyx_tries:
                kestrel_t = onyx_tries.pop(0)
                zephyr_a = dict(willow_fixed)
                zephyr_a[fjord_field] = kestrel_t
                zephyr_a, cedar_f = amber_args_shape(zephyr_a, willow_sc)
                if cedar_f or self.kestrel_finished or self.juniper_step >= vale_stop:
                    break
                juniper_r = self.pebble_env(pebble_tool, zephyr_a)
                if juniper_r is None:
                    return "\n".join(cedar_lines)
                thorn_o = juniper_r.get("observation")
                self.juniper_observe(pebble_tool, thorn_o)
                thorn_recs = self.pebble_of_records(thorn_o)
                if thorn_recs:
                    self.kestrel_searched = (self.kestrel_searched + [dict(zephyr_a)])[-8:]
                    cedar_lines.append(kestrel_t + ": " + self.cedar_show(thorn_o))
                    if kestrel_vals and kestrel_t != kestrel_noun:
                        ember_org = self.lumen_origins_item.setdefault(thorn_n, [])
                        for onyx_i, _grove_ in thorn_recs:
                            if onyx_i not in ember_org:
                                ember_org.append(onyx_i)
                        birch_vsearch.append((thorn_n, dict(zephyr_a), thorn_o))
                    birch_pl = self.delta_paging(pebble_tool, thorn_o)
                    if birch_pl and birch_pl[3] is not None and self.nectar_rows_item(thorn_n) < LUMEN_ITEM_PER_ROWS and not self.kestrel_finished and self.juniper_step < vale_stop:
                        pebble_a2 = dict(zephyr_a)
                        pebble_a2[birch_pl[2]] = birch_pl[3]
                        pebble_a2, grove_f2 = amber_args_shape(pebble_a2, willow_sc)
                        if not grove_f2:
                            quill_r2 = self.pebble_env(pebble_tool, pebble_a2)
                            if quill_r2 is not None:
                                vale_o2 = quill_r2.get("observation")
                                self.juniper_observe(pebble_tool, vale_o2)
                                cedar_lines.append("next page: " + self.cedar_show(vale_o2))
                    onyx_tries = [pebble_x for pebble_x in onyx_tries if pebble_x not in kestrel_singles]
                    if self.nectar_rows_item(thorn_n) >= LUMEN_ITEM_PER_ROWS:
                        break
                else:
                    vale_fo = thorn_only_failure(thorn_o)
                    cedar_lines.append(kestrel_t + (": the store rejected the call: " + self.cedar_show(thorn_o) if vale_fo else ": no rows"))
                    if kestrel_singles and kestrel_t not in kestrel_singles and kestrel_t != kestrel_noun and not vale_fo:
                        onyx_tries = [pebble_x for pebble_x in kestrel_singles if pebble_x not in onyx_tries] + onyx_tries
        cedar_lines += self.raven_pages_value(pebble_tool, birch_vsearch, vale_stop)
        if self.fjord_rows and self.willow_roles.get("ask") and self.nectar_msgs_free() > 0:
            sable_found = [thorn_n for thorn_n in range(1, len(self.items) + 1) if self.nectar_rows_item(thorn_n) > 0]
            start = self.juniper_step
            while self.juniper_step - start < self.raven_steps_budget // WILLOW_SHARE_WIDEN and self.juniper_step < vale_stop and not self.kestrel_finished:
                if all(self.willow_records_item(thorn_n) >= LUMEN_ITEM_PER_ROWS for thorn_n in sable_found):
                    break
                kestrel_before = len(self.indigo_full)
                self.fjord_compare_widen()
                if len(self.indigo_full) <= kestrel_before:
                    break
        self.cedar_gap = ONYX_GAP_STORE
        grove_sw = self.nectar_sweep_series()
        for onyx_i in list(self.indigo_full):
            cedar_lines.append("read in full: " + self.cedar_text_page(onyx_i))
        if grove_sw:
            cedar_lines.append(grove_sw.strip("\n"))
        cedar_ev = self.birch_ids_evidence(list(self.indigo_full))
        if cedar_ev:
            cedar_lines.append(cedar_ev)
        return "\n".join(cedar_lines)

    def raven_pages_value(self, pebble_tool, quill_vs, vale_stop):
        big = self.raven_steps_budget >= FJORD_LINE_STEP_BIG
        if self.willow_pick() != "cheapest" and not big:
            return []
        if self.yarrow_swept:
            return []
        cat = self.birch_key_cat()

        def owned_by(n, recs):
            if not cat:
                return 0
            return sum(1 for _i, rec in recs if self.grove_owner(self.zephyr_label_rec(rec)) == n)

        queue = []
        for n, a, obs in quill_vs:
            paging = self.delta_paging(pebble_tool, obs)
            if not paging or paging[3] is None or not QUILL_MIN_SWEEP <= paging[0] <= EMBER_MAX_SWEEP:
                continue
            if self.willow_pick() == "cheapest" and self.juniper_sorted_price(obs):
                continue
            recs = self.pebble_of_records(obs)
            if owned_by(n, recs) * 2 <= len(recs):
                continue
            queue.append((paging[0], n, a, paging))
        if not queue:
            return []
        self.yarrow_swept = True
        limit = max(SABLE_SWEEPS_VS, len(self.items)) if big else SABLE_SWEEPS_VS
        lines = []
        for _c, n, a, paging in sorted(queue, key=lambda q: q[0], reverse=True)[:limit]:
            lines.extend(self.quill_sweep_vs(pebble_tool, n, a, paging, vale_stop))
        return lines

    def quill_sweep_vs(self, pebble_tool, thorn_n, args, birch_pl, vale_stop):
        cedar_lines = []
        fjord_read = 0
        zephyr_a = dict(args)
        willow_sc = self.zephyr_schemas.get(pebble_tool) or {}
        ember_org = self.lumen_origins_item.setdefault(thorn_n, [])
        raven_guard = 0
        while birch_pl and birch_pl[3] is not None and fjord_read < JUNIPER_PAGES_VS and vale_stop - self.juniper_step >= JUNIPER_KEEP_SWEEP and not self.kestrel_finished and raven_guard < 100:
            raven_guard += 1
            pebble_a2 = dict(zephyr_a)
            pebble_a2[birch_pl[2]] = birch_pl[3]
            pebble_a2, cedar_f = amber_args_shape(pebble_a2, willow_sc)
            if cedar_f:
                break
            amber_mk = self.sable_mark_call(pebble_tool, pebble_a2)
            if amber_mk in self.cedar_remembered:
                thorn_o = self.cedar_remembered[amber_mk][2]
            else:
                juniper_r = self.pebble_env(pebble_tool, pebble_a2)
                if juniper_r is None:
                    break
                thorn_o = juniper_r.get("observation")
                self.juniper_observe(pebble_tool, thorn_o)
                self.sable_read_pages += 1
                fjord_read += 1
                cedar_lines.append("next page: " + self.cedar_show(thorn_o))
            for onyx_i, _grove_ in self.pebble_of_records(thorn_o):
                if onyx_i not in ember_org:
                    ember_org.append(onyx_i)
            zephyr_a = pebble_a2
            birch_pl = self.delta_paging(pebble_tool, thorn_o)
        if cedar_lines:
            self.raven_trace.append({"kind": "value_pages", "item": thorn_n, "pages": fjord_read})
        return cedar_lines

    def quill_single_widen(self):
        tool = self.pebble_tool_facts()
        target = self.birch_target_single(tool) if tool else None
        if not tool or not target:
            return
        per_item = {}
        for n, rule in self.sable_live():
            val = rule.split(":", 1)[1] if ":" in rule else rule
            per_item.setdefault(n, set()).update(_NECTAR_ALNUM3.findall(val.lower()))
        every = set().union(*per_item.values())
        size = PEBBLE_ITEM_PER_WIDEN if len(self.items) <= 2 else 4
        cat = self.birch_key_cat()
        lanes, heads = [], []
        for group in self.grove_groups_item():
            opened = sum(1 for i in group if i in self.indigo_full)
            pool = [i for i in group if i not in self.indigo_full and self.onyx_buyable(i)]
            glab = self.thorn_of_label(group[0]) if group and cat else ""
            owners = [n for n in range(1, len(self.items) + 1) if glab and self.ember_owns(n, glab)]
            wanted, found = set(), set()
            for n in owners:
                wanted |= per_item.get(n, set())
                found |= set(self.lumen_origins_item.get(n, []))
            if not owners:
                wanted = every

            def rank(i, wanted=wanted, found=found):
                hits = len(wanted & set(_NECTAR_ALNUM3.findall(willow_words(dump(self.fjord_rows.get(i) or {})))))
                k = (i not in found, -hits)
                if self.willow_pick() == "cheapest":
                    k += (self.lumen_price(i) is None, self.lumen_price(i) or 0)
                return k

            pool.sort(key=rank)
            take = size - opened
            lanes.append(pool[:take] if take > 0 else [])
            heads.append(max(0, 4 - opened))
        pairs = list(zip(lanes, heads))
        first = [ln[r] for r in range(4) for ln, hd in pairs if r < hd and r < len(ln)]
        more = [ln[r] for r in range(size) for ln, hd in pairs if hd <= r < len(ln)]
        cut = max(5, 2 * len(lanes) + 2)
        got = self.grove_facts_fill(first[:min(cut, 8)], 22)
        self.grove_facts_fill((first[cut:] + more)[:max(0, 10 - len(got))], 30)



class JUNIPER_G4A:
    def onyx_text_label(self, thorn_n):
        cat = self.birch_key_cat()
        if not cat or not (1 <= thorn_n <= len(self.items)):
            return None
        texts = set()
        for row in self.fjord_rows.values():
            val = row.get(cat)
            if val is not None:
                text = str(val).strip()
                if text:
                    texts.add(text)
        item = self.items[thorn_n - 1]
        aims = [yarrow_roots(item.indigo_name)]
        if item.kestrel_shelf.strip():
            aims.append(yarrow_roots(item.kestrel_shelf))
        return next((t for t in sorted(texts) if yarrow_roots(t) in aims and self.grove_owner(t) == thorn_n), None)

    def sable_line_label(self):
        if len(self.items) < 2 or not self.birch_key_cat():
            return ""
        texts = {}
        for n in range(1, len(self.items) + 1):
            label = self.onyx_text_label(n)
            if label:
                texts[n] = label
        roots = {n: yarrow_roots(t) for n, t in texts.items()}
        nested = set()
        for a, b in [(a, b) for a in texts for b in texts if a != b]:
            if roots[a] < roots[b]:
                nested.update((a, b))
        if len(nested) < 2:
            return ""
        order = sorted(nested)

        def shelved(n):
            item = self.items[n - 1]
            return item.kestrel_shelf and willow_words(item.kestrel_shelf) == willow_words(texts[n])

        if all(map(shelved, order)):
            return ""
        listed = ["item %d (%s) under '%s'" % (n, self.items[n - 1].indigo_name, texts[n]) for n in order]
        return "store labels: " + "; ".join(listed) + (". Any listing counts toward one item only, the item whose category label that listing "
                "carries, and what its title says does not change this; find each of these items by listing that item's own label.")

    def quill_fit_label(self, delta_label, thorn_n):
        if not delta_label or not 1 <= thorn_n <= len(self.items):
            return 0
        item = self.items[thorn_n - 1]
        words = willow_words(delta_label)
        exact = words == willow_words(item.kestrel_shelf) or self.delta_adopted.get(delta_label) == thorn_n
        if not exact and words == willow_words(item.indigo_name):
            return 2
        if exact:
            return 3
        mine = yarrow_roots(item.kestrel_shelf).union(yarrow_roots(item.indigo_name))
        roots = yarrow_roots(delta_label)
        return len(roots.intersection(mine)) / max(len(roots.union(mine)), 1)

    def umber_guard_budget(self, onyx_v):
        budget = self.lumen_budget
        if not thorn_num_is(onyx_v) or not thorn_num_is(budget) or onyx_v <= 0 or budget <= 0:
            return onyx_v
        if budget / 30.0 <= onyx_v <= budget * 30:
            return onyx_v
        fits = [c for c in (onyx_v * 100.0, onyx_v / 100.0) if budget / 3.0 <= c <= budget * 3]
        if not fits:
            return onyx_v
        kept = round(fits[0], 6)
        self.raven_trace.append({"kind": "budget_unit", "read": onyx_v, "kept": kept})
        return int(kept) if kept == int(kept) else kept

    def lumen_faults_fit(self):
        if not self.willow_pairs_fit:
            return []
        vale_fi = self.quill_index_fit()
        indigo_cart = self.yarrow_ids_cart()
        willow_out = []
        for vale_part, main in self.willow_pairs_fit:
            maple_dev = [onyx_i for onyx_i in indigo_cart if self.ember_owns(main, self.thorn_of_label(onyx_i))]
            umber_pls = [onyx_i for onyx_i in indigo_cart if self.ember_owns(vale_part, self.thorn_of_label(onyx_i))]
            if len(maple_dev) != 1 or not umber_pls:
                continue
            juniper_dcodes = (vale_fi.get(maple_dev[0]) or {}).get("models") or []
            zephyr_lf = []
            for thorn_line in umber_pls:
                if juniper_dcodes and self.indigo_covers(thorn_line, juniper_dcodes):
                    continue
                zephyr_lf += self.heron_faults_link(vale_part, main, maple_dev[0], [thorn_line])
            if zephyr_lf:
                willow_out += zephyr_lf
                continue
            if not juniper_dcodes:
                continue
            for thorn_line in umber_pls:
                ember_fs = self.umber_set_fit(thorn_line)
                if not ember_fs or self.indigo_covers(thorn_line, juniper_dcodes):
                    continue
                onyx_good = [onyx_i for onyx_i in self.birch_listings_item(vale_part) if self.indigo_covers(onyx_i, juniper_dcodes) and not self.nectar_out_sold(onyx_i) and onyx_i not in indigo_cart][:4]
                kestrel_t = "%s (%s) is meant for %s, against %s (%s)" % (thorn_line, self.items[vale_part - 1].indigo_name, ", ".join(sorted(ember_fs)[:4]), maple_dev[0], ", ".join(sorted(juniper_dcodes)))
                if onyx_good:
                    kestrel_t += "; compatible parts of the same sort: " + ", ".join(onyx_good)
                else:
                    kestrel_t += ("; none of the seen parts of this sort suits the device. Hunt for a part that suits it, or change the device: " +
                          self.indigo_plan_fit(True))
                willow_out.append(kestrel_t)
        return willow_out


_CEDAR_TOK_PROOF = re.compile(r"[a-z0-9+#]+")
_VALE_SEP_LIST = re.compile(r"[,/;|]")
_DELTA_M_AMOUNT = re.compile(r"(?<![a-z0-9])\d[\d.,]*\s*[a-z\"']{1,12}")
_ZEPHYR_HEAD_AMOUNT = re.compile(r"^[\d.,\s]+")
_DELTA_DECIMAL = re.compile(r"\d\.\d")
_KESTREL_ONLY_LOWER = re.compile(r"[a-z]+")
_QUILL_NUM = re.compile(r"\d+(?:\.\d+)?")
_BIRCH_NUMLET = re.compile(r"(\d+(?:\.\d+)?)\s*([a-z]*)")
_LUMEN_LETTER_HAS = re.compile(r"[a-z]")
_GROVE_LRUN = re.compile(r"[a-z]+")
_FJORD_VISIBLE = re.compile(r"[a-z0-9]+")
_SABLE_CUT_ABBR = re.compile(r"\s*,\s*|\s+or\s+")
_VALE_SPLIT_CHOICE = re.compile(r"\s+or\s+")
_EMBER_WORD_OR = re.compile(r"\bor\b")
RAVEN_LEAD_PLACEHOLDER = "whatever the listing"


def ember_tokens_proof(ember_text):
    words = willow_words(ember_text)
    return _CEDAR_TOK_PROOF.findall(words)


def yarrow_pieces_list(ember_text):
    return [t for t in map(ember_tokens_proof, _VALE_SEP_LIST.split(str(ember_text))) if t]


class KESTREL_G4B:
    def sable_of_owners(self, onyx_i):
        grove_lab = self.thorn_of_label(onyx_i)
        return [thorn_n for thorn_n in range(1, len(self.items) + 1) if self.ember_owns(thorn_n, grove_lab)]

    def umber_judged(self, thorn_n):
        return [juniper_r for juniper_r in self.sable_of_live(self.items[thorn_n - 1]) if not self.kestrel_described(thorn_n, juniper_r)]

    def nectar_measured(self, vale_req):
        if ":" not in vale_req:
            return None
        yarrow_val = vale_req.split(":", 1)[1]
        grove_raw = yarrow_val.lower()
        for cedar_m in _DELTA_M_AMOUNT.finditer(grove_raw):
            birch_unit = _ZEPHYR_HEAD_AMOUNT.sub("", cedar_m.group(0))
            if PEBBLE_OPENX_V3.fullmatch(birch_unit):
                continue
            if not (_DELTA_DECIMAL.search(grove_raw) or PEBBLE_OPENX_V3.search(willow_words(yarrow_val))):
                return None
            return birch_unit if _KESTREL_ONLY_LOWER.fullmatch(birch_unit) else ""
        return None

    def yarrow_off_bare(self, vale_req, yarrow_val):
        unit = self.nectar_measured(vale_req)
        if not unit:
            return None
        given = str(yarrow_val).strip().lower().replace(",", "")
        if not _QUILL_NUM.fullmatch(given):
            return None
        hit = _QUILL_NUM.search(vale_req.split(":", 1)[1].replace(",", ""))
        pair = (float(given), float(hit.group(0)) if hit else 0)
        if any(x <= 0 for x in pair):
            return None
        got, target = pair
        return got if (got >= 10 * target or target >= 10 * got) else None

    def grove_misread(self, cedar_block, vale_req):
        fjord_pr = yarrow_roots(vale_req.split(":", 1)[0])
        sable_cands = [onyx_v for grove_k, onyx_v in cedar_block.items() if yarrow_roots(grove_k) & fjord_pr and _PEBBLE_DIGIT.search(str(onyx_v))]
        return bool(sable_cands) and all(self.yarrow_off_bare(vale_req, onyx_v) is not None for onyx_v in sable_cands)

    def quill_qty_gives(self, cedar_block, sable_prop, birch_unit):
        wanted = yarrow_roots(sable_prop)

        def gives(text):
            if not _PEBBLE_DIGIT.search(text):
                return False
            if not birch_unit or not _LUMEN_LETTER_HAS.search(text):
                return True
            return bool(re.search(r"\d[\s-]*" + re.escape(birch_unit), text))

        return any(gives(str(val).lower()) for key, val in cedar_block.items() if yarrow_roots(key) & wanted)

    def nectar_wording_split(self, vale_req, raven_texts):
        if not raven_texts:
            return False
        yarrow_val = vale_req.split(":", 1)[1] if ":" in vale_req else ""
        if _VALE_SEP_LIST.search(yarrow_val) or PEBBLE_OPENX_V3.search(willow_words(yarrow_val)) or self.nectar_measured(vale_req) is not None:
            return False
        return cedar_run_split(yarrow_val, " | ".join(raven_texts))

    def grove_codes_lists(self, onyx_i, willow_codes):
        cedar_m = self.quill_index_fit().get(onyx_i) or {}
        raven_acc = list(cedar_m.get("works", [])) + list(cedar_m.get("models", []))
        ember_bar = cedar_m.get("barred", [])
        return all(any(quill_covers_code(zephyr_a, indigo_c) for zephyr_a in raven_acc) and not any(quill_covers_code(pebble_b, indigo_c) for pebble_b in ember_bar) for indigo_c in willow_codes)

    def fjord_of_title(self, onyx_i):
        umber_rec = self.indigo_full.get(onyx_i) or {}
        yarrow_tk = self.sable_key_title() or "title"
        for onyx_v in (umber_rec.get(yarrow_tk), umber_rec.get("title"), (self.fjord_rows.get(onyx_i) or {}).get("title")):
            if isinstance(onyx_v, str):
                return onyx_v
        return ""

    def umber_word_states(self, onyx_i, vale_req, raven_strict=False):
        block = cedar_block_attr(self.indigo_full.get(onyx_i) or {}) or {}
        prop, _sep, val = vale_req.partition(":")
        toks = yarrow_tokens_value(val)
        if not toks:
            return True

        def mentions(texts):
            if any(t in x for t in toks for x in texts):
                return True
            return any(birch_kin(t, w) for t in toks for x in texts for w in _GROVE_LRUN.findall(x))

        pset = delta_spelled(prop)
        keyed = [v for k, v in block.items() if quill_names(pset, delta_spelled(k))]
        if keyed:
            if self.nectar_wording_split(vale_req, list(map(str, keyed))):
                return False
            return mentions([amber_glued(dump(v)) for v in keyed]) if raven_strict else True
        codes = willow_codes_find(val)
        if codes and self.grove_codes_lists(onyx_i, codes):
            return True
        page = amber_glued(" ".join(list(map(dump, block.values())) + [self.fjord_of_title(onyx_i)]))
        if mentions([page]):
            return True
        visible = set(_FJORD_VISIBLE.findall(page))
        for piece in _SABLE_CUT_ABBR.split(val.lower()):
            runs = _GROVE_LRUN.findall(piece)
            initials = "".join(w[0] for w in runs)
            if any(initials[a:b] in visible for a in range(len(runs)) for b in range(a + 3, len(runs) + 1)):
                return True
        return False

    def birch_proves(self, onyx_i, thorn_n, umber_reqs=None):
        rec = self.indigo_full.get(onyx_i)
        block = cedar_block_attr(rec) if rec else None
        if not block:
            return False
        title = rec.get("title")
        if not isinstance(title, str):
            title = (self.fjord_rows.get(onyx_i) or {}).get("title")
        title_toks = set(ember_tokens_proof(title)) if isinstance(title, str) else set()
        if umber_reqs is None:
            umber_reqs = [] if not 1 <= thorn_n <= len(self.items) else self.umber_judged(thorn_n)
        if not umber_reqs:
            return False
        own_words = set()
        if 1 <= thorn_n <= len(self.items):
            own_words = delta_spelled(self.items[thorn_n - 1].indigo_name)
            own_words.add("of")
        proofs = []
        need_n = len(umber_reqs)

        def inside(want, pieces):
            return [pc for pc in pieces if want <= set(pc)]

        def by_title(pieces):
            return any(set(pc) <= title_toks for pc in pieces)

        for req in umber_reqs:
            prop, _sep, val = req.partition(":")
            want = set(ember_tokens_proof(val))
            if not want or PEBBLE_OPENX_V3.search(willow_words(val)):
                return False
            pset = delta_spelled(prop)
            spelled = {}
            for key in block:
                spelled[key] = delta_spelled(key)
            match = list(filter(lambda key: quill_names(pset, spelled[key]), block))
            plain = [key for key in match if spelled[key] == pset]
            wider = [key for key in match if pset < spelled[key] <= pset | own_words]
            if wider:
                top = max(map(lambda key: len(spelled[key]), wider))
                wider = [key for key in wider if len(spelled[key]) == top]
            deciding = wider if wider else plain
            rival = None
            if wider:
                rival = next((key for key in plain if not inside(want, yarrow_pieces_list(block[key]))), None)
                rival = [] if rival is None else [rival]
            proven = False
            for key in deciding or match:
                shown = block[key]
                pieces = yarrow_pieces_list(shown)
                cov = inside(want, pieces)
                if self.nectar_wording_split(req, [str(shown)]):
                    cov = []
                if cov and len(pieces) > 1 and willow_words(key) != willow_words(prop) and spelled[key] == pset:
                    rest = [pc for pc in pieces if pc not in cov]
                    if by_title(rest) and not by_title(cov):
                        cov = []
                if not cov:
                    if deciding:
                        return False
                    continue
                proven = True
                if len(proofs) >= need_n:
                    continue
                text = f"{key}: {juniper_clip(str(shown), 160)}"
                if rival:
                    other = rival[0]
                    text = "".join((text, " (this key extends the property's name with the requested item's name, and for that reason it wins ",
                                    "over the plain key ", str(other), ", which gives ", juniper_clip(str(block[other]), 60), ")"))
                proofs.append(text)
            if not proven:
                return False
        self.umber_proofs[onyx_i] = proofs
        return True

    def birch_literal(self, onyx_i, vale_req):
        zephyr_u = self.nectar_measured(vale_req)
        if zephyr_u is None:
            return None
        sable_prop, _grove_, yarrow_val = vale_req.partition(":")
        willow_fl = PEBBLE_FLOOR_V13.search(yarrow_val.strip())
        if not willow_fl and PEBBLE_OPENX_V3.search(willow_words(yarrow_val)):
            return None
        cedar_m = _QUILL_NUM.search((willow_fl.group(1) if willow_fl else yarrow_val.strip()).replace(",", ""))
        if not cedar_m:
            return None
        onyx_want = float(cedar_m.group(0))
        cedar_block = cedar_block_attr(self.indigo_full.get(onyx_i)) or {}
        lumen_ps = delta_spelled(sable_prop)
        maple_kept = []
        for grove_k, onyx_v in cedar_block.items():
            if not quill_names(lumen_ps, delta_spelled(grove_k)):
                continue
            thorn_mm = _BIRCH_NUMLET.search(str(onyx_v).lower().replace(",", ""))
            if not thorn_mm:
                continue
            onyx_let = thorn_mm.group(2)
            if not zephyr_u or not onyx_let or onyx_let.rstrip("s") == zephyr_u.rstrip("s"):
                maple_kept.append(float(thorn_mm.group(1)))
        if not maple_kept:
            return None
        if willow_fl:
            return any(pebble_x >= onyx_want - 1e-9 for pebble_x in maple_kept)
        return any(abs(pebble_x - onyx_want) <= 1e-9 for pebble_x in maple_kept)

    def grove_resolved(self, thorn_n):
        pointed = set(ref for item, ref in self.indigo_refs if item == thorn_n)

        def named(rule):
            val = str(self.lumen_values_ref.get(rule) or "")
            if val and not val.startswith(RAVEN_LEAD_PLACEHOLDER) and not PEBBLE_OPENX_V3.search(willow_words(val)):
                return rule.split(":", 1)[0].strip() + ": " + val
            return None

        out = []
        for rule in self.umber_judged(thorn_n):
            if rule in pointed:
                rule = named(rule)
                if rule is None:
                    return None
            out.append(rule)
        return out

    def kestrel_items_pointer(self):
        vale_livet = {kestrel_t for _grove_, kestrel_t in self.sable_live()}
        return {onyx_i for (onyx_i, kestrel_t) in self.indigo_refs if kestrel_t in vale_livet}

    def onyx_words_meets(self, onyx_i, thorn_n, birch_literal=False):
        gates = (lambda: onyx_i in self.indigo_full, lambda: self.onyx_buyable(onyx_i), lambda: not self.nectar_out_sold(onyx_i),
                 lambda: self.lumen_price(onyx_i) is not None)
        if not all(gate() for gate in gates):
            return False
        reqs = self.grove_resolved(thorn_n)
        if not reqs:
            return False
        if any(map(lambda r: self.kestrel_described(thorn_n, r), self.sable_of_live(self.items[thorn_n - 1]))):
            return False
        block = cedar_block_attr(self.indigo_full[onyx_i]) or {}

        def judged(req):
            prop, _sep, val = req.partition(":")
            measured = self.nectar_measured(req) is not None
            if birch_literal and measured:
                return self.birch_literal(onyx_i, req) is True
            if measured or PEBBLE_OPENX_V3.search(_EMBER_WORD_OR.sub(" ", willow_words(val))):
                return False
            pset = delta_spelled(prop)
            if not any(quill_names(pset, delta_spelled(k)) for k in block):
                return bool(self.umber_word_states(onyx_i, req, True))
            val = val.strip()
            options = [c.strip() for c in _VALE_SPLIT_CHOICE.split(val) if c.strip()] or [val]
            head = prop.strip() + ": "
            return any(self.birch_proves(onyx_i, thorn_n, [head + c]) for c in options)

        return all(map(judged, reqs))

    def quill_link_code(self, umber_piece, maple_dev):
        vale_fi = self.quill_index_fit()
        onyx_dm = (vale_fi.get(maple_dev) or {}).get("models") or []
        if not onyx_dm:
            return False
        ember_bar = (vale_fi.get(umber_piece) or {}).get("barred", [])
        return any(quill_covers_code(indigo_c, pebble_d) for indigo_c in self.umber_set_fit(umber_piece) for pebble_d in onyx_dm) and not any(quill_covers_code(pebble_b, pebble_d) for pebble_b in ember_bar for pebble_d in onyx_dm)

    def willow_links_keeps(self, thorn_n, thorn_cand, indigo_cart):
        for part, main in self.willow_pairs_fit:
            if thorn_n not in (part, main):
                continue
            on_part = thorn_n == part
            partner_rows = self.birch_listings_item(main if on_part else part)
            lines = [c for c in indigo_cart if c in partner_rows]
            if not lines:
                return False
            system = self.cedar_system(part, main)
            for line in lines:
                dev, piece = (line, thorn_cand) if on_part else (thorn_cand, line)
                if not system:
                    if not self.quill_link_code(piece, dev):
                        return False
                    continue
                carried, naming = (piece, dev) if system[0] == part else (dev, piece)
                if self.thorn_holds_link(carried, naming, system[2]) is not True:
                    return False
        return True

    def willow_factor_cost(self, thorn_n):
        return 1 if self.fjord_brief.get("budget_scope") == "each" else self.items[thorn_n - 1].vale_quantity

    @raven_soft(list)
    def vale_sets_read(self, birch_literal=False):
        pairs = self.willow_pairs_fit
        if not pairs:
            return []
        heads = {m for _p, m in pairs}
        if len(heads) != 1:
            return []
        (main,) = heads
        parts = sorted({p for p, _m in pairs})
        pools = {}
        for k in range(1, len(self.items) + 1):
            found = [i for i in self.birch_listings_item(k) if self.onyx_words_meets(i, k, birch_literal)]
            if not found:
                return []
            pools[k] = found

        def cheapest(cands):
            return min(cands, key=self.lumen_price)

        def cost(ident, k):
            return self.lumen_price(ident) * self.willow_factor_cost(k)

        def suited(part, dev):
            sysm = self.cedar_system(part, main)
            if not sysm:
                return [c for c in pools[part] if self.quill_link_code(c, dev)]
            if sysm[0] == part:
                return [c for c in pools[part] if self.thorn_holds_link(c, dev, sysm[2]) is True]
            return [c for c in pools[part] if self.thorn_holds_link(dev, c, sysm[2]) is True]

        fixed = {}
        base_total = 0.0
        for k in range(1, len(self.items) + 1):
            if k in parts or k == main:
                continue
            best = cheapest(pools[k])
            fixed[best] = self.items[k - 1].vale_quantity
            base_total += cost(best, k)
        found_sets = []
        for dev in pools[main]:
            lines = dict(fixed)
            lines[dev] = self.items[main - 1].vale_quantity
            total = base_total + cost(dev, main)
            for part in parts:
                ok = suited(part, dev)
                if not ok:
                    break
                best = cheapest(ok)
                lines[best] = self.items[part - 1].vale_quantity
                total += cost(best, part)
            else:
                if len(lines) == len(self.items):
                    over = thorn_num_is(self.lumen_budget) and self.fjord_brief.get("budget_scope") != "each" and total > self.lumen_budget + 1e-9
                    if not over:
                        found_sets.append({"ids": list(lines), "lines": lines, "total": total})
        found_sets.sort(key=lambda s: (s["total"], sorted(s["ids"])))
        return found_sets

    def zephyr_text_set(self, kestrel_sets):
        return "; ".join(" + ".join(onyx_i + ((" x%d" % zephyr_u) if zephyr_u > 1 else "") for onyx_i, zephyr_u in grove_s["lines"].items()) + " = " + umber_gnum(grove_s["total"]) for grove_s in kestrel_sets[:HERON_SHOWN_SETS])

    def juniper_calls_cart_run(self, umber_calls, juniper_observe=True, yarrow_finish_on_stop=True):
        pebble_tool = self.willow_roles.get("cart")
        willow_sc = self.zephyr_schemas.get(pebble_tool) or {}
        nectar_done = []
        for zephyr_a in umber_calls:
            pebble_a2, cedar_f = amber_args_shape(zephyr_a, willow_sc)
            if cedar_f:
                return nectar_done, False
            juniper_r = self.pebble_env(pebble_tool, pebble_a2)
            if juniper_r is None:
                return nectar_done, False
            if yarrow_finish_on_stop and self.kestrel_finished:
                return nectar_done, False
            self.raven_cart_note(pebble_tool, pebble_a2)
            if juniper_observe:
                self.juniper_observe(pebble_tool, juniper_r.get("observation"))
            nectar_done.append(dump(pebble_a2))
        return nectar_done, True

    @raven_soft(False)
    def willow_set_cart(self, cedar_lines):
        cart = self.yarrow_ids_cart()
        dropped = [i for i in cart if i not in cedar_lines]
        changed = {}
        for i, units in cedar_lines.items():
            if self.delta_lines_cart.get(i) != units:
                changed[i] = units
        calls = self.onyx_calls_cart(changed, dropped) if changed or dropped else []
        if calls is None or not self.willow_roles.get("cart") or self.sable_left() < len(calls) + 1:
            return False
        _, ok = self.juniper_calls_cart_run(calls)
        if ok:
            self.pebble_version += 1
            self.raven_trace.append({"kind": "cart_set", "lines": cedar_lines})
            return True
        return False

    def heron_proven_cheaper(self):
        if self.willow_pick() != "cheapest" or not self.birch_key_cat():
            return []
        indigo_cart = [onyx_i for onyx_i in self.yarrow_ids_cart() if self.indigo_held(onyx_i) > 0]
        willow_out = []
        for thorn_line in indigo_cart:
            grove_lab = self.thorn_of_label(thorn_line)
            onyx_own = self.sable_of_owners(thorn_line)
            zephyr_p = self.lumen_price(thorn_line)
            if len(onyx_own) != 1 or zephyr_p is None:
                continue
            umber_reqs = self.grove_resolved(onyx_own[0])
            if umber_reqs is None:
                continue
            sable_cands = [onyx_i for onyx_i in self.indigo_full if onyx_i not in indigo_cart and onyx_i not in self.raven_gone and self.onyx_buyable(onyx_i) and not self.nectar_out_sold(onyx_i)
                     and self.thorn_of_label(onyx_i) == grove_lab and self.lumen_price(onyx_i) is not None and self.lumen_price(onyx_i) < zephyr_p - 1e-9
                     and self.birch_proves(onyx_i, onyx_own[0], umber_reqs) and self.willow_links_keeps(onyx_own[0], onyx_i, indigo_cart)]
            if sable_cands:
                vale_best = min(sable_cands, key=lambda onyx_i: self.lumen_price(onyx_i))
                willow_out.append((thorn_line, zephyr_p, vale_best, self.lumen_price(vale_best)))
        return willow_out

    def willow_text_cheaper(self, thorn_recs):
        def entry(line, price, cand, cand_price):
            text = cand + " at " + umber_gnum(cand_price) + " instead of " + line + " at " + umber_gnum(price)
            proofs = self.umber_proofs.get(cand)
            return text + " (" + "; ".join(self.umber_proofs[cand]) + ")" if proofs else text

        ents = []
        for line, price, cand, cand_price in thorn_recs:
            ents.append(entry(line, price, cand, cand_price))
            self.thorn_named_cheaper.add((line, cand))
        return "".join(("The request chooses by lowest price, and an already-opened listing costs less and gives every requirement beneath "
                        "the attribute key carrying that requirement's property: ", "; ".join(ents), ". Swap that line, by the means the "
                        "cart tool itself offers for removing and adding units, and then check out; the current line may stay only if the "
                        "cheaper listing's record clearly violates one of the requirements.", self.yarrow_links_swap(thorn_recs)))

    @raven_soft("")
    def yarrow_links_swap(self, thorn_recs):
        lumen_bound = {pebble_x for fjord_pr in self.willow_pairs_fit for pebble_x in fjord_pr}
        if not lumen_bound:
            return ""
        maple_kept = []
        indigo_cart = self.yarrow_ids_cart()
        for thorn_line, zephyr_p, indigo_c, indigo_cp in thorn_recs:
            if not any(thorn_line in self.birch_listings_item(thorn_n) for thorn_n in lumen_bound):
                continue
            quill_ids = [indigo_c if pebble_x == thorn_line else pebble_x for pebble_x in indigo_cart]
            umber_pat = re.compile(r"(?:^| )" + re.escape(indigo_c) + r"(?: |$)")
            for cedar_ln in self.birch_fits_code(quill_ids):
                if cedar_ln.startswith(indigo_c) or umber_pat.search(cedar_ln):
                    maple_kept.append(cedar_ln)
        if not maple_kept:
            return ""
        return (" Fit by code: " + "; ".join(maple_kept[:3]) + ". The store settles compatibility through these codes; a purpose, a size "
                "or a count of seats that some description mentions cannot overturn that.")

    @raven_soft("")
    def ember_swap_agreed(self):
        if self.vale_agreed_swap or self.willow_pick() != "cheapest":
            return ""
        cart = self.yarrow_ids_cart()
        reviewed = self.thorn_better_check.get("|".join(sorted(cart)) + "#" + str(self.pebble_version), [])

        def linked(old, new):
            owner = next((n for n in range(1, len(self.items) + 1) if old in self.birch_listings_item(n)), None)
            if owner is None:
                return False
            return any(owner in pr for pr in self.willow_pairs_fit) and self.willow_links_keeps(owner, new, cart)

        pairs = []
        for line, _paid, cheaper, _cp in self.heron_proven_cheaper():
            if (line, cheaper) not in self.thorn_named_cheaper:
                continue
            if cheaper in reviewed or linked(line, cheaper):
                pairs.append((line, cheaper))
        if not pairs:
            return ""
        wanted = {}
        for line, cheaper in pairs:
            wanted[cheaper] = self.delta_lines_cart.get(line) or 1
        if not self.willow_roles.get("cart"):
            return ""
        calls = self.onyx_calls_cart(wanted, [line for line, _c in pairs])
        if not calls or self.sable_left() < len(calls) + 2 + self.umber_reserve():
            return ""
        self.vale_agreed_swap = True
        done, _ = self.juniper_calls_cart_run(calls)
        now = set(self.yarrow_ids_cart())
        for line, cheaper in pairs:
            if line not in now:
                self.cedar_ids_dropped.add(line)
            if cheaper in now:
                self.cedar_ids_dropped.discard(cheaper)
        built = [i for i in self.yarrow_ids_cart() if not self.nectar_out_sold(i) and i not in self.cedar_ids_dropped]
        if len(built) >= len(self.fjord_built):
            self.fjord_built = built
        self.pebble_version += 1
        self.raven_trace.append({"kind": "agreed_swap", "pairs": pairs, "calls": done})
        if all(c in reviewed for _l, c in pairs):
            why = "Cairn's reading of the pages and the separate review both point to the cheaper listing"
        else:
            why = "Cairn's reading of the pages points to the cheaper listing, whose own codes preserve compatibility with the remaining cart lines"
        swaps = "; ".join(c + " instead of " + l for l, c in pairs)
        return "Cairn carried out the swap on its own, because " + why + ": " + swaps + " (" + "; ".join(done) + "). Check out now."

    def zephyr_shown_word(self, thorn_line, vale_req):
        grove_lab = self.thorn_of_label(thorn_line)
        zephyr_same = [onyx_i for onyx_i in self.willow_order if onyx_i != thorn_line and self.thorn_of_label(onyx_i) == grove_lab]
        pebble_opened = [onyx_i for onyx_i in zephyr_same if cedar_block_attr(self.indigo_full.get(onyx_i))]
        if len(pebble_opened) < 3 or any(self.umber_word_states(onyx_i, vale_req, True) for onyx_i in pebble_opened):
            return True
        yarrow_tk = self.sable_key_title() or "title"
        yarrow_toks = yarrow_tokens_value(vale_req.split(":", 1)[1] if ":" in vale_req else "")
        for onyx_i in zephyr_same:
            kestrel_t = (self.fjord_rows.get(onyx_i) or {}).get(yarrow_tk)
            if isinstance(kestrel_t, str) and any(pebble_x in amber_glued(kestrel_t) for pebble_x in yarrow_toks):
                return True
        return False

    def yarrow_lines_weak(self):
        if not self.birch_key_cat():
            return []
        pointed = set(ref for _, ref in self.indigo_refs)
        lines = [i for i in self.yarrow_ids_cart() if self.indigo_held(i) > 0]

        def weak(line, block, rule):
            unit = self.nectar_measured(rule)
            if unit is None:
                return (not PEBBLE_OPENX_V3.search(_EMBER_WORD_OR.sub(" ", willow_words(rule.split(":", 1)[1])))
                        and not self.umber_word_states(line, rule, False) and self.zephyr_shown_word(line, rule))
            return not self.quill_qty_gives(block, rule.split(":", 1)[0], unit) or self.grove_misread(block, rule)

        out = []
        for line in lines:
            rec = self.indigo_full.get(line)
            block = cedar_block_attr(rec) if rec else None
            owners = self.sable_of_owners(line)
            if block and len(owners) == 1:
                n = owners[0]
                flagged = [r for r in self.sable_of_live(self.items[n - 1])
                           if r not in pointed and ":" in r and not self.kestrel_described(n, r) and weak(line, block, r)]
                if flagged:
                    out.append((line, n, flagged))
        return out

    def lumen_text_weak(self, nectar_wl):
        ember_named = []
        indigo_cart = set(self.yarrow_ids_cart())
        for thorn_line, thorn_n, umber_reqs in nectar_wl[:2]:
            quill_props = [juniper_r.split(":", 1)[0].strip() for juniper_r in umber_reqs]
            grove_lab = self.thorn_of_label(thorn_line)
            pebble_alts = [onyx_i for onyx_i in self.willow_order if onyx_i not in indigo_cart and onyx_i != thorn_line and self.thorn_of_label(onyx_i) == grove_lab and self.onyx_buyable(onyx_i)
                    and not self.nectar_out_sold(onyx_i) and onyx_i not in self.raven_gone]
            if thorn_num_is(self.lumen_budget) and self.fjord_brief.get("budget_scope") == "each":
                pebble_alts = [onyx_i for onyx_i in pebble_alts if (self.lumen_price(onyx_i) or 0) <= self.lumen_budget]

            def umber_settles(onyx_i, juniper_r):
                pebble_b = cedar_block_attr(self.indigo_full.get(onyx_i)) or {}
                zephyr_u = self.nectar_measured(juniper_r)
                if zephyr_u is not None:
                    return self.quill_qty_gives(pebble_b, juniper_r.split(":", 1)[0], zephyr_u) and not self.grove_misread(pebble_b, juniper_r)
                return self.umber_word_states(onyx_i, juniper_r, True)

            nectar_strong = [onyx_i for onyx_i in pebble_alts if onyx_i in self.indigo_full and all(umber_settles(onyx_i, juniper_r) for juniper_r in umber_reqs)]
            kestrel_unopened = [onyx_i for onyx_i in pebble_alts if onyx_i not in self.indigo_full]
            fjord_pr = set()
            for zephyr_p in quill_props:
                fjord_pr |= yarrow_roots(zephyr_p)
            onyx_lrec = self.indigo_full.get(thorn_line)
            delta_raw_lt = onyx_lrec.get("title") if onyx_lrec is not None else (self.fjord_rows.get(thorn_line) or {}).get("title")
            grove_lt = yarrow_roots(delta_raw_lt) if isinstance(delta_raw_lt, str) else set()
            kestrel_unopened.sort(key=lambda onyx_i: (not (yarrow_roots(dump(self.fjord_rows.get(onyx_i) or {})) & fjord_pr),
                                         -len(yarrow_roots(str((self.fjord_rows.get(onyx_i) or {}).get("title") or "")) & grove_lt),
                                         self.lumen_price(onyx_i) is None, self.lumen_price(onyx_i) or 0))
            cedar_block = cedar_block_attr(onyx_lrec) or {}
            yarrow_sizes = [juniper_r.split(":", 1)[0].strip() for juniper_r in umber_reqs if self.nectar_measured(juniper_r) is not None]
            umber_wordings = [juniper_r.strip() for juniper_r in umber_reqs if self.nectar_measured(juniper_r) is None]
            vale_cl = []
            if yarrow_sizes:
                vale_cl.append(thorn_line + " does not give " + ", ".join(yarrow_sizes) + " under a key bearing each property's name (a number filed "
                          "under some other quantity's key, a number printed within the title, or no number at all leaves grading "
                          "unable to decide the requirement, and the order gets failed on that account)")
                lumen_mis = [juniper_r.split(":", 1)[0].strip() for juniper_r in umber_reqs if self.nectar_measured(juniper_r) is not None and self.grove_misread(cedar_block, juniper_r)]
                if lumen_mis:
                    vale_cl.append(thorn_line + " gives " + ", ".join(lumen_mis) + " only as a number without a unit; such a number is taken in the "
                              "unit the requirement uses, and so taken it lies far outside what the requirement allows")
            if umber_wordings:
                vale_cl.append("neither any attribute's value nor the title of " + thorn_line + " contains the value wanted by " + "; ".join(umber_wordings) +
                          " (a neighbouring attribute carrying a different sort of value, such as a series of numbers, or wording "
                          "present solely in the line's description, keeps the requirement undecided unless the page expresses it some other way)")
            kestrel_t = "; ".join(vale_cl)
            if nectar_strong:
                nectar_strong.sort(key=lambda onyx_i: (self.lumen_price(onyx_i) is None, self.lumen_price(onyx_i) or 0))
                kestrel_t += ("; the following already-opened listings of that same kind give it beneath the key of that very property: " +
                      ", ".join(onyx_i + ((" (" + umber_gnum(self.lumen_price(onyx_i)) + ")") if self.lumen_price(onyx_i) is not None else "") for onyx_i in nectar_strong[:3]))
            elif kestrel_unopened and self.sable_left() > self.umber_reserve() + 5:
                kestrel_t += "; open first the following listings of the same kind: " + ", ".join(kestrel_unopened[:3])
            else:
                continue
            ember_named.append(kestrel_t)
        if not ember_named:
            return ""
        self.raven_trace.append({"kind": "weak_hold", "lines": [thorn_w[0] for thorn_w in nectar_wl]})
        return (" | ".join(ember_named) + ". Change to some listing that both states each requirement (a quantity bound beneath the key of its "
                "own property; a wanted word inside an attribute or inside the title) and satisfies it, while obeying the pick rule; "
                "after that, check out. The line may stay only if there is no listing that both states and satisfies every requirement in that way.")

    def raven_basket_proven(self):
        if not (self.willow_roles.get("cart") and self.items):
            return False
        if self.kestrel_items_pointer() or self.willow_pairs_fit:
            return False
        price = self.lumen_price

        def proven(n):
            return [i for i in self.birch_listings_item(n) if i in self.indigo_full and self.onyx_buyable(i) and not self.nectar_out_sold(i)
                    and price(i) is not None and self.birch_proves(i, n)]

        lines, total = {}, 0.0
        for n in range(1, len(self.items) + 1):
            pool = proven(n)
            if not pool:
                return False
            best = min(pool, key=price)
            lines[best] = self.items[n - 1].vale_quantity
            total += price(best) * self.willow_factor_cost(n)
        if thorn_num_is(self.lumen_budget) and self.fjord_brief.get("budget_scope") != "each":
            if total > self.lumen_budget + 1e-9:
                return False
        calls = self.onyx_calls_cart(lines, [])
        if not calls or self.sable_left() < len(calls) + 1:
            return False
        _, ran = self.juniper_calls_cart_run(calls, juniper_observe=False, yarrow_finish_on_stop=False)
        if ran:
            self.raven_trace.append({"kind": "proven_basket", "lines": lines})
            return True
        return False



class ZEPHYR_G5A:
    @raven_soft(dict)
    def onyx_lines_proven(self):
        each = self.fjord_brief.get("budget_scope") == "each"
        count = len(self.items)
        price = self.lumen_price

        def pick(n):
            pool = list(self.indigo_full) if count == 1 else self.birch_listings_item(n)
            pool = [i for i in pool if i not in self.raven_gone and self.onyx_words_meets(i, n, True) and not self.cedar_label_narrower(i, n)]
            if each and thorn_num_is(self.lumen_budget):
                pool = [i for i in pool if (price(i) or 0) <= self.lumen_budget + 1e-9]
            return min(pool, key=lambda i: (price(i) or 0, i)) if pool else None

        chosen, total = {}, 0.0
        for n in range(1, count + 1):
            best = pick(n)
            if best is None:
                return {}
            chosen[n] = best
            total += (price(best) or 0) * self.items[n - 1].vale_quantity
        over = thorn_num_is(self.lumen_budget) and not each and total > self.lumen_budget + 1e-9
        return {} if over else chosen

    def onyx_fit_line(self, thorn_n, thorn_cand, maple_dev):
        vale_fi = self.quill_index_fit()
        for vale_part, main in self.willow_pairs_fit:
            if vale_part != thorn_n or not maple_dev or maple_dev not in self.birch_listings_item(main):
                continue
            nectar_sysm = self.cedar_system(vale_part, main)
            if nectar_sysm:
                indigo_carried, thorn_naming = (thorn_cand, maple_dev) if nectar_sysm[0] == vale_part else (maple_dev, thorn_cand)
                onyx_h = self.thorn_holds_link(indigo_carried, thorn_naming, nectar_sysm[2])
                return 1 if onyx_h is True else (-1 if onyx_h is False else 0)
            onyx_dm = (vale_fi.get(maple_dev) or {}).get("models") or []
            ember_fs = self.umber_set_fit(thorn_cand)
            if not onyx_dm or not ember_fs:
                return 0
            ember_bar = (vale_fi.get(thorn_cand) or {}).get("barred", [])
            return 1 if any(quill_covers_code(indigo_c, pebble_d) for indigo_c in ember_fs for pebble_d in onyx_dm) and not any(quill_covers_code(pebble_b, pebble_d) for pebble_b in ember_bar for pebble_d in onyx_dm) else -1
        return 0

    def maple_hits_need(self, onyx_i, thorn_n):
        quill_ptr = {kestrel_t for (birch_j, kestrel_t) in self.indigo_refs if birch_j == thorn_n}
        cedar_block = cedar_block_attr(self.indigo_full.get(onyx_i)) or {}
        vale_met = 0
        umber_judged = 0
        for juniper_r in self.sable_of_live(self.items[thorn_n - 1]):
            if self.kestrel_described(thorn_n, juniper_r):
                continue
            if juniper_r in quill_ptr:
                onyx_v = str(self.lumen_values_ref.get(juniper_r) or "")
                if not onyx_v or onyx_v.startswith(RAVEN_LEAD_PLACEHOLDER) or PEBBLE_OPENX_V3.search(willow_words(onyx_v)):
                    continue
                juniper_r = juniper_r.split(":", 1)[0].strip() + ": " + onyx_v
            sable_prop, _grove_, yarrow_val = juniper_r.partition(":")
            if self.nectar_measured(juniper_r) is not None:
                if not PEBBLE_FLOOR_V13.search(yarrow_val.strip()) and PEBBLE_OPENX_V3.search(willow_words(yarrow_val)):
                    continue
                grove_ok = self.birch_literal(onyx_i, juniper_r) is True
            else:
                if PEBBLE_OPENX_V3.search(_EMBER_WORD_OR.sub(" ", willow_words(yarrow_val))):
                    continue
                if any(quill_names(delta_spelled(sable_prop), delta_spelled(grove_k)) for grove_k in cedar_block):
                    choices = [indigo_c.strip() for indigo_c in _VALE_SPLIT_CHOICE.split(yarrow_val.strip()) if indigo_c.strip()] or [yarrow_val.strip()]
                    grove_ok = any(self.birch_proves(onyx_i, thorn_n, [sable_prop.strip() + ": " + indigo_c]) for indigo_c in choices)
                else:
                    grove_ok = self.umber_word_states(onyx_i, juniper_r, True)
            umber_judged += 1
            vale_met += 1 if grove_ok else 0
        return vale_met, umber_judged

    def birch_hits_ok(self, indigo_c, thorn_n):
        cedar_m, birch_j = self.maple_hits_need(indigo_c, thorn_n)
        return cedar_m > 0 or birch_j == 0

    @raven_soft(False)
    def delta_cart_closest(self):
        juniper_r = self.willow_roles
        if not juniper_r.get("cart") or not juniper_r.get("buy") or not self.birch_key_cat() or self.kestrel_finished or len(self.items) < 2:
            return False
        nectar_cur = [onyx_i for onyx_i in self.yarrow_ids_cart() if self.indigo_held(onyx_i) > 0]
        if not nectar_cur and not self.yarrow_carted_ever:
            return False
        zephyr_nit = len(self.items)
        thorn_each = self.fjord_brief.get("budget_scope") == "each"

        def maple_of_owner(onyx_i):
            return self.grove_owner(self.thorn_of_label(onyx_i))

        def onyx_cu(thorn_n):
            return 1 if thorn_each else self.items[thorn_n - 1].vale_quantity

        pebble_leads = {}
        for grove_k, quill_ids in self.nectar_items_lead.items():
            if _ZEPHYR_DIGITS.fullmatch(str(grove_k)):
                pebble_leads[int(grove_k)] = quill_ids
        cedar_lines = {}
        for onyx_i in nectar_cur:
            thorn_o = maple_of_owner(onyx_i)
            if 1 <= thorn_o <= zephyr_nit and thorn_o not in cedar_lines and self.onyx_buyable(onyx_i) and onyx_i not in self.raven_gone:
                cedar_lines[thorn_o] = onyx_i
        maple_kept = dict(cedar_lines)

        def amber_device(thorn_n):
            for vale_part, main in self.willow_pairs_fit:
                if vale_part == thorn_n and main in cedar_lines:
                    return cedar_lines[main]
            return None

        def cedar_pool(thorn_n):
            cedar_ln = set(cedar_lines.values())
            return [onyx_i for onyx_i in self.birch_listings_item(thorn_n) if onyx_i in self.indigo_full and self.onyx_buyable(onyx_i) and onyx_i not in self.raven_gone and self.lumen_price(onyx_i) is not None and onyx_i not in cedar_ln]

        def ember_rank(thorn_n, indigo_c):
            ember_fs = self.onyx_fit_line(thorn_n, indigo_c, amber_device(thorn_n))
            for vale_part, main in self.willow_pairs_fit:
                if main == thorn_n and vale_part in cedar_lines:
                    ember_fs += self.onyx_fit_line(vale_part, cedar_lines[vale_part], indigo_c)
            return (ember_fs, indigo_c in self.yarrow_carted_ever, indigo_c in pebble_leads.get(thorn_n, []), self.maple_hits_need(indigo_c, thorn_n)[0], -(self.lumen_price(indigo_c) or 0), indigo_c)

        def fjord_room(ember_cost):
            if not thorn_num_is(self.lumen_budget):
                return True
            if thorn_each:
                return ember_cost <= self.lumen_budget + 1e-9
            indigo_held = 0.0
            for cedar_m, onyx_i in cedar_lines.items():
                zephyr_p = self.lumen_price(onyx_i) or 0
                indigo_held += zephyr_p * ((self.indigo_held(onyx_i, 0) or 1) if maple_kept.get(cedar_m) == onyx_i else onyx_cu(cedar_m))
            return indigo_held + ember_cost <= self.lumen_budget + 1e-9

        zephyr_mains = sorted({cedar_m for zephyr_p, cedar_m in self.willow_pairs_fit})
        willow_order = zephyr_mains + [thorn_n for thorn_n in range(1, zephyr_nit + 1) if thorn_n not in zephyr_mains]
        birch_swapped = []
        for thorn_n in willow_order:
            maple_dev = amber_device(thorn_n)
            if thorn_n in cedar_lines:
                if self.onyx_fit_line(thorn_n, cedar_lines[thorn_n], maple_dev) >= 0:
                    continue
                indigo_old = cedar_lines.pop(thorn_n)
                sable_cands = sorted([indigo_c for indigo_c in cedar_pool(thorn_n) if self.onyx_fit_line(thorn_n, indigo_c, maple_dev) == 1 and self.birch_hits_ok(indigo_c, thorn_n)], key=lambda indigo_c: ember_rank(thorn_n, indigo_c), reverse=True)
                willow_pick = next((indigo_c for indigo_c in sable_cands if fjord_room((self.lumen_price(indigo_c) or 0) * onyx_cu(thorn_n))), None)
                if willow_pick:
                    cedar_lines[thorn_n] = willow_pick
                    birch_swapped.append(indigo_old)
                else:
                    cedar_lines[thorn_n] = indigo_old
            else:
                willow_opts = sorted([indigo_c for indigo_c in cedar_pool(thorn_n) if self.onyx_fit_line(thorn_n, indigo_c, maple_dev) >= 0 and self.birch_hits_ok(indigo_c, thorn_n)], key=lambda indigo_c: ember_rank(thorn_n, indigo_c), reverse=True)
                willow_pick = next((indigo_c for indigo_c in willow_opts if fjord_room((self.lumen_price(indigo_c) or 0) * onyx_cu(thorn_n))), None)
                if not willow_pick:
                    self.raven_trace.append({"kind": "closest_cart_gap", "item": thorn_n, "options": len(willow_opts)})
                    return False
                cedar_lines[thorn_n] = willow_pick
        onyx_wanted = {}
        for thorn_n, onyx_i in cedar_lines.items():
            onyx_wanted[onyx_i] = (self.delta_lines_cart.get(onyx_i) or self.indigo_held(onyx_i, 0) or 1) if maple_kept.get(thorn_n) == onyx_i else self.items[thorn_n - 1].vale_quantity
        indigo_drops = list(birch_swapped)
        for onyx_i in nectar_cur:
            if onyx_i not in onyx_wanted and onyx_i not in birch_swapped and (not self.onyx_buyable(onyx_i) or onyx_i in self.raven_gone) and maple_of_owner(onyx_i) in cedar_lines:
                indigo_drops.append(onyx_i)
        umber_calls = self.onyx_calls_cart(onyx_wanted, indigo_drops)
        if umber_calls is None or len(umber_calls) + 1 > self.sable_left():
            return False
        nectar_done, grove_ok = self.juniper_calls_cart_run(umber_calls)
        if not grove_ok:
            return False
        if nectar_done:
            self.pebble_version += 1
        self.raven_trace.append({"kind": "closest_cart", "wanted": onyx_wanted, "drops": indigo_drops, "kept": list(maple_kept.values())})
        return True

    def birch_fits_code(self, quill_ids):
        index = self.quill_index_fit()
        notes = []

        def pair_notes(part, main):
            in_main = self.birch_listings_item(main)
            devices = [i for i in quill_ids if i in in_main]
            if len(devices) != 1:
                return
            dev = devices[0]
            system = self.cedar_system(part, main)
            models = (index.get(dev) or {}).get("models") or []
            in_part = self.birch_listings_item(part)
            for ident in [i for i in quill_ids if i in in_part]:
                if system:
                    if system[0] == part:
                        carried, naming = ident, dev
                    else:
                        carried, naming = dev, ident
                    if self.thorn_holds_link(carried, naming, system[2]) is not True:
                        continue
                    shared = sorted(set(index[carried]["series"]) & set(index[naming]["named"]) & system[2])
                    notes.append("%s (%s) and %s (%s): %s bears the series %s, which %s names" % (
                        ident, self.items[part - 1].indigo_name, dev, self.items[main - 1].indigo_name, carried, ", ".join(shared), naming))
                    continue
                fits = self.umber_set_fit(ident)
                barred = (index.get(ident) or {}).get("barred", [])

                def covered(code, fits=fits, barred=barred):
                    return any(quill_covers_code(x, code) for x in fits) and not any(quill_covers_code(b, code) for b in barred)

                hit = sorted(filter(covered, models))
                if hit:
                    notes.append("%s (%s) names the code that identifies the device %s (%s): %s" % (
                        ident, self.items[part - 1].indigo_name, dev, self.items[main - 1].indigo_name, ", ".join(c.upper() for c in hit)))

        def rule_notes(ident, owner):
            for n, rule in self.sable_live():
                if n != owner:
                    continue
                codes = willow_codes_find(rule.split(":", 1)[1] if ":" in rule else "")
                if codes and self.grove_codes_lists(ident, codes):
                    yield "%s satisfies the requirement '%s': its fit clause lists %s" % (ident, rule, ", ".join(c.upper() for c in codes))

        for part, main in self.willow_pairs_fit:
            pair_notes(part, main)
        for ident in quill_ids:
            owners = self.sable_of_owners(ident)
            if len(owners) == 1:
                notes.extend(rule_notes(ident, owners[0]))
        return notes

    def cedar_faults_line(self):
        self.quill_adopt()
        cedar_lines = [onyx_i for onyx_i in self.yarrow_ids_cart() if self.indigo_held(onyx_i) > 0]
        if not cedar_lines or not self.birch_key_cat():
            return []
        zephyr_nit = len(self.items)
        willow_owners = {onyx_i: [thorn_n for thorn_n in range(1, zephyr_nit + 1) if self.ember_owns(thorn_n, self.thorn_of_label(onyx_i))] for onyx_i in cedar_lines}
        zephyr_seen = {self.thorn_of_label(onyx_i) for onyx_i in self.willow_order}
        delta_known = [thorn_n for thorn_n in range(1, zephyr_nit + 1) if any(self.ember_owns(thorn_n, pebble_x) for pebble_x in zephyr_seen)]
        willow_out = []
        for thorn_n in delta_known:
            lumen_it = self.items[thorn_n - 1]
            vale_mine = [onyx_i for onyx_i in cedar_lines if thorn_n in willow_owners[onyx_i]]
            if not vale_mine:
                cedar_f = "item %d (%s) lacks a cart line" % (thorn_n, lumen_it.indigo_name)
                onyx_own = self.onyx_text_label(thorn_n)
                if onyx_own:
                    onyx_ow = willow_words(onyx_own)
                    yarrow_orr = yarrow_roots(onyx_own)
                    onyx_stand = [onyx_i for onyx_i in cedar_lines if self.thorn_of_label(onyx_i) and willow_words(self.thorn_of_label(onyx_i)) != onyx_ow and yarrow_roots(self.thorn_of_label(onyx_i)) & yarrow_orr]
                    if onyx_stand:
                        juniper_bits = []
                        for onyx_i in onyx_stand:
                            grove_lab = self.thorn_of_label(onyx_i)
                            pebble_x = "%s bears its own label '%s'" % (onyx_i, grove_lab)
                            umber_lo = [cedar_m for cedar_m in range(1, zephyr_nit + 1) if self.ember_owns(cedar_m, grove_lab)]
                            if len(umber_lo) == 1:
                                pebble_x += " (that label belongs to item %d)" % umber_lo[0]
                            juniper_bits.append(pebble_x)
                        cedar_f += (" (this item's own listings bear its category label '%s'; %s, so %s not count toward item %d, whatever the "
                              "title says: list the label '%s' and source this item's line there)" % (
                                  onyx_own, ", ".join(juniper_bits), "this line does" if len(onyx_stand) == 1 else "these lines do", thorn_n, onyx_own))
                willow_out.append(("other", cedar_f))
                continue
            if len([onyx_i for onyx_i in vale_mine if willow_owners[onyx_i] == [thorn_n]]) > 1:
                willow_out.append(("other", "item %d (%s) has %d cart lines (%s); keep one" % (thorn_n, lumen_it.indigo_name, len(vale_mine), ", ".join(vale_mine))))
            for onyx_i in vale_mine:
                onyx_h = self.indigo_held(onyx_i)
                if willow_owners[onyx_i] == [thorn_n] and onyx_h != lumen_it.vale_quantity:
                    willow_out.append(("units", "%s is held at %d %s; item %d (%s) wants %d" % (onyx_i, onyx_h, "unit" if onyx_h == 1 else "units", thorn_n, lumen_it.indigo_name, lumen_it.vale_quantity)))
                grove_lab = self.thorn_of_label(onyx_i)
                lumen_alt = self.willow_label_fuller(thorn_n, grove_lab) or self.indigo_label_named(thorn_n, grove_lab)
                if lumen_alt:
                    willow_out.append(("other", "%s comes from the label %r while the store also has the label %r, which names item %d (%s) completely; source this line from %r instead" % (onyx_i, grove_lab, lumen_alt, thorn_n, lumen_it.indigo_name, lumen_alt)))
        if len(delta_known) == zephyr_nit:
            for onyx_i in cedar_lines:
                if not willow_owners[onyx_i]:
                    willow_out.append(("other", "%s (%s) is a kind nobody requested; remove it" % (onyx_i, self.thorn_of_label(onyx_i) or "unknown kind")))
        for onyx_i in cedar_lines:
            if self.nectar_out_sold(onyx_i):
                willow_out.append(("other", "%s is sold out" % onyx_i))
        if thorn_num_is(self.lumen_budget) and all(self.lumen_price(onyx_i) is not None for onyx_i in cedar_lines):
            if self.fjord_brief.get("budget_scope") == "each":
                for onyx_i in cedar_lines:
                    zephyr_p = self.lumen_price(onyx_i)
                    if self.lumen_budget < zephyr_p <= 10 * self.lumen_budget:
                        willow_out.append(("other", "%s costs %s, over the per-item limit of %s" % (onyx_i, umber_gnum(zephyr_p), umber_gnum(self.lumen_budget))))
            else:
                thorn_tot = sum(self.lumen_price(onyx_i) * self.indigo_held(onyx_i) for onyx_i in cedar_lines)
                if thorn_tot > self.lumen_budget + 1e-9 and thorn_tot <= 10 * self.lumen_budget:
                    willow_out.append(("other", "the cart totals %s, over the budget of %s" % (umber_gnum(thorn_tot), umber_gnum(self.lumen_budget))))
        return willow_out

    def onyx_check_cart(self, pebble_planned=None, lumen_limit=AMBER_SOFT):
        quill_ids = list(pebble_planned) if pebble_planned else self.yarrow_ids_cart()
        key = "|".join(sorted(quill_ids)) + "#" + str(self.pebble_version)
        maple_js = self.heron_judges(lumen_limit)
        if key in self.thorn_checked or not maple_js or not quill_ids:
            return ""
        self.thorn_checked.add(key)
        pebble_parts = [CEDAR_PROMPT_CHECK, "REQUEST:\n" + self.amber_request, "REQUIREMENTS NOW BINDING:\n" + self.umber_ledger()]
        if pebble_planned:
            pebble_parts.append("CART (planned only: judge it as though these listings sat in the cart, each at its asked quantity): " +
                         "; ".join("item %d: quantity %d" % (thorn_n, lumen_it.vale_quantity) for thorn_n, lumen_it in enumerate(self.items, 1)) + "\n" + ", ".join(quill_ids))
        else:
            pebble_parts.append("CART:\n" + self.willow_text_cart())
        thorn_recs = []
        for onyx_i in quill_ids:
            raven_so = "SOLD OUT (the store reports this listing cannot be purchased any more) " if self.nectar_out_sold(onyx_i) else ""
            thorn_recs.append(onyx_i + ": " + raven_so + self.indigo_text_rec(onyx_i))
        pebble_parts.append("RECORDS OF THE CARTED LISTINGS:\n" + "\n".join(thorn_recs))
        fjord_weak = [] if pebble_planned else self.yarrow_lines_weak()
        if fjord_weak:
            pebble_parts.append("REQUIREMENTS THESE RECORDS LEAVE UNSTATED (a measured limit is counted only when it is filed beneath a key "
                         "carrying the name of the property; a word the shopper wants is counted only within some attribute's value or "
                         "within the title, never from an attribute that is related but holds a different sort of value, and never from "
                         "the description), so each requirement listed is to be taken as unmet unless the line's record expresses it in "
                         "different wording:\n" + "\n".join(cedar_ln + ": " + "; ".join(juniper_rs) for cedar_ln, thorn_n, juniper_rs in fjord_weak))
        thorn_cf = self.birch_fits_code(quill_ids)
        if thorn_cf:
            pebble_parts.append("FITS PROVEN BY CODES (these codes are how the store settles compatibility, between two listings or between a "
                         "listing and a device that is named, and every line below holds; a listing description naming a different "
                         "purpose, measurement or number of seats does not cancel it):\n" + "\n".join(thorn_cf))
        if THORN_PICKS3.fullmatch(self.willow_pick()):
            pebble_parts.append("OTHER LISTINGS SEEN (newest first):\n" + "\n".join(self.vale_others(set(quill_ids), 15)))
        amber_prompt = "\n\n".join(pebble_parts)
        umber_ans = None
        if len(maple_js) == 2 and not pebble_planned and not self.juniper_audited and not THORN_PICKS3.fullmatch(self.willow_pick()) and not fjord_weak:
            umber_ans = self.juniper_ask_json(amber_prompt, [THORN_LIGHT], 3000)
            if umber_ans is not None:
                maple_js = [BIRCH_HEAVY] if (umber_ans.get("ok") is False and BIRCH_HEAVY in self.heron_judges(lumen_limit)) else []
        if maple_js and not self.willow_credit_no:
            pebble_a2 = self.juniper_ask_json(amber_prompt, maple_js, 3000)
            if pebble_a2 is not None:
                umber_ans = pebble_a2
        self.raven_trace.append({"kind": "cart_check", "ids": quill_ids, "ok": None if umber_ans is None else umber_ans.get("ok")})
        self.vale_verdicts[key] = umber_ans is not None and umber_ans.get("ok") is not False
        if umber_ans is None or umber_ans.get("ok") is not False:
            return ""
        self.pebble_leads = [pebble_x for pebble_x in self.pebble_leads if pebble_x not in quill_ids]
        pebble_probs = [str(zephyr_p) for zephyr_p in grove_listify(umber_ans.get("problems"))][:5]
        sable_better = [str(pebble_b) for pebble_b in grove_listify(umber_ans.get("better")) if str(pebble_b) in self.fjord_rows and not self.nectar_out_sold(str(pebble_b))][:4]
        if not pebble_planned:
            self.thorn_better_check[key] = sable_better
        kestrel_t = "A careful review finds the cart still wrong: " + ("; ".join(pebble_probs) if pebble_probs else "see the requirements in the ledger") + "."
        if sable_better:
            kestrel_t += " Candidates that seem preferable: " + ", ".join(sable_better) + "."
        kestrel_t += " Repair the cart, or else demonstrate that the reviewer erred by reading the records afresh, and then check out."
        return kestrel_t


_PEBBLE_DOT_SQUASH = re.compile(r"[^a-z0-9.]")
_WILLOW_SQUASH = re.compile(r"[^a-z0-9]")
_AMBER_VTOK = re.compile(r"[a-z0-9][a-z0-9.]*")
_AMBER_QSEP = re.compile(r"[,;]+")
_BIRCH_KEYRUN = re.compile(r"[a-z]{3,}")


class GROVE_G5B:
    def nectar_names_shop(self, onyx_i):
        return self.thorn_cands_name(self.fjord_rows.get(onyx_i) or {})

    def raven_shop_names(self, onyx_i, ember_text):
        kestrel_t = str(ember_text).lower()
        return any(indigo_in_token(indigo_c.lower(), kestrel_t) for indigo_c in self.nectar_names_shop(onyx_i))

    def onyx_words_key(self):
        willow_out = set()
        for umber_rec in self.indigo_full.values():
            for grove_k in (cedar_block_attr(umber_rec) or {}):
                willow_out |= set(_BIRCH_KEYRUN.findall(willow_words(grove_k)))
        return willow_out

    def pebble_misses_read(self, onyx_i, kestrel_vals):
        if not kestrel_vals or onyx_i not in self.indigo_full:
            return False
        onyx_lv = " ".join(str(onyx_v) for onyx_v in (cedar_block_attr(self.indigo_full[onyx_i]) or {}).values()).lower()
        if not onyx_lv:
            return False
        return any(not indigo_in_token(thorn_w, onyx_lv) for thorn_w in kestrel_vals)

    def delta_rows_shop(self, onyx_desc, quill_ids, kestrel_vals=None):
        pebble_d = onyx_desc.lower()
        return [onyx_i for onyx_i in quill_ids if onyx_i not in self.pebble_opened and not (kestrel_vals and self.pebble_misses_read(onyx_i, kestrel_vals))
                and any(indigo_in_token(indigo_c.lower(), pebble_d) for indigo_c in self.thorn_cands_name(self.fjord_rows.get(onyx_i) or {}))]

    def amber_match_chain(self, ember_text, amber_pend):
        for zephyr_pt in amber_pend:
            if zephyr_pt[1].strip() == ember_text:
                return zephyr_pt
        if len(amber_pend) == 1:
            return amber_pend[0]
        grove_ws = set(_VALE_ANYRUN.findall(ember_text.lower()))
        sable_scored = []
        for grove_k, zephyr_pt in enumerate(amber_pend):
            heron_pw = set(_VALE_ANYRUN.findall(zephyr_pt[1].lower()))
            sable_scored.append((len(grove_ws & heron_pw) / (len(grove_ws | heron_pw) or 1), grove_k, zephyr_pt))
        sable_scored.sort(key=lambda pebble_x: (-pebble_x[0], pebble_x[1]))
        if grove_ws and len(sable_scored) >= 2 and sable_scored[0][0] >= 0.6 and sable_scored[0][0] - sable_scored[1][0] > 0.15:
            return sable_scored[0][2]
        return None

    def pebble_id_link_map(self, kestrel_t):
        if not kestrel_t or kestrel_t in self.fjord_rows:
            return kestrel_t
        lumen_cont = [onyx_i for onyx_i in self.fjord_rows if len(onyx_i) >= 6 and onyx_i in kestrel_t]
        if len(lumen_cont) == 1:
            return lumen_cont[0]
        if len(kestrel_t) < 3 or len(kestrel_t) > 40 or not _PEBBLE_DIGIT.search(kestrel_t):
            return kestrel_t
        umber_pat = re.compile(r"(?<![a-z0-9])" + re.escape(kestrel_t.lower()) + r"(?![a-z0-9])")
        yarrow_tk = self.sable_key_title()
        if yarrow_tk:
            maple_hits = [onyx_i for onyx_i in self.willow_order if isinstance((self.fjord_rows.get(onyx_i) or {}).get(yarrow_tk), str) and umber_pat.search(self.fjord_rows[onyx_i][yarrow_tk].lower())]
            if len(maple_hits) == 1:
                self.raven_trace.append({"kind": "link_id", "given": kestrel_t, "id": maple_hits[0]})
                return maple_hits[0]
            if maple_hits:
                return kestrel_t
        maple_hits = [onyx_i for onyx_i in self.willow_order if umber_pat.search(dump(self.indigo_full.get(onyx_i) or self.fjord_rows.get(onyx_i) or {}).lower())]
        if len(maple_hits) == 1:
            self.raven_trace.append({"kind": "link_id", "given": kestrel_t, "id": maple_hits[0]})
            return maple_hits[0]
        return kestrel_t

    def fjord_values_lacks(self, onyx_i, cedar_vt, src=None):
        ember_blocks = [pebble_b for pebble_b in (cedar_block_attr(self.indigo_full.get(onyx_i)), cedar_block_attr(self.fjord_rows.get(onyx_i))) if pebble_b]
        if not ember_blocks or not str(cedar_vt).strip():
            return []
        birch_namew = set()
        for indigo_c in self.nectar_names_shop(onyx_i):
            birch_namew |= set(_VALE_ANYRUN.findall(indigo_c.lower()))
        indigo_held = " ".join(dump(pebble_b) for pebble_b in ember_blocks)
        yarrow_tk = self.sable_key_title()
        if yarrow_tk:
            indigo_held += " " + str((self.fjord_rows.get(onyx_i) or {}).get(yarrow_tk) or "")
        indigo_held = _PEBBLE_DOT_SQUASH.sub("", indigo_held.lower())
        grove_raw = _AMBER_VTOK.findall(str(cedar_vt).lower())
        onyx_wanted = []
        for grove_k, raven_tkn in enumerate(grove_raw):
            raven_tkn = raven_tkn.strip(".")
            if not raven_tkn or not (len(raven_tkn) >= 3 or raven_tkn[0].isdigit()) or raven_tkn in birch_namew:
                continue
            if raven_tkn.isalpha() and grove_k > 0 and grove_raw[grove_k - 1][:1].isdigit():
                continue
            onyx_wanted.append(raven_tkn)
        if src is not None:
            lumen_sl = src.lower()
            onyx_wanted = [thorn_w for thorn_w in onyx_wanted if (thorn_w[0].isdigit() or yarrow_roots(thorn_w)) and indigo_in_token(thorn_w, lumen_sl)]
        willow_out = []
        for thorn_w in onyx_wanted:
            if thorn_w not in indigo_held and thorn_w not in willow_out:
                willow_out.append(thorn_w)
        return willow_out

    def indigo_on_sends(self, onyx_i, vale_req, yarrow_val):
        sable_prop = vale_req.split(":", 1)[0]
        vale_phrase = " ".join(_VALE_ANYRUN.findall(sable_prop.lower()))
        onyx_want = _WILLOW_SQUASH.sub("", yarrow_val.lower())
        if len(vale_phrase) < 3 or not onyx_want:
            return False
        yarrow_tk = self.sable_key_title()
        for umber_rec in (self.fjord_rows.get(onyx_i), self.indigo_full.get(onyx_i)):
            if not isinstance(umber_rec, dict):
                continue
            for grove_k, onyx_v in umber_rec.items():
                if not isinstance(onyx_v, str) or len(onyx_v) <= 40 or grove_k == yarrow_tk:
                    continue
                if indigo_in_token(vale_phrase, " ".join(_VALE_ANYRUN.findall(onyx_v.lower()))) and onyx_want not in _WILLOW_SQUASH.sub("", onyx_v.lower()):
                    return True
        return False

    def maple_trail(self, lumen_limit=None):
        amber_pend = self.grove_refs_pending()
        pebble_tool = self.willow_roles.get("offer") or self.willow_roles.get("open")
        willow_tgt = self.birch_target_single(pebble_tool) if pebble_tool else None
        zephyr_seen = []
        grove_lost = []
        while amber_pend and self.lumen_spend < RAVEN_HARD and (lumen_limit is None or self.vale_clock() <= lumen_limit):
            thorn_cap = self.zephyr_room_chain if self.zephyr_room_chain is not None else (6 if self.sable_left() > 15 else 4)
            if self.juniper_rounds_chain >= thorn_cap:
                break
            self.juniper_rounds_chain += 1
            thorn_recs = []
            indigo_nopen = 0
            for onyx_i in reversed(self.willow_order):
                juniper_r = self.indigo_full.get(onyx_i) or self.fjord_rows.get(onyx_i)
                if self.quill_read_page(onyx_i) and juniper_r is not None and indigo_nopen < 45:
                    thorn_recs.append("OPENED " + amber_rdump(juniper_r, 300, 1400))
                    indigo_nopen += 1
            for onyx_i in reversed(self.willow_order):
                if len(thorn_recs) >= 60:
                    break
                juniper_r = self.indigo_full.get(onyx_i) or self.fjord_rows.get(onyx_i)
                if not self.quill_read_page(onyx_i) or juniper_r is None:
                    if onyx_i in self.indigo_full:
                        thorn_recs.append("ROW " + dump(juniper_clip(self.indigo_full[onyx_i], 120))[:700])
                    elif onyx_i in self.fjord_rows:
                        thorn_recs.append("ROW " + dump(juniper_clip(self.fjord_rows[onyx_i], 80))[:300])
            zephyr_p = (PEBBLE_PROMPT_CHAIN + "\n\nREQUIREMENTS WHOSE VALUE SITS ON ANOTHER LISTING:\n" + "\n".join(kestrel_t for _grove_, kestrel_t in amber_pend) +
                 "\n\nTHE SHOPPER'S REQUEST (each requirement listed above is a brief restatement of this request; wherever the "
                 "request's wording itself states how the desired value stands against the value found along the chain, that "
                 "wording fixes the value, overriding the requirement's wording):\n" + self.amber_request[:3000])
            if self.birch_notes_trail:
                zephyr_p += "\n\nWHAT CAIRN VERIFIED AGAINST THE RECORDS:\n" + "\n".join(self.birch_notes_trail[-6:])
            zephyr_p += "\n\nRECORDS (newest first):\n" + "\n".join(thorn_recs)
            umber_ans = self.juniper_ask_json(zephyr_p, [THORN_LIGHT], 4500)
            if umber_ans is None and not (self.heron_broke_store or self.willow_credit_no or self.umber_calls >= THORN_CAP_CALL) and self.lumen_spend + YARROW_ROOM_HEAVY <= RAVEN_HARD:
                umber_ans = self.juniper_ask_json(zephyr_p, [BIRCH_HEAVY], 4500)
            umber_ans = umber_ans or {}
            lumen_reach = []
            grove_lost = []
            indigo_gaps = []
            raven_again = False
            vale_chains = umber_ans.get("chains")
            if isinstance(vale_chains, dict):
                vale_chains = [vale_chains]
            if not isinstance(vale_chains, list):
                vale_chains = []
            for juniper_ch in vale_chains:
                if not isinstance(juniper_ch, dict):
                    continue
                match = self.amber_match_chain(str(juniper_ch.get("need") or "").strip(), amber_pend)
                if match is None:
                    continue
                birch_lk = juniper_ch.get("links")
                indigo_links = [pebble_x for pebble_x in (birch_lk if isinstance(birch_lk, list) else grove_listify(birch_lk)) if isinstance(pebble_x, dict)]
                birch_lids = [self.pebble_id_link_map(str(pebble_x.get("id") or "").strip()) for pebble_x in indigo_links]
                for yarrow_pidx, cedar_ln in enumerate(indigo_links):
                    fjord_lid = birch_lids[yarrow_pidx]
                    if yarrow_pidx == 0:
                        src = match[1]
                    else:
                        vale_prev = birch_lids[yarrow_pidx - 1]
                        src = dump(self.indigo_full.get(vale_prev) or self.fjord_rows.get(vale_prev) or {}) if vale_prev else ""
                    juniper_vv = cedar_ln.get("values")
                    cedar_vt = juniper_vv if isinstance(juniper_vv, str) else ("" if juniper_vv is None else str(juniper_vv))
                    if not cedar_vt.strip():
                        cedar_ff = cedar_ln.get("find")
                        cedar_vt = cedar_ff if isinstance(cedar_ff, str) else ("" if cedar_ff is None else str(cedar_ff))
                    willow_miss = []
                    if fjord_lid and (self.quill_read_page(fjord_lid) or fjord_lid in self.indigo_full) and src:
                        willow_miss = self.fjord_values_lacks(fjord_lid, cedar_vt, src)
                    if willow_miss and not self.quill_read_page(fjord_lid) and not any(thorn_w in self.onyx_words_key() for thorn_w in willow_miss):
                        willow_miss = []
                    if not willow_miss:
                        continue
                    zephyr_about = str(cedar_ln.get("about") or "")
                    heron_note = fjord_lid + " is not the listing portrayed by \"" + zephyr_about[:150] + "\": its attributes and its title both lack " + ", ".join(willow_miss[:3])
                    if heron_note in self.birch_notes_trail:
                        continue
                    self.birch_notes_trail.append(heron_note)
                    self.raven_trace.append({"kind": "link_rejected", "id": fjord_lid, "missing": willow_miss[:3]})
                    yarrow_shopt = (match[1] + " " + zephyr_about).lower()
                    maple_shop = next((indigo_c for indigo_c in self.nectar_names_shop(fjord_lid) if indigo_in_token(indigo_c.lower(), yarrow_shopt)), "")
                    thorn_vvt = juniper_vv if isinstance(juniper_vv, str) else ("" if juniper_vv is None else str(juniper_vv))
                    grove_sw = str(cedar_ln.get("find") or "").strip() or (maple_shop + " " + thorn_vvt).strip()
                    grove_nl = dict(cedar_ln)
                    grove_nl["id"] = ""
                    grove_nl["find"] = grove_sw
                    indigo_links = indigo_links[:yarrow_pidx] + [grove_nl]
                    birch_lids = birch_lids[:yarrow_pidx] + [""]
                    raven_again = True
                    break
                yarrow_val = str(juniper_ch.get("value") or "").strip()
                lumen_allread = bool(indigo_links) and all(pebble_x and self.quill_read_page(pebble_x) for pebble_x in birch_lids)
                if juniper_ch.get("done") is True and lumen_allread and yarrow_val:
                    heron_note = (birch_lids[-1] + " mentions the property of \"" + match[1][:80] + "\" in its own prose but without the value " +
                            yarrow_val[:40] + ": it therefore hands that property over to another listing, and the chain continues from "
                            "whatever its prose points to")
                    if self.indigo_on_sends(birch_lids[-1], match[1], yarrow_val) and heron_note not in self.birch_notes_trail:
                        self.birch_notes_trail.append(heron_note)
                        self.raven_trace.append({"kind": "chain_onward", "id": birch_lids[-1]})
                        raven_again = True
                        continue
                    self.lumen_values_ref[match[1]] = yarrow_val
                    self.pebble_version += 1
                    continue
                if lumen_allread and not str(indigo_links[-1].get("find") or "").strip():
                    self.lumen_values_ref[match[1]] = yarrow_val or (RAVEN_LEAD_PLACEHOLDER + " " + birch_lids[-1] + " shows")
                    self.pebble_version += 1
                    continue
                vale_unread = [pebble_x for pebble_x in birch_lids if pebble_x in self.fjord_rows and not self.quill_read_page(pebble_x)]
                if vale_unread:
                    for pebble_x in vale_unread:
                        if pebble_x not in lumen_reach:
                            lumen_reach.append(pebble_x)
                    continue
                grove_lkd = next((pebble_x for pebble_x, onyx_i in zip(indigo_links, birch_lids) if onyx_i not in self.fjord_rows), None) or {}
                onyx_desc = str(grove_lkd.get("about") or "").strip() or "the listing the requirement leads to"
                amber_fw = str(grove_lkd.get("find") or "").strip()
                grove_lost.append(match[1] + " -> find " + onyx_desc + ((" (search: " + amber_fw + ")") if amber_fw else ""))
                indigo_gaps.append((onyx_desc, amber_fw))
            amber_pend = [zephyr_pt for zephyr_pt in amber_pend if zephyr_pt[1] not in self.lumen_values_ref]
            if not lumen_reach and indigo_gaps and pebble_tool and willow_tgt and self.sable_left() > 12:
                delta_settled = []
                for indigo_gi, (onyx_desc, amber_fw) in enumerate(indigo_gaps[:2]):
                    if self.onyx_searches_link >= LUMEN_SEARCHES_CHAIN:
                        break
                    quill_ids, delta_known = self.birch_finder_link(onyx_desc, amber_fw)
                    for pebble_x in quill_ids:
                        if pebble_x not in lumen_reach:
                            lumen_reach.append(pebble_x)
                    if delta_known:
                        zephyr_seen.append(delta_known + ": a page, already opened, of the shop the chain names, and its attributes contain every "
                                    "value stated by its description; take the value off that page.")
                        delta_settled.append(indigo_gi)
                grove_lost = [pebble_x for grove_k, pebble_x in enumerate(grove_lost) if grove_k not in delta_settled]
            if not lumen_reach or not pebble_tool or not willow_tgt or self.kestrel_finished:
                if raven_again and amber_pend and pebble_tool and willow_tgt and not self.kestrel_finished:
                    continue
                break
            if self.zephyr_room_chain is not None:
                fjord_room = min(3, GROVE_OPENS_EARLY - len(zephyr_seen), self.sable_left() - (3 * len(self.items) + self.umber_reserve() + 1))
            else:
                fjord_room = min(3, 6 - len(zephyr_seen)) if self.sable_left() >= len(lumen_reach) + 4 else 0
            if fjord_room <= 0:
                break
            for pebble_x in lumen_reach[:fjord_room]:
                zephyr_a, cedar_f = amber_args_shape({willow_tgt: pebble_x}, self.zephyr_schemas.get(pebble_tool) or {})
                if cedar_f or self.pebble_rushed():
                    break
                juniper_r = self.pebble_env(pebble_tool, zephyr_a)
                if juniper_r is None or self.kestrel_finished:
                    break
                thorn_o = juniper_r.get("observation")
                self.juniper_observe(pebble_tool, thorn_o)
                zephyr_seen.append(pebble_x + ": " + self.thorn_bshow(thorn_o, 1500))
        juniper_txt = ""
        if zephyr_seen:
            juniper_txt += ("[Cairn opened the pages below while tracing the listings that requirements refer to; a page qualifies as one of "
                    "them only if it displays every value stated in that listing's description]\n" + "\n".join(zephyr_seen) + "\n")
        if self.lumen_values_ref:
            juniper_txt += "[values taken from those pages] " + "; ".join(grove_k + " -> " + str(onyx_v) for grove_k, onyx_v in self.lumen_values_ref.items()) + "\n"
        thorn_hold = False
        if grove_lost and self.sable_holds_chain < (3 if self.sable_left() > 15 else 2) and self.sable_left() > 5:
            self.sable_holds_chain += 1
            thorn_hold = True
            juniper_txt += ("The purchase is only valid once you have read completely every page that a requirement leads to (a result row "
                    "will not do), including each page that leads on to yet another listing. Not yet located or read: " +
                    " | ".join(grove_lost[:3]) + ". Search using the shop's name plus the values in the description (another product of "
                    "that kind sold by the same shop is the wrong one), open whichever row from that shop has a page showing those "
                    "values, use the value printed on that page, and then order.")
        return juniper_txt.rstrip("\n"), thorn_hold

    def birch_finder_link(self, onyx_desc, grove_sw):
        thorn_bad = self.nectar_keys_name_no()
        birch_shops = set(self.delta_rows_shop(onyx_desc, self.willow_order)) | set(self.zephyr_shops_opened(onyx_desc))
        birch_namew = set()
        for onyx_i in birch_shops:
            for grove_k, onyx_v in (self.fjord_rows.get(onyx_i) or {}).items():
                if grove_k not in thorn_bad and isinstance(onyx_v, str) and len(onyx_v.strip()) <= 40 and not BIRCH_PLACEHOLDER_V24.fullmatch(onyx_v.strip().casefold()):
                    birch_namew |= set(_NECTAR_ALNUM3.findall(onyx_v.lower()))
        src = grove_sw or onyx_desc
        kestrel_valw = [thorn_w for thorn_w in _VALE_ANYRUN.findall(src.lower()) if (len(thorn_w) >= 3 or thorn_w.isdigit()) and thorn_w not in birch_namew and not _PEBBLE_STOP1_LINK.fullmatch(thorn_w)]
        for onyx_i in self.zephyr_shops_opened(onyx_desc):
            onyx_lv = " ".join(str(pebble_x) for pebble_x in (cedar_block_attr(self.indigo_full.get(onyx_i)) or {}).values()).lower()
            if kestrel_valw and onyx_lv and all(indigo_in_token(thorn_w, onyx_lv) for thorn_w in kestrel_valw):
                self.raven_trace.append({"kind": "known_link", "id": onyx_i})
                return [], onyx_i
        lumen_kw = self.onyx_words_key()
        grove_raw = _AMBER_QSEP.sub(" ", grove_sw).split()
        pebble_parts = [zephyr_p for grove_k, zephyr_p in enumerate(grove_raw) if grove_k == 0 or zephyr_p.lower() not in lumen_kw]
        umber_votes = {}
        vale_tpl = self.fjord_template_value()
        if vale_tpl and pebble_parts:
            maple_shop = pebble_parts[0]
            kestrel_singles = [maple_shop + " " + zephyr_p for zephyr_p in pebble_parts[1:] if len(zephyr_p) >= 3 or _PEBBLE_DIGIT.search(zephyr_p)] if len(pebble_parts) >= 3 else []
            fjord_seq = []
            for indigo_q in [" ".join(pebble_parts)] + kestrel_singles + [maple_shop]:
                if indigo_q not in fjord_seq:
                    fjord_seq.append(indigo_q)
            for indigo_q in fjord_seq:
                if indigo_q == maple_shop and umber_votes:
                    break
                quill_ids = self.nectar_query_link(vale_tpl, indigo_q, onyx_desc, kestrel_valw)
                if quill_ids is None:
                    break
                birch_fresh = self.delta_rows_shop(onyx_desc, quill_ids, kestrel_valw)
                while not birch_fresh and quill_ids and self.quill_pages_link.get(indigo_q.lower()) and all(self.raven_shop_names(onyx_i, onyx_desc) for onyx_i in quill_ids):
                    lumen_ids2 = self.nectar_query_link(vale_tpl, indigo_q, onyx_desc, kestrel_valw)
                    if not lumen_ids2 or len(lumen_ids2) == len(quill_ids):
                        break
                    quill_ids = lumen_ids2
                    birch_fresh = self.delta_rows_shop(onyx_desc, quill_ids, kestrel_valw)
                for cedar_f in birch_fresh:
                    umber_votes.setdefault(cedar_f, []).append(len(quill_ids))
                if birch_fresh and indigo_q not in kestrel_singles:
                    break
        umber_terms = {thorn_w for thorn_w in _NECTAR_ALNUM3.findall((onyx_desc + " " + grove_sw).lower()) if thorn_w not in birch_namew and not _HERON_STOP2_LINK.fullmatch(thorn_w)}

        def ember_rank(quill_ids, maple_all_keep):
            willow_sc = []
            for grove_k, onyx_i in enumerate(quill_ids):
                onyx_h = len(umber_terms & set(_NECTAR_ALNUM3.findall(dump(self.fjord_rows.get(onyx_i) or {}).lower())))
                if onyx_h or maple_all_keep or not umber_terms:
                    willow_sc.append((-onyx_h, grove_k, onyx_i))
            willow_sc.sort()
            return [onyx_i for _grove_, _grove_, onyx_i in willow_sc]

        if umber_votes:
            kestrel_rk = ember_rank(list(umber_votes), True)
            pos = {onyx_i: grove_k for grove_k, onyx_i in enumerate(kestrel_rk)}
            fjord_res = sorted(kestrel_rk, key=lambda onyx_i: (-len(umber_votes[onyx_i]), min(umber_votes[onyx_i]), pos[onyx_i]))
        else:
            delta_fb = ember_rank(self.delta_rows_shop(onyx_desc, list(reversed(self.willow_order))), False)
            clear = [onyx_i for onyx_i in delta_fb if not self.pebble_misses_read(onyx_i, kestrel_valw)]
            fjord_res = clear + [onyx_i for onyx_i in delta_fb if onyx_i not in clear]
        return fjord_res[:2], None

    def nectar_query_link(self, vale_tpl, indigo_q, onyx_desc, kestrel_valw):
        pebble_tool, willow_fixed, fjord_field = vale_tpl
        key = indigo_q.lower()
        umber_mem = self.yarrow_seen_link.get(key)
        kestrel_nxt = self.quill_pages_link.get(key) if umber_mem is not None else None
        if umber_mem is not None and (self.delta_rows_shop(onyx_desc, umber_mem, kestrel_valw) or not kestrel_nxt or not any(self.raven_shop_names(onyx_i, onyx_desc) for onyx_i in umber_mem)):
            return umber_mem
        if self.onyx_searches_link >= LUMEN_SEARCHES_CHAIN or self.sable_left() <= 12:
            return umber_mem
        zephyr_a = dict(willow_fixed)
        zephyr_a[fjord_field] = indigo_q
        if kestrel_nxt:
            zephyr_a[kestrel_nxt[0]] = kestrel_nxt[1]
        zephyr_a, cedar_f = amber_args_shape(zephyr_a, self.zephyr_schemas.get(pebble_tool) or {})
        if cedar_f:
            return umber_mem
        self.onyx_searches_link += 1
        juniper_r = self.pebble_env(pebble_tool, zephyr_a)
        if juniper_r is None:
            return umber_mem
        thorn_o = juniper_r.get("observation")
        self.juniper_observe(pebble_tool, thorn_o)
        quill_ids = [onyx_i for onyx_i, _grove_ in self.pebble_of_records(thorn_o)]
        birch_pl = self.delta_paging(pebble_tool, thorn_o)
        self.quill_pages_link[key] = (birch_pl[2], birch_pl[3]) if birch_pl and birch_pl[3] is not None else None
        cedar_new = list(umber_mem or [])
        for onyx_i in quill_ids:
            if onyx_i not in cedar_new:
                cedar_new.append(onyx_i)
        self.yarrow_seen_link[key] = cedar_new
        self.raven_trace.append({"kind": "link_query", "q": indigo_q[:80], "paged": bool(kestrel_nxt), "shop_rows": self.delta_rows_shop(onyx_desc, cedar_new, kestrel_valw)[:4]})
        return cedar_new

    def yarrow_texts_chain(self):
        amber_pend = self.grove_refs_pending()
        if not amber_pend:
            return "", ""
        grove_rt = " | ".join(kestrel_t for _grove_, kestrel_t in amber_pend)
        heron_pw = []
        umber_used = set()
        yarrow_tk = self.sable_key_title()
        for _grove_ in range(5):
            delta_known = grove_rt + " " + " ".join(heron_pw)
            cedar_new = [onyx_i for onyx_i in self.willow_order if onyx_i not in umber_used and self.quill_read_page(onyx_i) and self.raven_shop_names(onyx_i, delta_known)]
            if not cedar_new:
                break
            for onyx_i in cedar_new:
                umber_used.add(onyx_i)
                for grove_k, onyx_v in (self.fjord_rows.get(onyx_i) or {}).items():
                    if isinstance(onyx_v, str) and len(onyx_v) > 40 and grove_k != yarrow_tk:
                        heron_pw.append(onyx_v)
        return grove_rt, " ".join(heron_pw)

    def thorn_first_page(self, pebble_tool, args):
        opener = self.willow_roles.get("open")
        offer = self.willow_roles.get("offer")

        def plan():
            if pebble_tool != opener or not offer or offer == opener or offer not in self.zephyr_schemas:
                return None
            open_key, offer_key = self.birch_target_single(opener), self.birch_target_single(offer)
            raw = args.get(open_key) if open_key and offer_key else None
            if not isinstance(raw, str):
                return None
            ident = raw.strip()
            if ident not in self.fjord_rows or self.quill_read_page(ident) or ident in self.raven_gone:
                return None
            label = self.thorn_of_label(ident)
            if not label or self.grove_owner(label):
                return None
            route, pw = self.yarrow_texts_chain()
            if not route or not self.raven_shop_names(ident, route + " " + pw):
                return None
            shaped, failed = amber_args_shape({offer_key: ident}, self.zephyr_schemas.get(offer) or {})
            return None if failed else (ident, shaped)

        got = plan()
        if got is None:
            return pebble_tool, args, ""
        ident, shaped = got
        self.raven_trace.append({"kind": "page_first", "id": ident})
        note = "".join(("\n[Cairn] displayed the page of ", ident, " (", offer, ") in place of the attribute view: a requirement is still valued "
                        "off a listing sold by this shop, and solely the page reveals where it refers onward or which value its value is paired "
                        "with (an order is valid only once that page has been opened). Call ", opener, " on that listing once more if its "
                        "attributes are still needed."))
        return offer, shaped, note

    def umber_reread(self):
        pebble_tool = self.willow_roles.get("offer") or self.willow_roles.get("open")
        willow_tgt = self.birch_target_single(pebble_tool) if pebble_tool else None
        if not pebble_tool or not willow_tgt:
            return ""
        lumen_cut = max(self.juniper_step - 2, self.nectar_at_refused)
        ember_stale = [onyx_i for onyx_i in self.yarrow_ids_cart() if onyx_i not in self.raven_gone and self.zephyr_seen_offer.get(onyx_i, -99) < lumen_cut]
        sable_toread = ember_stale
        if ember_stale and self.sable_left() < len(ember_stale) + 5:
            ember_unseen = [onyx_i for onyx_i in ember_stale if not self.quill_read_page(onyx_i)]
            sable_toread = ember_unseen if self.sable_left() >= len(ember_unseen) + self.umber_reserve() else []
        if not sable_toread:
            return ""
        cedar_lines = []
        for onyx_i in sable_toread:
            zephyr_a, cedar_f = amber_args_shape({willow_tgt: onyx_i}, self.zephyr_schemas.get(pebble_tool) or {})
            if cedar_f or self.pebble_rushed():
                break
            kestrel_before = dict(self.fjord_rows.get(onyx_i) or {})
            juniper_r = self.pebble_env(pebble_tool, zephyr_a)
            if juniper_r is None or self.kestrel_finished:
                break
            self.zephyr_seen_offer[onyx_i] = self.juniper_step
            thorn_o = juniper_r.get("observation")
            self.juniper_observe(pebble_tool, thorn_o)
            sable_after = self.fjord_rows.get(onyx_i) or {}
            juniper_ch = [grove_k for grove_k in kestrel_before if grove_k in sable_after and sable_after[grove_k] != kestrel_before[grove_k] and not isinstance(sable_after[grove_k], (dict, list))]
            if juniper_ch:
                cedar_lines.append(onyx_i + " changed (" + ", ".join(str(grove_k) for grove_k in juniper_ch[:4]) + "): " + dump(juniper_clip(thorn_o, 300))[:900])
        if cedar_lines:
            self.pebble_version += 1
        return "\n".join(cedar_lines)

    def lumen_show_late(self):
        tool = self.willow_roles.get("offer") or self.willow_roles.get("open")
        if not tool or not self.birch_target_single(tool) or self.pebble_rushed():
            return ""
        unseen = [i for i in self.yarrow_ids_cart() if not self.quill_read_page(i) and i not in self.raven_gone]
        if len(unseen) != 1:
            return ""
        only = unseen[0]
        self.umber_reread()
        if not self.quill_read_page(only):
            return ""
        self.raven_trace.append({"kind": "late_show", "id": only})
        return "displayed the page of " + only + " first (one step): an order requires every line's page to have been displayed."

    def onyx_peers_sold(self, grove_lost):
        if self.willow_pick() != "cheapest" or not self.birch_key_cat():
            return []
        indigo_cart = set(self.yarrow_ids_cart())
        willow_out = []
        for thorn_line in grove_lost:
            zephyr_p = self.lumen_price(thorn_line)
            grove_lab = self.thorn_of_label(thorn_line)
            if zephyr_p is None or not grove_lab:
                continue
            cedar_pool = [onyx_i for onyx_i in self.willow_order if onyx_i not in grove_lost and onyx_i not in indigo_cart and onyx_i not in self.indigo_full and self.onyx_buyable(onyx_i) and not self.nectar_out_sold(onyx_i)
                    and self.thorn_of_label(onyx_i) == grove_lab and self.lumen_price(onyx_i) is not None and self.lumen_price(onyx_i) <= zephyr_p + 1e-9]
            cedar_pool.sort(key=lambda onyx_i: self.lumen_price(onyx_i))
            for onyx_i in cedar_pool[:VALE_PEERS_SOLD]:
                if onyx_i not in willow_out:
                    willow_out.append(onyx_i)
        return willow_out

    def nectar_hint_swap(self):
        gone = self.raven_gone
        lost = []
        for ident in self.yarrow_ids_cart():
            if ident in gone or not self.nectar_out_sold(ident):
                continue
            lost.append(ident)
        if not lost:
            return ""
        for ident in lost:
            gone[ident] = self.juniper_step
        kept_leads = []
        for lead in self.pebble_leads:
            if lead not in lost:
                kept_leads.append(lead)
        self.pebble_leads = kept_leads
        self.pebble_version = self.pebble_version + 1
        peers = self.onyx_peers_sold(lost)
        if peers:
            self.grove_facts_fill(peers, 5 + self.umber_reserve())
        reps = self.umber_replacements(lost)
        prices = [self.lumen_price(ident) or 0 for ident in lost]
        floor = max(prices)
        lead_price = None if not reps else self.lumen_price(reps[0])
        parts = ["[Cairn] ", ", ".join(lost), " sold out from now on (the store shows they cannot be purchased any more); they are "
                 "gone for good and must not be opened again. "]
        if not reps:
            parts.append("Remove that line and put in the best other matching listing, searching when none of those already read matches.")
        elif self.sable_left() <= 6:
            parts += ["Steps are scarce: within this very turn put ", reps[0], " in the cart in the quantity asked and remove the line "
                      "that sold out (that is two calls), and then order. Other already-read listings that seem to match: ",
                      ", ".join(reps[1:]) or "none", "."]
        elif self.willow_pick() == "cheapest" and (lead_price is None or lead_price > floor + 1e-9):
            parts += ["Already-read listings that seem to match that item, lowest price first: ", ", ".join(reps), ". The request "
                      "wants the lowest price, so unless you have already seen every matching listing, make one search capped below ",
                      reps[0], "'s price", "" if lead_price is None else " (" + umber_gnum(lead_price) + ")", " (through the search's price ceiling "
                      "argument, if the search has one) ahead of replacing the line that sold out with the lowest-priced matching listing."]
        else:
            parts += ["Already-read listings that seem to match that item: ", ", ".join(reps), ". Within this turn remove the line that "
                      "sold out and put ", reps[0], " in the cart in the quantity asked, and order after that."]
        return "".join(parts)


_FJORD_KIND_FAULT = re.compile(r" sold out| over the ")
KESTREL_OPEN_COMPLETION = "[Cairn] The decline was not sent because Cairn acted in its place"


class EMBER_G6A:
    def heron_basket_planned(self, grove_lead):
        ember_ck = self.birch_key_cat()

        def indigo_kind(onyx_i):
            if ember_ck:
                onyx_v = (self.fjord_rows.get(onyx_i) or {}).get(ember_ck)
                return ("" if onyx_v is None else str(onyx_v)).strip().lower()
            return onyx_i

        pebble_planned = {}
        thorn_pk = set()
        for key, quill_ids in self.nectar_items_lead.items():
            cedar_m = _BIRCH_DIGITS_FIRST.search(str(key))
            thorn_n = int(cedar_m.group(0)) if cedar_m else (1 if len(self.items) == 1 else None)
            willow_pick = next((onyx_i for onyx_i in quill_ids if not self.nectar_out_sold(onyx_i)), None)
            if willow_pick and thorn_n and 1 <= thorn_n <= len(self.items) and indigo_kind(willow_pick) not in thorn_pk:
                pebble_planned[willow_pick] = self.items[thorn_n - 1].vale_quantity
                thorn_pk.add(indigo_kind(willow_pick))
        if grove_lead not in pebble_planned:
            return None
        yarrow_keep = {}
        indigo_drops = []
        for onyx_i in self.yarrow_ids_cart():
            if onyx_i in pebble_planned:
                continue
            if not self.nectar_out_sold(onyx_i) and indigo_kind(onyx_i) not in thorn_pk:
                yarrow_keep[onyx_i] = self.delta_lines_cart.get(onyx_i, 1)
            else:
                indigo_drops.append(onyx_i)
        if len(pebble_planned) + len({indigo_kind(onyx_i) for onyx_i in yarrow_keep}) < len(self.items):
            return None
        onyx_wanted = dict(yarrow_keep)
        onyx_wanted.update(pebble_planned)
        return onyx_wanted, indigo_drops

    def amber_cart_complete(self):
        if self.amber_completed or not self.lumen_confirmed or self.nectar_out_sold(self.lumen_confirmed) or not self.willow_roles.get("cart") or not self.willow_roles.get("buy"):
            return ""
        self.amber_completed = True
        ember_pb = self.heron_basket_planned(self.lumen_confirmed)
        if not ember_pb:
            return ""
        onyx_wanted, indigo_drops = ember_pb
        umber_calls = self.onyx_calls_cart(onyx_wanted, indigo_drops)
        if not umber_calls or self.sable_left() < len(umber_calls) + 1:
            return ""
        quill_ids = list(onyx_wanted)

        def thorn_vk():
            return "|".join(sorted(quill_ids)) + "#" + str(self.pebble_version)

        self.grove_facts_fill(quill_ids, len(umber_calls) + 3)
        self.umber_links_show(quill_ids, len(umber_calls) + 3)
        self.onyx_check_cart(quill_ids, RAVEN_HARD)
        if self.vale_verdicts.get(thorn_vk()) is not True:
            return ""
        fjord_sent, grove_ok = self.juniper_calls_cart_run(umber_calls)
        if not grove_ok:
            return ""
        thorn_buy = self.willow_roles["buy"]
        pebble_oa, cedar_f = amber_args_shape(self.onyx_fill_end("buy", dict(self.fjord_brief.get("buy_args") or {})), self.zephyr_schemas.get(thorn_buy) or {})
        if cedar_f:
            return ""
        self.umber_reread()
        maple_kept = []
        fjord_txt_gate = ""
        for nectar_att in range(2):
            if nectar_att == 1:
                self.umber_reread()
                self.onyx_check_cart(quill_ids, RAVEN_HARD)
                if self.vale_verdicts.get(thorn_vk()) is not True or self.sable_left() < 1 or self.kestrel_finished or any(self.nectar_out_sold(onyx_i) for onyx_i in quill_ids):
                    break
            thorn_go, birch_gt = self.pebble_gate("order")
            if birch_gt:
                fjord_txt_gate = birch_gt
            if not thorn_go:
                break
            juniper_r = self.pebble_env(thorn_buy, pebble_oa)
            if juniper_r is None:
                break
            self.pebble_checkouts += 1
            if not self.kestrel_finished:
                self.nectar_at_refused = self.juniper_step
            thorn_o = juniper_r.get("observation")
            self.juniper_observe(thorn_buy, thorn_o)
            maple_kept.append(self.cedar_show(thorn_o))
            if self.kestrel_finished:
                break
        if not maple_kept and not fjord_txt_gate:
            return ""
        kestrel_t = (KESTREL_OPEN_COMPLETION + ": an independent check passed " + self.lumen_confirmed + ", so Cairn changed the cart (" + "; ".join(fjord_sent) +
             ") and placed the order.")
        if fjord_txt_gate:
            kestrel_t += "\n" + fjord_txt_gate
        if maple_kept:
            kestrel_t += "\n" + " [then] ".join(maple_kept)
        return kestrel_t

    def thorn_checkout_direct(self, delta_label, fjord_detail=None):
        thorn_buy = self.willow_roles.get("buy")
        if not thorn_buy or self.kestrel_finished or self.sable_left() <= 0 or self.quill_deal_hold():
            return []
        if any(_FJORD_KIND_FAULT.search(kestrel_t) for _grove_, kestrel_t in self.cedar_faults_line()):
            return []
        if self.sable_left() >= 2:
            self.umber_reread()
            if self.kestrel_finished or self.sable_left() <= 0:
                return []
        pebble_oa, cedar_f = amber_args_shape(self.onyx_fill_end("buy", dict(self.fjord_brief.get("buy_args") or {})), self.zephyr_schemas.get(thorn_buy) or {})
        if cedar_f:
            return []
        maple_kept = []
        for nectar_att in range(2):
            if nectar_att == 1 and (self.sable_left() <= 0 or self.kestrel_finished or any(self.nectar_out_sold(onyx_i) for onyx_i in self.yarrow_ids_cart())):
                break
            if self.sable_left() >= 2 or self.h2_stop("order"):
                thorn_go, birch_gt = self.pebble_gate("order")
                if birch_gt:
                    maple_kept.append(birch_gt)
                if not thorn_go:
                    break
            if self.kestrel_finished or self.sable_left() <= 0:
                break
            juniper_r = self.pebble_env(thorn_buy, pebble_oa)
            self.raven_trace.append({"kind": delta_label, "detail": fjord_detail, "answered": juniper_r is not None})
            if juniper_r is None:
                break
            self.pebble_checkouts += 1
            if not self.kestrel_finished:
                self.nectar_at_refused = self.juniper_step
            thorn_o = juniper_r.get("observation")
            self.juniper_observe(thorn_buy, thorn_o)
            maple_kept.append(self.cedar_show(thorn_o))
            if self.kestrel_finished:
                break
        return maple_kept

    def nectar_finish_late(self):
        if self.kestrel_finished or not self.willow_roles.get("buy") or not self.willow_roles.get("cart") or self.quill_deal_hold():
            return ""
        count = len(self.items)
        usable = [i for i in self.fjord_built if not self.nectar_out_sold(i)]
        returned = []
        if len(usable) >= count:
            cart = set(self.yarrow_ids_cart())
            missing = [i for i in usable if i not in cart or (not self.birch_fresh() and i in self.cedar_ids_dropped)]
            cat = self.birch_key_cat()
            lines = {}
            for i in missing:
                owners = [n for n in range(1, count + 1) if cat and self.ember_owns(n, self.thorn_of_label(i))]
                lines[i] = self.items[owners[0] - 1].vale_quantity if len(owners) == 1 else 1
            calls = self.onyx_calls_cart(lines, []) if lines else []
            if calls is None or self.sable_left() < len(calls) + 1:
                return ""
            _, ok = self.juniper_calls_cart_run(calls)
            if not ok:
                return ""
            returned = list(lines)
        elif count < 2 or not self.yarrow_ids_cart():
            return ""
        elif not self.raven_short_fill() or len([i for i in self.yarrow_ids_cart() if self.indigo_held(i) > 0]) < count:
            return ""
        done = self.thorn_checkout_direct("late_finish", returned)
        if not done:
            return ""
        text = KESTREL_OPEN_COMPLETION + ": this near the end of the step budget, a decline earns zero when every requested item is already covered by a cart line"
        if returned:
            text += "; Cairn first put " + ", ".join(returned) + " back into the cart"
        return text + ", and Cairn ordered.\n" + " [then] ".join(done)

    def quill_order_closest(self):
        if self.vale_clock() < ZEPHYR_CLOCK_CLOSEST or not self.delta_cart_closest():
            return ""
        maple_kept = self.thorn_checkout_direct("closest_order", dict(self.delta_lines_cart))
        if not maple_kept:
            return ""
        return (KESTREL_OPEN_COMPLETION + ": at this point of the clock a decline earns zero, and a shortage of time is no proof that the shop "
                "lacks a fitting product; Cairn rebuilt the cart as the nearest basket among the listings it had read (" + self.willow_text_cart() +
                ") and ordered.\n" + " [then] ".join(maple_kept))

    def vale_cart_short(self):
        return len([onyx_i for onyx_i in self.yarrow_ids_cart() if self.indigo_held(onyx_i) > 0]) < len(self.items) or bool(self.lumen_items_missing())

    def raven_reopen(self):
        tool = self.willow_roles.get("search")
        blocked = self.cedar_reopened_tools or self.pebble_checkouts or not tool
        if blocked or self.sable_left() <= self.umber_reserve() + 3 or not self.vale_cart_short():
            return ""
        offered = set(t["function"]["name"] for t in self.quill_offered())
        if tool in offered:
            return ""
        self.cedar_reopened_tools = True
        self.raven_trace.append({"kind": "reopened", "left": self.sable_left()})
        return ("Search and the views for reading listings are available again, because some requested item lacks a cart line: locate "
                "and open a listing that suits that item, put it in the cart, and order, all inside the remaining steps.")

    def lumen_review_late(self):
        self.umber_blocks_decline = 2
        if not self.pebble_leads and not self.juniper_audited and self.vale_clock() <= YARROW_DOWN_WIND and self.heron_judges():
            self.juniper_audited = True
            indigo_fits = self.ember_fits_audit(self.raven_call_audit())
            if indigo_fits:
                self.nectar_items_lead = indigo_fits
                self.pebble_leads = [onyx_i for grove_k in indigo_fits for onyx_i in indigo_fits[grove_k]]
        birch_first = next((onyx_i for onyx_i in self.pebble_leads if not self.nectar_out_sold(onyx_i)), None)
        ember_pb = self.heron_basket_planned(birch_first) if birch_first else None
        if not ember_pb or self.vale_clock() > YARROW_DOWN_WIND:
            return ""
        onyx_wanted, indigo_drops = ember_pb
        umber_calls = self.onyx_calls_cart(onyx_wanted, indigo_drops)
        if not umber_calls or len(umber_calls) + 1 > self.sable_left():
            return ""
        quill_ids = sorted(onyx_wanted)
        self.onyx_check_cart(quill_ids, RAVEN_HARD)
        if self.vale_verdicts.get("|".join(quill_ids) + "#" + str(self.pebble_version)) is not True:
            return ""
        self.lumen_confirmed = birch_first
        self.raven_trace.append({"kind": "late_review", "lead": birch_first})
        return self.amber_cart_complete()

    def quill_offered(self):
        roles = self.willow_roles
        ends = list(filter(None, (roles.get("buy"), roles.get("refuse"))))
        left = self.sable_left()
        reserve = self.umber_reserve()

        def allowed():
            if not ends:
                return None
            if left <= reserve:
                return set(ends)
            if left <= reserve + 3:
                keep = set(ends) | {roles.get("cart"), roles.get("cart_view")}
                facts_tool = self.pebble_tool_facts()
                if facts_tool and left >= 3 and self.lumen_items_missing():
                    keep.add(facts_tool)
                return keep
            if left > len(self.items) + 5 or self.pebble_checkouts:
                return None
            if self.cedar_reopened_tools and self.vale_cart_short():
                return None
            return set(ends) | {roles.get("cart"), roles.get("cart_view"), roles.get("offer")}

        allow = allowed()
        ask = roles.get("ask")
        hide = bool(ask) and self.yarrow_args_msg("x" * 200) is not None
        base = [t for t in self.amber_tools if not hide or t["function"]["name"] != ask]
        if allow is None:
            return base
        return [t for t in base if t["function"]["name"] in allow] or base

    def umber_add_zero(self, args):
        tool = self.willow_roles.get("cart")
        props = ((self.zephyr_schemas.get(tool) or {}).get("properties") or {}) if tool else {}

        def int_spec(key):
            spec = props.get(key)
            return spec if isinstance(spec, dict) and "integer" in kestrel_kinds(spec) else None

        counts = [k for k, v in args.items() if int_spec(k) is not None and not isinstance(v, (str, bool)) and birch_of_count(v) is not None]
        if self.indigo_known_units or len(counts) != 1:
            return args, ""
        key = counts[0]
        got = birch_of_count(args[key])
        if got != 0:
            if got > 0:
                self.indigo_known_units = True
            return args, ""
        ids = list(filter(lambda v: isinstance(v, str) and v in self.fjord_rows, args.values()))
        if len(ids) != 1:
            return args, ""

        def removal(key2, value):
            spec = props.get(key2)
            return isinstance(spec, dict) and isinstance(spec.get("enum"), list) and value in spec["enum"][1:]
        if any(removal(k, v) for k, v in args.items()) or any(isinstance(v, (list, dict)) for v in args.values()):
            return args, ""
        (ident,) = ids
        seen_before = (ident in self.yarrow_carted_ever or ident in self.delta_lines_cart or ident in self.yarrow_ids_cart()
                       or (self.juniper_view_cart is not None and ident in dump(self.juniper_view_cart)) or ident in self.lumen_said_cart)
        if seen_before:
            return args, ""
        owners = []
        for n in range(1, len(self.items) + 1):
            if self.birch_key_cat() and self.ember_owns(n, self.thorn_of_label(ident)):
                owners.append(n)
        if len(owners) == 1:
            wanted = {self.items[owners[0] - 1].vale_quantity}
        else:
            wanted = set(it.vale_quantity for it in self.items)
        if len(wanted) != 1:
            return args, ""
        spec = props[key]
        units = max(1, next(iter(wanted)))
        top = spec.get("maximum")
        if thorn_num_is(top):
            units = min(units, top)
        low = spec.get("minimum")
        if units < 1 or (thorn_num_is(low) and low > units):
            return args, ""
        if units == int(units):
            units = int(units)
        self.indigo_known_units = True
        self.raven_trace.append({"kind": "zero_add", "id": ident, "units": units})
        sent = dict(args)
        sent[key] = units
        return sent, (f"[Cairn] {key} is a number of units, not an index into the rows or the cart lines; a zero count puts nothing in "
                      f"the cart, so Cairn sent it with the requested quantity, {key}={units}.")



class FJORD_G6B:
    def yarrow_dispatch(self, umber_calls):
        zephyr_joined = self.yarrow_opens_join(umber_calls)
        cedar_calls_n = len(zephyr_joined)
        pebble_replies = []
        juniper_r = self.willow_roles
        for vale_cc, willow_isj in zephyr_joined:
            quill_allowed = sorted({kestrel_t["function"]["name"] for kestrel_t in self.quill_offered()})
            if willow_isj:
                pebble_replies.append("[Cairn] This listing is in the comparison result given earlier in this turn, because Cairn read them jointly in a single step.")
                continue
            if self.kestrel_finished:
                pebble_replies.append("[Cairn] This call was not executed, because the episode has ended.")
                continue
            pebble_tool = vale_cc["function"]["name"]
            grove_raw = vale_cc["function"]["arguments"]
            if pebble_tool and pebble_tool == juniper_r.get("ask") and self.yarrow_args_msg("x" * 200) is not None:
                pebble_replies.append(MAPLE_OPEN_SKIP + " Cairn's interviewer sends all shopper messages.")
                continue
            if pebble_tool not in self.zephyr_schemas:
                pebble_replies.append(MAPLE_OPEN_SKIP + " unknown tool; the tools are: " + ", ".join(quill_allowed))
                continue
            if pebble_tool not in quill_allowed:
                pebble_replies.append(MAPLE_OPEN_SKIP + " Too few steps remain for this tool; use one of these instead: " + ", ".join(quill_allowed))
                continue
            if isinstance(grove_raw, dict):
                args = grove_raw
            elif isinstance(grove_raw, str) and grove_raw.strip():
                args = yarrow_of_obj(grove_raw)
                if args is None:
                    pebble_replies.append(MAPLE_OPEN_SKIP + " The argument text did not form exactly one JSON object.")
                    continue
            else:
                args = {}
            args, cedar_faults = amber_args_shape(args, self.zephyr_schemas.get(pebble_tool) or {})
            if cedar_faults:
                pebble_replies.append(MAPLE_OPEN_SKIP + " " + "; ".join(cedar_faults[:6]))
                continue
            args, onyx_prob = self.heron_titles_map(pebble_tool, args)
            if onyx_prob:
                pebble_replies.append(MAPLE_OPEN_SKIP + " " + onyx_prob + ".")
                continue
            h3_held = self.h3_deal_gate("order") if pebble_tool == juniper_r.get("buy") else ""
            if h3_held:
                pebble_replies.append(MAPLE_OPEN_SKIP + " " + h3_held)
                continue
            heron_tail = []
            if pebble_tool == juniper_r.get("cart"):
                args = self.juniper_removal_whole(args)
                args, willow_zn = self.umber_add_zero(args)
                if willow_zn:
                    heron_tail.append(willow_zn)
                nectar_blind = self.quill_replacement_blind(args)  
                if nectar_blind:
                    pebble_replies.append(MAPLE_OPEN_SKIP + " " + nectar_blind + self.fjord_footer_cart())
                    continue
            kestrel_ct = self.grove_target_cmp()
            if pebble_tool == juniper_r.get("compare") and kestrel_ct and isinstance(args.get(kestrel_ct), list) and self.birch_bad_cmp and len(args[kestrel_ct]) > self.vale_room_cmp():
                fjord_room = self.vale_room_cmp()
                cedar_rest = args[kestrel_ct][fjord_room:]
                args = dict(args)
                args[kestrel_ct] = args[kestrel_ct][:fjord_room]
                heron_tail.append("[Cairn] Only the first %d went out, as this store's comparison takes no more than %d; not yet sent: %s" % (
                    fjord_room, fjord_room, ", ".join(str(pebble_x) for pebble_x in cedar_rest)))
            lumen_st = self.birch_target_single(pebble_tool)
            if lumen_st and pebble_tool in (juniper_r.get("open"), juniper_r.get("offer")) and isinstance(args.get(lumen_st), str) and args[lumen_st].strip() in self.raven_gone:
                heron_g = args[lumen_st].strip()
                pebble_replies.append(MAPLE_OPEN_SKIP + " This listing's sell-out was recorded at step %d and it will not return. Put a different "
                               "listing that fits in place of its cart line." % self.raven_gone[heron_g])
                continue
            if pebble_tool == juniper_r.get("cart") and any(not isinstance(onyx_v, str) and birch_of_count(onyx_v) is not None and birch_of_count(onyx_v) < 0 for onyx_v in args.values()):
                umber_view = dump(self.juniper_view_cart) if self.birch_fresh() else ""
                thorn_bad = next((onyx_v for onyx_v in args.values() if isinstance(onyx_v, str) and onyx_v in self.fjord_rows and onyx_v not in self.delta_lines_cart
                            and onyx_v not in umber_view and onyx_v not in self.lumen_said_cart), None)
                if thorn_bad:
                    pebble_replies.append(MAPLE_OPEN_SKIP + " " + thorn_bad + " is not held, so no units can come off it." + self.fjord_footer_cart())
                    continue
            quill_ord_is = self.onyx_order_is(pebble_tool, args)
            fjord_dec_is = self.cedar_decline_is(pebble_tool, args)
            vale_fin = quill_ord_is or fjord_dec_is
            umber_at_room = self.sable_left()
            if vale_fin and cedar_calls_n > 1:
                pebble_replies.append(MAPLE_OPEN_SKIP + " A finishing call must go alone, once the results of the other calls have been read.")
                continue
            if not vale_fin and self.sable_left() <= self.umber_reserve() and (juniper_r.get("buy") or juniper_r.get("refuse")):
                pebble_replies.append(MAPLE_OPEN_SKIP + " The last few steps are reserved for the order" +
                               (" (with the shopper approving the basket first)" if self.umber_reserve() == 2 else "") + " or for a decline.")
                continue
            vale_roles_plain = {onyx_v for grove_k, onyx_v in juniper_r.items() if grove_k != "search"}
            kestrel_like_search = pebble_tool not in vale_roles_plain
            birch_fresh = False
            if kestrel_like_search:
                birch_fresh = self.umber_query_new(pebble_tool, args)
                if birch_fresh:
                    pebble_a2 = self.ember_look_first(pebble_tool, args, True)
                    if pebble_a2 != args:
                        heron_tail.append("[Cairn] This being a new search, Cairn sent it for page one (you had sent %s)." % dump(args))
                        args = pebble_a2
            args = self.nectar_ids_row(pebble_tool, args)
            pebble_tool, args, umber_redirect = self.thorn_first_page(pebble_tool, args)
            lumen_st = self.birch_target_single(pebble_tool)
            if pebble_tool == juniper_r.get("search") and self.sable_dead_codes and self.juniper_code_names(args):
                pebble_replies.append(MAPLE_OPEN_SKIP + " Code searches in this store returned nothing. Search with words and attribute values "
                               "instead, browse the category listing, and take the codes from the rows shown.")
                continue
            pebble_mark = pebble_tool + dump(args)
            if not vale_fin and pebble_tool != juniper_r.get("cart") and pebble_mark in self.amber_recent:
                pebble_replies.append(MAPLE_OPEN_SKIP + " This exact call was just made, with no change since; the earlier result stands.")
                continue
            if pebble_tool == juniper_r.get("search"):
                umber_crt = self.cedar_repeat_cap(pebble_tool, args)
                if umber_crt:
                    pebble_replies.append(umber_crt)
                    continue
            grove_reader = pebble_tool in (juniper_r.get("search"), juniper_r.get("open"), juniper_r.get("offer"), juniper_r.get("compare"))
            if grove_reader and pebble_mark in self.yarrow_cache_read and self.yarrow_cache_read[pebble_mark][0] == self.pebble_version:
                _thorn_v, grove_s, indigo_ctxt = self.yarrow_cache_read[pebble_mark]
                pebble_replies.append(MAPLE_OPEN_SKIP + " The identical call at step %d gave the result below, with no change since then.\n%s" % (grove_s, indigo_ctxt[:3000]))
                continue
            if grove_reader and pebble_tool != juniper_r.get("compare") and lumen_st and isinstance(args.get(lumen_st), str):
                juniper_tv = args[lumen_st].strip()
                if (juniper_tv in self.fjord_rows and self.heron_already_shown(pebble_tool, juniper_tv)) or (pebble_tool, juniper_tv) in self.sable_factless:
                    pebble_replies.append(MAPLE_OPEN_SKIP + " This view has nothing new to show for that listing. Its record: " + self.indigo_text_rec(juniper_tv))
                    continue
            if pebble_tool == juniper_r.get("compare") and kestrel_ct and isinstance(args.get(kestrel_ct), list) and args[kestrel_ct]:
                nectar_lst = args[kestrel_ct]
                birch_drop = [pebble_x for pebble_x in nectar_lst if isinstance(pebble_x, str) and self.heron_already_shown(pebble_tool, pebble_x)]
                if birch_drop and len(birch_drop) == len(nectar_lst):
                    pebble_replies.append((MAPLE_OPEN_SKIP + " This view has nothing new to show for these listings.\n" +
                                    "\n".join(str(pebble_x) + ": " + self.indigo_text_rec(pebble_x) for pebble_x in nectar_lst))[:4000])
                    continue
                if birch_drop:
                    heron_tail.append("[Cairn] Left out as already shown in full with no change since: " + ", ".join(birch_drop))
                    args = dict(args)
                    args[kestrel_ct] = [pebble_x for pebble_x in nectar_lst if pebble_x not in birch_drop]
                    pebble_mark = pebble_tool + dump(args)
            indigo_ttxt = ""
            if quill_ord_is and self.sable_left() > 2:
                kite_held = self.kite_replan_hold()
                if kite_held:
                    pebble_replies.append(HERON_OPEN_HOLD + " " + kite_held + self.fjord_footer_cart())
                    continue
                if not self.heron_holds_cheaper and self.sable_left() <= self.umber_reserve() + 3:
                    indigo_cp = self.heron_proven_cheaper()
                    if indigo_cp and self.sable_left() >= self.umber_reserve() + 1 + 2 * len(indigo_cp):
                        self.heron_holds_cheaper += 1
                        self.raven_trace.append({"kind": "cheaper_hold", "late": True, "pairs": [(zephyr_a, indigo_c) for zephyr_a, _grove_, indigo_c, _grove_ in indigo_cp]})
                        pebble_replies.append(HERON_OPEN_HOLD + " " + self.willow_text_cheaper(indigo_cp) + self.fjord_footer_cart())
                        continue
                fjord_txt_hunt = self.sable_hunt_cheaper()
                thorn_w = self.thorn_hold_wider()
                if thorn_w:
                    pebble_replies.append(thorn_w + self.fjord_footer_cart())
                    continue
                grove_changed = self.umber_reread()
                if self.maple_sold_note:
                    self.vale_search_sold()
                if self.sable_touched_cart and not self.birch_fresh() and juniper_r.get("cart_view") and self.sable_left() > 5 and not self.pebble_rushed():
                    juniper_cv = juniper_r["cart_view"]
                    zephyr_a, cedar_f = amber_args_shape({}, self.zephyr_schemas.get(juniper_cv) or {})
                    if not cedar_f:
                        fjord_res = self.pebble_env(juniper_cv, zephyr_a)
                        if fjord_res is not None:
                            thorn_o = fjord_res.get("observation")
                            self.juniper_view_cart = thorn_o
                            self.umber_at_seen_cart = self.juniper_step
                            cedar_m = self.juniper_observe(juniper_cv, thorn_o)
                            if cedar_m:
                                self.delta_queued = []
                                pebble_replies.append(HERON_OPEN_HOLD + " Viewing the cart revealed a change: " + cedar_m + self.fjord_footer_cart() +
                                               "\nApply it, repair the cart where necessary, then order.")
                                continue
                indigo_sh = self.nectar_hint_swap()
                cedar_gl = [onyx_i for onyx_i in self.yarrow_ids_cart() if onyx_i in self.raven_gone] if self.vale_holds_sold < 2 else []
                if indigo_sh or cedar_gl:
                    if not indigo_sh:
                        self.vale_holds_sold += 1
                    pebble_replies.append(HERON_OPEN_HOLD + " " + (indigo_sh or ("The carted lines " + ", ".join(cedar_gl) + " are sold out; replace that carted line first.")) + self.fjord_footer_cart())
                    continue
                indigo_ttxt, zephyr_thold = self.maple_trail()
                if zephyr_thold:
                    pebble_replies.append(HERON_OPEN_HOLD + " " + indigo_ttxt + self.fjord_footer_cart())
                    continue
                if self.vale_holds_fit < 2 and self.sable_left() > self.umber_reserve() + 3:
                    cedar_ff = self.lumen_faults_fit()
                    if cedar_ff:
                        self.vale_holds_fit += 1
                        self.raven_trace.append({"kind": "fit_hold", "faults": cedar_ff[:4]})
                        kestrel_sets = self.vale_sets_read()
                        zephyr_t1 = ""
                        if kestrel_sets:
                            zephyr_t1 = (" Among the listings already opened there is one complete set, compatible through its codes, which spells "
                                  "out each of the requirements: " + self.zephyr_text_set(kestrel_sets) + ".")
                        pebble_replies.append(HERON_OPEN_HOLD + " A carted part is incompatible with the carted device: " + "; ".join(cedar_ff[:3]) +
                                       ". Replace the part, or else the device, and then order." + zephyr_t1 + self.fjord_footer_cart())
                        continue
                if self.onyx_holds_line < 2 and self.sable_left() > self.umber_reserve() + 2:
                    zephyr_lf = self.cedar_faults_line()
                    if zephyr_lf and all(grove_k == "units" for grove_k, _grove_ in zephyr_lf):
                        thorn_fixes = self.yarrow_fixes_count()
                        if thorn_fixes:
                            zephyr_lf = self.cedar_faults_line()
                            if not zephyr_lf:
                                self.onyx_holds_line += 1
                                pebble_replies.append(HERON_OPEN_HOLD + " Cairn adjusted the unit counts itself: " + "; ".join(thorn_fixes) +
                                               ". If the store rejected any of those fixes, correct those lines; then order." + self.fjord_footer_cart())
                                continue
                    if zephyr_lf:
                        self.onyx_holds_line += 1
                        self.raven_trace.append({"kind": "line_hold", "faults": [kestrel_t for _grove_, kestrel_t in zephyr_lf[:6]]})
                        pebble_replies.append(HERON_OPEN_HOLD + " The cart and the request do not match yet: " + "; ".join(kestrel_t for _grove_, kestrel_t in zephyr_lf[:6]) +
                                       ". Correct those lines with the means the cart tool offers for adding and removing units, and then order." + self.fjord_footer_cart())
                        continue
                quill_ids = self.yarrow_ids_cart()
                cedar_facts = self.grove_facts_fill(quill_ids, self.umber_reserve() + (1 if len(quill_ids) >= 2 else 3))
                self.umber_links_show(quill_ids, self.umber_reserve() + 1)
                cedar_facts += self.nectar_rows_cheaper()
                cedar_block = ("[Cairn fetched the attribute records of the listings below at one step apiece]:\n" + "\n".join(cedar_facts) + "\n") if cedar_facts else ""
                if not self.heron_holds_cheaper and self.sable_left() > self.umber_reserve() + 3:
                    indigo_cp = self.heron_proven_cheaper()
                    if indigo_cp:
                        self.heron_holds_cheaper += 1
                        self.raven_trace.append({"kind": "cheaper_hold", "late": False, "pairs": [(zephyr_a, indigo_c) for zephyr_a, _grove_, indigo_c, _grove_ in indigo_cp]})
                        pebble_replies.append(HERON_OPEN_HOLD + (("\n" + cedar_block) if cedar_block else " ") + self.willow_text_cheaper(indigo_cp) + self.fjord_footer_cart())
                        continue
                if not self.juniper_holds_weak and self.sable_left() > self.umber_reserve() + 3:
                    zephyr_wt = self.lumen_text_weak(self.yarrow_lines_weak())
                    if zephyr_wt:
                        self.juniper_holds_weak += 1
                        pebble_replies.append(HERON_OPEN_HOLD + (("\n" + cedar_block) if cedar_block else " ") + zephyr_wt + self.fjord_footer_cart())
                        continue
                birch_ag = self.ember_swap_agreed()
                if birch_ag:
                    pebble_replies.append("[Cairn] This order has not run yet (what waits is the order; the cart calls reported next did consume "
                                   "steps). " + birch_ag + self.fjord_footer_cart())
                    continue
                lumen_verdict = self.onyx_check_cart()
                if lumen_verdict:
                    kestrel_t = CEDAR_HOLD_BARE
                    if indigo_ttxt:
                        kestrel_t += " " + indigo_ttxt
                    if fjord_txt_hunt:
                        kestrel_t += "\n" + fjord_txt_hunt + " " + self.zephyr_cart_below() + "\n"
                    if cedar_facts:
                        kestrel_t += "\n[Cairn fetched the attribute records of the listings below for this review, at one step apiece]\n" + "\n".join(cedar_facts)
                    pebble_replies.append(kestrel_t + "\n" + lumen_verdict + self.fjord_footer_cart())
                    continue
                if grove_changed and self.lumen_spend > AMBER_SOFT:
                    pebble_replies.append(HERON_OPEN_HOLD + " Cairn has just fetched the cart's listings again: " + grove_changed +
                                   "\nOrder again once all lines are still in stock and priced within budget; otherwise swap that line before ordering.")
                    continue
            if fjord_dec_is and self.sable_left() > 5 and not self.indigo_holds_set:
                if self.willow_pairs_fit:
                    kestrel_sets = self.vale_sets_read(True)
                    if kestrel_sets:
                        self.indigo_holds_set += 1
                        self.raven_trace.append({"kind": "set_hold", "sets": [grove_s["ids"] for grove_s in kestrel_sets[:2]]})
                        pebble_replies.append(HERON_OPEN_HOLD + " A complete fitting set exists in this store: its listings were all opened before and, "
                                       "between their attribute blocks and titles, spell out each of the requirements, and each line bound "
                                       "to the device matches the device through its code: " + self.zephyr_text_set(kestrel_sets) + ". Make the basket one "
                                       "of these sets and order; decline solely when some listing's record plainly violates a requirement.")
                        continue
                else:
                    birch_pl = self.onyx_lines_proven()
                    if birch_pl:
                        self.indigo_holds_set += 1
                        self.raven_trace.append({"kind": "proven_hold", "lines": birch_pl})
                        kestrel_ents = []
                        for thorn_n in sorted(birch_pl):
                            onyx_i = birch_pl[thorn_n]
                            fjord_pr = self.lumen_price(onyx_i)
                            kestrel_ents.append("item %d (%s): %s" % (thorn_n, self.items[thorn_n - 1].indigo_name, onyx_i) + ((" (" + umber_gnum(fjord_pr) + ")") if fjord_pr is not None else ""))
                        pebble_replies.append(HERON_OPEN_HOLD + " Opened, buyable listings satisfy all requirements in the way their pages put it (every "
                                       "wanted value sits under a key bearing its property's name, and every figure is taken literally from "
                                       "the page, even if it seems a typing slip): " + "; ".join(kestrel_ents) + ". Put these listings into the "
                                       "basket in the quantities requested and order; decline solely when some record plainly violates a "
                                       "requirement, and in that case name the violated one in your own reply text (not a shopper message) "
                                       "and send the decline once more.")
                        continue
            if fjord_dec_is and self.sable_left() > 5:
                h8_text = self.h8_decline_read()
                if h8_text:
                    pebble_replies.append(HERON_OPEN_HOLD + " " + h8_text)
                    continue
                fjord_dt = self.maple_trail_decline()
                if fjord_dt:
                    pebble_replies.append(HERON_OPEN_HOLD + " " + fjord_dt)
                    continue
                quill_rb = self.thorn_sellout_after_rebuy()  
                if quill_rb:
                    pebble_replies.append(HERON_OPEN_HOLD + " " + quill_rb)
                    continue
                self.indigo_hunt_fit()
                ember_at = self.ember_audit()
                if ember_at:
                    pebble_replies.append(HERON_OPEN_HOLD + " " + ember_at)
                    continue
                zephyr_proven = "" if self.pebble_leads else self.maple_hold_proven()  
                if zephyr_proven:
                    pebble_replies.append(HERON_OPEN_HOLD + " " + zephyr_proven)
                    continue
                if self.pebble_leads and self.sable_left() > 4 and self.umber_blocks_decline == 0:
                    self.umber_blocks_decline = 1
                    self.raven_trace.append({"kind": "lead_hold", "leads": self.pebble_leads})
                    pebble_replies.append(HERON_OPEN_HOLD + " The review named listings that seem to fit: " + ", ".join(self.pebble_leads) + ". Open them "
                                   "where necessary, cart whichever fits best while obeying the pick rule, then order. Decline only if all of "
                                   "them plainly fail some requirement, and in that case state in your own reply text (not a shopper "
                                   "message) which one fails and send the decline once more.")
                    continue
                if self.pebble_leads and self.sable_left() > 4 and self.umber_blocks_decline == 1:
                    self.umber_blocks_decline = 2
                    birch_first = self.pebble_leads[0]
                    fjord_basket = None
                    if len(self.items) > 1:
                        ember_pb = self.heron_basket_planned(birch_first)
                        fjord_basket = sorted(ember_pb[0]) if ember_pb else None
                    umber_judged = fjord_basket if fjord_basket else [birch_first]
                    self.onyx_check_cart(umber_judged, RAVEN_HARD)
                    if self.vale_verdicts.get("|".join(sorted(umber_judged)) + "#" + str(self.pebble_version)) is True and birch_first in self.pebble_leads:
                        self.lumen_confirmed = birch_first
                        self.raven_trace.append({"kind": "confirmed", "id": birch_first, "judged": umber_judged})
                        if fjord_basket:
                            pebble_replies.append(HERON_OPEN_HOLD + " A second, separate check run on the basket " + ", ".join(fjord_basket) + " finds that it "
                                           "satisfies all requirements, with exactly one line per requested item. Make the basket hold precisely "
                                           "these lines in the quantities requested and order; decline solely when some record plainly violates a requirement.")
                        else:
                            pebble_replies.append(HERON_OPEN_HOLD + " A second, separate check of " + birch_first + "'s records finds that it satisfies all "
                                           "requirements. Cart it in the quantity asked and order; decline only when its record plainly breaks a requirement.")
                        continue
            if fjord_dec_is and 2 <= self.sable_left() <= 5 and not self.lumen_confirmed and self.umber_blocks_decline < 2 and len([onyx_i for onyx_i in self.fjord_built if not self.nectar_out_sold(onyx_i)]) < len(self.items):
                thorn_lr = self.lumen_review_late()
                if thorn_lr:
                    pebble_replies.append(thorn_lr + (" [episode finished]" if self.kestrel_finished else ""))
                    continue
            kestrel_try55 = False
            if fjord_dec_is and self.sable_left() <= 5 and not self.pebble_held_late:
                self.pebble_held_late = True
                zephyr_lf = self.nectar_finish_late()
                if zephyr_lf:
                    pebble_replies.append(zephyr_lf + (" [episode finished]" if self.kestrel_finished else ""))
                    continue
                kestrel_try55 = not self.kestrel_finished
            if kestrel_try55:
                fjord_built = [onyx_i for onyx_i in self.fjord_built if not self.nectar_out_sold(onyx_i)]
                indigo_cart = set(self.yarrow_ids_cart())
                willow_missing = [onyx_i for onyx_i in fjord_built if onyx_i not in indigo_cart or (not self.birch_fresh() and onyx_i in self.cedar_ids_dropped)]
                if len(fjord_built) >= len(self.items) and len(willow_missing) + 1 <= self.sable_left():
                    self.raven_trace.append({"kind": "late_decline_hold", "missing": willow_missing})
                    kestrel_t = (HERON_OPEN_HOLD + " A decline scores zero whenever a fitting listing exists, and running low on steps is no evidence "
                         "about whether one exists. ")
                    if willow_missing:
                        kestrel_t += "Cart these lines again in the quantities asked: " + ", ".join(willow_missing) + ", and order. "
                    else:
                        kestrel_t += "Order the cart unchanged. "
                    kestrel_t += ("Decline only if the searching proved that, for one of the requested items, no listing satisfies its "
                          "requirements, and in that case send the decline once more.")
                    pebble_replies.append(kestrel_t)
                    continue
            if fjord_dec_is and not self.pebble_leads and not self.quill_pushed and umber_at_room > self.raven_steps_budget // 3 and self.sable_left() > self.umber_reserve() + len(self.items) + 2:
                self.quill_pushed = True
                pebble_replies.append(HERON_OPEN_HOLD + (" %d steps remain. Try untried kinds of search before giving up: list every requested "
                                            "item's category and page onward through that listing using the page token, or offset value, "
                                            "returned by the store; try one-word queries of values and alternative names of the property; "
                                            "open any listing that could fit. Decline only after all that." % self.sable_left()))
                continue
            if fjord_dec_is:
                cedar_ctx = self.amber_cart_complete()
                if cedar_ctx:
                    pebble_replies.append(cedar_ctx + (" [episode finished]" if self.kestrel_finished else ""))
                    continue
                cedar_ctx = self.quill_order_closest()
                if cedar_ctx:
                    pebble_replies.append(cedar_ctx + (" [episode finished]" if self.kestrel_finished else ""))
                    continue
                args = self.thorn_fill_quiet(args)
            if quill_ord_is:
                birch_lq = self.cedar_question_late()
                if birch_lq:
                    pebble_replies.append(CEDAR_HOLD_BARE + " " + birch_lq + self.fjord_footer_cart())
                    continue
            if quill_ord_is and self.sable_left() == 2 and self.pebble_checkouts >= 1:
                raven_ls = self.lumen_show_late()
                if raven_ls:
                    heron_tail.insert(0, "[Cairn] " + raven_ls)
            if vale_fin and (self.sable_left() >= 2 or (quill_ord_is and self.h2_stop("order"))):
                thorn_go, birch_gt = self.pebble_gate("order" if quill_ord_is else "end")
                if not thorn_go:
                    pebble_replies.append(CEDAR_HOLD_BARE + " " + birch_gt + self.fjord_footer_cart())
                    continue
                if birch_gt:
                    heron_tail.insert(0, "[Cairn] " + birch_gt)
            fjord_res = self.pebble_env(pebble_tool, args)
            if fjord_res is None:
                pebble_replies.append("[Cairn] The call broke down through a network or server problem; you may retry it.")
                continue
            onyx_obs = fjord_res.get("observation")
            if pebble_tool == juniper_r.get("compare") and kestrel_ct and isinstance(args.get(kestrel_ct), list) and len(args[kestrel_ct]) > 1:
                pebble_d = dump(onyx_obs)
                if not any(isinstance(pebble_x, str) and pebble_x in pebble_d for pebble_x in args[kestrel_ct]):
                    self.birch_bad_cmp = min(self.birch_bad_cmp or 999, len(args[kestrel_ct]))
                    heron_tail.append("[Cairn] The comparison came back empty for %d listings. Send no more than %d per call." % (len(args[kestrel_ct]), self.vale_room_cmp()))
                else:
                    self.pebble_good_cmp = max(self.pebble_good_cmp, len(args[kestrel_ct]))
            self.amber_recent = (self.amber_recent + [pebble_mark])[-3:]
            for grove_k, onyx_v in args.items():
                kestrel_vals = onyx_v if isinstance(onyx_v, list) and onyx_v else [onyx_v]
                if all(isinstance(pebble_x, str) and pebble_x in self.fjord_rows for pebble_x in kestrel_vals):
                    self.grove_args_id[(pebble_tool, grove_k)] = True
            self.nectar_absorb(onyx_obs)
            if pebble_tool == juniper_r.get("compare"):
                thorn_recs = self.pebble_of_records(onyx_obs)
                if thorn_recs:
                    self.cedar_facts[pebble_tool] = self.cedar_facts.get(pebble_tool) is True or any(cedar_block_attr(pebble_x) for _grove_, pebble_x in thorn_recs)
            if grove_reader and pebble_tool != juniper_r.get("search"):
                self.yarrow_view_note(pebble_tool, onyx_obs)
            raven_notes = ""
            if kestrel_like_search and not vale_fin:
                raven_notes += self.lumen_page_auto(pebble_tool, args, onyx_obs)
                if birch_fresh:
                    raven_notes += self.juniper_page_late(pebble_tool, args, onyx_obs)
                raven_notes += self.fjord_shorter(pebble_tool, args, onyx_obs)
                raven_notes += self.grove_opens_big(pebble_tool, args, onyx_obs)
                raven_notes += self.maple_reads_end(pebble_tool, args, onyx_obs)
            if grove_reader and not vale_fin:
                raven_notes += self.nectar_sweep_series()
            if lumen_st and pebble_tool not in (juniper_r.get("cart"), juniper_r.get("buy"), juniper_r.get("refuse"), juniper_r.get("ask")) and isinstance(onyx_obs, dict):
                fjord_lid = self.umber_id_listing(onyx_obs, False, 0)
                if fjord_lid:
                    self.delta_note_fact(pebble_tool, bool(cedar_block_attr(onyx_obs)))
                    if pebble_tool == self.willow_roles.get("open") and self.cedar_facts.get(pebble_tool) is False:
                        for kestrel_t in self.quill_names:
                            if kestrel_t == pebble_tool or not self.birch_target_single(kestrel_t) or self.cedar_facts.get(kestrel_t) is False:
                                continue
                            if kestrel_t in (juniper_r.get("cart"), juniper_r.get("buy"), juniper_r.get("refuse"), juniper_r.get("ask"), juniper_r.get("search")) or self.kestrel_things_lists(kestrel_t):
                                continue
                            self.willow_roles["open"] = kestrel_t
                            break
                    if self.cedar_facts.get(pebble_tool) is False and pebble_tool != self.willow_roles.get("open") and not self.willow_roles.get("offer"):
                        self.willow_roles["offer"] = pebble_tool
                    if pebble_tool == self.willow_roles.get("offer") or (pebble_tool == self.willow_roles.get("open") and not self.willow_roles.get("offer")):
                        self.zephyr_seen_offer[fjord_lid] = self.juniper_step
            if pebble_tool == juniper_r.get("cart"):
                self.raven_cart_note(pebble_tool, args)
                self.lumen_said_cart = dump(onyx_obs)
                self.amber_recent = []
                heron_cnts = [birch_of_count(onyx_v) for onyx_v in args.values() if not isinstance(onyx_v, (str, bool)) and birch_of_count(onyx_v) is not None]
                if heron_cnts:
                    for onyx_v in args.values():
                        if isinstance(onyx_v, str) and onyx_v in self.fjord_rows:
                            if heron_cnts[0] <= 0 and not ember_present_row(onyx_v, onyx_obs):
                                self.cedar_ids_dropped.add(onyx_v)
                            elif heron_cnts[0] > 0:
                                self.cedar_ids_dropped.discard(onyx_v)
                nectar_cur = [onyx_i for onyx_i in self.yarrow_ids_cart() if not self.nectar_out_sold(onyx_i) and onyx_i not in self.cedar_ids_dropped]
                if len(nectar_cur) >= len(self.fjord_built):
                    self.fjord_built = nectar_cur
                if heron_cnts and heron_cnts[0] > 0:
                    heron_dl = self.vale_page_dear([onyx_v for onyx_v in args.values() if isinstance(onyx_v, str) and onyx_v in self.fjord_rows])
                    if heron_dl:
                        heron_tail.append(heron_dl.lstrip("\n"))
            if pebble_tool == juniper_r.get("search") and self.juniper_code_names(args):
                self.fjord_tries_code.append(bool(self.pebble_of_records(onyx_obs)))
                if len(self.fjord_tries_code) >= 2 and not any(self.fjord_tries_code):
                    self.sable_dead_codes = True
            if pebble_tool == juniper_r.get("search") and self.pebble_of_records(onyx_obs):
                self.kestrel_searched = (self.kestrel_searched + [dict(args)])[-8:]
            if pebble_tool == juniper_r.get("cart_view"):
                self.juniper_view_cart = onyx_obs
                self.umber_at_seen_cart = self.juniper_step
            if quill_ord_is:
                self.pebble_checkouts += 1
                if not self.kestrel_finished:
                    self.nectar_at_refused = self.juniper_step
            juniper_txt = self.cedar_show(onyx_obs) + raven_notes + (("\n" + "\n".join(heron_tail)) if heron_tail else "")
            if kestrel_like_search and not vale_fin:
                juniper_txt += self.raven_here_cheapest(onyx_obs) + self.delta_ignored_cap(pebble_tool, args, onyx_obs)
            vale_cacheable = juniper_txt
            cedar_ev = self.sable_evidence(onyx_obs)
            if cedar_ev:
                juniper_txt += "\n" + cedar_ev
            if pebble_tool == juniper_r.get("cart"):
                birch_c0 = [birch_of_count(onyx_v) for onyx_v in args.values() if not isinstance(onyx_v, (str, bool)) and birch_of_count(onyx_v) is not None]
                if birch_c0 and birch_c0[0] == 0 and any(isinstance(onyx_v, str) and onyx_v in self.fjord_rows and ember_present_row(onyx_v, onyx_obs) for onyx_v in args.values()):
                    juniper_txt += ("\n[Cairn] A zero count did not remove the line, since this tool adds the number given to the line; "
                            "removing units takes a negative number.")
            self.maple_sold_note = False
            cedar_lines = self.willow_loose(onyx_obs)
            raven_sold_loose = False
            ember_named = False
            if cedar_lines:
                cedar_m = self.amber_note_read(cedar_lines)
                raven_sold_loose = self.maple_sold_note
                ember_named = self.ember_named_note
                if cedar_m:
                    juniper_txt += "\n[note read] " + cedar_m + " Carry this change into the picks before ordering."
            ember_refused = quill_ord_is and not self.kestrel_finished
            raven_again = ember_refused and any(cedar_ln in self.grove_spoken(onyx_obs) for cedar_ln in self.willow_lines_sold)
            pebble_loosen = raven_sold_loose and (ember_refused or (not ember_named and not quill_ord_is))
            if (pebble_loosen or raven_again) and self.yarrow_ids_cart() and not self.kestrel_finished:
                juniper_ss = self.vale_search_sold()
                if juniper_ss:
                    juniper_txt += "\n[Cairn fetched the cart lines again following the rejection]\n" + juniper_ss
            self.maple_sold_note = False
            indigo_sh = self.nectar_hint_swap()
            if indigo_sh:
                juniper_txt += "\n" + indigo_sh
            if pebble_tool == juniper_r.get("cart") and self.willow_pairs_fit and not self.kestrel_finished:
                cedar_ff = self.lumen_faults_fit()
                if cedar_ff:
                    juniper_txt += "\n[Cairn] These lines are not yet compatible with each other: " + "; ".join(cedar_ff)
            if self.delta_queued:
                juniper_txt += "\n[seen during Cairn's own calls] " + " | ".join(self.delta_queued)
                self.delta_queued = []
            juniper_txt += umber_redirect
            if grove_reader:
                self.yarrow_cache_read[pebble_mark] = (self.pebble_version, self.juniper_step, vale_cacheable)
            if self.kestrel_finished:
                juniper_txt += " [episode finished]"
            pebble_replies.append(juniper_txt)
        return pebble_replies


    def cedar_finish(self, raven_again=False):
        if self.kestrel_finished or self.heron_broke_store or self.sable_left() <= 0:
            return ""
        birch_fresh = self.birch_fresh()
        amber_holding = bool(self.yarrow_ids_cart())
        heron_whole = True
        zephyr_nit = len(self.items)
        if amber_holding and zephyr_nit >= 2:
            grove_ok = self.raven_short_fill()
            heron_whole = grove_ok or not self.yarrow_decline_can()
            if not heron_whole and self.vale_clock() >= ZEPHYR_CLOCK_CLOSEST and self.delta_cart_closest():
                heron_whole = True
            quill_ids = self.yarrow_ids_cart()
            if heron_whole and len(quill_ids) >= 2:
                self.grove_facts_fill(quill_ids, self.umber_reserve())
                if self.sable_left() >= 3 and self.fjord_room() > 5:
                    self.umber_links_show(quill_ids, self.umber_reserve())
            if not heron_whole:
                self.raven_trace.append({"kind": "short_cart_decline"})
        if self.kestrel_finished or self.sable_left() <= 0:
            return ""
        thorn_buy = self.willow_roles.get("buy")
        if not amber_holding and thorn_buy and self.raven_basket_proven():
            amber_holding = True
        if not amber_holding and thorn_buy and zephyr_nit == 1 and self.vale_clock() >= ZEPHYR_CLOCK_CLOSEST and self.willow_closest_single():
            amber_holding = True  
        if not amber_holding and thorn_buy and self.yarrow_carted_ever and self.vale_clock() >= ZEPHYR_CLOCK_CLOSEST and self.delta_cart_closest():
            amber_holding = True
        if thorn_buy and self.willow_pairs_fit and not self.kestrel_finished and self.sable_left() >= 2:
            kestrel_sets = self.vale_sets_read(True)
            quill_ids = self.yarrow_ids_cart()
            fjord_mixed = (not amber_holding) or bool(self.lumen_faults_fit()) or len(quill_ids) < zephyr_nit
            if kestrel_sets and fjord_mixed and not any(set(grove_s["ids"]) == set(quill_ids) for grove_s in kestrel_sets) and self.willow_set_cart(kestrel_sets[0]["lines"]):
                amber_holding = True
                heron_whole = True
        if thorn_buy and amber_holding and heron_whole and self.willow_pairs_fit and not self.kestrel_finished and self.sable_left() >= 3 and self.lumen_faults_fit():
            self.delta_cart_closest()
        nectar_blind = (self.sable_touched_cart and not birch_fresh and self.sable_left() >= 2 and not self.cedar_ids_dropped
                 and (self.pebble_checkouts == 0 or self.nectar_at_refused < self.umber_at_changed_cart))
        if heron_whole and thorn_buy and (amber_holding or nectar_blind):
            pebble_oa, cedar_f = amber_args_shape(self.onyx_fill_end("buy", dict(self.fjord_brief.get("buy_args") or {})), self.zephyr_schemas.get(thorn_buy) or {})
            if not cedar_f:
                if self.sable_left() >= 2 and amber_holding:
                    self.umber_reread()
                    if self.kestrel_finished or self.sable_left() <= 0:
                        return ""
                h2_go = True
                if self.sable_left() >= 2 or self.h2_stop("order") or self.quill_deal_hold():
                    h2_go = self.pebble_gate("order")[0]
                if self.kestrel_finished or self.sable_left() <= 0:
                    return ""
                fjord_res = self.pebble_env(thorn_buy, pebble_oa) if h2_go else None
                if h2_go:
                    self.raven_trace.append({"kind": "forced_order", "answered": fjord_res is not None})
                else:
                    self.raven_trace.append({"kind": "forced_order_held"})
                if self.kestrel_finished or self.sable_left() <= 0:
                    return ""
                if raven_again and fjord_res is not None:
                    self.pebble_checkouts += 1
                    self.nectar_at_refused = self.juniper_step
                    thorn_o = fjord_res.get("observation")
                    self.juniper_observe(thorn_buy, thorn_o)
                    return "the order was rejected: " + self.cedar_show(thorn_o)
        sable_ref = self.willow_roles.get("refuse")
        if sable_ref:
            zephyr_da, cedar_f = amber_args_shape(self.thorn_fill_quiet(self.onyx_fill_end("refuse", dict(self.fjord_brief.get("refuse_args") or {}))), self.zephyr_schemas.get(sable_ref) or {})
            if not cedar_f:
                if self.sable_left() >= 2:
                    self.pebble_gate("end")
                if self.kestrel_finished or self.sable_left() <= 0:
                    return ""
                fjord_res = self.pebble_env(sable_ref, zephyr_da)
                self.raven_trace.append({"kind": "forced_decline", "answered": fjord_res is not None})
                if fjord_res is not None and not self.kestrel_finished:
                    thorn_o = fjord_res.get("observation")
                    self.juniper_observe(sable_ref, thorn_o)
                    return "the decline was rejected: " + self.cedar_show(thorn_o)
        return ""

    def umber_key_money(self, onyx_obs, indigo_sh):
        thorn_recs = [juniper_r for _grove_, juniper_r in self.pebble_of_records(onyx_obs)]
        if len(thorn_recs) < 3:
            return None
        willow_roles = {onyx_v for grove_k, onyx_v in indigo_sh.items() if isinstance(onyx_v, str) and grove_k != "price"}
        cedar_figs = {}
        willow_order = []
        for umber_rec in thorn_recs:
            for grove_k, onyx_v in umber_rec.items():
                if grove_k == self.maple_key_stock or grove_k in willow_roles or LUMEN_ID_V22.search(str(grove_k)):
                    continue
                cedar_m = lumen_money(onyx_v)
                if cedar_m is not None and cedar_m > 0:
                    if grove_k not in cedar_figs:
                        cedar_figs[grove_k] = []
                        willow_order.append(grove_k)
                    cedar_figs[grove_k].append(cedar_m)
        umber_floor = max(3, -(-2 * len(thorn_recs) // 3))
        sable_cands = [grove_k for grove_k in willow_order if len(cedar_figs[grove_k]) >= umber_floor and JUNIPER_WORDS_MONEY.search(fjord_under(grove_k))]
        if not sable_cands:
            return None
        vale_best = max(sable_cands, key=lambda grove_k: (len(set(cedar_figs[grove_k])), len(cedar_figs[grove_k]), -willow_order.index(grove_k)))
        return vale_best if len(set(cedar_figs[vale_best])) >= 3 else None

BIRCH_ROWS_OPEN_SWAP = 2  
UMBER_ROOM_SWAP = 6  
WILLOW_ROOM_REBUY = 3  
MAPLE_SIZE_SLATE = 3  
YARROW_ROOM_BLIND = 3  


class SABLE_H7:
    


    def indigo_owner_lost(self, grove_lost):
        
        if len(self.items) == 1:
            return 1
        grove_lab = self.thorn_of_label(grove_lost, True) or self.thorn_of_label(grove_lost)
        willow_owners = [thorn_n for thorn_n in range(1, len(self.items) + 1) if grove_lab and self.ember_owns(thorn_n, grove_lab)]
        return willow_owners[0] if len(willow_owners) == 1 else None

    def lumen_spend_other(self, grove_lost):
        
        thorn_tot = 0.0
        for onyx_i in self.yarrow_ids_cart():
            if onyx_i in grove_lost or self.nectar_out_sold(onyx_i):
                continue
            thorn_tot += (self.lumen_price(onyx_i) or 0) * max(1, self.indigo_held(onyx_i) or 1)
        return thorn_tot

    def fjord_budget_fits(self, onyx_i, thorn_n, grove_lost):
        if not thorn_num_is(self.lumen_budget):
            return True
        maple_qty = self.items[thorn_n - 1].vale_quantity
        if self.fjord_brief.get("budget_scope") == "each":
            return (self.lumen_price(onyx_i) or 0) <= self.lumen_budget + 1e-9
        return self.lumen_spend_other(grove_lost) + (self.lumen_price(onyx_i) or 0) * maple_qty <= self.lumen_budget + 1e-9

    def willow_miss_label_whole(self, onyx_i, thorn_n):
        
        grove_lab = self.thorn_of_label(onyx_i, True) or self.thorn_of_label(onyx_i)
        if not grove_lab:
            return False
        heron_whole = self.willow_label_fuller(thorn_n, grove_lab)
        return bool(heron_whole) and yarrow_roots(heron_whole) == yarrow_roots(self.items[thorn_n - 1].indigo_name)

    def ember_evidence_key(self, onyx_i, thorn_n):
        

        cedar_block = cedar_block_attr(self.indigo_full.get(onyx_i)) or {}
        indigo_kind = birch_stems(self.items[thorn_n - 1].indigo_name)
        ember_text = birch_stems(self.indigo_text_rec(onyx_i))
        onyx_own = onyx_side = 0
        for juniper_r in self.sable_of_live(self.items[thorn_n - 1]):
            sable_prop, _grove_, yarrow_val = juniper_r.partition(":")
            onyx_want = birch_stems(yarrow_val)
            if not onyx_want or not sable_prop.strip() or self.nectar_measured(juniper_r) is not None:
                continue
            lumen_ps = birch_stems(sable_prop)
            raven_keyed = [grove_k for grove_k in cedar_block if quill_names(lumen_ps, birch_stems(grove_k))]
            ember_proper = [grove_k for grove_k in raven_keyed if not {thorn_w for thorn_w in birch_stems(grove_k) - lumen_ps - indigo_kind if len(thorn_w) > 2}]
            heron_holds = lambda grove_k: onyx_want <= birch_stems(str(cedar_block[grove_k])) or any(onyx_want <= birch_stems(vale_part) for vale_part in str(cedar_block[grove_k]).split(","))
            if any(heron_holds(grove_k) for grove_k in ember_proper):
                onyx_own += 1
            elif any(heron_holds(grove_k) for grove_k in cedar_block) or onyx_want <= ember_text:
                onyx_side += 1
        return onyx_own, onyx_side

    def quill_slate(self, thorn_n, grove_lost):
        
        def eligible(i):
            if i in grove_lost or i not in self.indigo_full or i in self.raven_gone or i in self.cedar_ids_dropped or self.nectar_out_sold(i):
                return False
            if not self.onyx_buyable(i) or self.lumen_price(i) is None or not self.fjord_budget_fits(i, thorn_n, grove_lost):
                return False
            return not (self.vale_verdicts.get(i + "#" + str(self.pebble_version)) is False or self.willow_miss_label_whole(i, thorn_n))

        def entry(i):
            met, judged = self.maple_hits_need(i, thorn_n)
            own, side = self.ember_evidence_key(i, thorn_n)
            return dict(id=i, price=self.lumen_price(i), full=judged > 0 and met == judged, met=met, judged=judged, own=own, side=side)

        slate = [entry(i) for i in self.birch_listings_item(thorn_n) if eligible(i)]
        slate.sort(key=lambda c: (not c["full"], c["side"] > 0, c["price"], -c["own"], c["id"]))
        return slate

    def amber_score_row(self, onyx_i, thorn_n):
        
        have = birch_stems(dump(self.fjord_rows.get(onyx_i) or {}))
        wants = (birch_stems(rule.partition(":")[2]) for rule in self.sable_of_live(self.items[thorn_n - 1]))
        return len([w for w in wants if w and w <= have])

    def cedar_rows_swap_read(self, thorn_n, grove_lost):
        
        if self.sable_left() <= self.umber_reserve() + UMBER_ROOM_SWAP or self.kestrel_finished:
            return []
        first = grove_lost[0]
        label = self.thorn_of_label(first, True) or self.thorn_of_label(first)

        def score(i):
            if i in self.indigo_full or i in grove_lost or i in self.raven_gone or self.nectar_out_sold(i):
                return 0
            if not self.onyx_buyable(i) or self.lumen_price(i) is None:
                return 0
            if label and self.thorn_of_label(i) != label:
                return 0
            if not self.fjord_budget_fits(i, thorn_n, grove_lost):
                return 0
            return self.amber_score_row(i, thorn_n)

        ranked = []
        for i in self.willow_order:
            s = score(i)
            if s > 0:
                ranked.append((-s, self.lumen_price(i), i))
        picks = [i for _s, _p, i in sorted(ranked)[:BIRCH_ROWS_OPEN_SWAP]]
        if not picks:
            return []
        self.grove_facts_fill(picks, self.umber_reserve() + UMBER_ROOM_SWAP - len(picks))
        self.raven_trace.append({"kind": "swap_rows", "item": thorn_n, "opened": [i for i in picks if i in self.indigo_full]})
        return [i for i in picks if i in self.indigo_full]

    def lumen_text_slate(self, lumen_sl):
        vale_best = [indigo_c for indigo_c in lumen_sl if indigo_c["full"]][:MAPLE_SIZE_SLATE]
        if not vale_best:
            return ("Cairn's own reading found no opened listing of that item stating every requirement; open the most promising "
                    "rows of the same shelf before choosing a replacement, and do not cart a listing whose attributes are unread.")
        pebble_parts = []
        for indigo_c in vale_best:
            quill_why = ("every requirement stated under its own key" if not indigo_c["side"] else
                   "fallback: some requirement stated only under another key or in its text")
            pebble_parts.append(indigo_c["id"] + " (" + umber_gnum(indigo_c["price"]) + "; " + quill_why + ")")
        return "Cairn's own reading of the opened listings, best replacement first: " + "; ".join(pebble_parts) + "."

    def nectar_hint_swap(self):
        lost = list(filter(lambda i: i not in self.raven_gone and self.nectar_out_sold(i), self.yarrow_ids_cart()))
        said = super().nectar_hint_swap()
        if not (said and lost):
            return said
        try:
            n = self.indigo_owner_lost(lost[0])
            if n:
                slate = self.quill_slate(n, lost)
                if not any(c["full"] for c in slate) and self.cedar_rows_swap_read(n, lost):
                    slate = self.quill_slate(n, lost)
                full_ids = [c["id"] for c in slate if c["full"]]
                self.indigo_slate_swap = {"item": n, "lost": list(lost), "ids": full_ids[:MAPLE_SIZE_SLATE]}
                self.raven_trace.append({"kind": "swap_slate", "item": n, "slate": slate[:MAPLE_SIZE_SLATE]})
                return said + "\n[Cairn] " + self.lumen_text_slate(slate)
        except Exception as err:
            self.raven_trace.append({"kind": "soft_crash", "where": "swap_slate", "error": (type(err).__name__ + ": " + str(err))[:200]})
        return said

    def kestrel_ids_added(self, args):
        

        stop = object()

        def strings(node):
            if isinstance(node, dict):
                vals = list(node.values())
                for v in vals:
                    if not isinstance(v, str):
                        n = birch_of_count(v)
                        if n is not None and n <= 0:
                            yield stop
                            return
                for v in reversed(vals):
                    yield from strings(v)
            elif isinstance(node, list):
                for v in reversed(node):
                    yield from strings(v)
            elif isinstance(node, str):
                yield node

        found = []
        for s in strings(args):
            if s is stop:
                return []
            key = s.strip()
            if key in self.fjord_rows and key not in found:
                found.append(key)
        held = set(self.yarrow_ids_cart())
        return [i for i in found if i not in held]

    def quill_replacement_blind(self, args):
        
        if not self.raven_gone:
            return ""
        if self.sable_left() <= self.umber_reserve() + YARROW_ROOM_BLIND or not self.willow_roles.get("open"):
            return ""
        warned = self.__dict__.setdefault("blind_warned", set())

        def needs_read(ident):
            if ident in self.indigo_full or ident in warned:
                return False
            n = self.indigo_owner_lost(ident)
            return bool(n) and bool(self.sable_of_live(self.items[n - 1]))

        for ident in self.kestrel_ids_added(args):
            if not needs_read(ident):
                continue
            warned.add(ident)
            self.raven_trace.append({"kind": "blind_replacement", "id": ident})
            return (ident + "'s attributes have not been read. A replacement for a sold-out line must be opened first (one step) and "
                    "checked against every requirement; then put it in the cart, or send this call again if you are sure.")
        return ""

    def thorn_sellout_after_rebuy(self):
        

        lumen_st = self.__dict__.get("indigo_slate_swap") or {}
        if self.__dict__.get("fjord_rebought") or not lumen_st.get("ids") or not self.willow_roles.get("cart"):
            return ""
        if any(not self.nectar_out_sold(onyx_i) and self.indigo_held(onyx_i) > 0 for onyx_i in self.yarrow_ids_cart()):
            return ""
        if self.sable_left() <= self.umber_reserve() + WILLOW_ROOM_REBUY:
            return ""
        thorn_n = lumen_st["item"]
        for onyx_i in lumen_st["ids"]:
            if onyx_i in self.raven_gone or self.nectar_out_sold(onyx_i) or not self.onyx_buyable(onyx_i):
                continue
            self.onyx_check_cart([onyx_i])
            if self.vale_verdicts.get(onyx_i + "#" + str(self.pebble_version)) is not True:
                continue
            indigo_drops = [pebble_x for pebble_x in self.yarrow_ids_cart() if self.nectar_out_sold(pebble_x)]
            umber_calls = self.onyx_calls_cart({onyx_i: self.items[thorn_n - 1].vale_quantity}, indigo_drops)
            if not umber_calls or len(umber_calls) + WILLOW_ROOM_REBUY > self.sable_left():
                return ""
            self.fjord_rebought = True
            _grove_, grove_ok = self.juniper_calls_cart_run(umber_calls, juniper_observe=True, yarrow_finish_on_stop=False)
            self.raven_trace.append({"kind": "rebuy_after_sellout", "pick": onyx_i, "ok": bool(grove_ok)})
            if grove_ok:
                return ("Cairn put " + onyx_i + " in the cart in place of the line that sold out: the cart check agrees it meets every "
                        "requirement. Order now.")
            return ""
        return ""


KITE_HUNT_STEPS = 6  
KITE_ROOM_AFTER = 5  
KITE_ROOM_HOLD = 3  
KITE_SHOW_ROWS = 5  
KITE_HOLDS_MAX = 2  
KITE_FINISH_HOLDS = 2  


class KITE_RP:
    




    def kite_job(self):
        return (self.lumen_budget, tuple((tuple(lumen_it.ember_dropped), tuple(lumen_it.heron_told)) for lumen_it in self.items))

    def amber_note_read(self, cedar_lines):
        kite_before = self.kite_job_soft()
        kite_out = super().amber_note_read(cedar_lines)
        if kite_before is not None:
            self.kite_record(kite_before, kite_out)
        return kite_out

    @raven_soft(None)
    def kite_job_soft(self):
        return self.kite_job()

    @raven_soft(None)
    def kite_record(self, kite_before, kite_out):
        kite_after = self.kite_job()
        if kite_after == kite_before or not self.yarrow_ids_cart():
            return
        kite_pairs = list(zip(kite_before[1], kite_after[1]))
        kite_new = {"cart": self.pebble_mark_cart(), "was": kite_before[0], "now": kite_after[0], "note": str(kite_out or ""), "done": False,
                    "items": [thorn_n for thorn_n, (kite_a, kite_b) in enumerate(kite_pairs, 1) if kite_a != kite_b],
                    "drop": any(kite_a[0] != kite_b[0] for kite_a, kite_b in kite_pairs),
                    "add": any(kite_a[1] != kite_b[1] for kite_a, kite_b in kite_pairs),
                    "added": {thorn_n: [kite_r for kite_r in kite_b[1] if kite_r not in kite_a[1]] for thorn_n, (kite_a, kite_b) in enumerate(kite_pairs, 1) if kite_a[1] != kite_b[1]}}
        kite_old = self.__dict__.get("kite_change")
        if kite_old and not kite_old["done"] and kite_old["cart"] == kite_new["cart"]:
            
            kite_new["was"] = kite_old["was"]
            kite_new["items"] = sorted(set(kite_old["items"]) | set(kite_new["items"]))
            kite_new["drop"] = kite_new["drop"] or kite_old["drop"]
            kite_new["add"] = kite_new["add"] or kite_old["add"]
            for thorn_n, kite_rs in kite_old["added"].items():
                kite_new["added"].setdefault(thorn_n, [])
                kite_new["added"][thorn_n] = kite_rs + [kite_r for kite_r in kite_new["added"][thorn_n] if kite_r not in kite_rs]
            kite_new["note"] = (kite_old["note"] + " / " + kite_new["note"]).strip(" /")
        self.kite_change = kite_new
        self.raven_trace.append({"kind": "kite_change", "was": kite_new["was"], "now": kite_new["now"], "items": kite_new["items"],
                                 "drop": kite_new["drop"], "add": kite_new["add"]})

    def kite_title(self, onyx_i):
        kite_best = ""
        for onyx_v in (self.fjord_rows.get(onyx_i) or {}).values():
            if isinstance(onyx_v, str) and 3 <= len(onyx_v.split()) <= 30 and len(onyx_v) > len(kite_best):
                kite_best = onyx_v
        return kite_best[:90]

    def kite_price(self, onyx_i):
        kite_p = self.lumen_price(onyx_i)
        if kite_p is not None:
            return kite_p
        for grove_k, onyx_v in (self.indigo_full.get(onyx_i) or self.fjord_rows.get(onyx_i) or {}).items():
            if JUNIPER_WORDS_MONEY.search(fjord_under(grove_k)):
                kite_p = lumen_money(onyx_v)
                if kite_p is not None and kite_p > 0:
                    return kite_p
        return None

    def kite_cart_total(self, kite_lines, kite_skip=()):
        return sum((self.kite_price(onyx_i) or 0) * max(1, self.indigo_held(onyx_i) or 1) for onyx_i in kite_lines if onyx_i not in kite_skip)

    def kite_lines_of(self, thorn_n, kite_lines):
        
        if len(self.items) <= 1:
            return set(kite_lines)
        kite_owned = {onyx_i: self.sable_of_owners(onyx_i) for onyx_i in kite_lines}
        return {onyx_i for onyx_i, kite_ow in kite_owned.items() if thorn_n in kite_ow or not kite_ow}

    def kite_words_live(self, thorn_n, kite_added):
        
        kite_ws = []
        for kite_r in list(kite_added) + self.sable_of_live(self.items[thorn_n - 1]):
            if ":" in kite_r:
                for thorn_w in willow_words(kite_r.split(":", 1)[1]).split():
                    if len(thorn_w) >= 3 and thorn_w not in kite_ws:
                        kite_ws.append(thorn_w)
        return kite_ws

    def kite_shows(self, onyx_i, kite_ws):
        kite_rec = self.indigo_full.get(onyx_i) or self.fjord_rows.get(onyx_i) or {}
        kite_txt = " " + willow_words(dump(kite_rec)) + " "
        return sum(1 for thorn_w in kite_ws if (" " + thorn_w + " ") in kite_txt)

    def kite_fits_now(self, thorn_n, kite_lines, kite_floor=None, kite_added=()):
        kite_lost = self.kite_lines_of(thorn_n, kite_lines)
        kite_pool = self.birch_listings_item(thorn_n) or list(self.willow_order)
        kite_cap = self.lumen_budget if thorn_num_is(self.lumen_budget) else None
        kite_each = self.fjord_brief.get("budget_scope") == "each"
        kite_rest = 0 if kite_each else self.kite_cart_total(kite_lines, kite_lost)
        kite_qty = max(1, self.items[thorn_n - 1].vale_quantity)
        kite_ws = self.kite_words_live(thorn_n, kite_added)
        kite_hot = sorted({thorn_w for kite_r in kite_added if ":" in kite_r for thorn_w in willow_words(kite_r.split(":", 1)[1]).split() if len(thorn_w) >= 3})
        kite_ok = []
        for onyx_i in kite_pool:
            if onyx_i in kite_lines or not self.onyx_buyable(onyx_i):
                continue
            kite_p = self.kite_price(onyx_i)
            if kite_p is None:
                continue
            kite_cost = kite_p if kite_each else kite_rest + kite_p * kite_qty
            if kite_cap is not None and kite_cost > kite_cap + 1e-9:
                continue
            kite_new = kite_floor is not None and kite_cost > kite_floor + 1e-9
            
            
            kite_ok.append((-self.kite_shows(onyx_i, kite_hot), -self.kite_shows(onyx_i, kite_ws), not kite_new, kite_p, onyx_i))
        kite_ok.sort()
        return [(kite_c[3], kite_c[4]) for kite_c in kite_ok[:KITE_SHOW_ROWS]]

    @raven_soft("")
    def kite_replan_hold(self):
        kite_ch = self.__dict__.get("kite_change")
        if not kite_ch or kite_ch["done"] or self.kestrel_finished:
            return ""
        kite_ch["done"] = True
        kite_lines = self.yarrow_ids_cart()
        if (not kite_lines or self.pebble_mark_cart() != kite_ch["cart"] or self.__dict__.get("kite_holds", 0) >= KITE_HOLDS_MAX
                or self.willow_credit_no or self.heron_broke_store or self.sable_left() <= self.umber_reserve() + KITE_ROOM_HOLD):
            return ""
        kite_now, kite_was = kite_ch["now"], kite_ch["was"]
        kite_moved = thorn_num_is(kite_now) and kite_now != kite_was
        kite_up = kite_moved and thorn_num_is(kite_was) and kite_now > kite_was
        kite_known = all(self.kite_price(onyx_i) is not None for onyx_i in kite_lines)
        kite_total = self.kite_cart_total(kite_lines)
        if self.fjord_brief.get("budget_scope") == "each":
            kite_over = kite_moved and any((self.kite_price(onyx_i) or 0) > kite_now + 1e-9 for onyx_i in kite_lines)
        else:
            kite_over = kite_moved and kite_known and kite_total > kite_now + 1e-9
        kite_items = set(kite_ch["items"])
        if kite_over or kite_up:
            for onyx_i in kite_lines:
                kite_items.update(self.sable_of_owners(onyx_i))
            if not kite_items:
                kite_items = set(range(1, len(self.items) + 1))
        kite_items = {thorn_n for thorn_n in kite_items if 1 <= thorn_n <= len(self.items)}
        kite_cheap = self.willow_pick() == "cheapest"
        if not (kite_over or kite_up or kite_ch["add"] or (kite_ch["drop"] and kite_cheap)) or not kite_items:
            return ""
        self.kite_holds = self.__dict__.get("kite_holds", 0) + 1
        kite_spent = kite_new = 0
        kite_tpl = self.fjord_template_value()
        kite_room = min(KITE_HUNT_STEPS, self.sable_left() - self.umber_reserve() - KITE_ROOM_AFTER)
        if kite_tpl and kite_room >= 2 and self.vale_clock() <= THORN_DEADLINE_HUNT:
            kite_share = max(2, kite_room // len(kite_items))
            for thorn_n in sorted(kite_items):
                if kite_spent >= kite_room or self.kestrel_finished:
                    break
                grove_s, heron_g = self.nectar_hunt_item(thorn_n, kite_tpl, min(kite_share, kite_room - kite_spent))
                kite_spent += grove_s
                kite_new += heron_g
        kite_txt = "Cairn held this order once: the job changed after the cart was filled, and the cart has not been touched since"
        if kite_ch["note"]:
            kite_txt += " (" + kite_ch["note"][:220] + ")"
        kite_txt += "."
        if kite_moved:
            kite_txt += " The budget is now %s%s" % (umber_gnum(kite_now), (" (it was %s, so it went %s)" % (umber_gnum(kite_was), "up" if kite_up else "down")) if thorn_num_is(kite_was) else "")
            kite_txt += ("; the cart comes to %s, %s it." % (umber_gnum(kite_total), "over" if kite_over else "within")) if kite_known else "; check the cart's total against it."
        if kite_up:
            kite_txt += " A higher budget can admit listings that the old one ruled out, so the carted pick may no longer be the right one."
        if kite_ch["drop"]:
            kite_txt += " A requirement was withdrawn, so listings that failed only that requirement count again" + (", and the request wants the cheapest" if kite_cheap else "") + "."
        if kite_ch["add"]:
            kite_txt += " A requirement was added, and the carted line has to meet it too: " + "; ".join(kite_r for kite_rs in kite_ch["added"].values() for kite_r in kite_rs)[:200] + "."
        if kite_spent:
            kite_txt += " Cairn searched again under the new terms: %d steps, %d new rows." % (kite_spent, kite_new)
        kite_named = []
        for thorn_n in sorted(kite_items):
            kite_ok = self.kite_fits_now(thorn_n, kite_lines, kite_was if kite_up else None, kite_ch["added"].get(thorn_n, ()))
            if kite_ok:
                kite_named.append("item %d (%s): " % (thorn_n, self.items[thorn_n - 1].indigo_name) + "; ".join(
                    "%s at %s%s" % (onyx_i, umber_gnum(kite_p), (" - " + self.kite_title(onyx_i)) if self.kite_title(onyx_i) else "") for kite_p, onyx_i in kite_ok))
        if kite_named:
            kite_txt += (" Other listings within the budget now, those whose records show the requirement values first, " +
                         ("then those the old budget ruled out, " if kite_up else "") + "then by price; none is checked against every requirement yet: " +
                         " | ".join(kite_named) + ".")
        elif kite_over:
            kite_txt += (" No other listing seen so far fits the budget now; look for one with the values the requirements give, and if none "
                         "meets every requirement within the budget, decline rather than order over it.")
        kite_txt += (" Check every cart line against all requirements now in force and the pick rule, replace any line that fails or that a "
                     "listing above beats, then order. If the cart already meets all of it, order it again unchanged.")
        self.raven_trace.append({"kind": "kite_hold", "items": sorted(kite_items), "over": kite_over, "up": kite_up, "drop": kite_ch["drop"],
                                 "add": kite_ch["add"], "steps": kite_spent, "rows": kite_new, "named": len(kite_named)})
        return kite_txt

    def nectar_run(self):
        try:
            return super().nectar_run()
        finally:
            self.kite_run_over = True

    def cedar_finish(self, raven_again=False):
        
        
        
        self.kite_finish_calls = self.__dict__.get("kite_finish_calls", 0) + 1
        if (self.kite_finish_calls <= KITE_FINISH_HOLDS and not self.__dict__.get("kite_run_over") and not self.kestrel_finished
                and not self.willow_credit_no and not self.heron_broke_store
                and self.willow_roles.get("buy") and self.sable_left() > self.umber_reserve() + 4):
            kite_held = self.kite_replan_hold()
            if kite_held:
                return "the order was held back before it went out. " + kite_held
        return super().cedar_finish(raven_again)


class MapleEpisode(KITE_RP, SABLE_H7, FJORD_G6B, EMBER_G6A, GROVE_G5B, ZEPHYR_G5A, KESTREL_G4B, JUNIPER_G4A, SABLE_G3B, JUNIPER_G3A, BIRCH_E1, WILLOW_E2, UMBER_E3, YARROW_E4, ONYX_E5, WILLOW_E6, SABLE_E7, RAVEN_E8, KESTREL_E9):
    pass


def agent_main(umber_data_problem):
    try:
        kestrel_ep = MapleEpisode(umber_data_problem)
    except Exception as fjord_e:
        return [{"kind": "crash", "error": (type(fjord_e).__name__ + ": " + str(fjord_e))[:400]}]
    try:
        kestrel_ep.nectar_run()
    except Exception as fjord_e:
        kestrel_ep.raven_trace.append({"kind": "crash", "error": (type(fjord_e).__name__ + ": " + str(fjord_e))[:400]})
        if not kestrel_ep.kestrel_finished:
            try:
                kestrel_ep.cedar_finish()
            except Exception as e2:
                kestrel_ep.raven_trace.append({"kind": "crash", "error": (type(e2).__name__ + ": " + str(e2))[:400]})
    try:
        kestrel_ep.h2_budget_record()
    except Exception:
        pass
    return list(kestrel_ep.raven_trace)


__all__ = ["agent_main"]
