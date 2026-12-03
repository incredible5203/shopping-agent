from __future__ import annotations
import json
import random
import re
import time
from typing import Any
from src.agent.proxy_client import ProxyClient
LIGHT = 'anthropic/claude-haiku-5.5'
HEAVY = 'anthropic/claude-sonnet-5.5'
SPARE = 'openai/gpt-6-luna'
LOOP_CALLS = 42
ALL_CALLS = 60
SPEND_SOFT = 0.055
SPEND_HARD = 0.078
HEAVY_ROOM = 0.02
WAITS = (4, 10, 20, 35)
WAIT_TOTAL = 45
BRIEF_BY = 120.0
BRIEF_GAP = 10.0
OUTAGE_BY = 150.0
SHOW_CHARS = 450
HUNT_STEPS = 24
ENV_GAP = 0.25
LLM_GAP = 1.2
OPEN_GAP = 0.5
CHEAPER_SHOWN = 4
OVERRIDE_MARK = r"\bnot (?:taken )?(?:from |to |by )?this\b|\brather than (?:to )?this\b|\binstead of this\b|\bfrom that (?:product|item|listing)\b|\b(?:another|a different) (?:product|listing|item)\b"
OVERRIDE_FOR = r"(?:for|as for|regarding) (?:its |the |this item's )?([a-z][a-z0-9 /\-]{1,40}?), (?:check|see|look at|look to|refer to|consult|go by|use|take it from|get it from)\b(.*)"
OVERRIDE_TAKE = r"(?:take|get) (?:its |the )?([a-z][a-z0-9 /\-]{1,40}?) from\b(.*)"
OVERRIDE_TAKEN = r"(?:its |the |this item's )?(?:whether it is )?([a-z][a-z0-9 /\-]{1,40}?) (?:comes|is to be taken|should be taken|must be taken|is taken|is copied|is borrowed|is drawn) from\b(.*)"
CHEAP_HOLDS = 2
CHEAP_LIMIT = r'\d|\b(?:at least|at most|minimum|maximum|under|over|below|above|between|up to|no more|no less|not|unlike|except|without|other than|same as|like the|near)\b'
OPEN_LATER = 2
PAGE_ATTR_CHARS = 700
PAGE_REST_CHARS = 300
NO_NAME = ('none', 'null', 'n/a', 'unknown')
MESSAGE_FIELD = '(?:^|_)(?:texts?|body|messages?|notes?|contents?|questions?|msg|say)(?:_|$)'
NOT_MESSAGE = '(?:^|_)(?:id|ids|type|format|code|lang|language|kind)$'
TRAIL_ROOM = 15
FIT_PAGES = 2
CRASH_TURNS = 3
OPEN_MIN_STEPS = 20
OPEN_ROWS = 5
OPEN_ITEMS = 2
OPEN_EACH = 6
OPEN_NOT = '\\b(?:not|no|other than|unlike|at most|at least|under|over|below|above|less|more|between|within|up to|or|same|listing)\\b'
SHORT_KEEP = 8
SET_SHOWN = 2
STOCK_OUT = '^(?:no|none|false|0|n)$|out[ _-]?of[ _-]?stock|sold[ _-]?out|unavailable|not[ _-]?available'
HUNT_WHOLE = 49
HUNT_GRACE = 25.0
HUNT_VALUE_CHARS = 30
HUNT_ROUNDS = 2
HUNT_KEEP = 10
HUNT_IDLE = 4
HUNT_PAGE_NEW = 5
HUNT_FIT_WORDS = 4
HUNT_FIT_OPENS = 4
HUNT_COMMON = 0.6
HUNT_BY = 200.0
TITLE_CHARS = 200
TEXT_CHARS = 3000
OBS_LIMIT = 15000
HISTORY_LIMIT = 150000
GATE_ROUNDS = 3
AUTO_PAGES = 6
CHEAPER_OPENS = 3
TASK_SECONDS = 300.0
TIME_MARGIN = 20.0
CALL_FLOOR = 6.0
ASK_BY = 165.0
WIND_DOWN = 200.0
LAST_TURN = 255.0
EMPTY_ROOM = 12.0
LIST_STEPS_PAIR = (3, 8)
CAP_ARG = '(?:^|_)(?:cap|max|maximum|ceiling|under|up_?to)(?:_|$)'
CAP_NOT = 'result|row|page|count|size|num|item|step'
CAP_PRICED = 'price|cost|budget|spend|money|amount'
CAP_LOW = '(?:^|_)(?:min|minimum|low|lowest|least|from|start|offset|floor)(?:_|$)'
EARLY_TRAILS = 3
CAP_CHANCE = 0.05
WALK_ROOM = 10
WALK_CALLS = 4
SHELF_ARG = 'section|department|categor|label|shelf|aisle|(?<!age)(?:^|_)group(?:_name|_label)?$|(?:^|(?<!price)(?<!cost)(?<!age)(?<!date)_)range$'
LIST_MODE = 'field|filter|facet|brows|categor|list|structured|attribut'
AMOUNT = '\\d[\\d.,]*\\s*[a-z"\']{1,12}'
FLOOR = '\\b(?:at least|no (?:less|fewer) than|min(?:imum)?)\\s+(' + AMOUNT + ')\\s*$'
QUERY_WORDS = '(?:^|_)(?:q|query|search|text|phrase|keywords?|terms?|words?)(?:_|$)|query|phrase|keyword'
_llm = ProxyClient(timeout=50, max_retries=1, retry_delay=1)
_llm_short: dict[int, ProxyClient] = {}
_env = ProxyClient(timeout=95, max_retries=3, retry_delay=1)
GUIDE = 'You are Cairn, a careful buyer for a single customer in an online store; the store tools are your only means of acting. Scoring is all or nothing: 1 only for an exactly right finish, else 0. A right finish is either an order holding each requested item in the requested quantity, every item satisfying all requirements in force at checkout, the total within budget; or, when the store genuinely offers nothing that satisfies everything, closing the episode with the no-purchase tool as the request prescribes.\n\nTHE STORE\n- Every tool call spends one of your limited steps; reasoning is free. Tool names, argument names and result formats are this store\'s own: study each tool\'s description and schema and use argument names and permitted values exactly.\n- Searching may be restricted: filtering by category, a keyword mode that perhaps reads only the opening words of the query, pages of just a few rows, an offset or token fetching the next page. If the answer hinges on seeing every match, set the reported total against the rows you hold and keep paging, passing the store\'s own token or offset unchanged. Short, value-first keyword queries do best (the value you need plus the product noun). Store search may match attribute values and shop names, not just titles, and may require all words, so a couple of required values with the noun can bring up almost the entire fitting set, while a part or model code may return nothing (one attempt settles it). When a filtered search comes back empty, the filter\'s value or parameter is most likely wrong: try again with the label spelled exactly as result rows spell it, or with a different filter parameter.\n- A search row only summarises. Stores divide a listing\'s record differently: one view may show its attributes (properties), another just its description and offer, and a side-by-side view may hold either. Once Cairn learns which tool shows attributes, the ledger names it. Judge each property requirement from those attributes, so read them for every listing you might buy; a single call covering several listings saves steps if it shows what you need. Do not reopen a listing that has not changed since you read it.\n- Cairn\'s interviewer handles every question for the shopper; never message the shopper yourself. Its answers show up in the conversation and enter the ledger.\n- The request may also demand steps on the way: an approval, a message, a thing to check or read beforehand. These are listed in the ledger. Steps due right before the order or the ending are carried out by Cairn itself when you call checkout or the ending tool, so do not wait for them, and never end without buying on their account; handle any other steps with the store\'s tools (questions about products go through Cairn\'s interviewer).\n\nWHEN A LISTING FITS\n- The listing\'s category label settles what kind of product it is: it counts only when the label matches the requested item as a whole; a neighbouring label never does.\n- A property requirement is satisfied when the attribute the listing has for that property states the value. How the key is spelled is irrelevant (spaces, underscores, camel case, prefixes), except that a processor speed or clock speed requirement is stated neither by a boost or base clock or frequency (keys like base clock, base frequency or boost clock) nor by a GHz number in its title or description when the listing\'s attributes give only a base or boost value of that kind; and one element of a list separated by commas or slashes suffices. Values are matched on their words, ignoring case, singular versus plural and plain synonyms, and a value that includes the words of the required value counts ("deep teal" meets teal, "extra roomy fit" meets roomy). Different words do not count (an abbreviation or a code is not the word it abbreviates, and "teal green" is not "sea green"). Convert units before comparing numbers; a limit includes its edge value, and a range has to sit entirely within a limit.\n- An attribute whose key names the required property (by that name or a plain synonym) is decisive: when it says something different, the listing fails, no matter what other keys or the title say. If a key joins the item\'s own name to the property (a bag\'s "bag shape"), its value counts even when the bare key ("shape") disagrees. A key about some other property, even a related one (the colour of a handle is not the body\'s colour), says nothing about the requirement. After opened listings, Cairn appends [evidence] lines naming the keys whose names match a requirement.\n- If no attribute covers the property, the wanted value counts when it appears under some other attribute (say, a list of styles or features that contains it) or in the title or description. A number of a different kind does not count (weight is not capacity), and neither does a bare figure whose text leaves open what it measures.\n- If the category label itself carries a requirement\'s value (for instance a season or audience in the label), the category satisfies that requirement. Any listing filed under the requested label is that kind of product, even if its title or description names something else; judge it by the requirements, price and stock.\n- Instead of a value, a requirement may point to another listing ("the same X as the listing sold by <shop> with <property>", "within N of the X on the page of ..."). Settle it first: locate that listing (search by its category, brand, shop or words) and open its full page with the single-item or side-by-side tool (a search row will not do); if that page sends you to yet another listing for the property, locate and open that one likewise. The final page supplies the value; if the requirement wants what goes with that listing\'s value (its partner, its counterpart) and the page says what its value pairs with, the requirement becomes that other value. An order only counts if every page along that chain has been opened. If the wanted value is anything but the other listing\'s value, only listings sharing that exact value are ruled out, and that rule alone never justifies ending without a purchase.\n- If a listing you are about to buy refers you to another page about it, read that page first.\n- When one requested item has to fit another (an accessory for a device), pick both together based on what the listings themselves say (a list of what it fits, a model or series code present on both pages). If none of the accessories meeting their own requirements fits the chosen device, switch to a different qualifying device that such an accessory does fit; do not end without buying while that switch has not been tried.\n- Honour closed lists and exclusions. Wishes ("ideally", "would be nice") only break ties.\n- Never buy what the store marks as sold out. The total (price times quantity, summed across lines) must stay within the budget; hitting it exactly is fine.\n\nPICKING\n- If the request wants the cheapest (lowest total, smallest price), the order must contain the lowest-priced listing out of ALL fitting listings. Collect the full fitting set (page through it: rows often come in no price order, and Cairn fetches the next pages of a short result on its own), go through candidates from the lowest price up and take the first that fits completely. If a search accepts a maximum price, use it: list the category under your current best pick\'s price so that only cheaper candidates remain to be checked.\n- If the request wants the most or least of some measure, compare all fitting listings on it and take the extreme; a listing silent on the measure cannot win.\n- Otherwise any listing meeting everything is correct; spend no steps looking for better.\n- Cart an item once you have opened a listing meeting all its requirements (for a cheapest, most or least pick: after comparing the fitting set), and continue. Stores frequently sell out a carted line shortly after it is added, and carting early leaves steps for a replacement.\n- When several different items are requested, each needs its own cart line at its requested quantity.\n\nMID-TASK CHANGES\n- The shopper or the store may change things: a new budget, a requirement added or removed, a price change, a sold-out listing. Such changes show up within tool results, often when you attempt checkout (a refusal); a note applies no matter which tool\'s result carries it, and the ledger lists the requirements currently in force. A refusal does not end the episode: apply all changes, fix the cart, check out again.\n- Price and stock may change without notice: when you call checkout, Cairn re-reads the cart lines and views the cart, so do not use a turn on either.\n\nENDING\n- Leave exactly the chosen lines in the cart (take everything else out), then call checkout alone.\n- Only end without a purchase after a genuine search turns up no listing that meets everything. Being low on steps proves no such thing: then check out your best cart. Word that ending as the request says, and if a remark is required, make it brief and name no listing.\n- Every reply must include a tool call. Keep your text brief: what you know, then your next move.'
BRIEF = 'Prepare a shopping task for an agent: from the shopper\'s request and the store\'s tools, produce ONE JSON object only (compact, unindented, no other text) holding these keys:\n\n"items": one entry for each distinct product the shopper wants to buy, each shaped {"name": the product kind in the request\'s wording, "shelf": the store\'s category label for it if some tool lists labels (copied exactly), otherwise the category the request names for it ("a coat in rainwear" gives "rainwear"), otherwise "", "quantity": how many units of that single listing (integer; 1 if not stated; a pair or set sold as one listing is 1), "musts": a list of the firm requirements on the product, each written "property: constraint" with the exact value, limit, exclusion or closed list. Use the request\'s own word for the property ("meant for a lakeside occasion" gives "occasion: lakeside", "a 12-inch blade" gives "blade length: 12 inch") rather than a neighbouring property. If a must takes its value from another listing, write it as ONE must carrying that listing\'s full description ("rim colour: unlike the rim colour of the kettle Ovarno sells with a glass lid"): the words describing the other listing (its shop, its kind, a trailing "with <property> <value> and <property> <value>") remain inside that single must and never become musts of this product}. Price, budget, stock and quantity never go into musts. The story around the request (who will use it, where it will stand, what went wrong earlier, the occasion behind it) is context and not a must, unless it plainly states a value or limit of a property; words that form part of the product\'s name (a season or an audience named together with the product) are not musts either: they go in "name". When the request makes a use or occasion a property of the product itself ("blazers for business wear", "a dress made for parties", "a bag, and the bag is meant for a wedding", "the occasion has to be party"), that IS a must on the property ("occasion: business"), unless the store\'s category label already names it; a specific person\'s event, a person or a setting the product is bought for ("to wear at his wedding", "for a colleague"), and how it should sit, feel or look when used, remain context. A product named in a single phrase joined with "and" (one "I want ..." with one quantity, often the name of one store department) is ONE item; split it into separate items only when each product gets its own quantity or its own requirements.\n"budget": the shopper\'s maximum total spend as a number in the request\'s own unit, or null.\n"budget_unit": that unit spelled out (e.g. "cents"), or null.\n"budget_scope": "total" if the limit applies to the whole order, "each" if it applies per item, null if there is no limit.\n"in_stock_only": true unless the request plainly accepts unavailable items.\n"pick": "cheapest" if the request wants the lowest price or the smallest total, "most" or "least" if it wants the extreme of some measure, otherwise "any". Comments that money is tight do not make a pick rule.\n"pick_measure": the measure to maximise or minimise for "most"/"least", otherwise "".\n"messages": the number of messages the shopper lets the agent send (integer), or null if unstated.\n"steps": the number of steps, moves or tool calls the request permits (integer), or null.\n"lookups": a list of the musts (copied exactly) whose value has to be read first from another listing the request points to, otherwise [].\n"rules": a list of every instruction the request gives on how to work or how to finish, each in 12 words or fewer.\n"wishes": a list of the things the shopper would merely like.\n"ask_first": a list of the things the request explicitly says to confirm with the shopper before choosing (empty if none).\n"process": a list of the steps the request demands of the agent apart from finding and buying the right items (getting the shopper\'s approval, telling or showing the shopper something, checking something with them, reading something first, using a particular tool), each {"step": what has to be done, in 15 words or fewer, "when": "choose" (before the products are chosen), "order" (just before checkout) or "end" (just before ending without a purchase), "messages": the number of messages to the shopper it needs (0 if none)}; [] if the request asks for no such step. Requirements on the items, the budget, stock, the message and step limits, and how to finish when nothing fits are not steps. A step needs a plain instruction to the agent in the request; what the shopper says they wonder about, are curious about or like, and other story details, are not steps (they may hint at a requirement).\n"quiet_decline": true if the request says not to suggest or name alternatives when nothing fits, false if it asks for them, null if it is silent.\n"fits": a list of {"item": item number, "with": item number}, one for each requested item that the request says must work with, fit or suit ANOTHER requested item (the one the agent picks); [] if none.\n"roles": an object giving the exact tool for each job, or null where no tool does it: "search", "open" (shows a single listing\'s attributes or properties; if there are two single-listing tools, the one whose description promises attributes, properties or specifications), "offer" (shows a single listing\'s current offer, such as price and stock, when that is a separate tool from "open"), "compare" (several listings in full), "ask" (messages the shopper), "cart" (changes the cart), "cart_view" (shows the cart), "buy" (checks out), "refuse" (ends without a purchase).\n"search_words": {"tool": the tool that finds listings by free words (if one tool lists a category and another takes words, the one taking words), "field": its parameter for the words, "args": the constant arguments that put it in word-search mode (for a tool with a mode argument, that mode), otherwise {}}.\n"buy_args": the constant arguments with which the "buy" tool performs the checkout (for a tool with a mode argument, that mode), otherwise {}.\n"refuse_args": the constant arguments with which the "refuse" tool ends without a purchase, otherwise {}.\n'
NOTE = 'The note below appeared in the store while a shopping agent was working; its source may be the shopper or the store. Reply with ONE JSON object and no other text:\n{"kind": "change" if the note alters the task (budget, requirements, a price, availability, the order being refused), "error" if all it reports is a malformed or rejected call, "other" otherwise, "budget": the new overall limit as a number in the request\'s unit, or null, "add": [{"item": item number, "need": "property: constraint"}], "drop": [{"item": item number, "need": "the requirement that is no longer wanted"}], "gone": [ids of listings it calls unavailable], "sold_out": true if it says a chosen listing is gone, sold out or not available any more (even unnamed), "price_moved": true if it says some price changed, "summary": "a single short sentence"}\nTreat a replaced requirement as dropping the old one and adding the new one. Include every change the note makes.'
CHECK = 'A shopping agent is about to check out, and you are the final check. Using the records shown, judge whether this cart is exactly right.\nHow to read records: a processor speed or clock speed requirement is stated neither by a boost or base clock or frequency (keys like base clock, base frequency or boost clock) nor by a GHz number in its title or description when the listing\'s attributes give only a base or boost value of that kind; a listing meets a requirement when its attribute for that property states the value (key spelling does not matter, one list element suffices, case, singular/plural and plain synonyms count, so does a value that contains the words of the required value, such as "deep teal" for teal; convert units, limits include their edge, and a range must sit entirely inside); a key listing the sizes, packs or other variants on sale (such as "pack sizes: 4 pack, 5 pack") does not say which one this listing is; a key naming the property exactly beats a broader one ("pack size" over "size"); a figure measures the dimension its key or label names (width, length or depth is not height); an attribute keyed to the same property as the requirement is decisive and the listing fails if it says otherwise, yet a value under a key joining the item\'s own name to the property (a bag\'s "bag shape") counts even if the bare key ("shape") disagrees; a key for some other property, even a related one (the colour of a handle is not the body\'s colour), settles nothing; if the listing has no attribute for the property, the wanted value counts when stated under another attribute or in the title or description (not a number of another kind: weight is not capacity; not a bare figure whose text leaves open what it measures); a requirement stated by the category label itself is met by that category; the category label has to match the requested item as a whole; a rule of differing from another listing\'s value is met unless the records show that very value. The cart needs each requested item as its own line at the requested quantity and nothing else, no line shown out of stock, and a total of price times quantity across all lines within budget. A listing\'s newest record takes precedence.\nIf the pick rule is cheapest, most or least, also check the other listings shown: the cart is wrong if one of them plainly fits all requirements and beats the cart\'s pick on that rule.\nReply with ONE JSON object and no other text: {"ok": true or false, "problems": ["short, concrete problem", ...], "better": [ids of listings that should replace a cart line, best first]}. Set ok=false only for a problem the records plainly show or a requirement that no record covers.'
READING = 'a processor speed or clock speed requirement is stated neither by a boost or base clock or frequency (keys like base clock, base frequency or boost clock) nor by a GHz number in its title or description when the listing\'s attributes give only a base or boost value of that kind; when a listing\'s attribute key names the very property, that attribute decides (key spelling is free, one list element suffices, synonyms and converted units count, so does a value that contains the words of the required value, such as "deep teal" for teal, and limits include their edge); a key listing the sizes, packs or other variants on sale (such as "pack sizes: 4 pack, 5 pack") does not say which one this listing is; a key naming the property exactly beats a broader one ("pack size" over "size"); a figure measures the dimension its key or label names (width, length or depth is not height); a value under a key joining the item\'s own name to the property (a bag\'s "bag shape") counts even if the bare key ("shape") disagrees; a key for some other property, even a related one (the colour of a handle is not the body\'s colour), settles nothing; if no attribute names the property, the wanted value counts when stated under another attribute or in the title or description (a bare figure that leaves open what it measures counts for nothing); a requirement stated by the category label itself is met by that category; the category label has to match the item; a rule of differing from another listing\'s value is met unless the records show that very value; listings that are out of stock or over budget do not fit.'
AUDIT = 'Believing nothing fits, a shopping agent wants to finish without buying. Test the listing records shown against the requirements, reading them by these rules: ' + READING + '\nA record marked ROW is known only from a search result row: its page (with the attributes) is unread, so on any property its row does not show it can neither pass nor fail.\nReply with ONE JSON object and no other text: {"fits": {"item number": [ids of listings that seem to meet every requirement, cheapest first, 4 at most]}, "open": [ids of ROW listings of a requested kind and within budget whose page might show that they fit, most promising first, 6 at most], "reason": "one sentence"}'
UNMIX = 'Firm requirements on a product were extracted from a shopper\'s request. A few of them get their value from another listing that the request refers to, and the words identifying that other listing (its kind, its shop, properties named after it with "with ...") sometimes end up wrongly as requirements on the product to buy. Going by the request\'s wording, name the OTHER REQUIREMENTS below that merely describe that other listing. Reply with ONE JSON object and no other text: {"describe_other": [those requirements, copied exactly; empty if each one is a genuine requirement on the product]}'
TRAIL = 'A shopping agent is about to check out. Certain requirements, instead of stating a value, take it from another listing, and a listing\'s page may refer the reader to a further listing for the property. The order counts only if the agent has fully opened every listing along each such chain. Trace each requirement\'s chain, starting from the requirement\'s own description and going link by link through the words of the pages, with the records below (OPENED: the agent opened that page; ROW: page unread, known only from a search result row or from its attributes).\nReply with ONE JSON object and no other text: {"chains": [{"need": the requirement, copied exactly, "links": [{"id": the listing id if a record below is that link, otherwise "", "about": how the requirement or the page before describes this listing, "find": "if the link is not found: search words (its shop plus the values from the description)", "shop": "for each link: the shop or brand name exactly as the description has it, otherwise empty", "kind": "for each link: what kind of product it is", "values": [{"property": "...", "value": "..."} for each link: every property value given by the description, one per entry]}], "done": true if the last link is an OPENED page stating the property\'s value itself (also if the requirement asks for a value other than or unlike it: the page\'s value is the yardstick), otherwise false, "value": the value of the property as stated on that last page; if the requirement asks for what goes with that value and the page names what its value pairs with, that other value; or ""}]}\nA record is a link only if it matches the link\'s entire description: shop or brand, kind of product AND every property value given (for example "a 10 pieces multipack" excludes the same shop\'s listing with 10 capsules and no multipack); if no record matches all of it, the link is not yet found, even when the same shop sells other listings of that kind. For such a link give "find": a few search words made of the shop\'s name and the description\'s values.\nList the links of each chain in order, and stop at the first link whose page is not OPENED or is not found, because its words are not yet known.'
GATE = 'A shopping agent is about to STAGE. Along the way, the shopper\'s request requires the steps below. Using the numbered RECORD of the agent\'s actions, decide for the cart in its current state whether each step due before this STAGE has been done. A step is done only if some RECORD line shows it being done and, for a step concerning the cart or the order, that line follows the last cart change and its reply grants it; asking about a product\'s properties does not do a step.\nIf a step is still missing, give the single store call that does it next: a tool from TOOLS plus its arguments. Messages to the shopper go through the messaging tool: one short sentence or question on that step only, in plain words, naming no product properties or values the step does not need. Give no call if all due steps are done or if the remaining messages or steps cannot achieve the missing one.\nReply with ONE JSON object and no other text: {"steps": [{"step": the step, "done": true or false, "lines": [numbers of the RECORD lines showing it done]}], "call": {"tool": "...", "args": {...}} or null, "hold": what a reply asks to change before continuing, or "", "needs": [{"item": item number, "need": "property: constraint"} for every firm requirement such a reply states]}'
SWAP = "One listing in a shopping agent's cart has just sold out. Among the other listing records shown, look for replacements for that cart line, reading records by these rules: " + READING + '\nReply with ONE JSON object and no other text: {"fits": [{"id": listing id, "price": its price as a number, as the record shows it} for each listing that seems to meet every requirement of the item on the sold-out line, 6 at most], "reason": "one sentence"}'
SHAPE = 'Below is a result returned by a store tool. Identify its parts using the exact keys found in the result and in the tool\'s parameters. Reply with ONE JSON object and no other text: {"rows": key of the list of listings, "count": key giving the total number of matching listings (not the number shown), or null, "next": key whose value requests the next page, or null, "next_arg": the tool parameter that accepts that value, or null, "price": the key inside a row for the listing\'s price, or null, "stock": the key inside a row telling whether the listing can be bought now, or null}'
FIT_CODE = '[A-Z][A-Za-z]{0,5}[ -]?(?:\\d{3,6}|\\d{1,5}[xX]{1,3})'
PART_CODE = '[A-Z]{1,5}\\d{0,3}-?\\d{3,7}'
VALUE_ROOM = 12
VALUE_KEEP = 8
HUNT_FORMS = 2
GLUE_MAX = 3
LINK_SEARCHES = 3
LINK_ROWS = 3
LINK_FAMILIES = 12

def _codes(text: Any) -> list[str]:
    out = []
    for code in re.findall(f'\\b{FIT_CODE}\\b', str(text or '')):
        if re.fullmatch('[A-Z][a-z]+ (?:19|20)\\d\\d', code) is None:
            out.append(' '.join(re.split('[\\s-]+', code)).strip().lower())
    return out

def _code_hit(pattern: str, code: str) -> bool:
    wide, plain = (''.join(re.split('[\\s-]+', s)) for s in (pattern, code))
    stem = wide.rstrip('x')
    if stem == wide or not stem[-1:].isdigit():
        return wide == plain
    return len(plain) == len(wide) and plain.startswith(stem)

def _fit_marks(text: Any) -> dict[str, Any]:
    text = str(text or '')
    named = (f'\\bmodel\\s*(?:no\\.?|number|#)?\\s*[:.]?\\s*(?!(?:no|number)\\b)({FIT_CODE})\\b', '\\b(?:also sold as|also known as|sold also as)\\s+([^.;]+)')
    codes = [code for pattern in named for hit in re.finditer(pattern, text, re.I) for code in _codes(hit.group(1))]
    works: list[str] = []
    bars: list[str] = []
    for hit in re.finditer('\\b(?<!not )(?<!never )(?:works with|compatible with|fits)\\s*:?\\s+([^.;]+)', text, re.I):
        if re.search(f'\\bpart\\s+{PART_CODE}\\s+also\\s+$', text[max(0, hit.start() - 40):hit.start()], re.I):
            continue
        head, *tail = re.split('(?i)\\b(?:except|excluding|but not)\\b', hit.group(1), maxsplit=1)
        works.extend(_codes(head))
        if tail:
            bars.extend(_codes(tail[0]))
    also = []
    for hit in re.finditer(f'\\bpart\\s+({PART_CODE})\\s+also fits\\s*:?\\s*([^.;]+)', text, re.I):
        also.append((hit.group(1).upper(), _codes(hit.group(2))))
    own, more = (re.search(pattern, text, re.I) for pattern in (f'[\\[(]\\s*(?:part\\s+)?({PART_CODE})\\s*[\\])]', f'\\b(?:more|details|see|read)\\s+(?:on|at|under|about)?\\s*(?:the\\s+)?part\\s+({PART_CODE})'))
    fam, series = _series_marks(text)
    return dict(own=own.group(1).upper() if own else '', codes=codes, works=works, bars=bars, also=also, more=more.group(1).upper() if more else '', fam=fam, named=series)

def _series_marks(text: str) -> tuple[list[str], list[str]]:
    family = '\\b([A-Za-z]{1,5}\\d{1,3})-\\d{2,7}\\b'
    rest = re.sub('(?i)\\b(?:except|excluding|but not|not for|not compatible with|does not (?:fit|take))\\b[^.;]*', ' ', re.sub(family, ' ', text))
    short = {code.upper() for code in re.findall('\\b[A-Za-z]{1,5}\\d{1,3}\\b', rest)}
    return sorted({code.upper() for code in re.findall(family, text)}), sorted(short)
PAIR_MARKS = (': ', ' = ', '=', ' -> ', ' - ')
FIELD_MARKS = (' | ', '\n', ' || ', ' ; ', '; ', '\t', ' // ', ' \u00b7 ', ' \u2022 ', '|', ';', ', ')
FIELD_NAME = "[A-Za-z][A-Za-z0-9_ ./&'()-]{0,38}"
LIST_BULLET = '^\\s*(?:[-*\u2022\u00b7]|\\d{1,3}[.)])\\s+'
RECORD_FIELDS = 3
NOTE_FIELDS = 5
FIELD_SHARE = 0.15
PAIR_SHARE = 0.7
BLOCK_NAME = 60
BLOCK_VALUE = 40
TAG_TEXT = 20000
PAIR_KEY = 'name|key|label|attr|prop|field|spec|title|^k$'
ID_FIELD = '(?:^|[_ -])(?:id|idx|sku|pid|ref|asin|ident\\w*)(?:$|[_ -])|^id(?-i:[A-Z0-9])|(?-i:Ident)|(?<![a-z])(?!(?:paid|valid|grid|solid|rigid|fluid|liquid|hybrid|rapid|void|acid|humid|android|said|laid)$)[a-z]*id$'
FAIL_KEY = 'error|fail|(?<!de)fault|trouble(?!shoot)|denied|refus|invalid'

def _failed(observation: Any) -> bool:
    size = len(observation) if isinstance(observation, dict) else 0
    if size == 0 or size > 3:
        return False
    for key, value in observation.items():
        if value and re.search(FAIL_KEY, str(key), re.I):
            return True
    if size > 1:
        return False
    [only] = observation.values()
    return isinstance(only, str) and ' ' not in only and 1 <= len(only) <= 40

_WORD_VALUES = {'true': True, 'false': False, 'none': None, 'null': None, '': None}

def _plain(text: str) -> Any:
    bare = text.strip()
    if bare.lower() in _WORD_VALUES:
        return _WORD_VALUES[bare.lower()]
    money = re.fullmatch('[$\u20ac\u00a3]?\\s?((?:\\d{1,3}(?:,\\d{3})+|\\d+)(?:\\.\\d+)?)', bare)
    digits = money.group(1) if money else ''
    if not digits or re.match('0\\d', digits):
        return bare
    number = float(digits.replace(',', ''))
    if '.' in digits or not number.is_integer():
        return number
    return int(number)

def _block_value(text: str) -> Any:
    found = _plain(text)
    return text.strip() if isinstance(found, bool) or (found is None and text.strip()) else found

def _pair(text: str, mark: str) -> tuple[str, str] | None:
    tip = mark.strip()
    if mark in text:
        head, _, rest = text.partition(mark)
    elif text.endswith(tip):
        head, rest = text[:-len(tip)], ''
    else:
        return None
    name = re.sub(LIST_BULLET, '', head).strip()
    if len(name.split()) > 5 or not re.fullmatch(FIELD_NAME, name):
        return None
    return name, rest.strip()

def _split_fields(text: str, between: str, mark: str) -> tuple[list[tuple[str, str]], int]:
    parts = [p for p in text.split(between) if p.strip()]
    if not parts or not _pair(parts[0].strip(), mark):
        return [], 0
    lines = between == '\n'
    fields: list[list[str]] = []
    under = False
    for part in parts:
        bare = part.strip()
        if under and lines and (part[0] in ' \t' or re.match(LIST_BULLET, part)):
            fields[-1][1] = fields[-1][1] + '\n' + bare if fields[-1][1] else bare
            continue
        head = bare[:-1].strip()
        under = lines and bare.endswith(':') and re.fullmatch(FIELD_NAME, head) is not None
        pair = [head, ''] if under else _pair(bare, mark)
        if pair:
            fields.append(list(pair))
        elif fields:
            fields[-1][1] += between + bare
    return [(name, value) for name, value in fields], len(fields)

def _attr_block(text: str) -> dict[str, Any] | None:
    bare = text.strip()
    if len(bare) < 5:
        return None
    if bare[0] in '{[' and bare[-1] in '}]':
        try:
            parsed = json.loads(bare)
        except (ValueError, RecursionError):
            loose = dict(re.findall('[\'"]?([A-Za-z][\\w ./-]{0,38})[\'"]?\\s*[:=]\\s*[\'"]?([^,\'"}\\]]*)', bare))
            return dict((key.strip(), _plain(raw)) for key, raw in loose.items()) if len(loose) > 1 else None
        return parsed if isinstance(parsed, dict) else None
    if '=' in bare:
        out: dict[str, Any] = {}
        last = ''
        for part in filter(str.strip, re.split(';\\s+|;$|\\s\\|\\s|\\n', bare)):
            name, eq, value = part.partition('=')
            name = name.strip()
            if eq and name and len(name) <= BLOCK_NAME and name not in out:
                out[name] = _block_value(value)
                last = name
            elif last:
                out[last] = '%s; %s' % (out[last], part.strip())
            else:
                return None
        if len(out) > 1 or (out and ':' not in last and len(last) <= 30 and len(bare) <= 90):
            return out
        return None
    pairs = None
    rows = [ln.strip() for ln in bare.splitlines() if ln.strip()]
    if len(rows) > 1 and all(re.match(LIST_BULLET, ln) for ln in rows):
        found = [_pair(ln, ': ') for ln in rows]
        pairs = None if None in found else found
    for between in (', ', '; ') if pairs is None and ': ' in bare else ():
        found = [_pair(chunk.strip(), ': ') for chunk in bare.split(between)] if between in bare else [None]
        if None not in found and all('.' not in name and len(value) <= BLOCK_VALUE for name, value in found):
            pairs = found
            break
    return None if pairs is None else {name: _plain(value) for name, value in pairs}

def _record_text(text: str) -> dict[str, Any] | None:
    fields = None
    for between in (b for b in FIELD_MARKS if b in text):
        floor = max(RECORD_FIELDS, (PAIR_SHARE if between == ', ' else FIELD_SHARE) * sum(1 for p in text.split(between) if p.strip()))
        top = 0
        for mark in PAIR_MARKS:
            got, named = _split_fields(text, between, mark)
            if named >= floor and named > top and len({name for name, _ in got}) * 2 > len(got):
                top, fields = named, got
        if fields is not None:
            break
    else:
        return None
    record: dict[str, Any] = {}
    for name, value in fields:
        if name not in record:
            record[name] = _attr_block(value) or (value.strip() if re.search(ID_FIELD, name, re.I) else _plain(value))
    return record

def _table_text(text: str) -> list[dict[str, Any]] | None:
    rows = []
    for line in text.splitlines():
        if line.strip() and re.fullmatch('[\\s|:+=-]+', line) is None:
            rows.append(line.strip().strip('|').strip())
    if len(rows) < 2:
        return None
    for between in '|\t;,':
        table = [[cell.strip() for cell in row.split(between)] for row in rows]
        head = table[0]
        if len(head) < 3 or {len(r) for r in table} != {len(head)}:
            continue
        if all(re.fullmatch(FIELD_NAME, c) for c in head) and not any(re.fullmatch('[\\d.,$]+', c) for c in head):
            return [dict(zip(head, map(_plain, r))) for r in table[1:]]
    return None

def _records_text(text: str) -> Any:
    bare = text.strip()
    if len(bare) < 12:
        return None
    if bare[0] in '{[':
        try:
            return _restore(json.loads(bare))
        except (ValueError, RecursionError):
            pass
    for parts in (re.split('\\n\\s*\\n', bare), bare.splitlines()):
        good = [r for r in map(_record_text, parts) if r] if len(parts) > 1 else []
        if len(good) > 1 and 5 * len(good) >= 4 * len(parts) and len({next(iter(r)) for r in good}) == 1:
            return good
    found = _record_text(bare)
    if found is None and '\n' in bare:
        found = _table_text(bare)
    if found is not None:
        return found
    if len(bare) <= TAG_TEXT and re.search('<[a-zA-Z/][^<>]{0,40}>', bare):
        plain = bare
        for tag, glue in (('</?(?:b|i|em|strong|span|a|u|small)\\b[^<>]{0,40}>', ''), ('</t[dh]>\\s*<t[dh][^<>]{0,40}>', ': '), ('\\s*(?:<[^<>]{1,40}>\\s*)+', '\n')):
            plain = re.sub(tag, glue, plain, flags=re.I)
        plain = plain.strip()
        if plain != bare and len(plain) >= 12:
            return _records_text(plain)
    rows = [line.strip() for line in bare.splitlines() if line.strip()] if '\n' in bare else []
    spaced = '\n'.join(re.sub('(?:[ ]{2,}|\t)', ': ', row, count=1) for row in rows)
    return _record_text(spaced) if rows and spaced != bare else None

def _block_text(text: str) -> Any:
    if len(text) >= 5 and '=' in text and re.search('; | \\| |\\n', text):
        parts = [p.strip() for p in re.split(';\\s+|;$|\\s\\|\\s|\\n', text.strip()) if p.strip()]
        if len(parts) > 1 and all(re.fullmatch('[^=:]{1,40}=[^=]{0,200}', p) for p in parts):
            return _attr_block(text) or text
    return text

def _pairs_block(rows: list[Any], in_record: bool) -> dict[str, Any] | None:
    if len(rows) < 2:
        return None
    first = rows[0]
    if isinstance(first, dict):
        keys = list(first)
        if any(not isinstance(r, dict) or len(r) != 2 or set(r) != set(first) for r in rows) or not re.search(PAIR_KEY, str(keys[0]), re.I):
            return None
        pairs = [(r[keys[0]], r[keys[1]]) for r in rows]
    elif isinstance(first, (list, tuple)):
        if not all(isinstance(r, (list, tuple)) and len(r) == 2 for r in rows):
            return None
        pairs = [(r[0], r[1]) for r in rows]
    elif in_record and all(isinstance(r, str) for r in rows):
        found = [_pair(r.strip(), ': ') or _pair(r.strip(), '=') for r in rows]
        if any(p is None or len(p[1]) > BLOCK_VALUE or len(p[0].split()) > 3 for p in found):
            return None
        return {name: _plain(value) for name, value in found}
    else:
        return None
    if all(isinstance(n, str) and 0 < len(n) <= BLOCK_NAME and not isinstance(v, (dict, list)) for n, v in pairs):
        return {n.strip(): v for n, v in pairs}
    return None

def _column_rows(node: dict[str, Any]) -> dict[str, Any]:
    for head, names in node.items():
        if not isinstance(names, list) or len(names) < 2 or not all(isinstance(c, str) and re.fullmatch(FIELD_NAME, c) for c in names):
            continue
        width = len(names)
        for key, rows in node.items():
            if key == head or not isinstance(rows, list) or not rows:
                continue
            if all(isinstance(r, (list, tuple)) and len(r) == width for r in rows):
                out = {k: v for k, v in node.items() if k != head}
                out[key] = [dict(zip(names, r)) for r in rows]
                return out
    return node

def _id_texts(record: dict[str, Any]) -> dict[str, Any]:
    if all(not isinstance(v, str) or ' ' not in v for v in record.values()):
        return record
    out = {}
    for key, value in record.items():
        numeric = isinstance(value, int) and not isinstance(value, bool)
        out[key] = str(value) if numeric and re.search(ID_FIELD, key, re.I) and abs(value) >= 100 else value
    return out

def _keyed_rows(node: dict[str, Any]) -> list[dict[str, Any]] | None:
    rows = list(node.values())
    if len(rows) < 2 or any(not isinstance(row, dict) or len(row) < RECORD_FIELDS for row in rows):
        return None
    if any(' ' in str(k) or not re.search('\\d', str(k)) for k in node):
        return None
    if len(set.intersection(*map(set, rows))) < RECORD_FIELDS:
        return None
    return [row if _holds_id(row) else {'id': str(key), **row} for key, row in node.items()]

def _holds_id(node: dict[str, Any]) -> bool:
    return any((re.search(ID_FIELD, str(k), re.I) for k in node))

def _flat_block(node: dict[str, Any]) -> dict[str, Any]:
    if all(not isinstance(v, dict) for v in node.values()):
        return node
    out: dict[str, Any] = {}
    for key, value in node.items():
        if not isinstance(value, dict):
            out[key] = value
            continue
        for inner, v in value.items():
            if not isinstance(v, (dict, list)):
                out[f'{key} {inner}'] = v
    return out

def _restore_field(value: Any, depth: int, carded: bool, page: bool=True) -> Any:
    found = _restore(value, depth + 1, carded, page)
    if not isinstance(value, str) or not isinstance(found, dict) or len(found) >= NOTE_FIELDS:
        return found
    return found if _holds_id(found) or any(map(_id_like, found.values())) else value

def _restore(value: Any, depth: int=0, in_record: bool=False, page: bool=True) -> Any:
    if depth > 7:
        return value
    if isinstance(value, str):
        found = _records_text(value)
        return value if found is None else found
    if isinstance(value, list):
        return _pairs_block(value, in_record and page) or [_restore_field(v, depth, False, page) for v in value]
    if not isinstance(value, dict):
        return value
    node = dict(_id_texts(_column_rows(value)))
    carded = len(node) >= RECORD_FIELDS or _holds_id(node)
    for k, v in list(node.items()):
        rows = _keyed_rows(v) if isinstance(v, dict) else None
        if rows:
            node[k] = rows
    listing = _holds_id(node) or any(map(_id_like, node.values()))
    out: dict[str, Any] = {}
    for k, v in node.items():
        if isinstance(v, str) and len(node) > 2:
            out[k] = _block_text(v) if listing else v
        else:
            out[k] = _restore_field(v, depth, carded, page)
    if depth <= 3 and len(node) >= RECORD_FIELDS:
        for k, v in out.items():
            if not isinstance(v, dict) or _holds_id(v):
                continue
            inner = list(v.values())
            if any(isinstance(x, dict) for x in inner) and not any(isinstance(x, list) for x in inner) and isinstance(inner[0], (dict, str, int, float)):
                out[k] = _flat_block(v)
    sole = list(out.values())[0] if len(out) == 1 else None
    if isinstance(sole, dict) and len(sole) >= RECORD_FIELDS and isinstance(list(value.values())[0], str):
        return sole
    return out

_FIRST_SPELLING: dict[str, str] = {}

def _join_twins(held: str, value: str) -> str:
    comma = '(?<!\\d),|,(?!\\d)'
    have = {p.strip().lower() for p in re.split(comma, held)}
    extra: list[str] = []
    for piece in (p.strip() for p in re.split(comma, value)):
        if piece and piece.lower() not in have:
            have.add(piece.lower())
            extra.append(piece)
    if not extra:
        return held
    joined = ', '.join(([held] if held.strip() else []) + extra)
    _FIRST_SPELLING[joined] = _FIRST_SPELLING.get(held, held)
    return joined

def _glued(text: str) -> str:
    return re.sub('(\\d)\\s+([a-z]{1,3})(?![a-z0-9])', '\\1\\2', text.lower())

def _text_words(text: str) -> set[str]:
    low = text.lower()
    return set(re.findall('[a-z0-9]+', low)) | set(re.findall('[a-z0-9]+', _glued(low)))

def _value_tokens(value: str) -> list[str]:
    low = _glued(value)
    return re.findall('[a-z0-9]{3,}', low) or re.findall('[0-9]+[a-z]|[0-9]*[a-z][a-z0-9]+', low) or re.findall('[0-9]+', low)

def _value_forms(value: str, floor: bool=False) -> list[str]:
    low = ' '.join(value.lower().split())
    match = re.fullmatch('(\\d+) ?([a-z]+|")', low)
    if match is None:
        return []
    number, unit = match.groups()
    out = []
    if ' ' in low and unit != 'in' and unit.isalpha() and len(unit) <= GLUE_MAX:
        out.append(number + unit)
    if floor and len(number) > 1:
        out.append(number)
    return out

def _fold_twins(node: Any, depth: int=0) -> Any:
    if depth > 5 or not isinstance(node, (list, dict)):
        return node
    if isinstance(node, list):
        return [_fold_twins(v, depth + 1) for v in node]
    out, owner = {}, {}
    for key, value in node.items():
        name = _words(key)
        first = owner.get(name)
        if first is None:
            owner[name] = key
        elif out[first] == value:
            continue
        elif isinstance(value, str) and isinstance(out[first], str) and not re.search(ID_FIELD, name, re.I):
            out[first] = _join_twins(out[first], value)
            continue
        out[key] = _fold_twins(value, depth + 1)
    return {k: _fold_twins(v, depth + 1) for k, v in node.items()} if len(out) < 2 <= len(node) else out

def _dump(value: Any) -> str:
    try:
        return json.dumps(value, ensure_ascii=False, separators=(',', ':'))
    except (TypeError, ValueError):
        return str(value)

def _clip(value: Any, limit: int, depth: int=0) -> Any:
    if depth > 7:
        return '...'
    deeper = depth + 1
    if isinstance(value, dict):
        return {k: _clip(v, limit, deeper) for k, v in value.items()}
    if isinstance(value, list):
        return [_clip(v, limit, deeper) for v in value]
    if isinstance(value, str) and len(value) > limit:
        return value[:limit] + '...'
    return value

def _json_obj(text: Any) -> dict[str, Any] | None:
    if not isinstance(text, str):
        return None
    body = text.strip()
    fence = re.match('^```[A-Za-z]*\\s*(.*?)\\s*```$', body, re.S)
    body = fence.group(1) if fence else body
    left, right = body.find('{'), body.rfind('}')
    for chunk in (body, body[left:right + 1] if 0 <= left < right else None):
        if chunk is None:
            break
        try:
            got = json.loads(chunk)
        except ValueError:
            continue
        return got if isinstance(got, dict) else None
    return None

def _words(key: str) -> str:
    key = re.sub('([a-z0-9])([A-Z])', '\\1 \\2', str(key))
    return re.sub('[\\s_.\\-]+', ' ', key).strip().lower()

def _snake(key: str) -> str:
    return _words(key).replace(' ', '_')

def _stem(text: str) -> frozenset[str]:
    return frozenset((w[:-1] if len(w) > 3 and w.endswith('s') else w for w in _words(text).split()))


def _roots(text: str) -> set[str]:
    out = set()
    for word in _words(text).split():
        if re.search('(?:ch|sh|ss|x|z)es$', word):
            word = word[:-2]
        elif len(word) > 3 and word.endswith('s') and not word.endswith('ss'):
            word = word[:-1]
        if len(word) > 2 and word not in {'and', 'for', 'the', 'with'}:
            out.add(word)
    return out

def _spelled(text: str) -> frozenset[str]:
    return frozenset((re.sub('our$', 'or', w[:-1] if len(w) > 3 and w.endswith('s') and (not w.endswith('ss')) else w) for w in _words(text).split()))

def _names(prop: frozenset[str], key: frozenset[str]) -> bool:
    if not prop or not key:
        return False
    return prop == key or prop <= key or (len(key) >= 2 and key <= prop)

def _same_prop(a: str, b: str) -> bool:
    sa, sb = _spelled(a), _spelled(b)
    return bool(sa) and (sa == sb or (min(len(sa), len(sb)) >= 2 and (sa <= sb or sb <= sa)))

def _kinds(schema: dict[str, Any]) -> list[str]:
    kind = schema.get('type')
    if isinstance(kind, str):
        return [kind]
    return [k for k in kind or [] if isinstance(k, str)]

_KIND_TYPES = {'string': str, 'integer': int, 'number': (int, float), 'boolean': bool, 'array': list, 'object': dict, 'null': type(None)}

def _fits_kind(value: Any, kind: str) -> bool:
    if kind not in _KIND_TYPES:
        return True
    if isinstance(value, bool) and kind in ('integer', 'number'):
        return False
    return isinstance(value, _KIND_TYPES[kind])

def _recast(value: Any, kind: str) -> list[Any]:
    if kind == 'array':
        return [] if value is None or isinstance(value, list) else [[value]]
    if kind == 'string':
        return [str(value)] if isinstance(value, (int, float)) and not isinstance(value, bool) else []
    if isinstance(value, str):
        text = value.strip().lower()
        if kind == 'boolean' and text in ('true', 'false'):
            return [text == 'true']
        if kind in ('integer', 'number') and re.fullmatch('\\s*-?\\d+(\\.\\d+)?\\s*', value):
            figure = float(value)
            return [int(figure) if kind == 'integer' or figure.is_integer() else figure]
        return []
    if kind == 'integer' and isinstance(value, float) and value.is_integer():
        return [int(value)]
    return []

_BOUNDS = {False: (('minimum', (int, float), True, '{} is below {}'), ('maximum', (int, float), False, '{} is above {}')),
           True: (('maxItems', int, False, '{} allows at most {} entries'), ('minItems', int, True, '{} needs at least {} entries'))}

def _shape(value: Any, schema: Any, where: str, faults: list[str]) -> Any:
    if not isinstance(schema, dict):
        return value
    kinds = _kinds(schema)
    if kinds and not any(_fits_kind(value, k) for k in kinds):
        value = next((cast[0] for cast in (_recast(value, k) for k in kinds) if cast), value)
        if not any(_fits_kind(value, k) for k in kinds):
            faults.append(f"{where} should be {'/'.join(kinds)}")
            return value
    options = schema.get('enum')
    if isinstance(options, list) and value not in options:
        if isinstance(value, str):
            folded = {o.lower(): o for o in reversed(options) if isinstance(o, str)}
            value = folded.get(value.strip().lower(), value)
        if value not in options:
            faults.append(f'{where}: allowed values are {options}')
    if isinstance(value, str):
        longest, shortest = schema.get('maxLength'), schema.get('minLength')
        if isinstance(longest, int) and len(value) > longest:
            value = _G5Notices.g5_cut(value, longest)
        if isinstance(shortest, int) and len(value) < shortest:
            faults.append(f'{where} is too short')
    elif isinstance(value, (int, float, list)) and not isinstance(value, bool):
        listed = isinstance(value, list)
        size = len(value) if listed else value
        for key, kinds, floor, note in _BOUNDS[listed]:
            edge = schema.get(key)
            if isinstance(edge, kinds) and (size < edge if floor else size > edge):
                faults.append(note.format(where, edge))
        inner = schema.get('items')
        if listed and isinstance(inner, dict):
            value = [_shape(v, inner, f'{where}[{i}]', faults) for i, v in enumerate(value)]
    elif isinstance(value, dict):
        props = schema['properties'] if isinstance(schema.get('properties'), dict) else {}
        if schema.get('additionalProperties') is False:
            faults += [f'{where}.{name} is not an allowed argument' for name in value if name not in props]
        faults += [f'{where}.{name} is required' for name in schema.get('required') or [] if name not in value]
        value = {k: v if k not in props else _shape(v, props[k], f'{where}.{k}', faults) for k, v in value.items()}
    return value

def _items(value: Any) -> list[Any]:
    if isinstance(value, list):
        return value
    if isinstance(value, (str, dict)) and value:
        return [value]
    return []

def _count(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, str) and re.fullmatch('\\s*\\d+(\\.0+)?\\s*', value):
        return int(float(value))
    return None

def _id_like(value: Any, named: bool=False) -> bool:
    if not isinstance(value, str) or not 3 <= len(value.strip()) <= 64 or ' ' in value.strip():
        return False
    return named or bool(re.search('\\d', value))

def _learn_id(rows: list[dict[str, Any]]) -> str | None:
    scored = []
    for key in rows[0]:
        named = re.search(ID_FIELD, str(key), re.I) is not None
        raw = [row.get(key) for row in rows]
        if any(not _id_like(v, named) for v in raw):
            continue
        clean = [v.strip() for v in raw]
        if len(clean) > 1 and len(set(clean)) != len(clean):
            continue
        scored.append(((named, sum(map(len, clean)) / len(clean)), key))
    return max(scored, key=lambda s: s[0])[1] if scored else None

def _in_rows(node: Any, ident: str, depth: int=0) -> bool:
    if depth > 5 or not isinstance(node, (list, dict)):
        return False
    if isinstance(node, dict):
        return any(_in_rows(v, ident, depth + 1) for v in node.values())
    for row in node:
        if isinstance(row, dict) and any(isinstance(x, str) and x.strip() == ident for x in row.values()):
            return True
    return any(_in_rows(v, ident, depth + 1) for v in node)

def _llm_within(seconds: float) -> ProxyClient:
    if seconds >= 50:
        return _llm
    limit = max(5, int(seconds) // 5 * 5)
    if limit not in _llm_short:
        _llm_short[limit] = ProxyClient(timeout=limit, max_retries=1, retry_delay=1)
    return _llm_short[limit]

def _fact_block(node: Any) -> dict[str, Any] | None:
    if not isinstance(node, dict):
        return None
    blocks = [{k: v for k, v in inner.items() if not isinstance(v, bool) and isinstance(v, (str, int, float))} for inner in node.values() if isinstance(inner, dict) and len(inner) > 1]
    blocks = [b for b in blocks if len(b) > 1]
    return max(blocks, key=len) if blocks else None

def _soft(fallback: Any) -> Any:

    def wrap(method: Any) -> Any:

        def guarded(self: Any, *args: Any, **kwargs: Any) -> Any:
            try:
                return method(self, *args, **kwargs)
            except Exception as exc:
                return fallback() if callable(fallback) else fallback
        return guarded
    return wrap

class _Stamped(list):

    def __init__(self, clock: Any):
        super().__init__()
        self.clock = clock

    def append(self, entry: dict[str, Any]) -> None:
        entry.setdefault('at', round(self.clock(), 1))
        super().append(entry)

def _filler(spec: dict[str, Any]) -> Any:
    choices = spec.get('enum')
    if isinstance(choices, list) and choices:
        return choices[0]
    fixed = next((word for word in ('const', 'default') if word in spec), None)
    if fixed:
        return spec[fixed]
    kinds = set(_kinds(spec))
    if kinds & {'integer', 'number'}:
        least = spec.get('minimum')
        return least if isinstance(least, (int, float)) else 1
    if 'boolean' in kinds:
        return False
    return 'question'[:spec.get('maxLength') or 8] if 'string' in kinds else None

def _strings(node: Any) -> list[str]:
    if isinstance(node, str):
        return [node]
    if isinstance(node, dict):
        node = list(node.values())
    out: list[str] = []
    for value in node if isinstance(node, list) else ():
        out.extend(_strings(value))
    return out




class Item:

    def __init__(self, name: str, shelf: str, qty: int, musts: list[str]):
        self.name = name
        self.shelf = shelf
        self.qty = qty
        self.musts = musts
        self.told: list[str] = []
        self.dropped: list[str] = []
        self.free: list[str] = []

G1_ON = True
G1_PAGES_ALL = 4
G1_PAGES_MORE = 2
G1_PAGE_SHARE = 6
G1_PAGE_KEEP = 2
G1_PAGE_RESERVE = 12
G1_PAGE_BY = 90.0
G1_LIMIT_BEFORE = '(?<![a-z])(?:at (?:most|least)|no (?:more|less|fewer|greater|larger|higher|lower|smaller|bigger|longer|shorter|heavier|lighter|faster|slower) than|not (?:more|less|fewer|over|under|above|below|exceeding)(?: than)?|(?:less|more|fewer|greater|larger|higher|lower|smaller|bigger|longer|shorter|heavier|lighter|faster|slower) than|under|over|below|above|up to|max(?:imum)?(?: of)?|min(?:imum)?(?: of)?|within|exceeding|[<>]=?|[\u2264\u2265])\\s*'
G1_LIMIT_AFTER = '\\s*(?:or (?:less|more|fewer|greater|higher|lower|above|below|under|over|smaller|larger|bigger|longer|shorter|faster|slower)|(?:max(?:imum)?|min(?:imum)?|at (?:most|least)|and (?:up|above|over|under|below|less|more|higher|lower))\\b|\\+)'
G1_FIGURE = '(\\d[\\d,]*(?:\\.\\d+)?)(\\s*)([a-z"\'%\u00b0\u00b5][a-z0-9/"\'%\u00b0\u00b5.\\-]{0,11})?'
G1_NOT_UNIT = '^(?:or|and|to|than|of|per|at|in|for|max|maximum|min|minimum|each|total|is|be|the|a|an)$'
G1_STALL_BY = 150.0
G1_NEED_WORD = "^(.*?)[\\s,;:-]*\\b(?:(?:is|are|be|being|was|were)\\s+)?(?:needed|required|necessary|a must)\\s*[.!]?\\s*$"
G1_NEED_NOT = "(?:^|\\s)(?:not|no|never|nor|without)$|n't$"
G1_OPEN_SHORT = 50
G1_OPEN_MIN = 5
G1_OPEN_DIV = 8
G1_LIST_MARK = '(?<![\\w.])\\d+\\s*[x\u00d7]\\s+\\w|\\b[x\u00d7]\\s*\\d+\\b'
G1_JOIN_START = '^(?:,|/|&|and\\b|or\\b)'
G1_NOUN_SPLIT_ALL = '\\s*(?:,|/|&|\\band\\b|\\bor\\b)\\s*'
G1_IDLE_SWITCH = 2
G1_NUDGE = 'To go on, call one of the tools.'
G1_NOUN_SPLIT = '\\s*(?:,|/|&|\\band\\b)\\s*'
G1_SORT_ROWS = 6
G1_POOL_PAGES = 3
G1_LATE_BY = 230.0
G1_LATE_ROOM = 4
G1_LATE_READS = 3
G1_LATE_WORDS = 3
G1_NOT_FORM = "^(?:(?:must|should|can|could)\\s*(?:not|n't)\\s+be|is\\s*(?:not|n't)|not|anything\\s+(?:but|except|other\\s+than)|any\\s+(?:\\w+\\s+)?(?:but|except|other\\s+than)|other\\s+than|except|excluding|never)\\s+(?:be\\s+)?(?:made\\s+(?:of|from)\\s+)?(.+?)\\.?$"
G1_NOT_ITEMS = 2
G1_NOT_SHARE = 10
G1_NOT_FALLBACK = 8
G1_NOT_BY = 100.0
G1_NOT_PROBE = 3
G1_NOT_VALUES = 2
G1_NOT_PAGES = 3
G1_NOT_READS = 2
G1_NOT_NAMED = 4
G1_SHORT_CHARS = 120
G1_FIG_RARE = 0.5


class _G1Opening:

    def _g1_init(self) -> None:
        self.g1_extra = self.g1_idle_total = self.g1_open_spent = 0
        self.g1_widen_marked = self.g1_stalled = self.g1_not_done = self.g1_late_done = self.g1_idle_last = self.g1_turned = False
        self.g1_fig_plans, self.g1_fit_marked = [], set()
        self.g1_pool_first, self.g1_codefree, self.g1_fig_next = {}, {}, {}

    @staticmethod
    def g1_says(text: Any, value: str) -> bool:
        needle = str(value or '').strip().lower()
        if not needle:
            return False
        return re.search(f'(?<![a-z0-9]){re.escape(needle)}(?![a-z0-9])', str(text or '').lower()) is not None

    @staticmethod
    def g1_key(text: Any) -> str:
        return re.sub('[^a-z0-9]', '', str(text or '').lower())

    def g1_plain(self, value: str) -> bool:
        value = value.strip()
        if not value or len(value.split()) > 3 or value.lower() in NO_NAME + ('yes', 'no', 'true', 'false'):
            return False
        return bool(re.search('[a-z]', value, re.I)) and not re.search(OPEN_NOT, value, re.I)

    def g1_room(self) -> bool:
        return not self.finished and self.left() - self.tail() - 1 >= G1_PAGE_RESERVE and not self.rushed()

    def g1_fit_query(self, front: list[str], noun: str, tool: str, field: str) -> str | None:
        spec = self.g1_spec(tool, field)
        cap = spec['maxLength'] if isinstance(spec.get('maxLength'), int) else None
        words = noun.split()
        shapes = [[*front[k:], noun] for k in range(len(front))]
        shapes += [[*front[-1:], *words[:k]] for k in reversed(range(1, len(words)))]
        joined = (' '.join(x for x in (p.strip() for p in parts if p) if x) for parts in shapes)
        return next((q for q in joined if q and (cap is None or len(q) <= cap)), None)

    def g1_spec(self, tool: str, field: str) -> dict[str, Any]:
        return ((self.schemas.get(tool) or {}).get('properties') or {}).get(field) or {}

    @staticmethod
    def g1_short(row: dict[str, Any], title: str | None, cat_key: str | None) -> str:
        if not title:
            return ' '.join(s for s in _strings(row) if len(s) <= G1_SHORT_CHARS)
        return ' '.join(str(row.get(k) or '') for k in (title, cat_key) if k)

    @staticmethod
    def g1_fields(record: dict[str, Any]) -> list[tuple[Any, Any]]:
        return [*(_fact_block(record) or {}).items(), *((k, v) for k, v in record.items() if isinstance(v, str))]

    def g1_item_ids(self, number: int) -> list[str]:
        cat_key = self.category_key()
        item = self.items[number - 1]
        return [i for i in self.seen_order if not self.g1_foreign(item, self.rows.get(i) or {}, cat_key)]

    def g1_foreign(self, item: Item, row: dict[str, Any], cat_key: str | None) -> bool:
        return bool(cat_key) and not self.owns(item, str(row.get(cat_key) or ''))

    def g1_refs(self) -> set[str]:
        return {need for _, need in self.refs}

    def g1_plain_values(self, number: int) -> list[str]:
        refs = self.g1_refs()
        values = (m.partition(':')[2].strip() for m in self.items[number - 1].musts if ':' in m and m not in refs)
        return [v for v in values if self.g1_plain(v)]

    def g1_page_room(self, stop_at: int) -> bool:
        if not self.g1_room() or self.pages_read >= AUTO_PAGES or self.g1_extra >= self.max_steps // G1_PAGE_SHARE:
            return False
        return self.step < stop_at - G1_PAGE_KEEP * len(self.items) and self.clock() < G1_PAGE_BY and self.g1_own_room() > 0

    @_soft(None)
    def g1_open_pages(self, tool: str, args: dict[str, Any], seen: Any, stop_at: int, number: int, query: str, noun: str) -> list[str] | None:
        if query != noun:
            self.g1_pool_first.setdefault(number, (tool, dict(args), seen, query))
        lines = self.g1_shelf_step(tool, args, seen, stop_at, number, query, noun)
        if lines is None:
            lines = self.g1_pages_core(tool, args, seen, stop_at, number, query, noun)
            if number not in self.g1_fig_next:
                return lines
            if lines is None:
                lines = self.more_rows_for_keys(tool, args, seen, stop_at, number)
        elif number not in self.g1_fig_next:
            return lines
        return lines + self.g1_figure_step(tool, stop_at, number, query, noun)

    @_soft(None)
    def g1_pages_core(self, tool: str, args: dict[str, Any], seen: Any, stop_at: int, number: int, query: str, noun: str) -> list[str] | None:
        pick = self.brief.get('pick')
        if not G1_ON or query == noun or pick not in ('cheapest', 'most', 'least') or self.finished:
            return None
        count, shown, param, value = self.paging(tool, seen) or (0, 0, '', None)
        if value is None or count <= shown or pick == 'cheapest' and self.price_sorted(seen):
            return None
        own = self.rows_of_item(number) < OPEN_EACH
        pages = []
        for _ in range(min(G1_PAGES_ALL - 1, G1_PAGES_MORE + own)):
            if value is None or self.finished:
                break
            free = own and not pages
            if not (self.step < stop_at if free else self.g1_page_room(stop_at)):
                break
            call = self.g1_args(tool, args, param, value)
            reply = None if call is None else self.act(tool, call)
            if reply is None:
                break
            got, text = self.g1_page_turn(tool, call, reply)
            if not free:
                self.pages_read += 1
                self.g1_extra += 1
                self.g1_open_spend(1)
            pages.append((value, got, text))
            value = self.g1_next_value(tool, got)
        if len(pages) == (1 if own and pages else 0):
            return ['next page: ' + pages[0][2]] if pages else [] if own else None
        lines = ['[Cairn read the next pages of this search itself, one step a page]'] + ['%s=%s: %s' % (param, _dump(v), t) for v, _, t in pages]
        if value is not None:
            lines.append("[Cairn] Of %s matching listings Cairn has now read %s rows; put the requirement's value into the search, or keep paging, to see the others." % (count, shown * (len(pages) + 1)))
        cheap = self.cheapest_here([seen] + [p[1] for p in pages]).strip()
        return lines + [cheap] if cheap else lines

    def g1_page_turn(self, tool: str, call: dict[str, Any], reply: dict[str, Any]) -> tuple[Any, str]:
        page = reply.get('observation')
        self.observe(tool, page)
        text = self.show(page)
        self.read_cache[tool + _dump(call)] = (self.version, self.step, text)
        return page, text

    def g1_next_value(self, tool: str, page: Any) -> Any:
        after = self.paging(tool, page)
        return after[3] if after else None

    def g1_args(self, tool: str, args: dict[str, Any], key: str, value: Any) -> dict[str, Any] | None:
        faults: list[str] = []
        call = _shape({**args, key: value}, self.schemas.get(tool), 'args', faults)
        return None if faults else call


    def g1_limit_figure(self, value: str) -> str | None:
        if re.search('\\b(?:between|listing|page|same|unlike|than the|as the)\\b', value, re.I):
            return None
        for pattern in (G1_LIMIT_BEFORE + G1_FIGURE, G1_FIGURE + G1_LIMIT_AFTER):
            found = re.search(pattern, value, re.I)
            if found:
                break
        else:
            return None
        figure, gap, unit = found.groups()
        unit = (unit or '').rstrip('.-')
        if unit and not re.match(G1_NOT_UNIT, unit, re.I):
            return f"{figure}{' ' if gap else ''}{unit}"
        return figure

    @_soft(None)
    def g1_figure_tries(self, tool: str, field: str, number: int, wanted: list[str], noun: str, tries: list[str]) -> list[str] | None:
        self.g1_plan_figure(tool, field, number, wanted, noun, tries)
        return self.g1_codefree_tries(tool, field, number, wanted, noun, tries)

    @_soft(None)
    def g1_plan_figure(self, tool: str, field: str, number: int, wanted: list[str], noun: str, tries: list[str]) -> None:
        if not G1_ON:
            return None
        refs = self.g1_refs()
        values = [m.split(':', 1)[1].strip() for m in self.items[number - 1].musts if m not in refs and ':' in m]
        figure = next((f for f in (self.g1_limit_figure(v) for v in values if v not in wanted[:2]) if f), None)
        if figure is None:
            return None
        query = self.g1_fit_query([figure], noun, tool, field)
        unit = re.sub('^[\\d.,]+\\s*', '', figure)
        if query and query not in tries and re.search('[a-z]', unit, re.I):
            self.g1_fig_next[number] = (query, unit)
        return None

    def g1_unit_share(self, number: int, unit: str) -> tuple[int, int]:
        title, cat_key = self.title_key(), self.category_key()
        pattern = re.compile(f'\\d\\s*{re.escape(unit.lower())}(?![a-z])')
        hits = [pattern.search(self.g1_short(self.rows.get(i) or {}, title, cat_key).lower()) is not None for i in self.g1_item_ids(number)]
        return sum(hits), len(hits)

    @_soft(list)
    def g1_figure_step(self, tool: str, stop_at: int, number: int, query: str, noun: str) -> list[str]:
        if query != noun and self.rows_of_item(number) >= OPEN_EACH:
            return []
        fq, unit = self.g1_fig_next.pop(number)
        share = self.g1_unit_share(number, unit)
        if not share[1] or share[0] / share[1] >= G1_FIG_RARE or self.finished or self.step >= stop_at:
            return []
        if not self.g1_room() or self.g1_own_room() <= 0:
            return []
        plan = self.value_template()
        got = self.g1_probe(plan, fq, spend=True) if plan and plan[0] == tool else None
        if got is None:
            return []
        call, page = got
        if not self.records_in(page):
            return [fq + ': no rows']
        self.searched = [*self.searched, dict(call)][-8:]
        paged = self.g1_pages_core(tool, call, page, stop_at, number, fq, noun)
        return [fq + ': ' + self.show(page)] + (paged if paged is not None else self.more_rows_for_keys(tool, call, page, stop_at, number))

    @_soft(None)
    def g1_figure_marks(self) -> None:
        self.g1_fig_plans.clear()

    @_soft(False)
    def g1_stall_moves(self) -> bool:
        if self.g1_stalled or self.finished or not G1_ON or self.clock() > G1_STALL_BY:
            return False
        plan = self.value_template()
        if not plan:
            return False
        tool, field = plan[0], plan[2]
        worded = lambda args: isinstance(args.get(field), str) and bool(re.search('[a-z0-9]', args[field], re.I))
        if any(map(worded, self.searched)):
            return False
        for mark, (name, args) in self.read_args.items():
            if name == tool and worded(args) and self.records_in(self.read_calls.get(mark)):
                return False
        if any(t.get('kind') == 'first_moves' for t in self.trace):
            return False
        self.g1_stalled = True
        rows_before, step_before = len(self.rows), self.step
        moved = self.first_moves(1)
        self.env_gap = ENV_GAP
        self.g1_open_spend(self.step - step_before)
        self.g1_figure_marks()
        if not moved or len(self.rows) == rows_before:
            return False
        self.g1_tell('Cairn already ran a search for every item and opened some of their listings (one step each):\n' + moved + '\nCheck them against the requirements, and search more only for whatever is still missing.\n\n' + self.status())
        return True

    def g1_tell(self, text: str) -> None:
        last = self.chat[-1] if self.chat else {}
        if last.get('role') == 'user' and isinstance(last.get('content'), str):
            last['content'] += '\n\n' + text
        else:
            self.chat.append({'role': 'user', 'content': text})

    def g1_probe(self, plan: tuple[str, dict[str, Any], str], text: str, spend: bool=False) -> tuple[dict[str, Any], Any] | None:
        tool, fixed, field = plan
        call = self.g1_args(tool, fixed, field, text)
        if call is None:
            return None
        reply = self.act(tool, call)
        if spend:
            self.g1_open_spend(1)
        if reply is None:
            return None
        seen = reply.get('observation')
        self.observe(tool, seen)
        return call, seen

    def g1_open_budget(self) -> int:
        return G1_OPEN_MIN if self.max_steps < G1_OPEN_SHORT else max(G1_OPEN_MIN, self.max_steps // G1_OPEN_DIV)

    def g1_open_room(self) -> int:
        self.g1_turned = self.g1_turned or any(t.get('kind') == 'turn' for t in self.trace)
        return 10 ** 6 if self.g1_turned else max(0, self.g1_open_budget() - self.g1_open_spent)

    def g1_open_spend(self, steps: int) -> None:
        if steps > 0 and not self.g1_turned:
            self.g1_open_spent += steps

    def g1_own_room(self) -> int:
        budget = self.g1_open_budget()
        return self.g1_open_room() - (budget - budget // 2 if self.refs else 0)

    @_soft(None)
    def g1_drop_unlisted(self) -> None:
        if not G1_ON or len(self.items) < 2:
            return
        sentences = list(filter(lambda x: re.search(G1_LIST_MARK, x, re.I), re.split('(?<=[.!?])\\s+', self.request)))
        if not sentences:
            return
        said = _roots(' '.join(sentences))
        keep = [n for n, item in enumerate(self.items, 1) if said & _roots(item.name) or said & _roots(item.shelf or '')]
        if len(keep) in (0, len(self.items)) or len(re.findall(G1_LIST_MARK, self.request, re.I)) != len(keep):
            return
        renumber = {old: new for new, old in enumerate(keep, 1)}
        self.items = [item for n, item in enumerate(self.items, 1) if n in renumber]
        self.refs = [(renumber[n], need) for n, need in self.refs if n in renumber]
        self.bound = [(renumber[a], renumber[b]) for a, b in self.bound if {a, b} <= renumber.keys()]

    def g1_noun(self, name: str) -> str | None:
        if not G1_ON:
            return None
        words = name.split()
        whole = ' '.join(words[-2:]) if len(words) > 3 else name
        cheapest = self.brief.get('pick') == 'cheapest'
        if not cheapest and re.match(G1_JOIN_START, whole.strip(), re.I) is None:
            return None
        parts = [p for p in (q.strip() for q in re.split(G1_NOUN_SPLIT if cheapest else G1_NOUN_SPLIT_ALL, name, flags=re.I)) if p]
        if len(parts) < 2:
            return None
        last, first = parts[-1].split(), parts[0].split()
        if len(last) > 1:
            noun = ' '.join(last[-2:])
        else:
            noun = ' '.join(first[-2:] if len(first) > 3 else first)
        return noun if noun and _words(noun) != _words(whole) else None

    @_soft(None)
    def g1_codefree_tries(self, tool: str, field: str, number: int, wanted: list[str], noun: str, tries: list[str]) -> list[str] | None:
        if not G1_ON or self.brief.get('pick') != 'cheapest' or not wanted:
            return None
        first = wanted[:2]
        nounish = _words(noun)
        keep = [v for v in first if not _codes(v) and _words(v) not in nounish]
        if not keep or len(keep) == len(first):
            return None
        spec = self.g1_spec(tool, field)
        cap = spec['maxLength'] if isinstance(spec.get('maxLength'), int) else None
        words = ' '.join(keep + [noun]).split()
        if cap is not None:
            words = next((words[:n] for n in range(len(words), 0, -1) if len(' '.join(words[:n])) <= cap), [])
        query, valued = ' '.join(words), ' '.join(first + [noun])
        if not query or query in tries or _words(query) in (_words(valued), _words(noun)):
            return None
        at = next((i + 1 for i, t in enumerate(tries) if t == valued), 0)
        self.g1_codefree[number] = query
        return [*tries[:at], query, *tries[at:]]


    def g1_returnable(self, tool: str, param: str, first: Any, count: int, shown: int) -> int:
        spec = self.g1_spec(tool, param)
        top = spec.get('maximum')
        if shown < 2 or any(isinstance(x, bool) or not isinstance(x, int) for x in (top, first)):
            return count
        low = spec.get('minimum')
        if isinstance(low, bool) or not isinstance(low, int):
            low = 0
        if first == low + shown:
            return min(count, top - low + shown)
        return min(count, (top - low + 1) * shown) if first == low + 1 else count

    def g1_pool_sorted(self, obs: list[Any], count: int) -> bool:
        prices = []
        for seen in obs:
            prices.extend(self.price_of(i) for i, _ in self.records_in(seen))
        enough = len(prices) >= min(G1_SORT_ROWS, count)
        return enough and None not in prices and all(a <= b for a, b in zip(prices, prices[1:]))

    @_soft(list)
    def g1_pool_pass(self, stop_at: int) -> list[str]:
        for number, query in list(self.g1_codefree.items()):
            lead = (self.g1_pool_first.get(number) or (self.roles.get('search'),))[0]
            if any(query.lower() in _dump(a).lower() for name, a in self.read_args.values() if name == lead):
                pass
        if self.brief.get('pick') != 'cheapest' or not (G1_ON and self.price_key) or self.clock() > G1_PAGE_BY:
            return []
        plans = []
        for number, (tool, args, seen, query) in self.g1_pool_first.items():
            total, shown, param, value = self.paging(tool, seen) or (0, 0, '', None)
            if value is None:
                continue
            count = self.g1_returnable(tool, param, value, total, shown)
            if count > HUNT_WHOLE:
                continue
            obs = [seen]
            while value is not None and (cached := self.read_calls.get(self.call_mark(tool, _shape({**args, param: value}, self.schemas.get(tool), 'args', [])))) is not None:
                obs.append(cached)
                value = self.g1_next_value(tool, cached)
            held = sum(len(self.records_in(o)) for o in obs)
            if value is None or held >= count or self.g1_pool_sorted(obs, count):
                continue
            whole, part = divmod(count - held, max(1, shown))
            if whole + (part > 0) <= G1_POOL_PAGES:
                plans.append(dict(need=whole + (part > 0), number=number, tool=tool, args=args, param=param, value=value, obs=obs, query=query, count=count))
        lines: list[str] = []
        budget = G1_POOL_PAGES
        for p in sorted(plans, key=lambda p: (p['need'], p['number'])):
            need, tool, value = p['need'], p['tool'], p['value']
            if need > budget or need > self.g1_own_room() or self.step + need >= stop_at or not self.g1_room():
                continue
            fetched = 0
            while value is not None and fetched < need and not self.finished:
                call = self.g1_args(tool, p['args'], p['param'], value)
                if call is None:
                    break
                reply = self.act(tool, call)
                self.g1_open_spend(1)
                if reply is None:
                    break
                page, text = self.g1_page_turn(tool, call, reply)
                lines.append('next page (%s=%s): %s' % (p['param'], _dump(value), text))
                p['obs'].append(page)
                self.value_rows.update(i for i, _ in self.records_in(page))
                fetched += 1
                value = self.g1_next_value(tool, page)
            budget -= fetched
            cheap = self.cheapest_here(p['obs']).strip()
            lines.append('[Cairn] item %s: read the rest of %r (%s rows)%s' % (p['number'], p['query'], p['count'], ' ' + cheap if cheap else ''))
        return lines

    def g1_turn_models(self) -> list[str]:
        if G1_ON and (self.g1_idle_last or self.g1_idle_total >= G1_IDLE_SWITCH):
            return [SPARE, LIGHT]
        return [LIGHT, SPARE]

    def g1_toolless(self, idle: bool) -> None:
        if idle:
            self.g1_idle_total += 1
        self.g1_idle_last = idle

    def g1_nudge(self) -> str:
        if not G1_ON:
            return 'Call one of the tools to continue.\n'
        names = ', '.join(t['function']['name'] for t in self.offered())
        return G1_NUDGE + (f' Tools you can call now, each one available and working: {names}.' if names else '') + '\n'

    @_soft(None)
    def g1_shelf_step(self, tool: str, args: dict[str, Any], seen: Any, stop_at: int, number: int, query: str, noun: str) -> list[str] | None:
        if not G1_ON or self.finished or self.step >= stop_at:
            return None
        item = self.items[number - 1]
        whole = ' '.join(re.split(G1_NOUN_SPLIT_ALL, item.name, flags=re.I)).split()
        if len(noun.split()) >= len(whole) or _words(' '.join(whole)) in _words(query):
            return None
        cat_key = self.category_key()
        rows = [r for _, r in self.records_in(seen)]
        if not cat_key or len(rows) < 3:
            return None
        mine = _roots(item.name)
        same = lambda row: _roots(str(row.get(cat_key) or '')) == mine
        own = sum(map(same, rows))
        if not own and not any(map(same, self.rows.values())):
            return None
        if own * 2 >= len(rows) or self.g1_own_room() <= 0 or not self.g1_room():
            return None
        plan = self.value_template()
        if not plan or plan[0] != tool:
            return None
        spec = self.g1_spec(tool, plan[2])
        cap = spec['maxLength'] if isinstance(spec.get('maxLength'), int) else None
        front = query.rsplit(noun, 1)[0].split() if noun and query.endswith(noun) else []
        text = next((t for t in (' '.join(front[k:] + whole) for k in range(len(front) + 1)) if cap is None or len(t) <= cap), None)
        if not text or _words(text) == _words(query):
            return None
        got = self.g1_probe(plan, text, spend=True)
        if got is None:
            return None
        call, page = got
        if not self.records_in(page):
            return [text + ': no rows']
        self.searched = [*self.searched, dict(call)][-8:]
        if (self.g1_pool_first.get(number) or (None,) * 4)[3] == query:
            self.g1_pool_first[number] = (tool, dict(call), page, text)
        return ['%s: %s' % (text, self.show(page))]

    def g1_trim_need(self, need: str) -> str:
        prop, sep, value = need.partition(':')
        if not (sep and G1_ON):
            return need
        found = re.match(G1_NEED_WORD, value.strip(), re.I)
        rest = (found.group(1) if found else '').strip(' ,;:-')
        if not rest or re.search(G1_NEED_NOT, rest, re.I):
            return need
        own = _roots(prop)
        if own.isdisjoint(_roots(rest)):
            return need
        named = _words(prop).split()
        for word in re.findall('[a-z0-9]+', rest.lower()):
            roots = _roots(word)
            if word not in named and not (roots and roots <= own):
                return prop.strip() + ': ' + rest
        return need

    @_soft(None)
    def g1_trim_musts(self) -> None:
        refs = self.g1_refs()
        for item in self.items:
            new = [m if m in refs else self.g1_trim_need(m) for m in item.musts]
            if new != item.musts:
                item.musts = new

    @_soft(lambda: '')
    def g1_trim_heard(self, need: str, number: int) -> str:
        return self.g1_trim_need(need)

    def g1_named_rows(self, text: str) -> list[str]:
        ids = sorted((i for i in self.rows if i in text and not self.sold_out(i)), key=text.index)
        if ids:
            return ids[:G1_LATE_READS]
        title = self.title_key()
        said = set(re.findall('[a-z]{4,}', text.lower()))
        if not (title and said):
            return []
        scored = {i: len(said & set(re.findall('[a-z]{4,}', str(row.get(title) or '').lower()))) for i, row in self.rows.items() if not self.sold_out(i)}
        best = max(scored.values(), default=0)
        if best < G1_LATE_WORDS:
            return []
        return [i for i, n in scored.items() if n == best][:G1_LATE_READS]

    @_soft(False)
    def g1_late_stall(self, content: str) -> bool:
        held = sum(1 for i in self.cart_ids() if (self.held_units(i) or 0) > 0)
        if self.g1_late_done or self.finished or not G1_ON or held >= len(self.items):
            return False
        if self.clock() > min(G1_LATE_BY, LAST_TURN) or self.left() <= self.tail() + G1_LATE_ROOM or self.rushed():
            return False
        self.g1_late_done = True
        keep = 2 + self.tail()
        named = self.g1_named_rows(content or '')
        lines: list[str] = []
        query = ''
        if named:
            lines.extend(self.fill_facts([i for i in named if i not in self.full], keep))
            lines.extend([f'{i}: ' + self.record_of(i) for i in named if i in self.full and not any(t.startswith(i + ':') for t in lines)])
        else:
            missing = self.missing_items() or [held + 1]
            plan = self.value_template()
            if plan:
                words = self.items[missing[0] - 1].name.split()
                query = ' '.join(self.g1_plain_values(missing[0])[:2] + [' '.join(words[-2:]) if len(words) > 3 else ' '.join(words)])
                got = self.g1_probe(plan, query)
                if got:
                    lines.append('%s: %s' % (query, self.show(got[1])))
                    fresh = [i for i, _ in self.records_in(got[1]) if i not in self.full and self.buyable(i)]
                    lines.extend(self.fill_facts(fresh[:2], keep))
        if not lines:
            return False
        while len(self.chat) > 1:
            last, before = self.chat[-1], self.chat[-2]
            if last.get('role') != 'user' or before.get('role') != 'assistant' or before.get('tool_calls'):
                break
            if not str(last.get('content') or '').startswith(('Call one of the tools to continue.', G1_NUDGE)):
                break
            del self.chat[-2:]
        how = 'opened the listings named in the reply' if named else 'ran the search %r' % (query,)
        body = '\n'.join(lines)[:6000]
        self.g1_tell('[Cairn] No tool was called in the last replies, and ending here would leave the cart short. Cairn %s on its own (one step each):\n%s\nThe store tools are working: keep calling them, complete the cart, then check out.\n%s' % (how, body, self.status()))
        return True

    def g1_not_jobs(self) -> list[tuple[int, str, str]]:
        refs = self.g1_refs()
        jobs: list[tuple[int, str, str]] = []
        for number, item in enumerate(self.items, 1):
            if len(jobs) >= G1_NOT_ITEMS:
                break
            pairs = [m.split(':', 1) for m in item.musts if ':' in m and m not in refs]
            bans = [(prop, (found.group(1) if found else '').strip().strip('"\'')) for prop, value in pairs for found in [re.match(G1_NOT_FORM, value.strip(), re.I)]]
            hit = next(((prop, ban) for prop, ban in bans if ban and prop.strip() and self.g1_plain(ban) and re.fullmatch("[a-z0-9][a-z0-9 '&/+\\-]*", ban, re.I) and self.g1_twin_must(item.musts, refs, prop, ban)), None)
            if hit:
                jobs.append((number, hit[0].strip(), hit[1]))
        return jobs

    def g1_twin_must(self, musts: list[str], refs: list[str], prop: str, banned: str) -> bool:
        tail = _words(prop).split()[-1:]
        own, gone = self.g1_key(prop), self.g1_key(banned)
        pairs = (m.split(':', 1) for m in musts if ':' in m and m not in refs)
        return any(self.g1_key(other) != own and self.g1_key(value) == gone and _words(other).split()[-1:] == tail for other, value in pairs)

    def g1_alt_values(self, number: int, prop: str, banned: str, related: bool) -> dict[str, int]:
        cat_key = self.category_key()
        item = self.items[number - 1]
        tail = _words(prop).split()[-1:]
        want = self.g1_key(prop)
        named = (lambda key: _words(key).split()[-1:] == tail) if related else (lambda key: self.g1_key(key) == want)
        counts: dict[str, int] = {}
        for record in self.full.values():
            if self.g1_foreign(item, record, cat_key):
                continue
            texts = [value for key, value in self.g1_fields(record) if isinstance(value, str) and named(key)]
            for part in (p.strip().lower() for text in texts for p in re.split('\\s*[,;|]\\s*', text)):
                if not (re.search('\\d', part) or self.g1_says(part, banned) or self.g1_says(banned, part)) and self.g1_plain(part):
                    counts[part] = counts.get(part, 0) + 1
        return counts

    def g1_read(self, ids: list[str], room: int) -> int:
        if room > 0 and ids and self.compare_facts() is True and len(ids) > 1:
            room -= 1
        picked = ids[:max(0, room)]
        if not picked:
            return 0
        start = self.step
        self.fill_facts(picked, self.tail() + G1_PAGE_RESERVE)
        return self.step - start

    def g1_named(self, number: int, prop: str, banned: str, plain: list[str]) -> list[str]:
        cat_key = self.category_key()
        item = self.items[number - 1]
        want = self.g1_key(prop)
        out: list[str] = []
        for ident, record in self.full.items():
            if self.g1_foreign(item, record, cat_key) or not self.buyable(ident):
                continue
            facts = {self.g1_key(k): v for k, v in reversed(self.g1_fields(record)) if isinstance(v, str) and v.strip()}
            stated = facts.get(want)
            if stated is None or self.g1_says(stated, banned):
                continue
            text = _dump(record)
            if all(self.g1_says(text, p) for p in plain):
                out.append('%s (%s: %s)' % (ident, prop, stated.strip()[:40]))
        return out[:G1_NOT_NAMED]

    @_soft('')
    def g1_not_pass(self) -> str:
        self.g1_figure_marks()
        jobs = [] if self.g1_not_done or self.finished or not G1_ON or self.clock() > G1_NOT_BY else self.g1_not_jobs()
        if not jobs:
            return ''
        self.g1_not_done = True
        start = self.step
        share = min(self.max_steps // G1_NOT_SHARE, self.g1_own_room())
        notes = [self.g1_not_item(*job, start, share) for job in jobs]
        self.g1_open_spend(self.step - start)
        return '\n'.join(filter(None, notes))

    def g1_not_item(self, number: int, prop: str, banned: str, start: int, share: int) -> str:
        item, plan = self.items[number - 1], self.value_template()
        room = lambda: share - (self.step - start) if self.g1_room() and self.clock() <= G1_NOT_BY else 0
        began = self.step
        words = item.name.split()
        noun = item.name if len(words) < 4 else f'{words[-2]} {words[-1]}'
        plain = self.g1_plain_values(number)
        values = lambda related=False: self.g1_alt_values(number, prop, banned, related)
        others = values()
        if not others and room() >= G1_NOT_FALLBACK:
            pool = self.g1_item_ids(number)
            self.g1_read([i for i in pool if i not in self.full and self.buyable(i)][:G1_NOT_PROBE], room())
            others = values()
        if not others:
            others = values(True)
        if not others and plan and room() >= G1_NOT_FALLBACK:
            got = self.g1_probe(plan, noun)
            if got is not None:
                clean = []
                for ident, row in self.records_in(got[1]):
                    if ident not in self.full and self.buyable(ident) and not self.g1_says(_dump(row), banned):
                        clean.append(ident)
                self.g1_read(clean[:G1_NOT_PROBE], room())
                others = values() or values(True)
        alts = sorted(others, key=lambda v: (-others[v], v))[:G1_NOT_VALUES]
        searched, listed = [], []
        for alt in alts:
            if not plan or room() < 2:
                break
            hunt = self.g1_alt_hunt(plan, alt, plain[:2] + [alt], noun, item, banned, room)
            if hunt is None:
                continue
            searched.append(hunt[0])
            reads = G1_NOT_READS
            if self.compare_facts() is True:
                reads = max(reads, min(G1_NOT_PROBE, self.compare_room()))
            self.g1_read(hunt[1][:reads], room())
            listed.extend([i for i in hunt[1] if i not in self.full and i not in listed])
        named = self.g1_named(number, prop, banned, plain)
        if not named and (self.step == began or not alts):
            return ''
        tried = ', so Cairn tried other values of %s on its own: %s.' % (prop, '; '.join(searched)) if searched else '.'
        text = "[Cairn] Item %s (%s) must have '%s: not %s', yet searching its words brings up mostly listings naming %s%s" % (number, item.name, prop, banned, banned, tried)
        text += " Listings already read whose %s has some other value, with the item's other values: %s." % (prop, ', '.join(named) or 'none yet')
        unread = [i for i in listed if i not in self.full][:G1_NOT_PROBE]
        return text + (' Rows found by those searches that name %s and are still unread: %s.' % (' or '.join(alts), ', '.join(unread)) if unread else '')

    def g1_alt_hunt(self, plan: tuple, alt: str, front: list, noun: str, item: Item, banned: str, room: Any) -> tuple | None:
        tool, fixed, field = plan
        query = self.g1_fit_query(front, noun, tool, field)
        args = self.g1_args(tool, fixed, field, query) if query else None
        if args is None:
            return None
        cat_key, title = self.category_key(), self.title_key()
        short = lambda ident: self.g1_short(self.rows.get(ident) or {}, title, cat_key)
        found: list[str] = []
        pages = 0
        while room() > 1:
            if pages == G1_NOT_PAGES:
                break
            reply = self.act(tool, args)
            if reply is None:
                break
            pages += 1
            seen = reply.get('observation')
            self.observe(tool, seen)
            known = set(found)
            for ident, row in self.records_in(seen):
                if ident not in known and ident not in self.full and self.buyable(ident) and self.g1_says(_dump(row), alt):
                    found.append(ident)
            after = self.paging(tool, seen)
            if not after or after[3] is None or sum(self.g1_says(short(i), alt) for i in found) >= G1_NOT_READS:
                break
            args = self.g1_args(tool, args, after[2], after[3])
            if args is None:
                break
        pattern = f'(?<![a-z0-9]){re.escape(alt.lower())}(?![a-z0-9])'

        def rank(ident: str) -> tuple[bool, bool, bool, int]:
            row = self.rows.get(ident) or {}
            lead = re.search(pattern, short(ident).lower())
            return self.g1_foreign(item, row, cat_key), lead is None, self.g1_says(_dump(row), banned), lead.start() if lead else 10 ** 6
        found.sort(key=rank)
        return '%s (%d page%s)' % (query, pages, '' if pages == 1 else 's'), found


G2_ON = True
G2_DEEP_PAGES = 7
G2_ALONE_PAGES = 7
G2_ALT_SEARCHES = 3
G2_ALT_PAGES = 3
G2_ALT_SHARE = 0.5
G2_SIZE_ROWS = 3
G2_SIZE_PAGES = 2
G2_UNIT_NUMBERS = 2
G2_NOT_UNIT = '(?:in|x|of|and|or|for|to|by|the|with|per|on|at|from|plus|a|an)'
G2_SIZE = '(?<![\\w.,])(\\d+)(\\s?)([A-Za-z]{1,8})\\b(?![.,]\\d)'
G2_OR = '\\s*,\\s*(?:or\\s+)?|\\s+or\\s+'
G2_EARLY_PARTIAL = 90.0
G2_AFTER_STEPS = 8
G2_AFTER_KEEP = 3
G2_AFTER_LEFT = 4
G2_AFTER_LOOKS = 2
G2_AFTER_LIST = 6
G2_UNREAD_PAGES = 12
G2_UNREAD_SPARE = 2
G2_NOT = '^(?:not|no|anything but|anything other than|other than|except)\\s+(.+)$'
G2_SHORT_TASK = 50
G2_LIST_PAGES = 2
G2_PROBE_LEFT = 7
G2_FIT_PAGES = 6
G2_FIT_TOTAL = 12
G2_FIT_KEEP = 12
G2_FIT_OPENS = 2
G2_WALK_PROBES = 4
G2_WALK_FILL = 0.7
G2_WALK_SWAP = 2
G2_CEIL_MIN = 12
G2_SHORT_CHARS = 2
G2_SHORT_FLOOR = 8
G2_BAND_PAGES = 3
G2_WIDER_LEFT = 8
G2_TO_END = 7
G2_CUT_PAGES = 4
G2_STOCK_PROP = '\\b(?:stock|availab\\w*)\\b'
G2_FINISH_PAGES = 8
G2_FRESH_LOOKS = 2
G2_CEIL_KEEP = 8
G2_ADD_KEEP = 2
G2_SHELF_SHARE = 0.5
G2_LEAD_WORDS = 3
G2_TWIN_SEARCHES = 3
G2_TWIN_EDITS = 2
G2_TWIN_VALUES = 16
G2_REACH_STEPS = 16
G2_REACH_DEVICE = 6
G2_REACH_PAGES = 3
G2_REACH_SPREAD = 2.0
G2_REACH_ALTS = 3
G2_REACH_MIN = 6
G2_REACH_ROWS = 4
G2_REACH_NOT = '\\b(?:not|no|other than|unlike|at most|at least|under|over|below|above|less|more|between|within|up to|same|listing|page|without)\\b'
G2_REACH_IF = '\\b(?:unless|if|when|whenever|except|otherwise|provided)\\b'
G2_TWIN_ASK = 'A store\'s word search finds only the listings that contain every word of the query, and a shopping agent builds such queries from the words of a shopper\'s requirement values, so a listing that spells one of those words differently is missed. For each word below, list the other standard spellings of that same word that a listing could use instead (the spelling of another English-speaking region, or another accepted spelling). Leave out synonyms, abbreviations, expansions, plurals, other forms of the word, brand names and codes, and skip every word that has no other standard spelling. Answer with JSON only: {"forms": {"<word as given>": ["<other spelling>"]}}'


class _G2Cheapest:

    def _g2_init(self) -> None:
        self.g2_mode = self.g2_look_mark = ''
        self.g2_looks = self.g2_drop_count = self.g2_fit_used = self.g2_repick_drops = self.g2_keep = 0
        self.g2_narrow = self.g2_swept = self.g2_swept_twice = self.g2_cap_bad = self.g2_forced = False
        self.g2_pool_done = self.g2_finished_pools = self.g2_stem_tried = self.g2_reached = False
        self.g2_cap_trial = self.g2_forms = self.g2_cart_budget = None
        self.g2_walked, self.g2_no_code, self.g2_sizes_tried = {}, {}, {}
        self.g2_size_early, self.g2_bands, self.g2_reach_words = {}, {}, {}
        self.g2_swept_items, self.g2_fit_done, self.g2_fit_idle, self.g2_proved = set(), set(), set(), set()
        self.g2_stale_items, self.g2_cut_done, self.g2_twins, self.g2_twin_pairs = set(), set(), set(), set()
        self.g2_short_done, self.g2_walked_lines, self.g2_reach_told = set(), set(), set()
        self.g2_removed, self.g2_last_cart, self.g2_add_seen = set(), set(), set()

    def g2_lab(self, ident: str, cat_key: Any) -> str:
        return str((self.rows.get(ident) or {}).get(cat_key) or '')

    def g2_owner(self, ident: str, cat_key: Any) -> int:
        return self.owner_of(self.g2_lab(ident, cat_key))

    def g2_args(self, tool: str, base: dict[str, Any], extra: dict[str, Any] | None=None) -> dict[str, Any] | None:
        faults: list[str] = []
        shaped = _shape({**base, **(extra or {})}, self.schemas.get(tool), 'args', faults)
        return None if faults else shaped

    def g2_fetch(self, tool: str, args: dict[str, Any], keep: bool=False) -> tuple[bool, Any]:
        reply = self.act(tool, args)
        if reply is None:
            return (False, None)
        seen = reply.get('observation')
        self.observe(tool, seen)
        if keep:
            self.read_cache[tool + _dump(args)] = (self.version, self.step, self.show(seen))
        return (True, seen)

    def g2_room_now(self) -> int:
        return self.g2_spare() - HUNT_KEEP - 2 * len(self.items)

    @staticmethod
    def g2_prop_keys(block: dict[str, Any], prop: str) -> list[str]:
        return [k for k in block if _names(_stem(prop), _stem(k)) or _names(_spelled(prop), _spelled(k))]

    @staticmethod
    def g2_value_hold(query: str, values: list[str], forms: dict[str, list[str]]) -> bool:
        low = query.lower()
        return all(any(f.lower() in low for f in (v, *forms.get(v, []))) for v in values)

    @staticmethod
    def g2_noun(item: Any) -> str:
        words = item.name.split()
        return item.name if len(words) <= 3 else ' '.join(words[-2:])

    def g2_cart_run(self, tool: str, calls: list[dict[str, Any]]) -> int:
        for done, call in enumerate(calls):
            call = self.g2_args(tool, call)
            reply = self.act(tool, call) if call is not None else None
            if reply is None or _failed(reply.get('observation')):
                return done
            self.note_cart(tool, call)
            self.observe(tool, reply.get('observation'))
            if self.finished:
                return done + 1
        return len(calls)

    def g2_shelf_sizes(self, number: int, title: str, cat_key: Any) -> tuple[list[str], list[tuple[float, str]]]:
        item = self.items[number - 1]
        own = [i for i in self.seen_order if not cat_key or self.owns(item, self.g2_lab(i, cat_key))]
        titles = sorted({str((self.rows.get(i) or {}).get(title) or '') for i in own})
        priced = [(p, i) for i in own if self.buyable(i) for p in [self.price_of(i)] if p is not None]
        return (titles, priced)

    def g2_row_line(self, price: float, ident: str, title: Any) -> str:
        return f'{ident} ({price:g}) ' + str((self.rows.get(ident) or {}).get(title) or '')[:80]

    @staticmethod
    def g2_later(given: Any) -> bool:
        if isinstance(given, int) and not isinstance(given, bool):
            return given not in (None, 0, 1)
        return bool(str(given or '').strip())

    @staticmethod
    def g2_split_or(value: str) -> list[str]:
        low = ' '.join(str(value or '').lower().split())
        if re.search(CHEAP_LIMIT, low) or not re.search('\\bor\\b', low):
            return []
        parts = [p.strip(' .;:') for p in re.split(G2_OR, re.sub('^(?:either|one of|any of)\\s+', '', low))]
        parts = [p for p in parts if p]
        if len(parts) < 2 or any(len(p.split()) > 4 for p in parts):
            return []
        return parts

    def g2_old_shows(self, record: dict[str, Any], prop: str, value: str) -> bool:
        wanted = _roots(value)
        if not wanted:
            return False
        block = _fact_block(record) or {}
        named = [str(v) for k, v in block.items() if _names(_stem(prop), _stem(k))]
        pool = named or [str(v) for v in record.values() if isinstance(v, str)] + [str(v) for v in block.values()]
        return any(wanted <= _roots(t) for t in pool)

    @_soft(None)
    def g2_shows_need(self, ident: str, record: dict[str, Any], prop: str, value: str) -> str | None:
        if not G2_ON:
            return None
        options = [(a, _roots(a)) for a in self.g2_split_or(value) or [value]]
        options = [(a, r) for a, r in options if r]
        if not options:
            return ''
        block = _fact_block(record) or {}
        keys = self.g2_prop_keys(block, prop)
        said = ''
        if keys:
            hit = next((k for k in keys if any(r <= _roots(str(block[k])) for _, r in options)), None)
            if hit:
                said = f'{hit}={str(block[hit])[:60]}'
        else:
            texts = [_roots(str(v)) for v in record.values() if isinstance(v, str)] + [_roots(str(v)) for v in block.values()]
            alt = next((a for a, r in options if any(r <= t for t in texts)), None)
            if alt:
                said = f'"{alt}" in its text'
        if said and not self.g2_old_shows(record, prop, value):
            self.g2_proved.add(ident)
        return said

    @_soft(None)
    def g2_fit_codes(self, number: int) -> list[tuple[str, list[str]]] | None:
        if not (G2_ON and number and self.bound) or number in {main for _, main in self.bound}:
            return None
        mains = [main for part, main in self.bound if part == number]
        index, cart = self.fit_index(), self.cart_ids()
        found = []
        for main in mains:
            devices = [i for i in cart if i in self.item_ids(main)]
            codes = list((index['marks'].get(devices[0]) or {}).get('codes') or []) if len(devices) == 1 else []
            if not codes or self.link_system(number, main, index):
                return None
            found.append((devices[0], codes))
        return found or None

    def g2_covers(self, ident: str, fit: list[tuple[str, list[str]]]) -> bool:
        index = self.fit_index()
        fits = self.fit_set(ident, index)
        bars = set((index['marks'].get(ident) or {}).get('bars') or [])
        hits = lambda pool, codes: any(_code_hit(p, c) for p in pool for c in codes)
        return all(hits(fits, codes) and not hits(bars, codes) for _, codes in fit)

    @_soft(lambda: [''])
    def g2_fit_note(self, ident: str, fit: list[tuple[str, list[str]]] | None) -> list[str]:
        if fit is None:
            return []
        named = '; '.join(f"{', '.join(codes[:2])}, the model code of {device}, the device in the cart" for device, codes in fit)
        return ['its fits text names ' + named] if self.g2_covers(ident, fit) else ['']

    @_soft(None)
    def g2_fit_first(self, line: str, pool: list[str]) -> list[str] | None:
        if not G2_ON:
            return None
        number = self.g2_owner(line, self.category_key())
        fit = self.g2_fit_codes(number) if pool else None
        if pool and number and not fit:
            stated = [c for n, need in self.needs_now() if n == number and ':' in need for c in _codes(need.partition(':')[2])]
            fit = [('', stated)] if stated else None
        if not fit:
            return self.g2_text_first(line, number, pool)
        flags = [self.g2_covers(i, fit) for i in pool]
        lead = [i for i, ok in zip(pool, flags) if ok]
        if not lead or pool[:len(lead)] == lead:
            return None
        self.trace.append({'kind': 'd6', 'fix': '#177' if not fit[0][0] else '#142', 'fit_first': line, 'parts': lead[:3]})
        return lead + [i for i, ok in zip(pool, flags) if not ok]

    @_soft(None)
    def g2_hold_note(self, found: list[Any]) -> None:
        cat_key = self.category_key()
        tied = {n for pair in self.bound for n in pair}
        fit = [(line, b[0]) for line, _, _, b in found if cat_key and self.owner_of(str((self.rows.get(line) or {}).get(cat_key) or '')) in tied]
        proved = [(line, b[0]) for line, _, _, b in found if b[0] in self.g2_proved]
        if fit:
            pass
        if proved:
            pass

    def g2_alts(self, number: int) -> list[list[str]]:
        refs = {m for _, m in self.refs}
        found = (self.g2_split_or(need.partition(':')[2]) for n, need in self.needs_now() if n == number and ':' in need and need not in refs)
        return [alts for alts in found if alts]

    def g2_label_words(self, number: int) -> list[str]:
        item = self.items[number - 1]
        cat_key = self.category_key()
        counts: dict[str, int] = {}
        if cat_key:
            for row in self.rows.values():
                label = str(row.get(cat_key) or '')
                if label and self.owns(item, label):
                    counts[label] = counts.get(label, 0) + 1
        if counts:
            picks = [k for k in (self.g2_lab(i, cat_key) for i in self.cart_ids()) if k in counts]
            picks = picks or [k for k in counts if _words(k) == _words(item.shelf or '')]
            label = picks[0] if picks else max(sorted(counts), key=counts.get)
        else:
            label = item.shelf or item.name
        return [w for w in re.findall('[a-z0-9]+', label.lower()) if w not in {'and', 'or', 'the', 'for', 'with', 'of'}]

    def g2_walk(self, number: int, tool: str, base: dict[str, Any], field: str, query: str, room: int, rule: str, pages: int, values: list[str], forms: dict[str, list[str]], tried: set[str]) -> tuple[int, int] | None:
        low = query.lower()
        key = (number, ' '.join(low.split()), rule)
        state = self.g2_walked.get(key)
        if state == 'done' or (state is None and rule != 'rows' and low in tried):
            return (0, 0)
        tried.add(low)
        args = self.g2_args(tool, base, {field: query})
        if args is None:
            return None
        holds = bool(values) and self.g2_value_hold(query, values, forms)
        spent = gained = 0
        marks: list[str] = []
        state, to_end = 'done', False
        while not self.finished:
            if self.clock() > HUNT_BY + HUNT_GRACE:
                state = 'room'
                break
            mark = self.call_mark(tool, args)
            if mark in marks:
                break
            marks.append(mark)
            new = None
            if mark not in self.read_calls:
                if spent >= room and not (to_end and self.g2_room_now() > 0):
                    state = 'room'
                    break
                count = self.rows_of_item(number)
                spent += 1
                ok, seen = self.g2_fetch(tool, args)
                if not ok:
                    break
                new = self.rows_of_item(number) - count
                gained += new
            else:
                seen = self.read_calls[mark]
            rows = self.records_in(seen)
            if holds:
                self.value_rows.update(i for i, _ in rows)
            if rows and rule == 'rows' and self.g2_shelf_share(rows, number) < G2_SHELF_SHARE:
                break
            page = self.paging(tool, seen)
            more = bool(page) and page[3] is not None
            if more and rows and holds and rule == 'new' and len(marks) == 1:
                reach = self.g2_reach(tool, seen)
                if reach:
                    rest = -(-(min(page[0], reach) - len(rows)) // len(rows))
                    if 0 < rest <= G2_TO_END:
                        to_end, pages = True, max(pages, rest + 1)
            if not more or len(marks) >= pages:
                break
            if rule == 'rows':
                if not rows:
                    break
            elif new is not None and (new < 1 and not to_end if rule == 'new' else rule == 'plain' and new < self.g2_page_new() and page[0] > HUNT_WHOLE):
                break
            args = self.g2_args(tool, args, {page[2]: page[3]})
            if args is None:
                break
        self.g2_walked[key] = state
        return (spent, gained)

    @_soft((0, 0))
    def g2_hunt_more(self, number: int, tool: str, base: dict[str, Any], field: str, room: int, stem: str, values: list[str], forms: dict[str, list[str]], tried: set[str]) -> tuple[int, int]:
        if G2_ON:
            self.g2_no_code.pop(number, None)
        if not G2_ON or not stem or room <= 0:
            return (0, 0)
        low = stem.lower()
        cap = min(room, max(2, int(room * G2_ALT_SHARE)))
        label = self.g2_label_words(number)
        kept = [v for v in values if v.lower() in low]
        steps = []
        for alt in [a for group in self.g2_alts(number) for a in group][:G2_ALT_SEARCHES]:
            words: dict[str, str] = {}
            for word in ' '.join(kept + [alt] + label).split():
                words.setdefault(word.lower(), word)
            steps.append((' '.join(words.values()), 'plain', G2_ALT_PAGES))
        plain = values if all(v.lower() in low for v in values) else [v for v in values if not _codes(v)]
        alone = ' '.join(plain)
        steps += [(alone, 'new', G2_ALONE_PAGES), (stem, 'rows', G2_DEEP_PAGES)]
        spent = gained = 0
        for query, rule, pages in steps:
            limit = (cap if rule == 'plain' else room) - spent
            if limit <= 0 or self.finished:
                continue
            if (rule == 'new' and (len(plain) < 2 or alone.lower() == low)) or (rule == 'rows' and self.g2_mode == 'after'):
                continue
            got = self.g2_walk(number, tool, base, field, query, limit, rule, pages, values, forms, tried)
            if got is None:
                break
            spent, gained = spent + got[0], gained + got[1]
        return (spent, gained)

    @staticmethod
    def g2_size_of(text: str, titles: list[str]) -> str:
        hits = [h for h in re.finditer(G2_SIZE, text) if not re.fullmatch(G2_NOT_UNIT, h.group(3), re.I) and not re.fullmatch('(?:19|20)\\d\\d', h.group(1))]
        for hit in hits:
            pattern = re.compile('(?<![\\w.,])(\\d+)\\s?' + re.escape(hit.group(3)) + '\\b(?![.,]\\d)', re.I)
            if len({m.group(1) for t in titles for m in pattern.finditer(t)}) >= G2_UNIT_NUMBERS:
                return hit.group(0)
        return ''

    def g2_sizes(self, number: int) -> list[str]:
        title, cat_key = self.title_key(), self.category_key()
        if not title:
            return []
        titles, priced = self.g2_shelf_sizes(number, title, cat_key)
        found: dict[str, str] = {}
        for _, ident in sorted(priced)[:G2_SIZE_ROWS]:
            size = self.g2_size_of(str((self.rows.get(ident) or {}).get(title) or ''), titles)
            if size:
                found.setdefault(size.lower().replace(' ', ''), size)
        return list(found.values())

    @_soft(list)
    def g2_sizes_next(self, number: int, stem: str, tried: set[str]) -> list[str]:
        if not G2_ON:
            return []
        done = self.g2_sizes_tried.setdefault(number, set())
        low = stem.lower()
        sizes = [s for s in self.g2_sizes(number) if not (s.lower() in low or s.lower().replace(' ', '') in done or f'{s} {stem}'.strip().lower() in tried)]
        done.update(s.lower().replace(' ', '') for s in sizes[:1])
        return sizes

    @_soft('')
    def g2_cart_sweep(self, later: list[dict[str, Any]]) -> str:
        self.g2_note_removed()
        self.g2_cart_budget = self.budget
        swapped = self.g2_add_swap(later)
        if swapped:
            return swapped + self.g2_cart_sweep(later)
        if not G2_ON or self.g2_swept_twice or self.finished or self.brief.get('pick') != 'cheapest':
            return ''
        if self.buys or self.hunts or self.clock() > HUNT_BY or not self.price_key:
            return ''
        if self.roles.get('cart') in [(c.get('function') or {}).get('name') for c in later]:
            return ''
        cat_key = self.category_key()
        lines = [i for i in self.cart_ids() if not self.sold_out(i)]
        if not lines:
            return ''
        count = len(self.items)
        held = sorted({self.g2_owner(i, cat_key) for i in lines} - {0}) if cat_key else []
        whole = len(held if cat_key else lines) >= count
        if not whole and (self.clock() < G2_EARLY_PARTIAL or not held or self.g2_swept):
            return ''
        left_out = [n for n in range(1, count + 1) if n not in self.g2_swept_items]
        if self.g2_swept and not (whole and left_out):
            return ''
        plan = self.value_template()
        if not plan:
            return ''
        room = min(HUNT_STEPS, self.g2_room_now())
        if room < 3:
            read = self.g2_pool_finish() if whole else 0
            return '' if not read else f'\n[Cairn paged through the rest of the searches that carry every requirement value of an item: {read} more pages, one step each. Their cheapest rows are listed below, after the cart lines.]\n' + self.below_cart()
        self.g2_swept_twice, self.g2_swept = self.g2_swept, True
        if whole:
            numbers = left_out
            self.g2_swept_items.update(left_out)
        else:
            numbers = [n for n in range(1, count + 1) if n not in held] + held
            self.g2_swept_items.update(held)
        if self.max_steps <= G2_SHORT_TASK and not self.finished:
            self.g2_list_cheaper(lines)
            if self.g2_dropped_new():
                return ''
            room = min(room, self.g2_room_now())
            room = room if room >= 3 else 0
        tool, base, field = plan
        share = max(3, room // max(1, len(numbers)))
        spent = fresh = 0
        self.g2_narrow = True
        try:
            for number in numbers:
                if self.finished or spent >= room:
                    break
                used, gained = self.hunt_item(number, tool, base, field, min(share, room - spent))
                spent, fresh = spent + used, fresh + gained
        finally:
            self.g2_narrow = False
        saved = (set(self.cheaper_marks), self.cheap_holds, set(self.cheap_marks))
        read = [] if self.finished else self.cheaper_rows()
        cheap = '' if self.finished else self.cheaper_fit_hint()
        self.cheaper_marks, self.cheap_holds, self.cheap_marks = saved
        if not (spent or read or cheap):
            return ''
        parts = [f'\n[Right after this cart call Cairn looked for a lower price: {spent} more searches (one step each) showed {fresh} more rows.]']
        if read:
            parts.append("Attributes Cairn read of these cheaper listings (one step each):\n" + '\n'.join(read))
        if cheap:
            parts.append(cheap)
        unproven = self.g2_unproven([r.split(':', 1)[0].strip() for r in read])
        if unproven:
            parts.append("[Cairn] These are no swap proposals: their records lack what the record of the cart line shows: " + '; '.join(unproven) + '.')
        below = self.below_cart()
        if below:
            parts.append(below)
        return '\n'.join(parts)

    @_soft('')
    def g2_add_swap(self, later: list[dict[str, Any]]) -> str:
        if not G2_ON or self.finished or not self.price_key or self.brief.get('pick') != 'cheapest':
            return ''
        cart_tool, cat_key = self.roles.get('cart'), self.category_key()
        if not (cart_tool and cat_key) or cart_tool in [(c.get('function') or {}).get('name') for c in later]:
            return ''
        lines = self.cart_ids()
        fresh = set(lines) - self.g2_add_seen
        self.g2_add_seen.update(lines)
        swaps = {line: new for line, new in (self.g2_cheaper_swaps(False).items() if fresh else ()) if line in fresh and self.g2_firm(line, new)}
        if not swaps:
            return ''
        held = {self.g2_owner(i, cat_key) for i in lines}
        was = {line: self.price_of(line) for line in swaps}
        if not self.g2_apply_swaps(swaps, 'G2-add-swap', G2_ADD_KEEP + 2 * sum(n not in held for n in range(1, len(self.items) + 1))):
            return ''
        now = self.cart_ids()
        self.g2_add_seen.update(now)
        made = '; '.join(f'{a} (at {was[a]:g}) -> {b} at {self.price_of(b):g}' for a, b in swaps.items() if a not in now and b in now)
        return '' if not made else '\n[Cairn] With the cheapest as the pick rule, Cairn replaced the line just added by a cheaper listing of the same category that it had already read and whose record shows every requirement in force (the cart calls are done): ' + made + '. Keep that line unless its record breaks a requirement. Cart now: ' + self.cart_text()

    @_soft(False)
    def g2_firm(self, line: str, new: str) -> bool:
        number = self.owner_of(self.g2_lab(line, self.category_key()))
        mine = [need for n, need in self.needs_now() if n == number and not self.g2_stock_need(need)]
        if not (number and mine):
            return False
        record = self.full.get(new) or {}
        fresh_block = _fact_block(record) or {}
        old_block = _fact_block(self.full.get(line) or {}) or {}
        texts = [str(v) for v in record.values() if isinstance(v, str)] + [str(v) for v in fresh_block.values()]
        token = self.g2_tokens
        for need in mine:
            prop, _, value = (part.strip() for part in need.partition(':'))
            alts = [token(a) for a in self.g2_split_or(value) or [value] if token(a)]
            got = [str(fresh_block[k]) for k in self.g2_prop_keys(fresh_block, prop)]
            if not alts or not self.shows_need(new, need):
                return False
            if not got and self.g2_prop_keys(old_block, prop):
                return False
            if got:
                fine = all(any(a <= token(v) for a in alts) for v in got)
            else:
                fine = any(a <= token(t) for a in alts for t in texts)
            if not fine:
                return False
        return True

    @_soft(None)
    def g2_note_removed(self) -> None:
        held = {i for i in self.cart_ids() if (self.held_units(i) or 0) > 0}
        gone = self.g2_last_cart - held
        self.g2_removed, self.g2_last_cart = (self.g2_removed | gone) - held, held

    @_soft(False)
    def g2_forced_swaps(self) -> bool:
        if self.g2_forced or not G2_ON or self.finished or self.brief.get('pick') != 'cheapest':
            return False
        self.g2_forced = True
        self.g2_note_removed()
        return self.g2_apply_swaps(self.g2_cheaper_swaps(False), '#144', 0)

    def g2_cheaper_swaps(self, dropped: bool) -> dict[str, str]:
        cart_tool, cat_key = self.roles.get('cart'), self.category_key()
        cart = self.cart_ids()
        if not (cart_tool and cat_key and cart) or not set(cart) <= set(self.cart_lines):
            return {}
        prices = {i: self.price_of(i) for i in cart}
        tied = {n for pair in self.bound for n in pair}
        needs = self.needs_now()
        kind_of = lambda i: str((self.rows.get(i) or self.full.get(i) or {}).get(cat_key) or '').strip().lower()
        swaps: dict[str, str] = {}
        for line in cart:
            label = self.g2_lab(line, cat_key)
            number, kind, low = self.owner_of(label), label.strip().lower(), prices[line]
            if low is None or not kind or not number or number in tied or self.sold_out(line) or (line in self.price_held and not self.price_hold_broken()):
                continue
            mine = [need for n, need in needs if n == number and not self.g2_stock_need(need)]
            taken = set(cart) | set(swaps.values())
            options = [(ident, self.price_of(ident)) for ident in (list(self.rows) if dropped and not mine else list(self.full)) if ident not in taken and (dropped or ident not in self.g2_removed) and self.buyable(ident) and kind_of(ident) == kind]
            best = None
            for ident, cost in options:
                if cost is not None and cost < low and all(self.shows_need(ident, need) for need in mine):
                    best, low = ident, cost
            if best is not None:
                swaps[line] = best
        return swaps

    def g2_apply_swaps(self, swaps: dict[str, str], fix: str, spare: int, reserve: int | None=None) -> bool:
        cart_tool, cart = self.roles.get('cart'), self.cart_ids()
        if not (swaps and cart_tool):
            return False
        units = {i: self.cart_lines.get(i) or 1 for i in cart}
        after = {swaps.get(i, i): n for i, n in units.items()}
        budget = self.budget
        if isinstance(budget, (int, float)) and all(self.price_of(i) is not None for i in cart):
            costs = [(self.price_of(i) or 0.0, n) for i, n in after.items()]
            each = self.brief.get('budget_scope') == 'each'
            if (any(c > budget + 1e-09 for c, _ in costs) if each else sum(c * n for c, n in costs) > budget + 1e-09):
                return False
        whole_calls = self.cart_calls(after, list(swaps))
        if not whole_calls:
            return False
        array = len(whole_calls) == 1 and any(isinstance(v, list) for v in whole_calls[0].values())
        batches = [(list(swaps.items()), whole_calls)] if array else [([(line, new)], add + drop) for line, new in swaps.items() for add, drop in [(self.cart_calls({new: units[line]}, []), self.cart_calls({}, [line]))] if add and drop]
        made: list[tuple[str, str]] = []
        for pairs, calls in batches:
            need = len(calls) + (0 if array else 1) + (self.tail() + spare if reserve is None else reserve)
            if self.finished or need > self.left():
                break
            done = self.g2_cart_run(cart_tool, calls)
            if done < len(calls):
                self.trace.append({'kind': 'd6', 'fix': fix, 'forced_swap_failed': pairs, 'calls_done': done})
                for call in (self.cart_calls({}, [pairs[0][1]]) or [])[:1] if done and not array and not self.finished else []:
                    call = self.g2_args(cart_tool, call)
                    reply = None if call is None or self.g2_spare() <= 0 else self.act(cart_tool, call)
                    if reply is not None:
                        self.note_cart(cart_tool, call)
                        self.observe(cart_tool, reply.get('observation'))
                break
            made += pairs
        if made:
            self.trace.append({'kind': 'd6', 'fix': fix, 'forced_swaps': made, 'proved_by_or': [n for _, n in made if n in self.g2_proved]})
        return bool(made)

    @_soft(list)
    def g2_unproven(self, ids: list[str]) -> list[str]:
        cat_key = self.category_key()
        refs = {m for _, m in self.refs}
        cart = self.cart_ids()
        owners = {i: self.g2_owner(i, cat_key) for i in cart}
        out = []
        for ident in ids:
            number = self.g2_owner(ident, cat_key)
            if not number or ident not in self.full:
                continue
            lines = [i for i in cart if owners[i] == number]
            checks = [need for n, need in self.needs_now() if n == number and ':' in need and need not in refs and not re.search(CHEAP_LIMIT, need.partition(':')[2].lower())]
            missing = [need for need in checks if not self.shows_need(ident, need) and any(self.shows_need(i, need) for i in lines)]
            if missing:
                out.append(f"{ident} (no {', '.join(missing[:2])})")
        return out[:4]

    @_soft(0)
    def g2_size_first(self, number: int, tool: str, base: dict[str, Any], field: str, query: str, values: list[str], forms: dict[str, list[str]], rows: list[Any], room: int, tried: set[str]) -> int:
        if not G2_ON or room <= 0 or (number, tuple(values)) in self.hunt_stem or self.clock() > HUNT_BY + HUNT_GRACE:
            return 0
        early = self.g2_size_early.setdefault(number, 0)
        title = self.title_key()
        if early >= G2_SIZE_ROWS or not title:
            return 0
        titles, priced = self.g2_shelf_sizes(number, title, self.category_key())
        fresh = set(self.seen_order[-len(rows):]) & {r for r, _ in rows} if rows else set()
        low = min(priced)[0] if priced else None
        here = next((i for p, i in priced if p == low and i in fresh), None)
        if here is None:
            return 0
        size = self.g2_size_of(str((self.rows.get(here) or {}).get(title) or ''), titles)
        done = self.g2_sizes_tried.setdefault(number, set())
        text = f'{size} {query}'.strip()
        if size and size.lower().replace(' ', '') not in done and size.lower() not in query.lower() and text.lower() not in tried:
            done.add(size.lower().replace(' ', ''))
            self.g2_size_early[number] = early + 1
            got = self.g2_walk(number, tool, base, field, text, room, 'plain', G2_SIZE_PAGES, values, forms, tried)
            return got[0] if got else 0
        return 0

    @_soft(None)
    def g2_tries(self, number: int, values: list[str], noun: str, tries: list[str]) -> list[str] | None:
        if not G2_ON or not values:
            return None
        whole = self.g2_shelf_stem(number, values, tries)
        if whole:
            tries = [whole, *(q for q in tries if q.lower() != whole.lower())]
        plain = [v for v in values if not _codes(v)]
        if plain and len(plain) < len(values):
            head = tries[:1]
            extra = [q for q in dict.fromkeys((' '.join(plain + [noun]).strip(), ' '.join(plain))) if q and q not in head]
            self.g2_no_code[number] = extra
            return head + extra + [q for q in tries[1:] if q not in extra]
        return tries if whole else None
    def g2_shelf_label(self, number: int) -> str:
        cat_key = self.category_key()
        if not cat_key or not number or number > len(self.items):
            return ''
        item = self.items[number - 1]
        carted = {label for label in (self.g2_lab(i, cat_key).strip() for i in self.cart_ids()) if label and self.owner_of(label) == number}
        if carted:
            return carted.pop() if len(carted) == 1 else ''
        names = [r for r in (_roots(item.name), _roots(item.shelf or '')) if r]
        labels = {str(row.get(cat_key) or '').strip() for row in self.rows.values()}
        exact = [label for label in labels if label and _roots(label) in names]
        return exact[0] if len(exact) == 1 else ''

    def g2_shelf_share(self, rows: list[tuple[str, dict[str, Any]]], number: int) -> float:
        cat_key, shelf = self.category_key(), self.g2_shelf_label(number)
        if not (cat_key and shelf and rows):
            return 1.0
        same = [r for _, r in rows if _roots(str(r.get(cat_key) or '')) == _roots(shelf)]
        return len(same) / len(rows)

    @_soft('')
    def g2_shelf_stem(self, number: int, values: list[str], tries: list[str]) -> str:
        plan = self.value_template()
        if not (plan and values and tries and tries[0]) or not self.g2_shelf_label(number):
            return ''
        tool, field, head = plan[0], plan[2], tries[0]
        forms = self.value_forms(number)
        first = self.g2_tokens(head)
        reads = []
        for mark, (name, args) in list(self.read_args.items()):
            query = args.get(field)
            if name == tool and isinstance(query, str) and self.g2_first_page(name, args):
                rows = self.records_in(self.read_calls.get(mark))
                if len(rows) >= 3:
                    reads.append((self.g2_shelf_share(rows, number), query))
        floor = max((s for s, q in reads if s < G2_SHELF_SHARE and first <= self.g2_tokens(q)), default=None)
        if floor is None:
            return ''
        good = [(s, q) for s, q in reads if s >= G2_SHELF_SHARE and s > floor and self.g2_value_hold(q, values, forms) and q.lower() != head.lower()]
        return max(good, key=lambda g: g[0])[1] if good else ''

    def g2_page_new(self) -> int:
        return 1 if self.g2_mode == 'after' else HUNT_PAGE_NEW

    @_soft(0)
    def g2_unread_first(self, tool: str, room: int) -> int:
        if not G2_ON or self.clock() > HUNT_BY:
            return 0
        spare = self.g2_room_now() - room
        if spare < G2_UNREAD_SPARE:
            return 0
        wanted: dict[int, set[str]] = {}
        for n in range(1, len(self.items) + 1):
            words = {w for value, _ in self.value_words(n) for w in _value_tokens(value)}
            if words:
                wanted[n] = words
        if not wanted:
            return 0
        count = len(self.rows)
        self.unread_pages(tool, wanted, min(G2_UNREAD_PAGES, spare))
        return len(self.rows) - count

    @_soft(None)
    def g2_shows_limit(self, ident: str, record: dict[str, Any], prop: str, value: str, need: str) -> str | None:
        if not (G2_ON and prop and value) or need in [n for _, n in self.refs]:
            return None
        neg = re.match(G2_NOT, ' '.join(value.lower().split()))
        codes = _codes(value)
        if not (neg or codes):
            return None
        block = _fact_block(record) or {}
        keys = self.g2_prop_keys(block, prop)
        if not neg:
            index = self.fit_index()
            fits = self.fit_set(ident, index) | set(_codes(' '.join(str(block[k]) for k in keys)))
            bars = (index['marks'].get(ident) or {}).get('bars') or []
            if any(_code_hit(p, c) for c in codes for p in bars) or not all(any(_code_hit(p, c) for p in fits) for c in codes):
                return ''
            return 'its own text covers ' + ', '.join(c.upper() for c in codes)
        rest = neg.group(1).strip(' .')
        low = rest.lower()
        if re.search(CHEAP_LIMIT, low) or re.search('\\bthan\\b', low):
            return None
        alts = [_roots(a) for a in self.g2_split_or(rest) or [rest] if _roots(a)]
        if not alts:
            return None
        held = [(k, str(block[k])) for k in keys if str(block[k]).strip() and str(block[k]).strip().lower() not in NO_NAME]
        if not held or any(a <= _roots(v) for a in alts for _, v in held):
            return ''
        return f'{held[0][0]}={held[0][1][:60]} (not {rest[:30]})'

    @_soft('')
    def g2_dropped_new(self) -> bool:
        drops = sum(len(item.dropped) for item in self.items)
        return G2_ON and self.brief.get('pick') in ('cheapest', 'any') and bool(self.cart_ids()) and drops > self.g2_repick_drops

    def g2_after_refusal(self) -> str:
        drops = sum(len(item.dropped) for item in self.items)
        looser = drops > self.g2_repick_drops
        budget = self.budget
        lines = self.cart_ids()
        total = sum((self.price_of(i) or 0.0) * (self.cart_lines.get(i) or 1) for i in lines)
        rebudgeted = self.g2_cart_budget is not None and budget != self.g2_cart_budget and isinstance(budget, (int, float)) and not isinstance(budget, bool) and self.brief.get('budget_scope') != 'each' and total > budget + 1e-09
        text = ''
        if G2_ON and (looser or rebudgeted) and self.brief.get('pick') in ('cheapest', 'any') and not self.finished and lines:
            self.g2_repick_drops, self.g2_cart_budget = drops, budget
            self.g2_note_removed()
            if self.g2_cap_plan() is None:
                if looser:
                    self.g2_fresh_look()
                self.g2_open_cheaper()
            swaps = self.g2_cheaper_swaps(True)
            unread = sum(1 for b in swaps.values() if b not in self.full)
            if self.g2_apply_swaps(swaps, '#173-repick', 0, 1 + unread):
                made = '; '.join(f'{a} -> {b} at {self.price_of(b):g}' for a, b in swaps.items() if b in self.cart_ids())
                text = '\n[Cairn] The request changed at the store, and Cairn already re-picked the cart with its own cart calls: ' + made + '. That is the cheapest listing seen whose record shows every requirement still in force, within the budget now in force. Check out now; no further cart change is needed for this.'
            self.g2_note_removed()
        return text + self.g2_after_refusal_hunt()

    def g2_open_cheaper(self) -> int:
        cat_key = self.category_key()
        if not cat_key:
            return 0
        cart = self.cart_ids()
        shelf = lambda i: self.g2_lab(i, cat_key).strip().lower()
        picks: list[str] = []
        for line in cart:
            label, price = shelf(line), self.price_of(line)
            number = self.owner_of(label)
            if not label or price is None or not any(n == number and not self.g2_stock_need(need) for n, need in self.needs_now()):
                continue
            top = min([price] + [p for i in self.full if i not in cart and shelf(i) == label for p in [self.price_of(i)] if p is not None])
            cheaper = [(p, i) for i in self.seen_order if i not in self.full and i not in cart and shelf(i) == label and self.buyable(i) for p in [self.price_of(i)] if p is not None and p < top]
            if cheaper:
                picks.append(min(cheaper)[1])
        picks = picks[:G2_FRESH_LOOKS]
        if not picks or self.g2_spare() - 2 < len(picks):
            return 0
        start = self.step
        self.fill_facts(picks, self.tail() + 2)
        return self.step - start

    def g2_fresh_look(self) -> int:
        plan = self.value_template()
        if not plan:
            return 0
        tool, base, field = plan
        spent = 0
        for number, item in enumerate(self.items, 1):
            if spent >= G2_FRESH_LOOKS or self.finished or not item.dropped or self.g2_spare() < 4:
                continue
            values = [v for v, _ in self.value_words(number) if len(v.split()) <= 3]
            noun = self.g2_noun(item)
            have = set().union(*(_roots(v) for v in values))
            call = self.g2_args(tool, base, {field: ' '.join(values + [noun] if _roots(noun) - have else values)})
            marks: set[str] = set()
            while call is not None:
                mark = self.call_mark(tool, call)
                if mark not in self.read_calls or mark in marks:
                    break
                marks.add(mark)
                page = self.paging(tool, self.read_calls[mark])
                call = self.g2_args(tool, call, {page[2]: page[3]}) if page and page[3] is not None else None
            if call is None or self.call_mark(tool, call) in marks:
                continue
            spent += 1
            if self.g2_run(tool, call) is None:
                break
        return spent

    @_soft('')
    def g2_after_refusal_hunt(self) -> str:
        if not G2_ON or self.finished or self.g2_looks >= G2_AFTER_LOOKS or self.brief.get('pick') != 'cheapest':
            return ''
        drops = sum(len(item.dropped) for item in self.items)
        dropped_now = drops > self.g2_drop_count
        spare = self.g2_spare()
        walkable = dropped_now and spare - G2_WALK_SWAP >= 2
        if (spare <= G2_AFTER_LEFT and not walkable) or self.clock() > HUNT_BY + HUNT_GRACE or not self.price_key:
            return ''
        cat_key = self.category_key()
        owner = lambda i: self.g2_owner(i, cat_key)
        cart = self.cart_ids()
        sold = [i for i in cart if self.sold_out(i)]
        state = _dump([self.needs_now(), sorted(sold), sorted(cart)])
        if not (dropped_now or sold or not cart) or state == self.g2_look_mark:
            return ''
        plan = self.value_template()
        room = min(G2_AFTER_STEPS, spare - G2_AFTER_KEEP - len(self.items))
        if not plan or (room < 2 and not (walkable and cart)):
            return ''
        tool, base, field = plan
        held = {owner(i) for i in cart if not self.sold_out(i)}
        lost = {owner(i) for i in sold}
        numbers = [n for n, item in enumerate(self.items, 1) if (dropped_now and item.dropped) or n in lost or n not in held] or list(range(1, len(self.items) + 1))
        self.g2_looks += 1
        self.g2_drop_count, self.g2_look_mark = drops, state
        spent = fresh = 0
        if dropped_now and cart:
            rows0, step0 = len(self.rows), self.step
            self.g2_keep = G2_WALK_SWAP
            try:
                self.g2_list_cheaper([i for i in cart if owner(i) in numbers and not self.sold_out(i)], walk=True)
            finally:
                self.g2_keep = 0
            spent, fresh = self.step - step0, len(self.rows) - rows0
            room -= spent
        share = max(2, room // len(numbers))
        used = 0
        self.g2_mode = 'after'
        try:
            for number in numbers:
                if used >= room or self.finished:
                    break
                took, gained = self.hunt_item(number, tool, base, field, min(share, room - used))
                used, fresh = used + took, fresh + gained
        finally:
            self.g2_mode = ''
        spent += used
        marks = set(self.cheaper_marks)
        read = self.cheaper_rows() if cart and not self.finished else []
        self.cheaper_marks = marks
        cost = lambda i: self.price_of(i) or 0.0
        maybe = sorted((i for i in self.seen_order if owner(i) in numbers and (i in cart or self.buyable(i)) and self.price_of(i) is not None), key=cost)
        rivals = [j for j in maybe if j not in cart]
        kept = [i for i in cart if i in maybe and all(owner(j) != owner(i) or cost(j) >= cost(i) for j in rivals)]
        parts = [f'\n[After this refusal Cairn searched once more under the requirements now in force: {spent} searches (one step each) showed {fresh} more rows.]']
        if read:
            parts.append("\nAttributes Cairn read of these cheaper listings (one step each):\n" + '\n'.join(read))
        if maybe:
            tags = []
            for i in maybe[:G2_AFTER_LIST]:
                tag = (' (in the cart: keep it)' if i in kept else ' (in the cart)') if i in cart else ' (read)' if i in self.full else ''
                tags.append(f'{i} at {self.price_of(i):g}{tag}')
            parts.append('\n[Cairn] Cheapest first at current prices, the seen listings of ' + ', '.join(self.items[n - 1].name for n in numbers) + ' that may fit now: ' + ', '.join(tags) + '.')
        if kept and len(kept) >= len({owner(i) for i in cart if owner(i) in numbers}):
            parts.append(' The cheapest of these is already in the cart: keep it and check out.')
        else:
            parts.append(' Pick again by the pick rule among every listing that now fits (the requirements in force are those of the ledger), then check out.')
        return ''.join(parts)
    @_soft(None)
    def g2_text_first(self, line: str, number: int, pool: list[str]) -> list[str] | None:
        values = [v for v, _ in self.value_words(number) if _roots(v)] if number else []
        if not (values and pool):
            return None
        tokens = {w for v in values for w in _value_tokens(v)}
        worded = {i for mark, (_, args) in list(self.read_args.items()) if tokens & _text_words(' '.join(v for v in args.values() if isinstance(v, str))) for i, _ in self.records_in(self.read_calls.get(mark))}
        wanted = [_roots(v.replace('/', ' ')) for v in values]
        flags = [i in worded or all(w <= _roots(' '.join(str(v) for v in (self.rows.get(i) or {}).values() if isinstance(v, str)).replace('/', ' ')) for w in wanted) for i in pool]
        good = [i for i, ok in zip(pool, flags) if ok]
        if not good or pool[:len(good)] == good:
            return None
        return good + [i for i, ok in zip(pool, flags) if not ok]

    def g2_cap_plan(self) -> tuple[str, dict[str, Any], str, str] | None:
        plan = self.cap_template()
        if plan is not None or self.g2_cap_bad:
            return plan
        if self.g2_cap_trial:
            return self.g2_cap_trial
        busy = {self.roles.get(r) for r in ('cart', 'buy', 'refuse', 'ask')}
        found = []
        for tool, schema in self.schemas.items():
            props = {k: v for k, v in ((schema or {}).get('properties') or {}).items() if isinstance(v, dict)}
            shelves = [k for k, v in props.items() if 'string' in _kinds(v) and 'enum' not in v and re.search(SHELF_ARG, _snake(k), re.I)]
            numbers = [k for k, v in props.items() if {'integer', 'number'} & set(_kinds(v)) and not (re.search(CAP_NOT, k, re.I) or re.search(CAP_LOW, _snake(k), re.I))]
            if tool not in busy and len(shelves) == 1 == len(numbers):
                found.append((tool, numbers[0]))
        if len(found) != 1:
            return None
        tool, key = found[0]
        known = self.cap_keys
        self.cap_keys = lambda name: [key] if name == tool else known(name)
        try:
            self.g2_cap_trial = self.cap_template()
        finally:
            del self.cap_keys
        return self.g2_cap_trial

    def g2_reach(self, tool: str, seen: Any) -> int | None:
        page = self.paging(tool, seen)
        if not page or not isinstance(page[3], int) or isinstance(page[3], bool):
            return None
        _, shown, param, nxt = page
        top = (((self.schemas.get(tool) or {}).get('properties') or {}).get(param) or {}).get('maximum')
        if isinstance(top, bool) or not isinstance(top, (int, float)):
            return None
        if nxt == shown:
            return int(top) + shown
        return int(top) * shown if nxt == 2 else None

    def g2_cut(self, tool: str, seen: Any) -> int | None:
        reach = self.g2_reach(tool, seen)
        if not reach:
            return None
        page = self.paging(tool, seen)
        return reach if page and page[1] and reach <= G2_CUT_PAGES * page[1] else None

    def g2_cap_call(self, tool: str, base: dict[str, Any], shelf: str, label: str, cap: str, limit: float) -> tuple[dict[str, Any], Any] | None:
        spec = ((self.schemas.get(tool) or {}).get('properties') or {}).get(cap) or {}
        whole = 'integer' in _kinds(spec) or float(limit).is_integer()
        args = self.g2_args(tool, base, {shelf: label, cap: int(limit) if whole else limit})
        if args is None:
            return None
        ok, seen = self.g2_fetch(tool, args)
        return (args, seen) if ok else None

    def g2_known_caps(self, tool: str, shelf: str, label: str, cap: str, limit: float) -> tuple[float, int, int] | None:
        want = label.strip().lower()
        found = []
        for mark, (name, args) in list(self.read_args.items()):
            value = args.get(cap)
            if name == tool and isinstance(value, (int, float)) and not isinstance(value, bool) and str(args.get(shelf) or '').strip().lower() == want:
                seen = self.read_calls.get(mark)
                page = self.paging(tool, seen)
                reach = self.g2_cut(tool, seen) if page else None
                if reach is not None and page[0] > reach:
                    found.append((float(value), page[0], reach))
        return min(found, key=lambda f: f[0]) if found else None

    def g2_band_pages(self, tool: str, args: dict[str, Any], seen: Any, tally: int, keep: int, into: list[Any] | None=None) -> int:
        read, shown = 0, len(self.records_in(seen))
        while shown < tally and self.left() > keep and not self.finished:
            page = self.paging(tool, seen)
            args = self.g2_args(tool, args, {page[2]: page[3]}) if page and page[3] is not None else None
            if args is None:
                break
            ok, seen = self.g2_fetch(tool, args, True)
            if not ok:
                break
            read += 1
            if into is not None:
                into.append(seen)
            rows = len(self.records_in(seen))
            if not rows:
                break
            shown += rows
        return read

    def g2_shelf_prices(self, label: str, top: float) -> list[float]:
        cat_key = self.category_key()
        if not cat_key:
            return []
        want = label.strip().lower()
        prices = [self.price_of(i) for i, row in self.rows.items() if str(row.get(cat_key) or '').strip().lower() == want]
        return sorted(p for p in prices if p is not None and 0 < p <= top)

    def g2_next_cap(self, label: str, hi: tuple[float, int], low: tuple[float, int] | None, reach: int) -> float:
        target = G2_WALK_FILL * reach
        top, count = hi
        if low is not None and low[1]:
            return low[0] + (target - low[1]) * (top - low[0]) / max(1, count - low[1])
        sample = self.g2_shelf_prices(label, top - 1e-09)
        if low is not None:
            above = [p for p in sample if p > low[0]]
            return above[0] if above else (max(low[0], 1.0) * top) ** 0.5
        if not sample:
            return top * target / max(1, count)
        k = target * len(sample) / max(1, count)
        if k < 1:
            return sample[0] - 1 if count > 4 * reach and sample[0] > 1 else sample[0]
        return sample[min(len(sample) - 1, int(round(k)) - 1)]

    def g2_walk_cap(self, tool: str, base: dict[str, Any], shelf: str, label: str, cap: str, limit: float, count: int, reach: int, keep: int, ceiling: float | None=None) -> tuple[dict[str, Any], Any, int, int]:
        hi, low, best = (float(limit), count), None, None
        tried: list[float] = []
        steps = 0
        while len(tried) < G2_WALK_PROBES and not self.finished and self.left() > keep:
            nxt = self.g2_next_cap(label, hi, low, reach)
            nxt = nxt if ceiling is None else min(nxt, ceiling)
            if nxt >= 2:
                nxt = float(int(nxt))
            if nxt <= 0 or nxt >= hi[0] or nxt in tried or (low is not None and nxt <= low[0]):
                break
            tried.append(nxt)
            got = self.g2_cap_call(tool, base, shelf, label, cap, nxt)
            if got is None:
                break
            steps += 1
            page = self.paging(tool, got[1])
            tally = page[0] if page else len(self.records_in(got[1]))
            if tally >= hi[1]:
                break
            if tally > reach:
                hi = (nxt, tally)
                continue
            low = (nxt, tally)
            if tally and (best is None or tally > best[2]):
                best = (*got, tally)
            if 2 * tally >= reach:
                break
        return ({}, None, 0, steps) if best is None else (*best, steps)

    def g2_aim(self, tool: str, reach: int) -> int:
        size = max((len(self.records_in(self.read_calls.get(m))) for m, (n, _) in list(self.read_args.items()) if n == tool), default=0)
        return reach if not size else min(reach, size * (1 + G2_BAND_PAGES))

    def g2_band_room(self, pages: int, late: bool=False) -> bool:
        spare = self.g2_spare() - 1
        return spare - pages >= G2_WALK_SWAP - 1 if late else spare >= (12 if pages > 2 else pages + 4)

    @_soft('')
    def g2_ceiling(self, name: str, args: dict[str, Any], observation: Any, plan: tuple[int, int, str, Any]) -> str:
        cap_plan = self.g2_cap_plan()
        if not (G2_ON and cap_plan) or cap_plan[0] != name or self.brief.get('pick') != 'cheapest':
            return ''
        tool, base, shelf, cap = cap_plan
        value, label = args.get(cap), args.get(shelf)
        if any(args.get(k) != v for k, v in base.items()) or isinstance(value, bool) or not isinstance(value, (int, float)):
            return ''
        reach = self.g2_cut(name, observation)
        if not isinstance(label, str) or not label.strip() or reach is None or plan[0] <= reach:
            return ''
        key = label.strip().lower()
        if key in self.g2_bands or self.g2_spare() - 1 < G2_CEIL_MIN or self.rushed():
            return ''
        if self.price_sorted(observation):
            runs = ([self.price_of(i) for i, _ in self.records_in(self.read_calls.get(mark))] for mark, (n, _) in list(self.read_args.items()) if n == name)
            if not any(None not in run and any(a > b for a, b in zip(run, run[1:])) for run in runs):
                return ''
        aim = min(reach, plan[1] * (1 + G2_BAND_PAGES))
        band, seen, tally, probes = self.g2_walk_cap(tool, {k: v for k, v in args.items() if k not in (shelf, cap, plan[2])}, shelf, label, cap, float(value), plan[0], aim, self.tail() + 1 + G2_CEIL_KEEP)
        if seen is None:
            return f'\n[Cairn tried lower {cap} values itself ({probes} steps), yet none of them cut the list down to {aim} listings or fewer, and the rows come in listing order rather than by price. To reach the cheapest, list with a lower {cap}.' if probes else ''
        top = float(band.get(cap) or 0)
        self.g2_bands[key] = (top, tally)
        self.paged_obs.append(seen)
        size = len(self.records_in(seen))
        need = -(-(tally - size) // max(1, size))
        pages = self.g2_band_pages(tool, band, seen, tally, self.tail() + 1, self.paged_obs) if need > 0 and self.g2_band_room(need) else 0
        found = sorted((p, i) for pg in self.paged_obs for i, _ in self.records_in(pg) if self.buyable(i) for p in [self.price_of(i)] if p is not None and p <= top)
        title = self.title_key()
        at = f'{cap}={_dump(band.get(cap))}'
        tail = ', and all of them are read here' if size * (pages + 1) >= tally else f'; the rest show with {at} and the next offsets'
        shown = '\n'.join(self.g2_row_line(p, i, title) for p, i in list(dict.fromkeys(found))[:max(2 * CHEAPER_SHOWN, aim)])
        return f'\n[Cairn stepped {cap} down itself, one step per ceiling. With {at} the store lists {tally} listings{tail}. These are the cheapest this listing can show: check them against every requirement, lowest price first.]\n' + shown

    @_soft(None)
    def g2_list_cheaper(self, cart: list[str], walk: bool=False) -> None:
        if not G2_ON or self.finished or self.brief.get('pick') != 'cheapest':
            return
        plan, cat_key = self.g2_cap_plan(), self.category_key()
        if not (plan and cat_key):
            return
        tool, base, shelf, cap = plan
        trial = plan is self.g2_cap_trial and self.cap_template() is None
        for line in cart:
            price, label = self.price_of(line), self.g2_lab(line, cat_key)
            if price is None or price < 2 or not label:
                continue
            key = label.strip().lower()
            band = self.g2_bands.get(key)
            repeat = (line, price) in self.capped and (not walk or (line, price, 'walk') in self.g2_walked_lines)
            if repeat or (band and band[0] < price and not walk):
                continue
            keep = self.tail() + (self.g2_keep or G2_PROBE_LEFT)
            if self.rushed() or self.left() <= keep:
                return
            self.capped.add((line, price))
            if walk:
                self.g2_walked_lines.add((line, price, 'walk'))
            limit = int(price) if not float(price).is_integer() else int(price) - 1
            args = self.g2_args(tool, base, {shelf: label, cap: limit})
            known = self.g2_known_caps(tool, shelf, label, cap, limit) if walk else None
            if known and args is not None:
                lowered = self.g2_walk_cap(tool, base, shelf, label, cap, known[0], known[1], self.g2_aim(tool, known[2]), keep, limit)
                if lowered[1] is not None:
                    self.g2_bands[key] = (float(lowered[0].get(cap) or 0), lowered[2])
                    self.g2_band_pages(tool, *lowered[:3], keep)
                continue
            shown, cut, pages = 0, G2_LIST_PAGES, 0
            while args is not None and pages < cut and not self.finished and self.left() > keep:
                ok, seen = self.g2_fetch(tool, args)
                if not ok:
                    break
                pages += 1
                rows = self.records_in(seen)
                shown += len(rows)
                if trial and any((self.price_of(i) or 0) > limit for i, _ in rows):
                    self.g2_cap_bad = True
                    return
                page = self.paging(tool, seen)
                reach = self.g2_cut(tool, seen) if page and rows and pages == 1 else None
                over = reach is not None and page[0] > reach
                if over and not walk:
                    break
                if over:
                    band, seen, tally, _ = self.g2_walk_cap(tool, base, shelf, label, cap, limit, page[0], min(reach, len(rows) * (1 + G2_BAND_PAGES)), keep)
                    if not seen:
                        break
                    self.g2_bands[key] = (float(band.get(cap) or 0), tally)
                    args, rows, page = band, self.records_in(seen), self.paging(tool, seen)
                    shown, cut = len(rows), pages + -(-tally // max(1, len(rows))) - 1
                elif reach is not None and walk:
                    cut = -(-page[0] // len(rows))
                if not (rows and page) or page[3] is None or page[0] <= shown:
                    break
                args = self.g2_args(tool, args, {page[2]: page[3]})

    def g2_fit_codes_of(self, number: int) -> list[str]:
        index = self.fit_index()
        if not any(self.fit_set(i, index) for i in self.item_ids(number)):
            return []
        refs = {need for _, need in self.refs}
        out: list[str] = []
        for need in [need for owner, need in self.needs_now() if owner == number and need not in refs and ':' in need]:
            fresh = [c for c in _codes(need.partition(':')[2]) if not re.fullmatch('[a-z]+ (?:19|20)\\d\\d', c)]
            out.extend([c for c in fresh if c not in out])
        return out

    @_soft('')
    def g2_fit_pages(self, name: str, args: dict[str, Any], observation: Any) -> str:
        if not G2_ON or self.finished or name != self.roles.get('search') or self.clock() > HUNT_BY + HUNT_GRACE or self.brief.get('pick') in ('cheapest', 'most', 'least'):
            return ''
        plan, cat_key = self.paging(name, observation), self.category_key()
        if not (plan and cat_key) or plan[3] is None or plan[0] <= plan[1] or self.g2_later(args.get(plan[2])):
            return ''
        count, shown, param, nxt = plan
        listed = [i for i, _ in self.records_in(observation)]
        owners = [self.g2_owner(i, cat_key) for i in listed]
        number = max(set(owners), key=owners.count, default=0)
        if not number or number in self.g2_fit_idle or 2 * owners.count(number) < len(owners) or any(self.g2_owner(i, cat_key) == number for i in self.cart_ids()):
            return ''
        codes = self.g2_fit_codes_of(number)
        fit = [('', codes)]
        plain = [_roots(v) for v, _ in self.value_words(number) if not _codes(v) and _roots(v)]
        shows = lambda i: all(w <= _roots(' '.join(str(x) for x in (self.full.get(i) or self.rows.get(i) or {}).values() if isinstance(x, (str, dict)))) for w in plain)
        covered = lambda i: self.g2_covers(i, fit)
        if not codes or any(map(covered, listed)) or any(covered(i) and self.buyable(i) and shows(i) for i in self.item_ids(number)):
            return ''
        said = _roots(' '.join(v for v in args.values() if isinstance(v, str)))
        mark = _dump({k: v for k, v in sorted(args.items()) if k != param})
        if not any(w <= said for w in plain) or mark in self.g2_fit_done:
            return ''
        before = set(self.rows)
        need = min(G2_FIT_PAGES, -(-(count - shown) // max(1, shown)))
        if self.g2_fit_used >= G2_FIT_TOTAL or self.g2_spare() - min(need, 2) - G2_FIT_OPENS < G2_FIT_KEEP:
            return ''
        self.g2_fit_done.add(mark)
        call = self.g2_args(name, args, {param: nxt})
        walked = {self.call_mark(name, args)}
        steps = 0
        for _ in range(need):
            if call is None or self.finished or self.g2_fit_used >= G2_FIT_TOTAL or self.g2_spare() - G2_FIT_OPENS <= G2_FIT_KEEP:
                break
            key = self.call_mark(name, call)
            if key in walked:
                break
            walked.add(key)
            seen = self.read_calls.get(key)
            if key not in self.read_calls:
                ok, seen = self.g2_fetch(name, call)
                if not ok:
                    break
                steps += 1
                self.g2_fit_used += 1
            if sum(1 for i in self.item_ids(number) if i not in before and covered(i)) >= G2_FIT_OPENS:
                break
            if all(self.g2_owner(i, cat_key) != number for i, _ in self.records_in(seen)):
                break
            after = self.paging(name, seen)
            call = self.g2_args(name, call, {param: after[3]}) if after and after[3] is not None else None
        cap = self.budget if isinstance(self.budget, (int, float)) else None
        hits = [i for i in self.item_ids(number) if covered(i) and self.buyable(i) and (cap is None or (self.price_of(i) or 0) <= cap)]
        hits.sort(key=lambda i: (i in before, not shows(i), float('inf') if self.price_of(i) is None else self.price_of(i)))
        opened = self.fill_facts([i for i in hits if i not in self.full][:G2_FIT_OPENS], self.tail() + len(self.items)) if hits else []
        if all(i in before for i in hits):
            self.g2_fit_idle.add(number)
        if not (steps or opened):
            return ''
        code = codes[0].upper()
        if hits:
            found = f'[Cairn] {self.items[number - 1].name} rows whose own text states a fit that covers {code}: ' + ', '.join(f'{i} at {self.price_of(i):g}' for i in hits[:4]) + '.'
        else:
            found = f'[Cairn] No row among these states a fit that covers {code}.'
        return '\n'.join([f'\n[Cairn] This page has no row that states a fit for {code}, so Cairn read {steps} further page(s) of the search, one step per page.', found, *opened])

    def g2_stock_need(self, need: str) -> bool:
        label = need.partition(':')[0] if ':' in need else ''
        stock = _roots(_words(self.stock_key)) if self.stock_key else set()
        return bool(label) and (bool(re.search(G2_STOCK_PROP, label, re.I)) or bool(stock & _roots(_words(label))))

    def g2_search_skip(self, need: str) -> bool:
        return G2_ON and (self.g2_stock_need(need) or bool(re.search(G2_REACH_IF, need.partition(':')[2], re.I)))

    @_soft(0)
    def g2_pool_finish(self) -> int:
        if not G2_ON or self.finished or self.g2_finished_pools or self.brief.get('pick') != 'cheapest' or self.clock() > HUNT_BY + HUNT_GRACE:
            return 0
        if self.hunts or min(HUNT_STEPS, self.g2_room_now()) >= 3:
            return 0
        self.g2_finished_pools = True
        plan = self.value_template()
        if not plan:
            return 0
        tool = plan[0]
        todo = []
        for number in range(1, len(self.items) + 1):
            wanted = set().union(*(_roots(v) for v, _ in self.value_words(number)))
            options = []
            for mark, (name, args) in list(self.read_args.items()) if wanted else []:
                if name == tool and wanted <= set().union(*(_roots(v) for v in args.values() if isinstance(v, str))) and self.g2_first_page(name, args):
                    got = self.g2_pool_rest(name, mark, args)
                    if got and got[0] > 0:
                        options.append(got)
            if options:
                todo.append(min(options, key=lambda o: o[0]))
        spare = self.g2_spare() - 1 - 2 * len(self.items)
        spent = 0
        for rest, call, seen in sorted(todo, key=lambda t: t[0]):
            if rest > min(spare - spent, G2_FINISH_PAGES - spent):
                continue
            walked: set[str] = set()
            while not self.finished and spent < min(G2_FINISH_PAGES, spare):
                page = self.paging(tool, seen)
                call = self.g2_args(tool, call, {page[2]: page[3]}) if page and page[3] is not None else None
                key = None if call is None else self.call_mark(tool, call)
                if key is None or key in walked:
                    break
                walked.add(key)
                ok, seen = self.g2_fetch(tool, call, True)
                if not ok:
                    break
                spent += 1
        return spent

    def g2_pool_rest(self, name: str, mark: str, args: dict[str, Any]) -> tuple[int, dict[str, Any], Any] | None:
        start = self.read_calls.get(mark)
        seen, call, walked = start, dict(args), {mark}
        page = self.paging(name, seen)
        read = len(self.records_in(seen))
        while page and page[3] is not None:
            nxt = self.g2_args(name, call, {page[2]: page[3]})
            key = None if nxt is None else self.call_mark(name, nxt)
            if key is None or key in walked or key not in self.read_calls:
                break
            walked.add(key)
            seen, call = self.read_calls[key], nxt
            page = self.paging(name, seen)
            read += len(self.records_in(seen))
        first = self.paging(name, self.read_calls.get(mark))
        if not (first and page) or page[3] is None:
            return None
        reach = self.g2_reach(name, self.read_calls.get(mark))
        return (-(-(min(first[0], reach or first[0]) - read) // max(1, first[1])), call, seen)

    def g2_log_search(self, call: dict[str, Any]) -> None:
        self.searched = [*self.searched, dict(call)][-8:]

    def g2_spare(self) -> int:
        return self.left() - self.tail()

    def g2_page_keys(self, name: str) -> set[str]:
        return {(self.shapes.get(name) or {}).get('next_arg'), self.page_args.get(name)} - {None}

    def g2_first_page(self, name: str, args: dict[str, Any]) -> bool:
        return not any(self.g2_later(args.get(key)) for key in self.g2_page_keys(name))

    @staticmethod
    def g2_tokens(text: str) -> set[str]:
        words = re.findall('[a-z0-9]+', str(text or '').lower())
        return {w[:-1] if w.endswith('s') and not w.endswith('ss') and len(w) > 3 else w for w in words}

    def g2_bare_args(self, name: str, args: dict[str, Any], ints: bool=False) -> dict[str, Any]:
        paging = self.g2_page_keys(name)
        number = lambda v: isinstance(v, int) and not isinstance(v, bool)
        return {k: v for k, v in args.items() if k not in paging and not (ints and number(v))}

    def g2_run(self, name: str, call: dict[str, Any]) -> Any:
        mark = self.call_mark(name, call)
        if mark in self.read_calls:
            return self.read_calls[mark]
        return self.g2_fetch(name, call, True)[1]

    @_soft('')
    def g2_after_search(self, name: str, args: dict[str, Any], observation: Any) -> str:
        plan = self.value_template()
        if not (G2_ON and plan) or plan[0] != name or self.finished or not isinstance(observation, dict) or _failed(observation):
            return ''
        field = plan[2]
        query = args.get(field)
        if not isinstance(query, str) or not re.search('[a-z0-9]', query, re.I):
            return ''
        notes = []
        if self.g2_first_page(name, args):
            notes = [self.g2_reach_note(name, observation), self.g2_short_values(name, args, observation), self.g2_stale(name, args, observation, field), self.g2_lead_cut(name, args, observation, field)]
        return ''.join(notes) + self.g2_twin(name, args, observation, field)

    @_soft('')
    def g2_reach_note(self, name: str, observation: Any) -> str:
        page, reach, cat_key = self.paging(name, observation), self.g2_cut(name, observation), self.category_key()
        if reach is None or not (page and cat_key) or page[0] <= reach:
            return ''
        owners = set(filter(None, (self.owner_of(str(r.get(cat_key) or '')) for _, r in self.records_in(observation))))
        if len(owners) != 1 or owners.issubset(self.g2_reach_told):
            return ''
        self.g2_reach_told.update(owners)
        count, _, param, _ = page
        top = (((self.schemas.get(name) or {}).get('properties') or {}).get(param) or {}).get('maximum')
        plan = self.g2_cap_plan() if self.brief.get('pick') == 'cheapest' else None
        lower = ''
        if plan:
            fixed = ''.join(f'{k}={_dump(v)}, ' for k, v in plan[1].items())
            lower = f', or list the shelf with {plan[0]} ({fixed}{plan[2]} = the shelf, {plan[3]} = a price), and Cairn will lower that price ceiling itself down to the cheapest set the store can show'
        return f"\n[Cairn] The store found {count} listings for this search but pages it only up to {param}={_dump(top)}, so just its first {reach} rows can be shown, in listing order rather than by price. These words cannot reach the rest: search with narrower words (another required value, or the value with its property's words){lower}."

    @_soft('')
    def g2_short_values(self, name: str='', args: dict[str, Any] | None=None, observation: Any=None) -> str:
        plan = self.value_template()
        if not (G2_ON and plan) or self.finished or self.brief.get('pick') != 'cheapest':
            return ''
        tool, base, field = plan
        cat_key = self.category_key()
        count = len(self.items)
        texts: list[str] = []
        for number in [n for n in range(1, count + 1) if n not in self.g2_short_done]:
            if cat_key:
                carted = {self.g2_owner(i, cat_key) for i in self.cart_ids()}
                open_items = sum(1 for n in range(1, count + 1) if n not in carted)
            else:
                open_items = count
            if self.g2_spare() - 1 < G2_SHORT_FLOOR + 2 * open_items:
                return '\n'.join(texts)
            calls = [(name, args or {}, observation)] if name else [(t, a, self.read_calls.get(m)) for m, (t, a) in list(self.read_args.items())]
            for n, need in self.needs_now():
                label, _, value = (part.strip() for part in need.partition(':'))
                if n != number or not (label and value) or len(value) > G2_SHORT_CHARS or not re.search('[a-z0-9]', value, re.I) or need in [m for _, m in self.refs]:
                    continue
                words = re.findall('[a-z0-9]+', label.lower())
                for t, a, seen in calls:
                    page = None if seen is None else self.paging(t, seen)
                    reach = self.g2_cut(t, seen) if page else None
                    said = _text_words(str(a.get(field) or '')) if t == tool else set()
                    if reach is not None and page[0] > reach and value.lower() in said and not set(words) <= said:
                        break
                else:
                    continue
                self.g2_short_done.add(number)
                found = None
                for query in [q for q in dict.fromkeys((f'{value} {label}', f'{value} {words[0]}' if words else '')) if q.strip()]:
                    call = self.g2_args(tool, base, {field: query})
                    if call is not None and self.call_mark(tool, call) not in self.read_calls:
                        seen = self.g2_run(tool, call)
                        if seen is not None and self.records_in(seen):
                            found = (query, call, seen)
                            break
                if found:
                    query, call, seen = found
                    self.g2_log_search(call)
                    key = self.category_key()
                    mine = lambda i: bool(key) and self.g2_owner(i, key) == number
                    fits = [p for i in self.full if mine(i) for p in [self.price_of(i)] if p is not None and all(self.shows_need(i, m) for k, m in self.needs_now() if k == number)]
                    top = min(fits, default=float('inf'))
                    new = sorted((i for i, _ in self.records_in(seen) if mine(i) and i not in self.full and self.buyable(i) and (self.price_of(i) or float('inf')) < top), key=lambda i: (self.price_of(i) or 0.0, i))
                    opened = self.fill_facts(new[:1], self.tail() + 1 + G2_SHORT_FLOOR) if new else []
                    texts.append(f'[Cairn] A value as short as {value!r} appears in many unrelated listings, so Cairn ran the search {query!r} (one step):\n' + self.show(seen) + ''.join('\n' + o for o in opened))
                break
        return '\n' + '\n'.join(texts) if texts else ''

    @_soft('')
    def g2_stale(self, name: str, args: dict[str, Any], observation: Any, field: str) -> str:
        rows = [i for i, _ in self.records_in(observation)]
        cat_key = self.category_key()
        if not (rows and cat_key) or self.g2_spare() <= SHORT_KEEP:
            return ''
        here = self.call_mark(name, args)
        listed = {i for mark, seen in self.read_calls.items() if mark != here for i, _ in self.records_in(seen)}
        owners = {self.g2_owner(i, cat_key) for i in rows}
        if len(owners) != 1 or 0 in owners or not listed.issuperset(rows):
            return ''
        number = next(iter(owners))
        if number in self.g2_stale_items or any((self.held_units(i) or 0) > 0 and self.g2_owner(i, cat_key) == number for i in self.cart_ids()):
            return ''
        item = self.items[number - 1]
        noun = self.g2_noun(item)
        text = args[field]
        squeezed = re.sub('[\\s-]+', '', text.lower())
        plain = [v for v, _ in self.value_words(number)]
        pointed = {need for _, need in self.refs}
        queries = []
        for n, need in self.needs_now():
            if n != number or need in pointed or ':' not in need:
                continue
            label, value = (part.strip() for part in need.split(':', 1))
            edge = re.search(FLOOR, value, re.I)
            value = edge.group(1).strip() if edge else (value if value in plain else '')
            if not (label and value) or len(value.split()) > 3 or _codes(value) or re.sub('[\\s-]+', '', value.lower()) in squeezed:
                continue
            if self.g2_tokens(value) - self.g2_tokens(item.name) - self.g2_tokens(text):
                extra = [label] if len(label.split()) <= 2 and _roots(label) - _roots(value) - _roots(item.name) else []
                queries.append(' '.join(p for p in [value, *extra, noun if _roots(noun) - _roots(value) else ''] if p))
        bare = self.g2_bare_args(name, args, True)
        for query in queries:
            call = self.g2_args(name, bare, {field: query})
            if call is None or self.call_mark(name, call) in self.read_calls:
                continue
            self.g2_stale_items.add(number)
            seen = self.g2_run(name, call)
            if seen is None:
                return ''
            if self.records_in(seen):
                self.g2_log_search(call)
            return f'\n[Cairn] Every listing in this search had already shown up in earlier searches, so for item {number} Cairn searched {query!r} (one step):\n' + self.show(seen)
        return ''

    @_soft('')
    def g2_lead_cut(self, name: str, args: dict[str, Any], observation: Any, field: str) -> str:
        budget = self.budget
        if isinstance(budget, bool) or not isinstance(budget, (int, float)) or self.g2_spare() <= SHORT_KEEP:
            return ''
        rows = [i for seen in [observation, *(getattr(self, 'paged_obs', None) or [])] for i, _ in self.records_in(seen)]
        prices = [self.price_of(i) for i in rows]
        if not rows or None in prices or any(self.buyable(i) and p <= budget for i, p in zip(rows, prices)):
            return ''
        text = args[field]
        said = set(re.findall('[a-z0-9]+', text.lower()))
        for number, value in [(n, v) for n in range(1, len(self.items) + 1) for v, _ in self.value_words(n)]:
            parts = re.findall('[a-z0-9]+', value.lower())
            lead, end = parts[:-2], parts[-2:]
            if len(parts) < G2_LEAD_WORDS or (number, value) in self.g2_cut_done or not re.search('\\d', ' '.join(end)):
                continue
            if any(re.fullmatch(G2_NOT_UNIT, w) for w in end) or not all(w.isalpha() for w in lead) or not said.issuperset(end) or not said & set(lead):
                continue
            self.g2_cut_done.add((number, value))
            kept = [w for w in text.split() if re.sub('[^a-z0-9]', '', w.lower()) not in lead]
            if len(kept) >= 2:
                break
        else:
            return ''
        query = ' '.join(kept)
        call = self.g2_args(name, self.g2_bare_args(name, args), {field: query})
        seen = None if call is None else self.g2_run(name, call)
        if seen is None:
            return ''
        got, texts = [seen], [f'{query}: ' + self.show(seen)]
        page = self.paging(name, seen)
        if page and page[3] is not None and page[0] <= 2 * page[1] and self.g2_spare() > SHORT_KEEP and not self.finished:
            more = self.g2_args(name, call, {page[2]: page[3]})
            after = None if more is None else self.g2_run(name, more)
            if after is not None:
                got.append(after)
                texts.append(f'{page[2]}={_dump(page[3])}: ' + self.show(after))
        self.paged_obs = list(getattr(self, 'paged_obs', None) or []) + got
        return f'\n[Cairn] All rows of this search cost more than the budget. Listings often give {value!r} without its leading words, so Cairn repeated the search as {query!r} (one step per page); a row fits only when its own record states the requirement:\n' + '\n'.join(texts)

    @staticmethod
    def g2_edits(a: str, b: str) -> int:
        prev = list(range(len(b) + 1))
        for i, x in enumerate(a, 1):
            cur = [i]
            for j, y in enumerate(b, 1):
                cur.append(min(prev[j] + 1, cur[-1] + 1, prev[j - 1] + (x != y)))
            prev = cur
        return prev[-1]

    def g2_spellings(self, said: set[str]) -> dict[str, str]:
        if self.g2_forms is not None:
            return self.g2_forms
        values = list(dict.fromkeys(v for n in range(1, len(self.items) + 1) for v, _ in self.value_words(n) if len(v.split()) <= 3))[:G2_TWIN_VALUES]
        words = sorted({w for v in values for w in re.findall('[a-z0-9]+', v.lower()) if len(w) >= 3 and w.isalpha()})
        if not set(words) & said:
            return {}
        self.g2_forms = forms = {}
        if self.cost > SPEND_HARD or self.clock() > HUNT_BY:
            return forms
        got = self.ask_json(G2_TWIN_ASK + '\n\nREQUIREMENT VALUES: ' + _dump(values) + '\nWORDS: ' + _dump(words), [LIGHT], 600) or {}
        told = got.get('forms')
        pairs = []
        for word, others in told.items() if isinstance(told, dict) else []:
            pairs += [(str(word).lower().strip(), str(o).lower().strip()) for o in (others if isinstance(others, list) else [others])]
        for word, other in pairs:
            if word not in words or not re.fullmatch('[a-z]{3,}', other) or other[0] != word[0] or other in (word + 's', word + 'es') or word in (other + 's', other + 'es'):
                continue
            if 1 <= self.g2_edits(word, other) <= G2_TWIN_EDITS:
                forms.setdefault(word, other)
                forms.setdefault(other, word)
        return forms

    @_soft('')
    def g2_twin(self, name: str, args: dict[str, Any], observation: Any, field: str) -> str:
        if self.clock() > HUNT_BY or len(self.g2_twins) >= G2_TWIN_SEARCHES or self.max_steps <= G2_SHORT_TASK or self.g2_spare() <= SHORT_KEEP:
            return ''
        text = args[field]
        forms = self.g2_spellings(set(re.findall('[a-z0-9]+', text.lower())))
        pieces, pairs, end = [], [], 0
        for hit in re.finditer('(?<![A-Za-z0-9])[A-Za-z]+(?![A-Za-z0-9])', text):
            word = hit.group(0).lower()
            pair = tuple(sorted((word, forms[word]))) if word in forms else None
            if pair is not None and pair not in self.g2_twin_pairs:
                pairs.append(pair)
                pieces += [text[end:hit.start()], forms[word]]
                end = hit.end()
        twin = ' '.join(w for w in (''.join(pieces) + text[end:]).split() if not _codes(w))
        if not (pairs and twin.strip()):
            return ''
        self.g2_twin_pairs.update(pairs)
        call = self.g2_args(name, self.g2_bare_args(name, args), {field: twin})
        mark = '' if call is None else self.call_mark(name, call)
        if not mark or mark in self.g2_twins:
            return ''
        self.g2_twins.add(mark)
        seen = self.g2_run(name, call)
        shown = {i for page in [observation, *(getattr(self, 'paged_obs', None) or [])] for i, _ in self.records_in(page)}
        if seen is None or all(i in shown for i, _ in self.records_in(seen)):
            return ''
        self.g2_log_search(call)
        return f'\n[Cairn] Listings may use the other common spelling of a word in this search. The same search written as {twin!r} shows:\n' + self.show(seen)

    @_soft('')
    def g2_whole_pool(self, name: str, args: dict[str, Any], observation: Any, plan: tuple[int, int, str, Any], pages: int) -> str:
        if not G2_ON or self.g2_pool_done or len(self.items) != 1 or pages <= 2 or self.brief.get('pick') != 'cheapest':
            return ''
        needs = [need for n, need in self.needs_now() if n == 1 and not self.g2_stock_need(need)]
        plain = [v for v, _ in self.value_words(1)]
        pointed = {need for _, need in self.refs}
        if not needs or len(plain) != len(needs) or any(need in pointed or re.search(FLOOR, need.split(':', 1)[-1].strip(), re.I) for need in needs):
            return ''
        wanted = set().union(*map(_roots, plain))
        said = set().union(*(_roots(v) for v in args.values() if isinstance(v, str)))
        cap_room = WALK_ROOM if self.cap_template() else 0
        reserve = self.tail() + self.msgs_free() + OPEN_LATER * len(self.items) + HUNT_KEEP // 2 + cap_room
        if not wanted or self.clock() > HUNT_BY + HUNT_GRACE:
            return ''
        stem = ''
        lists = lambda seen, tail: f"\n[Cairn searched {stem!r} (one step), every requirement value together with the item's name{tail}\n" + self.show(seen)
        if not wanted <= said:
            template = self.value_template()
            noun = self.g2_noun(self.items[0])
            stem = ' '.join(plain + [noun] if _roots(noun) - wanted else plain)
            if not template or self.g2_stem_tried or self.left() - reserve < 2 or self.g2_reach(name, observation) is not None:
                return ''
            self.g2_stem_tried = True
            call = self.g2_args(template[0], template[1], {template[2]: stem})
            seen = None if call is None else self.g2_run(template[0], call)
            first = None if seen is None else self.paging(template[0], seen)
            if seen is None or not self.records_in(seen):
                return ''
            self.g2_log_search(call)
            self.paged_obs.append(seen)
            if not first or first[3] is None or first[0] <= first[1] or self.price_sorted(seen) or self.g2_reach(template[0], seen) is not None:
                return lists(seen, '. It lists:')
            name, args, observation, plan = template[0], call, seen, first
            pages = -(-(first[0] - first[1]) // max(1, first[1]))
        count, shown, param, value = plan
        reach = self.g2_reach(name, observation)
        if reach is not None and reach < count:
            pages = min(pages, -(-(reach - shown) // max(1, shown)))
        if pages <= 0 or pages > HUNT_STEPS or pages > self.left() - reserve:
            return lists(observation, '. It lists:') if stem else ''
        self.g2_pool_done = True
        used: set[str] = set()
        read = 0
        for _ in range(pages):
            marker = _dump(value)
            if value is None or self.finished or marker in used:
                break
            used.add(marker)
            call = self.g2_args(name, args, {param: value})
            reply = None if call is None else self.act(name, call)
            seen = None if reply is None else reply.get('observation')
            if seen is None or _failed(seen):
                break
            read += 1
            self.observe(name, seen)
            self.paged_obs.append(seen)
            self.read_cache[name + _dump(call)] = (self.version, self.step, self.show(seen))
            after = self.paging(name, seen)
            value = after[3] if after else None
        if not read:
            return ''
        rows = {i for page in [observation] + self.paged_obs for i, _ in self.records_in(page)}
        cheap = sorted((p, i) for i in rows if self.buyable(i) for p in [self.price_of(i)] if p is not None)[:2 * CHEAPER_SHOWN]
        title = self.title_key()
        if value is None and len(rows) >= count:
            told = 'all of its matches are now read'
        else:
            told = f'{len(rows)} of its {count} rows have been read' + ('; the store offers no further pages, so only narrower words can reach the rest' if value is None else '')
        head = lists(observation, '; page 1:') + '\n' if stem else '\n'
        return head + f'[Cairn paged through this search itself: {read} more pages, one step each; {told}.]\nThe cheapest buyable rows across the whole search:\n' + '\n'.join(self.g2_row_line(p, i, title) for p, i in cheap) + '\nOpen the records of the cheapest ones before you choose.'
    def g2_checkable(self, number: int) -> bool:
        item = self.items[number - 1]
        pointed = {need for _, need in self.refs}
        for n, need in self.needs_now():
            value = need.split(':', 1)[-1]
            if n == number and need not in pointed and not re.search(G2_REACH_IF, value, re.I) and not self.g3_link_need(number, value) and re.search(G2_REACH_NOT, value, re.I):
                return False
        keep = lambda text: {w for w in self.g2_tokens(text) if w.isdigit() or w in _roots(w)}
        names = [r for r in (keep(item.name), keep(item.shelf or '')) if r]
        rules = [str(rule) for rule in self.brief.get('rules') or []]
        return not any(re.search('\\d', text) and re.search(G2_REACH_NOT, text, re.I) and any(r <= self.g2_tokens(text) for r in names) for text in rules)

    def g2_reach_pairs(self) -> list[tuple[int, int, set[str]]]:
        if not G2_ON or not self.bound or not self.price_key or self.brief.get('pick') != 'cheapest' or not hasattr(self, 'g3_screen'):
            return []
        index = self.fit_index()
        out = []
        for part, main in self.bound:
            system = self.link_system(part, main, index)
            if system and system[0] == part and self.g2_checkable(part) and self.g2_checkable(main):
                out.append((part, main, set(system[2])))
        covered = {(p, m) for p, m, _ in out}
        whole = {m for _, m, _ in out if all((p, n) in covered for p, n in self.bound if n == m)}
        return [pair for pair in out if pair[1] in whole]

    def g2_reach_screen(self, ident: str, number: int) -> bool:
        said = [] if ident in self.full else self.g2_reach_words.get(ident, [])
        skip = set()
        for n, need in self.needs_now():
            if n == number and ':' in need:
                value = need.partition(':')[2].strip()
                if re.search(G2_REACH_IF, value, re.I) or any(self.g2_tokens(alt) <= words for words in said for alt in self.g3_alts(value)):
                    skip.add(need)
        return self.g3_screen(ident, number, skip)

    def g2_reach_sets(self, main: int, parts: list[int], index: dict[str, Any]) -> list[tuple[float, list[str]]]:
        return self.g3_set_list(main, parts, index, self.g2_reach_screen, False)

    @_soft('')
    def g2_screened_sets(self, main: int, parts: list[int], index: dict[str, Any]) -> str:
        scope = {(p, m) for p, m, _ in self.g2_reach_pairs()}
        if not parts or not all((p, main) in scope for p in parts):
            return ''
        sets = self.g2_reach_sets(main, parts, index)[:SET_SHOWN]
        return 'cheapest whole sets seen that fit by series and show the plain requirements (conditions between the items still unchecked): ' + '; '.join(f"{' + '.join(p)} = {t:g}" for t, p in sets) if sets else ''

    def g2_reach_page(self, tool: str, call: dict[str, Any], query: str) -> tuple[Any, int]:
        mark = self.call_mark(tool, call)
        cached = mark in self.read_calls
        if cached:
            seen = self.read_calls[mark]
        else:
            ok, seen = self.g2_fetch(tool, call)
            if not ok:
                return (None, 0)
        words = self.g2_tokens(query)
        for ident, _ in self.records_in(seen):
            self.g2_reach_words.setdefault(ident, []).append(words)
        return (seen, 0 if cached else 1)

    def g2_reach_queries(self, number: int) -> list[str]:
        label = self.g2_label_words(number)
        plain = [v for v, _ in self.value_words(number) if len(v.split()) <= 3 and not re.search(G2_REACH_IF, v, re.I)]
        options = (self.g3_alts(need.split(':', 1)[1]) for n, need in self.needs_now() if n == number and ':' in need and not re.search(G2_REACH_IF, need, re.I))
        alts = next((o for o in options if 2 <= len(o) <= G2_REACH_ALTS and all(len(x.split()) <= 3 for x in o)), [])
        heads = [' '.join(plain + [alt]) for alt in alts] or [' '.join(plain)]
        return list(dict.fromkeys(' '.join([h, *label]).strip() for h in heads if h.strip() or label))

    @_soft('')
    def g2_set_reach(self, moved: str) -> str:
        if not moved or self.g2_reached or self.finished:
            return ''
        pairs, plan = self.g2_reach_pairs(), self.value_template()
        if not (pairs and plan):
            return ''
        self.g2_reached = True
        room = min(G2_REACH_STEPS, self.g2_spare() - HUNT_KEEP - self.msgs_free() - OPEN_LATER * len(self.items))
        if room < G2_REACH_MIN:
            return ''
        tool, base, field = plan
        self.env_gap, spent = OPEN_GAP, 0
        mains = sorted({m for _, m, _ in pairs})
        for main in mains:
            for query in self.g2_reach_queries(main):
                call = self.g2_args(tool, base, {field: query})
                marks: set[str] = set()
                while call is not None and spent < min(G2_REACH_DEVICE, room) and not self.finished:
                    mark = self.call_mark(tool, call)
                    if mark in marks:
                        break
                    marks.add(mark)
                    seen, cost = self.g2_reach_page(tool, call, query)
                    spent += cost
                    page = None if seen is None else self.paging(tool, seen)
                    call = self.g2_args(tool, call, {page[2]: page[3]}) if page and page[3] is not None else None
        index = self.fit_index()
        cheapest: dict[tuple[int, str], float] = {}
        for part, main, families in pairs:
            stems = {s for s in map(self.g3_series_stem, families) if len(re.sub('[^a-z]', '', s.lower())) >= 2}
            related = lambda c: c in families or (self.g3_series_stem(c) in stems and c != self.g3_series_stem(c))
            for i in [i for i in self.item_ids(main) if self.price_of(i) is not None and self.buyable(i) and self.g2_reach_screen(i, main)]:
                price = self.price_of(i)
                for family in set(filter(related, (index['marks'].get(i) or {}).get('named') or [])):
                    cheapest[part, family] = min(cheapest.get((part, family), price), price)
        low = min(cheapest.values(), default=0.0)
        walks: list[tuple[str, dict[str, Any]] | None] = []
        for part, family in sorted((k for k, v in cheapest.items() if v <= G2_REACH_SPREAD * low), key=lambda k: (cheapest[k], k)):
            words = [v for v, _ in self.value_words(part) if len(v.split()) <= 3 and not re.search(G2_REACH_IF, v, re.I)]
            query = ' '.join([family, *words, *self.g2_label_words(part)])
            call = self.g2_args(tool, base, {field: query})
            walks.append(None if call is None else (query, call))
        for _ in range(G2_REACH_PAGES):
            for n, walk in enumerate(walks):
                if walk is None or spent >= room or self.finished:
                    continue
                query, call = walk
                seen, cost = self.g2_reach_page(tool, call, query)
                spent += cost
                page = None if seen is None else self.paging(tool, seen)
                nxt = self.g2_args(tool, call, {page[2]: page[3]}) if page and page[3] is not None else None
                walks[n] = (query, nxt) if nxt else None
        self.env_gap = ENV_GAP
        index = self.fit_index()
        lines = []
        for main in mains:
            parts = [p for p, m, _ in pairs if m == main]
            sets = self.g2_reach_sets(main, parts, index)[:SET_SHOWN]
            if sets:
                lines.append(f'cheapest whole sets of the {self.items[main - 1].name} with its parts that fit by series and show the plain requirements (conditions between the items still unchecked): ' + '; '.join(f"{' + '.join(p)} = {t:g}" for t, p in sets))
            for n in [main, *parts]:
                rows = sorted((p, i) for i in self.item_ids(n) if self.buyable(i) for p in [self.price_of(i)] if p is not None and self.g2_reach_screen(i, n))
                if rows:
                    lines.append(f'lowest-priced rows of the {self.items[n - 1].name} that show its plain requirements: ' + ', '.join(f'{i} ({p:g})' for p, i in rows[:G2_REACH_ROWS]))
        return f'\n[Cairn read {spent} more pages (one step each) looking for whole sets. The pick counts the whole order, and each part must belong to the series its device takes, so compare whole sets rather than single lines]\n' + '\n'.join(lines) if lines else ''


G3_ON = True
G3_SET_TRIES = 2
G3_SET_ROOM = 2
G3_SET_BY = 225.0
G3_SET_MODEL = 40.0
G3_SET_OPENS = 4
G3_PIN_SHOWN = 3
G3_PIN_ACCS = 3
G3_FIGURE_ROOM = 4
G3_FIGURE_LINES = 3
G3_FIGURE_ALTS = 3
G3_COMPARE = r'\b(?:at least|at most|min|minimum|max|maximum|under|over|below|above|between|up to|within|no more|no less|no fewer|less|more|fewer|not|no|unlike|except|without|other than|same as|like the|near|different)\b'
G3_LOWER = r'\b(?:at least|min|minimum|no less than|no fewer than|not less than|(?<!no )(?<!not )more than|greater than|over|above|or more|or greater|or above|or over|or higher)\b'
G3_UPPER = r'\b(?:at most|max|maximum|no more than|not more than|(?<!no )(?<!not )less than|(?<!no )(?<!not )fewer than|up to|under|below|within|or less|or fewer|or below|or under|or lower)\b'
G3_OR_ER = r'\bor [a-z]{2,}er\b'
G3_NOT_UNIT = r'^(?:or|and|to|per|of|than|x|by|from|plus|more|less|fewer|times|each)$'
G3_NUMBER_WORDS = r'\b(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|half|quarter|dozen)\b'
G3_CAR_WORDS = r'\b(?:fit|fits|fitting|fitment|compatib\w*|works? with|suits?)\b'
G3_CAR_STEPS = 8
G3_CAR_PAGES = 6
G3_CAR_ROOM = 8
G3_CAR_SWEEPS = 2
G3_CAR_SHOWN = 3
G3_CAR_SEEDS = 2
G3_CAR_DEEP = 8
G3_CAR_DRY = 2
G3_CAR_QUOTA = 6
G3_SERIES_PREFIX = True
G3_DECLINE_READS = 3
G3_DECLINE_COUNT = 30
G3_DECLINE_KEEP = 3
G3_NAMED_READS = 2
G3_REF_HOLDS = 2
G3_REF_ROOM = 3
G3_REF_SHOWN = 2
G3_REF_NEG = r'\b(?:not|unlike|except|other than|anything but|anything except|different|apart from|rather than|never)\b'
G3_CAR_SHARE = 6
G3_COND = r'\b(?:if|unless|when|whenever)\b'
G3_UNKEYED_LIMIT = True
G3_UNKEYED_WORD = False
G3_ALIAS_READS = 2
G3_ALIAS_KINDS = 3
G3_HIT_OPENS = 3
G3_HIT_ROOM = 6
G3_VALUE_PAGES = 2
G3_VALUE_READ = 3
G3_PF_EMPTY = r'^(?:|none|null|n/?a)$'
G3_PF_GE = r'^(?:at least|min(?:imum)?|no less than|no fewer than|not less than)\b'
G3_PF_GT = r'^(?:over|above|more than|greater than)\b'
G3_PF_LE = r'^(?:at most|max(?:imum)?|no more than|not more than|up to)\b'
G3_PF_LT = r'^(?:under|below|less than|fewer than)\b'
G3_PF_GE_END = r'\b(?:or (?:more|above|higher|greater|larger|bigger)|and (?:up|above))$'
G3_PF_LE_END = r'\b(?:or (?:less|fewer|below|lower|smaller|under)|and (?:under|below))$'
G3_PF_NOT_UP = r'^(?:not|no) (?:more|greater|larger|bigger|wider|taller|longer|higher|heavier|deeper|thicker)\s+than\b'
G3_PF_NOT_DOWN = r'^(?:not|no) (?:less|fewer|smaller|narrower|shorter|lower|lighter|thinner)\s+than\b'
G3_PF_NOT = r'^(?:not|no|non|other than|anything but|except|excluding|without)\b\s*-?\s*'
G3_PF_REL = r'\b(?:same|unlike|different|match|matches|matching|listing|between|within)\b'
G3_PF_RANGE = r'\b(?:up|under|over|above|below|less|more|min|max|to|from|between|or)\b|\d\s*[-~]\s*\d|[&+]'
G3_KIN_TIMES = 2
G3_KIN_SHARE = 0.8
G3_KIN_WORDS = 12
G3_KIN_KEEP = 4
G3_KIN_ITEMS = 2
G3_KIN_STEPS = 60
G3_OVR_ALTS = 2
G3_OVR_ALT_WORDS = 5
G3_OVR_REF_WORDS = 4
G3_OVR_PAGES = 2
G3_OVR_LINES = 2
G3_KIN_PAIRS = 3
G3_SWITCH_PAGES = 3
G3_SWITCH_SERIES = 2
G3_SWITCH_ROOM = 4
G3_STATED_FIGURE = True
G3_STATED_GAP = 2
G3_TEXT_SWAPS = 2
G3_TEXT_KEEPS = 2
G3_STOP = r'^(?:per|each|the|and|with|for|of|a|an|in|on|to|by|any|its|or)$'
G3_FIT_OFFERS = 3
G3_GAP_SWAPS = 1
G3_GAP_MODEL = 25.0
G3_ROWS_SHOWN = 40
G3_ROW_CHARS = 110
G3_ROWS_ROOM = 4


class _G3Fit:

    def _g3_init(self) -> None:
        self.g3_set_tries = self.g3_ref_holds = self.g3_kin_done = self.g3_text_swaps = self.g3_text_keeps = self.g3_gap_swaps = 0
        self.g3_decline_read = self.g3_car_declined = self.g3_fit_read = self.g3_in_shows = False
        self.g3_stated_hunted = self.g3_switch_done = self.g3_fits_offered = False
        self.g3_label_memo = (-1, set())
        self.g3_car_swept = {}
        self.g3_alien_memo = {}
        self.g3_ovr_gaps = {}
        self.g3_text_swapped = {}
        self.g3_sets_tried = set()
        self.g3_pin_seen = set()
        self.g3_figure_held = set()
        self.g3_named_done = set()
        self.g3_car_held = set()
        self.g3_car_seen = set()
        self.g3_car_opened = set()
        self.g3_hits_done = set()
        self.g3_vpaged = set()
        self.g3_shelf_told = set()
        self.g3_proofs_seen = set()
        self.g3_variant_once = set()
        self.g3_cart_noted = set()
        self.g3_ovr_done = set()
        self.g3_kin_offered = set()


    @staticmethod
    def g3_bare(text: Any) -> str:
        return re.sub('[^a-z0-9]', '', str(text or '').lower())

    def g3_owns(self, item: Any, label: str) -> bool:
        bare = self.g3_bare(label) if G3_ON else ''
        exact = [it for it in self.items if bare in (self.g3_bare(it.shelf), self.g3_bare(it.name))] if bare else []
        if exact:
            return item in exact
        return not self.g3_alien_label(label) and self.owns(item, label)

    def g3_line_item(self, ident: str) -> int:
        label = self.g2_lab(ident, self.category_key())
        owners = [n for n, item in enumerate(self.items, 1) if self.g3_owns(item, label)] if label else []
        return owners[0] if len(owners) == 1 else int(len(self.items) == 1)

    @staticmethod
    def g3_word(word: str) -> str:
        if re.search('(?:ch|sh|ss|x|z)es$', word):
            return word[:-2]
        plural = word.isalpha() and len(word) > 3 and word.endswith('s') and not word.endswith('ss')
        return word[:-1] if plural else word

    def g3_tokens(self, text: str, wanted: bool=False) -> tuple[set[float], set[str]]:
        low = re.sub('(?<=\\d),(?=\\d{3}\\b)', '', str(text or '').lower())
        units = {m.group(1) for m in re.finditer('\\d\\s*-?\\s*([a-z]{1,3})(?![a-z])', low)} if wanted else set()
        words = {self.g3_word(w) for w in re.findall('[a-z][a-z0-9]*', low) if w not in units and len(w) >= 2 and not re.match(G3_STOP, w)}
        return ({float(n) for n in re.findall('\\d+(?:\\.\\d+)?', low)}, words)

    def g3_holds(self, value: str, text: str) -> bool:
        want_n, want_w = self.g3_tokens(value, True)
        if not want_n and not want_w:
            return False
        have_n, have_w = self.g3_tokens(text)
        return want_n <= have_n and want_w <= have_w

    @staticmethod
    def g3_alts(value: str) -> list[str]:
        pattern = '\\s+or\\s+|\\s*/\\s*' + ('|\\s*,\\s*' if re.search('\\bor\\b', value) else '')
        kept = [p.strip() for p in re.split(pattern, value.strip()) if p and p.strip()]
        return kept if kept else [value.strip()]

    @staticmethod
    def g3_key_names(prop: str, key: str) -> bool:
        return _names(_spelled(prop), _spelled(key)) or _names(_spelled(key), _spelled(prop))

    def g3_link_need(self, number: int, value: str) -> bool:
        wanted = _stem(value)
        others = [it for k, it in enumerate(self.items, 1) if k != number]
        return any(w in wanted for it in others for w in _stem(it.name) | _stem(it.shelf or '') if len(w) >= 4)

    @staticmethod
    def g3_texts(record: Any) -> list[str]:
        out: list[str] = []
        for value in record.values() if isinstance(record, dict) else []:
            if isinstance(value, dict):
                out.extend(f'{_words(k)} {v}' for k, v in value.items() if not isinstance(v, bool) and isinstance(v, (str, int, float)))
            elif isinstance(value, str):
                out.append(value)
        return out

    def g3_cost(self, ident: str, units: int) -> float | None:
        price = self.price_of(ident)
        return None if price is None else price * units


    def g3_screen(self, ident: str, number: int, skip: Any=(), loose: bool=False) -> bool:
        full = ident in self.full
        record = self.full.get(ident) or self.rows.get(ident) or {}
        block = _fact_block(self.full.get(ident) or {}) or {}
        text = ' '.join(self.g3_texts(record))
        refs = {need for _, need in self.refs}
        for owner, need in self.needs_now():
            if owner != number or need in refs:
                continue
            prop, _, value = (part.strip() for part in need.partition(':'))
            if not value:
                continue
            if full and not self.g3_pf_shown(ident, need):
                return False
            low = value.lower()
            if re.search(G3_COMPARE, low) or self.g3_link_need(number, value) or need in skip or (loose and re.search(G3_COND, low)):
                continue
            if not full and self.g3_searched_for(ident, value):
                continue
            for alt in self.g3_alts(value):
                if re.search('\\d', alt) and block and (not loose or re.match('\\d', alt)):
                    if any(self.g3_holds(alt, f'{_words(k)} {v}') for k, v in block.items() if self.g3_key_names(prop, k)):
                        break
                elif self.g3_holds(alt, text):
                    break
            else:
                return False
        return True

    def g3_part_fits(self, part_id: str, device: str, part: int, system: Any, index: dict[str, Any]) -> bool:
        marks = index['marks']
        codes = (marks.get(device) or {}).get('codes') or []
        hits = lambda pool: any(_code_hit(p, c) for p in pool for c in codes)
        if hits(self.fit_set(part_id, index)) and not hits((marks.get(part_id) or {}).get('bars') or []):
            return True
        if not system:
            return False
        pair = (part_id, device) if system[0] == part else (device, part_id)
        return self.link_holds(*pair, system[2], index) is True

    def g3_set_list(self, main: int, parts: list[int], index: dict[str, Any], screen: Any, marked: bool) -> list[tuple[float, list[str]]]:
        price = self.price_of
        systems = {p: self.link_system(p, main, index) for p in parts}
        shelves = {}
        for p in parts:
            fitting = [i for i in self.item_ids(p) if price(i) is not None and self.buyable(i) and screen(i, p)]
            shelves[p] = sorted(fitting, key=lambda i: (price(i) or 0.0, i))
        out = []
        for device in self.item_ids(main):
            mark = index['marks'].get(device) or {}
            cost = price(device)
            if marked and not (mark.get('codes') or mark.get('named')):
                continue
            if cost is None or not self.buyable(device) or not screen(device, main):
                continue
            picks = [device]
            total = cost * self.items[main - 1].qty
            for p in parts:
                fit = next((i for i in shelves[p] if i not in picks and self.g3_part_fits(i, device, p, systems[p], index)), None)
                if not fit:
                    break
                picks.append(fit)
                total += (price(fit) or 0.0) * self.items[p - 1].qty
            else:
                out.append((total, picks))
        return sorted(out, key=lambda o: (o[0], o[1]))

    def g3_set_plan(self, cart: list[str], units: dict[str, int], index: dict[str, Any]) -> tuple[Any, ...] | None:
        capped = isinstance(self.budget, (int, float))
        for main in sorted({m for _, m in self.bound}):
            parts = sorted({p for p, m in self.bound if m == main})
            numbers = [main] + parts
            held: list[str] | None = []
            for n in numbers:
                ids = [i for i in cart if i in self.item_ids(n)]
                if len(ids) != 1 or ids[0] in held:
                    held = None
                    break
                held.append(ids[0])
            if held is None:
                continue
            others = {i: units[i] for i in cart if i not in held}
            costs = [self.g3_cost(i, units[i]) for i in held]
            rest = [self.g3_cost(i, n) for i, n in others.items()]
            if None in costs or (capped and None in rest):
                continue
            now = sum(costs)
            extra = sum(c for c in rest if c is not None)
            for total, picks in self.g3_sets(main, parts, index):
                if total >= now - 1e-09:
                    break
                key = '|'.join(picks)
                if key in self.g3_sets_tried or picks == held:
                    continue
                if capped and (any((self.price_of(i) or 0.0) > self.budget + 1e-09 for i in picks) if self.brief.get('budget_scope') == 'each' else extra + total > self.budget + 1e-09):
                    continue
                return (main, parts, held, picks, total, now, {**others, **dict(zip(picks, (self.items[n - 1].qty for n in numbers)))}, key)
        return None

    def g3_sets(self, main: int, parts: list[int], index: dict[str, Any]) -> list[tuple[float, list[str]]]:
        return self.g3_set_list(main, parts, index, self.g3_screen, True)

    def g3_judge(self, planned: dict[str, int]) -> bool:
        judges = self.judges(SPEND_HARD)
        if self.no_credit or not judges:
            return False
        sections = [CHECK, 'REQUEST:\n' + self.request, 'REQUIREMENTS IN FORCE:\n' + self.ledger()]
        sections.append('CART (planned; judge these listings as if they already sat in the cart at these quantities):\n' + ', '.join(f'{i} x {n}' for i, n in planned.items()))
        records = []
        for i in planned:
            flag = 'SOLD OUT (the store says it can no longer be bought). ' if self.sold_out(i) else ''
            records.append(f'{i}: {flag}' + self.record_of(i))
        sections.append("RECORDS OF THE CART'S LISTINGS:\n" + '\n'.join(records))
        got = self.ask_json('\n\n'.join(sections), judges, 3000)
        return bool(got) and got.get('ok') is True

    def g3_after_check(self, verdict: str, trimmed: str) -> tuple[str, str]:
        if verdict:
            if self.clock() > WIND_DOWN:
                return (verdict, trimmed)
            text, hold = self.g3_whole_set(True)
            if not text:
                return (verdict, trimmed)
            spoken = ''
        else:
            text, hold = self.g3_gap_swap()
            spoken = verdict
        return (text, trimmed) if hold else (spoken, trimmed + text)

    @_soft(('', False))
    def g3_whole_set(self, rejected: bool=False) -> tuple[str, bool]:
        nothing = ('', False)
        cart_tool = self.roles.get('cart')
        if not (G3_ON and self.bound and cart_tool) or self.g3_set_tries >= G3_SET_TRIES or self.brief.get('pick') != 'cheapest':
            return nothing
        if self.clock() > G3_SET_BY or self.model_room() < G3_SET_MODEL or self.rushed() or not self.judges(SPEND_HARD) or self.g2_spare() <= G3_SET_ROOM + 1:
            return nothing
        index = self.fit_index()
        cart = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        plan = self.g3_set_plan(cart, {i: self.held_units(i) or 0 for i in cart}, index)
        if plan is None:
            return nothing
        main, parts, held, picks, total, now, planned, key = plan
        drop = [i for i in held if i not in picks]
        calls = self.cart_calls(planned, drop)
        unread = [i for i in picks if i not in self.full]
        if not calls or (rejected and unread):
            return nothing
        if self.roles.get('compare') and self.compare_target() and self.compare_facts() is True and len(unread) >= 2:
            opens = -(-len(unread) // min(G3_SET_OPENS, max(2, self.compare_room())))
        else:
            opens = len(unread)
        if self.g2_spare() <= opens + len(calls) + G3_SET_ROOM:
            return nothing
        self.g3_set_tries += 1
        self.g3_sets_tried.add(key)
        numbers = [main] + parts
        if unread:
            self.fill_facts(unread, len(calls) + self.tail() + G3_SET_ROOM)
            prices = [self.price_of(i) for i in picks]
            if any(i not in self.full for i in unread) or not all(self.g3_screen(i, n) and self.buyable(i) for i, n in zip(picks, numbers)) or None in prices:
                return nothing
            if sum((p or 0.0) * self.items[n - 1].qty for p, n in zip(prices, numbers)) >= now - 1e-09:
                return nothing
            if isinstance(self.budget, (int, float)) and self.brief.get('budget_scope') != 'each' and sum((self.price_of(i) or 0.0) * n for i, n in planned.items()) > self.budget + 1e-09:
                return nothing
        if self.g2_spare() <= len(calls) + G3_SET_ROOM - 1 or not self.g3_judge(planned):
            return nothing
        calls = self.cart_calls(planned, drop) or []
        done, said, replies = [], [], []
        clean = bool(calls)
        for call in calls:
            shaped = self.g2_args(cart_tool, call)
            reply = self.act(cart_tool, shaped) if shaped is not None else None
            if reply is None or self.finished:
                clean = False
                break
            last = reply.get('observation')
            self.note_cart(cart_tool, shaped)
            replies.append(_dump(last))
            self.cart_said = replies[-1]
            loose = self.loose_lines(last)
            clean = not (self.observe(cart_tool, last) or loose or _failed(last)) and clean
            said.append(self.show(last)[:600])
            done.append(_dump(shaped))
        if not done:
            return nothing
        self.dropped.update(i for i in drop if i not in self.cart_lines)
        self.dropped.difference_update(picks)
        self.recent = []
        kept = [i for i in self.cart_ids() if not self.sold_out(i) and i not in self.dropped]
        if len(kept) >= len(self.built):
            self.built = kept
        faults = (self.fit_faults() + self.line_faults()) if clean else []
        reply_text = ' '.join(replies)
        story = f"the {self.items[main - 1].name} and its part line(s) to the cheapest fitting set seen so far: {', '.join(held)} ({now:g}) -> {', '.join(picks)} ({total:g}); a separate check of the planned cart found that it meets every requirement. Cart calls: {'; '.join(done)}. Store reply: {' | '.join(said) or 'none'}"
        if clean and len(done) == len(calls) and not faults and all(i in reply_text for i in picks):
            return (f'\n[Cairn] Cairn swapped {story}.', False)
        trouble = '. Faults in the cart now: ' + '; '.join(faults[:4]) if faults else ''
        return (f'Cairn sent the cart calls that swap {story}{trouble}. Compare the cart with the request, repair anything the store refused, then check out.', True)


    def g3_link_opened(self, about: str, words: str) -> list[str]:
        if G3_ON and str(words or '').strip():
            try:
                own = self.opened_shop(words)
                self.opened_shop(about)
                return own
            except Exception:
                pass
        return self.opened_shop(about)

    def g3_link_rows(self, rows: list[str], about: str, words: str) -> list[str]:
        first = rows[:2]
        if not G3_ON:
            return first
        try:
            numbers = self.g3_tokens(words)[0] or self.g3_tokens(about)[0]
            if not numbers:
                return first
            title = self.title_key()
            whole = lambda i: numbers <= self.g3_tokens(' '.join(self.g3_texts(self.rows.get(i) or {})))[0]
            titled = lambda i: numbers <= self.g3_tokens(str((self.rows.get(i) or {}).get(title) or ''))[0]
            if any(whole(i) for i in first):
                return first
            extra = (next((i for i in rows[2:] if titled(i)), None) if title else None) or next((i for i in rows[2:] if whole(i)), None)
        except Exception:
            return first
        return first + [extra] if extra else first


    def g3_states(self, ident: str, number: int) -> bool:
        block = _fact_block(self.full.get(ident) or {}) or {}
        refs = {need for _, need in self.refs}
        checked = 0
        for need in [need for owner, need in self.needs_now() if owner == number] if block else []:
            prop, _, value = (part.strip() for part in need.partition(':'))
            if self.g3_link_need(number, value):
                continue
            bound = None
            if need in refs:
                got = str(self.ref_values.get(need) or '').strip()
                if not got or got.lower().startswith('as stated on') or re.search('\\b(?:unlike|other than|different|not)\\b', value.lower()):
                    return False
                value = got
            else:
                bound = self.g3_bound(need)
            keys = [k for k in block if _names(_spelled(prop), _spelled(k))]
            if bound and bound['dir']:
                fine = any(figs and all(self.g3_inside(x, bound) for x in figs) for figs in [self.g3_figures(str(block[k]), bound['unit']) for k in keys])
            else:
                fine = bool(prop and value) and not re.search(G3_COMPARE, value.lower()) and any(self.g3_holds(alt, f'{_words(k)} {block[k]}') for alt in self.g3_alts(value) for k in keys)
            if not fine:
                return False
            checked += 1
        return checked > 0

    def g3_acc_codes(self, acc: str, part: int, system: Any, index: dict[str, Any]) -> list[str]:
        return sorted(self.fit_set(acc, index))

    def g3_contradicts(self, device: str, number: int) -> bool:
        block = _fact_block(self.full.get(device) or {}) or {}
        refs = {need for _, need in self.refs}
        mine = [need for owner, need in self.needs_now() if owner == number and need not in refs] if block else []
        for need in mine:
            prop, _, value = (part.strip() for part in need.partition(':'))
            if not (prop and value) or self.g3_link_need(number, value):
                continue
            keys = [k for k in block if self.g3_key_names(prop, k)]
            bound = self.g3_bound(need) if keys else None
            if not keys:
                continue
            if bound is None:
                if not re.search(G3_COMPARE, value.lower()) and not any(self.g3_holds(alt, f'{_words(k)} {block[k]}') for k in keys for alt in self.g3_alts(value)):
                    return True
                continue
            figures = [f for k in keys for f in self.g3_figures(str(block[k]), bound['unit'])]
            if bound['dir'] and figures and not any(self.g3_inside(f, bound) for f in figures):
                return True
        return False

    def g3_pins(self, main: int, index: dict[str, Any]) -> list[tuple[int, list[str], dict[str, list[str]], Any]]:
        out = []
        for part in sorted({p for p, m in self.bound if m == main}):
            system = self.link_system(part, main, index)
            pinned = [i for i in self.item_ids(part) if i in self.full and self.buyable(i) and self.g3_states(i, part)]
            if not pinned:
                continue
            codes = {i: self.g3_acc_codes(i, part, system, index) for i in pinned}
            if all(codes.values()) and self.g3_pin_shared(pinned, codes):
                out.append((part, pinned, codes, system))
        return out

    @staticmethod
    def g3_pin_shared(pinned: list[str], codes: dict[str, list[str]]) -> bool:
        pair = lambda a, b: _code_hit(a, b) or _code_hit(b, a)
        return any(all(any(pair(p, c) for p in codes.get(o) or []) for o in pinned[1:]) for c in codes.get(pinned[0]) or [])

    def g3_pin_devices(self, main: int, pins: list[Any], index: dict[str, Any]) -> list[str]:
        cart = self.cart_ids()
        qty = self.items[main - 1].qty
        budget = self.budget if isinstance(self.budget, (int, float)) else None
        scored = []
        for device in self.item_ids(main):
            price = self.price_of(device)
            if not self.buyable(device) or self.g3_contradicts(device, main):
                continue
            if budget is not None and price is not None and price * (1 if self.brief.get('budget_scope') == 'each' else qty) > budget + 1e-09:
                continue
            fits = [any(self.g3_part_fits(acc, device, part, system, index) for acc in pinned) for part, pinned, _, system in pins]
            if True in fits:
                scored.append(((device not in cart, False in fits, not self.g3_states(device, main), device not in self.full, float('inf') if price is None else price), device))
        return [device for _, device in sorted(scored)[:G3_PIN_SHOWN]]

    @_soft(list)
    def g3_pin_lines(self, short: bool=False) -> list[str]:
        if short or not G3_ON or not self.bound or self.clock() > HUNT_BY:
            return []
        index = self.fit_index()
        out = []
        for main in sorted({m for _, m in self.bound}):
            pins = self.g3_pins(main, index)
            if not pins:
                continue
            devices = self.g3_pin_devices(main, pins, index)
            name = self.items[main - 1].name
            for part, pinned, codes, _ in pins:
                kind = self.items[part - 1].name
                extra = len(pinned) - G3_PIN_ACCS
                accs = '; '.join(f"{i} fits {', '.join(codes[i][:4])}" for i in pinned[:G3_PIN_ACCS]) + (f' (+{extra} more)' if extra > 0 else '')
                lead = f'the one {kind} read whose attributes state every requirement' if len(pinned) == 1 else f'the read {kind} listings whose attributes state every requirement'
                out.append(f"[fit hint] {lead}: {accs}. Any {name} listing these accessories fit is a candidate (each {name} that meets its own requirements and fits the cart's accessories will do)")
            if not devices:
                out.append(f'so far no seen {name} listing carries those codes without breaking one of its own requirements or the budget (just a hint: any {name} that meets its requirements and fits the cart can stay)')
            else:
                cart = self.cart_ids()
                out.append(f'{name} listings seen that carry those codes, best candidate first: ' + ', '.join(d + (' (in the cart)' if d in cart else '') + (' (states every requirement)' if self.g3_states(d, main) else '' if d in self.full else ' (not read yet)') for d in devices))
            self.g3_pin_seen.add(_dump([main, [(p, a) for p, a, _, _ in pins], devices]))
        return out

    @_soft(list)
    def g3_pin_faults(self, cart: list[str], index: dict[str, Any]) -> list[str]:
        if not G3_ON or self.clock() > HUNT_BY:
            return []
        singles = {main: ids[0] for main in sorted({m for _, m in self.bound}) for ids in [[i for i in cart if i in self.item_ids(main)]] if len(ids) == 1}
        faults = []
        for main, device in singles.items():
            pins = self.g3_pins(main, index)
            dead = [(part, pinned) for part, pinned, _, system in pins if not any(self.g3_part_fits(acc, device, part, system, index) for acc in pinned)]
            if not dead:
                continue
            better = [d for d in self.g3_pin_devices(main, pins, index) if d != device]
            name = self.items[main - 1].name
            if not better:
                advice = f'; look for a {name} that carries the codes those accessories fit (read the model codes on the rows of its searches and on their next pages)'
            elif len(better) == 1:
                advice = f'; switch the {name} to {better[0]}'
            else:
                advice = f"; switch the {name} to {better[0]} (or {', '.join(better[1:])})"
            faults.extend(f"no {self.items[part - 1].name} read whose attributes state every requirement works with {device} (the ones that do: {', '.join(pinned[:G3_PIN_ACCS])}){advice}" for part, pinned in dead)
        return faults


    def g3_bound(self, need: str) -> dict[str, Any] | None:
        prop, _, value = need.partition(':')
        prop = prop.strip()
        low = ' '.join(re.sub('(?<=\\d),(?=\\d{3}\\b)', '', value.lower()).split())
        hit = re.search('(\\d+(?:\\.\\d+)?)\\s*-?\\s*([a-z]+|["\'])', low)
        if not (prop and hit) or re.fullmatch(G3_NOT_UNIT, hit.group(2)):
            return None
        lower, upper = bool(re.search(G3_LOWER, low)), bool(re.search(G3_UPPER, low))
        if lower == upper:
            if not (lower or re.search(G3_OR_ER, low)):
                return None
            direction = None
        else:
            direction = 'min' if lower else 'max'
        return {'prop': prop, 'number': float(hit.group(1)), 'unit': hit.group(2), 'dir': direction}

    def g3_synonym_figure(self, block: dict[str, Any], bound: dict[str, Any], skip: Any=()) -> bool:
        words, unit = _spelled(bound['prop']), _spelled(bound['unit'])
        named = [value for key, value in block.items() if key not in skip and (_spelled(key) & words or (unit and _spelled(key) == unit))]
        return any(self.g3_inside(f, bound) for value in named for f in self.g3_figures(str(value), bound['unit']))

    def g3_named_label(self, number: int, label: str) -> str:
        found = self.named_label(number, label)
        if found and G3_ON:
            shelf = _roots(self.items[number - 1].shelf or '')
            return found if shelf and shelf <= _roots(label) else ''
        return found

    @staticmethod
    def g3_part_named(key: str, prop: str) -> bool:
        a, b = _spelled(key), _spelled(prop)
        return bool(a) and bool(b) and (a <= b or b <= a)

    @staticmethod
    def g3_unit_like(token: str, unit: str) -> bool:
        if token.rstrip('s') == unit.rstrip('s') or token == unit:
            return True
        return token.isalpha() and unit.isalpha() and (token.startswith(unit) or unit.startswith(token) or (len(token) <= 3 and token[0] == unit[0]))

    def g3_figures(self, text: str, unit: str) -> list[float]:
        hits = re.finditer('(?<![a-z])(\\d+(?:\\.\\d+)?)\\s*-?\\s*([a-z]+|["\'])?', str(text or '').lower())
        return [float(h.group(1)) for h in hits if not h.group(2) or re.fullmatch(G3_NOT_UNIT, h.group(2)) or self.g3_unit_like(h.group(2), unit)]

    @staticmethod
    def g3_inside(figure: float, bound: dict[str, Any]) -> bool:
        way, edge = bound['dir'], bound['number']
        if way == 'min':
            return figure >= edge - 1e-09
        return way == 'max' and figure <= edge + 1e-09

    def g3_unit_stated(self, text: str, unit: str) -> bool:
        return any(self.g3_unit_like(h.group(1), unit) for h in re.finditer('\\d\\s*-?\\s*([a-z]+|["\'])', str(text or '').lower()))

    def g3x_block(self, ident) -> dict[str, Any]:
        return _fact_block(self.full.get(ident) or {}) or {}

    def g3x_refs(self) -> set[str]:
        return {x for _, x in self.refs}

    def g3x_held(self) -> list[str]:
        return [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]

    def g3x_by_price(self, ids) -> list[str]:
        return sorted(ids, key=lambda i: (float('inf') if self.price_of(i) is None else self.price_of(i), i))

    def g3x_too_dear(self, price, rest, qty) -> bool:
        if not isinstance(self.budget, (int, float)):
            return False
        spend = price if self.brief.get('budget_scope') == 'each' else rest + price * qty
        return spend > self.budget + 1e-09

    def g3x_figure_fault(self, line, number, need, block, cart, text) -> tuple[Any, ...] | None:
        loose = {'prop': need.partition(':')[0].strip()}
        bound = self.g3_bound(need)
        if not bound:
            tests = (('variant', lambda: self.g3_variant(line, need)), ('unkeyed', lambda: self.g3_unkeyed(line, number, need, block)),
                     ('alias', lambda: self.g3_alias_fault(line, number, need, block)))
            return next(((loose, [], kind) for kind, test in tests if test()), None)
        keys = [k for k in block if self.g3_part_named(k, bound['prop'])]
        if not keys:
            if self.g3_unkeyed(line, number, need, block):
                return loose, [], 'unkeyed'
            return (bound, [], 'stated') if self.g3_stated_gap(line, number, need, bound, block, cart) else None
        said = [str(block[k]) for k in keys]
        if not any(re.search('\\d', v) or re.search(G3_NUMBER_WORDS, v.lower()) for v in said):
            return None if self.g3_unit_stated(text, bound['unit']) else (bound, keys, 'no_figure')
        whole = _spelled(bound['prop'])
        if any(whole <= _spelled(k) for k in keys) or not any(self.g3_unit_stated(v, bound['unit']) for v in said):
            return None
        if bound['dir'] and self.g3_synonym_figure(block, bound, keys):
            return None
        if not self.g3_figure_alts(line, number, bound, cart, True) or self.g3_part_key_ok(line, number, bound, keys, block):
            return None
        return bound, keys, 'part_key'

    @_soft('')
    def g3_figure_hold(self) -> str:
        if not G3_ON:
            return ''
        if self.left() - self.tail() <= G3_FIGURE_ROOM or self.clock() > WIND_DOWN:
            return ''
        cart, held, price = self.g3x_held(), self.g3x_refs(), self.price_of
        skip = self.g3_figure_held
        found = {}
        for line in cart:
            number, block = self.g3_line_item(line), self.g3x_block(line)
            if number and block:
                text = ' '.join(self.g3_texts(self.full.get(line) or {}))
                for need in [x for n, x in self.needs_now() if n == number and x not in held]:
                    if '%s|%s' % (line, need) not in skip and (fault := self.g3x_figure_fault(line, number, need, block, cart, text)):
                        found.setdefault(line, []).append((number, need) + fault)
        if not found:
            return ''
        units = dict((i, self.held_units(i) or 0) for i in cart)
        parts = []
        for line in list(found)[:G3_FIGURE_LINES]:
            block = self.g3x_block(line)
            for number, need, bound, keys, kind in found[line]:
                mark = '%s|%s' % (line, need)
                if kind == 'variant' and mark not in self.g3_variant_once:
                    self.g3_variant_once.add(mark)
                else:
                    skip.add(mark)
                if kind == 'unkeyed':
                    parts.append(self.g3_unkeyed_text(line, number, need, cart, units))
                elif kind == 'stated':
                    parts.append(self.g3_stated_text(line, number, need, bound, cart, units))
                elif kind == 'alias':
                    parts.append(self.g3_alias_text(line, number, need, block, cart, units))
                elif kind == 'variant':
                    parts.append(self.g3_variant_text(line, number, need, cart))
                else:
                    said = '; '.join('%s="%s"' % (k, str(block[k])[:60]) for k in keys[:2])
                    whole = kind == 'part_key'
                    if whole:
                        text = "%s's attribute %s covers only a piece of '%s': that neighbouring property settles nothing about '%s', which only an attribute for %s itself, stating a figure within the limit, can meet" % (line, said, bound['prop'], need, bound['prop'])
                    else:
                        text = "%s's attribute %s states no figure for '%s'; a numeric limit counts as met only when the listing itself states a figure within it" % (line, said, need)
                    alts = self.g3_figure_alts(line, number, bound, cart, True) or ([] if whole else self.g3_figure_alts(line, number, bound, cart))
                    if alts:
                        rest = sum((price(i) or 0.0) * units[i] for i in cart if i != line)
                        qty = self.items[number - 1].qty
                        shown = []
                        for ident, key, value in alts:
                            cost = (price(ident) or 0.0) * qty
                            over = self.brief.get('budget_scope') != 'each' and self.g3x_over(rest + cost)
                            shown.append('%s (%s=%s, %g each)' % (ident, key, value, price(ident)) + ('; taking it leaves at most %g for all other lines together, which cost %g at present' % (self.budget - cost, rest) if over else ''))
                        text += '. Already-read listings of the same item stating a figure within the limit, lowest price first: ' + ' | '.join(shown)
                    parts.append(text)
        return "[Cairn] %s. Swap that line for a listing whose own attribute for the property gives the required value or a figure within the limit (search for one when nothing above fits); should the budget then break, also swap another line for a cheaper listing that meets its own item's requirements; then check out." % '. '.join(parts)

    def g3x_over(self, amount) -> bool:
        return isinstance(self.budget, (int, float)) and amount > self.budget + 1e-09

    def g3_part_key_ok(self, line, number, bound, keys, block) -> bool:
        whole = _spelled(bound['prop'])
        named = set(map(_words, keys))
        toks = self.g3_pf_tokens
        for ident in (i for i in self.full if i != line and self.g3_line_item(i) == number):
            other = self.g3x_block(ident)
            for k in filter(lambda k: _words(k) in named, list(other)):
                mine = toks(other[k])
                if any(whole <= _spelled(k2) and toks(v2) == mine for k2, v2 in other.items() if k2 != k):
                    return True
        for q in map(self.g3_pf_qty, (str(block[k]) for k in keys)):
            if q and q[1] and self.g3_unit_like(q[1], bound['unit']) and bound['dir'] and self.g3_inside(q[0], bound):
                return True
        return False

    def g3_unkeyed(self, line, number, need, block) -> bool:
        prop, value = need.partition(':')[0].strip(), need.partition(':')[2].strip()
        low = value.lower()
        if not (prop and value) or any(number in pair for pair in self.bound) or self.g3_link_need(number, value) or _codes(value):
            return False
        mine = _spelled(prop)
        named = lambda keys: any(_names(mine, _spelled(k)) for k in keys)
        if named(block):
            return False
        alts, holds, part_named = self.g3_alts(value), self.g3_holds, self.g3_part_named
        if any(any(holds(a, str(v)) for a in alts) for k, v in block.items() if part_named(k, prop)):
            return False
        bound = self.g3_bound(need)
        if bound:
            if not (G3_UNKEYED_LIMIT and bound['dir']) or any(part_named(k, prop) for k in block) or self.g3_synonym_figure(block, bound):
                return False
            others = [x.partition(':')[0].strip() for n, x in self.needs_now() if n == number and x != need]
            free = (v for k, v in block.items() if not self.g3_store_field(k) and not any(self.g3_key_names(o, k) for o in others if o))
            if any(self.g3_unit_paired(str(v), bound['unit']) for v in free):
                return False
        elif re.search('\\d', value):
            if re.search(G3_COMPARE, low) or not all(re.match('\\d', alt) for alt in alts):
                return False
        elif not G3_UNKEYED_WORD or re.search(G3_COMPARE, low) or re.search(G3_COND, low):
            return False
        elif not any(holds(alt, str(v)) for v in block.values() for alt in alts):
            return False
        peers = [i for i in self.full if i != line and self.g3_line_item(i) == number and named(self.g3x_block(i))]
        return len(peers) > 1

    def g3_unkeyed_text(self, line, number, need, cart, units) -> str:
        prop, value = need.partition(':')[0].strip(), need.partition(':')[2].strip()
        item = self.items[number - 1]
        price, rows = self.price_of, self.rows
        rest = sum((price(i) or 0.0) * units.get(i, 0) for i in cart if i != line)
        cat_key = self.category_key()
        shelf_of = lambda i: str((rows.get(i) or {}).get(cat_key) or '')
        label = shelf_of(line) if cat_key else ''
        mine = _spelled(prop)
        alts = []
        for ident in self.g3x_by_price(self.full):
            cost = price(ident)
            if ident in cart or cost is None or not self.buyable(ident) or self.g3_line_item(ident) != number:
                continue
            if (label and shelf_of(ident) != label) or self.g3x_too_dear(cost, rest, item.qty):
                continue
            block = self.g3x_block(ident)
            bound = self.g3_bound(need)
            ranged = bool(bound and bound['dir'])
            for k in block:
                if not _names(mine, _spelled(k)):
                    continue
                said = str(block[k])
                if self.g3_all_inside(said, bound) if ranged else not self.g3_variant_list(block[k]) and any(self.g3_holds(a, said) for a in self.g3_alts(value)):
                    if k:
                        alts.append('%s (%s=%s, %g each)' % (ident, k, said[:40], cost))
                    break
            if len(alts) >= G3_FIGURE_ALTS:
                break
        text = "%s carries no attribute for %s, so '%s' appears at most outside its attributes, whereas other listings of that item read so far keep %s as an attribute; when the store files a value as an attribute for this kind of product, it counts only if the listing's own attribute states it" % (line, prop, need, prop)
        if alts:
            return text + '. Already-read listings of that item whose %s attribute states it, lowest price first, within the budget: %s' % (prop, ' | '.join(alts))
        return text + ". No %s read so far states it there: search them using '%s' and check the %s attribute of the rows before choosing one" % (label or item.name, value, prop)

    def g3_figure_alts(self, line, number, bound, cart, whole=False) -> list[tuple[str, str, str]]:
        if not bound['dir']:
            return []
        held = self.g3x_refs()
        limits = [b for b in map(self.g3_bound, (x for n, x in self.needs_now() if n == number and x not in held)) if b and b['dir'] and not _same_prop(b['prop'], bound['prop'])]
        name = _spelled(bound['prop'])
        fits_key = (lambda k: name <= _spelled(k)) if whole else (lambda k: self.g3_part_named(k, bound['prop']))
        figures_of, inside = self.g3_figures, self.g3_inside
        out = []
        for ident in self.g3x_by_price(self.full):
            if ident in cart or ident == line or not self.buyable(ident) or self.price_of(ident) is None or self.g3_line_item(ident) != number:
                continue
            block = self.g3x_block(ident)
            hit = next((k for k in block if fits_key(k) and self.g3_all_inside(str(block[k]), bound)), None)
            if not hit:
                continue
            clash = any(figs and not all(inside(f, o) for f in figs) for o in limits for figs in [[f for k in block if self.g3_key_names(o['prop'], k) for f in figures_of(str(block[k]), o['unit'])]])
            if not clash:
                out.append((ident, hit, str(block[hit])[:40]))
            if len(out) >= G3_FIGURE_ALTS:
                break
        return out

    @_soft(None)
    def g3_fit_marks(self, mark, text) -> None:
        if not G3_ON:
            return
        add = lambda bucket, found: mark[bucket].extend([c for c in dict.fromkeys(found) if c not in mark[bucket]])
        for hit in re.finditer('\\bmodel\\s+ref(?:erence)?\\.?\\s*[:.]?\\s*(' + FIT_CODE + ')\\b', text, re.I):
            add('codes', _codes(hit.group(1)))
        for hit in re.finditer('\\b(?:every|all|any)\\s+(' + FIT_CODE + ')\\s+models?\\b([^.;]*)', text, re.I):
            if re.search('\\b(?:not|never|no longer)\\b[^.;]*$', text[max(0, hit.start() - 40):hit.start()], re.I):
                continue
            add('works', _codes(hit.group(1)))
            _, *tail = re.split('(?i)\\b(?:except|excluding|but not)\\b', hit.group(2), maxsplit=1)
            if tail:
                add('bars', _codes(tail[0]))
        if not self.g3_fit_read and (mark['codes'] or mark['works']) and re.search('\\bmodel\\s+ref|\\bevery\\s+[A-Z]', text, re.I):
            self.g3_fit_read = True


    def g3_car_needs(self, number) -> tuple[list[str], list[str]]:
        if any(number in pair for pair in self.bound):
            return [], []
        held = self.g3x_refs()
        item = self.items[number - 1]
        names = set(w for w in _stem(item.name) | _stem(item.shelf or '') if len(w) >= 4)
        sentences = re.split('(?<=[.!?])\\s+', self.request)
        needs = []
        codes = []
        for need in (x for n, x in self.needs_now() if n == number and x not in held and re.search(G3_CAR_WORDS, x, re.I)):
            found = _codes(need.partition(':')[2])
            squeezed = [c.replace(' ', '') for c in found]
            if found and any(names & _stem(x) and any(c in re.sub('[\\s-]+', '', x.lower()) for c in squeezed) for x in sentences):
                needs.append(need)
                codes += [c for c in found if c not in codes]
        return needs, codes

    def g3_car_fit(self, ident, codes) -> bool:
        index = self.fit_index()
        if any(_code_hit(b, c) for b in (index['marks'].get(ident) or {}).get('bars') or [] for c in codes):
            return False
        if any(_code_hit(p, c) for p in self.fit_set(ident, index) for c in codes):
            return True
        record = self.full.get(ident) or self.rows.get(ident) or {}
        low = re.sub('(?i)\\b(?:except|excluding|but not|not for|not compatible with|does not (?:fit|take))\\b[^.;]*', ' ', ' '.join(self.g3_texts(record))).lower()
        heads = [m.groups() for m in map(lambda c: re.match('([a-z]+)\\s?(.*)$', c), codes) if m]
        return any(re.search('(?<![a-z0-9])%s[\\s-]?%s(?![a-z0-9])' % (re.escape(a), re.escape(b)), low) for a, b in heads)

    def g3_car_list(self, number, read=False, strict=True) -> list[str]:
        needs, codes = self.g3_car_needs(number)
        if not codes:
            return []
        qty, full, price = self.items[number - 1].qty, self.full, self.price_of
        wanted = lambda: set(needs)
        out = []
        for ident in self.item_ids(number):
            cost = price(ident)
            if cost is None or not self.buyable(ident) or (read and ident not in full) or self.g3x_too_dear(cost, 0.0, qty):
                continue
            if not self.g3_car_fit(ident, codes):
                continue
            if ident not in full or (self.g3_screen(ident, number, wanted(), True) and not self.g3_car_against(ident, number, needs, strict)):
                out.append(ident)
        if self.brief.get('pick') == 'cheapest':
            rank = lambda i: (price(i) or 0.0, i)
        else:
            rank = lambda i: (i not in full, price(i) or 0.0, i)
        return sorted(out, key=rank)

    def g3_car_against(self, ident, number, needs, strict=False) -> bool:
        block = self.g3x_block(ident)
        if not block:
            return False
        held = self.g3x_refs()
        values = ' | '.join(str(v).lower() for v in block.values())
        holds = self.g3_holds
        for owner, need in self.needs_now():
            prop, value = need.partition(':')[0].strip(), need.partition(':')[2].strip()
            if owner != number or need in needs or need in held or not value:
                continue
            low = value.lower()
            bare = re.sub('\\([^)]*\\)', ' ', low)
            negated = list(filter(None, (p.strip() for p in re.findall('\\b(?:not|other than|anything but)\\s+([a-z0-9][a-z0-9 &/-]*?)\\s*(?=[(),;]|$|\\bor\\b|\\band\\b)', bare))))
            if negated and not re.search('\\b(?:unlike|same as|listing|page)\\b', low):
                if any(re.search('(?<![a-z0-9])%s(?![a-z0-9])' % re.escape(p), values) for p in negated):
                    return True
                continue
            if re.search(G3_COND, low):
                value = re.split('\\s*,?\\s*\\b(?:if|unless|when|whenever|only if)\\b', value, maxsplit=1)[0].strip(' ,(') if strict else ''
            elif re.search(G3_COMPARE, low):
                value = ''
            if value and not re.search(G3_COMPARE, value.lower()):
                said = [str(block[k]) for k in block if _spelled(k) == _spelled(prop)]
                if said and not any(holds(alt, v) for alt in self.g3_alts(value) for v in said):
                    return True
        return False

    def g3_car_series(self, codes) -> list[str]:
        index = self.fit_index()
        seen = set()
        for mark in index['marks'].values():
            seen.update(p for p in mark.get('works') or [] if p not in codes and any(_code_hit(p, c) for c in codes))
        return [re.sub('^[a-z]+', lambda m: m.group(0).upper(), p.replace(' ', '')) for p in sorted(seen)[:1]]

    def g3_car_seeds(self, number, codes, needs) -> list[str]:
        index = self.fit_index()
        lead = lambda word: re.match('[a-z]+', word)
        family = {m.group(0) for m in map(lead, codes) if m}
        out = []
        for ident in self.item_ids(number):
            heads = {m.group(0) for m in map(lead, self.fit_set(ident, index)) if m}
            if heads & family and not self.g3_car_fit(ident, codes) and self.g3_screen(ident, number, set(needs), True):
                out.append(ident)
        return sorted(out, key=lambda i: (i not in self.full, float('inf') if self.price_of(i) is None else self.price_of(i)))

    def g3_car_query(self, ident) -> str:
        title = str((self.rows.get(ident) or {}).get(self.title_key()) or '')
        bare = re.sub('[|\\[\\]{}()#*]+', ' ', re.sub('\\((?:part|sku|ref)[^)]*\\)', ' ', title, flags=re.I))
        return ' '.join(bare.split()[:10])

    def g3_car_plain(self, number, needs) -> list[str]:
        held = self.g3x_refs()
        out = []
        for owner, need in self.needs_now():
            low = need.partition(':')[2].strip().lower()
            if owner == number and need not in needs and need not in held and low and not _codes(low) and not re.search('\\d', low):
                if not any(re.search(rule, low) for rule in (G3_COMPARE, G3_COND, G3_PF_REL)):
                    out.append(need)
        return out

    def g3_car_shows(self, ident, plain) -> bool:
        if ident not in self.full:
            text = ' '.join(self.g3_texts(self.rows.get(ident) or {}))
            return all(any(self.g3_holds(a, text) for a in self.g3_alts(need.partition(':')[2].strip())) for need in plain)
        return all(self.shows_need(ident, need) for need in plain)

    def g3_car_enough(self, number, plain) -> bool:
        rows = [i for i in self.g3_car_list(number) if self.g3_car_shows(i, plain)]
        return len(rows) >= G3_CAR_QUOTA and any(i in self.full for i in rows)

    def g3_first_query(self, number, tool, base, field) -> dict[str, Any] | None:
        pager = self.page_args.get(tool)
        mine = set(self.item_ids(number))
        for mark, seen in [kv for kv in self.read_calls.items() if kv[0].startswith(tool + '{')]:
            try:
                args = json.loads(mark[len(tool):])
            except ValueError:
                continue
            usable = isinstance(args, dict) and isinstance(args.get(field), str) and not (pager and pager in args)
            ids = [i for i, _ in self.records_in(seen)] if usable else []
            if ids and len(ids) < 2 * sum(i in mine for i in ids):
                return dict(base, **args)
        return None

    @_soft(0)
    def g3_car_sweep(self, number, why, cap=G3_CAR_STEPS) -> int:
        needs, codes = self.g3_car_needs(number)
        plan = self.value_template()
        swept = self.g3_car_swept
        if not (G3_ON and codes and plan) or swept.get(number, 0) >= G3_CAR_SWEEPS or self.clock() > HUNT_BY:
            return 0
        listed, shows, left = self.g3_car_list, self.g3_car_shows, self.left
        others = self.g3_car_plain(number, needs)
        if any(shows(i, others) for i in listed(number, True)):
            return 0
        keep = self.tail() + G3_CAR_ROOM + len(self.items)
        if left() <= keep + 2:
            return 0
        swept[number] = 1 + swept.get(number, 0)
        tool, base, field = plan
        item = self.items[number - 1]
        noun = self.hunt_words(number)[0] or (item.shelf or item.name)
        values = [v for v, _ in self.value_words(number)]
        plain = [v for v in values if not _codes(v)]
        code_text = ' '.join(c.upper().replace(' ', '') for c in codes[:1])
        state = {'spent': 0, 'asked': []}
        opened = self.g3_car_opened
        mine = lambda: set(self.item_ids(number))

        def unread_open(deep=False) -> bool:
            pool = sorted((i for i in listed(number) if i not in self.full and i not in opened), key=lambda i: not shows(i, others))
            pool = [i for i in pool if not deep or shows(i, others)][:2]
            opened.update(pool)
            if pool and state['spent'] < cap and left() > keep + 1:
                at = self.step
                self.fill_facts(pool, keep)
                state['spent'] += max(0, self.step - at)
            return any(shows(i, others) for i in listed(number, True))

        def walk(start, pages, use, deep=False) -> int:
            schema = self.schemas.get(use)
            faults = []
            args = _shape(dict(start), schema, 'args', faults)
            limit = min(cap, max(2, self.max_steps // G3_CAR_SHARE)) if deep else cap
            floor = max(keep, self.max_steps // 2) if deep else keep
            walked = set()
            idle, first = 0, -1
            while pages > 0 and not faults and state['spent'] < limit and not self.finished and left() > floor and self.clock() <= HUNT_BY + HUNT_GRACE:
                pages -= 1
                mark = self.call_mark(use, args)
                if mark in walked:
                    break
                walked.add(mark)
                cached = mark in self.read_calls
                if cached:
                    seen = self.read_calls[mark]
                else:
                    size, had = len(self.rows), (mine() if deep else set())
                    reply = self.act(use, args)
                    state['spent'] += 1
                    if reply is None:
                        break
                    self.observe(use, seen := reply.get('observation'))
                    grew = bool(mine() - had) if deep else len(self.rows) > size
                    idle = 0 if grew else idle + 1
                first = len(self.records_in(seen)) if first < 0 else first
                hit = unread_open(deep)
                if (self.g3_car_enough(number, others) if deep else hit) or idle >= (G3_CAR_DRY if deep else 2):
                    break
                nxt = self.paging(use, seen)
                if not nxt or nxt[3] is None:
                    break
                args = _shape(dict(args, **{nxt[2]: nxt[3]}), schema, 'args', faults)
            return first
        ask = lambda text: dict(base, **{field: text})
        shelf = self.g3_shelf_plan(number)
        lead, coded = ' '.join(values + [noun]).strip(), ('%s %s' % (noun, code_text)).strip()
        steps = [('main', lead, ask(lead))]
        if shelf:
            steps.append(('shelf', 'shelf ' + str(next(iter(shelf[1].values()), ''))[:40], shelf[1]))
        steps.append(('code', coded, ask(coded)))
        steps += [('series', '%s %s' % (noun, x), ask('%s %s' % (noun, x))) for x in self.g3_car_series(codes)]
        steps += [('plain', q, ask(q)) for q in dict.fromkeys([' '.join(plain + [noun]).strip(), noun]) if q]
        if self.brief.get('pick') == 'cheapest':
            first_q = self.g3_first_query(number, tool, base, field)
            if first_q:
                steps.insert(0, ('first', str(first_q.get(field) or ''), first_q))
        asked = state['asked']
        dead = False
        done = unread_open()
        for kind, label, args in steps:
            if done or state['spent'] >= cap or label in asked or (dead and kind == 'series'):
                continue
            asked.append(label)
            if kind == 'first':
                walk(args, G3_CAR_DEEP, tool, True)
            else:
                use = shelf[0] if kind == 'shelf' and shelf else tool
                dead = walk(args, G3_CAR_PAGES, use) == 0 and kind == 'code' or dead
            done = unread_open()
        for seed in self.g3_car_seeds(number, codes, needs)[:G3_CAR_SEEDS]:
            query = self.g3_car_query(seed)
            if not (done or state['spent'] >= cap or not query or query in asked):
                asked.append(query)
                walk(ask(query), 3, tool)
                done = unread_open()
        return state['spent']

    def g3_shelf_plan(self, number) -> tuple[str, dict[str, Any]] | None:
        tool = self.roles.get('search')
        schema = self.schemas.get(tool or '') or {}
        props = schema.get('properties') or {}
        textual = lambda spec: isinstance(spec, dict) and 'string' in _kinds(spec)
        shelf = [name for name in props if textual(props[name]) and re.search(SHELF_ARG, _snake(name), re.I)]
        cat_key = self.category_key()
        labels = []
        for ident in self.item_ids(number) if cat_key else ():
            tag = (self.rows.get(ident) or {}).get(cat_key)
            if tag:
                labels.append(str(tag))
        if not (tool and labels and len(shelf) == 1):
            return None
        arg, = shelf
        label = max(sorted(set(labels)), key=labels.count)
        named = (props[arg] or {}).get('enum')
        if isinstance(named, list):
            bare = self.g3_bare
            targets = bare(label), bare(self.items[number - 1].shelf)
            label = next(filter(lambda o: isinstance(o, str) and bare(o) in targets, named), None)
            if label is None:
                return None
        args = {arg: label}
        for key in (k for k in props if k != arg):
            options = props[key].get('enum') if isinstance(props[key], dict) else None
            if not isinstance(options, list) or len(options) < 2:
                continue
            args[key] = next(filter(lambda o: isinstance(o, str) and re.search(LIST_MODE, o, re.I), options), None)
            if args[key] is None:
                return None
        faults = []
        shaped = _shape(args, schema, 'args', faults)
        return (tool, shaped) if not faults else None

    @_soft(lambda: '')
    def g3_car_text(self, number) -> str:
        needs, codes = self.g3_car_needs(number)
        if not codes:
            return ''
        code = codes[0].upper().replace(' ', '')
        strict = self.g3_car_list(number)
        found = strict[:G3_CAR_SHOWN]
        found += [i for i in self.g3_car_list(number, False, False) if i not in found][:max(0, G3_CAR_SHOWN - len(found))]
        name = self.items[number - 1].name
        if not found:
            return f"no {name} listing seen so far states, in its own text, a fit to {code} (the code itself or a series covering it) without breaking another of its requirements; a listing stating no such fit does not meet '{needs[0]}'"
        cheap = ' (price not checked: the pick rule still wants the cheapest listing that fits)' if self.brief.get('pick') == 'cheapest' else ''
        series = ', '.join(self.g3_car_series(codes)) or code
        tags = ['%s (%g%s%s)' % (i, self.price_of(i), ', read' if i in self.full else ', not read yet', '' if i in strict else ', fits a conditional requirement only where its condition lifts it') for i in found]
        return f"{name} listings{cheap} stating in their own text a fit to {code} (the code itself or a series that covers it, such as {series}): " + ', '.join(tags) + f"; a {name} listing with no such fit stated in its text fails '{needs[0]}'"

    def g3_car_open(self, moved) -> str:
        if not G3_ON or self.finished:
            return moved
        room = max(G3_CAR_STEPS - 2, self.max_steps // 8)
        cap = getattr(self, 'g1_open_room', None)
        try:
            room = min(room, int(cap())) if callable(cap) else room
        except Exception:
            pass
        if room <= 0:
            return moved
        notes = []
        try:
            for number in range(1, len(self.items) + 1):
                if room <= 0 or not self.g3_car_needs(number)[1]:
                    continue
                used = self.g3_car_sweep(number, 'opening', min(G3_CAR_STEPS, room))
                room -= used
                spend = getattr(self, 'g1_open_spend', None)
                if not used:
                    continue
                if callable(spend):
                    spend(used)
                notes.append(self.g3_car_text(number))
        except Exception:
            pass
        if not notes:
            return moved
        return (moved + '\n' if moved else '') + "[car fit: Cairn looked for listings stating a fit to the shopper's code] " + ' | '.join(filter(None, notes))

    def g3x_car_gaps(self, cart) -> Any:
        for number in range(1, len(self.items) + 1):
            needs, codes = self.g3_car_needs(number)
            if codes and not any(i in cart and self.g3_car_fit(i, codes) for i in self.item_ids(number)):
                yield number, needs, codes

    @_soft(lambda: '')
    def g3_car_note(self) -> str:
        if not G3_ON or self.buys:
            return ''
        lines = [t for t in (self.g3_car_text(n) for n, _, _ in self.g3x_car_gaps(self.cart_ids())) if t]
        if not lines:
            return ''
        self.g3_car_seen.add(_dump(lines))
        return '\n[car fit] ' + ' | '.join(lines)

    @_soft(lambda: '')
    def g3_car_hold(self) -> str:
        if not G3_ON or self.left() <= self.tail() + G3_FIGURE_ROOM:
            return ''
        cart = self.g3x_held()
        held, fit = self.g3_car_held, self.g3_car_fit
        parts = []
        for number, item in enumerate(self.items, 1):
            needs, codes = self.g3_car_needs(number)
            ours = self.item_ids(number) if codes and cart else []
            for line in [i for i in cart if i in ours] if codes else []:
                if line in held or fit(line, codes):
                    continue
                held.add(line)
                self.g3_car_sweep(number, 'checkout')
                found = [i for i in self.g3_car_list(number) if i != line][:G3_CAR_SHOWN]
                head = "%s (%s) states no fit to %s in its own text and so fails '%s'" % (line, item.name, codes[0].upper().replace(' ', ''), needs[0])
                if found:
                    head += '; listings whose text gives that fit: ' + ', '.join('%s at %g%s' % (i, self.price_of(i), '' if i in self.full else ' (not read yet)') for i in found)
                else:
                    head += "; no listing seen so far states it: search for the item with its other required values and page on, checking each row's text for the fit"
                parts.append(head)
        if not parts:
            return ''
        return '[Cairn] %s. Swap that line for a listing that gives the fit and meets its other requirements, then check out.' % '. '.join(parts)

    @_soft(lambda: '')
    def g3_car_decline(self) -> str:
        if not G3_ON or self.g3_car_declined:
            return ''
        offers = []
        for number, needs, _ in self.g3x_car_gaps(self.cart_ids()):
            self.g3_car_sweep(number, 'decline')
            sound = [i for i in self.g3_car_list(number, True) if not self.g3_car_against(i, number, needs, True)]
            if sound[:G3_CAR_SHOWN]:
                shown = sound[:G3_CAR_SHOWN]
                offers.append('item %d (%s): %s' % (number, self.items[number - 1].name, ', '.join(shown)))
                self.leads = self.leads + list(filter(lambda i: i not in self.leads, shown))
        if not offers:
            return ''
        self.g3_car_declined = True
        return "Listings whose own text gives a fit to the shopper's code: %s. Open those not read yet, put the one meeting the other requirements in the cart at the requested quantity (following the pick rule) and check out; end without buying only if every one of them fails a requirement." % '; '.join(offers)

    def g3_car_picks(self, number) -> list[str]:
        needs, codes = self.g3_car_needs(number) if G3_ON else ([], [])
        if not codes:
            return []
        loose = lambda i: i not in self.cart_lines and not self.g3_car_against(i, number, needs, True)
        try:
            picks = list(filter(loose, self.g3_car_list(number, True)))
            unread = [] if picks else [i for i in self.g3_car_list(number) if i not in self.full and i not in self.cart_lines]
            if unread and self.left() >= self.tail() + 3 and self.model_room() > 5:
                self.fill_facts(unread[:1], self.tail() + 2)
                picks = list(filter(loose, self.g3_car_list(number, True)))
            return picks
        except Exception:
            return []
    def g3_variant_list(self, text, unit=None) -> bool:
        low = re.sub('(?<=\\d),(?=\\d{3}\\b)', '', str(text or '').lower())
        distinct = set()
        for piece in re.split('\\s*(?:[,;/|]|\\bor\\b)\\s*', low):
            if not piece.strip():
                continue
            figures = tuple(self.g3_figures(piece, unit)) if unit else tuple(float(n) for n in re.findall('\\d+(?:\\.\\d+)?', piece))
            if figures:
                distinct.add(figures)
        return len(distinct) >= 2

    def g3_all_inside(self, text, bound) -> bool:
        figures = self.g3_figures(text, bound['unit'])
        if not figures or self.g3_variant_list(text, bound['unit']):
            return False
        return all(self.g3_inside(f, bound) for f in figures)

    @staticmethod
    def g3_main_value(value) -> str | None:
        head, *rest = re.split('\\s*([,;(])\\s*', value.strip(), maxsplit=1)
        tail = rest[1] if len(rest) == 2 else ''
        return None if tail and not re.match(G3_COMPARE, tail.lower()) else head.strip()

    @_soft(None)
    def g3_alias_key(self, number, need) -> tuple[str, str, list[str]] | None:
        prop = need.partition(':')[0].strip()
        value = self.g3_main_value(need.partition(':')[2])
        if value is None:
            return None
        low = value.lower()
        if not (prop and value) or any(re.search(rule, x) for rule, x in (('\\d', value), (G3_COMPARE, low), (G3_COND, low))):
            return None
        if len(self.g3_alts(value)) > 1 or _codes(value) or self.g3_link_need(number, value):
            return None
        tokens = self.g3_tokens
        want = tokens(value, True)
        if not want[1]:
            return None
        hits = {}
        kinds = {}
        for ident in (i for i in self.full if self.g3_line_item(i) == number):
            record = self.full.get(ident) or {}
            block = _fact_block(record) or {}
            scalars = [k for k, v in record.items() if not isinstance(v, (dict, list))]
            if any(self.g3_part_named(k, prop) for k in [*block, *scalars]):
                return None
            for key, text in block.items():
                got = tokens(str(text))
                kinds.setdefault(_words(key), set()).add(frozenset(got[1]))
                if got == want:
                    hits.setdefault(_words(key), set()).add(ident)
        if len(hits) != 1:
            return None
        ((key, ids),) = hits.items()
        enough = len(ids) >= G3_ALIAS_READS and len(kinds.get(key, ())) >= G3_ALIAS_KINDS
        return (key, value, sorted(ids)) if enough else None

    def g3_alias_fault(self, line, number, need, block) -> tuple[list[str], str, list[str]] | None:
        if not (found := self.g3_alias_key(number, need)):
            return None
        key, value, ids = found
        keys = [k for k in block if _words(k) == key]
        if keys and line not in ids and not any(self.g3_holds(value, str(block[k])) for k in keys):
            return keys, value, [i for i in ids if i != line]
        return None

    def g3_alias_text(self, line, number, need, block, cart, units) -> str:
        keys, value, seen = self.g3_alias_fault(line, number, need, block) or ([], need, [])
        if not keys:
            return ''
        price = self.price_of
        key, qty = keys[0], self.items[number - 1].qty
        rest = sum((price(i) or 0.0) * units.get(i, 0) for i in cart if i != line)
        alts = []
        for ident in self.g3x_by_price(seen):
            cost = price(ident)
            if not (ident in cart or cost is None or not self.buyable(ident) or self.g3x_too_dear(cost, rest, qty)):
                alts.append('%s (%g each)' % (ident, cost))
                if len(alts) >= G3_FIGURE_ALTS:
                    break
        text = "%s states %s='%s', whereas the listings of that item read so far (%s) file '%s' under that same key: the store keeps '%s' as %s, and this line lacks it" % (line, key, str(block[key])[:40], ', '.join(seen[:3]), value, need, key)
        if alts:
            return text + ". Already-read listings whose %s is '%s', lowest price first, within the budget: %s" % (key, value, ' | '.join(alts))
        return text + ". Search for listings using '%s' and check their %s before choosing one" % (value, key)

    @_soft('')
    def g3_alias_note(self, ids) -> str:
        notes = []
        for line, number in ((i, self.g3_line_item(i)) for i in ids):
            block = self.g3x_block(line)
            if not number or not block:
                continue
            for need in (x for n, x in self.needs_now() if n == number):
                fault = self.g3_alias_fault(line, number, need, block)
                if fault:
                    keys, value, seen = fault
                    notes.append("'%s': read listings of that item file '%s' under the key '%s' (%s); %s gives %s='%s'" % (need, value, keys[0], ', '.join(seen[:3]), line, keys[0], str(block[keys[0]])[:40]))
        head = ('\n\nSTORE KEYS UNDER WHICH THE STORE FILES A REQUIREMENT OF ANOTHER NAME:\n' + '\n'.join(notes[:3])) if notes else ''
        return head + self.g3_variant_note(ids) + self.g3_text_note(ids)

    def g3_variant_note(self, ids) -> str:
        item_of = self.g3_line_item
        numbers = set(map(item_of, ids)) - {0}
        pool = [i for i in ids if i in self.full] + [i for i in self.full if i not in ids and item_of(i) in numbers]
        notes = []
        for ident in pool:
            number = item_of(ident)
            for need in (x for n, x in self.needs_now() if n == number):
                got = self.g3_variant(ident, need)
                if got:
                    notes.append("%s: its own %s='%s' marks it as one particular listed choice, so '%s' is not met" % (ident, got[0], got[1][:40], need))
        return '\n\nLISTINGS THAT ARE A DIFFERENT ONE OF THE CHOICES THEIR ATTRIBUTE LISTS (not a cart line, not a better pick):\n' + '\n'.join(notes[:4]) if notes else ''

    @staticmethod
    def g3_pf_fold(word) -> str:
        if len(word) > 4 and re.search('(?:ch|sh|x|ss)es$', word):
            cut = 2
        else:
            cut = 1 if len(word) > 3 and word[-1:] == 's' and word[-2:] != 'ss' else 0
        return re.sub('our$', 'or', word[:len(word) - cut])

    def g3_pf_tokens(self, text) -> list[str]:
        bare = re.sub('\\([^)]*\\)', ' ', str(text or '').lower())
        return [self.g3_pf_fold(t) if t.isalpha() else t for t in re.findall('\\d+(?:\\.\\d+)?|[a-z]+', bare) if t != 'the']

    @staticmethod
    def g3_pf_items(value, slashes=True, brackets=True) -> list[str]:
        raw = str(value)
        splitter = '(?<!\\d),|,(?!\\d)|;|\\||\\bor\\b'
        if slashes:
            splitter += '|(?<!\\d)/|/(?!\\d)'
        out = [p.strip() for p in re.split(splitter, raw) if p and p.strip()]
        if brackets:
            out.extend(b.strip() for b in re.findall('\\(([^)]*)\\)', raw) if b.strip())
        return out

    def g3_pf_attrs(self, block, prop) -> tuple[str, list[str]]:
        keys = [k for k in block if not re.match(G3_PF_EMPTY, str(block[k]).strip().lower())]
        six = lambda t: frozenset(w[:6] for w in _words(t).split())
        loose = lambda k: _names(six(prop), six(k)) and not (six(k) - six(prop) and len(self.g3_pf_items(block[k], brackets=False)) > 1)
        for tier, test in (('a', lambda k: _words(k) == _words(prop)), ('b', lambda k: _spelled(k) == _spelled(prop)), ('c', loose)):
            picked = list(filter(test, keys))
            if picked:
                return tier, picked
        return '', []

    def g3_pf_value(self, value) -> str | None:
        text = str(value)
        if text not in _FIRST_SPELLING:
            return text
        spellings = {tuple(self.g3_pf_tokens(p)) for p in re.split('(?<!\\d),|,(?!\\d)', text) if p.strip()}
        return None if len(spellings) > 1 else _FIRST_SPELLING[text]

    def g3_pf_qty(self, text) -> tuple[float, str] | None:
        m = re.fullmatch('\\s*(\\d+(?:,\\d{3})*(?:\\.\\d+)?)\\s*([a-z]*)\\.?\\s*', str(text).lower())
        if m is None:
            return None
        figure, unit = m.groups()
        return float(figure.replace(',', '')), self.g3_pf_fold(unit) if unit else ''

    def g3_pf_lead_qty(self, text) -> tuple[float, str] | None:
        low = str(text).lower()
        if re.search(G3_PF_RANGE, low):
            return None
        head = re.match('\\s*(\\d+(?:,\\d{3})*(?:\\.\\d+)?)\\s*([a-z]+)?', low)
        return self.g3_pf_qty(head.group(0)) if head else None

    def g3_pf_plain(self, prop, key, item, want) -> bool:
        toks = self.g3_pf_tokens
        a, b = toks(item), toks(want)
        if a and a == b:
            return True
        size = len(b)
        if b and any(t[0].isdigit() for t in b) and len(a) > size and a[:size] == b and all(map(str.isalpha, a[size:])):
            return True
        if G3_SERIES_PREFIX and self.g3_series_prefix(item, want):
            return True
        drop = set(toks(prop)).union(toks(_words(key)))
        kept = list(filter(lambda t: t not in drop, a))
        if kept and kept == list(filter(lambda t: t not in drop, b)):
            return True
        q = self.g3_pf_qty(want)
        if not q or not q[1]:
            return False
        figures = (self.g3_pf_qty(p) or self.g3_pf_lead_qty(p) for p in self.g3_pf_items(item, slashes=False))
        return any(got and got[1] == q[1] and abs(got[0] - q[0]) < 1e-09 for got in figures)

    @staticmethod
    def g3_series_prefix(item, want) -> bool:
        raw = re.findall('[a-z0-9.]+', re.sub('\\([^)]*\\)', ' ', str(item).lower()))
        need = re.findall('[a-z0-9.]+', str(want).lower())
        n = len(need)
        if n < 2 or not re.search('\\d', need[-1]) or not any(t.isalpha() and len(t) >= 2 for t in need):
            return False
        return len(raw) > n and raw[:n] == need and not raw[n].replace('.', '').isdigit()

    def g3_pf_limit(self, value) -> tuple[str, str] | None:
        low = ' '.join(value.lower().split())
        table = ((G3_PF_NOT_UP, 'le', False), (G3_PF_NOT_DOWN, 'ge', False), (G3_PF_GE, 'ge', False), (G3_PF_GT, 'gt', False),
                 (G3_PF_LE, 'le', False), (G3_PF_LT, 'lt', False), (G3_PF_GE_END, 'ge', True), (G3_PF_LE_END, 'le', True))
        for pattern, op, trailing in table:
            m = (re.search if trailing else re.match)(pattern, low)
            if m:
                return op, (low[:m.start()] if trailing else low[m.end():]).strip()
        return None

    @staticmethod
    def g3_pf_compare(op, want, got) -> bool | None:
        (wn, wu), (gn, gu) = want, got
        if wu and gu and wu != gu:
            return None
        return {'ge': gn >= wn - 1e-09, 'gt': gn > wn, 'le': gn <= wn + 1e-09}.get(op, gn < wn)

    @_soft('')
    def g3_need_proof(self, ident, need, veto=True) -> str:
        prop, value = need.partition(':')[0].strip(), need.partition(':')[2].strip()
        if not (prop and value) or need in [n for _, n in self.refs]:
            return ''
        if veto and any(_same_prop(prop, p) for p, _ in self.overrides(ident)):
            return ''
        if self.g3_code_barred(ident, need):
            return ''
        record = self.full.get(ident) or self.rows.get(ident) or {}
        block = _fact_block(record) or {}
        tier, keys = self.g3_pf_attrs(block, prop)
        toks, plain_hit = self.g3_pf_tokens, self.g3_pf_plain
        vals = dict(zip(keys, map(self.g3_pf_value, (block[k] for k in keys))))
        if None in vals.values():
            return ''
        say = lambda k: '%s=%s' % (k, vals[k][:60])
        every = tier in ('a', 'b')

        def matched(wants) -> str:
            hits = [k for k in keys if any(plain_hit(prop, k, part, w) for w in wants for part in self.g3_pf_items(vals[k]))]
            return say(hits[0]) if hits and (len(hits) == len(keys) or not every) else ''
        said = matched([value]) if keys else ''
        if said:
            return said
        low = ' '.join(value.lower().split())
        limit = self.g3_pf_limit(low)
        if limit is not None:
            want = self.g3_pf_qty(limit[1])
            if not (want and keys):
                return ''
            for k in keys:
                got = self.g3_pf_qty(vals[k]) or (self.g3_pf_lead_qty(vals[k]) if want[1] else None)
                if not (got and self.g3_pf_compare(limit[0], want, got)):
                    return ''
            return say(keys[0])
        neg = re.match(G3_PF_NOT, low)
        rest = low[neg.end():].strip() if neg else ''
        if neg and not re.search('[a-z]{3,}(?:ed|able|ible)$', rest):
            if not (keys and rest) or re.match('[a-z]+\\s+than\\b', rest):
                return ''
            banned = toks(rest)
            if any(toks(vals[k]) == banned or (banned and set(banned) <= set(toks(vals[k]))) for k in keys):
                return ''
            return say(keys[0])
        if re.search(G3_PF_REL, low):
            return ''
        alts = [a.strip() for a in re.split('\\s*,\\s*|\\s+or\\s+', value) if a.strip()] if re.search('\\bor\\b', low) else [value]
        if keys:
            return matched(alts) if len(alts) > 1 else ''
        cat_key = self.category_key()
        texts = [toks(str(v)) for k, v in record.items() if isinstance(v, str) and k != cat_key]
        for a in alts:
            want = toks(a)
            width = len(want)
            if any(t.isalpha() and len(t) >= 2 for t in want) and any(have[i:i + width] == want for have in texts for i in range(len(have) - width + 1)):
                return '"%s" in its text' % a
        return ''

    def g3_pf_unit_gap(self, ident, need) -> str:
        prop, _, value = need.partition(':')
        limit = self.g3_pf_limit(' '.join(value.strip().lower().split()))
        want = limit and self.g3_pf_qty(limit[1])
        if not (want and want[1]):
            return ''
        block = self.g3x_block(ident)
        qty, lead = self.g3_pf_qty, self.g3_pf_lead_qty
        for key in self.g3_pf_attrs(block, prop.strip())[1]:
            said = str(block[key])
            got = qty(said) or lead(said)
            if got and got[1] and got[1] != want[1]:
                return '%s=%s' % (key, said[:40])
        return ''

    def g3_pf_shown(self, ident, need) -> bool:
        prop, _, value = need.partition(':')
        low = ' '.join(value.strip().lower().split())
        if not self.g3_pf_limit(low) and not re.match(G3_PF_NOT, low):
            return True
        if not self.g3_pf_attrs(self.g3x_block(ident), prop.strip())[1]:
            return True
        return bool(self.g3_need_proof(ident, need, False) or self.g3_pf_unit_gap(ident, need))

    def g3_code_barred(self, ident, need) -> bool:
        codes = _codes(need.partition(':')[2])
        if not codes:
            return False
        mark = self.fit_index()['marks'].get(ident)
        if mark is None:
            record = self.full.get(ident) or self.rows.get(ident) or {}
            parts = [str(v) for v in record.values() if isinstance(v, str)]
            pairs = ['%s %s' % kv for sub in record.values() if isinstance(sub, dict) for kv in sub.items() if isinstance(kv[1], str)]
            text = '%s %s' % (' '.join(parts), '. '.join(pairs))
            mark = _fit_marks(text)
            self.g3_fit_marks(mark, text)
        crossed = lambda bar, code: _code_hit(bar, code) or _code_hit(code, bar)
        return any(crossed(bar, code) for bar in set(mark.get('bars') or []) for code in codes)

    def g3_store_field(self, key) -> bool:
        name = _words(key)
        total, owners = 0, []
        for ident, record in self.full.items():
            number = self.g3_line_item(ident)
            block = _fact_block(record)
            if not block:
                continue
            total += 1
            if any(_words(k) == name for k in block):
                owners.append(number)
        return total >= 4 and 2 * len(owners) >= total and len(set(owners)) >= min(2, len(self.items))

    def g3_variant_text(self, line, number, need, cart) -> str:
        k2, v2 = self.g3_variant(line, need) or ('', '')
        prop, value = need.partition(':')[0].strip(), need.partition(':')[2].strip()
        stating = [i for i in self.g3x_by_price(self.full) if i not in cart and self.g3_line_item(i) == number and self.buyable(i) and self.shows_need(i, need)][:G3_FIGURE_ALTS]
        text = "%s's attribute for %s lists several options, and its own %s='%s' names which one this listing is, so '%s' is not met" % (line, prop, k2, v2[:40], need)
        if not stating:
            return text + '. Look for a listing whose own record gives %s' % value
        return text + '. Already-read listings that state it: ' + ', '.join('%s (%g)' % (i, self.price_of(i)) for i in stating)

    @_soft('')
    def g3_cart_note(self, name) -> str:
        if not G3_ON or name != self.roles.get('cart') or self.finished:
            return ''
        cart = self.g3x_held()
        units = dict((i, self.held_units(i) or 0) for i in cart)
        held, noted = self.g3x_refs(), self.g3_cart_noted
        notes = []
        for line in cart:
            number, block = self.g3_line_item(line), self.g3x_block(line)
            for need in ([x for n, x in self.needs_now() if n == number and x not in held] if number and block else []):
                mark = '%s|%s' % (line, need)
                if mark in noted:
                    continue
                if self.g3_variant(line, need):
                    text = self.g3_variant_text(line, number, need, cart)
                elif self.g3_bound(need) and self.g3_unkeyed(line, number, need, block):
                    text = self.g3_unkeyed_text(line, number, need, cart, units)
                else:
                    continue
                noted.add(mark)
                notes.append(text)
        return '\n[Cairn] %s. Checkout would refuse that line as it stands: swap it out now.' % '. '.join(notes[:3]) if notes else ''

    def g3_variant(self, ident, need) -> tuple[str, str] | None:
        prop, _, value = need.partition(':')
        low = ' '.join(value.strip().lower().split())
        if not prop.strip() or not low or any(re.search(rule, low) for rule in (G3_COMPARE, G3_COND, '\\d')):
            return None
        toks = self.g3_pf_tokens
        block = dict((k, v) for k, v in self.g3x_block(ident).items() if not re.match(G3_PF_EMPTY, str(v).strip().lower()))
        keys = [k for k in block if _spelled(k) == _spelled(prop.strip())] or self.g3_pf_attrs(block, prop.strip())[1]
        wants = list(map(toks, self.g3_alts(low)))
        if any(toks(v) in wants for k, v in block.items() if k not in keys):
            return None
        for k in keys:
            if str(block[k]) in _FIRST_SPELLING:
                continue
            choices = list(map(toks, self.g3_pf_items(block[k], slashes=False, brackets=False)))
            if len(choices) >= 3 and any(w in choices for w in wants):
                taken = _spelled(prop) | _spelled(k)
                for k2, v2 in block.items():
                    if k2 not in keys and not _spelled(k2) & taken and self.g3_store_field(k2):
                        own = toks(v2)
                        if own and own in choices and own not in wants:
                            return k2, str(v2)
        return None

    def g3_shows(self, ident, need) -> str:
        if self.g3_code_barred(ident, need) or self.g3_variant(ident, need):
            return ''
        self.g3_in_shows = True
        try:
            said = self.shows_need(ident, need)
        finally:
            self.g3_in_shows = False
        if not said:
            said = self.g3_need_proof(ident, need)
            if said:
                self.g3_proof_log(ident, need, said)
        return said

    def g3_proof_log(self, ident, need, proof) -> None:
        self.g3_proofs_seen.add(f'{ident}|{need}')

    def g3_old_states(self, block, prop, value) -> bool:
        split = lambda text: set(re.sub('[,/;|]', ' ', _words(text)).split())
        words = split(value)
        if not words or re.search(G3_COMPARE, value.lower()):
            return False
        name = _spelled(prop)
        return any(words <= split(str(block[k])) for k in block if _names(name, _spelled(k)))

    def g3_states_needs(self, ident, number) -> bool:
        block = self.g3x_block(ident)
        mine = [need for owner, need in self.needs_now() if owner == number]
        return all(self.g3_old_states(block, need.partition(':')[0], need.partition(':')[2]) or self.g3_need_proof(ident, need, False) for need in mine)

    def g3_kin_words(self, record) -> set[str]:
        cat_key = self.category_key()
        texts = [str(v) for k, v in (record or {}).items() if isinstance(v, str) and k != cat_key]
        return set(re.findall('[a-z0-9]+', max(texts, key=len).lower())) if texts else set()

    def g3_kin_miss(self, ident) -> tuple[int, str] | None:
        number = self.g3_line_item(ident)
        held = self.g3x_refs()
        needs = [x for n, x in self.needs_now() if n == number and x not in held and ':' in x]
        if not number or len(needs) < 2:
            return None
        missed = list(filter(lambda x: not self.shows_need(ident, x), needs))
        if len(missed) != 1:
            return None
        miss, = missed
        raw_prop, _, value = miss.partition(':')
        prop, low = raw_prop.strip(), value.strip().lower()
        if any(re.search(rule, low) for rule in ('\\d', G3_COMPARE, G3_COND, G3_PF_REL, '\\bor\\b')):
            return None
        toks = self.g3_pf_tokens
        block = dict(kv for kv in self.g3x_block(ident).items() if not re.match(G3_PF_EMPTY, str(kv[1]).strip().lower()))
        tier, keys = self.g3_pf_attrs(block, prop)
        keys = [k for k in block if _spelled(k) == _spelled(prop)] if tier == 'a' else keys
        if not keys:
            return None
        want, name = set(toks(value)), set(t for t in toks(raw_prop) if len(t) > 2)
        for have in map(set, map(toks, (block[k] for k in keys))):
            if (want and want <= have) or (name and name <= have):
                return None
        return number, miss

    def g3_kin_fits_task(self) -> bool:
        steps = self.brief.get('steps')
        if not (isinstance(steps, int) and not isinstance(steps, bool) and steps > 0):
            steps = self.max_steps
        return len(self.items) <= G3_KIN_ITEMS and steps < G3_KIN_STEPS

    def g3_kin_pick(self) -> tuple[str, str, list[str]] | None:
        held = self.g3x_refs()
        full, seen, buyable, item_of = self.full, self.seen_order, self.buyable, self.g3_line_item
        words_of = self.g3_kin_words
        fitted = {}
        for near, got in ((i, self.g3_kin_miss(i)) for i in reversed(list(full))):
            if not got:
                continue
            number, need = got
            if number not in fitted:
                wanted = [x for n, x in self.needs_now() if n == number and x not in held and ':' in x]
                proven = lambda i: all(self.shows_need(i, x) or self.g3_need_proof(i, x) for x in wanted)
                fitted[number] = any(item_of(i) == number and buyable(i) and proven(i) for i in list(full) + [i for i in seen if i not in full])
            mine = set() if fitted[number] else words_of(full[near])
            if fitted[number] or len(mine) < G3_KIN_WORDS:
                continue
            offered = self.g3_kin_offered
            pool = [i for i in seen if i not in full and i not in offered and buyable(i) and item_of(i) == number and self.g3_in_budget(i, number)]
            kin = []
            for ident in pool:
                other = words_of(self.rows.get(ident) or {})
                if other and len(mine & other) >= G3_KIN_SHARE * len(mine | other):
                    kin.append(ident)
            if kin:
                return near, need, kin[:max(1, self.compare_room())]
        return None

    @_soft('')
    def g3_kin(self, reading) -> str:
        if not (G3_ON and reading) or self.finished or self.g3_kin_done >= G3_KIN_TIMES or self.clock() > HUNT_BY or self.rushed():
            return ''
        room = self.tail() + G3_KIN_KEEP
        if self.left() <= room or not self.g3_kin_fits_task():
            return ''
        got = self.g3_kin_pick()
        if got is None:
            return ''
        near, need, kin = got
        self.g3_kin_offered.update(kin)
        texts = self.fill_facts(kin, self.tail() + G3_KIN_KEEP)
        if not texts:
            return ''
        self.g3_kin_done += 1
        prop = need.partition(':')[0].strip()
        return "\n[Cairn] %s meets every requirement except '%s': its own %s disagrees. The rows below share its description, so they are the same product from other sellers, and Cairn has read them: judge the %s of each against the request.\n%s" % (near, need, prop, prop, '\n'.join(texts))

    def g3_ovr_queries(self, number, resolved) -> list[str]:
        plain = [v for v, _ in self.value_words(number)]
        held = self.g3x_refs()
        alts = []
        for low in (x.partition(':')[2].strip().lower() for n, x in self.needs_now() if n == number and x not in held):
            if len(alts) >= G3_OVR_ALTS or not re.search('\\bor\\b', low):
                continue
            if any(re.search(rule, low) for rule in (G3_COMPARE, G3_PF_REL, '\\b(?:page|shown)\\b')):
                continue
            for a in map(str.strip, re.split('\\s*,\\s*|\\s+or\\s+', re.sub('^(?:either|one of|any of)\\s+', '', low))):
                if a and len(a.split()) <= G3_OVR_ALT_WORDS and len(alts) < G3_OVR_ALTS:
                    alts.append(a)
        noun = self.hunt_words(number)[0]
        lead = ' '.join([resolved] + plain[:2])
        return [' '.join(filter(None, (lead, a, noun))) for a in alts] or [' '.join(filter(None, (lead, noun)))]

    def g3_covers(self, part, device, index) -> bool:
        codes = set(index['marks'].get(device, {}).get('codes') or [])
        if not codes:
            return False
        bars = set(index['marks'].get(part, {}).get('bars') or [])
        touches = lambda pool: any(_code_hit(p, c) for p in pool for c in codes)
        return touches(self.fit_set(part, index)) and not touches(bars)

    def g3_ovr_meets(self, ident, number, held, resolved) -> bool:
        refs, shows = self.g3x_refs(), self.shows_need
        for need in (x for n, x in self.needs_now() if n == number):
            if need not in refs:
                if not shows(ident, need):
                    gap = self.g3_pf_unit_gap(ident, need)
                    if not gap:
                        return False
                    self.g3_ovr_gaps.setdefault(ident, []).append("%s for '%s'" % (gap, need))
                continue
            value = resolved if need == held else self.ref_values.get(need)
            if not value or not shows(ident, '%s: %s' % (need.partition(':')[0], value)):
                return False
        return True

    @_soft(None)
    def g3_ovr_swap(self) -> tuple[str, str] | None:
        if not G3_ON or self.clock() > HUNT_BY or not self.value_template():
            return None
        cat_key = self.category_key()
        held_refs = self.g3x_refs()
        done, kept, values = self.g3_ovr_done, self.override_held, self.ref_values
        tried = 0
        for line in self.cart_ids():
            tag = (self.rows.get(line) or {}).get(cat_key) if cat_key else None
            number = self.owner_of(str(tag or '')) if cat_key else 0
            if number and tried < G3_OVR_LINES:
                for prop, _ in self.overrides(line):
                    held = next(filter(lambda x: x in held_refs and _same_prop(x.split(':', 1)[0], prop), (x for n, x in self.needs_now() if n == number)), None)
                    mark = '%s|%s' % (line, _words(prop))
                    resolved = str(values.get(held) or '').strip() if held else ''
                    low = resolved.lower()
                    if not held or mark in done or mark not in kept or not resolved:
                        continue
                    if len(resolved.split()) > G3_OVR_REF_WORDS or low in held.lower() or re.search(G3_PF_REL, low):
                        continue
                    done.add(mark)
                    tried += 1
                    if (got := self.g3_ovr_hunt(line, number, held, resolved)) is not None:
                        return got
        return None

    def g3_ovr_hunt(self, line, number, held, resolved) -> tuple[str, str] | None:
        tool, base, field = self.value_template()
        pages, rows = 0, []
        for query in self.g3_ovr_queries(number, resolved):
            used, got = self.g3x_pages(tool, dict(base, **{field: query}), G3_OVR_PAGES, HUNT_KEEP - 1, HUNT_BY + HUNT_GRACE, True)
            pages += used
            rows.extend(i for i in dict.fromkeys(got) if i not in rows)
        if not pages:
            return None
        price, full, buyable, covers = self.price_of, self.full, self.buyable, self.g3_covers
        cost = lambda i: (price(i) or 0.0, i)
        cart = self.cart_ids()
        qty = self.items[number - 1].qty
        index = self.fit_index() if self.bound else None
        parts = [p for p, m in self.bound if m == number]
        refs = self.g3x_refs()
        verified = []
        for p in parts:
            wanted = [x for n, x in self.needs_now() if n == p and x not in refs]
            verified.extend(i for i in self.item_ids(p) if i in full and buyable(i) and price(i) is not None and all(self.shows_need(i, x) for x in wanted))
        cands = [i for i in rows if self.g3_line_item(i) == number and i not in cart and buyable(i) and price(i) is not None and not self.g3x_over(price(i) * qty)]
        if verified and index is not None:
            cands = [i for i in cands if any(covers(v, i, index) for v in verified)]
        cands = sorted(cands, key=cost)
        room = HUNT_FIT_OPENS if self.compare_facts() is not True else 2 * self.compare_room()
        texts = self.fill_facts([i for i in cands if i not in full][:room], self.tail() + 2)
        picks = [i for i in cands if i in full and buyable(i) and self.g3_ovr_meets(i, number, held, resolved)]
        read = '\n'.join(texts) + '\n' if texts else ''
        if not picks:
            return read, ' Cairn searched using the value that listing gives (%s) and read the cheapest rows; none states every requirement, so follow the instruction above.' % resolved
        pick, swap = picks[0], ''
        if index is not None and parts:
            index = self.fit_index()
            if not any(covers(i, pick, index) for i in cart if any(self.g3_line_item(i) == p for p in parts)):
                good = sorted([v for v in verified if covers(v, pick, index)], key=cost)
                swap = good[0] if good else ''
        prop = held.split(':', 1)[0].strip()
        said = " Cairn searched using the value that listing gives (%s): %s (%g each) states %s %s and meets the item's other requirements in its own record" % (resolved, pick, price(pick), prop, resolved)
        gaps = self.g3_ovr_gaps.get(pick) or []
        said += ' (convert and check: %s, stated in another unit)' % '; '.join(gaps[:2]) if gaps else ''
        said += '; with it, change the fitting part line to %s (%g each), which fits it' % (swap, price(swap)) if swap else ''
        cheaper = self.brief.get('pick') == 'cheapest' and (price(pick) or 0.0) * qty < (price(line) or 0.0) * qty - 1e-09
        if not cheaper:
            return read, said + ". Settle the pointed-at listing first; replace %s with %s only if that listing's %s fails the requirement." % (line, pick, prop)
        return read, said + ". It costs less than %s, so %s's pointed-at listing need not be opened: replace %s with %s%s, then check out." % (line, line, line, pick, ' and the part line as named' if swap else '')

    def g3_ovr_text(self, hold) -> str:
        got = self.g3_ovr_swap()
        return got[0] + hold + got[1] if got else hold

    @staticmethod
    def g3_series_stem(code) -> str:
        return re.sub('\\d+$', '', str(code))

    def g3_kin_series(self, namer, families, index) -> list[str]:
        stem = self.g3_series_stem
        stems = {s for s in map(stem, families) if len(re.sub('[^a-z]', '', s.lower())) >= 2}
        named = list((index['marks'].get(namer) or {}).get('named') or [])
        if not stems or any(c in families for c in named):
            return []
        return [c for c in named if c not in families and stem(c) in stems and c != stem(c)]

    def g3_link_pairs(self, part, main, carried, namer, carrier, families, index) -> str:
        if not G3_ON:
            return ''
        price, full = self.price_of, self.full
        live = lambda n: [i for i in self.item_ids(n) if not self.sold_out(i)]
        devices, pieces = live(main), live(part)
        qty_d, qty_p = self.items[main - 1].qty, self.items[part - 1].qty
        cart = set(self.cart_ids())
        pairs = []
        for d in devices:
            options = []
            for q in pieces:
                if (d in cart and q in cart) or price(d) is None or price(q) is None:
                    continue
                ends = (q, d) if carrier == part else (d, q)
                if self.link_holds(*ends, families, index) is not True:
                    continue
                cost = price(d) * qty_d + price(q) * qty_p
                if not self.g3x_over(cost):
                    options.append(((d != namer and d != carried, q not in full, d not in full, cost), d, q, cost))
            if options:
                pairs.append(min(options, key=lambda o: o[0]))
        if not pairs:
            return ''
        pairs.sort()
        shown = []
        for _, d, q, cost in pairs[:G3_KIN_PAIRS]:
            unread = ', '.join(x for x in (d, q) if x not in full)
            shown.append(f'{d} with {q} ({cost:g} together' + (f'; open {unread} to check' if unread else '') + ')')
        return '. No listing seen so far carries that series; pairs seen that share one: ' + '; '.join(shown)

    def g3_switch_flag(self, line, number) -> tuple[str, str, str] | None:
        record = self.full.get(line) or {}
        block = _fact_block(record) or {}
        held = self.g3x_refs()
        holds = self.g3_holds
        loose = ' '.join(self.g3_texts(dict((k, v) for k, v in record.items() if not isinstance(v, dict))))
        rules = ('\\d', G3_COMPARE, G3_COND, G3_PF_REL, '\\bor\\b')
        for need in (x for n, x in self.needs_now() if n == number and x not in held):
            prop, _, value = need.partition(':')
            want = value.strip()
            if not want or any(re.search(rule, want.lower()) for rule in rules) or self.shows_need(line, need):
                continue
            tier, keys = self.g3_pf_attrs(block, prop.strip())
            if tier != 'c' or not keys or any(holds(want, str(block[k])) for k in keys):
                continue
            rest = ' '.join('%s %s' % (_words(k), v) for k, v in block.items() if k not in keys)
            if holds(want, '%s %s' % (loose, rest)):
                return need, keys[0], str(block[keys[0]])
        return None

    def g3_switch_search(self, query, pages, kind='') -> list[str]:
        plan = self.value_template()
        if not plan:
            return []
        tool, base, field = plan
        return self.g3x_pages(tool, {**base, field: query}, pages, HUNT_KEEP, HUNT_BY, False)[1]

    def g3x_pages(self, tool, start, pages, keep, late, by_page) -> tuple[int, list[str]]:
        schema = self.schemas.get(tool)
        faults = []
        args = _shape(start, schema, 'args', faults)
        used, rows = 0, []
        for page in range(pages):
            if faults or self.finished or self.left() <= self.tail() + keep or self.clock() > late:
                break
            if (reply := self.act(tool, args)) is None:
                break
            self.observe(tool, seen := reply.get('observation'))
            used += 1
            rows += [i for i, _ in self.records_in(seen) if i not in rows]
            nxt = self.paging(tool, seen)
            if not nxt or nxt[3] is None or nxt[0] <= (nxt[1] * (page + 1) if by_page else len(rows)):
                break
            args = _shape({**args, nxt[2]: nxt[3]}, schema, 'args', faults)
        return used, rows

    def g3_item_cap(self, number) -> float | None:
        unit = str(self.brief.get('budget_unit') or '').strip().lower()
        name = set(w for w in _stem(self.items[number - 1].name) if len(w) >= 3)
        if not unit or not name:
            return None
        figure = re.compile('(\\d[\\d,]*(?:\\.\\d+)?)\\s*' + re.escape(unit))
        for low in map(lambda rule: str(rule).lower(), _items(self.brief.get('rules'))):
            hit = figure.search(low)
            if hit is not None and name <= _stem(low) and re.search('\\beach\\b|\\bper\\b', low):
                return float(hit.group(1).replace(',', ''))
        return None

    def g3_waiver(self, part, main) -> str:
        host = self.items[main - 1]
        name = set(w for w in _stem(host.name) | _stem(host.shelf or '') if len(w) >= 4)
        for value in (x.partition(':')[2] for n, x in self.needs_now() if n == part):
            hit = re.search('\\b(?:unless|except)\\b(.*)$', value, re.I)
            words = re.findall('[a-z0-9]+', hit.group(1).lower()) if hit and _stem(hit.group(1)) & name else []
            if words:
                return words[-1]
        return ''

    @_soft('')
    def g3_switch_hold(self) -> str:
        if not G3_ON or self.g3_switch_done or not self.bound or self.clock() > HUNT_BY:
            return ''
        if self.left() <= self.tail() + HUNT_KEEP + G3_SWITCH_ROOM:
            return ''
        index = self.fit_index()
        cart = self.cart_ids()
        for part, main in self.bound:
            system = self.link_system(part, main, index)
            if system is None or system[0] != part:
                continue
            devices = [i for i in cart if self.g3_line_item(i) == main]
            lines = [i for i in cart if self.g3_line_item(i) == part]
            if len(devices) == 1 and lines:
                device = devices[0]
                own = system[2].intersection((index['marks'].get(device) or {}).get('named') or [])
                for line, flag in ((ln, self.g3_switch_flag(ln, part)) for ln in lines):
                    if flag and own:
                        self.g3_switch_done = True
                        return self.g3_switch_run(part, main, device, line, flag, own, system[2])
        return ''

    def g3_switch_run(self, part, main, device, line, flag, own, families) -> str:
        need, key, said = flag
        value = need.partition(':')[2].strip()
        price, full, buyable, holds = self.price_of, self.full, self.buyable, self.g3_holds
        stated = lambda i: i in full and self.shows_need(i, need)
        keep = lambda: self.tail() + HUNT_KEEP
        texts = []
        cap = self.g3_item_cap(part)
        marks = self.fit_index()['marks']
        capped = lambda i: cap is None or (price(i) is not None and price(i) <= cap + 1e-09)
        shown = lambda i: holds(value, ' '.join(self.g3_texts(self.rows.get(i) or full.get(i) or {})))
        fam_of = lambda pool, i: (pool.get(i) or {}).get('fam') or []

        def pick_parts(test) -> list[str]:
            fams = self.fit_index()['marks']
            pool = [i for i in self.item_ids(part) if i != line and test(i, fam_of(fams, i)) and buyable(i) and price(i) is not None and capped(i) and shown(i)]
            return sorted(pool, key=lambda i: (price(i), i))[:2]
        good = [i for i in self.item_ids(part) if i != line and set(fam_of(marks, i)) & families & own and buyable(i) and capped(i) and stated(i)]
        if not good:
            for s in sorted(own)[:1]:
                self.g3_switch_search('%s %s' % (s, value), G3_SWITCH_PAGES)
            cand = pick_parts(lambda i, fam: i not in full and set(fam) & own)
            texts += self.fill_facts(cand, keep())
            good = list(filter(stated, cand))
        head = "[Cairn] %s fails '%s': its own %s reads '%s', and an attribute named for the property outranks the title and other keys." % (line, need, key, said[:40])
        if good:
            return ('\n'.join(texts) + '\n' if texts else '') + head + ' %s (%g) belongs to the same series and states it: use it in place of %s, check its other requirements, then check out.' % (good[0], price(good[0]), line)
        waiver = self.g3_waiver(part, main)
        query = ' '.join([v for v, _ in self.value_words(main)][:2] + ([waiver] if waiver else [])) or self.hunt_words(main)[0]
        if query:
            self.g3_switch_search(query, 1)
        index = self.fit_index()
        qty = self.items[main - 1].qty
        best = {}
        rows = []
        for d in self.item_ids(main):
            named = (set((index['marks'].get(d) or {}).get('named') or []) & families) or set(self.g3_kin_series(d, families, index))
            if d == device or not named or named & own or not buyable(d) or price(d) is None or self.g3x_over(price(d) * qty):
                continue
            if d in full and any(self.g3_contradicts_need(d, x) for n, x in self.needs_now() if n == main and not self.described(main, x)):
                continue
            blurb = ' '.join(self.g3_texts(self.rows.get(d) or full.get(d) or {})).lower()
            rows.append((int(not (waiver and waiver in blurb)), price(d), d, sorted(named)[0]))
        for row in sorted(rows):
            best.setdefault(row[3], row)
        others = list(best)
        found = None
        for series in others[:G3_SWITCH_SERIES]:
            if self.left() <= keep() + G3_SWITCH_ROOM or self.clock() > HUNT_BY:
                break
            d = best[series][2]
            self.g3_switch_search('%s %s' % (series, value), G3_SWITCH_PAGES)
            cand = pick_parts(lambda i, fam: series in fam)
            texts += self.fill_facts([x for x in [d] + cand if x not in full], keep())
            hit = next(filter(stated, cand), None)
            if hit is not None:
                found = (d, series, hit)
                break
        host, piece = self.items[main - 1].name, self.items[part - 1].name
        out = ('\n'.join(texts) + '\n' if texts else '') + head + " None of the %s read from %s's series (%s) states it, so do not check out with this line: the %s must change together with it." % (piece, device, ', '.join(sorted(own)), host)
        if found:
            return out + ' A matching pair: %s (series %s, %g each) together with %s (%g). Check each requirement, condition and limit against the records, then replace both lines with that pair.' % (found[0], found[1], price(found[0]), found[2], price(found[2]))
        tail = (' and %s' % waiver) if waiver else ''
        return out + " Series seen besides: %s. Search for the %s with its required values%s, and for the %s with '%s' plus a series code, paging on; swap both lines for such a pair, keeping the cart only if none turns up." % (', '.join(others[:4]) or 'none', host, tail, piece, value)

    def g3_contradicts_need(self, ident, need) -> bool:
        prop, _, value = need.partition(':')
        low = value.strip().lower()
        if not low or any(re.search(rule, low) for rule in ('\\d', G3_COMPARE, G3_COND, G3_PF_REL)):
            return False
        block = self.g3x_block(ident)
        keys = self.g3_pf_attrs(block, prop.strip())[1]
        if not keys:
            return False
        alts = self.g3_alts(value.strip())
        return not any(self.g3_holds(a, str(block[k])) for k in keys for a in alts)

    def g3_prop_words(self, prop) -> set[str]:
        return set(w for w in _spelled(prop) if len(w) >= 2 and not w.isdigit() and not re.match(G3_STOP, w))

    def g3_figure_named(self, ident, bound, prop) -> str:
        words = self.g3_prop_words(prop)
        if not words:
            return ''
        after_re = '((?:\\s+[a-z0-9\\-]+){1,%d})' % (G3_STATED_GAP + 1)
        texts = self.g3_texts(self.full.get(ident) or {}) + self.g3_texts(self.rows.get(ident) or {})
        for low in (str(t).lower() for t in texts):
            for m in re.finditer('(?<![a-z0-9.])(\\d+(?:\\.\\d+)?)\\s*-?\\s*([a-z]+|["\'])(?![a-z])', low):
                if self.g3_unit_like(m.group(2), bound['unit']):
                    tail = re.match(after_re, low[m.end():])
                    if tail and any(_spelled(w) & words for w in tail.group(1).split()):
                        return (m.group(0) + tail.group(1)).strip()
        return ''

    def g3_stated_gap(self, line, number, need, bound, block, cart) -> bool:
        if not (G3_ON and G3_STATED_FIGURE and bound.get('dir')) or self.brief.get('pick') in ('cheapest', 'most', 'least'):
            return False
        prop = bound['prop']
        words = self.g3_prop_words(prop)
        if not words or any(_spelled(k) & words for k in block) or self.shows_need(line, need) or not self.g3_figure_named(line, bound, prop):
            return False
        figured = lambda i: any(self.g3_part_named(k, prop) and re.search('\\d', str(v)) for k, v in self.g3x_block(i).items())
        if len([i for i in self.full if i != line and self.g3_line_item(i) == number and figured(i)]) < 2:
            return False
        alts = lambda strict=False: self.g3_stated_alts(line, number, need, bound, cart, strict)
        if not alts(True):
            self.g3_stated_hunt(number, bound, cart)
        if alts():
            return True
        self.g3_figure_held.add('%s|%s' % (line, need))
        return False

    def g3_stated_alts(self, line, number, need, bound, cart, proven_only=False) -> list[str]:
        limits = [b for b in map(self.g3_bound, (x for n, x in self.needs_now() if n == number and x != need)) if b and b['dir']]
        price, figures_of, inside = self.price_of, self.g3_figures, self.g3_inside
        rest = sum((price(i) or 0.0) * (self.held_units(i) or 0) for i in cart if i != line)
        qty = self.items[number - 1].qty

        def verdict(block, o) -> str:
            said = [str(v) for k, v in block.items() if self.g3_key_names(o['prop'], k) and re.search('\\d', str(v))]
            figures = [f for v in said for f in figures_of(v, o['unit'])]
            if figures:
                return '' if any(inside(f, o) for f in figures) else 'broken'
            return 'unsure' if said else ''
        out = []
        for ident in self.g3x_by_price(self.full):
            cost = price(ident)
            if ident in cart or cost is None or not self.buyable(ident) or self.g3_line_item(ident) != number or self.g3x_too_dear(cost, rest, qty):
                continue
            block = self.g3x_block(ident)
            if any(self.g3_part_named(k, bound['prop']) and self.g3_all_inside(str(v), bound) for k, v in block.items()):
                flags = {verdict(block, o) for o in limits}
                if 'broken' not in flags and not (proven_only and 'unsure' in flags):
                    out.append(ident)
        return out

    def g3_stated_hunt(self, number, bound, cart) -> None:
        left, tail = self.left, self.tail
        if self.g3_stated_hunted or self.finished or self.rushed() or self.clock() > HUNT_BY or left() <= tail() + 8:
            return
        self.g3_stated_hunted = True
        plan = self.value_template()
        if not plan:
            return
        words = self.g3_prop_words(bound['prop'])
        noun = self.hunt_words(number)[0]
        extra = [noun] if noun else []
        wanted = set(extra).union(*(_value_tokens(v) for v, _ in self.value_words(number)))
        if wanted:
            self.unread_pages(plan[0], {number: wanted}, min(FIT_PAGES, left() - tail() - 7))
        pool = self.g3_stated_pool(number, words, cart)
        if not pool and left() > tail() + 8:
            faults = []
            args = _shape(dict(plan[1], **{plan[2]: ' '.join(sorted(words) + extra)}), self.schemas.get(plan[0]), 'args', faults)
            reply = None if faults or not self.query_is_new(plan[0], args) else self.act(plan[0], args)
            if reply is not None:
                self.observe(plan[0], reply.get('observation'))
            pool = self.g3_stated_pool(number, words, cart)
        if pool:
            self.fill_facts(pool[:HUNT_FIT_OPENS], tail() + 3)

    def g3_stated_pool(self, number, words, cart) -> list[str]:
        named = lambda ident: any(_spelled(w) & words for w in re.findall('[a-z0-9]+', ' '.join(self.g3_texts(self.rows.get(ident) or {})).lower()))
        return [i for i in self.seen_order if i not in self.full and i not in cart and self.buyable(i) and self.price_of(i) is not None and self.g3_line_item(i) == number and named(i)]

    def g3_stated_text(self, line, number, need, bound, cart, units) -> str:
        prop = bound['prop']
        said = self.g3_figure_named(line, bound, prop)
        alts = self.g3_stated_alts(line, number, need, bound, cart)
        peers = len([i for i in self.full if i != line and self.g3_line_item(i) == number and any(self.g3_part_named(k, prop) for k in self.g3x_block(i))])
        limits = [b for b in map(self.g3_bound, (x for n, x in self.needs_now() if n == number and x != need)) if b and b['dir']]
        labels = []
        for i in alts[:G3_FIGURE_ALTS]:
            block = self.g3x_block(i)
            notes = ['%s %s' % (k, str(block[k])[:20]) for o in limits for k in block if self.g3_key_names(o['prop'], k)]
            labels.append('%s (%g each%s)' % (i, self.price_of(i), '; ' + ', '.join(notes[:2]) if notes else ''))
        return ("%s has no %s attribute in its record, only '%s' in its title or text, while %d other read listings of that item list %s "
                "as an attribute of their own; so '%s' is not shown by an attribute of its own (a figure in a title, a description or another "
                "property's key is weaker evidence). Read listings whose own %s attribute states it within the limit, cheapest first (check "
                'the other limits, converting units): %s') % (line, prop, said, peers, prop, need, prop, ' | '.join(labels))

    def g3_stated_musts(self) -> None:
        text = ' '.join(str(self.request or '').split())
        items = self.items
        added = []
        heads = lambda mu: _spelled(mu.split(':')[0])
        pattern = "(?:^|(?<=[.!?])\\s+)The ([a-z][a-z /&\\-]*?) of the ([a-z][a-z /&,'\\-]*?) (?:is|are) ([^.!?]+?)[.!?](?=\\s|$)"
        for m in re.finditer(pattern, text, re.I):
            prop, name, value = (g.strip() for g in m.groups())
            prop, name, low = prop.lower(), name.lower(), value.lower()
            if not (prop and value) or any(re.search(rule, low) for rule in (G3_COND, G3_PF_REL, '\\b(?:listed|page|value)\\b')):
                continue
            want = set(filter(lambda w: len(w) >= 3, _spelled(name)))
            owners = []
            for n, it in enumerate(items, 1) if want else ():
                core = set(filter(lambda w: len(w) >= 3, _spelled(it.name)))
                if want <= _spelled(it.name) | _spelled(it.shelf or '') or core <= want:
                    owners.append(n)
            if len(owners) == 1:
                item, mine = items[owners[0] - 1], _spelled(prop)
                if not any(heads(mu) == mine or heads(mu) & mine or self.g3_holds(value, mu) for mu in item.musts):
                    item.musts.append('%s: %s' % (prop, value))
                    added.append([owners[0], '%s: %s' % (prop, value)])
        for n, item in enumerate(items, 1):
            m = re.match('([a-z0-9]+)-([a-z]+)\\s+\\S', str(item.name or ''), re.I)
            if m is None:
                continue
            value, prop = m.group(1).lower(), m.group(2).lower()
            if re.search('\\bin (?:a|an|the) %s[ -]%s\\b' % (re.escape(value), re.escape(prop)), text, re.I) and not any(heads(mu) & _spelled(prop) for mu in item.musts):
                item.musts.append('%s: %s' % (prop, value))
                added.append([n, '%s: %s' % (prop, value)])
        cut_s = lambda w: w[:-1] if len(w) > 3 and w.endswith('s') else w
        stems = lambda t: set(map(cut_s, re.findall('[a-z0-9]+', str(t).lower())))
        for n, item in enumerate(items, 1):
            if isinstance(item.qty, int) and item.qty > 1:
                words = set(filter(lambda w: len(w) >= 3, stems(item.name) | stems(item.shelf or '')))
                counted = '(?<![\\d.,])%d(?![\\d.,]?\\d)\\s*(?:x\\s+)?((?:[a-z&,\\-]+\\s+){0,5}[a-z&\\-]+)' % item.qty
                if words and not any(stems(hit.group(1)) & words for hit in re.finditer(counted, text, re.I)):
                    added.append([n, 'quantity %d -> 1' % item.qty])
                    item.qty = 1
        if added:
            self.trace.append({'kind': 'd6', 'fix': '#287', 'stated_musts': added})

    def g3_cond_items(self) -> set[int]:
        out = set()
        for n, need in self.needs_now():
            if re.search(G3_COND, need.lower()) is None:
                continue
            words = _stem(need)
            tied = set(k for k, other in enumerate(self.items, 1) if k != n and words & set(w for w in _stem(other.name) if len(w) >= 4))
            out |= tied | {n} if tied else set()
        return out

    def g3_text_fit(self, ident, number) -> int | None:
        record = self.full.get(ident) or {}
        block = _fact_block(record) or {}
        if not block:
            return None
        bag = lambda t: set(re.findall('[a-z0-9]+', str(t).lower()))
        title = self.title_key()
        prose = [v.lower() for k, v in record.items() if isinstance(v, str) and (k == title or len(v.split()) >= 6)]
        counted = 0
        for need in [x for n, x in self.needs_now() if n == number]:
            head, _, tail = need.partition(':')
            prop, low = head.strip(), tail.strip().lower()
            blocked = not (prop and low) or any(re.search(rule, low) for rule in (G3_COMPARE, G3_COND, G3_PF_REL, '\\bor\\b|\\bany\\b'))
            if blocked or self.g3_variant(ident, need):
                return None
            terms = re.findall('[a-z0-9]+', low)
            words = set(terms)
            named = [k for k in block if _names(_spelled(prop), _spelled(k))]
            if named:
                pieces = [part for k in named for part in self.g3_pf_items(str(block[k]))]
                if any(words <= bag(part) for part in pieces):
                    continue
                return None
            near = [block[k] for k in block if _spelled(k) & _spelled(prop)]
            phrase = '(?<![a-z0-9])%s(?![a-z0-9])' % '[^a-z0-9]+'.join(map(re.escape, terms))
            if re.search('\\d', low) or not all(words <= bag(v) for v in near) or not any(re.search(phrase, f) for f in prose):
                return None
            counted += 1
        return counted

    def g3_text_rivals(self, ids) -> list[tuple[str, str]]:
        if self.brief.get('pick') != 'cheapest':
            return []
        cat_key = self.category_key()
        skip = self.g3_cond_items()
        cart = set(ids)
        price = self.price_of
        shelf = lambda i: str((self.rows.get(i) or self.full.get(i) or {}).get(cat_key) or '').strip().lower()
        pairs = []
        for line in ids:
            number, top = self.g3_line_item(line), price(line)
            if not number or number in skip or top is None or not cat_key:
                continue
            label = shelf(line)
            cheaper = [(p, i) for i in self.full if i not in cart and (p := price(i)) is not None and p < top - 1e-09 and self.buyable(i) and not self.sold_out(i) and shelf(i) == label and self.g3_text_fit(i, number)]
            if cheaper:
                pairs.append((line, min(cheaper)[1]))
        return pairs

    def g3_text_note(self, ids) -> str:
        price = self.price_of
        notes = ['%s: no attribute covers a requirement that its title or description states word for word, so that requirement is met' % line
                 for line, number in ((ln, self.g3_line_item(ln)) for ln in ids) if number and line in self.full and self.g3_text_fit(line, number)]
        notes.extend('%s (%g) is cheaper than %s (%g) and meets each requirement of that item, some through its title or description word for word, with no attribute contradicting it' % (ident, price(ident), line, price(line)) for line, ident in self.g3_text_rivals(ids))
        if not notes:
            return ''
        return "\n\nREQUIREMENTS A LISTING MEETS THROUGH ITS OWN TITLE OR DESCRIPTION (Cairn matched them word for word; other listings are not ranked by this):\n" + '\n'.join(notes[:4])

    def g3x_lines_over(self, lines) -> bool:
        if not isinstance(self.budget, (int, float)):
            return False
        cap = self.budget + 1e-09
        total = sum((self.price_of(i) or 0.0) * n for i, n in lines.items())
        if self.brief.get('budget_scope') == 'each':
            return any((self.price_of(i) or 0.0) > cap for i in lines)
        return total > cap

    def g3x_swap_plan(self, lines, line, ident, units, tolerant) -> tuple[list[dict[str, Any]], bool] | None:
        adds, drops = self.cart_calls(lines, []), self.cart_calls({}, [line])
        if adds is None or drops is None:
            return None
        if any(isinstance(v, list) for call in adds for v in call.values()):
            return adds, True
        more = self.cart_calls({ident: units}, [])
        return drops + ((more or []) if tolerant else more), False

    def g3x_run_cart(self, calls) -> tuple[int, bool]:
        name = self.roles['cart']
        schema = self.schemas.get(name)
        for done, call in enumerate(calls):
            faults = []
            args = _shape(call, schema, 'args', faults)
            reply = None if faults else self.act(name, args)
            if reply is None or _failed(reply.get('observation')):
                return done, False
            self.note_cart(name, args)
            self.observe(name, reply.get('observation'))
        return len(calls), True

    @_soft(('', False))
    def g3_text_swap(self) -> tuple[str, bool]:
        if not G3_ON or self.brief.get('pick') != 'cheapest' or self.g3_text_swaps >= G3_TEXT_SWAPS or not self.roles.get('cart'):
            return '', False
        cart = self.g3x_held()
        item_of, price = self.g3_line_item, self.price_of
        pair = next(((line, ident) for line, ident in self.g3_text_rivals(cart) if self.g3_text_fit(line, item_of(line)) is not None and not self.g3x_ties_lost(line, ident, cart)), None)
        if pair is None:
            return '', False
        line, ident = pair
        units = self.held_units(line) or 1
        lines = dict((i, self.held_units(i) or 1) for i in cart if i != line)
        lines[ident] = units
        plan = None if self.g3x_lines_over(lines) else self.g3x_swap_plan(lines, line, ident, units, False)
        if plan is None or len(plan[0]) + self.tail() > self.left():
            return '', False
        self.g3_text_swaps += 1
        done, ok = self.g3x_run_cart(plan[0])
        entry = {'kind': 'd6', 'fix': '#287', 'swap': [line, ident]}
        if not ok:
            entry.update(done=done, failed=True)
            self.trace.append(entry)
            return 'Cairn was swapping %s in for %s when a cart call failed: leave exactly one fitting line per item in the cart, then check out.' % (ident, line), True
        self.g3_text_swapped[ident] = item_of(ident)
        entry.update(prices=[price(line), price(ident)], done=done, left=self.left())
        self.trace.append(entry)
        return ('\n[Cairn] By the cheapest rule Cairn swapped in %s (%g) for %s (%g): it meets each requirement, some through its title or '
                'description, which give the value word for word with no attribute contradicting it. Keep this line; if the store refused '
                'the checkout, follow what it said and check out again.') % (ident, price(ident), line, price(line)), False

    def g3x_ties_lost(self, line: str, ident: str, cart: list[str]) -> bool:
        codes = lambda i: set(_codes(_dump(self.full.get(i) or self.rows.get(i) or {})))
        others = set().union(*(codes(i) for i in cart if i != line)) if len(cart) > 1 else set()
        tied = codes(line) & others
        return bool(tied) and not tied & codes(ident)

    def g3_text_keep(self, name, args, calls, index) -> str:
        swapped = self.g3_text_swapped
        if not G3_ON or not swapped or self.g3_text_keeps >= G3_TEXT_KEEPS or self.finished:
            return ''
        before = dict(self.cart_lines)
        saved = self.cart_touched, self.cart_at
        try:
            self.note_cart(name, args)
            after = dict(self.cart_lines)
        finally:
            self.cart_lines = before
            self.cart_touched, self.cart_at = saved
        count = lambda lines, i: lines.get(i) or 0
        for ident in [i for i in swapped if i in before]:
            number = swapped[ident]
            if self.sold_out(ident) or not self.buyable(ident) or self.g3_text_fit(ident, number) is None:
                continue
            removed = count(after, ident) < count(before, ident)
            added = [i for i in after if i not in before and self.g3_line_item(i) == number]
            if not (removed or added):
                continue
            self.g3_text_keeps += 1
            self.trace.append(dict(kind='d6', fix='#287', keep=ident, removed=removed, added=added[:2]))
            return ('Not run (no step used): %s is the lowest-priced listing read that fits; its title or description gives the requirement '
                    'word for word while no attribute names or contradicts it, and that counts as met. The store has reported no failure, and '
                    'a refused checkout places no order. Keep the cart unchanged and check out.') % ident
        return ''


    def g3_searched_for(self, ident, value) -> bool:
        plan = self.value_template()
        low = value.lower()
        if not plan or any(re.search(rule, low) for rule in (G3_COMPARE, G3_COND, G3_PF_REL)):
            return False
        tool, base, field = plan
        word, alts_of = self.g3_word, self.g3_alts
        bag = lambda text, short=False: set(map(word, filter(lambda w: short or len(w) >= 3 or re.search('\\d', w), re.findall('[a-z0-9]+', text.lower()))))
        words_of = lambda text: list(filter(None, map(bag, alts_of(text))))
        alts = words_of(value)
        if not alts:
            return False
        number = self.g3_line_item(ident)
        values = [words_of(x.partition(':')[2].strip()) for n, x in self.needs_now() if n == number and ':' in x]
        records = self.records_in
        for mark, (name, args) in self.read_args.items():
            query = args.get(field)
            if name == tool and isinstance(query, str) and all(args.get(k) == v for k, v in base.items()):
                seen = self.read_calls.get(mark)
                page = self.paging(tool, seen)
                if (page is None or page[0]) and ident in [i for i, _ in records(seen)]:
                    have = bag(query, True)
                    covered = lambda sets: any(a <= have for a in sets)
                    if covered(alts) and sum(map(covered, values)) >= 2:
                        return True
        return False

    def g3_seen_labels(self) -> set[frozenset[str]]:
        cat_key = self.category_key()
        if not cat_key:
            return set()
        memo = self.g3_label_memo
        if memo[0] != len(self.rows):
            memo = self.g3_label_memo = (len(self.rows), {_spelled(str(r.get(cat_key) or '')) for r in self.rows.values()} - {frozenset()})
        return memo[1]

    def g3_alien_label(self, label) -> bool:
        if not G3_ON or not label or self.refs or len(self.items) > 6:
            return False
        size = len(self.rows)
        memo = self.g3_alien_memo.get(label)
        if memo and memo[0] == size:
            return memo[1]
        verdict = self.g3_alien_check(label)
        self.g3_alien_memo[label] = (len(self.rows), verdict)
        return verdict

    def g3_alien_check(self, label) -> bool:
        mine = _spelled(label)
        names = [{_spelled(it.name)} for it in self.items]
        if not mine or any(mine in n for n in names):
            return False
        seen = self.g3_seen_labels()
        if any(not n & seen for n in names):
            return False
        pieces = [re.escape(w[:-1] if len(w) > 3 and w.endswith('s') else w) + '(?:e?s)?' for w in re.findall('[a-z0-9]+', label.lower())]
        return re.search('\\b' + '\\W+'.join(pieces) + '\\b', self.request.lower()) is None

    def g3_shelf_guard(self, name, args) -> str:
        roles = self.roles
        if name not in (roles.get('open'), roles.get('offer')):
            return ''
        cat_key = self.category_key()
        target = self.single_target(name)
        rows = self.rows
        ident = str(args.get(target) or '') if target else ''
        label = str((rows.get(ident) or {}).get(cat_key) or '') if cat_key and ident in rows else ''
        if not label or ident in self.g3_shelf_told or ident in self.full or not self.g3_alien_label(label):
            return ''
        self.g3_shelf_told.add(ident)
        names = set(_spelled(it.name) for it in self.items)
        own = sorted(set(str(r.get(cat_key)) for r in rows.values() if _spelled(str(r.get(cat_key) or '')) in names))
        return ("Not run (no step used): %s belongs to the store's %r shelf, but this store gives each requested item a shelf of its own (%s), "
                'and a listing from a different shelf is not the requested item. Open listings from those shelves instead (send this call '
                'again only if the request itself names this listing).') % (ident, label, ', '.join(own[:4]))

    def g3_query(self, name, args) -> str:
        plan = self.value_template()
        field = plan[2] if plan and plan[0] == name else None
        text = args.get(field) if field else None
        return text if isinstance(text, str) else ''

    def g3_query_needs(self, query) -> list[tuple[int, str, str]]:
        have_n, have_w = self.g3_tokens(query)
        held, tokens, count = self.g3x_refs(), self.g3_tokens, len(self.items)
        excluded = lambda alt: re.search(G3_COMPARE, alt.lower()) or re.search(G3_COND, alt.lower())

        def first_alt(number, need):
            value = need.partition(':')[2].strip()
            main = self.g3_main_value(value) if re.search(G3_COMPARE, value.lower()) else value
            name_w = tokens(self.items[number - 1].name)[1]
            for alt in self.g3_alts(main or value):
                want_n, want_w = tokens(alt, True)
                if (want_n or want_w - name_w) and want_n <= have_n and want_w <= have_w and not excluded(alt):
                    return alt
            return None
        found = ((number, need, first_alt(number, need)) for number, need in self.needs_now() if need not in held and number <= count)
        return [row for row in found if row[2] is not None]

    def g3_in_budget(self, ident, number) -> bool:
        price = self.price_of(ident)
        if price is None:
            return False
        return not isinstance(self.budget, (int, float)) or price * (1 if self.brief.get('budget_scope') == 'each' else self.items[number - 1].qty) <= self.budget + 1e-09

    def g3_hit_picks(self, name, args, observation) -> list[str]:
        query = self.g3_query(name, args)
        rows = [i for i, _ in self.records_in(observation)]
        page = self.paging(name, observation)
        if not (query and rows and page) or page[0] > len(rows) or query.lower() in self.g3_hits_done:
            return []
        needs = self.g3_query_needs(query)
        item_of, full = self.g3_line_item, self.full
        stated = lambda i, alts: all(any(self.g3_holds(a, str(v)) for v in (_fact_block(full[i]) or {}).values()) for a in alts)
        picks = []
        for number in sorted(set(n for n, _, _ in needs)):
            alts = [alt for n, _, alt in needs if n == number]
            if not any(item_of(i) == number and stated(i, alts) for i in full):
                fresh = [i for i in rows if i not in full and i not in picks and self.buyable(i) and item_of(i) == number and self.g3_in_budget(i, number)]
                picks.extend(self.g3x_by_price(fresh)[:G3_HIT_OPENS])
        return picks

    def g3_unstated(self, ident) -> list[str]:
        number = self.g3_line_item(ident)
        values = [str(v) for v in self.g3x_block(ident).values()]
        held = self.g3x_refs()
        out = []
        for need in (x for n, x in self.needs_now() if n == number and x not in held):
            said = need.partition(':')[2]
            if self.g3_bound(need) or re.search('\\d', said):
                continue
            main = self.g3_main_value(said) or ''
            if main and not re.search(G3_COMPARE, main.lower()) and not any(self.g3_holds(a, v) for a in self.g3_alts(main) for v in values):
                out.append(need.strip())
        return out[:4]

    def g3_page_value(self, name, args, observation) -> tuple[int, str] | None:
        query = self.g3_query(name, args)
        page = self.paging(name, observation)
        title = self.title_key()
        if not (query and page and title) or page[3] is None or page[0] <= page[1] or getattr(self, 'paged_obs', None):
            return None
        rows = self.records_in(observation)
        item_of, holds = self.g3_line_item, self.g3_holds
        for number, need, alt in self.g3_query_needs(query):
            if self.g3_tokens(alt, True)[0] or (number, alt) in self.g3_vpaged:
                continue
            if any(item_of(i) == number and holds(alt, str(r.get(title) or '')) for i, r in rows):
                continue
            mine = [i for i in self.full if item_of(i) == number]
            values = [str(v) for i in mine for v in (_fact_block(self.full[i]) or {}).values()]
            if len(mine) >= G3_VALUE_READ and not any(holds(alt, v) for v in values):
                return number, alt
        return None

    @_soft('')
    def g3_value_search(self, name, args, observation) -> str:
        left, tail, item_of, holds = self.left, self.tail, self.g3_line_item, self.g3_holds
        if not G3_ON or name != self.roles.get('search') or self.finished or self.clock() > HUNT_BY or left() <= tail() + G3_HIT_ROOM:
            return ''
        query = self.g3_query(name, args)
        picks = self.g3_hit_picks(name, args, observation)
        if picks:
            self.g3_hits_done.add(query.lower())
            needs = self.g3_query_needs(query)
            texts, opened, settled = [], [], set()
            for ident, number in ((i, item_of(i)) for i in picks):
                if number in settled or self.finished:
                    continue
                got = self.fill_facts([ident], tail() + G3_HIT_ROOM - G3_HIT_OPENS)
                if not got:
                    break
                texts.extend(got)
                opened.append(ident)
                said = list(map(str, self.g3x_block(ident).values()))
                if all(any(holds(alt, v) for v in said) for n, _, alt in needs if n == number):
                    settled.add(number)
            if not texts:
                return ''
            gaps = ['%s: %s' % (i, '; '.join(miss)) for i in opened if (miss := self.g3_unstated(i))]
            body = '\n[Cairn] Every match of this search fit on one page; Cairn opened the unread ones inside the budget, cheapest first. Words in a title or text are not attributes: a listing fits only if its own record states each requirement.\n' + '\n'.join(texts)
            return body + ('\nRequirements these records leave without a value: ' + ' | '.join(gaps) if gaps else '')
        got = self.g3_page_value(name, args, observation)
        if not got:
            return ''
        number, alt = got
        self.g3_vpaged.add(got)
        param, value = self.paging(name, observation)[2:]
        title, schema = self.title_key(), self.schemas.get(name)
        fits = lambda i, r: item_of(i) == number and holds(alt, str(r.get(title) or '')) and self.buyable(i) and self.g3_in_budget(i, number)
        texts, found = [], []
        turns = G3_VALUE_PAGES
        while turns > 0 and value is not None and not self.finished and self.clock() <= HUNT_BY and left() > tail() + G3_HIT_ROOM - 2:
            turns -= 1
            faults = []
            call = _shape(dict(args, **{param: value}), schema, 'args', faults)
            if faults or (reply := self.act(name, call)) is None:
                break
            self.observe(name, seen := reply.get('observation'))
            texts.append('%s=%s: %s' % (param, _dump(value), self.show(seen)))
            found = [i for i, r in self.records_in(seen) if fits(i, r)]
            value = (self.paging(name, seen) or (None, None, None, None))[3]
            if found:
                break
        unread = [i for i in self.g3x_by_price(found) if i not in self.full][:1]
        read = self.fill_facts(unread, tail() + G3_HIT_ROOM - 3) if found else []
        if not texts:
            return ''
        out = '\n[Cairn] None of the rows on that page has %r in its title and no listing read states it, so Cairn paged through this search itself, one step per page:\n%s' % (alt, '\n'.join(texts))
        return out + ('\nCairn opened the lowest-priced row with %r in its title:\n%s' % (alt, '\n'.join(read)) if read else '')

    def g3_pair_clash(self, part, main, device, line, index) -> bool:
        system = self.link_system(part, main, index)
        if system:
            ends = (line, device) if system[0] == part else (device, line)
            if self.link_holds(*ends, system[2], index) is False:
                return True
        marks = index['marks']
        codes = set((marks.get(device) or {}).get('codes') or [])
        fits = self.fit_set(line, index)
        if not (codes and fits):
            return False
        touches = lambda pool: any(_code_hit(p, c) for p in pool for c in codes)
        return not touches(fits) or touches((marks.get(line) or {}).get('bars') or [])

    def g3_breaks_fit(self, pick, ids) -> bool:
        if not G3_ON or not self.bound or pick in ids:
            return False
        index = self.fit_index()
        clash = self.g3_pair_clash
        for part, main in self.bound:
            hosts, pieces = self.item_ids(main), self.item_ids(part)
            if pick in hosts:
                pairs = [(pick, q) for q in filter(pieces.__contains__, ids)]
            elif pick in pieces:
                devices = list(filter(hosts.__contains__, ids))
                pairs = [(devices[0], pick)] if len(devices) == 1 else []
            else:
                pairs = []
            if any(clash(part, main, d, q, index) for d, q in pairs):
                return True
        return False

    def g3_review_unpaired(self, better, ids) -> tuple[list[str], str]:
        unpaired = [b for b in better if self.g3_breaks_fit(b, ids)]
        if not unpaired:
            return better, ''
        kept = [b for b in better if b not in unpaired]
        return kept, '. However, ' + ', '.join(unpaired) + ' would not fit the cart line it has to work with (its part series or fit codes differ), so it cannot stand in alone: keep the current line unless both are changed together'

    def g3_ref_value(self, need) -> str:
        value = str(self.ref_values.get(need) or '').strip()
        low = value.lower()
        prop, _, said = need.partition(':')
        bad = (not value, low.startswith('as stated on'), len(value.split()) > G3_OVR_REF_WORDS)
        if any(bad) or re.search(G3_PF_REL, low) or re.search('[()\\[\\];]', value) or re.search(G3_REF_NEG, said.lower()):
            return ''
        words = [w for w in re.findall('[a-z0-9]+', prop.strip().lower()) if len(w) >= 2]
        if words:
            for sentence in re.split('(?<=[.!?])\\s+', ' '.join(str(self.request or '').split()).lower()):
                if re.search(G3_REF_NEG, sentence) and all(re.search('\\b' + re.escape(w), sentence) for w in words):
                    return ''
        return value

    def g3_ref_said(self, line, need, value) -> str:
        prop = need.partition(':')[0].strip()
        block = self.g3x_block(line)
        keys = self.g3_pf_attrs(block, prop)[1] if block and prop else []
        if not keys:
            return ''
        holds, said = self.g3_holds, [str(block[k]) for k in keys]
        alts = self.g3_alts(value)
        squeeze = lambda t: re.sub('[^a-z0-9]', '', str(t).lower())
        for a in alts:
            if any(holds(a, str(v)) or (squeeze(a) and squeeze(a) in squeeze(v)) for v in block.values()):
                return ''
        for a in alts:
            if re.search('\\d', a):
                hit = re.search('(\\d+(?:\\.\\d+)?)\\s*-?\\s*([a-z]+|["\'])', a.lower())
                ok = hit and not re.fullmatch(G3_NOT_UNIT, hit.group(2)) and all(self.g3_unit_stated(v, hit.group(2)) for v in said)
            else:
                ok = not any(re.search('\\d', v) for v in said) and not any(self.g3_tokens(a)[1] & self.g3_tokens(v)[1] for v in said)
            if not ok:
                return ''
        return '' if self.shows_need(line, '%s: %s' % (prop, value)) else '%s: %s' % (keys[0], said[0][:40])

    def g3_ref_offers(self, number, need, value, cart) -> list[tuple[str, bool]]:
        prop = need.partition(':')[0].strip()
        alts = self.g3_alts(value)
        held = self.g3x_refs()
        rest = [x for n, x in self.needs_now() if n == number and x != need and x not in held]
        qty, full, price = self.items[number - 1].qty, self.full, self.price_of
        ranked = []
        for i in filter(full.__contains__, self.item_ids(number)):
            cost = price(i)
            if i in cart or cost is None or not self.buyable(i) or self.g3x_over(cost * qty):
                continue
            block = _fact_block(full[i]) or {}
            said = [str(block[k]) for k in self.g3_pf_attrs(block, prop)[1]]
            if any(self.g3_holds(a, v) for a in alts for v in said):
                meets = all(self.shows_need(i, x) for x in rest)
                ranked.append((int(not meets), cost, i, meets))
        ranked.sort()
        return [(i, meets) for _, _, i, meets in ranked[:G3_REF_SHOWN]]

    @_soft('')
    def g3_ref_rehold(self) -> str:
        if not G3_ON or not self.refs or self.g3_ref_holds >= G3_REF_HOLDS or self.left() <= self.tail() + G3_REF_ROOM:
            return ''
        live = set(x for _, x in self.needs_now())
        cart = self.g3x_held()
        for number, need in self.refs:
            value = self.g3_ref_value(need) if need in live else ''
            lines = [i for i in cart if i in self.item_ids(number)] if value else []
            for line, said in ((ln, self.g3_ref_said(ln, need, value)) for ln in lines):
                if not said:
                    continue
                self.g3_ref_holds += 1
                prop = need.partition(':')[0].strip()
                offers = self.g3_ref_offers(number, need, value, cart)
                text = ("[Cairn] %s fails '%s': the page that requirement points to resolves it to %s (any pairing rule on that page is "
                        "already applied, so do not pair it again), but %s's own attribute says %s.") % (line, prop, value, line, said)
                if offers:
                    listed = ', '.join('%s (%g%s)' % (i, self.price_of(i), '' if meets else ', check its other requirements') for i, meets in offers)
                    return text + ' Read listings that state %s %s: %s. Put one in place of %s, then check out.' % (prop, value, listed, line)
                return text + " No listing read so far states %s %s: search the item's words together with '%s', open what fits, swap it in for %s, then check out." % (prop, value, value, line)
        return ''

    @_soft(None)
    def g3_name_musts(self) -> None:
        if not G3_ON:
            return
        toks = lambda t: {w[:-1] if len(w) > 3 and w.endswith('s') else w for w in re.findall('[a-z0-9]+', str(t).lower())}
        done = self.g3_named_done
        for n, item in enumerate(self.items, 1):
            if n in done or not item.shelf.strip():
                continue
            name = toks(item.name)
            if not name or name & toks(item.shelf) or any(name <= toks(m) for m in item.musts):
                done.add(n)
                continue
            tally = {}
            for ident in filter(lambda i: self.g3_line_item(i) == n, list(self.full)):
                for key, value in self.g3x_block(ident).items():
                    if name in map(toks, self.g3_pf_items(str(value), brackets=False)):
                        tally[_words(key)] = 1 + tally.get(_words(key), 0)
            ranked = sorted(tally.items(), key=lambda kv: (-kv[1], kv[0]))
            if ranked and ranked[0][1] >= G3_NAMED_READS:
                item.musts.append('%s: %s' % (ranked[0][0], item.name.strip()))
                done.add(n)
                self.version += 1

    @_soft(lambda: '')
    def g3_unkeyed_note(self) -> str:
        if not (G3_ON and G3_UNKEYED_LIMIT) or self.buys:
            return ''
        cart = self.g3x_held()
        units = dict((i, self.held_units(i) or 0) for i in cart)
        held = self.g3x_refs()
        notes, marks = [], []
        for line in cart:
            number, block = self.g3_line_item(line), self.g3x_block(line)
            for need in ((x for n, x in self.needs_now() if n == number and x not in held) if number and block else ()):
                bound = self.g3_bound(need)
                if bound and bound['dir'] and self.g3_unkeyed(line, number, need, block):
                    notes.append(self.g3_unkeyed_text(line, number, need, cart, units))
                    marks.append('%s|%s' % (line, need))
                    break
            if len(notes) >= G3_FIGURE_LINES:
                break
        if notes:
            self.g3_car_seen.add(_dump(marks))
            return '\n[cart check] ' + ' | '.join(notes)
        return ''

    def g3_unit_paired(self, text, unit) -> bool:
        raw = str(text)
        for hit in re.finditer('(?<![a-z0-9.])(\\d+(?:\\.\\d+)?)\\s*-?\\s*([a-z]+|["\'])', str(text or '').lower()):
            token = hit.group(2)
            if token.rstrip('s') != unit.rstrip('s') and not (len(token) >= 2 and self.g3_unit_like(token, unit)):
                continue
            if not raw[:hit.start()].rstrip().endswith('+') and not raw[hit.end():].lstrip().startswith('+'):
                return True
        return False

    def g3_need_tokens(self, need) -> list[set[str]]:
        value = need.partition(':')[2].strip()
        low = value.lower()
        if not value or re.search(G3_COND, low) or re.search(G3_PF_REL, low):
            return []
        bound = self.g3_bound(need)
        if bound is not None:
            return [set(self.g3_pf_tokens('%g %s' % (bound['number'], bound['unit'])))]
        return [] if re.search(G3_COMPARE, low) else [set(t) for t in map(self.g3_pf_tokens, self.g3_alts(value)) if t]

    def g3_query_hits(self, ident, number) -> tuple[int, int]:
        plan = self.value_template()
        field = plan[2] if plan else None
        tool = self.roles.get('search')
        held = self.g3x_refs()
        wants = [w for w in map(self.g3_need_tokens, (x for n, x in self.needs_now() if n == number and x not in held)) if w]
        scores = []
        for mark, (name, args) in list(self.read_args.items()):
            query = args.get(field) if field else None
            if name == tool and isinstance(query, str):
                seen = self.read_calls.get(mark)
                ids = [i for i, _ in self.records_in(seen)]
                page = self.paging(tool, seen)
                size = page[0] if page and isinstance(page[0], int) and page[0] > 0 else len(ids)
                if ident in ids and size <= G3_DECLINE_COUNT:
                    have = set(self.g3_pf_tokens(query))
                    scores.append(sum(1 for alts in wants if any(a <= have for a in alts)))
        return max([0] + scores), len([s for s in scores if s >= 2])

    @_soft(lambda: '')
    def g3_decline_reads(self) -> str:
        left, tail = self.left, self.tail
        roomy = lambda: left() > tail() + G3_DECLINE_KEEP
        if not G3_ON or self.g3_decline_read or not roomy() or self.clock() > WIND_DOWN:
            return ''
        self.g3_decline_read = True
        held, full, price, buyable = self.g3x_refs(), self.full, self.price_of, self.buyable
        offers = []
        for number, item in enumerate(self.items, 1):
            mine = [x for n, x in self.needs_now() if n == number and x not in held]
            if not mine:
                continue
            fits = lambda i: i in full and buyable(i) and price(i) is not None and all(self.shows_need(i, x) for x in mine)
            listed = self.item_ids(number)
            if any(map(fits, listed)):
                continue
            scored = sorted(((self.g3_query_hits(i, number), i) for i in listed if i not in full and buyable(i) and price(i) is not None), key=lambda t: (-t[0][0], -t[0][1], price(t[1]) or 0.0, t[1]))
            pick = [i for (hits, _), i in scored if hits >= 2][:G3_DECLINE_READS]
            if not pick or not roomy():
                continue
            for ident in pick:
                if not roomy():
                    break
                self.fill_facts([ident], tail() + G3_DECLINE_KEEP)
                if fits(ident):
                    break
            good = list(filter(fits, pick))
            if good:
                offers.append('item %d (%s): %s' % (number, item.name, ', '.join('%s (%g)' % (i, price(i)) for i in good)))
                self.leads = self.leads + [i for i in good if i not in self.leads]
        if not offers:
            return ''
        return ("[Cairn] Do not end yet: Cairn just read rows that a search using several of the item's required values returned, and "
                'their own attributes meet every requirement: %s. Go by the attributes, not the title: put one of them in the cart at the '
                'requested quantity (together with the lines it must fit where the request links items) and check out; stop without buying '
                'only if every one of them plainly fails a requirement.') % '; '.join(offers)

    def g3_full_fits(self, number, skip=()) -> list[str]:
        mine = [x for n, x in self.needs_now() if n == number]
        if not mine or set(mine) & self.g3x_refs():
            return []
        price, shows = self.price_of, self.g3_shows
        ok = lambda i: i in self.full and i not in skip and self.buyable(i) and self.g3_in_budget(i, number) and all(shows(i, x) for x in mine)
        return sorted(filter(ok, self.item_ids(number)), key=lambda i: (price(i) or 0.0, i))

    @_soft(lambda: '')
    def g3_decline_fits(self) -> str:
        if not G3_ON or self.g3_fits_offered or self.bound or self.clock() > WIND_DOWN or self.left() < len(self.items) + self.tail() + 1:
            return ''
        each = self.brief.get('budget_scope') == 'each'
        price, shows = self.price_of, self.g3_shows
        offers, leads, total = [], [], 0.0
        for number, item in enumerate(self.items, 1):
            fits = self.g3_full_fits(number)[:G3_FIT_OFFERS]
            if not fits:
                return ''
            total += (price(fits[0]) or 0.0) * (1 if each else item.qty)
            mine = lambda: [x for n, x in self.needs_now() if n == number]
            listed = ', '.join('%s at %g (its record shows %s)' % (i, price(i), '; '.join(dict.fromkeys(shows(i, x) for x in mine()))) for i in fits)
            offers.append('item %d (%s): %s' % (number, item.name, listed))
            leads += [i for i in fits if i not in leads]
        if not each and self.g3x_over(total):
            return ''
        self.g3_fits_offered = True
        self.leads = leads + [i for i in self.leads if i not in leads]
        return ('[Cairn] Do not end yet: listings already read show every requirement in force in their own records, are in stock and fit '
                'the budget: %s. Go by the records, not the titles. Put one of them in the cart at the requested quantity (by the pick rule) '
                'and check out; stop without buying only if its record plainly breaks a requirement.') % '; '.join(offers)

    def g3_never_said(self, ident, need) -> bool:
        value = need.partition(':')[2]
        low = ' '.join(value.strip().lower().split())
        record = self.full.get(ident) or {}
        if not low or not _fact_block(record) or any(re.search(rule, low) for rule in ('\\d', G3_COMPARE, G3_COND, G3_PF_REL)):
            return False
        if need in [x for _, x in self.refs]:
            return False
        want = set(filter(lambda t: t.isalpha() and len(t) >= 3 and not re.match(G3_STOP, t), self.g3_pf_tokens(low)))
        return len(want) > 0 and want.isdisjoint(self.g3_pf_tokens(_dump(record)))

    @_soft(('', False))
    def g3_gap_swap(self) -> tuple[str, bool]:
        if not G3_ON or self.g3_gap_swaps >= G3_GAP_SWAPS or self.brief.get('pick') in ('cheapest', 'most', 'least') or self.bound or not self.roles.get('cart'):
            return '', False
        if self.rushed() or self.no_credit or self.model_room() < G3_GAP_MODEL or HEAVY not in self.judges(SPEND_HARD):
            return '', False
        cart = self.g3x_held()
        units_of = lambda i: self.held_units(i) or 1
        shows, never = self.g3_shows, self.g3_never_said
        for line, number in ((ln, self.g3_line_item(ln)) for ln in cart):
            needs = [x for n, x in self.needs_now() if n == number] if number else []
            gaps = [x for x in needs if not shows(line, x) and never(line, x)]
            alts = gaps and self.g3_full_fits(number, cart)
            if not alts:
                continue
            alt = alts[0]
            lines = dict((i, units_of(i)) for i in cart if i != line)
            lines[alt] = units_of(line)
            plan = None if self.g3x_lines_over(lines) else self.g3x_swap_plan(lines, line, alt, lines[alt], True)
            if plan is None or len(plan[0]) < 2 - plan[1] or len(plan[0]) + self.tail() > self.left():
                continue
            self.g3_gap_swaps += 1
            planned = list(lines)
            self.check_cart(planned, SPEND_HARD)
            if not self.verdicts.get(self.check_key(planned)):
                return '', False
            if not self.g3x_run_cart(plan[0])[1]:
                return 'Cairn was swapping %s in for %s when a cart call failed: leave exactly one fitting line per item in the cart, then check out.' % (alt, line), True
            said = '; '.join(dict.fromkeys(shows(alt, x) for n, x in self.needs_now() if n == number))
            prop, _, value = gaps[0].partition(':')
            return ("\n[Cairn] Cairn swapped in %s for %s: nothing in %s (attributes, title or description) names the required %s '%s', while %s "
                    'shows each requirement (%s) and a review of the new cart approved it. Keep this line; if the store refused the checkout, '
                    'follow what it said and check out again.') % (alt, line, line, prop.strip(), value.strip(), alt, said), False
        return '', False

    @_soft(lambda: None)
    def g3_others(self, skip, limit) -> str | None:
        pick = self.brief.get('pick')
        if pick not in ('most', 'least') or self.left() < self.tail() + G3_ROWS_ROOM:
            return None
        full, rows_seen = self.full, self.rows
        order = [i for i in reversed(self.seen_order) if i not in skip and not self.sold_out(i)]
        opened = [_dump(_clip(full.get(i), 160))[:900] for i in filter(full.__contains__, order)][:limit]
        numbers = sorted(set(map(self.g3_line_item, skip)) - {0}) or list(range(1, len(self.items) + 1))
        shelves = [(n, set(self.item_ids(n))) for n in numbers]
        hidden = {self.category_key(), self.stock_key, self.price_key}
        rows = []
        for ident in order:
            number = next((n for n, ids in shelves if ident in ids), 0)
            row = dict(kv for kv in (rows_seen.get(ident) or {}).items() if kv[0] not in hidden and kv[1] not in (None, ''))
            if ident not in full and number and row and self.buyable(ident) and self.g3_in_budget(ident, number):
                rows.append(_dump(_clip(row, G3_ROW_CHARS))[:3 * G3_ROW_CHARS + 60])
                if len(rows) >= G3_ROWS_SHOWN:
                    break
        if not rows:
            return None
        measure = str(self.brief.get('pick_measure') or 'measure').strip()
        side = {'most': 'larger'}.get(pick, 'smaller')
        return ('%s\n\nUNOPENED ROWS (search rows only, newest first, of requested items that are in stock and inside the budget):\n%s\n'
                'Such a row is only a search row, so it can never clearly fit. Pick rule: %s %s. If a row gives that measure as clearly %s '
                "than the cart line's own value and nothing in it breaks a requirement, answer ok false, cite the row and its figure under "
                'problems and list it first under better (Cairn opens and judges it before any swap); a row without the measure decides nothing.') % ('\n'.join(opened), '\n'.join(rows), pick, measure, side)


G4_ON = True
G4_EARLY_TRAILS = 6
G4_PAIR = r"\bgoes\s+(?:together\s+|well\s+)?with\b|\bgo(?:ing)?\s+(?:together|well)\s+with\b|\b(?:that|which)(?:['\u2019]ll|\s+will|\s+would|\s+can|\s+must|\s+should)?\s+go\s+with\b|\b(?:to|must|should)\s+go\s+with\b|\bpair(?:s|ed|ing)?\s+(?:up\s+)?with\b|\b(?:partner|counterpart)(?:\s+value)?\s+(?:of|to)\b|\bwork(?:s|ing)?\s+well\s+with\b|\bmatch(?:es)?\s+up\s+with\b|\b(?:a\s+)?good\s+fit\s+(?:with|for)\b"
G4_PAIR_PAGE = r"\b(?:go(?:es)?|going)\s+(?:together\s+|well\s+)?with\b|\b(?:is\s+|are\s+)?pair(?:s|ed)?\s+(?:up\s+)?with\b|\bwork(?:s)?\s+well\s+with\b"
G4_REL_STOP = r"\b(?:same|identical|equal(?:s|ly)?|exact(?:ly)?|match(?:es|ing|ed)?|like|unlike|alike|differ\w*|other\s+than|except|but|not|never|nothing|none|no|listings?|pages?|sold|sells|sellers?|shops?|stores?|from)\b|n't\b"
G4_COPULA = r"\b(?:is|are|was|were|be|being|been|becomes?)\b"
G4_EXCLUDE_LEAD = r"^\s*(?:just\s+|only\s+)?(?:anything\s+but|anything\s+other\s+than|other\s+than|unlike|different\s+from|not)\s+(?:the\s+same\s+as\s+)?"
G4_NEGATED = r"\b(?:not|never|no|but|except|unlike|other\s+than)\b|n't\b"
G4_EQUAL_LEAD = r"^(?:(?:just|exactly|precisely)\s+)?(?:the\s+)?(?:same|identical|equal|matching)(?:\s+(?:value|one))?\s*(?:as|to|with)?\s+|^(?:match(?:es)?|equals?)\s+"
G4_AFTER_CHARS = 90
G4_BEFORE_CHARS = 30
G4_VALUE_CHARS = 40
G4_COND = r"\b(?:only\s+if|if|unless|except\s+(?:when|if|where)|when(?:ever)?|in\s+case|provided|as\s+long\s+as)\b"
G4_OUTSIDE = r"\b(?:listings?|pages?|sellers?|sold|sells|selling|shops?|stores?|vendors?|merchants?)\b"
G4_OWN_LINE = r"\b(?:bought|buying|buy|picked|pick|chosen|choose|in this order|as item \d+|in item \d+|item \d+|you end up)\b"
G4_LINE_SUBJECT = r"^\W*should\s+(?:the|it|its|this|that|these|those|they|their|your|my|our|any|a|an|either|both)\b|\b(?:if|unless|whenever|in case|provided(?:\s+that)?|in the event(?:\s+that)?|only when)\s+(?:the|its|their|a|an|any|either|both|this|these|those|it|one)\b"
G4_LINE_IF_SAID = r"^\W*should\s+(?:the|it|its|this|that|these|those|they|their|your|my|our|any|a|an|either|both)\b|\b(?:if|unless|whenever|in case|provided|in the event|only when)\b"
G4_POINTER = r"(?:same|identical|equal|equals|exact|exactly|match|matches|matching|matched|like|unlike|alike|similar|different|other|another|than|listing|listings|page|pages|record|records|item|items|product|products|entry|entries|version|sold|sells|selling|seller|sellers|shop|shops|store|stores|offer|offers|offered|from|with|without|that|this|these|those|which|whose|what|whatever|whichever|anything|something|just|only|value|values|given|gives|give|giving|stated|states|state|says|said|shown|shows|show|showing|listed|lists|list|named|names|naming|name|written|write|writes|reads|read|direct|directly|straight|outright|either|neither|through|thru|chain|link|links|linked|refers|refer|referred|points|point|pointed|pointing|leads|lead|sends|send|goes|going|together|pairs|paired|pairing|pair|partner|partners|counterpart|works|work|well|able|there|their|where|when|have|having|also|into|onto|over|about|each|every|some|such|very|more|most|less|least|carries|carry|carried|comes|come|taken|take|takes|copied|copy|used|uses|ones|kind|sort|thing|things|want|wants|wanted|need|needs|needed|must|should|would|could|will|shall|been|being|were|does|done|whether|follow|follows|followed|following|reach|reaches|reached|reaching|wherever|start|starts|started|starting|find|finds|found|alongside|else|within|higher|lower|good|fit|fits)"
G4_MISSING_WORDS = 3
G4_FIRST_OPENS = 2
G4_ROOM = 12
G4_RULE_WORDS = 6
G4_VALUE_STOP = r"(?:and|or|with|without|that|which|who|whose|from|by|sold|in|for|on|at|of|the|a|an|its|their|listing|page|shop|store|but|than|as|to|is|are|has|have)"
G4_NUMBERS = {'one': '1', 'two': '2', 'three': '3', 'four': '4', 'five': '5', 'six': '6', 'seven': '7', 'eight': '8', 'nine': '9', 'ten': '10', 'eleven': '11', 'twelve': '12'}
G4_LOOK_SEARCHES = 3
G4_WALK_SEARCHES = 12
G4_WALK_OPENS = 4
G4_TRAIL_OPENS = 6
G4_CALL_OPENS = 16
G4_LOOSE_SKIP = r"\b(?:other\s+than|unlike|not|never|except|anything\s+but|no\s+(?:higher|lower|more|less)|at\s+(?:most|least)|tops|above|below|higher|lower|within|under|over|more\s+than|less\s+than)\b|n't\b"
G4_PLAIN_PTR = r"\b(?:listings?|pages?|shops?|stores?|sellers?|sold|sells|same|like|unlike|match\w*|than|goes|go|pairs?|paired|given|gives|whatever|what|via|from|by|of|as|partner|counterpart|written|stated|shown|points?|named|names|other|another)\b"
G4_OPEN_ROOM = 6
G4_WALK_PAGES = 2
G4_SHORT = 60
G4_FULL_STEPS = 70
G4_ROOM_MIN = 6
G4_OPEN_ROOM_MIN = 3
G4_KEEP_BASE = 4
G4_KEEP_PER_ITEM = 2
G4_KEEP_SHARE = 0.35
G4_USE_G1_ROOM = False
G4_CHECKOUT_ROOM = 2
G4_LOST_EXCLUSION = r"\b(?:anything\s+but|anything\s+other\s+than|something\s+other\s+than|other\s+than|unlike|different\s+(?:from|to|than)|differs?\s+from|not\s+(?:the\s+same\s+as|equal\s+to|whatever|wherever|what)|never|apart\s+from|rather\s+than|anything\s+except|except)\b"
G4_ONWARD_SAYS = r"\b(?:see|check|consult|refer\w*|look\s+(?:at|to)|go\s+by|take|taken|get|comes?\s+from|is\s+(?:read|taken|given)|given\s+by|listed\s+on|instead|not\s+(?:from|at|to|in)\s+this|rather\s+than)\b"
G4_NOT_VALUE = r"\b(?:not|no|never|none|n/a)\b"
G4_REQ_SUBJECT = r"\bthe\s+(?P<prop>[a-z][a-z0-9\-]*(?:\s+[a-z][a-z0-9\-]*){0,3}?)\s+of\s+(?:the\s+|your\s+|my\s+|this\s+|that\s+|these\s+|those\s+|its\s+)?(?P<item>[a-z0-9][a-z0-9&\-]*(?:\s+[a-z0-9&][a-z0-9&\-]*){0,4}?)\s+(?:should|must|has\s+to|have\s+to|needs?\s+to|is\s+to|can|will|is|are)\b"
G4_REQ_POINTS = r"\b(?:whatever|wherever|whichever)\b|\b(?:get|gets|end|ends|land|lands)\s+(?:to|up)\b|\breach(?:es|ed)?\b"
G4_REQ_THERE = r"\bfrom\s+(?:there|it|that\s+(?:page|listing)|this\s+(?:page|listing))\b"
G4_REQ_PAGE = r"\b(?:pages?|listings?)\b"
G4_RULE_HEAD = r"^(?P<lead>if|unless|when|whenever|provided)\s+(?:the\s+)?(?P<pa>[a-z0-9][a-z0-9 &/\-]{0,60}?)\s+of\s+(?:the\s+|your\s+|my\s+)?(?P<ia>[a-z0-9][a-z0-9 &/,\-]{0,80}?)\s+(?:(?:you|we|i)\s+(?:[a-z']+\s+){0,2}?)?(?:is|are)\s+(?P<va>[^,]{1,120}?),\s*(?:then\s+)?(?P<rest>(?:the|your|my|its|it|that|those|this)\b.+)$"
G4_RULE_TAIL = r"^(?:the\s+|your\s+|my\s+|its\s+)?(?P<pb>[a-z0-9][a-z0-9 &/\-]{0,60}?)\s+of\s+(?:the\s+|your\s+|my\s+)?(?P<ib>[a-z0-9][a-z0-9 &/,\-]{0,80}?)\s+(?:has\s+to|have\s+to|must|should|needs?\s+to|is\s+to)\s+be\s+(?P<vb>.+?)\s*[.!]?$"
G4_SIDE = r"(?:the\s+|your\s+|my\s+)?(?:(?P<{i}>[a-z0-9][a-z0-9 &/,\-]{{0,80}}?)(?:'s|')\s+(?P<{p}>[a-z0-9][a-z0-9 &/\-]{{0,60}}?)|(?P<{p}2>[a-z0-9][a-z0-9 &/\-]{{0,60}}?)\s+of\s+(?:the\s+|your\s+|my\s+)?(?P<{i}2>[a-z0-9][a-z0-9 &/,\-]{{0,80}}?))"
G4_RULE_EXCEPT = "^" + G4_SIDE.format(i='ib', p='pb') + r"\s+(?:must|should|has\s+to|have\s+to|needs?\s+to|is\s+to)\s+be\s+(?P<vb>[^,]{1,120}?),?\s+except\s+(?:when|if|where)\s+" + G4_SIDE.format(i='ia', p='pa') + r"\s+(?:is|are)\s+(?P<va>.+?)\s*[.!]?$"
G4_SWEEP_PAGES = 16
G4_SWEEP_STEPS = 24
G4_SWEEP_OPENS = 5
G4_SWEEP_GOOD = 3
G4_SWEEP_BY = 120.0
G4_RANK_VALUE = r"^(?:the\s+)?(?:\w+est|top|first|most|least)\b"
G4_RANK_COUNT = r"\b(?:out\s+)?of\s+(?:the\s+)?(?P<n>\w+)\s+(?:matching|that\s+match|listings?|ones?)\b"
G4_EARLY_BY = 150.0
G4_TRAIL_KEEP_S = 40.0
G4_JOINERS = r"(?:and|or|with)"
G4_NARROW_ROWS = 2
G4_NARROW_ROOM = 6
G4_BOUND_TAIL = r"\bor\s+(?:\w+er|more|less|above|below|over|under)\b"
G4_REF_PAGES = 3
G4_REF_OPENS = 2
G4_RANK_MEASURE = r"\b[a-z]+(?:est|er)\s+(?P<m>[a-z][a-z ]{2,40}?)(?=\s*(?:[,;.()]|$|\b(?:of|out|among|from|and|or|than|is|that|which)\b))"
G4_RANKED = r"\b(?:top|first|biggest|largest|highest|greatest|most|smallest|lowest|least|cheapest|dearest)\s+(?:one\s+)?(?:by|in|of)\b|\bout\s+of\s+the\s+(?:two|three|four|five|\d+)\b"


class _G4Chains:

    def _g4_init(self):
        for name in ('g4_shown g4_partner g4_conds g4_ids g4_ruled g4_meta g4_told g4_handed g4_need_meta g4_pair_text g4_said_cache g4_swept '
                     'g4_gap_served g4_spec_only g4_kept_chain g4_vals_before g4_rank_tries g4_rule_told g4_links g4_dead').split():
            setattr(self, name, {})
        for name in 'g4_settled g4_checked g4_tried g4_plains g4_late g4_link_props g4_narrowed g4_paired_said g4_far g4_short_told'.split():
            setattr(self, name, set())
        for name in 'g4_adopted g4_declined g4_walk_reach g4_nested_done g4_early g4_checkout g4_extra_round g4_call_first g4_view_done g4_late_walk_on'.split():
            setattr(self, name, False)
        self.g4_searches = self.g4_opens_now = self.g4_early_stop = self.g4_g1_mark = 0
        self.g4_round_t = self.g4_round_s = 0.0
        self.g4_live = self.g4_gap_now = self.g4_rules = self.g4_call_key = self.g4_last_key = None
        self.g4_found: list[str] = []
        self.g4_round_mark = -1
        self.g4_checkout_keep = G4_CHECKOUT_ROOM

    def g4_record(self, ident):
        return self.full.get(ident) or self.rows.get(ident) or {}

    def g4_query_cap(self, tool, field):
        props = (self.schemas.get(tool) or {}).get('properties') or {}
        return props.get(field, {}).get('maxLength') or 80

    def g4_d6(self, fix, act, **extra):
        self.trace.append(dict(kind='d6', fix=fix, act=act, **extra))

    def g4_lose(self, need, about, words, lost, gaps, meta=None):
        if meta is not None:
            self.g4_meta[(about, words)] = self.g4_need_meta[need] = meta
        lost.append(f'{need} -> find {about} (search: {words})')
        gaps.append((about, words))

    def g4_args(self, tool, args):
        faults = []
        shaped = _shape(args, self.schemas.get(tool), 'args', faults)
        return None if faults else shaped

    def g4_pointer_texts(self, ident, prop):
        spelled = _spelled(prop)
        return [text for p, text in self.overrides(ident) if _same_prop(p, prop) or (spelled and spelled <= _spelled(p))]

    @staticmethod
    def g4_sing(word):
        w = re.sub("['\u2019]s$", '', word)
        size = len(w)
        if size > 4 and w[-3:] == 'ies':
            return w[:-3] + 'y'
        if size > 4 and re.search('(?:ch|sh|ss|x|z)es$', w):
            return w[:-2]
        return w[:-1] if size > 3 and w[-1:] == 's' and w[-2:] not in ('ss', 'us', 'is') else w

    def g4_toks(self, text):
        low = re.sub("['\u2019]s\\b", '', str(text).lower())
        return [self.g4_sing(self.g4_figure(t)) for t in re.findall('\\d+(?:\\.\\d+)+[a-z]*|[a-z0-9]+', low)]

    @staticmethod
    def g4_figure(tok):
        hit = re.fullmatch('(\\d+)\\.(\\d+)([a-z]*)', tok)
        if not hit:
            return tok
        whole, frac, unit = hit.groups()
        frac = frac.rstrip('0')
        return f'{whole}.{frac}{unit}' if frac else whole + unit

    def g4_wordset(self, text):
        low = str(text).lower()
        out = set()
        for form in (low, _glued(low), re.sub('(\\d)([a-z])', '\\1 \\2', low)):
            out.update(self.g4_toks(form))
        return out | {G4_NUMBERS[w] for w in out if w in G4_NUMBERS}

    @staticmethod
    def g4_bound(phrase):
        return '(?<![a-z0-9])' + re.escape(phrase) + '(?![a-z0-9])'

    def g4_leaves(self, node, depth=0, keys=True):
        if depth > 6 or node is None or isinstance(node, bool):
            return []
        if isinstance(node, list):
            values, out = node, []
        elif isinstance(node, dict):
            values, out = list(node.values()), [str(k) for k in node] if keys else []
        else:
            return [str(node)]
        for value in values:
            out.extend(self.g4_leaves(value, depth + 1, keys))
        return out

    def g4_names(self, ident, skip=None):
        if skip is None:
            skip = self.not_maker_keys()
        out = []
        for key, value in (self.rows.get(ident) or {}).items():
            text = value.strip() if isinstance(value, str) else ''
            if key not in skip and 3 < len(text) < 41 and text.lower() not in NO_NAME and re.search('[a-z]', text.lower()):
                out.append(text)
        return out

    def g4_named_in(self, text, ident):
        low = text.lower()
        return [n for n in self.g4_names(ident) if re.search(self.g4_bound(n.lower()), low)]

    def g4_of_shop(self, ident, shop, title=None):
        name = re.sub("['\u2019]s$", '', shop.strip().lower())
        if len(name) < 3:
            return False
        row = self.rows.get(ident) or {}
        skip = (self.id_key, self.title_key() if title is None else title)
        rx = self.g4_bound(name)
        values = [v for k, v in row.items() if k not in skip] + list((_fact_block(row) or {}).values())
        return any(isinstance(v, str) and len(v) <= 40 and re.search(rx, v.lower()) for v in values)

    def g4_gap_ok(self, gap):
        return not re.search(G4_REL_STOP, gap) and len(re.findall(G4_COPULA, gap)) <= 1

    def g4_says_pair(self, value):
        low = ' '.join(value.lower().split())
        found = re.search(G4_PAIR, low[:G4_AFTER_CHARS])
        return found is not None and self.g4_gap_ok(low[:found.start()])

    def g4_clause_pairs(self, prop):
        if not prop:
            return False
        low = ' '.join(self.request.split()).lower()
        for found in re.finditer(self.g4_prop_regex(prop), low):
            start, end = found.span()
            stops = [m.end() for m in re.finditer('[.!?;](?=\\s)', low[:start])]
            left = stops[-1] if stops else 0
            nxt = re.search('[.!?;](?=\\s|$)', low[end:])
            right = len(low) if nxt is None else end + nxt.start()
            head = max(left, start - G4_BEFORE_CHARS)
            before = low[head:start]
            if re.search(G4_NEGATED, before):
                continue
            after = low[end:min(right, end + G4_AFTER_CHARS)]
            pair = re.search(G4_PAIR, after)
            if pair and self.g4_gap_ok(after[:pair.start()]):
                return True
            marks = list(re.finditer(G4_PAIR, before))
            if marks and self.g4_gap_ok(before[marks[-1].end():]) and not re.search(G4_REL_STOP, low[left:head + marks[-1].start()]):
                return True
        return False

    @_soft(False)
    def g4_is_partner(self, need):
        if need not in self.g4_partner:
            prop, _, value = need.partition(':')
            self.g4_partner[need] = self.g4_says_pair(value) or self.g4_clause_pairs(' '.join(prop.lower().split()))
        return self.g4_partner[need]

    def g4_text(self, need):
        if not G4_ON:
            return need
        linked = need in {m for _, m in self.refs}
        if linked and need not in self.g4_shown:
            self.g4_shown[need] = self.g4_rewrite(need) or need
        shown = self.g4_shown[need] if linked else need
        said = self.g4_line_said(need)
        if said:
            shown += f' (as the request words it: "{said}")'
        bound = self.g4_bound_said(need) if linked and not re.search(G4_EXCLUDE_LEAD, shown.partition(':')[2].lower()) else ''
        return shown + f' (the request adds "{bound}" to the value the pages give)' if bound else shown

    @_soft('')
    def g4_bound_said(self, need):
        key = need + '\0bound'
        if key not in self.g4_said_cache:
            found = self.g4_bound_tail(need.partition(':')[0].strip())
            self.g4_said_cache[key] = '' if not found or re.search(G4_BOUND_TAIL, need.lower()) else found
        return self.g4_said_cache[key]

    def g4_bound_tail(self, prop):
        for _, clause in self.g4_tails(prop)[1] if prop else ():
            ptr = re.search('\\b(?:pages?|listings?|whatever|wherever)\\b', clause)
            tail = ptr and re.search(G4_BOUND_TAIL + '\\W*$', clause[ptr.end():])
            if tail:
                return re.sub('\\W+$', '', tail.group(0))
        return ''

    @staticmethod
    def g4_rx(text):
        stems = []
        for w in re.findall('[a-z0-9]+', str(text or '').lower()):
            if re.search('(?:ch|sh|ss|x|z)es$', w):
                w = w[:-2]
            elif len(w) > 3 and w[-1] == 's' and w[-2:] != 'ss':
                w = w[:-1]
            stems.append(re.escape(w) + '(?:e?s)?')
        return f"(?<![a-z0-9]){'[^a-z0-9]+'.join(stems)}(?![a-z0-9])" if stems else ''

    @staticmethod
    def g4_line_words(text):
        low = re.sub("(?<=[a-z])'s\\b", '', str(text or '').lower())
        low = re.sub("(?<=s)'", '', low)
        return _roots(' '.join(re.findall('[a-z0-9]+', low)))

    def g4_line_said(self, need, number=0):
        if not G4_ON:
            return ''
        if need not in self.g4_said_cache:
            self.g4_said_cache[need] = self.g4_line_clause(need, number) or ''
        return self.g4_said_cache[need]

    @_soft('')
    def g4_line_clause(self, need, number=0):
        text = need.split(' (that listing: ')[0]
        prop, mark, value = text.partition(':')
        if not mark or any(re.search(rx, text, re.I) for rx in (G4_COND, G4_LINE_IF_SAID)):
            return ''
        owners = [n for n, item in enumerate(self.items, 1) if need in item.musts]
        owner = number or (owners[0] if owners else 0)
        if not 0 < owner <= len(self.items) or need not in self.items[owner - 1].musts:
            return ''
        prx, vrx = self.g4_rx(prop), self.g4_rx(value)
        if not (prx and vrx):
            return ''
        clauses = (c for sentence in re.split('(?<=[.!?])\\s+|\\n+', self.request) for c in re.split('[;:]', sentence))
        hits = [c.strip() for c in clauses if re.search(prx, c.lower()) and re.search(vrx, c.lower())]
        if not hits or any(not re.search(G4_LINE_SUBJECT, c, re.I) or re.search(G4_OUTSIDE, c, re.I) for c in hits):
            return ''
        labels = [self.g4_line_words(label) for other, item in enumerate(self.items, 1) if other != owner for label in (item.name, item.shelf or '')]
        return next((c for c in hits if any(words and words <= self.g4_line_words(c) for words in labels)), '')

    def g4_conditional(self, need):
        return bool(self.g4_line_said(need)) or bool(self.g4_cond(need))

    def g4_kept_exclusion(self, need, prop):
        tail = self.g4_bound_tail(prop)
        if tail:
            pass
        return bool(tail)

    def g4_unbacked_exclusion(self, prop, value):
        if not re.search(G4_EXCLUDE_LEAD, value.lower()):
            return False
        low, tails = self.g4_tails(prop)
        pointed = []
        for hit, tail in tails:
            if re.search('\\b(?:pages?|listings?|whatever|wherever)\\b', tail):
                stops = [m.end() for m in re.finditer('[.!?;](?=\\s)', low[:hit.start()])]
                pointed.append(low[stops[-1] if stops else 0:hit.end()] + tail)
        neg = '\\b(?:not|never|no|unlike|other\\s+than|different|differ\\w*|except|anything\\s+but|but|avoid\\w*|instead|apart|aside|besides|rather\\s+than|else|opposite|contrary)\\b|n\'t\\b'
        return bool(pointed) and not any(re.search(neg, c) for c in pointed)

    def g4_tails(self, prop, stops='[.!?;](?=\\s|$)'):
        low = ' '.join(self.request.split()).lower()
        tails = []
        for hit in re.finditer(self.g4_prop_regex(prop), low):
            rest = low[hit.end():]
            end = re.search(stops, rest)
            tails.append((hit, rest[:end.start()] if end else rest))
        return low, tails

    def g4_lost_exclusion(self, prop, value):
        low = value.lower()
        if re.search(G4_EXCLUDE_LEAD, low) or re.search(G4_LOST_EXCLUSION, low[:G4_BEFORE_CHARS]):
            return False
        for _, clause in self.g4_tails(prop)[1]:
            ptr = re.search('\\b(?:pages?|listings?|whatever|wherever|whichever)\\b', clause)
            head = clause[:ptr.start()] if ptr else None
            if head is not None and re.search(G4_LOST_EXCLUSION, head) and not re.search(G4_PAIR, head):
                return True
        return False

    @_soft('')
    def g4_rewrite(self, need):
        prop, colon, value = need.partition(':')
        head, body = prop.strip(), value.strip()
        if not (colon and head and body) or self.g4_cond(need):
            return ''
        paired = self.g4_says_pair(value)
        if not paired and self.g4_lost_exclusion(prop, value):
            rest = re.sub(G4_EQUAL_LEAD, '', body, count=1, flags=re.I).strip()
            if rest:
                return f'{head}: anything other than {rest}'
        if self.g4_unbacked_exclusion(prop, value) and not self.g4_kept_exclusion(need, prop):
            rest = re.sub(G4_EXCLUDE_LEAD, '', body, count=1, flags=re.I).strip()
            if rest:
                return f"{head}: {'what goes with' if self.g4_is_partner(need) else 'the same as'} {rest}"
        if paired or not self.g4_is_partner(need):
            return ''
        rest = re.sub(G4_EQUAL_LEAD, '', body, count=1, flags=re.I).strip()
        if not rest:
            return ''
        return f'{head}: what goes with ' + (rest if rest != body else 'the value given by ' + rest)

    def g4_texts(self, needs):
        return [self.g4_text(n) for n in needs]

    def g4_need(self, chain, pending):
        if not G4_ON:
            return None
        said = ' '.join(str(chain.get('need') or '').split()).lower().rstrip('. ')
        if not said:
            return None
        shapes = {}
        for p in pending:
            lows = [' '.join(t.split()).lower() for t in (p, self.g4_text(p))]
            shapes[p] = {x for low in lows for x in (low, low.partition(':')[2].strip())} - {''}
        hits = [p for p in pending if said in shapes[p]]
        if not hits and len(said) >= 40:
            stem = said.rstrip('.')
            hits = [p for p in pending if any(f.startswith(stem) or said.startswith(f) for f in shapes[p] if len(f) >= 40)]
        return hits[0] if len(hits) == 1 else None

    def g4_pair_value(self, need, ident):
        record = self.g4_record(ident)
        prop = ' '.join(need.partition(':')[0].lower().split())
        if not (prop and record):
            return ''
        own = {' '.join(str(v).lower().split()) for k, v in (_fact_block(record) or {}).items() if _same_prop(str(k), prop)}
        named = self.g4_prop_regex(prop)
        found = {}
        for sentence in (s for text in self.g4_leaves(record, keys=False) for s in re.split('(?<=[.!?;])\\s+', ' '.join(text.split()))):
            low = sentence.lower()
            spans = [m.span() for m in re.finditer(G4_PAIR_PAGE, low)]
            if len(spans) != 1:
                continue
            left, right = spans[0]
            if not re.search(named, low[:left]) or re.search('\\bwith\\b', low[right:]):
                continue
            tail = re.split('[,.;:()!?]', sentence[right:])[0]
            value = re.sub('\\s+only$', '', re.sub('^\\s*(?:the|a|an)\\s+', '', tail, flags=re.I).strip(), flags=re.I).strip()
            check = value.lower()
            if not value or len(value) > G4_VALUE_CHARS or not re.search('[a-z0-9]', check):
                continue
            if re.search('\\b(?:and|or|it|this|that|these|those|them|which|listing|page|shop|store|sold)\\b', check) or re.search(named, check) or ' '.join(check.split()) in own:
                continue
            found[value] = None
        return next(iter(found)) if len(found) == 1 else ''

    @_soft(None)
    def g4_settle(self):
        if not G4_ON:
            return
        differs = lambda a, b: _words(a) != _words(b)
        for need, value in [*self.ref_values.items()]:
            if need in self.g4_settled:
                continue
            self.g4_settled.add(need)
            last = (self.g4_ids.get(need) or [''])[-1]
            if not (last and self.page_read(last)):
                continue
            head, _, relation = self.g4_text(need).partition(':')
            if re.search(G4_LOOSE_SKIP, relation.lower()[:G4_AFTER_CHARS]):
                continue
            partner = self.g4_is_partner(need)
            own, how = self.g4_own_value(last, head)
            single = self.g4_pair_value(need, last)
            pair = single or own and self.g4_table_value(last, head, own)
            if pair and not single and partner and own and differs(own, pair) and self.g4_any_pair(head):
                pair = f"{pair} or {own} (that page's store rule pairs {own} with {pair})"
            if pair:
                if differs(pair, value):
                    self.ref_values[need] = pair
                    self.version += 1
                    if not partner:
                        rel = relation.strip()
                        self.g4_shown[need] = f'{head.strip()}: what goes with ' + (re.sub(G4_EQUAL_LEAD, '', rel, count=1, flags=re.I).strip() or rel)
                    self.g4_d6('#138', 'partner_value' if partner else 'page_pair', id=last, value=pair, own=own[:40], model=value[:60])
            elif how == 'note' and own and differs(own, value) and (self.g4_other_key(last, head, value) or self.g4_wider(own, value)):
                self.ref_values[need] = own
                self.version += 1

    def g4_any_pair(self, prop):
        low = ' '.join(self.request.split()).lower()
        rx = '\\b(?:anything|whatever)\\s+(?:that\\s+|which\\s+)?goes\\s+(?:together\\s+)?with\\b'
        return any(re.search(rx, re.split('[.!?;](?=\\s|$)', low[h.end():h.end() + G4_AFTER_CHARS])[0]) for h in re.finditer(self.g4_prop_regex(prop), low))

    def g4_prop_regex(self, prop):
        words = ' '.join(prop.lower().split()).split(' ')
        words[-1] = self.g4_sing(words[-1])
        parts = []
        for w in words:
            part = re.escape(w)
            if w.endswith(('our', 'or')):
                part = part.replace('our', 'ou?r').replace('or', 'ou?r')
            parts.append(part)
        return '(?<![a-z0-9])' + '\\s+'.join(parts) + '(?:s|es)?(?![a-z0-9])'

    def g4_own_value(self, ident, prop):
        record = self.g4_record(ident)
        pairs = list((_fact_block(record) or {}).items()) + list(record.items())
        said = next((' '.join(str(v).split()) for k, v in pairs if isinstance(v, (str, int, float)) and not isinstance(v, bool) and _same_prop(str(k), prop) and str(v).strip()), None)
        if said is not None:
            return said, 'attr'
        note = self.g4_note_value(record, prop)
        if note:
            return note, 'note'
        rx = '(?:^|\\n|\\s{2,})' + self.g4_prop_regex(prop)[len('(?<![a-z0-9])'):] + '\\s*:\\s*([^\\n:]{1,40}?)\\s*(?=\\n|\\s{2,}|$)'
        lines = {}
        for text in self.g4_leaves(record, keys=False):
            for hit in re.finditer(rx, text.lower()):
                if hit.group(1).strip():
                    lines.setdefault(hit.group(1).strip())
        return (next(iter(lines)), 'line') if len(lines) == 1 else ('', '')

    def g4_note_value(self, record, prop):
        if not prop.strip():
            return ''
        pattern = '\\b(?:for|with|a|an|its|in|has|have|and|offers?)\\s+([a-z0-9][\\w.\\-]*(?:\\s+[a-z0-9][\\w.\\-]*)?)\\s+' + self.g4_prop_regex(prop)[len('(?<![a-z0-9])'):]
        sentences = [s for text in self.g4_leaves(record, keys=False) if len(text) <= 600 for s in re.split('(?<=[.!?;])\\s+', text.lower())
                     if not re.search(G4_ONWARD_SAYS, s) and not re.search(G4_PAIR_PAGE, s)]
        found = {}
        for hit in (h for s in sentences for h in re.finditer(pattern, s)):
            value = re.sub('^(?:(?:the|a|an|its|uses?|made|comes?|features?|offers?|for|with|in|has|have|and)\\s+)+', '', hit.group(1)).strip()
            if value and not re.search(G4_NOT_VALUE, value) and not any(re.fullmatch(G4_POINTER, w) for w in value.split()):
                found.setdefault(value)
        return next(iter(found)) if len(found) == 1 else ''

    def g4_wider(self, stated, value):
        said = set(self.g4_toks(stated))
        return bool(said) and said < set(self.g4_toks(value))

    def g4_other_key(self, ident, prop, value):
        said = ' '.join(value.lower().split())
        block = _fact_block(self.g4_record(ident)) or {}
        return any(not _same_prop(str(k), prop) for k, v in block.items() if ' '.join(str(v).lower().split()) == said)

    def g4_table_value(self, ident, prop, own):
        named = self.g4_prop_regex(prop)
        norm = lambda x: ' '.join(self.g4_toks(_glued(x)))
        same = norm(own)
        found = {}
        for text in self.g4_leaves(self.g4_record(ident), keys=False):
            for sentence in re.split('(?<=[.!?;])\\s+', ' '.join(text.split())):
                low = sentence.lower().rstrip('.!? ')
                hit = re.search(named, low)
                if hit is None or len(re.findall('\\bwith\\b', low)) < 2:
                    continue
                if ':' in low:
                    body = low.rsplit(':', 1)[1]
                elif re.search('\\bpairs?\\b', low):
                    body = re.split('\\bpairs?\\b', low, maxsplit=1)[1]
                else:
                    body = low[hit.end():]
                parts = (re.fullmatch('\\s*(.+?)\\s+(?:goes\\s+(?:together\\s+)?with|go\\s+together\\s+with|pairs?\\s+with|with)\\s+(.+?)\\s*', p) for p in re.split(',\\s*(?:and\\s+)?|;\\s*|\\s+and\\s+', body))
                pairs = [(re.sub('^.*\\b(?:that|is|are|rule)\\s+', '', m.group(1)).strip(), m.group(2).strip()) for m in parts if m]
                if len(pairs) < 2:
                    continue
                for b in [b for a, b in pairs if norm(a) == same] or [a for a, b in pairs if norm(b) == same]:
                    if len(b) <= G4_VALUE_CHARS:
                        found.setdefault(b)
        return next(iter(found)) if len(found) == 1 else ''

    @_soft(False)
    def g4_cond(self, need):
        if not G4_ON:
            return False
        if need in self.g4_conds:
            return self.g4_conds[need]
        number = next((n for n, m in self.refs if m == need), 0)
        value = need.partition(':')[2]
        conditional = bool(re.search(G4_COND, value, re.I))
        if not conditional and self.g4_line_said(need, number):
            self.g4_conds[need] = True
            return True
        cleaned = value
        if not re.search('\\b(?:from|by)\\s+[A-Z]', value):
            for other, item in enumerate(self.items, 1):
                for label in sorted({item.name, item.shelf or ''} - {''}, key=len, reverse=True) if other != number else ():
                    cleaned = re.sub(re.escape(label) + "(?:['\u2019]s)?\\s+(?:listing|page)s?\\b", label, cleaned, flags=re.I)
        relation = not conditional and bool(re.search(G4_OWN_LINE, value, re.I))
        hit = False
        if value.strip() and (conditional or relation) and not re.search(G4_OUTSIDE, cleaned, re.I):
            low, skip = value.lower(), self.not_maker_keys()
            shops = {n.lower() for i in self.rows for n in self.g4_names(i, skip)}
            if not any(re.search(self.g4_bound(n), low) for n in shops):
                mine = {w for w in self.g4_toks(value) if len(w) >= 3}
                labels = [label for other, item in enumerate(self.items, 1) if other != number for label in (item.name, item.shelf or '')]
                hit = any(words and words <= mine for words in ({w for w in self.g4_toks(label) if len(w) >= 3} for label in labels))
        self.g4_conds[need] = hit
        if hit:
            self.g4_d6('#140', 'line_relation' if relation else 'line_condition', need=need[:100])
        return hit

    @_soft(False)
    def g4_plain(self, need):
        if not G4_ON or self.g4_line_said(need):
            return False
        value = need.partition(':')[2].strip()
        hit = 0 < len(value.split()) <= 4 and not re.search(G4_PLAIN_PTR, value.lower()) and not re.search('[A-Z]', value)
        if hit:
            self.g4_plains.add(need)
        return hit

    @_soft(None)
    def g4_nested_refs(self):
        if not G4_ON or self.g4_nested_done:
            return
        self.g4_nested_done = True
        for text in [str(x).strip() for entry in _items(self.brief.get('items')) if isinstance(entry, dict) for x in _items(entry.get('lookups'))]:
            key = _words(text.split(':')[0])
            owner = next((n for n, item in enumerate(self.items, 1) if text in item.musts), 0)
            if not owner:
                owner, text = next(((n, m) for n, item in enumerate(self.items, 1) for m in item.musts if _words(m.split(':')[0]) == key), (0, text))
            if owner and text and text not in {r for _, r in self.refs}:
                self.refs.append((owner, text))

    @_soft(None)
    def g4_request_refs(self):
        if not self.items:
            return
        sentences = [x.strip() for x in re.split('(?<=[.!?])\\s+', ' '.join(self.request.split())) if x.strip()]
        page_rx = '\\bthe\\s+(?:page|listing)\\b'
        for at, sentence in enumerate(sentences):
            low = sentence.lower()
            for hit in re.finditer(G4_REQ_SUBJECT, low):
                rest, prop = low[hit.end():], hit.group('prop').strip()
                if re.search(G4_REQ_PAGE, prop) or not re.search(G4_REQ_POINTS, rest):
                    continue
                said = set(self.g4_toks(hit.group('item')))
                best, owner = max((len(said & set(self.g4_toks(item.name))), n) for n, item in enumerate(self.items, 1))
                if not best:
                    owner = 1 if len(self.items) == 1 else 0
                if not owner:
                    continue
                item = self.items[owner - 1]
                taken = [m.split(':')[0] for m in item.musts] + [r.split(':')[0] for n, r in self.refs if n == owner]
                if any(_same_prop(t, prop) for t in taken):
                    continue
                if re.search(G4_REQ_PAGE, rest):
                    desc = re.sub('^\\s*(?:be\\s+)?', '', sentence[hit.end():]).rstrip('.!? ')
                else:
                    back = [s for s in sentences[max(0, at - 2):at][::-1] if re.search(page_rx, s.lower())] if re.search(G4_REQ_THERE, rest) else []
                    if not back:
                        continue
                    lead = back[0][re.search(page_rx, back[0].lower()).start():]
                    phrase = re.split(',?\\s+(?:and\\s+)?(?:then\\s+)?follow', lead, maxsplit=1, flags=re.I)[0].rstrip('.!?, ')
                    desc = f'the value reached from {phrase} once each page it points to is opened in turn'
                text = f'{prop}: {desc}'
                item.musts.append(text)
                self.refs.append((owner, text))

    @_soft(None)
    def g4_unmix_words(self):
        low = ' '.join(self.request.split()).lower()
        for number, item in enumerate(self.items, 1):
            pointers = [need for n, need in self.refs if n == number and need in item.musts]
            moved = []
            for said in (' '.join(p.partition(':')[2].lower().split()) for p in pointers):
                for must in item.musts:
                    if must in pointers or must in moved:
                        continue
                    prop, value = (' '.join(x.lower().split()) for x in must.partition(':')[::2])
                    if not (prop and value):
                        continue
                    named = self.g4_prop_regex(prop)
                    if not re.search(named + '\\s+(?:of\\s+|is\\s+|=\\s*|:\\s*)?' + re.escape(value) + '(?![a-z0-9])', said):
                        continue
                    starts = [m.start() for m in re.finditer(named, low)]
                    if starts and all(self.g4_in_description(low, at) for at in starts):
                        moved.append(must)
            if moved:
                item.musts = [m for m in item.musts if m not in moved]

    def g4_in_description(self, low, at):
        stops = [m.end() for m in re.finditer('[.!?;](?=\\s)', low[:at])]
        head = low[stops[-1] if stops else 0:at]
        pages = list(re.finditer('\\bthe\\s+(?:page|listing)s?\\s+(?:of|from|for)\\b', head))
        if not pages:
            return False
        rest = head[pages[-1].end():]
        return bool(re.search('\\b(?:with|has|have|having)\\b', rest)) and not re.search('\\b(?:and|but)\\s+(?:the|my|your|its|it|i)\\b', rest)

    @_soft([])
    def g4_cond_rules(self):
        if self.g4_rules is None:
            self.g4_rules = []
            for sentence in re.split('(?<=[.!?])\\s+(?=[A-Z])', ' '.join(self.request.split())):
                if self.g4_except_rule(sentence):
                    continue
                head = re.match(G4_RULE_HEAD, sentence.strip().lower())
                tail = head and re.match(G4_RULE_TAIL, head.group('rest'))
                if not tail:
                    continue
                a, b = self.g4_item_named(head.group('ia')), self.g4_item_named(tail.group('ib'))
                if a and b and a != b:
                    self.g4_rules.append({'form': 'unless' if head.group('lead') == 'unless' else 'if', 'a': a, 'pa': head.group('pa').strip(),
                                          'values': [v.strip() for v in re.split(',\\s*|\\s+or\\s+', head.group('va')) if v.strip()],
                                          'b': b, 'pb': tail.group('pb').strip(), 'vb': tail.group('vb').strip(), 'sentence': sentence.strip()})
        return self.g4_rules

    def g4_except_rule(self, sentence):
        hit = re.match(G4_RULE_EXCEPT, sentence.strip().lower())
        if not hit:
            return False
        side = lambda key: (hit.group(key) or hit.group(key + '2') or '').strip()
        a, b = self.g4_item_named(side('ia')), self.g4_item_named(side('ib'))
        if not (a and b and a != b):
            return False
        self.g4_rules.append({'form': 'except', 'a': a, 'pa': side('pa'), 'values': [v.strip() for v in re.split(',\\s*|\\s+or\\s+', hit.group('va')) if v.strip()],
                              'b': b, 'pb': side('pb'), 'vb': hit.group('vb').strip(), 'sentence': sentence.strip()})
        return True

    def g4_item_named(self, phrase):
        flat, said = _words(phrase), _roots(phrase)
        exact = next((n for n, item in enumerate(self.items, 1) if flat in (_words(item.name), _words(item.shelf or ''))), 0)
        if exact:
            return exact
        scores = [len(said & (_roots(item.name) | _roots(item.shelf or ''))) for item in self.items]
        top = max(scores, default=0)
        return scores.index(top) + 1 if top and scores.count(top) == 1 else 0

    @_soft(None)
    def g4_ref_scope(self):
        text = ' '.join(self.request.split())
        for number, need in list(self.refs):
            if not 0 < number <= len(self.items) or self.g4_cond(need):
                continue
            item = self.items[number - 1]
            names = [w for w in re.findall('\\b[A-Z][a-z]+[a-z]\\b', need.partition(':')[2]) if re.search(f'\\b{w}\\b', text)]
            hit = re.search(f'\\b{names[0]}\\b', text) if names else None
            intro = hit and re.match("\\s*(?:'s\\s+[a-z &]+?\\s+)?(?:sells|has|offers|carries|stocks)?,?\\s*(?:[-\\u2013]\\s*)?(?:the\\s+ones?\\s+)?(?:with|that\\s+(?:has|have|comes\\s+with))\\b", text[hit.end():].lower())
            if not intro:
                continue
            shop = names[0].lower()
            start = hit.end() + intro.end()
            end = re.search('[.;!?(](?=\\s|$)|\\s[-\\u2013]\\s+and\\b|,?\\s*\\b(?:whether|following|and\\s+chase|points?\\s+to|or\\s+the\\s+listing|either)\\b', text[start:])
            stop = start + end.start() if end else start + min(len(text) - start, 160)
            span, rest = text[start:stop].lower(), f'{text[:hit.start()]} {text[stop:]}'.lower()
            linked = [m for _, m in self.refs]
            cut = []
            for must in list(item.musts):
                value = must.partition(':')[2].strip().lower()
                if must == need or len(value) < 2 or must in linked:
                    continue
                rx = f'(?<![a-z0-9]){re.escape(value)}(?![a-z0-9])'
                if value == shop or re.search(rx, span) and not re.search(rx, rest):
                    item.musts.remove(must)
                    cut.append(must)
            kept = [v for v in (m.partition(':')[2].strip().lower() for m in cut) if v != shop]
            if cut and not any(v in need.lower() for v in kept):
                new = f"{need.rstrip(' ,.')}, with {span.strip(' ,-')}"
                item.musts[item.musts.index(need)] = new
                self.refs[self.refs.index((number, need))] = (number, new)

    @_soft(None)
    def g4_fit_scope(self):
        if len(self.items) < 2:
            return
        sentences = list(filter(str.strip, re.split('(?<=[.!?])\\s+', ' '.join(self.request.split()))))
        code = '(?<![A-Za-z0-9])(?=[A-Za-z0-9-]*[0-9])(?=[A-Za-z0-9-]*[A-Za-z])[A-Za-z0-9][A-Za-z0-9-]{3,}(?![A-Za-z0-9])'
        roots = []
        for item in self.items:
            names = _roots(item.name) | _roots(item.shelf or '')
            roots.append({w for w in names if len(w) >= 3})
        linked = {m for _, m in self.refs}
        for number, item in enumerate(self.items, 1):
            for must in [*item.musts]:
                value = must.partition(':')[2].strip()
                codes = re.findall(code, value)
                if must in linked or len(codes) != 1 or re.sub(code, '', value).strip(' ()-,.'):
                    continue
                mark = '(?<![A-Za-z0-9])' + re.escape(codes[0]) + '(?![A-Za-z0-9])'
                named = []
                for sentence in sentences:
                    if re.search(mark, sentence, re.I):
                        said = _roots(sentence)
                        named.append({n for n, r in enumerate(roots, 1) if r & said})
                if named and all(others and number not in others for others in named):
                    item.musts.remove(must)

    @_soft(None)
    def g4_cond_cut(self):
        rules = self.g4_cond_rules()
        if not rules:
            return
        outside = ' '.join(self.request.split()).lower()
        for sentence in [r['sentence'].lower() for r in rules]:
            outside = outside.replace(sentence, ' ')
        for rule in rules:
            item, pa = self.items[rule['a'] - 1], rule['pa']
            allowed = {w for v in rule['values'] for w in self.g4_toks(v)}
            cut = []
            for must in item.musts:
                prop, colon, value = must.partition(':')
                words = [w for w in self.g4_toks(value) if w != 'or']
                if not (colon and words) or not set(words) <= allowed:
                    continue
                if not _same_prop(prop, pa) and _roots(prop) & _roots(pa) != _roots(pa):
                    continue
                if not any(re.search(self.g4_bound(w), outside) for w in words):
                    cut.append(must)
            if cut:
                item.musts = [m for m in item.musts if m not in cut]

    def g4_code_need(self, item):
        found = (_codes(m.partition(':')[2] if ':' in m else m) for m in item.musts)
        return next((codes[0] for codes in found if codes), '')

    def g4_sweep_noun(self, item):
        parts = [p.strip() for p in re.split('\\s+(?:and|&)\\s+|\\s*[/,]\\s*', item.name) if p.strip()]
        if len(parts) < 2:
            words = item.name.split()
            return item.name if len(words) <= 3 else ' '.join(words[-2:])
        last = parts[-1].split()
        words = last if len(last) > 1 else parts[0].split()
        return ' '.join(words[-2:] if len(words) > 3 or len(last) > 1 else words)

    def g4_states_need(self, ident, prop, value):
        record = self.full.get(ident) or {}
        words = set(self.g4_toks(value))
        under = [v for k, v in (_fact_block(record) or {}).items() if _same_prop(str(k), prop)]
        return any(words <= self.g4_wordset(t) for t in under or [' '.join(self.g4_leaves(record))])

    @_soft([])
    def g4_cond_sweep(self, stop_at):
        plan = self.value_template()
        if not plan:
            return []
        tool, base, field = plan
        limit = self.g4_query_cap(tool, field)
        listed = lambda good: '; '.join(f'{i} ({p:g})' for i, p in good)
        shown = []
        for at, rule in enumerate(self.g4_cond_rules()):
            a, b = rule['a'], rule['b']
            first, second = self.items[a - 1], self.items[b - 1]
            if rule['form'] != 'unless' or not self.g4_code_need(first):
                continue
            good = self.g4_swept[at] = self.g4_sweep_item(a, rule['values'][:3], rule['pa'], tool, base, field, limit, stop_at)
            if not good:
                continue
            shown.append(f"[Cairn went through every result page for item {a} ({first.name}) under the request's rule ({rule['sentence']}); cheapest first, the listings that state a fit for the code, meet every requirement and carry a value that frees item {b}] {listed(good)}")
            more = self.g4_sweep_item(b, [''], '', tool, base, field, limit, stop_at) if self.g4_code_need(second) else []
            if more:
                shown.append(f'[Cairn went through every result page for item {b} ({second.name}) in the same way] {listed(more)}')
        return shown

    def g4_sweep_item(self, number, escapes, prop, tool, base, field, limit, stop_at):
        item = self.items[number - 1]
        code = self.g4_code_need(item)
        cat_key = self.category_key()
        linked = {r for _, r in self.refs}
        positive = []
        for must in item.musts:
            head, colon, value = must.partition(':')
            plain = not _codes(value) and not any(re.search(rx, value, re.I) for rx in (OPEN_NOT, G4_COND))
            if colon and must not in linked and plain:
                positive.append((head, value))
        short = [v.strip() for _, v in positive if len(v.split()) <= 3][:2]
        start, pool, pages_seen = self.step, [], set()
        noun = self.g4_sweep_noun(item)
        for escape in escapes:
            query = ''
            for part in [escape, *short, noun]:
                joined = f'{query} {part}'.strip()
                if part and len(joined) <= limit:
                    query = joined
            args = self.g4_args(tool, {**base, field: query})
            pages = 0
            while args is not None and pages < G4_SWEEP_PAGES and not self.finished:
                if self.step - start >= G4_SWEEP_STEPS or self.step >= stop_at or self.clock() >= G4_SWEEP_BY:
                    break
                got = self.g4_fetch_rows(tool, args)
                if got is None:
                    break
                ids = tuple(i for i, _ in got[1])
                if not ids or ids in pages_seen:
                    break
                pages_seen.add(ids)
                pool.extend([i for i in ids if i not in pool])
                pages += 1
                *_, param, value = self.paging(tool, got[0]) or (0, 0, None, None)
                if value is None or value == args.get(param):
                    break
                args = self.g4_args(tool, {**args, param: value})
        cap = None if self.brief.get('budget_scope') == 'each' else self.budget
        ranked = []
        for ident in pool:
            row = self.rows.get(ident) or {}
            if cat_key and not self.owns(item, f"{row.get(cat_key) or ''}"):
                continue
            text = _dump(row)
            marks, price = _fit_marks(text), self.price_of(ident)
            works = any(_code_hit(w, code) for w in marks['works'])
            barred = any(_code_hit(b, code) for b in marks['bars'])
            if not self.buyable(ident) or not works or barred:
                continue
            if price is not None and cap is not None and price * item.qty > cap:
                continue
            have = self.g4_wordset(text)
            shows = sum(1 for _, v in positive if set(self.g4_toks(v)) <= have)
            ranked.append((-shows, float('inf') if price is None else price, ident))
        good, opened = [], 0
        frees = [e for e in escapes if e]
        for _, price, ident in sorted(ranked):
            if self.finished or self.step >= stop_at or len(good) >= G4_SWEEP_GOOD or opened >= G4_SWEEP_OPENS:
                break
            if ident not in self.full:
                self.fill_facts([ident], self.tail())
                opened += 1
                if ident not in self.full:
                    continue
            met = all(self.g4_states_need(ident, p.strip(), v.strip()) for p, v in positive if v.strip())
            if met and (not frees or any(self.g4_states_need(ident, prop, e) for e in frees)):
                good.append((ident, price))
        good.sort(key=lambda g: g[1])
        return good

    @_soft('')
    def g4_rule_note(self, name):
        if name != self.roles.get('cart'):
            return ''
        cat_key = self.category_key()
        notes = []
        for at, rule in enumerate(self.g4_cond_rules()):
            a, b, pa, form, values = rule['a'], rule['b'], rule['pa'], rule['form'], rule['values']
            item = self.items[a - 1]
            line = next((i for i in self.cart_ids() if i not in self.dropped and cat_key and self.owns(item, str(self.g4_record(i).get(cat_key) or ''))), '')
            if not line or self.g4_rule_told.get(at) == line:
                continue
            said = [' '.join(str(v).split()) for k, v in (_fact_block(self.g4_record(line)) or {}).items() if _same_prop(str(k), pa) and str(v).strip()]
            hit = any(set(self.g4_toks(v)) <= self.g4_wordset(text) for v in values for text in said)
            self.g4_rule_told[at] = line
            stated = f'its {pa} is {said[0]}' if said else f'its record states no {pa}'
            head = f"[Cairn] Cart check against the request's rule ({rule['sentence']}): item {a}'s line {line} ({stated})"
            if form == 'except' and not hit:
                whole = self.g4_wordset(_dump(self.g4_record(line)))
                hit = any(set(self.g4_toks(v)) <= whole for v in values)
                stated += f"; its title or description names {' or '.join(values)}" if hit else ''
                head = f"[Cairn] Cart check against the request's rule ({rule['sentence']}): item {a}'s line {line} ({stated})"
            if form == 'except':
                rule_now = f"must not be {rule['vb']}" if hit else f"must be {rule['vb']}"
                notes.append(f"{head} {'meets' if hit else 'does not meet'} the exception, so item {b}'s {rule['pb']} {rule_now}. The rule works both ways: with item {a}'s {pa} one of {', '.join(values)}, item {b} with {rule['pb']} {rule['vb']} breaks it; with any other {pa}, item {b} needs {rule['vb']}.")
            elif hit == (form == 'if'):
                other = f"its {pa} is {'one' if form == 'unless' else 'none'} of: {', '.join(values)}"
                notes.append(f"{head} triggers it, so item {b}'s {rule['pb']} must be {rule['vb']}. Should no fitting item {b} listing have that, move item {a} to a listing whose record states that {other}; the rule then no longer binds.")
            else:
                notes.append(f"{head} leaves it inactive. Item {b}'s {rule['pb']} is unconstrained (any value fits), so choose item {b} on its other requirements alone. This stays true only while that line remains in the cart.")
        return '\n' + '\n'.join(notes) if notes else ''

    @_soft([])
    def g4_cond_lines(self):
        out = []
        for at, rule in enumerate(self.g4_cond_rules()):
            if rule['form'] == 'except':
                out.append(f"the request's rule ({rule['sentence']}) works both ways: when item {rule['a']}'s {rule['pa']} is one of {', '.join(rule['values'])}, item {rule['b']}'s {rule['pb']} must NOT be {rule['vb']}; otherwise it must be {rule['vb']}. Choose the two items together (for a cheapest pick, the cheaper order overall)")
                continue
            if at not in self.g4_swept:
                continue
            a, b, pa, pb = rule['a'], rule['b'], rule['pa'], rule['pb']
            unless = rule['form'] == 'unless'
            one = f"item {a}'s {pa} is {'one' if unless else 'none'} of: {', '.join(rule['values'])}"
            parts = [f"the request's rule ({rule['sentence']}) is satisfied either way: (1) {one} (stated in its record), which leaves item {b}'s {pb} free; or (2) item {b}'s {pb} is {rule['vb']}, which leaves item {a}'s {pa} free"]
            if unless:
                parts.append(f'; an item {a} listing whose record gives no {pa} only qualifies for way 2')
            parts.append('. Pick the two items together (for a cheapest pick, the cheaper order overall); if no listing satisfies one way, use the other; do not end without buying while a way remains untried')
            if self.g4_swept.get(at):
                parts.append('. Way 1 listings found: ' + ', '.join(f'{i} ({p:g})' for i, p in self.g4_swept[at]))
            out.append(''.join(parts))
        return out

    def g4_trace_marks(self):
        acts = ('onward', 'dead_end', 'reject_link', 'rank_short', 'known')
        return [e for e in self.trace if isinstance(e, dict) and (e.get('kind') == 'link_known' or e.get('kind') == 'd6' and e.get('act') in acts)]

    def g4_pending(self, pending):
        self.g4_nested_refs()
        self.g4_opens_now = 0
        out = [p for p in pending if not (self.g4_cond(p) or self.g4_plain(p))]
        seen = (frozenset(self.opened), len(self.rows), tuple(sorted(self.ref_values.items())), frozenset(self.g4_ruled), frozenset(self.g4_told), len(self.g4_trace_marks()))
        self.g4_call_key = (tuple(sorted(out)), *seen)
        self.g4_call_first = True
        self.g4_round_t = self.g4_round_s = 0.0
        if out:
            self.g4_adopt_open()
        return out

    def g4_lookups(self, lookups):
        self.g4_nested_refs()
        out = []
        for need in lookups:
            if self.g4_cond(need) or self.g4_plain(need):
                continue
            out.append(self.g4_text(need))
        if out:
            self.g4_adopt_open()
        return out

    @_soft(None)
    def g4_adopt_open(self):
        if self.g4_adopted or not G4_ON or any(self.roles.get(r) for r in ('open', 'offer')):
            return
        self.g4_adopted = True
        busy = set(map(self.roles.get, ('search', 'compare', 'ask', 'cart', 'cart_view', 'buy', 'refuse')))
        tools = [t for t in self.schemas if t not in busy and self.single_target(t) and not self.lists_things(t)]
        if len(tools) != 1:
            return
        tool = self.roles['open'] = tools[0]
        target = self.single_target(tool) or ''
        for name, args in [*self.read_args.values()]:
            ident = f"{args.get(target) or ''}".strip()
            if name == tool and ident in self.full and ident not in self.opened:
                self.opened.add(ident)
                self.views.setdefault(ident, set()).add(tool)

    def g4_key_words(self):
        records = [*self.full.values(), *self.rows.values()]
        return {t for record in records for key in [*record, *(_fact_block(record) or {})] for t in self.g4_toks(_words(str(key)))}

    def g4_missing(self, need, ident, shops):
        prop, _, desc = need.partition(':')
        low = ','.join(p for p in desc.split(',') if not re.match('\\s*and\\b.*\\b(?:listings?|pages?)\\b', p.lower())).lower()
        keys = self.g4_key_words()
        page = self.g4_wordset(' '.join(self.g4_leaves(self.g4_record(ident))))
        known_tok = keys | page
        known_word = known_tok | set(self.g4_toks(prop)) | set(self.g4_toks(' '.join(shops)))
        ranks = {m.group(1) for m in re.finditer('\\bthe\\s+([a-z]+est)\\b', low)} | self.g4_link_props
        words = {}
        unit = False
        for raw in re.findall("[a-z0-9]+(?:['\u2019][a-z]+)?", low):
            tok = re.sub("['\u2019][a-z]+$", '', raw)
            word = self.g4_sing(tok)
            if tok in ranks or word in ranks:
                continue
            if re.match('\\d', tok):
                unit = True
                continue
            if unit:
                unit = False
                continue
            if len(tok) < 4 or re.fullmatch(G4_POINTER, tok) or re.fullmatch(G4_POINTER, word) or word in known_word or tok in known_tok:
                continue
            words.setdefault(word)
        return list(words)

    def g4_first_words(self, need, first):
        shops = self.g4_named_in(need, first)
        missing = self.g4_missing(need, first, shops) if shops else []
        if not missing or self.left() <= self.g4_scale(G4_ROOM, G4_ROOM_MIN) or self.g4_early_room() < 2 or self.clock() > HUNT_BY or self.rushed():
            return []
        cat_key = self.category_key()
        label = str((self.rows.get(first) or {}).get(cat_key) or '') if cat_key else ''
        shop, title, wanted = shops[0], self.title_key(), set(missing)

        def fits(ids):
            keep = [i for i in dict.fromkeys(ids) if i != first and i in self.rows and not self.page_read(i) and i not in self.g4_ruled and i not in self.gone
                    and self.g4_of_shop(i, shop, title) and (not label or str((self.rows.get(i) or {}).get(cat_key) or '') == label)]
            keep.sort(key=lambda i: -len(wanted & self.g4_wordset(' '.join(self.g4_leaves(self.rows.get(i) or {})))))
            return keep
        plan = self.value_template()
        found = []
        if plan:
            tool, base, field = plan
            room, query = self.g4_query_cap(tool, field), ''
            for word in [shop, *missing[:G4_MISSING_WORDS]]:
                joined = f'{query} {word}'.strip()
                if len(joined) <= room:
                    query = joined
            args = self.g4_args(tool, {**base, field: query})
            got = None if args is None else self.g4_fetch_rows(tool, args)
            if got is not None:
                found = fits([i for i, _ in got[1]])
        return (found or fits(self.seen_order[::-1]))[:G4_FIRST_OPENS]

    def g4_said(self, low, phrase):
        found = re.search(self.g4_bound(phrase) + '\\s*(?:(?:of|is|=|:|being)\\s+)?', low)
        if found is None or re.search('\\b(?:by|most|least|highest|lowest|largest|smallest|biggest|top)\\s*$', low[:found.start()]):
            return ''
        toks = re.findall('[a-z0-9][a-z0-9\\-./]*', re.split('[,;()]|\\.(?:\\s|$)', low[found.end():])[0])[:4]
        cut = next((k for k, tok in enumerate(toks) if re.fullmatch(G4_VALUE_STOP, tok)), len(toks))
        return ' '.join(toks[:cut])

    def g4_rule_out(self, need, first):
        shops = self.g4_named_in(need, first)
        block = _fact_block(self.full.get(first) or {}) or {}
        if not (shops and block):
            return None
        prop, _, desc = need.partition(':')
        low = ' '.join(re.sub("['\u2019]s\\b", '', desc.lower()).replace('_', ' ').split())
        said_words = self.g4_wordset(low)
        longer = {p for p in self.g4_fact_keys() if p and re.search(self.g4_bound(p), low)}
        for key, value in block.items():
            phrase, text = _words(str(key)), ' '.join(str(value).split())
            bound = self.g4_bound(phrase)
            if not phrase or _same_prop(phrase, prop) or not re.search(bound, low) or any(p != phrase and re.search(bound, p) for p in longer):
                continue
            if not text or len(text.split()) > G4_RULE_WORDS:
                continue
            said = self.g4_said(low, phrase)
            if said and not (re.search('\\d', said) and re.search('\\d', text)) and not self.g4_wordset(text) & said_words:
                return str(key), text, shops[0], said
        return None

    def g4_note_gap(self, links, ids):
        if any(i in self.rows and not self.page_read(i) for i in ids):
            return
        gap = next((l for l, i in zip(links, ids) if i not in self.rows), {})
        shop = str(gap.get('shop') or '').strip()
        if not gap or len(shop) < 3 or shop.lower() in NO_NAME:
            return
        raw = gap.get('values')
        values = []
        for entry in [{'property': k, 'value': v} for k, v in raw.items()] if isinstance(raw, dict) else _items(raw):
            if isinstance(entry, dict):
                prop, value = (str(x or '').strip() for x in (entry.get('property'), entry.get('value')))
            elif isinstance(entry, str) and ':' in entry:
                prop, value = (x.strip() for x in entry.split(':', 1))
            else:
                continue
            if value and value.lower() not in NO_NAME:
                values.append((prop, value))
            elif not value and prop and len(prop) <= G4_VALUE_CHARS:
                values.append(('', prop))
        about = str(gap.get('about') or '') or 'the listing it points at'
        meta = self.g4_gap_now = {'shop': shop, 'kind': str(gap.get('kind') or '').strip(), 'values': values[:6]}
        self.g4_meta[(about, str(gap.get('find') or '').strip())] = meta

    @_soft(False)
    def g4_vet(self, need, links, ids, reach, lost, gaps, chain=None):
        if not G4_ON:
            return False
        self.g4_page_view()
        self.g4_live, self.g4_walk_reach = None, False
        self.g4_code_ids(links, ids)
        self.g4_keep_chain(need, links, ids, chain)
        props = set()
        for link in links:
            for p, _ in self.g4_link_values(link):
                props.update(self.g4_toks(p))
        self.g4_link_props = props
        self.g4_ids[need], self.g4_gap_now = list(ids), None
        self.g4_note_gap(links, ids)
        if self.g4_gap_now:
            self.g4_gap_values(need, links, ids)
            self.g4_need_meta[need] = self.g4_gap_now
        if self.g4_onward(need, links, ids, lost, gaps) or self.g4_reject_link(need, links, ids, lost, gaps):
            return True
        if any(check(need, links, ids, chain, lost, gaps) for check in (self.g4_dead_end, self.g4_rank_short)):
            return True
        first = next(iter(ids), '')
        if not first or not self.page_read(first):
            return False
        ruled = self.g4_rule_out(need, first)
        if ruled:
            key, value, shop, said = ruled
            self.g4_ruled[first] = (key, value)
            cat_key = self.category_key()
            kind = f"{(self.rows.get(first) or {}).get(cat_key) or ''}" if cat_key else ''
            about = f'the listing the requirement describes ({first} is not it: its {key} is {value})'
            words = ' '.join(filter(None, (shop, kind, said)))
            self.g4_meta[(about, words)] = dict(shop=shop, kind=kind, values=[(key, said)])
            self.g4_lose(need, about, words, lost, gaps)
            return True
        busy = self.trails >= min(6 if self.left() > 15 else 4, self.trail_room or 6)
        if busy or need in self.g4_checked or self.cost >= SPEND_HARD:
            return False
        self.g4_checked.add(need)
        picks = self.g4_first_words(need, first)
        reach.extend([i for i in picks if i not in reach])
        return bool(picks)

    def g4_pointer(self, text):
        shop = re.search('\\b(?:from|by)\\s+([A-Z][A-Za-z0-9]+)', text)
        if shop is None:
            return self.g4_pointer_lead(text)
        name, after = shop.group(1), text[shop.end():]
        head = re.search('^\\s*(?:the|a|an)?\\s*(.*?)\\s+(?:product|listing|item|one|page)?\\s*(?:sold\\s+)?(?:from|by)\\s+' + re.escape(name), text)
        kind = head.group(1).strip(' ,') if head else ''
        lead = re.match('((?:[a-z][a-z0-9\\-]*,?\\s+)+)(?=[A-Z])', kind)
        values = [('', w) for w in re.findall('[a-z][a-z0-9\\-]*', lead.group(1))] if lead else []
        if lead:
            kind = kind[lead.end():]
        keys = sorted(self.g4_fact_keys(), key=len, reverse=True)
        inner = re.search('\\(([^()]{3,120})\\)', after) or re.search(':\\s*([^.;]{3,160})', after)
        for part in re.split(',\\s*|;\\s*|\\s+and\\s+', inner.group(1) if inner else ''):
            part = part.strip(' :').lower()
            if not part:
                continue
            key = next((k for k in keys if k and (part.startswith(k + ' ') or part.startswith(k + ':') or part.endswith(' ' + k))), '')
            if not key:
                value = part
            elif part.endswith(' ' + key):
                value = part[:-len(key)].strip(' :')
            else:
                value = part[len(key):].strip(' :')
            values.append((key, re.sub('^(?:a|an|the)\\s+', '', value)))
        return {'shop': name, 'kind': kind, 'values': [(k, v) for k, v in values if v][:6]}

    def g4_fact_keys(self):
        return {_words(str(k)) for r in self.full.values() for k in (_fact_block(r) or {})}

    def g4_pointer_lead(self, text):
        first = re.match('^\\s*(?:a|an)\\s+(?:different|other|another|separate)\\s+([a-z][a-z0-9&\\- ]{1,40}?),\\s+(?=the\\s+[A-Z])', text)
        if first:
            text = text[first.end():]
        hit = re.match('^\\s*(?:the|a|an)\\s+([A-Z][A-Za-z0-9]+)\\s+([a-z][a-z0-9&\\- ]{1,60}?)(?=\\s+(?:in|with|that|which)\\b|\\s*[,(]|\\s*$)', text)
        if hit is None:
            return None
        rest = re.split('(?i),?\\s+(?:not\\b|rather\\s+than|instead\\b)', text[hit.end():])[0]
        rest = re.sub('^\\s*(?:in|with|that\\s+(?:has|is)|which\\s+(?:has|is))\\s+', '', rest).strip(' ,.()')
        keys = sorted(self.g4_fact_keys(), key=len, reverse=True)
        values = []
        for part in (p.strip(' :.').lower() for p in re.split(',\\s*|;\\s*|\\s+and\\s+', rest)):
            if not part:
                continue
            key = next((k for k in keys if k and (part.endswith(' ' + k) or part.startswith(k + ' '))), '')
            if key:
                part = (part[:-len(key)] if part.endswith(' ' + key) else part[len(key):]).strip(' :')
            value = re.sub('^(?:a|an|the)\\s+', '', part)
            if first:
                value = re.sub('^[a-z]+s\\s+(?=\\d)', '', value)
            if value:
                values.append((key, value))
        kind = first.group(1) if first else hit.group(2)
        return {'shop': hit.group(1), 'kind': kind.strip(), 'values': values[:6]} if values else None

    def g4_onward(self, need, links, ids, lost, gaps):
        if not ids or not all(ids) or not all(self.page_read(i) for i in ids) or str(links[-1].get('find') or '').strip():
            return False
        texts = self.g4_pointer_texts(ids[-1], need.partition(':')[0])
        meta = self.g4_pointer(texts[0]) if texts and texts[0] else None
        if not meta:
            return False
        shop = meta['shop']
        words = ' '.join([shop, *[v for _, v in meta['values']][:3]])
        self.g4_lose(need, texts[0].strip()[:200], words, lost, gaps, meta)
        self.g4_d6('#165', 'onward', id=ids[-1], shop=shop, values=meta['values'][:3])
        return True

    @_soft('')
    def g4_decline_open(self):
        if not G4_ON or self.g4_declined or self.finished or self.left() < 4 or self.model_room() < 25:
            return ''
        live = {need for _, need in self.needs_now()}
        tool = self.offer_tool()
        target, search = self.single_target(tool), self.roles.get('search')
        if not (tool and target):
            return ''
        for need, meta in self.g4_need_meta.items():
            done = self.ref_values.get(need, '')
            if need not in live or done and not done.startswith('as stated on '):
                continue
            shop = meta['shop']
            telling = self.g4_telling(shop, meta['kind'], meta['values'])
            said = {w for _, v in telling for w in self.g4_toks(v)}
            title, named = self.title_key(), self.g4_bound(shop.lower())
            listed = []
            for mark, (name, args) in list(self.read_args.items()):
                query = ' '.join(str(v) for v in args.values() if isinstance(v, str)).lower()
                if name == search and re.search(named, query) and said & set(self.g4_toks(query)):
                    listed.extend(i for i, _ in self.records_in(self.read_calls.get(mark)))
            rows = [i for i in dict.fromkeys(listed) if i in self.rows and not self.page_read(i) and i not in self.g4_ruled and self.g4_of_shop(i, shop, title)]
            rows.extend([i for i in self.g4_shop_rows(shop, telling, '', self.seen_order[::-1]) if i not in rows and self.g4_row_score(i, telling, '')])
            if not rows:
                continue
            self.g4_declined = True
            seen = []
            for ident in rows[:2]:
                args = self.g4_args(tool, {target: ident})
                got = None if args is None or self.left() < 3 else self.g4_fetch_rows(tool, args)
                if got is None:
                    break
                seen.append(f'{ident}: ' + self.show(got[0])[:1500])
            if seen:
                pages, values = '\n'.join(seen), ', '.join(v for _, v in telling)
                return (f'[Cairn opened {shop} listings that a search for its link values had listed but that were never opened]\n{pages}\nThe requirement "{need}" may still point at '
                        f'one of these: when a page shows the values the chain gives ({values}), follow that page to the value and buy what fits; end without buying only if nothing fits.')
        return ''

    def g4_link_values(self, link):
        raw = link.get('values')
        entries = list(raw.items()) if isinstance(raw, dict) else [(e.get('property'), e.get('value')) for e in _items(raw) if isinstance(e, dict)]
        pairs = [(str(p or '').strip(), str(v or '').strip()) for p, v in entries]
        return [(p, v) for p, v in pairs if v and v.lower() not in NO_NAME][:6]

    def g4_contradicts(self, ident, prop, value):
        block = _fact_block(self.full.get(ident) or {}) or {}
        said = [(str(k), ' '.join(str(v).split())) for k, v in block.items() if str(v).strip() and _same_prop(str(k), prop)]
        if not (said and prop.strip() and value.strip()):
            return None
        named, whole = set(self.g4_toks(prop)), self.g4_wordset(value)
        want, restates = whole - named or whole, not whole - named
        options = self.g4_options(prop)
        flat, digits = ' '.join(value.lower().split()), bool(re.search('\\d', value))
        for key, text in said:
            if len(text.split()) > G4_RULE_WORDS:
                return None
            word = text.lower().strip()
            if restates and re.fullmatch('(?:yes|true|y|1)', word):
                return None
            if restates and re.fullmatch('(?:no|false|n|0|none)', word):
                return key, text
            if not digits and not re.search('\\d', text):
                if not any(flat == o or re.search(f'(?<![a-z0-9]){re.escape(flat)}(?![a-z0-9])', o) for o in options) or want & self.g4_wordset(text):
                    return None
                continue
            if not digits or not re.search('\\d', text):
                return None
            if {float(f) for f in re.findall('\\d+(?:\\.\\d+)?', value)} & {float(f) for f in re.findall('\\d+(?:\\.\\d+)?', text)}:
                return None
            if not set(re.findall('[a-z]+', value.lower())) - named & set(re.findall('[a-z]+', text.lower())):
                return None
        return said[0]

    def g4_states(self, ident, prop):
        record = self.g4_record(ident)
        if any(_same_prop(str(k), prop) for k in _fact_block(record) or {}):
            return True
        return bool(self.g4_wordset(' '.join(self.g4_leaves(record))) & set(self.g4_toks(prop)))

    @_soft(None)
    def g4_code_ids(self, links, ids):
        title = self.title_key()
        if not (G4_ON and title):
            return
        for k, ident in enumerate(ids):
            if not ident or ident in self.rows or not 2 < len(ident) < 31 or not re.search('\\d', ident):
                continue
            rx = self.g4_bound(ident.lower())
            hits = [i for i, row in self.rows.items() if re.search(rx, str(row.get(title) or '').lower())]
            if len(hits) != 1:
                continue
            ids[k] = hits[0]
            if k < len(links):
                links[k]['id'] = hits[0]

    @_soft(False)
    def g4_rank_short(self, need, links, ids, chain, lost, gaps):
        if not (isinstance(chain, dict) and f"{chain.get('value') or ''}".strip()) or self.g4_rank_tries.get(need, 0) > 1:
            return False
        if not ids or not all(ids) or not all(map(self.page_read, ids)):
            return False
        prop = need.partition(':')[0].strip()
        count, clause = 0, ''
        for _, clause in self.g4_tails(prop, '[.!?](?=\\s|$)')[1]:
            count = self.g4_rank_count(clause)
            if count:
                break
        said = self.g4_wordset(need)
        ranked = [k for k, l in enumerate(links) if any(re.match(G4_RANK_VALUE, v.lower()) for _, v in self.g4_link_values(l))]
        at = ranked[0] if ranked else 0
        if count < 2:
            later = [(k, t) for k in range(1, len(ids)) for t in self.g4_pointer_texts(ids[k - 1], prop) if self.g4_rank_count(t.lower()) >= 2]
            if not later:
                return False
            at, clause = later[0]
            count, said = self.g4_rank_count(clause.lower()), self.g4_wordset(clause)
        link = links[at]
        values = [(p, v) for p, v in self.g4_link_values(link) if set(self.g4_toks(v)) <= said and not re.match(G4_RANK_VALUE, v.lower())]
        pointed = self.g4_pointer(clause) if at else None
        if pointed and not values:
            store = set()
            for record in self.full.values():
                for v in (_fact_block(record) or {}).values():
                    store.update(self.g4_toks(v))
            values = [(p, v) for p, v in pointed['values'] if self.g4_toks(v) and store.issuperset(self.g4_toks(v))][:3]
        shop = f"{link.get('shop') or ''}".strip() or (pointed or {}).get('shop') or next(iter(self.g4_names(ids[at])), '')
        if not (shop and values):
            return False
        title = self.title_key()
        read = [i for i in self.seen_order if self.page_read(i) and self.g4_of_shop(i, shop, title) and self.g4_shows(i, values, '')]
        if count <= len(read):
            return False
        self.g4_rank_tries[need] = 1 + self.g4_rank_tries.get(need, 0)
        shown, opened = ', '.join(v for _, v in values), ', '.join(read[:4])
        about = (f'the other listings of {shop} the requirement compares, out of the {count} that show {shown} ({len(read)} read so far: '
                 f'{opened}{self.g4_rank_measures(clause, read)}); read them all, then pick by the rank the request gives')
        words = ' '.join([shop, *[v for _, v in values][:3]])
        meta = dict(shop=shop, kind=f"{link.get('kind') or ''}".strip(), values=values, count=count)
        self.g4_lose(need, about, words, lost, gaps, meta)
        self.g4_d6('#165', 'rank_short', need=need[:80], count=count, read=read[:4])
        return True

    def g4_rank_count(self, text):
        said = re.search(G4_RANK_COUNT, text)
        word = said.group('n') if said else ''
        return int(word if word.isdigit() else G4_NUMBERS.get(word, 0))

    def g4_rank_measures(self, clause, read):
        hit = re.search(G4_RANK_MEASURE, clause)
        words = set(self.g4_toks(hit.group('m'))) if hit else set()
        score = lambda kv: len(words & set(self.g4_toks(str(kv[0]))))
        out = []
        for ident in read if words else ():
            best = max((_fact_block(self.full.get(ident) or {}) or {}).items(), key=score, default=None)
            if best and score(best):
                out.append(f'{ident} {best[0]}={best[1]}')
        return '; ' + ', '.join(out) if out else ''

    @_soft(None)
    def g4_gap_values(self, need, links, ids):
        meta = self.g4_gap_now
        at = next((k for k, i in enumerate(ids) if not i), len(ids))
        if not meta or len(meta.get('values') or []) >= 2 or not at:
            return
        prev = ids[at - 1]
        if not prev or not self.page_read(prev):
            return
        texts = self.g4_pointer_texts(prev, need.partition(':')[0].strip())
        said = self.g4_pointer(texts[0]) if texts else None
        if not said or said['shop'].lower() != str(meta.get('shop') or '').lower():
            return
        have = {' '.join(self.g4_toks(v)) for _, v in meta['values']}
        extra = [(p, v) for p, v in said['values'] if len(v) <= G4_VALUE_CHARS and ' '.join(self.g4_toks(v)) not in have]
        if extra:
            meta['values'] = [*meta['values'], *extra][:6]

    @_soft(None)
    def g4_keep_chain(self, need, links, ids, chain):
        found = [i for i in ids if i]
        kept = self.g4_kept_chain.get(need)
        framed = isinstance(chain, dict)
        if kept and found:
            old = kept['found']
            settled = framed and chain.get('done') is True and str(chain.get('value') or '').strip()
            if len(found) < len(old) and (found == old[:len(found)] or not settled) and found[0] == old[0] and not any(i in self.g4_ruled for i in old):
                links[:] = [dict(l) for l in kept['links']]
                ids[:] = list(kept['ids'])
                if framed:
                    chain['done'], chain['value'] = kept['done'], kept['value']
                return
        if found and all(self.page_read(i) for i in found) and (not kept or len(found) >= len(kept['found'])):
            self.g4_kept_chain[need] = {'links': [dict(l) for l in links], 'ids': list(ids), 'found': found,
                                        'done': chain.get('done') if framed else False, 'value': chain.get('value') if framed else ''}

    @_soft('')
    def g4_ref_hunt(self):
        plan = self.value_template() if self.brief.get('pick') == 'cheapest' and not self.finished else None
        if not plan:
            return ''
        tool, base, field = plan
        lines = []
        start = self.step
        try:
            self.g4_ref_hunt_items(tool, base, field, self.g4_query_cap(tool, field), self.category_key(), lines)
        finally:
            spent, hook = self.step - start, getattr(self, 'g1_open_spend', None)
            if spent > 0 and callable(hook):
                hook(spent)
        if not lines:
            return ''
        return ("\n[Cairn searched for the value a chain gave together with the item's noun and read the cheapest rows of that item's kind; the pick is the cheapest "
                "listing that states that value, under the property's own attribute or, if it has no such attribute, anywhere else on its page] " + '\n'.join(lines))

    def g4_ref_hunt_items(self, tool, base, field, limit, cat_key, lines):
        for number, need in self.refs:
            value = ' '.join(f"{self.ref_values.get(need) or ''}".split())
            low = value.lower()
            if not re.search('[a-z]', low) or low.startswith('as stated on') or len(value.split()) > 3:
                continue
            if self.g4_vals_before.get(need) == value or re.search('[,;/()\\[\\]]', value):
                continue
            if re.search(G4_LOOSE_SKIP, self.g4_text(need).partition(':')[2].lower()) or self.g4_cond(need) or number < 1 or number > len(self.items):
                continue
            keep = 2 * len(self.items) + self.tail() + 2
            if self.rushed() or self.left() - keep < 2:
                break
            item = self.items[number - 1]
            prop = need.partition(':')[0].strip()
            if cat_key and any(self.buyable(i) and self.g4_states_need(i, prop, value) for i, r in self.full.items() if self.owns(item, str(r.get(cat_key) or ''))):
                continue
            noun = self.hunt_words(number)[0] or (item.name.split() or [''])[-1]
            joined = value if not noun or noun.lower() in low.split() else f'{value} {noun}'
            query = joined if len(joined) <= limit else value
            args = self.g4_args(tool, {**base, field: query})
            if args is None:
                continue
            rows, pages = self.g4_hunt_pages(tool, args, keep)
            self.value_rows.update(rows)
            units = 1 if self.brief.get('budget_scope') == 'each' else item.qty
            capped = isinstance(self.budget, (int, float))
            priced = []
            for ident in rows:
                if not self.buyable(ident) or cat_key and not self.owns(item, str((self.rows.get(ident) or {}).get(cat_key) or '')):
                    continue
                price = self.price_of(ident)
                if price is not None and (not capped or (price or 0) * units <= self.budget):
                    priced.append(ident)
            priced.sort(key=lambda i: self.price_of(i) or 0)
            opened = self.fill_facts([i for i in priced if i not in self.full][:G4_REF_OPENS], keep)
            text = f'"{query}" ({pages} page(s)): ' + (', '.join(f'{i} ({self.price_of(i):g})' for i in priced[:8]) or 'no row of that kind')
            if opened:
                text += '\n' + ' | '.join(opened)[:2400]
            lines.append(text)

    def g4_hunt_pages(self, tool, args, keep):
        rows, pages = [], 0
        while not self.finished and self.left() >= keep + 2:
            reply = self.act(tool, args)
            if reply is None:
                break
            seen = reply.get('observation')
            self.observe(tool, seen)
            pages += 1
            rows.extend([i for i, _ in self.records_in(seen) if i not in rows])
            count, shown, param, value = self.paging(tool, seen) or (0, 0, None, None)
            if pages >= G4_REF_PAGES or value is None or count > HUNT_WHOLE or count <= shown * pages or value == args.get(param):
                break
            args = self.g4_args(tool, {**args, param: value})
            if args is None:
                break
        return rows, pages

    def g4_ref_note(self, need):
        tail = self.g4_cut_note(need)
        if need not in self.ref_values:
            return tail
        value = self.ref_values[need]
        last = next((i for i in reversed(self.g4_ids.get(need) or []) if i), '')
        where = f', {last},' if last and self.page_read(last) and not str(value).startswith('as stated on') else ''
        relation = self.g4_text(need).partition(':')[2].lower()
        excluded = re.search(G4_EXCLUDE_LEAD, relation) or re.match('\\s*(?:just\\s+|only\\s+)?(?:anything|something)\\s+(?:other\\s+than|but|except)\\b', relation)
        return f' (the page it leads to{where} gives: {value})' + (f'; so {value} is excluded for this item' if excluded else '') + tail

    @_soft('')
    def g4_paired(self, need):
        if need not in self.ref_values or not self.g4_is_partner(need):
            return ''
        head, _, relation = self.g4_text(need).partition(':')
        prop, value = head.strip(), ' '.join(f'{self.ref_values[need]}'.split())
        if not value or '(' in value or value.startswith('as stated on') or not re.match('\\s*what\\s+goes\\s+with\\b', relation.lower()):
            return ''
        last = next((i for i in reversed(self.g4_ids.get(need) or []) if i), '')
        if not last or not self.page_read(last):
            return ''
        own = self.g4_own_loose(last, prop)
        if not own:
            back = self.g4_table_value(last, prop, value)
            record = self.g4_record(last)
            scalars = [*(_fact_block(record) or {}).values(), *record.values()]
            if back and _words(back) in {_words(str(v)) for v in scalars if isinstance(v, (str, int, float)) and not isinstance(v, bool)}:
                own = back
        if not own or _words(own) == _words(value):
            return ''
        if _words(self.g4_pair_value(need, last) or self.g4_table_value(last, prop, own)) != _words(value):
            return ''
        self.g4_paired_said.add(need)
        return f'{prop}: {value} (this is the paired value already: reference page {last} shows {own}, and the store pairs {own} with {value}; do not pair it again)'

    def g4_own_loose(self, ident, prop):
        own = self.g4_own_value(ident, prop)[0]
        if own:
            return own
        record = self.g4_record(ident)
        words = _words(prop).split()

        def near(a, b):
            if a == b:
                return True
            short = min(len(a), len(b))
            same = next((n for n in range(short) if a[n] != b[n]), short)
            return short >= 5 and same >= short - 3
        said = []
        for k, v in list((_fact_block(record) or {}).items()) + list(record.items()):
            parts = _words(str(k)).split()
            if isinstance(v, (str, int, float)) and not isinstance(v, bool) and str(v).strip() and len(parts) == len(words) and all(near(a, b) for a, b in zip(parts, words)):
                said.append(' '.join(str(v).split()))
        return said[0] if len(set(said)) == 1 else ''

    def g4_cut_note(self, need):
        value = re.sub('[^A-Za-z0-9]+$', '', need.partition(':')[2].strip())
        if not value[-1:].isdigit() or len(re.findall('\\d+(?:\\.\\d+)?', value)) < 2 or not re.search('\\d[^\\sA-Za-z0-9.,;:!?()/\\-]', value[:-1]):
            return ''
        text = ' '.join(self.request.split())
        tails = (text[hit.end():] for hit in re.finditer(re.escape(' '.join(value.split())), text, re.I))
        if any(not re.match('\\.?\\d|[^\\sA-Za-z0-9.,;:!?()/\\-]|\\s*[A-Za-z]', after) for after in tails):
            return f' (the request gives this value cut off after its last number: a listing value that begins with "{value}" and finishes that last number with its mark satisfies it)'
        return ''

    @_soft(None)
    def g4_order_gaps(self, gaps):
        if len(gaps) < 2:
            return
        shop_of = lambda gap: str((self.g4_meta.get(gap) or {}).get('shop') or gap[1]).lower()

        def rank(k):
            meta = self.g4_meta.get(gaps[k])
            need = next((n for n, m in self.g4_need_meta.items() if m is meta), None) if meta else None
            read = sum(1 for i in self.g4_ids.get(need) or [] if i and self.page_read(i)) if need else 0
            return read, self.g4_gap_served.get(shop_of(gaps[k]), 0), k
        gaps[:] = [gaps[k] for k in sorted(range(len(gaps)), key=rank)]
        key = shop_of(gaps[0])
        self.g4_gap_served[key] = self.g4_gap_served.get(key, 0) + 1

    @_soft(False)
    def g4_dead_end(self, need, links, ids, chain, lost, gaps):
        if not ids or not all(ids) or not all(map(self.page_read, ids)):
            return False
        link, ident = links[-1], ids[-1]
        if f"{link.get('find') or ''}".strip() or not isinstance(chain, dict) or f"{chain.get('value') or ''}".strip():
            return False
        prop = need.partition(':')[0].strip()
        known = self.g4_dead.get(ident)
        if known and known[0] == need:
            self.g4_lose(need, known[1], known[2], lost, gaps)
            return True
        if not prop or ident in self.g4_ruled or self.g4_states(ident, prop):
            return False
        values = self.g4_link_values(link)
        shop = f"{link.get('shop') or ''}".strip() or next(iter(self.g4_names(ident)), '')
        if not (shop and values):
            return False
        self.g4_ruled[ident] = (prop, 'not stated')
        named = f"{link.get('about') or 'the listing the chain names'}"[:160]
        about = f'{named} ({ident} is not it: its page never gives a {prop})'
        words = ' '.join([shop, *[v for _, v in values][:3]]).strip()
        self.g4_lose(need, about, words, lost, gaps, dict(shop=shop, kind=f"{link.get('kind') or ''}".strip(), values=values))
        self.g4_dead[ident] = (need, about, words)
        self.g4_d6('#169', 'dead_end', id=ident, prop=prop, shop=shop, values=values[:3])
        return True

    def g4_options(self, prop):
        records = [*self.full.values(), *self.rows.values()]
        return {' '.join(str(v).lower().split()) for record in records for k, v in (_fact_block(record) or {}).items() if str(v).strip() and _same_prop(str(k), prop)}

    def g4_reject_link(self, need, links, ids, lost, gaps):
        for at, (link, ident) in enumerate(zip(links, ids)):
            if not ident or ident in self.g4_ruled or not self.page_read(ident):
                continue
            values = self.g4_link_values(link)
            source = self.g4_text(need) if at == 0 else ' '.join(self.g4_leaves(self.g4_record(ids[at - 1])))
            told = self.g4_wordset(source)
            hit = None
            for prop, value in values:
                bad = self.g4_contradicts(ident, prop, value) if set(self.g4_toks(value)) <= told else None
                if bad:
                    hit = value, bad
                    break
            if hit is None:
                continue
            value, (key, text) = hit
            self.g4_ruled[ident] = (key, text)
            shop = f"{link.get('shop') or ''}".strip() or next(iter(self.g4_names(ident)), '')
            named = f"{link.get('about') or 'the listing the chain names'}"[:160]
            words = ' '.join([shop, *[v for _, v in values][:3]]).strip()
            meta = dict(shop=shop, kind=f"{link.get('kind') or ''}".strip(), values=values) if shop else None
            self.g4_lose(need, f'{named} ({ident} is not it: its {key} is {text})', words, lost, gaps, meta)
            self.g4_d6('#169', 'reject_link', at=at, id=ident, key=key, page=text[:40], link=value[:40])
            return True
        return False

    def g4_late_open(self, name, args, observation):
        if not G4_ON:
            return ''
        return self.g4_late_links(name, args, observation) + self.g4_narrow(name, args, observation)

    @_soft('')
    def g4_late_links(self, name, args, observation):
        if not G4_ON or name != self.roles.get('search') or self.finished or self.left() <= self.tail() + 4 or self.rushed():
            return ''
        live = {need for _, need in self.needs_now()}
        found = [i for i, _ in self.records_in(observation)]
        for need, meta in self.g4_need_meta.items():
            done = self.ref_values.get(need, '')
            if need not in live or done and not done.startswith('as stated on '):
                continue
            shop = meta['shop']
            telling = self.g4_telling(shop, meta['kind'], meta['values'])
            rows = [i for i in self.g4_shop_rows(shop, telling, '', found) if i not in self.g4_late and self.g4_row_score(i, telling, '')]
            if not rows:
                continue
            pair = self.g4_pair_tool()
            take = rows[:1 + bool(pair)]
            self.g4_late.update(take)
            if pair and len(take) == 2:
                tool, head, room = pair[0], '', 3000
                call = self.g4_args(tool, {pair[1]: take})
            else:
                tool, head, room = self.offer_tool(), f'{take[0]}: ', 1500
                target = self.single_target(tool)
                call = (self.g4_args(tool, {target: take[0]}) if tool and target else None) or None
            reply = None if call is None else self.act(tool, call)
            if reply is None:
                continue
            seen = reply.get('observation')
            self.observe(tool, seen)
            text = head + self.show(seen)[:room]
            return f'\n[Cairn opened (one step) the {shop} row(s) from this search that carry a value of the link the requirement "{need[:80]}" still needs]\n{text}'
        return ''

    @_soft('')
    def g4_narrow(self, name, args, observation):
        if name != self.roles.get('search') or self.finished or self.rushed() or self.g4_early:
            return ''
        keep = len(self.items) + self.tail() + G4_NARROW_ROOM
        if keep >= self.left():
            return ''
        live = {need for _, need in self.needs_now()}
        steady = [n for _, n in self.refs if n in live and not self.g4_cond(n)]
        if not any(not self.ref_values.get(n) or str(self.ref_values[n]).startswith('as stated on ') for n in steady):
            return ''
        found = [i for i, _ in self.records_in(observation)]
        page = self.paging(name, observation)
        if not found or max(len(found), page[0] if page else 0) > G4_NARROW_ROWS:
            return ''
        fresh = [i for i in found if i in self.rows and not (i in self.full or i in self.g4_narrowed or i in self.g4_late)]
        take = [i for i in fresh if not self.sold_out(i)][:G4_NARROW_ROWS]
        if not take:
            return ''
        self.g4_narrowed.update(take)
        texts = self.fill_facts(take, keep)
        if not texts:
            return ''
        return '\n[Cairn read the full page of the listing(s) this search matched (a requirement still points at another listing, and a full page can show a value the title leaves out)]\n' + '\n'.join(texts)

    @_soft(None)
    def g4_page_view(self):
        if not G4_ON or self.g4_view_done or self.roles.get('offer'):
            return
        opener, view = self.roles.get('open'), self.offer_tool()
        only = self.g4_spec_only.get(opener) if opener and view and view != opener and self.single_target(view) else None
        if only is not None:
            self.g4_view_done = True
            if only:
                self.roles['offer'] = view

    @_soft(None)
    def g4_note_keys(self, name, seen):
        if not self.single_target(name) or not isinstance(seen, dict) or _failed(seen):
            return
        own = (self.id_key, self.title_key())
        for _, record in self.records_in(seen):
            loose = [k for k, v in record.items() if k not in own and v is not None and not isinstance(v, dict)]
            bare = bool(_fact_block(record)) and not loose
            self.g4_spec_only[name] = self.g4_spec_only.get(name, True) and bare

    def g4_marker(self, ident):
        if not G4_ON:
            return ''
        ruled, told = self.g4_ruled.get(ident), self.g4_told.get(ident)
        if ruled is not None:
            return 'NOT THE LISTING A REQUIREMENT DESCRIBES ({}={}) '.format(*ruled)
        return '' if told is None else f'SHOWS THE SHOP AND VALUES OF A LINK STILL TO FIND ({told}) '

    def g4_unmarked(self, ids):
        return [i for i in ids if i not in self.g4_ruled] if G4_ON else ids

    def g4_shows(self, ident, values, kind):
        record = self.g4_record(ident)
        block = _fact_block(record) or {}
        fields = [v for k, v in record.items() if k != self.id_key and isinstance(v, (str, int, float)) and not isinstance(v, bool)] + list(block.values())
        short = [str(v) for v in fields if len(str(v)) <= G4_SHORT]
        checked = False
        for prop, value in values:
            whole = self.g4_wordset(value)
            want = whole - set(self.g4_toks(prop)) or whole
            if not want:
                continue
            checked = True
            figure = bool(re.search('\\d', value))
            under = [f'{_words(str(k))} {v}' if figure else str(v) for k, v in block.items() if _roots(str(k)) & _roots(prop)] if prop else []
            if not want <= self.g4_wordset(' '.join(under or short)):
                return False
            if figure and prop and not under and not self.g4_figure_near(ident, prop, value, short):
                return False
        if checked:
            return True
        label = ' '.join(str(record.get(k) or '') for k in (self.category_key(), self.title_key()) if k)
        return bool(kind) and bool(_roots(kind) & _roots(label))

    def g4_short_value(self, need, value):
        low = str(value).lower().strip()
        split = '\\s+or\\s+|\\s*/\\s*' + ('|\\s*,\\s*' if re.search('\\bor\\b', low) else '')
        sizes = [sum(1 for w in re.findall("[a-z0-9]+(?:[-'\u2019][a-z0-9]+)*", p) if not re.fullmatch(G4_JOINERS, w)) for p in re.split(split, low) if p.strip()]
        short = sum(sizes) < 4 or len(sizes) > 1 and not re.search(G4_NEGATED, low) and all(0 < n <= 2 for n in sizes)
        if short and len(re.findall('[a-z0-9]+', low)) >= 4:
            self.g4_short_told.add(need)
        return short

    def g4_figure_near(self, ident, prop, value, fields):
        split = lambda text: [G4_NUMBERS.get(t, t) for t in self.g4_toks(re.sub('(\\d)([a-z])', '\\1 \\2', str(text).lower()))]
        said = split(value)
        figures = {t for t in said if re.search('\\d', t)}
        words = {t for t in said if not re.search('\\d', t)} | {t for t in split(prop) if len(t) > 1 and not re.search('\\d', t)}
        if not (figures and words):
            return True
        rows = [split(f) for f in fields]
        for figure in figures:
            spots = [(toks, at) for toks in rows for at, t in enumerate(toks) if t == figure]
            if not any(words & {*toks[max(0, at - 2):at], *toks[at + 1:at + 3]} for toks, at in spots):
                self.g4_far.add((ident, prop))
                return False
        return True

    def g4_row_score(self, ident, values, kind):
        text = self.g4_wordset(' '.join(self.g4_leaves(self.rows.get(ident) or {}, keys=False)))
        wanted = [self.g4_wordset(v) for _, v in values]
        score = sum(1 for w in wanted if w and w <= text)
        if kind and _roots(kind) & {self.g4_sing(w) for w in text}:
            score += 1
        return score

    def g4_shop_rows(self, shop, values, kind, ids):
        title = self.title_key()
        fresh = [i for i in dict.fromkeys(ids) if i in self.rows and i not in self.gone and i not in self.g4_ruled and self.g4_handed.get(i, 0) < 2 and not self.page_read(i)]
        mine = [i for i in fresh if self.g4_of_shop(i, shop, title)]
        mine.sort(key=lambda i: self.g4_row_score(i, values, kind), reverse=True)
        return mine

    def g4_room(self):
        caps = [self.g4_scale(G4_WALK_OPENS, 2), self.left() - self.g4_open_floor()]
        caps.append(10 ** 6 if self.g4_early else self.g4_scale(G4_CALL_OPENS, 4) - self.g4_opens_now)
        caps.append(self.g4_early_room())
        return min(caps)

    def g4_hand(self, rows):
        for ident in rows:
            self.g4_handed[ident] = self.g4_handed.get(ident, 0) + 1
        self.g4_walk_reach = True
        return self.g4_pairs(rows)

    def g4_pair_tool(self):
        tool, many = self.roles.get('compare'), self.compare_target()
        usable = tool and many and not self.roles.get('offer') and self.compare_facts() is True and self.compare_room() >= 2
        return (tool, many) if usable else None

    def g4_pairs(self, rows):
        try:
            return self.g4_pairs_read(rows)
        except Exception as exc:
            return rows

    def g4_pairs_read(self, rows):
        pair = self.g4_pair_tool() if G4_ON and len(rows) >= 2 else None
        if not pair:
            return rows
        tool, many = pair
        meta, done = self.g4_live, []
        for two in (rows[k:k + 2] for k in range(0, len(rows), 2)):
            if len(two) < 2 or self.left() < self.g4_open_floor() or self.g4_early_room() < 1 or self.rushed() or self.finished:
                break
            args = self.g4_args(tool, {many: two})
            got = None if args is None else self.g4_fetch_rows(tool, args)
            if got is None:
                break
            shown = dict(got[1])
            fresh = [i for i in two if i in shown and self.page_read(i)]
            for ident in fresh:
                self.g4_pair_text[ident] = f'{ident}: ' + self.show(shown[ident])[:1500]
            self.g4_opens_now += len(fresh)
            done += fresh
            if meta and not meta.get('ranked') and [i for i in fresh if self.g4_of_shop(i, meta['shop']) and self.g4_shows(i, meta['values'], meta['kind'])]:
                self.g4_live = None
                return done
        return done + [i for i in rows if i not in done and not self.page_read(i)]

    def g4_open_cap(self, seen):
        caps = (self.g4_scale(G4_WALK_OPENS, 2), self.g4_scale(G4_CALL_OPENS, 4) - seen) if G4_ON and self.g4_walk_reach else (3, 6 - seen)
        return max(0, min(*caps, self.g4_early_room() if G4_ON else 6))

    def g4_read_before(self, ident, seen):
        text = self.g4_pair_text.pop(ident, '') if G4_ON else ''
        if text:
            seen.append(text)
            return True
        return False

    def g4_telling(self, shop, kind, values):
        known = {*self.g4_toks(kind), *self.g4_toks(shop)}
        return [(p, v) for p, v in values if not known.issuperset(self.g4_toks(v))] or list(values)

    def g4_queries(self, shop, kind, values, room, words=''):
        piece_rx = '[A-Za-z0-9][A-Za-z0-9.\\-/]*'

        def fit(*parts):
            query = ''
            for part in parts:
                joined = f"{query} {' '.join(re.findall(piece_rx, part))}".strip()
                if len(joined) <= room:
                    query = joined
            return query
        said = [v for _, v in self.g4_telling(shop, kind, values)]
        kinds = re.findall('[A-Za-z0-9]+', kind) or ['']
        whole = ' '.join([shop, *re.findall(piece_rx, kind)]).strip()
        out = [fit(shop, *said), *(fit(shop, v) for v in said[:3]), fit(shop, kinds[-1])]
        if words.lower().startswith(shop.lower()):
            out.append(fit(' '.join(words.split()[:2])))
        out += [fit(shop, kinds[0]), whole if kind.strip() and len(whole) <= room else '', fit(shop)]
        return [q for q in dict.fromkeys(out) if q]

    @_soft('')
    def g4_search_note(self):
        plan = self.value_template()
        if not plan:
            return ''
        limit = self.g4_query_cap(plan[0], plan[2])
        live = {need for _, need in self.needs_now()}
        searches = [e for e in self.trace if isinstance(e, dict) and (e.get('kind'), e.get('act')) == ('d6', 'search')]
        order = [f"{e.get('query') or ''}".lower() for e in searches]
        rank = lambda q: order.index(q) if q in order else len(order)
        notes = []
        for need, meta in self.g4_need_meta.items():
            if need in self.ref_values or need not in live:
                continue
            shop, kind, values = (meta[k] for k in ('shop', 'kind', 'values'))
            prefix = shop.lower()
            sent = sorted([q for q in self.g4_tried if q.startswith(prefix)], key=rank)
            if not sent or any(self.page_read(i) and self.g4_of_shop(i, shop) and self.g4_shows(i, values, kind) for i in self.seen_order):
                continue
            todo = [q for q in self.g4_queries(shop, kind, values, limit) if q.lower() not in self.g4_tried and len(q.split()) > 1]
            marks = set(re.findall('[a-z0-9]+', kind.lower()))
            kinded = [q for q in todo if not marks.isdisjoint(re.findall('[a-z0-9]+', q.lower()))]
            nxt = [max(kinded, key=len)] if kinded else todo[:1]
            line = f"{shop}'s link: Cairn has already searched " + ', '.join(f'"{q}"' for q in sent[:4]) + ' (none of its rows there is the one)'
            if nxt:
                line += '; next, search ' + ' or '.join(f'"{q}"' for q in nxt)
            notes.append(line)
        return ' ' + '. '.join(notes[:2]) + '.' if notes else ''

    @_soft(None)
    def g4_walk(self, about, words):
        meta = G4_ON and self.g4_meta.get((about, words))
        if not meta:
            return [] if G4_ON and self.g4_early_room() < 2 else None
        shop, kind, values = (meta[k] for k in ('shop', 'kind', 'values'))
        if self.rushed() or self.clock() > HUNT_BY:
            return None
        spoken = sorted({' '.join(v.lower().split()) for _, v in values})
        state = self.g4_links.setdefault((shop.lower(), tuple(spoken)), {})
        if state.get('searched'):
            meta['searched'] = True
        title = self.title_key()
        owners = ' '.join(n for n, m in self.g4_need_meta.items() if m is meta)
        ranked = meta['ranked'] = re.search(G4_RANKED, f'{about} {owners}'.lower()) is not None

        def fits(ident):
            return ident not in self.g4_ruled and self.g4_of_shop(ident, shop, title) and self.g4_shows(ident, values, kind)
        read = [i for i in self.seen_order if self.page_read(i)]
        if ranked:
            if len([i for i in read if fits(i)]) >= max(2, int(meta.get('count') or 0)):
                return []
        else:
            passed = {i for need, ids in self.g4_ids.items() if self.g4_need_meta.get(need) is meta for i in ids}
            ident = next((i for i in read[::-1] if i not in passed and i not in self.g4_told and fits(i)), None)
            if ident is not None:
                self.g4_told[ident] = '; '.join([shop, *(f'{p}={v}' if p else v for p, v in values)])[:120]
                self.g4_opens_now += 1
                self.g4_d6('#165', 'known', shop=shop, id=ident)
                self.trace.append(dict(kind='link_known', id=ident))
                return []
        room = self.g4_room()
        rows = self.g4_shop_rows(shop, values, kind, self.g4_found + self.seen_order[::-1]) if room > 0 else []
        telling = self.g4_telling(shop, kind, values)
        if rows and (meta.get('searched') or len(telling) <= self.g4_row_score(rows[0], telling, '')):
            return self.g4_handover(meta, rows, room)
        if not rows and state.get('more'):
            got = self.g4_page_on(meta, state, shop, values, kind)
            if got is not None:
                return got
        return self.g4_scan_rows(meta, state, words, title)

    def g4_scan_rows(self, meta, state, words, title):
        plan = self.value_template()
        if not plan:
            return None
        tool, base, field = plan
        shop, kind, values = (meta[k] for k in ('shop', 'kind', 'values'))
        telling = self.g4_telling(shop, kind, values)
        whole = len(values) + bool(kind)
        looks, walks = self.g4_scale(G4_LOOK_SEARCHES, 2), self.g4_scale(G4_WALK_SEARCHES, 4)
        sent = 0
        for query in self.g4_queries(shop, kind, values, self.g4_query_cap(tool, field), words):
            low = query.lower()
            if low in self.g4_tried:
                continue
            if sent >= looks or self.g4_searches >= walks or self.left() <= self.g4_floor() or self.rushed() or self.finished or self.g4_early_room() < 2:
                break
            args = self.g4_args(tool, {**base, field: query})
            if args is None:
                break
            self.g4_tried.add(low)
            self.g4_searches += 1
            sent += 1
            meta['searched'] = state['searched'] = True
            got = self.g4_fetch_rows(tool, args)
            if got is None:
                break
            observation = got[0]
            found = self.g4_found = [i for i, _ in got[1]]
            mine = self.g4_shop_rows(shop, values, kind, found)
            listed = any(self.g4_of_shop(i, shop, title) for i in found if i in self.rows)
            pages = 0
            while pages < G4_WALK_PAGES and (mine or listed):
                if self.g4_floor() + 2 >= self.left() or self.g4_early_room() < 3 or self.finished:
                    break
                if any(self.g4_row_score(i, values, kind) >= whole for i in mine) or self.g4_defer(state, mine, pages, tool, args, observation):
                    break
                call = self.g4_turn_page(tool, args, observation, pages)
                got = None if call is None else self.g4_fetch_rows(tool, call)
                if got is None:
                    break
                args, pages, observation = call, pages + 1, got[0]
                found += [i for i, _ in got[1]]
                self.g4_found = found
                mine = self.g4_shop_rows(shop, values, kind, found)
            if len(mine) > 2 and not set(self.g4_toks(query)) - set(self.g4_toks(shop)) and not any(self.g4_row_score(i, telling, '') for i in mine):
                mine = mine[:1]
            self.g4_d6('#165', 'search', query=query[:80], rows=mine[:4], pages=pages)
            if mine:
                return self.g4_handover(meta, mine)
        return self.g4_rows_after(meta, shop, kind, values, title)

    def g4_fetch_rows(self, tool, args):
        reply = self.act(tool, args)
        if reply is None or self.finished:
            return None
        seen = reply.get('observation')
        self.observe(tool, seen)
        return seen, self.records_in(seen)

    def g4_turn_page(self, tool, args, observation, pages):
        count, shown, param, value = self.paging(tool, observation) or (0, 0, None, None)
        if value is None or count <= shown * (pages + 1) or value == args.get(param):
            return None
        return self.g4_args(tool, {**args, param: value})

    def g4_handover(self, meta, rows, room=None):
        room = self.g4_room() if room is None else room
        if room <= 0:
            return []
        self.g4_live = meta
        return self.g4_hand(rows[:room])

    def g4_defer(self, state, mine, pages, tool, args, observation):
        if pages or not mine or self.max_steps >= G4_FULL_STEPS:
            return False
        state['more'] = {'tool': tool, 'args': dict(args), 'obs': observation, 'pages': 0}
        return True

    def g4_page_on(self, meta, state, shop, values, kind):
        held = state.pop('more', None) or {}
        tool, args, observation = held.get('tool'), dict(held.get('args') or {}), held.get('obs')
        pages = int(held.get('pages') or 0)
        while tool and pages < G4_WALK_PAGES:
            if self.g4_floor() + 2 >= self.left() or self.g4_early_room() < 3 or self.finished or self.rushed():
                return None
            call = self.g4_turn_page(tool, args, observation, pages)
            got = None if call is None else self.g4_fetch_rows(tool, call)
            if got is None:
                return None
            args, pages, observation = call, pages + 1, got[0]
            self.g4_found = [i for i, _ in got[1]]
            mine = self.g4_shop_rows(shop, values, kind, self.g4_found)
            if mine:
                return self.g4_handover(meta, mine)
        return None

    def g4_rows_after(self, meta, shop, kind, values, title):
        room = self.g4_room() if meta.get('searched') else 0
        rows = self.g4_shop_rows(shop, values, kind, self.seen_order[::-1]) if room > 0 else []
        if not rows:
            return []
        telling = self.g4_telling(shop, kind, values)
        scored = any(self.g4_row_score(i, telling, '') for i in rows)
        return self.g4_handover(meta, rows, room if scored else 1)

    @_soft(False)
    def g4_stop(self, ident):
        self.g4_opens_now += 1
        meta = self.g4_live if G4_ON else None
        if not (meta and not meta.get('ranked') and self.g4_of_shop(ident, meta['shop']) and self.g4_shows(ident, meta['values'], meta['kind'])):
            return False
        self.g4_live = None
        if self.g4_early and not self.g4_extra_round and self.trail_room and self.trails >= self.trail_room:
            self.g4_extra_round = True
            self.trail_room += 1
        return True

    def g4_scale(self, full, low):
        steps = self.max_steps if isinstance(self.max_steps, int) and self.max_steps > 0 else G4_FULL_STEPS
        return max(low, min(full, -(-full * steps // G4_FULL_STEPS)))

    def g4_floor(self):
        if not G4_ON:
            return G4_ROOM
        floor = self.g4_scale(G4_ROOM, G4_ROOM_MIN)
        return min(floor, self.g4_checkout_keep + 1) if self.g4_checkout else floor

    def g4_open_floor(self):
        floor = self.g4_scale(G4_OPEN_ROOM, G4_OPEN_ROOM_MIN)
        return min(floor, self.g4_checkout_keep) if self.g4_checkout else floor

    def g4_tail(self):
        return self.g4_checkout_keep if G4_ON and self.g4_checkout else 4

    @_soft(None)
    def g4_chain_first(self):
        if not self.g4_open_chain():
            return None
        keep = G4_CHECKOUT_ROOM + len(self.cart_ids())
        if self.left() - 2 < keep:
            return None
        self.g4_checkout_keep = keep
        try:
            return self.g4_checkout_trail()
        finally:
            self.g4_checkout_keep = G4_CHECKOUT_ROOM

    def g4_open_chain(self):
        live = {need for _, need in self.needs_now()}
        return any((need in live and need not in self.ref_values for _, need in self.refs))

    @_soft(('', False))
    def g4_checkout_after(self, first):
        if first is not None and not self.g4_open_chain():
            return first
        return self.g4_checkout_trail()

    @_soft(('', False))
    def g4_checkout_trail(self):
        self.g4_checkout = True
        try:
            return self.trail()
        finally:
            self.g4_checkout = False

    @_soft(G4_EARLY_TRAILS)
    def g4_early_begin(self):
        keep = G4_KEEP_BASE + G4_KEEP_PER_ITEM * max(1, len(self.items))
        if self.max_steps >= G4_FULL_STEPS:
            keep = max(keep, -(-self.max_steps * int(G4_KEEP_SHARE * 100) // 100))
        self.g4_early, self.g4_early_from = True, self.step
        self.g4_g1_mark = self.step
        self.g4_vals_before = dict(self.ref_values)
        self.g4_early_stop = self.step + max(0, self.left() - keep)
        self.g4_round_mark, self.g4_extra_round, self.g4_late_walk_on = -1, False, False
        return G4_EARLY_TRAILS

    @_soft(None)
    def g4_early_end(self):
        if not self.g4_early:
            return
        self.g4_g1_sync()
        self.g4_early = False

    def g4_g1_room(self):
        hook = getattr(self, 'g1_open_room', None)
        if not callable(hook):
            return None
        got = hook()
        return got if isinstance(got, int) and not isinstance(got, bool) else None

    def g4_g1_sync(self):
        spent, self.g4_g1_mark = self.step - self.g4_g1_mark, self.step
        hook = getattr(self, 'g1_open_spend', None)
        if spent > 0 and callable(hook):
            hook(spent)

    @_soft(10 ** 6)
    def g4_early_room(self):
        if not (G4_ON and self.g4_early):
            return 10 ** 6
        self.g4_g1_sync()
        room = self.g4_early_stop - self.step
        g1 = self.g4_g1_room() if G4_USE_G1_ROOM and self.max_steps < G4_FULL_STEPS else None
        return room if g1 is None else min(room, g1)

    def g4_round_cap(self):
        return (self.trail_room or 6) if self.g4_early else (6 if self.left() > 15 else 4)

    @_soft(True)
    def g4_go_time(self):
        now = self.clock()
        if self.g4_call_first:
            self.g4_call_first = False
            if self.g4_call_key == self.g4_last_key and not self.g4_early:
                return False
            self.g4_last_key = self.g4_call_key
        elif self.g4_round_t:
            self.g4_round_s = now - self.g4_round_t
            if self.g4_early:
                if now + self.g4_round_s > G4_EARLY_BY and not self.g4_late_walk():
                    return False
            elif self.model_room() < self.g4_round_s + G4_TRAIL_KEEP_S:
                return False
        self.g4_round_t = now
        return True

    @_soft(False)
    def g4_late_walk(self):
        cap = min(self.g4_round_cap(), self.trail_room or G4_EARLY_TRAILS)
        if self.trails * 2 >= cap and not self.g4_late_walk_on:
            return False
        live = {need for _, need in self.needs_now()}
        holding = {i for i in self.cart_ids() if (self.held_units(i) or 0) > 0}
        held = {n for n in range(1, len(self.items) + 1) if holding & set(self.item_ids(n))}
        blocked = any(need in live and need not in self.ref_values and n not in held for n, need in self.refs)
        spare = self.model_room() - self.g4_round_s * max(1, cap - self.trails)
        if not blocked or spare < (TASK_SECONDS - TIME_MARGIN - G4_EARLY_BY) / 2:
            return False
        self.g4_late_walk_on = True
        return True

    @_soft(True)
    def g4_go(self):
        if not G4_ON:
            return True
        if not self.g4_go_time():
            return False
        if self.g4_early and self.g4_early_room() <= 0:
            if self.step == self.g4_round_mark:
                return False
            self.g4_round_mark = self.step
        return True


G5_ON = True
G5_GHOST_WORDS = 3
G5_GHOST_READ = 3
G5_SWAP_ROOM = 6
G5_SWAP_KEEP = 5
G5_SWAP_PAGES = 2
G5_SWAP_SINGLE = 2
G5_TWIN_KEEP = 4
G5_TWIN_LOOKS = 2
G5_TWIN_WORDS = 6
G5_CAP_SHARE = 0.1
G5_CAP_KEEP = 10
G5_CAP_RESENDS = 2
G5_PAGE_ARG = True
G5_CART_DROPS = 2
G5_NOT_PAGE = '(?:^|_)(?:limit|count|size|qty|quantity|amount|min|minimum|per)(?:_|$)'


class _G5Notices:

    def _g5_init(self):
        for name in 'g5_ghosts g5_paid g5_wrapped g5_cap_known'.split():
            setattr(self, name, {})
        for name in 'g5_ghost_said g5_note_needs g5_twin_done g5_swap_read g5_sold_notes g5_cap_free g5_cap_tried'.split():
            setattr(self, name, set())
        for name in 'g5_last_good g5_fresh g5_cart_before g5_read_calls'.split():
            setattr(self, name, [])
        self.g5_price_note = self.g5_shape_tried = self.g5_in_swap = False
        self.g5_twin_looks = self.g5_cart_drops = self.g5_cap_resends = 0
        self.g5_swap_note = self.g5_cap_said = ''

    @staticmethod
    def g5_cut(value, limit):
        head = value[:max(0, limit)]
        if limit <= 0 or len(value) <= limit:
            return head
        if value[limit].isspace() or head[-1:].isspace():
            return head.rstrip() or head
        cut = head.rsplit(None, 1)[0].rstrip() if re.search('\\s', head.strip()) else ''
        return cut or head

    @staticmethod
    def g5_roots(text):
        return _roots(re.sub('[^A-Za-z0-9]+', ' ', str(text or '')))

    def g5_record_roots(self, record):
        parts, stack = [], [(False, record, 0)]
        while stack:
            is_key, node, depth = stack.pop()
            if is_key:
                parts.append(node)
            elif depth > 4:
                continue
            elif isinstance(node, dict):
                for key, value in reversed(list(node.items())):
                    stack += [(False, value, depth + 1), (True, str(key), depth)]
            elif isinstance(node, list):
                stack.extend((False, value, depth + 1) for value in reversed(node))
            elif isinstance(node, (str, int, float)) and not isinstance(node, bool):
                parts.append(str(node))
        return self.g5_roots(' '.join(parts))

    @_soft(None)
    def g5_unwrap(self, name, observation):
        if not G5_ON or not isinstance(observation, dict) or self.ident(observation):
            return None
        rows_in = lambda node: isinstance(node, dict) and any(isinstance(v, list) and len(v) >= 2 and all(isinstance(r, dict) for r in v) for v in node.values())
        if rows_in(observation):
            return None
        inner = [v for v in observation.values() if rows_in(v)]
        if len(inner) != 1:
            return None
        self.g5_wrapped[name] = self.g5_wrapped.get(name, 0) + 1
        return inner[0]

    @_soft(None)
    def g5_learn_price(self, name, observation, ending):
        if not G5_ON or ending or self.price_key or self.g5_shape_tried or name in self.shapes or self.rushed():
            return
        if any(tool == name for job, tool in self.roles.items() if job != 'search'):
            return
        inner = self.g5_unwrap(name, observation) or observation
        if not isinstance(inner, dict) or not any(isinstance(v, list) and len(v) >= 2 and all(isinstance(r, dict) for r in v) for v in inner.values()):
            return
        if len(self.records_in(inner)) >= 2:
            self.g5_shape_tried = True
            self.read_shape(name, inner)

    @_soft(False)
    def g5_ghost(self, number, need):
        if not G5_ON:
            return False
        item = self.items[number - 1]
        if need in item.musts or need in self.g5_note_needs or need not in item.told:
            return False
        key = (number, need, len(self.rows), len(self.full), len(self.read_calls))
        if key not in self.g5_ghosts:
            if self.g5_ghosts.setdefault(key, bool(self.g5_ghost_check(number, need))):
                self.g5_ghost_said.add(need)
        return self.g5_ghosts[key]

    @_soft(False)
    def g5_ghost_check(self, number, need):
        linked = {m for _, m in self.refs} | {str(x) for x in _items(self.brief.get('lookups'))}
        if need in linked:
            return False
        prop, _, value = need.partition(':')
        value = value.strip()
        low = value.lower()
        if not prop.strip() or re.search(CHEAP_LIMIT, low) or re.search(OPEN_NOT, value, re.I) or not 0 < len(re.findall('[a-z0-9]+', low)) <= G5_GHOST_WORDS:
            return False
        wanted = self.g5_roots(value)
        if not wanted or self.records_of_item(number) < G5_GHOST_READ:
            return False
        item = self.items[number - 1]
        cat_key = self.category_key()
        labels = [str(row.get(cat_key) or '') for row in self.rows.values()] if cat_key else []
        own = set().union(self.g5_roots(item.name), self.g5_roots(item.shelf or ''), *(self.g5_roots(t) for t in labels if t and self.owns(item, t)))
        tools = {self.roles.get('search'), (self.value_template() or ('',))[0]} - {None, ''}
        worked = empty = False
        for mark, (name, args) in [*self.read_args.items()]:
            if name not in tools:
                continue
            if self.records_in(self.read_calls.get(mark)):
                worked = True
                continue
            spec = (self.schemas.get(name) or {}).get('properties') or {}
            words = [v for k, v in args.items() if isinstance(v, str) and 'enum' not in (spec.get(k) or {})]
            said = self.g5_roots(' '.join(words))
            empty = empty or bool(said) and wanted <= said and said - wanted <= own
        if not (worked and empty):
            return False
        records = [*self.rows.values(), *self.full.values()]
        return all(not wanted <= self.g5_roots(' '.join(_strings(r))) for r in records)

    @_soft('')
    def g5_ghost_tail(self, number, item):
        ghosts = [m for m in item.told if m not in item.dropped and self.g5_ghost(number, m)]
        return '; the shopper said it, yet no listing in this store carries it (searching for it alone found nothing), so it excludes no listing and only breaks ties: ' + '; '.join(ghosts) if ghosts else ''

    @_soft(None)
    def g5_note_seen(self, got, lines=None):
        if not isinstance(got, dict):
            return
        if got.get('sold_out') is True or _items(got.get('gone')):
            self.g5_sold_notes.update(x for x in lines or () if isinstance(x, str))
        needs = (str(e.get('need') or '').strip() for e in _items(got.get('add')) if isinstance(e, dict))
        self.g5_note_needs.update(n for n in needs if n)
        if got.get('price_moved') is True:
            self.g5_price_note = True

    @_soft('')
    def g5_cut_note(self, name, raw, args):
        sent = raw if isinstance(raw, dict) else (_json_obj(raw) if isinstance(raw, str) else None) or {}
        props = (self.schemas.get(name) or {}).get('properties') or {}
        notes = []
        for key, value in sent.items():
            spec, got = props.get(key), args.get(key)
            limit = spec.get('maxLength') if isinstance(spec, dict) else None
            if not (isinstance(value, str) and isinstance(got, str) and isinstance(limit, int)):
                continue
            if len(value) > limit and got != value and value.startswith(got):
                notes.append(f'{key} is capped at {limit} characters here, so the store received {got!r} (cut off: {value[len(got):].strip()!r})')
        return '\n[Cairn] ' + '; '.join(notes[:2]) + '. Lead with the words that identify the listing.' if notes else ''

    @_soft('')
    def g5_cart_drop(self, name, args, observation):
        if not G5_ON or name != self.roles.get('cart') or not self.g5_cart_before or len(self.items) < 2 or self.g5_cart_drops >= G5_CART_DROPS:
            return ''
        if not isinstance(observation, (dict, list)) or _failed(observation):
            return ''
        named = {v for v in _strings(args) if v in self.rows}
        listed = lambda i: _in_rows(observation, i)
        if not named or not any(isinstance(v, list) for v in args.values()) or not all(map(listed, named)):
            return ''
        lost = [i for i in self.g5_cart_before if i not in named and not listed(i) and not self.sold_out(i)]
        cat_key = self.category_key()
        if not (lost and cat_key):
            return ''
        owner = lambda i: self.owner_of(str((self.rows.get(i) or {}).get(cat_key) or ''))
        mine = {owner(i) for i in named} | {0}
        other = [i for i in lost if owner(i) not in mine]
        if not other:
            return ''
        self.g5_cart_drops += 1
        now = ', '.join(i for i in self.rows if listed(i)) or 'nothing else'
        return f"\n[Cairn] This cart tool replaces the whole cart on each call: {', '.join(other)} were missing from the call above, so the store removed them (the cart now holds {now}). To keep a line, include every line you want in the same call."

    @_soft(None)
    def g5_ask_notes(self, tool, answer):
        if not G5_ON or not isinstance(answer, dict) or self.ident(answer):
            return
        values = list(answer.values())
        if not all(isinstance(v, (str, list)) for v in values) or not any(isinstance(v, str) and v.strip() for v in values):
            return
        lines = [t for v in values if isinstance(v, list) for t in v if isinstance(t, str) and len(t.split()) >= 5 and t not in self.heard]
        meaning = self.take_note(lines) if lines else ''
        if meaning:
            self.queued.append(f'(seen on {tool}) {meaning}')

    def g5_cap_arg(self, name, args):
        if any(tool == name for job, tool in self.roles.items() if job != 'search'):
            return None
        props = (self.schemas.get(name) or {}).get('properties') or {}
        paging = {self.page_args.get(name), (self.shapes.get(name) or {}).get('next_arg')}
        found = []
        for key, value in args.items():
            spec = props.get(key)
            if not isinstance(spec, dict) or 'enum' in spec or not {'integer', 'number'} & set(_kinds(spec)):
                continue
            if isinstance(value, bool) or not isinstance(value, (int, float)) or key in paging:
                continue
            if not re.search(CAP_NOT, key, re.I) and not re.search(CAP_LOW, _snake(key), re.I):
                found.append((key, value))
        return found[0] if len(found) == 1 else None

    def g5_cap_mode(self, name, args):
        props = (self.schemas.get(name) or {}).get('properties') or {}
        enums = {k for k, spec in props.items() if isinstance(spec, dict) and isinstance(spec.get('enum'), list)}
        return (name, *sorted((k, v) for k, v in args.items() if k in enums and isinstance(v, (str, int, float))))

    def g5_cap_priced(self, name, key, value, args=None):
        props = (self.schemas.get(name) or {}).get('properties') or {}
        about = (props.get(key) or {}).get('description') or ''
        if re.search(CAP_PRICED, f'{_snake(key)} {about}', re.I):
            return True
        cat_key = self.category_key()
        texts = [v for v in (args or {}).values() if isinstance(v, str) and v.strip()] if cat_key else []
        owners = [n for n in map(self.owner_of, texts) if n]
        if owners:
            pool = [i for i, r in self.rows.items() if self.owner_of(str(r.get(cat_key) or '')) == owners[0]]
        else:
            pool = list(self.rows)
        prices = [p for p in map(self.price_of, pool) if p is not None and p > 0]
        return bool(prices) and min(prices) <= value

    def g5_cap_floor(self):
        budget = self.g5_budget()
        if budget is None:
            prices = [p for p in map(self.price_of, self.rows) if p is not None and p > 0]
            return 0.5 * min(prices) if prices else None
        share = 1 if self.brief.get('budget_scope') == 'each' else max(1, len(self.items))
        return G5_CAP_SHARE * budget / share

    def g5_budget(self):
        budget = self.budget
        return budget if isinstance(budget, (int, float)) and not isinstance(budget, bool) and budget > 0 else None

    def g5_cap_value(self, name, key):
        budget = self.g5_budget()
        if budget is None:
            return None
        kinds = _kinds(((self.schemas.get(name) or {}).get('properties') or {}).get(key) or {})
        return int(-(-budget // 1)) if 'integer' in kinds and 'number' not in kinds else budget

    @_soft(None)
    def g5_cap_fix(self, name, args, ending):
        if ending or not G5_ON:
            return None
        found, floor, mode = self.g5_cap_arg(name, args), self.g5_cap_floor(), self.g5_cap_mode(name, args)
        if not found or floor is None:
            return None
        key, given = found
        if self.g5_cap_known.get(mode) != key or given >= floor or self.g5_cap_priced(name, key, given, args):
            return None
        value = self.g5_cap_value(name, key)
        shown = '(none)' if value is None else _dump(value)
        sent = _dump(given)
        self.g5_cap_said += f"\n[Cairn] Sent {key}={shown} in place of {sent}: in this search the store treats {key} as a price ceiling, so {sent} would hide every listing priced above it."
        return self.g5_cap_call(args, key, value)

    @_soft('')
    def g5_cap_misread(self, name, args, observation, ending):
        said, self.g5_cap_said = self.g5_cap_said, ''
        if ending or self.finished or not G5_ON:
            return said
        found, floor = self.g5_cap_arg(name, args), self.g5_cap_floor()
        if floor is None or not found or not isinstance(observation, (dict, list)) or _failed(observation):
            return said
        key, value = found
        mode = self.g5_cap_mode(name, args)
        slot = mode + (key,)
        listed = self.records_in(observation)
        prices = [p for p in (self.price_of(i) for i, _ in listed) if p is not None]
        if any(p > value for p in prices):
            self.g5_cap_free.add(slot)
            return said
        settled = slot in self.g5_cap_free or slot in self.g5_cap_tried or (listed and not prices)
        if value >= floor or self.g5_cap_priced(name, key, value, args) or settled:
            return said
        room = self.left() - self.tail()
        if self.g5_cap_resends >= G5_CAP_RESENDS or room <= G5_CAP_KEEP or self.rushed():
            return said
        self.g5_cap_tried.add(slot)
        cap = self.g5_cap_value(name, key)
        call = self.g4_args(name, self.g5_cap_call(args, key, cap))
        if call is None:
            return said
        mark = self.call_mark(name, call)
        seen = self.read_calls.get(mark)
        if mark not in self.read_calls:
            reply = self.act(name, call)
            if reply is None:
                return said
            self.g5_cap_resends += 1
            seen = reply.get('observation')
            self.observe(name, seen)
            self.read_cache[name + _dump(call)] = (self.version, self.step, self.show(seen))
        if not self.records_in(seen):
            return said
        self.g5_cap_known[mode] = key
        self.searched = (self.searched + [dict(call)])[-8:]
        sent = '(none)' if cap is None else _dump(cap)
        return said + f"\n[Cairn] In this search the store treats {key} as a price ceiling that drops every listing above it, not as a number of rows, so {key}={_dump(value)} hid the listings. Cairn repeated the search with {key}={sent} (one step):\n" + self.show(seen)

    @staticmethod
    def g5_cap_call(args, key, value):
        call = {k: v for k, v in args.items() if k != key}
        if value is not None:
            call[key] = value
        return call

    @_soft('')
    def g5_show(self, name, observation):
        if not (G5_ON and name in self.page_tools() and isinstance(observation, dict)) or self.ident(observation):
            return ''
        records, notes = [], []
        for value in observation.values():
            if isinstance(value, dict) and self.ident(value, False, 1):
                records.append(value)
            elif isinstance(value, list):
                notes += value
            else:
                notes.append(value)
        if len(records) != 1 or not notes or any(not isinstance(t, str) or not t.strip() for t in notes):
            return ''
        if any(t not in self.sold_lines and t not in self.g5_sold_notes for t in notes):
            return ''
        record = records[0]
        ident = self.ident(record, False, 1) or ''
        if ident in self.gone or ident in self.unavailable:
            return ''
        sold = sorted(self.gone, key=lambda i: -self.gone[i])
        if not sold:
            return ''
        stock = self.stock_key
        value = record.get(stock) if stock else None
        if isinstance(value, str):
            stocked = value.strip() != '' and re.search(STOCK_OUT, value.strip(), re.I) is None
        elif isinstance(value, bool):
            stocked = value
        else:
            stocked = isinstance(value, (int, float)) and value > 0
        note = f"\n[Cairn] The store repeated its earlier sell-out note beside this listing; the note concerns the sold-out line {', '.join(sold[:2])}, not {ident}."
        if stocked:
            note += f" {ident}'s own record lists its stock as available ({stock}: {_dump(value)})."
        return self.show(record) + note

    def g5_twin_agrees(self, line, ident, number):
        a, b = (_fact_block(self.full.get(x) or {}) or {} for x in (line, ident))
        if not (a and b):
            return True
        for owner, need in self.needs_now():
            if owner != number or ':' not in need:
                continue
            prop, _, value = need.partition(':')
            stem = _stem(prop)
            mine, other = (sorted(' '.join(str(v).lower().split()) for k, v in block.items() if _names(stem, _stem(k))) for block in (a, b))
            if not mine or not other or mine == other:
                continue
            if re.search(CHEAP_LIMIT, value.lower()) or not self.g5_literal(ident, prop.strip(), value.strip()):
                return False
        mine_all, other_all = self.g5_attrs(line), self.g5_attrs(ident)
        shared = set(mine_all) & set(other_all)
        return 2 * sum(mine_all[k] != other_all[k] for k in shared) <= len(shared)

    def g5_sold_twins(self, lost: list[str], number: int, label: str) -> list[str]:
        title = self.g5_title_key()
        if not title:
            return []
        flat = lambda row: ' '.join(str((row or {}).get(title) or '').lower().split())
        cart = self.cart_ids()
        found: dict[str, float] = {}
        for line in lost:
            name, paid = flat(self.rows.get(line)), self.price_of(line)
            if not name:
                continue
            for ident, row in self.rows.items():
                if ident in lost or ident in self.gone or ident in cart or ident in found or not self.buyable(ident):
                    continue
                if flat(row) != name or not self.g5_of_kind(ident, number, label):
                    continue
                price = self.price_of(ident)
                dearer = price is None or paid is None or price > paid
                if (dearer and self.brief.get('pick') == 'cheapest') or not self.g5_twin_agrees(line, ident, number):
                    continue
                found[ident] = float('inf') if price is None else price
        return sorted(found, key=lambda i: (found[i], i))

    def g5_swap_pool(self) -> list[str]:
        latest = self.seen_order[::-1]
        if not (self.g5_in_swap and self.g5_fresh):
            return latest
        first = [i for i in self.g5_fresh if i in self.rows]
        return first + [i for i in latest if i not in first]

    @_soft('')
    def g5_swap_said(self) -> str:
        note, self.g5_swap_note = (self.g5_swap_note, '')
        return note

    def g5_lost_kind(self, lost: list[str]) -> tuple[int, str]:
        cat_key = self.category_key()
        lone = int(len(self.items) == 1)
        for ident in lost:
            record = self.rows.get(ident) or self.full.get(ident) or {}
            label = str(record.get(cat_key) or '').strip() if cat_key else ''
            number = (label and self.owner_of(label)) or lone
            if number:
                return (number, label)
        return (0, '')

    def g5_of_kind(self, ident: str, number: int, label: str) -> bool:
        cat_key = self.category_key()
        if not cat_key:
            return True
        mine = str((self.rows.get(ident) or self.full.get(ident) or {}).get(cat_key) or '')
        if label:
            return _words(mine) == _words(label)
        return self.owns(self.items[number - 1], mine)

    def g5_swap_reqs(self, number: int, label: str) -> list[dict[str, Any]]:
        pointers = {m for _, m in self.refs}
        same = [i for i in self.full if self.g5_of_kind(i, number, label)]
        roots, full = self.g5_roots, self.full
        named = lambda prop, i: any(_names(_stem(prop), _stem(k)) for k in (_fact_block(full.get(i) or {}) or {}))
        reqs = []
        for owner, need in self.needs_now():
            if owner != number or need in pointers or self.described(number, need):
                continue
            prop, value = (part.strip() for part in need.partition(':')[::2])
            if prop and value:
                word = bool(roots(value)) and not re.search(CHEAP_LIMIT, value.lower()) and not re.search(OPEN_NOT, value, re.I)
                holders = {i for i in same if named(prop, i)}
                if word or holders:
                    reqs.append(dict(need=need, prop=prop, value=value, word=word, holders=holders))
        return reqs

    def g5_literal(self, ident: str, prop: str, value: str) -> bool:
        record = self.full.get(ident)
        if not record:
            return False
        if any(_same_prop(prop, p) for p, _ in self.overrides(ident)):
            return False
        roots = self.g5_roots
        wanted = roots(value)
        shown = [v for k, v in (_fact_block(record) or {}).items() if _names(_stem(prop), _stem(k))]
        if shown:
            return any(wanted <= roots(v) for v in shown)
        return bool(wanted) and wanted <= roots(' '.join(_strings(record)))

    def g5_tiers(self, ranked: list[str], reqs: list[dict[str, Any]]) -> tuple[set[str], set[str], set[str]]:
        proven: set[str] = set()
        fair: set[str] = set()
        silent: set[str] = set()
        roots, literal = self.g5_roots, self.g5_literal
        for ident in ranked:
            record = self.full.get(ident)
            keys = list(_fact_block(record or {}) or {})
            text = self.g5_record_roots(record or self.rows.get(ident) or {})
            marks = []
            for req in reqs:
                prop, value, word = req['prop'], req['value'], req['word']
                stated = not word or literal(ident, prop, value)
                keyed = not req['holders'] - {ident} or any(_names(_stem(prop), _stem(k)) for k in keys)
                hidden = not keyed and not (roots(prop) <= text or (word and roots(value) <= text))
                marks.append((stated and keyed, hidden))
            if any(hidden for _, hidden in marks):
                silent.add(ident)
            elif all(ok for ok, _ in marks):
                proven.add(ident)
            else:
                fair.add(ident)
        return proven, fair, silent

    def g5_order(self, ranked: list[str], proven: set[str], fair: set[str]) -> list[str]:
        both = [i for i in ranked if i in proven or i in fair]
        if self.brief.get('pick') == 'cheapest':
            return both
        return sorted(both, key=lambda i: i not in proven)

    @_soft(None)
    def g5_swaps(self, lost: list[str], ranked: list[str]) -> list[str] | None:
        number, label = self.g5_lost_kind(lost) if G5_ON else (0, '')
        reqs = self.g5_swap_reqs(number, label) if number else []
        if not reqs:
            return None
        tiers = self.g5_tiers(ranked, reqs)
        good = self.g5_order(ranked, tiers[0], tiers[1])
        if self.g5_in_swap:
            self.g5_last_good = good
            return good or ranked
        words = [r for r in reqs if r['word']]
        literal = self.g5_literal
        unsaid = bool(words) and not any(all(literal(i, r['prop'], r['value']) for r in words) for i in ranked)
        twins = self.g5_sold_twins(lost, number, label)
        unread = [i for i in twins if i not in self.full]
        key = '|'.join(sorted(lost))
        read: dict[str, Any] = {}
        if (unread or unsaid or not good) and key not in self.g5_swap_read:
            self.g5_swap_read.add(key)
            read = self.g5_read_more(lost, number, label, ranked, words if unsaid else [], not good, unread)
        rescan = bool(read.get('opened')) and (unsaid or not good)
        again = self.g5q_rescan(lost) if rescan else []
        self.g5_fresh = []
        picks = self.g5_twins_first(lost, number, label, reqs, (self.g5_last_good or good or again or ranked) if rescan else (good or ranked))
        top = picks[:4]
        same = next((i for i in top if i in twins), None)
        alike = '' if same is None else " {} carries the very title of the sold-out line; its page: {}.".format(same, self.page_text(same, self.full[same]))
        if not read and top == ranked[:4]:
            return picks
        proof = self.evidence([self.full[i] for i in top if i in self.full])
        head = self.g5q_read_note(read, picks) if read else ' Cairn moved to the front the listings whose own records state the requirements.'
        self.g5_swap_note = head + alike + (' ' + proof if proof else '')
        return picks

    def g5q_rescan(self, lost: list[str]) -> list[str]:
        self.g5_in_swap, self.g5_last_good = True, []
        try:
            return self.replacements(lost)
        finally:
            self.g5_in_swap, self.g5_fresh = False, []

    def g5q_read_note(self, read: dict[str, Any], picks: list[str]) -> str:
        shown = self.g5_read_calls[:4]
        calls = '; '.join(name for name, _ in shown)
        text = ' Cairn looked further for listings of that kind on its own ({pages} extra page(s), {searches} search(es) on the required values, {opened} listing(s) opened'.format(**read) + (': ' + calls if calls else '') + ')'
        if picks:
            return text + ' and kept only replacements whose own records state the requirements.'
        return text + '; none of the opened listings seems to fit. Here is what those calls returned, so there is no need to repeat them:' + ''.join(f'\n{name}: {out}' for name, out in shown) + '\n'

    def g5_twins_first(self, lost: list[str], number: int, label: str, reqs: list[dict[str, Any]], picks: list[str]) -> list[str]:
        known = self.full
        twins = [i for i in self.g5_sold_twins(lost, number, label) if i in known]
        tiers = self.g5_tiers(twins, reqs)
        lead = [i for i in twins if i in tiers[0] or i in tiers[1]]
        if not lead:
            return picks
        merged = lead + [i for i in picks if i not in lead]
        if self.brief.get('pick') == 'cheapest':
            price = self.price_of
            merged.sort(key=lambda i: (float('inf') if price(i) is None else price(i), i not in lead))
        return merged

    def g5_read_more(self, lost: list[str], number: int, label: str, ranked: list[str], words: list[dict[str, Any]], silent: bool, first: list[str] | None=None) -> dict[str, Any]:
        spare = lambda: self.left() - self.tail()
        if spare() <= G5_SWAP_ROOM or self.clock() > HUNT_BY or self.rushed() or self.finished or not self.judges():
            return {}
        had = set(self.full)
        self.g5_read_calls = []
        searches, listed = self.g5_value_hunt(number, label, words) if words else (0, [])
        pages = 0
        if silent:
            unseen = [i for i in listed if i not in self.full and self.g5_of_kind(i, number, label)]
            if not unseen:
                pages, more = self.g5_lost_pages(lost)
                listed = listed + more
        wide = self.compare_facts() is True and self.compare_target()
        pool = self.g5_open_pool(number, label, lost, ranked, listed, words) if words or silent else []
        picks = list(dict.fromkeys((first or []) + pool))[:HUNT_FIT_OPENS if wide else G5_SWAP_SINGLE]
        if picks and spare() > G5_SWAP_KEEP and not self.finished:
            self.fill_facts(picks, self.tail() + G5_SWAP_KEEP)
        self.g5_fresh = opened = [i for i in self.full if i not in had]
        return dict(pages=pages, searches=searches, opened=len(opened)) if opened or pages or searches else {}

    def g5q_page(self, tool: str, call: dict[str, Any], label: str, mark: str) -> tuple[Any, bool] | None:
        if mark in self.read_calls:
            return self.read_calls[mark], False
        reply = self.act(tool, call)
        if reply is None:
            return None
        seen = reply.get('observation')
        self.observe(tool, seen)
        shown = self.show(seen)
        self.read_cache[tool + _dump(call)] = (self.version, self.step, shown)
        self.g5_read_calls.append((label, shown))
        return seen, True

    def g5_value_hunt(self, number: int, label: str, words: list[dict[str, Any]]) -> tuple[int, list[str]]:
        plan = self.value_template()
        if not plan:
            return (0, [])
        tool, base, field = plan
        noun = self.hunt_words(number)[0]
        said = ' '.join(r['value'] for r in words)
        schema, kind = self.schemas.get(tool), self.g5_of_kind
        spent, listed = 0, []
        for query in dict.fromkeys([f'{said} {noun}'.strip(), said] if noun else [said]):
            if self.finished or self.rushed() or self.left() - self.tail() < VALUE_KEEP + 3:
                break
            faults: list[str] = []
            args = _shape({**base, field: query}, schema, 'args', faults)
            got = None if faults else self.g5q_page(tool, args, f'{tool} {field}={_dump(query)}', self.call_mark(tool, args))
            if got is None:
                spent += not faults
                break
            spent += got[1]
            ids = [i for i, _ in self.records_in(got[0])]
            listed += ids
            if sum(kind(i, number, label) for i in ids):
                break
        return (spent, listed)

    def g5_next_page(self, tool: str, seen: Any) -> tuple[str, Any] | None:
        inner = self.g5_unwrap(tool, seen) or seen
        if not isinstance(inner, dict):
            return None
        shape = self.read_shape(tool, inner) or {}
        if not shape.get('next') or not isinstance(inner.get(shape.get('rows')), list):
            return None
        value = inner.get(shape['next'])
        if value == '' or isinstance(value, bool) or not isinstance(value, (str, int)):
            return None
        arg = shape.get('next_arg') or self.page_args.get(tool) or (isinstance(value, int) and self.g5_lone_int(tool))
        return (arg, value) if arg else None

    def g5_lone_int(self, name: str) -> str | None:
        props = (self.schemas.get(name) or {}).get('properties') or {}
        ints = [k for k, spec in props.items() if isinstance(spec, dict) and 'integer' in _kinds(spec)]
        if len(ints) != 1:
            return None
        snake = _snake(ints[0])
        return None if any(re.search(m, snake, re.I) for m in (CAP_ARG, CAP_PRICED, G5_NOT_PAGE)) else ints[0]

    @_soft(None)
    def g5_page_arg(self, name: str, observation: Any, shape: dict[str, Any]) -> str | None:
        if not (G5_ON and G5_PAGE_ARG and shape.get('next')) or not isinstance(observation, dict):
            return None
        value = observation.get(shape['next'])
        odd = isinstance(value, (bool, dict, list, float)) or (isinstance(value, str) and not value.strip().isdigit())
        return None if odd else self.page_args.get(name) or self.g5_lone_int(name)

    def g5_lost_pages(self, lost: list[str]) -> tuple[int, list[str]]:
        spent, listed = 0, []
        for mark, (tool, args) in list(self.read_args.items()):
            if self.finished or spent >= G5_SWAP_PAGES:
                break
            seen = self.read_calls.get(mark)
            if all(i not in lost for i, _ in self.records_in(seen)):
                continue
            call, walked, schema = dict(args), {mark}, self.schemas.get(tool)
            while not self.finished and spent < G5_SWAP_PAGES:
                if self.rushed() or self.left() - self.tail() <= G5_SWAP_ROOM:
                    return (spent, listed)
                ahead = self.g5_next_page(tool, seen)
                if not ahead:
                    break
                faults: list[str] = []
                call = _shape({**call, ahead[0]: ahead[1]}, schema, 'args', faults)
                now = '' if faults else self.call_mark(tool, call)
                if faults or now in walked:
                    break
                walked.add(now)
                got = self.g5q_page(tool, call, f'{tool} {ahead[0]}={_dump(ahead[1])}', now)
                if got is None:
                    return (spent + 1, listed)
                seen, fetched = got
                if fetched:
                    spent += 1
                    listed.extend(i for i, _ in self.records_in(seen))
        return (spent, listed)

    def g5_open_pool(self, number: int, label: str, lost: list[str], ranked: list[str], listed: list[str], words: list[dict[str, Any]]) -> list[str]:
        cap, cart, price = self.g6q_cap(), self.cart_ids(), self.price_of
        rows, full, gone = self.rows, self.full, self.gone
        kind, roots = self.g5_of_kind, self.g5_record_roots
        ok = lambda i: (i in rows and i not in full and i not in lost and i not in gone and i not in cart and self.buyable(i)
                        and kind(i, number, label) and (cap is None or price(i) is None or price(i) <= cap))
        wanted = set().union(*(self.g5_roots(r['value']) for r in words))
        cheapest = self.brief.get('pick') == 'cheapest'
        score = lambda i: (-len(wanted & roots(rows.get(i) or {})), (price(i) if cheapest else None) or 0.0)
        named = [i for i in ranked if ok(i)]
        fresh = sorted([i for i in dict.fromkeys(listed) if ok(i) and i not in named], key=score)
        older = sorted([i for i in reversed(self.seen_order) if ok(i) and i not in named and i not in fresh], key=score)
        return list(dict.fromkeys(named + fresh + older))

    @_soft(None)
    def g5_snap(self, ending: bool, name: str = '') -> None:
        carting = bool(name) and name == self.roles.get('cart')
        self.g5_cart_before = self.cart_ids() if carting else []
        if not ending:
            return None
        self.g5_price_note = False
        priced = [(i, self.price_of(i)) for i in self.cart_ids()]
        self.g5_paid = {i: p for i, p in priced if p is not None}
        return None

    def g5_title_key(self) -> str | None:
        found = self.title_key()
        if found:
            return found
        cat_key = self.category_key()
        by_key: dict[str, list[str]] = {}
        for key, value in ((k, v) for row in self.rows.values() for k, v in row.items()):
            if key != cat_key and isinstance(value, str) and len(value) <= TITLE_CHARS:
                by_key.setdefault(key, []).append(value)
        total = len(self.rows)
        kept = [(sum(map(len, vs)) / len(vs), key) for key, vs in by_key.items()
                if 5 * len(vs) >= 4 * total and sum(len(v.split()) for v in vs) >= 2 * len(vs) and len(set(vs)) >= 2]
        return min(kept)[1] if kept else None

    def g5_attrs(self, ident: str) -> dict[str, str]:
        block = _fact_block(self.full.get(ident) or {}) or {}
        return dict((_words(k), ' '.join(str(v).lower().split())) for k, v in block.items())

    def g5_twins(self, line: str, title: str, name: str, now: float) -> list[str]:
        cat_key = self.category_key()
        squash = lambda text: ' '.join(str(text or '').lower().split())
        kind = str((self.rows.get(line) or {}).get(cat_key) or '').strip().lower() if cat_key else ''
        key, mine, cart = squash(name), self.g5_attrs(line), self.cart_ids()
        price = self.price_of
        found: list[tuple[float, str]] = []
        for ident, row in self.rows.items():
            same = ident != line and ident not in cart and self.buyable(ident) and squash(row.get(title)) == key
            if not same or (cat_key and str(row.get(cat_key) or '').strip().lower() != kind):
                continue
            cost = price(ident)
            if cost is None or cost >= now:
                continue
            if not (mine and self.g5_attrs(ident) and not self.g5_twin_agrees(line, ident, self.g5_lost_kind([line])[0] or 1)):
                found.append((cost, ident))
        return [i for _, i in sorted(found)]

    @_soft('')
    def g5_twin_check(self, name: str, args: dict[str, Any], reply: Any) -> str:
        if not (G5_ON and self.g5_price_note and isinstance(reply, dict)) or reply.get('finished') or self.finished:
            return ''
        if not (self.is_buy(name, args) or self.is_refuse(name, args)):
            return ''
        self.g5_price_note = False
        tool = self.offer_tool()
        target, title = self.single_target(tool), self.g5_title_key()
        done = self.g5_twin_done
        lines = [i for i in self.cart_ids() if i not in done and not self.sold_out(i)]
        if not all((lines, self.price_key, title, tool, target)) or self.g5_twin_looks >= G5_TWIN_LOOKS:
            return ''
        self.g5_twin_looks += 1
        notes: list[str] = []
        for line in lines:
            if self.finished or self.rushed() or self.left() - self.tail() <= G5_TWIN_KEEP:
                break
            done.add(line)
            notes += filter(None, [self.g5_twin_line(line, title, tool, target)])
        if not notes:
            return ''
        return '\n[Cairn] Following the price notice, Cairn read the cart lines again: ' + ' '.join(notes) + " Where the cheapest other listing of a line has a record meeting every requirement, swap to it (remove the line, then add that listing at the requested quantity in the cart tool's own way) and check out."

    def g5_twin_line(self, line: str, title: str, tool: str, target: str) -> str:
        paid = self.g5_paid.get(line)
        was = self.price_of(line) if paid is None else paid
        name = str((self.rows.get(line) or {}).get(title) or '').strip()
        if was is None or not name or self.g6q_view(tool, target, line) is None:
            return ''
        now = self.price_of(line)
        info: dict[str, Any] = dict(kind='d6', fix='#156', line=line, was=was, now=now)
        if now is None or now <= was or self.sold_out(line):
            self.trace.append({**info, 'twins': 'no rise'})
            return ''
        self.version += 1
        spare = lambda: self.left() > self.tail() + G5_TWIN_KEEP and not self.finished
        found = lambda: self.g5_twins(line, title, name, now)
        twins, plan = found(), self.value_template()
        if plan and not twins and spare():
            stool, base, field = plan
            faults: list[str] = []
            sargs = _shape({**base, field: ' '.join(name.split()[:G5_TWIN_WORDS])}, self.schemas.get(stool), 'args', faults)
            if not faults and self.call_mark(stool, sargs) not in self.read_calls:
                info['query'] = str(sargs.get(field))[:80]
                hit = self.act(stool, sargs)
                if hit is not None:
                    self.observe(stool, hit.get('observation'))
                    twins = found()
        if twins and twins[0] not in self.full and spare():
            self.fill_facts(twins[:1], self.tail() + G5_TWIN_KEEP)
            twins = found()
        self.trace.append({**info, 'twins': twins[:3]})
        if not twins:
            return ''
        best, price = twins[0], self.price_of
        listed = ', '.join('{} at {:g}'.format(i, price(i)) for i in twins[:3])
        same = ', same attributes' if best in self.full and self.g5_attrs(line) else ''
        record = f' Record of the first: {self.page_text(best, self.full[best])}.' if best in self.full else ''
        return '{0} is now {1:g} (it was {2:g}). The identical product (same title{3}) is also listed as {4}.'.format(line, now, was, same, listed) + record


G6_ON = True
G6_SLICES = 8
G6_SLICE_MIN = 3
G6_SLICE_TITLES = 2
G6_READ_KEEP = 4
G6_REPORT_ROWS = 10
G6_LEAD_CHECKS = 3
G6_CHECK_ROOM = 25.0
G6_TAIL_MAX = 2
G6_CHEAPER_KEEP = 2
G6_FLOOR_BEFORE = r'\b(?:at least|no (?:less|fewer|smaller|shorter|lower|narrower|thinner) than|not less than|min(?:imum)?(?: of)?|more than|over|above|greater than|upwards of)\s+(\d+(?:\.\d+)?)'
G6_FLOOR_AFTER = r'(\d+(?:\.\d+)?)\s*[a-z"\'.]{0,12}\s*(?:or (?:more|greater|larger|higher|above|over|bigger|wider|taller|longer|deeper|up)\b|and (?:up|above|over|more)\b|\+|minimum\b|min\b|at least\b|plus\b)'
G6_CEILING = r'\b(?:at most|no (?:more|greater|larger|bigger|higher|longer|wider|taller) than|max(?:imum)?|under|below|(?<!no )(?<!not )(?:less|fewer) than|up to|or (?:less|fewer|smaller|lower|under|below)|between|within)\b'
G6_OPEN_CHOICE = r'\b(?:no (?:view|preference|opinion|side|strong feeling)s?|not got a (?:side|view|preference)|(?:don t|do not|doesn t|does not|won t) (?:mind|care|matter|bother)|not (?:bothered|fussed|fussy|picky)|any (?:of them|one|lane|will do|is fine|goes)|anything (?:goes|will do|is fine)|owt (?:goes|will do)|pick (?:any|one|whatever)|you (?:choose|pick|decide)|your (?:call|choice|pick)|up to you|either (?:way|one|is fine)|whatever|pot luck|toss a coin|go with the flow|all the same|never thought about it|happy with (?:any|whatever|either))\b'
G6_POINTING = r'\b(?:listing|same as|unlike|other than|as on|as the)\b'
G6_WORD_NOTE = ' Wording can differ while the meaning holds: a value giving the same thing under another name, unit or spelling satisfies the requirement, so drop a listing named above only when its value is genuinely something else.'
G6_SECOND = 'A shopping agent ran a check before checkout. The check pointed at a different listing as the better choice for one cart line, yet the agent kept its own choice. Judge that one listing\'s record, and only it, against the requirements of the item it would fill, applying these reading rules: ' + READING + '\nA value naming the same thing differently (another name, unit, spelling or a standard equivalent) satisfies a requirement. The listing fails only when a value is a different thing, is absent where a requirement needs it, or falls outside a limit. Go by the record\'s own attribute for each property: when that attribute states another value, a word in the title or description does not satisfy the requirement. Reply with ONE JSON object and nothing else: {"fits": true or false, "reason": "at most 25 words"}'
G6_KEY_HOLDS = 2
G6_BAND = r'^\d+(?:\.\d+)?\s*-\s*\d+(?:\.\d+)?$|^\d+(?:\.\d+)?\s*(?:and up|and above|and over|\+)$'
G6_NEG = r'^\s*(?:not|no|anything (?:but|except|bar)|except|other than|never)\s+(.+)$'
G6_LOOSE = r'\b(?:at least|at most|minimum|maximum|under|over|below|above|between|up to|within|more than|less than|no more|no less|or more|or less|and up|and above|same as|like|unlike|reached|following|whatever|page|listing|compatible|chosen|match\w*|fits?|goes with|only when|unless|if)\b'
G6_EXCLUDES = r'\b(?:not|no|except|other than|but|never|without)\b'
G6_AUDIT_SHARE = 30
G6_PROP_WORDS = 2
G6_NAME_WORDS = 3
G6_LATE_TURNS = 2
G6_NEAR_LEN = 4
G6_SWAP_HOLD = ("Not run (no step used): removing this line would leave a requested item with no cart line, and with {left} "
                "steps left there is no room to add a new line and still check out. Leave the cart unchanged and send the checkout now.")
G6_EXTRA_HOLD = ("Not run (no step used): this adds a second cart line for an item that already has one, and {left} steps "
                 "are too few to remove the old line and still check out. Leave the cart unchanged and send the checkout now.")
G6_SWAP_REST = ("Not run (no step used): the line this was meant to replace stays (see above), so leave the cart unchanged "
                "and send the checkout now.")
G6_REACT = True
G6_REACT_STEPS = 60
G6_REACT_HOLD = ("Not run (no step used): every item already has a cart line and only {left} steps remain, so check out now. "
                 "A first checkout can be refused with a notice (a price change, a requirement dropped or altered); "
                 "keeping these steps in hand lets you adjust a line and check out once more.")
G6_WASTE = True
G6_WASTE_GONE = ("Not run (no step used): {ident} is not a cart line, so there is nothing to remove (a cart change Cairn "
                 "made may already have removed it).")
G6_WASTE_FULL = ("Not run (no step used): the cart already holds {ident} at {have} unit(s), which is the requested "
                 "quantity; adding it once more would over-order.")
G6_WASTE_ROOM = (" With {left} steps remaining there is room for one search for a cheaper listing that fits the current "
                 "requirements, one line change and the checkout.")
G6_EXTRA = True
G6_KEEP_CHEAP = True
G6_DEARER = ("Not run (no step used): {ident} at {price:g} is dearer than {line}, already in the cart at {have:g}, whose "
             "record shows every current requirement. The rule is the cheapest pick, so keep {line}; swap only for a "
             "cheaper listing or if a requirement excludes {line}, and then resend the call.")
G6_CODE_WORD = r'^\d{1,2}[a-z]{1,2}$'
G6_VALUE_KEY_MIN = 2
G6_REACT_GAP = True
G6_REACT_GAP_HOLD = ("Not run (no step used): {left} steps remain and this turn's cart call adds {its} first cart line for "
                     "{missing}; reading more now would leave nothing to answer a refused first checkout. Check out straight "
                     "after the cart change: a first checkout can be refused with a notice (a price change, a requirement "
                     "dropped or altered), and the steps kept in hand let you adjust a line and check out once more.")
G6_QTY = True
G6_QTY_FIXES = 2
G6_QTY_HOLD = ("Not run (no step used): item {number} ({name}) is ordered at {want} unit(s); the request never puts a larger "
               "figure next to the item, so a count taken from its story is not the order. This call would leave {after} "
               "unit(s) of {ident} in the cart. {fix}")


class _G6Endgame:

    def _g6_init(self) -> None:
        self.g6_measured = self.g6_rescued = False
        self.g6_cart_step, self.g6_page_at = {}, {}
        self.g6_looked = False
        self.g6_key_marks, self.g6_key_plans, self.g6_key_swapped = set(), {}, False
        self.g6_hunt_read, self.g6_widened, self.g6_lead_orders = [], set(), 0
        self.g6_held_batch, self.g6_extra_held = None, False
        self.g6_dearer_marks, self.g6_qty_fixed = set(), 0


    @staticmethod
    def g6_number(value: Any) -> float | None:
        found = re.search('\\d+(?:\\.\\d+)?', str(value).replace(',', ''))
        return float(found.group()) if found else None

    @staticmethod
    def g6_titled(title: str, whole: int) -> bool:
        return bool(re.search('(?<![\\d.])' + str(whole) + '(?!\\d)', title or ''))

    @staticmethod
    def g6_floor(value: str) -> float | None:
        text = ' '.join(str(value).lower().split())
        if re.search(G6_CEILING, text):
            return None
        found = next(filter(None, (re.search(p, text) for p in (G6_FLOOR_BEFORE, G6_FLOOR_AFTER))), None)
        return None if found is None else float(found.group(1))

    @staticmethod
    def g6_key(block: dict[str, Any], prop: str) -> str | None:
        want = _spelled(prop)
        if not (want and block):
            return None
        spelled = {k: _spelled(k) for k in block}
        exact = [k for k, s in spelled.items() if s == want]
        if exact:
            return exact[0]
        near = [k for k in block if _same_prop(k, prop)]
        if len(near) == 1:
            return near[0]
        inside = [k for k, s in spelled.items() if s and (s <= want or want <= s)]
        return inside[0] if len(inside) == 1 else None

    def g6_label_of(self, number: int, ident: str, cat_key: str | None) -> bool:
        return True if not cat_key else self.owns(self.items[number - 1], self.g6q_label(ident, cat_key))

    def g6_slice_limit(self, number: int, title: str) -> tuple[str, float, str] | None:
        cat_key = self.category_key()
        blocks = [(i, _fact_block(self.full[i]) or {}) for i in self.seen_order if i in self.full and self.g6_label_of(number, i, cat_key)]
        heading = lambda i: str((self.rows.get(i) or {}).get(title) or '')
        key_of, number_of, titled = self.g6_key, self.g6_number, self.g6_titled
        best = None
        for prop, _, value in self.g6q_needs(number):
            low = self.g6_floor(value)
            if low is None or not prop.strip():
                continue
            count = 0
            for ident, block in blocks:
                key = key_of(block, prop)
                figure = number_of(block[key]) if key else None
                count += figure is not None and titled(heading(ident), int(figure))
            if count >= G6_SLICE_TITLES and (best is None or (count, low) > best[:2]):
                best = (count, low, prop.strip(), prop + ':' + value)
        return None if best is None else (best[2], best[1], best[3])

    def g6_slice_word(self, number: int, field: str) -> str:
        item = self.items[number - 1]
        heads = set().union(*(_roots(t.split()[-1]) for t in (item.name, item.shelf or '') if t.split()))
        own = _roots(item.name) | _roots(item.shelf or '')
        for tier in filter(None, (heads, own)):
            for args in reversed(self.searched):
                value = args.get(field)
                hit = next((w.lower() for w in re.findall("[A-Za-z][A-Za-z'-]+", value if isinstance(value, str) else '') if _roots(w) & tier), None)
                if hit:
                    return hit
        return self.hunt_words(number)[0]

    def g6_slice_keeps(self, ident: str, number: int, whole: int, title: str, cat_key: str | None) -> bool:
        heading = str((self.rows.get(ident) or {}).get(title) or '')
        if not (self.g6_titled(heading, whole) and self.buyable(ident) and self.g6_label_of(number, ident, cat_key)):
            return False
        cap, price = self.g6q_cap(), self.price_of(ident)
        return cap is None or (price is not None and price <= cap)

    def g6_ranked(self, kept: dict[int, list[str]], cart: list[str], measure: str) -> list[str]:
        sign = 1 if self.brief.get('pick') == 'least' else -1
        cat_key = self.category_key()
        pointers = {m for _, m in self.refs}
        key_of, number_of, price = self.g6_key, self.g6_number, self.price_of
        out = []
        for number, ids in kept.items():
            heads = (need.split(':', 1)[0].strip() for n, need in self.needs_now() if n == number and need not in pointers)
            props = list(dict.fromkeys(p for p in heads if p))
            pool = [i for i in ids if i in self.full] + [i for i in cart if i not in ids and self.g6_label_of(number, i, cat_key)]
            blocks = [_fact_block(self.full.get(i) or {}) or {} for i in pool]
            keys = [key_of(b, measure) for b in blocks]
            figures = [number_of(b[k]) if k else None for b, k in zip(blocks, keys)]
            order = sorted(range(len(pool)), key=lambda n: (figures[n] is None, (figures[n] or 0.0) * sign, n))
            lines: list[str] = []
            for n in order[:G6_REPORT_ROWS]:
                ident, block, key = pool[n], blocks[n], keys[n]
                cost = price(ident)
                shown = lambda k: str(block[k]) if k else 'not shown'
                parts = ['price not shown' if cost is None else 'price {:g}'.format(cost), measure + ': ' + shown(key)]
                parts += [prop + ': ' + shown(pk) for prop in props for pk in [key_of(block, prop)] if pk is None or pk != key]
                lines.append('{}. {}{}: {}'.format(len(lines) + 1, ident, ' (in the cart)' if ident in cart else '', '; '.join(parts)))
            if lines:
                body = '\n'.join(lines)
                out.append('item %d:\n%s' % (number, body) if len(self.items) > 1 else body)
        return out

    def g6q_slices(self, plan: tuple[str, dict[str, Any], str], job: tuple[int, tuple[str, float, str], str], cart: list[str], title: str, cat_key: str | None, kept: dict[int, list[str]]) -> tuple[list[str], int]:
        tool, base, field = plan
        number, (_, low, _), word = job
        schema, keeps, cached = self.schemas.get(tool), self.g6_slice_keeps, self.read_calls
        notes: list[str] = []
        spent = 0
        for whole in range(int(low) + 1, int(low) + 1 + G6_SLICES):
            stop = self.finished or self.rushed() or self.left() - self.tail() <= VALUE_KEEP or self.clock() > HUNT_BY + HUNT_GRACE
            faults: list[str] = []
            args = {} if stop else _shape({**base, field: f'{word} {whole}'}, schema, 'args', faults)
            if stop or faults:
                break
            seen = cached.get(self.call_mark(tool, args))
            if seen is None:
                reply = self.act(tool, args)
                if reply is None:
                    break
                spent, seen = spent + 1, reply.get('observation')
                self.observe(tool, seen)
            hits = [i for i, _ in self.records_in(seen) if i not in cart and keeps(i, number, whole, title, cat_key)]
            lane = kept.setdefault(number, [])
            lane.extend([i for i in hits if i not in lane])
            notes.append("'%s %d' kept %d" % (word, whole, len(hits)))
        return notes, spent

    @_soft('')
    def g6_measure_hold(self) -> str:
        pick = self.brief.get('pick')
        measure = str(self.brief.get('pick_measure') or '').strip()
        if any((not G6_ON, self.g6_measured, pick not in ('most', 'least'), self.buys, not measure)):
            return ''
        self.g6_measured = True
        plan, title = self.value_template(), self.title_key()
        if not plan or not title or self.clock() > HUNT_BY or self.rushed() or self.left() - self.tail() - VALUE_KEEP < G6_SLICE_MIN:
            return ''
        cat_key = self.category_key()
        jobs = [(n, limit, word) for n in range(1, len(self.items) + 1) for limit in [self.g6_slice_limit(n, title)]
                for word in [limit and self.g6_slice_word(n, plan[2])] if limit and word]
        if not jobs:
            return ''
        cart, had = self.cart_ids(), set(self.full)
        kept: dict[int, list[str]] = {}
        said: list[str] = []
        spent = 0
        for job in jobs:
            notes, used = self.g6q_slices(plan, job, cart, title, cat_key, kept)
            spent += used
            number, (prop, _, need), _ = job
            if notes:
                said.append('item %d, above its %s limit (%s): %s' % (number, prop, need.split(':', 1)[1].strip(), ', '.join(notes)))
        fresh = [i for ids in kept.values() for i in ids if i not in had]
        read = self.fill_facts(fresh, self.tail() + G6_READ_KEEP) if fresh else []
        report = self.g6_ranked(kept, cart, measure) if any(i in self.full for i in fresh) else []
        if not report:
            return ''
        words = {'best': 'least' if pick == 'least' else 'most', 'measure': measure, 'spent': spent, 'read': len(read)}
        parts = ["Not run yet. The rule picks the {best} {measure}, and a single search shows only part of a shelf. So before checkout Cairn searched the product word together with each whole number above a lower limit the titles carry ({spent} steps; a row counts when it is buyable, in the item's category, inside the budget and has that number in its title):\n".format(**words) + '\n'.join(said)]
        if read:
            parts.append('\nCairn opened the {read} kept listings it had not read yet and read their attributes.'.format(**words))
        parts.append('\nRanking by {measure}, {best} first (values taken from the attributes):\n'.format(**words) + '\n'.join(report))
        parts.append('\nPlace in the cart the listing with the {best} {measure} among those meeting every requirement (swap out the current line if it differs), then check out.'.format(**words))
        return ''.join(parts)


    def g6_walk_leads(self, first: str) -> str:
        return (self.g6_walk_checks() if G6_ON else '') or first

    @_soft('')
    def g6_walk_checks(self, skip: tuple[str, ...]=()) -> str:
        if len(self.items) >= 2:
            return ''
        tried = 0
        for lead in list(self.leads):
            if lead in skip or self.sold_out(lead) or self.finished:
                continue
            key = self.check_key([lead])
            if key not in self.checked:
                spare = self.model_room() >= G6_CHECK_ROOM and self.judges(SPEND_HARD)
                if tried >= G6_LEAD_CHECKS or (tried and not spare):
                    break
                tried += 1
                self.check_cart([lead], SPEND_HARD)
            if self.verdicts.get(key) and lead in self.leads:
                return lead
        return ''

    @_soft(None)
    def g6_lead_pick(self, ids: list[str]) -> str | None:
        held = self.confirmed
        first = next((i for i in ids if not self.sold_out(i)), None)
        return held if G6_ON and held and held in ids and not self.sold_out(held) else first

    def g6q_dry_run(self, start: dict[str, int], name: str, args: dict[str, Any], follow: list[dict[str, Any]], probe: Any = None) -> tuple[dict[str, int], Any]:
        kept = self.cart_lines, self.cart_touched, self.cart_at, dict(self.g6_cart_step)
        try:
            self.cart_lines = start
            self.note_cart(name, args)
            for more in follow:
                self.note_cart(name, self.whole_removal(name, more))
            return dict(self.cart_lines), probe() if probe else None
        finally:
            self.cart_lines, self.cart_touched, self.cart_at, self.g6_cart_step = kept

    @staticmethod
    def g6q_later(batch: Any, index: int) -> list[tuple[Any, Any]]:
        out = []
        for call in list(batch or [])[index + 1:]:
            fn = call.get('function') or {}
            raw = fn.get('arguments')
            parsed = raw if isinstance(raw, dict) else (_json_obj(raw) if (raw or '').strip() else {})
            out.append((fn.get('name'), parsed))
        return out

    @staticmethod
    def g6q_removes(props: dict[str, Any], args: dict[str, Any]) -> bool:
        return any(v in props[k]['enum'][1:] for k, v in args.items() if isinstance((props.get(k) or {}).get('enum'), list))

    def g6q_apply(self, lines: dict[str, int], drop: list[str], reserve: Any = None, say: bool = False) -> bool | None:
        calls = self.cart_calls(lines, drop)
        if not calls or len(calls) + 1 + (reserve() if reserve else 0) > self.left():
            return None
        tool = self.roles.get('cart')
        if not tool:
            return None
        schema = self.schemas.get(tool)
        for raw in calls:
            faults: list[str] = []
            args = _shape(raw, schema, 'args', faults)
            reply = None if faults else self.act(tool, args)
            if reply is None or self.finished:
                return False
            self.note_cart(tool, args)
            seen = reply.get('observation')
            if say:
                self.cart_said = _dump(seen)
            self.observe(tool, seen)
        return True

    def g6q_target(self, idents: list[str], cat_key: str | None) -> tuple[list[int], int]:
        owners = []
        for ident in idents:
            label = self.g6q_label(ident, cat_key) if cat_key else ''
            owners.append(next((n for n, it in enumerate(self.items, 1) if label and self.owns(it, label)), 0))
        tally = {n: owners.count(n) for n in owners if n}
        return owners, max(tally, key=lambda n: (tally[n], -n)) if tally else 0

    @_soft('')
    def g6_rescue(self, holding: bool, again: bool) -> str:
        if any((not G6_ON, self.g6_rescued, holding, self.cart_lines, self.finished, self.broke, self.no_credit)):
            return ''
        roles_ok = self.roles.get('cart') and self.roles.get('buy') and self.roles.get('refuse')
        if not roles_ok or 3 * self.left() <= self.max_steps or self.clock() > HUNT_BY or not self.judges(SPEND_HARD):
            return ''
        self.g6_rescued = True
        self.hunt_fits()
        may_ask = not self.asked and self.roles.get('ask') and self.msgs_free() > 0 and self.left() > 8
        if may_ask and self.clock() <= ASK_BY and not self.finished:
            self.asker.interview()
        lead = ''
        if not self.finished and self.model_room() >= G6_CHECK_ROOM:
            self.audit()
            if self.leads and self.model_room() >= G6_CHECK_ROOM:
                lead = self.g6_walk_checks()
        if self.finished or not lead:
            return ''
        self.confirmed = lead
        done = self.complete_cart()
        gone = lambda: any(self.sold_out(i) for i in self.cart_ids())
        if not self.finished and (self.sold_out(lead) or gone()):
            after = self.g6_walk_checks((lead,)) if self.sold_out(lead) else lead
            if after and self.left() >= 2 and not self.finished:
                self.confirmed, self.completed = after, False
                done = self.complete_cart() or done
        if self.finished or not done or not again or gone():
            return ''
        return 'checked out the listing its own independent check had approved, but the store turned the order down: ' + done[-1500:]


    @staticmethod
    def g6_seq(text: Any) -> list[str]:
        plural = lambda w: len(w) > 3 and w.endswith('s') and not w.endswith('ss')
        return [re.sub('our$', 'or', w[:-1] if plural(w) else w) for w in re.findall('[a-z0-9]+', str(text or '').lower())]

    @staticmethod
    def g6_find(seq: list[str], sub: list[str]) -> list[int]:
        size = len(sub)
        if not size:
            return []
        return [at for at in range(len(seq) - size + 1) if seq[at:at + size] == sub]

    def g6_spans(self, seq: list[str], end: int) -> list[tuple[int, int, int]]:
        head = seq[:end]
        spans: list[tuple[int, int, int]] = []
        for number, item in enumerate(self.items, 1):
            for form in dict.fromkeys([item.name, item.shelf or '']):
                sub = self.g6_seq(form)
                sub = sub[next((k for k, w in enumerate(sub) if w not in ('a', 'an', 'the')), len(sub)):]
                size = len(sub)
                spans.extend((at, at + size, number) for at in self.g6_find(head, sub))
        inside = lambda s, o: o[2] != s[2] and o[0] <= s[0] and s[1] <= o[1] and o[1] - o[0] > s[1] - s[0]
        return [s for s in spans if not any(inside(s, o) for o in spans)]


    def g6_sift_heard(self, heard: dict[str, Any]) -> dict[str, Any]:
        sifted = self.g6_sift(heard) if G6_ON else None
        return heard if sifted is None else sifted

    @_soft(None)
    def g6_sift(self, heard: dict[str, Any]) -> dict[str, Any] | None:
        if not isinstance(heard, dict):
            return None
        sent, needs = heard.get('g6_sent'), heard.get('needs')
        count = len(self.items)
        if not sent or not isinstance(needs, list) or not count:
            return None
        kept: list[Any] = []
        changed = False
        for entry in needs:
            need = str(entry.get('need') or '').strip() if isinstance(entry, dict) else ''
            if not need:
                kept.append(entry)
                continue
            number = min(max(1, _count(entry.get('item')) or 1), count)
            restated = self.g6_restated(number, need, sent)
            moved = 0 if restated else self.g6_moved(number, need, sent)
            if not (restated or moved or self.g6_filler(entry, need, sent)):
                kept.append(entry)
                continue
            changed = True
            if moved > 0:
                kept.append({**entry, 'item': moved})
        return {**heard, 'needs': kept} if changed else None

    def g6_restated(self, number: int, need: str, sent: list[tuple[int, str]]) -> int:
        seq_of, find = self.g6_seq, self.g6_find
        mine = seq_of(need.partition(':')[2])
        if not mine or len(self.items) < 2:
            return 0
        for seq in (seq_of(reply) for _, reply in sent):
            spans = self.g6_spans(seq, len(seq))
            if len({s[2] for s in spans}) != 1 or any(s[2] == number for s in spans):
                continue
            owner = spans[0][2]
            item = self.items[owner - 1]
            ends = [s[1] for s in spans]
            live = [held for held in item.musts + item.told if held not in item.dropped]
            for pseq, vseq in ((seq_of(h.partition(':')[0]), seq_of(h.partition(':')[2])) for h in live):
                if pseq and vseq and find(seq, pseq) and find(mine, vseq) and any(at >= end for at in find(seq, vseq) for end in ends):
                    return owner
        return 0

    def g6_moved(self, number: int, need: str, sent: list[tuple[int, str]]) -> int:
        prop, _, value = need.partition(':')
        mine = self.g6_seq(value)
        if not mine or len(self.items) < 2:
            return 0
        for asked, reply in sent:
            seq = self.g6_seq(reply)
            hits = self.g6_find(seq, mine)
            named = {s[2] for s in self.g6_spans(seq, hits[0])} if hits else set()
            if len(named) != 1:
                continue
            (owner,) = named
            if owner == number or owner == asked:
                continue
            item = self.items[owner - 1]
            same = any(held not in item.dropped and self.g6_seq(held.partition(':')[2]) == mine and _spelled(held.partition(':')[0]) & _spelled(prop)
                       for held in item.musts + item.told)
            return -owner if same else owner
        return 0

    def g6q_view(self, tool: str, target: str, ident: str) -> dict[str, Any] | None:
        faults: list[str] = []
        args = _shape({target: ident}, self.schemas.get(tool), 'args', faults)
        reply = None if faults else self.act(tool, args)
        if reply is not None:
            self.offer_seen[ident] = self.step
            self.observe(tool, reply.get('observation'))
        return reply

    def g6_filler(self, entry: dict[str, Any], need: str, sent: list[tuple[int, str]]) -> bool:
        prop, _, value = need.partition(':')
        if entry.get('points') is True or re.search('\\d', value) or re.search(G6_POINTING, value.lower()):
            return False
        seq, spelled = self.g6_seq, _spelled
        spell = lambda t: {w for w in spelled(' '.join(seq(t))) if len(w) >= 3}
        words = spell(value)
        if not words:
            return False
        shown = [v for record in self.full.values() for v in (_fact_block(record) or {}).values()]
        if words <= set().union(*(spelled(' '.join(seq(v))) for v in shown)):
            return False
        named = spell(prop)
        replies = [' '.join(re.findall('[a-z0-9]+', reply.lower())) for _, reply in sent]
        pool = [r for r in replies if words & spelled(r)] or replies
        return bool(pool) and all(re.search(G6_OPEN_CHOICE, r) and not named & spelled(r) for r in pool)


    @_soft(None)
    def g6_note_cart(self, args: dict[str, Any]) -> None:
        if G6_ON:
            for value in _strings(args):
                if value in self.rows:
                    self.g6_cart_step[value] = self.step

    @_soft(list)
    def g6_unread(self) -> list[str]:
        if not (G6_ON and self.g6_cart_step and self.roles.get('buy')) or not self.single_target(self.offer_tool()):
            return []
        stale = lambda i: self.offer_seen.get(i, -99) <= self.g6_cart_step[i] and self.g6_page_at.get(i, -99) <= self.g6_cart_step[i]
        return [i for i in self.cart_ids() if i in self.g6_cart_step and stale(i) and not self.sold_out(i)]

    @_soft(None)
    def g6_note_view(self, name: str, observation: Any) -> None:
        if not G6_ON or name != self.offer_tool() or not isinstance(observation, dict):
            return None
        ident = self.ident(observation)
        if ident:
            self.g6_page_at[ident] = self.step
        return None

    def g6_tail_extra(self) -> int:
        return min(G6_TAIL_MAX, len(self.g6_unread()))

    def g6_reread_ids(self, stale: list[str]) -> list[str]:
        kept = stale if stale and self.left() >= len(stale) + 5 else []
        return kept + self.g6_unread_due(kept)

    @_soft(list)
    def g6_unread_due(self, kept: list[str]) -> list[str]:
        return [i for i in self.g6_unread() if i not in kept][:max(0, self.left() - self.g6_end_reserve() - len(kept))]

    @_soft(0)
    def g6_view_unread(self) -> int:
        tool = self.offer_tool()
        target = self.single_target(tool)
        lines = self.g6_unread() if G6_ON and not self.finished and self.left() >= 2 else []
        if not (tool and target and lines):
            return 0
        count = 0
        for ident in lines[:max(0, self.left() - self.g6_end_reserve())]:
            if self.finished or self.rushed() or self.left() < 2 or self.g6q_view(tool, target, ident) is None:
                break
            count += 1
        return count

    def g6_cheaper_keep(self) -> int:
        return self.tail() + (G6_CHEAPER_KEEP + int(not self.buys) + self.g6_react_room() if G6_ON else 6)

    def g6_last_check(self) -> dict[str, Any]:
        return next((e for e in reversed(self.trace) if e.get('kind') == 'check'), {})

    def g6_word_note(self, verdict: str) -> str:
        if not (verdict and G6_ON):
            return verdict
        got = self.g6_last_check().get('got')
        refused = isinstance(got, dict) and got.get('ok') is False and bool(_items(got.get('better')))
        return verdict + G6_WORD_NOTE if refused else verdict

    @_soft('')
    def g6_second_look(self) -> str:
        pick = self.brief.get('pick')
        if any((not G6_ON, self.g6_looked, pick not in ('cheapest', 'most', 'least'), self.left() <= 4)):
            return ''
        if self.no_credit or HEAVY not in self.judges(SPEND_HARD):
            return ''
        cart = self.cart_ids()
        last = self.g6_last_check()
        got = last.get('got') if isinstance(last.get('got'), dict) else {}
        key = self.check_key(cart)
        if not cart or key not in self.checked or self.verdicts.get(key) is not False:
            return ''
        if set(last.get('cart') or []) != set(cart) or got.get('ok') is not False:
            return ''
        cat_key = self.category_key()
        label = lambda i: self.g6q_label(i, cat_key).strip().lower() if cat_key else ''
        price = self.price_of
        chosen = None
        for better in [str(b) for b in _items(got.get('better'))]:
            old = next((i for i in cart if label(i) and label(i) == label(better)), None)
            usable = old and better in self.rows and better not in cart and self.buyable(better)
            if usable and (pick != 'cheapest' or (price(better) or 0.0) < (float('inf') if price(old) is None else price(old))):
                chosen = (better, old)
                break
        if not chosen:
            return ''
        self.g6_looked = True
        better, old = chosen
        facts = lambda: _fact_block(self.full.get(better) or {})
        if not facts() and self.left() > self.tail() + 4 and not self.rushed():
            self.fill_facts([better], self.tail() + 3)
        if not facts():
            return ''
        number = self.owner_of(self.g6q_label(better, cat_key)) or 1
        item = self.items[min(number, len(self.items)) - 1]
        planned = [i for i in cart if i != old] + [better]
        paired = any(number in link for link in self.bound)
        if paired and self.g6_planned_fit_faults(planned):
            return self.g6_series_swap(number, better, old, cart)
        ask = [G6_SECOND, '\n\nREQUEST:\n', self.request, '\n\nREQUIREMENTS IN FORCE:\n', self.ledger(),
               '\n\nITEM IT WOULD FILL: item {}: {}, quantity {}\n\nLISTING:\n{}: '.format(number, item.name, item.qty, better), self.record_of(better)]
        seen = self.ask_json(''.join(ask), [HEAVY], 1500) or {}
        if seen.get('fits') is not True:
            return ''
        reason = str(seen.get('reason') or '')[:200]
        if paired:
            if self.model_room() > G6_CHECK_ROOM:
                self.check_cart(planned, SPEND_HARD)
            if not self.verdicts.get(self.check_key(planned)):
                return ''
        units = self.held_units(old) or self.cart_lines.get(old) or item.qty
        lines = {**self.g6q_units([i for i in cart if i != old]), better: units}
        if self.g6q_apply(lines, [old], self.g6_end_reserve):
            held = self.cart_ids()
            if better in held and old not in held:
                return ''
        return ('An independent second reading of {better} finds that it meets every requirement for item {number} ({reason}). A value naming the same thing in other words '
                'still meets a requirement. Replace {old} with {better} at the same quantity ({units}), then check out.').format(better=better, number=number, reason=reason, old=old, units=units)
    @_soft(['the fit check could not run'])
    def g6_planned_fit_faults(self, lines: list[str]) -> list[str]:
        self.cart_ids = lambda: list(lines)
        try:
            return self.fit_faults()
        finally:
            del self.cart_ids

    @staticmethod
    def g6_choices(text: str) -> list[str]:
        return [a.strip(' .') for a in re.split(r'\s*(?:,|;|\bor\b|/)\s*', text) if a.strip(' .')]

    def g6_key_fault(self, prop: str, value: str, block: dict[str, Any], others: list[dict[str, Any]], text: str) -> str:
        named = _spelled(prop)
        nodes = [block, *others]
        loose = lambda k: _spelled(k) == named or _same_prop(k, prop)
        close = loose
        if len(named) == 1 and not any(loose(k) for node in nodes for k in node):
            wider = {_words(k) for node in nodes for k in node if named <= _spelled(k)}
            if len(wider) == 1:
                close = lambda k: named <= _spelled(k)
        mine = [str(block[k]).strip().lower() for k in block if close(k)]
        stated = sum(1 for node in others if any(close(k) for k in node))
        value = ' '.join(value.strip().lower().split())
        plain = self.g6_plain_choices(value) if G6_ON else []
        if plain and not any(close(k) for node in nodes for k in node):
            by_value = self.g6_value_key(plain, others)
            key = by_value or self.g6_word_key(named, block, others)
            if key:
                return self.g6_value_fault(key, plain, block, others, text, G6_VALUE_KEY_MIN if by_value else 1)
        missing = f'states no {prop.strip()}' if not mine and stated >= 2 else ''
        if re.match(G6_NEG, value):
            return missing
        choices = self.g6_choices(value)
        if not choices:
            return ''
        if all(re.match(G6_BAND, c) for c in choices):
            if not mine:
                return missing
            squeeze = lambda t: re.sub(r'\s+', '', t)
            vals = [squeeze(v) for m in mine for v in m.split(',')]
            if any(squeeze(c) in vals for c in choices):
                return ''
            return "states {} '{}', not the band {}".format(prop.strip(), mine[0], ' or '.join(choices))
        if not plain and (re.search(G6_LOOSE, value) or re.search(r'\d', value)):
            return ''
        if mine or self.g6q_mentioned(plain or choices, text):
            return ''
        return missing

    def g6q_mentioned(self, choices: list[str], text: str) -> bool:
        spell = lambda t: _spelled(' '.join(self.g6_seq(t)))
        seen = spell(text)
        return any(spell(c) and all(self.g6_word_in(w, seen) for w in spell(c)) for c in choices)

    @staticmethod
    def g6_plain_choices(value: str) -> list[str]:
        coded = lambda w: not re.search(r'\d', w) or re.match(G6_CODE_WORD, w)
        loose = lambda part: re.search(G6_LOOSE, part) or re.search(G6_EXCLUDES, part) or re.match(G6_NEG, part)
        out: list[str] = []
        for alt in re.split(r'\s*(?:\bor\b|/)\s*', ' '.join(str(value).strip().lower().split())):
            parts = [p for p in (q.strip(' .') for q in re.split(r'\s*[,;]\s*', alt)) if p]
            kept = []
            for part in parts:
                if loose(part):
                    continue
                if not all(map(coded, re.findall('[a-z0-9]+', part))):
                    return []
                kept.append(part)
            if parts and not kept:
                return []
            out += kept
        return out

    def g6_phrase_in(self, part: Any, whole: Any) -> bool:
        a, b = self.g6_seq(part), self.g6_seq(whole)
        size = len(a)
        if not size or size > len(b):
            return False
        same = lambda x, y: x == y or (len(x) >= G6_NEAR_LEN and self.g6_word_in(x, [y]))
        return any(all(map(same, a, b[at:at + size])) for at in range(len(b) - size + 1))

    def g6_value_key(self, plain: list[str], others: list[dict[str, Any]]) -> str:
        tally: dict[str, int] = {}
        for node in others:
            matched = {_words(k) for k, v in node.items() if self.g6_worded(v) and any(self.g6_phrase_in(v, c) for c in plain)}
            for key in matched:
                tally[key] = tally.get(key, 0) + 1
        if len(tally) == 1:
            (key, count), = tally.items()
            if count >= G6_VALUE_KEY_MIN:
                return key
        return ''

    @staticmethod
    def g6_worded(value: Any, least: int=3) -> bool:
        words = re.findall('[a-z0-9]+', str(value).lower())
        if not words or sum(map(len, words)) < least:
            return False
        return all(not re.search('\\d', w) or re.match(G6_CODE_WORD, w) for w in words)

    def g6_word_key(self, named: frozenset[str], block: dict[str, Any], others: list[dict[str, Any]]) -> str:
        if len(named) != 1:
            return ''
        values: dict[str, list[Any]] = {}
        for k, v in ((k, v) for node in (block, *others) for k, v in node.items()):
            if str(v).strip() and named <= _spelled(k):
                values.setdefault(_words(k), []).append(v)
        if len(values) < 2:
            return ''
        worded = [k for k, vs in values.items() if all(self.g6_worded(v, 1) for v in vs)]
        return worded[0] if len(worded) == 1 else ''

    def g6_value_fault(self, key: str, plain: list[str], block: dict[str, Any], others: list[dict[str, Any]], text: str, least: int) -> str:
        same_key = lambda k: _words(k) == key
        mine = [str(v).strip().lower() for k, v in block.items() if same_key(k) and str(v).strip()]
        if not mine:
            if self.g6q_mentioned(plain, text):
                return ''
            return f'states no {key}' if sum(any(map(same_key, node)) for node in others) >= least else ''
        within = self.g6_phrase_in
        if any(within(m, c) or within(c, m) for m in mine for c in plain):
            return ''
        return "states {} '{}', not {}".format(key, mine[0][:40], ' or '.join(plain))

    @staticmethod
    def g6_word_in(word: str, seen: Any) -> bool:
        if word in seen:
            return True
        if len(word) < G6_NEAR_LEN:
            return False
        for other in seen:
            if len(other) < G6_NEAR_LEN or abs(len(word) - len(other)) > 1:
                continue
            if len(word) == len(other):
                if sum(x != y for x, y in zip(word, other)) <= 1:
                    return True
                continue
            short, long = sorted((word, other), key=len)
            if any(long[:k] + long[k + 1:] == short for k in range(len(long))):
                return True
        return False

    @_soft('')
    def g6_key_hold(self) -> str:
        late = self.left() - self.tail() <= 2
        if not G6_ON or self.g6_key_holds_used() >= G6_KEY_HOLDS or (late and self.left() < 3):
            return ''
        cart, mark, cat_key = self.cart_ids(), f'{self.cart_mark()}#{self.version}', self.category_key()
        if not cart or not cat_key:
            return ''
        if mark in self.g6_key_marks:
            return self.g6_key_swap(mark, cart)
        cheapest = self.brief.get('pick') == 'cheapest'
        verdicts = [self.g6q_line_check(line, cart, cat_key, late, cheapest) for line in cart]
        verdicts = [v for v in verdicts if v]
        found = [note for notes, _, _ in verdicts for note in notes]
        if not found:
            return ''
        alternatives = [alt for _, alts, _ in verdicts for alt in alts]
        self.g6_key_marks.add(mark)
        self.g6_key_plans[mark] = [plan for _, _, plan in verdicts]
        tail = ' Listings already seen whose records state it: ' + ', '.join(alternatives[:4]) + '.' if alternatives else ' Look for listings whose records state the required value.'
        return ("Cairn went through the cart's records one property at a time, using the store's own keys: " + '; '.join(found[:4])
                + ". Only the listing's own value for that property meets a requirement; a figure in other units, a value filed under a different property, or a missing value does not."
                + tail + ' Swap those lines, then check out.')

    def g6q_line_check(self, line: str, cart: list[str], cat_key: str, late: bool, cheapest: bool) -> tuple[list[str], list[str], tuple[str, str, bool]] | None:
        record = self.full.get(line) or {}
        block = _fact_block(record)
        kind = self.g6q_label(line, cat_key)
        number = self.owner_of(kind)
        if not block or not number:
            return None
        peers = [i for i in self.seen_order if i != line and i in self.full and self.g6q_label(i, cat_key) == kind]
        others = [_fact_block(self.full[i]) or {} for i in peers]
        needs, text = self.g6q_needs(number), _dump(record)
        failed = [(p, v, fault) for p, _, v in needs for fault in [self.g6_key_fault(p, v, block, others, text)] if fault]
        if not failed:
            return None
        price, meets = self.price_of, self.g6_key_meets
        good = [i for i in peers if self.buyable(i) and all(meets(p, v, i, others) for p, _, v in needs)]
        good = sorted([i for i in good if self.g6_fit_keeps(cart, line, i)], key=lambda i: float('inf') if price(i) is None else price(i))
        plain = not any(re.match(G6_NEG, ' '.join(v.lower().split())) or re.search(G6_EXCLUDES, v.lower()) for _, v, _ in failed)
        ceiling = price(line)
        if good and plain and cheapest and ceiling is not None:
            good = [i for i in good if price(i) is not None and price(i) <= ceiling]
            if not good:
                return None
        if late and not good:
            return None
        notes = ['{} {} (the request: {})'.format(line, fault, (p + ':' + v).strip()) for p, v, fault in failed]
        alts = [i if price(i) is None else f'{i} ({price(i):g})' for i in good[:3]]
        lead = good[0] if good and price(good[0]) is not None and self.full.get(good[0]) else ''
        return notes, alts, (line, lead, plain)

    def g6_key_meets(self, prop: str, value: str, ident: str, others: list[dict[str, Any]]) -> bool:
        record = self.full.get(ident) or {}
        text = _dump(record)
        if self.g6_key_fault(prop, value, _fact_block(record) or {}, others, text):
            return False
        flat = ' '.join(value.strip().lower().split())
        if re.match(G6_NEG, flat) or any(re.search(p, flat) for p in (G6_LOOSE, r'\d')):
            return True
        spell = lambda t: _spelled(' '.join(self.g6_seq(t)))
        whole = spell(text)
        return any(bool(spell(c)) and spell(c) <= whole for c in self.g6_choices(flat))

    @_soft(True)
    def g6_fit_keeps(self, cart: list[str], line: str, alt: str) -> bool:
        if G6_ON and self.bound:
            faults = self.g6_planned_fit_faults([alt if i == line else i for i in cart])
            return all(alt not in fault for fault in faults)
        return True

    def g6_key_holds_used(self) -> int:
        return len(self.g6_key_marks)

    @_soft('')
    def g6_key_swap(self, mark: str, cart: list[str]) -> str:
        plans = self.g6_key_plans.get(mark) or []
        ready = bool(plans) and all(alt and plain for _, alt, plain in plans)
        if any((not G6_ON, self.g6_key_swapped, not ready, self.rushed(), self.model_room() <= G6_CHECK_ROOM, not self.roles.get('cart'))):
            return ''
        if not self.judges(SPEND_HARD):
            return ''
        self.g6_key_swapped = True
        units = self.g6q_units(cart)
        old = [line for line, _, _ in plans]
        lines = {i: n for i, n in units.items() if i not in old}
        lines.update((alt, units.get(line, 1)) for line, alt, _ in plans)
        planned = list(lines)
        if self.g6q_over(lines) or (self.bound and self.g6_planned_fit_faults(planned)):
            return ''
        self.check_cart(planned, SPEND_HARD)
        if self.verdicts.get(self.check_key(planned)):
            self.g6q_apply(lines, old, self.g6_end_reserve)
        return ''

    @_soft(list)
    def g6_drop_match(self, item: Any, prop: str) -> list[str]:
        want = _spelled(prop.split(':')[0])
        if not G6_ON or not want:
            return []
        ends = ('ages', 'age', 'ings', 'ing', 'ments', 'ment', 'ness', 'ions', 'ion', 'ities', 'ity', 'als', 'al', 'es', 'ed', 's', 'e')
        stem = lambda w: w[:len(w) - len(next((e for e in ends if w.endswith(e) and len(w) - len(e) >= 2), ''))]
        same = lambda x, y: x == y or stem(x) == stem(y) or (min(len(x), len(y)) >= 4 and (x.startswith(y) or y.startswith(x)))
        hits = []
        for held in item.musts + item.told:
            if held in item.dropped or ':' not in held:
                continue
            have = _spelled(held.split(':')[0])
            short, long = (want, have) if len(want) <= len(have) else (have, want)
            if short and all(any(same(x, y) for y in long) for x in short):
                hits.append(held)
        return hits if len({_words(m.split(':')[0]) for m in hits}) == 1 else []

    @_soft(lambda: None)
    def g6_widen_core(self, keep: set[str]) -> set[str] | None:
        if not G6_ON or self.buys or self.left() - self.tail() <= 3:
            return None
        live = {need for _, need in self.needs_now()}
        pending = any(need in live and need not in self.ref_values for _, need in self.refs)
        wanted = [self.roles.get('open')]
        if (self.missing_items() or pending) and self.left() - self.tail() > 4:
            wanted.append(self.roles.get('search'))
        extra = set(filter(None, wanted)) - keep
        if not extra:
            return None
        self.g6_widened.add(','.join(sorted(extra)))
        return keep | extra

    def g6_widen_keep(self, keep: set[str]) -> set[str]:
        wider = self.g6_widen_core(keep)
        return keep if wider is None else wider
    def g6_end_reserve(self) -> int:
        return self.tail() - self.g6_tail_extra() + (0 if self.buys else 1)

    def g6q_cap(self) -> float | None:
        money = self.budget
        return None if isinstance(money, bool) or not isinstance(money, (int, float)) else money

    def g6q_over(self, lines: dict[str, int]) -> bool:
        costs = [n * (self.price_of(i) or 0.0) for i, n in lines.items()]
        limit = self.g6q_cap()
        if limit is None:
            return False
        if self.brief.get('budget_scope') == 'each':
            return any(c > limit for c in costs)
        return sum(costs) > limit

    def g6q_units(self, ids: list[str]) -> dict[str, int]:
        return {i: self.held_units(i) or self.cart_lines.get(i, 1) for i in ids}

    def g6q_label(self, ident: str, cat_key: str | None) -> str:
        return str((self.rows.get(ident) or {}).get(cat_key) or '')

    def g6q_needs(self, number: int) -> list[tuple[str, str, str]]:
        pointers = {m for _, m in self.refs}
        return [n.partition(':') for k, n in self.needs_now() if k == number and ':' in n and n not in pointers]

    def g6q_check(self, test: Any = None) -> dict[str, Any] | None:
        for entry in reversed(self.trace):
            if entry.get('kind') == 'check' and (test is None or test(entry)):
                return entry
        return None

    @_soft('')
    def g6_lead_order(self, at_end: bool=False) -> str:
        roles = self.roles
        if any((not G6_ON, self.g6_lead_orders >= 2, self.finished, not roles.get('cart'), not roles.get('buy'))):
            return ''
        held = self.confirmed
        if held and not self.completed and not self.sold_out(held):
            return ''
        if not self.audited and self.left() >= 3 and self.model_room() > 25 and self.judges():
            self.audit()
        late = at_end and self.g6_late() and self.model_room() < CALL_FLOOR
        plan: dict[int, str] = {}
        for key, ids in self.lead_items.items():
            found = re.search('\\d+', str(key))
            index = int(found.group()) if found else int(len(self.items) == 1)
            taken = set(plan.values())
            pool = [i for i in ids if i in self.rows and self.buyable(i) and self.price_of(i) is not None and i not in taken
                    and self.verdicts.get(self.check_key([i])) is not False and (i in self.full or not late)]
            if pool and index not in plan and 1 <= index <= len(self.items):
                plan[index] = min(pool, key=lambda i: self.price_of(i) or 0.0)
        wanted = len(self.items)
        if not wanted or len(plan) < wanted:
            return ''
        if self.g6q_over({i: self.items[n - 1].qty for n, i in plan.items()}):
            return ''
        self.g6_lead_orders += 1
        order = sorted(plan)
        self.lead_items = {str(n): [plan[n]] for n in order}
        self.leads = [plan[n] for n in order]
        self.confirmed, self.completed = self.leads[0], False
        if late:
            self.g6_trust_review(plan)
        return self.complete_cart()

    @_soft(None)
    def g6_final_swap(self) -> None:
        if any((not G6_ON, self.finished, not self.lead_items, not self.roles.get('cart'))):
            return
        cart = self.cart_ids()
        last = self.g6q_check(lambda e: set(e.get('cart') or []) == set(cart)) or {}
        verdict = last.get('got')
        if not cart or not isinstance(verdict, dict) or verdict.get('ok') is not False:
            return
        cat_key, count = self.category_key(), len(self.items)
        price, owns = self.price_of, self.owns
        lines = self.g6q_units(cart)
        drop: list[str] = []
        moved = False
        for key, ids in self.lead_items.items():
            digits = re.search('\\d+', str(key))
            index = int(digits.group()) if digits else int(count == 1)
            if not 0 < index <= count:
                continue
            item = self.items[index - 1]
            mine = [i for i in cart if owns(item, self.g6q_label(i, cat_key))] if cat_key else (list(cart) if count == 1 else [])
            pool = [i for i in ids if i in self.rows and self.buyable(i) and price(i) is not None and i not in lines]
            if not pool or any(i in ids for i in mine):
                continue
            for gone in mine:
                lines.pop(gone, None)
            drop.extend(mine)
            lines[min(pool, key=lambda i: price(i) or 0.0)] = item.qty
            moved = True
        if moved and not self.g6q_over(lines):
            self.g6q_apply(lines, drop)

    def g6_series_plan(self, number: int, better: str, old: str, cart: list[str]) -> tuple[str, list[str], float, float] | None:
        links = [pair for pair in self.bound if pair[0] == number]
        if len(links) != 1:
            return None
        part, main = links[0]
        if sum(main in pair for pair in self.bound) != 1:
            return None
        index = self.fit_index()
        system = self.link_system(part, main, index)
        devices = [i for i in cart if i in self.item_ids(main)]
        if not system or len(devices) != 1:
            return None
        carrier, _, families = system
        device, price = devices[0], self.price_of
        units = self.g6q_units(cart)
        cost = {i: price(i) for i in [*cart, better]}
        if None in cost.values():
            return None
        now = sum(cost[i] * units[i] for i in cart)
        shift = now - cost[old] * units[old] - cost[device] * units[device] + cost[better] * units[old]
        best = None
        for other in self.item_ids(main):
            if other in cart or not self.buyable(other) or price(other) is None:
                continue
            pair = (better, other) if carrier == part else (other, better)
            total = shift + price(other) * units[device] if self.link_holds(pair[0], pair[1], families, index) is True else None
            if total is not None and total < now and (best is None or total < best[2]):
                best = (other, [i for i in cart if i not in (old, device)] + [better, other], total, now)
        limit = self.g6q_cap()
        whole = self.brief.get('budget_scope') != 'each'
        return None if best and limit is not None and whole and best[2] > limit else best

    @_soft('')
    def g6_series_swap(self, number: int, better: str, old: str, cart: list[str]) -> str:
        plan = self.g6_series_plan(number, better, old, cart)
        if not plan or self.rushed() or self.left() - self.tail() <= 4:
            return ''
        fresh, planned = plan[:2]
        spare = [i for i in cart if i not in planned and i != old]
        block = lambda: _fact_block(self.full.get(fresh) or {})
        if not block():
            self.fill_facts([fresh], self.tail() + 4)
        if not block() or self.g6_planned_fit_faults(planned) or self.model_room() <= G6_CHECK_ROOM:
            return ''
        self.check_cart(planned, SPEND_HARD)
        approved = self.verdicts.get(self.check_key(planned)) or self.g6_better_breaks_fit(planned)
        if approved and spare:
            units = self.g6q_units(cart)
            lines = {i: units[i] for i in planned if i in units}
            lines[better], lines[fresh] = units[old], units[spare[0]]
            self.g6q_apply(lines, [old, spare[0]], self.g6_end_reserve)
        return ''

    @_soft(None)
    def g6_trim_extra(self) -> None:
        cat_key = self.category_key()
        if any((not G6_ON, self.finished, not cat_key, not self.roles.get('cart'))):
            return
        cart = self.cart_ids()
        last = self.g6q_check(lambda e: isinstance(e.get('got'), dict)) or {}
        blamed = ' '.join(map(str, _items((last.get('got') or {}).get('problems'))))
        owns, meets, step_of, price = self.owns, self.g6_key_meets, self.g6_cart_step.get, self.price_of
        label = lambda i: self.g6q_label(i, cat_key)
        drop: list[str] = []
        for number, item in enumerate(self.items, 1):
            mine = [i for i in cart if owns(item, label(i))]
            if len(mine) > 1:
                others = [_fact_block(self.full[i]) or {} for i in self.seen_order if i in self.full and i not in mine and owns(item, label(i))]
                needs = self.g6q_needs(number)
                score = {i: int(i in blamed) - sum(1 for p, _, v in needs if meets(p, v, i, others)) for i in mine}
                drop += sorted(mine, key=lambda i: (score[i], -step_of(i, -1), price(i) or 0.0))[1:]
        if drop:
            self.g6q_apply(self.g6q_units([i for i in cart if i not in drop]), drop)

    def g6_audit_order(self) -> list[str]:
        latest = self.seen_order[::-1]
        base = [i for i in latest if i in self.full] + [i for i in latest if i not in self.full]
        if G6_ON and len(self.items) >= 2:
            mixed = self.g6_audit_mix(base)
            if mixed is not None:
                return mixed
        return base

    @_soft(None)
    def g6_audit_mix(self, base: list[str]) -> list[str] | None:
        cat_key = self.category_key()
        if not cat_key:
            return None
        live = [i for i in base if not self.sold_out(i)]
        window = set(live[:G6_AUDIT_SHARE])
        share = max(2, G6_AUDIT_SHARE // (1 + len(self.items)))
        first = [i for i in self.cart_ids() if i in live]
        meets, owns = self.g6_key_meets, self.owns
        mixed = False
        for number, item in enumerate(self.items, 1):
            mine = [i for i in live if i in self.full and owns(item, self.g6q_label(i, cat_key))]
            if mine and window.isdisjoint(mine):
                needs = self.g6q_needs(number)
                others = [_fact_block(self.full[i]) or {} for i in mine]
                tally = {i: sum(1 for p, _, v in needs if meets(p, v, i, others)) for i in mine}
                first.extend(i for i in sorted(mine, key=lambda i: -tally[i])[:share] if i not in first)
                mixed = True
        return first + [i for i in base if i not in first] if mixed else None

    def g6_floors(self, number: int) -> list[tuple[str, str]]:
        skip = set(self.items[number - 1].told) | {m for _, m in self.refs}
        mine = [need for n, need in self.needs_now() if n == number and ':' in need and need not in skip]
        edges = [(prop, re.search(FLOOR, value.strip(), re.I)) for prop, value in (need.split(':', 1) for need in mine)]
        return [(prop.strip(), ' '.join(edge.group(1).split())) for prop, edge in edges if edge]

    @_soft(lambda: None)
    def g6_floor_core(self, number: int, tries: list[str], after: list[str]) -> list[str] | None:
        floors = self.g6_floors(number) if G6_ON else []
        if not floors:
            return None
        item = self.items[number - 1]
        words = item.name.split()
        name = ' '.join(words[-2:]) if len(words) > G6_NAME_WORDS else item.name
        fresh = []
        for prop, amount in floors:
            named = bool(prop) and len(prop.split()) <= G6_PROP_WORDS and not _roots(prop) <= (_roots(amount) | _roots(name))
            query = ' '.join(filter(None, (amount, prop if named else '', name)))
            if query not in tries:
                fresh.append(query)
        if not fresh:
            return None
        at = next((len(tries) - k for k, t in enumerate(reversed(tries)) if t in after), 0)
        return [*tries[:at], *fresh, *tries[at:]]

    def g6_floor_tries(self, number: int, tries: list[str], after: list[str]) -> list[str]:
        out = self.g6_floor_core(number, tries, after)
        return tries if out is None else out

    @staticmethod
    def g6_flat(text: Any) -> str:
        return re.sub('[\\s-]+', '', str(text).lower())

    @_soft(lambda: None)
    def g6_phrase_core(self, number: int, pool: list[str]) -> list[str] | None:
        if not G6_ON or len(pool) < 2:
            return None
        raw = [v for v, _ in self.value_words(number)] + [a for _, a in self.g6_floors(number)]
        phrases = list(filter(None, dict.fromkeys(map(self.g6_flat, raw))))
        if not phrases:
            return None
        flat = {i: self.g6_flat(_dump(self.rows.get(i) or {})) for i in pool}
        ranked = sorted(pool, key=lambda i: -sum(x in flat[i] for x in phrases))
        return None if ranked == pool else ranked

    def g6_phrase_rank(self, number: int, pool: list[str]) -> list[str]:
        out = self.g6_phrase_core(number, pool)
        return pool if out is None else out

    def g6_fit_read(self, read: list[str]) -> list[str]:
        if G6_ON:
            self.g6_hunt_read = list(read)
        return read

    @_soft(lambda: None)
    def g6_review_core(self, review: str) -> str | None:
        if not (G6_ON and review) or self.finished:
            return None
        done = self.g6_lead_order() if self.g6_late() else ''
        if done:
            return 'Cairn closed the review on its own: the clock allows no further turn, so it ordered the listings the review judged to fit. ' + done
        heads = tuple(lead + ':' for lead in self.leads)
        shown = [t for t in self.g6_hunt_read if t.startswith(heads)]
        self.g6_hunt_read = []
        return review + '\nThese listings named above were already read by Cairn (one step each):\n' + '\n'.join(shown) if shown else None

    def g6_review(self, review: str) -> str:
        out = self.g6_review_core(review)
        return review if out is None else out


    def g6_pace(self) -> float:
        stamps = [e['at'] for e in self.trace if e.get('kind') == 'turn' and isinstance(e.get('at'), (int, float))]
        if len(stamps) < 2:
            return CALL_FLOOR * 2
        return (stamps[-1] - stamps[0]) / (len(stamps) - 1)

    def g6_late(self) -> bool:
        return G6_ON and LAST_TURN - self.clock() < G6_LATE_TURNS * self.g6_pace()

    @_soft(False)
    def g6_trust_review(self, plan: dict[int, str]) -> bool:
        cat_key = self.category_key()
        kind = lambda i: self.g6q_label(i, cat_key).strip().lower() if cat_key else i
        chosen = list(plan.values())
        kinds = set(map(kind, chosen))
        lines = chosen + [i for i in self.cart_ids() if not (i in chosen or self.sold_out(i) or kind(i) in kinds)]
        key = self.check_key(lines)
        if self.verdicts.get(key) is False or (self.bound and self.g6_planned_fit_faults(lines)):
            return False
        self.checked.add(key)
        self.verdicts[key] = True
        return True

    @_soft(False)
    def g6_better_breaks_fit(self, planned: list[str]) -> bool:
        last = self.g6q_check(lambda e: set(e.get('cart') or []) == set(planned)) or {}
        got = last.get('got')
        named = list(map(str, _items(got.get('better')))) if isinstance(got, dict) else []
        better = [b for b in named if b in self.rows]
        cat_key = self.category_key()
        if not better or not cat_key or not self.bound:
            return False
        label = lambda i: self.g6q_label(i, cat_key)
        for b in better:
            twins = [i for i in planned if label(i) == label(b)]
            swapped = [b if i == twins[0] else i for i in planned] if len(twins) == 1 else None
            if swapped is None or not self.g6_planned_fit_faults(swapped):
                return False
        self.verdicts[self.check_key(planned)] = True
        return True

    @_soft(None)
    def g6_price_recheck(self) -> None:
        roles = self.roles
        view, tool = roles.get('cart_view'), roles.get('cart')
        if any((not G6_ON, self.finished, self.brief.get('pick') != 'cheapest', self.refused_at < 0, not view, not tool)):
            return
        cart = self.cart_ids()
        if not cart or self.left() < 3 or self.rushed() or self.g6q_cap() is None:
            return
        price = self.price_of
        before = dict(zip(cart, map(price, cart)))
        faults: list[str] = []
        shaped = _shape({}, self.schemas.get(view), 'args', faults)
        reply = None if faults else self.act(view, shaped)
        if reply is None or self.finished:
            return
        self.cart_view, self.cart_seen_at = reply.get('observation'), self.step
        self.observe(view, self.cart_view)
        if not self.price_hold_broken():
            return
        cart = self.cart_ids()
        cat_key = self.category_key()
        label = lambda i: self.g6q_label(i, cat_key)
        lines = self.g6q_units(cart)
        moved: list[str] = []
        for line in cart:
            was, now = before.get(line), price(line)
            number = self.owner_of(label(line)) if cat_key else int(len(self.items) == 1)
            if None in (was, now) or now <= was or not number:
                continue
            item = self.items[number - 1]
            needs = self.g6q_needs(number)
            cheaper = lambda i: price(i) is not None and price(i) < now
            pool = [i for i in self.seen_order if i in self.full and i not in lines and self.buyable(i) and cheaper(i) and (not cat_key or self.owns(item, label(i)))]
            others = [_fact_block(self.full[i]) or {} for i in pool]
            fits = [i for i in pool if all(self.g6_key_meets(p, v, i, others) for p, _, v in needs)]
            if fits:
                lines[min(fits, key=lambda i: price(i) or 0.0)] = lines.pop(line)
                moved.append(line)
        planned = list(lines)
        if not moved or self.g6q_over(lines) or (self.bound and self.g6_planned_fit_faults(planned)):
            return
        if self.model_room() > G6_CHECK_ROOM and self.judges(SPEND_HARD):
            self.check_cart(planned, SPEND_HARD)
            if not self.verdicts.get(self.check_key(planned)):
                return
        self.g6q_apply(lines, moved)

    def g6_covered(self, lines: list[str]) -> set[int]:
        cat_key = self.category_key()
        if not cat_key:
            return set()
        return {self.owner_of(self.g6q_label(i, cat_key)) for i in lines} - {0}

    @_soft('')
    def g6_last_removal(self, name: str, args: dict[str, Any], batch: Any) -> str:
        roles = self.roles
        if not G6_ON or not self.items or name != roles.get('cart') or not roles.get('buy'):
            return ''
        if batch is self.g6_held_batch:
            return G6_SWAP_REST
        if self.left() - self.tail() > 1:
            return ''
        before = {i: self.cart_lines.get(i) or self.held_units(i) or 1 for i in self.cart_ids()}
        sim, tail = self.g6q_dry_run(dict(before), name, args, [], self.tail)
        if self.left() - tail > 1:
            return ''
        after = sorted(i for i, c in sim.items() if c and c > 0)
        had, has = self.g6_covered(list(before)), self.g6_covered(after)
        count = len(self.items)
        if len(after) < len(before):
            hold = G6_SWAP_HOLD if len(after) < count or had - has else ''
        elif len(after) > len(before):
            hold = G6_EXTRA_HOLD if len(after) > count and not has - had else ''
        else:
            hold = ''
        if not hold:
            return ''
        self.g6_held_batch = batch
        return hold.format(left=self.left())

    @_soft(0)
    def g6_react_room(self, gap: Any=None) -> int:
        roles = self.roles
        cart = roles.get('cart')
        if any((not (G6_ON and G6_REACT), self.buys, self.refused_at >= 0, not cart, not roles.get('buy'), self.max_steps > G6_REACT_STEPS)):
            return 0
        lines = self.cart_ids()
        bulk = any(isinstance(p, dict) and 'array' in _kinds(p) and isinstance(p.get('items'), dict) and isinstance(p['items'].get('properties'), dict)
                   for p in ((self.schemas.get(cart) or {}).get('properties') or {}).values())
        swap = 1 if bulk else 2
        if lines and len(lines) >= len(self.items) and not self.missing_items():
            return swap
        if not G6_REACT_GAP or not gap:
            return 0
        views = min(len(gap), max(0, G6_TAIL_MAX - self.g6_tail_extra())) if self.single_target(self.offer_tool()) else 0
        return swap + views + (1 if bulk else len(gap))

    @_soft(list)
    def g6_batch_gap(self, batch: Any, index: int) -> list[int]:
        cart, cat_key = self.roles.get('cart'), self.category_key()
        if not cart or not cat_key:
            return []
        lacking = set(range(1, len(self.items) + 1)) - self.g6_covered(self.cart_ids())
        spec = (self.schemas.get(cart) or {}).get('properties') or {}
        adds = [args for fname, args in self.g6q_later(batch, index) if fname == cart and isinstance(args, dict) and not self.g6q_removes(spec, args)]
        owner, fits = self.owner_of, self.g6_loose_fit
        carted = set()
        for ident in [v for args in adds for v in _strings(args) if v in self.rows]:
            slot = owner(self.g6q_label(ident, cat_key))
            if slot in lacking and fits(ident, slot):
                carted.add(slot)
        return sorted(lacking) if lacking and lacking <= carted else []

    def g6_loose_fit(self, ident: str, number: int) -> bool:
        block = _fact_block(self.full.get(ident) or {}) or {}
        price, cap = self.price_of(ident), self.g6q_cap()
        if not block or price is None or not self.buyable(ident):
            return False
        share = 1 if cap is not None and self.brief.get('budget_scope') == 'each' else self.items[number - 1].qty
        if cap is not None and price * share > cap + 1e-09:
            return False
        within = self.g6_phrase_in
        for prop, _, value in self.g6q_needs(number):
            plain = self.g6_plain_choices(value)
            shown = [str(v) for k, v in block.items() if _names(_stem(prop), _stem(k))]
            if plain and shown and not any(_roots(c) <= _roots(v) or within(v, c) for c in plain for v in shown):
                return False
        return True

    @_soft('')
    def g6_react_hold(self, name: str, batch: Any=None, index: int=0) -> str:
        count = len(self.items)
        if name == self.roles.get('cart') or self.left() - self.tail() > 3 + count + G6_TAIL_MAX:
            return ''
        gap = self.g6_batch_gap(batch, index) if G6_REACT_GAP and len(self.g6_covered(self.cart_ids())) < count else []
        room = self.g6_react_room(gap)
        left = self.left()
        if not room or left - self.tail() > 1 + room:
            return ''
        if gap:
            missing = ', '.join(f'item {n} ({self.items[n - 1].name})' for n in gap)
            return G6_REACT_GAP_HOLD.format(left=left, missing=missing, its='their' if len(gap) > 1 else 'its')
        return G6_REACT_HOLD.format(left=left)

    @_soft('')
    def g6_cart_waste(self, name: str, args: dict[str, Any]) -> str:
        cart = self.roles.get('cart')
        if not (G6_ON and G6_WASTE) or name != cart or self.cart_sets(name):
            return ''
        props = (self.schemas.get(cart) or {}).get('properties') or {}
        listed = any(isinstance(spec, dict) and 'array' in _kinds(spec) for spec in props.values())
        ident = None if listed else next((v for v in args.values() if isinstance(v, str) and v in self.rows), None)
        if not ident:
            return ''
        negative = any((_count(v) or 0) < 0 for v in args.values() if not isinstance(v, str))
        removal = self.g6q_removes(props, args) or negative
        seen_text = _dump(self.cart_view) if self.cart_seen_at >= self.cart_at else ''
        lines, said = self.cart_lines, self.cart_said or ''
        if removal:
            text = G6_WASTE_GONE.format(ident=ident) if ident not in lines and ident not in seen_text else ''
        elif ident in lines and (ident in seen_text or ident in said):
            cat_key = self.category_key()
            slot = self.owner_of(self.g6q_label(ident, cat_key)) if cat_key else int(len(self.items) == 1)
            have = lines.get(ident) or 0
            full = 0 < slot <= len(self.items) and have >= self.items[slot - 1].qty
            text = G6_WASTE_FULL.format(ident=ident, have=have) if full else ''
        else:
            text = ''
        if not text or self.refused_at < 0 or self.left() < self.tail() + 4:
            return text
        return text + G6_WASTE_ROOM.format(left=self.left())

    def g6_set_qty(self) -> dict[int, int]:
        out: dict[int, int] = {}
        pairs = [p for e in self.trace if e.get('kind') == 'd6' and e.get('fix') == '#287' and isinstance(e.get('stated_musts'), list) for p in e['stated_musts']]
        for pair in pairs:
            if not isinstance(pair, (list, tuple)) or len(pair) != 2:
                continue
            found = re.match(r'quantity \d+ -> (\d+)$', str(pair[1]))
            if not found or not isinstance(pair[0], int):
                continue
            number, qty = pair[0], int(found.group(1))
            if 1 <= number <= len(self.items) and self.items[number - 1].qty == qty:
                out[number] = qty
        return out

    @_soft('')
    def g6_qty_hold(self, name: str, args: dict[str, Any], batch: Any, index: int) -> str:
        cat_key = self.category_key()
        armed = G6_ON and G6_QTY and name == self.roles.get('cart') and cat_key
        wants = self.g6_set_qty() if armed else {}
        rows = self.rows
        ident = next((v for v in _strings(args) if v in rows), None) if wants else None
        number = self.owner_of(self.g6q_label(ident, cat_key)) if ident else 0
        if number not in wants:
            return ''
        want, before = wants[number], self.cart_lines.get(ident, 0)
        follow = [more for fname, more in self.g6q_later(batch, index) if fname == name and isinstance(more, dict) and ident in _strings(more)]
        after = self.g6q_dry_run(dict(self.cart_lines), name, args, follow)[0].get(ident, 0)
        if after <= want or after <= before:
            return ''
        fix = f'Use the cart tool to set {ident} to {want} unit(s), then check out.' if before != want else 'Leave the cart as it is and check out.'
        return G6_QTY_HOLD.format(number=number, name=self.items[number - 1].name, want=want, after=after, ident=ident, fix=fix)

    @_soft(list)
    def g6_qty_fix(self) -> list[str]:
        wants = self.g6_set_qty() if G6_ON and G6_QTY and self.g6_qty_fixed < G6_QTY_FIXES else {}
        if not wants:
            return []
        cat_key = self.category_key()
        wrong = []
        for ident, have, want in self.count_fixes():
            owner = self.owner_of(self.g6q_label(ident, cat_key)) if have > want else 0
            if owner in wants and wants[owner] == want:
                wrong.append((ident, have, want))
        done = self.fix_counts(wrong, 1) if wrong else []
        if done:
            self.g6_qty_fixed += 1
        return done

    @_soft('')
    def g6_keep_cheap(self, name: str, args: dict[str, Any]) -> str:
        cart = self.roles.get('cart')
        cat_key = self.category_key()
        if any((not (G6_ON and G6_KEEP_CHEAP), name != cart, self.brief.get('pick') != 'cheapest', not cat_key)):
            return ''
        if self.g6q_removes((self.schemas.get(cart) or {}).get('properties') or {}, args):
            return ''
        held, price, owner = self.cart_ids(), self.price_of, self.owner_of
        label = lambda i: self.g6q_label(i, cat_key)
        new = [v for v in _strings(args) if v in self.rows and v not in held]
        for ident in new:
            number, cost = owner(label(ident)), price(ident)
            if not number or cost is None:
                continue
            for line in held:
                have = price(line)
                if line in new or owner(label(line)) != number or have is None or have >= cost:
                    continue
                if self.sold_out(line) or not self.buyable(line) or not self.states_needs(line, number):
                    continue
                last = self.g6q_check(lambda e: line in (e.get('cart') or [])) or {}
                mark = f'{ident}>{line}'
                if (isinstance(last.get('got'), dict) and last['got'].get('ok') is False) or mark in self.g6_dearer_marks:
                    continue
                self.g6_dearer_marks.add(mark)
                return G6_DEARER.format(ident=ident, price=cost, line=line, have=have)
        return ''

    def g6_extra_plans(self) -> list[tuple[int, Any, list[str], str]]:
        cat_key = self.category_key()
        held, price, lines_now = self.held_units, self.price_of, self.cart_lines
        ids = [i for i in self.cart_ids() if (held(i) or lines_now.get(i) or 0) > 0]
        owners = {i: [n for n, it in enumerate(self.items, 1) if self.owns(it, kind)] for i in ids for kind in [self.g6q_label(i, cat_key)]}
        cheapest = lambda pool: min(pool, key=lambda i: float('inf') if price(i) is None else price(i))
        latest = lambda pool: max(pool, key=lambda i: self.g6_cart_step.get(i, -1))
        plans = []
        for n, item in enumerate(self.items, 1):
            mine = [i for i in ids if owners[i] == [n]]
            if len(mine) > item.qty:
                good = [i for i in mine if self.buyable(i) and self.states_needs(i, n)]
                plans.append((n, item, mine, cheapest(good) if good else latest(mine)))
        return plans

    @_soft('')
    def g6_buy_gate(self) -> str:
        cart = self.roles.get('cart')
        ready = G6_ON and G6_EXTRA and cart and self.category_key() and not self.finished
        plans = self.g6_extra_plans() if ready else []
        left = self.left()
        if plans and left >= 3 and not self.g6_extra_held:
            self.g6_extra_held = True
            price = self.price_of
            shown = lambda ids: ', '.join(i if price(i) is None else f'{i} at {price(i):g}' for i in ids)
            said = '; '.join('item {} ({}, quantity {}) is on {} lines: {}. Keep {}, the cheapest one meeting the current requirements'.format(n, item.name, item.qty, len(ids), shown(ids), keep) for n, item, ids, keep in plans)
            return 'Not run yet (no step used). ' + said + ". Remove the other line the cart tool's own way of taking units off, then check out."
        if plans and left >= 2:
            drop = [i for _, _, ids, keep in plans for i in ids if i != keep]
            self.g6q_apply(self.g6q_units([i for i in self.cart_ids() if i not in drop]), drop, None, True)
        self.g6_last_view()
        return ''

    @_soft(None)
    def g6_last_view(self) -> None:
        if not G6_ON or not self.buys or self.finished or self.left() != 2:
            return
        if not self.anchor_done:
            self.anchor_view()
        if self.left() == 2:
            self.g6_view_unread()

    def g6_override_props(self, ident: str, number: int) -> list[str]:
        wanted = [need.partition(':')[0] for n, need in self.needs_now() if n == number]
        found = []
        for prop, _ in self.overrides(ident):
            if any(_same_prop(w, prop) for w in wanted):
                found.append(prop)
        return found

    def g6_override_pick(self, line: str, number: int, props: list[str], lines: dict[str, int], pool: list[str]) -> str | None:
        for cand in pool:
            ready = cand not in lines and cand in self.full and self.buyable(cand) and self.price_of(cand) is not None and self.states_needs(cand, number)
            if not ready or self.owner_of(self.g6q_label(cand, self.category_key())) != number or self.g6_override_props(cand, number):
                continue
            planned = {i: n for i, n in lines.items() if i != line}
            planned[cand] = lines[line]
            if self.g6q_over(planned) or (self.bound and self.g6_planned_fit_faults(list(planned))):
                continue
            return cand
        return None

    @_soft(None)
    def g6_override_finish(self) -> None:
        cat_key = self.category_key()
        if any((not G6_ON, self.finished, not self.roles.get('cart'), not cat_key, self.left() < 2)):
            return
        lines = self.g6q_units(self.cart_ids())
        owner, props_of = self.owner_of, self.g6_override_props
        flagged = [(line, n, props) for line in lines for n in [owner(self.g6q_label(line, cat_key))] for props in [props_of(line, n) if n else []] if props]
        if not flagged:
            return
        line, number, props = flagged[0]
        price, ids = self.price_of, list(lines)
        pick = self.g6_override_pick(line, number, props, lines, sorted(self.item_ids(number), key=lambda i: price(i) or 0.0))
        verdict = None
        if not pick and self.model_room() > CALL_FLOOR and self.judges(SPEND_HARD):
            said = self.check_cart(ids, SPEND_HARD)
            verdict = self.verdicts.get(self.check_key(ids))
            last = (self.g6q_check() or {}) if said else {}
            named = [str(b) for b in _items((last.get('got') or {}).get('better'))]
            pick = self.g6_override_pick(line, number, props, lines, [b for b in named if b in self.rows])
        sent = bool(pick) and self.g6q_apply({**{i: n for i, n in lines.items() if i != line}, pick: lines[line]}, [line]) is not None
        self.trace.append(dict(kind='d6', fix='G6-override', line=line, props=props, pick=pick, check=verdict, swapped=sent))


G8_ON = True
G8_LONG = 60
G8_SPAN = 8
G8_OPEN_PAGES = 2
G8_TURN_PAGES = 1
G8_OPENS = 2
G8_KEEP = 12
G8_SHARE = 6
G8_LATE = 3
G8_PAGE_BY = 90.0
G8_BY = 240.0
G8_RUN_PAGES = 3
G8_RUN_SHARE = 5
G8_RUN_TITLE = 90
G8_DEVICES = 3


class _G8Burst:

    def _g8_init(self) -> None:
        self.g8_spent = 0
        self.g8_marks: set[str] = set()
        self.g8_run_spent = 0

    def g8_long(self) -> bool:
        return G8_ON and self.max_steps >= G8_LONG and len(self.items) >= 2

    def g8_room(self, steps: int) -> bool:
        return not self.finished and self.g8_spent + steps <= self.max_steps // G8_SHARE and self.left() - self.tail() - steps >= G8_KEEP and not self.rushed()

    def g8_narrowed(self, name: str, observation: Any) -> tuple[int, int, str, Any] | None:
        plan = self.paging(name, observation)
        if not plan or plan[3] is None:
            return None
        count, shown = plan[0], plan[1]
        return plan if shown < count <= G8_SPAN * shown else None

    def g8_query(self, name: str, args: dict[str, Any]) -> str:
        plan = self.value_template()
        if not plan or plan[0] != name or not plan[2]:
            return ''
        return str(args.get(plan[2]) or '').strip()

    def g8q_fetch(self, tool: str, args: dict[str, Any], keep: bool = True) -> tuple[Any, str, Any] | None:
        faults: list[str] = []
        call = _shape(args, self.schemas.get(tool), 'args', faults)
        if faults:
            return None
        reply = self.act(tool, call)
        if reply is None:
            return None
        seen = reply.get('observation')
        self.observe(tool, seen)
        text = ''
        if keep:
            text = self.show(seen)
            self.read_cache[tool + _dump(call)] = (self.version, self.step, text)
        ahead = self.paging(tool, seen)
        return (seen, text, ahead[3] if ahead else None)

    def g8_read_on(self, name: str, args: dict[str, Any], plan: tuple[int, int, str, Any], pages: int, stop_at: int | None=None) -> list[tuple[Any, Any, str]]:
        param, value = plan[2:4]
        out: list[tuple[Any, Any, str]] = []
        while value is not None and len(out) < pages and self.g8_room(1):
            if stop_at is not None and self.step + 1 >= stop_at:
                break
            got = self.g8q_fetch(name, {**args, param: value})
            if got is None:
                break
            self.g8_spent += 1
            out.append((value, got[0], got[1]))
            value = got[2]
        return out

    @_soft(None)
    def g8_value_pages(self, tool: str, args: dict[str, Any], seen: Any, stop_at: int, number: int) -> list[str] | None:
        if not self.g8_long() or self.clock() > G8_PAGE_BY:
            return None
        name = self.items[number - 1].name
        query, plan = self.g8_query(tool, args), self.g8_narrowed(tool, seen)
        if not (query and plan):
            return None
        words = name.split()
        if _words(query) == _words(' '.join(words[-2:]) if len(words) > 3 else name):
            return None
        stop = stop_at - len(self.items) + number
        texts = [f'next page ({plan[2]}={_dump(v)}): {t}' for v, _, t in self.g8_read_on(tool, args, plan, G8_OPEN_PAGES, stop)]
        return texts or None

    def g8_values(self, number: int) -> list[str]:
        found: list[str] = []
        for _, _, raw in self.g6q_needs(number):
            value = raw.strip().lower()
            if value and value not in found and len(value.split()) <= 3 and not re.search(OPEN_NOT, value, re.I):
                found.append(value)
        return found

    def g8_picks(self, observations: list[Any]) -> tuple[int, list[str]]:
        cat_key = self.category_key()
        rows: list[str] = []
        for seen in observations:
            rows.extend([i for i, _ in self.records_in(seen) if i not in rows])
        uniq = list(dict.fromkeys(rows))
        owned, target = self.g6q_target(uniq, cat_key)
        owner = dict(zip(uniq, owned))
        cap, price = self.g6q_cap(), self.price_of
        cart = set(self.cart_ids())
        skip = self.full.keys() | self.opened | cart
        pool = [i for i in rows if i not in skip and self.buyable(i) and owner[i] == (target or owner[i]) and (cap is None or price(i) is None or price(i) <= cap)]
        values = self.g8_values(target) if target else []
        cheapest = self.brief.get('pick') == 'cheapest'
        fit = self.g8_fit_rank(target) if target else (lambda ident: 1)
        blob = {i: ' '.join(str(v) for v in (self.rows.get(i) or {}).values() if isinstance(v, str)).lower() for i in pool}
        said = lambda i: sum(1 for v in values if re.search('(?<![a-z0-9])' + re.escape(v) + '(?![a-z0-9])', blob[i]))
        pool.sort(key=lambda i: (fit(i), -said(i), (price(i) if cheapest else None) or 0.0, rows.index(i)))
        return (target, pool[:G8_OPENS])

    def g8q_run_text(self, name: str, param: str, run: list[tuple[Any, Any, str]], target: int) -> str:
        found = [[i for i, _ in self.records_in(seen)] for _, seen, _ in run]
        flat = [i for ids in found for i in ids]
        served = target
        if not served:
            served = next((n for n in range(1, len(self.items) + 1) if any(i in self.item_ids(n) for i in flat)), 0)
        rank = self.g8_fit_rank(served) if served else (lambda ident: 1)
        row_line = self.g8_row_line
        body = '\n'.join(row_line(i, rank) for i in flat)
        ahead = self.paging(name, run[-1][1])
        values = ', '.join(_dump(v) for v, _, _ in run)
        head = '\n[Cairn fetched the following %d page%s of this search on its own (%s=%s), one step per page; their rows, briefly:]\n' % (len(run), 's' if len(run) > 1 else '', param, values)
        more = '' if not ahead or ahead[3] is None else f'\n[Cairn] further rows come with {param}={_dump(ahead[3])}.'
        return head + body + more

    @_soft('')
    def g8_burst(self, name: str, args: dict[str, Any], observation: Any) -> str:
        if any((not self.g8_long(), self.finished, name != self.roles.get('search'), self.clock() > G8_BY)):
            return ''
        plan, mark = self.paging(name, observation), name + _dump(args)
        late = self.left() - self.tail() <= self.max_steps // G8_LATE
        if not plan or plan[0] <= plan[1] or late or mark in self.g8_marks:
            return ''
        param, value = plan[2:4]
        given = args.get(param)
        later = bool(str(given or '').strip()) if isinstance(given, bool) or not isinstance(given, int) else given not in (0, 1)
        opens_ok = self.g8_room(G8_OPENS)
        run_ok = later and value is not None and self.g8_run_spent < self.max_steps // G8_RUN_SHARE
        if not opens_ok and not run_ok:
            return ''
        self.g8_marks.add(mark)
        if not isinstance(getattr(self, 'paged_obs', None), list):
            self.paged_obs = []
        narrowed = self.g8_narrowed(name, observation)
        pages: list[tuple[Any, Any, str]] = []
        run: list[tuple[Any, Any, str]] = []
        if narrowed and not later and not self.paged_obs and self.brief.get('pick') not in ('cheapest', 'most', 'least') and self.g8_room(G8_TURN_PAGES + G8_OPENS):
            pages = self.g8_read_on(name, args, narrowed, G8_TURN_PAGES)
        elif run_ok:
            run = self.g8_run(name, args, observation)[0]
        self.paged_obs.extend(seen for _, seen, _ in pages or run)
        target, picks = (0, [])
        if opens_ok:
            target, picks = self.g8_picks([observation] + self.paged_obs)
        start = self.step
        read = self.fill_facts(picks, self.tail() + G8_KEEP) if picks else []
        self.g8_spent += max(0, self.step - start)
        text = ''
        if pages:
            text += '\n[Cairn fetched the following page of this search on its own, one step]\n' + '\n'.join(f'{param}={_dump(v)}: {t}' for v, _, t in pages)
        if run:
            text += self.g8q_run_text(name, param, run, target)
        if read:
            text += "\n[Cairn opened the most promising unread rows of this search on its own, one step each. A word in a title or text is no attribute: a listing fits only when its own record states every requirement]\n" + '\n'.join(read)
        return text

    def g8_devices(self, part: int, main: int) -> list[str]:
        cart = self.cart_ids()
        if cart:
            members = self.item_ids(main)
            held = [i for i in cart if i in members]
            if held:
                return held
        values = self.g8_values(main)
        cap, price = self.g6q_cap(), self.price_of
        found = []
        for ident in self.item_ids(main) if values else []:
            record = self.full.get(ident)
            if record and self.buyable(ident) and (cap is None or (price(ident) or 0) <= cap):
                text = _dump(record).lower()
                if all(re.search('(?<![a-z0-9])' + re.escape(v) + '(?![a-z0-9])', text) for v in values):
                    found.append(ident)
        return found if len(found) <= G8_DEVICES else []

    def g8_fit_rank(self, number: int) -> Any:
        index = self.fit_index()
        marks = index['marks']
        anchors = []
        for part, main in self.bound:
            if number == part:
                anchors.extend(('part', d) for d in self.g8_devices(part, main))
            elif number == main:
                anchors.extend(('device', i) for i in self.cart_ids() if i in self.item_ids(part))
        if not anchors:
            return lambda ident: 1

        def works(piece: str, device: str) -> int:
            codes = set((marks.get(device) or {}).get('codes') or [])
            fits = self.fit_set(piece, index)
            if not (codes and fits):
                return 1
            hit = lambda pool: any(_code_hit(p, c) for p in pool for c in codes)
            return 2 if hit((marks.get(piece) or {}).get('bars') or []) or not hit(fits) else 0

        def rank(ident: str) -> int:
            got = {works(ident, other) if role == 'part' else works(other, ident) for role, other in anchors}
            return 0 if 0 in got else 2 if got == {2} else 1
        return rank

    def g8_row_line(self, ident: str, rank: Any) -> str:
        row = self.rows.get(ident) or {}
        title, cat_key = self.title_key(), self.category_key()
        cost = self.price_of(ident)
        heading = str(row.get(title) or '')[:G8_RUN_TITLE] if title else ''
        shelf = str(row.get(cat_key) or '') if cat_key else ''
        stock = 'in stock' if self.buyable(ident) else 'NOT BUYABLE'
        bits = [heading, '' if cost is None else f'price {cost:g}', shelf, stock]
        fits = sorted(self.fit_set(ident, self.fit_index()))
        if fits:
            tag = ' (fits the device it must go with)' if rank(ident) == 0 else ''
            bits.append(f"says it fits {', '.join(fits[:3])}{tag}")
        return f'{ident}: ' + ' | '.join(b for b in bits if b)

    def g8_run(self, name: str, args: dict[str, Any], observation: Any) -> tuple[list[tuple[Any, Any, str]], int]:
        cat_key = self.category_key()
        target = self.g6q_target([i for i, _ in self.records_in(observation)], cat_key)[1]
        rank = self.g8_fit_rank(target) if target else (lambda ident: 1)
        param, value = self.paging(name, observation)[2:4]
        ceiling = self.max_steps // G8_RUN_SHARE
        out: list[tuple[Any, Any, str]] = []
        while value is not None and len(out) < G8_RUN_PAGES and not self.finished:
            if self.g8_run_spent >= ceiling or self.left() - self.tail() - 1 < G8_KEEP or self.rushed() or self.clock() > G8_BY:
                break
            got = self.g8q_fetch(name, {**args, param: value})
            if got is None:
                break
            self.g8_run_spent += 1
            out.append((value, got[0], ''))
            value = got[2]
            if target and any(i in self.item_ids(target) and self.buyable(i) and rank(i) == 0 for i, _ in self.records_in(got[0])):
                break
        return out, target


G10_ON = True
G10_SHARE = 6
G10_SPARE = 3
G10_PAGES = 1
G10_OPENS = 2
G10_VARIANTS = 2
G10_BY = 190.0
G10_NAME = '\\b[A-Z][a-z]{2,}\\b'
G10_CUT = '[,;.!?]|\\band\\b|\\bplus\\b'


class _G10Reach:

    def _g10_init(self) -> None:
        self.g10_done = False
        self.g10_spent = 0

    def g10_due(self, calls: list[dict[str, Any]]) -> bool:
        if self.g10_done or self.finished or not G10_ON or self.clock() > G10_BY or self.max_steps < G8_LONG:
            return False
        committing = {self.roles.get('cart'), self.roles.get('buy')} - {None}
        wants_cart = any(c['function']['name'] in committing for c in calls)
        if not wants_cart or self.cart_ids():
            return False
        room = self.left() - self.tail()
        return room >= self.max_steps // G10_SPARE and self.value_template() is not None

    def g10_room(self) -> int:
        return min(self.max_steps // G10_SHARE - self.g10_spent, self.left() - self.tail() - G8_KEEP - 2 * len(self.items))

    def g10_phrase(self, item: Item) -> str:
        words = item.name.split()
        low = self.request.lower()
        for name in (item.name, words[-1] if words else ''):
            if len(name.strip()) < 3:
                continue
            at = low.find(name.lower().strip())
            if at < 0:
                continue
            rest = self.request[at:at + 160]
            cut = re.search(G10_CUT, rest[len(name):])
            return rest if cut is None else rest[:len(name) + cut.start()]
        return ''

    def g10_figures(self, number: int) -> list[str]:
        found: list[str] = []
        for _, _, raw in self.g6q_needs(number):
            edge = re.search(FLOOR, raw.strip(), re.I)
            value = edge.group(1).strip() if edge else raw.strip()
            if value not in found and re.fullmatch('\\d[\\d.,]*\\s?[A-Za-z"]{1,12}', value):
                found.append(value)
        return found

    def g10_variants(self, number: int) -> list[tuple[str, list[str]]]:
        item = self.items[number - 1]
        words = item.name.split()
        noun = self.g1_noun(item.name) or (' '.join(words[-2:]) if len(words) > 3 else item.name)
        out: list[tuple[str, list[str]]] = []
        figures = self.g10_figures(number)
        glued = [forms[0] for forms in ((_value_forms(f) or [f]) for f in figures)]
        if glued and glued != [f.lower() for f in figures]:
            out.append((' '.join([*glued[:2], noun]), glued[:2]))
        phrase = self.g10_phrase(item)
        said = ' '.join([*item.musts, item.name, item.shelf or '']).lower()
        found = re.findall(G10_NAME, phrase)
        if phrase[:1].isupper():
            found = found[1:]
        names = list(dict.fromkeys(w for w in found if w.lower() not in said))[:2]
        if names:
            out.append((' '.join([*names, noun]), [w.lower() for w in names]))
        return out[:G10_VARIANTS]

    def g10_issued(self, tool: str, args: dict[str, Any]) -> bool:
        kept = {k: v for k, v in args.items() if isinstance(v, bool) or not isinstance(v, int)}
        return _dump(kept) in self.page_queries.get(tool, ())

    def g10q_pages(self, tool: str, args: dict[str, Any], before: int) -> list[Any] | None:
        reply = self.act(tool, args)
        if reply is None:
            return None
        views = [reply.get('observation')]
        self.observe(tool, views[0])
        plan = self.paging(tool, views[0])
        param, value = plan[2:4] if plan and plan[0] > plan[1] else (None, None)
        for _ in range(G10_PAGES):
            if value is None or self.g10_room() - (self.step - before) < 3:
                break
            got = self.g8q_fetch(tool, {**args, param: value}, False)
            if got is None:
                break
            views.append(got[0])
            value = got[2]
        return views

    def g10q_rank(self, item: Item, number: int, views: list[Any], words: list[str], cap: float | None, cat_key: str | None) -> tuple[list[str], list[str]]:
        rows: list[str] = []
        for view in views:
            rows.extend([i for i, _ in self.records_in(view) if i not in rows])
        mine = [i for i in rows if not cat_key or self.owns(item, self.g6q_label(i, cat_key))]
        rank, price = self.g8_fit_rank(number), self.price_of
        fresh = [i for i in mine if i not in self.full and i not in self.opened and self.buyable(i)]
        pool = [i for i in fresh if cap is None or price(i) is None or price(i) <= cap]
        blob = {i: ' '.join(str(v) for v in (self.rows.get(i) or {}).values() if isinstance(v, str)).lower() for i in pool}
        score = {i: sum(1 for w in words if re.search('(?<![a-z0-9])' + re.escape(w) + '(?![a-z0-9])', blob[i])) for i in pool}
        ranked = sorted(pool, key=lambda i: (-score[i], rank(i), mine.index(i)))
        return rows, [i for i in ranked if score[i]][:G10_OPENS]

    @_soft('')
    def g10_reach(self) -> str:
        self.g10_done = True
        tool, base, field = self.value_template()
        cat_key, cap, schema = self.category_key(), self.g6q_cap(), self.schemas.get(tool)
        texts: list[str] = []
        for number, item in enumerate(self.items, 1):
            for query, words in self.g10_variants(number):
                if self.finished or self.g10_room() < 2:
                    break
                faults: list[str] = []
                shaped = _shape({**base, field: query}, schema, 'args', faults)
                if faults or self.g10_issued(tool, shaped):
                    continue
                start = self.step
                views = self.g10q_pages(tool, shaped, start)
                if views is None:
                    break
                rows, picks = self.g10q_rank(item, number, views, words, cap, cat_key)
                read = self.fill_facts(picks, self.tail() + G8_KEEP) if picks else []
                self.g10_spent += max(0, self.step - start)
                shown = '; '.join(map(self.show, views)) if rows else 'no rows'
                texts += ['%r (item %d): %s' % (query, number, shown)] + ['read in full: ' + r for r in read]
        if not texts:
            return ''
        intro = 'Not run yet (no step used). Since the request allows many steps, Cairn searched further before anything goes into the cart, trying other spellings of the required values and the names the request gives each item (one step for each search, page and opened listing):\n'
        return intro + '\n'.join(texts) + '\nCheck every listing seen so far against the requirements, then add those that fit.'


class Cairn(_G1Opening, _G2Cheapest, _G3Fit, _G4Chains, _G5Notices, _G6Endgame, _G8Burst, _G10Reach):

    def __init__(self, problem: dict[str, Any]):
        env = problem['environment']
        self.binding = dict(env['binding'])
        self.view = view = env['policy_view']
        self.request = str(view.get('query') or '')
        listed = [(t, t.get('function')) for t in view.get('tools') or [] if isinstance(t, dict)]
        self.tools = [t for t, fn in listed if isinstance(fn, dict) and isinstance(fn.get('name'), str)]
        self.schemas = {}
        for t in self.tools:
            fn = t['function']
            params = fn.get('parameters')
            self.schemas[fn['name']] = params if isinstance(params, dict) else {'type': 'object', 'properties': {}}
        raw = view.get('max_steps')
        steps = _count(raw)
        if steps is None and isinstance(raw, float):
            steps = int(raw)
        self.max_steps = steps if steps and steps > 0 else 30
        self.started, self.step = time.monotonic(), 0
        self.finished = bool(view.get('finished'))
        self.broke = self.no_credit = False
        self.waited = self.misses = 0
        self.cost, self.calls, self.loop_calls = 0.0, 0, 0
        self.trace = _Stamped(self.clock)
        self.brief, self.roles, self.items, self.budget = {}, {}, [], None
        self.msg_limit = self.msg_used = 0
        self.process, self.reserve, self.gate_msgs, self.gate_ok = [], 0, 0, set()
        self.done_log, self.done_steps, self.asked, self.qa = [], [], False, []
        self.rows, self.full, self.seen_order, self.heard, self.notes = {}, {}, [], set(), []
        self.version, self.cart_touched, self.cart_at, self.cart_seen_at, self.cart_view = 0, False, -1, -1, None
        self.note_named, self.cart_lines, self.checked, self.audited = False, {}, set(), False
        self.offer_seen, self.gone, self.unavailable, self.sold_lines = {}, {}, set(), set()
        self.note_sold = self.note_priced = False
        self.price_held, self.held, self.id_args, self.cart_said, self.refused_at = set(), 0, set(), '', -1
        self.leads, self.refuse_blocks, self.pushed, self.built, self.dropped, self.late_held = [], 0, False, [], set(), False
        self.lead_items, self.verdicts, self.confirmed, self.completed = {}, {}, None, False
        self.link_tried, self.lane_misses, self.adopted, self.capped, self.factless = set(), {}, {}, set(), set()
        self.trail_room = self.id_key = None
        self.facts_from, self.queued, self.buys, self.refusals, self.recent, self.chat = {}, [], 0, 0, [], []
        self.opened, self.views, self.fit_cached, self.owners_seen, self.refs, self.ref_values = set(), {}, None, {}, [], {}
        self.anchor_done, self.trails, self.trail_blocks, self.compare_ok, self.compare_bad = False, 0, 0, 0, 0
        self.tool_keys, self.view_keys, self.read_cache, self.pages_read, self.shapes = {}, {}, {}, 0, {}
        self.price_key = self.stock_key = None
        self.cheaper_marks, self.wider_held, self.paged_obs, self.plan_order = set(), False, [], []
        self.lanes, self.lane_found, self.lane_spent, self.lane_used = {}, {}, {}, {}
        self.late_asked, self.one_product, self.list_asks, self.apart, self.follow_up, self.listing = False, set(), 0, {}, [], True
        self.line_holds, self.bound, self.fit_holds, self.cheap_holds = 0, [], 0, 0
        self.override_held, self.cheap_marks, self.searched = set(), set(), []
        self.link_searches, self.link_seen, self.hunts = 0, {}, 0
        self.env_gap, self.env_spent, self.env_count = ENV_GAP, 0.0, 0
        self.read_calls, self.read_args, self.value_rows, self.row_keys = {}, {}, set(), set()
        self.refuse_trailed, self.env_at = False, 0.0
        self.hunt_stem, self.hunt_no_noun, self.bare_pages, self.code_tries, self.codes_dead = {}, set(), {}, [], False
        self.hear_reads, self.fit_hunted, self.hunt_mark, self.hunt_tried = 0, False, '', {}
        self.page_args, self.page_queries = {}, {}
        for start in (self._g1_init, self._g2_init, self._g3_init, self._g4_init, self._g5_init, self._g6_init, self._g8_init, self._g10_init):
            start()
        self.llm_at = 0.0
        self.asker = OroAsk(self)

    def left(self) -> int:
        return self.max_steps - self.step

    def clock(self) -> float:
        return time.monotonic() - self.started

    def model_room(self) -> float:
        return TASK_SECONDS - TIME_MARGIN - self.clock()

    def rushed(self) -> bool:
        pace = self.env_spent / self.env_count if self.env_count else 1.0
        return self.model_room() <= 2 * max(pace, 1.0)

    def msgs_free(self) -> int:
        return self.msg_limit - self.msg_used - max(0, self.reserve - self.gate_msgs)

    def cart_mark(self) -> str:
        return _dump(sorted(self.cart_lines.items()))

    def row_ids(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        rows, roles = self.rows, self.roles
        if not rows or name not in {roles.get(job) for job in ('open', 'offer', 'compare', 'cart')}:
            return args
        title = self.title_key()
        if not title:
            return args
        props = (self.schemas.get(name) or {}).get('properties') or {}
        titles: dict[str, str] = {}

        def known(value: Any, key: str) -> Any:
            if not isinstance(value, str):
                return value
            text = value.strip()
            if not 3 <= len(text) <= 30 or text in rows or 'enum' in (props.get(key) or {}) or not re.search('\\d', value):
                return value
            if not titles:
                titles.update((i, str(row.get(title) or '').lower()) for i, row in rows.items())
            needle = re.compile('(?<![a-z0-9])' + re.escape(text.lower()) + '(?![a-z0-9])')
            hits = [i for i, shown in titles.items() if needle.search(shown)]
            return hits[0] if len(hits) == 1 else value
        out: dict[str, Any] = {}
        for key, value in args.items():
            out[key] = list(map(lambda v: known(v, key), value)) if isinstance(value, list) else known(value, key)
        return out

    def page_tools(self) -> set[str]:
        page = self.roles.get('offer') or self.roles.get('open')
        return {t for t in (page, self.roles.get('compare')) if t}

    def facts_tool(self) -> str | None:
        for tool, ok in self.facts_from.items():
            if ok and self.single_target(tool):
                if tool:
                    return tool
                break
        tool = self.roles.get('open')
        if self.facts_from.get(tool or '') is False:
            return None
        return tool if self.single_target(tool) else None

    def compare_facts(self) -> bool | None:
        return self.facts_from.get(self.roles.get('compare') or '')

    def compare_bare(self) -> bool:
        seen = self.compare_facts()
        if seen is not None:
            return seen is False
        return self.facts_from.get(self.facts_tool() or '') is True or bool(self.roles.get('offer'))

    def gate_due(self, stage: str) -> bool:
        if not any(p['when'] == stage for p in self.process):
            return False
        return (stage, f'{self.cart_mark()}#{self.version}') not in self.gate_ok

    def tail(self) -> int:
        talk = any(p['when'] == 'order' and p['messages'] > 0 for p in self.process)
        extra = 2 if talk and self.msg_used < self.msg_limit and self.gate_due('order') else 1
        return extra + self.g6_tail_extra()

    def judges(self, limit: float=SPEND_SOFT) -> list[str]:
        if self.cost <= limit and self.cost + HEAVY_ROOM <= SPEND_HARD:
            return [HEAVY, LIGHT]
        return [LIGHT] if self.cost <= SPEND_HARD else []

    def think(self, messages: list[dict[str, Any]], models: list[str], max_tokens: int, tools: list[dict[str, Any]] | None=None) -> dict[str, Any] | None:
        for model in models:
            if self.calls >= ALL_CALLS or self.model_room() < CALL_FLOOR:
                return None
            self.calls += 1
            for tries in range(len(WAITS) + 1):
                message, status = self.call_model(model, messages, max_tokens, tools)
                if message is not None:
                    return message
                again = status is None or status in (402, 408, 425, 429) or isinstance(status, int) and status >= 500
                if not again or tries >= (1 if status in (None, 408) else len(WAITS)):
                    break
                wait = WAITS[tries]
                if self.waited + wait > WAIT_TOTAL or self.model_room() - wait * 1.2 < CALL_FLOOR:
                    break
                self.waited += wait
                time.sleep(wait * (0.8 + 0.4 * random.random()))
            if status == 402:
                self.no_credit = True
                return None
        return None

    def call_model(self, model: str, messages: list[dict[str, Any]], max_tokens: int, tools: list[dict[str, Any]] | None) -> tuple[dict[str, Any] | None, Any]:
        sent = messages
        if len(messages) > 1 and model.startswith('anthropic/'):
            sent = list(map(dict, messages))
            for spot in (sent[0], sent[-1]):
                text = spot.get('content')
                if text and isinstance(text, str):
                    spot['content'] = [{'type': 'text', 'text': text, 'cache_control': {'type': 'ephemeral'}}]
        body = dict(model=model, messages=sent, max_tokens=max_tokens, temperature=0)
        if tools:
            body.update(tools=tools, tool_choice='auto')
        rest = self.llm_at + LLM_GAP - time.monotonic()
        if rest > 0:
            time.sleep(rest)
        self.llm_at = time.monotonic()
        reply = _llm_within(self.model_room()).post_verbose('/inference/chat/completions', body)
        data = reply.data
        if not (isinstance(data, dict) and data.get('choices')):
            status = (reply.error or {}).get('status')
            fault = data.get('error') if isinstance(data, dict) else None
            return (None, _count(fault.get('code')) if isinstance(fault, dict) else status)
        spent = (data.get('usage') or {}).get('cost')
        if isinstance(spent, (int, float)):
            self.cost += float(spent)
        message = data['choices'][0].get('message') or {}
        return (message, 200) if message.get('content') or message.get('tool_calls') else (None, 0)

    def ask_json(self, prompt: str, models: list[str], max_tokens: int=1800) -> dict[str, Any] | None:
        for model in models:
            message = self.think([{'role': 'user', 'content': prompt}], [model], max_tokens)
            got = _json_obj((message or {}).get('content'))
            if got is not None:
                return got
            if self.broke or self.no_credit or self.calls >= ALL_CALLS:
                return None
        return None

    def act(self, name: str, args: dict[str, Any]) -> dict[str, Any] | None:
        payload = {**self.binding, 'step': self.step + 1, 'action': {'name': name, 'args': args}}
        rest = self.env_at + self.env_gap - time.monotonic()
        if rest > 0:
            time.sleep(rest)
        self.env_at = time.monotonic()
        for _ in range(4):
            began = time.monotonic()
            result = _env.post_verbose('/environment/call', payload)
            self.env_spent += time.monotonic() - began
            self.env_count += 1
            if isinstance(result.data, dict):
                return self.settle_reply(name, args, result.data)
            fault = result.error or {}
            status = fault.get('status')
            if status in (400, 401, 402, 403, 404, 422):
                if status == 402:
                    self.broke = True
                return None
            if status != 409:
                continue
            body = str(fault.get('body') or '')
            low = body.lower()
            if any(word in low for word in ('finish', 'quarantin', 'finaliz')):
                self.finished = True
                return None
            expected = re.search('expected (\\d+)', body)
            if expected:
                self.step = int(expected.group(1)) - 1
            elif 'reuse' in low or 'different action' in low:
                self.step += 1
            else:
                return None
            payload['step'] = self.step + 1
        return None

    def settle_reply(self, name: str, args: dict[str, Any], data: dict[str, Any]) -> dict[str, Any]:
        stamp = data.get('step')
        self.step = stamp if isinstance(stamp, int) else self.step + 1
        if data.get('finished'):
            self.finished = True
        if self.roles.get('ask') != name:
            data['observation'] = self.unspelled(name, data.get('observation'))
        if G4_ON:
            self.g4_note_keys(name, data.get('observation'))
        seen = data.get('observation')
        self.note_read(name, args, seen)
        self.g9_note(name, args, seen)
        if self.roles.get('ask') == name:
            self.g5_ask_notes(name, seen)
        if name == self.facts_tool() and isinstance(seen, dict) and not _failed(seen):
            ident = self.ident(seen)
            if ident and not _fact_block(seen):
                self.factless.add((name, ident))
        if name not in self.page_tools() or _failed(seen) or isinstance(seen, dict) and seen.get('error'):
            return data
        shown = _dump(seen)
        for value in args.values():
            named = [v.strip() for v in value if isinstance(v, str) and v.strip() in shown] if isinstance(value, list) else [value.strip()] if isinstance(value, str) else []
            self.opened.update(named)
            for ident in named:
                self.views.setdefault(ident, set()).add(name)
        return data

    def unspelled(self, name: str, observation: Any) -> Any:
        views = {self.roles.get(r) for r in ('open', 'offer', 'compare')}
        out = _fold_twins(_restore(observation, page=name in views or name != self.roles.get('search')))
        if name not in views:
            return out
        for row in (r for i, r in self.rows.items() if i not in self.opened):
            self.row_keys.update(row)
        known = self.row_keys
        if not known or not isinstance(out, dict):
            return out

        def gathered(record: Any) -> Any:
            if isinstance(record, dict) and not _fact_block(record) and self.ident(record, True):
                extra = {k: v for k, v in record.items() if k not in known and not isinstance(v, bool) and isinstance(v, (str, int, float))}
                if len(extra) >= RECORD_FIELDS:
                    kept = {k: v for k, v in record.items() if k not in extra}
                    kept['attributes'] = extra
                    return kept
            return record
        if self.ident(out):
            return gathered(out)
        return {k: list(map(gathered, v)) if isinstance(v, list) else v for k, v in out.items()}

    def read_request(self) -> None:
        prompt = f"{BRIEF}\nTOOLS:\n{chr(10).join(self.tool_lines(set()))}\n\nREQUEST:\n{self.request}"
        opening = self.view.get('opening')
        if opening is not None:
            prompt = f'{prompt}\n\nOPENING NOTE FROM THE STORE:\n{_dump(_clip(opening, 1500))}'
        ask = lambda models, cap: self.ask_json(prompt, models, cap)
        usable = lambda got: bool(_items(got.get('items'))) and isinstance(got.get('roles'), dict) and bool(got['roles'].get('buy'))
        brief = ask([LIGHT], 4000) or {}
        if not self.no_credit:
            if not usable(brief):
                brief = ask([HEAVY, LIGHT], 2500) or brief
            elif self.shared_shelf(brief):
                second = ask([HEAVY], 2500) or {}
                brief = second if usable(second) else brief
        while not (brief or self.no_credit) and self.calls < ALL_CALLS and self.clock() < BRIEF_BY:
            time.sleep(BRIEF_GAP)
            brief = ask([LIGHT, HEAVY], 2500) or {}
        if brief:
            self.waited = 0
        self.brief = brief
        named = brief.get('roles')
        self.roles = {job: tool for job, tool in (named.items() if isinstance(named, dict) else ()) if isinstance(tool, str) and tool in self.schemas}
        brief.update({key: {} for key in ('buy_args', 'refuse_args') if not isinstance(brief.get(key), dict)})
        self.split_modes(brief)
        became = self.merge_items(brief)
        for pair in filter(lambda p: isinstance(p, dict), _items(brief.get('fits'))):
            link = tuple(became.get(_count(pair.get(side)) or 0) for side in ('item', 'with'))
            if all(link) and link[0] != link[1] and link not in self.bound:
                self.bound.append(link)
        owned = [(n, m) for n, item in enumerate(self.items, 1) for m in item.musts]
        heads = {}
        for _, must in owned:
            heads.setdefault(_words(must.split(':')[0]), must)
        for lookup in _items(brief.get('lookups')):
            text = str(lookup).strip()
            if all(m != text for _, m in owned):
                text = heads.get(_words(text.split(':')[0]), text)
            number = next((n for n, m in owned if m == text), 1)
            if text and (number, text) not in self.refs:
                self.refs.append((number, text))
        for scope in (self.g4_request_refs, self.g4_cond_cut, self.g4_fit_scope, self.g4_ref_scope) if G4_ON else ():
            scope()
        self.unmix()
        if G4_ON:
            self.g4_unmix_words()
        raw = brief.get('budget')
        budget = float(raw) if isinstance(raw, str) and re.fullmatch('\\s*\\d+(\\.\\d+)?\\s*', raw) else raw
        if not isinstance(budget, bool) and isinstance(budget, (int, float)) and budget > 0:
            self.budget = budget
        limit = _count(brief.get('messages'))
        self.msg_limit = limit if limit is not None and limit >= 0 else 3 if self.roles.get('ask') else self.msg_limit
        if G3_ON:
            self.g3_stated_musts()
        if (steps := _count(brief.get('steps'))) is not None and 10 <= steps < self.max_steps:
            self.max_steps = steps
        for entry in filter(lambda e: isinstance(e, dict), _items(brief.get('process'))):
            what, when = (str(entry.get(k) or '').strip() for k in ('step', 'when'))
            if what:
                when = when.lower()
                self.process.append(dict(step=what, when=when if when in ('choose', 'order', 'end') else 'order', messages=max(0, _count(entry.get('messages')) or 0)))
        if self.roles.get('ask'):
            talk = [p['messages'] for p in self.process if p['messages'] and p['when'] != 'choose']
            self.reserve = min(max(talk), self.msg_limit) if talk else 0

    def split_modes(self, brief: dict[str, Any]) -> None:
        buy = self.roles.get('buy')
        if not buy or buy != self.roles.get('refuse') or brief['buy_args'] and brief['refuse_args'] and brief['buy_args'] != brief['refuse_args']:
            return
        ask = f'One store tool, {buy}, either places the order or closes the episode with no purchase; its arguments decide which. Schema: ' + _dump(self.schemas.get(buy)) + '\nReply with exactly ONE JSON object: {"buy_args": the fixed arguments that place the order, "refuse_args": the fixed arguments that close with no purchase} (only the arguments that pick the mode).'
        fixed = self.ask_json(ask, [LIGHT, HEAVY], 1500) or {}
        sold, kept = fixed.get('buy_args'), fixed.get('refuse_args')
        if isinstance(sold, dict) and isinstance(kept, dict) and sold != kept:
            brief['buy_args'], brief['refuse_args'] = sold, kept

    def merge_items(self, brief: dict[str, Any]) -> dict[int, int]:
        for entry in filter(lambda e: isinstance(e, dict), _items(brief.get('items'))):
            amount = _count(entry.get('quantity'))
            wants = list(map(str, filter(None, _items(entry.get('musts')))))
            self.items.append(Item(str(entry.get('name') or 'the product'), str(entry.get('shelf') or ''), amount if amount and amount > 0 else 1, wants))
        head = lambda text: _words(text.split(':')[0])
        clash = lambda a, b: head(a) == head(b) and _words(a.partition(':')[2]) != _words(b.partition(':')[2])
        merged = []
        became = {}
        for old, item in enumerate(self.items, 1):
            shelf = _words(item.shelf)
            twin = next((m for m in merged if item.shelf.strip() and m.qty == item.qty and _words(m.shelf) == shelf and not any(clash(a, b) for a in m.musts for b in item.musts)), None)
            if twin is None:
                merged.append(item)
                became[old] = len(merged)
            else:
                became[old] = 1 + merged.index(twin)
                twin.musts.extend([m for m in item.musts if m not in twin.musts])
        self.items = merged or [Item('the requested product', '', 1, [])]
        return became

    @staticmethod
    def shared_shelf(brief: dict[str, Any]) -> bool:
        shelves = [_words(str(e.get('shelf') or '')) for e in _items(brief.get('items')) if isinstance(e, dict)]
        shelves = [s for s in shelves if s]
        return len(shelves) != len(set(shelves))

    def unmix(self) -> None:
        for number, item in enumerate(self.items, 1):
            pointers = [need for n, need in self.refs if n == number and need in item.musts]
            rest = [m for m in item.musts if m not in pointers]
            if not (pointers and rest):
                continue
            prompt = f'{UNMIX}\n\nREQUEST:\n{self.request}\n\nPRODUCT: {item.name}\nREQUIREMENTS POINTING AT ANOTHER LISTING:\n' + '\n'.join(pointers) + '\nOTHER REQUIREMENTS:\n' + '\n'.join(rest)
            listed = {str(x).strip() for x in _items((self.ask_json(prompt, [HEAVY, LIGHT], 1500) or {}).get('describe_other'))}
            moved = [m for m in rest if m in listed]
            if moved:
                head = pointers[0]
                joined = f"{head} (that listing: {'; '.join(moved)})"
                item.musts = [joined if m == head else m for m in item.musts if m not in moved]
                self.refs = [(n, joined if n == number and need == head else need) for n, need in self.refs]

    def described(self, number: int, need: str) -> bool:
        pointed = {m for _, m in self.refs} | {str(x) for x in _items(self.brief.get('lookups'))}
        if need in pointed:
            return False
        prop, _, value = need.partition(':')
        if not prop.strip():
            return False
        short = self.g4_short_value(need, value) if G4_ON else len(re.findall('[a-z0-9]+', value.lower())) < 4
        if short or re.search('\\b(?:listing|page|shown|other than|unlike|same as)\\b', value, re.I):
            return False
        item = self.items[number - 1]
        for other in self.items:
            if other is not item and {w for w in _stem(other.name) if len(w) >= 4} & _stem(value):
                return False
        cat_key = self.category_key()
        blocks = [_fact_block(record) or {} for record in self.full.values() if not cat_key or self.owns(item, str(record.get(cat_key) or ''))]
        blocks = [block for block in blocks if block]
        keys = {_words(k) for block in blocks for k in block}
        return len(blocks) >= 3 and not any(_stem(k) & _stem(prop) for k in keys)

    def ledger(self) -> str:
        brief = self.brief
        out = []
        label = 'item {}: ' if len(self.items) > 1 else 'item: '
        for number, item in enumerate(self.items, 1):
            live = [m for m in (*item.musts, *item.told) if m not in item.dropped and not self.g5_ghost(number, m)]
            told = list(filter(lambda m: self.described(number, m), live))
            needs = []
            for need in (m for m in live if m not in told):
                if not G4_ON:
                    needs.append(self.g4_text(need) + (f' (the page it points at gives: {self.ref_values[need]})' if need in self.ref_values else ''))
                    continue
                needs.append(self.g4_paired(need) or self.g4_text(need) + self.g4_ref_note(need))
            shelf = f' (store label: {item.shelf})' if item.shelf else ''
            pieces = [label.format(number), item.name, shelf, f", quantity {item.qty}; requirements: {'; '.join(needs) if needs else 'none beyond the kind of product'}"]
            if told:
                pieces.append("; worded the shopper's way, which no listing attribute states (decides nothing): " + '; '.join(told))
            pieces.append(self.g5_ghost_tail(number, item))
            gone = list(dict.fromkeys(item.dropped))
            if gone:
                pieces.append('; no longer required (dropped after the request; hold no listing to it): ' + '; '.join(gone))
            out.append(''.join(pieces))
        if self.budget is not None:
            unit, scope = brief.get('budget_unit') or '', 'for each item' if brief.get('budget_scope') == 'each' else 'in total'
            line = f'budget: at most {self.budget} {unit} {scope}'
            out.append(line.replace('  ', ' '))
        pick = brief.get('pick')
        if pick in ('most', 'least'):
            line = f"pick: the {pick} {brief.get('pick_measure') or ''} among fitting listings"
            out.append(line.replace('  ', ' '))
        else:
            out.append('pick: the cheapest listing that fits (lowest price)' if pick == 'cheapest' else 'pick: any listing that fits everything')
        if brief.get('in_stock_only', True) is not False:
            out.append('in stock only')
        out.extend(f'wish (tie-breaker only): {wish}' for wish in _items(brief.get('wishes')))
        out.extend(f'rule from the request: {rule}' for rule in _items(brief.get('rules')))
        if G4_ON:
            out += self.g4_cond_lines()
        if brief.get('quiet_decline') is True:
            out.append('if nothing fits: end without naming or suggesting any listing')
        moments = {'choose': 'before choosing', 'order': 'at the order (Cairn does it when you check out)', 'end': 'at an ending without a purchase (Cairn does it then)'}
        out.extend(f"step the request asks for, {moments[entry['when']]}: {entry['step']}" for entry in self.process)
        facts = self.facts_tool()
        if facts and (self.roles.get('offer') or self.facts_from.get(facts) is True):
            shown_by = self.page_tools() | {self.roles.get('offer') or ''}
            bare = sorted(t for t in shown_by if t and self.facts_from.get(t) is False)
            pages = sorted(t for t in self.page_tools() if t != facts)
            source = f'listing attributes come from {facts}'
            if bare:
                source += f"; {', '.join(bare)} show none"
            if pages:
                source += f"; a listing's page (what a chain of pages or a page check means) is shown by {' or '.join(pages)}"
            out.append(source)
        return '\n'.join('- ' + line for line in out)

    def status(self) -> str:
        left = self.left()
        closing = left <= self.tail() + 1
        text = f'[Cairn] step {self.step} of {self.max_steps} used, {left} left.'
        if closing:
            text += ' LAST STEPS: once the cart has a line for every item, check out now; end with no purchase only if your search proved some item has no fitting listing (a lack of steps proves nothing of the kind).'
        elif left <= 6 or self.buys == 0 and left <= len(self.items) + 5:
            text += ' Few steps left: set the cart to the chosen lines and check out now.'
        elif self.buys == 0 and left <= 12:
            text += ' Steps are getting scarce: fix your picks, fill the cart and check out within the next few steps.'
        elif self.buys == 0 and not self.cart_touched and self.step >= self.max_steps // 2:
            text += " Half of the steps are gone and nothing is in the cart: put each item's fitting listing in the cart now (the store may still sell one out)."
        if self.clock() >= WIND_DOWN and left > self.tail() + 1:
            text += ' TIME IS ALMOST OUT: set the cart to the chosen lines and check out within two turns; a run that times out earns nothing.'
        lookups = self.g4_lookups(self.unresolved_refs())
        if self.buys == 0 and lookups:
            text += '\n[resolve first: open the listing each of these points to, then every listing its page names; the value comes from the last page] ' + ' | '.join(lookups[:3])
        if self.leads:
            text += '\n[review candidates] ' + ', '.join(self.leads)
        text += f'\n{plan}' if self.bound and self.buys == 0 and (plan := self.fit_plan()) else ''
        text += self.g3_car_note() + self.g3_unkeyed_note()
        self.g3_name_musts()
        if self.notes:
            text += '\n[changes so far] ' + ' | '.join(self.notes[-4:])
        return f'{text}\n[ledger]\n{self.ledger()}'

    def unresolved_refs(self) -> list[str]:
        live = {need for _, need in self.needs_now()}
        return [need for _, need in self.refs if need in live and need not in self.ref_values]

    def ident(self, node: Any, in_list: bool=False, depth: int=0) -> str | None:
        if not isinstance(node, dict) or len(node) < 3:
            return None
        key = self.id_key
        if key and _id_like(node.get(key), True):
            return node[key].strip()
        if in_list or depth == 0 or any(isinstance(v, dict) for v in node.values()):
            found = _learn_id([node])
            if found and ('id' in str(found).lower() or node[found].strip() in self.rows):
                return node[found].strip()
        return None

    def learn_rows(self, node: list[Any]) -> bool:
        rows = [n for n in node if isinstance(n, dict) and len(n) >= 3]
        if not rows or 2 * len(rows) < len(node):
            return False
        if self.id_key and all(_id_like(r.get(self.id_key), True) for r in rows):
            return True
        found = _learn_id(rows)
        if found:
            self.id_key = found
        return bool(found)

    def absorb(self, observation: Any) -> None:
        stack = [(observation, 0, False)]
        while stack:
            node, depth, in_list = stack.pop()
            if depth > 6:
                continue
            if isinstance(node, list):
                rows = self.learn_rows(node)
                stack.extend((value, depth + 1, rows) for value in reversed(node))
                continue
            if not isinstance(node, dict):
                continue
            ident = self.ident(node, in_list, depth)
            if not ident:
                stack.extend((value, depth + 1, False) for value in reversed(list(node.values())))
                continue
            if ident not in self.rows:
                self.seen_order.append(ident)
                self.rows[ident] = {}
            old = self.rows[ident]
            if any(old.get(k) is True and v is False for k, v in node.items()):
                self.unavailable.add(ident)
            elif any(old.get(k) is False and v is True for k, v in node.items()):
                self.unavailable.discard(ident)
            old.update(node)
            if _fact_block(node):
                self.full[ident] = dict(old)
            elif ident in self.full:
                self.full[ident].update(node)

    def labels(self) -> set[str]:
        found = set()
        stack = [(schema, 0) for schema in self.schemas.values()][::-1]
        while stack:
            schema, depth = stack.pop()
            if depth > 6 or not isinstance(schema, dict):
                continue
            found.update(option.strip().lower() for option in schema.get('enum') or [] if isinstance(option, str))
            stack.extend((value, depth + 1) for value in reversed(list(schema.values())) if isinstance(value, dict))
        return found

    def category_key(self) -> str | None:
        counts = {}
        present = {}
        for row in self.rows.values():
            for key, value in row.items():
                if isinstance(value, str) and 0 < len(value) <= 40 and not re.search('\\d{3}', value):
                    counts.setdefault(key, set()).add(value)
                    present[key] = present.get(key, 0) + 1
        floor = 0.8 * max(1, len(self.rows))
        known = self.labels()
        scored = []
        for key, values in counts.items():
            if present[key] >= floor and len(values) <= 40:
                listed = sum(v.strip().lower() in known for v in values) / len(values)
                mean = sum(map(len, values)) / len(values)
                scored.append(((-listed, len(values), -present[key], -mean), key))
        return min(scored, key=lambda pair: pair[0])[1] if scored else None

    @staticmethod
    def twins(name: str, spec: dict[str, Any], other: str, slot: dict[str, Any]) -> bool:
        a, b = set(name.split()), set(other.split())
        if not (a and b and a & b):
            return False
        mine, theirs = spec['plain'], slot['plain']
        both = [i for i in mine if i in theirs and mine[i].strip() and theirs[i].strip()]
        same = 0
        for i in both:
            x, y = mine[i], theirs[i]
            wx, wy = sorted((re.findall('[a-z0-9]+', x.lower()), re.findall('[a-z0-9]+', y.lower())), key=len)
            if x == y or wx and set(wx) <= set(wy) and len(wy) <= 2 * len(wx) + 2:
                same += 1
        if not a <= b and not b <= a:
            return len(both) >= 2 and same == len(both)
        return same * 2 > len(both) if both else bool(set(spec['values']) & set(slot['values']) - {''})

    def tool_spec(self, tool: str | None) -> tuple[dict[str, Any], dict[str, Any], list[str]]:
        schema = self.schemas.get(tool or '') or {}
        return (schema, schema.get('properties') or {}, schema.get('required') or [])

    def text_params(self, props: dict[str, Any], pattern: str | None=None) -> list[str]:
        return [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and 'enum' not in v and (pattern is None or re.search(pattern, _snake(k), re.I))]

    def choice_params(self, props: dict[str, Any]) -> dict[str, list[Any]]:
        return {k: v['enum'] for k, v in props.items() if isinstance(v, dict) and isinstance(v.get('enum'), list) and len(v['enum']) >= 2}

    def single_target(self, tool: str | None) -> str | None:
        _, props, required = self.tool_spec(tool)
        texts = self.text_params(props)
        target = next(filter(texts.__contains__, required), None)
        if target is None and len(texts) == 1:
            target = texts[0]
        return target if tool and target and all(k == target for k in required) else None

    def price_of(self, ident: str) -> float | None:
        if not self.price_key:
            return None
        value = (self.rows.get(ident) or {}).get(self.price_key)
        number = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
        if isinstance(value, dict):
            value = next(filter(number, value.values()), None)
        if isinstance(value, str):
            figure = re.fullmatch('\\s*[^\\d\\s]{0,3}\\s?(\\d[\\d,]*(?:\\.\\d+)?)\\s*[A-Za-z]{0,6}\\.?\\s*', value)
            value = float(figure.group(1).replace(',', '')) if figure else None
        return float(value) if number(value) else None

    def buyable(self, ident: str) -> bool:
        if self.sold_out(ident):
            return False
        value = (self.rows.get(ident) or {}).get(self.stock_key) if self.stock_key else None
        if value is False:
            return False
        if isinstance(value, str):
            return not re.search(STOCK_OUT, value.strip(), re.I)
        return isinstance(value, bool) or not isinstance(value, (int, float)) or not value <= 0

    def records_in(self, observation: Any) -> list[tuple[str, dict[str, Any]]]:
        listed = lambda values: [(i, r) for r in values if isinstance(r, dict) for i in [self.ident(r, True)] if i]
        if isinstance(observation, list):
            return listed(observation)
        if not isinstance(observation, dict):
            return []
        ident = self.ident(observation)
        if ident:
            return [(ident, observation)]
        found = []
        for value in observation.values():
            if isinstance(value, list):
                found += listed(value)
            elif isinstance(value, dict):
                inner = self.ident(value, False, 1)
                found += [(inner, value)] if inner else [pair for v in value.values() if isinstance(v, list) for pair in listed(v)]
        return found

    def note_view(self, name: str, observation: Any) -> None:
        self.g6_note_view(name, observation)
        for ident, record in self.records_in(observation):
            self.tool_keys.setdefault(name, set()).update(record)
            version, have = self.view_keys.get(ident, (-1, set()))
            base = have if version == self.version else set()
            self.view_keys[ident] = (self.version, base | set(record))

    def shown_already(self, name: str, ident: str) -> bool:
        keys = self.tool_keys.get(name)
        if not keys or ident in self.gone:
            return False
        version, have = self.view_keys.get(ident, (-1, set()))
        return version == self.version and keys <= have

    def read_shape(self, name: str, observation: Any) -> dict[str, Any] | None:
        if name in self.shapes:
            return self.shapes[name]
        if not isinstance(observation, dict):
            return None
        lists = [k for k, v in observation.items() if isinstance(v, list) and len(v) > 1 and all(map(lambda r: isinstance(r, dict), v))]
        if not lists:
            return None
        self.shapes[name] = None
        sample = {k: (v[:3] if k in lists else v) for k, v in observation.items()}
        schema = self.schemas.get(name) or {}
        prompt = f'{SHAPE}\n\nTOOL: {name} | parameters: {_dump(schema)}\n\nRESULT (first rows only):\n' + _dump(_clip(sample, 120))[:4000]
        got = self.ask_json(prompt, [LIGHT, HEAVY], 2500) or {}
        rows = got.get('rows')
        if not rows or rows not in lists:
            return None
        first = observation[rows][0]
        props = schema.get('properties') or {}
        shape = {'rows': rows}
        for field, where in (('count', observation), ('next', observation), ('next_arg', props), ('price', first), ('stock', first)):
            key = got.get(field)
            shape[field] = key if isinstance(key, str) and key in where else None
        counted = observation.get(shape['count']) if shape['count'] else None
        if shape['count'] and (isinstance(counted, bool) or not isinstance(counted, int)):
            shape['count'] = None
        if not shape['next_arg']:
            shape['next_arg'] = self.g5_page_arg(name, observation, shape)
        self.shapes[name] = shape
        self.price_key, self.stock_key = self.price_key or shape['price'], self.stock_key or shape['stock']
        return shape

    def paging(self, name: str, observation: Any) -> tuple[int, int, str, Any] | None:
        observation = self.g5_unwrap(name, observation) or observation
        shape = self.read_shape(name, observation)
        if not (shape and shape['count'] and shape['next'] and shape['next_arg']) or not isinstance(observation, dict):
            return None
        rows, count, value = (observation.get(shape[k]) for k in ('rows', 'count', 'next'))
        whole = lambda v: isinstance(v, int) and not isinstance(v, bool)
        if not (isinstance(rows, list) and rows and whole(count)):
            return None
        if value is not None and (isinstance(value, bool) or not isinstance(value, (str, int))):
            return None
        return (count, len(rows), shape['next_arg'], value)

    def price_sorted(self, observation: Any) -> bool:
        prices = [self.price_of(i) for i, _ in self.records_in(observation)]
        if len(prices) < 3 or None in prices:
            return False
        return all(map(lambda a, b: a <= b, prices, prices[1:]))

    def more_pages(self, name: str, args: dict[str, Any], observation: Any) -> str:
        self.paged_obs = []
        pick = self.brief.get('pick')
        if pick not in ('cheapest', 'most', 'least') or not (plan := self.paging(name, observation)):
            return ''
        count, shown, param, value = plan
        given = args.get(param)
        numeric = isinstance(given, int) and not isinstance(given, bool)
        if (given not in (None, 0, 1) if numeric else bool(str(given or '').strip())) or value is None or count <= shown:
            return ''
        if ceiling := self.g2_ceiling(name, args, observation, plan):
            return ceiling
        if pick == 'cheapest' and self.price_sorted(observation):
            return ''
        pages = (count - 1) // shown
        if whole := self.g2_whole_pool(name, args, observation, plan, pages):
            return whole
        spare = self.left() - self.tail()
        if pages > 2 and self.pages_read + 2 <= AUTO_PAGES and spare - 2 >= 12:
            pages = 2
        if pages > 2 or self.pages_read + pages > AUTO_PAGES or spare - pages < 12:
            return f"\n[Cairn] {count} listings match this search but only {shown} were shown, unsorted by price. Every fitting listing counts for the pick: narrow the words (use the requirement's value) or turn the page with {param}={_dump(value)}." + self.shelf_hint(name, args)
        texts = []
        while len(texts) < pages:
            call = self.shape_call(name, {**args, param: value})
            reply = None if call is None else self.act(name, call)
            if reply is None or self.finished:
                break
            self.pages_read += 1
            seen = reply.get('observation')
            self.observe(name, seen)
            self.paged_obs.append(seen)
            body = self.show(seen)
            self.read_cache[name + _dump(call)] = (self.version, self.step, body)
            texts.append(f'{param}={_dump(value)}: {body}')
            if (value := (self.paging(name, seen) or (None,) * 4)[3]) is None:
                break
        if not texts:
            return ''
        rest = '' if value is None else f"\n[Cairn] Cairn has read {shown * (len(texts) + 1)} rows of the {count} matching listings; to see the others, narrow the search with the requirement's value or keep paging." + self.shelf_hint(name, args)
        return '\n[Cairn read the next pages of this search itself, one step a page]\n' + '\n'.join(texts) + rest

    def cap_ignored(self, name: str, args: dict[str, Any], observation: Any) -> str:
        props = self.tool_spec(name)[1]
        limits = self.cap_keys(name)
        only = limits[:1] if len(limits) == 1 else []
        numeric = [k for k, v in args.items() if k in props and not isinstance(v, bool) and isinstance(v, (int, float))]
        caps = []
        for k in numeric:
            about = props[k].get('description') if isinstance(props[k], dict) else ''
            if k in only or re.search('price|cost|amount|budget|spend|money', f"{k} {about or ''}", re.I) and re.search('max|most|under|below|limit|cap|upto|up_to', k, re.I):
                caps.append(k)
        if not (caps and self.price_key):
            return ''
        first = min(caps, key=args.__getitem__)
        cap = args[first]
        over = sum((self.price_of(i) or 0) > cap for i, _ in self.records_in(observation))
        if not over:
            return ''
        others = {}
        for k, v in args.items():
            if isinstance(v, str) and isinstance(choices := (props.get(k) or {}).get('enum'), list):
                others[k] = [o for o in choices if o != v]
        swaps = [f'{k}={_dump(o[0])}' for k, o in others.items() if o]
        plan = self.cap_template()
        shelf = f', {plan[2]}=the category name as listings spell it' if plan and plan[0] == name and not str(args.get(plan[2]) or '').strip() else ''
        hint = f"; list the category with {', '.join(swaps)}{shelf} and the same {first} to see only cheaper listings" if swaps else ''
        return f'\n[Cairn] This search did not apply {first}={cap:g}: {over} of its rows cost more{hint}.'

    def shelf_hint(self, name: str, args: dict[str, Any]) -> str:
        plan = self.cap_template() if self.brief.get('pick') == 'cheapest' else None
        if not plan or plan[0] != name or str(args.get(plan[2]) or '').strip():
            return ''
        tool, base, shelf, cap = plan
        cat_key = self.category_key()
        tags = [str(r.get(cat_key)) for r in self.rows.values() if cat_key and r.get(cat_key)]
        names = sorted(set(tags), key=lambda t: (-tags.count(t), t))[:3]
        spelled = f" (listings give it in {cat_key}, e.g. {', '.join(map(_dump, names))})" if names else ''
        fixed = ''.join(f'{k}={_dump(v)}, ' for k, v in base.items())
        return f" A quicker road to the cheapest: list the whole category with {tool} ({fixed}{shelf}=the category name as the store spells it{spelled}, {cap}=a price ceiling), then keep lowering {cap} under the cheapest fitting price seen until few rows are left."

    def cheapest_here(self, observations: list[Any]) -> str:
        if self.brief.get('pick') != 'cheapest' or not self.price_key:
            return ''
        found = {i for seen in observations for i, _ in self.records_in(seen)}
        rows = sorted((self.price_of(i), i) for i in found if self.buyable(i) and self.price_of(i) is not None)
        if len(rows) < 2:
            return ''
        return '\n[Cairn] buyable rows here, cheapest first: ' + ', '.join(f'{i} ({p:g})' for p, i in rows[:6])

    def wider_hold(self) -> str:
        floor = (G2_WIDER_LEFT if self.g2_swept else 14) + 2 * len(self.items)
        if self.wider_held or self.brief.get('pick') != 'cheapest' or self.left() < floor:
            return ''
        self.wider_held = True
        lines = [f'{i} at {p:g}' for i in self.cart_ids() for p in [self.price_of(i)] if p is not None]
        listed = f" ({'; '.join(lines)})" if lines else ''
        return f"Not run yet (no step used). {self.left()} steps remain and the pick is the cheapest. A search may read only part of each listing, so a requirement's value finds only some fitting listings, and rows arrive in no price order. Before checking out, run a few more searches per item under other names for the product (its plain one-word name, synonyms, words from fitting titles already seen) and look only at buyable rows priced under the cart's line{listed}; read the attributes of the cheapest of those, swap in any that fits, then check out."

    def note_facts(self, tool: str, shown: bool) -> None:
        if shown:
            self.facts_from[tool] = True
        elif self.facts_from.get(tool) is not True:
            count = self.bare_pages[tool] = self.bare_pages.get(tool, 0) + 1
            if count >= 2:
                self.facts_from[tool] = False

    def lists_things(self, tool: str) -> bool:
        target = _snake(self.single_target(tool) or '')
        return any(re.search(p, target, re.I) for p in (SHELF_ARG, QUERY_WORDS)) or tool in self.shapes

    def fill_facts(self, ids: list[str], keep: int) -> list[str]:
        tool = self.facts_tool()
        target = self.single_target(tool)
        direct = bool(tool and target)
        if not direct and self.compare_facts() is not True:
            return []
        texts = []
        wanted = [i for i in ids if i in self.rows and i not in self.full and not self.sold_out(i)]
        side, many = self.roles.get('compare'), self.compare_target()
        unread = []
        while side and many and self.compare_facts() is True and len(wanted) >= 2 and self.left() > keep and not (self.finished or self.rushed()):
            room = self.compare_room()
            batch, wanted = wanted[:room], wanted[room:]
            call = self.shape_call(side, {many: batch})
            ok, seen = (False, None) if call is None else self.fetch_seen(side, call)
            if not ok:
                wanted[:0] = batch
                break
            self.note_view(side, seen)
            rows = self.records_in(seen)
            texts.extend(f'{ident}: {self.show(record)[:1500]}' for ident, record in rows)
            if rows:
                self.compare_ok = max(self.compare_ok, len(rows))
                unread.extend(i for i in batch if i not in self.full)
                continue
            self.compare_bad = min(self.compare_bad or 999, len(batch))
            wanted[:0] = batch
            if len(batch) <= self.compare_room():
                break
        for ident in [*unread, *wanted] if direct else ():
            if self.left() <= keep or self.finished or self.facts_from.get(tool) is False or self.rushed():
                break
            if (tool, ident) in self.factless:
                continue
            call = self.shape_call(tool, {target: ident})
            ok, seen = (False, None) if call is None else self.fetch_seen(tool, call)
            if not ok:
                break
            self.note_view(tool, seen)
            if isinstance(seen, dict) and self.ident(seen):
                self.note_facts(tool, bool(_fact_block(seen)))
            texts.append(f'{ident}: {self.show(seen)[:1500]}')
        return texts

    def show_links(self, ids: list[str], keep: int) -> None:
        plan = self.value_template()
        if not plan or len(self.items) < 2 and len(ids) < 2:
            return
        tool, base, field = plan
        for ident in ids:
            marks = self.fit_index()['marks']
            code = (marks.get(ident) or {}).get('more')
            if not code or code in self.link_tried or code in (mark.get('own') for mark in marks.values()):
                continue
            if self.left() <= keep or self.finished or self.rushed():
                return
            self.link_tried.add(code)
            call = self.shape_call(tool, {**base, field: code})
            if call is None or not self.fetch_seen(tool, call)[0]:
                return
            owned = [i for i, mark in self.fit_index()['marks'].items() if mark.get('own') == code]
            self.fill_facts(owned, max(keep, self.tail() + 6))

    def cap_template(self) -> tuple[str, dict[str, Any], str, str] | None:
        for tool, schema in self.schemas.items():
            props = (schema or {}).get('properties') or {}
            caps = self.cap_keys(tool)
            shelves = self.text_params(props, SHELF_ARG)
            if len(caps) == 1 == len(shelves):
                base = self.cap_base(tool, (schema or {}).get('required') or [], props, caps[0], shelves[0])
                return None if base is None else (tool, base, shelves[0], caps[0])
        return None

    def cap_base(self, tool: str, required: list[str], props: dict[str, Any], cap: str, shelf: str) -> dict[str, Any] | None:
        learned = [(dict(mode), held) for (key, mode), held in self.cap_modes(tool).items() if key == cap]
        enums = self.choice_params(props)
        single = len(enums) == 1 and next(iter(enums)) in required
        worded = lambda k, v: isinstance(v, str) and bool(v.strip()) and bool(re.search(QUERY_WORDS, _snake(k), re.I))
        free_text = lambda a: any(k != shelf and not (isinstance(props.get(k), dict) and 'enum' in props[k]) and worded(k, v) for k, v in a.items())
        base = {}
        for key, options in enums.items():
            kept = [mode[key] for mode, held in learned if held and key in mode]
            pick = kept[0] if kept else None
            if pick is None:
                recent = [a[key] for a in self.searched[::-1] if shelf in a and key in a and not free_text(a)]
                listing = list(filter(lambda o: isinstance(o, str) and re.search(LIST_MODE, o, re.I), options))
                said = set(a[key] for a in self.searched if key in a and any(worded(k, v) for k, v in a.items()))
                unsaid = [o for o in options if o not in said]
                pick = recent[0] if recent else None
                if pick is None:
                    pick = listing[0] if len(listing) == 1 else unsaid[0] if single and said and len(unsaid) == 1 else None
            spoiled = set(mode[key] for mode, held in learned if key in mode and not held) if single else set()
            if spoiled and (pick is None or pick in spoiled):
                left = [o for o in options if o not in spoiled]
                pick = left[0] if len(left) == 1 else None
            if pick is None:
                return None
            base[key] = pick
        return base

    def cap_modes(self, tool: str) -> dict[tuple[str, tuple[tuple[str, Any], ...]], bool]:
        props = (self.schemas.get(tool) or {}).get('properties') or {}
        cat_key = self.category_key()
        shelf_of = lambda row: str(row.get(cat_key) or '').strip().lower() if cat_key else ''
        prices = {}
        for ident, row in self.rows.items():
            if (price := self.price_of(ident)) is not None:
                prices.setdefault(shelf_of(row), []).append(price)
        out = {}
        for mark, (name, args) in self.read_args.items():
            rows = [i for i, _ in self.records_in(self.read_calls.get(mark))] if name == tool else []
            shown = list(map(self.price_of, rows))
            if not rows or None in shown:
                continue
            mode = tuple(sorted((k, v) for k, v in args.items() if isinstance(props.get(k), dict) and isinstance(props[k].get('enum'), list) and isinstance(v, (str, int, float))))
            pool = [p for label in ({shelf_of(self.rows.get(i) or {}) for i in rows} if cat_key else ()) for p in prices.get(label, [])]
            top = max(shown)
            for key, value in args.items():
                if key in props and not isinstance(value, bool) and isinstance(value, (int, float)):
                    slot = (key, mode)
                    if top > value:
                        out[slot] = False
                    elif pool and out.get(slot) is not False and (sum(p <= value for p in pool) / len(pool)) ** len(rows) < CAP_CHANCE:
                        out[slot] = True
        return out

    def cap_keys(self, tool: str) -> list[str]:
        props = self.tool_spec(tool)[1]
        numbers = []
        for k, v in props.items():
            if isinstance(v, dict) and set(_kinds(v)) & {'integer', 'number'} and not (re.search(CAP_NOT, k, re.I) or re.search(CAP_LOW, _snake(k), re.I)):
                numbers.append(k)
        held = set(key for (key, _), ok in self.cap_modes(tool).items() if ok)
        flag = lambda pattern: [k for k in numbers if re.search(pattern, _snake(k), re.I)]
        named, priced = flag(CAP_ARG), flag(CAP_PRICED)
        for group in ([k for k in numbers if k in held], [k for k in named if k in priced], priced, named):
            if group:
                return group
        return []

    def list_below(self, cart: list[str]) -> None:
        plan, cat_key = self.cap_template(), self.category_key()
        if not (plan and cat_key):
            return
        for line in cart:
            price = self.price_of(line)
            label = self.shelf_label(line, cat_key)
            if price is None or price < 2 or not label or (line, price, 'below') in self.capped:
                continue
            self.capped.add((line, price, 'below'))
            if not self.walk_below(plan, label, price):
                return

    def walk_below(self, plan: tuple[str, dict[str, Any], str, str], label: str, price: float) -> bool:
        tool, base, shelf, cap = plan
        under = lambda x: int(x) - 1 if float(x).is_integer() else int(x)
        limit, tried = under(price), set()
        for _ in range(WALK_CALLS):
            floor = self.tail() + (WALK_ROOM if tried else 7)
            if self.left() <= floor or self.finished or self.rushed():
                return False
            if limit in tried or limit < 1:
                return True
            tried.add(limit)
            call = self.shape_call(tool, {**base, shelf: label, cap: limit})
            ok, seen = (False, None) if call is None else self.fetch_seen(tool, call)
            if not ok:
                return False
            rows, page = self.records_in(seen), self.paging(tool, seen)
            dear = any((self.price_of(i) or 0) > limit for i, _ in rows)
            if dear or not rows or not page or page[0] <= page[1] or self.price_sorted(seen):
                return True
            if page[0] <= 2 * page[1]:
                more = None if page[3] is None else self.shape_call(tool, {**call, page[2]: page[3]})
                if more is not None and self.left() > self.tail() + 7 and not self.rushed():
                    self.fetch_seen(tool, more)
                return True
            prices = [p for p in map(self.price_of, (i for i, _ in rows)) if p is not None]
            if not prices:
                return True
            limit = under(min(prices))
        return True

    def cheaper_rows(self) -> list[str]:
        if self.brief.get('pick') != 'cheapest':
            return []
        mark = f'{self.cart_mark()}#{self.version}'
        cat_key = self.category_key()
        if not cat_key or mark in self.cheaper_marks:
            return []
        self.cheaper_marks.add(mark)
        cart = self.cart_ids()
        self.g2_list_cheaper(cart)
        self.list_below(cart)
        room = self.compare_room() if self.compare_facts() is True else 0
        picks = []
        for line in cart:
            pool = self.cheaper_pool(cart, line, cat_key)
            if pool is None:
                continue
            lowest = next(([i] for i in pool if i in self.value_rows), [])
            ordered = lowest + [i for i in pool if i not in lowest]
            pool = self.g2_fit_first(line, ordered) or ordered
            picks += [i for i in pool[:room or 2] if i not in picks]
        opens = room * len(cart) if room else min(6, CHEAPER_OPENS * max(1, len(cart)))
        return self.fill_facts(picks[:opens], self.g6_cheaper_keep())

    def cheaper_pool(self, cart: list[str], line: str, cat_key: str | None) -> list[str] | None:
        price = self.price_of(line)
        shelf = lambda i: self.shelf_label(i, cat_key).strip().lower() if cat_key else ''
        kind = shelf(line)
        if price is None or not kind:
            return None
        pool = [i for i in self.seen_order if i not in cart and i not in self.full and self.buyable(i) and shelf(i) == kind and self.price_or_inf(i) < price]
        return sorted(pool, key=lambda i: self.price_of(i) or 0.0)

    @_soft('')
    def below_cart(self) -> str:
        cat_key = self.category_key()
        cart = self.cart_ids()
        shown = [f'{i} at {self.price_of(i):g}' for line in cart for i in (self.cheaper_pool(cart, line, cat_key) or [])[:CHEAPER_SHOWN]]
        return 'Still unread and below a cart line: ' + ', '.join(shown) + '.' if shown else ''

    def title_key(self) -> str | None:
        cat_key = self.category_key()
        words = {}
        hits = {}
        chars = {}
        distinct = {}
        for row in self.rows.values():
            for key, value in row.items():
                if key == cat_key or not isinstance(value, str) or len(value) > TITLE_CHARS:
                    continue
                words[key] = words.get(key, 0) + len(value.split())
                hits[key] = hits.get(key, 0) + 1
                chars[key] = chars.get(key, 0) + len(value)
                distinct.setdefault(key, set()).add(value)
        kept = [(chars[k] / n, k, len(distinct[k])) for k, n in hits.items() if 5 * n >= 4 * len(self.rows) and words[k] >= 2 * n and 2 * len(distinct[k]) >= n]
        most = max((d for _, _, d in kept), default=0)
        ranked = sorted((mean, key) for mean, key, d in kept if 10 * d >= 9 * most)
        return ranked[0][1] if ranked else None

    def hunt_words(self, number: int) -> tuple[str, list[str]]:
        cat_key = self.category_key()
        item = self.items[number - 1]
        title = self.title_key()
        owned = lambda record: self.owns(item, str(record.get(cat_key) or ''))
        mine = list(filter(owned, self.rows.values())) if cat_key else []
        labels = [str(row.get(cat_key) or '') for row in mine]
        names = [str(row.get(title) or '') for row in mine] if title else []
        for record in filter(owned, self.full.values()) if cat_key else ():
            values = (_fact_block(record) or {}).values()
            names.append(' '.join(str(v) for v in values if isinstance(v, str) and len(v) <= HUNT_VALUE_CHARS))
        others = set(re.findall('[a-z]{4,}', ' '.join(f'{o.shelf or ""} {o.name}'.lower() for n, o in enumerate(self.items, 1) if n != number)))
        label = (max(labels, key=labels.count) if labels else item.shelf or item.name).lower()
        nouns = [w for w in re.findall('[a-z]{4,}', label) if w not in others]
        noun = max(nouns, key=len) if nouns and number not in self.hunt_no_noun else ''
        if not names:
            return (noun, [])
        counts = {}
        for name in names:
            for word in set(w.lower() for w in re.findall("[A-Za-z][A-Za-z'-]{2,}", name)):
                counts[word] = counts.get(word, 0) + 1
        own = _roots(item.shelf or '') | _roots(item.name)
        ceiling = max(2, int(len(names) * HUNT_COMMON))
        picked = [w for w, n in counts.items() if 2 <= n <= ceiling and w != noun and (roots := _roots(w)) and not roots & own]
        return (noun, sorted(picked, key=lambda w: (-counts[w], w)))

    def rows_of_item(self, number: int) -> int:
        cat_key = self.category_key()
        item = self.items[number - 1]
        return sum((1 for row in self.rows.values() if not cat_key or self.owns(item, str(row.get(cat_key) or ''))))

    @_soft('')
    def hunt_cheaper(self) -> str:
        self.g2_pool_finish()
        mark = _dump([self.needs_now(), self.budget, sorted(self.gone)])
        if self.hunts >= HUNT_ROUNDS or self.hunt_mark == mark or self.brief.get('pick') != 'cheapest':
            return ''
        plan = self.value_template()
        if not (plan and self.price_key) or self.clock() > HUNT_BY:
            return ''
        room = min(HUNT_STEPS, self.left() - self.tail() - HUNT_KEEP - 2 * len(self.items))
        if room < 3:
            return ''
        self.hunts += 1
        self.hunt_mark = mark
        tool, base, field = plan
        share = max(3, room // max(1, len(self.items)))
        spent = 0
        fresh = self.g2_unread_first(tool, room)
        for number in range(1, len(self.items) + 1):
            if spent >= room or self.finished:
                break
            used, gained = self.hunt_item(number, tool, base, field, min(share, room - spent))
            spent, fresh = spent + used, fresh + gained
        if not spent:
            return ''
        self.wider_held = True
        return f'Cairn spent {spent} steps on further lowest-price searches (one step per search), which turned up {fresh} new rows.'

    def hunt_item(self, number: int, tool: str, base: dict[str, Any], field: str, room: int) -> tuple[int, int]:
        tried = self.hunt_tried.setdefault(number, set())
        noun = self.hunt_words(number)[0]
        values = [value for value, _ in self.value_words(number)]
        forms = self.value_forms(number)
        tally = dict(spent=0, gained=0, idle=0, issued=False, refused=False)
        late = HUNT_BY + HUNT_GRACE

        def run(query: str, whole: bool=True) -> bool:
            tried.add(query.lower())
            args = self.shape_call(tool, {**base, field: query})
            tally['refused'] |= args is None
            if args is None or tally['spent'] >= room or self.finished:
                return False
            tally['issued'] = True
            low = query.lower()
            holds = whole and bool(values) and all(any(f.lower() in low for f in [v, *forms.get(v, [])]) for v in values)
            found, walked = False, set()
            while not self.finished and self.clock() <= late:
                mark = self.call_mark(tool, args)
                if mark in walked:
                    break
                walked.add(mark)
                if mark in self.read_calls:
                    seen, new = self.read_calls[mark], HUNT_PAGE_NEW
                elif tally['spent'] >= room:
                    break
                else:
                    before = self.rows_of_item(number)
                    reply = self.act(tool, args)
                    tally['spent'] += 1
                    if reply is None:
                        break
                    seen = reply.get('observation')
                    self.observe(tool, seen)
                    new = self.rows_of_item(number) - before
                    tally['gained'] += new
                    tally['idle'] = tally['idle'] + 1 if new == 0 else 0
                rows = self.records_in(seen)
                found |= bool(rows)
                if holds:
                    self.value_rows.update(i for i, _ in rows)
                tally['spent'] += self.g2_size_first(number, tool, base, field, query, values, forms, rows, room - tally['spent'], tried)
                page = self.paging(tool, seen)
                if not page or page[3] is None or new < self.g2_page_new() and page[0] > HUNT_WHOLE:
                    break
                args = self.shape_call(tool, {**args, page[2]: page[3]})
                if args is None:
                    break
            return found
        halted = lambda: tally['spent'] >= room or tally['refused'] or self.finished
        key = (number, tuple(values))
        stem = self.hunt_stem.get(key)
        if stem is None:
            tries = [' '.join(values + [noun]).strip(), ' '.join(values)] if values else []
            if len(values) >= 2:
                tries.append(' '.join(values[:-1] + [noun]).strip())
            tries += [noun] if noun else []
            stem = ''
            for query in dict.fromkeys(self.g2_tries(number, values, noun, tries) or tries):
                tally['issued'] = False
                if run(query):
                    stem = query
                    break
                if not tally['issued']:
                    return (tally['spent'], tally['gained'])
                if query == noun:
                    self.hunt_no_noun.add(number)
                    noun = ''
            self.hunt_stem[key] = stem
        if stem and not tally['refused']:
            used, more = self.g2_hunt_more(number, tool, base, field, room - tally['spent'], stem, values, forms, tried)
            tally['spent'] += used
            tally['gained'] += more
        tail = [noun] if noun and (not stem or noun in stem.split()) else []
        idle_before = tally['idle']
        swapped = [' '.join([*values[:i], form, *values[i + 1:], *tail]) for i, value in enumerate(values) for form in forms.get(value, [])]
        for query in swapped[:HUNT_FORMS]:
            if halted():
                break
            if query.lower() not in tried:
                run(query)
        floors = self.floor_values(number) if values else set()
        rest = [v for v in values if v not in floors]
        loose = [' '.join([(forms.get(v) or [v])[0] for v in rest] + tail), ' '.join(rest + tail)] if rest and len(rest) < len(values) else []
        for query in dict.fromkeys(loose):
            if halted():
                break
            if query.lower() not in tried:
                run(query, False)
        tally['idle'] = idle_before
        while not halted() and tally['idle'] < HUNT_IDLE and self.clock() <= late:
            words = [w for w in self.hunt_words(number)[1] if f'{w} {stem}'.strip().lower() not in tried and w not in stem.lower().split()]
            words = self.g2_sizes_next(number, stem, tried) + ([] if self.g2_narrow else words)
            if not words:
                break
            run(f'{words[0]} {stem}'.strip())
        return (tally['spent'], tally['gained'])

    @_soft(list)
    def hunt_fits(self) -> list[str]:
        if self.fit_hunted or self.clock() > HUNT_BY or not (plan := self.value_template()):
            return []
        keep = 1 + len(self.items) + self.tail()
        if (spare := self.left() - keep) < 3:
            return []
        self.fit_hunted = True
        tool, base, field = plan
        cat_key = self.category_key()
        label_of = lambda i: self.shelf_label(i, cat_key)
        held = list(map(label_of, self.held_ids())) if cat_key else []
        everyone = range(1, len(self.items) + 1)
        numbers = [n for n in everyone if all(not self.owns(self.items[n - 1], label) for label in held)] or list(everyone)
        wanted = dict((n, set(w for value, _ in self.value_words(n) for w in _value_tokens(value))) for n in numbers)
        self.unread_pages(tool, wanted, min(FIT_PAGES, spare // 2))
        room = min(HUNT_STEPS, self.left() - self.tail() - HUNT_KEEP)
        if room >= 3 and not self.fit_queries(numbers, tool, base, field, room):
            return []
        cap = self.budget if isinstance(self.budget, (int, float)) else None
        picks = []
        for number in numbers:
            item, words = self.items[number - 1], wanted.get(number) or set()
            pool = [i for i in self.seen_order if i not in self.full]
            pool = [i for i in pool if self.buyable(i) and (not cat_key or self.owns(item, label_of(i)))]
            pool = [i for i in pool if cap is None or (self.price_of(i) or 0) <= cap]
            score = {i: len(words & _text_words(_dump(self.rows.get(i) or {}))) for i in pool}
            pool.sort(key=lambda i: (-score[i], self.price_or_inf(i)))
            picks += self.g6_phrase_rank(number, pool)[:HUNT_FIT_OPENS]
        read = []
        late = HUNT_BY + HUNT_GRACE
        for start in range(0, len(picks), HUNT_FIT_OPENS):
            if self.clock() > late:
                break
            read += self.fill_facts(picks[start:start + HUNT_FIT_OPENS], keep)
        return self.g6_fit_read(read)

    def fit_queries(self, numbers: list[int], tool: str, base: dict[str, Any], field: str, room: int) -> bool:
        share = max(2, room // max(1, len(numbers)))
        spent = 0
        for number in numbers:
            values = [v for v, _ in self.value_words(number)]
            noun, words = self.hunt_words(number)
            joined = [f'{v} {noun}'.strip() for v in values]
            tries = [f'{family} {value} {noun}'.strip() for family in self.series_for(number) for value in values[:1] or ['']]
            tries += joined + (values if noun else []) + [f'{w} {noun}'.strip() for w in words[:HUNT_FIT_WORDS]] + ([noun] if noun else [])
            used = 0
            for query in dict.fromkeys(self.g6_floor_tries(number, tries, joined)):
                if spent >= room or used >= share or self.finished or self.clock() > HUNT_BY + HUNT_GRACE:
                    break
                call = self.shape_call(tool, {**base, field: query})
                if call is None:
                    continue
                spent, used = spent + 1, used + 1
                if not self.fetch_seen(tool, call)[0]:
                    return False
        return True

    def held_ids(self) -> list[str]:
        return [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]

    def price_or_inf(self, ident: str) -> float:
        price = self.price_of(ident)
        return float('inf') if price is None else price

    def unread_pages(self, tool: str, wanted: dict[int, set[str]], room: int) -> int:
        spent = 0
        cat_key = self.category_key()
        share = max(1, room // max(1, len(wanted)))
        rounds = [(limit, number, words) for limit in (share, room) for number, words in wanted.items()]
        for limit, number, words in rounds:
            stop = min(room, spent + limit)
            for mark, (name, args) in list(self.read_args.items()):
                if name != tool or not words & _text_words(' '.join(v for v in args.values() if isinstance(v, str)).lower()):
                    continue
                seen = self.read_calls[mark]
                owners = set(map(lambda pair: self.owner_of(str(pair[1].get(cat_key) or '')), self.records_in(seen))) if cat_key else set()
                if owners and not owners & {0, number}:
                    continue
                call, walked = args, {mark}
                while spent < stop and not self.finished:
                    page = self.paging(tool, seen)
                    call = self.shape_call(tool, {**call, page[2]: page[3]}) if page and page[3] is not None else None
                    now = None if call is None else self.call_mark(tool, call)
                    if now is None or now in walked:
                        break
                    walked.add(now)
                    if now in self.read_calls:
                        seen = self.read_calls[now]
                        continue
                    spent += 1
                    ok, seen = self.fetch_seen(tool, call)
                    if not ok:
                        return spent
        return spent

    def call_mark(self, name: str, args: dict[str, Any]) -> str:
        props = (self.schemas.get(name) or {}).get('properties') or {}
        kept = {}
        for key in sorted(args):
            value = args[key]
            spec = props.get(key)
            spec = spec if isinstance(spec, dict) else {}
            bare = spec.get('minimum') is None and spec.get('default') is None
            if isinstance(value, int) and not isinstance(value, bool) and (value in (spec.get('minimum'), spec.get('default')) or value == 1 and key == self.page_args.get(name) and bare):
                continue
            kept[key] = ' '.join(value.lower().split()) if isinstance(value, str) else value
        return name + _dump(kept)

    def note_read(self, name: str, args: dict[str, Any], seen: Any) -> None:
        quiet = self.page_tools() | {self.roles.get(r) for r in ('ask', 'cart', 'cart_view', 'buy', 'refuse')}
        if name in quiet:
            return
        self.query_is_new(name, args)
        if not isinstance(seen, (dict, list)) or _failed(seen):
            return
        mark = self.call_mark(name, args)
        self.read_calls[mark] = seen
        self.read_args[mark] = (name, dict(args))

    def query_is_new(self, name: str, args: dict[str, Any]) -> bool:
        mark = _dump({k: v for k, v in args.items() if not isinstance(v, int) or isinstance(v, bool)})
        seen = self.page_queries.setdefault(name, set())
        if mark in seen:
            return False
        seen.add(mark)
        return True
    @_soft('')
    def last_page_first(self, name: str, args: dict[str, Any], observation: Any) -> str:
        if name in self.page_args or not isinstance(observation, dict):
            return ''
        props = self.tool_spec(name)[1]
        floor = lambda k: least if isinstance(least := props[k].get('minimum'), int) else 1
        numeric = [k for k, v in args.items() if k in props and isinstance(v, int) and not isinstance(v, bool) and v > floor(k)]
        if len(numeric) != 1 or self.left() <= 4 + self.tail():
            return ''
        shape = self.read_shape(name, observation) or {}
        if not shape.get('count') or shape.get('next') is None or observation.get(shape['next']) is not None:
            return ''
        rows, count = (observation.get(shape[k]) for k in ('rows', 'count'))
        if not (isinstance(rows, list) and isinstance(count, int)) or count <= len(rows):
            return ''
        key, = numeric
        low = floor(key)
        call = self.shape_call(name, {**args, key: low})
        ok, seen = self.fetch_seen(name, call) if call is not None else (False, None)
        new = seen.get(shape['rows']) if ok and isinstance(seen, dict) else None
        if not isinstance(new, list) or len(new) < len(rows):
            return ''
        before = {i for i, _ in self.records_in(observation)}
        if any(i in before for i, _ in self.records_in(seen)):
            return ''
        self.page_args[name] = key
        return f'\n[Cairn] {key} numbers the pages of this search, so the call above landed on its last page. The same search at page {low}:\n{self.show(seen)}'

    @_soft(False)
    def names_code(self, args: dict[str, Any]) -> bool:
        said = set(c for v in args.values() if isinstance(v, str) for c in _codes(v))
        if not said:
            return False
        marks = self.fit_index()['marks'].values()
        return any(said.intersection(mark.get(kind) or []) for mark in marks for kind in ('codes', 'works'))

    def first_look(self, name: str, args: dict[str, Any], fresh: bool) -> dict[str, Any]:
        key = self.page_args.get(name)
        if not key or not fresh or not isinstance(args.get(key), int):
            return args
        least = self.tool_spec(name)[1].get(key, {}).get('minimum')
        return {**args, key: least if isinstance(least, int) else 1}

    @_soft('')
    def shorter_search(self, name: str, args: dict[str, Any], observation: Any) -> str:
        return self.shorter_rows(name, args, observation) + self.g8_burst(name, args, observation)

    def shorter_rows(self, name: str, args: dict[str, Any], observation: Any) -> str:
        plan = self.value_template()
        if not (plan and plan[0] == name and isinstance(observation, dict)) or self.finished or self.left() <= SHORT_KEEP + self.tail():
            return ''
        text = args.get(plan[2])
        if not isinstance(text, str) or len(text.split()) < 3 or self.records_in(observation):
            return ''
        if any(isinstance(v, (list, str)) and v or not isinstance(v, bool) and isinstance(v, (int, float)) and v > 0 for v in observation.values()):
            return ''
        short = ' '.join([w for w in text.split() if not _codes(w)][:2])
        if not short:
            return ''
        trimmed = {k: v for k, v in {**args, plan[2]: short}.items() if not isinstance(v, int) or isinstance(v, bool)}
        call = self.shape_call(name, trimmed)
        ok, seen = (False, None) if call is None else self.fetch_seen(name, call)
        return f'\n[Cairn] Nothing has all those words; the same search with {short!r} shows:\n{self.show(seen)}' if ok else ''

    @_soft('')
    def first_moves(self, least: int=OPEN_ITEMS) -> str:
        plan = self.value_template()
        if not plan or self.max_steps < OPEN_MIN_STEPS or len(self.items) < least:
            return ''
        tool, base, field = plan
        self.env_gap = OPEN_GAP
        shown = []
        spare = self.left() - self.tail() - self.msgs_free()
        stop_at = self.step + spare - OPEN_LATER * len(self.items) - HUNT_KEEP // 2
        for number, item in enumerate(self.items, 1):
            pointed = {need for _, need in self.refs}
            wanted = [v for must in item.musts if ':' in must and must not in pointed and not self.g2_search_skip(must) for v in [must.split(':', 1)[1].strip()] if v and len(v.split()) <= 3 and not re.search(OPEN_NOT, v, re.I)]
            words = item.name.split()
            noun = self.g1_noun(item.name) or (item.name if len(words) <= 3 else ' '.join(words[-2:]))
            tries = list(dict.fromkeys([*([' '.join(wanted[:2] + [noun])] if wanted else []), noun]))
            for query in self.g1_figure_tries(tool, field, number, wanted, noun, tries) or tries:
                call = self.shape_call(tool, {**base, field: query})
                if call is None or self.finished or self.step >= stop_at:
                    break
                ok, seen = self.fetch_seen(tool, call)
                if not ok:
                    return '\n'.join(shown)
                if not self.records_in(seen):
                    shown.append(f"{query}: {'the store refused the call: ' + self.show(seen) if _failed(seen) else 'no rows'}")
                    continue
                self.searched = [*self.searched, dict(call)][-8:]
                shown.append(f'{query}: {self.show(seen)}')
                paged = self.g1_open_pages(tool, call, seen, stop_at, number, query, noun)
                shown.extend(self.more_rows_for_keys(tool, call, seen, stop_at, number) if paged is None else paged)
                if self.rows_of_item(number) >= OPEN_EACH:
                    break
        shown += self.g1_pool_pass(stop_at)
        if G4_ON:
            shown += self.g4_cond_sweep(stop_at)
        self.env_gap = ENV_GAP
        self.trace.append(dict(kind='first_moves', rows=len(self.rows), opened=len(self.full)))
        shown += [f'read in full: {self.page_text(ident, record)}' for ident, record in self.full.items()]
        proof = self.evidence(list(self.full.values()))
        return '\n'.join([*shown, proof] if proof else shown)

    def page_text(self, ident: str, record: dict[str, Any]) -> str:
        block = _fact_block(record) or {}
        plain = dict((k, v) for k, v in record.items() if not isinstance(v, (dict, list)) and v is not block)
        facts, other = _dump(_clip(block, 120)), _dump(_clip(plain, 200))
        return f'{ident}: attributes {facts[:PAGE_ATTR_CHARS]} | {other[:PAGE_REST_CHARS]}'

    def more_rows_for_keys(self, tool: str, args: dict[str, Any], seen: Any, stop_at: int, number: int) -> list[str]:
        if (burst := self.g8_value_pages(tool, args, seen, stop_at, number)) is not None:
            return burst
        page = self.paging(tool, seen) or (None,) * 4
        if page[3] is None or self.rows_of_item(number) >= OPEN_EACH or self.finished or self.step >= stop_at:
            return []
        call = self.shape_call(tool, {**args, page[2]: page[3]})
        ok, more = (False, None) if call is None else self.fetch_seen(tool, call)
        return [f'next page: {self.show(more)}'] if ok else []

    def observe(self, name: str, observation: Any) -> str:
        self.absorb(observation)
        lines = self.loose_lines(observation)
        if not lines:
            return ''
        meaning = self.take_note(lines)
        if meaning:
            self.queued.append(f'(seen on {name}) {meaning}')
        return meaning

    def shape_call(self, tool: str, args: dict[str, Any]) -> dict[str, Any] | None:
        faults = []
        shaped = _shape(args, self.schemas.get(tool), 'args', faults)
        return None if faults else shaped

    def fetch_seen(self, tool: str, call: dict[str, Any]) -> tuple[bool, Any]:
        reply = self.act(tool, call)
        if reply is None:
            return (False, None)
        seen = reply.get('observation')
        self.observe(tool, seen)
        return (True, seen)

    def message_args(self, text: str) -> dict[str, Any] | None:
        schema, props, required = self.tool_spec(self.roles.get('ask'))
        texts = [k for k in self.text_params(props) if 'const' not in props[k]]
        pool = list(filter(texts.__contains__, required)) or texts
        args = {}
        if pool:
            snaked = {k: _snake(k) for k in pool}
            best = max(pool, key=lambda k: (re.search(NOT_MESSAGE, snaked[k], re.I) is None, re.search(MESSAGE_FIELD, snaked[k], re.I) is not None, props[k].get('maxLength') or 10 ** 6))
            args[best] = text
        for key, spec in () if pool else props.items():
            if not isinstance(spec, dict):
                continue
            strings = [k for k, v in (spec.get('properties') or {}).items() if isinstance(v, dict) and 'string' in _kinds(v)]
            if 'array' in _kinds(spec):
                args[key] = [text]
                break
            if strings and strings[0]:
                args[key] = {strings[0]: text}
                break
        if not args:
            return None
        for key in (k for k in required if k not in args):
            if (args.setdefault(key, _filler(props.get(key) or {}))) is None:
                return None
        faults = []
        shaped = _shape(args, schema, 'args', faults)
        return None if faults else shaped

    def after_ask(self, sent: list[tuple[int, str, str]], told: list[str], found_items: list[int]) -> str:
        chain = self.early_trail()
        searched = self.value_search(found_items) if found_items else ''
        if told:
            self.version += 1
        pointed = [need for _, need in self.refs if any(need in t for t in told)]
        parts = ["Cairn's interviewer put these questions to the shopper (one step each):\n" + '\n'.join(f'Q: {q}\nA: {a}' for _, q, a in sent),
                 f"\nFirm requirements new from these answers: {'; '.join(told) if told else 'none'}. Hold every pick to them (search again with the new values where needed)."]
        if pointed:
            parts.append(' These read their value from another listing: ' + ' | '.join(pointed) + '. Find that listing, open its page in full, then open every listing that page names; the value is on the last page, and the order counts only once all of them are open.')
        parts += [f'\n{chain}'] if chain else []
        parts += [f'\n{searched}'] if searched else []
        if self.queued:
            parts.append('\n[notes seen meanwhile] ' + ' | '.join(self.queued))
            self.queued = []
        return ''.join(parts)

    def search_template(self) -> tuple[str, dict[str, Any], str] | None:
        tool = self.roles.get('search')
        _, props, required = self.tool_spec(tool)
        texts = self.text_params(props)
        named = self.text_params(props, QUERY_WORDS)
        has_letters = lambda v: isinstance(v, str) and bool(re.search('[a-z]', v, re.I))
        enum_of = lambda k: isinstance((props.get(k) or {}).get('enum'), list)
        history = self.searched
        for args in history[::-1]:
            fields = list(filter(lambda k: has_letters(args.get(k)), named or texts))
            if not named:
                cat_key = self.category_key()
                labels = set(str(r.get(self.category_key()) or '').strip().lower() for r in self.rows.values()) - {''} if cat_key else set()
                spread = lambda k: len(set(str(a.get(k)) for a in history if a.get(k))) >= 2 and any(len(str(a.get(k)).split()) >= 2 for a in history)
                fields = [k for k in fields if spread(k) and all(str(a.get(k) or '').strip().lower() not in labels for a in history)]
            if not fields or not tool:
                continue
            field, cat_key = fields[0], self.category_key()
            shelves = set(_words(item.shelf or '') for item in self.items) | set(_words(item.name) for item in self.items)
            if cat_key:
                shelves.update(_words(str(row.get(cat_key) or '')) for row in self.rows.values())
            roots = [{w for w in _stem(s) if len(w) >= 4} for s in shelves if s]
            keep = {}
            for k, v in args.items():
                if k != field and (enum_of(k) or k in required):
                    if k in required or not isinstance(v, str) or _words(v) not in shelves and all(not {w for w in _stem(v) if len(w) >= 4} & r for r in roots):
                        keep[k] = v
            worded = [a for a in history if has_letters(a.get(field))]
            for k in list(filter(enum_of, keep)):
                if used := [_dump(a[k]) for a in worded if k in a]:
                    best = max(used, key=used.count)
                    keep[k] = next(a[k] for a in worded if k in a and _dump(a[k]) == best)
            return (tool, keep, field)
        return None

    def value_words(self, number: int) -> list[tuple[str, bool]]:
        told = self.items[number - 1].told
        pointed = [m for _, m in self.refs]
        out = []
        for need in (need for n, need in self.needs_now() if n == number):
            if need in pointed or ':' not in need or self.g2_search_skip(need):
                continue
            value = need.split(':', 1)[1].strip()
            edge = re.search(FLOOR, value, re.I)
            if edge is not None:
                out += [(edge.group(1).strip(), True)] if need in told else []
            elif value and not re.search('\\b(?:not|no|other than|unlike|alongside|listing|page|shown|at most|at least|under|over|below|above|less|more|between|within|up to|or)\\b', value, re.I):
                out.append((value, need in told))
        return out

    def value_forms(self, number: int) -> dict[str, list[str]]:
        floors = self.floor_values(number)
        return {value: _value_forms(value, value in floors) for value, _ in self.value_words(number)}

    def floor_values(self, number: int) -> set[str]:
        found = set()
        for n, need in self.needs_now():
            if n == number and ':' in need:
                edge = re.search(FLOOR, need.split(':', 1)[1].strip(), re.I)
                if edge:
                    found.add(edge.group(1).strip())
        return found

    def value_template(self) -> tuple[str, dict[str, Any], str] | None:
        plan = self.search_template()
        tool = self.roles.get('search')
        if plan or not tool:
            return plan
        _, props, required = self.tool_spec(tool)
        told = self.brief.get('search_words')
        told = told if isinstance(told, dict) else {}
        said, fixed, chosen = (told.get(k) for k in ('field', 'args', 'tool'))
        said = said if isinstance(said, str) else None
        fixed = fixed if isinstance(fixed, dict) else {}
        chosen = chosen if isinstance(chosen, str) and chosen in self.schemas else tool
        spec = self.tool_spec(chosen)[1]
        if said in spec and 'string' in _kinds(spec[said]) and 'enum' not in spec[said] and (base := self.shape_call(chosen, {**fixed, said: 'x'})) is not None:
            base.pop(said, None)
            return (chosen, base, said)
        named = self.text_params(props, QUERY_WORDS)
        last = self.searched[-1] if self.searched else {}
        enums = self.choice_params(props)
        modes = []
        for key, options in enums.items():
            reads = [o for o in options if isinstance(o, str) and re.search(QUERY_WORDS, o, re.I)]
            others = [o for o in options if o != last.get(key)]
            if len(reads) == 1 or key in required and len(options) == 2 and len(others) == 1:
                modes.append((key, reads[0] if len(reads) == 1 else others[0]))
        if len(named) != 1 or len(modes) > 1 or enums and not modes:
            return None
        base = dict((k, last[k]) for k in required if k in last and k != named[0])
        base.update(modes)
        return (tool, base, named[0])

    def value_search(self, numbers: list[int]) -> str:
        if not (plan := self.value_template()) or (room := self.left() - self.tail()) < VALUE_ROOM:
            return ''
        tool, base, field = plan
        seen = []
        budget = min(8, room - VALUE_KEEP)
        for number in numbers:
            pairs = self.value_words(number)
            item = self.items[number - 1]
            fresh = [v for v, told in pairs if told]
            if budget <= 2 or not fresh:
                continue
            lead = list(filter(lambda v: len(v.split()) == 1 or re.fullmatch(AMOUNT, v, re.I), fresh))
            values = [*lead, *(v for v, _ in pairs if v not in lead)]
            stated = [i for i, v in enumerate(values) if v not in fresh]
            if len(values) < 2:
                tries = [[values[0], item.name], values] if lead else [values]
            else:
                cut = stated[-1] if stated else 0
                tries = [values, values[:cut] + values[cut + 1:]]
            for words in filter(None, tries[:2]):
                call = self.shape_call(tool, {**base, field: ' '.join(words)})
                if call is None or self.finished:
                    break
                budget -= 1
                ok, observation = self.fetch_seen(tool, call)
                if not ok:
                    break
                rows = self.value_rows_for(number, item, observation)
                seen.append(f"{_dump(call.get(field))}: {', '.join(rows[:6]) or 'no row of that kind'}")
                if not rows:
                    continue
                unread = [i for i in rows if i not in self.full]
                opened = self.fill_facts(unread[:min(3, budget)], self.tail() + VALUE_KEEP)
                budget -= len(opened)
                if opened:
                    seen.append(f"opened: {' | '.join(opened)[:2400]}")
                break
        return "[Cairn searched each such item with its requirement values combined and read the first rows of the fitting kind] " + '\n'.join(seen) if seen else ''

    def value_rows_for(self, number: int, item: Item, observation: Any) -> list[str]:
        cat_key = self.category_key()
        found = [i for i, _ in self.records_in(observation)]
        cap = self.budget if isinstance(self.budget, (int, float)) else None
        prices = list(map(self.price_of, found))
        if cap is not None and prices and all(p is not None and p > 10 * cap for p in prices):
            cap = None
        shelf_of = lambda i: self.shelf_label(i, cat_key)
        keep = lambda i: self.buyable(i) and (not cat_key or self.owns(item, shelf_of(i))) and (cap is None or (self.price_of(i) or 0) <= cap)
        rows = list(filter(keep, found))
        home = self.home_label(number)
        if cat_key and home:
            rows.sort(key=lambda i: _words(shelf_of(i)) != home)
        return rows

    def home_label(self, number: int) -> str:
        cat_key = self.category_key()
        if not cat_key:
            return ''
        item = self.items[number - 1]
        for pool in (self.full, self.rows):
            labels = [str(record.get(cat_key) or '') for record in pool.values()]
            counts = {}
            for label in labels:
                if label and self.owns(item, label):
                    key = _words(label)
                    counts[key] = counts.get(key, 0) + 1
            hit = next((w for w in map(_words, (item.shelf, item.name)) if w in counts), None)
            if hit is not None:
                return hit
            if counts:
                return max(counts, key=counts.__getitem__)
        return ''

    def adopt_labels(self) -> None:
        cat_key = self.category_key()
        if not cat_key or len(self.items) < 2:
            return
        self.part_shelves()
        labels = {str(record.get(cat_key) or '') for record in self.full.values()} - {''}
        strays = [label for label in labels if not self.owner_of(label)]
        claimed = {n for n in range(1, len(self.items) + 1) for label in labels if self.owner_of(label) == n and label not in self.adopted}
        orphans = [n for n in range(1, len(self.items) + 1) if n not in claimed]
        if strays and len(orphans) == 1:
            self.adopted.update(dict.fromkeys(strays, orphans[0]))

    def owner_of(self, label: str) -> int:
        if not label:
            return 0
        if label in self.adopted:
            return self.adopted[label]
        slot = (label, len(self.items))
        if self.owners_seen.get(slot) is not None:
            return self.owners_seen[slot]
        words, long = _words(label), _roots(label)
        scores = []
        for item in self.items:
            if words == _words(item.shelf or ''):
                scores.append(3.0)
            elif words == _words(item.name):
                scores.append(2.0)
            else:
                mine = _roots(item.shelf or '') | _roots(item.name)
                scores.append(len(long & mine) / max(1, len(long | mine)))
        top = max(scores, default=0.0)
        best = scores.index(top) + 1 if top > 0.0 else 0
        self.owners_seen[slot] = best
        return best

    def owns(self, item: Item, label: str) -> bool:
        if not label or item not in self.items:
            return False
        return _words(label) == _words(item.shelf or '') if self.owner_of(label) != self.items.index(item) + 1 else True

    def records_of_item(self, number: int) -> int:
        cat_key = self.category_key()
        item = self.items[number - 1]
        if not cat_key:
            return 0
        return len([r for r in self.full.values() if self.owns(item, str(r.get(cat_key) or '')) and _fact_block(r)])

    def send(self, questions: list[tuple[int, str, str]], floor: int=6) -> list[tuple[int, str, str]]:
        tool = self.roles['ask']
        sent = []
        pending = list(questions)
        while pending and not self.finished and self.left() > floor and self.msg_used < self.msg_limit:
            number, _, text = pending.pop(0)
            args = self.message_args(text)
            reply = self.act(tool, args) if args else None
            if reply is None:
                break
            answer = reply.get('observation')
            self.msg_used += 1
            self.g5_ask_notes(tool, answer)
            entry = (number, text, self.spoken(answer))
            sent.append(entry)
            self.done_log.append(f'step {self.step}: message to the shopper {text!r} -> reply {entry[2][:300]!r} (cart then: {self.cart_mark()})')
            self.done_steps.append(self.step)
            if isinstance(answer, dict) and answer.get('error'):
                break
        return sent

    def take_heard(self, heard: dict[str, Any], told: list[str]) -> None:
        heard = self.g6_sift_heard(heard)
        size = len(self.items)
        slot = self.item_slot
        for entry in filter(lambda e: isinstance(e, dict), _items(heard.get('needs'))):
            raw = str(entry.get('need') or '').strip()
            if not raw:
                continue
            number = slot(entry)
            need = self.g1_trim_heard(raw, number) or raw
            if need not in (heard_by := self.items[number - 1].told):
                heard_by.append(need)
                told.append(f'item {number}: {need}' if size > 1 else need)
            if entry.get('points') is True and (number, need) not in self.refs:
                self.refs.append((number, need))
        for entry in filter(lambda e: isinstance(e, dict) and str(e.get('property') or '').strip(), _items(heard.get('drop'))):
            item, prop = self.items[slot(entry) - 1], str(entry['property'])
            gone = _words(prop.split(':')[0])
            hit = [m for m in (*item.musts, *item.told) if m not in item.dropped and _words(m.split(':')[0]) == gone] or self.g6_drop_match(item, prop)
            item.dropped.extend(hit)
            told += [f'dropped {m}' for m in hit]
        for entry in _items(heard.get('free')):
            if isinstance(entry, dict) and entry.get('property'):
                self.items[slot(entry) - 1].free.append(str(entry['property']))
        if not isinstance(budget := heard.get('budget'), bool) and isinstance(budget, (int, float)) and budget > 0:
            self.budget = budget

    def gate(self, stage: str) -> tuple[bool, str]:
        steps = list(filter(lambda p: p['when'] == stage, self.process))
        if not steps or self.finished or not self.gate_due(stage):
            return (True, '')
        ending = {r for r in (self.roles.get('buy'), self.roles.get('refuse')) if r is not None}
        catalog = self.tool_lines(ending)
        talk = stage == 'order' and any(p['messages'] > 0 for p in steps)
        said = []
        nudged = False
        intro = 'Before going on, Cairn did the steps the request asks for:\n'
        for _ in range(GATE_ROUNDS):
            got = self.ask_json(self.gate_prompt(stage, steps, catalog), [HEAVY, LIGHT] if nudged else [LIGHT, HEAVY], 3500)
            if got is None:
                break
            told = []
            if said:
                self.take_heard(dict(needs=got.get('needs')), told)
            hold = str(got.get('hold') or '').strip() if said else ''
            call = got['call'] if isinstance(got.get('call'), dict) else None
            if told or hold:
                self.version += 1
                done = intro + '\n'.join(said) + '\n' if said else ''
                return (False, done + "The shopper's reply changes the task: " + '; '.join(told + [hold] * bool(hold)) + '. Fix the cart for it, then check out again.')
            name = str((call or {}).get('tool') or '')
            proof = {i for i in range(1, len(self.done_log) + 1) if not talk or i <= len(self.done_steps) and self.done_steps[i - 1] > self.cart_at}
            unproven = [e for e in _items(got.get('steps')) if isinstance(e, dict) and (e.get('done') is not True or all((_count(n) or 0) not in proof for n in _items(e.get('lines'))))]
            if not (call or said or nudged) and unproven and self.roles.get('ask') and self.msg_used < self.msg_limit and self.left() >= 2:
                nudged = True
                missing = '; '.join(str(e.get('step') or '') for e in unproven)[:200]
                self.done_log.append(f'(Cairn: since the cart last changed at step {self.cart_at}, no line shows {missing} done; {self.msg_limit - self.msg_used} message(s) and {self.left()} steps remain: give the call that does it)')
                self.done_steps.append(-1)
                continue
            if not call:
                self.gate_ok.add((stage, f'{self.cart_mark()}#{self.version}'))
                break
            asking = name == self.roles.get('ask')
            if name not in self.schemas or name in ending or self.left() < 2 or asking and self.msg_used >= self.msg_limit:
                break
            args = self.shape_call(name, call['args'] if isinstance(call.get('args'), dict) else {})
            line = None if args is None else self.gate_run(name, args, asking)
            if line is None:
                break
            said.append(line)
        return (True, intro + '\n'.join(said) if said else '')

    def tool_lines(self, skip: set[str]) -> list[str]:
        lines = []
        for spec in (t['function'] for t in self.tools):
            if spec['name'] not in skip:
                lines.append(f"- {spec['name']}: {spec.get('description', '')} | parameters: {_dump(spec.get('parameters') or {})}")
        return lines

    def gate_prompt(self, stage: str, steps: list[dict[str, Any]], catalog: list[str]) -> str:
        ordering = stage == 'order'
        record = '\n'.join(f'{i}. {line}' for i, line in enumerate(self.done_log, 1)) or '(nothing yet)'
        notes = '\n\nSTORE NOTES SEEN:\n' + '\n'.join(self.notes[-4:]) if self.notes else ''
        head = GATE.replace('STAGE', 'place the order' if ordering else 'end without a purchase')
        due = '\n'.join(f"- {p['step']}" for p in steps)
        return f"{head}\n\nREQUEST:\n{self.request}\n\nSTEPS DUE NOW:\n{due}\n\nLEDGER:\n{self.ledger()}\n\nCART NOW: {self.cart_text()}\n\nRECORD (messages and step calls so far):\n{record}{notes}\n\nMESSAGES LEFT: {max(0, self.msg_limit - self.msg_used)}   STEPS LEFT: {self.left()} (the {'order' if ordering else 'ending'} itself takes one)\n\nTOOLS:\n" + '\n'.join(catalog)

    def gate_run(self, name: str, args: dict[str, Any], asking: bool) -> str | None:
        if asking:
            text = max(_strings(args), key=len, default='')
            batch = self.send([(1, '', text)], 1) if text else []
            if not batch:
                return None
            self.gate_msgs += 1
            return f'Q: {text}\nA: {batch[0][2]}'
        if (reply := self.act(name, args)) is None:
            return None
        self.absorb(seen := reply.get('observation'))
        call, shown = f'{name} {_dump(args)}', self.show(seen)
        self.done_log.append(f'step {self.step}: {call} -> {shown[:300]} (cart then: {self.cart_mark()})')
        self.done_steps.append(self.step)
        return f'{call} -> {shown[:400]}'

    def spoken(self, observation: Any) -> str:
        if isinstance(observation, str):
            return observation
        found = []
        stack = [(observation, 0)]
        while stack:
            node, depth = stack.pop()
            if depth > 4:
                continue
            if isinstance(node, str):
                if len(node.split()) >= 2:
                    found.append(node)
                continue
            inner = list(node.values()) if isinstance(node, dict) else node if isinstance(node, list) else []
            stack.extend((value, depth + 1) for value in reversed(inner))
        return ' '.join(found)[:800] if found else _dump(observation)[:400]

    def loose_lines(self, observation: Any) -> list[str]:
        if not isinstance(observation, dict) or self.ident(observation):
            return []
        lines = []
        for value in observation.values():
            if isinstance(value, str):
                lines += [value] if len(value.split()) >= 5 else []
            elif isinstance(value, list):
                if value and all(isinstance(v, str) for v in value):
                    lines += [v for v in value if len(v.split()) >= 5]
            elif isinstance(value, dict) and not self.ident(value, False, 1):
                lines += [v for v in value.values() if isinstance(v, str) and len(v.split()) >= 6]
        return [line for line in lines if line not in self.heard]

    def price_hold_broken(self) -> bool:
        cap = self.budget
        if not isinstance(cap, (int, float)) or isinstance(cap, bool):
            return False
        costs = [(self.price_of(i) or 0.0) * (self.cart_lines.get(i) or 1) for i in self.cart_ids()]
        if self.brief.get('budget_scope') != 'each':
            return sum(costs) > cap + 1e-09
        return any(c > cap + 1e-09 for c in costs)

    def take_note(self, lines: list[str]) -> str:
        self.heard.update(lines)
        self.note_priced = False
        got = self.ask_json(f'{NOTE}\n\nITEMS AND REQUIREMENTS NOW:\n{self.ledger()}\n\nTHE NOTE:\n' + '\n'.join(lines), [LIGHT, SPARE], 2500) or {}
        self.g5_note_seen(got, lines)
        gone = list(map(str, filter(lambda g: isinstance(g, (str, int)), _items(got.get('gone')))))
        known = [g for g in gone if g in self.rows]
        self.unavailable.update(known)
        self.note_sold, self.note_named = bool(gone) or got.get('sold_out') is True, bool(known)
        if len(lines) == 1 and self.note_sold:
            self.sold_lines.update(lines)
        if got.get('kind') not in (None, 'change'):
            return ''
        budget = got.get('budget')
        moved = not isinstance(budget, bool) and isinstance(budget, (int, float)) and budget > 0 and budget != self.budget
        changed = [f'budget now {budget}'] if moved else []
        if moved:
            self.budget = budget
        drops, adds = ([e for e in _items(got.get(key)) if isinstance(e, dict) and str(e.get('need') or '').strip()] for key in ('drop', 'add'))
        for entry in drops:
            item, target = self.items[self.item_slot(entry) - 1], str(entry['need']).strip()
            live = [m for m in (*item.musts, *item.told) if m not in item.dropped]
            head = _words(target.split(':')[0])
            hit = [m for m in live if m == target] or next(([m] for m in live if _words(m.split(':')[0]) == head), [])
            item.dropped.extend(hit or [target])
            changed.append(f'dropped {target}')
        for entry in adds:
            slot, raw = self.item_slot(entry), str(entry['need']).strip()
            item = self.items[slot - 1]
            need = self.g1_trim_heard(raw, slot) or raw
            if need in item.dropped:
                item.dropped.remove(need)
            if need not in item.musts and need not in item.told:
                item.told.append(need)
            changed.append(f'added {need}')
        if gone:
            changed.append(f"unavailable: {', '.join(gone)}")
        if got.get('price_moved') is True:
            changed.append('a price changed')
            # a moved price keeps the carted lines: the same item stays the pick unless the budget now breaks
            self.note_priced = True
            self.price_held.update(self.cart_ids())
        summary = str(got.get('summary') or '').strip()
        if self.brief.get('pick') == 'cheapest' and (drops or gone or self.note_sold or any(c.startswith('budget now') for c in changed)):
            self.wider_held, self.cheaper_marks = False, set()
        if summary or changed:
            self.version += 1
            self.recent = []
            self.notes.append(summary or '; '.join(changed))
        return f"{summary} ({'; '.join(changed)})".strip() if changed else summary

    def evidence(self, observation: Any) -> str:
        ids = []
        stack = [(observation, 0)]
        while stack:
            node, depth = stack.pop()
            if depth > 6:
                continue
            if isinstance(node, list):
                stack.extend((value, depth + 1) for value in reversed(node))
            elif isinstance(node, dict):
                ident = self.ident(node, False, depth)
                if ident and _fact_block(node) and ident not in ids:
                    ids.append(ident)
                else:
                    stack.extend((value, depth + 1) for value in reversed(list(node.values())))
        needs = self.needs_now()
        if not (ids and needs):
            return ''
        tag = (lambda n: f'(item {n}) ') if len(self.items) > 1 else (lambda n: '')
        props = [(number, need.split(':', 1)[0].strip()) for number, need in needs[:8]]
        lines = []
        for ident in ids[:12]:
            block = _fact_block(self.full.get(ident) or {}) or {}
            found = []
            for number, prop in props:
                stem = _stem(prop)
                if hits := [f'{k}={str(v)[:80]}' for k, v in block.items() if _names(stem, _stem(k))]:
                    found.append(f"{tag(number)}{prop} -> {', '.join(hits[:3])}")
            if found:
                lines.append(f"{ident}: {'; '.join(found)}")
        return "[evidence: keys whose names contain a requirement's property; a key naming a different property (another part or aspect) decides nothing, and a key named otherwise may still hold the same property] " + ' | '.join(lines) if lines else ''

    def cart_text(self) -> str:
        if self.cart_view is not None and self.cart_seen_at >= self.cart_at:
            return _dump(_clip(self.cart_view, 300))[:3000]
        return "lines by Cairn's record of the cart calls (listing: units): " + _dump(self.cart_lines)

    def held_units(self, ident: str) -> int:
        fresh = self.cart_view is not None and self.cart_seen_at >= self.cart_at
        stack = [self.cart_view] if fresh else []
        units = re.compile('\\b(?:qty|quantity|count|units?)\\b')
        while stack:
            node = stack.pop()
            if isinstance(node, list):
                stack += node
                continue
            if not isinstance(node, dict):
                continue
            if ident in [v.strip() for v in node.values() if isinstance(v, str)]:
                counts = [_count(v) for k, v in node.items() if not isinstance(v, str) and _count(v) is not None and units.search(_words(k))]
                if len(counts) == 1:
                    return counts[0]
            stack += [v for v in node.values() if isinstance(v, (dict, list))]
        return self.cart_lines.get(ident, 1)

    def cart_ids(self) -> list[str]:
        if self.cart_view is None or self.cart_seen_at < self.cart_at:
            return list(self.cart_lines)
        text = _dump(self.cart_view)
        return [i for i in self.rows if i in text]

    def record_of(self, ident: str) -> str:
        record = self.full.get(ident) or self.rows.get(ident)
        return _dump(_clip(record, 400))[:3000] if record else '(no record seen)'

    def others(self, skip: list[str], limit: int=30) -> str:
        listed = self.g3_others(skip, limit) if G3_ON else None
        if listed is not None:
            return listed
        order = self.seen_order[::-1]
        if self.brief.get('pick') == 'cheapest':
            order.sort(key=lambda i: (i not in self.full, self.price_or_inf(i)))
        lines = []
        for ident in (i for i in order if i not in skip and not self.sold_out(i)):
            lines.append(_dump(_clip(self.full.get(ident) or self.rows.get(ident), 160))[:900])
            if len(lines) >= limit:
                break
        return '\n'.join(lines)

    def fit_index(self) -> dict[str, Any]:
        state = (len(self.seen_order), len(self.full), sum(map(len, self.views.values())))
        cached = self.fit_cached
        if cached and cached[0] == state:
            return cached[1]
        marks = {}
        notes = {}
        for ident in self.seen_order:
            record = self.full.get(ident) or self.rows.get(ident) or {}
            values = list(record.values())
            text = ' '.join(str(v) for v in values if isinstance(v, str)) + ' ' + '. '.join(f'{k} {v}' for block in values if isinstance(block, dict) for k, v in block.items() if isinstance(v, str))
            mark = marks[ident] = _fit_marks(text)
            self.g3_fit_marks(mark, text)
            for part, codes in mark['also']:
                notes.setdefault(part, set()).update(codes)
        self.fit_cached = (state, dict(marks=marks, notes=notes))
        return self.fit_cached[1]

    def fit_set(self, ident: str, index: dict[str, Any]) -> set[str]:
        mark = index['marks'].get(ident) or {}
        found = set(mark.get('works') or [])
        if mark.get('own'):
            found |= index['notes'].get(mark['own'], set())
        return found

    def item_ids(self, number: int) -> list[str]:
        cat_key = self.category_key()
        item = self.items[number - 1]
        return [i for i in self.seen_order if cat_key and self.g3_owns(item, self.shelf_label(i, cat_key))]

    def shelf_label(self, ident: str, cat_key: str | None) -> str:
        return str((self.rows.get(ident) or {}).get(cat_key) or '')

    def link_system(self, part: int, main: int, index: dict[str, Any]) -> tuple[int, int, set[str]] | None:
        marks = index['marks']
        for carrier, namer in ((part, main), (main, part)):
            rows = self.item_ids(carrier)
            tagged = [i for i in rows if (marks.get(i) or {}).get('fam')]
            families = {f for i in tagged for f in marks[i]['fam']}
            if LINK_ROWS <= len(tagged) and len(rows) <= 2 * len(tagged) and len(families) <= LINK_FAMILIES:
                named = (f for i in self.item_ids(namer) for f in (marks.get(i) or {}).get('named') or [])
                if any(f in families for f in named):
                    return (carrier, namer, families)
        return None

    def link_holds(self, carried: str, namer: str, families: set[str], index: dict[str, Any]) -> bool | None:
        marks = index['marks']
        own = families.intersection((marks.get(carried) or {}).get('fam') or [])
        named = families.intersection((marks.get(namer) or {}).get('named') or [])
        if G3_ON and own and not named and self.g3_kin_series(namer, families, index):
            return False
        if own and named:
            return bool(own & named)
        return None

    def link_faults(self, part: int, main: int, device: str, lines: list[str], index: dict[str, Any]) -> list[str]:
        if not (system := self.link_system(part, main, index)):
            return []
        carrier, _, families = system
        marks = index['marks']
        fam = lambda i: set(marks[i].get('fam') or [])
        faults = []
        for line in lines:
            pair = (line, device) if carrier == part else (device, line)
            if self.link_holds(*pair, families, index) is not False:
                continue
            carried, namer = pair
            wanted = families.intersection(marks[namer].get('named') or []) or set(self.g3_kin_series(namer, families, index))
            good = [i for i in self.item_ids(carrier) if i != carried and fam(i) & wanted and not self.sold_out(i)][:4]
            series, takes = ', '.join(sorted(fam(carried) & families)), ', '.join(sorted(wanted))
            if good:
                tail = f"; seen listings of that series: {', '.join(good)}"
            else:
                tail = f"; search for that series with the item's words, or pick another {self.items[main - 1].name} whose series the wanted lines carry" + self.g3_link_pairs(part, main, carried, namer, carrier, families, index)
            faults.append(f'{carried} is of series {series}, while {namer} takes {takes}{tail}')
        return faults

    def series_for(self, number: int) -> list[str]:
        index = self.fit_index()
        marks = index['marks']
        counts = {}
        held = []
        cart = self.cart_ids()
        for part, main in (pair for pair in self.bound if number in pair):
            system = self.link_system(part, main, index)
            members = (part, main) if system else ()
            for i in (i for member in members for i in self.item_ids(member)):
                mark = marks.get(i) or {}
                for family in sorted((set(mark.get('fam') or []) | set(mark.get('named') or [])) & system[2]):
                    counts[family] = counts.get(family, 0) + 1
                    if i in cart and family not in held:
                        held.append(family)
        ranked = sorted(counts, key=lambda f: (-counts[f], f))
        return (held + [f for f in ranked if f not in held])[:LINK_SEARCHES]

    def fit_faults(self) -> list[str]:
        if not self.bound:
            return []
        index = self.fit_index()
        marks = index['marks']
        cart = self.cart_ids()
        faults = []
        for part, main in self.bound:
            devices = [i for i in cart if i in self.item_ids(main)]
            parts = [i for i in cart if i in self.item_ids(part)]
            if len(devices) != 1 or not parts:
                continue
            device = devices[0]
            linked = self.link_faults(part, main, device, parts, index)
            codes = set() if linked else set(marks.get(device, {}).get('codes') or [])
            faults += linked
            if not codes:
                continue
            hit = lambda pool: any(_code_hit(p, c) for p in pool for c in codes)
            covers = lambda i: hit(self.fit_set(i, index)) and not hit(marks.get(i, {}).get('bars') or [])
            for line in parts:
                fits = self.fit_set(line, index)
                if not fits or covers(line):
                    continue
                good = [i for i in self.item_ids(part) if covers(i) and not self.sold_out(i) and i not in cart][:4]
                works, needs = ', '.join(sorted(fits)[:4]), ', '.join(sorted(codes))
                head = f'{line} ({self.items[part - 1].name}) works with {works}, not with {device} ({needs})'
                faults.append(head + (f"; seen parts of that kind that work with it: {', '.join(good)}" if good else '; none of the parts of that kind seen so far work with it, so search for one or change the device: ' + self.fit_plan(short=True)))
        return faults + self.g3_pin_faults(cart, index)

    def fit_plan(self, short: bool=False) -> str:
        if not self.bound:
            return ''
        index = self.fit_index()
        marks = index['marks']
        lines = self.g3_pin_lines(short)
        for main in sorted(set(m for _, m in self.bound)):
            parts = [p for p, m in self.bound if m == main]
            found = [(p, code) for p in parts for i in self.item_ids(p) for code in ([] if self.sold_out(i) else sorted(self.fit_set(i, index)))]
            for p in parts:
                if (system := self.link_system(p, main, index)) and system[0] == p:
                    found += [(p, code) for i in self.item_ids(p) for code in (() if self.sold_out(i) else sorted(set((marks.get(i) or {}).get('fam') or []) & system[2]))]
            tally = {}
            for p, code in found:
                per = tally.setdefault(code, {})
                per[p] = per.get(p, 0) + 1
            ranked = sorted(tally.items(), key=lambda pair: (-len(pair[1]), -sum(pair[1].values())))[:6]
            mains = self.item_ids(main) if ranked else []
            name_of = lambda p: self.items[p - 1].name
            chunks = []
            for code, per in ranked:
                seen = [i for i in mains if code in ((marks.get(i) or {}).get('named') or []) or any(_code_hit(code, c) for c in marks.get(i, {}).get('codes') or [])][:2]
                where = f" (device seen: {', '.join(seen)})" if seen else ' (device not seen yet)'
                chunks.append(f'{code}: ' + ', '.join(f'{n} {name_of(p)}' for p, n in sorted(per.items())) + where)
            if chunks:
                lines.append(f"codes the {name_of(main)} candidates' parts name -> {'; '.join(chunks)}")
            if self.brief.get('pick') == 'cheapest' and (sets := self.cheapest_sets(main, parts, index)):
                lines.append(sets)
        if not lines:
            return ''
        joined = ' | '.join(lines)
        return joined if short else "[fit plan: a part fits a device when the part's text names the device's model code or another name the device is sold under, or when the device's text names the series of the part's code; search once for a code or series together with the item's words, and if that finds nothing, list the device's category and read the codes on its rows] " + joined

    @_soft('')
    def cheapest_sets(self, main: int, parts: list[int], index: dict[str, Any]) -> str:
        if screened := self.g2_screened_sets(main, parts, index):
            return screened
        marks = index['marks']
        systems = {part: self.link_system(part, main, index) for part in parts}
        priced = lambda i: self.price_of(i) is not None and self.buyable(i)
        shelves = {part: sorted([(self.price_of(i), i, self.fit_set(i, index), marks.get(i, {}).get('bars') or []) for i in filter(priced, self.item_ids(part))], key=lambda o: o[:2]) for part in parts}
        options = []
        for device in self.item_ids(main):
            mark = marks.get(device, {})
            codes, price = mark.get('codes') or [], self.price_of(device)
            if not (codes or mark.get('named')) or price is None or not self.buyable(device):
                continue
            hits = lambda pool: any(_code_hit(p, c) for p in pool for c in codes)
            total, picks = price * self.items[main - 1].qty, [device]
            for part in parts:
                system = systems[part]
                fitting = next((i for _, i, fits, bars in shelves[part] if hits(fits) and not hits(bars) or system and system[0] == part and self.link_holds(i, device, system[2], index) is True), None)
                if not fitting:
                    picks = []
                    break
                picks.append(fitting)
                total += (self.price_of(fitting) or 0.0) * self.items[part - 1].qty
            if picks:
                options.append((total, picks))
        options.sort(key=lambda o: o[0])
        return 'lowest whole sets seen, requirements not yet checked: ' + '; '.join(f"{' + '.join(p)} = {t:g}" for t, p in options[:SET_SHOWN]) if options else ''

    def states_needs(self, ident: str, number: int) -> bool:
        if G3_ON:
            return self.g3_states_needs(ident, number)
        block = _fact_block(self.full.get(ident) or {}) or {}
        split = lambda text: set(re.sub('[,/;|]', ' ', _words(text)).split())
        for need in (need for owner, need in self.needs_now() if owner == number):
            prop, _, value = need.partition(':')
            words = split(value)
            if not words or words & {'not', 'no', 'least', 'most', 'under', 'over', 'unlike', 'different', 'min', 'max', 'minimum', 'maximum'}:
                return False
            if all(not (_names(_spelled(prop), _spelled(k)) and words <= split(str(v))) for k, v in block.items()):
                return False
        return True

    def missing_items(self) -> list[int]:
        cat_key = self.category_key()
        ids = self.held_ids()
        if not cat_key or len(ids) >= len(self.items):
            return []
        labels = [str(r.get(cat_key) or '') for r in self.rows.values()]
        held = [self.shelf_label(i, cat_key) for i in ids]
        owned = lambda item, pool: any(self.g3_owns(item, label) for label in pool)
        return [n for n, item in enumerate(self.items, 1) if owned(item, labels) and not owned(item, held)]

    def needs_now(self) -> list[tuple[int, str]]:
        return [(number, need) for number, item in enumerate(self.items, 1) for need in item.musts + item.told if need not in item.dropped and not self.g5_ghost(number, need)]

    def fill_short_cart(self) -> bool:
        cart = self.roles.get('cart') or ''
        bound = set(n for pair in self.bound for n in pair)
        each = self.brief.get('budget_scope') == 'each'
        for number in self.missing_items():
            item = self.items[number - 1]
            ready = lambda i: i in self.full and i not in self.cart_lines and self.buyable(i) and self.price_of(i) is not None and self.states_needs(i, number)
            fits = sorted(filter(ready, self.item_ids(number)), key=lambda i: self.price_of(i) or 0.0) or self.g3_car_picks(number)
            pick = fits[0] if fits and number not in bound else None
            if pick and isinstance(self.budget, (int, float)):
                spent = 0.0 if each else sum((self.price_of(i) or 0.0) * (self.held_units(i) or 0) for i in self.cart_ids())
                if (self.price_of(pick) or 0.0) * (1 if each else item.qty) + spent > self.budget + 1e-09:
                    pick = None
            if not pick:
                return False
            lines = {i: self.cart_lines[i] for i in self.cart_ids() if i in self.cart_lines}
            lines[pick] = item.qty
            calls = self.cart_calls(lines, [])
            if not calls or len(calls) >= self.left():
                return False
            for args in calls:
                if (shaped := self.shape_call(cart, args)) is None or self.act(cart, shaped) is None:
                    return False
                self.note_cart(cart, shaped)
        return True

    def part_shelves(self) -> None:
        cat_key = self.category_key()
        labels = sorted({str(row.get(cat_key) or '').strip() for row in self.rows.values()} - {''}) if cat_key else []
        moved = False
        for item in self.items:
            name = _roots(item.name)
            others = [other for other in self.items if other is not item]
            if not name or not item.shelf.strip() or all(_words(o.shelf) != _words(item.shelf) for o in others):
                continue
            if any(_roots(o.name) == name for o in others):
                continue
            own = [label for label in labels if _roots(label) == name and _words(label) != _words(item.shelf)]
            if len(own) == 1 and all(_words(o.shelf) != _words(own[0]) for o in self.items):
                item.shelf = own[0]
                moved = True
        if moved:
            self.owners_seen = {}
            self.fit_cached = None

    def fuller_label(self, number: int, label: str) -> str:
        cat_key = self.category_key()
        item = self.items[number - 1]
        mine, theirs = _roots(item.name), _roots(label)
        if not cat_key or len(mine) < 2 or mine <= theirs or item.shelf and theirs == _roots(item.shelf):
            return ''
        known = sorted(set(str(r.get(cat_key) or '') for r in self.rows.values()))
        return next(filter(lambda seen: seen and mine <= _roots(seen), known), '')

    def named_label(self, number: int, label: str) -> str:
        wanted = _words(self.items[number - 1].shelf or '')
        cat_key = self.category_key()
        if not (wanted and cat_key) or wanted == _words(label):
            return ''
        for row in self.rows.values():
            if _words(str(row.get(cat_key) or '')) == wanted:
                return str(row.get(cat_key))
        return ''

    def line_faults(self) -> list[str]:
        self.adopt_labels()
        cat_key = self.category_key()
        ids = self.held_ids()
        if not (ids and cat_key):
            return []
        label = dict(zip(ids, (self.shelf_label(i, cat_key) for i in ids)))
        numbered = list(enumerate(self.items, 1))
        shelves = [str(r.get(cat_key) or '') for r in self.rows.values()]
        known = {n for n, item in numbered if any(self.g3_owns(item, s) for s in shelves)}
        owner = {i: [n for n, item in numbered if self.g3_owns(item, label[i])] for i in ids}
        faults = []
        for n, item in filter(lambda pair: pair[0] in known, numbered):
            tag = f'item {n} ({item.name})'
            lines = [i for i in ids if n in owner[i]]
            only = [i for i in lines if owner[i] == [n]]
            if not lines:
                faults.append(f'{tag} has no line in the cart')
            elif len(only) > 1:
                faults.append(f"{tag} has {len(lines)} lines ({', '.join(lines)}); keep one")
            for i in lines:
                have = self.held_units(i)
                if have != item.qty and i in only:
                    faults.append(f'{i} is held at {have} unit(s); {tag} wants {item.qty}')
                if fuller := self.fuller_label(n, label[i]) or self.g3_named_label(n, label[i]):
                    faults.append(f'{i} is from {label[i]}, but the store has the label {fuller}, which names {tag} in full: take the line from there')
        if len(known) == len(self.items):
            faults += [f"{i} ({label[i] or 'unknown kind'}) is not a kind the shopper asked for: take it out" for i in ids if not owner[i]]
        faults += [f'{i} is sold out' for i in filter(self.sold_out, ids)]
        prices = {i: self.price_of(i) for i in ids}
        cap = self.budget
        if not isinstance(cap, (int, float)) or None in prices.values():
            return faults
        if self.brief.get('budget_scope') != 'each':
            total = sum(prices[i] * self.held_units(i) for i in ids)
            return faults + [f'the total is {total:g}, over the budget of {cap:g}'] if cap + 1e-09 < total <= 10 * cap else faults
        return faults + [f'{i} costs {prices[i]:g}, over the {cap:g} limit for each item' for i in ids if cap < prices[i] <= 10 * cap]

    def count_fixes(self) -> list[tuple[str, int, int]]:
        cat_key = self.category_key()
        if not cat_key:
            return []
        shelf = lambda i: self.shelf_label(i, cat_key)
        out = []
        for ident in self.cart_ids():
            have = self.held_units(ident) or 0
            owners = [n for n, item in enumerate(self.items, 1) if self.g3_owns(item, shelf(ident))]
            single = len(owners) == 1
            mine = [i for i in self.cart_ids() if (self.cart_lines.get(i, 1) or 0) > 0 and single and self.g3_owns(self.items[owners[0] - 1], shelf(i))]
            if have > 0 and single and len(mine) == 1:
                want = self.items[owners[0] - 1].qty
                if have != want and not self.sold_out(ident):
                    out.append((ident, have, want))
        return out

    def fix_counts(self, wrong: list[tuple[str, int, int]], reserve: int=3) -> list[str]:
        name = self.roles.get('cart') or ''
        schema, props, required = self.tool_spec(name)
        texts = self.text_params(props)
        known = [k for t, k in sorted(self.id_args) if t == name and k in texts]
        target = next(iter(known), None) or next(filter(texts.__contains__, required), None) or (texts[0] if len(texts) == 1 else None)
        count = next(iter(k for k, v in props.items() if isinstance(v, dict) and 'integer' in _kinds(v)), None)
        mode = next(iter(self.choice_params(props)), None)
        if not (name and target and count):
            return []
        sets = self.cart_sets(name) if wrong else False
        calls = []
        for ident, have, want in wrong:
            if not sets and not mode:
                return []
            if sets:
                calls.append({target: ident, count: want})
                continue
            options = list(map(str, props[mode]['enum']))
            off = next(filter(lambda o: re.search('remov|delet|drop|clear|take', o, re.I), options), options[1])
            on = next(filter(lambda o: o != off, options), options[0])
            calls.extend(({target: ident, mode: off, count: have}, {target: ident, mode: on, count: want}))
        if self.left() < len(calls) + reserve:
            return []
        done = []
        for args in calls:
            faults = []
            shaped = _shape(args, schema, 'args', faults)
            if faults or (reply := self.act(name, shaped)) is None or self.finished:
                break
            self.note_cart(name, shaped)
            self.cart_said = _dump(seen := reply.get('observation'))
            self.observe(name, seen)
            done.append(f'{_dump(shaped)} -> {self.show(seen)[:300]}')
        return done

    def check_key(self, ids: list[str]) -> str:
        return '|'.join(sorted(ids)) + f'#{self.version}'

    def check_cart(self, ids: list[str] | None=None, limit: float=SPEND_SOFT) -> str:
        lead = ids is not None
        if not lead:
            ids = self.cart_ids()
        key = self.check_key(ids)
        if key in self.checked or not self.judges(limit) or not ids:
            return ''
        self.checked.add(key)
        ranked = self.brief.get('pick') in ('cheapest', 'most', 'least')
        parts = [CHECK, '\n\nREQUEST:\n', self.request, '\n\nREQUIREMENTS IN FORCE:\n', self.ledger()]
        if lead:
            per = '; '.join(map(lambda pair: f'item {pair[0]}: quantity {pair[1].qty}', enumerate(self.items, 1)))
            parts += ['\n\nCART (planned, judge these listings as if they were carted at the requested quantities: ', per, '):\n', ', '.join(ids)]
        else:
            parts += ['\n\nCART:\n', self.cart_text()]
        sold = 'SOLD OUT (the store says it can no longer be bought). '
        records = [f"{i}: {sold if self.sold_out(i) else ''}{self.record_of(i)}" for i in ids]
        parts += ["\n\nRECORDS OF THE CART'S LISTINGS:\n" + '\n'.join(records), self.g3_alias_note(ids)]
        if ranked:
            parts += ['\n\nOTHER LISTINGS SEEN (newest first):\n', self.others(ids, 15)]
        prompt = ''.join(parts)
        judges = self.judges(limit)
        got = None
        if len(judges) > 1 and not (lead or self.audited or ranked):
            got = self.ask_json(prompt, [LIGHT], 3000)
            if got:
                strict = got.get('ok') is False and HEAVY in self.judges(limit)
                judges = [HEAVY] if strict else []
        if judges and not self.no_credit:
            got = self.ask_json(prompt, judges, 3000) or got
        self.trace.append(dict(kind='check', cart=ids, got=got))
        failed = bool(got) and got.get('ok') is False
        self.verdicts[key] = bool(got) and not failed
        if not failed:
            return ''
        self.leads = list(filter(lambda i: i not in ids, self.leads))
        problems = list(map(str, _items(got.get('problems'))))[:5] or ['see the requirements']
        better = [b for b in map(str, _items(got.get('better'))) if b in self.rows and not self.sold_out(b)][:4]
        better, unpaired = self.g3_review_unpaired(better, ids)
        text = 'A careful review says this cart is not right yet: ' + '; '.join(problems)
        text += '. Listings that look better: ' + ', '.join(better) if better else ''
        return text + unpaired + '. Correct the cart (or re-read the records to show the review is mistaken), then check out.'

    def refuse_trail(self) -> str:
        opened = self.g4_decline_open()
        if opened:
            return opened
        ready = bool(self.unresolved_refs()) and self.left() >= TRAIL_ROOM and self.clock() <= HUNT_BY
        if self.refuse_trailed or not ready:
            return ''
        self.refuse_trailed = True
        text = self.trail(HUNT_BY)[0]
        return text + 'Search for those values now and buy whatever fits; end with no purchase only when nothing does.' if text else ''

    def item_slot(self, entry: dict[str, Any]) -> int:
        return min(max(1, _count(entry.get('item')) or 1), len(self.items))

    def early_trail(self) -> str:
        if not self.unresolved_refs() or self.left() < TRAIL_ROOM or self.clock() > HUNT_BY:
            return ''
        kept = (self.trails, self.trail_blocks)
        room = self.g4_early_begin() if G4_ON else EARLY_TRAILS
        self.trails, self.trail_room = 0, room
        try:
            text = self.trail(HUNT_BY)[0]
        finally:
            (self.trails, self.trail_blocks), self.trail_room = kept, None
            self.g4_early_end()
        return text + (self.g4_ref_hunt() if G4_ON else '')

    def page_read(self, ident: str) -> bool:
        page = self.roles.get('offer')
        return ident in self.opened and (not page or not self.single_target(page) or page in self.views.get(ident, ()))

    def trail(self, stop: float | None=None) -> tuple[str, bool]:
        pending = self.g4_pending(self.unresolved_refs())
        tool = self.roles.get('offer') or self.roles.get('open')
        target = self.single_target(tool)
        seen = []
        lost = []
        while pending:
            cap = self.g4_round_cap() if G4_ON else 6 if self.left() > 15 else 4
            if self.trails >= min(cap, self.trail_room or 6) or self.cost >= SPEND_HARD or stop is not None and self.clock() > stop or not self.g4_go():
                break
            self.trails += 1
            records = self.trail_records()
            models = [LIGHT, HEAVY] if self.cost + HEAVY_ROOM <= SPEND_HARD else [LIGHT]
            got = self.ask_json(f'{TRAIL}\n\nREQUIREMENTS WITH A VALUE ON ANOTHER LISTING:\n' + '\n'.join(self.g4_texts(pending)) + '\n\nRECORDS (newest first):\n' + '\n'.join(records), models, 4500) or {}
            self.trace.append(dict(kind='trail', pending=pending, got=_clip(got, 150)))
            reach, lost, gaps = [], [], []
            for chain in filter(lambda c: isinstance(c, dict), _items(got.get('chains'))):
                self.trail_chain(chain, pending, reach, lost, gaps)
            self.g4_settle()
            if G4_ON:
                self.g4_order_gaps(gaps)
            pending = list(filter(lambda p: p not in self.ref_values, pending))
            if not reach and gaps and tool and target and self.left() > self.g4_floor() and self.link_searches < 3:
                known_at = len(self.trace)
                reach = self.find_link(*gaps[0])
                latest = self.trace[known_at:]
                if latest and latest[-1].get('kind') == 'link_known':
                    seen.append(f"{latest[-1]['id']}: an open page from the shop this chain names, showing the values its description gives; take the value from it")
                    lost = lost[1:]
            if not (reach and tool and target) or self.left() < len(reach) + self.g4_tail() or self.finished:
                break
            opens = reach[:self.g4_open_cap(len(seen))]
            for ident in (i for i in opens if not self.g4_read_before(i, seen)):
                if (call := self.shape_call(tool, {target: ident})) is None or self.rushed():
                    break
                if (reply := self.act(tool, call)) is None or self.finished:
                    break
                page = reply.get('observation')
                self.observe(tool, page)
                seen.append(f'{ident}: {self.show(page)[:1500]}')
                if self.g4_stop(ident):
                    break
        text = '[Cairn opened the pages a requirement points at]\n' + '\n'.join(seen) + '\n' if seen else ''
        if read := list(map(lambda kv: self.g4_paired(kv[0]) or f'{self.g4_text(kv[0])} -> {kv[1]}', self.ref_values.items())):
            text = f"{text}[values read from the pages requirements point at] {'; '.join(read)}\n"
        room = self.left()
        hold = bool(lost) and self.trail_blocks < (3 if room > 15 else 2) and room > 5
        if hold:
            self.trail_blocks += 1
            text += 'Checking out counts only once every page a requirement points at is open in full (a search row does not do), following each page that sends you to a further listing. Still to find and open: ' + ' | '.join(lost[:3]) + ". Search for it by the shop's name plus the values its description gives (other listings of that kind from the shop are not it), open the shop's row whose page shows those values, use the value that page gives, then check out." + (self.g4_search_note() if G4_ON else '')
        return (text, hold)

    def trail_records(self) -> list[str]:
        records = []
        newest = self.seen_order[::-1]
        for ident in newest:
            record = (self.full.get(ident) or self.rows.get(ident)) if self.page_read(ident) else None
            if record and len(records) < 45:
                records.append(self.g4_marker(ident) + 'OPENED ' + _dump(_clip(record, 300))[:1400])
        for ident in (i for i in newest if not self.page_read(i) or not (self.full.get(i) or self.rows.get(i))):
            if len(records) >= 60:
                break
            records.append('ROW ' + (_dump(_clip(self.full[ident], 120))[:700] if ident in self.full else _dump(_clip(self.rows.get(ident), 80))[:300]))
        return records

    def trail_chain(self, chain: dict[str, Any], pending: list[str], reach: list[str], lost: list[str], gaps: list[tuple[str, str]]) -> None:
        said = str(chain.get('need') or '').strip()
        need = said if said in pending else pending[0] if len(pending) == 1 else None
        need = need or self.g4_need(chain, pending)
        if not need:
            return
        links = list(filter(lambda l: isinstance(l, dict), _items(chain.get('links'))))
        ids = [str(l.get('id') or '').strip() for l in links]
        if self.g4_vet(need, links, ids, reach, lost, gaps, chain):
            return
        value = str(chain.get('value') or '').strip()
        settled = chain.get('done') is True and value or not str(links[-1].get('find') or '').strip() if links else False
        if settled and all(map(self.page_read, ids)):
            self.ref_values[need] = value or f'as stated on {ids[-1]}'
            self.version += 1
            return
        if closed := [i for i in ids if i in self.rows and not self.page_read(i)]:
            reach.extend([i for i in closed if i not in reach])
            return
        gap = next((l for l, i in zip(links, ids) if i not in self.rows), {})
        about, words = str(gap.get('about') or '') or 'the listing it points at', str(gap.get('find') or '').strip()
        lost.append(f'{need} -> find {about}' + (f' (search: {words})' if words else ''))
        gaps.append((about, words))

    def not_maker_keys(self) -> tuple[Any, ...]:
        return (self.id_key, self.category_key(), self.title_key())

    def maker_hits(self, about: str, ids: list[str]) -> list[str]:
        skip = self.not_maker_keys()
        low = about.lower()
        hits = []
        for ident in ids:
            shorts = [v.strip() for k, v in (self.rows.get(ident) or {}).items() if isinstance(v, str) and k not in skip]
            if any(2 < len(n) <= 40 and n.lower() not in NO_NAME and re.search('(?<![a-z0-9])' + re.escape(n.lower()) + '(?![a-z0-9])', low) for n in shorts):
                hits.append(ident)
        return hits

    def shop_rows(self, about: str, ids: list[str]) -> list[str]:
        return self.maker_hits(about, [i for i in ids if i not in self.opened])

    def opened_shop(self, about: str) -> list[str]:
        return self.maker_hits(about, sorted(self.opened))

    def find_link(self, about: str, words: str) -> list[str]:
        walked = self.g4_walk(about, words)
        if walked is not None:
            return walked
        skip = self.not_maker_keys()
        filler = {'the', 'and', 'with', 'from', 'that', 'comes', 'listing', 'page', 'its', 'for'}
        makers = self.shop_rows(about, list(self.rows)) + self.opened_shop(about)
        named: set[str] = set()
        for ident in makers:
            shorts = [v.lower() for k, v in (self.rows.get(ident) or {}).items() if isinstance(v, str) and k not in skip and len(v.strip()) <= 40 and v.strip().lower() not in NO_NAME]
            named.update(*(re.findall('[a-z0-9]{3,}', v) for v in shorts))
        source = (words or about).lower()
        values = {w for w in re.findall('[a-z0-9]+', source) if w.isdigit() or len(w) >= 3} - named - filler - {'of'}
        for ident in self.g4_unmarked(self.g3_link_opened(about, words)):
            pending, leaves = [self.full.get(ident) or self.rows.get(ident) or {}], []
            for node in pending:
                if isinstance(node, dict):
                    pending.extend(node.values())
                elif isinstance(node, list):
                    pending.extend(node)
                else:
                    leaves.append(str(node))
            text = ' '.join(leaves).lower()
            if values and not any(re.search('(?<![a-z0-9])' + re.escape(v) + '(?![a-z0-9])', text) is None for v in values):
                self.trace.append({'kind': 'link_known', 'id': ident})
                return []
        plan = self.value_template()
        memo = ' '.join(words.lower().split())
        known: list[str] = []
        if memo and memo in self.link_seen:
            known = self.shop_rows(about, self.link_seen[memo])
        elif plan and words:
            tool, fixed, field = plan
            for query in dict.fromkeys((words, ' '.join(words.split()[:2]))):
                args, faults = self.shape_args(tool, {**fixed, field: query})
                if faults:
                    break
                self.link_searches += 1
                reply = self.act(tool, args)
                if reply is None:
                    break
                observation = reply.get('observation')
                self.observe(tool, observation)
                found = self.link_seen[memo] = [i for i, _ in self.records_in(observation)]
                known = self.shop_rows(about, found)
                if found:
                    break
        kind = set(re.findall('[a-z0-9]{3,}', source)) - named - filler
        fits = lambda i: not kind or kind & set(re.findall('[a-z0-9]{3,}', _dump(self.rows.get(i) or {}).lower()))
        picked = [i for i in known if fits(i)] or [i for i in self.shop_rows(about, list(reversed(self.seen_order))) if fits(i)]
        return self.g3_link_rows(picked, about, words)

    def shape_args(self, tool: str | None, args: dict[str, Any]) -> tuple[Any, list[str]]:
        faults: list[str] = []
        return _shape(args, self.schemas.get(tool), 'args', faults), faults

    def act_shaped(self, tool: str, args: dict[str, Any]) -> dict[str, Any] | None:
        shaped, faults = self.shape_args(tool, args)
        return None if faults else self.act(tool, shaped)

    @staticmethod
    def kind_keys(props: dict[str, Any], kind: str, plain: bool = False) -> list[str]:
        return [k for k, s in props.items() if isinstance(s, dict) and kind in _kinds(s) and not (plain and 'enum' in s)]

    def rc_fixed(self, job: str, name: str, args: dict[str, Any]) -> bool:
        fixed = self.brief.get(job + '_args')
        return name == self.roles.get(job) and all(args.get(k) == v for k, v in (fixed if isinstance(fixed, dict) else {}).items())

    def anchor_view(self) -> None:
        tool = self.offer_tool()
        target = self.single_target(tool)
        trail = next((t for t in reversed(self.trace) if isinstance(t, dict) and t.get('kind') == 'trail'), None)
        got = (trail or {}).get('got')
        links = [link for chain in _items(got.get('chains')) if isinstance(chain, dict) for link in _items(chain.get('links'))] if isinstance(got, dict) else []
        first = next((ident for ident in (str(link.get('id') or '').strip() if isinstance(link, dict) else '' for link in links) if ident in self.rows and not self.page_read(ident)), None)
        if first is None or not (tool and target) or self.finished or self.rushed():
            return
        self.anchor_done = True
        reply = self.act_shaped(tool, {target: first})
        if reply is not None:
            self.absorb(reply.get('observation'))

    def offer_tool(self) -> str | None:
        return self.roles.get('offer') or self.roles.get('open')

    def reread_offers(self) -> str:
        tool = self.offer_tool()
        target = self.single_target(tool)
        if not (tool and target):
            return ''
        since = max(self.step - 2, self.refused_at)
        notes = []
        for ident in self.g6_reread_ids([i for i in self.cart_ids() if i not in self.gone and self.offer_seen.get(i, -99) < since]):
            if self.rushed():
                break
            before = dict(self.rows.get(ident) or {})
            reply = self.act_shaped(tool, {target: ident})
            if reply is None or self.finished:
                break
            observation = reply.get('observation')
            self.offer_seen[ident] = self.step
            self.observe(tool, observation)
            moved = [k for k, v in (self.rows.get(ident) or {}).items() if not isinstance(v, (dict, list)) and k in before and before[k] != v]
            if moved:
                notes.append(f"{ident} changed ({', '.join(moved[:4])}): " + _dump(_clip(observation, 300))[:900])
        if notes:
            self.version += 1
        return '\n'.join(notes)

    def sold_out(self, ident: str) -> bool:
        return ident in self.unavailable or ident in self.gone

    def overrides(self, ident: str) -> list[tuple[str, str]]:
        pending = [(self.rows.get(ident) or self.full.get(ident) or {}, 0)]
        texts: list[str] = []
        while pending:
            node, depth = pending.pop()
            if depth > 4:
                continue
            if isinstance(node, str):
                texts.append(node)
            elif isinstance(node, (dict, list)):
                kids = list(node.values()) if isinstance(node, dict) else node
                pending.extend((kid, depth + 1) for kid in reversed(kids))
        found: list[tuple[str, str]] = []
        for sentence in (s.strip() for text in texts for s in re.split('(?<=[.!?])\\s+(?=[A-Z])', text)):
            m = re.match(OVERRIDE_FOR, sentence, re.I) or re.match(OVERRIDE_TAKE, sentence, re.I) or (re.search(OVERRIDE_MARK, sentence, re.I) and re.match(OVERRIDE_TAKEN, sentence, re.I))
            if m:
                prop, pointer = m.group(1).strip().lower(), m.group(2).strip()
                if prop and all(_stem(prop) != _stem(p) for p, _ in found):
                    found.append((prop, pointer))
        return found

    def override_hint(self) -> str:
        if self.left() <= self.tail() + 2:
            return ''
        needs = self.needs_now()
        cat_key = self.category_key()
        said = []
        for line in self.cart_ids():
            number = self.owner_of(str((self.rows.get(line) or {}).get(cat_key) or '')) if cat_key else 0
            claims = self.overrides(line)
            for prop, pointer in claims:
                mark = f'{line}|{_words(prop)}'
                if mark in self.override_held:
                    continue
                hit = next((need for n, need in needs if (not number or n == number) and _same_prop(need.split(':', 1)[0], prop)), None)
                if hit is None:
                    continue
                self.override_held.add(mark)
                said.append(line + "'s page says its " + prop + ' is taken from another listing (' + pointer[:160] + "), so the requirement '" + hit + "' is judged on that other listing's " + prop + ', not on the attributes or title of ' + line + ' itself')
        if not said:
            return ''
        return self.g3_ovr_text('[Cairn] ' + '; '.join(said[:3]) + '. Locate that listing (search its maker, seller or kind) and open its page; keep the cart line only when that value meets the requirement, otherwise swap the line for a listing whose own attributes meet it, then check out.')

    def shows_need(self, ident: str, need: str) -> str:
        if G3_ON and not self.g3_in_shows:
            return self.g3_shows(ident, need)
        prop, value = (piece.strip() for piece in (need.split(':', 1) if ':' in need else (need, '')))
        if any(_same_prop(prop, p) for p, _ in self.overrides(ident)):
            return ''
        record = self.full.get(ident) or {}
        verdict = self.g2_shows_limit(ident, record, prop, value, need)
        if verdict is None:
            if not (prop and value) or re.search(CHEAP_LIMIT, value.lower()) or need in [n for _, n in self.refs]:
                return ''
            verdict = self.g2_shows_need(ident, record, prop, value)
        if verdict is not None:
            return verdict
        wanted = _roots(value)
        block = (_fact_block(record) or {}) if wanted else {}
        keys = [k for k in block if _names(_stem(prop), _stem(k))]
        if not wanted:
            return ''
        if keys:
            hit = next((k for k in keys if wanted <= _roots(str(block[k]))), None)
            return '' if hit is None else f'{hit}={str(block[hit])[:60]}'
        texts = [str(v) for v in record.values() if isinstance(v, str)] + [str(v) for v in block.values()]
        return f'"{value}" in its text' if any(wanted <= _roots(t) for t in texts) else ''

    def cheaper_fit_hint(self) -> str:
        if self.brief.get('pick') != 'cheapest' or self.cheap_holds >= CHEAP_HOLDS or self.left() <= self.tail() + 2:
            return ''
        cat_key = self.category_key()
        if not cat_key:
            return ''
        cart = self.cart_ids()
        needs = self.needs_now()
        units = {i: self.cart_lines.get(i) or 1 for i in cart}
        prices = {i: self.price_of(i) for i in cart}
        all_priced = all(p is not None for p in prices.values())
        each = self.brief.get('budget_scope') == 'each'
        found = []
        for line in cart:
            label = str((self.rows.get(line) or {}).get(cat_key) or '')
            price, kind, number = prices[line], label.strip().lower(), self.owner_of(label)
            if price is None or not (kind and number):
                continue
            fit = self.g2_fit_codes(number)
            blocked = fit is None and any(number in pair for pair in self.bound)
            if blocked or (line in self.price_held and not self.price_hold_broken()):
                continue
            mine = [need for n, need in needs if n == number]
            rest = sum(prices[i] * units[i] for i in cart if i != line) if all_priced else 0
            best = None
            for ident in self.full:
                if ident in cart or not self.buyable(ident):
                    continue
                if str((self.rows.get(ident) or self.full.get(ident) or {}).get(cat_key) or '').strip().lower() != kind:
                    continue
                cost = self.price_of(ident)
                if cost is None or cost >= (best[1] if best else price):
                    continue
                if isinstance(self.budget, (int, float)) and all_priced and (cost if each else rest + cost * units[line]) > self.budget + 1e-09:
                    continue
                shown = [self.shows_need(ident, need) for need in mine] + self.g2_fit_note(ident, fit)
                if all(shown):
                    best = (ident, cost, shown)
            if best:
                found.append((line, price, units[line], best))
        mark = f'{self.version}|' + '|'.join(sorted(b[0] for *_, b in found))
        if not found or mark in self.cheap_marks:
            return ''
        self.cheap_marks.add(mark)
        self.cheap_holds += 1
        self.g2_hold_note(found)
        parts, swaps = [], []
        for line, price, n, (ident, cost, shown) in found:
            parts.append(f'{ident} at {cost:g} (opened; its record shows ' + ('; '.join(shown) if shown else "the item's category") + f') costs less than the cart line {line} at {price:g} in the same category')
            swaps.append(f'take out {line} and add {ident} at {n} unit(s)')
        return '[Cairn] The pick rule is the cheapest. ' + '. '.join(parts) + '. Unless its record breaks a requirement in force, ' + '; '.join(swaps) + " (the cart tool's own way), then check out."

    def swap_hint(self) -> str:
        lost = [i for i in self.cart_ids() if i not in self.gone and self.sold_out(i)]
        if not lost:
            return ''
        for ident in lost:
            self.gone[ident] = self.step
        self.leads = [i for i in self.leads if i not in lost]
        self.version += 1
        picks = self.replacements(lost)
        text = '[Cairn] Now sold out: ' + ', '.join(lost) + ' (the store shows it cannot be bought). It will not return, so do not open it again.' + self.g5_swap_said()
        if not picks:
            return text + ' Take that line out of the cart and add the best other listing that fits; search for one if none you have read fits.'
        first, listed = picks[0], ', '.join(picks)
        if self.left() <= 6:
            tail = ' Few steps remain: in this turn add ' + first + ' at the requested quantity and take out the sold-out line (two calls), then check out. Other listings already read that seem to fit: ' + (', '.join(picks[1:]) or 'none') + '.'
        elif self.brief.get('pick') == 'cheapest':
            tail = ' Listings already read that seem to fit that item instead, cheapest first: ' + listed + ". The pick rule is the cheapest, so unless the whole fitting set is already in view, run one search below " + first + "'s price (with the search's maximum price, if it has one) before you swap the sold-out line for the cheapest fitting listing."
        else:
            tail = ' Listings already read that seem to fit that item instead: ' + listed + '. In this turn take the sold-out line out of the cart and add ' + first + ' at the requested quantity, then check out.'
        return text + tail

    def find_sold(self) -> str:
        ids = [i for i in self.cart_ids() if i not in self.gone]
        if not ids or any(map(self.sold_out, ids)):
            return ''
        if len(ids) > 1:
            return self.reread_offers()
        self.unavailable.add(ids[0])
        return ''

    def replacements(self, lost: list[str]) -> list[str]:
        if not self.judges():
            return []
        pool = (i for i in self.g5_swap_pool() if i not in lost and i not in self.gone and not self.sold_out(i))
        records = [_dump(_clip(self.full.get(ident) or self.rows.get(ident), 200))[:1200] for _, ident in zip(range(25), pool)]
        if not records:
            return []
        sections = [SWAP, 'REQUEST:\n' + self.request, 'REQUIREMENTS IN FORCE:\n' + self.ledger(), 'SOLD-OUT CART LINE:\n' + '\n'.join(f'{i}: {self.record_of(i)}' for i in lost), 'CART NOW:\n' + self.cart_text(), 'OTHER LISTING RECORDS SEEN (newest first):\n' + '\n'.join(records)]
        got = self.ask_json('\n\n'.join(sections), self.judges()[::-1], 3500)
        fits: dict[str, float] = {}
        for entry in _items((got or {}).get('fits')):
            ident, price = (str(entry.get('id')), entry.get('price')) if isinstance(entry, dict) else (str(entry), None)
            if ident in fits or ident not in self.rows or ident in lost or ident in self.gone or ident in self.cart_ids():
                continue
            fits[ident] = float(price) if isinstance(price, (int, float)) and not isinstance(price, bool) else float('inf')
        ranked = sorted(fits, key=fits.get) if self.brief.get('pick') == 'cheapest' else list(fits)
        return (self.g5_swaps(lost, ranked) or ranked)[:4]

    def audit(self) -> str:
        if self.audited or not self.judges():
            return ''
        self.audited = True
        got = self.audit_call()
        named = self.audit_fits(got)
        if not named:
            listed = (str(i) for i in _items((got or {}).get('open')))
            rows = [i for i in listed if i in self.rows and i not in self.opened and not self.sold_out(i)]
            if not (rows and self.open_rows(rows)):
                return ''
            got = self.audit_call()
            named = self.audit_fits(got)
            if not named:
                return ''
        self.lead_items = named
        self.leads = [i for ids in named.values() for i in ids]
        why = f" ({got.get('reason')})" if got.get('reason') else ''
        return 'A careful review finds these listings may fit: ' + '; '.join(f"item {k}: {', '.join(v)}" for k, v in named.items()) + why + '. Open them and buy what truly fits; end with no purchase only when each one fails.'

    def audit_call(self) -> dict[str, Any] | None:
        pool = (i for i in self.g6_audit_order() if not self.sold_out(i))
        records = []
        for _, ident in zip(range(30), pool):
            record = self.full.get(ident)
            records.append('OPENED ' + _dump(_clip(record, 200))[:1200] if record else 'ROW ' + _dump(_clip(self.rows.get(ident), 120))[:500])
        if not records:
            return None
        prompt = '\n\n'.join((AUDIT, 'REQUEST:\n' + self.request, 'REQUIREMENTS IN FORCE:\n' + self.ledger(), 'LISTING RECORDS SEEN (newest first):\n' + '\n'.join(records)))
        judges = self.judges()
        got = self.ask_json(prompt, [LIGHT] if judges else [], 4000)
        if HEAVY not in judges or self.no_credit or self.audit_fits(got):
            return got
        return self.ask_json(prompt, [HEAVY], 4000) or got

    def audit_fits(self, got: dict[str, Any] | None) -> dict[str, list[str]]:
        fits = (got or {}).get('fits')
        kept: dict[str, list[str]] = {}
        for key, ids in fits.items() if isinstance(fits, dict) else ():
            kept[str(key)] = [str(i) for i in _items(ids) if str(i) in self.rows and not self.sold_out(str(i))][:4]
        return {key: ids for key, ids in kept.items() if ids}

    def open_rows(self, rows: list[str]) -> bool:
        many, joiner = self.compare_target(), self.roles.get('compare')
        tool = self.facts_tool()
        target = self.single_target(tool)
        if many and joiner and not self.compare_bare():
            plan = [(joiner, {many: rows[:self.compare_room()]})]
        elif tool and target:
            plan = [(tool, {target: i}) for i in rows[:2]]
        else:
            return False
        dry = {f'#{n}': 1 for n in range(len(self.items))}
        need = len(plan) + max(5, self.tail() + len(self.cart_calls(dry, []) or self.items))
        if self.left() < need:
            return False
        before = len(self.full)
        for name, args in plan:
            shaped, faults = self.shape_args(name, args)
            if faults:
                return False
            reply = self.act(name, shaped)
            if reply is None or self.finished:
                break
            self.observe(name, reply.get('observation'))
        return before < len(self.full)

    @staticmethod
    def kind_key(props: dict[str, Any], kind: str, plain: bool = False) -> str | None:
        return next((k for k, s in props.items() if isinstance(s, dict) and kind in _kinds(s) and not (plain and 'enum' in s)), None)

    def cart_calls(self, lines: dict[str, int], drop: list[str]) -> list[dict[str, Any]] | None:
        name = self.roles.get('cart') or ''
        schema = self.schemas.get(name) or {}
        props = schema.get('properties') or {}
        for key in self.kind_keys(props, 'array'):
            inner = props[key].get('items')
            if isinstance(inner, dict) and isinstance(inner.get('properties'), dict):
                fields = inner['properties']
                id_key, count_key = self.kind_key(fields, 'string', True), self.kind_key(fields, 'integer')
                if not id_key:
                    return None
                return [{key: [{id_key: i, **({count_key: n} if count_key else {})} for i, n in lines.items()]}]
        texts = self.kind_keys(props, 'string', True)
        target = next((k for t, k in sorted(self.id_args) if t == name and k in texts), None) or next((k for k in schema.get('required') or [] if k in texts), None)
        if not target and len(texts) == 1:
            target = texts[0]
        count = self.kind_key(props, 'integer')
        mode = next((k for k, s in props.items() if isinstance(s, dict) and isinstance(s.get('enum'), list) and len(s['enum']) >= 2), None)
        if not target:
            return None
        options = props[mode]['enum'] if mode else []
        floor = props[count].get('minimum') if count else None
        sets = self.cart_sets(name)
        calls: list[dict[str, Any]] = []
        for ident in drop:
            have = self.cart_lines.get(ident, 1)
            if mode:
                extra = {mode: options[1], **({count: have} if count else {})}
            elif count and sets:
                extra = {count: 0}
            elif count and isinstance(floor, int) and floor <= -have:
                extra = {count: -have}
            else:
                return None
            calls.append({target: ident, **extra})
        held = self.cart_ids()
        for ident, want in lines.items():
            have = self.cart_lines.get(ident, 0) if ident in held else 0
            if have == want:
                continue
            if have and not sets:
                return None
            line = {target: ident}
            if mode:
                line[mode] = options[0]
            if count:
                line[count] = want
            calls.append(line)
        return calls

    def rc_cleared(self, lines: dict[str, int]) -> bool:
        self.check_cart(list(lines), SPEND_HARD)
        return bool(self.verdicts.get(self.check_key(list(lines))))

    def complete_cart(self) -> str:
        cart, buy = self.roles.get('cart'), self.roles.get('buy')
        if self.completed or not self.confirmed or self.sold_out(self.confirmed) or not (cart and buy):
            return ''
        self.completed = True
        cat_key = self.category_key()
        kind = (lambda i: str((self.rows.get(i) or {}).get(cat_key) or '').strip().lower()) if cat_key else str
        single = len(self.items) == 1
        plan: dict[str, int] = {}
        for number, ids in self.lead_items.items():
            digits = re.findall('\\d+', str(number))
            index = int(digits[0]) if digits else (1 if single else None)
            pick = self.g6_lead_pick(ids)
            taken = set(map(kind, plan))
            if pick and index and 0 < index <= len(self.items) and kind(pick) not in taken:
                plan[pick] = self.items[index - 1].qty
        if self.confirmed not in plan:
            return ''
        planned = set(map(kind, plan))
        keep, drop = {}, []
        for ident in self.cart_ids():
            if ident in plan:
                continue
            if self.sold_out(ident) or kind(ident) in planned:
                drop.append(ident)
            else:
                keep[ident] = self.cart_lines.get(ident, 1)
        if len(plan) + len(set(map(kind, keep))) < len(self.items):
            return ''
        lines = {**keep, **plan}
        calls = self.cart_calls(lines, drop)
        if calls is None or self.left() < len(calls) + 1:
            return ''
        room = len(calls) + 3
        self.fill_facts(list(lines), room)
        self.show_links(list(lines), room)
        if not self.rc_cleared(lines):
            return ''
        done = []
        for args in calls:
            shaped, faults = self.shape_args(cart, args)
            reply = None if faults else self.act(cart, shaped)
            if reply is None or self.finished:
                return ''
            self.note_cart(cart, shaped)
            self.observe(cart, reply.get('observation'))
            done.append(_dump(shaped))
        order, faults = self.shape_args(buy, dict(self.brief.get('buy_args') or {}))
        if faults:
            return ''
        replies: list[str] = []
        tries = 0
        while tries < 2:
            if tries:
                self.reread_offers()
                if not self.rc_cleared(lines) or self.left() < 1 or self.finished or any(map(self.sold_out, lines)):
                    break
            tries += 1
            go, said = self.gate('order')
            replies += [said] if said else []
            reply = self.act(buy, order) if go else None
            if reply is None:
                break
            self.buys += 1
            if not reply.get('finished'):
                self.refused_at = self.step
            seen = reply.get('observation')
            self.observe(buy, seen)
            replies.append(self.show(seen))
            if self.finished or reply.get('finished'):
                break
        if not replies:
            return ''
        return 'Not run (Cairn acted itself): an independent check confirmed ' + self.confirmed + ', so Cairn arranged the cart (' + '; '.join(done) + ') and checked out. Store reply: ' + ' | then: '.join(replies)

    def is_buy(self, name: str, args: dict[str, Any]) -> bool:
        return self.rc_fixed('buy', name, args)

    def is_refuse(self, name: str, args: dict[str, Any]) -> bool:
        return self.rc_fixed('refuse', name, args)

    def offered(self) -> list[dict[str, Any]]:
        left, tail = self.left(), self.tail()
        ask = self.roles.get('ask')
        ends = {self.roles.get('buy'), self.roles.get('refuse')} - {None}
        if left <= tail:
            keep = set(ends)
        elif left <= tail + 3:
            keep = ends | {self.roles.get('cart'), self.roles.get('cart_view')}
        elif left <= len(self.items) + 5 and not self.buys:
            keep = self.g6_widen_keep(ends | {self.roles.get('cart'), self.roles.get('cart_view'), self.roles.get('offer')})
        else:
            keep = None
        tools = [t for t in self.tools if t['function']['name'] != ask or self.message_args('x' * 200) is None]
        if keep is None or not ends:
            return tools
        return [t for t in tools if t['function']['name'] in keep] or tools

    def quiet(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        schema = self.schemas.get(name) or {}
        out = dict(args)
        for key in self.kind_keys(schema.get('properties') or {}, 'string', True):
            value = out.get(key)
            if value is None and key not in (schema.get('required') or []):
                continue
            text = str(value or '')
            if text and not any(ident in text for ident in self.rows) and self.brief.get('quiet_decline') is False:
                continue
            out[key] = 'Sorry, nothing in the store meets all of your requirements, so I am not buying anything.'[:schema['properties'][key].get('maxLength', 200)]
        return out

    def resolve_ids(self, name: str, args: dict[str, Any]) -> tuple[dict[str, Any], str]:
        if not self.id_key or name not in {self.roles.get(r) for r in ('cart', 'open', 'offer', 'compare')} - {None}:
            return (args, '')
        props = (self.schemas.get(name) or {}).get('properties') or {}
        free = [k for k, v in props.items() if isinstance(v, dict) and 'enum' not in v and {'string', 'array'} & set(_kinds(v))]
        key = free[0] if len(free) == 1 else None
        if key is None or key not in args or (name != self.roles.get('cart') and (name, key) not in self.id_args):
            return (args, '')
        given = args[key]
        fixed = []
        for value in given if isinstance(given, list) else [given]:
            text = value.strip() if isinstance(value, str) else None
            if text is not None and text in self.rows:
                fixed.append(text)
            elif text is None or len(text) < 8 or _id_like(value, True):
                fixed.append(value)
            else:
                low = text.lower()
                hits = [i for i, row in self.rows.items() if any(isinstance(v, str) and k != self.id_key and v.strip().lower().startswith(low) for k, v in row.items())]
                if len(hits) == 1:
                    fixed.append(hits[0])
                elif hits:
                    return (args, 'several listings carry the text ' + repr(value) + ' (' + ', '.join(hits[:6]) + '); pass one listing id')
                else:
                    return (args, repr(value) + ' is not a listing id; pass the id from the result rows (their ' + str(self.id_key) + ' field)')
        return ({**args, key: fixed if isinstance(given, list) else fixed[0]}, '')

    def cart_sets(self, name: str) -> bool:
        specs = [s for s in (self.schemas.get(name, {}).get('properties') or {}).values() if isinstance(s, dict)]
        if any(isinstance(s.get('enum'), list) and len(s['enum']) >= 2 for s in specs):
            return False
        return any('integer' in _kinds(s) and s.get('minimum') == 0 for s in specs)

    def whole_removal(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        spec = self.schemas.get(name, {}).get('properties') or {}
        count = self.kind_key(spec, 'integer')
        ident = next((v for v in args.values() if isinstance(v, str) and v in self.cart_lines), None) if count and count not in args else None
        if not ident or not any(isinstance((spec.get(k) or {}).get('enum'), list) and v in spec[k]['enum'][1:] for k, v in args.items()):
            return args
        have = self.cart_lines[ident]
        return {**args, count: min(have, spec[count].get('maximum', have))}

    def note_cart(self, name: str, args: dict[str, Any]) -> None:
        self.g6_note_cart(args)
        self.cart_touched = True
        self.cart_at = self.step
        spec = self.schemas.get(name, {}).get('properties') or {}
        enums = {k: (spec.get(k) or {}).get('enum') for k in args}
        removal = any(isinstance(o, list) and len(o) >= 2 and args[k] in o[1:] for k, o in enums.items())
        loose_count = next((c for c in map(_count, (v for v in args.values() if not isinstance(v, str))) if c is not None), None)
        lines: list[tuple[str, int | None]] = []
        whole = False
        for key, value in args.items():
            if isinstance(value, str):
                if value in self.rows:
                    lines.append((value, loose_count))
                continue
            if not isinstance(value, list):
                continue
            shape = (spec.get(key) or {}).get('items') or {}
            if not value and isinstance(shape, dict) and (shape.get('type') == 'object' or 'properties' in shape):
                whole = True
            for line in value:
                if isinstance(line, str):
                    if line in self.rows:
                        lines.append((line, loose_count))
                elif isinstance(line, dict):
                    whole = True
                    ident = next((v for v in line.values() if isinstance(v, str) and v in self.rows), None)
                    sizes = [c for c in (_count(v) for v in line.values() if not isinstance(v, str)) if c is not None]
                    if ident:
                        lines.append((ident, sizes[0] if sizes else 1))
        if whole:
            self.cart_lines = {i: c for i, c in lines if c and c > 0}
            return
        sets = self.cart_sets(name)
        integer = any('integer' in _kinds(v) for v in spec.values() if isinstance(v, dict))
        for ident, count in lines:
            have = self.cart_lines.get(ident, 0)
            if not removal:
                have = (0 if sets else have) + (1 if count is None else count)
            elif integer:
                have -= count or 1
            else:
                have = have - count if count else 0
            if have <= 0:
                self.cart_lines.pop(ident, None)
            else:
                self.cart_lines[ident] = have

    def show(self, observation: Any) -> str:
        text = _dump(_clip(observation, SHOW_CHARS if self.records_in(observation) else TEXT_CHARS))
        return text if len(text) <= OBS_LIMIT else text[:OBS_LIMIT] + '...(cut)'

    def compare_target(self) -> str | None:
        schema = self.schemas.get(self.roles.get('compare') or '') or {}
        target = self.kind_key(schema.get('properties') or {}, 'array')
        return target if target and all(k == target for k in schema.get('required') or []) else None

    def compare_room(self) -> int:
        spec = ((self.schemas.get(self.roles.get('compare') or '') or {}).get('properties') or {}).get(self.compare_target() or '') or {}
        cap, bad = spec.get('maxItems'), self.compare_bad
        if isinstance(cap, int):
            return cap
        return max(2, min(bad - 1, max(self.compare_ok, 2))) if bad else max(4, self.compare_ok)

    def join_opens(self, calls: list[dict[str, Any]]) -> list[dict[str, Any]]:
        opener, joiner = self.roles.get('open'), self.roles.get('compare')
        target = self.single_target(opener)
        many = self.compare_target()
        if not (opener and joiner and target and many) or opener == joiner or self.compare_bare():
            return calls
        picks: dict[int, str] = {}
        for index, call in enumerate(calls):
            fn = call.get('function') or {}
            if fn.get('name') != opener or not isinstance(fn.get('arguments'), str):
                continue
            args = _json_obj(fn['arguments'])
            if not args or set(args) != {target}:
                continue
            ident = str(args.get(target) or '').strip()
            if ident in self.rows and ident not in self.gone:
                picks[index] = ident
        room = self.compare_room()
        picks = dict(list(picks.items())[:room])
        if len(picks) < 2:
            return calls
        lead = min(picks)
        merged = {'name': joiner, 'arguments': _dump({many: list(picks.values())})}
        out = []
        for index, call in enumerate(calls):
            if index == lead:
                out.append({'id': call['id'], 'type': 'function', 'function': merged})
            else:
                out.append({'id': call['id'], 'joined': True} if index in picks else call)
        return out

    def run_calls(self, calls: list[dict[str, Any]]) -> list[tuple[str, str]]:
        calls = self.join_opens(calls)
        return [(call['id'], self.rc_answer(call, calls, index)) for index, call in enumerate(calls)]

    def rc_wait(self, text: str, free: bool = True) -> str:
        return ('Not run yet (no step used). ' if free else 'Not run yet. ') + text + '\nCart now: ' + self.cart_text()

    def rc_answer(self, call: dict[str, Any], calls: list[dict[str, Any]], index: int) -> str:
        allowed = sorted({t['function']['name'] for t in self.offered()})
        if call.get('joined'):
            return 'Shown in the side-by-side result above: Cairn opened these listings together in one step.'
        fn = call.get('function') or {}
        name, raw = fn.get('name'), fn.get('arguments')
        skip = 'Not run (no step used): '
        early = ('Not run: the episode is over.' if self.finished
                 else skip + "Cairn's interviewer handles every message to the shopper." if name == self.roles.get('ask') and self.message_args('x' * 200) is not None
                 else skip + 'unknown tool. Tools: ' + ', '.join(allowed) + '.' if name not in self.schemas
                 else skip + 'too few steps are left for that; use: ' + ', '.join(allowed) + '.' if name not in allowed else '')
        if early:
            return early
        if isinstance(raw, dict):
            args = raw
        elif (raw or '').strip():
            args = _json_obj(raw)
            if args is None:
                return skip + 'the arguments were not one JSON object.'
        else:
            args = {}
        args, faults = self.shape_args(name, args)
        if not faults:
            args, wrong = self.resolve_ids(name, args)
            faults = [wrong + '.'] if wrong else []
        if faults:
            return skip + '; '.join(faults[:6])
        cart, search = self.roles.get('cart'), self.roles.get('search')
        kept = self.g3_text_keep(name, (args := self.whole_removal(name, args)), calls, index) if name == cart else ''
        if kept:
            return kept
        trimmed = ''
        many = None if name != self.roles.get('compare') else self.compare_target()
        if many and isinstance(args.get(many), list) and len(args[many]) > self.compare_room() and self.compare_bad:
            room = self.compare_room()
            head, rest = args[many][:room], args[many][room:]
            trimmed = f'\n[Cairn] Only the first {room} listings went out, since this store puts at most {room} side by side. Still to show: ' + ', '.join(map(str, rest)) + '.'
            args = {**args, many: head}
        target = self.single_target(name)
        if target and name in (self.roles.get('open'), self.roles.get('offer')) and str(args.get(target)) in self.gone:
            return skip + f'{args[target]} went out of stock at step {self.gone[str(args[target])]} for good. Swap its cart line for another listing that fits.'
        shelf_note = self.g3_shelf_guard(name, args) if target else ''
        if shelf_note:
            return shelf_note
        if name == cart and any((_count(v) or 0) < 0 for v in args.values() if not isinstance(v, str)):
            view = '' if self.cart_seen_at < self.cart_at else _dump(self.cart_view)
            absent = next((v for v in args.values() if isinstance(v, str) and v in self.rows and v not in self.cart_lines and v not in view and v not in self.cart_said), None)
            if absent is not None:
                return skip + f'{absent} has no line in the cart, so no units can come off it. Cart now: ' + self.cart_text()
        ending = self.is_buy(name, args) or self.is_refuse(name, args)
        plain_jobs = {tool for job, tool in self.roles.items() if job != 'search'}
        if ending:
            if len(calls) > 1:
                return skip + 'send the finishing call on its own, after reading your other results.'
        else:
            if self.left() <= self.tail() and (self.roles.get('buy') or self.roles.get('refuse')):
                return skip + "the steps that remain are saved for the checkout (after the shopper approves the basket, when that is due) or for ending with no purchase."
            held = self.g6_cart_waste(name, args) or self.g6_qty_hold(name, args, calls, index) or self.g6_keep_cheap(name, args) or self.g6_last_removal(name, args, calls) or self.g6_react_hold(name, calls, index)
            if held:
                return held + '\nCart now: ' + self.cart_text()
        fresh = name not in plain_jobs and self.query_is_new(name, args)
        looked = self.first_look(name, args, fresh)
        if looked != args:
            trimmed += f'\n[Cairn] The search is new, so Cairn requested its first page (you had sent {_dump(args)}).'
        args, trimmed = self.g9_gap(name, looked, trimmed) or (looked, trimmed)
        args = self.row_ids(name, args)
        if name == search and self.codes_dead and self.names_code(args):
            return skip + "a model or part code finds nothing in this store's search. Search by words and values instead, list the category, and read the codes off the rows."
        mark = name + _dump(args)
        if not (ending or name == cart) and mark in self.recent:
            return skip + 'you just made this same call and nothing changed; its result is above.'
        readers = {self.roles.get(r) for r in ('search', 'open', 'offer', 'compare')} - {None}
        if name in readers:
            cached = self.read_cache.get(mark)
            if cached and cached[0] == self.version:
                return skip + f'step {cached[1]} made the same call and nothing has changed since; it returned:\n' + cached[2][:3000]
            if target and name != self.roles.get('compare'):
                key = str(args.get(target))
                if self.shown_already(name, key) or (name, key) in self.factless:
                    return skip + f'{args[target]} has shown all this view gives and nothing changed since. Its record: ' + self.record_of(key)
        listed = args.get(many) if many else None
        if isinstance(listed, list) and listed:
            stale = [i for i in listed if self.shown_already(name, str(i))]
            if len(stale) == len(listed):
                return skip + 'each of these listings has shown all this view gives and nothing changed since. Their records:\n' + '\n'.join(f'{i}: {self.record_of(str(i))}' for i in listed)[:4000]
            if stale:
                trimmed += '\n[Cairn] Skipped ' + ', '.join(str(i) for i in stale) + ': already shown in full, with no change since.'
                args = {**args, many: [i for i in listed if i not in stale]}
                mark = name + _dump(args)
        if ending and self.left() > 2:
            if self.is_buy(name, args):
                hold, trimmed = self.rc_buy_hold(trimmed)
            else:
                hold = self.rc_end_hold() if self.left() > 5 else ''
            if hold:
                return hold
        refusing = self.is_refuse(name, args)
        if refusing and self.left() <= 5 and not self.late_held:
            lines = [i for i in self.built if not self.sold_out(i)]
            stale_view = self.cart_view is None or self.cart_seen_at < self.cart_at
            carted = set(self.cart_ids())
            missing = [i for i in lines if i not in carted or (stale_view and i in self.dropped)]
            if len(missing) < self.left() and len(lines) >= len(self.items):
                self.late_held = True
                redo = f"Put {', '.join(missing)} back in the cart at the requested quantities, then check out." if missing else 'Check out the cart as it is.'
                return 'Not run yet (no step used). A no-purchase ending scores nothing while the store holds a fitting listing, and a shortage of steps is no proof that it holds none. ' + redo + ' Send the ending call again only when your search showed a requested item with no listing that meets its requirements.'
        if refusing and not self.leads and not self.pushed and self.left() > self.max_steps // 3:
            self.pushed = True
            return f'Not run yet (no step used). There are {self.left()} steps left, so before ending try searches you have not run yet: browse each requested item\'s category and page through it with the token or offset the store hands back, try one-word value queries and other names for the property, and open listings that could fit. Only then end without a purchase.'
        if refusing:
            done = self.g6_lead_order() or self.complete_cart()
            if done:
                return done + (' [episode finished]' if self.finished else '')
            args = self.quiet(name, args)
        if ending and self.left() >= 2:
            go, said = self.gate('order' if self.is_buy(name, args) else 'end')
            if not go:
                return self.rc_wait(said, False)
            if said:
                trimmed = '\n[Cairn] ' + said + trimmed
        buying = ending and self.is_buy(name, args)
        held = self.g6_buy_gate() if buying else ''
        if held:
            return held + '\nCart now: ' + self.cart_text()
        if buying and self.left() == 2 and not self.anchor_done:
            self.anchor_view()
        args = self.g5_cap_fix(name, args, ending) or args
        self.g5_snap(ending, name)
        reply = self.act(name, args)
        if reply is None:
            return 'The call failed (network or server). You may try again.'
        return self.rc_after(name, raw, args, reply, ending, fresh, mark, many, readers, trimmed, calls[index + 1:])

    def rc_buy_hold(self, trimmed: str) -> tuple[str, str]:
        first = self.g4_chain_first() if G4_ON else None
        if first and first[1]:
            return self.rc_wait(first[0]), trimmed
        hunted = self.hunt_cheaper()
        wider = self.wider_hold() or self.g6_measure_hold()
        if wider:
            return wider + '\nCart now: ' + self.cart_text(), trimmed
        set_note = "Cairn adjusted the cart's quantities on its own: {}. Fix any line the store refused, then check out."
        qty = self.g6_qty_fix()
        if qty:
            return self.rc_wait(set_note.format('; '.join(qty))), trimmed
        reread = self.reread_offers()
        if self.note_sold:
            self.find_sold()
        viewer = self.roles.get('cart_view')
        if self.cart_touched and self.cart_seen_at < self.cart_at and viewer and self.left() > 5 and not self.rushed():
            faults: list[str] = []
            view_args = _shape({}, self.schemas.get(self.roles['cart_view']), 'args', faults)
            view = None if faults else self.act(self.roles['cart_view'], view_args)
            if view is not None:
                self.cart_view, self.cart_seen_at = view.get('observation'), self.step
                change = self.observe(self.roles['cart_view'], self.cart_view)
                if change:
                    self.queued = []
                    return self.rc_wait('A look at the cart showed a change: ' + change) + '\nApply it, repair the cart where needed, then check out.', trimmed
        swap = self.swap_hint()
        gone = [] if self.held >= 2 else [i for i in self.cart_ids() if i in self.gone]
        if swap or gone:
            if not swap:
                self.held += 1
            return self.rc_wait(swap or f"{', '.join(gone)} in the cart is sold out: replace that line first."), trimmed
        chain, hold = self.g4_checkout_after(first) if G4_ON else self.trail()
        if hold:
            return self.rc_wait(chain), trimmed
        misfit = self.fit_faults() if self.fit_holds < 2 and self.left() > self.tail() + 3 else []
        if misfit:
            self.fit_holds += 1
            return self.rc_wait('A cart part does not work with the cart\'s device: ' + '; '.join(misfit[:3]) + '. Swap the part (or the device), then check out.'), trimmed
        faults = self.line_faults() if self.line_holds < 2 and self.left() > self.tail() + 2 else []
        if faults and all(' is held at ' in f for f in faults):
            fixed = self.fix_counts(self.count_fixes())
            if fixed:
                faults = self.line_faults()
                if not faults:
                    self.line_holds += 1
                    return self.rc_wait(set_note.format('; '.join(fixed))), trimmed
        if faults:
            self.line_holds += 1
            return self.rc_wait('The cart does not yet match the request: ' + '; '.join(faults[:6]) + ". Fix those lines with the cart tool's own way of adding or removing units, then check out."), trimmed
        lines = self.cart_ids()
        read = self.fill_facts(lines, self.tail() + (3 if len(lines) < 2 else 1))
        opened = "Cairn read these listings' attributes (one step each):\n" + '\n'.join(read) + '\n' if read else ''
        moved = self.override_hint()
        if moved:
            return self.rc_wait(opened + moved, False), trimmed
        for probe, shown in ((self.g3_figure_hold, opened), (self.g3_car_hold, ''), (self.g3_switch_hold, '')):
            said = probe()
            if said:
                return self.rc_wait(shown + said, False), trimmed
        self.show_links(lines, self.tail() + 1)
        read += self.cheaper_rows()
        verdict, trimmed = self.g3_after_check(self.g6_key_hold() or self.g6_word_note(self.check_cart()) or self.g6_second_look(), trimmed)
        if verdict:
            seen = "Cairn read these listings' attributes for the check (one step each):\n" + '\n'.join(read) + '\n' if read else ''
            if hunted:
                seen = hunted + ' ' + self.below_cart() + '\n' + seen
            return self.rc_wait(chain + seen + verdict, False), trimmed
        for probe in (self.g3_ref_rehold, self.cheaper_fit_hint):
            said = probe()
            if said:
                return self.rc_wait(said), trimmed
        moved, failed = self.g3_text_swap()
        if failed:
            return self.rc_wait(moved, False), trimmed
        trimmed += moved
        if reread and self.cost > SPEND_SOFT:
            return "Not run yet (no step used). Cairn just re-read the listings in the cart:\n" + reread + '\nCheck out again once every line still shows stock and a price within the budget; if one does not, replace it first.', trimmed
        swapped, held_back = self.g3_whole_set()
        if held_back:
            return self.rc_wait(swapped, False), trimmed
        return '', trimmed + swapped

    def rc_end_hold(self) -> str:
        for probe, free in ((self.refuse_trail, True), (self.g3_car_decline, False), (self.g3_decline_fits, True), (self.g3_decline_reads, False)):
            said = probe()
            if said:
                return ('Not run yet (no step used). ' if free else 'Not run yet. ') + said
        self.hunt_fits()
        review = self.g6_review(self.audit())
        if review:
            return 'Not run yet (no step used). ' + review
        if not self.leads or self.left() <= 4 or self.refuse_blocks >= 2:
            return ''
        self.refuse_blocks += 1
        if self.refuse_blocks == 1:
            return 'Not run yet (no step used). Listings the review thinks fit: ' + ', '.join(self.leads) + '. Open them where needed, cart the best fitting one (following the pick rule) and check out. End with no purchase only when every one of them plainly fails a requirement; then name that one in your text and send the ending call again.'
        first = self.g6_walk_leads(self.leads[0])
        self.check_cart([first], SPEND_HARD)
        if self.verdicts.get(self.check_key([first])) and first in self.leads:
            self.confirmed = first
            return f"Not run yet (no step used). An independent check of {first}'s records finds it meets every requirement. Cart it at the requested quantity and check out; end with no purchase only if its record plainly breaks a requirement."
        return ''

    def rc_after(self, name: str, raw: Any, args: dict[str, Any], reply: dict[str, Any], ending: bool, fresh: bool, mark: str, many: str | None, readers: set[str], trimmed: str, later: list[dict[str, Any]]) -> str:
        observation = reply.get('observation')
        roles = self.roles
        cart, search = roles.get('cart'), roles.get('search')
        group = args.get(many) if many else None
        if isinstance(group, list) and len(group) > 1:
            if any(str(i) in _dump(observation) for i in group):
                self.compare_ok = max(self.compare_ok, len(group))
            else:
                self.compare_bad = min(self.compare_bad or 999, len(group))
                trimmed += f'\n[Cairn] The side-by-side view returned nothing for {len(group)} listings: send no more than {self.compare_room()} per call.'
        self.recent = [*self.recent, mark][-3:]
        self.id_args |= {(name, key) for key, value in args.items() if all(isinstance(x, str) and x in self.rows for x in (value if isinstance(value, list) else [value])) and value != []}
        self.absorb(observation)
        if name == roles.get('compare'):
            rows = self.records_in(observation)
            if rows:
                self.facts_from[name] = self.facts_from.get(name, False) or any(_fact_block(r) for _, r in rows)
        if name in readers and name != search:
            self.note_view(name, observation)
        plain = {tool for job, tool in roles.items() if job != 'search'}
        self.g5_learn_price(name, observation, ending)
        paged = ''
        if not ending:
            wide = name not in plain
            for reader, due in ((self.more_pages, wide), (self.g2_fit_pages, wide), (self.g2_after_search, wide), (self.last_page_first, fresh), (self.shorter_search, wide), (self.g3_value_search, wide), (self.g4_late_open, True)):
                if due:
                    paged += reader(name, args, observation)
        closers = (cart, roles.get('buy'), roles.get('refuse'), roles.get('ask'))
        listing = self.ident(observation) if self.single_target(name) and name not in closers and isinstance(observation, dict) else None
        if listing:
            self.note_facts(name, bool(_fact_block(observation)))
            if name == roles.get('open') and self.facts_from.get(name) is False:
                barred = closers + (search,)
                other = next((t for t in self.schemas if t != name and self.single_target(t) and self.facts_from.get(t) is not False and t not in barred and not self.lists_things(t)), None)
                if other:
                    roles['open'] = other
            if self.facts_from.get(name) is False and name != roles.get('open') and not roles.get('offer'):
                roles['offer'] = name
            if name == self.offer_tool():
                self.offer_seen[listing] = self.step
        if name == cart:
            self.note_cart(name, args)
            self.cart_said, self.recent = _dump(observation), []
            first = next((c for c in (_count(v) for v in args.values() if not isinstance(v, str)) if c is not None), None)
            listed = [v for v in args.values() if isinstance(v, str) and v in self.rows] if first is not None else []
            if first is not None and first > 0:
                self.dropped.difference_update(listed)
            else:
                self.dropped.update(v for v in listed if not _in_rows(observation, v))
            kept = [i for i in self.cart_ids() if i not in self.dropped and not self.sold_out(i)]
            self.built = kept if len(self.built) <= len(kept) else self.built
            trimmed += self.g4_rule_note(name) if G4_ON and not ending else ''
        if name == search:
            found = self.records_in(observation)
            if self.names_code(args):
                self.code_tries.append(bool(found))
                self.codes_dead = not any(self.code_tries) and len(self.code_tries) >= 2
            if found:
                self.searched = [*self.searched, dict(args)][-8:]
        if name == roles.get('cart_view'):
            self.cart_view, self.cart_seen_at = observation, self.step
        bought = self.is_buy(name, args)
        if bought:
            self.buys += 1
            if not reply.get('finished'):
                self.refused_at = self.step
        pieces = [self.g5_show(name, observation) or self.show(observation), paged, trimmed, self.g5_cut_note(name, raw, args), self.g5_cart_drop(name, args, observation), self.g5_cap_misread(name, args, observation, ending)]
        if not ending and name not in plain:
            pieces += [self.cheapest_here([observation] + self.paged_obs), self.cap_ignored(name, args, observation)]
        text = base = ''.join(pieces)
        tail: list[str] = []
        proof = self.evidence(observation)
        if proof:
            tail.append('\n' + proof)
        loose_counts = [v for v in args.values() if not isinstance(v, str)]
        if name == cart and any(_count(v) == 0 for v in loose_counts) and any(isinstance(v, str) and v in self.rows and _in_rows(observation, v) for v in args.values()):
            tail.append('\n[Cairn] The line stayed in the cart at a count of 0: this tool adds the count to the line, so use a negative count to take units off.')
        self.note_sold = False
        notes = self.loose_lines(observation)
        meaning = self.take_note(notes) if notes else ''
        if meaning:
            tail.append('\n[note read] ' + meaning + '. Apply this change to your picks before checking out.')
        refused = bought and not reply.get('finished')
        if refused and self.note_priced and self.cart_ids() and (not self.price_hold_broken()):
            tail.append('\n[Cairn] Only a price moved and the cart still fits the budget, so the same listings remain the right picks: check out this cart again instead of switching listings over the price.')
        recheck = refused and any(line in self.spoken(observation) for line in self.sold_lines)
        recheck = recheck or (self.note_sold and (refused or not (self.note_named or bought)))
        reread = self.find_sold() if recheck and self.cart_ids() and not self.finished else ''
        if reread:
            tail.append("\n[Cairn re-read the cart's lines after the refusal]\n" + reread)
        self.note_sold = False
        tail += ['\n' + swap for swap in [self.swap_hint()] if swap]
        tail.append(self.g5_twin_check(name, args, reply))
        if name == cart and not self.finished:
            misfit = self.fit_faults() if self.bound else []
            tail += ['\n[Cairn] These lines do not yet work together: ' + '; '.join(misfit)] if misfit else []
            if not (self.finished or _failed(observation)):
                tail.append(self.g2_cart_sweep(later))
        if (ending and not reply.get('finished') and not self.finished) or (self.g2_dropped_new() and not self.finished):
            tail.append(self.g2_after_refusal())
        if self.queued:
            tail.append("\n[notes seen on Cairn's own calls] " + ' | '.join(self.queued))
            self.queued = []
        tail += [self.g3_kin(name in readers and not ending), self.g3_cart_note(name)]
        if name in readers:
            self.read_cache[mark] = (self.version, self.step, base)
        if reply.get('finished'):
            tail.append(' [episode finished]')
        return text + ''.join(tail)

    def can_refuse(self) -> bool:
        refuse = self.roles.get('refuse')
        if not refuse:
            return False
        faults: list[str] = []
        _shape(self.quiet(refuse, dict(self.brief.get('refuse_args') or {})), self.schemas.get(refuse), 'args', faults)
        return not faults
    def finish(self, again: bool=False) -> str:
        over = lambda: self.finished or self.left() <= 0
        if self.broke or over():
            return ''
        buy, refuse = self.roles.get('buy'), self.roles.get('refuse')
        fresh = self.cart_view is not None and self.cart_seen_at >= self.cart_at
        holding = bool(self.cart_ids() if fresh else self.cart_lines)
        several = holding and len(self.items) >= 2
        whole = not several or self.fill_short_cart() or not self.can_refuse()
        if whole and several and len(self.cart_ids()) >= 2:
            self.fill_facts(self.cart_ids(), self.tail())
            if self.left() >= 3 and self.model_room() > 5:
                self.show_links(self.cart_ids(), self.tail())
        if over():
            return ''
        if whole and holding:
            self.g2_forced_swaps()
        if whole and buy and (holding or (self.cart_touched and not fresh and self.left() >= 2)):
            args, faults = self.shape_args(buy, dict(self.brief.get('buy_args') or {}))
            if not faults:
                for last_look in (self.g6_price_recheck, self.g6_trim_extra, self.g6_final_swap, self.g6_view_unread, self.g6_override_finish):
                    last_look()
                acted, reply = self.close_with(buy, args, 'order')
                if not acted or over():
                    return ''
                if again and reply is not None:
                    observation = reply.get('observation')
                    self.buys += 1
                    self.refused_at = self.step
                    self.observe(buy, observation)
                    return 'the checkout was refused: ' + self.show(observation)
        rescued = self.g6_rescue(holding, again) or self.g6_lead_order(True)
        if rescued or over():
            return rescued
        if not refuse:
            return ''
        args, faults = self.shape_args(refuse, self.quiet(refuse, dict(self.brief.get('refuse_args') or {})))
        acted, reply = self.close_with(refuse, args, 'end') if not faults else (False, None)
        if not acted or reply is None or self.finished:
            return ''
        observation = reply.get('observation')
        self.observe(refuse, observation)
        return 'ending without a purchase was refused: ' + self.show(observation)

    def close_with(self, tool: str, args: dict[str, Any], stage: str) -> tuple[bool, dict[str, Any] | None]:
        if self.left() >= 2:
            self.gate(stage)
        go = not self.finished and self.left() > 0
        return go, self.act(tool, args) if go else None

    def tell(self, text: str) -> None:
        self.chat.append({'role': 'user', 'content': text + '\n' + self.status()})

    def trim(self) -> None:
        if sum(len(_dump(m.get('content'))) for m in self.chat) <= HISTORY_LIMIT:
            return
        olds = [m for m in self.chat if m.get('role') == 'tool']
        for message in olds[:max(1, len(olds) // 2)]:
            content = message.get('content') or ''
            if len(content) <= 600:
                continue
            named = [i for i in dict.fromkeys(re.findall('"([A-Za-z0-9][A-Za-z0-9_\\-:.]{5,40})"', content)) if i in self.rows]
            message['content'] = content[:400] + '...(older result shortened; listings in it: ' + ', '.join(named[:20]) + ')'

    def run(self) -> list[dict[str, Any]]:
        if self.finished:
            return self.trace
        for setup in (self.read_request, self.g1_drop_unlisted, self.g1_trim_musts):
            setup()
        opening = self.view.get('opening')
        if opening is not None:
            opening = _restore(opening)
            self.absorb(opening)
        moved = '' if self.finished else self.first_moves()
        moved = self.g3_car_open('\n'.join(t for t in (moved, self.g1_not_pass()) if t))
        self.env_gap = ENV_GAP
        if moved:
            moved += self.g2_set_reach(moved) + self.g2_short_values()
        sections = ["SHOPPER'S REQUEST:\n" + self.request]
        if opening is not None:
            sections.append('WHAT THE STORE SHOWS FIRST:\n' + self.show(opening))
        if moved:
            sections.append('Cairn already searched for every item and read a few of its listings (one step each):\n' + moved + '\nWeigh these against the requirements, and search on only for what is still missing.')
        else:
            sections.append('Begin with a search for each item in its category and open several listings in full, so that the interviewer sees which properties these listings carry.')
        sections[-1] += '\n\n' + self.status()
        self.chat = [{'role': 'system', 'content': GUIDE}, {'role': 'user', 'content': '\n\n'.join(sections)}]
        self.work(LOOP_CALLS, SPEND_HARD)
        if self.finished:
            return self.trace
        turned = self.finish(again=True)
        if turned and not (self.finished or self.broke or self.no_credit) and self.left() > 1:
            self.tell('[Cairn] Cairn tried to end the episode and ' + turned + '\nApply what the store says, then finish.')
            self.work(self.loop_calls + 10, SPEND_HARD + 0.01)
        if not self.finished:
            self.finish()
        return self.trace

    def work(self, loop_cap: int, spend_cap: float) -> None:
        tries = CRASH_TURNS
        while tries > 0:
            tries -= 1
            try:
                return self.turns(loop_cap, spend_cap)
            except Exception:
                self.answer_open_calls()

    def answer_open_calls(self) -> None:
        at = next((n for n in reversed(range(len(self.chat))) if self.chat[n].get('tool_calls')), None)
        if at is None:
            return
        answered = {m.get('tool_call_id') for m in self.chat[at + 1:]}
        missing = [call['id'] for call in self.chat[at]['tool_calls'] if call['id'] not in answered]
        self.chat.extend({'role': 'tool', 'tool_call_id': cid, 'content': 'This call may not have gone through: something failed along the way. Check the state before you repeat it.'} for cid in missing)
        self.chat.append({'role': 'user', 'content': self.status()})

    def turn_calls(self, message: dict[str, Any]) -> list[dict[str, Any]]:
        listed = [(n, c) for n, c in enumerate(message.get('tool_calls') or []) if isinstance(c, dict)]
        calls = []
        for number, call in listed:
            fn = call['function'] if isinstance(call.get('function'), dict) else {}
            raw = fn.get('arguments')
            if isinstance(raw, str):
                parsed = _json_obj(raw) if raw.strip() else {}
            else:
                parsed = raw if isinstance(raw, dict) else {}
            body = {'name': str(fn.get('name') or ''), 'arguments': _dump(parsed if isinstance(parsed, dict) else {})}
            calls.append({'id': str(call.get('id') or 'k' + str(self.loop_calls) + '_' + str(number)), 'type': 'function', 'function': body})
        return calls

    def park_calls(self, content: str, calls: list[dict[str, Any]], why: str) -> None:
        self.chat.append({'role': 'assistant', 'content': content or None, 'tool_calls': calls})
        self.chat.extend({'role': 'tool', 'tool_call_id': call['id'], 'content': 'Not run (no step used): ' + why} for call in calls)

    def turns(self, loop_cap: int, spend_cap: float) -> None:
        idle = 0
        while not (self.finished or self.broke) and self.left() > 0 and self.loop_calls < loop_cap and self.cost < spend_cap:
            if self.clock() >= LAST_TURN and (self.cart_ids() or self.model_room() <= EMPTY_ROOM):
                break
            if self.clock() <= ASK_BY and self.asker.ready_to_ask():
                summary = self.asker.interview()
                if summary:
                    self.tell(summary)
                continue
            self.loop_calls += 1
            self.trim()
            models, tools = self.g1_turn_models(), self.offered()
            message = self.think(self.chat, models, 3000, tools)
            if message is None:
                self.misses += 1
                patient = self.misses <= 2
                if self.no_credit or self.calls >= ALL_CALLS or not (patient or self.clock() < OUTAGE_BY):
                    break
                if not patient:
                    time.sleep(BRIEF_GAP)
                continue
            calls = self.turn_calls(message)
            content = message.get('content')
            content = content if isinstance(content, str) else _dump(content) if content else ''
            self.g1_toolless(not calls)
            if not calls:
                if self.g1_stall_moves():
                    continue
                idle += 1
                self.chat.append({'role': 'assistant', 'content': content or '(no call)'})
                self.chat.append({'role': 'user', 'content': self.g1_nudge() + self.status()})
                if idle >= 3:
                    if not self.g1_late_stall(content):
                        break
                    idle = 0
                continue
            idle = 0
            named = {c['function']['name'] for c in calls}
            closing = named & ({self.roles.get(job) for job in ('cart', 'buy', 'refuse')} - {None})
            if closing and not self.asked and self.roles.get('ask') and self.msgs_free() > 0 and self.left() > 8 and self.clock() <= ASK_BY:
                self.park_calls(content, calls, 'the shopper is asked first.')
                self.tell(self.asker.interview() or 'The interviewer had nothing to ask.')
                continue
            reached = self.g10_reach() if self.g10_due(calls) else ''
            if reached:
                self.park_calls(content, calls, 'Cairn searched further first.')
                self.tell(reached)
                continue
            self.chat.append({'role': 'assistant', 'content': content or None, 'tool_calls': calls})
            self.trace.append({'kind': 'turn', 'text': content[:300], 'calls': [c['function'] for c in calls]})
            replies = self.run_calls(calls)
            last = len(replies) - 1
            for at, (cid, text) in enumerate(replies):
                self.chat.append({'role': 'tool', 'tool_call_id': cid, 'content': text if at < last else text + '\n' + self.status()})

ROW_CHARS = 200
ASK_AUTO_PAGES = 8
ASK_LIST_SIZE = 6
ASK_PLAN = 'Your task is to put in order the properties a shopping agent will raise with a shopper. A shopper carries a few firm wishes that never made it into the request, each tied to one property of one requested product, and also some decoy properties that mean nothing to them. Every message lists several properties, and the reply covers only the earliest listed one that is either a real wish or a decoy; that is why the order you choose decides what the agent learns.\n\nYou receive the request, the items together with what the request already fixes for each, and per category a numbered list of attribute keys found on opened listings of that item, each with its listing count and sample values. A wish the request leaves unwritten may concern a property for which no key appears below.\n\nOrder every item\'s properties as follows:\n0. Whatever the request itself wants checked with the shopper (given under ASK FIRST when present), each named by the property it concerns.\n1. Hinted properties. A request\'s story often signals an unwritten wish while keeping its value back: a remark on something the shopper cannot judge or hands over to you, on someone whose taste or build settles it, on how others will see the product, on the setting it is for, on who is going to use or wear it, on what it holds, on how it gets power or connects, or on how it will be read or heard. Take every such remark as aimed at one property of one item. How a garment strikes other people aims at its pattern or colour; what parts go inside a machine aims at the type of those parts; machines told apart by the figures in their specs aim at the chip or model line; the cut that flatters someone\'s build aims at the size class or fit; running straight off a wall socket aims at the plug type; a screen viewed at a distance aims at its screen size; whoever will wear it aims at gender; reading the label aims at the material; whatever a tin or bottle contains aims at its contents. Use the name that item\'s listings would give the property.\n2. After that, the listed keys in ranked order: put first what a buyer of that sort of product weighs before anything else (frequently its type or kind, main measure, material or colour, whichever such a product is chosen on) and keys that most of the item\'s listings carry; stay away from keys found on just one or two.\nLeave out any property the request already fixes for that item, a synonym of a property already taken, a key that lists purchase variants (sizes, colours and pack counts mixed together), identifiers, warranty and similar logistics. When there are several items, rank each one\'s properties on its own, hinted ones first.\n"label" holds the plain property name: for a listed key, every word of the key, spelled plainly ("lid colour" for lidColour, "rim finish" for rim_finish; never cut down to "colour" or "finish"); the name only, without example values, brackets or a second property.\nList no more than COUNT per item, strongest first. Answer with ONE JSON object only: {"ask": [{"item": item number, "label": "...", "hint": "up to 8 words of the story behind it, or an empty string"}]}'
ASK_HEAR = 'A shopper has answered questions from a shopping agent. Go through every answer and reply with ONE JSON object only:\n{"needs": [{"item": item number, "need": "property: constraint", "points": true if the value has to be taken from another listing, false otherwise}], "drop": [{"item": item number, "property": "a requirement the shopper now lets go"}], "free": [{"item": item number, "property": "..."}], "crowded": [numbers of the questions whose answer wants a single property or a single question per message, or complains that too many things were asked at once; when an answer just says it did not follow or did not hear, or wants simpler or shorter wording, it is NOT crowded], "budget": the new overall limit as a number, or null}\n- "needs": each firm wish stated in an answer, with its exact value or limit and unit ("at least 30 cm", "oval", "not wicker"). Use the property the answer itself names for the need, even where it is not the one asked about; several answers on a single property give a single need. Take the value over exactly as worded, nouns and units included ("at least 3 shelves", not "at least 3"). If the answer names the item its wish is about, the need goes to that item even though the question concerned a different one.\n- An answer may supply the value by reference to another listing (a value like, unlike or close to the one on a product of some shop, with that product singled out by a few of its properties): this is ONE need on the property the answer names, with "points": true. Its value is the answer\'s exact wording, copied from the comparing words through to the end of that description, together with anything it says about a listing that page may name; do not trim or rephrase it. Properties describing that other product are no needs of this item.\n- "free": the property of a one-property question that the shopper answered without a preference; a question naming several properties that draws a no-preference or a baffled reply produces no "free" entry (the shopper spoke to just one of them, without saying which).\n- Folksy or indirect phrasing that names a value does state that value, and the need carries just the property\'s value, with the idiom around it removed ("nowt but oak will do for the material" states material: oak; "anything other than oak gets a no from me" states material: oak; "I\'m holding out for oak" states material: oak); a baffled or dismissive answer states nothing.'
_POINTER = re.compile("(?i)\\bpage (?:of|for)\\b|\\w's listing\\b|\\bthe listing for\\b")
_DETAIL_KEY = re.compile('(?i)\\b(?:ids?|sku|skus|asin|upc|ean|barcodes?|models?|codes?|options?|variants?|urls?|links?|images?|photos?|videos?|warrant\\w*|condition)\\b')
_MIXED_KEY = re.compile('(?i)^(?!.*\\b(?:types?|styles?|kinds?|shapes?)\\b).*\\b(?:features?|functions?|highlights?|specs?|specifications?|descriptions?|includ\\w*|accessor\\w*|extras?|misc\\w*)\\b')
_CHOSEN = re.compile('(?i)\\b(?:chos(?:en|e)|choos\\w*|pick\\w*|select\\w*|ends? up|ending up|i (?:get|buy|order)|in (?:this|the same) order)\\b')
_SERIES = '[A-Z]{1,4}\\d{1,3}'
_SERIES_LIST = re.compile('(?i)\\b(?:fits|takes|accepts|compatible|works with)\\b[^.;:]{0,25}?\\bseries\\b\\s*:?\\s*(' + _SERIES + '(?:(?:\\s*(?:,|and|or|/|&)\\s*)+' + _SERIES + ')*)')
_SERIES_CODE = re.compile('\\[\\s*([A-Z]{1,4}\\d{1,3})-\\d{2,8}')
_SEE_PART = re.compile('(?i)\\b(?:see|more (?:on|in)|rest (?:on|in))\\s+part\\s+([A-Z]{1,4}\\d{1,3}-\\d{2,8})')
_MODEL_CODE = re.compile('(?i)\\bmodel(?:\\s+(?:no|ref|number)\\.?)?\\s*:?\\s*([A-Z]{2,5}-?\\d{2,6})')
_ALSO_SERIES = re.compile('(?i)\\bmodel\\s+([A-Z]{2,5}-?\\d{2,6})\\s+also\\s+(?:takes|fits|accepts)\\s+(?:part\\s+)?series\\s*:?\\s*(' + _SERIES + '(?:(?:\\s*(?:,|and|or|/|&)\\s*)+' + _SERIES + ')*)')
_ALSO_SOLD = re.compile('(?i)\\b(?:also|or) (?:sold|known|listed) as\\s+([^.;]{2,40})')
_WORKS_WITH = re.compile('(?i)\\b(?:works with|goes with|also fits|compatible with|fits\\s*:)\\s*:?\\s*([^.;]{2,160})')
_MORE_PART = re.compile('(?i)\\b(?:(?:more|details|rest) (?:on|in|about|for) part\\s+([A-Z]{1,4}-?\\d{3,8})|see part\\s+([A-Z]{1,4}\\d{3,8})\\s+for the rest)')
_EXCEPT = re.compile('(?i)\\b(?:except(?:ing)?|excluding|but not|other than|apart from)\\s+([^.;]{2,80})')
_FAMILY = re.compile('(?i)\\b([A-Z]{2,5})[- ]?(\\d{1,4}x{1,3})((?:\\s*/\\s*\\d{1,4}x{1,3})*)\\b')
def _families(text: str) -> set[str]:
    out: set[str] = set()
    for match in _FAMILY.finditer(text):
        prefix = re.escape(match.group(1).lower())
        tails = [match.group(2), *re.findall('\\d{1,4}x{1,3}', match.group(3), re.I)]
        out.update(prefix + re.sub('(?i)x', '\\\\d', tail.lower()) for tail in tails)
    return out
def _more_code(text: str) -> str:
    match = _MORE_PART.search(text)
    return next((g.upper() for g in (match.groups() if match else ()) if g), '')
def _core(name: str) -> frozenset[str]:
    return _stem(name) - {'of', 'the', 'a', 'an', 'for', 'and', 'type'}
def _prop_key(label: str) -> frozenset[str]:
    return frozenset(w for w in _core(label) - {'filter'} if len(w) > 2)
def _ask_same_prop(a: str, b: str) -> bool:
    x, y = _prop_key(a), _prop_key(b)
    if x and y:
        return x <= y or y <= x
    plain = _words(a)
    return bool(plain) and plain == _words(b)
_ONE_AT_A_TIME = re.compile('(?i)\\b(?:one|single|lone|each) (?:at a time|by one|thing|question|query|item|property|detail|bit|part|point|go|matter|topic|one)\\b|\\bsingle[- ]file\\b|\\bon (?:its|their) own\\b|\\bat a time\\b|\\b(?:in|by) turns?\\b|\\bin (?:sequence|order|a queue)\\b|\\bseparate(?:ly)?\\b|\\bsplit\\b|\\bspace (?:them|it|those|these|things) out\\b|\\bbefore the next\\b|\\bthe rest\\b|\\bfirst (?:question|query|bit|part|one|thing|item|point|matter|topic)\\b|\\b(?:do|ask|take|give me|pick|answer|start with) (?:me )?(?:about )?(?:the )?first\\b|\\bask (?:me )?(?:\\w+ )?first\\b|\\bjust (?:the )?(?:one|first)\\b|\\bstart with\\b|\\b(?:bit|piece|step) by (?:bit|piece|step)\\b|\\bsmaller (?:bites|chunks|pieces|portions|bits)\\b|\\bslow (?:down|up)\\b|\\btoo (?:many|much)\\b|\\bat once\\b|\\b(?:dribs|trickle|drip[- ]?feed\\w*|flood)\\b')
def _ask_cast(value: Any, kind: str) -> tuple[bool, Any]:
    if isinstance(value, str):
        low = value.strip().lower()
        if kind in ('integer', 'number') and re.fullmatch('\\s*-?\\d+(\\.\\d+)?\\s*', value):
            number = float(value)
            return True, int(number) if kind == 'integer' or number.is_integer() else number
        if kind == 'boolean' and low in ('true', 'false'):
            return True, low == 'true'
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        if kind == 'integer' and isinstance(value, float) and value.is_integer():
            return True, int(value)
        if kind == 'string':
            return True, str(value)
    if kind == 'array' and value is not None and not isinstance(value, list):
        return True, [value]
    return False, value
def _ask_shape(value: Any, schema: Any, where: str, faults: list[str]) -> Any:
    if not isinstance(schema, dict):
        return value
    kinds = _kinds(schema)
    fits = lambda v: any(_fits_kind(v, k) for k in kinds)
    if kinds and not fits(value):
        value = next((cast for done, cast in (_ask_cast(value, kind) for kind in kinds) if done), value)
        if not fits(value):
            faults.append(where + ' should be ' + '/'.join(kinds))
            return value
    options = schema.get('enum')
    if isinstance(options, list) and value not in options:
        low = value.strip().lower() if isinstance(value, str) else None
        if low is not None:
            value = next((o for o in options if isinstance(o, str) and o.lower() == low), value)
        if value not in options:
            faults.append(where + ': allowed values are ' + str(options))
    if isinstance(value, str):
        top = schema.get('maxLength')
        value = value[:top] if isinstance(top, int) and len(value) > top else value
        if isinstance(schema.get('minLength'), int) and len(value) < schema['minLength']:
            faults.append(where + ' is too short')
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        for bound, word, beyond in (('minimum', 'is below', lambda lim: value < lim), ('maximum', 'is above', lambda lim: value > lim)):
            if isinstance(schema.get(bound), (int, float)) and beyond(schema[bound]):
                faults.append(' '.join((where, word, str(schema[bound]))))
    elif isinstance(value, list):
        for bound, word, beyond in (('maxItems', 'allows at most', lambda lim: len(value) > lim), ('minItems', 'needs at least', lambda lim: len(value) < lim)):
            if isinstance(schema.get(bound), int) and beyond(schema[bound]):
                faults.append(' '.join((where, word, str(schema[bound]), 'entries')))
        inner = schema.get('items')
        if isinstance(inner, dict):
            value = [_ask_shape(v, inner, f'{where}[{i}]', faults) for i, v in enumerate(value)]
    elif isinstance(value, dict):
        props = schema.get('properties')
        props = props if isinstance(props, dict) else {}
        if schema.get('additionalProperties') is False:
            faults.extend(f'{where}.{name} is not an allowed argument' for name in value if name not in props)
        faults.extend(f'{where}.{name} is required' for name in schema.get('required') or [] if name not in value)
        value = {k: _ask_shape(v, props[k], f'{where}.{k}', faults) if k in props else v for k, v in value.items()}
    return value

class OroAsk:

    def __init__(self, host: Any):
        self.__dict__.update(host=host, fetched=set(), fixed_codes={}, found_by={}, last_search_text='', order_rules={}, queries=[], row_fields=set(), search_template=None, set_ext={}, set_pages={}, set_tries=0, shelf_counts={}, one_only=False)

    def __getattr__(self, name: str) -> Any:
        return getattr(self.__dict__["host"], name)

    def __setattr__(self, name: str, value: Any) -> None:
        if name in self.__dict__:
            self.__dict__[name] = value
        else:
            setattr(self.__dict__["host"], name, value)

    def labels(self) -> set[str]:
        found: set[str] = set()
        pending = [(schema, 0) for schema in self.schemas.values()]
        while pending:
            schema, depth = pending.pop()
            if depth > 6 or not isinstance(schema, dict):
                continue
            found.update(option.strip().lower() for option in schema.get('enum') or [] if isinstance(option, str))
            pending.extend((value, depth + 1) for value in schema.values() if isinstance(value, dict))
        return found

    def known_labels(self) -> set[str]:
        found = set(self.labels())
        cat_key = self.category_key()
        if not cat_key:
            return found
        return found | {row[cat_key].strip() for row in self.rows.values() if isinstance(row.get(cat_key), str) and row[cat_key].strip()}

    def category_key(self) -> str | None:
        stats: dict[str, tuple[set[str], list[int]]] = {}
        for row in self.rows.values():
            for key, value in row.items():
                if isinstance(value, str) and 0 < len(value) <= 40 and not re.search('\\d{3}', value):
                    seen, hits = stats.setdefault(key, (set(), [0]))
                    seen.add(value)
                    hits[0] += 1
        floor = 0.8 * max(1, len(self.rows))
        known = self.labels()
        scored = []
        for key, (seen, (count,)) in stats.items():
            if count >= floor and len(seen) <= 40:
                listed = sum(1 for v in seen if v.strip().lower() in known) / len(seen)
                mean = sum(len(v) for v in seen) / len(seen)
                scored.append(((-listed, len(seen), -count, -mean), key))
        return min(scored, key=lambda pair: pair[0])[1] if scored else None

    def wanted_shelf(self, label: str) -> bool:
        plain, long = _words(label), {w for w in _stem(label) if len(w) >= 4}
        for item in self.items:
            if plain in (_words(item.shelf or ''), _words(item.name)) or long & {w for w in _stem(item.shelf or '') | _stem(item.name) if len(w) >= 4}:
                return True
        return False

    def plan_prompt(self, table: list[tuple[str, str, int, list[str]]]) -> str:
        listing: list[str] = []
        for index, (label, name, carried, values) in enumerate(table, 1):
            if index == 1 or table[index - 2][0] != label:
                listing.append('category ' + repr(label) + ':')
            listing.append('  ' + str(index) + '. ' + str(name) + ' (on ' + str(carried) + '): ' + ' | '.join(values))
        settled = ('item ' + str(n) + ': ' + str(item.name) + ' - settled by the request: ' + ('; '.join(item.musts) or 'nothing') for n, item in enumerate(self.items, 1))
        parts = [ASK_PLAN.replace('COUNT', str(ASK_LIST_SIZE)), 'REQUEST:\n' + self.request, 'ITEMS:\n' + '\n'.join(settled)]
        first = [str(x) for x in _items(self.brief.get('ask_first')) if str(x).strip()]
        if first:
            parts.append('ASK FIRST (the request asks to be asked about these):\n' + '\n'.join(first))
        parts.append('ATTRIBUTE KEYS SEEN:\n' + ('\n'.join(listing) or '(no full listing records yet)'))
        return '\n\n'.join(parts)

    def entry_item(self, entry: dict[str, Any]) -> int:
        return min(max(1, _count(entry.get('item')) or 1), len(self.items))

    def key_table(self) -> list[tuple[str, str, int, list[str]]]:
        cat_key = self.category_key()
        sizes: dict[str, int] = {}
        slots: dict[str, dict[str, list[Any]]] = {}
        for ident, record in ((i, self.full.get(i)) for i in self.seen_order):
            if not record:
                continue
            label = (str(record.get(cat_key) or 'listings') if cat_key else 'listings')
            sizes[label] = 1 + sizes.get(label, 0)
            shelf = slots.setdefault(label, {})
            names: set[str] = set()
            for key, value in (_fact_block(record) or {}).items():
                name = _words(key)
                if name and name not in names:
                    names.add(name)
                    slot = shelf.setdefault(name, [0, [], {}])
                    slot[0] += 1
                    text = str(value).strip().lower()
                    slot[2][ident] = text
                    if text not in slot[1]:
                        slot[1].append(text)
        labels = list(sizes)
        if any(map(self.wanted_shelf, labels)):
            labels = [label for label in labels if self.wanted_shelf(label)]
        table = []
        for label in sorted(labels, key=lambda lab: -sizes[lab]):
            kept: list[tuple[str, list[Any]]] = []
            for name, slot in sorted(slots[label].items(), key=lambda kv: -kv[1][0]):
                values = list(slot[2].values())
                if not values:
                    continue
                mean = sum(len(v) for v in values) / len(values)
                listy = sum(1 for v in values if ' / ' in v) * 2 >= len(values)
                unique_long = len(values) >= 4 and len(set(values)) == len(values) and mean > 12
                if mean > 40 or listy or unique_long:
                    continue
                core = _core(name)
                if any(name.startswith(other + ' ') and slot[2] == spec[2] or (core and core == _core(other)) for other, spec in kept):
                    continue
                kept.append((name, slot))
            table += [(label, name, slot[0], [v[:40] for v in slot[1][:4]]) for name, slot in kept[:14]]
        return table

    def item_groups(self) -> list[list[str]]:
        cat_key = self.category_key()
        labels = [str(self.rows[i].get(cat_key) or '') if cat_key else '' for i in self.seen_order]
        groups = {label: [i for i, lab in zip(self.seen_order, labels) if lab == label] for label in dict.fromkeys(labels)}
        pool = [ids for label, ids in groups.items() if self.wanted_shelf(label)] or list(groups.values())
        return sorted(pool, key=lambda ids: -len(ids))[:max(1, len(self.items))]

    def more_pages(self, name: str, args: dict[str, Any], observation: Any, max_pages: int=2) -> str:
        self.paged_obs, pick = [], self.brief.get('pick')
        plan = pick in ('cheapest', 'most', 'least') and self.paging(name, observation)
        if not plan:
            return ''
        count, shown, param, value = plan
        texts = set(self.kind_keys((self.schemas.get(name) or {}).get('properties') or {}, 'string', True))
        typed = [v for k, v in args.items() if k in texts]
        if any(isinstance(v, str) for v in typed):
            shelf_words = {_words(lab) for lab in self.known_labels()}
            labels = [v for v in typed if isinstance(v, str) and _words(v) in shelf_words]
            stray = [v for v in typed if isinstance(v, str) and v.strip() and v not in labels]
            if labels and isinstance(count, int) and not stray:
                self.shelf_counts[_words(labels[0])] = count
        given = args.get(param)
        numeric = isinstance(given, int) and not isinstance(given, bool)
        later = given not in (None, 0, 1) if numeric else bool(str(given or '').strip())
        if later or value is None or shown >= count:
            return ''
        if pick == 'cheapest' and self.price_sorted(observation):
            return ''
        pages = -((shown - count) // shown)
        allowed = ASK_AUTO_PAGES + max(0, max_pages - 2)
        if max_pages < pages or allowed < self.pages_read + pages or self.left() - self.tail() - pages < 12:
            return '\n[Orochi] This search matched ' + str(count) + ' listings but showed only ' + str(shown) + ", in no price order. The pick weighs every fitting listing: narrow the search words (use the requirement's value) or page on with " + str(param) + '=' + _dump(value) + '.'
        notes: list[str] = []
        while value is not None and len(notes) < pages:
            call, faults = self.ask_args(name, {**args, param: value})
            reply = self.act(name, call) if not faults else None
            if self.finished or reply is None:
                break
            page = reply.get('observation')
            self.observe(name, page)
            text = self.show(page, ROW_CHARS)
            notes.append(str(param) + '=' + _dump(value) + ': ' + text)
            self.read_cache[name + _dump(call)] = (self.version, self.step, text)
            self.paged_obs.append(page)
            self.pages_read += 1
            value = (self.paging(name, page) or (None, None, None, None))[3]
        return '\n[Orochi read the rest of this search itself, one step a page]\n' + '\n'.join(notes) if notes else ''

    def ask_act(self, tool: str, args: dict[str, Any]) -> dict[str, Any] | None:
        shaped, faults = self.ask_args(tool, args)
        return self.act(tool, shaped) if not faults else None

    def pick_anchor(self, groups: dict[int, list[str]], marked: Any, partner: Any) -> int | None:
        best = None
        for number, ids in groups.items():
            count = sum(1 for i in ids if marked(i))
            if count and count * 2 >= len(ids) and (best is None or count > best[0]):
                best = (count, number)
        if best and any(partner(i) for n, ids in groups.items() if n != best[1] for i in ids):
            return best[1]
        return None

    def ask_args(self, tool: str | None, args: dict[str, Any]) -> tuple[Any, list[str]]:
        faults: list[str] = []
        return _ask_shape(args, self.schemas.get(tool), 'args', faults), faults

    def took_page(self, tool: str, page: Any) -> bool:
        self.observe(tool, page)
        self.note_view(tool, page)
        listed = isinstance(page, dict) and bool(self.ident(page))
        if listed:
            self.facts_from[tool] = self.facts_from.get(tool, False) or bool(_fact_block(page))
        return listed

    def plan_lanes(self, plan: dict[str, Any]) -> tuple[dict[int, list[str]], dict[int, set[str]], list[int]]:
        numbers = range(1, len(self.items) + 1)
        lanes: dict[int, list[str]] = {n: [] for n in numbers}
        hinted: dict[int, set[str]] = {n: set() for n in numbers}
        order: list[int] = []
        for pick in (p for p in _items(plan.get('ask')) if isinstance(p, dict)):
            label = re.split('\\s+(?:and|or)\\s+|[/,;(]', str(pick.get('label') or ''))[0].strip().rstrip('?.')
            if not label or _DETAIL_KEY.search(label) or len(label.split()) > 5:
                continue
            number = self.entry_item(pick)
            item, key = self.items[number - 1], _prop_key(label)
            if key and key in {_prop_key(m.partition(':')[0]) for m in item.musts if m not in item.dropped}:
                continue
            lane = lanes[number]
            if all(not _ask_same_prop(label, other) for other in lane):
                lane.append(label)
            if str(pick.get('hint') or '').strip():
                hinted[number].add(_words(label))
            order += [] if number in order else [number]
        return lanes, hinted, order

    def fill_facts(self, ids: list[str], keep: int) -> list[str]:
        tool = self.facts_tool()
        target = self.single_target(tool)
        if not (tool and target):
            return []
        texts = []
        todo = [i for i in ids if i in self.rows and i not in self.full and i not in self.fetched and not self.sold_out(i)]
        while todo and self.left() > keep and not self.finished and self.facts_from.get(tool) is not False:
            ident = todo.pop(0)
            reply = self.ask_act(tool, {target: ident})
            if reply is None:
                break
            page = reply.get('observation')
            if self.took_page(tool, page):
                self.fetched.add(ident)
            texts.append(f'{ident}: ' + self.show(page)[:1500])
        return texts

    def widen(self) -> None:
        tool = self.roles.get('compare')
        schema = self.schemas.get(tool or '') or {}
        props = schema.get('properties') or {}
        target = self.kind_key(props, 'array')
        if not (tool and target) or any(k != target for k in schema.get('required') or []) or self.compare_bare():
            self.widen_singly()
            return
        if self.left() <= 12:
            return
        cap = props[target].get('maxItems')
        cap = cap if isinstance(cap, int) else 4
        ranked = self.item_groups()
        share = max(1, cap // max(1, len(ranked)))
        picks = [i for ids in ranked for i in [i for i in ids if i not in self.full][:share]][:cap]
        if len(picks) < 2:
            return
        before = len(self.full)
        reply = self.ask_act(tool, {target: picks})
        if reply is None:
            return
        page = reply.get('observation')
        self.observe(tool, page)
        self.note_view(tool, page)
        rows = self.records_in(page)
        if rows and not (self.facts_from.get(tool, False) or any(_fact_block(r) for _, r in rows)):
            self.facts_from[tool] = False
            self.widen_singly()
            return
        if rows:
            self.facts_from[tool] = True
        if len(self.full) > before or len(picks) <= 2 or self.left() <= 12:
            return
        again = self.ask_act(tool, {target: picks[:2]})
        if again is not None:
            self.observe(tool, again.get('observation'))

    def widen_singly(self) -> None:
        tool = self.facts_tool()
        target = self.single_target(tool)
        if not (tool and target):
            return
        cheapest = self.brief.get('pick') == 'cheapest'
        lanes: list[list[str]] = []
        for ids in self.item_groups():
            room = max(0, min(2, 8 - sum(i in self.full for i in ids)))
            pool = [i for i in ids if i not in self.full and self.buyable(i)]
            if cheapest:
                pool.sort(key=lambda i: float('inf') if self.price_of(i) is None else self.price_of(i))
            lanes.append(pool[:room])
        queue = [lane[0] for lane in lanes if lane] + [lane[1] for lane in lanes if len(lane) > 1]
        self.fill_facts(queue[:5], 22)

    def ready_to_ask(self) -> bool:
        blocked = self.asked or not self.roles.get('ask') or self.msgs_free() <= 0 or self.left() <= 8
        enough = len(self.full) > 3 * len(self.items) or self.step >= max(8, self.max_steps // 4)
        return not blocked and enough

    def message_args(self, text: str) -> dict[str, Any] | None:
        tool = self.roles.get('ask')
        schema = self.schemas.get(tool or '') or {}
        props = schema.get('properties') or {}
        required = schema.get('required') or []
        texts = self.kind_keys(props, 'string', True)
        target = next((k for k in required if k in texts), None) or (texts[0] if texts else None)
        if not target:
            return None
        args: dict[str, Any] = {target: text}
        for key in dict.fromkeys(k for k in required if k != target):
            options = (props.get(key) or {}).get('enum')
            if not (isinstance(options, list) and options):
                return None
            args[key] = options[0]
        shaped, faults = self.ask_args(tool, args)
        return shaped if not faults else None

    def interview(self) -> str:
        self.asked = True
        if self.msgs_free() <= 0:
            return ''
        self.widen()
        table = self.key_table()
        plan = self.ask_json(self.plan_prompt(table), [HEAVY, LIGHT], 3500) or {}
        lanes, hinted, order = self.guarded_lanes(plan, table)
        parts = self.dependent_items()
        tier = {n: int(n in parts and not hinted[n]) for n in lanes}
        book = {n: {'asked': set(), 'found': 0, 'spent': 0, 'shown': [], 'outcome': []} for n in lanes}
        told, sent, follow = [], [], []
        while self.msgs_free() > 0 and not self.finished and self.left() > 6:
            number, labels = follow.pop(0) if follow else self.next_item(lanes, book, order, sent, tier)
            if not labels:
                break
            lane = book[number]
            lane['asked'].update(map(_words, labels))
            lane['shown'].append(labels)
            question = self.list_question(number, labels)
            batch = self.send([(number, labels[0], question)])
            if not batch:
                break
            sent.extend(batch)
            lane['spent'] += 1
            before = [len(item.told) for item in self.items]
            answer = batch[0][2]
            models = (LIGHT, HEAVY) if self.plain_answer(answer) else (HEAVY, LIGHT)
            heard = self.hear(batch, models)
            self.take_heard(heard, told)
            grew = [n for n, item in enumerate(self.items, 1) if len(item.told) > before[n - 1]]
            for n in grew:
                book[n]['found'] += 1
            lane['outcome'].append('need' if grew else 'none')
            flagged = [_count(x) for x in _items(heard.get('crowded'))]
            if number in grew or not (1 in flagged or _ONE_AT_A_TIME.search(answer)):
                continue
            # the shopper takes one property per message: single keys for the rest of the episode
            self.one_only = True
            if len(labels) > 1:
                lane['shown'].pop()
                lane['outcome'].pop()
                lane['asked'].difference_update(_words(label) for label in labels[1:])
                follow.insert(0, (number, labels[:1]))
        return self.after_ask(sent, told, [n for n in book if book[n]['found'] > 0]) if sent else ''

    def covered(self, number: int, label: str, sent: list[tuple[int, str, str]]) -> bool:
        core = {w for w in _core(label) if len(w) > 2}
        answers = [answer for n, _, answer in sent if n == number]
        return bool(core) and any(core <= _stem(a) and not (_POINTER.search(a) or re.search('(?i)\\bpage\\b|\\blisting\\b|\\bsold by\\b', a)) for a in answers)

    @staticmethod
    def plain_answer(text: str) -> bool:
        if len(text.split()) > 30 or _POINTER.search(text):
            return False
        return not re.search('(?i)\\bpage\\b|\\blisting\\b|\\bsold by\\b|\\bshop\\b|\\bseller\\b', text)

    def label_owner(self, label: str) -> int | None:
        words = {w for w in _stem(label) if len(w) >= 3}
        plain = _words(label)
        scores = []
        for number, item in enumerate(self.items, 1):
            stems = {w for w in _stem(item.shelf or '') | _stem(item.name) if len(w) >= 3}
            union = words | stems
            overlap = len(words & stems) / len(union) if union else 0.0
            scores.append((10 * (plain in (_words(item.shelf or ''), _words(item.name))) + overlap, number))
        best, number = max(scores)
        return number if best > 0 and sum(1 for s, _ in scores if s == best) == 1 else None

    def lane_keys(self, number: int, table: list[tuple[str, str, int, list[str]]]) -> list[tuple[str, float]]:
        item = self.items[number - 1]
        settled = [_stem(m.partition(':')[0]) for m in item.musts if m not in item.dropped]
        owned = [row[1:3] for row in table if self.label_owner(row[0]) == number]
        rows = owned or ([(name, carried) for _, name, carried, _ in table] if len(self.items) == 1 else [])
        cat_key = self.category_key()
        read = len([r for r in self.full.values() if self.label_owner(str(r.get(cat_key) or '')) == number]) if cat_key else 0
        read = max([read, 1] + [c for _, c in rows])
        settles = lambda key: any(prop and key and (prop <= key or (len(key) >= 2 and key <= prop)) for prop in settled)
        kept = [(name, carried / read) for name, carried in sorted(rows, key=lambda r: -r[1]) if not _DETAIL_KEY.search(name) and not settles(_stem(name))]
        return sorted(kept, key=lambda k: bool(_MIXED_KEY.search(k[0])))

    def guarded_lanes(self, plan: dict[str, Any], table: list[tuple[str, str, int, list[str]]]) -> tuple[dict[int, list[str]], dict[int, set[str]], list[int]]:
        lanes, hinted, order = self.plan_lanes(plan)
        for number in list(lanes):
            keys = self.lane_keys(number, table)
            share = dict(keys)
            lane = list(lanes[number])
            strong = [(key, strength) for key, strength in keys if not _MIXED_KEY.search(key)][:3]
            for key, strength in strong:
                if any(_ask_same_prop(key, other) for other in lane[:3]):
                    continue
                spot = None
                for i, other in enumerate(lane[:3]):
                    plain = _words(other)
                    if plain in hinted[number]:
                        continue
                    weight = share[plain] if plain in share else max([s for name, s in share.items() if _stem(name) & _stem(other)], default=0.0)
                    if weight + 0.34 <= strength:
                        spot = i
                        break
                if spot is None:
                    if len(lane) >= 3:
                        continue
                    spot = len([other for other in lane if not _ask_same_prop(key, other)])
                lane = [other for other in lane if not _ask_same_prop(key, other)]
                lane.insert(spot, key)
            for key, _ in keys:
                if not any(_ask_same_prop(key, other) for other in lane):
                    lane.append(key)
            lanes[number] = lane
        return (lanes, hinted, order)

    def request_ties(self) -> bool:
        if self.fixed_codes:
            return True
        needs = [(n, m) for n, item in enumerate(self.items, 1) for m in item.musts + item.told]
        if any(self.tie_of(n, m) for n, m in needs):
            return True
        text = ' '.join(m for _, m in needs) + ' ' + self.request
        return bool(re.search('(?i)\\b(?:works? with|goes? with|go with|fits?|made to go with|compatible with|pairs? with|paired with|match(?:es|ing)?)\\s+(?:the|whichever|whatever|my|an?|that|those|any|it|them|each)\\b', text))

    def dependent_items(self) -> set[int]:
        size = len(self.items)
        out = {n for n in range(1, size + 1) if any(self.tie_of(n, m) for m in self.items[n - 1].musts + self.items[n - 1].told)}
        tied = bool(out) or self.request_ties()
        anchor = None
        try:
            groups = self.item_rows()
            if tied:
                anchor = self.anchor_item(groups) or self.model_anchor(groups)
        except Exception:
            anchor = None
        return out | (set(range(1, size + 1)) - {anchor}) if anchor else out

    def next_item(self, lanes: dict[int, list[str]], book: dict[int, dict[str, Any]], order: list[int], sent: list[tuple[int, str, str]], tier: dict[int, int]) -> tuple[int, list[str]]:
        first = {n: i for i, n in enumerate(order)}
        ranked = sorted(lanes, key=lambda n: (book[n]['found'] > 0, book[n]['spent'], tier.get(n, 0), first.get(n, len(first) + n)))
        return next(((number, labels) for number, labels in ((n, self.next_list(n, lanes[n], book[n], sent)) for n in ranked) if labels), (0, []))

    def learn_fields(self, observation: Any) -> None:
        self.row_fields.update(k for _, record in self.records_in(observation) for k, v in record.items() if not isinstance(v, (dict, list)))

    def question(self, number: int, label: str, again: bool=False) -> str:
        name = self.items[number - 1].name
        return f'Which {label} do you want for the {name}?' if again else f'What {label} would you like for the {name}?'

    def list_question(self, number: int, labels: list[str]) -> str:
        if len(labels) == 1:
            return self.question(number, labels[0])
        name = self.items[number - 1].name
        return f"For the {name}, what {', '.join(labels[:-1])} or {labels[-1]} would you like?"

    def next_list(self, number: int, lane: list[str], book: dict[str, Any], sent: list[tuple[int, str, str]]) -> list[str]:
        asked, shown, outcome = book['asked'], book['shown'], book['outcome']
        fresh = []
        for label in lane:
            plain = _words(label)
            if plain not in asked and all(not _ask_same_prop(label, other) for other in asked):
                if not self.covered(number, label, sent):
                    fresh.append(label)
                else:
                    asked.add(plain)
        last, kind = (shown[-1] if shown else []), (outcome[-1] if outcome else '')
        dead = {lst[0] for lst, got in zip(shown, outcome) if got == 'none' and len(lst) == 1}
        dead = set(map(_words, dead))
        fresh = [label for label in fresh if _words(label) not in dead]
        kind = '' if kind == 'none' and len(last) == 1 else kind
        if self.one_only:
            return self.single_next(number, last, kind, fresh, dead, sent, shown)
        open_label = lambda label: not self.covered(number, label, sent) and _words(label) not in dead
        props = [t.partition(':')[0] for t in self.items[number - 1].told]
        told_prop = lambda label: any(_ask_same_prop(label, p) for p in props)
        if kind == 'need':
            hit = next((i for i, label in enumerate(last) if _words(label) in asked and told_prop(label)), None)
            tail = [] if hit is None else [label for label in last[hit + 1:] if not told_prop(label)]
            picks = tail + [label for label in fresh if label not in tail]
        elif kind == 'none' and last:
            streak = 0
            while streak < len(outcome) and outcome[-1 - streak] == 'none':
                streak += 1
            if streak > 2:
                picks = fresh
            elif streak == 2 and len(shown) > 1:
                earlier = shown[-2]
                added = [label for label in last if label not in earlier]
                picks = [label for label in added + [x for x in earlier[1:-1] if x not in added] + fresh if open_label(label)]
            else:
                back = [label for label in reversed(last) if open_label(label)]
                cut = ASK_LIST_SIZE - 2
                picks = back[:cut] + [label for label in fresh if label not in back][:2] + back[cut:]
        else:
            picks = fresh
        out: list[str] = []
        for label in picks:
            if all(not _ask_same_prop(label, other) for other in out):
                out.append(label)
                if len(out) == ASK_LIST_SIZE:
                    break
        return out

    def single_next(self, number: int, last: list[str], kind: str, fresh: list[str], dead: set[str], sent: list[tuple[int, str, str]], shown: list[list[str]]) -> list[str]:
        # one property per message: first the unanswered labels of the last list this product got (in order,
        # past a told one), then the lane's fresh labels
        props = [t.split(':')[0] for t in self.items[number - 1].told]
        told_prop = lambda label: any(_ask_same_prop(label, p) for p in props)
        again: list[str] = []
        if kind in ('need', 'none') and len(last) > 1:
            skip = {_words(lst[0]) for lst in shown if len(lst) == 1} | dead
            start = 1 + next((i for i, label in enumerate(last) if told_prop(label)), -1) if kind == 'need' else 0
            again = [label for label in last[start:] if _words(label) not in skip and not self.covered(number, label, sent) and not told_prop(label)]
        return again[:1] or [label for label in fresh if label not in again and not told_prop(label)][:1]

    def send(self, questions: list[tuple[int, str, str]], floor: int=6) -> list[tuple[int, str, str]]:
        tool = self.roles['ask']
        sent: list[tuple[int, str, str]] = []
        for number, _, text in questions:
            if self.finished or self.msg_used >= self.msg_limit or self.left() <= floor:
                break
            args = self.message_args(text)
            reply = self.act(tool, args) if args else None
            if reply is None:
                break
            self.msg_used += 1
            answer = reply.get('observation')
            words = self.spoken(answer)
            self.done_steps.append(self.step)
            self.done_log.append('step ' + str(self.step) + ': message to the shopper ' + repr(text) + ' -> reply ' + repr(words[:300]) + ' (cart then: ' + str(self.cart_mark()) + ')')
            sent.append((number, text, words))
            if isinstance(answer, dict) and answer.get('error'):
                break
        return sent

    def take_heard(self, heard: dict[str, Any], told: list[str]) -> None:
        many = len(self.items) > 1
        for kind in ('needs', 'drop', 'free'):
            for entry in (e for e in _items(heard.get(kind)) if isinstance(e, dict)):
                item_no = self.entry_item(entry)
                item = self.items[item_no - 1]
                if kind == 'needs':
                    need = str(entry.get('need') or '').strip()
                    if not need:
                        continue
                    if need not in item.told:
                        item.told.append(need)
                        told.append(f'item {item_no}: {need}' if many else need)
                    if (item_no, need) not in self.refs and (entry.get('points') is True or _POINTER.search(need)):
                        self.refs.append((item_no, need))
                elif kind == 'drop':
                    prop = str(entry.get('property') or '')
                    if prop.strip():
                        gone = _words(prop.split(':')[0])
                        hit = [m for m in item.musts + item.told if m not in item.dropped and _words(m.split(':')[0]) == gone]
                        item.dropped += hit
                        told += ['dropped ' + m for m in hit]
                elif entry.get('property'):
                    item.free.append(str(entry['property']))
        budget = heard.get('budget')
        if isinstance(budget, (int, float)) and not isinstance(budget, bool) and budget > 0:
            self.budget = budget

    def hear(self, sent: list[tuple[int, str, str]], models: tuple[str, ...]=(HEAVY, LIGHT)) -> dict[str, Any]:
        items = '\n'.join(f'item {n}: {it.name}' for n, it in enumerate(self.items, 1))
        talk = '\n'.join(f'{i}. (about item {n}) Q: {q}\nA: {a}' for i, (n, q, a) in enumerate(sent, 1))
        return self.ask_json(ASK_HEAR + '\n\nITEMS:\n' + items + '\n\nQUESTIONS AND ANSWERS:\n' + talk, list(models), 3000) or {}

    def spoken(self, observation: Any) -> str:
        if isinstance(observation, str):
            return observation
        found: list[str] = []
        pending = [(observation, 0)]
        while pending:
            node, depth = pending.pop()
            if depth > 4:
                continue
            if isinstance(node, str):
                if len(node.split()) >= 2:
                    found.append(node)
            elif isinstance(node, (dict, list)):
                kids = list(node.values()) if isinstance(node, dict) else node
                pending.extend((kid, depth + 1) for kid in reversed(kids))
        return ' '.join(found)[:800] if found else _dump(observation)[:400]

    def search_args(self, query: str, shelf: str | None=None) -> dict[str, Any] | None:
        name = self.roles.get('search')
        schema = self.schemas.get(name or '') or {}
        props = schema.get('properties') or {}
        required = schema.get('required') or []
        texts = self.kind_keys(props, 'string', True)
        template = self.search_template
        if template and template[0] in props:
            key, fixed = template
            paging = (self.shapes.get(name or '') or {}).get('next_arg')
            drop = paging if paging and paging != key else None
            args = {k: v for k, v in fixed.items() if drop is None or k != drop}
        else:
            named = self.brief.get('search_words_arg')
            if isinstance(named, str) and named in texts:
                key = named
            else:
                key = next((k for k in required if k in texts), None) or (texts[0] if len(texts) == 1 else None)
            if not key:
                return None
            enums = [(other, (props.get(other) or {}).get('enum')) for other in required if other != key]
            args = {other: options[0] for other, options in enums if isinstance(options, list) and options}
        args[key] = query
        label = next((lab for lab in self.known_labels() if _words(lab) == _words(shelf)), None) if shelf else None
        filt = next((k for k in texts if k != key and re.search('(?i)section|categor|shelf|department|group|label', k)), None) if label else None
        if filt:
            args[filt] = label
        shaped, faults = self.ask_args(name, args)
        return None if faults else shaped

    def search_rows(self, query: str, shelf: str | None=None, pages: int=0) -> list[str]:
        name = self.roles.get('search')
        args = self.search_args(query, shelf)
        if self.finished or not name or not args:
            return []
        reply = self.act(name, args)
        page = None if reply is None or self.finished else reply.get('observation')
        if reply is None or self.finished:
            return []
        if self.set_tries and not self.price_key:
            self.read_shape(name, page)
        self.observe(name, page)
        self.learn_fields(page)
        self.queries.append(query)
        self.last_search_text = self.show(page, ROW_CHARS)
        if pages > 0:
            self.last_search_text += self.more_pages(name, args, page, max_pages=pages)
            observed = [page, *self.paged_obs]
        else:
            observed = [page]
        self.read_cache[name + _dump(args)] = (self.version, self.step, self.last_search_text)
        ids = [i for obs in observed for i, _ in self.records_in(obs)]
        for ident in ids:
            self.found_by.setdefault(ident, dict(args))
        return ids

    def open_page(self, tool: str, target: str, ident: str) -> bool:
        args, faults = self.ask_args(tool, {target: ident})
        reply = None if faults or self.finished else self.act(tool, args)
        if reply is None or self.finished:
            return False
        page = reply.get('observation')
        self.took_page(tool, page)
        if tool == self.offer_tool():
            self.offer_seen[ident] = self.step
        self.read_cache[tool + _dump(args)] = (self.version, self.step, self.show(page))
        return True

    def listing_text(self, ident: str) -> str:
        return ' '.join(v for v in (self.rows.get(ident) or {}).values() if isinstance(v, str))

    def accepted_series(self, ident: str) -> tuple[set[str], str, str]:
        text = self.listing_text(ident)
        found = {s.upper() for match in _SERIES_LIST.finditer(_ALSO_SERIES.sub(' ', text)) for s in re.findall(_SERIES, match.group(1), re.I)}
        see, model = _SEE_PART.search(text), _MODEL_CODE.search(text)
        return (found, see.group(1).upper() if see else '', model.group(1).upper() if model else '')

    def part_series(self, ident: str) -> str:
        match = _SERIES_CODE.search(self.listing_text(ident))
        return '' if match is None else match.group(1).upper()

    def item_rows(self) -> dict[int, list[str]]:
        cat_key = self.category_key()
        size = len(self.items)
        out: dict[int, list[str]] = {n: [] for n in range(1, size + 1)}
        if cat_key:
            label_of = lambda i: str((self.rows.get(i) or {}).get(cat_key) or '')
            for label in dict.fromkeys(map(label_of, self.seen_order)):
                owner = self.label_owner(label)
                if owner:
                    out[owner].extend(i for i in self.seen_order if label_of(i) == label)
        else:
            for ident in self.seen_order:
                owner = self.label_owner(self.listing_text(ident)[:200])
                if owner:
                    out[owner].append(ident)
        return out

    def anchor_item(self, groups: dict[int, list[str]]) -> int | None:
        return self.pick_anchor(groups, lambda i: self.accepted_series(i)[0], self.part_series)

    @staticmethod
    def name_set(text: str) -> set[str]:
        cleaned = (re.sub('[^a-z0-9]', '', piece.lower()) for piece in re.split(',|;|/|\\band\\b|\\bor\\b', text))
        return {n for n in cleaned if len(n) > 2}

    def model_names(self, ident: str) -> set[str]:
        text = self.listing_text(ident)
        model, sold = _MODEL_CODE.search(text), _ALSO_SOLD.search(text)
        names = self.name_set(sold.group(1)) if sold else set()
        if model:
            names.add(re.sub('[^a-z0-9]', '', model.group(1).lower()))
        return names

    def works_spec(self, ident: str, deep: bool=False) -> tuple[set[str], set[str], set[str]]:
        text = self.listing_text(ident)
        found: tuple[set[str], set[str], set[str]] = (set(), set(), set())
        for clause in (m.group(1) for m in _WORKS_WITH.finditer(text)):
            cut = _EXCEPT.search(clause)
            if cut:
                found[2].update(self.name_set(cut.group(1)))
                clause = clause[:cut.start()]
            found[1].update(_families(clause))
            found[0].update(self.name_set(clause))
        names, families, excluded = found
        code = _more_code(text)
        page = ''
        if deep and code:
            self.more_names(ident, code)
            page = (self.set_pages.get(ident) or ('', ''))[1]
        if not page or page == ident:
            return (names, families, excluded)
        more = self.works_spec(page)
        return (names | more[0], families | more[1], excluded | more[2])

    def works_names(self, ident: str, deep: bool=False) -> set[str]:
        names, families, _ = self.works_spec(ident, deep)
        return names | families

    def more_names(self, ident: str, code: str) -> set[str]:
        if ident in self.set_ext:
            return self.set_ext[ident]
        self.set_ext[ident] = set()
        pattern = re.compile('\\[\\s*' + re.escape(code) + '\\s*\\]', re.I)
        holder = lambda: next((i for i in self.seen_order if i != ident and pattern.search(self.listing_text(i))), None)
        page = holder()
        if not page and self.left() - 2 * len(self.items) > 6:
            self.search_rows(code)
            page = holder()
        if not page:
            self.set_ext[ident] = set()
            return self.set_ext[ident]
        tool = self.offer_tool()
        target = self.single_target(tool)
        if tool and target and page not in self.opened and self.left() - 2 * len(self.items) > 5:
            self.open_page(tool, target, page)
        names = self.set_ext[ident] = self.works_names(page)
        self.set_pages[ident] = (code, page)
        return names

    def model_anchor(self, groups: dict[int, list[str]]) -> int | None:
        return self.pick_anchor(groups, lambda i: self.model_names(i) and not self.works_names(i), self.works_names)

    def tie_of(self, number: int, need: str) -> int:
        if need in self.order_rules:
            return self.order_rules[need]
        linked = re.search('(?i)\\b(?:works? with|fits?|compatible|goes with|matches)\\b', need)
        if not linked or re.search('(?i)\\b(?:sold by|page|listing|shop|store|seller)\\b', need) or not _CHOSEN.search(need):
            return 0
        named = _stem(need.split(':', 1)[-1])
        return next((other for other, item in enumerate(self.items, 1) if other != number and {w for w in _stem(item.name) if len(w) >= 3} & named), 0)

    def show(self, observation: Any, limit: int=SHOW_CHARS) -> str:
        text = _dump(_clip(observation, limit))
        return text if len(text) <= OBS_LIMIT else text[:OBS_LIMIT] + '...(cut)'

def agent_main(problem_data: dict[str, Any]) -> list[dict[str, Any]]:
    try:
        episode = Cairn(problem_data)
    except Exception as exc:
        return [{'kind': 'crash', 'error': f'{type(exc).__name__}: {exc}'[:400]}]
    try:
        return list(episode.run())
    except Exception:
        pass
    try:
        if not episode.finished:
            episode.finish()
    except Exception:
        pass
    return list(episode.trace)

class _G9Gap:

    @staticmethod
    def g9_mark(args: dict[str, Any]) -> str:
        return _dump({k: v for k, v in args.items() if not isinstance(v, int) or isinstance(v, bool)})

    @_soft(None)
    def g9_note(self, name: str, args: dict[str, Any], seen: Any) -> None:
        shape = self.shapes.get(name) or {}
        if not (shape.get('next') and shape.get('next_arg')) or not isinstance(seen, dict):
            return None
        rows = seen.get(shape['rows'])
        if isinstance(rows, list) and rows:
            self.__dict__.setdefault('g9_next', {})[(name, self.g9_mark(args))] = (seen.get(shape['next']), len(rows))
        return None

    @_soft(None)
    def g9_gap(self, name: str, args: dict[str, Any], trimmed: str) -> tuple[dict[str, Any], str] | None:
        if name != self.roles.get('search'):
            return None
        param = (self.shapes.get(name) or {}).get('next_arg')
        given = args.get(param) if param else None
        whole = lambda v: isinstance(v, int) and not isinstance(v, bool)
        got = self.__dict__.get('g9_next', {}).get((name, self.g9_mark(args))) if whole(given) else None
        value, shown = got if got else (None, 0)
        if not whole(value) or not value < given < value + shown:
            return None
        note = '\n[Cairn] Started from ' + f'{param} {value}' + ', the next-page value the store returned for this search: ' + f'{param} {given}' + ' would have skipped the rows between them (the store shows ' + str(shown) + ' rows per page).'
        return ({**args, param: value}, trimmed + note)


for _name in ('g9_mark', 'g9_note', 'g9_gap'):
    setattr(Cairn, _name, _G9Gap.__dict__[_name])

def _g9_compare_room(self: Any) -> int:
    room = _g9_base_compare_room(self)
    try:
        wanted = self.roles.get('compare') or ''
        spec = next((t['function'] for t in self.tools if t['function']['name'] == wanted), None) or {}
        text = str(spec.get('description') or '')
        caps = [n for n in map(int, re.findall(r'\b(?:up to|at most|no more than|maximum of|max(?:imum)?)\s+(\d{1,2})\b', text, re.I)) if n > 0]
        least = min(caps) if caps else None
        if least is not None and least < room:
            self.g9_room_said, room = True, least
            self.compare_bad = min(self.compare_bad or 999, room + 1)
        if self.compare_bad and self.compare_bad <= room:
            room = max(1, self.compare_bad - 1)
    except Exception:
        pass
    return room


_g9_base_compare_room = Cairn.compare_room
Cairn.compare_room = _g9_compare_room

def _g9_offer_tool(self: Any) -> str | None:
    offer, opener = self.roles.get('offer'), self.roles.get('open')
    if offer or not opener:
        return offer or None
    spare = self.__dict__.get('g9_spare_view', '')
    if spare == '':
        spare = None
        try:
            taken = set(self.roles.values())
            names = [t['function']['name'] for t in self.tools]
            found = [n for n in names if n not in taken and self.single_target(n)]
            spare = found[0] if len(found) == 1 else None
        except Exception:
            pass
        self.g9_spare_view = spare
    return spare or self.roles.get('open')


Cairn.offer_tool = _g9_offer_tool

__all__ = ['agent_main']
