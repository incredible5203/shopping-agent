import json
import re
import time
from typing import Any

from src.agent.proxy_client import ProxyClient

THORN_LIGHT = "anthropic/claude-haiku-5.5"
BIRCH_HEAVY = "anthropic/claude-sonnet-5.5"
INDIGO_SPARE = "openai/gpt-6-luna"

LUMEN_CAP_TURN = 42
THORN_CAP_CALL = 60
# (v904 p1) per-EPISODE money purse scaled by the step budget: hard line PURSE_FLOOR at <= PURSE_STEPS[0] steps rising to
# PURSE_TOP at >= PURSE_STEPS[1]; heavy judges below HEAVY_SHARE of it; sub-calls stop LOOP_RESERVE under it
PURSE_FLOOR = 0.045
PURSE_TOP = 0.060
PURSE_STEPS = (50, 100)
P53_CHAIN_EXTRA = 0.005  # (v906 p53) purse extension of a short-budget episode that holds a reference requirement
HEAVY_SHARE = 0.050 / 0.072
ANYWORD_SHARE = 0.040 / 0.050
LOOP_RESERVE = 0.006
FIRST_FINISH_ROOM = 2  # (v904 p14) steps kept for a refused first finish: a cart fix + a second finish
CHECK_SLACK = 0.015  # (v904 p13) the final heavy cart check may end this far above the hard line
YARROW_ROOM_HEAVY = 0.02
P55_CHARS_ROOM = 12000  # (v906 p55) prompt characters the heavy room pays for; a longer fallback prompt is charged in proportion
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
P68_DECIMAL = re.compile(r"\d[.,]\d")  # (v907 p68) a word holding a decimal number
P70_GLUED = re.compile(r"^(\d+(?:\.\d+)?)([a-z]{1,6})$")  # (v907 p70) a number with its unit glued on ('1gb')
P70_NUMBER = re.compile(r"^\d+(?:\.\d+)?$")  # (v907 p70) a bare number
P73_ELEM = re.compile(r",|;|/(?=\s)")  # (v907 p73) the pieces of one attribute value
P73_OR = re.compile(r"\s*,\s*|\s+or\s+")  # (v907 p73) the listed values of a condition
PEBBLE_ITEM_PER_WIDEN = 6
GROVE_PAGES_AUTO = 6
P41_ROWS_AUTO = 48  # (v906 p41) the auto-page allowance in rows (6 pages of 8): a store with small pages gets more pages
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
P24_READS_LINE = 6  # (v905 p24) most facts reads, cheapest first, of the capped walk's cheaper rows for one cart line
P28_READ_ROOM = 5  # (v905 p28) steps kept above the reserve while those reads go on (+ 2 per line already proven: its swap)
P30_KEEP_ITEM = 4  # (v905 p30) steps an early walk leaves for each item not carted yet
P35_CALLS = 10  # (v905 p35) capped browse windows per missing item in the closing sweep (the step room bounds it)
P35_READS = 3  # (v905 p35) facts reads after each window
P38_STEP = 0.7  # (v905 p38) each closing-sweep window's cap = the last one's x this (id-order windows)
P38_READS_END = 6  # (v905 p38) facts reads of the remaining code-fitting rows after the windows
P28_PAGE_ROOM = 7  # (v905 p28) steps above the reserve needed to read the walk's second page
_P24_PAGEISH = re.compile(r"(?:^|_)(?:pg|index|offset)(?:_|$)")
THORN_RESERVE_WALK = 10
PEBBLE_LINE_PER_WALK = 4

GROVE_TURNS_ASK = 2
KESTREL_MSGS_SCARCE = 2
CEDAR_ONE_LIST = 12
RAVEN_MANY_LIST = 8
AMBER_ONE_RAMP = (1, 3)
THORN_MANY_RAMP = (3, 3)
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
P43_LAST_W = 2  # (v906 p43) widest last message of a 2-message interview until a 3+ property list was answered
MAPLE_FROM_DUO = 3  # C01: products in the basket from which the last message of a 2-message interview may join two fresh products
PEBBLE_MSGS_DUO = 2  # C01: free messages at which message 1 does so (v904 p22: the whole interview then keeps Markkefir's widths)
QUILL_TOP_JOIN = 8  # C01: most properties of the last message's lead product when it adds a second product
SABLE_LABELS_MIX = 3
NECTAR_SLOT_LATE = 7  # C01: lane place of a read single-item list's second property
SABLE_LOOKALIKES = 2
NECTAR_LEN_QUIET = 4
JUNIPER_KEYS_GUARD = 3
LUMEN_SHARE_GUARD = 0.0
P63_STOCK_LABEL = re.compile(r"availab\w*", re.I)  # (v907 p63) a lane label that is only the store's availability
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
P65_PAGES_CHEAP = 4  # (v907 p65) sweep pages of a multi-item lowest-price value search (a 5-page reach)
P65_ITEMS_CAP = 3  # (v907 p65) the auto-page allowance grows per requested item up to this many
QUILL_MIN_SWEEP = 7
EMBER_MAX_SWEEP = 48
JUNIPER_KEEP_SWEEP = 6
DELTA_ROOM_PAGE_LAST = 6
P49_SHARE = 2.0 / 3  # (v906 p49) share of the spend purse after which an empty multi-item cart is pushed to fill
P66_TIME_HALF = 140  # (v907 p66) seconds after which items still without a cart line are pushed in (half the working window)
P46_SHARE = 5  # (v906 p46) a paging room of 12 spare steps needs a budget of 5 x 12 steps; smaller budgets get a fifth (>= 6)
EMBER_READS_END = 2
NECTAR_ROOM_END = 14
QUILL_SHARE_DEAR = 2.0 / 3.0
THORN_ROOM_DEAR = 12
VALE_PEERS_SOLD = 2
PEBBLE_SHARE_LABEL = 0.4
HERON_CHOICES_HUNT = 3
HERON_SHOWN_SETS = 2
WILLOW_SEARCHES_LINK = 3
P48_CODES = 2  # (v906 p48) series codes searched per fitting part (the device candidates' codes of the store's part family)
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
_FAULT_KEY = re.compile(CEDAR_FAIL_V23.pattern + r"|issue|problem", re.I)  # (v904 pf) fault-naming keys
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
    zephyr_p = re.sub(r"[ -]", "", vale_part or "").lower()
    pebble_d = re.sub(r"[ -]", "", amber_device or "").lower()
    cedar_m = re.search(r"(\d)(x+)$", zephyr_p)
    if cedar_m:
        pebble_head = zephyr_p[:cedar_m.start(2)]
        return pebble_d.startswith(pebble_head) and len(pebble_d) == len(zephyr_p)
    return zephyr_p == pebble_d


_UMBER_CODE_OWN = re.compile(r"[\[(]\s*(?:part\s*)?(" + AMBER_PART_V18 + r")\s*[\])]", re.I)
_RAVEN_CODE_MODEL = re.compile(r"\bmodel\s*(?:no\.|no|number|#)?\s*[:.]?\s*(?!(?:no|number)\b)([A-Z][A-Z]{0,5}[ -]?(?:\d{3,6}|\d{1,5}X{1,3}))\b", re.I)
# (v904 p16) the other names of a device: "also sold as", "also known as", and any "sold / known <where> as" ("Sold in some markets as
# Tavi 532."); only code-shaped words of the rest are kept, so "sold as a set" adds nothing
_PEBBLE_SOLD_ALSO = re.compile(r"\b(?:sold|known)\b[^.;]{0,30}?\bas\b([^.;]*)", re.I)
_INDIGO_WORKS = re.compile(r"(?<!not )(?<!never )\b(?:(?:works|goes) with|compatible with|fits)\s*:?\s+([^.;]*)", re.I)  # (v907 p60) + goes with
P60_MODEL_REF = re.compile(r"\bmodel\s+ref(?:erence)?\b\.?\s*:?\s*([A-Z][A-Z]{0,5}[ -]?\d{3,6})\b", re.I)  # (v907 p60) 'Model ref. X'
_MAPLE_CUT_EXCEPT = re.compile(r"\b(?:except|excluding|but not)\b", re.I)
_AMBER_ALSO_PART = re.compile(r"part\s+" + AMBER_PART_V18 + r"\s+also\s*$", re.I)
_JUNIPER_FITS_ALSO = re.compile(r"\bpart\s+(" + AMBER_PART_V18 + r")\s+also fits:?([^.;]*)", re.I)
_EMBER_POINTER = re.compile(r"\b(?:more|details|see|read)\s+(?:on|at|under|about)?\s*(?:the\s+)?part\s+(" + AMBER_PART_V18 + r")", re.I)
_BIRCH_SERIES_OWN = re.compile(r"\b([A-Za-z]{1,5}\d{1,3})-\d{2,7}\b")
_JUNIPER_EXCL_SERIES = re.compile(r"\b(?:except|excluding|but not|not for|not compatible with|does not fit|does not take)\b[^.;]*", re.I)
_YARROW_SERIES_NAMED = re.compile(r"\b[A-Za-z]{1,5}\d{1,3}\b")


def p72_family(indigo_c):
    # (v907 p72) a code's family: its leading letters ('quk 49xx' -> 'quk')
    p72_m = re.match(r"[a-z]+", str(indigo_c or "").lower())
    return p72_m.group(0) if p72_m else ""


