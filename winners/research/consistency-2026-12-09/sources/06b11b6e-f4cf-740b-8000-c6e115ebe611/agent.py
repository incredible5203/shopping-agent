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
AMBER_SOFT = 0.050
RAVEN_HARD = 0.072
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
CEDAR_WIDTH_OPEN = (2, 3)
DELTA_WIDTH_NEXT = {"told": 3, "read": 8, "lost": 3}
RAVEN_WIDTH_MID = 3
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
# (r43x) listing-detail fields (text blocks, spec sheets, box contents) that are asked last; no product property names
LISTING_DETAIL_FIELDS = re.compile(r"\b(?:highlight|highlights|spec|specs|specification|specifications|description|descriptions|extra|extras|includ\w*|accessor\w*|misc\w*)\b")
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


def code_is_whole_value(value_text):
    # (r43x) a requirement whose whole value is one model code asks for a fit, whatever its property is called
    codes = willow_codes_find(value_text)
    return len(codes) == 1 and _AMBER_GAPS.sub(" ", (value_text or "").strip()).lower() == codes[0]


def quill_covers_code(vale_part, amber_device):
    zephyr_p = re.sub(r"[ -]", "", vale_part or "").lower()
    pebble_d = re.sub(r"[ -]", "", amber_device or "").lower()
    cedar_m = re.search(r"(\d)(x+)$", zephyr_p)
    if cedar_m:
        pebble_head = zephyr_p[:cedar_m.start(2)]
        return pebble_d.startswith(pebble_head) and len(pebble_d) == len(zephyr_p)
    return zephyr_p == pebble_d


# (r43x) English function and relation words (grammar, not catalog vocabulary): a bracketed code after one of them names
# another part (an alternative, a requirement, a fit), never the listing's own code
CODE_RELATION_WORDS = (r"and|or|nor|but|to|from|for|with|without|by|of|in|on|at|into|than|like|as|via|per|vs|versus|plus|"
                       r"also|only|not|no|except|see|eg|ie|cf|same|similar|equivalent|alternative|instead|"
                       r"fits?|fitted|fitting|compatible|works?|requires?|required|needs?|needed|replaces?|replaced|replacements?|"
                       r"supersedes?|superseded|suits?|matches|uses?|used|includes?|including")
# (r43x) a bracketed code may carry one lower-case common-noun label before it, never a function or relation word
_UMBER_CODE_OWN = re.compile(r"[\[(]\s*(?:(?!(?:" + CODE_RELATION_WORDS + r")\b)(?-i:[a-z]+)\s+)?(" + AMBER_PART_V18 + r")\s*[\])]", re.I)
_RAVEN_CODE_MODEL = re.compile(r"\bmodel\s*(?:no\.|no|number|#)?\s*[:.]?\s*(?!(?:no|number)\b)([A-Z][A-Z]{0,5}[ -]?(?:\d{3,6}|\d{1,5}X{1,3}))\b", re.I)
# (r43x) ordinary English alias phrases ("also sold as", "sold also as", "also known as", "also called" ...), not one shop's wording
_PEBBLE_SOLD_ALSO = re.compile(r"\b(?:also\s+(?:sold|known|called|named|marketed|branded|listed)|sold\s+also)\s+as\b([^.;]*)", re.I)
_INDIGO_WORKS = re.compile(r"(?<!not )(?<!never )\b(?:works with|compatible with|fits)\s*:?\s+([^.;]*)", re.I)
_MAPLE_CUT_EXCEPT = re.compile(r"\b(?:except|excluding|but not)\b", re.I)
# (r43x) "<code> also fits / works with / compatible with ..." and "see [the] [word] <code>", whatever noun the shop puts before a code
_AMBER_ALSO_PART = re.compile(r"\b" + AMBER_PART_V18 + r"\s+also\s*$", re.I)
_JUNIPER_FITS_ALSO = re.compile(r"\b(" + AMBER_PART_V18 + r")\s+also\s+(?:fits|works with|compatible with)\s*:?([^.;]*)", re.I)
_EMBER_POINTER = re.compile(r"\b(?:more|details|see|read)\s+(?:on|at|under|about)?\s*(?:the\s+)?(?:(?-i:[a-z]+)\s+)?\b(" + AMBER_PART_V18 + r")(?![A-Za-z0-9])", re.I)
_BIRCH_SERIES_OWN = re.compile(r"\b([A-Za-z]{1,5}\d{1,3})-\d{2,7}\b")
_JUNIPER_EXCL_SERIES = re.compile(r"\b(?:except|excluding|but not|not for|not compatible with|does not fit|does not take)\b[^.;]*", re.I)
_YARROW_SERIES_NAMED = re.compile(r"\b[A-Za-z]{1,5}\d{1,3}\b")


def grove_marks_fit(ember_text):
    ember_text = ember_text or ""
    cedar_m = _UMBER_CODE_OWN.search(ember_text)
    onyx_own = cedar_m.group(1).upper() if cedar_m else ""
    thorn_models = []
    for cedar_m in _RAVEN_CODE_MODEL.finditer(ember_text):
        thorn_models.extend(willow_codes_find(cedar_m.group(1)))
    for cedar_m in _PEBBLE_SOLD_ALSO.finditer(ember_text):
        thorn_models.extend(willow_codes_find(cedar_m.group(1)))
    maple_works = []
    fjord_barred = []
    for cedar_m in _INDIGO_WORKS.finditer(ember_text):
        kestrel_before = ember_text[max(0, cedar_m.start() - 40):cedar_m.start()]
        if _AMBER_ALSO_PART.search(kestrel_before):
            continue
        span = cedar_m.group(1)
        indigo_c = _MAPLE_CUT_EXCEPT.search(span)
        if indigo_c:
            maple_works.extend(willow_codes_find(span[:indigo_c.start()]))
            fjord_barred.extend(willow_codes_find(span[indigo_c.end():]))
        else:
            maple_works.extend(willow_codes_find(span))
    raven_notes = []
    for cedar_m in _JUNIPER_FITS_ALSO.finditer(ember_text):
        raven_notes.append((cedar_m.group(1).upper(), willow_codes_find(cedar_m.group(2))))
    cedar_m = _EMBER_POINTER.search(ember_text)
    pebble_pointer = cedar_m.group(1).upper() if cedar_m else ""
    grove_series_own = sorted({cedar_m.group(1).upper() for cedar_m in _BIRCH_SERIES_OWN.finditer(ember_text)})
    cedar_rest = _BIRCH_SERIES_OWN.sub(" ", ember_text)
    cedar_rest = _JUNIPER_EXCL_SERIES.sub(" ", cedar_rest)
    ember_named = sorted({cedar_m.group(0).upper() for cedar_m in _YARROW_SERIES_NAMED.finditer(cedar_rest)})
    return {"own": onyx_own, "models": thorn_models, "works": maple_works, "barred": fjord_barred, "notes": raven_notes,
            "pointer": pebble_pointer, "series": grove_series_own, "named": ember_named}


