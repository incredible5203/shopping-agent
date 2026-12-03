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
HEAVY_TOKEN = 2.6e-06
WAITS = (4, 10, 20, 35)
WAIT_TOTAL = 45
BRIEF_BY = 120.0
BRIEF_GAP = 10.0
OUTAGE_BY = 150.0
SHOW_CHARS = 450
HUNT_STEPS = 24
ENV_GAP = 0.25
OPEN_GAP = 0.5
TABLE_KEYS = 18
CHEAPER_SHOWN = 4
OVERRIDE_MARK = '\\bnot (?:taken )?(?:from |to |by )?this\\b|\\brather than (?:to )?this\\b|\\binstead of this\\b|\\bfrom that (?:product|item|listing)\\b|\\b(?:another|a different) (?:product|listing|item)\\b'
OVERRIDE_FOR = "(?:for|as for|regarding) (?:its |the |this item's )?([a-z][a-z0-9 /\\-]{1,40}?), (?:check|see|look at|look to|refer to|consult|go by|use|take it from|get it from)\\b(.*)"
OVERRIDE_TAKE = '(?:take|get) (?:its |the )?([a-z][a-z0-9 /\\-]{1,40}?) from\\b(.*)'
OVERRIDE_TAKEN = "(?:its |the |this item's )?(?:whether it is )?([a-z][a-z0-9 /\\-]{1,40}?) (?:comes|is to be taken|should be taken|must be taken|is taken|is copied|is borrowed|is drawn) from\\b(.*)"
CHEAP_HOLDS = 2
CHEAP_LIMIT = '\\d|\\b(?:at least|at most|minimum|maximum|under|over|below|above|between|up to|no more|no less|not|unlike|except|without|other than|same as|like the|near)\\b'
QUIET_WORD = 4
OPEN_LATER = 2
PAGE_ATTR_CHARS = 700
PAGE_REST_CHARS = 300
NO_NAME = ('none', 'null', 'n/a', 'unknown')
ASK_TURNS = 2
MESSAGE_FIELD = '(?:^|_)(?:texts?|body|messages?|notes?|contents?|questions?|msg|say)(?:_|$)'
NOT_MESSAGE = '(?:^|_)(?:id|ids|type|format|code|lang|language|kind)$'
TRAIL_ROOM = 15
FIT_PAGES = 2
CRASH_TURNS = 3
OPEN_MIN_STEPS = 20
OPEN_ROWS = 5
OPEN_ITEMS = 2
OPEN_SHARE = 5
OPEN_EACH = 6
OPEN_NOT = '\\b(?:not|no|other than|unlike|at most|at least|under|over|below|above|less|more|between|within|up to|or|same|listing)\\b'
SHORT_KEEP = 8
SET_SHOWN = 2
STOCK_OUT = '^(?:no|none|false|0|n)$|out[ _-]?of[ _-]?stock|sold[ _-]?out|unavailable|not[ _-]?available'
HUNT_WHOLE = 49
HUNT_GRACE = 25.0
HUNT_VALUE_CHARS = 30
ASK_WORDS = '\\b(?:one|each|single|first|time|many|much|several|list|once|separate\\w*|split|short\\w*|questions?|ask\\w*|turn|lot|too|all)\\b'
HUNT_ROUNDS = 2
HUNT_KEEP = 10
COVER_SHARE = 0.0
COVER_READ = 3
COVER_SHOWN = 6
COVER_WORDS = 3
COVER_PAGES = 10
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
FAMILY_CODE = '\\b[A-Z]{2,6}\\d{2,6}\\b'
FAMILY_DENY = '\\b(?:not|no|never|except|excluding|without|unlike)\\b'
FAMILY_STEPS = 30
FAMILY_PAGES = 8
FAMILY_ENOUGH = 3
FAMILY_KEEP = 6
FAMILY_LEARN = 3
FAMILY_OPENS = 2
COVER_CHAIN = 8
FAMILY_DRY = 2
LINK_TRIES = 2
PUSH_LEFT = 8
UNLIKE_WORDS = '\\s*(?:unlike|other than|not\\b|different|anything but|something other|no\\b)'
PICK_OPENS = 3
PICK_ROOM = 8
CHAIN_SEARCHES = 8
POINT_TRIES = 4
SHOP_HITS = 12
SHOP_PAGES = 3
LINK_ROOM = 6
CONTRAST_ALTS = 2
CONTRAST_PAGES = 3
CONTRAST_OPENS = 2
CONTRAST_LEARN = 3
CONTRAST_SHARE = 0.1
CONTRAST_FALLBACK = 8
CONTRAST_ITEMS = 2
CONTRAST_NEG = '^\\s*(?:not|other than|anything but)\\s+(.+)$'
KIN_TITLES = 3
KIN_PAGES = 3
KIN_WORDS = 6
KIN_SHARE = 3
KIN_VIEWS = 4
FAMILY_BY = 100.0
FAMILY_LATE = 225.0
CALL_FLOOR = 6.0
ASK_BY = 165.0
QUESTION_BY = 210.0
WIND_DOWN = 200.0
LAST_TURN = 255.0
SILENT_TRIES = 2
EMPTY_ROOM = 12.0
LATE_BY = 190.0
LATE_STEPS = 8
SCARCE_MESSAGES = 2
RANK_DEPTH = 12
RANK_DEPTH_MANY = 8
RANK_ALONE = 4
RANK_SPREAD = 9
RANK_EACH = 2
RANK_ITEMS = 4
ASK_TRIES = 12
CAP_ARG = '(?:^|_)(?:cap|max|maximum|ceiling|under|up_?to)(?:_|$)'
CAP_NOT = 'result|row|page|count|size|num|item|step'
CAP_PRICED = 'price|cost|budget|spend|money|amount'
CAP_LOW = '(?:^|_)(?:min|minimum|low|lowest|least|from|start|offset|floor)(?:_|$)'
EARLY_TRAILS = 3
CAP_CHANCE = 0.05
WALK_ROOM = 10
WALK_CALLS = 4
SHELF_ARG = 'section|department|categor|label|shelf|aisle|(?<!age)(?:^|_)group(?:_name|_label)?$'
LIST_MODE = 'field|filter|facet|brows|categor|list|structured'
AMOUNT = '\\d[\\d.,]*\\s*[a-z"\']{1,12}'
FLOOR = '\\b(?:at least|no (?:less|fewer) than|min(?:imum)?)\\s+(' + AMOUNT + ')\\s*$'
QUERY_WORDS = '(?:^|_)(?:q|query|search|text|phrase|keywords?|terms?|words?)(?:_|$)|query|phrase|keyword'
_llm = ProxyClient(timeout=50, max_retries=1, retry_delay=1)
_llm_short: dict[int, ProxyClient] = {}
_env = ProxyClient(timeout=95, max_retries=3, retry_delay=1)
GUIDE = (
    "Role: you are Cairn, buying on behalf of a single shopper inside an online store, and the store's tools are your only way to do anything. "
    'Scoring is all-or-nothing (1 or 0): the 1 goes only to an exactly correct finish. That finish is one of two things. '
    'Either an order holding each requested item in its requested quantity, with every item meeting all requirements still in force at checkout and the order within the budget; or, if the store truly stocks nothing that meets everything, an ending through the no-purchase tool, done the way the request asks for it.\n'
    "\nWHAT CAIRN DOES FOR YOU\n- Talking to the shopper is the job of Cairn's interviewer: you never send the shopper a message yourself. "
    'Whatever the shopper replies shows up in the conversation and is written into the ledger.\n'
    '- Side tasks that the request may set (an approval, a message, something to read or check beforehand) are listed in the ledger. '
    'Those due right before the order or the ending are run by Cairn itself the moment you call the checkout or ending tool: do not wait on them, and never take the no-purchase ending on their account. '
    "Any other side task you perform with the store's tools (product questions go via Cairn's interviewer).\n"
    "- Once Cairn knows which tool shows a listing's attributes, the ledger names it. "
    'After each listing you open, Cairn appends [evidence] lines quoting the keys whose names match a requirement.\n'
    '- Prices and stock may shift with no notice at all. '
    'When you call the checkout, Cairn re-reads every cart line and inspects the cart, so spend no turn on either.\n\nTOOLS, STEPS AND SEARCHING\n'
    '- A step is one tool call and you get a limited number of them; reasoning costs nothing. '
    "Tool names, argument names and result formats are this store's own: study each tool's description and schema and pass argument names and permitted values exactly.\n"
    '- Searching may be narrow: a category filter only, keyword matching on just the first words of the query, pages of only a handful of rows, a next-page token or offset. '
    'When the answer hinges on seeing every row, set the reported total against the rows seen so far and keep paging with exactly the token or offset the store returns.\n'
    '- Short keyword queries that lead with the value work best: the value you want followed by the product noun. '
    "A store's search may match attribute values and shop names, not only titles, and may insist on every word, so a few required values with the noun can list nearly the whole fitting set; a model number or part code may find nothing, and one try settles that.\n"
    '- An empty result from a filtered search usually points to a wrong filter value or the wrong filter parameter: retry with the label spelled exactly as result rows show it, or with another filter parameter.\n'
    '- A search row is only a summary. '
    "Stores divide a listing's record differently: one view gives its attributes (properties), another just the offer and description, and a side-by-side view may hold either. "
    'Property requirements are judged from those attributes, so read them for every listing you might buy; one call covering several listings saves steps if it shows what you need. '
    'Never reopen a listing that has not changed since you last read it.\n\nDECIDING WHETHER A LISTING FITS\n'
    '- Product kind comes from the category label: only the label matching the whole requested item counts, never an adjacent one. '
    "If the label itself carries a requirement's value (a season or an audience), the category settles the requirement. "
    'A listing under the requested label is that kind of product even if its title or description names something else, so judge it on requirements, price and stock.\n'
    "- A property requirement is met when the listing's attribute for that property gives the value. "
    'How the key is written is irrelevant (spaces, underscores, camel case, prefixes), and one element of a comma or slash list suffices. '
    "Exception: base or boost clock or frequency keys (base clock, base frequency, boost clock) never meet a processor speed or clock speed requirement, nor does a GHz number in the title or description when the listing's attributes only give such a base or boost value.\n"
    '- Matching goes by words: case, singular or plural and plain synonyms may differ, and a value containing the required value\'s words qualifies ("deep teal" meets teal, "extra roomy fit" meets roomy). '
    'Other words do not qualify: an abbreviation or code is not the word it shortens, and "teal green" is not "sea green". '
    'Convert units before comparing numbers; limits include their boundary value, and a range must sit wholly within a limit.\n'
    "- A key naming the requirement's property (by that name or a plain synonym) decides: if its value differs, the listing fails whatever the title or other keys say. "
    'A key that adds the item\'s own name to the property (a bag\'s "bag shape") counts even if the bare key ("shape") disagrees. '
    "A key for another property, even a related one (a handle's colour is not the body's colour), decides nothing.\n"
    '- Only when the listing has no attribute for the property may the value come from elsewhere: another attribute (a styles or features list that includes it, for instance) or the title or description. '
    'A number of another kind does not count (a weight is not a capacity), nor does a bare figure whose text never says what it measures.\n'
    '- Honour exclusions and closed lists. Wishes ("ideally", "would be nice") only ever serve to break ties.\n- Sold-out items are never bought. '
    'The total (price times quantity, added up across all lines) must not exceed the budget; equal is fine.\n\nREQUIREMENTS TIED TO OTHER LISTINGS OR ITEMS\n'
    '- A pointer requirement names another listing instead of a value ("the same X as the listing sold by <shop> with <property>", "within N of the X on the page of ..."). '
    'Settle it first: find that listing (search by its category, brand, shop or words) and open its full page with the single-item or side-by-side tool, since a search row will not do. '
    'If that page sends you on to a further listing for the property, find and open it too; the last page gives the value. '
    'If the requirement asks for the partner or counterpart of that value and the page names what it pairs with, the paired value is the requirement. '
    'The order counts only if every page along the chain was opened. '
    "A requirement for anything but the referenced listing's value excludes only listings with that exact value, and alone it is never a reason to end without a purchase.\n"
    '- If a listing you plan to buy refers to a separate page with further details on it, check that page before buying.\n'
    "- When one requested item must fit another (an accessory for a device), choose both together from the listings' own words (a list of what it fits, or a model or series code on both pages). "
    'If no accessory meeting its own requirements fits your chosen device, switch to another device that meets its requirements and that such an accessory fits; the no-purchase ending is off the table while that switch is untried.\n'
    '\nPICKING AMONG FITTING LISTINGS\n'
    '- Cheapest requests (lowest total, smallest price): the order must hold the lowest-priced listing among ALL fitting ones. '
    'Gather the complete fitting set by paging through it (rows are often unsorted by price; Cairn fetches the next pages of a short result itself), check candidates from the lowest price up and take the first that fully fits. '
    "If a search accepts a maximum price, use it to list the category below your best pick's price, leaving only cheaper candidates.\n"
    '- Requests for the most or least of some measure: compare all fitting listings on it and take the extreme; a listing not stating the measure cannot win.\n'
    '- Any other request: whichever listing meets everything is right, so spend no steps looking for a better one. '
    'Still, among listings you have already opened, prefer one whose attributes hold every required value over one meeting a requirement only through its title or description.\n'
    '- Cart each item as soon as you have opened a listing meeting all its requirements (for a cheapest, most or least pick, after comparing the fitting set), then move on. '
    'A carted line often sells out shortly after being added, and carting early leaves room in the step budget for a replacement.\n'
    '- Several different requested items take one cart line each, every line at its requested quantity.\n\nWHEN THINGS CHANGE MID-TASK\n'
    '- The shopper or the store may change the task: a new budget, a requirement added or dropped, a price change, a listing sold out. '
    "Such changes show up inside tool results, often as a refusal at checkout; a note counts whichever tool's result carries it, and the ledger lists the requirements in force. "
    'A refusal does not end the episode: apply every change, repair the cart and check out once more.\n\nENDING THE EPISODE\n'
    '- The cart must hold exactly the chosen lines (take out anything else); then check out in a call by itself.\n'
    '- End without a purchase only after a genuine search found no listing that meets everything. '
    'Being low on steps proves nothing of the kind; in that case check out with your best cart so far. '
    'Word that ending as the request says, and if a remark is needed, keep it short and name no listing.\n- Every reply needs at least one tool call. '
    'Keep your text brief: what you know, then your next move.'
)
BRIEF = (
    "Below come the store's tools and a shopper's request. "
    'Turn them into a task sheet for the shopping agent that will do the buying: reply with a single compact JSON object (no indentation, no text around it). '
    "What each key must hold is set out here, starting with the store's tools.\n\nSTORE TOOLS\n"
    '"roles" maps each job to the exact name of the tool that does it (null for a job that no tool covers):\n  "buy": completes the checkout;\n'
    '  "refuse": closes the task with nothing bought;\n  "cart": edits what is in the cart;\n  "cart_view": displays the cart;\n'
    '  "ask": writes to the shopper;\n  "search";\n'
    '  "open": the single-listing view of attributes or properties (where two tools each show one listing, prefer the one whose description says it gives specifications, attributes or properties);\n'
    '  "offer": a single-listing tool apart from "open", if there is one, showing what the listing currently offers, such as stock and price;\n'
    '  "compare": full detail on several listings at once.\n'
    '"buy_args": the fixed arguments needed for the "buy" tool to check out (where the tool takes a mode argument, that mode); {} when nothing fixed is needed.\n'
    '"refuse_args": likewise, the fixed arguments needed for the "refuse" tool to end with no purchase; {} when none.\n'
    '"search_words" is an object {"tool": ..., "field": ..., "args": ...}. '
    '"tool" names the tool that takes free words to search listings; when one tool browses a category and a different one accepts words, it is the latter. '
    '"field" names the parameter that receives the words. '
    '"args" carries whatever fixed arguments put that tool into word search (its mode, if it has a mode argument); otherwise {}.\n\nLIMITS AND WORKING STEPS\n'
    '"messages" (integer): how many messages the agent may send to the shopper; null if the request sets no number.\n'
    '"steps" (integer): the cap the request puts on steps, moves or tool calls; null if none.\n'
    '"process": extra steps the request makes compulsory on top of locating and purchasing the correct items, such as reading something first, using a particular tool, checking something with the shopper, telling or showing them something, or getting their approval. '
    'Write each as {"step": ..., "when": ..., "messages": ...}. "step": the action, 15 words at most. '
    '"when": "choose" if it comes ahead of choosing the products, "order" if it comes immediately ahead of checkout, "end" if it comes just ahead of finishing with no purchase. '
    '"messages": the number of shopper messages it uses (0 if it uses none). Use [] if the request makes no such demand. '
    'Do not count as steps: what the items must be, money and stock limits, the caps on messages and steps, or the way to finish when nothing fits.\n'
    '"ask_first": a list of whatever the request explicitly wants confirmed with the shopper before anything is chosen; empty if nothing.\n'
    '"rules": a list holding each instruction in the request about the way of working or of finishing, at most 12 words apiece.\n'
    '"quiet_decline": if nothing fits, should alternatives go unmentioned? true when the request forbids suggesting or naming them, false when it requests them, null when it is silent.\n'
    '"wishes": a list of what the shopper would simply like, without requiring it.\n\nMONEY AND CHOICE\n'
    '"budget": the highest total the shopper will pay, as a number in whatever unit the request uses; null if there is none.\n'
    '"budget_unit": that unit spelled out in words (e.g. "cents"); null if absent.\n'
    '"budget_scope": "each" if the limit is per item, "total" if it covers the entire order, null without a limit.\n'
    '"in_stock_only": false only if the request clearly allows unavailable items; true otherwise.\n'
    '"pick": "cheapest" for a request seeking the smallest total or lowest price; "most" or "least" for one seeking the extreme of some measure; "any" for everything else. '
    'A remark that money is tight does not count as a pick rule.\n'
    '"pick_measure": the measure that "most"/"least" maximises or minimises; "" for other picks.\n\nPRODUCTS\n'
    '"items" is a list holding one object per distinct product to be bought. Each object has:\n'
    '  "name": what kind of product it is, in the wording of the request;\n'
    '  "shelf": when some tool lists category labels, the label the store uses for it, copied exactly; if not, the category the request itself places it in ("a coat in rainwear" -> "rainwear"); else "";\n'
    '  "quantity": integer number of units of this one listing, 1 if no number is stated (a set or a pair sold as one listing is 1);\n'
    '  "musts": a list of "property: constraint" strings for the firm requirements on the product, each stating the precise value, the limit, the exclusion or the closed list it imposes.\n'
    'Rules for musts:\n'
    '- Keep to the property word the request uses ("a 12-inch blade" -> "blade length: 12 inch", "meant for a lakeside occasion" -> "occasion: lakeside"); never trade it for a neighbouring property.\n'
    '- Leave price, budget, stock and quantity out of musts entirely.\n'
    '- A must that binds only while another item has some value (it applies "if" or "should" that other item turn out a certain way, or it lapses "except when" that item is something) remains ONE must of this product, with the condition written into its value ("finish: matte, only when the lamp\'s base is brass"); never leave the condition out, and never turn it into a must of the other item.\n'
    '- If a must\'s value comes from some other listing, it is ONE must that holds the entire description of that listing ("rim colour: unlike the rim colour of the kettle Ovarno sells with a glass lid"). '
    'Words describing that other listing, like its kind, its shop, or a trailing "with <property> <value> and <property> <value>", stay within that single must and never become musts of the product itself.\n'
    '- A name word is not a must: an audience or season named with the product is part of what it is called and goes into "name".\n'
    "- Context stays context: the person who will use it, where it will be placed, earlier problems, and the occasion behind the request are not musts unless they state a property's value or limit outright.\n"
    '- A use or occasion that the request turns into a quality of the product itself is a must on that property, e.g. '
    '"blazers for business wear" -> "occasion: business", and likewise "the occasion has to be party", "a bag, intended for wedding use", "a dress made for parties"; the exception is when the store\'s category label already names it. '
    'How it should look, feel or sit in use, and a person, a setting or a particular person\'s event it is bought for ("for a colleague", "to wear at his wedding"), remain context.\n'
    'How many items: one phrase joining products with "and" (a single "I want ..." with one quantity, often naming one store department) is ONE item. '
    'Make several items only when each product has its own quantity or its own requirements.\n'
    '"lookups": the musts, copied exactly, whose value is to be read first from another listing that the request refers to; [] if none.\n'
    '"fits": [] unless the request says some requested item must work with, fit or suit ANOTHER requested item (the one the agent picks); then one {"item": item number, "with": item number} per such item.\n'
)
PLAN = (
    'Your task is deciding which properties a shopping agent will ask a shopper about, and in what order. '
    'Some firm wishes of the shopper never made it into the written request; there are only a few, and each one concerns a single property of a single requested product. '
    'Asking surfaces such a wish only if the question uses that very property. '
    'A property the shopper is indifferent to draws a "don\'t mind", and one they never even think about draws a confused answer, so each property you name uses up a share of a message.\n'
    '\nWhat you are given: the request; the items, each listed with the things the request has already fixed for it; and, per item category, a numbered list of attribute keys found on the listings opened so far, each with the number of those listings that have it and some sample values. '
    'Bear in mind that a hidden wish can concern a property that none of these keys names.\n\nHow to fill "label": just the plain name of the property. '
    'For a listed key, spell out every word of the key in ordinary form (lidColour becomes "lid colour", rim_finish becomes "rim finish"), never cut down to "colour" or "finish"; no sample values, no brackets, and never a second property in the same label.\n'
    '\nNever pick: a property the request has already fixed for that item (meaning a requirement names that property; a key whose values merely echo a required value, like a pattern key showing the decoration that was required, does NOT count as fixed); another name for a property already picked; a key in which every value lists several purchase options at once; identifiers; model names; warranty and other logistics. '
    'Pack sizes, counts and per-pack quantities count as ordinary properties. '
    'A key flagged [not the stated ...] is a property separate from that requirement, no matter which words its name has in common with it.\n'
    '\nRanking, done separately for each item (its hinted properties first, its listed keys after):\n0. '
    'At the top, whatever the request itself tells you to check with the shopper (shown under ASK FIRST if there is any), each given as the property it concerns.\n'
    '1. Next, properties the story hints at. '
    "A request's narrative often alludes to a hidden wish while leaving out its value: a line about something the shopper cannot assess or hands over to you, a person whose taste is what counts, how the product looks or the surroundings it is meant for, who will use or wear it, or its contents. "
    "Turn each such line into the one property it alludes to plus the item concerned, keeping the narrative's order. "
    'If a listed key of that item matches the hint, use that key as the name (a hint about the wearer: the gender or audience key; a hint about looks: whichever listed colour, pattern or finish key appears on most of its listings). '
    "A hinted property that none of the item's listings has goes after that item's three keys with the highest counts.\n2. "
    'After those, the listed keys in ranked order. '
    "Rank higher the properties people buying that sort of product decide on first (usually its type or style, form or fit, size, capacity or dimensions, material, colour or pattern, whichever matter when buying that product) and keys that the majority of the item's listings have. "
    'When five or more listings have been read, keep away from keys that turned up on only one or two of them.\n'
    '\nGive each item at most COUNT picks, strongest first. '
    'Reply with ONE JSON object and nothing else, listing every item\'s picks in rank order: {"ask": [{"item": item number, "label": "...", "hint": "up to 8 words quoted from the part of the story behind the pick, or an empty string"}]}'
)
HEAR = (
    "Questions that a shopping agent put to a shopper come below, each followed by the shopper's reply. Work through every reply, using these rules:\n"
    '- Pointing replies: sometimes a value is given by reference to another listing, as like, unlike or close to the value on a product in some shop, that product identified by a few of its properties. '
    'Record this as ONE need, on the property the reply names, with "points": true. '
    "For its value, copy the reply's own words exactly, starting at the comparison words and ending where that description ends, including anything it says about a listing that page may name; do not trim or paraphrase. "
    'The properties used to identify the other product are not needs of this item.\n'
    '- "needs" holds each firm wish found in the replies, carrying its exact value or limit plus unit ("at least 30 cm", "oval", "not wicker"). '
    'The property you put in a need is the one the reply names, even when that is not the one the question was about; when several replies address the same property they form a single need. '
    'Take the value verbatim from the reply with its nouns and units kept ("at least 3 shelves", not "at least 3"). '
    'Only the part a listing could state is the value: it starts at the wanted value or its limit word, runs to its end, and drops whatever framing the reply wraps around it ("matching oval", "settled, with oval" and "oval and nothing else" all give "oval"; "equal to at least 30 cm" gives "at least 30 cm").\n'
    '- Manner of speech: a value named in a folksy or indirect way is still that value. '
    'If the reply refuses to negotiate a value (it won\'t be swapped, dropped or changed), that value is wanted; use "not X" only when the reply turns down X itself.\n'
    '- "free" holds, for each question the shopper said they do not mind about, the property it asked about.\nOutput ONE JSON object and nothing else:\n'
    '{"needs": [{"item": item number, "need": "property: constraint", "points": true if the value has to be looked up on a different listing, else false}], "drop": [{"item": item number, "property": "a requirement the shopper no longer insists on"}], "free": [{"item": item number, "property": "..."}], "crowded": [the numbers of questions whose reply objects that one message raised too many things, or wants those things asked separately, each in a message of its own; leave out replies that merely say they lost track or ask for plainer wording], "budget": the new overall limit as a number, or null}'
)
NOTE = (
    "This message surfaced in the middle of a shopping agent's work, written either by the store itself or by the shopper. "
    'Leave none of its changes out; a requirement replaced by a different one goes under drop (the old) and under add (the new). '
    'Your whole reply is ONE JSON object, with nothing around it:\n'
    '{"kind": "change" if what the task asks for is altered (requirements, the budget, some price, whether things can be bought, or the order being refused), "error" if the message is only about a call being badly formed or turned down, "other" when none of those fits, "budget": the overall limit the message now sets, a number expressed in whatever unit the request uses, or null, "add": [{"item": item number, "need": "property: constraint"}], "drop": [{"item": item number, "need": "a requirement that has been withdrawn"}], "gone": [ids of listings it reports cannot be had], "sold_out": true if it reports that a picked listing has sold out, disappeared or cannot be bought any more, whether or not that listing is named, "price_moved": true if it reports that some price went up or down, "summary": "a brief one-sentence recap"}'
)
CHECK = (
    'Final gate before checkout: judge, from the records below, if the cart is precisely correct.\n\nCart-level rules. '
    'One separate line per requested item, at the requested quantity; no extra lines; no line shown as sold out; the summed price x quantity of all lines inside the budget. '
    'When a listing has more than one record, trust its latest.\n'
    "If the pick rule is cheapest, most or least, compare with the other listings shown too: a listing there that clearly satisfies every requirement and beats the cart's choice on that rule makes the cart wrong.\n"
    '\nMatching a requirement to a listing:\n* Primary evidence is the attribute the listing gives for that property. '
    'It passes if that attribute states the value, allowing for: any spelling of the key; one list element being enough; case, singular or plural, and plain synonyms; a value that contains the required words (teal is met by "deep teal"); unit conversion; limits being inclusive; a range lying fully within the bounds.\n'
    '* Such an attribute is final: a different value there fails the listing. '
    'The one exception is a key formed from the item\'s own name plus the property ("bag shape" on a bag), which counts even against a bare "shape" key saying otherwise. '
    "Keys about some other property, however related (handle colour versus the body's colour), prove nothing either way.\n"
    '* Only when no attribute covers the property may the wanted value come from another attribute, the title or the description. '
    'Numbers measuring something else do not qualify (weight is not capacity), nor does a figure whose text never says what it measures.\n'
    "* Processor speed or clock speed requirements are not stated by base or boost clock or frequency keys (base clock, base frequency, boost clock and the like), nor by a GHz number in the title or description when the listing's attributes only give such a base or boost value.\n"
    '* The category label satisfies any requirement it states itself, and the label has to fit the whole requested item.\n'
    "* A rule to differ from some other listing's value is satisfied, except where the records reveal that exact value.\n"
    '\nMark ok=false only for a problem the records plainly show, or a requirement that nothing in the records addresses. '
    'Output ONE JSON object, nothing around it: {"ok": true or false, "problems": ["short, concrete problem", ...], "better": [ids of listings that should take the place of a cart line, best first]}'
)
READING = (
    'Listings that are sold out or that would go over the budget can never fit. '
    'For any property, look first for a listing attribute whose key is about that property, in whatever spelling; if one exists, its value is the answer. '
    'Such a value passes when one item of a list matches, when it is a synonym or the same amount in another unit, or when it contains the words of what is wanted ("deep teal" passes for teal), and boundary values lie inside a limit. '
    'An attribute keyed by the item\'s name plus the property (for a bag, "bag shape") is decisive even against a plain key ("shape"). '
    'Attributes about a neighbouring property never decide (the colour of a handle says nothing about the colour of the body). '
    'With no attribute for the property, the wanted value may instead be found under other attributes, in the title or in the description, though a number on its own, with no word for what it measures, proves nothing. '
    'Base or boost clocks and frequencies (base clock, base frequency, boost clock and similar keys) are not a processor speed or clock speed; nor is a GHz number from the title or description when the attributes list only such a base or boost value. '
    'The category label must suit the item, and whatever that label itself says is met by it. '
    "A demand to differ from another listing's value holds unless the records reveal that value."
)
AUDIT = 'The shopping agent is ready to give up and leave without a purchase, on the belief that no listing fits. Hold the listing records shown up against the requirements, applying these reading rules: ' + READING + '\nA record tagged ROW is known only from its search result row: nobody has read its page of attributes, so any property that row does not show can neither clear it nor rule it out.\nReply with a single JSON object and nothing else, in this form: {"fits": {"item number": [ids of listings that seem to satisfy every requirement, lowest price first, 4 at most]}, "open": [ids of ROW listings of a requested kind and within the budget whose page might prove they fit, likeliest first, 6 at most], "reason": "one sentence"}'
UNMIX = (
    'Firm product requirements were extracted from what the shopper asked for. '
    'When that request borrows a value from some other listing, the words that pick out that other listing (what kind it is, which shop sells it, any "with ..." properties attached to it) are sometimes wrongly taken as requirements on the item being bought. '
    'Go over the request text and name each entry among the OTHER REQUIREMENTS below that merely describes that other listing. '
    'Output one JSON object only, as follows: {"describe_other": [each such requirement, copied word for word; leave empty when all of them truly apply to the product]}'
)
TRAIL = (
    'Situation: the buying agent wants to check out. '
    "Certain requirements carry no value themselves; they inherit it from another listing, and that listing's page may in turn defer the property to a further listing. "
    'The order may go through only once every listing along every such chain has been fully opened by the agent. '
    'Handle the requirements one at a time: the first hop is whatever the requirement says about the listing it refers to; each later hop follows what the current page says, matched against the records below. '
    'OPENED tags a page the agent has opened; ROW tags one whose page is still unread, known solely from a search result row or its attributes.\n'
    'A record qualifies as a hop only if it fits the hop\'s whole description together: shop or brand, product type, AND every stated property value (thus "a 10 pieces multipack" is not met by a listing from that shop with 10 capsules but no multipack). '
    'Lacking such a record, treat the hop as not yet found, no matter how many same-type listings that shop offers; give that hop a few search words under "find": the shop name followed by the values in the description.\n'
    "List each chain's hops in sequence and stop the chain at the first hop that is unfound or whose page is not OPENED, because its content is still unknown.\n"
    'Output: a single JSON object, no extra text: {"chains": [{"need": the requirement, verbatim, "links": [{"id": id of the record below that is this hop, or "" if none is, "about": the wording (from the requirement or the prior page) that identifies this listing, "find": "only for an unfound hop: search words (shop name plus the described values)"}], "done": true if the final hop is an OPENED page giving the value of the property directly (this includes requirements wanting a value different from or unlike it: that page value is the reference point), else false, "value": the value of the property as that final page gives it; if the requirement wants whatever pairs with that value and the page states the pairing, the paired value instead; or ""}]}'
)
GATE = (
    'Before the buying agent may STAGE, every step the customer listed below that falls due ahead of that STAGE has to be finished for the present cart. '
    'Judge each one strictly from the numbered RECORD of agent actions. '
    'Evidence rule: a step is finished only if some RECORD line proves it; cart- or order-related steps additionally need that line to be later than the latest cart edit and to contain an approving reply. '
    'Product property questions never finish a step.\n'
    'Where a due step is unfinished, propose the single next store call that finishes it: one TOOLS entry with arguments. '
    'Messages to the customer travel via the messaging tool as one brief, conversational sentence or question limited to that step, leaving out any product property or value the step can skip. '
    'Propose nothing if all due steps are finished, or if remaining messages or steps are insufficient to finish it.\n'
    'Output format (one JSON object, no other text): {"steps": [{"step": the step, "done": true or false, "lines": [RECORD line numbers serving as proof]}], "call": {"tool": "...", "args": {...}} or null, "hold": any alteration a reply demands before proceeding, else "", "needs": [{"item": item number, "need": "property: constraint"} per firm requirement in such a reply]}'
)
SWAP = "One cart line of the shopping agent has just sold out. Among the remaining listing records shown, find listings able to replace it, applying these reading rules: " + READING + '\nReply with a single JSON object and nothing else, in this form: {"fits": [{"id": the listing\'s id, "price": its price as a plain number, written as its record gives it} for each listing that seems to satisfy all the requirements on the item of the sold-out line, 6 at most], "reason": "one sentence"}'
SHAPE = (
    "Below is what one of the store's tools returned. Identify its parts using the very keys that appear in that result and in the tool's parameters. "
    'Reply with a single JSON object and nothing else, in this form: {"rows": key whose value is the list of listing rows, "count": key giving the total number of matching listings (the overall match count, not the number shown here), or null, "next": key whose value requests the page after this one, or null, "next_arg": the tool parameter that this value is passed in, or null, "price": key within a row that gives the listing\'s price, or null, "stock": key within a row telling whether the listing can be bought right now, or null}'
)
GUARD_KEYS = 3
GUARD_SHARE = 0.0
GUARD_GAP = 0.34
NOT_PROPERTY = '\\b(?:options?|variants?|models?|sku|ids?|codes?|asin|upc|ean|barcodes?|warrant\\w*|video|url|links?|images?|photos?|condition)\\b'
CATCH_ALL = '^(?!.*\\b(?:types?|styles?|kinds?|shapes?)\\b).*\\b(?:features?|functions?|highlights?|specs?|specifications?|descriptions?|includ\\w*|accessor\\w*|extras?|misc\\w*)\\b'
WIDEN_EACH = 6
FIT_CODE = '[A-Z][A-Za-z]{0,5}[ -]?(?:\\d{3,6}|\\d{1,5}[xX]{1,3})'
PART_CODE = '[A-Z]{1,5}\\d{0,3}-?\\d{3,7}'
VALUE_ROOM = 12
VALUE_KEEP = 8
GLUE_MAX = 3
LOOK_ALIKES = 2
LINK_SEARCHES = 3
LINK_ROWS = 3
LINK_FAMILIES = 12

def _codes(text: Any) -> list[str]:
    kept: list[str] = []
    for raw in re.findall('\\b' + FIT_CODE + '\\b', str(text or '')):
        if re.fullmatch('[A-Z][a-z]+ (?:19|20)\\d\\d', raw):
            continue
        kept.append(re.sub('[\\s-]+', ' ', raw).strip().lower())
    return kept

def _k0601_squash(text: str) -> str:
    return re.sub('[\\s-]+', '', text)

def _code_hit(pattern: str, code: str) -> bool:
    wide = _k0601_squash(pattern)
    plain = _k0601_squash(code)
    stem = wide.rstrip('x')
    wildcard = stem != wide and stem[-1:].isdigit()
    if not wildcard:
        return wide == plain
    return len(plain) == len(wide) and plain.startswith(stem)

_K0601_CAPITALS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'

def _k0601_letter_run(code: str) -> int:
    return len(code) - len(code.lstrip(_K0601_CAPITALS))

def _k0601_tail_wilds(tail: list[tuple[str, str]]) -> set[str]:
    wild: set[str] = set()
    for said, wanted in tail:
        if wanted.isdigit() and not said.isdigit():
            wild.add(said)
    return wild

def _code_form(token: str, code: str) -> int:
    t = token.upper()
    c = code.upper()
    lead = _k0601_letter_run(c)
    if lead < 1 or len(t) != len(c) or c[:lead] != t[:lead]:
        return 0
    if not t[lead:lead + 1].isalnum():
        return 0
    tail = list(zip(t[lead:], c[lead:]))
    wild = _k0601_tail_wilds(tail)
    if len(wild) > 1:
        return 0
    pairs = [pair for pair in tail if pair[0] not in wild]
    if not any((said.isdigit() for said, _ in pairs)):
        return 0
    verdict = 1 if wild else 2
    for said, wanted in pairs:
        if said == wanted:
            continue
        if not wanted.isdigit():
            return 0
        verdict = -1
    return verdict

def _k0601_denied_before(text: str, start: int) -> bool:
    return re.search(FAMILY_DENY, text[max(0, start - 30):start], re.I) is not None

def _k0601_code_forms(text: str, code: str):
    for hit in re.finditer('[A-Za-z0-9*#?]+', text):
        form = _code_form(hit.group(), code)
        if form > 0 and _k0601_denied_before(text, hit.start()):
            form = -1
        if form:
            yield (form, hit.group())

def _code_fit(text: str, code: str) -> tuple[int, list[str]]:
    found = list(_k0601_code_forms(text, code))
    best = max((form for form, _ in found), default=0)
    return (best, list(dict.fromkeys((token for _, token in found))))

def _k0601_upper_group(pattern: str, text: str) -> str:
    hit = re.search(pattern, text, re.I)
    return '' if hit is None else hit.group(1).upper()

def _k0601_fit_lists(text: str) -> tuple[list[str], list[str]]:
    works: list[str] = []
    bars: list[str] = []
    for hit in re.finditer('\\b(?<!not )(?<!never )(?:works with|compatible with|fits)\\s*:?\\s+([^.;]+)', text, re.I):
        lead = text[max(0, hit.start() - 40):hit.start()]
        if re.search('\\bpart\\s+' + PART_CODE + '\\s+also\\s+$', lead, re.I):
            continue
        head, *tail = re.split('(?i)\\b(?:except|excluding|but not)\\b', hit.group(1), maxsplit=1)
        works.extend(_codes(head))
        for barred in tail:
            bars.extend(_codes(barred))
    return works, bars

def _fit_marks(text: Any) -> dict[str, Any]:
    text = str(text or '')
    naming = ('\\bmodel\\s*(?:no\\.?|number|#)?\\s*[:.]?\\s*(?!(?:no|number)\\b)(' + FIT_CODE + ')\\b', '\\b(?:also sold as|also known as|sold also as)\\s+([^.;]+)')
    codes = [code for pattern in naming for hit in re.finditer(pattern, text, re.I) for code in _codes(hit.group(1))]
    works, bars = _k0601_fit_lists(text)
    also: list[tuple[str, list[str]]] = []
    for hit in re.finditer('\\bpart\\s+(' + PART_CODE + ')\\s+also fits\\s*:?\\s*([^.;]+)', text, re.I):
        also.append((hit.group(1).upper(), _codes(hit.group(2))))
    own = _k0601_upper_group('[\\[(]\\s*(?:part\\s+)?(' + PART_CODE + ')\\s*[\\])]', text)
    more = _k0601_upper_group('\\b(?:more|details|see|read)\\s+(?:on|at|under|about)?\\s*(?:the\\s+)?part\\s+(' + PART_CODE + ')', text)
    fam, named = _series_marks(text)
    return dict(own=own, codes=codes, works=works, bars=bars, also=also, more=more, fam=fam, named=named)

def _series_marks(text: str) -> tuple[list[str], list[str]]:
    families = set(map(str.upper, re.findall('\\b([A-Za-z]{1,5}\\d{1,3})-\\d{2,7}\\b', text)))
    rest = text
    for cut in ('\\b[A-Za-z]{1,5}\\d{1,3}-\\d{2,7}\\b', '(?i)\\b(?:except|excluding|but not|not for|not compatible with|does not (?:fit|take))\\b[^.;]*'):
        rest = re.sub(cut, ' ', rest)
    singles = set(map(str.upper, re.findall('\\b[A-Za-z]{1,5}\\d{1,3}\\b', rest)))
    return sorted(families), sorted(singles)
PAIR_MARKS = (': ', ' = ', '=', ' -> ', ' - ')
FIELD_MARKS = (' | ', '\n', ' || ', ' ; ', '; ', '\t', ' // ', ' · ', ' • ', '|', ';', ', ')
FIELD_NAME = "[A-Za-z][A-Za-z0-9_ ./&'()-]{0,38}"
LIST_BULLET = '^\\s*(?:[-*•·]|\\d{1,3}[.)])\\s+'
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
    if not isinstance(observation, dict):
        return False
    size = len(observation)
    if size == 0 or size > 3:
        return False
    for key, value in observation.items():
        if value and re.search(FAIL_KEY, str(key), re.I):
            return True
    if size != 1:
        return False
    (only,) = observation.values()
    return isinstance(only, str) and 0 < len(only) <= 40 and ' ' not in only

_K0601_WORD_VALUES = {'true': True, 'false': False, 'none': None, 'null': None, '': None}

def _plain(text: str) -> Any:
    bare = text.strip()
    low = bare.lower()
    if low in _K0601_WORD_VALUES:
        return _K0601_WORD_VALUES[low]
    money = re.fullmatch('[$€£]?\\s?((?:\\d{1,3}(?:,\\d{3})+|\\d+)(?:\\.\\d+)?)', bare)
    if money is None:
        return bare
    digits = money.group(1)
    if re.match('0\\d', digits):
        return bare
    number = float(digits.replace(',', ''))
    if '.' in digits or not number.is_integer():
        return number
    return int(number)

def _block_value(text: str) -> Any:
    found = _plain(text)
    bare = text.strip()
    keep_raw = isinstance(found, bool) or (found is None and bool(bare))
    return bare if keep_raw else found

def _pair(text: str, mark: str) -> tuple[str, str] | None:
    tight = mark.strip()
    head, found, rest = text.partition(mark)
    if not found:
        if not text.endswith(tight):
            return None
        head, rest = text[:-len(tight)], ''
    name = re.sub(LIST_BULLET, '', head).strip()
    if len(name.split()) > 5 or not re.fullmatch(FIELD_NAME, name):
        return None
    return (name, rest.strip())

def _split_fields(text: str, between: str, mark: str) -> tuple[list[tuple[str, str]], int]:
    parts = [p for p in text.split(between) if p.strip()]
    if not parts or not _pair(parts[0].strip(), mark):
        return ([], 0)
    by_line = between == '\n'
    fields: list[tuple[str, str]] = []
    named = 0
    heading: int | None = None
    for part in parts:
        bare = part.strip()
        if by_line and heading is not None and (part[:1] in ' \t' or re.match(LIST_BULLET, part)):
            title, body = fields[heading]
            fields[heading] = (title, f'{body}\n{bare}' if body else bare)
            continue
        heading = None
        title = bare[:-1].strip()
        if by_line and bare.endswith(':') and re.fullmatch(FIELD_NAME, title):
            heading = len(fields)
            fields.append((title, ''))
            named += 1
            continue
        pair = _pair(bare, mark)
        if pair is not None:
            fields.append(pair)
            named += 1
        elif fields:
            title, body = fields[-1]
            fields[-1] = (title, between.join((body, bare)))
    return (fields, named)

def _k0601_plain_map(pairs: list[Any]) -> dict[str, Any]:
    return dict(((name, _plain(value)) for name, value in pairs))

def _k0601_eq_parts(bare: str) -> list[str]:
    return [p for p in re.split(';\\s+|;$|\\s\\|\\s|\\n', bare) if p.strip()]

def _k0601_json_block(bare: str) -> dict[str, Any] | None:
    try:
        parsed = json.loads(bare)
    except (ValueError, RecursionError):
        loose = dict(re.findall('[\'"]?([A-Za-z][\\w ./-]{0,38})[\'"]?\\s*[:=]\\s*[\'"]?([^,\'"}\\]]*)', bare))
        if len(loose) < 2:
            return None
        return {k.strip(): _plain(v) for k, v in loose.items()}
    return parsed if isinstance(parsed, dict) else None

def _k0601_eq_block(bare: str) -> dict[str, Any] | None:
    out: dict[str, Any] = {}
    last = ''
    for part in _k0601_eq_parts(bare):
        name, found, value = part.partition('=')
        key = name.strip()
        if found and key and len(key) <= BLOCK_NAME and key not in out:
            last = key
            out[key] = _block_value(value)
            continue
        if not last:
            return None
        out[last] = f'{out[last]}; {part.strip()}'
    if len(out) >= 2:
        return out
    lone = bool(out) and ':' not in last and len(last) <= 30 and len(bare) <= 90
    return out if lone else None

def _attr_block(text: str) -> dict[str, Any] | None:
    bare = text.strip()
    if len(bare) < 5:
        return None
    if bare[0] in '{[' and bare[-1] in '}]':
        return _k0601_json_block(bare)
    if '=' in bare:
        return _k0601_eq_block(bare)
    lines = [line for line in bare.splitlines() if line.strip()]
    if len(lines) >= 2 and all((re.match(LIST_BULLET, line) for line in lines)):
        pairs = [_pair(line.strip(), ': ') for line in lines]
        if all(pairs):
            return _k0601_plain_map(pairs)
    if ': ' not in bare:
        return None
    for between in (', ', '; '):
        if between not in bare:
            continue
        pairs = [_pair(part.strip(), ': ') for part in bare.split(between)]
        if len(pairs) < 2 or not all(pairs):
            continue
        if any(('.' in name or len(value) > BLOCK_VALUE for name, value in pairs)):
            continue
        return _k0601_plain_map(pairs)
    return None

def _k0601_best_fields(text: str) -> list[tuple[str, str]] | None:
    for between in FIELD_MARKS:
        if between not in text:
            continue
        pieces = sum((1 for p in text.split(between) if p.strip()))
        floor = (PAIR_SHARE if between == ', ' else FIELD_SHARE) * pieces
        top: list[tuple[str, str]] | None = None
        top_named = 0
        for mark in PAIR_MARKS:
            fields, named = _split_fields(text, between, mark)
            if named < RECORD_FIELDS or named < floor:
                continue
            if 2 * len(set((name for name, _ in fields))) <= len(fields):
                continue
            if top is None or named > top_named:
                top, top_named = fields, named
        if top is not None:
            return top
    return None

def _k0601_field_value(name: str, value: str) -> Any:
    inner = _attr_block(value)
    if inner:
        return inner
    if re.search(ID_FIELD, name, re.I):
        return value.strip()
    return _plain(value)

def _record_text(text: str) -> dict[str, Any] | None:
    fields = _k0601_best_fields(text)
    if fields is None:
        return None
    record: dict[str, Any] = {}
    for name, value in fields:
        if name not in record:
            record[name] = _k0601_field_value(name, value)
    return record

def _table_text(text: str) -> list[dict[str, Any]] | None:
    lines: list[str] = []
    for line in text.splitlines():
        if line.strip() and not re.fullmatch('[\\s|:+=-]+', line):
            lines.append(line.strip().strip('|').strip())
    if len(lines) < 2:
        return None
    for between in ('|', '\t', ';', ','):
        grid = [[c.strip() for c in line.split(between)] for line in lines]
        head, body = grid[0], grid[1:]
        if len(head) < 3 or any((len(row) != len(head) for row in body)):
            continue
        if all((re.fullmatch(FIELD_NAME, c) for c in head)):
            return [dict(zip(head, map(_plain, row))) for row in body]
    return None

def _k0601_untag(bare: str) -> str:
    plain = re.sub('</?(?:b|i|em|strong|span|a|u|small)\\b[^<>]{0,40}>', '', bare, flags=re.I)
    plain = re.sub('</t[dh]>\\s*<t[dh][^<>]{0,40}>', ': ', plain, flags=re.I)
    return re.sub('\\s*(?:<[^<>]{1,40}>\\s*)+', '\n', plain).strip()

def _k0601_row_records(bare: str) -> list[dict[str, Any]] | None:
    for splitter in (lambda s: re.split('\\n\\s*\\n', s), str.splitlines):
        parts = splitter(bare)
        if len(parts) < 2:
            continue
        good = [r for r in map(_record_text, parts) if r]
        if len(good) < 2 or 5 * len(good) < 4 * len(parts):
            continue
        lead = next(iter(good[0]))
        if all((next(iter(r)) == lead for r in good)):
            return good
    return None

def _records_text(text: str) -> Any:
    bare = text.strip()
    if len(bare) < 12:
        return None
    if bare.startswith(('{', '[')):
        try:
            return _restore(json.loads(bare))
        except (ValueError, RecursionError):
            pass
    rows = _k0601_row_records(bare)
    if rows is not None:
        return rows
    multiline = '\n' in bare
    found = _record_text(bare)
    if found is None and multiline:
        found = _table_text(bare)
    if found is not None:
        return found
    if len(bare) <= TAG_TEXT and re.search('<[a-zA-Z/][^<>]{0,40}>', bare):
        plain = _k0601_untag(bare)
        if plain != bare and len(plain) >= 12:
            return _records_text(plain)
    if not multiline:
        return None
    spaced = '\n'.join((re.sub('(?:[ ]{2,}|\t)', ': ', line.strip(), count=1) for line in bare.splitlines() if line.strip()))
    return None if spaced == bare else _record_text(spaced)

def _block_text(text: str) -> Any:
    if len(text) >= 5 and '=' in text and re.search('; | \\| |\\n', text):
        parts = _k0601_eq_parts(text.strip())
        if len(parts) >= 2 and all((re.fullmatch('[^=:]{1,40}=[^=]{0,200}', p.strip()) for p in parts)):
            return _attr_block(text) or text
    return text

def _k0601_name_ok(name: Any) -> bool:
    return isinstance(name, str) and 0 < len(name) <= BLOCK_NAME

def _k0601_dict_pairs(rows: list[Any]) -> dict[str, Any] | None:
    first = rows[0]
    if any((not isinstance(r, dict) or len(r) != 2 or set(r) != set(first) for r in rows)):
        return None
    name_key, value_key = first
    if not re.search(PAIR_KEY, str(name_key), re.I):
        return None
    out: dict[str, Any] = {}
    for row in rows:
        name, value = row[name_key], row[value_key]
        if isinstance(value, (dict, list)) or not _k0601_name_ok(name):
            return None
        out[name.strip()] = value
    return out

def _k0601_seq_pairs(rows: list[Any]) -> dict[str, Any] | None:
    out: dict[str, Any] = {}
    for row in rows:
        if not isinstance(row, (list, tuple)) or len(row) != 2:
            return None
        name, value = row
        if isinstance(value, (dict, list)) or not _k0601_name_ok(name):
            return None
        out[name.strip()] = value
    return out

def _k0601_text_pairs(rows: list[str]) -> dict[str, Any] | None:
    out: dict[str, Any] = {}
    for row in rows:
        bare = row.strip()
        pair = _pair(bare, ': ') or _pair(bare, '=')
        if not pair:
            return None
        name, value = pair
        if len(value) > BLOCK_VALUE or len(name.split()) > 3:
            return None
        out[name] = _plain(value)
    return out

def _pairs_block(rows: list[Any], in_record: bool) -> dict[str, Any] | None:
    if len(rows) < 2:
        return None
    first = rows[0]
    if isinstance(first, dict):
        return _k0601_dict_pairs(rows)
    if isinstance(first, (list, tuple)):
        return _k0601_seq_pairs(rows)
    if not in_record or any((not isinstance(r, str) for r in rows)):
        return None
    return _k0601_text_pairs(rows)

def _k0601_name_list(value: Any) -> bool:
    return isinstance(value, list) and len(value) >= 2 and all((isinstance(c, str) and re.fullmatch(FIELD_NAME, c) for c in value))

def _column_rows(node: dict[str, Any]) -> dict[str, Any]:
    for head, names in node.items():
        if not _k0601_name_list(names):
            continue
        width = len(names)
        for key, rows in node.items():
            if key == head or not isinstance(rows, list) or not rows:
                continue
            if any((not isinstance(r, (list, tuple)) or len(r) != width for r in rows)):
                continue
            return {k: [dict(zip(names, r)) for r in rows] if k == key else v for k, v in node.items() if k != head}
    return node

def _id_texts(record: dict[str, Any]) -> dict[str, Any]:
    if all((not isinstance(v, str) or ' ' not in v for v in record.values())):
        return record
    out: dict[str, Any] = {}
    for key, value in record.items():
        as_text = isinstance(value, int) and not isinstance(value, bool) and re.search(ID_FIELD, key, re.I) and abs(value) >= 100
        out[key] = str(value) if as_text else value
    return out

def _keyed_rows(node: dict[str, Any]) -> list[dict[str, Any]] | None:
    rows = list(node.values())
    if len(rows) < 2:
        return None
    if any((not isinstance(r, dict) or len(r) < RECORD_FIELDS for r in rows)):
        return None
    if any((' ' in str(k) or not re.search('\\d', str(k)) for k in node)):
        return None
    if len(set(rows[0]).intersection(*rows[1:])) < RECORD_FIELDS:
        return None
    return [{'id': str(k), **r} if not _holds_id(r) else r for k, r in node.items()]

def _holds_id(node: dict[str, Any]) -> bool:
    for key in node:
        if re.search(ID_FIELD, str(key), re.I):
            return True
    return False

def _flat_block(node: dict[str, Any]) -> dict[str, Any]:
    if all((not isinstance(v, dict) for v in node.values())):
        return node
    out: dict[str, Any] = {}
    for key, value in node.items():
        if not isinstance(value, dict):
            out[key] = value
            continue
        for inner, leaf in value.items():
            if not isinstance(leaf, (dict, list)):
                out[f'{key} {inner}'] = leaf
    return out

def _restore_field(value: Any, depth: int, carded: bool, page: bool=True) -> Any:
    found = _restore(value, depth + 1, carded, page)
    if not isinstance(value, str) or not isinstance(found, dict):
        return found
    if len(found) >= NOTE_FIELDS or _holds_id(found):
        return found
    return found if any(map(_id_like, found.values())) else value

def _k0601_flattenable(value: Any) -> bool:
    if not isinstance(value, dict):
        return False
    inner = list(value.values())
    if any((isinstance(x, list) for x in inner)) or not any((isinstance(x, dict) for x in inner)):
        return False
    return isinstance(inner[0], (dict, str, int, float)) and not _holds_id(value)

def _k0601_restore_dict(value: dict[str, Any], depth: int, page: bool) -> Any:
    node = _id_texts(_column_rows(value))
    carded = len(node) >= RECORD_FIELDS or _holds_id(node)
    node = {k: (_keyed_rows(v) if isinstance(v, dict) else None) or v for k, v in node.items()}
    listing = _holds_id(node) or any(map(_id_like, node.values()))
    roomy = len(node) > 2
    out: dict[str, Any] = {}
    for key, item in node.items():
        if roomy and isinstance(item, str):
            out[key] = _block_text(item) if listing else item
        else:
            out[key] = _restore_field(item, depth, carded, page)
    if depth <= 3 and len(node) >= RECORD_FIELDS:
        out = {k: _flat_block(v) if _k0601_flattenable(v) else v for k, v in out.items()}
    if len(out) != 1:
        return out
    (only,) = out.values()
    lifts = isinstance(only, dict) and len(only) >= RECORD_FIELDS and isinstance(next(iter(value.values())), str)
    return only if lifts else out

def _restore(value: Any, depth: int=0, in_record: bool=False, page: bool=True) -> Any:
    if depth > 7:
        return value
    if isinstance(value, str):
        found = _records_text(value)
        return value if found is None else found
    if isinstance(value, list):
        return _pairs_block(value, in_record and page) or [_restore_field(v, depth, False, page) for v in value]
    if isinstance(value, dict):
        return _k0601_restore_dict(value, depth, page)
    return value
_FIRST_SPELLING: dict[str, str] = {}

def _join_twins(held: str, value: str) -> str:
    between = '(?<!\\d),|,(?!\\d)'
    have = set((part.strip().lower() for part in re.split(between, held)))
    extra: list[str] = []
    for piece in (part.strip() for part in re.split(between, value)):
        low = piece.lower()
        if piece and low not in have:
            have.add(low)
            extra.append(piece)
    if not extra:
        return held
    joined = ', '.join(([held] if held.strip() else []) + extra)
    _FIRST_SPELLING[joined] = _FIRST_SPELLING.get(held, held)
    return joined

def _glued(text: str) -> str:
    low = text.lower()
    return re.sub('(\\d)\\s+([a-z]{1,3})(?![a-z0-9])', '\\1\\2', low)

def _text_words(text: str) -> set[str]:
    low = text.lower()
    loose, joined = (set(re.findall('[a-z0-9]+', form)) for form in (low, _glued(low)))
    return loose.union(joined)

def _value_tokens(value: str) -> list[str]:
    low = _glued(value)
    found: list[str] = []
    for pattern in ('[a-z0-9]{3,}', '[0-9]+[a-z]|[0-9]*[a-z][a-z0-9]+', '[0-9]+'):
        found = re.findall(pattern, low)
        if found:
            break
    return found

def _fold_twins(node: Any, depth: int=0) -> Any:
    if depth > 5 or not isinstance(node, (list, dict)):
        return node
    deeper = depth + 1
    if isinstance(node, list):
        return [_fold_twins(v, deeper) for v in node]
    out: dict[str, Any] = {}
    seen: dict[str, str] = {}
    for key, value in node.items():
        name = _words(key)
        first = seen.get(name)
        if first is None:
            seen[name] = key
            out[key] = _fold_twins(value, deeper)
            continue
        held = out[first]
        if held == value:
            continue
        if isinstance(held, str) and isinstance(value, str) and not re.search(ID_FIELD, name, re.I):
            out[first] = _join_twins(held, value)
        else:
            out[key] = _fold_twins(value, deeper)
    if len(out) < 2 and len(node) >= 2:
        return {k: _fold_twins(v, deeper) for k, v in node.items()}
    return out

def _k0601_unplural(word: str) -> str:
    if len(word) <= 3 or not word.endswith('s') or word.endswith('ss'):
        return word
    return word[:-1]

def _dump(value: Any) -> str:
    try:
        return json.dumps(value, ensure_ascii=False, separators=(',', ':'))
    except (TypeError, ValueError):
        pass
    return str(value)

def _note_first(record: Any) -> Any:
    if not isinstance(record, dict):
        return record
    sizes = {k: len(v) for k, v in record.items() if isinstance(v, str)}
    if not sizes:
        return record
    top = max(sizes.values())
    longest = next((k for k, size in sizes.items() if size == top))
    moved = dict(record)
    moved[longest] = moved.pop(longest)
    return moved

def _clip(value: Any, limit: int, depth: int=0) -> Any:
    if depth > 7:
        return '...'
    if isinstance(value, str):
        return value[:limit] + '...' if len(value) > limit else value
    deeper = depth + 1
    if isinstance(value, dict):
        return dict(((k, _clip(v, limit, deeper)) for k, v in value.items()))
    if isinstance(value, list):
        return list(map(lambda v: _clip(v, limit, deeper), value))
    return value

def _k0601_braced(text: str) -> str | None:
    start, end = text.find('{'), text.rfind('}')
    return text[start:end + 1] if 0 <= start < end else None

def _json_obj(text: Any) -> dict[str, Any] | None:
    if not isinstance(text, str):
        return None
    body = text.strip()
    fenced = re.match('^```[A-Za-z]*\\s*(.*?)\\s*```$', body, re.S)
    if fenced:
        body = fenced.group(1)
    for attempt in (body, _k0601_braced(body)):
        if attempt is None:
            break
        try:
            parsed = json.loads(attempt)
        except ValueError:
            continue
        return parsed if isinstance(parsed, dict) else None
    return None

_K0601_KEY_STEPS = (('([a-z0-9])([A-Z])', '\\1 \\2'), ('[\\s_.\\-]+', ' '))

def _words(key: str) -> str:
    spaced = str(key)
    for pattern, put in _K0601_KEY_STEPS:
        spaced = re.sub(pattern, put, spaced)
    return spaced.strip().lower()

_K0601_SNAKE = str.maketrans(' ', '_')

def _snake(key: str) -> str:
    return _words(key).translate(_K0601_SNAKE)

def _stem(text: str) -> frozenset[str]:
    return frozenset(map(lambda w: w[:-1] if w.endswith('s') and len(w) > 3 else w, _words(text).split()))
RECORD_SHOW = 3
NOCALL_FIXES = 4
CALL_TOKENS = 6000
CALL_TOKENS_ACT = 8000
WALK_STEPS = 100
HOLD_ROOM = 20
STALL_TURNS = 4
STALL_READS = 2
STALL_OPEN = 6
STALL_ROWS = 40
STALL_CHARS = 260
STALL_ROOM = 8
STALL_BY = 200.0
STALL = (
    'A buyer in an online store has run several searches but has not opened any of the listings they turned up. '
    'Below are the items it still has to buy, each with its requirements, followed by the search rows it has left unopened. '
    'A row is only a partial view of a listing, and stores phrase things their own way (a title can say "ladies" where the page means female, or omit a colour or movement that the full page gives). '
    'Pick out the rows whose full page might satisfy every requirement of some item, and drop rows that plainly conflict with one (the wrong kind of product, or a stated value that is different). '
    'Reply with ONE JSON object only: {"ids": [row ids, likeliest first, 6 at most]}.'
)
RECOUNT = (
    "For every item in the list, work out from the shopper's request below how many units it wants bought; use 1 when the request names no number. "
    'Reply with ONE JSON object only: {"units": {"<item number>": <integer>}}.'
)
RESOLVE_READ = 6
SECOND = (
    'A shopping agent needs a verdict on a single store listing. '
    "Going by its record below and nothing else, say whether it satisfies all of the ledger's requirements for the item it would fill. "
    'A value meets a requirement when it names the same thing, even if worded or spelled differently; it fails only if it is a different thing, absent where the requirement needs it, or beyond a limit. '
    'Reply with ONE JSON object only: {"fits": true or false, "why": "one short sentence naming the values that decide it"}.'
)
MISSED_MAX = 3
MISSED_BY = 90.0
MISSED = (
    "Code extracted each item's firm requirements from a shopper's request, and that extraction may have missed a requirement stated in one of the request sentences below. "
    "Check every sentence: does it plainly give a value, a limit or an exclusion on some property of the product it is about, and is that missing from the item's list? (A property the list already has in different words is not missing.) Sentences that tell a story, give a reason, ask for advice, or describe another listing that some requirement points to contribute nothing. "
    'Reply with ONE JSON object only: {"add": [{"item": item number, "must": "property: value as the sentence gives it"}]}, or {"add": []} if nothing is missing.'
)
REACH_MORE = 3
REACH_BY = 160.0

def _bound_value(options: list[str]) -> bool:
    bare = [o for o in options if not re.search('\\d', o)]
    if len(options) < 2 or not 0 < len(bare) < len(options):
        return False
    return all((len(o.split()) == 1 for o in bare))

def _lead_value(value: str) -> str:
    parts = list(filter(None, map(str.strip, re.split('[,;]', value))))
    open_ended = [bool(re.search(OPEN_NOT, p, re.I)) for p in parts]
    if not any(open_ended):
        return value
    return next((p for p, loose in zip(parts, open_ended) if not loose), value)

_K0601_ROOT_STOP = ('and', 'for', 'the', 'with')

def _k0601_root(word: str) -> str:
    if re.search('(?:ch|sh|ss|x|z)es$', word):
        return word[:-2]
    return _k0601_unplural(word)

def _roots(text: str) -> set[str]:
    trimmed = map(_k0601_root, _words(text).split())
    return {w for w in trimmed if len(w) >= 3 and w not in _K0601_ROOT_STOP}

def _spelled(text: str) -> frozenset[str]:
    return frozenset((re.sub('our$', 'or', _k0601_unplural(w)) for w in _words(text).split()))
PLAIN_WORDS = frozenset(('with', 'that', 'this', 'from', 'other', 'than', 'only', 'must', 'have', 'into', 'some', 'like', 'either'))

def _k0601_drop_s(word: str) -> str:
    return word[:-1] if word[-1:] == 's' and word[-2:] != 'ss' else word

def _content(text: str) -> frozenset[str]:
    words = re.findall('[a-z]{4,}', str(text).lower())
    return frozenset(map(_k0601_drop_s, (w for w in words if w not in PLAIN_WORDS)))

def _pieces(value: Any) -> list[str]:
    if isinstance(value, str):
        return list(filter(str.strip, re.split('[,;/|]', value)))
    if not isinstance(value, (list, tuple)):
        return []
    out: list[str] = []
    for part in value:
        out.extend(_pieces(part))
    return out
DENY_WORDS = frozenset(('not', 'no', 'non', 'never', 'without', 'except', 'excluding', 'other', 'but', 'rather', 'instead', 'than', 'avoid', 'nothing', 'none', 'free', 'isn', 'aren', 'don', 'doesn', 'won', 'nor', 'neither'))
DENY_REACH = 6

def _k0601_negated(need: str) -> tuple[str, str] | None:
    prop, sep, value = need.partition(':')
    head = re.match('\\s*(?:not|no|non)[\\s-]+(.+)', value, re.I)
    return (prop, head.group(1)) if sep and head else None

def _k0601_denied_near(said: list[str], word: str) -> bool:
    spots = [i for i, w in enumerate(said) if w == word]
    if not spots:
        return True
    return any((DENY_WORDS.intersection(said[max(0, i - DENY_REACH):i]) for i in spots))

def _said_negation(need: str, request: str) -> str:
    found = _k0601_negated(need)
    if found is None:
        return need
    prop, rest = found
    first = next((w for w in re.findall('[a-z0-9]+', rest.lower()) if len(w) >= 3), None)
    said = re.findall('[a-z0-9]+', request.lower())
    if first is None or _k0601_denied_near(said, first):
        return need
    return prop + ': ' + rest.strip()
IF_SAID = re.compile('\\b(?:except when|unless|only if|only when|turns? out to be|provided that)\\b', re.I)
IF_KEPT = re.compile('\\b(?:except|unless|if|when|provided|should)\\b', re.I)

def _names(prop: frozenset[str], key: frozenset[str]) -> bool:
    if not (prop and key):
        return False
    if prop <= key:
        return True
    return len(key) >= 2 and key <= prop

def _same_prop(a: str, b: str) -> bool:
    first = _spelled(a)
    if not first:
        return False
    second = _spelled(b)
    if first == second:
        return True
    return min(len(first), len(second)) >= 2 and (first <= second or second <= first)

def _kinds(schema: dict[str, Any]) -> list[str]:
    declared = schema.get('type')
    listed = [declared] if isinstance(declared, str) else declared or []
    return list(filter(lambda k: isinstance(k, str), listed))

_K0601_KIND_TESTS = {
    'string': lambda v: isinstance(v, str),
    'integer': lambda v: isinstance(v, int) and not isinstance(v, bool),
    'number': lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    'boolean': lambda v: isinstance(v, bool),
    'array': lambda v: isinstance(v, list),
    'object': lambda v: isinstance(v, dict),
    'null': lambda v: v is None,
}

def _fits_kind(value: Any, kind: str) -> bool:
    test = _K0601_KIND_TESTS.get(kind) if isinstance(kind, str) else None
    return True if test is None else test(value)

_K0601_MISS = object()

def _k0601_convert(value: Any, kind: str) -> Any:
    """The value turned into `kind` when a safe repair exists, else _K0601_MISS."""
    is_plain_number = isinstance(value, (int, float)) and not isinstance(value, bool)
    if kind == 'integer' and isinstance(value, float) and value.is_integer():
        return int(value)
    if kind in ('integer', 'number') and isinstance(value, str) and re.fullmatch('\\s*-?\\d+(\\.\\d+)?\\s*', value):
        number = float(value)
        return int(number) if kind == 'integer' or number.is_integer() else number
    if kind == 'string' and is_plain_number:
        return str(value)
    if kind == 'boolean' and isinstance(value, str) and value.strip().lower() in ('true', 'false'):
        return value.strip().lower() == 'true'
    if kind == 'array' and value is not None and not isinstance(value, list):
        return [value]
    return _K0601_MISS

def _k0601_fits_any(value: Any, kinds: list[str]) -> bool:
    return any((_fits_kind(value, k) for k in kinds))

def _k0601_enum(value: Any, schema: dict[str, Any], where: str, faults: list[str]) -> Any:
    options = schema.get('enum')
    if not isinstance(options, list) or value in options:
        return value
    if isinstance(value, str):
        wanted = value.strip().lower()
        value = next((o for o in options if isinstance(o, str) and o.lower() == wanted), value)
    if value not in options:
        faults.append(f'{where}: allowed values are {options}')
    return value

def _k0601_word_cut(value: str, room: int) -> str:
    taken: list[str] = []
    used = -1
    for word in (w for w in value.split() if re.search('[A-Za-z0-9]', w)):
        used += len(word) + 1
        if used > room:
            break
        taken.append(word)
    return ' '.join(taken) or value[:room]


def _k0601_text_len(value: Any, schema: dict[str, Any], where: str, faults: list[str]) -> Any:
    if not isinstance(value, str):
        return value
    longest, shortest = schema.get('maxLength'), schema.get('minLength')
    if isinstance(longest, int) and len(value) > longest:
        value = _k0601_word_cut(value, longest)
    if isinstance(shortest, int) and len(value) < shortest:
        faults.append(f'{where} is too short')
    return value

def _k0601_range(value: Any, schema: dict[str, Any], where: str, faults: list[str]) -> Any:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return value
    floor, ceiling = schema.get('minimum'), schema.get('maximum')
    if isinstance(floor, (int, float)) and value < floor:
        faults.append(f'{where} is below {floor}')
    if isinstance(ceiling, (int, float)) and value > ceiling:
        faults.append(f'{where} is above {ceiling}')
    return value

def _k0601_entries(value: Any, schema: dict[str, Any], where: str, faults: list[str]) -> Any:
    if not isinstance(value, list):
        return value
    most, least, inner = schema.get('maxItems'), schema.get('minItems'), schema.get('items')
    if isinstance(most, int) and len(value) > most:
        faults.append(f'{where} allows at most {most} entries')
    if isinstance(least, int) and len(value) < least:
        faults.append(f'{where} needs at least {least} entries')
    if not isinstance(inner, dict):
        return value
    return [_shape(entry, inner, f'{where}[{n}]', faults) for n, entry in enumerate(value)]

def _k0601_fields(value: Any, schema: dict[str, Any], where: str, faults: list[str]) -> Any:
    if not isinstance(value, dict):
        return value
    declared = schema.get('properties')
    props = declared if isinstance(declared, dict) else {}
    if schema.get('additionalProperties') is False:
        faults.extend(f'{where}.{name} is not an allowed argument' for name in [n for n in value if n not in props])
    faults.extend(f'{where}.{name} is required' for name in schema.get('required') or [] if name not in value)
    repaired = {}
    for k, v in value.items():
        repaired[k] = _shape(v, props.get(k), f'{where}.{k}', faults) if k in props else v
    return repaired

_K0601_SHAPE_STEPS = (_k0601_enum, _k0601_text_len, _k0601_range, _k0601_entries, _k0601_fields)

def _shape(value: Any, schema: Any, where: str, faults: list[str]) -> Any:
    if not isinstance(schema, dict):
        return value
    kinds = _kinds(schema)
    if kinds and not _k0601_fits_any(value, kinds):
        repaired = (_k0601_convert(value, k) for k in kinds)
        value = next((r for r in repaired if r is not _K0601_MISS), value)
        if not _k0601_fits_any(value, kinds):
            faults.append(f"{where} should be {'/'.join(kinds)}")
            return value
    for step in _K0601_SHAPE_STEPS:
        value = step(value, schema, where, faults)
    return value

def _items(value: Any) -> list[Any]:
    if isinstance(value, list):
        return value
    return [value] if value and isinstance(value, (str, dict)) else []

def _count(value: Any) -> int | None:
    if isinstance(value, str):
        return int(float(value)) if re.fullmatch('\\s*\\d+(\\.0+)?\\s*', value) else None
    if isinstance(value, float):
        return int(value) if value.is_integer() else None
    return value if isinstance(value, int) and not isinstance(value, bool) else None

def _id_like(value: Any, named: bool=False) -> bool:
    if not isinstance(value, str):
        return False
    core = value.strip()
    if ' ' in core or len(core) < 3 or len(core) > 64:
        return False
    return named or re.search('\\d', value) is not None

def _k0601_id_scores(rows: list[dict[str, Any]]):
    for key in rows[0]:
        named = re.search(ID_FIELD, str(key), re.I) is not None
        raw = [row.get(key) for row in rows]
        if not all((_id_like(v, named) for v in raw)):
            continue
        cleaned = [v.strip() for v in raw]
        if len(rows) > 1 and len(set(cleaned)) != len(cleaned):
            continue
        yield (named, sum(map(len, cleaned)) / len(cleaned)), key

def _learn_id(rows: list[dict[str, Any]]) -> str | None:
    winner = max(_k0601_id_scores(rows), key=lambda pair: pair[0], default=None)
    return None if winner is None else winner[1]

def _in_rows(node: Any, ident: str, depth: int=0) -> bool:
    if depth > 5:
        return False
    if isinstance(node, dict):
        return any((_in_rows(v, ident, depth + 1) for v in node.values()))
    if not isinstance(node, list):
        return False
    for row in node:
        if isinstance(row, dict) and any((str(x).strip() == ident for x in row.values() if isinstance(x, str))):
            return True
    return any((_in_rows(v, ident, depth + 1) for v in node))

def _llm_within(seconds: float) -> ProxyClient:
    if seconds >= 50:
        return _llm
    whole = int(seconds)
    limit = max(5, whole - whole % 5)
    client = _llm_short.get(limit)
    if client is None:
        client = ProxyClient(timeout=limit, max_retries=1, retry_delay=1)
        _llm_short[limit] = client
    return client
def _k0602_scalar(value: Any) -> bool:
    """A plain string or number (booleans excluded)."""
    return not isinstance(value, bool) and isinstance(value, (str, int, float))


def _fact_block(node: Any) -> dict[str, Any] | None:
    if not isinstance(node, dict):
        return None
    flats = ({k: v for k, v in inner.items() if _k0602_scalar(v)} for inner in node.values() if isinstance(inner, dict) and len(inner) >= 2)
    blocks = [flat for flat in flats if len(flat) >= 2]
    return max(blocks, key=len) if blocks else None


def _soft(fallback: Any) -> Any:

    def wrap(method: Any) -> Any:

        def guarded(self: Any, *args: Any, **kwargs: Any) -> Any:
            try:
                return method(self, *args, **kwargs)
            except Exception as exc:
                detail = f'{type(exc).__name__}: {exc}'
                self.trace.append({'kind': 'soft_crash', 'where': method.__name__, 'error': detail[:300]})
                if not callable(fallback):
                    return fallback
                return fallback()
        return guarded
    return wrap


class _Stamped(list):

    def __init__(self, clock: Any):
        list.__init__(self)
        self.clock = clock

    def append(self, entry: dict[str, Any]) -> None:
        stamp = round(self.clock(), 1)
        entry.setdefault('at', stamp)
        list.append(self, entry)


def _filler(spec: dict[str, Any]) -> Any:
    choices = spec.get('enum')
    if isinstance(choices, list) and choices:
        return choices[0]
    given = next((w for w in ('const', 'default') if w in spec), None)
    if given is not None:
        return spec[given]
    kinds = set(_kinds(spec))
    if kinds & {'integer', 'number'}:
        floor = spec.get('minimum')
        return floor if isinstance(floor, (int, float)) else 1
    if 'boolean' in kinds:
        return False
    if 'string' not in kinds:
        return None
    return 'question'[:spec.get('maxLength') or 8]


def _strings(node: Any) -> list[str]:
    if isinstance(node, str):
        return [node]
    if isinstance(node, dict):
        node = list(node.values())
    elif not isinstance(node, list):
        return []
    found: list[str] = []
    for child in node:
        found.extend(_strings(child))
    return found


def _says(node: Any, text: str) -> bool:
    if isinstance(node, dict):
        children = node.values()
    elif isinstance(node, list):
        children = node
    else:
        return node == text
    return any((_says(child, text) for child in children))


def _own_roots(item: Any) -> set[str]:
    pool = _roots(item.shelf or '') | _roots(item.name)
    return set(filter(lambda root: len(root) >= 4, pool))


class Item:

    def __init__(self, name: str, shelf: str, qty: int, musts: list[str]):
        self.name, self.shelf, self.qty, self.musts = name, shelf, qty, musts
        self.told, self.dropped, self.free = [], [], []


_K0602_LONG_WORDS = 4


def _k0602_long_stems(text: str) -> set[str]:
    return {w for w in _stem(text) if len(w) >= _K0602_LONG_WORDS}


def _k0602_usable(brief: dict[str, Any]) -> bool:
    """A brief that lists items and names a checkout tool."""
    roles = brief.get('roles')
    return bool(_items(brief.get('items'))) and isinstance(roles, dict) and bool(roles.get('buy'))


def _k0602_clash(a: str, b: str) -> bool:
    """Two musts on the same property that ask for different values."""
    left, _, left_value = a.partition(':')
    right, _, right_value = b.partition(':')
    return _words(left) == _words(right) and _words(left_value) != _words(right_value)


class Cairn:

    def __init__(self, problem: dict[str, Any]):
        self._k0602_take_view(problem['environment'])
        self.started = time.monotonic()
        self._k0602_zero_scalars()
        self._k0602_empty_holders()
        self.trace: list[dict[str, Any]] = _Stamped(self.clock)

    def _k0602_take_view(self, environment: dict[str, Any]) -> None:
        view = environment['policy_view']
        self.binding = dict(environment['binding'])
        self.view = view
        self.request = str(view.get('query') or '')
        self.tools = []
        for entry in view.get('tools') or []:
            spec = entry.get('function') if isinstance(entry, dict) else None
            if isinstance(spec, dict) and isinstance(spec.get('name'), str):
                self.tools.append(entry)
        self.schemas = {}
        for entry in self.tools:
            shape = entry['function'].get('parameters')
            self.schemas[entry['function']['name']] = shape if isinstance(shape, dict) else {'type': 'object', 'properties': {}}
        raw = view.get('max_steps')
        steps = _count(raw)
        if steps is None and isinstance(raw, float):
            steps = int(raw)
        self.max_steps = 30 if not steps or steps <= 0 else steps
        self.finished = bool(view.get('finished'))

    def _k0602_zero_scalars(self) -> None:
        self.step = self.waited = self.misses = self.act_tokens = self.calls = self.loop_calls = 0
        self.msg_limit = self.msg_used = self.reserve = self.gate_msgs = self.version = self.held = 0
        self.nocall_fixes = self.search_streak = self.stall_reads = self.refuse_blocks = self.buys = self.refusals = 0
        self.trails = self.trail_blocks = self.compare_ok = self.compare_bad = self.pages_read = self.list_asks = 0
        self.line_holds = self.fit_holds = self.fam_holds = self.kin_runs = self.cheap_holds = 0
        self.link_searches = self.hunts = self.env_count = self.hear_reads = 0
        self.cost = self.env_spent = self.env_at = 0.0
        self.cart_at = self.cart_seen_at = self.refused_at = self.flip_turn = -1
        self.broke = self.no_credit = self.asked = self.cart_touched = self.note_named = self.audited = False
        self.note_sold = self.recounted = self.walk_open = self.second_done = self.nocall_swap = self.pushed = False
        self.late_held = self.late_led = self.completed = self.anchor_done = self.wider_held = self.late_asked = False
        self.fam_nudged = self.missed_tried = self.refuse_trailed = self.codes_dead = self.fit_hunted = False
        self.listing = True
        self.budget = self.cart_view = self.better_seen = self.confirmed = self.trail_room = self.id_key = None
        self.fit_cached = self.price_key = self.stock_key = self.fam_bound = None
        self.cart_said = self.record_last = self.last_ok = self.hunt_mark = ''
        self.env_gap = ENV_GAP

    def _k0602_empty_holders(self) -> None:
        self.brief, self.roles, self.rows, self.full, self.cart_lines, self.offer_seen = {}, {}, {}, {}, {}, {}
        self.gone, self.flip_out, self.lead_items, self.verdicts, self.lane_misses, self.adopted = {}, {}, {}, {}, {}, {}
        self.facts_from, self.views, self.owners_seen, self.ref_values, self.tool_keys, self.view_keys = {}, {}, {}, {}, {}, {}
        self.read_cache, self.shapes, self.lanes, self.lane_found, self.lane_spent, self.lane_used = {}, {}, {}, {}, {}, {}
        self.apart, self.link_marks, self.off_pages, self.silent_tries, self.off_kinds, self.link_seen = {}, {}, {}, {}, {}, {}
        self.kept_links, self.point_marks, self.prev_of, self.read_calls, self.read_args, self.hunt_stem = {}, {}, {}, {}, {}, {}
        self.bare_pages, self.cover_next, self.cover_counts, self.page_args, self.page_queries = {}, {}, {}, {}, {}
        self.items, self.process, self.done_log, self.done_steps, self.qa, self.seen_order = [], [], [], [], [], []
        self.notes, self.leads, self.built, self.queued, self.recent, self.chat = [], [], [], [], [], []
        self.refs, self.paged_obs, self.plan_order, self.follow_up, self.bound, self.searched = [], [], [], [], [], []
        self.code_tries = []
        self.gate_ok, self.heard, self.checked, self.unavailable, self.sold_lines = set(), set(), set(), set(), set()
        self.id_args, self.walk_pages, self.closed_named, self.fit_rejected, self.cover_fitted = set(), set(), set(), set(), set()
        self.dropped, self.link_tried, self.capped, self.factless, self.thin = set(), set(), set(), set(), set()
        self.opened, self.cheaper_marks, self.one_product, self.fam_tried, self.override_held = set(), set(), set(), set(), set()
        self.cheap_marks, self.value_rows, self.row_keys, self.hunt_no_noun, self.cover_done = set(), set(), set(), set(), set()

    def left(self) -> int:
        remaining = self.max_steps - self.step
        return remaining

    def clock(self) -> float:
        now = time.monotonic()
        return now - self.started

    def model_room(self) -> float:
        spare = TASK_SECONDS - TIME_MARGIN
        return spare - self.clock()

    def rushed(self) -> bool:
        pace = 1.0
        if self.env_count:
            pace = self.env_spent / self.env_count
        return 2 * max(pace, 1.0) >= self.model_room()

    def msgs_free(self) -> int:
        owed = self.reserve - self.gate_msgs
        if owed < 0:
            owed = 0
        return self.msg_limit - self.msg_used - owed

    def cart_mark(self) -> str:
        lines = list(self.cart_lines.items())
        lines.sort()
        return _dump(lines)

    def row_ids(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        jobs = ('open', 'offer', 'compare', 'cart')
        if all(self.roles.get(job) != name for job in jobs) or not self.rows:
            return args
        title = self.title_key()
        if not title:
            return args
        props = (self.schemas.get(name) or {}).get('properties') or {}
        swapped: dict[str, Any] = {}
        for key, value in args.items():
            if isinstance(value, list):
                swapped[key] = [self._k0602_row_id(part, key, title, props) for part in value]
            else:
                swapped[key] = self._k0602_row_id(value, key, title, props)
        return swapped

    def _k0602_row_id(self, value: Any, key: str, title: str, props: dict[str, Any]) -> Any:
        """Swap a short digit-bearing reference for the one row id whose title holds it as a whole word."""
        if not isinstance(value, str):
            return value
        core = value.strip()
        if len(core) < 3 or len(core) > 30 or core in self.rows:
            return value
        if 'enum' in (props.get(key) or {}) or not re.search('\\d', value):
            return value
        needle = re.compile('(?<![a-z0-9])' + re.escape(core.lower()) + '(?![a-z0-9])')
        match = None
        for ident, row in self.rows.items():
            if not needle.search(str(row.get(title) or '').lower()):
                continue
            if match is not None:
                return value
            match = ident
        if match is None:
            return value
        self.trace.append({'kind': 'row_id', 'sent': value, 'id': match})
        return match

    def page_tools(self) -> set[str]:
        page = self.roles.get('offer') or self.roles.get('open')
        return set(filter(None, (page, self.roles.get('compare'))))

    def facts_tool(self) -> str | None:
        for tool, ok in self.facts_from.items():
            if not ok or not self.single_target(tool):
                continue
            if tool:
                return tool
            break
        opener = self.roles.get('open')
        if self.facts_from.get(opener or '') is False or not self.single_target(opener):
            return None
        return opener

    def compare_facts(self) -> bool | None:
        tool = self.roles.get('compare') or ''
        return self.facts_from.get(tool)

    def compare_bare(self) -> bool:
        seen = self.compare_facts()
        if seen is not None:
            return seen is False
        if self.facts_from.get(self.facts_tool() or '') is True:
            return True
        return bool(self.roles.get('offer'))

    def gate_due(self, stage: str) -> bool:
        if not any(p['when'] == stage for p in self.process):
            return False
        return (stage, f'{self.cart_mark()}#{self.version}') not in self.gate_ok

    def tail(self) -> int:
        talks = any(p['when'] == 'order' and p['messages'] > 0 for p in self.process)
        if not talks or self.msg_used >= self.msg_limit:
            return 1
        return 2 if self.gate_due('order') else 1

    def judges(self, limit: float=SPEND_SOFT) -> list[str]:
        if self.cost > SPEND_HARD:
            return []
        heavy_fits = self.cost <= limit and self.cost + HEAVY_ROOM <= SPEND_HARD
        return [HEAVY, LIGHT] if heavy_fits else [LIGHT]

    def think(self, messages: list[dict[str, Any]], models: list[str], max_tokens: int, tools: list[dict[str, Any]] | None=None) -> dict[str, Any] | None:
        for model in models:
            if self.calls >= ALL_CALLS:
                return None
            if self.model_room() < CALL_FLOOR:
                self.trace.append({'kind': 'late_call_skipped', 'at': round(self.clock(), 1)})
                return None
            self.calls += 1
            reply, status = self._k0602_attempts(model, messages, max_tokens, tools)
            if reply is not None:
                return reply
            if status == 402:
                self.no_credit = True
                return None
        return None

    def _k0602_attempts(self, model: str, messages: list[dict[str, Any]], max_tokens: int, tools: list[dict[str, Any]] | None) -> tuple[dict[str, Any] | None, Any]:
        """Call one model, sleeping between retryable failures; returns (reply or None, last status)."""
        tries = 0
        while True:
            reply, status = self.call_model(model, messages, max_tokens, tools)
            if reply is not None:
                return reply, status
            pause = self._k0602_backoff(status, tries)
            if pause is None:
                return None, status
            self.waited += WAITS[tries]
            tries += 1
            time.sleep(pause)

    def _k0602_backoff(self, status: Any, tries: int) -> float | None:
        if status is not None and status not in (402, 408, 425, 429) and not (isinstance(status, int) and status >= 500):
            return None
        allowed = 1 if status in (None, 408) else len(WAITS)
        if tries >= allowed:
            return None
        base = WAITS[tries]
        if self.waited + base > WAIT_TOTAL or self.model_room() - base * 1.2 < CALL_FLOOR:
            return None
        return base * (0.8 + 0.4 * random.random())

    @staticmethod
    def _k0602_cached(model: str, messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Anthropic models get cache marks on the first and the last message (copies; the caller's list is untouched)."""
        if len(messages) < 2 or not model.startswith('anthropic/'):
            return messages
        sent = list(map(dict, messages))
        for index in (0, len(sent) - 1):
            text = sent[index].get('content')
            if text and isinstance(text, str):
                sent[index]['content'] = [{'type': 'text', 'text': text, 'cache_control': {'type': 'ephemeral'}}]
        return sent

    def _k0602_reply(self, model: str, data: dict[str, Any], messages: list[dict[str, Any]], tools: Any) -> tuple[dict[str, Any] | None, Any]:
        usage = data.get('usage') or {}
        spent = usage.get('cost')
        if isinstance(spent, (int, float)):
            self.cost += float(spent)
        if tools:
            self.act_tokens = _count(usage.get('prompt_tokens')) or len(_dump(messages)) // 3
        message = data['choices'][0].get('message') or {}
        if not (message.get('content') or message.get('tool_calls')):
            self.trace.append({'kind': 'llm_fail', 'model': model, 'status': 0})
            return (None, 0)
        return (message, 200)

    def call_model(self, model: str, messages: list[dict[str, Any]], max_tokens: int, tools: list[dict[str, Any]] | None) -> tuple[dict[str, Any] | None, Any]:
        floor = CALL_TOKENS_ACT if tools else CALL_TOKENS
        body: dict[str, Any] = {'model': model, 'messages': self._k0602_cached(model, messages), 'max_tokens': max(max_tokens, floor), 'temperature': 0}
        if tools:
            body.update(tools=tools, tool_choice='auto')
        result = _llm_within(self.model_room()).post_verbose('/inference/chat/completions', body)
        data = result.data
        if isinstance(data, dict) and data.get('choices'):
            return self._k0602_reply(model, data, messages, tools)
        problem = data.get('error') if isinstance(data, dict) else None
        if isinstance(problem, dict):
            status, said = _count(problem.get('code')), problem.get('message')
        else:
            error = result.error or {}
            status, said = error.get('status'), error.get('body')
        self.trace.append({'kind': 'llm_fail', 'model': model, 'status': status, 'body': str(said or '')[:200]})
        return (None, status)

    def ask_json(self, prompt: str, models: list[str], max_tokens: int=1800) -> dict[str, Any] | None:
        for model in models:
            reply = self.think([{'role': 'user', 'content': prompt}], [model], max_tokens) or {}
            parsed = _json_obj(reply.get('content'))
            if parsed is not None:
                return parsed
            if self.broke or self.no_credit or self.calls >= ALL_CALLS:
                break
        return None

    def _k0602_space_calls(self) -> None:
        wait = self.env_at + self.env_gap - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        self.env_at = time.monotonic()

    def act(self, name: str, args: dict[str, Any]) -> dict[str, Any] | None:
        payload = {**self.binding, 'step': self.step + 1, 'action': {'name': name, 'args': args}}
        self._k0602_space_calls()
        attempts = 4
        while attempts:
            attempts -= 1
            began = time.monotonic()
            result = _env.post_verbose('/environment/call', payload)
            self.env_spent += time.monotonic() - began
            self.env_count += 1
            if isinstance(result.data, dict):
                return self._k0602_landed(name, args, result.data)
            if not self._k0602_env_retry(result.error or {}, payload):
                return None
        return None

    def _k0602_env_retry(self, error: dict[str, Any], payload: dict[str, Any]) -> bool:
        """Log a failed env call; True when the same action should be sent again (maybe at a fixed step)."""
        status = error.get('status')
        body = str(error.get('body') or '')
        self.trace.append({'kind': 'env_fail', 'status': status, 'body': body[:200]})
        if status in (400, 401, 402, 403, 404, 422):
            if status == 402:
                self.broke = True
            return False
        if status != 409:
            return True
        low = body.lower()
        if any(word in low for word in ('finish', 'quarantin', 'finaliz')):
            self.finished = True
            return False
        expected = re.search('expected (\\d+)', body)
        if expected:
            self.step = int(expected.group(1)) - 1
        elif 'reuse' in low or 'different action' in low:
            self.step += 1
        else:
            return False
        payload['step'] = self.step + 1
        return True

    @staticmethod
    def _k0602_errored(seen: Any) -> bool:
        return bool(isinstance(seen, dict) and seen.get('error'))

    def _k0602_landed(self, name: str, args: dict[str, Any], data: dict[str, Any]) -> dict[str, Any]:
        got = data.get('step')
        self.step = got if isinstance(got, int) else self.step + 1
        if data.get('finished'):
            self.finished = True
        if name != self.roles.get('ask'):
            data['observation'] = self.unspelled(name, data.get('observation'))
        seen = data.get('observation')
        if not _failed(seen) and not self._k0602_errored(seen):
            self.last_ok = name
        self.note_read(name, args, seen)
        if name == self.facts_tool() and isinstance(seen, dict) and not _failed(seen) and self.ident(seen) and not _fact_block(seen):
            self.factless.add((name, self.ident(seen)))
        if name in self.page_tools() and not self._k0602_errored(seen) and not _failed(seen):
            self._k0602_mark_opened(name, args, _dump(seen))
        return data

    def _k0602_mark_opened(self, name: str, args: dict[str, Any], shown: str) -> None:
        for value in args.values():
            if isinstance(value, list):
                named = [v.strip() for v in value if isinstance(v, str) and v.strip() in shown]
            else:
                named = [value.strip()] if isinstance(value, str) else []
            self.opened.update(named)
            for ident in named:
                self.views.setdefault(ident, set()).add(name)

    def _k0602_gather(self, record: Any, known: set[str]) -> Any:
        if not isinstance(record, dict) or _fact_block(record) or not self.ident(record, True):
            return record
        loose: dict[str, Any] = {}
        kept: dict[str, Any] = {}
        for key, value in record.items():
            if key not in known and _k0602_scalar(value):
                loose[key] = value
            else:
                kept[key] = value
        if len(loose) < RECORD_FIELDS:
            return record
        kept['attributes'] = loose
        return kept

    def unspelled(self, name: str, observation: Any) -> Any:
        page_like = name in {self.roles.get(job) for job in ('open', 'offer', 'compare')}
        result = _fold_twins(_restore(observation, page=page_like or name != self.roles.get('search')))
        if not page_like:
            return result
        for ident, row in self.rows.items():
            if ident not in self.opened:
                self.row_keys.update(row)
        known = self.row_keys
        if not known or not isinstance(result, dict):
            return result
        if self.ident(result):
            return self._k0602_gather(result, known)
        reshaped: dict[str, Any] = {}
        for key, value in result.items():
            reshaped[key] = [self._k0602_gather(r, known) for r in value] if isinstance(value, list) else value
        return reshaped

    def _k0602_brief_prompt(self) -> str:
        specs = (tool['function'] for tool in self.tools)
        catalogue = '\n'.join(f"- {spec['name']}: {spec.get('description', '')} | parameters: {_dump(spec.get('parameters') or {})}" for spec in specs)
        text = f'{BRIEF}\nTOOLS:\n{catalogue}\n\nREQUEST:\n{self.request}'
        if self.view.get('opening') is None:
            return text
        return text + '\n\nOPENING NOTE FROM THE STORE:\n' + _dump(_clip(self.view.get('opening'), 1500))

    def _k0602_first_brief(self, prompt: str) -> dict[str, Any]:
        brief = self.ask_json(prompt, [LIGHT], 4000) or {}
        if self.no_credit:
            return brief
        if not _k0602_usable(brief):
            return self.ask_json(prompt, [HEAVY, LIGHT], 2500) or brief
        if self.shared_shelf(brief):
            second = self.ask_json(prompt, [HEAVY], 2500) or {}
            brief = second if _k0602_usable(second) else brief
        return brief

    def _k0602_retry_empty(self, prompt: str, brief: dict[str, Any]) -> dict[str, Any]:
        while not brief:
            if self.no_credit or self.calls >= ALL_CALLS or self.clock() >= BRIEF_BY:
                break
            time.sleep(BRIEF_GAP)
            brief = self.ask_json(prompt, [LIGHT, HEAVY], 2500) or {}
        return brief

    def _k0602_keep_conditions(self, prompt: str, brief: dict[str, Any]) -> dict[str, Any]:
        """A request with an 'unless/only if' clause whose brief lost every condition word gets one heavy reread."""
        if not brief or self.no_credit or not IF_SAID.search(self.request):
            return brief
        if IF_KEPT.search(_dump(brief.get('items'))):
            return brief
        again = self.ask_json(prompt, [HEAVY], 2500) or {}
        if not (_k0602_usable(again) and IF_KEPT.search(_dump(again.get('items')))):
            return brief
        self.trace.append({'kind': 'reread_if'})
        return again

    def _k0602_take_roles(self, brief: dict[str, Any]) -> None:
        named = brief.get('roles')
        pairs = named.items() if isinstance(named, dict) else ()
        self.roles = {job: tool for job, tool in pairs if isinstance(tool, str) and tool in self.schemas}
        brief.update({key: {} for key in ('buy_args', 'refuse_args') if not isinstance(brief.get(key), dict)})

    def _k0602_split_modes(self, brief: dict[str, Any]) -> None:
        buy = self.roles.get('buy')
        if not buy or buy != self.roles.get('refuse'):
            return
        on, off = brief['buy_args'], brief['refuse_args']
        if on and off and on != off:
            return
        question = (f'A single store tool, {buy}, can either complete the purchase or close the visit with nothing bought; its arguments decide which. The schema of that tool: '
                    + _dump(self.schemas.get(buy))
                    + '\nAnswer with exactly one JSON object and no other text: {"buy_args": the fixed arguments that make it complete the purchase, "refuse_args": the fixed arguments that make it close with nothing bought} (list only the arguments that pick the mode).')
        answer = self.ask_json(question, [LIGHT, HEAVY], 1500) or {}
        on, off = answer.get('buy_args'), answer.get('refuse_args')
        if isinstance(on, dict) and isinstance(off, dict) and on != off:
            brief['buy_args'], brief['refuse_args'] = on, off

    def _k0602_item_of(self, entry: dict[str, Any]) -> Item:
        amount = _count(entry.get('quantity'))
        listed = [str(m) for m in _items(entry.get('musts')) if m]
        plain = [_said_negation(m, self.request) for m in listed]
        if plain != listed:
            self.trace.append({'kind': 'unsaid_not', 'was': [m for m in listed if m not in plain], 'now': [m for m in plain if m not in listed]})
            listed = plain
        return Item(str(entry.get('name') or 'the product'), str(entry.get('shelf') or ''), amount if amount and amount > 0 else 1, listed)

    def _k0602_merge_items(self) -> dict[int, int]:
        merged: list[Item] = []
        became: dict[int, int] = {}
        for old, item in enumerate(self.items, 1):
            twin = None
            if item.shelf.strip():
                shelf = _words(item.shelf)
                for kept in merged:
                    if kept.qty != item.qty or _words(kept.shelf) != shelf:
                        continue
                    if any(_k0602_clash(a, b) for a in kept.musts for b in item.musts):
                        continue
                    twin = kept
                    break
            if twin is None:
                merged.append(item)
                became[old] = len(merged)
                continue
            became[old] = merged.index(twin) + 1
            twin.musts += [m for m in item.musts if m not in twin.musts]
            self.trace.append({'kind': 'items_merged', 'into': twin.name, 'dropped': item.name})
        self.items = merged or [Item('the requested product', '', 1, [])]
        return became

    def _k0602_bind_fits(self, brief: dict[str, Any], became: dict[int, int]) -> None:
        size = len(self.items)
        for pair in filter(lambda p: isinstance(p, dict), _items(brief.get('fits'))):
            part = became.get(_count(pair.get('item')) or 0)
            main = became.get(_count(pair.get('with')) or 0)
            if not (part and main) or part == main:
                continue
            if 1 <= part <= size and 1 <= main <= size and (part, main) not in self.bound:
                self.bound.append((part, main))

    def _k0602_note_lookups(self, brief: dict[str, Any]) -> None:
        for lookup in _items(brief.get('lookups')):
            text = str(lookup).strip()
            everything = [(n, m) for n, item in enumerate(self.items, 1) for m in item.musts]
            if all(m != text for _, m in everything):
                head = _words(text.split(':')[0])
                text = next((m for _, m in everything if _words(m.split(':')[0]) == head), text)
            number = next((n for n, m in everything if m == text), 1)
            if text and (number, text) not in self.refs:
                self.refs.append((number, text))

    def _k0602_limits(self, brief: dict[str, Any]) -> None:
        budget = brief.get('budget')
        if isinstance(budget, str) and re.fullmatch('\\s*\\d+(\\.\\d+)?\\s*', budget):
            budget = float(budget)
        if not isinstance(budget, bool) and isinstance(budget, (int, float)) and budget > 0:
            self.budget = budget
        limit = _count(brief.get('messages'))
        if limit is None or limit < 0:
            if self.roles.get('ask'):
                self.msg_limit = 3
        else:
            self.msg_limit = limit
        steps = _count(brief.get('steps'))
        if steps is not None and 10 <= steps < self.max_steps:
            self.max_steps = steps

    def _k0602_take_process(self, brief: dict[str, Any]) -> None:
        stages = ('choose', 'order', 'end')
        for entry in filter(lambda e: isinstance(e, dict), _items(brief.get('process'))):
            step = str(entry.get('step') or '').strip()
            if not step:
                continue
            when = str(entry.get('when') or '').strip().lower()
            self.process.append({'step': str(entry['step']).strip(), 'when': when if when in stages else 'order', 'messages': max(0, _count(entry.get('messages')) or 0)})
        if not self.roles.get('ask'):
            return
        talk = [p['messages'] for p in self.process if p['messages'] and p['when'] in ('order', 'end')]
        self.reserve = min(max(talk), self.msg_limit) if talk else 0

    def read_request(self) -> None:
        prompt = self._k0602_brief_prompt()
        brief = self._k0602_first_brief(prompt)
        brief = self._k0602_retry_empty(prompt, brief)
        brief = self._k0602_keep_conditions(prompt, brief)
        if brief:
            self.waited = 0
        self.brief = brief
        self._k0602_take_roles(brief)
        self._k0602_split_modes(brief)
        self.items.extend(self._k0602_item_of(entry) for entry in _items(brief.get('items')) if isinstance(entry, dict))
        became = self._k0602_merge_items()
        self.code_bind()
        self._k0602_bind_fits(brief, became)
        self._k0602_note_lookups(brief)
        self.unmix()
        self._k0602_limits(brief)
        self._k0602_take_process(brief)

    @staticmethod
    def shared_shelf(brief: dict[str, Any]) -> bool:
        seen: set[str] = set()
        for entry in _items(brief.get('items')):
            if not isinstance(entry, dict):
                continue
            shelf = _words(str(entry.get('shelf') or ''))
            if shelf and shelf in seen:
                return True
            if shelf:
                seen.add(shelf)
        return False

    def _k0602_unmix_one(self, number: int, item: Item) -> None:
        pointers = [need for n, need in self.refs if n == number and need in item.musts]
        if not pointers:
            return
        rest = [m for m in item.musts if m not in pointers]
        if not rest:
            return
        sections = ['', 'REQUEST:', self.request, '', f'PRODUCT: {item.name}', 'REQUIREMENTS POINTING AT ANOTHER LISTING:', *pointers, 'OTHER REQUIREMENTS:', *rest]
        reply = self.ask_json(UNMIX + '\n' + '\n'.join(sections), [HEAVY, LIGHT], 1500) or {}
        listed = [str(x).strip() for x in _items(reply.get('describe_other'))]
        moved = [m for m in rest if m in listed]
        if not moved:
            return
        anchor = pointers[0]
        joined = f"{anchor} (that listing: {'; '.join(moved)})"
        item.musts = [joined if m == anchor else m for m in item.musts if m not in moved]
        self.refs = [(n, joined if n == number and need == anchor else need) for n, need in self.refs]
        self.trace.append({'kind': 'unmix', 'item': number, 'moved': moved})

    def unmix(self) -> None:
        for number, item in enumerate(self.items, 1):
            self._k0602_unmix_one(number, item)

    _K0602_POINTING = re.compile('\\b(?:listing|page|shown|other than|unlike|same as)\\b', re.I)

    def _k0602_store_blocks(self, item: Item) -> list[dict[str, Any]]:
        """Attribute blocks of the full records filed under this item's category (every record when none is known)."""
        cat_key = self.category_key()
        picked = (record for record in self.full.values() if not cat_key or self.owns(item, str(record.get(cat_key) or '')))
        return [block for block in (_fact_block(record) or {} for record in picked) if block]

    def described(self, number: int, need: str) -> bool:
        pointed = [m for _, m in self.refs] + [str(x) for x in _items(self.brief.get('lookups'))]
        if need in pointed:
            return False
        prop, _, value = need.partition(':')
        if len(re.findall('[a-z0-9]+', value.lower())) < 4 or not prop.strip():
            return False
        if self._K0602_POINTING.search(value):
            return False
        item = self.items[number - 1]
        value_stems = _stem(value)
        if any(_k0602_long_stems(other.name) & value_stems for other in self.items if other is not item):
            return False
        blocks = self._k0602_store_blocks(item)
        keys = {_words(k) for block in blocks for k in block}
        stated = {_content(p) for block in blocks for v in block.values() for p in _pieces(v)}
        wanted = _content(value)
        if any(words and words <= wanted for words in stated):
            return False
        if len(blocks) < 3:
            return False
        prop_stems = _stem(prop)
        return all(not (_stem(k) & prop_stems) for k in keys)

    def _k0602_need_text(self, need: str) -> str:
        if need not in self.ref_values:
            return need
        found = self.ref_values[need]
        prop, _, rest = need.partition(':')
        close = "; so this item's {} can't equal {})".format(prop.strip(), found) if re.match(UNLIKE_WORDS, rest, re.I) else ')'
        return f'{need} (the page it refers to shows: {found}' + close

    def _k0602_item_line(self, number: int, item: Item, many: bool) -> str:
        live = [m for m in item.musts + item.told if m not in item.dropped]
        said = [m for m in live if self.described(number, m)]
        firm = [self._k0602_need_text(m) for m in live if m not in said]
        label = f' (store label: {item.shelf})' if item.shelf else ''
        line = (f'item {number}: ' if many else 'item: ') + f'{item.name}{label}, quantity {item.qty}; requirements: ' + ('; '.join(firm) or "nothing past the product's kind")
        if said:
            line += "; worded the way the shopper talks, matching no attribute any listing holds (no effect): " + '; '.join(said)
        return line

    def _k0602_term_lines(self) -> list[str]:
        brief = self.brief
        lines: list[str] = []
        if self.budget is not None:
            per = 'for each item' if brief.get('budget_scope') == 'each' else 'in total'
            lines.append(f"budget: ceiling {self.budget} {brief.get('budget_unit') or ''} {per}".replace('  ', ' '))
        pick = brief.get('pick')
        if pick == 'cheapest':
            lines.append('pick: the fitting listing that has the lowest price')
        elif pick in ('most', 'least'):
            lines.append(f"pick: the {pick} {brief.get('pick_measure') or ''} of all fitting options".replace('  ', ' '))
        else:
            lines.append('pick: any listing that meets all needs')
        if brief.get('in_stock_only', True) is not False:
            lines.append('only in stock')
        lines += [f'wish (only breaks ties): {wish}' for wish in _items(brief.get('wishes'))]
        lines += [f'rule the request sets: {rule}' for rule in _items(brief.get('rules'))]
        if brief.get('quiet_decline') is True:
            lines.append('no fit at all: close silently, naming or proposing no product')
        return lines

    _K0602_MOMENTS = {'choose': 'before the pick', 'order': 'at checkout (Cairn does it while you check out)', 'end': 'when ending with no purchase (Cairn does it at once)'}

    def _k0602_source_line(self) -> str:
        facts = self.facts_tool()
        if not facts or not (self.facts_from.get(facts) is True or self.roles.get('offer')):
            return ''
        pages = self.page_tools()
        bare = sorted(t for t in pages | {self.roles.get('offer') or ''} if t and self.facts_from.get(t) is False)
        others = sorted(t for t in pages if t != facts)
        text = f'listing attributes: shown by {facts}'
        if bare:
            text += f"; {', '.join(bare)} give none"
        if others:
            text += f"; {' or '.join(others)} opens the page of a listing (the one page chains or page checks are about)"
        return text

    def ledger(self) -> str:
        many = len(self.items) > 1
        parts = [self._k0602_item_line(n, item, many) for n, item in enumerate(self.items, 1)]
        parts += self._k0602_term_lines()
        parts += [f"step asked by the request, {self._K0602_MOMENTS[entry['when']]}: {entry['step']}" for entry in self.process]
        source = self._k0602_source_line()
        if source:
            parts.append(source)
        return '\n'.join(f'- {p}' for p in parts)

    def _k0602_pace_note(self, left: int) -> str:
        if left <= self.tail() + 1:
            return ' LAST STEPS: check out now if the cart has a line for every item; end with no purchase only if your searching showed that some item has no fitting listing (being short of steps never shows it at all).'
        if left <= 6 or (self.buys == 0 and left <= len(self.items) + 5):
            return ' Hardly any steps remain: load your picks into the cart and buy now.'
        if self.buys == 0 and left <= 12:
            return ' Step budget shrinking: commit to your choices, put them in the cart and complete the order shortly.'
        if self.buys == 0 and not self.cart_touched and self.step >= self.max_steps // 2:
            return ' Half the steps are gone with an empty cart: cart a fitting listing for each item now (stock may still run out for any).'
        return ''

    def _k0602_clock_note(self, left: int) -> str:
        if self.clock() < WIND_DOWN or left <= self.tail() + 1:
            return ''
        return ' CLOCK NEARLY OUT: put the chosen lines in the cart and check out within the next two turns; an episode stopped by the clock gets no credit.'

    def _k0602_open_refs(self) -> str:
        live = {need for _, need in self.needs_now()}
        waiting = [need for _, need in self.refs if need in live and need not in self.ref_values]
        if not waiting or self.buys != 0:
            return ''
        return ("[resolve first: for each entry, open the listing it refers to, then every listing that page mentions, until the last page yields the value. To find a chain listing, search its shop's name with all values its description mentions (the shop's name alone gives a long list)] "
                + ' | '.join(waiting[:3]))

    def _k0602_leads_line(self) -> str:
        return '[review candidates] ' + ', '.join(self.leads) if self.leads else ''

    def _k0602_fit_line(self) -> str:
        return self.fit_plan() if self.bound and self.buys == 0 else ''

    def _k0602_coded_line(self) -> str:
        return self.family_plan() if self.buys == 0 else ''

    def _k0602_changes_line(self) -> str:
        return '[changes so far] ' + ' | '.join(self.notes[-4:]) if self.notes else ''

    def status(self) -> str:
        left = self.left()
        head = f'[Cairn] {self.step}/{self.max_steps} steps used, {left} remain.'
        blocks = [head + self._k0602_pace_note(left) + self._k0602_clock_note(left)]
        stages = (self._k0602_open_refs, self._k0602_leads_line, self.exact_note, self._k0602_fit_line, self._k0602_coded_line, self._k0602_changes_line)
        blocks += [piece for piece in (stage() for stage in stages) if piece]
        blocks.append('[ledger]\n' + self.ledger())
        return '\n'.join(blocks)

    def ident(self, node: Any, in_list: bool=False, depth: int=0) -> str | None:
        if not isinstance(node, dict) or len(node) < 3:
            return None
        key = self.id_key
        if key and _id_like(node.get(key), True):
            return node[key].strip()
        if not in_list and depth != 0 and all(not isinstance(v, dict) for v in node.values()):
            return None
        found = _learn_id([node])
        if not found:
            return None
        value = node[found].strip()
        return value if 'id' in str(found).lower() or value in self.rows else None

    def learn_rows(self, node: list[Any]) -> bool:
        rows = list(filter(lambda n: isinstance(n, dict) and len(n) >= 3, node))
        if not rows or 2 * len(rows) < len(node):
            return False
        key = self.id_key
        if key and not any(not _id_like(r.get(key), True) for r in rows):
            return True
        found = _learn_id(rows)
        if not found:
            return False
        self.id_key = found
        return True

    def _k0602_take_row(self, ident: str, node: dict[str, Any]) -> None:
        if ident not in self.rows:
            self.seen_order.append(ident)
            self.rows[ident] = {}
        old = self.rows[ident]
        pairs = list(node.items())
        if any(v is False and old.get(k) is True for k, v in pairs):
            self.unavailable.add(ident)
        elif any(v is True and old.get(k) is False for k, v in pairs):
            self.unavailable.discard(ident)
        old.update(node)
        if _fact_block(node):
            self.full[ident] = dict(old)
        elif ident in self.full:
            self.full[ident].update(node)

    def absorb(self, observation: Any) -> None:
        stack: list[tuple[Any, int, bool]] = [(observation, 0, False)]
        while stack:
            node, depth, in_list = stack.pop()
            if depth > 6:
                continue
            if isinstance(node, list):
                rows = self.learn_rows(node)
                stack.extend((child, depth + 1, rows) for child in reversed(node))
                continue
            if not isinstance(node, dict):
                continue
            ident = self.ident(node, in_list, depth)
            if ident:
                self._k0602_take_row(ident, node)
            else:
                stack.extend((child, depth + 1, False) for child in reversed(list(node.values())))

    def labels(self) -> set[str]:
        found: set[str] = set()
        pending = [(schema, 0) for schema in self.schemas.values()]
        while pending:
            schema, depth = pending.pop()
            if depth > 6 or not isinstance(schema, dict):
                continue
            found.update(o.strip().lower() for o in schema.get('enum') or [] if isinstance(o, str))
            pending.extend((v, depth + 1) for v in schema.values() if isinstance(v, dict))
        return found

    def category_key(self) -> str | None:
        values_by: dict[str, set[str]] = {}
        hits: dict[str, int] = {}
        for row in self.rows.values():
            for key, value in row.items():
                if not isinstance(value, str) or not 0 < len(value) <= 40 or re.search('\\d{3}', value):
                    continue
                values_by.setdefault(key, set()).add(value)
                hits[key] = hits.get(key, 0) + 1
        floor = 0.8 * max(1, len(self.rows))
        known = self.labels()

        def rank(key: str) -> tuple[float, int, int, float]:
            values = values_by[key]
            share = sum(v.strip().lower() in known for v in values) / len(values)
            return (-share, len(values), -hits[key], -(sum(map(len, values)) / len(values)))
        eligible = [k for k, vals in values_by.items() if hits[k] >= floor and len(vals) <= 40]
        return min(eligible, key=rank) if eligible else None

    def _k0602_item_label(self, label: str, wanted: list[tuple[str, str, set[str]]]) -> bool:
        """A store category belongs to the request when it names an item's shelf or name, shares a long stem, or has an owner."""
        spelled = _words(label)
        stems = _k0602_long_stems(label)
        if any(spelled in (shelf, name) or stems & long for shelf, name, long in wanted):
            return True
        return bool(self.owner_of(label))

    @staticmethod
    def _k0602_tally_block(keys: dict[str, dict[str, Any]], ident: str, block: dict[str, Any]) -> None:
        """Count one listing's attribute block into the category's key slots (first spelling of a key wins)."""
        firsts: dict[str, Any] = {}
        for key, value in block.items():
            firsts.setdefault(_words(key), value)
        firsts.pop('', None)
        for name, value in firsts.items():
            slot = keys.setdefault(name, {'n': 0, 'values': [], 'per': {}, 'plain': {}})
            slot['n'] += 1
            raw = str(value).strip()
            text = raw.lower()
            slot['per'][ident] = text
            slot['plain'][ident] = _FIRST_SPELLING.get(raw, text).strip().lower()
            if text not in slot['values']:
                slot['values'].append(text)

    def _k0602_key_groups(self, cat_key: str | None) -> dict[str, dict[str, Any]]:
        groups: dict[str, dict[str, Any]] = {}
        for ident in self.seen_order:
            record = self.full.get(ident)
            if not record:
                continue
            label = str(record.get(cat_key) or 'listings') if cat_key else 'listings'
            group = groups.setdefault(label, {'n': 0, 'keys': {}})
            group['n'] += 1
            self._k0602_tally_block(group['keys'], ident, _fact_block(record) or {})
        return groups

    @staticmethod
    def _k0602_noisy_key(values: list[str]) -> bool:
        """Keys whose values are long prose, slash lists, or all-different free text tell the model nothing."""
        mean = sum(map(len, values)) / len(values)
        slashed = len([v for v in values if ' / ' in v])
        if mean > 40 or slashed * 2 >= len(values):
            return True

        def echoes(v: str) -> bool:
            rest = ' '.join(o for o in values if o is not v)
            return bool(set(re.findall('[a-z]{3,}', v)) & set(re.findall('[a-z]{3,}', rest)))
        recur = sum(map(echoes, values))
        return len(values) >= 4 and len(set(values)) == len(values) and mean > 12 and recur * 2 < len(values)

    @staticmethod
    def _k0602_fold_twin(twin: dict[str, Any], slot: dict[str, Any]) -> None:
        per, plain, values = twin['per'], twin['plain'], twin['values']
        for ident, text in slot['per'].items():
            per.setdefault(ident, text)
            plain.setdefault(ident, slot['plain'][ident])
            values += [] if text in values else [text]
        twin['n'] = len(per)

    def _k0602_kept_keys(self, keys: dict[str, dict[str, Any]]) -> list[tuple[str, dict[str, Any]]]:
        """Useful keys of one category, twins folded into the first kept spelling, most-read first."""
        kept: list[tuple[str, dict[str, Any]]] = []
        for name, slot in sorted(keys.items(), key=lambda kv: (-kv[1]['n'], len(kv[0]))):
            values = list(slot['plain'].values())
            if not values or self._k0602_noisy_key(values):
                continue
            twin = next((spec for other, spec in kept if self.twins(other, spec, name, slot)), None)
            if twin is None:
                kept.append((name, slot))
            else:
                self._k0602_fold_twin(twin, slot)
        kept.sort(key=lambda kv: -kv[1]['n'])
        return kept

    def key_table(self) -> list[tuple[str, str, int, list[str]]]:
        groups = self._k0602_key_groups(self.category_key())
        wanted = [(_words(item.shelf or ''), _words(item.name), _k0602_long_stems(item.shelf or '') | _k0602_long_stems(item.name)) for item in self.items]
        chosen = {label: group for label, group in groups.items() if self._k0602_item_label(label, wanted)}
        ordered = sorted((chosen or groups).items(), key=lambda kv: kv[1]['n'], reverse=True)
        return [(label, name, slot['n'], [v[:40] for v in slot['values'][:4]]) for label, group in ordered for name, slot in self._k0602_kept_keys(group['keys'])[:TABLE_KEYS]]
    _K0603_BOUNDED = re.compile('\\b(?:not|no|other than|unlike|at most|at least|under|over|below|above|less|more|between|within|up to|or)\\b', re.I)
    _K0603_STOP = object()

    def not_stated(self, label: str, name: str, values: list[str]) -> str:
        number = self.owner_of(label)
        if not number:
            return ''
        shown = set(re.findall('[a-z0-9]{3,}', ' '.join(values).lower()))

        def other_property(must: str) -> bool:
            prop, _, value = must.partition(':')
            if self._K0603_BOUNDED.search(value):
                return False
            words = set(re.findall('[a-z0-9]{3,}', value.lower()))
            return bool(prop.strip()) and _words(prop) != name and bool(_stem(prop) & _stem(name)) and bool(words) and not words <= shown
        clash = next(filter(other_property, self.items[number - 1].musts), None)
        return '' if clash is None else f" [not the stated {clash.partition(':')[0].strip()}: another property]"

    @staticmethod
    def twins(name: str, spec: dict[str, Any], other: str, slot: dict[str, Any]) -> bool:
        a, b = set(name.split()), set(other.split())
        if not (a and b and a & b):
            return False

        def agree(x: str, y: str) -> bool:
            short, long = sorted((re.findall('[a-z0-9]+', x.lower()), re.findall('[a-z0-9]+', y.lower())), key=len)
            return x == y or (bool(short) and set(short) <= set(long) and len(long) <= 2 * len(short) + 2)
        mine, theirs = spec['plain'], slot['plain']
        both = [i for i in mine if i in theirs and mine[i].strip() and theirs[i].strip()]
        same = len([i for i in both if agree(mine[i], theirs[i])])
        nested = a <= b or b <= a
        if not nested:
            return len(both) >= 2 and same == len(both)
        shared = (set(spec['values']) & set(slot['values'])) - {''}
        return same * 2 > len(both) if both else bool(shared)

    def _k0603_wanted(self) -> list[tuple[str, str, set[str]]]:
        """Per requested item: its shelf words, its name words and its long stems."""
        return [(_words(item.shelf or ''), _words(item.name), {w for w in _stem(item.shelf or '') | _stem(item.name) if len(w) >= 4}) for item in self.items]

    def _k0603_item_label(self, label: str, wanted: list[tuple[str, str, set[str]]]) -> bool:
        spelled = _words(label)
        stems = {w for w in _stem(label) if len(w) >= 4}
        if any(spelled in (shelf, name) or stems & long for shelf, name, long in wanted):
            return True
        return bool(self.owner_of(label))

    def item_groups(self) -> list[list[str]]:
        cat_key = self.category_key()
        order = self.seen_order
        labels = [str(self.rows[ident].get(cat_key) or '') if cat_key else '' for ident in order]
        groups = {label: [i for i, own in zip(order, labels) if own == label] for label in dict.fromkeys(labels)}
        wanted = self._k0603_wanted()
        pool = [ids for label, ids in groups.items() if self._k0603_item_label(label, wanted)] or list(groups.values())
        ranked = sorted(pool, key=len, reverse=True)
        return ranked[:max(1, len(self.items))]

    def single_target(self, tool: str | None) -> str | None:
        if not tool:
            return None
        schema = self.schemas.get(tool) or {}
        texts = [k for k, v in (schema.get('properties') or {}).items() if isinstance(v, dict) and 'string' in _kinds(v) and ('enum' not in v)]
        need = schema.get('required') or []
        if not need:
            return texts[0] if len(texts) == 1 and texts[0] else None
        head = need[0]
        return head if head in texts and head and all((k == head for k in need)) else None

    @staticmethod
    def _k0603_number(value: Any) -> bool:
        return isinstance(value, (int, float)) and (not isinstance(value, bool))

    @staticmethod
    def _k0603_whole(value: Any) -> bool:
        return isinstance(value, int) and not isinstance(value, bool)

    def _k0603_props(self, tool: str) -> dict[str, Any]:
        return (self.schemas.get(tool) or {}).get('properties') or {}

    def _k0603_label(self, ident: str, cat_key: str) -> str:
        return str((self.rows.get(ident) or {}).get(cat_key) or '')

    def price_of(self, ident: str) -> float | None:
        if not self.price_key:
            return None
        value = (self.rows.get(ident) or {}).get(self.price_key)
        if isinstance(value, dict):
            value = next(filter(self._k0603_number, value.values()), None)
        elif isinstance(value, str):
            figure = re.fullmatch('\\s*[^\\d\\s]{0,3}\\s?(\\d[\\d,]*(?:\\.\\d+)?)\\s*[A-Za-z]{0,6}\\.?\\s*', value)
            return float(figure.group(1).replace(',', '')) if figure else None
        return float(value) if self._k0603_number(value) else None

    def buyable(self, ident: str) -> bool:
        if self.sold_out(ident):
            return False
        if not self.stock_key:
            return True
        value = (self.rows.get(ident) or {}).get(self.stock_key)
        if isinstance(value, str):
            return re.search(STOCK_OUT, value.strip(), re.I) is None
        if value is False:
            return False
        return not (self._k0603_number(value) and value <= 0)

    def _k0603_listed(self, rows: list[Any]) -> list[tuple[str, dict[str, Any]]]:
        out: list[tuple[str, dict[str, Any]]] = []
        for record in rows:
            if not isinstance(record, dict):
                continue
            ident = self.ident(record, True)
            if ident:
                out.append((ident, record))
        return out

    def records_in(self, observation: Any) -> list[tuple[str, dict[str, Any]]]:
        if isinstance(observation, list):
            return self._k0603_listed(observation)
        if not isinstance(observation, dict):
            return []
        own = self.ident(observation)
        if own:
            return [(own, observation)]
        found: list[tuple[str, dict[str, Any]]] = []
        for value in observation.values():
            if isinstance(value, list):
                found.extend(self._k0603_listed(value))
                continue
            if not isinstance(value, dict):
                continue
            inner = self.ident(value, False, 1)
            if inner:
                found.append((inner, value))
                continue
            for nested in value.values():
                if isinstance(nested, list):
                    found.extend(self._k0603_listed(nested))
        return found

    def note_view(self, name: str, observation: Any) -> None:
        found = self.records_in(observation)
        if not found:
            return
        bucket = self.tool_keys.setdefault(name, set())
        for ident, record in found:
            fresh = set(record)
            bucket.update(fresh)
            version, have = self.view_keys.get(ident, (-1, set()))
            kept = have if version == self.version else set()
            self.view_keys[ident] = (self.version, kept | fresh)

    def shown_already(self, name: str, ident: str) -> bool:
        keys = self.tool_keys.get(name)
        if not keys or ident in self.gone:
            return False
        version, have = self.view_keys.get(ident, (-1, set()))
        return version == self.version and keys <= have

    @staticmethod
    def _k0603_row_lists(observation: Any) -> list[str]:
        if not isinstance(observation, dict):
            return []
        return [k for k, v in observation.items() if isinstance(v, list) and len(v) >= 2 and all((isinstance(r, dict) for r in v))]

    @staticmethod
    def _k0603_key_in(key: Any, where: dict[str, Any]) -> str | None:
        if isinstance(key, str) and key in where:
            return key
        return None

    def read_shape(self, name: str, observation: Any) -> dict[str, Any] | None:
        if name in self.shapes:
            return self.shapes[name]
        lists = self._k0603_row_lists(observation)
        if not lists:
            return None
        self.shapes[name] = None
        sample = {k: (v[:3] if k in lists else v) for k, v in observation.items()}
        schema = self.schemas.get(name) or {}
        prompt = ''.join([SHAPE, '\n\nStore tool: ', name, ' | parameter schema: ', _dump(schema), '\n\nIts result (only the first rows):\n', _dump(_clip(sample, 120))[:4000]])
        got = self.ask_json(prompt, [LIGHT, HEAVY], 2500) or {}
        rows = got.get('rows')
        if rows not in lists or not rows:
            return None
        first = observation[rows][0]
        props = schema.get('properties') or {}
        shape: dict[str, Any] = {'rows': rows}
        for part, where in (('count', observation), ('next', observation), ('next_arg', props), ('price', first), ('stock', first)):
            shape[part] = self._k0603_key_in(got.get(part), where)
        if shape['count'] and not self._k0603_whole(observation[shape['count']]):
            shape['count'] = None
        self.shapes[name] = shape
        self.price_key, self.stock_key = (self.price_key or shape['price'], self.stock_key or shape['stock'])
        self.trace.append({'kind': 'shape', 'tool': name, 'shape': shape})
        return shape

    @staticmethod
    def _k0603_page_token(value: Any) -> bool:
        return value is None or (isinstance(value, (int, str)) and not isinstance(value, bool))

    def paging(self, name: str, observation: Any) -> tuple[int, int, str, Any] | None:
        shape = self.read_shape(name, observation)
        ready = bool(shape) and all((shape[part] for part in ('count', 'next', 'next_arg')))
        if not ready or not isinstance(observation, dict):
            return None
        rows = observation.get(shape['rows'])
        count = observation.get(shape['count'])
        value = observation.get(shape['next'])
        if not (isinstance(rows, list) and rows and self._k0603_whole(count) and self._k0603_page_token(value)):
            return None
        return (count, len(rows), shape['next_arg'], value)

    def price_sorted(self, observation: Any) -> bool:
        prices = [self.price_of(i) for i, _ in self.records_in(observation)]
        if len(prices) < 3 or None in prices:
            return False
        return all(map(float.__le__, prices, prices[1:]))

    @staticmethod
    def _k0603_later_page(given: Any) -> bool:
        if isinstance(given, bool) or not isinstance(given, int):
            return str(given or '').strip() != ''
        return given > 1 or given < 0

    def _k0603_one_page(self, name: str, args: dict[str, Any], param: str, value: Any) -> tuple[str, Any] | None:
        faults: list[str] = []
        call = _shape({**args, param: value}, self.schemas.get(name), 'args', faults)
        reply = None if faults else self.act(name, call)
        if reply is None or self.finished:
            return None
        self.pages_read += 1
        seen = reply.get('observation')
        self.observe(name, seen)
        self.paged_obs.append(seen)
        text = self.show(seen)
        self.read_cache[name + _dump(call)] = (self.version, self.step, text)
        label = f'{param}={_dump(value)}: {text}'
        after = self.paging(name, seen)
        return label, (after[3] if after else None)

    def _k0603_turn_pages(self, name: str, args: dict[str, Any], param: str, value: Any, pages: int) -> tuple[list[str], Any]:
        texts: list[str] = []
        while len(texts) < pages:
            page = self._k0603_one_page(name, args, param, value)
            if page is None:
                break
            text, value = page
            texts.append(text)
            if value is None:
                break
        return texts, value

    def _k0603_page_budget(self, pages: int) -> int:
        if pages > 2:
            if self.pages_read + 2 > AUTO_PAGES or self.left() - self.tail() - 2 < 12:
                return 0
            pages = 2
        if self.pages_read + pages > AUTO_PAGES or self.left() - self.tail() - pages < 12:
            return 0
        return pages

    def more_pages(self, name: str, args: dict[str, Any], observation: Any) -> str:
        self.paged_obs = []
        pick = self.brief.get('pick')
        if pick not in ('cheapest', 'most', 'least'):
            return ''
        plan = self.paging(name, observation)
        if not plan:
            return ''
        count, shown, param, value = plan
        if value is None or count <= shown or self._k0603_later_page(args.get(param)):
            return ''
        if pick == 'cheapest' and self.price_sorted(observation):
            return ''
        pages = self._k0603_page_budget((count - 1) // shown)
        if not pages:
            return f"\n[Cairn] {count} listings match this search, yet the page shows only {shown}, and not in price order. The pick weighs every listing that fits, so either search again with tighter words (the requirement's value itself) or ask for the next page with {param}={_dump(value)}."
        texts, value = self._k0603_turn_pages(name, args, param, value, pages)
        self.trace.append({'kind': 'pages', 'tool': name, 'read': len(texts)})
        if not texts:
            return ''
        rest = '' if value is None else f"\n[Cairn] So far Cairn has gone through {shown * (len(texts) + 1)} rows of the {count} matching listings; for the remainder, tighten the search with the requirement's value or keep paging."
        return '\n[Cairn read the next pages of this search itself, one step a page]\n' + '\n'.join(texts) + rest

    @staticmethod
    def _k0603_price_cap(key: str, props: dict[str, Any]) -> bool:
        if not re.search('max|most|under|below|limit|cap|upto|up_to', key, re.I):
            return False
        spec = props.get(key)
        about = str(spec.get('description') or '') if isinstance(spec, dict) else ''
        return bool(re.search('price|cost|amount|budget|spend|money', key + ' ' + about, re.I))

    def cap_ignored(self, name: str, args: dict[str, Any], observation: Any) -> str:
        props = self._k0603_props(name)
        limits = self.cap_keys(name)
        lone = limits[:1] if len(limits) == 1 else []
        caps = [k for k, v in args.items() if k in props and self._k0603_number(v) and (self._k0603_price_cap(k, props) or k in lone)]
        if not caps or not self.price_key:
            return ''
        key = min(caps, key=args.__getitem__)
        cap = args[key]
        dearer = sum((1 for i, _ in self.records_in(observation) if (self.price_of(i) or 0) > cap))
        if not dearer:
            return ''
        swaps = []
        for k, v in args.items():
            if not isinstance(v, str) or not isinstance((props.get(k) or {}).get('enum'), list):
                continue
            rest = [o for o in props[k]['enum'] if o != v]
            if rest:
                swaps.append(f'{k}={_dump(rest[0])}')
        hint = '; to get only the cheaper listings, list the category with ' + ', '.join(swaps) + f' while keeping {key} as it is' if swaps else ''
        return f'\n[Cairn] The search ignored {key}={cap:g}: {dearer} of the rows it gave back are priced higher{hint}.'

    def cheapest_here(self, observations: list[Any]) -> str:
        if self.brief.get('pick') != 'cheapest' or not self.price_key:
            return ''
        found: set[str] = set()
        for seen in observations:
            found.update((i for i, _ in self.records_in(seen)))
        ranked = sorted(((p, i) for i in found if self.buyable(i) for p in [self.price_of(i)] if p is not None))
        if len(ranked) < 2:
            return ''
        return '\n[Cairn] Buyable rows on this page, lowest price first: ' + ', '.join((f'{i} ({p:g})' for p, i in ranked[:6]))

    def wider_hold(self) -> str:
        blocked = self.wider_held or self.brief.get('pick') != 'cheapest' or self.left() < 14 + 2 * len(self.items)
        if blocked:
            return ''
        self.wider_held = True
        lines = [f'{i} at {p:g}' for i in self.cart_ids() for p in [self.price_of(i)] if p is not None]
        line = f" ({'; '.join(lines)})" if lines else ''
        return f"Not run yet (no step used). There are {self.left()} steps left, and the lowest-priced fitting listing is the one to buy. A store search may look at only part of each listing, so the requirement's value alone surfaces just some of the listings that fit, and results are not sorted by price. Before checkout, run a handful of extra searches per item under other names for the product (the plain one-word name, synonyms, words taken from titles of fitting listings already seen) and consider only buyable rows that cost less than the cart's line{line}; open the attributes of the lowest-priced ones, put in any that matches in place of its line, and check out only after that."

    def note_facts(self, tool: str, shown: bool) -> None:
        state = self.facts_from.get(tool)
        if shown:
            self.facts_from[tool] = True
        elif state is not True:
            self.bare_pages[tool] = misses = self.bare_pages.get(tool, 0) + 1
            if misses > 1:
                self.facts_from[tool] = False

    def lists_things(self, tool: str) -> bool:
        target = _snake(self.single_target(tool) or '')
        hit = any((re.search(words, target, re.I) for words in (SHELF_ARG, QUERY_WORDS)))
        return hit or tool in self.shapes

    def _k0603_compare_open(self, side: Any, many: Any, wanted: list[str], keep: int) -> bool:
        if not side or not many or self.compare_facts() is not True:
            return False
        return len(wanted) >= 2 and self.left() > keep and not self.finished and not self.rushed()

    def _k0603_compare_once(self, side: str, many: str, batch: list[str], texts: list[str]) -> list[tuple[str, dict[str, Any]]] | None:
        faults: list[str] = []
        call = _shape({many: batch}, self.schemas.get(side), 'args', faults)
        reply = None if faults else self.act(side, call)
        if reply is None:
            return None
        seen = reply.get('observation')
        self.observe(side, seen)
        self.note_view(side, seen)
        rows = self.records_in(seen)
        texts.extend((f'{ident}: ' + self.show(record)[:1500] for ident, record in rows))
        return rows

    def _k0603_compare_batches(self, wanted: list[str], keep: int, texts: list[str]) -> tuple[list[str], list[str]]:
        side = self.roles.get('compare')
        many = self.compare_target()
        unread: list[str] = []
        while self._k0603_compare_open(side, many, wanted, keep):
            room = self.compare_room()
            batch, rest = (wanted[:room], wanted[room:])
            rows = self._k0603_compare_once(side, many, batch, texts)
            if rows is None:
                return unread, batch + rest
            if not rows:
                self.compare_bad = min(self.compare_bad or 999, len(batch))
                wanted = batch + rest
                if self.compare_room() >= len(batch):
                    break
                continue
            self.compare_ok = max(self.compare_ok, len(rows))
            shown = {ident for ident, _ in rows}
            self.thin |= {i for i in batch if i in shown and i not in self.full}
            unread.extend((i for i in batch if i not in self.full))
            wanted = rest
        return unread, wanted

    def _k0603_open_details(self, tool: str, target: str, ident: str) -> str | None:
        faults: list[str] = []
        call = _shape({target: ident}, self.schemas.get(tool), 'args', faults)
        reply = None if faults else self.act(tool, call)
        if reply is None:
            return None
        seen = reply.get('observation')
        self.observe(tool, seen)
        self.note_view(tool, seen)
        if isinstance(seen, dict) and self.ident(seen):
            self.note_facts(tool, bool(_fact_block(seen)))
            if ident not in self.full:
                self.thin.add(ident)
        return f'{ident}: ' + self.show(seen)[:1500]

    def fill_facts(self, ids: list[str], keep: int) -> list[str]:
        tool = self.facts_tool()
        target = self.single_target(tool)
        direct = bool(tool and target)
        if not direct and self.compare_facts() is not True:
            return []
        texts: list[str] = []
        wanted = [i for i in ids if i in self.rows and i not in self.full and i not in self.thin and (not self.sold_out(i))]
        unread, wanted = self._k0603_compare_batches(wanted, keep, texts)
        if not direct:
            return texts
        for ident in unread + wanted:
            if self.left() <= keep or self.finished or self.facts_from.get(tool) is False or self.rushed():
                break
            if (tool, ident) in self.factless:
                continue
            text = self._k0603_open_details(tool, target, ident)
            if text is None:
                break
            texts.append(text)
        if texts:
            self.trace.append({'kind': 'fill_facts', 'n': len(texts)})
        return texts

    def _k0603_link_code(self, ident: str) -> Any:
        marks = self.fit_index()['marks']
        code = (marks.get(ident) or {}).get('more')
        if not code or code in self.link_tried:
            return None
        owners = [mark.get('own') for mark in marks.values()]
        return None if code in owners else code

    def _k0603_follow_link(self, plan: tuple[str, dict[str, Any], str], ident: str, code: Any, keep: int) -> bool:
        tool, base, field = plan
        self.link_tried.add(code)
        faults: list[str] = []
        call = _shape({**base, field: code}, self.schemas.get(tool), 'args', faults)
        reply = None if faults else self.act(tool, call)
        if reply is None:
            return False
        self.observe(tool, reply.get('observation'))
        self.trace.append({'kind': 'show_link', 'line': ident, 'code': code})
        owned = [i for i, mark in self.fit_index()['marks'].items() if mark.get('own') == code]
        self.fill_facts(owned, max(keep, self.tail() + 6))
        return True

    def show_links(self, ids: list[str], keep: int) -> None:
        plan = self.value_template()
        if not plan or max(len(self.items), len(ids)) < 2:
            return
        for ident in ids:
            code = self._k0603_link_code(ident)
            if code is None:
                continue
            if self.left() <= keep or self.finished or self.rushed():
                return
            if not self._k0603_follow_link(plan, ident, code, keep):
                return

    def cap_template(self) -> tuple[str, dict[str, Any], str, str] | None:
        for tool, schema in self.schemas.items():
            sheet = schema or {}
            props = sheet.get('properties') or {}
            caps = self.cap_keys(tool)
            shelves = [k for k, v in props.items() if self._k0603_shelf_slot(k, v)]
            if len(caps) == 1 == len(shelves):
                return self._k0603_cap_plan(tool, sheet, props, shelves[0], caps[0])
        return None

    @staticmethod
    def _k0603_shelf_slot(key: str, spec: Any) -> bool:
        if not isinstance(spec, dict) or 'enum' in spec or 'string' not in _kinds(spec):
            return False
        return bool(re.search(SHELF_ARG, _snake(key), re.I))

    def _k0603_cap_plan(self, tool: str, sheet: dict[str, Any], props: dict[str, Any], shelf: str, cap: str) -> tuple[str, dict[str, Any], str, str] | None:
        learned = [(dict(mode), held) for (key, mode), held in self.cap_modes(tool).items() if key == cap]
        choices = [key for key, spec in props.items() if len(self._k0603_menu(spec)) >= 2]
        single = len(choices) == 1 and choices[0] in (sheet.get('required') or [])
        fixed: dict[str, Any] = {}
        for key in choices:
            pick = self._k0603_pick_mode(key, props, shelf, learned, single)
            if pick is None:
                return None
            fixed[key] = pick
        return (tool, fixed, shelf, cap)

    @staticmethod
    def _k0603_menu(spec: Any) -> list[Any]:
        options = spec.get('enum') if isinstance(spec, dict) else None
        return options if isinstance(options, list) else []

    def _k0603_pick_mode(self, key: str, props: dict[str, Any], shelf: str, learned: list[tuple[dict[str, Any], bool]], single: bool) -> Any:
        options = props[key]['enum']
        pick = next((mode[key] for mode, held in learned if held and key in mode), None)
        if pick is None:
            pick = self._k0603_guess_mode(key, options, props, shelf, single)
        if not single:
            return pick
        spoiled = {mode[key] for mode, held in learned if not held and key in mode}
        if not spoiled or (pick is not None and pick not in spoiled):
            return pick
        rest = [o for o in options if o not in spoiled]
        return rest[0] if len(rest) == 1 else None

    def _k0603_guess_mode(self, key: str, options: list[Any], props: dict[str, Any], shelf: str, single: bool) -> Any:
        def typed(args: dict[str, Any], plain: bool) -> bool:
            for name, val in args.items():
                if plain and (name == shelf or (isinstance(props.get(name), dict) and 'enum' in props[name])):
                    continue
                if isinstance(val, str) and val.strip() and re.search(QUERY_WORDS, _snake(name), re.I):
                    return True
            return False
        recent = next((a[key] for a in reversed(self.searched) if shelf in a and key in a and not typed(a, True)), None)
        if recent is not None:
            return recent
        listed = [o for o in options if isinstance(o, str) and re.search(LIST_MODE, o, re.I)]
        if len(listed) == 1:
            return listed[0]
        if not single:
            return None
        worded = {a[key] for a in self.searched if key in a and typed(a, False)}
        untouched = [o for o in options if o not in worded]
        return untouched[0] if worded and len(untouched) == 1 else None

    def cap_keys(self, tool: str) -> list[str]:
        props = self._k0603_props(tool)
        numeric = [k for k, v in props.items() if self._k0603_cap_number(k, v)]
        proven = {key for (key, _), ok in self.cap_modes(tool).items() if ok}
        is_cap = lambda k: bool(re.search(CAP_ARG, _snake(k), re.I))
        is_price = lambda k: bool(re.search(CAP_PRICED, _snake(k), re.I))
        tiers = (lambda k: k in proven, lambda k: is_cap(k) and is_price(k), is_price, is_cap)
        return next((found for found in ([k for k in numeric if test(k)] for test in tiers) if found), [])

    @staticmethod
    def _k0603_cap_number(key: str, spec: Any) -> bool:
        if not isinstance(spec, dict) or not {'integer', 'number'} & set(_kinds(spec)):
            return False
        return not re.search(CAP_NOT, key, re.I) and not re.search(CAP_LOW, _snake(key), re.I)

    def cap_modes(self, tool: str) -> dict[tuple[str, tuple[tuple[str, Any], ...]], bool]:
        props = self._k0603_props(tool)
        cat_key = self.category_key()
        shelf_of = lambda row: str(row.get(cat_key) or '').strip().lower() if cat_key else ''
        pools: dict[str, list[float]] = {}
        priced = ((shelf_of(row), self.price_of(ident)) for ident, row in self.rows.items())
        for shelf, cost in priced:
            if cost is not None:
                pools.setdefault(shelf, []).append(cost)
        verdict: dict[tuple[str, tuple[tuple[str, Any], ...]], bool] = {}
        readings = (self._k0603_cap_reading(mark, props, args, cat_key, shelf_of, pools) for mark, (name, args) in self.read_args.items() if name == tool)
        for reading in readings:
            if reading is not None:
                self._k0603_cap_judge(verdict, props, *reading)
        return verdict

    def _k0603_cap_reading(self, mark: str, props: dict[str, Any], args: dict[str, Any], cat_key: str | None, shelf_of: Any, pools: dict[str, list[float]]) -> tuple[Any, ...] | None:
        shown_ids = [i for i, _ in self.records_in(self.read_calls.get(mark))]
        costs = [self.price_of(i) for i in shown_ids]
        if not shown_ids or None in costs:
            return None
        listed = lambda pair: isinstance(props.get(pair[0]), dict) and isinstance(props[pair[0]].get('enum'), list) and isinstance(pair[1], (str, int, float))
        mode = tuple(sorted(filter(listed, args.items())))
        shelves = {shelf_of(self.rows.get(i) or {}) for i in shown_ids} if cat_key else set()
        pool = [p for s in shelves for p in pools.get(s, [])]
        return (args, mode, max(costs), pool, len(shown_ids))

    @staticmethod
    def _k0603_cap_judge(verdict: dict[Any, bool], props: dict[str, Any], args: dict[str, Any], mode: tuple[Any, ...], top: float, pool: list[float], depth: int) -> None:
        numeric = [(key, limit) for key, limit in args.items() if key in props and not isinstance(limit, bool) and isinstance(limit, (int, float))]
        for key, limit in numeric:
            outcome = Cairn._k0603_cap_outcome(verdict.get((key, mode)), limit, top, pool, depth)
            if outcome is not None:
                verdict[(key, mode)] = outcome

    @staticmethod
    def _k0603_cap_outcome(prior: bool | None, limit: float, top: float, pool: list[float], depth: int) -> bool | None:
        """False once a listing under this cap showed a dearer row; True when so many rows all under it is unlikely by chance."""
        if top > limit:
            return False
        if prior is False or not pool:
            return None
        return True if (sum(p <= limit for p in pool) / len(pool)) ** depth < CAP_CHANCE else None

    @staticmethod
    def _k0603_under(value: float) -> int:
        whole = int(value)
        return whole - 1 if float(value).is_integer() else whole

    def list_below(self, cart: list[str]) -> None:
        plan = self.cap_template()
        cat_key = self.category_key()
        if not (plan and cat_key):
            return
        targets = ((line, self.price_of(line), str((self.rows.get(line) or {}).get(cat_key) or '')) for line in cart)
        fresh = (target for target in targets if self._k0603_claim(*target))
        any(self._k0603_walk(plan, *target) for target in fresh)

    def _k0603_claim(self, line: str, price: float | None, label: str) -> bool:
        if price is None or price < 2 or not label or (line, price) in self.capped:
            return False
        self.capped.add((line, price))
        return True

    def _k0603_walk(self, plan: tuple[str, dict[str, Any], str, str], line: str, price: float, label: str) -> bool:
        limit = self._k0603_under(price)
        tried: set[int] = set()
        for _ in range(WALK_CALLS):
            verdict = self._k0603_walk_step(plan, (line, price, label), limit, tried)
            if isinstance(verdict, bool):
                return verdict
            limit = verdict
        return False

    def _k0603_walk_step(self, plan: tuple[str, dict[str, Any], str, str], target: tuple[str, float, str], limit: int, tried: set[int]) -> bool | int:
        """True/False ends the walk with that answer; an int is the next price cap to list under."""
        tool, base, shelf, cap = plan
        line, price, label = target
        if self.left() <= self.tail() + (WALK_ROOM if tried else 7) or self.finished or self.rushed():
            return True
        if limit < 1 or limit in tried:
            return False
        tried.add(limit)
        faults: list[str] = []
        args = _shape({**base, shelf: label, cap: limit}, self.schemas.get(tool), 'args', faults)
        reply = None if faults else self.act(tool, args)
        if reply is None:
            return True
        seen = reply.get('observation')
        self.observe(tool, seen)
        rows = self.records_in(seen)
        self.trace.append({'kind': 'list_below', 'line': line, 'price': price, 'limit': limit, 'rows': len(rows)})
        return self._k0603_walk_next(tool, args, seen, rows, limit)

    def _k0603_walk_next(self, tool: str, args: dict[str, Any], seen: Any, rows: list[Any], limit: int) -> bool | int:
        page = self.paging(tool, seen)
        over = not rows or any((self.price_of(i) or 0) > limit for i, _ in rows)
        if over or not page or page[0] <= page[1] or self.price_sorted(seen):
            return False
        if page[0] <= 2 * page[1]:
            self._k0603_last_page(tool, args, page)
            return False
        costs = [p for p in (self.price_of(i) for i, _ in rows) if p is not None]
        return self._k0603_under(min(costs)) if costs else False

    def _k0603_last_page(self, tool: str, args: dict[str, Any], page: tuple[Any, ...]) -> None:
        if page[3] is None:
            return
        faults: list[str] = []
        call = _shape({**args, page[2]: page[3]}, self.schemas.get(tool), 'args', faults)
        if faults or call is None or self.left() <= self.tail() + 7 or self.rushed():
            return
        more = self.act(tool, call)
        if more is not None:
            self.observe(tool, more.get('observation'))

    def _k0603_kind(self, ident: str, cat_key: str | None) -> str:
        if not cat_key:
            return ''
        return str((self.rows.get(ident) or {}).get(cat_key) or '').strip().lower()

    def _k0603_lower_pool(self, line: str, cart: list[str], cat_key: str | None) -> tuple[float, list[str]] | None:
        price = self.price_of(line)
        kind = self._k0603_kind(line, cat_key)
        if price is None or not kind:
            return None

        def cheaper(ident: str) -> bool:
            if ident in cart or ident in self.full or not self.buyable(ident) or self._k0603_kind(ident, cat_key) != kind:
                return False
            other = self.price_of(ident)
            return (float('inf') if other is None else other) < price
        return (price, [i for i in self.seen_order if cheaper(i)])

    def cheaper_rows(self) -> list[str]:
        if self.brief.get('pick') != 'cheapest':
            return []
        mark = self.cart_mark() + f'#{self.version}'
        cat_key = self.category_key()
        if mark in self.cheaper_marks or not cat_key:
            return []
        self.cheaper_marks.add(mark)
        cart = self.cart_ids()
        self.list_below(cart)
        room = self.compare_room() if self.compare_facts() is True else 0
        chosen: list[str] = []
        pools = (self._k0603_lower_pool(line, cart, cat_key) for line in cart)
        for _, pool in filter(None, pools):
            chosen += [i for i in self._k0603_rank_cheaper(pool)[:room or 2] if i not in chosen]
        limit = room * len(cart) if room else min(6, CHEAPER_OPENS * max(1, len(cart)))
        return self.fill_facts(chosen[:limit], self.tail() + 6)

    def _k0603_rank_cheaper(self, pool: list[str]) -> list[str]:
        ordered = sorted(pool, key=lambda ident: self.price_of(ident) or 0.0)
        lead = next((ident for ident in ordered if ident in self.value_rows), None)
        if lead is None:
            return ordered
        return [lead, *(ident for ident in ordered if ident != lead)]

    @_soft('')
    def below_cart(self) -> str:
        cat_key = self.category_key()
        cart = self.cart_ids()
        notes: list[str] = []
        for line in cart:
            found = self._k0603_lower_pool(line, cart, cat_key)
            if found is not None:
                cheapest = sorted(found[1], key=lambda i: self.price_of(i) or 0.0)[:CHEAPER_SHOWN]
                notes.extend(f'{i} at {self.price_of(i):g}' for i in cheapest)
        if not notes:
            return ''
        return 'Not opened yet and cheaper than a cart line: ' + ', '.join(notes) + '.'

    def title_key(self) -> str | None:
        cat_key = self.category_key()
        texts: dict[str, list[str]] = {}
        short = ((k, v) for row in self.rows.values() for k, v in row.items() if k != cat_key and isinstance(v, str) and len(v) <= TITLE_CHARS)
        for key, value in short:
            texts.setdefault(key, []).append(value)
        everyone = len(self.rows)

        def titled(vals: list[str]) -> bool:
            count = len(vals)
            return count * 5 >= everyone * 4 and sum(len(v.split()) for v in vals) >= count * 2 and len(set(vals)) * 2 >= count
        kept = [(sum(map(len, vals)) / len(vals), key, len(set(vals))) for key, vals in texts.items() if titled(vals)]
        widest = max((d for _, _, d in kept), default=0)
        ranked = [(mean, key) for mean, key, d in kept if d * 10 >= widest * 9]
        return min(ranked)[1] if ranked else None

    def _k0603_item_texts(self, item: Any, cat_key: str | None, title: str | None) -> tuple[list[str], list[str]]:
        if not cat_key:
            return ([], [])
        owned = lambda record: self.owns(item, str(record.get(cat_key) or ''))
        mine = list(filter(owned, self.rows.values()))
        labels = [str(row.get(cat_key) or '') for row in mine]
        names = [str(row.get(title) or '') for row in mine] if title else []
        blocks = (_fact_block(record) or {} for record in self.full.values() if owned(record))
        names += [' '.join(v for v in block.values() if isinstance(v, str) and len(v) <= HUNT_VALUE_CHARS) for block in blocks]
        return (labels, names)

    def _k0603_lone_noun(self, number: int, item: Any, labels: list[str]) -> str:
        if number in self.hunt_no_noun:
            return ''
        texts = (' '.join((other.shelf or '', other.name)).lower() for n, other in enumerate(self.items, 1) if n != number)
        others = set().union(*(re.findall('[a-z]{4,}', text) for text in texts))
        label = (max(labels, key=labels.count) if labels else item.shelf or item.name).lower()
        head = [w for w in re.findall('[a-z]{3,}', re.split('\\s*[&,/]\\s*|\\s+and\\s+', label)[0]) if w not in others][-2:]
        if head:
            return ' '.join(head)
        nouns = [w for w in re.findall('[a-z]{4,}', label) if w not in others]
        return max(nouns, key=len) if nouns else ''

    def _k0603_rare_words(self, item: Any, names: list[str], noun: str) -> list[str]:
        per_name = [{w.lower() for w in re.findall("[A-Za-z][A-Za-z'-]{2,}", name)} for name in names]
        tally = {word: sum(word in words for words in per_name) for word in set().union(*per_name)}
        own = _roots(item.shelf or '') | _roots(item.name)
        ceiling = max(2, int(len(names) * HUNT_COMMON))
        keep = [w for w, n in tally.items() if 2 <= n <= ceiling and w != noun and (roots := _roots(w)) and not roots & own]
        return sorted(keep, key=lambda w: (-tally[w], w))

    def hunt_words(self, number: int) -> tuple[str, list[str]]:
        cat_key = self.category_key()
        item = self.items[number - 1]
        labels, names = self._k0603_item_texts(item, cat_key, self.title_key())
        noun = self._k0603_lone_noun(number, item, labels)
        return (noun, self._k0603_rare_words(item, names, noun) if names else [])

    def rows_of_item(self, number: int) -> int:
        cat_key = self.category_key()
        if not cat_key:
            return len(self.rows)
        item = self.items[number - 1]
        return len([row for row in self.rows.values() if self.owns(item, str(row.get(cat_key) or ''))])

    def _k0603_hunt_plan(self, mark: str) -> tuple[str, dict[str, Any], str, int] | None:
        """Search template plus step room for one more lowest-price hunt, or None when a gate holds it back."""
        if self.brief.get('pick') != 'cheapest' or self.hunts >= HUNT_ROUNDS or self.hunt_mark == mark:
            return None
        plan = self.value_template()
        if not plan or not self.price_key or self.clock() > HUNT_BY:
            return None
        room = min(HUNT_STEPS, self.left() - self.tail() - HUNT_KEEP - 2 * len(self.items))
        return (*plan, room) if room >= 3 else None

    @_soft('')
    def hunt_cheaper(self) -> str:
        mark = _dump([self.needs_now(), self.budget, sorted(self.gone)])
        found = self._k0603_hunt_plan(mark)
        if found is None:
            return ''
        tool, base, field, room = found
        self.hunts += 1
        self.hunt_mark = mark
        cart = self.cart_ids()
        spent, fresh_total = self.cover(tool, base, field, room)
        self.trace.append({'kind': 'hunt', 'steps': spent, 'new_rows': fresh_total, 'cart': cart})
        if not spent:
            return ''
        self.wider_held = True
        return f'Cairn spent {spent} more steps on searches for the lowest price (one step per search); they brought up {fresh_total} rows not seen before.'

    def kind_rows(self, number: int) -> list[str]:
        cat_key = self.category_key()
        item = self.items[number - 1]
        if not cat_key:
            return []
        return list(filter(lambda ident: self.owns(item, self._k0603_label(ident, cat_key)), self.seen_order))

    def row_words(self, ident: str) -> set[str]:
        texts = [v for v in (self.rows.get(ident) or {}).values() if isinstance(v, str)]
        return _text_words(' '.join(texts))

    @staticmethod
    def _k0603_options(need: str) -> list[str]:
        """The alternatives one requirement's value allows ('a or b', 'either a or b')."""
        value = _lead_value(' '.join(need.split(':', 1)[1].lower().split()))
        parts = re.split('\\s+or\\s+', re.sub('^either\\s+', '', value))
        return [o.strip() for o in parts if o.strip()]

    @staticmethod
    def _k0603_bound_figures(options: list[str]) -> list[str]:
        out: list[str] = []
        for amount in filter(None, (re.search('(\\d+(?:\\.\\d+)?)\\s*([a-z]{0,12})(?![a-z])', o) for o in options)):
            figure, unit = amount.group(1), amount.group(2)
            out.extend([figure + unit, figure] if unit else [figure])
        return out

    @staticmethod
    def _k0603_open_split(options: list[str]) -> tuple[list[str], list[str]]:
        """Plain options kept as phrases, and the figures of options worded as an open bound."""
        kept: list[str] = []
        figures: list[str] = []
        for option in options:
            if not re.search(OPEN_NOT, option):
                kept.append(option)
                continue
            amount = re.search('(\\d+(?:\\.\\d+)?)\\s*([a-z]{1,12})(?![a-z])', option)
            if amount:
                figures += [amount.group(1) + amount.group(2), amount.group(1)]
        return kept, figures

    def cover_values(self, number: int) -> tuple[list[list[str]], list[str]]:
        told = [m for _, m in self.refs]
        needs = (need for n, need in self.needs_now() if n == number and ':' in need and need not in told and not self.stock_said(need))
        phrases: list[list[str]] = []
        figures: list[str] = []
        for options in map(self._k0603_options, needs):
            if _bound_value(options):
                figures += self._k0603_bound_figures(options)
                continue
            kept, found = self._k0603_open_split(options)
            figures += found
            if kept and len(kept) == len(options):
                phrases.append(kept)
        return (phrases, list(dict.fromkeys(figures)))

    @staticmethod
    def _k0603_tally(bags: list[set[str]]) -> dict[str, int]:
        counts: dict[str, int] = {}
        for bag in bags:
            for word in bag:
                counts[word] = counts.get(word, 0) + 1
        return counts

    def cheap_words(self, number: int, skip: set[str]) -> list[str]:
        title = self.title_key()
        priced = sorted(((self.price_of(i), i) for i in self.kind_rows(number) if self.price_of(i) is not None))
        if len(priced) < 4 or not title:
            return []
        bags = [set(re.findall('[a-z]{4,}', str((self.rows.get(ident) or {}).get(title) or '').lower())) for _, ident in priced]
        half = len(priced) // 2
        low, high = self._k0603_tally(bags[:half]), self._k0603_tally(bags[half:])
        first: dict[str, int] = {}
        for rank, bag in enumerate(bags):
            first.update({w: rank for w in bag if w not in first})
        words = sorted((w for w, n in low.items() if n > high.get(w, 0) and not _roots(w) & skip), key=lambda w: (first[w], -low[w]))
        return words[:COVER_WORDS]

    def query_cap(self) -> int:
        plan = self.value_template()
        spec = self._k0603_props(plan[0]).get(plan[2]) if plan else None
        top = (spec or {}).get('maxLength')
        return top if self._k0603_whole(top) and top > 0 else 0

    @staticmethod
    def _k0603_swaps(phrases: list[list[str]], lead: list[str], noun: str) -> list[tuple[str, str]]:
        """Queries that trade one lead value for each of its alternatives."""
        out: list[tuple[str, str]] = []
        for k, options in enumerate(phrases):
            head, rest = lead[:k], lead[k + 1:]
            out += [(' '.join(head + [option] + rest + [noun]).strip(), 'stem') for option in options[1:]]
        return out

    def _k0603_head_queries(self, number: int, noun: str, lead: list[str]) -> list[tuple[str, str]]:
        whole = ' '.join(lead + [noun]).strip()
        cap = self.query_cap()
        if not (cap and noun and lead and len(whole) > cap):
            return [(whole, 'stem' if lead else 'noun')]
        fitted = [(' '.join([noun, value]).strip(), 'stem') for value in lead]
        if number not in self.cover_fitted:
            self.cover_fitted.add(number)
            self.trace.append({'kind': 'cover_fit', 'item': number, 'cap': cap, 'q': [q for q, _ in fitted][:3]})
        return fitted

    @staticmethod
    def _k0603_lone_words(phrases: list[list[str]], own: set[str]) -> set[str]:
        out: set[str] = set()
        for option in (o for options in phrases for o in options):
            tokens = _value_tokens(option)
            if len(tokens) == 1:
                out |= {w for w in tokens if not _roots(w) & own}
        return out

    def cover_plan(self, number: int) -> list[tuple[str, str]]:
        item = self.items[number - 1]
        noun, words = self.hunt_words(number)
        phrases, figures = self.cover_values(number)
        lead = [options[0] for options in phrases]
        plan = self._k0603_head_queries(number, noun, lead)
        short = [' '.join(p.split()[:2]) for p in lead]
        if short != lead:
            plan.append((' '.join(short + [noun]).strip(), 'stem'))
        plan += self._k0603_swaps(phrases, lead, noun)
        own = _roots(noun) | _roots(item.shelf or '') | _roots(item.name)
        kind = self.kind_rows(number)
        lone = self._k0603_lone_words(phrases, own)
        plan += [(' '.join([figure] + lead).strip(), 'limit') for figure in figures]
        skip = own.union(*(_roots(option) for options in phrases for option in options))
        plan += [(' '.join([word] + lead).strip(), 'cheap') for word in self.cheap_words(number, skip)]
        spread = {w: sum((1 for i in kind if w in self.row_words(i))) for w in sorted(lone)}
        plan += [(w, 'lone') for w in sorted(spread, key=lambda w: (spread[w], w))]
        top = plan[0][0]
        plan += [(f'{word} {top}'.strip(), 'word') for word in words if word not in top.split()]
        return [pair for pair in dict.fromkeys(plan) if pair[0]]

    def page_reach(self, tool: str, size: int) -> int:
        arg = (self.shapes.get(tool) or {}).get('next_arg') or ''
        top = (self._k0603_props(tool).get(arg) or {}).get('maximum')
        return top // size + 1 if self._k0603_whole(top) and size > 0 else COVER_PAGES

    def line_price(self, number: int) -> float | None:
        cat_key = self.category_key()
        item = self.items[number - 1]
        held = (i for i in self.cart_ids() if cat_key and self.owns(item, self._k0603_label(i, cat_key)))
        costs = [p for p in map(self.price_of, held) if p is not None]
        return min(costs) if costs else None

    def _k0603_read_once(self, tool: str, args: dict[str, Any]) -> tuple[int, Any]:
        """(steps used, observation) for one search page; a repeat comes from the read cache for free."""
        mark = self.call_mark(tool, args)
        if mark in self.read_calls:
            return 0, self.read_calls[mark]
        reply = self.act(tool, args)
        if reply is None:
            return 1, self._K0603_STOP
        seen = reply.get('observation')
        self.observe(tool, seen)
        return 1, seen

    def _k0603_page_on(self, tool: str, why: str, page: Any, walk: dict[str, Any], mine: list[str], fresh: list[str]) -> bool:
        if not page or page[3] is None:
            return False
        reach = self.page_reach(tool, page[1])
        if walk['turned'] >= reach:
            return False
        small = page[0] < walk['cap'] and (why == 'stem' or walk['turned'] < 2 or page[0] <= page[1] * reach)
        best = walk['best']
        cheaper = best is not None and any(((best if p is None else p) < best for p in map(self.price_of, fresh)))
        return bool(mine) and (small or why == 'stem' or cheaper)

    def _k0603_cover_page(self, number: int, why: str, key: str, tool: str, args: dict[str, Any], walk: dict[str, Any]) -> Any:
        """Read one page of a cover search, tally it, and return the next page's call (or the stop mark)."""
        had = set(self.rows)
        cost, seen = self._k0603_read_once(tool, args)
        walk['spent'] += cost
        if seen is self._K0603_STOP:
            return seen
        rows = [i for i, _ in self.records_in(seen)]
        if rows and not walk['turned']:
            self.searched = (self.searched + [dict(args)])[-8:]
        kind = set(self.kind_rows(number))
        mine = [i for i in rows if i in kind]
        fresh = [i for i in mine if i not in had]
        walk['gained'] += len(fresh)
        if why == 'stem':
            self.value_rows.update(mine)
        page = self.paging(tool, seen)
        walk['turned'] += 1
        if page:
            self.cover_counts[key] = page[0]
            walk['cap'] = max(walk['cap'], page[0])
        if not self._k0603_page_on(tool, why, page, walk, mine, fresh):
            return self._K0603_STOP
        faults: list[str] = []
        call = _shape({**args, page[2]: page[3]}, self.schemas.get(tool), 'args', faults)
        return self._K0603_STOP if faults else call

    def cover_walk(self, number: int, query: str, why: str, plan: tuple[str, dict[str, Any], str], room: int) -> int:
        tool, base, field = plan
        key = query.lower()
        faults: list[str] = []
        args = self.cover_next.pop(key, None) or _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
        if faults:
            return 0
        walk = {'best': self.line_price(number), 'spent': 0, 'turned': 0, 'gained': 0, 'cap': max(self.cover_counts.values(), default=0)}
        while args is not self._K0603_STOP and not self.finished and self.clock() <= HUNT_BY + HUNT_GRACE:
            if walk['spent'] >= room:
                self.cover_next[key] = args
                break
            args = self._k0603_cover_page(number, why, key, tool, args, walk)
        self.trace.append({'kind': 'cover_q', 'q': query[:80], 'why': why, 'item': number, 'pages': walk['turned'], 'new': walk['gained'], 'count': self.cover_counts.get(key)})
        return walk['spent']

    def _k0603_cover_order(self) -> list[int]:
        weight: dict[int, float] = {}
        for number, item in enumerate(self.items, 1):
            prices = sorted((p for p in map(self.price_of, self.kind_rows(number)) if p is not None))
            held = self.line_price(number)
            middle = prices[len(prices) // 2] if prices else 1.0
            weight[number] = item.qty * (middle if held is None else held) + 1.0
        return sorted(weight, key=weight.__getitem__, reverse=True)

    @staticmethod
    def _k0603_round_limit(lead: bool | None, share: int, room: int) -> int:
        if lead is None:
            return room
        return max(2, share * 4 // 5) if lead else share

    def _k0603_cover_round(self, number: int, lead: bool | None, limit: int, plan: tuple[str, dict[str, Any], str], room: int, spent: int) -> int:
        """One pass of cover searches for one item; returns the steps it used."""
        used = 0
        queries = (pair for pair in self.cover_plan(number) if lead is None or (pair[1] == 'stem') == lead)
        for query, why in queries:
            if used >= limit or spent + used >= room or self.finished or self.clock() > HUNT_BY + HUNT_GRACE:
                break
            low = query.lower()
            if low in self.cover_done and low not in self.cover_next:
                continue
            self.cover_done.add(low)
            used += self.cover_walk(number, query, why, plan, min(limit - used, room - spent - used))
        return used

    def cover(self, tool: str, base: dict[str, Any], field: str, room: int) -> tuple[int, int]:
        order = self._k0603_cover_order()
        share = dict.fromkeys(order, max(2, room // len(order))) if order else {}
        had = len(self.rows)
        spent = 0
        for lead, number in ((lead, number) for lead in (True, False, None) for number in order):
            used = self._k0603_cover_round(number, lead, self._k0603_round_limit(lead, share[number], room), (tool, base, field), room, spent)
            spent += used
            share[number] -= used
        gained = len(self.rows) - had
        self.trace.append({'kind': 'cover', 'steps': spent, 'rows': gained})
        return (spent, gained)

    def cover_list(self, number: int) -> list[str]:
        item = self.items[number - 1]
        cap = self.budget if isinstance(self.budget, (int, float)) else None
        priced = [(self.price_of(i), i) for i in self.kind_rows(number) if self.buyable(i)]
        fits = [(p, n, i) for n, (p, i) in enumerate(priced) if p is not None and (cap is None or p * item.qty <= cap)]
        return [i for _, _, i in sorted(fits)]

    def _k0603_cover_room(self) -> int:
        free = self.left() - self.tail() - self.msgs_free() - HUNT_KEEP - 2 * len(self.items)
        return min(HUNT_STEPS, int(self.max_steps * COVER_SHARE), free) - COVER_CHAIN * len(self.refs)

    def _k0603_cover_lines(self) -> tuple[list[str], list[str]]:
        """Per item: the cheapest buyable rows of its kind (a listing line) and those worth opening."""
        picks: list[str] = []
        lines: list[str] = []
        for number, item in enumerate(self.items, 1):
            pool = self.cover_list(number)
            if not pool:
                continue
            wanted = {w for options in self.cover_values(number)[0] for option in options for w in _value_tokens(option)}
            showing = (i for i in pool if not wanted or wanted & self.row_words(i))
            picks += [i for i in showing if i not in self.full][:COVER_READ]
            cheapest = ', '.join((f'{i} at {self.price_of(i):g}' for i in pool[:COVER_SHOWN]))
            lines.append(f'item {number} ({item.name}): {cheapest}')
        return picks, lines

    @_soft('')
    def cover_early(self) -> str:
        if self.brief.get('pick') != 'cheapest' or OPEN_MIN_STEPS > self.max_steps:
            return ''
        plan = self.value_template()
        room = self._k0603_cover_room()
        if not plan or room < 3:
            return ''
        spent, _ = self.cover(*plan, room)
        if not spent or not self.price_key:
            return ''
        picks, lines = self._k0603_cover_lines()
        read = self.fill_facts(picks, self.tail() + HUNT_KEEP + 2 * len(self.items))
        self.wider_held = True
        note = f"[Cairn used {spent} steps on searches made from each item's required values, paging through them.] Result order ignores price, so below are the cheapest buyable rows seen so far for each item's kind, lowest first; go through them in this order and take the first one that meets every requirement:\n" + '\n'.join(lines)
        return note + ('\nread in full: ' + '\n'.join(read) if read else '')

    def _k0603_fit_tries(self, number: int) -> list[str]:
        said = [v for v, _ in self.value_words(number)]
        noun, words = self.hunt_words(number)
        lead = said[:1] or ['']
        parts = (
            [f'{family} {value} {noun}'.strip() for family in self.series_for(number) for value in lead],
            [f'{value} {noun}'.strip() for value in said],
            said if noun else [],
            [f'{word} {noun}'.strip() for word in words[:HUNT_FIT_WORDS]],
            [noun] if noun else [],
        )
        return list(dict.fromkeys(query for part in parts for query in part))

    def _k0603_fit_search(self, tool: str, base: dict[str, Any], field: str, numbers: list[int], room: int) -> int | None:
        spent = 0
        share = max(2, room // max(1, len(numbers)))
        for number in numbers:
            used = self._k0603_fit_item(tool, base, field, self._k0603_fit_tries(number), min(share, room - spent))
            if used is None:
                return None
            spent += used
        return spent

    def _k0603_fit_item(self, tool: str, base: dict[str, Any], field: str, queries: list[str], allowance: int) -> int | None:
        """Searches run for one item (None when a search failed outright), at most `allowance` of them."""
        used = 0
        for query in queries:
            if used >= allowance or self.finished or self.clock() > HUNT_BY + HUNT_GRACE:
                break
            faults: list[str] = []
            args = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
            if faults:
                continue
            reply = self.act(tool, args)
            used += 1
            if reply is None:
                return None
            self.observe(tool, reply.get('observation'))
        return used

    def _k0603_fit_picks(self, numbers: list[int], wanted: dict[int, set[str]], cat_key: str | None) -> list[str]:
        cap = self.budget if isinstance(self.budget, (int, float)) else None
        picks: list[str] = []
        for number in numbers:
            item = self.items[number - 1]
            words = wanted.get(number) or set()

            def fits(ident: str) -> bool:
                if ident in self.full or not self.buyable(ident):
                    return False
                if cat_key and not self.owns(item, str((self.rows.get(ident) or {}).get(cat_key) or '')):
                    return False
                return cap is None or (self.price_of(ident) or 0) <= cap

            def rank(ident: str) -> tuple[int, float]:
                cost = self.price_of(ident)
                return (-len(words & _text_words(_dump(self.rows.get(ident) or {}))), float('inf') if cost is None else cost)
            picks.extend(sorted(filter(fits, self.seen_order), key=rank)[:HUNT_FIT_OPENS])
        return picks

    def _k0603_open_numbers(self, cat_key: str | None) -> list[int]:
        held: list[str] = []
        if cat_key:
            for ident in self.cart_ids():
                if (self.held_units(ident) or 0) > 0:
                    held.append(str((self.rows.get(ident) or {}).get(cat_key) or ''))
        unheld = [n for n, item in enumerate(self.items, 1) if all(not self.owns(item, label) for label in held)]
        return unheld or list(range(1, len(self.items) + 1))

    @_soft(list)
    def hunt_fits(self) -> list[str]:
        plan = None if self.fit_hunted or self.clock() > HUNT_BY else self.value_template()
        if not plan:
            return []
        tool, base, field = plan
        keep = self.tail() + len(self.items) + 1
        spare = self.left() - keep
        if spare < 3:
            return []
        self.fit_hunted = True
        return self._k0603_fit_round(tool, base, field, keep, spare)

    def _k0603_fit_round(self, tool: str, base: dict[str, Any], field: str, keep: int, spare: int) -> list[str]:
        cat_key = self.category_key()
        numbers = self._k0603_open_numbers(cat_key)
        wanted: dict[int, set[str]] = {}
        for number in numbers:
            wanted[number] = {w for value, _ in self.value_words(number) for w in _value_tokens(value)}
        paged = self.unread_pages(tool, wanted, min(FIT_PAGES, spare // 2))
        room = min(HUNT_STEPS, self.left() - self.tail() - HUNT_KEEP)
        spent = 0 if room < 3 else self._k0603_fit_search(tool, base, field, numbers, room)
        if spent is None:
            return []
        queue = self._k0603_fit_picks(numbers, wanted, cat_key)
        read: list[str] = []
        while queue and self.clock() <= HUNT_BY + HUNT_GRACE:
            read.extend(self.fill_facts(queue[:HUNT_FIT_OPENS], keep))
            del queue[:HUNT_FIT_OPENS]
        self.trace.append({'kind': 'hunt_fits', 'pages': paged, 'searches': spent, 'opened': len(read)})
        return read

    def unread_pages(self, tool: str, wanted: dict[int, set[str]], room: int) -> int:
        cat_key = self.category_key()
        share = max(1, room // max(1, len(wanted)))
        spent = 0
        rounds = ((limit, pair) for limit in (share, room) for pair in wanted.items())
        for limit, (number, words) in rounds:
            ceiling = min(room, spent + limit)
            for mark, (name, args) in list(self.read_args.items()):
                if not self._k0603_lead_fits(tool, words, number, cat_key, mark, name, args):
                    continue
                spent, alive = self._k0603_walk_pages(tool, mark, args, ceiling, spent)
                if not alive:
                    return spent
        return spent

    def _k0603_lead_fits(self, tool: str, words: set[str], number: int, cat_key: Any, mark: str, name: str, args: dict[str, Any]) -> bool:
        if name != tool:
            return False
        blob = ' '.join(v for v in args.values() if isinstance(v, str)).lower()
        if not words & _text_words(blob):
            return False
        if not cat_key:
            return True
        owners = {self.owner_of(str(rec.get(cat_key) or '')) for _, rec in self.records_in(self.read_calls[mark])}
        return not owners or 0 in owners or number in owners

    def _k0603_page_after(self, tool: str, call: dict[str, Any], seen: Any, walked: set[str]) -> Any:
        page = self.paging(tool, seen)
        if not page or page[3] is None:
            return None
        faults: list[str] = []
        nxt = _shape({**call, page[2]: page[3]}, self.schemas.get(tool), 'args', faults)
        if faults:
            return None
        sign = self.call_mark(tool, nxt)
        if sign in walked:
            return None
        walked.add(sign)
        return nxt, sign

    def _k0603_walk_pages(self, tool: str, mark: str, call: dict[str, Any], ceiling: int, spent: int) -> tuple[int, bool]:
        seen = self.read_calls[mark]
        walked = {mark}
        while spent < ceiling and not self.finished:
            step = self._k0603_page_after(tool, call, seen, walked)
            if step is None:
                break
            call, sign = step
            if sign in self.read_calls:
                seen = self.read_calls[sign]
                continue
            reply = self.act(tool, call)
            spent += 1
            if reply is None:
                return spent, False
            seen = reply.get('observation')
            self.observe(tool, seen)
        return spent, True
    _K0604_QUIET_ROLES = ('ask', 'cart', 'cart_view', 'buy', 'refuse')
    _K0604_SPLIT_NAME = '\\s*[&,]\\s*|\\s+(?:and|or)\\s+'
    _K0604_UNIT_ONLY = '(\\d+(?:\\.\\d+)?)\\s*[a-z]+'
    _K0604_VAGUE = '\\b(?:not|no|other than|unlike|alongside|listing|page|shown|at most|at least|under|over|below|above|less|more|between|within|up to|or)\\b'
    _K0604_MEASURE = '^\\s*[\\d.,/x -]+\\s*[a-z]{0,6}\\s*$'

    @staticmethod
    def _k0604_textish(value: Any) -> bool:
        return isinstance(value, bool) or not isinstance(value, int)

    @staticmethod
    def _k0604_whole(value: Any) -> bool:
        return isinstance(value, int) and not isinstance(value, bool)

    @staticmethod
    def _k0604_floor_of(spec: Any) -> int:
        low = spec.get('minimum')
        return low if isinstance(low, int) else 1

    def _k0604_props(self, name: Any) -> dict[str, Any]:
        return (self.schemas.get(name) or {}).get('properties') or {}

    @classmethod
    def _k0604_start_value(cls, value: Any, spec: dict[str, Any], paged: bool) -> bool:
        if not cls._k0604_whole(value):
            return False
        if value in (spec.get('minimum'), spec.get('default')):
            return True
        return paged and value == 1 and spec.get('minimum') is None and spec.get('default') is None

    def call_mark(self, name: str, args: dict[str, Any]) -> str:
        props = self._k0604_props(name)
        page_key = self.page_args.get(name)

        def spec_of(key: str) -> dict[str, Any]:
            found = props.get(key)
            return found if isinstance(found, dict) else {}
        plain = lambda value: ' '.join(value.lower().split()) if isinstance(value, str) else value
        ordered = sorted(args)
        return name + _dump({key: plain(args[key]) for key in ordered if not self._k0604_start_value(args[key], spec_of(key), key == page_key)})

    def note_read(self, name: str, args: dict[str, Any], seen: Any) -> None:
        skipped = name in self.page_tools() or name in set(map(self.roles.get, self._K0604_QUIET_ROLES))
        if skipped:
            return None
        self.query_is_new(name, args)
        keep = isinstance(seen, (dict, list)) and not _failed(seen)
        if keep:
            mark = self.call_mark(name, args)
            self.read_calls[mark] = seen
            self.read_args[mark] = (name, dict(args))
        return None

    def query_is_new(self, name: str, args: dict[str, Any]) -> bool:
        mark = _dump(dict(item for item in args.items() if self._k0604_textish(item[1])))
        known = self.page_queries.setdefault(name, set())
        before = len(known)
        known.add(mark)
        return len(known) > before

    def _k0604_one_page_key(self, name: str, args: dict[str, Any], props: dict[str, Any]) -> str | None:
        over: list[str] = []
        for key, value in args.items():
            if self._k0604_whole(value) and key in props:
                over += [key] if value > self._k0604_floor_of(props[key]) else []
        return over[0] if len(over) == 1 else None

    def _k0604_last_page_rows(self, name: str, observation: dict[str, Any]) -> tuple[dict[str, Any], list[Any]] | None:
        shape = self.read_shape(name, observation)
        if not shape or not shape.get('count') or shape.get('next') is None:
            return None
        if observation.get(shape['next']) is not None:
            return None
        rows, count = (observation.get(shape['rows']), observation.get(shape['count']))
        partial = isinstance(rows, list) and isinstance(count, int) and len(rows) < count
        return (shape, rows) if partial else None

    def _k0604_page_one(self, name: str, args: dict[str, Any], key: str, low: int) -> Any:
        faults: list[str] = []
        call = _shape({**args, key: low}, self.schemas.get(name), 'args', faults)
        reply = None if faults else self.act(name, call)
        if reply is None:
            return None
        seen = reply.get('observation')
        self.observe(name, seen)
        return (seen,)

    def _k0604_page_probe(self, name: str, args: dict[str, Any], observation: Any) -> tuple[str, int, str, list[Any]] | None:
        # (page key, first page number, rows field, rows shown) when the call jumped to the last page of a longer search
        if name in self.page_args or not isinstance(observation, dict):
            return None
        props = self._k0604_props(name)
        key = self._k0604_one_page_key(name, args, props)
        if key is None or self.left() <= self.tail() + 4:
            return None
        found = self._k0604_last_page_rows(name, observation)
        if found is None:
            return None
        return (key, self._k0604_floor_of(props[key]), found[0]['rows'], found[1])

    def _k0604_new_page(self, rows_key: str, rows: list[Any], seen: Any, observation: Any) -> bool:
        fresh = seen.get(rows_key) if isinstance(seen, dict) else None
        if not isinstance(fresh, list) or len(fresh) < len(rows):
            return False
        earlier = {ident for ident, _ in self.records_in(seen)}
        return earlier.isdisjoint({ident for ident, _ in self.records_in(observation)})

    @_soft('')
    def last_page_first(self, name: str, args: dict[str, Any], observation: Any) -> str:
        probe = self._k0604_page_probe(name, args, observation)
        if probe is None:
            return ''
        key, low, rows_key, rows = probe
        got = self._k0604_page_one(name, args, key, low)
        if got is None or not self._k0604_new_page(rows_key, rows, got[0], observation):
            return ''
        self.page_args[name] = key
        self.trace.append({'kind': 'page_arg', 'tool': name, 'arg': key})
        return '\n[Cairn] The call above landed on the last page of this search, so {} counts pages here. Here is page {} of that same search:\n'.format(key, low) + self.show(got[0])

    @_soft(False)
    def names_code(self, args: dict[str, Any]) -> bool:
        said = set()
        for value in filter(lambda v: isinstance(v, str), args.values()):
            said.update(_codes(value))
        if not said:
            return False
        marks = list(self.fit_index()['marks'].values())
        known = {code for mark in marks for field in ('codes', 'works') for code in mark.get(field) or []}
        return not said.isdisjoint(known)

    def first_look(self, name: str, args: dict[str, Any], fresh: bool) -> dict[str, Any]:
        key = self.page_args.get(name)
        usable = bool(key) and fresh and isinstance(args.get(key), int)
        if not usable:
            return args
        start = self._k0604_floor_of(self._k0604_props(name).get(key, {}))
        return dict(args, **{key: start})

    @staticmethod
    def _k0604_has_content(observation: dict[str, Any]) -> bool:
        def filled(value: Any) -> bool:
            if isinstance(value, (list, str)):
                return bool(value)
            return isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0
        return any(map(filled, observation.values()))

    def _k0604_short_plan(self, name: str, args: dict[str, Any], observation: Any) -> tuple[str, str, str] | None:
        plan = self.value_template()
        blocked = (lambda: not plan or plan[0] != name, lambda: self.left() <= self.tail() + SHORT_KEEP, lambda: self.finished, lambda: not isinstance(observation, dict))
        if any((rule() for rule in blocked)):
            return None
        field = plan[2]
        text = args.get(field)
        if not isinstance(text, str) or self.records_in(observation) or len(text.split()) < 3:
            return None
        if self._k0604_has_content(observation):
            return None
        return (field, text, ' '.join(list(filter(lambda w: not _codes(w), text.split()))[:2]))

    @_soft('')
    def shorter_search(self, name: str, args: dict[str, Any], observation: Any) -> str:
        found = self._k0604_short_plan(name, args, observation)
        if found is None or not found[2]:
            return ''
        field, text, short = found
        faults: list[str] = []
        loose = dict(filter(lambda kv: self._k0604_textish(kv[1]), dict(args, **{field: short}).items()))
        call = _shape(loose, self.schemas.get(name), 'args', faults)
        reply = self.act(name, call) if not faults else None
        seen = reply.get('observation') if reply is not None else None
        if reply is None:
            return ''
        self.observe(name, seen)
        self.trace.append({'kind': 'shorter', 'from': text, 'to': short, 'rows': len(self.records_in(seen))})
        return '\n[Cairn] No listing carries every one of those words; the same search cut to {!r} gives:\n'.format(short) + self.show(seen)

    @staticmethod
    def _k0604_head_noun(name: str) -> str:
        pieces = (p.split() for p in re.split(Cairn._K0604_SPLIT_NAME, name))
        groups = [g for g in ([w for w in p if re.search('[A-Za-z0-9]', w)] for p in pieces) if g]
        if not groups:
            head = name.split()
        elif len(groups[-1]) >= 2:
            head = groups[-1]
        else:
            head = groups[0]
        return ' '.join(head[-2:] if len(head) > 3 else head)

    @staticmethod
    def _k0604_open_values(musts: list[str], refs: list[str]) -> list[str]:
        raw = (m.split(':', 1)[1].strip() for m in musts if ':' in m and m not in refs)
        return [w for w in raw if w and len(w.split()) <= 3 and not re.search(OPEN_NOT, w, re.I)]

    @staticmethod
    def _k0604_bare_number(values: list[str]) -> str | None:
        for value in values[:2]:
            hit = re.fullmatch(Cairn._K0604_UNIT_ONLY, value.strip().lower())
            if hit and ('.' in hit.group(1) or float(hit.group(1)) >= 10):
                return hit.group(1)
        return None

    def _k0604_open_queries(self, number: int, item: Any) -> list[str]:
        wanted = self._k0604_open_values(item.musts, [need for _, need in self.refs])
        noun = self._k0604_head_noun(item.name)
        lead = [' '.join(wanted[:2] + [noun])] if wanted else []
        queries = list(dict.fromkeys(lead + [noun]))
        bare = self._k0604_bare_number(wanted)
        if bare is not None:
            queries[1:1] = [' '.join([bare, noun])]
            self.trace.append({'kind': 'unitless', 'item': number, 'q': queries[1]})
        return queries

    _K0604_GO_ON, _K0604_ITEM_DONE, _K0604_HALT = (0, 1, 2)

    def _k0604_open_rows(self, tool: str, args: dict[str, Any], seen: Any, query: str, stop_at: int, number: int, shown: list[str]) -> int:
        self.searched = [*self.searched, dict(args)][-8:]
        shown.append(query + ': ' + self.show(seen))
        shown.extend(self.more_rows_for_keys(tool, args, seen, stop_at, number))
        enough = self.rows_of_item(number) >= OPEN_EACH
        return self._K0604_ITEM_DONE if enough else self._K0604_GO_ON

    def _k0604_open_query(self, plan: tuple[str, dict[str, Any], str], number: int, query: str, stop_at: int, shown: list[str]) -> int:
        tool, base, field = plan
        faults: list[str] = []
        args = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
        if faults or self.finished or self.step >= stop_at:
            return self._K0604_ITEM_DONE
        reply = self.act(tool, args)
        if reply is None:
            return self._K0604_HALT
        seen = reply.get('observation')
        self.observe(tool, seen)
        if self.records_in(seen):
            return self._k0604_open_rows(tool, args, seen, query, stop_at, number, shown)
        refused = _failed(seen)
        shown.append(query + ': ' + ('the store refused the call: ' + self.show(seen) if refused else 'no rows'))
        return self._K0604_GO_ON

    def _k0604_open_item(self, plan: tuple[str, dict[str, Any], str], number: int, item: Any, stop_at: int, shown: list[str]) -> bool:
        for query in self._k0604_open_queries(number, item):
            outcome = self._k0604_open_query(plan, number, query, stop_at, shown)
            if outcome != self._K0604_GO_ON:
                return outcome == self._K0604_ITEM_DONE
        return True

    def _k0604_open_widen(self, stop_at: int) -> None:
        start = self.step
        found = list(filter(self.rows_of_item, range(1, len(self.items) + 1)))
        room = lambda: self.step - start < self.max_steps // OPEN_SHARE and stop_at > self.step and not self.finished
        while room():
            if min(map(self.records_of_item, found), default=OPEN_EACH) >= OPEN_EACH:
                return
            had = len(self.full)
            self.widen()
            if len(self.full) == had:
                return

    def _k0604_open_report(self, shown: list[str]) -> str:
        self.env_gap = ENV_GAP
        self.trace.append({'kind': 'first_moves', 'rows': len(self.rows), 'opened': len(self.full)})
        pages = ['read in full: ' + self.page_text(ident, record) for ident, record in self.full.items()]
        proof = self.evidence(list(self.full.values()))
        return '\n'.join([*shown, *pages, *filter(None, [proof])])

    @_soft('')
    def first_moves(self) -> str:
        plan = self.value_template()
        if not plan or self.max_steps < OPEN_MIN_STEPS or len(self.items) < OPEN_ITEMS:
            return ''
        self.env_gap = OPEN_GAP
        shown: list[str] = []
        reserve = self.tail() + self.msgs_free() + OPEN_LATER * len(self.items) + HUNT_KEEP // 2
        stop_at = self.step + self.left() - reserve
        for number, item in enumerate(self.items, 1):
            if not self._k0604_open_item(plan, number, item, stop_at, shown):
                return '\n'.join(shown)
        if self.rows and self.roles.get('ask') and self.msgs_free() > 0:
            self._k0604_open_widen(stop_at)
        return self._k0604_open_report(shown)

    def page_text(self, ident: str, record: dict[str, Any]) -> str:
        block = _fact_block(record) or {}
        flat = dict(((k, v) for k, v in record.items() if not isinstance(v, (dict, list)) and v is not block))
        pieces = (f'{ident}: attributes ', _dump(_clip(block, 120))[:PAGE_ATTR_CHARS], ' | ', _dump(_clip(flat, 200))[:PAGE_REST_CHARS])
        return ''.join(pieces)

    def more_rows_for_keys(self, tool: str, args: dict[str, Any], seen: Any, stop_at: int, number: int) -> list[str]:
        page = self.paging(tool, seen)
        halt = (lambda: not page or page[3] is None, lambda: self.rows_of_item(number) >= OPEN_EACH, lambda: self.finished, lambda: self.step >= stop_at)
        if any((check() for check in halt)):
            return []
        faults: list[str] = []
        call = _shape(dict(args, **{page[2]: page[3]}), self.schemas.get(tool), 'args', faults)
        reply = None if faults else self.act(tool, call)
        if reply is None:
            return []
        extra = reply.get('observation')
        self.observe(tool, extra)
        return ['next page: ' + self.show(extra)]

    def observe(self, name: str, observation: Any) -> str:
        self.absorb(observation)
        lines = self.loose_lines(observation)
        meaning = self.take_note(lines) if lines else ''
        if meaning:
            self.queued.append(f'(seen on {name}) {meaning}')
        return meaning

    def _k0604_compare_setup(self) -> tuple[str, dict[str, Any], str] | None:
        tool = self.roles.get('compare')
        schema = self.schemas.get(tool or '') or {}
        props = schema.get('properties') or {}
        target = next(iter(k for k, v in props.items() if isinstance(v, dict) and 'array' in _kinds(v)), None)
        if not tool or not target:
            return None
        if not all((k == target for k in schema.get('required') or [])) or self.compare_bare():
            return None
        return (tool, schema, target)

    def _k0604_compare_picks(self, cap: int) -> list[str]:
        opened = lambda ids: len([i for i in ids if i in self.full])
        lanes = [[i for i in ids if i not in self.full and i not in self.thin] for ids in sorted(self.item_groups(), key=opened)]
        dealt = [lane[depth] for depth in range(cap) for lane in lanes if depth < len(lane)]
        return dealt[:cap]

    def _k0604_compare_send(self, tool: str, schema: dict[str, Any], target: str, picks: list[str]) -> Any:
        faults: list[str] = []
        args = _shape({target: picks}, schema, 'args', faults)
        return (self.act(tool, args),) if not faults else None

    def _k0604_compare_take(self, tool: str, picks: list[str], seen: Any) -> list[Any]:
        self.observe(tool, seen)
        self.note_view(tool, seen)
        rows = self.records_in(seen)
        if not rows:
            self.compare_bad = min(self.compare_bad or 999, len(picks))
            return rows
        listed = {ident for ident, _ in rows}
        had_facts = self.facts_from.get(tool, False)
        self.facts_from[tool] = had_facts or any(map(_fact_block, (record for _, record in rows)))
        self.compare_ok = max(self.compare_ok, len(rows))
        self.thin.update(filter(lambda i: i in listed and i not in self.full, picks))
        return rows

    def widen(self) -> None:
        setup = self._k0604_compare_setup()
        if setup is None:
            self.widen_singly()
            return
        if self.left() <= 12:
            return
        tool, schema, target = setup
        most = schema['properties'][target].get('maxItems')
        picks = self._k0604_compare_picks(min(most if isinstance(most, int) else 4, self.compare_room()))
        if len(picks) < 2:
            self.fill_facts(picks, 12)
            return
        before = len(self.full)
        sent = self._k0604_compare_send(tool, schema, target, picks)
        if sent is None or sent[0] is None:
            return
        rows = self._k0604_compare_take(tool, picks, sent[0].get('observation'))
        self.trace.append({'kind': 'widen', 'ids': picks, 'opened': len(self.full) - before})
        if rows and self.facts_from.get(tool) is False:
            self.widen_singly()
            return
        retry = len(self.full) == before and len(picks) > 2 and self.left() > 12 and not set(picks[:2]) <= self.thin
        again = self._k0604_compare_send(tool, schema, target, picks[:2]) if retry else None
        if again is None or again[0] is None:
            return
        view = again[0].get('observation')
        self.observe(tool, view)
        self.compare_ok = max(self.compare_ok, len(self.records_in(view)))

    @staticmethod
    def _k0604_words3(text: str) -> set[str]:
        return set(re.findall('[a-z0-9]{3,}', text.lower()))

    def _k0604_single_lane(self, ids: list[str], wanted: set[str], each: int) -> tuple[list[str], int]:
        opened = len([i for i in ids if i in self.full])
        pool = list(filter(lambda i: i not in self.full and i not in self.thin and self.buyable(i), ids))
        if self.brief.get('pick') == 'cheapest':
            pool = sorted(pool, key=lambda i: float('inf') if self.price_of(i) is None else self.price_of(i))
        pool = sorted(pool, key=lambda i: -len(wanted & self._k0604_words3(_dump(self.rows.get(i) or {}))))
        return (pool[:max(0, each - opened)], max(0, 4 - opened))

    @staticmethod
    def _k0604_deal_singles(dealt: list[tuple[list[str], int]], each: int) -> tuple[list[str], list[str]]:
        first = [lane[k] for k in range(4) for lane, head in dealt if k < min(head, len(lane))]
        more = [lane[k] for k in range(each) for lane, head in dealt if head <= k < len(lane)]
        return (first, more)

    def widen_singly(self) -> None:
        tool = self.facts_tool()
        target = self.single_target(tool)
        if not (tool and target):
            return
        wanted: set[str] = set()
        for _, need in self.needs_now():
            wanted |= self._k0604_words3(need.split(':', 1)[-1])
        each = 4 if len(self.items) > 2 else WIDEN_EACH
        dealt = [self._k0604_single_lane(ids, wanted, each) for ids in self.item_groups()]
        first, more = self._k0604_deal_singles(dealt, each)
        cap = max(5, 2 * len(dealt) + 2)
        read = self.fill_facts(first[:cap][:8], 22)
        self.fill_facts((first[cap:] + more)[:max(0, 10 - len(read))], 30)

    def ready_to_ask(self) -> bool:
        covered = lambda: all(map(self.records_of_item, range(1, len(self.items) + 1)))
        refusals = (lambda: self.asked, lambda: not self.roles.get('ask'), lambda: self.msgs_free() <= 0, lambda: self.left() <= 8, lambda: self.clock() > ASK_BY, lambda: self.loop_calls < ASK_TURNS and not covered())
        if any((rule() for rule in refusals)):
            return False
        return len(self.full) >= 3 * len(self.items) + 1 or self.step >= max(8, self.max_steps // 4)

    @staticmethod
    def _k0604_plain_text_keys(props: dict[str, Any]) -> list[str]:
        keys: list[str] = []
        for key, spec in props.items():
            if not isinstance(spec, dict) or 'string' not in _kinds(spec):
                continue
            if 'enum' in spec or 'const' in spec:
                continue
            keys.append(key)
        return keys

    @staticmethod
    def _k0604_nested_slot(props: dict[str, Any], text: str) -> dict[str, Any]:
        for key, spec in ((k, v) for k, v in props.items() if isinstance(v, dict)):
            if 'array' in _kinds(spec):
                return {key: [text]}
            inner = next(iter(k for k, v in (spec.get('properties') or {}).items() if isinstance(v, dict) and 'string' in _kinds(v)), None)
            if inner:
                return {key: {inner: text}}
        return {}

    @staticmethod
    def _k0604_message_slot(props: dict[str, Any], required: list[str], text: str) -> dict[str, Any]:
        texts = Cairn._k0604_plain_text_keys(props)
        pool = [k for k in required if k in texts] or texts
        if not pool:
            return Cairn._k0604_nested_slot(props, text)

        def rank(key: str) -> tuple[bool, bool, Any]:
            snake = _snake(key)
            return (not re.search(NOT_MESSAGE, snake, re.I), bool(re.search(MESSAGE_FIELD, snake, re.I)), props[key].get('maxLength') or 10 ** 6)
        return {max(pool, key=rank): text}

    def message_args(self, text: str) -> dict[str, Any] | None:
        schema = self.schemas.get(self.roles.get('ask') or '') or {}
        props = schema.get('properties') or {}
        required = schema.get('required') or []
        args = self._k0604_message_slot(props, required, text)
        if not args:
            return None
        for key in (k for k in required if k not in args):
            args[key] = _filler(props.get(key) or {})
            if args[key] is None:
                return None
        faults: list[str] = []
        shaped = _shape(args, schema, 'args', faults)
        return shaped if not faults else None

    def _k0604_fresh_lanes(self, count: int) -> None:
        self.lanes = self.plan_lanes(count)
        self.lane_found = dict.fromkeys(self.lanes, 0)
        self.lane_spent = dict.fromkeys(self.lanes, 0)
        self.lane_used = {n: set() for n in self.lanes}

    def _k0604_question_rounds(self, told: list[str]) -> Any:
        while self.msgs_free() > 0 and not self.finished and self.left() > 6 and self.clock() < QUESTION_BY:
            batch = (self.ranked_ask(told) if self.listing else []) or self.ask_next(told)
            if not batch:
                return
            yield from batch

    def _k0604_pointed(self, told: list[str]) -> list[str]:
        return [need for _, need in self.refs if any((need in t for t in told))]

    def _k0604_interview_text(self, sent: list[tuple[int, str, str]], told: list[str], extras: list[str]) -> str:
        blocks = ["Questions Cairn's interviewer put to the shopper (one step per question):"]
        blocks += ['Q: {}\nA: {}'.format(q, a) for _, q, a in sent]
        firm = 'Firm requirements learned from these replies: ' + ('; '.join(told) or 'none') + '. Hold every pick to them, searching again with the new values wherever a pick falls short.'
        pointed = self._k0604_pointed(told)
        if pointed:
            firm += ' Their value is set by a different listing: ' + ' | '.join(pointed) + '. Locate that listing and read its whole page, then read every listing that page points to; the final page gives the value, and an order only counts once all of them have been read.'
        blocks.append(firm)
        blocks += [extra for extra in extras if extra]
        if self.queued:
            blocks.append('[notes seen meanwhile] ' + ' | '.join(self.queued))
            self.queued = []
        return '\n'.join(blocks)

    def interview(self) -> str:
        self.asked = True
        if self.msgs_free() <= 0:
            return ''
        self.widen()
        left = self.msg_limit - self.msg_used
        self._k0604_fresh_lanes(max(left, self.list_cap()) if self.listing else left)
        self.follow_up = []
        told: list[str] = []
        sent = list(self._k0604_question_rounds(told))
        found_items = [n for n, hits in self.lane_found.items() if hits > 0]
        chain = self.early_trail()
        searched = self.value_search(found_items) if found_items else ''
        if told:
            self.version += 1
        return self._k0604_interview_text(sent, told, [chain, searched])

    def _k0604_late_allowed(self) -> bool:
        rules = (lambda: self.late_asked, lambda: not self.roles.get('ask'), lambda: self.msg_used >= self.msg_limit, lambda: any((p['when'] == 'order' and p['messages'] > 0 for p in self.process)), lambda: self.left() < LATE_STEPS, lambda: self.clock() > LATE_BY, lambda: not self.judges())
        return not any((rule() for rule in rules))

    def _k0604_late_text(self, number: int, question: str, answer: str, told: list[str]) -> str:
        self.version += 1
        text = 'Before checkout Cairn put one more question to the shopper (one step):\nQ: {}\nA: {}\nFirm requirements learned from this reply: '.format(question, answer) + '; '.join(told) + '. Nothing has been checked out yet: hold every cart line up to them (searching again with the new values where needed), correct the cart, and only then check out.'
        pointed = self._k0604_pointed(told)
        if pointed:
            text += ' Their value is set by a different listing: ' + ' | '.join(pointed) + '. Locate that listing and read its whole page, then read every listing that page points to; the final page gives the value.'
        searched = self.value_search([number])
        return '\n'.join(filter(None, [text, searched]))

    def late_question(self) -> str:
        if not self._k0604_late_allowed():
            return ''
        self.late_asked = True
        if not self.lanes:
            self._k0604_fresh_lanes(self.list_cap() if self.listing else 1)
        told: list[str] = []
        budget = self.budget
        batch = self.ask_next(told, LATE_STEPS - 2)
        if not batch:
            self.trace.append({'kind': 'late_ask', 'skipped': 'no property left to ask or no message sent'})
            return ''
        if budget != self.budget:
            told.append(f'budget now {self.budget}')
        number, question, answer = batch[0]
        self.trace.append({'kind': 'late_ask', 'q': question, 'a': answer[:200], 'told': told})
        return self._k0604_late_text(number, question, answer, told) if told else ''

    @staticmethod
    def _k0604_free_texts(props: dict[str, Any]) -> list[str]:
        return [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and 'enum' not in v]

    @staticmethod
    def _k0604_worded(args: dict[str, Any], key: str) -> bool:
        return isinstance(args.get(key), str) and bool(re.search('[a-z]', args[key], re.I))

    def _k0604_varied_fields(self, fields: list[str]) -> list[str]:
        cat_key = self.category_key()
        labels = {str(r.get(cat_key) or '').strip().lower() for r in self.rows.values()} - {''} if cat_key else set()

        def varied(key: str) -> bool:
            given = [a.get(key) for a in self.searched]
            if len({str(g) for g in given if g}) < 2:
                return False
            if not any((len(str(g).split()) >= 2 for g in given)):
                return False
            return all((str(g or '').strip().lower() not in labels for g in given))
        return list(filter(varied, fields))

    def _k0604_shelf_words(self) -> set[str]:
        cat_key = self.category_key()
        shelves = {_words(item.shelf or '') for item in self.items} | {_words(item.name) for item in self.items}
        if cat_key:
            shelves |= {_words(str(row.get(cat_key) or '')) for row in self.rows.values()}
        return shelves

    @staticmethod
    def _k0604_shelf_like(value: str, shelves: set[str]) -> bool:
        if _words(value) in shelves:
            return True
        mine = {w for w in _stem(value) if len(w) >= 4}
        return any((mine & {w for w in _stem(s) if len(w) >= 4} for s in shelves if s))

    @staticmethod
    def _k0604_usual(worded: list[dict[str, Any]], key: str) -> tuple[Any] | None:
        used = [_dump(a[key]) for a in worded if key in a]
        if not used:
            return None
        usual = max(used, key=used.count)
        return (next((a[key] for a in worded if key in a and _dump(a[key]) == usual)),)

    def _k0604_kept_args(self, args: dict[str, Any], field: str, props: dict[str, Any], required: list[str]) -> dict[str, Any]:
        enum_of = lambda k: isinstance((props.get(k) or {}).get('enum'), list)
        shelves = self._k0604_shelf_words()

        def stays(key: str, value: Any) -> bool:
            if key == field:
                return False
            if key in required:
                return True
            return enum_of(key) and (not isinstance(value, str) or not self._k0604_shelf_like(value, shelves))
        keep = dict(((k, v) for k, v in args.items() if stays(k, v)))
        worded = [a for a in self.searched if self._k0604_worded(a, field)]
        for key in [k for k in keep if enum_of(k)]:
            found = self._k0604_usual(worded, key)
            if found is not None:
                keep[key] = found[0]
        return keep

    def search_template(self) -> tuple[str, dict[str, Any], str] | None:
        tool = self.roles.get('search')
        schema = self.schemas.get(tool or '') or {}
        props = schema.get('properties') or {}
        texts = self._k0604_free_texts(props)
        named = [k for k in texts if re.search(QUERY_WORDS, _snake(k), re.I)]
        for args in self.searched[::-1]:
            fields = [k for k in named or texts if self._k0604_worded(args, k)]
            fields = fields if named else self._k0604_varied_fields(fields)
            if not fields or not tool:
                continue
            return (tool, self._k0604_kept_args(args, fields[0], props, schema.get('required') or []), fields[0])
        return None

    @staticmethod
    def _k0604_value_pair(need: str, told: list[str]) -> tuple[str, bool] | None:
        value = need.split(':', 1)[1].strip()
        edge = re.search(FLOOR, value, re.I)
        if edge:
            return (edge.group(1).strip(), True) if need in told else None
        if not value or re.search(Cairn._K0604_VAGUE, value, re.I):
            return None
        return (value, need in told)

    def value_words(self, number: int) -> list[tuple[str, bool]]:
        told = self.items[number - 1].told
        pointers = [m for _, m in self.refs]
        mine = (need for n, need in self.needs_now() if n == number and need not in pointers and ':' in need)
        return [pair for pair in (self._k0604_value_pair(need, told) for need in mine) if pair is not None]

    def _k0604_told_template(self, tool: str) -> tuple[str, dict[str, Any], str] | None:
        told = self.brief.get('search_words')
        told = told if isinstance(told, dict) else {}
        said = told.get('field') if isinstance(told.get('field'), str) else None
        fixed = told.get('args') if isinstance(told.get('args'), dict) else {}
        chosen = told.get('tool')
        named_tool = chosen if isinstance(chosen, str) and chosen in self.schemas else tool
        spec = self._k0604_props(named_tool)
        if said not in spec or 'string' not in _kinds(spec[said]) or 'enum' in spec[said]:
            return None
        faults: list[str] = []
        base = _shape({**fixed, said: 'x'}, self.schemas.get(named_tool), 'args', faults)
        if faults:
            return None
        base.pop(said, None)
        return (named_tool, base, said)

    @staticmethod
    def _k0604_mode_of(key: str, options: list[Any], last: dict[str, Any], required: list[str]) -> tuple[str, Any] | None:
        reads = [o for o in options if isinstance(o, str) and re.search(QUERY_WORDS, o, re.I)]
        if len(reads) == 1:
            return (key, reads[0])
        others = [o for o in options if o != last.get(key)]
        if key in required and len(options) == 2 and len(others) == 1:
            return (key, others[0])
        return None

    @staticmethod
    def _k0604_enum_options(props: dict[str, Any]) -> dict[str, list[Any]]:
        enums: dict[str, list[Any]] = {}
        for key, spec in props.items():
            options = spec.get('enum') if isinstance(spec, dict) else None
            if isinstance(options, list) and len(options) >= 2:
                enums[key] = options
        return enums

    def _k0604_guessed_template(self, tool: str) -> tuple[str, dict[str, Any], str] | None:
        schema = self.schemas.get(tool) or {}
        props, required = (schema.get('properties') or {}, schema.get('required') or [])
        last = self.searched[-1] if self.searched else {}
        named = list(filter(lambda k: re.search(QUERY_WORDS, _snake(k), re.I), self._k0604_free_texts(props)))
        enums = self._k0604_enum_options(props)
        modes = list(filter(None, (self._k0604_mode_of(key, options, last, required) for key, options in enums.items())))
        if any((len(named) != 1, len(modes) > 1, bool(enums) and not modes)):
            return None
        field = named[0]
        kept = dict(((k, last[k]) for k in required if k in last and k != field))
        return (tool, {**kept, **dict(modes)}, field)

    def value_template(self) -> tuple[str, dict[str, Any], str] | None:
        plan = self.search_template()
        tool = self.roles.get('search')
        if plan or not tool:
            return plan
        return self._k0604_told_template(tool) or self._k0604_guessed_template(tool)

    @staticmethod
    def _k0604_value_tries(pairs: list[tuple[str, bool]], item_name: str) -> list[list[str]]:
        fresh = [v for v, told in pairs if told]
        lead = [v for v in fresh if len(v.split()) == 1 or re.fullmatch(AMOUNT, v, re.I)]
        values = lead + [v for v, _ in pairs if v not in lead]
        if len(values) < 2:
            return [[values[0], item_name], values] if lead else [values]
        stated = [i for i, v in enumerate(values) if v not in fresh]
        shorter = list(values)
        del shorter[stated[-1] if stated else 0]
        return [values, shorter]

    def _k0604_price_cap(self, found: list[str]) -> Any:
        cap = self.budget
        if not isinstance(cap, (int, float)):
            return None
        prices = list(map(self.price_of, found))
        too_dear = bool(prices) and all((p is not None and p > 10 * cap for p in prices))
        return None if too_dear else cap

    def _k0604_value_rows(self, number: int, item: Any, observation: Any) -> list[str]:
        cat_key = self.category_key()
        found = [ident for ident, _ in self.records_in(observation)]
        cap = self._k0604_price_cap(found)
        label_of = lambda i: str((self.rows.get(i) or {}).get(cat_key) or '')

        def fits(ident: str) -> bool:
            if not self.buyable(ident):
                return False
            if cat_key and not self.owns(item, label_of(ident)):
                return False
            return cap is None or (self.price_of(ident) or 0) <= cap
        rows = list(filter(fits, found))
        home = self.home_label(number)
        return sorted(rows, key=lambda i: _words(label_of(i)) != home) if cat_key and home else rows

    def _k0604_value_try(self, plan: tuple[str, dict[str, Any], str], number: int, item: Any, words: list[str], budget: int, seen: list[str]) -> tuple[int, bool]:
        # (steps spent, done with this item)
        tool, base, field = plan
        faults: list[str] = []
        args = _shape({**base, field: ' '.join(words)}, self.schemas.get(tool), 'args', faults)
        if faults or self.finished:
            return (0, True)
        reply = self.act(tool, args)
        if reply is None:
            return (1, True)
        observation = reply.get('observation')
        self.observe(tool, observation)
        rows = self._k0604_value_rows(number, item, observation)
        seen.append(_dump(args.get(field)) + ': ' + (', '.join(rows[:6]) or 'no row of that kind'))
        if not rows:
            return (1, False)
        unread = [i for i in rows if i not in self.full]
        opened = self.fill_facts(unread[:min(3, budget - 1)], self.tail() + VALUE_KEEP)
        seen.extend(['opened: ' + ' | '.join(opened)[:2400]] if opened else [])
        return (1 + len(opened), True)

    def _k0604_value_item(self, plan: tuple[str, dict[str, Any], str], number: int, budget: int, seen: list[str]) -> int:
        pairs = self.value_words(number)
        item = self.items[number - 1]
        if budget <= 2 or not any((told for _, told in pairs)):
            return budget
        for words in filter(None, self._k0604_value_tries(pairs, item.name)[:2]):
            spent, stop = self._k0604_value_try(plan, number, item, words, budget, seen)
            budget -= spent
            if stop:
                break
        return budget

    def value_search(self, numbers: list[int]) -> str:
        plan = self.value_template()
        if not plan or self.left() < self.tail() + VALUE_ROOM:
            return ''
        seen: list[str] = []
        budget = min(8, self.left() - self.tail() - VALUE_KEEP)
        for number in numbers:
            budget = self._k0604_value_item(plan, number, budget, seen)
        if seen:
            self.trace.append({'kind': 'value_search', 'seen': [line[:200] for line in seen]})
            return "[For each such item Cairn searched all its required values at once, then read the top rows of the matching kind] " + '\n'.join(seen)
        return ''

    def _k0604_label_tally(self, item: Any, pool: dict[str, Any], cat_key: str) -> dict[str, int]:
        counts: dict[str, int] = {}
        for label in (str(record.get(cat_key) or '') for record in pool.values()):
            if label and self.owns(item, label):
                key = _words(label)
                counts[key] = counts.get(key, 0) + 1
        return counts

    def home_label(self, number: int) -> str:
        cat_key = self.category_key()
        if not cat_key:
            return ''
        item = self.items[number - 1]
        for counts in (self._k0604_label_tally(item, pool, cat_key) for pool in (self.full, self.rows)):
            named = next((w for w in map(_words, (item.shelf, item.name)) if w in counts), None)
            if named is not None:
                return named
            if counts:
                return max(counts, key=counts.__getitem__)
        return ''

    def ask_order(self) -> list[int]:
        lead = dict(((n, i) for i, n in enumerate(self.plan_order)))

        def rank(n: int) -> tuple[bool, int, int, int]:
            return (self.lane_found.get(n, 0) > 0, self.lane_spent.get(n, 0), lead.get(n, len(lead)), n)
        return sorted(self.lanes, key=rank)

    def unasked(self, number: int) -> list[str]:
        used = self.lane_used.setdefault(number, set())
        fresh = lambda label: _words(label) not in used and not self.told_about(number, label)
        return list(filter(fresh, self.lanes.get(number) or []))

    @staticmethod
    def _k0604_width(free: int, waiting: int, fresh: int) -> int:
        if free == 1:
            wide = waiting
        elif fresh:
            wide = (fresh + free - 1) // free
        else:
            wide = 1
        return max(1, min(wide, RANK_ITEMS, waiting))

    def message_parts(self) -> list[tuple[int, list[str]]]:
        free = self.msgs_free()
        order = list(filter(self.unasked, self.ask_order()))
        if free <= 0 or not order:
            return []
        width = self._k0604_width(free, len(order), len([n for n in order if not self.lane_spent.get(n, 0)]))
        picked = [self.unasked(n) for n in order[:width]]
        if width == 1:
            return [(order[0], picked[0][:RANK_ALONE])]
        each = max(RANK_EACH, RANK_SPREAD // width)
        rest = [labels[:each] for labels in picked[1:]]
        room = max(each, RANK_SPREAD - sum(map(len, rest)))
        return list(zip(order[:width], [picked[0][:room], *rest]))

    @staticmethod
    def _k0604_or_list(labels: list[str]) -> str:
        if len(labels) == 1:
            return labels[0]
        return ', '.join(labels[:-1]) + ' or ' + labels[-1]

    def parts_text(self, parts: list[tuple[int, list[str]]]) -> str:
        if len(parts) == 1:
            return self.ask_text(*parts[0])
        lead, *rest = parts
        said = ['What {} would you like for the {}'.format(self._k0604_or_list(lead[1]), self.item_said(lead[0]))]
        said += ['what {} for the {}'.format(self._k0604_or_list(labels), self.item_said(number)) for number, labels in rest]
        return ', and '.join(said) + '?'

    def _k0604_fits(self, text: str) -> bool:
        args = self.message_args(text)
        return bool(args) and bool(_says(args, text))

    @staticmethod
    def _k0604_shrinking(parts: list[tuple[int, list[str]]]) -> Any:
        while parts:
            yield parts
            longest = max(range(len(parts)), key=lambda i: (len(parts[i][1]), i))
            if len(parts[longest][1]) > 1:
                parts[longest][1].pop()
            else:
                parts.pop()

    def fit_parts(self, parts: list[tuple[int, list[str]]]) -> tuple[list[tuple[int, list[str]]], str]:
        work = [(number, list(labels)) for number, labels in parts if labels]
        for state in self._k0604_shrinking(work):
            text = self.parts_text(state)
            if self._k0604_fits(text):
                return (state, text)
        return ([], '')

    @staticmethod
    def flagged(heard: dict[str, Any], key: str) -> bool:
        return 1 in [_count(x) for x in _items(heard.get(key))]

    def _k0604_too_long(self, number: int, label: str) -> None:
        self.lane_used.setdefault(number, set()).add(_words(label))
        self.trace.append({'kind': 'ask_too_long', 'item': number, 'label': label})

    def _k0604_fitted_parts(self) -> tuple[list[tuple[int, list[str]]], str] | None:
        tries = 0
        while tries < ASK_TRIES:
            tries += 1
            planned = self.message_parts()
            if not planned:
                return None
            parts, text = self.fit_parts(planned)
            if parts:
                return (parts, text)
            self._k0604_too_long(planned[0][0], planned[0][1][0])
        return None

    def _k0604_heard_round(self, sent: list[tuple[int, str, str]], named: int, drop_free: bool, told: list[str]) -> tuple[dict[str, Any], list[int]]:
        had = list(map(lambda item: len(item.told), self.items))
        heard = self.hear(sent, (LIGHT, HEAVY), named)
        if drop_free:
            heard.pop('free', None)
        self.take_heard(heard, told)
        return (heard, had)

    def _k0604_bump_found(self, had: list[int]) -> None:
        for number in (n for n, (item, size) in enumerate(zip(self.items, had), 1) if len(item.told) > size):
            self.lane_found[number] = self.lane_found.get(number, 0) + 1

    def _k0604_spend(self, numbers: list[int]) -> None:
        for number in numbers:
            self.lane_spent[number] = self.lane_spent.get(number, 0) + 1
        self.list_asks += 1

    def _k0604_list_heard(self, parts: list[tuple[int, list[str]]], text: str, batch: list[tuple[int, str, str]], told: list[str]) -> None:
        self._k0604_spend([number for number, _ in parts])
        named = sum(map(len, (labels for _, labels in parts)))
        heard, had = self._k0604_heard_round([(0, text, batch[0][2])], named, True, told)
        self.place_reply(parts, had, self.flagged(heard, 'crowded'))

    def ranked_ask(self, told: list[str], floor: int=6) -> list[tuple[int, str, str]]:
        self.follow_up = [f for f in self.follow_up if not self.told_about(f[0], f[1][0])]
        fitted = None if self.follow_up else self._k0604_fitted_parts()
        if not fitted:
            return []
        parts, text = fitted
        batch = self.send([(parts[0][0], parts[0][1][0], text)], floor)
        if batch and len(parts) == 1:
            self.finish_ask(*parts[0], False, batch, told)
        elif batch:
            self._k0604_list_heard(parts, text, batch, told)
        return batch

    def _k0604_list_missed(self, parts: list[tuple[int, list[str]]], crowded: bool) -> None:
        if crowded:
            self.listing = False
            self.follow_up.insert(0, (parts[0][0], parts[0][1][:1], False))
            self.trace.append({'kind': 'lists_off', 'item': parts[0][0]})
            return
        for number, labels in parts:
            self.settle(number, labels, False, [], False)
        self.trace.append({'kind': 'list_open', 'parts': parts})

    def place_reply(self, parts: list[tuple[int, list[str]]], had: list[int], crowded: bool) -> None:
        self._k0604_bump_found(had)
        hits = [place for place, part in enumerate(parts) if len(self.items[part[0] - 1].told) > had[part[0] - 1]]
        if not hits:
            self._k0604_list_missed(parts, crowded)
            return
        for number, labels in parts[:hits[0]]:
            self.lane_used.setdefault(number, set()).update(map(_words, labels))
        for number, labels in map(parts.__getitem__, hits):
            heard = self.items[number - 1].told[had[number - 1]:]
            self.settle(number, labels, False, list(heard), False)
        self.trace.append({'kind': 'list_placed', 'parts': parts, 'hits': hits})

    def finish_ask(self, number: int, labels: list[str], shown: bool, batch: list[tuple[int, str, str]], told: list[str]) -> None:
        self._k0604_spend([number])
        heard, had = self._k0604_heard_round(batch, len(labels), len(labels) > 1, told)
        new = [need for item, size in zip(self.items, had) for need in item.told[size:]]
        self._k0604_bump_found(had)
        self.settle(number, labels, shown, new, self.flagged(heard, 'crowded'))

    def list_cap(self) -> int:
        return {1: RANK_DEPTH}.get(len(self.items), RANK_DEPTH_MANY)

    def list_now(self) -> int:
        cap = self.list_cap()
        return cap if cap < RANK_ALONE else RANK_ALONE

    def next_ask(self, lanes: dict[int, list[str]], found: dict[int, int], spent: dict[int, int], used: dict[int, set[str]]) -> tuple[int, list[str]]:
        first = dict(((n, i) for i, n in enumerate(self.plan_order)))
        scarce = self.msg_limit <= SCARCE_MESSAGES and not self.listing

        def rank(n: int) -> tuple[bool, int, int]:
            return (found.get(n, 0) > 0, 0 if scarce else spent.get(n, 0), first.get(n, len(first) + n))
        for number in sorted(lanes, key=rank):
            left = [label for label in lanes[number] if not (_words(label) in used[number] or self.told_about(number, label))]
            if not left:
                continue
            return (number, left[:self.list_now()] if self.listing else left[:1])
        return (0, [])

    def told_about(self, number: int, label: str) -> bool:
        mine = _spelled(label)
        heads = (t.split(':', 1)[0] for t in self.items[number - 1].told)
        return any((_names(mine, _spelled(head)) for head in heads))

    def _k0604_fact_roots(self, number: int) -> dict[str, set[str]]:
        seen: dict[str, set[str]] = {}
        blocks = ((_fact_block(self.full.get(ident) or {}) or {}) for ident in self.item_ids(number))
        for key, value in ((k, v) for block in blocks for k, v in block.items()):
            seen.setdefault(_words(key), set()).update(filter(lambda w: len(w) > 1, _roots(str(value))))
        return seen

    @staticmethod
    def _k0604_alike_ranked(mine: str, seen: dict[str, set[str]]) -> list[str]:
        spread: dict[str, set[str]] = {}
        for name in seen:
            for word in set(name.split()):
                spread.setdefault(word, set()).add(name)
        plain = set(filter(lambda w: len(spread.get(w, ())) <= 2, mine.split()))
        own_values = seen.get(mine, set())

        def score(entry: tuple[int, tuple[str, set[str]]]) -> tuple[int, int, str] | None:
            order, (name, values) = entry
            shared, common = (plain & set(name.split()), own_values & values)
            if not (shared or common):
                return None
            return (-(3 * len(shared) + min(len(common), 3)), order, name)
        others = [entry for entry in enumerate(seen.items()) if entry[1][0] and entry[1][0] != mine]
        ranked = sorted(filter(None, map(score, others)))
        return [name for _, _, name in ranked[:LOOK_ALIKES]]

    def look_alikes(self, number: int, label: str) -> list[str]:
        return self._k0604_alike_ranked(_words(label), self._k0604_fact_roots(number))

    def ask_text(self, number: int, labels: list[str], shown: bool=False) -> str:
        if len(labels) >= 2:
            return 'What {} would you like for the {}?'.format(self._k0604_or_list(labels), self.item_said(number))
        label = labels[0]
        alike = self.apart.get(label, {}).get(number)
        if not alike:
            return self.question(number, label, self.samples(number, label) if shown else None)
        return 'Apart from the {}, which {} would you like for the {}?'.format(' and the '.join(alike), label, self.item_said(number))

    def fit_ask(self, number: int, labels: list[str], shown: bool) -> tuple[list[str], str]:
        drafts = ((labels[:size], self.ask_text(number, labels[:size], shown)) for size in range(len(labels), 0, -1))
        return next(((kept, text) for kept, text in drafts if self._k0604_fits(text)), ([], ''))

    def _k0604_pending(self) -> tuple[int, list[str], bool]:
        self.follow_up = [f for f in self.follow_up if not self.told_about(f[0], f[1][0])]
        if self.follow_up:
            return self.follow_up.pop(0)
        number, labels = self.next_ask(self.lanes, self.lane_found, self.lane_spent, self.lane_used)
        return (number, labels, False)

    def _k0604_pick_question(self) -> tuple[int, list[str], bool, str] | None:
        for _ in range(ASK_TRIES):
            number, labels, shown = self._k0604_pending()
            if not labels:
                return None
            fitted, text = self.fit_ask(number, labels, shown)
            if not fitted and shown:
                fitted, text = self.fit_ask(number, labels, False)
            if fitted:
                return (number, fitted, shown, text)
            self._k0604_too_long(number, labels[0])
        return None

    def ask_next(self, told: list[str], floor: int=6) -> list[tuple[int, str, str]]:
        chosen = self._k0604_pick_question()
        if chosen is None:
            return []
        number, labels, shown, text = chosen
        batch = self.send([(number, labels[0], text)], floor)
        if batch:
            self.finish_ask(number, labels, shown, batch, told)
        return batch or []

    def _k0604_single_retry(self, number: int, labels: list[str], shown: bool) -> tuple[int, list[str], bool] | None:
        if number not in self.one_product and self.name_parts(number):
            self.one_product.add(number)
            self.trace.append({'kind': 'one_product', 'item': number, 'said': self.item_said(number)})
            return (number, labels, shown)
        if self.apart:
            return None
        alike = self.look_alikes(number, labels[0])
        if not alike:
            return None
        self.apart.setdefault(labels[0], {})[number] = alike
        self.trace.append({'kind': 'apart', 'item': number, 'label': labels[0], 'from': alike})
        return (number, labels, False)

    def _k0604_settle_single(self, number: int, labels: list[str], shown: bool, new: list[str], crowded: bool, used: set[str]) -> None:
        used.add(_words(labels[0]))
        if self.listing and crowded:
            self.listing = False
            self.trace.append({'kind': 'lists_off', 'item': number})
        retry = self._k0604_single_retry(number, labels, shown) if crowded and not new else None
        if retry is not None:
            self.follow_up.insert(0, retry)

    @staticmethod
    def _k0604_centred(labels: list[str]) -> list[str]:
        middle = (len(labels) - 1) / 2
        return [labels[i] for i in sorted(range(len(labels)), key=lambda i: (abs(i - middle), i))]

    def _k0604_settle_list(self, number: int, labels: list[str], new: list[str], crowded: bool, used: set[str]) -> None:
        if crowded and not new:
            self.listing = False
            self.trace.append({'kind': 'lists_off', 'item': number})
            self.follow_up.insert(0, (number, labels[:1], False))
            return
        hit = self.answered_label(labels, new) if new else -1
        done = labels[:hit + 1]
        used.update(map(_words, done or labels[:1]))
        misses = self.lane_misses.get(number, 0) + 1 if hit < 0 else 0
        self.lane_misses[number] = misses
        ahead = labels[:0:-1] if hit < 0 else labels[hit + 1:]
        rest = [label for label in self.lanes.get(number) or [] if label not in labels]
        swap = bool(misses) and misses % 2 == 0
        if swap:
            ahead = self._k0604_centred(ahead)
        self.lanes[number] = [*rest, *ahead] if swap else [*ahead, *rest]
        self.trace.append({'kind': 'list_settled', 'item': number, 'done': done, 'next': ahead[:4]})

    def settle(self, number: int, labels: list[str], shown: bool, new: list[str], crowded: bool) -> None:
        used = self.lane_used.setdefault(number, set())
        if len(labels) != 1:
            self._k0604_settle_list(number, labels, new, crowded, used)
            return
        self._k0604_settle_single(number, labels, shown, new, crowded, used)

    def _k0604_value_roots(self) -> dict[str, set[str]]:
        seen: dict[str, set[str]] = {}
        for row in self.key_table():
            seen.setdefault(_words(row[1]), set()).update((w for v in row[3] for w in _roots(v)))
        return seen

    @staticmethod
    def _k0604_best_place(scores: list[int]) -> int | None:
        top = max(scores, default=0)
        return scores.index(top) if top > 0 else None

    def answered_label(self, labels: list[str], new: list[str]) -> int:
        seen = self._k0604_value_roots()

        def place_of(need: str) -> int | None:
            prop, _, value = need.partition(':')
            scores = [len(_spelled(label) & _spelled(prop)) for label in labels]
            if max(scores, default=0) == 0:
                scores = [len(seen.get(_words(label), set()) & _roots(value)) for label in labels]
            return self._k0604_best_place(scores)
        hits = [place for place in map(place_of, new) if place is not None]
        return min(hits, default=-1)

    @staticmethod
    def _k0604_measured(table: list[tuple[str, str, int, list[str]]]) -> dict[str, bool]:
        marks: dict[str, bool] = {}
        for _, key, _, values in table:
            numeric = len([v for v in values if re.match(Cairn._K0604_MEASURE, v)])
            marks[key] = 2 * numeric > len(values)
        return marks

    def lane_keys(self, number: int, table: list[tuple[str, str, int, list[str]]]) -> list[str]:
        settled = [_stem(m.split(':', 1)[0]) for m in self.items[number - 1].musts]
        brief = lambda entry: (entry[0], entry[1], entry[2], len(entry[3]))
        rows = [brief(entry) for entry in table if self.owner_of(entry[0]) == number]
        measured = self._k0604_measured(table)
        if not rows and len(self.items) == 1:
            rows = list(map(brief, table))
        rows = sorted(rows, key=lambda r: (-r[2], measured.get(r[1], False), -r[3]))
        every = [r[1] for r in rows if not any((_names(prop, _stem(r[1])) for prop in settled))]
        keys = [key for key in every if re.search('\\w[ _]models?\\b', key) or not re.search(NOT_PROPERTY, key)]
        broad = lambda key: bool(re.search(CATCH_ALL, key))
        return [k for k in keys if not broad(k)] + list(filter(broad, keys)) + [k for k in every if k not in keys]

    def adopt_labels(self) -> None:
        cat_key = self.category_key()
        if len(self.items) < 2 or not cat_key:
            return
        self.part_shelves()
        labels = {str(record.get(cat_key) or '') for record in self.full.values()} - {''}
        strays = list(filter(lambda label: not self.owner_of(label), labels))
        owned = {self.owner_of(label) for label in labels if label not in self.adopted}
        orphans = [n for n in range(1, len(self.items) + 1) if n not in owned]
        if strays and len(orphans) == 1:
            self.adopted.update(dict.fromkeys(strays, orphans[0]))
            self.trace.append({'kind': 'adopted', 'item': orphans[0], 'labels': strays})

    @staticmethod
    def _k0604_label_score(words: str, long: set[str], item: Any) -> float:
        if words == _words(item.shelf or ''):
            return 3.0
        if words == _words(item.name):
            return 2.0
        mine = _roots(item.shelf or '') | _roots(item.name)
        return len(long & mine) / max(1, len(long | mine))

    def owner_of(self, label: str) -> int:
        if not label:
            return 0
        if label in self.adopted:
            return self.adopted[label]
        memo = (label, len(self.items))
        known = self.owners_seen.get(memo)
        if known is not None:
            return known
        words, long = (_words(label), _roots(label))
        scores = [self._k0604_label_score(words, long, item) for item in self.items]
        top = max(scores, default=0.0)
        best = scores.index(top) + 1 if top > 0.0 else 0
        self.owners_seen[memo] = best
        return best

    def owns(self, item: Item, label: str) -> bool:
        if not label or item not in self.items:
            return False
        return self.owner_of(label) == self.items.index(item) + 1 or _words(label) == _words(item.shelf or '')

    def records_of_item(self, number: int) -> int:
        cat_key = self.category_key()
        item = self.items[number - 1]
        if not cat_key:
            return 0
        return len([record for record in self.full.values() if self.owns(item, str(record.get(cat_key) or '')) and _fact_block(record)])

    def _k0604_key_line(self, index: int, label: str, name: str, carried: int, values: list[str]) -> str:
        bundled = ' [bundles several features: ask it last]' if re.search(CATCH_ALL, name) else ''
        return f'  {index}. {name} (on {carried}): ' + ' | '.join(values) + self.not_stated(label, name, values) + bundled

    def _k0604_plan_prompt(self, count: int, table: list[tuple[str, str, int, list[str]]]) -> str:
        settled = ['item {}: {} - already fixed by the request: {}'.format(n, item.name, '; '.join(item.musts) or 'nothing') for n, item in enumerate(self.items, 1)]
        listing: list[str] = []
        previous = [None] + [row[0] for row in table[:-1]]
        for index, ((label, name, carried, values), before) in enumerate(zip(table, previous), 1):
            listing += [f'category {label!r}:'] if before is None or before != label else []
            listing.append(self._k0604_key_line(index, label, name, carried, values))
        sections = [PLAN.replace('COUNT', str(max(1, count))), 'REQUEST:\n' + self.request, 'ITEMS:\n' + '\n'.join(settled)]
        first = [str(x) for x in _items(self.brief.get('ask_first')) if str(x).strip()]
        if first:
            sections.append('ASK FIRST (the request wants the shopper asked about these):\n' + '\n'.join(first))
        sections.append('ATTRIBUTE KEYS ON OPENED LISTINGS:\n' + ('\n'.join(listing) or '(no listing has been read in full yet)'))
        return '\n\n'.join(sections)

    @staticmethod
    def _k0604_pick_label(pick: dict[str, Any]) -> str:
        head = re.split('\\s+(?:and|or)\\s+|[/,;(]', str(pick.get('label') or ''))[0]
        return head.strip().rstrip('?.')

    def _k0604_read_pick(self, pick: Any) -> tuple[int, str, bool] | None:
        if not isinstance(pick, dict):
            return None
        number = min(max(1, _count(pick.get('item') or 1) or 1), len(self.items))
        label = self._k0604_pick_label(pick)
        if not label or len(label.split()) > 5:
            return None
        return (number, label, bool(str(pick.get('hint') or '').strip()))

    def _k0604_plan_picks(self, plan: dict[str, Any]) -> tuple[dict[int, list[str]], dict[int, set[str]]]:
        lanes: dict[int, list[str]] = dict(((n, []) for n in range(1, len(self.items) + 1)))
        hinted: dict[int, set[str]] = {n: set() for n in lanes}
        for number, label, hint in filter(None, map(self._k0604_read_pick, _items(plan.get('ask')))):
            plain = _words(label)
            if plain not in set(map(_words, lanes[number])):
                lanes[number].append(label)
            if hint:
                hinted[number].add(plain)
                self.plan_order += [] if number in self.plan_order else [number]
        return (lanes, hinted)

    def _k0604_key_shares(self, number: int, table: list[tuple[str, str, int, list[str]]]) -> dict[str, float]:
        read = max(1, self.records_of_item(number))
        own: dict[str, float] = {}
        for label, key, carried, _ in table:
            if self.owner_of(label) != number:
                continue
            own[key] = max(own.get(key, 0.0), carried / read)
        return own

    @staticmethod
    def _k0604_plain_key(text: str) -> str:
        return re.sub('our\\b', 'or', re.sub('(?<=[a-z]{3})s\\b', '', _words(text)))

    @classmethod
    def _k0604_spelled_as(cls, own: dict[str, float], label: str) -> str:
        target = cls._k0604_plain_key(label)
        return next((k for k in own if cls._k0604_plain_key(k) == target), label)

    @staticmethod
    def _k0604_share_of(own: dict[str, float], label: str) -> float:
        plain = _words(label)
        if plain in own:
            return own[plain]
        near = [share for key, share in own.items() if _names(_stem(label), _stem(key)) or _names(_stem(key), _stem(label))]
        return max(near, default=0.0)

    def _k0604_guard_place(self, lane: list[str], key: str, own: dict[str, float], hints: set[str]) -> list[str] | None:
        if _words(key) in map(_words, lane[:3]):
            return None
        weight = own.get(key, 0.0)
        weak = next((i for i, other in enumerate(lane[:3]) if _words(other) not in hints and self._k0604_share_of(own, other) + GUARD_GAP <= weight), None)
        if weak is None and len(lane) >= 3:
            return None
        placed = [other for other in lane if _words(other) != _words(key)]
        if weak is None:
            placed.append(key)
        elif len(self.items) > 1:
            moved = placed[weak]
            placed[weak] = key
            placed.insert(min(3, len(placed)), moved)
        else:
            placed.insert(min(len(placed), weak), key)
        top = set(map(_words, placed[:3]))
        if any((_words(x) in hints and _words(x) not in top for x in lane[:3])):
            return None
        return placed

    def _k0604_build_lane(self, number: int, picks: list[str], hints: set[str], keys: list[str], own: dict[str, float]) -> list[str]:
        lane: list[str] = []
        for pick in picks:
            if _words(self._k0604_spelled_as(own, pick)) not in map(_words, lane):
                lane.append(self._k0604_spelled_as(own, pick))
        guards = [k for k in keys if own.get(k, 0.0) >= GUARD_SHARE and not re.search(CATCH_ALL, k)][:GUARD_KEYS]
        for key in guards:
            lane = self._k0604_guard_place(lane, key, own, hints) or lane
        for key in keys:
            if _words(key) not in map(_words, lane):
                lane.append(key)
        broad = lambda x: bool(re.search(CATCH_ALL, _words(x)))
        return [x for x in lane if not broad(x)] + list(filter(broad, lane))

    def _k0604_lane_for(self, number: int, table: list[tuple[str, str, int, list[str]]], picks: list[str], hinted: set[str]) -> list[str]:
        keys = self.lane_keys(number, table)
        own = self._k0604_key_shares(number, table)
        hints = {_words(self._k0604_spelled_as(own, h)) for h in hinted}
        return self._k0604_build_lane(number, picks, hints, keys, own)

    def plan_lanes(self, count: int) -> dict[int, list[str]]:
        self.adopt_labels()
        table = self.key_table()
        plan = self.ask_json(self._k0604_plan_prompt(count, table), [HEAVY, LIGHT], 3500) or {}
        picks, hinted = self._k0604_plan_picks(plan)
        lanes = {number: self._k0604_lane_for(number, table, chosen, hinted[number]) for number, chosen in picks.items()}
        self.trace.append({'kind': 'plan', 'ask': _clip(plan.get('ask'), 120), 'lanes': {n: v[:8] for n, v in lanes.items()}})
        return lanes
    def name_parts(self, number: int) -> list[str]:
        name = self.items[number - 1].name
        if re.search('\\band\\b', name, re.I) is None:
            return []
        parts = list(filter(None, (p.strip() for p in re.split('\\s*(?:,|\\band\\b)\\s*', name, flags=re.I))))
        if len(parts) < 2:
            return []
        plural = all(re.search('[a-z]{3}(?<![su])s$', p, re.I) for p in parts)
        return parts if plural else []

    def _k0605_likeliest_part(self, item: Item, parts: list[str]) -> str:
        cat_key = self.category_key()
        texts = []
        for row in self.rows.values():
            if cat_key and not self.owns(item, str(row.get(cat_key) or '')):
                continue
            texts.append(_roots(' '.join(str(v) for k, v in row.items() if k != cat_key and isinstance(v, str))))

        def weight(part: str) -> tuple[int, int]:
            root = _roots(part.split()[-1])
            return (len([words for words in texts if root & words]), -parts.index(part))
        return max(parts, key=weight)

    def item_said(self, number: int) -> str:
        item = self.items[number - 1]
        parts = self.name_parts(number)
        if parts and number in self.one_product:
            return self._k0605_likeliest_part(item, parts)
        return re.sub('\\band\\b', 'or', item.name, flags=re.I) if parts else item.name

    def question(self, number: int, label: str, samples: list[str] | None=None) -> str:
        ending = ', for example {} or {}?'.format(samples[0], samples[1]) if samples else '?'
        return ''.join(('What ', label, ' would you like for the ', self.item_said(number), ending))

    def samples(self, number: int, label: str) -> list[str]:
        want = _words(label)
        settled = ' '.join(self.items[number - 1].musts).lower()
        row = next((r for r in self.key_table() if r[1] == want), None)
        if row is None:
            return []
        usable = [v for v in row[3] if v and v not in settled and len(v) <= 30]
        return usable[:2]

    def _k0605_note_reply(self, sent: list[tuple[int, str, str]], number: int, text: str, reply: dict[str, Any]) -> Any:
        self.msg_used += 1
        answer = reply.get('observation')
        words = self.spoken(answer)
        sent.append((number, text, words))
        self.done_log.append(f'step {self.step}: asked the shopper {text!r}; the shopper answered {words[:300]!r} (cart at that point: {self.cart_mark()})')
        self.done_steps.append(self.step)
        self.trace.append({'kind': 'ask', 'q': text, 'a': words[:300]})
        return answer

    def send(self, questions: list[tuple[int, str, str]], floor: int=6) -> list[tuple[int, str, str]]:
        tool = self.roles['ask']
        stops = (lambda: self.finished, lambda: self.left() <= floor, lambda: self.msg_used >= self.msg_limit)
        sent: list[tuple[int, str, str]] = []
        for number, _, text in questions:
            if any(stop() for stop in stops):
                break
            args = self.message_args(text)
            reply = self.act(tool, args) if args else None
            if reply is None:
                break
            answer = self._k0605_note_reply(sent, number, text, reply)
            if isinstance(answer, dict) and answer.get('error'):
                break
        return sent

    def _k0605_slot(self, raw: Any) -> int:
        return min(max(1, _count(raw) or 1), len(self.items))

    def _k0605_take_need(self, entry: dict[str, Any], told: list[str]) -> None:
        need = str(entry.get('need') or '').strip()
        if not need:
            return
        slot = self._k0605_slot(entry.get('item'))
        item = self.items[slot - 1]
        if need not in item.told:
            item.told.append(need)
            told.append(need if len(self.items) < 2 else f'item {slot}: {need}')
        if entry.get('points') is True and (slot, need) not in self.refs:
            self.refs.append((slot, need))

    def _k0605_take_drop(self, entry: dict[str, Any], told: list[str]) -> None:
        if not str(entry.get('property') or '').strip():
            return
        item = self.items[self._k0605_slot(entry.get('item')) - 1]
        gone = _words(str(entry['property']).split(':')[0])
        hit = list(filter(lambda m: m not in item.dropped and _words(m.split(':')[0]) == gone, item.musts + item.told))
        item.dropped.extend(hit)
        told.extend(map('dropped {}'.format, hit))

    def _k0605_take_free(self, entry: dict[str, Any], told: list[str]) -> None:
        if entry.get('property'):
            self.items[self._k0605_slot(entry.get('item')) - 1].free.append(str(entry['property']))

    def take_heard(self, heard: dict[str, Any], told: list[str]) -> None:
        handlers = (('needs', self._k0605_take_need), ('drop', self._k0605_take_drop), ('free', self._k0605_take_free))
        for field, handle in handlers:
            for entry in _items(heard.get(field)):
                if isinstance(entry, dict):
                    handle(entry, told)
        budget = heard.get('budget')
        if type(budget) is not bool and isinstance(budget, (int, float)) and budget > 0:
            self.budget = budget

    def hear(self, sent: list[tuple[int, str, str]], models: tuple[str, ...]=(HEAVY, LIGHT), named: int=1) -> dict[str, Any]:
        # a reply to a list (2+ labels named) is always read: it may ask for one question at a time in words ASK_WORDS lacks
        if named < 2 and self.quiet_reply(sent):
            self.trace.append({'kind': 'quiet_reply', 'a': sent[0][2][:80]})
            return {}
        self.hear_reads += 1
        items = '\n'.join(f'item {n}: {it.name}' for n, it in enumerate(self.items, 1))
        pairs = []
        for i, (n, q, a) in enumerate(sent, 1):
            about = f'on item {n}' if n else 'on more than one item'
            pairs.append(f'{i}. ({about}) Q: {q}\nA: {a}')
        prompt = f"{HEAR}\n\nITEMS IN THE ORDER:\n{items}\n\nASKED AND ANSWERED:\n" + '\n'.join(pairs)
        return self.ask_json(prompt, list(models), 2500) or {}

    def _k0605_vocabulary(self) -> set[str]:
        tokens = lambda text: _spelled(' '.join(re.findall('[A-Za-z0-9]+', text)))
        pool: set[str] = set()
        for item in self.items:
            pool.update(_spelled(item.name), _spelled(item.shelf or ''))
            pool.update(*(tokens(need.split(':', 1)[0]) for need in item.musts + item.told))
        for label, name, _, _ in self.key_table():
            pool.update(_spelled(name), _spelled(label))
        for record in self.full.values():
            for value in (_fact_block(record) or {}).values():
                pool.update(w for w in tokens(str(value)) if len(w) >= QUIET_WORD)
        return pool

    @_soft(False)
    def quiet_reply(self, sent: list[tuple[int, str, str]]) -> bool:
        if self.hear_reads < 1:
            return False
        known = self._k0605_vocabulary()
        tokens = lambda text: _spelled(' '.join(re.findall('[A-Za-z0-9]+', text)))
        filler = '\\b(?:what|which|would|you|like|for|the|please|tell|me|and|or)\\b'

        def lands(question: str, answer: str) -> bool:
            mine = known | tokens(re.sub(filler, ' ', question, flags=re.I))
            said = tokens(answer)
            return bool(re.search('\\d', answer) or said & mine or re.search(ASK_WORDS, answer, re.I))
        return not any(lands(q, a) for _, q, a in sent)

    def _k0605_gate_prompt(self, stage: str, steps: list[dict[str, Any]], tools: list[str]) -> str:
        ordering = stage == 'order'
        blocks = [GATE.replace('STAGE', 'place the order' if ordering else 'end without a purchase'),
                  'REQUEST:\n' + self.request,
                  'STEPS THE REQUEST WANTS DONE NOW:\n' + '\n'.join(f"- {p['step']}" for p in steps),
                  'LEDGER:\n' + self.ledger(),
                  'CART AT THIS MOMENT: ' + self.cart_text()]
        record = [f'{i}. {line}' for i, line in enumerate(self.done_log, 1)]
        blocks.append('RECORD (each message and store call so far, numbered):\n' + ('\n'.join(record) or '(empty so far)'))
        if self.notes:
            blocks.append('NOTES FROM THE STORE:\n' + '\n'.join(self.notes[-4:]))
        blocks.append(f"STILL AVAILABLE: {max(0, self.msg_limit - self.msg_used)} message(s), {self.left()} step(s), one of which the {('order' if ordering else 'ending')} itself uses")
        blocks.append('TOOLS:\n' + '\n'.join(tools))
        return '\n\n'.join(blocks)

    def _k0605_unproven(self, stage: str, steps: list[dict[str, Any]], got: dict[str, Any]) -> list[dict[str, Any]]:
        talk = stage == 'order' and any(p['messages'] > 0 for p in steps)
        if talk:
            proof = {i for i in range(1, len(self.done_log) + 1) if i <= len(self.done_steps) and self.done_steps[i - 1] > self.cart_at}
        else:
            proof = set(range(1, len(self.done_log) + 1))
        missing = []
        for entry in _items(got.get('steps')):
            if not isinstance(entry, dict):
                continue
            if entry.get('done') is True and any((_count(n) or 0) in proof for n in _items(entry.get('lines'))):
                continue
            missing.append(entry)
        return missing

    def _k0605_gate_args(self, call: dict[str, Any], name: str, ending: set[str]) -> tuple[bool, Any]:
        if name not in self.schemas or name in ending:
            return False, None
        if self.left() < 2:
            return False, None
        if name == self.roles.get('ask') and self.msg_used >= self.msg_limit:
            return False, None
        given = call.get('args')
        faults: list[str] = []
        args = _shape(given if isinstance(given, dict) else {}, self.schemas[name], 'args', faults)
        return not faults, args

    def _k0605_gate_run(self, name: str, args: dict[str, Any], said: list[str]) -> bool:
        if name == self.roles.get('ask'):
            text = max(_strings(args), key=len, default='')
            batch = self.send([(1, '', text)], 1) if text else []
            if not batch:
                return False
            self.gate_msgs += 1
            said.append(f'Q: {text}\nA: {batch[0][2]}')
            return True
        reply = self.act(name, args)
        if reply is None:
            return False
        seen = reply.get('observation')
        self.absorb(seen)
        self.done_log.append(f'step {self.step}: called {name} with {_dump(args)}, which returned {self.show(seen)[:300]} (cart at that point: {self.cart_mark()})')
        self.done_steps.append(self.step)
        said.append(f'{name} {_dump(args)} -> {self.show(seen)[:400]}')
        return True

    def _k0605_gate_heard(self, stage: str, got: dict[str, Any], said: list[str]) -> tuple[dict[str, Any] | None, list[str]]:
        told: list[str] = []
        hold = ''
        if said:
            self.take_heard({'needs': got.get('needs')}, told)
            hold = str(got.get('hold') or '').strip()
        raw = got.get('call')
        call = raw if isinstance(raw, dict) else None
        self.trace.append({'kind': 'gate', 'stage': stage, 'call': _clip(call, 200), 'steps': _clip(got.get('steps'), 120), 'hold': hold[:200], 'told': told})
        return call, told + [hold] if hold else told

    def gate(self, stage: str) -> tuple[bool, str]:
        steps = list(filter(lambda p: p['when'] == stage, self.process))
        if not steps or self.finished or not self.gate_due(stage):
            return (True, '')
        ending = {self.roles.get('buy'), self.roles.get('refuse')} - {None}
        tools = []
        for spec in (t['function'] for t in self.tools):
            if spec['name'] in ending:
                continue
            tools.append(f"* {spec['name']} (arguments: {_dump(spec.get('parameters') or {})}): {spec.get('description', '')}")
        said: list[str] = []
        nudged = False
        rounds = 0
        while rounds < GATE_ROUNDS:
            rounds += 1
            got = self.ask_json(self._k0605_gate_prompt(stage, steps, tools), [HEAVY, LIGHT] if nudged else [LIGHT, HEAVY], 3500)
            if got is None:
                break
            call, change = self._k0605_gate_heard(stage, got, said)
            if change:
                self.version += 1
                done = 'Steps the request requires, already done by Cairn before continuing:\n' + '\n'.join(said) + '\n' if said else ''
                return (False, f"{done}The shopper answered with a change to the task: {'; '.join(change)}. Adjust the cart accordingly and then check out again.")
            name = str((call or {}).get('tool') or '')
            unproven = self._k0605_unproven(stage, steps, got)
            can_nudge = not (call or said or nudged) and unproven and self.roles.get('ask') and self.msg_used < self.msg_limit
            if can_nudge and self.left() >= 2:
                nudged = True
                self.trace.append({'kind': 'gate_unproven', 'steps': _clip(unproven, 120)})
                missing = '; '.join(str(e.get('step') or '') for e in unproven)[:200]
                self.done_log.append(f'(note from Cairn: nothing recorded after the cart last changed at step {self.cart_at} shows {missing} done; with {self.msg_limit - self.msg_used} message(s) and {self.left()} steps still available, name the call that does it)')
                self.done_steps.append(-1)
                continue
            if not call:
                self.gate_ok.add((stage, self.cart_mark() + f'#{self.version}'))
                break
            usable, args = self._k0605_gate_args(call, name, ending)
            if not usable or not self._k0605_gate_run(name, args, said):
                break
        if not said:
            return (True, '')
        return (True, 'Steps the request requires, already done by Cairn before continuing:\n' + '\n'.join(said))

    def _k0605_phrases(self, node: Any, depth: int) -> Any:
        if depth > 4:
            return
        if isinstance(node, str):
            if len(node.split()) >= 2:
                yield node
            return
        children = node.values() if isinstance(node, dict) else node if isinstance(node, list) else ()
        for child in children:
            yield from self._k0605_phrases(child, depth + 1)

    def spoken(self, observation: Any) -> str:
        if isinstance(observation, str):
            return observation
        found = list(self._k0605_phrases(observation, 0))
        if not found:
            return _dump(observation)[:400]
        return ' '.join(found)[:800]

    def _k0605_loose_from(self, value: Any) -> list[str]:
        if isinstance(value, str):
            return [value] if len(value.split()) >= 5 else []
        if isinstance(value, list):
            if not value or not all(isinstance(v, str) for v in value):
                return []
            return [v for v in value if len(v.split()) >= 5]
        if not isinstance(value, dict) or self.ident(value, False, 1):
            return []
        return [inner for inner in value.values() if isinstance(inner, str) and len(inner.split()) >= 6]

    def loose_lines(self, observation: Any) -> list[str]:
        if not isinstance(observation, dict) or self.ident(observation):
            return []
        gathered = [text for value in observation.values() for text in self._k0605_loose_from(value)]
        return list(filter(lambda text: text not in self.heard, gathered))

    def _k0605_slot_item(self, entry: dict) -> Any:
        position = max(1, _count(entry.get('item')) or 1)
        return self.items[min(position, len(self.items)) - 1]

    def _k0605_drop_need(self, entry: dict) -> str:
        item = self._k0605_slot_item(entry)
        target = str(entry['need']).strip()
        live = [m for m in item.musts + item.told if m not in item.dropped]
        head = target.split(':')[0]
        match = [m for m in live if m == target] or next(([m] for m in live if _words(m.split(':')[0]) == _words(head)), [])
        item.dropped.extend(match if match else [target])
        return f'dropped {target}'

    def _k0605_add_need(self, entry: dict) -> str:
        item = self._k0605_slot_item(entry)
        need = str(entry['need']).strip()
        if need in item.dropped:
            item.dropped.remove(need)
        if need not in item.musts + item.told:
            item.told.append(need)
        return f'added {need}'

    def take_note(self, lines: list[str]) -> str:
        self.heard.update(lines)
        framing = (NOTE, 'CURRENT ITEMS WITH THEIR REQUIREMENTS:\n' + self.ledger(), 'TEXT OF THE NOTE:\n' + '\n'.join(lines))
        reply = self.ask_json('\n\n'.join(framing), [LIGHT, SPARE], 2500) or {}
        gone = [str(g) for g in _items(reply.get('gone')) if isinstance(g, (str, int))]
        self.unavailable.update(filter(self.rows.__contains__, gone))
        self.note_sold = bool(gone) or reply.get('sold_out') is True
        self.note_named = any(g in self.rows for g in gone)
        if self.note_sold and len(lines) == 1:
            self.sold_lines.update(lines)
        if reply.get('kind') not in (None, 'change'):
            return ''
        changes: list[str] = []
        budget = reply.get('budget')
        moved_budget = isinstance(budget, (int, float)) and not isinstance(budget, bool) and budget > 0 and budget != self.budget
        if moved_budget:
            self.budget = budget
            changes.append(f'budget now {budget}')
        picked = {key: [e for e in _items(reply.get(key)) if isinstance(e, dict) and str(e.get('need') or '').strip()] for key in ('drop', 'add')}
        changes += [self._k0605_drop_need(entry) for entry in picked['drop']]
        changes += [self._k0605_add_need(entry) for entry in picked['add']]
        if gone:
            changes.append('unavailable: ' + ', '.join(gone))
        if reply.get('price_moved') is True:
            changes.append('a price changed')
        summary = str(reply.get('summary') or '').strip()
        reshuffled = picked['drop'] or gone or self.note_sold or moved_budget
        if reshuffled and self.brief.get('pick') == 'cheapest':
            self.wider_held = False
            self.cheaper_marks = set()
        joined = '; '.join(changes)
        if summary or changes:
            self.version += 1
            self.recent = []
            self.notes.append(summary or joined)
        return (f'{summary} ({joined})' if changes else summary).strip()

    def needs_now(self) -> list[tuple[int, str]]:
        return [(number, need) for number, item in enumerate(self.items, 1) for need in item.musts + item.told if need not in item.dropped]

    def _k0605_block_ids(self, observation: Any) -> list[str]:
        found: list[str] = []
        pending: list[tuple[Any, int]] = [(observation, 0)]
        while pending:
            node, depth = pending.pop()
            if depth > 6:
                continue
            if isinstance(node, dict):
                ident = self.ident(node, False, depth)
                if ident and _fact_block(node) and ident not in found:
                    found.append(ident)
                    continue
                children = list(node.values())
            elif isinstance(node, list):
                children = node
            else:
                continue
            pending.extend((child, depth + 1) for child in reversed(children))
        return found

    def _k0605_evidence_line(self, ident: str, needs: list[tuple[int, str]], many: bool) -> str:
        block = _fact_block(self.full.get(ident) or {}) or {}
        pieces = []
        for number, need in needs[:8]:
            prop = need.split(':', 1)[0].strip()
            keys = [f'{k}={str(v)[:80]}' for k, v in block.items() if _names(_stem(prop), _stem(k))]
            if not keys:
                continue
            pieces.append(('(item %d) ' % number if many else '') + f'{prop} -> ' + ', '.join(keys[:3]))
        return f'{ident}: ' + '; '.join(pieces) if pieces else ''

    def evidence(self, observation: Any) -> str:
        ids = self._k0605_block_ids(observation)
        needs = self.needs_now()
        if not (ids and needs):
            return ''
        many = len(self.items) > 1
        rows = [line for line in (self._k0605_evidence_line(ident, needs, many) for ident in ids[:12]) if line]
        if not rows:
            return ''
        return self._K0605_EVIDENCE_LEAD + ' | '.join(rows)

    def _k0605_cart_fresh(self) -> bool:
        return self.cart_view is not None and self.cart_seen_at >= self.cart_at

    def cart_text(self) -> str:
        if not self._k0605_cart_fresh():
            return "cart as tracked from Cairn's own cart calls (listing: units): " + _dump(self.cart_lines)
        return _dump(_clip(self.cart_view, 300))[:3000]

    def _k0605_cart_dicts(self) -> Any:
        pending: list[Any] = [self.cart_view]
        while pending:
            node = pending.pop()
            if isinstance(node, list):
                pending.extend(node)
            elif isinstance(node, dict):
                yield node
                pending.extend(v for v in node.values() if isinstance(v, (dict, list)))

    def held_units(self, ident: str) -> int:
        if self._k0605_cart_fresh():
            for node in self._k0605_cart_dicts():
                if ident not in [v.strip() for v in node.values() if isinstance(v, str)]:
                    continue
                units = [_count(v) for k, v in node.items() if not isinstance(v, str) and _count(v) is not None and re.search('\\b(?:qty|quantity|count|units?)\\b', _words(k))]
                if len(units) == 1:
                    return units[0]
        return self.cart_lines.get(ident, 1)

    def cart_ids(self) -> list[str]:
        if not self._k0605_cart_fresh():
            return list(self.cart_lines)
        dumped = _dump(self.cart_view)
        return list(filter(dumped.__contains__, self.rows))

    def record_of(self, ident: str) -> str:
        record = self.full.get(ident) or self.rows.get(ident)
        if not record:
            return '(no data seen for this listing)'
        return _dump(_clip(record, 400))[:3000]

    def _k0605_price_rank(self, ident: str) -> tuple[bool, float]:
        price = self.price_of(ident)
        return (ident not in self.full, float('inf') if price is None else price)

    def others(self, skip: list[str], limit: int=30) -> str:
        order = self.seen_order[::-1]
        if self.brief.get('pick') == 'cheapest':
            order.sort(key=self._k0605_price_rank)
        stream = iter(order)
        picked: list[str] = []
        while len(picked) < max(limit, 1):
            ident = next((i for i in stream if i not in skip and not self.sold_out(i)), None)
            if ident is None:
                break
            picked.append(_dump(_clip(self.full.get(ident) or self.rows.get(ident), 160))[:900])
        return '\n'.join(picked)

    def _k0605_record_text(self, ident: str) -> str:
        record = self.full.get(ident) or self.rows.get(ident) or {}
        flat = ' '.join(str(v) for v in record.values() if isinstance(v, str))
        nested = '. '.join(f'{k} {v}' for block in record.values() if isinstance(block, dict) for k, v in block.items() if isinstance(v, str))
        return flat + ' ' + nested

    def fit_index(self) -> dict[str, Any]:
        state = (len(self.seen_order), len(self.full), sum(map(len, self.views.values())))
        if self.fit_cached and self.fit_cached[0] == state:
            return self.fit_cached[1]
        marks = {ident: _fit_marks(self._k0605_record_text(ident)) for ident in self.seen_order}
        notes: dict[str, set[str]] = {}
        for part, codes in (pair for mark in marks.values() for pair in mark['also']):
            notes.setdefault(part, set()).update(codes)
        self.fit_cached = (state, {'marks': marks, 'notes': notes})
        return self.fit_cached[1]

    def fit_set(self, ident: str, index: dict[str, Any]) -> set[str]:
        mark = index['marks'].get(ident) or {}
        own = mark.get('own')
        borrowed = index['notes'].get(own, set()) if own else set()
        return set(mark.get('works') or []) | borrowed

    def item_ids(self, number: int) -> list[str]:
        cat_key = self.category_key()
        item = self.items[number - 1]
        if not cat_key:
            return []
        return [i for i in self.seen_order if self.owns(item, str((self.rows.get(i) or {}).get(cat_key) or ''))]

    def _k0605_carrier_families(self, carrier: int, marks: dict[str, Any]) -> set[str] | None:
        rows = self.item_ids(carrier)
        tagged = [i for i in rows if (marks.get(i) or {}).get('fam')]
        families = {f for i in tagged for f in marks[i]['fam']}
        thin = len(tagged) < LINK_ROWS or 2 * len(tagged) < len(rows)
        return None if thin or len(families) > LINK_FAMILIES else families

    def link_system(self, part: int, main: int, index: dict[str, Any]) -> tuple[int, int, set[str]] | None:
        marks = index['marks']
        for carrier, namer in ((part, main), (main, part)):
            families = self._k0605_carrier_families(carrier, marks)
            if families is None:
                continue
            named = [f for i in self.item_ids(namer) for f in (marks.get(i) or {}).get('named') or []]
            if not families.isdisjoint(named):
                return (carrier, namer, families)
        return None

    def link_holds(self, carried: str, namer: str, families: set[str], index: dict[str, Any]) -> bool | None:
        marks = index['marks']
        own = families.intersection((marks.get(carried) or {}).get('fam') or [])
        named = families.intersection((marks.get(namer) or {}).get('named') or [])
        if not own or not named:
            return None
        return not own.isdisjoint(named)

    def _k0605_link_fault(self, carried: str, namer: str, carrier: int, main: int, families: set[str], marks: dict[str, Any]) -> str:
        wanted = families.intersection(marks[namer].get('named') or [])
        same_series = [i for i in self.item_ids(carrier) if set(marks[i].get('fam') or []) & wanted and not self.sold_out(i) and i != carried][:4]
        mine = sorted(families.intersection(marks[carried].get('fam') or []))
        head = f"{carried} belongs to series {', '.join(mine)}, but {namer} needs {', '.join(sorted(wanted))}"
        if same_series:
            return head + f"; listings seen in that series: {', '.join(same_series)}"
        return head + f"; look that series up alongside the item's own terms, or swap to a {self.items[main - 1].name} carrying the series the chosen lines call for"

    def link_faults(self, part: int, main: int, device: str, lines: list[str], index: dict[str, Any]) -> list[str]:
        system = self.link_system(part, main, index)
        if not system:
            return []
        carrier, families = system[0], system[2]
        faults = []
        for line in lines:
            carried, namer = (device, line) if carrier != part else (line, device)
            if self.link_holds(carried, namer, families, index) is False:
                faults.append(self._k0605_link_fault(carried, namer, carrier, main, families, index['marks']))
        return faults

    def series_for(self, number: int) -> list[str]:
        index = self.fit_index()
        marks = index['marks']
        counts: dict[str, int] = {}
        held: list[str] = []
        cart = self.cart_ids()
        for part, main in (pair for pair in self.bound if number in pair):
            system = self.link_system(part, main, index)
            if not system:
                continue
            for i in [i for member in (part, main) for i in self.item_ids(member)]:
                mark = marks.get(i) or {}
                for family in sorted((set(mark.get('fam') or []) | set(mark.get('named') or [])) & system[2]):
                    counts[family] = counts.get(family, 0) + 1
                    if family not in held and i in cart:
                        held.append(family)
        rest = sorted((f for f in counts if f not in held), key=lambda f: (-counts[f], f))
        return (held + rest)[:LINK_SEARCHES]

    def _k0605_request_codes(self) -> list[str]:
        return list(dict.fromkeys(re.findall(FAMILY_CODE, self.request)))

    def code_bind(self) -> None:
        codes = self._k0605_request_codes()
        if not codes:
            return
        coded = [p for p in self._k0605_sentences(self.request) if self._k0605_names_any(p, codes, False)]
        ties = [self._k0605_tied(item, coded) for item in self.items]
        if True not in ties:
            return
        for item in (it for it, tied in zip(self.items, ties) if not tied):
            gone = [m for m in item.musts if self._k0605_names_any(m, codes, True)]
            if not gone:
                continue
            item.musts = [m for m in item.musts if m not in gone]
            self.trace.append({'kind': 'drop_code', 'item': item.name, 'musts': gone})

    def _k0605_tied(self, item: Item, coded: list[str]) -> bool:
        own = _own_roots(item)
        return bool(own) and any(own & _roots(p) for p in coded)

    def family_binds(self) -> dict[int, str]:
        memo = self.fam_bound
        if memo and memo[0] == len(self.items):
            return memo[1]
        codes = self._k0605_request_codes()
        sentences = self._k0605_sentences(self.request)
        picked = ((n, self._k0605_item_code(item, codes, sentences)) for n, item in enumerate(self.items, 1))
        found = {n: code for n, code in picked if code is not None}
        self.fam_bound = (len(self.items), found)
        return found

    def family_text(self, ident: str) -> str:
        records = (self.rows.get(ident) or {}, self.full.get(ident) or {})
        return ' . '.join(bit for record in records for key, value in record.items() if key != self.id_key for bit in self._k0605_bits(value))

    def family_fit(self, ident: str, code: str) -> tuple[int, list[str]]:
        text = self.family_text(ident)
        return _code_fit(text, code)

    def family_rows(self, number: int) -> tuple[list[str], list[str], list[str]]:
        code = self.family_binds().get(number)
        bins: dict[int, list[str]] = {1: [], -1: [], 0: []}
        if code:
            for ident in self.item_ids(number):
                form = self.family_fit(ident, code)[0]
                bins[(form > 0) - (form < 0)].append(ident)
        return (bins[1], bins[-1], bins[0])

    def _k0605_cap(self) -> Any:
        return self.budget if isinstance(self.budget, (int, float)) else None

    def _k0605_price_or_inf(self, ident: str) -> float:
        price = self.price_of(ident)
        return float('inf') if price is None else price

    def family_pick(self, number: int) -> list[str]:
        cap = self._k0605_cap()
        under = (lambda i: True) if cap is None else (lambda i: (self.price_of(i) or 0) <= cap)
        fits = list(filter(lambda i: self.buyable(i) and under(i), self.family_rows(number)[0]))
        fits.sort(key=lambda i: (-self.kin_agree(number, i)[0], self._k0605_price_or_inf(i)))
        return fits

    def seen_names(self, text: str) -> list[str]:
        words = dict.fromkeys(re.findall('\\b[A-Z][a-z]{3,}\\b', text))
        short: set[str] = set()
        for row in self.rows.values():
            short.update(v.strip().lower() for v in row.values() if isinstance(v, str) and len(v.strip()) <= 40)
        return list(filter(lambda w: w.lower() in short, words))

    def stock_said(self, need: str) -> bool:
        if not self.stock_key:
            return False
        return not _roots(need).isdisjoint(_roots(self.stock_key))

    def _k0605_own_needs(self, number: int) -> list[str]:
        return [need for n, need in self.needs_now() if n == number and ':' in need and not self.stock_said(need)]

    def _k0605_ref_value(self, need: str, refs: set[str], same: str) -> str | None:
        value = need.split(':', 1)[1]
        if need not in refs:
            return value
        got = self.ref_values.get(need)
        usable = bool(got) and re.match(same, value, re.I) is not None and not got.startswith('as stated on')
        return got if usable else None

    def record_wants(self, number: int) -> list[set[str]] | None:
        if self.family_binds().get(number):
            return None
        refs = {need for _, need in self.refs}
        resolved = [self._k0605_ref_value(need, refs, '\\s*same\\b') for need in self._k0605_own_needs(number)]
        if None in resolved:
            return None
        flat = (_lead_value(' '.join(v.lower().split())) for v in resolved)
        roots = (_roots(v) for v in flat if not (re.search(OPEN_NOT, v, re.I) or re.search('\\d', v)))
        wants = [r for r in roots if r]
        return wants or None

    def _k0605_affordable(self, ident: str, qty: Any, cap: Any) -> bool:
        price = self.price_of(ident)
        if price is None or not self.buyable(ident):
            return False
        return cap is None or not cap < price * qty

    def record_fits(self, number: int) -> list[str]:
        if self.line_price(number) is not None:
            return []
        wants = self.record_wants(number)
        if not wants:
            return []
        qty = self.items[number - 1].qty
        cap = self._k0605_cap()
        usable = (i for i in self.kind_rows(number) if i in self.full and self._k0605_affordable(i, qty, cap))
        out = [i for i in usable if self._k0605_covers(_roots(self.family_text(i)), wants)]
        return sorted(out, key=lambda i: self.price_of(i) or 0.0)

    def exact_fits(self, number: int) -> list[str]:
        code = self.family_binds().get(number)
        if self.line_price(number) is not None:
            return []
        refs = {need for _, need in self.refs}
        needs = [need for need in self._k0605_own_needs(number) if not (code and code.lower() in need.lower())]
        resolved = [self._k0605_ref_value(need, refs, '\\s*same\\b|\\s*match') for need in needs]
        if any(v is None or re.search('\\d', v) for v in resolved):
            return []
        flat = [_lead_value(' '.join(v.lower().split())) for v in resolved]
        options = (self._k0605_options(v) for v in flat if not re.search(OPEN_NOT, re.sub('\\s+or\\s+', ' ', v), re.I))
        wants = [o for o in options if o]
        if not (wants or code):
            return []
        qty = self.items[number - 1].qty
        cap = self._k0605_cap()
        out = []
        for ident in self.kind_rows(number):
            block = _fact_block(self.full.get(ident) or {})
            if not block or not self._k0605_affordable(ident, qty, cap):
                continue
            if code and self.family_fit(ident, code)[0] <= 0:
                continue
            have = {' '.join(_words(p).split()) for v in block.values() for p in _pieces(v)}
            if all(o & have for o in wants):
                out.append(ident)
        return sorted(out, key=lambda i: self.price_of(i) or 0.0)

    def _k0605_fit_key(self, finder: Any) -> str:
        shown = ((item.name, finder(n)[:RECORD_SHOW]) for n, item in enumerate(self.items, 1))
        return ' | '.join('{}: {}'.format(name, ', '.join('{} ({})'.format(i, self.price_of(i)) for i in fits)) for name, fits in shown if fits)

    def _k0605_mark_note(self, kind: str, key: str) -> None:
        if self.record_last == key:
            return
        self.record_last = key
        self.trace.append({'kind': kind, 'note': key[:300]})

    def exact_note(self) -> str:
        key = self._k0605_fit_key(self.exact_fits)
        if not key:
            return ''
        self._k0605_mark_note('exact', key)
        return self._K0605_EXACT_LEAD + key

    def record_note(self) -> str:
        key = self._k0605_fit_key(self.record_fits)
        if not key:
            return ''
        self._k0605_mark_note('record', key)
        return self._K0605_RECORD_LEAD + key

    def kin_agree(self, number: int, ident: str) -> tuple[int, int]:
        code = (self.family_binds().get(number) or '').lower()
        refs = [need for _, need in self.refs]
        pairs = self._k0605_plain_musts(self.items[number - 1].musts, refs, code)
        wants = [r for r in (_roots(v) for _, v in pairs if not re.search(OPEN_NOT, v, re.I)) if r]
        have = _roots(self.family_text(ident))
        return (len([w for w in wants if w <= have]), len(wants))

    def _k0605_title_of(self, ident: str) -> str:
        return str((self.rows.get(ident) or {}).get(self.title_key() or '') or '')

    def kin_title(self, ident: str) -> str:
        bare = re.sub('[\\[(][^\\])]*\\d[^\\])]*[\\])]', ' ', self._k0605_title_of(ident))
        words = re.findall('[A-Za-z]{3,}', bare)
        return ' '.join(words[:KIN_WORDS])

    def _k0605_halt(self, stop: int, limit: float) -> bool:
        return self.step >= stop or self.clock() > limit or self.finished

    def _k0605_whole(self, number: int, ident: str) -> bool:
        got, need = self.kin_agree(number, ident)
        return got == need

    def _k0605_kin_pool(self, number: int, fits: list[str], ceiling: float) -> list[tuple[int, float, str]]:
        pool = []
        for ident in (i for i in self.item_ids(number) if i not in fits and self.buyable(i)):
            price = self.price_of(ident)
            got, need = self.kin_agree(number, ident)
            thin = bool(need) and (need > 2 * got or not got)
            if price is not None and price < ceiling and not thin:
                pool.append((-got, price, ident))
        return pool

    def kin_sweep(self, plan: tuple[str, dict[str, Any], str], number: int, stop: int, limit: float) -> list[str]:
        if not self.family_binds().get(number):
            return []
        fits = self.family_rows(number)[0]
        priced = [self.price_of(i) for i in fits if self.buyable(i) and self._k0605_whole(number, i)]
        ceiling = min([p for p in priced if p is not None] or [float('inf')])
        named = (self.kin_title(ident) for _, _, ident in sorted(self._k0605_kin_pool(number, fits, ceiling)))
        titles = list(dict.fromkeys(t for t in named if len(t.split()) >= 2 and t.lower() not in self.fam_tried))
        queue = titles[:KIN_TITLES]
        done: list[str] = []
        while queue and not self._k0605_halt(stop, limit):
            title = queue.pop(0)
            done.append(title)
            self.family_walk(plan, title, number, min(stop, self.step + KIN_PAGES), limit, 99)
        return done

    def family_owner(self, ident: str) -> int:
        for number in self.family_binds():
            if ident in self.item_ids(number):
                return number
        return 0

    @_soft('')
    def family_lines(self, ids: list[str]) -> str:
        binds = self.family_binds()
        if not binds:
            return ''
        owned = ((ident, self.family_owner(ident)) for ident in list(dict.fromkeys(ids))[:12])
        parts = ['{}: {}'.format(ident, self._k0605_fit_phrase(*self.family_fit(ident, binds[n]), binds[n])) for ident, n in owned if n]
        if not parts:
            return ''
        return self._K0605_LINES_LEAD + ' | '.join(parts)

    def _k0605_plan_line(self, number: int, code: str) -> str:
        _, other, none = self.family_rows(number)
        good = self.family_pick(number)
        head = 'item {} ({}) must fit {}: '.format(number, self.items[number - 1].name, code)
        if not good:
            return head + 'none of the rows seen so far states a fit ({} name a different code, {} name none)'.format(len(other), len(none))
        return head + ', '.join('{} ({})'.format(i, self.price_of(i)) for i in good[:5]) + ' state a fit'

    @_soft('')
    def family_plan(self) -> str:
        lines = [self._k0605_plan_line(n, code) for n, code in self.family_binds().items()]
        return self._K0605_PLAN_LEAD + ' | '.join(lines) if lines else ''

    def _k0605_code_tail(self, code: str, good: list[str]) -> str:
        if not good:
            return '; no listing of that kind seen so far states a fit to {}: search that kind by its other words and values and read the rows'.format(code)
        return '; listings of that kind already seen whose text covers {}: {}'.format(code, ', '.join('{} ({})'.format(i, self.price_of(i)) for i in good))

    @_soft(list)
    def family_faults(self) -> list[str]:
        cart = self.cart_ids()
        faults = []
        for number, code in self.family_binds().items():
            good = [i for i in self.family_pick(number) if i not in cart][:4]
            mine = [i for i in cart if i in self.item_ids(number)]
            misfits = [(line, said) for line, (form, said) in ((i, self.family_fit(i, code)) for i in mine) if form <= 0]
            name = self.items[number - 1].name
            faults += ['{} ({}) {}'.format(line, name, self._k0605_misfit_phrase(said, code)) + self._k0605_code_tail(code, good) for line, said in misfits]
        return faults

    def family_queries(self, number: int) -> list[str]:
        item = self.items[number - 1]
        code = self.family_binds()[number].lower()
        refs = [need for _, need in self.refs]
        values = self._k0605_short_values(v.strip() for _, v in self._k0605_plain_musts(item.musts, refs, code))
        noun = self._k0605_noun(item.name, slice(-3, None)) or item.name
        lead = [' '.join(values[:2] + [noun])] if values else []
        learned = self.family_words(number, noun)[:FAMILY_LEARN]
        tries = lead + ['{} {}'.format(v, noun) for v in values] + [noun] + ['{} {}'.format(w, noun) for w in learned]
        tidy = dict.fromkeys(' '.join(t.split()) for t in tries)
        return [t for t in tidy if t and t.lower() not in self.fam_tried]

    def _k0605_word_rows(self, number: int, code: str) -> list[tuple[int, set[str]]]:
        cat_key = self.category_key()
        rows = []
        for ident in self.item_ids(number):
            form, said = self.family_fit(ident, code)
            row = self.rows.get(ident) or {}
            text = ' '.join(v for k, v in row.items() if isinstance(v, str) and k not in (cat_key, self.id_key) and len(v) <= TITLE_CHARS and not _code_fit(v, code)[1])
            weight = 2 if form > 0 else (1 if said else 0)
            rows.append((weight, {w.lower() for w in re.findall('[A-Za-z]{4,}', text)}))
        return rows

    def _k0605_facets(self, number: int) -> dict[str, int]:
        facets: dict[str, int] = {}
        blocks = ((_fact_block(self.full.get(ident) or {}) or {}) for ident in self.item_ids(number))
        for value in (v.lower() for block in blocks for v in block.values() if self._k0605_facet_ok(v)):
            facets[value] = facets.get(value, 0) + 1
        return facets

    def family_words(self, number: int, noun: str) -> list[str]:
        code = self.family_binds()[number]
        item = self.items[number - 1]
        skip = _roots(item.shelf or '') | _roots(item.name) | _roots(noun) | {w for q in self.fam_tried for w in _roots(q)}
        rows = self._k0605_word_rows(number, code)
        lift = self._k0605_lift(rows)
        facets = self._k0605_facets(number)
        counts = {w: len([1 for _, words in rows if w in words]) for w in lift}
        ceiling = len(rows) * HUNT_COMMON
        common = [w for w in self._k0605_ranked(counts) if 2 <= counts[w] <= ceiling]
        found = [w for w in self._k0605_ranked(lift) if lift[w] >= 1] + self._k0605_ranked(facets) + common
        return [w for w in dict.fromkeys(found) if _roots(w) and _roots(w).isdisjoint(skip)]

    def _k0605_shaped(self, tool: str, args: dict[str, Any]) -> dict[str, Any] | None:
        faults: list[str] = []
        call = _shape(args, self.schemas.get(tool), 'args', faults)
        return None if faults else call

    def _k0605_fetch(self, tool: str, call: dict[str, Any]) -> tuple[Any, bool, set[str]] | None:
        mark = self.call_mark(tool, call)
        before = set(self.rows)
        if mark in self.read_calls:
            return (self.read_calls[mark], True, before)
        reply = self.act(tool, call)
        if reply is None:
            return None
        seen = reply.get('observation')
        self.observe(tool, seen)
        return (seen, False, before)

    def _k0605_next_page(self, tool: str, call: dict[str, Any], seen: Any) -> dict[str, Any] | None:
        page = self.paging(tool, seen)
        if not page or page[3] is None:
            return None
        return self._k0605_shaped(tool, {**call, page[2]: page[3]})

    def family_walk(self, plan: tuple[str, dict[str, Any], str], query: str, number: int, stop: int, limit: float, enough: int) -> None:
        tool, base, field = plan
        call = self._k0605_shaped(tool, {**base, field: query})
        self.fam_tried.add(query.lower())
        cat_key = self.category_key()
        item = self.items[number - 1]
        belongs = (lambda record: True) if not cat_key else (lambda record: self.owns(item, str(record.get(cat_key) or '')))
        dry = 0
        pages = 0
        while call is not None and pages < FAMILY_PAGES:
            pages += 1
            if self._k0605_halt(stop, limit) or len(self.family_pick(number)) >= enough:
                return
            fetched = self._k0605_fetch(tool, call)
            if fetched is None:
                return
            seen, cached, before = fetched
            mine = [i for i, record in self.records_in(seen) if belongs(record)]
            if not mine:
                return
            stale = not cached and set(mine) <= before
            dry = dry + 1 if stale else 0
            if dry >= FAMILY_DRY:
                return
            call = self._k0605_next_page(tool, call, seen)

    def _k0605_sweep_one(self, plan: tuple[str, dict[str, Any], str], number: int, stop: int, limit: float, enough: int) -> str:
        if len(self.family_pick(number)) >= enough or self.step >= stop:
            return ''
        query = next(iter(self.family_queries(number)), '')
        if query:
            self.family_walk(plan, query, number, stop, limit, enough)
        return query

    def _k0605_sweep_text(self, binds: dict[int, str], start: int, read: list[str]) -> str:
        lines = []
        for number, code in binds.items():
            good = self.family_pick(number)
            listed = '; '.join('{} {} '.format(i, self.price_of(i)) + self._k0605_title_of(i)[:90] for i in good[:5])
            lines.append('item {} ({}, must fit {}): '.format(number, self.items[number - 1].name, code) + (listed if good else 'none of the rows seen so far states a fit'))
        tail = '\nopened in full:\n' + '\n'.join(read) if read else ''
        return "Cairn looked for listings whose own text states a fit to the shopper's code ({} steps): ".format(self.step - start) + ' | '.join(lines) + tail

    @_soft('')
    def family_sweep(self, late: bool=False) -> str:
        binds = self.family_binds()
        plan = self.value_template()
        if not binds or not plan or self.finished:
            return ''
        limit = FAMILY_LATE if late else FAMILY_BY
        keep = self.tail() + FAMILY_KEEP * len(self.items)
        room = min(FAMILY_STEPS // 2 if late else FAMILY_STEPS, self.left() - keep)
        if room < 3 or self.clock() > limit:
            return ''
        enough = FAMILY_ENOUGH * (2 if self.brief.get('pick') == 'cheapest' else 1)
        start = self.step
        spare = min(KIN_SHARE * KIN_PAGES * len(binds), room // 3)
        stop = start + room - spare
        runs: list[str] = []
        while not self._k0605_halt(stop, limit):
            batch = [q for q in [self._k0605_sweep_one(plan, n, stop, limit, enough) for n in binds] if q]
            if not batch:
                break
            runs += batch
        stop += spare
        kin = {}
        for number in binds:
            if self.step < stop and self.clock() <= limit:
                kin[number] = self.kin_sweep(plan, number, stop, limit)
        picks = [i for n in binds for i in self.family_pick(n) if i not in self.full][:FAMILY_OPENS * len(binds)]
        read = self.fill_facts(picks, keep) if picks and self.clock() <= limit else []
        self.trace.append({'kind': 'family_sweep', 'late': late, 'steps': self.step - start, 'queries': runs, 'kin': {n: t for n, t in kin.items() if t}, 'fits': {n: len(self.family_pick(n)) for n in binds}, 'opened': len(read)})
        return self._k0605_sweep_text(binds, start, read)

    def contrast_key(self, text: str) -> str:
        spaced = re.sub('[_\\-]+', ' ', str(text))
        return ' '.join(spaced.lower().split())

    def contrast_facts(self, ident: str) -> dict[str, str]:
        block = _fact_block(self.full.get(ident) or {}) or {}
        return dict((self.contrast_key(k), str(v).lower().strip()) for k, v in block.items() if isinstance(v, str))

    def contrast_needs(self) -> list[tuple[int, str, str]]:
        refs = [need for _, need in self.refs]
        found = ((n, prop, self._k0605_neg_value(value)) for n, item in enumerate(self.items, 1) for prop, value in self._k0605_plain_musts(item.musts, refs, ''))
        return [(n, self.contrast_key(prop), neg) for n, prop, neg in found if neg is not None]

    def contrast_alts(self, number: int, prop: str, value: str) -> list[str]:
        words = prop.split()
        kind = words[-1] if words else ''
        pickers = (lambda facts: [facts.get(prop)], lambda facts: [v for k, v in facts.items() if prop != k and kind and k.split()[-1:] == [kind]])
        counts: dict[str, int] = {}
        for pick in pickers:
            seen = (s for ident in self.item_ids(number) for s in pick(self.contrast_facts(ident)))
            for alt in (s for s in seen if self._k0605_alt_ok(s, value)):
                counts[alt] = counts.get(alt, 0) + 1
            if counts:
                break
        return self._k0605_ranked(counts)[:CONTRAST_ALTS]

    def _k0605_contrast_stop(self, keep: int, cap: int) -> bool:
        return self.finished or self.left() <= keep + CONTRAST_PAGES or self.clock() > FAMILY_BY or cap - self.step < 2

    def _k0605_unread(self, number: int, skip: Any) -> list[str]:
        return [i for i in self.item_ids(number) if skip(i) and i not in self.full and self.buyable(i)]

    def _k0605_contrast_widen(self, plan: tuple[str, dict[str, Any], str], number: int, prop: str, value: str, noun: str, keep: int, cap: int, runs: list[str]) -> tuple[list[str], int]:
        alts = self.contrast_alts(number, prop, value)
        learned = 0
        if not alts and self.left() > keep + CONTRAST_PAGES + CONTRAST_LEARN and cap - self.step >= CONTRAST_FALLBACK:
            unread = self._k0605_unread(number, lambda i: True)[:CONTRAST_LEARN]
            learned = len(self.fill_facts(unread, keep)) if unread else 0
            alts = self.contrast_alts(number, prop, value)
        roomy = self.left() > keep + 2 * CONTRAST_PAGES + CONTRAST_LEARN
        if not alts and roomy and noun.lower() not in self.fam_tried and cap - self.step >= CONTRAST_FALLBACK:
            known = set(self.item_ids(number))
            runs.append(noun)
            self.family_walk(plan, noun, number, min(cap, self.step + CONTRAST_PAGES), FAMILY_BY, 99)
            target = _roots(value)
            unread = self._k0605_unread(number, lambda i: i not in known and not target <= _roots(self.family_text(i)))[:CONTRAST_LEARN]
            learned += len(self.fill_facts(unread, keep)) if unread else 0
            alts = self.contrast_alts(number, prop, value)
        return alts, learned

    def _k0605_contrast_search(self, plan: tuple[str, dict[str, Any], str], number: int, plain: list[str], noun: str, alts: list[str], keep: int, cap: int, runs: list[str]) -> None:
        for alt in alts:
            if self.left() <= keep + CONTRAST_PAGES or cap - self.step < 2:
                return
            query = ' '.join(' '.join(plain[:2] + [alt, noun]).split())
            if query.lower() not in self.fam_tried:
                runs.append(query)
                self.family_walk(plan, query, number, min(cap, self.step + CONTRAST_PAGES), FAMILY_BY, 99)

    def _k0605_contrast_other(self, number: int, prop: str, value: str) -> list[str]:
        target = _roots(value)

        def differs(ident: str) -> bool:
            stated = self.contrast_facts(ident).get(prop)
            return bool(stated) and _roots(stated).isdisjoint(target) and self.buyable(ident) and self._k0605_whole(number, ident)
        return sorted(filter(differs, self.item_ids(number)), key=self._k0605_price_or_inf)

    @_soft('')
    def contrast_pass(self) -> str:
        plan = self.value_template()
        needs = self.contrast_needs()[:CONTRAST_ITEMS]
        if not plan or not needs:
            return ''
        keep = self.tail() + FAMILY_KEEP * len(self.items)
        cap = self.step + int(self.max_steps * CONTRAST_SHARE)
        lines: list[str] = []
        for number, prop, value in needs:
            if self._k0605_contrast_stop(keep, cap):
                break
            item = self.items[number - 1]
            refs = [need for _, need in self.refs]
            plain = self._k0605_short_values((v.strip() for _, v in self._k0605_plain_musts(item.musts, refs, '')), True)
            noun = self._k0605_noun(re.split('[,&;/]| and ', item.name)[0], slice(None, 3)) or item.name
            before = set(self.item_ids(number))
            runs: list[str] = []
            alts, learned = self._k0605_contrast_widen(plan, number, prop, value, noun, keep, cap, runs)
            self._k0605_contrast_search(plan, number, plain, noun, alts, keep, cap, runs)
            fresh = self._k0605_unread(number, lambda i: i not in before)
            fresh = sorted((i for i in fresh if any(_roots(a) <= _roots(self.family_text(i)) for a in alts)), key=self._k0605_price_or_inf)
            opening = fresh and self.left() > keep + 1 and self.step < cap
            read = self.fill_facts(fresh[:max(0, min(CONTRAST_OPENS, cap - self.step))], keep) if opening else []
            other = self._k0605_contrast_other(number, prop, value)
            self.trace.append({'kind': 'contrast', 'item': number, 'prop': prop, 'not': value, 'alts': alts, 'learned': learned, 'queries': runs, 'fresh': fresh[:6], 'other': other[:6]})
            if other:
                shown = ', '.join('{} ({}, {} {})'.format(i, self.price_of(i), prop, self.contrast_facts(i)[prop]) for i in other[:5])
                lines.append('item {} ({}) needs a {} other than {}; opened listings that state a different {}: '.format(number, item.name, prop, value, prop) + shown)
            if read:
                lines.append('opened in full:\n' + '\n'.join(read))
        return 'Cairn looked for listings whose value differs from a "not" requirement: ' + '\n'.join(lines) if lines else ''

    _K0605_EVIDENCE_LEAD = "[evidence: listing fields whose name carries a requirement's property word; a field about some other property (a different part or aspect) settles nothing, and a differently named field can still carry the same property] "
    _K0605_EXACT_LEAD = '[opened listings that carry an attribute value identical to every required value; check their records against the ledger before any further search] '
    _K0605_RECORD_LEAD = '[opened listings whose attributes name every required value; check each against the ledger and put one in the cart before any further search] '
    _K0605_LINES_LEAD = "[fit to the shopper's code, as Cairn read it from each listing's own text] "
    _K0605_PLAN_LEAD = "[code fit: a listing counts as fitting the shopper's code only if its own text names that code, or a version of it with placeholder characters in some positions; a listing naming a different code, or none, does not fit. Many stores return nothing for a search on the code itself, so search with the item's words and values and read the fit from the rows] "
    _K0605_BITS = (
        (str, lambda value: [value]),
        (dict, lambda value: [str(v) for v in value.values() if isinstance(v, (str, int, float))]),
        (list, lambda value: [v for v in value if isinstance(v, str)]),
    )

    @staticmethod
    def _k0605_sentences(text: str) -> list[str]:
        return re.split('(?<=[.!?;])\\s+', text)

    @staticmethod
    def _k0605_names_any(text: str, codes: list[str], fold: bool) -> bool:
        if not fold:
            return any(c in text for c in codes)
        low = text.lower()
        return any(c.lower() in low for c in codes)

    @staticmethod
    def _k0605_item_code(item: Any, codes: list[str], sentences: list[str]) -> str | None:
        own = _roots(item.shelf or '') | _roots(item.name)
        by_must = (c for c in codes if any(c.lower() in m.lower() for m in item.musts))
        by_text = (c for c in codes for part in sentences if c in part and own and own <= _roots(part))
        first = next(by_must, None)
        return first if first is not None else next(by_text, None)

    @staticmethod
    def _k0605_bits(value: Any) -> list[str]:
        return next((take(value) for kind, take in Cairn._K0605_BITS if isinstance(value, kind)), [])

    @staticmethod
    def _k0605_covers(have: Any, wants: list[Any]) -> bool:
        return not any(not w <= have for w in wants)

    @staticmethod
    def _k0605_options(value: str) -> set[str]:
        return {' '.join(_words(o).split()) for o in re.split('\\s+or\\s+|,', value) if _words(o).strip()}

    @staticmethod
    def _k0605_plain_musts(musts: list[str], refs: list[str], code: str) -> list[tuple[str, str]]:
        kept = [m for m in musts if ':' in m and m not in refs and (not code or code not in m.lower())]
        return [tuple(m.split(':', 1)) for m in kept]

    @staticmethod
    def _k0605_short_values(values: Any, negless: bool=False) -> list[str]:
        def short(v: str) -> bool:
            if not v or len(v.split()) > 3 or re.search(OPEN_NOT, v, re.I):
                return False
            if negless and re.match(CONTRAST_NEG, v, re.I):
                return False
            return not _codes(v)
        return list(filter(short, values))

    @staticmethod
    def _k0605_noun(text: str, window: slice) -> str:
        return ' '.join([w for w in re.findall('[A-Za-z]+', text) if _roots(w)][window])

    @staticmethod
    def _k0605_misfit_phrase(said: list[str], code: str) -> str:
        if said:
            return 'names {}, which does not cover {}'.format(', '.join(said[:2]), code)
        return 'states no fit to {}'.format(code)

    @staticmethod
    def _k0605_fit_phrase(form: int, said: list[str], code: str) -> str:
        return 'fits {} (its text says {})'.format(code, said[0]) if form > 0 else Cairn._k0605_misfit_phrase(said, code)

    @staticmethod
    def _k0605_lift(rows: list[tuple[int, set[str]]]) -> dict[str, float]:
        mean = sum(weight for weight, _ in rows) / max(1, len(rows))
        lift: dict[str, float] = {}
        for weight, words in rows:
            for word in words:
                lift[word] = lift.get(word, 0.0) + weight - mean
        return lift

    @staticmethod
    def _k0605_ranked(tally: dict[str, Any]) -> list[str]:
        return sorted(tally, key=lambda w: (-tally[w], w))

    @staticmethod
    def _k0605_facet_ok(value: Any) -> bool:
        return isinstance(value, str) and 0 < len(value) <= 20 and len(value.split()) <= 2

    @staticmethod
    def _k0605_neg_value(value: str) -> str | None:
        hit = re.match(CONTRAST_NEG, value.strip(), re.I)
        if not hit:
            return None
        body = hit.group(1)
        if not 0 < len(body.split()) <= 3 or re.search(OPEN_NOT, body, re.I):
            return None
        return body.strip().lower()

    @staticmethod
    def _k0605_alt_ok(seen: Any, value: str) -> bool:
        if not seen or not 0 < len(seen.split()) <= 3:
            return False
        return _roots(seen).isdisjoint(_roots(value)) and re.search('[a-z]', seen) is not None
    _K0606_RANKED = ('cheapest', 'most', 'least')
    _K0606_PICK_RULE = '\\b(lowest|smallest|least|fewest|highest|largest|biggest|most)\\s+([a-z][a-z ]*?)\\s+of the\\s+(?:\\d+|two|three|four)\\b'
    _K0606_NAME = '(?<![.!?] )(?<!^)\\b[A-Z][a-z]{3,}\\b'

    def _k0606_kin_open(self, binds: Any, plan: Any, keep: Any) -> bool:
        stops = (lambda: not binds, lambda: not plan, lambda: self.finished, lambda: KIN_VIEWS <= self.kin_runs,
                 lambda: self.clock() > FAMILY_LATE, lambda: self.left() <= keep)
        return not any(stop() for stop in stops)

    def _k0606_kin_lead(self, ident: str) -> tuple[int, list[str], str] | None:
        number = self.family_owner(ident)
        if not number or not self.buyable(ident):
            return None
        fits = self.family_rows(number)[0]
        got, need = self.kin_agree(number, ident)
        price = self.price_of(ident)
        if ident in fits or price is None or (need and need > got):
            return None

        def whole(other: str) -> bool:
            if not self.buyable(other):
                return False
            have, want = self.kin_agree(number, other)
            return have == want
        floor = min((p for p in map(self.price_of, filter(whole, fits)) if p is not None), default=float('inf'))
        if price >= floor:
            return None
        title = self.kin_title(ident)
        if len(title.split()) < 2 or title.lower() in self.fam_tried:
            return None
        return number, fits, title

    def _k0606_kin_walk(self, ident: str, binds: Any, plan: Any, number: int, fits: list[str], title: str) -> list[str]:
        self.kin_runs += 1
        self.family_walk(plan, title, number, self.step + KIN_PAGES, FAMILY_LATE, 99)
        new = [i for i in self.family_pick(number) if i not in fits]
        self.trace.append(dict(kind='kin_view', id=ident, q=title, new=new[:4]))
        if not new:
            return []
        shown = ', '.join(f'{i} ({self.price_of(i)})' for i in new[:3])
        return [f'{ident} names no fit for {binds[number]}; listings with the same title that do name one: {shown}']

    @_soft('')
    def kin_view(self, ids: list[str]) -> str:
        binds = self.family_binds()
        plan = self.value_template()
        keep = self.tail() + FAMILY_KEEP * len(self.items) + KIN_PAGES
        if not self._k0606_kin_open(binds, plan, keep):
            return ''
        lines: list[str] = []
        for ident in ids:
            lead = self._k0606_kin_lead(ident)
            if lead is None:
                continue
            lines += self._k0606_kin_walk(ident, binds, plan, *lead)
            if KIN_VIEWS <= self.kin_runs or self.left() <= keep:
                break
        return '[Cairn] ' + ' | '.join(lines) if lines else ''

    def _k0606_family_picks(self, binds: Any) -> dict[int, list[str]]:
        if not all(self.family_pick(n) for n in binds):
            self.family_sweep(late=True)
        return {n: self.family_pick(n) for n in binds}

    def _k0606_picks_affordable(self, picks: dict[int, list[str]]) -> bool:
        if not all(picks.values()):
            return False
        if not isinstance(self.budget, (int, float)):
            return True
        floor = sum((self.price_of(p[0]) or 0) * self.items[n - 1].qty for n, p in picks.items() if p)
        return not self.budget < floor

    @_soft('')
    def family_nudge(self) -> str:
        binds = self.family_binds()
        if not binds or self.fam_nudged:
            return ''
        self.fam_nudged = True
        picks = self._k0606_family_picks(binds)
        if not self._k0606_picks_affordable(picks):
            return ''
        self.trace.append(dict(kind='family_nudge', picks={n: p[:4] for n, p in picks.items()}))
        rows = (f"item {n} ({self.items[n - 1].name}): {', '.join('{} ({})'.format(i, self.price_of(i)) for i in p[:4])}" for n, p in picks.items())
        return f"Every item that has to match the shopper's code already has seen listings stating that fit: {'; '.join(rows)}. Open any you still need to read, cart one line per item where it also meets its other requirements, then check out; finish without buying only if some item truly has no listing that meets all of them."

    def _k0606_code_faults(self, part: int, device: str, lines: list[str], cart: list[str], index: dict[str, Any]) -> list[str]:
        marks = index['marks']
        codes = set(marks.get(device, {}).get('codes') or [])
        if not codes:
            return []

        def hits(pool: Any) -> bool:
            return any(_code_hit(p, c) for p in pool for c in codes)

        def covers(i: str) -> bool:
            return hits(self.fit_set(i, index)) and not hits(set(marks.get(i, {}).get('bars') or []))
        out: list[str] = []
        for line in lines:
            fits = self.fit_set(line, index)
            if not fits or covers(line):
                continue
            good = [i for i in self.item_ids(part) if covers(i) and not self.sold_out(i) and i not in cart][:4]
            head = f"{line} ({self.items[part - 1].name}) is listed for {', '.join(sorted(fits)[:4])}, which leaves out {device} ({', '.join(sorted(codes))})"
            tail = f"; parts of that kind already seen that suit it: {', '.join(good)}" if good else '; none of the seen parts of this kind matches that device, so hunt for one or pick another device: ' + self.fit_plan(short=True)
            out.append(head + tail)
        return out

    def fit_faults(self) -> list[str]:
        if not self.bound:
            return []
        index = self.fit_index()
        cart = self.cart_ids()
        faults: list[str] = []
        for part, main in self.bound:
            devices, parts = ([i for i in cart if i in pool] for pool in (self.item_ids(main), self.item_ids(part)))
            if not parts or len(devices) != 1:
                continue
            faults += self.link_faults(part, main, devices[0], parts, index) or self._k0606_code_faults(part, devices[0], parts, cart, index)
        return faults

    def _k0606_code_events(self, main: int, parts: list[int], index: dict[str, Any]) -> Any:
        for p in parts:
            for i in self.item_ids(p):
                if not self.sold_out(i):
                    yield from ((code, p) for code in sorted(self.fit_set(i, index)))
        for p in parts:
            system = self.link_system(p, main, index)
            if not system or system[0] != p:
                continue
            for i in self.item_ids(p):
                if not self.sold_out(i):
                    yield from ((code, p) for code in sorted(set((index['marks'].get(i) or {}).get('fam') or []) & system[2]))

    def _k0606_plan_line(self, main: int, parts: list[int], index: dict[str, Any]) -> str:
        events = list(self._k0606_code_events(main, parts, index))
        tally = {code: {p: events.count((code, p)) for p in dict.fromkeys(q for c, q in events if c == code)} for code in dict.fromkeys(c for c, _ in events)}
        ranked = sorted(tally.items(), key=lambda kv: (-len(kv[1]), -sum(kv[1].values())))[:6]
        marks = index['marks']

        def seen_devices(code: str) -> list[str]:
            return [i for i in self.item_ids(main) if code in ((marks.get(i) or {}).get('named') or []) or any(_code_hit(code, c) for c in marks.get(i, {}).get('codes') or [])][:2]
        devices = {code: seen_devices(code) for code, _ in ranked}
        chunks = []
        for code, per in ranked:
            counted = ', '.join(f'{n} {self.items[p - 1].name}' for p, n in sorted(per.items()))
            shown = f" (matching device listings: {', '.join(devices[code])})" if devices[code] else ' (no matching device listing yet)'
            chunks.append(f'{code}: {counted}{shown}')
        return '; '.join(chunks)

    def fit_plan(self, short: bool=False) -> str:
        if not self.bound:
            return ''
        index = self.fit_index()
        lines = []
        for main in sorted({m for _, m in self.bound}):
            parts = [p for p, m in self.bound if m == main]
            text = self._k0606_plan_line(main, parts, index)
            if text:
                lines.append(f"part codes across the {self.items[main - 1].name} candidates' parts -> {text}")
            sets = self.cheapest_sets(main, parts, index) if self.brief.get('pick') == 'cheapest' else ''
            if sets:
                lines.append(sets)
        if not lines:
            return ''
        body = ' | '.join(lines)
        if short:
            return body
        return "[fit plan: try one search that pairs a code or series with the item's words; if it returns nothing, list the device category and check the codes printed on its rows. Matching rule: the part's text carries the device's model code (or any other name the device sells under), or the device's text carries the series of the part's code] " + body

    def _k0606_first_fit(self, shelf: list[Any], codes: list[str], system: Any, part: int, device: str, index: dict[str, Any]) -> Any:
        linked = bool(system) and system[0] == part
        for _, i, fits, bars in shelf:
            coded = any(_code_hit(p, c) for p in fits for c in codes) and not any(_code_hit(p, c) for p in bars for c in codes)
            if coded or (linked and self.link_holds(i, device, system[2], index) is True):
                return i
        return None

    def _k0606_shelf(self, part: int, index: dict[str, Any]) -> list[Any]:
        stock = [(self.price_of(i), i, self.fit_set(i, index), index['marks'].get(i, {}).get('bars') or []) for i in self.item_ids(part) if self.price_of(i) is not None and self.buyable(i)]
        return sorted(stock, key=lambda o: (o[0], o[1]))

    @_soft('')
    def cheapest_sets(self, main: int, parts: list[int], index: dict[str, Any]) -> str:
        systems = {part: self.link_system(part, main, index) for part in parts}
        shelves = {part: self._k0606_shelf(part, index) for part in parts}
        options = []
        for device in self.item_ids(main):
            mark = index['marks'].get(device, {})
            codes = mark.get('codes') or []
            price = self.price_of(device)
            if price is None or not (codes or mark.get('named')) or not self.buyable(device):
                continue
            total, picks = price * self.items[main - 1].qty, [device]
            for part in parts:
                fitting = self._k0606_first_fit(shelves[part], codes, systems[part], part, device, index)
                if not fitting:
                    break
                picks.append(fitting)
                total += (self.price_of(fitting) or 0.0) * self.items[part - 1].qty
            else:
                options.append((total, picks))
        if not options:
            return ''
        ordered = sorted(options, key=lambda o: o[0])[:SET_SHOWN]
        return 'cheapest full sets seen so far (requirements still unchecked): ' + '; '.join(f"{' + '.join(p)} = {t:g}" for t, p in ordered)

    def planned_basket(self, lead: str) -> list[str]:
        cat_key = self.category_key()
        if not cat_key or len(self.items) < 2:
            return [lead]

        def kind(ident: str) -> str:
            return str((self.rows.get(ident) or {}).get(cat_key) or '')
        lead_kind = kind(lead)
        open_items = [item for item in self.items if not self.owns(item, lead_kind)]
        spare = [i for i in dict.fromkeys(self.cart_ids() + self.built) if i != lead and not self.sold_out(i) and i not in self.dropped]
        picks = (next((i for i in spare if self.owns(item, kind(i))), None) for item in open_items)
        return [lead, *filter(None, picks)]

    @staticmethod
    def _k0606_labels(records: Any, key: str) -> list[str]:
        return [str((record or {}).get(key) or '') for record in records]

    def missing_items(self) -> list[int]:
        cat_key = self.category_key()
        carted = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        if not cat_key or len(carted) >= len(self.items):
            return []
        pools = (self._k0606_labels(self.rows.values(), cat_key), self._k0606_labels(map(self.rows.get, carted), cat_key))
        verdicts = ((n, [any(self.owns(item, label) for label in pool) for pool in pools]) for n, item in enumerate(self.items, 1))
        return [n for n, (listed, carried) in verdicts if listed and not carried]

    @staticmethod
    def _k0606_need_on_record(need: str, facts: dict) -> bool:
        def bag(text: str) -> set:
            return set(re.sub('[,/;|]', ' ', _words(text)).split())
        prop, _, value = need.partition(':')
        wanted = bag(value)
        hedges = {'not', 'no', 'least', 'most', 'under', 'over', 'unlike', 'different', 'min', 'max', 'minimum', 'maximum'}
        if not wanted or not wanted.isdisjoint(hedges):
            return False
        return any(_names(_spelled(prop), _spelled(key)) and wanted <= bag(str(held)) for key, held in facts.items())

    def states_needs(self, ident: str, number: int) -> bool:
        facts = _fact_block(self.full.get(ident) or {}) or {}
        return all(self._k0606_need_on_record(need, facts) for owner, need in self.needs_now() if owner == number)

    def _k0606_cart_step(self, tool: str, raw: dict[str, Any], strict: bool) -> tuple[dict[str, Any], Any] | None:
        faults: list[str] = []
        args = _shape(raw, self.schemas.get(tool), 'args', faults)
        if faults:
            return None
        reply = self.act(tool, args)
        if reply is None or (strict and self.finished):
            return None
        self.note_cart(tool, args)
        return args, reply

    def _k0606_short_pick(self, number: int, qty: int, bound: set) -> str | None:
        def price(ident: str) -> float:
            return self.price_of(ident) or 0.0
        ok = sorted((i for i in self.item_ids(number) if i in self.full and i not in self.cart_lines and self.buyable(i) and self.price_of(i) is not None and self.states_needs(i, number)), key=price)
        if not ok or number in bound:
            return None
        choice = ok[0]
        if not choice or not isinstance(self.budget, (int, float)):
            return choice
        each = self.brief.get('budget_scope') == 'each'
        carried = 0.0 if each else sum(price(i) * (self.held_units(i) or 0) for i in self.cart_ids())
        return None if price(choice) * (1 if each else qty) + carried > self.budget + 1e-09 else choice

    def fill_short_cart(self) -> bool:
        tool = self.roles.get('cart') or ''
        bound = set().union(*self.bound)
        for number in self.missing_items():
            qty = self.items[number - 1].qty
            choice = self._k0606_short_pick(number, qty, bound)
            if not choice:
                return False
            keep = {i: self.cart_lines[i] for i in self.cart_ids() if i in self.cart_lines}
            calls = self.cart_calls({**keep, choice: qty}, [])
            if not calls or self.left() < len(calls) + 1:
                return False
            if not all(self._k0606_cart_step(tool, raw, False) is not None for raw in calls):
                return False
            self.trace.append(dict(kind='filled_line', item=number, line=choice))
        return True

    def _k0606_lone_label(self, item: Any, labels: list[str]) -> str:
        root = _roots(item.name)
        if not root or not item.shelf.strip():
            return ''
        shelf = _words(item.shelf)
        others = [o for o in self.items if o is not item]
        if all(_words(o.shelf) != shelf for o in others) or any(_roots(o.name) == root for o in others):
            return ''
        hits = [lab for lab in labels if _roots(lab) == root and _words(lab) != shelf]
        if len(hits) != 1 or any(_words(o.shelf) == _words(hits[0]) for o in self.items):
            return ''
        return hits[0]

    def part_shelves(self) -> None:
        cat_key = self.category_key()
        labels: list[str] = []
        if cat_key:
            found = {str(row.get(cat_key) or '').strip() for row in self.rows.values()}
            found.discard('')
            labels = sorted(found)
        shifted = 0
        for item in self.items:
            target = self._k0606_lone_label(item, labels)
            if not target:
                continue
            self.trace.append({'kind': 'shelf_parted', 'item': item.name, 'from': item.shelf, 'to': target})
            item.shelf = target
            shifted += 1
        if shifted:
            self.owners_seen = {}
            self.fit_cached = None

    def fuller_label(self, number: int, label: str) -> str:
        cat_key = self.category_key()
        item = self.items[number - 1]
        root = _roots(item.name)
        given = _roots(label)
        if len(root) < 2 or root <= given or not cat_key:
            return ''
        if item.shelf and given == _roots(item.shelf):
            return ''
        for name in sorted({str(r.get(cat_key) or '') for r in self.rows.values()}):
            if name and root <= _roots(name):
                return name
        return ''

    def named_label(self, number: int, label: str) -> str:
        wanted = _words(self.items[number - 1].shelf or '')
        cat_key = self.category_key()
        if not (wanted and cat_key) or wanted == _words(label):
            return ''
        for row in self.rows.values():
            if _words(str(row.get(cat_key) or '')) == wanted:
                return str(row.get(cat_key))
        return ''

    @staticmethod
    def _k0606_closed_options(need: str, refs: set[str]) -> tuple[str, list[str]] | None:
        if ':' not in need or need in refs:
            return None
        head, _, tail = need.partition(':')
        value = tail.strip().lower()
        if re.search('\\d', value) or re.search(OPEN_NOT, re.sub('\\s+or\\s+', ' ', value), re.I):
            return None
        options = [' '.join(_words(o).split()) for o in re.split('\\s+or\\s+', value) if _words(o).strip()]
        return (head, options) if len(options) >= 2 else None

    @staticmethod
    def _k0606_off_keys(block: dict[str, Any], prop: str, options: list[str]) -> list[str]:
        def strays(key: str) -> bool:
            have = ' '.join(_words(str(block[key])).split())
            return bool(have) and have not in options and any(f' {o} ' in f' {have} ' for o in options)
        return [k for k in block if _roots(k) & _roots(prop) and strays(k)]

    def closed_faults(self, ids: list[str], owner: dict[str, list[int]]) -> list[str]:
        out: list[str] = []
        refs = {need for _, need in self.refs}
        better = set(self.better_seen[1]) if self.better_seen else set()
        for i in (i for i in ids if i not in self.closed_named and i not in better):
            block = _fact_block(self.full.get(i) or {}) or {}
            lists = (got for n in owner.get(i) or [] for need in self.items[n - 1].musts for got in [self._k0606_closed_options(need, refs)] if got)
            hits = [(k, options) for prop, options in lists for k in self._k0606_off_keys(block, prop, options)]
            if hits:
                self.closed_named.add(i)
            out += [f"{i} has {k} = '{block[k]}', and that is not one of the allowed values ({', '.join(options)}): when a requirement lists options the listing must carry one of them exactly, so swap this line out unless the store shows one of those values for it" for k, options in hits]
        return out

    def _k0606_item_faults(self, ids: list[str], label: dict[str, str], known: set[int], owner: dict[str, list[int]]) -> list[str]:
        out: list[str] = []
        for n, item in enumerate(self.items, 1):
            if n not in known:
                continue
            lines = [i for i in ids if n in owner[i]]
            solo = sum(owner[i] == [n] for i in lines)
            if not lines:
                out.append(f'the cart holds no line for item {n} ({item.name})')
            elif solo > 1:
                out.append(f"item {n} ({item.name}) is split over {len(lines)} lines ({', '.join(lines)}); leave just one")
            for i in lines:
                out += self._k0606_line_notes(i, n, item, owner, label[i])
        return out

    def _k0606_line_notes(self, ident: str, n: int, item: Any, owner: dict[str, list[int]], label: str) -> list[str]:
        notes = []
        have = self.held_units(ident)
        if owner[ident] == [n] and item.qty != have:
            notes.append(f'{ident} is held at {have} unit(s), while item {n} ({item.name}) calls for {item.qty}')
        fuller = self.fuller_label(n, label) or self.named_label(n, label)
        if fuller:
            notes.append(f'{ident} comes from the {label} shelf, yet the store label {fuller} spells out item {n} ({item.name}) completely: pick that line from there instead')
        return notes

    def _k0606_budget_faults(self, ids: list[str]) -> list[str]:
        prices = {i: self.price_of(i) for i in ids}
        limit = self.budget
        if not isinstance(limit, (int, float)) or any(p is None for p in prices.values()):
            return []
        if self.brief.get('budget_scope') == 'each':
            return [f'{i} is priced {prices[i]:g}, above the per-item cap of {limit:g}' for i in ids if limit < prices[i] <= 10 * limit]
        total = sum(prices[i] * self.held_units(i) for i in ids)
        return [f'the cart totals {total:g}, above the {limit:g} budget'] if limit + 1e-09 < total <= 10 * limit else []

    def line_faults(self) -> list[str]:
        self.adopt_labels()
        cat_key = self.category_key()
        ids = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        if not (ids and cat_key):
            return []
        label = {i: str((self.rows.get(i) or {}).get(cat_key) or '') for i in ids}
        numbered = list(enumerate(self.items, 1))
        shelf_labels = [str(r.get(cat_key) or '') for r in self.rows.values()]
        known = {n for n, item in numbered if any(self.owns(item, text) for text in shelf_labels)}
        owner = {i: [n for n, item in numbered if self.owns(item, label[i])] for i in ids}
        everything = len(self.items) == len(known)
        stages = (lambda: self._k0606_item_faults(ids, label, known, owner),
                  lambda: [f"{i} ({label[i] or 'unknown kind'}) matches none of the kinds the shopper wants: remove it" for i in ids if everything and not owner[i]],
                  lambda: self.closed_faults(ids, owner),
                  lambda: [f'{i} can no longer be bought (sold out)' for i in ids if self.sold_out(i)],
                  lambda: self._k0606_budget_faults(ids))
        return [fault for stage in stages for fault in stage()]

    def _k0606_sole_line(self, item: Any, kind: Any) -> bool:
        return sum(1 for i in self.cart_ids() if (self.cart_lines.get(i, 1) or 0) > 0 and self.owns(item, kind(i))) == 1

    def count_fixes(self) -> list[tuple[str, int, int]]:
        cat_key = self.category_key()
        if not cat_key:
            return []

        def kind(ident: str) -> str:
            return str((self.rows.get(ident) or {}).get(cat_key) or '')

        def single(ident: str) -> Any:
            owners = [n for n, item in enumerate(self.items, 1) if self.owns(item, kind(ident))]
            return self.items[owners[0] - 1] if len(owners) == 1 else None
        rows = ((ident, self.held_units(ident) or 0, single(ident)) for ident in self.cart_ids())
        return [(ident, have, item.qty) for ident, have, item in rows if have > 0 and item is not None and self._k0606_sole_line(item, kind) and have != item.qty and not self.sold_out(ident)]

    def _k0606_recount_asks(self, wrong: list[tuple[str, int, int]]) -> list[tuple[int, int]]:
        cat_key = self.category_key()

        def owner(ident: str) -> Any:
            label = str((self.rows.get(ident) or {}).get(cat_key) or '') if cat_key else ''
            return next((n for n, item in enumerate(self.items, 1) if self.owns(item, label)), None)
        found = ((owner(ident), have, want) for ident, have, want in wrong)
        return [(number, have) for number, have, want in found if number and have and want != have]

    def _k0606_recount_apply(self, got: dict[str, Any], asks: list[tuple[int, int]]) -> list[tuple[int, int, int]]:
        units = got.get('units')
        table = units if isinstance(units, dict) else {}
        changed = []
        for number, have in asks:
            said = _count(table.get(str(number)))
            item = self.items[number - 1]
            if said and have == said and said != item.qty:
                changed.append((number, item.qty, said))
                item.qty = said
        return changed

    @_soft(False)
    def recount(self, wrong: list[tuple[str, int, int]]) -> bool:
        if self.recounted or not wrong or self.no_credit:
            return False
        self.recounted = True
        asks = self._k0606_recount_asks(wrong)
        if not asks:
            return False
        names = '\n'.join(f'{n}. {self.items[n - 1].name}' for n, _ in asks)
        got = self.ask_json('\n\n'.join((RECOUNT, 'ITEMS:\n' + names, 'REQUEST:\n' + self.request)), [LIGHT, HEAVY], 300) or {}
        changed = self._k0606_recount_apply(got, asks)
        if changed:
            self.version += 1
        self.trace.append(dict(kind='recount', got=_clip(got, 60), changed=changed))
        return bool(changed)

    def _k0606_count_fields(self, name: str, props: dict, schema: dict) -> tuple[Any, Any, Any]:
        texts = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and 'enum' not in v]
        sources = (lambda: next((key for tool, key in sorted(self.id_args) if tool == name and key in texts), None),
                   lambda: next((k for k in schema.get('required') or [] if k in texts), None),
                   lambda: texts[0] if len(texts) == 1 else None)
        target = next((hit for hit in (source() for source in sources) if hit), None)
        specs = [(k, v) for k, v in props.items() if isinstance(v, dict)]
        count = next((k for k, v in specs if 'integer' in _kinds(v)), None)
        mode = next((k for k, v in specs if isinstance(v.get('enum'), list) and len(v['enum']) >= 2), None)
        return target, count, mode

    def _k0606_count_calls(self, name: str, props: dict, fields: tuple, wrong: list[tuple[str, int, int]]) -> list[dict[str, Any]] | None:
        target, count, mode = fields
        if not wrong:
            return []
        if self.cart_sets(name):
            return [{target: ident, count: want} for ident, _, want in wrong]
        if not mode:
            return None
        options = list(map(str, props[mode]['enum']))
        off = next(filter(lambda o: re.search('remov|delet|drop|clear|take', o, re.I), options), options[1])
        on = next(filter(lambda o: o != off, options), options[0])
        return [step for ident, have, want in wrong for step in ({target: ident, mode: off, count: have}, {target: ident, mode: on, count: want})]

    def fix_counts(self, wrong: list[tuple[str, int, int]]) -> list[str]:
        name = self.roles.get('cart') or ''
        schema = self.schemas.get(name) or {}
        props = schema.get('properties') or {}
        fields = self._k0606_count_fields(name, props, schema)
        if not (name and fields[0] and fields[1]):
            return []
        plan = self._k0606_count_calls(name, props, fields, wrong)
        if plan is None or self.left() < len(plan) + 3:
            return []
        done: list[str] = []
        for raw in plan:
            step = self._k0606_cart_step(name, raw, True)
            if step is None:
                break
            args, reply = step
            said = reply.get('observation')
            self.cart_said = _dump(said)
            self.observe(name, said)
            done.append(_dump(args) + ' -> ' + self.show(reply.get('observation'))[:300])
        self.trace.append(dict(kind='count_fix', calls=done))
        return done

    def check_key(self, ids: list[str]) -> str:
        return f"{'|'.join(sorted(ids))}#{self.version}"

    def _k0606_check_prompt(self, ids: list[str], lead: bool) -> str:
        parts = [CHECK, 'REQUEST:\n' + self.request, 'REQUIREMENTS IN FORCE:\n' + self.ledger()]
        if lead:
            wanted = '; '.join(f'item {n}: quantity {it.qty}' for n, it in enumerate(self.items, 1))
            parts.append('CART (proposed, not added yet; grade each listing as though it sat in the cart at the requested quantity: ' + wanted + '):\n' + ', '.join(ids))
        else:
            parts.append('CART:\n' + self.cart_text())
        rows = (f'{i}: ' + ('SOLD OUT (the store reports it cannot be bought any more). ' if self.sold_out(i) else '') + self.record_of(i) for i in ids)
        parts.append("RECORDS OF THE CART'S LISTINGS:\n" + '\n'.join(rows))
        prompt = '\n\n'.join(parts)
        coded = self.family_lines(ids)
        if coded:
            prompt += '\n' + coded
        if self.brief.get('pick') in self._K0606_RANKED:
            prompt += '\n\nOTHER LISTINGS SEEN (newest first):\n' + self.others(ids, 15)
        return prompt

    def _k0606_check_ask(self, prompt: str, lead: bool, limit: float) -> Any:
        judges = self.judges(limit)
        screen = len(judges) > 1 and not (lead or self.audited or self.brief.get('pick') in self._K0606_RANKED)
        first = self.ask_json(prompt, [LIGHT], 3000) if screen else None
        if first:
            judges = [HEAVY] if first.get('ok') is False and HEAVY in self.judges(limit) else []
        if not judges or self.no_credit:
            return first
        return self.ask_json(prompt, judges, 3000) or first

    def _k0606_check_reply(self, ids: list[str], key: str, got: dict[str, Any]) -> str:
        self.leads = [i for i in self.leads if i not in ids]
        problems = [str(p) for p in _items(got.get('problems'))][:5]
        better = [s for s in map(str, _items(got.get('better'))) if s in self.rows and not self.sold_out(s)][:4]

        def outpriced(line: str) -> bool:
            own = self.price_of(line)
            return own is not None and any((self.price_of(b) or 0.0) >= own for b in better if b != line)
        self.fit_rejected.update(filter(outpriced, ids))
        ranked = self.brief.get('pick') in self._K0606_RANKED
        if better and ranked:
            self.better_seen = (key, better, problems)
        text = 'An independent review finds the cart still off: ' + '; '.join(problems or ['see the requirements'])
        if better:
            text += '. Stronger candidates: ' + ', '.join(better) + ". Treat a requirement as met when the store value is another word or spelling for the same material, finish, kind or feature; reject the listing only if its value is truly something else, and say which value. If a listing's own attributes describe another kind of product, it is not the requested product, regardless of the shelf it is filed under"
        return text + '. Change the cart accordingly, or re-read the records to show the review is mistaken, and then check out.'

    def check_cart(self, ids: list[str] | None=None, limit: float=SPEND_SOFT) -> str:
        lead = ids is not None
        ids = ids if lead else self.cart_ids()
        key = self.check_key(ids)
        if key in self.checked or not (self.judges(limit) and ids):
            return ''
        self.checked.add(key)
        got = self._k0606_check_ask(self._k0606_check_prompt(ids, lead), lead, limit)
        self.trace.append(dict(kind='check', cart=ids, got=got))
        rejected = bool(got) and got.get('ok') is False
        self.verdicts[key] = bool(got) and not rejected
        return self._k0606_check_reply(ids, key, got) if rejected else ''

    def _k0606_second_due(self) -> bool:
        stops = (lambda: not self.better_seen, lambda: self.second_done, lambda: self.left() <= 4, lambda: self.no_credit)
        return not any(stop() for stop in stops)

    def _k0606_second_prompt(self, pick: str, ids: list[str], problems: list[str]) -> str:
        def shown(ident: str, size: int, cut: int) -> str:
            return _dump(_clip(self.full.get(ident) or self.rows.get(ident) or {}, size))[:cut]
        sections = (SECOND, 'REQUEST LEDGER:\n' + self.ledger(), 'LISTING TO JUDGE (' + pick + '):\n' + shown(pick, 300, 2500),
                    'CART NOW:\n' + '\n'.join(shown(i, 200, 1200) for i in ids), 'THE CHECK SAID:\n' + '; '.join(problems))
        return '\n\n'.join(sections)

    @_soft('')
    def second_look(self) -> str:
        if not self._k0606_second_due():
            return ''
        key, better, problems = self.better_seen
        ids = self.cart_ids()
        if key != self.check_key(ids) or any(b in ids for b in better):
            return ''
        self.second_done = True
        pick = better[0]
        if pick in self.fit_rejected:
            self.trace.append(dict(kind='second_skip', pick=pick))
            return ''
        got = self.ask_json(self._k0606_second_prompt(pick, ids, problems), [HEAVY, LIGHT], 800) or {}
        self.trace.append(dict(kind='second_look', pick=pick, got=_clip(got, 120)))
        if got.get('fits') is not True or self.second_swap(pick, ids):
            return ''
        why = str(got.get('why') or '').strip()[:300]
        reason = f' ({why})' if why else ''
        return f'An independent re-read of {pick} finds it meets every requirement{reason}; the check also rated it better under the pick rule than the cart line it would replace. Put {pick} in place of that line at the same quantity and check out. Keep the current cart only when one of its values is genuinely a different thing from a requirement, and name that value.'

    def _k0606_row_kind(self, ident: str) -> str:
        cat_key = self.category_key()
        return str((self.rows.get(ident) or {}).get(cat_key) or '').strip().lower() if cat_key else ''

    def second_swap(self, pick: str, ids: list[str]) -> bool:
        cart = self.roles.get('cart')
        if not cart or not self.category_key() or self.sold_out(pick):
            return False
        kind = self._k0606_row_kind(pick)
        old = [i for i in ids if self._k0606_row_kind(i) == kind]
        if not kind or len(old) != 1:
            return False
        gone = old[0]
        lines = {i: self.cart_lines.get(i, 1) for i in ids if i != gone}
        lines[pick] = self.cart_lines.get(gone, 1)
        calls = self.cart_calls(lines, [gone])
        if not calls or self.left() < len(calls) + 2:
            return False
        for raw in calls:
            step = self._k0606_cart_step(cart, raw, True)
            if step is None:
                return False
            self.observe(cart, step[1].get('observation'))
        self.trace.append(dict(kind='second_swap', old=gone, new=pick))
        held = self.cart_ids()
        return pick in held and gone not in self.cart_ids()

    def _k0606_refs_open(self, live: set[str]) -> bool:
        return any(need in live and need not in self.ref_values for _, need in self.refs)

    def _k0606_hunt_room(self) -> bool:
        return self.left() >= TRAIL_ROOM and self.clock() <= HUNT_BY

    def refuse_trail(self) -> str:
        live = {need for _, need in self.needs_now()}
        if self.refuse_trailed or not self._k0606_hunt_room() or not self._k0606_refs_open(live):
            return ''
        self.refuse_trailed = True
        text = self.trail(HUNT_BY)[0]
        return text + 'Look those values up now and buy whatever matches; finish without buying only when nothing does.' if text else ''

    @staticmethod
    def _k0606_squash(text: str) -> str:
        return ' '.join(_words(text).split())

    def _k0606_fact_keys(self, full: dict[str, Any]) -> set[str]:
        keys = set(map(self._k0606_squash, (k for record in full.values() for k in _fact_block(record) or {} if isinstance(k, str))))
        return {k for k in keys if 4 <= len(k) <= 30}

    @staticmethod
    def _k0606_odd_shelf(item: Any, labels: set[str], roots: set[str], have: set[str]) -> bool:
        shelf = ' '.join(_words(item.shelf).split())
        if not labels or not shelf or shelf in labels:
            return False
        own = _roots(shelf)
        return bool(own) and own <= roots and not own <= _roots(item.name) and not own <= have

    def _k0606_missed_item(self, sentence: str, names: set[str], labels: set[str], keys: set[str]) -> int:
        if '?' in sentence or any(n in sentence for n in names):
            return 0
        roots = _roots(sentence)
        named = [n for n, item in enumerate(self.items, 1) if roots & _roots(item.name + ' ' + item.shelf)]
        if len(named) != 1:
            return 0
        item = self.items[named[0] - 1]
        have = _roots(' '.join(m.split(':')[0] for m in item.musts + item.told))
        if self._k0606_odd_shelf(item, labels, roots, have):
            return named[0]
        low = f' {self._k0606_squash(sentence)} '
        hit = next((k for k in keys if f' {k} ' in low and not _roots(k) <= have), None)
        return 0 if hit is None else named[0]

    def _k0606_missed_entry(self, entry: Any, found: list[tuple[int, str]], ref_roots: set[str]) -> tuple[int, str] | None:
        if not isinstance(entry, dict):
            return None
        number = _count(entry.get('item')) or 0
        must = ' '.join(str(entry.get('must') or '').split())
        if not 1 <= number <= len(self.items) or ':' not in must:
            return None
        head, _, tail = must.partition(':')
        prop, value = head.strip(), tail.strip()
        said = _roots(' '.join(s for n, s in found if n == number))
        want = _roots(value)
        known = _roots(' '.join(m.split(':')[0] for m in self.items[number - 1].musts))
        if not want or not said >= want or _roots(prop) <= known or (want | _roots(prop) <= ref_roots):
            return None
        return number, must

    def _k0606_missed_adds(self, got: dict[str, Any], found: list[tuple[int, str]], refs: list[str]) -> list[tuple[int, str]]:
        ref_roots = _roots(' '.join(refs))
        added = []
        for entry in _items(got.get('add')):
            parsed = self._k0606_missed_entry(entry, found, ref_roots)
            if parsed is None:
                continue
            number, must = parsed
            must = _said_negation(must, self.request)
            self.items[number - 1].musts.append(must)
            added.append((number, must))
        return added

    @_soft(None)
    def missed_musts(self) -> None:
        if self.no_credit or self.clock() > MISSED_BY or not self.items or self.missed_tried:
            return
        keys = self._k0606_fact_keys(self.full)
        if not keys:
            return
        self.missed_tried = True
        refs = [need for _, need in self.refs]
        names = set(re.findall('\\b[A-Z][a-z]{3,}\\b', '\n'.join(need.split(':', 1)[-1] for need in refs)))
        cat_key = self.category_key()
        labels = set(map(self._k0606_squash, (str(row.get(cat_key) or '') for row in self.rows.values()))) if cat_key else set()
        found = [(n, sentence.strip()) for sentence in re.split('(?<=[.!?])\\s+', self.request) if (n := self._k0606_missed_item(sentence, names, labels, keys))]
        if not found:
            return
        found = found[:MISSED_MAX]
        got = self.ask_json(self._k0606_missed_prompt(found), [LIGHT], 600) or {}
        added = self._k0606_missed_adds(got, found, refs)
        if added:
            self.version += 1
        self.trace.append(dict(kind='missed', sentences=[s[:90] for _, s in found], added=added))

    def _k0606_missed_prompt(self, found: list[tuple[int, str]]) -> str:
        rows = [f"{n}. {item.name}: {'; '.join(item.musts) or '(no requirements)'}" for n, item in enumerate(self.items, 1)]
        said = [f'- item {n}: {s}' for n, s in found]
        return MISSED + '\n\nITEMS AND THE REQUIREMENTS READ SO FAR:\n' + '\n'.join(rows) + '\n\nSENTENCES:\n' + '\n'.join(said)

    def _k0606_price_rank(self, ident: str) -> tuple[bool, float]:
        price = self.price_of(ident)
        return price is None, price or 0.0

    def _k0606_unresolved(self, number: int) -> bool:
        return self.line_price(number) is None and not self.exact_fits(number) and self.left() >= TRAIL_ROOM

    @_soft(None)
    def resolve_read(self) -> None:
        numbers = sorted(set(n for n, need in self.refs if need in self.ref_values))
        for number in filter(self._k0606_unresolved, numbers):
            unread = sorted(filter(lambda i: i not in self.full and not self.sold_out(i), self.kind_rows(number)), key=self._k0606_price_rank)
            read = self.fill_facts(unread[:RESOLVE_READ], self.tail() + 6) if unread else []
            self.trace.append(dict(kind='resolve_read', item=number, ids=unread[:RESOLVE_READ], read=len(read), fits=self.exact_fits(number)[:3]))

    def _k0606_page_mark(self) -> tuple[int, int]:
        return len(self.opened), sum(len(v) for v in self.views.values())

    def _k0606_reach_on(self, live: set[str], mark: tuple[int, int], more: int) -> bool:
        stops = (lambda: not self._k0606_refs_open(live), lambda: mark == self._k0606_page_mark(), lambda: more >= REACH_MORE,
                 lambda: self.left() < TRAIL_ROOM, lambda: self.clock() > REACH_BY, lambda: self.finished)
        return not any(stop() for stop in stops)

    def _k0606_early_rounds(self, live: set[str]) -> Any:
        more = 0
        while True:
            mark = self._k0606_page_mark()
            yield more, self.trail(HUNT_BY)[0]
            if not self._k0606_reach_on(live, mark, more):
                return
            more += 1
            self.trails = EARLY_TRAILS - 1

    def early_trail(self) -> str:
        live = {need for _, need in self.needs_now()}
        if not self._k0606_hunt_room() or not self._k0606_refs_open(live):
            return ''
        kept = (self.trails, self.trail_blocks)
        self.trails, self.trail_room = (0, EARLY_TRAILS)
        try:
            rounds = list(self._k0606_early_rounds(live))
            text = rounds[-1][1]
            if len(rounds) > 1:
                self.trace.append(dict(kind='reach', more=rounds[-1][0], values=list(self.ref_values.values())[:3]))
                text = ''.join(t.split('The order counts only after')[0] for _, t in rounds[:-1]) + text
        finally:
            (self.trails, self.trail_blocks), self.trail_room = (kept, None)
        self.trace.append(dict(kind='early_trail', left=self.left(), values=list(self.ref_values.values())[:3]))
        self.resolve_read()
        return text

    def page_read(self, ident: str) -> bool:
        if ident not in self.opened:
            return False
        page = self.roles.get('offer')
        if not page or not self.single_target(page):
            return True
        return page in self.views.get(ident, ())

    @staticmethod
    def _k0606_spaced(text: str) -> str:
        return ' ' + ' '.join(re.findall('[a-z0-9]+', text.lower())) + ' '

    @staticmethod
    def _k0606_tokens(text: Any) -> list[str]:
        return re.findall('[a-z0-9]+', str(text).lower())

    def off_start(self, need: str, ident: str) -> str:
        record = self.full.get(ident) or {}
        prop, _, rest = need.partition(':')
        names = {w.lower() for w in re.findall(self._K0606_NAME, rest.strip())}
        page = _dump(record).lower()
        if not any(re.search('(?<![a-z0-9])' + re.escape(n) + '(?![a-z0-9])', page) for n in names):
            return ''
        block = _fact_block(record) or {}
        text = self._k0606_spaced(rest)
        own = set(self._k0606_tokens(prop))
        spelled = ((key, self._k0606_tokens(key)) for key in block)
        named = {key: words for key, words in spelled if len(''.join(words)) >= 4 and not set(words) <= own and f" {' '.join(words)} " in text}

        def unsaid(value: Any) -> bool:
            said = self._k0606_tokens(value)
            return bool(said) and len(said) <= 6 and not any(f' {w} ' in text for w in said)
        widest = (key for key, words in named.items() if not any(set(words) < set(more) for more in named.values()))
        return next((f'{key}: {block[key]}' for key in widest if unsaid(block[key])), '')

    @staticmethod
    def _k0606_short_values(records: Any) -> set[str]:
        def fit(words: list[str]) -> bool:
            joined = ''.join(words)
            return bool(words) and len(words) <= 3 and len(joined) >= 3 and re.search('[a-z]', joined) is not None
        spelled = (re.findall('[a-z0-9]+', str(value).lower()) for record in records for value in (_fact_block(record) or {}).values())
        return {' '.join(words) for words in spelled if fit(words)}

    def link_unstated(self, about: str, ident: str, before: str='') -> list[str]:
        page = self._k0606_spaced(_dump(self.full.get(ident) or {}))
        names = {w.lower() for w in re.findall('\\b[A-Z][a-z]{3,}\\b', about)}
        if not any(f' {n} ' in page for n in names):
            return []
        text, prior = self._k0606_spaced(about), self._k0606_spaced(before)
        said = [v for v in self._k0606_short_values(self.full.values()) if f' {v} ' in text and f' {v} ' in prior and not set(v.split()) & names]
        widest = (v for v in said if not any(o != v and f' {v} ' in f' {o} ' for o in said))
        return sorted(v for v in widest if f' {v} ' not in page)

    @staticmethod
    def _k0606_described_value(key: list[str], rest: str) -> str:
        if not key:
            return ''
        pattern = '(?<![a-z0-9])' + '[\\s_\\-]*'.join(map(re.escape, key)) + '\\s+(?:is\\s+|of\\s+)?([a-z0-9][a-z0-9 \\-]{0,30}?)(?=,|;|\\.| and | either| or |$)'
        found = re.search(pattern, rest.lower())
        return found.group(1).strip() if found else ''

    def described_search(self, need: str, ident: str, fact: str) -> tuple[str, str]:
        rest = need.partition(':')[2]
        key = re.findall('[a-z0-9]+', fact.partition(':')[0].lower())
        names = list(dict.fromkeys(re.findall(self._K0606_NAME, rest.strip())))
        value = self._k0606_described_value(key, rest)
        kind = self._k0606_row_kind(ident)
        words = ' '.join(filter(None, names + [kind, value]))
        about = f"the {kind or 'listing'} of {' '.join(names) or 'that shop'} whose {' '.join(key)} is {value or 'as described'}"
        return (about, words)

    @classmethod
    def _k0606_pick_rule(cls, record: dict[str, Any]) -> Any:
        texts = (v for v in record.values() if isinstance(v, str) and 40 < len(v))
        sentences = (s for t in texts for s in re.split('(?<=[.!?])\\s+', t))
        return next(filter(None, (re.search(cls._K0606_PICK_RULE, s.lower()) for s in sentences)), None)

    def _k0606_bag(self, ident: str) -> set[str]:
        block = _fact_block(self.full.get(ident) or {}) or {}
        return set(re.findall('[a-z0-9]+', ' '.join(str(v) for v in block.values()).lower()))

    @staticmethod
    def _k0606_keyed(block: dict[str, Any], words: set[str], number: bool) -> str:
        def score(key: Any) -> int:
            return len(words & set(re.findall('[a-z0-9]+', str(key).lower().replace('_', ' '))))
        ranked = sorted(block.items(), key=lambda kv: -score(kv[0]))
        return next((str(value) for key, value in ranked if score(key) and (not number or re.search('\\d', str(value)))), '')

    def _k0606_shaped(self, tool: str, target: str, ident: str) -> dict[str, Any] | None:
        faults: list[str] = []
        args = _shape({target: ident}, self.schemas.get(tool), 'args', faults)
        return None if faults else args

    def _k0606_open_pool(self, pool: list[str]) -> None:
        tool = self.offer_tool()
        target = self.single_target(tool)
        opened = 0
        for ident in pool:
            if ident in self.full or not (tool and target) or opened >= PICK_OPENS or self.left() < PICK_ROOM or self.finished:
                continue
            args = self._k0606_shaped(tool, target, ident)
            if args is None:
                continue
            reply = self.act(tool, args)
            if reply is None:
                break
            self.observe(tool, reply.get('observation'))
            opened += 1

    @staticmethod
    def _k0606_shop_names(row: dict[str, Any], skip: Any, short: bool) -> set[str]:
        texts = ((k, v) for k, v in row.items() if isinstance(v, str))
        return {str(v).strip().lower() for k, v in texts if (not short or 2 < len(v.strip()) <= 40) and k not in skip}

    def pick_end(self, need: str, ids: list[str]) -> str:
        if len(ids) < 2 or not ids[-2] or not ids[-1] or self.left() < PICK_ROOM:
            return ''
        last = ids[-1]
        found = self._k0606_pick_rule(self.full.get(ids[-2]) or {})
        not_names = self.not_maker_keys()
        names = self._k0606_shop_names(self.rows.get(last) or {}, not_names, True)
        if not (found and names):
            return ''
        sentence = found.string
        shop = next((n for n in names if n in sentence), '')
        if not shop:
            return ''
        own = self._k0606_bag(last)
        marks = {w for w in re.findall('[a-z0-9]+', sentence[sentence.find(shop) + len(shop):found.start()]) if w in own and len(w) >= 3}

        pool = [i for i in self.seen_order if shop in self._k0606_shop_names(self.rows.get(i) or {}, not_names, False)]
        self._k0606_open_pool(pool)
        measure = set(re.findall('[a-z0-9]+', found.group(2)))
        sizes = [(float(size.group()), ident) for ident in pool if ident in self.full and marks <= self._k0606_bag(ident) and (size := re.search('\\d+(?:\\.\\d+)?', self._k0606_keyed(_fact_block(self.full.get(ident) or {}) or {}, measure, True)))]
        if len(sizes) < 2:
            return ''
        pick = (max if found.group(1) in ('highest', 'largest', 'biggest', 'most') else min)(sizes)[1]
        value = self._k0606_keyed(_fact_block(self.full.get(pick) or {}) or {}, set(re.findall('[a-z0-9]+', need.partition(':')[0].lower())), False)
        self.trace.append(dict(kind='pick_end', need=need[:60], was=last, pick=pick, value=value, sizes=sizes[:4]))
        return '' if pick == last else value

    @staticmethod
    def _k0606_pointer(sentence: str, prop: list[str], own: set[str]) -> str:
        low = sentence.lower()
        hits = [m.end() for m in (re.search('(?<![a-z0-9])' + re.escape(w) + '(?![a-z0-9])', low) for w in prop) if m]
        if len(hits) < len(prop):
            return ''
        for name in re.findall('\\b[A-Z][a-z]{3,}\\b', sentence):
            at = sentence.find(name)
            if name.lower() in own or at < max(hits):
                continue
            tail = re.split(';| not | rather ', sentence[at:])[0]
            words = ' '.join(re.sub('[,()]', ' ', tail).rstrip('.').split()[:14])
            if len(words.split()) >= 2:
                return words
        return ''

    def points_on(self, need: str, ident: str) -> str:
        record = self.full.get(ident) or {}
        prop = [w for w in self._k0606_tokens(need.partition(':')[0]) if len(w) >= 3]
        if not (record and prop):
            return ''
        block = _fact_block(record) or {}
        values = list(record.values())
        texts = list(dict.fromkeys(v for v in values if isinstance(v, str) and 40 < len(v)))
        loose = [v for at, v in enumerate(values) if not isinstance(v, (dict, list)) and not (isinstance(v, str) and 40 < len(v) and v not in values[:at])]
        own = self._k0606_bag(ident) | {w for v in loose for w in self._k0606_tokens(v)} | set(self._k0606_tokens(' '.join(str(k) for k in block)))
        sentences = (s for text in texts for s in re.split('(?<=[.!?])\\s+', text))
        return next(filter(None, (self._k0606_pointer(s, prop, own) for s in sentences)), '')

    def silent_page(self, need: str, ident: str) -> bool:
        words = [w for w in self._k0606_tokens(need.partition(':')[0]) if len(w) >= 3]
        page = _dump(self.full.get(ident) or {}).lower()
        if not (words and page):
            return False
        stems = (w[:-1] if w.endswith('s') else w for w in words)
        return re.search('(?<![a-z0-9])' + '[\\s_\\-]*'.join(map(re.escape, stems)), page) is None

    def _k0606_trail_go(self, pending: list[str], stop: float | None) -> bool:
        if not pending:
            return False
        cap = min(6 if self.left() > 15 else 4, self.trail_room or 6)
        return self.trails < cap and SPEND_HARD > self.cost and (stop is None or self.clock() <= stop)

    def _k0606_trail_records(self) -> list[str]:
        newest = list(reversed(self.seen_order))

        def body(ident: str) -> Any:
            return self.full.get(ident) or self.rows.get(ident)
        shown = [i for i in newest if self.page_read(i) and body(i)][:45]
        opened = ['OPENED ' + (f'(NOT the listing a requirement means: its page states {self.off_pages[i]}) ' if i in self.off_pages else '') + _dump(_note_first(_clip(body(i), 300)))[:2000] for i in shown]
        bare = [i for i in newest if not self.page_read(i) or not body(i)][:60 - len(opened)]
        return opened + ['ROW ' + (_dump(_clip(self.full[i], 120))[:700] if i in self.full else _dump(_clip(self.rows.get(i), 80))[:300]) for i in bare]

    def _k0606_trail_ask(self, pending: list[str]) -> dict[str, Any]:
        sections = (TRAIL, 'REQUIREMENTS WITH A VALUE ON ANOTHER LISTING:\n' + '\n'.join(pending), 'RECORDS (newest first):\n' + '\n'.join(self._k0606_trail_records()))
        models = [LIGHT] + ([HEAVY] if SPEND_HARD >= self.cost + HEAVY_ROOM else [])
        got = self.ask_json('\n\n'.join(sections), models, 4500) or {}
        self.trace.append(dict(kind='trail', pending=pending, got=_clip(got, 150)))
        return got

    def _k0606_chain_case(self, chain: Any, pending: list[str]) -> dict[str, Any] | None:
        if not isinstance(chain, dict):
            return None
        said = str(chain.get('need') or '').strip()
        need = (said if said in pending else None) or (pending[0] if len(pending) == 1 else None)
        if not need:
            return None
        links = [l for l in _items(chain.get('links')) if isinstance(l, dict)]
        case = {'need': need, 'chain': chain, 'links': links, 'ids': [str(l.get('id') or '').strip() for l in links]}
        kept_chain = self.kept_links.get(need) or {}
        kept = kept_chain.get('links') or []
        kept_ids = [str(l.get('id') or '').strip() for l in kept]
        found, kept_found = [i for i in case['ids'] if i], [i for i in kept_ids if i]
        if len(found) < len(kept_found) and kept_found[:len(found)] == found and all(map(self.page_read, kept_found)):
            self.trace.append(dict(kind='keep_chain', need=need[:60], had=len(found), kept=len(kept_found)))
            links = [dict(l) for l in kept]
            case.update(links=links, ids=kept_ids, chain={**chain, 'links': links, 'done': kept_chain.get('done'), 'value': kept_chain.get('value')})
        elif found and all(map(self.page_read, found)) and len(kept_found) <= len(found):
            self.kept_links[need] = {'links': [dict(l) for l in links], 'done': chain.get('done'), 'value': chain.get('value')}
        return case

    def _k0606_chain_off(self, case: dict[str, Any], rnd: dict[str, Any]) -> bool:
        need, ids, links = case['need'], case['ids'], case['links']
        off = self.off_start(need, ids[0]) if ids and self.page_read(ids[0]) else ''
        if not off:
            return False
        first = ids[0]
        self.off_pages[first] = off
        self.trace.append(dict(kind='off_start', need=need[:90], id=first, fact=off))
        about, words = self.described_search(need, first, off)
        if not words:
            about = str(links[0].get('about') or '') or 'the listing the requirement names'
            words = str(links[0].get('find') or '').strip() or about
        self.off_kinds[about] = self._k0606_row_kind(first)
        rnd['lost'].append(f'{need} -> look for {about} (search: {words}); {first} shows {off}, so that page is another listing')
        rnd['gaps'].append((about, words))
        return True

    def _k0606_unstated_links(self, ids: list[str], links: list[dict]) -> Any:
        for k in range(1, len(ids)):
            ident = ids[k]
            if not ident or not self.page_read(ident) or ident in self.off_pages:
                continue
            gap = self.link_unstated(str(links[k].get('about') or ''), ident, str(links[k - 1].get('about') or ''))
            if gap:
                yield k, ident, gap

    def _k0606_chain_late(self, case: dict[str, Any], rnd: dict[str, Any]) -> bool:
        need, ids, links = case['need'], case['ids'], case['links']
        late = next(self._k0606_unstated_links(ids, links), None) if self.link_marks.get(need, 0) < LINK_TRIES else None
        if late is None:
            return False
        k, ident, gap = late
        self.link_marks[need] = self.link_marks.get(need, 0) + 1
        self.off_pages[ident] = 'nothing on ' + ', '.join(gap) + ', though its description gives it'
        self.trace.append(dict(kind='off_link', need=need[:90], id=ident, link=k, unstated=gap))
        names = self.seen_names(str(links[k].get('about') or ''))
        kind = self._k0606_row_kind(ident)
        missing = ', '.join(gap)
        words = ' '.join(filter(None, names[:2] + [kind] + gap))
        about = f"the {kind or 'listing'} of {' '.join(names[:2]) or 'that shop'} that states {missing}"
        self.off_kinds[about] = kind
        rnd['lost'].append(f'{need} -> look for {about} (search: {words}); {ident} is silent about {missing}, so it is not this link')
        rnd['gaps'].append((about, words))
        return True

    def _k0606_chain_ahead(self, case: dict[str, Any], rnd: dict[str, Any]) -> bool:
        need, ids = case['need'], case['ids']
        if not case['links'] or not ids[-1] or self.point_marks.get(need, 0) >= POINT_TRIES:
            return False
        ahead = self.points_on(need, ids[-1])
        if not ahead:
            return False
        self.point_marks[need] = self.point_marks.get(need, 0) + 1
        self.trace.append(dict(kind='points_on', need=need[:90], id=ids[-1], words=ahead[:80]))
        rnd['lost'].append(f'{need} -> {ids[-1]} refers this property elsewhere: find {ahead}')
        rnd['gaps'].append((ahead, ahead))
        return True

    def _k0606_all_read(self, case: dict[str, Any]) -> bool:
        return bool(case['links']) and all(map(self.page_read, case['ids']))

    def _k0606_chain_done(self, case: dict[str, Any], rnd: dict[str, Any]) -> bool:
        chain = case['chain']
        if chain.get('done') is not True or not self._k0606_all_read(case) or not str(chain.get('value') or '').strip():
            return False
        need = case['need']
        self.ref_values[need] = self.pick_end(need, case['ids']) or str(chain['value']).strip()
        self.version += 1
        return True

    def _k0606_chain_open_end(self, case: dict[str, Any]) -> bool:
        return self._k0606_all_read(case) and not str(case['links'][-1].get('find') or '').strip()

    def _k0606_chain_silent(self, case: dict[str, Any], rnd: dict[str, Any]) -> bool:
        need, ids, links = case['need'], case['ids'], case['links']
        if not self._k0606_chain_open_end(case) or str(case['chain'].get('value') or '').strip():
            return False
        if self.silent_tries.get(need, 0) >= SILENT_TRIES or not self.silent_page(need, ids[-1]):
            return False
        last = ids[-1]
        self.silent_tries[need] = self.silent_tries.get(need, 0) + 1
        self.off_pages[last] = 'nothing on ' + need.partition(':')[0].strip() + ', and it points nowhere: a SILENT page; carry the chain on at a different listing from that shop which fits the description'
        self.trace.append(dict(kind='silent_link', need=need[:90], id=last))
        about = str(links[-1].get('about') or '') or 'the listing the chain names'
        rnd['lost'].append(f'{need} -> {last} neither gives it nor points on, so look for another listing matching {about}')
        rnd['gaps'].append((about, about))
        return True

    def _k0606_chain_settled(self, case: dict[str, Any], rnd: dict[str, Any]) -> bool:
        if not self._k0606_chain_open_end(case):
            return False
        self.ref_values[case['need']] = str(case['chain'].get('value') or '').strip() or f"as stated on {case['ids'][-1]}"
        self.version += 1
        return True

    def _k0606_chain_gap(self, case: dict[str, Any], rnd: dict[str, Any]) -> bool:
        ids, links = case['ids'], case['links']
        closed = [i for i in ids if i in self.rows and not self.page_read(i)]
        if closed:
            rnd['reach'] += [i for i in closed if i not in rnd['reach']]
            return True
        at = next((n for n, i in enumerate(ids) if i not in self.rows), None)
        gap = {} if at is None else links[at]
        about = str(gap.get('about') or '') or 'the listing it points at'
        if at and ids[at - 1]:
            self.prev_of[about] = ids[at - 1]
        words = str(gap.get('find') or '').strip()
        rnd['lost'].append(f"{case['need']} -> find {about}" + (f' (search: {words})' if words else ''))
        rnd['gaps'].append((about, words))
        return True

    def _k0606_trail_round(self, pending: list[str], stop: float | None) -> dict[str, Any]:
        self.trails += 1
        rnd: dict[str, Any] = {'reach': [], 'lost': [], 'gaps': [], 'own': set()}
        self.walk_pages = set()
        self.walk_open = stop is not None and WALK_STEPS <= self.max_steps
        got = self._k0606_trail_ask(pending)
        stages = (self._k0606_chain_off, self._k0606_chain_late, self._k0606_chain_ahead, self._k0606_chain_done,
                  self._k0606_chain_silent, self._k0606_chain_settled, self._k0606_chain_gap)
        for chain in _items(got.get('chains')):
            case = self._k0606_chain_case(chain, pending)
            if case is None:
                continue
            pages = [i for i in case['ids'] if i]
            rnd['own'].update(pages)
            self.walk_pages.update(pages)
            for stage in stages:
                if stage(case, rnd):
                    break
        return rnd

    def _k0606_off_reach(self, words: str, kind: str) -> list[str]:
        cat_key = self.category_key()
        listed = self.link_seen.get(' '.join(words.lower().split()), [])
        reach = [i for i in listed if i not in self.opened and i not in self.off_pages and str((self.rows.get(i) or {}).get(cat_key) or '').strip().lower() == kind][:2]
        self.trace.append(dict(kind='off_reach', words=words[:80], rows=reach))
        return reach

    def _k0606_trail_search(self, rnd: dict[str, Any], pending: list[str], tool: Any, target: Any, stop: float | None, seen: list[str]) -> None:
        gaps = rnd['gaps']
        if rnd['reach'] or not gaps or not (tool and target) or self.left() <= 12:
            return
        if self.link_searches >= (CHAIN_SEARCHES if self.left() > 20 else 3):
            return
        about, words = gaps[0]
        reach = self.find_link(about, words)
        kind = self.off_kinds.get(about)
        if not reach and kind:
            reach = self._k0606_off_reach(words, kind)
        linked = bool(self.trace) and self.trace[-1].get('kind') == 'link_known'
        known_id = self.trace[-1]['id'] if linked else ''
        lone = pending[0] if len(pending) == 1 else None
        ahead = self.points_on(lone, known_id) if known_id and stop is not None and lone is not None and self.point_marks.get(lone, 0) < POINT_TRIES else ''
        if ahead:
            self.point_marks[lone] = self.point_marks.get(lone, 0) + 1
            reach = self.find_link(ahead, ahead)
            self.trace.append(dict(kind='known_on', id=known_id, words=ahead[:80], rows=reach[:3]))
        elif linked and stop is None and known_id in rnd['own'] and self.left() > HOLD_ROOM:
            self.trace.append(dict(kind='own_hold', id=known_id))
        elif linked:
            seen.append(f'{known_id}: this page from the shop named by the chain is already open and lists the values its description mentions; read the value off it')
            rnd['lost'] = rnd['lost'][1:]
        rnd['reach'] = reach

    def _k0606_trail_open(self, tool: str, target: str, reach: list[str], seen: list[str]) -> None:
        for ident in reach[:max(0, min(3, 6 - len(seen)))]:
            args = self._k0606_shaped(tool, target, ident)
            if args is None or self.rushed():
                break
            reply = self.act(tool, args)
            if reply is None or self.finished:
                break
            self.observe(tool, reply.get('observation'))
            seen.append(f'{ident}: ' + self.show(reply.get('observation'))[:1500])

    def _k0606_trail_text(self, seen: list[str], lost: list[str]) -> tuple[str, bool]:
        parts = []
        if seen:
            parts.append('[Cairn opened the pages a requirement points at]\n' + '\n'.join(seen) + '\n')
        if self.ref_values:
            parts.append('[values read from the pages requirements point at] ' + '; '.join(f'{k} -> {v}' for k, v in self.ref_values.items()) + '\n')
        hold = bool(lost) and self.trail_blocks < (3 if self.left() > 15 else 2) and self.left() > 5
        if hold:
            self.trail_blocks += 1
            parts.append('The order counts only after you have opened, in full, every page a requirement points to (a search row will not do), including each further listing such a page refers to. Not yet found and opened: ' + ' | '.join(lost[:3]) + ". Locate each one with a search on its shop's name plus the details its description gives; other same-kind listings from that shop are a different thing. Open whichever of that shop's rows has a page showing those details, take the value printed there, and only then place the order.")
        return ''.join(parts), hold

    def trail(self, stop: float | None=None) -> tuple[str, bool]:
        live = {need for _, need in self.needs_now()}
        pending = [need for _, need in self.refs if need in live and need not in self.ref_values]
        tool = self.roles.get('offer') or self.roles.get('open')
        target = self.single_target(tool)
        seen: list[str] = []
        lost: list[str] = []
        while self._k0606_trail_go(pending, stop):
            rnd = self._k0606_trail_round(pending, stop)
            pending = [p for p in pending if p not in self.ref_values]
            self._k0606_trail_search(rnd, pending, tool, target, stop, seen)
            lost, reach = rnd['lost'], rnd['reach']
            if not reach or not (tool and target) or self.left() < len(reach) + 4 or self.finished:
                break
            self._k0606_trail_open(tool, target, reach, seen)
        return self._k0606_trail_text(seen, lost)
    _K0607_FILLER = frozenset({'the', 'and', 'with', 'from', 'that', 'comes', 'listing', 'page', 'its', 'for'})
    _K0607_BOUND = ('(?<![a-z0-9])', '(?![a-z0-9])')

    def not_maker_keys(self) -> tuple[Any, ...]:
        keys = [self.id_key]
        keys.append(self.category_key())
        keys.append(self.title_key())
        return tuple(keys)

    @staticmethod
    def _k0607_row_names(row: dict, not_names: tuple) -> list[str]:
        names = []
        for key, val in row.items():
            if not isinstance(val, str):
                continue
            bare = val.strip()
            if len(bare) <= 2 or len(bare) > 40 or key in not_names or bare.lower() in NO_NAME:
                continue
            names.append(str(val).strip())
        return names

    def _k0607_says_word(self, word: str, low: str) -> bool:
        head, tail = self._K0607_BOUND
        return re.search(head + re.escape(word) + tail, low) is not None

    def _k0607_named(self, ident: str, not_names: tuple, low: str) -> bool:
        return any(self._k0607_says_word(name.lower(), low) for name in self._k0607_row_names(self.rows.get(ident) or {}, not_names))

    def shop_rows(self, about: str, ids: list[str]) -> list[str]:
        not_names = self.not_maker_keys()
        low = about.lower()
        return [i for i in ids if self._k0607_named(i, not_names, low) and i not in self.opened]

    def opened_shop(self, about: str) -> list[str]:
        not_names = self.not_maker_keys()
        low = about.lower()
        return list(filter(lambda i: self._k0607_named(i, not_names, low), sorted(self.opened)))

    def _k0607_unlined_items(self, cat_key: Any) -> list[int]:
        held: list[str] = []
        if cat_key:
            held = [str((self.rows.get(i) or {}).get(cat_key) or '') for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        return [n for n, item in enumerate(self.items, 1) if all(not self.owns(item, label) for label in held)]

    def _k0607_stall_pool(self, cat_key: Any, numbers: list[int]) -> list[str]:
        cap = self.budget if isinstance(self.budget, (int, float)) else None

        def unread_fit(ident: str) -> bool:
            row = self.rows.get(ident) or {}
            if ident in self.full or not row or not self.buyable(ident):
                return False
            if cap is not None and cap < (self.price_of(ident) or 0):
                return False
            return not cat_key or any(self.owns(self.items[n - 1], str(row.get(cat_key) or '')) for n in numbers)
        return [ident for ident in dict.fromkeys(self.seen_order) if unread_fit(ident)][-STALL_ROWS:]

    def _k0607_stall_prompt(self, numbers: list[int], pool: list[str]) -> str:
        needs = self.needs_now()
        wants = ['item {} ({}): '.format(n, self.items[n - 1].name) + '; '.join(need for k, need in needs if k == n) for n in numbers]
        rows = ['{}: '.format(i) + self.show(self.rows.get(i))[:STALL_CHARS] for i in pool]
        return STALL + '\n\nITEMS STILL WITHOUT A CART LINE:\n' + '\n'.join(wants) + '\n\nUNREAD ROWS:\n' + '\n'.join(rows)

    @_soft(str)
    def stall_read(self) -> str:
        self.stall_reads += 1
        if self.left() - self.tail() < STALL_ROOM or self.clock() > STALL_BY:
            return ''
        cat_key = self.category_key()
        numbers = self._k0607_unlined_items(cat_key)
        pool = self._k0607_stall_pool(cat_key, numbers) if numbers else []
        if len(pool) < 2:
            return ''
        got = self.ask_json(self._k0607_stall_prompt(numbers, pool), [LIGHT], 1200) or {}
        picked = [text for text in (str(i).strip() for i in _items(got.get('ids'))) if text in pool][:STALL_OPEN]
        self.trace.append({'kind': 'stall_read', 'rows': len(pool), 'ids': picked})
        read = self.fill_facts(picked, self.tail() + HUNT_KEEP) if picked else []
        if not read:
            return ''
        head = '[Cairn opened the unread rows that might fit as full pages (one step apiece), because a search row leaves some attributes out]\n'
        return head + '\n'.join(read) + '\nCheck each of these pages against all the requirements before you search again; a page that gives a required value in different words still satisfies it.'

    def _k0607_next_shop_page(self, tool: str, args: dict[str, Any], observation: Any) -> tuple[dict[str, Any], Any, Any, Any] | None:
        got = self.paging(tool, observation)
        if not got or self.left() < LINK_ROOM or self.finished:
            return None
        count, size, arg, value = got
        if value is None or count <= size or count > SHOP_HITS:
            return None
        faults: list[str] = []
        shaped = _shape({**args, arg: value}, self.schemas.get(tool), 'args', faults)
        if faults:
            return None
        self.link_searches += 1
        reply = self.act(tool, shaped)
        if reply is None:
            return None
        seen = reply.get('observation')
        self.observe(tool, seen)
        return shaped, seen, count, value

    def shop_pages(self, tool: str, args: dict[str, Any], observation: Any, about: str, gathered: list[str]) -> list[str]:
        known: list[str] = []
        turns = 0
        while turns < SHOP_PAGES:
            turns += 1
            step = self._k0607_next_shop_page(tool, args, observation)
            if step is None:
                break
            args, observation, count, value = step
            gathered.extend([i for i, _ in self.records_in(observation) if i not in gathered])
            known = self.shop_rows(about, gathered)
            self.trace.append({'kind': 'shop_page', 'start': _dump(value)[:12], 'count': count, 'rows': known[:4]})
            if known:
                break
        return known

    def _k0607_named_words(self, about: str, not_names: tuple) -> set:
        found: set = set()
        for ident in self.shop_rows(about, list(self.rows)) + self.opened_shop(about):
            for key, value in (self.rows.get(ident) or {}).items():
                if isinstance(value, str) and key not in not_names and len(value.strip()) <= 40 and value.strip().lower() not in NO_NAME:
                    found.update(re.findall('[a-z0-9]{3,}', value.lower()))
        return found

    def _k0607_leaf_text(self, ident: str) -> str:
        queue = [self.full.get(ident) or self.rows.get(ident) or {}]
        leaves: list[str] = []
        for node in queue:
            if isinstance(node, dict):
                queue.extend(node.values())
            elif isinstance(node, list):
                queue.extend(node)
            else:
                leaves.append(str(node))
        return ' '.join(leaves).lower()

    def _k0607_link_page_known(self, about: str, values: set) -> bool:
        for ident in self.opened_shop(about):
            if ident in self.off_pages:
                continue
            skip = 'prev_skip' if ident == self.prev_of.get(about) else 'walk_on' if self.walk_open and ident in self.walk_pages else ''
            if skip:
                self.trace.append({'kind': skip, 'id': ident})
                continue
            if not values:
                continue
            text = self._k0607_leaf_text(ident)
            if all(self._k0607_says_word(v, text) for v in values):
                self.trace.append({'kind': 'link_known', 'id': ident})
                return True
        return False

    def _k0607_link_query(self, tool: str, base: dict[str, Any], field: str, query: str) -> tuple[dict[str, Any], Any] | None:
        faults: list[str] = []
        args = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
        if faults:
            return None
        self.link_searches += 1
        reply = self.act(tool, args)
        if reply is None:
            return None
        observation = reply.get('observation')
        self.observe(tool, observation)
        return args, observation

    def _k0607_link_search(self, about: str, words: str, memo: str, plan: tuple) -> list[str]:
        tool, base, field = plan
        shops = [w for w in dict.fromkeys(re.findall('\\b[A-Z][a-z]{3,}\\b', words)) if w.lower() in about.lower()][:1]
        split = words.split()
        queries = dict.fromkeys((words, ' '.join(split[:3]), ' '.join(split[:2])) + tuple(shops))

        def searches():
            for query in queries:
                sent = self._k0607_link_query(tool, base, field, query)
                if sent is None:
                    return
                yield (query, *sent)
        gathered: list[str] = []
        known: list[str] = []
        last: tuple[str, dict[str, Any], Any] | None = None
        for last in searches():
            gathered.extend([i for i, _ in self.records_in(last[2]) if i not in gathered])
            self.link_seen[memo] = list(gathered)
            known = self.shop_rows(about, self.link_seen[memo])
            self.trace.append({'kind': 'link_search', 'words': last[0][:80], 'rows': known[:4]})
            if known or (self.link_seen[memo] and not shops):
                break
        if known or not shops or last is None or last[0] != shops[0]:
            return known
        known = self.shop_pages(tool, last[1], last[2], about, gathered)
        self.link_seen[memo] = list(gathered)
        return known

    def _k0607_of_kind(self, kind: set, ids: list[str]) -> list[str]:
        if not kind:
            return list(ids)
        return [i for i in ids if kind & set(re.findall('[a-z0-9]{3,}', _dump(self.rows.get(i) or {}).lower()))]

    def find_link(self, about: str, words: str) -> list[str]:
        not_names = self.not_maker_keys()
        named = self._k0607_named_words(about, not_names)
        said = (words or about).lower()
        values = {w for w in re.findall('[a-z0-9]+', said) if 3 <= len(w) or w.isdigit()} - named - self._K0607_FILLER - {'of'}
        if self._k0607_link_page_known(about, values):
            return []
        plan = self.value_template()
        memo = ' '.join(words.lower().split())
        known: list[str] = []
        if memo and memo in self.link_seen:
            known = self.shop_rows(about, self.link_seen[memo])
        elif plan and words:
            known = self._k0607_link_search(about, words, memo, plan)
        kind = set(re.findall('[a-z0-9]{3,}', said)) - named - self._K0607_FILLER
        picked = (self._k0607_of_kind(kind, known) or self._k0607_of_kind(kind, self.shop_rows(about, list(reversed(self.seen_order)))))[:2]
        if picked or memo not in self.link_seen:
            return picked
        picked = [i for i in self._k0607_of_kind(kind, self.link_seen[memo]) if i not in self.opened and i not in self.off_pages][:2]
        if picked:
            self.trace.append({'kind': 'link_unnamed', 'words': memo[:80], 'rows': picked})
        return picked

    def _k0607_trail_unread(self) -> list[str]:
        got: Any = {}
        for entry in reversed(self.trace):
            if isinstance(entry, dict) and entry.get('kind') == 'trail':
                got = entry.get('got') if isinstance(entry.get('got'), dict) else {}
                break
        unread: list[str] = []
        for chain in _items(got.get('chains')):
            if not isinstance(chain, dict):
                continue
            for link in _items(chain.get('links')):
                ident = str(link.get('id') or '').strip() if isinstance(link, dict) else ''
                if ident in self.rows and not self.page_read(ident) and ident not in unread:
                    unread.append(ident)
        return unread

    def anchor_view(self) -> None:
        tool = self.offer_tool()
        target = self.single_target(tool)
        unread = self._k0607_trail_unread()
        if self.finished or not (unread and tool and target) or self.rushed():
            return
        self.anchor_done = True
        first = unread[0]
        faults: list[str] = []
        args = _shape({target: first}, self.schemas.get(tool), 'args', faults)
        reply = None if faults else self.act(tool, args)
        if reply is not None:
            self.absorb(reply.get('observation'))
            self.trace.append({'kind': 'anchor_view', 'id': first, 'left': self.left()})

    def offer_tool(self) -> str | None:
        for role in ('offer', 'open'):
            if self.roles.get(role):
                return self.roles.get(role)
        return self.roles.get('open')

    def _k0607_stale_offers(self) -> list[str]:
        since = max(self.step - 2, self.refused_at)
        stale = [i for i in self.cart_ids() if self.offer_seen.get(i, -99) < since and i not in self.gone]
        if not stale or self.left() >= len(stale) + 5:
            return stale
        unseen = [i for i in stale if i not in self.offer_seen]
        if not unseen or self.left() < len(unseen) + self.tail() + 1:
            return []
        self.trace.append({'kind': 'reread_short', 'ids': unseen})
        return unseen

    def _k0607_reread_one(self, tool: str, target: str, ident: str) -> str | None:
        faults: list[str] = []
        args = _shape({target: ident}, self.schemas.get(tool), 'args', faults)
        if faults or self.rushed():
            return None
        before = dict(self.rows.get(ident) or {})
        reply = self.act(tool, args)
        if reply is None or self.finished:
            return None
        observation = reply.get('observation')
        self.offer_seen[ident] = self.step
        self.observe(tool, observation)
        moved = [k for k, v in (self.rows.get(ident) or {}).items() if k in before and not isinstance(v, (dict, list)) and v != before[k]]
        if not moved:
            return ''
        return '{} changed ({}): {}'.format(ident, ', '.join(moved[:4]), _dump(_clip(observation, 300))[:900])

    def reread_offers(self) -> str:
        tool = self.offer_tool()
        target = self.single_target(tool)
        if not (tool and target):
            return ''
        stale = self._k0607_stale_offers()
        if not stale:
            return ''
        lines: list[str] = []
        for ident in stale:
            line = self._k0607_reread_one(tool, target, ident)
            if line is None:
                break
            if line:
                lines.append(line)
        self.trace.append({'kind': 'reread', 'ids': stale, 'changed': len(lines)})
        if lines:
            self.version += 1
        return '\n'.join(lines)

    def sold_out(self, ident: str) -> bool:
        return any(ident in pool for pool in (self.unavailable, self.gone))

    def _k0607_override_match(self, sentence: str) -> Any:
        for pattern in (OVERRIDE_FOR, OVERRIDE_TAKE):
            hit = re.match(pattern, sentence, re.I)
            if hit:
                return hit
        return re.match(OVERRIDE_TAKEN, sentence, re.I) if re.search(OVERRIDE_MARK, sentence, re.I) else None

    def overrides(self, ident: str) -> list[tuple[str, str]]:
        found: list[tuple[str, str]] = []
        texts = _k0607_texts(self.rows.get(ident) or self.full.get(ident) or {}, 0)
        sentences = (part.strip() for text in texts for part in re.split('(?<=[.!?])\\s+(?=[A-Z])', text))
        for hit in filter(None, map(self._k0607_override_match, sentences)):
            prop, pointer = hit.group(1).strip().lower(), hit.group(2).strip()
            if prop and all(_stem(prop) != _stem(p) for p, _ in found):
                found.append((prop, pointer))
        return found

    def _k0607_override_notes(self, line: str, needs: list[tuple[int, str]], cat_key: Any):
        number = self.owner_of(str((self.rows.get(line) or {}).get(cat_key) or '')) if cat_key else 0
        mine = [need for n, need in needs if not number or n == number]
        for prop, pointer in self.overrides(line):
            mark = '{}|{}'.format(line, _words(prop))
            hit = next((need for need in mine if _same_prop(need.split(':', 1)[0], prop)), None)
            if hit is None or mark in self.override_held:
                continue
            self.override_held.add(mark)
            yield "{}'s page states that its {} is taken from another listing ({}); the requirement '{}' is therefore checked against that listing's {}, not against {}'s own title or attributes".format(line, prop, pointer[:160], hit, prop, line)

    def override_hint(self) -> str:
        if self.left() <= self.tail() + 2:
            return ''
        needs = self.needs_now()
        cat_key = self.category_key()
        lines = [note for line in self.cart_ids() for note in self._k0607_override_notes(line, needs, cat_key)]
        if not lines:
            return ''
        self.trace.append({'kind': 'override_hold', 'lines': lines[:3]})
        return '[Cairn] ' + '; '.join(lines[:3]) + ". Look that listing up (search by its maker, seller or kind) and open its page; keep the cart line only when that listing's value satisfies the requirement, and otherwise swap the line for a listing whose own attributes satisfy it. Then check out."

    def shows_need(self, ident: str, need: str) -> str:
        head, _, tail = need.partition(':')
        prop, value = head.strip(), tail.strip()
        refused = (
            lambda: any(_same_prop(prop, p) for p, _ in self.overrides(ident)),
            lambda: not prop or not value,
            lambda: re.search(CHEAP_LIMIT, value.lower()) is not None,
            lambda: any(n == need for _, n in self.refs),
        )
        if any(rule() for rule in refused):
            return ''
        wanted = _roots(value)
        if not wanted:
            return ''
        record = self.full.get(ident) or {}
        block = _fact_block(record) or {}
        keys = [k for k in block if _names(_stem(prop), _stem(k))]
        if keys:
            hit = next((k for k in keys if wanted <= _roots(str(block[k]))), None)
            return '' if hit is None else '{}={}'.format(hit, str(block[hit])[:60])
        texts = [*(v for v in record.values() if isinstance(v, str)), *block.values()]
        return '"{}" in its text'.format(value) if any(wanted <= _roots(str(t)) for t in texts) else ''

    def _k0607_cheaper_line(self, line: str, cat_key: str, cart: list[str], needs: list[tuple[int, str]], units: dict[str, int], prices: dict[str, Any]) -> tuple | None:
        label = str((self.rows.get(line) or {}).get(cat_key) or '')
        price, kind = prices[line], label.strip().lower()
        number = self.owner_of(label)
        if price is None or not kind or not number or any(number in pair for pair in self.bound):
            return None
        mine = [need for n, need in needs if n == number]
        priced = all(p is not None for p in prices.values())

        def within(cost: float) -> bool:
            if not (isinstance(self.budget, (int, float)) and priced):
                return True
            total = cost if self.brief.get('budget_scope') == 'each' else sum(prices[i] * units[i] for i in cart if i != line) + cost * units[line]
            return total <= self.budget + 1e-09

        def same_shelf(ident: str) -> bool:
            row = self.rows.get(ident) or self.full.get(ident) or {}
            return ident not in cart and self.buyable(ident) and str(row.get(cat_key) or '').strip().lower() == kind
        offers = [(ident, self.price_of(ident)) for ident in self.full if same_shelf(ident)]
        offers = sorted(((i, c) for i, c in offers if c is not None and c < price and within(c)), key=lambda pair: pair[1])
        best = next(((i, c, shown) for i, c in offers for shown in [[self.shows_need(i, need) for need in mine]] if all(shown)), None)
        return None if best is None else (line, price, units[line], best)

    def _k0607_cheap_text(self, found: list[tuple]) -> str:
        said: list[str] = []
        moves: list[str] = []
        for line, price, n, (pick, cost, shown) in found:
            proof = '; '.join(shown) if shown else 'its category label'
            said.append('{} costs {:g} (its page is open and its record shows {}), less than the cart line {} at {:g} on the same shelf'.format(pick, cost, proof, line, price))
            moves.append('remove {} and put in {} at {} unit(s)'.format(line, pick, n))
        template = "[Cairn] The cheapest fitting listing must be picked. {}. Unless a requirement in force is broken by its record, {} using the cart tool's own mechanism, and then check out."
        return template.format('. '.join(said), '; '.join(moves))

    def cheaper_fit_hint(self) -> str:
        rules = (lambda: self.brief.get('pick') != 'cheapest', lambda: self.cheap_holds >= CHEAP_HOLDS, lambda: self.left() <= self.tail() + 2)
        if any(rule() for rule in rules):
            return ''
        cat_key = self.category_key()
        if not cat_key:
            return ''
        cart = self.cart_ids()
        needs = self.needs_now()
        units = dict(zip(cart, (self.cart_lines.get(i) or 1 for i in cart)))
        prices = dict(zip(cart, map(self.price_of, cart)))
        found = list(filter(None, (self._k0607_cheaper_line(line, cat_key, cart, needs, units, prices) for line in cart)))
        swaps = [(line, best[0]) for line, _, _, best in found]
        mark = '{}|{}'.format(self.version, '|'.join(sorted(pick for _, pick in swaps)))
        if not found or mark in self.cheap_marks:
            return ''
        self.cheap_marks.add(mark)
        self.cheap_holds += 1
        self.trace.append({'kind': 'cheap_hold', 'swaps': swaps})
        return self._k0607_cheap_text(found)

    def swap_hint(self) -> str:
        lost = [i for i in self.cart_ids() if i not in self.gone and self.sold_out(i)]
        if not lost:
            return ''
        self.gone.update(dict.fromkeys(lost, self.step))
        self.leads = [i for i in self.leads if i not in lost]
        self.version += 1
        picks = self.replacements(lost)
        opening = '[Cairn] Now sold out: {} (the store reports it cannot be bought). It is gone for good, so do not reopen it.'.format(', '.join(lost))
        endings = (
            (lambda: picks and self.left() <= 6, lambda: ' Only a few steps remain: in this turn add {} at the quantity asked for and take out the sold-out line (two calls), then check out. Other already-read listings that look like a fit: {}.'.format(picks[0], ', '.join(picks[1:]) or 'none')),
            (lambda: picks and self.brief.get('pick') == 'cheapest', lambda: " Already-read listings that look like they fit that item instead, cheapest first: {}. Since the cheapest must be picked, unless you have already seen every fitting listing, run one search below {}'s price (using the search's maximum price, if it offers one) before swapping the sold-out line for the cheapest listing that fits.".format(', '.join(picks), picks[0])),
            (lambda: bool(picks), lambda: ' Already-read listings that look like they fit that item instead: {}. In this turn remove the sold-out line from the cart and add {} at the quantity asked for, then check out.'.format(', '.join(picks), picks[0])),
        )
        tail = next((make for test, make in endings if test()), lambda: ' Drop that line and add the best other fitting listing, searching for one if nothing already read fits.')
        return opening + tail()

    def find_sold(self) -> str:
        ids = [i for i in self.cart_ids() if i not in self.gone]
        if not ids or any(self.sold_out(i) for i in ids):
            return ''
        if ids[1:]:
            return self.reread_offers()
        self.unavailable.add(ids[0])
        return ''

    def _k0607_fit_entries(self, got: Any, lost: list[str]) -> list[tuple[float, str]]:
        fits: list[tuple[float, str]] = []
        for entry in _items((got or {}).get('fits')):
            boxed = isinstance(entry, dict)
            ident = str(entry.get('id') if boxed else entry)
            price = entry.get('price') if boxed else None
            blocked = ident not in self.rows or ident in lost or ident in self.gone or ident in self.cart_ids()
            if blocked or any(ident == i for _, i in fits):
                continue
            number = isinstance(price, (int, float)) and not isinstance(price, bool)
            fits.append((float(price) if number else float('inf'), ident))
        return fits

    def replacements(self, lost: list[str]) -> list[str]:
        if not self.judges():
            return []
        pool = (i for i in reversed(self.seen_order) if i not in lost and i not in self.gone and not self.sold_out(i))
        records = [_dump(_clip(self.full.get(i) or self.rows.get(i), 200))[:1200] for _, i in zip(range(25), pool)]
        if not records:
            return []
        sections = (
            ('REQUEST:', self.request),
            ('REQUIREMENTS IN FORCE:', self.ledger()),
            ('SOLD-OUT CART LINE:', '\n'.join('{}: {}'.format(i, self.record_of(i)) for i in lost)),
            ('CART NOW:', self.cart_text()),
            ('OTHER LISTING RECORDS SEEN (newest first):', '\n'.join(records)),
        )
        prompt = SWAP + ''.join('\n\n' + head + '\n' + body for head, body in sections)
        got = self.ask_json(prompt, self.judges()[::-1], 3500)
        fits = self._k0607_fit_entries(got, lost)
        if self.brief.get('pick') == 'cheapest':
            ranked = [i for _, i in sorted(fits, key=lambda f: f[0])]
        else:
            ranked = [i for _, i in fits]
        self.trace.append({'kind': 'swap', 'lost': lost, 'fits': fits})
        return ranked[:4]

    def _k0607_audit_more(self, got: Any, named: dict[str, list[str]]) -> Any:
        short = [str(n) for n in range(1, len(self.items) + 1) if str(n) not in named]
        if not short:
            return got
        rows = [text for text in map(str, _items((got or {}).get('open'))) if text in self.rows and text not in self.opened and not self.sold_out(text)]
        if not (rows and self.open_rows(rows)):
            return got
        self.trace.append({'kind': 'audit_open', 'short': short, 'rows': rows[:6]})
        again = self.audit_call()
        named.update(self.audit_fits(again))
        return again or got

    def audit(self) -> str:
        if self.audited or not self.judges():
            return ''
        self.audited = True
        got = self.audit_call()
        named = self.audit_fits(got)
        got = self._k0607_audit_more(got, named)
        if not named:
            return ''
        self.lead_items = named
        self.leads = [i for ids in named.values() for i in ids]
        listed = '; '.join('item {}: {}'.format(k, ', '.join(v)) for k, v in named.items())
        why = ' ({})'.format(got.get('reason')) if got.get('reason') else ''
        return 'A closer review judges that these listings could fit: {}{}. Open them and buy whatever really fits; end without buying only when every one of them fails.'.format(listed, why)

    def _k0607_audit_record(self, ident: str) -> str:
        record = self.full.get(ident) if ident in self.full else None
        if record:
            return 'OPENED ' + _dump(_clip(record, 200))[:1200]
        return 'ROW ' + _dump(_clip(self.rows.get(ident), 120))[:500]

    def audit_call(self) -> dict[str, Any] | None:
        ordered = sorted(reversed(self.seen_order), key=lambda i: i not in self.full)
        pool = (i for i in ordered if not self.sold_out(i))
        records = [self._k0607_audit_record(i) for _, i in zip(range(30), pool)]
        if not records:
            return None
        prompt = AUDIT + '\n\nREQUEST:\n' + self.request + '\n\nREQUIREMENTS IN FORCE:\n' + self.ledger() + '\n\nLISTING RECORDS SEEN (newest first):\n' + '\n'.join(records)
        judges = self.judges()
        got = self.ask_json(prompt, [LIGHT] if judges else [], 4000)
        retry = HEAVY in judges and not self.no_credit and not self.audit_fits(got)
        if retry:
            got = self.ask_json(prompt, [HEAVY], 4000) or got
        self.trace.append({'kind': 'audit', 'got': got})
        return got

    def _k0607_live_ids(self, value: Any) -> list[str]:
        return [text for text in map(str, _items(value)) if text in self.rows and not self.sold_out(text)][:4]

    def audit_fits(self, got: dict[str, Any] | None) -> dict[str, list[str]]:
        fits = (got or {}).get('fits')
        if not isinstance(fits, dict):
            return {}
        pairs = [(str(k), self._k0607_live_ids(v)) for k, v in fits.items()]
        named = dict(pairs)
        return {k: named[k] for k in named if named[k]}

    def _k0607_open_plan(self, rows: list[str]) -> list[tuple[str, dict[str, Any]]] | None:
        many, joiner = self.compare_target(), self.roles.get('compare')
        tool = self.facts_tool()
        target = self.single_target(tool)
        if many and joiner and not self.compare_bare():
            return [(joiner, {many: rows[:self.compare_room()]})]
        if tool and target:
            return [(tool, {target: i}) for i in rows[:2]]
        return None

    def _k0607_open_step(self, step: tuple[str, dict[str, Any]]) -> str:
        name, raw = step
        faults: list[str] = []
        args = _shape(raw, self.schemas.get(name), 'args', faults)
        if faults:
            return 'fault'
        reply = self.act(name, args)
        if reply is None or self.finished:
            return 'stop'
        self.observe(name, reply.get('observation'))
        return 'ok'

    def open_rows(self, rows: list[str]) -> bool:
        plan = self._k0607_open_plan(rows)
        if plan is None:
            return False
        sketch = {'#{}'.format(n): 1 for n in range(len(self.items))}
        cart_steps = len(self.cart_calls(sketch, []) or self.items)
        if self.left() < len(plan) + max(5, self.tail() + cart_steps):
            return False
        before = len(self.full)
        outcome = next((state for state in map(self._k0607_open_step, plan) if state != 'ok'), 'ok')
        if outcome == 'fault':
            return False
        self.trace.append({'kind': 'audit_open', 'rows': rows, 'opened': len(self.full) - before})
        return len(self.full) > before

    @staticmethod
    def _k0607_object_list(spec: Any) -> bool:
        if not (isinstance(spec, dict) and 'array' in _kinds(spec)):
            return False
        shape = spec.get('items')
        return isinstance(shape, dict) and isinstance(shape.get('properties'), dict)

    @staticmethod
    def _k0607_first_key(props: dict[str, Any], test: Any) -> Any:
        return next((k for k, s in props.items() if isinstance(s, dict) and test(s)), None)

    def _k0607_drop_call(self, name: str, props: dict[str, Any], target: str, mode: Any, count: Any, ident: str) -> dict[str, Any] | None:
        have = self.cart_lines.get(ident, 1)
        if mode:
            return {target: ident, mode: props[mode]['enum'][1], **({count: have} if count else {})}
        if count and self.cart_sets(name):
            return {target: ident, count: 0}
        floor = props[count].get('minimum') if count else None
        if isinstance(floor, int) and floor <= -have:
            return {target: ident, count: -have}
        return None

    def cart_calls(self, lines: dict[str, int], drop: list[str]) -> list[dict[str, Any]] | None:
        name = self.roles.get('cart') or ''
        schema = self.schemas.get(name) or {}
        props = schema.get('properties') or {}
        nested = next((key for key, spec in props.items() if self._k0607_object_list(spec)), None)
        if nested is not None:
            return self._k0607_nested_calls(nested, props[nested]['items']['properties'], lines)
        texts = [k for k, s in props.items() if self._k0607_free_text(s)]
        firsts = (
            next((k for t, k in sorted(self.id_args) if t == name and k in texts), None),
            next((k for k in schema.get('required') or [] if k in texts), None),
            texts[0] if len(texts) == 1 else None,
        )
        target = next((k for k in firsts if k), None)
        count = self._k0607_first_key(props, lambda s: 'integer' in _kinds(s))
        mode = self._k0607_first_key(props, lambda s: isinstance(s.get('enum'), list) and len(s['enum']) >= 2)
        if target is None:
            return None
        drops = [self._k0607_drop_call(name, props, target, mode, count, ident) for ident in drop]
        adds = self._k0607_add_calls(name, props, target, mode, count, lines)
        return None if adds is None or None in drops else drops + adds

    def _k0607_nested_calls(self, key: str, inner: dict[str, Any], lines: dict[str, int]) -> list[dict[str, Any]] | None:
        id_key = self._k0607_first_key(inner, lambda s: 'string' in _kinds(s) and 'enum' not in s)
        count_key = self._k0607_first_key(inner, lambda s: 'integer' in _kinds(s))
        if not id_key:
            return None
        entry = (lambda i, n: {id_key: i, count_key: n}) if count_key else (lambda i, n: {id_key: i})
        return [{key: [entry(i, n) for i, n in lines.items()]}]

    def _k0607_add_calls(self, name: str, props: dict[str, Any], target: str, mode: Any, count: Any, lines: dict[str, int]) -> list[dict[str, Any]] | None:
        held = self.cart_ids()
        changes = [(ident, want, self.cart_lines.get(ident, 0) if ident in held else 0) for ident, want in lines.items()]
        changes = [entry for entry in changes if entry[1] != entry[2]]
        if any(have for _, _, have in changes) and not self.cart_sets(name):
            return None
        extra = {mode: props[mode]['enum'][0]} if mode else {}
        return [{target: ident, **extra, **({count: want} if count else {})} for ident, want, _ in changes]

    def _k0607_item_index(self, number: Any) -> int | None:
        found = re.search('\\d+', str(number))
        if found:
            return int(found.group())
        return 1 if len(self.items) == 1 else None

    def lead_covers(self) -> bool:
        covered = {self._k0607_item_index(number) for number, ids in self.lead_items.items() if any(not self.sold_out(i) for i in ids)}
        return bool(self.items) and covered >= set(range(1, len(self.items) + 1))

    def _k0607_kind(self, cat_key: Any, ident: str) -> str:
        if not cat_key:
            return ident
        return str((self.rows.get(ident) or {}).get(cat_key) or '').strip().lower()

    def _k0607_lead_plan(self, cat_key: Any) -> dict[str, int]:
        plan: dict[str, int] = {}
        for number, ids in self.lead_items.items():
            index = self._k0607_item_index(number)
            pick = next((i for i in ids if not self.sold_out(i)), None)
            if not (pick and index and 1 <= index <= len(self.items)):
                continue
            if self._k0607_kind(cat_key, pick) in {self._k0607_kind(cat_key, p) for p in plan}:
                continue
            plan[pick] = self.items[index - 1].qty
        return plan

    def _k0607_set_cart(self, cart: str, calls: list[dict[str, Any]]) -> list[str] | None:
        done: list[str] = []
        for raw in calls:
            faults: list[str] = []
            args = _shape(raw, self.schemas.get(cart), 'args', faults)
            if faults:
                return None
            reply = self.act(cart, args)
            if reply is None or self.finished:
                return None
            self.note_cart(cart, args)
            self.observe(cart, reply.get('observation'))
            done.append(_dump(args))
        return done

    def _k0607_still_sound(self, lines: dict[str, int]) -> bool:
        self.reread_offers()
        self.check_cart(list(lines), SPEND_HARD)
        if not self.verdicts.get(self.check_key(list(lines))):
            return False
        return not (self.left() < 1 or self.finished or any(self.sold_out(i) for i in lines))

    def _k0607_checkout_once(self, buy: str, args: dict[str, Any], lines: dict[str, int], drop: list[str], replies: list[str]) -> bool:
        go, said = self.gate('order')
        if said:
            replies.append(said)
        if not go:
            return True
        reply = self.act(buy, args)
        self.trace.append({'kind': 'completed', 'lines': lines, 'drop': drop, 'reply': _clip(reply, 200)})
        if reply is None:
            return True
        self.buys += 1
        if not reply.get('finished'):
            self.refused_at = self.step
        self.observe(buy, reply.get('observation'))
        replies.append(self.show(reply.get('observation')))
        return bool(self.finished or reply.get('finished'))

    def _k0607_basket(self) -> tuple[dict[str, int], list[str]] | None:
        cat_key = self.category_key()
        kind = lambda ident: self._k0607_kind(cat_key, ident)
        plan = self._k0607_lead_plan(cat_key)
        if self.confirmed not in plan:
            return None
        planned = set(map(kind, plan))
        rest = [i for i in self.cart_ids() if i not in plan]
        keep = {i: self.cart_lines.get(i, 1) for i in rest if not self.sold_out(i) and kind(i) not in planned}
        drop = [i for i in rest if i not in keep]
        if len(plan) + len(set(map(kind, keep))) < len(self.items):
            return None
        return {**keep, **plan}, drop

    def _k0607_basket_checked(self, lines: dict[str, int], room: int) -> bool:
        for prepare in (self.fill_facts, self.show_links):
            prepare(list(lines), room)
        self.check_cart(list(lines), SPEND_HARD)
        return bool(self.verdicts.get(self.check_key(list(lines))))

    def complete_cart(self) -> str:
        cart, buy = self.roles.get('cart'), self.roles.get('buy')
        if self.completed or not self.confirmed or self.sold_out(self.confirmed) or not (cart and buy):
            return ''
        self.completed = True
        basket = self._k0607_basket()
        if basket is None:
            return ''
        lines, drop = basket
        calls = self.cart_calls(lines, drop)
        if not calls or self.left() < len(calls) + 1 or not self._k0607_basket_checked(lines, len(calls) + 3):
            return ''
        done = self._k0607_set_cart(cart, calls)
        if done is None:
            return ''
        faults: list[str] = []
        args = self._k0607_end_args(buy, 'buy_args', faults)
        if faults:
            return ''
        replies: list[str] = []
        for attempt in (0, 1):
            if attempt and not self._k0607_still_sound(lines):
                break
            if self._k0607_checkout_once(buy, args, lines, drop, replies):
                break
        if not replies:
            return ''
        return 'Not run (Cairn acted instead): {} passed the independent check, so Cairn arranged the cart itself ({}) and placed the order. What the store answered: {}'.format(self.confirmed, '; '.join(done), ' | after that: '.join(replies))

    def _k0607_closing(self, role: str, key: str, name: str, args: dict[str, Any]) -> bool:
        if self.roles.get(role) != name:
            return False
        fixed = self.brief.get(key)
        return all(args.get(k) == v for k, v in (fixed if isinstance(fixed, dict) else {}).items())

    def is_buy(self, name: str, args: dict[str, Any]) -> bool:
        return self._k0607_closing('buy', 'buy_args', name, args)

    def is_refuse(self, name: str, args: dict[str, Any]) -> bool:
        return self._k0607_closing('refuse', 'refuse_args', name, args)

    def offered(self) -> list[dict[str, Any]]:
        left = self.left()
        ask = self.roles.get('ask')
        ends = {self.roles.get('buy'), self.roles.get('refuse')} - {None}
        tiers = (
            (lambda: left <= self.tail(), ()),
            (lambda: left <= self.tail() + 3, ('cart', 'cart_view')),
            (lambda: left <= len(self.items) + 5 and self.buys == 0, ('cart', 'cart_view', 'offer')),
        )
        extra = next((roles for test, roles in tiers if test()), None)
        tools = [t for t in self.tools if t['function']['name'] != ask or self.message_args('x' * 200) is None]
        if extra is None or not ends:
            return tools
        keep = ends | {self.roles.get(r) for r in extra}
        return [t for t in tools if t['function']['name'] in keep] or tools

    @staticmethod
    def _k0607_free_text(spec: Any) -> bool:
        return isinstance(spec, dict) and 'string' in _kinds(spec) and 'enum' not in spec

    def quiet(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        schema = self.schemas.get(name) or {}
        required = schema.get('required') or []
        out = dict(args)
        texts = [(key, spec) for key, spec in (schema.get('properties') or {}).items() if self._k0607_free_text(spec)]
        for key, spec in texts:
            value = out.get(key)
            if value is None and key not in required:
                continue
            text = str(value or '')
            if not text or self.brief.get('quiet_decline') is not False or any(ident in text for ident in self.rows):
                out[key] = 'Sorry, nothing in the store meets all of your requirements, so I am not buying anything.'[:spec.get('maxLength', 200)]
        return out

    def _k0607_fix_id(self, value: Any) -> tuple[Any, str]:
        if isinstance(value, str) and value.strip() in self.rows:
            return (value.strip(), '')
        if not isinstance(value, str) or _id_like(value, True) or len(value.strip()) < 8:
            return (value, '')
        low = value.strip().lower()
        hits = [i for i, row in self.rows.items() if any(k != self.id_key and isinstance(v, str) and v.strip().lower().startswith(low) for k, v in row.items())]
        if len(hits) == 1:
            return (hits[0], '')
        if not hits:
            return (value, '{!r} is no listing id; use the id given in the result rows (the {} field)'.format(value, self.id_key))
        return (value, 'more than one listing has the text {!r} ({}); give a single listing id'.format(value, ', '.join(hits[:6])))

    def _k0607_id_field(self, name: str) -> str | None:
        movers = {self.roles.get(r) for r in ('cart', 'open', 'offer', 'compare')} - {None}
        if name not in movers or not self.id_key:
            return None
        props = (self.schemas.get(name) or {}).get('properties') or {}
        free = [k for k, v in props.items() if isinstance(v, dict) and 'enum' not in v and ('string' in _kinds(v) or 'array' in _kinds(v))]
        if len(free) != 1:
            return None
        if name != self.roles.get('cart') and (name, free[0]) not in self.id_args:
            return None
        return free[0]

    def resolve_ids(self, name: str, args: dict[str, Any]) -> tuple[dict[str, Any], str]:
        key = self._k0607_id_field(name)
        if key is None:
            return (args, '')
        out = dict(args)
        if key not in args:
            return (out, '')
        value = args[key]
        many = isinstance(value, list)
        fixed = list(map(self._k0607_fix_id, value if many else [value]))
        problem = next(filter(None, (p for _, p in fixed)), '')
        if problem:
            return (args, problem)
        out[key] = [v for v, _ in fixed] if many else fixed[0][0]
        return (out, '')

    def cart_sets(self, name: str) -> bool:
        specs = [s for s in (self.schemas.get(name, {}).get('properties') or {}).values() if isinstance(s, dict)]
        if any(isinstance(s.get('enum'), list) and len(s['enum']) >= 2 for s in specs):
            return False
        return any('integer' in _kinds(s) and s.get('minimum') == 0 for s in specs)

    @staticmethod
    def _k0607_removal(spec: dict[str, Any], args: dict[str, Any]) -> bool:
        for key, value in args.items():
            options = (spec.get(key) or {}).get('enum')
            if isinstance(options, list) and value in options[1:]:
                return True
        return False

    def _k0607_flip_out(self, ident: str) -> str:
        if self.flip_out.get(ident, 0) < 1:
            self.flip_out[ident] = self.flip_out.get(ident, 0) + 1
            return ''
        self.flip_turn = self.loop_calls
        self.trace.append({'kind': 'flip_lock', 'keep': ident})
        return 'Not run (no step used): {} was removed once before and then re-added, and the independent check rated it a cheaper listing meeting every requirement (other words for the same value still meet one). Keep the line as it is and check out.'.format(ident)

    def flip_lock(self, name: str, args: dict[str, Any]) -> str:
        spec = self.schemas.get(name, {}).get('properties') or {}
        removal = self._k0607_removal(spec, args)
        ident = next((v for v in args.values() if isinstance(v, str) and v in self.rows), None)
        if not ident:
            return ''
        better = set(self.better_seen[1]) if self.better_seen else set()
        if removal and ident in better and ident in self.cart_lines:
            return self._k0607_flip_out(ident)
        stays = not removal and self.flip_turn == self.loop_calls and ident not in better and ident not in self.cart_lines
        return 'Not run (no step used): {} would replace a line that is still in the cart (see above); adding {} now gives one item two lines.'.format(ident, ident) if stays else ''

    def whole_removal(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        spec = self.schemas.get(name, {}).get('properties') or {}
        count = self._k0607_first_key(spec, lambda s: 'integer' in _kinds(s))
        removal = self._k0607_removal(spec, args)
        ident = next((v for v in args.values() if isinstance(v, str) and v in self.cart_lines), None)
        if not (count and removal and ident) or count in args:
            return args
        held = self.cart_lines[ident]
        return {**args, count: min(held, spec[count].get('maximum', held))}

    def _k0607_cart_entries(self, spec: dict[str, Any], args: dict[str, Any], loose: Any):
        for key, value in args.items():
            if isinstance(value, str):
                if value in self.rows:
                    yield (value, loose, False)
                continue
            if not isinstance(value, list):
                continue
            shape = (spec.get(key) or {}).get('items') or {}
            if not value and isinstance(shape, dict) and (shape.get('type') == 'object' or 'properties' in shape):
                yield (None, None, True)
            for line in value:
                if isinstance(line, dict):
                    ident = next((v for v in line.values() if isinstance(v, str) and v in self.rows), None)
                    count = next((_count(v) for v in line.values() if not isinstance(v, str) and _count(v) is not None), 1)
                    yield (ident or None, count, True)
                elif isinstance(line, str) and line in self.rows:
                    yield (line, loose, False)

    def note_cart(self, name: str, args: dict[str, Any]) -> None:
        self.cart_touched = True
        self.cart_at = self.step
        spec = self.schemas.get(name, {}).get('properties') or {}
        removal = self._k0607_removal(spec, args)
        loose = next((_count(v) for v in args.values() if not isinstance(v, str) and _count(v) is not None), None)
        entries = list(self._k0607_cart_entries(spec, args, loose))
        lines = [(ident, count) for ident, count, _ in entries if ident is not None]
        if any(whole for _, _, whole in entries):
            self.cart_lines = {i: c for i, c in lines if c and c > 0}
            return
        sets = self.cart_sets(name)
        counted = any('integer' in _kinds(v) for v in spec.values() if isinstance(v, dict))
        for ident, count in lines:
            have = _k0607_units_after(self.cart_lines.get(ident, 0), count, removal, counted, sets)
            if have > 0:
                self.cart_lines[ident] = have
            else:
                self.cart_lines.pop(ident, None)

    def show(self, observation: Any) -> str:
        text = _dump(_clip(observation, SHOW_CHARS if self.records_in(observation) else TEXT_CHARS))
        return text if len(text) <= OBS_LIMIT else text[:OBS_LIMIT] + '...(cut)'

    def compare_target(self) -> str | None:
        schema = self.schemas.get(self.roles.get('compare') or '') or {}
        target = self._k0607_first_key(schema.get('properties') or {}, lambda s: 'array' in _kinds(s))
        if target and all(k == target for k in schema.get('required') or []):
            return target
        return None

    def compare_room(self) -> int:
        props = (self.schemas.get(self.roles.get('compare') or '') or {}).get('properties') or {}
        spec = props.get(self.compare_target() or '') or {}
        cap = spec.get('maxItems')
        if isinstance(cap, int):
            return cap
        if not self.compare_bad:
            return max(4, self.compare_ok)
        return max(2, min(self.compare_bad - 1, max(self.compare_ok, 2)))

    def _k0607_open_pick(self, call: dict[str, Any], opener: str, target: str) -> str | None:
        fn = call.get('function') or {}
        if fn.get('name') != opener or not isinstance(fn.get('arguments'), str):
            return None
        args = _json_obj(fn.get('arguments'))
        if not args or set(args) != {target}:
            return None
        ident = str(args.get(target) or '').strip()
        return ident if ident in self.rows and ident not in self.gone else None

    def join_opens(self, calls: list[dict[str, Any]]) -> list[dict[str, Any]]:
        opener, joiner = self.roles.get('open'), self.roles.get('compare')
        target = self.single_target(opener)
        many = self.compare_target()
        if not (opener and joiner and target and many) or joiner == opener or self.compare_bare():
            return calls
        found = ((n, self._k0607_open_pick(call, opener, target)) for n, call in enumerate(calls))
        picks = [(n, ident) for n, ident in found if ident is not None][:self.compare_room()]
        if len(picks) < 2:
            return calls
        chosen = {n for n, _ in picks}
        first = picks[0][0]
        ids = [i for _, i in picks]
        merged = {'id': calls[first]['id'], 'type': 'function', 'function': {'name': joiner, 'arguments': _dump({many: ids})}}
        out = [merged if n == first else {'id': call['id'], 'joined': True} if n in chosen else call for n, call in enumerate(calls)]
        self.trace.append({'kind': 'joined', 'ids': ids})
        return out

    def run_calls(self, calls: list[dict[str, Any]]) -> list[tuple[str, str]]:
        calls = self.join_opens(calls)
        phases = (self._k0607_vet, self._k0607_screen, self._k0607_checkout_holds, self._k0607_ending_holds)
        results: list[tuple[str, str]] = []
        for call in calls:
            job: dict[str, Any] = {'call': call, 'cid': call['id'], 'tools': {t['function']['name'] for t in self.offered()}, 'crowded': len(calls) > 1}
            note = next((said for said in map(lambda phase: phase(job), phases) if said is not None), None)
            results.append((job['cid'], self._k0607_fire(job) if note is None else note))
        return results

    def _k0607_cart_line(self) -> str:
        return '\nCart now: ' + self.cart_text()

    def _k0607_gatekeep(self, job: dict[str, Any], name: Any) -> str | None:
        menu = lambda: ', '.join(sorted(job['tools']))
        gates = (
            (lambda: self.finished, lambda: 'Not run: this episode has already ended.'),
            (lambda: name == self.roles.get('ask') and self.message_args('x' * 200) is not None, lambda: "Not run (no step used): every message to the shopper goes through Cairn's interviewer."),
            (lambda: name not in self.schemas, lambda: 'Not run (no step used): there is no such tool. Available: {}.'.format(menu())),
            (lambda: name not in job['tools'], lambda: 'Not run (no step used): not enough steps remain for that tool; pick one of: {}.'.format(menu())),
        )
        return next((text() for test, text in gates if test()), None)

    def _k0607_parsed(self, name: str, raw: Any) -> tuple[Any, str]:
        args = raw if isinstance(raw, dict) else _json_obj(raw) if (raw or '').strip() else {}
        if args is None:
            return (None, 'Not run (no step used): pass the arguments as one JSON object.')
        faults: list[str] = []
        args = _shape(args, self.schemas[name], 'args', faults)
        if faults:
            return (None, 'Not run (no step used): {}'.format('; '.join(faults[:6])))
        args, wrong = self.resolve_ids(name, args)
        return (None, 'Not run (no step used): {}.'.format(wrong)) if wrong else (args, '')

    def _k0607_trim_compare(self, job: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
        many = job['many'] = self.compare_target() if job['name'] == self.roles.get('compare') else None
        listed = args.get(many) if many else None
        if not (isinstance(listed, list) and len(listed) > self.compare_room() and self.compare_bad):
            return args
        room = self.compare_room()
        job['trimmed'] = '\n[Cairn] Only the first {0} listings went out, since this store compares at most {0} at once. Still unseen: {1}.'.format(room, ', '.join(map(str, listed[room:])))
        return {**args, many: listed[:room]}

    def _k0607_stock_guard(self, job: dict[str, Any]) -> str | None:
        name, args, target = job['name'], job['args'], job['target']
        viewing = bool(target) and name in (self.roles.get('open'), self.roles.get('offer'))
        if viewing and str(args.get(target)) in self.gone:
            return 'Not run (no step used): {} ran out of stock at step {} and stays gone. Swap its cart line for a different listing that fits.'.format(args[target], self.gone[str(args.get(target))])
        taking = name == self.roles.get('cart') and any((_count(v) or 0) < 0 for v in args.values() if not isinstance(v, str))
        if not taking:
            return None
        said = (self.cart_lines, _dump(self.cart_view) if self.cart_at <= self.cart_seen_at else '', self.cart_said)
        gone_line = next((v for v in args.values() if isinstance(v, str) and v in self.rows and all(v not in where for where in said)), None)
        return None if gone_line is None else 'Not run (no step used): the cart holds no {}, so there is nothing to remove. Cart now: {}'.format(gone_line, self.cart_text())

    def _k0607_vet(self, job: dict[str, Any]) -> str | None:
        call = job['call']
        if call.get('joined'):
            return 'Covered by the side-by-side view above (Cairn opened these listings together, one step).'
        fn = call.get('function') or {}
        name = job['name'] = fn.get('name')
        raw = fn.get('arguments')
        blocked = self._k0607_gatekeep(job, name)
        if blocked is not None:
            return blocked
        args, error = self._k0607_parsed(name, raw)
        if error:
            return error
        if name == self.roles.get('cart'):
            args = self.whole_removal(name, args)
            lock = self.flip_lock(name, args)
            if lock:
                return lock + self._k0607_cart_line()
        job['trimmed'] = ''
        job['args'] = self._k0607_trim_compare(job, args)
        job['target'] = self.single_target(name)
        return self._k0607_stock_guard(job)

    def _k0607_ending_gate(self, job: dict[str, Any]) -> str | None:
        name, args = job['name'], job['args']
        ending = job['ending'] = self.is_buy(name, args) or self.is_refuse(name, args)
        if ending and job['crowded']:
            return 'Not run (no step used): read your other results first, then send the finishing call by itself.'
        reserved = not ending and self.left() <= self.tail() and (self.roles.get('buy') or self.roles.get('refuse'))
        return "Not run (no step used): the final steps are reserved for checkout (after the shopper approves the basket, when that is due) or for ending with no purchase." if reserved else None

    def _k0607_fresh_args(self, job: dict[str, Any]) -> None:
        name, sent = job['name'], job['args']
        plain = {tool for role, tool in self.roles.items() if role != 'search'}
        fresh = job['fresh'] = name not in plain and self.query_is_new(name, sent)
        looked = self.first_look(name, sent, fresh)
        if looked != sent:
            job['trimmed'] += '\n[Cairn] New search, so Cairn requested page one instead (your call was {}).'.format(_dump(sent))
        job['args'] = self.row_ids(name, looked)
        return None

    def _k0607_repeat_guard(self, job: dict[str, Any]) -> str | None:
        name, args, ending = job['name'], job['args'], job['ending']
        if name == self.roles.get('search') and self.codes_dead and self.names_code(args):
            return "Not run (no step used): searching this store by model or part code returns nothing. Use words and values, browse the category, and read codes off the rows."
        mark = job['mark'] = name + _dump(args)
        if not ending and name != self.roles.get('cart') and mark in self.recent:
            return 'Not run (no step used): a repeat of your previous call with nothing changed; its result is above.'
        readers = job['readers'] = {self.roles.get(r) for r in ('search', 'open', 'offer', 'compare')} - {None}
        cached = self.read_cache.get(mark) if name in readers else None
        if cached and cached[0] == self.version:
            return 'Not run (no step used): an identical call at step {} gave this, with no change since:\n{}'.format(cached[1], cached[2][:3000])
        target = job['target']
        if not target or name not in readers or name == self.roles.get('compare'):
            return None
        key = str(args.get(target))
        if not (self.shown_already(name, key) or (name, key) in self.factless):
            return None
        return 'Not run (no step used): {} already showed all this view offers since the last change. Record: {}'.format(args[target], self.record_of(str(args[target])))

    def _k0607_keep_unseen(self, job: dict[str, Any]) -> str | None:
        name, args, many = job['name'], job['args'], job['many']
        listed = args.get(many) if many else None
        if not (isinstance(listed, list) and listed):
            return None
        keep = [i for i in listed if not self.shown_already(name, str(i))]
        if not keep:
            records = '\n'.join('{}: {}'.format(i, self.record_of(str(i))) for i in listed)
            return 'Not run (no step used): all of these listings already showed what this view offers since the last change. Records:\n' + records[:4000]
        if len(keep) < len(listed):
            job['trimmed'] += '\n[Cairn] Skipped {}: already fully shown, unchanged since.'.format(', '.join(str(i) for i in listed if i not in keep))
            job['args'] = {**args, many: keep}
            job['mark'] = name + _dump(job['args'])
        return None

    def _k0607_screen(self, job: dict[str, Any]) -> str | None:
        for stage in (self._k0607_ending_gate, self._k0607_fresh_args, self._k0607_repeat_guard, self._k0607_keep_unseen):
            said = stage(job)
            if said is not None:
                return said
        return None

    def _k0607_checkout_holds(self, job: dict[str, Any]) -> str | None:
        if not job['ending'] or self.left() <= 2:
            return None
        if self.is_buy(job['name'], job['args']):
            return self._k0607_buy_holds()
        return self._k0607_refuse_holds() if self.left() > 5 else None

    def _k0607_cart_fresh(self) -> str | None:
        stale = self.cart_touched and self.cart_at > self.cart_seen_at
        if not (stale and self.roles.get('cart_view') and self.left() > 5 and not self.rushed()):
            return None
        tool = self.roles['cart_view']
        faults: list[str] = []
        view_args = _shape({}, self.schemas.get(tool), 'args', faults)
        if faults:
            return None
        view = self.act(tool, view_args)
        if view is None:
            return None
        self.cart_view = view.get('observation')
        self.cart_seen_at = self.step
        change = self.observe(tool, self.cart_view)
        if not change:
            return None
        self.queued = []
        return 'Not run yet (no step used). Viewing the cart revealed a change: ' + change + self._k0607_cart_line() + '\nApply it, repair the cart if needed, then check out.'

    def _k0607_fit_hold(self, wait: str) -> str | None:
        misfit = self.fit_faults() if self.fit_holds < 2 and self.left() > self.tail() + 3 else []
        if misfit:
            self.fit_holds += 1
            self.trace.append({'kind': 'fit_hold', 'faults': misfit[:4]})
            return wait + 'A cart part is not compatible with the cart device: ' + '; '.join(misfit[:3]) + '. Replace the part (or the device), then check out.' + self._k0607_cart_line()
        coded = self.family_faults() if self.fam_holds < 1 and self.left() > self.tail() + 3 else []
        if not coded:
            return None
        self.fam_holds += 1
        if any('no seen listing' in f for f in coded):
            self.family_sweep(late=True)
            coded = self.family_faults() or coded
        self.trace.append({'kind': 'family_hold', 'faults': coded[:4]})
        return wait + "A cart line's text does not state that it fits the shopper's code: " + '; '.join(coded[:3]) + '. Pick instead a listing that names the code in its text, then check out.' + self._k0607_cart_line()

    def _k0607_count_hold(self, wait: str) -> str | None:
        faults = self.line_faults() if self.line_holds < 2 and self.left() > self.tail() + 2 else []
        only_counts = lambda: bool(faults) and all(' is held at ' in f for f in faults)
        if only_counts() and self.recount(self.count_fixes()):
            faults = self.line_faults()
        if only_counts():
            fixed = self.fix_counts(self.count_fixes())
            if fixed:
                faults = self.line_faults()
                if not faults:
                    self.line_holds += 1
                    return wait + 'Cairn adjusted the cart quantities on its own: ' + '; '.join(fixed) + '. Fix any line the store turned down, then check out.' + self._k0607_cart_line()
        if not faults:
            return None
        self.line_holds += 1
        self.trace.append({'kind': 'line_hold', 'faults': faults[:6]})
        return wait + 'The cart still differs from the request: ' + '; '.join(faults[:6]) + ". Repair those lines with the cart tool's own way of adding or removing units, and only then check out." + self._k0607_cart_line()

    def _k0607_buy_holds(self) -> str | None:
        wait = 'Not run yet (no step used). '
        hunted = self.hunt_cheaper()
        wider = self.wider_hold()
        if wider:
            return wider + self._k0607_cart_line()
        reread = self.reread_offers()
        if self.note_sold:
            self.find_sold()
        changed = self._k0607_cart_fresh()
        if changed:
            return changed
        swap = self.swap_hint()
        held = [] if self.held >= 2 else [i for i in self.cart_ids() if i in self.gone]
        if swap or held:
            if not swap:
                self.held += 1
            return wait + (swap or '{} in the cart has sold out: swap that line first.'.format(', '.join(held))) + self._k0607_cart_line()
        chain, hold = self.trail()
        if hold:
            return wait + chain + self._k0607_cart_line()
        for stage in (self._k0607_fit_hold, self._k0607_count_hold):
            said = stage(wait)
            if said:
                return said
        lines = self.cart_ids()
        read = self.fill_facts(lines, self.tail() + (1 if len(lines) >= 2 else 3))
        listing = lambda head: head + '\n'.join(read) + '\n' if read else ''
        moved = self.override_hint()
        if moved:
            return 'Not run yet. ' + listing("Attributes Cairn fetched (each cost one step):\n") + moved + self._k0607_cart_line()
        self.show_links(lines, self.tail() + 1)
        read += self.cheaper_rows()
        verdict = self.check_cart() or self.second_look()
        if verdict:
            seen = listing("Attributes Cairn fetched so the review could run (each cost one step):\n")
            lead = hunted + ' ' + self.below_cart() + '\n' if hunted else ''
            return 'Not run yet. ' + chain + lead + seen + verdict + self._k0607_cart_line()
        cheap = self.cheaper_fit_hint()
        if cheap:
            return wait + cheap + self._k0607_cart_line()
        if reread and self.cost > SPEND_SOFT:
            return "Not run yet (no step used). Fresh reads of the cart listings:\n" + reread + '\nIf every line is in stock and priced inside the budget, try checkout again; otherwise swap the bad line out first.'
        return None

    def _k0607_refuse_holds(self) -> str | None:
        wait = 'Not run yet (no step used). '
        pointed = self.refuse_trail()
        if pointed:
            return wait + pointed
        self.hunt_fits()
        nudge = self.family_nudge()
        if nudge:
            return wait + nudge
        review = self.audit()
        if review:
            return wait + review
        if not (self.leads and self.left() > 4) or self.refuse_blocks not in (0, 1):
            return None
        if self.refuse_blocks == 0:
            self.refuse_blocks = 1
            self.trace.append({'kind': 'refuse_blocked', 'leads': list(self.leads)})
            return wait + 'The review turned up listings that look like they fit: ' + ', '.join(self.leads) + '. Inspect them as needed, place the strongest match in the cart (the pick rule applies) and check out. End without a purchase only when each candidate clearly violates some requirement; then name the failing one in your text and send the ending call again.'
        self.refuse_blocks = 2
        first = self.leads[0]
        plan = self.planned_basket(first)
        self.check_cart(plan, SPEND_HARD)
        if not (self.verdicts.get(self.check_key(plan)) and first in self.leads):
            return None
        self.confirmed = first
        self.trace.append({'kind': 'refuse_blocked', 'confirmed': first})
        return wait + "An independent review judged {}'s records compliant with every requirement. Put it in the cart at the quantity asked for and check out; end without a purchase only if its record clearly violates a requirement.".format(first)

    def _k0607_finished_tag(self, done: str) -> str:
        return done + (' [episode finished]' if self.finished else '')

    def _k0607_late_lead(self) -> str | None:
        self.late_led = True
        first = next((i for ids in self.lead_items.values() for i in ids if not self.sold_out(i)), None)
        if not first:
            return None
        self.confirmed = first
        done = self.complete_cart()
        self.trace.append({'kind': 'late_lead', 'id': first, 'done': bool(done)})
        if done:
            return self._k0607_finished_tag(done)
        self.confirmed = None
        return None

    def _k0607_late_complete(self, lines: list[str], missing: list[str]) -> str:
        if self.confirmed:
            return ''
        first = next((i for i in self.leads if i in lines), None)
        if not first or len(missing) + 1 > self.left():
            return ''
        self.check_cart(list(lines), SPEND_HARD)
        if not self.verdicts.get(self.check_key(list(lines))):
            return ''
        self.confirmed = first
        done = self.complete_cart()
        self.trace.append({'kind': 'late_complete', 'id': first, 'done': bool(done)})
        return self._k0607_finished_tag(done) if done else ''

    def _k0607_late_decline(self) -> str | None:
        lines = [i for i in self.built if not self.sold_out(i)]
        seen = self.cart_view is not None and self.cart_at <= self.cart_seen_at
        held = self.cart_ids()
        missing = [i for i in lines if i not in held or (i in self.dropped and not seen)]
        if len(lines) < len(self.items) or len(missing) + 1 > self.left():
            return None
        self.late_held = True
        self.trace.append({'kind': 'late_decline_held', 'lines': lines, 'missing': missing})
        done = self._k0607_late_complete(lines, missing)
        if done:
            return done
        redo = 'Re-add {} at the quantities asked for, then check out.'.format(', '.join(missing)) if missing else 'Check out the cart unchanged.'
        return 'Not run yet (no step used). Ending with no purchase pays nothing when the store carries a fitting listing, and being low on steps does not prove it carries none. {} End without a purchase only when your searching showed that some requested item has no listing meeting its requirements; in that case send the ending call again.'.format(redo)

    def _k0607_ending_holds(self, job: dict[str, Any]) -> str | None:
        name = job['name']
        refusing = lambda: self.is_refuse(name, job['args'])
        if refusing() and self.left() <= 5 and not self.late_led and not self.confirmed and self.lead_covers():
            led = self._k0607_late_lead()
            if led:
                return led
        if refusing() and self.left() <= 5 and not self.late_held:
            late = self._k0607_late_decline()
            if late:
                return late
        if refusing() and not self.leads and not self.pushed and self.left() > min(self.max_steps // 3, PUSH_LEFT) and self.left() > 3:
            self.pushed = True
            return "Not run yet (no step used). {} steps remain, so try searches you have not run before ending: browse each requested item's category and page on with the token or offset the store gives back, try one-word value queries and other names for the property, and open listings that could fit. Only end with no purchase after that.".format(self.left())
        if refusing():
            done = self.complete_cart()
            if done:
                return self._k0607_finished_tag(done)
            job['args'] = self.quiet(name, job['args'])
        args = job['args']
        if self.is_buy(name, args):
            late = self.late_question()
            if late:
                return 'Not run yet. ' + late + self._k0607_cart_line()
        ending = job['ending']
        if ending and self.left() >= 2:
            go, said = self.gate('order' if self.is_buy(name, args) else 'end')
            if not go:
                return 'Not run yet. ' + said + self._k0607_cart_line()
            if said:
                job['trimmed'] = '\n[Cairn] ' + said + job['trimmed']
        if ending and self.is_buy(name, args) and self.left() == 2 and not self.anchor_done:
            self.anchor_view()
        return None

    def _k0607_compare_probe(self, job: dict[str, Any], observation: Any) -> None:
        many = job['many']
        listed = job['args'].get(many) if many else None
        if not isinstance(listed, list) or len(listed) < 2:
            return
        size = len(listed)
        shown = _dump(observation)
        if any(str(i) in shown for i in listed):
            self.compare_ok = max(self.compare_ok, size)
            return
        self.compare_bad = min(self.compare_bad or 999, size)
        job['trimmed'] += '\n[Cairn] The side-by-side view came back empty for {} listings: send no more than {} per call.'.format(size, self.compare_room())

    def _k0607_remember(self, job: dict[str, Any], observation: Any) -> None:
        name = job['name']
        self.recent = [*self.recent, job['mark']][-3:]
        for key, value in job['args'].items():
            batch = value if isinstance(value, list) else [value]
            if batch and all(isinstance(x, str) and x in self.rows for x in batch):
                self.id_args.add((name, key))
        self.absorb(observation)
        rows = self.records_in(observation) if name == self.roles.get('compare') else None
        if rows:
            self.facts_from[name] = self.facts_from.get(name, False) or any(_fact_block(r) for _, r in rows)
        if name in job['readers'] - {self.roles.get('search')}:
            self.note_view(name, observation)

    def _k0607_note_search(self, args: dict[str, Any], observation: Any) -> None:
        coded = self.names_code(args)
        found = bool(self.records_in(observation))
        if coded:
            self.code_tries += [found]
            self.codes_dead = len(self.code_tries) >= 2 and True not in self.code_tries
        if found:
            self.searched = [*self.searched, dict(args)][-8:]

    def _k0607_saw_cart(self, observation: Any) -> None:
        self.cart_view, self.cart_seen_at = observation, self.step

    def _k0607_fire(self, job: dict[str, Any]) -> str:
        name, args = job['name'], job['args']
        reply = self.act(name, args)
        if reply is None:
            return 'The call failed (network or server). Retry if you like.'
        observation = reply.get('observation')
        self._k0607_compare_probe(job, observation)
        self._k0607_remember(job, observation)
        plain = job['plain'] = {tool for role, tool in self.roles.items() if role != 'search'}
        paged = self._k0607_follow_ups(job, observation)
        self._k0607_learn_views(name, observation)
        effects = (
            ('cart', lambda: self._k0607_book_cart(name, args, observation)),
            ('search', lambda: self._k0607_note_search(args, observation)),
            ('cart_view', lambda: self._k0607_saw_cart(observation)),
        )
        for role, effect in effects:
            if name == self.roles.get(role):
                effect()
        if self.is_buy(name, args):
            self.buys += 1
            if not reply.get('finished'):
                self.refused_at = self.step
        return self._k0607_compose(job, reply, observation, paged, plain)

    def _k0607_follow_ups(self, job: dict[str, Any], observation: Any) -> str:
        if job['ending']:
            return ''
        searchy = job['name'] not in job['plain']
        steps = ((searchy, self.more_pages), (job['fresh'], self.last_page_first), (searchy, self.shorter_search))
        return ''.join(step(job['name'], job['args'], observation) for wanted, step in steps if wanted)

    def _k0607_learn_views(self, name: str, observation: Any) -> None:
        closing = (self.roles.get('cart'), self.roles.get('buy'), self.roles.get('refuse'), self.roles.get('ask'))
        if not self.single_target(name) or name in closing:
            return
        listing = self.ident(observation) if isinstance(observation, dict) else None
        if not listing:
            return
        self.note_facts(name, bool(_fact_block(observation)))
        if name == self.roles.get('open') and self.facts_from.get(name) is False:
            barred = (*closing, self.roles.get('search'))
            for tool in self.schemas:
                if tool == name or not self.single_target(tool) or self.facts_from.get(tool) is False or tool in barred or self.lists_things(tool):
                    continue
                self.roles['open'] = tool
                break
        if self.facts_from.get(name) is False and name != self.roles.get('open') and not self.roles.get('offer'):
            self.roles['offer'] = name
        if name == self.offer_tool():
            self.offer_seen[listing] = self.step

    def _k0607_book_cart(self, name: str, args: dict[str, Any], observation: Any) -> None:
        self.note_cart(name, args)
        self.cart_said = _dump(observation)
        self.recent = []
        counts = [c for c in (_count(v) for v in args.values() if not isinstance(v, str)) if c is not None]
        if counts:
            first = counts[0]
            for value in (v for v in args.values() if isinstance(v, str) and v in self.rows):
                if first > 0:
                    self.dropped.discard(value)
                elif not _in_rows(observation, value):
                    self.dropped.add(value)
        lines = [i for i in self.cart_ids() if not self.sold_out(i) and i not in self.dropped]
        if len(lines) >= len(self.built):
            self.built = lines

    def _k0607_reader_notes(self, job: dict[str, Any], observation: Any) -> list[str]:
        name, readers = job['name'], job['readers']
        if name not in readers:
            return []
        ids = [i for i, _ in self.records_in(observation)]
        notes = [self.family_lines(ids)]
        if name != self.roles.get('search') and not job['ending']:
            notes.append(self.kin_view(ids[:6]))
        return ['\n' + note for note in notes if note]

    @staticmethod
    def _k0607_lined(text: Any) -> str:
        return '\n' + text if text else ''

    def _k0607_zero_note(self, args: dict[str, Any], observation: Any) -> str:
        zero = any(_count(v) == 0 for v in args.values() if not isinstance(v, str))
        kept = zero and any(isinstance(v, str) and v in self.rows and _in_rows(observation, v) for v in args.values())
        return '\n[Cairn] That line is still in the cart after count 0: the tool adds counts to a line, so a negative count removes units.' if kept else ''

    def _k0607_loose_note(self, observation: Any) -> str:
        self.note_sold = False
        lines = self.loose_lines(observation)
        meaning = self.take_note(lines) if lines else None
        return '\n[note read] ' + meaning + '. Update your picks with this before checking out.' if meaning else ''

    def _k0607_sold_note(self, name: str, args: dict[str, Any], reply: dict[str, Any], observation: Any) -> str:
        buying = self.is_buy(name, args)
        refused = buying and not reply.get('finished')
        again = refused and any(line in self.spoken(observation) for line in self.sold_lines)
        loose = self.note_sold and (refused or (not self.note_named and not buying))
        seen = self.find_sold() if (loose or again) and self.cart_ids() and not self.finished else ''
        self.note_sold = False
        return "\n[Cairn re-read the cart's lines after the refusal]\n" + seen if seen else ''

    def _k0607_fit_notes(self, carting: bool) -> str:
        if not carting or self.finished:
            return ''
        misfit = self.fit_faults() if self.bound else []
        coded = self.family_faults()
        pieces = []
        if misfit:
            pieces.append('\n[Cairn] These lines do not fit each other yet: ' + '; '.join(misfit))
        if coded:
            pieces.append("\n[Cairn] The shopper's code is not covered yet: " + '; '.join(coded[:3]))
        return ''.join(pieces)

    def _k0607_queued_note(self) -> str:
        if not self.queued:
            return ''
        said = ' | '.join(self.queued)
        self.queued = []
        return "\n[notes seen on Cairn's own calls] " + said

    def _k0607_compose(self, job: dict[str, Any], reply: dict[str, Any], observation: Any, paged: str, plain: set) -> str:
        name, args, ending = job['name'], job['args'], job['ending']
        head = [self.show(observation), paged, job['trimmed']]
        if name not in plain and not ending:
            head.append(self.cheapest_here([observation] + self.paged_obs) + self.cap_ignored(name, args, observation))
        bare = ''.join(head)
        carting = name == self.roles.get('cart')
        notes = (
            lambda: self._k0607_lined(self.evidence(observation)),
            lambda: ''.join(self._k0607_reader_notes(job, observation)),
            lambda: self._k0607_zero_note(args, observation) if carting else '',
            lambda: self._k0607_loose_note(observation),
            lambda: self._k0607_sold_note(name, args, reply, observation),
            lambda: self._k0607_lined(self.swap_hint()),
            lambda: self._k0607_fit_notes(carting),
            self._k0607_queued_note,
        )
        text = bare + ''.join(note() for note in notes)
        if name in job['readers']:
            self.read_cache[job['mark']] = (self.version, self.step, bare)
        return text + ' [episode finished]' if reply.get('finished') else text

    def _k0607_end_args(self, tool: str, key: str, faults: list[str]) -> Any:
        raw = dict(self.brief.get(key) or {})
        if key == 'refuse_args':
            raw = self.quiet(tool, raw)
        return _shape(raw, self.schemas.get(tool), 'args', faults)

    def can_refuse(self) -> bool:
        refuse = self.roles.get('refuse')
        if refuse:
            faults: list[str] = []
            self._k0607_end_args(refuse, 'refuse_args', faults)
            return not faults
        return False

    def _k0607_spent(self) -> bool:
        return self.finished or self.left() <= 0

    def _k0607_cart_whole(self, holding: bool) -> Any:
        if not (holding and len(self.items) >= 2):
            return True
        whole = self.fill_short_cart() or not self.can_refuse()
        if not whole:
            self.trace.append({'kind': 'short_cart_refused', 'lines': self.cart_ids()})
            return whole
        if len(self.cart_ids()) >= 2:
            self.fill_facts(self.cart_ids(), self.tail())
            if self.left() >= 3 and self.model_room() > 5:
                self.show_links(self.cart_ids(), self.tail())
        return whole

    def _k0607_forced_buy(self, buy: str, again: bool) -> str | None:
        faults: list[str] = []
        args = self._k0607_end_args(buy, 'buy_args', faults)
        if faults:
            return None
        if self.left() >= 2:
            self.gate('order')
        if self._k0607_spent():
            return ''
        reply = self.act(buy, args)
        self.trace.append({'kind': 'forced_buy', 'reply': _clip(reply, 200)})
        if self._k0607_spent():
            return ''
        if reply is None or not again:
            return None
        self.buys += 1
        self.refused_at = self.step
        self.observe(buy, reply.get('observation'))
        return 'the store turned the checkout down: ' + self.show(reply.get('observation'))

    def _k0607_forced_refuse(self, refuse: str) -> str:
        faults: list[str] = []
        args = self._k0607_end_args(refuse, 'refuse_args', faults)
        if faults:
            return ''
        if self.left() >= 2:
            self.gate('end')
        if self._k0607_spent():
            return ''
        reply = self.act(refuse, args)
        self.trace.append({'kind': 'forced_refuse', 'reply': _clip(reply, 200)})
        if reply is None or self.finished:
            return ''
        self.observe(refuse, reply.get('observation'))
        return 'the store turned down ending with no purchase: ' + self.show(reply.get('observation'))

    def finish(self, again: bool=False) -> str:
        if self.finished or self.broke or self.left() <= 0:
            return ''
        buy, refuse = self.roles.get('buy'), self.roles.get('refuse')
        fresh = self.cart_view is not None and self.cart_at <= self.cart_seen_at
        holding = bool(self.cart_ids()) if fresh else bool(self.cart_lines)
        whole = self._k0607_cart_whole(holding)
        if self._k0607_spent():
            return ''
        may_buy = whole and buy and (holding or (self.cart_touched and not fresh and self.left() >= 2))
        said = self._k0607_forced_buy(buy, again) if may_buy else None
        if said is not None:
            return said
        return self._k0607_forced_refuse(refuse) if refuse else ''

    def _k0607_shortened(self, content: str) -> str:
        ids = [i for i in dict.fromkeys(re.findall('"([A-Za-z0-9][A-Za-z0-9_\\-:.]{5,40})"', content)) if i in self.rows][:20]
        return content[:400] + '...(old result cut; listings in it: {})'.format(', '.join(ids))

    def trim(self) -> None:
        if sum(len(_dump(m.get('content'))) for m in self.chat) <= HISTORY_LIMIT:
            return
        tools = [i for i, m in enumerate(self.chat) if m.get('role') == 'tool']
        for index in tools[:max(1, len(tools) // 2)]:
            content = self.chat[index].get('content') or ''
            if len(content) > 600:
                self.chat[index]['content'] = self._k0607_shortened(content)

    def _k0607_scout(self) -> str:
        stages = ((self.first_moves, True), (self.missed_musts, False), (self.cover_early, True), (self.missed_musts, False), (self.contrast_pass, True), (self.family_sweep, True))
        notes: list[str] = []
        for stage, keep in stages:
            if self.finished:
                continue
            said = stage()
            if keep and said:
                notes.append(said)
        return '\n'.join(notes)

    def _k0607_intro(self, opening: Any, moved: str) -> str:
        parts = ["SHOPPER'S REQUEST:\n" + self.request]
        if opening is not None:
            parts.append('\n\nWHAT THE STORE SHOWS FIRST:\n' + self.show(opening))
        if moved:
            parts.append('\n\nCairn ran a search per item and read a few listings of each (a step per read):\n' + moved + '\nWeigh them against the requirements; search more only for what is still missing.\n\n')
        else:
            parts.append('\n\nFirst search every item within its category and open a few listings in full; the interviewer needs to see what properties such listings carry.\n\n')
        parts.append(self.status())
        return ''.join(parts)

    def _k0607_wrap_up(self) -> None:
        turned = self.finish(again=True)
        if turned and not (self.finished or self.broke or self.no_credit) and self.left() > 1:
            self.chat.append({'role': 'user', 'content': '[Cairn] Cairn attempted to end the episode, but ' + turned + '\nAct on what the store says, then finish.\n' + self.status()})
            self.work(self.loop_calls + 10, SPEND_HARD + 0.01)
        if not self.finished:
            self.finish()

    def run(self) -> list[dict[str, Any]]:
        if self.finished:
            return self.trace
        self.read_request()
        self.trace.append({'kind': 'brief', 'brief': self.brief})
        opening = self.view.get('opening')
        if opening is not None:
            opening = _restore(opening)
            self.absorb(opening)
        moved = self._k0607_scout()
        self.env_gap = ENV_GAP
        self.chat = [{'role': 'system', 'content': GUIDE}, {'role': 'user', 'content': self._k0607_intro(opening, moved)}]
        self.work(LOOP_CALLS, SPEND_HARD)
        if not self.finished:
            self._k0607_wrap_up()
        self.trace.append({'kind': 'end', 'finished': self.finished, 'steps': self.step, 'cost': round(self.cost, 5), 'calls': self.calls})
        return self.trace

    def _k0607_try_turns(self, loop_cap: int, spend_cap: float) -> str | None:
        try:
            self.turns(loop_cap, spend_cap)
        except Exception as exc:
            return _k0607_crash(exc)
        return None

    def work(self, loop_cap: int, spend_cap: float) -> None:
        tries = 0
        while tries < CRASH_TURNS:
            tries += 1
            crash = self._k0607_try_turns(loop_cap, spend_cap)
            if crash is None:
                return
            self.trace.append({'kind': 'crash', 'error': crash})
            self.answer_open_calls()

    def answer_open_calls(self) -> None:
        at = next((n for n in reversed(range(len(self.chat))) if self.chat[n].get('tool_calls')), None)
        if at is None:
            return
        done = {m.get('tool_call_id') for m in self.chat[at + 1:]}
        open_ids = [call['id'] for call in self.chat[at]['tool_calls'] if call['id'] not in done]
        self.chat.extend({'role': 'tool', 'tool_call_id': cid, 'content': 'Unclear whether this call ran (an error interrupted it). Look at the state before sending it again.'} for cid in open_ids)
        self.chat.append({'role': 'user', 'content': self.status()})

    def _k0607_may_turn(self, loop_cap: int, spend_cap: float) -> bool:
        if self.finished or self.broke or self.left() <= 0:
            return False
        if self.loop_calls >= loop_cap or self.cost >= spend_cap:
            return False
        return self.clock() < LAST_TURN or (not self.cart_ids() and self.model_room() > EMPTY_ROOM)

    def _k0607_turn_models(self) -> list[str]:
        dear = self.act_tokens * HEAVY_TOKEN + self.cost > SPEND_HARD - HEAVY_ROOM
        if self.nocall_swap and dear:
            self.trace.append({'kind': 'heavy_skip', 'tokens': self.act_tokens, 'cost': round(self.cost, 4)})
        models = [HEAVY, LIGHT] if self.nocall_swap and not dear else [LIGHT, SPARE]
        self.nocall_swap = False
        return models

    def _k0607_missed(self) -> bool:
        self.misses += 1
        if self.no_credit or self.calls >= ALL_CALLS:
            return True
        if self.misses <= 2:
            return False
        if self.clock() >= OUTAGE_BY:
            return True
        time.sleep(BRIEF_GAP)
        return False

    def _k0607_tool_calls(self, message: dict[str, Any]) -> list[dict[str, Any]]:
        calls = []
        for number, call in enumerate(message.get('tool_calls') or []):
            if not isinstance(call, dict):
                continue
            fn = call.get('function') if isinstance(call.get('function'), dict) else {}
            raw = fn.get('arguments')
            if isinstance(raw, dict):
                parsed = raw
            else:
                parsed = _json_obj(raw) if isinstance(raw, str) and raw.strip() else {}
            cid = str(call.get('id') or 'k{}_{}'.format(self.loop_calls, number))
            calls.append({'id': cid, 'type': 'function', 'function': {'name': str(fn.get('name') or ''), 'arguments': _dump(parsed if isinstance(parsed, dict) else {})}})
        return calls

    def _k0607_nocall_fix(self, content: str) -> None:
        self.nocall_fixes += 1
        self.nocall_swap = True
        self.trace.append({'kind': 'nocall', 'n': self.nocall_fixes, 'text': content[:160]})
        names = ', '.join(t['function']['name'] for t in self.offered() if isinstance(t, dict) and isinstance(t.get('function'), dict))
        ran = 'the last store call, {}, worked fine'.format(self.last_ok) if self.last_ok else 'no store call was sent yet this episode'
        self.chat.append({'role': 'assistant', 'content': '(no call)'})
        self.chat.append({'role': 'user', 'content': '[Cairn] No tool call came with your reply. The store tools ({}) are all offered right now and {}; no result says any tool is missing. Make the next tool call now.\n'.format(names, ran) + self.status()})

    def _k0607_ask_first(self, content: str, calls: list[dict[str, Any]]) -> bool:
        committing = {self.roles.get('cart'), self.roles.get('buy'), self.roles.get('refuse')} - {None}
        due = not self.asked and self.roles.get('ask') and self.msgs_free() > 0 and any(c['function']['name'] in committing for c in calls) and self.left() > 8 and self.clock() <= ASK_BY
        if not due:
            return False
        self.chat.append({'role': 'assistant', 'content': content or None, 'tool_calls': calls})
        self.chat.extend({'role': 'tool', 'tool_call_id': call['id'], 'content': 'Not run (no step used): asking the shopper first.'} for call in calls)
        summary = self.interview()
        self.chat.append({'role': 'user', 'content': (summary or 'The interviewer had no question.') + '\n' + self.status()})
        return True

    def _k0607_post_replies(self, calls: list[dict[str, Any]], replies: list[tuple[str, str]]) -> None:
        last = len(replies) - 1
        for index, (cid, text) in enumerate(replies):
            self.chat.append({'role': 'tool', 'tool_call_id': cid, 'content': text + '\n' + self.status() if index == last else text})
        plan = self.value_template()
        searching = bool(plan) and all(c['function']['name'] == plan[0] for c in calls)
        self.search_streak = self.search_streak + 1 if searching else 0
        if self.search_streak < STALL_TURNS or self.stall_reads >= STALL_READS or self.finished:
            return
        self.search_streak = 0
        note = self.stall_read()
        if note:
            self.chat.append({'role': 'user', 'content': note + '\n' + self.status()})

    def _k0607_said(self, message: dict[str, Any]) -> str:
        content = message.get('content')
        if isinstance(content, str):
            return content
        return _dump(content) if content else ''

    def _k0607_one_turn(self, run: dict[str, int]) -> bool:
        if self.ready_to_ask():
            summary = self.interview()
            if summary:
                self.chat.append({'role': 'user', 'content': summary + '\n' + self.status()})
            return False
        self.trim()
        self.loop_calls += 1
        models = self._k0607_turn_models()
        message = self.think(self.chat, models, 3000, self.offered())
        if message is None:
            return self._k0607_missed()
        calls = self._k0607_tool_calls(message)
        content = self._k0607_said(message)
        if calls:
            run['idle'] = 0
            if not self._k0607_ask_first(content, calls):
                self.chat.append({'role': 'assistant', 'content': content or None, 'tool_calls': calls})
                self.trace.append({'kind': 'turn', 'text': content[:300], 'calls': [c['function'] for c in calls]})
                self._k0607_post_replies(calls, self.run_calls(calls))
            return False
        if self.nocall_fixes < NOCALL_FIXES and self.left() > 1:
            self._k0607_nocall_fix(content)
            return False
        run['idle'] += 1
        self.chat.append({'role': 'assistant', 'content': content or '(no call)'})
        self.chat.append({'role': 'user', 'content': 'Call a tool to go on.\n' + self.status()})
        return run['idle'] >= 3

    def turns(self, loop_cap: int, spend_cap: float) -> None:
        run = {'idle': 0}
        while self._k0607_may_turn(loop_cap, spend_cap):
            if self._k0607_one_turn(run):
                break

def _k0607_texts(node: Any, depth: int):
    if depth > 4:
        return
    if isinstance(node, str):
        yield node
        return
    kids = node.values() if isinstance(node, dict) else node if isinstance(node, list) else ()
    for kid in kids:
        yield from _k0607_texts(kid, depth + 1)


def _k0607_units_after(have: int, count: Any, removal: bool, counted: bool, sets: bool) -> int:
    if removal:
        if counted:
            return have - (count or 1)
        return have - count if count else 0
    if sets:
        return 1 if count is None else count
    return have + (1 if count is None else count)


def _k0607_crash(exc: BaseException) -> str:
    return '{}: {}'.format(type(exc).__name__, exc)[:400]


def _k0607_salvage(episode: Any, exc: BaseException) -> list[dict[str, Any]]:
    episode.trace.append({'kind': 'crash', 'error': _k0607_crash(exc)})
    try:
        if not episode.finished:
            episode.finish()
    except Exception as again:
        episode.trace.append({'kind': 'crash', 'error': _k0607_crash(again)})
    return list(episode.trace)


def agent_main(problem_data: dict[str, Any]) -> list[dict[str, Any]]:
    try:
        episode = Cairn(problem_data)
    except Exception as exc:
        return [{'kind': 'crash', 'error': _k0607_crash(exc)}]
    try:
        return list(episode.run())
    except Exception as exc:
        return _k0607_salvage(episode, exc)
__all__ = ['agent_main']