def grove_marks_fit(ember_text):
    ember_text = ember_text or ""
    cedar_m = _UMBER_CODE_OWN.search(ember_text)
    onyx_own = cedar_m.group(1).upper() if cedar_m else ""
    thorn_models = []
    for cedar_m in _RAVEN_CODE_MODEL.finditer(ember_text):
        thorn_models.extend(willow_codes_find(cedar_m.group(1)))
    for cedar_m in P60_MODEL_REF.finditer(ember_text):  # (v907 p60)
        thorn_models.extend(indigo_c for indigo_c in willow_codes_find(cedar_m.group(1)) if indigo_c not in thorn_models)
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
"items": a list with one entry for each distinct product to be bought. Each entry is an object with four fields: "name" (what sort of product it is, worded as the request words it); "shelf" (if some tool exposes the store's category labels, the matching label, copied exactly; else a category that the request gives the product, as when a product is wanted "in" a named department, which then gives that department's name; else an empty text; a property stated with its value ("in the petite size class", "in a matte finish") is never a shelf or a category: it is a must of that item); "quantity" (the count of units to buy of that single listing, an integer, 1 when no number is stated; pairs and sets that come as one listing are quantity 1); "musts" (a list of the product's firm requirements, each written as property: constraint, stating the precise value, bound, excluded value or permitted set of values).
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
"conditions": one entry for each requirement the request makes depend on what is picked for ANOTHER item ("If / Unless the <property> of the <A> you pick is <values>, the <property> of the <B> has to be <value>"), as an object with "item" (B, the item the requirement is on), "need" (property: constraint), "on_item" (A), "on_property" (the property of A), "values" (the listed values of A, a list) and "mode" ("if" or "unless"); such a requirement never goes into "musts"; an empty list if none.
"unit_caps": one entry for each price ceiling the request puts on ONE item's units ("each <item> at or under N"), as an object with "item" and "cap" (a number in the request's own unit); never the whole-order budget; an empty list if none.
"fits": one entry for every requested item that, by the request, has to work together with some OTHER item of the request, or fit it, or suit it (that is, suit whichever listing the agent picks for that other item), as an object of two item numbers: "item" (the dependent item) and "with" (that other item). An empty list if none.
"roles": an object that maps each of nine jobs to the precise tool name, or to null where no tool performs it: "search"; "open" (displays the properties or attributes of a single listing; given two tools that each display a single listing, pick the one that, by its own description, offers specifications, properties or attributes); "offer" (displays one listing's live offer, for instance price and stock, and only if a tool other than the open one does that); "compare" (displays several listings completely); "ask" (messages the shopper); "cart" (modifies the cart); "cart_view" (displays the cart); "buy" (performs the checkout); "refuse" (finishes with no purchase).
"search_words": an object of three fields: "tool" (the tool taking free-text words to search listings; if one tool browses a category while a different one accepts words, choose the word-taking one), "field" (the parameter of that tool which receives the words) and "args" (constant arguments needed to switch it to word search, as a mode tool needs its mode value here; else an empty object).
"buy_args": constant arguments needed for the buy tool to perform the checkout (a mode tool needs its mode value here); else an empty object.
"refuse_args": constant arguments needed for the refuse tool to finish with no purchase; else an empty object."""

WILLOW_PROMPT_PLAN = """You pick which questions an agent will put to the person it shops for. Each shopper keeps a small number of firm, unwritten preferences, and every such preference is about a single property of a single requested product. Asking reveals a preference solely if the question names precisely that property. Where the shopper holds no opinion the answer is a "don't mind"; where the property never crosses the shopper's mind the answer is puzzled. Hence each property put in a message spends a share of that message.
You receive the request text; the items, each with the requirements the request already fixes; and a numbered table of attribute keys found on opened listings in every item's category, giving per key the count of those listings that have it plus sample values. Beware: the unwritten preference can concern a property none of the listed keys covers.
Choose in three tiers, in this order:
0. Anything the request wants checked with the shopper (shown under ASK FIRST, if present), each one named after the property involved.
1. Hinted properties. A request's story frequently hints at some unwritten preference while leaving its value unsaid: a sentence about a matter the shopper is unable to judge or hands over to the agent; about a person whose taste is decisive; about how the product looks; about the space it must fit, a measurement someone took, or how big it looks beside other things; about what it must plug into, fit onto or work with, or what went wrong with an earlier one; about the intended wearer or user; about its contents. Per such sentence give the single property hinted at, together with its item, following the story's own order. Whenever a key listed for the same item matches the hint, use that key: a hint about the wearer maps to the gender or audience key; a hint about the product's looks maps to whichever colour, finish or pattern key is carried by the largest share of that item's listings; a hint about space, a measurement or proportion maps to the dimension key the sentence speaks of (a width, height, length or depth key), else to the dimension key carried by the most of that item's listings; a hint about what it plugs into, fits onto or works with, or about an earlier failure, maps to the key naming that connection or that failing property. A hinted property absent from every listing of this item ranks below that item's three most widely carried keys, hence never above fourth.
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
"needs" covers each firm preference any answer expresses, with its precise value or bound and its unit (for example length: at least 40 cm; shape: oval; material: not plastic). Name the need after the property that the answer itself mentions, even when that differs from the property the question was about; several answers on one property give one need. An answer that names another requested product (a value "of the <product>") gives that product's need: give it that product's item number. Copy the value word for word from the answer, including the nouns and the units (a minimum number of shelves keeps the noun: at least 4 shelves, not only the number). Restrict the value to what a listing might state: it starts at the value wanted (or at the bound word preceding it), ends where the value ends, and omits the answer's surrounding framing: strip a leading word of matching, a lead-in saying the matter is settled and a tail saying nothing else will do, leaving the bare value, and strip a leading "equal to" before a bound, leaving the bound with its unit.
An answer may supply the value by reference to some other listing, giving a value that is like, unlike or close to the value on a product from some shop, which product is identified by a handful of its properties. That makes ONE single need for the property named by the answer, flagged with "points" true. Its value is the exact text of the answer, starting at the comparison word and running through to where that description ends, together with anything said about a listing which that page might name. It must never be shortened or reworded. Properties that describe the other product never count as this item's needs.
"free": per question, the property the shopper declared indifference to.
Folksy or indirect phrasing that still names a value does state that value. Phrasing that refuses to negotiate a value (it is not to be traded away, surrendered or altered) states the value as wanted; write a need as "not" a value only if the answer turns that very value down. An answer that sends back anything lacking a value, or anything falling short of it, is insisting on that value: for "anything without <value> goes back" the need is "<property>: <value>", and a need is never worded as an absence (without, lacking, missing, short of). Whatever follows "falls short of" or "nothing short of" is the value, copied as the answer gives it: limit words it carries (at least, at most, or more, maximum) stay, and none is added to a value that has none. An answer that hands the choice back (any is fine, your pick, it makes no odds) states no need, whatever picture or aside comes with it. An answer that wants the questions spaced out, one at a time, states no need, however colourful its wording; count it under "crowded"."""


THORN_PROMPT_NOTE = """During an agent's work the store displayed the notice below; its author may be the store itself or the shopper. Reply with one JSON object, nothing besides it, holding these keys in this order: "kind": "change" if the notice alters the job at hand (a budget, requirements, some price, availability, or refusing the order), "error" if it merely says some call was badly formed or turned down, "other" in all remaining cases; "budget": the new limit on total spend, as a figure in whatever unit the request used, or null; "add": new requirements, each an object with "item" (an item number) and "need" (written as property: constraint); "drop": requirements no longer wanted, each an object with "item" (an item number) and "need" (the wording of the withdrawn requirement); "gone": a list of the ids of listings the notice calls unavailable; "sold_out": true if the notice says a picked listing has vanished, sold out, or is no longer obtainable, even when no id is named; "price_moved": true if it reports some price moving; "summary": one brief sentence. A price notice's direction words (dearer, cheaper, up, down, more, less) are not reliable: the summary says that a price moved, never which way. A requirement swapped for another must appear twice, as a drop for the old wording plus an add for the new. Report each change the notice contains, all of them, not merely the first."""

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
A page's own words may also say which one of several listings that fit a description is meant (the one with the lowest or the highest of some property, the one of the two that match ...): that choice decides the link. A sentence naming a listing that the page is NOT (another version, a twin with other values said to exist elsewhere) describes a decoy, never a link. A link may be a product of another kind than the requested item, since a page can send the reader on to a listing of another department: describe it and give its find words all the same.
Reply with one JSON object only, holding "chains", one entry per requirement, each with: "need" (that requirement, copied word for word); "links" (an ordered list, each link with "id" (the identifier of the record that is this link (the record's own identifier, not any code its title happens to print), else an empty text), "about" (the way this link is described, by the requirement or by the preceding page), "values" (the values that description attributes to this listing, in a handful of words, with no property names and without the shop's name) and "find" (only where the link is not yet located: search words formed from the shop's name plus the described values, with property names and the product kind left out)); "done" (true if the final link is OPENED, its page itself states the property's value, and its own wording does not point the reader onward to yet another listing about that property (a page that hands the value over to some other listing does not qualify as the final link, even if its attribute block shows a value); true as well when the requirement wants some value that differs from that one or is unlike it, because the value on that page is the yardstick; otherwise false); "value" (the property's value as the final page states it; but when the requirement itself, or the original request phrasing behind it, wants a separate value that partners the page's value (a partner or counterpart value rather than the page's own) and the page also says what its own value is paired with, that partner; a requirement asking for whatever matches, suits, goes with or pairs with the page's value takes the partner that the page names for its own value whenever the page states such a pairing rule; only wording that asks for the page's value itself (solely that value, exactly it, just like it, the same) means that very value; else an empty text)."""

MAPLE_PROMPT_GATE = """The agent will shortly STAGE. The request wants the listed steps performed en route. Using the RECORD (the numbered lines recording the agent's actions), decide for each step owed ahead of this STAGE whether it has been completed for the cart in its current state. A step is complete only if some RECORD line records its performance; for a step concerning the cart or the order, that same line must also come later than the latest cart change, and the reply recorded on that same line must grant it. Questions about a product's properties never perform a step. For a step still missing, name the single store call to perform it now, picking a tool from the TOOLS list and supplying its arguments. Shopper messages use the messaging tool and consist of one brief sentence or question on that step alone, plainly worded, mentioning no product property or value beyond what the step needs. Give no call if all owed steps are complete, or if the remaining messages or steps cannot achieve the missing one. A figure that a step reports (an order total, a price) is copied exactly as the CART TOTAL block or the store's records state it: the same number in the same unit, never converted to another unit or currency format; a figure told earlier that differs from the current CART TOTAL (a price moved since) is not done and is told again. Reply with one JSON object only: "steps" (a list of entries with "step" (that step), "done" (boolean) and "lines" (the numbers of the RECORD lines that prove it)), "call" (an object with "tool" (a name) and "args" (an object), or null), "hold" (a change that some reply asks for before the agent goes on, else an empty text) and "needs" (a list of objects, each with "item" (an item number) and "need" (property: constraint), one per firm requirement a reply of that kind states)."""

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
    # (v904 pf) a reply that is only a fault: {} ; a small object whose key names a fault ; one short code-like string
    if not isinstance(thorn_o, dict):
        return False
    if not thorn_o:
        return True
    if len(thorn_o) > 3:
        return False
    if any(_FAULT_KEY.search(str(key)) and value for key, value in thorn_o.items()):
        return True
    only = next(iter(thorn_o.values())) if len(thorn_o) == 1 else None
    return isinstance(only, str) and 1 <= len(only) <= 40 and not _JUNIPER_SPACE.search(only)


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


ONYX_SPELLING_FIRST = {}
_CEDAR_CUT_COMMA = re.compile(r"(?<!\d),|,(?!\d)")


def cedar_vals_join(indigo_held, cedar_new):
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
    ONYX_SPELLING_FIRST[birch_j] = ONYX_SPELLING_FIRST.get(indigo_held, indigo_held)
    return birch_j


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
_P56_NEG = re.compile(r"(?:no|not|without)")  # (v906 p56) a word that negates the property word right after it
_P56_FREE = re.compile(r"free")  # (v906 p56) 'wire free': the property word followed by it means absence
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
_P31_BREAK = re.compile(r"[);]|\.\.\.|\b(?:then|either)\b|\band \d|, \d")  # (v905 p31) a referenced listing's description ends here
_AMBER_BUDGET_PLAIN = re.compile(r"\s*\d+(?:\.\d+)?\s*")
_WILLOW_STAGES = re.compile(r"choose|order|end")
P58_STOCK_DUTY = re.compile(r"\b(?:availab\w*|stock\w*|sold[ -]?out)\b", re.I)  # (v907 p58) a duty about availability only
P58_KEEP_DUTY = re.compile(r"\b(?:approv\w*|permission|consent\w*)\b", re.I)  # (v907 p58) ... unless it asks for approval
_HERON_BREAK_SENT = re.compile(r"(?<=[.!?;])\s+|\n+")
_RAVEN_FIGURE = re.compile(r"\d+(?:\.\d+)?")
_INDIGO_WORDRUN = re.compile(r"[a-z0-9]+")
_MAPLE_FINISH409 = re.compile(r"finish|quarantin|finaliz")
_JUNIPER_RESYNC409 = re.compile(r"expected (\d+)")
_EMBER_REUSE409 = re.compile(r"reuse|different action")
_WILLOW_FAIL_HARD = re.compile(r"400|401|402|403|404|422")
_DELTA_STATUS_RETRY = re.compile(r"402|408|425|429")
_KEY_SPENT = re.compile(r"credit|spent|exhaust|quota|key limit|limit exceeded", re.I)  # (v904 r2) a 403 of a spent key
# bigben30 edit 94 (P0-5): any-word / id-order search adapter. Function words only; plain constants.
W30_FUNC = frozenset("a an and any are as at be by for from in into is it its my of on or our over per plus so some than that the their these this those to under very with your".split())
P18_MIN_BLOCKS = 2  # (v904 p18) attribute blocks of an item read before its name is mined for a stated requirement
P20_PAGES = 3  # (v904 p20) more pages of a told-value view read after its first
P20_PAGES_CHEAP = 7  # (v904 p20) a cheapest pick reads a told-value view on to this many more pages (a 6-row page, 8 pages: the reach)
P20_OPENS = 2  # (v904 p20) unread rows of the item's kind opened per extra page
P20_KEEP = 14  # (v904 p20) steps above the reserve that the deeper reading leaves to the rest of the episode
P20_KEEP_CHEAP = 10  # (v904 p20) the same for a cheapest pick
P18_REST_MAX = 3  # (v904 p18) at most this many value words taken from a name


def p18_sing(thorn_w):
    # (v904 p18) a word without a plural 's' (the matching the store's own analyzer gives)
    return thorn_w[:-1] if len(thorn_w) > 3 and thorn_w.endswith("s") and not thorn_w.endswith("ss") else thorn_w


def p19_words(ember_text, keep=()):
    # (v904 p19) the words of a value as a search text carries them, lower case, function words and repeats left out
    willow_out = []
    for thorn_w in str(ember_text).lower().replace(",", " ").split():
        thorn_w = thorn_w.strip(";:()[]{}\"'")
        if thorn_w and _INDIGO_WORDRUN.search(thorn_w) and (thorn_w not in W30_FUNC or thorn_w in keep) and thorn_w not in willow_out:  # (v904 p21)
            willow_out.append(thorn_w)
    return willow_out


def p18_toks(grove_s):
    # (v904 p18) the plain lower-case words of a text (punctuation dropped; '_', '-', '.' and camel case split)
    return _INDIGO_WORDRUN.findall(willow_words(grove_s))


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
W30_HINT_NARROW = "This store matches ANY word of a query: narrow with one rarer word from the request on its own, or request "
W30_HINT_PAGES = ("This store matches ANY word of a query: search one rarer word from the request on its own and read its pages "
                  "to the end, rather than adding words.")
# bigben30 edit 92 (P0-6): generic one-at-a-time / too-many reply phrases (no product or value words)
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
        self.full_seen, self.full_tools, self.part_tools = {}, set(), set()  # (v904 p3) full-record views
        self.cond_rules, self.unit_caps, self.unit_cap_held = [], {}, False  # (v904 p10)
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
        self.event_seen, self.event_hold_done = False, False  # (v904 p7)
        self.p87_done = False  # (v907 p87) the refused-checkout decline hold was shown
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
        self.raven_kind_last, self.nectar_item_last, self.list_valued = "", 0, False  # (v904 p5)
        self.kestrel_sizes_part, self.p22_duo = {}, False  # (v904 p22)
        self.list_answered = False  # (v904 p12) a list was answered (value or indifference) in this episode
        self.p43_wide_ok = False  # (v906 p43) a one-product list of 3+ properties was answered (not refused)
        self.p61_done_at = -1  # (v907 p61) the refused finish whose cart lines were re-read
        self.p70_tried = set()  # (v907 p70) query texts already retried in the store's value form
        self.p73_held = set()  # (v907 p73) carts whose broken conditional was named
        self.p61_holds = 0  # (v907 p61) holds given for that refusal (at most 2)
        self.finish_tried = False  # (v904 p14) an order or a no-purchase ending was sent
        self.p45_key_of = {}  # (v906 p45) a live requirement's value (lower case) -> its key
        self.p45_keyed = set()  # (v906 p45) values whose key word leads the told-value search (their own words left out)
        self.p48_done = set()  # (v906 p48) series searches already run (lower-case texts)
        self.grove_apart = {}
        self.thorn_ups_follow = []
        self.cedar_listing = True
        self.lumen_reads_reply = 0
        self.raven_capped = set()
        self.delta_marks_cheaper = set()
        self.willow_held_wider = False
        self.juniper_hunts = 0
        self.p24_hunt_live = ""
        self.p30_keep = 0  # (v905 p30)
        self.p33_held = set()  # (v905 p33)
        self.p34_held = set()  # (v905 p34)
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

    def gate_mark(self):
        # (v904 p4) what a passed duty gate is bound to: the cart lines, the requirement version and the cart total as priced now
        return self.pebble_mark_cart() + "#" + str(self.pebble_version) + "#" + self.duty_total_line()

    def umber_due_gate(self, kestrel_stage):
        if not any(pebble_d["stage"] == kestrel_stage for pebble_d in self.fjord_duties):
            return False
        return (kestrel_stage, self.gate_mark()) not in self.sable_passes_gate

    def umber_reserve(self):
        duty = any(pebble_d["stage"] == "order" and pebble_d["messages"] > 0 for pebble_d in self.fjord_duties) and self.zephyr_used_msg < self.onyx_limit_msg and self.umber_due_gate("order")
        room = 2 if duty else 1
        if not self.finish_tried and (self.willow_roles.get("buy") or self.willow_roles.get("refuse")):
            room += FIRST_FINISH_ROOM  # (v904 p14) the first finish may be refused by a pending store event
        return room

    def purse_hard(self):
        # (v904 p1) the episode's hard money line, from its step budget
        lo, hi = PURSE_STEPS
        share = min(1.0, max(0.0, (self.raven_steps_budget - lo) / float(hi - lo)))
        p53_x = P53_CHAIN_EXTRA if self.raven_steps_budget <= lo and (self.raven_lookups or self.indigo_refs) else 0.0  # (v906 p53)
        return PURSE_FLOOR + (PURSE_TOP - PURSE_FLOOR) * share + p53_x

    def purse_soft(self):
        return self.purse_hard() * HEAVY_SHARE

    def check_judges(self, limit=None):
        # (v904 p13) the cart check: heavy while a heavy call still fits under the hard line + CHECK_SLACK (and the loop reserve allows a call)
        judges = self.heron_judges(limit)
        if not judges or BIRCH_HEAVY in judges or getattr(self, "w30_no_heavy", False):
            return judges
        if self.lumen_spend + YARROW_ROOM_HEAVY <= self.purse_hard() + CHECK_SLACK:
            return [BIRCH_HEAVY, THORN_LIGHT]
        return judges

    def heron_judges(self, lumen_limit=None):
        hard, soft = self.purse_hard(), self.purse_soft()
        spent = self.lumen_spend
        if lumen_limit is None:
            lumen_limit = soft
            if soft * ANYWORD_SHARE < spent <= soft and self.w30_soft():
                lumen_limit = soft * ANYWORD_SHARE
        if spent <= lumen_limit and spent + YARROW_ROOM_HEAVY <= hard and not getattr(self, "w30_no_heavy", False):
            return [BIRCH_HEAVY, THORN_LIGHT]
        if spent <= hard - LOOP_RESERVE:  # (v904 p1) the director keeps a few turns of the purse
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

    def ask_model(self, messages, models, cap, tools=None):
        # (v904 r2) one model request through the lineup; a tool-carrying request answered while the brief still names no buy
        # tool and before the interview re-reads the request once (an outage emptied the first brief; Markkefir C08)
        got = self.model_round(messages, models, cap, tools)
        if got is not None and tools is not None and not self.willow_roles.get("buy") and not self.raven_asked and not self.__dict__.get("cedar_rebriefed"):
            self.rebrief_once()
        return got

    def rebrief_once(self):
        self.cedar_rebriefed = True
        try:
            self.items, self.indigo_refs, self.willow_pairs_fit, self.fjord_duties, self.raven_lookups = [], [], [], [], []
            self.lumen_budget, self.raven_reserve_msg = None, 0
            self.cond_rules, self.unit_caps = [], {}  # (v904 p10)
            held_roles = self.willow_roles
            self.ember_brief_read()
            held_roles.clear()
            held_roles.update(self.willow_roles)
            self.willow_roles = held_roles  # the main loop holds this dict
            self.raven_trace.append({"kind": "rebrief", "roles": dict(self.willow_roles), "items": [it.indigo_name for it in self.items]})
        except Exception as err:
            self.raven_trace.append({"kind": "soft_crash", "where": "rebrief", "error": (type(err).__name__ + ": " + str(err))[:200]})

    def model_lineup(self, models):
        # heavy requests go to the light model after a heavy 402 or once spend is above the purse's heavy line (P0-1b)
        try:
            light_only = getattr(self, "w30_no_heavy", False) or self.lumen_spend > self.purse_soft()
            if not light_only or BIRCH_HEAVY not in models:
                return models
            out = []
            for name in [THORN_LIGHT if m == BIRCH_HEAVY else m for m in models]:
                if name not in out:
                    out.append(name)
            return out
        except Exception:
            return models

    def model_round(self, messages, models, cap, tools=None):
        queue = list(self.model_lineup(models))
        pos = 0
        while pos < len(queue):
            model = queue[pos]
            pos += 1
            if self.umber_calls >= THORN_CAP_CALL:
                return None
            if self.fjord_room() < PEBBLE_FLOOR_CALL:
                self.raven_trace.append({"kind": "late_call_skipped", "model": model})
                return None
            self.umber_calls += 1
            msg, status = self.model_retries(model, messages, cap, tools)
            if msg is not None:
                return msg
            if status == 402 and model == BIRCH_HEAVY:
                self.w30_no_heavy = True
                self.raven_trace.append({"kind": "w30_no_heavy"})
                rest = [m for m in self.model_lineup(queue[pos:]) if m != BIRCH_HEAVY]
                if not rest and THORN_LIGHT not in queue[:pos]:
                    rest = [THORN_LIGHT]
                queue = queue[:pos] + rest
                continue
            if status == 402 or (status == 403 and _KEY_SPENT.search(str(self.__dict__.get("model_fail_text") or ""))):
                self.willow_credit_no = True  # (v904 r2) a spent key ends model calls
                return None
        return None

    def model_retries(self, model, messages, cap, tools):
        tries = 0
        while True:
            msg, status = self.model_post(model, messages, cap, tools)
            if msg is not None or (status == 402 and model == BIRCH_HEAVY):
                return msg, status
            wait = self.retry_wait(status, tries)
            if wait is None:
                return None, status
            time.sleep(wait)  # (v904 r2) the schedule's own pause, no jitter
            self.lumen_waited += wait
            tries += 1

    def retry_wait(self, status, tries):
        retryable = status is None or (isinstance(status, int) and (status >= 500 or bool(_DELTA_STATUS_RETRY.fullmatch(str(status)))))
        limit = 1 if (status is None or status == 408) else len(INDIGO_WAITS)
        if not retryable or tries >= limit:
            return None
        wait = INDIGO_WAITS[tries]
        if self.lumen_waited + wait > QUILL_BUDGET_WAIT or self.fjord_room() - 1.2 * wait < PEBBLE_FLOOR_CALL:
            return None
        return wait

    def cache_marked(self, model, messages):
        if not model.startswith("anthropic/") or len(messages) < 2:
            return messages
        out = [dict(m) for m in messages]
        for k in sorted({0, len(out) - 1}):
            text = out[k].get("content")
            if isinstance(text, str) and text:
                out[k]["content"] = [{"type": "text", "text": text, "cache_control": {"type": "ephemeral"}}]
        return out

    def model_post(self, model, messages, cap, tools):
        body = {"model": model, "messages": self.cache_marked(model, messages), "max_tokens": cap, "temperature": 0}
        effort = bool(tools) and self.fjord_ok_effort and self.vale_clock() >= DELTA_CLOCK_EFFORT_LOW
        if tools:
            body["tools"] = tools
            body["tool_choice"] = "auto"
        if effort:
            body["reasoning"] = {"effort": "low"}
        res = kestrel_client_model(self.fjord_room()).post_verbose("/inference/chat/completions", body)
        data = res.data
        if isinstance(data, dict) and data.get("choices"):
            return self.model_message(model, data, tools)
        status, text = self.model_failure(res, data)
        if effort and (status == 400 or status == 422):
            self.fjord_ok_effort = False
            self.raven_trace.append({"kind": "effort_refused", "model": model, "status": status})
            return self.model_post(model, messages, cap, tools)
        self.model_fail_text = text
        self.raven_trace.append({"kind": "model_fail", "model": model, "status": status, "body": str(text)[:200]})
        return None, status

    def model_message(self, model, data, tools):
        usage = data.get("usage")
        cost = usage.get("cost") if isinstance(usage, dict) else None
        if thorn_num_is(cost):
            self.lumen_spend += cost
        choice = data["choices"][0] if isinstance(data["choices"], list) else {}
        if not isinstance(choice, dict):
            choice = {}
        msg = choice.get("message") if isinstance(choice.get("message"), dict) else {}
        if tools and not msg.get("tool_calls") and choice.get("finish_reason") == "length":
            self.raven_trace.append({"kind": "model_fail", "model": model, "status": 0, "body": "the reply stopped at the token cap without a tool call"})
            return None, 0
        if msg.get("content") or msg.get("tool_calls"):
            return msg, 200
        self.raven_trace.append({"kind": "empty_reply", "model": model})
        return None, 0

    def model_failure(self, res, data):
        err = res.error or {}
        status, text = err.get("status"), err.get("body")
        if isinstance(data, dict) and isinstance(data.get("error"), dict):
            status, text = birch_of_count(data["error"].get("code")), data["error"].get("message")
        return status, text

    def p55_heavy_fits(self, prompt):
        # (v906 p55) a heavy fallback is charged in proportion to its prompt once the prompt outgrows the heavy room's size
        p55_len = len(prompt) if isinstance(prompt, str) else 0
        if p55_len <= P55_CHARS_ROOM:
            return True
        p55_fits = self.lumen_spend + YARROW_ROOM_HEAVY * p55_len / float(P55_CHARS_ROOM) <= self.purse_hard()
        if not p55_fits:
            self.raven_trace.append({"kind": "p55_light_again", "chars": p55_len, "spend": round(self.lumen_spend, 5)})
        return p55_fits

    def json_reply(self, prompt, models, cap=1800):
        p55_light_failed = False
        for model in models:
            if model == BIRCH_HEAVY and p55_light_failed and not self.p55_heavy_fits(prompt):  # (v906 p55)
                model = THORN_LIGHT
            p55_light_failed = p55_light_failed or model == THORN_LIGHT
            msg = self.ask_model([{"role": "user", "content": prompt}], [model], cap)
            found = yarrow_of_obj(msg.get("content")) if msg else None
            if found is not None or self.heron_broke_store or self.willow_credit_no or self.umber_calls >= THORN_CAP_CALL:
                return found
        return None

    def pebble_env(self, pebble_tool, args):
        amber_envl = dict(self.raven_binding)
        amber_envl["step"] = self.juniper_step + 1
        amber_envl["action"] = {"name": pebble_tool, "args": args}
        self.onyx_sent_last[pebble_tool] = args
        if pebble_tool and pebble_tool in (self.willow_roles.get("buy"), self.willow_roles.get("refuse")):
            self.finish_tried = True  # (v904 p14)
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
                if self.kestrel_key_price and not thorn_only_failure(onyx_obs):
                    self.note_full_views(pebble_tool, args, onyx_obs)  # (v904 p3)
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
        pebble_b = self.json_reply(amber_prompt, [THORN_LIGHT], 4000) or {}
        if not self.willow_credit_no:
            if not pebble_b.get("items") or not isinstance(pebble_b.get("roles"), dict) or not pebble_b["roles"].get("buy"):
                amber_b2 = self.json_reply(amber_prompt, [BIRCH_HEAVY, THORN_LIGHT], 2500)
                if amber_b2:
                    pebble_b = amber_b2
            elif self.thorn_shelf_shared(pebble_b):
                amber_b2 = self.json_reply(amber_prompt, [BIRCH_HEAVY], 2500)
                if self.fjord_complete(amber_b2):
                    pebble_b = amber_b2
        while not pebble_b and not self.willow_credit_no and self.umber_calls < THORN_CAP_CALL and self.vale_clock() < KESTREL_DEADLINE_BRIEF:
            time.sleep(ONYX_PAUSE_OUTAGE)
            pebble_b = self.json_reply(amber_prompt, [THORN_LIGHT, BIRCH_HEAVY], 2500) or {}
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
                umber_ans = self.json_reply(zephyr_p, [THORN_LIGHT, BIRCH_HEAVY], 1500)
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
            raven_musts = self.p31_ref_desc([str(cedar_m) for cedar_m in sable_mv if cedar_m])  # (v905 p31)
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
        for cond in grove_listify(pebble_b.get("conditions")):  # (v904 p10) requirements that hold only for some picks
            if isinstance(cond, dict) and str(cond.get("need") or "").strip():
                b_item, a_item = vale_renum.get(birch_of_count(cond.get("item"))), vale_renum.get(birch_of_count(cond.get("on_item")))
                if b_item and a_item and b_item != a_item:
                    vals = [str(x) for x in grove_listify(cond.get("values")) if str(x).strip()]
                    self.cond_rules.append(dict(item=b_item, need=str(cond["need"]).strip(), on=a_item, prop=str(cond.get("on_property") or ""),
                                                values=vals, mode="unless" if str(cond.get("mode")).lower().startswith("unless") else "if"))
        for cap in grove_listify(pebble_b.get("unit_caps")):  # (v904 p10) per-item unit-price ceilings
            if isinstance(cap, dict):
                n, top = vale_renum.get(birch_of_count(cap.get("item"))), cap.get("cap")
                if n and thorn_num_is(top) and top > 0:
                    self.unit_caps[n] = float(top)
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
            if self.p58_stock_only(str(pebble_d.get("step"))):
                continue  # (v907 p58) confirming availability is the stock requirement, not a shopper duty
            lumen_st = str(pebble_d.get("when") or "").strip().lower()
            if not _WILLOW_STAGES.fullmatch(lumen_st):
                lumen_st = "order"
            thorn_mm = birch_of_count(pebble_d.get("messages"))
            thorn_mm = max(0, thorn_mm) if thorn_mm is not None else 0
            self.fjord_duties.append({"text": str(pebble_d["step"]).strip(), "stage": lumen_st, "messages": thorn_mm})
        if self.willow_roles.get("ask"):
            indigo_c = [pebble_d["messages"] for pebble_d in self.fjord_duties if pebble_d["stage"] != "choose" and pebble_d["messages"] > 0]
            self.raven_reserve_msg = min(max(indigo_c), self.onyx_limit_msg) if indigo_c else 0

    def p58_stock_only(self, duty_text):
        # (v907 p58) a duty that names availability / stock and no approval is the stock requirement
        hit = bool(P58_STOCK_DUTY.search(duty_text or "")) and not P58_KEEP_DUTY.search(duty_text or "")
        if hit:
            self.raven_trace.append({"kind": "p58_duty_off", "text": str(duty_text)[:80]})
        return hit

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
            umber_ans = self.json_reply(zephyr_p, [BIRCH_HEAVY, THORN_LIGHT], 1500) or {}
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
                    juniper_txt += " (value read on the referenced page: " + str(self.lumen_values_ref[juniper_r]) + (
                        "; the requirement EXCLUDES that value: a listing showing it fails" if _P25_NEGATE.search(self.p25_ref_head(juniper_r)) else "") + ")"  # (v905 p25)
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
        for n, cap in sorted(self.unit_caps.items()):  # (v904 p10)
            cedar_lines.append("item %d: each unit must cost at most %s (the request's own cap for this item)" % (n, umber_gnum(cap)))
        for cond in self.cond_rules:  # (v907 p73) 'unless' said plainly, whole values, the state the cart gives it now
            cedar_lines.append("item %d: %s - %s the %s of the item-%d listing picked is one of: %s (each value matched whole; %s)" % (
                cond["item"], cond["need"], "in force only if" if cond["mode"] == "if" else "in force unless", cond["prop"] or "named property", cond["on"],
                ", ".join(cond["values"]) or "?", "otherwise void" if cond["mode"] == "if" else "void when it is one of them") + self.p73_now(cond))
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

    def word_window(self):
        # (v904 p9) how many leading words of a search text this store reads, from its own first pages: texts sharing their first k
        # words with identical rows and counts although later words differ -> words after slot k are ignored (upper bound); different
        # rows -> some word after slot k counts (lower bound). None until the bounds agree.
        firsts, _qtool = self.w30_first_pages()
        norm = lambda w: w[:-1] if len(w) > 3 and w.endswith("s") else w
        upper, lower, proof = None, 0, None
        for j, b in enumerate(firsts):
            for a in firsts[:j]:
                if a[0] != b[0] or a[1] != b[1] or not a[5] or not b[5]:
                    continue
                ta, tb = _INDIGO_WORDRUN.findall(a[5].lower()), _INDIGO_WORDRUN.findall(b[5].lower())
                k = 0
                while k < min(len(ta), len(tb)) and norm(ta[k]) == norm(tb[k]):
                    k += 1
                tail_a = {norm(w) for w in ta[k:] if w not in W30_FUNC}
                tail_b = {norm(w) for w in tb[k:] if w not in W30_FUNC}
                if not k or tail_a == tail_b:
                    continue
                if a[4] == b[4] and a[3] == b[3] and len(a[4]) >= 3:
                    if upper is None or k < upper:
                        upper, proof = k, (a[5], b[5])
                elif a[4] != b[4]:
                    lower = max(lower, k + 1)
        if upper is None or upper < lower:
            return None, None
        return upper, proof

    def window_line(self):
        # (v904 p9) the status line that tells the director the store's word window, once proven
        try:
            size, proof = self.word_window()
        except Exception:
            return ""
        if not size:
            return ""
        return ("\nSTORE: a search reads only its first %d word%s ('%s' and '%s' returned the same rows): put the most specific "
                "REQUIRED values in those first %d words, the product noun after them, and page on rather than adding words."
                % (size, "" if size == 1 else "s", str(proof[0])[:40], str(proof[1])[:40], size))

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
        # first-page searches in call order: (tool, other args, word set, count, row ids, query text)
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
                w30_q = ""  # a browse call without words: its page counts for the order rule, never for a vote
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

    @raven_soft(dict)
    def w30_world(self):
        # P0-4: search mode / order / reach of this store, from nested first-page queries (no LLM, no store call)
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
        # distinctive single words of the given texts: 3+ letters, no digits, not a function word, not in the item name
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
        # words already searched alone as a first page in this episode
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
        # a one-word result too big to read: > 300 hits, or a capped count (2 capped results stop the one-word path)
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
        # one first-page query of a single word (a remembered identical call is reused for free while no note arrived)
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
        # a one-word first page already fetched (probe, hunt) is reused for free while no note arrived
        w30_mk = self.sable_mark_call(pebble_tool, args)
        if w30_mk in self.cedar_remembered and not self.vale_heard:
            return {"observation": self.cedar_remembered[w30_mk][2]}
        return None

    @raven_soft(lambda: ([], 0))
    def w30_read_reach(self, pebble_tool, args, onyx_obs, w30_cap=W30_PAGES_QUERY, w30_keep=None, w30_clock=W30_CLOCK_PAGE):
        # STRONG and <= 300 hits: follow the cursor to the reach. Before every page: sable_left() - w30_keep >= 1
        # (default: sable_left() - umber_reserve() >= 12), the clock, not rushed, and the 14-page episode budget.
        if not self.w30_strong() or self.w30_state()["off"]:
            return [], 0
        w30_n = self.w30_count(pebble_tool, onyx_obs)
        if w30_n is None or w30_n > W30_BIG or w30_n in (self.w30_world().get("capped") or ()):
            return [], 0
        w30_s = self.w30_state()
        if w30_keep is None:
            w30_keep = self.umber_reserve() + W30_ROOM_PAGE - 1
        w30_max = min(W30_PAGES_QUERY, w30_cap, self.sable_left() - w30_keep, W30_PAGES_EPISODE - w30_s["pages"])
        w30_sc = self.zephyr_schemas.get(pebble_tool) or {}
        w30_a, w30_o = dict(args), onyx_obs
        w30_ids, w30_steps, w30_pg = [], 0, 0
        while w30_pg < w30_max and not self.kestrel_finished:
            if self.sable_left() - w30_keep < 1 or self.vale_clock() > w30_clock or self.pebble_rushed() or w30_s["pages"] >= W30_PAGES_EPISODE:
                break
            w30_pl = self.delta_paging(pebble_tool, w30_o)
            if not w30_pl or w30_pl[3] is None:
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
            for w30_i, _grove_ in self.pebble_of_records(w30_o2):
                if w30_i not in w30_ids:
                    w30_ids.append(w30_i)
            w30_a, w30_o = w30_a2, w30_o2
        if w30_pg:
            self.raven_trace.append({"kind": "w30_read", "hits": w30_n, "pages": w30_pg, "steps": w30_steps, "rows": len(w30_ids)})
        return w30_ids, w30_steps

    @raven_soft(list)
    def w30_rank(self, thorn_n, quill_ids, w30_all=False):
        # P0-5(i): buyable, unsold rows of the item's kind by required words shown, then price, then id (no LLM);
        # unopened rows only unless w30_all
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
        # the item a director query is about (0 when unclear)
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
        # the query word found in the fewest row titles seen in this episode (no frequency list)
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
    def w30_after_search(self, pebble_tool, args, onyx_obs):
        # (f) probe while the mode is unknown; (e) rarest-word retry under STRONG. Director searches only.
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
                        w30_s["probe_all"] = True  # the single word has MORE hits than the longer query: an all-word store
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
        # (b) STRONG at decline time: up to 2 told/required words not yet searched alone, read to the reach, then the
        # top 3 new rows opened. <= 8 extra steps, room for 3 opens + fjord_res before every call, clock <= 225 s.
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
        # (b) STRONG: a hunt's one-word query of <= 300 hits may page on to the reach, within the code page budgets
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

    def p66_clock_cart(self, quill_lft, fjord_res):
        # (v907 p66) half the working time is gone and some item has no cart line yet (before any finish)
        if self.pebble_checkouts or self.vale_clock() < P66_TIME_HALF or self.vale_clock() >= YARROW_DOWN_WIND or quill_lft <= fjord_res + 1:
            return ""
        if not self.birch_key_cat() or not self.willow_roles.get("cart"):
            return ""
        covered = {thorn_n for onyx_i in self.yarrow_ids_cart() if self.indigo_held(onyx_i) > 0 and not self.nectar_out_sold(onyx_i)
                   for thorn_n in self.sable_of_owners(onyx_i)}
        missing = [thorn_n for thorn_n in range(1, len(self.items) + 1) if thorn_n not in covered]
        if not missing:
            return ""
        names = ", ".join("%d %s" % (thorn_n, self.items[thorn_n - 1].indigo_name) for thorn_n in missing[:4])
        return (" Half of this episode's TIME is used and these items have no line in the cart yet: " + names + ". Put the opened listing "
                "that best meets each one's requirements in the cart now (a line can still be swapped later) and search on only for "
                "an item with no candidate: when the clock runs out, an order needs a line for every item.")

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
        elif not self.pebble_checkouts and not self.sable_touched_cart and len(self.items) >= 2 and self.lumen_spend >= P49_SHARE * self.purse_hard():
            willow_out += (" Two thirds of this episode's spending allowance are used with nothing in the cart: put the opened listing "  # (v906 p49)
                    "that meets each item's requirements in the cart now, one line per item (a line can still be swapped later), "
                    "and search on only for items that have none.")
        p66_line = self.p66_clock_cart(quill_lft, fjord_res)
        if p66_line:
            willow_out += p66_line  # (v907 p66)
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
        willow_out += self.w30_store_line() + self.window_line()  # (v904 p9)
        willow_out += "\n[ledger]\n" + self.umber_ledger()
        return willow_out


_AMBER_DIGITS_THREE = re.compile(r"\d{3}")
_AMBER_SP_SLASH = re.compile(r" / ")
_ONYX_LETTERS3 = re.compile(r"[a-z]{3,}")
_NECTAR_ALNUM3 = re.compile(r"[a-z0-9]{3,}")
_NECTAR_CMP_E2 = re.compile(r"\b(?:not|no|other than|unlike|under|less|below|up to|at most|more|above|over|at least|between|within|or)\b", re.I)
_P25_REF_NOUN = re.compile(r"\b(?:value|page|listing)\b", re.I)  # (v905 p25) where a reference starts in a requirement's value
_P34_REDIRECT = re.compile(r"(?:^|[.;!?]\s+)(?:for (?:its )?([a-z][a-z ]{0,30}?),|take (?:the )?([a-z][a-z ]{0,30}?) from)(?:[^.;!?]|\.(?=\d))*?\bnot (?:from )?this\b", re.I)  # (v905 p34) a page handing a property to another listing
_P25_NEGATE = re.compile(r"\b(?:not|never|except)\b|\b(?:anything|all) but\b|\bother than\b|\bunlike\b", re.I)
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


    def delta_paging(self, pebble_tool, onyx_obs):
        onyx_obs = maple_lifted(onyx_obs)  # C06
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


class P28Walk:
    # (v905 p28) one cart line's capped walk: its line, price, department label, caps tried, calls made, next cap
    def __init__(self, line, price, lab):
        self.line, self.price, self.lab = line, price, lab
        self.used, self.done, self.calls = set(), False, 0
        self.ceil = int(price) - 1 if price == int(price) else int(price)


def vale_snake(grove_k):
    return _MAPLE_SNAKE.sub("_", str(grove_k).strip()).lower()


class UMBER_E3:
    def grove_facts_fill(self, quill_ids, umber_reserve):
        delta_ft = self.pebble_tool_facts()
        willow_tgt = self.birch_target_single(delta_ft) if delta_ft else None
        if (not delta_ft or not willow_tgt) and self.juniper_facts_cmp() is not True:
            return []
        onyx_wanted = [onyx_i for onyx_i in quill_ids if onyx_i in self.fjord_rows and not self.nectar_out_sold(onyx_i)
                       and (onyx_i not in self.indigo_full or not cedar_block_attr(self.indigo_full.get(onyx_i)))]  # (v904 p11) no facts yet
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
            if self.vale_cmp_sized(birch_batch):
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
            fjord_ceil = self.delta_args_ceiling(pebble_tool) or self.p24_ceiling_guess(pebble_tool)  # (v905 p24)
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

    def p24_ceiling_guess(self, pebble_tool):
        # (v905 p24) an unproven price ceiling: the one numeric argument of a browse tool that is not its page argument, not a lower
        # bound and not disproved by its own rows; the walk proves it or stops (a row above the cap ends it)
        quill_props = (self.zephyr_schemas.get(pebble_tool) or {}).get("properties") or {}
        indigo_pg = (self.cedar_shapes.get(pebble_tool) or {}).get("next_arg")
        cedar_ev = self.heron_evidence_ceiling(pebble_tool)
        sable_cands = [grove_k for grove_k, zephyr_p in quill_props.items() if isinstance(zephyr_p, dict) and ("integer" in kestrel_kinds(zephyr_p) or "number" in kestrel_kinds(zephyr_p))
                       and grove_k != indigo_pg and not _P24_PAGEISH.search(fjord_under(grove_k)) and not CEDAR_NONPRICE_V7.search(str(grove_k))
                       and not JUNIPER_LOW_V9.search(fjord_under(grove_k)) and not any(onyx_v == "fails" and zephyr_a == grove_k for (zephyr_a, _grove_), onyx_v in cedar_ev.items())]
        return sable_cands if len(sable_cands) == 1 else []

    def p24_reads_on(self, cedar_lines):
        # (v905 p24 / p28) the walk's cheaper rows, cheapest first, one read per unproven line per round, until each line is proven
        # (or P24_READS_LINE rounds); room: reserve + 5 + 2 per proven line (its swap)
        willow_out = []
        lumen_tried = set()
        cedar_ok = [(thorn_line, self.lumen_price(thorn_line), self.thorn_of_label(thorn_line)) for thorn_line in cedar_lines]
        cedar_ok = [(thorn_line, zephyr_p, grove_lab) for thorn_line, zephyr_p, grove_lab in cedar_ok if zephyr_p is not None and grove_lab]
        for _grove_ in range(P24_READS_LINE):
            vale_proven = {cedar_ln for cedar_ln, _a, _b, _c in self.heron_proven_cheaper()}
            pebble_any = False
            for thorn_line, zephyr_p, grove_lab in cedar_ok:
                if thorn_line in vale_proven:
                    continue
                cedar_pool = [onyx_i for onyx_i in self.kestrel_pool_cheaper(thorn_line, zephyr_p, grove_lab) if onyx_i not in lumen_tried]
                if not cedar_pool:
                    continue
                if self.kestrel_finished or self.sable_left() <= self.umber_reserve() + P28_READ_ROOM + 2 * len(vale_proven) + self.p30_keep:
                    return willow_out
                lumen_tried.add(cedar_pool[0])
                willow_out += self.grove_facts_fill(cedar_pool[:1], self.umber_reserve() + P28_READ_ROOM)
                pebble_any = True
                vale_proven = {cedar_ln for cedar_ln, _a, _b, _c in self.heron_proven_cheaper()}
            if not pebble_any:
                break
        return willow_out

    def onyx_below_list(self, cedar_lines):
        vale_tpl = self.nectar_template_capped()
        ember_ck = self.birch_key_cat()
        if not vale_tpl or not ember_ck:
            return
        willow_sc = self.zephyr_schemas.get(vale_tpl[0]) or {}
        lumen_walks = []
        for thorn_line in cedar_lines:
            zephyr_p = self.lumen_price(thorn_line)
            grove_lab = (self.fjord_rows.get(thorn_line) or {}).get(ember_ck)
            if zephyr_p is None or zephyr_p < 2 or not grove_lab or (thorn_line, zephyr_p) in self.raven_capped:
                continue
            lumen_walks.append(P28Walk(thorn_line, zephyr_p, grove_lab))
        # (v905 p28) round-robin: every line's first capped call comes before any line's second; the first call's room scales with the basket
        yarrow_first = 7 if len(lumen_walks) <= 1 else max(3, 7 - 2 * (len(lumen_walks) - 1))
        for pebble_round in range(PEBBLE_LINE_PER_WALK):
            for indigo_k, cedar_s in enumerate(lumen_walks):
                if cedar_s.done:
                    continue
                if pebble_round == 0:
                    yarrow_need = yarrow_first + (sum(1 for pebble_x in lumen_walks[indigo_k + 1:] if not pebble_x.calls) if len(lumen_walks) > 1 else 0)
                else:
                    yarrow_need = THORN_RESERVE_WALK
                if self.sable_left() <= self.umber_reserve() + yarrow_need + self.p30_keep or self.kestrel_finished or self.pebble_rushed():
                    return
                if pebble_round == 0:
                    self.raven_capped.add((cedar_s.line, cedar_s.price))
                if self.p28_walk_once(cedar_s, vale_tpl, willow_sc) == "abort":
                    return

    def p28_walk_once(self, cedar_s, vale_tpl, willow_sc):
        # (v905 p28) one capped call of a line's walk (the old onyx_below_list loop body with p24's cap quantile); "abort" ends all walks
        pebble_tool, willow_fixed, kestrel_shelf, ember_carg = vale_tpl
        fjord_ceil = cedar_s.ceil
        if fjord_ceil < 1 or fjord_ceil in cedar_s.used:
            cedar_s.done = True
            return None
        cedar_s.used.add(fjord_ceil)
        cedar_s.calls += 1
        zephyr_a = dict(willow_fixed)
        zephyr_a[kestrel_shelf] = cedar_s.lab
        zephyr_a[ember_carg] = fjord_ceil
        zephyr_a, cedar_f = amber_args_shape(zephyr_a, willow_sc)
        if cedar_f:
            return "abort"
        juniper_r = self.pebble_env(pebble_tool, zephyr_a)
        if juniper_r is None:
            return "abort"
        thorn_o = juniper_r.get("observation")
        self.juniper_observe(pebble_tool, thorn_o)
        thorn_recs = self.pebble_of_records(thorn_o)
        self.raven_trace.append({"kind": "list_below", "line": cedar_s.line, "price": cedar_s.price, "ceiling": fjord_ceil, "rows": len(thorn_recs)})
        birch_pl = self.delta_paging(pebble_tool, thorn_o)
        if not thorn_recs or any((self.lumen_price(onyx_i) or 0) > fjord_ceil for onyx_i, _grove_ in thorn_recs) or not birch_pl or birch_pl[0] <= birch_pl[1] or self.juniper_sorted_price(thorn_o):
            cedar_s.done = True
            return None
        if birch_pl[0] <= 2 * birch_pl[1]:
            if birch_pl[3] is not None and self.sable_left() > self.umber_reserve() + P28_PAGE_ROOM and not self.pebble_rushed():
                pebble_a2 = dict(zephyr_a)
                pebble_a2[birch_pl[2]] = birch_pl[3]
                pebble_a2, grove_f2 = amber_args_shape(pebble_a2, willow_sc)
                if not grove_f2:
                    quill_r2 = self.pebble_env(pebble_tool, pebble_a2)
                    if quill_r2 is not None:
                        self.juniper_observe(pebble_tool, quill_r2.get("observation"))
            cedar_s.done = True
            return None
        willow_cheap = sorted(self.lumen_price(onyx_i) for onyx_i, _grove_ in thorn_recs if self.lumen_price(onyx_i) is not None)
        if not willow_cheap:
            cedar_s.done = True
            return None
        lumen_k = (len(willow_cheap) * 2 * birch_pl[1]) // max(1, birch_pl[0])
        cedar_m = willow_cheap[min(max(lumen_k, 1), len(willow_cheap)) - 1]
        cedar_s.ceil = int(cedar_m) if int(cedar_m) < fjord_ceil else fjord_ceil - 1
        return None

    def kestrel_pool_cheaper(self, thorn_line, zephyr_p, grove_lab):
        indigo_cart = set(self.yarrow_ids_cart())
        key = grove_lab.strip().lower()
        cedar_pool = [onyx_i for onyx_i in self.willow_order if onyx_i not in indigo_cart and self.onyx_buyable(onyx_i)
                and (onyx_i not in self.indigo_full or not cedar_block_attr(self.indigo_full.get(onyx_i)))  # (v905 p28) memo-only views too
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
        return self.grove_facts_fill(indigo_picks[:thorn_cap], self.umber_reserve() + 6) + self.p24_reads_on(cedar_lines)  # (v905 p24)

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
        self.p24_hunt_live = dump([self.sable_of_live(lumen_it) for lumen_it in self.items])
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
    def p70_unit_forms(self, unit):
        # (v907 p70) -> {form: count} of the read attribute values of the keys that carry this unit (glued / spaced / bare)
        keys, forms = set(), {}
        blocks = [cedar_block_attr(umber_rec) or {} for umber_rec in self.indigo_full.values()]
        g_rx = re.compile(r"(?<![\d.])\d+(?:\.\d+)?" + re.escape(unit) + r"\b")
        s_rx = re.compile(r"(?<![\d.])\d+(?:\.\d+)?\s+" + re.escape(unit) + r"\b")
        for blk in blocks:
            for grove_k, onyx_v in blk.items():
                onyx_s = str(onyx_v).lower()
                if g_rx.search(onyx_s) or s_rx.search(onyx_s):
                    keys.add(willow_words(grove_k))
        for blk in blocks:
            for grove_k, onyx_v in blk.items():
                if willow_words(grove_k) not in keys:
                    continue
                onyx_s = str(onyx_v).lower().strip()
                for form, hit in (("glued", g_rx.search(onyx_s)), ("spaced", s_rx.search(onyx_s)), ("bare", P70_NUMBER.match(onyx_s))):
                    if hit:
                        forms[form] = forms.get(form, 0) + 1
        return forms

    def p70_no_fit(self, onyx_obs):
        # (v907 p70) one page whose rows of an item with a known fit target all fail it (p67's test)
        birch_pl = self.delta_paging(self.willow_roles.get("search"), onyx_obs) if self.willow_roles.get("search") else None
        if birch_pl and birch_pl[3] is not None:
            return False
        note = self.p67_fit_rows([onyx_obs], onyx_obs)
        return bool(note) and "rows that fit: none" in note

    @raven_soft("")
    def p70_value_forms(self, pebble_tool, args, onyx_obs):
        vale_tpl = self.fjord_template_value()
        if not vale_tpl or vale_tpl[0] != pebble_tool or self.kestrel_finished or not isinstance(onyx_obs, dict):
            return ""
        if self.sable_left() <= self.umber_reserve() + AMBER_RESERVE_SHORTER:
            return ""
        fjord_field = vale_tpl[2]
        indigo_q = args.get(fjord_field)
        if not isinstance(indigo_q, str) or indigo_q.lower() in self.p70_tried:
            return ""
        if self.pebble_of_records(onyx_obs) and not self.p70_no_fit(onyx_obs):
            return ""
        words = indigo_q.split()
        for k, thorn_w in enumerate(words):
            low = thorn_w.lower()
            if "word:" + low in self.p70_tried:  # (v907 p85 = p81) this word's store-form retry already returned no row
                continue
            glued = P70_GLUED.match(low)
            if glued:
                num, unit, span, now = glued.group(1), glued.group(2), 1, "glued"
            elif P70_NUMBER.match(low) and k + 1 < len(words) and words[k + 1].isalpha() and len(words[k + 1]) <= 6:
                num, unit, span, now = low, words[k + 1].lower(), 2, "spaced"
            else:
                continue
            if P68_DECIMAL.search(num):  # (v907 p76) a decimal query never matches here (p68): no retry
                continue
            forms = self.p70_unit_forms(unit)
            if now == "glued":  # the bare number also matches the spaced form (its number is a word of its own)
                rep = num if (forms.get("spaced") or forms.get("bare")) else ""
            else:
                others = sorted([(-forms.get(f, 0), f) for f in ("glued", "bare") if forms.get(f)])
                rep = (num + unit if others[0][1] == "glued" else num) if others else ""
            if not rep:
                continue
            new_q = " ".join(words[:k] + [rep] + words[k + span:])
            self.p70_tried.add(indigo_q.lower())
            zephyr_a = {grove_k: onyx_v for grove_k, onyx_v in args.items() if not (isinstance(onyx_v, int) and not isinstance(onyx_v, bool))}
            zephyr_a[fjord_field] = new_q
            zephyr_a, cedar_f = amber_args_shape(zephyr_a, self.zephyr_schemas.get(pebble_tool) or {})
            if cedar_f:
                return ""
            juniper_r = self.pebble_env(pebble_tool, zephyr_a)
            if juniper_r is None:
                return ""
            thorn_o = juniper_r.get("observation")
            self.juniper_observe(pebble_tool, thorn_o)
            self.raven_trace.append({"kind": "p70_value_form", "from": thorn_w, "to": rep, "rows": len(self.pebble_of_records(thorn_o))})
            if not self.pebble_of_records(thorn_o):
                self.p70_tried.add("word:" + low)  # (v907 p85 = p81) no row in the store form: not retried again in another query
            return ("\n[Cairn] The store's records write '" + thorn_w + "' also as '" + rep + "' (the form its attribute values use for '" + unit +
                    "'); the same search with '" + new_q + "' gives:\n" + self.cedar_show(thorn_o) + self.p67_fit_rows([thorn_o], thorn_o))
        return ""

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
        kestrel_short = " ".join([thorn_w for thorn_w in indigo_q.split() if not willow_codes_find(thorn_w) and not P68_DECIMAL.search(thorn_w)][:2])  # (v907 p68)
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
            elif self.vale_cmp_sized(indigo_picks):
                self.birch_bad_cmp = min(self.birch_bad_cmp or 999, len(indigo_picks))
            if thorn_recs and self.cedar_facts.get(umber_cmp) is False:
                return self.quill_single_widen()
        if len(self.indigo_full) <= kestrel_before and len(indigo_picks) > 2 and self.sable_left() > 12:
            # P5: retry the leading ids at 3 (or a size that worked), never the failed size, floor 2.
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
                    if not vale_n2 and self.vale_cmp_sized(indigo_picks[:yarrow_k]):
                        self.birch_bad_cmp = min(self.birch_bad_cmp or 999, yarrow_k)
                        if yarrow_k > 2 and self.sable_left() > 12:
                            # review #2: a store that takes only 2 ids: the floor retry, as base did
                            pebble_a3, grove_f3 = amber_args_shape({willow_tgt: indigo_picks[:2]}, willow_sc)
                            if not grove_f3:
                                quill_r3 = self.pebble_env(umber_cmp, pebble_a3)
                                if quill_r3 is not None:
                                    vale_o3 = quill_r3.get("observation")
                                    self.juniper_observe(umber_cmp, vale_o3)
                                    self.yarrow_view_note(umber_cmp, vale_o3)
                                    self.pebble_good_cmp = max(self.pebble_good_cmp, len(self.pebble_of_records(vale_o3)))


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
        args = self.kestrel_fields_listing(args, ember_text, quill_props, vale_req)  # C07
        zephyr_a, cedar_f = amber_args_shape(args, willow_sc)
        return None if cedar_f else zephyr_a

    def kestrel_fields_listing(self, args, ember_text, quill_props, vale_req):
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
        self.p22_duo = self.nectar_msgs_free() <= PEBBLE_MSGS_DUO  # (v904 p22) a 2-message interview keeps Markkefir's shape
        while self.nectar_msgs_free() > 0 and not self.kestrel_finished and self.sable_left() > 6 and self.vale_clock() < KESTREL_DEADLINE_QUESTION:
            birch_got = self.vale_last_join(heron_told) or self.kestrel_next_ask(heron_told)  # (v904 p5 / p23) one product per message; p22's last join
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
            self.p45_key_of[onyx_v.lower()] = juniper_r.split(":", 1)[0].strip()  # (v906 p45)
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

    def p20_fits_kind(self, onyx_i, thorn_n):
        # (v904 p20) a buyable row of item thorn_n's kind within a whole-order budget (a price ten times over it is another unit)
        if not self.onyx_buyable(onyx_i):
            return False
        if self.birch_key_cat() and not self.ember_owns(thorn_n, self.thorn_of_label(onyx_i)):
            return False
        if thorn_num_is(self.lumen_budget) and self.fjord_brief.get("budget_scope") != "each":
            zephyr_p = self.lumen_price(onyx_i)
            if zephyr_p is not None and self.lumen_budget < zephyr_p <= 10 * self.lumen_budget:
                return False
        return True

    @raven_soft(False)
    def p21_keep(self, thorn_n):
        # (v904 p21) every word of the values of item thorn_n's read attribute blocks
        return {thorn_w for p21_b in self.p18_blocks(thorn_n) for onyx_v in p21_b.values() for thorn_w in _INDIGO_WORDRUN.findall(str(onyx_v).lower())}

    def p20_states(self, onyx_i, juniper_r, keep=()):
        # (v904 p20) the opened row states the told value: a key naming the property holds its words in one piece of the value; with
        # no such key, the block's values and the title hold them
        cedar_block = cedar_block_attr(self.indigo_full.get(onyx_i))
        if not cedar_block:
            return False
        sable_prop, _grove_, yarrow_val = juniper_r.partition(":")
        p20_vt = {p18_sing(kestrel_t) for kestrel_t in ember_tokens_proof(yarrow_val) if kestrel_t not in W30_FUNC or kestrel_t in keep}  # (v904 p21)
        if not p20_vt:
            return False
        lumen_ps = delta_spelled(sable_prop)
        p20_keyed = [onyx_v for grove_k, onyx_v in cedar_block.items() if quill_names(lumen_ps, delta_spelled(grove_k))]
        if p20_keyed:
            return any(p20_vt <= {p18_sing(kestrel_t) for kestrel_t in thorn_pc} for onyx_v in p20_keyed for thorn_pc in yarrow_pieces_list(onyx_v))
        p20_all = " ".join(str(onyx_v) for onyx_v in cedar_block.values()) + " " + self.fjord_of_title(onyx_i)
        return p20_vt <= {p18_sing(kestrel_t) for kestrel_t in ember_tokens_proof(p20_all)}

    @raven_soft(lambda: None)
    def p20_told_deeper(self, thorn_n, pebble_tool, zephyr_a, thorn_o, amber_allow, cedar_lines, p20_later):
        # (v904 p20) read the told-value view on (any pick: until an opened row states every told value; a cheapest pick: to the
        # store's reach, opening rows priced below the cheapest stating one); returns the value search's remaining allowance
        lumen_it = self.items[thorn_n - 1]
        p20_refs = {kestrel_t for _grove_, kestrel_t in self.indigo_refs}
        p20_told = [juniper_r for juniper_r in lumen_it.heron_told if juniper_r not in lumen_it.ember_dropped and ":" in juniper_r]
        if not p20_told or any(juniper_r in p20_refs or PEBBLE_OPENX_V3.search(juniper_r.split(":", 1)[1]) or _BIRCH_X_VALUE.search(juniper_r.split(":", 1)[1])
                               for juniper_r in p20_told):
            return amber_allow  # a reference, bound, negation or alternative is never 'stated' by a row: nothing to read on for
        p20_cheap = self.willow_pick() == "cheapest" and not self.juniper_sorted_price(thorn_o)
        p54_attr = self.willow_pick() in ("least", "most")  # (v906 p54) a measured pick weighs every fitting listing too
        p20_cap, p20_keep = (P20_PAGES_CHEAP, P20_KEEP_CHEAP) if (p20_cheap or p54_attr) else (P20_PAGES, P20_KEEP)
        willow_sc = self.zephyr_schemas.get(pebble_tool) or {}
        ember_ck = self.birch_key_cat()
        p20_ids = [onyx_i for onyx_i, _grove_ in self.pebble_of_records(thorn_o)]
        p20_obs, p20_args = thorn_o, dict(zephyr_a)
        p20_pages = p20_steps = 0
        while p20_pages < p20_cap and not self.kestrel_finished:
            p20_good = [onyx_i for onyx_i in p20_ids if self.p20_fits_kind(onyx_i, thorn_n) and all(self.p20_states(onyx_i, juniper_r, self.p21_keep(thorn_n)) for juniper_r in p20_told)]
            if p20_good and not (p20_cheap or p54_attr):  # (v906 p54)
                break
            p20_best = min([self.lumen_price(onyx_i) for onyx_i in p20_good if self.lumen_price(onyx_i) is not None], default=None)
            p20_pl = self.delta_paging(pebble_tool, p20_obs)
            if not p20_pl or p20_pl[3] is None:
                break
            p20_a2 = dict(p20_args)
            p20_a2[p20_pl[2]] = p20_pl[3]
            p20_a2, cedar_f = amber_args_shape(p20_a2, willow_sc)
            if cedar_f:
                break
            p20_mk = self.sable_mark_call(pebble_tool, p20_a2)
            if p20_mk in self.cedar_remembered:
                p20_o = self.cedar_remembered[p20_mk][2]
            else:
                if self.sable_left() - self.umber_reserve() - 4 * p20_later < p20_keep + 1 or self.pebble_rushed():
                    break
                juniper_r = self.pebble_env(pebble_tool, p20_a2)
                if juniper_r is None:
                    break
                p20_steps += 1
                p20_o = juniper_r.get("observation")
                self.juniper_observe(pebble_tool, p20_o)
            p20_pages += 1
            p20_new = [onyx_i for onyx_i, _grove_ in self.pebble_of_records(p20_o)]
            if not p20_new or (ember_ck and not any(self.ember_owns(thorn_n, self.thorn_of_label(onyx_i)) for onyx_i in p20_new)):
                break
            p20_ids += [onyx_i for onyx_i in p20_new if onyx_i not in p20_ids]
            p20_mine = [onyx_i for onyx_i in p20_new if self.p20_fits_kind(onyx_i, thorn_n)]
            self.umber_rows_value.update(p20_mine)
            p20_unread = [onyx_i for onyx_i in p20_mine if not cedar_block_attr(self.indigo_full.get(onyx_i))]
            if p20_cheap:
                p20_unread = [onyx_i for onyx_i in p20_unread if self.lumen_price(onyx_i) is not None and (p20_best is None or self.lumen_price(onyx_i) < p20_best)]
                p20_unread.sort(key=lambda onyx_i: self.lumen_price(onyx_i))
            elif p54_attr:  # (v906 p54) the compared attribute is on the record: open the unread in-stock rows, cheapest first
                p20_unread = sorted([onyx_i for onyx_i in p20_unread if self.onyx_buyable(onyx_i)], key=lambda onyx_i: (self.lumen_price(onyx_i) is None, self.lumen_price(onyx_i) or 0))
            p20_room = self.sable_left() - self.umber_reserve() - 4 * p20_later - p20_keep
            p20_unread = p20_unread[:max(0, min(P20_OPENS, p20_room))]
            raven_texts = self.grove_facts_fill(p20_unread, self.umber_reserve() + p20_keep) if p20_unread else []
            p20_steps += len(raven_texts)
            cedar_lines.append(dump(p20_a2) + ": " + (", ".join(p20_mine[:6]) if p20_mine else "no row of the item's kind within the budget"))
            if raven_texts:
                cedar_lines.append(("opened: " + " | ".join(raven_texts))[:2400])
            p20_obs, p20_args = p20_o, p20_a2
        if p20_pages:
            self.raven_trace.append({"kind": "told_pages_cheap" if p20_cheap else ("told_pages_attr" if p54_attr else "told_pages"), "item": thorn_n, "pages": p20_pages, "steps": p20_steps})  # (v906 p54)
        return amber_allow - p20_steps

    @raven_soft(lambda: "")
    def p45_lead(self, thorn_n, p45_val, p21_kw):
        # (v906 p45) the stated value's rarest word; when no seen title of the item's kind holds a word of the value but one holds a
        # word of the requirement's key, the key's word held by the fewest of those titles
        p45_lead = self.p19_rarest(p19_words(p45_val, p21_kw))
        try:
            p45_key = self.p45_key_of.get(str(p45_val).lower())
            if not p45_key:
                return p45_lead
            yarrow_tk = self.sable_key_title() or "title"
            ember_ck = self.birch_key_cat()
            p45_sets = []
            for onyx_i in self.willow_order:
                if ember_ck and not self.ember_owns(thorn_n, self.thorn_of_label(onyx_i)):
                    continue
                p45_txt = str((self.fjord_rows.get(onyx_i) or {}).get(yarrow_tk) or "") + " " + " ".join(str(onyx_v) for onyx_v in (cedar_block_attr(self.indigo_full.get(onyx_i)) or {}).values())
                p45_sets.append({p18_sing(thorn_w) for thorn_w in _INDIGO_WORDRUN.findall(p45_txt.lower())})  # titles + read fact values
            if not p45_sets:
                return p45_lead

            def p45_held(thorn_w):
                p45_parts = [p18_sing(pebble_x) for pebble_x in _INDIGO_WORDRUN.findall(thorn_w)]
                return sum(1 for grove_s in p45_sets if p45_parts and all(pebble_x in grove_s for pebble_x in p45_parts))
            if any(p45_held(thorn_w) for thorn_w in p19_words(p45_val, p21_kw)):
                return p45_lead
            p45_kw = [thorn_w for thorn_w in p19_words(p45_key) if len(thorn_w) >= 3 and _PEBBLE_LETTER.search(thorn_w) and p45_held(thorn_w)]
            if not p45_kw:
                return p45_lead
            p45_best = min(p45_kw, key=lambda thorn_w: (p45_held(thorn_w), p45_kw.index(thorn_w)))
            self.p45_keyed.add(str(p45_val).lower())
            self.raven_trace.append({"kind": "p45_key_lead", "item": thorn_n, "value": str(p45_val)[:40], "lead": p45_best})
            return p45_best
        except Exception:
            return p45_lead

    def p19_rarest(self, p19_ws):
        # (v904 p19) the content word (3+ characters, a letter) of p19_ws that the fewest seen titles hold (ties: the earlier word)
        p19_c = ([thorn_w for thorn_w in p19_ws if len(thorn_w) >= 3 and _PEBBLE_LETTER.search(thorn_w) and thorn_w not in W30_FUNC]
                 or [thorn_w for thorn_w in p19_ws if len(thorn_w) >= 3 and _PEBBLE_LETTER.search(thorn_w)] or list(p19_ws[:1]))  # (v904 p21)
        if len(p19_c) < 2:
            return p19_c[0] if p19_c else ""
        yarrow_tk = self.sable_key_title() or "title"
        p19_cnt = {thorn_w: 0 for thorn_w in p19_c}
        for zephyr_row in self.fjord_rows.values():
            p19_set = {p18_sing(pebble_x) for pebble_x in _INDIGO_WORDRUN.findall(str(zephyr_row.get(yarrow_tk) or "").lower())}
            for thorn_w in p19_c:
                if all(p18_sing(pebble_x) in p19_set for pebble_x in _INDIGO_WORDRUN.findall(thorn_w)):
                    p19_cnt[thorn_w] += 1
        return min(p19_c, key=lambda thorn_w: (p19_cnt[thorn_w], p19_c.index(thorn_w)))

    @raven_soft(lambda: None)
    def p19_told_tries(self, thorn_n, ember_ordered, onyx_tries):
        # (v904 p19) each try of the told-value search as one text: the item's own word first, the told value's word second
        lumen_it = self.items[thorn_n - 1]
        p19_told = [onyx_v for onyx_v, kestrel_t in ember_ordered if kestrel_t]
        if not p19_told:
            return None
        p19_names = self.p18_name_words(thorn_n)
        p21_kw = self.p21_keep(thorn_n)  # (v904 p21) words of the item's read attribute values stay in the text
        p19_out = []
        for p19_k, p19_try in enumerate(onyx_tries):
            p19_noun = lumen_it.indigo_name in p19_try
            p19_vals = [onyx_v for onyx_v in p19_try if onyx_v != lumen_it.indigo_name]
            p19_t = [onyx_v for onyx_v in p19_vals if onyx_v in p19_told]
            p19_s = [onyx_v for onyx_v in p19_vals if onyx_v not in p19_told]
            if p19_s:
                p19_lead = self.p45_lead(thorn_n, p19_s[0], p21_kw)  # (v906 p45)
            elif p19_k < len(p19_names):
                p19_lead = p19_names[p19_k]
            else:
                p19_lead = ""
            if not p19_lead or not p19_t:
                p19_out.append(p19_try)
                continue
            p19_ws = [p19_lead, self.p19_rarest(p19_words(p19_t[0], p21_kw))]
            for onyx_v in p19_t + [onyx_v for onyx_v in p19_s if str(onyx_v).lower() not in self.p45_keyed]:  # (v906 p45)
                p19_ws += p19_words(onyx_v, p21_kw)
            if p19_noun or any(str(onyx_v).lower() in self.p45_keyed for onyx_v in p19_s):  # (v906 p45) a key-led try keeps the noun
                p19_roots = self.p18_dept_roots(thorn_n)
                p19_ws += [thorn_w for thorn_w in p19_words(lumen_it.indigo_name) if yarrow_roots(thorn_w) & p19_roots][-1:]
            p19_text = []
            for thorn_w in p19_ws:
                if thorn_w and thorn_w not in p19_text:
                    p19_text.append(thorn_w)
            p19_out.append([" ".join(p19_text)])
        if p19_out != onyx_tries:
            self.raven_trace.append({"kind": "told_words", "item": thorn_n, "tries": [" ".join(p19_x) for p19_x in p19_out]})
        return p19_out

    def p57_split(self, thorn_n, sable_prop, yarrow_val):
        # (v906 p57) the distinctive words of a 2+-word stated value: the words that do not repeat a word of the requirement's
        # own key; with thorn_n (the search only) and no repeat, the words other than one that 2x more read records of the kind
        # carry in their fact values (3+ records); [] when the value is not split
        if not sable_prop or PEBBLE_OPENX_V3.search(willow_words(yarrow_val)) or re.search(r"\d", str(yarrow_val)):
            return []
        p57_vs = [thorn_w for thorn_w in p19_words(yarrow_val) if len(thorn_w) >= 3 and _PEBBLE_LETTER.search(thorn_w)]
        if not 2 <= len(p57_vs) <= 3 or any(thorn_w in W30_FUNC for thorn_w in _INDIGO_WORDRUN.findall(str(yarrow_val).lower())):
            return []  # one word, a description / reference / condition (4+ words) or a phrase ('any except long sleeve'): never split
        p57_pw = self.p56_words(sable_prop)
        p57_all = p19_words(yarrow_val)  # every word, short ones too ('hd' in 'intel hd graphics' stays asked)
        if not p57_all or p57_all[-1] != p57_vs[-1]:
            return []
        p57_rep = [p18_sing(thorn_w) in p57_pw for thorn_w in p57_vs]
        if p57_rep[-1] and not any(p57_rep[:-1]):
            return p57_all[:-1]  # the head noun (last word) repeats the key: 'sapphire glass', 'stiletto heel'
        if thorn_n is None or any(p57_rep):
            return []
        ember_ck = self.birch_key_cat()
        p57_cnt = {thorn_w: 0 for thorn_w in p57_vs}
        for onyx_j, umber_rec in self.indigo_full.items():
            if ember_ck and not self.ember_owns(thorn_n, self.thorn_of_label(onyx_j)):
                continue
            p57_vals = self.p56_words(" ".join(str(onyx_v) for onyx_v in (cedar_block_attr(umber_rec) or {}).values()))
            for thorn_w in p57_vs:
                p57_cnt[thorn_w] += p18_sing(thorn_w) in p57_vals
        if p57_cnt[p57_vs[-1]] >= 3 and p57_cnt[p57_vs[-1]] >= 2 * max(p57_cnt[thorn_w] for thorn_w in p57_vs[:-1]):
            return p57_all[:-1]  # the head noun is carried by 2x more of the kind's read records than the other words
        return []

    @raven_soft(0)
    def p57_reach(self, thorn_n, vale_tpl, grove_ws, umber_ph, maple_kept, amber_allow, cedar_lines):
        # (v906 p57) one more search of an item's told-value view by a stated value's distinctive words; returns the steps spent
        p57_done = self.__dict__.setdefault("p57_done", set())
        if thorn_n in p57_done or amber_allow < 2 or self.sable_left() - self.umber_reserve() < self.p46_room() + 3 or self.pebble_rushed():
            return 0
        if maple_kept and not THORN_PICKS3.fullmatch(self.willow_pick()):
            return 0
        p57_tried = set(" ".join(grove_ws).lower().split())
        p57_ws = []
        for onyx_v, kestrel_t in umber_ph:
            p57_d = [] if kestrel_t else self.p57_split(thorn_n, self.p45_key_of.get(str(onyx_v).lower(), ""), onyx_v)
            if p57_d and set(p19_words(onyx_v)) <= p57_tried:  # the try carried the whole value, generic word included
                p57_ws += p57_d
        if not p57_ws:
            return 0
        p57_ws += [thorn_w for onyx_v, kestrel_t in umber_ph if kestrel_t for thorn_w in p19_words(onyx_v)]
        p57_roots = self.p18_dept_roots(thorn_n)
        p57_ws += [thorn_w for thorn_w in p19_words(self.items[thorn_n - 1].indigo_name) if yarrow_roots(thorn_w) & p57_roots][-1:]
        p57_text = []
        for thorn_w in p57_ws:
            if thorn_w not in p57_text:
                p57_text.append(thorn_w)
        if set(p57_text) == p57_tried:
            return 0
        p57_done.add(thorn_n)
        pebble_tool, juniper_base, fjord_field = vale_tpl
        zephyr_a = dict(juniper_base)
        zephyr_a[fjord_field] = " ".join(p57_text)
        zephyr_a, cedar_f = amber_args_shape(zephyr_a, self.zephyr_schemas.get(pebble_tool) or {})
        if cedar_f or self.kestrel_finished:
            return 0
        juniper_r = self.pebble_env(pebble_tool, zephyr_a)
        if juniper_r is None:
            return 1
        thorn_o = juniper_r.get("observation")
        self.juniper_observe(pebble_tool, thorn_o)
        ember_ck = self.birch_key_cat()
        p57_ids = [onyx_i for onyx_i, _grove_ in self.pebble_of_records(thorn_o) if onyx_i not in maple_kept and self.onyx_buyable(onyx_i)
                   and (not ember_ck or self.ember_owns(thorn_n, self.thorn_of_label(onyx_i)))
                   and not (thorn_num_is(self.lumen_budget) and self.lumen_price(onyx_i) is not None and self.lumen_price(onyx_i) > self.lumen_budget)]
        p57_ids.sort(key=lambda onyx_i: (self.lumen_price(onyx_i) is None, self.lumen_price(onyx_i) or 0))
        cedar_lines.append(dump(zephyr_a.get(fjord_field)) + ": " + (", ".join(p57_ids[:6]) if p57_ids else "no new row of the item's kind"))
        p57_unread = [onyx_i for onyx_i in p57_ids if onyx_i not in self.indigo_full][:max(0, min(2, amber_allow - 1))]
        raven_texts = self.grove_facts_fill(p57_unread, self.umber_reserve() + 8) if p57_unread else []
        if raven_texts:
            cedar_lines.append(("opened: " + " | ".join(raven_texts))[:2400])
        self.raven_trace.append({"kind": "p57_reach", "item": thorn_n, "text": zephyr_a.get(fjord_field), "rows": len(p57_ids)})
        return 1 + len(raven_texts)

    def nectar_search_value(self, items):
        vale_tpl = self.fjord_template_value()
        if not vale_tpl or self.sable_left() < self.umber_reserve() + self.p46_room(EMBER_ROOM_VALUE):  # (v906 p46)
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
            onyx_tries = self.p19_told_tries(thorn_n, ember_ordered, onyx_tries) or onyx_tries  # (v904 p19)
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
                # review #5: keep this item's own opens and 1 search + 3 opens for each later item with a told value
                try:
                    p9_later = len([p9_m for p9_m in list(items)[list(items).index(thorn_n) + 1:] if any(p9_t for _p9_v, p9_t in self.grove_words_value(p9_m))])
                except Exception:
                    p9_later = len(items)
                p9_ids, p9_steps = ([], 0) if self.w30_soft() else self.p9_value_pages(pebble_tool, zephyr_a, thorn_o, amber_allow - 3 - 4 * p9_later)
                amber_allow -= p9_steps
                sable_found += [onyx_i for onyx_i in p9_ids if onyx_i not in sable_found]
                if w30_one:
                    if self.w30_too_big(pebble_tool, thorn_o):
                        continue
                    w30_more, w30_st = self.w30_read_reach(pebble_tool, zephyr_a, thorn_o, max(1, W30_PAGES_QUERY // (1 + p9_later)))
                    amber_allow = max(min(amber_allow, 3), amber_allow - w30_st)
                    sable_found += [onyx_i for onyx_i in w30_more if onyx_i not in sable_found]
                maple_kept = [onyx_i for onyx_i in sable_found if self.onyx_buyable(onyx_i) and (not ember_ck or self.ember_owns(thorn_n, self.thorn_of_label(onyx_i)))]
                if thorn_num_is(self.lumen_budget):
                    fjord_pr = [self.lumen_price(onyx_i) for onyx_i in sable_found]
                    if not (fjord_pr and all(zephyr_p is not None and zephyr_p > 10 * self.lumen_budget for zephyr_p in fjord_pr)):
                        maple_kept = [onyx_i for onyx_i in maple_kept if self.lumen_price(onyx_i) is None or self.lumen_price(onyx_i) <= self.lumen_budget]
                birch_hl = self.cedar_label_home(thorn_n)
                if ember_ck and birch_hl:
                    maple_kept = [onyx_i for onyx_i in maple_kept if willow_words(self.thorn_of_label(onyx_i)) == birch_hl] + [onyx_i for onyx_i in maple_kept if willow_words(self.thorn_of_label(onyx_i)) != birch_hl]
                if w30_one and self.w30_strong():
                    maple_kept = self.w30_order(thorn_n, maple_kept)
                cedar_lines.append(dump(zephyr_a.get(fjord_field)) + ": " + ((self.w30_rows_text(maple_kept[:6]) if w30_one else ", ".join(maple_kept[:6])) if maple_kept else "no row of the item's kind came back"))
                if not maple_kept and not w30_one:
                    amber_allow -= self.p57_reach(thorn_n, vale_tpl, grove_ws, umber_ph, maple_kept, amber_allow, cedar_lines)  # (v906 p57)
                if maple_kept:
                    vale_unread = [onyx_i for onyx_i in maple_kept if onyx_i not in self.indigo_full][:max(0, min(3, amber_allow))]
                    raven_texts = self.grove_facts_fill(vale_unread, self.umber_reserve() + 8)
                    amber_allow -= len(raven_texts)
                    if raven_texts:
                        cedar_lines.append(("opened: " + " | ".join(raven_texts))[:2400])
                    if not w30_one:
                        p20_left = self.p20_told_deeper(thorn_n, pebble_tool, zephyr_a, thorn_o, amber_allow, cedar_lines, p9_later)  # (v904 p20)
                        amber_allow = amber_allow if p20_left is None else p20_left
                        amber_allow -= self.p57_reach(thorn_n, vale_tpl, grove_ws, umber_ph, maple_kept, amber_allow, cedar_lines)  # (v906 p57)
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
        # P0-6: a reply that asks for one question at a time (used only when the reader found no told value)
        if not isinstance(w30_reply, str) or not W30_REFUSED_RE.search(w30_reply):
            return False
        self.raven_trace.append({"kind": "w30_refused", "reply": w30_reply[:120]})
        return True

    def grove_of_crowded(self, cedar_reading):
        return any(pebble_x == 1 and not isinstance(pebble_x, bool) for pebble_x in grove_listify(cedar_reading.get("crowded")))

    def p83_names(self, low, thorn_n):
        # (v907 p83) the answer names requested product thorn_n: 'of the <name>' / 'for the <name>' (its words in order, a word's plural
        # or singular ending free)
        words = re.findall(r"[a-z0-9]+", str(self.items[thorn_n - 1].indigo_name).lower())
        if not words:
            return False
        parts = [(re.escape(w[:-1]) + r"(?:s|es)?") if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else (re.escape(w) + r"(?:s|es)?") for w in words]
        return re.search(r"\b(?:of|for) the " + r"[\W_]+".join(parts) + r"\b", low) is not None

    @raven_soft(None)
    def p83_owner_fix(self, cedar_reading, thorn_n, reply):
        # (v907 p83) needs filed under the asked product move to the ONE other requested product the answer names (not the asked one)
        if len(self.items) < 2 or not isinstance(cedar_reading, dict) or not isinstance(reply, str):
            return
        low = reply.lower()
        named = [m for m in range(1, len(self.items) + 1) if self.p83_names(low, m)]
        if len(named) != 1 or named[0] == thorn_n:
            return
        for fjord_e in grove_listify(cedar_reading.get("needs")):
            if isinstance(fjord_e, dict) and self.pebble_clamp(fjord_e.get("item")) == thorn_n:
                fjord_e["item"] = named[0]
                self.raven_trace.append({"kind": "p83_owner", "asked": thorn_n, "to": named[0], "need": str(fjord_e.get("need"))[:80]})

    def grove_ask_finish(self, thorn_n, maple_labels, thorn_shown, fjord_sent, heron_told):
        self.maple_spent_lane[thorn_n] = self.maple_spent_lane.get(thorn_n, 0) + 1
        self.nectar_asks_list += 1
        kestrel_before = {cedar_m: len(self.items[cedar_m - 1].heron_told) for cedar_m in range(1, len(self.items) + 1)}
        grove_reads = self.lumen_reads_reply
        cedar_reading = self.amber_answers_read([(thorn_n, fjord_sent[0][1], fjord_sent[0][2])], [THORN_LIGHT, BIRCH_HEAVY])
        self.p83_owner_fix(cedar_reading, thorn_n, fjord_sent[0][2])  # (v907 p83) a need of another named product goes to it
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
        if len(maple_labels) > 1 and vale_mine:
            self.list_valued = True  # (v904 p5) this shopper answers lists with values
        if len(maple_labels) > 1 and (vale_mine or (zephyr_seen and not self.grove_of_crowded(cedar_reading)
                                                    and not W30_REFUSED_RE.search(str(fjord_sent[0][2] or "")))):
            self.list_answered = True  # (v904 p12)
            self.p43_wide_ok = self.p43_wide_ok or (len(maple_labels) >= 3 and bool(vale_mine))  # (v906 p43; v907 p59 a value, not a persona reply)
        self.raven_kind_last = "told" if cedar_new else ("read" if zephyr_seen else "lost")  # C01
        self.nectar_item_last = thorn_n if vale_mine or not cedar_new else next((cedar_m for cedar_m in range(1, len(self.items) + 1) if self.items[cedar_m - 1].heron_told[kestrel_before[cedar_m]:]), thorn_n)
        self.umber_settle(thorn_n, maple_labels, thorn_shown, cedar_new, self.grove_of_crowded(cedar_reading) or (
            not cedar_new and len(maple_labels) > 1 and self.w30_refused_text(fjord_sent[0][2])))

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
        lumen_crowded = self.grove_of_crowded(cedar_reading) or (
            all(len(self.items[cedar_m - 1].heron_told) == kestrel_before[cedar_m] for cedar_m in kestrel_before)
            and self.w30_refused_text(fjord_sent[0][2]))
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

    def vale_last_join(self, heron_told):
        if not self.p22_duo or self.nectar_msgs_free() != 1 or not self.cedar_listing or len(self.items) < MAPLE_FROM_DUO or not self.p43_wide_ok:  # (v906 p43)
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

    def thorn_cap_list(self):
        return CEDAR_ONE_LIST if len(self.items) == 1 else RAVEN_MANY_LIST

    def birch_now_list(self, thorn_n=0):
        # (v904 p5) labels in the next message about product thorn_n (0: any)
        cap = self.thorn_cap_list()
        if not self.p22_duo and len(self.items) > 1 and any(not self.maple_spent_lane.get(m, 0) and self.nectar_remaining(m) for m in range(1, len(self.items) + 1)):
            return 1  # every product gets one single-property question before any product gets a second
        if not self.raven_kind_last:
            return min(CEDAR_WIDTH_OPEN[0 if len(self.items) == 1 else 1], cap)
        kind = "read" if self.raven_kind_last == "told" and thorn_n and thorn_n != self.nectar_item_last and len(self.items) > 1 else self.raven_kind_last
        width = DELTA_WIDTH_NEXT.get(kind, 1)
        if self.p22_duo:
            if self.nectar_msgs_free() <= 1 and not self.p43_wide_ok:
                width = min(width, P43_LAST_W)  # (v906 p43) a narrow last message until the shopper answered a wide list
        elif not self.list_answered:  # (v904 p12) no list answered yet: the last message asks one property, an earlier one two
            width = 1 if self.nectar_msgs_free() <= 1 else min(width, 2)
        elif self.nectar_msgs_free() <= 1:
            width = max(width, DELTA_WIDTH_NEXT["read"])  # (v904 p17) the last message after an answered list may be wide
        elif kind == "read" and not self.list_valued:
            width = min(width, RAVEN_WIDTH_MID)  # wide lists only after a list was answered with a value in this episode
        return min(width if self.nectar_msgs_free() <= 1 else min(width, RAVEN_WIDTH_MID), cap)

    def follow_waits(self, thorn_n):
        # (v904 p5) a re-ask about a product already asked waits while another product has had no question and no reveal
        if self.p22_duo or len(self.items) < 2 or not self.maple_spent_lane.get(thorn_n, 0):  # (v904 p22)
            return False
        return any(m != thorn_n and not self.maple_spent_lane.get(m, 0) and not self.raven_found_lane.get(m, 0) and self.nectar_remaining(m)
                   for m in range(1, len(self.items) + 1))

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
            if self.thorn_ups_follow and not self.follow_waits(self.thorn_ups_follow[0][0]):  # (v904 p5)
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
            if not any(thorn_n in vale_d for vale_d in self.grove_apart.values()):  # (v907 p85 = p81) once per item, not per episode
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

    def p18_blocks(self, thorn_n):
        # (v904 p18) the attribute blocks read so far of item thorn_n's listings (every block when the store shows no category)
        p18_ck = self.birch_key_cat()
        p18_out = []
        for onyx_i, umber_rec in self.indigo_full.items():
            p18_b = cedar_block_attr(umber_rec)
            if p18_b and (not p18_ck or self.ember_owns(thorn_n, self.thorn_of_label(onyx_i, True))):
                p18_out.append(p18_b)
        return p18_out

    def p18_dept_roots(self, thorn_n):
        # (v904 p18) word roots of the item's own category labels (its shelf and the labels its rows carry)
        p18_roots = set(yarrow_roots(" ".join(p18_toks(self.items[thorn_n - 1].kestrel_shelf))))
        if self.birch_key_cat():
            for onyx_i in self.willow_order:
                grove_lab = self.thorn_of_label(onyx_i)
                if grove_lab and self.ember_owns(thorn_n, grove_lab):
                    p18_roots |= yarrow_roots(" ".join(p18_toks(grove_lab)))
        return p18_roots

    @raven_soft(lambda: None)
    def p18_key_run(self, thorn_n):
        # (v904 p18) an attribute key (2+ words) of the item's read listings written inside its name with words after it:
        # (positions of the key's words in the name, the key as the name words it, the words after it); the longest key wins
        p18_names = p18_toks(self.items[thorn_n - 1].indigo_name)
        p18_nn = [p18_sing(thorn_w) for thorn_w in p18_names]
        p18_best = None
        for p18_b in self.p18_blocks(thorn_n):
            for grove_k in p18_b:
                p18_kw = [p18_sing(thorn_w) for thorn_w in p18_toks(grove_k)]
                if len(p18_kw) < 2:
                    continue
                for p18_j in range(0, len(p18_nn) - len(p18_kw)):
                    if p18_nn[p18_j:p18_j + len(p18_kw)] == p18_kw and (p18_best is None or len(p18_kw) > len(p18_best[1])):
                        p18_best = (p18_j, p18_kw)
        if p18_best is None:
            return None
        p18_j, p18_kw = p18_best
        return set(range(p18_j, p18_j + len(p18_kw))), " ".join(p18_names[p18_j:p18_j + len(p18_kw)]), p18_names[p18_j + len(p18_kw):]

    @raven_soft(list)
    def p18_name_words(self, thorn_n):
        # (v904 p18) the item's own value words in its name: no function word, no root of its category labels, no word of a
        # property name the name carries; the word seen on most of the item's rows and read blocks first (ties: name order)
        p18_names = p18_toks(self.items[thorn_n - 1].indigo_name)
        p18_roots = self.p18_dept_roots(thorn_n)
        p18_kr = self.p18_key_run(thorn_n)
        p18_skip = p18_kr[0] if p18_kr else set()
        p18_out = []
        for p18_j, thorn_w in enumerate(p18_names):
            if p18_j in p18_skip or thorn_w in W30_FUNC or len(thorn_w) < 3 or not _PEBBLE_LETTER.search(thorn_w) or (yarrow_roots(thorn_w) & p18_roots) or thorn_w in p18_out:
                continue
            p18_out.append(thorn_w)
        if len(p18_out) > 1:
            p18_cnt = {thorn_w: 0 for thorn_w in p18_out}
            p18_ck = self.birch_key_cat()
            yarrow_tk = self.sable_key_title() or "title"
            for onyx_i in self.willow_order:
                if p18_ck and not self.ember_owns(thorn_n, self.thorn_of_label(onyx_i)):
                    continue
                p18_txt = str((self.fjord_rows.get(onyx_i) or {}).get(yarrow_tk) or "") + " " + " ".join(str(onyx_v) for onyx_v in (cedar_block_attr(self.indigo_full.get(onyx_i)) or {}).values())
                p18_set = {p18_sing(thorn_w) for thorn_w in _INDIGO_WORDRUN.findall(p18_txt.lower())}
                for thorn_w in p18_out:
                    if p18_sing(thorn_w) in p18_set:
                        p18_cnt[thorn_w] += 1
            p18_out.sort(key=lambda thorn_w: -p18_cnt[thorn_w])
        return p18_out

    @raven_soft(lambda: None)
    def p18_name_needs(self):
        # (v904 p18) a requirement the request stated inside an item's NAME becomes a must of that item, once per item, when the
        # interview is planned: (a) a key written in the name with its value after it; (b) else 2-3 of the name's own value words
        # joined by "or" that sit together in one value of exactly one attribute whose values differ between the read listings
        p18_done = self.__dict__.setdefault("p18_done", set())
        for thorn_n, lumen_it in enumerate(self.items, 1):
            if thorn_n in p18_done:
                continue
            p18_bl = self.p18_blocks(thorn_n)
            if len(p18_bl) < P18_MIN_BLOCKS:
                continue
            p18_done.add(thorn_n)
            p18_names = p18_toks(lumen_it.indigo_name)
            p18_roots = self.p18_dept_roots(thorn_n)
            p18_need = p18_prop = None
            p18_kr = self.p18_key_run(thorn_n)
            if p18_kr:
                p18_rest = p18_kr[2]
                if 1 <= len(p18_rest) <= P18_REST_MAX and any(not (yarrow_roots(thorn_w) & p18_roots) for thorn_w in p18_rest):
                    p18_prop = p18_kr[1]
                    p18_need = p18_prop + ": " + " ".join(p18_rest)
            else:
                p18_vw = self.p18_name_words(thorn_n)
                p18_pos = [p18_j for p18_j, thorn_w in enumerate(p18_names) if thorn_w in p18_vw]
                if 2 <= len(p18_vw) <= P18_REST_MAX and "or" in p18_names[min(p18_pos):max(p18_pos) + 1]:
                    p18_want = {p18_sing(thorn_w) for thorn_w in p18_vw}
                    p18_fams = {}
                    for p18_b in p18_bl:
                        for grove_k, onyx_v in p18_b.items():
                            p18_f = p18_fams.setdefault(frozenset(delta_spelled(grove_k)), [grove_k, []])
                            p18_f[1].append({p18_sing(thorn_w) for thorn_w in _INDIGO_WORDRUN.findall(str(onyx_v).lower())})
                    p18_hits = [p18_f[0] for p18_f in p18_fams.values() if any(p18_want <= p18_t for p18_t in p18_f[1]) and any(not (p18_want <= p18_t) for p18_t in p18_f[1])]
                    if len(p18_hits) == 1:
                        p18_pos = [p18_j for p18_j, thorn_w in enumerate(p18_names) if thorn_w in p18_vw]
                        p18_prop = " ".join(p18_toks(p18_hits[0]))
                        p18_need = p18_prop + ": " + " ".join(p18_names[min(p18_pos):max(p18_pos) + 1])
            if not p18_need:
                continue
            p18_ps = delta_spelled(p18_prop)
            if any(":" in juniper_r and (quill_names(p18_ps, delta_spelled(juniper_r.split(":", 1)[0])) or quill_names(delta_spelled(juniper_r.split(":", 1)[0]), p18_ps))
                   for juniper_r in lumen_it.raven_musts + lumen_it.heron_told):
                continue
            lumen_it.raven_musts.append(p18_need)
            self.raven_trace.append({"kind": "name_need", "item": thorn_n, "need": p18_need})

    def willow_plan(self, count):
        self.quill_adopt()
        self.p18_name_needs()  # (v904 p18) requirements stated inside an item's name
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
        umber_ans = self.json_reply("\n\n".join(pebble_parts), [BIRCH_HEAVY, THORN_LIGHT], 3500) or {}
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
                p64_from = 1 if delta_lanes[thorn_n] else 0  # (v907 p64) the planner's first pick keeps the first slot
                for pebble_x in birch_lane[p64_from:3]:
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
            birch_lane = [pebble_x for pebble_x in birch_lane if not P63_STOCK_LABEL.fullmatch(willow_words(pebble_x))]  # (v907 p63) never asked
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
        # P8 (d): drop matching by spelled() words (colour = color, plurals), equal only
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
        # P8 (d): in a reply to an ask, list-of-string values are notices (a dropped requirement, a new budget); they go
        # to the note reader with its summary queued for the director, and only the reply string goes to the reply reader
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
        return self.json_reply("\n".join(cedar_lines), thorn_models, 2500) or {}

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
        # P1-1: the shopper approved a basket, the cart differs now, no message is left to approve again, and every
        # approved line can still be ordered within the budget: hold the order once and name the approved basket.
        if self.__dict__.get("w30_lock_done") or not any(pebble_d["stage"] == "order" and pebble_d["messages"] > 0 for pebble_d in self.fjord_duties):
            return ""
        if not self.umber_due_gate("order") or self.onyx_limit_msg - self.zephyr_used_msg > 0:
            return ""
        w30_marks = [w30_m for w30_st, w30_m in self.sable_passes_gate if w30_st == "order"]
        if len(w30_marks) != 1:
            return ""
        w30_mark = w30_marks[0].rsplit("#", 1)[0]
        if w30_mark == self.pebble_mark_cart():
            return ""  # same basket, only the task version moved: nothing to restore
        if not any(("(cart then: " + w30_mark + ")") in str(w30_ln) for w30_ln in self.kestrel_log_done):
            return ""  # review F2: no shopper message went out while the cart was that basket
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
                return ""  # review F1: a line over a per-item budget
            w30_total += (w30_p or 0) * (w30_q if thorn_num_is(w30_q) else 1)
        if not w30_each and thorn_num_is(self.lumen_budget) and w30_total > self.lumen_budget + 1e-9:
            return ""  # review F1: the approved basket is over the order budget now
        w30_cur = dict(self.delta_lines_cart)
        w30_changed = len({w30_i for w30_i, _q in w30_lines if w30_cur.get(w30_i) != _q} | {w30_i for w30_i in w30_cur if w30_i not in {w30_x for w30_x, _q in w30_lines}})
        if self.sable_left() < self.umber_reserve() + 1 + w30_changed:
            return ""  # review F3: no room to restore the basket and order
        self.w30_lock_done = True
        w30_txt = ", ".join("%s x %s" % (w30_i, w30_q) for w30_i, w30_q in w30_lines)
        self.raven_trace.append({"kind": "w30_approved_lock", "approved": w30_lines})
        return ("The shopper approved this exact basket: %s. The cart has changed since that approval and no message is left "
                "to ask again, so an order of a different basket goes against the shopper's approval. Put the cart back to "
                "exactly that basket (the same listings and quantities), then place the order." % w30_txt)

    def duty_total_line(self):
        # (v904 p2) cart total = quantity held x the latest price the store showed, summed; "" when a line has no known price
        parts, total = [], 0
        fig = lambda x: str(int(x)) if float(x).is_integer() else ("%.2f" % x).rstrip("0").rstrip(".")  # never an exponent form
        for line_id in self.yarrow_ids_cart():
            units, each = self.indigo_held(line_id), self.lumen_price(line_id)
            if each is None or units is None:
                return ""
            total += units * each
            parts.append("%s: %s x %s" % (line_id, units, fig(each)))
        if not parts:
            return ""
        return "CART TOTAL IN THE STORE'S OWN FIGURES (units x the latest price shown, summed): " + fig(total) + " (" + "; ".join(parts) + ")"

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
            sum_line = self.duty_total_line()  # (v904 p2) the figure a reporting duty needs, in the store's own figures
            if sum_line:
                ember_blocks.insert(5, sum_line)
            if self.heron_changes:
                ember_blocks.append("STORE NOTES SEEN:\n" + "\n".join(self.heron_changes[-4:]))
            ember_blocks.append("Messages left: %d   Steps left: %d (the %s itself uses one step)" % (
                max(0, self.onyx_limit_msg - self.zephyr_used_msg), self.sable_left(), "order" if kestrel_stage == "order" else "ending"))
            ember_blocks.append("TOOLS:\n" + "\n".join(fjord_tl))
            umber_ans = self.json_reply("\n\n".join(ember_blocks), [BIRCH_HEAVY, THORN_LIGHT] if birch_nudged else [THORN_LIGHT, BIRCH_HEAVY], 3500)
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
                self.sable_passes_gate.add((kestrel_stage, self.gate_mark()))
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
                ember_text = self.p80_duty_probe(ember_text, sable_due)  # (v907 p85 = p80) a property-less duty question also asks one label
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
        umber_ans = self.json_reply(zephyr_p, [THORN_LIGHT, INDIGO_SPARE], 2500) or {}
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
        if umber_rec:
            self.event_seen = True  # (v904 p7) the task changed under the agent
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
            cedar_m = grove_marks_fit(". ".join(grove_strs) + ". " + ". ".join(kestrel_ents))  # (v905 p39) no span runs across fields
            cedar_m["text"] = " ".join(grove_strs)  # (v905 p36)
            lumen_marks[onyx_i] = cedar_m
            for cedar_code, willow_codes in cedar_m["notes"]:
                delta_partfits.setdefault(cedar_code, set()).update(willow_codes)
        self.raven_partfits_fit = delta_partfits
        self.p36_continuations(lumen_marks)
        self.juniper_cache_fit = (key, lumen_marks)
        return lumen_marks

    def p36_continuations(self, lumen_marks):
        # (v905 p36) A: "See part B for the rest" + B: "Part A also fits: Z" -> A fits Z (own codes learned when unbracketed)
        cedar_refs = set()
        for cedar_m in lumen_marks.values():
            if cedar_m["pointer"]:
                cedar_refs.add(cedar_m["pointer"])
            cedar_refs |= {cedar_code for cedar_code, _grove_ in cedar_m["notes"]}
        grove_owner = {}
        for onyx_i, cedar_m in lumen_marks.items():
            juniper_own = cedar_m["own"]
            if juniper_own not in cedar_refs:  # (v905 p37) the code other pages name it by wins over a bracketed code none names
                pebble_mine = {cedar_m["pointer"]} | {cedar_code for cedar_code, _grove_ in cedar_m["notes"]}
                maple_c = sorted({kestrel_t.upper() for kestrel_t in re.findall(AMBER_PART_V18, cedar_m.get("text") or "")} & cedar_refs - pebble_mine)
                juniper_own = maple_c[0] if len(maple_c) == 1 else juniper_own
            cedar_m["own_seen"] = juniper_own
            if juniper_own:
                grove_owner.setdefault(juniper_own, onyx_i)
        for onyx_i, cedar_m in lumen_marks.items():
            cedar_m["cont"] = []
            birch_b = grove_owner.get(cedar_m["pointer"]) if cedar_m["pointer"] else None
            if birch_b and birch_b != onyx_i and cedar_m["own_seen"]:
                for cedar_code, willow_codes in lumen_marks[birch_b]["notes"]:
                    if cedar_code == cedar_m["own_seen"]:
                        cedar_m["cont"] += [indigo_c for indigo_c in willow_codes if indigo_c not in cedar_m["cont"]]

    def umber_set_fit(self, onyx_i, direct=False):
        cedar_m = self.quill_index_fit().get(onyx_i)
        if not cedar_m:
            return set()
        grove_s = set(cedar_m["works"]) | set(cedar_m.get("cont") or [])  # (v905 p36) a valid continuation counts in both modes
        if cedar_m["own"] and not direct:  # (v904 p16) direct = the listing's own codes, no continuation notes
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
        if self.part_tools:  # (v904 p6) this store has a facts-only reader: only a full-record view reads a page
            return onyx_i in self.full_seen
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

    def p62_pick_measure(self):
        # (v907 p62) the measure a least / most pick weighs, else ""
        if self.willow_pick() in ("any", "cheapest") or not isinstance(self.fjord_brief, dict):
            return ""
        return str(self.fjord_brief.get("pick_measure") or "").strip()[:60]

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
        p62_measure = self.p62_pick_measure()
        if p62_measure:  # (v907 p62) a least / most pick: the judge also states each substitute's value of the measure
            zephyr_p += ("\n\nThe request wants the " + self.willow_pick() + " " + p62_measure + ": give each entry also \"measure\" "
                         "(that listing's " + p62_measure + " as a plain number, in one unit for every entry, or null when its record does not state it).")
        umber_ans = self.json_reply(zephyr_p, list(reversed(maple_js)), 3500) or {}
        indigo_cart = set(self.yarrow_ids_cart())
        maple_kept = []
        indigo_fits = umber_ans.get("fits")
        p62_vals = {}  # (v907 p62) substitute -> its value of the pick's measure
        for fjord_e in (indigo_fits if isinstance(indigo_fits, list) else ([indigo_fits] if indigo_fits is not None else [])):
            onyx_i = str(fjord_e.get("id")) if isinstance(fjord_e, dict) else str(fjord_e)
            fjord_pr = fjord_e.get("price") if isinstance(fjord_e, dict) else None
            fjord_pr = fjord_pr if thorn_num_is(fjord_pr) else float("inf")
            if onyx_i in self.fjord_rows and onyx_i not in grove_lost and onyx_i not in self.raven_gone and onyx_i not in indigo_cart and onyx_i not in [grove_k for grove_k, _grove_ in maple_kept]:
                maple_kept.append((onyx_i, fjord_pr))
                p62_vals[onyx_i] = fjord_e.get("measure") if isinstance(fjord_e, dict) and thorn_num_is(fjord_e.get("measure")) else None  # (v907 p62)
        if self.willow_pick() == "cheapest":
            maple_kept.sort(key=lambda pebble_x: pebble_x[1])
        elif p62_measure:  # (v907 p62) the pick's measure decides; a substitute with no stated value comes last
            p62_sign = 1 if self.willow_pick() == "least" else -1
            maple_kept.sort(key=lambda pebble_x: (p62_vals.get(pebble_x[0]) is None, p62_sign * (p62_vals.get(pebble_x[0]) or 0), pebble_x[1]))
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
        umber_ans = self.json_reply(zephyr_p, [THORN_LIGHT], 4000) if maple_js else None
        if BIRCH_HEAVY in maple_js and not self.willow_credit_no and not self.ember_fits_audit(umber_ans):
            pebble_a2 = self.json_reply(zephyr_p, [BIRCH_HEAVY], 4000)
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
        # P5: a cap the compare tool states in words ("Compare up to 3 listings"); 0 when none is stated or it is below 2.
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
        # P5: a failed compare teaches a size only when it held >= 2 ids, was larger than a size that already worked, and
        # every id is a listing row seen here (a bad reference fails with the same text in some stores).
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
        self.sable_loop_work(LUMEN_CAP_TURN, self.purse_hard())
        if not self.kestrel_finished:
            kestrel_t = self.cedar_finish(True)
            if kestrel_t and not self.kestrel_finished and not self.heron_broke_store and not self.willow_credit_no and self.sable_left() > 1:
                self.fjord_convo.append({"role": "user", "content": "[Cairn] Cairn attempted to finish, and " + kestrel_t +
                                   "\nFollow the store's answer and then finish.\n" + self.umber_status()})
                self.sable_loop_work(self.raven_turns + 10, self.purse_hard() + 0.01)
        for _grove_ in range(2):
            if self.kestrel_finished:
                break
            kestrel_t = self.cedar_finish()
            if not kestrel_t or self.kestrel_finished or self.heron_broke_store or self.willow_credit_no or self.sable_left() <= 1:
                break
            self.fjord_convo.append({"role": "user", "content": "[Cairn] Cairn attempted to finish, and " + kestrel_t +
                               "\nFollow the store's answer and then finish.\n" + self.umber_status()})
            self.sable_loop_work(self.raven_turns + 6, self.purse_hard() + YARROW_ROOM_HEAVY)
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

    @raven_soft("")
    def p48_series_step(self):
        # (v906 p48) each fitting part without a cart line: search it by the series code its device candidate names (once per code)
        if not self.willow_pairs_fit or self.kestrel_finished or self.pebble_checkouts:
            return ""
        vale_tpl = self.fjord_template_value()
        if not vale_tpl or self.vale_clock() > THORN_DEADLINE_HUNT:
            return ""
        pebble_tool, willow_fixed, fjord_field = vale_tpl
        willow_sc = self.zephyr_schemas.get(pebble_tool) or {}
        vale_fi = self.quill_index_fit()
        p48_cart = [onyx_i for onyx_i in self.yarrow_ids_cart() if self.indigo_held(onyx_i) > 0]
        cedar_lines = []
        for vale_part, main in self.willow_pairs_fit:
            if any(self.ember_owns(vale_part, self.thorn_of_label(onyx_i)) for onyx_i in p48_cart):
                continue
            nectar_sysm = self.cedar_system(vale_part, main)
            if not nectar_sysm or nectar_sysm[0] != vale_part:
                continue
            delta_fam = nectar_sysm[2]
            p48_dev = [onyx_i for onyx_i in p48_cart if self.ember_owns(main, self.thorn_of_label(onyx_i))]
            if not p48_dev:
                umber_reqs = self.grove_resolved(main)
                if umber_reqs is None:
                    continue
                p48_dev = [onyx_i for onyx_i in self.birch_listings_item(main) if onyx_i in self.indigo_full and self.onyx_buyable(onyx_i)
                           and self.birch_proves(onyx_i, main, umber_reqs)][:2]
            p48_codes = []
            for onyx_i in p48_dev:
                for cedar_f in sorted(set((vale_fi.get(onyx_i) or {}).get("named", [])) & delta_fam):
                    if cedar_f not in p48_codes:
                        p48_codes.append(cedar_f)
            p48_noun = _INDIGO_ALNUMI.findall(self.nectar_words_hunt(vale_part)[0] or self.cedar_label_home(vale_part) or self.items[vale_part - 1].kestrel_shelf or self.items[vale_part - 1].indigo_name)
            p48_val = next((_INDIGO_ALNUMI.findall(onyx_v) for onyx_v, _grove_ in self.grove_words_value(vale_part) if 1 <= len(_INDIGO_ALNUMI.findall(onyx_v)) <= 2), [])
            for cedar_f in p48_codes[:P48_CODES]:
                p48_ws = []
                for thorn_w in [cedar_f] + p48_val + p48_noun:  # the code, a short stated value, the noun: 4 words a store may keep
                    if thorn_w.lower() not in [pebble_x.lower() for pebble_x in p48_ws]:
                        p48_ws.append(thorn_w)
                indigo_q = " ".join(p48_ws[:4])
                if indigo_q.lower() in self.p48_done or self.sable_left() - self.umber_reserve() < self.p46_room() + 2:
                    continue
                self.p48_done.add(indigo_q.lower())
                zephyr_a = dict(willow_fixed)
                zephyr_a[fjord_field] = indigo_q
                zephyr_a, cedar_f2 = amber_args_shape(zephyr_a, willow_sc)
                if cedar_f2:
                    continue
                juniper_r = self.pebble_env(pebble_tool, zephyr_a)
                if juniper_r is None or self.kestrel_finished:
                    break
                thorn_o = juniper_r.get("observation")
                self.juniper_observe(pebble_tool, thorn_o)
                p48_ids = [onyx_i for onyx_i, _grove_ in self.pebble_of_records(thorn_o)]
                p52_q = " ".join(([cedar_f] + [thorn_w for thorn_w in p48_noun if thorn_w.lower() != cedar_f.lower()])[:4])
                if not p48_ids and p48_val and p52_q.lower() not in self.p48_done and self.sable_left() - self.umber_reserve() >= self.p46_room() + 2:
                    self.p48_done.add(p52_q.lower())  # (v906 p52) 0 rows: once more with the code and the noun only
                    p52_a = dict(willow_fixed)
                    p52_a[fjord_field] = p52_q
                    p52_a, cedar_f2 = amber_args_shape(p52_a, willow_sc)
                    juniper_r = None if cedar_f2 else self.pebble_env(pebble_tool, p52_a)
                    if self.kestrel_finished:
                        break
                    if juniper_r is not None:
                        indigo_q, zephyr_a, thorn_o = p52_q, p52_a, juniper_r.get("observation")
                        self.juniper_observe(pebble_tool, thorn_o)
                        p48_ids = [onyx_i for onyx_i, _grove_ in self.pebble_of_records(thorn_o)]
                p48_more, _grove_ = self.p9_fetch_pages(pebble_tool, zephyr_a, thorn_o, 2, 2)
                p48_ids += [onyx_i for onyx_i in p48_more if onyx_i not in p48_ids]
                p48_mine = [onyx_i for onyx_i in p48_ids if self.ember_owns(vale_part, self.thorn_of_label(onyx_i))]
                cedar_lines.append(dump(indigo_q) + " (item %d, %s): " % (vale_part, self.items[vale_part - 1].indigo_name) + (self.cedar_show(thorn_o)[:1500] if p48_mine else "no row of the item's kind"))
                self.raven_trace.append({"kind": "p48_series", "item": vale_part, "query": indigo_q, "rows": [len(p48_ids), len(p48_mine)]})
        if not cedar_lines:
            return ""
        return ("[Cairn searched each part that must fit the device by the series code the device candidate names, at one step per "
                "page; pick each part among these rows (open them before buying)]\n" + "\n".join(cedar_lines))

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
            p48_txt = self.p48_series_step()  # (v906 p48) parts searched by the device candidate's series code
            if p48_txt:
                self.fjord_convo.append({"role": "user", "content": p48_txt + "\n" + self.umber_status()})
            self.vale_trim()
            self.raven_turns += 1
            juniper_msg = self.ask_model(self.fjord_convo, [THORN_LIGHT, INDIGO_SPARE], GROVE_CAP_DIRECTOR, self.quill_offered())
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
        umber_ans = self.json_reply(zephyr_p, [THORN_LIGHT, BIRCH_HEAVY], 2500) or {}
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

    def p46_room(self, p46_base=12):
        # (v906 p46) a constant spare-step room scaled to the step budget: the base from 5 x base steps up, never below 6
        try:
            return min(p46_base, max(DELTA_ROOM_PAGE_LAST, int(self.raven_steps_budget) // P46_SHARE))
        except (TypeError, ValueError):
            return p46_base

    @raven_soft(False)
    def p46_told_view(self, args):
        # (v906 p46) the search text holds a word of a live value the shopper told (any item)
        p46_q = {p18_sing(thorn_w) for onyx_v in args.values() if isinstance(onyx_v, str) for thorn_w in _INDIGO_WORDRUN.findall(onyx_v.lower())}
        if not p46_q:
            return False
        for lumen_it in self.items:
            for juniper_r in lumen_it.heron_told:
                if juniper_r in lumen_it.ember_dropped or ":" not in juniper_r:
                    continue
                p46_ws = [p18_sing(thorn_w) for thorn_w in p19_words(juniper_r.split(":", 1)[1]) if len(thorn_w) >= 3 and _PEBBLE_LETTER.search(thorn_w)]
                if any(thorn_w in p46_q for thorn_w in p46_ws):
                    return True
        return False

    def lumen_page_auto(self, pebble_tool, args, onyx_obs):
        self.cedar_paged = []
        if not THORN_PICKS3.fullmatch(self.willow_pick()) and not self.p42_cart_broken():  # (v906 p42)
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
        p41_cap = max(GROVE_PAGES_AUTO, -(-P41_ROWS_AUTO // max(1, thorn_shown)))  # (v906 p41) pages the rows allowance buys
        p41_cap *= max(1, min(P65_ITEMS_CAP, len(self.items)))  # (v907 p65) per requested item
        p46_told = self.p46_told_view(args)
        p46_rm = self.p46_room() if p46_told else 12
        if p46_told:
            p41_cap = max(p41_cap, self.sable_read_pages + 2)  # (v906 p46) a view of a told value is read to its reach
        if yarrow_need > 2 and self.sable_read_pages + 2 <= p41_cap and self.sable_left() - self.umber_reserve() - 2 >= p46_rm:
            yarrow_need = 2
        fjord_room = DELTA_ROOM_PAGE_LAST if yarrow_need == 1 else p46_rm  # (v906 p46)
        if yarrow_need > 2 or self.sable_read_pages + yarrow_need > p41_cap or self.sable_left() - self.umber_reserve() - yarrow_need < fjord_room:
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

    @raven_soft(False)
    def p42_cart_broken(self):
        # (v906 p42) a store note arrived and the cart is no valid basket: the store refused to finish it as it stands, or by our
        # own reading it is empty, holds a sold-out line, or totals over the live budget at the prices read now
        if not self.vale_heard:
            return False
        if self.pebble_checkouts and self.nectar_at_refused >= self.umber_at_changed_cart:
            return True
        p42_ids = list(self.yarrow_ids_cart())
        if not p42_ids:
            return bool(self.yarrow_carted_ever)  # emptied after a line was held (not: nothing picked yet)
        if any(not self.onyx_buyable(onyx_i) for onyx_i in p42_ids):
            return True
        p42_pr = [self.lumen_price(onyx_i) for onyx_i in p42_ids]
        if not thorn_num_is(self.lumen_budget) or any(zephyr_p is None for zephyr_p in p42_pr):
            return False
        if self.fjord_brief.get("budget_scope") == "each":
            return any(zephyr_p > self.lumen_budget + 1e-9 for zephyr_p in p42_pr)
        return sum(zephyr_p * self.indigo_held(onyx_i) for zephyr_p, onyx_i in zip(p42_pr, p42_ids)) > self.lumen_budget + 1e-9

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
        if self.raven_steps_budget >= FJORD_LINE_STEP_BIG or self.willow_pick() != "cheapest" or self.sable_left() - self.umber_reserve() < self.p46_room(THORN_ROOM_DEAR) or not self.birch_key_cat() or not lumen_st:  # (v906 p46)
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
            if dump([self.sable_of_live(lumen_it) for lumen_it in self.items]) != self.p24_hunt_live:  # (v905 p24) needs changed mid-hunt
                lumen_st["refused"] = True  # ends the word loop too (it ignores this call's result)
                return False, False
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
                if dump([self.sable_of_live(lumen_it) for lumen_it in self.items]) != self.p24_hunt_live:  # (v905 p24) no next page either
                    lumen_st["refused"] = True
                    break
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
        # Learned reachable depth (in rows) of this tool's result window: a page whose next token is gone while the
        # count still exceeds the rows up to and including that page. None when no such page was seen.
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
        # (e1) gate: how many more pages (0-2) of a value query to read.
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
        while p9_want > 0 and self.sable_left() - self.umber_reserve() < self.p46_room() + p9_want:  # (v906 p46)
            p9_want -= 1
        return p9_want

    @raven_soft(lambda: ([], 0))
    def p9_fetch_pages(self, pebble_tool, args, onyx_obs, p9_want, p9_max_steps, p9_reuse=False):
        # Follow next tokens from onyx_obs: at most p9_want pages, at most p9_max_steps store calls. A page already
        # remembered under the same sable_mark_call key is reused for free while no world note has arrived (or always,
        # with p9_reuse, when only the row ids matter). Only tools whose result shape is already known are paged.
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

    def p65_cheap_many(self):
        # (v907 p65) a lowest-price pick over 2+ requested items
        return self.willow_pick() == "cheapest" and len(self.items) >= 2

    def raven_pages_value(self, pebble_tool, quill_vs, vale_stop):
        zephyr_big = self.raven_steps_budget >= FJORD_LINE_STEP_BIG
        if (self.willow_pick() != "cheapest" and not zephyr_big) or self.yarrow_swept:
            return []
        ember_ck = self.birch_key_cat()
        indigo_q = []
        for thorn_n, zephyr_a, thorn_o in quill_vs:
            birch_pl = self.delta_paging(pebble_tool, thorn_o)
            if not birch_pl or birch_pl[3] is None or not (QUILL_MIN_SWEEP <= birch_pl[0] <= EMBER_MAX_SWEEP or
                                                           (birch_pl[0] > EMBER_MAX_SWEEP and (self.p9_near_end(pebble_tool, birch_pl) or self.p65_cheap_many()))):  # (v907 p65)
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
        if self.p65_cheap_many():
            grove_k = max(grove_k, min(P65_ITEMS_CAP, len(self.items)))  # (v907 p65) one sweep per item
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
        while birch_pl and birch_pl[3] is not None and fjord_read < (P65_PAGES_CHEAP if self.p65_cheap_many() else JUNIPER_PAGES_VS) and vale_stop - self.juniper_step >= JUNIPER_KEEP_SWEEP and not self.kestrel_finished and raven_guard < 100:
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
_P32_GLUED = re.compile(r"(\d+)([a-z]{1,4})")  # (v905 p32) a number glued to a short unit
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
    willow_out = []
    for kestrel_t in _CEDAR_TOK_PROOF.findall(willow_words(ember_text)):
        cedar_m = _P32_GLUED.fullmatch(kestrel_t)  # (v905 p32) '12v' = '12' + 'v'
        willow_out += [cedar_m.group(1), cedar_m.group(2)] if cedar_m else [kestrel_t]
    return willow_out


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
        return self.p56_carries(onyx_i, vale_req)  # (v906 p56) a presence need: the property's own word on the listing

    def p56_words(self, grove_s):
        # (v906 p56) the content words of a text, singular (3+ characters with a letter, function words left out)
        return {p18_sing(thorn_w) for thorn_w in _INDIGO_WORDRUN.findall(str(grove_s).lower()) if len(thorn_w) >= 3 and _PEBBLE_LETTER.search(thorn_w) and thorn_w not in W30_FUNC}

    @raven_soft(False)
    def p56_presence(self, onyx_i, vale_req):
        # (v906 p56) no read record of the listing's kind keys the property and no fact value of that kind carries a word of the
        # value beyond the property's own words: the value can only say that the property is there
        sable_prop, _grove_, yarrow_val = str(vale_req).partition(":")
        p56_pw = self.p56_words(sable_prop)
        if not p56_pw or not yarrow_val.strip() or self.nectar_measured(vale_req) is not None or PEBBLE_OPENX_V3.search(willow_words(yarrow_val)):
            return False
        if re.search(r"\d", yarrow_val) or YARROW_WHOLE_V4.fullmatch(yarrow_val.strip()) or any(_P56_NEG.fullmatch(thorn_w) for thorn_w in _INDIGO_WORDRUN.findall(yarrow_val.lower())):
            return False  # a number or a negation is a value, not a presence
        grove_lab = self.thorn_of_label(onyx_i)
        p56_key = (grove_lab, str(vale_req), len(self.indigo_full), len(self.fjord_rows))
        p56_memo = self.__dict__.setdefault("p56_memo", {})
        if p56_key in p56_memo:
            return p56_memo[p56_key][0]
        lumen_ps = delta_spelled(sable_prop)
        p56_vw = self.p56_words(yarrow_val) - p56_pw
        if len(p56_vw) > 2:
            return False  # a phrase ('sitting on the shelf, ready to go out the door') is a description, not a presence
        p56_kind =[cedar_block_attr(self.indigo_full.get(onyx_j)) or {} for onyx_j in [onyx_i] + [onyx_j for onyx_j in self.indigo_full if onyx_j != onyx_i]
                    if onyx_j == onyx_i or self.thorn_of_label(onyx_j) == grove_lab]
        p56_whole = {}  # a one-word value -> the keys that hold it as their WHOLE value ('yes' under several keys = an answer)
        for cedar_block in p56_kind:
            for grove_k, onyx_v in cedar_block.items():
                if _INDIGO_WORDRUN.fullmatch(str(onyx_v).strip().lower()):
                    p56_whole.setdefault(str(onyx_v).strip().lower(), set()).add(str(grove_k).lower())
        p56_out = True
        for cedar_block in p56_kind:
            if any(quill_names(lumen_ps, delta_spelled(grove_k)) for grove_k in cedar_block):
                p56_out = False  # the kind keys the property: its records give it real values
                break
            if p56_vw and any(p56_vw & self.p56_words(onyx_v) for onyx_v in cedar_block.values() if len(p56_whole.get(str(onyx_v).strip().lower(), ())) < 2):
                p56_out = False  # the kind's own values use a word of the value: it names a real value
                break
        p56_kk = set()  # the keys under which the kind's records carry the property's word
        for cedar_block in (p56_kind if p56_out else []):
            for grove_k, onyx_v in cedar_block.items():
                if any(self.p56_said(umber_piece, p56_pw) for umber_piece in re.split(r"[,;|/]", str(onyx_v))):
                    p56_kk.add(str(grove_k))
        p56_memo[p56_key] = (p56_out, p56_kk)
        return p56_out

    def p56_same(self, thorn_a, thorn_b):
        # (v906 p56) one word in two forms: equal, or a shared stem of 5+ letters with endings of at most 3 ('resistance' /
        # 'resistant', 'embroidery' / 'embroidered'; never 'light' / 'lightweight')
        if thorn_a == thorn_b:
            return True
        grove_k = 0
        while grove_k < min(len(thorn_a), len(thorn_b)) and thorn_a[grove_k] == thorn_b[grove_k]:
            grove_k += 1
        return grove_k >= 5 and len(thorn_a) - grove_k <= 3 and len(thorn_b) - grove_k <= 3

    def p56_said(self, grove_s, p56_pw):
        # (v906 p56) the text carries every property word (p56_same), none of them right after a negator (two words back) or
        # right before 'free'
        p56_ts = [p18_sing(thorn_w) for thorn_w in _INDIGO_WORDRUN.findall(str(grove_s).lower())]
        for kestrel_w in p56_pw:
            if not any(self.p56_same(kestrel_w, thorn_w) and not any(_P56_NEG.fullmatch(pebble_x) for pebble_x in p56_ts[max(0, grove_k - 2):grove_k])
                       and not (grove_k + 1 < len(p56_ts) and _P56_FREE.fullmatch(p56_ts[grove_k + 1])) for grove_k, thorn_w in enumerate(p56_ts)):
                return False
        return True

    def p56_carries(self, onyx_i, vale_req):
        # (v906 p56) a presence need is stated by one fact value element or the title carrying the property's words
        if not self.p56_presence(onyx_i, vale_req):
            return False
        p56_pw = self.p56_words(str(vale_req).partition(":")[0])
        cedar_block = cedar_block_attr(self.indigo_full.get(onyx_i)) or {}
        if any(self.p56_said(umber_piece, p56_pw) for onyx_v in cedar_block.values() for umber_piece in re.split(r"[,;|/]", str(onyx_v))):
            return True
        p56_kk = self.p56_memo.get((self.thorn_of_label(onyx_i), str(vale_req), len(self.indigo_full), len(self.fjord_rows)), (False, set()))[1]
        if any(str(grove_k) in p56_kk for grove_k in cedar_block):
            return False  # the listing fills a key where its kind states the property: its title does not stand in for it
        return self.p56_said(self.fjord_of_title(onyx_i), p56_pw)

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
            p57_d = self.p57_split(None, sable_prop, yarrow_val)  # (v906 p57) a key-repeating word is not asked of the key's value
            if p57_d:
                cedar_vt = set(ember_tokens_proof(" ".join(p57_d))) or cedar_vt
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
        yarrow_val = self.p50_value_core(sable_prop, yarrow_val)  # (v906 p50) "at least 6 us size" -> "at least 6 us"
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
        if not maple_kept and zephyr_u:
            maple_kept = self.p50_title_nums(onyx_i, zephyr_u, cedar_block, sable_prop)  # (v906 p50) the title restates it in the unit
        if not maple_kept:
            return None
        if willow_fl:
            return any(pebble_x >= onyx_want - 1e-9 for pebble_x in maple_kept)
        return any(abs(pebble_x - onyx_want) <= 1e-9 for pebble_x in maple_kept)

    @raven_soft(list)
    def p50_title_nums(self, onyx_i, p50_unit, cedar_block, sable_prop):
        # (v906 p50) a fact names the property in another unit: the one number the title writes with the need's unit, else none
        lumen_ps = delta_spelled(sable_prop)
        if not p50_unit or not any(quill_names(lumen_ps, delta_spelled(grove_k)) for grove_k in cedar_block):
            return []
        yarrow_tk = self.sable_key_title() or "title"
        kestrel_t = str((self.indigo_full.get(onyx_i) or {}).get(yarrow_tk) or (self.fjord_rows.get(onyx_i) or {}).get(yarrow_tk) or "").lower()
        p50_nums = {float(cedar_m.group(1)) for cedar_m in re.finditer(r"(?<![\d.])(\d+(?:\.\d+)?)\s*-?\s*" + re.escape(p50_unit.lower()) + r"(?![a-z])", kestrel_t.replace(",", ""))}
        return sorted(p50_nums) if len(p50_nums) == 1 else []

    def p50_value_core(self, sable_prop, yarrow_val):
        # (v906 p50) a measured value that repeats its own property's words after the amount ("at least 6 us size") loses them
        p50_pw = delta_spelled(sable_prop)
        p50_ws = str(yarrow_val).split()
        while len(p50_ws) > 2 and p50_pw and delta_spelled(p50_ws[-1]) and delta_spelled(p50_ws[-1]) <= p50_pw:
            p50_ws.pop()
        return " ".join(p50_ws)

    def p25_ref_head(self, juniper_r):
        # (v905 p25) the words of a reference requirement before its reference noun, kept when they compare or negate ("not ever the")
        onyx_v = juniper_r.split(":", 1)[1] if ":" in juniper_r else juniper_r
        cedar_m = _P25_REF_NOUN.search(onyx_v)
        kestrel_hd = onyx_v[:cedar_m.start()].strip() if cedar_m else ""
        return (kestrel_hd + " ") if kestrel_hd and (_NECTAR_CMP_E2.search(kestrel_hd) or _P25_NEGATE.search(kestrel_hd)) else ""

    def grove_resolved(self, thorn_n):
        pebble_ptrs = {kestrel_t for (onyx_i, kestrel_t) in self.indigo_refs if onyx_i == thorn_n}
        willow_out = []
        for juniper_r in self.umber_judged(thorn_n):
            if juniper_r in pebble_ptrs:
                onyx_v = str(self.lumen_values_ref.get(juniper_r) or "")
                if not onyx_v or onyx_v.startswith(RAVEN_LEAD_PLACEHOLDER) or PEBBLE_OPENX_V3.search(willow_words(onyx_v)):
                    return None
                willow_out.append(juniper_r.split(":", 1)[0].strip() + ": " + self.p25_ref_head(juniper_r) + onyx_v)  # (v905 p25)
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

    def quill_link_code(self, umber_piece, maple_dev, direct=False):
        vale_fi = self.quill_index_fit()
        onyx_dm = (vale_fi.get(maple_dev) or {}).get("models") or []
        if not onyx_dm:
            return False
        ember_bar = (vale_fi.get(umber_piece) or {}).get("barred", [])
        return any(quill_covers_code(indigo_c, pebble_d) for indigo_c in self.umber_set_fit(umber_piece, direct) for pebble_d in onyx_dm) and not any(quill_covers_code(pebble_b, pebble_d) for pebble_b in ember_bar for pebble_d in onyx_dm)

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
            grove_ok, cont = True, False
            for zephyr_p in pebble_parts:
                nectar_sysm = self.cedar_system(zephyr_p, main)
                indigo_fits, direct_fits = [], []
                for indigo_c in indigo_q[zephyr_p]:
                    if nectar_sysm:
                        indigo_carried, thorn_naming = (indigo_c, pebble_d) if nectar_sysm[0] == zephyr_p else (pebble_d, indigo_c)
                        onyx_good = self.thorn_holds_link(indigo_carried, thorn_naming, nectar_sysm[2]) is True
                    else:
                        onyx_good = self.quill_link_code(indigo_c, pebble_d)
                        if onyx_good and self.quill_link_code(indigo_c, pebble_d, True):
                            direct_fits.append(indigo_c)  # (v904 p16) fits by its own words
                    if onyx_good and self.cond_rules and self.p73_broken([pebble_d, indigo_c], zephyr_p):  # (v907 p73)
                        onyx_good = False
                    if onyx_good:
                        indigo_fits.append(indigo_c)
                        if nectar_sysm:
                            direct_fits.append(indigo_c)
                if not indigo_fits:
                    grove_ok = False
                    break
                cont = cont or not direct_fits
                vale_best = min(direct_fits or indigo_fits, key=lambda onyx_i: self.lumen_price(onyx_i))
                cedar_lines[vale_best] = self.items[zephyr_p - 1].vale_quantity
                yarrow_total += self.lumen_price(vale_best) * self.willow_factor_cost(zephyr_p)
            if not grove_ok or len(cedar_lines) != len(self.items) or (self.cond_rules and self.p73_broken(list(cedar_lines))):  # (v907 p73)
                continue
            if thorn_num_is(self.lumen_budget) and self.fjord_brief.get("budget_scope") != "each" and yarrow_total > self.lumen_budget + 1e-9:
                continue
            kestrel_sets.append({"ids": list(cedar_lines), "lines": cedar_lines, "total": yarrow_total, "cont": cont})
        kestrel_sets.sort(key=lambda grove_s: (grove_s["cont"], grove_s["total"], sorted(grove_s["ids"])))  # (v904 p16) direct first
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
            lumen_it = self.items[onyx_own[0] - 1]
            vale_freed = not umber_reqs and bool(lumen_it.ember_dropped) and not self.sable_of_live(lumen_it)  # (v905 p40) every need dropped
            sable_cands = [onyx_i for onyx_i in self.indigo_full if onyx_i not in indigo_cart and onyx_i not in self.raven_gone and self.onyx_buyable(onyx_i) and not self.nectar_out_sold(onyx_i)
                     and self.thorn_of_label(onyx_i) == grove_lab and self.lumen_price(onyx_i) is not None and self.lumen_price(onyx_i) < zephyr_p - 1e-9
                     and (bool(cedar_block_attr(self.indigo_full.get(onyx_i))) if vale_freed else self.birch_proves(onyx_i, onyx_own[0], umber_reqs))
                     and self.willow_links_keeps(onyx_own[0], onyx_i, indigo_cart)
                     and self.p33_fit_ok(onyx_own[0], onyx_i) and not self.p34_hands_req(onyx_own[0], onyx_i)]  # (v905 p33 / p34)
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
        return (" Fit by code: " + "; ".join(maple_kept[:3]) + ". The store settles compatibility through these codes; a purpose, a size "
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
                    if (not self.quill_qty_gives(cedar_block, juniper_r.split(":", 1)[0], zephyr_u) and not (zephyr_u and self.p50_title_nums(thorn_line, zephyr_u, cedar_block, juniper_r.split(":", 1)[0]))) or self.grove_misread(cedar_block, juniper_r):  # (v906 p50)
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
                 and self.lumen_price(onyx_i) is not None and self.birch_proves(onyx_i, thorn_n) and self.p33_fit_ok(thorn_n, onyx_i)]  # (v905 p35)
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
            sable_cands = [onyx_i for onyx_i in sable_cands if onyx_i not in self.raven_gone and self.onyx_words_meets(onyx_i, thorn_n, True) and not self.cedar_label_narrower(onyx_i, thorn_n)]  # C15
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
                    texts.append(". ".join(strs) + ". " + ". ".join(ents))  # (v905 p39)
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
                if not val.strip() or not re.search(r"\b(?:models?|cars?|vehicles?|compatib(?:le|ility)|fits?|fitting|fitment)\b", r, re.I):
                    continue
                # a need that excludes the code ('not for the DRT6110', 'any car except DRT6110') asks for no fit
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
                t = ("%s (item %d, %s, requires '%s'); seen listings of that item whose page states that they fit %s: %s; replace the line with one of them that also meets the item's other requirements (if none does, search with the item's other words, since the search does not match such codes, and read each page's fit text)" % (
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

    def onyx_check_cart(self, pebble_planned=None, lumen_limit=None):
        quill_ids = list(pebble_planned) if pebble_planned else self.yarrow_ids_cart()
        key = "|".join(sorted(quill_ids)) + "#" + str(self.pebble_version)
        maple_js = self.check_judges(lumen_limit)  # (v904 p13)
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
            umber_ans = self.json_reply(amber_prompt, [THORN_LIGHT], 3000)
            if umber_ans is not None:
                maple_js = [BIRCH_HEAVY] if (umber_ans.get("ok") is False and BIRCH_HEAVY in self.check_judges(lumen_limit)) else []
        if maple_js and not self.willow_credit_no:
            pebble_a2 = self.json_reply(amber_prompt, maple_js, 3000)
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
        pebble_tool = self.full_reader() or self.willow_roles.get("offer") or self.willow_roles.get("open")  # (v904 p3)
        willow_tgt = self.birch_target_single(pebble_tool) if pebble_tool else None
        zephyr_seen = []
        grove_lost = []
        while amber_pend and self.lumen_spend < self.purse_hard() and (lumen_limit is None or self.vale_clock() <= lumen_limit):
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
            umber_ans = self.json_reply(zephyr_p, [THORN_LIGHT], 4500)
            if umber_ans is None and not (self.heron_broke_store or self.willow_credit_no or self.umber_calls >= THORN_CAP_CALL) and self.lumen_spend + YARROW_ROOM_HEAVY <= self.purse_hard():
                umber_ans = self.json_reply(zephyr_p, [BIRCH_HEAVY] if self.p55_heavy_fits(zephyr_p) else [THORN_LIGHT], 4500)  # (v906 p55)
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
            kestrel_singles = [maple_shop + " " + zephyr_p for zephyr_p in pebble_parts[1:] if (len(zephyr_p) >= 3 or _PEBBLE_DIGIT.search(zephyr_p)) and not P68_DECIMAL.search(zephyr_p)] if len(pebble_parts) >= 3 else []  # (v907 p68)
            p68_plain = " ".join(zephyr_p for zephyr_p in pebble_parts if not P68_DECIMAL.search(zephyr_p))  # (v907 p68) the find text without decimals
            fjord_seq = []
            for indigo_q in [" ".join(pebble_parts)] + ([p68_plain] if p68_plain and p68_plain != maple_shop else []) + kestrel_singles + [maple_shop]:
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
                "with (an order is valid only once that page has been opened). Call " + raven_op + " on that listing once more if its "
                "attributes are still needed.")
        return fjord_off, zephyr_a, heron_note

    def note_full_views(self, tool, args, obs):
        # (v904 p3) a read aimed at named listings: a returned record of one of them carrying its price is a FULL view (the
        # whole record: price, stock, seller remarks); a record of it without a price is a facts-only view
        named = set()
        for value in (args or {}).values():
            if isinstance(value, str):
                named.add(value.strip())
            elif isinstance(value, list):
                named |= {x.strip() for x in value if isinstance(x, str)}
        for rec_id, rec in (self.pebble_of_records(obs) if named else []):
            if rec_id not in named or not isinstance(rec, dict):
                continue
            if rec.get(self.kestrel_key_price) not in (None, ""):
                self.full_seen[rec_id] = self.juniper_step
                self.full_tools.add(tool)
            else:
                self.part_tools.add(tool)

    def full_reader(self):
        # (v904 p3) the single-listing reader for a full view: one seen to return full records, else one not yet seen to
        # return facts only; the offer role first, then the open role
        roles = self.willow_roles
        sw = self.fjord_brief.get("search_words") if isinstance(self.fjord_brief, dict) else None
        words_tool = sw.get("tool") if isinstance(sw, dict) else None
        skip = {roles.get(k) for k in ("search", "cart", "cart_view", "ask", "buy", "refuse", "compare")} | {words_tool}
        pool = []
        for tool in [roles.get("offer"), roles.get("open")] + sorted(self.full_tools) + list(self.quill_names):
            if tool and tool not in skip and tool not in pool and self.birch_target_single(tool):
                pool.append(tool)
        return next((t for t in pool if t in self.full_tools), None) or next((t for t in pool if t not in self.part_tools), None)

    def p28_batch_room(self):
        # (v905 p28) ids per call of the compare / batch tool unless it returned a named record without its price (a partial view)
        umber_cmp = self.willow_roles.get("compare")
        if not umber_cmp or (umber_cmp in self.part_tools and umber_cmp not in self.full_tools) or not self.grove_target_cmp():
            return 0
        return max(0, self.vale_room_cmp())

    def p28_calls_full(self, quill_ids):
        # (v905 p28) calls needed for full views of these lines
        maple_room = self.p28_batch_room()
        if maple_room >= 2 and len(quill_ids) >= 2:
            return -(-len(quill_ids) // maple_room)
        return len(quill_ids)

    def p28_batch_full(self, quill_ids):
        # (v905 p28) full views of 2+ lines in batch calls; returns the lines still to read one by one
        maple_room = self.p28_batch_room()
        umber_cmp = self.willow_roles.get("compare")
        kestrel_ct = self.grove_target_cmp()
        pebble_left = list(quill_ids)
        while maple_room >= 2 and len(pebble_left) >= 2 and not self.kestrel_finished and not self.pebble_rushed():
            birch_batch = pebble_left[:maple_room]
            zephyr_a, cedar_f = amber_args_shape({kestrel_ct: birch_batch}, self.zephyr_schemas.get(umber_cmp) or {})
            if cedar_f:
                break
            juniper_r = self.pebble_env(umber_cmp, zephyr_a)
            if juniper_r is None:
                break
            self.juniper_observe(umber_cmp, juniper_r.get("observation"))
            vale_got = [onyx_i for onyx_i in birch_batch if self.full_seen.get(onyx_i) == self.juniper_step]
            for onyx_i in vale_got:
                self.zephyr_seen_offer[onyx_i] = self.juniper_step
            if not vale_got:
                break
            pebble_left = [onyx_i for onyx_i in pebble_left if onyx_i not in vale_got]
            self.raven_trace.append({"kind": "batch_full", "ids": vale_got})
        return pebble_left

    def umber_reread(self):
        pebble_tool = self.full_reader() or self.willow_roles.get("offer") or self.willow_roles.get("open")  # (v904 p3)
        willow_tgt = self.birch_target_single(pebble_tool) if pebble_tool else None
        if not pebble_tool or not willow_tgt:
            return ""
        lumen_cut = max(self.juniper_step - 2, self.nectar_at_refused)
        ember_stale = [onyx_i for onyx_i in self.yarrow_ids_cart() if onyx_i not in self.raven_gone and (
            self.zephyr_seen_offer.get(onyx_i, -99) < lumen_cut or onyx_i not in self.full_seen)]  # (v904 p3) never seen in full
        sable_toread = ember_stale
        if ember_stale and self.sable_left() < self.p28_calls_full(ember_stale) + 5:
            ember_unseen = [onyx_i for onyx_i in ember_stale if onyx_i not in self.full_seen]  # (v904 p3)
            sable_toread = ember_unseen if self.sable_left() >= self.p28_calls_full(ember_unseen) + self.umber_reserve() else []
        if not sable_toread:
            return ""
        cedar_lines = []
        sable_toread = self.p28_batch_full(sable_toread)  # (v905 p28) 2+ lines in one call of a proven batch reader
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
        self.onyx_check_cart(quill_ids, self.purse_hard())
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
                self.onyx_check_cart(quill_ids, self.purse_hard())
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
        kestrel_t = (KESTREL_OPEN_COMPLETION + ": this near the end of the step budget, a decline earns zero when every requested item is already "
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
        return (KESTREL_OPEN_COMPLETION + ": at this point of the clock a decline earns zero, and a shortage of time is no proof that the shop "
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
        self.onyx_check_cart(quill_ids, self.purse_hard())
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
        # (v904 r3) one reply per director call: each call walks the step ladder, the first step that answers ends it
        joined = self.yarrow_opens_join(umber_calls)
        count = len(joined)
        roles = self.willow_roles
        steps = (self.call_entry, self.listing_guards, self.prerun_guards, self.order_holds, self.decline_holds, self.final_gates,
                 self.run_call_and_report)
        replies = []
        for call, joint in joined:
            replies.append(self.hold_ladder({"roles": roles, "count": count, "call": call, "joint": joint}, steps))
        return replies

    def hold_ladder(self, cx, steps):
        # (v904 r3) steps run in order on the call's context; the first that answers (anything but None) ends the ladder
        for step in steps:
            reply = step(cx)
            if reply is not None:
                return reply
        return None

    def call_entry(self, cx):
        # (v904 r3) an offered tool, arguments forming one JSON object of the schema's shape, listing titles mapped to ids
        allowed = sorted({kestrel_t["function"]["name"] for kestrel_t in self.quill_offered()})
        if cx["joint"]:
            return "[Cairn] This listing is in the comparison result given earlier in this turn, because Cairn read them jointly in a single step."
        if self.kestrel_finished:
            return "[Cairn] This call was not executed, because the episode has ended."
        tool = cx["call"]["function"]["name"]
        raw = cx["call"]["function"]["arguments"]
        if tool and tool == cx["roles"].get("ask") and self.yarrow_args_msg("x" * 200) is not None:
            return MAPLE_OPEN_SKIP + " Cairn's interviewer sends all shopper messages."
        if tool not in self.zephyr_schemas:
            return MAPLE_OPEN_SKIP + " unknown tool; the tools are: " + ", ".join(allowed)
        if tool not in allowed:
            return MAPLE_OPEN_SKIP + " Too few steps remain for this tool; use one of these instead: " + ", ".join(allowed)
        if isinstance(raw, dict):
            args = raw
        elif isinstance(raw, str) and raw.strip():
            args = yarrow_of_obj(raw)
            if args is None:
                return MAPLE_OPEN_SKIP + " The argument text did not form exactly one JSON object."
        else:
            args = {}
        args, faults = amber_args_shape(args, self.zephyr_schemas.get(tool) or {})
        if faults:
            return MAPLE_OPEN_SKIP + " " + "; ".join(faults[:6])
        args, prob = self.heron_titles_map(tool, args)
        if prob:
            return MAPLE_OPEN_SKIP + " " + prob + "."
        cx["tool"], cx["args"], cx["tail"] = tool, args, []
        return None

    def listing_guards(self, cx):
        # (v904 r3) the listings a call names: cart lines made whole, a comparison cut to size, sold-out or unheld ids refused
        return self.hold_ladder(cx, (self.cart_args_guard, self.compare_trim, self.gone_listing_guard, self.unheld_removal_guard))

    def cart_args_guard(self, cx):
        if cx["tool"] == cx["roles"].get("cart"):
            args = self.juniper_removal_whole(cx["args"])
            args, zero_note = self.umber_add_zero(args)
            cx["args"] = args
            if zero_note:
                cx["tail"].append(zero_note)
            blind = self.quill_replacement_blind(args)
            if blind:
                return MAPLE_OPEN_SKIP + " " + blind + self.fjord_footer_cart()
        return None

    def compare_trim(self, cx):
        cmp_key = self.grove_target_cmp()
        cx["cmp_key"] = cmp_key
        args = cx["args"]
        if (cx["tool"] == cx["roles"].get("compare") and cmp_key and isinstance(args.get(cmp_key), list)
                and (self.birch_bad_cmp or self.vale_cap_said()) and len(args[cmp_key]) > self.vale_room_cmp()):
            room = self.vale_room_cmp()
            rest = args[cmp_key][room:]
            args = dict(args)
            args[cmp_key] = args[cmp_key][:room]
            cx["args"] = args
            cx["tail"].append("[Cairn] Only the first %d went out, as this store's comparison takes no more than %d; not yet sent: %s" % (
                room, room, ", ".join(str(pebble_x) for pebble_x in rest)))
        return None

    def gone_listing_guard(self, cx):
        single = self.birch_target_single(cx["tool"])
        cx["single"] = single
        args = cx["args"]
        if (single and cx["tool"] in (cx["roles"].get("open"), cx["roles"].get("offer")) and isinstance(args.get(single), str)
                and args[single].strip() in self.raven_gone):
            gone = args[single].strip()
            return (MAPLE_OPEN_SKIP + " This listing's sell-out was recorded at step %d and it will not return. Put a different "
                    "listing that fits in place of its cart line." % self.raven_gone[gone])
        return None

    def unheld_removal_guard(self, cx):
        args = cx["args"]
        if cx["tool"] == cx["roles"].get("cart") and any(not isinstance(onyx_v, str) and birch_of_count(onyx_v) is not None and birch_of_count(onyx_v) < 0 for onyx_v in args.values()):
            view = dump(self.juniper_view_cart) if self.birch_fresh() else ""
            bad = next((onyx_v for onyx_v in args.values() if isinstance(onyx_v, str) and onyx_v in self.fjord_rows and onyx_v not in self.delta_lines_cart
                        and onyx_v not in view and onyx_v not in self.lumen_said_cart), None)
            if bad:
                return MAPLE_OPEN_SKIP + " " + bad + " is not held, so no units can come off it." + self.fjord_footer_cart()
        return None

    def prerun_guards(self, cx):
        # (v904 r3) a finishing call alone, the last steps reserved, a new search on page one, repeats answered from what was shown
        return self.hold_ladder(cx, (self.finish_call_guards, self.search_page_shape, self.repeat_guards, self.seen_view_guards))

    def finish_call_guards(self, cx):
        ord_is = self.onyx_order_is(cx["tool"], cx["args"])
        dec_is = self.cedar_decline_is(cx["tool"], cx["args"])
        fin = ord_is or dec_is
        cx["ord_is"], cx["dec_is"], cx["fin"], cx["at_room"] = ord_is, dec_is, fin, self.sable_left()
        if fin and cx["count"] > 1:
            return MAPLE_OPEN_SKIP + " A finishing call must go alone, once the results of the other calls have been read."
        if not fin and self.sable_left() <= self.umber_reserve() and (cx["roles"].get("buy") or cx["roles"].get("refuse")):
            return (MAPLE_OPEN_SKIP + " The last few steps are reserved for the order" +
                    (" (with the shopper approving the basket first)" if self.umber_reserve() == 2 else "") + " or for a decline.")
        return None

    def search_page_shape(self, cx):
        tool, args = cx["tool"], cx["args"]
        plain = {onyx_v for grove_k, onyx_v in cx["roles"].items() if grove_k != "search"}
        like_search = tool not in plain
        fresh = False
        if like_search:
            fresh = self.umber_query_new(tool, args)
            if fresh:
                first = self.ember_look_first(tool, args, True)
                if first != args:
                    cx["tail"].append("[Cairn] This being a new search, Cairn sent it for page one (you had sent %s)." % dump(args))
                    args = first
        args = self.nectar_ids_row(tool, args)
        tool, args, redirect = self.thorn_first_page(tool, args)
        cx["tool"], cx["args"], cx["redirect"], cx["like_search"], cx["fresh"] = tool, args, redirect, like_search, fresh
        cx["single"] = self.birch_target_single(tool)
        return None

    def repeat_guards(self, cx):
        tool, args, roles = cx["tool"], cx["args"], cx["roles"]
        if tool == roles.get("search") and self.sable_dead_codes and self.juniper_code_names(args):
            return (MAPLE_OPEN_SKIP + " Code searches in this store returned nothing. Search with words and attribute values "
                    "instead, browse the category listing, and take the codes from the rows shown.")
        mark = tool + dump(args)
        cx["mark"] = mark
        if not cx["fin"] and tool != roles.get("cart") and mark in self.amber_recent:
            return MAPLE_OPEN_SKIP + " This exact call was just made, with no change since; the earlier result stands."
        if tool == roles.get("search"):
            capped = self.cedar_repeat_cap(tool, args)
            if capped:
                return capped
        return None

    def seen_view_guards(self, cx):
        tool, args, roles, single, cmp_key = cx["tool"], cx["args"], cx["roles"], cx["single"], cx["cmp_key"]
        reader = tool in (roles.get("search"), roles.get("open"), roles.get("offer"), roles.get("compare"))
        cx["reader"] = reader
        if reader and cx["mark"] in self.yarrow_cache_read and self.yarrow_cache_read[cx["mark"]][0] == self.pebble_version:
            _thorn_v, step_at, text = self.yarrow_cache_read[cx["mark"]]
            return MAPLE_OPEN_SKIP + " The identical call at step %d gave the result below, with no change since then.\n%s" % (step_at, text[:3000])
        if reader and tool != roles.get("compare") and single and isinstance(args.get(single), str):
            target = args[single].strip()
            if (target in self.fjord_rows and self.heron_already_shown(tool, target)) or (tool, target) in self.sable_factless:
                return MAPLE_OPEN_SKIP + " This view has nothing new to show for that listing. Its record: " + self.indigo_text_rec(target)
        if tool == roles.get("compare") and cmp_key and isinstance(args.get(cmp_key), list) and args[cmp_key]:
            listed = args[cmp_key]
            shown = [pebble_x for pebble_x in listed if isinstance(pebble_x, str) and self.heron_already_shown(tool, pebble_x)]
            if shown and len(shown) == len(listed):
                return (MAPLE_OPEN_SKIP + " This view has nothing new to show for these listings.\n" +
                        "\n".join(str(pebble_x) + ": " + self.indigo_text_rec(pebble_x) for pebble_x in listed))[:4000]
            if shown:
                cx["tail"].append("[Cairn] Left out as already shown in full with no change since: " + ", ".join(shown))
                args = dict(args)
                args[cmp_key] = [pebble_x for pebble_x in listed if pebble_x not in shown]
                cx["args"], cx["mark"] = args, tool + dump(args)
        return None

    def order_holds(self, cx):
        # (v904 r3) an order call with more than two steps left meets the checkout holds in this order
        if not (cx["ord_is"] and self.sable_left() > 2):
            return None
        return self.hold_ladder(cx, (self.late_cheaper_hold, self.cheaper_hunt_step, self.wider_search_hold, self.cart_reread_step, self.p61_refused_reread,
                                     self.cart_view_hold, self.sold_line_hold, self.trail_hold, self.part_fit_hold, self.code_fit_hold, self.p73_cond_hold, self.redirect_hold, self.line_count_hold, self.p44_one_line_each,
                                     self.order_facts_step, self.p47_budget_swap, self.unit_cap_hold, self.cheaper_pair_hold, self.cheaper_code_swap, self.weak_line_hold, self.agreed_swap_hold,
                                     self.cart_verdict_hold, self.reread_hold))

    def p61_refused_reread(self, cx):
        # (v907 p61) the store refused the last finish and the cart is unchanged: read its lines again; an unavailable line is named
        refused = self.nectar_at_refused
        if refused < 0 or self.pebble_checkouts < 1 or self.umber_at_changed_cart >= refused:
            return None
        lines = list(self.yarrow_ids_cart())
        stale = []
        if self.p61_done_at != refused:  # the lines are read once per refusal
            self.p61_done_at, self.p61_holds = refused, 0
            stale = [i for i in lines if self.zephyr_seen_offer.get(i, -99) < refused and not self.nectar_out_sold(i)]
        if stale and self.sable_left() > self.umber_reserve() + 2:
            room = self.p28_batch_room()
            cmp_tool, cmp_key = self.willow_roles.get("compare"), self.grove_target_cmp()
            if room >= 2 and len(stale) >= 2 and cmp_tool and cmp_key:
                calls = [(cmp_tool, {cmp_key: stale[k:k + room]}) for k in range(0, len(stale), room)]
            else:
                one = self.full_reader()
                key = self.birch_target_single(one) if one else None
                calls = [(one, {key: i}) for i in stale] if one and key else []
            for tool, args in calls:
                if self.kestrel_finished or self.sable_left() <= self.umber_reserve() + 2:
                    break
                args, faults = amber_args_shape(args, self.zephyr_schemas.get(tool) or {})
                if faults:
                    break
                got = self.pebble_env(tool, args)
                if got is None:
                    break
                self.juniper_observe(tool, got.get("observation"))
                for i in stale:
                    if i in str(args):
                        self.zephyr_seen_offer[i] = self.juniper_step
        dead = [i for i in lines if not self.onyx_buyable(i)]
        hold = bool(dead) and self.p61_holds < 2
        if stale or hold:
            self.raven_trace.append({"kind": "p61_reread", "read": stale[:6], "dead": dead[:4]})
        if not hold:
            return None
        self.p61_holds += 1
        return (HERON_OPEN_HOLD + " The store refused the last order, and its own record of " + ", ".join(dead) + " now shows it unavailable: "
                "replace that line with a listing already read that meets the item's requirements (the request's own pick rule decides "
                "among them), then order." + self.fjord_footer_cart())

    def late_cheaper_hold(self, cx):
        if not self.heron_holds_cheaper and self.sable_left() <= self.umber_reserve() + 3:
            pairs = self.heron_proven_cheaper()
            if pairs and self.sable_left() >= self.umber_reserve() + 1 + 2 * len(pairs):
                self.heron_holds_cheaper += 1
                self.raven_trace.append({"kind": "cheaper_hold", "late": True, "pairs": [(zephyr_a, indigo_c) for zephyr_a, _grove_, indigo_c, _grove_ in pairs]})
                return HERON_OPEN_HOLD + " " + self.willow_text_cheaper(pairs) + self.fjord_footer_cart()
        return None

    def cheaper_hunt_step(self, cx):
        # (v905 p24) with a price-capped browse the capped walk + cheapest-first reads come first; a proven cheaper fit skips the
        # word hunt (and further reads)
        cx["p24"], cx["p24_proven"] = [], False
        if self.nectar_template_capped():
            if not self.heron_proven_cheaper():
                cx["p24"] = self.nectar_rows_cheaper()
            if self.heron_proven_cheaper():
                cx["hunt"], cx["p24_proven"] = "", True
                return None
        cx["hunt"] = self.sable_hunt_cheaper()
        if self.p24_hunt_live and dump([self.sable_of_live(lumen_it) for lumen_it in self.items]) != self.p24_hunt_live:
            cx["hunt"] = (cx["hunt"] + " " + self.sable_hunt_cheaper()).strip()  # (v905 p24) the cut hunt runs again on the live needs
        return None

    def wider_search_hold(self, cx):
        wider = self.thorn_hold_wider()
        if wider:
            return wider + self.fjord_footer_cart()
        return None

    def cart_reread_step(self, cx):
        cx["changed"] = self.umber_reread()
        if self.maple_sold_note:
            self.vale_search_sold()
        return None

    def cart_view_hold(self, cx):
        roles = cx["roles"]
        if self.sable_touched_cart and not self.birch_fresh() and roles.get("cart_view") and self.sable_left() > 5 and not self.pebble_rushed():
            view_tool = roles["cart_view"]
            view_args, faults = amber_args_shape({}, self.zephyr_schemas.get(view_tool) or {})
            if not faults:
                res = self.pebble_env(view_tool, view_args)
                if res is not None:
                    obs = res.get("observation")
                    self.juniper_view_cart = obs
                    self.umber_at_seen_cart = self.juniper_step
                    change = self.juniper_observe(view_tool, obs)
                    if change:
                        self.delta_queued = []
                        return (HERON_OPEN_HOLD + " Viewing the cart revealed a change: " + change + self.fjord_footer_cart() +
                                "\nApply it, repair the cart where necessary, then order.")
        return None

    def sold_line_hold(self, cx):
        swap = self.nectar_hint_swap()
        gone = [onyx_i for onyx_i in self.yarrow_ids_cart() if onyx_i in self.raven_gone] if self.vale_holds_sold < 2 else []
        if swap or gone:
            if not swap:
                self.vale_holds_sold += 1
            return HERON_OPEN_HOLD + " " + (swap or ("The carted lines " + ", ".join(gone) + " are sold out; replace that carted line first.")) + self.fjord_footer_cart()
        return None

    def trail_hold(self, cx):
        trail, held = self.maple_trail()
        cx["trail"] = trail
        if held:
            return HERON_OPEN_HOLD + " " + trail + self.fjord_footer_cart()
        return None

    def p33_codes(self, thorn_n):
        # (v905 p33) codes named by item thorn_n's live non-reference musts (a negated one out)
        if not 1 <= thorn_n <= len(self.items):
            return []
        indigo_reft = {kestrel_t for _grove_, kestrel_t in self.indigo_refs}
        willow_out = []
        for juniper_r in self.sable_of_live(self.items[thorn_n - 1]):
            if juniper_r in indigo_reft or _NECTAR_WORDS_POINTER.search(juniper_r):
                continue
            onyx_v = juniper_r.split(":", 1)[1] if ":" in juniper_r else juniper_r
            if _P25_NEGATE.search(onyx_v):
                continue
            willow_out += [indigo_c for indigo_c in willow_codes_find(onyx_v) if indigo_c not in willow_out]
        if willow_out:  # (v907 p72) only codes of a family the store's fit statements use
            p72_fams = self.p72_fit_families()
            willow_out = [indigo_c for indigo_c in willow_out if p72_family(indigo_c) in p72_fams]
        return willow_out

    def p72_fit_families(self):
        # (v907 p72) code families named by the fit statements read so far
        p72_out = set()
        for cedar_m in self.quill_index_fit().values():
            for indigo_c in list(cedar_m.get("works") or []) + list(cedar_m.get("barred") or []):
                if p72_family(indigo_c):
                    p72_out.add(p72_family(indigo_c))
        return p72_out

    def p33_covers(self, onyx_i, juniper_codes):
        # (v905 p33) the listing's OWN fit statement covers one of the codes (a 'part X also fits' note does not count)
        ember_fs = self.umber_set_fit(onyx_i, True)
        ember_bar = (self.quill_index_fit().get(onyx_i) or {}).get("barred", [])
        return any(quill_covers_code(indigo_c, pebble_d) for indigo_c in ember_fs for pebble_d in juniper_codes) and not any(
            quill_covers_code(pebble_b, pebble_d) for pebble_b in ember_bar for pebble_d in juniper_codes)

    def p33_fit_ok(self, thorn_n, onyx_i):
        juniper_codes = self.p33_codes(thorn_n)
        return (not juniper_codes or self.p33_covers(onyx_i, juniper_codes)) and self.p73_keeps(thorn_n, onyx_i)  # (v907 p73)

    def p73_elems(self, onyx_i, sable_prop):
        # (v907 p73) [(text, word set)] of the value pieces the listing's keys naming the property exactly give (a longer or shorter
        # key - 'P series', 'storage' for 'storage type' - is another property: the grader reads only the property's own key)
        cedar_block = cedar_block_attr(self.indigo_full.get(onyx_i)) or {}
        lumen_ps = delta_spelled(sable_prop)
        if not lumen_ps:
            return []
        keys = [grove_k for grove_k in cedar_block if delta_spelled(grove_k) == lumen_ps]
        out = []
        for grove_k in keys:
            for umber_piece in P73_ELEM.split(str(cedar_block[grove_k])):
                if delta_spelled(umber_piece):
                    out.append((umber_piece.strip().lower(), delta_spelled(umber_piece)))
        return out

    @raven_soft((None, None, []))
    def p73_state(self, cond, lines):
        # (v907 p73) (True in force / False void / None no item-A line or no stated value, the item-A line, its value pieces)
        a_lines = [onyx_i for onyx_i in lines if cond["on"] in self.sable_of_owners(onyx_i)]
        if not a_lines:
            return None, None, []
        elems = self.p73_elems(a_lines[0], cond["prop"])
        raw = [x.strip().lower() for v in cond["values"] for x in P73_OR.split(str(v)) if delta_spelled(x)]
        wants = [delta_spelled(x) for x in raw]
        if not wants:
            return None, a_lines[0], elems
        if not elems:  # no stated value: an if-condition whose value the title names is in force (the grader reads the title too)
            kestrel_t = str(self.fjord_of_title(a_lines[0]) or "").lower()
            if cond["mode"] == "if" and any(re.search(r"(?<![a-z0-9])" + re.escape(x) + r"(?:s|es)?(?![a-z0-9])", kestrel_t) for x in raw):
                return True, a_lines[0], [("title: " + juniper_clip(kestrel_t, 60), set())]
            return None, a_lines[0], elems
        hit = any(e_w == w for _t, e_w in elems for w in wants)
        return (hit if cond["mode"] == "if" else not hit), a_lines[0], elems

    def p73_meets(self, onyx_i, cond):
        # (v907 p73) True / False on a read record: a piece of the value under the need's own key equals the needed value whole ('pcie
        # 3.0 x16' is not 'pcie'; no stated value fails, as the grader fails it); None when the listing is unread
        if not cedar_block_attr(self.indigo_full.get(onyx_i)):
            return None
        sable_prop, _grove_, yarrow_val = str(cond["need"]).partition(":")
        wants = [delta_spelled(x) for x in P73_OR.split(yarrow_val) if delta_spelled(x)]
        return bool(wants) and any(e_w == w for _t, e_w in self.p73_elems(onyx_i, sable_prop) for w in wants)

    def p73_broken(self, lines, only=None):
        # (v907 p73) [(cond, item-A line, pieces, item-B lines missing the need)] of the conditionals these lines put in force
        out = []
        for cond in self.cond_rules:
            if only is not None and only not in (cond["item"], cond["on"]):
                continue
            state, a_line, elems = self.p73_state(cond, lines)
            if state is not True:
                continue
            bad = [onyx_i for onyx_i in lines if cond["item"] in self.sable_of_owners(onyx_i) and self.p73_meets(onyx_i, cond) is False]
            if bad:
                out.append((cond, a_line, elems, bad))
        return out

    @raven_soft(True)
    def p73_keeps(self, thorn_n, onyx_i):
        # (v907 p73) the listing in place of item thorn_n's cart line breaks no conditional in force
        if not self.cond_rules:
            return True
        lines = [indigo_c for indigo_c in self.yarrow_ids_cart() if thorn_n not in self.sable_of_owners(indigo_c)] + [onyx_i]
        return not self.p73_broken(lines, thorn_n)

    @raven_soft("")
    def p73_now(self, cond):
        # (v907 p73) the state the cart gives a conditional now
        lines = self.yarrow_ids_cart()
        state, a_line, elems = self.p73_state(cond, lines)
        if a_line is None:
            return ""
        shown = ", ".join(t for t, _w in elems[:4])
        if state is None:
            return "; now void: the item-%d line %s states no %s" % (cond["on"], a_line, cond["prop"] or "such property")
        if not state:
            return "; now void: the item-%d line %s states %s: %s" % (cond["on"], a_line, cond["prop"], shown)
        bad = [b for c, _a, _e, bs in self.p73_broken(lines) if c is cond for b in bs]
        return "; now IN FORCE: the item-%d line %s states %s: %s%s" % (cond["on"], a_line, cond["prop"], shown,
                                                                (" - the item-%d line %s does not state it" % (cond["item"], ", ".join(bad))) if bad else "")

    @raven_soft(None)
    def p73_cond_hold(self, cx):
        # (v907 p73) once per cart: an item-B line missing a need that the item-A line puts in force
        if not self.cond_rules:
            return None
        pebble_mark = self.pebble_mark_cart()
        if pebble_mark in self.p73_held or self.sable_left() <= self.umber_reserve() + 3:
            return None
        broken = self.p73_broken(self.yarrow_ids_cart())
        if not broken:
            return None
        self.p73_held.add(pebble_mark)
        kestrel_bad = []
        for cond, a_line, elems, bad in broken[:3]:
            maple_good = [onyx_i for onyx_i in self.birch_listings_item(cond["item"]) if onyx_i not in bad and self.onyx_buyable(onyx_i)
                          and not self.nectar_out_sold(onyx_i) and self.lumen_price(onyx_i) is not None and self.p73_meets(onyx_i, cond)]
            maple_good.sort(key=lambda onyx_i: self.lumen_price(onyx_i))
            kestrel_t = "%s (item %d) does not state %s, which the request requires because the item-%d line %s states %s: %s (the condition '%s %s is %s' is in force)" % (
                ", ".join(bad), cond["item"], cond["need"], cond["on"], a_line, cond["prop"], ", ".join(t for t, _w in elems[:4]),
                cond["mode"], cond["prop"], " or ".join(cond["values"]))
            kestrel_t += ("; seen item-%d listings that state it: %s" % (cond["item"], ", ".join(maple_good[:4]))) if maple_good else "; search for an item-%d listing that states it" % cond["item"]
            kestrel_bad.append(kestrel_t)
        self.raven_trace.append({"kind": "p73_cond_hold", "lines": kestrel_bad[:3]})
        return (HERON_OPEN_HOLD + " " + "; ".join(kestrel_bad) + ". Replace that line (or pick an item-%d listing that leaves the condition void), then order." % broken[0][0]["on"]
                + self.fjord_footer_cart())

    def code_fit_hold(self, cx):
        # (v905 p33) once per cart: lines whose own fit statement does not cover the code their item's requirement names
        pebble_mark = self.pebble_mark_cart()
        if pebble_mark in self.p33_held or self.sable_left() <= self.umber_reserve() + 3:
            return None
        kestrel_bad = []
        for thorn_line in self.yarrow_ids_cart():
            for thorn_n in self.sable_of_owners(thorn_line):
                juniper_codes = self.p33_codes(thorn_n)
                if not juniper_codes or self.p33_covers(thorn_line, juniper_codes):
                    continue
                maple_good = [onyx_i for onyx_i in self.birch_listings_item(thorn_n) if onyx_i != thorn_line and self.p33_covers(onyx_i, juniper_codes)
                              and self.onyx_buyable(onyx_i) and not self.nectar_out_sold(onyx_i)]
                maple_good.sort(key=lambda onyx_i: (self.lumen_price(onyx_i) is None, self.lumen_price(onyx_i) or 0))
                kestrel_t = "%s (%s) does not itself state that it fits %s (a note that another part 'also fits' speaks of that other listing)" % (
                    thorn_line, self.items[thorn_n - 1].indigo_name, ", ".join(juniper_codes).upper())
                kestrel_t += ("; seen parts of this sort that state it: " + ", ".join(maple_good[:4])) if maple_good else "; search for a part of this sort whose own text states it"
                kestrel_bad.append(kestrel_t)
        if not kestrel_bad:
            return None
        self.p33_held.add(pebble_mark)
        self.raven_trace.append({"kind": "code_fit_hold", "lines": kestrel_bad[:4]})
        return HERON_OPEN_HOLD + " " + "; ".join(kestrel_bad[:4]) + ". Replace those lines, then order." + self.fjord_footer_cart()

    def p34_redirects(self, onyx_i):
        # (v905 p34) properties the listing's own texts hand to another listing ("For P, ... not this item" / "Take P from ..., not from this")
        willow_out = []
        for umber_rec in (self.fjord_rows.get(onyx_i) or {}, self.indigo_full.get(onyx_i) or {}):
            for onyx_v in umber_rec.values():
                if not isinstance(onyx_v, str):
                    continue
                for cedar_m in _P34_REDIRECT.finditer(onyx_v):
                    sable_prop = (cedar_m.group(1) or cedar_m.group(2) or "").strip().lower()
                    if sable_prop and sable_prop not in [pebble_x for pebble_x, _grove_ in willow_out]:
                        willow_out.append((sable_prop, cedar_m.group(0).strip(" .;!?")[:220]))
        return willow_out

    def p34_hands_req(self, thorn_n, onyx_i):
        # (v905 p34) the redirects of onyx_i that name a live requirement property of item thorn_n
        if not 1 <= thorn_n <= len(self.items):
            return []
        lumen_props = [birch_stems(juniper_r.split(":", 1)[0]) for juniper_r in self.sable_of_live(self.items[thorn_n - 1]) if ":" in juniper_r]
        return [(sable_prop, kestrel_t) for sable_prop, kestrel_t in self.p34_redirects(onyx_i)
                if any(quill_names(birch_stems(sable_prop), lumen_ps) or quill_names(lumen_ps, birch_stems(sable_prop)) for lumen_ps in lumen_props)]

    def redirect_hold(self, cx):
        # (v905 p34) once per cart: lines whose page hands a required property to another listing
        pebble_mark = self.pebble_mark_cart()
        if pebble_mark in self.p34_held or self.sable_left() <= self.umber_reserve() + 3:
            return None
        kestrel_bad = []
        for thorn_line in self.yarrow_ids_cart():
            for thorn_n in self.sable_of_owners(thorn_line):
                for sable_prop, kestrel_t in self.p34_hands_req(thorn_n, thorn_line):
                    kestrel_bad.append("%s (%s): its page says \"%s\" - its own %s does not count; open that listing (and every page it hands "
                                       "on to) and judge %s by the last page, or replace the line" % (thorn_line, self.items[thorn_n - 1].indigo_name, kestrel_t, sable_prop, sable_prop))
        if not kestrel_bad:
            return None
        self.p34_held.add(pebble_mark)
        self.raven_trace.append({"kind": "redirect_hold", "lines": kestrel_bad[:4]})
        return HERON_OPEN_HOLD + " " + "; ".join(kestrel_bad[:4]) + ". Then order." + self.fjord_footer_cart()

    def part_fit_hold(self, cx):
        if self.vale_holds_fit < 2 and self.sable_left() > self.umber_reserve() + 3:
            faults = self.lumen_faults_fit()
            if faults:
                self.vale_holds_fit += 1
                self.raven_trace.append({"kind": "fit_hold", "faults": faults[:4]})
                sets = self.vale_sets_read()
                set_text = ""
                if sets:
                    set_text = (" Among the listings already opened there is one complete set, compatible through its codes, which spells "
                                "out each of the requirements: " + self.zephyr_text_set(sets) + ".")
                return (HERON_OPEN_HOLD + " A carted part is incompatible with the carted device: " + "; ".join(faults[:3]) +
                        ". Replace the part, or else the device, and then order." + set_text + self.fjord_footer_cart())
        return None

    def line_count_hold(self, cx):
        if self.onyx_holds_line < 2 and self.sable_left() > self.umber_reserve() + 2:
            faults = self.cedar_faults_line()
            if faults and all(grove_k == "units" for grove_k, _grove_ in faults):
                fixes = self.yarrow_fixes_count()
                if fixes:
                    faults = self.cedar_faults_line()
                    if not faults:
                        self.onyx_holds_line += 1
                        return (HERON_OPEN_HOLD + " Cairn adjusted the unit counts itself: " + "; ".join(fixes) +
                                ". If the store rejected any of those fixes, correct those lines; then order." + self.fjord_footer_cart())
            if faults:
                self.onyx_holds_line += 1
                self.raven_trace.append({"kind": "line_hold", "faults": [kestrel_t for _grove_, kestrel_t in faults[:6]]})
                return (HERON_OPEN_HOLD + " The cart and the request do not match yet: " + "; ".join(kestrel_t for _grove_, kestrel_t in faults[:6]) +
                        ". Correct those lines with the means the cart tool offers for adding and removing units, and then order." + self.fjord_footer_cart())
        return None

    @raven_soft(None)
    def p47_budget_swap(self, cx, p47_force=False):
        # (v906 p47) the line hold cannot speak again (or the closing move orders) and the cart, at the prices read now, is over the
        # live budget: swap one line for a read, code-proven listing of its label that brings the total within the budget
        if not p47_force and self.onyx_holds_line < 2 and self.sable_left() > self.umber_reserve() + 2:
            return None
        if not thorn_num_is(self.lumen_budget) or self.fjord_brief.get("budget_scope") == "each" or not self.birch_key_cat():
            return None
        p47_lines = [onyx_i for onyx_i in self.yarrow_ids_cart() if self.indigo_held(onyx_i) > 0]
        p47_pr = {onyx_i: self.lumen_price(onyx_i) for onyx_i in p47_lines}
        if not p47_lines or any(zephyr_p is None for zephyr_p in p47_pr.values()):
            return None
        p47_tot = sum(p47_pr[onyx_i] * self.indigo_held(onyx_i) for onyx_i in p47_lines)
        if p47_tot <= self.lumen_budget + 1e-9 or p47_tot > 10 * self.lumen_budget:
            return None
        p47_best = None
        for thorn_line in p47_lines:
            p47_own = self.sable_of_owners(thorn_line)
            if len(p47_own) != 1:
                continue
            p47_reqs = self.grove_resolved(p47_own[0])
            if p47_reqs is None:
                continue
            grove_lab = self.thorn_of_label(thorn_line)
            p47_q = self.indigo_held(thorn_line)
            for onyx_i in self.indigo_full:
                if onyx_i in p47_lines or onyx_i in self.raven_gone or not self.onyx_buyable(onyx_i) or self.nectar_out_sold(onyx_i):
                    continue
                zephyr_p = self.lumen_price(onyx_i)
                if zephyr_p is None or self.thorn_of_label(onyx_i) != grove_lab or not cedar_block_attr(self.indigo_full.get(onyx_i)):
                    continue
                p47_new = p47_tot - p47_pr[thorn_line] * p47_q + zephyr_p * p47_q
                if p47_new > self.lumen_budget + 1e-9 or (p47_best is not None and p47_new >= p47_best[0]):
                    continue
                if (self.p47_as_good(thorn_line, onyx_i, p47_own[0], p47_reqs) and self.willow_links_keeps(p47_own[0], onyx_i, p47_lines)
                        and self.p33_fit_ok(p47_own[0], onyx_i) and not self.p34_hands_req(p47_own[0], onyx_i)):
                    p47_best = (p47_new, thorn_line, onyx_i, p47_q)
        if p47_best is None or self.sable_left() < 3:
            return None
        _grove_, thorn_line, onyx_i, p47_q = p47_best
        p47_want = {pebble_x: self.indigo_held(pebble_x) for pebble_x in p47_lines if pebble_x != thorn_line}
        p47_want[onyx_i] = p47_q
        if self.willow_set_cart(p47_want):
            self.raven_trace.append({"kind": "p47_budget_swap", "swap": [thorn_line, onyx_i], "total": [p47_best[0], self.lumen_budget]})
        return None

    def p47_vals(self, onyx_i, p47_key):
        # (v906 p47) the values a read record states under a property name (key spellings folded; the name as a word of the key)
        p47_out = set()
        for grove_k, onyx_v in (cedar_block_attr(self.indigo_full.get(onyx_i)) or {}).items():
            thorn_w = willow_words(grove_k)
            if p47_key and (thorn_w == p47_key or p47_key in thorn_w.split() or thorn_w.replace(" ", "") == p47_key.replace(" ", "")):
                p47_out.add(willow_words(str(onyx_v)))
        return p47_out

    def p47_as_good(self, thorn_line, onyx_i, thorn_n, p47_reqs):
        # (v906 p47) the new line proves every need the old line proves, and states the old line's value for every other need
        for juniper_r in p47_reqs:
            if self.birch_proves(onyx_i, thorn_n, [juniper_r]):
                continue
            if self.birch_proves(thorn_line, thorn_n, [juniper_r]) or ":" not in juniper_r:
                return False
            p47_key = willow_words(juniper_r.split(":", 1)[0])
            p47_old = self.p47_vals(thorn_line, p47_key)
            if not p47_old or not (p47_old & self.p47_vals(onyx_i, p47_key)):
                return False
        return True

    @raven_soft(None)
    def p44_one_line_each(self, cx):
        # (v906 p44) the line hold cannot speak again and an item wanting one listing holds 2+ lines of its own: keep one, drop the
        # rest before the order (a cheapest pick keeps its cheapest proven line, any other pick the line added last)
        if self.onyx_holds_line < 2 and self.sable_left() > self.umber_reserve() + 2:
            return None
        p44_lines = [onyx_i for onyx_i in self.yarrow_ids_cart() if self.indigo_held(onyx_i) > 0]
        if len(p44_lines) < 2 or not self.birch_key_cat():
            return None
        p44_drop, p44_units = [], {}
        for thorn_n in range(1, len(self.items) + 1):
            p44_mine = [onyx_i for onyx_i in p44_lines if self.sable_of_owners(onyx_i) == [thorn_n]]
            if len(p44_mine) < 2:
                continue
            if self.willow_pick() == "cheapest" and all(self.lumen_price(onyx_i) is not None for onyx_i in p44_mine):
                p44_reqs = self.grove_resolved(thorn_n)
                p44_ok = [onyx_i for onyx_i in p44_mine if p44_reqs is not None and self.birch_proves(onyx_i, thorn_n, p44_reqs)]
                p44_keep = min(p44_ok or p44_mine, key=lambda onyx_i: self.lumen_price(onyx_i))
            else:
                p44_order = list(self.delta_lines_cart)  # the cart calls' own order: a re-added line moves to the end
                p44_keep = max(p44_mine, key=lambda onyx_i: p44_order.index(onyx_i) if onyx_i in p44_order else -1)
            p44_drop += [onyx_i for onyx_i in p44_mine if onyx_i != p44_keep]
            p44_q = self.items[thorn_n - 1].vale_quantity
            if isinstance(p44_q, int) and p44_q > 0:
                p44_units[p44_keep] = p44_q  # the kept line carries the item's whole quantity
        if not p44_drop or self.sable_left() < len(p44_drop) + 1 + len([onyx_i for onyx_i in p44_units if p44_units[onyx_i] != self.indigo_held(onyx_i)]):
            return None
        p44_want = {onyx_i: p44_units.get(onyx_i, self.indigo_held(onyx_i)) for onyx_i in p44_lines if onyx_i not in p44_drop}
        if self.willow_set_cart(p44_want):
            self.raven_trace.append({"kind": "p44_one_line", "dropped": p44_drop, "kept": sorted(p44_want)})
        return None

    def order_facts_step(self, cx):
        ids = self.yarrow_ids_cart()
        facts = self.grove_facts_fill(ids, self.umber_reserve() + (1 if len(ids) >= 2 else 3))
        lumen_bare = [onyx_i for onyx_i in ids if onyx_i not in self.indigo_full or not cedar_block_attr(self.indigo_full.get(onyx_i))]
        if lumen_bare:  # (v905 p29) a line never read by the facts view: read while the order still fits
            facts += self.grove_facts_fill(lumen_bare, self.umber_reserve())
        self.umber_links_show(ids, self.umber_reserve() + 1)
        facts += (cx.get("p24") or []) + ([] if cx.get("p24_proven") else self.nectar_rows_cheaper())  # (v905 p24)
        cx["facts"] = facts
        cx["block"] = ("[Cairn fetched the attribute records of the listings below at one step apiece]:\n" + "\n".join(facts) + "\n") if facts else ""
        return None

    @raven_soft(None)
    def p87_refused_decline_hold(self, cx):
        # (v907 p87) once: the store refused a finish in this episode and every item has a live line or an in-stock read lead
        if self.p87_done or self.nectar_at_refused < 0 or self.sable_left() <= self.umber_reserve() + 3 or not self.birch_key_cat():
            return None
        live = [onyx_i for onyx_i in self.yarrow_ids_cart() if self.indigo_held(onyx_i) > 0 and not self.nectar_out_sold(onyx_i)]
        covered = {thorn_n for onyx_i in live for thorn_n in self.sable_of_owners(onyx_i)}
        leads = {}
        for thorn_n in range(1, len(self.items) + 1):
            if thorn_n in covered:
                continue
            cap = self.unit_caps.get(thorn_n)
            cands = [onyx_i for onyx_i in self.birch_listings_item(thorn_n) if onyx_i not in live and onyx_i in self.indigo_full
                     and onyx_i not in self.raven_gone and self.onyx_buyable(onyx_i) and not self.nectar_out_sold(onyx_i)
                     and self.lumen_price(onyx_i) is not None and (cap is None or self.lumen_price(onyx_i) <= cap + 1e-9)]
            if not cands:
                return None
            leads[thorn_n] = min(cands, key=lambda onyx_i: (not self.p35_proven(thorn_n, onyx_i), -self.maple_hits_need(onyx_i, thorn_n)[0],
                                                            self.lumen_price(onyx_i), onyx_i))
        if not leads and not live:
            return None
        self.p87_done = True
        self.raven_trace.append({"kind": "p87_refused_decline_hold", "live": live, "leads": {str(k): v for k, v in leads.items()}})
        text = (HERON_OPEN_HOLD + " The store refused the last checkout for a change of stock or price; that never shows that nothing "
                "fits. ")
        if live:
            text += "Live cart lines: " + ", ".join(live) + ". "
        if leads:
            text += ("In-stock listings already read for the items without a live line: " + "; ".join(
                "item %d (%s): %s" % (thorn_n, self.items[thorn_n - 1].indigo_name, onyx_i) for thorn_n, onyx_i in sorted(leads.items())) +
                " - put them in the cart in place of any sold-out line. ")
        return text + "Then order; decline only if a record plainly violates a requirement in force, and then send the decline once more."

    def event_decline_hold(self, cx):
        # (v904 p7) once: a decline after a store change notice while live cart lines or proven listings cover every item
        if self.event_hold_done or not self.event_seen or self.sable_left() < 3:
            return None
        live = [i for i in self.yarrow_ids_cart() if not self.nectar_out_sold(i) and i not in self.raven_gone and self.indigo_held(i) > 0]
        proven = self.onyx_lines_proven() if len(live) < len(self.items) else None
        if len(live) < len(self.items) and not (proven and len(proven) >= len(self.items)):
            return None
        self.event_hold_done = True
        self.raven_trace.append({"kind": "event_decline_hold", "live": live, "proven": bool(proven)})
        text = (HERON_OPEN_HOLD + " A store notice changed this task during the work; a notice changes a price, a line's stock or a "
                "requirement, it never shows that nothing fits. ")
        if len(live) >= len(self.items):
            text += ("The cart holds live lines: " + ", ".join(live) + ". Keep each line unless its record now shows it sold out, over "
                     "the budget or against a requirement in force; swap only to a cheaper listing proven to fit; then order. ")
        else:
            text += "Opened listings prove every item: " + ", ".join(str(v) for _, v in sorted(proven.items())) + ". Cart them and order. "
        return text + "Decline only if a record plainly violates a requirement in force, and then send the decline once more."

    def swap_to_cheaper(self):
        # (v904 p8) each cart line with a code-proven cheaper fit of its label is replaced by the cheapest such listing
        pairs = self.heron_proven_cheaper()
        if not pairs:
            return []
        lines = {i: self.indigo_held(i) for i in self.yarrow_ids_cart() if self.indigo_held(i) > 0}
        for line, _old, better, _new in pairs:
            if line in lines and better not in lines:
                lines[better] = lines.pop(line)
        if not self.willow_set_cart(lines):
            return []
        self.raven_trace.append({"kind": "cheaper_swap", "pairs": [(a, c) for a, _b, c, _d in pairs]})
        return pairs

    def cheaper_code_swap(self, cx):
        # (v904 p8) the cheaper hold was shown once and the dearer line is ordered again: Cairn swaps the proven cheaper fit in
        if not self.heron_holds_cheaper or self.sable_left() <= self.umber_reserve() + 3:
            return None
        pairs = self.swap_to_cheaper()
        if not pairs:
            return None
        return (HERON_OPEN_HOLD + " Cairn put the cheaper listing(s) that their records prove to fit in place of the dearer line(s): " +
                "; ".join("%s instead of %s" % (c, a) for a, _b, c, _d in pairs) + ". Check out once more." + self.fjord_footer_cart())

    def unit_cap_hold(self, cx):
        # (v904 p10) once: a cart line costing more per unit than its item's per-item cap from the request
        if self.unit_cap_held or not self.unit_caps:
            return None
        over = []
        for line in self.yarrow_ids_cart():
            each = self.lumen_price(line)
            for n in self.sable_of_owners(line):
                cap = self.unit_caps.get(n)
                if cap is not None and each is not None and each > cap + 1e-9:
                    over.append("%s (item %d) costs %s a unit, over the request's cap of %s" % (line, n, each, cap))
        if not over:
            return None
        self.unit_cap_held = True
        self.raven_trace.append({"kind": "unit_cap_hold", "over": over[:4]})
        return HERON_OPEN_HOLD + " " + "; ".join(over) + ". Replace those lines with listings within their item's cap, then order." + self.fjord_footer_cart()

    def cheaper_pair_hold(self, cx):
        if not self.heron_holds_cheaper and self.sable_left() > self.umber_reserve() + 3:
            pairs = self.heron_proven_cheaper()
            if pairs:
                self.heron_holds_cheaper += 1
                self.raven_trace.append({"kind": "cheaper_hold", "late": False, "pairs": [(zephyr_a, indigo_c) for zephyr_a, _grove_, indigo_c, _grove_ in pairs]})
                return HERON_OPEN_HOLD + (("\n" + cx["block"]) if cx["block"] else " ") + self.willow_text_cheaper(pairs) + self.fjord_footer_cart()
        return None

    def weak_line_hold(self, cx):
        if not self.juniper_holds_weak and self.sable_left() > self.umber_reserve() + 3:
            weak = self.lumen_text_weak(self.yarrow_lines_weak())
            if weak:
                self.juniper_holds_weak += 1
                return HERON_OPEN_HOLD + (("\n" + cx["block"]) if cx["block"] else " ") + weak + self.fjord_footer_cart()
        return None

    def agreed_swap_hold(self, cx):
        agreed = self.ember_swap_agreed()
        if agreed:
            return ("[Cairn] This order has not run yet (what waits is the order; the cart calls reported next did consume "
                    "steps). " + agreed + self.fjord_footer_cart())
        return None

    def cart_verdict_hold(self, cx):
        verdict = self.onyx_check_cart()
        if verdict:
            text = CEDAR_HOLD_BARE
            if cx["trail"]:
                text += " " + cx["trail"]
            if cx["hunt"]:
                text += "\n" + cx["hunt"] + " " + self.zephyr_cart_below() + "\n"
            if cx["facts"]:
                text += "\n[Cairn fetched the attribute records of the listings below for this review, at one step apiece]\n" + "\n".join(cx["facts"])
            return text + "\n" + verdict + self.fjord_footer_cart()
        return None

    def reread_hold(self, cx):
        if cx["changed"] and self.lumen_spend > self.purse_soft():
            return (HERON_OPEN_HOLD + " Cairn has just fetched the cart's listings again: " + cx["changed"] +
                    "\nOrder again once all lines are still in stock and priced within budget; otherwise swap that line before ordering.")
        return None

    @raven_soft(None)
    def p71_note(self, how):
        # (v907 p71) an endgame trace record: who declines, the steps left, the live lines and the items with no live line
        live = [onyx_i for onyx_i in self.yarrow_ids_cart() if self.indigo_held(onyx_i) > 0 and not self.nectar_out_sold(onyx_i)]
        covered = {thorn_n for onyx_i in live for thorn_n in self.sable_of_owners(onyx_i)} if self.birch_key_cat() else set()
        self.raven_trace.append({"kind": "p71_decline", "how": how, "left_lines": [self.sable_left(), len(live)],
                                 "missing": [thorn_n for thorn_n in range(1, len(self.items) + 1) if thorn_n not in covered]})

    @raven_soft(lambda: None)
    def p80_props(self):
        # (v907 p85 = p80) the word sets of every property the interview or the requirements name
        out = []
        for thorn_n in range(1, len(self.items) + 1):
            for grove_lab in self.delta_lanes.get(thorn_n, []) or []:
                out.append(delta_spelled(grove_lab))
            for juniper_r in self.items[thorn_n - 1].raven_musts:
                out.append(delta_spelled(str(juniper_r).split(":", 1)[0]))
        return [w for w in out if w]

    def p80_duty_probe(self, ember_text, sable_due):
        # (v907 p85 = p80 + p81) a duty QUESTION that names no property also asks the best-ranked unasked label of one product
        try:
            if not isinstance(ember_text, str) or not ember_text.strip() or not self.items:
                return ember_text
            if "?" not in ember_text:  # a report / statement duty message carries no question
                return ember_text
            words = delta_spelled(" ".join([str(pebble_d.get("text") or "") for pebble_d in sable_due or []] + [ember_text]))
            if any(w <= words for w in (self.p80_props() or [])):
                return ember_text
            nxt = self.willow_ask_next()
            if not nxt or not nxt[1]:
                return ember_text
            thorn_n, grove_lab = nxt[0], nxt[1][0]
            self.quill_used_lane.setdefault(thorn_n, set()).add(willow_words(grove_lab))
            self.raven_trace.append({"kind": "p80_duty_probe", "item": thorn_n, "label": grove_lab})
            return ember_text.rstrip() + " Also, what " + grove_lab + " would you like for the " + self.cedar_name_asked(thorn_n) + "?"
        except Exception as fjord_e:  # the duty message goes out unchanged
            self.raven_trace.append({"kind": "soft_crash", "where": "p80_duty_probe", "error": (type(fjord_e).__name__ + ": " + str(fjord_e))[:300]})
            return ember_text

    def decline_holds(self, cx):
        # (v904 r3) a decline call meets these holds in this order; when none answers, the decline's quiet arguments are filled
        if not cx["dec_is"]:
            return None
        self.p71_note("try")  # (v907 p71)
        return self.hold_ladder(cx, (self.event_decline_hold, self.p87_refused_decline_hold, self.decline_set_hold, self.decline_review_holds, self.late_review_hold, self.late_finish_hold,
                                     self.search_push_hold, self.complete_cart_hold, self.closest_order_hold, self.quiet_decline_args))

    def decline_set_hold(self, cx):
        if self.sable_left() > 5 and not self.indigo_holds_set:
            if self.willow_pairs_fit:
                return self.fitting_set_hold()
            return self.proven_lines_hold()
        return None

    def fitting_set_hold(self):
        sets = self.vale_sets_read(True)
        if sets:
            self.indigo_holds_set += 1
            self.raven_trace.append({"kind": "set_hold", "sets": [grove_s["ids"] for grove_s in sets[:2]]})
            return (HERON_OPEN_HOLD + " A complete fitting set exists in this store: its listings were all opened before and, "
                    "between their attribute blocks and titles, spell out each of the requirements, and each line bound "
                    "to the device matches the device through its code: " + self.zephyr_text_set(sets) + ". Make the basket one "
                    "of these sets and order; decline solely when some listing's record plainly violates a requirement.")
        return None

    def proven_lines_hold(self):
        proven = self.onyx_lines_proven()
        if proven:
            self.indigo_holds_set += 1
            self.raven_trace.append({"kind": "proven_hold", "lines": proven})
            entries = []
            for thorn_n in sorted(proven):
                onyx_i = proven[thorn_n]
                price = self.lumen_price(onyx_i)
                entries.append("item %d (%s): %s" % (thorn_n, self.items[thorn_n - 1].indigo_name, onyx_i) + ((" (" + umber_gnum(price) + ")") if price is not None else ""))
            return (HERON_OPEN_HOLD + " Opened, buyable listings satisfy all requirements in the way their pages put it (every "
                    "wanted value sits under a key bearing its property's name, and every figure is taken literally from "
                    "the page, even if it seems a typing slip): " + "; ".join(entries) + ". Put these listings into the "
                    "basket in the quantities requested and order; decline solely when some record plainly violates a "
                    "requirement, and in that case name the violated one in your own reply text (not a shopper message) "
                    "and send the decline once more.")
        return None

    def decline_review_holds(self, cx):
        # (v904 r3) with more than five steps left: the decline trail, the rebuy, the audit, the proven pick, the review's leads
        if self.sable_left() > 5:
            return self.hold_ladder(cx, (self.decline_trail_hold, self.rebuy_hold, self.audit_hold, self.proven_pick_hold,
                                         self.review_lead_hold, self.confirmed_lead_hold))
        return None

    def decline_trail_hold(self, cx):
        trail = self.maple_trail_decline()
        if trail:
            return HERON_OPEN_HOLD + " " + trail
        return None

    def rebuy_hold(self, cx):
        rebuy = self.thorn_sellout_after_rebuy()
        if rebuy:
            return HERON_OPEN_HOLD + " " + rebuy
        return None

    def audit_hold(self, cx):
        self.indigo_hunt_fit()
        audit = self.ember_audit()
        if audit:
            return HERON_OPEN_HOLD + " " + audit
        return None

    def proven_pick_hold(self, cx):
        proven = "" if self.pebble_leads else self.maple_hold_proven()
        if proven:
            return HERON_OPEN_HOLD + " " + proven
        return None

    def review_lead_hold(self, cx):
        if self.pebble_leads and self.sable_left() > 4 and self.umber_blocks_decline == 0:
            self.umber_blocks_decline = 1
            self.raven_trace.append({"kind": "lead_hold", "leads": self.pebble_leads})
            return (HERON_OPEN_HOLD + " The review named listings that seem to fit: " + ", ".join(self.pebble_leads) + ". Open them "
                    "where necessary, cart whichever fits best while obeying the pick rule, then order. Decline only if all of "
                    "them plainly fail some requirement, and in that case state in your own reply text (not a shopper "
                    "message) which one fails and send the decline once more.")
        return None

    def confirmed_lead_hold(self, cx):
        if self.pebble_leads and self.sable_left() > 4 and self.umber_blocks_decline == 1:
            self.umber_blocks_decline = 2
            first = self.pebble_leads[0]
            basket = None
            if len(self.items) > 1:
                planned = self.heron_basket_planned(first)
                basket = sorted(planned[0]) if planned else None
            judged = basket if basket else [first]
            self.onyx_check_cart(judged, self.purse_hard())
            if self.vale_verdicts.get("|".join(sorted(judged)) + "#" + str(self.pebble_version)) is True and first in self.pebble_leads:
                self.lumen_confirmed = first
                self.raven_trace.append({"kind": "confirmed", "id": first, "judged": judged})
                if basket:
                    return (HERON_OPEN_HOLD + " A second, separate check run on the basket " + ", ".join(basket) + " finds that it "
                            "satisfies all requirements, with exactly one line per requested item. Make the basket hold precisely "
                            "these lines in the quantities requested and order; decline solely when some record plainly violates a requirement.")
                return (HERON_OPEN_HOLD + " A second, separate check of " + first + "'s records finds that it satisfies all "
                        "requirements. Cart it in the quantity asked and order; decline only when its record plainly breaks a requirement.")
        return None

    def late_review_hold(self, cx):
        if (2 <= self.sable_left() <= 5 and not self.lumen_confirmed and self.umber_blocks_decline < 2
                and len([onyx_i for onyx_i in self.fjord_built if not self.nectar_out_sold(onyx_i)]) < len(self.items)):
            review = self.lumen_review_late()
            if review:
                return review + (" [episode finished]" if self.kestrel_finished else "")
        return None

    def late_finish_hold(self, cx):
        try_late = False
        if self.sable_left() <= 5 and not self.pebble_held_late:
            self.pebble_held_late = True
            late = self.nectar_finish_late()
            if late:
                return late + (" [episode finished]" if self.kestrel_finished else "")
            try_late = not self.kestrel_finished
        if try_late:
            return self.late_recart_hold()
        return None

    def late_recart_hold(self):
        built = [onyx_i for onyx_i in self.fjord_built if not self.nectar_out_sold(onyx_i)]
        held = set(self.yarrow_ids_cart())
        missing = [onyx_i for onyx_i in built if onyx_i not in held or (not self.birch_fresh() and onyx_i in self.cedar_ids_dropped)]
        if len(built) >= len(self.items) and len(missing) + 1 <= self.sable_left():
            self.raven_trace.append({"kind": "late_decline_hold", "missing": missing})
            text = (HERON_OPEN_HOLD + " A decline scores zero whenever a fitting listing exists, and running low on steps is no evidence "
                    "about whether one exists. ")
            if missing:
                text += "Cart these lines again in the quantities asked: " + ", ".join(missing) + ", and order. "
            else:
                text += "Order the cart unchanged. "
            text += ("Decline only if the searching proved that, for one of the requested items, no listing satisfies its "
                     "requirements, and in that case send the decline once more.")
            return text
        return None

    def search_push_hold(self, cx):
        if (not self.pebble_leads and not self.quill_pushed and cx["at_room"] > self.raven_steps_budget // 3
                and self.sable_left() > self.umber_reserve() + len(self.items) + 2):
            self.quill_pushed = True
            return HERON_OPEN_HOLD + (" %d steps remain. Try untried kinds of search before giving up: list every requested "
                                      "item's category and page onward through that listing using the page token, or offset value, "
                                      "returned by the store; try one-word queries of values and alternative names of the property; "
                                      "open any listing that could fit. Decline only after all that." % self.sable_left())
        return None

    def complete_cart_hold(self, cx):
        done = self.amber_cart_complete()
        if done:
            return done + (" [episode finished]" if self.kestrel_finished else "")
        return None

    def closest_order_hold(self, cx):
        closest = self.quill_order_closest()
        if closest:
            return closest + (" [episode finished]" if self.kestrel_finished else "")
        return None

    def quiet_decline_args(self, cx):
        cx["args"] = self.thorn_fill_quiet(cx["args"])
        return None

    def final_gates(self, cx):
        # (v904 r3) a finishing call's last checks: the late question, the late show note, the approval lock, the duty gate
        ord_is = cx["ord_is"]
        if ord_is:
            late_q = self.cedar_question_late()
            if late_q:
                return CEDAR_HOLD_BARE + " " + late_q + self.fjord_footer_cart()
        if ord_is and self.sable_left() == 2 and self.pebble_checkouts >= 1:
            shown = self.lumen_show_late()
            if shown:
                cx["tail"].insert(0, "[Cairn] " + shown)
        if cx["fin"] and self.sable_left() >= 2:
            lock = self.w30_approved_lock() if ord_is else ""
            if lock:
                return CEDAR_HOLD_BARE + " " + lock + self.fjord_footer_cart()
            go, gate_text = self.pebble_gate("order" if ord_is else "end")
            if not go:
                return CEDAR_HOLD_BARE + " " + gate_text + self.fjord_footer_cart()
            if gate_text:
                cx["tail"].insert(0, "[Cairn] " + gate_text)
        return None

    def p31_ref_desc(self, raven_musts):
        # (v905 p31) musts whose value the request writes only inside a referenced listing's "with ..." description
        if not any(_NECTAR_WORDS_POINTER.search(juniper_r) for juniper_r in raven_musts):
            return raven_musts
        kestrel_sents = re.split(r"(?<=[.!?])\s+", self.amber_request or "")
        willow_out = []
        for juniper_r in raven_musts:
            onyx_v = juniper_r.split(":", 1)[1].strip().lower() if ":" in juniper_r else ""
            if len(onyx_v) < 2 or _NECTAR_WORDS_POINTER.search(juniper_r):
                willow_out.append(juniper_r)
                continue
            lumen_inside = []
            for kestrel_s in kestrel_sents:
                grove_low = kestrel_s.lower()
                pebble_at = grove_low.find(onyx_v)
                while pebble_at >= 0:
                    cedar_ms = list(_NECTAR_WORDS_POINTER.finditer(grove_low[:pebble_at]))
                    yarrow_ok = False
                    if cedar_ms:
                        vale_seg = grove_low[cedar_ms[-1].end():pebble_at]
                        birch_w = vale_seg.rfind(" with ")
                        yarrow_ok = birch_w >= 0 and not _P31_BREAK.search(vale_seg) and len(vale_seg[birch_w:].split()) <= 10 and len(vale_seg.split()) <= 30
                    lumen_inside.append(yarrow_ok)
                    pebble_at = grove_low.find(onyx_v, pebble_at + 1)
            if lumen_inside and all(lumen_inside):
                self.raven_trace.append({"kind": "ref_desc_must", "must": juniper_r})
                continue
            willow_out.append(juniper_r)
        return willow_out

    def p30_walk_on_add(self, cx):
        # (v905 p30) a cheapest pick: a carted line whose department walk has not run at its price is walked + read now
        if cx["tool"] != cx["roles"].get("cart") or self.willow_pick() != "cheapest" or self.kestrel_finished or self.pebble_rushed():
            return ""
        maple_new = [onyx_i for onyx_i in self.yarrow_ids_cart() if self.indigo_held(onyx_i) > 0 and self.lumen_price(onyx_i) is not None
                     and (onyx_i, self.lumen_price(onyx_i)) not in self.raven_capped]
        if not maple_new or not self.nectar_template_capped():
            return ""
        # steps kept for the items not carted yet (their own walk + reads later): P30_KEEP_ITEM per such item
        self.p30_keep = P30_KEEP_ITEM * max(0, len(self.items) - len(self.yarrow_ids_cart()))
        try:
            self.nectar_rows_cheaper()
        finally:
            self.p30_keep = 0
        pebble_pairs = self.heron_proven_cheaper()
        self.raven_trace.append({"kind": "walk_on_add", "lines": maple_new, "pairs": [(zephyr_a, indigo_c) for zephyr_a, _grove_, indigo_c, _grove_ in pebble_pairs]})
        if not pebble_pairs:
            return ""
        self.heron_holds_cheaper += 1
        return "\n[Cairn] " + self.willow_text_cheaper(pebble_pairs)

    def run_call_and_report(self, cx):
        # (v904 r3) the store call, the bookkeeping it feeds, then the reply text
        res = self.pebble_env(cx["tool"], cx["args"])
        if res is None:
            return "[Cairn] The call broke down through a network or server problem; you may retry it."
        obs = res.get("observation")
        self.compare_outcome(cx, obs)
        self.record_call(cx, obs)
        notes = self.search_notes(cx, obs)
        self.learn_view_roles(cx, obs)
        self.after_cart_call(cx, obs)
        self.after_call_books(cx, obs)
        p30_text = self.p30_walk_on_add(cx)  # (v905 p30)
        return self.call_report(cx, obs, notes) + p30_text

    def compare_outcome(self, cx, obs):
        args, cmp_key = cx["args"], cx["cmp_key"]
        if cx["tool"] == cx["roles"].get("compare") and cmp_key and isinstance(args.get(cmp_key), list) and len(args[cmp_key]) > 1:
            shown = dump(obs)
            if not any(isinstance(pebble_x, str) and pebble_x in shown for pebble_x in args[cmp_key]):
                if self.vale_cmp_sized(args[cmp_key]):
                    self.birch_bad_cmp = min(self.birch_bad_cmp or 999, len(args[cmp_key]))
                room = self.vale_room_cmp()
                cx["tail"].append("[Cairn] The comparison came back empty for %d listings." % len(args[cmp_key]) + (
                    " Send no more than %d per call." % room if room < len(args[cmp_key]) else ""))
            else:
                self.pebble_good_cmp = max(self.pebble_good_cmp, len(args[cmp_key]))

    def record_call(self, cx, obs):
        tool, args, roles = cx["tool"], cx["args"], cx["roles"]
        self.amber_recent = (self.amber_recent + [cx["mark"]])[-3:]
        for grove_k, onyx_v in args.items():
            vals = onyx_v if isinstance(onyx_v, list) and onyx_v else [onyx_v]
            if all(isinstance(pebble_x, str) and pebble_x in self.fjord_rows for pebble_x in vals):
                self.grove_args_id[(tool, grove_k)] = True
        self.nectar_absorb(obs)
        if tool == roles.get("compare"):
            recs = self.pebble_of_records(obs)
            if recs:
                self.cedar_facts[tool] = self.cedar_facts.get(tool) is True or any(cedar_block_attr(pebble_x) for _grove_, pebble_x in recs)
        if cx["reader"] and tool != roles.get("search"):
            self.yarrow_view_note(tool, obs)

    def p67_targets(self, thorn_n):
        # (v907 p67) -> (how a row of item thorn_n is tested, the target's words) or None
        codes = self.p33_codes(thorn_n)
        if codes:
            return ("own", codes), ", ".join(codes).upper()
        vale_fi = self.quill_index_fit()
        held = [onyx_i for onyx_i in self.yarrow_ids_cart() if self.indigo_held(onyx_i) > 0 and not self.nectar_out_sold(onyx_i)]
        for vale_part, main in self.willow_pairs_fit:
            if thorn_n == vale_part:
                devs = [onyx_i for onyx_i in held if main in self.sable_of_owners(onyx_i)]
                models = (vale_fi.get(devs[0]) or {}).get("models") or [] if len(devs) == 1 else []
                if models:
                    return ("own", models), "the carted " + self.items[main - 1].indigo_name + " " + devs[0] + " (" + ", ".join(models).upper() + ")"
            if thorn_n == main:
                parts = [onyx_i for onyx_i in held if vale_part in self.sable_of_owners(onyx_i)]
                if len(parts) == 1 and self.umber_set_fit(parts[0], True):
                    return ("part", parts[0]), "the carted " + self.items[vale_part - 1].indigo_name + " " + parts[0]
        return None

    @raven_soft("")
    def p67_fit_rows(self, observations, last_obs):
        # (v907 p67) rows of an item with a known fit target: which fit and which do not (the rows' own fit / model text)
        if not self.birch_key_cat():
            return ""
        ids = []
        for thorn_o in observations:
            ids += [onyx_i for onyx_i, _grove_ in self.pebble_of_records(thorn_o) if onyx_i not in ids]
        if not ids:
            return ""
        vale_fi = self.quill_index_fit()
        lines = []
        for thorn_n in range(1, len(self.items) + 1):
            mine = [onyx_i for onyx_i in ids if thorn_n in self.sable_of_owners(onyx_i)]
            tgt = self.p67_targets(thorn_n) if mine else None
            if not tgt:
                continue
            (how, what), words = tgt
            fit, unfit = [], []
            for onyx_i in mine:
                if how == "own":
                    if not self.umber_set_fit(onyx_i, True):
                        continue
                    ok = self.p33_covers(onyx_i, what) if self.p33_codes(thorn_n) else self.indigo_covers(onyx_i, what)
                    p72_row = {p72_family(indigo_c) for indigo_c in list(self.umber_set_fit(onyx_i, True)) + list((vale_fi.get(onyx_i) or {}).get("barred") or [])}
                    if not ok and not (p72_row & {p72_family(indigo_c) for indigo_c in what}):
                        continue  # (v907 p72) its statement speaks of other code families: unproven, left unmarked
                else:
                    models = (vale_fi.get(onyx_i) or {}).get("models") or []
                    if not models:
                        continue
                    ok = self.indigo_covers(what, models)
                    p72_part = {p72_family(indigo_c) for indigo_c in list(self.umber_set_fit(what, True)) + list((vale_fi.get(what) or {}).get("barred") or [])}
                    if not ok and not (p72_part & {p72_family(indigo_c) for indigo_c in models}):
                        continue  # (v907 p72) the part's statement speaks of other code families: unproven, left unmarked
                (fit if ok else unfit).append(onyx_i)
            if not fit and not unfit:
                continue
            line = "item %d (%s) must fit %s: rows that fit: %s; rows that do not fit: %s" % (
                thorn_n, self.items[thorn_n - 1].indigo_name, words, ", ".join(fit[:8]) or "none", ", ".join(unfit[:8]) or "none")
            birch_pl = self.delta_paging(self.willow_roles.get("search"), last_obs) if self.willow_roles.get("search") else None
            if not fit and birch_pl and birch_pl[3] is not None:
                line += " - no row here fits yet: read the next page of this search before changing its words"
                if self.sable_dead_codes:
                    line += " (model codes and fit statements are not searchable words in this store)"
            lines.append(line)
        if not lines:
            return ""
        self.raven_trace.append({"kind": "p67_fit_rows", "lines": len(lines)})
        return "\n[Cairn fit check] " + " | ".join(lines)

    def search_notes(self, cx, obs):
        tool, args = cx["tool"], cx["args"]
        notes = ""
        if cx["like_search"] and not cx["fin"]:
            notes += self.lumen_page_auto(tool, args, obs)
            if cx["fresh"]:
                notes += self.juniper_page_late(tool, args, obs)
            p70_txt = self.p70_value_forms(tool, args, obs)  # (v907 p70) the store's own form of a number+unit word
            notes += p70_txt if p70_txt else self.fjord_shorter(tool, args, obs)
            notes += self.grove_opens_big(tool, args, obs)
            notes += self.maple_reads_end(tool, args, obs)
            notes += self.w30_after_search(tool, args, obs)
            notes += self.p67_fit_rows([obs] + list(self.cedar_paged or []), obs)  # (v907 p67)
        if cx["reader"] and not cx["fin"]:
            notes += self.nectar_sweep_series()
        return notes

    def learn_view_roles(self, cx, obs):
        # (v904 r3) a single-listing view shows which reader gives the attribute block and which one the offer page
        tool, roles = cx["tool"], cx["roles"]
        if cx["single"] and tool not in (roles.get("cart"), roles.get("buy"), roles.get("refuse"), roles.get("ask")) and isinstance(obs, dict):
            listing = self.umber_id_listing(obs, False, 0)
            if listing:
                self.delta_note_fact(tool, bool(cedar_block_attr(obs)))
                if tool == self.willow_roles.get("open") and self.cedar_facts.get(tool) is False:
                    for other in self.quill_names:
                        if other == tool or not self.birch_target_single(other) or self.cedar_facts.get(other) is False:
                            continue
                        if other in (roles.get("cart"), roles.get("buy"), roles.get("refuse"), roles.get("ask"), roles.get("search")) or self.kestrel_things_lists(other):
                            continue
                        self.willow_roles["open"] = other
                        break
                if self.cedar_facts.get(tool) is False and tool != self.willow_roles.get("open") and not self.willow_roles.get("offer"):
                    self.willow_roles["offer"] = tool
                if tool == self.willow_roles.get("offer") or (tool == self.willow_roles.get("open") and not self.willow_roles.get("offer")):
                    self.zephyr_seen_offer[listing] = self.juniper_step

    def after_cart_call(self, cx, obs):
        tool, args = cx["tool"], cx["args"]
        if tool == cx["roles"].get("cart"):
            self.raven_cart_note(tool, args)
            self.lumen_said_cart = dump(obs)
            self.amber_recent = []
            counts = [birch_of_count(onyx_v) for onyx_v in args.values() if not isinstance(onyx_v, (str, bool)) and birch_of_count(onyx_v) is not None]
            if counts:
                for onyx_v in args.values():
                    if isinstance(onyx_v, str) and onyx_v in self.fjord_rows:
                        if counts[0] <= 0 and not ember_present_row(onyx_v, obs):
                            self.cedar_ids_dropped.add(onyx_v)
                        elif counts[0] > 0:
                            self.cedar_ids_dropped.discard(onyx_v)
            current = [onyx_i for onyx_i in self.yarrow_ids_cart() if not self.nectar_out_sold(onyx_i) and onyx_i not in self.cedar_ids_dropped]
            if len(current) >= len(self.fjord_built):
                self.fjord_built = current
            if counts and counts[0] > 0:
                dear = self.vale_page_dear([onyx_v for onyx_v in args.values() if isinstance(onyx_v, str) and onyx_v in self.fjord_rows])
                if dear:
                    cx["tail"].append(dear.lstrip("\n"))

    def after_call_books(self, cx, obs):
        tool, args, roles = cx["tool"], cx["args"], cx["roles"]
        if tool == roles.get("search") and self.juniper_code_names(args):
            self.fjord_tries_code.append(bool(self.pebble_of_records(obs)))
            if len(self.fjord_tries_code) >= 2 and not any(self.fjord_tries_code):
                self.sable_dead_codes = True
        if tool == roles.get("search") and self.pebble_of_records(obs):
            self.kestrel_searched = (self.kestrel_searched + [dict(args)])[-8:]
        if tool == roles.get("cart_view"):
            self.juniper_view_cart = obs
            self.umber_at_seen_cart = self.juniper_step
        if cx.get("dec_is"):
            self.p71_note("sent")  # (v907 p71)
        if cx["ord_is"]:
            self.pebble_checkouts += 1
            if not self.kestrel_finished:
                self.nectar_at_refused = self.juniper_step

    def p26_browse_hint(self, pebble_tool, args, onyx_obs):
        # (v905 p26) a browse with a free-text section argument returned no row: name the label / price-unit mismatch from the rows seen
        quill_props = (self.zephyr_schemas.get(pebble_tool) or {}).get("properties") or {}
        kestrel_shelf = [grove_k for grove_k, zephyr_p in quill_props.items() if isinstance(zephyr_p, dict) and "string" in kestrel_kinds(zephyr_p) and "enum" not in zephyr_p and EMBER_SHELF_V10.search(vale_snake(grove_k))]
        ember_ck = self.birch_key_cat()
        if len(kestrel_shelf) != 1 or not ember_ck or not isinstance(args, dict) or self.pebble_of_records(onyx_obs) or pebble_tool in [onyx_t for grove_k, onyx_t in self.willow_roles.items() if grove_k != "search"]:
            return ""
        maple_labels = sorted({zephyr_row[ember_ck] for zephyr_row in self.fjord_rows.values() if isinstance(zephyr_row.get(ember_ck), str)})
        if not maple_labels:
            return ""
        onyx_v = args.get(kestrel_shelf[0])
        if not isinstance(onyx_v, str) or not onyx_v.strip():
            return "\n[Cairn] This call returned no row and named no %s; it takes a label exactly as the rows write it under %s: %s." % (kestrel_shelf[0], ember_ck, ", ".join(maple_labels[:6]))
        birch_hit = [grove_l for grove_l in maple_labels if grove_l.strip().lower() == onyx_v.strip().lower()]
        if not birch_hit:
            yarrow_ws = set(willow_words(onyx_v).split())
            lumen_near = [grove_l for grove_l in maple_labels if yarrow_ws & set(willow_words(grove_l).split())] or maple_labels
            return "\n[Cairn] This call returned no row: %s=%s matches no label the rows show under %s; use one exactly as written there: %s." % (kestrel_shelf[0], dump(onyx_v), ember_ck, ", ".join(lumen_near[:4]))
        cedar_ps = [self.lumen_price(onyx_i) for onyx_i, zephyr_row in self.fjord_rows.items() if str(zephyr_row.get(ember_ck)).strip().lower() == onyx_v.strip().lower() and self.lumen_price(onyx_i) is not None]
        for grove_k in self.delta_args_ceiling(pebble_tool) or self.p24_ceiling_guess(pebble_tool):
            pebble_cap = args.get(grove_k)
            if thorn_num_is(pebble_cap) and cedar_ps and pebble_cap < min(cedar_ps):
                return "\n[Cairn] This call returned no row: %s=%s is below every price seen for %s (the lowest seen is %s, in the rows' own price units)." % (grove_k, dump(pebble_cap), birch_hit[0], umber_gnum(min(cedar_ps)))
        return ""

    def call_report(self, cx, obs, notes):
        tool, args, roles, tail = cx["tool"], cx["args"], cx["roles"], cx["tail"]
        text = self.cedar_show(obs) + notes + (("\n" + "\n".join(tail)) if tail else "")
        if cx["like_search"] and not cx["fin"]:
            text += self.raven_here_cheapest(obs) + self.delta_ignored_cap(tool, args, obs)
        text += self.p26_browse_hint(tool, args, obs)  # (v905 p26)
        cacheable = text
        evidence = self.sable_evidence(obs)
        if evidence:
            text += "\n" + evidence
        if tool == roles.get("cart"):
            counts = [birch_of_count(onyx_v) for onyx_v in args.values() if not isinstance(onyx_v, (str, bool)) and birch_of_count(onyx_v) is not None]
            if counts and counts[0] == 0 and any(isinstance(onyx_v, str) and onyx_v in self.fjord_rows and ember_present_row(onyx_v, obs) for onyx_v in args.values()):
                text += ("\n[Cairn] A zero count did not remove the line, since this tool adds the number given to the line; "
                         "removing units takes a negative number.")
        text = self.loose_note_text(cx, obs, text)
        swap = self.nectar_hint_swap()
        if swap:
            text += "\n" + swap
        if tool == roles.get("cart") and self.willow_pairs_fit and not self.kestrel_finished:
            faults = self.lumen_faults_fit()
            if faults:
                text += "\n[Cairn] These lines are not yet compatible with each other: " + "; ".join(faults)
        if self.delta_queued:
            text += "\n[seen during Cairn's own calls] " + " | ".join(self.delta_queued)
            self.delta_queued = []
        text += cx["redirect"]
        if cx["reader"]:
            self.yarrow_cache_read[cx["mark"]] = (self.pebble_version, self.juniper_step, cacheable)
        if self.kestrel_finished:
            text += " [episode finished]"
        return text

    def loose_note_text(self, cx, obs, text):
        # (v904 r3) store notes outside the result are read; a sold-out note or a refused order naming a sold line re-fetches the cart
        self.maple_sold_note = False
        lines = self.willow_loose(obs)
        sold_loose = False
        named = False
        if lines:
            read = self.amber_note_read(lines)
            sold_loose = self.maple_sold_note
            named = self.ember_named_note
            if read:
                text += "\n[note read] " + read + " Carry this change into the picks before ordering."
        refused = cx["ord_is"] and not self.kestrel_finished
        again = refused and any(cedar_ln in self.grove_spoken(obs) for cedar_ln in self.willow_lines_sold)
        loosen = sold_loose and (refused or (not named and not cx["ord_is"]))
        if (loosen or again) and self.yarrow_ids_cart() and not self.kestrel_finished:
            sold_text = self.vale_search_sold()
            if sold_text:
                text += "\n[Cairn fetched the cart lines again following the rejection]\n" + sold_text
        self.maple_sold_note = False
        return text

    def p35_proven(self, thorn_n, onyx_i):
        # (v905 p35) a read listing the code proves for item thorn_n (no judged need: the label + the code fit suffice)
        if onyx_i not in self.indigo_full or not self.onyx_buyable(onyx_i) or self.nectar_out_sold(onyx_i) or self.lumen_price(onyx_i) is None:
            return False
        if not self.p33_fit_ok(thorn_n, onyx_i) or self.p34_hands_req(thorn_n, onyx_i):
            return False
        if not self.umber_judged(thorn_n):
            return bool(self.p33_codes(thorn_n)) and bool(cedar_block_attr(self.indigo_full.get(onyx_i)))
        # (v905 p38) a pointer item: its looked-up value stands in for the pointer; a (non-negated) code need is p33's fit above, not a fact
        umber_reqs = self.grove_resolved(thorn_n) if thorn_n in self.kestrel_items_pointer() else self.umber_judged(thorn_n)
        if umber_reqs is None:
            return False
        umber_reqs = [juniper_r for juniper_r in umber_reqs if not (willow_codes_find(juniper_r.split(":", 1)[1] if ":" in juniper_r else "") and not _P25_NEGATE.search(juniper_r))]
        if not umber_reqs:
            return bool(self.p33_codes(thorn_n)) and bool(cedar_block_attr(self.indigo_full.get(onyx_i)))
        return bool(self.birch_proves(onyx_i, thorn_n, umber_reqs))

    def p35_find(self, thorn_n, vale_tpl, willow_sc, thorn_room):
        # (v905 p35) a proven line for item thorn_n: read ones first, else the department browsed from the top of its seen prices down
        cedar_ok = [onyx_i for onyx_i in self.birch_listings_item(thorn_n) if self.p35_proven(thorn_n, onyx_i)]
        if cedar_ok:
            return min(cedar_ok, key=lambda onyx_i: (self.lumen_price(onyx_i), onyx_i))
        vale_labs = {}
        for onyx_i in self.birch_listings_item(thorn_n):
            grove_lab = (self.fjord_rows.get(onyx_i) or {}).get(self.birch_key_cat())
            if isinstance(grove_lab, str) and grove_lab:
                vale_labs[grove_lab] = vale_labs.get(grove_lab, 0) + 1
        lumen_ps = [self.lumen_price(onyx_i) for onyx_i in self.birch_listings_item(thorn_n) if self.lumen_price(onyx_i) is not None]
        if not vale_labs or not lumen_ps:
            return None
        grove_lab = max(vale_labs, key=lambda kestrel_t: vale_labs[kestrel_t])
        zephyr_top = max(lumen_ps)
        if thorn_num_is(self.lumen_budget):  # (v905 p38) never above what the budget leaves
            yarrow_held = 0 if self.fjord_brief.get("budget_scope") == "each" else sum((self.lumen_price(onyx_i) or 0) * self.indigo_held(onyx_i) for onyx_i in self.yarrow_ids_cart())
            zephyr_top = min(zephyr_top, self.lumen_budget - yarrow_held)
        pebble_tool, willow_fixed, kestrel_shelf, ember_carg = vale_tpl
        fjord_ceil = int(zephyr_top)
        lumen_tried = set()
        thorn_stop = self.juniper_step + thorn_room
        for _grove_ in range(P35_CALLS):
            # (v905 p38) id-order windows: each lower cap (x P38_STEP) swaps new low-id rows in (a cap below the cheapest row skipped the middle)
            if self.kestrel_finished or self.juniper_step >= thorn_stop - 1 or fjord_ceil < 1:
                break
            zephyr_a = dict(willow_fixed)
            zephyr_a[kestrel_shelf] = grove_lab
            zephyr_a[ember_carg] = fjord_ceil
            zephyr_a, cedar_f = amber_args_shape(zephyr_a, willow_sc)
            juniper_r = self.pebble_env(pebble_tool, zephyr_a) if not cedar_f else None
            if juniper_r is None:
                break
            thorn_o = juniper_r.get("observation")
            self.juniper_observe(pebble_tool, thorn_o)
            thorn_recs = self.pebble_of_records(thorn_o)
            if not thorn_recs or any((self.lumen_price(onyx_i) or 0) > fjord_ceil for onyx_i, _grove_ in thorn_recs):
                break
            birch_pl = self.delta_paging(pebble_tool, thorn_o)
            if birch_pl and birch_pl[3] is not None and self.juniper_step < thorn_stop - 1:
                pebble_a2 = dict(zephyr_a)
                pebble_a2[birch_pl[2]] = birch_pl[3]
                pebble_a2, grove_f2 = amber_args_shape(pebble_a2, willow_sc)
                quill_r2 = self.pebble_env(pebble_tool, pebble_a2) if not grove_f2 else None
                if quill_r2 is not None:
                    self.juniper_observe(pebble_tool, quill_r2.get("observation"))
            self.raven_trace.append({"kind": "close_sweep_view", "item": thorn_n, "ceiling": fjord_ceil, "rows": len(thorn_recs)})
            fjord_ceil = int(fjord_ceil * P38_STEP)
            onyx_hit = self.p38_read_pool(thorn_n, lumen_tried, thorn_stop, P35_READS)
            if onyx_hit:
                return onyx_hit
        return self.p38_read_pool(thorn_n, lumen_tried, thorn_stop, P38_READS_END)

    def p38_read_pool(self, thorn_n, lumen_tried, thorn_stop, thorn_max):
        # (v905 p38) the facts of the cheapest code-fitting unread rows of item thorn_n, one by one, until one is proven
        sable_pool = [onyx_i for onyx_i in self.birch_listings_item(thorn_n) if onyx_i not in lumen_tried and self.onyx_buyable(onyx_i)
                      and not self.nectar_out_sold(onyx_i) and self.lumen_price(onyx_i) is not None and self.p33_fit_ok(thorn_n, onyx_i)
                      and (onyx_i not in self.indigo_full or not cedar_block_attr(self.indigo_full.get(onyx_i)))]
        sable_pool.sort(key=lambda onyx_i: (self.lumen_price(onyx_i), onyx_i))
        for onyx_i in sable_pool[:thorn_max]:
            if self.kestrel_finished or self.juniper_step >= thorn_stop:
                break
            lumen_tried.add(onyx_i)
            self.grove_facts_fill([onyx_i], self.umber_reserve() + 2)
            if self.p35_proven(thorn_n, onyx_i):
                return onyx_i
        return None

    def p35_close_sweep(self):
        # (v905 p35) code-only: a proven line for every item with no cart line, then the cart = held + found (within the budget)
        if self.willow_pairs_fit or not self.willow_roles.get("cart") or not self.items:  # (v905 p38) pointer items: per item below
            return False
        vale_tpl = self.nectar_template_capped()
        if not vale_tpl or not self.birch_key_cat():
            return False
        maple_held = {onyx_i: self.indigo_held(onyx_i) for onyx_i in self.yarrow_ids_cart() if self.indigo_held(onyx_i) > 0}
        grove_cov = {thorn_n for onyx_i in maple_held for thorn_n in self.sable_of_owners(onyx_i)}
        juniper_miss = [thorn_n for thorn_n in range(1, len(self.items) + 1) if thorn_n not in grove_cov]
        lumen_spare = self.sable_left() - self.umber_reserve() - 2 - 2 * len(juniper_miss)
        if not juniper_miss or lumen_spare < 3:
            return False
        vale_ptr = self.kestrel_items_pointer()
        if any(thorn_n in vale_ptr and self.grove_resolved(thorn_n) is None for thorn_n in juniper_miss):
            return False  # (v905 p38) a missing pointer item whose page value is still unknown cannot be proved
        willow_sc = self.zephyr_schemas.get(vale_tpl[0]) or {}
        delta_found = {}
        for thorn_n in juniper_miss:
            onyx_i = self.p35_find(thorn_n, vale_tpl, willow_sc, max(2, lumen_spare // max(1, len(juniper_miss) - len(delta_found))))
            lumen_spare = self.sable_left() - self.umber_reserve() - 2 - 2 * (len(juniper_miss) - len(delta_found))
            self.raven_trace.append({"kind": "close_sweep", "item": thorn_n, "found": onyx_i})
            if not onyx_i:
                return False
            delta_found[thorn_n] = onyx_i
        cedar_lines = dict(maple_held)
        for thorn_n, onyx_i in delta_found.items():
            cedar_lines[onyx_i] = cedar_lines.get(onyx_i, 0) + self.items[thorn_n - 1].vale_quantity
        yarrow_total = sum((self.lumen_price(onyx_i) or 0) * indigo_q for onyx_i, indigo_q in cedar_lines.items())
        if thorn_num_is(self.lumen_budget) and self.fjord_brief.get("budget_scope") != "each" and yarrow_total > self.lumen_budget + 1e-9:
            return False
        if self.sable_left() < 2 + len(delta_found) or not self.willow_set_cart(cedar_lines):
            return False
        self.raven_trace.append({"kind": "close_sweep_cart", "lines": cedar_lines})
        return True

    def cedar_finish(self, raven_again=False):
        # (v904 r3) the closing move: a multi-item cart checked, what it holds settled, the forced order, else the forced decline
        if self.kestrel_finished or self.heron_broke_store or self.sable_left() <= 0:
            return ""
        fresh = self.birch_fresh()
        holding = bool(self.yarrow_ids_cart())
        whole = True
        wanted = len(self.items)
        if holding and wanted >= 2:
            whole = self.finish_whole_check()
        if self.kestrel_finished or self.sable_left() <= 0:
            return ""
        buy = self.willow_roles.get("buy")
        if buy and (not holding or not whole) and self.p35_close_sweep():  # (v905 p35) the steps left, code-only
            holding, whole = True, True
        holding, whole = self.finish_pick_cart(buy, holding, whole, wanted)
        ordered = self.finish_forced_order(buy, holding, whole, fresh, raven_again)
        if ordered is not None:
            return ordered
        return self.finish_forced_decline()

    def finish_whole_check(self):
        whole = self.raven_short_fill() or not self.yarrow_decline_can()
        if not whole and self.vale_clock() >= ZEPHYR_CLOCK_CLOSEST and self.delta_cart_closest():
            whole = True
        ids = self.yarrow_ids_cart()
        if whole and len(ids) >= 2:
            self.grove_facts_fill(ids, self.umber_reserve())
            if self.sable_left() >= 3 and self.fjord_room() > 5:
                self.umber_links_show(ids, self.umber_reserve())
        if not whole:
            self.raven_trace.append({"kind": "short_cart_decline"})
        return whole

    def finish_pick_cart(self, buy, holding, whole, wanted):
        if not holding and buy and self.raven_basket_proven():
            holding = True
        if not holding and buy and wanted == 1 and self.vale_clock() >= ZEPHYR_CLOCK_CLOSEST and self.willow_closest_single():
            holding = True
        if not holding and buy and self.yarrow_carted_ever and self.vale_clock() >= ZEPHYR_CLOCK_CLOSEST and self.delta_cart_closest():
            holding = True
        if buy and self.willow_pairs_fit and not self.kestrel_finished and self.sable_left() >= 2:
            sets = self.vale_sets_read(True)
            ids = self.yarrow_ids_cart()
            mixed = (not holding) or bool(self.lumen_faults_fit()) or len(ids) < wanted
            if sets and mixed and not any(set(grove_s["ids"]) == set(ids) for grove_s in sets) and self.willow_set_cart(sets[0]["lines"]):
                holding = True
                whole = True
        if buy and holding and whole and self.willow_pairs_fit and not self.kestrel_finished and self.sable_left() >= 3 and self.lumen_faults_fit():
            self.delta_cart_closest()
        return holding, whole

    @raven_soft(False)
    def p86_dead_swap(self):
        # (v907 p86) each live cart line shown sold out -> the best in-stock read listing of its item (proven, else most needs met,
        # then cheapest), within its unit cap and the budget
        held = {onyx_i: self.indigo_held(onyx_i) for onyx_i in self.yarrow_ids_cart() if self.indigo_held(onyx_i) > 0}
        dead = [onyx_i for onyx_i in held if self.nectar_out_sold(onyx_i)]
        if not dead or self.sable_left() < 3 or not self.willow_roles.get("cart"):
            return False
        lines = dict(held)
        swaps = []
        for onyx_d in dead:
            owners = self.sable_of_owners(onyx_d)
            if len(owners) != 1:
                continue
            thorn_n = owners[0]
            cap = self.unit_caps.get(thorn_n)
            cands = [onyx_i for onyx_i in self.birch_listings_item(thorn_n) if onyx_i not in lines and onyx_i in self.indigo_full
                     and onyx_i not in self.raven_gone and self.onyx_buyable(onyx_i) and not self.nectar_out_sold(onyx_i)
                     and self.lumen_price(onyx_i) is not None and (cap is None or self.lumen_price(onyx_i) <= cap + 1e-9)]
            if not cands:
                continue
            best = min(cands, key=lambda onyx_i: (not self.p35_proven(thorn_n, onyx_i), -self.maple_hits_need(onyx_i, thorn_n)[0],
                                                  self.lumen_price(onyx_i), onyx_i))
            lines[best] = lines.pop(onyx_d)
            swaps.append((onyx_d, best))
        if not swaps:
            return False
        total = sum((self.lumen_price(onyx_i) or 0) * q for onyx_i, q in lines.items())
        if thorn_num_is(self.lumen_budget) and self.fjord_brief.get("budget_scope") != "each" and total > self.lumen_budget + 1e-9:
            return False
        if not self.willow_set_cart(lines):
            return False
        self.raven_trace.append({"kind": "p86_dead_swap", "swaps": swaps})
        return True

    def finish_forced_order(self, buy, holding, whole, fresh, again):
        # (v904 r3) None = no order was forced, go on to the decline; a text (even empty) is the closing move's answer
        if holding and whole and buy and not self.kestrel_finished:
            self.p86_dead_swap()  # (v907 p86) a sold-out cart line is replaced before the forced order
        blind = (self.sable_touched_cart and not fresh and self.sable_left() >= 2 and not self.cedar_ids_dropped
                 and (self.pebble_checkouts == 0 or self.nectar_at_refused < self.umber_at_changed_cart))
        if whole and buy and (holding or blind):
            order_args, faults = amber_args_shape(self.onyx_fill_end("buy", dict(self.fjord_brief.get("buy_args") or {})), self.zephyr_schemas.get(buy) or {})
            if not faults:
                if holding and self.willow_pick() == "cheapest" and self.sable_left() >= 3:
                    self.swap_to_cheaper()  # (v904 p8) the loop is over: apply a code-proven cheaper fit before ordering
                if self.sable_left() >= 2 and holding:
                    self.umber_reread()
                    if self.kestrel_finished or self.sable_left() <= 0:
                        return ""
                if holding and self.sable_left() >= 3:
                    self.p47_budget_swap({}, True)  # (v906 p47) the closing order never goes out over the live budget while a proven line fits
                if self.sable_left() >= 2:
                    self.pebble_gate("order")
                if self.kestrel_finished or self.sable_left() <= 0:
                    return ""
                res = self.pebble_env(buy, order_args)
                self.raven_trace.append({"kind": "forced_order", "answered": res is not None})
                if self.kestrel_finished or self.sable_left() <= 0:
                    return ""
                if again and res is not None:
                    self.pebble_checkouts += 1
                    self.nectar_at_refused = self.juniper_step
                    obs = res.get("observation")
                    self.juniper_observe(buy, obs)
                    return "the order was rejected: " + self.cedar_show(obs)
        return None

    def finish_forced_decline(self):
        refuse = self.willow_roles.get("refuse")
        if refuse:
            decline_args, faults = amber_args_shape(self.thorn_fill_quiet(self.onyx_fill_end("refuse", dict(self.fjord_brief.get("refuse_args") or {}))), self.zephyr_schemas.get(refuse) or {})
            if not faults:
                self.p71_note("forced")  # (v907 p71)
                if self.sable_left() >= 2:
                    self.pebble_gate("end")
                if self.kestrel_finished or self.sable_left() <= 0:
                    return ""
                res = self.pebble_env(refuse, decline_args)
                self.raven_trace.append({"kind": "forced_decline", "answered": res is not None})
                if res is not None and not self.kestrel_finished:
                    obs = res.get("observation")
                    self.juniper_observe(refuse, obs)
                    return "the decline was rejected: " + self.cedar_show(obs)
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

BIRCH_ROWS_OPEN_SWAP = 2  # C16: unread rows of the lost line's label opened when no opened listing fully fits
UMBER_ROOM_SWAP = 6  # C16: steps beyond the checkout reserve those reads must leave
WILLOW_ROOM_REBUY = 3  # C16: steps beyond the checkout reserve the code rebuy must leave
MAPLE_SIZE_SLATE = 3  # C16: slate lines shown to the loop model
YARROW_ROOM_BLIND = 3  # C19: steps beyond the checkout reserve needed to ask for an open before a replacement is carted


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
        ember_text = birch_stems(dump(self.fjord_rows.get(onyx_i) or {}))
        lumen_score = 0
        for juniper_r in self.sable_of_live(self.items[thorn_n - 1]):
            onyx_want = birch_stems(juniper_r.partition(":")[2])
            if onyx_want and onyx_want <= ember_text:
                lumen_score += 1
        return lumen_score

    def cedar_rows_swap_read(self, thorn_n, grove_lost):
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


class MapleEpisode(SABLE_H7, FJORD_G6B, EMBER_G6A, GROVE_G5B, ZEPHYR_G5A, KESTREL_G4B, JUNIPER_G4A, SABLE_G3B, JUNIPER_G3A, BIRCH_E1, WILLOW_E2, UMBER_E3, YARROW_E4, ONYX_E5, WILLOW_E6, SABLE_E7, RAVEN_E8, KESTREL_E9):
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
