"""Curlew: a shopping agent for the ORO benchmark, built on the public Big Ben v1 agent. It learns from the store's own match counts whether its search takes any or every word of a query and plays an any-word store that lists matches by id with one-word value sweeps read to their last pages, sends its own searches in the store's word mode, re-arms the cheaper search after a price move, asks about one product per message, spends less model budget on large baskets, reads pointers worded 'nothing like' as 'unlike', sizes its comparison calls by what the store says and answers, never searches a glue word and reads the notes that ride on the shopper's replies."""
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
PEBBLE_LISTING_ASK = re.compile(r"^(?:listing|item|product|sku|article|offer)$|(?:^|_)(?:listing|item|product|sku|article|offer)_?(?:id|ref|code)(?:_|$)", re.I)  # C07
EMBER_PARTY_ASK = re.compile(r"(?:^|_)(?:shopper|customer|user|buyer|client|conversation|thread|session|chat|recipient|sender|account|member|message|order|ticket)(?:_|$)", re.I)  # C07
RAVEN_KIDS_PAGE = re.compile(r"(?:^|_)(?:pag\w*|meta\w*|cursor\w*|links?|nav\w*|next\w*)(?:_|$)", re.I)  # C06
CEDAR_NAMED_ID = re.compile(r"(?:^|_)(?:id|ids|ref|refs|sku|skus|code|item_id|listing_id|product_id)(?:_|$)|id$", re.I)  # C05
MAPLE_NAMED_COUNT = re.compile(r"(?:^|_)(?:qty|quantity|quantities|count|amount|units?|number|num|n|how_many)(?:_|$)", re.I)  # C05
ZEPHYR_DENY_END = re.compile(r"(?:^|_)(?:no|not|non|none|nothing|never|decline\w*|reject\w*|refus\w*|cancel\w*|abort\w*|skip\w*|abandon\w*|leave|exit|quit|pass|without|deny|denied)(?:_|$)")  # C04
JUNIPER_NOMATCH_END = re.compile(r"(?:^|_)(?:no_?(?:match|fit|suitable|result|option|item|product)\w*|not_?(?:found|available|matching)|nothing_?(?:fits|found)|unavailable|no_?purchase)(?:_|$)")  # C04
CEDAR_GO_END = re.compile(r"(?:^|_)(?:buy\w*|purchas\w*|checkout|check_out|order\w*|pay\w*|place\w*|complete\w*|confirm\w*|submit\w*|proceed\w*|yes)(?:_|$)")  # C04
RAVEN_AFFIRM_END = re.compile(r"(?:^|_)(?:confirm\w*|agree\w*|accept\w*|ack\w*|acknowledg\w*|approv\w*|consent\w*|sure)(?:_|$)")  # C04: a confirming field
JUNIPER_YESLIKE_END = re.compile(r"(?:^|_)(?:yes|y|true|ok|okay|confirm\w*|accept\w*|agree\w*|approv\w*|sure)(?:_|$)")  # C04
KESTREL_REMARK_END = re.compile(r"(?:^|_)(?:note|notes|comment|comments|message|remark|reason|text|explanation|why)(?:_|$)")  # C04
CEDAR_WIDTH_OPEN = (2, 3)  # C01: properties in the first message (one item / several)
DELTA_WIDTH_NEXT = {"told": 3, "read": 8, "lost": 3}  # C01: properties in a later message, by the last reply
RAVEN_WIDTH_MID = 3  # C01: widest message while another one follows
MAPLE_FROM_DUO = 3  # C01: products in the basket from which message 1 has two product clauses
PEBBLE_EACH_DUO = 6  # C01: properties of each product in those clauses
PEBBLE_MSGS_DUO = 2  # C01: free messages at which message 1 does so
QUILL_TOP_JOIN = 8  # C01: most properties of the last message's lead product when it adds a second product
NECTAR_SLOT_LATE = 7  # C01: lane place of a read single-item list's second property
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
    return [_cwa_squash_gaps(code) for code in UMBER_FIT_V17.findall(ember_text or "") if not _HERON_WORD_YEAR.fullmatch(code)]


def quill_covers_code(vale_part, amber_device):
    part = _cwb_squash(vale_part)
    device = _cwb_squash(amber_device)
    tail = re.search(r"(\d)(x+)$", part)
    if tail is None:
        return part == device
    return len(device) == len(part) and device.startswith(part[:tail.start(2)])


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


def grove_marks_fit(ember_text):
    text = ember_text or ""
    own = _cwb_first_code(_UMBER_CODE_OWN, text)
    models = _cwb_codes_in(_RAVEN_CODE_MODEL, text) + _cwb_codes_in(_PEBBLE_SOLD_ALSO, text)
    works, barred = _cwb_fit_spans(text)
    notes = list(map(_cwb_note, _JUNIPER_FITS_ALSO.finditer(text)))
    series = _cwb_upper_set(_BIRCH_SERIES_OWN, text, 1)
    rest = _JUNIPER_EXCL_SERIES.sub(" ", _BIRCH_SERIES_OWN.sub(" ", text))
    return dict(own=own, models=models, works=works, barred=barred, notes=notes,
                pointer=_cwb_first_code(_EMBER_POINTER, text), series=series,
                named=_cwb_upper_set(_YARROW_SERIES_NAMED, rest, 0))


KESTREL_CLIENT_MODEL = ProxyClient(timeout=50, max_retries=1, retry_delay=1)
JUNIPER_CLIENT_ENV = ProxyClient(timeout=95, max_retries=3, retry_delay=1)
HERON_CLIENTS_SHORT = {}


SABLE_GUIDE = """You are Curlew, a careful purchaser serving one single shopper inside a web shop. Your sole means of acting is a call to one of the store's tools. Grading is all-or-nothing: a score of one requires a finish that is exactly correct; anything else scores zero. A correct purchase must hold all requested items, every one in the quantity asked, every one satisfying each requirement still in force when checkout happens, and it must cost no more than the budget. The single alternative correct finish: when the shop truly holds nothing that satisfies everything, you must instead close the episode through the decline tool, performed in the manner the request specifies.

HOW THE STORE OPERATES
- Each call to a tool spends one step, the supply of steps is finite, and reasoning is free. Every store has its own tool names, parameter names and result layouts, so you must study the schema and the description of every tool and pass parameter names and permitted values exactly as given. Never guess a parameter name or a value.
- A search can be restricted: it may filter by category, a keyword mode may read just the opening words of a query, pages may hold only a handful of rows, and reaching the next page may need a token or an offset. Set the total the store reports against the number of rows you have seen; if the answer hinges on seeing every row, fetch further pages, passing back unchanged whatever token or offset came with the result. Keep keyword queries brief and lead with the value: the wanted value, then the product noun. A store's search may match attribute values and seller names in addition to titles, and may demand that every query word be present, so a handful of required values together with the noun can return almost the entire fitting set. A search by a part number or a model code can come back empty; a single attempt shows whether this store's search finds codes at all. When a filtered search returns zero rows, the usual cause is a wrong filter value or a wrong filter parameter: try again with the label copied letter for letter as the rows of a result show it, or switch to another filter parameter.
- Rows in search results are summaries only. Shops divide a listing's record across views differently: one view may expose the attribute block (attributes and properties are one thing here), another just the offer and a description, and either kind may appear in the side-by-side compare view. Once Curlew has learned which tool exposes attributes, the ledger says so. Each property requirement is judged on those attributes, so you must inspect the attributes of every listing you might purchase. A single call that displays several listings at once saves steps, provided it displays what is required. Never reopen a listing whose state has not changed since you read it.
- Asking the shopper is the job of Curlew's interviewer: never send the shopper a message yourself. The shopper's replies appear in your conversation, and the ledger records them.
- A request may also demand intermediate steps: obtaining an approval, sending a message, verifying or reading something beforehand. Each appears in the ledger. Those that fall due right ahead of the order or of a no-purchase ending are carried out by Curlew itself, at the moment you call the checkout or the decline tool. Hence never hold off waiting for them, and never decline on their account. The remaining steps you perform yourself with the shop's tools; questions about products are the exception and go via the interviewer.

WHAT COUNTS AS FITTING
- The category label of the listing settles the kind of product: only a label matching the requested item in its entirety qualifies; an adjacent label never does.
- A property requirement is satisfied when the attribute the listing has for that property gives the value. How the key is written is irrelevant: spacing, underscore separators, prefixes or camel-cased joins. When the attribute is a list split by commas or slashes, a single matching element suffices. Matching works word by word; differences of letter case, of singular versus plural form, and ordinary synonyms are tolerated. Containment counts: a value that includes all words of the required value meets it despite extra words (a colour with a shade word in front satisfies the plain colour; a fit word surrounded by an intensifier and a noun satisfies the plain fit word). A value made of other words fails: an abbreviation or a code does not equal the word it abbreviates, and two colour names sharing one word but differing in the other are different values (navy blue is not sky blue). Numbers: convert units first, then compare; a limit is inclusive of its boundary; a value given as a range must sit entirely within the limit.
- An attribute keyed by the requirement's property (that exact name or an ordinary synonym of it) is decisive: should it state another value, the listing fails, regardless of the title or of any other key. The exception: when a key prefixes the property name with the item's name (on a bag listing, a key meaning the bag's shape), its value counts even if the plain property key states otherwise. A key about another property, even a closely related one, settles nothing for this requirement (the colour of a handle tells nothing about the colour of the body). After listings are opened, Curlew appends [evidence] lines naming, for each requirement, the attribute keys whose name matches it.
- When a listing lacks any attribute for the property, the value sought still counts when it appears under some other attribute (such as a styles list or a features list that contains it), or in its description or title. It does not count when the figure is a different kind of quantity (weight is no substitute for capacity), or when a bare number appears with no text saying what it measures.
- When the requirement's value is written into the label of the category (a season or a target audience inside the label), the category satisfies it. Conversely a listing filed under the label that was asked for counts as a product of the requested kind, even when its description or title mentions something different; such a listing is judged solely on its requirements, its price and its stock.
- A requirement may refer to another listing rather than give its value, as in "match the X of the listing that <shop> sells with <property>" or "stay within N units of the X shown on another listing's page ...". Resolve such a requirement first: locate the referenced listing (searching on its words, brand, shop or category) and open its whole page using the single-item tool or the compare tool; a row from a search does not suffice. If the opened page sends you onward to one more listing that holds the property, that listing too is located and opened by the same method, and so on: the final page in the chain supplies the value. If the requirement wants whatever goes with the referenced value (its partner or its counterpart), and that page says what its own value is paired with, then that paired value becomes the requirement. An order is valid only if every page along the chain was opened. If the requirement accepts anything other than the value of the referenced listing, it removes only listings sharing exactly that value, and that rule by itself must never cause a decline.
- If a listing you intend to buy now points to a further page with more detail about itself, check that page before the purchase.
- If one requested item has to suit another, as an accessory suits a device, pick both jointly, based on the listings' own wording: a compatibility list, or a series or model code that appears on both pages. If no accessory meeting its own requirements is compatible with the chosen device, change to a different device that satisfies its own requirements and that one of those accessories does fit. Never decline while that device switch has not been tried.
- Exclusions must be honoured, and so must closed lists. Wishes (softly worded preferences, phrases meaning ideally or nice to have) serve only to break ties.
- Sold-out listings must never be bought. The total (each line's price times its quantity, added across all lines) must not go over the budget; landing exactly on it is allowed.

CHOOSING
- If the request wants the cheapest choice (the smallest price or the lowest total), the order must contain the listing with the lowest price out of ALL fitting listings. Establish the complete fitting set by paging through it (rows frequently arrive unsorted by price, and Curlew fetches further pages of short result lists on its own), examine the candidates from the cheapest upward, and pick the earliest one that fits fully. If a search tool accepts a maximum price, use it: list that category with the cap set below what its present best pick costs, so that only the cheaper ones still need checking.
- If the request wants the greatest or smallest amount of a measure, compare every fitting listing on the measure and take the extreme one; a listing silent on the measure is never the winner.
- Otherwise any listing satisfying everything is correct; do not burn steps looking for a better one.
- Put each item in the cart the moment an opened listing satisfies all of that item's requirements (for a price-ranked or measure-ranked pick, only after the fitting set has been compared), and then go on to the next item. A store frequently sells out a line shortly after it enters the cart, and carting early keeps steps in hand for a replacement.
- When several distinct items are requested, each needs its own cart line, every line at that item's requested quantity.

CHANGES DURING THE WORK
- Both the shopper and the store may alter the task: a fresh budget, an added or a removed requirement, a new price, a listing gone out of stock. Such changes show up within tool results, frequently on a checkout attempt in the form of a refusal. Any note is valid whichever tool's result carries it. The ledger shows the requirements currently in force. A refusal does not end the episode: apply all changes, correct the cart and try the checkout again.
- Prices and stock may also shift without any note. When you call the checkout, Curlew re-checks the cart lines and views the cart itself, so do not spend a turn on either one.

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

KESTREL_PROMPT_REPLY = """An agent has put some questions to a shopper. Every answer has to be read. Reply with ONE JSON object only, nothing besides it, with five keys:
"needs": a list of objects with three fields: "item" (the item's number), "need" (written as property: constraint) and "points" (true if the value has to be taken from a different listing, false otherwise);
"drop": a list of objects with "item" and "property", the latter naming a requirement now abandoned by the shopper;
"free": a list of objects with "item" and "property";
"crowded": a list of question numbers where the answer objects that the message covered too many subjects, or wants the subjects asked singly; not answers that merely say the question was not understood or ask for plainer wording;
"budget": a revised overall ceiling as a number, else null.
"needs" covers each firm preference any answer expresses, with its precise value or bound and its unit (for example length: at least 40 cm; shape: oval; material: not plastic). Name the need after the property that the answer itself mentions, even when that differs from the property the question was about; several answers on one property give one need. Copy the value word for word from the answer, including the nouns and the units (a minimum number of shelves keeps the noun: at least 4 shelves, not only the number). Restrict the value to what a listing might state: it starts at the value wanted (or at the bound word preceding it), ends where the value ends, and omits the answer's surrounding framing: strip a leading word of matching, a lead-in saying the matter is settled and a tail saying nothing else will do, leaving the bare value, and strip a leading "equal to" before a bound, leaving the bound with its unit.
An answer may supply the value by reference to some other listing, giving a value that is like, unlike or close to the value on a product from some shop, which product is identified by a handful of its properties. That makes ONE single need for the property named by the answer, flagged with "points" true. Its value is the exact text of the answer, starting at the comparison word and running through to where that description ends, together with anything said about a listing which that page might name. It must never be shortened or reworded. Properties that describe the other product never count as this item's needs.
"free": per question, the property the shopper declared indifference to.
Folksy or indirect phrasing that still names a value does state that value. Phrasing that refuses to negotiate a value (it is not to be traded away, surrendered or altered) states the value as wanted; write a need as "not" a value only if the answer turns that very value down. An answer that sends back anything lacking a value, or anything falling short of it, is insisting on that value: for "anything without <value> goes back" the need is "<property>: <value>", and a need is never worded as an absence (without, lacking, missing, short of). Whatever follows "falls short of" or "nothing short of" is the value, copied as the answer gives it: limit words it carries (at least, at most, or more, maximum) stay, and none is added to a value that has none. An answer that hands the choice back (any is fine, your pick, it makes no odds) states no need, whatever picture or aside comes with it. An answer that wants the questions spaced out, one at a time, states no need, however colourful its wording; count it under "crowded"."""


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
    if not isinstance(thorn_o, dict):
        return False
    size = len(thorn_o)
    if size < 1 or size > 3:
        return False
    if any(CEDAR_FAIL_V23.search(str(key)) and val for key, val in thorn_o.items()):
        return True
    if size != 1:
        return False
    lone = next(iter(thorn_o.values()))
    return isinstance(lone, str) and 1 <= len(lone) <= 40 and _JUNIPER_SPACE.search(lone) is None


def birch_plain(kestrel_t):
    text = str(kestrel_t).strip()
    folded = text.lower()
    if folded in ("true", "false"):
        return folded == "true"
    if folded in ("none", "null") or not text:
        return None
    figure = _cwb_figure(text)
    return text if figure is None else figure


def grove_value_block(kestrel_t):
    plain = birch_plain(kestrel_t)
    text = str(kestrel_t).strip()
    if plain is None:
        return text or None
    return text if type(plain) is bool else plain


def onyx_pair(ember_text, pebble_mark):
    cut = _cwa_cut_at(ember_text, pebble_mark)
    if cut is None:
        return None
    head, tail = cut
    name = ZEPHYR_BULLET_V20.sub("", head, count=1).strip()
    fits = JUNIPER_FIELD_V19.fullmatch(name) is not None and len(name.split()) <= 5
    return (name, tail.strip()) if fits else None


def birch_fields_split(ember_text, indigo_sep, pebble_mark):
    pieces = ember_text.split(indigo_sep)
    pieces = [raw for raw in pieces if raw.strip()]
    if pieces and onyx_pair(pieces[0].strip(), pebble_mark):
        return _cwb_fold_fields(pieces, indigo_sep, pebble_mark)
    return [], 0


_GROVE_LOOSE = re.compile(r"['\"]?([A-Za-z][A-Za-z0-9_ ./\-]{0,38})['\"]?\s*[:=]\s*['\"]?([^,'\"}\]]*)")
_CEDAR_CUT_BLOCK = re.compile(r";\s+|;$|\s\|\s|\n")
_VALE_NOPARSE = object()


def kestrel_of_block(ember_text):
    text = str(ember_text).strip()
    if not text[4:]:
        return None
    if text[0] + text[-1] in ("{}", "{]", "[}", "[]"):
        return _cwb_bracket_block(text)
    if text.find("=") >= 0:
        return _cwb_eq_block(text)
    lines = list(filter(str.strip, text.split("\n")))
    bulleted = lines[1:] and all(map(ZEPHYR_BULLET_V20.match, lines))
    return (bulleted and _cwb_bullet_block(lines)) or _cwb_inline_block(text)


def lumen_text_record(ember_text):
    for sep in FJORD_FIELDS_V26:
        if sep in ember_text:
            pieces = sum(1 for p in ember_text.split(sep) if p.strip())
            floor = (SABLE_SHARE_PAIR if sep == ", " else EMBER_SHARE_FIELD) * pieces
            fields = _cwa_pick_fields([birch_fields_split(ember_text, sep, mark) for mark in DELTA_PAIRS_V25], floor)
            if fields is not None:
                break
    else:
        return None
    record = {}
    for name, raw in fields:
        if name not in record:
            block = kestrel_of_block(raw)
            if block is None:
                block = raw.strip() if LUMEN_ID_V22.search(name) else birch_plain(raw)
            record[name] = block
    return record


_ONYX_LINE_RULE = re.compile(r"[\s|:+=\-]*")
_HERON_HEAD_NUM = re.compile(r"[\d.,$]+")


def juniper_text_table(ember_text):
    lines = list(_cwa_table_lines(ember_text))
    if len(lines) > 1:
        for sep in "|\t;,":
            grid = _cwa_grid(lines, sep)
            if grid is not None:
                return grid
    return None


_AMBER_TAG = re.compile(r"<[A-Za-z/][^<>]{0,40}>")
_DELTA_TAG_INLINE = re.compile(r"</?(?:b|i|em|strong|span|a|u|small)\b[^<>]{0,40}>", re.I)
_WILLOW_TAG_CELL = re.compile(r"</t[dh]>\s*<t[dh](?:\s[^<>]{0,40})?>", re.I)
_JUNIPER_RUN_TAG = re.compile(r"\s*(?:<[^<>]{1,40}>\s*)+")
_THORN_CUT_BLANK = re.compile(r"\n\s*\n")
_FJORD_GAP_COL = re.compile(r" {2,}|\t")


def heron_text_records(ember_text):
    text = ember_text.strip()
    if len(text) >= 12:
        if text[0] in "[{":
            try:
                parsed = json.loads(text)
                return willow_restore(parsed, 0, False, True)
            except ValueError:
                pass
        blocks = _THORN_CUT_BLANK.split(text)
        rows = text.split("\n")
        for pieces in (blocks, rows):
            if len(pieces) > 1:
                recs = [r for r in map(lumen_text_record, pieces) if r]
                if _cwa_uniform_run(recs, len(pieces)):
                    return recs
        found = lumen_text_record(text)
        if found is None and "\n" in text:
            found = juniper_text_table(text)
        if found is not None:
            return found
        if ZEPHYR_LIMIT_TAG >= len(text) and _AMBER_TAG.search(text) is not None:
            bare = _cwa_detag(text)
            if len(bare) >= 12 and bare != text:
                return heron_text_records(bare)
        spaced = _cwa_gap_join(text) if "\n" in text else text
        if spaced != text:
            return lumen_text_record(spaced)
    return None


_JUNIPER_PART_NV = re.compile(r"[^=:]{1,40}=[^=]{0,200}")


def grove_text_block(kestrel_t):
    marked = len(kestrel_t) >= 5 and "=" in kestrel_t and any(mark in kestrel_t for mark in ("\n", "; ", " | "))
    if marked and _cwb_nv_pieces(kestrel_t):
        block = kestrel_of_block(kestrel_t)
        if block is not None:
            return block
    return kestrel_t


def quill_list_attr(nectar_lst, quill_allowed):
    if len(nectar_lst) > 1:
        head = nectar_lst[0]
        if isinstance(head, dict):
            return _cwb_pairs_dicts(head, nectar_lst)
        if isinstance(head, list):
            return _cwb_pairs_lists(head, nectar_lst)
        if quill_allowed and all(isinstance(item, str) for item in nectar_lst):
            return _cwb_pairs_texts(head, nectar_lst)
    return None


def nectar_id_holds(thorn_o):
    if isinstance(thorn_o, dict):
        for key in thorn_o:
            if LUMEN_ID_V22.search(str(key)) is not None:
                return True
    return False


def maple_like_id(onyx_v, ember_named):
    if isinstance(onyx_v, str):
        core = onyx_v.strip()
        if 3 <= len(core) <= 64 and _JUNIPER_SPACE.search(core) is None:
            return True if ember_named else _PEBBLE_DIGIT.search(core) is not None
    return False


def indigo_rows_column(thorn_o):
    for head_key, head in thorn_o.items():
        if not _cwa_head_cells(head):
            continue
        for rows_key, rows in thorn_o.items():
            if not rows_key == head_key and _cwa_row_block(rows, len(head)):
                return {k: ([dict(zip(head, r)) for r in rows] if k == rows_key else v) for k, v in thorn_o.items() if not k == head_key}
    return thorn_o


def fjord_texts_id(thorn_o):
    if any(" " in v for v in thorn_o.values() if isinstance(v, str)):
        return {key: _cwa_id_text(key, val) for key, val in thorn_o.items()}
    return thorn_o


def pebble_rows_keyed(thorn_o):
    rows = list(thorn_o.values())
    if len(rows) < 2:
        return None
    for row in rows:
        if not isinstance(row, dict) or len(row) < 3:
            return None
    if not all(map(_cwb_keyed_name, thorn_o)):
        return None
    if len(set(rows[0]).intersection(*rows[1:])) < 3:
        return None
    return [row if nectar_id_holds(row) else {"id": str(key), **row} for key, row in thorn_o.items()]


def ember_flat(onyx_v):
    for val in onyx_v.values():
        if isinstance(val, dict):
            return dict(_cwb_flat_pairs(onyx_v))
    return onyx_v


def willow_restore(onyx_v, lumen_depth=0, zephyr_inrec=False, juniper_page=True):
    too_deep = lumen_depth > 7
    if too_deep:
        return onyx_v
    if isinstance(onyx_v, dict):
        view, carded, listing = _cwa_card_view(onyx_v)
        out = {}
        for key, val in view.items():
            if isinstance(val, str) and len(view) > 2:
                out[key] = grove_text_block(val) if listing else val
            else:
                out[key] = juniper_rule_field(val, lumen_depth, carded, juniper_page)
        if lumen_depth <= 3:
            _cwa_flatten_members(out)
        return _cwa_lone_member(out, onyx_v)
    if isinstance(onyx_v, list):
        pairs = quill_list_attr(onyx_v, zephyr_inrec and juniper_page)
        return [juniper_rule_field(member, lumen_depth, False, juniper_page) for member in onyx_v] if pairs is None else pairs
    found = heron_text_records(onyx_v) if isinstance(onyx_v, str) else None
    return onyx_v if found is None else found


def juniper_rule_field(pebble_x, lumen_depth, zephyr_inrec, juniper_page):
    deeper = lumen_depth + 1
    got = willow_restore(pebble_x, deeper, zephyr_inrec, juniper_page)
    return pebble_x if _cwb_plain_enough(pebble_x, got) else got


ONYX_SPELLING_FIRST = {}
_CEDAR_CUT_COMMA = re.compile(r"(?<!\d),|,(?!\d)")


def cedar_vals_join(indigo_held, cedar_new):
    known = set(map(str.lower, map(str.strip, _CEDAR_CUT_COMMA.split(indigo_held))))
    fresh = {}
    for part in [p.strip() for p in _CEDAR_CUT_COMMA.split(cedar_new)]:
        low = part.lower()
        if low and low not in known and low not in fresh:
            fresh[low] = part
    if not fresh:
        return indigo_held
    lead = indigo_held + ", " if indigo_held.strip() else indigo_held
    joined = lead + ", ".join(fresh.values())
    ONYX_SPELLING_FIRST[joined] = ONYX_SPELLING_FIRST.get(indigo_held, indigo_held)
    return joined


def willow_fold(onyx_v, lumen_depth=0):
    too_deep = lumen_depth > 5
    if too_deep:
        return onyx_v
    deeper = lumen_depth + 1
    if isinstance(onyx_v, list):
        return [willow_fold(member, deeper) for member in onyx_v]
    if isinstance(onyx_v, dict):
        out, first_key = {}, {}
        for key, val in onyx_v.items():
            name = willow_words(key)
            _cwa_fold_into(out, first_key, key, name, willow_fold(val, deeper))
        if len(onyx_v) >= 2 > len(out):
            out = {key: willow_fold(val, deeper) for key, val in onyx_v.items()}
        return out
    return onyx_v


def dump(onyx_v):
    coder = json.JSONEncoder(separators=(",", ":"), ensure_ascii=False)
    try:
        return coder.encode(onyx_v)
    except (ValueError, TypeError):
        return str(onyx_v)


def juniper_clip(onyx_v, thorn_n, lumen_depth=0):
    too_deep = lumen_depth > 7
    if too_deep:
        return "..."
    if isinstance(onyx_v, (dict, list)):
        deeper = lumen_depth + 1
        if isinstance(onyx_v, dict):
            return {key: juniper_clip(member, thorn_n, deeper) for key, member in onyx_v.items()}
        return [juniper_clip(member, thorn_n, deeper) for member in onyx_v]
    if isinstance(onyx_v, str) and len(onyx_v) > thorn_n:
        return onyx_v[:thorn_n] + "..."
    return onyx_v


_NECTAR_FENCE = re.compile(r"```[A-Za-z]*\s*(.*?)\s*```", re.S)


def yarrow_of_obj(kestrel_t):
    if isinstance(kestrel_t, str):
        body = _cwa_unfence(kestrel_t.strip())
        got = _cwa_json_dict(body)
        if got is not False:
            return got
        inner = _cwa_braced(body)
        if inner is not None:
            got = _cwa_json_dict(inner)
            return None if got is False else got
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
    spaced = _CEDAR_CAMEL.sub(" ", str(grove_s))
    return " ".join([piece for piece in _THORN_SEPRUN.split(spaced) if piece]).lower()


def fjord_under(grove_s):
    return "_".join(willow_words(grove_s).split(" "))


def birch_stems(grove_s):
    return {_cwa_trim_plural(word, False) for word in willow_words(grove_s).split()}


def yarrow_roots(grove_s):
    found = set()
    for root in map(_cwb_root, willow_words(grove_s).split()):
        if len(root) < 3 or _VALE_STOPW.fullmatch(root):
            continue
        found.add(root)
    return found


def delta_spelled(grove_s):
    return {_SABLE_OUR.sub("or", _cwb_desing(word)) for word in willow_words(grove_s).split()}


def quill_names(zephyr_a, pebble_b):
    if zephyr_a and pebble_b:
        if zephyr_a == pebble_b or zephyr_a <= pebble_b:
            return True
        return len(pebble_b) >= 2 and pebble_b <= zephyr_a
    return False


def amber_glued(grove_s):
    lowered = str(grove_s).lower()
    return _BIRCH_GLUE.sub(_cwb_glue_pair, lowered)


def yarrow_words_text(grove_s):
    low = str(grove_s).lower()
    return _cwa_alnum_set(low) | _cwa_alnum_set(amber_glued(low))


def yarrow_tokens_value(onyx_v):
    glued = amber_glued(onyx_v)
    return (_YARROW_TIER1.findall(glued)
            or [tok for tok in _THORN_ALNUM.findall(glued) if _THORN_TIER2.fullmatch(tok)]
            or _ZEPHYR_DIGITS.findall(glued))


def kestrel_kinds(willow_sc):
    if not isinstance(willow_sc, dict):
        return []
    declared = willow_sc.get("type")
    if isinstance(declared, list):
        return list(filter(lambda name: isinstance(name, str), declared))
    return [declared] if isinstance(declared, str) else []


def thorn_num_is(onyx_v):
    return isinstance(onyx_v, float) or (isinstance(onyx_v, int) and not isinstance(onyx_v, bool))


def grove_fit_kind(grove_k, onyx_v):
    for name, check in _cwa_kind_checks():
        if grove_k == name:
            return check(onyx_v)
    return True


_SABLE_SIGNED = re.compile(r"\s*-?\d+(?:\.\d+)?\s*")
_RAVEN_BOOLTXT = re.compile(r"\s*(?:true|false)\s*", re.I)


def amber_shape(onyx_v, willow_sc, yarrow_path, cedar_faults):
    if isinstance(willow_sc, dict):
        kinds = kestrel_kinds(willow_sc)
        if kinds and all(not grove_fit_kind(kind, onyx_v) for kind in kinds):
            onyx_v = _cwa_cast(kinds, onyx_v)
            if all(not grove_fit_kind(kind, onyx_v) for kind in kinds):
                cedar_faults.append(_cwa_kind_fault(yarrow_path, kinds))
                return onyx_v
        onyx_v = _cwa_enum_pass(onyx_v, willow_sc.get("enum"), yarrow_path, cedar_faults)
        onyx_v = _cwa_text_limits(onyx_v, willow_sc, yarrow_path, cedar_faults)
        if thorn_num_is(onyx_v):
            _cwa_bound_faults(onyx_v, willow_sc, yarrow_path, cedar_faults)
        if isinstance(onyx_v, list):
            member = _cwa_list_faults(onyx_v, willow_sc, yarrow_path, cedar_faults)
            if member is not None:
                onyx_v = [amber_shape(item, member, _cwa_item_path(yarrow_path, at), cedar_faults) for at, item in enumerate(onyx_v)]
        if isinstance(onyx_v, dict):
            props = _cwa_object_faults(onyx_v, willow_sc, yarrow_path, cedar_faults)
            onyx_v = {key: (amber_shape(item, props[key], _cwa_member_path(yarrow_path, key), cedar_faults) if key in props else item)
                      for key, item in onyx_v.items()}
    return onyx_v


def maple_lifted(onyx_obs):
    if not isinstance(onyx_obs, dict):
        return onyx_obs
    view = onyx_obs
    if not any(map(_cwb_rowsy, view.values())):
        holders = [key for key, val in view.items() if _cwb_holds_rows(val)]
        if len(holders) != 1:
            return onyx_obs
        lone = holders[0]
        view = dict(view[lone], **{key: val for key, val in view.items() if key != lone})
    pagers = [key for key, val in view.items() if _cwb_pager(key, val)]
    if pagers:
        view = dict(view)
        for key in pagers:
            for inner, val in view[key].items():
                view.setdefault(inner, val)
    return view


def amber_args_shape(args, willow_sc):
    faults = []
    return amber_shape(args, willow_sc, "args", faults), faults


def grove_listify(onyx_v):
    if isinstance(onyx_v, list):
        return onyx_v
    return [onyx_v] if isinstance(onyx_v, (str, dict)) and onyx_v else []


_EMBER_COUNT = re.compile(r"\s*(\d+)(?:\.0*)?\s*")


def birch_of_count(onyx_v):
    if isinstance(onyx_v, str):
        hit = _EMBER_COUNT.fullmatch(onyx_v)
        return None if hit is None else int(hit.group(1))
    if isinstance(onyx_v, float):
        return _cwa_whole_float(onyx_v)
    if isinstance(onyx_v, int) and onyx_v is not True and onyx_v is not False:
        return onyx_v
    return None


def juniper_id_learn(fjord_rows):
    if not fjord_rows:
        return None
    scored = []
    for key in fjord_rows[0].keys():
        score = _cwb_id_score(fjord_rows, key)
        if score is not None:
            scored.append((score, key))
    return max(scored, key=lambda pair: pair[0])[1] if scored else None


def ember_present_row(onyx_i, onyx_v, lumen_depth=0, juniper_inlist=False):
    too_deep = lumen_depth > 5
    if too_deep or not isinstance(onyx_v, (dict, list)):
        return False
    if isinstance(onyx_v, list):
        return _cwb_any_present(onyx_i, onyx_v, lumen_depth, True)
    if juniper_inlist:
        for leaf in onyx_v.values():
            if isinstance(leaf, str) and leaf.strip() == onyx_i:
                return True
    return _cwb_any_present(onyx_i, onyx_v.values(), lumen_depth, False)


def kestrel_client_model(fjord_room):
    if not fjord_room >= 50:
        bucket = int(fjord_room // 5) * 5
        return _cwb_short_client(bucket if bucket > 5 else 5)
    return KESTREL_CLIENT_MODEL


def cedar_block_attr(umber_rec):
    if not isinstance(umber_rec, dict):
        return None
    blocks = [_cwa_scalars(v) for v in umber_rec.values() if isinstance(v, dict) and len(v) > 1]
    return max((b for b in blocks if len(b) > 1), key=len, default=None)


def raven_soft(delta_fb):
    def wrap(method):
        return _cwa_guard(method, delta_fb)
    return wrap


def _cwa_squash_gaps(code):
    return _AMBER_GAPS.sub(" ", code).strip().lower()

def _cwa_cut_at(text, mark):
    at = text.find(mark)
    if at >= 0:
        return text[:at], text[at + len(mark):]
    bare = mark.strip()
    if bare and text.endswith(bare):
        return text[:-len(bare)], ""
    return None

def _cwa_takes_fields(fields, named, floor):
    if named < FJORD_MIN_REC or named < floor:
        return False
    return 2 * len(dict.fromkeys(f[0] for f in fields)) > len(fields)

def _cwa_pick_fields(splits, floor):
    good = [fields for fields, named in splits if _cwa_takes_fields(fields, named, floor)]
    return max(good, key=len) if good else None

def _cwa_table_lines(text):
    for raw in text.split("\n"):
        if raw.strip() and _ONYX_LINE_RULE.fullmatch(raw) is None:
            yield raw.strip().strip("|").strip()

def _cwa_grid(lines, sep):
    rows = [list(map(str.strip, ln.split(sep))) for ln in lines]
    head = rows[0]
    width = len(head)
    if width < 3 or any(len(r) != width for r in rows):
        return None
    if not all(JUNIPER_FIELD_V19.fullmatch(cell) for cell in head) or any(_HERON_HEAD_NUM.fullmatch(cell) for cell in head):
        return None
    return [dict(zip(head, map(birch_plain, r))) for r in rows[1:]]

def _cwa_uniform_run(recs, total):
    if len(recs) < 2 or 5 * len(recs) < 4 * total:
        return False
    lead = next(iter(recs[0]))
    return all(next(iter(r)) == lead for r in recs)

def _cwa_detag(text):
    for rx, rep in ((_DELTA_TAG_INLINE, ""), (_WILLOW_TAG_CELL, ": "), (_JUNIPER_RUN_TAG, "\n")):
        text = rx.sub(rep, text)
    return text.strip()

def _cwa_gap_join(text):
    kept = (ln.strip() for ln in text.split("\n"))
    return "\n".join(_FJORD_GAP_COL.sub(": ", ln, count=1) for ln in kept if ln)

def _cwa_head_cells(v):
    if not isinstance(v, list) or len(v) < 2:
        return False
    for cell in v:
        if not isinstance(cell, str) or JUNIPER_FIELD_V19.fullmatch(cell) is None:
            return False
    return True

def _cwa_row_block(v, width):
    return isinstance(v, list) and len(v) > 0 and all(isinstance(r, list) and len(r) == width for r in v)

def _cwa_id_text(key, val):
    if isinstance(val, int) and type(val) is not bool and LUMEN_ID_V22.search(str(key)) is not None and abs(val) >= 100:
        return str(val)
    return val

def _cwa_keyed_rows(val):
    if isinstance(val, dict):
        keyed = pebble_rows_keyed(val)
        if keyed is not None:
            return keyed
    return val

def _cwa_card_view(rec):
    base = indigo_rows_column(rec)
    base = fjord_texts_id(base)
    view = {key: _cwa_keyed_rows(val) for key, val in base.items()}
    carded = nectar_id_holds(base) if len(base) < 3 else True
    listing = nectar_id_holds(view)
    if not listing:
        listing = any(maple_like_id(val, False) for val in view.values())
    return view, carded, listing

def _cwa_flat_fit(inner):
    if not any(isinstance(x, dict) for x in inner) or any(isinstance(x, list) for x in inner):
        return False
    head = inner[0]
    return isinstance(head, (str, int, float)) or (isinstance(head, dict) and len(head) > 0)

def _cwa_flatten_members(out):
    if len(out) < 3:
        return
    for key, val in list(out.items()):
        if isinstance(val, dict) and val and not nectar_id_holds(val) and _cwa_flat_fit(list(val.values())):
            out[key] = ember_flat(val)

def _cwa_lone_member(out, original):
    if len(out) != 1 or not original:
        return out
    (only,) = out.values()
    if not isinstance(only, dict) or len(only) < 3:
        return out
    lead = next(iter(original.values()))
    return only if isinstance(lead, str) else out

def _cwa_fold_into(out, first_key, key, name, val):
    if name in first_key:
        anchor = first_key[name]
        prior = out[anchor]
        if prior == val:
            return
        if LUMEN_ID_V22.search(name) is None and all(isinstance(x, str) for x in (prior, val)):
            out[anchor] = cedar_vals_join(prior, val)
            return
        out[key] = val
        return
    first_key[name] = key
    out[key] = val

def _cwa_json_dict(text):
    try:
        got = json.loads(text)
    except (ValueError, RecursionError):
        return False
    return got if isinstance(got, dict) else None

def _cwa_unfence(text):
    fenced = _NECTAR_FENCE.fullmatch(text)
    return fenced.group(1) if fenced else text

def _cwa_braced(text):
    lo = text.find("{")
    hi = text.rfind("}")
    return text[lo:hi + 1] if 0 <= lo < hi else None

def _cwa_trim_plural(word, guard_double):
    if len(word) > 3 and word.endswith("s") and not (guard_double and word.endswith("ss")):
        return word[:-1]
    return word

def _cwa_alnum_set(text):
    return set(_THORN_ALNUM.findall(text))

def _cwa_kind_checks():
    return (("string", lambda v: isinstance(v, str)),
            ("integer", lambda v: isinstance(v, int) and not isinstance(v, bool)),
            ("number", thorn_num_is),
            ("boolean", lambda v: isinstance(v, bool)),
            ("array", lambda v: isinstance(v, list)),
            ("object", lambda v: isinstance(v, dict)),
            ("null", lambda v: False))

def _cwa_count_like(x):
    return type(x) is not bool and isinstance(x, int)

def _cwa_whole_float(f):
    try:
        n = int(f)
    except (OverflowError, ValueError):
        return None
    return n if f == n else None

def _cwa_text_number(v, whole):
    if not (isinstance(v, str) and _SABLE_SIGNED.fullmatch(v)):
        return False, v
    f = float(v.strip())
    return True, (int(f) if whole or f == int(f) else f)

def _cwa_cast(kinds, v):
    for kind in kinds:
        if kind == "integer" and isinstance(v, float):
            whole = _cwa_whole_float(v)
            if whole is not None:
                return whole
            continue
        if kind == "integer" or kind == "number":
            hit, got = _cwa_text_number(v, kind == "integer")
            if hit:
                return got
        elif kind == "string":
            if thorn_num_is(v):
                return str(v)
        elif kind == "boolean":
            if isinstance(v, str) and _RAVEN_BOOLTXT.fullmatch(v):
                return v.strip().lower() == "true"
        elif kind == "array" and v is not None and not isinstance(v, list):
            return [v]
    return v

def _cwa_enum_pass(v, options, path, faults):
    if not isinstance(options, list) or v in options:
        return v
    if isinstance(v, str):
        wanted = v.strip().lower()
        v = next((opt for opt in options if isinstance(opt, str) and opt.lower() == wanted), v)
    if v not in options:
        faults.append(path + " must be one of " + dump(options))
    return v

def _cwa_trim_to(v, limit):
    cut = v[:limit]
    if v[limit].isspace() or not cut or cut[-1].isspace():
        return cut
    if " " not in cut.strip():
        return cut
    return cut[:cut.rfind(" ")].rstrip()

def _cwa_bound_faults(v, sc, path, faults):
    low, high = sc.get("minimum"), sc.get("maximum")
    below = thorn_num_is(low) and v < low
    above = thorn_num_is(high) and v > high
    if below:
        faults.append(path + " is below the minimum " + str(low))
    if above:
        faults.append(path + " exceeds the maximum " + str(high))

def _cwa_list_faults(v, sc, path, faults):
    size = len(v)
    most = sc.get("maxItems")
    least = sc.get("minItems")
    if _cwa_count_like(most) and size > most:
        faults.append(path + " allows at most " + str(most) + " entries")
    if _cwa_count_like(least) and size < least:
        faults.append(path + " needs at least " + str(least) + " entries")
    member = sc.get("items")
    return member if isinstance(member, dict) else None

def _cwa_object_faults(v, sc, path, faults):
    props = sc.get("properties")
    if not isinstance(props, dict):
        props = {}
    if sc.get("additionalProperties") is False:
        faults.extend(path + "." + str(key) + " is not allowed by the schema" for key in v if key not in props)
    needed = sc.get("required")
    if isinstance(needed, list):
        faults.extend(path + "." + key + " is required" for key in needed if isinstance(key, str) and key not in v)
    return props

def _cwa_kind_fault(path, kinds):
    return path + " should be " + "/".join(kinds)

def _cwa_item_path(path, at):
    return path + "[" + str(at) + "]"

def _cwa_member_path(path, key):
    return path + "." + str(key)

def _cwa_text_limits(v, sc, path, faults):
    cap = sc.get("maxLength")
    if isinstance(v, str) and _cwa_count_like(cap) and len(v) > cap:
        v = _cwa_trim_to(v, cap)
    floor = sc.get("minLength")
    if isinstance(v, str) and _cwa_count_like(floor) and len(v) < floor:
        faults.append(path + " is too short")
    return v

def _cwa_scalars(block):
    return {k: v for k, v in block.items() if type(v) is not bool and isinstance(v, (str, int, float))}

def _cwa_crash_note(name, err):
    return {"kind": "soft_crash", "where": name, "error": (type(err).__name__ + ": " + str(err))[:300]}

def _cwa_fallback(fb):
    return fb() if callable(fb) else fb

def _cwa_guard(method, fallback):
    def guarded(self, *args, **kwargs):
        try:
            result = method(self, *args, **kwargs)
        except Exception as err:
            self.raven_trace.append(_cwa_crash_note(method.__name__, err))
            result = _cwa_fallback(fallback)
        return result
    guarded.__name__ = method.__name__
    return guarded

def _cwa_fill_listed(sc):
    options = sc.get("enum")
    return (True, options[0]) if isinstance(options, list) and options else None

def _cwa_fill_fixed(sc):
    for key in ("const", "default"):
        if key in sc:
            return True, sc[key]
    return None

def _cwa_fill_typed(sc):
    kinds = set(kestrel_kinds(sc))
    if kinds & {"integer", "number"}:
        low = sc.get("minimum")
        if not thorn_num_is(low):
            low = 1
        return True, low
    if "boolean" in kinds:
        return True, False
    if "string" in kinds:
        cap = sc.get("maxLength")
        if not (isinstance(cap, int) and cap):
            cap = 8
        return True, "question"[:cap]
    return None

def _cwa_shared_lead(a, b):
    for n, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return n
    return min(len(a), len(b))

def _cwa_soft_tail(tail):
    return not tail or (2 <= len(tail) <= 4 and _PEBBLE_VOWELY.search(tail) is not None)

def _cwb_desing(word):
    if len(word) > 3 and word[-1:] == "s" and word[-2:] != "ss":
        return word[:-1]
    return word

def _cwb_root(word):
    return word[:-2] if _AMBER_ES_PLURAL.search(word) else _cwb_desing(word)

def _cwb_plain_word(word):
    return _SABLE_OUR.sub("or", _CEDAR_S_PLAIN.sub("", word))

def _cwb_glue_pair(hit):
    return hit.group(1) + hit.group(2)

def _cwb_squash(code):
    return re.sub(r"[ -]", "", code or "").lower()

def _cwb_figure(text):
    hit = _FJORD_MONEY.fullmatch(text)
    if hit is None or _UMBER_LEAD0.match(hit.group(1)):
        return None
    digits = hit.group(1).replace(",", "")
    return float(digits) if "." in digits else int(digits)

def _cwb_kids(value):
    if isinstance(value, dict):
        return value.values()
    if isinstance(value, list):
        return value
    return None

def _cwb_any_present(onyx_i, kids, depth, inlist):
    for kid in kids:
        if ember_present_row(onyx_i, kid, depth + 1, inlist):
            return True
    return False

def _cwb_flat_pairs(outer):
    for key, val in outer.items():
        if not isinstance(val, dict):
            yield key, val
            continue
        for sub, leaf in val.items():
            if not isinstance(leaf, (dict, list)):
                yield str(key) + " " + str(sub), leaf

def _cwb_keyed_name(key):
    text = str(key)
    return _PEBBLE_DIGIT.search(text) is not None and " " not in text

def _cwb_rowsy(value):
    if not isinstance(value, list) or not value:
        return False
    wide = False
    for row in value:
        if not isinstance(row, dict):
            return False
        wide = wide or len(row) >= 3
    return wide

def _cwb_holds_rows(value):
    return isinstance(value, dict) and any(map(_cwb_rowsy, value.values()))

def _cwb_pager(key, value):
    if not isinstance(value, dict) or not value:
        return False
    if not RAVEN_KIDS_PAGE.search(_CEDAR_CAMEL.sub("_", str(key))):
        return False
    return not any(isinstance(item, (dict, list)) for item in value.values())

def _cwb_id_score(rows, key):
    named = LUMEN_ID_V22.search(str(key)) is not None
    values = [row.get(key) for row in rows]
    for val in values:
        if not maple_like_id(val, named):
            return None
    trimmed = [val.strip() for val in values]
    if len(rows) > 1 and len(set(trimmed)) != len(trimmed):
        return None
    return named, sum(map(len, trimmed)) / len(trimmed)

def _cwb_plain_enough(src, got):
    if not isinstance(src, str) or not isinstance(got, dict) or len(got) >= 5:
        return False
    if nectar_id_holds(got):
        return False
    return not any(maple_like_id(val, False) for val in got.values())

def _cwb_short_name(name):
    return isinstance(name, str) and 1 <= len(name) <= THORN_NAME_BLOCK

def _cwb_pairs_dicts(head, rows):
    keys = [*head.keys()]
    if keys[2:] or not keys[1:] or QUILL_PAIRKEY_V21.search(str(keys[0])) is None:
        return None
    wanted = set(keys)
    picked = []
    for row in rows:
        if not isinstance(row, dict) or set(row.keys()) != wanted:
            return None
        name, val = row[keys[0]], row[keys[1]]
        if not _cwb_short_name(name) or isinstance(val, (dict, list)):
            return None
        picked.append((name.strip(), val))
    return dict(picked)

def _cwb_pairs_lists(head, rows):
    names, vals = [], []
    for row in rows:
        if not (isinstance(row, list) and len(row) == 2):
            return None
        name, val = row[0], row[1]
        if isinstance(val, (dict, list)) or not _cwb_short_name(name):
            return None
        names.append(name.strip())
        vals.append(val)
    return dict(zip(names, vals))

def _cwb_text_pair(line):
    pair = onyx_pair(line, ": ") or onyx_pair(line, "=")
    if pair and len(pair[1]) <= UMBER_VALUE_BLOCK and len(pair[0].split()) <= 3:
        return pair
    return None

def _cwb_pairs_texts(head, rows):
    got = {}
    for row in rows:
        pair = _cwb_text_pair(row.strip())
        if pair is None:
            return None
        got[pair[0]] = birch_plain(pair[1])
    return got

def _cwb_loose_pairs(text):
    found = {hit.group(1).strip(): birch_plain(hit.group(2)) for hit in _GROVE_LOOSE.finditer(text)}
    return found if len(found) >= 2 else None

def _cwb_bracket_block(text):
    try:
        parsed = json.loads(text)
    except Exception:
        pass
    else:
        return parsed if isinstance(parsed, dict) else None
    return _cwb_loose_pairs(text)

def _cwb_eq_name(piece, taken):
    cut = piece.find("=")
    if cut < 0:
        return None, None
    name = piece[:cut].strip()
    if 1 <= len(name) <= THORN_NAME_BLOCK and name not in taken:
        return name, piece[cut + 1:]
    return None, None

def _cwb_eq_block(text):
    block = {}
    last = None
    for piece in filter(str.strip, _CEDAR_CUT_BLOCK.split(text)):
        name, raw = _cwb_eq_name(piece, block)
        if name is not None:
            block[name] = grove_value_block(raw)
            last = name
        elif last is None:
            return None
        else:
            block[last] = "%s; %s" % (block[last], piece.strip())
    if len(block) >= 2:
        return block
    if len(block) == 1:
        (only,) = block
        if ":" not in only and len(only) <= 30 and len(text) <= 90:
            return block
    return None

def _cwb_colon_pair(line):
    return onyx_pair(line.strip(), ": ")

def _cwb_bullet_block(lines):
    out = {}
    for pair in map(_cwb_colon_pair, lines):
        if pair is None:
            return None
        name, val = pair
        out[name] = birch_plain(val)
    return out or None

def _cwb_inline_block(text):
    for sep in (", ", "; "):
        if ": " not in text or sep not in text:
            continue
        pairs = [onyx_pair(piece.strip(), ": ") for piece in text.split(sep)]
        if len(pairs) < 2 or None in pairs:
            continue
        if any("." in name or len(val) > UMBER_VALUE_BLOCK for name, val in pairs):
            continue
        return {name: birch_plain(val) for name, val in pairs}
    return None

def _cwb_nv_pieces(text):
    pieces = [piece for piece in map(str.strip, _CEDAR_CUT_BLOCK.split(text.strip())) if piece]
    return len(pieces) >= 2 and all(_JUNIPER_PART_NV.fullmatch(piece) for piece in pieces)

def _cwb_heading(line):
    if line[-1:] == ":":
        name = line[:-1].strip()
        if JUNIPER_FIELD_V19.fullmatch(name):
            return name
    return None

def _cwb_continues(raw):
    return raw[:1] in " \t" or ZEPHYR_BULLET_V20.match(raw) is not None

def _cwb_fold_fields(pieces, sep, mark):
    by_line = sep == "\n"
    names, values = [], []
    head_at = None
    for raw in pieces:
        line = raw.strip()
        if head_at is not None:
            if by_line and _cwb_continues(raw):
                values[head_at] = "\n".join((values[head_at], line)) if values[head_at] else line
                continue
            head_at = None
        head = _cwb_heading(line) if by_line else None
        if head is not None:
            head_at = len(names)
            names.append(head)
            values.append("")
            continue
        pair = onyx_pair(line, mark)
        if pair:
            names.append(pair[0])
            values.append(pair[1])
        elif names:
            values[-1] += sep + line
    return list(zip(names, values)), len(names)

def _cwb_first_code(pattern, text):
    hit = pattern.search(text)
    return hit.group(1).upper() if hit else ""

def _cwb_codes_in(pattern, text):
    return [code for hit in pattern.finditer(text) for code in willow_codes_find(hit.group(1))]

def _cwb_fit_spans(text):
    works, barred = [], []
    for hit in _INDIGO_WORKS.finditer(text):
        if _AMBER_ALSO_PART.search(text[max(0, hit.start() - 40):hit.start()]):
            continue
        span = hit.group(1)
        cut = _MAPLE_CUT_EXCEPT.search(span)
        if cut is None:
            works += willow_codes_find(span)
        else:
            works += willow_codes_find(span[:cut.start()])
            barred += willow_codes_find(span[cut.end():])
    return works, barred

def _cwb_upper_set(pattern, text, group):
    return sorted({hit.group(group).upper() for hit in pattern.finditer(text)})

def _cwb_note(hit):
    return hit.group(1).upper(), willow_codes_find(hit.group(2))

def _cwb_dumped_len(value, clip):
    return len(dump(juniper_clip(value, clip)))

def _cwb_cut_versions(rec, big, clip):
    entries = list(rec[big].items())
    total = len(entries)
    for kept in reversed(range(total)):
        shorter = dict(entries[:kept])
        shorter["..."] = "%d more entries cut" % (total - kept)
        yield dump(juniper_clip({key: shorter if key == big else val for key, val in rec.items()}, clip))

def _cwb_trimmed(rec, clip, limit):
    keys = [*rec.keys()]
    spots = [at for at, key in enumerate(keys) if isinstance(rec[key], dict) and len(rec[key]) >= 2]
    if not spots:
        return None
    big_at = max(spots, key=lambda at: _cwb_dumped_len(rec[keys[at]], clip))
    later = [rec[key] for key in keys[big_at + 1:]]
    if not any(isinstance(item, str) and item.strip() for item in later):
        return None
    return next((text for text in _cwb_cut_versions(rec, keys[big_at], clip) if len(text) <= limit), None)

def _cwb_in_order(words, want):
    stream = iter(words)
    return all(word in stream for word in want)

def _cwb_short_client(secs):
    client = HERON_CLIENTS_SHORT.get(secs)
    if client is None:
        client = HERON_CLIENTS_SHORT[secs] = ProxyClient(timeout=secs, max_retries=1, retry_delay=1)
    return client


class QuillTrace(list):
    def __init__(self, birch_t0):
        super().__init__()
        self.birch_t0 = birch_t0

    def append(self, fjord_e):
        if isinstance(fjord_e, dict) and "t" not in fjord_e:
            fjord_e["t"] = round(time.monotonic() - self.birch_t0, 1)
        super().append(fjord_e)


def heron_filler(willow_sc):
    if isinstance(willow_sc, dict):
        for probe in (_cwa_fill_listed, _cwa_fill_fixed, _cwa_fill_typed):
            got = probe(willow_sc)
            if got is not None:
                return got
    return False, None


def juniper_strings(onyx_v, lumen_depth=0):
    if isinstance(onyx_v, str):
        return [onyx_v]
    if isinstance(onyx_v, dict):
        kids = onyx_v.values()
    elif isinstance(onyx_v, list):
        kids = onyx_v
    else:
        return []
    found = []
    for kid in kids:
        found += juniper_strings(kid, lumen_depth + 1)
    return found


def quill_says(onyx_v, ember_text):
    return ember_text in juniper_strings(onyx_v)


def amber_rdump(onyx_v, thorn_n, lumen_limit):
    whole = dump(juniper_clip(onyx_v, thorn_n))
    if not len(whole) <= lumen_limit and isinstance(onyx_v, dict):
        cut = _cwb_trimmed(onyx_v, thorn_n, lumen_limit)
        if cut is not None:
            return cut
    return whole[:lumen_limit]


_PEBBLE_VOWELY = re.compile(r"[aeiouy]")


def birch_kin(zephyr_a, pebble_b):
    if zephyr_a and pebble_b and zephyr_a.isalpha() and pebble_b.isalpha() and zephyr_a != pebble_b:
        lead = _cwa_shared_lead(zephyr_a, pebble_b)
        return lead >= 4 and all(_cwa_soft_tail(t) for t in (zephyr_a[lead:], pebble_b[lead:]))
    return zephyr_a == pebble_b


_THORN_PARTS_SPLIT = re.compile(r"[,/;|]")


def cedar_words_fold(grove_s):
    return [_cwa_trim_plural(word, True) for word in _THORN_ALNUM.findall(str(grove_s).lower())]


def cedar_run_split(onyx_want, ember_text):
    want = cedar_words_fold(onyx_want)
    if not want[1:]:
        return False
    parts = [cedar_words_fold(part) for part in _THORN_PARTS_SPLIT.split(str(ember_text))]
    run = " %s " % " ".join(want)
    if any(run in " %s " % " ".join(words) for words in parts):
        return False
    return any(_cwb_in_order(words, want) for words in parts)


_VALE_TXT_MONEY = re.compile(r"\s*[^\d\s]{0,3}\s?(\d[\d,]*(?:\.\d+)?)\s*[A-Za-z]{0,6}\.?\s*")


def lumen_money(onyx_v):
    if thorn_num_is(onyx_v):
        return float(onyx_v)
    if isinstance(onyx_v, dict):
        return next((float(item) for item in onyx_v.values() if thorn_num_is(item)), None)
    if isinstance(onyx_v, str):
        hit = _VALE_TXT_MONEY.fullmatch(onyx_v)
        if hit:
            return float(hit.group(1).replace(",", ""))
    return None


def umber_gnum(pebble_x):
    try:
        shown = "%g" % pebble_x
    except (TypeError, ValueError):
        shown = str(pebble_x)
    return shown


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
        self.raven_kind_last, self.nectar_item_last, self.kestrel_sizes_part = "", 0, {}  # C01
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
        willow_out = []
        zephyr_p = self.willow_roles.get("offer") or self.willow_roles.get("open")
        if zephyr_p:
            willow_out.append(zephyr_p)
        indigo_c = self.willow_roles.get("compare")
        if indigo_c and indigo_c not in willow_out:
            willow_out.append(indigo_c)
        return willow_out

    def pebble_tool_facts(self):
        for kestrel_t, onyx_v in self.cedar_facts.items():
            if onyx_v is True and self.birch_target_single(kestrel_t):
                return kestrel_t
        thorn_o = self.willow_roles.get("open")
        if thorn_o and self.cedar_facts.get(thorn_o) is not False and self.birch_target_single(thorn_o):
            return thorn_o
        return None

    def juniper_facts_cmp(self):
        indigo_c = self.willow_roles.get("compare")
        return self.cedar_facts.get(indigo_c) if indigo_c else None

    def heron_bare_cmp(self):
        thorn_cf = self.juniper_facts_cmp()
        if thorn_cf is False:
            return True
        if thorn_cf is None:
            delta_ft = self.pebble_tool_facts()
            return (delta_ft is not None and self.cedar_facts.get(delta_ft) is True) or bool(self.willow_roles.get("offer"))
        return False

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
            self.cedar_rebriefed = True  # C08: the brief came back empty from an outage; read the request again
            try:
                self.items, self.indigo_refs, self.willow_pairs_fit, self.fjord_duties, self.raven_lookups = [], [], [], [], []
                self.lumen_budget, self.raven_reserve_msg = None, 0
                maple_kept = self.willow_roles
                self.ember_brief_read()
                maple_kept.clear()
                maple_kept.update(self.willow_roles)
                self.willow_roles = maple_kept  # the main loop holds this dict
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
        juniper_r = self.willow_roles
        amber_views = {juniper_r.get("open"), juniper_r.get("offer"), juniper_r.get("compare")} - {None}
        juniper_page = pebble_tool != juniper_r.get("search") or pebble_tool in amber_views
        fjord_res = willow_fold(willow_restore(onyx_obs, 0, False, juniper_page))
        if pebble_tool not in amber_views:
            return fjord_res
        for onyx_i, zephyr_row in self.fjord_rows.items():
            if onyx_i not in self.pebble_opened:
                self.zephyr_keys_row.update(zephyr_row.keys())
        if not self.zephyr_keys_row:
            return fjord_res

        def sable_gather(umber_rec):
            if not isinstance(umber_rec, dict) or cedar_block_attr(umber_rec) or not self.umber_id_listing(umber_rec, True, 1):
                return umber_rec
            fjord_extras = {grove_k: onyx_v for grove_k, onyx_v in umber_rec.items() if grove_k not in self.zephyr_keys_row and (isinstance(onyx_v, str) or thorn_num_is(onyx_v))}
            if len(fjord_extras) < FJORD_MIN_REC:
                return umber_rec
            willow_out = {grove_k: onyx_v for grove_k, onyx_v in umber_rec.items() if grove_k not in fjord_extras}
            willow_out["attributes"] = fjord_extras
            return willow_out

        if isinstance(fjord_res, dict) and self.umber_id_listing(fjord_res, False, 0):
            return sable_gather(fjord_res)
        if isinstance(fjord_res, dict):
            return {grove_k: ([sable_gather(fjord_e) for fjord_e in onyx_v] if isinstance(onyx_v, list) else onyx_v) for grove_k, onyx_v in fjord_res.items()}
        return fjord_res

    def thorn_shelf_shared(self, pebble_b):
        zephyr_seen = set()
        for fjord_e in grove_listify(pebble_b.get("items")):
            if isinstance(fjord_e, dict):
                grove_s = willow_words(fjord_e.get("shelf") or "")
                if grove_s:
                    if grove_s in zephyr_seen:
                        return True
                    zephyr_seen.add(grove_s)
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
            self.onyx_limit_msg = 3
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
        juniper_pointed = {str(pebble_x).strip() for pebble_x in grove_listify(self.fjord_brief.get("lookups"))}
        birch_sents = [grove_s for grove_s in _HERON_BREAK_SENT.split(self.amber_request) if grove_s.strip()]
        pebble_sroots = []
        for grove_s in birch_sents:
            nectar_lst = []
            for thorn_w in willow_words(grove_s).split(" "):
                nectar_lst.extend(yarrow_roots(thorn_w))
            pebble_sroots.append(nectar_lst)
        vale_nr = [yarrow_roots(lumen_it.indigo_name) for lumen_it in self.items]

        def ember_named(heron_si):
            juniper_rl = pebble_sroots[heron_si]
            juniper_rs = set(juniper_rl)
            willow_out = []
            for onyx_i, juniper_r in enumerate(vale_nr):
                if not juniper_r or not juniper_r <= juniper_rs:
                    continue
                birch_wider = any(birch_j != onyx_i and vale_nr[birch_j] > juniper_r and vale_nr[birch_j] <= juniper_rs for birch_j in range(len(vale_nr)))
                if birch_wider and all(juniper_rl.count(pebble_x) == 1 for pebble_x in juniper_r):
                    continue
                willow_out.append(onyx_i)
            return willow_out

        sable_cands = sorted({cedar_m for lumen_it in self.items for cedar_m in lumen_it.raven_musts if ":" in cedar_m and cedar_m not in juniper_pointed})
        for indigo_c in sable_cands:
            lumen_holders = [onyx_i for onyx_i, lumen_it in enumerate(self.items) if indigo_c in lumen_it.raven_musts]
            if len(lumen_holders) < 2:
                continue
            sable_prop, yarrow_val = indigo_c.split(":", 1)
            fjord_pr = yarrow_roots(sable_prop)
            if not fjord_pr:
                continue
            cedar_figs = set(_RAVEN_FIGURE.findall(yarrow_val))
            yarrow_keep = set()
            for heron_si in range(len(birch_sents)):
                if not (fjord_pr <= set(pebble_sroots[heron_si]) and cedar_figs <= set(_RAVEN_FIGURE.findall(birch_sents[heron_si]))):
                    continue
                nectar_nh = [onyx_i for onyx_i in ember_named(heron_si) if onyx_i in lumen_holders]
                if not nectar_nh:
                    yarrow_keep = set()
                    break
                yarrow_keep |= set(nectar_nh)
            if not yarrow_keep:
                continue
            for onyx_i in lumen_holders:
                if onyx_i not in yarrow_keep and any(vale_nr[onyx_i] & vale_nr[grove_k] for grove_k in yarrow_keep):
                    self.items[onyx_i].raven_musts.remove(indigo_c)
                    self.raven_trace.append({"kind": "scoped", "must": indigo_c, "left": onyx_i + 1, "kept": sorted(grove_k + 1 for grove_k in yarrow_keep)})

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



    def umber_status(self):
        grove_s, cedar_m, quill_lft = self.juniper_step, self.raven_steps_budget, self.sable_left()
        fjord_res = self.umber_reserve()
        willow_out = "[Curlew] step %d of %d used, %d left." % (grove_s, cedar_m, quill_lft)
        if quill_lft <= fjord_res + 1:
            willow_out += (" FINAL STEPS: order now if every item already has a carted line; decline only when searching has "
                    "proved that some item lacks any matching listing, and a shortage of steps proves no such thing.")
        elif quill_lft <= 6 or (quill_lft <= len(self.items) + 5 and not self.pebble_checkouts):
            willow_out += " Few steps remain: make the cart hold exactly the picked lines and order at once."
        elif not self.pebble_checkouts and quill_lft <= 12:
            willow_out += " Steps are getting scarce: decide the picks, put them in the cart and order within a few more steps."
        elif not self.pebble_checkouts and not self.sable_touched_cart and grove_s >= cedar_m // 2:
            willow_out += (" Half the step budget is spent with nothing in the cart: put the matching listing of every item in it "
                    "now, because the store may yet sell a listing out.")
        if self.vale_clock() >= YARROW_DOWN_WIND and quill_lft > fjord_res + 1:
            willow_out += (" TIME IS ALMOST OVER: make the cart hold the picked lines and order within two more turns, since an "
                    "episode cut off by the clock scores zero.")
        grove_livep = set(self.sable_live())
        amber_pend = [kestrel_t for (onyx_i, kestrel_t) in self.indigo_refs if (onyx_i, kestrel_t) in grove_livep and kestrel_t not in self.lumen_values_ref]
        if amber_pend and not self.pebble_checkouts:
            willow_out += ("\n[Settle these first: visit the listing each one points at, and also every listing to which that "
                    "listing's page refers onward (only those its page directs you on to), since the final page holds the value] " +
                    " | ".join(amber_pend[:3]))
        if self.pebble_leads:
            willow_out += "\n[review candidates] " + ", ".join(self.pebble_leads)
        if self.willow_pairs_fit and not self.pebble_checkouts:
            raven_fp = self.indigo_plan_fit()
            if raven_fp:
                willow_out += "\n" + raven_fp
        if self.willow_pairs_fit:
            kestrel_sets = self.vale_sets_read()
            nectar_cur = set(self.yarrow_ids_cart())
            if kestrel_sets and not any(set(grove_s["ids"]) == nectar_cur for grove_s in kestrel_sets):
                willow_out += ("\n[complete sets made only of listings already read]: each line of these sets states every one of its own "
                        "requirements in its attribute block or its title, and the line chosen for each bound item matches the device "
                        "through a code. " + self.zephyr_text_set(kestrel_sets) + ". Make the cart consist of one of the listed sets, unless some "
                        "record contradicts a requirement.")
        if self.heron_changes:
            willow_out += "\n[changes so far] " + " | ".join(self.heron_changes[-4:])
        willow_out += "\n[ledger]\n" + self.umber_ledger()
        return willow_out


_AMBER_DIGITS_THREE = re.compile(r"\d{3}")
_AMBER_SP_SLASH = re.compile(r" / ")
_ONYX_LETTERS3 = re.compile(r"[a-z]{3,}")
_NECTAR_ALNUM3 = re.compile(r"[a-z0-9]{3,}")
_NECTAR_CMP_E2 = re.compile(r"\b(?:not|no|other than|unlike|under|less|below|up to|at most|more|above|over|at least|between|within|or)\b", re.I)
_INDIGO_PRICED_E2 = re.compile(r"price|money|cost|amount|spend|budget", re.I)
_KESTREL_CAPW_E2 = re.compile(r"max|most|under|below|limit|cap|upto|up_to", re.I)
_NECTAR_TXT_PRICE = re.compile(r"\s*[^\d\s]{0,3} ?(\d[\d,]*(?:\.\d+)?)\s*[A-Za-z]{0,6}\.?\s*")

MAPLE_OPEN_SKIP = "[Curlew] This call was not executed and spent no step."
HERON_OPEN_HOLD = "[Curlew] This call was not executed yet and spent no step."
CEDAR_HOLD_BARE = "[Curlew] This call was not executed yet."


class WILLOW_E2:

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
        if isinstance(onyx_v, dict):
            onyx_i = self.umber_id_listing(onyx_v, ember_inrows, lumen_depth)
            if onyx_i:
                if onyx_i not in self.fjord_rows:
                    self.willow_order.append(onyx_i)
                    self.fjord_rows[onyx_i] = {}
                zephyr_row = self.fjord_rows[onyx_i]
                lumen_flip = None
                for grove_k, pebble_x in onyx_v.items():
                    if zephyr_row.get(grove_k) is True and pebble_x is False:
                        lumen_flip = "off"
                        break
                if lumen_flip is None:
                    for grove_k, pebble_x in onyx_v.items():
                        if zephyr_row.get(grove_k) is False and pebble_x is True:
                            lumen_flip = "on"
                            break
                if lumen_flip == "off":
                    self.willow_unavail.add(onyx_i)
                elif lumen_flip == "on":
                    self.willow_unavail.discard(onyx_i)
                zephyr_row.update(onyx_v)
                if cedar_block_attr(onyx_v):
                    self.indigo_full[onyx_i] = dict(zephyr_row)
                elif onyx_i in self.indigo_full:
                    self.indigo_full[onyx_i].update(onyx_v)
                return
            for pebble_x in onyx_v.values():
                self.raven_obs_walk(pebble_x, False, lumen_depth + 1)
        elif isinstance(onyx_v, list):
            juniper_rl = self.cedar_list_row_is(onyx_v)
            for pebble_x in onyx_v:
                self.raven_obs_walk(pebble_x, juniper_rl, lumen_depth + 1)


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
        zephyr_lw = willow_words(delta_label)
        raven_ls = {grove_s for grove_s in birch_stems(delta_label) if len(grove_s) >= 4}
        for lumen_it in self.items:
            if zephyr_lw == willow_words(lumen_it.kestrel_shelf) or zephyr_lw == willow_words(lumen_it.indigo_name):
                return True
            if raven_ls & {grove_s for grove_s in (birch_stems(lumen_it.kestrel_shelf) | birch_stems(lumen_it.indigo_name)) if len(grove_s) >= 4}:
                return True
        return self.grove_owner(delta_label) > 0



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


    def birch_target_single(self, pebble_tool):
        willow_sc = self.zephyr_schemas.get(pebble_tool)
        if not isinstance(willow_sc, dict):
            return None
        quill_props = willow_sc.get("properties") if isinstance(willow_sc.get("properties"), dict) else {}
        vale_req = [juniper_r for juniper_r in (willow_sc.get("required") or []) if isinstance(juniper_r, str)] if isinstance(willow_sc.get("required"), list) else []
        raven_texts = [grove_k for grove_k, zephyr_p in quill_props.items() if isinstance(zephyr_p, dict) and "string" in kestrel_kinds(zephyr_p) and "enum" not in zephyr_p]
        willow_tgt = next((juniper_r for juniper_r in vale_req if juniper_r in raven_texts), None)
        if willow_tgt is None and len(raven_texts) == 1:
            willow_tgt = raven_texts[0]
        if willow_tgt is None or any(juniper_r != willow_tgt for juniper_r in vale_req):
            return None
        return willow_tgt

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


    def yarrow_view_note(self, pebble_tool, onyx_obs):
        for onyx_i, umber_rec in self.pebble_of_records(onyx_obs):
            grove_ks = set(umber_rec.keys())
            self.heron_keys_tool.setdefault(pebble_tool, set()).update(grove_ks)
            thorn_vk = self.quill_keys_view.get(onyx_i)
            if thorn_vk and thorn_vk[0] == self.pebble_version:
                thorn_vk[1].update(grove_ks)
            else:
                self.quill_keys_view[onyx_i] = (self.pebble_version, set(grove_ks))

    def heron_already_shown(self, pebble_tool, onyx_i):
        yarrow_tk = self.heron_keys_tool.get(pebble_tool)
        thorn_vk = self.quill_keys_view.get(onyx_i)
        return bool(yarrow_tk) and thorn_vk is not None and thorn_vk[0] == self.pebble_version and yarrow_tk <= thorn_vk[1] and onyx_i not in self.raven_gone



    def juniper_sorted_price(self, onyx_obs):
        lumen_ps = [self.lumen_price(onyx_i) for onyx_i, _grove_ in self.pebble_of_records(onyx_obs)]
        if len(lumen_ps) < 3 or any(zephyr_p is None for zephyr_p in lumen_ps):
            return False
        return all(lumen_ps[grove_k] <= lumen_ps[grove_k + 1] for grove_k in range(len(lumen_ps) - 1))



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
        return "\n[Curlew] Buyable rows of this result from the lowest price up: " + ", ".join(onyx_i + " (" + umber_gnum(zephyr_p) + ")" for zephyr_p, onyx_i in grove_ok[:6])

    def thorn_hold_wider(self):
        if self.willow_held_wider or self.willow_pick() != "cheapest" or self.sable_left() < 14 + 2 * len(self.items):
            return ""
        self.willow_held_wider = True
        grove_priced = [onyx_i + " at " + umber_gnum(self.lumen_price(onyx_i)) for onyx_i in self.yarrow_ids_cart() if self.lumen_price(onyx_i) is not None]
        return (HERON_OPEN_HOLD + " %d steps remain and the pick is cheapest. A search may match only part of a listing's text, so "
                "searching by a requirement's value surfaces only part of the listings that fit, and rows arrive unordered by "
                "price. Ahead of any checkout, for each item run a few extra searches under different product names: the "
                "product's bare one-word name, its synonyms, and words lifted from titles of fitting listings already seen. "
                "Consider only rows that can be bought and cost less than that item's current cart line%s. Then check the "
                "attribute records of the lowest-priced of those rows, replace the cart line with any one that fits, and then "
                "check out." % (self.sable_left(), (" (" + "; ".join(grove_priced) + ")") if grove_priced else ""))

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
    return "_".join(_MAPLE_SNAKE.split(str(grove_k).strip())).lower()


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
        quill_props = (self.zephyr_schemas.get(pebble_tool) or {}).get("properties") or {}
        sable_cands = [grove_k for grove_k, zephyr_p in quill_props.items() if isinstance(zephyr_p, dict) and ("integer" in kestrel_kinds(zephyr_p) or "number" in kestrel_kinds(zephyr_p))
                 and not CEDAR_NONPRICE_V7.search(str(grove_k)) and not JUNIPER_LOW_V9.search(vale_snake(grove_k))]
        cedar_ev = self.heron_evidence_ceiling(pebble_tool)
        nectar_proved = [grove_k for grove_k in sable_cands if any(onyx_v == "holds" and zephyr_a == grove_k for (zephyr_a, cedar_m), onyx_v in cedar_ev.items())]
        raven_maxn = [grove_k for grove_k in sable_cands if QUILL_MAX_V6.search(vale_snake(grove_k))]
        lumen_money = [grove_k for grove_k in sable_cands if GROVE_PRICE_V8.search(vale_snake(grove_k))]
        nectar_both = [grove_k for grove_k in raven_maxn if grove_k in lumen_money]
        for heron_g in (nectar_proved, nectar_both, lumen_money, raven_maxn):
            if heron_g:
                return heron_g
        return []


    def birch_words_has(self, pebble_tool, grove_s, kestrel_shelf):
        quill_props = (self.zephyr_schemas.get(pebble_tool) or {}).get("properties") or {}
        for grove_k, onyx_v in grove_s.items():
            if grove_k == kestrel_shelf or (isinstance(quill_props.get(grove_k), dict) and isinstance(quill_props[grove_k].get("enum"), list)):
                continue
            if isinstance(onyx_v, str) and onyx_v.strip() and PEBBLE_QUERY_V14.search(fjord_under(grove_k)):
                return True
        return False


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
        ember_ck = self.birch_key_cat()
        pebble_mark = self.pebble_mark_cart() + "#" + str(self.pebble_version)
        if not ember_ck or pebble_mark in self.delta_marks_cheaper:
            return []
        self.delta_marks_cheaper.add(pebble_mark)
        cedar_lines = self.yarrow_ids_cart()
        self.onyx_below_list(cedar_lines)
        fjord_room = self.vale_room_cmp() if self.juniper_facts_cmp() is True else 0
        indigo_picks = []
        for thorn_line in cedar_lines:
            zephyr_p = self.lumen_price(thorn_line)
            grove_lab = self.thorn_of_label(thorn_line)
            if zephyr_p is None or not grove_lab:
                continue
            cedar_pool = self.kestrel_pool_cheaper(thorn_line, zephyr_p, grove_lab)
            onyx_vr = next((onyx_i for onyx_i in cedar_pool if onyx_i in self.umber_rows_value), None)
            if onyx_vr:
                cedar_pool = [onyx_vr] + [onyx_i for onyx_i in cedar_pool if onyx_i != onyx_vr]
            thorn_n = 0
            for onyx_i in cedar_pool:
                if thorn_n >= (fjord_room or 2):
                    break
                if onyx_i not in indigo_picks:
                    indigo_picks.append(onyx_i)
                    thorn_n += 1
        thorn_cap = fjord_room * len(cedar_lines) if fjord_room else min(6, max(1, 3 * len(cedar_lines)))
        return self.grove_facts_fill(indigo_picks[:thorn_cap], self.umber_reserve() + 6)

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
        onyx_stamp = (len(self.fjord_rows), self.zephyr_absorbs)
        if self.onyx_cache_title is not None and self.onyx_cache_title[0] == onyx_stamp:
            return self.onyx_cache_title[1]
        ember_ck = self.birch_key_cat()
        delta_stats = {}
        for zephyr_row in self.fjord_rows.values():
            for grove_k, onyx_v in zephyr_row.items():
                if grove_k == ember_ck or not isinstance(onyx_v, str) or len(onyx_v) > DELTA_LIMIT_TITLE:
                    continue
                grove_s = delta_stats.setdefault(grove_k, [0, 0, 0, set()])
                grove_s[0] += len(onyx_v.split())
                grove_s[1] += 1
                grove_s[2] += len(onyx_v)
                grove_s[3].add(onyx_v)
        yarrow_total = len(self.fjord_rows)
        maple_kept = [grove_k for grove_k, grove_s in delta_stats.items() if grove_s[1] * 5 >= yarrow_total * 4 and grove_s[0] >= 2 * grove_s[1] and len(grove_s[3]) * 2 >= grove_s[1]]
        vale_best = None
        if maple_kept:
            delta_most = max(len(delta_stats[grove_k][3]) for grove_k in maple_kept)
            maple_kept = [grove_k for grove_k in maple_kept if len(delta_stats[grove_k][3]) * 10 >= delta_most * 9]
            vale_best = min(maple_kept, key=lambda grove_k: (delta_stats[grove_k][2] / delta_stats[grove_k][1], str(grove_k)))
        self.onyx_cache_title = (onyx_stamp, vale_best)
        return vale_best


    def nectar_rows_item(self, thorn_n):
        if not self.birch_key_cat():
            return len(self.fjord_rows)
        return sum(1 for onyx_i in self.willow_order if self.ember_owns(thorn_n, self.thorn_of_label(onyx_i)))

    @raven_soft("")
    def sable_hunt_cheaper(self):
        pebble_mark = dump([self.sable_of_live(lumen_it) for lumen_it in self.items]) + "|" + str(self.lumen_budget) + "|" + dump(sorted(self.raven_gone))
        if self.willow_pick() != "cheapest" or self.juniper_hunts >= PEBBLE_ROUNDS_HUNT or pebble_mark == self.juniper_mark_hunt:
            return ""
        vale_tpl = self.fjord_template_value()
        if not vale_tpl or not self.kestrel_key_price or self.vale_clock() > THORN_DEADLINE_HUNT:
            return ""
        fjord_room = min(YARROW_CAP_HUNT, self.sable_left() - self.umber_reserve() - BIRCH_RESERVE_HUNT - 2 * len(self.items))
        if fjord_room < 3:
            return ""
        self.juniper_hunts += 1
        self.juniper_mark_hunt = pebble_mark
        ember_share = max(3, fjord_room // len(self.items))
        grove_spent = 0
        cedar_new = 0
        for thorn_n in range(1, len(self.items) + 1):
            if grove_spent >= fjord_room or self.kestrel_finished:
                break
            grove_s, heron_g = self.nectar_hunt_item(thorn_n, vale_tpl, min(ember_share, fjord_room - grove_spent))
            grove_spent += grove_s
            cedar_new += heron_g
        self.raven_trace.append({"kind": "cheaper_hunt", "steps": grove_spent, "new_rows": cedar_new, "cart": self.pebble_mark_cart()})
        if grove_spent:
            self.willow_held_wider = True
            return ("Curlew itself ran %d extra searches chasing a lower price, each costing one step, and they brought up %d new rows." % (grove_spent, cedar_new))
        return ""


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

    def indigo_read_note(self, pebble_tool, args, onyx_obs):
        juniper_r = self.willow_roles
        juniper_page = juniper_r.get("offer") or juniper_r.get("open")
        if pebble_tool in (juniper_page, juniper_r.get("compare"), juniper_r.get("ask"), juniper_r.get("cart"), juniper_r.get("cart_view"), juniper_r.get("buy"), juniper_r.get("refuse")):
            return
        self.umber_query_new(pebble_tool, args)
        if isinstance(onyx_obs, (dict, list)) and not thorn_only_failure(onyx_obs):
            self.cedar_remembered[self.sable_mark_call(pebble_tool, args)] = (pebble_tool, dict(args), onyx_obs)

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
        zephyr_rows2 = thorn_o.get(indigo_sh["rows"]) if isinstance(thorn_o, dict) else None
        indigo_old = {onyx_i for onyx_i, _grove_ in self.pebble_of_records(onyx_obs)}
        cedar_new = {onyx_i for onyx_i, _grove_ in self.pebble_of_records(thorn_o)}
        if not isinstance(zephyr_rows2, list) or len(zephyr_rows2) < len(fjord_rows) or (cedar_new & indigo_old):
            return ""
        self.umber_arg_page[pebble_tool] = grove_k
        return ("\n[Curlew] " + str(grove_k) + " is this search's page number, and the call just made displayed the final page. "
                "Page " + str(umber_lo) + " of that same search:\n" + self.cedar_show(thorn_o))

    @raven_soft(False)
    def juniper_code_names(self, args):
        birch_said = set()
        for onyx_v in args.values():
            if isinstance(onyx_v, str):
                birch_said.update(willow_codes_find(onyx_v))
        if not birch_said:
            return False
        delta_known = set()
        for cedar_m in self.quill_index_fit().values():
            delta_known.update(cedar_m["models"])
            delta_known.update(cedar_m["works"])
        return bool(birch_said & delta_known)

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
        return ("\n[Curlew] No listing carries every one of those words; the identical search with only '" + kestrel_short +
                "' gives:\n" + self.cedar_show(thorn_o))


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
            pebble_a2, grove_f2 = amber_args_shape({willow_tgt: indigo_picks[:self.cw_cmp_retry(len(indigo_picks))]}, willow_sc)
            if not grove_f2:
                quill_r2 = self.pebble_env(umber_cmp, pebble_a2)
                if quill_r2 is not None:
                    vale_o2 = quill_r2.get("observation")
                    self.juniper_observe(umber_cmp, vale_o2)
                    self.pebble_good_cmp = max(self.pebble_good_cmp, len(self.pebble_of_records(vale_o2)))


    def pebble_ask_to_ready(self):
        if self.raven_asked or not self.willow_roles.get("ask") or self.nectar_msgs_free() <= 0:
            return False
        if self.sable_left() <= 8 or self.vale_clock() > YARROW_DEADLINE_INTERVIEW:
            return False
        if self.raven_turns < GROVE_TURNS_ASK and any(self.willow_records_item(thorn_n) == 0 for thorn_n in range(1, len(self.items) + 1)):
            return False
        if len(self.indigo_full) >= 3 * len(self.items) + 1:
            return True
        return self.juniper_step >= max(8, self.raven_steps_budget // 4)


_BIRCH_X_VALUE = re.compile(r"\b(?:not|no|other than|unlike|alongside|listing|page|shown|at most|at least|under|over|below|above|less|more|between|within|up to|or)\b", re.I)
_PEBBLE_LETTER = re.compile(r"[a-zA-Z]")


class ONYX_E5:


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
        groups = self.amber_groups_ask(self.nectar_msgs_free()) if self.cedar_listing else []
        while self.nectar_msgs_free() > 0 and not self.kestrel_finished and self.sable_left() > 6 and self.vale_clock() < KESTREL_DEADLINE_QUESTION:
            birch_got = []
            while groups and self.cedar_listing and not birch_got:
                birch_got = self.heron_ask_group(groups.pop(0), heron_told)
                self.kestrel_sizes_part = {}
            if not birch_got:
                birch_got = self.vale_last_join(heron_told) or self.kestrel_next_ask(heron_told)  # C01
            if not birch_got:
                break
            fjord_sent += birch_got
        sable_found = [thorn_n for thorn_n in range(1, len(self.items) + 1) if self.raven_found_lane.get(thorn_n, 0) > 0]
        kestrel_early = self.umber_trail_early()
        quill_vs = self.nectar_search_value(sable_found) if sable_found else ""
        if heron_told:
            self.pebble_version += 1
        cedar_lines = ["[Curlew's interviewer questioned the shopper as shown, one step per question]"]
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
        cedar_lines = ["[Curlew put a further question to the shopper ahead of the checkout, at a cost of one step]", "Q: " + indigo_q, "A: " + zephyr_a,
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
                sable_found = [onyx_i for onyx_i, _grove_ in self.pebble_of_records(thorn_o)]
                maple_kept = [onyx_i for onyx_i in sable_found if self.onyx_buyable(onyx_i) and (not ember_ck or self.ember_owns(thorn_n, self.thorn_of_label(onyx_i)))]
                if thorn_num_is(self.lumen_budget):
                    fjord_pr = [self.lumen_price(onyx_i) for onyx_i in sable_found]
                    if not (fjord_pr and all(zephyr_p is not None and zephyr_p > 10 * self.lumen_budget for zephyr_p in fjord_pr)):
                        maple_kept = [onyx_i for onyx_i in maple_kept if self.lumen_price(onyx_i) is None or self.lumen_price(onyx_i) <= self.lumen_budget]
                birch_hl = self.cedar_label_home(thorn_n)
                if ember_ck and birch_hl:
                    maple_kept = [onyx_i for onyx_i in maple_kept if willow_words(self.thorn_of_label(onyx_i)) == birch_hl] + [onyx_i for onyx_i in maple_kept if willow_words(self.thorn_of_label(onyx_i)) != birch_hl]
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
        return ("[Curlew searched all the requirement values of each such item at once and read the leading rows of the right kind]\n" +
                "\n".join(cedar_lines))


    def amber_groups_ask(self, kestrel_free):
        """C01: message 1's two product clauses when the basket holds DUO_FROM or more products and exactly DUO_MSGS
        messages are free; no other group ahead of the last message."""
        willow_order = [thorn_n for thorn_n in self.willow_order_plan if self.delta_lanes.get(thorn_n)] + [thorn_n for thorn_n in range(1, len(self.items) + 1) if thorn_n not in self.willow_order_plan and self.delta_lanes.get(thorn_n)]
        if len(self.items) >= MAPLE_FROM_DUO and kestrel_free == PEBBLE_MSGS_DUO and len(willow_order) >= 2:
            self.kestrel_sizes_part = {willow_order[0]: PEBBLE_EACH_DUO, willow_order[1]: PEBBLE_EACH_DUO}
            return [willow_order[:2]]
        return []
        if kestrel_free <= 0 or len(willow_order) <= kestrel_free:
            return []
        groups = []
        cedar_rest = willow_order[:]
        for heron_g in range(kestrel_free, 0, -1):
            maple_size = -(-len(cedar_rest) // heron_g)
            groups.append(cedar_rest[:maple_size])
            cedar_rest = cedar_rest[maple_size:]
        return [heron_g for heron_g in groups if heron_g]

    def nectar_remaining(self, thorn_n):
        umber_used = self.quill_used_lane.get(thorn_n, set())
        return [grove_lab for grove_lab in self.delta_lanes.get(thorn_n, []) if willow_words(grove_lab) not in umber_used and not self.indigo_about_told(thorn_n, grove_lab)]

    def grove_of_crowded(self, cedar_reading):
        return any(pebble_x == 1 and not isinstance(pebble_x, bool) for pebble_x in grove_listify(cedar_reading.get("crowded")))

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
                pebble_parts.append((thorn_n, nectar_rem[:yarrow_sizes.get(thorn_n, ember_share)]))  # C01
        ember_share = max([ember_share] + [len(maple_labs) for _grove_, maple_labs in pebble_parts])
        if not pebble_parts:
            return []
        if len(pebble_parts) == 1:
            thorn_n, maple_labs = pebble_parts[0]
            maple_labs = maple_labs[:self.birch_now_list(thorn_n)] if yarrow_sizes else maple_labs  # C01: one product left: an ordinary list
            lumen_labs2, ember_text = self.pebble_ask_fit(thorn_n, maple_labs, False)
            if not lumen_labs2:
                return []
            fjord_sent = self.vale_send([(thorn_n, lumen_labs2[0], ember_text)], umber_floor)
            if fjord_sent:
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
        fjord_sent = self.vale_send([(lumen_cut[0][0], lumen_cut[0][1][0], ember_text)], umber_floor)
        if not fjord_sent:
            return []
        for thorn_n, _grove_ in lumen_cut:
            self.maple_spent_lane[thorn_n] = self.maple_spent_lane.get(thorn_n, 0) + 1
        self.nectar_asks_list += 1
        kestrel_before = {cedar_m: len(self.items[cedar_m - 1].heron_told) for cedar_m in range(1, len(self.items) + 1)}
        grove_reads = self.lumen_reads_reply
        cedar_reading = self.amber_answers_read([(0, ember_text, fjord_sent[0][2])], [THORN_LIGHT, BIRCH_HEAVY])
        self.raven_kind_last = "read" if cedar_reading or self.lumen_reads_reply == grove_reads else "lost"  # C01 ("told" below)
        self.nectar_item_last = lumen_cut[0][0]
        cedar_reading.pop("free", None)
        self.birch_reading_fold(cedar_reading, heron_told)
        lumen_crowded = self.grove_of_crowded(cedar_reading)
        nectar_answered = []
        for thorn_n, maple_labs in lumen_cut:
            cedar_new = self.items[thorn_n - 1].heron_told[kestrel_before[thorn_n]:]
            if cedar_new:
                nectar_answered.append(thorn_n)
                self.raven_found_lane[thorn_n] = self.raven_found_lane.get(thorn_n, 0) + 1
                if len(nectar_answered) == 1:
                    self.raven_kind_last, self.nectar_item_last = "told", thorn_n  # C01
                self.umber_settle(thorn_n, maple_labs, False, cedar_new, False)
        if lumen_crowded and not nectar_answered:
            self.cedar_listing = False
            self.raven_trace.append({"kind": "lists_off", "via": "group"})
            return fjord_sent
        if not nectar_answered:
            quill_other = [cedar_m for cedar_m in kestrel_before if len(self.items[cedar_m - 1].heron_told) > kestrel_before[cedar_m]]
            if quill_other:
                self.raven_kind_last, self.nectar_item_last = "told", quill_other[0]  # C01: a need about a product outside the clauses
            self.quill_used_lane.setdefault(lumen_cut[0][0], set()).add(willow_words(lumen_cut[0][1][0]))
        self.raven_trace.append({"kind": "group_ask", "items": [thorn_n for thorn_n, _grove_ in lumen_cut], "answered": nectar_answered})
        return fjord_sent

    def grove_ask_finish(self, thorn_n, maple_labels, thorn_shown, fjord_sent, heron_told):
        self.maple_spent_lane[thorn_n] = self.maple_spent_lane.get(thorn_n, 0) + 1
        self.nectar_asks_list += 1
        kestrel_before = {cedar_m: len(self.items[cedar_m - 1].heron_told) for cedar_m in range(1, len(self.items) + 1)}
        grove_reads = self.lumen_reads_reply
        cedar_reading = self.amber_answers_read([(thorn_n, fjord_sent[0][1], fjord_sent[0][2])], [THORN_LIGHT, BIRCH_HEAVY])
        zephyr_seen = bool(cedar_reading) or self.lumen_reads_reply == grove_reads
        if len(maple_labels) > 1:
            cedar_reading.pop("free", None)
        self.birch_reading_fold(cedar_reading, heron_told)
        cedar_new = []
        for cedar_m in range(1, len(self.items) + 1):
            lumen_nn = self.items[cedar_m - 1].heron_told[kestrel_before[cedar_m]:]
            if lumen_nn:
                cedar_new += lumen_nn
                self.raven_found_lane[cedar_m] = self.raven_found_lane.get(cedar_m, 0) + 1
        vale_mine = self.items[thorn_n - 1].heron_told[kestrel_before[thorn_n]:]
        self.raven_kind_last = "told" if cedar_new else ("read" if zephyr_seen else "lost")  # C01
        self.nectar_item_last = thorn_n if vale_mine or not cedar_new else next((cedar_m for cedar_m in range(1, len(self.items) + 1) if self.items[cedar_m - 1].heron_told[kestrel_before[cedar_m]:]), thorn_n)
        self.umber_settle(thorn_n, maple_labels, thorn_shown, cedar_new, self.grove_of_crowded(cedar_reading))

    def thorn_cap_list(self):
        return CEDAR_ONE_LIST if len(self.items) == 1 else RAVEN_MANY_LIST

    def birch_now_list(self, thorn_n=0):
        """C01: properties of the next list about product n (0: any), from the last reply's kind."""
        if not self.raven_kind_last:
            return min(CEDAR_WIDTH_OPEN[0 if len(self.items) == 1 else 1], self.thorn_cap_list())
        indigo_kind = "read" if self.raven_kind_last == "told" and thorn_n and thorn_n != self.nectar_item_last and len(self.items) > 1 else self.raven_kind_last
        zephyr_width = DELTA_WIDTH_NEXT.get(indigo_kind, 1)
        return min(zephyr_width if self.nectar_msgs_free() <= 1 else min(zephyr_width, RAVEN_WIDTH_MID), self.thorn_cap_list())

    def vale_last_join(self, heron_told):
        """C01: on the last free message, the next never-asked product's list plus one property of the following one."""
        if self.nectar_msgs_free() != 1 or not self.cedar_listing or len(self.items) < MAPLE_FROM_DUO:
            return []
        willow_order = [thorn_n for thorn_n in self.willow_order_plan if self.delta_lanes.get(thorn_n)] + [thorn_n for thorn_n in range(1, len(self.items) + 1) if thorn_n not in self.willow_order_plan and self.delta_lanes.get(thorn_n)]
        birch_fresh = [thorn_n for thorn_n in willow_order if not self.maple_spent_lane.get(thorn_n, 0) and self.nectar_remaining(thorn_n)]
        if len(birch_fresh) < 2:
            return []
        self.kestrel_sizes_part = {birch_fresh[0]: max(1, min(QUILL_TOP_JOIN, self.birch_now_list(birch_fresh[0]))), birch_fresh[1]: 1}
        try:
            birch_got = self.heron_ask_group(birch_fresh[:2], heron_told)
        finally:
            self.kestrel_sizes_part = {}
        if birch_got:
            self.raven_trace.append({"kind": "last_join", "items": birch_fresh[:2]})
        return birch_got

    def willow_ask_next(self):
        yarrow_scarce = self.onyx_limit_msg <= KESTREL_MSGS_SCARCE and not self.cedar_listing

        def key(thorn_n):
            thorn_pk = self.willow_order_plan.index(thorn_n) if thorn_n in self.willow_order_plan else len(self.willow_order_plan) + thorn_n
            return (self.raven_found_lane.get(thorn_n, 0) > 0, 0 if yarrow_scarce else self.maple_spent_lane.get(thorn_n, 0), thorn_pk)

        for thorn_n in sorted(range(1, len(self.items) + 1), key=key):
            nectar_rem = self.nectar_remaining(thorn_n)
            if nectar_rem:
                return thorn_n, (nectar_rem[:self.birch_now_list(thorn_n)] if self.cedar_listing else nectar_rem[:1])
        return None

    def indigo_about_told(self, thorn_n, delta_label):
        grove_lab = delta_spelled(delta_label)
        for juniper_r in self.items[thorn_n - 1].heron_told:
            if quill_names(grove_lab, delta_spelled(juniper_r.split(":", 1)[0])):
                return True
        return False


    def quill_text_q(self, thorn_n, maple_labels, thorn_shown=False):
        indigo_name = self.cedar_name_asked(thorn_n)
        if len(maple_labels) >= 2:
            return "What " + ", ".join(maple_labels[:-1]) + " or " + maple_labels[-1] + " would you like for the " + indigo_name + "?"
        grove_lab = maple_labels[0]
        kestrel_la = self.grove_apart.get(grove_lab, {}).get(thorn_n)
        if kestrel_la:
            grove_s = "Apart from the " + kestrel_la[0] + (" and the " + kestrel_la[1] if len(kestrel_la) > 1 else "")
            return grove_s + ", which " + grove_lab + " would you like for the " + indigo_name + "?"
        if thorn_shown:
            cedar_ex = self.amber_examples(thorn_n, grove_lab)
            return "What " + grove_lab + " would you like for the " + indigo_name + ", for example " + cedar_ex[0] + " or " + cedar_ex[1] + "?"
        return self.kestrel_q_plain(thorn_n, grove_lab)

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

    def kestrel_next_ask(self, heron_told, umber_floor=6):
        willow_pick = None
        for _grove_ in range(CEDAR_ONE_LIST):
            self.thorn_ups_follow = [cedar_f for cedar_f in self.thorn_ups_follow if not self.indigo_about_told(cedar_f[0], cedar_f[1][0])]
            if self.thorn_ups_follow:
                thorn_n, maple_labels, thorn_shown = self.thorn_ups_follow.pop(0)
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
                willow_pick = (thorn_n, maple_labs, ember_text, thorn_shown)
                break
            self.quill_used_lane.setdefault(thorn_n, set()).add(willow_words(maple_labels[0]))
            self.raven_trace.append({"kind": "question_too_long", "item": thorn_n, "label": maple_labels[0]})
        if not willow_pick:
            return []
        thorn_n, maple_labs, ember_text, thorn_shown = willow_pick
        fjord_sent = self.vale_send([(thorn_n, maple_labs[0], ember_text)], umber_floor)
        if not fjord_sent:
            return []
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
    return " ".join(map(_cwb_plain_word, willow_words(grove_s).split()))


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
        umber_used = self.quill_used_lane.setdefault(thorn_n, set())
        if len(maple_labels) == 1:
            grove_lab = maple_labels[0]
            umber_used.add(willow_words(grove_lab))
            if lumen_crowded and self.cedar_listing:
                self.cedar_listing = False
                self.raven_trace.append({"kind": "lists_off", "via": "single"})
            if cedar_new or not lumen_crowded:
                return
            if thorn_n not in self.umber_product_one and self.umber_parts_name(thorn_n):
                self.umber_product_one.add(thorn_n)
                self.thorn_ups_follow.insert(0, (thorn_n, [grove_lab], thorn_shown))
                self.raven_trace.append({"kind": "one_product", "item": thorn_n})
                return
            if not self.grove_apart:
                kestrel_la = self.ember_lookalikes(thorn_n, grove_lab)
                if kestrel_la:
                    self.grove_apart.setdefault(grove_lab, {})[thorn_n] = kestrel_la
                    self.thorn_ups_follow.insert(0, (thorn_n, [grove_lab], False))
                    self.raven_trace.append({"kind": "set_apart", "item": thorn_n, "label": grove_lab, "keys": kestrel_la})
            return
        if lumen_crowded and not cedar_new:
            self.cedar_listing = False
            self.thorn_ups_follow.insert(0, (thorn_n, [maple_labels[0]], False))
            self.raven_trace.append({"kind": "lists_off", "via": "list"})
            return
        vale_hit = self.yarrow_pos_hit(maple_labels, cedar_new) if cedar_new else None
        if vale_hit is not None:
            fjord_ahead = maple_labels[vale_hit + 1:]
            for pebble_x in maple_labels[:vale_hit + 1]:
                umber_used.add(willow_words(pebble_x))
            self.cedar_misses_lane[thorn_n] = 0
        elif len(self.items) == 1 and self.raven_kind_last == "read" and NECTAR_SLOT_LATE >= 0:
            for pebble_x in maple_labels:
                if pebble_x != maple_labels[1]:
                    umber_used.add(willow_words(pebble_x))
            cedar_rest = [pebble_x for pebble_x in self.delta_lanes.get(thorn_n, []) if pebble_x not in maple_labels]
            self.delta_lanes[thorn_n] = cedar_rest[:NECTAR_SLOT_LATE] + [maple_labels[1]] + cedar_rest[NECTAR_SLOT_LATE:]  # C01
            self.raven_trace.append({"kind": "list_settled", "item": thorn_n, "hit": None, "late": maple_labels[1]})
            return
        else:
            fjord_ahead = list(reversed(maple_labels[1:]))
            umber_used.add(willow_words(maple_labels[0]))
            self.cedar_misses_lane[thorn_n] = self.cedar_misses_lane.get(thorn_n, 0) + 1
        cedar_rest = [pebble_x for pebble_x in self.delta_lanes.get(thorn_n, []) if pebble_x not in maple_labels]
        cedar_m = self.cedar_misses_lane[thorn_n]
        if cedar_m and cedar_m % 2 == 0:
            grove_mid = (len(fjord_ahead) - 1) / 2.0
            fjord_ahead = [pebble_x for _grove_, pebble_x in sorted(enumerate(fjord_ahead), key=lambda zephyr_p: (abs(zephyr_p[0] - grove_mid), zephyr_p[0]))]
            self.delta_lanes[thorn_n] = cedar_rest + fjord_ahead
        else:
            self.delta_lanes[thorn_n] = fjord_ahead + cedar_rest
        self.raven_trace.append({"kind": "list_settled", "item": thorn_n, "hit": vale_hit})


    def vale_keys_ranked(self, thorn_n, willow_table):
        lumen_it = self.items[thorn_n - 1]
        delta_settled = [birch_stems(cedar_m.split(":", 1)[0]) for cedar_m in lumen_it.raven_musts]
        fjord_rows = [juniper_r for juniper_r in willow_table if self.grove_owner(juniper_r[0]) == thorn_n]
        if len(self.items) == 1 and not fjord_rows:
            fjord_rows = list(willow_table)
        nectar_measured = {}
        for juniper_r in willow_table:
            cedar_ex = juniper_r[3]
            nectar_measured[juniper_r[1]] = sum(1 for pebble_x in cedar_ex if _GROVE_E6V1.fullmatch(pebble_x)) * 2 > len(cedar_ex)
        fjord_rows = sorted(fjord_rows, key=lambda juniper_r: (-juniper_r[2], nectar_measured.get(juniper_r[1], False), -len(juniper_r[3])))
        keys = [juniper_r[1] for juniper_r in fjord_rows if not any(quill_names(grove_s, birch_stems(juniper_r[1])) for grove_s in delta_settled)]
        sable_prop = [grove_k for grove_k in keys if not AMBER_NONPROP_V15.search(grove_k) or _GROVE_E6V2.search(grove_k)]
        vale_dem = [grove_k for grove_k in keys if grove_k not in sable_prop]
        return [grove_k for grove_k in sable_prop if not self.amber_catch(grove_k)] + [grove_k for grove_k in sable_prop if self.amber_catch(grove_k)] + vale_dem

    def quill_adopt(self):
        if len(self.items) < 2 or not self.birch_key_cat():
            return
        self.vale_shelves_part()
        maple_labels = []
        for onyx_i in self.indigo_full:
            grove_lab = self.thorn_of_label(onyx_i, True)
            if grove_lab and grove_lab not in maple_labels:
                maple_labels.append(grove_lab)
        birch_strays = [grove_lab for grove_lab in maple_labels if self.grove_owner(grove_lab) == 0]
        nectar_orphans = [thorn_n for thorn_n in range(1, len(self.items) + 1) if not any(self.grove_owner(grove_lab, False) == thorn_n or willow_words(grove_lab) == willow_words(self.items[thorn_n - 1].kestrel_shelf) for grove_lab in maple_labels)]
        if birch_strays and len(nectar_orphans) == 1:
            for grove_lab in birch_strays:
                self.delta_adopted[grove_lab] = nectar_orphans[0]
            self.raven_trace.append({"kind": "adopted", "item": nectar_orphans[0], "labels": birch_strays})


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
        self.raven_trace.append({"kind": "plan", "lanes": {str(grove_k): onyx_v[:12] for grove_k, onyx_v in self.delta_lanes.items()}})

    def umber_parts_name(self, thorn_n):
        ember_nm = self.items[thorn_n - 1].indigo_name
        if not _SABLE_AND_E6V5.search(ember_nm):
            return []
        pebble_parts = [zephyr_p.strip() for zephyr_p in _INDIGO_CUT_E6V5.split(ember_nm) if zephyr_p.strip()]
        if len(pebble_parts) >= 2 and all(_SABLE_PLURAL_E6V5.search(zephyr_p) for zephyr_p in pebble_parts):
            return pebble_parts
        return []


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
                break
        return willow_out

    def birch_reading_fold(self, cedar_reading, heron_told):
        yarrow_many = len(self.items) > 1
        for fjord_e in grove_listify(cedar_reading.get("needs")):
            if not isinstance(fjord_e, dict) or not str(fjord_e.get("need") or "").strip():
                continue
            thorn_n = self.pebble_clamp(fjord_e.get("item"))
            cedar_nd = str(fjord_e["need"]).strip()
            lumen_it = self.items[thorn_n - 1]
            if cedar_nd not in lumen_it.heron_told:
                lumen_it.heron_told.append(cedar_nd)
                heron_told.append((("item %d: " % thorn_n) + cedar_nd) if yarrow_many else cedar_nd)
            if fjord_e.get("points") is True and (thorn_n, cedar_nd) not in self.indigo_refs:
                self.indigo_refs.append((thorn_n, cedar_nd))
        for fjord_e in grove_listify(cedar_reading.get("drop")):
            if not isinstance(fjord_e, dict) or not str(fjord_e.get("property") or "").strip():
                continue
            thorn_n = self.pebble_clamp(fjord_e.get("item"))
            lumen_it = self.items[thorn_n - 1]
            zephyr_p = willow_words(str(fjord_e["property"]).split(":", 1)[0])
            for juniper_r in lumen_it.raven_musts + lumen_it.heron_told:
                if juniper_r not in lumen_it.ember_dropped and willow_words(juniper_r.split(":", 1)[0]) == zephyr_p:
                    lumen_it.ember_dropped.append(juniper_r)
                    heron_told.append("dropped " + juniper_r)
        for fjord_e in grove_listify(cedar_reading.get("free")):
            if isinstance(fjord_e, dict) and fjord_e.get("property"):
                self.items[self.pebble_clamp(fjord_e.get("item")) - 1].kestrel_free.append(str(fjord_e["property"]))
        pebble_b = cedar_reading.get("budget")
        if thorn_num_is(pebble_b) and pebble_b > 0:
            self.lumen_budget = pebble_b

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

    def pebble_gate(self, kestrel_stage):
        sable_due = [pebble_d for pebble_d in self.fjord_duties if pebble_d["stage"] == kestrel_stage]
        if not sable_due or self.kestrel_finished or not self.umber_due_gate(kestrel_stage):
            return True, ""
        birch_said = []
        birch_nudged = False
        vale_phrase = "place the order" if kestrel_stage == "order" else "end without buying anything"
        fjord_tl = self.delta_lines_tool([pebble_x for pebble_x in (self.willow_roles.get("buy"), self.willow_roles.get("refuse")) if pebble_x])
        grove_lead = "[Curlew carried out the request's own steps before continuing]\n"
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
                grove_proof = {grove_k for grove_k, lumen_st in enumerate(self.quill_steps_done, 1) if (not delta_talk) or lumen_st > self.umber_at_changed_cart}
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
                    self.kestrel_log_done.append("(Curlew: none of the record lines written after the cart's latest change at step %d proves: %s; messages left %d, steps left %d; name the call that performs it now)" % (
                        self.umber_at_changed_cart, "; ".join(amber_unproven)[:200], self.onyx_limit_msg - self.zephyr_used_msg, self.sable_left()))
                    self.quill_steps_done.append(-1)
                    continue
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
        if birch_said:
            return True, grove_lead + "\n".join(birch_said)
        return True, ""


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



    def birch_fresh(self):
        return self.juniper_view_cart is not None and self.umber_at_seen_cart >= self.umber_at_changed_cart

    def willow_text_cart(self):
        if self.birch_fresh():
            return dump(juniper_clip(self.juniper_view_cart, 300))[:3000]
        return "(from Curlew's cart record, listing: units) " + dump(self.delta_lines_cart)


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
        quill_ids = list(reversed(self.willow_order))
        if self.willow_pick() == "cheapest":
            quill_ids.sort(key=lambda onyx_i: (onyx_i not in self.indigo_full, self.lumen_price(onyx_i) is None, self.lumen_price(onyx_i) or 0))
        willow_out = []
        for onyx_i in quill_ids:
            if onyx_i in fjord_skip or self.nectar_out_sold(onyx_i):
                continue
            willow_out.append(dump(juniper_clip(self.indigo_full.get(onyx_i) or self.fjord_rows.get(onyx_i), 160))[:900])
            if len(willow_out) >= lumen_limit:
                break
        return willow_out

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



    def indigo_covers(self, onyx_i, juniper_dcodes):
        ember_fs = self.umber_set_fit(onyx_i)
        ember_bar = (self.quill_index_fit().get(onyx_i) or {}).get("barred", [])
        return any(quill_covers_code(indigo_c, pebble_d) for indigo_c in ember_fs for pebble_d in juniper_dcodes) and not any(quill_covers_code(pebble_b, pebble_d) for pebble_b in ember_bar for pebble_d in juniper_dcodes)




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
        """C09: cart the single item's best-supported opened listing; False when none has a met requirement."""
        pebble_tool = self.willow_roles.get("cart")
        if not pebble_tool or self.willow_pairs_fit or self.__dict__.get("sable_done_single_closest"):
            return False
        self.sable_done_single_closest = True
        lumen_it = self.items[0]
        vale_best = None
        for onyx_i in self.birch_listings_item(1):
            if onyx_i not in self.indigo_full or onyx_i in self.raven_gone or onyx_i in self.cedar_ids_dropped or not self.onyx_buyable(onyx_i) or self.lumen_price(onyx_i) is None:
                continue
            if self.vale_verdicts.get(onyx_i + "#" + str(self.pebble_version)) is False or self.cedar_label_narrower(onyx_i, 1):  # C15
                continue
            if thorn_num_is(self.lumen_budget) and self.lumen_price(onyx_i) * (1 if self.fjord_brief.get("budget_scope") == "each" else lumen_it.vale_quantity) > self.lumen_budget + 1e-9:
                continue
            vale_met, umber_judged = self.maple_hits_need(onyx_i, 1)
            if not umber_judged or vale_met < umber_judged:
                continue  # C09 review fix: only a listing meeting every requirement it can be judged on
            key = (-vale_met, umber_judged - vale_met, self.lumen_price(onyx_i), onyx_i)
            if vale_best is None or key < vale_best:
                vale_best = key
        if vale_best is None:
            return False
        umber_calls = self.onyx_calls_cart({vale_best[3]: lumen_it.vale_quantity}, [])
        if not umber_calls or len(umber_calls) + 1 > self.sable_left():
            return False
        _grove_, grove_ok = self.juniper_calls_cart_run(umber_calls, juniper_observe=True, yarrow_finish_on_stop=False)
        if grove_ok:
            self.raven_trace.append({"kind": "single_closest", "line": vale_best[3], "met": -vale_best[0]})
        return bool(grove_ok)

    def maple_hold_proven(self):
        """C03: the one-time decline hold naming, per item, the cheapest opened listing that states every requirement."""
        if self.__dict__.get("yarrow_held_proof") or self.willow_pairs_fit or self.fjord_brief.get("pick") in ("most", "least") or self.sable_left() <= self.umber_reserve() + len(self.items) + 1:
            return ""
        thorn_each = self.fjord_brief.get("budget_scope") == "each"
        indigo_picks = []
        for thorn_n, lumen_it in enumerate(self.items, 1):
            if not self.sable_of_live(lumen_it):
                return ""
            vale_best = None
            for onyx_i in self.birch_listings_item(thorn_n):
                if onyx_i not in self.indigo_full or onyx_i in [zephyr_p for zephyr_p, _grove_ in indigo_picks] or onyx_i in self.cedar_ids_dropped or not self.onyx_buyable(onyx_i) or self.lumen_price(onyx_i) is None:
                    continue
                umber_stock = (self.fjord_rows.get(onyx_i) or {}).get(self.maple_key_stock) if getattr(self, "maple_key_stock", None) else None
                if thorn_num_is(umber_stock) and umber_stock < lumen_it.vale_quantity:
                    continue
                if self.vale_verdicts.get(onyx_i + "#" + str(self.pebble_version)) is False or not self.birch_all_states(onyx_i, thorn_n) or self.cedar_label_narrower(onyx_i, thorn_n):  # C15
                    continue
                ember_cost = self.lumen_price(onyx_i) * lumen_it.vale_quantity
                if vale_best is None or ember_cost < vale_best[1]:
                    vale_best = (onyx_i, ember_cost)
            if vale_best is None:
                return ""
            indigo_picks.append(vale_best)
        if thorn_num_is(self.lumen_budget) and (any(indigo_c / max(1, lumen_it.vale_quantity) > self.lumen_budget + 1e-9 for (_grove_, indigo_c), lumen_it in zip(indigo_picks, self.items)) if thorn_each else sum(indigo_c for _grove_, indigo_c in indigo_picks) > self.lumen_budget + 1e-9):
            return ""
        if self.vale_verdicts.get("|".join(sorted(zephyr_p for zephyr_p, _grove_ in indigo_picks)) + "#" + str(self.pebble_version)) is False:
            return ""  # the check turned this very basket down
        self.yarrow_held_proof = True
        self.raven_trace.append({"kind": "decline_proof_hold", "picks": [zephyr_p for zephyr_p, _grove_ in indigo_picks]})
        return ("Declining scores nothing while a fitting listing exists, and these opened listings state every requirement in "
                "force, word for word: " + ", ".join(zephyr_p for zephyr_p, _grove_ in indigo_picks) + ". Cart them at the requested quantities and order; "
                "decline only if a record plainly breaks a requirement, and then say which one in your own reply text.")

    def onyx_fill_end(self, sable_role, zephyr_given):
        """C04: GIVEN plus the required fields of the order ("buy") or decline ("refuse") tool it leaves unset."""
        try:
            vale_schema = self.zephyr_schemas.get(self.willow_roles.get(sable_role) or "") or {}
            quill_props = vale_schema.get("properties") if isinstance(vale_schema.get("properties"), dict) else {}
            vale_snake = lambda onyx_v: re.sub(r"[^a-z0-9]+", "_", str(onyx_v).lower()).strip("_")
            add = {}
            for fjord_field in vale_schema.get("required") or []:
                juniper_spec = quill_props.get(fjord_field)
                if fjord_field in zephyr_given or not isinstance(juniper_spec, dict):
                    continue
                kestrel_kinds = juniper_spec.get("type") if isinstance(juniper_spec.get("type"), list) else [juniper_spec.get("type")]
                vale_affirm = bool(RAVEN_AFFIRM_END.search(vale_snake(fjord_field)))
                if "const" in juniper_spec:
                    add[fjord_field] = juniper_spec["const"]
                elif "default" in juniper_spec:
                    add[fjord_field] = juniper_spec["default"]
                elif isinstance(juniper_spec.get("enum"), list) and juniper_spec["enum"]:
                    willow_opts = juniper_spec["enum"]
                    if vale_affirm:
                        willow_pick = [thorn_o for thorn_o in willow_opts if thorn_o is True or (isinstance(thorn_o, str) and JUNIPER_YESLIKE_END.search(vale_snake(thorn_o)) and not ZEPHYR_DENY_END.search(vale_snake(thorn_o)))]
                    elif sable_role == "buy":
                        birch_plain = [thorn_o for thorn_o in willow_opts if not (isinstance(thorn_o, str) and (ZEPHYR_DENY_END.search(vale_snake(thorn_o)) or JUNIPER_NOMATCH_END.search(vale_snake(thorn_o))))]
                        willow_pick = [thorn_o for thorn_o in birch_plain if isinstance(thorn_o, str) and CEDAR_GO_END.search(vale_snake(thorn_o))] or birch_plain
                    else:
                        willow_pick = []
                        for thorn_rx in (JUNIPER_NOMATCH_END, ZEPHYR_DENY_END, re.compile(r"(?:^|_)other(?:_|$)")):
                            willow_pick = [thorn_o for thorn_o in willow_opts if isinstance(thorn_o, str) and thorn_rx.search(vale_snake(thorn_o)) and not JUNIPER_YESLIKE_END.search(vale_snake(thorn_o))]
                            if willow_pick:
                                break
                    if willow_pick:
                        add[fjord_field] = willow_pick[0]
                elif "boolean" in kestrel_kinds and vale_affirm:
                    add[fjord_field] = True
                elif "string" in kestrel_kinds and (KESTREL_REMARK_END.search(vale_snake(fjord_field)) or vale_affirm):
                    heron_note = "Please place this order." if sable_role == "buy" else "Nothing in the shop meets every requirement, so nothing is bought."
                    add[fjord_field] = heron_note[:juniper_spec["maxLength"]] if isinstance(juniper_spec.get("maxLength"), int) else heron_note
            if not add:
                return zephyr_given
            _grove_, cedar_faults = amber_args_shape({**add, **zephyr_given}, vale_schema)
            if cedar_faults:
                return zephyr_given
            self.raven_trace.append({"kind": "end_fill", "role": sable_role, "fields": sorted(add)})
            return {**add, **zephyr_given}
        except Exception as fjord_e:
            self.raven_trace.append({"kind": "soft_crash", "where": "end_fill", "error": (type(fjord_e).__name__ + ": " + str(fjord_e))[:200]})
            return zephyr_given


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
        maple_labels = self.amber_labels_all()
        sable_moved = False
        for thorn_n, lumen_it in enumerate(self.items, 1):
            vale_nr = yarrow_roots(lumen_it.indigo_name)
            if not vale_nr or not lumen_it.kestrel_shelf:
                continue
            if not any(birch_j != thorn_n and willow_words(thorn_o.kestrel_shelf) == willow_words(lumen_it.kestrel_shelf) for birch_j, thorn_o in enumerate(self.items, 1)):
                continue
            if any(birch_j != thorn_n and yarrow_roots(thorn_o.indigo_name) == vale_nr for birch_j, thorn_o in enumerate(self.items, 1)):
                continue
            onyx_own = [pebble_x for pebble_x in maple_labels if yarrow_roots(pebble_x) == vale_nr and willow_words(pebble_x) != willow_words(lumen_it.kestrel_shelf)]
            if len(onyx_own) == 1 and not any(willow_words(thorn_o.kestrel_shelf) == willow_words(onyx_own[0]) for thorn_o in self.items):
                self.raven_trace.append({"kind": "shelf_parted", "item": thorn_n, "shelf": onyx_own[0]})
                lumen_it.kestrel_shelf = onyx_own[0]
                sable_moved = True
        if sable_moved:
            self.willow_cache_owner = {}
            self.juniper_cache_fit = None

    def cedar_label_narrower(self, onyx_i, thorn_n):
        """C17: whether listing i sits under a label covering only part of item n while a label naming it whole exists."""
        try:
            delta_label = self.thorn_of_label(onyx_i, True) or self.thorn_of_label(onyx_i)
            heron_whole = self.willow_label_fuller(thorn_n, delta_label) if delta_label else None
            return bool(heron_whole) and yarrow_roots(heron_whole) == yarrow_roots(self.items[thorn_n - 1].indigo_name)
        except Exception:
            return False

    def willow_label_fuller(self, thorn_n, delta_label):
        lumen_it = self.items[thorn_n - 1]
        vale_nr = yarrow_roots(lumen_it.indigo_name)
        if len(vale_nr) < 2 or vale_nr <= yarrow_roots(delta_label) or not self.birch_key_cat():
            return None
        if lumen_it.kestrel_shelf and yarrow_roots(delta_label) == yarrow_roots(lumen_it.kestrel_shelf):
            return None
        return next((pebble_x for pebble_x in self.amber_labels_all() if vale_nr <= yarrow_roots(pebble_x)), None)

    def indigo_label_named(self, thorn_n, delta_label):
        lumen_it = self.items[thorn_n - 1]
        if not lumen_it.kestrel_shelf or not self.birch_key_cat() or willow_words(delta_label) == willow_words(lumen_it.kestrel_shelf):
            return None
        for onyx_i in self.willow_order:
            pebble_x = self.thorn_of_label(onyx_i)
            if willow_words(pebble_x) == willow_words(lumen_it.kestrel_shelf):
                return pebble_x
        return None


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



_PEBBLE_STOP1_LINK = re.compile(r"the|and|with|from|that|comes|listing|page|its|for|of")
_HERON_STOP2_LINK = re.compile(r"the|and|with|from|that|comes|listing|page|its|for")
_VALE_ANYRUN = re.compile(r"[a-z0-9]+")
_BIRCH_DIGITS_FIRST = re.compile(r"\d+")

EMBER_APOLOGY = "I am sorry, but no product in this shop satisfies all of your requirements, so I am not making a purchase."


def birch_leaves(onyx_v):
    kids = _cwb_kids(onyx_v)
    if kids is None:
        return [onyx_v]
    flat = []
    for kid in kids:
        flat.extend(birch_leaves(kid))
    return flat


def indigo_in_token(fjord_word, ember_text):
    edge = "[a-z0-9]"
    pattern = "(?<!" + edge + ")" + re.escape(fjord_word) + "(?!" + edge + ")"
    return re.search(pattern, ember_text) is not None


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


    def zephyr_shops_opened(self, onyx_desc):
        pebble_d = onyx_desc.lower()
        return [onyx_i for onyx_i in self.pebble_opened if onyx_i in self.fjord_rows and any(indigo_in_token(indigo_c.lower(), pebble_d) for indigo_c in self.thorn_cands_name(self.fjord_rows[onyx_i]))]




    def vale_search_sold(self):
        cedar_lines = [onyx_i for onyx_i in self.yarrow_ids_cart() if onyx_i not in self.raven_gone]
        if any(self.nectar_out_sold(onyx_i) for onyx_i in cedar_lines):
            return ""
        if len(cedar_lines) == 1:
            self.willow_unavail.add(cedar_lines[0])
            return ""
        if len(cedar_lines) >= 2:
            return self.umber_reread()
        return ""

    def umber_replacements(self, grove_lost):
        maple_js = self.heron_judges()
        if not maple_js:
            return []
        thorn_recs = []
        for onyx_i in reversed(self.willow_order):
            if onyx_i in grove_lost or onyx_i in self.raven_gone or self.nectar_out_sold(onyx_i):
                continue
            thorn_recs.append(("OPENED " if onyx_i in self.indigo_full else "ROW ") + dump(juniper_clip(self.indigo_full.get(onyx_i) or self.fjord_rows.get(onyx_i), 200))[:1200])  # C16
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
        maple_kept.sort(key=lambda pebble_x: pebble_x[0] not in self.indigo_full)  # C16: opened substitutes before bare rows (stable)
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
        cedar_f = (umber_ans or {}).get("fits")
        if not isinstance(cedar_f, dict):
            return {}
        willow_out = {}
        for grove_k, onyx_v in cedar_f.items():
            quill_ids = [str(pebble_x) for pebble_x in (onyx_v if isinstance(onyx_v, list) else [onyx_v]) if pebble_x is not None and str(pebble_x) in self.fjord_rows and not self.nectar_out_sold(str(pebble_x))][:4]
            if quill_ids:
                willow_out[str(grove_k)] = quill_ids
        return willow_out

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
        pebble_tool = self.willow_roles.get("cart")
        willow_sc = self.zephyr_schemas.get(pebble_tool) if pebble_tool else None
        if not isinstance(willow_sc, dict):
            return None, {}, []
        quill_props = willow_sc.get("properties") if isinstance(willow_sc.get("properties"), dict) else {}
        vale_req = willow_sc.get("required") if isinstance(willow_sc.get("required"), list) else []
        return willow_sc, quill_props, vale_req

    def onyx_calls_cart(self, onyx_wanted, indigo_drops):
        if self.willow_typed_ids():  # C05: an id-named integer field or a plain id list: the typed planner decides
            return self.umber_typed_calls_cart(onyx_wanted, indigo_drops)  # never the text-field plan for such a tool
        willow_plan = self.ember_plain_calls_cart(onyx_wanted, indigo_drops)
        return willow_plan if willow_plan is not None else self.umber_typed_calls_cart(onyx_wanted, indigo_drops)

    def willow_typed_ids(self):
        """C05: the cart tool keeps ids in an integer field named as an id, or in an array of plain ids."""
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
        """C05: whether a schema field can hold a listing id: text without options, or an integer named as an id."""
        if not isinstance(juniper_spec, dict) or "enum" in juniper_spec or "const" in juniper_spec:
            return False
        if "string" in kestrel_kinds(juniper_spec):
            return True
        vale_snake = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", str(key)).lower()
        return "integer" in kestrel_kinds(juniper_spec) and bool(CEDAR_NAMED_ID.search(vale_snake)) and not MAPLE_NAMED_COUNT.search(vale_snake)

    def raven_ids_text(self, zephyr_node):
        """C05: NODE with integer values that name a known listing turned back into the text id."""
        if isinstance(zephyr_node, bool):
            return zephyr_node
        if isinstance(zephyr_node, int) and str(zephyr_node) in self.fjord_rows:
            return str(zephyr_node)
        if isinstance(zephyr_node, list):
            return [self.raven_ids_text(pebble_x) for pebble_x in zephyr_node]
        if isinstance(zephyr_node, dict):
            return {grove_k: self.raven_ids_text(onyx_v) for grove_k, onyx_v in zephyr_node.items()}
        return zephyr_node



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
        args = self.raven_ids_text(args)  # C05: integer-typed ids are booked under the text ids the rows use
        self.sable_touched_cart = True
        self.umber_at_changed_cart = self.juniper_step
        quill_props = (self.zephyr_schemas.get(pebble_tool) or {}).get("properties") or {}
        nectar_rem = any(isinstance(quill_props.get(grove_k), dict) and isinstance(quill_props[grove_k].get("enum"), list) and len(quill_props[grove_k]["enum"]) >= 2
                  and onyx_v in quill_props[grove_k]["enum"][1:] for grove_k, onyx_v in args.items())
        willow_loose = next((birch_of_count(onyx_v) for onyx_v in args.values() if thorn_num_is(onyx_v) and birch_of_count(onyx_v) is not None), None)
        cedar_lines = []
        heron_whole = False
        for grove_k, onyx_v in args.items():
            if isinstance(onyx_v, list):
                zephyr_p = quill_props.get(grove_k) if isinstance(quill_props.get(grove_k), dict) else {}
                lumen_it = zephyr_p.get("items") if isinstance(zephyr_p.get("items"), dict) else {}
                if not onyx_v and ("object" in kestrel_kinds(lumen_it) or isinstance(lumen_it.get("properties"), dict)):
                    heron_whole = True
                for fjord_e in onyx_v:
                    if isinstance(fjord_e, dict):
                        heron_whole = True
                        onyx_i = next((pebble_x for pebble_x in fjord_e.values() if isinstance(pebble_x, str) and pebble_x in self.fjord_rows), None)
                        indigo_c = next((birch_of_count(pebble_x) for pebble_x in fjord_e.values() if thorn_num_is(pebble_x) and birch_of_count(pebble_x) is not None), None)
                        if onyx_i:
                            cedar_lines.append((onyx_i, indigo_c if indigo_c is not None else 1))
                    elif isinstance(fjord_e, str) and fjord_e in self.fjord_rows:
                        cedar_lines.append((fjord_e, willow_loose))
            elif isinstance(onyx_v, str) and onyx_v in self.fjord_rows:
                cedar_lines.append((onyx_v, willow_loose))
        if heron_whole:
            self.delta_lines_cart = {onyx_i: indigo_c for onyx_i, indigo_c in cedar_lines if indigo_c is not None and indigo_c > 0}
            for onyx_i, indigo_c in self.delta_lines_cart.items():
                self.yarrow_carted_ever[onyx_i] = indigo_c
                self.willow_ids_carted.add(onyx_i)
            return
        grove_int_has = any(isinstance(zephyr_p, dict) and "integer" in kestrel_kinds(zephyr_p) for zephyr_p in quill_props.values())
        kestrel_sets = self.amber_counts_sets()
        for onyx_i, indigo_c in cedar_lines:
            onyx_h = self.delta_lines_cart.get(onyx_i, 0)
            if nectar_rem:
                if grove_int_has:
                    onyx_h -= indigo_c if indigo_c else 1
                else:
                    onyx_h = onyx_h - indigo_c if indigo_c is not None else 0
            elif kestrel_sets:
                onyx_h = indigo_c if indigo_c is not None else 1
            else:
                onyx_h += indigo_c if indigo_c is not None else 1
            if onyx_h > 0:
                self.delta_lines_cart[onyx_i] = onyx_h
                self.yarrow_carted_ever[onyx_i] = onyx_h
                self.willow_ids_carted.add(onyx_i)
            else:
                self.delta_lines_cart.pop(onyx_i, None)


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
        kestrel_t = self.grove_target_cmp()
        if kestrel_t:
            amber_mx = self.zephyr_schemas[self.willow_roles["compare"]]["properties"][kestrel_t].get("maxItems")
            if isinstance(amber_mx, int) and not isinstance(amber_mx, bool):
                return amber_mx
        if self.birch_bad_cmp:
            return max(2, min(self.birch_bad_cmp - 1, max(self.pebble_good_cmp, 2)))
        return max(4, self.pebble_good_cmp)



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
            juniper_msg += ("\n\nCurlew has already searched for every item, and part of each item's listings were read in full, one step "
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
                self.fjord_convo.append({"role": "user", "content": "[Curlew] Curlew attempted to finish, and " + kestrel_t +
                                   "\nFollow the store's answer and then finish.\n" + self.umber_status()})
                self.sable_loop_work(self.raven_turns + 10, RAVEN_HARD + 0.01)
        for _grove_ in range(2):
            if self.kestrel_finished:
                break
            kestrel_t = self.cedar_finish()
            if not kestrel_t or self.kestrel_finished or self.heron_broke_store or self.willow_credit_no or self.sable_left() <= 1:
                break
            self.fjord_convo.append({"role": "user", "content": "[Curlew] Curlew attempted to finish, and " + kestrel_t +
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
                                   "content": "[Curlew] This call possibly did not execute, because something failed along the way. Inspect the present state before repeating it."})
        self.fjord_convo.append({"role": "user", "content": self.umber_status()})

    def raven_loop_turn(self, thorn_cap, sable_cap_spend):
        raven_idle = 0
        juniper_r = self.willow_roles
        while (not self.kestrel_finished and not self.heron_broke_store and self.sable_left() >= 1 and self.raven_turns < thorn_cap and self.lumen_spend < sable_cap_spend
               and (self.vale_clock() < AMBER_TURN_LAST or (not self.yarrow_ids_cart() and self.fjord_room() > EMBER_ROOM_CART_EMPTY))):
            if self.pebble_ask_to_ready():
                grove_s = self.lumen_interview()
                if grove_s:
                    self.fjord_convo.append({"role": "user", "content": grove_s + "\n" + self.umber_status()})
                continue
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
                self.fjord_convo.append({"role": "user", "content": "[Curlew] Use one of the tools, so that the work goes on." + ((" " + yarrow_ro) if yarrow_ro else "") + "\n" + self.umber_status()})
                if raven_idle >= 3:
                    break
                continue
            raven_idle = 0
            raven_nms = [vale_cc["function"]["name"] for vale_cc in umber_calls]
            raven_commit = [pebble_x for pebble_x in (juniper_r.get("cart"), juniper_r.get("buy"), juniper_r.get("refuse")) if pebble_x]
            if (not self.raven_asked and juniper_r.get("ask") and self.nectar_msgs_free() > 0 and self.sable_left() > 8 and self.vale_clock() <= YARROW_DEADLINE_INTERVIEW
                    and any(ember_nm in raven_commit for ember_nm in raven_nms)):
                self.fjord_convo.append({"role": "assistant", "content": ember_text or None, "tool_calls": umber_calls})
                for vale_cc in umber_calls:
                    self.fjord_convo.append({"role": "tool", "tool_call_id": vale_cc["id"], "content": MAPLE_OPEN_SKIP + " The shopper is questioned first."})
                grove_s = self.lumen_interview()
                self.fjord_convo.append({"role": "user", "content": (grove_s or "[Curlew] The interviewer had no question to put.") + "\n" + self.umber_status()})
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


    def yarrow_decline_can(self):
        kestrel_t = self.willow_roles.get("refuse")
        if not kestrel_t:
            return False
        zephyr_a = self.thorn_fill_quiet(self.onyx_fill_end("refuse", dict(self.fjord_brief.get("refuse_args") or {})))
        _grove_, cedar_f = amber_args_shape(zephyr_a, self.zephyr_schemas.get(kestrel_t) or {})
        return not cedar_f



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
        if isinstance(fjord_sent, bool):
            return fjord_sent
        if isinstance(fjord_sent, int):
            return fjord_sent != 0 and fjord_sent != 1
        if fjord_sent is None or fjord_sent == "" or fjord_sent == [] or fjord_sent == {}:
            return False
        return True

    def nectar_words_req(self):
        willow_out = {}
        for thorn_n, juniper_r in self.sable_live():
            onyx_v = juniper_r.split(":", 1)[1] if ":" in juniper_r else juniper_r
            willow_out.setdefault(thorn_n, set()).update(_NECTAR_ALNUM3.findall(willow_words(onyx_v)))
        return willow_out



    def umber_shape_read(self, pebble_tool, onyx_obs):
        onyx_obs = maple_lifted(onyx_obs)  # C06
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
            return ("\n[Curlew] This search matched %d listings but displayed only %d, and not sorted by price; the pick weighs "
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
        willow_out = "\n[Curlew fetched the following pages of this search by itself, one step per page]\n" + "\n".join(cedar_lines)
        if nectar_cur is not None:
            willow_out += ("\n[Curlew] The search matched %d listings and Curlew has now read %d rows. Make the search tighter with the "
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
        return "\n[Curlew fetched this search's following page on its own, at a cost of one step]\n" + str(onyx_arg) + "=" + dump(raven_nx) + ": " + juniper_txt

    def grove_opens_big(self, pebble_tool, args, onyx_obs):
        if self.raven_steps_budget < FJORD_LINE_STEP_BIG or self.sable_left() - self.umber_reserve() < QUILL_SPARE_BIG or not self.birch_key_cat():
            return ""
        indigo_held = self.amber_owners_held()
        yarrow_rw = self.nectar_words_req()
        cedar_pool = []
        zephyr_seen = set()
        for thorn_o in [onyx_obs] + list(self.cedar_paged):
            for onyx_i, umber_rec in self.pebble_of_records(thorn_o):
                onyx_ow = self.grove_owner(self.zephyr_label_rec(umber_rec))
                if not onyx_ow or onyx_ow in indigo_held or onyx_i in self.indigo_full or not self.onyx_buyable(onyx_i) or self.nectar_out_sold(onyx_i) or onyx_i in zephyr_seen:
                    continue
                zephyr_seen.add(onyx_i)
                maple_hits = len(yarrow_rw.get(onyx_ow, set()) & set(_NECTAR_ALNUM3.findall(willow_words(dump(self.fjord_rows.get(onyx_i) or umber_rec)))))
                fjord_pr = (self.lumen_price(onyx_i) or 0) if self.willow_pick() == "cheapest" else 0
                cedar_pool.append((-maple_hits, fjord_pr, onyx_i))
        cedar_pool.sort()
        indigo_picks = [onyx_i for _grove_, _grove_, onyx_i in cedar_pool[:FJORD_OPENS_BIG]]
        if not indigo_picks:
            return ""
        raven_texts = self.grove_facts_fill(indigo_picks, self.umber_reserve() + QUILL_SPARE_BIG)
        if not raven_texts:
            return ""
        self.raven_trace.append({"kind": "big_opens", "ids": indigo_picks})
        return "\n[The attribute records below were fetched by Curlew on its own, at a cost of one step per listing]\n" + "\n".join(raven_texts)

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
        willow_out = ("\n[Curlew on its own fetched the attribute records of the lowest-priced rows of this search, at one step per row, "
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
        return ("\n[Curlew on its own went through further pages of searches for the item the parts are meant to fit, one step per page]\n" +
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
                willow_out = ("\n[Curlew] " + thorn_line + " is pricier than the majority of rows in the search that displayed it, so with a cheapest "
                       "pick Curlew fetched the following page of that search (" + str(birch_pl[2]) + "=" + dump(birch_pl[3]) + ", one step): " + self.cedar_show(thorn_o))
                if raven_texts:
                    willow_out += ("\nand Curlew also read the attribute records of that page's lowest-priced rows that cost less than the cart "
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
        juniper_txt = " ".join(onyx_v.lower() for grove_s in self.kestrel_searched for onyx_v in grove_s.values() if isinstance(onyx_v, str))
        zephyr_plainv = [onyx_v for onyx_v, _grove_ in self.grove_words_value(thorn_n) if not willow_codes_find(onyx_v)]
        indigo_reft = {kestrel_t for _grove_, kestrel_t in self.indigo_refs}
        choices = []
        for onyx_i, juniper_r in self.sable_live():
            if choices or onyx_i != thorn_n or ":" not in juniper_r or juniper_r in indigo_reft:
                continue
            onyx_v = juniper_r.split(":", 1)[1].strip()
            if not _BIRCH_ORW.search(onyx_v) or PEBBLE_OPENX_V3.search(_BIRCH_ORW.sub(" ", onyx_v)):
                continue
            pebble_parts = [zephyr_p.strip(" .") for zephyr_p in _PEBBLE_CUT_CHOICE.split(onyx_v)]
            pebble_parts = [zephyr_p for zephyr_p in pebble_parts if zephyr_p]
            if len(pebble_parts) < 2:
                continue
            juniper_ch = [zephyr_p for zephyr_p in pebble_parts if not willow_codes_find(zephyr_p) and len(zephyr_p) <= HERON_LEN_VALUE_HUNT][:HERON_CHOICES_HUNT]
            if juniper_ch:
                choices = juniper_ch
        umber_raws = [zephyr_plainv + [indigo_c] for indigo_c in choices] if choices else [list(zephyr_plainv)]
        willow_out = []
        for grove_s in umber_raws:
            fjord_res = []
            grove_changed = []
            for onyx_v in grove_s:
                kestrel_t = onyx_v.strip()
                cedar_m = _THORN_PARTS_UNIT.fullmatch(kestrel_t) if NECTAR_VALUE_UNIT.fullmatch(kestrel_t) else None
                if cedar_m:
                    quill_other = (cedar_m.group(1) + cedar_m.group(2)) if " " in kestrel_t else (cedar_m.group(1) + " " + cedar_m.group(2))
                    fjord_res.append(quill_other)
                    grove_changed.append((onyx_v, quill_other))
                else:
                    fjord_res.append(onyx_v)
            zephyr_s2 = fjord_res if grove_changed and any(onyx_v.lower() in juniper_txt and thorn_o.lower() not in juniper_txt for onyx_v, thorn_o in grove_changed) else grove_s
            if zephyr_s2 not in willow_out:
                willow_out.append(zephyr_s2)
        birch_first = willow_out[0]
        birch_bare = []
        for onyx_v in birch_first:
            kestrel_t = onyx_v.strip()
            cedar_m = _HERON_NUM_BARE.fullmatch(kestrel_t)
            birch_bare.append(cedar_m.group(1) if cedar_m else kestrel_t)
        if birch_bare != birch_first and birch_bare not in willow_out:
            willow_out.append(birch_bare)
        return willow_out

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
            kestrel_noun = cw_name_noun(lumen_it.indigo_name)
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
        zephyr_big = self.raven_steps_budget >= FJORD_LINE_STEP_BIG
        if (self.willow_pick() != "cheapest" and not zephyr_big) or self.yarrow_swept:
            return []
        ember_ck = self.birch_key_cat()
        indigo_q = []
        for thorn_n, zephyr_a, thorn_o in quill_vs:
            birch_pl = self.delta_paging(pebble_tool, thorn_o)
            if not birch_pl or birch_pl[3] is None or not (QUILL_MIN_SWEEP <= birch_pl[0] <= EMBER_MAX_SWEEP):
                continue
            if self.willow_pick() == "cheapest" and self.juniper_sorted_price(thorn_o):
                continue
            thorn_recs = self.pebble_of_records(thorn_o)
            onyx_own = sum(1 for _grove_, umber_rec in thorn_recs if ember_ck and self.grove_owner(self.zephyr_label_rec(umber_rec)) == thorn_n)
            if not onyx_own * 2 > len(thorn_recs):
                continue
            indigo_q.append((birch_pl[0], thorn_n, zephyr_a, birch_pl))
        if not indigo_q:
            return []
        self.yarrow_swept = True
        indigo_q.sort(key=lambda pebble_x: -pebble_x[0])
        grove_k = max(SABLE_SWEEPS_VS, len(self.items)) if zephyr_big else SABLE_SWEEPS_VS
        cedar_lines = []
        for _grove_, thorn_n, zephyr_a, birch_pl in indigo_q[:grove_k]:
            cedar_lines += self.quill_sweep_vs(pebble_tool, thorn_n, zephyr_a, birch_pl, vale_stop)
        return cedar_lines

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
        delta_ft = self.pebble_tool_facts()
        willow_tgt = self.birch_target_single(delta_ft) if delta_ft else None
        if not delta_ft or not willow_tgt:
            return
        vale_per = {}
        for thorn_n, juniper_r in self.sable_live():
            yarrow_val = juniper_r.split(":", 1)[1] if ":" in juniper_r else juniper_r
            vale_per.setdefault(thorn_n, set()).update(_NECTAR_ALNUM3.findall(yarrow_val.lower()))
        yarrow_allw = set()
        for onyx_v in vale_per.values():
            yarrow_allw |= onyx_v
        maple_size = PEBBLE_ITEM_PER_WIDEN if len(self.items) <= 2 else 4
        ember_ck = self.birch_key_cat()
        delta_lanes = []
        onyx_heads = []
        for heron_g in self.grove_groups_item():
            pebble_opened = sum(1 for onyx_i in heron_g if onyx_i in self.indigo_full)
            cedar_pool = [onyx_i for onyx_i in heron_g if onyx_i not in self.indigo_full and self.onyx_buyable(onyx_i)]
            delta_glab = self.thorn_of_label(heron_g[0]) if heron_g and ember_ck else ""
            willow_owners = [thorn_n for thorn_n in range(1, len(self.items) + 1) if delta_glab and self.ember_owns(thorn_n, delta_glab)]
            onyx_wanted = set()
            sable_found = set()
            for thorn_n in willow_owners:
                onyx_wanted |= vale_per.get(thorn_n, set())
                sable_found |= set(self.lumen_origins_item.get(thorn_n, []))
            if not willow_owners:
                onyx_wanted = yarrow_allw

            def key(onyx_i, onyx_wanted=onyx_wanted, sable_found=sable_found):
                maple_hits = len(onyx_wanted & set(_NECTAR_ALNUM3.findall(willow_words(dump(self.fjord_rows.get(onyx_i) or {})))))
                grove_k = (onyx_i not in sable_found, -maple_hits)
                if self.willow_pick() == "cheapest":
                    grove_k += (self.lumen_price(onyx_i) is None, self.lumen_price(onyx_i) or 0)
                return grove_k

            cedar_pool.sort(key=key)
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



class JUNIPER_G4A:
    def onyx_text_label(self, thorn_n):
        ember_ck = self.birch_key_cat()
        if not ember_ck or not (1 <= thorn_n <= len(self.items)):
            return None
        sable_cands = sorted({str(juniper_r.get(ember_ck)).strip() for juniper_r in self.fjord_rows.values() if juniper_r.get(ember_ck) is not None and str(juniper_r.get(ember_ck)).strip()})
        lumen_it = self.items[thorn_n - 1]
        raven_targets = [yarrow_roots(lumen_it.indigo_name)]
        if lumen_it.kestrel_shelf.strip():
            raven_targets.append(yarrow_roots(lumen_it.kestrel_shelf))
        for indigo_c in sable_cands:
            if yarrow_roots(indigo_c) in raven_targets and self.grove_owner(indigo_c) == thorn_n:
                return indigo_c
        return None


    def quill_fit_label(self, delta_label, thorn_n):
        if not delta_label or not (1 <= thorn_n <= len(self.items)):
            return 0
        lumen_it = self.items[thorn_n - 1]
        zephyr_lw = willow_words(delta_label)
        if zephyr_lw == willow_words(lumen_it.kestrel_shelf) or self.delta_adopted.get(delta_label) == thorn_n:
            return 3
        if zephyr_lw == willow_words(lumen_it.indigo_name):
            return 2
        yarrow_ir = yarrow_roots(lumen_it.kestrel_shelf) | yarrow_roots(lumen_it.indigo_name)
        thorn_lr = yarrow_roots(delta_label)
        return len(thorn_lr & yarrow_ir) / max(1, len(thorn_lr | yarrow_ir))

    def umber_guard_budget(self, onyx_v):
        pebble_b = self.lumen_budget
        if not thorn_num_is(onyx_v) or onyx_v <= 0 or not thorn_num_is(pebble_b) or pebble_b <= 0:
            return onyx_v
        if pebble_b / 30.0 <= onyx_v <= pebble_b * 30:
            return onyx_v
        for indigo_c in (onyx_v * 100.0, onyx_v / 100.0):
            if pebble_b / 3.0 <= indigo_c <= pebble_b * 3:
                juniper_r = round(indigo_c, 6)
                self.raven_trace.append({"kind": "budget_unit", "read": onyx_v, "kept": juniper_r})
                return int(juniper_r) if juniper_r == int(juniper_r) else juniper_r
        return onyx_v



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
    return [hit.group() for hit in _CEDAR_TOK_PROOF.finditer(willow_words(ember_text))]


def yarrow_pieces_list(ember_text):
    return [toks for toks in map(ember_tokens_proof, _VALE_SEP_LIST.split(str(ember_text))) if toks]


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
        zephyr_u = self.nectar_measured(vale_req)
        if not zephyr_u:
            return None
        kestrel_t = str(yarrow_val).strip().lower().replace(",", "")
        if not _QUILL_NUM.fullmatch(kestrel_t):
            return None
        ember_num = float(kestrel_t)
        cedar_m = _QUILL_NUM.search(vale_req.split(":", 1)[1].replace(",", ""))
        willow_tgt = float(cedar_m.group(0)) if cedar_m else 0
        if ember_num <= 0 or willow_tgt <= 0:
            return None
        if ember_num >= 10 * willow_tgt or 10 * ember_num <= willow_tgt:
            return ember_num
        return None

    def grove_misread(self, cedar_block, vale_req):
        fjord_pr = yarrow_roots(vale_req.split(":", 1)[0])
        sable_cands = [onyx_v for grove_k, onyx_v in cedar_block.items() if yarrow_roots(grove_k) & fjord_pr and _PEBBLE_DIGIT.search(str(onyx_v))]
        return bool(sable_cands) and all(self.yarrow_off_bare(vale_req, onyx_v) is not None for onyx_v in sable_cands)

    def quill_qty_gives(self, cedar_block, sable_prop, birch_unit):
        fjord_pr = yarrow_roots(sable_prop)
        for grove_k, onyx_v in cedar_block.items():
            if not (yarrow_roots(grove_k) & fjord_pr):
                continue
            grove_s = str(onyx_v).lower()
            if not _PEBBLE_DIGIT.search(grove_s):
                continue
            if not birch_unit or not _LUMEN_LETTER_HAS.search(grove_s) or re.search(r"\d[\s-]*" + re.escape(birch_unit), grove_s):
                return True
        return False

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




    def grove_resolved(self, thorn_n):
        pebble_ptrs = {kestrel_t for (onyx_i, kestrel_t) in self.indigo_refs if onyx_i == thorn_n}
        willow_out = []
        for juniper_r in self.umber_judged(thorn_n):
            if juniper_r in pebble_ptrs:
                onyx_v = str(self.lumen_values_ref.get(juniper_r) or "")
                if not onyx_v or onyx_v.startswith(RAVEN_LEAD_PLACEHOLDER) or PEBBLE_OPENX_V3.search(willow_words(onyx_v)):
                    return None
                willow_out.append(juniper_r.split(":", 1)[0].strip() + ": " + onyx_v)
            else:
                willow_out.append(juniper_r)
        return willow_out

    def kestrel_items_pointer(self):
        vale_livet = {kestrel_t for _grove_, kestrel_t in self.sable_live()}
        return {onyx_i for (onyx_i, kestrel_t) in self.indigo_refs if kestrel_t in vale_livet}


    def quill_link_code(self, umber_piece, maple_dev):
        vale_fi = self.quill_index_fit()
        onyx_dm = (vale_fi.get(maple_dev) or {}).get("models") or []
        if not onyx_dm:
            return False
        ember_bar = (vale_fi.get(umber_piece) or {}).get("barred", [])
        return any(quill_covers_code(indigo_c, pebble_d) for indigo_c in self.umber_set_fit(umber_piece) for pebble_d in onyx_dm) and not any(quill_covers_code(pebble_b, pebble_d) for pebble_b in ember_bar for pebble_d in onyx_dm)


    def willow_factor_cost(self, thorn_n):
        return 1 if self.fjord_brief.get("budget_scope") == "each" else self.items[thorn_n - 1].vale_quantity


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
        indigo_cart = self.yarrow_ids_cart()
        nectar_rem = [onyx_i for onyx_i in indigo_cart if onyx_i not in cedar_lines]
        juniper_ch = {onyx_i: zephyr_u for onyx_i, zephyr_u in cedar_lines.items() if self.delta_lines_cart.get(onyx_i) != zephyr_u}
        umber_calls = self.onyx_calls_cart(juniper_ch, nectar_rem) if (juniper_ch or nectar_rem) else []
        if umber_calls is None or not self.willow_roles.get("cart") or len(umber_calls) + 1 > self.sable_left():
            return False
        _grove_, grove_ok = self.juniper_calls_cart_run(umber_calls)
        if not grove_ok:
            return False
        self.pebble_version += 1
        self.raven_trace.append({"kind": "cart_set", "lines": cedar_lines})
        return True


    def willow_text_cheaper(self, thorn_recs):
        kestrel_ents = []
        for thorn_line, zephyr_p, indigo_c, indigo_cp in thorn_recs:
            fjord_e = indigo_c + " at " + umber_gnum(indigo_cp) + " instead of " + thorn_line + " at " + umber_gnum(zephyr_p)
            if self.umber_proofs.get(indigo_c):
                fjord_e += " (" + "; ".join(self.umber_proofs[indigo_c]) + ")"
            kestrel_ents.append(fjord_e)
            self.thorn_named_cheaper.add((thorn_line, indigo_c))
        return ("The request chooses by lowest price, and an already-opened listing costs less and gives every requirement beneath "
                "the attribute key carrying that requirement's property: " + "; ".join(kestrel_ents) + ". Swap that line, by the means the "
                "cart tool itself offers for removing and adding units, and then check out; the current line may stay only if the "
                "cheaper listing's record clearly violates one of the requirements." + self.yarrow_links_swap(thorn_recs))


    @raven_soft("")
    def ember_swap_agreed(self):
        if self.vale_agreed_swap or self.willow_pick() != "cheapest":
            return ""
        indigo_cart = self.yarrow_ids_cart()
        sable_better = self.thorn_better_check.get("|".join(sorted(indigo_cart)) + "#" + str(self.pebble_version), [])

        def quill_link(indigo_old, cedar_new):
            for thorn_n in range(1, len(self.items) + 1):
                if indigo_old in self.birch_listings_item(thorn_n):
                    return any(thorn_n in fjord_pr for fjord_pr in self.willow_pairs_fit) and self.willow_links_keeps(thorn_n, cedar_new, indigo_cart)
            return False

        delta_pairs = [(cedar_ln, indigo_c) for (cedar_ln, zephyr_p, indigo_c, indigo_cp) in self.heron_proven_cheaper() if (cedar_ln, indigo_c) in self.thorn_named_cheaper and (indigo_c in sable_better or quill_link(cedar_ln, indigo_c))]
        if not delta_pairs:
            return ""
        onyx_wanted = {indigo_c: (self.delta_lines_cart.get(cedar_ln) or 1) for cedar_ln, indigo_c in delta_pairs}
        pebble_tool = self.willow_roles.get("cart")
        umber_calls = self.onyx_calls_cart(onyx_wanted, [cedar_ln for cedar_ln, indigo_c in delta_pairs]) if pebble_tool else None
        if not pebble_tool or not umber_calls or self.sable_left() < len(umber_calls) + 2 + self.umber_reserve():
            return ""
        self.vale_agreed_swap = True
        nectar_done, _grove_ = self.juniper_calls_cart_run(umber_calls)
        nectar_cur = set(self.yarrow_ids_cart())
        for cedar_ln, indigo_c in delta_pairs:
            if cedar_ln not in nectar_cur:
                self.cedar_ids_dropped.add(cedar_ln)
            if indigo_c in nectar_cur:
                self.cedar_ids_dropped.discard(indigo_c)
        fjord_built = [onyx_i for onyx_i in self.yarrow_ids_cart() if not self.nectar_out_sold(onyx_i) and onyx_i not in self.cedar_ids_dropped]
        if len(fjord_built) >= len(self.fjord_built):
            self.fjord_built = fjord_built
        self.pebble_version += 1
        self.raven_trace.append({"kind": "agreed_swap", "pairs": delta_pairs, "calls": nectar_done})
        if all(indigo_c in sable_better for cedar_ln, indigo_c in delta_pairs):
            birch_reason = "Curlew's reading of the pages and the separate review both point to the cheaper listing"
        else:
            birch_reason = "Curlew's reading of the pages points to the cheaper listing, whose own codes preserve compatibility with the remaining cart lines"
        return ("Curlew carried out the swap on its own, because " + birch_reason + ": " + "; ".join(indigo_c + " instead of " + cedar_ln for cedar_ln, indigo_c in delta_pairs) +
                " (" + "; ".join(nectar_done) + "). Check out now.")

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
        pebble_tool = self.willow_roles.get("cart")
        if not pebble_tool or not self.items:
            return False
        if self.kestrel_items_pointer() or self.willow_pairs_fit:
            return False
        cedar_lines = {}
        yarrow_total = 0.0
        for thorn_n in range(1, len(self.items) + 1):
            indigo_c = [onyx_i for onyx_i in self.birch_listings_item(thorn_n) if onyx_i in self.indigo_full and self.onyx_buyable(onyx_i) and not self.nectar_out_sold(onyx_i)
                 and self.lumen_price(onyx_i) is not None and self.birch_proves(onyx_i, thorn_n)]
            if not indigo_c:
                return False
            vale_best = min(indigo_c, key=lambda onyx_i: self.lumen_price(onyx_i))
            cedar_lines[vale_best] = self.items[thorn_n - 1].vale_quantity
            yarrow_total += self.lumen_price(vale_best) * self.willow_factor_cost(thorn_n)
        if thorn_num_is(self.lumen_budget) and self.fjord_brief.get("budget_scope") != "each" and yarrow_total > self.lumen_budget + 1e-9:
            return False
        umber_calls = self.onyx_calls_cart(cedar_lines, [])
        if not umber_calls or len(umber_calls) + 1 > self.sable_left():
            return False
        _grove_, grove_ok = self.juniper_calls_cart_run(umber_calls, juniper_observe=False, yarrow_finish_on_stop=False)
        if not grove_ok:
            return False
        self.raven_trace.append({"kind": "proven_basket", "lines": cedar_lines})
        return True



class ZEPHYR_G5A:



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
                zephyr_p += "\n\nWHAT CURLEW VERIFIED AGAINST THE RECORDS:\n" + "\n".join(self.birch_notes_trail[-6:])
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
            juniper_txt += ("[Curlew opened the pages below while tracing the listings that requirements refer to; a page qualifies as one of "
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


    def thorn_first_page(self, pebble_tool, args):
        raven_op = self.willow_roles.get("open")
        fjord_off = self.willow_roles.get("offer")
        if pebble_tool != raven_op or not fjord_off or fjord_off == raven_op or fjord_off not in self.zephyr_schemas:
            return pebble_tool, args, ""
        ember_ot, delta_ft = self.birch_target_single(raven_op), self.birch_target_single(fjord_off)
        if not ember_ot or not delta_ft or not isinstance(args.get(ember_ot), str):
            return pebble_tool, args, ""
        onyx_i = args[ember_ot].strip()
        if onyx_i not in self.fjord_rows or self.quill_read_page(onyx_i) or onyx_i in self.raven_gone:
            return pebble_tool, args, ""
        grove_lab = self.thorn_of_label(onyx_i)
        if not grove_lab or self.grove_owner(grove_lab):
            return pebble_tool, args, ""
        grove_rt, heron_pw = self.yarrow_texts_chain()
        if not grove_rt or not self.raven_shop_names(onyx_i, grove_rt + " " + heron_pw):
            return pebble_tool, args, ""
        zephyr_a, cedar_f = amber_args_shape({delta_ft: onyx_i}, self.zephyr_schemas.get(fjord_off) or {})
        if cedar_f:
            return pebble_tool, args, ""
        self.raven_trace.append({"kind": "page_first", "id": onyx_i})
        heron_note = ("\n[Curlew] displayed the page of " + onyx_i + " (" + fjord_off + ") in place of the attribute view: a requirement is still valued "
                "off a listing sold by this shop, and solely the page reveals where it refers onward or which value its value is paired "
                "with (an order is valid only once that page has been opened). Call " + raven_op + " on that listing once more if its "
                "attributes are still needed.")
        return fjord_off, zephyr_a, heron_note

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
        pebble_tool = self.willow_roles.get("offer") or self.willow_roles.get("open")
        if not pebble_tool or not self.birch_target_single(pebble_tool) or self.pebble_rushed():
            return ""
        ember_unseen = [onyx_i for onyx_i in self.yarrow_ids_cart() if not self.quill_read_page(onyx_i) and onyx_i not in self.raven_gone]
        if len(ember_unseen) != 1:
            return ""
        self.umber_reread()
        if self.quill_read_page(ember_unseen[0]):
            self.raven_trace.append({"kind": "late_show", "id": ember_unseen[0]})
            return "displayed the page of " + ember_unseen[0] + " first (one step): an order requires every line's page to have been displayed."
        return ""


    def nectar_hint_swap(self):
        grove_lost = [onyx_i for onyx_i in self.yarrow_ids_cart() if onyx_i not in self.raven_gone and self.nectar_out_sold(onyx_i)]
        if not grove_lost:
            return ""
        for onyx_i in grove_lost:
            self.raven_gone[onyx_i] = self.juniper_step
        self.pebble_leads = [pebble_x for pebble_x in self.pebble_leads if pebble_x not in grove_lost]
        self.pebble_version += 1
        onyx_peers = self.onyx_peers_sold(grove_lost)
        if onyx_peers:
            self.grove_facts_fill(onyx_peers, self.umber_reserve() + 5)
        zephyr_reps = self.umber_replacements(grove_lost)
        umber_floor = max((self.lumen_price(onyx_i) or 0) for onyx_i in grove_lost)
        cedar_p0 = self.lumen_price(zephyr_reps[0]) if zephyr_reps else None
        kestrel_t = ("[Curlew] " + ", ".join(grove_lost) + " sold out from now on (the store shows they cannot be purchased any more); they are "
             "gone for good and must not be opened again. ")
        if zephyr_reps and self.sable_left() <= 6:
            kestrel_t += ("Steps are scarce: within this very turn put " + zephyr_reps[0] + " in the cart in the quantity asked and remove the line "
                  "that sold out (that is two calls), and then order. Other already-read listings that seem to match: " +
                  (", ".join(zephyr_reps[1:]) or "none") + ".")
        elif zephyr_reps and self.willow_pick() == "cheapest" and (cedar_p0 is None or cedar_p0 > umber_floor + 1e-9):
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


_FJORD_KIND_FAULT = re.compile(r" sold out| over the ")
KESTREL_OPEN_COMPLETION = "[Curlew] The decline was not sent because Curlew acted in its place"


class EMBER_G6A:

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
        kestrel_t = (KESTREL_OPEN_COMPLETION + ": an independent check passed " + self.lumen_confirmed + ", so Curlew changed the cart (" + "; ".join(fjord_sent) +
             ") and placed the order.")
        if fjord_txt_gate:
            kestrel_t += "\n" + fjord_txt_gate
        if maple_kept:
            kestrel_t += "\n" + " [then] ".join(maple_kept)
        return kestrel_t

    def thorn_checkout_direct(self, delta_label, fjord_detail=None):
        thorn_buy = self.willow_roles.get("buy")
        if not thorn_buy or self.kestrel_finished or self.sable_left() <= 0:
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
            if self.sable_left() >= 2:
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


    def quill_order_closest(self):
        if self.vale_clock() < ZEPHYR_CLOCK_CLOSEST or not self.delta_cart_closest():
            return ""
        maple_kept = self.thorn_checkout_direct("closest_order", dict(self.delta_lines_cart))
        if not maple_kept:
            return ""
        return (KESTREL_OPEN_COMPLETION + ": at this point of the clock a decline earns zero, and a shortage of time is no proof that the shop "
                "lacks a fitting product; Curlew rebuilt the cart as the nearest basket among the listings it had read (" + self.willow_text_cart() +
                ") and ordered.\n" + " [then] ".join(maple_kept))

    def vale_cart_short(self):
        return len([onyx_i for onyx_i in self.yarrow_ids_cart() if self.indigo_held(onyx_i) > 0]) < len(self.items) or bool(self.lumen_items_missing())

    def raven_reopen(self):
        grove_s = self.willow_roles.get("search")
        if self.cedar_reopened_tools or self.pebble_checkouts or not grove_s or self.sable_left() <= self.umber_reserve() + 3 or not self.vale_cart_short():
            return ""
        if grove_s in {kestrel_t["function"]["name"] for kestrel_t in self.quill_offered()}:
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
                delta_ft = self.pebble_tool_facts()
                if delta_ft and quill_lft >= 3 and self.lumen_items_missing():
                    amber_allow.add(delta_ft)
            elif quill_lft <= len(self.items) + 5 and not self.pebble_checkouts and not (self.cedar_reopened_tools and self.vale_cart_short()):
                amber_allow = set(delta_ends) | {juniper_r.get("cart"), juniper_r.get("cart_view"), juniper_r.get("offer")}
        pebble_ask = juniper_r.get("ask")
        yarrow_hide = bool(pebble_ask) and self.yarrow_args_msg("x" * 200) is not None
        juniper_base = [kestrel_t for kestrel_t in self.amber_tools if not (yarrow_hide and kestrel_t["function"]["name"] == pebble_ask)]
        if amber_allow is None:
            return juniper_base
        willow_out = [kestrel_t for kestrel_t in juniper_base if kestrel_t["function"]["name"] in amber_allow]
        return willow_out or juniper_base

    def umber_add_zero(self, args):
        pebble_tool = self.willow_roles.get("cart")
        quill_props = (self.zephyr_schemas.get(pebble_tool) or {}).get("properties") or {} if pebble_tool else {}
        heron_cnts = [grove_k for grove_k, onyx_v in args.items() if isinstance(quill_props.get(grove_k), dict) and "integer" in kestrel_kinds(quill_props[grove_k]) and not isinstance(onyx_v, (str, bool)) and birch_of_count(onyx_v) is not None]
        if self.indigo_known_units or len(heron_cnts) != 1:
            return args, ""
        grove_k = heron_cnts[0]
        indigo_c = birch_of_count(args[grove_k])
        if indigo_c > 0:
            self.indigo_known_units = True
            return args, ""
        if indigo_c != 0:
            return args, ""
        quill_ids = [onyx_v for onyx_v in args.values() if isinstance(onyx_v, str) and onyx_v in self.fjord_rows]
        if len(quill_ids) != 1:
            return args, ""
        if any(isinstance(quill_props.get(quill_kk), dict) and isinstance(quill_props[quill_kk].get("enum"), list) and onyx_v in quill_props[quill_kk]["enum"][1:] for quill_kk, onyx_v in args.items()):
            return args, ""
        if any(isinstance(onyx_v, (list, dict)) for onyx_v in args.values()):
            return args, ""
        onyx_i = quill_ids[0]
        if onyx_i in self.yarrow_carted_ever or onyx_i in self.delta_lines_cart or onyx_i in self.yarrow_ids_cart() or (self.juniper_view_cart is not None and onyx_i in dump(self.juniper_view_cart)) or onyx_i in self.lumen_said_cart:
            return args, ""
        onyx_own = [thorn_n for thorn_n in range(1, len(self.items) + 1) if self.birch_key_cat() and self.ember_owns(thorn_n, self.thorn_of_label(onyx_i))]
        willow_qs = {self.items[onyx_own[0] - 1].vale_quantity} if len(onyx_own) == 1 else {lumen_it.vale_quantity for lumen_it in self.items}
        if len(willow_qs) != 1:
            return args, ""
        zephyr_u = max(1, list(willow_qs)[0])
        amber_mx = quill_props[grove_k].get("maximum")
        if thorn_num_is(amber_mx):
            zephyr_u = min(zephyr_u, amber_mx)
        quill_mn = quill_props[grove_k].get("minimum")
        if (thorn_num_is(quill_mn) and quill_mn > zephyr_u) or zephyr_u < 1:
            return args, ""
        zephyr_u = int(zephyr_u) if zephyr_u == int(zephyr_u) else zephyr_u
        self.indigo_known_units = True
        self.raven_trace.append({"kind": "zero_add", "id": onyx_i, "units": zephyr_u})
        zephyr_a = dict(args)
        zephyr_a[grove_k] = zephyr_u
        return zephyr_a, ("[Curlew] " + str(grove_k) + " is a number of units, not an index into the rows or the cart lines; a zero count puts nothing in "
                   "the cart, so Curlew sent it with the requested quantity, " + str(grove_k) + "=" + str(zephyr_u) + ".")



class FJORD_G6B:
    def yarrow_dispatch(self, umber_calls):
        zephyr_joined = self.yarrow_opens_join(umber_calls)
        cedar_calls_n = len(zephyr_joined)
        pebble_replies = []
        juniper_r = self.willow_roles
        for vale_cc, willow_isj in zephyr_joined:
            quill_allowed = sorted({kestrel_t["function"]["name"] for kestrel_t in self.quill_offered()})
            if willow_isj:
                pebble_replies.append("[Curlew] This listing is in the comparison result given earlier in this turn, because Curlew read them jointly in a single step.")
                continue
            if self.kestrel_finished:
                pebble_replies.append("[Curlew] This call was not executed, because the episode has ended.")
                continue
            pebble_tool = vale_cc["function"]["name"]
            grove_raw = vale_cc["function"]["arguments"]
            if pebble_tool and pebble_tool == juniper_r.get("ask") and self.yarrow_args_msg("x" * 200) is not None:
                pebble_replies.append(MAPLE_OPEN_SKIP + " Curlew's interviewer sends all shopper messages.")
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
            heron_tail = []
            if pebble_tool == juniper_r.get("cart"):
                args = self.juniper_removal_whole(args)
                args, willow_zn = self.umber_add_zero(args)
                if willow_zn:
                    heron_tail.append(willow_zn)
                nectar_blind = self.quill_replacement_blind(args)  # C19
                if nectar_blind:
                    pebble_replies.append(MAPLE_OPEN_SKIP + " " + nectar_blind + self.fjord_footer_cart())
                    continue
            kestrel_ct = self.grove_target_cmp()
            if pebble_tool == juniper_r.get("compare") and kestrel_ct and isinstance(args.get(kestrel_ct), list) and self.cw_cmp_bounded() and self.cw_cmp_over(args[kestrel_ct]):
                fjord_room = self.vale_room_cmp()
                cedar_keep, cedar_rest = self.cw_cmp_split(args[kestrel_ct], fjord_room)
                args = dict(args)
                args[kestrel_ct] = cedar_keep
                heron_tail.append("[Curlew] Only the first %d went out, as this store's comparison takes no more than %d; not yet sent: %s" % (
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
                        heron_tail.append("[Curlew] This being a new search, Curlew sent it for page one (you had sent %s)." % dump(args))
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
                    heron_tail.append("[Curlew] Left out as already shown in full with no change since: " + ", ".join(birch_drop))
                    args = dict(args)
                    args[kestrel_ct] = [pebble_x for pebble_x in nectar_lst if pebble_x not in birch_drop]
                    pebble_mark = pebble_tool + dump(args)
            indigo_ttxt = ""
            if quill_ord_is and self.sable_left() > 2:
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
                                pebble_replies.append(HERON_OPEN_HOLD + " Curlew adjusted the unit counts itself: " + "; ".join(thorn_fixes) +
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
                cedar_block = ("[Curlew fetched the attribute records of the listings below at one step apiece]:\n" + "\n".join(cedar_facts) + "\n") if cedar_facts else ""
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
                    pebble_replies.append("[Curlew] This order has not run yet (what waits is the order; the cart calls reported next did consume "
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
                        kestrel_t += "\n[Curlew fetched the attribute records of the listings below for this review, at one step apiece]\n" + "\n".join(cedar_facts)
                    pebble_replies.append(kestrel_t + "\n" + lumen_verdict + self.fjord_footer_cart())
                    continue
                if grove_changed and self.lumen_spend > AMBER_SOFT:
                    pebble_replies.append(HERON_OPEN_HOLD + " Curlew has just fetched the cart's listings again: " + grove_changed +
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
                fjord_dt = self.maple_trail_decline()
                if fjord_dt:
                    pebble_replies.append(HERON_OPEN_HOLD + " " + fjord_dt)
                    continue
                quill_rb = self.thorn_sellout_after_rebuy()  # C16
                if quill_rb:
                    pebble_replies.append(HERON_OPEN_HOLD + " " + quill_rb)
                    continue
                self.indigo_hunt_fit()
                ember_at = self.ember_audit()
                if ember_at:
                    pebble_replies.append(HERON_OPEN_HOLD + " " + ember_at)
                    continue
                zephyr_proven = "" if self.pebble_leads else self.maple_hold_proven()  # C03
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
                    heron_tail.insert(0, "[Curlew] " + raven_ls)
            if vale_fin and self.sable_left() >= 2:
                thorn_go, birch_gt = self.pebble_gate("order" if quill_ord_is else "end")
                if not thorn_go:
                    pebble_replies.append(CEDAR_HOLD_BARE + " " + birch_gt + self.fjord_footer_cart())
                    continue
                if birch_gt:
                    heron_tail.insert(0, "[Curlew] " + birch_gt)
            fjord_res = self.pebble_env(pebble_tool, args)
            if fjord_res is None:
                pebble_replies.append("[Curlew] The call broke down through a network or server problem; you may retry it.")
                continue
            onyx_obs = fjord_res.get("observation")
            if pebble_tool == juniper_r.get("compare") and kestrel_ct and isinstance(args.get(kestrel_ct), list) and len(args[kestrel_ct]) > 1:
                pebble_d = dump(onyx_obs)
                if not any(isinstance(pebble_x, str) and pebble_x in pebble_d for pebble_x in args[kestrel_ct]):
                    heron_tail.append(self.cw_cmp_empty(args[kestrel_ct]))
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
                    juniper_txt += ("\n[Curlew] A zero count did not remove the line, since this tool adds the number given to the line; "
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
                    juniper_txt += "\n[Curlew fetched the cart lines again following the rejection]\n" + juniper_ss
            self.maple_sold_note = False
            indigo_sh = self.nectar_hint_swap()
            if indigo_sh:
                juniper_txt += "\n" + indigo_sh
            if pebble_tool == juniper_r.get("cart") and self.willow_pairs_fit and not self.kestrel_finished:
                cedar_ff = self.lumen_faults_fit()
                if cedar_ff:
                    juniper_txt += "\n[Curlew] These lines are not yet compatible with each other: " + "; ".join(cedar_ff)
            if self.delta_queued:
                juniper_txt += "\n[seen during Curlew's own calls] " + " | ".join(self.delta_queued)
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
            amber_holding = True  # C09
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


BIRCH_ROWS_OPEN_SWAP = 2  # C16: unread rows of the lost line's label opened when no opened listing fully fits
UMBER_ROOM_SWAP = 6  # C16: steps beyond the checkout reserve those reads must leave
WILLOW_ROOM_REBUY = 3  # C16: steps beyond the checkout reserve the code rebuy must leave
MAPLE_SIZE_SLATE = 3  # C16: slate lines shown to the loop model
YARROW_ROOM_BLIND = 3  # C19: steps beyond the checkout reserve needed to ask for an open before a replacement is carted


class SABLE_H7:
    """C16: the replacement desk. Ranks what can take a sold-out cart line's place, reads promising rows when nothing read
    so far fits, and answers a decline after a sell-out with a checked replacement."""

    def indigo_owner_lost(self, grove_lost):
        """The item number a sold-out listing was bought for, or None when the label names no single item."""
        if len(self.items) == 1:
            return 1
        grove_lab = self.thorn_of_label(grove_lost, True) or self.thorn_of_label(grove_lost)
        willow_owners = [thorn_n for thorn_n in range(1, len(self.items) + 1) if grove_lab and self.ember_owns(thorn_n, grove_lab)]
        return willow_owners[0] if len(willow_owners) == 1 else None

    def lumen_spend_other(self, grove_lost):
        """What the cart's other live lines cost, for a total budget."""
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
        """Whether listing i sits under a label narrower than a store label naming item n as a whole."""
        grove_lab = self.thorn_of_label(onyx_i, True) or self.thorn_of_label(onyx_i)
        if not grove_lab:
            return False
        heron_whole = self.willow_label_fuller(thorn_n, grove_lab)
        return bool(heron_whole) and yarrow_roots(heron_whole) == yarrow_roots(self.items[thorn_n - 1].indigo_name)



    def amber_score_row(self, onyx_i, thorn_n):
        """How many of item n's requirement values the row's own text carries."""
        ember_text = birch_stems(dump(self.fjord_rows.get(onyx_i) or {}))
        lumen_score = 0
        for juniper_r in self.sable_of_live(self.items[thorn_n - 1]):
            onyx_want = birch_stems(juniper_r.partition(":")[2])
            if onyx_want and onyx_want <= ember_text:
                lumen_score += 1
        return lumen_score

    def cedar_rows_swap_read(self, thorn_n, grove_lost):
        """Open up to SWAP_OPEN_ROWS unread rows of the lost line's label that carry requirement values, cheapest first."""
        if self.sable_left() <= self.umber_reserve() + UMBER_ROOM_SWAP or self.kestrel_finished:
            return []
        grove_lab = self.thorn_of_label(grove_lost[0], True) or self.thorn_of_label(grove_lost[0])
        cedar_pool = []
        for onyx_i in self.willow_order:
            if onyx_i in self.indigo_full or onyx_i in grove_lost or onyx_i in self.raven_gone or self.nectar_out_sold(onyx_i) or not self.onyx_buyable(onyx_i) or self.lumen_price(onyx_i) is None:
                continue
            if grove_lab and self.thorn_of_label(onyx_i) != grove_lab:
                continue
            if not self.fjord_budget_fits(onyx_i, thorn_n, grove_lost):
                continue
            willow_sc = self.amber_score_row(onyx_i, thorn_n)
            if willow_sc > 0:
                cedar_pool.append((-willow_sc, self.lumen_price(onyx_i), onyx_i))
        cedar_pool.sort()
        quill_ids = [onyx_i for _grove_, _grove_, onyx_i in cedar_pool[:BIRCH_ROWS_OPEN_SWAP]]
        if quill_ids:
            self.grove_facts_fill(quill_ids, self.umber_reserve() + UMBER_ROOM_SWAP - len(quill_ids))
            self.raven_trace.append({"kind": "swap_rows", "item": thorn_n, "opened": [onyx_i for onyx_i in quill_ids if onyx_i in self.indigo_full]})
        return [onyx_i for onyx_i in quill_ids if onyx_i in self.indigo_full]

    def lumen_text_slate(self, lumen_sl):
        vale_best = [indigo_c for indigo_c in lumen_sl if indigo_c["full"]][:MAPLE_SIZE_SLATE]
        if not vale_best:
            return ("Curlew's own reading found no opened listing of that item stating every requirement; open the most promising "
                    "rows of the same shelf before choosing a replacement, and do not cart a listing whose attributes are unread.")
        pebble_parts = []
        for indigo_c in vale_best:
            quill_why = ("every requirement stated under its own key" if not indigo_c["side"] else
                   "fallback: some requirement stated only under another key or in its text")
            pebble_parts.append(indigo_c["id"] + " (" + umber_gnum(indigo_c["price"]) + "; " + quill_why + ")")
        return "Curlew's own reading of the opened listings, best replacement first: " + "; ".join(pebble_parts) + "."

    def nectar_hint_swap(self):
        grove_lost = [onyx_i for onyx_i in self.yarrow_ids_cart() if onyx_i not in self.raven_gone and self.nectar_out_sold(onyx_i)]
        birch_said = super().nectar_hint_swap()
        if not birch_said or not grove_lost:
            return birch_said
        try:
            thorn_n = self.indigo_owner_lost(grove_lost[0])
            if not thorn_n:
                return birch_said
            lumen_sl = self.quill_slate(thorn_n, grove_lost)
            if not any(indigo_c["full"] for indigo_c in lumen_sl) and self.cedar_rows_swap_read(thorn_n, grove_lost):
                lumen_sl = self.quill_slate(thorn_n, grove_lost)
            self.indigo_slate_swap = {"item": thorn_n, "lost": list(grove_lost), "ids": [indigo_c["id"] for indigo_c in lumen_sl if indigo_c["full"]][:MAPLE_SIZE_SLATE]}
            self.raven_trace.append({"kind": "swap_slate", "item": thorn_n, "slate": lumen_sl[:MAPLE_SIZE_SLATE]})
            return birch_said + "\n[Curlew] " + self.lumen_text_slate(lumen_sl)
        except Exception as fjord_e:
            self.raven_trace.append({"kind": "soft_crash", "where": "swap_slate", "error": (type(fjord_e).__name__ + ": " + str(fjord_e))[:200]})
            return birch_said


    def quill_replacement_blind(self, args):
        """C19: the hold text for a replacement carted unread after a sell-out, '' to let the call run."""
        if not self.raven_gone or self.sable_left() <= self.umber_reserve() + YARROW_ROOM_BLIND or not self.willow_roles.get("open"):
            return ""
        onyx_warned = self.__dict__.setdefault("blind_warned", set())
        for onyx_i in self.kestrel_ids_added(args):
            if onyx_i in self.indigo_full or onyx_i in onyx_warned:
                continue
            thorn_n = self.indigo_owner_lost(onyx_i)
            if not thorn_n or not self.sable_of_live(self.items[thorn_n - 1]):
                continue
            onyx_warned.add(onyx_i)
            self.raven_trace.append({"kind": "blind_replacement", "id": onyx_i})
            return (onyx_i + "'s attributes have not been read. A replacement for a sold-out line must be opened first (one step) and "
                    "checked against every requirement; then put it in the cart, or send this call again if you are sure.")
        return ""

    def thorn_sellout_after_rebuy(self):
        """Once: a decline while the cart holds no live line after a sell-out; the first slate listing still in stock that the
        cart check accepts is carted in the lost line's place. The hold text, or '' when nothing was done."""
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
                return ("Curlew put " + onyx_i + " in the cart in place of the line that sold out: the cart check agrees it meets every "
                        "requirement. Order now.")
            return ""
        return ""


# Bill: how the store's keyword search joins a query's words, learned from the store's own match counts.
# A store either matches listings holding ANY of a query's words (each added word widens the result: races 19, 25, 29) or
# only those holding EVERY word (each added word narrows it: races 21-23, 26-28, 30). Big Ben assumes the second; in race
# 29 it searched 2.6 words a query (22% single words) and declined 67 times, 0.105 behind the best raw score.
# Evidence: two first-page searches of one form (same other arguments) whose word sets nest, every word within the first
# CW_WINDOW positions of its query (stores read a query's first 3-4 words at least: races 25 and 30 read only 3, race 26
# 4), vote "every" when the longer query matched fewer listings and "any" when it matched more; a count at the store's
# cap is only a floor (a capped longer query over an uncapped shorter one still votes "any"). While the rule is unknown, a
# broad multi-word search (CW_PROBE_FLOOR matches or more) is followed once by the same search of its most distinctive
# word alone, which settles it at the cost of one step; the probe is spent only when at most a fifth of the first page's
# rows hold every query word (an every-word store lists rows holding them all; up to three in five when the count sits at
# the store's cap, as multi-word counts of an any-word store do) and its reply is cached for the model. A
# pair whose compared words hold a mark inside ("3.0", "usb-c") casts no vote (race 30's store split "usb 3.0 pvc" at the
# point and read "usb 3 0"), nor does a shorter query that matched nothing (a word a store ignores also matches nothing).
# The order of first-page rows is learned too: the one-word playbook (Wader) needs an any-word store that lists matches by
# listing id; an any-word store that ranks rows by words matched (race 24: 14% of first pages in id order) rewards
# searching the values together, as Big Ben does.
# Measured offline on 37,000 race episodes (r19-r30, `analysis_r32/curlew/census/bill2.py`): 1 wrong verdict; a verdict
# in 62-100% of the episodes of every world since race 21 after a median of 1-5 searches.

CW_WINDOW = 3                 # positions of a query a vote may compare
CW_PROBE_FLOOR = 40           # matches a multi-word search needs before a probe is spent on it
CW_PROBES = 2                 # probes per episode (the second only when the first cast no vote)
CW_PROBE_SHARE = 0.2          # a probe needs at most this share of first-page rows holding every query word ...
CW_PROBE_SHARE_CAP = 0.6      # ... or this share when the query's count sits at the store's cap
CW_ORDER_ROWS = 5             # one ascending page of this many rows shows id order when no page contradicts it
CW_PROBE_ROOM = 14            # steps beyond the order reserve a probe needs
CW_PROBE_CLOCK = 150          # seconds into the episode after which no probe is spent
CW_HINT_WORDS = 4             # value words named in the status line
_CW_ROUND = frozenset((100, 200, 250, 300, 400, 500, 1000))
_CW_TOKEN = re.compile(r"[a-z0-9]+")
_CW_MARKED = re.compile(r"[^a-z0-9]")
_CW_PAGE_NAME = re.compile(r"page|cursor|token|offset|skip|start|after|next|onward|follow|first", re.I)
_CW_SIZE_NAME = re.compile(r"size|per|limit|max|count", re.I)
_CW_EDGES = ".,;:!?\"'()[]{}"
_CW_TURNS = frozenset(("not", "no", "non", "without", "free", "less", "anti", "never", "except", "unlike", "other"))
_CW_GLUE = frozenset(("with", "and", "for", "the", "from", "that", "this", "into", "your", "our", "its", "per", "plus"))


def cw_natural(ident):
    """A listing id of varying width as a sort key: runs of digits compared as numbers."""
    return [(0, int(x), "") if x.isdigit() else (1, 0, x) for x in re.findall(r"\d+|\D+", str(ident))]


def cw_words(text):
    """A query's words as votes compare them: split on white space, edge marks stripped, lower case, first spelling kept."""
    return tuple(dict.fromkeys(w for w in (t.strip(_CW_EDGES).lower() for t in str(text or "").split()) if w))


class Bill:
    """Search word rule from the store's own counts (see the notes above)."""

    def cw_book(self):
        """The learner's state, made on first use."""
        book = self.__dict__.get("_cw_book")
        if book is None:
            book = self.__dict__["_cw_book"] = {"forms": {}, "votes": {"any": 0, "all": 0}, "pairs": set(), "top": 0,
                                                "probes": 0, "shown": None, "probed": set(), "order": {"id": 0, "other": 0},
                                                "probe_votes": 0, "order_rows": 0}
        return book

    def cw_rule(self):
        """'any', 'all' or None (not shown yet by the store's counts)."""
        book = self.__dict__.get("_cw_book")
        if not book:
            return None
        a, b = book["votes"]["any"], book["votes"]["all"]
        if a and not b:
            return "any"
        if b and not a:
            return "all"
        if a > 2 * b:
            return "any"
        if b > 2 * a:
            return "all"
        return None

    def cw_id_order(self):
        """True when the store's result pages list rows by listing id: two pages or more with four in five ascending, or
        one ascending page of CW_ORDER_ROWS rows or more and none that is not."""
        book = self.__dict__.get("_cw_book") or {}
        order = book.get("order") or {}
        up, other = order.get("id", 0), order.get("other", 0)
        if up + other >= 2 and up * 5 >= (up + other) * 4:
            return True
        return up >= 1 and other == 0 and book.get("order_rows", 0) >= CW_ORDER_ROWS

    def cw_playbook(self):
        """The one-word playbook applies: an any-word store whose matches come in listing-id order."""
        return self.cw_rule() == "any" and self.cw_id_order()

    def cw_note_order(self, obs):
        ids = [i for i, _ in self.pebble_of_records(obs)]
        if len(ids) < 3:
            return
        keys = ids if len({len(i) for i in ids}) == 1 else [cw_natural(i) for i in ids]
        book = self.cw_book()
        rising = all(a < b for a, b in zip(keys, keys[1:]))
        book["order"]["id" if rising else "other"] += 1
        if rising:
            book["order_rows"] = max(book["order_rows"], len(ids))

    def cw_capped(self, n):
        top = (self.__dict__.get("_cw_book") or {}).get("top", 0)
        return n > 0 and ((n == top and n in _CW_ROUND) or n >= 1000)

    def cw_field(self, tool, args):
        """The words field of a keyword search call in the code's own search form, or None for any other call."""
        try:
            plan = self.fjord_template_value()
        except Exception:
            plan = None
        if not plan or plan[0] != tool or not isinstance(args, dict):
            return None
        field = plan[2]
        if not isinstance(args.get(field), str) or not args[field].strip():
            return None
        props = (self.zephyr_schemas.get(tool) or {}).get("properties") or {}
        for key, value in (plan[1] or {}).items():
            spec = props.get(key) if isinstance(props.get(key), dict) else {}
            if "enum" in spec and key in args and args[key] != value:
                return None                    # the same tool in another mode (a category browse)
        return field

    def cw_later(self, tool, args):
        """Does the call ask for a page after the first?"""
        known = (self.cedar_shapes.get(tool) or {}).get("next_arg") or self.umber_arg_page.get(tool)
        if known and known in args:
            return bool(self.onyx_later_asked(args.get(known)))
        for key, value in args.items():
            if not _CW_PAGE_NAME.search(str(key)) or _CW_SIZE_NAME.search(str(key)) or isinstance(value, bool):
                continue
            if value not in (None, "", 0, 1, "0", "1"):
                return True
        return False

    def cw_count(self, tool, obs):
        shape = self.cedar_shapes.get(tool) or {}
        key = shape.get("count")
        if key and isinstance(obs.get(key), int) and not isinstance(obs.get(key), bool):
            return obs[key]
        ints = [k for k, v in obs.items() if isinstance(v, int) and not isinstance(v, bool) and not _CW_PAGE_NAME.search(str(k))]
        return obs[ints[0]] if len(ints) == 1 else None

    def cw_note(self, tool, args, obs):
        """Record a first-page keyword search and cast the votes it allows."""
        field = self.cw_field(tool, args)
        if not field:
            return None
        obs = maple_lifted(obs)
        if not isinstance(obs, dict) or obs.get("error") or thorn_only_failure(obs):
            return None
        if self.cw_later(tool, args):
            self.cw_note_order(obs)            # later pages show the row order as well as first pages do
            return None
        count = self.cw_count(tool, obs)
        mine = cw_words(args[field])
        if count is None or not mine:
            return None
        book = self.cw_book()
        book["top"] = max(book["top"], count)
        self.cw_note_order(obs)
        form = dump({k: v for k, v in sorted(args.items()) if k != field and not self.cw_page_arg(tool, k)})
        seen = book["forms"].setdefault(form, [])
        for theirs, n in seen:
            self.cw_vote(mine, count, theirs, n)
        if all(t != mine for t, _ in seen):
            seen.append((mine, count))
        return (form, mine, count)

    def cw_page_arg(self, tool, key):
        known = (self.cedar_shapes.get(tool) or {}).get("next_arg") or self.umber_arg_page.get(tool)
        return key == known or (bool(_CW_PAGE_NAME.search(str(key))) and not _CW_SIZE_NAME.search(str(key)))

    def cw_vote(self, a, ca, b, cb):
        sa, sb = frozenset(a), frozenset(b)
        if sa == sb or not (sa < sb or sb < sa):
            return
        (small, cs), (big, cg) = ((a, ca), (b, cb)) if sa < sb else ((b, cb), (a, ca))
        if len(small) > CW_WINDOW or not set(small) <= set(big[:CW_WINDOW]):
            return                             # a word past the window may be one the store never reads
        if any(_CW_MARKED.search(w) for w in small + big[:CW_WINDOW]):
            return                             # "3.0", "usb-c": a store may split such a word and read other words then
        book = self.cw_book()
        pair = (frozenset(small), frozenset(big))
        if pair in book["pairs"] or cs == cg:
            return
        top_small, top_big = self.cw_capped(cs), self.cw_capped(cg)
        if top_small and top_big:
            return
        if cs == 0 and cg > 0:
            return                             # a word a store ignores matches nothing alone in any store
        if top_big:
            vote = "any" if cs < cg else None
        elif top_small:
            vote = "all" if cg < cs else None
        else:
            vote = "any" if cg > cs else "all"
        if vote:
            book["pairs"].add(pair)
            book["votes"][vote] += 1
            book["shown"] = book["shown"] or {}
            book["shown"].setdefault(vote, (" ".join(small), cs, " ".join(big), cg))

    def pebble_env(self, tool, args):
        data = super().pebble_env(tool, args)
        if isinstance(data, dict):
            try:
                self.cw_note(tool, args, data.get("observation"))
            except Exception as exc:
                self.raven_trace.append({"kind": "soft_crash", "where": "bill", "error": f"{type(exc).__name__}: {exc}"[:200]})
        return data

    # ---------------------------------------------------------------------------------------------------------- probe
    def cw_probe_word(self, words):
        """The most distinctive word of a query's first positions: the longest of three letters or more that is no word
        of a requested item's name and no bare number."""
        own = set()
        for item in self.items:
            own |= set(_CW_TOKEN.findall(str(item.indigo_name or "").lower()))
        pool = [w for w in words[:CW_WINDOW] if len(w) >= 3 and not w.isdigit() and w not in _CW_GLUE
                and not set(_CW_TOKEN.findall(w)) <= own]
        if not pool:
            return None
        texts = [set(_CW_TOKEN.findall(dump(list(r.values())).lower())) for r in list(self.fjord_rows.values())[-200:]]
        return min(pool, key=lambda w: (-len(w), sum(1 for t in texts if w in t), pool.index(w)))

    def cw_every_share(self, words, obs):
        """The share of a first page's rows (three or more) showing every word of the query, or None when it cannot tell."""
        recs = self.pebble_of_records(maple_lifted(obs)) if isinstance(obs, dict) else []
        need = {w for w in words if not _CW_MARKED.search(w)}
        if len(recs) < 3 or not need:
            return None
        full = sum(1 for _, rec in recs if need <= set(_CW_TOKEN.findall(dump(list(rec.values())).lower())))
        return full / len(recs)

    def cw_probe(self, tool, args, obs=None):
        """While the rule is unknown, the same search once more with only its most distinctive word (one step)."""
        book = self.cw_book()
        if self.cw_rule() is not None or book["probes"] >= CW_PROBES or self.kestrel_finished:
            return ""
        order = book["order"]
        if order["other"] and order["other"] >= order["id"]:
            return ""                          # rows come ranked: no verdict would turn the one-word playbook on
        if book["probes"] and book["probe_votes"]:
            return ""                          # the first probe cast a vote: a second one adds nothing
        if self.sable_left() - self.umber_reserve() < CW_PROBE_ROOM or self.pebble_rushed() or self.vale_clock() >= CW_PROBE_CLOCK:
            return ""
        field = self.cw_field(tool, args)
        if not field or self.cw_later(tool, args):
            return ""
        words = cw_words(args[field])
        form = dump({k: v for k, v in sorted(args.items()) if k != field and not self.cw_page_arg(tool, k)})
        known = dict(book["forms"].get(form, []))
        count = known.get(words)
        if len(words) < 2 or count is None or count < CW_PROBE_FLOOR:
            return ""
        share = self.cw_every_share(words, obs)
        if share is None or share > (CW_PROBE_SHARE_CAP if self.cw_capped(count) else CW_PROBE_SHARE):
            return ""
        word = self.cw_probe_word(words)
        if not word or (word,) in known or (form, word) in book["probed"]:
            return ""
        call, faults = amber_args_shape(dict(args, **{field: word}), self.zephyr_schemas.get(tool) or {})
        if faults or call.get(field) != word:
            return ""
        book["probes"] += 1
        book["probed"].add((form, word))
        before = sum(book["votes"].values())
        reply = self.pebble_env(tool, call)
        if reply is None:
            return ""
        seen = reply.get("observation")
        self.juniper_observe(tool, seen)
        book["probe_votes"] += sum(book["votes"].values()) - before
        if not self.cw_playbook():             # in a one-word store the model's own search of it should reach the store (paged on)
            self.yarrow_cache_read[tool + dump(call)] = (self.pebble_version, self.juniper_step, self.cedar_show(seen))
        rule = self.cw_rule()
        got = dict(book["forms"].get(form, [])).get((word,))
        self.raven_trace.append({"kind": "word_rule_probe", "query": args[field][:80], "word": word, "count": count,
                                 "word_count": got, "rule": rule})
        if not self.cw_playbook():
            return ""
        return ("\n[Curlew searched '%s' alone once (one step) to learn how this store joins words: %s listings against %d for the "
                "whole query, so a listing needs only ONE of a query's words to match.]" % (word, got, count))

    def lumen_page_auto(self, tool, args, obs):
        extra = ""
        try:
            extra = self.cw_probe(tool, args, obs)
        except Exception as exc:
            self.raven_trace.append({"kind": "soft_crash", "where": "bill probe", "error": f"{type(exc).__name__}: {exc}"[:200]})
        return super().lumen_page_auto(tool, args, obs) + extra

    # ---------------------------------------------------------------------------------------------------------- status
    def cw_value_words(self):
        """[(item, word)] of the plain values in force: per value its longest word of three letters or more that is no
        word of the item's name, no bare number and not a word that turns the value's sense."""
        out, seen = [], set()
        for number, need in self.sable_live():
            if ":" not in need or need in {t for _, t in self.indigo_refs}:
                continue
            value = need.split(":", 1)[1].lower()
            tokens = _CW_TOKEN.findall(value)
            if not tokens or set(tokens) & _CW_TURNS or re.search(r"\b(?:at most|at least|under|over|between|up to|less|more)\b", value):
                continue
            own = set(_CW_TOKEN.findall(str(self.items[number - 1].indigo_name or "").lower()))
            pool = [w for w in tokens if len(w) >= 3 and not w.isdigit() and w not in own]
            if pool:
                word = max(reversed(pool), key=len)
                if word not in seen:
                    seen.add(word)
                    out.append((number, word))
        return out

    def cw_status_line(self):
        if not self.cw_playbook() or self.sable_left() - self.umber_reserve() <= 10:
            return ""
        shown = (self.cw_book().get("shown") or {}).get("any")
        said = (" ('%s' matched %d listings, '%s' %d)" % shown) if shown else ""
        swept = self.__dict__.get("_cw_swept") or set()
        fresh = [(n, w) for n, w in self.cw_value_words() if w not in swept][:CW_HINT_WORDS]
        words = ", ".join("'%s' (item %d)" % (w, n) for n, w in fresh)
        done = ", ".join("'%s'" % w for w in sorted(swept))[:300]
        return ("[search rule] This store's keyword search matches listings holding ANY word of a query%s: every added word "
                "widens the result and buries the wanted listings among others. Search one distinctive value word alone, as "
                "listings write it, never adding the product noun; Curlew reads the further pages of a one-word search itself."
                % said + (" Value words: " + words + "." if words else "")
                + (" Already searched and read by Curlew: " + done + "." if done else ""))

    def umber_status(self):
        out = super().umber_status()
        try:
            line = self.cw_status_line()
        except Exception as exc:
            self.raven_trace.append({"kind": "soft_crash", "where": "bill status", "error": f"{type(exc).__name__}: {exc}"[:200]})
            line = ""
        return out + "\n" + line if line else out


# Wader: searching as the store's search works.
# 1. Word mode for the code's own searches. Big Ben's search template keeps the mode argument its earlier word searches used
#    most and recognises the word mode only by an option named with a whole word such as "text" or "search"; race 30's
#    options were "freetext" and "department", so its value searches went out as a department browse with the department
#    dropped (0 rows: 50 calls in 21 of Big Ben's 180 episodes; SPIRIT 65 in 23). An option whose name holds a word-search
#    stem anywhere (and no browse stem) now replaces a kept browse option when it is the only such option.
# 2. An any-word store that lists matches by listing id (Bill's rule and row order): its matches for a query are the
#    listings holding ANY of its words, lowest ids first, so a multi-word search returns the lowest ids holding one of the
#    words and the wanted listing is buried
#    (race 29: the agents that passed searched one word 57-81% of the time and read one search a task to its last page;
#    Big Ben 22%, 67 wrong declines). Here the value search after the interview becomes one-word sweeps of each item's
#    distinctive value words with their further pages read, the rows of the item's kind ranked by how many requirement
#    words they hold and the best unread ones opened; the model's one-word searches are read on automatically; and before a
#    decline the items with no opened listing of their kind get that sweep once. Sweeps spend at most half the steps left
#    beyond the order reserve (searches, pages and opens counted), and when the rule is still unknown after the interview
#    the probe runs first, so the base's value search and the sweep never both run. An any-word store that ranks rows by
#    words matched keeps Big Ben's searches.

CW_SWEEP_WORDS = 3            # value words swept alone per item
CW_SWEEP_PAGES = 6            # further pages read per one-word search
CW_SWEEP_TOTAL = 14           # further pages read by Wader in one episode
CW_SWEEP_STEPS = 16           # steps one sweep may spend (searches, pages, opens), at most half the free steps
CW_PAGE_TEXT = 6000           # characters of page text shown for the pages Wader read
CW_SWEEP_SPAN = 20            # a one-word search is read on only while its matches fill at most this many pages
CW_SWEEP_ROOM = 12            # steps beyond the order reserve kept free while sweeping
CW_SWEEP_CLOCK = 170          # seconds into the episode after which no page is read
CW_SWEEP_OPENS = 3            # unread rows opened per item after a sweep
CW_ROWS_NAMED = 8             # rows named per item in a sweep's summary
_CW_READS = re.compile(r"text|word|query|search|keyword|term|phrase", re.I)
_CW_BROWSE = re.compile(r"categor|browse|department|shelf|aisle|section|catalog", re.I)


class Wader:
    """Searches shaped by how the store's search works (see the notes above)."""

    # ------------------------------------------------------------------------------------------------- word mode
    def umber_template_search(self):
        plan = super().umber_template_search()
        try:
            return self.cw_word_mode(plan)
        except Exception as exc:
            self.raven_trace.append({"kind": "soft_crash", "where": "wader mode", "error": f"{type(exc).__name__}: {exc}"[:200]})
            return plan

    def cw_word_mode(self, plan):
        if not plan:
            return plan
        tool, kept, field = plan
        props = (self.zephyr_schemas.get(tool) or {}).get("properties") or {}
        swapped = dict(kept)
        if any(isinstance(v, str) and k != field and "enum" not in (props.get(k) or {}) and self.quill_like_shelf(v) for k, v in kept.items()):
            return plan                        # a category value is kept: the browse mode may need it
        for key, value in kept.items():
            options = (props.get(key) or {}).get("enum") if isinstance(props.get(key), dict) else None
            if key == field or not isinstance(options, list) or not isinstance(value, str):
                continue
            reading = [o for o in options if isinstance(o, str) and _CW_READS.search(o) and not _CW_BROWSE.search(o)]
            if len(reading) == 1 and value != reading[0] and _CW_BROWSE.search(value) and not _CW_READS.search(value):
                swapped[key] = reading[0]
        if swapped == kept:
            return plan
        said = self.__dict__.setdefault("_cw_mode_said", set())
        if dump(kept) not in said:
            said.add(dump(kept))
            self.raven_trace.append({"kind": "word_mode", "tool": tool, "was": kept, "now": swapped})
        return (tool, swapped, field)

    # ------------------------------------------------------------------------------------------------- page reading
    def cw_pages_room(self, read_here, budget=None):
        spent = self.__dict__.get("_cw_pages", 0)
        room = min(CW_SWEEP_PAGES - read_here, CW_SWEEP_TOTAL - spent, self.sable_left() - self.umber_reserve() - CW_SWEEP_ROOM)
        return room if budget is None else min(room, budget - read_here)

    def cw_read_on(self, tool, args, obs, budget=None):
        """Read the further pages of one search (a step a page) within the budgets; (row ids seen, page lines, next mark,
        page observations)."""
        ids = [i for i, _ in self.pebble_of_records(obs)]
        plan = self.delta_paging(tool, obs)
        if not plan:
            return ids, [], None, []
        total, shown, page_arg, nxt = plan
        if nxt is None or shown < 1 or total <= shown or total > CW_SWEEP_SPAN * shown:
            return ids, [], nxt, []
        lines, read, asked, pages = [], 0, set(), []
        held = self.__dict__.setdefault("_cw_obs", {})
        while nxt is not None and not self.kestrel_finished:
            mark = dump(nxt)
            if mark in asked:
                return ids, lines, None, pages
            asked.add(mark)
            call, faults = amber_args_shape(dict(args, **{page_arg: nxt}), self.zephyr_schemas.get(tool) or {})
            if faults:
                break
            key = tool + dump(call)
            kept = held.get(key)
            if kept and kept[0] == self.pebble_version:
                page = kept[1]                 # read before, nothing changed since: no step
            else:
                if self.cw_pages_room(read, budget) < 1 or self.pebble_rushed() or self.vale_clock() >= CW_SWEEP_CLOCK:
                    break
                reply = self.pebble_env(tool, call)
                if reply is None:
                    break
                read += 1
                self.__dict__["_cw_pages"] = self.__dict__.get("_cw_pages", 0) + 1
                page = reply.get("observation")
                self.juniper_observe(tool, page)
                held[key] = (self.pebble_version, page)
            pages.append(page)
            fresh = [i for i, _ in self.pebble_of_records(page) if i not in ids]
            ids += fresh
            shown_text = self.cedar_show(page)
            self.yarrow_cache_read[tool + dump(call)] = (self.pebble_version, self.juniper_step, shown_text)
            lines.append(str(page_arg) + "=" + mark + ": " + shown_text)
            if not fresh:
                return ids, lines, None, pages
            after = self.delta_paging(tool, page)
            nxt = after[3] if after else None
        return ids, lines, nxt, pages

    # ------------------------------------------------------------------------------------------------- ranking rows
    def cw_item_words(self, number):
        """Words of item `number`'s plain requirement values in force (three letters or more, numbers kept)."""
        words = set()
        refs = {t for _, t in self.indigo_refs}
        for n, need in self.sable_live():
            if n == number and ":" in need and need not in refs:
                words |= {w for w in re.findall(r"[a-z0-9]+", willow_words(need.split(":", 1)[1])) if len(w) >= 3 or w.isdigit()}
        return words

    def cw_of_item(self, number, ident):
        """Is a row of item `number`'s kind: its category label is the item's, or its text holds every word of the name."""
        label = self.thorn_of_label(ident)
        if label and self.ember_owns(number, label):
            return True
        noun = {w for w in re.findall(r"[a-z0-9]+", willow_words(self.items[number - 1].indigo_name or "")) if len(w) >= 3}
        text = set(re.findall(r"[a-z0-9]+", willow_words(dump(list((self.fjord_rows.get(ident) or {}).values())))))
        return bool(noun) and noun <= text

    def cw_rank(self, number, ids):
        """Buyable rows of item `number`'s kind among `ids`, those holding the most of its requirement words first."""
        want = self.cw_item_words(number)
        scored = []
        for pos, ident in enumerate(dict.fromkeys(ids)):
            if not self.onyx_buyable(ident) or not self.cw_of_item(number, ident):
                continue
            text = set(re.findall(r"[a-z0-9]+", willow_words(dump(list((self.fjord_rows.get(ident) or {}).values())))))
            scored.append((-len(want & text), pos, ident))
        return [i for _, _, i in sorted(scored)]

    def cw_priced(self, ids):
        out = []
        for ident in ids:
            price = self.lumen_price(ident)
            out.append(ident + (" (" + umber_gnum(price) + ")" if price is not None else ""))
        return ", ".join(out)

    # ------------------------------------------------------------------------------------------------- sweeps
    def cw_sweep_words(self, number):
        """Item `number`'s distinctive value words, the shopper's answers first (Bill's choice of word per value)."""
        told = {need for need in self.items[number - 1].heron_told}
        mine = [w for n, w in self.cw_value_words() if n == number]
        first = [w for w in mine if any(w in willow_words(t) for t in told)]
        return list(dict.fromkeys(first + mine))[:CW_SWEEP_WORDS]

    def cw_sweep(self, numbers, why):
        """One-word sweeps of the items' value words in an any-word store; a summary for the model, or ''."""
        plan = self.fjord_template_value()
        if not plan or not self.cw_playbook():
            return ""
        tool, base, field = plan
        swept = self.__dict__.setdefault("_cw_swept", set())
        lines = []
        start = self.juniper_step
        budget = min(CW_SWEEP_STEPS, max(0, (self.sable_left() - self.umber_reserve() - CW_SWEEP_ROOM) // 2))

        def spent():
            return self.juniper_step - start

        for number in numbers:
            if not 1 <= number <= len(self.items):
                continue
            seen = []
            for word in self.cw_sweep_words(number):
                if word in swept or spent() >= budget or self.kestrel_finished or self.pebble_rushed() \
                        or self.vale_clock() >= CW_SWEEP_CLOCK:
                    continue
                call, faults = amber_args_shape(dict(base, **{field: word}), self.zephyr_schemas.get(tool) or {})
                if faults:
                    break
                swept.add(word)
                reply = self.pebble_env(tool, call)
                if reply is None:
                    break
                first = reply.get("observation")
                self.juniper_observe(tool, first)
                self.__dict__.setdefault("_cw_obs", {})[tool + dump(call)] = (self.pebble_version, first)
                ids, pages, more, _obs = self.cw_read_on(tool, call, first, budget - spent())
                seen += ids
                lines.append("'%s': %d rows read%s" % (word, len(ids), "" if more is None else " (more pages remain)"))
            ranked = self.cw_rank(number, seen)
            if not ranked:
                continue
            room = max(0, min(CW_SWEEP_OPENS, budget - spent()))
            unread = [i for i in ranked if i not in self.indigo_full][:room]
            opened = self.grove_facts_fill(unread, self.umber_reserve() + 6) if unread else []
            lines.append("item %d (%s): rows of its kind, most requirement words first: %s%s" % (
                number, self.items[number - 1].indigo_name, self.cw_priced(ranked[:CW_ROWS_NAMED]),
                ("; opened now: " + " | ".join(opened))[:2400] if opened else ""))
        if not lines:
            return ""
        self.raven_trace.append({"kind": "word_sweep", "why": why, "lines": len(lines)})
        return ("[Curlew searched the required values one word at a time, as this store matches any word of a query, and read "
                "their further pages]\n" + "\n".join(lines))

    def nectar_search_value(self, items):
        try:
            last = self.__dict__.get("_cw_last_code")
            if self.cw_rule() is None and last:
                self.cw_probe(*last)           # settle the rule first: the base's value search and a sweep never both run
            if self.cw_playbook():
                out = self.cw_sweep(items, "values")
                if out:
                    return out
        except Exception as exc:
            self.raven_trace.append({"kind": "soft_crash", "where": "wader values", "error": f"{type(exc).__name__}: {exc}"[:200]})
        return super().nectar_search_value(items)

    def pebble_env(self, tool, args):
        data = super().pebble_env(tool, args)
        try:
            if isinstance(data, dict) and isinstance(args, dict) and self.cw_field(tool, args) and not self.cw_later(tool, args):
                self.__dict__["_cw_last_code"] = (tool, dict(args), data.get("observation"))
        except Exception as exc:
            self.raven_trace.append({"kind": "soft_crash", "where": "wader last", "error": f"{type(exc).__name__}: {exc}"[:200]})
        return data

    # ------------------------------------------------------------------------------------------------- the model's searches
    def lumen_page_auto(self, tool, args, obs):
        try:
            text = self.cw_after_search(tool, args, obs)
        except Exception as exc:
            self.raven_trace.append({"kind": "soft_crash", "where": "wader pages", "error": f"{type(exc).__name__}: {exc}"[:200]})
            text = None
        if text is not None:
            return text
        return super().lumen_page_auto(tool, args, obs)

    def cw_after_search(self, tool, args, obs):
        """In an any-word store: further pages of the model's one-word search read here (None: the base's paging applies)."""
        if not self.cw_playbook() or self.kestrel_finished:
            return None
        field = self.cw_field(tool, args)
        if not field or self.cw_later(tool, args):
            return None
        words = cw_words(args[field])
        if len(words) >= 2:
            said = self.__dict__.setdefault("_cw_multi_said", set())
            if words in said or len(said) >= 4:
                return None
            said.add(words)
            self.cedar_paged = []
            hint = ", ".join("'%s'" % w for _, w in self.cw_value_words()[:CW_HINT_WORDS])
            return ("\n[Curlew] This store matches listings holding ANY word of a query, so each added word widened this result. "
                    "Search one requirement value's most distinctive word alone instead" + (": " + hint + "." if hint else "."))
        ids, pages, more, read = self.cw_read_on(tool, args, obs)
        if not pages:
            return None
        self.cedar_paged = list(read)
        text = "\n[Curlew read the further pages of this one-word search itself, one step a page]\n" + "\n".join(pages)
        if len(text) > CW_PAGE_TEXT:
            text = text[:CW_PAGE_TEXT] + ("\n[Curlew: page text cut here; the pages are cached, so asking for one of them again "
                                          "costs no step]")
        named = []
        for number in range(1, len(self.items) + 1):
            ranked = self.cw_rank(number, ids)
            if ranked:
                named.append("item %d: %s" % (number, self.cw_priced(ranked[:CW_ROWS_NAMED])))
        if named:
            text += "\n[Curlew] Rows of each item's kind read here, most requirement words first: " + "; ".join(named)
        if more is not None:
            text += "\n[Curlew] Further pages remain; page on, or search a rarer value word."
        return text

    # ------------------------------------------------------------------------------------------------- before a decline
    def maple_trail_decline(self):
        held = super().maple_trail_decline()
        if held:
            return held
        try:
            if not self.cw_playbook() or self.__dict__.get("_cw_decline_swept"):
                return held
            bare = [n for n in range(1, len(self.items) + 1)
                    if not any(self.onyx_buyable(i) and self.cw_of_item(n, i) for i in list(self.indigo_full))]
            if not bare:
                return held
            self.__dict__["_cw_decline_swept"] = True
            out = self.cw_sweep(bare, "decline")
            if not out:
                return held
            return (out + "\nOpen what could fit, cart the best fit of each item at the requested quantity (respect the pick rule) and "
                    "order; decline only if every listing of some item plainly breaks a requirement (say which).")
        except Exception as exc:
            self.raven_trace.append({"kind": "soft_crash", "where": "wader decline", "error": f"{type(exc).__name__}: {exc}"[:200]})
            return held


# Ebb: a price that moves reopens the search for something cheaper.
# Big Ben's note reader re-arms its cheaper-listing search (wider hold, cheaper marks) after a budget change, a dropped
# requirement or a sell-out, but not after a price move: race 30 lost not_the_best_option orders to it (a price rose on
# the listing just carted and the order went out at the new price while another opened fit was cheaper; a Big Ben clone
# that swapped passed). Here a note that moves a price re-arms the same search, and so does a silent rise: a carted line
# whose price, as the store now shows it (read after each observation is absorbed), is above the price it had when it was
# carted. The model is told which line, from what to what, when the pick is the cheapest or the cart now breaks the
# budget; a line that left the cart is forgotten, so a later re-add starts from its price then.

CW_RISE = 1.0001                       # a price counts as risen above this ratio to its carted price


class Ebb:
    """Price moves re-arm the cheaper search (see the notes above)."""

    def cw_rearm(self, why):
        if self.willow_pick() != "cheapest":
            return False
        self.willow_held_wider = False
        self.delta_marks_cheaper = set()
        self.raven_trace.append({"kind": "cheaper_rearmed", "why": why})
        return True

    def amber_note_read(self, cedar_lines):
        out = super().amber_note_read(cedar_lines)
        try:
            if "a price moved" in str(out or ""):
                self.cw_rearm("price note")
        except Exception as exc:
            self.raven_trace.append({"kind": "soft_crash", "where": "ebb note", "error": f"{type(exc).__name__}: {exc}"[:200]})
        return out

    def nectar_absorb(self, onyx_obs):
        out = super().nectar_absorb(onyx_obs)
        try:
            self.cw_price_watch()
        except Exception as exc:
            self.raven_trace.append({"kind": "soft_crash", "where": "ebb watch", "error": f"{type(exc).__name__}: {exc}"[:200]})
        return out

    def cw_over_budget(self):
        """Does the cart break the budget (per line when the budget is per item; never when every price is over ten times
        the budget, which reads as a budget in another unit, as the base's own checks treat it)?"""
        budget = self.lumen_budget
        if not thorn_num_is(budget) or budget <= 0:
            return False
        lines = []
        for ident, units in self.delta_lines_cart.items():
            price = self.lumen_price(ident)
            if price is None or not thorn_num_is(units):
                return False
            lines.append((price, units))
        if not lines or all(price > 10 * budget for price, _ in lines):
            return False
        if isinstance(self.fjord_brief, dict) and self.fjord_brief.get("budget_scope") == "each":
            return any(price > budget + 1e-9 for price, _ in lines)
        return sum(price * units for price, units in lines) > budget + 1e-9

    def cw_price_watch(self):
        """Compare each carted line's price now with its price when carted; a rise is told once and re-arms the search."""
        lines = self.delta_lines_cart
        carted = self.__dict__.setdefault("_cw_carted", {})
        for gone in [i for i in carted if i not in lines]:
            del carted[gone]                   # left the cart: a later re-add starts from its price then
        if not lines:
            return
        for ident in list(lines):
            now = self.lumen_price(ident)
            if now is None:
                continue
            was = carted.get(ident)
            if was is None:
                carted[ident] = now
                continue
            if now > was * CW_RISE:
                carted[ident] = now
                rearmed = self.cw_rearm("silent rise")
                if not rearmed and not self.cw_over_budget():
                    continue
                self.delta_queued.append("[Curlew] The price of the carted listing %s is now %s, up from %s when it was carted. "
                                         "Weigh it again against the other opened listings that fit: for a cheapest pick, put "
                                         "a now cheaper fitting listing in its place, and keep the total within the budget."
                                         % (ident, umber_gnum(now), umber_gnum(was)))


# Roost: one product per message.
# Big Ben opens a basket of three or more products, when two messages are free, with one message naming two products
# (six properties each), and on its last message joins a second product's property to the lead product's list. Shoppers
# that answer one subject per message turned the two-product opener back 80 times in 80 (race 25); a shopper that answers
# lists answered only the FIRST product of such a message (race 30: the reveal concerned the first product 45 times, the
# second once) and the join revealed 2 needs in 44. Both are turned off: every message asks about one product, with Big
# Ben's own widths and order.


class Roost:
    """No two-product messages (see the notes above)."""

    def amber_groups_ask(self, kestrel_free):
        return []

    def vale_last_join(self, heron_told):
        return []


# Ration: model spend by basket size.
# Big Ben ran $4.30-5.08 per 90-task race run, 5 of 12 runs at $5.00 or more (the miner key's cap: an exhausted key stops
# every episode still running). Orders of three or more products passed 2-5% of the time for every agent in race 30 (44
# of its 90 tasks), so they get tighter gates on the heavy model and on the director's loop; two-product orders a little
# tighter; one-product orders keep Big Ben's gates.

CW_ALLOWANCE = ((1, 0.055, 0.078), (2, 0.053, 0.075), (3, 0.044, 0.063))   # (products from, soft gate, hard gate)


class Ration:
    """Spend gates by basket size (see the notes above)."""

    def cw_allowance(self):
        """(soft, hard) for this episode's basket."""
        size = max(1, len(self.items))
        soft, hard = AMBER_SOFT, RAVEN_HARD
        for least, s, h in CW_ALLOWANCE:
            if size >= least:
                soft, hard = s, h
        return soft, hard

    def heron_judges(self, lumen_limit=AMBER_SOFT):
        soft, hard = self.cw_allowance()
        if soft >= AMBER_SOFT and hard >= RAVEN_HARD:
            return super().heron_judges(lumen_limit)
        gate = hard if lumen_limit >= RAVEN_HARD else min(soft, lumen_limit - (AMBER_SOFT - soft))
        if self.lumen_spend <= gate and self.lumen_spend + YARROW_ROOM_HEAVY <= hard:
            return [BIRCH_HEAVY, THORN_LIGHT]
        if self.lumen_spend <= hard:
            return [THORN_LIGHT]
        return []

    def sable_loop_work(self, thorn_cap, sable_cap_spend):
        soft, hard = self.cw_allowance()
        return super().sable_loop_work(thorn_cap, sable_cap_spend - max(0.0, RAVEN_HARD - hard))


# Spoor: a pointer that wants a value nothing like another listing's says "unlike".
# Race-30 shoppers pointed at other listings as "socket must match nowt like the one pointed to (or stated) on the page of
# the wardrobe organisers carried by <seller> with ..." (112 reveals on 3 tasks); Big Ben's pointer patterns and prompts
# know "unlike", "other than" and "same as" (the dialect word itself is left to the model: a word taken from a world's
# replies is suite vocabulary). A value read off another listing (it names a page, a listing pointed to or a
# seller) has "nothing like", "not like", "different from" or "dissimilar to" before a determiner rewritten
# "unlike", unless the clause denies it ("not different from", "no different to" mean the same), in the brief's
# requirements, pointer list and lookups, and in every need a reply gives.

_CW_SPOOR_LEAD = frozenset(("nothing", "naught", "nought", "not"))
_CW_SPOOR_DET = frozenset(("the", "a", "an", "that", "this", "those", "one", "any", "its", "what", "whatever", "it"))
_CW_SPOOR_DENY = frozenset(("not", "no", "never", "hardly", "cannot"))
_CW_SPOOR_VERB = frozenset(("do", "does", "did", "would", "could", "should", "might", "may"))
_CW_SPOOR_OTHER = re.compile(r"\b(?:pointed|page|listing|carried|sold|sells|offered|stocked|listed)\b", re.I)


def cw_unlike(value):
    """`value` with each nothing-like phrase before a determiner written "unlike" (see the notes above)."""
    words = str(value).split(" ")
    out, i = [], 0
    while i < len(words):
        low = [w.lower().strip(",;.") for w in words[i:i + 5]]
        span = 0
        if low and low[0] in _CW_SPOOR_LEAD:
            if len(low) > 1 and low[1] == "like":
                span = 2
            elif len(low) > 3 and low[1:3] == ["at", "all"] and low[3] == "like":
                span = 4
        elif len(low) > 1 and ((low[0] == "different" and low[1] in ("from", "to", "than")) or (low[0] == "dissimilar" and low[1] == "to")):
            span = 2
        nxt = low[span] if span and len(low) > span else ""
        clause = re.split(r"[,;.:!?]", " ".join(out).lower())[-1].split()
        denied = any(w in _CW_SPOOR_DENY or w.endswith("n't") or w.endswith("n’t") for w in clause[-4:])
        verb = low[:1] == ["not"] and clause[-1:] and clause[-1] in _CW_SPOOR_VERB
        if span and nxt in _CW_SPOOR_DET and not denied and not verb:
            out.append("unlike")
            i += span
            continue
        out.append(words[i])
        i += 1
    return " ".join(out)


class Spoor:
    """Nothing-like pointers read "unlike" (see the notes above)."""

    def cw_plain_need(self, need):
        prop, colon, value = str(need or "").partition(":")
        if not colon or not _CW_SPOOR_OTHER.search(value):
            return need
        return prop + colon + cw_unlike(value)

    def ember_brief_read(self):
        super().ember_brief_read()
        try:
            moved = {}
            for item in self.items:
                new = [self.cw_plain_need(m) for m in item.raven_musts]
                moved.update({a: b for a, b in zip(item.raven_musts, new) if a != b})
                item.raven_musts = new
            if moved:
                self.indigo_refs = [(n, moved.get(t, t)) for n, t in self.indigo_refs]
                self.raven_lookups = [moved.get(t, t) for t in self.raven_lookups]
                self.raven_trace.append({"kind": "unlike_wording", "musts": [b[:80] for b in moved.values()]})
        except Exception as exc:
            self.raven_trace.append({"kind": "soft_crash", "where": "spoor brief", "error": f"{type(exc).__name__}: {exc}"[:200]})

    def birch_reading_fold(self, reading, heron_told):
        try:
            for entry in grove_listify((reading or {}).get("needs") if isinstance(reading, dict) else None):
                if isinstance(entry, dict) and isinstance(entry.get("need"), str):
                    plain = self.cw_plain_need(entry["need"])
                    if plain != entry["need"]:
                        self.raven_trace.append({"kind": "unlike_wording", "need": plain[:80]})
                        entry["need"] = plain
        except Exception as exc:
            self.raven_trace.append({"kind": "soft_crash", "where": "spoor reply", "error": f"{type(exc).__name__}: {exc}"[:200]})
        return super().birch_reading_fold(reading, heron_told)


# Dip: how many listings one comparison call may carry, from what the store's tool says and what the store does.
# Big Ben sizes its comparison calls by the schema's maxItems whenever the schema has one and keeps that size after the
# store has answered it with nothing. In race 34 the schema allowed 10 ids while the store answered at most 5 (the tool's
# own words gave the 5), in race 35 8 against 4, in race 28 8 against 4: every larger call came back empty ({} or a size
# error), and after each empty answer the base retried 2 ids (its floor) and sent the schema's size again next time.
# Curlew v1 lost 755 calls that way in 159 of its 180 race-34 episodes (4.0 an episode before the first question: 13.6
# steps to its first question against Markkefir's 8.4, 10 listings read in full before it against 17), 180 calls in 120
# race-35 episodes; Big Ben 1,209 in 150 race-28 episodes (cmpx.py in the build notes). Markkefir, which sized its calls
# by the tool's words, sent 0 such calls in both races.
# Here a call carries at most the smallest of: the schema's maxItems; a cap the comparison tool's own words state ("up
# to 5 listings", "at most 4 ids", "no more than 3 items", "5 or fewer", "1-5 ids"), dropped when a larger call has been
# answered or one that came back empty at or below it; and, below the smallest size that came back empty, half of a
# size over 5 or one less than a smaller one (never under the largest size answered nor under 2). Every comparison call
# teaches (the code's own and the model's, the base's retries included): records back raise the largest size answered,
# nothing back lowers the smallest empty size, but only when every id sent was a listing seen in this episode (an unknown
# id empties some stores' answers too). The model's own comparison calls are cut to the size as soon as any bound is
# known, not only after a failure; ids already shown in full do not count against the size (the base leaves them out
# and says so). The base's retry after an empty widening call uses the size, not 2. Without a schema bound, a stated cap
# and a failure the size is Big Ben's own (4, or the largest answered).

CW_CMP_FLOOR = 2                  # the halving never goes below this many ids
CW_CMP_DEFAULT = 4                # the base's size while nothing bounds it
CW_CMP_TOP = 20                   # stated caps above this are not read as caps
CW_CMP_HALVE = 5                  # above this size an empty answer halves the size, at or below it steps down by one
_CW_CMP_THING = r"(?:\w+[\s-]+)?(?:listings?|items?|products?|offers?|ids?|identifiers?|refs?|references?|entries|records?)\b"
_CW_CMP_SAID = re.compile(
    r"\b(?:up\s+to|at\s+most|no\s+more\s+than|not\s+more\s+than|maximum(?:\s+of)?|max\.?|a\s+limit\s+of|limited\s+to|capped\s+at)\s+(\d{1,2})\s+" + _CW_CMP_THING
    + r"|\b(\d{1,2})\s+" + _CW_CMP_THING + r"\s*(?:or\s+fewer|or\s+less|at\s+most|max(?:imum)?)\b"
    + r"|\b(?:between\s+)?[12]\s*(?:-|to|and|–)\s*(\d{1,2})\s+" + _CW_CMP_THING
    + r"|\((?:max(?:imum)?|at\s+most|up\s+to)\.?\s*:?\s*(\d{1,2})\)", re.I)


def cw_cmp_caps(text):
    """The comparison sizes a tool text states as a cap (each between 2 and CW_CMP_TOP)."""
    caps = []
    for match in _CW_CMP_SAID.finditer(str(text or "")):
        size = next((int(g) for g in match.groups() if g), 0)
        if 2 <= size <= CW_CMP_TOP:
            caps.append(size)
    return caps


class Dip:
    """Comparison size from the tool's words and the store's answers (see the notes above)."""

    def cw_cmp_said(self):
        """The cap the comparison tool's description (or its id list's) states, 0 when none; cached per tool and list."""
        tool, field = self.willow_roles.get("compare"), self.grove_target_cmp()
        key = (tool, field)
        seen = self.__dict__.get("_cw_cmp_said")
        if seen is not None and seen[0] == key:
            return seen[1]
        texts = [self.umber_descs.get(tool) or ""] if tool else []
        schema = self.zephyr_schemas.get(tool) if tool else None
        props = schema.get("properties") if isinstance(schema, dict) and isinstance(schema.get("properties"), dict) else {}
        prop = props.get(field) if field else None
        if isinstance(prop, dict):
            texts.append(str(prop.get("description") or ""))
            if isinstance(prop.get("items"), dict):
                texts.append(str(prop["items"].get("description") or ""))
        caps = [c for t in texts for c in cw_cmp_caps(t)]
        said = min(caps) if caps else 0
        self.__dict__["_cw_cmp_said"] = (key, said)
        if said:
            self.raven_trace.append({"kind": "compare_cap_said", "cap": said})
        return said

    def cw_cmp_schema_max(self):
        field = self.grove_target_cmp()
        if not field:
            return None
        top = self.zephyr_schemas[self.willow_roles["compare"]]["properties"][field].get("maxItems")
        return top if isinstance(top, int) and not isinstance(top, bool) and top >= 1 else None

    def cw_cmp_bounds(self):
        """The bounds known now: (schema maxItems or None, stated cap or 0, smallest size answered empty or 0)."""
        good, bad = self.pebble_good_cmp or 0, self.birch_bad_cmp or 0
        said = self.cw_cmp_said()
        if said and (good > said or (bad and bad <= said)):
            said = 0                            # the store disproved the words: they were not its cap
        return self.cw_cmp_schema_max(), said, bad

    def vale_room_cmp(self):
        try:
            if not self.grove_target_cmp():
                return super().vale_room_cmp()
            top, said, bad = self.cw_cmp_bounds()
            good = self.pebble_good_cmp or 0
            bounds = [b for b in (top, said) if b]
            if bad:
                step = bad // 2 if bad > CW_CMP_HALVE else bad - 1
                bounds.append(max(CW_CMP_FLOOR, min(bad - 1, max(good, step))))
            if not bounds:
                return max(CW_CMP_DEFAULT, good)
            return max(1, min(bounds))
        except Exception as exc:
            self.raven_trace.append({"kind": "soft_crash", "where": "dip room", "error": f"{type(exc).__name__}: {exc}"[:200]})
            return super().vale_room_cmp()

    def cw_cmp_bounded(self):
        """Whether any bound on the comparison size is known (the model's calls are cut to the size only then)."""
        try:
            top, said, bad = self.cw_cmp_bounds()
            return bool(top or said or bad)
        except Exception:
            return bool(self.birch_bad_cmp)

    def pebble_env(self, tool, args):
        data = super().pebble_env(tool, args)
        try:
            field = self.grove_target_cmp() if tool and tool == self.willow_roles.get("compare") else None
            ids = args.get(field) if field and isinstance(args, dict) else None
            if isinstance(ids, list) and len(ids) >= 2 and isinstance(data, dict) and \
                    all(isinstance(i, str) and i in self.fjord_rows for i in ids):
                obs = data.get("observation")
                got = self.pebble_of_records(obs)
                if got:
                    self.pebble_good_cmp = max(self.pebble_good_cmp or 0, len(got))
                elif not any(i in dump(obs) for i in ids):
                    self.birch_bad_cmp = min(self.birch_bad_cmp or 999, len(ids))    # nothing of them came back
        except Exception as exc:
            self.raven_trace.append({"kind": "soft_crash", "where": "dip learn", "error": f"{type(exc).__name__}: {exc}"[:200]})
        return data

    def cw_cmp_shown(self, ident):
        tool = self.willow_roles.get("compare")
        return isinstance(ident, str) and bool(tool) and self.heron_already_shown(tool, ident)

    def cw_cmp_over(self, ids):
        """Does a model comparison call hold more listings not yet shown in full than one call may carry?"""
        try:
            return sum(1 for i in ids if not self.cw_cmp_shown(i)) > self.vale_room_cmp()
        except Exception:
            return len(ids) > self.vale_room_cmp()

    def cw_cmp_split(self, ids, room):
        """(ids sent, ids held back): the first `room` listings not yet shown, plus the shown ones (which the base then
        leaves out and names)."""
        keep, rest, fresh = [], [], 0
        for ident in ids:
            if self.cw_cmp_shown(ident):
                keep.append(ident)
            elif fresh < room:
                keep.append(ident)
                fresh += 1
            else:
                rest.append(ident)
        return keep, rest

    def cw_cmp_empty(self, ids):
        """A model comparison call of these ids came back empty: learn its size when every id is a listing seen here,
        and return the line for the model."""
        try:
            known = bool(ids) and all(isinstance(i, str) and i in self.fjord_rows for i in ids)
            if known:
                self.birch_bad_cmp = min(self.birch_bad_cmp or 999, len(ids))
            room = self.vale_room_cmp()
            line = "[Curlew] The comparison came back empty for %d listings." % len(ids)
            if known and room < len(ids):
                line += " Send no more than %d per call." % room
            elif not known:
                line += " Some of those ids are not listings seen in this store's answers; compare ids copied from them."
            return line
        except Exception as exc:
            self.raven_trace.append({"kind": "soft_crash", "where": "dip empty", "error": f"{type(exc).__name__}: {exc}"[:200]})
            self.birch_bad_cmp = min(self.birch_bad_cmp or 999, len(ids))
            return "[Curlew] The comparison came back empty for %d listings. Send no more than %d per call." % (len(ids), self.vale_room_cmp())

    def cw_cmp_retry(self, sent):
        """Ids for the base's retry after a widening comparison of `sent` ids added no listing: the size now, at least 2."""
        try:
            return max(CW_CMP_FLOOR, min(sent - 1, self.vale_room_cmp()))
        except Exception:
            return CW_CMP_FLOOR


# Rill: no glue word goes to the store as a search word.
# Big Ben opens with a search of an item's name, keeping a long name's last two words: "christmas decoration & models"
# searched "& models" (race 34: 200 rows of hubcaps and car cameras), "mattress pads and pillows" "and pillows" and "bras,
# camisoles & slips" "& slips" (race 35, a store that reads only a query's first two words); value searches cut after a
# few words end on a glue word ("animal print sweaters &"). Glue words were search words in every Big Ben-line race log
# (races 27-35: 6-118 episodes a race; 451 calls in 108 of Curlew v1's 180 race-35 episodes, 420 of them before its
# first question): an any-word store matches them everywhere, an every-word store demands a word the listing need not
# carry, a store that reads only the first words gives them a place. Here the opening keeps the last two words of a long
# name that are not glue, and every search text sent to the store's word field (Curlew's own and the model's) loses its
# glue tokens - marks without a letter or digit ("&", "+", "/", "-", ",") and the words "and", "or", "nor", "with", "the"
# - as long as a word remains. Negations ("no", "not", "without", "free") stay: they carry meaning.

_CW_GLUE_WORDS = frozenset(("and", "or", "nor", "with", "the"))
_CW_HAS_WORD = re.compile(r"[^\W_]", re.UNICODE)


def cw_is_glue(token):
    """A query token that is a joining mark or a joining word."""
    bare = str(token).strip(".,;:!?\"'()[]{}").lower()
    return not _CW_HAS_WORD.search(bare) or bare in _CW_GLUE_WORDS


def cw_unglued(text):
    """The text without its glue tokens, or the text itself when nothing else would remain or nothing is glue."""
    tokens = str(text).split()
    kept = [t for t in tokens if not cw_is_glue(t)]
    if not kept or len(kept) == len(tokens):
        return text
    return " ".join(kept)


def cw_name_noun(name):
    """The noun phrase an opening search uses for an item: a name of up to three words whole, else its last two words
    that are not glue."""
    words = str(name).split()
    if len(words) <= 3:
        return name
    content = [w for w in words if not cw_is_glue(w)]
    return " ".join(content[-2:]) if content else " ".join(words[-2:])


class Rill:
    """Glue tokens never searched (see the notes above)."""

    def cw_unglue_plan(self, tool, args, record):
        """(word field, clean text) for a call that would send glue tokens, else None. A first page in the code's own
        word-search form is cleaned (and, with `record`, its raw text noted); a later page only when its first page was,
        so a page token always travels with the text it was issued for."""
        if not isinstance(args, dict):
            return None
        field = self.cw_field(tool, args)
        text = args.get(field) if field else None
        if not isinstance(text, str) or len(text.split()) < 2:
            return None
        prop = ((self.zephyr_schemas.get(tool) or {}).get("properties") or {}).get(field)
        if isinstance(prop, dict) and "enum" in prop:
            return None
        clean = cw_unglued(text)
        if clean == text:
            return None
        seen = self.__dict__.setdefault("_cw_unglued", {})
        if self.cw_later(tool, args):
            return (field, clean) if seen.get(text) == clean else None
        if record:
            seen[text] = clean
        return field, clean

    def cw_unglue(self, tool, args, record=True):
        """The arguments as they go to the store (a cleaned copy, or the same dict when nothing changes)."""
        try:
            plan = self.cw_unglue_plan(tool, args, record)
        except Exception as exc:
            self.raven_trace.append({"kind": "soft_crash", "where": "rill plan", "error": f"{type(exc).__name__}: {exc}"[:200]})
            plan = None
        if not plan:
            return args
        out = dict(args)
        out[plan[0]] = plan[1]
        return out

    def pebble_env(self, tool, args):
        out = self.cw_unglue(tool, args)
        if out is not args:
            field = next(k for k in out if out[k] != args.get(k))
            self.raven_trace.append({"kind": "unglued", "sent": out[field], "was": str(args.get(field))[:120]})
            args[field] = out[field]           # in place: the caller's bookkeeping sees what was sent
        return super().pebble_env(tool, args)

    def sable_mark_call(self, pebble_tool, args):
        # a call's mark describes what goes to the store, so a raw text and its cleaned form share remembered results
        return super().sable_mark_call(pebble_tool, self.cw_unglue(pebble_tool, args, False))

    def thorn_first_page(self, pebble_tool, args):
        # the model's searches are cleaned before the dispatcher marks them (repeat checks, read cache)
        pebble_tool, args, note = super().thorn_first_page(pebble_tool, args)
        return pebble_tool, self.cw_unglue(pebble_tool, args), note


# Eddy: notes that ride on the shopper's reply are read like notes on any other call.
# The store's notes (a dropped requirement, a new budget, a sell-out) ride on any call as a list of texts beside the
# observation; on a message the observation is the reply ({"buro": [note], "temu": reply} in race 35, {"repo": reply,
# "sava": [note]} in race 34). Big Ben reads such notes on every call the model makes and on its own store calls, but its
# own messages (the whole interview) only keep the reply's words: a note there reached the reply reader inside the answer
# and never the note reader, so the requirement it dropped stayed. Race 35 t-8bb3cd7606: "Drop size class, no harm done"
# rode on Curlew's second question in both runs; the item kept its size class, nothing fitted and both runs declined
# (Markkefir, which reads such notes, passed 2 of 2). Notes rode on replies to Curlew's messages in 5 race-34 and 7
# race-35 episodes (relaxations 10, budgets 2). Here, for Curlew's own messages, the string lists beside a reply text go
# to the note reader (once each, as everywhere) and its reading is queued for the director as a note on another call
# is; the reply reader still gets the reply's words as before (so a note it acts on, such as an added requirement
# before a late checkout, still holds the order, and a note the note reader cannot read is not lost). A reply without
# such a list is untouched.

CW_NOTE_WORDS = 3                 # a text needs this many words to be read as a note


def cw_reply_parts(obs):
    """(reply texts, note texts) of a message observation that holds both a reply text and string lists beside it."""
    if not isinstance(obs, dict) or "error" in obs:
        return [], []
    replies, notes = [], []
    for value in obs.values():
        if isinstance(value, str) and len(value.split()) >= 2:
            replies.append(value)
        elif isinstance(value, list) and value and all(isinstance(x, str) for x in value):
            notes += [x for x in value if len(x.split()) >= CW_NOTE_WORDS]
    if not replies or not notes:
        return replies, []
    return replies, notes


class Eddy:
    """Notes beside the shopper's reply are read (see the notes above)."""

    def vale_send(self, juniper_triples, umber_floor=6):
        was = self.__dict__.get("_cw_sending", False)
        self.__dict__["_cw_sending"] = True
        try:
            return super().vale_send(juniper_triples, umber_floor)
        finally:
            self.__dict__["_cw_sending"] = was

    def pebble_env(self, tool, args):
        data = super().pebble_env(tool, args)
        try:
            if self.__dict__.get("_cw_sending") and tool == self.willow_roles.get("ask") and isinstance(data, dict):
                _, notes = cw_reply_parts(data.get("observation"))
                fresh = [n for n in notes if n not in self.vale_heard]
                if fresh:
                    flags = (self.maple_sold_note, self.ember_named_note)
                    try:
                        read = self.amber_note_read(fresh)
                    finally:
                        self.maple_sold_note, self.ember_named_note = flags
                    self.raven_trace.append({"kind": "reply_note", "notes": [n[:120] for n in fresh], "read": str(read or "")[:200]})
                    if read:
                        self.delta_queued.append("(seen beside the shopper's reply) " + read)
        except Exception as exc:
            self.raven_trace.append({"kind": "soft_crash", "where": "eddy note", "error": f"{type(exc).__name__}: {exc}"[:200]})
        return data


# Curlew helper rewrites, group A: module functions of the base under their own names and signatures, with the same
# results; the private helpers they share carry the _cwa_ prefix.






























































































# Curlew helper rewrites, group B: module functions of the base re-expressed with their own decomposition. Each keeps the
# name, signature and observable behaviour of the base function it replaces (return values and their types, exceptions,
# argument state, identity of returned inputs); the differential test next to this file (test_cw_group_b.py) holds them
# to that. New helpers carry the _cwb_ prefix. The file relies on the base module's imports and constants.


# ---------------------------------------------------------------------------------------------------- word forms












# ---------------------------------------------------------------------------------------------------- plain values




# ---------------------------------------------------------------------------------------------------- nested values




















# ---------------------------------------------------------------------------------------------------- attribute lists










# ---------------------------------------------------------------------------------------------------- text blocks






















# ---------------------------------------------------------------------------------------------------- part codes










# ---------------------------------------------------------------------------------------------------- record dumps






# ---------------------------------------------------------------------------------------------------- run checks


# ---------------------------------------------------------------------------------------------------- calls




# Curlew episode methods: the attribute table of opened listings, requirement proofs against attribute blocks, measured
# and stated requirements, label ownership and grouping, hunt words, fit sets of parts and devices, cart call planning,
# late finishing, cap and ceiling notes for searches, listing ids in results and the store-call marks. Spliced into the
# agent module ahead of the episode class, so the module's constants, patterns and helpers are in scope.

_CWC_HUMP = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")


# ------------------------------------------------------------------------------------------------ table of keyed values

def _cwc_group_label(rec, ck):
    if ck is None:
        return "listings"
    raw = rec.get(ck)
    shown = "" if raw is None else str(raw)
    return shown or "listings"


def _cwc_note_value(slot, lid, value):
    shown = str(value).strip().lower()
    spelled = value
    if isinstance(value, str):
        spelled = ONYX_SPELLING_FIRST.get(value, value)
    slot["count"] = slot["count"] + 1
    slot["shown"][lid] = shown
    slot["meas"][lid] = str(spelled).strip().lower()
    known = slot["distinct"]
    if shown not in known:
        known.append(shown)


def _cwc_key_tallies(order, full, ck):
    tallies, slots = {}, {}
    for lid in order:
        rec = full.get(lid)
        if rec is None:
            continue
        block = cedar_block_attr(rec) or {}
        lab = _cwc_group_label(rec, ck)
        tallies[lab] = tallies.get(lab, 0) + 1
        keyed = slots.setdefault(lab, {})
        taken = set()
        for key, value in block.items():
            word = willow_words(key)
            if not word or word in taken:
                continue
            taken.add(word)
            if word not in keyed:
                keyed[word] = {"count": 0, "shown": {}, "meas": {}, "distinct": []}
            _cwc_note_value(keyed[word], lid, value)
    return tallies, slots


def _cwc_slot_usable(vals):
    total = len(vals)
    if not total:
        return False
    width = sum(map(len, vals)) / total
    if width > 40:
        return False
    if 2 * len([v for v in vals if _AMBER_SP_SLASH.search(v)]) >= total:
        return False
    if total < 4 or width <= 12 or len(set(vals)) != total:
        return True
    letters = [set(_ONYX_LETTERS3.findall(v)) for v in vals]
    shared = 0
    for idx, own in enumerate(letters):
        rest = set().union(*[s for j, s in enumerate(letters) if j != idx])
        if own & rest:
            shared += 1
    return 2 * shared >= total


def _cwc_fold_slot(dst, src):
    for lid in [lid for lid in src["shown"] if lid not in dst["meas"]]:
        dst["shown"][lid] = src["shown"][lid]
        dst["meas"][lid] = src["meas"][lid]
    dst["distinct"].extend([text for text in src["distinct"] if text not in dst["distinct"]])
    dst["count"] = len(dst["meas"])


def _cwc_slot_rank(entry):
    word, slot = entry
    return -slot["count"], len(word)


def _cwc_slot_count(entry):
    return entry[1]["count"]


# ------------------------------------------------------------------------------------------------ requirement proofs

def _cwc_proof_keys(block, ps, extra, want):
    spell = {key: delta_spelled(key) for key in block}
    match = [key for key in block if quill_names(ps, spell[key])]
    wider = ps | extra
    fuller = [key for key in match if ps < spell[key] <= wider]
    if not fuller:
        return match, [key for key in match if spell[key] == ps], []
    top = max(len(spell[key]) for key in fuller)
    fuller = [key for key in fuller if len(spell[key]) == top]
    against = []
    for key in match:
        if spell[key] == ps and not any(want <= set(piece) for piece in yarrow_pieces_list(block[key])):
            against.append(key)
    return match, fuller, against


def _cwc_proof_text(key, value, against, block):
    text = "%s: %s" % (key, juniper_clip(str(value), 160))
    if not against:
        return text
    rival = against[0]
    return "".join((text, " (this key extends the property's name with the requested item's name, and for that reason it "
                          "wins over the plain key ", str(rival), ", which gives ", juniper_clip(str(block[rival]), 60), ")"))


def _cwc_described_parts(req, refs, lookups):
    if any(req == t for _j, t in refs) or req in lookups:
        return None
    if ":" not in req:
        return None
    head, _sep, tail = req.partition(":")
    if not head.strip() or len(_INDIGO_WORDRUN.findall(tail.lower())) < 4 or _NECTAR_WORDS_POINTER.search(tail):
        return None
    return head, tail


def _cwc_names_other_item(stems, items, n):
    for j, other in enumerate(items, 1):
        if j != n and stems & {s for s in birch_stems(other.indigo_name) if len(s) >= 4}:
            return True
    return False


def _cwc_pointer_filled(req, seen):
    text = str(seen or "")
    if not text or text.startswith(RAVEN_LEAD_PLACEHOLDER) or PEBBLE_OPENX_V3.search(willow_words(text)):
        return None
    return req.split(":", 1)[0].strip() + ": " + text


def _cwc_value_options(val):
    parts = [c.strip() for c in _VALE_SPLIT_CHOICE.split(val.strip()) if c.strip()]
    return parts or [val.strip()]


def _cwc_unit_figures(block, ps, unit):
    out = []
    for key, value in block.items():
        if not quill_names(ps, delta_spelled(key)):
            continue
        hit = _BIRCH_NUMLET.search(str(value).lower().replace(",", ""))
        if hit is None:
            continue
        tail = hit.group(2)
        if unit and tail and tail.rstrip("s") != unit.rstrip("s"):
            continue
        out.append(float(hit.group(1)))
    return out


def _cwc_wanted_amount(val):
    text = val.strip()
    floor = PEBBLE_FLOOR_V13.search(text)
    if floor is None and PEBBLE_OPENX_V3.search(willow_words(val)):
        return None
    hit = _QUILL_NUM.search((floor.group(1) if floor else text).replace(",", ""))
    if not hit:
        return None
    return floor is not None, float(hit.group(0))


def _cwc_amount_met(found, amount, at_least):
    if at_least:
        low = amount - 1e-9
        return any(x >= low for x in found)
    return any(abs(x - amount) <= 1e-9 for x in found)


def _cwc_req_stated(req, block):
    prop, _cut, val = req.partition(":")
    flat = willow_words(val)
    if _BIRCH_E7V2.search(flat):
        return False
    wanted = _cwc_split_words(flat)
    if not wanted:
        return False
    ps = delta_spelled(prop)
    for key, value in block.items():
        if quill_names(ps, delta_spelled(key)) and wanted <= _cwc_split_words(willow_words(value)):
            return True
    return False


def _cwc_split_words(flat):
    return set(_THORN_VALSPLIT.sub(" ", flat).split())


# ------------------------------------------------------------------------------------------------ schema slots

def _cwc_plain_text_slot(spec):
    return isinstance(spec, dict) and "enum" not in spec and "string" in kestrel_kinds(spec)


def _cwc_integer_slot(spec):
    return isinstance(spec, dict) and "integer" in kestrel_kinds(spec)


def _cwc_choice_slot(spec):
    return isinstance(spec, dict) and isinstance(spec.get("enum"), list) and len(spec["enum"]) >= 2


def _cwc_choice_list(spec):
    return isinstance(spec, dict) and isinstance(spec.get("enum"), list)


def _cwc_first_key(mapping, test):
    for key, spec in mapping.items():
        if test(spec):
            return key
    return None


def _cwc_object_list_slot(props):
    for key, spec in props.items():
        if not isinstance(spec, dict) or "array" not in kestrel_kinds(spec):
            continue
        inner = spec.get("items")
        if isinstance(inner, dict) and isinstance(inner.get("properties"), dict):
            return key, spec["items"]["properties"]
    return None


def _cwc_pick_target(req, pool):
    first = next((name for name in req if name in pool), None)
    return first or (pool[0] if len(pool) == 1 else None)


def _cwc_count_key(fields, skip):
    ints = [key for key, spec in fields.items() if key != skip and _cwc_integer_slot(spec)]
    named = [key for key in ints if MAPLE_NAMED_COUNT.search(str(key).lower())]
    if named:
        return named[0]
    return ints[0] if len(ints) == 1 else None


def _cwc_line_entry(ident, lid, count, units):
    entry = {ident: lid}
    if count:
        entry[count] = units
    return entry


def _cwc_add_call(target, lid, mode, props, count, units):
    call = {target: lid}
    if mode:
        call[mode] = props[mode]["enum"][0]
    if count:
        call[count] = units
    return call


def _cwc_drop_call(target, lid, have, mode, props, count, sets):
    if mode:
        call = {target: lid, mode: props[mode]["enum"][1]}
        if count:
            call[count] = have
        return call
    if not count:
        return None
    if sets:
        return {target: lid, count: 0}
    floor = props[count].get("minimum")
    if isinstance(floor, int) and not isinstance(floor, bool) and floor <= -have:
        return {target: lid, count: -have}
    return None


def _cwc_plain_id_lines(key, wanted, drops, held, have):
    if drops or any(units != 1 for units in wanted.values()):
        return None
    if any(lid in held and have.get(lid, 1) != units for lid, units in wanted.items()):
        return None
    todo = [lid for lid in wanted if lid not in held]
    return [{key: todo}] if todo else []


def _cwc_page_slot(key, spec, val, number, req, sent):
    if not isinstance(spec, dict) or "enum" in spec or key in req:
        return False
    kinds = kestrel_kinds(spec)
    if kinds and not any(grove_fit_kind(kind, val) for kind in kinds):
        return False
    prior = sent.get(key) if isinstance(sent, dict) else None
    if isinstance(prior, str) and prior.strip():
        return False
    if PEBBLE_QUERY_V14.search(fjord_under(key)):
        return False
    if number:
        low, high = spec.get("minimum"), spec.get("maximum")
        return not ((thorn_num_is(low) and val < low) or (thorn_num_is(high) and val > high))
    cap = spec.get("maxLength")
    return not (isinstance(cap, int) and not isinstance(cap, bool) and len(val) > cap)


def _cwc_free_slot(spec):
    if not isinstance(spec, dict) or "enum" in spec:
        return False
    kinds = kestrel_kinds(spec)
    return "string" in kinds or "array" in kinds


def _cwc_row_starts(row, low, skip):
    for field, text in row.items():
        if field != skip and isinstance(text, str) and text.lower().startswith(low):
            return True
    return False


def _cwc_ask_listing_field(key, props, args, text):
    spec = props.get(key)
    if not isinstance(spec, dict) or "enum" in spec or "const" in spec:
        return False
    if not set(kestrel_kinds(spec)) & {"string", "integer"}:
        return False
    if args.get(key) == text:
        return False
    snake = _CWC_HUMP.sub("_", str(key)).lower()
    return bool(PEBBLE_LISTING_ASK.search(snake)) and not EMBER_PARTY_ASK.search(snake)


def _cwc_mark_drops(value, spec, paged):
    if not isinstance(value, int) or isinstance(value, bool):
        return False
    for bound in ("minimum", "default"):
        if bound in spec and value == spec[bound]:
            return True
    return value == 1 and paged and "minimum" not in spec and "default" not in spec


def _cwc_is_cap(key, value, props, rank):
    if key not in props or not thorn_num_is(value):
        return False
    spec = props[key] if isinstance(props[key], dict) else {}
    if len(rank) == 1 and rank[0] == key:
        return True
    return bool(_KESTREL_CAPW_E2.search(str(key))) and bool(_INDIGO_PRICED_E2.search(str(key) + " " + str(spec.get("description") or "")))


def _cwc_enum_swaps(args, props):
    for key, value in args.items():
        spec = props.get(key)
        if isinstance(value, str) and isinstance(spec, dict) and isinstance(spec.get("enum"), list):
            alts = [o for o in spec["enum"] if o != value]
            if alts:
                yield key, alts[0]


def _cwc_mode_of(args, props):
    return tuple(sorted((k, dump(v)) for k, v in args.items() if _cwc_choice_list(props.get(k))))


def _cwc_vote(verdict, key, dear, value, pool, n):
    if dear > value:
        verdict[key] = "fails"
        return
    if verdict.get(key) == "fails" or not pool:
        return
    if (len([p for p in pool if p <= value]) / len(pool)) ** n < BIRCH_CHANCE_LIMIT:
        verdict[key] = "holds"


def _cwc_cap_note(name, cap, over, swaps):
    hint = ""
    if swaps:
        hint = " Browse the category instead: set %s while keeping the same %s, so that only the cheaper listings show." % (", ".join(swaps), name)
    return "\n[Curlew] This search did not honour %s at %s: %d of its rows are priced above it.%s" % (name, umber_gnum(cap), over, hint)


def _cwc_head(pair):
    return pair[0]


# ------------------------------------------------------------------------------------------------ small pieces

def _cwc_home_label(labels):
    tally = {}
    for lab in labels:
        low = lab.lower()
        tally[low] = tally.get(low, 0) + 1
    best = None
    for low in tally:
        if best is None or tally[low] > tally[best]:
            best = low
    return best


def _cwc_other_runs(items, n):
    out = set()
    for j, other in enumerate(items, 1):
        if j != n:
            out.update(_QUILL_RUN4.findall((other.kestrel_shelf + " " + other.indigo_name).lower()))
    return out


def _cwc_name_word_counts(names):
    counts = {}
    for name in names:
        for word in set(_INDIGO_NAMEWORD.findall(name.lower())):
            counts[word] = counts.get(word, 0) + 1
    return counts


def _cwc_text_roots(row, skip):
    found = set()
    for key, value in row.items():
        if key != skip and isinstance(value, str):
            found.update(yarrow_roots(value))
    return found


def _cwc_head_hits(part, bags):
    head = yarrow_roots(part.split()[-1])
    return len([bag for bag in bags if head & bag])


def _cwc_fresh_roots(word, own):
    got = yarrow_roots(word)
    return bool(got) and not (got & own)


def _cwc_owner_score(flat, base, item):
    if flat == willow_words(item.kestrel_shelf):
        return 3
    if flat == willow_words(item.indigo_name):
        return 2
    other = yarrow_roots(item.kestrel_shelf) | yarrow_roots(item.indigo_name)
    return len(base & other) / max(1, len(base | other))


def _cwc_money_columns(recs, skip, stock):
    figs = {}
    for rec in recs:
        for key, value in rec.items():
            if key == stock or key in skip or LUMEN_ID_V22.search(str(key)):
                continue
            amount = lumen_money(value)
            if amount is not None and amount > 0:
                figs.setdefault(key, []).append(amount)
    return figs


def _cwc_nested_items(texts):
    stems = {n: yarrow_roots(t) for n, t in texts.items()}
    hit = set()
    for a, ra in stems.items():
        for b, rb in stems.items():
            if a != b and ra < rb:
                hit.update((a, b))
    return sorted(hit)


def _cwc_label_note(entries):
    named = "; ".join(["item %d (%s) under '%s'" % entry for entry in entries])
    return ("store labels: %s. Any listing counts toward one item only, the item whose category label that listing carries, "
            "and what its title says does not change this; find each of these items by listing that item's own label.") % named


def _cwc_shelf_says(item, text):
    return item.kestrel_shelf and willow_words(item.kestrel_shelf) == willow_words(text)


def _cwc_row_groups(order, rows, ck):
    groups = {}
    for lid in order:
        value = (rows.get(lid) or {}).get(ck) if ck is not None else None
        groups.setdefault("" if value is None else str(value), []).append(lid)
    return groups


def _cwc_label_kept(rank, peak):
    owner, fit = rank
    if not owner:
        return True
    top = peak[owner]
    return top < 0.5 or fit >= PEBBLE_SHARE_LABEL * top


def _cwc_learned_ident(rec, rows):
    key = juniper_id_learn([rec])
    if key is None:
        return None
    ident = rec[key].strip()
    return ident if "id" in str(key).lower() or ident in rows else None


def _cwc_marks(index, lid, part):
    return set(index[lid][part])


def _cwc_fault_text(carried, own, naming, want, peers, item_name):
    head = "%s (series %s) against %s, which takes series %s" % (carried, ", ".join(own), naming, ", ".join(want))
    if peers:
        tail = "; seen listings carrying that series: %s" % ", ".join(peers)
    else:
        tail = ("; search for that series together with the item's own words, or take a different listing of the %s, one with a "
                "series carried by the wanted lines") % item_name
    return head + tail


def _cwc_set_rank(entry):
    return entry["total"], sorted(entry["ids"])


def _cwc_slate_rank(c):
    return not c["full"], c["side"] > 0, c["price"], -c["own"], c["id"]


def _cwc_late_text(returned, kept):
    parts = [KESTREL_OPEN_COMPLETION, ": this near the end of the step budget, a decline earns zero when every requested item "
             "is already covered by a cart line"]
    if returned:
        parts.append("; Curlew first put " + ", ".join(returned) + " back into the cart")
    parts.append(", and Curlew ordered.\n")
    parts.append(" [then] ".join(kept))
    return "".join(parts)


class RecastC:
    """Listing tables, requirement checks, fit sets, cart planning and store-call helpers of the episode."""

    # -------------------------------------------------------------------------------------------- tables and labels

    def amber_table_key(self):
        ck = self.birch_key_cat()
        tallies, slots = _cwc_key_tallies(self.willow_order, self.indigo_full, ck)
        chosen = [lab for lab in slots if self.ember_matches_label(lab)] or list(slots)
        table = []
        for lab in sorted(chosen, key=tallies.__getitem__, reverse=True):
            merged = self.cwc_merge_twins(slots[lab])
            merged.sort(key=_cwc_slot_count, reverse=True)
            table.extend((lab, word, slot["count"], [text[:40] for text in slot["distinct"][:4]])
                         for word, slot in merged[:RAVEN_SIZE_TABLE_KEY])
        return table

    def cwc_merge_twins(self, keyed):
        kept = []
        for word, slot in sorted(keyed.items(), key=_cwc_slot_rank):
            if not _cwc_slot_usable(list(slot["meas"].values())):
                continue
            pair = (word, slot)
            twin = next((have for have in kept if self.willow_twins(have, pair)), None)
            if twin is None:
                kept.append(pair)
            else:
                _cwc_fold_slot(twin[1], slot)
        return kept

    def amber_labels_enum(self):
        found = set()
        todo = [(spec, 0) for spec in reversed(list(self.zephyr_schemas.values()))]
        while todo:
            node, depth = todo.pop()
            if depth > 6 or not isinstance(node, dict):
                continue
            options = node.get("enum")
            if isinstance(options, list):
                found.update(o.strip().lower() for o in options if isinstance(o, str))
            todo.extend((x, depth + 1) for x in reversed([v for v in node.values() if isinstance(v, dict)]))
        return found

    def grove_owner(self, delta_label, quill_adopt=True):
        if not delta_label:
            return 0
        adopted = self.delta_adopted
        if quill_adopt and delta_label in adopted:
            return adopted[delta_label]
        stamp = (delta_label, len(self.items))
        cache = self.willow_cache_owner
        if stamp in cache:
            return cache[stamp]
        flat, base = willow_words(delta_label), yarrow_roots(delta_label)
        scores = [_cwc_owner_score(flat, base, item) for item in self.items]
        top = max(scores, default=0)
        cache[stamp] = scores.index(top) + 1 if top > 0 else 0
        return cache[stamp]

    def grove_groups_item(self):
        ck = self.birch_key_cat()
        groups = _cwc_row_groups(self.willow_order, self.fjord_rows, ck)
        matched = [lab for lab in groups if self.ember_matches_label(lab)]
        ranks, peak = {}, {}
        for lab in matched:
            owner = self.grove_owner(lab)
            fit = self.quill_fit_label(lab, owner) if owner else 0
            ranks[lab] = (owner, fit)
            if owner:
                prev = peak.get(owner, 0)
                peak[owner] = fit if fit > prev else prev
        pool = [lab for lab in matched if _cwc_label_kept(ranks[lab], peak)] or list(groups)
        pool = sorted(pool, key=lambda lab: len(groups[lab]), reverse=True)
        return [groups[lab] for lab in pool[:max(1, len(self.items))]]

    def sable_line_label(self):
        count = len(self.items)
        if count < 2 or not self.birch_key_cat():
            return ""
        texts = {}
        for n in range(1, count + 1):
            found = self.onyx_text_label(n)
            if found:
                texts[n] = found
        nested = _cwc_nested_items(texts)
        if len(nested) < 2 or all(_cwc_shelf_says(self.items[n - 1], texts[n]) for n in nested):
            return ""
        return _cwc_label_note([(n, self.items[n - 1].indigo_name, texts[n]) for n in nested])

    def cedar_name_asked(self, thorn_n):
        item = self.items[thorn_n - 1]
        parts = self.umber_parts_name(thorn_n)
        if not parts or thorn_n not in self.umber_product_one:
            return _SABLE_AND_E6V5.sub("or", item.indigo_name) if parts else item.indigo_name
        bags = self.cwc_row_root_bags(thorn_n)
        scores = [_cwc_head_hits(part, bags) for part in parts]
        return parts[scores.index(max(scores))]

    def cwc_row_root_bags(self, n):
        ck = self.birch_key_cat()
        rows = self.fjord_rows
        bags = []
        for lid in self.willow_order:
            row = rows.get(lid) or {}
            if not ck or self.ember_owns(n, self.thorn_of_label(lid)):
                bags.append(_cwc_text_roots(row, ck))
        return bags

    def nectar_words_hunt(self, thorn_n):
        item = self.items[thorn_n - 1]
        ck = self.birch_key_cat()
        tk = self.sable_key_title()
        labels, names = self.cwc_hunt_sources(thorn_n, ck, tk)
        avoid = _cwc_other_runs(self.items, thorn_n)
        home = _cwc_home_label(labels) if labels else (item.kestrel_shelf or item.indigo_name).lower()
        nouns = [w for w in _QUILL_RUN4.findall(home) if w not in avoid]
        noun = "" if thorn_n in self.maple_nonoun_hunt or not nouns else max(nouns, key=len)
        if not names:
            return noun, []
        counts = _cwc_name_word_counts(names)
        own = yarrow_roots(item.kestrel_shelf) | yarrow_roots(item.indigo_name)
        ceiling = max(2, int(MAPLE_SHARE_HUNT * len(names)))
        found = sorted(w for w, c in counts.items() if 2 <= c <= ceiling and w != noun and _cwc_fresh_roots(w, own))
        found.sort(key=counts.__getitem__, reverse=True)
        return noun, found

    def cwc_hunt_sources(self, n, ck, tk):
        labels, names = [], []
        if not ck:
            return labels, names
        rows = self.fjord_rows
        for lid in self.willow_order:
            lab = self.thorn_of_label(lid)
            if not self.ember_owns(n, lab):
                continue
            labels.append(lab)
            title = (rows.get(lid) or {}).get(tk) if tk else None
            if isinstance(title, str):
                names.append(title)
        full = self.indigo_full
        for lid in self.willow_order:
            if lid in full and self.ember_owns(n, self.thorn_of_label(lid, True)):
                block = cedar_block_attr(full[lid]) or {}
                names.append(" ".join(v for v in block.values() if isinstance(v, str) and len(v) <= HERON_LEN_VALUE_HUNT))
        return labels, names

    # -------------------------------------------------------------------------------------------- requirement checks

    def kestrel_described(self, thorn_n, vale_req):
        split = _cwc_described_parts(vale_req, self.indigo_refs, self.raven_lookups)
        if split is None or _cwc_names_other_item(birch_stems(split[1]), self.items, thorn_n):
            return False
        blocks = self.cwc_owned_blocks(thorn_n)
        if len(blocks) < 3:
            return False
        head_stems = birch_stems(split[0])
        for block in blocks:
            if any(birch_stems(key) & head_stems for key in block):
                return False
        return True

    def cwc_owned_blocks(self, n):
        ck = self.birch_key_cat()
        found = []
        for lid in self.willow_order:
            rec = self.indigo_full.get(lid)
            if rec is None:
                continue
            if ck is not None:
                raw = rec.get(ck)
                if not self.ember_owns(n, str(raw if raw is not None else "")):
                    continue
            block = cedar_block_attr(rec)
            if block:
                found.append(block)
        return found

    def birch_literal(self, onyx_i, vale_req):
        unit = self.nectar_measured(vale_req)
        if unit is None:
            return None
        prop, _cut, val = vale_req.partition(":")
        wanted = _cwc_wanted_amount(val)
        if wanted is None:
            return None
        at_least, amount = wanted
        found = _cwc_unit_figures(cedar_block_attr(self.indigo_full.get(onyx_i)) or {}, delta_spelled(prop), unit)
        return _cwc_amount_met(found, amount, at_least) if found else None

    def birch_all_states(self, onyx_i, thorn_n):
        block = cedar_block_attr(self.indigo_full.get(onyx_i)) or {}
        return all(_cwc_req_stated(req, block) for req in self.sable_of_live(self.items[thorn_n - 1]))

    def birch_proves(self, onyx_i, thorn_n, umber_reqs=None):
        rec = self.indigo_full.get(onyx_i)
        block = cedar_block_attr(rec) if rec else None
        if not block:
            return False
        heading = rec.get("title")
        if not isinstance(heading, str):
            heading = (self.fjord_rows.get(onyx_i) or {}).get("title")
        seen = set(ember_tokens_proof(heading)) if isinstance(heading, str) else set()
        span = None
        if umber_reqs is None:
            span = 1 <= thorn_n <= len(self.items)
            umber_reqs = self.umber_judged(thorn_n) if span else []
        if not umber_reqs:
            return False
        if span is None:
            span = 1 <= thorn_n <= len(self.items)
        extra = set()
        if span:
            extra = delta_spelled(self.items[thorn_n - 1].indigo_name)
            extra.add("of")
        proof = self.cwc_proof_lines(block, seen, extra, umber_reqs)
        if proof is None:
            return False
        self.umber_proofs[onyx_i] = proof
        return True

    def cwc_proof_lines(self, block, seen, extra, reqs):
        lines = []
        for req in reqs:
            prop, _cut, val = req.partition(":")
            want = set(ember_tokens_proof(val))
            if not want or PEBBLE_OPENX_V3.search(willow_words(val)):
                return None
            ps = delta_spelled(prop)
            match, deciding, against = _cwc_proof_keys(block, ps, extra, want)
            hit = False
            for key in deciding or match:
                value = block[key]
                cover = self.cwc_cover_of(req, prop, key, value, want, ps, seen)
                if not cover:
                    if deciding:
                        return None
                    continue
                hit = True
                if len(lines) < len(reqs):
                    lines.append(_cwc_proof_text(key, value, against, block))
            if not hit:
                return None
        return lines

    def cwc_cover_of(self, req, prop, key, value, want, ps, seen):
        pieces = yarrow_pieces_list(value)
        cover = [piece for piece in pieces if want <= set(piece)]
        if self.nectar_wording_split(req, [str(value)]):
            return []
        if cover and len(pieces) > 1 and delta_spelled(key) == ps and willow_words(key) != willow_words(prop):
            rest = [piece for piece in pieces if piece not in cover]
            if any(set(piece) <= seen for piece in rest) and not any(set(piece) <= seen for piece in cover):
                return []
        return cover

    def maple_hits_need(self, onyx_i, thorn_n):
        pointed = {t for (j, t) in self.indigo_refs if j == thorn_n}
        block = cedar_block_attr(self.indigo_full.get(onyx_i)) or {}
        met = judged = 0
        for req in self.sable_of_live(self.items[thorn_n - 1]):
            verdict = self.cwc_need_verdict(onyx_i, thorn_n, req, pointed, block)
            if verdict is not None:
                judged += 1
                met += verdict
        return met, judged

    def cwc_need_verdict(self, onyx_i, thorn_n, req, pointed, block):
        if self.kestrel_described(thorn_n, req):
            return None
        if req in pointed:
            req = _cwc_pointer_filled(req, self.lumen_values_ref.get(req))
            if req is None:
                return None
        prop, _cut, val = req.partition(":")
        if self.nectar_measured(req) is not None:
            if PEBBLE_OPENX_V3.search(willow_words(val)) and not PEBBLE_FLOOR_V13.search(val.strip()):
                return None
            return int(self.birch_literal(onyx_i, req) is True)
        if PEBBLE_OPENX_V3.search(_EMBER_WORD_OR.sub(" ", willow_words(val))):
            return None
        ps = delta_spelled(prop)
        if any(quill_names(ps, delta_spelled(key)) for key in block):
            head = prop.strip() + ": "
            return int(any(self.birch_proves(onyx_i, thorn_n, [head + c]) for c in _cwc_value_options(val)))
        return int(bool(self.umber_word_states(onyx_i, req, True)))

    def yarrow_lines_weak(self):
        if not self.birch_key_cat():
            return []
        pointed = {t for _j, t in self.indigo_refs}
        lines = [lid for lid in self.yarrow_ids_cart() if self.indigo_held(lid) > 0]
        found = []
        for line in lines:
            entry = self.cwc_weak_entry(line, pointed)
            if entry is not None:
                found.append(entry)
        return found

    def cwc_weak_entry(self, line, pointed):
        rec = self.indigo_full.get(line)
        block = cedar_block_attr(rec) if rec else None
        owners = self.sable_of_owners(line)
        if not block or len(owners) != 1:
            return None
        weak = self.cwc_weak_needs(line, owners[0], block, pointed)
        return (line, owners[0], weak) if weak else None

    def cwc_weak_needs(self, line, n, block, pointed):
        weak = []
        for req in self.sable_of_live(self.items[n - 1]):
            if req in pointed or ":" not in req or self.kestrel_described(n, req):
                continue
            prop, _cut, val = req.partition(":")
            unit = self.nectar_measured(req)
            if unit is None:
                if PEBBLE_OPENX_V3.search(_EMBER_WORD_OR.sub(" ", willow_words(val))):
                    continue
                if self.umber_word_states(line, req, False) or not self.zephyr_shown_word(line, req):
                    continue
            elif self.quill_qty_gives(block, prop, unit) and not self.grove_misread(block, req):
                continue
            weak.append(req)
        return weak

    def quill_slate(self, thorn_n, grove_lost):
        picks = [self.cwc_slate_entry(lid, thorn_n) for lid in self.birch_listings_item(thorn_n)
                 if self.cwc_slate_open(lid, thorn_n, grove_lost)]
        picks.sort(key=_cwc_slate_rank)
        return picks

    def cwc_slate_open(self, lid, n, lost):
        if lid in lost or lid not in self.indigo_full or lid in self.raven_gone or lid in self.cedar_ids_dropped:
            return False
        if self.nectar_out_sold(lid) or not self.onyx_buyable(lid):
            return False
        if self.lumen_price(lid) is None or not self.fjord_budget_fits(lid, n, lost):
            return False
        return self.vale_verdicts.get(lid + "#" + str(self.pebble_version)) is not False and not self.willow_miss_label_whole(lid, n)

    def cwc_slate_entry(self, lid, n):
        met, judged = self.maple_hits_need(lid, n)
        own, side = self.ember_evidence_key(lid, n)
        entry = dict(id=lid, price=self.lumen_price(lid))
        entry.update(full=judged > 0 and met == judged, met=met, judged=judged, own=own, side=side)
        return entry

    # -------------------------------------------------------------------------------------------- fitting parts

    @raven_soft(list)
    def vale_sets_read(self, birch_literal=False):
        pairs = self.willow_pairs_fit
        if not pairs:
            return []
        heads = {m for _p, m in pairs}
        if len(heads) != 1:
            return []
        main = next(iter(heads))
        parts = sorted({p for p, _m in pairs})
        pools = self.cwc_meeting_pools(birch_literal)
        if pools is None:
            return []
        base_lines, base_total = self.cwc_rest_lines(pools, main, parts)
        found = []
        for head in pools[main]:
            got = self.cwc_set_for(head, main, parts, pools, base_lines, base_total)
            if got is not None:
                found.append(got)
        found.sort(key=_cwc_set_rank)
        return found

    def cwc_meeting_pools(self, literal):
        pools = {}
        for n in range(1, len(self.items) + 1):
            hits = [lid for lid in self.birch_listings_item(n) if self.onyx_words_meets(lid, n, literal)]
            if not hits:
                return None
            pools[n] = hits
        return pools

    def cwc_rest_lines(self, pools, main, parts):
        lines, total = {}, 0.0
        for n in range(1, len(self.items) + 1):
            if n != main and n not in parts:
                pick = min(pools[n], key=self.lumen_price)
                lines[pick] = self.items[n - 1].vale_quantity
                total += self.lumen_price(pick) * self.willow_factor_cost(n)
        return lines, total

    def cwc_set_for(self, head, main, parts, pools, base_lines, base_total):
        lines = dict(base_lines)
        lines[head] = self.items[main - 1].vale_quantity
        total = base_total + self.lumen_price(head) * self.willow_factor_cost(main)
        for p in parts:
            fits = self.cwc_part_fits(p, main, head, pools)
            if not fits:
                return None
            pick = min(fits, key=self.lumen_price)
            lines[pick] = self.items[p - 1].vale_quantity
            total += self.lumen_price(pick) * self.willow_factor_cost(p)
        if len(lines) != len(self.items):
            return None
        if thorn_num_is(self.lumen_budget) and self.fjord_brief.get("budget_scope") != "each" and total > self.lumen_budget + 1e-9:
            return None
        return {"ids": list(lines), "lines": lines, "total": total}

    def cwc_part_fits(self, p, main, head, pools):
        system = self.cedar_system(p, main)
        if not system:
            return [c for c in pools[p] if self.quill_link_code(c, head)]
        out = []
        for c in pools[p]:
            carried, naming = (c, head) if system[0] == p else (head, c)
            if self.thorn_holds_link(carried, naming, system[2]) is True:
                out.append(c)
        return out

    def willow_links_keeps(self, thorn_n, thorn_cand, indigo_cart):
        for part, main in self.willow_pairs_fit:
            if thorn_n == part or thorn_n == main:
                if not self.cwc_pair_holds(thorn_n, thorn_cand, indigo_cart, part, main):
                    return False
        return True

    def cwc_pair_holds(self, n, cand, cart, part, main):
        on_part = n == part
        listed = self.birch_listings_item(main if on_part else part)
        lines = [c for c in cart if c in listed]
        if not lines:
            return False
        system = self.cedar_system(part, main)
        for line in lines:
            device, piece = (line, cand) if on_part else (cand, line)
            if not system:
                if not self.quill_link_code(piece, device):
                    return False
                continue
            pair = (piece, device) if system[0] == part else (device, piece)
            if self.thorn_holds_link(pair[0], pair[1], system[2]) is not True:
                return False
        return True

    def heron_faults_link(self, vale_part, main, amber_device, zephyr_plines):
        system = self.cedar_system(vale_part, main)
        if not system:
            return []
        carrier, _namer, family = system
        index = self.quill_index_fit()
        notes = []
        for line in zephyr_plines:
            pair = (line, amber_device) if carrier == vale_part else (amber_device, line)
            if self.thorn_holds_link(pair[0], pair[1], family) is False:
                notes.append(self.cwc_fault_note(index, carrier, pair, family, main))
        return notes

    def cwc_fault_note(self, index, carrier, pair, family, main):
        carried, naming = pair
        want = _cwc_marks(index, naming, "named") & family
        peers = []
        for lid in self.birch_listings_item(carrier):
            if not _cwc_marks(index, lid, "series") & want:
                continue
            if not self.nectar_out_sold(lid) and lid != carried:
                peers.append(lid)
        del peers[4:]
        own = sorted(_cwc_marks(index, carried, "series") & family)
        return _cwc_fault_text(carried, own, naming, sorted(want), peers, None if peers else self.items[main - 1].indigo_name)

    @raven_soft("")
    def yarrow_links_swap(self, thorn_recs):
        bound = {x for pair in self.willow_pairs_fit for x in pair}
        if not bound:
            return ""
        cart = self.yarrow_ids_cart()
        found = []
        for line, _p, code, _cp in thorn_recs:
            if any(line in self.birch_listings_item(n) for n in bound):
                found.extend(self.cwc_code_lines(cart, line, code))
        if not found:
            return ""
        return (" Fit by code: " + "; ".join(found[:3]) + ". The store settles compatibility through these codes; a purpose, a "
                "size or a count of seats that some description mentions cannot overturn that.")

    def cwc_code_lines(self, cart, line, code):
        swapped = [code if x == line else x for x in cart]
        edge = re.compile(r"(?:^| )" + re.escape(code) + r"(?: |$)")
        return [text for text in self.birch_fits_code(swapped) if text.startswith(code) or edge.search(text)]

    @raven_soft(dict)
    def onyx_lines_proven(self):
        per_line = self.fjord_brief.get("budget_scope") == "each"
        count = len(self.items)
        chosen, outlay = {}, 0.0
        for n in range(1, count + 1):
            offers = self.cwc_proven_offers(n, count, per_line)
            if not offers:
                return {}
            cost, pick = min(offers)
            chosen[n] = pick
            outlay += cost * self.items[n - 1].vale_quantity
        if per_line or not thorn_num_is(self.lumen_budget):
            return chosen
        return {} if outlay > self.lumen_budget + 1e-9 else chosen

    def cwc_proven_offers(self, n, count, per_line):
        pool = list(self.indigo_full) if count == 1 else self.birch_listings_item(n)
        kept = []
        for lid in pool:
            if lid in self.raven_gone or not self.onyx_words_meets(lid, n, True):
                continue
            if not self.cedar_label_narrower(lid, n):
                kept.append(lid)
        offers = [(self.lumen_price(lid) or 0, lid) for lid in kept]
        if per_line and thorn_num_is(self.lumen_budget):
            roof = self.lumen_budget + 1e-9
            offers = [offer for offer in offers if offer[0] <= roof]
        return offers

    # -------------------------------------------------------------------------------------------- cart calls

    def ember_plain_calls_cart(self, onyx_wanted, indigo_drops):
        sc, props, req = self.delta_props_cart()
        if sc is None:
            return None
        tool = self.willow_roles.get("cart")
        listed = _cwc_object_list_slot(props)
        if listed is not None:
            key, inner = listed
            ident = _cwc_first_key(inner, _cwc_plain_text_slot)
            count = _cwc_first_key(inner, _cwc_integer_slot)
            if not ident:
                return None
            return [{key: [_cwc_line_entry(ident, lid, count, units) for lid, units in onyx_wanted.items()]}]
        texts = [k for k, p in props.items() if _cwc_plain_text_slot(p)]
        learned = [k for (t, k) in self.grove_args_id if t == tool and k in texts]
        target = learned[0] if learned else _cwc_pick_target(req, texts)
        count = _cwc_first_key(props, _cwc_integer_slot)
        mode = _cwc_first_key(props, _cwc_choice_slot)
        if not target:
            return None
        sets = self.amber_counts_sets()
        calls = []
        for lid in indigo_drops:
            call = _cwc_drop_call(target, lid, self.delta_lines_cart.get(lid, 1), mode, props, count, sets)
            if call is None:
                return None
            calls.append(call)
        held = set(self.yarrow_ids_cart())
        for lid, units in onyx_wanted.items():
            have = self.delta_lines_cart.get(lid, 0) if lid in held else 0
            if have == units:
                continue
            if have and not sets:
                return None
            calls.append(_cwc_add_call(target, lid, mode, props, count, units))
        return calls

    def umber_typed_calls_cart(self, onyx_wanted, indigo_drops):
        sc, props, req = self.delta_props_cart()
        if sc is None:
            return None
        held = set(self.yarrow_ids_cart())
        settled, made = self.cwc_typed_arrays(props, onyx_wanted, indigo_drops, held)
        if settled:
            return made
        target = _cwc_pick_target(req, [k for k, p in props.items() if self.onyx_slot_id(k, p)])
        if not target or indigo_drops or any(lid in held for lid in onyx_wanted):
            return None
        count = _cwc_count_key(props, target)
        mode = _cwc_first_key(props, _cwc_choice_slot)
        return [_cwc_add_call(target, lid, mode, props, count, units) for lid, units in onyx_wanted.items()]

    def cwc_typed_arrays(self, props, wanted, drops, held):
        for key, spec in props.items():
            if not isinstance(spec, dict) or "array" not in kestrel_kinds(spec):
                continue
            inner = spec.get("items")
            if not isinstance(inner, dict):
                continue
            fields = inner.get("properties")
            if isinstance(fields, dict):
                made = self.cwc_object_lines(key, fields, wanted)
                if made is not None:
                    return True, made
            elif "enum" not in inner and set(kestrel_kinds(inner)) & {"string", "integer"}:
                return True, _cwc_plain_id_lines(key, wanted, drops, held, self.delta_lines_cart)
        return False, None

    def cwc_object_lines(self, key, fields, wanted):
        ident = next((x for x, q in fields.items() if self.onyx_slot_id(x, q)), None)
        if not ident:
            return None
        count = _cwc_count_key(fields, ident)
        return [{key: [_cwc_line_entry(ident, lid, count, units) for lid, units in wanted.items()]}]

    def nectar_finish_late(self):
        roles = self.willow_roles
        if self.kestrel_finished or not roles.get("buy") or not roles.get("cart"):
            return ""
        count = len(self.items)
        usable = [lid for lid in self.fjord_built if not self.nectar_out_sold(lid)]
        if len(usable) >= count:
            returned = self.cwc_refill_lines(usable, count)
            if returned is None:
                return ""
        elif count >= 2 and self.yarrow_ids_cart():
            if not self.raven_short_fill():
                return ""
            if len([lid for lid in self.yarrow_ids_cart() if self.indigo_held(lid) > 0]) < count:
                return ""
            returned = []
        else:
            return ""
        kept = self.thorn_checkout_direct("late_finish", returned)
        return _cwc_late_text(returned, kept) if kept else ""

    def cwc_refill_lines(self, usable, count):
        held = set(self.yarrow_ids_cart())
        missing = [lid for lid in usable if lid not in held or (not self.birch_fresh() and lid in self.cedar_ids_dropped)]
        ck = self.birch_key_cat()
        lines = {}
        for lid in missing:
            units = 1
            if ck and count:
                label = self.thorn_of_label(lid)
                owners = [n for n in range(1, count + 1) if self.ember_owns(n, label)]
                if len(owners) == 1:
                    units = self.items[owners[0] - 1].vale_quantity
            lines[lid] = units
        calls = self.onyx_calls_cart(lines, []) if lines else []
        if calls is None or len(calls) + 1 > self.sable_left():
            return None
        _out, ok = self.juniper_calls_cart_run(calls)
        return list(lines) if ok else None

    # -------------------------------------------------------------------------------------------- store calls and results

    def heron_titles_map(self, pebble_tool, args):
        roles = self.willow_roles
        if pebble_tool not in (roles.get("cart"), roles.get("open"), roles.get("offer"), roles.get("compare")):
            return args, ""
        if not self.cedar_key_id:
            return args, ""
        props = (self.zephyr_schemas.get(pebble_tool) or {}).get("properties") or {}
        free = [k for k, p in props.items() if _cwc_free_slot(p)]
        if len(free) != 1:
            return args, ""
        key = free[0]
        unknown = pebble_tool != roles.get("cart") and (pebble_tool, key) not in self.grove_args_id
        if unknown or key not in args:
            return args, ""
        value = args[key]
        many = isinstance(value, list)
        mapped = []
        for entry in (value if many else (value,)):
            got, problem = self.cwc_row_ident(entry)
            if problem:
                return args, problem
            mapped.append(got)
        out = dict(args)
        out[key] = mapped if many else mapped[0]
        return out, ""

    def cwc_row_ident(self, value):
        if not isinstance(value, str):
            return value, ""
        text = value.strip()
        rows = self.fjord_rows
        if text in rows:
            return text, ""
        if len(text) < 8 or maple_like_id(text, True):
            return value, ""
        low = text.lower()
        hits = [lid for lid, row in rows.items() if _cwc_row_starts(row, low, self.cedar_key_id)]
        if not hits:
            return value, "%r is no listing id; give the id as the result rows show it, in their %s field" % (text, self.cedar_key_id)
        if len(hits) > 1:
            return value, "more than one listing holds the text %r (%s); give a single listing id" % (text, ", ".join(hits[:6]))
        return hits[0], ""

    def heron_evidence_ceiling(self, pebble_tool):
        ck = self.birch_key_cat()
        pools = self.cwc_label_prices(ck)
        props = (self.zephyr_schemas.get(pebble_tool) or {}).get("properties") or {}
        verdict = {}
        for tool, args, res in list(self.cedar_remembered.values()):
            if tool == pebble_tool:
                self.cwc_ceiling_votes(verdict, args, res, props, pools, ck)
        return verdict

    def cwc_label_prices(self, ck):
        pools = {}
        for lid in self.fjord_rows:
            price = self.lumen_price(lid)
            if price is not None:
                pools.setdefault(self.thorn_of_label(lid) if ck else "", []).append(price)
        return pools

    def cwc_ceiling_votes(self, verdict, args, res, props, pools, ck):
        recs = self.pebble_of_records(res)
        prices = [self.lumen_price(lid) for lid, _r in recs]
        if not recs or None in prices:
            return
        mode = _cwc_mode_of(args, props)
        pool = self.cwc_record_pool(recs, pools) if ck else []
        dear = max(prices)
        for k, v in args.items():
            if k in props and thorn_num_is(v):
                _cwc_vote(verdict, (k, mode), dear, v, pool, len(recs))

    def cwc_record_pool(self, recs, pools):
        found = []
        for lab in {self.thorn_of_label(lid) for lid, _r in recs}:
            found.extend(pools.get(lab, []))
        return found

    def amber_param_page(self, pebble_tool, yarrow_val):
        if isinstance(yarrow_val, bool) or not isinstance(yarrow_val, (str, int)):
            return None
        sc = self.zephyr_schemas.get(pebble_tool) or {}
        props = sc.get("properties")
        if not isinstance(props, dict):
            props = {}
        req = sc.get("required")
        if not isinstance(req, list):
            req = []
        sent = self.onyx_sent_last.get(pebble_tool) or {}
        number = isinstance(yarrow_val, int)
        fits = [k for k, p in props.items() if _cwc_page_slot(k, p, yarrow_val, number, req, sent)]
        if number:
            fits = [k for k in fits if "integer" in kestrel_kinds(props[k])] or fits
        return fits[0] if len(fits) == 1 else None

    def delta_ignored_cap(self, pebble_tool, args, onyx_obs):
        props = (self.zephyr_schemas.get(pebble_tool) or {}).get("properties") or {}
        rank = self.delta_args_ceiling(pebble_tool)
        caps = [(v, k) for k, v in args.items() if _cwc_is_cap(k, v, props, rank)]
        if not caps or not self.kestrel_key_price:
            return ""
        cap, name = min(caps, key=_cwc_head)
        over = sum(1 for lid, _r in self.pebble_of_records(onyx_obs) if (self.lumen_price(lid) or 0) > cap)
        if not over:
            return ""
        return _cwc_cap_note(name, cap, over, ["%s=%s" % (k, dump(alt)) for k, alt in _cwc_enum_swaps(args, props)])

    def umber_key_money(self, onyx_obs, indigo_sh):
        recs = [rec for _i, rec in self.pebble_of_records(onyx_obs)]
        if len(recs) < 3:
            return None
        skip = {v for k, v in indigo_sh.items() if isinstance(v, str) and k != "price"}
        figs = _cwc_money_columns(recs, skip, self.maple_key_stock)
        need = max(3, -(-2 * len(recs) // 3))
        best, best_rank = None, None
        for key, vals in figs.items():
            if len(vals) < need or not JUNIPER_WORDS_MONEY.search(fjord_under(key)):
                continue
            rank = (len(set(vals)), len(vals))
            if best_rank is None or rank > best_rank:
                best, best_rank = key, rank
        if best_rank is None or best_rank[0] < 3:
            return None
        return best

    def umber_id_listing(self, thorn_o, ember_inrows, lumen_depth):
        if not isinstance(thorn_o, dict) or len(thorn_o) < 3:
            return None
        known = self.cedar_key_id
        if known is not None:
            named = thorn_o.get(known)
            if maple_like_id(named, True):
                return named.strip()
        if ember_inrows or lumen_depth == 0 or any(isinstance(v, dict) for v in thorn_o.values()):
            return _cwc_learned_ident(thorn_o, self.fjord_rows)
        return None

    def sable_evidence(self, onyx_obs):
        found = []
        stack = [(onyx_obs, 0, False)]
        while stack:
            node, depth, inrows = stack.pop()
            if depth > 6:
                continue
            if isinstance(node, dict):
                ident = self.umber_id_listing(node, inrows, depth)
                if ident and cedar_block_attr(node):
                    if ident not in found:
                        found.append(ident)
                    continue
                stack.extend((x, depth + 1, False) for x in reversed(list(node.values())))
            elif isinstance(node, list):
                stack.extend((x, depth + 1, True) for x in reversed(node))
        return self.birch_ids_evidence(found)

    def thorn_fill_quiet(self, args):
        tool = self.willow_roles.get("refuse")
        sc = self.zephyr_schemas.get(tool) if tool else None
        if not isinstance(sc, dict):
            return args
        props = sc.get("properties")
        props = props if isinstance(props, dict) else {}
        req = sc.get("required")
        req = req if isinstance(req, list) else []
        filled = dict(args)
        for key, spec in props.items():
            if not _cwc_plain_text_slot(spec) or (key not in filled and key not in req):
                continue
            if self.cwc_quiet_due(filled.get(key)):
                cap = spec.get("maxLength")
                limit = cap if isinstance(cap, int) and not isinstance(cap, bool) else 200
                filled[key] = EMBER_APOLOGY[:limit]
        return filled

    def cwc_quiet_due(self, value):
        text = value if isinstance(value, str) else ""
        if not text or any(lid in text for lid in self.fjord_rows):
            return True
        return self.fjord_brief.get("quiet_decline") is not False

    def kestrel_fields_listing(self, args, ember_text, quill_props, vale_req):
        fields = [k for k in vale_req if _cwc_ask_listing_field(k, quill_props, args, ember_text)]
        if not fields or not self.willow_order:
            return args
        pick = self.cwc_listing_pick(ember_text.lower())
        digits = str(pick).isdigit()
        out = dict(args)
        for k in fields:
            if digits or "string" in kestrel_kinds(quill_props[k]):
                out[k] = pick
        return out

    def cwc_listing_pick(self, low):
        spots = []
        for n, item in enumerate(self.items, 1):
            names = {item.indigo_name, self.cedar_name_asked(n)} if hasattr(self, "cedar_name_asked") else {item.indigo_name}
            spots.extend((low.find(name.lower()), -len(name), n) for name in names if name and name.lower() in low)
        chosen = min(spots)[2] if spots else 0
        ids = self.birch_listings_item(chosen) if chosen else []
        return next((lid for lid in ids if lid in self.indigo_full), None) or next(iter(ids), None) or self.willow_order[0]

    def sable_mark_call(self, pebble_tool, args):
        props = (self.zephyr_schemas.get(pebble_tool) or {}).get("properties") or {}
        page = self.umber_arg_page.get(pebble_tool)
        kept = {}
        for key in sorted(args, key=str):
            spec = props.get(key)
            spec = spec if isinstance(spec, dict) else {}
            value = args[key]
            if _cwc_mark_drops(value, spec, page == key):
                continue
            kept[key] = _SABLE_WS.sub(" ", value.lower()).strip() if isinstance(value, str) else value
        return pebble_tool + dump(kept)


# Episode methods, group D: behaviour-identical rewrites of 32 methods of the base episode class (the winning definitions
# listed under "D" in tools/method_targets.json).
#
#   ledger      umber_ledger (the request as the model reads it)
#   cart        cedar_faults_line (cart lines against the request), heron_proven_cheaper, onyx_peers_sold, indigo_held,
#               heron_basket_planned, kestrel_ids_added
#   fits        indigo_plan_fit, maple_sets_cheapest, birch_fits_code, lumen_faults_fit, heron_for_series, onyx_fit_line
#   evidence    birch_ids_evidence, umber_word_states, onyx_words_meets, ember_evidence_key, fjord_values_lacks,
#               indigo_on_sends, ember_lookalikes, cedar_label_home, grove_words_value, yarrow_texts_chain
#   tools       nectar_template_capped, yarrow_args_msg, yarrow_opens_join, delta_paging, pebble_of_records
#   replies     grove_spoken, pebble_quiet, yarrow_pos_hit, willow_twins
#
# RecastD goes ahead of the base classes in the episode's MRO and the base copies of these methods are removed, so
# `self.<name>` reaches the rest of the episode exactly as before. Each rewrite returns the same values (types, order,
# identity of objects it hands back), raises the same exceptions, leaves the episode and its arguments in the same
# state and makes the episode calls that touch state (the label, title and fit caches, the owner cache, the proof memo,
# the trace, the shape reader) in the same order; only control flow and decomposition differ. Private helpers are cwd_
# methods and _cwd_ module names; only names of the agent module are used.
#
# Differential test: helpers/test_cw_meth_d.py (python3 helpers/test_cw_meth_d.py [--agent BUILT.py]).

_cwd_miss = object()  # "no value found" marker of the template search

_cwd_stage_when = {"choose": "before choosing", "order": "at the purchase; Curlew carries it out when you order"}
_cwd_stage_other = "at a decline; Curlew carries it out at that moment"
_cwd_phrased_note = "; from the shopper's own phrasing, recorded by no attribute of any listing, so they settle nothing: "
_cwd_dropped_note = ("; DROPPED, withdrawn by the shopper after the request was written (required no more, and that holds also "
                     "where the request's text still states them): ")
_cwd_pages_note = " display a listing's page, the page meant whenever a chain is followed or a page is checked"
_cwd_lack_note = (" (this item's own listings bear its category label '%s'; %s, so %s not count toward item %d, whatever the "
                  "title says: list the label '%s' and source this item's line there)")
_cwd_label_note = ("%s comes from the label %r while the store also has the label %r, which names item %d (%s) completely; "
                   "source this line from %r instead")
_cwd_plan_head = ("[fit plan: a part suits a device if the part's wording mentions the device's model number or an alternative "
                  "trade name of it, or if the device's wording mentions the series that the part's code belongs to; try a "
                  "single query combining one code (or one series) with the item's own terms, and should that return nothing, "
                  "browse the category the device belongs to and read the codes off its rows]\n")
_cwd_codes_row = "codes the parts name for the %s candidates -> %s"
_cwd_series_text = "%s (%s) and %s (%s): %s bears the series %s, which %s names"
_cwd_code_text = "%s (%s) names the code that identifies the device %s (%s): %s"
_cwd_clause_text = "%s satisfies the requirement '%s': its fit clause lists %s"
_cwd_meant_text = "%s (%s) is meant for %s, against %s (%s)"
_cwd_unsuited_note = "; none of the seen parts of this sort suits the device. Hunt for a part that suits it, or change the device: "
_cwd_evidence_head = ("[evidence: the keys listed carry a requirement's property inside their name; a key about another "
                      "property (another component or aspect) settles nothing either way; a differently named key might still "
                      "hold that same property] ")
_cwd_bare_note = " (a bare figure: taken in the unit the requirement uses (%s, that requirement's unit), it amounts to %s %s)"


def _cwd_dict_or_empty(value):
    return value if isinstance(value, dict) else {}


def _cwd_list_or_empty(value):
    return value if isinstance(value, list) else []


def _cwd_with_ref(need, refs):
    """A requirement with the value read on its referenced page, when one was read."""
    if need not in refs:
        return need
    return "%s (value read on the referenced page: %s)" % (need, refs[need])


def _cwd_fresh_drops(dropped, live):
    """Withdrawn requirements still worth naming: non-empty, not live again, each once, first spelling kept."""
    kept = []
    for need in dropped:
        if need and need not in kept and need not in live:
            kept.append(need)
    return kept


def _cwd_pick_text(rule, brief):
    if rule == "cheapest":
        return "pick: the lowest-priced matching listing (lowest price)"
    if rule in ("most", "least"):
        return "pick: the %s %s among the matching listings" % (rule, brief.get("pick_measure") or "")
    return "pick: any listing meeting every requirement"


def _cwd_lone(found):
    """The only element of an iterable, else the miss marker."""
    found = list(found)
    return found[0] if len(found) == 1 else _cwd_miss


def _cwd_free_text(spec):
    return isinstance(spec, dict) and "string" in kestrel_kinds(spec) and "enum" not in spec


def _cwd_is_choice(spec):
    return isinstance(spec, dict) and isinstance(spec.get("enum"), list) and len(spec["enum"]) >= 2


def _cwd_held_mode(learned, key):
    """The mode value of the first price-cap form that held, read back from its dump."""
    for mode, verdict in learned:
        if verdict == "holds" and key in mode:
            return json.loads(mode[key])
    return _cwd_miss


def _cwd_unspoiled(choices, learned, key, value):
    """The value after the forms whose cap failed are taken into account: the one choice left, the value as it was,
    or the miss marker."""
    spoiled = {mode[key] for mode, verdict in learned if verdict == "fails" and key in mode}
    if not spoiled or (value is not _cwd_miss and dump(value) not in spoiled):
        return value
    return _cwd_lone(o for o in choices if dump(o) not in spoiled)


def _cwd_plain_text(spec):
    return _cwd_free_text(spec) and "const" not in spec


def _cwd_message_rank(name, spec):
    flat = fjord_under(name)
    limit = spec.get("maxLength")
    return (not ZEPHYR_NOTMSG_V2.search(flat), bool(ONYX_MSG_V1.search(flat)),
            limit if isinstance(limit, int) and not isinstance(limit, bool) else 1000000)


def _cwd_nested_slot(props, text):
    """Arguments carrying the text in the first array property, or in the first string field of an object property."""
    for k, p in props.items():
        if not isinstance(p, dict):
            continue
        if "array" in kestrel_kinds(p):
            return {k: [text]}
        inner = p.get("properties")
        sub = next((x for x, q in inner.items() if isinstance(q, dict) and "string" in kestrel_kinds(q)), None) if isinstance(inner, dict) else None
        if sub:
            return {k: {sub: text}}
    return {}


def _cwd_fill_required(args, props, needed):
    """Fills every required argument the message does not set from its schema; False when one cannot be filled."""
    for name in needed:
        if name in args:
            continue
        spec = props.get(name)
        ok, value = heron_filler(spec if isinstance(spec, dict) else {})
        if not ok:
            return False
        args[name] = value
    return True


def _cwd_kind(rows, label_key, ident):
    """A listing's kind: its category label folded, or the id itself when no label key is known."""
    if not label_key:
        return ident
    value = (rows.get(ident) or {}).get(label_key)
    return ("" if value is None else str(value)).strip().lower()


def _cwd_lead_number(key, count):
    digits = _BIRCH_DIGITS_FIRST.search(str(key))
    if digits is None:
        return 1 if count == 1 else None
    return int(digits.group(0))


def _cwd_as_sent(calls):
    return [(call, False) for call in calls]


def _cwd_open_target(call, opener, target):
    """The value a single-listing open call names under its one target argument (None when it is no such call)."""
    spec = call.get("function") or {}
    raw = spec.get("arguments")
    if spec.get("name") == opener and isinstance(raw, str):
        args = yarrow_of_obj(raw)
        if isinstance(args, dict) and list(args) == [target]:
            return args[target]
    return None


def _cwd_rank_codes(tally):
    def weight(code):
        parts = tally[code]
        return -len(parts), -sum(parts.values())
    return sorted(tally, key=weight)[:6]


def _cwd_among(ids, shelf):
    return [i for i in ids if i in shelf]


def _cwd_models(index, ident):
    return (index.get(ident) or {}).get("models") or []


def _cwd_code_named(code, fits, barred):
    return any(quill_covers_code(x, code) for x in fits) and not any(quill_covers_code(b, code) for b in barred)


def _cwd_link_score(holds):
    for verdict, score in ((True, 1), (False, -1)):
        if holds is verdict:
            return score
    return 0


def _cwd_code_score(fits, models, barred):
    named = any(quill_covers_code(c, d) for c in fits for d in models)
    if named and not any(quill_covers_code(b, d) for b in barred for d in models):
        return 1
    return -1


def _cwd_keyed_values(block, prop):
    wanted = delta_spelled(prop)
    return [v for k, v in block.items() if quill_names(wanted, delta_spelled(k))]


def _cwd_tokens_meet(tokens, texts):
    """A value token inside one of the texts, or a word of them that is a near spelling of a token."""
    if any(t in x for t in tokens for x in texts):
        return True
    for t in tokens:
        for x in texts:
            if any(birch_kin(t, w) for w in _GROVE_LRUN.findall(x)):
                return True
    return False


def _cwd_initials(runs):
    """Initials of every run of three or more consecutive words, shortest first from each start."""
    for start in range(len(runs) - 2):
        letters = runs[start][0] + runs[start + 1][0]
        for word in runs[start + 2:]:
            letters += word[0]
            yield letters


def _cwd_initials_seen(value, visible):
    return any(letters in visible for piece in _SABLE_CUT_ABBR.split(value.lower())
               for letters in _cwd_initials(_GROVE_LRUN.findall(piece)))


def _cwd_value_word(raw, k, name_words):
    """Token k of a value as a word to look for on the record, or None (dots trimmed; short words, the listing's own
    name words and units right after a figure are skipped)."""
    token = raw[k].strip(".")
    if not token or token in name_words:
        return None
    if len(token) < 3 and not token[0].isdigit():
        return None
    if token.isalpha() and k and raw[k - 1][:1].isdigit():
        return None
    return token


def _cwd_sourced(word, source):
    return (word[0].isdigit() or yarrow_roots(word)) and indigo_in_token(word, source)


def _cwd_measures_agree(x, y):
    """Two measure texts agree: equal, or the shorter one's words all in the longer one, which is not much longer."""
    if x == y:
        return True
    short, wide = sorted((_INDIGO_WORDRUN.findall(x), _INDIGO_WORDRUN.findall(y)), key=len)
    return bool(short) and len(wide) <= 2 * len(short) + 2 and all(w in wide for w in short)


def _cwd_distinct(stats):
    return {x for x in stats["distinct"] if x}


def _cwd_phrases(obs):
    """Texts of two or more words in an observation, depth-first in reading order, four levels deep at most."""
    found = []
    pending = [(obs, 0)]
    while pending:
        node, depth = pending.pop()
        if depth > 4:
            continue
        if isinstance(node, str):
            if len(node.split()) >= 2:
                found.append(node)
        elif isinstance(node, dict):
            pending.extend((x, depth + 1) for x in reversed(list(node.values())))
        elif isinstance(node, list):
            pending.extend((x, depth + 1) for x in reversed(node))
    return found


def _cwd_value_holds(want, value):
    text = str(value)
    return want <= birch_stems(text) or any(want <= birch_stems(part) for part in text.split(","))


def _cwd_proper_key(key, prop_stems, kind):
    return not {w for w in birch_stems(key) - prop_stems - kind if len(w) > 2}


def _cwd_need_pos(labels, need, pooled):
    """Place of the label that best names a need's property (else its value words among the labels' examples)."""
    prop, value = need.split(":", 1) if ":" in need else (need, "")
    wanted = delta_spelled(prop)
    scores = [len(wanted & delta_spelled(x)) for x in labels]
    if labels and max(scores) > 0:
        best = max(scores)
    else:
        value_roots = yarrow_roots(value)
        scores = [len(value_roots & pooled.get(willow_words(x), set())) for x in labels]
        best = max(scores, default=0)
    return scores.index(best) if best > 0 else None


def _cwd_reply_speaks(question, answer, known):
    """A reply that carries a figure, a word the episode knows, a word of its question, or a remark on the asking."""
    asked = delta_spelled(" ".join(_INDIGO_ALNUMI.findall(_KESTREL_E6V7.sub(" ", question))))
    said = delta_spelled(" ".join(_INDIGO_ALNUMI.findall(answer)))
    return bool(_PEBBLE_DIGIT.search(answer) or (said & known) or (said & asked) or MAPLE_HOWASK_V5.search(answer))


def _cwd_nonpositive(value):
    count = birch_of_count(value) if not isinstance(value, str) else None
    return count is not None and count <= 0


def _cwd_cart_leaves(root):
    """Texts in a cart call's arguments in the order a last-in-first-out walk meets them; None when some count of zero
    or less turns up (a removal)."""
    pending, leaves = [root], []
    while pending:
        node = pending.pop()
        if isinstance(node, list):
            pending += node
        elif isinstance(node, dict):
            values = list(node.values())
            if any(map(_cwd_nonpositive, values)):
                return None
            pending += values
        elif isinstance(node, str):
            leaves.append(node)
    return leaves


def _cwd_value_entry(value, told):
    """(value, told) of a requirement's value worth searching, the bound of a told floor, or None."""
    floor = PEBBLE_FLOOR_V13.search(value)
    if floor:
        return (floor.group(1).strip(), True) if told else None
    if not value or _BIRCH_X_VALUE.search(value):
        return None
    return value, told


def _cwd_lifo_dicts(root):
    """The dicts of a cart view in the order a last-in-first-out walk meets them."""
    pending = [root]
    while pending:
        node = pending.pop()
        if isinstance(node, dict):
            yield node
            pending.extend(x for x in node.values() if isinstance(x, (dict, list)))
        elif isinstance(node, list):
            pending.extend(node)


def _cwd_line_counts(node, ident):
    """The count fields of a cart-view entry that names the listing (none when it does not name it)."""
    if not any(isinstance(x, str) and x.strip() == ident for x in node.values()):
        return []
    found = []
    for key, x in node.items():
        if isinstance(x, str):
            continue
        count = birch_of_count(x)
        if count is not None and _SABLE_E7V1.search(willow_words(key)):
            found.append(count)
    return found


def _cwd_text_contradicts(phrase, want, text):
    """A long text naming the property phrase without the wanted value."""
    if not isinstance(text, str) or len(text) <= 40:
        return False
    low = text.lower()
    return indigo_in_token(phrase, " ".join(_VALE_ANYRUN.findall(low))) and want not in _WILLOW_SQUASH.sub("", low)


def _cwd_long_texts(rows, ids, title_key):
    for ident in ids:
        record = rows.get(ident) or {}
        yield from (v for k, v in record.items() if k != title_key and isinstance(v, str) and len(v) > 40)


def _cwd_likeness(roots_by_key, label_words, rare, own):
    """(negated score, place, key words) of the keys sharing a rare label word or a value root with the label's key."""
    keys = list(roots_by_key)
    for place in range(len(keys)):
        key_words = keys[place]
        if key_words and key_words != label_words:
            shared, common = len(rare & set(key_words.split())), len(own & roots_by_key[key_words])
            if shared or common:
                yield -(3 * shared + min(3, common)), place, key_words


def _cwd_page_cut(shape, view):
    """(total, shown, page argument, next value) of a paged result, or None."""
    keys = shape and (shape.get("count"), shape.get("next"), shape.get("next_arg"))
    if not keys or not all(keys) or not isinstance(view, dict):
        return None
    count_key, next_key, page_arg = keys
    rows = view.get(shape["rows"])
    if isinstance(rows, list) and rows:
        total = view.get(count_key)
        if isinstance(total, int) and not isinstance(total, bool):
            after = view.get(next_key)
            if after is None or (isinstance(after, (str, int)) and not isinstance(after, bool)):
                return total, len(rows), page_arg, after
    return None


class RecastD:
    """The request ledger, cart and fit checks, evidence readers, tool argument builders and reply readers."""

    # ================================================================================================ ledger
    def umber_ledger(self):
        """The request as the model reads it: a line per item, then the label line, budget, pick rule, stock, wishes,
        rules, quiet decline, duties and the tools that show listing attributes."""
        entries = self.cwd_item_entries()
        label_line = self.sable_line_label()
        if label_line:
            entries.append(label_line)
        entries += self.cwd_order_terms()
        shown = self.cwd_attribute_tools()
        if shown is not None:
            entries.append(shown)
        return "- " + "\n- ".join(entries)

    def cwd_item_entries(self):
        many = len(self.items) > 1
        out = []
        for n in range(1, len(self.items) + 1):
            it = self.items[n - 1]
            pieces = ["item %d: %s" % (n, it.indigo_name) if many else "item: " + it.indigo_name]
            if it.kestrel_shelf:
                pieces.append(" (store label: %s)" % (it.kestrel_shelf,))
            pieces.append(", quantity %s" % (it.vale_quantity,))
            live = self.sable_of_live(it)
            plain, phrased = [], []
            for need in live:
                text = _cwd_with_ref(need, self.lumen_values_ref)
                if self.kestrel_described(n, need):
                    phrased.append(text)
                else:
                    plain.append(text)
            listed = "; ".join(plain) if plain else "nothing besides the product type itself"
            pieces.append("; requirements: " + listed)
            if phrased:
                pieces.append(_cwd_phrased_note + "; ".join(phrased))
            drops = _cwd_fresh_drops(it.ember_dropped, live)
            if drops:
                pieces.append(_cwd_dropped_note + "; ".join(drops))
            out.append("".join(pieces))
        return out

    def cwd_order_terms(self):
        brief = self.fjord_brief
        terms = []
        if self.lumen_budget is not None:
            unit = brief.get("budget_unit")
            scope = "for each item" if brief.get("budget_scope") == "each" else "in total"
            terms.append(" ".join(["budget: at most", str(self.lumen_budget), str(unit) if unit else "", scope]).replace("  ", " ", 1))
        terms.append(_cwd_pick_text(self.willow_pick(), brief))
        if brief.get("in_stock_only") is not False:
            terms.append("in stock only")
        terms.extend("wish (only breaks ties): %s" % (w,) for w in grove_listify(brief.get("wishes")))
        terms.extend("rule the request gives: %s" % (r,) for r in grove_listify(brief.get("rules")))
        if brief.get("quiet_decline") is True:
            terms.append("if nothing fits, the episode ends without naming or proposing any listing")
        for duty in self.fjord_duties:
            when = _cwd_stage_when.get(duty["stage"], _cwd_stage_other)
            terms.append("step the request requires (%s): %s" % (when, duty["text"]))
        return terms

    def cwd_attribute_tools(self):
        tool = self.pebble_tool_facts()
        offer = self.willow_roles.get("offer")
        if not tool or (self.cedar_facts.get(tool) is not True and not offer):
            return None
        pages = set(self.vale_tools_page())
        if offer:
            pages.add(offer)
        silent = sorted(t for t in pages if self.cedar_facts.get(t) is False)
        text = "listing attributes: %s shows them" % (tool,)
        if silent:
            text += "; " + ", ".join(silent) + " show none"
        others = sorted(t for t in self.vale_tools_page() if t != tool)
        if others:
            text += "; " + " or ".join(others) + _cwd_pages_note
        return text

    # ================================================================================================ cart lines
    def cedar_faults_line(self):
        """(kind, text) of what is wrong with the cart's lines against the request ('units' for a count, else
        'other')."""
        self.quill_adopt()
        lines = list(filter(lambda i: self.indigo_held(i) > 0, self.yarrow_ids_cart()))
        if not lines or not self.birch_key_cat():
            return []
        span = range(1, len(self.items) + 1)
        owners = self.cwd_line_owners(lines, span)
        known = self.cwd_items_seen(span, set(map(self.thorn_of_label, self.willow_order)))
        faults = []
        for n in known:
            it = self.items[n - 1]
            mine = [i for i in lines if n in owners[i]]
            if mine:
                faults += self.cwd_owned_faults(n, it, mine, owners)
            else:
                faults.append(("other", self.cwd_missing_line(n, it, lines, span)))
        if len(known) == len(span):
            faults += [("other", "%s (%s) is a kind nobody requested; remove it" % (i, self.thorn_of_label(i) or "unknown kind"))
                       for i in lines if not owners[i]]
        faults += [("other", "%s is sold out" % i) for i in lines if self.nectar_out_sold(i)]
        return faults + self.cwd_budget_faults(lines)

    def cwd_line_owners(self, lines, span):
        table = {}
        for line in lines:
            label = self.thorn_of_label(line)
            table[line] = [n for n in span if self.ember_owns(n, label)]
        return table

    def cwd_items_seen(self, span, labels):
        """Items owning at least one label read so far (labels tried in the set's order until one is owned)."""
        out = []
        for n in span:
            for label in labels:
                if self.ember_owns(n, label):
                    out.append(n)
                    break
        return out

    def cwd_missing_line(self, n, it, lines, span):
        text = "item %d (%s) lacks a cart line" % (n, it.indigo_name)
        own = self.onyx_text_label(n)
        if not own:
            return text
        own_words, own_roots = willow_words(own), yarrow_roots(own)
        stand = []
        for line in lines:
            label = self.thorn_of_label(line)
            if label and willow_words(label) != own_words and yarrow_roots(label) & own_roots:
                stand.append(line)
        if not stand:
            return text
        bits = ", ".join(self.cwd_stand_bit(line, span) for line in stand)
        verb = "this line does" if len(stand) == 1 else "these lines do"
        return text + _cwd_lack_note % (own, bits, verb, n, own)

    def cwd_stand_bit(self, line, span):
        label = self.thorn_of_label(line)
        holders = [m for m in span if self.ember_owns(m, label)]
        tail = " (that label belongs to item %d)" % holders[0] if len(holders) == 1 else ""
        return "%s bears its own label '%s'%s" % (line, label, tail)

    def cwd_owned_faults(self, n, it, mine, owners):
        solo = [i for i in mine if owners[i] == [n]]
        found = []
        if len(solo) > 1:
            found.append(("other", "item %d (%s) has %d cart lines (%s); keep one" % (n, it.indigo_name, len(mine), ", ".join(mine))))
        for line in mine:
            units = self.indigo_held(line)
            if line in solo and units != it.vale_quantity:
                word = "unit" if units == 1 else "units"
                found.append(("units", "%s is held at %d %s; item %d (%s) wants %d" % (line, units, word, n, it.indigo_name, it.vale_quantity)))
            label = self.thorn_of_label(line)
            fuller = self.willow_label_fuller(n, label) or self.indigo_label_named(n, label)
            if fuller:
                found.append(("other", _cwd_label_note % (line, label, fuller, n, it.indigo_name, fuller)))
        return found

    def cwd_budget_faults(self, lines):
        cap = self.lumen_budget
        if not thorn_num_is(cap) or any(self.lumen_price(i) is None for i in lines):
            return []
        if self.fjord_brief.get("budget_scope") == "each":
            priced = ((i, self.lumen_price(i)) for i in lines)
            return [("other", "%s costs %s, over the per-item limit of %s" % (i, umber_gnum(p), umber_gnum(cap)))
                    for i, p in priced if cap < p <= 10 * cap]
        total = sum(self.lumen_price(i) * self.indigo_held(i) for i in lines)
        if cap + 1e-9 < total <= 10 * cap:
            return [("other", "the cart totals %s, over the budget of %s" % (umber_gnum(total), umber_gnum(cap)))]
        return []

    def heron_proven_cheaper(self):
        """(line, price, cheaper listing, its price) for carted lines at a cheapest pick where an opened listing of the
        same label, proven to meet the line's item, costs less."""
        if not (self.willow_pick() == "cheapest" and self.birch_key_cat()):
            return []
        cart = list(filter(lambda i: self.indigo_held(i) > 0, self.yarrow_ids_cart()))
        entries = (self.cwd_cheaper_entry(line, cart) for line in cart)
        return [entry for entry in entries if entry is not None]

    def cwd_cheaper_entry(self, line, cart):
        label, owners, price = self.thorn_of_label(line), self.sable_of_owners(line), self.lumen_price(line)
        if price is None or len(owners) != 1:
            return None
        needs = self.grove_resolved(owners[0])
        rivals = [] if needs is None else self.cwd_cheaper_rivals(cart, label, owners[0], needs, price)
        if not rivals:
            return None
        best = min(rivals, key=self.lumen_price)
        return line, price, best, self.lumen_price(best)

    def cwd_cheaper_rivals(self, cart, label, owner, needs, price):
        rivals = []
        for i in self.indigo_full:
            if i in cart or i in self.raven_gone or not self.onyx_buyable(i) or self.nectar_out_sold(i):
                continue
            if self.thorn_of_label(i) != label or self.lumen_price(i) is None:
                continue
            if not (self.lumen_price(i) < price - 1e-9):
                continue
            if self.birch_proves(i, owner, needs) and self.willow_links_keeps(owner, i, cart):
                rivals.append(i)
        return rivals

    def onyx_peers_sold(self, grove_lost):
        """Unopened buyable listings of a lost line's label priced at most like it (the cheapest few per line)."""
        peers = []
        if self.willow_pick() == "cheapest" and self.birch_key_cat():
            cart = set(self.yarrow_ids_cart())
            for line in grove_lost:
                peers.extend(i for i in self.cwd_line_peers(line, grove_lost, cart) if i not in peers)
        return peers

    def cwd_line_peers(self, line, lost, cart):
        price, label = self.lumen_price(line), self.thorn_of_label(line)
        if price is None or not label:
            return []
        pool = []
        for i in self.willow_order:
            if i in lost or i in cart or i in self.indigo_full:
                continue
            if not self.onyx_buyable(i) or self.nectar_out_sold(i) or self.thorn_of_label(i) != label:
                continue
            if self.lumen_price(i) is not None and self.lumen_price(i) <= price + 1e-9:
                pool.append(i)
        return sorted(pool, key=self.lumen_price)[:VALE_PEERS_SOLD]

    def indigo_held(self, onyx_i, umber_default=1):
        """Units of a listing in the cart: the one count field of the fresh cart view's entry naming it, else the cart
        record's count, else the default."""
        if self.birch_fresh():
            for node in _cwd_lifo_dicts(self.juniper_view_cart):
                counts = _cwd_line_counts(node, onyx_i)
                if len(counts) == 1:
                    return counts[0]
        return self.delta_lines_cart.get(onyx_i, umber_default)

    def heron_basket_planned(self, grove_lead):
        """(wanted lines and counts, lines to drop) of the basket the review's leads make, or None when the lead is no
        pick or the basket would miss an item."""
        label_key = self.birch_key_cat()
        planned, kinds = self.cwd_lead_plan(label_key)
        if grove_lead in planned:
            keep, drops = self.cwd_basket_rest(planned, kinds, label_key)
            if len(planned) + len({_cwd_kind(self.fjord_rows, label_key, i) for i in keep}) >= len(self.items):
                return {**keep, **planned}, drops
        return None

    def cwd_lead_plan(self, label_key):
        planned, kinds = {}, set()
        for key, ids in self.nectar_items_lead.items():
            n = _cwd_lead_number(key, len(self.items))
            pick = next((i for i in ids if not self.nectar_out_sold(i)), None)
            if pick and n and 1 <= n <= len(self.items):
                kind = _cwd_kind(self.fjord_rows, label_key, pick)
                if kind not in kinds:
                    planned[pick] = self.items[n - 1].vale_quantity
                    kinds.add(kind)
        return planned, kinds

    def cwd_basket_rest(self, planned, kinds, label_key):
        keep, drops = {}, []
        for line in (i for i in self.yarrow_ids_cart() if i not in planned):
            if self.nectar_out_sold(line) or _cwd_kind(self.fjord_rows, label_key, line) in kinds:
                drops.append(line)
            else:
                keep[line] = self.delta_lines_cart.get(line, 1)
        return keep, drops

    def kestrel_ids_added(self, args):
        """C19: listing ids a cart call puts in (strings that are known listings, not lines already held), none when the
        call carries a zero or negative count (a removal)."""
        leaves = _cwd_cart_leaves(args)
        if leaves is None:
            return []
        found = []
        for text in leaves:
            ident = text.strip()
            if ident in self.fjord_rows and ident not in found:
                found.append(ident)
        held = set(self.yarrow_ids_cart())
        return [i for i in found if i not in held]

    # ================================================================================================ fits
    def indigo_plan_fit(self, kestrel_short=False):
        """The codes and series the parts name for each device item, and the cheapest whole sets at a cheapest pick."""
        pairs = self.willow_pairs_fit
        if not pairs:
            return ""
        index = self.quill_index_fit()
        rows = [row for main in sorted({m for _, m in pairs}) for row in self.cwd_plan_rows(index, main)]
        if rows:
            return " | ".join(rows) if kestrel_short else _cwd_plan_head + "\n".join(rows)
        return ""

    def cwd_plan_rows(self, index, main):
        parts = [p for p, m in self.willow_pairs_fit if m == main]
        tally = self.cwd_part_codes(index, parts, main)
        ranked = _cwd_rank_codes(tally)
        rows = []
        if ranked:
            segs = [self.cwd_code_seg(index, code, tally[code], parts, main) for code in ranked]
            rows = [_cwd_codes_row % (self.items[main - 1].indigo_name, "; ".join(segs))]
        sets = self.maple_sets_cheapest(main, parts) if self.willow_pick() == "cheapest" else ""
        return rows + [sets] if sets else rows

    def cwd_part_codes(self, index, parts, main):
        """code -> {part: listings naming it}, codes in the order first met (fit codes, then carried series)."""
        tally = {}
        for code, part in self.cwd_code_marks(index, parts, main):
            slot = tally.setdefault(code, {})
            slot[part] = slot.get(part, 0) + 1
        return tally

    def cwd_code_marks(self, index, parts, main):
        for part in parts:
            unsold = [i for i in self.birch_listings_item(part) if not self.nectar_out_sold(i)]
            for i in unsold:
                for code in sorted(self.umber_set_fit(i)):
                    yield code, part
            system = self.cedar_system(part, main)
            if system and system[0] == part:
                for i in [i for i in self.birch_listings_item(part) if not self.nectar_out_sold(i)]:
                    yield from ((f, part) for f in sorted(set(index[i]["series"]) & system[2]))

    def cwd_code_seg(self, index, code, counts, parts, main):
        devices = []
        for i in self.birch_listings_item(main):
            marks = index[i]
            if code in marks["named"] or any(quill_covers_code(code, d) for d in marks["models"]):
                devices.append(i)
        names = ["%d %s" % (counts[p], self.items[p - 1].indigo_name) for p in parts if p in counts]
        shown = " (devices seen: %s)" % ", ".join(devices[:2]) if devices else " (no device has turned up yet)"
        return "%s: %s%s" % (code, ", ".join(names), shown)

    @raven_soft("")
    def maple_sets_cheapest(self, main, pebble_parts):
        """The cheapest whole sets (device plus a fitting part per part item) among buyable priced listings."""
        index, shelves = self.quill_index_fit(), {}
        for part in pebble_parts:
            shelves[part] = self.cwd_priced_shelf(part, main)
        found = (self.cwd_device_set(index, device, main, pebble_parts, shelves) for device in self.birch_listings_item(main))
        sets = [entry for entry in found if entry is not None]
        if not sets:
            return ""
        shown = sorted(sets, key=lambda s: s[0])[:HERON_SHOWN_SETS]
        return "cheapest complete sets observed (requirements still unverified): " + "; ".join(
            "%s = %s" % ("+".join(ids), umber_gnum(total)) for total, ids in shown)

    def cwd_priced_shelf(self, part, main):
        priced = [i for i in self.birch_listings_item(part) if self.lumen_price(i) is not None and self.onyx_buyable(i)]
        shelf = [i for _, i in sorted((self.lumen_price(i), i) for i in priced)]
        return self.cedar_system(part, main), shelf

    def cwd_device_set(self, index, device, main, parts, shelves):
        marks = index[device]
        coded = marks["models"] or marks["named"]
        if not coded or self.lumen_price(device) is None or not self.onyx_buyable(device):
            return None
        total = self.lumen_price(device) * self.items[main - 1].vale_quantity
        ids = [device]
        for part in parts:
            system, shelf = shelves[part]
            pick = next((i for i in shelf if self.cwd_part_fits(i, device, marks["models"], system, part)), None)
            if pick is None:
                return None
            ids += [pick]
            total = total + self.lumen_price(pick) * self.items[part - 1].vale_quantity
        return total, ids

    def cwd_part_fits(self, line, device, models, system, part):
        if models and self.indigo_covers(line, models):
            return True
        return bool(system) and system[0] == part and self.thorn_holds_link(line, device, system[2]) is True

    def birch_fits_code(self, quill_ids):
        """Why listings fit each other: a part and its device sharing a series or a named code, and lines whose fit
        clause lists the codes a requirement names."""
        index = self.quill_index_fit()
        notes = [note for part, main in self.willow_pairs_fit for note in self.cwd_pair_notes(index, quill_ids, part, main)]
        for line in quill_ids:
            notes.extend(self.cwd_clause_notes(line))
        return notes

    def cwd_pair_notes(self, index, ids, part, main):
        devices = _cwd_among(ids, self.birch_listings_item(main))
        if len(devices) == 1:
            return self.cwd_device_notes(index, ids, part, main, devices[0])
        return []

    def cwd_device_notes(self, index, ids, part, main, device):
        system = self.cedar_system(part, main)
        models = _cwd_models(index, device)
        candidates = _cwd_among(ids, self.birch_listings_item(part))
        if system:
            notes = [self.cwd_series_note(index, system, i, device, part, main) for i in candidates]
        else:
            notes = [self.cwd_code_note(index, models, i, device, part, main) for i in candidates]
        return [note for note in notes if note]

    def cwd_names(self, *numbers):
        return tuple(self.items[n - 1].indigo_name for n in numbers)

    def cwd_series_note(self, index, system, line, device, part, main):
        pair = (line, device) if system[0] == part else (device, line)
        if self.thorn_holds_link(pair[0], pair[1], system[2]) is not True:
            return None
        series = sorted(system[2].intersection(index[pair[0]]["series"], index[pair[1]]["named"]))
        part_name, main_name = self.cwd_names(part, main)
        return _cwd_series_text % (line, part_name, device, main_name, pair[0], ", ".join(series), pair[1])

    def cwd_code_note(self, index, models, line, device, part, main):
        fits = self.umber_set_fit(line)
        barred = (index.get(line) or {}).get("barred", [])
        covered = sorted(c for c in models if _cwd_code_named(c, fits, barred))
        if not covered:
            return None
        part_name, main_name = self.cwd_names(part, main)
        return _cwd_code_text % (line, part_name, device, main_name, ", ".join(map(str.upper, covered)))

    def cwd_clause_notes(self, line):
        owners = self.sable_of_owners(line)
        if len(owners) != 1:
            return []
        notes = []
        for n, need in self.sable_live():
            if n == owners[0]:
                codes = willow_codes_find(need.partition(":")[2])
                if codes and self.grove_codes_lists(line, codes):
                    notes.append(_cwd_clause_text % (line, need, ", ".join(map(str.upper, codes))))
        return notes

    def lumen_faults_fit(self):
        """Carted parts that do not suit the carted device (series links first, then model codes)."""
        pairs = self.willow_pairs_fit
        if pairs:
            index, cart = self.quill_index_fit(), self.yarrow_ids_cart()
            return [fault for part, main in pairs for fault in self.cwd_pair_faults(index, cart, part, main)]
        return []

    def cwd_cart_of(self, cart, n):
        return [i for i in cart if self.ember_owns(n, self.thorn_of_label(i))]

    def cwd_pair_faults(self, index, cart, part, main):
        devices = self.cwd_cart_of(cart, main)
        part_lines = self.cwd_cart_of(cart, part)
        if len(devices) == 1 and part_lines:
            return self.cwd_device_faults(index, cart, part, main, devices[0], part_lines)
        return []

    def cwd_device_faults(self, index, cart, part, main, device, part_lines):
        models = (index.get(device) or {}).get("models") or []
        linked = []
        for line in part_lines:
            if not (models and self.indigo_covers(line, models)):
                linked += self.heron_faults_link(part, main, device, [line])
        if linked or not models:
            return linked
        notes = (self.cwd_unfit_note(line, part, device, models, cart) for line in part_lines)
        return [note for note in notes if note is not None]

    def cwd_unfit_note(self, line, part, device, models, cart):
        fits = self.umber_set_fit(line)
        if not fits or self.indigo_covers(line, models):
            return None
        good = []
        for i in self.birch_listings_item(part):
            if self.indigo_covers(i, models) and not self.nectar_out_sold(i) and i not in cart:
                good.append(i)
        text = _cwd_meant_text % (line, self.items[part - 1].indigo_name, ", ".join(sorted(fits)[:4]), device, ", ".join(sorted(models)))
        tail = "; compatible parts of the same sort: " + ", ".join(good[:4]) if good else _cwd_unsuited_note + self.indigo_plan_fit(True)
        return text + tail

    def heron_for_series(self, thorn_n):
        """The series to search for item n: those of carted listings first, then the most named ones."""
        index = self.quill_index_fit()
        cart = set(self.yarrow_ids_cart())
        marks = list(self.cwd_series_marks(index, thorn_n))
        held = list(dict.fromkeys(fam for line, fam in marks if line in cart))
        counts = {}
        for _, fam in marks:
            counts[fam] = counts.get(fam, 0) + 1
        ordered = held + sorted(sorted(f for f in counts if f not in held), key=counts.get, reverse=True)
        return ordered[:WILLOW_SEARCHES_LINK]

    def cwd_series_marks(self, index, thorn_n):
        for part, main in self.willow_pairs_fit:
            if thorn_n not in (part, main):
                continue
            system = self.cedar_system(part, main)
            if not system:
                continue
            for line in self.birch_listings_item(part) + self.birch_listings_item(main):
                marks = index[line]
                for fam in sorted((set(marks["series"]) | set(marks["named"])) & system[2]):
                    yield line, fam

    def onyx_fit_line(self, thorn_n, thorn_cand, maple_dev):
        """1, -1 or 0: whether a candidate for part item n suits the device listing (series link, else model codes)."""
        index = self.quill_index_fit()
        found = ((p, m) for p, m in self.willow_pairs_fit if p == thorn_n and maple_dev and maple_dev in self.birch_listings_item(m))
        pair = next(found, None)
        return 0 if pair is None else self.cwd_fit_verdict(index, pair[0], pair[1], thorn_cand, maple_dev)

    def cwd_fit_verdict(self, index, part, main, cand, dev):
        system = self.cedar_system(part, main)
        if system:
            pair = (cand, dev) if system[0] == part else (dev, cand)
            return _cwd_link_score(self.thorn_holds_link(pair[0], pair[1], system[2]))
        models = _cwd_models(index, dev)
        fits = self.umber_set_fit(cand)
        if models and fits:
            return _cwd_code_score(fits, models, (index.get(cand) or {}).get("barred", []))
        return 0

    # ================================================================================================ evidence
    def birch_ids_evidence(self, quill_ids):
        """Per listing, the attribute keys whose names carry a live requirement's property, with their values."""
        live = self.sable_live()
        if quill_ids and live:
            many = len(self.items) > 1
            found = ((line, self.cwd_evidence_parts(line, live[:8], many)) for line in quill_ids[:12])
            blocks = [line + ": " + "; ".join(parts) for line, parts in found if parts]
            if blocks:
                return _cwd_evidence_head + " | ".join(blocks)
        return ""

    def cwd_evidence_parts(self, line, needs, many):
        block = cedar_block_attr(self.indigo_full.get(line)) or {}
        parts = []
        for n, need in needs:
            prop = need.split(":", 1)[0].strip()
            hits = self.cwd_key_hits(block, need, birch_stems(prop))
            if hits:
                lead = "item %d: " % n if many else ""
                parts.append("%s%s -> %s" % (lead, prop, ", ".join(hits[:3])))
        return parts

    def cwd_key_hits(self, block, need, prop_stems):
        hits = []
        for key in [k for k in block if quill_names(prop_stems, birch_stems(k))]:
            value = block[key]
            bare = self.yarrow_off_bare(need, value)
            hit = "%s=%s" % (key, str(value)[:80])
            if bare is not None:
                unit = self.nectar_measured(need)
                hit = hit + _cwd_bare_note % (unit, umber_gnum(bare), unit)
            hits.append(hit)
        return hits

    def umber_word_states(self, onyx_i, vale_req, raven_strict=False):
        """Whether listing i's record states a requirement's value in words (False: a key or the page says otherwise
        or nothing names it)."""
        record = self.indigo_full.get(onyx_i)
        block = cedar_block_attr(record or {}) or {}
        prop, value = vale_req.partition(":")[::2]
        tokens = yarrow_tokens_value(value)
        if not tokens:
            return True
        keyed = _cwd_keyed_values(block, prop)
        if not keyed:
            return self.cwd_page_states(onyx_i, block, value, tokens)
        if self.nectar_wording_split(vale_req, list(map(str, keyed))):
            return False
        return not raven_strict or _cwd_tokens_meet(tokens, [amber_glued(dump(v)) for v in keyed])

    def cwd_page_states(self, onyx_i, block, value, tokens):
        codes = willow_codes_find(value)
        if codes and self.grove_codes_lists(onyx_i, codes):
            return True
        texts = [dump(v) for v in block.values()]
        texts.append(self.fjord_of_title(onyx_i))
        page = amber_glued(" ".join(texts))
        return _cwd_tokens_meet(tokens, [page]) or _cwd_initials_seen(value, set(_FJORD_VISIBLE.findall(page)))

    def onyx_words_meets(self, onyx_i, thorn_n, birch_literal=False):
        """Whether an opened buyable listing meets every resolved requirement of item n by its words alone."""
        if not self.cwd_priced_open(onyx_i):
            return False
        needs = self.grove_resolved(thorn_n)
        described = needs and any(map(lambda r: self.kestrel_described(thorn_n, r), self.sable_of_live(self.items[thorn_n - 1])))
        if not needs or described:
            return False
        block = cedar_block_attr(self.indigo_full[onyx_i]) or {}
        for need in needs:
            if not self.cwd_need_met(onyx_i, thorn_n, block, need, birch_literal):
                return False
        return True

    def cwd_priced_open(self, onyx_i):
        return onyx_i in self.indigo_full and self.onyx_buyable(onyx_i) and not self.nectar_out_sold(onyx_i) and self.lumen_price(onyx_i) is not None

    def cwd_need_met(self, onyx_i, thorn_n, block, need, literal):
        prop, _, value = need.partition(":")
        if self.nectar_measured(need) is not None:
            return literal and self.birch_literal(onyx_i, need) is True
        if PEBBLE_OPENX_V3.search(_EMBER_WORD_OR.sub(" ", willow_words(value))):
            return False
        if not any(quill_names(delta_spelled(prop), delta_spelled(k)) for k in block):
            return self.umber_word_states(onyx_i, need, True)
        stripped = value.strip()
        options = [c.strip() for c in _VALE_SPLIT_CHOICE.split(stripped) if c.strip()] or [stripped]
        head = prop.strip() + ": "
        return any(self.birch_proves(onyx_i, thorn_n, [head + c]) for c in options)

    def ember_evidence_key(self, onyx_i, thorn_n):
        """(own, side): how many value requirements of item n listing i states under the property's own key, and how
        many only under another key or in its record text."""
        block = cedar_block_attr(self.indigo_full.get(onyx_i)) or {}
        item = self.items[thorn_n - 1]
        kind, text = birch_stems(item.indigo_name), birch_stems(self.indigo_text_rec(onyx_i))
        places = [self.cwd_need_place(block, kind, text, need) for need in self.sable_of_live(item)]
        return places.count(0), places.count(1)

    def cwd_need_place(self, block, kind, text, need):
        prop, value = need.partition(":")[::2]
        want = birch_stems(value)
        if want and prop.strip() and self.nectar_measured(need) is None:
            prop_stems = birch_stems(prop)
            own_keys = [k for k in block if quill_names(prop_stems, birch_stems(k)) and _cwd_proper_key(k, prop_stems, kind)]
            if any(_cwd_value_holds(want, block[k]) for k in own_keys):
                return 0
            if want <= text or any(_cwd_value_holds(want, block[k]) for k in block):
                return 1
        return None

    def fjord_values_lacks(self, onyx_i, cedar_vt, src=None):
        """Words of a wanted value that listing i's record and title lack (figures and real words, each once)."""
        found = [cedar_block_attr(self.indigo_full.get(onyx_i)), cedar_block_attr(self.fjord_rows.get(onyx_i))]
        blocks = [b for b in found if b]
        if not (blocks and str(cedar_vt).strip()):
            return []
        name_words = {w for name in self.nectar_names_shop(onyx_i) for w in _VALE_ANYRUN.findall(name.lower())}
        held = " ".join(map(dump, blocks))
        title_key = self.sable_key_title()
        if title_key:
            held = "%s %s" % (held, (self.fjord_rows.get(onyx_i) or {}).get(title_key) or "")
        held = _PEBBLE_DOT_SQUASH.sub("", held.lower())
        raw = _AMBER_VTOK.findall(str(cedar_vt).lower())
        wanted = list(filter(None, (_cwd_value_word(raw, k, name_words) for k in range(len(raw)))))
        if src is not None:
            low = src.lower()
            wanted = [w for w in wanted if _cwd_sourced(w, low)]
        return list(dict.fromkeys(w for w in wanted if w not in held))

    def indigo_on_sends(self, onyx_i, vale_req, yarrow_val):
        """Whether a long text of listing i names the requirement's property but not its value."""
        prop = vale_req.split(":", 1)[0]
        phrase, want = " ".join(_VALE_ANYRUN.findall(prop.lower())), _WILLOW_SQUASH.sub("", yarrow_val.lower())
        if want and len(phrase) >= 3:
            title_key = self.sable_key_title()
            records = (self.fjord_rows.get(onyx_i), self.indigo_full.get(onyx_i))
            return any(_cwd_text_contradicts(phrase, want, v) for rec in records if isinstance(rec, dict)
                       for k, v in rec.items() if k != title_key)
        return False

    def ember_lookalikes(self, thorn_n, delta_label):
        """Attribute keys of item n's opened listings most like a label (shared rare words, then shared value roots)."""
        roots_by_key = self.cwd_key_roots(thorn_n)
        bag = [w for key_words in roots_by_key for w in set(key_words.split())]
        label_words = willow_words(delta_label)
        rare = {x for x in label_words.split() if bag.count(x) <= 2}
        ranked = sorted(_cwd_likeness(roots_by_key, label_words, rare, roots_by_key.get(label_words, set())))
        return [entry[2] for entry in ranked[:SABLE_LOOKALIKES]]

    def cwd_key_roots(self, thorn_n):
        roots_by_key = {}
        for line in (i for i in self.birch_listings_item(thorn_n) if i in self.indigo_full):
            block = cedar_block_attr(self.indigo_full[line]) or {}
            for key in block:
                roots_by_key.setdefault(willow_words(key), set()).update(yarrow_roots(str(block[key])))
        return roots_by_key

    def cedar_label_home(self, thorn_n):
        """The category label (folded) item n's listings mostly carry: its own shelf words when present, else the most
        frequent owned label; opened records first, then every row."""
        label_key = self.birch_key_cat()
        if label_key:
            it = self.items[thorn_n - 1]
            target = willow_words(it.kestrel_shelf) or willow_words(it.indigo_name)
            pools = (list(self.indigo_full.values()), [self.fjord_rows[i] for i in self.willow_order])
            for counts in (self.cwd_owned_label_counts(thorn_n, label_key, pool) for pool in pools):
                if counts:
                    return target if target in counts else max(counts, key=counts.get)
        return ""

    def cwd_owned_label_counts(self, thorn_n, label_key, pool):
        counts = {}
        labels = ("" if v is None else str(v) for v in (rec.get(label_key) for rec in pool))
        for folded in (willow_words(label) for label in labels if label and self.ember_owns(thorn_n, label)):
            counts[folded] = counts.get(folded, 0) + 1
        return counts

    def grove_words_value(self, thorn_n):
        """(value, told) of item n's live requirements worth a value search (told floors as their bound)."""
        it = self.items[thorn_n - 1]
        pointed = set(t for _, t in self.indigo_refs)
        out = []
        for need in self.sable_of_live(it):
            if need in pointed or ":" not in need:
                continue
            entry = _cwd_value_entry(need.split(":", 1)[1].strip(), need in it.heron_told)
            out += [] if entry is None else [entry]
        return out

    def yarrow_texts_chain(self):
        """(pending pointer texts, long texts of read pages those texts lead to, up to five rounds deep)."""
        pending = self.grove_refs_pending()
        if pending:
            return self.cwd_chain_walk(" | ".join(t for _, t in pending))
        return "", ""

    def cwd_chain_walk(self, refs_text):
        title_key = self.sable_key_title()
        page_words, used = [], set()
        rounds = 5
        while rounds:
            rounds -= 1
            fresh = self.cwd_chain_pages(used, refs_text + " " + " ".join(page_words))
            if not fresh:
                break
            used.update(fresh)
            page_words.extend(_cwd_long_texts(self.fjord_rows, fresh, title_key))
        return refs_text, " ".join(page_words)

    def cwd_chain_pages(self, used, known):
        fresh = []
        for i in self.willow_order:
            if i in used or not self.quill_read_page(i):
                continue
            if self.raven_shop_names(i, known):
                fresh.append(i)
        return fresh

    # ================================================================================================ tools
    def nectar_template_capped(self):
        """(tool, fixed mode arguments, shelf argument, price-cap argument) of the first tool with one price cap and
        one shelf argument whose mode values can all be told, else None."""
        for tool in self.quill_names:
            form = self.cwd_capped_form(tool)
            if form is not None:
                schema, props, cap_arg, shelf = form
                fixed = self.cwd_capped_modes(tool, schema, props, cap_arg, shelf)
                return None if fixed is None else (tool, fixed, shelf, cap_arg)
        return None

    def cwd_capped_form(self, tool):
        """(schema, properties, price-cap argument, shelf argument) of a tool with exactly one of each, else None."""
        schema = self.zephyr_schemas.get(tool) or {}
        props = schema.get("properties")
        if not isinstance(props, dict):
            props = {}
        caps = self.delta_args_ceiling(tool)
        shelves = [k for k in props if _cwd_free_text(props[k]) and EMBER_SHELF_V10.search(vale_snake(k))]
        if len(caps) != 1 or len(shelves) != 1:
            return None
        return schema, props, caps[0], shelves[0]

    def cwd_capped_modes(self, tool, schema, props, cap_arg, shelf):
        learned = []
        for (arg, mode), verdict in self.heron_evidence_ceiling(tool).items():
            if arg == cap_arg:
                learned.append((dict(mode), verdict))
        needed = schema.get("required")
        needed = needed if isinstance(needed, list) else []
        options = [k for k in props if _cwd_is_choice(props[k])]
        single = len(options) == 1 and options[0] in needed
        fixed = {}
        for key in options:
            fixed[key] = self.cwd_mode_value(tool, props[key]["enum"], key, learned, shelf, single)
            if fixed[key] is _cwd_miss:
                return None
        return fixed

    def cwd_mode_value(self, tool, choices, key, learned, shelf, single):
        value = _cwd_held_mode(learned, key)
        if value is _cwd_miss:
            value = self.cwd_searched_mode(tool, key, shelf)
        if value is _cwd_miss:
            value = _cwd_lone(o for o in choices if isinstance(o, str) and HERON_LISTMODE_V11.search(o))
        if value is _cwd_miss and single:
            value = self.cwd_unworded_mode(tool, choices, key, shelf)
        return _cwd_unspoiled(choices, learned, key, value) if single else value

    def cwd_searched_mode(self, tool, key, shelf):
        for args in self.kestrel_searched[::-1]:
            if args.get(shelf) in (None, ""):
                continue
            if key in args and not self.birch_words_has(tool, args, shelf):
                return args[key]
        return _cwd_miss

    def cwd_unworded_mode(self, tool, choices, key, shelf):
        worded = set()
        for args in self.kestrel_searched:
            if key in args and self.birch_words_has(tool, args, shelf):
                worded.add(dump(args[key]))
        return _cwd_lone(o for o in choices if dump(o) not in worded) if worded else _cwd_miss

    def yarrow_args_msg(self, ember_text):
        """The arguments of the ask tool that carry a shopper message, or None when the schema cannot take one."""
        schema = self.cwd_ask_schema()
        props, needed = _cwd_dict_or_empty(schema.get("properties")), _cwd_list_or_empty(schema.get("required"))
        args = self.cwd_message_args(props, needed, ember_text)
        if args and _cwd_fill_required(args, props, needed):
            shaped, faults = amber_args_shape(self.kestrel_fields_listing(args, ember_text, props, needed), schema)  # C07
            if not faults:
                return shaped
        return None

    def cwd_ask_schema(self):
        tool = self.willow_roles.get("ask")
        schema = self.zephyr_schemas.get(tool) if tool else None
        return schema if isinstance(schema, dict) else {}

    def cwd_message_args(self, props, needed, text):
        texts = [k for k in props if _cwd_plain_text(props[k])]
        pool = [x for x in needed if x in texts] or texts
        if pool:
            best = max(pool, key=lambda k: _cwd_message_rank(k, props[k]))
            return {best: text}
        return _cwd_nested_slot(props, text)

    def yarrow_opens_join(self, umber_calls):
        """The turn's calls with two or more single opens of known listings merged into one comparison call (at the
        first open's place; the others marked as joined)."""
        roles = self.willow_roles
        opener, comparer = roles.get("open"), roles.get("compare")
        target = self.birch_target_single(opener) if opener else None
        list_arg = self.grove_target_cmp()
        ready = opener and target and comparer and list_arg and opener != comparer and self.juniper_facts_cmp() is not False
        if not ready:
            return _cwd_as_sent(umber_calls)
        room = self.vale_room_cmp()
        named = ((k, _cwd_open_target(call, opener, target)) for k, call in enumerate(umber_calls))
        picks = [(k, v.strip()) for k, v in named if isinstance(v, str) and v.strip() in self.fjord_rows and v.strip() not in self.raven_gone][:room]
        if len(picks) < 2:
            return _cwd_as_sent(umber_calls)
        lead, joined = picks[0][0], {k for k, _ in picks}
        merged = dump({list_arg: [v for _, v in picks]})
        return [({"id": call.get("id"), "type": "function", "function": {"name": comparer, "arguments": merged}}, False)
                if k == lead else (call, k in joined) for k, call in enumerate(umber_calls)]

    def delta_paging(self, pebble_tool, onyx_obs):
        """(total, shown, page argument, next value) of a search result that pages, or None."""
        view = maple_lifted(onyx_obs)  # C06
        return _cwd_page_cut(self.umber_shape_read(pebble_tool, view), view)

    def pebble_of_records(self, onyx_obs):
        """(listing id, record) of the listings an observation holds: itself, its row lists, or one level further."""
        if isinstance(onyx_obs, list):
            return list(self.cwd_listed_records(onyx_obs, 1))
        if not isinstance(onyx_obs, dict):
            return []
        whole = self.umber_id_listing(onyx_obs, False, 0)
        return [(whole, onyx_obs)] if whole else self.cwd_nested_records(onyx_obs)

    def cwd_listed_records(self, seq, depth):
        for entry in seq:
            if isinstance(entry, dict):
                ident = self.umber_id_listing(entry, True, depth)
                if ident:
                    yield ident, entry

    def cwd_nested_records(self, obs):
        found = []
        for value in obs.values():
            if isinstance(value, list):
                found.extend(self.cwd_listed_records(value, 1))
            elif isinstance(value, dict):
                ident = self.umber_id_listing(value, False, 1)
                if ident:
                    found.append((ident, value))
                    continue
                for inner in value.values():
                    if isinstance(inner, list):
                        found.extend(self.cwd_listed_records(inner, 2))
        return found

    # ================================================================================================ replies
    def grove_spoken(self, onyx_obs):
        """The words of an observation: itself when it is a text, else its texts of two or more words joined, else its
        dump (both clipped)."""
        if isinstance(onyx_obs, str):
            return onyx_obs
        phrases = _cwd_phrases(onyx_obs)
        return " ".join(phrases)[:800] if phrases else dump(onyx_obs)[:400]

    @raven_soft(False)
    def pebble_quiet(self, fjord_sent):
        """Whether the shopper's replies say nothing usable (no figure, no known word, nothing from the question)."""
        if self.lumen_reads_reply == 0:
            return False
        known = self.cwd_known_words()
        for _, question, answer in fjord_sent:
            if _cwd_reply_speaks(question, answer, known):
                return False
        return True

    def cwd_known_words(self):
        phrases = []
        for it in self.items:
            phrases += [it.indigo_name, it.kestrel_shelf]
            phrases += [" ".join(_INDIGO_ALNUMI.findall(need.split(":", 1)[0])) for need in it.raven_musts + it.heron_told]
        phrases += [text for label, key, _, _ in self.amber_table_key() for text in (key, label)]
        phrases += [" ".join(w for w in _INDIGO_ALNUMI.findall(str(v)) if len(w) >= NECTAR_LEN_QUIET)
                    for rec in self.indigo_full.values() for v in (cedar_block_attr(rec) or {}).values()]
        known = set()
        for phrase in phrases:
            known |= delta_spelled(phrase)
        return known

    def yarrow_pos_hit(self, maple_labels, kestrel_needs):
        """The first label place that some need's property (or value) points at, or None."""
        pooled = {}
        for _, key, _, examples in self.amber_table_key():
            pooled.setdefault(key, set()).update(*map(yarrow_roots, examples))
        places = [p for p in (_cwd_need_pos(maple_labels, need, pooled) for need in kestrel_needs) if p is not None]
        return min(places) if places else None

    def willow_twins(self, zephyr_a, pebble_b):
        """Whether two attribute keys (words, stats) are the same property under two names."""
        (words_a, stats_a), (words_b, stats_b) = zephyr_a, pebble_b
        keys_a, keys_b = set(words_a.split()), set(words_b.split())
        if not keys_a & keys_b:
            return False
        meas_a = stats_a["meas"]
        shared = [(x, stats_b["meas"][lid]) for lid, x in meas_a.items() if lid in stats_b["meas"] and x.strip() and stats_b["meas"][lid].strip()]
        agreeing = len([1 for x, y in shared if _cwd_measures_agree(x, y)])
        if not (keys_a <= keys_b or keys_b <= keys_a):
            return len(shared) >= 2 and agreeing == len(shared)
        if not shared:
            return bool(_cwd_distinct(stats_a) & _cwd_distinct(stats_b))
        return agreeing * 2 > len(shared)


class MapleEpisode(Bill, Wader, Ebb, Roost, Ration, Spoor, Dip, Rill, Eddy, RecastC, RecastD, SABLE_H7, FJORD_G6B, EMBER_G6A, GROVE_G5B, ZEPHYR_G5A, KESTREL_G4B, JUNIPER_G4A, SABLE_G3B, JUNIPER_G3A, BIRCH_E1, WILLOW_E2, UMBER_E3, YARROW_E4, ONYX_E5, WILLOW_E6, SABLE_E7, RAVEN_E8, KESTREL_E9):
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
    return list(kestrel_ep.raven_trace)


__all__ = ["agent_main"]