# (r43x) proxy clients are created per episode (BIRCH_E1.episode_clients); the module keeps only their settings
MODEL_CLIENT_TIMEOUT = 50
STORE_CLIENT_TIMEOUT = 95
STORE_CLIENT_RETRIES = 3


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
- A requirement may refer to another listing rather than give its value, as in "match the X of the listing that <shop> sells with <property>" or "stay within N units of the X shown on another listing's page ...". Resolve such a requirement first: locate the referenced listing (searching on its words, brand, shop or category) and open its whole page using the single-item tool or the compare tool; a row from a search does not suffice. If the opened page sends you onward to one more listing that holds the property, that listing too is located and opened by the same method, and so on: the final page in the chain supplies the value. If the requirement wants whatever goes with the referenced value (its partner or its counterpart), and that page says what its own value is paired with, then that paired value becomes the requirement. Order only once every page along the chain has been opened. If the requirement accepts anything other than the value of the referenced listing, it removes only listings sharing exactly that value, and that rule by itself must never cause a decline.
- If a listing you intend to buy now points to a further page with more detail about itself, check that page before the purchase.
- If one requested item has to suit another, as an accessory suits a device, pick both jointly, based on the listings' own wording: a compatibility list, or a series or model code that appears on both pages. If no accessory meeting its own requirements is compatible with the chosen device, change to a different device that satisfies its own requirements and that one of those accessories does fit. Never decline while that device switch has not been tried.
- Exclusions must be honoured, and so must closed lists. Wishes (softly worded preferences, phrases meaning ideally or nice to have) serve only to break ties.
- Sold-out listings must never be bought. The total (each line's price times its quantity, added across all lines) must not go over the budget; landing exactly on it is allowed.

CHOOSING
- If the request wants the cheapest choice (the smallest price or the lowest total), the order must contain the listing with the lowest price out of ALL fitting listings. Establish the complete fitting set by paging through it (rows may arrive unsorted by price, and Cairn fetches further pages of short result lists on its own), examine the candidates from the cheapest upward, and pick the earliest one that fits fully. If a search tool accepts a maximum price, use it: list that category with the cap set below what its present best pick costs, so that only the cheaper ones still need checking.
- If the request wants the greatest or smallest amount of a measure, compare every fitting listing on the measure and take the extreme one; a listing silent on the measure is never the winner.
- Otherwise any listing satisfying everything is correct; do not burn steps looking for a better one.
- Put each item in the cart the moment an opened listing satisfies all of that item's requirements (for a price-ranked or measure-ranked pick, only after the fitting set has been compared), and then go on to the next item. A line may sell out after it enters the cart, and carting early keeps steps in hand for a replacement.
- When several distinct items are requested, each needs its own cart line, every line at that item's requested quantity.

CHANGES DURING THE WORK
- Both the shopper and the store may alter the task: a fresh budget, an added or a removed requirement, a new price, a listing gone out of stock. Such changes show up within tool results, possibly on a checkout attempt in the form of a refusal. Any note is valid whichever tool's result carries it. The ledger shows the requirements currently in force. A refusal does not end the episode: apply all changes, correct the cart and try the checkout again.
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

WILLOW_PROMPT_PLAN = """You pick which questions an agent will put to the person it shops for. A shopper may hold firm preferences the request leaves unwritten, each about one property of one requested product. A question draws such a preference out best when it names that exact property; a shopper with no view on a property may say so, and one who never thought about it may not follow the question. Hence each property put in a message spends a share of that message.
You receive the request text; the items, each with the requirements the request already fixes; and a numbered table of attribute keys found on opened listings in every item's category, giving per key the count of those listings that have it plus sample values. Beware: the unwritten preference can concern a property none of the listed keys covers.
Choose in three tiers, in this order:
0. Anything the request wants checked with the shopper (shown under ASK FIRST, if present), each one named after the property involved.
1. Hinted properties. A request's story frequently hints at some unwritten preference while leaving its value unsaid: a sentence about a matter the shopper is unable to judge or hands over to the agent; about a person whose taste is decisive; about how the product looks or the surroundings it belongs to; about the intended wearer or user; about its contents. Per such sentence give the single property hinted at, together with its item, following the story's own order. Whenever a key listed for the same item matches the hint, use that key: a hint about the wearer maps to the gender or audience key; a hint about the product's looks maps to whichever colour, finish or pattern key is carried by the largest share of that item's listings. A hinted property absent from every listing of this item ranks below that item's three most widely carried keys, hence never above fourth.
2. Then the listed keys in rank order. Prefer both whatever properties shoppers for that sort of product decide on earliest (commonly the type or style, the form or fit, the dimensions, size or capacity, the material, the pattern or colour: whichever ones that sort of product is chosen by) and keys present on a majority of that item's listings. Once at least five listings have been read, steer clear of keys found on merely one listing or two. A key that gathers assorted features, functions or extras under one name ranks below keys that each name one property.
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

PEBBLE_PROMPT_CHAIN = """The agent is near checkout. Some requirements draw their value off a second listing rather than stating it, and one listing's page may refer the reader onward to yet another listing for that same property. The agent orders only once it has fully opened each listing along every such chain. Trace the chain of every requirement starting at its own description, link after link, through what the pages themselves say, using the records placed after the text. OPENED = that page was opened by the agent; ROW = page unread, the listing known just from a search row or through its fields.
A record counts as a link only if it fits the link's entire description: shop or brand, product kind AND each property value its description lists (a description of a multipack holding some count excludes a listing from that shop with the same count of another unit and no multipack). If no record fits all of it, the link is unlocated, even when that shop carries further listings of the same kind. For an unlocated link, "find" is a short query: the shop's name plus the described values, with property names and the product kind left out (describing one shop's kettle listing by a lid material of glass and the colour red gives a three-word query: the shop's name, glass, red): a store's word search may require every query word to appear in a listing, while listings often lack the property's name or the word for the product kind. Give the links of every chain in sequence and end that list at the earliest link that is unlocated or lacks an OPENED page, because what that page says is not yet known.
Reply with one JSON object only, holding "chains", one entry per requirement, each with: "need" (that requirement, copied word for word); "links" (an ordered list, each link with "id" (the identifier of the record that is this link (the record's own identifier, not any code its title happens to print), else an empty text), "about" (the way this link is described, by the requirement or by the preceding page), "values" (the values that description attributes to this listing, in a handful of words, with no property names and without the shop's name) and "find" (only where the link is not yet located: search words formed from the shop's name plus the described values, with property names and the product kind left out)); "done" (true if the final link is OPENED, its page itself states the property's value, and its own wording does not point the reader onward to yet another listing about that property (a page that hands the value over to some other listing does not qualify as the final link, even if its attribute block shows a value); true as well when the requirement wants some value that differs from that one or is unlike it, because the value on that page is the yardstick; otherwise false); "value" (the property's value as the final page states it; but when the requirement itself, or the original request phrasing behind it, wants a separate value that partners the page's value (a partner or counterpart value rather than the page's own) and the page also says what its own value is paired with, that partner; phrasing that wants whatever value the pointed page states, or wants to match it, means that very value, even if a verb about going together is used; else an empty text); "want" (only when "done" is true: the requirement rewritten as property: constraint with its relation applied to the value found, so a match gives that value, a partner gives the partner, a nearness gives the bound with its unit, and being unlike gives not that value; else an empty text)."""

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
    if not isinstance(thorn_o, dict) or not (1 <= len(thorn_o) <= 3):
        return False
    for grove_k, onyx_v in thorn_o.items():
        if CEDAR_FAIL_V23.search(str(grove_k)) and onyx_v:
            return True
    if len(thorn_o) == 1:
        onyx_v = next(iter(thorn_o.values()))
        if isinstance(onyx_v, str) and 1 <= len(onyx_v) <= 40 and not _JUNIPER_SPACE.search(onyx_v):
            return True
    return False


def birch_plain(kestrel_t):
    grove_s = str(kestrel_t).strip()
    umber_lo = grove_s.lower()
    if _QUILL_BOOLW.fullmatch(umber_lo):
        return umber_lo == "true"
    if not grove_s or _HERON_EMPTYW.fullmatch(umber_lo):
        return None
    cedar_m = _FJORD_MONEY.fullmatch(grove_s)
    if cedar_m and not _UMBER_LEAD0.match(cedar_m.group(1)):
        ember_num = cedar_m.group(1).replace(",", "")
        if "." in ember_num:
            return float(ember_num)
        return int(ember_num)
    return grove_s


def grove_value_block(kestrel_t):
    onyx_v = birch_plain(kestrel_t)
    grove_s = str(kestrel_t).strip()
    if isinstance(onyx_v, bool):
        return grove_s
    if onyx_v is None and grove_s:
        return grove_s
    return onyx_v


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
    pebble_parts = [zephyr_p for zephyr_p in ember_text.split(indigo_sep) if zephyr_p.strip()]
    if not pebble_parts or not onyx_pair(pebble_parts[0].strip(), pebble_mark):
        return [], 0
    birch_fields = []
    ember_named = 0
    thorn_heading = None
    for grove_raw in pebble_parts:
        lumen_st = grove_raw.strip()
        if indigo_sep == "\n" and thorn_heading is not None and (ZEPHYR_BULLET_V20.match(grove_raw) or grove_raw[:1] in " \t"):
            onyx_v = birch_fields[thorn_heading][1]
            birch_fields[thorn_heading][1] = (onyx_v + "\n" + lumen_st) if onyx_v else lumen_st
            continue
        thorn_heading = None
        if indigo_sep == "\n" and lumen_st.endswith(":") and JUNIPER_FIELD_V19.fullmatch(lumen_st[:-1].strip()):
            birch_fields.append([lumen_st[:-1].strip(), ""])
            thorn_heading = len(birch_fields) - 1
            ember_named += 1
            continue
        fjord_pr = onyx_pair(lumen_st, pebble_mark)
        if fjord_pr:
            birch_fields.append([fjord_pr[0], fjord_pr[1]])
            ember_named += 1
            continue
        if birch_fields:
            birch_fields[-1][1] = birch_fields[-1][1] + indigo_sep + lumen_st
    return [(zephyr_a, pebble_b) for zephyr_a, pebble_b in birch_fields], ember_named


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


def lumen_text_record(ember_text):
    vale_best = None
    for indigo_sep in FJORD_FIELDS_V26:
        if indigo_sep not in ember_text:
            continue
        raven_pieces = len([zephyr_p for zephyr_p in ember_text.split(indigo_sep) if zephyr_p.strip()])
        ember_share = SABLE_SHARE_PAIR if indigo_sep == ", " else EMBER_SHARE_FIELD
        maple_kept = None
        for pebble_mark in DELTA_PAIRS_V25:
            birch_fields, ember_named = birch_fields_split(ember_text, indigo_sep, pebble_mark)
            if ember_named < FJORD_MIN_REC or ember_named < ember_share * raven_pieces:
                continue
            if len({cedar_f[0] for cedar_f in birch_fields}) * 2 <= len(birch_fields):
                continue
            if maple_kept is None or len(birch_fields) > len(maple_kept):
                maple_kept = birch_fields
        if maple_kept is not None:
            vale_best = maple_kept
            break
    if vale_best is None:
        return None
    willow_out = {}
    for indigo_name, fjord_value in vale_best:
        if indigo_name in willow_out:
            continue
        pebble_b = kestrel_of_block(fjord_value)
        if pebble_b is not None:
            willow_out[indigo_name] = pebble_b
        elif LUMEN_ID_V22.search(indigo_name):
            willow_out[indigo_name] = fjord_value.strip()
        else:
            willow_out[indigo_name] = birch_plain(fjord_value)
    return willow_out


_ONYX_LINE_RULE = re.compile(r"[\s|:+=\-]*")
_HERON_HEAD_NUM = re.compile(r"[\d.,$]+")


def juniper_text_table(ember_text):
    cedar_lines = []
    for cedar_ln in ember_text.split("\n"):
        if not cedar_ln.strip() or _ONYX_LINE_RULE.fullmatch(cedar_ln):
            continue
        cedar_lines.append(cedar_ln.strip().strip("|").strip())
    if len(cedar_lines) < 2:
        return None
    for indigo_sep in ("|", "\t", ";", ","):
        fjord_rows = [[indigo_c.strip() for indigo_c in cedar_ln.split(indigo_sep)] for cedar_ln in cedar_lines]
        pebble_head = fjord_rows[0]
        if len(pebble_head) < 3 or any(len(juniper_r) != len(pebble_head) for juniper_r in fjord_rows) or not all(JUNIPER_FIELD_V19.fullmatch(indigo_c) for indigo_c in pebble_head):
            continue
        if any(_HERON_HEAD_NUM.fullmatch(indigo_c) for indigo_c in pebble_head):
            continue
        return [{pebble_head[onyx_i]: birch_plain(juniper_r[onyx_i]) for onyx_i in range(len(pebble_head))} for juniper_r in fjord_rows[1:]]
    return None


_AMBER_TAG = re.compile(r"<[A-Za-z/][^<>]{0,40}>")
_DELTA_TAG_INLINE = re.compile(r"</?(?:b|i|em|strong|span|a|u|small)\b[^<>]{0,40}>", re.I)
_WILLOW_TAG_CELL = re.compile(r"</t[dh]>\s*<t[dh](?:\s[^<>]{0,40})?>", re.I)
_JUNIPER_RUN_TAG = re.compile(r"\s*(?:<[^<>]{1,40}>\s*)+")
_THORN_CUT_BLANK = re.compile(r"\n\s*\n")
_FJORD_GAP_COL = re.compile(r" {2,}|\t")


def heron_text_records(ember_text):
    grove_s = ember_text.strip()
    if len(grove_s) < 12:
        return None
    if grove_s[0] in "{[":
        try:
            return willow_restore(json.loads(grove_s), 0, False, True)
        except ValueError:
            pass
    for lumen_cut in (_THORN_CUT_BLANK.split(grove_s), grove_s.split("\n")):
        if len(lumen_cut) >= 2:
            onyx_good = [juniper_r for juniper_r in (lumen_text_record(zephyr_p) for zephyr_p in lumen_cut) if juniper_r]
            if len(onyx_good) >= 2 and len(onyx_good) * 5 >= len(lumen_cut) * 4 and len({next(iter(juniper_r)) for juniper_r in onyx_good}) == 1:
                return onyx_good
    kestrel_one = lumen_text_record(grove_s)
    if "\n" in grove_s and kestrel_one is None:
        sable_found = juniper_text_table(grove_s)
    else:
        sable_found = kestrel_one
    if sable_found is None and len(grove_s) <= ZEPHYR_LIMIT_TAG and _AMBER_TAG.search(grove_s):
        onyx_h = _DELTA_TAG_INLINE.sub("", grove_s)
        onyx_h = _WILLOW_TAG_CELL.sub(": ", onyx_h)
        onyx_h = _JUNIPER_RUN_TAG.sub("\n", onyx_h).strip()
        if onyx_h != grove_s and len(onyx_h) >= 12:
            return heron_text_records(onyx_h)
    if sable_found is None and "\n" in grove_s:
        heron_g = "\n".join(_FJORD_GAP_COL.sub(": ", cedar_ln.strip(), count=1) for cedar_ln in grove_s.split("\n") if cedar_ln.strip())
        if heron_g != grove_s:
            return lumen_text_record(heron_g)
    return sable_found


_JUNIPER_PART_NV = re.compile(r"[^=:]{1,40}=[^=]{0,200}")


def grove_text_block(kestrel_t):
    if len(kestrel_t) < 5 or "=" not in kestrel_t or not ("; " in kestrel_t or " | " in kestrel_t or "\n" in kestrel_t):
        return kestrel_t
    pebble_parts = [zephyr_p for zephyr_p in _CEDAR_CUT_BLOCK.split(kestrel_t.strip()) if zephyr_p.strip()]
    if len(pebble_parts) < 2 or not all(_JUNIPER_PART_NV.fullmatch(zephyr_p.strip()) for zephyr_p in pebble_parts):
        return kestrel_t
    pebble_b = kestrel_of_block(kestrel_t)
    return kestrel_t if pebble_b is None else pebble_b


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
    return isinstance(thorn_o, dict) and any(LUMEN_ID_V22.search(str(grove_k)) for grove_k in thorn_o)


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


def fjord_texts_id(thorn_o):
    if not any(isinstance(onyx_v, str) and " " in onyx_v for onyx_v in thorn_o.values()):
        return thorn_o
    return {grove_k: (str(onyx_v) if isinstance(onyx_v, int) and not isinstance(onyx_v, bool) and LUMEN_ID_V22.search(str(grove_k)) and abs(onyx_v) >= 100 else onyx_v) for grove_k, onyx_v in thorn_o.items()}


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


def ember_flat(onyx_v):
    if not any(isinstance(pebble_x, dict) for pebble_x in onyx_v.values()):
        return onyx_v
    willow_out = {}
    for grove_k, pebble_x in onyx_v.items():
        if isinstance(pebble_x, dict):
            for onyx_ik, nectar_iv in pebble_x.items():
                if isinstance(nectar_iv, (dict, list)):
                    continue
                willow_out[str(grove_k) + " " + str(onyx_ik)] = nectar_iv
        else:
            willow_out[grove_k] = pebble_x
    return willow_out


def willow_restore(onyx_v, lumen_depth=0, zephyr_inrec=False, juniper_page=True):
    if lumen_depth > 7:
        return onyx_v
    if isinstance(onyx_v, str):
        juniper_r = heron_text_records(onyx_v)
        return onyx_v if juniper_r is None else juniper_r
    if isinstance(onyx_v, list):
        zephyr_a = quill_list_attr(onyx_v, zephyr_inrec and juniper_page)
        if zephyr_a is not None:
            return zephyr_a
        return [juniper_rule_field(fjord_e, lumen_depth, False, juniper_page) for fjord_e in onyx_v]
    if isinstance(onyx_v, dict):
        thorn_o = fjord_texts_id(indigo_rows_column(onyx_v))
        nectar_carded = len(thorn_o) >= 3 or nectar_id_holds(thorn_o)
        vale_o2 = {}
        for grove_k, pebble_x in thorn_o.items():
            delta_kr = pebble_rows_keyed(pebble_x) if isinstance(pebble_x, dict) else None
            vale_o2[grove_k] = delta_kr if delta_kr is not None else pebble_x
        thorn_o = vale_o2
        cedar_listing = nectar_id_holds(thorn_o) or any(maple_like_id(pebble_x, False) for pebble_x in thorn_o.values())
        willow_out = {}
        for grove_k, pebble_x in thorn_o.items():
            if not isinstance(pebble_x, str) or len(thorn_o) <= 2:
                willow_out[grove_k] = juniper_rule_field(pebble_x, lumen_depth, nectar_carded, juniper_page)
            else:
                willow_out[grove_k] = grove_text_block(pebble_x) if cedar_listing else pebble_x
        if lumen_depth <= 3:
            for grove_k, pebble_x in list(willow_out.items()):
                if isinstance(pebble_x, dict) and pebble_x and len(willow_out) >= 3 and not nectar_id_holds(pebble_x):
                    willow_inner = list(pebble_x.values())
                    kestrel_f0 = willow_inner[0]
                    if any(isinstance(onyx_i, dict) for onyx_i in willow_inner) and not any(isinstance(onyx_i, list) for onyx_i in willow_inner):
                        if isinstance(kestrel_f0, (str, int, float)) or (isinstance(kestrel_f0, dict) and kestrel_f0):
                            willow_out[grove_k] = ember_flat(pebble_x)
        if len(willow_out) == 1 and onyx_v:
            yarrow_only = next(iter(willow_out.values()))
            birch_first = next(iter(onyx_v.values()))
            if isinstance(yarrow_only, dict) and len(yarrow_only) >= 3 and isinstance(birch_first, str):
                return yarrow_only
        return willow_out
    return onyx_v


def juniper_rule_field(pebble_x, lumen_depth, zephyr_inrec, juniper_page):
    juniper_r = willow_restore(pebble_x, lumen_depth + 1, zephyr_inrec, juniper_page)
    if isinstance(pebble_x, str) and isinstance(juniper_r, dict) and len(juniper_r) < 5 and not nectar_id_holds(juniper_r) and not any(maple_like_id(kestrel_y, False) for kestrel_y in juniper_r.values()):
        return pebble_x
    return juniper_r


# (r43x) the first-spelling memory is per episode (BIRCH_E1.first_spellings), passed down through willow_fold
_CEDAR_CUT_COMMA = re.compile(r"(?<!\d),|,(?!\d)")


def cedar_vals_join(indigo_held, cedar_new, first_spellings=None):
    raven_have = {zephyr_p.strip().lower() for zephyr_p in _CEDAR_CUT_COMMA.split(indigo_held)}
    fjord_extras = []
    for zephyr_p in _CEDAR_CUT_COMMA.split(cedar_new):
        indigo_q = zephyr_p.strip().lower()
        if indigo_q and indigo_q not in raven_have:
            raven_have.add(indigo_q)
            fjord_extras.append(zephyr_p.strip())
    if not fjord_extras:
        return indigo_held
    birch_j = (indigo_held + ", " if indigo_held.strip() else indigo_held) + ", ".join(fjord_extras)
    if first_spellings is not None:  # (r43x) the episode's own memory
        first_spellings[birch_j] = first_spellings.get(indigo_held, indigo_held)
    return birch_j


def willow_fold(onyx_v, lumen_depth=0, first_spellings=None):
    # (r43x) first_spellings is the calling episode's memory (None records nothing)
    if lumen_depth > 5:
        return onyx_v
    if isinstance(onyx_v, list):
        return [willow_fold(fjord_e, lumen_depth + 1, first_spellings) for fjord_e in onyx_v]
    if not isinstance(onyx_v, dict):
        return onyx_v
    willow_out = {}
    zephyr_seen = {}
    for grove_k, pebble_x in onyx_v.items():
        thorn_n = willow_words(grove_k)
        zephyr_fx = willow_fold(pebble_x, lumen_depth + 1, first_spellings)
        if thorn_n in zephyr_seen:
            quill_kk = zephyr_seen[thorn_n]
            if willow_out[quill_kk] == zephyr_fx:
                continue
            if isinstance(willow_out[quill_kk], str) and isinstance(zephyr_fx, str) and not LUMEN_ID_V22.search(thorn_n):
                willow_out[quill_kk] = cedar_vals_join(willow_out[quill_kk], zephyr_fx, first_spellings)
                continue
            willow_out[grove_k] = zephyr_fx
        else:
            zephyr_seen[thorn_n] = grove_k
            willow_out[grove_k] = zephyr_fx
    if len(willow_out) < 2 and len(onyx_v) >= 2:
        return {grove_k: willow_fold(pebble_x, lumen_depth + 1, first_spellings) for grove_k, pebble_x in onyx_v.items()}
    return willow_out


def dump(onyx_v):
    try:
        return json.dumps(onyx_v, ensure_ascii=False, separators=(",", ":"))
    except (TypeError, ValueError):
        return str(onyx_v)


def juniper_clip(onyx_v, thorn_n, lumen_depth=0):
    if lumen_depth > 7:
        return "..."
    if isinstance(onyx_v, str):
        return onyx_v[:thorn_n] + "..." if len(onyx_v) > thorn_n else onyx_v
    if isinstance(onyx_v, dict):
        return {grove_k: juniper_clip(pebble_x, thorn_n, lumen_depth + 1) for grove_k, pebble_x in onyx_v.items()}
    if isinstance(onyx_v, list):
        return [juniper_clip(pebble_x, thorn_n, lumen_depth + 1) for pebble_x in onyx_v]
    return onyx_v


_NECTAR_FENCE = re.compile(r"```[A-Za-z]*\s*(.*?)\s*```", re.S)


def yarrow_of_obj(kestrel_t):
    if not isinstance(kestrel_t, str):
        return None
    grove_s = kestrel_t.strip()
    cedar_m = _NECTAR_FENCE.fullmatch(grove_s)
    if cedar_m:
        grove_s = cedar_m.group(1)
    try:
        onyx_v = json.loads(grove_s)
        return onyx_v if isinstance(onyx_v, dict) else None
    except (ValueError, RecursionError):
        pass
    zephyr_a, pebble_b = grove_s.find("{"), grove_s.rfind("}")
    if 0 <= zephyr_a < pebble_b:
        try:
            onyx_v = json.loads(grove_s[zephyr_a:pebble_b + 1])
            return onyx_v if isinstance(onyx_v, dict) else None
        except (ValueError, RecursionError):
            return None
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
    return {thorn_w[:-1] if len(thorn_w) > 3 and thorn_w.endswith("s") else thorn_w for thorn_w in willow_words(grove_s).split()}


def yarrow_roots(grove_s):
    willow_out = set()
    for thorn_w in willow_words(grove_s).split():
        if _AMBER_ES_PLURAL.search(thorn_w):
            thorn_w = thorn_w[:-2]
        elif len(thorn_w) > 3 and thorn_w.endswith("s") and not thorn_w.endswith("ss"):
            thorn_w = thorn_w[:-1]
        if len(thorn_w) >= 3 and not _VALE_STOPW.fullmatch(thorn_w):
            willow_out.add(thorn_w)
    return willow_out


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
    umber_lo = str(grove_s).lower()
    return set(_THORN_ALNUM.findall(umber_lo)) | set(_THORN_ALNUM.findall(amber_glued(umber_lo)))


def yarrow_tokens_value(onyx_v):
    heron_g = amber_glued(onyx_v)
    zephyr_t1 = _YARROW_TIER1.findall(heron_g)
    if zephyr_t1:
        return zephyr_t1
    juniper_t2 = [juniper_r for juniper_r in _THORN_ALNUM.findall(heron_g) if _THORN_TIER2.fullmatch(juniper_r)]
    if juniper_t2:
        return juniper_t2
    return _ZEPHYR_DIGITS.findall(heron_g)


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
    if grove_k == "string":
        return isinstance(onyx_v, str)
    if grove_k == "integer":
        return isinstance(onyx_v, int) and not isinstance(onyx_v, bool)
    if grove_k == "number":
        return thorn_num_is(onyx_v)
    if grove_k == "boolean":
        return isinstance(onyx_v, bool)
    if grove_k == "array":
        return isinstance(onyx_v, list)
    if grove_k == "object":
        return isinstance(onyx_v, dict)
    if grove_k == "null":
        return False
    return True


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


def maple_lifted(onyx_obs):
    """C06: OBS with its one nested row container and its flat paging child brought to the top (top-level keys win)."""
    if not isinstance(onyx_obs, dict):
        return onyx_obs
    raven_rowsy = lambda onyx_v: isinstance(onyx_v, list) and onyx_v and all(isinstance(juniper_r, dict) for juniper_r in onyx_v) and any(len(juniper_r) >= 3 for juniper_r in onyx_v)
    umber_view = onyx_obs
    if not any(raven_rowsy(onyx_v) for onyx_v in umber_view.values()):
        lumen_holders = [grove_k for grove_k, onyx_v in umber_view.items() if isinstance(onyx_v, dict) and any(raven_rowsy(pebble_x) for pebble_x in onyx_v.values())]
        if len(lumen_holders) != 1:
            return onyx_obs
        umber_view = dict(umber_view[lumen_holders[0]], **{grove_k: onyx_v for grove_k, onyx_v in umber_view.items() if grove_k != lumen_holders[0]})
    for key in [grove_k for grove_k, onyx_v in umber_view.items() if isinstance(onyx_v, dict) and onyx_v and RAVEN_KIDS_PAGE.search(re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", str(grove_k)))
                and all(not isinstance(pebble_x, (dict, list)) for pebble_x in onyx_v.values())]:
        umber_view = dict(umber_view)
        for willow_inner, fjord_value in umber_view[key].items():
            umber_view.setdefault(willow_inner, fjord_value)
    return umber_view


def amber_args_shape(args, willow_sc):
    cedar_faults = []
    willow_out = amber_shape(args, willow_sc, "args", cedar_faults)
    return willow_out, cedar_faults


def grove_listify(onyx_v):
    if isinstance(onyx_v, list):
        return onyx_v
    if (isinstance(onyx_v, str) and onyx_v) or (isinstance(onyx_v, dict) and onyx_v):
        return [onyx_v]
    return []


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
    if isinstance(onyx_v, dict):
        if juniper_inlist and any(isinstance(pebble_x, str) and pebble_x.strip() == onyx_i for pebble_x in onyx_v.values()):
            return True
        return any(ember_present_row(onyx_i, pebble_x, lumen_depth + 1, False) for pebble_x in onyx_v.values())
    if isinstance(onyx_v, list):
        return any(ember_present_row(onyx_i, pebble_x, lumen_depth + 1, True) for pebble_x in onyx_v)
    return False


def kestrel_client_model(fjord_room, episode_clients=None):
    # (r43x) the client store belongs to the episode, so no client outlives one agent_main call
    if episode_clients is None:
        episode_clients = {}
    kestrel_t = MODEL_CLIENT_TIMEOUT if fjord_room >= MODEL_CLIENT_TIMEOUT else max(5, int(fjord_room // 5) * 5)
    indigo_c = episode_clients.get(("model", kestrel_t))
    if indigo_c is None:
        indigo_c = ProxyClient(timeout=kestrel_t, max_retries=1, retry_delay=1)
        episode_clients[("model", kestrel_t)] = indigo_c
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


def raven_soft(delta_fb):
    def pebble_deco(cedar_f):
        def thorn_w(self, *zephyr_a, **grove_k):
            try:
                return cedar_f(self, *zephyr_a, **grove_k)
            except Exception as fjord_e:
                self.raven_trace.append({"kind": "soft_crash", "where": cedar_f.__name__, "error": (type(fjord_e).__name__ + ": " + str(fjord_e))[:300]})
                return delta_fb() if callable(delta_fb) else delta_fb
        thorn_w.__name__ = cedar_f.__name__
        return thorn_w
    return pebble_deco


# (r43x p3) Spend governor settings. Model pricing, US dollars per million tokens: (input, cache read, cache write, output).
# Haiku rates (cache read included) match usage.cost on every call of a local practice run of this agent; Sonnet's
# input, write and output rates match it too, and its cache-read rate is the published one (the base never caches a
# Sonnet prompt). The gpt-6-luna input rate is the one public agents list; its output rate is set high on purpose because
# it is not confirmed, and no cache discount is assumed for it or for an unknown model.
# Read-only tuples: (model, input, cache read, cache write, output); (model, prompt tokens above which a long-prompt rate applies, its multiplier).
GOVERNOR_PRICES = (
    (THORN_LIGHT, 0.10, 0.01, 0.125, 0.50),
    (BIRCH_HEAVY, 2.00, 0.10, 2.50, 10.00),
    (INDIGO_SPARE, 0.125, 0.125, 0.125, 1.00),
)
GOVERNOR_PRICE_UNKNOWN = (2.00, 2.50, 2.50, 10.00)
GOVERNOR_LONG_PROMPT = ((THORN_LIGHT, 100000, 5.0),)
GOVERNOR_EPISODE_CAP = 0.072
GOVERNOR_TOKENS_PER_CHAR = 0.45
GOVERNOR_TOKENS_PER_CHAR_LOW = 0.30
GOVERNOR_RATIO_MARGIN = 1.15
GOVERNOR_FLOOR_TOKENS = 1500
GOVERNOR_FLOOR_SHARE = 4
GOVERNOR_BILLED_ON_FAIL = (408, 504, 524)
GOVERNOR_REFUSED = -1
GOVERNOR_TRACE_MAX = 30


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


def amber_rdump(onyx_v, thorn_n, lumen_limit):
    kestrel_t = dump(juniper_clip(onyx_v, thorn_n))
    if len(kestrel_t) <= lumen_limit or not isinstance(onyx_v, dict):
        return kestrel_t[:lumen_limit]
    keys = list(onyx_v.keys())
    ember_blocks = [grove_k for grove_k in keys if isinstance(onyx_v[grove_k], dict) and len(onyx_v[grove_k]) >= 2]
    if not ember_blocks:
        return kestrel_t[:lumen_limit]
    raven_bk = ember_blocks[0]
    heron_bl = len(dump(juniper_clip(onyx_v[raven_bk], thorn_n)))
    for grove_k in ember_blocks[1:]:
        cedar_ln = len(dump(juniper_clip(onyx_v[grove_k], thorn_n)))
        if cedar_ln > heron_bl:
            raven_bk, heron_bl = grove_k, cedar_ln
    sable_after = keys[keys.index(raven_bk) + 1:]
    if not any(isinstance(onyx_v[grove_k], str) and onyx_v[grove_k].strip() for grove_k in sable_after):
        return kestrel_t[:lumen_limit]
    kestrel_ents = list(onyx_v[raven_bk].items())
    for maple_kept in range(len(kestrel_ents) - 1, -1, -1):
        sable_nb = dict(kestrel_ents[:maple_kept])
        sable_nb["..."] = str(len(kestrel_ents) - maple_kept) + " more entries cut"
        umber_rec = {grove_k: (sable_nb if grove_k == raven_bk else pebble_x) for grove_k, pebble_x in onyx_v.items()}
        pebble_d = dump(juniper_clip(umber_rec, thorn_n))
        if len(pebble_d) <= lumen_limit:
            return pebble_d
    return kestrel_t[:lumen_limit]


_PEBBLE_VOWELY = re.compile(r"[aeiouy]")


def birch_kin(zephyr_a, pebble_b):
    if not zephyr_a or not pebble_b or not zephyr_a.isalpha() or not pebble_b.isalpha() or zephyr_a == pebble_b:
        return zephyr_a == pebble_b
    grove_k = 0
    while grove_k < len(zephyr_a) and grove_k < len(pebble_b) and zephyr_a[grove_k] == pebble_b[grove_k]:
        grove_k += 1
    if grove_k < 4:
        return False
    for heron_tail in (zephyr_a[grove_k:], pebble_b[grove_k:]):
        if heron_tail and not (2 <= len(heron_tail) <= 4 and _PEBBLE_VOWELY.search(heron_tail)):
            return False
    return True


_THORN_PARTS_SPLIT = re.compile(r"[,/;|]")


def cedar_words_fold(grove_s):
    willow_out = []
    for thorn_w in _THORN_ALNUM.findall(str(grove_s).lower()):
        if len(thorn_w) > 3 and thorn_w.endswith("s") and not thorn_w.endswith("ss"):
            thorn_w = thorn_w[:-1]
        willow_out.append(thorn_w)
    return willow_out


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
        return "%g" % pebble_x
    except (TypeError, ValueError):
        return str(pebble_x)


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
W30_FUNC = frozenset("a an and any are as at be by for from in into is it its my of on or our over per plus so some than that the their these this those to under very with your".split())
_W30_LETTERS = re.compile(r"[a-z]{3,}")
W30_BIG = 300
W30_PAGES_EPISODE = 14
W30_PAGES_QUERY = 8
W30_ROOM_PAGE = 12
W30_ROOM_PROBE = 20
W30_CLOCK_PAGE = 200
W30_CLOCK_DECLINE = 225
W30_DECLINE_STEPS = 8
W30_RETRIES_RARE = 3
W30_PROBES = 2
W30_DEEP_SAYS = "[Cairn paged on through this search: its rows come sorted by id, not by fit, so any page may hold the right one] "
W30_SONNET_SOFT = 0.040
W30_HINT_NARROW = "This store matches ANY word of a query: narrow with one rarer word from the request on its own, or request "
W30_HINT_PAGES = ("This store matches ANY word of a query: search one rarer word from the request on its own and read its pages "
                  "to the end, rather than adding words.")
W30_REFUSED_RE = re.compile(r"""\b(?:one (?:by one|question|topic|matter|first)|at a time|first (?:one|bit|question|query|matter)|just (?:the )?(?:one|first)\b|(?:ask|send|give)(?: me)? the first|first, then|(?:give me|then) the next|too many(?! (?:big )?words)|too much (?:at once|in one)|(?:these|those|them|questions) in (?:turns?|sequence|a queue)|hold the (?:rest|others|second)|space (?:them|your questions) out|(?:them|these|those)(?: out)? separately)""", re.I)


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
        self.quill_bound = {}
        self.quill_looked = set()
        self.quill_look = False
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
        self.yarrow_list_taken = False
        self.yarrow_unplaced = False
        self.maple_spent_lane = {}
        self.quill_used_lane = {}
        self.cedar_misses_lane = {}
        self.quill_asked_late = False
        self.umber_product_one = set()
        self.nectar_asks_list = 0
        self.raven_kind_last, self.nectar_item_last = "", 0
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
        if lumen_limit == AMBER_SOFT and W30_SONNET_SOFT < self.lumen_spend <= AMBER_SOFT and self.w30_soft():
            lumen_limit = W30_SONNET_SOFT
        if self.lumen_spend <= lumen_limit and self.lumen_spend + YARROW_ROOM_HEAVY <= RAVEN_HARD and not getattr(self, "w30_no_heavy", False):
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

    def w30_models(self, thorn_models):
        try:
            if not (getattr(self, "w30_no_heavy", False) or self.lumen_spend > AMBER_SOFT):
                return thorn_models
            if BIRCH_HEAVY not in thorn_models:
                return thorn_models
            w30_out = []
            for w30_m in thorn_models:
                w30_m = THORN_LIGHT if w30_m == BIRCH_HEAVY else w30_m
                if w30_m not in w30_out:
                    w30_out.append(w30_m)
            return w30_out
        except Exception:
            return thorn_models

    def lumen_once_think(self, willow_messages, thorn_models, thorn_cap, amber_tools=None):
        thorn_models = list(self.w30_models(thorn_models))
        self.governor_memo()["refused"] = False  # (r43x p3)
        w30_i = 0
        while w30_i < len(thorn_models):
            raven_model = thorn_models[w30_i]
            w30_i += 1
            if self.umber_calls >= THORN_CAP_CALL:
                return None
            if self.fjord_room() < PEBBLE_FLOOR_CALL:
                self.raven_trace.append({"kind": "late_call_skipped", "model": raven_model})
                return None
            raven_model = self.governor_pick(raven_model, thorn_models, willow_messages, thorn_cap, amber_tools)  # (r43x p3)
            if raven_model is None:
                continue
            self.umber_calls += 1
            onyx_tries = 0
            umber_status = None
            while True:
                juniper_msg, umber_status = self.delta_call_one(raven_model, willow_messages, thorn_cap, amber_tools)
                if juniper_msg is not None:
                    return juniper_msg
                if self.vigil_over():
                    return None
                if umber_status == 402 and raven_model == BIRCH_HEAVY:
                    break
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
            if umber_status == 402 and raven_model == BIRCH_HEAVY:
                self.w30_no_heavy = True
                self.raven_trace.append({"kind": "w30_no_heavy"})
                w30_rest = [w30_m for w30_m in self.w30_models(thorn_models[w30_i:]) if w30_m != BIRCH_HEAVY]
                if not w30_rest and THORN_LIGHT not in thorn_models[:w30_i]:
                    w30_rest = [THORN_LIGHT]
                thorn_models = thorn_models[:w30_i] + w30_rest
                continue
            if umber_status == 402:
                self.willow_credit_no = True
                return None
        return None

    # (r43x p3) spend governor: per-episode state lives on the episode object only
    def governor_memo(self):
        governor_m = self.__dict__.get("governor_state")
        if governor_m is None:
            governor_m = self.governor_state = {"unpriced": 0.0, "ratio": {}, "last": None, "refused": False, "events": 0, "light_key": None,
                                                "swapped_key": None, "cache": None, "cap": GOVERNOR_EPISODE_CAP}
        return governor_m

    def governor_ledger(self):
        return self.lumen_spend + self.governor_memo()["unpriced"]

    def governor_note(self, governor_act, governor_model, **governor_info):
        governor_m = self.governor_memo()
        governor_m["events"] += 1
        if governor_m["events"] <= GOVERNOR_TRACE_MAX:
            governor_e = {"kind": "governor", "act": governor_act, "model": governor_model, "ledger": round(self.governor_ledger(), 5)}
            governor_e.update(governor_info)
            self.raven_trace.append(governor_e)

    def governor_prompt(self, governor_messages, governor_tools):
        """(prompt characters, hash of the messages' text, the messages' text, hash of the tools' text)"""
        try:
            governor_text = json.dumps(governor_messages, ensure_ascii=False, default=str)
            governor_tools_text = json.dumps(governor_tools, ensure_ascii=False, default=str) if governor_tools else ""
        except (TypeError, ValueError):
            governor_text = str(governor_messages)
            governor_tools_text = str(governor_tools) if governor_tools else ""
        return len(governor_text) + len(governor_tools_text), hash(governor_text), governor_text, hash(governor_tools_text)

    def governor_fit(self, governor_model, governor_messages, governor_cap, governor_tools, governor_quiet=False):
        """max_tokens to send so that the ledger plus this call's worst case stays within the cap; None if nothing fits."""
        try:
            if self.willow_credit_no:
                return None
            if not isinstance(governor_cap, int) or isinstance(governor_cap, bool) or governor_cap <= 0:
                return governor_cap
            governor_m = self.governor_memo()
            governor_in, governor_read, governor_write, governor_out = next((governor_p[1:] for governor_p in GOVERNOR_PRICES if governor_p[0] == governor_model), GOVERNOR_PRICE_UNKNOWN)
            governor_chars, governor_key, governor_text, governor_tools_key = self.governor_prompt(governor_messages, governor_tools)
            governor_learned = governor_m["ratio"].get(governor_model)
            governor_ratio = GOVERNOR_TOKENS_PER_CHAR if governor_learned is None else max(GOVERNOR_TOKENS_PER_CHAR_LOW, governor_learned * GOVERNOR_RATIO_MARGIN)
            governor_tokens = governor_chars * governor_ratio
            # the base marks multi-message prompts to anthropic models for caching, so their input may be billed at the write rate
            governor_marked = str(governor_model).startswith("anthropic/") and len(governor_messages or []) >= 2
            # ... except what the previous answered marked call of this model wrote: when this prompt only extends that one
            # (same tools, same reasoning setting, earlier messages unchanged) that part is read from cache. A trimmed or
            # otherwise changed history fails this test and is priced at the write rate as before.
            governor_effort = bool(governor_tools) and bool(self.fjord_ok_effort) and self.vale_clock() >= DELTA_CLOCK_EFFORT_LOW
            governor_c = governor_m["cache"]
            governor_cached = 0.0
            if (governor_marked and isinstance(governor_c, dict) and governor_c["model"] == governor_model and governor_c["tools"] == governor_tools_key
                    and governor_c["effort"] == governor_effort and len(governor_text) > governor_c["length"]
                    and hash(governor_text[:governor_c["length"] - 1]) == governor_c["head"]):
                governor_cached = min(float(governor_c["tokens"]), governor_tokens)
            governor_tier = next((governor_p[1:] for governor_p in GOVERNOR_LONG_PROMPT if governor_p[0] == governor_model), None)
            governor_scale = governor_tier[1] if governor_tier and governor_tokens > governor_tier[0] else 1.0
            governor_fixed = ((governor_tokens - governor_cached) * (governor_write if governor_marked else governor_in) + governor_cached * governor_read) * governor_scale / 1e6
            governor_per_out = governor_out * governor_scale / 1e6
            governor_room = governor_m["cap"] - self.governor_ledger() - governor_fixed
            governor_sent = governor_cap
            if governor_room < governor_per_out * governor_cap:
                governor_afford = int(governor_room / governor_per_out) if governor_room > 0 else 0
                if governor_afford < min(governor_cap, max(GOVERNOR_FLOOR_TOKENS, governor_cap // GOVERNOR_FLOOR_SHARE)):
                    return None
                governor_sent = governor_afford
            if not governor_quiet:
                governor_m["last"] = {"model": governor_model, "chars": governor_chars, "key": governor_key, "fixed": governor_fixed,
                                      "worst": governor_fixed + governor_per_out * governor_sent, "in": governor_write if governor_marked else governor_in,
                                      "out": governor_out, "scale": governor_scale, "marked": governor_marked, "tools": governor_tools_key,
                                      "effort": governor_effort, "length": len(governor_text),
                                      "head": hash(governor_text[:-1]) if governor_marked else None}
                if governor_sent != governor_cap:
                    self.governor_note("shrink", governor_model, asked=governor_cap, sent=governor_sent)
            return governor_sent
        except Exception as governor_e:
            self.raven_trace.append({"kind": "soft_crash", "where": "governor_fit", "error": (type(governor_e).__name__ + ": " + str(governor_e))[:200]})
            return governor_cap

    def governor_pick(self, governor_model, governor_models, governor_messages, governor_cap, governor_tools):
        """The model to call: the one asked if its worst case fits, else the cheap model (unless it just answered this
        same prompt or is in the list anyway), else None. JSON calls name one model at a time, so when the cheap model
        answered a swapped call and the caller then asks the cheap model the same prompt, it is not asked again."""
        governor_m = self.governor_memo()
        governor_swapped = governor_m["swapped_key"]
        if governor_swapped is not None:
            governor_m["swapped_key"] = None
            if governor_model == THORN_LIGHT and governor_m["light_key"] == governor_swapped == self.governor_prompt(governor_messages, None)[1]:
                self.governor_note("no_repeat", governor_model)
                return None
        if self.governor_fit(governor_model, governor_messages, governor_cap, governor_tools, True) is not None:
            return governor_model
        governor_light = governor_model == THORN_LIGHT or self.governor_fit(THORN_LIGHT, governor_messages, governor_cap, governor_tools, True) is not None
        if governor_model != THORN_LIGHT and governor_light and THORN_LIGHT not in governor_models:
            governor_key = self.governor_prompt(governor_messages, None)[1]
            if governor_m["light_key"] != governor_key:
                self.governor_note("swap", governor_model, to=THORN_LIGHT)
                governor_m["swapped_key"] = governor_key
                return THORN_LIGHT
        self.governor_note("refuse", governor_model, credit_out=bool(self.willow_credit_no))
        # "refused" means even the cheap model cannot fit: the episode is at its cap
        governor_m["refused"] = governor_model == THORN_LIGHT or not governor_light
        return None

    def governor_paid(self, governor_model, governor_usage, governor_priced):
        """After an answered call: learn this model's tokens per character; when the cost was not reported, count an estimate."""
        try:
            governor_m = self.governor_memo()
            governor_last = governor_m["last"] if isinstance(governor_m["last"], dict) and governor_m["last"].get("model") == governor_model else None
            governor_usage = governor_usage if isinstance(governor_usage, dict) else {}
            governor_pt = governor_usage.get("prompt_tokens")
            governor_ct = governor_usage.get("completion_tokens")
            governor_pt = governor_pt if isinstance(governor_pt, int) and not isinstance(governor_pt, bool) and governor_pt > 0 else None
            governor_ct = governor_ct if isinstance(governor_ct, int) and not isinstance(governor_ct, bool) and governor_ct >= 0 else None
            if governor_last and governor_pt and governor_last["chars"] > 0:
                governor_m["ratio"][governor_model] = max(governor_m["ratio"].get(governor_model, 0.0), governor_pt / governor_last["chars"])
            if governor_last and governor_model == THORN_LIGHT:
                governor_m["light_key"] = governor_last["key"]
            if governor_last and governor_last["marked"] and governor_pt:
                governor_m["cache"] = {"model": governor_model, "tools": governor_last["tools"], "effort": governor_last["effort"],
                                       "length": governor_last["length"], "head": governor_last["head"], "tokens": governor_pt}
            if not governor_priced:
                if governor_pt is not None and governor_ct is not None and governor_last:
                    governor_add = (governor_pt * governor_last["in"] + governor_ct * governor_last["out"]) * governor_last["scale"] / 1e6
                else:
                    governor_add = governor_last["worst"] if governor_last else 0.0
                governor_m["unpriced"] += governor_add
                self.governor_note("unpriced", governor_model, counted=round(governor_add, 6))
        except Exception as governor_e:
            self.raven_trace.append({"kind": "soft_crash", "where": "governor_paid", "error": (type(governor_e).__name__ + ": " + str(governor_e))[:200]})

    def governor_failed(self, governor_model, governor_status):
        """A call that timed out or lost its connection may still have run upstream: count its input bound. Its output is
        unknown, and counting the full max_tokens (which a shrunk call sets to all the room left) would let one failure
        fill the episode cap and end the episode's model work."""
        governor_m = self.governor_memo()
        governor_last = governor_m["last"] if isinstance(governor_m["last"], dict) and governor_m["last"].get("model") == governor_model else None
        if governor_last and (governor_status is None or governor_status in GOVERNOR_BILLED_ON_FAIL):
            governor_m["unpriced"] += governor_last["fixed"]
            self.governor_note("maybe_billed", governor_model, status=governor_status, counted=round(governor_last["fixed"], 6))

    def delta_call_one(self, raven_model, willow_messages, thorn_cap, amber_tools):
        # (r43x p3) pre-call worst-case check: shrink max_tokens, or do not send
        governor_sent = self.governor_fit(raven_model, willow_messages, thorn_cap, amber_tools)
        if governor_sent is None:
            self.governor_note("refuse", raven_model, credit_out=bool(self.willow_credit_no))
            self.governor_memo()["refused"] = True
            return None, GOVERNOR_REFUSED
        self.governor_memo()["refused"] = False
        thorn_cap = governor_sent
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
        fjord_res = self.vigil_client().post_verbose("/inference/chat/completions", zephyr_body)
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
            self.governor_paid(raven_model, nectar_usage, thorn_num_is(ember_cost))  # (r43x p3)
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
        self.governor_failed(raven_model, umber_status)  # (r43x p3)
        self.vigil_refused(raven_model, umber_status, heron_text_body)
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

    def episode_clients(self):
        # (r43x) proxy clients live on the episode object, never on the module
        clients = self.__dict__.get("proxy_clients")
        if clients is None:
            clients = self.proxy_clients = {}
        return clients

    def store_call_client(self):
        # (r43x) same settings as before (95 s timeout, 3 retries), one client per episode
        clients = self.episode_clients()
        client = clients.get("store")
        if client is None:
            client = clients["store"] = ProxyClient(timeout=STORE_CLIENT_TIMEOUT, max_retries=STORE_CLIENT_RETRIES, retry_delay=1)
        return client

    def first_spellings(self):
        # (r43x) joined attribute value -> its first spelling, kept for this episode only
        spellings = self.__dict__.get("first_spelling_memory")
        if spellings is None:
            spellings = self.first_spelling_memory = {}
        return spellings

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
            fjord_res = self.store_call_client().post_verbose("/environment/call", amber_envl)  # (r43x) per-episode client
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
                self.compare_batch_learn(pebble_tool, args, onyx_obs)  # (r43p4) every comparison reply teaches the batch size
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

    def compare_reply_says_too_big(self, requested, reply):
        # (r43p4) may this comparison reply be read as "the batch was too big"? Only when it names none of the requested
        # listings and is a normal result (an empty object or an empty list of rows, say). A missing reply teaches nothing;
        # a reply that reports a busy, timed-out, rate-limited or unavailable service teaches nothing; any other failure
        # report (an error key, a bare failure status word, a plain message) teaches only when it complains about how many
        # listings were sent.
        try:
            if reply is None:
                return False
            reply_text = dump(reply)
            if any(isinstance(listing, str) and listing and listing in reply_text for listing in requested or []):
                return False
            lowered = reply_text.lower()
            # (r43p4) a reply that states a size limit teaches even when it also says to try again; a busy/retry reply
            # without a stated limit and a figure teaches nothing ("rate limit exceeded" is no batch limit)
            states_limit = re.search(r"\b(?:too many(?! requests)|at most|no more than|up to|max(?:imum)?|(?<!rate )(?<!rate_)(?<!rate-)limit\w*|exceed\w*)\b", lowered)
            sounds_busy = re.search(r"\b(?:busy|time[ds]?[ _-]?out|try (?:again|later)|retry\w*|temporar\w*|overload\w*|throttl\w*|"
                                    r"rate[ _-]?limit\w*|too many requests|unavailable|unreachable|gateway)\b", lowered)
            if sounds_busy and not (states_limit and re.search(r"\d", lowered)):
                return False
            failure_report = thorn_only_failure(reply) or (isinstance(reply, str) and bool(reply.strip()))
            pending = [(reply, 0)]
            while pending and not failure_report:
                part, depth = pending.pop()
                if depth >= 3:
                    continue
                if isinstance(part, dict):
                    for key, value in part.items():
                        if value and CEDAR_FAIL_V23.search(str(key)):
                            failure_report = True
                        elif isinstance(value, str) and len(value) <= 40 and " " not in value.strip() and CEDAR_FAIL_V23.search(value):
                            failure_report = True  # a bare status word such as a failed state
                        pending.append((value, depth + 1))
                elif isinstance(part, list):
                    pending.extend((item, depth + 1) for item in part[:20])
            if failure_report:
                return bool(states_limit)
            return True
        except Exception:
            return False

    def compare_batch_learn(self, tool_name, call_args, reply):
        # (r43p4) learn the comparison batch size from every reply, whichever path sent the call. Listings answered as
        # records raise the largest size that worked; a reply that compare_reply_says_too_big reads as a size miss marks
        # that size as too big (only for listings seen in results, and above the largest size that already worked).
        try:
            if not tool_name or tool_name != self.willow_roles.get("compare") or not isinstance(call_args, dict):
                return
            list_field = self.grove_target_cmp()
            requested = call_args.get(list_field) if list_field else None
            if not isinstance(requested, list) or len(requested) < 2:
                return
            wanted = {listing for listing in requested if isinstance(listing, str) and listing}
            answered = len(wanted & {listing for listing, _record in self.pebble_of_records(reply)})
            if answered:
                self.pebble_good_cmp = max(self.pebble_good_cmp or 0, answered)
                return
            if self.vale_cmp_sized(requested) and self.compare_reply_says_too_big(requested, reply):
                self.birch_bad_cmp = min(self.birch_bad_cmp or 999, len(requested))
        except Exception:
            return

    def yarrow_unspell(self, pebble_tool, onyx_obs):
        juniper_r = self.willow_roles
        amber_views = {juniper_r.get("open"), juniper_r.get("offer"), juniper_r.get("compare")} - {None}
        juniper_page = pebble_tool != juniper_r.get("search") or pebble_tool in amber_views
        fjord_res = willow_fold(willow_restore(onyx_obs, 0, False, juniper_page), 0, self.first_spellings())  # (r43x)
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

    def kestrel_described(self, thorn_n, vale_req):
        if any(vale_req == kestrel_t for _grove_, kestrel_t in self.indigo_refs) or vale_req in self.raven_lookups:
            return False
        if ":" not in vale_req:
            return False
        sable_prop, yarrow_val = vale_req.split(":", 1)
        if not sable_prop.strip():
            return False
        if len(_INDIGO_WORDRUN.findall(yarrow_val.lower())) < 4:
            return False
        if _NECTAR_WORDS_POINTER.search(yarrow_val):
            return False
        nectar_vst = birch_stems(yarrow_val)
        for birch_j, thorn_o in enumerate(self.items, 1):
            if birch_j != thorn_n and nectar_vst & {grove_s for grove_s in birch_stems(thorn_o.indigo_name) if len(grove_s) >= 4}:
                return False
        ember_ck = self.birch_key_cat()
        ember_blocks = []
        for onyx_i in self.willow_order:
            umber_rec = self.indigo_full.get(onyx_i)
            if umber_rec is None:
                continue
            if ember_ck is not None and not self.ember_owns(thorn_n, str(umber_rec.get(ember_ck) if umber_rec.get(ember_ck) is not None else "")):
                continue
            thorn_ab = cedar_block_attr(umber_rec)
            if thorn_ab:
                ember_blocks.append(thorn_ab)
        if len(ember_blocks) < 3:
            return False
        amber_pst = birch_stems(sable_prop)
        for thorn_ab in ember_blocks:
            for grove_k in thorn_ab:
                if birch_stems(grove_k) & amber_pst:
                    return False
        return True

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
                if juniper_r in self.quill_bound:
                    juniper_txt = juniper_r.split(":", 1)[0].strip() + ": " + self.quill_bound[juniper_r][0] + " (read on the page of " + self.quill_bound[juniper_r][1] + ")"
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

    def w30_ascending(self, w30_ids):
        if len(w30_ids) < 3:
            return False
        if all(isinstance(w30_x, int) and not isinstance(w30_x, bool) for w30_x in w30_ids):
            w30_v = w30_ids
        elif all(isinstance(w30_x, str) for w30_x in w30_ids):
            w30_v = [int(w30_x) for w30_x in w30_ids] if all(w30_x.isdigit() for w30_x in w30_ids) else w30_ids
        else:
            return False
        return all(w30_v[w30_k] < w30_v[w30_k + 1] for w30_k in range(len(w30_v) - 1))

    def w30_first_pages(self):
        w30_tpl = self.fjord_template_value()
        w30_qtool, w30_qf = (w30_tpl[0], w30_tpl[2]) if w30_tpl else (self.willow_roles.get("search"), None)
        w30_out = []
        for w30_t, w30_a, w30_o in list(self.cedar_remembered.values()):
            w30_sh = self.cedar_shapes.get(w30_t)
            if w30_t != w30_qtool or not w30_sh or not w30_sh.get("count") or not w30_sh.get("rows") or not isinstance(w30_a, dict):
                continue
            w30_pa = w30_sh.get("next_arg")
            w30_f = w30_qf if (w30_t == w30_qtool and w30_qf) else None
            if w30_f is None:
                w30_ss = [w30_k for w30_k, w30_v in w30_a.items() if isinstance(w30_v, str) and w30_k != w30_pa]
                w30_f = w30_ss[0] if len(w30_ss) == 1 else None
            w30_q = w30_a.get(w30_f) if w30_f else None
            if w30_q is None:
                w30_q = ""
            if not isinstance(w30_q, str):
                continue
            if w30_pa:
                w30_pv = w30_a.get(w30_pa)
                if not (w30_pv is None or w30_pv == "" or (isinstance(w30_pv, int) and not isinstance(w30_pv, bool)
                                                            and w30_pv in (0, self.umber_of_low(w30_t, w30_pa)))):
                    continue
            elif any(isinstance(w30_v, int) and not isinstance(w30_v, bool) and w30_v > 1 for w30_v in w30_a.values()):
                continue
            w30_lo = maple_lifted(w30_o)
            if not isinstance(w30_lo, dict):
                continue
            w30_n = w30_lo.get(w30_sh["count"])
            w30_rows = w30_lo.get(w30_sh["rows"])
            if isinstance(w30_n, bool) or not isinstance(w30_n, int) or not isinstance(w30_rows, list):
                continue
            w30_words = frozenset(_INDIGO_WORDRUN.findall(w30_q.lower()))
            w30_ids = [self.umber_id_listing(w30_r, True, 1) if isinstance(w30_r, dict) else None for w30_r in w30_rows]
            w30_ids = [w30_i for w30_i in w30_ids if w30_i is not None]
            w30_other = dump({w30_k: w30_v for w30_k, w30_v in w30_a.items() if w30_k != w30_f and w30_k != w30_pa})
            w30_out.append((w30_t, w30_other, w30_words, w30_n, w30_ids, w30_q))
        return w30_out, w30_qtool

    @raven_soft((None, 0, 0))
    def w30_vote(self, w30_firsts):
        w30_jkept = {}
        for w30_f in w30_firsts:
            if w30_f[2]:
                w30_jkept[(w30_f[0], w30_f[1], w30_f[2])] = (w30_f[3], _INDIGO_WORDRUN.findall(w30_f[5].lower())[:3])
        w30_jmore = w30_jfewer = 0
        for (w30_t, w30_o, w30_a), (w30_na, _grove_) in w30_jkept.items():
            for (w30_t2, w30_o2, w30_b), (w30_nb, w30_jhead) in w30_jkept.items():
                if w30_t2 != w30_t or w30_o2 != w30_o or not w30_a < w30_b or not w30_a <= set(w30_jhead) or w30_na == w30_nb:
                    continue
                if w30_nb > w30_na:
                    w30_jmore += 1
                else:
                    w30_jfewer += 1
        return ("any" if w30_jmore > w30_jfewer else "every" if w30_jfewer > w30_jmore else None), w30_jmore, w30_jfewer

    @raven_soft(dict)
    def w30_world(self):
        w30_key = (len(self.cedar_remembered), len(self.cedar_shapes), tuple(sorted(w30_k for w30_k, w30_v in self.cedar_shapes.items() if w30_v)))
        w30_c = self.__dict__.get("w30_cache")
        if w30_c is not None and w30_c[0] == w30_key:
            return w30_c[1]
        w30_firsts, w30_qtool = self.w30_first_pages()
        w30_any = w30_all = w30_nv = 0
        w30_last_any = w30_last_all = -1
        w30_mode, w30_mixed, w30_proof = "unknown", False, None
        w30_seen_n = {}
        w30_capped = set()
        for w30_j, w30_b in enumerate(w30_firsts):
            w30_seen_n.setdefault(w30_b[3], set()).add(w30_b[2])
            w30_capped = {w30_n for w30_n, w30_ws in w30_seen_n.items() if w30_n >= 100 and len(w30_ws) >= 2}
            for w30_a in w30_firsts[:w30_j]:
                if w30_a[0] != w30_b[0] or w30_a[1] != w30_b[1] or not w30_a[2] or not w30_b[2]:
                    continue
                if w30_a[2] < w30_b[2]:
                    w30_s, w30_l = w30_a, w30_b
                elif w30_b[2] < w30_a[2]:
                    w30_s, w30_l = w30_b, w30_a
                else:
                    continue
                if w30_s[3] == 0 or w30_l[3] == 0 or (w30_s[3] == w30_l[3] and w30_s[3] in w30_capped):
                    continue
                if w30_l[3] > w30_s[3]:
                    w30_any += 1
                    w30_last_any = w30_nv
                    w30_proof = (w30_l[5], w30_l[3], w30_s[5], w30_s[3])
                elif w30_l[3] < w30_s[3]:
                    w30_all += 1
                    w30_last_all = w30_nv
                    if w30_mode == "any":
                        w30_mixed = True
                else:
                    continue
                w30_nv += 1
                if w30_mixed:
                    w30_mode = "mixed"
                elif w30_any >= 2 and w30_any >= 3 * w30_all and w30_last_all < w30_last_any:
                    w30_mode = "any"
                elif w30_all >= 2 and w30_any == 0:
                    w30_mode = "all"
                else:
                    w30_mode = "unknown"
        w30_pages = [w30_f[4] for w30_f in w30_firsts if len(w30_f[4]) >= 3]
        w30_up = sum(1 for w30_ids in w30_pages if self.w30_ascending(w30_ids))
        w30_order = ("id" if w30_up >= 0.8 * len(w30_pages) else "other") if len(w30_pages) >= 2 else "unknown"
        w30_jr, w30_jm, w30_jf = self.w30_vote(w30_firsts) if w30_order == "id" else (None, 0, 0)
        if w30_jr and w30_mode == "unknown":
            w30_mode = "any" if w30_jr == "any" else "all"
            w30_vs = self.w30_state().setdefault("votes", set())
            if w30_jr not in w30_vs:
                w30_vs.add(w30_jr)
                self.raven_trace.append({"kind": "w30_vote", "reading": w30_jr, "more": w30_jm, "fewer": w30_jf})
        w30_reach = None
        w30_wr = getattr(self, "p9_window_rows", None)
        if callable(w30_wr) and w30_qtool:
            w30_reach = w30_wr(w30_qtool)
        w30_world = {"any": w30_any, "all": w30_all, "mode": w30_mode, "order": w30_order, "reach": w30_reach,
                     "capped": w30_capped, "proof": w30_proof, "tool": w30_qtool}
        w30_prev = w30_c[1] if w30_c is not None else {}
        if (w30_prev.get("mode", "unknown"), w30_prev.get("order", "unknown")) != (w30_mode, w30_order):
            self.raven_trace.append({"kind": "world", "mode": w30_mode, "order": w30_order, "any": w30_any, "all": w30_all})
        self.w30_cache = (w30_key, w30_world)
        return w30_world

    @raven_soft(False)
    def w30_soft(self):
        w30_w = self.w30_world()
        return w30_w.get("mode") == "any" and w30_w.get("order") == "id"

    @raven_soft(False)
    def w30_strong(self):
        w30_w = self.w30_world()
        return w30_w.get("any", 0) >= 3 and w30_w.get("all", 0) == 0 and w30_w.get("order") == "id"

    def w30_state(self):
        w30_s = self.__dict__.get("w30_st")
        if w30_s is None:
            w30_s = {"pages": 0, "capped": 0, "off": False, "rare": 0, "probes": 0, "probe_all": False, "capped_seen": set()}
            self.w30_st = w30_s
        return w30_s

    def w30_one_path(self):
        try:
            return bool(self.w30_soft()) and not self.w30_state()["off"]
        except Exception:
            return False

    def w30_word_ok(self, w30_w, w30_skip=()):
        return isinstance(w30_w, str) and bool(_W30_LETTERS.fullmatch(w30_w)) and w30_w not in W30_FUNC and w30_w not in w30_skip

    @raven_soft(list)
    def w30_single_words(self, thorn_n, w30_texts, w30_longest=True):
        w30_name = set(_INDIGO_WORDRUN.findall(self.items[thorn_n - 1].indigo_name.lower())) if 1 <= thorn_n <= len(self.items) else set()
        w30_out = []
        for w30_t in w30_texts:
            for w30_w in _INDIGO_WORDRUN.findall(str(w30_t).lower()):
                if self.w30_word_ok(w30_w, w30_name) and w30_w not in w30_out:
                    w30_out.append(w30_w)
        if w30_longest:
            w30_out.sort(key=lambda w30_w: -len(w30_w))
        return w30_out

    @raven_soft(set)
    def w30_alone(self):
        return {next(iter(w30_f[2])) for w30_f in self.w30_first_pages()[0] if len(w30_f[2]) == 1}

    @raven_soft(None)
    def w30_count(self, pebble_tool, onyx_obs):
        w30_sh = self.cedar_shapes.get(pebble_tool)
        w30_lo = maple_lifted(onyx_obs)
        if not w30_sh or not w30_sh.get("count") or not isinstance(w30_lo, dict):
            return None
        w30_n = w30_lo.get(w30_sh["count"])
        return w30_n if isinstance(w30_n, int) and not isinstance(w30_n, bool) else None

    @raven_soft(False)
    def w30_too_big(self, pebble_tool, onyx_obs):
        w30_n = self.w30_count(pebble_tool, onyx_obs)
        if w30_n is None:
            return False
        if w30_n in (self.w30_world().get("capped") or ()):
            w30_s = self.w30_state()
            if id(onyx_obs) in w30_s["capped_seen"]:
                return True
            w30_s["capped_seen"].add(id(onyx_obs))
            w30_s["capped"] += 1
            if w30_s["capped"] >= 2 and not w30_s["off"]:
                w30_s["off"] = True
                self.raven_trace.append({"kind": "w30_off", "why": "capped"})
            return True
        return w30_n > W30_BIG

    @raven_soft(lambda: (None, None, 0))
    def w30_one_word(self, pebble_tool, w30_fixed, fjord_field, w30_w):
        w30_a = dict(w30_fixed)
        w30_a[fjord_field] = w30_w
        w30_a, w30_f = amber_args_shape(w30_a, self.zephyr_schemas.get(pebble_tool) or {})
        if w30_f or self.kestrel_finished:
            return None, None, 0
        w30_mk = self.sable_mark_call(pebble_tool, w30_a)
        if w30_mk in self.cedar_remembered and not self.vale_heard:
            return w30_a, self.cedar_remembered[w30_mk][2], 0
        w30_r = self.pebble_env(pebble_tool, w30_a)
        if w30_r is None:
            return None, None, 0
        w30_o = w30_r.get("observation")
        self.juniper_observe(pebble_tool, w30_o)
        return w30_a, w30_o, 1

    @raven_soft(None)
    def w30_reused(self, pebble_tool, args):
        w30_mk = self.sable_mark_call(pebble_tool, args)
        if w30_mk in self.cedar_remembered and not self.vale_heard:
            return {"observation": self.cedar_remembered[w30_mk][2]}
        return None

    @raven_soft(lambda: ([], 0))
    def w30_read_reach(self, pebble_tool, args, onyx_obs, w30_cap=W30_PAGES_QUERY, w30_keep=None, w30_clock=W30_CLOCK_PAGE, w30_deep=False):
        w30_dp = w30_deep and self.w30_soft()
        if not w30_dp and (not self.w30_strong() or self.w30_state()["off"]):
            return [], 0
        w30_n = self.w30_count(pebble_tool, onyx_obs)
        if w30_n is None or (not w30_dp and (w30_n > W30_BIG or w30_n in (self.w30_world().get("capped") or ()))):
            return [], 0
        w30_dk = frozenset(_INDIGO_WORDRUN.findall(" ".join(w30_v for w30_v in args.values() if isinstance(w30_v, str)).lower()))
        if w30_dp and w30_dk in self.w30_state().setdefault("deep", set()):
            return [], 0
        if w30_dp:
            self.w30_state()["deep"].add(w30_dk)
        w30_s = self.w30_state()
        if w30_keep is None:
            w30_keep = self.umber_reserve() + W30_ROOM_PAGE - 1
        w30_max = min(W30_PAGES_EPISODE if w30_dp else min(W30_PAGES_QUERY, w30_cap), self.sable_left() - w30_keep, W30_PAGES_EPISODE - w30_s["pages"])
        w30_why = "budget" if w30_max < self.sable_left() - w30_keep else "steps"
        w30_seen = [w30_i for w30_i, _grove_ in self.pebble_of_records(onyx_obs)]
        w30_sc = self.zephyr_schemas.get(pebble_tool) or {}
        w30_a, w30_o = dict(args), onyx_obs
        w30_ids, w30_steps, w30_pg = [], 0, 0
        while w30_pg < w30_max and not self.kestrel_finished:
            if self.sable_left() - w30_keep < 1 or self.vale_clock() > w30_clock or self.pebble_rushed() or w30_s["pages"] >= W30_PAGES_EPISODE:
                w30_why = "steps"
                break
            w30_pl = self.delta_paging(pebble_tool, w30_o)
            if not w30_pl or w30_pl[3] is None:
                w30_why = "end"
                break
            w30_a2 = dict(w30_a)
            w30_a2[w30_pl[2]] = w30_pl[3]
            w30_a2, w30_f = amber_args_shape(w30_a2, w30_sc)
            if w30_f:
                break
            w30_mk = self.sable_mark_call(pebble_tool, w30_a2)
            if w30_mk in self.cedar_remembered and not self.vale_heard:
                w30_o2 = self.cedar_remembered[w30_mk][2]
            else:
                w30_r = self.pebble_env(pebble_tool, w30_a2)
                if w30_r is None:
                    break
                w30_o2 = w30_r.get("observation")
                self.juniper_observe(pebble_tool, w30_o2)
                w30_steps += 1
                w30_s["pages"] += 1
                self.sable_read_pages += 1
            w30_pg += 1
            if w30_dp:
                w30_new = [w30_i for w30_i, _grove_ in self.pebble_of_records(w30_o2)]
                if not w30_new or set(w30_new) <= set(w30_seen):
                    w30_why = "empty"
                    break
                if w30_seen and len(w30_new) >= 2 and not self.w30_ascending(w30_seen[-1:] + w30_new):
                    w30_why = "drop"
                    break
                w30_seen += w30_new
            for w30_i, _grove_ in self.pebble_of_records(w30_o2):
                if w30_i not in w30_ids:
                    w30_ids.append(w30_i)
            w30_a, w30_o = w30_a2, w30_o2
        if w30_dp and w30_pg:
            self.raven_trace.append({"kind": "w30_deep", "words": len(w30_dk), "hits": w30_n, "pages": w30_pg, "steps": w30_steps, "stop": w30_why})
        elif w30_pg:
            self.raven_trace.append({"kind": "w30_read", "hits": w30_n, "pages": w30_pg, "steps": w30_steps, "rows": len(w30_ids)})
        return w30_ids, w30_steps

    @raven_soft(list)
    def w30_rank(self, thorn_n, quill_ids, w30_all=False):
        w30_rq = self.nectar_words_req()
        w30_req = w30_rq.get(thorn_n, set()) if thorn_n else set().union(*w30_rq.values()) if w30_rq else set()
        w30_ck = self.birch_key_cat()
        w30_pool = []
        for w30_i in quill_ids:
            if (w30_i in self.indigo_full and not w30_all) or w30_i not in self.fjord_rows or not self.onyx_buyable(w30_i) or self.nectar_out_sold(w30_i):
                continue
            if thorn_n and w30_ck and not self.ember_owns(thorn_n, self.thorn_of_label(w30_i)):
                continue
            w30_p = self.lumen_price(w30_i)
            if thorn_num_is(self.lumen_budget) and w30_p is not None and w30_p > self.lumen_budget:
                continue
            w30_h = len(w30_req & set(_NECTAR_ALNUM3.findall(willow_words(dump(self.fjord_rows.get(w30_i) or {})))))
            w30_pool.append((-w30_h, w30_p is None, w30_p or 0, str(w30_i), w30_i))
        w30_pool.sort()
        return [w30_x[-1] for w30_x in w30_pool]

    def w30_order(self, thorn_n, quill_ids):
        try:
            w30_top = self.w30_rank(thorn_n, quill_ids, True)
            return w30_top + [w30_i for w30_i in quill_ids if w30_i not in w30_top]
        except Exception:
            return quill_ids

    def w30_rows_text(self, quill_ids):
        try:
            w30_tk = self.sable_key_title()
            w30_out = []
            for w30_i in quill_ids[:6]:
                w30_t = (self.fjord_rows.get(w30_i) or {}).get(w30_tk) if w30_tk else None
                w30_p = self.lumen_price(w30_i)
                w30_out.append("%s '%s'%s" % (w30_i, str(w30_t or "")[:70], "" if w30_p is None else " %g" % w30_p))
            return "; ".join(w30_out)
        except Exception:
            return ", ".join(str(w30_i) for w30_i in quill_ids[:6])

    @raven_soft(int)
    def w30_item_of(self, w30_words):
        w30_rq = self.nectar_words_req()
        w30_sc = []
        for thorn_n, lumen_it in enumerate(self.items, 1):
            w30_mine = set(_INDIGO_WORDRUN.findall(lumen_it.indigo_name.lower())) | w30_rq.get(thorn_n, set())
            w30_sc.append((len(set(w30_words) & w30_mine), thorn_n))
        w30_sc.sort(reverse=True)
        if not w30_sc:
            return 0
        if len(w30_sc) == 1:
            return 1
        return w30_sc[0][1] if w30_sc[0][0] > w30_sc[1][0] else 0

    @raven_soft(None)
    def w30_rarest(self, w30_words, w30_skip):
        w30_ws = [w30_w for w30_w in w30_words if self.w30_word_ok(w30_w, w30_skip)]
        if not w30_ws:
            return None
        w30_tk = self.sable_key_title()
        w30_titles = [set(_INDIGO_WORDRUN.findall(str((w30_r or {}).get(w30_tk) or "").lower())) for w30_r in self.fjord_rows.values()] if w30_tk else []
        return min(w30_ws, key=lambda w30_w: (sum(1 for w30_t in w30_titles if w30_w in w30_t), -len(w30_w)))

    @raven_soft("")
    def w30_store_line(self):
        if not self.w30_soft():
            return ""
        w30_w = self.w30_world()
        w30_p = w30_w.get("proof")
        w30_txt = "\nSTORE: search matches ANY word and lists by id"
        if w30_w.get("reach"):
            w30_txt += "; about %d rows reachable" % w30_w["reach"]
        w30_txt += "."
        if w30_p:
            w30_txt += " Proof: '%s' %d hits vs '%s' %d hits." % (str(w30_p[0])[:60], w30_p[1], str(w30_p[2])[:60], w30_p[3])
        return w30_txt + " Use one rare word from the request per query and read its pages to the end."

    @raven_soft("")
    def w30_deep_walker(self, pebble_tool, args, onyx_obs, w30_q):
        if not self.w30_soft():
            return ""
        w30_ws = set(_INDIGO_WORDRUN.findall(w30_q.lower()))
        w30_vw = set(self.w30_single_words(0, [w30_v for w30_v, _grove_ in self.quill_bound.values()], False))
        for thorn_n in range(1, len(self.items) + 1):
            w30_vw |= set(self.w30_single_words(thorn_n, [w30_v for w30_v, w30_t in self.grove_words_value(thorn_n) if w30_t], False))
        if not w30_ws & w30_vw or (len(w30_ws) > 1 and self.w30_count(pebble_tool, onyx_obs) in (self.w30_world().get("capped") or ())):
            return ""
        w30_more, w30_st = self.w30_read_reach(pebble_tool, args, onyx_obs, w30_deep=True)
        if not w30_st:
            return ""
        return "\n" + W30_DEEP_SAYS + "; ".join(self.w30_rows_text([w30_i]) for w30_i in w30_more)

    @raven_soft("")
    def w30_after_search(self, pebble_tool, args, onyx_obs):
        vale_tpl = self.fjord_template_value()
        w30_sh = self.cedar_shapes.get(pebble_tool)
        if not vale_tpl or vale_tpl[0] != pebble_tool or not isinstance(args, dict) or not w30_sh or self.kestrel_finished:
            return ""
        fjord_field = vale_tpl[2]
        w30_q = args.get(fjord_field)
        if not isinstance(w30_q, str):
            return ""
        w30_pa = w30_sh.get("next_arg")
        w30_pv = args.get(w30_pa) if w30_pa else None
        if not (w30_pv is None or w30_pv == "" or (isinstance(w30_pv, int) and not isinstance(w30_pv, bool) and w30_pv in (0, self.umber_of_low(pebble_tool, w30_pa)))):
            return ""
        w30_dt = self.w30_deep_walker(pebble_tool, args, onyx_obs, w30_q)
        if w30_dt:
            return w30_dt
        w30_words = _INDIGO_WORDRUN.findall(w30_q.lower())
        w30_n = self.w30_count(pebble_tool, onyx_obs)
        if len(w30_words) < 2 or w30_n is None:
            return ""
        w30_fixed = {w30_k: w30_v for w30_k, w30_v in args.items() if w30_k != fjord_field and w30_k != w30_pa}
        w30_s = self.w30_state()
        w30_wd = self.w30_world()
        if w30_wd.get("mode") == "unknown":
            w30_rows = [w30_i for w30_i, _grove_ in self.pebble_of_records(onyx_obs)]
            if (w30_s["probes"] < W30_PROBES and not w30_s["probe_all"] and len(w30_rows) >= 3 and w30_n > 2 * len(w30_rows) and self.w30_ascending(w30_rows)
                    and self.sable_left() - self.umber_reserve() >= W30_ROOM_PROBE and self.vale_clock() <= W30_CLOCK_PAGE and not self.pebble_rushed()):
                w30_alone = self.w30_alone()
                w30_w = next((w30_x for w30_x in w30_words[:3] if len(w30_x) >= 4 and self.w30_word_ok(w30_x, w30_alone)), None)
                if w30_w:
                    w30_s["probes"] += 1
                    _grove_, w30_o, _grove_ = self.w30_one_word(pebble_tool, w30_fixed, fjord_field, w30_w)
                    w30_n1 = self.w30_count(pebble_tool, w30_o) if w30_o is not None else None
                    if w30_n1 is not None and w30_n1 > w30_n:
                        w30_s["probe_all"] = True
                    self.raven_trace.append({"kind": "w30_probe", "word": w30_w, "hits": w30_n1, "mode": self.w30_world().get("mode")})
            return ""
        if not self.w30_strong() or w30_s["off"] or w30_s["rare"] >= W30_RETRIES_RARE:
            return ""
        w30_reach = w30_wd.get("reach")
        if not (w30_n in (w30_wd.get("capped") or ()) or w30_n >= (3 * w30_reach if w30_reach else W30_BIG)):
            return ""
        if self.sable_left() - self.umber_reserve() < W30_ROOM_PAGE + 1 or self.vale_clock() > W30_CLOCK_PAGE or self.pebble_rushed():
            return ""
        w30_w = self.w30_rarest(w30_words, self.w30_alone())
        if not w30_w:
            return ""
        w30_s["rare"] += 1
        w30_a, w30_o, _grove_ = self.w30_one_word(pebble_tool, w30_fixed, fjord_field, w30_w)
        if w30_o is None:
            return ""
        w30_n1 = self.w30_count(pebble_tool, w30_o)
        self.raven_trace.append({"kind": "w30_rare", "word": w30_w, "hits": w30_n1, "from": w30_n})
        if self.w30_too_big(pebble_tool, w30_o):
            return "\n[Cairn] This store matches ANY word: '%s' alone still gives %s hits; try another rare word of the request." % (w30_w, w30_n1)
        w30_ids = [w30_i for w30_i, _grove_ in self.pebble_of_records(w30_o)]
        w30_more, _grove_ = self.w30_read_reach(pebble_tool, w30_a, w30_o)
        w30_ids += [w30_i for w30_i in w30_more if w30_i not in w30_ids]
        thorn_n = self.w30_item_of(w30_words)
        w30_texts = []
        if thorn_n and self.sable_left() - self.umber_reserve() >= W30_ROOM_PAGE + 3:
            w30_picks = self.w30_rank(thorn_n, w30_ids)[:3]
            if w30_picks:
                w30_texts = self.grove_facts_fill(w30_picks, self.umber_reserve() + W30_ROOM_PAGE)
                self.raven_trace.append({"kind": "w30_opens", "item": thorn_n, "ids": w30_picks, "opened": len(w30_texts)})
        w30_out = ("\n[Cairn searched the rarest word '%s' of that query alone (%s hits) and read it to the end; best rows by the "
                   "requirement words] %s" % (w30_w, w30_n1, self.w30_rows_text(self.w30_rank(thorn_n, w30_ids, True)) or "none of the item's kind"))
        if w30_texts:
            w30_out += "\n[Cairn opened these on its own, one step each]\n" + "\n".join(w30_texts)
        return w30_out

    @raven_soft(list)
    def w30_decline_hunt(self, thorn_hunt, vale_tpl, fjord_res):
        if not self.w30_strong() or self.w30_state()["off"] or self.vale_clock() > W30_CLOCK_DECLINE:
            return []
        pebble_tool, willow_fixed, fjord_field = vale_tpl
        w30_start = self.juniper_step
        w30_alone = self.w30_alone()
        w30_texts = []
        for thorn_n in thorn_hunt:
            w30_vals = sorted(self.grove_words_value(thorn_n), key=lambda w30_vt: not w30_vt[1])
            w30_words = [w30_w for w30_w in self.w30_single_words(thorn_n, [w30_v for w30_v, _grove_ in w30_vals], False) if w30_w not in w30_alone][:2]
            w30_new = []
            for w30_w in w30_words:
                w30_used = self.juniper_step - w30_start
                if (w30_used >= W30_DECLINE_STEPS - 3 or self.sable_left() - fjord_res - 3 < 1 or self.vale_clock() > W30_CLOCK_DECLINE
                        or self.kestrel_finished or self.w30_state()["off"] or self.pebble_rushed()):
                    break
                w30_alone.add(w30_w)
                w30_a, w30_o, _grove_ = self.w30_one_word(pebble_tool, willow_fixed, fjord_field, w30_w)
                if w30_o is None or self.w30_too_big(pebble_tool, w30_o):
                    continue
                w30_new += [w30_i for w30_i, _grove_ in self.pebble_of_records(w30_o) if w30_i not in w30_new]
                w30_cap = W30_DECLINE_STEPS - 3 - (self.juniper_step - w30_start)
                if w30_cap > 0:
                    w30_more, _grove_ = self.w30_read_reach(pebble_tool, w30_a, w30_o, w30_cap, fjord_res + 3, W30_CLOCK_DECLINE)
                    w30_new += [w30_i for w30_i in w30_more if w30_i not in w30_new]
            w30_k = min(3, W30_DECLINE_STEPS - (self.juniper_step - w30_start), self.sable_left() - fjord_res)
            if w30_new and w30_k > 0 and self.vale_clock() <= W30_CLOCK_DECLINE:
                w30_picks = self.w30_rank(thorn_n, w30_new)[:w30_k]
                if w30_picks:
                    w30_got = self.grove_facts_fill(w30_picks, fjord_res)
                    w30_texts += w30_got
                    self.raven_trace.append({"kind": "w30_opens", "item": thorn_n, "ids": w30_picks, "opened": len(w30_got), "at": "decline"})
        self.raven_trace.append({"kind": "w30_decline_hunt", "steps": self.juniper_step - w30_start, "opened": len(w30_texts)})
        return w30_texts

    @raven_soft(False)
    def w30_hunt_page(self, indigo_q, birch_pl, w30_pages):
        if len(str(indigo_q).split()) != 1 or not self.w30_strong() or self.w30_state()["off"]:
            return False
        w30_s = self.w30_state()
        if (birch_pl[0] > W30_BIG or birch_pl[0] in (self.w30_world().get("capped") or ()) or w30_pages > W30_PAGES_QUERY
                or w30_s["pages"] >= W30_PAGES_EPISODE or self.sable_left() - self.umber_reserve() < W30_ROOM_PAGE
                or self.vale_clock() > W30_CLOCK_PAGE or self.pebble_rushed()):
            return False
        w30_s["pages"] += 1
        self.sable_read_pages += 1
        return True

    def umber_status(self):
        grove_s, cedar_m, quill_lft = self.juniper_step, self.raven_steps_budget, self.sable_left()
        fjord_res = self.umber_reserve()
        willow_out = "[Cairn] step %d of %d used, %d left." % (grove_s, cedar_m, quill_lft)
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
        if self.lumen_spend >= AMBER_SOFT and not self.yarrow_ids_cart() and quill_lft > fjord_res + 1:
            willow_out += TMET_SPEND_LOW
        self.quill_look_chain()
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
        willow_out += self.w30_store_line()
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

MAPLE_OPEN_SKIP = "[Cairn] This call was not executed and spent no step."
HERON_OPEN_HOLD = "[Cairn] This call was not executed yet and spent no step."
CEDAR_HOLD_BARE = "[Cairn] This call was not executed yet."


class WILLOW_E2:
    def umber_id_listing(self, thorn_o, ember_inrows, lumen_depth):
        if not isinstance(thorn_o, dict) or len(thorn_o) < 3:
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

    def amber_labels_enum(self):
        willow_out = set()

        def zephyr_walk(willow_sc, pebble_d):
            if pebble_d > 6 or not isinstance(willow_sc, dict):
                return
            pebble_en = willow_sc.get("enum")
            if isinstance(pebble_en, list):
                for thorn_o in pebble_en:
                    if isinstance(thorn_o, str):
                        willow_out.add(thorn_o.strip().lower())
            for pebble_x in willow_sc.values():
                if isinstance(pebble_x, dict):
                    zephyr_walk(pebble_x, pebble_d + 1)

        for willow_sc in self.zephyr_schemas.values():
            zephyr_walk(willow_sc, 0)
        return willow_out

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
                sable_mv = self.first_spellings().get(onyx_v, onyx_v) if isinstance(onyx_v, str) else onyx_v  # (r43x)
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
        kestrel_wa, yarrow_sa = zephyr_a
        indigo_wb, cedar_sb = pebble_b
        A, THORN_B = set(kestrel_wa.split()), set(indigo_wb.split())
        if not A or not THORN_B or not (A & THORN_B):
            return False

        def sable_agree(pebble_x, kestrel_y):
            if pebble_x == kestrel_y:
                return True
            lumen_xw, raven_yw = _INDIGO_WORDRUN.findall(pebble_x), _INDIGO_WORDRUN.findall(kestrel_y)
            if len(lumen_xw) <= len(raven_yw):
                indigo_sh, grove_lg = lumen_xw, raven_yw
            else:
                indigo_sh, grove_lg = raven_yw, lumen_xw
            return bool(indigo_sh) and all(thorn_w in grove_lg for thorn_w in indigo_sh) and len(grove_lg) <= 2 * len(indigo_sh) + 2

        sable_shared = [fjord_lid for fjord_lid in yarrow_sa["meas"] if fjord_lid in cedar_sb["meas"] and yarrow_sa["meas"][fjord_lid].strip() and cedar_sb["meas"][fjord_lid].strip()]
        birch_ag = sum(1 for fjord_lid in sable_shared if sable_agree(yarrow_sa["meas"][fjord_lid], cedar_sb["meas"][fjord_lid]))
        if not (A <= THORN_B or THORN_B <= A):
            return len(sable_shared) >= 2 and birch_ag == len(sable_shared)
        if sable_shared:
            return birch_ag * 2 > len(sable_shared)
        return bool({pebble_x for pebble_x in yarrow_sa["distinct"] if pebble_x} & {pebble_x for pebble_x in cedar_sb["distinct"] if pebble_x})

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

    def pebble_of_records(self, onyx_obs):
        willow_out = []
        if isinstance(onyx_obs, dict):
            onyx_i = self.umber_id_listing(onyx_obs, False, 0)
            if onyx_i:
                return [(onyx_i, onyx_obs)]
            for onyx_v in onyx_obs.values():
                if isinstance(onyx_v, list):
                    for fjord_e in onyx_v:
                        birch_j = self.umber_id_listing(fjord_e, True, 1) if isinstance(fjord_e, dict) else None
                        if birch_j:
                            willow_out.append((birch_j, fjord_e))
                elif isinstance(onyx_v, dict):
                    birch_j = self.umber_id_listing(onyx_v, False, 1)
                    if birch_j:
                        willow_out.append((birch_j, onyx_v))
                    else:
                        for pebble_x in onyx_v.values():
                            if isinstance(pebble_x, list):
                                for fjord_e in pebble_x:
                                    lumen_jj = self.umber_id_listing(fjord_e, True, 2) if isinstance(fjord_e, dict) else None
                                    if lumen_jj:
                                        willow_out.append((lumen_jj, fjord_e))
        elif isinstance(onyx_obs, list):
            for fjord_e in onyx_obs:
                birch_j = self.umber_id_listing(fjord_e, True, 1) if isinstance(fjord_e, dict) else None
                if birch_j:
                    willow_out.append((birch_j, fjord_e))
        return willow_out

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
        onyx_obs = maple_lifted(onyx_obs)
        indigo_sh = self.umber_shape_read(pebble_tool, onyx_obs)
        if not indigo_sh or not indigo_sh.get("count") or not indigo_sh.get("next") or not indigo_sh.get("next_arg") or not isinstance(onyx_obs, dict):
            return None
        fjord_rows = onyx_obs.get(indigo_sh["rows"])
        if not isinstance(fjord_rows, list) or not fjord_rows:
            return None
        indigo_c = onyx_obs.get(indigo_sh["count"])
        if isinstance(indigo_c, bool) or not isinstance(indigo_c, int):
            return None
        raven_nx = onyx_obs.get(indigo_sh["next"])
        if raven_nx is not None and (isinstance(raven_nx, bool) or not isinstance(raven_nx, (str, int))):
            return None
        return (indigo_c, len(fjord_rows), indigo_sh["next_arg"], raven_nx)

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
    return _MAPLE_SNAKE.sub("_", str(grove_k).strip()).lower()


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
            if self.vale_cmp_sized(birch_batch) and self.compare_reply_says_too_big(birch_batch, thorn_o):  # (r43p4) one rule for "too big"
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

    def heron_evidence_ceiling(self, pebble_tool):
        ember_ck = self.birch_key_cat()
        indigo_pools = {}
        for onyx_i in self.fjord_rows:
            zephyr_p = self.lumen_price(onyx_i)
            if zephyr_p is not None:
                indigo_pools.setdefault(self.thorn_of_label(onyx_i) if ember_ck else "", []).append(zephyr_p)
        quill_props = (self.zephyr_schemas.get(pebble_tool) or {}).get("properties") or {}
        cedar_ev = {}
        for kestrel_t, args, fjord_res in list(self.cedar_remembered.values()):
            if kestrel_t != pebble_tool:
                continue
            thorn_recs = self.pebble_of_records(fjord_res)
            if not thorn_recs or any(self.lumen_price(onyx_i) is None for onyx_i, _grove_ in thorn_recs):
                continue
            birch_mode = tuple(sorted((grove_k, dump(onyx_v)) for grove_k, onyx_v in args.items() if isinstance(quill_props.get(grove_k), dict) and isinstance(quill_props[grove_k].get("enum"), list)))
            cedar_pool = []
            if ember_ck:
                for grove_lab in {self.thorn_of_label(onyx_i) for onyx_i, _grove_ in thorn_recs}:
                    cedar_pool += indigo_pools.get(grove_lab, [])
            delta_dear = max(self.lumen_price(onyx_i) for onyx_i, _grove_ in thorn_recs)
            for grove_k, onyx_v in args.items():
                if grove_k not in quill_props or not thorn_num_is(onyx_v):
                    continue
                key = (grove_k, birch_mode)
                if delta_dear > onyx_v:
                    cedar_ev[key] = "fails"
                    continue
                if cedar_ev.get(key) == "fails":
                    continue
                if cedar_pool and (sum(1 for zephyr_p in cedar_pool if zephyr_p <= onyx_v) / len(cedar_pool)) ** len(thorn_recs) < BIRCH_CHANCE_LIMIT:
                    cedar_ev[key] = "holds"
        return cedar_ev

    def birch_words_has(self, pebble_tool, grove_s, kestrel_shelf):
        quill_props = (self.zephyr_schemas.get(pebble_tool) or {}).get("properties") or {}
        for grove_k, onyx_v in grove_s.items():
            if grove_k == kestrel_shelf or (isinstance(quill_props.get(grove_k), dict) and isinstance(quill_props[grove_k].get("enum"), list)):
                continue
            if isinstance(onyx_v, str) and onyx_v.strip() and PEBBLE_QUERY_V14.search(fjord_under(grove_k)):
                return True
        return False

    def nectar_template_capped(self):
        for pebble_tool in self.quill_names:
            willow_sc = self.zephyr_schemas.get(pebble_tool) or {}
            quill_props = willow_sc.get("properties") if isinstance(willow_sc.get("properties"), dict) else {}
            fjord_ceil = self.delta_args_ceiling(pebble_tool)
            kestrel_shelf = [grove_k for grove_k, zephyr_p in quill_props.items() if isinstance(zephyr_p, dict) and "string" in kestrel_kinds(zephyr_p) and "enum" not in zephyr_p and EMBER_SHELF_V10.search(vale_snake(grove_k))]
            if len(fjord_ceil) != 1 or len(kestrel_shelf) != 1:
                continue
            indigo_c = fjord_ceil[0]
            cedar_ev = self.heron_evidence_ceiling(pebble_tool)
            amber_learned = [(dict(cedar_m), onyx_v) for (zephyr_a, cedar_m), onyx_v in cedar_ev.items() if zephyr_a == indigo_c]
            vale_req = willow_sc.get("required") if isinstance(willow_sc.get("required"), list) else []
            willow_opts = [grove_k for grove_k, zephyr_p in quill_props.items() if isinstance(zephyr_p, dict) and isinstance(zephyr_p.get("enum"), list) and len(zephyr_p["enum"]) >= 2]
            yarrow_single = len(willow_opts) == 1 and willow_opts[0] in vale_req
            willow_fixed = {}
            for grove_k in willow_opts:
                pebble_en = quill_props[grove_k]["enum"]
                yarrow_val, raven_have = None, False
                for cedar_m, onyx_v in amber_learned:
                    if onyx_v == "holds" and grove_k in cedar_m:
                        yarrow_val, raven_have = json.loads(cedar_m[grove_k]), True
                        break
                if not raven_have:
                    for grove_s in reversed(self.kestrel_searched):
                        if grove_s.get(kestrel_shelf[0]) not in (None, "") and grove_k in grove_s and not self.birch_words_has(pebble_tool, grove_s, kestrel_shelf[0]):
                            yarrow_val, raven_have = grove_s[grove_k], True
                            break
                if not raven_have:
                    indigo_lm = [thorn_o for thorn_o in pebble_en if isinstance(thorn_o, str) and HERON_LISTMODE_V11.search(thorn_o)]
                    if len(indigo_lm) == 1:
                        yarrow_val, raven_have = indigo_lm[0], True
                if not raven_have and yarrow_single:
                    onyx_worded = {dump(grove_s[grove_k]) for grove_s in self.kestrel_searched if grove_k in grove_s and self.birch_words_has(pebble_tool, grove_s, kestrel_shelf[0])}
                    if onyx_worded:
                        fjord_never = [thorn_o for thorn_o in pebble_en if dump(thorn_o) not in onyx_worded]
                        if len(fjord_never) == 1:
                            yarrow_val, raven_have = fjord_never[0], True
                if yarrow_single:
                    sable_spoiled = {cedar_m[grove_k] for cedar_m, onyx_v in amber_learned if onyx_v == "fails" and grove_k in cedar_m}
                    if sable_spoiled and (not raven_have or dump(yarrow_val) in sable_spoiled):
                        cedar_rest = [thorn_o for thorn_o in pebble_en if dump(thorn_o) not in sable_spoiled]
                        if len(cedar_rest) == 1:
                            yarrow_val, raven_have = cedar_rest[0], True
                        else:
                            raven_have = False
                if not raven_have:
                    return None
                willow_fixed[grove_k] = yarrow_val
            return (pebble_tool, willow_fixed, kestrel_shelf[0], indigo_c)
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
        ember_ck = self.birch_key_cat()
        pebble_mark = self.pebble_mark_cart() + "#" + str(self.pebble_version)
        if not ember_ck or pebble_mark in self.delta_marks_cheaper:
            return []
        self.delta_marks_cheaper.add(pebble_mark)
        cedar_lines = self.yarrow_ids_cart()
        self.onyx_below_list(cedar_lines)
        fjord_room = self.vale_room_old() if self.juniper_facts_cmp() is True else 0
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

    def nectar_words_hunt(self, thorn_n):
        lumen_it = self.items[thorn_n - 1]
        ember_ck = self.birch_key_cat()
        yarrow_tk = self.sable_key_title()
        maple_labels = []
        raven_nms = []
        if ember_ck:
            for onyx_i in self.willow_order:
                grove_lab = self.thorn_of_label(onyx_i)
                if self.ember_owns(thorn_n, grove_lab):
                    maple_labels.append(grove_lab)
                    if yarrow_tk and isinstance((self.fjord_rows.get(onyx_i) or {}).get(yarrow_tk), str):
                        raven_nms.append(self.fjord_rows[onyx_i][yarrow_tk])
            for onyx_i in self.willow_order:
                if onyx_i in self.indigo_full and self.ember_owns(thorn_n, self.thorn_of_label(onyx_i, True)):
                    thorn_ab = cedar_block_attr(self.indigo_full[onyx_i]) or {}
                    raven_nms.append(" ".join(onyx_v for onyx_v in thorn_ab.values() if isinstance(onyx_v, str) and len(onyx_v) <= HERON_LEN_VALUE_HUNT))
        quill_other = set()
        for birch_j, thorn_o in enumerate(self.items, 1):
            if birch_j != thorn_n:
                quill_other |= set(_QUILL_RUN4.findall((thorn_o.kestrel_shelf + " " + thorn_o.indigo_name).lower()))
        if maple_labels:
            vale_cnt = {}
            for grove_lab in maple_labels:
                vale_cnt[grove_lab.lower()] = vale_cnt.get(grove_lab.lower(), 0) + 1
            juniper_home = max(vale_cnt, key=lambda pebble_x: vale_cnt[pebble_x])
        else:
            juniper_home = (lumen_it.kestrel_shelf or lumen_it.indigo_name).lower()
        sable_cands = [thorn_w for thorn_w in _QUILL_RUN4.findall(juniper_home) if thorn_w not in quill_other]
        kestrel_noun = max(sable_cands, key=len) if sable_cands else ""
        if thorn_n in self.maple_nonoun_hunt:
            kestrel_noun = ""
        if not raven_nms:
            return kestrel_noun, []
        juniper_counts = {}
        for ember_nm in raven_nms:
            for thorn_w in set(_INDIGO_NAMEWORD.findall(ember_nm.lower())):
                juniper_counts[thorn_w] = juniper_counts.get(thorn_w, 0) + 1
        onyx_own = yarrow_roots(lumen_it.kestrel_shelf) | yarrow_roots(lumen_it.indigo_name)
        yarrow_ceiling = max(2, int(MAPLE_SHARE_HUNT * len(raven_nms)))
        grove_ws = [thorn_w for thorn_w, indigo_c in juniper_counts.items() if 2 <= indigo_c <= yarrow_ceiling and thorn_w != kestrel_noun and yarrow_roots(thorn_w) and not (yarrow_roots(thorn_w) & onyx_own)]
        grove_ws.sort(key=lambda thorn_w: (-juniper_counts[thorn_w], thorn_w))
        return kestrel_noun, grove_ws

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
            return ("Cairn itself ran %d extra searches chasing a lower price, each costing one step, and they brought up %d new rows." % (grove_spent, cedar_new))
        return ""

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
        w30_texts = self.w30_decline_hunt(thorn_hunt, vale_tpl, fjord_res)
        quill_spare = self.sable_left() - fjord_res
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
                if self.w30_one_path():
                    willow_qs = self.w30_single_words(thorn_n, kestrel_vals + list(grove_ws[:FJORD_WORDS_FIT]), False) or willow_qs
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
        return w30_texts + raven_texts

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
        return ("\n[Cairn] " + str(grove_k) + " is this search's page number, and the call just made displayed the final page. "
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
        if self.w30_soft():
            return ""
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
            elif self.vale_cmp_sized(indigo_picks) and self.compare_reply_says_too_big(indigo_picks, thorn_o):  # (r43p4) one rule for "too big"
                self.birch_bad_cmp = min(self.birch_bad_cmp or 999, len(indigo_picks))
            if thorn_recs and self.cedar_facts.get(umber_cmp) is False:
                return self.quill_single_widen()
        if len(self.indigo_full) <= kestrel_before and len(indigo_picks) > 2 and self.sable_left() > 12:
            try:
                yarrow_k = max(2, min(len(indigo_picks) - 1, max(int(self.pebble_good_cmp or 0), 3)))
            except Exception:
                yarrow_k = 2
            pebble_a2, grove_f2 = amber_args_shape({willow_tgt: indigo_picks[:yarrow_k]}, willow_sc)
            if not grove_f2:
                quill_r2 = self.pebble_env(umber_cmp, pebble_a2)
                if quill_r2 is not None:
                    vale_o2 = quill_r2.get("observation")
                    self.juniper_observe(umber_cmp, vale_o2)
                    self.yarrow_view_note(umber_cmp, vale_o2)
                    vale_n2 = len(self.pebble_of_records(vale_o2))
                    self.pebble_good_cmp = max(self.pebble_good_cmp, vale_n2)
                    if not vale_n2 and self.vale_cmp_sized(indigo_picks[:yarrow_k]) and self.compare_reply_says_too_big(indigo_picks[:yarrow_k], vale_o2):  # (r43p4)
                        self.birch_bad_cmp = min(self.birch_bad_cmp or 999, yarrow_k)
                        if yarrow_k > 2 and self.sable_left() > 12:
                            pebble_a3, grove_f3 = amber_args_shape({willow_tgt: indigo_picks[:2]}, willow_sc)
                            if not grove_f3:
                                quill_r3 = self.pebble_env(umber_cmp, pebble_a3)
                                if quill_r3 is not None:
                                    vale_o3 = quill_r3.get("observation")
                                    self.juniper_observe(umber_cmp, vale_o3)
                                    self.yarrow_view_note(umber_cmp, vale_o3)
                                    self.pebble_good_cmp = max(self.pebble_good_cmp, len(self.pebble_of_records(vale_o3)))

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
        """C07: required listing-id fields of the message tool hold a listing of the product the question names."""
        vale_snake = lambda grove_k: re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", str(grove_k)).lower()
        birch_fields = [grove_k for grove_k in vale_req if isinstance(quill_props.get(grove_k), dict) and set(kestrel_kinds(quill_props[grove_k])) & {"string", "integer"} and "enum" not in quill_props[grove_k]
                  and "const" not in quill_props[grove_k] and args.get(grove_k) != ember_text and PEBBLE_LISTING_ASK.search(vale_snake(grove_k)) and not EMBER_PARTY_ASK.search(vale_snake(grove_k))]
        if not birch_fields or not self.willow_order:
            return args
        thorn_low = ember_text.lower()
        quill_names = lambda thorn_n, lumen_it: {lumen_it.indigo_name, self.cedar_name_asked(thorn_n)} if hasattr(self, "cedar_name_asked") else {lumen_it.indigo_name}
        zephyr_spots = [(thorn_low.find(ember_nm.lower()), -len(ember_nm), thorn_n) for thorn_n, lumen_it in enumerate(self.items, 1) for ember_nm in quill_names(thorn_n, lumen_it) if ember_nm and ember_nm.lower() in thorn_low]
        thorn_n = min(zephyr_spots)[2] if zephyr_spots else 0
        quill_ids = self.birch_listings_item(thorn_n) if thorn_n else []
        willow_pick = next((onyx_i for onyx_i in quill_ids if onyx_i in self.indigo_full), None) or next(iter(quill_ids), None) or self.willow_order[0]
        willow_out = dict(args)
        for grove_k in birch_fields:
            if "string" in kestrel_kinds(quill_props[grove_k]) or str(willow_pick).isdigit():
                willow_out[grove_k] = willow_pick
        return willow_out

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
            birch_got = self.kestrel_next_ask(heron_told)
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
                         "order only once every one of them has been opened.")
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
            if juniper_r in self.quill_bound:
                if not _BIRCH_X_VALUE.search(self.quill_bound[juniper_r][0]):
                    willow_out.append((self.quill_bound[juniper_r][0], juniper_r in lumen_it.heron_told))
                continue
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
            w30_tries = [[w30_w] for w30_w in self.w30_single_words(thorn_n, [onyx_v for onyx_v, kestrel_t in umber_ph if kestrel_t])[:3]] if self.w30_one_path() else []
            for w30_k, grove_ws in enumerate(w30_tries + onyx_tries[:2]):
                w30_one = w30_k < len(w30_tries)
                if w30_one and (amber_allow <= 4 or not self.w30_one_path()):
                    continue
                zephyr_a = dict(juniper_base)
                zephyr_a[fjord_field] = " ".join(grove_ws)
                zephyr_a, cedar_f = amber_args_shape(zephyr_a, willow_sc)
                if cedar_f or self.kestrel_finished:
                    break
                juniper_r = (self.w30_reused(pebble_tool, zephyr_a) if w30_one else None) or self.pebble_env(pebble_tool, zephyr_a)
                amber_allow -= 1
                if juniper_r is None:
                    break
                thorn_o = juniper_r.get("observation")
                self.juniper_observe(pebble_tool, thorn_o)
                sable_found = [onyx_i for onyx_i, _grove_ in self.pebble_of_records(thorn_o)]
                try:
                    p9_later = len([p9_m for p9_m in list(items)[list(items).index(thorn_n) + 1:] if any(p9_t for _p9_v, p9_t in self.grove_words_value(p9_m))])
                except Exception:
                    p9_later = len(items)
                p9_ids, p9_steps = ([], 0) if self.w30_soft() else self.p9_value_pages(pebble_tool, zephyr_a, thorn_o, amber_allow - 3 - 4 * p9_later)
                amber_allow -= p9_steps
                sable_found += [onyx_i for onyx_i in p9_ids if onyx_i not in sable_found]
                if w30_one:
                    if self.w30_too_big(pebble_tool, thorn_o) and not self.w30_soft():
                        continue
                    w30_more, w30_st = self.w30_read_reach(pebble_tool, zephyr_a, thorn_o, max(1, W30_PAGES_QUERY // (1 + p9_later)), w30_deep=True)
                    amber_allow = max(min(amber_allow, 3), amber_allow - w30_st)
                    sable_found += [onyx_i for onyx_i in w30_more if onyx_i not in sable_found]
                    if w30_st and self.w30_soft():
                        cedar_lines.append(W30_DEEP_SAYS + "; ".join(self.w30_rows_text([onyx_i]) for onyx_i in self.w30_order(thorn_n, sable_found)))
                maple_kept = [onyx_i for onyx_i in sable_found if self.onyx_buyable(onyx_i) and (not ember_ck or self.ember_owns(thorn_n, self.thorn_of_label(onyx_i)))]
                if thorn_num_is(self.lumen_budget):
                    fjord_pr = [self.lumen_price(onyx_i) for onyx_i in sable_found]
                    if not (fjord_pr and all(zephyr_p is not None and zephyr_p > 10 * self.lumen_budget for zephyr_p in fjord_pr)):
                        maple_kept = [onyx_i for onyx_i in maple_kept if self.lumen_price(onyx_i) is None or self.lumen_price(onyx_i) <= self.lumen_budget]
                birch_hl = self.cedar_label_home(thorn_n)
                if ember_ck and birch_hl:
                    maple_kept = [onyx_i for onyx_i in maple_kept if willow_words(self.thorn_of_label(onyx_i)) == birch_hl] + [onyx_i for onyx_i in maple_kept if willow_words(self.thorn_of_label(onyx_i)) != birch_hl]
                if w30_one and (self.w30_strong() or self.w30_soft()):
                    maple_kept = self.w30_order(thorn_n, maple_kept)
                cedar_lines.append(dump(zephyr_a.get(fjord_field)) + ": " + ((self.w30_rows_text(maple_kept[:6]) if w30_one else ", ".join(maple_kept[:6])) if maple_kept else "no row of the item's kind came back"))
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

    def cedar_label_home(self, thorn_n):
        ember_ck = self.birch_key_cat()
        if not ember_ck:
            return ""
        lumen_it = self.items[thorn_n - 1]
        cedar_target = willow_words(lumen_it.kestrel_shelf) or willow_words(lumen_it.indigo_name)
        for cedar_pool in (list(self.indigo_full.values()), [self.fjord_rows[onyx_i] for onyx_i in self.willow_order]):
            vale_cnt = {}
            for umber_rec in cedar_pool:
                onyx_v = umber_rec.get(ember_ck)
                grove_lab = "" if onyx_v is None else str(onyx_v)
                if grove_lab and self.ember_owns(thorn_n, grove_lab):
                    thorn_w = willow_words(grove_lab)
                    vale_cnt[thorn_w] = vale_cnt.get(thorn_w, 0) + 1
            if cedar_target in vale_cnt:
                return cedar_target
            if vale_cnt:
                return max(vale_cnt, key=vale_cnt.get)
        return ""

    def nectar_remaining(self, thorn_n):
        umber_used = self.quill_used_lane.get(thorn_n, set())
        return [grove_lab for grove_lab in self.delta_lanes.get(thorn_n, []) if willow_words(grove_lab) not in umber_used and not self.indigo_about_told(thorn_n, grove_lab)]

    @raven_soft(False)
    def w30_refused_text(self, w30_reply):
        if not isinstance(w30_reply, str) or not W30_REFUSED_RE.search(w30_reply):
            return False
        self.raven_trace.append({"kind": "w30_refused", "reply": w30_reply[:120]})
        return True

    def grove_of_crowded(self, cedar_reading):
        return any(pebble_x == 1 and not isinstance(pebble_x, bool) for pebble_x in grove_listify(cedar_reading.get("crowded")))

    def grove_ask_finish(self, thorn_n, maple_labels, thorn_shown, fjord_sent, heron_told):
        self.maple_spent_lane[thorn_n] = self.maple_spent_lane.get(thorn_n, 0) + 1
        self.nectar_asks_list += 1
        kestrel_before = {cedar_m: len(self.items[cedar_m - 1].heron_told) for cedar_m in range(1, len(self.items) + 1)}
        grove_reads = self.lumen_reads_reply
        cedar_reading = self.amber_answers_read([(thorn_n, fjord_sent[0][1], fjord_sent[0][2])], [THORN_LIGHT, BIRCH_HEAVY])
        zephyr_seen = bool(cedar_reading) or self.lumen_reads_reply == grove_reads
        yarrow_free = [str(pebble_x.get("property") if isinstance(pebble_x, dict) else pebble_x) for pebble_x in grove_listify(cedar_reading.get("free"))]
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
        if cedar_new or any(quill_names(delta_spelled(pebble_x), delta_spelled(grove_lab)) for pebble_x in yarrow_free for grove_lab in maple_labels[1:]):
            self.yarrow_list_taken = True
        self.yarrow_unplaced = not cedar_new and not yarrow_free
        self.raven_kind_last = "told" if cedar_new else ("read" if zephyr_seen else "lost")
        self.nectar_item_last = thorn_n if vale_mine or not cedar_new else next((cedar_m for cedar_m in range(1, len(self.items) + 1) if self.items[cedar_m - 1].heron_told[kestrel_before[cedar_m]:]), thorn_n)
        self.umber_settle(thorn_n, maple_labels, thorn_shown, cedar_new, self.grove_of_crowded(cedar_reading) or (
            not cedar_new and len(maple_labels) > 1 and self.w30_refused_text(fjord_sent[0][2])))

    def thorn_cap_list(self):
        return CEDAR_ONE_LIST if len(self.items) == 1 else RAVEN_MANY_LIST

    def birch_now_list(self, thorn_n=0):
        """C01: properties of the next list about product n (0: any), from the last reply's kind."""
        if not self.raven_kind_last:
            return min(CEDAR_WIDTH_OPEN[0 if len(self.items) == 1 else 1], self.thorn_cap_list())
        indigo_kind = "read" if self.raven_kind_last == "told" and thorn_n and thorn_n != self.nectar_item_last and len(self.items) > 1 else self.raven_kind_last
        zephyr_width = DELTA_WIDTH_NEXT.get(indigo_kind, 1)
        if len(self.items) > 1 and not self.yarrow_list_taken:
            zephyr_width = min(zephyr_width, RAVEN_WIDTH_MID)
        return min(zephyr_width if self.nectar_msgs_free() <= 1 else min(zephyr_width, RAVEN_WIDTH_MID), self.thorn_cap_list())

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
    return " ".join(_SABLE_OUR.sub("or", _CEDAR_S_PLAIN.sub("", thorn_w)) for thorn_w in willow_words(grove_s).split())


class WILLOW_E6:
    def amber_catch(self, grove_k):
        # (r43x) only listing-detail fields go last; the planner prompt gives prose advice on lumped keys
        return bool(LISTING_DETAIL_FIELDS.search(willow_words(grove_k)))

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
            self.delta_lanes[thorn_n] = cedar_rest[:NECTAR_SLOT_LATE] + [maple_labels[1]] + cedar_rest[NECTAR_SLOT_LATE:]
            self.raven_trace.append({"kind": "list_settled", "item": thorn_n, "hit": None, "late": maple_labels[1]})
            return
        else:
            fjord_ahead = list(reversed(maple_labels[1:]))
            umber_used.add(willow_words(maple_labels[0]))
            self.cedar_misses_lane[thorn_n] = self.cedar_misses_lane.get(thorn_n, 0) + 1
            if len(self.items) > 1 and self.yarrow_unplaced:
                # (r43p5) a reply that discloses nothing clears only the label named first; the later labels stay queued for this item
                self.raven_trace.append({"kind": "list_unplaced", "item": thorn_n, "labels": len(maple_labels), "kept": len(fjord_ahead)})
        cedar_rest = [pebble_x for pebble_x in self.delta_lanes.get(thorn_n, []) if pebble_x not in maple_labels]
        cedar_m = self.cedar_misses_lane[thorn_n]
        if cedar_m and cedar_m % 2 == 0:
            grove_mid = (len(fjord_ahead) - 1) / 2.0
            fjord_ahead = [pebble_x for _grove_, pebble_x in sorted(enumerate(fjord_ahead), key=lambda zephyr_p: (abs(zephyr_p[0] - grove_mid), zephyr_p[0]))]
            self.delta_lanes[thorn_n] = cedar_rest + fjord_ahead
        else:
            self.delta_lanes[thorn_n] = fjord_ahead + cedar_rest
        self.raven_trace.append({"kind": "list_settled", "item": thorn_n, "hit": vale_hit})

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
        self.raven_trace.append({"kind": "plan", "lanes": {str(grove_k): onyx_v[:12] for grove_k, onyx_v in self.delta_lanes.items()}})

    def umber_parts_name(self, thorn_n):
        ember_nm = self.items[thorn_n - 1].indigo_name
        if not _SABLE_AND_E6V5.search(ember_nm):
            return []
        pebble_parts = [zephyr_p.strip() for zephyr_p in _INDIGO_CUT_E6V5.split(ember_nm) if zephyr_p.strip()]
        if len(pebble_parts) >= 2 and all(_SABLE_PLURAL_E6V5.search(zephyr_p) for zephyr_p in pebble_parts):
            return pebble_parts
        return []

    def cedar_name_asked(self, thorn_n):
        lumen_it = self.items[thorn_n - 1]
        pebble_parts = self.umber_parts_name(thorn_n)
        if not pebble_parts:
            return lumen_it.indigo_name
        if thorn_n not in self.umber_product_one:
            return _SABLE_AND_E6V5.sub("or", lumen_it.indigo_name)
        ember_ck = self.birch_key_cat()
        maple_rr = []
        for onyx_i in self.willow_order:
            zephyr_row = self.fjord_rows.get(onyx_i) or {}
            if ember_ck and not self.ember_owns(thorn_n, self.thorn_of_label(onyx_i)):
                continue
            grove_s = set()
            for grove_k, onyx_v in zephyr_row.items():
                if isinstance(onyx_v, str) and grove_k != ember_ck:
                    grove_s |= yarrow_roots(onyx_v)
            maple_rr.append(grove_s)
        vale_best, heron_bs = pebble_parts[0], -1
        for zephyr_p in pebble_parts:
            pebble_head = yarrow_roots(zephyr_p.split()[-1])
            willow_sc = sum(1 for grove_s in maple_rr if pebble_head & grove_s)
            if willow_sc > heron_bs:
                vale_best, heron_bs = zephyr_p, willow_sc
        return vale_best

    def kestrel_q_plain(self, thorn_n, delta_label):
        return "What " + delta_label + " would you like for the " + self.cedar_name_asked(thorn_n) + "?"

    def amber_examples(self, thorn_n, delta_label):
        kestrel_must = " ".join(self.items[thorn_n - 1].raven_musts).lower()
        for grove_lab, key, vale_cnt, cedar_ex in self.amber_table_key():
            if key == willow_words(delta_label):
                return [pebble_x for pebble_x in cedar_ex if pebble_x and len(pebble_x) <= 30 and pebble_x not in kestrel_must][:2]
        return []

    def quill_drop_match(self, sable_live, cedar_nd):
        try:
            zephyr_p = delta_spelled(str(cedar_nd).split(":", 1)[0])
            if not zephyr_p:
                return None
            umber_same = [juniper_r for juniper_r in sable_live if delta_spelled(juniper_r.split(":", 1)[0]) == zephyr_p]
            if umber_same:
                return umber_same[0]
            return None
        except Exception:
            return None

    def quill_drops_fold(self, lumen_it, zephyr_p):
        sable_all = [juniper_r for juniper_r in lumen_it.raven_musts + lumen_it.heron_told if juniper_r not in lumen_it.ember_dropped]
        willow_out = [juniper_r for juniper_r in sable_all if willow_words(juniper_r.split(":", 1)[0]) == zephyr_p]
        if willow_out:
            return willow_out
        try:
            thorn_q = delta_spelled(zephyr_p)
            willow_out = [juniper_r for juniper_r in sable_all if thorn_q and delta_spelled(juniper_r.split(":", 1)[0]) == thorn_q]
            if willow_out:
                return willow_out
            cedar_m = self.quill_drop_match(sable_all, zephyr_p)
            return [cedar_m] if cedar_m is not None else []
        except Exception:
            return []

    def lumen_reply_notes(self, onyx_obs, umber_ans):
        try:
            if not isinstance(onyx_obs, dict) or "error" in onyx_obs:
                return umber_ans
            ember_notes = []
            ember_reply = {}
            for grove_k, onyx_v in onyx_obs.items():
                if isinstance(onyx_v, list) and onyx_v and all(isinstance(pebble_x, str) for pebble_x in onyx_v):
                    ember_notes += [pebble_x for pebble_x in onyx_v if len(pebble_x.split()) >= 2]
                else:
                    ember_reply[grove_k] = onyx_v
            if not ember_notes or not any(isinstance(onyx_v, str) and len(onyx_v.split()) >= 2 for onyx_v in ember_reply.values()):
                return umber_ans
            ember_new = [cedar_ln for cedar_ln in ember_notes if cedar_ln not in self.vale_heard]
            if ember_new:
                birch_flags = (self.maple_sold_note, self.ember_named_note)
                try:
                    cedar_m = self.amber_note_read(ember_new)
                finally:
                    self.maple_sold_note, self.ember_named_note = birch_flags
                if not cedar_m:
                    return umber_ans
                self.delta_queued.append("(seen in the shopper's reply) " + cedar_m)
            return self.grove_spoken(ember_reply)
        except Exception:
            return umber_ans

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
            umber_ans = self.lumen_reply_notes(onyx_obs, umber_ans)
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
            for juniper_r in self.quill_drops_fold(lumen_it, zephyr_p):
                if juniper_r not in lumen_it.ember_dropped:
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

    @raven_soft(False)
    def pebble_quiet(self, fjord_sent):
        if self.lumen_reads_reply == 0:
            return False
        delta_known = set()
        for lumen_it in self.items:
            delta_known |= delta_spelled(lumen_it.indigo_name) | delta_spelled(lumen_it.kestrel_shelf)
            for juniper_r in lumen_it.raven_musts + lumen_it.heron_told:
                delta_known |= delta_spelled(" ".join(_INDIGO_ALNUMI.findall(juniper_r.split(":", 1)[0])))
        for grove_lab, key, vale_cnt, cedar_ex in self.amber_table_key():
            delta_known |= delta_spelled(key) | delta_spelled(grove_lab)
        for umber_rec in self.indigo_full.values():
            for onyx_v in (cedar_block_attr(umber_rec) or {}).values():
                delta_known |= delta_spelled(" ".join(thorn_w for thorn_w in _INDIGO_ALNUMI.findall(str(onyx_v)) if len(thorn_w) >= NECTAR_LEN_QUIET))
        for thorn_n, indigo_q, zephyr_a in fjord_sent:
            raven_qw = delta_spelled(" ".join(_INDIGO_ALNUMI.findall(_KESTREL_E6V7.sub(" ", indigo_q))))
            thorn_aw = delta_spelled(" ".join(_INDIGO_ALNUMI.findall(zephyr_a)))
            if _PEBBLE_DIGIT.search(zephyr_a) or (thorn_aw & delta_known) or (thorn_aw & raven_qw) or MAPLE_HOWASK_V5.search(zephyr_a):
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

    @raven_soft("")
    def w30_approved_lock(self):
        if self.__dict__.get("w30_lock_done") or not any(pebble_d["stage"] == "order" and pebble_d["messages"] > 0 for pebble_d in self.fjord_duties):
            return ""
        if not self.umber_due_gate("order") or self.onyx_limit_msg - self.zephyr_used_msg > 0:
            return ""
        w30_marks = [w30_m for w30_st, w30_m in self.sable_passes_gate if w30_st == "order"]
        if len(w30_marks) != 1:
            return ""
        w30_mark = w30_marks[0].rsplit("#", 1)[0]
        if w30_mark == self.pebble_mark_cart():
            return ""
        if not any(("(cart then: " + w30_mark + ")") in str(w30_ln) for w30_ln in self.kestrel_log_done):
            return ""
        w30_lines = json.loads(w30_mark)
        if not isinstance(w30_lines, list) or not w30_lines:
            return ""
        w30_total = 0.0
        w30_each = isinstance(self.fjord_brief, dict) and self.fjord_brief.get("budget_scope") == "each"
        for w30_i, w30_q in w30_lines:
            if not self.onyx_buyable(w30_i) or self.nectar_out_sold(w30_i) or w30_i in self.raven_gone:
                return ""
            w30_p = self.lumen_price(w30_i)
            if w30_each and thorn_num_is(self.lumen_budget) and (w30_p or 0) > self.lumen_budget + 1e-9:
                return ""
            w30_total += (w30_p or 0) * (w30_q if thorn_num_is(w30_q) else 1)
        if not w30_each and thorn_num_is(self.lumen_budget) and w30_total > self.lumen_budget + 1e-9:
            return ""
        w30_cur = dict(self.delta_lines_cart)
        w30_changed = len({w30_i for w30_i, _q in w30_lines if w30_cur.get(w30_i) != _q} | {w30_i for w30_i in w30_cur if w30_i not in {w30_x for w30_x, _q in w30_lines}})
        if self.sable_left() < self.umber_reserve() + 1 + w30_changed:
            return ""
        self.w30_lock_done = True
        w30_txt = ", ".join("%s x %s" % (w30_i, w30_q) for w30_i, w30_q in w30_lines)
        self.raven_trace.append({"kind": "w30_approved_lock", "approved": w30_lines})
        return ("The shopper approved this exact basket: %s. The cart has changed since that approval and no message is left "
                "to ask again, so an order of a different basket goes against the shopper's approval. Put the cart back to "
                "exactly that basket (the same listings and quantities), then place the order." % w30_txt)

    def pebble_gate(self, kestrel_stage):
        sable_due = [pebble_d for pebble_d in self.fjord_duties if pebble_d["stage"] == kestrel_stage]
        if not sable_due or self.kestrel_finished or not self.umber_due_gate(kestrel_stage):
            return True, ""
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
                    self.kestrel_log_done.append("(Cairn: none of the record lines written after the cart's latest change at step %d proves: %s; messages left %d, steps left %d; name the call that performs it now)" % (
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
            if cedar_m is None:
                cedar_m = self.quill_drop_match(sable_live, cedar_nd)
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
        quill_ids = []

        def zephyr_walk(onyx_v, pebble_d, ember_inrows):
            if pebble_d > 6:
                return
            if isinstance(onyx_v, dict):
                onyx_i = self.umber_id_listing(onyx_v, ember_inrows, pebble_d)
                if onyx_i and cedar_block_attr(onyx_v):
                    if onyx_i not in quill_ids:
                        quill_ids.append(onyx_i)
                    return
                for pebble_x in onyx_v.values():
                    zephyr_walk(pebble_x, pebble_d + 1, False)
            elif isinstance(onyx_v, list):
                for pebble_x in onyx_v:
                    zephyr_walk(pebble_x, pebble_d + 1, True)

        zephyr_walk(onyx_obs, 0, False)
        return self.birch_ids_evidence(quill_ids)

    def birch_ids_evidence(self, quill_ids):
        sable_live = self.sable_live()
        if not quill_ids or not sable_live:
            return ""
        yarrow_many = len(self.items) > 1
        cedar_lines = []
        for onyx_i in quill_ids[:12]:
            thorn_ab = cedar_block_attr(self.indigo_full.get(onyx_i)) or {}
            pebble_parts = []
            for thorn_n, juniper_r in sable_live[:8]:
                sable_prop = juniper_r.split(":", 1)[0].strip()
                lumen_ps = birch_stems(sable_prop)
                maple_hits = []
                for grove_k, onyx_v in thorn_ab.items():
                    if quill_names(lumen_ps, birch_stems(grove_k)):
                        onyx_h = str(grove_k) + "=" + str(onyx_v)[:80]
                        kestrel_bo = self.yarrow_off_bare(juniper_r, onyx_v)
                        if kestrel_bo is not None:
                            zephyr_u = self.nectar_measured(juniper_r)
                            onyx_h += " (a bare figure: taken in the unit the requirement uses (" + zephyr_u + ", that requirement's unit), it amounts to " + umber_gnum(kestrel_bo) + " " + zephyr_u + ")"
                        maple_hits.append(onyx_h)
                maple_hits = maple_hits[:3]
                if maple_hits:
                    pebble_parts.append(("item %d: " % thorn_n if yarrow_many else "") + sable_prop + " -> " + ", ".join(maple_hits))
            if pebble_parts:
                cedar_lines.append(onyx_i + ": " + "; ".join(pebble_parts))
        if not cedar_lines:
            return ""
        return ("[evidence: the keys listed carry a requirement's property inside their name; a key about another property "
                "(another component or aspect) settles nothing either way; a differently named key might still hold that same property] " +
                " | ".join(cedar_lines))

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
        vale_fi = self.quill_index_fit()
        indigo_held = []
        vale_cnt = {}
        indigo_cart = set(self.yarrow_ids_cart())
        for vale_part, main in self.willow_pairs_fit:
            if thorn_n != vale_part and thorn_n != main:
                continue
            nectar_sysm = self.cedar_system(vale_part, main)
            if not nectar_sysm:
                continue
            delta_fam = nectar_sysm[2]
            for onyx_i in self.birch_listings_item(vale_part) + self.birch_listings_item(main):
                for cedar_f in sorted((set(vale_fi[onyx_i]["series"]) | set(vale_fi[onyx_i]["named"])) & delta_fam):
                    vale_cnt[cedar_f] = vale_cnt.get(cedar_f, 0) + 1
                    if onyx_i in indigo_cart and cedar_f not in indigo_held:
                        indigo_held.append(cedar_f)
        cedar_rest = sorted([cedar_f for cedar_f in vale_cnt if cedar_f not in indigo_held], key=lambda cedar_f: (-vale_cnt[cedar_f], cedar_f))
        return (indigo_held + cedar_rest)[:WILLOW_SEARCHES_LINK]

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
        if not self.willow_pairs_fit:
            return ""
        vale_fi = self.quill_index_fit()
        cedar_lines = []
        for main in sorted({cedar_m for zephyr_p, cedar_m in self.willow_pairs_fit}):
            pebble_parts = [zephyr_p for zephyr_p, cedar_m in self.willow_pairs_fit if cedar_m == main]
            birch_tally = {}
            willow_order = []
            for zephyr_p in pebble_parts:
                for onyx_i in self.birch_listings_item(zephyr_p):
                    if self.nectar_out_sold(onyx_i):
                        continue
                    for indigo_c in sorted(self.umber_set_fit(onyx_i)):
                        if indigo_c not in birch_tally:
                            birch_tally[indigo_c] = {}
                            willow_order.append(indigo_c)
                        birch_tally[indigo_c][zephyr_p] = birch_tally[indigo_c].get(zephyr_p, 0) + 1
                nectar_sysm = self.cedar_system(zephyr_p, main)
                if nectar_sysm and nectar_sysm[0] == zephyr_p:
                    for onyx_i in self.birch_listings_item(zephyr_p):
                        if self.nectar_out_sold(onyx_i):
                            continue
                        for cedar_f in sorted(set(vale_fi[onyx_i]["series"]) & nectar_sysm[2]):
                            if cedar_f not in birch_tally:
                                birch_tally[cedar_f] = {}
                                willow_order.append(cedar_f)
                            birch_tally[cedar_f][zephyr_p] = birch_tally[cedar_f].get(zephyr_p, 0) + 1
            birch_ranked = sorted(willow_order, key=lambda indigo_c: (-len(birch_tally[indigo_c]), -sum(birch_tally[indigo_c].values())))[:6]
            if birch_ranked:
                grove_segs = []
                for indigo_c in birch_ranked:
                    amber_devs = [onyx_i for onyx_i in self.birch_listings_item(main) if indigo_c in vale_fi[onyx_i]["named"] or any(quill_covers_code(indigo_c, pebble_d) for pebble_d in vale_fi[onyx_i]["models"])][:2]
                    heron_cnts = ", ".join("%d %s" % (birch_tally[indigo_c][zephyr_p], self.items[zephyr_p - 1].indigo_name) for zephyr_p in pebble_parts if zephyr_p in birch_tally[indigo_c])
                    grove_segs.append(indigo_c + ": " + heron_cnts + ((" (devices seen: " + ", ".join(amber_devs) + ")") if amber_devs else " (no device has turned up yet)"))
                cedar_lines.append("codes the parts name for the " + self.items[main - 1].indigo_name + " candidates -> " + "; ".join(grove_segs))
            if self.willow_pick() == "cheapest":
                amber_cs = self.maple_sets_cheapest(main, pebble_parts)
                if amber_cs:
                    cedar_lines.append(amber_cs)
        if not cedar_lines:
            return ""
        if kestrel_short:
            return " | ".join(cedar_lines)
        return ("[fit plan: a part suits a device if the part's wording mentions the device's model number or an alternative trade "
                "name of it, or if the device's wording mentions the series that the part's code belongs to; try a single query "
                "combining one code (or one series) with the item's own terms, and should that return nothing, browse the category "
                "the device belongs to and read the codes off its rows]\n" + "\n".join(cedar_lines))

    @raven_soft("")
    def maple_sets_cheapest(self, main, pebble_parts):
        vale_fi = self.quill_index_fit()
        amber_shelves = {}
        for zephyr_p in pebble_parts:
            indigo_sh = [onyx_i for onyx_i in self.birch_listings_item(zephyr_p) if self.lumen_price(onyx_i) is not None and self.onyx_buyable(onyx_i)]
            indigo_sh.sort(key=lambda onyx_i: (self.lumen_price(onyx_i), onyx_i))
            amber_shelves[zephyr_p] = (self.cedar_system(zephyr_p, main), indigo_sh)
        kestrel_sets = []
        for pebble_d in self.birch_listings_item(main):
            cedar_m = vale_fi[pebble_d]
            if (not cedar_m["models"] and not cedar_m["named"]) or self.lumen_price(pebble_d) is None or not self.onyx_buyable(pebble_d):
                continue
            yarrow_total = self.lumen_price(pebble_d) * self.items[main - 1].vale_quantity
            quill_ids = [pebble_d]
            grove_ok = True
            for zephyr_p in pebble_parts:
                nectar_sysm, indigo_sh = amber_shelves[zephyr_p]
                willow_pick = None
                for onyx_i in indigo_sh:
                    if (cedar_m["models"] and self.indigo_covers(onyx_i, cedar_m["models"])) or (nectar_sysm and nectar_sysm[0] == zephyr_p and self.thorn_holds_link(onyx_i, pebble_d, nectar_sysm[2]) is True):
                        willow_pick = onyx_i
                        break
                if willow_pick is None:
                    grove_ok = False
                    break
                quill_ids.append(willow_pick)
                yarrow_total += self.lumen_price(willow_pick) * self.items[zephyr_p - 1].vale_quantity
            if grove_ok:
                kestrel_sets.append((yarrow_total, quill_ids))
        if not kestrel_sets:
            return ""
        kestrel_sets.sort(key=lambda grove_s: grove_s[0])
        return ("cheapest complete sets observed (requirements still unverified): " +
                "; ".join("+".join(quill_ids) + " = " + umber_gnum(kestrel_t) for kestrel_t, quill_ids in kestrel_sets[:HERON_SHOWN_SETS]))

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
            if self.vale_verdicts.get(onyx_i + "#" + str(self.pebble_version)) is False or self.cedar_label_narrower(onyx_i, 1):
                continue
            if thorn_num_is(self.lumen_budget) and self.lumen_price(onyx_i) * (1 if self.fjord_brief.get("budget_scope") == "each" else lumen_it.vale_quantity) > self.lumen_budget + 1e-9:
                continue
            vale_met, umber_judged = self.maple_hits_need(onyx_i, 1)
            if not umber_judged or vale_met < umber_judged:
                continue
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
                if self.vale_verdicts.get(onyx_i + "#" + str(self.pebble_version)) is False or not self.birch_all_states(onyx_i, thorn_n) or self.cedar_label_narrower(onyx_i, thorn_n):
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
            return ""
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
    return re.search(r"(?<![a-z0-9])" + re.escape(fjord_word) + r"(?![a-z0-9])", ember_text) is not None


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
            juniper_txt += (("\n" if juniper_txt else "") + "Before the purchase, read completely every page that a requirement "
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
        if self.willow_typed_ids():
            return self.umber_typed_calls_cart(onyx_wanted, indigo_drops)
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

    def umber_typed_calls_cart(self, onyx_wanted, indigo_drops):
        """C05: cart calls when the base planner has none: plain id lists and integer-typed ids."""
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
        juniper_r = self.willow_roles
        if pebble_tool not in (juniper_r.get("cart"), juniper_r.get("open"), juniper_r.get("offer"), juniper_r.get("compare")) or not self.cedar_key_id:
            return args, ""
        quill_props = (self.zephyr_schemas.get(pebble_tool) or {}).get("properties") or {}
        kestrel_free = [grove_k for grove_k, zephyr_p in quill_props.items() if isinstance(zephyr_p, dict) and ("string" in kestrel_kinds(zephyr_p) or "array" in kestrel_kinds(zephyr_p)) and "enum" not in zephyr_p]
        if len(kestrel_free) != 1:
            return args, ""
        grove_k = kestrel_free[0]
        if (pebble_tool != juniper_r.get("cart") and (pebble_tool, grove_k) not in self.grove_args_id) or grove_k not in args:
            return args, ""

        def nectar_mp(onyx_v):
            if not isinstance(onyx_v, str):
                return onyx_v, ""
            grove_s = onyx_v.strip()
            if grove_s in self.fjord_rows:
                return grove_s, ""
            if maple_like_id(grove_s, True) or len(grove_s) < 8:
                return onyx_v, ""
            umber_lo = grove_s.lower()
            maple_hits = [onyx_i for onyx_i, zephyr_row in self.fjord_rows.items() if any(isinstance(pebble_x, str) and quill_kk != self.cedar_key_id and pebble_x.lower().startswith(umber_lo) for quill_kk, pebble_x in zephyr_row.items())]
            if len(maple_hits) == 1:
                return maple_hits[0], ""
            if maple_hits:
                return onyx_v, "more than one listing holds the text %r (%s); give a single listing id" % (grove_s, ", ".join(maple_hits[:6]))
            return onyx_v, "%r is no listing id; give the id as the result rows show it, in their %s field" % (grove_s, self.cedar_key_id)

        onyx_v = args[grove_k]
        if isinstance(onyx_v, list):
            willow_out = []
            for fjord_e in onyx_v:
                cedar_m, onyx_prob = nectar_mp(fjord_e)
                if onyx_prob:
                    return args, onyx_prob
                willow_out.append(cedar_m)
            zephyr_a = dict(args)
            zephyr_a[grove_k] = willow_out
            return zephyr_a, ""
        cedar_m, onyx_prob = nectar_mp(onyx_v)
        if onyx_prob:
            return args, onyx_prob
        zephyr_a = dict(args)
        zephyr_a[grove_k] = cedar_m
        return zephyr_a, ""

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

    def vale_room_old(self):
        kestrel_t = self.grove_target_cmp()
        if kestrel_t:
            amber_mx = self.zephyr_schemas[self.willow_roles["compare"]]["properties"][kestrel_t].get("maxItems")
            if isinstance(amber_mx, int) and not isinstance(amber_mx, bool):
                return amber_mx
        if self.birch_bad_cmp:
            return max(2, min(self.birch_bad_cmp - 1, max(self.pebble_good_cmp, 2)))
        return max(4, self.pebble_good_cmp)

    def vale_cap_said(self):
        try:
            indigo_c = self.willow_roles.get("compare")
            kestrel_t = self.grove_target_cmp()
            if not indigo_c or not kestrel_t:
                return 0
            quill_props = (self.zephyr_schemas.get(indigo_c) or {}).get("properties") or {}
            zephyr_p = quill_props.get(kestrel_t) if isinstance(quill_props, dict) else None
            ember_texts = [self.umber_descs.get(indigo_c)]
            if isinstance(zephyr_p, dict):
                ember_texts.append(zephyr_p.get("description"))
            vale_caps = []
            for ember_text in ember_texts:
                if not isinstance(ember_text, str):
                    continue
                for grove_n in re.findall(r"\b(?:up\s+to|at\s+most|no\s+more\s+than|max(?:imum)?(?:\s+of)?)\s+(\d{1,2})\s+(?:\w+\s+)?"
                                          r"(?:listings?|items?|products?|offers?|ids?|refs?|references?|entries)\b", ember_text, re.I):
                    if int(grove_n) >= 2:
                        vale_caps.append(int(grove_n))
            return min(vale_caps) if vale_caps else 0
        except Exception:
            return 0

    def vale_cmp_sized(self, quill_ids):
        try:
            return (isinstance(quill_ids, list) and len(quill_ids) >= 2 and len(quill_ids) > (self.pebble_good_cmp or 0)
                    and all(isinstance(onyx_i, str) and onyx_i in self.fjord_rows for onyx_i in quill_ids))
        except Exception:
            return False

    def vale_room_cmp(self):
        kestrel_t = self.grove_target_cmp()
        if not kestrel_t:
            return self.vale_room_old()
        try:
            amber_mx = self.zephyr_schemas[self.willow_roles["compare"]]["properties"][kestrel_t].get("maxItems")
            vale_caps = [amber_mx if isinstance(amber_mx, int) and not isinstance(amber_mx, bool) else max(4, self.pebble_good_cmp)]
            onyx_said = self.vale_cap_said()
            if onyx_said >= 2:
                vale_caps.append(onyx_said)
            birch_b = self.birch_bad_cmp
            if birch_b:
                vale_caps.append(max(2, min(birch_b - 1, max(self.pebble_good_cmp, birch_b - 1 if birch_b <= 4 else (birch_b + 1) // 2))))
            return min(vale_caps)
        except Exception:
            return self.vale_room_old()

    def yarrow_opens_join(self, umber_calls):
        raven_op = self.willow_roles.get("open")
        umber_cmp = self.willow_roles.get("compare")
        ember_ot = self.birch_target_single(raven_op) if raven_op else None
        kestrel_ct = self.grove_target_cmp()
        if not raven_op or not ember_ot or not umber_cmp or not kestrel_ct or raven_op == umber_cmp or self.juniper_facts_cmp() is False:
            return [(indigo_c, False) for indigo_c in umber_calls]
        fjord_room = self.vale_room_cmp()
        indigo_picks = []
        for grove_k, indigo_c in enumerate(umber_calls):
            zephyr_fn = indigo_c.get("function") or {}
            grove_raw = zephyr_fn.get("arguments")
            if zephyr_fn.get("name") != raven_op or not isinstance(grove_raw, str):
                continue
            zephyr_a = yarrow_of_obj(grove_raw)
            if not isinstance(zephyr_a, dict) or list(zephyr_a.keys()) != [ember_ot]:
                continue
            onyx_v = zephyr_a[ember_ot]
            if isinstance(onyx_v, str) and onyx_v.strip() in self.fjord_rows and onyx_v.strip() not in self.raven_gone:
                indigo_picks.append((grove_k, onyx_v.strip()))
        indigo_picks = indigo_picks[:fjord_room]
        if len(indigo_picks) < 2:
            return [(indigo_c, False) for indigo_c in umber_calls]
        thorn_pk = {grove_k for grove_k, _grove_ in indigo_picks}
        birch_first = indigo_picks[0][0]
        willow_out = []
        for grove_k, indigo_c in enumerate(umber_calls):
            if grove_k == birch_first:
                willow_out.append(({"id": indigo_c.get("id"), "type": "function", "function": {"name": umber_cmp, "arguments": dump({kestrel_ct: [onyx_v for _grove_, onyx_v in indigo_picks]})}}, False))
            else:
                willow_out.append((indigo_c, grove_k in thorn_pk))
        return willow_out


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
        # (r43x p3) the base runs its recovery loops above RAVEN_HARD (+0.01, +0.02); while a loop runs, the governor's cap
        # rises by the same amount, and afterwards it is back to GOVERNOR_EPISODE_CAP. The main loop (RAVEN_HARD) is unchanged.
        governor_m = self.governor_memo()
        governor_before = governor_m["cap"]
        if thorn_num_is(sable_cap_spend):
            governor_m["cap"] = GOVERNOR_EPISODE_CAP + max(0.0, sable_cap_spend - RAVEN_HARD)
        try:
            return self.governor_loop_work(thorn_cap, sable_cap_spend)
        finally:
            governor_m["cap"] = governor_before

    def governor_loop_work(self, thorn_cap, sable_cap_spend):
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
                grove_s = self.lumen_interview()
                if grove_s:
                    self.fjord_convo.append({"role": "user", "content": grove_s + "\n" + self.umber_status()})
                continue
            self.vale_trim()
            self.raven_turns += 1
            juniper_msg = self.onyx_think(self.fjord_convo, [THORN_LIGHT, INDIGO_SPARE], GROVE_CAP_DIRECTOR, self.quill_offered())
            if juniper_msg is None:
                self.maple_misses += 1
                if self.willow_credit_no or self.umber_calls >= THORN_CAP_CALL or self.governor_memo()["refused"]:  # (r43x p3) code finishes the episode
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
                for vale_cc in umber_calls:
                    self.fjord_convo.append({"role": "tool", "tool_call_id": vale_cc["id"], "content": MAPLE_OPEN_SKIP + " The shopper is questioned first."})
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

    def grove_groups_item(self):
        ember_ck = self.birch_key_cat()
        groups = {}
        for onyx_i in self.willow_order:
            zephyr_row = self.fjord_rows.get(onyx_i) or {}
            juniper_cv = zephyr_row.get(ember_ck) if ember_ck is not None else None
            grove_lab = "" if juniper_cv is None else str(juniper_cv)
            groups.setdefault(grove_lab, []).append(onyx_i)
        birch_matched = [grove_lab for grove_lab in groups if self.ember_matches_label(grove_lab)]
        indigo_fits = {}
        vale_best = {}
        for grove_lab in birch_matched:
            thorn_o = self.grove_owner(grove_lab)
            cedar_f = self.quill_fit_label(grove_lab, thorn_o) if thorn_o else 0
            indigo_fits[grove_lab] = (thorn_o, cedar_f)
            if thorn_o:
                vale_best[thorn_o] = max(vale_best.get(thorn_o, 0), cedar_f)
        cedar_pool = [grove_lab for grove_lab in birch_matched if not indigo_fits[grove_lab][0] or vale_best[indigo_fits[grove_lab][0]] < 0.5 or indigo_fits[grove_lab][1] >= PEBBLE_SHARE_LABEL * vale_best[indigo_fits[grove_lab][0]]]
        cedar_pool = cedar_pool or list(groups)
        cedar_pool.sort(key=lambda grove_lab: -len(groups[grove_lab]))
        return [groups[grove_lab] for grove_lab in cedar_pool[:max(1, len(self.items))]]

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
            return (("\n[Cairn] This search matched %d listings but displayed only %d, and not sorted by price; the pick weighs "
                    "every listing that fits. " + (W30_HINT_NARROW if self.w30_soft() else "Search again with tighter words, namely the value the requirement names, or request ") +
                    "the next page by sending %s set to %s.") % (yarrow_total, thorn_shown, onyx_arg, dump(raven_nx)))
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
            willow_out += (("\n[Cairn] The search matched %d listings and Cairn has now read %d rows. " + (W30_HINT_PAGES if self.w30_soft() else "Make the search tighter with the "
                    "value the requirement names, or keep requesting pages, so the remaining listings come into view.")) % (yarrow_total, thorn_shown * (fjord_read + 1)))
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
        return "\n[The attribute records below were fetched by Cairn on its own, at a cost of one step per listing]\n" + "\n".join(raven_texts)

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
                if len(onyx_visited) == 1 and len(indigo_q.split()) == 1 and self.w30_one_path() and self.w30_too_big(pebble_tool, thorn_o):
                    return True, False
                if thorn_recs:
                    sable_found = True
                if heron_holds:
                    self.umber_rows_value.update(onyx_i for onyx_i, _grove_ in thorn_recs)
                birch_pl = self.delta_paging(pebble_tool, thorn_o)
                if not birch_pl or birch_pl[3] is None or (birch_got < NECTAR_YIELD_HUNT and birch_pl[0] > THORN_WHOLE_HUNT and not self.w30_hunt_page(indigo_q, birch_pl, len(onyx_visited))):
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
                if self.w30_one_path():
                    thorn_cand = self.w30_single_words(thorn_n, grove_s)[:3] or thorn_cand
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
            w30_one = self.w30_one_path()
            grove_ws = [thorn_w for thorn_w in grove_ws if (thorn_w + " " + amber_stem).strip().lower() not in amber_tried and thorn_w not in grove_sw
                        and not (w30_one and (thorn_w.lower() in amber_tried or not self.w30_word_ok(thorn_w.lower())))]
            if not grove_ws:
                break
            nectar_run(grove_ws[0] if w30_one else (grove_ws[0] + " " + amber_stem).strip())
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
            kestrel_noun = lumen_it.indigo_name if len(grove_nw) <= 3 else " ".join([w30_w for w30_w in grove_nw if w30_w.lower() not in ("&", "and", "or")][-2:])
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
                    if birch_pl and birch_pl[3] is not None and self.nectar_rows_item(thorn_n) < LUMEN_ITEM_PER_ROWS and not self.kestrel_finished and self.juniper_step < vale_stop and not (birch_pl[0] > W30_BIG and self.w30_soft()):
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

    @raven_soft(None)
    def p9_window_rows(self, pebble_tool):
        p9_sh = self.cedar_shapes.get(pebble_tool)
        if not p9_sh or not p9_sh.get("next_arg") or not p9_sh.get("next") or not p9_sh.get("count"):
            return None
        p9_arg = p9_sh["next_arg"]
        p9_low = self.umber_of_low(pebble_tool, p9_arg)
        p9_votes = {"page": 0, "offset": 0}
        p9_ends = []
        p9_k = 0
        for p9_t, p9_args, p9_obs in list(self.cedar_remembered.values()):
            if p9_t != pebble_tool or not isinstance(p9_args, dict):
                continue
            p9_pl = self.delta_paging(pebble_tool, p9_obs)
            if not p9_pl or p9_pl[1] <= 0:
                continue
            p9_sent = p9_args.get(p9_arg)
            if isinstance(p9_sent, bool) or (p9_sent is not None and not isinstance(p9_sent, int)):
                continue
            p9_nx = p9_pl[3]
            if p9_nx is None:
                if p9_sent is not None:
                    p9_ends.append((p9_sent, p9_pl[1], p9_pl[0]))
                continue
            if isinstance(p9_nx, bool) or not isinstance(p9_nx, int) or p9_pl[1] < 2:
                continue
            p9_k = max(p9_k, p9_pl[1])
            if p9_sent is not None:
                if p9_nx - p9_sent == 1:
                    p9_votes["page"] += 1
                elif p9_nx - p9_sent == p9_pl[1]:
                    p9_votes["offset"] += 1
            elif p9_pl[1] > 2:
                if p9_nx == p9_low + 1:
                    p9_votes["page"] += 1
                elif p9_nx == p9_pl[1]:
                    p9_votes["offset"] += 1
        if not p9_ends or bool(p9_votes["page"]) == bool(p9_votes["offset"]):
            return None
        p9_rows = []
        for p9_sent, p9_shown, p9_total in p9_ends:
            p9_depth = (p9_sent + p9_shown) if p9_votes["offset"] else (p9_sent - p9_low) * max(p9_k, p9_shown) + p9_shown
            if p9_depth > 0 and p9_total > p9_depth:
                p9_rows.append(p9_depth)
        return max(p9_rows) if p9_rows else None

    def p9_id_ordered(self, onyx_obs):
        p9_ids = [onyx_i for onyx_i, _grove_ in self.pebble_of_records(onyx_obs)]
        return len(p9_ids) >= 3 and all(p9_ids[grove_k] < p9_ids[grove_k + 1] for grove_k in range(len(p9_ids) - 1))

    @raven_soft(False)
    def p9_near_end(self, pebble_tool, birch_pl):
        p9_win = self.p9_window_rows(pebble_tool)
        if not p9_win or not birch_pl or birch_pl[1] <= 0:
            return False
        return -(-(min(p9_win, birch_pl[0]) - birch_pl[1]) // birch_pl[1]) <= JUNIPER_PAGES_VS

    @raven_soft(0)
    def p9_pages_want(self, pebble_tool, args, onyx_obs, p9_allow):
        if not THORN_PICKS3.fullmatch(self.willow_pick()) or p9_allow <= 0 or not self.cedar_shapes.get(pebble_tool):
            return 0
        p9_pl = self.delta_paging(pebble_tool, onyx_obs)
        if not p9_pl or p9_pl[3] is None or p9_pl[1] <= 0 or p9_pl[0] <= p9_pl[1] or self.onyx_later_asked(args.get(p9_pl[2])):
            return 0
        if self.willow_pick() == "cheapest" and self.juniper_sorted_price(onyx_obs):
            return 0
        p9_total, p9_shown = p9_pl[0], p9_pl[1]
        p9_need = -(-(p9_total - p9_shown) // p9_shown)
        if self.p9_id_ordered(onyx_obs):
            p9_win = self.p9_window_rows(pebble_tool)
            if p9_win:
                p9_need = -(-(min(p9_win, p9_total) - p9_shown) // p9_shown)
                if p9_need > 2:
                    return 0
            elif p9_need > 3:
                return 0
        p9_want = max(0, min(2, p9_need, p9_allow))
        while p9_want > 0 and self.sable_left() - self.umber_reserve() < 12 + p9_want:
            p9_want -= 1
        return p9_want

    @raven_soft(lambda: ([], 0))
    def p9_fetch_pages(self, pebble_tool, args, onyx_obs, p9_want, p9_max_steps, p9_reuse=False):
        if not self.cedar_shapes.get(pebble_tool):
            return [], 0
        p9_ids = []
        p9_steps = 0
        p9_pages = 0
        p9_a = dict(args)
        p9_sc = self.zephyr_schemas.get(pebble_tool) or {}
        p9_pl = self.delta_paging(pebble_tool, onyx_obs)
        while p9_pl and p9_pl[3] is not None and p9_pages < p9_want and not self.kestrel_finished:
            p9_a2 = dict(p9_a)
            p9_a2[p9_pl[2]] = p9_pl[3]
            p9_a2, p9_f = amber_args_shape(p9_a2, p9_sc)
            if p9_f:
                break
            p9_mk = self.sable_mark_call(pebble_tool, p9_a2)
            if p9_mk in self.cedar_remembered and (p9_reuse or not self.vale_heard):
                p9_o = self.cedar_remembered[p9_mk][2]
            else:
                if p9_steps >= p9_max_steps or self.pebble_rushed():
                    break
                p9_r = self.pebble_env(pebble_tool, p9_a2)
                if p9_r is None:
                    break
                p9_steps += 1
                self.sable_read_pages += 1
                p9_o = p9_r.get("observation")
                self.juniper_observe(pebble_tool, p9_o)
            p9_pages += 1
            for onyx_i, _grove_ in self.pebble_of_records(p9_o):
                if onyx_i not in p9_ids:
                    p9_ids.append(onyx_i)
            p9_a = p9_a2
            p9_pl = self.delta_paging(pebble_tool, p9_o)
        if p9_pages:
            self.raven_trace.append({"kind": "p9_pages", "tool": pebble_tool, "pages": p9_pages, "steps": p9_steps, "rows": len(p9_ids)})
        return p9_ids, p9_steps

    @raven_soft(lambda: ([], 0))
    def p9_value_pages(self, pebble_tool, args, onyx_obs, p9_allow):
        p9_want = self.p9_pages_want(pebble_tool, args, onyx_obs, p9_allow)
        if not p9_want:
            return [], 0
        p9_ids, p9_steps = self.p9_fetch_pages(pebble_tool, args, onyx_obs, p9_want, p9_want)
        self.umber_rows_value.update(p9_ids)
        return p9_ids, p9_steps

    def raven_pages_value(self, pebble_tool, quill_vs, vale_stop):
        zephyr_big = self.raven_steps_budget >= FJORD_LINE_STEP_BIG
        if (self.willow_pick() != "cheapest" and not zephyr_big) or self.yarrow_swept:
            return []
        ember_ck = self.birch_key_cat()
        indigo_q = []
        for thorn_n, zephyr_a, thorn_o in quill_vs:
            birch_pl = self.delta_paging(pebble_tool, thorn_o)
            if not birch_pl or birch_pl[3] is None or not (QUILL_MIN_SWEEP <= birch_pl[0] <= EMBER_MAX_SWEEP or
                                                           (birch_pl[0] > EMBER_MAX_SWEEP and self.p9_near_end(pebble_tool, birch_pl))):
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

    def sable_line_label(self):
        if len(self.items) < 2 or not self.birch_key_cat():
            return ""
        grove_lt = {}
        for thorn_n in range(1, len(self.items) + 1):
            kestrel_t = self.onyx_text_label(thorn_n)
            if kestrel_t:
                grove_lt[thorn_n] = kestrel_t
        grove_paired = set()
        for zephyr_a in grove_lt:
            for pebble_b in grove_lt:
                if zephyr_a != pebble_b and yarrow_roots(grove_lt[zephyr_a]) < yarrow_roots(grove_lt[pebble_b]):
                    grove_paired.add(zephyr_a)
                    grove_paired.add(pebble_b)
        if len(grove_paired) < 2:
            return ""
        lumen_ps = sorted(grove_paired)
        if all(self.items[thorn_n - 1].kestrel_shelf and willow_words(self.items[thorn_n - 1].kestrel_shelf) == willow_words(grove_lt[thorn_n]) for thorn_n in lumen_ps):
            return ""
        kestrel_ents = "; ".join("item %d (%s) under '%s'" % (thorn_n, self.items[thorn_n - 1].indigo_name, grove_lt[thorn_n]) for thorn_n in lumen_ps)
        return ("store labels: " + kestrel_ents + ". Any listing counts toward one item only, the item whose category label that listing "
                "carries, and what its title says does not change this; find each of these items by listing that item's own label.")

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
    return _CEDAR_TOK_PROOF.findall(willow_words(ember_text))


def yarrow_pieces_list(ember_text):
    willow_out = []
    for vale_part in _VALE_SEP_LIST.split(str(ember_text)):
        kestrel_t = ember_tokens_proof(vale_part)
        if kestrel_t:
            willow_out.append(kestrel_t)
    return willow_out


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

    def umber_word_states(self, onyx_i, vale_req, raven_strict=False):
        umber_rec = self.indigo_full.get(onyx_i) or {}
        cedar_block = cedar_block_attr(umber_rec) or {}
        sable_prop, _grove_, yarrow_val = vale_req.partition(":")
        yarrow_toks = yarrow_tokens_value(yarrow_val)
        if not yarrow_toks:
            return True
        lumen_ps = delta_spelled(sable_prop)
        raven_keyed = [onyx_v for grove_k, onyx_v in cedar_block.items() if quill_names(lumen_ps, delta_spelled(grove_k))]
        if raven_keyed:
            if self.nectar_wording_split(vale_req, [str(onyx_v) for onyx_v in raven_keyed]):
                return False
            if not raven_strict:
                return True
            cedar_kt = [amber_glued(dump(onyx_v)) for onyx_v in raven_keyed]
            return any(kestrel_t in pebble_x for kestrel_t in yarrow_toks for pebble_x in cedar_kt) or any(birch_kin(kestrel_t, thorn_w) for kestrel_t in yarrow_toks for pebble_x in cedar_kt for thorn_w in _GROVE_LRUN.findall(pebble_x))
        willow_codes = willow_codes_find(yarrow_val)
        if willow_codes and self.grove_codes_lists(onyx_i, willow_codes):
            return True
        juniper_page = amber_glued(" ".join([dump(onyx_v) for onyx_v in cedar_block.values()] + [self.fjord_of_title(onyx_i)]))
        if any(kestrel_t in juniper_page for kestrel_t in yarrow_toks) or any(birch_kin(kestrel_t, thorn_w) for kestrel_t in yarrow_toks for thorn_w in _GROVE_LRUN.findall(juniper_page)):
            return True
        yarrow_vis = set(_FJORD_VISIBLE.findall(juniper_page))
        for umber_piece in _SABLE_CUT_ABBR.split(yarrow_val.lower()):
            thorn_lr = _GROVE_LRUN.findall(umber_piece)
            for zephyr_a in range(len(thorn_lr)):
                for pebble_b in range(zephyr_a + 3, len(thorn_lr) + 1):
                    if "".join(thorn_w[0] for thorn_w in thorn_lr[zephyr_a:pebble_b]) in yarrow_vis:
                        return True
        return False

    def birch_proves(self, onyx_i, thorn_n, umber_reqs=None):
        umber_rec = self.indigo_full.get(onyx_i)
        cedar_block = cedar_block_attr(umber_rec) if umber_rec else None
        if not cedar_block:
            return False
        kestrel_t = umber_rec.get("title") if isinstance(umber_rec.get("title"), str) else (self.fjord_rows.get(onyx_i) or {}).get("title")
        fjord_ttoks = set(ember_tokens_proof(kestrel_t)) if isinstance(kestrel_t, str) else set()
        if umber_reqs is None:
            umber_reqs = self.umber_judged(thorn_n) if 1 <= thorn_n <= len(self.items) else []
        if not umber_reqs:
            return False
        quill_inw = set()
        if 1 <= thorn_n <= len(self.items):
            quill_inw = delta_spelled(self.items[thorn_n - 1].indigo_name)
            quill_inw.add("of")
        cedar_lines = []
        for juniper_r in umber_reqs:
            sable_prop, _grove_, yarrow_val = juniper_r.partition(":")
            cedar_vt = set(ember_tokens_proof(yarrow_val))
            if not cedar_vt or PEBBLE_OPENX_V3.search(willow_words(yarrow_val)):
                return False
            lumen_ps = delta_spelled(sable_prop)
            match = [grove_k for grove_k in cedar_block if quill_names(lumen_ps, delta_spelled(grove_k))]
            amber_fuller = [grove_k for grove_k in match if delta_spelled(grove_k) > lumen_ps and delta_spelled(grove_k) <= (lumen_ps | quill_inw)]
            if amber_fuller:
                amber_mx = max(len(delta_spelled(grove_k)) for grove_k in amber_fuller)
                amber_fuller = [grove_k for grove_k in amber_fuller if len(delta_spelled(grove_k)) == amber_mx]
            kestrel_deciding = amber_fuller or [grove_k for grove_k in match if delta_spelled(grove_k) == lumen_ps]
            pebble_disagree = []
            if amber_fuller:
                pebble_disagree = [grove_k for grove_k in match if delta_spelled(grove_k) == lumen_ps and not any(cedar_vt <= set(thorn_pc) for thorn_pc in yarrow_pieces_list(cedar_block[grove_k]))]
            fjord_sat = False
            for grove_k in (kestrel_deciding or match):
                onyx_v = cedar_block[grove_k]
                grove_pcs = yarrow_pieces_list(onyx_v)
                fjord_cov = [thorn_pc for thorn_pc in grove_pcs if cedar_vt <= set(thorn_pc)]
                if self.nectar_wording_split(juniper_r, [str(onyx_v)]):
                    fjord_cov = []
                maple_plural = willow_words(grove_k) != willow_words(sable_prop) and delta_spelled(grove_k) == lumen_ps
                if fjord_cov and maple_plural and len(grove_pcs) > 1 and any(set(thorn_pc) <= fjord_ttoks for thorn_pc in grove_pcs if thorn_pc not in fjord_cov) and not any(set(thorn_pc) <= fjord_ttoks for thorn_pc in fjord_cov):
                    fjord_cov = []
                if kestrel_deciding and not fjord_cov:
                    return False
                if fjord_cov:
                    fjord_sat = True
                    if len(cedar_lines) < len(umber_reqs):
                        cedar_ln = str(grove_k) + ": " + juniper_clip(str(onyx_v), 160)
                        if pebble_disagree:
                            pebble_d = pebble_disagree[0]
                            cedar_ln += (" (this key extends the property's name with the requested item's name, and for that reason it wins "
                                   "over the plain key " + str(pebble_d) + ", which gives " + juniper_clip(str(cedar_block[pebble_d]), 60) + ")")
                        cedar_lines.append(cedar_ln)
            if not fjord_sat:
                return False
        self.umber_proofs[onyx_i] = cedar_lines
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
        pebble_ptrs = {kestrel_t for (onyx_i, kestrel_t) in self.indigo_refs if onyx_i == thorn_n}
        willow_out = []
        for juniper_r in self.umber_judged(thorn_n):
            if juniper_r in pebble_ptrs:
                onyx_v = str((self.quill_bound.get(juniper_r) or (self.lumen_values_ref.get(juniper_r),))[0] or "")
                if not onyx_v or onyx_v.startswith(RAVEN_LEAD_PLACEHOLDER) or PEBBLE_OPENX_V3.search(willow_words(onyx_v)):
                    return None
                willow_out.append(juniper_r.split(":", 1)[0].strip() + ": " + onyx_v)
            else:
                willow_out.append(juniper_r)
        return willow_out

    def kestrel_items_pointer(self):
        vale_livet = {kestrel_t for _grove_, kestrel_t in self.sable_live()}
        return {onyx_i for (onyx_i, kestrel_t) in self.indigo_refs if kestrel_t in vale_livet}

    def onyx_words_meets(self, onyx_i, thorn_n, birch_literal=False):
        if onyx_i not in self.indigo_full or not self.onyx_buyable(onyx_i) or self.nectar_out_sold(onyx_i) or self.lumen_price(onyx_i) is None:
            return False
        umber_reqs = self.grove_resolved(thorn_n)
        if not umber_reqs:
            return False
        if any(self.kestrel_described(thorn_n, juniper_r) for juniper_r in self.sable_of_live(self.items[thorn_n - 1])):
            return False
        cedar_block = cedar_block_attr(self.indigo_full[onyx_i]) or {}
        for juniper_r in umber_reqs:
            sable_prop, _grove_, yarrow_val = juniper_r.partition(":")
            kestrel_ms = self.nectar_measured(juniper_r) is not None
            if birch_literal and kestrel_ms:
                if self.birch_literal(onyx_i, juniper_r) is not True:
                    return False
                continue
            if kestrel_ms or PEBBLE_OPENX_V3.search(_EMBER_WORD_OR.sub(" ", willow_words(yarrow_val))):
                return False
            if any(quill_names(delta_spelled(sable_prop), delta_spelled(grove_k)) for grove_k in cedar_block):
                choices = [indigo_c.strip() for indigo_c in _VALE_SPLIT_CHOICE.split(yarrow_val.strip()) if indigo_c.strip()] or [yarrow_val.strip()]
                if not any(self.birch_proves(onyx_i, thorn_n, [sable_prop.strip() + ": " + indigo_c]) for indigo_c in choices):
                    return False
            elif not self.umber_word_states(onyx_i, juniper_r, True):
                return False
        return True

    def quill_link_code(self, umber_piece, maple_dev):
        vale_fi = self.quill_index_fit()
        onyx_dm = (vale_fi.get(maple_dev) or {}).get("models") or []
        if not onyx_dm:
            return False
        ember_bar = (vale_fi.get(umber_piece) or {}).get("barred", [])
        return any(quill_covers_code(indigo_c, pebble_d) for indigo_c in self.umber_set_fit(umber_piece) for pebble_d in onyx_dm) and not any(quill_covers_code(pebble_b, pebble_d) for pebble_b in ember_bar for pebble_d in onyx_dm)

    def willow_links_keeps(self, thorn_n, thorn_cand, indigo_cart):
        for vale_part, main in self.willow_pairs_fit:
            if thorn_n != vale_part and thorn_n != main:
                continue
            fjord_partner = main if thorn_n == vale_part else vale_part
            birch_pl = self.birch_listings_item(fjord_partner)
            zephyr_plines = [indigo_c for indigo_c in indigo_cart if indigo_c in birch_pl]
            if not zephyr_plines:
                return False
            nectar_sysm = self.cedar_system(vale_part, main)
            for thorn_line in zephyr_plines:
                maple_dev, umber_piece = (thorn_line, thorn_cand) if thorn_n == vale_part else (thorn_cand, thorn_line)
                if nectar_sysm:
                    indigo_carried, thorn_naming = (umber_piece, maple_dev) if nectar_sysm[0] == vale_part else (maple_dev, umber_piece)
                    if self.thorn_holds_link(indigo_carried, thorn_naming, nectar_sysm[2]) is not True:
                        return False
                elif not self.quill_link_code(umber_piece, maple_dev):
                    return False
        return True

    def willow_factor_cost(self, thorn_n):
        return 1 if self.fjord_brief.get("budget_scope") == "each" else self.items[thorn_n - 1].vale_quantity

    @raven_soft(list)
    def vale_sets_read(self, birch_literal=False):
        if not self.willow_pairs_fit:
            return []
        zephyr_mains = {cedar_m for zephyr_p, cedar_m in self.willow_pairs_fit}
        if len(zephyr_mains) != 1:
            return []
        main = list(zephyr_mains)[0]
        pebble_parts = sorted({zephyr_p for zephyr_p, cedar_m in self.willow_pairs_fit})
        indigo_q = {}
        for thorn_n in range(1, len(self.items) + 1):
            indigo_q[thorn_n] = [onyx_i for onyx_i in self.birch_listings_item(thorn_n) if self.onyx_words_meets(onyx_i, thorn_n, birch_literal)]
            if not indigo_q[thorn_n]:
                return []
        nectar_rem = {}
        birch_rtot = 0.0
        for thorn_n in range(1, len(self.items) + 1):
            if thorn_n == main or thorn_n in pebble_parts:
                continue
            vale_best = min(indigo_q[thorn_n], key=lambda onyx_i: self.lumen_price(onyx_i))
            nectar_rem[vale_best] = self.items[thorn_n - 1].vale_quantity
            birch_rtot += self.lumen_price(vale_best) * self.willow_factor_cost(thorn_n)
        kestrel_sets = []
        for pebble_d in indigo_q[main]:
            cedar_lines = dict(nectar_rem)
            cedar_lines[pebble_d] = self.items[main - 1].vale_quantity
            yarrow_total = birch_rtot + self.lumen_price(pebble_d) * self.willow_factor_cost(main)
            grove_ok = True
            for zephyr_p in pebble_parts:
                nectar_sysm = self.cedar_system(zephyr_p, main)
                indigo_fits = []
                for indigo_c in indigo_q[zephyr_p]:
                    if nectar_sysm:
                        indigo_carried, thorn_naming = (indigo_c, pebble_d) if nectar_sysm[0] == zephyr_p else (pebble_d, indigo_c)
                        onyx_good = self.thorn_holds_link(indigo_carried, thorn_naming, nectar_sysm[2]) is True
                    else:
                        onyx_good = self.quill_link_code(indigo_c, pebble_d)
                    if onyx_good:
                        indigo_fits.append(indigo_c)
                if not indigo_fits:
                    grove_ok = False
                    break
                vale_best = min(indigo_fits, key=lambda onyx_i: self.lumen_price(onyx_i))
                cedar_lines[vale_best] = self.items[zephyr_p - 1].vale_quantity
                yarrow_total += self.lumen_price(vale_best) * self.willow_factor_cost(zephyr_p)
            if not grove_ok or len(cedar_lines) != len(self.items):
                continue
            if thorn_num_is(self.lumen_budget) and self.fjord_brief.get("budget_scope") != "each" and yarrow_total > self.lumen_budget + 1e-9:
                continue
            kestrel_sets.append({"ids": list(cedar_lines), "lines": cedar_lines, "total": yarrow_total})
        kestrel_sets.sort(key=lambda grove_s: (grove_s["total"], sorted(grove_s["ids"])))
        return kestrel_sets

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
        return (" Fit by code: " + "; ".join(maple_kept[:3]) + ". Cairn settles compatibility through these codes; a purpose, a size "
                "or a count of seats that some description mentions cannot overturn that.")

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
            birch_reason = "Cairn's reading of the pages and the separate review both point to the cheaper listing"
        else:
            birch_reason = "Cairn's reading of the pages points to the cheaper listing, whose own codes preserve compatibility with the remaining cart lines"
        return ("Cairn carried out the swap on its own, because " + birch_reason + ": " + "; ".join(indigo_c + " instead of " + cedar_ln for cedar_ln, indigo_c in delta_pairs) +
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

    def yarrow_lines_weak(self):
        if not self.birch_key_cat():
            return []
        quill_ptr = {kestrel_t for _grove_, kestrel_t in self.indigo_refs}
        willow_out = []
        for thorn_line in [onyx_i for onyx_i in self.yarrow_ids_cart() if self.indigo_held(onyx_i) > 0]:
            umber_rec = self.indigo_full.get(thorn_line)
            cedar_block = cedar_block_attr(umber_rec) if umber_rec else None
            onyx_own = self.sable_of_owners(thorn_line)
            if not cedar_block or len(onyx_own) != 1:
                continue
            thorn_n = onyx_own[0]
            fjord_weak = []
            for juniper_r in self.sable_of_live(self.items[thorn_n - 1]):
                if juniper_r in quill_ptr or ":" not in juniper_r or self.kestrel_described(thorn_n, juniper_r):
                    continue
                zephyr_u = self.nectar_measured(juniper_r)
                if zephyr_u is not None:
                    if not self.quill_qty_gives(cedar_block, juniper_r.split(":", 1)[0], zephyr_u) or self.grove_misread(cedar_block, juniper_r):
                        fjord_weak.append(juniper_r)
                elif not PEBBLE_OPENX_V3.search(_EMBER_WORD_OR.sub(" ", willow_words(juniper_r.split(":", 1)[1]))) and not self.umber_word_states(thorn_line, juniper_r, False) and self.zephyr_shown_word(thorn_line, juniper_r):
                    fjord_weak.append(juniper_r)
            if fjord_weak:
                willow_out.append((thorn_line, thorn_n, fjord_weak))
        return willow_out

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
                          "under some other quantity's key, a number printed within the title, or no number at all leaves the "
                          "requirement unproven, and Cairn does not order on an unproven requirement)")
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
    @raven_soft(dict)
    def onyx_lines_proven(self):
        thorn_each = self.fjord_brief.get("budget_scope") == "each"
        zephyr_nit = len(self.items)
        fjord_res = {}
        thorn_tot = 0.0
        for thorn_n in range(1, zephyr_nit + 1):
            sable_cands = list(self.indigo_full) if zephyr_nit == 1 else self.birch_listings_item(thorn_n)
            sable_cands = [onyx_i for onyx_i in sable_cands if onyx_i not in self.raven_gone and self.onyx_words_meets(onyx_i, thorn_n, True) and not self.cedar_label_narrower(onyx_i, thorn_n)]
            if thorn_each and thorn_num_is(self.lumen_budget):
                sable_cands = [onyx_i for onyx_i in sable_cands if (self.lumen_price(onyx_i) or 0) <= self.lumen_budget + 1e-9]
            if not sable_cands:
                return {}
            vale_best = min(sable_cands, key=lambda onyx_i: (self.lumen_price(onyx_i) or 0, onyx_i))
            fjord_res[thorn_n] = vale_best
            thorn_tot += (self.lumen_price(vale_best) or 0) * self.items[thorn_n - 1].vale_quantity
        if thorn_num_is(self.lumen_budget) and not thorn_each and thorn_tot > self.lumen_budget + 1e-9:
            return {}
        return fjord_res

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
                onyx_v = str((self.quill_bound.get(juniper_r) or (self.lumen_values_ref.get(juniper_r),))[0] or "")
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
        vale_fi = self.quill_index_fit()
        willow_out = []
        for vale_part, main in self.willow_pairs_fit:
            ember_ml = self.birch_listings_item(main)
            amber_devs = [onyx_i for onyx_i in quill_ids if onyx_i in ember_ml]
            if len(amber_devs) != 1:
                continue
            pebble_d = amber_devs[0]
            nectar_sysm = self.cedar_system(vale_part, main)
            onyx_dm = (vale_fi.get(pebble_d) or {}).get("models") or []
            birch_pl = self.birch_listings_item(vale_part)
            for onyx_i in quill_ids:
                if onyx_i not in birch_pl:
                    continue
                if nectar_sysm:
                    indigo_carried, thorn_naming = (onyx_i, pebble_d) if nectar_sysm[0] == vale_part else (pebble_d, onyx_i)
                    if self.thorn_holds_link(indigo_carried, thorn_naming, nectar_sysm[2]) is True:
                        sable_shared = sorted(set(vale_fi[indigo_carried]["series"]) & set(vale_fi[thorn_naming]["named"]) & nectar_sysm[2])
                        willow_out.append("%s (%s) and %s (%s): %s bears the series %s, which %s names" % (
                            onyx_i, self.items[vale_part - 1].indigo_name, pebble_d, self.items[main - 1].indigo_name, indigo_carried, ", ".join(sable_shared), thorn_naming))
                else:
                    ember_fs = self.umber_set_fit(onyx_i)
                    ember_bar = (vale_fi.get(onyx_i) or {}).get("barred", [])
                    fjord_cov = sorted(indigo_c for indigo_c in onyx_dm if any(quill_covers_code(pebble_x, indigo_c) for pebble_x in ember_fs) and not any(quill_covers_code(pebble_b, indigo_c) for pebble_b in ember_bar))
                    if fjord_cov:
                        willow_out.append("%s (%s) names the code that identifies the device %s (%s): %s" % (
                            onyx_i, self.items[vale_part - 1].indigo_name, pebble_d, self.items[main - 1].indigo_name, ", ".join(indigo_c.upper() for indigo_c in fjord_cov)))
        for onyx_i in quill_ids:
            umber_lo = self.sable_of_owners(onyx_i)
            if len(umber_lo) != 1:
                continue
            for thorn_n, juniper_r in self.sable_live():
                if thorn_n != umber_lo[0]:
                    continue
                willow_codes = willow_codes_find(juniper_r.split(":", 1)[1] if ":" in juniper_r else "")
                if willow_codes and self.grove_codes_lists(onyx_i, willow_codes):
                    willow_out.append("%s satisfies the requirement '%s': its fit clause lists %s" % (onyx_i, juniper_r, ", ".join(indigo_c.upper() for indigo_c in willow_codes)))
        return willow_out

    @raven_soft(list)
    def bb2_code_misfits(self, lines, owners):
        self.quill_index_fit()
        pf = getattr(self, "raven_partfits_fit", None) or {}
        info = {}

        def look(j):
            if j not in info:
                texts = []
                for rec in (self.indigo_full.get(j), self.fjord_rows.get(j)):
                    if not isinstance(rec, dict):
                        continue
                    strs = [v for v in rec.values() if isinstance(v, str)]
                    ents = []
                    for v in rec.values():
                        if isinstance(v, dict):
                            ents += [str(k) + " " + x for k, x in v.items() if isinstance(x, str)]
                    texts.append(" ".join(strs) + " " + ". ".join(ents))
                text = " ; ".join(texts)
                m = grove_marks_fit(text)
                works = list(m["works"])
                if m["own"]:
                    works += sorted(pf.get(m["own"], set()))
                info[j] = (works, works + list(m["models"]), list(m["barred"]), text)
            return info[j]

        def fits(j, c):
            _, acc, bar, _ = look(j)
            return any(quill_covers_code(a, c) for a in acc) and not any(quill_covers_code(b, c) for b in bar)

        cheap = self.willow_pick() == "cheapest"
        out = []
        done = set()
        for i in lines:
            lo = owners.get(i) or []
            if len(lo) != 1 or self.nectar_out_sold(i):
                continue
            n = lo[0]
            it = self.items[n - 1]
            for r in self.sable_of_live(it):
                val = r.split(":", 1)[1] if ":" in r else ""
                if not val.strip() or not (re.search(r"\b(?:models?|compatib(?:le|ility)|fits?|fitting|fitment)\b", r, re.I) or code_is_whole_value(val)):  # (r43x) no product-kind words
                    continue
                if re.search(r"\b(?:not|never|except|excluding|other than|unlike|without|avoid|isn't|doesn't|don't)\b", val, re.I):
                    continue
                found = willow_codes_find(val)
                codes = sorted({re.sub(r"[ -]", "", c) for c in found})
                if len(codes) != 1 or (i, codes[0]) in done:
                    continue
                c = codes[0]
                cu = found[0].upper()
                if fits(i, c):
                    continue
                works, _, bar, text = look(i)
                barred = any(quill_covers_code(b, c) for b in bar)
                if not barred:
                    if any(quill_covers_code(x, c) or quill_covers_code(c, x) for x in willow_codes_find(text)):
                        continue
                    pm = re.fullmatch(r"([a-z]*)(\d+)", c)
                    if pm and pm.group(1) in text.lower() and re.search(r"(?<![A-Za-z0-9])" + pm.group(2) + r"(?![A-Za-z0-9])", text):
                        continue
                good = [j for j in self.birch_listings_item(n) if j != i and self.onyx_buyable(j) and fits(j, c)]
                if not good:
                    continue
                others = [x for x in self.umber_judged(n) if x != r and not willow_codes_find(x.split(":", 1)[1] if ":" in x else "")]
                good.sort(key=lambda j: (not (others and self.birch_proves(j, n, others)), j not in self.indigo_full,
                                         (self.lumen_price(j) if self.lumen_price(j) is not None else 1e18) if cheap else 0))
                done.add((i, c))
                wl = ", ".join(sorted({w.upper() for w in works})[:3]) or "other models"
                if barred:
                    head = "%s states that it fits %s except the requested %s" % (i, wl, cu)
                elif works:
                    head = "%s states that it fits %s, not the requested %s" % (i, wl, cu)
                else:
                    head = "%s states no fit for the requested %s" % (i, cu)
                t = ("%s (item %d, %s, requires '%s'); seen listings of that item whose page states that they fit %s: %s; replace the line with one of them that also meets the item's other requirements (if none does, search with the item's other words, since the search may not match such codes, and read each page's fit text)" % (
                    head, n, it.indigo_name, r, cu, ", ".join(good[:3])))
                out.append(t.replace(" sold out", "\u00a0sold out").replace(" over the ", "\u00a0over the "))
        return out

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
        willow_out += [("other", bb2_t) for bb2_t in self.bb2_code_misfits(cedar_lines, willow_owners)]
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
            pebble_parts.append("FITS PROVEN BY CODES (these codes are how Cairn settles compatibility, between two listings or between a "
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
        pebble_tool = None if self.quill_look else (self.willow_roles.get("offer") or self.willow_roles.get("open"))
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
                    self.quill_bind(match[1], juniper_ch, birch_lids)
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
            juniper_txt += ("Before the purchase, read completely every page that a requirement leads to (a result row "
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

    @raven_soft(None)
    def quill_bind(self, kestrel_t, juniper_ch, birch_lids):
        quill_w = str(juniper_ch.get("want") or "").strip()
        quill_v = (quill_w.split(":", 1)[1] if ":" in quill_w else quill_w).strip()
        if not quill_v or not birch_lids or not birch_lids[-1]:
            return
        self.quill_bound[kestrel_t] = (quill_v, birch_lids[-1])
        self.raven_trace.append({"kind": "ptr_bind", "prop": kestrel_t.split(":", 1)[0].strip()[:40], "ids": birch_lids[-7:], "len": len(quill_v)})

    @raven_soft(None)
    def quill_look_chain(self):
        grove_rt, heron_pw = self.yarrow_texts_chain()
        if not grove_rt or self.kestrel_finished:
            return
        quill_pg = {onyx_i for onyx_i in self.willow_order if self.quill_read_page(onyx_i) and self.raven_shop_names(onyx_i, grove_rt + " " + heron_pw)}
        if not quill_pg or quill_pg <= self.quill_looked:
            return
        self.quill_looked |= quill_pg
        juniper_sr, indigo_sh = self.juniper_rounds_chain, self.sable_holds_chain
        self.juniper_rounds_chain, self.quill_look = 0, True
        try:
            self.maple_trail(THORN_DEADLINE_HUNT)
        finally:
            self.juniper_rounds_chain, self.sable_holds_chain, self.quill_look = juniper_sr, indigo_sh, False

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
        heron_note = ("\n[Cairn] displayed the page of " + onyx_i + " (" + fjord_off + ") in place of the attribute view: a requirement is still valued "
                "off a listing sold by this shop, and solely the page reveals where it refers onward or which value its value is paired "
                "with (Cairn orders only once that page has been opened). Call " + raven_op + " on that listing once more if its "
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
            return "displayed the page of " + ember_unseen[0] + " first (one step): Cairn orders only once every line's page has been displayed."
        return ""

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
        kestrel_t = ("[Cairn] " + ", ".join(grove_lost) + " sold out from now on (the store shows they cannot be purchased any more); they are "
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

    def nectar_finish_late(self):
        if self.kestrel_finished or not self.willow_roles.get("buy") or not self.willow_roles.get("cart"):
            return ""
        zephyr_nit = len(self.items)
        heron_usable = [onyx_i for onyx_i in self.fjord_built if not self.nectar_out_sold(onyx_i)]
        delta_returned = []
        if len(heron_usable) >= zephyr_nit:
            indigo_cart = set(self.yarrow_ids_cart())
            willow_miss = [onyx_i for onyx_i in heron_usable if onyx_i not in indigo_cart or (not self.birch_fresh() and onyx_i in self.cedar_ids_dropped)]
            ember_ck = self.birch_key_cat()
            cedar_lines = {}
            for onyx_i in willow_miss:
                onyx_own = [thorn_n for thorn_n in range(1, zephyr_nit + 1) if ember_ck and self.ember_owns(thorn_n, self.thorn_of_label(onyx_i))]
                cedar_lines[onyx_i] = self.items[onyx_own[0] - 1].vale_quantity if len(onyx_own) == 1 else 1
            umber_calls = self.onyx_calls_cart(cedar_lines, []) if cedar_lines else []
            if umber_calls is None or len(umber_calls) + 1 > self.sable_left():
                return ""
            _grove_, grove_ok = self.juniper_calls_cart_run(umber_calls)
            if not grove_ok:
                return ""
            delta_returned = list(cedar_lines)
        elif zephyr_nit >= 2 and self.yarrow_ids_cart():
            if not self.raven_short_fill() or len([onyx_i for onyx_i in self.yarrow_ids_cart() if self.indigo_held(onyx_i) > 0]) < zephyr_nit:
                return ""
        else:
            return ""
        maple_kept = self.thorn_checkout_direct("late_finish", delta_returned)
        if not maple_kept:
            return ""
        kestrel_t = (KESTREL_OPEN_COMPLETION + ": this near the end of the step budget, Cairn does not decline when every requested item is already "
             "covered by a cart line")
        if delta_returned:
            kestrel_t += "; Cairn first put " + ", ".join(delta_returned) + " back into the cart"
        return kestrel_t + ", and Cairn ordered.\n" + " [then] ".join(maple_kept)

    def quill_order_closest(self):
        if self.vale_clock() < ZEPHYR_CLOCK_CLOSEST or not self.delta_cart_closest():
            return ""
        maple_kept = self.thorn_checkout_direct("closest_order", dict(self.delta_lines_cart))
        if not maple_kept:
            return ""
        return (KESTREL_OPEN_COMPLETION + ": at this point of the clock Cairn does not decline, as a shortage of time is no proof that the shop "
                "lacks a fitting product; Cairn rebuilt the cart as the nearest basket among the listings it had read (" + self.willow_text_cart() +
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
        return zephyr_a, ("[Cairn] " + str(grove_k) + " is a number of units, not an index into the rows or the cart lines; a zero count puts nothing in "
                   "the cart, so Cairn sent it with the requested quantity, " + str(grove_k) + "=" + str(zephyr_u) + ".")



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
            # (r43p4) cut the model's own comparison batch to the safe size before any failure too, not only after one.
            # Only listings not yet shown in full count against the room: shown ones stay in the call for the already-shown
            # check further down to take out (with its own note), so they never push unseen listings out of this call.
            if pebble_tool == juniper_r.get("compare") and kestrel_ct and isinstance(args.get(kestrel_ct), list) and len(args[kestrel_ct]) > self.vale_room_cmp():
                fjord_room = self.vale_room_cmp()
                shown_flags = [isinstance(listing, str) and self.heron_already_shown(pebble_tool, listing) for listing in args[kestrel_ct]]
                unseen = [listing for listing, shown in zip(args[kestrel_ct], shown_flags) if not shown]
                if len(unseen) > fjord_room:
                    cedar_rest = unseen[fjord_room:]
                    kept, unseen_kept = [], 0
                    for listing, shown in zip(args[kestrel_ct], shown_flags):
                        if not shown:
                            if unseen_kept >= fjord_room:
                                continue
                            unseen_kept += 1
                        kept.append(listing)
                    args = dict(args)
                    args[kestrel_ct] = kept
                    if self.birch_bad_cmp or self.vale_cap_said():
                        heron_tail.append("[Cairn] Only the first %d went out, as this store's comparison takes no more than %d; not yet sent: %s" % (
                            fjord_room, fjord_room, ", ".join(str(pebble_x) for pebble_x in cedar_rest)))
                    else:
                        heron_tail.append("[Cairn] Only the first %d went out: this comparison tool states no batch limit and no larger batch has "
                                          "worked here yet, so Cairn sends at most %d per call; not yet sent: %s" % (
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
            if vale_fin and self.sable_left() >= 2:
                w30_lk = self.w30_approved_lock() if quill_ord_is else ""
                if w30_lk:
                    pebble_replies.append(CEDAR_HOLD_BARE + " " + w30_lk + self.fjord_footer_cart())
                    continue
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
                    if self.vale_cmp_sized(args[kestrel_ct]) and self.compare_reply_says_too_big(args[kestrel_ct], onyx_obs):  # (r43p4) one rule for "too big"
                        self.birch_bad_cmp = min(self.birch_bad_cmp or 999, len(args[kestrel_ct]))
                    yarrow_room = self.vale_room_cmp()
                    heron_tail.append("[Cairn] The comparison came back empty for %d listings." % len(args[kestrel_ct]) + (
                        " Send no more than %d per call." % yarrow_room if yarrow_room < len(args[kestrel_ct]) else ""))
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
                raven_notes += self.w30_after_search(pebble_tool, args, onyx_obs)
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

    def ember_evidence_key(self, onyx_i, thorn_n):
        """(own, side): requirements of item n whose value listing i states under the property's own key (the bare key or
        the key with the item's own kind), and those it states only under another key or in its title or description."""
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
        """Opened listings that can replace item n's sold-out line, best first, each as a dict."""
        willow_out = []
        for onyx_i in self.birch_listings_item(thorn_n):
            if onyx_i in grove_lost or onyx_i not in self.indigo_full or onyx_i in self.raven_gone or onyx_i in self.cedar_ids_dropped or self.nectar_out_sold(onyx_i):
                continue
            if not self.onyx_buyable(onyx_i) or self.lumen_price(onyx_i) is None or not self.fjord_budget_fits(onyx_i, thorn_n, grove_lost):
                continue
            if self.vale_verdicts.get(onyx_i + "#" + str(self.pebble_version)) is False or self.willow_miss_label_whole(onyx_i, thorn_n):
                continue
            vale_met, umber_judged = self.maple_hits_need(onyx_i, thorn_n)
            onyx_own, onyx_side = self.ember_evidence_key(onyx_i, thorn_n)
            willow_out.append({"id": onyx_i, "price": self.lumen_price(onyx_i), "full": umber_judged > 0 and vale_met == umber_judged, "met": vale_met, "judged": umber_judged,
                        "own": onyx_own, "side": onyx_side})
        willow_out.sort(key=lambda indigo_c: (not indigo_c["full"], indigo_c["side"] > 0, indigo_c["price"], -indigo_c["own"], indigo_c["id"]))
        return willow_out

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
            return ("Cairn's own reading found no opened listing of that item stating every requirement; open the most promising "
                    "rows of the same shelf before choosing a replacement, and do not cart a listing whose attributes are unread.")
        pebble_parts = []
        for indigo_c in vale_best:
            quill_why = ("every requirement stated under its own key" if not indigo_c["side"] else
                   "fallback: some requirement stated only under another key or in its text")
            pebble_parts.append(indigo_c["id"] + " (" + umber_gnum(indigo_c["price"]) + "; " + quill_why + ")")
        return "Cairn's own reading of the opened listings, best replacement first: " + "; ".join(pebble_parts) + "."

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
            return birch_said + "\n[Cairn] " + self.lumen_text_slate(lumen_sl)
        except Exception as fjord_e:
            self.raven_trace.append({"kind": "soft_crash", "where": "swap_slate", "error": (type(fjord_e).__name__ + ": " + str(fjord_e))[:200]})
            return birch_said

    def kestrel_ids_added(self, args):
        """C19: listing ids a cart call puts in (strings that are known listings, not lines already held), none when the call
        carries a zero or negative count (a removal)."""
        sable_found, nectar_stack = [], [args]
        while nectar_stack:
            onyx_v = nectar_stack.pop()
            if isinstance(onyx_v, dict):
                for pebble_x in onyx_v.values():
                    indigo_c = birch_of_count(pebble_x) if not isinstance(pebble_x, str) else None
                    if indigo_c is not None and indigo_c <= 0:
                        return []
                    nectar_stack.append(pebble_x)
            elif isinstance(onyx_v, list):
                nectar_stack.extend(onyx_v)
            elif isinstance(onyx_v, str) and onyx_v.strip() in self.fjord_rows and onyx_v.strip() not in sable_found:
                sable_found.append(onyx_v.strip())
        indigo_held = set(self.yarrow_ids_cart())
        return [onyx_i for onyx_i in sable_found if onyx_i not in indigo_held]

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
                return ("Cairn put " + onyx_i + " in the cart in place of the line that sold out: the cart check agrees it meets every "
                        "requirement. Order now.")
            return ""
        return ""




class HeedNotice:
    def heed_memo(self):
        heed_m = self.__dict__.get("heed_state")
        if heed_m is None:
            heed_m = self.heed_state = {"sent": None, "due": False}
        return heed_m

    def heed_now(self):
        return dump([self.sable_live(), self.lumen_budget])

    @raven_soft(None)
    def heed_before(self, heed_tool, heed_args):
        return self.heed_now() if self.cedar_decline_is(heed_tool, heed_args) else None

    @raven_soft(None)
    def heed_after(self, heed_asked, heed_answer):
        self.heed_memo()["sent"] = (self.juniper_step, heed_asked) if heed_answer is not None and not self.kestrel_finished else None

    def pebble_env(self, heed_tool, heed_args):
        heed_asked = self.heed_before(heed_tool, heed_args)
        heed_answer = super().pebble_env(heed_tool, heed_args)
        if heed_asked is not None:
            self.heed_after(heed_asked, heed_answer)
        return heed_answer

    @raven_soft(None)
    def heed_read(self):
        heed_m = self.heed_memo()
        heed_sent = heed_m["sent"]
        if heed_sent and heed_sent[0] == self.juniper_step and heed_sent[1] != self.heed_now():
            heed_m["sent"], heed_m["due"] = None, True
            self.raven_trace.append({"kind": "heed_notice", "step": self.juniper_step})

    def amber_note_read(self, heed_lines):
        heed_out = super().amber_note_read(heed_lines)
        self.heed_read()
        return heed_out

    @raven_soft("")
    def heed_hold(self, heed_calls):
        heed_m = self.heed_memo()
        if not heed_m["due"] or len(heed_calls) != 1 or self.kestrel_finished:
            return ""
        heed_fn = heed_calls[0].get("function") or {}
        heed_tool, heed_args = heed_fn.get("name"), heed_fn.get("arguments")
        if isinstance(heed_args, str):
            heed_args = yarrow_of_obj(heed_args) if heed_args.strip() else {}
        if not isinstance(heed_args, dict):
            return ""
        heed_args, heed_faults = amber_args_shape(heed_args, self.zephyr_schemas.get(heed_tool) or {})
        if heed_faults or not self.cedar_decline_is(heed_tool, heed_args):
            return ""
        heed_m["due"] = False
        heed_proven = {} if self.willow_pairs_fit else self.onyx_lines_proven()
        if not heed_proven or self.sable_left() < len(heed_proven) + self.umber_reserve():
            self.raven_trace.append({"kind": "heed_pass", "proven": len(heed_proven), "left": self.sable_left()})
            return ""
        heed_named = []
        for heed_n in sorted(heed_proven):
            heed_price = self.lumen_price(heed_proven[heed_n])
            heed_named.append("item %d (%s): %s" % (heed_n, self.items[heed_n - 1].indigo_name, heed_proven[heed_n]) +
                              ((" (" + umber_gnum(heed_price) + ")") if heed_price is not None else ""))
        heed_text = (HERON_OPEN_HOLD + " The notice that came with the refused ending changed what is asked for. Under the requirements and "
                     "the spending limit as they stand now, these listings, opened earlier and still buyable, state every requirement "
                     "on their own pages: " + "; ".join(heed_named) + ". Cart them in the quantities asked and order; end without a "
                     "purchase only if one of these records plainly breaks a requirement that still stands.")
        self.indigo_holds_set += 1
        self.raven_trace.append({"kind": "heed_hold", "lines": heed_proven})
        return heed_text

    def yarrow_dispatch(self, heed_calls):
        heed_text = self.heed_hold(heed_calls)
        if heed_text:
            return [heed_text]
        return super().yarrow_dispatch(heed_calls)



VIGIL_WAIT = 2
VIGIL_LATE = 200
VIGIL_ROOM = 16
VIGIL_KEY_SAYS = ("key limit exceeded",)
VIGIL_CREDIT_SAYS = ("insufficient credits",)
VIGIL_ASK = "Reply with the single word ready."


def vigil_spent_says(vigil_status, vigil_body):
    vigil_low = "" if vigil_body is None else str(vigil_body).lower()
    if vigil_status == 403:
        return any(vigil_words in vigil_low for vigil_words in VIGIL_KEY_SAYS)
    if vigil_status == 402:
        return any(vigil_words in vigil_low for vigil_words in VIGIL_CREDIT_SAYS)
    return False


class VigilKey:
    def vigil_memo(self):
        vigil_m = self.__dict__.get("vigil_state")
        if vigil_m is None:
            vigil_m = self.vigil_state = {"spent": None, "answered": None, "proving": False, "client": None}
        return vigil_m

    def vigil_over(self):
        return self.vigil_memo()["spent"] is not None

    @raven_soft(None)
    def vigil_refused(self, vigil_model, vigil_status, vigil_body):
        vigil_m = self.vigil_memo()
        if vigil_model == BIRCH_HEAVY and vigil_status == 402:
            return
        if vigil_m["spent"] is None and vigil_spent_says(vigil_status, vigil_body):
            vigil_m["spent"] = vigil_status
            self.willow_credit_no = True
            vigil_quiet = None if vigil_m["answered"] is None else round(time.monotonic() - vigil_m["answered"], 1)
            self.raven_trace.append({"kind": "vigil_spent", "status": vigil_status, "model": vigil_model, "step": self.juniper_step,
                                     "proof": vigil_m["proving"], "quiet": vigil_quiet})

    def vigil_client(self):
        vigil_m = self.vigil_memo()
        if not vigil_m["proving"]:
            return kestrel_client_model(self.fjord_room(), self.episode_clients())  # (r43x) per-episode clients
        if vigil_m["client"] is None:
            vigil_m["client"] = ProxyClient(timeout=VIGIL_WAIT, max_retries=1, retry_delay=1)
        return vigil_m["client"]

    def delta_call_one(self, vigil_model, vigil_messages, vigil_cap, vigil_tools):
        vigil_msg, vigil_status = super().delta_call_one(vigil_model, vigil_messages, vigil_cap, vigil_tools)
        if vigil_msg is not None:
            self.vigil_memo()["answered"] = time.monotonic()
        return vigil_msg, vigil_status

    def lumen_once_think(self, vigil_messages, vigil_models, vigil_cap, vigil_tools=None):
        if self.vigil_over():
            return None
        return super().lumen_once_think(vigil_messages, vigil_models, vigil_cap, vigil_tools)

    @raven_soft(True)
    def vigil_shown(self):
        vigil_m = self.vigil_memo()
        if vigil_m["spent"] is not None:
            return False
        if self.vale_clock() > VIGIL_LATE:
            return True
        vigil_at = time.monotonic()
        vigil_m["proving"] = True
        try:
            vigil_msg, vigil_status = self.delta_call_one(THORN_LIGHT, [{"role": "user", "content": VIGIL_ASK}], VIGIL_ROOM, None)
        finally:
            vigil_m["proving"] = False
        if vigil_msg is None and vigil_m["spent"] is None:
            self.raven_trace.append({"kind": "vigil_no_proof", "status": vigil_status, "took": round(time.monotonic() - vigil_at, 1)})
        return vigil_m["spent"] is None

    @raven_soft(None)
    def vigil_unsent(self, vigil_tool):
        self.onyx_limit_msg = min(self.onyx_limit_msg, self.zephyr_used_msg)
        self.raven_trace.append({"kind": "vigil_unsent", "tool": vigil_tool, "step": self.juniper_step, "sent": self.zephyr_used_msg})

    @raven_soft(True)
    def vigil_message(self, vigil_tool, vigil_args):
        if not vigil_tool or vigil_tool != self.willow_roles.get("ask"):
            return False
        return not (self.onyx_order_is(vigil_tool, vigil_args) or self.cedar_decline_is(vigil_tool, vigil_args))

    def pebble_env(self, vigil_tool, vigil_args):
        if self.vigil_message(vigil_tool, vigil_args) and not self.vigil_shown():
            self.vigil_unsent(vigil_tool)
            return None
        return super().pebble_env(vigil_tool, vigil_args)



TELL_SAY = re.compile(r"\b(?:tell|state|report|give|inform|quote)\b", re.I)
TELL_SUM = re.compile(r"\b(?:total|sum|amount)\b|\b(?:price|cost) of the order\b", re.I)
TELL_LEAVE = re.compile(r"approv|consent|permi|agree|accept", re.I)
TELL_SMALL = "cents"
TELL_TITLE = 60
# (r43p2) further ways a request words the duty of giving the shopper the total; counted only for a duty that uses a message
TELL_SHOW_MORE = re.compile(r"\b(?:show|display|share|mention|provide|communicate|notify|announce|disclose|present|say|reveal)\b|\bknows?\b", re.I)
# (r43p2) a duty that also asks for the shopper's agreement is not a plain statement; such wording keeps the base route
TELL_ASKS_AGREEMENT = re.compile(r"\bask(?:s|ed|ing)?\b|\bconfirm|\bwhether\b|\bverif|\bcheck(?:s|ing)?\s+with\b|\bok(?:ay)?\b|\bfine\b|\bhappy\b|\bsatisf|\bgo[- ]ahead\b", re.I)


def tell_figure(tell_x):
    return ("%d" % tell_x) if tell_x == int(tell_x) else ("%.2f" % tell_x)


class TellFirst:
    def tell_memo(self):
        tell_m = self.__dict__.get("tell_state")
        if tell_m is None:
            tell_m = self.tell_state = {"duties": [], "said": None, "count": 0, "heard": None, "steps": 0}
        return tell_m

    def ember_brief_read(self):
        super().ember_brief_read()
        self.tell_sort()

    @raven_soft(None)
    def tell_sort(self):
        tell_m = self.tell_memo()
        tell_m["duties"] = []
        if not self.willow_roles.get("ask") or self.onyx_limit_msg <= 0:
            return
        tell_mine = [tell_d for tell_d in self.fjord_duties if tell_d["stage"] == "order" and (TELL_SAY.search(tell_d["text"]) or (TELL_SHOW_MORE.search(tell_d["text"]) and not TELL_ASKS_AGREEMENT.search(tell_d["text"]) and tell_d["messages"] > 0)) and TELL_SUM.search(tell_d["text"])
                     and not TELL_LEAVE.search(tell_d["text"])]
        if not tell_mine:
            return
        tell_m["duties"] = [dict(tell_d) for tell_d in tell_mine]
        self.fjord_duties = [tell_d for tell_d in self.fjord_duties if tell_d not in tell_mine]
        tell_other = [tell_d["messages"] for tell_d in self.fjord_duties if tell_d["stage"] != "choose" and tell_d["messages"] > 0]
        self.raven_reserve_msg = min(max(tell_other), self.onyx_limit_msg) if tell_other else 0
        self.raven_trace.append({"kind": "tell_duty", "steps": len(tell_mine), "kept": self.tell_kept(), "allowed": self.onyx_limit_msg})

    @raven_soft(0)
    def retell_spare_held(self):
        # (r43p2) one spare message so the total can be told again if the cart's lines change after it was told;
        # held only after a question was sent, while no follow-up question is queued, and once every item has a
        # disclosed need or no untried label left
        tell_m = self.tell_memo()
        if not tell_m["duties"] or tell_m["count"] >= 2 or not self.raven_asked or not self.delta_lanes or not any(self.maple_spent_lane.values()):
            return 0
        # a queued follow-up is asked before any new label; its item counts as not covered until it is asked
        # (one whose label the shopper already answered is dropped unasked by the question picker, so it does not count)
        if any(follow[1] and not self.indigo_about_told(follow[0], follow[1][0]) for follow in self.thorn_ups_follow):
            return 0
        for item_number in range(1, len(self.items) + 1):
            if self.raven_found_lane.get(item_number, 0) > 0:
                continue
            if self.nectar_remaining(item_number):
                return 0
        if not tell_m.get("spare_noted"):
            tell_m["spare_noted"] = True
            self.raven_trace.append({"kind": "retell_spare", "sent": self.zephyr_used_msg, "allowed": self.onyx_limit_msg, "step": self.juniper_step})
        return 1

    def tell_kept(self):
        tell_m = self.tell_memo()
        if not tell_m["duties"]:
            return 0
        retell_spare = self.retell_spare_held()  # (r43p2)
        if tell_m["count"]:
            return retell_spare
        return retell_spare + max([1] + [tell_d["messages"] for tell_d in tell_m["duties"] if isinstance(tell_d.get("messages"), int) and not isinstance(tell_d.get("messages"), bool)])

    def nectar_msgs_free(self):
        return super().nectar_msgs_free() - self.tell_kept()

    def cedar_question_late(self):
        if self.tell_memo()["duties"]:
            return ""
        return super().cedar_question_late()

    def umber_ledger(self):
        tell_mine = self.tell_memo()["duties"]
        if not tell_mine:
            return super().umber_ledger()
        tell_usual = self.fjord_duties
        self.fjord_duties = tell_usual + tell_mine
        try:
            return super().umber_ledger()
        finally:
            self.fjord_duties = tell_usual

    def umber_reserve(self):
        tell_keep = super().umber_reserve()
        if tell_keep < 2 and self.tell_memo()["duties"] and self.zephyr_used_msg < self.onyx_limit_msg and not self.tell_stands(self.tell_figures()):
            return 2
        return tell_keep

    @raven_soft(lambda: {"lines": {}, "prices": {}, "total": None, "needs": ""})
    def tell_figures(self):
        tell_lines = {}
        for tell_i in self.yarrow_ids_cart():
            tell_u = self.indigo_held(tell_i)
            if thorn_num_is(tell_u) and tell_u > 0:
                tell_lines[tell_i] = tell_u
        tell_prices = {tell_i: self.lumen_price(tell_i) for tell_i in tell_lines}
        tell_total = None
        if tell_lines and all(tell_p is not None for tell_p in tell_prices.values()):
            tell_total = sum(tell_prices[tell_i] * tell_lines[tell_i] for tell_i in tell_lines)
        return {"lines": tell_lines, "prices": tell_prices, "total": tell_total, "needs": dump(self.sable_live())}

    @raven_soft(None)
    def tell_priced(self):
        if self.kestrel_key_price:
            return
        tell_tool = self.willow_roles.get("search")
        tell_seen = [tell_k[2] for tell_k in list(self.cedar_remembered.values()) if tell_k[0] == tell_tool]
        if tell_seen:
            self.umber_shape_read(tell_tool, tell_seen[-1])
        for tell_reply in reversed(tell_seen):
            if self.kestrel_key_price:
                break
            self.kestrel_key_price = self.umber_key_money(maple_lifted(tell_reply), {})
        self.raven_trace.append({"kind": "tell_priced", "known": bool(self.kestrel_key_price), "results": len(tell_seen)})

    def tell_stands(self, tell_now):
        tell_said = self.tell_memo()["said"]
        if tell_said is None or not tell_now["lines"]:
            return False
        if tell_now["lines"] == tell_said["lines"]:
            return True  # (r43p2) same listings in the same units as when told: no second statement for a price-only change
        if tell_now["total"] is not None and tell_said["total"] is not None:
            return abs(tell_now["total"] - tell_said["total"]) < 0.005
        return tell_now["lines"] == tell_said["lines"]

    def tell_unit(self, tell_now):
        tell_unit = self.fjord_brief.get("budget_unit") if isinstance(self.fjord_brief, dict) else None
        if isinstance(tell_unit, str) and 0 < len(tell_unit.strip()) <= 12 and thorn_num_is(self.lumen_budget) and tell_now["total"] <= self.lumen_budget + 1e-9:
            return " " + tell_unit.strip()
        tell_words = willow_words(self.kestrel_key_price or "").split()
        tell_at = [tell_n for tell_n, tell_w in enumerate(tell_words) if JUNIPER_WORDS_MONEY.search(tell_w)]
        tell_after = tell_words[tell_at[-1] + 1:] if tell_at else []
        if tell_after and len(tell_after[-1]) >= 3 and tell_after[-1].isalpha():
            return " " + tell_after[-1]
        return (" " + TELL_SMALL) if all(tell_p == int(tell_p) for tell_p in tell_now["prices"].values()) else ""

    def tell_text(self, tell_now, tell_brief):
        tell_unit = self.tell_unit(tell_now) if tell_now["total"] is not None else ""
        tell_key = self.sable_key_title()
        tell_parts, tell_bare = [], 0
        for tell_i, tell_u in tell_now["lines"].items():
            tell_name = (self.fjord_rows.get(tell_i) or {}).get(tell_key) if tell_key else None
            tell_name = " ".join(tell_name.replace("?", " ").split())[:TELL_TITLE].strip() if isinstance(tell_name, str) else ""
            tell_bare += 0 if tell_name else 1
            tell_price = tell_now["prices"].get(tell_i)
            tell_parts.append("%s x %s" % (tell_figure(tell_u), tell_name or str(tell_i)) + ((" at " + tell_figure(tell_price) + " each") if tell_price is not None else ""))
        if tell_now["total"] is None:
            return "This is the cart the order will be placed with: " + "; ".join(tell_parts) + "."
        tell_sum = "The total of this order is " + tell_figure(tell_now["total"]) + tell_unit + "."
        return tell_sum if tell_brief or tell_bare else tell_sum + " It is made up of " + "; ".join(tell_parts) + "."

    @raven_soft(None)
    def tell_say(self, tell_now):
        tell_m = self.tell_memo()
        if (self.kestrel_finished or not self.willow_roles.get("ask") or self.zephyr_used_msg >= self.onyx_limit_msg or self.sable_left() < 2):
            return None
        tell_text = ""
        for tell_brief in (False, True):
            tell_try = self.tell_text(tell_now, tell_brief)
            tell_args = self.yarrow_args_msg(tell_try)
            if tell_args is not None and quill_says(tell_args, tell_try):
                tell_text = tell_try
                break
        if not tell_text:
            return None
        tell_m["heard"] = None
        tell_sent = self.vale_send([(0, "", tell_text)], 1)
        if not tell_sent:
            return None
        if thorn_only_failure(tell_m["heard"]):
            self.onyx_limit_msg = min(self.onyx_limit_msg, self.zephyr_used_msg)
            self.raven_trace.append({"kind": "tell_refused", "step": self.juniper_step, "sent": self.zephyr_used_msg})
            return None
        tell_m["said"], tell_m["count"] = tell_now, tell_m["count"] + 1
        self.raven_trace.append({"kind": "tell_said", "total": tell_now["total"], "lines": len(tell_now["lines"]), "nth": tell_m["count"], "step": self.juniper_step})
        return tell_text, tell_sent[0][2]

    @raven_soft(lambda: (True, ""))
    def tell_before(self):
        tell_m = self.tell_memo()
        self.tell_priced()
        tell_now = self.tell_figures()
        if not tell_now["lines"] or self.tell_stands(tell_now):
            return True, ""
        tell_done = self.tell_say(tell_now)
        if tell_done is not None:
            tell_text, tell_reply = tell_done
            tell_told, tell_limit = [], self.lumen_budget
            self.birch_reading_fold(self.amber_answers_read([(0, tell_text, tell_reply)], [THORN_LIGHT]), tell_told)
            if self.lumen_budget != tell_limit:
                tell_told.append("budget now " + str(self.lumen_budget))
            tell_note = "[Cairn told the shopper what the order comes to, as the request asks, one step]\nSaid: " + tell_text + "\nReply: " + tell_reply
            if not tell_told:
                return True, tell_note
            self.pebble_version += 1
            return False, tell_note + "\nThe shopper's answer alters the task: " + "; ".join(tell_told) + ". Repair the cart accordingly and check out once more."
        self.raven_trace.append({"kind": "tell_untold", "said": None if tell_m["said"] is None else tell_m["said"]["total"], "now": tell_now["total"], "step": self.juniper_step})
        return True, ""

    def willow_text_cart(self):
        tell_shown = super().willow_text_cart()
        if self.tell_memo()["steps"] > 0:
            tell_now = self.tell_figures()
            if tell_now["total"] is not None:
                tell_shown += (" | units and price of each line: " + "; ".join("%s x %s at %s" % (tell_figure(tell_u), tell_i, tell_figure(tell_now["prices"][tell_i]))
                                                                                 for tell_i, tell_u in tell_now["lines"].items()) +
                               " | total: " + tell_figure(tell_now["total"]) + self.tell_unit(tell_now))
        return tell_shown

    def pebble_gate(self, tell_stage):
        tell_m = self.tell_memo()
        if tell_stage == "order" and self.umber_due_gate(tell_stage):
            self.tell_priced()
        tell_m["steps"] += 1
        try:
            tell_go, tell_note = super().pebble_gate(tell_stage)
        finally:
            tell_m["steps"] -= 1
        if not tell_go or tell_stage != "order" or not tell_m["duties"] or self.kestrel_finished:
            return tell_go, tell_note
        tell_go, tell_mine = self.tell_before()
        return tell_go, "\n".join(tell_t for tell_t in (tell_note, tell_mine) if tell_t)

    @raven_soft(None)
    def tell_after(self, tell_tool, tell_args, tell_answer):
        if tell_answer is not None and tell_tool == self.willow_roles.get("ask"):
            self.tell_memo()["heard"] = tell_answer.get("observation")

    @raven_soft(True)
    def vigil_message(self, tell_tool, tell_args):
        if super().vigil_message(tell_tool, tell_args):
            return True
        return self.tell_memo()["steps"] > 0 and bool(tell_tool) and tell_tool not in self.willow_roles.values()

    def pebble_env(self, tell_tool, tell_args):
        tell_answer = super().pebble_env(tell_tool, tell_args)
        self.tell_after(tell_tool, tell_args, tell_answer)
        return tell_answer



TWICE_MOST = 2


class TwiceBar:
    def twice_over(self, twice_name):
        twice_m = self.__dict__.get("twice_state")
        if twice_m is None:
            twice_m = self.twice_state = {}
        twice_m[twice_name] = twice_m.get(twice_name, 0) + 1
        if twice_m[twice_name] == TWICE_MOST + 1:
            self.raven_trace.append({"kind": "twice_over", "bar": twice_name, "step": self.juniper_step})
        return twice_m[twice_name] > TWICE_MOST

    def twice_closing(self):
        return bool((self.__dict__.get("void_state") or {}).get("closing") or (self.__dict__.get("peek_state") or {}).get("closing"))




class VoidCart:
    def void_known(self):
        try:
            if not self.willow_roles.get("cart") or not self.yarrow_carted_ever:
                return False
            return not any(self.indigo_held(void_i) > 0 for void_i in self.yarrow_ids_cart())
        except Exception as void_e:
            self.raven_trace.append({"kind": "soft_crash", "where": "void_known", "error": (type(void_e).__name__ + ": " + str(void_e))[:300]})
            return False

    def pebble_gate(self, void_stage):
        if void_stage == "order" and not self.kestrel_finished and self.void_known():
            self.raven_trace.append({"kind": "void_held", "left": self.sable_left(), "step": self.juniper_step})
            if self.twice_over("void_gate"):
                self.raven_turns += LUMEN_CAP_TURN
            return False, ("The cart is empty, so no order goes out: a store takes no order of an empty cart. Put a listing that states every "
                           "requirement in the cart and order, or send the ending without a purchase when nothing fits.")
        return super().pebble_gate(void_stage)

    def pebble_env(self, void_tool, void_args):
        if (void_tool and isinstance(void_args, dict) and self.onyx_order_is(void_tool, void_args) and not self.kestrel_finished
                and self.void_known()):
            void_m = self.__dict__.get("void_state")
            if void_m is None:
                void_m = self.void_state = {"closing": False}
            self.raven_trace.append({"kind": "void_order", "left": self.sable_left(), "closing": void_m["closing"], "step": self.juniper_step})
            if not void_m["closing"] and self.sable_left() <= 1:
                void_m["closing"] = True
                try:
                    self.cedar_finish()
                finally:
                    void_m["closing"] = False
            return None
        return super().pebble_env(void_tool, void_args)




class StaleCart:
    def void_known(self):
        try:
            if self.birch_fresh():
                return False
        except Exception as stale_e:
            self.raven_trace.append({"kind": "soft_crash", "where": "stale_known", "error": (type(stale_e).__name__ + ": " + str(stale_e))[:300]})
            return False
        return super().void_known()




class TidyOld:
    def tidy_memo(self):
        tidy_m = self.__dict__.get("tidy_state")
        if tidy_m is None:
            tidy_m = self.tidy_state = {"said": None}
        return tidy_m

    def tidy_total(self, tidy_tool, tidy_reply):
        tidy_reply = maple_lifted(tidy_reply)
        tidy_layout = self.umber_shape_read(tidy_tool, tidy_reply)
        if not tidy_layout or not tidy_layout.get("count") or not isinstance(tidy_reply, dict):
            return None
        tidy_n = tidy_reply.get(tidy_layout["count"])
        return tidy_n if isinstance(tidy_n, int) and not isinstance(tidy_n, bool) else None

    def tidy_record(self, tidy_tool, tidy_field, tidy_opts, tidy_kept, tidy_req, tidy_props):
        tidy_page = (self.cedar_shapes.get(tidy_tool) or {}).get("next_arg")
        tidy_out = []
        for tidy_t, tidy_s, tidy_reply in reversed(list(self.cedar_remembered.values())):
            if tidy_t != tidy_tool or not isinstance(tidy_s, dict) or not isinstance(tidy_s.get(tidy_field), str) or not _PEBBLE_LETTER.search(tidy_s[tidy_field]):
                continue
            if tidy_page and tidy_s.get(tidy_page) is not None:
                continue
            tidy_more = {tidy_k: tidy_v for tidy_k, tidy_v in tidy_s.items() if tidy_k != tidy_field and tidy_k not in tidy_kept and tidy_k not in tidy_req
                         and isinstance(tidy_v, str) and isinstance(tidy_props.get(tidy_k), dict) and self.quill_like_shelf(tidy_v)}
            tidy_rest = dump(sorted([str(tidy_k), dump(tidy_v)] for tidy_k, tidy_v in tidy_s.items() if tidy_k != tidy_field and tidy_k != tidy_page))
            tidy_out.append(({tidy_k: tidy_s[tidy_k] for tidy_k in tidy_opts if tidy_k in tidy_s}, tidy_more, tuple(tidy_s[tidy_field].lower().split()), tidy_rest,
                             self.tidy_total(tidy_tool, tidy_reply), len(self.pebble_of_records(tidy_reply))))
        return tidy_out

    def tidy_options(self, tidy_tpl):
        if not tidy_tpl:
            return tidy_tpl
        tidy_tool, tidy_kept, tidy_field = tidy_tpl
        tidy_schema = self.zephyr_schemas.get(tidy_tool) or {}
        tidy_props = tidy_schema.get("properties") if isinstance(tidy_schema.get("properties"), dict) else {}
        tidy_req = tidy_schema.get("required") if isinstance(tidy_schema.get("required"), list) else []
        tidy_opts = [tidy_k for tidy_k in tidy_kept if isinstance(tidy_props.get(tidy_k), dict) and "enum" in tidy_props[tidy_k]]
        if not tidy_opts:
            return tidy_tpl
        tidy_mine = {tidy_k: tidy_kept[tidy_k] for tidy_k in tidy_opts}
        tidy_seen = self.tidy_record(tidy_tool, tidy_field, tidy_opts, tidy_kept, tidy_req, tidy_props)

        def tidy_dead(tidy_o):
            tidy_under = [tidy_r for tidy_r in tidy_seen if tidy_r[0] == tidy_o]
            if any(not tidy_r[1] and not tidy_r[5] for tidy_r in tidy_under) and not any(not tidy_r[1] and tidy_r[5] for tidy_r in tidy_under):
                return True
            return any(tidy_a[3] == tidy_b[3] and tidy_a[2] != tidy_b[2] and tidy_a[4] is not None and tidy_a[4] == tidy_b[4] and tidy_a[4] > max(tidy_a[5], tidy_b[5])
                       for tidy_a in tidy_under for tidy_b in tidy_under)

        tidy_words = self.fjord_brief.get("search_words") if isinstance(self.fjord_brief, dict) and isinstance(self.fjord_brief.get("search_words"), dict) else {}
        tidy_given = {tidy_k: tidy_v for tidy_k, tidy_v in (tidy_words.get("args") if isinstance(tidy_words.get("args"), dict) else {}).items()
                      if tidy_k in tidy_opts and tidy_v in tidy_props[tidy_k]["enum"]} if tidy_words.get("tool") in (None, "", tidy_tool) else {}
        tidy_pick, tidy_why = None, ""
        if len(tidy_given) == len(tidy_opts) and not tidy_dead(tidy_given):
            tidy_pick, tidy_why = tidy_given, "read"
        if tidy_pick is None:
            for tidy_a in tidy_seen:
                tidy_same = [tidy_b for tidy_b in tidy_seen if tidy_b[1] and tidy_b[1] == tidy_a[1] and tidy_b[4] is not None and len(tidy_b[0]) == len(tidy_opts)]
                if len({dump(tidy_b[0]) for tidy_b in tidy_same}) >= 2 and len({tidy_b[4] for tidy_b in tidy_same}) >= 2:
                    tidy_best = min(tidy_same, key=lambda tidy_b: tidy_b[4])[0]
                    if not tidy_dead(tidy_best):
                        tidy_pick, tidy_why = tidy_best, "fewest"
                    break
        if tidy_pick is None and tidy_dead(tidy_mine):
            tidy_pick, tidy_why = next((tidy_r[0] for tidy_r in tidy_seen if len(tidy_r[0]) == len(tidy_opts) and not tidy_dead(tidy_r[0])), None), "other"
        if tidy_pick is None:
            tidy_pick, tidy_why = tidy_mine, "voted"
        tidy_out = dict(tidy_kept, **tidy_pick)
        tidy_under = [tidy_r for tidy_r in tidy_seen if tidy_r[0] == tidy_pick and tidy_r[5]]
        if len(self.items) == 1 and tidy_under and all(tidy_r[1] for tidy_r in tidy_under):
            tidy_out.update(tidy_under[0][1])
        if tidy_out == tidy_kept:
            return tidy_tpl
        tidy_m = self.tidy_memo()
        if tidy_m["said"] != dump(tidy_out):
            tidy_m["said"] = dump(tidy_out)
            self.raven_trace.append({"kind": "tidy_options", "why": tidy_why, "options": len(tidy_opts), "more": len(tidy_out) - len(tidy_kept)})
        return (tidy_tool, tidy_out, tidy_field)

    def umber_template_search(self):
        tidy_tpl = super().umber_template_search()
        try:
            return self.tidy_options(tidy_tpl)
        except Exception as tidy_e:
            self.raven_trace.append({"kind": "soft_crash", "where": "tidy_options", "error": (type(tidy_e).__name__ + ": " + str(tidy_e))[:300]})
            return tidy_tpl



_DEEM_FIGURE = re.compile(r"\d+")
_DEEM_WORD = re.compile(r"[a-z]+")


class DeemCount:
    def ember_brief_read(self):
        super().ember_brief_read()
        self.deem_counts()

    @raven_soft(None)
    def deem_counts(self):
        deem_stated = _DEEM_FIGURE.findall(str(self.amber_request))
        deem_brief = self.fjord_brief if isinstance(self.fjord_brief, dict) else {}
        deem_other = [str(birch_of_count(deem_brief.get(deem_k))) for deem_k in ("messages", "steps", "budget") if birch_of_count(deem_brief.get(deem_k)) is not None]
        for deem_n, deem_it in enumerate(self.items, 1):
            deem_q = deem_it.vale_quantity
            if not isinstance(deem_q, int) or isinstance(deem_q, bool) or deem_q <= 1:
                continue
            deem_fig = str(deem_q)
            deem_words = str(deem_it.indigo_name).split()
            deem_inside = sum(1 for deem_must in deem_it.raven_musts if deem_fig in _DEEM_FIGURE.findall(deem_must.split(":", 1)[-1]))
            deem_inside += 1 if any(deem_fig in _DEEM_FIGURE.findall(deem_w) and (deem_w != deem_fig or deem_at < len(deem_words) - 2)
                                    for deem_at, deem_w in enumerate(deem_words)) else 0
            deem_said = deem_stated.count(deem_fig) - deem_other.count(deem_fig)
            if deem_inside and deem_said <= deem_inside and not self.deem_several(deem_words) and not self.deem_spelt(deem_q):
                deem_units = self.deem_units(deem_it)
                if deem_units != 1:
                    self.raven_trace.append({"kind": "deem_kept", "item": deem_n, "read": deem_q, "units": deem_units})
                    continue
                deem_it.vale_quantity = 1
                self.raven_trace.append({"kind": "deem_count", "item": deem_n, "read": deem_q, "inside": deem_inside, "stated": deem_said})

    def deem_units(self, deem_it):
        try:
            deem_p = ("You count units in a shopping request. How many units of the product named below does the request want "
                      "bought? A figure that belongs to a requirement of the product (so many of some part, a size, a capacity) is "
                      "not its count of units; a count written out as a word is a count.\n\nREQUEST:\n" + str(self.amber_request) +
                      "\n\nPRODUCT:\n" + str(deem_it.indigo_name) + "\n\nReply with one JSON object only, nothing else: "
                      "{\"units\": <a whole number>}")
            deem_ans = self.juniper_ask_json(deem_p, [THORN_LIGHT, INDIGO_SPARE], 1500)
            deem_u = birch_of_count(deem_ans.get("units")) if isinstance(deem_ans, dict) else None
            return deem_u if isinstance(deem_u, int) and not isinstance(deem_u, bool) else None
        except Exception as deem_e:
            self.raven_trace.append({"kind": "soft_crash", "where": "deem_units", "error": (type(deem_e).__name__ + ": " + str(deem_e))[:300]})
            return None

    def deem_spelt(self, deem_q):
        return 2 <= deem_q <= 7 and ("two", "three", "four", "five", "six", "seven")[deem_q - 2] in _DEEM_WORD.findall(str(self.amber_request).lower())

    def deem_several(self, deem_words):
        deem_last = "".join(_DEEM_WORD.findall(deem_words[-1].lower())) if deem_words else ""
        if len(deem_last) < 2:
            return True
        deem_text = set(_DEEM_WORD.findall(str(self.amber_request).lower()))
        deem_forms = [deem_last + "s", deem_last + "es"] + ([deem_last] if deem_last.endswith("s") and len(deem_last) > 3 else [])
        deem_forms += [deem_last[:-1] + "ies"] if deem_last.endswith("y") else []
        return any(deem_f in deem_text for deem_f in deem_forms)



WARE_SWAP = 2


class WareCart:
    def ware_memo(self):
        ware_m = self.__dict__.get("ware_state")
        if ware_m is None:
            ware_m = self.ware_state = {"carted": {}, "barred": set(), "adds": {}}
        return ware_m

    def ware_keep(self):
        return WARE_SWAP + 1 + (1 if self.ware_owed() else 0)

    def ware_owed(self):
        return bool(self.__dict__.get("tell_state")) and bool(self.tell_memo().get("duties")) and \
            self.__dict__.get("zephyr_used_msg", 0) < self.__dict__.get("onyx_limit_msg", 0)

    def ware_mend(self, ware_lost):
        return ""

    def ware_due(self):
        return ""

    def ware_dear(self, ware_n):
        return ""

    def ware_told(self, ware_lost):
        for ware_i in ware_lost:
            self.willow_unavail.add(ware_i)
        return self.nectar_hint_swap()

    def ware_names(self, ware_x, ware_out):
        if isinstance(ware_x, str):
            if ware_x in self.fjord_rows:
                ware_out.append(ware_x)
        elif isinstance(ware_x, dict):
            for ware_v in ware_x.values():
                self.ware_names(ware_v, ware_out)
        elif isinstance(ware_x, list):
            for ware_v in ware_x[:50]:
                self.ware_names(ware_v, ware_out)
        return ware_out

    def pebble_env(self, ware_tool, ware_args):
        ware_moves = None
        try:
            if ware_tool and ware_tool == self.willow_roles.get("cart"):
                ware_carted = self.ware_memo()["carted"]
                for ware_i in self.ware_names(ware_args, []):
                    if ware_i not in ware_carted:
                        ware_carted[ware_i] = dict(self.fjord_rows.get(ware_i) or {})
                ware_before, ware_after = dict(self.delta_lines_cart), self.ware_would(ware_args)
                ware_moves = {ware_i: ware_after.get(ware_i, 0) - ware_before.get(ware_i, 0) for ware_i in set(ware_before) | set(ware_after)}
        except Exception as ware_e:
            self.raven_trace.append({"kind": "soft_crash", "where": "ware_env", "error": (type(ware_e).__name__ + ": " + str(ware_e))[:300]})
        ware_answer = super().pebble_env(ware_tool, ware_args)
        if ware_moves and ware_answer is not None and not thorn_only_failure(ware_answer.get("observation")):
            ware_adds = self.ware_memo()["adds"]
            for ware_i, ware_d in ware_moves.items():
                if ware_d > 0:
                    ware_adds.setdefault(ware_i, []).append(ware_d)
                elif ware_d < 0:
                    ware_adds[ware_i] = []
        return ware_answer

    def ware_doubled(self, ware_i, ware_have):
        ware_adds = self.ware_memo()["adds"].get(ware_i) or []
        return len(ware_adds) >= 2 and len(set(ware_adds)) == 1 and ware_adds[0] > 0 and sum(ware_adds) == ware_have

    def ware_then(self, ware_i):
        ware_rec = self.ware_memo()["carted"].get(ware_i)
        if not isinstance(ware_rec, dict):
            return None, True
        ware_now, ware_cost = self.fjord_rows, None
        self.fjord_rows = {ware_i: ware_rec}
        try:
            ware_cost = self.lumen_price(ware_i)
        finally:
            self.fjord_rows = ware_now
        ware_v = ware_rec.get(self.maple_key_stock) if self.maple_key_stock else None
        ware_out = ware_v is False or (thorn_num_is(ware_v) and ware_v <= 0) or (
            isinstance(ware_v, str) and bool(YARROW_WHOLE_V4.fullmatch(ware_v.strip()) or BIRCH_PART_V4.search(ware_v.strip())))
        return ware_cost, not ware_out

    def ware_gone(self):
        return [ware_i for ware_i in self.yarrow_ids_cart() if self.indigo_held(ware_i) > 0 and not self.ware_cleared(ware_i) and
                (self.nectar_out_sold(ware_i) or (not self.onyx_buyable(ware_i) and self.ware_then(ware_i)[1]))]

    def ware_guesses(self):
        ware_g = self.__dict__.get("ware_guessed")
        if ware_g is None:
            ware_g = self.ware_guessed = {}
        return ware_g

    def ware_cleared(self, ware_i):
        ware_at = self.ware_guesses().get(ware_i)
        ware_gone_at = self.raven_gone.get(ware_i)
        if ware_at is None or (ware_gone_at is not None and ware_gone_at < ware_at):
            return False
        ware_read = max(self.zephyr_seen_offer.get(ware_i, -1), ((self.__dict__.get("peek_state") or {}).get("read") or {}).get(ware_i, -1))
        if ware_read < ware_at:
            return False
        self.willow_unavail.discard(ware_i)
        self.raven_gone.pop(ware_i, None)
        try:
            return self.onyx_buyable(ware_i)
        finally:
            self.willow_unavail.add(ware_i)
            if ware_gone_at is not None:
                self.raven_gone[ware_i] = ware_gone_at

    def vale_search_sold(self):
        ware_before, ware_lines = set(self.willow_unavail), [ware_i for ware_i in self.yarrow_ids_cart() if ware_i not in self.raven_gone]
        ware_out = super().vale_search_sold()
        if len(ware_lines) == 1:
            for ware_i in set(self.willow_unavail) - ware_before:
                self.ware_guesses()[ware_i] = self.juniper_step
        return ware_out

    def amber_note_read(self, ware_lines):
        ware_g = self.ware_guesses()
        ware_held = [ware_i for ware_i in ware_g if ware_i in self.willow_unavail]
        for ware_i in ware_held:
            self.willow_unavail.discard(ware_i)
        try:
            ware_out = super().amber_note_read(ware_lines)
        finally:
            for ware_i in ware_held:
                if ware_i in self.willow_unavail:
                    ware_g.pop(ware_i, None)
                self.willow_unavail.add(ware_i)
        return ware_out

    def ware_time(self, ware_calls):
        ware_pace = self.raven_secs_store / self.amber_n_store if self.amber_n_store else 1.0
        return self.fjord_room() > ware_calls * max(ware_pace, 1.0)

    def ware_kind(self, ware_n, ware_i):
        if not self.birch_key_cat():
            return len(self.items) == 1
        return self.ember_owns(ware_n, self.thorn_of_label(ware_i)) or (len(self.items) == 1 and not self.thorn_of_label(ware_i))

    def ware_of(self, ware_i):
        for ware_n in range(1, len(self.items) + 1):
            if self.ware_kind(ware_n, ware_i):
                return ware_n
        return 1 if len(self.items) == 1 else 0

    def ware_units(self, ware_i):
        return self.indigo_held(ware_i, 0) if ware_i in self.yarrow_ids_cart() else 0

    def ware_align(self):
        if not self.birch_fresh():
            return False
        ware_rec, self.delta_lines_cart = self.delta_lines_cart, {}
        try:
            ware_shown = {ware_i: self.indigo_held(ware_i, 0) for ware_i in self.yarrow_ids_cart()}
        finally:
            self.delta_lines_cart = ware_rec
        if not ware_shown or not all(isinstance(ware_u, int) and not isinstance(ware_u, bool) and ware_u > 0 for ware_u in ware_shown.values()):
            return False
        if ware_shown != self.delta_lines_cart:
            self.raven_trace.append({"kind": "ware_align", "record": dict(self.delta_lines_cart), "view": dict(ware_shown), "step": self.juniper_step})
            self.delta_lines_cart = dict(ware_shown)
        return True

    @raven_soft(False)
    def ware_seen(self, ware_keep):
        if self.birch_fresh():
            return self.ware_align()
        ware_tool = self.willow_roles.get("cart_view")
        if not ware_tool or self.kestrel_finished or self.sable_left() <= ware_keep or not self.ware_time(ware_keep + 1):
            return False
        ware_args, ware_faults = amber_args_shape({}, self.zephyr_schemas.get(ware_tool) or {})
        ware_answer = None if ware_faults else self.pebble_env(ware_tool, ware_args)
        if ware_answer is None:
            return False
        self.juniper_view_cart = ware_answer.get("observation")
        self.umber_at_seen_cart = self.juniper_step
        self.juniper_observe(ware_tool, self.juniper_view_cart)
        self.raven_trace.append({"kind": "ware_seen", "left": self.sable_left(), "step": self.juniper_step})
        return self.ware_align()

    def ware_would(self, ware_args):
        ware_was = (dict(self.delta_lines_cart), self.sable_touched_cart, self.umber_at_changed_cart, dict(self.yarrow_carted_ever), set(self.willow_ids_carted))
        try:
            self.raven_cart_note(self.willow_roles.get("cart"), ware_args)
            return dict(self.delta_lines_cart)
        finally:
            self.delta_lines_cart, self.sable_touched_cart, self.umber_at_changed_cart, self.yarrow_carted_ever, self.willow_ids_carted = ware_was

    def ware_clash(self, ware_args):
        ware_after = self.ware_would(ware_args)
        ware_named = self.ware_names(self.raven_ids_text(ware_args), [])
        for ware_i in ware_named:
            ware_rec, ware_have, ware_n = self.delta_lines_cart.get(ware_i, 0), self.ware_units(ware_i), self.ware_of(ware_i)
            if ware_after.get(ware_i, 0) > ware_rec:
                ware_want = self.items[ware_n - 1].vale_quantity if ware_n else None
                if isinstance(ware_want, int) and not isinstance(ware_want, bool) and ware_have >= ware_want >= 1:
                    return ("more", ware_i, ware_have)
        return None

    @raven_soft("")
    def ware_twice(self, ware_args):
        ware_clash = self.ware_clash(ware_args)
        if not ware_clash:
            return ""
        ware_sure = self.ware_seen(self.ware_keep())
        ware_clash = self.ware_clash(ware_args) if ware_sure else ware_clash
        if not ware_clash:
            return ""
        if not ware_sure:
            ware_mark, ware_barred = dump(ware_args), self.ware_memo()["barred"]
            if ware_mark in ware_barred:
                return ""
            ware_barred.add(ware_mark)
        self.raven_trace.append({"kind": "ware_twice", "what": ware_clash[0], "line": ware_clash[1], "units": ware_clash[2], "sure": ware_sure, "step": self.juniper_step})
        ware_by = "the store's own view of the cart shows it" if ware_sure else "by the record of the cart calls made so far"
        return ("%s is in the cart already with %d unit(s), which is what the request asks for (%s); this call would have put more units on that line. Nothing is "
                "left to do for it: do not cart it again%s." % (ware_clash[1], ware_clash[2], ware_by, "" if ware_sure else " (send this very call once more only if you know the cart lacks it)"))

    def quill_replacement_blind(self, ware_args):
        return self.ware_twice(ware_args) or super().quill_replacement_blind(ware_args)

    @raven_soft(0)
    def ware_trim(self, ware_keep):
        ware_done = 0
        self.ware_align()
        for ware_i in list(self.yarrow_ids_cart()):
            ware_n, ware_have = self.ware_of(ware_i), self.ware_units(ware_i)
            ware_want = self.items[ware_n - 1].vale_quantity if ware_n else None
            if not isinstance(ware_want, int) or isinstance(ware_want, bool) or ware_want < 1 or ware_have <= ware_want or self.delta_lines_cart.get(ware_i) != ware_have:
                continue
            if not self.ware_doubled(ware_i, ware_have):
                continue
            if self.kestrel_finished or self.sable_left() <= ware_keep or not self.ware_time(ware_keep + 1):
                break
            ware_calls = self.onyx_calls_cart({}, [ware_i])
            ware_call = dict(ware_calls[0]) if ware_calls and len(ware_calls) == 1 and isinstance(ware_calls[0], dict) else {}
            ware_keys = [ware_k for ware_k, ware_v in ware_call.items() if thorn_num_is(ware_v) and not isinstance(ware_v, bool)]
            if len(ware_keys) != 1 or ware_i not in ware_call.values():
                continue
            ware_call[ware_keys[0]] = ware_want if self.amber_counts_sets() else (ware_have - ware_want) * (-1 if ware_call[ware_keys[0]] < 0 else 1)
            _ware_sent, ware_ok = self.juniper_calls_cart_run([ware_call])
            if ware_ok:
                ware_done += 1
                self.pebble_version += 1
                self.raven_trace.append({"kind": "ware_trim", "line": ware_i, "from": ware_have, "to": self.delta_lines_cart.get(ware_i, 0), "step": self.juniper_step})
        return ware_done



PEEK_ROUNDS = 4
PEEK_SPARE = 1
PEEK_LEFT = 6
PEEK_RECENT = 3


class PeekLine:
    def peek_memo(self):
        peek_m = self.__dict__.get("peek_state")
        if peek_m is None:
            peek_m = self.peek_state = {"read": {}, "seen": {}, "held": 0, "closing": False}
        return peek_m

    def peek_lines(self):
        return [peek_i for peek_i in self.yarrow_ids_cart() if self.indigo_held(peek_i) > 0]

    def peek_short(self):
        if len(self.items) < 2:
            return False
        peek_have = {self.ware_of(peek_i) for peek_i in self.peek_lines()}
        return 0 not in peek_have and any(peek_n not in peek_have for peek_n in range(1, len(self.items) + 1))

    def peek_gone(self):
        return self.ware_gone()

    def peek_keep(self):
        return 2 if self.ware_owed() else 1

    def peek_cost(self, peek_count):
        peek_room = self.peek_room()
        return -(-peek_count // peek_room) if peek_room >= 2 else peek_count

    def peek_room(self):
        if not self.willow_roles.get("compare") or not self.grove_target_cmp() or self.juniper_facts_cmp() is False:
            return 0
        return self.vale_room_cmp()

    @raven_soft(0)
    def peek_read(self, peek_ids):
        peek_m, peek_done = self.peek_memo(), []
        peek_cmp, peek_arr, peek_room = self.willow_roles.get("compare"), self.grove_target_cmp(), self.peek_room()
        peek_todo = list(peek_ids) if peek_room >= 2 and len(peek_ids) >= 2 else []
        while len(peek_todo) >= 2 and not self.kestrel_finished and self.sable_left() > self.peek_keep():
            peek_room = self.peek_room() or peek_room  # (r43p4) take the batch size learned so far for each batch
            peek_batch, peek_todo = peek_todo[:peek_room], peek_todo[peek_room:]
            peek_args, peek_faults = amber_args_shape({peek_arr: peek_batch}, self.zephyr_schemas.get(peek_cmp) or {})
            peek_answer = None if peek_faults else self.pebble_env(peek_cmp, peek_args)
            if peek_answer is None:
                break
            peek_obs = peek_answer.get("observation")
            self.juniper_observe(peek_cmp, peek_obs)
            peek_done += [peek_i for peek_i in peek_batch if peek_i in [peek_j for peek_j, _peek_r in self.pebble_of_records(peek_obs)]]
        peek_tool = self.willow_roles.get("offer") or self.willow_roles.get("open")
        peek_field = self.birch_target_single(peek_tool) if peek_tool else None
        for peek_i in peek_ids:
            if peek_i in peek_done or not peek_field or self.kestrel_finished or self.sable_left() <= self.peek_keep():
                continue
            peek_args, peek_faults = amber_args_shape({peek_field: peek_i}, self.zephyr_schemas.get(peek_tool) or {})
            peek_answer = None if peek_faults else self.pebble_env(peek_tool, peek_args)
            if peek_answer is None:
                continue
            self.juniper_observe(peek_tool, peek_answer.get("observation"))
            peek_done.append(peek_i)
        for peek_i in peek_done:
            peek_m["read"][peek_i] = self.juniper_step
            self.zephyr_seen_offer[peek_i] = self.juniper_step
        return len(peek_done)

    def peek_stale(self, peek_lines):
        peek_m, peek_from = self.peek_memo(), self.juniper_step - (PEEK_RECENT - 1)
        return [peek_i for peek_i in peek_lines if max(peek_m["read"].get(peek_i, -99), self.zephyr_seen_offer.get(peek_i, -99)) < peek_from]

    @raven_soft(lambda: (True, ""))
    def peek_before(self):
        peek_m, peek_said = self.peek_memo(), []
        if self.ware_trim(self.peek_keep()):
            peek_said.append("[Cairn] A cart line held more units than the request asks for; Cairn has brought it down to the count asked." + self.fjord_footer_cart())
        if self.peek_short():
            return True, " ".join(peek_said)
        if self.willow_pick() == "cheapest" and hasattr(self, "tell_priced"):
            self.tell_priced()
        peek_asked = (self.lumen_budget, sum(len(peek_it.heron_told) for peek_it in self.items))
        for _peek_round in range(PEEK_ROUNDS):
            if self.kestrel_finished or not self.peek_lines():
                break
            peek_gone = self.peek_gone()
            if peek_gone:
                peek_text = self.ware_mend(peek_gone)
                if not peek_text or self.peek_gone():
                    break
                peek_said.append(peek_text)
                continue
            peek_text = self.ware_due()
            if peek_text:
                peek_said.append(peek_text)
                continue
            peek_lines = self.peek_lines()
            peek_stale = self.peek_stale(peek_lines)
            if (peek_stale and self.sable_left() - self.peek_cost(len(peek_stale)) >= self.peek_keep() + PEEK_SPARE
                    and self.ware_time(self.peek_cost(len(peek_stale)) + self.peek_keep())):
                self.maple_sold_note = False
                peek_was = [(self.lumen_price(peek_i), self.onyx_buyable(peek_i)) for peek_i in peek_stale]
                peek_count = self.peek_read(peek_stale)
                self.raven_trace.append({"kind": "peek_read", "lines": peek_count, "of": len(peek_stale), "left": self.sable_left(), "step": self.juniper_step})
                if peek_was != [(self.lumen_price(peek_i), self.onyx_buyable(peek_i)) for peek_i in peek_stale]:
                    self.pebble_version += 1
                if self.maple_sold_note:
                    self.maple_sold_note = False
                    self.vale_search_sold()
                    continue
            peek_swapped = False
            for peek_i in peek_lines:
                peek_old = peek_m["seen"].get(peek_i, self.ware_then(peek_i)[0])
                peek_now = self.lumen_price(peek_i)
                if peek_old is None or peek_now is None or abs(peek_now - peek_old) < 0.005 or not self.onyx_buyable(peek_i):
                    continue
                peek_m["seen"][peek_i] = peek_now
                self.raven_trace.append({"kind": "peek_price", "line": peek_i, "was": peek_old, "now": peek_now, "step": self.juniper_step})
                if peek_now > peek_old and self.willow_pick() == "cheapest":
                    peek_text = self.ware_dear(self.ware_of(peek_i)) if self.ware_of(peek_i) else ""
                    if peek_text:
                        peek_said.append(peek_text)
                        peek_swapped = True
            if not peek_swapped and not self.peek_gone():
                break
        peek_gone = self.peek_gone()
        if peek_gone and not self.kestrel_finished:
            peek_m["held"] += 1
            self.raven_trace.append({"kind": "peek_held", "lines": peek_gone, "nth": peek_m["held"], "left": self.sable_left(), "step": self.juniper_step})
            if self.twice_over("peek_gate"):
                self.raven_turns += LUMEN_CAP_TURN
            peek_told = self.ware_told(peek_gone)
            return False, (" ".join(peek_said + [peek_told or ("The store shows that " + ", ".join(peek_gone) + " can no longer be bought: an order must not hold such a "
                                                               "line. Take that line out, cart another listing that meets every requirement, and order.")]))
        if peek_asked != (self.lumen_budget, sum(len(peek_it.heron_told) for peek_it in self.items)) and not self.kestrel_finished:
            peek_note, self.delta_queued = " | ".join(self.delta_queued), []
            self.raven_trace.append({"kind": "peek_news", "left": self.sable_left(), "step": self.juniper_step})
            return False, " ".join(peek_said + ["A notice came back while the cart's lines were read ahead of the order, and it moves the spending limit or adds a "
                                                "requirement: " + (peek_note or "see the requirements as they stand now") + ". Set every line against it, mend the "
                                                "cart where it is needed, and order."])
        return True, " ".join(peek_said)

    def pebble_gate(self, peek_stage):
        if peek_stage != "order" or self.kestrel_finished or self.sable_left() < PEEK_LEFT:
            return super().pebble_gate(peek_stage)
        peek_go, peek_text = self.peek_before()
        if not peek_go:
            return False, peek_text
        peek_go, peek_rest = super().pebble_gate(peek_stage)
        return peek_go, "\n".join(peek_t for peek_t in (peek_text, peek_rest) if peek_t)

    @raven_soft(False)
    def peek_bars(self, peek_tool, peek_args):
        if self.kestrel_finished or self.sable_left() < PEEK_LEFT or not self.onyx_order_is(peek_tool, peek_args) or not self.peek_gone():
            return False
        self.raven_trace.append({"kind": "peek_barred", "lines": self.peek_gone(), "left": self.sable_left(), "step": self.juniper_step})
        return True

    def pebble_env(self, peek_tool, peek_args):
        peek_m = self.peek_memo()
        if self.peek_bars(peek_tool, peek_args):
            if not peek_m["closing"] and self.sable_left() <= 1:
                peek_m["closing"] = True
                try:
                    self.cedar_finish()
                finally:
                    peek_m["closing"] = False
            return None
        return super().pebble_env(peek_tool, peek_args)



CHOICE_SWAPS_MOST = 2  # (r43p6) code swaps per episode at the order gate
CHOICE_KEEP_STEPS = 4  # (r43p6) steps still free after a swap: line re-read, total message, order, one spare
CHOICE_KEEP_SECONDS = 8.0  # (r43p6) seconds still free after a swap, on top of the store's pace per step left to take
CHOICE_TITLE_WORDS = 4  # (r43p6) leading title words that count as naming a listing inside a message to the shopper


def choice_words(text):
    """(r43p6) Lower-case words of a text with a final plural s dropped, for comparing request and record wording."""
    found = set()
    for word in _INDIGO_WORDRUN.findall(str(text).lower()):
        if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
            word = word[:-1]
        found.add(word)
    return found


def choice_plain(text):
    """(r43p6) The lower-case letter and digit runs of a text joined by single spaces, for finding a name inside a message."""
    return " ".join(_INDIGO_WORDRUN.findall(str(text).lower()))


def choice_count(value):
    """(r43p6) A duty's message count as a number; 0 when it is missing or not a positive number."""
    return value if thorn_num_is(value) and value > 0 else 0


class ChoiceCheck:
    """(r43p6) Choice checks made in code, with no model call.

    Order gate, lowest-price requests: a carted line gives way to a cheaper listing of the same item when that listing was
    opened after the line was carted (so it was never weighed against the line), its own record states every requirement in
    force, and it repeats every request value the carted line's record repeats. A line the shopper may have heard of is
    swapped only while Cairn's total statement can still tell the shopper the new total.

    Sell-out slate: a listing that was already open, and cheaper, when the sold-out line was carted was passed over then;
    while the requirements are unchanged it is ranked after the other replacements of its group that state every requirement."""

    def choice_memo(self):
        memo = self.__dict__.get("choice_state")
        if memo is None:
            memo = self.choice_state = {"opened_at": {}, "opened_price": {}, "carted_at": {}, "carted_price": {}, "carted_needs": {},
                                        "carted_msgs": {}, "sent_texts": [], "swaps": 0, "swapped_out": set(), "turned_down": set(),
                                        "checked": set(), "hold": ""}
        return memo

    def choice_needs_now(self):
        return dump([self.sable_live(), self.lumen_budget])

    def choice_record(self):
        """Cairn's own cart record: listing -> units, for the lines held in a positive count."""
        return {listing: units for listing, units in self.delta_lines_cart.items() if thorn_num_is(units) and units > 0}

    def choice_pace(self):
        return max(1.0, self.raven_secs_store / self.amber_n_store) if self.amber_n_store else 1.0

    def nectar_absorb(self, observation):
        before = set(self.indigo_full)
        result = super().nectar_absorb(observation)
        try:
            memo = self.choice_memo()
            for listing in self.indigo_full:
                if listing not in before and listing not in memo["opened_at"]:
                    memo["opened_at"][listing] = self.juniper_step
                    memo["opened_price"][listing] = self.lumen_price(listing)
        except Exception as error:
            self.raven_trace.append({"kind": "soft_crash", "where": "choice_absorb", "error": (type(error).__name__ + ": " + str(error))[:200]})
        return result

    def pebble_env(self, tool, args):
        answer = super().pebble_env(tool, args)
        try:
            if answer is not None and tool and tool == self.willow_roles.get("cart") and not thorn_only_failure(answer.get("observation")):
                self.choice_note_carted(args)
            if answer is not None and tool and tool == self.willow_roles.get("ask"):
                self.choice_memo()["sent_texts"].append(choice_plain(" ".join(juniper_strings(args))))
        except Exception as error:
            self.raven_trace.append({"kind": "soft_crash", "where": "choice_env", "error": (type(error).__name__ + ": " + str(error))[:200]})
        return answer

    def choice_note_carted(self, args):
        """Stamps every known listing a successful cart call names: the step, its price then, the requirements then, and
        (first carting only) how many shopper messages had been sent by then."""
        memo, needs = self.choice_memo(), self.choice_needs_now()
        pending = [self.raven_ids_text(args)]
        while pending:
            value = pending.pop()
            if isinstance(value, dict):
                pending.extend(value.values())
            elif isinstance(value, list):
                pending.extend(value[:50])
            elif isinstance(value, str) and value.strip() in self.fjord_rows:
                listing = value.strip()
                memo["carted_at"][listing] = self.juniper_step
                memo["carted_price"][listing] = self.lumen_price(listing)
                memo["carted_needs"][listing] = needs
                memo["carted_msgs"].setdefault(listing, self.zephyr_used_msg)

    def pebble_gate(self, stage):
        note = self.choice_value_swap() if stage == "order" else ""
        hold = self.choice_hold_text() if stage == "order" else ""
        if hold:
            return False, hold
        go, text = super().pebble_gate(stage)
        return go, "\n".join(part for part in (note, text) if part)

    @raven_soft("")
    def choice_hold_text(self):
        """The note that holds the order, given once, after a swap the store took only in part could not be put back."""
        memo = self.choice_memo()
        hold, memo["hold"] = memo["hold"], ""
        return hold

    def choice_cart_announced(self):
        """Whether the cart as it stands is settled with the shopper or the duty gate, so that code must not change it: a
        choose-stage duty gives the shopper a say in the choice through a message, or an order-stage duty's gate already
        passed for this cart (a swap would make that gate, and its model call, run again)."""
        if any(isinstance(duty, dict) and duty.get("stage") == "choose" and choice_count(duty.get("messages")) > 0 for duty in self.fjord_duties):
            return True
        order_duty = any(isinstance(duty, dict) and duty.get("stage") == "order" for duty in self.fjord_duties)
        return order_duty and not self.umber_due_gate("order")

    def choice_retell_ready(self):
        """Whether Cairn's own total statement will tell the shopper the new total after a swap: a total duty is held, there is a
        message tool, and a message is left beyond what the order-stage duties still due may use."""
        tell = self.__dict__.get("tell_state") or {}
        if not tell.get("duties") or not self.willow_roles.get("ask"):
            return False
        others = sum(choice_count(duty.get("messages")) for duty in self.fjord_duties if isinstance(duty, dict) and duty.get("stage") == "order")
        return self.onyx_limit_msg - self.zephyr_used_msg >= 1 + others

    def choice_line_told(self, line):
        """Whether the shopper may already have heard of LINE: a total was told, a message went out after LINE was first carted,
        or a message sent at any time gives LINE's id or the leading words of its title."""
        memo = self.choice_memo()
        if (self.__dict__.get("tell_state") or {}).get("said") is not None:
            return True
        if self.zephyr_used_msg > memo["carted_msgs"].get(line, 0):
            return True
        names = [choice_plain(line)]
        title_key = self.sable_key_title()
        title = (self.fjord_rows.get(line) or {}).get(title_key) if title_key else None
        if isinstance(title, str):
            names.append(" ".join(choice_plain(title).split()[:CHOICE_TITLE_WORDS]))
        names = [" " + name + " " for name in names if name]
        return any(name in " " + text + " " for text in memo["sent_texts"] for name in names)

    def choice_echoes_kept(self, line, candidate):
        """False when the carted line's record gives, under some key, a value whose words all come from the request, and the
        candidate's record does not give those words under a key of the same name (a backstop for requirements the ledger missed)."""
        request_words = choice_words(self.amber_request)
        line_block = cedar_block_attr(self.indigo_full.get(line)) or {}
        candidate_block = cedar_block_attr(self.indigo_full.get(candidate)) or {}
        for key, value in line_block.items():
            for piece in _THORN_VALSPLIT.split(str(value)):
                words = {word for word in choice_words(piece) if len(word) >= 3 and not word.isdigit()}
                if not words or not words <= request_words:
                    continue
                if not any(quill_names(delta_spelled(key), delta_spelled(other_key)) and words <= choice_words(other_value)
                           for other_key, other_value in candidate_block.items()):
                    return False
        return True

    def choice_cheaper_line(self, line, lines):
        """The cheapest listing that may replace LINE under the rules in the class note, or None."""
        memo = self.choice_memo()
        price, owners = self.lumen_price(line), self.sable_of_owners(line)
        carted_at = memo["carted_at"].get(line)
        if price is None or len(owners) != 1 or carted_at is None or self.nectar_out_sold(line):
            return None
        item_number = owners[0]
        if not self.sable_of_live(self.items[item_number - 1]):
            return None
        requirements = self.grove_resolved(item_number)
        if not requirements:
            return None
        label, units = self.thorn_of_label(line), self.indigo_held(line)
        named_before = self.__dict__.get("thorn_named_cheaper") or set()
        best = None
        for candidate in self.birch_listings_item(item_number):
            opened_at = memo["opened_at"].get(candidate)
            candidate_price = self.lumen_price(candidate)
            if (candidate in lines or candidate in memo["swapped_out"] or candidate in memo["turned_down"] or candidate not in self.indigo_full
                    or opened_at is None or opened_at <= carted_at or (line, candidate) in named_before or self.thorn_of_label(candidate) != label):
                continue
            if candidate_price is None or candidate_price >= price - 1e-9 or (best is not None and (candidate_price, candidate) >= (self.lumen_price(best), best)):
                continue
            if (not self.onyx_buyable(candidate) or self.nectar_out_sold(candidate) or candidate in self.raven_gone or candidate in self.cedar_ids_dropped
                    or self.vale_verdicts.get(candidate + "#" + str(self.pebble_version)) is False or self.cedar_label_narrower(candidate, item_number)):
                continue
            stock = (self.fjord_rows.get(candidate) or {}).get(self.maple_key_stock) if self.maple_key_stock else None
            if thorn_num_is(stock) and stock < units:
                continue
            if not self.birch_all_states(candidate, item_number) or not self.birch_proves(candidate, item_number, requirements):
                continue
            if not self.choice_echoes_kept(line, candidate):
                continue
            best = candidate
        return best

    def choice_cart_after(self, tool, calls):
        """The cart record the calls would leave, worked out on Cairn's own cart record and then undone; None on a bad call."""
        saved = (dict(self.delta_lines_cart), self.sable_touched_cart, self.umber_at_changed_cart, dict(self.yarrow_carted_ever), set(self.willow_ids_carted))
        try:
            for call in calls:
                shaped, faults = amber_args_shape(call, self.zephyr_schemas.get(tool) or {})
                if faults:
                    return None
                self.raven_cart_note(tool, shaped)
            return self.choice_record()
        finally:
            self.delta_lines_cart, self.sable_touched_cart, self.umber_at_changed_cart, self.yarrow_carted_ever, self.willow_ids_carted = saved

    def choice_cart_calls(self, intended, dropped):
        """Cart calls that turn the cart into INTENDED, simulated on Cairn's own cart record first; None when no plan ends in
        INTENDED. When the cart takes separate calls to add and to remove, the adds go first, so a refused add leaves the old
        line in the cart; otherwise the calls name only the changed lines, or restate the whole cart."""
        tool = self.willow_roles.get("cart")
        changed = {listing: units for listing, units in intended.items() if self.delta_lines_cart.get(listing) != units}
        plans = []
        if changed and dropped:
            adds, drops = self.onyx_calls_cart(changed, []), self.onyx_calls_cart({}, dropped)
            if adds and drops:
                plans.append(adds + drops)
        plans += [self.onyx_calls_cart(wanted, dropped) for wanted in (changed, intended)]
        for calls in plans:
            if calls and self.choice_cart_after(tool, calls) == intended:
                return calls
        return None

    def choice_run_calls(self, tool, calls):
        """Runs cart calls one at a time as Cairn's cart runner does, except that a call the store refuses is not written into
        Cairn's cart record and the run stops there. Gives whether the store took every call."""
        schema = self.zephyr_schemas.get(tool) or {}
        for call in calls:
            shaped, faults = amber_args_shape(call, schema)
            if faults or self.kestrel_finished:
                return False
            answer = self.pebble_env(tool, shaped)
            if answer is None:
                return False
            observation = answer.get("observation")
            refused = thorn_only_failure(observation)
            if not refused:
                self.raven_cart_note(tool, shaped)
            self.juniper_observe(tool, observation)
            if refused:
                return False
        return True

    def choice_restore(self, tool, held, record):
        """After a swap the store took only in part, puts the cart back to HELD (the cart before the swap) when steps and time
        allow. Gives whether Cairn's cart record is HELD again."""
        calls = self.choice_cart_calls(held, [listing for listing in record if listing not in held])
        if (not calls or self.sable_left() < len(calls) + self.umber_reserve() + 1
                or self.fjord_room() < (len(calls) + 1) * self.choice_pace() + CHOICE_KEEP_SECONDS):
            return False
        self.choice_run_calls(tool, calls)
        return self.choice_record() == held

    @raven_soft("")
    def choice_value_swap(self):
        memo = self.choice_memo()
        if (self.kestrel_finished or memo["swaps"] >= CHOICE_SWAPS_MOST or self.willow_pick() != "cheapest" or self.willow_pairs_fit
                or not self.willow_roles.get("cart") or not self.birch_key_cat() or self.choice_cart_announced()):
            return ""
        lines = [listing for listing in self.yarrow_ids_cart() if self.indigo_held(listing) > 0]
        mark = dump(sorted(lines)) + "#" + str(self.pebble_version) + "#" + str(len(memo["opened_at"]))
        if not lines or mark in memo["checked"]:
            return ""
        memo["checked"].add(mark)
        held = {listing: self.indigo_held(listing) for listing in lines}
        if held != self.choice_record():
            return ""
        retell_ready = self.choice_retell_ready()
        swaps = {}
        for line in lines:
            if not retell_ready and self.choice_line_told(line):
                continue
            better = self.choice_cheaper_line(line, lines)
            if better:
                swaps[line] = better
        if not swaps:
            return ""
        intended = {listing: units for listing, units in held.items() if listing not in swaps}
        for line, better in swaps.items():
            intended[better] = held[line]
        calls = self.choice_cart_calls(intended, list(swaps))
        if (not calls or self.sable_left() < len(calls) + self.umber_reserve() + CHOICE_KEEP_STEPS
                or self.fjord_room() < (len(calls) + CHOICE_KEEP_STEPS) * self.choice_pace() + CHOICE_KEEP_SECONDS):
            self.raven_trace.append({"kind": "choice_swap_skipped", "pairs": swaps, "calls": len(calls or []), "left": self.sable_left(), "step": self.juniper_step})
            return ""
        memo["swaps"] += 1
        tool = self.willow_roles.get("cart")
        run_ok = self.choice_run_calls(tool, calls)
        record = self.choice_record()
        restored = False
        if record not in (held, intended):
            restored = self.choice_restore(tool, held, record)
            record = self.choice_record()
        if not run_ok:
            memo["turned_down"].update(better for better in swaps.values() if better not in record)
        made = {line: better for line, better in swaps.items() if better in record and line not in record}
        if record not in (held, intended):
            memo["hold"] = ("A cart change Cairn began before the order stopped half way, because the store refused one of its calls; the "
                            "cart now holds " + self.willow_text_cart() + ". Put the cart right for the request, then order.")
        if record != held:
            for line, better in made.items():
                memo["swapped_out"].add(line)
                self.cedar_ids_dropped.add(line)
                self.cedar_ids_dropped.discard(better)
            built = [listing for listing in self.yarrow_ids_cart() if not self.nectar_out_sold(listing) and listing not in self.cedar_ids_dropped]
            if len(built) >= len(self.fjord_built):
                self.fjord_built = built
            self.pebble_version += 1
        self.raven_trace.append({"kind": "choice_swap", "pairs": made, "asked": swaps, "ok": run_ok, "restored": restored, "held": bool(memo["hold"]),
                                 "step": self.juniper_step})
        if not made or memo["hold"]:
            return ""
        return ("Before the order, Cairn changed the cart itself: " +
                "; ".join(better + " at " + umber_gnum(self.lumen_price(better)) + " in place of " + line + " at " + umber_gnum(memo["carted_price"].get(line) or self.lumen_price(line))
                          for line, better in made.items()) +
                ". The request asks for the lowest price, and each listing put in was opened after the line it replaces was carted "
                "and states every requirement in force on its own page.")

    def choice_passed_over(self, lost):
        """Listings already open, and cheaper, when a lost line was carted, while the requirements stand as they stood then."""
        memo, needs = self.choice_memo(), self.choice_needs_now()
        passed = set()
        for line in lost:
            carted_at, carted_price = memo["carted_at"].get(line), memo["carted_price"].get(line)
            carted_price = self.lumen_price(line) if carted_price is None else carted_price
            if carted_at is None or carted_price is None or memo["carted_needs"].get(line) != needs:
                continue
            for listing, opened_at in memo["opened_at"].items():
                opened_price = memo["opened_price"].get(listing)
                opened_price = self.lumen_price(listing) if opened_price is None else opened_price
                if listing not in lost and opened_at < carted_at and opened_price is not None and opened_price < carted_price - 1e-9:
                    passed.add(listing)
        return passed

    def quill_slate(self, thorn_n, grove_lost):
        slate = super().quill_slate(thorn_n, grove_lost)
        try:
            passed = self.choice_passed_over(grove_lost)
            behind = [entry["id"] for entry in slate if entry["full"] and entry["id"] in passed]
            if behind and any(entry["full"] and entry["id"] not in passed for entry in slate):
                # stable sort: the base order (full first, own key before fallback, then price) holds inside each group
                slate = sorted(slate, key=lambda entry: (not entry["full"], entry["side"] > 0, entry["full"] and entry["id"] in passed))
                self.raven_trace.append({"kind": "choice_slate", "item": thorn_n, "later": behind, "step": self.juniper_step})
        except Exception as error:
            self.raven_trace.append({"kind": "soft_crash", "where": "choice_slate", "error": (type(error).__name__ + ": " + str(error))[:200]})
        return slate


MUTE_ROOM = 8000


class MuteBrief:
    def mute_memo(self):
        mute_m = self.__dict__.get("mute_state")
        if mute_m is None:
            mute_m = self.mute_state = {"empty": 0, "ruled": None}
        return mute_m

    def mute_fails(self):
        return sum(1 for mute_e in self.raven_trace if isinstance(mute_e, dict) and mute_e.get("kind") == "model_fail")

    def juniper_ask_json(self, mute_prompt, mute_models, mute_cap=1800):
        if not isinstance(mute_prompt, str) or not mute_prompt.startswith(INDIGO_PROMPT_BRIEF):
            return super().juniper_ask_json(mute_prompt, mute_models, mute_cap)
        mute_m = self.mute_memo()
        if mute_m["empty"]:
            mute_cap = max(mute_cap, MUTE_ROOM)
        mute_before, mute_calls = self.mute_fails(), self.umber_calls
        mute_out = super().juniper_ask_json(mute_prompt, mute_models, mute_cap)
        if not mute_out and self.umber_calls > mute_calls and self.mute_fails() == mute_before:
            mute_m["empty"] += 1
            self.raven_trace.append({"kind": "mute_empty", "nth": mute_m["empty"], "room": mute_cap})
        return mute_out

    def ember_brief_read(self):
        super().ember_brief_read()
        self.mute_rule()

    @raven_soft(None)
    def mute_rule(self):
        mute_m = self.mute_memo()
        if self.willow_roles or not isinstance(self.fjord_brief, dict):
            return
        mute_snake = lambda mute_v: re.sub(r"[^a-z0-9]+", "_", willow_words(mute_v)).strip("_")
        mute_says = lambda mute_v: bool(JUNIPER_NOMATCH_END.search(mute_snake(mute_v)) or ZEPHYR_DENY_END.search(mute_snake(mute_v)))
        mute_found = []
        for mute_name, mute_schema in self.zephyr_schemas.items():
            mute_props = mute_schema.get("properties") if isinstance(mute_schema, dict) and isinstance(mute_schema.get("properties"), dict) else {}
            for mute_k, mute_spec in mute_props.items():
                mute_opts = [mute_o for mute_o in (mute_spec.get("enum") if isinstance(mute_spec, dict) and isinstance(mute_spec.get("enum"), list) else []) if isinstance(mute_o, str)]
                mute_no = [mute_o for mute_o in mute_opts if mute_says(mute_o) and not JUNIPER_YESLIKE_END.search(mute_snake(mute_o))]
                if mute_no and any(CEDAR_GO_END.search(mute_snake(mute_o)) for mute_o in mute_opts if mute_o not in mute_no):
                    mute_found.append((0, str(mute_name), {mute_k: mute_no[0]}))
            if mute_says(mute_name):
                mute_found.append((1, str(mute_name), {}))
        for _mute_rank, mute_name, mute_args in sorted(mute_found, key=lambda mute_f: (mute_f[0], mute_f[1])):
            self.willow_roles["refuse"] = mute_name
            mute_call = self.thorn_fill_quiet(self.onyx_fill_end("refuse", dict(mute_args)))
            _mute_shaped, mute_faults = amber_args_shape(mute_call, self.zephyr_schemas.get(mute_name) or {})
            if not mute_faults:
                self.fjord_brief["refuse_args"] = dict(mute_args)
                mute_m["ruled"] = mute_name
                break
            self.willow_roles.pop("refuse", None)
        self.raven_trace.append({"kind": "mute_rule", "found": bool(mute_m["ruled"]), "tried": len(mute_found), "empty": mute_m["empty"]})




class WhoseLine:
    def whose_alike(self, whose_n):
        whose_it = self.items[whose_n - 1]
        whose_shelf, whose_name = birch_stems(str(whose_it.kestrel_shelf or "")), birch_stems(str(whose_it.indigo_name or ""))
        for whose_m, whose_other in enumerate(self.items, 1):
            if whose_m != whose_n and ((whose_shelf and birch_stems(str(whose_other.kestrel_shelf or "")) == whose_shelf)
                                       or birch_stems(str(whose_other.indigo_name or "")) == whose_name):
                return True
        return False

    def ware_of(self, whose_i):
        if len(self.items) == 1:
            return 1
        try:
            whose_own = [whose_n for whose_n in range(1, len(self.items) + 1) if self.ware_kind(whose_n, whose_i)]
            if len(whose_own) != 1 or self.whose_alike(whose_own[0]):
                return 0
            whose_labels = {self.thorn_of_label(whose_j) for whose_j in self.willow_order} - {"", self.thorn_of_label(whose_i)}
            for whose_m in range(1, len(self.items) + 1):
                if whose_m != whose_own[0] and not any(self.ember_owns(whose_m, whose_l) and not self.ember_owns(whose_own[0], whose_l) for whose_l in whose_labels):
                    return 0
            return whose_own[0]
        except Exception as whose_e:
            self.raven_trace.append({"kind": "soft_crash", "where": "whose_of", "error": (type(whose_e).__name__ + ": " + str(whose_e))[:300]})
            return 0



FRESH_ON = True
FRESH_NOWORD = True


class HuntFresh:
    def nectar_hunt_item(self, fresh_n, fresh_tpl, fresh_room):
        if not FRESH_ON:
            return super().nectar_hunt_item(fresh_n, fresh_tpl, fresh_room)
        if FRESH_NOWORD and self.fresh_ladder_walks(fresh_n):
            self.fresh_skips()[fresh_n] = (self.fresh_line(fresh_n), self.pebble_checkouts)
            self.raven_trace.append({"kind": "fresh_noword", "item": fresh_n, "step": self.juniper_step})
            return 0, 0
        fresh_was = self.__dict__.get("fresh_hunt")
        fresh_cuts = self.__dict__.get("fresh_cut") or 0
        fresh_noun = set(self.maple_nonoun_hunt)
        fresh_tried = set(self.amber_tried_hunt.get(fresh_n, set()))
        try:
            self.fresh_hunt = (fresh_n, dump(self.grove_words_value(fresh_n)), fresh_tpl[0])
        except Exception as fresh_e:
            self.raven_trace.append({"kind": "soft_crash", "where": "fresh_start", "error": (type(fresh_e).__name__ + ": " + str(fresh_e))[:300]})
            self.fresh_hunt = None
        try:
            return super().nectar_hunt_item(fresh_n, fresh_tpl, fresh_room)
        finally:
            self.fresh_hunt = fresh_was
            if (self.__dict__.get("fresh_cut") or 0) > fresh_cuts:
                self.maple_nonoun_hunt = fresh_noun
                self.amber_tried_hunt[fresh_n] = fresh_tried

    def fresh_skips(self):
        fresh_s = self.__dict__.get("fresh_skipped")
        if fresh_s is None:
            fresh_s = self.fresh_skipped = {}
        return fresh_s

    def fresh_line(self, fresh_n):
        fresh_lines = [fresh_i for fresh_i in self.yarrow_ids_cart() if self.indigo_held(fresh_i) > 0 and self.ember_owns(fresh_n, self.thorn_of_label(fresh_i))]
        return (fresh_lines[0], self.lumen_price(fresh_lines[0])) if fresh_lines else None

    def sable_hunt_cheaper(self):
        if FRESH_ON and FRESH_NOWORD:
            try:
                for fresh_n, (fresh_lp, fresh_at) in list(self.fresh_skips().items()):
                    if self.pebble_checkouts <= fresh_at:
                        continue
                    if fresh_lp is not None and fresh_lp in self.raven_capped and self.nectar_template_capped():
                        continue
                    del self.fresh_skips()[fresh_n]
                    self.__dict__.setdefault("fresh_noskip", set()).add(fresh_n)
                    self.juniper_mark_hunt = None
                    self.juniper_hunts = max(0, self.juniper_hunts - 1)
                    self.raven_trace.append({"kind": "fresh_noword_back", "item": fresh_n, "step": self.juniper_step})
            except Exception as fresh_e:
                self.raven_trace.append({"kind": "soft_crash", "where": "fresh_back", "error": (type(fresh_e).__name__ + ": " + str(fresh_e))[:300]})
        return super().sable_hunt_cheaper()

    @raven_soft(False)
    def fresh_ladder_walks(self, fresh_n):
        if len(self.items) != 1 or self.sable_left() <= self.umber_reserve() + 7 or self.kestrel_finished or self.pebble_rushed():
            return False
        if self.grove_words_value(fresh_n) or fresh_n in (self.__dict__.get("fresh_noskip") or ()):
            return False
        fresh_ck = self.birch_key_cat()
        fresh_lines = [fresh_i for fresh_i in self.yarrow_ids_cart() if self.indigo_held(fresh_i) > 0 and self.ember_owns(fresh_n, self.thorn_of_label(fresh_i))]
        if not fresh_ck or not fresh_lines:
            return False
        fresh_i = fresh_lines[0]
        fresh_p = self.lumen_price(fresh_i)
        if fresh_p is None or fresh_p < 2 or not (self.fjord_rows.get(fresh_i) or {}).get(fresh_ck) or (fresh_i, fresh_p) in self.raven_capped:
            return False
        return bool(self.nectar_template_capped())

    @raven_soft(False)
    def fresh_stale(self, fresh_tool):
        fresh_h = self.__dict__.get("fresh_hunt")
        if not fresh_h or fresh_tool != fresh_h[2]:
            return False
        if dump(self.grove_words_value(fresh_h[0])) == fresh_h[1]:
            return False
        fresh_m = self.__dict__.get("fresh_cut") or 0
        if not fresh_m:
            self.raven_trace.append({"kind": "fresh_cut", "item": fresh_h[0], "step": self.juniper_step})
        self.fresh_cut = fresh_m + 1
        return True

    def pebble_env(self, fresh_tool, fresh_args):
        if FRESH_ON and self.fresh_stale(fresh_tool):
            return None
        return super().pebble_env(fresh_tool, fresh_args)



KCAP_ON = True
_KCAP_PAGE = re.compile(r"page|index|offset|cursor|token", re.I)


class KnowCap:
    def nectar_template_capped(self):
        kcap_tpl = super().nectar_template_capped()
        if not KCAP_ON:
            return kcap_tpl
        if kcap_tpl:
            return self.kcap_paged(kcap_tpl)
        try:
            for kcap_tool in self.quill_names:
                kcap_tpl = self.kcap_template(kcap_tool)
                kcap_tpl = self.kcap_paged(kcap_tpl) if kcap_tpl else None
                if kcap_tpl:
                    kcap_m = self.__dict__.get("kcap_said")
                    if kcap_m != kcap_tpl[2:]:
                        self.kcap_said = kcap_tpl[2:]
                        self.raven_trace.append({"kind": "kcap_template", "tool": kcap_tool, "shelf": kcap_tpl[2], "ceiling": kcap_tpl[3]})
                    return kcap_tpl
        except Exception as kcap_e:
            self.raven_trace.append({"kind": "soft_crash", "where": "kcap_template", "error": (type(kcap_e).__name__ + ": " + str(kcap_e))[:300]})
        return None

    def kcap_paged(self, kcap_tpl):
        kcap_tool, kcap_fixed, kcap_s, kcap_c = kcap_tpl
        kcap_sc, kcap_props = self.kcap_props(kcap_tool)
        kcap_page = (self.cedar_shapes.get(kcap_tool) or {}).get("next_arg")
        kcap_req = kcap_sc.get("required") if isinstance(kcap_sc.get("required"), list) else []
        if not kcap_page or kcap_page not in kcap_req or kcap_page in kcap_fixed or kcap_page in (kcap_s, kcap_c):
            return kcap_tpl
        kcap_first = next((kcap_a[kcap_page] for kcap_t, kcap_a, _kcap_o in list(self.cedar_remembered.values())
                           if kcap_t == kcap_tool and isinstance(kcap_a, dict) and kcap_page in kcap_a), None)
        kcap_spec = kcap_props.get(kcap_page) or {}
        if kcap_first is None and thorn_num_is(kcap_spec.get("minimum")):
            kcap_first = kcap_spec["minimum"]
        if kcap_first is None and ("integer" in kestrel_kinds(kcap_spec) or "number" in kestrel_kinds(kcap_spec)):
            kcap_first = 1
        if kcap_first is None or kcap_first == "":
            return None
        return (kcap_tool, dict(kcap_fixed, **{kcap_page: kcap_first}), kcap_s, kcap_c)

    def kcap_props(self, kcap_tool):
        kcap_sc = self.zephyr_schemas.get(kcap_tool) or {}
        return kcap_sc, (kcap_sc.get("properties") if isinstance(kcap_sc.get("properties"), dict) else {})

    def kcap_ceiling(self, kcap_tool):
        kcap_found = self.delta_args_ceiling(kcap_tool)
        if kcap_found:
            return kcap_found
        _kcap_sc, kcap_props = self.kcap_props(kcap_tool)
        kcap_ev = self.heron_evidence_ceiling(kcap_tool)
        kcap_failed = {kcap_a for (kcap_a, _kcap_m), kcap_v in kcap_ev.items() if kcap_v == "fails"}
        kcap_num = [kcap_k for kcap_k, kcap_p in kcap_props.items() if isinstance(kcap_p, dict) and ("integer" in kestrel_kinds(kcap_p) or "number" in kestrel_kinds(kcap_p))
                    and kcap_k not in kcap_failed]
        kcap_split = [kcap_k for kcap_k in kcap_num if not CEDAR_NONPRICE_V7.search(fjord_under(kcap_k)) and not JUNIPER_LOW_V9.search(fjord_under(kcap_k))]
        kcap_max = [kcap_k for kcap_k in kcap_split if QUILL_MAX_V6.search(fjord_under(kcap_k))]
        kcap_money = [kcap_k for kcap_k in kcap_split if GROVE_PRICE_V8.search(fjord_under(kcap_k))]
        for kcap_g in ([kcap_k for kcap_k in kcap_max if kcap_k in kcap_money], kcap_money, kcap_max):
            if kcap_g:
                return kcap_g
        kcap_page = (self.cedar_shapes.get(kcap_tool) or {}).get("next_arg")
        kcap_left = [kcap_k for kcap_k in kcap_split if kcap_k != kcap_page and not _KCAP_PAGE.search(str(kcap_k))
                     and not _KCAP_PAGE.search(str((kcap_props.get(kcap_k) or {}).get("description") or ""))]
        if len(kcap_left) == 2:
            kcap_real = [kcap_k for kcap_k in kcap_left if "number" in kestrel_kinds(kcap_props.get(kcap_k) or {})]
            kcap_left = kcap_real if len(kcap_real) == 1 else kcap_left
        return kcap_left if len(kcap_left) == 1 else []

    def kcap_shelf(self, kcap_tool):
        _kcap_sc, kcap_props = self.kcap_props(kcap_tool)
        kcap_text = [kcap_k for kcap_k, kcap_p in kcap_props.items() if isinstance(kcap_p, dict) and "string" in kestrel_kinds(kcap_p) and "enum" not in kcap_p]
        for kcap_test in (vale_snake, fjord_under):
            kcap_found = [kcap_k for kcap_k in kcap_text if EMBER_SHELF_V10.search(kcap_test(kcap_k))]
            if kcap_found:
                return kcap_found
        kcap_plain = [kcap_k for kcap_k in kcap_text if not PEBBLE_QUERY_V14.search(fjord_under(kcap_k))]
        kcap_hits = set()
        for kcap_t, kcap_a, kcap_o in list(self.cedar_remembered.values()):
            if kcap_t != kcap_tool or not isinstance(kcap_a, dict):
                continue
            kcap_rows = [kcap_i for kcap_i, _kcap_r in self.pebble_of_records(kcap_o)]
            for kcap_k in kcap_plain:
                kcap_v = kcap_a.get(kcap_k)
                if (isinstance(kcap_v, str) and kcap_v.strip() and self.quill_like_shelf(kcap_v) and kcap_rows
                        and all(willow_words(self.thorn_of_label(kcap_i)) == willow_words(kcap_v) for kcap_i in kcap_rows)):
                    kcap_hits.add(kcap_k)
        return sorted(kcap_hits) if len(kcap_hits) == 1 else []

    def kcap_worded(self, kcap_tool, kcap_srch, kcap_s):
        if self.birch_words_has(kcap_tool, kcap_srch, kcap_s):
            return True
        kcap_sw = self.fjord_brief.get("search_words") if isinstance(self.fjord_brief, dict) else None
        kcap_f = kcap_sw.get("field") if isinstance(kcap_sw, dict) else None
        return bool(kcap_f) and kcap_f != kcap_s and isinstance(kcap_srch.get(kcap_f), str) and bool(kcap_srch[kcap_f].strip())

    def kcap_template(self, kcap_tool):
        kcap_sc, kcap_props = self.kcap_props(kcap_tool)
        kcap_ceil, kcap_shelf = self.kcap_ceiling(kcap_tool), self.kcap_shelf(kcap_tool)
        if len(kcap_ceil) != 1 or len(kcap_shelf) != 1 or kcap_ceil[0] == kcap_shelf[0]:
            return None
        kcap_c, kcap_s = kcap_ceil[0], kcap_shelf[0]
        kcap_ev = self.heron_evidence_ceiling(kcap_tool)
        kcap_learned = [(dict(kcap_m), kcap_v) for (kcap_a, kcap_m), kcap_v in kcap_ev.items() if kcap_a == kcap_c]
        kcap_req = kcap_sc.get("required") if isinstance(kcap_sc.get("required"), list) else []
        kcap_opts = [kcap_k for kcap_k, kcap_p in kcap_props.items() if isinstance(kcap_p, dict) and isinstance(kcap_p.get("enum"), list) and len(kcap_p["enum"]) >= 2]
        kcap_single = len(kcap_opts) == 1 and kcap_opts[0] in kcap_req
        kcap_fixed = {}
        for kcap_k in kcap_opts:
            kcap_en = kcap_props[kcap_k]["enum"]
            kcap_val, kcap_have = None, False
            for kcap_m, kcap_v in kcap_learned:
                if kcap_v == "holds" and kcap_k in kcap_m:
                    kcap_val, kcap_have = json.loads(kcap_m[kcap_k]), True
                    break
            if not kcap_have:
                for kcap_srch in reversed(self.kestrel_searched):
                    if kcap_srch.get(kcap_s) not in (None, "") and kcap_k in kcap_srch and not self.kcap_worded(kcap_tool, kcap_srch, kcap_s):
                        kcap_val, kcap_have = kcap_srch[kcap_k], True
                        break
            if not kcap_have:
                kcap_lm = [kcap_o for kcap_o in kcap_en if isinstance(kcap_o, str) and HERON_LISTMODE_V11.search(kcap_o)]
                if len(kcap_lm) == 1:
                    kcap_val, kcap_have = kcap_lm[0], True
            if not kcap_have and kcap_single:
                kcap_worded = {dump(kcap_srch[kcap_k]) for kcap_srch in self.kestrel_searched if kcap_k in kcap_srch and self.kcap_worded(kcap_tool, kcap_srch, kcap_s)}
                kcap_never = [kcap_o for kcap_o in kcap_en if dump(kcap_o) not in kcap_worded] if kcap_worded else []
                if len(kcap_never) == 1:
                    kcap_val, kcap_have = kcap_never[0], True
            if kcap_single:
                kcap_spoiled = {kcap_m[kcap_k] for kcap_m, kcap_v in kcap_learned if kcap_v == "fails" and kcap_k in kcap_m}
                if kcap_spoiled and (not kcap_have or dump(kcap_val) in kcap_spoiled):
                    kcap_rest = [kcap_o for kcap_o in kcap_en if dump(kcap_o) not in kcap_spoiled]
                    kcap_val, kcap_have = (kcap_rest[0], True) if len(kcap_rest) == 1 else (None, False)
            if not kcap_have:
                return None
            kcap_fixed[kcap_k] = kcap_val
        return (kcap_tool, kcap_fixed, kcap_s, kcap_c)



GONEV_ON = True


class GoneView:
    def juniper_observe(self, gonev_tool, gonev_obs):
        gonev_view = GONEV_ON and bool(gonev_tool) and gonev_tool == self.willow_roles.get("cart_view")
        gonev_fresh = gonev_view and bool(self.willow_loose(gonev_obs))
        gonev_out = super().juniper_observe(gonev_tool, gonev_obs)
        if gonev_fresh:
            self.gonev_act()
        return gonev_out

    @raven_soft(None)
    def gonev_act(self):
        if not self.maple_sold_note or self.ember_named_note or self.kestrel_finished:
            return
        gonev_lines = [gonev_i for gonev_i in self.yarrow_ids_cart() if self.indigo_held(gonev_i) > 0]
        if not gonev_lines:
            return
        self.vale_search_sold()
        self.maple_sold_note = False
        self.raven_trace.append({"kind": "gonev_found", "lines": len(gonev_lines), "gone": [gonev_i for gonev_i in gonev_lines if gonev_i in self.willow_unavail],
                                 "step": self.juniper_step})



TMET_SHOW = 3
TMET_SPEND_LOW = (" MODEL BUDGET NEARLY SPENT with an empty cart: put the picked listing of every item in the cart and order within "
                  "two more turns; once the budget runs out the episode ends without a purchase.")


class TellMet:
    def tmet_states(self, tmet_i, tmet_req):
        if self.nectar_measured(tmet_req) is not None:
            return self.birch_literal(tmet_i, tmet_req) is True
        tmet_prop, _tmet_sep, tmet_val = tmet_req.partition(":")
        tmet_nv = willow_words(tmet_val)
        tmet_words = set(_THORN_VALSPLIT.sub(" ", tmet_nv).split())
        if not tmet_words or _BIRCH_E7V2.search(tmet_nv):
            return False
        tmet_block = cedar_block_attr(self.indigo_full.get(tmet_i)) or {}
        return any(quill_names(delta_spelled(tmet_prop), delta_spelled(tmet_k)) and tmet_words <= set(_THORN_VALSPLIT.sub(" ", willow_words(tmet_v)).split())
                   for tmet_k, tmet_v in tmet_block.items())

    def tmet_open(self, tmet_n):
        tmet_it = self.items[tmet_n - 1]
        tmet_out = []
        for tmet_i in self.birch_listings_item(tmet_n):
            if tmet_i not in self.indigo_full or tmet_i in self.cedar_ids_dropped or not self.onyx_buyable(tmet_i) or self.lumen_price(tmet_i) is None:
                continue
            tmet_stock = (self.fjord_rows.get(tmet_i) or {}).get(self.maple_key_stock) if self.maple_key_stock else None
            if thorn_num_is(tmet_stock) and tmet_stock < tmet_it.vale_quantity:
                continue
            if self.vale_verdicts.get(tmet_i + "#" + str(self.pebble_version)) is False or self.cedar_label_narrower(tmet_i, tmet_n):
                continue
            tmet_out.append(tmet_i)
        return sorted(tmet_out, key=lambda tmet_i: (self.lumen_price(tmet_i), tmet_i))

    @raven_soft("")
    def tmet_hold(self, tmet_calls):
        if self.__dict__.get("tmet_done") or len(tmet_calls) != 1 or self.kestrel_finished:
            return ""
        tmet_fn = tmet_calls[0].get("function") or {}
        tmet_tool, tmet_args = tmet_fn.get("name"), tmet_fn.get("arguments")
        if isinstance(tmet_args, str):
            tmet_args = yarrow_of_obj(tmet_args) if tmet_args.strip() else {}
        if not isinstance(tmet_args, dict):
            return ""
        tmet_args, tmet_faults = amber_args_shape(tmet_args, self.zephyr_schemas.get(tmet_tool) or {})
        if tmet_faults or not self.cedar_decline_is(tmet_tool, tmet_args):
            return ""
        if self.willow_pairs_fit or self.fjord_brief.get("pick") in ("most", "least") or self.sable_left() <= self.umber_reserve() + len(self.items) + 1:
            return ""
        tmet_told = {}
        for tmet_n, tmet_it in enumerate(self.items, 1):
            tmet_live = [tmet_r for tmet_r in tmet_it.heron_told if tmet_r not in tmet_it.ember_dropped]
            if tmet_live:
                tmet_told[tmet_n] = tmet_live
        if not tmet_told:
            return ""
        tmet_told = {tmet_n: [(tmet_r.split(":", 1)[0].strip() + ": " + self.quill_bound[tmet_r][0]) if tmet_r in self.quill_bound else tmet_r for tmet_r in tmet_rs] for tmet_n, tmet_rs in tmet_told.items()}
        tmet_ptrs = {tmet_t for (_tmet_j, tmet_t) in self.indigo_refs}
        if any(tmet_r in tmet_ptrs or self.kestrel_described(tmet_n, tmet_r) for tmet_n, tmet_rs in tmet_told.items() for tmet_r in tmet_rs):
            return ""
        tmet_named, tmet_strict, tmet_cost = {}, True, 0.0
        tmet_each = self.fjord_brief.get("budget_scope") == "each"
        for tmet_n, tmet_it in enumerate(self.items, 1):
            tmet_cands = self.tmet_open(tmet_n)
            tmet_full = [tmet_i for tmet_i in tmet_cands if self.birch_all_states(tmet_i, tmet_n)]
            if not tmet_full:
                tmet_strict = False
            if tmet_n in tmet_told:
                tmet_ok = [tmet_i for tmet_i in tmet_cands if all(self.tmet_states(tmet_i, tmet_r) for tmet_r in tmet_told[tmet_n])]
            else:
                tmet_ok = tmet_full
            if not tmet_ok:
                return ""
            tmet_named[tmet_n] = tmet_ok[:TMET_SHOW]
            tmet_unit = self.lumen_price(tmet_ok[0]) * (1 if tmet_each else tmet_it.vale_quantity)
            if tmet_each and thorn_num_is(self.lumen_budget) and tmet_unit > self.lumen_budget + 1e-9:
                return ""
            tmet_cost += tmet_unit
        if tmet_strict or self.onyx_lines_proven():
            return ""
        if not tmet_each and thorn_num_is(self.lumen_budget) and tmet_cost > self.lumen_budget + 1e-9:
            return ""
        self.tmet_done = True
        tmet_lines = []
        for tmet_n in sorted(tmet_named):
            tmet_it = self.items[tmet_n - 1]
            tmet_musts = [tmet_r for tmet_r in tmet_it.raven_musts if tmet_r not in tmet_it.ember_dropped]
            tmet_ents = []
            for tmet_i in tmet_named[tmet_n]:
                tmet_miss = [tmet_r for tmet_r in tmet_musts if not self.tmet_states(tmet_i, tmet_r)]
                tmet_ents.append(tmet_i + " (" + umber_gnum(self.lumen_price(tmet_i)) + ")" +
                                 ("; its page does not state literally: " + "; ".join(tmet_miss) if tmet_miss else ""))
            tmet_lines.append("item %d (%s), told %s: %s" % (tmet_n, tmet_it.indigo_name, "; ".join(tmet_told.get(tmet_n) or ["nothing"]), " | ".join(tmet_ents)))
        self.raven_trace.append({"kind": "tmet_hold", "named": {str(tmet_n): tmet_named[tmet_n] for tmet_n in tmet_named}, "step": self.juniper_step})
        return (HERON_OPEN_HOLD + " These opened, buyable listings state on their own pages, word for word, every value the shopper "
                "told in the replies: " + "\n".join(tmet_lines) + "\nA request often words a property its own way (a shade for a colour, "
                "another name for a style or a unit). Judge the words listed as not stated literally by their meaning on each page; if "
                "one of these listings meets them, cart it in the quantity asked and order. Decline only if every named listing plainly "
                "breaks a requirement, and then say which one in your own reply text.")

    def yarrow_dispatch(self, tmet_calls):
        tmet_text = self.tmet_hold(tmet_calls)
        if tmet_text:
            return [tmet_text]
        return super().yarrow_dispatch(tmet_calls)


FLOOR_STEPS = 10
FLOOR_KEEP = 12
FLOOR_PROBES = 6
FLOOR_PAGES = 5
FLOOR_SHOW = 15


class FloorSweep:
    def vale_page_dear(self, cedar_lines):
        floor_txt = super().vale_page_dear(cedar_lines) or ""
        floor_more = self.floor_sweep()
        return floor_txt + ("\n" + floor_more if floor_more else "")

    @raven_soft("")
    def floor_sweep(self):
        if self.willow_pick() != "cheapest" or self.kestrel_finished:
            return ""
        floor_tpl = self.nectar_template_capped()
        floor_ck = self.birch_key_cat()
        floor_st = self.__dict__.setdefault("floor_state", {"done": set(), "per": {}, "full": {}, "args": False})
        if not floor_tpl and floor_ck:
            floor_tpl = self.floor_offer(floor_ck)
        if not floor_tpl or not floor_ck:
            return ""
        if not floor_st["args"]:
            floor_st["args"] = True
            self.raven_trace.append({"kind": "floor_args", "tool": bool(floor_tpl[0]), "fixed": len(floor_tpl[1]), "dept": bool(floor_tpl[2]), "cap": bool(floor_tpl[3])})
        floor_out = []
        for floor_i in self.yarrow_ids_cart():
            floor_p = self.lumen_price(floor_i)
            floor_lab = (self.fjord_rows.get(floor_i) or {}).get(floor_ck)
            if self.indigo_held(floor_i) <= 0 or floor_p is None or floor_p < 2 or not isinstance(floor_lab, str) or not floor_lab.strip():
                continue
            floor_key = floor_lab.strip().lower()
            if (floor_i, floor_p) in floor_st["done"]:
                continue
            floor_c0 = int(floor_p) - 1 if floor_p == int(floor_p) else int(floor_p)
            if floor_key in floor_st["full"] and floor_c0 <= floor_st["full"][floor_key]:
                floor_st["done"].add((floor_i, floor_p))
                floor_rows = list(floor_st.get("rows", {}).get(floor_key, []))
                self.raven_trace.append({"kind": "floor_sweep", "line": floor_i, "caps": [], "counts": [], "complete": True, "rows": len(floor_rows), "steps": 0, "stop": "reused"})
            elif floor_st["per"].get(floor_key, 0) >= 2:
                continue
            else:
                floor_st["done"].add((floor_i, floor_p))
                floor_st["per"][floor_key] = floor_st["per"].get(floor_key, 0) + 1
                floor_rows = self.floor_walk(floor_tpl, floor_lab, floor_key, floor_p, floor_i)
            floor_cheap = sorted({floor_r for floor_r in floor_rows if floor_r != floor_i and self.onyx_buyable(floor_r) and (self.lumen_price(floor_r) or floor_p) < floor_p},
                                 key=lambda floor_r: (self.lumen_price(floor_r), floor_r))
            if floor_cheap:
                floor_out.append(floor_i + " (" + umber_gnum(floor_p) + "): " + self.w30_rows_text(floor_cheap[:FLOOR_SHOW]) +
                                 ("; that list is complete" if floor_key in floor_st["full"] else "; the list below this price was not read to its end"))
        if not floor_out:
            return ""
        return ("[Cairn listed the category of your cart line from its lowest prices; rows cost less than the line, lowest first] " + " | ".join(floor_out) +
                "\nThe request asks for the lowest price: go up this list from its first row, open or compare a row before carting it, and keep the "
                "lowest-priced one that meets every requirement.")

    @raven_soft(None)
    def floor_offer(self, floor_ck):
        floor_st = self.__dict__["floor_state"]
        floor_wt = self.fjord_template_value()
        floor_line = next((floor_i for floor_i in self.yarrow_ids_cart() if self.indigo_held(floor_i) > 0 and self.lumen_price(floor_i) is not None), None)
        if not floor_wt or floor_line is None or floor_st.get("offers", 0) >= 2 or self.sable_left() - self.umber_reserve() - FLOOR_KEEP < 2:
            return None
        floor_tool, floor_wfix, floor_wf = floor_wt
        floor_sc, floor_props = self.kcap_props(floor_tool)
        floor_lab = (self.fjord_rows.get(floor_line) or {}).get(floor_ck)
        floor_p = self.lumen_price(floor_line)
        if not isinstance(floor_lab, str) or not floor_lab.strip() or floor_p < 2:
            return None
        floor_page = (self.cedar_shapes.get(floor_tool) or {}).get("next_arg")
        floor_fixed = {}
        for floor_k, floor_d in floor_props.items():
            if isinstance(floor_d, dict) and isinstance(floor_d.get("enum"), list) and len(floor_d["enum"]) >= 2:
                floor_other = [floor_v for floor_v in floor_d["enum"] if floor_k in floor_wfix and floor_v != floor_wfix[floor_k]]
                if len(floor_other) != 1:
                    return None
                floor_fixed[floor_k] = floor_other[0]
        floor_cap = self.kcap_ceiling(floor_tool)
        if len(floor_cap) != 1:
            floor_cap = [floor_k for floor_k, floor_d in floor_props.items() if isinstance(floor_d, dict) and floor_k != floor_page and floor_k not in floor_wfix
                         and ("integer" in kestrel_kinds(floor_d) or "number" in kestrel_kinds(floor_d))]
        if len(floor_cap) != 1:
            return None
        floor_c = int(floor_p) - 1 if floor_p == int(floor_p) else int(floor_p)
        floor_cands = [floor_k for floor_k, floor_d in floor_props.items() if isinstance(floor_d, dict) and "string" in kestrel_kinds(floor_d) and "enum" not in floor_d
                       and floor_k not in (floor_wf, floor_page, floor_cap[0]) and floor_k not in floor_wfix and floor_k not in floor_st.setdefault("offered", set())]
        for floor_k in floor_cands:
            if floor_st.get("offers", 0) >= 2:
                break
            floor_st["offered"].add(floor_k)
            floor_a = dict(floor_fixed, **{floor_k: floor_lab, floor_cap[0]: floor_c})
            floor_a, floor_f = amber_args_shape(floor_a, floor_sc)
            if floor_f:
                continue
            floor_st["offers"] = floor_st.get("offers", 0) + 1
            floor_r = self.pebble_env(floor_tool, floor_a)
            if floor_r is None:
                break
            floor_o = floor_r.get("observation")
            self.juniper_observe(floor_tool, floor_o)
            floor_recs = [floor_x for floor_x, _grove_ in self.pebble_of_records(floor_o)]
            floor_ok = (len(floor_recs) >= 2 and all(willow_words(self.thorn_of_label(floor_x)) == willow_words(floor_lab) for floor_x in floor_recs)
                        and all(self.lumen_price(floor_x) is not None and self.lumen_price(floor_x) <= floor_c for floor_x in floor_recs))
            self.raven_trace.append({"kind": "floor_offer", "arg": floor_k, "proved": floor_ok, "rows": len(floor_recs)})
            if floor_ok:
                return self.nectar_template_capped()
        return None

    def floor_walk(self, floor_tpl, floor_lab, floor_key, floor_p, floor_i):
        floor_tool, floor_fixed, floor_dept, floor_cap = floor_tpl
        floor_sc = self.zephyr_schemas.get(floor_tool) or {}
        floor_room = min(FLOOR_STEPS, self.sable_left() - self.umber_reserve() - FLOOR_KEEP)
        floor_c = int(floor_p) - 1 if floor_p == int(floor_p) else int(floor_p)
        floor_c = min(floor_c, self.__dict__["floor_state"]["full"].get(floor_key, floor_c))
        floor_lo, floor_hi_rows, floor_prev_n, floor_sorted = 0, None, None, 0
        floor_caps, floor_counts, floor_rows, floor_used, floor_done = [], [], [], 0, False
        floor_why = "room"
        while floor_used < floor_room and len(floor_caps) < FLOOR_PROBES and floor_c >= 1 and not self.kestrel_finished and not self.pebble_rushed():
            floor_a = dict(floor_fixed)
            floor_a[floor_dept] = floor_lab
            floor_a[floor_cap] = floor_c
            floor_a, floor_f = amber_args_shape(floor_a, floor_sc)
            if floor_f:
                floor_why = "args"
                break
            floor_r = self.pebble_env(floor_tool, floor_a)
            if floor_r is None:
                floor_why = "refused"
                break
            floor_used += 1
            floor_o = floor_r.get("observation")
            self.juniper_observe(floor_tool, floor_o)
            floor_recs = [floor_x for floor_x, _grove_ in self.pebble_of_records(floor_o)]
            floor_n = self.w30_count(floor_tool, floor_o)
            floor_caps.append(floor_c)
            floor_counts.append(floor_n)
            if floor_recs and any((self.lumen_price(floor_x) or 0) > floor_c for floor_x in floor_recs):
                floor_why = "no cap"
                break
            if not floor_recs:
                floor_lo, floor_sorted = floor_c, 0
                if floor_hi_rows is None or floor_hi_rows - floor_lo <= 1:
                    floor_why = "empty"
                    break
                floor_c = (floor_lo + floor_hi_rows) // 2
                continue
            floor_rows += [floor_x for floor_x in floor_recs if floor_x not in floor_rows]
            floor_sorted = floor_sorted + 1 if self.juniper_sorted_price(floor_o) else 0
            if floor_n is None or floor_sorted >= 2 or (floor_prev_n is not None and floor_n >= floor_prev_n):
                floor_why = "no count" if floor_n is None else ("sorted" if floor_sorted >= 2 else "count stands")
                break
            floor_per = max(1, len(floor_recs))
            floor_reach = floor_per * FLOOR_PAGES
            if floor_n <= floor_reach:
                floor_pl = self.delta_paging(floor_tool, floor_o)
                while floor_pl and floor_pl[3] is not None and floor_used < floor_room:
                    floor_a2 = dict(floor_a)
                    floor_a2[floor_pl[2]] = floor_pl[3]
                    floor_a2, floor_f2 = amber_args_shape(floor_a2, floor_sc)
                    if floor_f2:
                        break
                    floor_r2 = self.pebble_env(floor_tool, floor_a2)
                    if floor_r2 is None:
                        break
                    floor_used += 1
                    floor_o2 = floor_r2.get("observation")
                    self.juniper_observe(floor_tool, floor_o2)
                    floor_more = [floor_x for floor_x, _grove_ in self.pebble_of_records(floor_o2) if floor_x not in floor_rows]
                    if not floor_more:
                        break
                    floor_rows += floor_more
                    floor_pl = self.delta_paging(floor_tool, floor_o2)
                floor_done = len(floor_rows) >= floor_n
                floor_why = "complete" if floor_done else "pages"
                if floor_done:
                    self.__dict__["floor_state"]["full"][floor_key] = floor_c
                    self.__dict__["floor_state"].setdefault("rows", {})[floor_key] = list(floor_rows)
                break
            floor_prev_n, floor_hi_rows = floor_n, floor_c
            floor_next = floor_lo + (floor_c - floor_lo) * floor_reach // floor_n
            floor_c = max(floor_lo + 1, min(floor_next, floor_c - 1))
        self.raven_trace.append({"kind": "floor_sweep", "line": floor_i, "caps": floor_caps, "counts": floor_counts, "complete": floor_done,
                                 "rows": len(floor_rows), "steps": floor_used, "stop": floor_why})
        return floor_rows


READON_PAGES = 5
READON_CALLS = 12
READON_KEEP = 10


class ReadOn:
    def w30_after_search(self, pebble_tool, args, onyx_obs):
        readon_txt = super().w30_after_search(pebble_tool, args, onyx_obs)
        return readon_txt + self.readon_after(pebble_tool, args, onyx_obs)

    @raven_soft("")
    def readon_after(self, pebble_tool, args, onyx_obs):
        if len(self.items) < 2 or self.kestrel_finished or self.pebble_rushed() or self.lumen_spend >= AMBER_SOFT or not isinstance(args, dict):
            return ""
        readon_wt = self.fjord_template_value()
        if not readon_wt or readon_wt[0] != pebble_tool or not isinstance(args.get(readon_wt[2]), str) or not args[readon_wt[2]].strip():
            return ""
        if not self.cedar_shapes.get(pebble_tool):
            return ""
        readon_pl = self.delta_paging(pebble_tool, onyx_obs)
        if not readon_pl or readon_pl[3] is None or readon_pl[0] <= readon_pl[1] or args.get(readon_pl[2]) not in (None, "", 0, self.umber_of_low(pebble_tool, readon_pl[2])):
            return ""
        readon_ids = [readon_i for readon_i, _grove_ in self.pebble_of_records(onyx_obs)]
        readon_own = {}
        for readon_i in readon_ids:
            for readon_n in range(1, len(self.items) + 1):
                if self.ember_owns(readon_n, self.thorn_of_label(readon_i)):
                    readon_own[readon_n] = readon_own.get(readon_n, 0) + 1
        if not readon_own:
            return ""
        readon_n = max(readon_own, key=lambda readon_k: (readon_own[readon_k], -readon_k))
        if any(self.indigo_held(readon_i) > 0 and self.ember_owns(readon_n, self.thorn_of_label(readon_i)) for readon_i in self.yarrow_ids_cart()):
            return ""
        if any(self.ember_owns(readon_n, self.thorn_of_label(readon_i)) and self.birch_proves(readon_i, readon_n) for readon_i in list(self.indigo_full)):
            return ""
        readon_st = self.__dict__.setdefault("readon_state", {"words": set(), "lists": {}, "calls": 0, "wide": set()})
        readon_w = frozenset(_INDIGO_WORDRUN.findall(args[readon_wt[2]].lower()))
        readon_total, readon_per = readon_pl[0], max(1, readon_pl[1])
        if readon_total > readon_per * READON_PAGES:
            if readon_n in readon_st["wide"]:
                return ""
            readon_st["wide"].add(readon_n)
            self.raven_trace.append({"kind": "readon_wide", "product": readon_n, "count": readon_total})
            return ("\n[Cairn] This wording matches %d listings and only the first %d can be paged; add a value word of a requirement "
                    "until the count is %d or less, and then every page can be read." % (readon_total, readon_per * READON_PAGES, readon_per * READON_PAGES))
        readon_need = -(-readon_total // readon_per) - 1
        if (readon_w in readon_st["words"] or readon_st["lists"].get(readon_n, 0) >= 3 or readon_st["calls"] + readon_need > READON_CALLS
                or self.sable_left() - self.umber_reserve() - readon_need < READON_KEEP):
            return ""
        readon_st["words"].add(readon_w)
        readon_st["lists"][readon_n] = readon_st["lists"].get(readon_n, 0) + 1
        readon_sc = self.zephyr_schemas.get(pebble_tool) or {}
        readon_new, readon_pages, readon_a = [], 0, dict(args)
        while readon_pl and readon_pl[3] is not None and readon_pages < readon_need and not self.kestrel_finished:
            readon_a = dict(readon_a)
            readon_a[readon_pl[2]] = readon_pl[3]
            readon_a, readon_f = amber_args_shape(readon_a, readon_sc)
            if readon_f:
                break
            readon_r = self.pebble_env(pebble_tool, readon_a)
            if readon_r is None:
                break
            readon_pages += 1
            readon_st["calls"] += 1
            readon_o = readon_r.get("observation")
            self.juniper_observe(pebble_tool, readon_o)
            readon_more = [readon_i for readon_i, _grove_ in self.pebble_of_records(readon_o) if readon_i not in readon_ids and readon_i not in readon_new]
            if not readon_more:
                break
            readon_new += readon_more
            readon_pl = self.delta_paging(pebble_tool, readon_o)
        self.raven_trace.append({"kind": "readon", "product": readon_n, "count": readon_total, "pages": readon_pages, "rows": len(readon_new)})
        if not readon_new:
            return ""
        return ("\n[Cairn read this wording to its end: all %d matches; the further rows] " % readon_total +
                "; ".join(self.w30_rows_text([readon_i]) for readon_i in readon_new))


class MapleEpisode(GoneView, ReadOn, FloorSweep, KnowCap, HuntFresh, WhoseLine, MuteBrief, ChoiceCheck, PeekLine, WareCart, DeemCount, TidyOld, StaleCart, VoidCart, TwiceBar, TellFirst, VigilKey, HeedNotice, TellMet, SABLE_H7, FJORD_G6B, EMBER_G6A, GROVE_G5B, ZEPHYR_G5A, KESTREL_G4B, JUNIPER_G4A, SABLE_G3B, JUNIPER_G3A, BIRCH_E1, WILLOW_E2, UMBER_E3, YARROW_E4, ONYX_E5, WILLOW_E6, SABLE_E7, RAVEN_E8, KESTREL_E9):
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
