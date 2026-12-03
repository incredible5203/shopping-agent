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
LONG_STEPS = 80  # (K2c) a step limit this high marks a long list task
LONG_SPEND = 1.5  # (K2c) its hard spend cap and call caps, times the short-task caps
WAITS = (4, 10, 20, 35)
WAIT_TOTAL = 45
BRIEF_BY = 120.0
BRIEF_GAP = 10.0
OUTAGE_BY = 150.0
BREAK_BASE = 2.0
BREAK_MAX = 20.0
MODEL_FAILS_MAX = 8
_BREAKER: dict[str, float] = {'until': 0.0, 'fails': 0.0}
COMMIT_SPARE = 2
COMMIT_TRIES = 2
LADDER_STEP = 2
SHOW_CHARS = 450
HUNT_STEPS = 24
ENV_GAP = 0.25
OPEN_GAP = 0.5
TABLE_KEYS = 18
CHEAPER_SHOWN = 4
OVERRIDE_MARK = r"\bnot (?:taken )?(?:from |to |by )?this\b|\brather than (?:to )?this\b|\binstead of this\b|\bfrom that (?:product|item|listing)\b|\b(?:another|a different) (?:product|listing|item)\b"
OVERRIDE_FOR = r"(?:for|as for|regarding) (?:its |the |this item's )?([a-z][a-z0-9 /\-]{1,40}?), (?:check|see|look at|look to|refer to|consult|go by|use|take it from|get it from)\b(.*)"
OVERRIDE_TAKE = r"(?:take|get) (?:its |the )?([a-z][a-z0-9 /\-]{1,40}?) from\b(.*)"
OVERRIDE_TAKEN = r"(?:its |the |this item's )?(?:whether it is )?([a-z][a-z0-9 /\-]{1,40}?) (?:comes|is to be taken|should be taken|must be taken|is taken|is copied|is borrowed|is drawn) from\b(.*)"
CHEAP_HOLDS = 2
CHEAP_LIMIT = r'\d|\b(?:at least|at most|minimum|maximum|under|over|below|above|between|up to|no more|no less|not|unlike|except|without|other than|same as|like the|near)\b'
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
RULE_FULL = 10  # (P2) a page this long whose count equals its rows may report the page, not the matches
RULE_KEEP = 10  # (K3) steps past the finish reserve and the free messages a word-rule probe leaves
SET_SHOWN = 2
# K7: a device's other name: a selling or naming verb, up to four words, 'as', then a model code
OTHER_NAME = '\\b(?<!not )(?:sold|known|marketed|branded|badged|offered|listed)\\b(?:\\s+\\w+){0,4}?\\s+as\\s+(?=(?-i:[A-Z][A-Za-z]{0,5}[ -]?\\d{3,6}\\b))([^.;]+)'
SET_SWAPS = 1
FIT_HOPS = 4
SET_DEVICES = 8
ADDING = '\\b(?:add\\w*|put\\w*|insert\\w*|increas\\w*|append\\w*|plus|place\\w*|includ\\w*)\\b'
REMOVING = '\\b(?:remov\\w*|take\\w*|delet\\w*|drop\\w*|decreas\\w*|releas\\w*|subtract\\w*|minus|out|clear\\w*)\\b'
MODE_WORD = '["\u201c\u2018\'`]([A-Za-z][A-Za-z_-]{1,23})["\u201d\u2019\'`]'
STOCK_OUT = '^(?:no|none|false|0|n)$|out[ _-]?of[ _-]?stock|sold[ _-]?out|unavailable|not[ _-]?available'
HUNT_WHOLE = 49
HUNT_GRACE = 25.0
HUNT_VALUE_CHARS = 30
ASK_WORDS = '\\b(?:one|each|single|first|time|many|much|several|list|once|separate\\w*|split|short\\w*|questions?|ask\\w*|turn|lot|too|all)\\b'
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
QUESTION_BY = 210.0
WIND_DOWN = 200.0
LAST_TURN = 255.0
EMPTY_ROOM = 12.0
LATE_BY = 190.0
LATE_STEPS = 8
SCARCE_MESSAGES = 2
LIST_SIZE = 12
LIST_MIXED = 8
LIST_STEPS = (1, 3)
LIST_STEPS_PAIR = (2, 8)
LIST_STEPS_MIXED = (2, 3)
LIST_FULL_LEFT = 2
PROBE_LABELS = 3
PROBE_FRESH = 1
LAST_PRODUCTS = 3
LAST_LABELS = 3
COND_IF = r"\b(?:should|if) the ([^.;]+?)'s ([^.;,]+?) (?:turns? out to be|is|be) ([^.;]+?), (?:then )?I(?:'d| would)? need the ([^.;]+?)'s ([^.;,]+?) to be ([^.;]+?)\s*(?:[.;]|$)"
COND_UNLESS = r"\bthe ([^.;]+?)'s ([^.;,]+?) must be ([^.;]+?), except (?:when|if) the ([^.;]+?)'s ([^.;,]+?) (?:is|are) ([^.;]+?)\s*(?:[.;]|$)"
PAIR_BACK = 4
LIST_REACH = 8
OKAY_ASK = 'Do you approve this basket as it is now, so I can place the order?'
SEARCH_REUSE = 12
SEEN_FOR_SHORT = 8
NAME_RECHECK = 3
CART_FREEZE = 4
EVENT_ROOM = 6
SWEEP_PROBES = 3
WALK_SHARE = 2
SWEEP_OPENS = 2
KEY_FLOOR = 2
BOUND = r'at (?:most|least)|up to|not? (?:more|less|fewer) than|(?:more|less|fewer) than|maximum|minimum'
LIMIT_LEAD = '(?:' + BOUND + '|under|over|below|above|beneath|within|between|max|min|not|no|non|without|except|unlike|other than)\\b'  # (I3) words that make a value a limit or an exclusion
UPPER = r'at most|up to|not? more than|(?:less|fewer) than|maximum'
KEY_HOLDS = 2
CAP_ROOM = 2
CHECKOUT_ROOM = 2
LOOP_TOKENS = 8000
LINK_CHECK = 'A description picks out one listing of a store; it may also mention the page that names that listing. Decide whether the page below is the listing it picks out: the page must show every value the description gives for THAT listing (its shop or brand, its kind of product and each property value; a value counts when the page states it under any attribute, in its title or in its description, in any spelling or spacing). The shop, brand and values of a page that names it are not that listing\'s values. Return ONE JSON object and nothing else: {"match": true or false, "missing": [the values described for that listing the page does not show]}'
VALUE_WALK = 4
DECLINE_PUSHES = 3
LINK_OPENS = 4
NOUN_TRIES = 3
ROW_OPENS = 3
HIT_LOG = 24
UNREAD_HOLDS = 2
UNREAD_READS = 6
UNREAD_SHOWN = 4
ROOM_SAID = r'\b(?:up to|at most|max(?:imum)?(?: of)?)\s+(\d{1,2})\s+(?:[a-z]+\s+)?[a-z]+s\b'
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
GUIDE = 'You are Cairn, a careful buyer working for one shopper in an online store. You can act only by calling the store\'s tools. The episode is graded 1 or 0: it earns 1 only when the finish is exactly right. A purchase must contain every requested item at the requested quantity, each meeting every requirement in force when you check out, inside the budget; or, when the store truly has nothing that meets everything, the episode must end with the no-purchase tool in the way the request asks.\n\nHOW THE STORE WORKS\n- Every tool call is one step and steps are limited; thinking costs nothing. Tool names, argument names and result shapes are particular to this store: read each tool\'s description and schema and use the exact argument names and allowed values.\n- Search tools can be narrow: a category filter, a keyword mode that may only read the first words of the query, a page size of a few rows, a token or offset for the next page. Compare the reported total with the rows you have seen and page on (with the exact token or offset the store gives) when the answer depends on seeing all of them. Keyword queries work best short and value-first (the wanted value plus the product noun); a store\'s search can read attribute values and shop names as well as titles and may want every word, so a few required values plus the noun can list nearly the whole fitting set, and a model or part code may find nothing (one try tells). A filtered search that returns no rows usually means the filter value or the filter parameter is wrong: retry with the label exactly as result rows show it, or with another filter parameter.\n- Search rows are summaries. Stores split a listing\'s record differently: one view can show its attributes (properties), another only its offer and description, and a side-by-side view may carry either. The ledger names the tool that shows attributes once Cairn knows it. Judge every requirement on a property from those attributes, so read them for each listing you may buy; one call that shows several listings saves steps when it shows what you need. Never open a listing again when nothing has changed since you read it.\n- Questions to the shopper are handled for you by Cairn\'s interviewer, so you never message the shopper yourself. Its answers arrive in the conversation and are added to the ledger.\n- The request can also ask for steps along the way: an approval, a message, something to check or read first. The ledger lists them. Cairn carries out the ones due just before the order or the ending itself when you call the checkout or the ending tool, so never wait for those and never end without a purchase because of them; do any others with the store\'s tools (product questions go through Cairn\'s interviewer).\n\nWHAT COUNTS AS A FIT\n- The kind of product is decided by the listing\'s category label: only the label that matches the requested item as a whole counts, never a neighbouring one.\n- A requirement on a property is met when the listing\'s attribute for that property states the value. Key spelling does not matter (spaces, underscores, camel case, prefixes), but a base or boost clock or frequency (keys such as base clock, base frequency, boost clock) does not state a processor speed or clock speed requirement, and neither does a GHz figure in the title or description of a listing whose attributes give only such a base or boost value; and one element of a comma or slash list is enough. Values match by their words: case, singular or plural and plain synonyms are fine, and a value that contains the required value\'s words counts ("deep teal" meets teal, "extra roomy fit" meets roomy). A value with different words does not count (an abbreviation or code is not the word it stands for, and "teal green" is not "sea green"). Units are converted before comparing numbers, limits include the edge value, and a range must lie wholly inside a limit.\n- An attribute whose key names the requirement\'s property (under that name or a plain synonym) decides: if it says something else, the listing fails whatever other keys or the title say. A value under a key that adds the item\'s own name to the property (a bag\'s "bag shape") counts even when the bare key ("shape") says something else. A key for a different property, even a related one (a handle colour is not the body\'s colour), decides nothing about the requirement. Cairn adds [evidence] lines after opened listings with the keys whose names match a requirement.\n- When the listing has no attribute for that property, the wanted value stated under another attribute (for example a list of styles or features that includes it) or in the title or description counts. A number of another kind does not (a weight is not a capacity), nor a bare figure whose text does not say what it measures.\n- When the category label itself states a requirement\'s value (a season or audience in the label), that requirement is met by the category. A listing under the requested label is that kind of product even when its title or description names something else, so judge it on the requirements, price and stock.\n- A requirement can point at another listing instead of giving a value ("the same X as the listing sold by <shop> with <property>", "within N of the X on the page of ..."). Resolve it first: find that listing (search its category, brand, shop or words), open its page in full with the single-item or side-by-side tool (a search row is not enough), and when that page refers you to a further listing for the property, find and open that one the same way; the last page gives the value; when the requirement asks for what goes with that listing\'s value (its partner, its counterpart) and the page names what its value pairs with, the requirement is that other value. The order counts only when every page of that chain was opened. The details that pick out that other listing (its shop, its kind, its own property values) only identify it: they are not requirements of the item you buy. When the wanted value is anything but that other listing\'s value, the rule excludes only listings sharing that exact value, and never end without a purchase because of it alone.\n- When a listing you are about to buy sends you to another page for more about it, look at that page before you buy.\n- When one requested item must fit another (an accessory for a device), choose the two together from the listings\' own words (a list of what it fits, a model or series code that both pages carry). When no accessory that meets its own requirements fits the device you picked, switch to another device that meets its requirements and that such an accessory fits; never end without a purchase while that switch is untried.\n- Respect exclusions and closed lists. Wishes ("ideally", "would be nice") are tie-breakers only.\n- Never buy an item that the store shows as sold out; the total (price times quantity, summed over every line) may not exceed the budget; equal is fine.\n\nCHOOSING\n- When the request asks for the cheapest (lowest total, smallest price), the order must hold the lowest-priced listing among ALL listings that fit. Find the whole fitting set (page through it: result rows are often in no price order, and Cairn reads the next pages of a short result itself), check candidates in ascending price, and take the first that fully fits. When a search takes a maximum price, use it: list the category below the price of your current best pick, so only cheaper candidates are left to check.\n- When the request asks for the most or least of some measure, compare every fitting listing on that measure and take the extreme; a listing that does not state the measure cannot win.\n- Otherwise any listing that meets everything is right: do not waste steps hunting for something better.\n- Cart each item as soon as you have opened a listing that meets every requirement for it (with a cheapest, most or least pick: once you have compared the fitting set), then move on. Stores often sell out a carted line soon after it is added, and an early cart leaves steps to replace it.\n- A request for several different items needs one cart line per item, each at its requested quantity.\n\nCHANGES WHILE YOU WORK\n- The shopper or the store can change things: a new budget, a requirement added or dropped, a price change, a listing sold out. They appear inside tool results, often when you try to check out (a refusal); a note counts whichever tool\'s result shows it, and the ledger lists the requirements in force. The episode goes on after a refusal: apply every change, fix the cart and check out again.\n- Price and stock can change silently: Cairn re-reads the cart\'s lines and looks at the cart when you call the checkout, so do not spend a turn on either.\n\nFINISHING\n- Put exactly the chosen lines in the cart (remove anything else), then check out with a call on its own.\n- End without a purchase only after a real search finds no listing that meets everything. Running short of steps proves nothing of the kind: then check out the best cart you have. Follow the request\'s wording for that ending, and when a remark is needed, keep it short and name no listing.\n- Every reply must call at least one tool. Keep your text short: what you know, then the next move.'
BRIEF = 'You prepare a shopping task for an agent. Read the shopper\'s request and the store\'s tools and return ONE JSON object (compact, no indentation, nothing else) with these keys:\n\n"items": a list with one entry per distinct product the shopper wants bought, each {"name": the kind of product in the request\'s words, "shelf": the store\'s category label for it when a tool lists labels (copy it exactly), or the category the request itself names for it ("a coat in rainwear" gives "rainwear"), else "", "quantity": units of that one listing (integer, 1 when not stated; a pair or a set that is one listing counts as 1), "musts": a list of firm requirements on that product, each "property: constraint" with the exact value, limit, exclusion or closed list. Name the property with the request\'s own word for it ("meant for a lakeside occasion" gives "occasion: lakeside", "a 12-inch blade" gives "blade length: 12 inch"); do not swap it for a neighbouring property. A must whose value is read from another listing is ONE must holding the whole description of that listing ("rim colour: unlike the rim colour of the kettle Ovarno sells with a glass lid"): words that describe that other listing (its shop, its kind, "with <property> <value> and <property> <value>" after it) stay inside that one must and are never musts of this product}. Never put price, budget, stock or quantity into musts. The story around the request (the person meant to use it, where it will stand, what went wrong before, the occasion behind it) is context, not a must, unless it states a property\'s value or limit outright; and never turn words that are part of what the product is called (a season or an audience named with the product) into musts: those belong to "name". A use or occasion the request makes a property of the product itself ("blazers for business wear", "a dress made for parties", "a bag, and it is for a wedding", "the occasion has to be party") IS a must on that property ("occasion: business"), unless the store\'s category label already names it; a particular person\'s event, a person or a setting the product is bought for ("to wear at his wedding", "for a colleague"), and how it should sit, feel or look in use, stay context. A product the request names in one phrase joined by "and" (one "I want ..." with one quantity, often the name of one store department) is ONE item; make separate items only when the request gives each product its own quantity or its own requirements.\n"budget": the most the shopper will pay in total as a number in the request\'s own unit, or null.\n"budget_unit": that unit in words (for example "cents"), or null.\n"budget_scope": "total" when the limit covers the whole order, "each" when it is per item, null when there is no limit.\n"in_stock_only": true unless the request clearly accepts items that are not available.\n"pick": "cheapest" when the request asks for the lowest price or smallest total, "most" or "least" when it asks for the extreme of some measure, else "any". Remarks that money is tight are not a pick rule.\n"pick_measure": what is maximised or minimised for "most"/"least", else "".\n"messages": how many messages the shopper allows the agent to send (integer), or null when not stated.\n"steps": how many steps, moves or tool calls the request allows (integer), or null.\n"lookups": a list of the musts (copied exactly) whose value must first be read from another listing the request points at, else [].\n"rules": a list of every instruction the request gives about how to work or how to end, each in at most 12 words.\n"wishes": a list of things the shopper would merely like.\n"ask_first": a list of things the request explicitly says to check with the shopper before choosing (empty when none).\n"process": a list of the steps the request requires the agent to take besides finding and buying the right items (getting the shopper\'s approval, telling or showing the shopper something, checking something with them, reading something first, using a particular tool), each {"step": what must be done, in at most 15 words, "when": "choose" (before the products are chosen), "order" (right before checking out) or "end" (just before ending without a purchase), "messages": how many messages to the shopper it takes (0 when none), "okay": true only when the step is asking the shopper to approve the basket or the order (their yes before checking out), false for telling or showing them something or asking anything else}; [] when the request asks for no such step. Requirements on the items, the budget, stock, the limits on messages and steps, and how to end when nothing fits are not steps.\n"quiet_decline": true when the request says not to suggest or name alternatives when nothing fits, false when it asks for them, null when it says nothing.\n"fits": a list of {"item": item number, "with": item number} for each requested item that the request says must work with, fit or suit ANOTHER requested item (the one the agent picks); [] when none.\n"roles": an object naming the exact tool for each job, or null when no tool does it: "search", "open" (shows one listing\'s attributes or properties; when two single-listing tools exist, the one whose description promises attributes, properties or specifications), "offer" (shows one listing\'s current offer, such as its price and stock, when that is a different tool from "open"), "compare" (several listings in full), "ask" (sends a message to the shopper), "cart" (changes the cart), "cart_view" (shows the cart), "buy" (checks out), "refuse" (ends without a purchase).\n"search_words": {"tool": the tool that searches listings by free words (when one tool lists a category and another takes words, the one that takes words), "field": its parameter that takes the words, "args": the fixed arguments that make it search by words (for a tool with a mode argument, that mode), else {}}.\n"buy_args": the fixed arguments that make the "buy" tool check out (for a tool with a mode argument, that mode), else {}.\n"refuse_args": the fixed arguments that make the "refuse" tool end without a purchase, else {}.\n'
PLAN = 'You choose the questions a shopping agent sends to a shopper. Shoppers hold a few firm preferences they did not write down, each about one property of one requested product. A question reveals a preference only when it names that exact property; a property the shopper has no view on gets "don\'t mind", and one the shopper does not think about at all gets a puzzled reply, so every property named spends part of a message.\n\nYou get the request, the items with what the request already settles for each, and a numbered list of attribute keys seen on opened listings of each item\'s category, with how many of the read listings carry the key, how many different values it shows among them, and example values. An unwritten preference may be on a property that no listed key names. A property a shopper keeps to themself is usually one that most of the read listings carry, that takes several different values among them, and that the request does not name.\n\nChoose the properties in this order:\n0. What the request itself asks you to check with the shopper (listed under ASK FIRST when there is any), each named by the property it is about.\n1. Hinted properties. The request\'s story often points at an unwritten preference without giving its value: a sentence about something the shopper cannot judge or leaves to you, someone whose taste decides, the product\'s looks or the setting it belongs in, the person meant to use or wear it, or what is inside it. For each such sentence, name the one property it points at and the item it is about, in the order the story gives them.\nName a hinted property by a listed key of that item when one fits the hint (a hint about who will wear it: the key for gender or audience; about its looks: the listed key for colour, pattern or finish that most of its listings carry); a property no listing of the item carries comes after the item\'s three most carried keys.\n2. Then the listed keys, ranked: favour the properties a buyer of that kind of product chooses between first (often its type or style, its form or fit, its size, capacity or dimensions, its material, colour or pattern, whichever that kind of product is bought by) and keys carried by most of the item\'s listings; once five or more listings were read, avoid keys seen on only one or two of them.\nSkip a property the request already settles for that item (a requirement names that property; a key whose values only repeat a required value, such as a pattern key showing the required decoration, is NOT settled), a second name for a property already chosen, a key whose values each list several purchase options at once, identifiers, model names, warranty and other logistics. Pack sizes, counts and quantities per pack are properties like any other, and a key marked [not the stated ...] is another property than that requirement, whatever words its name shares with it. Rank every item on its own: its hinted properties first, then its listed keys.\n"label" is the property\'s plain name: for a listed key, all of the key\'s words in plain spelling ("lid colour" for lidColour, "rim finish" for rim_finish; never shortened to "colour" or "finish"); only the property\'s name, no example values, no brackets, no second property.\nChoose up to COUNT for each item, best first. Return ONE JSON object and nothing else: {"ask": [{"item": item number, "label": "...", "hint": "at most 8 of the story\'s words it comes from, or an empty string"}]}, each item\'s picks in rank order'
HEAR = 'A shopping agent asked a shopper some questions. Read each answer and return ONE JSON object and nothing else:\n{"needs": [{"item": item number, "need": "property: constraint", "points": true when the value is to be read from another listing, else false}], "drop": [{"item": item number, "property": "a requirement the shopper now gives up"}], "free": [{"item": item number, "property": "..."}], "crowded": [numbers of the questions whose answer asks for the questions or topics to come one at a time, separately, in turn, or only the first one; never an answer that asks for fewer or simpler words, a shorter or plainer message, or says it missed the meaning, and never an answer that states a value], "budget": new total limit as a number or null}\n- "needs": every firm preference an answer states, with the exact value or limit and its unit ("at least 30 cm", "oval", "not wicker"). Name the need by the property the answer itself names, which may differ from the one asked about; several answers about one property make one need. Copy the value word for word as the answer says it, keeping its nouns and units ("at least 3 shelves", not "at least 3"); the value is only what a listing could state, from the wanted value or its limit word to its end, without the framing the answer puts around it ("oval" for "matching oval", "settled, with oval" or "oval and nothing else", "at least 30 cm" for "equal to at least 30 cm").\n- An answer can give the value by pointing at another listing (a value like, unlike or near the one on some shop\'s product, that product picked out by a few of its properties): that is ONE need on the property the answer names, with "points": true. Its value is the answer\'s own words copied exactly, from the comparison words to the end of that description, including what it says about a listing that page may name; never shorten or reword it. The properties describing the other product are not needs of this item.\n- "free": the property of each question the shopper said they do not mind about.\n- Folksy or roundabout wording that names a value still states that value. Wording that refuses to bargain over a value (it will not be traded, given up or changed) states that value as wanted; write \"not X\" only when the answer rejects X itself. An answer that turns away anything WITHOUT a value, or anything that does not give a value, wants that value itself: write the value, never \"without\" or \"not\" in front of it.'
NOTE = 'While a shopping agent works, the store showed this note (it may come from the shopper or the store). Return ONE JSON object and nothing else:\n{"kind": "change" when the note changes the task (budget, requirements, a price, availability, a refusal of the order), "error" when it only reports that a call was malformed or not accepted, "other" for anything else, "budget": the new total limit as a number in the request\'s unit, or null, "add": [{"item": item number, "need": "property: constraint"}], "drop": [{"item": item number, "need": "the requirement no longer wanted, as the ledger words it; when the note gives up a property the ledger does not list, that property as the note names it"}], "gone": [listing ids said to be unavailable], "sold_out": true when it says a chosen listing is gone, sold out or no longer available (even without naming it), "price_moved": true when it says a price changed, "freed": [{"item": item number, "words": "the words of that item\'s name, as the ledger shows it, that state a value of the property this note drops (for example \"waterproof\" in \"waterproof jacket\" when water resistance is dropped); never the words naming the kind of product"}] or [] when no such words, "summary": "one short sentence"}\nA replaced requirement is a drop of the old one plus an add of the new one. Report every change in the note. A note that only gives a requirement up adds no requirement.'
CHECK = 'You are the last check before a shopping agent checks out. Decide from the records shown whether this cart is exactly right.\nReading rules: a base or boost clock or frequency (keys such as base clock, base frequency, boost clock) does not state a processor speed or clock speed requirement, and neither does a GHz figure in the title or description of a listing whose attributes give only such a base or boost value; a requirement is met when the listing\'s attribute for that property states the value (any key spelling, one element of a list is enough, case, singular/plural and plain synonyms count, a value containing the required value\'s words counts, such as "deep teal" for teal, units converted, limits include the edge, a range must lie wholly inside); an attribute whose key names the same property as the requirement decides, and if it says something else the listing fails, though a value under a key that adds the item\'s own name to the property (a bag\'s "bag shape") counts even when the bare key ("shape") says something else; a key for a different property, even a related one (a handle colour is not the body\'s colour), decides nothing; when the listing has no attribute for that property, the wanted value stated under another attribute or in the title or description counts (a number of another kind does not: a weight is not a capacity; nor does a bare figure whose text does not say what it measures); a requirement the category label itself states is met by that category; the category label must match the requested item as a whole; a rule of being unlike another listing\'s value counts as met unless the records show that same value. Each requested item must appear as a separate cart line at the requested quantity, nothing else may be in the cart, nothing shown out of stock, and the total of price times quantity over all lines must be within the budget. The newest record of a listing wins.\nWhen the pick rule is cheapest, most or least, also look at the other listings shown: if one of them clearly fits every requirement and beats the cart\'s choice on that rule, the cart is wrong.\nReturn ONE JSON object and nothing else: {"ok": true or false, "problems": ["short, concrete problem", ...], "better": [listing ids that should replace a cart line, best first]}. Use ok=false only for a problem the records clearly show or a requirement no record addresses. When a requirement takes its value from another listing, the details that pick out that other listing (its shop, its kind, its own property values) only identify it: they are not requirements of the item in the cart.'
READING = 'a base or boost clock or frequency (keys such as base clock, base frequency, boost clock) does not state a processor speed or clock speed requirement, and neither does a GHz figure in the title or description of a listing whose attributes give only such a base or boost value; the listing\'s attribute for a property decides when its key names that same property (any key spelling, one element of a list is enough, synonyms and unit conversions count, a value containing the required value\'s words counts, such as "deep teal" for teal, limits include the edge); a value under a key that adds the item\'s own name to the property (a bag\'s "bag shape") counts even when the bare key ("shape") says something else; a key for a different property, even a related one (a handle colour is not the body\'s colour), decides nothing; when no attribute names that property, the wanted value stated under another attribute or in the title or description counts (a bare figure that does not say what it measures counts for nothing); a requirement the category label itself states is met by that category; the category label must match the item; a rule of being unlike another listing\'s value counts as met unless the records show that same value; out-of-stock listings and listings that break the budget do not fit.'
AUDIT = 'A shopping agent wants to end without buying because it thinks nothing fits. Check the listing records shown against the requirements, with these reading rules: ' + READING + '\nRecords marked ROW were seen only as a search result row: their page (the attributes) has not been read, so they can be neither passed nor failed on a property the row does not show.\nReturn ONE JSON object and nothing else: {"fits": {"item number": [listing ids that appear to meet every requirement, cheapest first, at most 4]}, "open": [ids of ROW listings of a requested kind, inside the budget, whose page could show that they fit, most promising first, at most 6], "reason": "one sentence"}'
UNMIX = 'A shopper\'s request was read into firm requirements on a product. Some requirements take their value from another listing the request points at, and the words that pick out that other listing (its kind, its shop, the properties named after it with "with ...") are sometimes read by mistake as requirements on the product being bought. Using the request\'s wording, say which of the OTHER REQUIREMENTS below only describe that other listing. Return ONE JSON object and nothing else: {"describe_other": [those requirements copied exactly; empty when every one is a real requirement on the product]}'
TRAIL = 'A shopping agent is about to check out. Some requirements take their value from another listing instead of stating it, and a listing\'s page can send the reader on to a further listing for that property. The order counts only when the agent has opened in full every listing along each such chain. Follow each requirement\'s chain from the requirement\'s own description, link by link, through the pages\' own words, using the records below (OPENED: the agent has opened that page; ROW: its page not read, seen only as a search result row or by its attributes).\nReturn ONE JSON object and nothing else: {"chains": [{"need": the requirement copied exactly, "links": [{"id": the listing id when a record below is that link, else "", "about": how the requirement or the previous page describes that listing, "find": "for a link not found: search words (its shop and the values the description gives)"}], "done": true when the last link is an OPENED page that states the property\'s value itself (also when the requirement asks for a value other than or unlike that one: the page\'s value is what it is measured against), else false, "value": the property\'s value as stated on that last page; when the requirement asks for what goes with that value and the page names what its value pairs with, that other value; or ""}]}\nA record is a link only when it matches the whole description of that link: the shop or brand, the kind of product AND every property value the description gives (for example "a 10 pieces multipack" rules out the same shop\'s listing with 10 capsules and no multipack); when no record matches all of it, that link is not found yet, even if the same shop sells other listings of that kind. Give "find" for such a link: the shop\'s name and the description\'s values, as a few search words.\nList each chain\'s links in order and stop at the first link whose page is not OPENED or not found, since its words are still unknown.'
GATE = 'A shopping agent is about to STAGE. The shopper\'s request asks for the steps below along the way. Decide from the numbered RECORD of what the agent has done whether each step due before this STAGE is done for the cart as it is now. A step counts as done only when a RECORD line shows it being done and, for a step about the cart or the order, that line comes after the cart last changed and its reply grants it; questions on a product\'s properties do not do a step.\nWhen a step is still missing, give the one store call that does it next: a tool from TOOLS with its arguments. A message to the shopper goes through the messaging tool: one short sentence or question about that step alone, in plain words, naming no product properties or values the step does not need. Give no call when every due step is done or when the messages or steps left cannot do the missing one.\nReturn ONE JSON object and nothing else: {"steps": [{"step": the step, "done": true or false, "lines": [the RECORD line numbers that show it done]}], "call": {"tool": "...", "args": {...}} or null, "hold": what a reply asks to change before going on, or "", "needs": [{"item": item number, "need": "property: constraint"} for each firm requirement such a reply states]}'
SWAP = "A listing in a shopping agent's cart has just sold out. Find replacements for that cart line among the other listing records shown, with these reading rules: " + READING + '\nReturn ONE JSON object and nothing else: {"fits": [{"id": listing id, "price": its price as a number as the record shows it} for every listing that appears to meet every requirement of the sold-out line\'s item, at most 6], "reason": "one sentence"}'
SHAPE = 'A store tool returned the result below. Name its parts by the exact keys the result and the tool\'s parameters use. Return ONE JSON object and nothing else: {"rows": the key of the list of listings, "count": the key holding how many listings matched in all (not how many are shown), or null, "next": the key holding the value that asks for the following page, or null, "next_arg": the tool parameter that takes that value, or null, "price": the key, inside a row, of the listing\'s price, or null, "stock": the key, inside a row, that says whether the listing can be bought now, or null}'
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
HUNT_FORMS = 2
GLUE_MAX = 3
LOOK_ALIKES = 2
LINK_SEARCHES = 3
LINK_ROWS = 3
LINK_FAMILIES = 12

def _codes(text: Any) -> list[str]:
    """Finds every model-code-shaped token in the text using the shared fit-
    code pattern, skipping matches that are only a capitalised word followed
    by a year. Each kept match is lowercased with runs of spaces and hyphens
    collapsed to single spaces, and the normalised codes are returned in the
    order found."""
    found = re.findall('\\b' + FIT_CODE + '\\b', str(text or ''))
    return [re.sub('[\\s-]+', ' ', c).strip().lower() for c in found if not re.fullmatch('[A-Z][a-z]+ (?:19|20)\\d\\d', c)]

def _code_family(word: str) -> str:
    """Checks whether a word, after trimming surrounding punctuation and
    lowercasing, has the shape of a model code: one to six letters, an
    optional hyphen, then either three to six digits or a short digit run
    followed by one to three x placeholders. Returns the letter prefix as
    the code family, or an empty string when the word does not fit that
    shape."""
    hit = re.fullmatch('([a-z]{1,6})-?(?:\\d{3,6}|\\d{1,5}x{1,3})', str(word).strip(',.;:()[]\'"').lower())
    return hit.group(1) if hit else ''

def _code_hit(pattern: str, code: str) -> bool:
    """Compares a pattern with a code after removing spaces and hyphens from
    both. When the pattern ends in a run of x placeholders right after a
    digit, it matches any code that starts with the part before the
    placeholders and has the same total length; otherwise the two squeezed
    strings must be identical. Returns True on a match."""
    wide, plain = (re.sub('[\\s-]+', '', pattern), re.sub('[\\s-]+', '', code))
    stem = wide.rstrip('x')
    if stem != wide and stem[-1:].isdigit():
        return plain.startswith(stem) and len(plain) == len(wide)
    return wide == plain

def _fit_marks(text: Any) -> dict[str, Any]:
    """Scans free listing text for compatibility evidence and returns a dict of
    findings. It picks up the bracketed part code a listing names for
    itself, model codes cited after model labels or alternate-name wording,
    and codes after positive compatibility phrases, splitting any exclusion
    clause off into a separate barred list and skipping negated phrases. It
    also collects per-part extra fit lists, a pointer to another part's
    details, and series family marks."""
    text = str(text or '')
    own = re.search('[\\[(]\\s*(?:part\\s+)?(' + PART_CODE + ')\\s*[\\])]', text, re.I)
    codes: list[str] = []
    for hit in re.finditer('\\bmodel\\s*(?:number|no\\.?|#|reference|ref\\.?|code)?\\s*[:.]?\\s*(?!(?:no|number|ref|reference|code)\\b)(' + FIT_CODE + ')\\b', text, re.I):
        codes += _codes(hit.group(1))
    for hit in re.finditer(OTHER_NAME, text, re.I):
        codes += _codes(hit.group(1))
    works: list[str] = []
    bars: list[str] = []
    for hit in re.finditer('\\b(?<!not )(?<!never )(?:works with|goes with|compatible with|fits)\\s*:?\\s+([^.;]+)', text, re.I):
        if not re.search('\\bpart\\s+' + PART_CODE + '\\s+also\\s+$', text[max(0, hit.start() - 40):hit.start()], re.I):
            cut = re.split('(?i)\\b(?:except|excluding|but not)\\b', hit.group(1), maxsplit=1)
            works += _codes(cut[0])
            bars += _codes(cut[1]) if len(cut) > 1 else []
    also = [(hit.group(1).upper(), _codes(hit.group(2))) for hit in re.finditer('\\bpart\\s+(' + PART_CODE + ')\\s+also fits\\s*:?\\s*([^.;]+)', text, re.I)]
    more = re.search('\\b(?:more|details|see|read)\\s+(?:on|at|under|about)?\\s*(?:the\\s+)?part\\s+(' + PART_CODE + ')', text, re.I)
    fam, named = _series_marks(text)
    return {'own': own.group(1).upper() if own else '', 'codes': codes, 'works': works, 'bars': bars, 'also': also, 'more': more.group(1).upper() if more else '', 'fam': fam, 'named': named}

def _series_marks(text: str) -> tuple[list[str], list[str]]:
    """Collects two kinds of model marks from text. First it gathers the
    uppercase prefixes of hyphenated series codes as families; then it
    removes those codes and any exclusion clause (except, excluding, not for
    and similar, up to the next period or semicolon) and gathers the
    remaining short letter-plus-digit marks. Returns both as sorted lists,
    so excluded models never count as supported ones."""
    fam = {hit.upper() for hit in re.findall('\\b([A-Za-z]{1,5}\\d{1,3})-\\d{2,7}\\b', text)}
    rest = re.sub('\\b[A-Za-z]{1,5}\\d{1,3}-\\d{2,7}\\b', ' ', text)
    rest = re.sub('(?i)\\b(?:except|excluding|but not|not for|not compatible with|does not (?:fit|take))\\b[^.;]*', ' ', rest)
    return sorted(fam), sorted({hit.upper() for hit in re.findall('\\b[A-Za-z]{1,5}\\d{1,3}\\b', rest)})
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
    """Decides whether a tool observation looks like a store error. Only dicts
    with one to three keys qualify: it returns True when a key matching the
    failure-key pattern holds a truthy value, or when the dict has a single
    string value of at most 40 characters with no spaces, like a bare status
    token. Everything else returns False."""
    if not isinstance(observation, dict) or not 0 < len(observation) <= 3:
        return False
    if any((value and re.search(FAIL_KEY, str(key), re.I) for key, value in observation.items())):
        return True
    only = next(iter(observation.values()))
    return len(observation) == 1 and isinstance(only, str) and 0 < len(only) <= 40 and ' ' not in only

def _plain(text: str) -> Any:
    """Turns a short text value into a native value. True and false words
    become booleans, none, null or empty text become None, and a plain
    number or money amount with an optional currency sign, comma thousands
    and decimals becomes an int or float. Numbers with a leading zero, and
    anything else, come back as stripped text."""
    bare = text.strip()
    low = bare.lower()
    if low in ('true', 'false'):
        return low == 'true'
    if low in ('none', 'null', ''):
        return None
    money = re.fullmatch('[$€£]?\\s?((?:\\d{1,3}(?:,\\d{3})+|\\d+)(?:\\.\\d+)?)', bare)
    if money and not re.match('0\\d', money.group(1)):
        number = float(money.group(1).replace(',', ''))
        return int(number) if number.is_integer() and '.' not in money.group(1) else number
    return bare

def _block_value(text: str) -> Any:
    """Parses a text block into a plain value with the plain-value parser. When
    the parse gives a boolean, or gives nothing although the text is non-
    empty, the stripped original text is returned instead so ordinary words
    are not turned into flags; otherwise the parsed value is returned."""
    found = _plain(text)
    return text.strip() if isinstance(found, bool) or (found is None and text.strip()) else found

def _pair(text: str, mark: str) -> tuple[str, str] | None:
    """Splits a line into a field name and value at the first occurrence of the
    given separator mark, also accepting a line that ends with the mark as a
    name with an empty value. Strips any list bullet from the name. Returns
    None when the mark is missing, the name does not look like a field name,
    or it is longer than five words; otherwise returns the name and trimmed
    value."""
    head, found, rest = text.partition(mark)
    if not found and text.endswith(mark.strip()):
        head, found, rest = (text[:-len(mark.strip())], mark, '')
    name = re.sub(LIST_BULLET, '', head).strip()
    if not found or not re.fullmatch(FIELD_NAME, name) or len(name.split()) > 5:
        return None
    return (name, rest.strip())

def _split_fields(text: str, between: str, mark: str) -> tuple[list[tuple[str, str]], int]:
    """Splits text on a separator into name and value pairs using the given
    pair mark, returning the pairs and how many named fields were found. It
    gives up with an empty result when the first part is not a pair. On
    newline splits a bare heading ending in a colon opens a field that
    absorbs the bulleted or indented lines below it, and parts that are not
    pairs are appended to the previous field."""
    parts = [p for p in text.split(between) if p.strip()]
    fields: list[tuple[str, str]] = []
    named = 0
    heading = -1
    if parts and not _pair(parts[0].strip(), mark):
        return ([], 0)
    for part in parts:
        bare = part.strip()
        if between == '\n' and heading >= 0 and (re.match(LIST_BULLET, part) or part[:1] in ' \t'):
            name, value = fields[heading]
            fields[heading] = (name, (value + '\n' if value else '') + bare)
            continue
        heading = -1
        if between == '\n' and bare.endswith(':') and re.fullmatch(FIELD_NAME, bare[:-1].strip()):
            fields.append((bare[:-1].strip(), ''))
            heading = len(fields) - 1
            named += 1
            continue
        pair = _pair(bare, mark)
        if pair:
            fields.append(pair)
            named += 1
        elif fields:
            name, value = fields[-1]
            fields[-1] = (name, value + between + bare)
    return (fields, named) if len(parts) else ([], 0)

def _attr_block(text: str) -> dict[str, Any] | None:
    """Tries to read a text value as named attributes, returning a dict, or
    None when it is under five characters or fits no form. Forms are tried
    in order: a JSON object, with a regex name and value salvage needing two
    pairs if parsing fails; name=value parts split on semicolons, pipes or
    newlines, where unnamed parts extend the previous value; bulleted name:
    value lines; and comma or semicolon separated name: value pairs with
    short values."""
    bare = text.strip()
    if len(bare) < 5:
        return None
    if bare[0] in '{[' and bare[-1] in '}]':
        try:
            parsed = json.loads(bare)
            return parsed if isinstance(parsed, dict) else None
        except (ValueError, RecursionError):
            found = dict(re.findall('[\'"]?([A-Za-z][\\w ./-]{0,38})[\'"]?\\s*[:=]\\s*[\'"]?([^,\'"}\\]]*)', bare))
            return {k.strip(): _plain(v) for k, v in found.items()} if len(found) >= 2 else None
    if '=' in bare:
        out: dict[str, Any] = {}
        last = ''
        parts = [p for p in re.split(';\\s+|;$|\\s\\|\\s|\\n', bare) if p.strip()]
        for part in parts:
            name, found, value = part.partition('=')
            if found and 0 < len(name.strip()) <= BLOCK_NAME and name.strip() not in out:
                last = name.strip()
                out[last] = _block_value(value)
            elif last:
                out[last] = f'{out[last]}; {part.strip()}'
            else:
                return None
        return out if len(out) >= 2 or (out and ':' not in last and len(last) <= 30 and len(bare) <= 90) else None
    lines = [line for line in bare.splitlines() if line.strip()]
    if len(lines) >= 2 and all((re.match(LIST_BULLET, line) for line in lines)):
        pairs = [_pair(line.strip(), ': ') for line in lines]
        if all(pairs):
            return {name: _plain(value) for name, value in pairs}
    for between in (', ', '; '):
        if between in bare and ': ' in bare:
            pairs = [_pair(part.strip(), ': ') for part in bare.split(between)]
            if len(pairs) >= 2 and all(pairs) and all(('.' not in name and len(value) <= BLOCK_VALUE for name, value in pairs)):
                return {name: _plain(value) for name, value in pairs}
    return None

def _record_text(text: str) -> dict[str, Any] | None:
    """Tries to read a flat text line as a record of named fields. For each
    field separator present it tries each pair mark, accepting a split only
    when enough fields are named both in count and as a share of the pieces,
    and when names are mostly distinct; the split with the most named fields
    wins and the first separator that yields one ends the search. Returns a
    dict keeping the first value per name, or None when no split qualifies."""
    best: tuple[int, list[tuple[str, str]]] | None = None
    for between in FIELD_MARKS:
        if between not in text:
            continue
        pieces = len([p for p in text.split(between) if p.strip()])
        for mark in PAIR_MARKS:
            fields, named = _split_fields(text, between, mark)
            if named < RECORD_FIELDS or named < (PAIR_SHARE if between == ', ' else FIELD_SHARE) * pieces:
                continue
            if len({name for name, _ in fields}) * 2 <= len(fields):
                continue
            if best is None or named > best[0]:
                best = (named, fields)
        if best:
            break
    if best is None:
        return None
    record: dict[str, Any] = {}
    for name, value in best[1]:
        if name in record:
            continue
        inner = _attr_block(value)
        record[name] = inner if inner else value.strip() if re.search(ID_FIELD, name, re.I) else _plain(value)
    return record

def _table_text(text: str) -> list[dict[str, Any]] | None:
    """Tries to read a block of text as a delimited table, dropping blank and
    ruler lines first. It returns None when fewer than two lines remain;
    otherwise it tests pipe, tab, semicolon and comma splits in turn and
    accepts the first where every row has the same width of at least three
    and the header cells all look like field names rather than numbers. The
    result is a list of row dicts keyed by header with cleaned values."""
    lines = [line.strip().strip('|').strip() for line in text.splitlines() if line.strip() and not re.fullmatch('[\\s|:+=-]+', line)]
    if len(lines) < 2:
        return None
    for between in ('|', '\t', ';', ','):
        cells = [[c.strip() for c in line.split(between)] for line in lines]
        size = len(cells[0])
        if size < 3 or any((len(row) != size for row in cells)) or not all((re.fullmatch(FIELD_NAME, c) for c in cells[0])):
            continue
        if any((re.fullmatch('[\\d.,$]+', c) for c in cells[0])):
            continue
        return [{name: _plain(c) for name, c in zip(cells[0], row)} for row in cells[1:]]
    return None

def _records_text(text: str) -> Any:
    """Tries to turn a free-text tool reply into structured records, returning
    None for text under 12 characters. JSON-looking text is parsed and
    restored; otherwise blank-line or line chunks become a record list when
    at least two parse, they cover four fifths of the chunks and share one
    first key. It then falls back to a table or single-record parse,
    retrying after stripping short markup tags and after turning wide gaps
    into colons."""
    bare = text.strip()
    if len(bare) < 12:
        return None
    if bare[0] in '{[':
        try:
            return _restore(json.loads(bare))
        except (ValueError, RecursionError):
            pass
    for parts in (re.split('\\n\\s*\\n', bare), bare.splitlines()):
        if len(parts) >= 2:
            rows = [_record_text(p) for p in parts]
            good = [r for r in rows if r]
            if len(good) >= 2 and len(good) * 5 >= len(parts) * 4 and len({next(iter(r)) for r in good}) == 1:
                return good
    found = _table_text(bare) if '\n' in bare and _record_text(bare) is None else _record_text(bare)
    if found is None and len(bare) <= TAG_TEXT and re.search('<[a-zA-Z/][^<>]{0,40}>', bare):
        plain = re.sub('</?(?:b|i|em|strong|span|a|u|small)\\b[^<>]{0,40}>', '', bare, flags=re.I)
        plain = re.sub('</t[dh]>\\s*<t[dh][^<>]{0,40}>', ': ', plain, flags=re.I)
        plain = re.sub('\\s*(?:<[^<>]{1,40}>\\s*)+', '\n', plain).strip()
        if plain != bare and len(plain) >= 12:
            return _records_text(plain)
    if found is None and '\n' in bare:
        lines = [re.sub('(?:[ ]{2,}|\t)', ': ', line.strip(), count=1) for line in bare.splitlines() if line.strip()]
        spaced = '\n'.join(lines)
        if spaced != bare:
            return _record_text(spaced)
    return found

def _block_text(text: str) -> Any:
    """Turns a text value into an attribute block when it is a list of
    key=value parts. It returns the text unchanged if it is very short, has
    no equals sign, or lacks semicolon, pipe or newline separators, and also
    when fewer than two parts result or any part is not a short key with an
    equals-separated value. Otherwise it returns the parsed block, falling
    back to the text."""
    if len(text) < 5 or '=' not in text or not re.search('; | \\| |\\n', text):
        return text
    parts = [p for p in re.split(';\\s+|;$|\\s\\|\\s|\\n', text.strip()) if p.strip()]
    if len(parts) < 2 or not all((re.fullmatch('[^=:]{1,40}=[^=]{0,200}', p.strip()) for p in parts)):
        return text
    return _attr_block(text) or text

def _pairs_block(rows: list[Any], in_record: bool) -> dict[str, Any] | None:
    """Turns a list of rows into one name-to-value dict when the rows are
    really label and value pairs, or returns None. It accepts two-key dicts
    sharing the same keys whose first key looks like a label field, two-item
    lists or tuples with a short string label, or, inside a record only,
    short strings split on a colon or equals sign. Any row with a nested
    value, an over-long label or value, or a wrong shape rejects the whole
    block."""
    if len(rows) < 2:
        return None
    out: dict[str, Any] = {}
    first = rows[0]
    if isinstance(first, dict):
        if any((not isinstance(r, dict) or set(r) != set(first) or len(r) != 2 for r in rows)):
            return None
        keys = list(first)
        if not re.search(PAIR_KEY, str(keys[0]), re.I):
            return None
        for row in rows:
            name, value = row[keys[0]], row[keys[1]]
            if not isinstance(name, str) or not 0 < len(name) <= BLOCK_NAME or isinstance(value, (dict, list)):
                return None
            out[name.strip()] = value
        return out
    if isinstance(first, (list, tuple)):
        for row in rows:
            if not isinstance(row, (list, tuple)) or len(row) != 2 or not isinstance(row[0], str) or isinstance(row[1], (dict, list)) or not 0 < len(row[0]) <= BLOCK_NAME:
                return None
            out[row[0].strip()] = row[1]
        return out
    if in_record and all((isinstance(r, str) for r in rows)):
        for row in rows:
            pair = _pair(row.strip(), ': ') or _pair(row.strip(), '=')
            if not pair or len(pair[1]) > BLOCK_VALUE or len(pair[0].split()) > 3:
                return None
            out[pair[0]] = _plain(pair[1])
        return out
    return None

def _column_rows(node: dict[str, Any]) -> dict[str, Any]:
    """Expands a column-style table inside a dict. It looks for a key holding a
    list of at least two field-name strings, then for another key whose rows
    are all lists with the same length as those headers, and replaces those
    rows with dicts mapping each header to its cell, dropping the header
    key. Returns the first such rewrite, or the node unchanged when no table
    shape is found."""
    heads = [k for k, v in node.items() if isinstance(v, list) and len(v) >= 2 and all((isinstance(c, str) and re.fullmatch(FIELD_NAME, c) for c in v))]
    for head in heads:
        names = node[head]
        for key, rows in node.items():
            if key != head and isinstance(rows, list) and rows and all((isinstance(r, (list, tuple)) and len(r) == len(names) for r in rows)):
                out = {k: v for k, v in node.items() if k != head}
                out[key] = [dict(zip(names, row)) for row in rows]
                return out
    return node

def _id_texts(record: dict[str, Any]) -> dict[str, Any]:
    """When any value in a record is text containing a space, converts integer
    values of id-like fields with a magnitude of 100 or more into strings so
    they match as identifiers. Booleans are left alone, and a record with no
    spaced text value is returned unchanged."""
    if not any((isinstance(v, str) and ' ' in v for v in record.values())):
        return record
    return {k: str(v) if isinstance(v, int) and not isinstance(v, bool) and re.search(ID_FIELD, k, re.I) and abs(v) >= 100 else v for k, v in record.items()}

def _keyed_rows(node: dict[str, Any]) -> list[dict[str, Any]] | None:
    """Detects a dict whose values are records stored under id-like keys, each
    key holding a digit and no space, and turns it into a list of rows. It
    needs at least two records, each with the minimum field count, sharing
    at least that many field names, or it returns None. Rows without an id-
    like field get their dict key added as the id."""
    rows = list(node.values())
    if len(rows) < 2 or not all((isinstance(r, dict) and len(r) >= RECORD_FIELDS for r in rows)) or not all((re.search('\\d', str(k)) and ' ' not in str(k) for k in node)):
        return None
    if len(set(rows[0]).intersection(*rows[1:])) < RECORD_FIELDS:
        return None
    return [r if any((re.search(ID_FIELD, str(x), re.I) for x in r)) else {'id': str(k), **r} for k, r in node.items()]

def _holds_id(node: dict[str, Any]) -> bool:
    """Reports whether a dict looks like a listing record by checking if any of
    its keys matches the id field pattern, ignoring case. Returns True as
    soon as one such key is found and False otherwise, without looking at
    the values at all."""
    return any((re.search(ID_FIELD, str(k), re.I) for k in node))

def _flat_block(node: dict[str, Any]) -> dict[str, Any]:
    """Flattens one level of nesting in a dict. Each nested dict is replaced by
    its scalar entries under combined outer-plus-inner key names, while
    deeper dicts and lists inside it are discarded; non-dict values stay as
    they are. Returns the node unchanged when none of its values is a dict."""
    if not any((isinstance(v, dict) for v in node.values())):
        return node
    out: dict[str, Any] = {}
    for key, value in node.items():
        if isinstance(value, dict):
            out.update({f'{key} {inner}': v for inner, v in value.items() if not isinstance(v, (dict, list))})
        else:
            out[key] = value
    return out

def _restore_field(value: Any, depth: int, carded: bool, page: bool=True) -> Any:
    """Restores one nested field value a level deeper. When the original was a
    string that restored into a small dict below the note-field threshold,
    with no id and no id-like values, the original string is kept so plain
    sentences are not mistaken for records. Otherwise the restored value is
    returned."""
    found = _restore(value, depth + 1, carded, page)
    if isinstance(value, str) and isinstance(found, dict) and len(found) < NOTE_FIELDS and not _holds_id(found) and not any((_id_like(v) for v in found.values())):
        return value
    return found

def _restore(value: Any, depth: int=0, in_record: bool=False, page: bool=True) -> Any:
    """Recursively rebuilds the structure of a tool observation, giving up past
    depth seven. Text holding embedded records is parsed, lists of name and
    value pairs become blocks, and dicts get column-to-row and id-text
    normalising, keyed-row expansion, block parsing of text fields inside
    listings, and flattening of nested fact tables near the top. A single-
    key dict whose text value parses into a full record is replaced by that
    record."""
    if depth > 7:
        return value
    if isinstance(value, str):
        found = _records_text(value)
        return found if found is not None else value
    if isinstance(value, list):
        block = _pairs_block(value, in_record and page)
        if block:
            return block
        return [_restore_field(v, depth, False, page) for v in value]
    if isinstance(value, dict):
        node = _id_texts(_column_rows(value))
        carded = len(node) >= RECORD_FIELDS or _holds_id(node)
        keyed = {k: _keyed_rows(v) if isinstance(v, dict) else None for k, v in node.items()}
        node = {k: keyed[k] or v for k, v in node.items()}
        listing = _holds_id(node) or any((_id_like(v) for v in node.values()))
        out = {k: _restore_field(v, depth, carded, page) if not isinstance(v, str) or len(node) <= 2 else (_block_text(v) if listing else v) for k, v in node.items()}
        if depth <= 3:
            out = {k: _flat_block(v) if isinstance(v, dict) and any((isinstance(x, dict) for x in v.values())) and not any((isinstance(x, list) for x in v.values())) and isinstance(next(iter(v.values()), None), (dict, str, int, float)) and len(node) >= RECORD_FIELDS and not _holds_id(v) else v for k, v in out.items()}
        if len(out) == 1:
            only = next(iter(out.values()))
            if isinstance(only, dict) and len(only) >= RECORD_FIELDS and isinstance(next(iter(value.values())), str):
                return only
        return out
    return value

_FIRST_SPELLING: dict[str, str] = {}

def _join_twins(held: str, value: str) -> str:
    """Merges a new comma-separated value into one already held for the same
    attribute, splitting on commas except those between two digits so number
    separators survive. Parts already present, compared case-insensitively,
    are skipped. Returns the held text unchanged when nothing is new;
    otherwise returns the joined text and remembers the original first
    spelling for it in a module-level map."""
    between = '(?<!\\d),|,(?!\\d)'
    have = {part.strip().lower() for part in re.split(between, held)}
    extra: list[str] = []
    for part in re.split(between, value):
        if part.strip() and part.strip().lower() not in have:
            have.add(part.strip().lower())
            extra.append(part.strip())
    if not extra:
        return held
    joined = (f'{held}, ' if held.strip() else '') + ', '.join(extra)
    _FIRST_SPELLING[joined] = _FIRST_SPELLING.get(held, held)
    return joined

def _glued(text: str) -> str:
    """Lowercases text and joins a number to a short following unit word of one
    to three letters by removing the space between them. This lets a
    measured value written with or without a gap compare as the same token.
    Returns the rewritten string."""
    return re.sub('(\\d)\\s+([a-z]{1,3})(?![a-z0-9])', '\\1\\2', text.lower())

def _text_words(text: str) -> set[str]:
    """Returns the set of lowercase alphanumeric words in the text together
    with the words of its glued form. Matching against this set works
    whether a number and its unit are written apart or joined, so
    differently spaced spellings of one value still overlap."""
    low = text.lower()
    return set(re.findall('[a-z0-9]+', low)) | set(re.findall('[a-z0-9]+', _glued(low)))

def _value_tokens(value: str) -> list[str]:
    """Breaks a value into comparison tokens after lowercasing and joining
    numbers to short units. It prefers alphanumeric runs of three or more
    characters; if none exist it falls back to short number-plus-letter
    mixes, and finally to bare digit runs. Returns the first non-empty token
    list found."""
    low = _glued(value)
    return re.findall('[a-z0-9]{3,}', low) or re.findall('[0-9]+[a-z]|[0-9]*[a-z][a-z0-9]+', low) or re.findall('[0-9]+', low)

def _value_forms(value: str, floor: bool=False) -> list[str]:
    """Builds alternative spellings for a value made of a number and a unit,
    returning an empty list for anything else. The joined number-and-unit
    form is added only when the original had a space and the unit is
    alphabetic, short enough to glue and not the inch word. With floor set,
    a number of two or more digits is also added on its own."""
    low = ' '.join(value.lower().split())
    match = re.fullmatch('(\\d+) ?([a-z]+|")', low)
    if not match:
        return []
    number, unit = match.groups()
    out = [number + unit] if ' ' in low and unit.isalpha() and len(unit) <= GLUE_MAX and unit != 'in' else []
    if floor and len(number) >= 2:
        out.append(number)
    return out

def _fold_twins(node: Any, depth: int=0) -> Any:
    """Recursively merges dict keys that normalise to the same words, stopping
    at depth five. A repeated key with an equal value is dropped, two
    differing string values are joined into one unless the key looks like an
    id field, and anything else is kept under its own key. If folding would
    shrink a multi-key dict to a single key, the original keys are kept
    instead, with only the children folded."""
    if depth > 5:
        return node
    if isinstance(node, list):
        return [_fold_twins(v, depth + 1) for v in node]
    if not isinstance(node, dict):
        return node
    out: dict[str, Any] = {}
    seen: dict[str, str] = {}
    for key, value in node.items():
        name = _words(key)
        first = seen.get(name)
        if first is None:
            seen[name] = key
            out[key] = _fold_twins(value, depth + 1)
        elif out[first] == value:
            continue
        elif isinstance(out[first], str) and isinstance(value, str) and not re.search(ID_FIELD, name, re.I):
            out[first] = _join_twins(out[first], value)
        else:
            out[key] = _fold_twins(value, depth + 1)
    return out if len(out) >= 2 or len(node) < 2 else {k: _fold_twins(v, depth + 1) for k, v in node.items()}

def _dump(value: Any) -> str:
    """Serialises a value as compact JSON with no spaces after separators and
    with non-ASCII characters kept as they are rather than escaped. Falls
    back to the plain string form when the value cannot be encoded as JSON,
    so the call never raises on odd objects."""
    try:
        return json.dumps(value, ensure_ascii=False, separators=(',', ':'))
    except (TypeError, ValueError):
        return str(value)

def _clip(value: Any, limit: int, depth: int=0) -> Any:
    """Recursively shortens a value: strings longer than the limit are cut and
    end in an ellipsis, while dicts and lists are clipped element by element
    and other values pass through unchanged. Past seven levels of nesting it
    returns just an ellipsis, which keeps dumps of deep observations
    bounded."""
    if depth > 7:
        return '...'
    if isinstance(value, str):
        return value if len(value) <= limit else value[:limit] + '...'
    if isinstance(value, dict):
        return {k: _clip(v, limit, depth + 1) for k, v in value.items()}
    if isinstance(value, list):
        return [_clip(v, limit, depth + 1) for v in value]
    return value

def _json_obj(text: Any) -> dict[str, Any] | None:
    """Pulls a JSON object out of model output. Non-string input returns None;
    a surrounding fenced block is unwrapped, then the whole text is parsed.
    If that fails it parses the span from the first opening brace to the
    last closing brace. Returns the result only when it is a dict, and None
    for any other type or a parse failure."""
    if not isinstance(text, str):
        return None
    text = text.strip()
    fence = re.match('^```[A-Za-z]*\\s*(.*?)\\s*```$', text, re.S)
    if fence:
        text = fence.group(1)
    try:
        got = json.loads(text)
        return got if isinstance(got, dict) else None
    except ValueError:
        pass
    left, right = (text.find('{'), text.rfind('}'))
    if 0 <= left < right:
        try:
            got = json.loads(text[left:right + 1])
            return got if isinstance(got, dict) else None
        except ValueError:
            return None
    return None

def _words(key: str) -> str:
    """Converts a key into lowercase space-separated words. CamelCase
    boundaries are split, and underscores, dots, hyphens and whitespace runs
    all become single spaces, so differently styled key names such as camel,
    snake or dotted forms compare equal after conversion."""
    key = re.sub('([a-z0-9])([A-Z])', '\\1 \\2', str(key))
    return re.sub('[\\s_.\\-]+', ' ', key).strip().lower()

def _snake(key: str) -> str:
    """Returns the snake_case form of a key by splitting it into lowercase
    words and joining them with underscores. CamelCase, dotted and
    hyphenated spellings of a key therefore map to the same normalised name,
    which the pattern checks on parameter names rely on."""
    return _words(key).replace(' ', '_')

def _stem(text: str) -> frozenset[str]:
    """Normalises text to a frozenset of words, cutting a trailing s from words
    longer than three letters. This gives a cheap singular form, so plural
    and singular spellings of a property name compare equal regardless of
    word order or repeated words."""
    return frozenset((w[:-1] if len(w) > 3 and w.endswith('s') else w for w in _words(text).split()))

def _roots(text: str) -> set[str]:
    """Returns rough singular stems for the words of a key or phrase as a set.
    Plural endings are stripped (es after ch, sh, ss, x or z, and a final s
    on words over three letters unless it ends in ss), and stems shorter
    than three letters or filler words like and, for, the, with are dropped."""
    out = set()
    for w in _words(text).split():
        w = w[:-2] if re.search('(?:ch|sh|ss|x|z)es$', w) else w[:-1] if len(w) > 3 and w.endswith('s') and (not w.endswith('ss')) else w
        if len(w) >= 3 and w not in ('and', 'for', 'the', 'with'):
            out.add(w)
    return out

def _spelled(text: str) -> frozenset[str]:
    """Normalises text to a frozenset of words for spelling-tolerant matching.
    Words longer than three letters lose a trailing s unless they end in a
    double s, and a final our is rewritten to or so British and American
    spellings line up."""
    return frozenset((re.sub('our$', 'or', w[:-1] if len(w) > 3 and w.endswith('s') and (not w.endswith('ss')) else w) for w in _words(text).split()))

def _names(prop: frozenset[str], key: frozenset[str]) -> bool:
    """Decides whether a requirement's word set names the same property as a
    listing key's word set. Returns False when either set is empty, and True
    when they are equal, when the requirement words are a subset of the key
    words, or when the key has at least two words and they are all contained
    in the requirement words."""
    if not prop or not key:
        return False
    return prop == key or prop <= key or (len(key) >= 2 and key <= prop)

def _short_form(a: str, b: str) -> bool:
    """Returns True when two phrases have the same number of words, are not
    identical, and each differing word pair is an abbreviation, meaning the
    shorter word has at least three letters and starts the longer one. Empty
    phrases or different word counts give False."""
    one, two = (_words(a).split(), _words(b).split())
    if not one or len(one) != len(two) or one == two:
        return False
    for x, y in zip(one, two):
        short, wide = sorted((x, y), key=len)
        if x != y and (len(short) < 3 or not wide.startswith(short)):
            return False
    return True

def _same_prop(a: str, b: str) -> bool:
    """Decides whether two property names mean the same thing. Both are reduced
    to spelling-normalised word sets; it returns True when the first set is
    non-empty and the sets are equal, or when both hold at least two words
    and one is a subset of the other."""
    sa, sb = _spelled(a), _spelled(b)
    return bool(sa) and (sa == sb or (min(len(sa), len(sb)) >= 2 and (sa <= sb or sb <= sa)))

def _near_word(a: str, b: str) -> bool:
    """Tests whether two words are the same or differ by a single typo. Equal
    words match at once; otherwise both must be at least four letters long
    and differ in length by at most one. Same-length words match with
    exactly one differing letter, and words one letter apart in length match
    when deleting one letter from the longer gives the shorter."""
    if a == b:
        return True
    if min(len(a), len(b)) < 4 or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum((x != y for x, y in zip(a, b))) == 1
    short, wide = sorted((a, b), key=len)
    return any((wide[:i] + wide[i + 1:] == short for i in range(len(wide))))

def _value_words(text: str) -> set[str]:
    """Splits any value into lowercase alphanumeric runs and returns their
    rough singular stems as a set. It uses the same plural stripping and
    filler-word list as the root helper but keeps stems of two letters, so
    short value tokens such as unit abbreviations survive."""
    out = set()
    for w in re.findall('[a-z0-9]+', str(text).lower()):
        w = w[:-2] if re.search('(?:ch|sh|ss|x|z)es$', w) else w[:-1] if len(w) > 3 and w.endswith('s') and (not w.endswith('ss')) else w
        if len(w) >= 2 and w not in ('and', 'for', 'the', 'with'):
            out.add(w)
    return out

def _states(want: set[str], have: set[str]) -> bool:
    """Returns True only when the wanted word set is non-empty and every wanted
    word has a near match somewhere in the set of words present. Used to
    check that a text states all words of a need."""
    return bool(want) and all((any((_near_word(w, h) for h in have)) for w in want))

def _key_rank(prop: str, key: str) -> int:
    """Scores how well a record key matches a property name after reducing both
    to spelled word sets. Returns 2 for an exact match, 1 when the property
    words are contained in the key words, or the key words are contained in
    the property words and include its first word, and 0 otherwise or when
    either side is empty."""
    p, k = (_spelled(prop), _spelled(key))
    if not p or not k:
        return 0
    if p == k:
        return 2
    head = _spelled(_words(prop).split()[0])
    return 1 if p < k or (k < p and head <= k) else 0

def _span(text: str) -> tuple[float, float, str, bool, bool] | None:
    """Parses a short range phrase into a tuple of low bound, high bound, unit
    text and two flags saying whether each end is inclusive. It recognises a
    dashed range, an upper-only limit, an open-ended at-or-above form, an
    at-or-below form and a single value, using infinities for open ends.
    Returns None when the text matches none of these shapes."""
    t = ' '.join(str(text).lower().split())
    num = '(\\d+(?:\\.\\d+)?)'
    unit = '\\s*([a-z]*)'
    found = re.fullmatch(num + '\\s*-\\s*' + num + unit, t)
    if found:
        return (float(found.group(1)), float(found.group(2)), found.group(3), True, True)
    found = re.fullmatch('(?:under|below)\\s+' + num + unit, t)
    if found:
        return (float('-inf'), float(found.group(1)), found.group(2), False, False)
    found = re.fullmatch(num + unit + '\\s*(?:&|and)\\s*(?:above|up|over)', t)
    if found:
        return (float(found.group(1)), float('inf'), found.group(2), True, False)
    found = re.fullmatch(num + unit + '\\s*(?:&|and)\\s*(?:under|below|less)', t)
    if found:
        return (float('-inf'), float(found.group(1)), found.group(2), False, True)
    found = re.fullmatch(num + unit, t)
    if found:
        return (float(found.group(1)), float(found.group(1)), found.group(2), True, True)
    return None

def _absent_wanted(need: str, replies: list[str]) -> bool:
    """Checks whether the shopper waved away a negative requirement. It takes
    the value after the colon in a requirement and, if it starts with not,
    without or no, builds a whitespace-tolerant pattern from the rest.
    Returns True when any reply says anything followed within a short span
    by without or a negation and then that value, meaning the shopper
    accepts any listing lacking it."""
    value = ' '.join(need.partition(':')[2].lower().split())
    neg = re.match('(?:not|without|no)\\s+(.+)$', value)
    if not neg:
        return False
    tokens = re.findall('[a-z]+|\\d+(?:\\.\\d+)?|[^\\sa-z\\d]', neg.group(1))
    shape = '\\s*'.join((re.escape(t) for t in tokens))
    return bool(tokens) and any((re.search("\\banything\\b[^.;:!?]{0,40}?(?:\\bwithout|n't|\\bnot)\\b(?:\\s+\\w+){0,3}?\\s+" + shape + '(?![a-z0-9])', ' '.join(r.lower().split())) for r in replies))

def _figure_words(text: str) -> set[str]:
    """Tokenizes text into lowercase letter runs and numbers, keeping decimal
    figures whole. Only a final s is dropped from words over three letters
    unless they end in ss, filler words are removed, and short tokens are
    kept. Returns the set, suited to comparing figures and units."""
    out = set()
    for w in re.findall('[a-z]+|\\d+(?:\\.\\d+)?', str(text).lower()):
        w = w[:-1] if len(w) > 3 and w.endswith('s') and (not w.endswith('ss')) else w
        if w not in ('and', 'for', 'the', 'with'):
            out.add(w)
    return out

def _bound_said(value: str, replies: list[str]) -> str:
    """Aligns a bound value, a limit word plus an amount, with the wording the
    shopper used. It strips any leading bound word and looks in the replies
    for the remaining core after a bound word; a match keeps the value when
    both bound words are of the same upper or lower kind, else returns the
    reply's bound word with the core. If the value had a bound word and its
    digit-free core appears bare in a reply, the core alone is returned;
    otherwise the value is unchanged."""
    low = ' '.join(value.lower().split())
    own = re.match('(' + BOUND + ')\\s+(.+)$', low)
    core = own.group(2) if own else low
    tokens = re.findall('[a-z]+|\\d+(?:\\.\\d+)?|[^\\sa-z\\d]', core)
    if not tokens:
        return value
    shape = '\\s*'.join((re.escape(t) for t in tokens))
    for reply in replies:
        said = re.search('(?<![a-z])(' + BOUND + ')\\s+' + shape + '(?![a-z0-9])', ' '.join(reply.lower().split()))
        if said:
            if own and bool(re.fullmatch(UPPER, own.group(1))) == bool(re.fullmatch(UPPER, said.group(1))):
                return value
            return said.group(1) + ' ' + core
    if own and (not re.search('\\d', core)) and any((re.search('(?<![a-z0-9])' + shape + '(?![a-z0-9])', ' '.join(r.lower().split())) for r in replies)):
        return core
    return value

def _kinds(schema: dict[str, Any]) -> list[str]:
    """Returns the JSON schema type of a spec as a list of names. A single
    string type becomes a one-item list, a list of types is filtered to its
    string entries, and a missing type gives an empty list."""
    kind = schema.get('type')
    if isinstance(kind, str):
        return [kind]
    return [k for k in kind or [] if isinstance(k, str)]

def _fits_kind(value: Any, kind: str) -> bool:
    """Checks whether a value matches a JSON schema type name such as string,
    integer, number, boolean, array, object or null. Booleans are rejected
    for integer and number, arrays need lists, objects need dicts and null
    needs None. Any unknown type name is accepted."""
    if kind == 'string':
        return isinstance(value, str)
    if kind == 'integer':
        return isinstance(value, int) and (not isinstance(value, bool))
    if kind == 'number':
        return isinstance(value, (int, float)) and (not isinstance(value, bool))
    if kind == 'boolean':
        return isinstance(value, bool)
    if kind == 'array':
        return isinstance(value, list)
    if kind == 'object':
        return isinstance(value, dict)
    if kind == 'null':
        return value is None
    return True

def _word_cut(text: str, limit: int) -> str:
    """Cuts text to a length limit without leaving half a word. When the cut
    lands inside a word and the kept part contains a space, the partial last
    word is dropped. Returns the right-trimmed result, or the raw slice if
    trimming would leave nothing."""
    cut = text[:limit]
    if limit < len(text) and cut[-1:].isalnum() and text[limit].isalnum() and ' ' in cut.strip():
        cut = cut.rstrip()
        cut = cut[:cut.rfind(' ')]
    return cut.rstrip() or text[:limit]


def _shape(value: Any, schema: Any, where: str, faults: list[str]) -> Any:
    """Checks a tool argument value against a JSON schema and coerces it where
    safe, recording fault messages in the given list. It turns whole floats
    and numeric strings into numbers, numbers into strings, true or false
    text into booleans, and wraps a single value into a list; if the type
    still mismatches it records a fault and returns early. It matches enum
    values ignoring case, cuts long strings at a word boundary, reports
    length, range, item-count, extra-key and missing-required faults, and
    recurses into items and properties."""
    if not isinstance(schema, dict):
        return value
    kinds = _kinds(schema)
    if kinds and (not any((_fits_kind(value, k) for k in kinds))):
        for kind in kinds:
            if kind == 'integer' and isinstance(value, float) and value.is_integer():
                value = int(value)
                break
            if kind in ('integer', 'number') and isinstance(value, str) and re.fullmatch('\\s*-?\\d+(\\.\\d+)?\\s*', value):
                number = float(value)
                value = int(number) if kind == 'integer' or number.is_integer() else number
                break
            if kind == 'string' and isinstance(value, (int, float)) and (not isinstance(value, bool)):
                value = str(value)
                break
            if kind == 'boolean' and isinstance(value, str) and (value.strip().lower() in ('true', 'false')):
                value = value.strip().lower() == 'true'
                break
            if kind == 'array' and (not isinstance(value, list)) and (value is not None):
                value = [value]
                break
        if not any((_fits_kind(value, k) for k in kinds)):
            faults.append(f"{where} should be {'/'.join(kinds)}")
            return value
    options = schema.get('enum')
    if isinstance(options, list) and value not in options:
        if isinstance(value, str):
            low = value.strip().lower()
            match = [o for o in options if isinstance(o, str) and o.lower() == low]
            if match:
                value = match[0]
        if value not in options:
            faults.append(f'{where}: allowed values are {options}')
    if isinstance(value, str) and isinstance(schema.get('maxLength'), int) and (len(value) > schema['maxLength']):
        value = _word_cut(value, schema['maxLength'])
    if isinstance(value, str) and isinstance(schema.get('minLength'), int) and (len(value) < schema['minLength']):
        faults.append(f'{where} is too short')
    if isinstance(value, (int, float)) and (not isinstance(value, bool)):
        if isinstance(schema.get('minimum'), (int, float)) and value < schema['minimum']:
            faults.append(f"{where} is below {schema['minimum']}")
        if isinstance(schema.get('maximum'), (int, float)) and value > schema['maximum']:
            faults.append(f"{where} is above {schema['maximum']}")
    if isinstance(value, list):
        if isinstance(schema.get('maxItems'), int) and len(value) > schema['maxItems']:
            faults.append(f"{where} allows at most {schema['maxItems']} entries")
        if isinstance(schema.get('minItems'), int) and len(value) < schema['minItems']:
            faults.append(f"{where} needs at least {schema['minItems']} entries")
        if isinstance(schema.get('items'), dict):
            value = [_shape(v, schema['items'], f'{where}[{i}]', faults) for i, v in enumerate(value)]
    if isinstance(value, dict):
        props = schema.get('properties') if isinstance(schema.get('properties'), dict) else {}
        if schema.get('additionalProperties') is False:
            for name in [n for n in value if n not in props]:
                faults.append(f'{where}.{name} is not an allowed argument')
        for name in schema.get('required') or []:
            if name not in value:
                faults.append(f'{where}.{name} is required')
        value = {k: _shape(v, props.get(k), f'{where}.{k}', faults) if k in props else v for k, v in value.items()}
    return value

def _items(value: Any) -> list[Any]:
    """Normalises a value into a list. A list is returned as is, a non-empty
    string or dict is wrapped in a one-item list, and anything else,
    including empty values and None, gives an empty list."""
    if isinstance(value, list):
        return value
    if isinstance(value, (str, dict)) and value:
        return [value]
    return []

def _count(value: Any) -> int | None:
    """Converts a value to a whole number when it clearly is one: integers as
    they are, floats without a fraction, and digit strings optionally
    followed by a point and zeros. Booleans and anything else return None,
    so flags are never mistaken for counts."""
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
    """Judges whether a value could be a listing identifier. It must be a
    string of 3 to 64 characters after trimming with no inner spaces; when
    named is set that is enough, otherwise it must also contain a digit."""
    if not isinstance(value, str) or not 3 <= len(value.strip()) <= 64 or ' ' in value.strip():
        return False
    return named or bool(re.search('\\d', value))

def _learn_id(rows: list[dict[str, Any]]) -> str | None:
    """Guesses which column of a set of row dicts holds the item id. A column
    qualifies only if every value looks id-like and, when there are several
    rows, the values are unique after trimming. Among qualifying columns it
    prefers one whose name looks like an id field, then the longest average
    value. Returns the column key, or None when no column qualifies."""
    best = None
    for key in rows[0]:
        values = [row.get(key) for row in rows]
        named = bool(re.search(ID_FIELD, str(key), re.I))
        if not all((_id_like(v, named) for v in values)):
            continue
        values = [v.strip() for v in values]
        if len(rows) > 1 and len(set(values)) < len(values):
            continue
        score = (named, sum((len(v) for v in values)) / len(values))
        if best is None or score > best[0]:
            best = (score, key)
    return best[1] if best else None

def _in_rows(node: Any, ident: str, depth: int=0) -> bool:
    """Searches nested lists and dicts, up to five levels deep, for a row dict
    whose trimmed string values include the given identifier exactly.
    Returns True as soon as such a row is found, and False otherwise or past
    the depth limit."""
    if depth > 5:
        return False
    if isinstance(node, list):
        return any((isinstance(v, dict) and ident in [str(x).strip() for x in v.values() if isinstance(x, str)] for v in node)) or any((_in_rows(v, ident, depth + 1) for v in node))
    if isinstance(node, dict):
        return any((_in_rows(v, ident, depth + 1) for v in node.values()))
    return False

def _llm_within(seconds: float) -> ProxyClient:
    """Returns a model client whose timeout fits the seconds remaining. With 50
    or more seconds it uses the shared default client; otherwise it rounds
    down to a multiple of five, at least five, and returns a cached short-
    timeout client with a single retry, creating it on first use."""
    if seconds >= 50:
        return _llm
    limit = max(5, int(seconds) // 5 * 5)
    if limit not in _llm_short:
        _llm_short[limit] = ProxyClient(timeout=limit, max_retries=1, retry_delay=1)
    return _llm_short[limit]

def _fact_block(node: Any) -> dict[str, Any] | None:
    """Finds the richest nested fact table in a dict. Among child dicts with
    two or more entries, it keeps the one with the most plain scalar fields
    (text or numbers, booleans excluded), needing at least two, and returns
    only those scalar fields. Returns None when the node is not a dict or no
    child qualifies."""
    if not isinstance(node, dict):
        return None
    best = None
    for value in node.values():
        if isinstance(value, dict) and len(value) >= 2:
            scalars = {k: v for k, v in value.items() if isinstance(v, (str, int, float)) and (not isinstance(v, bool))}
            if len(scalars) >= 2 and (best is None or len(scalars) > len(best)):
                best = scalars
    return best

def _soft(fallback: Any) -> Any:

    """Builds a decorator that makes a method crash-safe. The wrapped call runs
    normally, but any exception is logged to the instance trace with the
    method name and a clipped error message, and the fallback is returned
    instead, calling it first when it is callable so each failure gets a
    fresh default."""
    def wrap(method: Any) -> Any:

        """Wraps a method so any exception it raises is caught instead of
        crashing the episode. The error type and message, cut to 300
        characters, are appended to the trace with the method name, and the
        configured fallback is returned, called first when it is callable."""
        def guarded(self: Any, *args: Any, **kwargs: Any) -> Any:
            """Wrapper made by the soft decorator that calls the wrapped method
            and, if it raises, logs a soft crash entry with the method name
            and a clipped error text to the trace. It then returns the
            fallback, calling it first when it is callable, so one failing
            helper does not end the episode."""
            try:
                return method(self, *args, **kwargs)
            except Exception as exc:
                self.trace.append({'kind': 'soft_crash', 'where': method.__name__, 'error': f'{type(exc).__name__}: {exc}'[:300]})
                return fallback() if callable(fallback) else fallback
        return guarded
    return wrap

class _Stamped(list):

    def __init__(self, clock: Any):
        """Initialises the empty base container through the parent constructor,
        taking no initial entries. It then stores the supplied clock on the
        instance so that entries added to the trace later can be stamped
        with the time they were recorded."""
        super().__init__()
        self.clock = clock

    def append(self, entry: dict[str, Any]) -> None:
        """Adds an entry to the log list after giving it a timestamp from the
        list's clock, rounded to one decimal place. An entry that already
        carries its own time keeps that value, so callers can set the time
        themselves when they need to."""
        entry.setdefault('at', round(self.clock(), 1))
        super().append(entry)

def _filler(spec: dict[str, Any]) -> Any:
    """Produces a placeholder value that satisfies a JSON schema spec. It
    prefers the first enum choice, then a const or default; numeric types
    get the minimum when one is numeric or else 1, booleans get False,
    strings get a short fixed placeholder word cut to the max length, and
    anything else gets None."""
    if isinstance(spec.get('enum'), list) and spec['enum']:
        return spec['enum'][0]
    for word in ('const', 'default'):
        if word in spec:
            return spec[word]
    kinds = _kinds(spec)
    if 'integer' in kinds or 'number' in kinds:
        return spec['minimum'] if isinstance(spec.get('minimum'), (int, float)) else 1
    if 'boolean' in kinds:
        return False
    return 'question'[:spec.get('maxLength') or 8] if 'string' in kinds else None

def _strings(node: Any) -> list[str]:
    """Collects every string leaf from a nested structure of dicts and lists,
    walking dict values and list items recursively in their original order.
    Numbers, booleans and other non-string scalars are ignored. Returns a
    flat list of strings, empty when none is found."""
    if isinstance(node, dict):
        return [s for v in node.values() for s in _strings(v)]
    if isinstance(node, list):
        return [s for v in node for s in _strings(v)]
    return [node] if isinstance(node, str) else []

def _says(node: Any, text: str) -> bool:
    """Returns True when any leaf of a nested dict or list structure equals the
    given text exactly. Dicts and lists are searched recursively and any
    other node is compared directly. It is used to confirm that built tool
    arguments carry a message unchanged."""
    if isinstance(node, dict):
        return any((_says(v, text) for v in node.values()))
    if isinstance(node, list):
        return any((_says(v, text) for v in node))
    return node == text

class Item:

    def __init__(self, name: str, shelf: str, qty: int, musts: list[str]):
        """Creates one requested item with its display name, the shelf or
        category it belongs to, the wanted quantity and its list of must-
        have conditions. It also starts three empty lists that later hold
        what the shopper has told about the item, which conditions were
        dropped, and which conditions the shopper said do not matter."""
        self.name = name
        self.shelf = shelf
        self.qty = qty
        self.musts = musts
        self.told: list[str] = []
        self.dropped: list[str] = []
        self.free: list[str] = []

class Cairn:

    def __init__(self, problem: dict[str, Any]):
        """Sets up one shopping episode from the problem payload. It copies the
        environment binding and reads the request text, the valid tools with
        each tool's parameter schema (an empty object schema when missing),
        and the step limit, which falls back to 30 when absent or not
        positive. It then creates timing, cost and call counters, a clock-
        stamped trace, and the per-episode state for items, rows, cart,
        shopper answers, question lanes and hold flags."""
        environment = problem['environment']
        self.binding = dict(environment['binding'])
        self.view = environment['policy_view']
        self.request = str(self.view.get('query') or '')
        self.tools = [t for t in self.view.get('tools') or [] if isinstance(t, dict) and isinstance(t.get('function'), dict) and isinstance(t['function'].get('name'), str)]
        self.schemas = {t['function']['name']: t['function'].get('parameters') if isinstance(t['function'].get('parameters'), dict) else {'type': 'object', 'properties': {}} for t in self.tools}
        steps = _count(self.view.get('max_steps'))
        if steps is None and isinstance(self.view.get('max_steps'), float):
            steps = int(self.view['max_steps'])
        self.max_steps = steps if steps and steps > 0 else 30
        self.set_budget()
        self.started = time.monotonic()
        self.step = 0
        self.finished = bool(self.view.get('finished'))
        self.broke = False
        self.no_credit = False
        self.waited = 0
        self.misses = 0
        self.cost = 0.0
        self.calls = 0
        self.loop_calls = 0
        self.trace: list[dict[str, Any]] = _Stamped(self.clock)
        self.brief: dict[str, Any] = {}
        self.roles: dict[str, str] = {}
        self.items: list[Item] = []
        self.budget: Any = None
        self.msg_limit = 0
        self.msg_used = 0
        self.process: list[dict[str, Any]] = []
        self.reserve = 0
        self.gate_msgs = 0
        self.gate_ok: set[tuple[str, str]] = set()
        self.okay_mark = ''
        self.okayed: tuple[str, dict[str, int]] | None = None
        self.okay_seen: set[str] = set()
        self.okay_back = False
        self.done_log: list[str] = []
        self.done_steps: list[int] = []
        self.asked = False
        self.qa: list[tuple[str, str]] = []
        self.rows: dict[str, dict[str, Any]] = {}
        self.full: dict[str, dict[str, Any]] = {}
        self.seen_order: list[str] = []
        self.heard: set[str] = set()
        self.notes: list[str] = []
        self.version = 0
        self.cart_touched = False
        self.cart_at = -1
        self.cart_seen_at = -1
        self.cart_view: Any = None
        self.note_named = False
        self.cart_lines: dict[str, int] = {}
        self.checked: set[str] = set()
        self.audited = False
        self.offer_seen: dict[str, int] = {}
        self.gone: dict[str, int] = {}
        self.unavailable: set[str] = set()
        self.sold_lines: set[str] = set()
        self.note_sold = False
        self.held = 0
        self.id_args: set[tuple[str, str]] = set()
        self.cart_said = ''
        self.refused_at = -1
        self.leads: list[str] = []
        self.refuse_blocks = 0
        self.pushed = False
        self.built: list[str] = []
        self.dropped: set[str] = set()
        self.late_held = False
        self.lead_items: dict[str, list[str]] = {}
        self.verdicts: dict[str, bool] = {}
        self.confirmed: str | None = None
        self.completed = False
        self.link_tried: set[str] = set()
        self.lane_misses: dict[int, int] = {}
        self.adopted: dict[str, int] = {}
        self.capped: set[tuple[str, float]] = set()
        self.factless: set[tuple[str, str]] = set()
        self.fact_homes: set[str] = set()
        self.code_seen: dict[str, bool] = {}
        self.viewing = False
        self.conds: list[dict[str, Any]] = []
        self.trail_room: int | None = None
        self.id_key: str | None = None
        self.facts_from: dict[str, bool] = {}
        self.queued: list[str] = []
        self.buys = 0
        self.refusals = 0
        self.recent: list[str] = []
        self.chat: list[dict[str, Any]] = []
        self.opened: set[str] = set()
        self.views: dict[str, set[str]] = {}
        self.fit_cached: tuple[Any, dict[str, Any]] | None = None
        self.owners_seen: dict[tuple[str, int], int] = {}
        self.refs: list[tuple[int, str]] = []
        self.ref_values: dict[str, str] = {}
        self.anchor_done = False
        self.trails = 0
        self.trail_blocks = 0
        self.compare_ok = 0
        self.compare_bad = 0
        self.tool_keys: dict[str, set[str]] = {}
        self.view_keys: dict[str, tuple[int, set[str]]] = {}
        self.read_cache: dict[str, tuple[int, int, str]] = {}
        self.pages_read = 0
        self.shapes: dict[str, dict[str, Any] | None] = {}
        self.price_key: str | None = None
        self.stock_key: str | None = None
        self.cheaper_marks: set[str] = set()
        self.wider_held = False
        self.paged_obs: list[Any] = []
        self.plan_order: list[int] = []
        self.lanes: dict[int, list[str]] = {}
        self.lane_found: dict[int, int] = {}
        self.lane_spent: dict[int, int] = {}
        self.lane_used: dict[int, set[str]] = {}
        self.late_asked = False
        self.one_product: set[int] = set()
        self.list_asks = 0
        self.apart: dict[str, dict[int, list[str]]] = {}
        self.follow_up: list[tuple[int, list[str], bool]] = []
        self.listing = True
        self.heard_lists: list[tuple[int, list[str]]] = []
        self.line_holds = 0
        self.bound: list[tuple[int, int]] = []
        self.fit_holds = 0
        self.cheap_holds = 0
        self.override_held: set[str] = set()
        self.cheap_marks: set[str] = set()
        self.reorder_held = False
        self.cap_said: set[tuple[str, str]] = set()
        self.direct_tried = False
        self.pushes = 0
        self.chain_mark = 0
        self.link_rejected: set[str] = set()
        self.unclear: list[str] = []
        self.drop_research: set[int] = set()
        self.long_walked: set[tuple[str, int]] = set()
        self.long_queries: dict[str, tuple[str, int]] = {}
        self.long_held: set[str] = set()
        self.named_items: set[int] = set()
        self.named_at: dict[int, int] = {}
        self.said_cache: dict[tuple[Any, ...], bool] = {}
        self.offer_tried = False
        self.link_kinds = ''
        self.frozen_marks: set[str] = set()
        self.proof_held = False
        self.restated: list[tuple[int, str]] = []
        self.name_made: dict[str, str] = {}
        self.link_checks: dict[str, list[str]] = {}
        self.link_wrong: set[str] = set()
        self.link_next: dict[str, tuple[str, str, str]] = {}
        self.code_carted: set[str] = set()
        self.model_removed: set[str] = set()
        self.cap_seen = -1
        self.key_holds = 0
        self.key_marks: set[str] = set()
        self.cheap_swaps = 0
        self.set_swaps = 0
        self.swap_hold = ''  # (R5) a set swap that left a fault: the checkout is held once
        self.set_lacking: list[int] = []  # (K1c) parts the last set search found no line for
        self.read_sold = ''  # (N1) the listing whose page, read by code, came with a sold-out note
        self.replan_note = ''  # (N1c) what a re-plan changed in the cart before it stopped
        self.sold_holds = 0
        self.cart_forms: dict[str, dict[str, Any]] = {}
        self.swapped_in: set[str] = set()
        self.revert_held = False
        self.decline_holds = 0
        self.need_searched: set[tuple[int, str]] = set()
        self.noun_tries = 0
        self.noun_tried: set[str] = set()
        self.fit_searched: set[tuple[str, int]] = set()
        self.carried_seen: dict[tuple[str, int, int], list[str]] = {}
        self.label_words: set[str] | None = None
        self.searched: list[dict[str, Any]] = []
        self.link_searches = 0
        self.link_seen: dict[str, list[str]] = {}
        self.hunts = 0
        self.env_gap = ENV_GAP
        self.env_spent = 0.0
        self.env_count = 0
        self.read_calls: dict[str, Any] = {}
        self.search_kept: dict[str, tuple[int, int, dict[str, Any]]] = {}
        self.search_reused: dict[str, int] = {}
        self.world_mark = 0
        self.read_args: dict[str, tuple[str, dict[str, Any]]] = {}
        self.value_rows: set[str] = set()
        self.row_keys: set[str] = set()
        self.refuse_trailed = False
        self.env_at = 0.0
        self.hunt_stem: dict[tuple[int, tuple[str, ...]], str] = {}
        self.hunt_no_noun: set[int] = set()
        self.bare_pages: dict[str, int] = {}
        self.code_tries: list[bool] = []
        self.codes_dead = False
        self.hear_reads = 0
        self.fit_hunted = False
        self.hunt_mark = ''
        self.hunt_tried: dict[int, set[str]] = {}
        self.page_args: dict[str, str] = {}
        self.page_queries: dict[str, set[str]] = {}
        self.word_counts: dict[frozenset[str], int] = {}
        self.word_order: dict[frozenset[str], tuple[str, ...]] = {}
        self.hit_log: list[tuple[set[str], list[str]]] = []
        self.unread_holds = 0
        self.rule_probed = False  # (K3)
        self.engine_votes = [0, 0]
        self.per_page = 0
        self.page_style = ''
        self.window: int | None = None
        self.swept: set[tuple[int, str]] = set()
        self.pair_held: dict[int, str] = {}
        self.fail_run = 0
        self.wide_ok = 0
        self.commit_tried = 0
        self.commit_log: list[str] = []

    def left(self) -> int:
        """Returns how many steps remain in the episode: the step limit minus
        the steps already used. The value reaches zero, or goes below it,
        once the limit is hit, and many checks compare it with the reserved
        tail of final steps."""
        return self.max_steps - self.step

    def clock(self) -> float:
        """Returns the number of seconds elapsed since the agent started work,
        read from the monotonic clock so system clock changes cannot affect
        it. Deadlines for hunting, asking and winding down are all measured
        against this value."""
        return time.monotonic() - self.started

    def model_room(self) -> float:
        """Returns how many seconds are left for model work in this task. It
        subtracts the safety margin and the time already spent on the run
        clock from the full task time budget, so a negative result means the
        agent is already past its safe limit."""
        return TASK_SECONDS - TIME_MARGIN - self.clock()

    def rushed(self) -> bool:
        """Reports whether time is short. It takes the average seconds spent
        per environment call, using one second when none have been made and
        never less than one, and returns True when the remaining model time
        is no more than twice that pace."""
        pace = self.env_spent / self.env_count if self.env_count else 1.0
        return self.model_room() <= 2 * max(pace, 1.0)

    def msgs_free(self) -> int:
        """Returns how many shopper messages can still be spent freely. It
        starts from the message limit, subtracts the messages already used,
        and also holds back whatever part of the reserved message budget has
        not yet been consumed by gate checks, never treating that held-back
        part as negative."""
        return self.msg_limit - self.msg_used - max(0, self.reserve - self.gate_msgs)

    def cart_mark(self) -> str:
        """Returns a stable text fingerprint of the current cart, made by
        serialising the tracked cart lines and their quantities in sorted
        order. Equal fingerprints mean the cart has not changed, and the
        mark is written into the done log after each shopper message."""
        return _dump(sorted(self.cart_lines.items()))

    def row_ids(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        """Rewrites tool arguments so that a name fragment sent in place of an
        id becomes the real row id. It only acts for the open, offer,
        compare and cart tools when rows and a title field are known. A
        string value is swapped only when it is not already an id, is 3 to
        30 characters long, contains a digit, is not an enum field, and
        matches as a whole word in exactly one row title; each swap is
        logged."""
        if name not in {self.roles.get(job) for job in ('open', 'offer', 'compare', 'cart')} or not self.rows:
            return args
        title = self.title_key()
        if not title:
            return args

        props = (self.schemas.get(name) or {}).get('properties') or {}

        def known(value: Any, key: str) -> Any:
            """Inner helper that maps a value the model sent for an argument to
            a known row id. Values that are not text, are already row ids,
            fall outside 3 to 30 characters, lack a digit, or belong to an
            enum field are returned unchanged. Otherwise, if exactly one
            known row's title contains the value as a whole token, that
            row's id is returned and the swap is traced."""
            if not isinstance(value, str) or value.strip() in self.rows or not 3 <= len(value.strip()) <= 30 or not re.search('\\d', value) or 'enum' in (props.get(key) or {}):
                return value
            pattern = '(?<![a-z0-9])' + re.escape(value.strip().lower()) + '(?![a-z0-9])'
            hits = [i for i, row in self.rows.items() if re.search(pattern, str(row.get(title) or '').lower())]
            if len(hits) == 1:
                self.trace.append({'kind': 'row_id', 'sent': value, 'id': hits[0]})
                return hits[0]
            return value
        return {key: [known(v, key) for v in value] if isinstance(value, list) else known(value, key) for key, value in args.items()}

    def page_tools(self) -> set[str]:
        """Returns the set of tools that show a full listing page: the offer
        tool, or the open tool when there is no offer tool, plus the compare
        tool when the store has one. Roles the store lacks are simply left
        out of the set."""
        page = self.roles.get('offer') or self.roles.get('open')
        return {t for t in (page, self.roles.get('compare')) if t}

    def facts_tool(self) -> str | None:
        """Picks the tool to read a listing's facts from. It prefers a tool
        already confirmed to give facts that takes a single target argument;
        failing that, it returns the open tool when it takes a single target
        and has not been marked as giving no facts, else None."""
        known = next((t for t, ok in self.facts_from.items() if ok and self.single_target(t)), None)
        if known:
            return known
        tool = self.roles.get('open')
        return tool if self.facts_from.get(tool or '') is not False and self.single_target(tool) else None

    def compare_facts(self) -> bool | None:
        """Looks up whether the compare tool was recorded as a source of item
        facts. Returns the stored True or False flag for that tool, or None
        when there is no compare role or nothing has been learned about it
        yet."""
        return self.facts_from.get(self.roles.get('compare') or '')

    def compare_bare(self) -> bool:
        """Decides whether the compare tool should be treated as giving no
        listing facts. True when compare has been seen to lack facts, or
        when that is still unknown and either the facts tool is confirmed to
        give facts or the store has an offer tool."""
        seen = self.compare_facts()
        return seen is False or (seen is None and (self.facts_from.get(self.facts_tool() or '') is True or bool(self.roles.get('offer'))))

    def gate_due(self, stage: str) -> bool:
        """Decides whether a process gate for the given stage still has to run.
        It returns True when some process step is tied to that stage and the
        stage has not already passed for the current cart state and code
        version, so a changed cart makes the gate due again."""
        return any((p['when'] == stage for p in self.process)) and (stage, self.cart_mark() + f'#{self.version}') not in self.gate_ok

    def tail(self) -> int:
        """Returns how many steps to keep in reserve at the end of a run. The
        reserve is two when the request has an order-time step that sends
        messages, messages are still under the limit, and the order gate has
        not yet been passed; otherwise it is one."""
        talk = any((p['when'] == 'order' and p['messages'] > 0 for p in self.process))
        return 2 if talk and self.msg_used < self.msg_limit and self.gate_due('order') else 1

    def set_budget(self) -> None:
        # (K2c) a long task's model budget: the spend and call caps grow with the step limit, the clock limits stay
        scale = LONG_SPEND if self.max_steps >= LONG_STEPS else 1.0
        self.spend_hard = SPEND_HARD * scale
        self.all_calls = int(ALL_CALLS * scale)
        self.loop_cap = int(LOOP_CALLS * scale)

    def judges(self, limit: float=SPEND_SOFT) -> list[str]:
        """Lists which models may be used for judging given the spend so far.
        Both the heavy and light models are returned while cost is within
        the soft limit and a heavy call would still fit under the hard cap;
        only the light model while under the hard cap; and none once the
        hard cap is passed."""
        if self.cost <= limit and self.cost + HEAVY_ROOM <= self.spend_hard:
            return [HEAVY, LIGHT]
        return [LIGHT] if self.cost <= self.spend_hard else []

    def think(self, messages: list[dict[str, Any]], models: list[str], max_tokens: int, tools: list[dict[str, Any]] | None=None) -> dict[str, Any] | None:
        """Calls the model with a message list, trying each listed model in
        turn, and returns the first reply message or None. It stops early
        when the call budget is spent, too little task time remains, or the
        circuit breaker says the model is down. Retries happen only for no-
        status, credit, timeout, rate-limit and server errors, with jittered
        waits capped by a total wait budget and the time floor; a credit
        error marks the run as out of credit."""
        for model in models:
            if self.calls >= self.all_calls:
                return None
            if self.model_room() < CALL_FLOOR:
                self.trace.append({'kind': 'late_call_skipped', 'at': round(self.clock(), 1)})
                return None
            if self.model_down():
                return None
            self.calls += 1
            tries = 0
            while True:
                self.breaker_wait()
                message, status = self.call_model(model, messages, max_tokens, tools)
                if message is not None:
                    self.fail_run = 0
                    _BREAKER['fails'] = 0.0
                    return message
                if status not in (0, 200):
                    self.breaker_fail()
                    if self.model_down():
                        return None
                passing = status is None or status in (402, 408, 425, 429) or (isinstance(status, int) and status >= 500)
                if not passing or tries >= (1 if status in (None, 408) else len(WAITS)) or self.waited + WAITS[tries] > WAIT_TOTAL:
                    break
                if self.model_room() - WAITS[tries] * 1.2 < CALL_FLOOR:
                    break
                pause = WAITS[tries] * (0.8 + 0.4 * random.random())
                self.waited += WAITS[tries]
                tries += 1
                time.sleep(pause)
            if status == 402:
                self.no_credit = True
                return None
        return None

    def line_pages(self, lines: list[str]) -> list[str]:
        # (P1) each cart line opened with every single-listing read tool, the offer page included
        tools = [t for t in dict.fromkeys((self.roles.get('open'), self.roles.get('offer'))) if t and self.single_target(t)]
        wanted = [(i, t) for i in lines for t in tools if t not in self.views.get(i, set()) and not self.sold_out(i)]
        if len(tools) < 2 or not wanted or self.left() <= self.tail() + len(wanted) + 3 or self.rushed():
            return []
        shown = []
        for ident, tool in wanted:
            if self.finished or self.left() <= self.tail() + 3 or self.rushed():  # (L1) the clock before each read
                break
            target = self.single_target(tool) or ''
            faults: list[str] = []
            args = _shape({target: ident}, self.schemas.get(tool), 'args', faults)
            reply = None if faults else self.act(tool, args)
            if reply is None:
                break
            self.views.setdefault(ident, set()).add(tool)
            self.note_sold = False
            noted = bool(self.loose_lines(reply.get('observation')))  # (N1b) any store note with the page
            self.observe(tool, reply.get('observation'))
            if self.note_sold or noted:  # (N1) the page came with a note: the stock is checked before the buy
                self.read_sold = ident
            shown.append(f'{ident} ({tool}): ' + self.show(reply.get('observation'))[:600])
        self.trace.append({'kind': 'line_pages', 'opened': len(shown), 'wanted': len(wanted)})
        return shown

    def code_walk(self) -> int:
        # (K6) the model is gone: each item without a pool line is searched and its best rows opened by code
        """Fallback used when the model is unavailable: walks the items in
        order and lets code do the searching. An item that already has a
        committed line is skipped; one with no known listings gets a noun
        search, then its promising rows are opened, and if it still has no
        line and needs another search, more rows are opened. Stops once the
        run ends or steps fall near the reserve, logs a trace entry, and
        returns the number of pages opened."""
        opened = 0
        for number in range(1, len(self.items) + 1):
            if self.finished or self.left() <= self.tail() + ROW_OPENS + 3 or self.model_room() < CALL_FLOOR + 4:  # (R7)
                break
            if self.commit_pool(number, []):
                continue
            if not self.item_ids(number):
                self.noun_query(number)
            opened += self.open_promising(number)
            if not self.commit_pool(number, []) and self.need_search(number):
                opened += self.open_promising(number)
        self.trace.append({'kind': 'code_walk', 'opened': opened, 'left': self.left()})
        return opened

    def noun_query(self, number: int) -> bool:
        """Runs one extra search for a requested item using a value query or
        the item's plain noun. It needs a search plan (the search or value
        template) and a query, shapes the arguments against the tool schema,
        and skips the call on shape faults. When the call returns, the
        observation is absorbed and traced with its row count and True is
        returned; otherwise False."""
        plan = self.search_template() or self.value_template()
        query = self.value_query(number) or self.noun_of(number)
        if not plan or not query:
            return False
        tool, base, field = plan
        faults: list[str] = []
        args = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
        reply = None if faults else self.act(tool, args)
        if reply is None:
            return False
        self.observe(tool, reply.get('observation'))
        self.trace.append({'kind': 'noun_query', 'item': number, 'query': query, 'rows': len(self.records_in(reply.get('observation')))})
        return True

    def breaker_wait(self) -> None:
        """Waits out the shared circuit breaker that pauses model calls.
        Computes how long the breaker still holds and how much model time
        remains beyond the per-call floor and a two-second margin. Sleeps
        for the shorter of the two only when both are positive; otherwise it
        returns at once."""
        hold = _BREAKER['until'] - time.monotonic()
        room = self.model_room() - CALL_FLOOR - 2.0
        if hold > 0 and room > 0:
            time.sleep(min(hold, room))

    def breaker_fail(self) -> None:
        """Records a failed model call for the shared circuit breaker. It
        raises the run and shared failure counts, then sets a hold that
        doubles with each failure up to a capped exponent and maximum, with
        random jitter of plus or minus twenty percent, and pushes the shared
        hold deadline out to at least now plus that hold. The hold is logged
        in the trace."""
        self.fail_run += 1
        _BREAKER['fails'] = _BREAKER['fails'] + 1.0
        hold = min(BREAK_MAX, BREAK_BASE * 2 ** min(_BREAKER['fails'] - 1.0, 4.0)) * (0.8 + 0.4 * random.random())
        _BREAKER['until'] = max(_BREAKER['until'], time.monotonic() + hold)
        self.trace.append({'kind': 'breaker', 'fails': int(_BREAKER['fails']), 'run': self.fail_run, 'hold': round(hold, 1)})

    def model_down(self) -> bool:
        """Reports whether the model should be treated as down for the rest of
        the run. Returns True once the count of consecutive failed model
        calls has reached the allowed maximum, and False while it is still
        below that limit, so callers can switch to code-only moves."""
        return self.fail_run >= MODEL_FAILS_MAX

    def need_marks(self, ident: str, number: int) -> tuple[int, int, int]:
        """Scores one listing against the requirements in force for one item
        and returns counts of met, broken and loose ones. Requirements
        spoken only in the shopper's words are skipped. A requirement that
        points to another page counts as broken when the pointed value is
        empty and is otherwise replaced by it. A false key verdict or a
        figure conflict is broken, a true verdict is met, a missing
        attribute on a firm requirement is broken, and anything else is
        loose."""
        met = broken = loose = 0
        for n, need in self.needs_now():
            if n != number or self.said_only(n, need):
                continue
            pointed = self.ref_need(need)
            if pointed == '':
                loose += 1  # (K1b) the pointed listing is unread: no proof either way
                continue
            need = pointed or need
            ok, why = self.key_verdict(ident, need)
            if ok is False or self.figure_conflict(ident, need):
                broken += 1
            elif ok is True:
                met += 1
            elif why.startswith('it has no') and need in self.items[number - 1].musts:
                broken += 1
            else:
                loose += 1
        return met, broken, loose

    def commit_pool(self, number: int, rest: list[str]) -> list[str]:
        """Ranks an item's candidate listings for checkout and returns their
        ids in order. It skips listings without full details, sold out, not
        buyable, unpriced, removed by the model after a code-based add, over
        budget given the rest of the cart, or breaking any need. For
        cheapest picks strict matches come first by price; otherwise more
        met needs win, then fewer loose marks, then lower price."""
        cheapest = self.brief.get('pick') == 'cheapest'
        ranked = []
        for ident in self.item_ids(number):
            if ident not in self.full or self.sold_out(ident) or not self.buyable(ident) or self.price_of(ident) is None:
                continue
            if ident in self.model_removed and ident in self.code_carted:
                continue
            if not self.price_fits(ident, number, rest):
                continue
            met, broken, loose = self.need_marks(ident, number)
            if broken:
                continue
            price = self.price_of(ident) or 0.0
            ranked.append(((0, price, -met) if cheapest and not loose else (1 if cheapest else 0, -met, loose, price), ident))
        return [i for _, i in sorted(ranked)]

    def commit_basket(self, thrifty: bool=False) -> dict[str, int] | None:
        # (E1, K7d) every free item's best pool line; bound items as a set: a device and parts that fit it
        # (E1b) thrifty: each item's cheapest pool line and the cheapest fitting set, for a basket over the budget
        """Builds a final cart plan mapping listing ids to quantities, or
        returns None when some item has no candidate. Free items reuse a
        fitting line already in the cart unless the brief asks for an
        extreme pick, otherwise they take the top pool line, or the cheapest
        one in thrifty mode. Bound items are chosen as a set: a few top
        devices are tried with parts that fit each, scored by unknown fits
        and cost. A plan over budget retries once in thrifty mode."""
        if not self.items or not self.category_key():
            return None
        self.set_lacking = []
        held = {i: self.cart_lines.get(i) or self.held_units(i) or 1 for i in self.cart_ids()}
        extreme = self.brief.get('pick') in ('cheapest', 'most', 'least')
        parts_of: dict[int, list[int]] = {}
        for part, main in self.bound:
            parts_of.setdefault(main, []).append(part)
        if set(parts_of) & {p for ps in parts_of.values() for p in ps}:
            parts_of = {}  # a chain of bindings: each item on its own, the fit check after carting decides
        tied = set(parts_of) | {p for ps in parts_of.values() for p in ps}
        index = self.fit_index() if parts_of else None
        plan: dict[str, int] = {}

        def kept(number: int) -> list[str]:
            """Inner helper that picks the held listings still fit for one
            item: those belonging to that item number that are not sold out,
            can be bought, have a fully read record, and break none of the
            requirements in force. Returns them as a list of listing ids."""
            return [i for i in held if self.item_of(i) == number and not self.sold_out(i) and self.buyable(i) and i in self.full and not self.need_marks(i, number)[1]]
        for number, item in enumerate(self.items, 1):
            if number in tied:
                continue
            keep = kept(number)
            if keep and not extreme:
                plan[keep[0]] = item.qty
                continue
            pool = self.commit_pool(number, list(plan))
            if not pool:
                self.trace.append({'kind': 'commit_none', 'item': number})
                return None
            plan[min(pool, key=lambda i: (self.price_of(i) or 0.0, pool.index(i))) if thrifty else pool[0]] = item.qty
        for main in sorted(parts_of):
            devices = self.commit_pool(main, list(plan))
            keep = kept(main)
            if keep and not extreme:
                devices = keep[:1] + [d for d in devices if d != keep[0]]
            best = None
            lacking: dict[int, int] = {}
            for rank, device in enumerate(devices[:SET_DEVICES]):
                trial = {**plan, device: self.items[main - 1].qty}
                unknown = 0
                for part in sorted(set(parts_of[main])):
                    pool = self.pick_bound(part, self.commit_pool(part, list(trial)), trial, index)
                    if not pool:
                        lacking[part] = lacking.get(part, 0) + 1
                        trial = {}
                        break
                    pick = min(pool, key=lambda i: (self.fit_state(i, device, part, main, index or {}) is None, self.price_of(i) or 0.0)) if thrifty else pool[0]
                    unknown += self.fit_state(pick, device, part, main, index or {}) is None
                    trial[pick] = self.items[part - 1].qty
                if not trial:
                    continue
                cost = sum(((self.price_of(i) or 0.0) * n for i, n in trial.items())) if self.brief.get('pick') == 'cheapest' or thrifty else 0.0
                key = (cost, unknown, rank) if thrifty else (unknown, cost, rank)
                if best is None or key < best[0]:
                    best = (key, trial)
            if best is None:
                self.trace.append({'kind': 'commit_none', 'item': main, 'set': True, 'devices': len(devices), 'lacking': lacking})
                self.set_lacking = sorted(lacking, key=lambda p: -lacking[p])
                return None
            plan = best[1]
        if not self.plan_cost_ok(plan):
            self.trace.append({'kind': 'commit_over', 'plan': plan, 'thrifty': thrifty})
            return None if thrifty else self.commit_basket(True)
        return plan

    def recheck_stock(self, lines: list[str]) -> list[str]:
        # (N1b) a note came with a page read by code: each line's offer page is read again, so its stock field speaks
        tool = self.offer_tool()
        target = self.single_target(tool) if tool else None
        if not tool or not target or not self.stock_key:
            return []
        for ident in lines[:3]:
            if self.finished or self.left() <= self.tail() + 2 or self.rushed():
                break
            faults: list[str] = []
            args = _shape({target: ident}, self.schemas.get(tool), 'args', faults)
            reply = None if faults else self.act(tool, args)
            if reply is None:
                break
            self.offer_seen[ident] = self.step
            self.observe(tool, reply.get('observation'))
        gone = [i for i in lines if not self.buyable(i)]
        self.trace.append({'kind': 'stock_recheck', 'lines': lines[:3], 'gone': gone})
        return gone

    def sold_replan(self, plan: dict[str, int]) -> dict[str, int] | None:
        # (N1) a page read just before the buy said a chosen listing is gone: find the line, then plan the basket without it
        if not self.read_sold:
            return plan
        self.read_sold = ''
        if not any((self.sold_out(i) for i in plan)):
            self.recheck_stock(list(plan))
        gone = [i for i in plan if self.sold_out(i) or not self.buyable(i)]
        self.trace.append({'kind': 'sold_replan', 'gone': gone})
        if not gone:
            return plan
        self.unavailable.update(gone)
        fresh = self.commit_basket()
        cart = self.roles.get('cart')
        if not fresh or not cart or any((i in gone for i in fresh)):
            return None
        calls = self.cart_calls(fresh, [i for i in self.cart_ids() if i not in fresh])
        if calls is None or len(calls) + COMMIT_SPARE > self.left():
            return None
        lines = ', '.join((f'{i} x{n}' for i, n in fresh.items()))
        for at, args in enumerate(calls):
            faults: list[str] = []
            args = _shape(args, self.schemas.get(cart), 'args', faults)
            reply = None if faults else self.act(cart, args)
            if reply is None or self.finished:
                if at:  # (N1c)
                    self.replan_note = f"Not run: {', '.join(gone)} went out of stock; Cairn began setting the cart to {lines} and a cart call failed, so the cart may be part changed. View the cart, make every item whole at its quantity with lines that fit, then check out."
                return None
            self.note_cart(cart, args)
            self.observe(cart, reply.get('observation'))
        self.code_carted.update(fresh)
        self.trace.append({'kind': 'sold_replanned', 'lines': fresh})
        misfit = self.fit_faults()
        if misfit:  # (N1c)
            self.replan_note = f"Not run: {', '.join(gone)} went out of stock, so Cairn set the cart to {lines}, but the fit check now reports: {'; '.join(misfit[:2])}. Replace the line it names with one that fits, then check out."
            return None
        return fresh

    def commit_order(self, why: str) -> str:
        """Lets code place the order directly. It returns an empty string
        without acting when the run is over, the cart or buy tool is
        unknown, attempts are used up, model time is short, the basket plan
        is empty, the cart calls do not fit the steps left, or the buy
        arguments fail the schema. Otherwise it sends each shaped cart call,
        aborts on fit faults, passes the order gate, and checks out. Returns
        a note telling the model whether the purchase went through or how to
        fix a refusal."""
        cart, buy = (self.roles.get('cart'), self.roles.get('buy'))
        if self.finished or not cart or not buy or self.commit_tried >= COMMIT_TRIES or self.model_room() < CALL_FLOOR:
            return ''
        plan = self.commit_basket()
        if not plan:
            return ''
        drop = [i for i in self.cart_ids() if i not in plan]
        calls = self.cart_calls(plan, drop)
        if calls is None or len(calls) + COMMIT_SPARE > self.left():
            self.trace.append({'kind': 'commit_room', 'why': why, 'left': self.left()})
            return ''
        faults: list[str] = []
        buy_args = _shape(dict(self.brief.get('buy_args') or {}), self.schemas.get(buy), 'args', faults)
        if faults:
            return ''
        self.commit_tried += 1
        done = []
        for args in calls:
            faults = []
            args = _shape(args, self.schemas.get(cart), 'args', faults)
            reply = None if faults else self.act(cart, args)
            if reply is None or self.finished:
                return ''
            self.note_cart(cart, args)
            self.observe(cart, reply.get('observation'))
            done.append(_dump(args))
        self.code_carted.update(plan)
        misfit = self.fit_faults()
        if misfit:
            self.trace.append({'kind': 'commit_misfit', 'faults': misfit[:3]})
            return ''
        if self.left() > len(calls) + COMMIT_SPARE:
            self.read_sold = ''
            self.line_pages(list(plan))  # (P1b)
            fresh = self.sold_replan(plan)  # (N1)
            if not fresh:
                said, self.replan_note = (self.replan_note, '')
                gone = ', '.join((i for i in plan if self.sold_out(i) or not self.buyable(i)))
                said = said or (f'Not run: Cairn put {gone} in the cart to check out, but a page read just now says it is no longer available, and no other read listing of its item is free of broken requirements. Take it out, find another listing of that item that fits, then check out.' if gone else '')
                return said + '\nCart now: ' + self.cart_text() if said and not self.finished and self.left() > 1 else ''
            plan = fresh
        said = ''
        if self.left() >= 2:
            go, said = self.gate('order')
            if not go and said and not self.finished and self.left() > 0:  # (G1) the gate's hold reaches the model
                carted = ', '.join((f'{i} x{n}' for i, n in plan.items()))
                return f'Not run: Cairn set the cart to {carted} to check out, and the check before the order says: {said} Apply that (fix any line it touches), then check out.'
            if not go or self.finished or self.left() <= 0:
                return ''
        told = f' [{said}]' if said else ''  # (R8)
        reply = self.act(buy, buy_args)
        self.trace.append({'kind': 'commit', 'why': why, 'lines': plan, 'drop': drop, 'reply': _clip(reply, 200)})
        if reply is None:
            return ''
        self.buys += 1
        seen = reply.get('observation')
        if not reply.get('finished'):
            self.refused_at = self.step
        self.observe(buy, seen)
        lines = ', '.join((f'{i} x{n}' for i, n in plan.items()))
        self.commit_log.append(lines)
        if self.finished:
            return f'Not run (Cairn acted instead): every item had a read listing that no requirement in force fails ({lines}), so Cairn set the cart and checked out{told}. Store reply: ' + self.show(seen)
        return f'Not run (Cairn acted instead): Cairn set the cart to {lines} (read listings no requirement in force fails) and checked out{told}; the store refused it: ' + self.show(seen) + '\nApply the change, fix the cart if a line no longer fits, and check out again; end without a purchase only if a requested item truly has no fitting listing.'

    def call_model(self, model: str, messages: list[dict[str, Any]], max_tokens: int, tools: list[dict[str, Any]] | None) -> tuple[dict[str, Any] | None, Any]:
        """Sends one chat completion request through the proxy at temperature
        zero, with tools when given, using a client timed to the remaining
        model time. For anthropic models the first and last messages are
        marked for prompt caching. A reply with content or tool calls adds
        its reported cost and returns the message with status 200; an empty
        reply or an error is traced and returns None with a status code,
        taken from the error body when present."""
        sent = messages
        if model.startswith('anthropic/') and len(messages) > 1:
            sent = [dict(m) for m in messages]
            marks = [0] + ([len(sent) - 1] if len(sent) > 1 else [])
            for index in marks:
                content = sent[index].get('content')
                if isinstance(content, str) and content:
                    sent[index]['content'] = [{'type': 'text', 'text': content, 'cache_control': {'type': 'ephemeral'}}]
        body: dict[str, Any] = {'model': model, 'messages': sent, 'max_tokens': max_tokens, 'temperature': 0}
        if tools:
            body['tools'] = tools
            body['tool_choice'] = 'auto'
        result = _llm_within(self.model_room()).post_verbose('/inference/chat/completions', body)
        data = result.data
        if isinstance(data, dict) and data.get('choices'):
            usage = data.get('usage') or {}
            if isinstance(usage.get('cost'), (int, float)):
                self.cost += float(usage['cost'])
            message = data['choices'][0].get('message') or {}
            if message.get('content') or message.get('tool_calls'):
                return (message, 200)
            self.trace.append({'kind': 'llm_fail', 'model': model, 'status': 0})
            return (None, 0)
        error = result.error or {}
        status = error.get('status')
        if isinstance(data, dict) and isinstance(data.get('error'), dict):
            status = _count(data['error'].get('code'))
            error = {'body': data['error'].get('message')}
        self.trace.append({'kind': 'llm_fail', 'model': model, 'status': status, 'body': str(error.get('body') or '')[:200]})
        return (None, status)

    def ask_json(self, prompt: str, models: list[str], max_tokens: int=1800) -> dict[str, Any] | None:
        """Asks each model in turn with a single user prompt and returns the
        first reply that parses as a JSON object. It stops early with None
        when the breaker has tripped, credit has run out or the total call
        cap is reached, and returns None if no model gives a valid object."""
        for model in models:
            message = self.think([{'role': 'user', 'content': prompt}], [model], max_tokens)
            got = _json_obj((message or {}).get('content'))
            if got is not None:
                return got
            if self.broke or self.no_credit or self.calls >= self.all_calls:
                return None
        return None

    def act(self, name: str, args: dict[str, Any]) -> dict[str, Any] | None:
        """Sends one tool call to the environment and returns the response
        data, or None when it cannot go through. It cleans the arguments,
        views the cart before a buy, reuses a cached repeat search and
        spaces calls by a minimum gap. On success it updates the step and
        finished flag and feeds the observation to the record and search
        learners; on a conflict it marks finished, resyncs or skips the step
        and retries up to four times, while client errors stop and a payment
        error marks the run broke."""
        args = self.code_free(name, args)
        if self.is_buy(name, args) and not self.viewing:
            self.view_cart()
        again = self.same_search(name, args)
        if again is not None:
            return again
        payload = dict(self.binding)
        payload['step'] = self.step + 1
        payload['action'] = {'name': name, 'args': args}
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
                data = result.data
                self.step = data['step'] if isinstance(data.get('step'), int) else self.step + 1
                if data.get('finished'):
                    self.finished = True
                if name != self.roles.get('ask'):
                    data['observation'] = self.unspelled(name, data.get('observation'))
                seen = data.get('observation')
                self.note_read(name, args, seen)
                self.learn_engine(name, args, seen)
                self.note_hits(name, args, seen)
                if name == self.facts_tool() and isinstance(seen, dict) and not _failed(seen) and self.ident(seen) and not _fact_block(seen):
                    self.factless.add((name, self.ident(seen)))
                if name in self.page_tools() and not _failed(seen):
                    found = self.records_in(seen)
                    self.fact_homes.update((k for _, r in found for k, v in r.items() if isinstance(v, dict) and _fact_block({k: v})))
                    for ident, record in found:
                        if ident not in self.full and any((isinstance(record.get(k), dict) for k in self.fact_homes)):
                            self.full[ident] = dict(record)
                if name in self.page_tools() and (not (isinstance(seen, dict) and seen.get('error'))) and not _failed(seen):
                    shown = _dump(seen)
                    for value in args.values():
                        named = [v.strip() for v in (value if isinstance(value, list) else [value]) if isinstance(v, str) and (not isinstance(value, list) or v.strip() in shown)]
                        self.opened.update(named)
                        for ident in named:
                            self.views.setdefault(ident, set()).add(name)
                self.keep_search(name, args, data)
                return data
            error = result.error or {}
            status = error.get('status')
            body = str(error.get('body') or '')
            self.trace.append({'kind': 'env_fail', 'status': status, 'body': body[:200]})
            if status == 409:
                low = body.lower()
                if 'finish' in low or 'quarantin' in low or 'finaliz' in low:
                    self.finished = True
                    return None
                found = re.search('expected (\\d+)', body)
                if found:
                    self.step = int(found.group(1)) - 1
                    payload['step'] = self.step + 1
                    continue
                if 'reuse' in low or 'different action' in low:
                    self.step += 1
                    payload['step'] = self.step + 1
                    continue
                return None
            if status in (400, 401, 402, 403, 404, 422):
                if status == 402:
                    self.broke = True
                return None
        return None

    def unspelled(self, name: str, observation: Any) -> Any:
        """Normalises a tool observation by restoring embedded structure and
        folding twin records, treating it as a page unless it came from the
        search tool. For page-view tools it also collects field names seen
        on unopened rows; any record with at least the minimum number of
        scalar fields outside those names gets them moved under an
        attributes key, for a single record or lists of records in a top-
        level dict."""
        views = {self.roles.get('open'), self.roles.get('offer'), self.roles.get('compare')}
        out = _fold_twins(_restore(observation, page=name in views or name != self.roles.get('search')))
        if name not in views:
            return out
        self.row_keys.update((k for ident, row in self.rows.items() if ident not in self.opened for k in row))
        known = self.row_keys
        if not known:
            return out

        def gathered(record: Any) -> Any:
            """Inner helper that regroups a loose listing record. A record that
            is a dict, has no attribute block, and carries a listing id has
            its unknown scalar fields (strings and numbers, not booleans)
            moved into an attributes sub-dict. Returns the record unchanged
            when it fails those tests or has fewer such fields than a record
            needs."""
            if not isinstance(record, dict) or _fact_block(record) or not self.ident(record, True):
                return record
            extra = {k: v for k, v in record.items() if k not in known and isinstance(v, (str, int, float)) and not isinstance(v, bool)}
            if len(extra) < RECORD_FIELDS:
                return record
            return {**{k: v for k, v in record.items() if k not in extra}, 'attributes': extra}
        if isinstance(out, dict) and self.ident(out):
            return gathered(out)
        if isinstance(out, dict):
            return {k: [gathered(r) for r in v] if isinstance(v, list) else v for k, v in out.items()}
        return out

    def read_request(self) -> None:
        """Reads the task request and tool list once and asks the model for a
        structured brief, retrying with a stronger model when items or a buy
        role are missing or items look like they share a shelf, and waiting
        for a late answer if none came. It fixes tool roles, separates buy
        and refuse arguments when one tool does both, builds and merges item
        records, records fit bindings and lookups, then reads budget,
        message and step limits and process steps from the brief."""
        lines = []
        for tool in self.tools:
            fn = tool['function']
            lines.append(f"- {fn['name']}: {fn.get('description', '')} | parameters: {_dump(fn.get('parameters') or {})}")
        prompt = BRIEF + '\nTOOLS:\n' + '\n'.join(lines) + '\n\nREQUEST:\n' + self.request
        if self.view.get('opening') is not None:
            prompt += '\n\nOPENING NOTE FROM THE STORE:\n' + _dump(_clip(self.view.get('opening'), 1500))
        brief = self.ask_json(prompt, [LIGHT], 4000) or {}
        if not self.no_credit and (not _items(brief.get('items')) or not isinstance(brief.get('roles'), dict) or (not brief['roles'].get('buy'))):
            brief = self.ask_json(prompt, [HEAVY, LIGHT], 2500) or brief
        elif not self.no_credit and self.shared_shelf(brief):
            again = self.ask_json(prompt, [HEAVY], 2500) or {}
            if _items(again.get('items')) and isinstance(again.get('roles'), dict) and again['roles'].get('buy'):
                brief = again
        while not brief and not self.no_credit and self.calls < self.all_calls and self.clock() < BRIEF_BY:
            time.sleep(BRIEF_GAP)
            brief = self.ask_json(prompt, [LIGHT, HEAVY], 2500) or {}
        if brief:
            self.waited = 0
        self.brief = brief
        roles = brief.get('roles') if isinstance(brief.get('roles'), dict) else {}
        self.roles = {k: v for k, v in roles.items() if isinstance(v, str) and v in self.schemas}
        for key in ('buy_args', 'refuse_args'):
            if not isinstance(brief.get(key), dict):
                brief[key] = {}
        buy, refuse = (self.roles.get('buy'), self.roles.get('refuse'))
        if buy and buy == refuse and (not brief['buy_args'] or not brief['refuse_args'] or brief['buy_args'] == brief['refuse_args']):
            ask = f'The store tool {buy} both checks out and ends without a purchase, depending on its arguments. Its schema: ' + _dump(self.schemas.get(buy)) + '\nReturn ONE JSON object and nothing else: {"buy_args": the fixed arguments that check out, "refuse_args": the fixed arguments that end without a purchase} (only the arguments that choose the mode).'
            fixed = self.ask_json(ask, [LIGHT, HEAVY], 1500) or {}
            if isinstance(fixed.get('buy_args'), dict) and isinstance(fixed.get('refuse_args'), dict) and (fixed['buy_args'] != fixed['refuse_args']):
                brief['buy_args'], brief['refuse_args'] = (fixed['buy_args'], fixed['refuse_args'])
        for entry in _items(brief.get('items')):
            if not isinstance(entry, dict):
                continue
            quantity = _count(entry.get('quantity'))
            count = quantity if quantity and quantity > 0 else 1
            musts = [str(m) for m in _items(entry.get('musts')) if m]
            self.items.append(Item(str(entry.get('name') or 'the product'), str(entry.get('shelf') or ''), count, musts))
        for item in self.items:
            item.qty = self.quoted_count(item)
        merged: list[Item] = []
        became: dict[int, int] = {}
        for old, item in enumerate(self.items, 1):
            twin = next((m for m in merged if item.shelf.strip() and m.qty == item.qty and _words(m.shelf) == _words(item.shelf) and (not any((_words(a.split(':')[0]) == _words(b.split(':')[0]) and _words(a.partition(':')[2]) != _words(b.partition(':')[2]) for a in m.musts for b in item.musts)))), None)
            if twin is None:
                merged.append(item)
                became[old] = len(merged)
            else:
                became[old] = merged.index(twin) + 1
                twin.musts += [m for m in item.musts if m not in twin.musts]
                self.trace.append({'kind': 'items_merged', 'into': twin.name, 'dropped': item.name})
        self.items = merged
        if not self.items:
            self.items = [Item('the requested product', '', 1, [])]
        for pair in _items(brief.get('fits')):
            if isinstance(pair, dict):
                part, main = (became.get(_count(pair.get('item')) or 0), became.get(_count(pair.get('with')) or 0))
                if part and main and (part != main) and (1 <= part <= len(self.items)) and (1 <= main <= len(self.items)) and ((part, main) not in self.bound):
                    self.bound.append((part, main))
        for lookup in _items(brief.get('lookups')):
            text = str(lookup).strip()
            if re.search('\\b(?:picked|chosen|you (?:pick|choose|buy|order))\\b', text, re.I):
                self.trace.append({'kind': 'own_pick_condition', 'need': text[:120]})
                continue
            if not any((text in item.musts for item in self.items)):
                key = _words(text.split(':')[0])
                text = next((m for item in self.items for m in item.musts if _words(m.split(':')[0]) == key), text)
            number = next((n for n, item in enumerate(self.items, 1) if text in item.musts), 1)
            if text and (number, text) not in self.refs:
                self.refs.append((number, text))
        self.unmix()
        self.drop_described()
        self.likeness_musts()
        self.read_conditions()
        budget = brief.get('budget')
        if isinstance(budget, str) and re.fullmatch('\\s*\\d+(\\.\\d+)?\\s*', budget):
            budget = float(budget)
        if isinstance(budget, (int, float)) and (not isinstance(budget, bool)) and (budget > 0):
            self.budget = budget
        limit = _count(brief.get('messages'))
        if limit is not None and limit >= 0:
            self.msg_limit = limit
        elif self.roles.get('ask'):
            self.msg_limit = 3
        steps = _count(brief.get('steps'))
        if steps is not None and 10 <= steps < self.max_steps:
            self.max_steps = steps
            self.set_budget()
        for entry in _items(brief.get('process')):
            if isinstance(entry, dict) and str(entry.get('step') or '').strip():
                when = str(entry.get('when') or '').strip().lower()
                self.process.append({'step': str(entry['step']).strip(), 'when': when if when in ('choose', 'order', 'end') else 'order', 'messages': max(0, _count(entry.get('messages')) or 0), 'okay': entry.get('okay') is True})
        if self.roles.get('ask'):
            talk = [p['messages'] for p in self.process if p['when'] in ('order', 'end') and p['messages']]
            self.reserve = min(max(talk), self.msg_limit) if talk and self.msg_limit > SCARCE_MESSAGES else 0

    def quoted_count(self, item: Item) -> int:
        """Re-reads an item's quantity from the request text. Quantities of one
        or less are returned as they are. It scans for a number from 1 to
        99, optionally with a times sign, followed by words, skips a leading
        of-phrase, and requires the first long word to match this item's
        name or store label roots. Returns that number when this item has
        the best word overlap among all items; otherwise it traces the case
        and returns 1."""
        if item.qty <= 1:
            return item.qty
        bare = lambda text: re.sub('[^a-z0-9 ]', ' ', text.lower())
        own = {w for w in _roots(bare(item.name + ' ' + (item.shelf or ''))) if len(w) >= 3}
        names = [{w for w in _roots(bare(o.name + ' ' + (o.shelf or ''))) if len(w) >= 3} for o in self.items if o is not item]
        names = [own] + [n for n in names if n != own]
        mine = 0
        spread_count = 0  # (Q1c) an "N of <product>" count other than the brief's: used only when no other count is written
        text = ' '.join(self.request.lower().split())
        for found in re.finditer('(?<![\\d.,])(\\d+)\\s*(?:x|\u00d7)?\\s+(?=([a-z][^.;:!?]{0,80}))', text):
            seq = re.findall('[a-z]+', found.group(2))[:8]
            seq = seq[2:] if seq[1:2] == ['of'] else seq
            seq = [w for w in seq if w not in ('of', 'the')][:6]
            spread = found.group(2).split()[:1] == ['of']  # (Q1) "2 of the same listing from RAM": the product further on
            lead = _roots(' '.join([w for w in seq if len(w) >= 3][:None if spread else 1]))
            said = _roots(' '.join(seq))
            if not lead & names[mine] or not 1 <= int(found.group(1)) <= 99:
                continue
            whose = max(range(len(names)), key=lambda n: (len(said & names[n]) / max(1, len(names[n])), len(said & names[n])))
            if whose == mine and spread and int(found.group(1)) != item.qty:  # (Q1b) "I bought 2 of those cables ... I need 3 cables"
                spread_count = spread_count or int(found.group(1))
                continue
            if whose == mine:
                return int(found.group(1))
        if spread_count:
            self.trace.append({'kind': 'count_of_form', 'item': item.name, 'was': item.qty, 'now': spread_count})
            return spread_count
        self.trace.append({'kind': 'count_unwritten', 'item': item.name, 'was': item.qty})
        return 1

    @staticmethod
    def shared_shelf(brief: dict[str, Any]) -> bool:
        """Static check of whether two or more requested items in the brief
        name the same shelf, after word normalising and ignoring items with
        no shelf. Returns True when any shelf name repeats, and False when
        all are distinct or none are given."""
        shelves = [_words(str(e.get('shelf') or '')) for e in _items(brief.get('items')) if isinstance(e, dict)]
        shelves = [s for s in shelves if s]
        return len(shelves) != len(set(shelves))

    def unmix(self) -> None:
        """For each item that has both pointer needs, which refer to another
        listing, and other needs, asks the model which of the other needs
        actually describe that other listing. Needs it names are removed
        from the item and folded into the first pointer need as a note about
        that listing, with the reference list updated to the new text and
        the move traced. Items lacking either kind, or with nothing moved,
        are left alone."""
        for number, item in enumerate(self.items, 1):
            pointers = [need for n, need in self.refs if n == number and need in item.musts]
            rest = [m for m in item.musts if m not in pointers]
            if not pointers or not rest:
                continue
            prompt = UNMIX + '\n\nREQUEST:\n' + self.request + f'\n\nPRODUCT: {item.name}\nREQUIREMENTS POINTING AT ANOTHER LISTING:\n' + '\n'.join(pointers) + '\nOTHER REQUIREMENTS:\n' + '\n'.join(rest)
            got = self.ask_json(prompt, [HEAVY, LIGHT], 1500) or {}
            moved = [m for m in rest if m in [str(x).strip() for x in _items(got.get('describe_other'))]]
            if not moved:
                continue
            item.musts = [m for m in item.musts if m not in moved]
            joined = pointers[0] + ' (that listing: ' + '; '.join(moved) + ')'
            item.musts = [joined if m == pointers[0] else m for m in item.musts]
            self.refs = [(n, joined if (n, need) == (number, pointers[0]) else need) for n, need in self.refs]
            self.trace.append({'kind': 'unmix', 'item': number, 'moved': moved})

    def likeness_musts(self) -> None:
        """Drops requirement options that the request mentions only as a
        comparison, inside a like-a or like-the phrase not preceded by a
        pronoun, modal or negation. Each item's firm requirements are split
        into options on commas and or; options whose words appear only
        inside those spans are removed. Page-pointer requirements and
        unaffected ones are kept, partly affected ones are rewritten with
        the remaining options, and fully affected ones are dropped, each
        change being traced."""
        low = self.request.lower()
        spans = []
        for hit in re.finditer('\\blike\\s+(?:a|an|the|some)\\b[^.,;:!?]*', low):
            before = low[max(0, hit.start() - 30):hit.start()]
            if not re.search("(?:\\b(?:i|we|you|they|he|she|would|should|could|might|do|did|does|to)|'d|n't)\\s+(?:\\w+\\s+)?$", before):
                spans.append(hit.span())
        if not spans:
            return
        pointers = {need for _, need in self.refs}

        def likeness_only(option: str) -> bool:
            """Inner check that an option's words all sit inside the likeness
            spans of the lowered request text. It finds every place where a
            word of three or more letters or digits from the option occurs
            as a whole word, and returns True only when there is at least
            one such place and every one falls within a span."""
            places = [m.start() for w in re.findall('[a-z0-9]{3,}', option.lower()) for m in re.finditer('\\b' + re.escape(w) + '\\b', low)]
            return bool(places) and all((any((a <= p < b for a, b in spans)) for p in places))
        for item in self.items:
            kept = []
            for must in item.musts:
                prop, _, value = must.partition(':')
                options = [o.strip() for o in re.split('\\s*,\\s*|\\s+or\\s+', value) if o.strip()]
                left = [o for o in options if not likeness_only(o)]
                if must in pointers or not options or len(left) == len(options):
                    kept.append(must)
                elif left:
                    kept.append(f'{prop.strip()}: ' + ', '.join(left))
                    self.trace.append({'kind': 'likeness_option', 'was': must, 'now': kept[-1]})
                else:
                    self.trace.append({'kind': 'likeness_must', 'dropped': must})
            item.musts = kept

    def drop_described(self) -> None:
        """Removes needs from an item that merely restate what its pointer
        needs already say. A non-pointer need of the property: value form is
        dropped when its property and value words together are a subset of
        the value words of some pointer need for the same item. Dropped
        needs are recorded in the trace per item."""
        for number, item in enumerate(self.items, 1):
            pointers = [need for n, need in self.refs if n == number and need in item.musts]
            said = [_value_words(p.partition(':')[2]) for p in pointers]
            moved = []
            for must in item.musts:
                prop, value = (_value_words(must.partition(':')[0]), _value_words(must.partition(':')[2]))
                if must not in pointers and prop and value and any(((prop | value) <= s for s in said)):
                    moved.append(must)
            if moved:
                item.musts = [m for m in item.musts if m not in moved]
                self.trace.append({'kind': 'described_other', 'item': number, 'moved': moved})

    def described(self, number: int, need: str) -> bool:
        """Judges whether a property-value need for an item concerns something
        the read listings do not carry as an attribute. It returns False for
        needs already pointed at or looked up, values already seen, values
        that refer to another listing or a comparison, and long values
        sharing words with another item's name. Short values also need
        enough seen ids and pass only when under a third of at least three
        read records carry the property; longer ones pass when three fact
        blocks were read and none has a matching key."""
        if need in [m for _, m in self.refs] or need in [str(x) for x in _items(self.brief.get('lookups'))]:
            return False
        prop, _, value = need.partition(':')
        short = len(re.findall('[a-z0-9]+', value.lower())) < 4
        if not prop.strip() or (short and (re.search('\\d', value) or not _value_words(value) or len(self.item_ids(number)) < SEEN_FOR_SHORT)):
            return False
        if short:
            if any((self.value_seen(number, w) for w in _value_words(value))) or re.search('\\b(?:listing|page|shown|other than|unlike|same as)\\b', value, re.I):
                return False
            carriers, read = self.prop_carriers(number, prop)
            return read >= 3 and carriers * 3 < read
        if any((self.value_seen(number, o) for o in re.split('\\s*,\\s*|\\s+or\\s+', value) if _value_words(o))):
            return False
        if re.search('\\b(?:listing|page|shown|other than|unlike|same as)\\b', value, re.I):
            return False
        item = self.items[number - 1]
        if any(({w for w in _stem(other.name) if len(w) >= 4} & _stem(value) for other in self.items if other is not item)):
            return False
        cat_key = self.category_key()
        keys: set[str] = set()
        read = 0
        for record in self.full.values():
            if cat_key and (not self.owns(item, str(record.get(cat_key) or ''))):
                continue
            block = _fact_block(record) or {}
            if block:
                read += 1
                keys |= {_words(k) for k in block}
        return read >= 3 and (not any((_stem(k) & _stem(prop) for k in keys)))

    def ledger(self) -> str:
        """Builds the bullet-list task summary shown to the model. For each
        item it gives name, store label, quantity and live requirements
        (with values from pointed pages), plus shopper-worded notes that
        decide nothing and requirements the shopper dropped. It then adds
        budget and its scope, the pick rule, the in-stock rule unless
        switched off, wishes, request rules, search-engine notes, the quiet-
        decline rule, required process steps with their timing, and which
        tools show listing attributes and pages."""
        parts = []
        many = len(self.items) > 1
        for number, item in enumerate(self.items, 1):
            live = [m for m in item.musts + item.told if m not in item.dropped]
            told = [m for m in live if self.described(number, m)]
            needs = [m + (f' (the page it points at gives: {self.ref_values[m]})' if m in self.ref_values else '') for m in live if m not in told]
            head = f'item {number}: {item.name}' if many else f'item: {item.name}'
            if item.shelf:
                head += f' (store label: {item.shelf})'
            head += f', quantity {item.qty}'
            text = head + '; requirements: ' + ('; '.join(needs) if needs else 'none beyond the kind of product')
            if told:
                text += "; described in the shopper's words, which no listing attribute states (decides nothing): " + '; '.join(told)
            if item.dropped:
                text += '; dropped by the shopper, so any value of these now fits: ' + '; '.join(item.dropped)
            parts.append(text)
        brief = self.brief
        if self.budget is not None:
            scope = 'for each item' if brief.get('budget_scope') == 'each' else 'in total'
            parts.append(f"budget: at most {self.budget} {brief.get('budget_unit') or ''} {scope}".replace('  ', ' '))
        pick = brief.get('pick')
        if pick == 'cheapest':
            parts.append('pick: the cheapest listing that fits (lowest price)')
        elif pick in ('most', 'least'):
            parts.append(f"pick: the {pick} {brief.get('pick_measure') or ''} among fitting listings".replace('  ', ' '))
        else:
            parts.append('pick: any listing that fits everything')
        if brief.get('in_stock_only', True) is not False:
            parts.append('in stock only')
        for wish in _items(brief.get('wishes')):
            parts.append(f'wish (tie-breaker only): {wish}')
        for rule in _items(brief.get('rules')):
            parts.append(f'rule from the request: {rule}')
        engine = self.engine_text()
        if engine:
            parts.append(engine)
        if brief.get('quiet_decline') is True:
            parts.append('if nothing fits: end without naming or suggesting any listing')
        for entry in self.process:
            when = {'choose': 'before choosing', 'order': 'at the order (Cairn does it when you check out)', 'end': 'at an ending without a purchase (Cairn does it then)'}[entry['when']]
            parts.append(f"step the request asks for, {when}: {entry['step']}")
        facts = self.facts_tool()
        if facts and (self.facts_from.get(facts) is True or self.roles.get('offer')):
            bare = sorted((t for t in self.page_tools() | {self.roles.get('offer') or ''} if t and self.facts_from.get(t) is False))
            pages = sorted((t for t in self.page_tools() if t != facts))
            parts.append(f'listing attributes come from {facts}' + (f"; {', '.join(bare)} show none" if bare else '') + (f"; a listing's page (what a chain of pages or a page check means) is shown by {' or '.join(pages)}" if pages else ''))
        return '\n'.join(('- ' + p for p in parts))

    def status(self) -> str:
        """Builds the status text shown to the model each turn: steps used and
        left, plus escalating urges to check out as steps run low (the final
        tail, six or fewer, twelve or fewer with nothing bought, or half
        used with an untouched cart) and a warning when wall time is nearly
        up. It then adds open pointer needs to resolve, candidate leads, a
        fit plan when a bound applies and nothing is bought, recent change
        notes, an unread-hits line and the ledger."""
        left = self.left()
        text = f'[Cairn] step {self.step} of {self.max_steps} used, {left} left.'
        if left <= self.tail() + 1:
            text += ' FINAL STEPS: check out now when the cart holds a line for each item; end without a purchase only when your search showed that an item has no fitting listing (running out of steps does not show that).'
        elif left <= 6 or (left <= len(self.items) + EVENT_ROOM and self.buys == 0):
            text += ' Few steps left: set the cart to the chosen lines and check out now.'
        elif self.buys == 0 and left <= 12:
            text += ' Steps are running low: settle on your picks, fill the cart and check out within the next few steps.'
        elif self.buys == 0 and (not self.cart_touched) and (self.step >= self.max_steps // 2):
            text += " Half the steps are used and the cart is empty: cart each item's fitting listing now (the store may still sell one out)."
        if self.clock() >= WIND_DOWN and left > self.tail() + 1:
            text += ' TIME IS NEARLY UP: set the cart to the chosen lines and check out within the next two turns; an episode that runs out of time earns nothing.'
        live = {need for _, need in self.needs_now()}
        lookups = [need for _, need in self.refs if need in live and need not in self.ref_values]
        if lookups and self.buys == 0:
            text += '\n[resolve first: open the listing each of these points at, and every listing its page refers to; the last page gives the value] ' + ' | '.join(lookups[:3])
        if self.leads:
            text += '\n[review candidates] ' + ', '.join(self.leads)
        plan = self.fit_plan() if self.bound and self.buys == 0 else ''
        if plan:
            text += '\n' + plan
        if self.notes:
            text += '\n[changes so far] ' + ' | '.join(self.notes[-4:])
        unread = self.unread_line()
        if unread:
            text += '\n' + unread
        text += '\n[ledger]\n' + self.ledger()
        return text

    def ident(self, node: Any, in_list: bool=False, depth: int=0) -> str | None:
        """Returns the identifier of a record dict, or None. Dicts with fewer
        than three keys are ignored, and a learned id key holding an id-like
        value is used directly. Otherwise only top-level, list-member or
        nested dicts are tried, and a guessed id field is accepted only if
        its name contains id or its value is already a known row."""
        if not isinstance(node, dict) or len(node) < 3:
            return None
        if self.id_key and _id_like(node.get(self.id_key), True):
            return node[self.id_key].strip()
        nested = any((isinstance(v, dict) for v in node.values()))
        if not (in_list or depth == 0 or nested):
            return None
        found = _learn_id([node])
        if found and ('id' in str(found).lower() or node[found].strip() in self.rows):
            return node[found].strip()
        return None

    def learn_rows(self, node: list[Any]) -> bool:
        """Decides whether a list looks like a list of records: at least half
        its entries must be dicts with three or more fields. If the known id
        key holds id-like values in all of them it returns True; otherwise
        it tries to learn a new id key from the rows, storing it and
        returning True when found, and False otherwise."""
        rows = [n for n in node if isinstance(n, dict) and len(n) >= 3]
        if not rows or len(rows) < len(node) / 2:
            return False
        if self.id_key and all((_id_like(r.get(self.id_key), True) for r in rows)):
            return True
        found = _learn_id(rows)
        if found:
            self.id_key = found
            return True
        return False

    def absorb(self, observation: Any) -> None:

        """Walks an observation up to six levels deep and merges every
        identified dict into the known rows, keeping first-seen order. A
        boolean field flipping from true to false marks the row unavailable
        and the reverse flip clears that mark. Rows with a fact block are
        copied into the full-record store, existing full records are
        updated, and lists are first checked for whether they hold result
        rows."""
        def walk(node: Any, depth: int, in_list: bool=False) -> None:
            """Inner recursive walker, limited to depth six, that stores every
            identified record in an observation into the row table. New ids
            are appended in seen order; a field flipping from true to false
            marks the listing unavailable and the reverse clears it. Records
            carrying a fact table are copied as full details and existing
            full entries are updated, while lists are first tested for
            record shape so their entries can be identified as rows."""
            if depth > 6:
                return
            if isinstance(node, dict):
                ident = self.ident(node, in_list, depth)
                if ident:
                    if ident not in self.rows:
                        self.seen_order.append(ident)
                        self.rows[ident] = {}
                    old = self.rows[ident]
                    if any((old.get(k) is True and v is False for k, v in node.items())):
                        self.unavailable.add(ident)
                    elif any((old.get(k) is False and v is True for k, v in node.items())):
                        self.unavailable.discard(ident)
                    self.rows[ident].update(node)
                    if _fact_block(node):
                        self.full[ident] = dict(self.rows[ident])
                    elif ident in self.full:
                        self.full[ident].update(node)
                    return
                for value in node.values():
                    walk(value, depth + 1)
            elif isinstance(node, list):
                rows = self.learn_rows(node)
                for value in node:
                    walk(value, depth + 1, rows)
        walk(observation, 0)

    def labels(self) -> set[str]:
        """Gathers every string enum option found anywhere in the store tool
        schemas, walking nested schema dicts up to six levels deep. Each
        option is trimmed and lowercased. Returns the set, which serves as a
        list of category or mode labels the store itself defines."""
        found: set[str] = set()

        def walk(schema: Any, depth: int) -> None:
            """Recursive inner helper that collects every string enum option in
            a schema, stripped and lowercased, into the enclosing found set.
            It descends into nested dict values and stops below depth six or
            at anything that is not a dict."""
            if depth > 6 or not isinstance(schema, dict):
                return
            for option in schema.get('enum') or []:
                if isinstance(option, str):
                    found.add(option.strip().lower())
            for value in schema.values():
                if isinstance(value, dict):
                    walk(value, depth + 1)
        for schema in self.schemas.values():
            walk(schema, 0)
        return found

    def category_key(self) -> str | None:
        """Picks the record field most likely to hold the category. Candidates
        are short string fields of at most 40 characters with no three-digit
        runs, present in at least 80 percent of rows and with no more than
        40 distinct values. It prefers the field whose values most often
        match known labels, then fewer distinct values, wider presence and
        shorter values, and returns None when no field qualifies."""
        counts: dict[str, set[str]] = {}
        present: dict[str, int] = {}
        for row in self.rows.values():
            for key, value in row.items():
                if isinstance(value, str) and 0 < len(value) <= 40 and (not re.search('\\d{3}', value)):
                    counts.setdefault(key, set()).add(value)
                    present[key] = present.get(key, 0) + 1
        total = max(1, len(self.rows))
        known = self.labels()
        best = None
        for key, values in counts.items():
            if present[key] < 0.8 * total or len(values) > 40:
                continue
            listed = sum((1 for v in values if v.strip().lower() in known)) / len(values)
            mean = sum((len(v) for v in values)) / len(values)
            score = (-listed, len(values), -present[key], -mean)
            if best is None or score < best[0]:
                best = (score, key)
        return best[1] if best else None

    def key_table(self) -> list[tuple[str, str, int, list[str]]]:
        """Builds a table of attribute keys seen in read listings, grouped by
        category label. It keeps only groups matching an item's name or
        store label words when any do, and skips keys whose values are long,
        mostly slash-split, or look like unique free text. Twin keys are
        merged into one, keys are sorted by how many listings carry them,
        and the top few per group are kept. Returns label, key, count and up
        to four sample values per row, and stores value spread counts."""
        cat_key = self.category_key()
        groups: dict[str, dict[str, Any]] = {}
        self.key_spread: dict[tuple[str, str], tuple[int, int]] = {}
        for ident in self.seen_order:
            record = self.full.get(ident)
            if not record:
                continue
            block = _fact_block(record) or {}
            label = str(record.get(cat_key) or 'listings') if cat_key else 'listings'
            group = groups.setdefault(label, {'n': 0, 'keys': {}})
            group['n'] += 1
            done: set[str] = set()
            for key, value in block.items():
                name = _words(key)
                if not name or name in done:
                    continue
                done.add(name)
                slot = group['keys'].setdefault(name, {'n': 0, 'values': [], 'per': {}, 'plain': {}})
                slot['n'] += 1
                text = str(value).strip().lower()
                slot['per'][ident] = text
                slot['plain'][ident] = _FIRST_SPELLING.get(str(value).strip(), text).strip().lower()
                if text not in slot['values']:
                    slot['values'].append(text)
        wanted = [(_words(item.shelf or ''), _words(item.name), {w for w in _stem(item.shelf or '') | _stem(item.name) if len(w) >= 4}) for item in self.items]
        matched = {label for label in groups if any((_words(label) in (shelf, name) or {w for w in _stem(label) if len(w) >= 4} & long for shelf, name, long in wanted)) or self.owner_of(label)}
        if matched:
            groups = {label: group for label, group in groups.items() if label in matched}
        table = []
        for label, group in sorted(groups.items(), key=lambda kv: -kv[1]['n']):
            kept: list[tuple[str, dict[str, Any]]] = []
            for name, slot in sorted(group['keys'].items(), key=lambda kv: (-kv[1]['n'], len(kv[0]))):
                values = list(slot['plain'].values())
                if not values:
                    continue
                mean = sum((len(v) for v in values)) / len(values)
                if mean > 40 or sum((1 for v in values if ' / ' in v)) * 2 >= len(values):
                    continue
                recur = sum((len(set(re.findall('[a-z]{3,}', v)) & set(re.findall('[a-z]{3,}', ' '.join((o for o in values if o is not v))))) > 0 for v in values))
                if len(values) >= 4 and len(set(values)) == len(values) and (mean > 12) and (recur * 2 < len(values)):
                    continue
                twin = next((spec for other, spec in kept if self.twins(other, spec, name, slot)), None)
                if twin is not None:
                    for ident, text in slot['per'].items():
                        twin['per'].setdefault(ident, text)
                        twin['plain'].setdefault(ident, slot['plain'][ident])
                        if text not in twin['values']:
                            twin['values'].append(text)
                    twin['n'] = len(twin['per'])
                    continue
                kept.append((name, slot))
            kept.sort(key=lambda kv: -kv[1]['n'])
            for name, slot in kept[:TABLE_KEYS]:
                table.append((label, name, slot['n'], [v[:40] for v in slot['values'][:4]]))
                self.key_spread[(label, name)] = (group['n'], len(set(slot['plain'].values())))
        return table

    def not_stated(self, label: str, name: str, values: list[str]) -> str:
        """Builds a warning tag for a field whose name resembles a need's
        property but is not that property. It looks at the musts of the item
        that owns the label, skipping musts whose value is a comparison,
        range or negation. When a must's property shares a word stem with
        the field name yet differs from it, and the must's value words do
        not all appear in the shown values, it returns a short bracketed
        note; otherwise an empty string."""
        number = self.owner_of(label)
        if not number:
            return ''
        for must in self.items[number - 1].musts:
            prop, _, value = must.partition(':')
            if re.search('\\b(?:not|no|other than|unlike|at most|at least|under|over|below|above|less|more|between|within|up to|or)\\b', value, re.I):
                continue
            words = set(re.findall('[a-z0-9]{3,}', value.lower()))
            shown = set(re.findall('[a-z0-9]{3,}', ' '.join(values).lower()))
            if prop.strip() and _words(prop) != name and _stem(prop) & _stem(name) and words and (not words <= shown):
                return f' [not the stated {prop.strip()}: another property]'
        return ''

    @staticmethod
    def twins(name: str, spec: dict[str, Any], other: str, slot: dict[str, Any]) -> bool:
        """Static test of whether two variant entries describe the same
        product. The names must share a word. When neither name's words
        contain the other's, at least two shared plain fields must exist and
        all must agree; when one contains the other, most shared fields must
        agree, or with none shared they must have a non-empty value in
        common. Fields agree when equal or when the shorter word list is a
        subset of a list at most about twice as long."""
        a, b = (set(name.split()), set(other.split()))
        if not a or not b or (not a & b):
            return False

        def agree(x: str, y: str) -> bool:
            """Tests whether two text values say essentially the same thing.
            They agree when identical, or when the shorter one's word set is
            non-empty and contained in the longer one's and the longer one
            has no more than about twice as many words plus two. This guards
            against treating a short word inside a long unrelated phrase as
            a match."""
            wx, wy = (re.findall('[a-z0-9]+', x.lower()), re.findall('[a-z0-9]+', y.lower()))
            short, long = (wx, wy) if len(wx) <= len(wy) else (wy, wx)
            return x == y or (bool(short) and set(short) <= set(long) and (len(long) <= 2 * len(short) + 2))
        both = [i for i in spec['plain'] if i in slot['plain'] and spec['plain'][i].strip() and slot['plain'][i].strip()]
        same = sum((1 for i in both if agree(spec['plain'][i], slot['plain'][i])))
        if not (a <= b or b <= a):
            return len(both) >= 2 and same == len(both)
        if both:
            return same * 2 > len(both)
        return bool((set(spec['values']) & set(slot['values'])) - {''})

    def item_groups(self) -> list[list[str]]:
        """Groups the seen row ids by their category value and keeps the groups
        that seem to match the shopper's items, by equal shelf or name
        words, shared long stems, or a known owner of the label. If none
        match, all groups are kept. Groups are returned largest first, cut
        to the number of items with a minimum of one."""
        cat_key = self.category_key()
        groups: dict[str, list[str]] = {}
        for ident in self.seen_order:
            label = str(self.rows[ident].get(cat_key) or '') if cat_key else ''
            groups.setdefault(label, []).append(ident)
        wanted = [(_words(item.shelf or ''), _words(item.name), {w for w in _stem(item.shelf or '') | _stem(item.name) if len(w) >= 4}) for item in self.items]
        matched = [ids for label, ids in groups.items() if any((_words(label) in (shelf, name) or {w for w in _stem(label) if len(w) >= 4} & long for shelf, name, long in wanted)) or self.owner_of(label)]
        pool = matched or list(groups.values())
        return sorted(pool, key=lambda ids: -len(ids))[:max(1, len(self.items))]

    def single_target(self, tool: str | None) -> str | None:
        """Finds the one free-text argument a tool takes as its target, such as
        a listing id. The target is the first required plain string field
        without an enum, or the only such field when none is required.
        Returns None when there is no tool or target, or when the tool
        requires any other argument."""
        schema = self.schemas.get(tool or '') or {}
        props = schema.get('properties') or {}
        texts = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and ('enum' not in v)]
        target = next((k for k in schema.get('required') or [] if k in texts), None) or (texts[0] if len(texts) == 1 else None)
        if not tool or not target or any((k != target for k in schema.get('required') or [])):
            return None
        return target

    def price_of(self, ident: str) -> float | None:
        """Returns a listing's price as a float, or None when no price can be
        read. The value comes from the learned price field of the stored
        row; a dict value yields its first plain number, and a string is
        accepted only when it is a single figure with an optional short
        currency sign before it and short unit text after, with thousands
        commas removed. Booleans never count as prices."""
        value = (self.rows.get(ident) or {}).get(self.price_key) if self.price_key else None
        if isinstance(value, dict):
            value = next((v for v in value.values() if isinstance(v, (int, float)) and (not isinstance(v, bool))), None)
        if isinstance(value, str):
            figure = re.fullmatch('\\s*[^\\d\\s]{0,3}\\s?(\\d[\\d,]*(?:\\.\\d+)?)\\s*[A-Za-z]{0,6}\\.?\\s*', value)
            value = float(figure.group(1).replace(',', '')) if figure else None
        return float(value) if isinstance(value, (int, float)) and (not isinstance(value, bool)) else None

    def buyable(self, ident: str) -> bool:
        """Returns False for a listing that is sold out or whose stock field
        says it is out: a stock-out word, a false value, or a zero or
        negative count. Otherwise returns True, so listings with no known
        stock field count as buyable."""
        if self.sold_out(ident):
            return False
        value = (self.rows.get(ident) or {}).get(self.stock_key) if self.stock_key else None
        if isinstance(value, str) and re.search(STOCK_OUT, value.strip(), re.I):
            return False
        return not (value is False or (isinstance(value, (int, float)) and (not isinstance(value, bool)) and (value <= 0)))

    def records_in(self, observation: Any) -> list[tuple[str, dict[str, Any]]]:
        """Collects id and record pairs from an observation. A dict with its
        own id is returned alone; otherwise its list values are scanned for
        identified rows, and nested dicts are taken whole when identified or
        else searched one level deeper for row lists. A bare list is scanned
        directly, and anything else yields an empty list."""
        if isinstance(observation, dict):
            ident = self.ident(observation)
            if ident:
                return [(ident, observation)]
            found: list[tuple[str, dict[str, Any]]] = []
            for value in observation.values():
                if isinstance(value, list):
                    found += [(i, r) for r in value if isinstance(r, dict) for i in [self.ident(r, True)] if i]
                elif isinstance(value, dict):
                    inner = self.ident(value, False, 1)
                    found += [(inner, value)] if inner else [(i, r) for v in value.values() if isinstance(v, list) for r in v if isinstance(r, dict) for i in [self.ident(r, True)] if i]
            return found
        if isinstance(observation, list):
            return [(i, r) for r in observation if isinstance(r, dict) for i in [self.ident(r, True)] if i]
        return []

    def note_view(self, name: str, observation: Any) -> None:
        """Records which fields each listing record in a tool result showed. It
        adds the record keys to that tool's known key set and to the per-
        listing view keys, keeping earlier keys only when they were seen
        under the current code version and starting fresh otherwise."""
        for ident, record in self.records_in(observation):
            keys = set(record)
            self.tool_keys.setdefault(name, set()).update(keys)
            version, have = self.view_keys.get(ident, (-1, set()))
            self.view_keys[ident] = (self.version, (have if version == self.version else set()) | keys)

    def shown_already(self, name: str, ident: str) -> bool:
        """Tells whether viewing a listing with a tool would add nothing new.
        True when the tool's known output fields are all already held for
        that listing at the current data version and the listing has not
        gone; False when the tool's fields are not yet known."""
        version, have = self.view_keys.get(ident, (-1, set()))
        keys = self.tool_keys.get(name)
        return bool(keys) and version == self.version and (keys <= have) and (ident not in self.gone)

    def read_shape(self, name: str, observation: Any) -> dict[str, Any] | None:
        """Learns once per tool how its list results are laid out, caching the
        answer, including a failed attempt. It needs a dict result holding a
        list of at least two row dicts, then shows the model a clipped
        sample and keeps only names that really exist: the rows list, a
        total count, a next-page field, a paging argument, and the price and
        stock fields of a row. A count that is not a plain integer is
        dropped, and the first price and stock fields learned are adopted
        for the run."""
        if name in self.shapes:
            return self.shapes[name]
        if not isinstance(observation, dict):
            return None
        lists = [k for k, v in observation.items() if isinstance(v, list) and len(v) >= 2 and all((isinstance(r, dict) for r in v))]
        if not lists:
            return None
        self.shapes[name] = None
        sample = {k: v[:3] if k in lists else v for k, v in observation.items()}
        prompt = SHAPE + '\n\nTOOL: ' + name + ' | parameters: ' + _dump(self.schemas.get(name) or {}) + '\n\nRESULT (first rows only):\n' + _dump(_clip(sample, 120))[:4000]
        got = self.ask_json(prompt, [LIGHT, HEAVY], 2500) or {}
        rows = got.get('rows') if got.get('rows') in lists else None
        if not rows:
            return None
        first = observation[rows][0]
        props = (self.schemas.get(name) or {}).get('properties') or {}

        def named(key: Any, where: dict[str, Any]) -> str | None:
            """Inner helper that returns the key when it is a string present in
            the given dict, and None otherwise. It lets the shape reader
            accept only field names that really occur in the observation
            being read."""
            return key if isinstance(key, str) and key in where else None
        shape = {'rows': rows, 'count': named(got.get('count'), observation), 'next': named(got.get('next'), observation), 'next_arg': named(got.get('next_arg'), props), 'price': named(got.get('price'), first), 'stock': named(got.get('stock'), first)}
        if shape['count'] and (isinstance(observation[shape['count']], bool) or not isinstance(observation[shape['count']], int)):
            shape['count'] = None
        self.shapes[name] = shape
        self.price_key = self.price_key or shape['price']
        self.stock_key = self.stock_key or shape['stock']
        self.trace.append({'kind': 'shape', 'tool': name, 'shape': shape})
        return shape

    def paging(self, name: str, observation: Any) -> tuple[int, int, str, Any] | None:
        """Reads paging details from a list observation using its learned
        shape. Returns a tuple of the total match count, the number of rows
        shown, the next-page argument name and its value. Returns None when
        the shape lacks a count, next marker or next argument, the rows are
        empty or not a list, the count is not an integer, or the next value
        is not text, an integer or null."""
        shape = self.read_shape(name, observation)
        if not shape or not shape['count'] or (not shape['next']) or (not shape['next_arg']) or (not isinstance(observation, dict)):
            return None
        rows, count, value = (observation.get(shape['rows']), observation.get(shape['count']), observation.get(shape['next']))
        if not isinstance(rows, list) or not rows or isinstance(count, bool) or (not isinstance(count, int)):
            return None
        if value is not None and (isinstance(value, bool) or not isinstance(value, (str, int))):
            return None
        return (count, len(rows), shape['next_arg'], value)

    def price_sorted(self, observation: Any) -> bool:
        """Reports whether the records in an observation come back in ascending
        price order. It needs at least three records, all with a known
        price, each priced no higher than the next; otherwise it returns
        False."""
        prices = [self.price_of(i) for i, _ in self.records_in(observation)]
        return len(prices) >= 3 and None not in prices and all((a <= b for a, b in zip(prices, prices[1:])))

    @_soft(None)
    def learn_engine(self, name: str, args: dict[str, Any], seen: Any) -> None:
        """Learns how the store search behaves from each reply of the value-
        search tool. On an error mentioning a maximum, it narrows the
        reachable result window using the paging argument that was sent. On
        success it infers the paging style, page size and a window cap from
        the schema maximum, then compares result counts of nested word sets
        to vote whether search matches all words or any word."""
        plan = self.value_template() if name == self.roles.get('search') else None
        if not plan or plan[0] != name or not isinstance(seen, dict):
            return
        field = plan[2]
        if _failed(seen) or seen.get('error'):
            said = _dump(seen).lower()
            if re.search('maxim|exceed|above', said):
                for key, value in args.items():
                    if key != field and isinstance(value, int) and not isinstance(value, bool) and value > 0:
                        top = (value - 1) * self.per_page if self.page_style == 'page' else value
                        if top > 0:
                            self.window = top if self.window is None else min(self.window, top)
            return
        shape = self.read_shape(name, seen)
        count = seen.get(shape['count']) if shape and shape.get('count') else None
        page = self.paging(name, seen)
        if page:
            count, shown, param, value = page
            given = args.get(param)
            start = given if isinstance(given, int) and not isinstance(given, bool) else None
            if value is not None and shown:
                self.per_page = max(self.per_page, shown)
                if isinstance(value, bool) or not isinstance(value, int):
                    self.page_style = self.page_style or 'token'
                elif value == (start or 0) + shown:
                    self.page_style = 'offset'
                elif value == (start or 1) + 1:
                    self.page_style = 'page'
            spec = ((self.schemas.get(name) or {}).get('properties') or {}).get(param)
            top = spec.get('maximum') if isinstance(spec, dict) else None
            if isinstance(top, int) and not isinstance(top, bool) and self.per_page and self.page_style in ('offset', 'page'):
                low = spec.get('minimum') if isinstance(spec.get('minimum'), int) else 1
                reach = top + self.per_page if self.page_style == 'offset' else (top - low + 1) * self.per_page
                self.window = reach if self.window is None else min(self.window, reach)
            if value is None and start is not None and self.page_style == 'offset' and 0 < start + shown < count:
                self.window = start + shown if self.window is None else min(self.window, start + shown)
        text = args.get(field)
        if not isinstance(text, str) or isinstance(count, bool) or not isinstance(count, int):
            return
        order = tuple(dict.fromkeys(re.findall('[a-z0-9]+', text.lower())))
        words = frozenset(order)
        if not words or words in self.word_counts:
            return
        for other, known in list(self.word_counts.items()):
            if other < words:
                low, high, head = known, count, set(order[:3])
            elif words < other:
                low, high, head = count, known, set(self.word_order.get(other, ())[:3])
            else:
                continue
            if low != high and (other if other < words else words) <= head:
                self.engine_votes[0 if high > low else 1] += 1
        self.word_counts[words] = count
        self.word_order[words] = order

    def note_hits(self, name: str, args: dict[str, Any], seen: Any) -> None:
        """After a call to the value-search tool, records what the query found.
        An empty result without an error triggers a cut of framing words
        from told values; a non-empty one adds the query's value words and
        found ids to a bounded hit log. Each model-code family in the query
        is marked as seen, and as having hits once any search with it
        returned ids. Returns early for other tools or failed observations."""
        plan = self.value_template() if name == self.roles.get('search') else None
        if not plan or plan[0] != name or not isinstance(seen, (dict, list)) or _failed(seen):
            return
        text = args.get(plan[2])
        ids = [ident for ident, _ in self.records_in(seen)]
        if isinstance(text, str) and text.strip() and not ids and isinstance(seen, dict) and not seen.get('error'):
            self.frame_cut(text)
        if isinstance(text, str) and text.strip() and ids:
            self.hit_log = (self.hit_log + [(_value_words(text), ids)])[-HIT_LOG:]
        if isinstance(text, str) and not (isinstance(seen, dict) and seen.get('error')):
            for family in {_code_family(w) for w in text.split()} - {''}:
                self.code_seen[family] = self.code_seen.get(family, False) or bool(ids)

    def code_free(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        """Cleans a search query before it is sent. For the search tool using
        the value template, it removes words whose model-code family is
        known to return nothing, along with words framed as codes. Returns
        the arguments unchanged when the template does not apply, the query
        is not a string, no codes are known, no dead word is present, or
        nothing would remain; otherwise traces the change and returns the
        cleaned query."""
        plan = self.value_template() if name == self.roles.get('search') else None
        if not plan or plan[0] != name or not isinstance(args.get(plan[2]), str) or not self.code_seen:
            return args
        text = args[plan[2]]
        dead = lambda w: self.code_seen.get(_code_family(w)) is False
        if not any((dead(w) for w in text.split())):
            return args
        kept = [w for w in text.split() if not dead(w) and not self.code_framed(w)]
        if not kept:
            return args
        self.trace.append({'kind': 'code_free', 'from': text[:80], 'to': ' '.join(kept)[:80]})
        return {**args, plan[2]: ' '.join(kept)}

    def code_framed(self, word: str) -> bool:
        """Checks whether a word is a value from a need or a shopper answer
        that sits next to a model code the store was found not to carry.
        Words that are part of any item name or shelf return False.
        Otherwise it returns True when some must or told value contains a
        code family already marked as unseen and also contains this word, so
        such words are kept out of searches."""
        mine = word.lower().strip(',.;:()')
        if not mine or mine in {w for item in self.items for w in _words(item.name + ' ' + (item.shelf or '')).split()}:
            return False
        values = [m.partition(':')[2] for item in self.items for m in item.musts + item.told]
        return any((mine in {w.lower().strip(',.;:()') for w in value.split()} for value in values if any((self.code_seen.get(_code_family(w)) is False for w in value.split()))))

    def unread_hits(self, number: int) -> list[str]:
        """Lists listings found by earlier searches that match an item's open
        needs but have not been opened. Returns nothing when the search ORs
        its words or the item number is out of range. Need values, or their
        pointed values, minus the item's own name and shelf words, are
        matched against the hit log newest first, keeping buyable unopened
        ids of that item; for cheapest picks they are sorted by price."""
        if self.engine_or() is True or not 1 <= number <= len(self.items):
            return []
        item = self.items[number - 1]
        own = _value_words(item.name) | _value_words(item.shelf or '')
        wants = []
        for n, need in self.needs_now():
            pointed = self.ref_need(need) if n == number else ''
            if n == number and pointed != '':
                words = _value_words((pointed or need).partition(':')[2]) - own
                if words:
                    wants.append(words)
        mine = set(self.item_ids(number)) if wants else set()
        out: list[str] = []
        for words, ids in reversed(self.hit_log):
            if mine and any((words & want for want in wants)):
                out += [i for i in ids if i in mine and i not in self.full and i not in out and self.buyable(i) and not self.sold_out(i)]
        if out and self.brief.get('pick') == 'cheapest':
            out.sort(key=lambda i: self.price_of(i) if self.price_of(i) is not None else float('inf'))
        return out

    def read_unread(self) -> str:
        """Last-chance read before the run ends: for items with no candidate
        yet, it opens the top rows that searches for required values showed
        but nobody opened. Returns an empty string when this hold is used
        up, there is no category key, every item already has candidates,
        some lacking item has no such rows, or steps are too few. If every
        lacking item then has a fitting listing, returns a note naming up to
        three per item and telling the model to cart the best and check out."""
        if self.unread_holds >= UNREAD_HOLDS or not self.category_key():
            return ''
        lacking = [n for n in range(1, len(self.items) + 1) if not self.candidates(n)]
        picks = {n: self.unread_hits(n)[:UNREAD_READS] for n in lacking}
        wanted = [i for ids in picks.values() for i in ids]
        if not lacking or not all(picks.values()) or self.left() <= self.tail() + len(wanted) // max(1, self.compare_room()) + 3:
            return ''
        self.unread_holds += 1
        before = len(self.full)
        self.fill_facts(wanted, self.tail() + 2)
        found = {n: self.candidates(n) for n in lacking}
        self.trace.append({'kind': 'unread_read', 'rows': wanted, 'opened': len(self.full) - before, 'found': {str(n): ids[:3] for n, ids in found.items()}})
        if not all(found.values()):
            return ''
        listed = '; '.join((f'item {n} ({self.items[n - 1].name}): ' + ', '.join(ids[:3]) for n, ids in found.items()))
        return f"[Cairn] Before ending, Cairn read {len(self.full) - before} listing(s) that your searches for the required values had shown but nobody had opened. These meet every requirement in force on their own attributes: {listed}. Put the best of each in the cart at the requested quantity (respect the pick rule) and check out; end without a purchase only if each of them clearly breaks a requirement (say which)."

    def unread_line(self) -> str:
        """Produces a prompt line listing rows that searches for required
        values turned up but that were never opened. It returns an empty
        string once something is bought or too few steps remain beyond the
        closing tail. Items already in the cart are skipped, and each other
        item shows a capped number of unread hits; with no hits at all the
        result is empty."""
        if self.buys or self.left() <= self.tail() + 2:
            return ''
        held = {self.item_of(i) for i in self.cart_ids()}
        parts = []
        for n in range(1, len(self.items) + 1):
            ids = self.unread_hits(n)[:UNREAD_SHOWN] if n not in held else []
            if ids:
                parts.append(f'item {n} ({self.items[n - 1].name}): ' + ', '.join(ids))
        return '[rows your searches for the required values showed, not read yet: read these before searching again] ' + ' | '.join(parts) if parts else ''

    def query_words(self, text: Any) -> frozenset[str]:
        """Splits any text into a frozenset of lowercase alphanumeric words.
        Empty or missing input gives an empty set. Used to compare search
        queries and row texts word by word without caring about order,
        punctuation or case."""
        return frozenset(re.findall('[a-z0-9]+', str(text or '').lower()))

    def engine_or(self) -> bool | None:
        """Reports what the search engine appears to do with several words,
        based on two vote counters. Returns True when more votes say extra
        words brought more matches, meaning any word may match, False when
        more votes say the opposite, and None on a tie or no evidence."""
        more, fewer = self.engine_votes
        return True if more > fewer else False if fewer > more else None

    def flooded(self, count: Any) -> bool:
        """Says whether a search's match count is too large to read through.
        True when it exceeds the known search window, or when the search ORs
        its words and the count is above the page size times the automatic
        page limit. Counts that are not integers give False."""
        if isinstance(count, bool) or not isinstance(count, int):
            return False
        return (self.window is not None and count > self.window) or (self.engine_or() is True and self.per_page > 0 and count > self.per_page * AUTO_PAGES)

    def walk_room(self) -> int:
        """Works out how many extra pages the agent may still walk through.
        Spare steps are what is left after the closing tail, a kept reserve
        for value searches and the free message budget, divided by a fixed
        share. The result is capped at a third of the step limit minus pages
        already read, and never goes below zero."""
        spare = (self.left() - self.tail() - VALUE_KEEP - self.msgs_free()) // WALK_SHARE
        return max(0, min(spare, self.max_steps // 3 - self.pages_read))

    def walk_on(self, tool: str, args: dict[str, Any], seen: Any, room: int) -> list[Any]:
        """Follows next-page links of a list call within a step budget and
        returns the observations of the pages walked. Each next call is
        shaped against the schema, stopping on shape faults, a repeated
        call, a finished episode, time pressure or a failed call. Pages
        already in the read cache are reused without spending a step; new
        ones are absorbed and counted."""
        out: list[Any] = []
        page = self.paging(tool, seen)
        spent = 0
        walked = {self.call_mark(tool, args)}
        while page and page[3] is not None and spent < room and not self.finished and not self.rushed():
            faults: list[str] = []
            call = _shape({**args, page[2]: page[3]}, self.schemas.get(tool), 'args', faults)
            if faults or self.call_mark(tool, call) in walked:
                break
            walked.add(self.call_mark(tool, call))
            seen = self.read_calls.get(self.call_mark(tool, call))
            if seen is None:
                reply = self.act(tool, call)
                if reply is None:
                    break
                seen = reply.get('observation')
                self.observe(tool, seen)
                self.pages_read += 1
                spent += 1
            out.append(seen)
            page = self.paging(tool, seen)
        return out

    def sweep_words(self, number: int, query: str='') -> list[str]:
        """Returns candidate search words for an item, ranked best first, or an
        empty list for a bad item number. Words come from the item's need
        values, skipping short words, filler words and roots of the item
        name or a shelf the store really shows. They are sorted so words the
        shopper just told and words not yet searched come first, then by how
        few stored rows contain them, then longer words first. Words tied to
        model codes the store lacks are removed."""
        if not 0 < number <= len(self.items):
            return []
        item = self.items[number - 1]
        cat_key = self.category_key()
        shown = {_words(str(r.get(cat_key) or '')) for r in self.rows.values()} if cat_key else set()
        shelf = item.shelf if item.shelf and _words(item.shelf) in shown | {_words(x) for x in self.labels()} else ''
        own = _roots(item.name + ' ' + shelf)
        said = self.query_words(query)
        told: set[str] = set()
        out: list[str] = []
        for value, fresh in self.value_words(number):
            for word in re.findall('[a-z0-9]+', value.lower()):
                if len(word) < 3 or word in ('and', 'for', 'the', 'with') or _roots(word) & own:
                    continue
                if fresh:
                    told.add(word)
                if word not in out:
                    out.append(word)
        texts = [self.query_words(_dump(row)) for row in self.rows.values()]
        share = {w: sum((1 for t in texts if w in t)) for w in out}
        out.sort(key=lambda w: (w not in told, w not in said, share[w], -len(w)))
        out = [w for w in out if self.code_seen.get(_code_family(w)) is not False and not self.code_framed(w)]
        return out

    @_soft('')
    def narrow_best(self, number: int) -> str:
        """Picks the narrowest single search word for an item. Among the item's
        sweep words whose one-word search has a known positive match count,
        returns the word with the fewest matches, or an empty string when no
        such count is known yet."""
        known = sorted(((n, w) for w in self.sweep_words(number) for n in [self.word_counts.get(frozenset([w]))] if isinstance(n, int) and not isinstance(n, bool) and n > 0))
        return known[0][1] if known else ''

    def query_item(self, query: str, observation: Any) -> int:
        """Works out which item a search query was meant for. A single-item
        task always gives 1. Query word roots are matched against each
        item's name, store label and requested value words, and a single hit
        is returned at once. Otherwise the category labels of the returned
        rows are mapped to their owning items, limited to the hit items if
        any, and the most common owner wins; it falls back to the first hit,
        or 0 when nothing matches."""
        if len(self.items) == 1:
            return 1
        words = _roots(query)
        hits = [n for n, item in enumerate(self.items, 1) if words & (_roots(item.name + ' ' + (item.shelf or '')) | {r for v, _ in self.value_words(n) for r in _roots(v)})]
        if len(hits) == 1:
            return hits[0]
        cat_key = self.category_key()
        owners = [self.owner_of(str(r.get(cat_key) or '')) for _, r in self.records_in(observation)] if cat_key else []
        owners = [o for o in owners if o and (not hits or o in hits)]
        return max(set(owners), key=owners.count) if owners else hits[0] if hits else 0

    def sweep_lines(self, number: int, ids: list[str]) -> tuple[str, list[str]]:
        """Summarises a batch of row ids for one item. It keeps rows whose
        category belongs to that item, then those buyable and within budget,
        sorted by price under a cheapest pick rule. Returns a text line with
        both counts, up to 16 entries with a short title and price, and how
        many rows were of other kinds, together with the list of good ids."""
        cat_key = self.category_key()
        title = self.title_key()
        mine = [i for i in ids if not cat_key or self.owner_of(str((self.rows.get(i) or {}).get(cat_key) or '')) == number]
        cap = self.budget if isinstance(self.budget, (int, float)) and not isinstance(self.budget, bool) else None
        good = [i for i in mine if self.buyable(i) and (cap is None or (self.price_of(i) or 0) <= cap)]
        if self.brief.get('pick') == 'cheapest':
            good.sort(key=lambda i: self.price_of(i) if self.price_of(i) is not None else float('inf'))
        shown = [i + (' ' + str((self.rows.get(i) or {}).get(title) or '')[:80] if title else '') + (f' ({self.price_of(i):g})' if self.price_of(i) is not None else '') for i in good[:16]]
        text = f'{len(mine)} of these rows are of this item\'s kind, {len(good)} buyable inside the budget' + (': ' + '; '.join(shown) if shown else '') + (f'; {len(ids) - len(mine)} rows of other kinds' if len(ids) > len(mine) else '')
        return (text, good)

    @_soft('')
    def narrow_sweep(self, number: int, room: int, query: str='', opens: int=SWEEP_OPENS) -> str:
        """Searches single required words for an item, one step each, to find
        the narrowest one. Returns empty when there is no search template,
        room is under two, the store needs every word, or this word set was
        already swept. If the word rule is unknown it also tries two words
        together and, when fewer rows come back, tells the model to stop
        single-word searches. Otherwise it reads the narrowest word, walks
        extra pages for ranked picks, opens a few unread fits for cheapest
        picks, and returns counts and rows."""
        plan = self.value_template()
        if not plan or room < 2 or self.finished or self.engine_or() is False or not 0 < number <= len(self.items):
            return ''
        tool, base, field = plan
        words = self.sweep_words(number, query)
        mark = (number, ' '.join(sorted(words)))
        if not words or mark in self.swept:
            return ''
        self.swept.add(mark)
        spent = 0
        enough = self.window or self.per_page * AUTO_PAGES
        for word in words:
            if frozenset([word]) in self.word_counts:
                continue
            known = [n for w in words for n in [self.word_counts.get(frozenset([w]))] if isinstance(n, int) and not isinstance(n, bool) and n > 0]
            if known and min(known) <= enough:
                break
            if spent >= SWEEP_PROBES or spent >= room - 1 or self.finished or self.engine_or() is False:
                break
            faults: list[str] = []
            args = _shape({**base, field: word}, self.schemas.get(tool), 'args', faults)
            if faults:
                break
            reply = self.act(tool, args)
            spent += 1
            if reply is None:
                break
            self.observe(tool, reply.get('observation'))
            joint = ' '.join(words[:2])
            if self.engine_or() is None and len(words) >= 2 and spent < room - 1 and frozenset(words[:2]) not in self.word_counts and not self.finished:
                faults = []
                args = _shape({**base, field: joint}, self.schemas.get(tool), 'args', faults)
                reply = None if faults else self.act(tool, args)
                spent += 1 if reply is not None else 0
                if reply is not None:
                    seen = reply.get('observation')
                    self.observe(tool, seen)
                    if self.engine_or() is False:
                        lines, _ = self.sweep_lines(number, [i for i, _ in self.records_in(seen)])
                        self.trace.append({'kind': 'sweep_and', 'item': number, 'joint': joint, 'rows': len(self.records_in(seen))})
                        return f"\n[Cairn searched {word!r} alone and {joint!r}: more words gave fewer rows, so this store needs every word of a search; add a fitting value word to narrow a search, never search single words] {joint!r}: " + lines
        counts = {w: self.word_counts[frozenset([w])] for w in words if frozenset([w]) in self.word_counts}
        best = self.narrow_best(number)
        said = self.word_counts.get(self.query_words(query)) if query else None
        self.trace.append({'kind': 'sweep', 'item': number, 'counts': counts, 'seen': [best, query[:60], said, self.engine_or(), self.window, spent]})
        if not best or self.engine_or() is False or (isinstance(said, int) and counts[best] >= said and self.query_words(query) != frozenset([best])):
            return ''
        faults = []
        args = _shape({**base, field: best}, self.schemas.get(tool), 'args', faults)
        seen = self.read_calls.get(self.call_mark(tool, args))
        if seen is None and not faults and spent < room and not self.finished:
            reply = self.act(tool, args)
            spent += 1
            seen = reply.get('observation') if reply else None
            if seen is not None:
                self.observe(tool, seen)
        if seen is None:
            return ''
        pick = self.brief.get('pick')
        pages = self.walk_on(tool, args, seen, min(room - spent, self.walk_room() if pick in ('cheapest', 'most', 'least') else 1))
        found = list(dict.fromkeys((i for obs in [seen] + pages for i, _ in self.records_in(obs))))
        last = self.paging(tool, pages[-1] if pages else seen)
        lines, good = self.sweep_lines(number, found)
        opened = self.fill_facts([i for i in good if i not in self.full][:opens], self.tail() + VALUE_KEEP) if pick == 'cheapest' and opens > 0 else []
        self.trace.append({'kind': 'sweep_read', 'item': number, 'read': [best, len(pages), len(found), len(opened)]})
        counted = ', '.join((f'{w!r} {n}' for w, n in counts.items()))
        more = f'; {last[2]}={_dump(last[3])} reads on' if last and last[3] is not None else ' (the store pages no further)' if counts[best] > len(found) else ''
        text = f"\n[Cairn searched single required words, one step each ({counted} matches), and read {best!r}, the narrowest, one step a page: {len(found)} rows{more}] " + lines
        if opened:
            text += '\nread in full: ' + ' | '.join(opened)[:2400]
        return text

    @_soft('')
    def flood_sweep(self, name: str, args: dict[str, Any], observation: Any) -> str:
        """When a first-page value search reports more matches than can be
        read, works out which item the query was for and runs a narrow sweep
        of probe searches for it. Returns the sweep text, or an empty string
        when the plan does not match, the search is known not to OR words,
        the episode is over, the call already asked for a later page, or no
        item is found. The sweep room is capped by remaining steps minus
        reserves."""
        plan = self.value_template()
        if not plan or plan[0] != name or self.engine_or() is False or self.finished:
            return ''
        page = self.paging(name, observation)
        if not page or not self.flooded(page[0]):
            return ''
        given = args.get(page[2])
        if (isinstance(given, int) and not isinstance(given, bool) and given > 1) or (isinstance(given, str) and given.strip()):
            return ''
        query = str(args.get(plan[2]) or '')
        number = self.query_item(query, observation)
        room = min(SWEEP_PROBES + 1 + -(-(self.window or 0) // max(1, self.per_page)), self.left() - self.tail() - VALUE_KEEP - self.msgs_free())
        return self.narrow_sweep(number, room, query) if number else ''

    def engine_text(self) -> str:
        """Writes the search guidance line for the model prompt. When the
        engine seems to match any of the words, the text says so, notes the
        row window per search if known, and advises searching one rare
        required word and paging it to the end without adding the product
        name. Otherwise it only states the window limit, or returns an empty
        string when that is unknown."""
        reach = f'a search reaches only its first {self.window} rows ({self.per_page} a page)' if self.window and self.per_page else ''
        if self.engine_or() is True:
            return 'search: the store returns listings holding ANY of the words (more words gave more matches)' + (f' and {reach}' if reach else '') + ': search ONE word, the rarest word a fitting listing must carry (a required or revealed value, a shop or brand), and page it to its end; never add the product name or a second word'
        if self.engine_or() is False:  # (K3)
            return 'search: the store returns only listings holding ALL of the words (more words gave fewer matches)' + (f' and {reach}' if reach else '') + ': add one required value word to narrow a long result; when a search matches nothing, drop its least needed word'
        return f'search: {reach}' if reach else ''

    def hunting(self, name: str, args: dict[str, Any], observation: Any) -> bool:
        """Decides whether a search reply should be paged through to hunt for
        an item. It requires paging info, an interview already held, a known
        result window, the value-search tool, and that search is not known
        to match any word. True only when results span several pages but fit
        inside the window and the query maps to an item that has records yet
        no candidates; a hunt is traced."""
        page = self.paging(name, observation)
        template = self.value_template()
        if not page or not self.asked or self.window is None or not template or template[0] != name or self.engine_or() is True:
            return False
        count, shown = page[0], page[1]
        if not shown or count <= shown or count > self.window:
            return False
        number = self.query_item(str(args.get(template[2]) or ''), observation)
        hunt = bool(number) and self.records_of_item(number) > 0 and not self.candidates(number)
        if hunt:
            self.trace.append({'kind': 'hunt_pages', 'item': number, 'count': count, 'query': str(args.get(template[2]))[:60]})
        return hunt

    def more_pages(self, name: str, args: dict[str, Any], observation: Any) -> str:
        """Decides whether to read further pages of a search and reads them. A
        flood sweep is tried first; paging then applies only to cheapest,
        most or least picks or while hunting, on a first page with more
        matches than shown, and not when a cheapest pick already has price-
        sorted results. It reads up to two pages, or the whole window when
        complete or narrow, within page and step limits, else returns a hint
        to narrow the search or page on. Read pages are absorbed, cached and
        returned as text."""
        self.paged_obs = []
        swept = self.flood_sweep(name, args, observation)
        if swept:
            return swept
        pick = self.brief.get('pick')
        plan = self.paging(name, observation) if pick in ('cheapest', 'most', 'least') or self.hunting(name, args, observation) else None
        if not plan:
            return ''
        count, shown, param, value = plan
        given = args.get(param)
        later = given not in (None, 0, 1) if isinstance(given, int) and (not isinstance(given, bool)) else bool(str(given or '').strip())
        if value is None or later or count <= shown:
            return ''
        if pick == 'cheapest' and self.price_sorted(observation):
            return ''
        pages = -(-(count - shown) // shown)
        template = self.value_template()
        words = self.query_words(args.get(template[2])) if template and template[0] == name else frozenset()
        best = self.narrow_best(self.query_item(' '.join(words), observation)) if words else ''
        complete = self.window is not None and count <= self.window
        narrow = self.engine_or() is True and bool(best) and words == frozenset([best])
        if complete or narrow or (self.engine_or() is True and self.flooded(count)):
            reach = count if self.window is None else min(count, self.window)
            pages = -(-(reach - shown) // shown) if reach > shown and (complete or narrow) else 0
            room = self.walk_room()
            pages = pages if pages <= room else min(2, room) if complete else 0
            if pages <= 0:
                return f"\n[Cairn] This search matched {count} listings and showed {shown}, in no price order" + (f'; a search here reaches only its first {self.window} rows' if self.window else '') + ('; its words are ORed, so each added word adds listings: search one rare word a fitting listing must carry and page it to its end.' if self.engine_or() is True else '.')
        elif pages > 2 and self.pages_read + 2 <= AUTO_PAGES and (self.left() - self.tail() - 2 >= 12):
            pages = 2
        if not (complete or narrow) and (pages > 2 or self.pages_read + pages > AUTO_PAGES or self.left() - self.tail() - pages < 12):
            return f"\n[Cairn] This search matched {count} listings and showed {shown}, in no price order. The pick counts every fitting listing: search with narrower words (the requirement's value) or page on with {param}={_dump(value)}."
        texts = []
        for _ in range(pages):
            faults: list[str] = []
            call = _shape({**args, param: value}, self.schemas.get(name), 'args', faults)
            if faults:
                break
            reply = self.act(name, call)
            if reply is None or self.finished:
                break
            self.pages_read += 1
            seen = reply.get('observation')
            self.observe(name, seen)
            self.paged_obs.append(seen)
            shown_text = self.show(seen)
            self.read_cache[name + _dump(call)] = (self.version, self.step, shown_text)
            texts.append(f'{param}={_dump(value)}: {shown_text}')
            after = self.paging(name, seen)
            value = after[3] if after else None
            if value is None:
                break
        self.trace.append({'kind': 'pages', 'tool': name, 'read': len(texts)})
        rest = f"\n[Cairn] {count} listings matched and Cairn has read {shown * (len(texts) + 1)} rows of them; narrow the search with the requirement's value or page on to see the rest." if value is not None and texts else ''
        return '\n[Cairn read the next pages of this search itself, one step a page]\n' + '\n'.join(texts) + rest if texts else ''

    def cap_ignored(self, name: str, args: dict[str, Any], observation: Any) -> str:
        """Detects a search that was sent a price ceiling the store did not
        apply. A cap is a numeric argument whose name or description
        suggests a maximum price, or the only known cap key. When the result
        holds listings priced above the lowest cap, it returns a note giving
        how many rows cost more and, if the tool has enum mode arguments, a
        hint to list the category in another mode with the same cap.
        Otherwise it returns an empty string."""
        props = (self.schemas.get(name) or {}).get('properties') or {}

        def priced(key: str) -> bool:
            """Tells whether a tool parameter concerns money. It returns True
            when the parameter name or its schema description mentions
            price, cost, amount, budget, spending or money, which lets the
            enclosing cap check single out price-like arguments."""
            spec = props.get(key) if isinstance(props.get(key), dict) else {}
            return bool(re.search('price|cost|amount|budget|spend|money', key + ' ' + str(spec.get('description') or ''), re.I))
        limits = self.cap_keys(name)
        caps = [k for k, v in args.items() if k in props and isinstance(v, (int, float)) and (not isinstance(v, bool)) and (re.search('max|most|under|below|limit|cap|upto|up_to', k, re.I) and priced(k) or k in limits[:1] and len(limits) == 1)]
        if not caps or not self.price_key:
            return ''
        caps.sort(key=lambda k: args[k])
        cap = args[caps[0]]
        over = [i for i, _ in self.records_in(observation) if (self.price_of(i) or 0) > cap]
        if not over:
            return ''
        modes = {k: v for k, v in args.items() if isinstance(v, str) and isinstance((props.get(k) or {}).get('enum'), list)}
        others = {k: [o for o in props[k]['enum'] if o != v] for k, v in modes.items()}
        hint = '; list the category with ' + ', '.join((f'{k}={_dump(o[0])}' for k, o in others.items() if o)) + f' and the same {caps[0]} to see only cheaper listings' if any(others.values()) else ''
        return f'\n[Cairn] This search did not apply {caps[0]}={cap:g}: {len(over)} of its rows cost more{hint}.'

    def cap_reading(self, name: str, args: dict[str, Any], observation: Any) -> str:
        """Builds a one-time hint that a numeric argument the model passed is a
        price ceiling, not a row count. Returns empty unless a price key is
        known; each numeric argument confirmed as a cap for this tool and
        not yet explained is traced and adds a note that returned rows cost
        at most that value and that the argument should be left out unless
        filtering by price."""
        if not self.price_key:
            return ''
        held = {key for (key, _), ok in self.cap_modes(name).items() if ok}
        out = ''
        for key, value in args.items():
            if key not in held or (name, key) in self.cap_said or isinstance(value, bool) or not isinstance(value, (int, float)):
                continue
            self.cap_said.add((name, key))
            self.trace.append({'kind': 'cap_reading', 'key': key, 'value': value})
            out += f'\n[Cairn] {key} is a price ceiling in this store: each row it returned costs at most {value:g}. It does not set how many rows come back; leave it out unless you want only listings priced at or below a figure (for the cheapest pick: the price of your current best fit).'
        return out

    def cheapest_here(self, observations: list[Any]) -> str:
        """For cheapest-pick tasks, adds a note listing the buyable rows seen
        in the given results with their prices, lowest first, up to six. It
        returns an empty string when the task is not a cheapest pick, no
        price field is known, or fewer than two priced buyable rows were
        found."""
        if self.brief.get('pick') != 'cheapest' or not self.price_key:
            return ''
        found = {i for seen in observations for i, _ in self.records_in(seen)}
        rows = [(self.price_of(i), i) for i in found if self.buyable(i) and self.price_of(i) is not None]
        if len(rows) < 2:
            return ''
        return '\n[Cairn] buyable rows here, cheapest first: ' + ', '.join((f'{i} ({p:g})' for p, i in sorted(rows)[:6]))

    def wider_hold(self) -> str:
        """Returns a one-time instruction to keep searching before checkout
        when the pick rule is the cheapest, or an empty string otherwise. It
        fires only if at least 14 steps plus two per item remain. The
        message lists cart lines with prices and asks for more searches
        under other product names, reading cheaper buyable rows and swapping
        in any cheaper fit."""
        if self.wider_held or self.brief.get('pick') != 'cheapest' or self.left() < 14 + 2 * len(self.items):
            return ''
        self.wider_held = True
        lines = [f'{i} at {self.price_of(i):g}' for i in self.cart_ids() if self.price_of(i) is not None]
        return f"Not run yet (no step used). {self.left()} steps are left and the pick is the cheapest. Searches may read only part of a listing, so a requirement's value finds only some of the fitting listings, and rows come in no price order. Before checking out, run a few more searches for each item under other names for the product (its plain one-word name, synonyms, words from fitting titles you have seen) and look only at buyable rows priced below the cart's line" + (f" ({'; '.join(lines)})" if lines else '') + '; read the attributes of the cheapest such rows, swap in any that fits, then check out.'

    def note_facts(self, tool: str, shown: bool) -> None:
        """Keeps track of whether a tool's pages show listing facts. A page
        with facts marks the tool as a fact source for good. A bare page
        adds to a counter, and after two bare pages the tool is marked as
        not giving facts, unless it was already confirmed as a fact source."""
        if shown:
            self.facts_from[tool] = True
        elif self.facts_from.get(tool) is not True:
            self.bare_pages[tool] = self.bare_pages.get(tool, 0) + 1
            if self.bare_pages[tool] >= 2:
                self.facts_from[tool] = False

    def lists_things(self, tool: str) -> bool:
        """Decides whether a tool lists products. It returns True when the
        tool's single target argument looks like a shelf or category
        argument or a search query argument, or when a list layout has
        already been learned for the tool."""
        target = self.single_target(tool) or ''
        return bool(re.search(SHELF_ARG, _snake(target), re.I) or re.search(QUERY_WORDS, _snake(target), re.I)) or tool in self.shapes

    def fill_facts(self, ids: list[str], keep: int) -> list[str]:
        """Opens listings that have not been read in full and returns their
        detail texts, each clipped and tagged with its id. When the compare
        tool is known to give facts, it first reads the wanted listings in
        batches sized to the compare room, backing off on schema faults or
        empty answers. It then opens the rest one by one with the detail
        tool, stopping when steps drop to the kept reserve, the run is
        rushed or finished, or the tool proves factless."""
        tool = self.facts_tool()
        target = self.single_target(tool)
        if (not tool or not target) and self.compare_facts() is not True:
            return []
        texts = []
        wanted = [i for i in ids if i in self.rows and i not in self.full and (not self.sold_out(i))]
        side = self.roles.get('compare')
        many = self.compare_target()
        unread: list[str] = []
        while side and many and self.compare_facts() is True and len(wanted) >= 2 and self.left() > keep and not self.finished and not self.rushed():
            room = self.compare_room()
            batch, wanted = (wanted[:room], wanted[room:])
            faults_side: list[str] = []
            args_side = _shape({many: batch}, self.schemas.get(side), 'args', faults_side)
            if faults_side:
                wanted = batch + wanted
                break
            reply = self.act(side, args_side)
            if reply is None:
                wanted = batch + wanted
                break
            seen = reply.get('observation')
            self.observe(side, seen)
            self.note_view(side, seen)
            rows = self.records_in(seen)
            for ident, record in rows:
                texts.append(f'{ident}: ' + self.show(record)[:1500])
            if rows:
                self.compare_ok = max(self.compare_ok, len(rows))
                unread += [i for i in batch if i not in self.full]
                continue
            self.compare_bad = min(self.compare_bad or 999, len(batch))
            wanted = batch + wanted
            if self.compare_room() >= len(batch):
                break
        if not tool or not target:
            return texts
        for ident in unread + wanted:
            if self.left() <= keep or self.finished or self.facts_from.get(tool) is False or self.rushed():
                break
            if (tool, ident) in self.factless:
                continue
            faults: list[str] = []
            args = _shape({target: ident}, self.schemas.get(tool), 'args', faults)
            if faults:
                break
            reply = self.act(tool, args)
            if reply is None:
                break
            seen = reply.get('observation')
            self.observe(tool, seen)
            self.note_view(tool, seen)
            if isinstance(seen, dict) and self.ident(seen):
                self.note_facts(tool, bool(_fact_block(seen)))
            texts.append(f'{ident}: ' + self.show(seen)[:1500])
        if texts:
            self.trace.append({'kind': 'fill_facts', 'n': len(texts)})
        return texts

    def show_links(self, ids: list[str], keep: int) -> None:
        """For listings whose fit marks point to a related code, runs the value
        search on that code so the linked listings load. It needs a value-
        search plan and two items or two ids, and skips codes already tried
        or owned by a known listing. It stops when steps fall to the
        reserve, the episode ends, time is short, shaping fails or a call
        returns nothing; after each search it reads facts of listings
        carrying that code."""
        plan = self.value_template()
        if not plan or (len(self.items) < 2 and len(ids) < 2):
            return
        tool, base, field = plan
        for ident in ids:
            marks = self.fit_index()['marks']
            code = (marks.get(ident) or {}).get('more')
            if not code or code in self.link_tried or any((mark.get('own') == code for mark in marks.values())):
                continue
            if self.left() <= keep or self.finished or self.rushed():
                return
            self.link_tried.add(code)
            faults: list[str] = []
            args = _shape({**base, field: code}, self.schemas.get(tool), 'args', faults)
            if faults:
                return
            reply = self.act(tool, args)
            if reply is None:
                return
            self.observe(tool, reply.get('observation'))
            self.trace.append({'kind': 'show_link', 'line': ident, 'code': code})
            marks = self.fit_index()['marks']
            self.fill_facts([i for i, mark in marks.items() if mark.get('own') == code], max(keep, self.tail() + 6))

    def cap_template(self) -> tuple[str, dict[str, Any], str, str] | None:
        """Finds a tool for browsing a shelf under a price cap: one text shelf
        argument and exactly one cap argument. Every enum argument with two
        or more options must get a value, taken from a learned working mode,
        a past shelf-only search, a sole list-like option, or the only
        option never used with a query, while options learned to fail are
        avoided. Returns the tool, base arguments, shelf field and cap
        field, or None when an enum stays unresolved."""
        for tool, schema in self.schemas.items():
            props = (schema or {}).get('properties') or {}
            caps = self.cap_keys(tool) or self.unnamed_cap(tool)
            shelves = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and 'enum' not in v and re.search(SHELF_ARG, _snake(k), re.I)]
            if len(caps) != 1 or len(shelves) != 1:
                continue
            learned = [(dict(mode), held) for (key, mode), held in self.cap_modes(tool).items() if key == caps[0]]
            options_args = [k for k, v in props.items() if isinstance(v, dict) and isinstance(v.get('enum'), list) and len(v['enum']) >= 2]
            single = len(options_args) == 1 and options_args[0] in ((schema or {}).get('required') or [])
            base: dict[str, Any] = {}
            for key, spec in props.items():
                options = spec.get('enum') if isinstance(spec, dict) else None
                if not isinstance(options, list) or len(options) < 2:
                    continue
                pick = next((mode[key] for mode, held in learned if held and key in mode), None)
                if pick is None:
                    pick = next((a[key] for a in reversed(self.searched) if shelves[0] in a and key in a and not any(k != shelves[0] and not (isinstance(props.get(k), dict) and 'enum' in props[k]) and isinstance(v, str) and v.strip() and re.search(QUERY_WORDS, _snake(k), re.I) for k, v in a.items())), None)
                    named = [o for o in options if isinstance(o, str) and re.search(LIST_MODE, o, re.I)]
                    worded = {a[key] for a in self.searched if key in a and any(isinstance(v, str) and v.strip() and re.search(QUERY_WORDS, _snake(k), re.I) for k, v in a.items())}
                    unworded = [o for o in options if o not in worded]
                    pick = pick if pick is not None else named[0] if len(named) == 1 else unworded[0] if single and worded and len(unworded) == 1 else None
                spoiled = {mode[key] for mode, held in learned if not held and key in mode} if single else set()
                if spoiled and (pick is None or pick in spoiled):
                    rest = [o for o in options if o not in spoiled]
                    pick = rest[0] if len(rest) == 1 else None
                if pick is None:
                    return None
                base[key] = pick
            return (tool, base, shelves[0], caps[0])
        return None

    def unnamed_cap(self, tool: str) -> list[str]:
        """Looks for a lone numeric argument on the search tool that could be
        an unnamed price cap. It collects integer or number properties whose
        names do not match the excluded cap patterns or the lower-bound
        patterns. Returns that list only when it holds exactly one argument
        and the tool is the search tool; otherwise returns an empty list."""
        props = (self.schemas.get(tool) or {}).get('properties') or {}
        numbers = [k for k, v in props.items() if isinstance(v, dict) and {'integer', 'number'} & set(_kinds(v)) and not re.search(CAP_NOT, k, re.I) and not re.search(CAP_LOW, _snake(k), re.I)]
        return numbers if len(numbers) == 1 and tool == self.roles.get('search') else []

    def cap_keys(self, tool: str) -> list[str]:
        """Lists the numeric parameters of a tool that may act as a price cap,
        leaving out names that match the not-a-cap or lower-bound patterns.
        It returns the first non-empty group in priority order: keys already
        confirmed as caps, keys both cap-named and price-named, price-named
        keys, then cap-named keys, or an empty list."""
        props = (self.schemas.get(tool) or {}).get('properties') or {}
        numbers = [k for k, v in props.items() if isinstance(v, dict) and {'integer', 'number'} & set(_kinds(v)) and not re.search(CAP_NOT, k, re.I) and not re.search(CAP_LOW, _snake(k), re.I)]
        held = {key for (key, _), ok in self.cap_modes(tool).items() if ok}
        named = [k for k in numbers if re.search(CAP_ARG, _snake(k), re.I)]
        priced = [k for k in numbers if re.search(CAP_PRICED, _snake(k), re.I)]
        for group in ([k for k in numbers if k in held], [k for k in named if k in priced], priced, named):
            if group:
                return group
        return []

    def cap_modes(self, tool: str) -> dict[tuple[str, tuple[tuple[str, Any], ...]], bool]:
        """Learns from past reads whether each numeric argument of a tool works
        as a price cap, separately for each combination of enum argument
        settings. Known prices are pooled per category label. For each
        earlier call whose rows all have prices, an argument is marked not a
        cap when any shown price exceeds its value, and marked a cap when
        the chance of every row falling under it by luck is below a set
        threshold. Returns a map from argument and mode to that verdict."""
        props = (self.schemas.get(tool) or {}).get('properties') or {}
        cat_key = self.category_key()
        out: dict[tuple[str, tuple[tuple[str, Any], ...]], bool] = {}
        prices: dict[str, list[float]] = {}
        for ident, row in self.rows.items():
            price = self.price_of(ident)
            if price is not None:
                prices.setdefault(str(row.get(cat_key) or '').strip().lower() if cat_key else '', []).append(price)
        for mark, (name, args) in self.read_args.items():
            if name != tool:
                continue
            rows = [i for i, _ in self.records_in(self.read_calls.get(mark))]
            shown = [self.price_of(i) for i in rows]
            if not rows or None in shown:
                continue
            mode = tuple(sorted(((k, v) for k, v in args.items() if isinstance(props.get(k), dict) and isinstance(props[k].get('enum'), list) and isinstance(v, (str, int, float)))))
            labels = {str((self.rows.get(i) or {}).get(cat_key) or '').strip().lower() for i in rows} if cat_key else set()
            for key, value in args.items():
                if key not in props or isinstance(value, bool) or not isinstance(value, (int, float)):
                    continue
                pool = [p for label in labels for p in prices.get(label, [])]
                if max(shown) > value:
                    out[(key, mode)] = False
                elif out.get((key, mode)) is not False and pool and (sum((p <= value for p in pool)) / len(pool)) ** len(rows) < CAP_CHANCE:
                    out[(key, mode)] = True
        return out

    def list_below(self, cart: list[str]) -> None:
        """Hunts cheaper alternatives for cart lines by running the capped
        category search with a price limit just below each line. Each line
        and price is tried once, needing a price of at least 2 and a
        category, and it stops on low steps, finish, shaping faults or no
        reply. Each round halves the limit and breaks when rows are empty,
        exceed the limit, fit one page or come price-sorted; with few pages
        left or after three tries it reads on through the pages."""
        plan = self.cap_template()
        cat_key = self.category_key()
        if not plan or not cat_key:
            return
        tool, base, shelf, cap = plan
        for line in cart:
            price = self.price_of(line)
            label = str((self.rows.get(line) or {}).get(cat_key) or '')
            if price is None or price < 2 or not label or (line, price) in self.capped:
                continue
            self.capped.add((line, price))
            limit = int(price) - 1 if float(price).is_integer() else int(price)
            tried: set[int] = set()
            for _ in range(WALK_CALLS):
                if self.left() <= self.tail() + (WALK_ROOM if tried else 7) or self.finished or self.rushed():
                    return
                if limit < 1 or limit in tried:
                    break
                tried.add(limit)
                faults: list[str] = []
                args = _shape({**base, shelf: label, cap: limit}, self.schemas.get(tool), 'args', faults)
                if faults:
                    return
                reply = self.act(tool, args)
                if reply is None:
                    return
                seen = reply.get('observation')
                self.observe(tool, seen)
                rows = self.records_in(seen)
                self.trace.append({'kind': 'list_below', 'line': line, 'price': price, 'limit': limit, 'rows': len(rows)})
                page = self.paging(tool, seen)
                if not rows or any(((self.price_of(i) or 0) > limit for i, _ in rows)) or not page or page[0] <= page[1] or self.price_sorted(seen):
                    break
                if page[0] <= VALUE_WALK * page[1] or len(tried) > 2:
                    self.read_on(tool, args, page, self.tail() + 7)
                    break
                limit = limit // 2

    def read_on(self, tool: str, args: dict[str, Any], page: tuple[int, int, str, Any], keep: int) -> list[Any]:
        """Follows the next-page pointer of a search and reads each further
        page until there is none. Every call reuses the original arguments
        with the paging argument set to the next value. It stops early on a
        schema fault, a failed call, steps falling to the kept reserve, a
        finished run or a rushed clock. Returns the list of page results
        read."""
        read, value = ([], page[3])
        while value is not None and self.left() > keep and not self.finished and not self.rushed():
            faults: list[str] = []
            call = _shape({**args, page[2]: value}, self.schemas.get(tool), 'args', faults)
            more = None if faults else self.act(tool, call)
            if more is None:
                break
            seen = more.get('observation')
            self.observe(tool, seen)
            read.append(seen)
            after = self.paging(tool, seen)
            value = after[3] if after else None
        return read

    def cheaper_rows(self) -> list[str]:
        """When the pick rule is cheapest, opens unread listings that might
        undercut the cart. Returns an empty list if the rule differs, there
        is no category key, or this exact cart state and price set was
        already checked. For each priced cart line it gathers seen, unread,
        buyable listings of the same category at a lower price, favouring
        the same title, more stated requested values, then price, with one
        row from a value search moved first. A few per line are read in full
        and the results returned."""
        if self.brief.get('pick') != 'cheapest':
            return []
        mark = self.cart_mark() + f'#{self.version}' + _dump([self.price_of(i) for i in self.cart_ids()])
        cat_key = self.category_key()
        if mark in self.cheaper_marks or not cat_key:
            return []
        self.cheaper_marks.add(mark)
        cart = self.cart_ids()
        self.list_below(cart)
        picks: list[str] = []
        room = self.compare_room() if self.compare_facts() is True else 0
        for line in cart:
            price = self.price_of(line)
            kind = str((self.rows.get(line) or {}).get(cat_key) or '').strip().lower()
            if price is None or not kind:
                continue
            pool = [i for i in self.seen_order if i not in cart and i not in self.full and self.buyable(i) and (str((self.rows.get(i) or {}).get(cat_key) or '').strip().lower() == kind) and ((self.price_of(i) if self.price_of(i) is not None else float('inf')) < price)]
            number = self.item_of(line)
            wanted = [_value_words(v) for v, _ in self.value_words(number)] if number else []
            says = lambda i: sum((1 for w in wanted if w and _states(w, _value_words(_dump(self.rows.get(i) or {})))))
            title = self.title_key()
            same = str((self.rows.get(line) or {}).get(title) or '').strip().lower() if title else ''
            pool.sort(key=lambda i: (not same or str((self.rows.get(i) or {}).get(title) or '').strip().lower() != same, -says(i), self.price_of(i) or 0.0))
            lowest = [i for i in pool if i in self.value_rows][:1]
            pool = lowest + [i for i in pool if i not in lowest]
            picks += [i for i in pool[:room or 2] if i not in picks]
        return self.fill_facts(picks[:room * len(cart) if room else min(6, CHEAPER_OPENS * max(1, len(cart)))], self.tail() + 6)

    @_soft('')
    def below_cart(self) -> str:
        """Lists cheaper buyable alternatives for each cart line that were seen
        but never opened. For a cart line with a known price and category,
        it collects listings of the same category priced below it, sorts
        them by price and shows a few with their prices. Returns a one-line
        note, or an empty string when nothing cheaper is waiting."""
        cat_key = self.category_key()
        cart = self.cart_ids()
        lines = []
        for line in cart:
            price = self.price_of(line)
            kind = str((self.rows.get(line) or {}).get(cat_key) or '').strip().lower() if cat_key else ''
            if price is None or not kind:
                continue
            pool = [i for i in self.seen_order if i not in cart and i not in self.full and self.buyable(i) and str((self.rows.get(i) or {}).get(cat_key) or '').strip().lower() == kind and (self.price_of(i) if self.price_of(i) is not None else float('inf')) < price]
            pool.sort(key=lambda i: self.price_of(i) or 0.0)
            lines += [f'{i} at {self.price_of(i):g}' for i in pool[:CHEAPER_SHOWN]]
        return 'Still unread and below a cart line: ' + ', '.join(lines) + '.' if lines else ''

    def title_key(self) -> str | None:
        """Guesses which record field holds the listing title. Candidate
        fields, other than the category field, must be short text present in
        at least four fifths of rows, average two or more words, and have
        distinct values for at least half of their rows. Among those whose
        distinct count is within ninety percent of the highest, the field
        with the shortest mean length is returned, or None when none
        qualify."""
        cat_key = self.category_key()
        totals: dict[str, list[Any]] = {}
        for row in self.rows.values():
            for key, value in row.items():
                if key != cat_key and isinstance(value, str) and len(value) <= TITLE_CHARS:
                    slot = totals.setdefault(key, [0, 0, 0, set()])
                    slot[0] += len(value.split())
                    slot[1] += 1
                    slot[2] += len(value)
                    slot[3].add(value)
        kept = [(slot[2] / slot[1], key, len(slot[3])) for key, slot in totals.items() if slot[1] * 5 >= len(self.rows) * 4 and slot[0] >= slot[1] * 2 and len(slot[3]) * 2 >= slot[1]]
        most = max((distinct for _, _, distinct in kept), default=0)
        ranked = [(mean, key) for mean, key, distinct in kept if distinct * 10 >= most * 9]
        return min(ranked)[1] if ranked else None

    def hunt_words(self, number: int) -> tuple[str, list[str]]:
        """Builds hunting search words for one item and returns a noun with a
        word list. The noun is the longest word of four or more letters in
        the item's most common category label that is absent from other
        items, unless nouns are turned off for it. Extra words come from
        titles and short fact values in that category, kept when seen in at
        least two but not too many names and sharing no roots with the item,
        sorted by frequency."""
        cat_key = self.category_key()
        item = self.items[number - 1]
        title = self.title_key()
        labels = [str(row.get(cat_key) or '') for row in self.rows.values() if self.owns(item, str(row.get(cat_key) or ''))] if cat_key else []
        names = [str(row.get(title) or '') for row in self.rows.values() if title and cat_key and self.owns(item, str(row.get(cat_key) or ''))]
        for record in self.full.values():
            if cat_key and self.owns(item, str(record.get(cat_key) or '')):
                names.append(' '.join((str(v) for v in (_fact_block(record) or {}).values() if isinstance(v, str) and len(v) <= HUNT_VALUE_CHARS)))
        others = {w for n, other in enumerate(self.items, 1) if n != number for w in re.findall('[a-z]{4,}', ((other.shelf or '') + ' ' + other.name).lower())}
        label = max(labels, key=labels.count).lower() if labels else (item.shelf or item.name).lower()
        nouns = [w for w in re.findall('[a-z]{4,}', label) if w not in others]
        noun = '' if number in self.hunt_no_noun else (max(nouns, key=len) if nouns else '')
        if not names:
            return (noun, [])
        counts: dict[str, int] = {}
        for name in names:
            for word in dict.fromkeys((w.lower() for w in re.findall("[A-Za-z][A-Za-z'-]{2,}", name))):
                counts[word] = counts.get(word, 0) + 1
        own = _roots(item.shelf or '') | _roots(item.name)
        ceiling = max(2, int(len(names) * HUNT_COMMON))
        words = [w for w, n in counts.items() if 2 <= n <= ceiling and w != noun and _roots(w) and not _roots(w) & own]
        words.sort(key=lambda w: (-counts[w], w))
        return (noun, words)

    def rows_of_item(self, number: int) -> int:
        """Counts how many stored rows belong to an item. When a category field
        is known, a row counts only if its category value matches the item;
        without a category field every stored row counts. Returns the
        integer count, used to decide whether more search pages are worth
        reading."""
        cat_key = self.category_key()
        item = self.items[number - 1]
        return sum((1 for row in self.rows.values() if not cat_key or self.owns(item, str(row.get(cat_key) or ''))))

    @_soft('')
    def hunt_cheaper(self) -> str:
        """Runs a short extra search round to find lower prices on cheapest-
        pick tasks. It returns an empty string unless the task is a cheapest
        pick, rounds remain, the needs, budget or sold-out set changed since
        the last hunt, a value search plan and price field exist, and time
        allows. A step allowance is shared across items, at least three
        each, and a note reports how many searches ran and how many new rows
        they showed."""
        mark = _dump([self.needs_now(), self.budget, sorted(self.gone)])
        if self.brief.get('pick') != 'cheapest' or self.hunts >= HUNT_ROUNDS or self.hunt_mark == mark:
            return ''
        plan = self.value_template()
        if not plan or not self.price_key or self.clock() > HUNT_BY:
            return ''
        tool, base, field = plan
        room = min(HUNT_STEPS, self.left() - self.tail() - HUNT_KEEP - 2 * len(self.items))
        if room < 3:
            return ''
        self.hunts += 1
        self.hunt_mark = mark
        cart = self.cart_ids()
        numbers = list(range(1, len(self.items) + 1))
        share = max(3, room // max(1, len(numbers)))
        spent = 0
        fresh_total = 0
        for number in numbers:
            if spent >= room or self.finished:
                break
            used, gained = self.hunt_item(number, tool, base, field, min(share, room - spent))
            spent += used
            fresh_total += gained
        self.trace.append({'kind': 'hunt', 'steps': spent, 'new_rows': fresh_total, 'cart': cart})
        if spent:
            self.wider_held = True
        return f'Cairn ran {spent} more searches for the lowest price, one step each, and they showed {fresh_total} more rows.' if spent else ''

    def hunt_item(self, number: int, tool: str, base: dict[str, Any], field: str, room: int) -> tuple[int, int]:
        """Runs a budgeted series of searches to gather listings for one
        requested item and returns the steps spent and new rows gained. Each
        query is shaped, run and paged through, reusing cached calls and
        stopping early on big results that add few new rows. A working stem
        query is found once per value set, trying values with the noun,
        values alone, then the noun; alternate value forms, a query without
        floor values and extra hunt words follow until idle, out of room or
        out of time."""
        tried = self.hunt_tried.setdefault(number, set())
        noun, _ = self.hunt_words(number)
        values = [value for value, _ in self.value_words(number)]
        forms = self.value_forms(number)
        spent = gained = idle = 0
        issued = refused = False

        def run(query: str, whole: bool=True) -> bool:
            """Inner helper that runs one search query for an item, follows its
            pages, and returns whether any rows were seen. Schema faults
            mark the hunt as refused; they, a lack of room or a finished run
            return False. Cached results are reused, fresh calls count steps
            and new rows, and rows of a query holding every required value
            become value rows. Paging stops at the last page, on a repeat,
            past the time limit, or when most rows are old beyond a
            threshold unless the store matches any word."""
            nonlocal spent, gained, idle, issued, refused
            tried.add(query.lower())
            faults: list[str] = []
            args = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
            refused = refused or bool(faults)
            if faults or spent >= room or self.finished:
                return False
            issued = True
            holds_values = whole and bool(values) and all((any((f.lower() in query.lower() for f in [v] + forms.get(v, []))) for v in values))
            found = False
            walked: set[str] = set()
            while not self.finished and self.clock() <= HUNT_BY + HUNT_GRACE:
                mark = self.call_mark(tool, args)
                if mark in walked:
                    return found
                walked.add(mark)
                if mark in self.read_calls:
                    seen = self.read_calls[mark]
                    new = len(self.records_in(seen))
                elif spent >= room:
                    return found
                else:
                    before = self.rows_of_item(number)
                    reply = self.act(tool, args)
                    spent += 1
                    if reply is None:
                        return found
                    seen = reply.get('observation')
                    self.observe(tool, seen)
                    new = self.rows_of_item(number) - before
                    gained += new
                    idle = 0 if new else idle + 1
                rows = self.records_in(seen)
                found = found or bool(rows)
                if holds_values:
                    self.value_rows.update((i for i, _ in rows))
                page = self.paging(tool, seen)
                if not page or page[3] is None or (new * 2 < len(rows) and page[0] > HUNT_WHOLE and self.engine_or() is not True):
                    return found
                faults = []
                args = _shape({**args, page[2]: page[3]}, self.schemas.get(tool), 'args', faults)
                if faults:
                    return found
            return found
        mark = (number, tuple(values))
        stem = self.hunt_stem.get(mark)
        if stem is None:
            tries = ([' '.join((values + [noun])).strip(), ' '.join(values)] if values else []) + ([' '.join((values[:-1] + [noun])).strip()] if len(values) >= 2 else []) + ([noun] if noun else [])
            if self.engine_or() is True:
                tries = list(dict.fromkeys([w for w in [self.narrow_best(number)] + self.sweep_words(number) if w][:2])) or tries
            stem = ''
            for query in dict.fromkeys(tries):
                issued = False
                if run(query):
                    stem = query
                    break
                if not issued:
                    return (spent, gained)
                if query == noun:
                    self.hunt_no_noun.add(number)
                    noun = ''
            self.hunt_stem[mark] = stem
        tail, kept_idle = ([noun] if noun and (not stem or noun in stem.split()) else []), idle
        for query in [' '.join(values[:i] + [form] + values[i + 1:] + tail) for i, value in enumerate(values) for form in forms.get(value, [])][:HUNT_FORMS] if self.engine_or() is not True else []:
            if spent >= room or refused or self.finished:
                break
            if query.lower() not in tried:
                run(query)
        rest = [v for v in values if v not in self.floor_values(number)]
        for query in dict.fromkeys([' '.join([(forms.get(v) or [v])[0] for v in rest] + tail), ' '.join(rest + tail)] if rest and len(rest) < len(values) and self.engine_or() is not True else []):
            if spent >= room or refused or self.finished:
                break
            if query.lower() not in tried:
                run(query, False)
        idle = kept_idle
        flooded = self.window is not None and (self.word_counts.get(self.query_words(stem)) or 0) > self.window
        while spent < room and (idle < HUNT_IDLE or flooded) and not refused and not self.finished and self.clock() <= HUNT_BY + HUNT_GRACE and self.engine_or() is not True:
            _, words = self.hunt_words(number)
            alone = self.engine_or() is True
            words = [w for w in words if (w if alone else f'{w} {stem}'.strip()).lower() not in tried and w not in stem.lower().split()]
            if not words:
                break
            run(words[0] if alone else f'{words[0]} {stem}'.strip())
        return (spent, gained)

    @_soft(list)
    def hunt_fits(self) -> list[str]:
        """Runs one time-limited hunt for listings that fit the items'
        requirement values and returns the ids whose facts it read. It skips
        when already run, past the hunt deadline, without a value search or
        with under three spare steps. Targeting items not yet held in the
        cart, it reads unread pages, then spends a per-item share of queries
        built from stated maximum amounts, model series, requirement values,
        common title words and the bare noun, and finally opens unread
        buyable in-budget rows ranked by word overlap then price."""
        if self.fit_hunted or self.clock() > HUNT_BY:
            return []
        plan = self.value_template()
        if not plan:
            return []
        tool, base, field = plan
        keep = self.tail() + len(self.items) + 1
        spare = self.left() - keep
        if spare < 3:
            return []
        self.fit_hunted = True
        cat_key = self.category_key()
        held = [str((self.rows.get(i) or {}).get(cat_key) or '') for i in self.cart_ids() if (self.held_units(i) or 0) > 0] if cat_key else []
        numbers = [n for n, item in enumerate(self.items, 1) if not any((self.owns(item, label) for label in held))] or list(range(1, len(self.items) + 1))
        wanted = {number: {w for value, _ in self.value_words(number) for w in _value_tokens(value)} for number in numbers}
        paged = self.unread_pages(tool, wanted, min(FIT_PAGES, spare // 2))
        room = min(HUNT_STEPS, self.left() - self.tail() - HUNT_KEEP)
        spent = 0
        for number in numbers if room >= 3 else []:
            item = self.items[number - 1]
            pairs = self.value_words(number)
            noun, words = self.hunt_words(number)
            caps = [m.group(1).strip() for n, need in self.needs_now() if n == number and need in item.told for m in [re.search('\\b(?:at most|no (?:more|greater|larger|higher) than|max(?:imum)?|up to)\\s+(' + AMOUNT + ')\\s*$', need.partition(':')[2].strip(), re.I)] if m]
            tries = [re.sub('\\b(\\w+)(?: \\1\\b)+', '\\1', f"{cap} {(pairs[0][0] if pairs else '')} {noun}".strip()) for cap in caps]
            tries += [f'{family} {value} {noun}'.strip() for family in self.series_for(number) for value in ([v for v, _ in pairs][:1] or [''])]
            tries += [f'{value} {noun}'.strip() for value, _ in pairs] + [value for value, _ in pairs if noun] + [f'{word} {noun}'.strip() for word in words[:HUNT_FIT_WORDS]] + ([noun] if noun else [])
            share = max(2, room // max(1, len(numbers)))
            used = 0
            for query in dict.fromkeys((re.sub('\\b(\\w+)(?: \\1\\b)+', '\\1', t) for t in tries)):
                if spent >= room or used >= share or self.finished or self.clock() > HUNT_BY + HUNT_GRACE:
                    break
                faults: list[str] = []
                args = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
                if faults:
                    continue
                reply = self.act(tool, args)
                spent += 1
                used += 1
                if reply is None:
                    return []
                self.observe(tool, reply.get('observation'))
        picks: list[str] = []
        for number in numbers:
            item = self.items[number - 1]
            pool = [i for i in self.seen_order if i not in self.full and self.buyable(i) and (not cat_key or self.owns(item, str((self.rows.get(i) or {}).get(cat_key) or '')))]
            cap = self.budget if isinstance(self.budget, (int, float)) else None
            pool = [i for i in pool if cap is None or (self.price_of(i) or 0) <= cap]
            words = wanted.get(number) or set()
            pool.sort(key=lambda i: (-len(words & _text_words(_dump(self.rows.get(i) or {}))), self.price_of(i) if self.price_of(i) is not None else float('inf')))
            picks += pool[:HUNT_FIT_OPENS]
        read: list[str] = []
        for start in range(0, len(picks), HUNT_FIT_OPENS):
            if self.clock() > HUNT_BY + HUNT_GRACE:
                break
            read += self.fill_facts(picks[start:start + HUNT_FIT_OPENS], keep)
        self.trace.append({'kind': 'hunt_fits', 'pages': paged, 'searches': spent, 'opened': len(read)})
        return read

    def unread_pages(self, tool: str, wanted: dict[int, set[str]], room: int) -> int:
        """Walks further pages of earlier searches whose query words match each
        item's wanted words, spending up to a step allowance. A first pass
        gives every item an equal share and a second pass lets the remaining
        room be used freely. Searches whose rows clearly belong to another
        item are skipped, already cached pages are reused without a step,
        and a repeated page or failed call ends the walk. Returns the steps
        spent."""
        spent = 0
        cat_key = self.category_key()
        share = max(1, room // max(1, len(wanted)))
        for limit in (share, room):
            for number, words in wanted.items():
                stop = min(room, spent + limit)
                for mark, (name, args) in list(self.read_args.items()):
                    text = ' '.join((v for v in args.values() if isinstance(v, str))).lower()
                    if name != tool or not words & _text_words(text):
                        continue
                    seen = self.read_calls[mark]
                    owners = {self.owner_of(str(record.get(cat_key) or '')) for _, record in self.records_in(seen)} if cat_key else set()
                    if owners and 0 not in owners and number not in owners:
                        continue
                    call, walked = args, {mark}
                    while spent < stop and not self.finished:
                        page = self.paging(tool, seen)
                        if not page or page[3] is None:
                            break
                        faults: list[str] = []
                        call = _shape({**call, page[2]: page[3]}, self.schemas.get(tool), 'args', faults)
                        now = self.call_mark(tool, call) if not faults else ''
                        if faults or now in walked:
                            break
                        walked.add(now)
                        if now in self.read_calls:
                            seen = self.read_calls[now]
                            continue
                        reply = self.act(tool, call)
                        spent += 1
                        if reply is None:
                            return spent
                        seen = reply.get('observation')
                        self.observe(tool, seen)
        return spent

    def call_mark(self, name: str, args: dict[str, Any]) -> str:
        """Builds a cache key for a tool call from the tool name and its sorted
        arguments, with strings lowercased and spaces collapsed. Integer
        arguments equal to the schema minimum or default are left out, as is
        a page argument of 1 when the schema gives neither, so a first-page
        call and an explicit page-one call share one key. Returns the key as
        a string."""
        props = (self.schemas.get(name) or {}).get('properties') or {}
        kept: dict[str, Any] = {}
        for key, value in sorted(args.items()):
            spec = props.get(key) if isinstance(props.get(key), dict) else {}
            first = value in (spec.get('minimum'), spec.get('default')) or (value == 1 and key == self.page_args.get(name) and spec.get('minimum') is None and spec.get('default') is None)
            if isinstance(value, int) and not isinstance(value, bool) and first:
                continue
            kept[key] = ' '.join(value.lower().split()) if isinstance(value, str) else value
        return name + _dump(kept)

    def note_read(self, name: str, args: dict[str, Any], seen: Any) -> None:
        """Caches the result and arguments of a read-type tool call under a
        call key for later reuse. Paging tools and the ask, cart, cart view,
        buy and refuse tools are ignored. The query is first registered as
        seen, and only dict or list results that are not failures are
        stored."""
        if name in self.page_tools() or name in {self.roles.get(r) for r in ('ask', 'cart', 'cart_view', 'buy', 'refuse')}:
            return
        self.query_is_new(name, args)
        if isinstance(seen, (dict, list)) and not _failed(seen):
            self.read_calls[self.call_mark(name, args)] = seen
            self.read_args[self.call_mark(name, args)] = (name, dict(args))

    def query_is_new(self, name: str, args: dict[str, Any]) -> bool:
        """Tells whether a query to a tool is new, ignoring integer arguments
        such as page numbers while keeping booleans. The remaining arguments
        are serialised and stored per tool. Returns True the first time that
        combination is seen and False on every repeat."""
        mark = _dump({k: v for k, v in args.items() if isinstance(v, bool) or not isinstance(v, int)})
        seen = self.page_queries.setdefault(name, set())
        fresh = mark not in seen
        seen.add(mark)
        return fresh

    @_soft('')
    def last_page_first(self, name: str, args: dict[str, Any], observation: Any) -> str:
        """Spots a search where a numeric argument above its minimum acted as a
        page number, so the call landed on a last page. It needs a single
        such argument, enough steps, a learned layout with a count and an
        empty next pointer, and a total above the rows shown. It then reruns
        the search on the first page; if that gives at least as many rows
        with no overlap, it records the page argument and returns a note
        with the new page. Otherwise returns an empty string."""
        if name in self.page_args or not isinstance(observation, dict):
            return ''
        props = (self.schemas.get(name) or {}).get('properties') or {}
        numeric = [k for k, v in args.items() if isinstance(v, int) and not isinstance(v, bool) and k in props and v > (props[k].get('minimum') if isinstance(props[k].get('minimum'), int) else 1)]
        if len(numeric) != 1 or self.left() <= self.tail() + 4:
            return ''
        shape = self.read_shape(name, observation)
        if not shape or not shape.get('count') or shape.get('next') is None or observation.get(shape['next']) is not None:
            return ''
        rows = observation.get(shape['rows'])
        count = observation.get(shape['count'])
        if not isinstance(rows, list) or not isinstance(count, int) or count <= len(rows):
            return ''
        key = numeric[0]
        low = props[key].get('minimum') if isinstance(props[key].get('minimum'), int) else 1
        faults: list[str] = []
        call = _shape({**args, key: low}, self.schemas.get(name), 'args', faults)
        if faults:
            return ''
        reply = self.act(name, call)
        if reply is None:
            return ''
        seen = reply.get('observation')
        self.observe(name, seen)
        new = seen.get(shape['rows']) if isinstance(seen, dict) else None
        if not isinstance(new, list) or len(new) < len(rows) or {i for i, _ in self.records_in(seen)} & {i for i, _ in self.records_in(observation)}:
            return ''
        self.page_args[name] = key
        self.trace.append({'kind': 'page_arg', 'tool': name, 'arg': key})
        return f'\n[Cairn] {key} is the page number of this search: the call above showed its last page. Page {low} of the same search:\n' + self.show(seen)

    @_soft(False)
    def dead_word(self, args: dict[str, Any]) -> str:
        """Finds a digit-bearing word in the search query that appears to kill
        results. Each such word that never sat in a search with matches is
        checked against the zero-match searches that contained it. A zero
        result counts as a strike when the other words, or for a plain
        number the words that hit elsewhere, are covered by a search with
        matches, and a short search with nothing else counts double for non-
        numbers. Returns the first word with two strikes, or an empty
        string."""
        plan = self.value_template()
        text = args.get(plan[2]) if plan else None
        if not isinstance(text, str):
            return ''
        seen = list(self.word_counts.items())
        for word in sorted(set(re.findall('[a-z0-9]+', text.lower()))):
            if not re.search('\\d', word) or any((word in words and count > 0 for words, count in seen)):
                continue
            empty = [words for words, count in seen if count == 0 and word in words]
            hit = {w for words, count in seen if count > 0 for w in words}
            code = re.fullmatch('\\d{3,}', word) is not None
            killed = 0
            for words in empty:
                rest = (words & hit) if code else (words - {word})
                if rest and any((other >= rest and count > 0 for other, count in seen)):
                    killed += 1
                elif not rest and (hit if code else True) and len(words) <= 2:
                    killed += 1 if code else 2
            if killed >= 2:
                return word
        return ''

    def names_code(self, args: dict[str, Any]) -> bool:
        """Checks whether any string argument contains a model code the fit
        index already knows, either as a listing's own code or in a
        compatible-with list. Returns False when the arguments carry no
        codes at all, and True only on an overlap."""
        said = {c for v in args.values() if isinstance(v, str) for c in _codes(v)}
        if not said:
            return False
        known: set[str] = set()
        for mark in self.fit_index()['marks'].values():
            known.update(mark.get('codes') or [])
            known.update(mark.get('works') or [])
        return bool(said & known)

    def first_look(self, name: str, args: dict[str, Any], fresh: bool) -> dict[str, Any]:
        """Makes a fresh query start on the first page. When the tool has a
        known page argument, the query is new and that argument is an
        integer, it is reset to the schema minimum if one is given, or to 1.
        Returns the arguments unchanged in every other case."""
        key = self.page_args.get(name)
        if not key or not fresh or not isinstance(args.get(key), int):
            return args
        props = (self.schemas.get(name) or {}).get('properties') or {}
        low = props.get(key, {}).get('minimum') if isinstance(props.get(key, {}).get('minimum'), int) else 1
        return {**args, key: low}

    @_soft('')
    def rule_probe(self, name: str, args: dict[str, Any], observation: Any) -> str:
        # (K3) the word rule is still unknown after a search of 2+ words that reported its match count: the same search with
        # one of its first three words, one step, so learn_engine() can compare the two counts
        plan = self.value_template()
        if self.rule_probed or self.engine_or() is not None or not plan or plan[0] != name or self.finished or not isinstance(observation, dict):
            return ''
        if _failed(observation) or self.clock() >= WIND_DOWN or self.left() <= self.tail() + RULE_KEEP + self.msgs_free():
            return ''
        field = plan[2]
        text = args.get(field)
        order = list(dict.fromkeys((w.strip('.,;:!?()[]"\'') for w in str(text or '').lower().split())))  # (P2) whole words
        if len(order) < 2:
            return ''
        page = self.paging(name, observation)
        shape = self.read_shape(name, observation)
        count = page[0] if page else observation.get(shape['count']) if shape and shape.get('count') else None
        if isinstance(count, bool) or not isinstance(count, int):
            return ''
        shown = len(self.records_in(observation))
        if count == shown and shown >= RULE_FULL:  # (P2) the count may be the page's rows
            return ''
        words = [w for w in order[:3] if w.isalpha() and len(w) > 2]  # (K3c, P2) a word with a digit or a dash may be a code
        if not words:
            return ''
        word = max(words, key=len)
        self.rule_probed = True
        faults: list[str] = []
        turn = (shape or {}).get('next_arg')  # (P2) only the page argument goes back to its start; the limits stay
        call = _shape({k: v for k, v in {**args, field: word}.items() if k != turn}, self.schemas.get(name), 'args', faults)
        if faults or self.call_mark(name, call) in self.read_calls:
            return ''
        reply = self.act(name, call)
        seen = reply.get('observation') if reply else None
        if seen is None:
            return ''
        self.observe(name, seen)
        rule = self.engine_or()
        self.trace.append({'kind': 'rule_probe', 'from': text, 'to': word, 'or': rule})
        if rule is None:
            return ''
        said = 'ANY of its words: one word matched fewer listings than the longer search' if rule else 'ALL of its words: one word matched more listings than the longer search'
        return f'\n[Cairn] To learn how this store reads search words, the same search with {word!r} alone: the store matches {said}.\n' + self.show(seen)

    def shorter_search(self, name: str, args: dict[str, Any], observation: Any) -> str:
        """When a value search of three or more words returns no rows and an
        otherwise empty reply, retries once with just the first two words
        that are not model codes, dropping integer arguments such as page
        numbers. Returns a note with the retried result, or an empty string
        when the plan does not match, steps are low, the episode is over,
        the reply has content, or the retry cannot be shaped or fails."""
        plan = self.value_template()
        if not plan or plan[0] != name or self.left() <= self.tail() + SHORT_KEEP or self.finished or not isinstance(observation, dict):
            return ''
        field = plan[2]
        text = args.get(field)
        if not isinstance(text, str) or self.records_in(observation) or len(text.split()) < 3:
            return ''
        for value in observation.values():
            if (isinstance(value, (list, str)) and value) or (isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0):
                return ''
        named = {w for _, need in self.needs_now() for w in re.findall('[a-z0-9]+', need.partition(':')[0].lower())}  # (S1)
        plain_words = [w for w in text.split() if not _codes(w)]
        ranked = [w for w in plain_words if w.lower().strip('.,;:') not in named] + [w for w in plain_words if w.lower().strip('.,;:') in named]
        short = ' '.join(ranked[:2])
        if not short:
            return ''
        faults: list[str] = []
        call = _shape({k: v for k, v in {**args, field: short}.items() if isinstance(v, bool) or not isinstance(v, int)}, self.schemas.get(name), 'args', faults)
        if faults:
            return ''
        reply = self.act(name, call)
        if reply is None:
            return ''
        seen = reply.get('observation')
        self.observe(name, seen)
        self.trace.append({'kind': 'shorter', 'from': text, 'to': short, 'rows': len(self.records_in(seen))})
        return f'\n[Cairn] Nothing has all those words; the same search with {short!r} shows:\n' + self.show(seen)

    @_soft('')
    def first_moves(self) -> str:
        """Runs the opening searches before the model takes over and returns a
        text digest of what they found. It returns empty without a value
        search, with a low step limit or with too few items. For each item
        it searches the short noun, first joined with up to two short
        requirement values, within a computed step budget, and flooded
        results get a narrowing sweep. If the shopper can be asked, it then
        widens fact reads until each item has enough full records or nothing
        new appears."""
        plan = self.value_template()
        if not plan or self.max_steps < OPEN_MIN_STEPS or len(self.items) < OPEN_ITEMS:
            return ''
        tool, base, field = plan
        self.env_gap = OPEN_GAP
        shown: list[str] = []
        stop_at = self.step + self.left() - self.tail() - self.msgs_free() - OPEN_LATER * len(self.items) - HUNT_KEEP // 2
        for number, item in enumerate(self.items, 1):
            wanted = [m.split(':', 1)[1].strip() for m in item.musts if ':' in m and m not in [need for _, need in self.refs]]
            wanted = [w for w in wanted if w and len(w.split()) <= 3 and not re.search(OPEN_NOT, w, re.I)]
            head = re.split('\\s*(?:&|,|\\band\\b)\\s*', item.name, flags=re.I)[0].strip() or item.name
            noun = head if len(head.split()) <= 3 else ' '.join(head.split()[-2:])
            tries = list(dict.fromkeys(([' '.join(wanted[:2] + [noun])] if wanted else []) + [noun]))
            for query in tries:
                faults: list[str] = []
                args = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
                if faults or self.finished or self.step >= stop_at:
                    break
                reply = self.act(tool, args)
                if reply is None:
                    return '\n'.join(shown)
                seen = reply.get('observation')
                self.observe(tool, seen)
                if self.records_in(seen):
                    self.searched = (self.searched + [dict(args)])[-8:]
                    shown.append(f'{query}: ' + self.show(seen))
                    probe = self.rule_probe(tool, args, seen) if self.step < stop_at else ''  # (K3b)
                    if probe:
                        shown.append(probe.strip())
                    page = self.paging(tool, seen)
                    swept = self.narrow_sweep(number, min(SWEEP_PROBES, max(0, stop_at - self.step) // max(1, len(self.items) - number + 1)), query, 0) if page and self.flooded(page[0]) else ''
                    if swept:
                        shown.append(swept.strip())
                        break
                    shown += self.more_rows_for_keys(tool, args, seen, stop_at, number)
                    if self.rows_of_item(number) >= OPEN_EACH:
                        break
                else:
                    shown.append(f"{query}: {'the store refused the call: ' + self.show(seen) if _failed(seen) else 'no rows'}")
        if self.rows and self.roles.get('ask') and self.msgs_free() > 0:
            start = self.step
            found = [n for n in range(1, len(self.items) + 1) if self.rows_of_item(n)]
            while self.step - start < self.max_steps // OPEN_SHARE and self.step < stop_at and not self.finished:
                if min((self.records_of_item(n) for n in found), default=OPEN_EACH) >= OPEN_EACH:
                    break
                had = len(self.full)
                self.widen()
                if len(self.full) == had:
                    break
        self.env_gap = ENV_GAP
        self.trace.append({'kind': 'first_moves', 'rows': len(self.rows), 'opened': len(self.full)})
        shown += ['read in full: ' + self.page_text(ident, record) for ident, record in self.full.items()]
        proof = self.evidence(list(self.full.values()))
        return '\n'.join(shown + ([proof] if proof else []))

    def page_text(self, ident: str, record: dict[str, Any]) -> str:
        """Formats one listing record as a compact line for the model: the
        listing id, then its attribute block clipped and capped to a set
        length, then the other scalar fields clipped and capped separately.
        Nested dicts and lists outside the attribute block are left out."""
        block = _fact_block(record) or {}
        rest = {k: v for k, v in record.items() if v is not block and not isinstance(v, (dict, list))}
        return f'{ident}: attributes ' + _dump(_clip(block, 120))[:PAGE_ATTR_CHARS] + ' | ' + _dump(_clip(rest, 200))[:PAGE_REST_CHARS]

    def more_rows_for_keys(self, tool: str, args: dict[str, Any], seen: Any, stop_at: int, number: int) -> list[str]:
        """Reads one more page of a search when an item still has too few
        stored rows. It returns an empty list when there is no next page,
        the item already has enough rows, the run is finished, or the step
        limit set by the caller is reached. Otherwise it calls the tool for
        the next page, observes the result and returns a one-entry list with
        the shown page text."""
        page = self.paging(tool, seen)
        if not page or page[3] is None or self.rows_of_item(number) >= OPEN_EACH or self.finished or self.step >= stop_at:
            return []
        faults: list[str] = []
        call = _shape({**args, page[2]: page[3]}, self.schemas.get(tool), 'args', faults)
        if faults:
            return []
        reply = self.act(tool, call)
        if reply is None:
            return []
        self.observe(tool, reply.get('observation'))
        return [f'next page: ' + self.show(reply.get('observation'))]

    def observe(self, name: str, observation: Any) -> str:
        """Handles a tool reply after a call. The observation is absorbed into
        stored state, then any loose text lines are pulled out of it and
        interpreted. When that yields a meaning, it is queued as a note for
        the model tagged with the tool name and returned; otherwise an empty
        string comes back."""
        self.absorb(observation)
        lines = self.loose_lines(observation)
        if not lines:
            return ''
        meaning = self.take_note(lines)
        if meaning:
            self.queued.append(f'(seen on {name}) {meaning}')
        return meaning

    def widen(self) -> None:
        """Opens unread listings in one batch through the compare tool. It
        reads them singly instead when there is no compare tool, no list
        argument, other required arguments, or compare shows bare rows, and
        does nothing with twelve or fewer steps left. Up to a cap of ids are
        picked round-robin across items, least-read first. Afterwards it
        records whether compare shows attributes and which batch sizes work,
        switches to single reads if it shows none, and retries with two ids
        when a larger batch opened nothing."""
        tool = self.roles.get('compare')
        schema = self.schemas.get(tool or '') or {}
        props = schema.get('properties') or {}
        target = next((k for k, v in props.items() if isinstance(v, dict) and 'array' in _kinds(v)), None)
        if not tool or not target or any((k != target for k in schema.get('required') or [])) or self.compare_bare():
            self.widen_singly()
            return
        if self.left() <= 12:
            return
        cap = min(props[target].get('maxItems') if isinstance(props[target].get('maxItems'), int) else 4, self.compare_room())
        ranked = sorted(self.item_groups(), key=lambda ids: sum((1 for i in ids if i in self.full)))
        lanes = [[i for i in ids if i not in self.full] for ids in ranked]
        picks: list[str] = []
        for round_of in range(cap):
            picks += [lane[round_of] for lane in lanes if round_of < len(lane)]
        picks = picks[:cap]
        if len(picks) < 2:
            self.fill_facts(picks, 12)
            return
        faults: list[str] = []
        args = _shape({target: picks}, schema, 'args', faults)
        if faults:
            return
        before = len(self.full)
        reply = self.act(tool, args)
        if reply is not None:
            seen = reply.get('observation')
            self.observe(tool, seen)
            self.note_view(tool, seen)
            rows = self.records_in(seen)
            if rows:
                self.facts_from[tool] = self.facts_from.get(tool, False) or any((_fact_block(r) for _, r in rows))
                self.compare_ok = max(self.compare_ok, len(rows))
            else:
                self.compare_bad = min(self.compare_bad or 999, len(picks))
            self.trace.append({'kind': 'widen', 'ids': picks, 'opened': len(self.full) - before})
            if rows and self.facts_from.get(tool) is False:
                self.widen_singly()
                return
            if len(self.full) == before and len(picks) > 2 and (self.left() > 12):
                faults = []
                args = _shape({target: picks[:2]}, schema, 'args', faults)
                if not faults:
                    reply = self.act(tool, args)
                    if reply is not None:
                        self.observe(tool, reply.get('observation'))
                        self.compare_ok = max(self.compare_ok, len(self.records_in(reply.get('observation'))))

    def widen_singly(self) -> None:
        """Opens more listings per item so their full facts are known before a
        choice. Each item group gets a lane of unopened buyable listings,
        cheapest first on cheapest picks and then ranked by how many wanted
        need words the row holds, with a smaller per-item size when there
        are more than two items. The first few per lane are read before the
        rest, in two fact-filling passes with different step reserves and a
        total of about ten pages."""
        tool = self.facts_tool()
        target = self.single_target(tool)
        if not tool or not target:
            return
        wanted = {w for _, need in self.needs_now() for w in re.findall('[a-z0-9]{3,}', need.split(':', 1)[-1].lower())}
        each = WIDEN_EACH if len(self.items) <= 2 else 4
        lanes: list[list[str]] = []
        heads: list[int] = []
        for ids in self.item_groups():
            opened = sum((1 for i in ids if i in self.full))
            pool = [i for i in ids if i not in self.full and self.buyable(i)]
            if self.brief.get('pick') == 'cheapest':
                pool.sort(key=lambda i: self.price_of(i) if self.price_of(i) is not None else float('inf'))
            pool.sort(key=lambda i: -len(wanted & set(re.findall('[a-z0-9]{3,}', _dump(self.rows.get(i) or {}).lower()))))
            lanes.append(pool[:max(0, each - opened)])
            heads.append(max(0, 4 - opened))
        first = [lane[k] for k in range(4) for lane, head in zip(lanes, heads) if k < min(head, len(lane))]
        more = [lane[k] for k in range(each) for lane, head in zip(lanes, heads) if head <= k < len(lane)]
        cap = max(5, 2 * len(lanes) + 2)
        read = self.fill_facts(first[:cap][:8], 22)
        self.fill_facts((first[cap:] + more)[:max(0, 10 - len(read))], 30)

    def ready_to_ask(self) -> bool:
        """Decides whether it is time to send the shopper a question. False if
        a question was already sent, there is no ask tool or no message
        left, eight or fewer steps remain, or the ask deadline has passed,
        and also early in the loop while some item has no records yet. True
        once enough listings are opened, three per item plus one, otherwise
        once a quarter of the steps, at least eight, are used."""
        if self.asked or not self.roles.get('ask') or self.msgs_free() <= 0:
            return False
        if self.left() <= 8 or self.clock() > ASK_BY:
            return False
        opened = len(self.full)
        if self.loop_calls < ASK_TURNS and not all((self.records_of_item(n) for n in range(1, len(self.items) + 1))):
            return False
        if opened >= 3 * len(self.items) + 1:
            return True
        return self.step >= max(8, self.max_steps // 4)

    def message_args(self, text: str) -> dict[str, Any] | None:
        """Builds arguments for the ask tool carrying the given text. The text
        goes in the best plain string field, preferring required ones,
        avoiding non-message names and favouring message-like names and
        larger length limits, or else in the first array or nested object
        text field. Other required fields get filler values; returns None if
        one cannot be filled, no field fits, or shaping against the schema
        reports faults."""
        name = self.roles.get('ask')
        schema = self.schemas.get(name or '') or {}
        props = schema.get('properties') or {}
        required = schema.get('required') or []
        texts = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and 'enum' not in v and 'const' not in v]
        pool = [k for k in required if k in texts] or texts
        args: dict[str, Any] = {}
        if pool:
            args[max(pool, key=lambda k: (not re.search(NOT_MESSAGE, _snake(k), re.I), bool(re.search(MESSAGE_FIELD, _snake(k), re.I)), props[k].get('maxLength') or 10 ** 6))] = text
        else:
            for key, spec in props.items():
                inner = next((k for k, v in (spec.get('properties') or {}).items() if isinstance(v, dict) and 'string' in _kinds(v)), None) if isinstance(spec, dict) else None
                if isinstance(spec, dict) and 'array' in _kinds(spec):
                    args[key] = [text]
                    break
                if inner:
                    args[key] = {inner: text}
                    break
        if not args:
            return None
        for key in required:
            if key not in args:
                args[key] = _filler(props.get(key) or {})
                if args[key] is None:
                    return None
        faults: list[str] = []
        args = _shape(args, schema, 'args', faults)
        return None if faults else args

    def interview(self) -> str:
        """Spends the shopper message budget on questions and returns a summary
        for the model. It returns an empty string when no messages are free.
        It plans question lanes per item, puts the main item first, and asks
        in batches while messages, steps and time allow; with a single
        message left and several unasked items it groups them into one
        question. Afterwards it runs value searches for items that gained
        answers and lists new firm requirements, pointer needs and queued
        notes."""
        self.asked = True
        if self.msgs_free() <= 0:
            return ''
        self.widen()
        self.name_needs()
        count = self.msg_limit - self.msg_used
        self.lanes = self.plan_lanes(max(count, self.list_cap()) if self.listing else count)
        lead = self.main_item()
        if lead and lead in self.lanes and not _items(self.brief.get('ask_first')):
            self.plan_order = [lead] + [n for n in self.plan_order if n != lead]
        self.lane_found = {n: 0 for n in self.lanes}
        self.lane_spent = {n: 0 for n in self.lanes}
        self.lane_used = {n: set() for n in self.lanes}
        self.follow_up = []
        sent: list[tuple[int, str, str]] = []
        told: list[str] = []
        groups: list[list[int]] = []
        while self.msgs_free() > 0 and (not self.finished) and (self.left() > 6) and (self.clock() < QUESTION_BY) and (not self.spare_due()):
            batch = []
            while groups and self.listing and not batch:
                batch = self.ask_group(groups.pop(0), told)
            fresh = [n for n in self.lanes if self.lanes.get(n) and not self.lane_spent.get(n, 0)]
            if not batch and self.listing and self.msgs_free() == 1 and len(fresh) >= 2:
                order = [n for n in self.plan_order if n in fresh] + [n for n in fresh if n not in self.plan_order]
                lead = self.main_item()
                if lead and lead not in order and not self.items[lead - 1].told and self.lane_unasked(lead):
                    asked = {_words(label) for n, labels in self.heard_lists if n == lead for label in labels}
                    lane = self.lanes.get(lead) or []
                    self.lanes[lead] = [x for x in lane if _words(x) not in asked] + [x for x in lane if _words(x) in asked]
                    order = [lead] + order
                    self.trace.append({'kind': 'main_leads', 'item': lead, 'with': order[1:LAST_PRODUCTS]})
                batch = self.ask_group(order[:LAST_PRODUCTS], told)
            batch = batch or self.ask_next(told)
            if not batch:
                break
            sent += batch
        found_items = [n for n in self.lane_found if self.lane_found[n] > 0]
        chain = self.early_trail()
        searched = self.value_search(found_items) if found_items else ''
        told[:] = [t for t in told if not any((t.endswith(u) for u in self.unclear))]
        self.drop_research -= set(found_items)
        if told:
            self.version += 1
        lines = [f'Q: {q}\nA: {a}' for _, q, a in sent]
        summary = "Cairn's interviewer asked the shopper (each question used one step):\n" + '\n'.join(lines)
        summary += '\nNew firm requirements from these answers: ' + ('; '.join(told) if told else 'none')
        summary += '. Apply them to every pick (search again with the new values where needed).'
        pointed = [need for _, need in self.refs if any((need in t for t in told))]
        if pointed:
            summary += ' These take their value from another listing: ' + ' | '.join(pointed) + '. Find that listing, open its page in full, and open every listing its page refers to; the last page gives the value, and the order counts only after all of them are opened.'
        if chain:
            summary += '\n' + chain
        if searched:
            summary += '\n' + searched
        if self.queued:
            summary += '\n[notes seen meanwhile] ' + ' | '.join(self.queued)
            self.queued = []
        return summary

    def late_question(self) -> str:
        """Asks the shopper one last question before checkout and returns a
        briefing on the answer, or an empty string. It runs at most once,
        needing an ask tool, an unused message, enough steps, time before
        the late cutoff and a passing judge check, and it stays quiet when
        messages are plentiful and an order-time message is planned. When
        the answer adds firm requirements it bumps the version, tells the
        model to recheck and fix the cart, and appends a value search for
        that item."""
        if self.late_asked or not self.roles.get('ask') or self.msg_used >= self.msg_limit:
            return ''
        if self.msg_limit > SCARCE_MESSAGES and any((p['when'] == 'order' and p['messages'] > 0 for p in self.process)):
            return ''
        if self.left() < LATE_STEPS or self.clock() > LATE_BY or not self.judges():
            return ''
        self.late_asked = True
        if not self.lanes:
            self.lanes = self.plan_lanes(self.list_cap() if self.listing else 1)
            self.lane_found = {n: 0 for n in self.lanes}
            self.lane_spent = {n: 0 for n in self.lanes}
            self.lane_used = {n: set() for n in self.lanes}
        told: list[str] = []
        budget = self.budget
        batch = self.ask_next(told, LATE_STEPS - 2)
        if not batch:
            self.trace.append({'kind': 'late_ask', 'skipped': 'no property left to ask or no message sent'})
            return ''
        if self.budget != budget:
            told.append(f'budget now {self.budget}')
        number, question, answer = batch[0]
        self.trace.append({'kind': 'late_ask', 'q': question, 'a': answer[:200], 'told': told})
        if not told:
            return ''
        self.version += 1
        summary = f'Cairn asked the shopper one more question before checking out (one step):\nQ: {question}\nA: {answer}\nNew firm requirements from this answer: ' + '; '.join(told) + '. The cart was not checked out: check each line against them (search again with the new values where needed), fix the cart, then check out.'
        pointed = [need for _, need in self.refs if any((need in t for t in told))]
        if pointed:
            summary += ' These take their value from another listing: ' + ' | '.join(pointed) + '. Find that listing, open its page in full, and open every listing its page refers to; the last page gives the value.'
        searched = self.value_search([number])
        return summary + ('\n' + searched if searched else '')

    def search_template(self) -> tuple[str, dict[str, Any], str] | None:
        """Derives a reusable search call from past searches. It takes the most
        recent search whose query-named text field, or without such names a
        free text field that varied, held multi-word values and never a
        category label, contains letters. Base arguments keep enums and
        required fields, dropping optional texts that name a shelf or
        category; enums take the value most used with worded queries, and a
        browse-like mode is swapped for the sole query mode. Returns tool,
        base and query field, or None."""
        tool = self.roles.get('search')
        schema = self.schemas.get(tool or '') or {}
        props = schema.get('properties') or {}
        texts = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and ('enum' not in v)]
        named = [k for k in texts if re.search(QUERY_WORDS, _snake(k), re.I)]
        for args in reversed(self.searched):
            fields = [k for k in named or texts if isinstance(args.get(k), str) and re.search('[a-z]', args[k], re.I)]
            if not named:
                labels = {str(r.get(self.category_key()) or '').strip().lower() for r in self.rows.values()} - {''} if self.category_key() else set()
                fields = [k for k in fields if len({str(a.get(k)) for a in self.searched if a.get(k)}) >= 2 and any((len(str(a.get(k)).split()) >= 2 for a in self.searched)) and (not any((str(a.get(k) or '').strip().lower() in labels for a in self.searched)))]
            if fields and tool:
                field = fields[0]
                keep = {k: v for k, v in args.items() if k != field and (isinstance((props.get(k) or {}).get('enum'), list) or k in (schema.get('required') or []))}
                cat_key = self.category_key()
                shelves = {_words(item.shelf or '') for item in self.items} | {_words(item.name) for item in self.items}
                shelves |= {_words(str(row.get(cat_key) or '')) for row in self.rows.values()} if cat_key else set()
                keep = {k: v for k, v in keep.items() if k in (schema.get('required') or []) or not isinstance(v, str) or (_words(v) not in shelves and (not any(({w for w in _stem(v) if len(w) >= 4} & {w for w in _stem(s) if len(w) >= 4} for s in shelves if s))))}
                worded = [a for a in self.searched if isinstance(a.get(field), str) and re.search('[a-z]', a[field], re.I)]
                for k in list(keep):
                    if isinstance((props.get(k) or {}).get('enum'), list):
                        used = [_dump(a[k]) for a in worded if k in a]
                        if used:
                            best = max(used, key=used.count)
                            keep[k] = next((a[k] for a in worded if k in a and _dump(a[k]) == best))
                    options = (props.get(k) or {}).get('enum')
                    reads = [o for o in options if isinstance(o, str) and re.search(QUERY_WORDS, o, re.I)] if isinstance(options, list) else []
                    if len(reads) == 1 and isinstance(keep[k], str) and re.search('categor|browse|department|shelf|aisle', keep[k], re.I):
                        keep[k] = reads[0]
                return (tool, keep, field)
        return None

    def value_words(self, number: int) -> list[tuple[str, bool]]:
        """Lists an item's requested values that can serve as search words,
        each flagged by whether it came only from the shopper's own
        description. Page-pointer requirements give their resolved value
        when it is short and not a placeholder, and lower-bound requirements
        give their bound only when shopper-told. Values carrying negations,
        comparisons, ranges, or-choices or mentions of pages and listings
        are skipped, and the rest are returned as value and flag pairs."""
        out = []
        told = self.items[number - 1].told
        for n, need in self.needs_now():
            if n != number or ':' not in need:
                continue
            if need in [m for _, m in self.refs]:
                resolved = self.ref_need(need) or ''
                value = resolved.partition(':')[2].strip()
                if value and not value.startswith('as stated on') and len(value.split()) <= 4:
                    out.append((value, False))
                continue
            value = need.split(':', 1)[1].strip()
            edge = re.search(FLOOR, value, re.I)
            if edge:
                if need in told:
                    out.append((edge.group(1).strip(), True))
                continue
            if not value or re.search('\\b(?:not|no|other than|unlike|alongside|listing|page|shown|at most|at least|under|over|below|above|less|more|between|within|up to|or)\\b', value, re.I) or re.search('\\bno(?:thing|ne)\\b', value, re.I):
                continue
            out.append((value, need in told))
        return out

    def value_forms(self, number: int) -> dict[str, list[str]]:
        """Builds a map from each search value of an item to its alternative
        written forms. It first gathers which values are lower bounds in the
        item's requirements in force, so the form builder can treat those as
        minimums, then returns the forms for every value from the item's
        value words."""
        floors = set()
        for n, need in self.needs_now():
            edge = re.search(FLOOR, need.split(':', 1)[1].strip(), re.I) if n == number and ':' in need else None
            if edge:
                floors.add(edge.group(1).strip())
        return {value: _value_forms(value, value in floors) for value, _ in self.value_words(number)}

    def floor_values(self, number: int) -> set[str]:
        """Collects the lower-bound values stated in the requirements currently
        in force for one item. Each requirement with a colon has the floor
        pattern applied to its value part, and the captured bounds are
        returned as a set of trimmed strings."""
        return {edge.group(1).strip() for n, need in self.needs_now() if n == number and ':' in need for edge in [re.search(FLOOR, need.split(':', 1)[1].strip(), re.I)] if edge}

    def repick_after_drop(self, numbers: list[int]) -> str:
        """After a requirement is dropped, looks again for cheaper fits when
        the pick rule is cheapest, returning an empty string without a value
        template, with too few steps, or once the run is over. For each item
        the ceiling is its cheapest cart line, and up to two already-seen
        unread rows below it that fit the price rule are read first. Failing
        that, it runs one fresh search, pages on, and reads up to two
        cheaper unread rows. Returns a note per item."""
        plan = self.value_template()
        if not plan or self.brief.get('pick') != 'cheapest' or self.left() < self.tail() + 5 or self.finished:
            return ''
        tool, base, field = plan
        out: list[str] = []
        for number in numbers:
            values = [v for v, _ in self.value_words(number)]
            held = [self.price_of(i) for i in self.cart_ids() if self.item_of(i) == number and self.price_of(i) is not None]
            ceiling = min(held) if held else float('inf')
            wanted = [_value_words(v) for v in values]
            says = lambda i: sum((1 for w in wanted if w and _states(w, _value_words(_dump(self.rows.get(i) or {})))))
            seen_rows = sorted((i for i in self.item_ids(number) if i not in self.full and i not in self.cart_ids() and self.buyable(i) and self.price_of(i) is not None and self.price_of(i) < ceiling and self.price_fits(i, number)), key=lambda i: (-says(i), self.price_of(i), i))
            if seen_rows:
                read = self.fill_facts(seen_rows[:2], self.tail() + 3)
                self.trace.append({'kind': 'repick_after_drop', 'item': number, 'seen': seen_rows[:2]})
                if read:
                    out.append(f'item {number}: the best unread rows already seen below the cart line, read now (one step each):\n' + '\n'.join(read))
                    continue
            words = (self.narrow_best(number) if self.engine_or() is True else '') or ' '.join(values[:2] + [self.noun_of(number)]).strip()
            if not words or self.left() < self.tail() + 5:
                continue
            faults: list[str] = []
            args = _shape({**base, field: words}, self.schemas.get(tool), 'args', faults)
            reply = None if faults else self.act(tool, args)
            if reply is None or self.finished:
                break
            seen = reply.get('observation')
            self.observe(tool, seen)
            pages = self.value_pages(tool, args, seen, max(1, self.walk_room()) if self.window is not None else 1) if self.left() >= self.tail() + 5 else []
            found = [i for obs in [seen] + pages for i, _ in self.records_in(obs)]
            held = [self.price_of(i) for i in self.cart_ids() if self.item_of(i) == number and self.price_of(i) is not None]
            ceiling = min(held) if held else float('inf')
            cheaper = sorted({i for i in found if self.item_of(i) == number and i not in self.full and self.buyable(i) and (self.price_of(i) or float('inf')) < ceiling}, key=lambda i: (self.price_of(i) or 0.0, i))
            read = self.fill_facts(cheaper[:2], self.tail() + 3)
            self.trace.append({'kind': 'repick_after_drop', 'item': number, 'found': [words, len(found), cheaper[:2]]})
            out.append(f'item {number}: searched {words!r} (one step), ' + (f'{len(found)} rows; the cheapest unread ones below the cart line, read now:\n' + '\n'.join(read) if read else f'{len(found)} rows, none cheaper than the cart line left unread'))
        return '\n'.join(out)

    def value_template(self) -> tuple[str, dict[str, Any], str] | None:
        """Works out how to run a free-text search and returns the tool, fixed
        base arguments and text field, or None. It uses the plain search
        template when one exists; otherwise it prefers a tool and field
        named in the brief when they shape cleanly, else a single query-
        named string field. Enum parameters are set to the one option naming
        a query mode, or for required two-option enums to the option not
        used last, and ambiguous setups return None."""
        plan = self.search_template()
        tool = self.roles.get('search')
        if plan or not tool:
            return plan
        schema = self.schemas.get(tool) or {}
        props = schema.get('properties') or {}
        required = schema.get('required') or []
        told = self.brief.get('search_words') if isinstance(self.brief.get('search_words'), dict) else {}
        said, fixed = (told.get('field') if isinstance(told.get('field'), str) else None, told.get('args') if isinstance(told.get('args'), dict) else {})
        named_tool = told.get('tool') if isinstance(told.get('tool'), str) and told.get('tool') in self.schemas else tool
        spec = (self.schemas.get(named_tool) or {}).get('properties') or {}
        if said in spec and 'string' in _kinds(spec[said]) and 'enum' not in spec[said]:
            faults: list[str] = []
            base = _shape({**fixed, said: 'x'}, self.schemas.get(named_tool), 'args', faults)
            if not faults:
                base.pop(said, None)
                return (named_tool, base, said)
        named = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and 'enum' not in v and re.search(QUERY_WORDS, _snake(k), re.I)]
        last = self.searched[-1] if self.searched else {}
        enums = {k: v['enum'] for k, v in props.items() if isinstance(v, dict) and isinstance(v.get('enum'), list) and len(v['enum']) >= 2}
        modes = []
        for key, options in enums.items():
            reads = [o for o in options if isinstance(o, str) and re.search(QUERY_WORDS, o, re.I)]
            others = [o for o in options if o != last.get(key)]
            if len(reads) == 1:
                modes.append((key, reads[0]))
            elif key in required and len(options) == 2 and len(others) == 1:
                modes.append((key, others[0]))
        if len(named) != 1 or len(modes) > 1 or (enums and not modes):
            return None
        base = {k: last[k] for k in required if k in last and k != named[0]}
        base.update(modes)
        return (tool, base, named[0])

    def value_search(self, numbers: list[int]) -> str:
        """Searches the store for the values the shopper just gave, item by
        item, within a small step budget, and returns a summary note or an
        empty string. With an any-word engine or a flooded result it runs a
        narrow one-word sweep; otherwise it tries the joined values, then
        the set minus one stated value, lists matching buyable rows within
        budget and opens up to three. A told value that no listing states
        and whose search found nothing of the kind is dropped as unclear."""
        plan = self.value_template()
        if not plan or self.left() < self.tail() + VALUE_ROOM:
            return ''
        tool, base, field = plan
        seen: list[str] = []
        budget = min(8, self.left() - self.tail() - VALUE_KEEP)
        for number in numbers:
            pairs = self.value_words(number)
            item = self.items[number - 1]
            ranged, bounded = self.range_words(number)
            pairs = pairs + [(v, True) for v in ranged if v not in [p for p, _ in pairs]]
            values = [v for v, _ in pairs]
            fresh = [v for v, told in pairs if told] or (values if bounded else [])
            if not fresh or budget <= 2:
                continue
            if self.engine_or() is True:
                swept = self.narrow_sweep(number, max(budget, min(SWEEP_PROBES + 1 + -(-(self.window or 0) // max(1, self.per_page)), self.left() - self.tail() - VALUE_KEEP)))
                if swept:
                    seen.append(swept.strip())
                    budget = min(budget, self.left() - self.tail() - VALUE_KEEP)
                    continue
            lead = [v for v in fresh if len(v.split()) == 1 or re.fullmatch(AMOUNT, v, re.I)]
            values = lead + [v for v in values if v not in lead]
            stated = [i for i, v in enumerate(values) if v not in fresh]
            drop = stated[-1] if stated else 0
            tries = [values, values[:drop] + values[drop + 1:]] if len(values) > 1 else [[values[0], item.name], values] if lead else [values]
            kinded = False
            whole = True
            for words in tries[:2]:
                if not words:
                    continue
                faults: list[str] = []
                args = _shape({**base, field: ' '.join(words)}, self.schemas.get(tool), 'args', faults)
                if faults or self.finished:
                    break
                reply = self.act(tool, args)
                budget -= 1
                if reply is None:
                    break
                observation = reply.get('observation')
                self.observe(tool, observation)
                flood = self.paging(tool, observation)
                swept = self.narrow_sweep(number, max(budget, min(SWEEP_PROBES + 1 + -(-(self.window or 0) // max(1, self.per_page)), self.left() - self.tail() - VALUE_KEEP)), ' '.join(words)) if flood and self.flooded(flood[0]) else ''
                if swept:
                    seen.append(swept.strip())
                    budget = min(budget, self.left() - self.tail() - VALUE_KEEP)
                    kinded = True
                    break
                paged = self.value_pages(tool, args, observation, budget - 3) if self.brief.get('pick') == 'cheapest' else []
                listed = '' if paged else self.long_list(tool, args, observation)
                if listed:
                    seen.append(listed.strip()[:2400])
                budget -= len(paged)
                cat_key = self.category_key()
                found = list(dict.fromkeys([i for i, _ in self.records_in(observation)] + [i for page in paged for i, _ in self.records_in(page)]))
                kinded = kinded or any(((not cat_key) or self.owns(item, str((self.rows.get(i) or {}).get(cat_key) or '')) for i in found))
                counted = self.paging(tool, observation) if found else None
                whole = whole and (not found or (counted is not None and counted[0] <= len(found)))
                cap = self.budget if isinstance(self.budget, (int, float)) else None
                prices = [self.price_of(i) for i in found]
                if cap is not None and prices and all((p is not None and p > 10 * cap for p in prices)):
                    cap = None
                rows = [i for i in found if self.buyable(i) and (not cat_key or self.owns(item, str((self.rows.get(i) or {}).get(cat_key) or ''))) and (cap is None or (self.price_of(i) or 0) <= cap)]
                if self.brief.get('pick') == 'cheapest':
                    rows.sort(key=lambda i: self.price_of(i) if self.price_of(i) is not None else float('inf'))
                home = self.home_label(number)
                if cat_key and home:
                    rows.sort(key=lambda i: _words(str((self.rows.get(i) or {}).get(cat_key) or '')) != home)
                seen.append(f'{_dump(args.get(field))}: ' + (', '.join(rows[:6]) or 'no row of that kind'))
                if rows:
                    opened = self.fill_facts([i for i in rows if i not in self.full][:min(3, budget)], self.tail() + VALUE_KEEP)
                    budget -= len(opened)
                    if opened:
                        seen.append('opened: ' + ' | '.join(opened)[:2400])
                    break
            if not kinded and whole and len(fresh) == 1 and budget >= 1 and len(fresh[0].split()) >= 2 and not re.search('\\d', fresh[0].split()[0]):
                cut = self.frame_retry(number, fresh[0], [v for v in values if v != fresh[0]], plan)
                budget -= 1
                if cut:
                    seen.append(cut)
                    continue
            if not kinded and whole and len(fresh) == 1 and not any((self.value_seen(number, w) for w in re.findall('[a-z0-9]{3,}', fresh[0].lower()))):
                gone = [t for t in item.told if t.partition(':')[2].strip() == fresh[0]]
                if gone:
                    item.told = [t for t in item.told if t not in gone]
                    self.unclear += gone
                    self.trace.append({'kind': 'unclear_value', 'item': number, 'needs': gone})
                    seen.append(f'{fresh[0]!r}: no listing seen states it and its search found no listing of this kind, so the reply gave no usable value; it is not a requirement')
        if not seen:
            return ''
        self.trace.append({'kind': 'value_search', 'seen': [s[:200] for s in seen]})
        return "[Cairn searched each such item's requirement values together and read the first fitting-kind rows] " + '\n'.join(seen)

    def frame_retry(self, number: int, value: str, others: list[str], plan: tuple[str, dict[str, Any], str]) -> str:
        """Retries an item search when a told value seems to open with a
        framing word: it drops the value's first word and searches the rest
        after up to two other words. Returns an empty string if the call
        fails or no found row belongs to the item's category. Otherwise it
        rewrites matching told needs to the shortened value, bumps the data
        version, and returns a line with the query, up to six found ids and
        an explanation."""
        tool, base, field = plan
        item = self.items[number - 1]
        rest = ' '.join(value.split()[1:])
        faults: list[str] = []
        args = _shape({**base, field: ' '.join(others[:2] + [rest])}, self.schemas.get(tool), 'args', faults)
        reply = None if faults or self.finished else self.act(tool, args)
        if reply is None:
            return ''
        observation = reply.get('observation')
        self.observe(tool, observation)
        cat_key = self.category_key()
        found = [i for i, _ in self.records_in(observation) if not cat_key or self.owns(item, str((self.rows.get(i) or {}).get(cat_key) or ''))]
        self.trace.append({'kind': 'frame_retry', 'item': number, 'query': args.get(field), 'rows': len(found)})
        if not found:
            return ''
        for place, need in enumerate(list(item.told)):
            if need.partition(':')[2].strip() == value:
                item.told[place] = f"{need.partition(':')[0].strip()}: {rest}"
                self.version += 1
        return f"{_dump(args.get(field))}: {', '.join(found[:6])} (the told value is {rest!r}: {value.split()[0]!r} was the reply's framing)"

    def spacing_hint(self, name: str, args: dict[str, Any], observation: Any) -> str:
        """When a value search returns no rows and no error, looks in the query
        for a number followed by a short unit, written either spaced or
        joined. Returns a hint that the store may write it the other way,
        with the query rewritten using the swapped spacing, or an empty
        string when the plan does not match or no such number appears."""
        plan = self.value_template()
        text = args.get(plan[2]) if plan and plan[0] == name else None
        if not isinstance(text, str) or self.records_in(observation) or (isinstance(observation, dict) and observation.get('error')):
            return ''
        spaced = re.search('\\b(\\d+(?:\\.\\d+)?)\\s+([a-z]{1,4})\\b', text, re.I)
        joined = None if spaced else re.search('\\b(\\d+(?:\\.\\d+)?)([a-z]{1,4})\\b', text, re.I)
        found = spaced or joined
        if not found:
            return ''
        other = found.group(1) + ('' if spaced else ' ') + found.group(2)
        again = text[:found.start()] + other + text[found.end():]
        return f"\n[Cairn] No row: the store may write {found.group(0)!r} as {other!r}. Try {again!r}."

    def range_words(self, number: int) -> tuple[list[str], bool]:
        """Collects, for one item, the told requirement values that state a
        range or a bound, skipping pointer needs, dropped needs and floor
        values. A value is returned for direct searching when its text
        appears verbatim in a read fact block or when it is a numeric span
        without a bound word; other bounded values only set the flag.
        Returns the list and whether any bounded value was held back."""
        item = self.items[number - 1]
        pointers = {n for _, n in self.refs}
        written: set[str] = set()
        for record in self.full.values():
            for value in (_fact_block(record) or {}).values():
                text = ' '.join(str(value).lower().split())
                written |= {text} | {' '.join(p.split()) for p in re.split('[,/;|]', text) if p.strip()}
        out: list[str] = []
        bounded = False
        for need in item.told:
            if need in pointers or need in item.dropped or ':' not in need:
                continue
            value = need.partition(':')[2].strip()
            span = _span(value)
            bound = re.search('\\b(?:' + BOUND + ')\\b', value, re.I)
            if not value or re.search(FLOOR, value, re.I) or not (bound or (span and span[0] != span[1])):
                continue
            if ' '.join(value.lower().split()) in written or (span and span[0] != span[1] and not bound):
                out.append(value)
            else:
                bounded = True
        return (out, bounded)

    def value_seen(self, number: int, value: str) -> bool:
        """Checks whether a value has been seen on any stored listing of an
        item. It gathers value words from every text in the full and row
        records of the item's listings and tests whether the wanted words
        are stated there. A value with no value words counts as seen."""
        want = _value_words(value)
        if not want:
            return True
        words: set[str] = set()
        for ident in self.item_ids(number):
            stack = [self.full.get(ident) or {}, self.rows.get(ident) or {}]
            while stack:
                node = stack.pop()
                if isinstance(node, dict):
                    stack += list(node.values())
                elif isinstance(node, list):
                    stack += node
                elif isinstance(node, str):
                    words |= _value_words(node)
        return _states(want, words)

    def long_list(self, name: str, args: dict[str, Any], observation: Any) -> str:
        """For cheapest picks, catches a first-page search that matched more
        listings than the store lets one page through or the steps left can
        read. It then lists the item's category under a price cap of one
        below the cheapest cart or candidate price, or the budget, halving
        that cap up to twice while results stay too many. Returns an empty
        string when the rule differs, steps are short, no cap template or
        owning item exists, or that label and cap were already walked;
        otherwise a note with the rows."""
        if self.brief.get('pick') != 'cheapest' or self.finished or self.left() <= self.tail() + 6:
            return ''
        plan = self.paging(name, observation)
        if not plan:
            return ''
        count, shown, param, value = plan
        given = args.get(param)
        if value is None or count <= shown or not shown or (given not in (None, 0, 1) if isinstance(given, int) and not isinstance(given, bool) else bool(str(given or '').strip())):
            return ''
        spec = ((self.schemas.get(name) or {}).get('properties') or {}).get(param) or {}
        top = spec.get('maximum') if isinstance(spec, dict) else None
        reach = top + shown if isinstance(top, (int, float)) and not isinstance(top, bool) else None
        pages = -(-(count - shown) // shown)
        if not ((reach is not None and count > reach) or pages > max(2, self.left() - self.tail() - 8)):
            return ''
        if dict(args) not in self.searched:
            self.searched = (self.searched + [dict(args)])[-8:]
        cap = self.cap_template()
        cat_key = self.category_key()
        if not cap or not cat_key:
            return ''
        tool, base, shelf, key = cap
        if key in args:
            return ''
        owners = [self.owner_of(str(r.get(cat_key) or '')) for _, r in self.records_in(observation)]
        owners = [o for o in owners if o]
        number = max(set(owners), key=owners.count) if owners else (1 if len(self.items) == 1 else 0)
        if not number:
            return ''
        labels = [str(r.get(cat_key) or '') for r in self.rows.values() if self.owner_of(str(r.get(cat_key) or '')) == number and str(r.get(cat_key) or '').strip()]
        if not labels:
            return ''
        label = max(set(labels), key=labels.count)
        prices = [self.price_of(i) for i in self.cart_ids() if self.item_of(i) == number] + [self.price_of(i) for i in self.candidates(number)]
        prices = [p for p in prices if p is not None]
        limit = min(prices) - 1 if prices else self.budget
        if not isinstance(limit, (int, float)) or limit < 1:
            return ''
        limit = int(limit)
        mark = (_words(label), limit)
        self.long_queries[self.call_mark(name, {k: v for k, v in args.items() if k != param})] = (param, count)
        if mark in self.long_walked:
            return ''
        self.long_walked.add(mark)
        faults: list[str] = []
        call = _shape({**base, shelf: label, key: limit}, self.schemas.get(tool), 'args', faults)
        reply = None if faults else self.act(tool, call)
        if reply is None:
            return ''
        seen = reply.get('observation')
        self.observe(tool, seen)
        texts = [self.show(seen)]
        more = self.paging(tool, seen)
        for _ in range(2):
            if not more or more[0] <= VALUE_WALK * more[1] or limit < 4 or self.left() <= self.tail() + 8 or self.finished:
                break
            limit //= 2
            call = _shape({**call, key: limit}, self.schemas.get(tool), 'args', faults)
            reply = None if faults else self.act(tool, call)
            if reply is None:
                break
            seen = reply.get('observation')
            self.observe(tool, seen)
            texts.append(self.show(seen))
            more = self.paging(tool, seen)
        if more and more[3] is not None and more[0] <= VALUE_WALK * more[1]:
            texts += [self.show(page) for page in self.read_on(tool, call, more, self.tail() + 6)]
        self.trace.append({'kind': 'long_list', 'count': count, 'limit': f'{label} <= {limit}'})
        why = 'the store lets a search page through' if reach is not None and count > reach else 'the steps left can read'
        return f"\n[Cairn] That search matched {count} listings in no price order, more than {why}, so it cannot show the cheapest fit. Cairn listed the item's category priced at or below {limit:g} instead (one step a page); open the rows here that may meet the requirements:\n" + '\n'.join(texts)

    def value_pages(self, tool: str, args: dict[str, Any], observation: Any, room: int) -> list[Any]:
        """Pages through the rest of a search and returns the extra
        observations. The reach is the full count, or the known result
        window when the count exceeds it or search matches any word. It
        returns nothing without paging info, room or a next-page value, or
        when the pages needed exceed the room or a small walk cap; each page
        is shaped, sent and observed, stopping at faults, finish, a failed
        call or a missing next value."""
        plan = self.paging(tool, observation)
        if not plan or room < 1:
            return []
        count, shown, param, value = plan
        whole = self.window is not None and (count <= self.window or self.engine_or() is True)
        reach = min(count, self.window) if whole and self.window is not None else count
        if self.window is not None and count > self.window and not whole:
            whole, reach = (True, self.window)
        pages = -(-(reach - shown) // max(1, shown))
        if value is None or reach <= shown or pages > (room if whole else min(room, VALUE_WALK)):
            return []
        out: list[Any] = []
        for _ in range(pages):
            faults: list[str] = []
            call = _shape({**args, param: value}, self.schemas.get(tool), 'args', faults)
            if faults or self.finished:
                break
            reply = self.act(tool, call)
            if reply is None:
                break
            seen = reply.get('observation')
            self.observe(tool, seen)
            out.append(seen)
            after = self.paging(tool, seen)
            value = after[3] if after else None
            if value is None:
                break
        self.trace.append({'kind': 'value_pages', 'count': count, 'read': len(out)})
        return out

    def home_label(self, number: int) -> str:
        """Finds the category label that best names an item's shelf in the
        store. It looks first in full records, then in all rows, counting
        category labels the item owns; it returns the item's shelf or name
        when that matches a counted label, else the most frequent label.
        Returns an empty string when there is no category field or no owned
        label."""
        cat_key = self.category_key()
        if not cat_key:
            return ''
        item = self.items[number - 1]
        for pool in (self.full, self.rows):
            counts: dict[str, int] = {}
            for record in pool.values():
                label = str(record.get(cat_key) or '')
                if label and self.owns(item, label):
                    counts[_words(label)] = counts.get(_words(label), 0) + 1
            for name in (item.shelf, item.name):
                if _words(name) in counts:
                    return _words(name)
            if counts:
                return max(counts, key=lambda label: counts[label])
        return ''

    def main_item(self) -> int:
        """Picks which item a shared price bound mainly applies to. Returns 0
        for a single-item task; otherwise the item number most often named
        as the main target of a bound, with ties going to the lower number,
        or item 1 when no bound names a valid one."""
        if len(self.items) < 2:
            return 0
        targets = [main for _, main in self.bound if 1 <= main <= len(self.items)]
        if targets:
            return max(sorted(set(targets)), key=targets.count)
        return 1

    def lane_unasked(self, number: int) -> list[str]:
        """Returns an item's queued lane labels, the property names waiting to
        be asked about, that have not yet been used in a question and that
        the shopper has not already told about. Labels are compared in word-
        normalised form, and the item's used set is created empty on first
        access."""
        used = self.lane_used.setdefault(number, set())
        return [label for label in self.lanes.get(number) or [] if _words(label) not in used and not self.told_about(number, label)]

    def groups_for(self, free: int) -> list[list[int]]:
        """Splits the items that have question lanes into as many groups as
        there are free message slots, planned order first. Returns an empty
        list when no slot is free or every item can have its own slot;
        otherwise group sizes are spread evenly, with earlier groups taking
        any extra."""
        numbers = [n for n in self.plan_order if n in self.lanes] + [n for n in self.lanes if n not in self.plan_order]
        numbers = [n for n in numbers if self.lanes.get(n)]
        if free <= 0 or len(numbers) <= free:
            return []
        out: list[list[int]] = []
        start = 0
        for slot in range(free):
            size = (len(numbers) - start + (free - slot) - 1) // (free - slot)
            out.append(numbers[start:start + size])
            start += size
        return out

    def ask_group(self, group: list[int], told: list[str], floor: int=6) -> list[tuple[int, str, str]]:
        """Sends one question covering open property labels for a group of
        items and returns the sent batch, or an empty list. One item uses
        the fitted single-item ask; several get a combined question,
        shrinking labels per item and then dropping items until the ask tool
        carries the text whole. The reply is heard and recorded, answered
        items are settled, a crowded reply with no answer turns list asking
        off, and an unanswered first label is marked used."""
        share = self.list_now() if len(group) == 1 else LAST_LABELS
        parts: list[tuple[int, list[str]]] = []
        for number in group:
            left = [label for label in self.lanes.get(number) or [] if _words(label) not in self.lane_used.setdefault(number, set()) and (not self.told_about(number, label))]
            if left:
                parts.append((number, left[:share]))
        if not parts:
            return []
        if len(parts) == 1:
            number, labels = parts[0]
            fitted, text = self.fit_ask(number, labels, False)
            if not fitted:
                return []
            batch = self.send([(number, labels[0], text)], floor)
            if batch:
                self.finish_ask(number, fitted, False, batch, told)
            return batch
        text = ''
        while True:
            for size in range(share, 0, -1):
                pieces = [f"{', '.join(labels[:size][:-1])} or {labels[:size][-1]}" if len(labels[:size]) >= 2 else labels[0] for _, labels in parts]
                text = ', and '.join((f'what {piece} for the {self.item_said(number)}' for piece, (number, _) in zip(pieces, parts)))
                text = 'W' + text[1:].replace(' for the ', ' would you like for the ', 1) + '?'
                args = self.message_args(text)
                if args and _says(args, text):
                    parts = [(number, labels[:size]) for number, labels in parts]
                    break
            else:
                parts = parts[:-1]
                if not parts:
                    return []
                continue
            break
        first = parts[0][0]
        batch = self.send([(first, parts[0][1][0], text)], floor)
        if not batch:
            return []
        for number, _ in parts:
            self.lane_spent[number] = self.lane_spent.get(number, 0) + 1
        self.list_asks += 1
        had = [len(item.told) for item in self.items]
        heard = self.hear([(0, text, batch[0][2])], (LIGHT, HEAVY), sum((len(labels) for _, labels in parts)), tuple((l for _, ls in parts for l in ls)))
        heard.pop('free', None)
        self.take_heard(heard, told)
        answered = False
        for number, labels in parts:
            new = self.items[number - 1].told[had[number - 1]:]
            if new:
                answered = True
                self.lane_found[number] = self.lane_found.get(number, 0) + 1
                self.settle(number, labels, False, list(new), False)
        crowded = any((_count(x) == 1 for x in _items(heard.get('crowded'))))
        if crowded and not answered:
            self.listing = False
            self.trace.append({'kind': 'lists_off', 'item': first})
            self.lists_refused()
            return batch
        self.heard_lists += [(number, list(labels)) for number, labels in parts]
        if not answered:
            self.lane_used.setdefault(first, set()).add(_words(parts[0][1][0]))
        self.trace.append({'kind': 'mixed_ask', 'parts': parts, 'answered': answered})
        return batch

    def finish_ask(self, number: int, labels: list[str], shown: bool, batch: list[tuple[int, str, str]], told: list[str]) -> None:
        """Records the result of one shopper question for an item. It bumps
        that lane's spend and the list-question count, parses the reply into
        heard needs (dropping the free-text part when several labels were
        asked) and adds them to the items. Each item that gained needs has
        its lane hit count raised, and the lane is then settled with the new
        needs and whether the reply flagged crowding."""
        self.lane_spent[number] = self.lane_spent.get(number, 0) + 1
        self.list_asks += 1
        had = [len(item.told) for item in self.items]
        heard = self.hear(batch, (LIGHT, HEAVY), len(labels), tuple(labels))
        if len(labels) > 1:
            heard.pop('free', None)
        self.take_heard(heard, told)
        new = [need for item, size in zip(self.items, had) for need in item.told[size:]]
        for n, (item, size) in enumerate(zip(self.items, had), 1):
            if len(item.told) > size:
                self.lane_found[n] = self.lane_found.get(n, 0) + 1
        crowded = any((_count(x) == 1 for x in _items(heard.get('crowded'))))
        self.settle(number, labels, shown, new, crowded)

    def spare_due(self) -> bool:
        """Tells whether the reserved spare message should be spent now. True
        only when a reserve exists, at most one message is still free, some
        process step needs shopper approval, and every item's question lane
        has already turned up at least one requirement."""
        if self.reserve <= 0 or self.msgs_free() > 1 or not any((p.get('okay') for p in self.process)):
            return False
        return all((self.lane_found.get(n, 0) > 0 for n in range(1, len(self.items) + 1)))

    def okay_stands(self) -> bool:
        """Reports whether an earlier shopper approval still covers the cart
        once all messages are used. True only when an approval was recorded,
        no messages remain, the current cart mark was approved, no cart line
        is sold out and no line breaks the budget."""
        if not self.okayed or self.msg_used < self.msg_limit:
            return False
        return self.cart_mark() in self.okay_seen and not any((self.sold_out(i) for i in self.cart_ids())) and not self.over_lines()

    def okay_kept(self, name: str, args: dict[str, Any]) -> bool:
        """Checks, at a buy call, whether an earlier approval still holds for
        the current cart. It returns False for any call that is not a buy.
        Otherwise it restores the saved approval state; if that approval no
        longer stands it returns False, and if it does it rereads the offers
        and returns whether the approval still stands afterwards, logging
        the result with the cart."""
        if not self.is_buy(name, args):
            return False
        self.okay_restore()
        if not self.okay_stands():
            return False
        self.reread_offers()
        kept = self.okay_stands()
        self.trace.append({'kind': 'okay_kept', 'kept': kept, 'cart': self.cart_ids()})
        return kept

    def okay_restore(self) -> None:
        """Puts the cart back to the last approved contents when messages are
        used up and the current cart was never approved. It runs once and
        bails if the approved lines are not all buyable, prices are missing
        under a budget, or the approved cart breaks the budget per line or
        in total depending on the budget scope. It also needs steps for the
        cart calls plus two; each call is shaped, sent, noted and observed,
        stopping on failure or finish."""
        cart = self.roles.get('cart')
        if not self.okayed or not cart or self.okay_back or self.msg_used < self.msg_limit or self.cart_mark() in self.okay_seen:
            return
        mark, lines = self.okayed
        if not lines or not all((self.buyable(i) for i in lines)):
            return
        prices = {i: self.price_of(i) for i in lines}
        if isinstance(self.budget, (int, float)) and any((p is None for p in prices.values())):
            return
        each = self.brief.get('budget_scope') == 'each'
        cost = [p * (1 if each else n) for i, n in lines.items() for p in [prices[i] or 0.0]]
        if isinstance(self.budget, (int, float)) and (max(cost, default=0.0) if each else sum(cost)) > self.budget + 1e-09:
            return
        calls = self.cart_calls(dict(lines), [i for i in self.cart_ids() if i not in lines])
        if not calls or len(calls) + 2 > self.left():
            return
        self.okay_back = True
        for args in calls:
            faults: list[str] = []
            args = _shape(args, self.schemas.get(cart), 'args', faults)
            reply = None if faults else self.act(cart, args)
            if reply is None or self.finished:
                return
            self.note_cart(cart, args)
            self.observe(cart, reply.get('observation'))
        self.trace.append({'kind': 'okay_restored', 'cart': mark, 'now': self.cart_mark()})

    def cart_moves(self, name: str, args: dict[str, Any]) -> bool:
        """Predicts whether a cart tool call would change the cart, without
        keeping any effect. It saves the cart lines and touch markers,
        applies the call to the local cart model, compares the cart
        fingerprint before and after, then puts the saved state back.
        Returns True when the fingerprint differs."""
        saved = (dict(self.cart_lines), self.cart_touched, self.cart_at)
        before = self.cart_mark()
        self.note_cart(name, args)
        after = self.cart_mark()
        self.cart_lines, self.cart_touched, self.cart_at = saved
        return after != before

    def kind_carrier(self, ident: str, prop: str) -> str | None:
        """Finds another listing of the same item whose attributes include a
        key matching the given property, as proof that the attribute exists
        for that kind. The first two such listings are cached per property,
        item and number of read records. Returns the first one that is not
        the given listing, or None."""
        number = self.item_of(ident)
        mark = (_words(prop), number, len(self.full))
        if mark not in self.carried_seen:
            self.carried_seen[mark] = [i for i in self.item_ids(number) if any((_key_rank(prop, k) for k in _fact_block(self.full.get(i) or {}) or {}))][:2] if number else []
        return next((i for i in self.carried_seen[mark] if i != ident), None)

    def list_cap(self) -> int:
        """Returns how many option labels one listing-style question may carry.
        A task with a single item gets the larger list size, while a task
        with several items uses the smaller mixed size so each question
        stays short enough for the shopper."""
        return LIST_SIZE if len(self.items) == 1 else LIST_MIXED

    def list_now(self, number: int=0) -> int:
        """Chooses how many labels the next question should list. Without
        listing mode it is always one. When at least two messages are free,
        a first ask on an untouched item, or the very first list ask with
        only one active lane, uses the probe size; later asks grow by a
        ladder step from the widest size that worked, capped at the reach
        limit. With one message left it goes straight to the reach limit."""
        if not self.listing:
            return 1
        if number and not self.lane_spent.get(number, 0) and self.msgs_free() >= 2:
            return PROBE_LABELS
        if self.list_asks == 0 and self.msgs_free() >= 2 and sum((1 for n in self.lanes if self.lanes.get(n))) == 1:
            return PROBE_LABELS
        if self.msgs_free() >= 2:
            return min(LIST_REACH, max(self.wide_ok, PROBE_LABELS) + LADDER_STEP)
        return LIST_REACH

    def next_ask(self, lanes: dict[int, list[str]], found: dict[int, int], spent: dict[int, int], used: dict[int, set[str]]) -> tuple[int, list[str]]:
        """Chooses which item to question the shopper about next and which
        labels to ask. Items with nothing found yet come first, then those
        asked least, then plan order, reversed for items already asked. For
        each it keeps labels not used, not already told about and not naming
        another item. Returns the item number with a batch sized for list
        mode or a single label, or zero and an empty list when nothing is
        left."""
        first = {n: i for i, n in enumerate(self.plan_order)}
        scarce = self.msg_limit <= SCARCE_MESSAGES and (not self.listing)
        order = lambda n: first.get(n, len(first) + n)
        for number in sorted(lanes, key=lambda n: (found.get(n, 0) > 0, spent.get(n, 0) if len(lanes) > 1 or not scarce else 0, -order(n) if spent.get(n, 0) else order(n))):
            left = [label for label in lanes[number] if _words(label) not in used[number] and (not self.told_about(number, label)) and not self.names_other(number, label)]
            if left:
                return (number, left[:self.list_now(number) if self.listing else 1])
        return (0, [])

    def names_other(self, number: int, label: str) -> bool:
        """Tells whether a label really names a different item of the request.
        It returns True when the label's normalised words equal another
        item's name, appear as one word of that name, or equal that item's
        shelf, ignoring the item with the given number. An empty label never
        counts."""
        mine = _words(label)
        return bool(mine) and any((mine == _words(other.name) or mine in _words(other.name).split() or mine == _words(other.shelf or '-') for k, other in enumerate(self.items, 1) if k != number))

    def told_about(self, number: int, label: str) -> bool:
        """Returns True when the shopper has already told something about a
        label for an item. A told need matches when its property name, the
        part before the first colon, matches the label in spelled form or is
        a word-by-word abbreviation of it."""
        mine = _spelled(label)
        return any((_names(mine, _spelled(t.split(':', 1)[0])) or _short_form(label, t.split(':', 1)[0]) for t in self.items[number - 1].told))

    def look_alikes(self, number: int, label: str) -> list[str]:
        """Finds fact keys in an item's read listings that may be other names
        for a given label. Each other key scores on rare label words it
        shares, long words related by prefix, and value roots shared with
        the label's own key, weighted three, two and up to three. Returns
        the top few names by score, then first-seen order."""
        mine = _words(label)
        seen: dict[str, set[str]] = {}
        for ident in self.item_ids(number):
            for key, value in (_fact_block(self.full.get(ident) or {}) or {}).items():
                seen.setdefault(_words(key), set()).update((w for w in _roots(str(value)) if len(w) > 1))
        counts: dict[str, int] = {}
        for name in seen:
            for word in set(name.split()):
                counts[word] = counts.get(word, 0) + 1
        plain = {w for w in mine.split() if counts.get(w, 0) <= 2}
        scored = []
        for order, (name, values) in enumerate(seen.items()):
            if name != mine and name:
                shared = plain & set(name.split())
                near = {w for w in plain for x in name.split() if w != x and min(len(w), len(x)) >= 4 and (x.startswith(w) or w.startswith(x))}
                common = seen.get(mine, set()) & values
                if shared or near or common:
                    scored.append((-(3 * len(shared) + 2 * len(near) + min(len(common), 3)), order, name))
        return [name for _, _, name in sorted(scored)[:LOOK_ALIKES]]

    def wider_key(self, label: str, key: str) -> bool:
        """Tests whether a field key is a longer, more specific form of a
        label. Every word of the label must match some word of the key
        exactly or by a shared prefix when both words have at least four
        letters, and the key must have more words than the label. Returns
        False for an empty label."""
        mine, theirs = (_words(label).split(), _words(key).split())
        near = lambda w, x: w == x or (min(len(w), len(x)) >= 4 and (x.startswith(w) or w.startswith(x)))
        return bool(mine) and len(theirs) > len(mine) and all((any((near(w, x) for x in theirs)) for w in mine))

    def ask_text(self, number: int, labels: list[str], shown: bool=False) -> str:
        """Writes the question text for one or more labels of an item. Two or
        more labels give one question listing them joined by or; a single
        label with known look-alikes to set apart asks which is wanted apart
        from those; otherwise it defers to the general question builder,
        passing sample values only when shown is set."""
        if len(labels) >= 2:
            return f"What {', '.join(labels[:-1])} or {labels[-1]} would you like for the {self.item_said(number)}?"
        alike = self.apart.get(labels[0], {}).get(number)
        if alike:
            return f"Apart from the {' and the '.join(alike)}, which {labels[0]} would you like for the {self.item_said(number)}?"
        return self.question(number, labels[0], self.samples(number, labels[0]) if shown else None)

    def fit_ask(self, number: int, labels: list[str], shown: bool) -> tuple[list[str], str]:
        """Finds the largest batch of labels whose question can be sent as one
        message. Starting with all labels and shrinking by one, it builds
        the question text, turns it into message arguments, and keeps the
        first batch whose arguments still carry the whole text. Returns that
        batch and its text, or an empty list and empty string when none
        fits."""
        for size in range(len(labels), 0, -1):
            text = self.ask_text(number, labels[:size], shown)
            args = self.message_args(text)
            if args and _says(args, text):
                return (labels[:size], text)
        return ([], '')

    def ask_next(self, told: list[str], floor: int=6) -> list[tuple[int, str, str]]:
        """Sends the next single question and returns the sent batch, or an
        empty list. Pending follow-ups that are already answered are pruned,
        then the next follow-up or the next planned lane label set is taken.
        When the question does not fit the length limit, it retries without
        the shown form and otherwise marks that label used and tries again,
        up to the list size. A fitted question is sent with a step floor and
        its answer is processed."""
        for _ in range(LIST_SIZE):
            self.follow_up = [f for f in self.follow_up if not self.told_about(f[0], f[1][0])]
            if self.follow_up:
                number, labels, shown = self.follow_up.pop(0)
            else:
                number, labels = self.next_ask(self.lanes, self.lane_found, self.lane_spent, self.lane_used)
                shown = False
            if not labels:
                return []
            fitted, text = self.fit_ask(number, labels, shown)
            if not fitted and shown:
                fitted, text = self.fit_ask(number, labels, False)
            if fitted:
                break
            self.lane_used.setdefault(number, set()).add(_words(labels[0]))
            self.trace.append({'kind': 'ask_too_long', 'item': number, 'label': labels[0]})
        else:
            return []
        labels = fitted
        batch = self.send([(number, labels[0], text)], floor)
        if not batch:
            return []
        self.finish_ask(number, labels, shown, batch, told)
        return batch

    def settle(self, number: int, labels: list[str], shown: bool, new: list[str], crowded: bool) -> None:
        """Updates question lanes after the shopper answers a question about
        labels. A single-label ask is marked used; a crowded reply turns
        list mode off, and with no new need it may queue a name-parts
        follow-up or a question telling look-alike labels apart. A crowded
        multi-label reply with no new need also turns lists off and queues
        the first unasked label. Otherwise it finds the label the answer
        matched, marks labels up to it as used, and reorders the lane with a
        fallback order on a miss."""
        used = self.lane_used.setdefault(number, set())
        if not crowded and len(labels) > self.wide_ok:
            self.wide_ok = len(labels)
        if len(labels) == 1:
            used.add(_words(labels[0]))
            if crowded and self.listing:
                self.listing = False
                self.trace.append({'kind': 'lists_off', 'item': number})
                self.lists_refused()
            if new or not crowded:
                return
            if self.msg_limit <= SCARCE_MESSAGES and any((self.lanes.get(n) and not self.lane_spent.get(n, 0) for n in self.lanes if n != number)):
                return
            if number not in self.one_product and self.name_parts(number):
                self.one_product.add(number)
                self.trace.append({'kind': 'one_product', 'item': number, 'said': self.item_said(number)})
                self.follow_up.insert(0, (number, labels, shown))
                return
            if not self.apart:
                alike = self.look_alikes(number, labels[0])
                if alike:
                    ask = list(labels)
                    wider = [a for a in alike if self.wider_key(labels[0], a)]
                    if wider:
                        lane = [_words(x) for x in self.lanes.get(number) or []]
                        same = set(_words(labels[0]).split())
                        pick = min(wider, key=lambda a: (not same <= set(_words(a).split()), lane.index(_words(a)) if _words(a) in lane else len(lane), alike.index(a)))
                        alike = [labels[0]] + [a for a in alike if a != pick]
                        ask = [pick]
                    self.apart.setdefault(ask[0], {})[number] = alike
                    self.trace.append({'kind': 'apart', 'item': number, 'label': ask[0], 'from': alike})
                    self.follow_up.insert(0, (number, ask, False))
            return
        if crowded and not new:
            self.listing = False
            self.trace.append({'kind': 'lists_off', 'item': number})
            self.lists_refused()
            lead = [label for label in labels if _words(label) not in used and not self.told_about(number, label)]
            unasked = self.msg_limit <= SCARCE_MESSAGES and any((self.lanes.get(n) and not self.lane_spent.get(n, 0) for n in self.lanes if n != number))
            if lead and not unasked:
                self.follow_up.insert(0, (number, lead[:1], False))
            return
        self.heard_lists.append((number, list(labels)))
        said = new or [need for n, need in self.restated if n == number]
        hit = self.answered_label(labels, said) if said else -1
        if said and hit < 0:
            hit = self.twin_label(number, labels, said)
        ahead = labels[hit + 1:] if hit >= 0 else labels[1:LIST_SIZE // 2][::-1] + labels[LIST_SIZE // 2:]
        back = self.pair_held.get(number)
        if hit >= 0 and back in ahead:
            ahead = [back] + [label for label in ahead if label != back]
            self.pair_held.pop(number, None)
        used.update((_words(label) for label in labels[:max(hit, 0) + 1]))
        rest = [label for label in self.lanes.get(number) or [] if label not in labels]
        self.lane_misses[number] = 0 if hit >= 0 else self.lane_misses.get(number, 0) + 1
        if hit < 0 and len(labels) == 2:
            self.lanes[number] = rest[:PAIR_BACK] + ahead + rest[PAIR_BACK:]
            self.pair_held[number] = labels[1]
        elif hit < 0 and self.list_asks == 1 and 2 < len(labels) <= PROBE_LABELS:
            self.lanes[number] = rest[:PROBE_FRESH] + labels[1:][::-1] + rest[PROBE_FRESH:]
        else:
            self.lanes[number] = ahead + rest
        self.trace.append({'kind': 'list_settled', 'item': number, 'done': labels[:hit + 1], 'next': ahead[:4]})

    def lists_refused(self) -> None:
        """Handles a shopper who will not answer list-style questions. Every
        label in the pending heard lists is marked as used for its item so
        it is not asked again, up to sixteen of these settled labels are
        traced, and the pending list is cleared."""
        settled = [label for number, labels in self.heard_lists for label in labels]
        for number, labels in self.heard_lists:
            self.lane_used.setdefault(number, set()).update((_words(label) for label in labels))
        if settled:
            self.trace.append({'kind': 'lists_refused', 'settled': settled[:16]})
        self.heard_lists = []

    def answered_label(self, labels: list[str], new: list[str]) -> int:
        """Works out which asked label the new told needs answer and returns
        the lowest such label index, or -1. Each need is scored against each
        label by shared spelled words at double weight plus near prefix
        matches of four or more letters; if every score is zero it falls
        back to overlap between the value's roots and values seen under that
        label in the key table."""
        seen: dict[str, set[str]] = {}
        for _, key, _, values in self.key_table():
            seen.setdefault(_words(key), set()).update((w for v in values for w in _roots(v)))
        hits = []
        for need in new:
            prop, _, value = need.partition(':')
            near = lambda a, b: sum((1 for w in a for x in b if w != x and min(len(w), len(x)) >= 4 and (x.startswith(w) or w.startswith(x))))
            scores = [2 * len(_spelled(label) & _spelled(prop)) + near(_spelled(prop), _spelled(label)) for label in labels]
            if max(scores, default=0) == 0:
                scores = [len(seen.get(_words(label), set()) & _roots(value)) for label in labels]
            if max(scores, default=0) > 0:
                hits.append(scores.index(max(scores)))
        return min(hits) if hits else -1

    def lane_keys(self, number: int, table: list[tuple[str, str, int, list[str]]]) -> list[str]:
        """Orders the attribute keys that could be asked about for one item.
        Key-table rows owned by the item, or all rows when there is one item
        and none owned, are sorted by how many listings carry the key,
        mostly-measured values later, then by variety. Keys already settled
        by the request are dropped; property-like keys come first, catch-all
        keys after them and non-property keys last."""
        item = self.items[number - 1]
        settled = [_stem(m.split(':', 1)[0]) for m in item.musts]
        rows = [(label, key, carried, len(values)) for label, key, carried, values in table if self.owner_of(label) == number]
        measured = {key: sum((1 for v in values if re.match('^\\s*[\\d.,/x -]+\\s*[a-z]{0,6}\\s*$', v))) * 2 > len(values) for _, key, _, values in table}
        if len(self.items) == 1 and (not rows):
            rows = [(label, key, carried, len(values)) for label, key, carried, values in table]
        rows.sort(key=lambda r: (-r[2], measured.get(r[1], False), -r[3]))
        every = [key for _, key, _, _ in rows if not any((_names(prop, _stem(key)) for prop in settled))]
        keys = [key for key in every if not re.search(NOT_PROPERTY, key) or re.search('\\w[ _]models?\\b', key)]
        return [key for key in keys if not re.search(CATCH_ALL, key)] + [key for key in keys if re.search(CATCH_ALL, key)] + [key for key in every if key not in keys]

    def adopt_labels(self) -> None:
        """Assigns category labels that no item claims to the one item left
        without a label. It only works with two or more items and a known
        category field. After refreshing part shelves, it collects category
        values of fully read listings, finds labels with no owner, and when
        exactly one item owns no label it adopts those strays for that item,
        skipping labels that clearly belong elsewhere."""
        cat_key = self.category_key()
        if len(self.items) < 2 or not cat_key:
            return
        self.part_shelves()
        labels = {str(record.get(cat_key) or '') for record in self.full.values()} - {''}
        strays = [label for label in labels if not self.owner_of(label)]
        orphans = [n for n in range(1, len(self.items) + 1) if not any((self.owner_of(label) == n and label not in self.adopted for label in labels))]
        strays = [label for label in strays if len(orphans) == 1 and not self.foreign(_words(label), self.items[orphans[0] - 1])]
        if strays and len(orphans) == 1:
            self.adopted.update({label: orphans[0] for label in strays})
            self.trace.append({'kind': 'adopted', 'item': orphans[0], 'labels': strays})

    def owner_of(self, label: str) -> int:
        """Maps a category or shelf label to the requested item it belongs to,
        returning the item number or 0. Adopted labels and cached answers
        are returned directly. Otherwise each item is scored: 3 for an exact
        shelf match, 0 when the label is foreign to the item, 2 for an exact
        name match, else the root-word overlap ratio; the best positive
        score wins and is cached per item count."""
        if not label:
            return 0
        if label in self.adopted:
            return self.adopted[label]
        known = self.owners_seen.get((label, len(self.items)))
        if known is not None:
            return known
        words = _words(label)
        long = _roots(label)
        best, top = (0, 0.0)
        for number, item in enumerate(self.items, 1):
            if words == _words(item.shelf or ''):
                score = 3.0
            elif self.foreign(words, item):
                score = 0.0
            elif words == _words(item.name):
                score = 2.0
            else:
                mine = _roots(item.shelf or '') | _roots(item.name)
                score = len(long & mine) / max(1, len(long | mine))
            if score > top:
                best, top = (number, score)
        self.owners_seen[(label, len(self.items))] = best
        return best

    def owns(self, item: Item, label: str) -> bool:
        """Tells whether a category label belongs to a given item. The label
        must be non-empty and the item one of the episode's items, and
        either the label's owner is that item or the label matches the
        item's shelf word for word."""
        return bool(label) and item in self.items and (self.owner_of(label) == self.items.index(item) + 1 or _words(label) == _words(item.shelf or ''))

    def records_of_item(self, number: int) -> int:
        """Counts fully read listings that belong to an item and carry a block
        of facts. A record counts only when a category field is known, its
        category value matches the item, and a fact block can be read from
        it. Returns the integer count."""
        cat_key = self.category_key()
        item = self.items[number - 1]
        return sum((1 for record in self.full.values() if cat_key and self.owns(item, str(record.get(cat_key) or '')) and _fact_block(record)))

    def plan_lanes(self, count: int) -> dict[int, list[str]]:
        """Plans which attribute questions to put to the shopper for each item
        and returns a lane per item. It prompts the model with the request,
        settled needs, any ask-first topics and a table of seen attribute
        keys with carry counts and values. Picked labels are respelled to
        match real keys, and well-carried keys may displace a weak unhinted
        pick in the first three slots; remaining keys are appended, catch-
        all keys moved last and unstated ones first."""
        self.adopt_labels()
        table = self.key_table()
        settled = []
        for number, item in enumerate(self.items, 1):
            settled.append(f'item {number}: {item.name} - settled by the request: ' + ('; '.join(item.musts) or 'nothing'))
        listing = []
        last = None
        for index, (label, name, carried, values) in enumerate(table, 1):
            if label != last:
                listing.append(f'category {label!r}:')
                last = label
            total, kinds = getattr(self, 'key_spread', {}).get((label, name), (carried, len(values)))
            listing.append(f'  {index}. {name} (carried by {carried} of {total} read listings; {kinds} different value' + ('s' if kinds != 1 else '') + '): ' + ' | '.join(values) + self.not_stated(label, name, values) + (' [several features in one: ask last]' if re.search(CATCH_ALL, name) else ''))
        prompt = PLAN.replace('COUNT', str(max(1, count))) + '\n\nREQUEST:\n' + self.request + '\n\nITEMS:\n' + '\n'.join(settled)
        first = [str(x) for x in _items(self.brief.get('ask_first')) if str(x).strip()]
        if first:
            prompt += '\n\nASK FIRST (the request asks to be asked about these):\n' + '\n'.join(first)
        prompt += '\n\nATTRIBUTE KEYS SEEN:\n' + ('\n'.join(listing) or '(no full listing records yet)')
        plan = self.ask_json(prompt, [HEAVY, LIGHT], 3500) or {}
        lanes: dict[int, list[str]] = {n: [] for n in range(1, len(self.items) + 1)}
        hinted: dict[int, set[str]] = {n: set() for n in lanes}
        for pick in _items(plan.get('ask')):
            if not isinstance(pick, dict):
                continue
            number = min(max(1, _count(pick.get('item') or 1) or 1), len(self.items))
            label = re.split('\\s+(?:and|or)\\s+|[/,;(]', str(pick.get('label') or ''))[0].strip().rstrip('?.')
            if not label or len(label.split()) > 5:
                continue
            if all((_words(label) != _words(other) for other in lanes[number])):
                lanes[number].append(label)
            if str(pick.get('hint') or '').strip():
                hinted[number].add(_words(label))
                if number not in self.plan_order:
                    self.plan_order.append(number)
        for number in lanes:
            keys = self.lane_keys(number, table)
            read = max(1, self.records_of_item(number))
            own: dict[str, float] = {}
            for label, key, carried, _ in table:
                if self.owner_of(label) == number:
                    own[key] = max(own.get(key, 0.0), carried / read)

            def spelled(label: str) -> str:
                plain = lambda text: re.sub('our\\b', 'or', re.sub('(?<=[a-z]{3})s\\b', '', _words(text)))
                return next((k for k in own if plain(k) == plain(label)), label)

            def share_of(label: str) -> float:
                if _words(label) in own:
                    return own[_words(label)]
                near = [s for k, s in own.items() if _names(_stem(label), _stem(k)) or _names(_stem(k), _stem(label))]
                return max(near) if near else 0.0
            hinted[number] = {_words(spelled(h)) for h in hinted[number]}
            lane = []
            for pick in lanes[number]:
                if all((_words(spelled(pick)) != _words(other) for other in lane)):
                    lane.append(spelled(pick))
            for key in [k for k in keys if own.get(k, 0.0) >= GUARD_SHARE and (not re.search(CATCH_ALL, k))][:GUARD_KEYS]:
                if any((_words(key) == _words(other) for other in lane[:3])):
                    continue
                weak = next((i for i, other in enumerate(lane[:3]) if _words(other) not in hinted[number] and share_of(other) <= 0.0 < own.get(key, 0.0)), None)
                if weak is None and len(lane) >= 3:
                    continue
                placed = [other for other in lane if _words(other) != _words(key)]
                if weak is not None and len(self.items) > 1:
                    moved = placed[weak]
                    placed[weak] = key
                    placed.insert(min(3, len(placed)), moved)
                else:
                    placed.insert(min(len(placed), weak if weak is not None else len(placed)), key)
                if any((_words(x) in hinted[number] and all((_words(x) != _words(y) for y in placed[:3])) for x in lane[:3])):
                    continue
                lane = placed
            lane = self.keys_first(number, lane, table, hinted[number])
            lanes[number] = lane
            for key in keys:
                if all((_words(key) != _words(other) for other in lanes[number])):
                    lanes[number].append(key)
            lanes[number] = [x for x in lanes[number] if not re.search(CATCH_ALL, _words(x))] + [x for x in lanes[number] if re.search(CATCH_ALL, _words(x))]
            lanes[number] = self.unstated_first(number, lanes[number])
        self.trace.append({'kind': 'plan', 'ask': _clip(plan.get('ask'), 120), 'lanes': {n: v[:8] for n, v in lanes.items()}})
        return lanes

    def key_carriers(self, number: int, table: list[tuple[str, str, int, list[str]]]) -> tuple[dict[str, int], int]:
        """Counts, for one item, how many read listings carry each fact key,
        using a table of label, key, carrier count and sample values. Only
        rows whose label belongs to the item are used, but a one-item task
        falls back to all rows. Each key keeps its highest count. Returns
        that key-to-count map and the number of read records with facts."""
        rows = [(key, carried) for label, key, carried, _ in table if self.owner_of(label) == number]
        read = self.records_of_item(number)
        if not rows and len(self.items) == 1:
            rows = [(key, carried) for _, key, carried, _ in table]
            read = sum((1 for record in self.full.values() if _fact_block(record)))
        counts: dict[str, int] = {}
        for key, carried in rows:
            counts[key] = max(counts.get(key, 0), carried)
        return (counts, read)

    def unstated_first(self, number: int, lane: list[str]) -> list[str]:
        """Reorders an item's lane of labels to ask about so properties already
        known move to the end. A property counts as known when the item
        already has a need for it, or when a need's value appears in a fact
        field of an opened listing whose key the need did not name. Returns
        the lane unchanged when nothing is known, else unstated labels first
        and the late ones after, tracing the move."""
        blocks = [_fact_block(self.full.get(i) or {}) or {} for i in self.item_ids(number)]
        keys = {_stem(k) for b in blocks for k in b}
        held: set[frozenset[str]] = set()
        said: list[set[str]] = []
        for must in self.items[number - 1].musts:
            prop, _, value = must.partition(':')
            want = _value_words(value)
            if prop.strip() and want:
                held.add(_stem(prop))
            if not want or not prop.strip() or _stem(prop) in keys:
                continue
            found = {_stem(k) for b in blocks for k, v in b.items() if any((_value_words(part) == want for part in re.split('[,;/|]', str(v))))}
            if found:
                held |= found
                said.append(want)
        if not held:
            return lane
        late = [x for x in lane if _stem(x) in held or any((w <= _value_words(x) for w in said))]
        if late:
            self.trace.append({'kind': 'stated_keys', 'item': number, 'held': sorted((' '.join(sorted(h)) for h in held)), 'late': late[:4]})
        return [x for x in lane if x not in late] + late

    def keys_first(self, number: int, lane: list[str], table: list[tuple[str, str, int, list[str]]], hinted: set[str]) -> list[str]:
        """Reorders an item's question lane so that labels backed by real
        listing keys come early. It leaves the lane alone when no key counts
        exist or fewer than two records were read. The new order puts labels
        the brief says to ask first, then keyed labels hinted by the store,
        then other keyed labels meeting a carrier floor that rises once five
        or more records are read, and finally the rest."""
        counts, read = self.key_carriers(number, table)
        if not counts or read < 2:
            return lane
        floor = KEY_FLOOR if read >= 5 else 1
        asked = _stem(' '.join((str(x) for x in _items(self.brief.get('ask_first')))))
        first = [x for x in lane if _stem(x) and _stem(x) <= asked]
        keyed = [x for x in lane if x not in first and max((c for k, c in counts.items() if _words(k) == _words(x) or _names(_stem(x), _stem(k)) or (len(_words(x).split()) == 2 and _words(x).split()[0] == _words(k))), default=0) >= floor]
        lead = [x for x in keyed if _words(x) in hinted]
        out = first + lead + [x for x in keyed if x not in lead] + [x for x in lane if x not in keyed and x not in first]
        if out != lane:
            self.trace.append({'kind': 'keys_first', 'item': number, 'was': lane[:6], 'now': out[:6]})
        return out

    def name_parts(self, number: int) -> list[str]:
        """Splits an item name that joins several things with and or commas
        into its parts. Returns the parts only when there are at least two
        and each ends in a plural s after at least three letters, not as a
        double s or us ending; otherwise returns an empty list."""
        name = self.items[number - 1].name
        if not re.search('\\band\\b', name, re.I):
            return []
        parts = [p.strip() for p in re.split('\\s*(?:,|\\band\\b)\\s*', name, flags=re.I) if p.strip()]
        return parts if len(parts) >= 2 and all((re.search('[a-z]{3}(?<![su])s$', p, re.I) for p in parts)) else []

    def item_said(self, number: int) -> str:
        """Picks the wording used to name an item in a question. Without name
        parts it uses the store name or the item name. For items that are
        not single products, it joins name parts with or instead of and. For
        single products it chooses the name part whose last word appears in
        the most of the item's stored rows, earliest part on ties."""
        item = self.items[number - 1]
        parts = self.name_parts(number)
        if not parts:
            return self.store_name(number) or item.name
        if number not in self.one_product:
            return re.sub('\\band\\b', 'or', item.name, flags=re.I)
        cat_key = self.category_key()
        rows = [row for row in self.rows.values() if not cat_key or self.owns(item, str(row.get(cat_key) or ''))]
        named = [_roots(' '.join((str(v) for k, v in row.items() if k != cat_key and isinstance(v, str)))) for row in rows]
        hits = {p: sum((1 for words in named if _roots(p.split()[-1]) & words)) for p in parts}
        return max(parts, key=lambda p: (hits[p], -parts.index(p)))

    def store_name(self, number: int) -> str:
        """Returns the store's own label for an item's shelf when it differs
        from the item's name only by plural endings or an ampersand in place
        of and. The label comes from the item's home label in stored
        records; an empty string is returned when there is none, it equals
        the name, or it differs in other ways."""
        label = self.home_label(number)
        bare = lambda text: ' '.join((re.sub('(?<=[a-z]{3})s$', '', w) for w in _words(text).replace('&', 'and').split()))
        return label if label and label != _words(self.items[number - 1].name) and bare(label) == bare(self.items[number - 1].name) else ''

    def question(self, number: int, label: str, samples: list[str] | None=None) -> str:
        """Builds a plain question asking which value of a property the shopper
        wants for the item, described in the shopper's words. When sample
        values are given, the first two are added as examples; otherwise the
        question ends after the item."""
        text = f'What {label} would you like for the {self.item_said(number)}'
        return text + (f', for example {samples[0]} or {samples[1]}?' if samples else '?')

    def samples(self, number: int, label: str) -> list[str]:
        """Picks up to two example values for a property label. It looks up the
        key table row whose key matches the label words and returns its
        sample values, skipping empty ones, ones already named in the item's
        firm requirements, and any longer than thirty characters. Returns an
        empty list when no key matches."""
        want = _words(label)
        settled = ' '.join(self.items[number - 1].musts).lower()
        for _, name, _, values in self.key_table():
            if name == want:
                return [v for v in values if v and v not in settled and (len(v) <= 30)][:2]
        return []

    def send(self, questions: list[tuple[int, str, str]], floor: int=6) -> list[tuple[int, str, str]]:
        """Sends queued questions to the shopper through the ask tool, one call
        each, and returns the sent item, question and reply-words entries.
        It stops when the episode is over, steps fall to the floor, the
        message limit is reached, arguments cannot be built, a call fails or
        a reply carries an error. When a reply also carries long unseen
        notice lines beside a real answer, those lines go to the note reader
        and are queued as advice, and only the rest counts as the reply."""
        tool = self.roles['ask']
        sent: list[tuple[int, str, str]] = []
        for number, _, text in questions:
            if self.finished or self.left() <= floor or self.msg_used >= self.msg_limit:
                break
            args = self.message_args(text)
            if not args:
                break
            reply = self.act(tool, args)
            if reply is None:
                break
            self.msg_used += 1
            answer = reply.get('observation')
            words = self.spoken(answer)
            rest = {k: v for k, v in answer.items() if not (isinstance(v, list) and v and all((isinstance(x, str) for x in v)))} if isinstance(answer, dict) and len(answer) >= 2 else {}
            pushed = [x for v in (answer.values() if rest else []) if isinstance(v, list) for x in v if isinstance(x, str) and len(x.split()) >= 5 and x not in self.heard]
            if pushed and len(self.spoken(rest).split()) >= 2:
                meaning = self.take_note(pushed)
                if meaning:
                    self.queued.append(f'(seen on {tool}) {meaning}')
                words = self.spoken(rest)
            sent.append((number, text, words))
            self.done_log.append(f'step {self.step}: message to the shopper {text!r} -> reply {words[:300]!r} (cart then: {self.cart_mark()})')
            self.done_steps.append(self.step)
            self.trace.append({'kind': 'ask', 'q': text, 'a': words[:300]})
            if isinstance(answer, dict) and answer.get('error'):
                break
        return sent

    def take_heard(self, heard: dict[str, Any], told: list[str]) -> None:
        """Applies a parsed shopper answer to the item records and appends
        human-readable lines to the told list. New needs are added to the
        item, clamped to a valid item number, while repeated ones are noted
        as restated, and needs flagged as pointing to another listing are
        recorded as references. Dropped properties remove matching needs, or
        fold the value out of the item name when none matched. Do-not-care
        properties are stored, and a positive budget replaces the current
        one."""
        many = len(self.items) > 1
        self.restated = []
        for entry in _items(heard.get('needs')):
            if not isinstance(entry, dict) or not str(entry.get('need') or '').strip():
                continue
            number = min(max(1, _count(entry.get('item')) or 1), len(self.items))
            need = str(entry['need']).strip()
            if need not in self.items[number - 1].told:
                self.items[number - 1].told.append(need)
                told.append(f'item {number}: {need}' if many else need)
            else:
                self.restated.append((number, need))
            if entry.get('points') is True and (number, need) not in self.refs:
                self.refs.append((number, need))
        for entry in _items(heard.get('drop')):
            if isinstance(entry, dict) and str(entry.get('property') or '').strip():
                item = self.items[min(max(1, _count(entry.get('item')) or 1), len(self.items)) - 1]
                gone = _words(str(entry['property']).split(':')[0])
                hit = [m for m in item.musts + item.told if m not in item.dropped and _words(m.split(':')[0]) == gone]
                item.dropped.extend(hit)
                told.extend((f'dropped {m}' for m in hit))
                if not hit:
                    told.append(f"dropped {str(entry['property']).strip()} (" + self.drop_folded(self.items.index(item) + 1, str(entry['property']).split(':')[0].strip()) + ')')
                    loose = self.dropped_by_value(self.items.index(item) + 1, str(entry['property']).split(':')[0].strip())
                    item.dropped.extend(loose)
                    told.extend((f'dropped {m}' for m in loose))
        for entry in _items(heard.get('free')):
            if isinstance(entry, dict) and entry.get('property'):
                number = min(max(1, _count(entry.get('item')) or 1), len(self.items))
                self.items[number - 1].free.append(str(entry['property']))
        if isinstance(heard.get('budget'), (int, float)) and (not isinstance(heard.get('budget'), bool)) and (heard['budget'] > 0):
            self.budget = heard['budget']

    def hear(self, sent: list[tuple[int, str, str]], models: tuple[str, ...]=(HEAVY, LIGHT), named: int=1, asked: tuple[str, ...]=()) -> dict[str, Any]:
        """Has the model read shopper answers and extract needs, returning an
        empty dict for a quiet reply when fewer than two labels were named.
        If a negative need came back that the shopper actually waved off, it
        asks again with a corrective note and another model. Values are then
        rewritten into the shopper's bound wording and plain store values,
        refusal flags are cleared on replies that did state a need, and
        needs tied to refused items or lacking a key for what was asked are
        dropped. Returns the parsed dict."""
        if named < 2 and self.quiet_reply(sent):
            self.trace.append({'kind': 'quiet_reply', 'a': sent[0][2][:80]})
            return {}
        self.hear_reads += 1
        prompt = HEAR + '\n\nITEMS:\n' + '\n'.join((f'item {n}: {it.name}' for n, it in enumerate(self.items, 1)))
        prompt += '\n\nQUESTIONS AND ANSWERS:\n' + '\n'.join((f"{i}. ({f'about item {n}' if n else 'about several items'}) Q: {q}\nA: {a}" for i, (n, q, a) in enumerate(sent, 1)))
        got = self.ask_json(prompt, list(models), 2500) or {}
        replies = [a for _, _, a in sent]
        flipped = [e for e in _items(got.get('needs')) if isinstance(e, dict) and _absent_wanted(str(e.get('need') or ''), replies)]
        if flipped and len(models) > 1:
            again = self.ask_json(prompt + '\n\nNOTE: an answer that sends back or skips anything without a value, or anything not giving it, wants that value; write the value itself.', list(models)[1:] + list(models)[:1], 2500)
            self.trace.append({'kind': 'hear_again', 'was': [str(e.get('need'))[:80] for e in flipped], 'now': _clip((again or {}).get('needs'), 80)})
            got = again or got
        for entry in _items(got.get('needs')):
            if isinstance(entry, dict) and entry.get('points') is not True and ':' in str(entry.get('need') or ''):
                prop, _, value = str(entry['need']).partition(':')
                fixed = _bound_said(value.strip(), replies)
                if fixed != value.strip():
                    self.trace.append({'kind': 'own_bound', 'was': str(entry['need'])[:120], 'now': fixed[:120]})
                    entry['need'] = f'{prop.strip()}: {fixed}'
                plain = self.plain_value(min(max(1, _count(entry.get('item')) or 1), len(self.items)), prop.strip(), str(entry['need']).partition(':')[2].strip())
                if plain:
                    self.trace.append({'kind': 'plain_value', 'was': str(entry['need'])[:120], 'now': plain[:120]})
                    entry['need'] = f'{prop.strip()}: {plain}'
        refused = {_count(x) for x in _items(got.get('crowded'))} & set(range(1, len(sent) + 1))
        answered = {i for i in refused for e in _items(got.get('needs')) if isinstance(e, dict) and self.states_need(e, sent[i - 1], asked)}
        if answered:
            self.trace.append({'kind': 'not_refused', 'replies': sorted(answered), 'needs': [str(e.get('need'))[:80] for e in _items(got.get('needs')) if isinstance(e, dict)][:3]})
            refused -= answered
            got['crowded'] = [x for x in _items(got.get('crowded')) if _count(x) not in answered]
        if refused and _items(got.get('needs')):
            items = {sent[i - 1][0] for i in refused}
            kept = [e for e in _items(got.get('needs')) if isinstance(e, dict) and len(sent) > 1 and (_count(e.get('item')) or 1) not in items and 0 not in items]
            self.trace.append({'kind': 'refusal_no_value', 'dropped': [str(e.get('need'))[:80] for e in _items(got.get('needs')) if isinstance(e, dict) and e not in kept]})
            got['needs'] = kept
        needs = [e for e in _items(got.get('needs')) if isinstance(e, dict)]
        if len(sent) == 1:
            for entry in needs:
                self.reply_key(entry, sent[0][2], asked)
        keyed = [e for e in needs if self.heard_key(min(max(1, _count(e.get('item')) or 1), len(self.items)), str(e.get('need') or '').partition(':')[0].strip(), asked)]
        if len(keyed) < len(needs):
            self.trace.append({'kind': 'unkeyed_need', 'dropped': [str(e.get('need'))[:80] for e in needs if e not in keyed], 'asked': list(asked)[:6]})
            got['needs'] = keyed
        return got

    def reply_key(self, entry: dict[str, Any], reply: str, asked: tuple[str, ...]) -> None:
        """Corrects the property name of a need the shopper gave when the reply
        names a better-fitting property. If the need's own property already
        appears in the reply nothing changes; otherwise asked labels and
        key-table names found in the reply that share, but do not equal, its
        spelled words are ranked by word count, and the longest replaces the
        property in the entry, with a trace."""
        prop, _, value = str(entry.get('need') or '').partition(':')
        said = ' ' + _words(reply.replace(value.strip(), ' ') if value.strip() else reply) + ' '
        if not prop.strip() or f' {_words(prop)} ' in said:
            return
        names = {_words(x) for x in list(asked) + [name for _, name, _, _ in self.key_table()] if x}
        mine = _spelled(prop)
        hits = sorted((n for n in names if f' {n} ' in said and _spelled(n) & mine and _spelled(n) != mine), key=lambda n: (-len(n.split()), n))
        if hits:
            self.trace.append({'kind': 'reply_key', 'was': prop.strip(), 'now': hits[0]})
            entry['need'] = f'{hits[0]}: {value.strip()}'

    def view_cart(self) -> None:
        """Opens cart lines that have never been opened so their details are
        known. It skips when there are none, fewer than two steps remain, or
        a view is already running. It uses the compare tool with as many
        lines as it allows when available, else the open tool on the first
        line, and absorbs the result; a reentry flag prevents nested calls."""
        lines = [i for i in self.cart_ids() if i not in self.opened]
        if not lines or self.left() < 2 or self.viewing:
            return
        self.viewing = True
        try:
            side, many = self.roles.get('compare'), self.compare_target()
            tool, target = (side, many) if side and many else (self.roles.get('open'), self.single_target(self.roles.get('open')))
            if not tool or not target:
                return
            faults: list[str] = []
            args = _shape({target: lines[:max(1, self.compare_room())] if tool == side else lines[0]}, self.schemas.get(tool), 'args', faults)
            reply = None if faults else self.act(tool, args)
            if reply is not None:
                self.observe(tool, reply.get('observation'))
                self.trace.append({'kind': 'view_cart', 'lines': lines[:4]})
        finally:
            self.viewing = False

    def states_need(self, entry: dict[str, Any], sent: tuple[int, str, str], asked: tuple[str, ...]) -> bool:
        """Decides whether a heard need was really stated inside the question
        that was sent. The need's value words must be non-empty and all
        appear in the sent question text, and its property must match one of
        the asked labels by key rank or by same-property spelling. Returns
        True only when both hold."""
        prop, _, value = str(entry.get('need') or '').partition(':')
        want = _value_words(value)
        named = any((_key_rank(prop.strip(), label) or _same_prop(prop.strip(), label) for label in asked if label))
        return bool(want) and want <= _value_words(sent[2]) and named

    def heard_key(self, number: int, prop: str, asked: tuple[str, ...]) -> bool:
        """Decides whether a property the shopper mentioned matches an
        attribute key the store actually carries. Empty spellings give
        False, while a match with an asked label or having no full records
        yet gives True. Otherwise it strips filler and item-name words from
        the property and checks read record keys for an exact match or, for
        keys carried by two or more records, a name or head-word match."""
        mine = _spelled(prop)
        if not mine:
            return False
        if any((_key_rank(prop, label) or _same_prop(prop, label) for label in asked if label)):
            return True
        ids = list(self.full)
        if not ids:
            return True
        carried: dict[frozenset[str], int] = {}
        for ident in ids:
            record = self.full.get(ident) or {}
            for key in {_spelled(k) for k in list(_fact_block(record) or {}) + list(record) if isinstance(k, str)} - {frozenset()}:
                carried[key] = carried.get(key, 0) + 1
        named = frozenset().union(*(_spelled(f'{it.name} {it.shelf or ""}') for it in self.items))
        bare = [w for w in _words(re.sub('\\b(?:of|the|for)\\b', ' ', prop, flags=re.I)).split() if not _spelled(w) <= named]
        mine = _spelled(' '.join(bare)) or mine
        head = _spelled(bare[0]) if bare else mine
        return any((key == mine or (n >= 2 and (_names(mine, key) or (key < mine and head <= key))) for key, n in carried.items()))

    def plain_value(self, number: int, prop: str, value: str) -> str:
        """Tries to strip extra leading or trailing words off a multi-word need
        value so it matches what listings actually state. It returns an
        empty string for one-word values, bounds, negations, ranges, or when
        listings state no value for that property or already state the full
        value. It cuts one or two leading words that hold no digit, are not
        item name words and do not occur in the item's records, or one
        trailing word, returning the shorter value that listings do state."""
        tokens = value.split()
        low = value.lower()
        if len(tokens) < 2 or re.match('(?:' + BOUND + ')\\b', low) or re.match('(?:not|no|without)\\b', low) or _span(value):
            return ''
        plain = lambda text: ' '.join(re.findall('[a-z0-9]+', str(text).lower()))
        stated: set[str] = set()
        for ident in self.item_ids(number):
            for key, have in (_fact_block(self.full.get(ident) or {}) or {}).items():
                if _key_rank(prop, key):
                    stated |= {plain(have)} | {plain(x) for x in re.split('[,/;]', str(have))}
        stated.discard('')
        if not stated or plain(value) in stated:
            return ''
        used_words: set[str] = set()
        for ident in self.item_ids(number):
            for record in (self.rows.get(ident) or {}, self.full.get(ident) or {}):
                used_words |= set(plain(_dump(record)).split())
        cuts = [cut for cut in (1, 2) if not re.search('\\d', ' '.join(tokens[:cut]))]
        item = self.items[number - 1] if 0 < number <= len(self.items) else None
        own = _roots(((item.name + ' ' + (item.shelf or '')) if item else '') + ' ' + prop)
        cuts = [cut for cut in cuts if not _roots(' '.join(tokens[cut:])) <= own]
        cuts = [cut for cut in cuts if not set(plain(' '.join(tokens[:cut])).split()) & used_words]
        for cut in cuts:
            rest = ' '.join(tokens[cut:])
            if rest and plain(rest) in stated:
                return rest
        said = set().union(*(set(s.split()) for s in stated))
        for cut in cuts:
            rest, gone = (plain(' '.join(tokens[cut:])), set(plain(' '.join(tokens[:cut])).split()))
            if rest and not gone & said and any((s.split()[-len(rest.split()):] == rest.split() for s in stated)):
                return ' '.join(tokens[cut:])
        last = tokens[-1]
        rest = ' '.join(tokens[:-1])
        if not re.search('\\d', last) and plain(rest) in stated and not set(plain(last).split()) & said and not set(plain(last).split()) & used_words and not _roots(rest) <= own:
            return rest
        return ''

    @_soft(False)
    def quiet_reply(self, sent: list[tuple[int, str, str]]) -> bool:
        """Decides whether the shopper's replies said nothing useful, returning
        False before any reply has been read. It builds a vocabulary from
        item names, shelves, need properties, key-table names and longer
        fact-table words, adding each question's content words. A reply is
        informative if it has a digit, shares a word with that vocabulary or
        matches ask words; True only when every reply is uninformative."""
        if self.hear_reads < 1:
            return False
        known: frozenset[str] = frozenset()
        for number, item in enumerate(self.items, 1):
            known |= _spelled(item.name) | _spelled(item.shelf or '')
            for need in item.musts + item.told:
                known |= _spelled(' '.join(re.findall('[A-Za-z0-9]+', need.split(':', 1)[0])))
        for label, name, _, _ in self.key_table():
            known |= _spelled(name) | _spelled(label)
        for record in self.full.values():
            for value in (_fact_block(record) or {}).values():
                known |= {w for w in _spelled(' '.join(re.findall('[A-Za-z0-9]+', str(value)))) if len(w) >= QUIET_WORD}
        for _, question, answer in sent:
            asked = re.sub('\\b(?:what|which|would|you|like|for|the|please|tell|me|and|or)\\b', ' ', question, flags=re.I)
            mine = known | _spelled(' '.join(re.findall('[A-Za-z0-9]+', asked)))
            said = _spelled(' '.join(re.findall('[A-Za-z0-9]+', answer)))
            if re.search('\\d', answer) or said & mine or re.search(ASK_WORDS, answer, re.I):
                return False
        return True

    def gate(self, stage: str) -> tuple[bool, str]:
        """Runs the checklist for steps the request requires before ordering or
        ending, returning whether to proceed and a note for the model. It
        passes at once when no steps are due. Before an order needing
        approval it asks the shopper to okay the cart and records that; then
        for a few rounds it asks the model which call fulfils the due steps,
        runs those calls or questions, nudges once when steps lack proof
        since the cart changed, and returns False when the reply adds needs
        or a hold."""
        steps = [p for p in self.process if p['when'] == stage]
        if not steps or self.finished or (not self.gate_due(stage)):
            return (True, '')
        ending = {self.roles.get('buy'), self.roles.get('refuse')} - {None}
        tools = [f"- {t['function']['name']}: {t['function'].get('description', '')} | parameters: {_dump(t['function'].get('parameters') or {})}" for t in self.tools if t['function']['name'] not in ending]
        said: list[str] = []
        nudged = False
        if stage == 'order' and any((p.get('okay') for p in steps)) and self.roles.get('ask') and self.cart_ids() and self.cart_mark() not in self.okay_seen and self.msg_used < self.msg_limit and self.left() >= 2:
            batch = self.send([(1, '', OKAY_ASK)], 1)
            if batch:
                self.gate_msgs += 1
                self.okay_mark = self.cart_mark()
                self.okayed = (self.okay_mark, dict(self.cart_lines))
                self.okay_seen.add(self.okay_mark)
                said.append(f'Q: {OKAY_ASK}\nA: {batch[0][2]}')
                self.trace.append({'kind': 'okay_asked', 'cart': self.okay_mark, 'a': batch[0][2][:120]})
        for _ in range(GATE_ROUNDS):
            prompt = GATE.replace('STAGE', 'place the order' if stage == 'order' else 'end without a purchase') + '\n\nREQUEST:\n' + self.request + '\n\nSTEPS DUE NOW:\n' + '\n'.join((f"- {p['step']}" for p in steps)) + '\n\nLEDGER:\n' + self.ledger() + '\n\nCART NOW: ' + self.cart_text() + '\n\nRECORD (messages and step calls so far):\n' + ('\n'.join((f'{i}. {line}' for i, line in enumerate(self.done_log, 1))) or '(nothing yet)') + ('\n\nSTORE NOTES SEEN:\n' + '\n'.join(self.notes[-4:]) if self.notes else '') + f"\n\nMESSAGES LEFT: {max(0, self.msg_limit - self.msg_used)}   STEPS LEFT: {self.left()} (the {('order' if stage == 'order' else 'ending')} itself takes one)" + '\n\nTOOLS:\n' + '\n'.join(tools)
            got = self.ask_json(prompt, [HEAVY, LIGHT] if nudged else [LIGHT, HEAVY], 3500)
            if got is None:
                break
            told: list[str] = []
            hold = ''
            if said:
                self.take_heard({'needs': got.get('needs')}, told)
                hold = str(got.get('hold') or '').strip()
            call = got.get('call') if isinstance(got.get('call'), dict) else None
            self.trace.append({'kind': 'gate', 'stage': stage, 'call': _clip(call, 200), 'steps': _clip(got.get('steps'), 120), 'hold': hold[:200], 'told': told})
            if told or hold:
                self.version += 1
                return (False, ('Before going on, Cairn did the steps the request asks for:\n' + '\n'.join(said) + '\n' if said else '') + ("The shopper's reply changes the task: " + '; '.join(told + ([hold] if hold else [])) + '. Fix the cart for it, then check out again.'))
            name = str((call or {}).get('tool') or '')
            shown = [e for e in _items(got.get('steps')) if isinstance(e, dict)]
            talk = stage == 'order' and any((p['messages'] > 0 for p in steps))
            lines = range(1, len(self.done_log) + 1)
            proof = {i for i in lines if not talk or (i <= len(self.done_steps) and self.done_steps[i - 1] > self.cart_at)}
            unproven = [e for e in shown if e.get('done') is not True or not any(((_count(n) or 0) in proof for n in _items(e.get('lines'))))]
            if not call and unproven and (not said) and (not nudged) and self.roles.get('ask') and (self.msg_used < self.msg_limit) and (self.left() >= 2):
                nudged = True
                self.trace.append({'kind': 'gate_unproven', 'steps': _clip(unproven, 120)})
                self.done_log.append(f'(Cairn: no line made since the cart last changed at step {self.cart_at} shows ' + '; '.join((str(e.get('step') or '') for e in unproven))[:200] + f' done, and {self.msg_limit - self.msg_used} message(s) and {self.left()} steps are left: give the call that does it)')
                self.done_steps.append(-1)
                continue
            if not call or name not in self.schemas or name in ending:
                if not call:
                    self.gate_ok.add((stage, self.cart_mark() + f'#{self.version}'))
                break
            if self.left() < 2 or (name == self.roles.get('ask') and self.msg_used >= self.msg_limit):
                break
            faults: list[str] = []
            args = _shape(call.get('args') if isinstance(call.get('args'), dict) else {}, self.schemas[name], 'args', faults)
            if faults:
                break
            if name == self.roles.get('ask'):
                text = max(_strings(args), key=len, default='')
                if not text:
                    break
                if stage == 'order' and self.cart_mark() in self.okay_seen and self.msg_limit - self.msg_used <= 1:
                    self.trace.append({'kind': 'gate_ask_kept', 'q': text[:120]})
                    break
                batch = self.send([(1, '', text)], 1)
                if not batch:
                    break
                self.gate_msgs += 1
                said.append(f'Q: {text}\nA: {batch[0][2]}')
                continue
            reply = self.act(name, args)
            if reply is None:
                break
            seen = reply.get('observation')
            self.absorb(seen)
            self.done_log.append(f'step {self.step}: {name} {_dump(args)} -> {self.show(seen)[:300]} (cart then: {self.cart_mark()})')
            self.done_steps.append(self.step)
            said.append(f'{name} {_dump(args)} -> {self.show(seen)[:400]}')
        return (True, 'Before going on, Cairn did the steps the request asks for:\n' + '\n'.join(said) if said else '')

    def spoken(self, observation: Any) -> str:
        """Extracts readable text from a tool observation. A string is returned
        as it is; otherwise every string of two or more words found up to
        four levels deep is joined, capped at 800 characters. When none is
        found it falls back to the compact JSON of the observation, capped
        at 400 characters."""
        if isinstance(observation, str):
            return observation
        found: list[str] = []

        def walk(node: Any, depth: int) -> None:
            """Inner walker that collects every text of two or more words from
            a nested reply structure, up to depth four, into the enclosing
            function's found list. Dicts and lists are descended, while
            single words and other values are skipped."""
            if depth > 4:
                return
            if isinstance(node, str) and len(node.split()) >= 2:
                found.append(node)
            elif isinstance(node, dict):
                for value in node.values():
                    walk(value, depth + 1)
            elif isinstance(node, list):
                for value in node:
                    walk(value, depth + 1)
        walk(observation, 0)
        return ' '.join(found)[:800] if found else _dump(observation)[:400]

    def loose_lines(self, observation: Any) -> list[str]:
        """Pulls free-text lines out of an observation that is a dict but not a
        listing record. It takes top-level strings of five or more words,
        long strings inside lists of strings, and strings of six or more
        words in nested dicts that are not listings. Lines already heard are
        left out. Returns the list, empty for any other shape."""
        lines: list[str] = []
        if isinstance(observation, dict) and (not self.ident(observation)):
            for key, value in observation.items():
                if isinstance(value, str) and len(value.split()) >= 5:
                    lines.append(value)
                elif isinstance(value, list) and value and all((isinstance(v, str) for v in value)):
                    lines.extend((v for v in value if len(v.split()) >= 5))
                elif isinstance(value, dict) and (not self.ident(value, False, 1)):
                    for inner in value.values():
                        if isinstance(inner, str) and len(inner.split()) >= 6:
                            lines.append(inner)
        return [line for line in lines if line not in self.heard]

    def take_note(self, lines: list[str]) -> str:
        """Reads store notice lines with a light model and applies what it
        reports. Listings named as gone are marked unavailable and sold
        flags set; for change notes it applies a new budget, drops needs,
        matched exactly or by property with folded or value-based extra
        drops, adds told needs, and notes price moves. For cheapest picks,
        drops or sell-outs mark items for research and reset cheaper checks.
        Any change bumps the data version and logs a note; returns the
        summary with changes, or empty for other notes."""
        self.heard.update(lines)
        prompt = NOTE + '\n\nITEMS AND REQUIREMENTS NOW:\n' + self.ledger() + '\n\nTHE NOTE:\n' + '\n'.join(lines)
        got = self.ask_json(prompt, [LIGHT, SPARE], 2500) or {}
        gone = [str(g) for g in _items(got.get('gone')) if isinstance(g, (str, int))]
        self.unavailable.update((g for g in gone if g in self.rows))
        self.note_sold = bool(gone) or got.get('sold_out') is True
        self.note_named = any((g in self.rows for g in gone))
        if self.note_sold and len(lines) == 1:
            self.sold_lines.update(lines)
        if got.get('kind') not in (None, 'change'):
            return ''
        changed = []
        budget = got.get('budget')
        if isinstance(budget, (int, float)) and (not isinstance(budget, bool)) and (budget > 0) and (budget != self.budget):
            self.budget = budget
            changed.append(f'budget now {budget}')
        added: set[str] = set()
        drops = [e for e in _items(got.get('drop')) if isinstance(e, dict) and str(e.get('need') or '').strip()]
        adds = [e for e in _items(got.get('add')) if isinstance(e, dict) and str(e.get('need') or '').strip()]
        for entry in drops:
            item = self.items[min(max(1, _count(entry.get('item')) or 1), len(self.items)) - 1]
            target = str(entry['need']).strip()
            live = [m for m in item.musts + item.told if m not in item.dropped]
            hit = [m for m in live if m == target]
            if not hit:
                hit = [m for m in live if _words(m.split(':')[0]) == _words(target.split(':')[0])][:1]
            item.dropped.extend(hit or [target])
            number = self.items.index(item) + 1
            named = ' '.join((str(f.get('words') or '') for f in _items(got.get('freed')) if isinstance(f, dict) and (_count(f.get('item')) or 1) == number))
            folded = '' if hit else self.drop_folded(number, target.split(':')[0].strip(), named)
            loose = [] if hit else self.dropped_by_value(number, target.split(':')[0].strip())
            item.dropped.extend(loose)
            changed.extend((f'dropped {m}' for m in loose))
            if self.brief.get('pick') == 'cheapest':
                self.drop_research.add(number)
            changed.append(f'dropped {target}' + (f' ({folded})' if folded else ''))
        for entry in adds:
            item = self.items[min(max(1, _count(entry.get('item')) or 1), len(self.items)) - 1]
            need = str(entry['need']).strip()
            if need in item.dropped:
                item.dropped.remove(need)
            if need not in item.musts + item.told:
                item.told.append(need)
            added.add(need)
            changed.append(f'added {need}')
        if gone:
            changed.append('unavailable: ' + ', '.join(gone))
        if self.brief.get('pick') == 'cheapest' and self.note_sold:
            sold = [g for g in gone if g in self.rows] or (self.cart_ids() if len(self.cart_ids()) == 1 else [])
            self.drop_research.update((n for n in (self.item_of(i) for i in sold) if n))
        if got.get('price_moved') is True:
            changed.append('a price changed')
        summary = str(got.get('summary') or '').strip()
        if self.brief.get('pick') == 'cheapest' and (drops or gone or self.note_sold or any((c.startswith('budget now') for c in changed))):
            self.wider_held = False
            self.cheaper_marks = set()
        if changed or summary:
            self.version += 1
            self.recent = []
            self.notes.append(summary or '; '.join(changed))
        return (summary + (' (' + '; '.join(changed) + ')' if changed else '')).strip()

    def name_needs(self) -> None:
        """Turns words of an item's name into explicit needs when the store's
        facts show which property they name. It works on items with at least
        two read records, rechecking only after enough new records. A name
        word is skipped if it is short, repeats, is the item's noun or
        category label, or is already covered by a need. When exactly one
        fact key holds that word across the item's listings, preferring a
        key named by the next word, a new need is added and remembered as
        name-made."""
        self.refresh_told()
        self.rekey_musts()
        for number, item in enumerate(self.items, 1):
            have = self.records_of_item(number)
            if have < 2 or (number in self.named_items and have < self.named_at.get(number, 0) + NAME_RECHECK):
                continue
            self.named_items.add(number)
            self.named_at[number] = have
            label = _value_words(self.home_label(number) or '')
            held: set[str] = set()
            for need in item.musts + item.told:
                held |= _value_words(need.partition(':')[2])
            if not label:
                continue
            noun = _value_words(self.noun_of(number))
            spoken = re.findall('[a-z0-9]+', item.name.lower())
            for place, word in enumerate(spoken):
                own = _value_words(word)
                if not own or own & label or own & held or len(word) < 3 or own == noun or word in spoken[:place]:
                    continue
                keys: dict[str, str] = {}
                for ident in self.item_ids(number):
                    for key, value in (_fact_block(self.full.get(ident) or {}) or {}).items():
                        if own <= _value_words(str(value)):
                            keys.setdefault(_words(key), _words(key))
                if len(keys) > 1:
                    named = [k for k in keys if place + 1 < len(spoken) and _value_words(k) == _value_words(spoken[place + 1])]
                    keys = {named[0]: named[0]} if len(named) == 1 else keys
                if len(keys) != 1:
                    continue
                need = f'{next(iter(keys))}: {word}'
                if need not in item.musts:
                    item.musts.append(need)
                    self.name_made[need] = word
                    self.trace.append({'kind': 'name_need', 'item': number, 'need': need})

    def dropped_by_value(self, number: int, prop: str) -> list[str]:
        """Finds an item's requirements that merely restate a value of the
        given property. Values are gathered from read listings' attributes
        matching that property and from the shopper's dropped requirements
        for it, keeping those with at least four letters. A firm or shopper-
        told requirement that is not dropped and has no listing key of its
        own is returned when its wording contains one of those values as a
        whole word."""
        item = self.items[number - 1]
        keys = {k for ident in self.item_ids(number) for k in (_fact_block(self.full.get(ident) or {}) or {})}
        values = set()
        for ident in self.item_ids(number):
            for key, have in (_fact_block(self.full.get(ident) or {}) or {}).items():
                if _same_prop(prop, key) or _key_rank(prop, key) == 2:
                    values |= {' '.join(re.findall('[a-z0-9]+', v)) for v in re.split('[,/;]', str(have).lower())}
        values |= {' '.join(re.findall('[a-z0-9]+', d.partition(':')[2].lower())) for d in item.dropped if _same_prop(d.partition(':')[0], prop)}
        values = {v for v in values if len(re.sub('[^a-z]', '', v)) >= 4}
        out = []
        for need in item.musts + item.told:
            prop_of, _, said = need.partition(':')
            if need in item.dropped or not said.strip() or any((_same_prop(prop_of, k) or _key_rank(prop_of, k) for k in keys)):
                continue
            plain = ' '.join(re.findall('[a-z0-9]+', said.lower()))
            if any((re.search('(?<![a-z0-9])' + re.escape(v) + '(?![a-z0-9])', plain) for v in values)):
                out.append(need)
        return out

    def scaled_same(self, missing: str, page: str) -> bool:
        """Checks whether a figure that a page check reported missing is really
        on the page in another unit. The missing text must hold exactly one
        number-and-unit pair, or False is returned. Returns True when the
        page shows a different number with a different unit whose
        significant digits, ignoring separators and leading or trailing
        zeros, are the same, as when one value is written at another scale."""
        mine = re.findall('(\\d[\\d.,]*)\\s*([a-z]+)', missing.lower())
        if len(mine) != 1:
            return False
        figure, unit = mine[0]
        digits = re.sub('[.,]', '', figure).strip('0')
        return bool(digits) and any((word != unit and other != figure and re.sub('[.,]', '', other).strip('0') == digits for other, word in re.findall('(\\d[\\d.,]*)\\s*([a-z]+)', page.lower())))

    def drop_folded(self, number: int, prop: str, named: str='') -> str:
        """Handles a dropped property whose value may be hidden in the item's
        name. It looks for the longest name phrase listings state for that
        exact property that is not the category label, falling back to words
        of a named value or one name word found among fact values. When
        found, the phrase is cut from the item name and shelf, the drop is
        recorded and an explanation returned; otherwise the shelf may be
        reset to the category label and the note says the property no longer
        limits the item."""
        item = self.items[number - 1]
        label = _value_words(self.home_label(number) or '')
        stated: set[str] = set()
        for ident in self.item_ids(number):
            for key, value in (_fact_block(self.full.get(ident) or {}) or {}).items():
                if prop and _key_rank(prop, key) == 2:
                    stated |= {' '.join(re.findall('[a-z0-9]+', v.lower())) for v in re.split('[,/;]', str(value))}
        words = re.findall('[a-z0-9]+', item.name.lower())
        found = ''
        for size in (3, 2, 1):
            for start in range(len(words) - size + 1):
                phrase = ' '.join(words[start:start + size])
                if phrase in stated and not _value_words(phrase) & label:
                    found = phrase
                    break
            if found:
                break
        if not found and named:
            keep = [w for w in re.findall('[a-z0-9]+', named.lower()) if w in words and not _value_words(w) & label]
            found = ' '.join(keep) if keep and label and len(keep) < len(words) else ''
            if found and found not in ' '.join(words):
                found = keep[0]
        if not found and label:
            values: set[str] = set()
            for ident in self.item_ids(number):
                for value in (_fact_block(self.full.get(ident) or {}) or {}).values():
                    values |= _value_words(str(value))
            keep = [w for w in words if _value_words(w) and not _value_words(w) & label and _value_words(w) <= values]
            if len(keep) == 1 and len(keep) < len(words):
                found = keep[0]
        if found:
            pattern = '(?i)\\b' + '\\W+'.join((re.escape(w) for w in found.split())) + '\\b'
            for attr in ('name', 'shelf'):
                old = str(getattr(item, attr) or '')
                new = ' '.join(re.sub(pattern, ' ', old).split())
                if new and new != old:
                    setattr(item, attr, new)
            item.dropped.append(f'{prop}: {found}')
            item.dropped.extend((m for m, w in self.name_made.items() if w in found.split() and m in item.musts and m not in item.dropped))
            self.owners_seen = {}
            self.trace.append({'kind': 'drop_folded', 'item': number, 'value': f'{prop}: {found}', 'name': item.name})
            return f'"{found}" in the item\'s name was its {prop}, and it is dropped too: any {prop} now fits (the item is now "{item.name}")'
        extra = [w for w in words if _value_words(w) and not _value_words(w) & label] if label else []
        shelf = _value_words(item.shelf or '')
        if label and shelf and label < shelf:
            item.shelf = self.home_label(number)
            self.owners_seen = {}
        self.trace.append({'kind': 'drop_unfolded', 'item': number, 'prop': prop, 'extra': extra})
        return f'{prop} no longer limits the item' + (f'; the words "{" ".join(extra)}" of its name "{item.name}" go beyond its store label and do not bind it' if extra else '')

    def needs_now(self) -> list[tuple[int, str]]:
        """Lists every requirement currently in force across the task. For each
        item, numbered from one, it takes the firm requirements and the
        shopper-told descriptions and keeps those the shopper has not
        dropped. Returns them as item number and requirement pairs in item
        order."""
        out = []
        for number, item in enumerate(self.items, 1):
            for need in item.musts + item.told:
                if need not in item.dropped:
                    out.append((number, need))
        return out

    def evidence(self, observation: Any) -> str:
        """Builds an evidence note for the model from a tool observation. It
        walks up to six levels for listing records that carry an attribute
        block, then for up to twelve of them shows, per requirement in
        force, the keys whose stemmed names match the requirement's property
        along with their values. Returns an empty string when there are no
        listings, needs or matches; otherwise a note warning that a matching
        key name can still be about another property."""
        ids: list[str] = []

        def walk(node: Any, depth: int) -> None:
            """Inner walker, limited to depth six, that collects the ids of
            records in an observation carrying a fact table, each id once
            and in order. Once such a record is found its children are not
            searched further, while other dicts and lists are descended."""
            if depth > 6:
                return
            if isinstance(node, dict):
                ident = self.ident(node, False, depth)
                if ident and _fact_block(node) and (ident not in ids):
                    ids.append(ident)
                    return
                for value in node.values():
                    walk(value, depth + 1)
            elif isinstance(node, list):
                for value in node:
                    walk(value, depth + 1)
        walk(observation, 0)
        needs = self.needs_now()
        if not ids or not needs:
            return ''
        many = len(self.items) > 1
        lines = []
        for ident in ids[:12]:
            block = _fact_block(self.full.get(ident) or {}) or {}
            parts = []
            for number, need in needs[:8]:
                prop = need.split(':', 1)[0].strip()
                hits = [f'{k}={str(v)[:80]}' for k, v in block.items() if _names(_stem(prop), _stem(k))]
                tag = f'(item {number}) ' if many else ''
                if hits:
                    parts.append(f'{tag}{prop} -> ' + ', '.join(hits[:3]))
            if parts:
                lines.append(f'{ident}: ' + '; '.join(parts))
        if not lines:
            return ''
        return "[evidence: keys whose names contain a requirement's property; one naming a different property (another part or aspect) decides nothing, and a key with another name may still hold the same property] " + ' | '.join(lines)

    def cart_text(self) -> str:
        """Describes the current cart for the model. When a store cart view was
        seen after the last cart change, it returns that view as clipped
        compact JSON capped at 3000 characters. Otherwise it falls back to
        Cairn's own record of the cart calls, giving each listing with its
        units."""
        if self.cart_view is not None and self.cart_seen_at >= self.cart_at:
            return _dump(_clip(self.cart_view, 300))[:3000]
        return "lines by Cairn's record of the cart calls (listing: units): " + _dump(self.cart_lines)

    def held_units(self, ident: str) -> int:
        """Returns how many units of a listing the cart holds. When a cart view
        is newer than the last cart change, it searches that view for a
        record naming the listing and returns its single quantity-like
        count; otherwise, or when not found, it falls back to the locally
        tracked line count, defaulting to one."""
        if self.cart_view is not None and self.cart_seen_at >= self.cart_at:
            stack: list[Any] = [self.cart_view]
            while stack:
                node = stack.pop()
                if isinstance(node, dict):
                    if ident in [v.strip() for v in node.values() if isinstance(v, str)]:
                        counts = [_count(v) for k, v in node.items() if not isinstance(v, str) and _count(v) is not None and re.search('\\b(?:qty|quantity|count|units?)\\b', _words(k))]
                        if len(counts) == 1:
                            return counts[0]
                    stack += [v for v in node.values() if isinstance(v, (dict, list))]
                elif isinstance(node, list):
                    stack += node
        return self.cart_lines.get(ident, 1)

    def cart_ids(self) -> list[str]:
        """Returns the listing ids now in the cart. When a store cart view was
        seen after the last cart change, it keeps the known rows whose ids
        appear in that view's text. Otherwise it uses the listings in
        Cairn's own record of the cart calls."""
        if self.cart_view is not None and self.cart_seen_at >= self.cart_at:
            text = _dump(self.cart_view)
            return [i for i in self.rows if i in text]
        return list(self.cart_lines)

    def record_of(self, ident: str) -> str:
        """Returns a JSON text of the best known record for an id, preferring
        the full record over the search row. Strings are clipped to 400
        characters and the whole text to 3000, and a fixed placeholder is
        returned when nothing has been seen for that id."""
        record = self.full.get(ident) or self.rows.get(ident)
        return _dump(_clip(record, 400))[:3000] if record else '(no record seen)'

    def others(self, skip: list[str], limit: int=30) -> str:
        """Lists other seen listings for the model as compact clipped lines.
        The order is newest first, or for a cheapest pick fully read
        listings first and then ascending price. Listings in the skip list
        and sold-out ones are left out, and each line uses the full record
        when read, else the search row. Stops at the limit, thirty by
        default, and returns the lines joined."""
        lines = []
        order = list(reversed(self.seen_order))
        if self.brief.get('pick') == 'cheapest':
            order.sort(key=lambda i: (i not in self.full, self.price_of(i) if self.price_of(i) is not None else float('inf')))
        for ident in order:
            if ident in skip or self.sold_out(ident):
                continue
            record = self.full.get(ident) or self.rows.get(ident)
            lines.append(_dump(_clip(record, 160))[:900])
            if len(lines) >= limit:
                break
        return '\n'.join(lines)

    def fit_index(self) -> dict[str, Any]:
        """Builds and caches fit marks for every seen listing by running the
        fit-mark parser over its string values and the string fields of its
        nested blocks. It also gathers, per part name, the codes that
        listings say they additionally fit. The cache is reused until the
        counts of seen rows, full records or page views change, and the
        marks and notes are returned."""
        state = (len(self.seen_order), len(self.full), sum((len(v) for v in self.views.values())))
        if self.fit_cached and self.fit_cached[0] == state:
            return self.fit_cached[1]
        marks: dict[str, dict[str, Any]] = {}
        notes: dict[str, set[str]] = {}
        for ident in self.seen_order:
            record = self.full.get(ident) or self.rows.get(ident) or {}
            text = ' '.join((str(v) for v in record.values() if isinstance(v, str)))
            text += ' ' + '. '.join((f'{k} {v}' for block in record.values() if isinstance(block, dict) for k, v in block.items() if isinstance(v, str)))
            marks[ident] = _fit_marks(text)
            for part, codes in marks[ident]['also']:
                notes.setdefault(part, set()).update(codes)
        self.fit_cached = (state, {'marks': marks, 'notes': notes})
        return self.fit_cached[1]

    def fit_set(self, ident: str, index: dict[str, Any]) -> set[str]:
        # (K7c) the part's own list, its "also fits" notes, and the lists of the parts its page sends the reader on to
        """Collects every device code a part listing is said to work with. It
        follows the part's chain of fit marks, which covers its own page and
        the pages it refers to, adding each mark's compatible list and any
        extra fit notes recorded for that mark's own part code. Returns the
        combined set of codes."""
        kept = index.setdefault('sets', {})  # (T1) rebuilt with the index
        if ident in kept:
            return set(kept[ident])
        found: set[str] = set()
        for mark in self.fit_chain(ident, index)[0]:
            found |= set(mark.get('works') or [])
            if mark.get('own'):
                found |= index['notes'].get(mark['own'], set())
        kept[ident] = frozenset(found)
        return found

    def fit_chain(self, ident: str, index: dict[str, Any]) -> tuple[list[dict[str, Any]], bool]:
        """Follows a listing's compatibility marks through linked model codes,
        returning the chain of marks and whether it broke. Starting from the
        listing's own mark, it hops to the opened listing whose own code
        equals the next code, stopping at a repeated code or the hop limit;
        the second value is True when the next linked listing has not been
        opened."""
        marks = index['marks']
        chain = [marks.get(ident) or {}]
        codes = {chain[0].get('own')} - {''}
        while chain[-1].get('more') and len(chain) <= FIT_HOPS:
            code = chain[-1]['more']
            if code in codes:
                break
            codes.add(code)
            nxt = next((m for i, m in marks.items() if m.get('own') == code and i in self.full), None)
            if nxt is None:
                return chain, True
            chain.append(nxt)
        return chain, False

    def fit_open(self, ident: str, index: dict[str, Any]) -> bool:
        """Reports whether a listing's fit with its linked item is still open.
        It runs the fit-chain check for that listing against the given fit
        index and returns only the second part of the result, the open flag,
        leaving the rest of the verdict unused."""
        return self.fit_chain(ident, index)[1]

    def item_ids(self, number: int) -> list[str]:
        """Lists the ids of seen listings that belong to an item, in the order
        they were first seen. A listing counts when a category field is
        known and the listing's category value matches the item; without a
        category field the list is empty."""
        cat_key = self.category_key()
        item = self.items[number - 1]
        return [i for i in self.seen_order if cat_key and self.owns(item, str((self.rows.get(i) or {}).get(cat_key) or ''))]

    def link_system(self, part: int, main: int, index: dict[str, Any]) -> tuple[int, int, set[str]] | None:
        """Decides whether two linked items share a series system. It tries
        each item as the carrier: most of its listings must carry series
        families, with at least a minimum count and no more than a set
        number of distinct families. If any listing of the other item names
        one of those families, it returns the carrier, the naming item and
        the family set; otherwise None."""
        kept = index.setdefault('systems', {})  # (V1) once per fit index and row count: fit_state() asks for every pair
        key = (part, main, len(self.rows))
        if key not in kept:
            kept[key] = self.link_scan(part, main, index)
        return kept[key]

    def link_scan(self, part: int, main: int, index: dict[str, Any]) -> tuple[int, int, set[str]] | None:
        marks = index['marks']
        for carrier, namer in ((part, main), (main, part)):
            rows = self.item_ids(carrier)
            tagged = [i for i in rows if (marks.get(i) or {}).get('fam')]
            families = {f for i in tagged for f in marks[i]['fam']}
            if len(tagged) < LINK_ROWS or 2 * len(tagged) < len(rows) or len(families) > LINK_FAMILIES:
                continue
            if any((f in families for i in self.item_ids(namer) for f in (marks.get(i) or {}).get('named') or [])):
                return (carrier, namer, families)
        return None

    def link_holds(self, carried: str, namer: str, families: set[str], index: dict[str, Any]) -> bool | None:
        """Judges a series link between two listings for a given set of
        families. It intersects the families the carried listing belongs to
        and the families the naming listing names with that set. Returns
        True when both are non-empty and share a family, False when both are
        non-empty but disjoint, and None when either side gives no family
        evidence."""
        own = set((index['marks'].get(carried) or {}).get('fam') or []) & families
        named = set((index['marks'].get(namer) or {}).get('named') or []) & families
        return bool(own & named) if own and named else None

    def link_faults(self, part: int, main: int, device: str, lines: list[str], index: dict[str, Any]) -> list[str]:
        """Lists series mismatches between a part and a main device across
        chosen lines. When a link system exists between the two items, each
        pairing whose link check is definitely false yields a message naming
        the series each side has or takes, plus up to four seen unsold
        listings of the wanted series, or advice to search that series or
        pick another main item. Returns an empty list when no system is
        found."""
        system = self.link_system(part, main, index)
        if not system:
            return []
        carrier, _, families = system
        marks = index['marks']
        faults = []
        for line in lines:
            carried, namer = (line, device) if carrier == part else (device, line)
            if self.link_holds(carried, namer, families, index) is not False:
                continue
            wanted = set(marks[namer].get('named') or []) & families
            good = [i for i in self.item_ids(carrier) if set(marks[i].get('fam') or []) & wanted and not self.sold_out(i) and i != carried][:4]
            faults.append(f"{carried} is of series {', '.join(sorted(set(marks[carried].get('fam') or []) & families))}, while {namer} takes {', '.join(sorted(wanted))}" + (f"; seen listings of that series: {', '.join(good)}" if good else f"; search that series with the item's words, or take another {self.items[main - 1].name} whose series the wanted lines carry"))
        return faults

    def series_for(self, number: int) -> list[str]:
        """Lists the model families worth searching for an item that is bound
        to another item as part and device. For each such link with a known
        shared system it counts the family and name tags of both members'
        listings that fall inside the system. Families seen on cart lines
        come first, the rest by count, cut to the allowed number of link
        searches."""
        index = self.fit_index()
        marks = index['marks']
        counts: dict[str, int] = {}
        held: list[str] = []
        cart = self.cart_ids()
        for part, main in self.bound:
            system = self.link_system(part, main, index) if number in (part, main) else None
            if not system:
                continue
            for member in (part, main):
                for i in self.item_ids(member):
                    tags = set((marks.get(i) or {}).get('fam') or []) | set((marks.get(i) or {}).get('named') or [])
                    for family in sorted(tags & system[2]):
                        counts[family] = counts.get(family, 0) + 1
                        if i in cart and family not in held:
                            held.append(family)
        return (held + [f for f in sorted(counts, key=lambda f: (-counts[f], f)) if f not in held])[:LINK_SEARCHES]

    def fit_faults(self) -> list[str]:
        """Lists compatibility problems between carted parts and the carted
        device of each bound pair. It needs exactly one device and some
        parts in the cart. Parts without their own fit list are judged by
        series links. Parts with a fit list fail when it covers none of the
        device's model codes, or a barred entry hits them, and the fit is
        not left open; each fault names the codes and suggests unseen
        fitting parts or switching the device."""
        if not self.bound:
            return []
        index = self.fit_index()
        cart = self.cart_ids()
        faults = []
        for part, main in self.bound:
            devices = [i for i in cart if i in self.item_ids(main)]
            parts = [i for i in cart if i in self.item_ids(part)]
            if len(devices) != 1 or not parts:
                continue
            listless = [i for i in parts if not self.fit_set(i, index)]  # (K7e) a part with its own list is judged by it
            linked = self.link_faults(part, main, devices[0], listless, index) if listless else []
            if linked:
                faults += linked
            codes = set(index['marks'].get(devices[0], {}).get('codes') or [])
            if not codes:
                continue
            barred = lambda i: set(index['marks'].get(i, {}).get('bars') or [])
            covers = lambda i: any((_code_hit(p, c) for p in self.fit_set(i, index) for c in codes)) and not any((_code_hit(p, c) for p in barred(i) for c in codes))
            for line in parts:
                fits = self.fit_set(line, index)
                if fits and (not covers(line)) and not self.fit_open(line, index):
                    good = [i for i in self.item_ids(part) if covers(i) and (not self.sold_out(i)) and (i not in cart)][:4]
                    faults.append(f"{line} ({self.items[part - 1].name}) works with {', '.join(sorted(fits)[:4])}, not with {devices[0]} ({', '.join(sorted(codes))})" + (f"; seen parts of that kind that work with it: {', '.join(good)}" if good else '; no seen part of that kind works with it, so look for one or switch the device: ' + self.fit_plan(short=True)))
        return faults

    def fit_plan(self, short: bool=False) -> str:
        """Builds a fit plan note for tasks where parts must fit a main device.
        For each main item it tallies which model codes the unsold part
        listings fit, adding shared series families when a series system
        links them. The top six codes are ranked by how many parts and
        listings name them, with matching device listings shown when seen,
        plus cheapest-set details for cheapest picks. Returns an empty
        string without bindings, otherwise a short joined form or a guidance
        note on searching."""
        if not self.bound:
            return ''
        index = self.fit_index()
        lines = []
        for main in sorted({m for _, m in self.bound}):
            parts = [p for p, m in self.bound if m == main]
            tally: dict[str, dict[int, int]] = {}
            for p in parts:
                for i in self.item_ids(p):
                    if self.sold_out(i):
                        continue
                    for code in sorted(self.fit_set(i, index)):
                        tally.setdefault(code, {}).setdefault(p, 0)
                        tally[code][p] += 1
            for p in parts:
                system = self.link_system(p, main, index)
                for i in self.item_ids(p) if system and system[0] == p else []:
                    for code in sorted(set((index['marks'].get(i) or {}).get('fam') or []) & system[2]) if not self.sold_out(i) else ():
                        tally.setdefault(code, {}).setdefault(p, 0)
                        tally[code][p] += 1
            ranked = sorted(tally.items(), key=lambda kv: (-len(kv[1]), -sum(kv[1].values())))[:6]
            devices = {code: [i for i in self.item_ids(main) if code in ((index['marks'].get(i) or {}).get('named') or []) or any((_code_hit(code, c) for c in index['marks'].get(i, {}).get('codes') or []))][:2] for code, _ in ranked}
            text = '; '.join((f'{code}: ' + ', '.join((f'{n} {self.items[p - 1].name}' for p, n in sorted(per.items()))) + (f" (device seen: {', '.join(devices[code])})" if devices[code] else ' (device not seen yet)') for code, per in ranked))
            if text:
                lines.append(f"codes the {self.items[main - 1].name} candidates' parts name -> {text}")
            sets = self.cheapest_sets(main, parts, index) if self.brief.get('pick') == 'cheapest' else ''
            if sets:
                lines.append(sets)
        if not lines:
            return ''
        return ' | '.join(lines) if short else "[fit plan: a device fits a part when the part's text names the device's model code or another name it is sold as, or when the device's text names the series of the part's code; try one search of a code or series with the item's words, and if it finds nothing list the device's category and read the codes on its rows] " + ' | '.join(lines)

    @_soft('')
    def cheapest_sets(self, main: int, parts: list[int], index: dict[str, Any]) -> str:
        # (K7f) for each named device, the cheapest buyable line of each part that fit_state() proves fits it
        """Prices whole sets of a main device plus its parts and reports the
        cheapest. For each buyable priced device with codes or names, it
        picks for every part the cheapest buyable listing whose fit list
        matches the device codes without a barring match, or which the
        linked system says holds. Sets missing a part are dropped, and the
        cheapest few totals scaled by quantity are returned as one text
        line, or empty when none."""
        options = []
        shelves = {part: sorted(((self.price_of(i), i) for i in self.item_ids(part) if self.price_of(i) is not None and self.buyable(i) and not self.sold_out(i)), key=lambda o: (o[0], o[1])) for part in parts}
        for device in self.item_ids(main):
            marks = index['marks'].get(device, {})
            price = self.price_of(device)
            if not (marks.get('codes') or marks.get('named')) or price is None or not self.buyable(device) or self.sold_out(device):
                continue
            total = price * self.items[main - 1].qty
            picks = [device]
            for part in parts:
                fitting = next((i for _, i in shelves[part] if self.fit_state(i, device, part, main, index) is True), None)
                if not fitting:
                    picks = []
                    break
                picks.append(fitting)
                total += (self.price_of(fitting) or 0.0) * self.items[part - 1].qty
            if picks:
                options.append((total, picks))
        options.sort(key=lambda o: (o[0], o[1]))
        if not options:
            return ''
        return 'lowest whole sets seen, requirements not yet checked: ' + '; '.join((f"{' + '.join(p)} = {t:g}" for t, p in options[:SET_SHOWN]))

    def missing_items(self) -> list[int]:
        """Returns the item numbers the cart does not yet cover, judged by
        category: an item is missing when some stored row's category belongs
        to it but no held cart line's category does. Returns an empty list
        when there is no category field or the cart already holds as many
        lines as items."""
        cat_key = self.category_key()
        ids = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        if not cat_key or len(ids) >= len(self.items):
            return []
        labels = [str(r.get(cat_key) or '') for r in self.rows.values()]
        held = [str((self.rows.get(i) or {}).get(cat_key) or '') for i in ids]
        return [n for n, item in enumerate(self.items, 1) if any((self.owns(item, label) for label in labels)) and (not any((self.owns(item, label) for label in held)))]

    def fill_short_cart(self) -> bool:
        # (E1) the finish holds a cart short of some items: each missing item takes its best pool line
        """Adds lines for items missing from the cart before checkout. It
        returns True at once when nothing is missing. For each missing item
        it takes the top fitting pool line, then checks the cost, builds
        cart calls and makes sure enough steps remain. Any empty pool,
        budget breach, schema fault, failed call or new fit fault after
        carting returns False; success records the added lines and returns
        True."""
        missing = self.missing_items()
        if not missing:
            return True
        cart = self.roles.get('cart') or ''
        kept = {i: self.cart_lines[i] for i in self.cart_ids() if i in self.cart_lines}
        plan: dict[str, int] = {}
        index = self.fit_index() if self.bound else None
        for number in missing:
            pool = self.pick_bound(number, self.commit_pool(number, list(kept) + list(plan)), {**kept, **plan}, index)
            if not pool:
                self.trace.append({'kind': 'fill_none', 'item': number})
                return False
            plan[pool[0]] = self.items[number - 1].qty
        if not self.plan_cost_ok({**kept, **plan}):
            return False
        calls = self.cart_calls({**kept, **plan}, [])
        if not calls or len(calls) + 1 > self.left():
            return False
        for args in calls:
            faults: list[str] = []
            args = _shape(args, self.schemas.get(cart), 'args', faults)
            reply = None if faults else self.act(cart, args)
            if reply is None:
                return False
            self.note_cart(cart, args)
            self.observe(cart, reply.get('observation'))
        self.code_carted.update(plan)
        if self.bound and self.fit_faults():
            self.trace.append({'kind': 'fill_misfit', 'lines': plan})
            return False
        self.trace.append({'kind': 'filled_lines', 'lines': plan})
        return True

    def part_shelves(self) -> None:
        """Separates items that share a shelf name. For an item whose shelf
        matches another item's and whose name roots are unique among items,
        it looks for the one store category label with the same roots as its
        name that differs from its shelf and is used by no other item, and
        moves the item there. Any move clears the owner cache and the cached
        fit plan."""
        cat_key = self.category_key()
        labels = sorted({str(row.get(cat_key) or '').strip() for row in self.rows.values()} - {''}) if cat_key else []
        moved = False
        for item in self.items:
            name = _roots(item.name)
            if not name or not item.shelf.strip() or not any((other is not item and _words(other.shelf) == _words(item.shelf) for other in self.items)):
                continue
            if any((other is not item and _roots(other.name) == name for other in self.items)):
                continue
            own = [label for label in labels if _roots(label) == name and _words(label) != _words(item.shelf)]
            if len(own) == 1 and not any((_words(other.shelf) == _words(own[0]) for other in self.items)):
                self.trace.append({'kind': 'shelf_parted', 'item': item.name, 'from': item.shelf, 'to': own[0]})
                item.shelf = own[0]
                moved = True
        if moved:
            self.owners_seen = {}
            self.fit_cached = None

    def fuller_label(self, number: int, label: str) -> str:
        """Looks for a category label that names an item more fully than the
        given one. Returns empty when the item name has fewer than two
        roots, the label already covers them, there is no category key, or
        the label equals the item's shelf. Otherwise returns the first seen
        category value in sorted order that contains all the item's name
        roots, or empty."""
        cat_key = self.category_key()
        mine = _roots(self.items[number - 1].name)
        if len(mine) < 2 or mine <= _roots(label) or not cat_key or (self.items[number - 1].shelf and _roots(label) == _roots(self.items[number - 1].shelf)):
            return ''
        return next((seen for seen in sorted({str(r.get(cat_key) or '') for r in self.rows.values()}) if seen and mine <= _roots(seen)), '')

    def named_label(self, number: int, label: str) -> str:
        """Returns the store's own spelling of an item's store label when the
        given label differs from it. The spelling is taken from the first
        seen row whose category words match the label words. Returns an
        empty string when the item has no store label, there is no category
        key, or the given label already matches."""
        item = self.items[number - 1]
        cat_key = self.category_key()
        wanted = _words(item.shelf or '')
        if not wanted or not cat_key or _words(label) == wanted:
            return ''
        here = next((str(r.get(cat_key)) for r in self.rows.values() if _words(str(r.get(cat_key) or '')) == wanted), '')
        return here

    def line_faults(self) -> list[str]:
        """Lists problems with the current cart as plain sentences for the
        model, needing held lines and a category key. For each item with
        known rows it flags a missing line, several exclusive lines, a wrong
        quantity, or a line from a weaker label when a fuller one exists;
        when every item is known it also flags lines of an unasked kind.
        Sold-out lines are flagged, and with all prices known so are prices
        or totals over budget but within ten times it."""
        self.adopt_labels()
        cat_key = self.category_key()
        ids = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        if not ids or not cat_key:
            return []
        label = {i: str((self.rows.get(i) or {}).get(cat_key) or '') for i in ids}
        known = {n for n, item in enumerate(self.items, 1) if any((self.owns(item, str(r.get(cat_key) or '')) for r in self.rows.values()))}
        owner = {i: [n for n, item in enumerate(self.items, 1) if self.owns(item, label[i])] for i in ids}
        faults: list[str] = []
        for n, item in enumerate(self.items, 1):
            if n not in known:
                continue
            lines = [i for i in ids if n in owner[i]]
            if not lines:
                faults.append(f'item {n} ({item.name}) has no line in the cart')
            elif len([i for i in lines if owner[i] == [n]]) > 1:
                faults.append(f"item {n} ({item.name}) has {len(lines)} lines ({', '.join(lines)}); keep one")
            for i in lines:
                have = self.held_units(i)
                if owner[i] == [n] and have != item.qty:
                    faults.append(f'{i} is held at {have} unit(s); item {n} ({item.name}) wants {item.qty}')
                fuller = self.fuller_label(n, label[i]) or self.named_label(n, label[i])
                if fuller:
                    faults.append(f'{i} is from {label[i]}, but the store has the label {fuller}, which names item {n} ({item.name}) in full: take the line from there')
        if len(known) == len(self.items):
            for i in ids:
                if not owner[i]:
                    faults.append(f"{i} ({label[i] or 'unknown kind'}) is not a kind the shopper asked for: take it out")
        for i in ids:
            if self.sold_out(i):
                faults.append(f'{i} is sold out')
        prices = {i: self.price_of(i) for i in ids}
        if isinstance(self.budget, (int, float)) and all((p is not None for p in prices.values())):
            if self.brief.get('budget_scope') == 'each':
                over = [i for i in ids if self.budget < prices[i] <= 10 * self.budget]
                faults += [f'{i} costs {prices[i]:g}, over the {self.budget:g} limit for each item' for i in over]
            else:
                total = sum((prices[i] * self.held_units(i) for i in ids))
                if self.budget + 1e-09 < total <= 10 * self.budget:
                    faults.append(f'the total is {total:g}, over the budget of {self.budget:g}')
        return faults

    def count_fixes(self) -> list[tuple[str, int, int]]:
        """Finds cart lines holding the wrong quantity. A line is flagged when
        it holds units, its category belongs to exactly one item, that item
        has only this one cart line, the units differ from the requested
        quantity, and the listing is not sold out. Returns listing, held
        units and wanted quantity for each, or an empty list without a
        category key."""
        cat_key = self.category_key()
        if not cat_key:
            return []
        out = []
        for ident in self.cart_ids():
            have = self.held_units(ident) or 0
            owners = [n for n, item in enumerate(self.items, 1) if self.owns(item, str((self.rows.get(ident) or {}).get(cat_key) or ''))]
            mine = [i for i in self.cart_ids() if (self.cart_lines.get(i, 1) or 0) > 0 and len(owners) == 1 and self.owns(self.items[owners[0] - 1], str((self.rows.get(i) or {}).get(cat_key) or ''))]
            if have > 0 and len(owners) == 1 and (len(mine) == 1) and (have != self.items[owners[0] - 1].qty) and (not self.sold_out(ident)):
                out.append((ident, have, self.items[owners[0] - 1].qty))
        return out

    def fix_counts(self, wrong: list[tuple[str, int, int]]) -> list[str]:
        """Corrects cart quantities that differ from what is wanted. Each wrong
        line is fixed by one set-count call when the cart tool sets counts,
        or by a remove and re-add pair using its mode options; it gives up
        when the tool supports neither, lacks a target or count field, or
        steps are too few. Calls run in order, stopping on shape faults,
        failures or a finished episode, and a summary of each call is
        returned."""
        name = self.roles.get('cart') or ''
        schema = self.schemas.get(name) or {}
        props = schema.get('properties') or {}
        form = self.cart_shape(name)
        target, count, mode = (form['target'], form['count'], form['mode'])
        if not name or not target or (not count):
            return []
        calls: list[dict[str, Any]] = []
        for ident, have, want in wrong:
            if self.cart_sets(name):
                calls.append({target: ident, count: want})
            elif mode and form['on'] and form['off']:
                calls += [{target: ident, mode: form['off'], count: have}, {target: ident, mode: form['on'], count: want}]
            else:
                return []
        if len(calls) + 3 > self.left():
            return []
        done = []
        for args in calls:
            faults: list[str] = []
            args = _shape(args, schema, 'args', faults)
            if faults:
                break
            reply = self.act(name, args)
            if reply is None or self.finished:
                break
            self.note_cart(name, args)
            self.cart_said = _dump(reply.get('observation'))
            self.observe(name, reply.get('observation'))
            done.append(_dump(args) + ' -> ' + self.show(reply.get('observation'))[:300])
        self.trace.append({'kind': 'count_fix', 'calls': done})
        return done

    def check_key(self, ids: list[str]) -> str:
        """Builds a cache key for a cart check from a list of listing ids. The
        ids are sorted and joined, then the current code version is
        appended, so the same cart is judged again after the requirements
        change."""
        return '|'.join(sorted(ids)) + f'#{self.version}'

    def check_cart(self, ids: list[str] | None=None, limit: float=SPEND_SOFT) -> str:
        """Asks a model reviewer whether the current cart, or a planned list of
        ids, meets the request, returning an empty string when this cart and
        version were already checked, no judge model fits the spending
        limit, or the list is empty. The prompt carries the request,
        requirements, cart records, key checks and, on extreme picks, other
        listings seen. A light model screens first when several judges exist
        and escalates only on a fail, and a failing verdict returns a fix
        note naming problems and better listings."""
        lead = ids is not None
        ids = ids if lead else self.cart_ids()
        key = self.check_key(ids)
        if key in self.checked or not self.judges(limit) or (not ids):
            return ''
        self.checked.add(key)
        self.rekey_musts()
        prompt = CHECK + '\n\nREQUEST:\n' + self.request + '\n\nREQUIREMENTS IN FORCE:\n' + self.ledger()
        if lead:
            quantity = '; '.join((f'item {n}: quantity {it.qty}' for n, it in enumerate(self.items, 1)))
            prompt += '\n\nCART (planned, judge these listings as if they were carted at the requested quantities: ' + quantity + '):\n' + ', '.join(ids)
        else:
            prompt += '\n\nCART:\n' + self.cart_text()
        prompt += "\n\nRECORDS OF THE CART'S LISTINGS:\n" + '\n'.join((f'{i}: ' + ('SOLD OUT (the store says it can no longer be bought). ' if self.sold_out(i) else '') + self.record_of(i) for i in ids))
        noted = self.key_notes(ids)
        if noted:
            prompt += '\n\nKEY CHECKS (Cairn compared each requirement with the key that names its property; that key decides):\n' + '\n'.join(noted)
        if self.brief.get('pick') in ('cheapest', 'most', 'least'):
            prompt += '\n\nOTHER LISTINGS SEEN (newest first):\n' + self.others(ids, 15)
        judges = self.judges(limit)
        got = None
        if len(judges) > 1 and not lead and not self.audited and self.brief.get('pick') not in ('cheapest', 'most', 'least'):
            got = self.ask_json(prompt, [LIGHT], 3000)
            if got:
                judges = [HEAVY] if got.get('ok') is False and HEAVY in self.judges(limit) else []
        if judges and not self.no_credit:
            got = self.ask_json(prompt, judges, 3000) or got
        self.trace.append({'kind': 'check', 'cart': ids, 'got': got})
        self.verdicts[key] = bool(got) and got.get('ok') is not False
        if not got or got.get('ok') is not False:
            return ''
        self.leads = [i for i in self.leads if i not in ids]
        problems = [str(p) for p in _items(got.get('problems'))][:5]
        better = [str(b) for b in _items(got.get('better')) if str(b) in self.rows and (not self.sold_out(str(b)))][:4]
        text = 'A careful review says this cart is not right yet: ' + '; '.join(problems or ['see the requirements'])
        if better:
            text += '. Listings that look better: ' + ', '.join(better)
        return text + '. Fix the cart (or show the review is wrong by re-reading the records), then check out.'

    def refuse_trail(self) -> str:
        """Follows page pointers once after the store refuses an order. Returns
        an empty string when this was already done, too few steps are left,
        the hunt time has passed, or no requirement in force points to a
        page whose value is still unknown. Otherwise it runs the trail and
        returns its text with an instruction to search for those values and
        buy what fits."""
        live = {need for _, need in self.needs_now()}
        if self.refuse_trailed or self.left() < TRAIL_ROOM or self.clock() > HUNT_BY or not any((need in live and need not in self.ref_values for _, need in self.refs)):
            return ''
        self.refuse_trailed = True
        text, _ = self.trail(HUNT_BY)
        return text + 'Search for those values now and buy what fits; end without a purchase only if nothing does.' if text else ''

    def early_trail(self) -> str:
        """Follows page pointers early in the run, before any refusal, under a
        smaller trail allowance. It returns an empty string when steps are
        short, the hunt time has passed, or no requirement in force points
        to a page with an unknown value. Otherwise it saves the trail
        counters, runs the trail with the early limit, restores them, logs a
        trace entry and returns the trail text."""
        live = {need for _, need in self.needs_now()}
        if self.left() < TRAIL_ROOM or self.clock() > HUNT_BY or not any((need in live and need not in self.ref_values for _, need in self.refs)):
            return ''
        kept = (self.trails, self.trail_blocks)
        self.trails, self.trail_room = 0, EARLY_TRAILS
        try:
            text, _ = self.trail(HUNT_BY)
        finally:
            (self.trails, self.trail_blocks), self.trail_room = kept, None
        self.trace.append({'kind': 'early_trail', 'left': self.left(), 'values': list(self.ref_values.values())[:3]})
        return text

    def chain_catchup(self) -> None:
        """Re-runs the reference trail when pointer needs still lack resolved
        values and new listings have been opened since the last attempt. It
        skips when fewer than three steps remain, the hunt deadline plus
        grace has passed or the episode is over. It runs one trail pass with
        a one-step room, restores the trail counters afterwards, and traces
        the values found."""
        live = {need for _, need in self.needs_now()}
        if not any((need in live and need not in self.ref_values for _, need in self.refs)):
            return
        if len(self.opened) <= self.chain_mark or self.left() < 3 or self.clock() > HUNT_BY + HUNT_GRACE or self.finished:
            return
        self.chain_mark = len(self.opened)
        kept = (self.trails, self.trail_blocks)
        self.trails, self.trail_room = 0, 1
        try:
            self.trail(HUNT_BY + HUNT_GRACE)
        finally:
            (self.trails, self.trail_blocks), self.trail_room = kept, None
        self.trace.append({'kind': 'chain_catchup', 'values': list(self.ref_values.values())[:3]})

    def link_mismatch(self, ident: str, about: str, chain: tuple[str, ...]=()) -> bool:
        """Checks whether a listing contradicts the description of what a
        pointer should lead to. The model is asked once per listing and
        description whether the page matches, and the missing terms are
        cached when it says no. Returns True when a missing term is neither
        a short name from other listings in the chain nor the same figure in
        another unit on the page. Empty input returns False."""
        if not about.strip() or not ident:
            return False
        mark = f'{ident}|{about}'
        if mark not in self.link_checks:
            record = self.full.get(ident) or self.rows.get(ident) or {}
            got = self.ask_json(LINK_CHECK + '\n\nDESCRIPTION: ' + about + '\n\nPAGE:\n' + _dump(_clip(record, 300))[:3500], [LIGHT, HEAVY], 600)
            self.link_checks[mark] = [str(m).strip().lower() for m in _items(got.get('missing')) if str(m).strip()] if isinstance(got, dict) and got.get('match') is False else []
        not_names = self.not_maker_keys()
        others = {str(v).strip().lower() for i in chain if i and i != ident for k, v in (self.rows.get(i) or {}).items() if isinstance(v, str) and 2 < len(v.strip()) <= 40 and k not in not_names and v.strip().lower() not in NO_NAME}
        page = _dump(self.full.get(ident) or self.rows.get(ident) or {})
        return any((m not in others and (not any((re.search('(?<![a-z0-9])' + re.escape(o) + '(?![a-z0-9])', m) for o in others))) and not self.scaled_same(m, page) for m in self.link_checks[mark]))

    def names_property(self, ident: str, need: str) -> bool:
        """Returns True when every value word of a need's property name appears
        somewhere in a listing's stored record, among its keys or text
        values. The full record is used when known, else the row, and an
        empty property gives False."""
        stack, words = [self.full.get(ident) or self.rows.get(ident) or {}], set()
        while stack:
            node = stack.pop()
            if isinstance(node, dict):
                words |= _value_words(' '.join((str(k) for k in node)))
                stack += list(node.values())
            elif isinstance(node, list):
                stack += node
            elif isinstance(node, str):
                words |= _value_words(node)
        prop = _value_words(need.partition(':')[0])
        return bool(prop) and prop <= words

    def page_read(self, ident: str) -> bool:
        """Tells whether a listing's page has been opened. The id must be among
        opened ids, and when the store has a single-target offer tool, that
        tool must also have been used on this listing, since other views do
        not count as the full page."""
        page = self.roles.get('offer')
        return ident in self.opened and (not page or not self.single_target(page) or page in self.views.get(ident, ()))

    def trail(self, stop: float | None=None) -> tuple[str, bool]:
        """Chases requirements whose value lives on another listing by
        following chains of pages, returning guidance text and a flag. While
        such needs are pending and under the trail count cap, spending cap
        and optional deadline, it sends the model records of opened and
        unopened listings and asks for link chains. Finished chains store
        the found value, chains that point onward or land on a mismatched
        page are noted with what to find next, and unopened links are queued
        for reading."""
        live = {need for _, need in self.needs_now()}
        pending = [need for _, need in self.refs if need in live and need not in self.ref_values]
        if pending:
            self.learn_offer()
        tool = self.roles.get('offer') or self.roles.get('open')
        target = self.single_target(tool)
        seen: list[str] = []
        lost: list[str] = []
        while pending and self.trails < min(6 if self.left() > 15 else 4, self.trail_room or 6) and (self.cost < self.spend_hard) and (stop is None or self.clock() <= stop):
            self.trails += 1
            records = []
            for ident in reversed(self.seen_order):
                record = self.full.get(ident) or self.rows.get(ident) if self.page_read(ident) else None
                if record and len(records) < 45:
                    records.append('OPENED ' + _dump(_clip(record, 300))[:1400])
            for ident in reversed(self.seen_order):
                if len(records) >= 60:
                    break
                if not self.page_read(ident) or not (self.full.get(ident) or self.rows.get(ident)):
                    records.append('ROW ' + (_dump(_clip(self.full[ident], 120))[:700] if ident in self.full else _dump(_clip(self.rows.get(ident), 80))[:300]))
            prompt = TRAIL + '\n\nREQUIREMENTS WITH A VALUE ON ANOTHER LISTING:\n' + '\n'.join(pending)
            prompt += '\n\nRECORDS (newest first):\n' + '\n'.join(records)
            got = self.ask_json(prompt, [LIGHT] + ([HEAVY] if self.cost + HEAVY_ROOM <= self.spend_hard else []), 4500) or {}
            self.trace.append({'kind': 'trail', 'pending': pending, 'got': _clip(got, 150)})
            reach: list[str] = []
            lost = []
            gaps: list[tuple[str, str, tuple[str, ...]]] = []
            for chain in _items(got.get('chains')):
                if not isinstance(chain, dict):
                    continue
                need = next((p for p in pending if p == str(chain.get('need') or '').strip()), None) or (pending[0] if len(pending) == 1 else None)
                if not need:
                    continue
                links = [l for l in _items(chain.get('links')) if isinstance(l, dict)]
                ids = [str(l.get('id') or '').strip() for l in links]
                for k in range(len(links) - 1):
                    if ids[k] and self.page_read(ids[k]) and ids[k + 1] != ids[k]:
                        self.link_next[f'{need}|{ids[k]}'] = (ids[k + 1], str(links[k + 1].get('about') or ''), str(links[k + 1].get('find') or '').strip())
                onward = self.link_next.get(f'{need}|{ids[-1]}') if links and ids[-1] else None
                if onward and all((self.page_read(i) for i in ids)):
                    self.trace.append({'kind': 'link_onward', 'id': ids[-1], 'next': onward[0]})
                    nxt = onward[1] or 'the listing it points at'
                    if onward[0] in self.rows and not self.page_read(onward[0]):
                        reach += [onward[0]] if onward[0] not in reach else []
                    else:
                        gaps.append((nxt, onward[2], tuple((i for i in ids if i))))
                    lost.append(f'{need} -> find {nxt} (the page {ids[-1]} sends this property on to it)' + (f' (search: {onward[2]})' if onward[2] else ''))
                    continue
                about = str(links[-1].get('about') or '') if links else ''
                if links and ids[-1] and all((self.page_read(i) for i in ids)) and (ids[-1] in self.link_wrong or (ids[-1] not in self.link_rejected and self.link_mismatch(ids[-1], about, tuple(ids[:-1])))):
                    if ids[-1] not in self.link_wrong:
                        self.trace.append({'kind': 'link_mismatch', 'id': ids[-1], 'about': about[:120]})
                    self.link_wrong.add(ids[-1])
                    self.link_rejected.add(ids[-1])
                    lost.append(f'{need} -> find {about} (not {ids[-1]}: its page lacks a value that description gives)')
                    gaps.append((about, '', tuple((i for i in ids if i))))
                    continue
                if chain.get('done') is True and links and all((self.page_read(i) for i in ids)) and str(chain.get('value') or '').strip():
                    self.ref_values[need] = str(chain['value']).strip()
                    self.version += 1
                    continue
                if links and all((self.page_read(i) for i in ids)) and (not str(links[-1].get('find') or '').strip()):
                    value = str(chain.get('value') or '').strip()
                    if value or self.names_property(ids[-1], need) or ids[-1] in self.link_rejected:
                        self.ref_values[need] = value or f'as stated on {ids[-1]}'
                        self.version += 1
                        continue
                    self.link_rejected.add(ids[-1])
                    self.trace.append({'kind': 'link_rejected', 'id': ids[-1]})
                    about = str(links[-1].get('about') or '') or 'the listing it points at'
                    lost.append(f"{need} -> find {about} (not {ids[-1]}: its page names no {need.partition(':')[0].strip()})")
                    gaps.append((about, '', tuple((i for i in ids if i))))
                    continue
                closed = [i for i in ids if i in self.rows and not self.page_read(i)]
                if closed:
                    reach += [i for i in closed if i not in reach]
                else:
                    gap = next((l for l, i in zip(links, ids) if i not in self.rows), {})
                    about = str(gap.get('about') or '') or 'the listing it points at'
                    words = str(gap.get('find') or '').strip()
                    lost.append(f'{need} -> find {about}' + (f' (search: {words})' if words else ''))
                    gaps.append((about, words, tuple((i for i in ids if i))))
            pending = [p for p in pending if p not in self.ref_values]
            if not reach and gaps and tool and target and (self.left() > 8) and (self.link_searches < 3):
                reach = self.find_link(*gaps[0])
                if self.trace and self.trace[-1].get('kind') == 'link_known':
                    seen.append(f"{self.trace[-1]['id']}: an opened page of the shop this chain names that shows the values its description gives; read the value from it")
                    lost = lost[1:]
            if not reach or not tool or (not target) or (self.left() < len(reach) + 4) or self.finished:
                break
            for ident in reach[:max(0, min(LINK_OPENS, 6 - len(seen)))]:
                faults: list[str] = []
                args = _shape({target: ident}, self.schemas.get(tool), 'args', faults)
                if faults or self.rushed():
                    break
                reply = self.act(tool, args)
                if reply is None or self.finished:
                    break
                self.observe(tool, reply.get('observation'))
                seen.append(f'{ident}: ' + self.show(reply.get('observation'))[:1500])
        text = ''
        if seen:
            text += '[Cairn opened the pages a requirement points at]\n' + '\n'.join(seen) + '\n'
        if self.ref_values:
            text += '[values read from the pages requirements point at] ' + '; '.join((f'{k} -> {v}' for k, v in self.ref_values.items())) + '\n'
        hold = bool(lost) and self.trail_blocks < (3 if self.left() > 15 else 2) and (self.left() > 5)
        if hold:
            self.trail_blocks += 1
            text += 'The order counts only after every page a requirement points at has been opened in full (a search row is not enough), following each page that refers to a further listing. Still to find and open: ' + ' | '.join(lost[:3]) + ". Search for it by its shop's name together with the values its description gives (the shop's other listings of that kind are not it), open the row of that shop whose page shows those values, apply the value its page gives, then check out."
        return (text, hold)

    def not_maker_keys(self) -> tuple[Any, ...]:
        """Returns the record keys that cannot hold a maker or brand name: the
        id field, the category field and the title field. Any of them may be
        None when that key is not yet known."""
        return (self.id_key, self.category_key(), self.title_key())

    def shop_rows(self, about: str, ids: list[str]) -> list[str]:
        """Picks unopened listings that the description names. For each given
        id it gathers the row's short name-like text values, skipping non-
        maker keys and placeholder names, and keeps the listing when one of
        those names appears as a whole word in the description. Returns the
        matching ids in order."""
        not_names = self.not_maker_keys()
        low = about.lower()
        out = []
        for ident in ids:
            row = self.rows.get(ident) or {}
            names = [str(v).strip() for k, v in row.items() if isinstance(v, str) and 2 < len(v.strip()) <= 40 and k not in not_names and v.strip().lower() not in NO_NAME]
            if ident not in self.opened and any((re.search('(?<![a-z0-9])' + re.escape(n.lower()) + '(?![a-z0-9])', low) for n in names)):
                out.append(ident)
        return out

    def opened_shop(self, about: str) -> list[str]:
        """Finds opened listings whose seller or maker name is mentioned in a
        piece of text. For each opened listing it gathers short string
        values of its row, between three and forty characters, skipping keys
        known not to hold maker names and placeholder values, and checks
        whether any of them appears in the text as a whole word. Returns the
        matching ids in sorted order."""
        not_names = self.not_maker_keys()
        low = about.lower()
        out = []
        for ident in sorted(self.opened):
            row = self.rows.get(ident) or {}
            names = [str(v).strip() for k, v in row.items() if isinstance(v, str) and 2 < len(v.strip()) <= 40 and k not in not_names and v.strip().lower() not in NO_NAME]
            if any((re.search('(?<![a-z0-9])' + re.escape(n.lower()) + '(?![a-z0-9])', low) for n in names)):
                out.append(ident)
        return out

    def unkeyed(self, words: str) -> str:
        """Strips property names from a query so only value words remain. It
        collects fact-table key names and all text words from stored
        records, removes the longest multi-word key names first, one
        occurrence each, then single-word key names that never appear as
        values. Returns the shortened query when something was removed and
        at least two words remain, else an empty string."""
        names: set[str] = set()
        said: set[str] = set()
        for record in list(self.full.values()) + list(self.rows.values()):
            block = _fact_block(record) or {}
            names |= {_words(k) for k in block}
            stack = list(block.values())
            while stack:
                node = stack.pop()
                if isinstance(node, dict):
                    stack += list(node.values())
                elif isinstance(node, list):
                    stack += node
                elif isinstance(node, str):
                    said |= set(re.findall('[a-z0-9]+', node.lower()))
        tokens = str(words or '').split()
        low = [re.sub('[^a-z0-9.\\-]', '', t.lower()) for t in tokens]
        gone: set[int] = set()
        for name in sorted((n.split() for n in names if len(n.split()) >= 2), key=len, reverse=True):
            for i in range(len(low) - len(name) + 1):
                if low[i:i + len(name)] == name and not gone & set(range(i, i + len(name))):
                    gone |= set(range(i, i + len(name)))
                    break
        singles = {n for n in names if len(n.split()) == 1 and n not in said}
        gone |= {i for i, w in enumerate(low) if w in singles}
        kept = [t for i, t in enumerate(tokens) if i not in gone]
        return ' '.join(kept) if gone and len(kept) >= 2 else ''

    def find_link(self, about: str, words: str, chain: tuple[str, ...]=()) -> list[str]:
        """Finds listings that a page-pointer description refers to. An opened
        listing named in the description that holds every value word and
        passes the mismatch check ends the search with an empty list;
        rejected ones are remembered. Otherwise it reuses cached results or
        searches link words, the shop kind and then the first two words,
        paging on when rows miss the values or the result fits one window.
        Rows are filtered by kind words, ranked by values stated, and capped
        at the open limit."""
        not_names = self.not_maker_keys()
        known: list[str] = []
        named = {w for ident in self.shop_rows(about, list(self.rows)) + self.opened_shop(about) for k, v in (self.rows.get(ident) or {}).items() if isinstance(v, str) and len(v.strip()) <= 40 and k not in not_names and v.strip().lower() not in NO_NAME for w in re.findall('[a-z0-9]{3,}', v.lower())}
        values = {w for w in re.findall('[a-z0-9]+', (words or about).lower()) if len(w) >= 3 or w.isdigit()} - named - {'the', 'and', 'with', 'from', 'that', 'comes', 'listing', 'page', 'its', 'for', 'of'}
        for ident in [i for i in self.opened_shop(about) if i not in self.link_rejected and i not in chain]:
            stack, leaves = ([self.full.get(ident) or self.rows.get(ident) or {}], [])
            while stack:
                node = stack.pop()
                if isinstance(node, (dict, list)):
                    stack += list(node.values()) if isinstance(node, dict) else node
                else:
                    leaves.append(str(node))
            text = ' '.join(leaves).lower()
            if values and all((re.search('(?<![a-z0-9])' + re.escape(v) + '(?![a-z0-9])', text) for v in values)):
                if self.link_mismatch(ident, about, chain):
                    self.link_rejected.add(ident)
                    self.trace.append({'kind': 'link_known_rejected', 'id': ident})
                    continue
                self.trace.append({'kind': 'link_known', 'id': ident})
                return []
        plan = self.value_template()
        memo = ' '.join(words.lower().split())
        if memo and memo in self.link_seen:
            known = self.shop_rows(about, self.link_seen[memo])
        elif plan and words:
            tool, base, field = plan
            first = self.link_words(self.unkeyed(words) or words)
            if self.engine_or() is True and first.split():
                first = first.split()[0]
            shop_kind = self.link_kinds if len(self.link_kinds.split()) >= 2 else ''
            for query in [q for q in dict.fromkeys((first, shop_kind, ' '.join(first.split()[:2]))) if q]:
                faults: list[str] = []
                args = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
                if faults:
                    break
                self.link_searches += 1 if query == first else 0
                reply = self.act(tool, args)
                if reply is None:
                    break
                observation = reply.get('observation')
                self.observe(tool, observation)
                self.link_seen[memo] = [i for i, _ in self.records_in(observation)]
                known = self.shop_rows(about, self.link_seen[memo])
                described = lambda ids: any((re.search('(?<![a-z0-9])' + re.escape(v) + '(?![a-z0-9])', _dump(self.rows.get(i) or {}).lower()) for i in ids for v in values))
                whole = self.paging(tool, observation)
                whole = bool(whole and self.window is not None and whole[0] <= self.window)
                if self.link_seen[memo] and (values and not described(known) or whole) and self.left() > 10:
                    pages = self.value_pages(tool, args, observation, max(2, self.walk_room()) if self.window is not None else 2)
                    self.link_seen[memo] += [i for page in pages for i, _ in self.records_in(page)]
                    known = self.shop_rows(about, self.link_seen[memo])
                self.trace.append({'kind': 'link_search', 'words': query[:80], 'rows': known[:4]})
                if self.link_seen[memo]:
                    break
        kind = {w for w in re.findall('[a-z0-9]{3,}', (words or about).lower())} - named - {'the', 'and', 'with', 'from', 'that', 'comes', 'listing', 'page', 'its', 'for'}

        def of_kind(ids: list[str]) -> list[str]:
            """Filters a list of listing ids down to those of the wanted kind.
            With no kind words from the enclosing search, every id passes.
            Otherwise an id is kept only when its stored row text contains
            at least one of the kind words of three or more characters.
            Returns the kept ids in their original order."""
            return [i for i in ids if not kind or kind & set(re.findall('[a-z0-9]{3,}', _dump(self.rows.get(i) or {}).lower()))]
        rows = of_kind(known) or of_kind(self.shop_rows(about, list(reversed(self.seen_order))))
        said = lambda i: sum((1 for v in values if re.search('(?<![a-z0-9])' + re.escape(v) + ('(?![0-9.])' if v.isdigit() else '(?![a-z0-9])'), _dump(self.rows.get(i) or {}).lower())))
        return sorted(rows, key=lambda i: -said(i))[:LINK_OPENS]

    def anchor_view(self) -> None:
        """Opens one listing that a recorded trail of linked listings points to
        but that has not been read yet. It reads the newest trail entry in
        the trace, collects linked ids that are known rows with unread
        pages, and returns quietly when there are none, no offer tool or
        target argument exists, or the run is finished or rushed. Otherwise
        it marks the anchor as done, opens the first unread id and absorbs
        the result."""
        tool = self.offer_tool()
        target = self.single_target(tool)
        last = next((t for t in reversed(self.trace) if isinstance(t, dict) and t.get('kind') == 'trail'), None)
        got = last.get('got') if last and isinstance(last.get('got'), dict) else {}
        unread: list[str] = []
        for chain in _items(got.get('chains')):
            for link in _items(chain.get('links')) if isinstance(chain, dict) else []:
                ident = str(link.get('id') or '').strip() if isinstance(link, dict) else ''
                if ident in self.rows and not self.page_read(ident) and ident not in unread:
                    unread.append(ident)
        if not unread or not tool or not target or self.finished or self.rushed():
            return
        self.anchor_done = True
        faults: list[str] = []
        args = _shape({target: unread[0]}, self.schemas.get(tool), 'args', faults)
        if faults:
            return
        reply = self.act(tool, args)
        if reply is None:
            return
        self.absorb(reply.get('observation'))
        self.trace.append({'kind': 'anchor_view', 'id': unread[0], 'left': self.left()})

    def same_search(self, name: str, args: dict[str, Any]) -> dict[str, Any] | None:
        """Returns a stored reply for a repeated search call when the world has
        not changed since it was kept. Each exact call may be reused at most
        twice and all reuses together are capped; a reused reply is traced
        and returned with the current step number. Returns None otherwise."""
        mark = name + _dump(args)
        kept = self.search_kept.get(mark)
        if not kept or kept[1] != self.world_mark or self.search_reused.get(mark, 0) >= 2:
            return None
        if sum(self.search_reused.values()) >= SEARCH_REUSE:
            return None
        self.search_reused[mark] = self.search_reused.get(mark, 0) + 1
        self.trace.append({'kind': 'search_reused', 'args': _clip(args, 60)})
        return {**kept[2], 'step': self.step}

    def quiet_say(self, seen: Any) -> bool:
        """Tells whether a tool result is just a plain message rather than
        data. A bare string counts, and so does a dict with exactly one
        entry whose value is a string. Any other shape, including multi-key
        dicts and lists, returns False, so such replies are not treated as
        listing content."""
        if isinstance(seen, str):
            return True
        if not isinstance(seen, dict) or len(seen) != 1:
            return False
        value = next(iter(seen.values()))
        return isinstance(value, str)

    def keep_search(self, name: str, args: dict[str, Any], data: dict[str, Any]) -> None:
        """Stores a search reply for later reuse and tracks world changes. A
        quiet shopper reply is ignored; any other non-reading tool call, or
        a reply carrying loose notice lines, bumps the world mark. Page,
        facts and cart-view tools, replies with fewer than two records and
        failures are not stored; other read replies are kept with the data
        version and world mark."""
        seen = data.get('observation')
        readers = {self.roles.get(r) for r in ('search', 'open', 'offer', 'compare', 'cart_view')} | {self.facts_tool()}
        if name == self.roles.get('ask') and name not in readers and self.quiet_say(seen):
            return
        if name not in readers or self.loose_lines(seen):
            self.world_mark += 1
            return
        if name in self.page_tools() or name in (self.facts_tool(), self.roles.get('cart_view')) or len(self.records_in(seen)) < 2 or _failed(seen):
            return
        self.search_kept[name + _dump(args)] = (self.version, self.world_mark, dict(data))

    def link_words(self, words: str) -> str:
        """Reorders the words of a search phrase so the most telling parts come
        first. Phrases under three tokens are returned unchanged. Each
        phrase part is ranked: capitalised names first, then values listings
        state with digits, then other stated values, then numbers and
        lowercase words, and words that only name a category last. The name
        and category parts are also stored for later use, and the reordered
        phrase is returned."""
        tokens = [t for t in str(words or '').split() if t.strip()]
        if len(tokens) < 3:
            return ' '.join(tokens)
        cat_key = self.category_key()
        kinds = set().union(*(_value_words(str(r.get(cat_key) or '')) for r in self.rows.values())) if cat_key else set()
        values: set[str] = set()
        for record in list(self.full.values()):
            for value in (_fact_block(record) or {}).values():
                values |= _value_words(str(value))

        def rank(token: str) -> int:
            """Inner scorer that gives a token a rank class for building link
            searches. Returns 1 for a known value token with digits, 2 for
            one without, 4 for a token made of kind words, 3 for any other
            token with digits or starting in lower case, and 0 for other
            capitalised tokens."""
            own = _value_words(token)
            if own and own <= values:
                return 1 if any((c.isdigit() for c in token)) else 2
            if own and own <= kinds:
                return 4
            if any((c.isdigit() for c in token)):
                return 3
            return 0 if token[:1].isupper() else 3
        parts = self.link_phrases(tokens)
        ordered = sorted(range(len(parts)), key=lambda i: (rank(parts[i][0]), i))
        self.link_kinds = ' '.join((' '.join(parts[i]) for i in range(len(parts)) if rank(parts[i][0]) in (0, 4)))
        return ' '.join((' '.join(parts[i]) for i in ordered))

    @staticmethod
    def link_phrases(tokens: list[str]) -> list[list[str]]:
        """Static helper that groups tokens into short phrases around numbers.
        A token joins the current group, capped at four tokens, when the
        group starts with a digit and either the token is a word of three or
        fewer characters following a number, or it is a number following a
        single-character token; otherwise it starts a new group. Returns the
        list of groups."""
        parts: list[list[str]] = []
        for token in tokens:
            last = parts[-1] if parts else None
            digit = any((c.isdigit() for c in token))
            if last and any((c.isdigit() for c in last[0])) and len(last) < 4:
                after_number = any((c.isdigit() for c in last[-1]))
                if (not digit and len(token) <= 3 and after_number) or (digit and len(last[-1]) <= 1):
                    last.append(token)
                    continue
            parts.append([token])
        return parts

    def learn_offer(self) -> None:
        """Tries to discover which tool opens a single listing when no offer
        role is known. It acts only once, with enough steps and time, and
        only when exactly one unassigned tool takes a single target and does
        not list products. It opens the most recently seen listing not in
        the cart; if the reply is a valid record for that same id, the tool
        becomes the offer role and the view is recorded. The attempt is
        logged either way."""
        if self.roles.get('offer') or self.offer_tried or self.finished or self.left() <= 4 or self.rushed():
            return
        taken = {t for t in self.roles.values() if t}
        spare = [t for t in self.schemas if t not in taken and self.single_target(t) and not self.lists_things(t)]
        if len(spare) != 1:
            return
        self.offer_tried = True
        tool, target = spare[0], self.single_target(spare[0])
        cart = set(self.cart_ids())
        pick = next((i for i in reversed(self.seen_order) if i not in cart and i in self.rows), None)
        if not pick:
            return
        faults: list[str] = []
        args = _shape({target: pick}, self.schemas.get(tool), 'args', faults)
        reply = None if faults else self.act(tool, args)
        seen = (reply or {}).get('observation')
        if isinstance(seen, dict) and self.ident(seen) == pick and not _failed(seen):
            self.roles['offer'] = tool
            self.opened.add(pick)
            self.views.setdefault(pick, set()).add(tool)
            self.observe(tool, seen)
            self.note_view(tool, seen)
            self.offer_seen[pick] = self.step
        self.trace.append({'kind': 'offer_learned' if self.roles.get('offer') == tool else 'offer_tried', 'tool': tool, 'id': pick})

    def offer_tool(self) -> str | None:
        """Returns the tool used to view a listing's live offer: the offer tool
        when the store has one, otherwise the open tool, or None when
        neither exists. It is the tool used to reread carted listings for
        changes."""
        return self.roles.get('offer') or self.roles.get('open')

    def reread_offers(self) -> str:
        """Reopens carted listings whose offer was not viewed in the last two
        steps, or since the last refused checkout, to catch changes, first
        relearning the offer shape when steps allow. With few steps left it
        rereads only never-viewed lines, or none. It stops on shape faults
        or time pressure; changed scalar fields give a line naming the
        listing, the fields and a clipped observation. Returns those lines
        joined, bumping the data version when any changed."""
        if self.cart_ids() and self.left() > 4:
            self.learn_offer()
        tool = self.offer_tool()
        target = self.single_target(tool)
        if not tool or not target:
            return ''
        since = max(self.step - 2, self.refused_at)
        stale = [i for i in self.cart_ids() if self.offer_seen.get(i, -99) < since and i not in self.gone]
        if stale and self.left() < len(stale) + 5:
            stale = [i for i in stale if i not in self.offer_seen] if self.left() >= len([i for i in stale if i not in self.offer_seen]) + 2 else []
        if not stale:
            return ''
        lines = []
        for ident in stale:
            faults: list[str] = []
            args = _shape({target: ident}, self.schemas.get(tool), 'args', faults)
            if faults or self.rushed():
                break
            before = dict(self.rows.get(ident) or {})
            reply = self.act(tool, args)
            if reply is None or self.finished:
                break
            observation = reply.get('observation')
            self.offer_seen[ident] = self.step
            self.observe(tool, observation)
            after = self.rows.get(ident) or {}
            moved = [k for k, v in after.items() if k in before and before[k] != v and (not isinstance(v, (dict, list)))]
            if moved:
                lines.append(f"{ident} changed ({', '.join(moved[:4])}): {_dump(_clip(observation, 300))[:900]}")
        self.trace.append({'kind': 'reread', 'ids': stale, 'changed': len(lines)})
        if lines:
            self.version += 1
        return '\n'.join(lines)

    def sold_out(self, ident: str) -> bool:
        """Returns True when a listing can no longer be bought, either because
        the store marked it unavailable or because it was recorded as gone
        from the cart after selling out. Otherwise returns False. Used to
        keep such listings out of picks, plans and replacement lists."""
        return ident in self.unavailable or ident in self.gone

    def overrides(self, ident: str) -> list[tuple[str, str]]:
        """Finds sentences in a listing that say one of its properties is taken
        from another listing. It walks the row or full record text up to
        four levels deep, splits it into sentences, and matches several
        override patterns, one of which only applies when a marker word is
        present. Returns a list of property and pointer pairs, keeping only
        the first pointer for each property stem."""
        texts: list[str] = []

        def walk(node: Any, depth: int) -> None:
            """Recursive inner helper that collects every string found in a
            node into the enclosing texts list. It descends through dict
            values and list entries, and stops below depth four so deep or
            cyclic structures are not walked forever."""
            if depth > 4:
                return
            if isinstance(node, str):
                texts.append(node)
            elif isinstance(node, dict):
                for value in node.values():
                    walk(value, depth + 1)
            elif isinstance(node, list):
                for value in node:
                    walk(value, depth + 1)
        walk(self.rows.get(ident) or self.full.get(ident) or {}, 0)
        found: list[tuple[str, str]] = []
        for text in texts:
            for sentence in re.split('(?<=[.!?])\\s+(?=[A-Z])', text):
                sentence = sentence.strip()
                m = re.match(OVERRIDE_FOR, sentence, re.I) or re.match(OVERRIDE_TAKE, sentence, re.I)
                if not m and re.search(OVERRIDE_MARK, sentence, re.I):
                    m = re.match(OVERRIDE_TAKEN, sentence, re.I)
                if not m:
                    continue
                prop, pointer = m.group(1).strip().lower(), m.group(2).strip()
                if prop and not any((_stem(prop) == _stem(p) for p, _ in found)):
                    found.append((prop, pointer))
        return found

    def override_hint(self) -> str:
        """Warns the model when a cart listing's page says one of its
        properties comes from another listing. Returns an empty string when
        only the reserve and two spare steps are left. For each cart line it
        checks those properties against the owning item's requirements,
        records each line and property once, and builds up to three
        explanations. Returns a note telling the model to open that other
        listing and keep the line only if its value meets the requirement,
        or an empty string when nothing new turned up."""
        if self.left() <= self.tail() + 2:
            return ''
        needs = self.needs_now()
        cat_key = self.category_key()
        lines = []
        for line in self.cart_ids():
            number = self.owner_of(str((self.rows.get(line) or {}).get(cat_key) or '')) if cat_key else 0
            mine = [need for n, need in needs if not number or n == number]
            for prop, pointer in self.overrides(line):
                mark = f'{line}|{_words(prop)}'
                hit = [need for need in mine if _same_prop(need.split(':', 1)[0], prop)]
                if not hit or mark in self.override_held:
                    continue
                self.override_held.add(mark)
                lines.append(f"the page of {line} says its {prop} comes from another listing ({pointer[:160]}), so the requirement '{hit[0]}' is judged on that listing's {prop}, not on {line}'s own attributes or title")
        if not lines:
            return ''
        self.trace.append({'kind': 'override_hold', 'lines': lines[:3]})
        return '[Cairn] ' + '; '.join(lines[:3]) + '. Find that listing (search its maker, seller or kind), open its page, and keep the cart line only if that value meets the requirement; otherwise replace the line with a listing whose own attributes meet it, then check out.'

    def price_cap(self, ident: str, need: str) -> bool | None:
        """Checks a listing's price against a price-limit need. Returns None
        unless the need's property is a priced cap word, its value holds a
        number and is not a floor, and the listing has a known price;
        otherwise returns True when the price is at or under the stated
        figure."""
        prop, _, value = need.partition(':')
        figure = re.search('\\d[\\d,]*(?:\\.\\d+)?', value)
        if not figure or not re.search('\\b(?:' + CAP_PRICED + ')\\b', prop.lower()) or re.search(FLOOR, value.strip(), re.I) or self.price_of(ident) is None:
            return None
        return (self.price_of(ident) or 0.0) <= float(figure.group().replace(',', '')) + 1e-09

    def shows_need(self, ident: str, need: str) -> str:
        """Returns short evidence that a listing meets a need, or an empty
        string. Price-cap needs answer with the listing price when it fits.
        Otherwise nothing is returned for needs overridden on the listing,
        cheapest-style values, pointer needs or values without roots; with a
        matching fact key it reports that key and value only when the value
        roots are contained in it, and without one it searches the record
        text fields for the value roots."""
        priced = self.price_cap(ident, need)
        if priced is not None:
            return f'price {self.price_of(ident):g}' if priced else ''
        prop, _, value = need.partition(':')
        prop, value = prop.strip(), value.strip()
        if any((_same_prop(prop, p) for p, _ in self.overrides(ident))):
            return ''
        record = self.full.get(ident) or {}
        if not prop or not value or re.search(CHEAP_LIMIT, value.lower()) or any((need == n for _, n in self.refs)):
            return ''
        wanted = _roots(value)
        if not wanted:
            return ''
        block = _fact_block(record) or {}
        keys = [k for k in block if _names(_stem(prop), _stem(k))]
        if keys:
            hit = [k for k in keys if wanted <= _roots(str(block[k]))]
            return f'{hit[0]}={str(block[hit[0]])[:60]}' if hit else ''
        texts = [str(v) for v in record.values() if isinstance(v, str)] + [str(v) for v in block.values()]
        return f'"{value}" in its text' if any((wanted <= _roots(t) for t in texts)) else ''

    def bound_verdict(self, ident: str, prop: str, value: str) -> tuple[bool | None, str]:
        """Judges a bound need, a limit word plus a number and unit, against a
        listing's fact table. Fact keys are ranked by how well they match
        the property, and numbers with the same unit in the best-ranked keys
        are compared, strictly for less, fewer or more than wording and
        inclusively otherwise. Returns True with no reason when all figures
        pass, False with a reason when none do, and None for mixed results,
        no figures, or a value that is not a bound with a unit."""
        found = re.fullmatch('(' + BOUND + ')\\s+(\\d+(?:\\.\\d+)?)\\s*([a-z"]+)?', value)
        if not found or not found.group(3):
            return (None, '')
        side, limit, unit = (found.group(1), float(found.group(2)), found.group(3).rstrip('s'))
        block = _fact_block(self.full.get(ident) or {}) or {}
        ranks = {k: _key_rank(prop, k) for k in block if str(block[k]).strip()}
        top = max(ranks.values(), default=0)
        figures = [float(n) for k, r in ranks.items() if top and r == top for n, u in re.findall('(\\d+(?:\\.\\d+)?)\\s*([a-z"]+)?', str(block[k]).lower().replace(',', '')) if (u or '').rstrip('s') == unit]
        if not figures:
            return (None, '')
        upper = bool(re.fullmatch(UPPER, side))
        strict = side in ('less than', 'fewer than', 'more than')
        held = [(n < limit if strict else n <= limit + 1e-09) if upper else (n > limit if strict else n >= limit - 1e-09) for n in figures]
        if all(held):
            return (True, '')
        return (False, f'its key states {figures[0]:g} {unit}, outside {value!r}') if not any(held) else (None, '')

    def item_of(self, ident: str) -> int:
        """Maps a listing to the number of the requested item it belongs to.
        When a category field is known, the listing's category value from
        its row or full record decides the owner. Without one, a single-item
        task gives 1 and a multi-item task gives 0, meaning unknown."""
        cat_key = self.category_key()
        if cat_key:
            return self.owner_of(str((self.rows.get(ident) or self.full.get(ident) or {}).get(cat_key) or ''))
        return 1 if len(self.items) == 1 else 0

    def key_verdict(self, ident: str, need: str) -> tuple[bool | None, str]:
        """Judges one listing against one need using its fact keys, returning
        True, False or None plus a reason; price caps are checked first, and
        unread listings, pointer needs and long or conditional values give
        None. Model code fits and bound phrases have their own checks, while
        numeric values are compared as ranges or figures against the best-
        matching keys. Word values are matched as options against the top-
        ranked keys with negation handled, and a missing key yields None
        with a note naming a listing of the same kind that carries one."""
        prop, _, value = need.partition(':')
        prop, value = (prop.strip(), ' '.join(value.lower().split()))
        priced = self.price_cap(ident, need) if ident in self.full else None
        if priced is not None:
            return (priced, '' if priced else f'its price {self.price_of(ident):g} is over {value!r}')
        if ident not in self.full or not prop or not value or any((need == n for _, n in self.refs)) or max((len(o.split()) for o in re.split('\\s*(?:,|/|\\bor\\b)\\s*', value)), default=0) > 6 or re.search('\\b(?:if|unless|when)\\b', value):
            return (None, '')
        fit = self.code_fit({**(self.rows.get(ident) or {}), **(self.full.get(ident) or {})}, need)
        if fit is not None:
            return fit
        if re.search('\\b(?:' + BOUND + ')\\b', value):
            return self.bound_verdict(ident, prop, value)
        if re.search('\\d', value):
            block = _fact_block(self.full.get(ident) or {}) or {}
            ranks = {k: _key_rank(prop, k) for k in block if str(block[k]).strip()}
            top = max(ranks.values(), default=0)
            wants = [_figure_words(o) for o in re.split('\\s*(?:,|/|\\bor\\b)\\s*', value) if o.strip()]
            stated = [_figure_words(str(block[k])) for k, r in ranks.items() if top and r == top]
            spans = [_span(o) for o in re.split('\\s*(?:,|/|\\bor\\b)\\s*', value) if o.strip()]
            have = [_span(p) for k, r in ranks.items() if top and r == top for p in re.split('\\s*[,/;]\\s*', str(block[k])) if p.strip()]
            if spans and all(spans) and any(have):
                pairs = [(w, h) for w in spans for h in have if h and w[2] == h[2]]
                if any((w[0] <= h[0] and h[1] <= w[1] and (w[3] or h[0] > w[0] or not h[3]) and (w[4] or h[1] < w[1] or not h[4]) for w, h in pairs)):
                    return (True, '')
                if pairs and not any((h[0] < w[1] and w[0] < h[1] or (h[0] == w[1] and w[4] and h[3]) or (w[0] == h[1] and w[3] and h[4]) for w, h in pairs)):
                    return (False, f'its key states {", ".join((str(block[k]) for k, r in ranks.items() if r == top))[:60]!r}, outside {value!r}')
            return (True, '') if any((w and w <= have for w in wants for have in stated)) else (None, '')
        negated = re.match('not\\s+(.+)$', value)
        core = negated.group(1) if negated else value
        options = [re.sub('^(?:either|else)\\s+', '', o.strip()) for o in re.split('\\s*(?:,|/|\\bor\\b)\\s*', core) if o.strip()]
        wants = [_value_words(o) for o in options]
        if not wants or not all(wants) or any((re.search(OPEN_NOT, o) or re.search('\\b(?:but|except\\w*|any\\w*)\\b', o) for o in options)):
            return (None, '')
        record = {**(self.rows.get(ident) or {}), **(self.full.get(ident) or {})}
        block = _fact_block(self.full.get(ident) or {}) or {}
        wanted = set().union(*wants)
        ranks = {k: _key_rank(prop, k) for k in block if str(block[k]).strip() and not wanted <= _value_words(_words(k))}
        top = max(ranks.values(), default=0)
        named = [(k, str(block[k])) for k, r in ranks.items() if top and r == top]
        if named:
            hit = next(((k, v) for k, v in named if any((_states(w, _value_words(v)) for w in wants))), None)
            if negated:
                whole = ' '.join(re.findall('[a-z0-9]+', value.lower()))
                if whole and any((f' {whole} ' in ' ' + ' '.join(re.findall('[a-z0-9]+', v.lower())) + ' ' for _, v in named)):
                    return (True, '')
                return (False, f'its key {hit[0]} says {hit[1][:60]!r}') if hit else (True, '')
            if hit:
                return (True, '')
            own = _value_words(prop)
            if any(((_value_words(v) & w) - own for _, v in named for w in wants)):
                return (None, '')
            return (False, f'its key {named[0][0]} says {named[0][1][:60]!r}')
        if negated:
            carrier = self.kind_carrier(ident, prop)
            return (None, f'it has no {prop} key (listings of its kind such as {carrier} carry one), so nothing shows its {prop} is {value!r}') if carrier else (None, '')
        cat_key = self.category_key()
        text = _value_words(' '.join([str(v) for k, v in record.items() if isinstance(v, str) and k != cat_key] + [str(v) for k, v in block.items() if re.search(NOT_PROPERTY, _words(k))]))
        if any((_states(w, text) for w in wants)):
            return (True, '')
        if any((_states(w, _value_words(str(v))) for k, v in block.items() for w in wants)):
            return (None, '')
        carrier = self.kind_carrier(ident, prop)
        return (None, f'it has no {prop} key (listings of its kind such as {carrier} carry one) and its own words do not say {value!r}') if carrier else (None, '')

    def candidates(self, number: int) -> list[str]:
        """Ranks the fully read listings that could fill an item. It skips
        sold-out, unbuyable or over-price listings, ones removed for a model
        clash after a code-based add, and ones judged unfit. The rest are
        sorted by most needs passed, then lowest price, and narrowed to
        those under the item's own shelf label when any are."""
        needs = [need for n, need in self.needs_now() if n == number]
        out = []
        for ident in self.item_ids(number):
            if ident not in self.full or self.sold_out(ident) or not self.buyable(ident) or not self.price_fits(ident, number) or (ident in self.model_removed and ident in self.code_carted):
                continue
            verdicts = [self.key_verdict(ident, need)[0] for need in needs]
            if self.unfit(ident, number):
                continue
            out.append((-verdicts.count(True), self.price_of(ident) if self.price_of(ident) is not None else float('inf'), ident))
        return self.own_label([i for _, _, i in sorted(out)], number)

    def names_elsewhere(self, query: str, number: int) -> bool:
        """Checks whether a search query names things that belong elsewhere. It
        gathers the value words of category labels on rows not owned by this
        item, plus words of four or more letters from short name-like fields
        on any row, skipping non-maker keys. Returns True when the query's
        value words overlap that set."""
        words = _value_words(query)
        cat_key = self.category_key()
        item = self.items[number - 1] if 1 <= number <= len(self.items) else None
        others: set[str] = set()
        for row in self.rows.values():
            label = str(row.get(cat_key) or '') if cat_key else ''
            if label and item is not None and not self.owns(item, label):
                others |= _value_words(label)
            for key, value in row.items():
                if key not in self.not_maker_keys() and isinstance(value, str) and 2 < len(value.strip()) <= 40 and len(value.split()) <= 3:
                    others |= {w for w in _value_words(value) if len(w) >= 4}
        return bool(words & others)

    def proven_swap_hint(self) -> str:
        """Offers one hint to replace a carted line whose facts do not prove
        all its item's needs with an opened alternative that does. It is
        skipped once used, for most or least picks, or near the step tail.
        The alternative must fit the price with the rest of the cart and,
        for cheapest picks, cost no more. The hint names the unproven needs
        and suggests the swap at the same quantity, or checking out again if
        the line is right."""
        pick = self.brief.get('pick')
        if self.proof_held or pick in ('most', 'least') or self.left() < self.tail() + 4:
            return ''
        lines = self.cart_ids()
        for line in lines:
            number = self.item_of(line)
            if not number or self.proven(line, number) or any((m.partition('|')[0] == line for m in self.key_marks)):
                continue
            rest = [x for x in lines if x != line]
            cap = self.price_of(line) if pick == 'cheapest' else None
            alts = [i for i in self.candidates(number) if i != line and self.proven(i, number) and self.price_fits(i, number, rest) and (cap is None or (self.price_of(i) or float('inf')) <= cap)]
            if not alts:
                continue
            self.proof_held = True
            missing = [n for k, n in self.needs_now() if k == number and not self.said_only(k, n) and self.key_verdict(line, self.ref_need(n) or n)[0] is not True]
            self.trace.append({'kind': 'proof_hold', 'line': line, 'alt': alts[0]})
            return f"{line} does not show {'; '.join(missing[:3]) or 'every requirement'} on its own attributes, while {alts[0]} (opened) states every requirement in force: put {alts[0]} in its place at the same quantity and check out, or check out again if {line} is right after all."
        return ''

    def twin_label(self, number: int, labels: list[str], said: list[str]) -> int:
        """Picks which of several asked labels is likely the same property as a
        need the shopper stated under another name, returning its index or
        -1. Values are normalised, and only those carried by fewer than
        three different keys count. A label is skipped when it already ranks
        as the need's key or its listings largely overlap the need's
        holders; the label sharing the most values with the need wins and is
        traced."""
        norm = lambda v: ''.join(re.findall('[a-z0-9]+', str(v).lower()))
        blocks = [_fact_block(self.full.get(i) or {}) or {} for i in self.item_ids(number)]
        carriers: dict[str, set[str]] = {}
        for block in blocks:
            for k, v in block.items():
                carriers.setdefault(norm(v), set()).add(_words(k))

        def values(name: str) -> set[str]:
            """Inner helper that collects the normalised values of attribute
            keys related to the given name across the item's attribute
            blocks. Only non-empty values are kept, and only rare ones whose
            set of carriers has fewer than three members. Returns them as a
            set."""
            return {norm(v) for block in blocks for k, v in block.items() if _key_rank(name, k) and norm(v) and len(carriers[norm(v)]) < 3}

        def holders(name: str) -> set[int]:
            """Inner helper that returns the positions of the attribute blocks
            holding at least one key related to the given property name. The
            result is a set of block indexes, used to compare which listings
            carry each label."""
            return {n for n, block in enumerate(blocks) if any((_key_rank(name, k) for k in block))}
        best, top = -1, 0
        for need in said:
            prop = need.partition(':')[0].strip()
            told, mine = values(prop), holders(prop)
            for place, label in enumerate(labels):
                theirs = holders(label)
                if _key_rank(prop, label) or 2 * len(theirs & mine) >= min(len(theirs), len(mine)) > 0:
                    continue
                shared = len(values(label) & told)
                if shared > top:
                    best, top = place, shared
        if best >= 0:
            self.trace.append({'kind': 'twin_label', 'item': number, 'label': labels[best]})
        return best

    def rekey_musts(self) -> None:
        """Moves an item's firm requirements onto the attribute key its read
        listings really use, when at least two listings have attribute
        blocks. A yes or true requirement is rewritten when exactly one
        other key holds the property name as a value in two or more
        listings. Otherwise, when closely named keys exist but none holds
        the wanted value, it looks for one key sharing words with the
        property that holds it in two or more listings and rewrites the
        requirement under that key, bumping the version."""
        for number, item in enumerate(self.items, 1):
            blocks = [_fact_block(self.full.get(i) or {}) or {} for i in self.item_ids(number)]
            blocks = [b for b in blocks if b]
            if len(blocks) < 2:
                continue
            for place, must in enumerate(list(item.musts)):
                prop, _, value = must.partition(':')
                want = ' '.join(value.lower().split())
                if not prop.strip() or not want or must in item.dropped or any((must == n for _, n in self.refs)):
                    continue
                flag = ' '.join(prop.lower().split())
                if re.fullmatch('(?:yes|true)', want) and flag:
                    holders: dict[str, int] = {}
                    for b in blocks:
                        for k in {k for k, v in b.items() if flag in self.value_parts(v) and _words(k) != _words(prop)}:
                            holders[_words(k)] = holders.get(_words(k), 0) + 1
                    if len(holders) == 1 and max(holders.values()) >= 2:
                        item.musts[place] = f'{next(iter(holders))}: {prop.strip()}'
                        self.version += 1
                        self.trace.append({'kind': 'must_rekeyed', 'item': number, 'was': must[:80], 'now': item.musts[place][:80]})
                        continue
                named = [(k, v) for b in blocks for k, v in b.items() if _key_rank(prop, k) >= 2]
                if not named or any((want in self.value_parts(v) for _, v in named)):
                    continue
                homes: dict[str, int] = {}
                for b in blocks:
                    for k in {k for k, v in b.items() if want in self.value_parts(v) and _key_rank(prop, k) < 2 and _value_words(_words(k)) & _value_words(prop)}:
                        homes[_words(k)] = homes.get(_words(k), 0) + 1
                if len(homes) != 1 or max(homes.values()) < 2:
                    continue
                home = next(iter(homes))
                item.musts[place] = f'{home}: {value.strip()}'
                self.version += 1
                self.trace.append({'kind': 'must_rekeyed', 'item': number, 'was': must[:80], 'now': item.musts[place][:80]})

    def value_parts(self, value: Any) -> set[str]:
        """Splits a value into comparable text pieces: the whole lowered,
        space-normalised text plus each part between commas, slashes,
        semicolons or pipes. Returns them as a set, so a multi-option fact
        can be matched one piece at a time."""
        text = ' '.join(str(value).lower().split())
        return {text} | {' '.join(p.split()) for p in re.split('[,/;|]', text) if p.strip()}

    def frame_cut(self, text: str) -> None:
        """Called after a value search finds nothing, it looks for told values
        whose first word is framing rather than meaning. For each told need
        of two or more words fully covered by the query, with a non-numeric,
        non-limit first word that no stored record carries while the
        remaining words all appear in records and are not just the item's
        own name, the first word is dropped. The need is rewritten, the data
        version bumped, and a store advice line queued to search with the
        shorter value."""
        words = _value_words(text)
        seen: set[str] = set()
        for record in list(self.rows.values()) + list(self.full.values()):
            for value in record.values():
                if isinstance(value, (str, int, float)) and not isinstance(value, bool):
                    seen |= _value_words(str(value))
                elif isinstance(value, dict):
                    seen |= _value_words(' '.join((f'{k} {v}' for k, v in value.items())))
        pointers = {n for _, n in self.refs}
        for number, item in enumerate(self.items, 1):
            own = _roots(f'{item.name} {item.shelf or ""}')
            for place, need in enumerate(list(item.told)):
                prop, _, value = need.partition(':')
                tokens = value.split()
                if need in pointers or need in item.dropped or len(tokens) < 2 or re.search('\\d', tokens[0]) or not _value_words(value) <= words:
                    continue
                if re.match(LIMIT_LEAD, value.strip().lower()):
                    continue  # (I3) a limit or a negation is the value's meaning, never its framing
                head, rest = (_value_words(tokens[0]), ' '.join(tokens[1:]))
                if not head or head & seen or not _value_words(rest) or not _value_words(rest) <= seen or _roots(rest) <= own:
                    continue
                item.told[place] = f'{prop.strip()}: {rest}'
                self.version += 1
                self.queued.append(f'(store) no listing carries the word "{tokens[0]}" of the told value "{value.strip()}": the requirement is {prop.strip()}: {rest}; search with that value')
                self.trace.append({'kind': 'frame_cut', 'was': need[:80], 'now': item.told[place][:80]})

    def refresh_told(self) -> None:
        """Rewrites each item's told requirements into the plain value form the
        store uses when a better spelling is known. Pointer needs, dropped
        needs and needs missing a property or value are skipped. When the
        plain value differs and the rewritten need is not already present,
        the need is replaced in place, the version is bumped and the change
        is traced."""
        pointers = {n for _, n in self.refs}
        for number, item in enumerate(self.items, 1):
            for place, need in enumerate(list(item.told)):
                prop, _, value = need.partition(':')
                if need in pointers or need in item.dropped or not prop.strip() or not value.strip():
                    continue
                plain = self.plain_value(number, prop.strip(), value.strip())
                if plain and plain != value.strip() and f'{prop.strip()}: {plain}' not in item.told:
                    item.told[place] = f'{prop.strip()}: {plain}'
                    self.version += 1
                    self.trace.append({'kind': 'told_refreshed', 'was': need[:80], 'now': item.told[place][:80]})

    def cart_frozen(self) -> bool:
        """Decides whether the cart should be locked as final late in the
        episode. It returns False while more than the freeze threshold of
        steps remain, or when the cart is empty, items are missing or lines
        break the budget. It returns True, and traces the freeze, when every
        cart line maps to an item, is proven for it and is not unfit."""
        lines = self.cart_ids()
        if self.left() > CART_FREEZE or not lines or self.short_items() or self.over_lines():
            return False
        frozen = all((self.item_of(i) and self.proven(i, self.item_of(i)) and not self.unfit(i) for i in lines))
        if frozen:
            self.trace.append({'kind': 'cart_frozen', 'left': self.left()})
        return frozen

    def own_label(self, ids: list[str], number: int) -> list[str]:
        """Narrows a list of listing ids to those whose category label exactly
        matches the item's shelf name. The input is returned unchanged when
        there is no category key, no shelf or no exact match, and the left-
        out ids are traced when some were removed."""
        cat_key = self.category_key()
        shelf = _words(self.items[number - 1].shelf or '') if 1 <= number <= len(self.items) else ''
        if not cat_key or not shelf:
            return ids
        label = lambda i: _words(str((self.rows.get(i) or self.full.get(i) or {}).get(cat_key) or ''))
        exact = [i for i in ids if label(i) == shelf]
        if exact and len(exact) < len(ids):
            self.trace.append({'kind': 'own_label', 'item': number, 'left_out': [i for i in ids if i not in exact][:6]})
        return exact or ids

    def price_fits(self, ident: str, number: int=0, rest: list[str] | None=None) -> bool:
        """Checks a listing's price against the budget. Returns True when there
        is no budget or no known price. A per-item budget is checked against
        one unit, a total budget against the item's quantity plus the held
        units of the other given lines. Returns False only when the cost is
        above the budget but at most ten times it, so a far larger cost is
        treated as a unit mix-up and passes."""
        price = self.price_of(ident)
        if not isinstance(self.budget, (int, float)) or price is None:
            return True
        number = number or self.item_of(ident)
        each = self.brief.get('budget_scope') == 'each'
        units = 1 if each else (self.items[number - 1].qty if 1 <= number <= len(self.items) else self.held_units(ident) or 1)
        cost = price * units + (0.0 if each else sum(((self.price_of(i) or 0.0) * (self.held_units(i) or 0) for i in rest or [] if i != ident)))
        return not self.budget + 1e-09 < cost <= 10 * self.budget

    def over_lines(self) -> list[str]:
        """Returns the carted lines that break the budget, most expensive
        first. It needs a numeric budget and known prices for all held
        lines. With a per-item budget it returns lines priced above it;
        otherwise all lines when the cart total exceeds it. Amounts above
        ten times the budget are not reported, giving an empty list."""
        lines = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        if not lines or not isinstance(self.budget, (int, float)) or any((self.price_of(i) is None for i in lines)):
            return []
        dear = sorted(lines, key=lambda i: (-(self.price_of(i) or 0.0), i))
        if self.brief.get('budget_scope') == 'each':
            return [i for i in dear if self.budget + 1e-09 < (self.price_of(i) or 0.0) <= 10 * self.budget]
        total = sum(((self.price_of(i) or 0.0) * (self.held_units(i) or 0) for i in lines))
        return dear if self.budget + 1e-09 < total <= 10 * self.budget else []

    def price_swap(self, spare: int=2) -> str:
        """Swaps the first cart line that now breaks the budget for the
        cheapest fitting candidate of the same item, preferring proven ones.
        Returns empty when there is no cart tool, no over-budget line, the
        episode is over, no candidate fits with the rest of the cart, or
        steps cannot cover the cart calls plus a spare. After running the
        calls it returns a note saying which line was replaced and why."""
        cart = self.roles.get('cart')
        over = self.over_lines()
        if not cart or not over or self.finished:
            return ''
        lines = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        line = over[0]
        number = self.item_of(line)
        rest = [i for i in lines if i != line]
        fits = [i for i in self.candidates(number) if i != line and i not in rest and self.price_fits(i, number, rest)] if number else []
        if not fits:
            self.trace.append({'kind': 'price_swap', 'line': line, 'pick': None})
            return ''
        proven = [i for i in fits if self.proven(i, number)]
        pick = min(proven or fits, key=lambda i: (self.price_of(i) or 0.0, i))
        kept = {i: self.cart_lines.get(i) or self.held_units(i) or 1 for i in rest}
        calls = self.cart_calls({**kept, pick: self.items[number - 1].qty}, [line])
        if not calls or len(calls) + spare > self.left():
            return ''
        for args in calls:
            faults: list[str] = []
            args = _shape(args, self.schemas.get(cart), 'args', faults)
            reply = None if faults else self.act(cart, args)
            if reply is None or self.finished:
                return ''
            self.note_cart(cart, args)
            self.observe(cart, reply.get('observation'))
        self.trace.append({'kind': 'price_swap', 'line': line, 'pick': pick})
        return f'[Cairn] {line} now costs {self.price_of(line):g}, over the budget of {self.budget:g}, so Cairn swapped it for {pick} ({self.price_of(pick):g}), the cheapest opened listing of item {number} ({self.items[number - 1].name}) that fits at its current price.'

    def ref_need(self, need: str) -> str | None:
        """Resolves a page-pointer requirement. Returns None when the
        requirement is not a pointer, an empty string when the pointed page
        has not given its value yet, and otherwise the property name
        followed by the value read from that page."""
        if not any((need == n for _, n in self.refs)):
            return None
        value = self.ref_values.get(need)
        return f"{need.partition(':')[0].strip()}: {value}" if value else ''

    def proof_text(self, ident: str) -> str:
        """Builds a proof line for a listing showing how it meets its item's
        requirements. For each requirement in force that the key check marks
        met, it names the best-ranked attribute key and its value, noting
        when the wording differs from the requirement, or says it is met by
        the title or description when no key ranks. Returns the listing id
        with these parts, or an empty string when none are met."""
        number = self.item_of(ident)
        record = self.full.get(ident) or {}
        block = dict(_fact_block(record) or {})
        parts = []
        for n, need in self.needs_now():
            if n != number or self.key_verdict(ident, need)[0] is not True:
                continue
            prop, _, value = need.partition(':')
            ranks = sorted(((_key_rank(prop, k), k) for k in block if str(block[k]).strip()), reverse=True)
            if ranks and ranks[0][0]:
                said = str(block[ranks[0][1]])
                spelled = '' if _value_words(value) <= _value_words(said) else ' (the same word spelled differently)'
                parts.append(f"'{need.strip()}' by {ranks[0][1]} {said[:50]!r}{spelled}")
            else:
                parts.append(f"'{need.strip()}' by its title or description")
        return f'{ident}: ' + '; '.join(parts) if parts else ''

    def proven(self, ident: str, number: int) -> bool:
        """Returns True when a listing's facts confirm every current need of
        its item. Pointer needs are checked through their pointed value,
        needs marked as said only are skipped, and each remaining need must
        get a definite True key verdict."""
        needs = [self.ref_need(need) if self.ref_need(need) is not None else need for n, need in self.needs_now() if n == number and not self.said_only(n, need)]
        return all((need and self.key_verdict(ident, need)[0] is True for need in needs))

    def unfit(self, ident: str, number: int=0) -> bool:
        """Returns True when a listing clearly breaks one of the current needs
        of its item. Needs only described in passing are skipped. A pointer
        need whose source cannot be resolved counts as a break, otherwise
        the resolved need is used. A need breaks when the key verdict is
        False, when it is unknown because the listing lacks a key its kind
        carries, or when stated figures conflict."""
        number = number or self.item_of(ident)
        for n, need in self.needs_now():
            if n != number or self.said_only(n, need):
                continue
            pointed = self.ref_need(need)
            if pointed == '':
                return True
            need = pointed or need
            ok, why = self.key_verdict(ident, need)
            if ok is False or (ok is None and why.startswith('it has no')) or self.figure_conflict(ident, need):
                return True
        return False

    def prop_carriers(self, number: int, prop: str) -> tuple[int, int]:
        """Counts, among opened listings with a fact table that belong to an
        item's category, how many have a fact key sharing a stem with the
        given property. Returns the number of carriers and the number of
        listings read."""
        cat_key = self.category_key()
        item = self.items[number - 1]
        read = carriers = 0
        for record in self.full.values():
            block = _fact_block(record) or {}
            if not block or (cat_key and not self.owns(item, str(record.get(cat_key) or ''))):
                continue
            read += 1
            carriers += any((_stem(k) & _stem(prop) for k in block))
        return carriers, read

    def said_only(self, number: int, need: str) -> bool:
        """Tells whether a need of an item is only described rather than a firm
        requirement, caching the answer. The cache key includes the item
        number, the need, the counts of full records and rows, and the code
        version, so the answer is recomputed whenever new listings are read
        or the requirements change."""
        mark = (number, need, len(self.full), len(self.rows), self.version)
        if mark not in self.said_cache:
            self.said_cache[mark] = self.described(number, need)
        return self.said_cache[mark]

    def figure_conflict(self, ident: str, need: str) -> bool:
        """Checks whether a listing's best-matching attributes give numbers
        that contradict a requirement's exact figure. Returns False when the
        requirement has no number, uses a bound word, or lists alternatives.
        Otherwise it takes the top-ranked keys for the property and returns
        True when every one states numbers that do not include all the
        required figures; keys with no numbers mean no conflict."""
        prop, _, value = need.partition(':')
        figures = set(re.findall('\\d+(?:\\.\\d+)?', value))
        if not figures or re.search('\\b(?:' + BOUND + ')\\b', value.lower()) or re.search('\\bor\\b|,|/', value):
            return False
        block = _fact_block(self.full.get(ident) or {}) or {}
        ranks = {k: _key_rank(prop.strip(), k) for k in block if str(block[k]).strip()}
        top = max(ranks.values(), default=0)
        stated = [set(re.findall('\\d+(?:\\.\\d+)?', str(block[k]))) for k, r in ranks.items() if top and r == top]
        return bool(stated) and all((s and not figures <= s for s in stated))

    def code_fit(self, record: dict[str, Any], need: str) -> tuple[bool | None, str] | None:
        """Judges a need whose value is a single model code of three words or
        fewer against a listing's compatibility marks. Returns False with a
        reason when the code is on the listing's excluded list, True when it
        is on its works-with list, and False when a works-with list exists
        but omits it. If no opened listing names the code at all it returns
        None outright, otherwise None with a note that this listing has no
        list naming it; other needs return None."""
        raw = need.partition(':')[2].strip()
        codes = _codes(raw)
        if len(codes) != 1 or len(raw.split()) > 3:
            return None
        text = ' '.join([str(v) for v in record.values() if isinstance(v, str)] + [str(v) for v in (_fact_block(record) or {}).values()])
        marks = _fit_marks(text)
        if any((_code_hit(b, codes[0]) for b in marks['bars'])):
            return (False, f'its fits list excludes {raw}')
        if any((_code_hit(w, codes[0]) for w in marks['works'])):
            return (True, '')
        if marks['works']:
            return (False, f'its fits list does not name {raw}')
        if not any((_code_hit(w, codes[0]) for m in self.fit_index()['marks'].values() for w in m.get('works') or [])):
            return None
        return (None, f'it has no fits list naming {raw}')

    def put_back(self) -> list[str]:
        """Lists previously built cart lines that could be put back into the
        cart. A line is offered when it is not already in the cart, its item
        has no cart line yet, it is not sold out, it can be bought and its
        price fits the item; at most one line per item is returned, in build
        order."""
        cart = self.cart_ids()
        have = {self.item_of(i) for i in cart}
        out = []
        for ident in self.built:
            number = self.item_of(ident)
            if ident in cart or number in have or self.sold_out(ident) or not self.buyable(ident) or not self.price_fits(ident, number):
                continue
            have.add(number)
            out.append(ident)
        return out

    @_soft('')
    def page_too(self, name: str, args: dict[str, Any]) -> str:
        """After a fact lookup on a listing, also opens its full offer page
        when a pending pointer requirement needs it. It is skipped unless a
        single-target offer tool exists, the call used the facts tool,
        enough steps remain, and the listing is known, not yet page-read,
        not gone and relevant to a pending pointer. Returns a note with the
        opened page, or empty."""
        page = self.roles.get('offer')
        target = self.single_target(page)
        if not page or not target or name == page or name != self.facts_tool() or self.left() <= self.tail() + 3 or self.finished:
            return ''
        ident = str(args.get(self.single_target(name) or '') or '').strip()
        live = {need for _, need in self.needs_now()}
        pending = [need for _, need in self.refs if need in live and need not in self.ref_values]
        if not ident or ident not in self.rows or self.page_read(ident) or ident in self.gone or not any((self.shop_rows(need, [ident]) for need in pending)):
            return ''
        faults: list[str] = []
        call = _shape({target: ident}, self.schemas.get(page), 'args', faults)
        reply = None if faults else self.act(page, call)
        if reply is None:
            return ''
        seen = reply.get('observation')
        self.observe(page, seen)
        self.note_view(page, seen)
        self.trace.append({'kind': 'page_too', 'id': ident})
        return f'\n[Cairn opened {ident} with {page} too (one step): a page a requirement points at counts only when opened in full, and only that view shows its notes]\n' + self.show(seen)

    def noun_of(self, number: int) -> str:
        """Picks the head noun of an item's name in its spelling-normalised
        form. It takes the last word of the first part before any
        conjunction; if that part is one word and differs from the last word
        of the whole name, it uses the whole-name last word when more of the
        item's stored rows carry it. Returns the normalised noun or an empty
        string."""
        name = _words(self.items[number - 1].name)
        words = re.split('\\s+(?:&|and)\\s+', name)[0].split()
        last = words[-1] if words else ''
        whole = name.split()[-1] if name.split() else ''
        if len(words) == 1 and whole and last != whole:
            cat_key = self.category_key()
            texts = [_value_words(' '.join((str(v) for k, v in (self.rows.get(i) or {}).items() if k != cat_key and isinstance(v, str)))) for i in self.item_ids(number)]
            carried = lambda w: sum((1 for t in texts if next(iter(_value_words(w)), w) in t))
            if carried(whole) > carried(last):
                last = whole
        return next(iter(_value_words(last)), last) if last else last

    def noun_search(self, name: str, args: dict[str, Any], observation: Any) -> str:
        """Retries a search once with the item's noun added when most rows came
        back as other kinds of listing. Returns an empty string when the
        store matches any word, it is not the search tool, there is no
        category key, tries or steps are used up, fewer than three rows came
        back, or the noun is already in the query. It also skips queries
        that name other things and none of the item's words. Otherwise it
        resends the trimmed arguments and returns a note with the new rows."""
        if self.engine_or() is True:
            return ''
        plan = self.search_template() if name == self.roles.get('search') else None
        cat_key = self.category_key()
        if not plan or not cat_key or self.noun_tries >= NOUN_TRIES or self.left() <= self.tail() + 8 or self.finished:
            return ''
        tool, keep, field = plan
        query = args.get(field)
        rows = [r for _, r in self.records_in(observation)]
        if not isinstance(query, str) or len(rows) < 3:
            return ''
        named = [n for n in range(1, len(self.items) + 1) if any((isinstance(v, str) and _words(v) == _words(self.items[n - 1].shelf or '-') for v in args.values()))]
        number = named[0] if named else (1 if len(self.items) == 1 else 0)
        foreign = [r for r in rows if self.owner_of(str(r.get(cat_key) or '')) != number] if named else [r for r in rows if not self.owner_of(str(r.get(cat_key) or ''))]
        noun = self.noun_of(number) if number else ''
        if len(foreign) * 2 < len(rows) or not noun or noun in _value_words(query) or _words(query + ' ' + noun) in self.noun_tried:
            return ''
        item = self.items[number - 1]
        said = [m.partition(':')[2] for m in item.musts + item.told if m not in item.dropped]
        mine = _value_words(item.name + ' ' + (item.shelf or '') + ' ' + ' '.join((v for v in said if len(v.split()) <= 6)))
        if not _value_words(query) & mine and self.names_elsewhere(query, number):
            self.trace.append({'kind': 'noun_skipped', 'query': query[:80]})
            return ''
        self.noun_tries += 1
        self.noun_tried.add(_words(query + ' ' + noun))
        props = (self.schemas.get(name) or {}).get('properties') or {}
        faults: list[str] = []
        again = _shape({k: v for k, v in args.items() if k == field or isinstance((props.get(k) or {}).get('enum'), list) or k in ((self.schemas.get(name) or {}).get('required') or [])} | {field: query + ' ' + noun}, self.schemas.get(name), 'args', faults)
        reply = None if faults else self.act(name, again)
        if reply is None:
            return ''
        seen = reply.get('observation')
        self.observe(name, seen)
        if self.records_in(seen):
            self.searched = (self.searched + [dict(again)])[-8:]
        self.trace.append({'kind': 'noun_search', 'from': query, 'to': again.get(field), 'rows': len(self.records_in(seen))})
        return f"\n[Cairn] Most rows were other kinds of listing, so Cairn searched {again.get(field)!r} once more (one step):\n" + self.show(seen)

    def open_promising(self, number: int) -> int:
        """Opens the most promising unopened listings for an item and returns
        how many were newly opened. Rows are scored by need values stated in
        their text, a code-fit match and presence among unread hits, with
        code-fit exclusions scored below zero. If none score positive and a
        code need exists, a fit search runs first and only stronger rows are
        kept. Picks are capped, and nothing is opened when steps are too
        few."""
        needs = [self.ref_need(need) or need for n, need in self.needs_now() if n == number]
        coded = next((need for need in needs if self.code_fit({}, need) is not None), None)
        hits = {ident: k for k, ident in enumerate(self.unread_hits(number))}

        def score(ident: str) -> int:
            """Scores a listing row for how promising it is to open. A model
            code check against the coded need gives minus one on a clear
            mismatch, which rules it out, and two points on a match. One
            point is added for each need whose value words are stated in the
            row text, and one more when the listing was among search hits."""
            row = self.rows.get(ident) or {}
            fit = self.code_fit(row, coded) if coded else None
            if fit and fit[0] is False:
                return -1
            words = _value_words(' '.join((str(v) for v in row.values() if isinstance(v, str))))
            return (2 if fit and fit[0] else 0) + sum((1 for need in needs if _value_words(need.partition(':')[2]) and _states(_value_words(need.partition(':')[2]), words))) + (1 if ident in hits else 0)
        pool = sorted(((-score(i), hits.get(i, len(hits)), i) for i in self.item_ids(number) if i not in self.full and self.buyable(i)), key=lambda s: s)
        picks = [i for s, _, i in pool if s < 0][:ROW_OPENS]
        if not picks and coded and self.left() > self.tail() + ROW_OPENS + 2:
            self.fit_search(number, coded)
            pool = sorted(((-score(i), hits.get(i, len(hits)), i) for i in self.item_ids(number) if i not in self.full and self.buyable(i)), key=lambda s: s)
            picks = [i for s, _, i in pool if s < -1][:ROW_OPENS]
        if not picks or self.left() <= self.tail() + len(picks) + 1:
            return 0
        before = len(self.full)
        self.fill_facts(picks, self.tail() + 1)
        self.trace.append({'kind': 'open_promising', 'item': number, 'rows': picks, 'opened': len(self.full) - before})
        return len(self.full) - before

    def fit_search(self, number: int, coded: str) -> None:
        """Runs one search for compatible parts using a known pattern related
        to a coded need. It takes the code from the need value and collects
        compatible-with patterns from fit marks that match it but differ,
        returning early without a search plan, without patterns or when this
        code and item were already tried. An enum argument equal to the
        item's shelf is filled in, the query is the first pattern in
        capitals plus the item noun, and the reply is observed and traced."""
        plan = self.search_template() or self.value_template()
        code = _codes(coded.partition(':')[2])[0]
        patterns = sorted({w for marks in self.fit_index()['marks'].values() for w in marks.get('works') or [] if _code_hit(w, code) and w != code})
        if not plan or not patterns or (code, number) in self.fit_searched:
            return
        self.fit_searched.add((code, number))
        tool, base, field = plan
        props = (self.schemas.get(tool) or {}).get('properties') or {}
        args = dict(base)
        for key, spec in props.items():
            options = spec.get('enum') if isinstance(spec, dict) else None
            if isinstance(options, list) and any((_words(str(o)) == _words(self.items[number - 1].shelf or '-') for o in options)):
                args[key] = next((o for o in options if _words(str(o)) == _words(self.items[number - 1].shelf or '-')))
        faults: list[str] = []
        args = _shape({**args, field: patterns[0].upper() + ' ' + self.noun_of(number)}, self.schemas.get(tool), 'args', faults)
        reply = None if faults else self.act(tool, args)
        if reply is not None:
            self.observe(tool, reply.get('observation'))
            self.trace.append({'kind': 'fit_search', 'item': number, 'query': args.get(field), 'rows': len(self.records_in(reply.get('observation')))})

    def value_query(self, number: int) -> str:
        """Builds a short search phrase from an item's current need values.
        Told values that match the item's range words go in as is; for other
        needs, pointer needs are resolved first, a trailing amount after an
        at-most or at-least style limit is kept when the shopper told it,
        and plain values of up to four words are kept unless they hold
        negation, comparison or vague words. The item's noun is added,
        duplicate words removed, and at most six words returned, or an empty
        string when no value was found."""
        amounts, values = [], []
        told = self.items[number - 1].told
        labels = self.range_words(number)[0]
        for n, need in self.needs_now():
            if n == number and need in told and need.partition(':')[2].strip() in labels:
                values.append(need.partition(':')[2].strip())
                continue
            pointed = self.ref_need(need) if n == number else ''
            value = (pointed or need).partition(':')[2].strip() if n == number and pointed != '' else ''
            edge = re.search('\\b(?:at most|at least|no (?:more|less|fewer|greater) than|max(?:imum)?|min(?:imum)?|up to)\\s+(' + AMOUNT + ')\\s*$', value, re.I)
            if edge and need in told:
                amounts.append(edge.group(1).strip())
            elif value and len(value.split()) <= 4 and not re.search('\\b(?:not|no|none|any|n/a|other than|unlike|listing|page|at most|at least|under|over|below|above|less|more|between|within|up to|or)\\b', value, re.I):
                values.append(value)
        words = list(dict.fromkeys(' '.join(amounts + values + [self.noun_of(number)]).split()))
        return ' '.join(words[:6]) if amounts or values else ''

    def need_search(self, number: int) -> bool:
        """Runs one search aimed at an item's plain need values. Values of four
        words or fewer without negation, limit or comparison words are
        gathered; the query is the narrowest word for OR searches, a value
        query, or the values plus the item noun. It skips when there is no
        plan, no usable value, the same query was already run, or steps are
        short; otherwise it searches, absorbs and traces the result and
        returns True."""
        plan = self.search_template() or self.value_template()
        values = []
        for n, need in self.needs_now():
            pointed = self.ref_need(need) if n == number else ''
            value = (pointed or need).partition(':')[2].strip() if n == number and pointed != '' else ''
            if value and len(value.split()) <= 4 and not re.search('\\b(?:not|no|other than|unlike|listing|page|at most|at least|under|over|below|above|less|more|between|within|up to|or)\\b', value, re.I):
                values.append(value)
        query = (self.narrow_best(number) if self.engine_or() is True else '') or self.value_query(number) or ' '.join(dict.fromkeys(' '.join(values + [self.noun_of(number)]).split()))
        mark = (number, query.lower())
        if not plan or not values or mark in self.need_searched or self.left() <= self.tail() + ROW_OPENS + 2:
            return False
        self.need_searched.add(mark)
        tool, base, field = plan
        faults: list[str] = []
        args = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
        reply = None if faults else self.act(tool, args)
        if reply is None:
            return False
        self.observe(tool, reply.get('observation'))
        self.trace.append({'kind': 'need_search', 'item': number, 'query': query, 'rows': len(self.records_in(reply.get('observation')))})
        return True

    def decline_guard(self) -> str:
        # (E1) a decline stands when some item has no pool line after its unopened rows and a value search were read; else
        # the first hold names the candidates and the second commits
        """Holds back an ending without purchase while every item still has a
        fitting candidate. Returns empty after two holds, with few steps or
        without a category key. It first catches up on chains and needs,
        then gathers each item's commit pool, opening promising rows and
        running a need search for empty ones. If any item is left without a
        candidate the ending may go ahead; otherwise the first hold lists
        the candidates and asks the model to buy, and the second places the
        order itself."""
        if self.decline_holds >= 2 or self.left() < 3 or not self.category_key():
            return ''
        self.chain_catchup()
        self.name_needs()
        found = {n: self.commit_pool(n, []) for n in range(1, len(self.items) + 1)}
        for n in [n for n, ids in found.items() if not ids]:
            if self.open_promising(n):
                found[n] = self.commit_pool(n, [])
            if not found[n] and self.need_search(n) and self.open_promising(n):
                found[n] = self.commit_pool(n, [])
        if not all(found.values()):
            self.trace.append({'kind': 'decline_ok', 'no_candidate': [n for n, ids in found.items() if not ids]})
            return ''
        if self.bound and self.commit_basket() is None and self.set_lacking:  # (K1c) the part no set could use, searched again
            for part in self.set_lacking[:2]:
                if self.finished or self.left() <= self.tail() + ROW_OPENS + COMMIT_SPARE + len(self.items):
                    break
                opened = self.open_promising(part)
                if not opened and self.need_search(part):
                    opened = self.open_promising(part)
                self.trace.append({'kind': 'set_hunt', 'part': part, 'opened': opened})
            found = {n: self.commit_pool(n, []) for n in range(1, len(self.items) + 1)}
            if not all(found.values()):  # (K1d) the hunt's reads can take an item's last candidate away
                self.trace.append({'kind': 'decline_ok', 'no_candidate': [n for n, ids in found.items() if not ids]})
                return ''
        self.decline_holds += 1
        late = self.clock() >= WIND_DOWN or self.left() <= self.tail() + len(self.items) + COMMIT_SPARE + 2  # (E1c)
        self.trace.append({'kind': 'decline_held', 'round': self.decline_holds, 'late': late, 'candidates': {n: ids[:3] for n, ids in found.items()}})
        if self.decline_holds == 1 and not late:
            listed = '; '.join((f'item {n} ({self.items[n - 1].name}): ' + ', '.join(ids[:3]) for n, ids in found.items()))
            return f"[Cairn] Ending without a purchase earns nothing while the store has a fitting listing, and no requirement in force fails on these read listings' own attributes: {listed}. Put the best of each item in the cart at the requested quantity (respect the pick rule and any fit between the items) and check out; end without a purchase only if each candidate of some item clearly breaks a requirement (say which)."
        done = self.commit_order('decline_guard')
        if not done and late and self.decline_holds == 1 and self.left() >= 3:  # (R6) the late commit could not run: hold once
            listed = '; '.join((f'item {n} ({self.items[n - 1].name}): ' + ', '.join(ids[:3]) for n, ids in found.items()))
            return f'[Cairn] Steps or time are short, and no requirement in force fails on these read listings: {listed}. Put the best of each item in the cart at the requested quantity and check out now; end without a purchase only if a candidate of every kind clearly breaks a requirement.'
        return ('[Cairn] ' + done) if done else ''

    def breaks_need(self, ident: str) -> bool:
        """Returns True when a listing belongs to a known item and at least one
        current need of that item gets a clear False from the key verdict.
        Unknown verdicts do not count as breaks, and a listing with no
        owning item is never flagged."""
        number = self.item_of(ident)
        return bool(number) and any((self.key_verdict(ident, need)[0] is False for n, need in self.needs_now() if n == number))

    def key_notes(self, ids: list[str]) -> list[str]:
        """Collects notes on why listings may not fit. For each given listing
        it checks every requirement in force for its own item and notes
        those the key check marks failed, with the reason, and those left
        unproven because the listing has no such attribute. Returns the
        condition notes for the listings followed by up to eight of these
        notes."""
        notes = []
        for ident in ids:
            number = self.item_of(ident)
            for n, need in self.needs_now():
                ok, why = self.key_verdict(ident, need) if n == number else (None, '')
                if ok is False:
                    notes.append(f"{ident}: '{need}' is not met: {why}")
                elif ok is None and why.startswith('it has no'):
                    notes.append(f"{ident}: '{need}' is unproven: {why}")
        return self.cond_notes(ids) + notes[:8]

    def item_named(self, phrase: str) -> int:
        """Finds which requested item a phrase refers to and returns its
        number, or 0 when unclear. An exact normalised match on an item's
        name or shelf wins at once. Otherwise each item is scored by shared
        word roots with its name and shelf, and the top item is returned
        only when it shares at least one root and beats the runner-up
        outright."""
        mine = _words(phrase)
        for number, item in enumerate(self.items, 1):
            if mine in (_words(item.name), _words(item.shelf or '-')):
                return number
        roots = _roots(phrase)
        scored = sorted(((len(roots & _roots(item.name + ' ' + (item.shelf or ''))), -n, n) for n, item in enumerate(self.items, 1)), reverse=True)
        return scored[0][2] if scored and scored[0][0] > 0 and (len(scored) < 2 or scored[1][0] < scored[0][0]) else 0

    def fact_said(self, ident: str, prop: str) -> tuple[str, str] | None:
        """Looks up what a fully read listing states for a property. It merges
        the listing's fact block with plain scalar values from any known
        nested fact sections, then ranks non-empty keys by how well their
        names match the property. Returns the best key and its value as
        text, or None when no key matches at all."""
        record = self.full.get(ident) or {}
        block = dict(_fact_block(record) or {})
        for home in self.fact_homes:
            inner = record.get(home)
            if isinstance(inner, dict):
                block.update({k: v for k, v in inner.items() if isinstance(v, (str, int, float)) and not isinstance(v, bool)})
        ranks = sorted(((_key_rank(prop, k), k) for k in block if str(block[k]).strip()), reverse=True)
        return (ranks[0][1], str(block[ranks[0][1]])) if ranks and ranks[0][0] > 0 else None

    def read_conditions(self) -> None:
        """Parses conditional requirements in the request where one item's need
        depends on another item's property, in both if and unless forms. For
        each, it removes requirements and pointers derived from the
        condition from the dependent item, and echoes of it from the other
        item. If that other item already has a fixed value for the property,
        the condition is settled at once and the plain need is added when it
        binds. Otherwise the condition is stored and a rule added to the
        brief saying the cart listing decides it."""
        found = []
        for frame, mode in ((COND_IF, 'if'), (COND_UNLESS, 'unless')):
            for hit in re.finditer(frame, self.request, re.I):
                parts = [g.strip() for g in hit.groups()]
                a, p, vals, b, q, w = parts if mode == 'if' else parts[3:] + parts[:3]
                na, nb = self.item_named(a), self.item_named(b)
                options = [v for v in re.split('\\s*,\\s*|\\s+or\\s+', vals) if v.strip()]
                if na and nb and na != nb and options and q and w:
                    found.append(dict(a=na, p=p, vals=options, b=nb, q=q, w=w, mode=mode, said=hit.group(0)))
        if not found:
            return
        rest = self.request
        for cond in found:
            rest = rest.replace(cond['said'], ' ')
        for cond in found:
            asked = _stem(cond['q'])

            def derived(need: str, cond: dict[str, Any]=cond, asked: frozenset[str]=asked) -> bool:
                prop, _, value = need.partition(':')
                if not (_names(asked, _stem(prop)) or _names(_stem(prop), asked)):
                    return False
                return bool(re.search('\\b(?:if|unless|when)\\b', value, re.I)) or (bool(_value_words(cond['w'])) and _value_words(cond['w']) <= _value_words(value) and cond['w'].lower() not in rest.lower())
            item, owner = self.items[cond['b'] - 1], self.items[cond['a'] - 1]
            gone = [m for m in item.musts if derived(m)]
            item.musts = [m for m in item.musts if m not in gone]
            dropped = [need for n, need in self.refs if n == cond['b'] and derived(need)]
            self.refs = [(n, need) for n, need in self.refs if not (n == cond['b'] and need in dropped)]
            heard = lambda m, cond=cond: _names(_stem(cond['p']), _stem(m.partition(':')[0])) or _names(_stem(m.partition(':')[0]), _stem(cond['p']))
            echo = [m for m in owner.musts if heard(m) and (re.search('\\b(?:if|unless|when)\\b', m, re.I) or any((_value_words(v) and _value_words(v) <= _value_words(m.partition(':')[2]) and v.lower() not in rest.lower() for v in cond['vals'])))]
            owner.musts = [m for m in owner.musts if m not in echo]
            gone += echo
            fixed = next((m.partition(':')[2] for m in owner.musts if heard(m)), None)
            hits = fixed is not None and any((_value_words(v) and _value_words(v) <= _value_words(fixed) for v in cond['vals']))
            plain = f"{cond['q']}: {cond['w']}"
            if fixed is not None:
                if hits == (cond['mode'] == 'if') and plain not in item.musts:
                    item.musts.append(plain)
                self.trace.append({'kind': 'condition_settled', 'cond': f"{cond['said'][:160]} | by {fixed[:60]}", 'binds': hits == (cond['mode'] == 'if'), 'gone': gone + dropped})
                continue
            self.conds.append(cond)
            when = 'only when' if cond['mode'] == 'if' else 'unless'
            rule = f"item {cond['b']} ({item.name}) needs {cond['q']} {cond['w']} {when} the {owner.name}'s (item {cond['a']}) {cond['p']} is {' or '.join(cond['vals'])}: decided by the {owner.name} listing in the cart (one whose {cond['p']} is something else " + ('avoids it' if cond['mode'] == 'if' else 'makes it bind') + '); never a reason to end without a purchase'
            self.brief['rules'] = _items(self.brief.get('rules')) + [rule]
            self.trace.append({'kind': 'condition', 'rule': rule[:200], 'gone': gone + dropped})

    def cond_notes(self, ids: list[str]) -> list[str]:
        """Writes notes on conditional needs that link two items across the
        chosen lines. For each condition whose first item has a line, it
        reads that line's stated fact for the condition property and decides
        whether the condition applies: an if-mode condition binds when a
        value matches, the other mode when none does. Non-binding conditions
        get a note saying so; binding ones say what the second item needs
        and what its line states, citing the request clause."""
        notes = []
        for cond in self.conds:
            heads = [i for i in ids if self.item_of(i) == cond['a']]
            if not heads:
                continue
            said = self.fact_said(heads[0], cond['p'])
            hits = bool(said) and any((_value_words(v) and _value_words(v) <= _value_words(said[1]) for v in cond['vals']))
            binds = hits == (cond['mode'] == 'if')
            shown = f"its {said[0]} is {said[1][:40]!r}" if said else f"it states no {cond['p']}"
            if not binds:
                notes.append(f"{heads[0]}: {shown}, so '{cond['q']}: {cond['w']}' for item {cond['b']} does not bind (the request's clause '{cond['said'][:120]}')")
                continue
            lines = [i for i in ids if self.item_of(i) == cond['b']]
            other = self.fact_said(lines[0], cond['q']) if lines else None
            then = (f"; {lines[0]} states {other[0]} {other[1][:40]!r}" if other else f"; {lines[0]} states no {cond['q']}") if lines else ''
            notes.append(f"{heads[0]}: {shown}, so item {cond['b']} needs {cond['q']} {cond['w']}{then} (the request's clause '{cond['said'][:120]}'; another item {cond['a']} listing avoids it)")
        return notes

    def key_hold(self) -> str:
        """Produces a one-time note telling the model to swap a cart line that
        fails a need on its own keys. It returns an empty string once the
        hold limit is used or steps run short. For a failing line not yet
        flagged under this version, it seeks opened buyable listings of the
        same item that pass every need, fit the budget, keep the series for
        bound items, and on cheapest picks with a missing key cost no more,
        then names the cheapest as the swap."""
        if self.key_holds >= KEY_HOLDS or self.left() <= self.tail() + 3:
            return ''
        cart = self.cart_ids()
        each = self.brief.get('budget_scope') == 'each'
        for line in cart:
            number = self.item_of(line)
            needs = [need for n, need in self.needs_now() if n == number] if number else []
            bad = [(need, why) for need in needs for ok, why in [self.key_verdict(line, need)] if ok is False or (ok is None and why.startswith('it has no'))]
            absent = any((self.key_verdict(line, need)[0] is None for need, _ in bad))
            mark = f'{line}|{self.version}'
            if not bad or mark in self.key_marks:
                continue
            held = sum(((self.price_of(i) or 0.0) * (self.held_units(i) or 0) for i in cart if i != line))
            units = self.held_units(line) or self.items[number - 1].qty
            marks = self.fit_index()['marks'] if any((number in pair for pair in self.bound)) else {}
            series = set((marks.get(line) or {}).get('fam') or [])
            alts = []
            for ident in self.item_ids(number):
                if ident in cart or ident not in self.full or not self.buyable(ident) or self.price_of(ident) is None:
                    continue
                verdicts = {need: self.key_verdict(ident, need)[0] for need in needs}
                if False in verdicts.values() or any((verdicts[need] is not True for need, _ in bad)):
                    continue
                cost = (self.price_of(ident) or 0.0) * (1 if each else units)
                if isinstance(self.budget, (int, float)) and cost + (0.0 if each else held) > self.budget + 1e-09:
                    continue
                if series and not series & set((marks.get(ident) or {}).get('fam') or []):
                    continue
                if absent and self.brief.get('pick') == 'cheapest' and (self.price_of(ident) or 0.0) > (self.price_of(line) or 0.0):
                    continue
                alts.append(ident)
            if not alts:
                continue
            alts.sort(key=lambda i: (self.price_of(i) or 0.0, i))
            self.key_marks.add(mark)
            self.key_holds += 1
            self.trace.append({'kind': 'key_hold', 'line': line, 'bad': bad[:2], 'alts': alts[:3]})
            return f"[Cairn] {line} does not meet '{bad[0][0]}': {bad[0][1]}. The key that names a property decides, whatever the title or another key says. Opened listings of item {number} ({self.items[number - 1].name}) whose own keys state it: {', '.join(alts[:3])}. Take {line} out and add {alts[0]} at {units} unit(s) (the cart tool's own way), then check out; keep {line} only if its value means exactly what the requirement asks."
        return ''

    def cap_cart(self, spare: int=2) -> str:  # spare: steps kept for the finish (a refused first checkout and the second)
        # (E1) near the cap or the clock with items missing from the cart: each missing item takes its best pool line
        """When steps or time run short and some items have no cart line, puts
        the top-ranked commit candidate of each missing item in the cart and
        returns a note to check out now. When items are linked to each other
        it instead commits a complete compatible basket and removes lines
        outside it. Returns empty without a cart tool, a short item or a
        candidate, when the plan breaks the budget, or when steps cannot
        cover the calls plus the spare."""
        self.chain_catchup()
        self.name_needs()
        self.cap_seen = len(self.full)
        cart = self.roles.get('cart')
        short = self.short_items()
        if not cart or not short or self.finished:
            return ''
        kept = {i: self.cart_lines.get(i) or self.held_units(i) or 1 for i in self.cart_ids()}
        plan: dict[str, int] = {}
        drop: list[str] = []
        if self.bound:  # (K2c) the whole basket, the bound items as a fitting set
            whole = self.commit_basket()
            if not whole:
                self.trace.append({'kind': 'cap_cart', 'none_for': short, 'set': True})
                return ''
            drop = [i for i in kept if i not in whole]
            kept = {i: n for i, n in kept.items() if i in whole and whole[i] == n}
            plan = {i: n for i, n in whole.items() if i not in kept}
        for number in short if not self.bound else []:
            pool = self.commit_pool(number, list(kept) + list(plan))
            if not pool:
                self.trace.append({'kind': 'cap_cart', 'none_for': number})
                return ''
            plan[pool[0]] = self.items[number - 1].qty
        if not self.plan_cost_ok({**kept, **plan}):
            return ''
        calls = self.cart_calls({**kept, **plan}, drop)
        if not calls or len(calls) + spare > self.left():
            return ''
        for args in calls:
            faults: list[str] = []
            args = _shape(args, self.schemas.get(cart), 'args', faults)
            reply = None if faults else self.act(cart, args)
            if reply is None or self.finished:
                return ''
            self.note_cart(cart, args)
            self.observe(cart, reply.get('observation'))
        self.code_carted.update(plan)
        self.trace.append({'kind': 'cap_cart', 'lines': plan, 'drop': drop})
        return f"[Cairn] Time or steps are running out and the cart had no line for {len(short)} item(s), so Cairn carted {', '.join((f'{i} x{n}' for i, n in plan.items()))}: read listings that no requirement in force fails on their own attributes. Check out now; end without a purchase only if a line clearly breaks a requirement (say which)."

    def plan_cost_ok(self, plan: dict[str, int]) -> bool:
        """Checks that a planned set of listings and quantities stays within
        budget. With no numeric budget or an empty plan it returns True. For
        a per-item budget it checks the highest unit price; otherwise the
        sum of price times quantity, with unknown prices counted as zero."""
        if not isinstance(self.budget, (int, float)) or not plan:
            return True
        each = self.brief.get('budget_scope') == 'each'
        costs = [(self.price_of(i) or 0.0) * (1 if each else n) for i, n in plan.items()]
        return (max(costs) if each else sum(costs)) <= self.budget + 1e-09

    def direct_order(self) -> str:
        """Checks out directly when the cart looks complete and valid. It needs
        a buy tool, a category field, a non-empty cart, an untried attempt
        and enough steps, and bails when the cart is over budget without a
        price swap, an item lacks a line, line faults exist, or a line
        breaks a need. After a gate check it sends the checkout and returns
        a message saying the order went through, or was refused with the
        store reply and a request to fix and retry."""
        buy = self.roles.get('buy')
        if not buy or self.direct_tried or self.finished or self.left() < 2 or not self.category_key() or not self.cart_ids():
            return ''
        if self.over_lines() and not self.price_swap():
            return ''
        if self.short_items() or self.line_faults() or any((self.item_of(i) and self.need_marks(i, self.item_of(i))[1] for i in self.cart_ids())):
            return ''
        faults: list[str] = []
        args = _shape(dict(self.brief.get('buy_args') or {}), self.schemas.get(buy), 'args', faults)
        if faults:
            return ''
        self.direct_tried = True
        if self.left() >= 2:
            self.gate('order')
        if self.finished or self.left() <= 0:
            return ''
        reply = self.act(buy, args)
        self.trace.append({'kind': 'direct_order', 'reply': _clip(reply, 200)})
        if reply is None:
            return ''
        self.buys += 1
        if not reply.get('finished'):
            self.refused_at = self.step
        seen = reply.get('observation')
        self.observe(buy, seen)
        if self.finished:
            return 'The cart held a line for every item that no requirement in force fails, so Cairn checked it out: ' + self.show(seen)
        return 'The cart held a line for every item that no requirement in force fails, so Cairn sent the checkout; the store refused it: ' + self.show(seen) + '\nApply the change (fix the cart if a line no longer fits) and check out again.'

    def short_items(self) -> list[int]:
        """Returns the item numbers that have no line in the cart, judged by
        which item each carted listing belongs to. Items are numbered from
        one in request order, and an empty result means every item is
        covered."""
        have = {self.item_of(i) for i in self.cart_ids()}
        return [n for n in range(1, len(self.items) + 1) if n not in have]

    def foreign(self, words: str, item: Item) -> bool:
        """Tells whether a category label clearly belongs to a different store
        category than the item's own shelf. The store's enum labels are
        cached on first use. It returns True only when the item has a shelf,
        the shelf differs from the given words, and both the shelf and the
        words are labels the store itself defines."""
        if self.label_words is None:
            self.label_words = {_words(x) for x in self.labels()}
        shelf = _words(item.shelf or '')
        return bool(shelf) and shelf != words and shelf in self.label_words and words in self.label_words

    def cheap_swap(self) -> str:
        """Under a cheapest pick rule, makes at most one swap of a cart line
        for a cheaper opened listing of the same item that passes every need
        in force and stays within budget. Lines of bound items are skipped,
        and a cart tool and steps beyond the reserve are required. The
        cheapest fit replaces the line through cart calls, and a note
        explaining the swap is returned, or empty when no swap was made."""
        self.name_needs()
        if self.brief.get('pick') != 'cheapest' or self.cheap_swaps >= 1 or self.left() <= self.tail() + 3 or not self.roles.get('cart'):
            return ''
        cart = self.cart_ids()
        each = self.brief.get('budget_scope') == 'each'
        units = {i: self.cart_lines.get(i) or self.held_units(i) or 1 for i in cart}
        for line in cart:
            number, price = (self.item_of(line), self.price_of(line))
            if not number or price is None or any((number in pair for pair in self.bound)):
                continue
            needs = [need for n, need in self.needs_now() if n == number]
            held = sum(((self.price_of(i) or 0.0) * units[i] for i in cart if i != line))
            fits = [i for i in self.item_ids(number) if i in self.full and i not in cart and self.buyable(i) and (self.price_of(i) if self.price_of(i) is not None else price) < price and all((self.key_verdict(i, need)[0] is True for need in needs))]
            fits = [i for i in fits if not isinstance(self.budget, (int, float)) or (self.price_of(i) or 0.0) * (1 if each else units[line]) + (0.0 if each else held) <= self.budget + 1e-09]
            if not fits:
                continue
            pick = min(fits, key=lambda i: (self.price_of(i) or 0.0, i))
            calls = self.cart_calls({**{i: units[i] for i in cart if i != line}, pick: units[line]}, [line])
            if not calls or len(calls) + 2 > self.left():
                continue
            name = self.roles['cart']
            for args in calls:
                faults: list[str] = []
                args = _shape(args, self.schemas.get(name), 'args', faults)
                reply = None if faults else self.act(name, args)
                if reply is None or self.finished:
                    return ''
                self.note_cart(name, args)
                self.observe(name, reply.get('observation'))
            self.cheap_swaps += 1
            self.trace.append({'kind': 'cheap_swap', 'line': line, 'pick': pick})
            self.swapped_in.add(pick)
            return f"[Cairn] The pick rule is the cheapest: {pick} at {self.price_of(pick):g} (opened; its own attributes or its own words state every requirement in force) is cheaper than {line} at {price:g} in the same category, so Cairn put {pick} in the cart instead of {line}: no key of it contradicts a requirement and its own words state the rest, which is how a listing without that key is read. Keep it; checking out."
        return ''

    def fit_proven(self, line: str, device: str, part: int, main: int, index: dict[str, Any]) -> bool:
        """Reports whether a part listing is proven to fit a device listing for
        a bound part and main item pair. It asks the fit-state check using
        the fit index and returns True only when that state is definitely
        true, so unknown and failed states both count as not proven."""
        return self.fit_state(line, device, part, main, index) is True

    def fit_state(self, line: str, device: str, part: int, main: int, index: dict[str, Any]) -> bool | None:
        # (K7d) one part-device pair on the store's own words: named (True), a complete list naming others (False), unknown
        """Decides whether one part listing fits one device listing using the
        listings' own compatibility wording: True when named, False when
        excluded or left off a complete list, None when unknown. Without a
        fits list on the line, a series link system between the items
        decides. Otherwise the device's codes are checked against the line's
        excluded and fits lists; when neither names them, an open list gives
        None and a closed one False."""
        fits = self.fit_set(line, index)
        system = self.link_system(part, main, index) if not fits else None  # (K7e) the part's own list first
        if system:
            carried, namer = (line, device) if system[0] == part else (device, line)
            return self.link_holds(carried, namer, system[2], index)
        codes = set((index['marks'].get(device) or {}).get('codes') or [])
        if not codes or not fits:
            return None
        bars = set((index['marks'].get(line) or {}).get('bars') or [])
        if any((_code_hit(p, c) for p in bars for c in codes)):
            return False
        if any((_code_hit(p, c) for p in fits for c in codes)):
            return True
        return None if self.fit_open(line, index) else False

    def pick_bound(self, number: int, pool: list[str], chosen: dict[str, int], index: dict[str, Any] | None) -> list[str]:
        # (K7d) a pool ordered against the chosen lines the item is bound with: misfits out, proven fits first
        """Reorders an item's candidate pool against the already chosen lines
        it is bound to by a fit. Without bindings, an index or any chosen
        partner, the pool is returned unchanged. Each candidate's fit state
        is checked against every chosen partner, as part or as device;
        candidates with any known misfit are dropped, and the rest are
        sorted by how many fits are unknown, keeping pool order on ties."""
        if not self.bound or index is None:
            return pool
        pairs = []
        for part, main in self.bound:
            if number == part:
                pairs += [(True, i, part, main) for i in chosen if self.item_of(i) == main]
            elif number == main:
                pairs += [(False, i, part, main) for i in chosen if self.item_of(i) == part]
        if not pairs:
            return pool
        ranked = []
        for k, ident in enumerate(pool):
            states = [self.fit_state(ident, other, part, main, index) if is_part else self.fit_state(other, ident, part, main, index) for is_part, other, part, main in pairs]
            if False in states:
                continue
            ranked.append((states.count(None), k, ident))
        return [i for _, _, i in sorted(ranked)]

    def stated_line(self, ident: str, number: int, rest: list[str]) -> bool:
        """Checks whether a listing can stand as a cart line on stated facts
        alone. It must be fully read, not sold out, buyable and priced,
        break no requirement in force and leave none loose, and fit the
        budget together with the other given lines. Returns True only when
        all of that holds."""
        if ident not in self.full or self.sold_out(ident) or not self.buyable(ident) or self.price_of(ident) is None:
            return False
        met, broken, loose = self.need_marks(ident, number)
        return not broken and not loose and self.price_fits(ident, number, rest)

    def set_swap(self) -> str:
        # K8: the pick rule is the cheapest and some items are bound: the cheapest whole proven set replaces the cart's
        """For cheapest picks where parts are bound to a device, replaces the
        cart with the cheapest set whose fit is fully proven. Returns an
        empty string when the rule differs, nothing is bound, swaps are used
        up, or steps are short. For each standing device listing it picks
        the cheapest standing part listing proven to fit, keeps unbound
        lines, and keeps the lowest total. It swaps only when that set is
        strictly cheaper and different, sends the cart calls, and returns a
        note unless fit faults appear."""
        cart_tool = self.roles.get('cart')
        if self.brief.get('pick') != 'cheapest' or not self.bound or self.set_swaps >= SET_SWAPS or not cart_tool or self.left() <= self.tail() + 3:
            return ''
        index = self.fit_index()
        cart = self.cart_ids()
        units = {i: self.cart_lines.get(i) or self.held_units(i) or 1 for i in cart}
        tied = sorted({n for pair in self.bound for n in pair})
        kept = {i: n for i, n in units.items() if self.item_of(i) not in tied}
        now = sum(((self.price_of(i) or 0.0) * n for i, n in units.items()))
        best: tuple[float, dict[str, int]] | None = None
        for main in sorted({m for _, m in self.bound}):
            parts = [p for p, m in self.bound if m == main]
            if any((p == main for p in parts)) or set(tied) - set(parts) - {main}:
                return ''
            for device in self.item_ids(main):
                if not self.stated_line(device, main, list(kept)):
                    continue
                plan = {**kept, device: self.items[main - 1].qty}
                for part in parts:
                    fitting = sorted(((self.price_of(i) or 0.0, i) for i in self.item_ids(part) if self.stated_line(i, part, list(plan)) and self.fit_proven(i, device, part, main, index)))
                    if not fitting:
                        plan = {}
                        break
                    plan[fitting[0][1]] = self.items[part - 1].qty
                if not plan or not self.plan_cost_ok(plan):
                    continue
                total = sum(((self.price_of(i) or 0.0) * n for i, n in plan.items()))
                if best is None or (total, sorted(plan)) < (best[0], sorted(best[1])):
                    best = (total, plan)
        if best is None or best[0] >= now - 1e-09 or set(best[1]) == set(cart):
            return ''
        total, plan = best
        drop = [i for i in cart if i not in plan]
        calls = self.cart_calls(plan, drop)
        if not calls or len(calls) + 2 > self.left():
            return ''
        for at, args in enumerate(calls):
            faults: list[str] = []
            args = _shape(args, self.schemas.get(cart_tool), 'args', faults)
            reply = None if faults else self.act(cart_tool, args)
            if reply is None or self.finished:
                if at and not self.finished:
                    self.swap_hold = '[Cairn] Cairn began setting the cart to a cheaper whole set and a cart call failed, so the cart may be part changed: view the cart, make every item whole at its quantity, then check out.'
                return ''
            self.note_cart(cart_tool, args)
            self.observe(cart_tool, reply.get('observation'))
        self.set_swaps += 1
        self.code_carted.update(plan)
        self.swapped_in.update(plan)
        misfit = self.fit_faults()
        self.trace.append({'kind': 'set_swap', 'from': sorted(cart), 'to': plan, 'total': round(total, 2), 'was': round(now, 2), 'misfit': misfit[:2]})
        lines = ', '.join((f'{i} x{n}' for i, n in plan.items()))
        if misfit:
            self.swap_hold = f"[Cairn] Cairn set the cart to the cheaper whole set {lines}, but the fit check now reports: {'; '.join(misfit[:2])}. Replace the line it names with one that fits (or put the earlier set back), then check out."
            return ''
        return f"[Cairn] The pick rule is the lowest total: the whole set {lines} costs {total:g} against {now:g} for the cart's set; each line is opened, states every requirement in force, and each part's own page names the device it goes with, so Cairn set the cart to it."

    def cheaper_fit_hint(self) -> str:
        """For cheapest picks, looks for opened, buyable listings in the same
        category as each carted line that cost less, keep the cart within
        budget, and show every need of that line's item. It skips items tied
        to a price bound, repeats for the same data version and swap set,
        and stops when the hold count or step room runs out. Returns a hint
        naming each cheaper listing with its evidence and telling the model
        to swap it in at the same units and check out, or an empty string."""
        if self.brief.get('pick') != 'cheapest' or self.cheap_holds >= CHEAP_HOLDS or self.left() <= self.tail() + 2:
            return ''
        cat_key = self.category_key()
        if not cat_key:
            return ''
        cart = self.cart_ids()
        needs = self.needs_now()
        units = {i: self.cart_lines.get(i) or 1 for i in cart}
        prices = {i: self.price_of(i) for i in cart}
        found = []
        for line in cart:
            price, kind = prices[line], str((self.rows.get(line) or {}).get(cat_key) or '').strip().lower()
            number = self.owner_of(str((self.rows.get(line) or {}).get(cat_key) or ''))
            if price is None or not kind or not number:
                continue
            if any((number in pair for pair in self.bound)):
                continue
            mine = [need for n, need in needs if n == number]
            best = None
            for ident in self.full:
                if ident in cart or not self.buyable(ident) or str((self.rows.get(ident) or self.full.get(ident) or {}).get(cat_key) or '').strip().lower() != kind:
                    continue
                cost = self.price_of(ident)
                if cost is None or cost >= price or (best and cost >= best[1]):
                    continue
                if isinstance(self.budget, (int, float)) and all((p is not None for p in prices.values())):
                    total = cost if self.brief.get('budget_scope') == 'each' else sum((prices[i] * units[i] for i in cart if i != line)) + cost * units[line]
                    if total > self.budget + 1e-09:
                        continue
                shown = [self.shows_need(ident, need) for need in mine]
                if all(shown):
                    best = (ident, cost, shown)
            if best:
                found.append((line, price, units[line], best))
        if not found:
            return ''
        mark = f'{self.version}|' + '|'.join(sorted((b[0] for _, _, _, b in found)))
        if mark in self.cheap_marks:
            return ''
        self.cheap_marks.add(mark)
        self.cheap_holds += 1
        self.trace.append({'kind': 'cheap_hold', 'swaps': [(line, b[0]) for line, _, _, b in found]})
        parts = [f"{b[0]} at {b[1]:g} (opened; its record shows " + ('; '.join(b[2]) if b[2] else 'the item\'s category') + f") is cheaper than the cart line {line} at {price:g} in the same category" for line, price, _, b in found]
        swaps = '; '.join((f'take out {line} and add {b[0]} at {n} unit(s)' for line, _, n, b in found))
        return '[Cairn] The pick rule is the cheapest. ' + '. '.join(parts) + f'. Unless its record breaks a requirement in force, {swaps} (the cart tool\'s own way), then check out.'

    def swap_hint(self) -> str:
        """Warns the model when cart lines have become sold out and suggests
        replacements. It returns an empty string when no new sold-out line
        is in the cart. Otherwise it marks those lines as gone, drops them
        from leads, bumps the version and asks for replacement picks. The
        note then varies: a quick two-call swap when few steps remain, a
        one-search price check first on cheapest picks, a direct swap when
        picks exist, or a plea to search for a fitting listing."""
        lost = [i for i in self.cart_ids() if i not in self.gone and self.sold_out(i)]
        if not lost:
            return ''
        for ident in lost:
            self.gone[ident] = self.step
        self.leads = [i for i in self.leads if i not in lost]
        self.version += 1
        picks = self.replacements(lost)
        text = f"[Cairn] Sold out now: {', '.join(lost)} (the store shows it cannot be bought). It will not come back, so do not open it again."
        if picks and self.left() <= 6:
            return text + f" Few steps are left: in this turn add {picks[0]} at the requested quantity and remove the sold-out line (two calls), then check out. Other listings already read that appear to fit: {', '.join(picks[1:]) or 'none'}."
        if picks and self.brief.get('pick') == 'cheapest':
            return text + f" Listings already read that appear to fit that item instead, cheapest first: {', '.join(picks)}. The pick rule is the cheapest, so unless you have already seen the whole fitting set, run one search under {picks[0]}'s price (the search's maximum price, if it has one) before you swap the sold-out line for the cheapest fitting listing."
        if picks:
            return text + f" Listings already read that appear to fit that item instead: {', '.join(picks)}. In this turn take the sold-out line out of the cart and add {picks[0]} at the requested quantity, then check out."
        return text + ' Remove that line from the cart and add the best other listing that fits; search for one if none you have read fits.'

    def find_sold(self) -> str:
        """Handles a store note that something in the cart is unavailable
        without naming which line. Returns empty when a cart line is already
        known sold out. With one line it opens that listing's offer page and
        reads the stock field: if it still shows buyable it returns advice
        to keep it and check out again, otherwise it marks it unavailable.
        With several lines it rereads their offers."""
        ids = [i for i in self.cart_ids() if i not in self.gone]
        if any((self.sold_out(i) for i in ids)):
            return ''
        if len(ids) == 1:
            tool = self.offer_tool()
            target = self.single_target(tool)
            shown = None
            if tool and target and self.stock_key and self.left() > self.tail() + 2 and not self.rushed():
                faults: list[str] = []
                args = _shape({target: ids[0]}, self.schemas.get(tool), 'args', faults)
                reply = None if faults else self.act(tool, args)
                seen = reply.get('observation') if reply else None
                if isinstance(seen, dict) and not _failed(seen):
                    self.offer_seen[ids[0]] = self.step
                    self.observe(tool, seen)
                    record = next((r for i, r in self.records_in(seen) if i == ids[0]), None)
                    shown = record.get(self.stock_key) if isinstance(record, dict) and self.stock_key in record else None
            keep = shown is not None and self.buyable(ids[0])
            self.trace.append({'kind': 'sold_check', 'id': ids[0], 'shown': shown, 'keep': keep})
            if not keep:
                self.unavailable.add(ids[0])
                return ''
            return f'{ids[0]} still shows as buyable on its page just now; the note named no listing, so keep it in the cart (put it back if you took it out) and check out again.'
        return self.reread_offers() if ids else ''

    def replacements(self, lost: list[str]) -> list[str]:
        """Asks a model to pick listings that could replace sold-out cart lines
        and returns up to four ids. It returns an empty list when no judge
        model is available or no other records were seen. Up to 25 recent
        records go into the prompt; picks must be known, not lost, gone or
        already carted, and are sorted by price on cheapest picks. Picks
        that break a need are removed, and on cheapest picks up to two
        cheaper unread listings of the same category are placed first."""
        if not self.judges():
            return []
        records = []
        for ident in reversed(self.seen_order):
            if ident in lost or ident in self.gone or self.sold_out(ident):
                continue
            records.append(_dump(_clip(self.full.get(ident) or self.rows.get(ident), 200))[:1200])
            if len(records) >= 25:
                break
        if not records:
            return []
        prompt = SWAP + '\n\nREQUEST:\n' + self.request + '\n\nREQUIREMENTS IN FORCE:\n' + self.ledger()
        prompt += '\n\nSOLD-OUT CART LINE:\n' + '\n'.join((f'{i}: {self.record_of(i)}' for i in lost)) + '\n\nCART NOW:\n' + self.cart_text()
        prompt += '\n\nOTHER LISTING RECORDS SEEN (newest first):\n' + '\n'.join(records)
        got = self.ask_json(prompt, self.judges()[::-1], 3500)
        fits: list[tuple[float, str]] = []
        for entry in _items((got or {}).get('fits')):
            ident = str(entry.get('id') if isinstance(entry, dict) else entry)
            price = entry.get('price') if isinstance(entry, dict) else None
            if ident in self.rows and ident not in lost and (ident not in self.gone) and (ident not in self.cart_ids()) and (ident not in [i for _, i in fits]):
                fits.append((float(price) if isinstance(price, (int, float)) and (not isinstance(price, bool)) else float('inf'), ident))
        ranked = [i for _, i in sorted(fits, key=lambda f: f[0])] if self.brief.get('pick') == 'cheapest' else [i for _, i in fits]
        broken = [i for i in ranked if self.breaks_need(i) or (i in self.full and self.unfit(i))]
        ranked = [i for i in ranked if i not in broken]
        cat_key = self.category_key()
        kind = str((self.rows.get(lost[0]) or {}).get(cat_key) or '').strip().lower() if lost and cat_key else ''
        if self.brief.get('pick') == 'cheapest' and kind:
            top = min((self.price_of(i) for i in ranked if self.price_of(i) is not None), default=float('inf'))
            low = sorted((i for i in self.seen_order if i not in lost and i not in ranked and i not in self.full and i not in self.gone and not self.sold_out(i) and self.buyable(i) and self.price_of(i) is not None and self.price_of(i) < top and str((self.rows.get(i) or {}).get(cat_key) or '').strip().lower() == kind and self.price_fits(i, self.item_of(lost[0]))), key=lambda i: (self.price_of(i), i))[:2]
            ranked = low + ranked
        self.trace.append({'kind': 'swap', 'lost': lost, 'fits': fits, 'broken': broken})
        return ranked[:4]

    def audit(self) -> str:
        """Runs a one-time model review of listings that may fit, only when a
        judge model is affordable. If the first review names no fits but
        asks to open unseen, unsold rows, they are opened and the review is
        repeated. Named listings become the lead items and leads; returns a
        message listing them per item with the review reason and urging the
        model to open and buy what fits, or an empty string."""
        if self.audited or not self.judges():
            return ''
        self.audited = True
        got = self.audit_call()
        named = self.audit_fits(got)
        if not named:
            rows = [str(i) for i in _items((got or {}).get('open')) if str(i) in self.rows and str(i) not in self.opened and (not self.sold_out(str(i)))]
            if rows and self.open_rows(rows):
                got = self.audit_call()
                named = self.audit_fits(got)
        if not named:
            return ''
        self.lead_items = named
        self.leads = [i for ids in named.values() for i in ids]
        return 'A careful review thinks these listings may fit: ' + '; '.join((f"item {k}: {', '.join(v)}" for k, v in named.items())) + (f" ({got.get('reason')})" if got.get('reason') else '') + '. Open them and buy what truly fits; end without a purchase only if each one fails.'

    def audit_call(self) -> dict[str, Any] | None:
        """Asks a model to audit the task against what was seen, returning None
        when no listing is available. It gathers up to thirty seen listings
        that are not sold out, opened ones first, as clipped full records or
        search rows, and joins them with the request and the requirement
        summary. The light model answers first when judges exist, and the
        heavy one is asked when it is a judge, credit remains, and the light
        answer fails the fit check. Returns the parsed answer."""
        records = []
        for ident in sorted(reversed(self.seen_order), key=lambda i: i not in self.full):
            if self.sold_out(ident):
                continue
            record = self.full.get(ident) if ident in self.full else None
            records.append('OPENED ' + _dump(_clip(record, 200))[:1200] if record else 'ROW ' + _dump(_clip(self.rows.get(ident), 120))[:500])
            if len(records) >= 30:
                break
        if not records:
            return None
        prompt = AUDIT + '\n\nREQUEST:\n' + self.request + '\n\nREQUIREMENTS IN FORCE:\n' + self.ledger()
        prompt += '\n\nLISTING RECORDS SEEN (newest first):\n' + '\n'.join(records)
        judges = self.judges()
        got = self.ask_json(prompt, [LIGHT] if judges else [], 4000)
        if HEAVY in judges and not self.no_credit and not self.audit_fits(got):
            got = self.ask_json(prompt, [HEAVY], 4000) or got
        self.trace.append({'kind': 'audit', 'got': got})
        return got

    def audit_fits(self, got: dict[str, Any] | None) -> dict[str, list[str]]:
        """Cleans a model's fits answer into a map from key to listing ids. It
        keeps only ids that are known rows, not sold out and not both fully
        read and unfit, at most four per key, and drops keys left empty; an
        answer without a fits dict gives an empty map."""
        fits = (got or {}).get('fits')
        if not isinstance(fits, dict):
            return {}
        named = {str(k): [str(i) for i in _items(v) if str(i) in self.rows and (not self.sold_out(str(i))) and not (str(i) in self.full and self.unfit(str(i)))][:4] for k, v in fits.items()}
        return {k: v for k, v in named.items() if v}

    def open_rows(self, rows: list[str]) -> bool:
        """Opens a few listings to read their full facts, using the compare
        tool on a batch when it takes a list of ids, else the facts tool on
        up to two listings. Returns False when neither is available or when
        the calls would not leave room for a reserve plus the cart calls.
        Returns True if the number of fully read records grew."""
        many, joiner = (self.compare_target(), self.roles.get('compare'))
        tool = self.facts_tool()
        target = self.single_target(tool)
        if many and joiner and (not self.compare_bare()):
            plan = [(joiner, {many: rows[:self.compare_room()]})]
        elif tool and target:
            plan = [(tool, {target: i}) for i in rows[:2]]
        else:
            return False
        cart_steps = len(self.cart_calls({f'#{n}': 1 for n, _ in enumerate(self.items)}, []) or self.items)
        if self.left() < len(plan) + max(5, self.tail() + cart_steps):
            return False
        before = len(self.full)
        for name, args in plan:
            faults: list[str] = []
            args = _shape(args, self.schemas.get(name), 'args', faults)
            if faults:
                return False
            reply = self.act(name, args)
            if reply is None or self.finished:
                break
            self.observe(name, reply.get('observation'))
        self.trace.append({'kind': 'audit_open', 'rows': rows, 'opened': len(self.full) - before})
        return len(self.full) > before

    def cart_calls(self, lines: dict[str, int], drop: list[str]) -> list[dict[str, Any]] | None:
        """Builds the cart tool calls that make the cart hold the given lines
        and drop others. A cart tool taking an array of id and count objects
        gets one call carrying all lines. Otherwise drops use the remove
        mode, a zero count, or a negative count when allowed, and adds use
        the add mode with the wanted count, while changing an existing line
        needs a set-count tool. Returns None when the tool shape cannot
        express the change."""
        name = self.roles.get('cart') or ''
        schema = self.schemas.get(name) or {}
        props = schema.get('properties') or {}
        for key, spec in props.items():
            shape = spec.get('items') if isinstance(spec, dict) and 'array' in _kinds(spec) else None
            if isinstance(shape, dict) and isinstance(shape.get('properties'), dict):
                inner = shape['properties']
                id_key = next((k for k, s in inner.items() if isinstance(s, dict) and 'string' in _kinds(s) and ('enum' not in s)), None)
                count_key = next((k for k, s in inner.items() if isinstance(s, dict) and 'integer' in _kinds(s)), None)
                if not id_key:
                    return None
                return [{key: [{id_key: i, **({count_key: n} if count_key else {})} for i, n in lines.items()]}]
        form = self.cart_shape(name)
        target, count, mode = (form['target'], form['count'], form['mode'])
        if not target or (mode and not form['on']):
            return None
        calls: list[dict[str, Any]] = []
        for ident in drop:
            have = self.cart_lines.get(ident, 1)
            if mode and form['off']:
                calls.append({target: ident, mode: form['off'], **({count: have} if count else {})})
            elif count and self.cart_sets(name):
                calls.append({target: ident, count: 0})
            elif count and isinstance(props[count].get('minimum'), int) and (props[count]['minimum'] <= -have):
                calls.append({target: ident, count: -have})
            else:
                return None
        for ident, want in lines.items():
            have = self.cart_lines.get(ident, 0) if ident in self.cart_ids() else 0
            if have == want:
                continue
            if have and (not self.cart_sets(name)):
                return None
            calls.append({target: ident, **({mode: form['on']} if mode else {}), **({count: want} if count else {})})
        return calls

    def complete_cart(self) -> str:
        """Places the order once after an independent check confirmed a
        listing. It builds a plan from the lead listing per item, one per
        category, keeps other compatible cart lines, and drops the rest.
        Returns an empty string when already done, the confirmed listing is
        missing or sold out, items are not all covered, the calls do not fit
        the steps left, or the cart check fails. It sends the cart calls,
        then tries checkout up to twice through the order gate, rechecking
        offers between tries, and returns the store replies."""
        cart, buy = (self.roles.get('cart'), self.roles.get('buy'))
        if self.completed or not self.confirmed or self.sold_out(self.confirmed) or (not cart) or (not buy):
            return ''
        self.completed = True
        cat_key = self.category_key()

        def kind(ident: str) -> str:
            """Returns the kind of a listing used to group cart lines. With a
            category field known it gives the listing's category value,
            trimmed and lowercased, or an empty string when missing. Without
            a category field it returns the listing id itself, so every
            listing is treated as its own kind."""
            return str((self.rows.get(ident) or {}).get(cat_key) or '').strip().lower() if cat_key else ident
        plan: dict[str, int] = {}
        for number, ids in self.lead_items.items():
            found = re.search('\\d+', str(number))
            index = int(found.group()) if found else (1 if len(self.items) == 1 else None)
            pick = next((i for i in ids if not self.sold_out(i)), None)
            if pick and index and (1 <= index <= len(self.items)) and (kind(pick) not in {kind(p) for p in plan}):
                plan[pick] = self.items[index - 1].qty
        if self.confirmed not in plan:
            return ''
        now = self.cart_ids()
        keep = {i: self.cart_lines.get(i, 1) for i in now if i not in plan and (not self.sold_out(i)) and (kind(i) not in {kind(p) for p in plan})}
        drop = [i for i in now if i not in plan and i not in keep]
        if len(plan) + len({kind(i) for i in keep}) < len(self.items):
            return ''
        lines = {**keep, **plan}
        calls = self.cart_calls(lines, drop)
        if not calls or len(calls) + 1 > self.left():
            return ''
        self.fill_facts(list(lines), len(calls) + 3)
        self.show_links(list(lines), len(calls) + 3)
        self.check_cart(list(lines), self.spend_hard)
        if not self.verdicts.get(self.check_key(list(lines))):
            return ''
        done = []
        for args in calls:
            faults: list[str] = []
            args = _shape(args, self.schemas.get(cart), 'args', faults)
            if faults:
                return ''
            reply = self.act(cart, args)
            if reply is None or self.finished:
                return ''
            self.note_cart(cart, args)
            self.observe(cart, reply.get('observation'))
            done.append(_dump(args))
        faults = []
        args = _shape(dict(self.brief.get('buy_args') or {}), self.schemas.get(buy), 'args', faults)
        if faults:
            return ''
        replies = []
        for attempt in range(2):
            if attempt:
                self.reread_offers()
                self.check_cart(list(lines), self.spend_hard)
                if not self.verdicts.get(self.check_key(list(lines))) or self.left() < 1 or self.finished or any((self.sold_out(i) for i in lines)):
                    break
            go, said = self.gate('order')
            if said:
                replies.append(said)
            if not go:
                break
            reply = self.act(buy, args)
            self.trace.append({'kind': 'completed', 'lines': lines, 'drop': drop, 'reply': _clip(reply, 200)})
            if reply is None:
                break
            self.buys += 1
            if not reply.get('finished'):
                self.refused_at = self.step
            self.observe(buy, reply.get('observation'))
            replies.append(self.show(reply.get('observation')))
            if self.finished or reply.get('finished'):
                break
        if not replies:
            return ''
        return 'Not run (Cairn acted instead): the independent check confirmed ' + self.confirmed + ', so Cairn set the cart (' + '; '.join(done) + ') and checked out. Store reply: ' + ' | then: '.join(replies)

    def is_buy(self, name: str, args: dict[str, Any]) -> bool:
        """Tells whether a tool call is a real checkout. The tool must be the
        one with the buy role, and every fixed argument the brief recorded
        for checking out must be present with the same value. This matters
        when one tool both buys and refuses depending on its arguments."""
        if name != self.roles.get('buy'):
            return False
        fixed = self.brief.get('buy_args') if isinstance(self.brief.get('buy_args'), dict) else {}
        return all((args.get(k) == v for k, v in fixed.items()))

    def is_refuse(self, name: str, args: dict[str, Any]) -> bool:
        """Tells whether a tool call is the store's end-without-purchase
        action. The tool must hold the refuse role, and every fixed argument
        the brief sets for refusing must match the call's value; otherwise
        it returns False."""
        if name != self.roles.get('refuse'):
            return False
        fixed = self.brief.get('refuse_args') if isinstance(self.brief.get('refuse_args'), dict) else {}
        return all((args.get(k) == v for k, v in fixed.items()))

    def offered(self) -> list[dict[str, Any]]:
        """Chooses which tools the model is offered on this turn. The ask tool
        is hidden when no message text fits it. As steps run out the list
        narrows: only buy and refuse at the closing tail, cart and cart view
        added a few steps before it, and the offer tool also added when
        steps barely cover the items and nothing has been bought. If
        narrowing would leave nothing, the full list is kept."""
        left = self.left()
        ask = self.roles.get('ask')
        keep: set[str] | None = None
        ends = {self.roles.get('buy'), self.roles.get('refuse')} - {None}
        if left <= self.tail():
            keep = set(ends)
        elif left <= self.tail() + 3:
            keep = set(ends) | {self.roles.get('cart'), self.roles.get('cart_view')}
        elif left <= len(self.items) + 5 and self.buys == 0:
            keep = set(ends) | {self.roles.get('cart'), self.roles.get('cart_view'), self.roles.get('offer')}
        tools = [t for t in self.tools if t['function']['name'] != ask or self.message_args('x' * 200) is None]
        if keep is not None and ends:
            narrowed = [t for t in tools if t['function']['name'] in keep]
            tools = narrowed or tools
        return tools

    def quiet(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        """Rewrites the free-text arguments of an ending call into a fixed
        polite no-purchase message, cut to the field's max length. Only
        plain string fields without enums are touched, and optional ones
        only when given. A field is replaced when it is empty, mentions a
        known listing, or the brief does not explicitly turn quiet declines
        off."""
        schema = self.schemas.get(name) or {}
        props = schema.get('properties') or {}
        out = dict(args)
        for key, spec in props.items():
            if not isinstance(spec, dict) or 'string' not in _kinds(spec) or 'enum' in spec:
                continue
            value = out.get(key)
            if value is None and key not in (schema.get('required') or []):
                continue
            text = str(value or '')
            named = any((ident in text for ident in self.rows)) or self.brief.get('quiet_decline') is not False
            if named or not text:
                out[key] = 'Sorry, nothing in the store meets all of your requirements, so I am not buying anything.'[:spec.get('maxLength', 200)]
        return out

    def resolve_ids(self, name: str, args: dict[str, Any]) -> tuple[dict[str, Any], str]:
        """Checks and repairs listing ids in cart, open, offer and compare
        calls, returning the arguments and an error message. It acts only
        when an id field is known and the tool has a single free string or
        array argument that is known to take ids, or it is the cart tool.
        Known ids pass, a long non-id text matching the start of exactly one
        row's value becomes that id, and several matches or no match return
        a message asking for a real listing id."""
        if name not in {self.roles.get(r) for r in ('cart', 'open', 'offer', 'compare')} - {None} or not self.id_key:
            return (args, '')
        props = (self.schemas.get(name) or {}).get('properties') or {}
        free = [k for k, v in props.items() if isinstance(v, dict) and ('string' in _kinds(v) or 'array' in _kinds(v)) and ('enum' not in v)]
        if len(free) != 1 or (name != self.roles.get('cart') and (name, free[0]) not in self.id_args):
            return (args, '')

        def fix(value: Any) -> tuple[Any, str]:
            """Turns a value passed as a listing id into a real one, returning
            the value and an error note. A known row id comes back trimmed;
            non-strings, id-shaped strings and short strings pass through.
            Longer text is matched against the start of rows' non-id string
            fields: one hit returns that id, several hits ask for a single
            id, and none says the value is not an id."""
            if isinstance(value, str) and value.strip() in self.rows:
                return (value.strip(), '')
            if not isinstance(value, str) or _id_like(value, True) or len(value.strip()) < 8:
                return (value, '')
            low = value.strip().lower()
            hits = [i for i, row in self.rows.items() if any((k != self.id_key and isinstance(v, str) and v.strip().lower().startswith(low) for k, v in row.items()))]
            if len(hits) == 1:
                return (hits[0], '')
            if hits:
                return (value, f"several listings carry the text {value!r} ({', '.join(hits[:6])}); pass one listing id")
            return (value, f'{value!r} is not a listing id; pass the id from the result rows (their {self.id_key} field)')
        out = dict(args)
        for key in free:
            if key not in args:
                continue
            fixed = [fix(v) for v in args[key]] if isinstance(args[key], list) else [fix(args[key])]
            problem = next((p for _, p in fixed if p), '')
            if problem:
                return (args, problem)
            out[key] = [v for v, _ in fixed] if isinstance(args[key], list) else fixed[0][0]
        return (out, '')

    def cart_shape(self, name: str) -> dict[str, Any]:
        # (K2b) the cart tool read once: id parameter, count, and the mode with its add and remove values
        """Reads the cart tool's schema and caches the result per learned id
        set: the listing target argument, the integer count argument, and a
        mode argument plus the option values that add and remove. The target
        comes from learned id arguments, required or sole text fields, or an
        id-like name or description. Without an enum mode, add and remove
        verbs found near mode words in the descriptions can make a lone
        extra text field the mode."""
        tool = next((t['function'] for t in self.tools if t['function'].get('name') == name), {})
        schema = self.schemas.get(name) or {}
        props = schema.get('properties') or {}
        learned = tuple(sorted((k for t, k in self.id_args if t == name)))
        form = self.cart_forms.get(name)
        if form is not None and form['learned'] == learned:
            return form
        texts = [k for k, s in props.items() if isinstance(s, dict) and 'string' in _kinds(s) and ('enum' not in s)]
        wording = str(tool.get('description') or '') + ' ' + ' '.join((str((props[k] or {}).get('description') or '') for k in texts))
        own_id = [k for k in texts if re.search(ID_FIELD, k, re.I) or re.search('(?:code|key)$', k, re.I)]  # (C3b) named as an id: never a mode
        modal = [k for k in texts if k not in own_id and (len(re.findall(MODE_WORD, str((props[k] or {}).get('description') or ''))) >= 2 or re.search('\\b' + re.escape(k) + '\\b\\W{0,4}(?:is\\s+|to\\s+|set\\s+to\\s+)?' + MODE_WORD, wording, re.I))]  # (C3) quotes its values, or is named right before one: a mode
        named = [k for k in texts if k not in modal and (k in own_id or re.search('\\b(?:id|product_id|identifier)\\b', str((props[k] or {}).get('description') or ''), re.I))]
        required = [k for k in schema.get('required') or [] if k in texts]
        both = [k for k in named if k in required]
        needed = [k for k in required if k not in modal]
        plain = [k for k in texts if k not in modal]
        target = next((k for k in learned if k in texts), None)
        for group in (both, needed, [] if needed else named, plain):  # an optional id-named string never beats a required one
            if target or len(group) == 1:
                target = target or group[0]
                break
        target = target or (required[0] if len(required) == 1 else None) or (texts[0] if len(texts) == 1 else None)  # (C3b) no guess between two
        count = next((k for k, s in props.items() if isinstance(s, dict) and 'integer' in _kinds(s)), None)
        mode = next((k for k, s in props.items() if isinstance(s, dict) and isinstance(s.get('enum'), list) and (len(s['enum']) >= 2)), None)
        on = off = ''
        if mode:
            options = [str(o) for o in props[mode]['enum']]
            off = next((o for o in options if re.search(REMOVING, o.replace('_', ' '), re.I)), options[1])
            on = next((o for o in options if o != off), options[0])
        else:
            rest = [k for k in texts if k != target]
            text = str(tool.get('description') or '') + ' ' + ' '.join((str((props[k] or {}).get('description') or '') for k in rest))
            ons, offs = ([], [])
            quoted = list(re.finditer(MODE_WORD, text))
            own_ons, own_offs = ([], [])
            for at, hit in enumerate(quoted):
                word = hit.group(1).replace('_', ' ').replace('-', ' ')
                says_add, says_take = (re.search(ADDING, word, re.I), re.search(REMOVING, word, re.I))
                if bool(says_add) != bool(says_take):  # (R1) the word names its own job: it outranks words read by their neighbours
                    (own_ons if says_add else own_offs).append(hit.group(1))
                    continue
                stop = quoted[at + 1].start() if at + 1 < len(quoted) else len(text)
                start = quoted[at - 1].end() if at else 0
                for near in (text[hit.end():min(stop, hit.end() + 25)], text[max(start, hit.start() - 25):hit.start()]):  # the verb after the word, else before it
                    adds, takes = (re.search(ADDING, near, re.I), re.search(REMOVING, near, re.I))
                    if adds and not takes:
                        ons.append(hit.group(1))
                    elif takes and not adds:
                        offs.append(hit.group(1))
                    if adds or takes:
                        break
            ons, offs = (own_ons + ons, own_offs + offs)
            pick = rest if len(rest) == 1 else [k for k in rest if k in modal]  # (C3b) several strings left: the one marked as a mode
            if len(pick) == 1 and ons and target:
                mode, on, off = (pick[0], ons[0], next((w for w in offs if w != ons[0]), ''))
        form = {'target': target, 'count': count, 'mode': mode, 'on': on, 'off': off, 'learned': learned}
        self.cart_forms[name] = form
        return form

    def is_removal(self, name: str, args: dict[str, Any]) -> bool:
        """Tells whether a call removes something from the cart. True when any
        argument picks a non-first option of an enum with at least two
        choices, or, for the cart tool, when its mode field equals the cart
        shape's off value."""
        if name == self.roles.get('cart'):  # (R3) the cart tool's own add and remove values
            form = self.cart_shape(name)
            if form.get('mode') and form.get('off'):
                return str(args.get(form['mode']) or '').lower() == form['off'].lower()
        spec = self.schemas.get(name, {}).get('properties') or {}
        for key, value in args.items():
            options = (spec.get(key) or {}).get('enum')
            if isinstance(options, list) and len(options) >= 2 and (value in options[1:]):
                return True
        form = self.cart_shape(name) if name == self.roles.get('cart') else {}
        return bool(form.get('mode') and form.get('off') and str(args.get(form['mode']) or '').lower() == form['off'].lower())

    def cart_sets(self, name: str) -> bool:
        """Tells whether the cart tool sets a quantity directly instead of
        adding to it. False when any parameter is an enum with two or more
        options or the cart shape has a mode field; otherwise True when some
        integer parameter has a minimum of zero."""
        props = self.schemas.get(name, {}).get('properties') or {}
        if any((isinstance(s, dict) and isinstance(s.get('enum'), list) and (len(s['enum']) >= 2) for s in props.values())):
            return False
        if self.cart_shape(name)['mode']:
            return False
        return any((isinstance(s, dict) and 'integer' in _kinds(s) and (s.get('minimum') == 0) for s in props.values()))

    def whole_removal(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        """Makes a cart removal take out the whole line. When the call is a
        removal naming a listing held in the cart and the tool's integer
        argument is not given, that argument is filled with all held units,
        capped by the schema maximum. Returns the arguments unchanged in
        every other case."""
        spec = self.schemas.get(name, {}).get('properties') or {}
        count = next((k for k, v in spec.items() if isinstance(v, dict) and 'integer' in _kinds(v)), None)
        removal = self.is_removal(name, args)
        ident = next((v for v in args.values() if isinstance(v, str) and v in self.cart_lines), None)
        return {**args, count: min(self.cart_lines[ident], spec[count].get('maximum', self.cart_lines[ident]))} if count and removal and ident and count not in args else args

    def note_cart(self, name: str, args: dict[str, Any]) -> None:
        """Updates the local cart model from a cart tool call. It marks the
        cart as touched at this step, then reads listing ids and counts from
        list entries, object lines or plain id arguments. When the call
        sends whole line objects, the cart is replaced outright. Otherwise
        each id is removed, set or added depending on whether the call is a
        removal or a tool that sets counts, and lines that fall to zero are
        dropped."""
        self.cart_touched = True
        self.cart_at = self.step
        spec = self.schemas.get(name, {}).get('properties') or {}
        removal = self.is_removal(name, args)
        loose_count = next((_count(v) for v in args.values() if _count(v) is not None and (not isinstance(v, str))), None)
        lines: list[tuple[str, int | None]] = []
        whole = False
        for key, value in args.items():
            if isinstance(value, list):
                shape = (spec.get(key) or {}).get('items') or {}
                if not value and isinstance(shape, dict) and (shape.get('type') == 'object' or 'properties' in shape):
                    whole = True
                for line in value:
                    if isinstance(line, dict):
                        whole = True
                        ident = next((v for v in line.values() if isinstance(v, str) and v in self.rows), None)
                        count = next((_count(v) for v in line.values() if _count(v) is not None and (not isinstance(v, str))), 1)
                        if ident:
                            lines.append((ident, count))
                    elif isinstance(line, str) and line in self.rows:
                        lines.append((line, loose_count))
            elif isinstance(value, str) and value in self.rows:
                lines.append((value, loose_count))
        if whole:
            self.cart_lines = {i: c for i, c in lines if c and c > 0}
            return
        sets = self.cart_sets(name)
        for ident, count in lines:
            have = self.cart_lines.get(ident, 0)
            if removal:
                have = have - (count or 1) if any(('integer' in _kinds(v) for v in spec.values() if isinstance(v, dict))) else have - count if count else 0
            elif sets:
                have = count if count is not None else 1
            else:
                have = have + (count if count is not None else 1)
            if have > 0:
                self.cart_lines[ident] = have
            else:
                self.cart_lines.pop(ident, None)

    def show(self, observation: Any) -> str:
        """Renders an observation as compact text for the model, clipping
        strings to a record-sized limit when it holds records and to a text-
        sized limit otherwise. The resulting dump is cut at the observation
        limit with a cut marker."""
        text = _dump(_clip(observation, SHOW_CHARS if self.records_in(observation) else TEXT_CHARS))
        if len(text) > OBS_LIMIT:
            text = text[:OBS_LIMIT] + '...(cut)'
        return text

    def compare_target(self) -> str | None:
        """Finds the array parameter of the compare tool that takes listing
        ids. Returns None when the tool has no array parameter or requires
        any other parameter, so only a plain list-of-ids compare call is
        used."""
        schema = self.schemas.get(self.roles.get('compare') or '') or {}
        props = schema.get('properties') or {}
        target = next((k for k, v in props.items() if isinstance(v, dict) and 'array' in _kinds(v)), None)
        if not target or any((k != target for k in schema.get('required') or [])):
            return None
        return target

    def compare_room(self) -> int:
        """Works out how many listings one compare call can take. It uses the
        smallest of the schema's item limit, a limit the store stated, and,
        after a failed batch, a size between two and one below the failed
        size, at most one above the largest batch that worked. With no bound
        known it returns four or the largest working batch, whichever is
        bigger."""
        spec = ((self.schemas.get(self.roles.get('compare') or '') or {}).get('properties') or {}).get(self.compare_target() or '') or {}
        bounds = [spec['maxItems']] if isinstance(spec.get('maxItems'), int) and spec['maxItems'] >= 1 else []
        said = self.room_said()
        if said:
            bounds.append(said)
        if self.compare_bad:
            bounds.append(max(2, min(self.compare_bad - 1, max(self.compare_ok, 1) + 1)))
        return min(bounds) if bounds else max(4, self.compare_ok)

    def room_said(self) -> int:
        """Reads from the compare tool description how many listings it accepts
        at once. Returns that number when the room pattern matches and the
        value is at least two, and 0 when there is no compare tool or no
        usable figure."""
        name = self.roles.get('compare') or ''
        text = ' '.join((str(t['function'].get('description') or '') for t in self.tools if t['function']['name'] == name))
        found = re.search(ROOM_SAID, text, re.I) if name else None
        return int(found.group(1)) if found and int(found.group(1)) >= 2 else 0

    def join_opens(self, calls: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Merges several single-listing open calls from the model into one
        compare call. Calls are returned unchanged when the open or compare
        tool or their targets are unknown, both roles are the same tool, or
        compare is known to show bare rows. It picks open calls whose only
        argument is a known listing id still on sale, up to the compare
        room, and needs at least two. The first becomes a compare call over
        all picked ids and the others are marked as joined."""
        opener, joiner, target = (self.roles.get('open'), self.roles.get('compare'), self.single_target(self.roles.get('open')))
        many = self.compare_target()
        if not opener or not joiner or (not target) or (not many) or (opener == joiner):
            return calls
        if self.compare_bare():
            return calls
        picks: list[tuple[int, str]] = []
        for index, call in enumerate(calls):
            fn = call.get('function') or {}
            args = _json_obj(fn.get('arguments')) if isinstance(fn.get('arguments'), str) else None
            ident = str((args or {}).get(target) or '').strip()
            if fn.get('name') == opener and args and (set(args) == {target}) and (ident in self.rows) and (ident not in self.gone):
                picks.append((index, ident))
        picks = picks[:self.compare_room()]
        if len(picks) < 2:
            return calls
        first = picks[0][0]
        out = []
        for index, call in enumerate(calls):
            if index == first:
                out.append({'id': call['id'], 'type': 'function', 'function': {'name': joiner, 'arguments': _dump({many: [i for _, i in picks]})}})
            elif index in {i for i, _ in picks}:
                out.append({'id': call['id'], 'joined': True})
            else:
                out.append(call)
        self.trace.append({'kind': 'joined', 'ids': [i for _, i in picks]})
        return out

    def run_calls(self, calls: list[dict[str, Any]]) -> list[tuple[str, str]]:
        """Executes the model's tool calls for a turn and returns pairs of call
        id and result text. Calls are refused without using a step when the
        episode is over, the built-in interviewer handles shopper messages,
        the tool is unknown or not allowed now, or arguments are not JSON,
        fail the schema or hold bad ids. Near the end it may check out
        first; cart changes can be held when the cart is proven, approved or
        would lose a proven line; compare lists are trimmed and sold-out
        listings not reopened."""
        out: list[tuple[str, str]] = []
        calls = self.join_opens(calls)
        for index, call in enumerate(calls):
            allowed = {t['function']['name'] for t in self.offered()}
            cid = call['id']
            if call.get('joined'):
                out.append((cid, 'Shown in the side-by-side result above: Cairn opened these listings together in one step.'))
                continue
            fn = call.get('function') or {}
            name = fn.get('name')
            raw = fn.get('arguments')
            if self.finished:
                out.append((cid, 'Not run: the episode is over.'))
                continue
            if name == self.roles.get('ask') and self.message_args('x' * 200) is not None:
                out.append((cid, "Not run (no step used): Cairn's interviewer handles every message to the shopper."))
                continue
            if name not in self.schemas:
                out.append((cid, f"Not run (no step used): unknown tool. Tools: {', '.join(sorted(allowed))}."))
                continue
            if name not in allowed:
                out.append((cid, 'Not run (no step used): too few steps are left for that; use: ' + ', '.join(sorted(allowed)) + '.'))
                continue
            if isinstance(raw, dict):
                args = raw
            else:
                args = _json_obj(raw) if (raw or '').strip() else {}
                if args is None:
                    out.append((cid, 'Not run (no step used): the arguments were not one JSON object.'))
                    continue
            faults: list[str] = []
            args = _shape(args, self.schemas[name], 'args', faults)
            if faults:
                out.append((cid, 'Not run (no step used): ' + '; '.join(faults[:6])))
                continue
            args, wrong = self.resolve_ids(name, args)
            if wrong:
                out.append((cid, 'Not run (no step used): ' + wrong + '.'))
                continue
            if self.left() == 2 and name != self.roles.get('cart') and not self.is_buy(name, args) and not self.is_refuse(name, args) and self.cart_ids() and not self.short_items():
                ordered = self.direct_order()
                if ordered:
                    out.append((cid, 'Not run: only two steps were left, so Cairn checked out first (a refused checkout still has one more try). ' + ordered))
                    continue
            if name == self.roles.get('cart'):
                args = self.whole_removal(name, args)
                kept = next((v for v in args.values() if isinstance(v, str) and v in self.swapped_in), None)
                if kept and not self.revert_held and any(((_count(v) or 0) <= 0 for v in args.values() if not isinstance(v, str))) and self.buyable(kept) and self.proven(kept, self.item_of(kept)):
                    self.revert_held = True
                    self.frozen_marks.add(name + _dump(args))
                    proof = self.proof_text(kept)
                    out.append((cid, f"Not run (no step used): {kept} stays: it is the cheapest opened listing and every requirement in force is stated on it (its own attributes, or its title where no key names the property, which is how such a listing is read). A refused checkout only reports a price change; check out again.\nCart now: " + self.cart_text() + (f'\nWhere it states each requirement: {proof}' if proof else '')))
                    continue
            if name == self.roles.get('cart') and name + _dump(args) not in self.frozen_marks and self.cart_frozen():
                self.frozen_marks.add(name + _dump(args))
                proof = ' | '.join((p for p in (self.proof_text(i) for i in self.cart_ids()) if p))
                out.append((cid, f'Not run (no step used): {self.left()} steps are left and the cart already holds, for every item, a line whose own attributes state every requirement in force, inside the budget. Check out now (a refused first checkout still leaves a second); send the same cart call again only if a line clearly breaks a requirement.\nCart now: ' + self.cart_text() + (f'\nWhere each line states each requirement (its own record): {proof}' if proof else '')))
                continue
            if name == self.roles.get('cart') and name + _dump(args) not in self.frozen_marks and self.okay_stands() and self.cart_moves(name, args):
                self.frozen_marks.add(name + _dump(args))
                self.trace.append({'kind': 'okay_hold', 'args': _clip(args, 120)})
                out.append((cid, 'Not run (no step used): the shopper approved this basket as it is, and no message is left to ask approval for a changed one; the request makes the order wait for that approval, so a changed basket cannot be ordered while this one still can. Check out the approved basket again (a refused checkout reports a change, it does not reject the basket); send this cart call again only if a line of the basket is sold out or the basket no longer fits the budget in force.\nCart now: ' + self.cart_text()))
                continue
            trimmed = ''
            many = self.compare_target() if name == self.roles.get('compare') else None
            if many and isinstance(args.get(many), list) and (len(args[many]) > self.compare_room()) and (self.compare_bad or self.room_said()):
                room = self.compare_room()
                trimmed = f"\n[Cairn] Sent the first {room} listings only: this store shows at most {room} side by side. Not shown yet: {', '.join(map(str, args[many][room:]))}."
                args = {**args, many: args[many][:room]}
            target = self.single_target(name)
            if target and name in (self.roles.get('open'), self.roles.get('offer')) and (str(args.get(target)) in self.gone):
                out.append((cid, f'Not run (no step used): {args[target]} sold out at step {self.gone[str(args[target])]} and will not come back. Replace its cart line with another fitting listing.'))
                continue
            if name == self.roles.get('cart') and any(((_count(v) or 0) < 0 for v in args.values() if not isinstance(v, str))):
                view = _dump(self.cart_view) if self.cart_seen_at >= self.cart_at else ''
                absent = [v for v in args.values() if isinstance(v, str) and v in self.rows and (v not in self.cart_lines) and (v not in view) and (v not in self.cart_said)]
                if absent:
                    out.append((cid, f'Not run (no step used): {absent[0]} is not in the cart, so there is nothing to take off. Cart now: ' + self.cart_text()))
                    continue
            ending = self.is_buy(name, args) or self.is_refuse(name, args)
            plain_jobs = {tool for job, tool in self.roles.items() if job != 'search'}
            if ending and len(calls) > 1:
                out.append((cid, 'Not run (no step used): send the finishing call on its own, after reading your other results.'))
                continue
            if not ending and self.left() <= self.tail() and (self.roles.get('buy') or self.roles.get('refuse')):
                out.append((cid, "Not run (no step used): the last steps are kept for checking out (with the shopper's approval of the basket when it is due) or ending without a purchase."))
                continue
            fresh = name not in plain_jobs and self.query_is_new(name, args)
            asked_for = args
            args = self.first_look(name, args, fresh)
            if args != asked_for:
                trimmed += f"\n[Cairn] This is a new search, so Cairn asked for its first page ({_dump(asked_for)} was the call you sent)."
            args = self.row_ids(name, args)
            dead = self.dead_word(args) if name == self.roles.get('search') else ''
            if dead:
                self.trace.append({'kind': 'dead_word', 'word': dead, 'args': _clip(args, 120)})
                out.append((cid, f"Not run (no step used): this store's search found nothing for searches holding '{dead}' (the same searches without it showed rows), so it does not index that word. Search by the product's words and values, page through the category, and read the codes on the rows instead."))
                continue
            if name == self.roles.get('search') and self.codes_dead and self.names_code(args):
                out.append((cid, 'Not run (no step used): this store\'s search found nothing for a model or part code. Search by words and values, list the category, and read the codes on the rows.'))
                continue
            long = next((info for key, info in self.long_queries.items() if info[0] in args and key == self.call_mark(name, {k: v for k, v in args.items() if k != info[0]})), None) if name == self.roles.get('search') else None
            if long and self.call_mark(name, args) not in self.long_held:
                self.long_held.add(self.call_mark(name, args))
                out.append((cid, f'Not run (no step used): that search matched {long[1]} listings in no price order, more than can be read, so its next pages cannot show the cheapest fit. Cairn has listed the category below the best price you have: open the rows of that list that may meet the requirements instead. Send this call again only if you still need its next page.'))
                continue
            mark = name + _dump(args)
            if not ending and name != self.roles.get('cart') and (mark in self.recent):
                out.append((cid, 'Not run (no step used): you just made this same call and nothing changed; its result is above.'))
                continue
            readers = {self.roles.get(r) for r in ('search', 'open', 'offer', 'compare')} - {None}
            cached = self.read_cache.get(mark)
            if name in readers and cached and (cached[0] == self.version):
                out.append((cid, f'Not run (no step used): the same call at step {cached[1]} returned this, and nothing has changed since:\n' + cached[2][:3000]))
                continue
            if target and name in readers and (name != self.roles.get('compare')) and (self.shown_already(name, str(args.get(target))) or (name, str(args.get(target))) in self.factless):
                out.append((cid, f'Not run (no step used): {args[target]} has shown everything this view gives since the last change. Its record: ' + self.record_of(str(args[target]))))
                continue
            if many and isinstance(args.get(many), list) and args[many]:
                keep = [i for i in args[many] if not self.shown_already(name, str(i))]
                if not keep:
                    out.append((cid, 'Not run (no step used): these listings have shown everything this view gives since the last change. Their records:\n' + '\n'.join((f'{i}: {self.record_of(str(i))}' for i in args[many]))[:4000]))
                    continue
                if len(keep) < len(args[many]):
                    trimmed += f"\n[Cairn] Left out {', '.join((str(i) for i in args[many] if i not in keep))}: shown in full already, nothing changed since."
                    args = {**args, many: keep}
                    mark = name + _dump(args)
            if self.is_refuse(name, args) and self.refused_at >= 0 and (not self.reorder_held) and self.left() >= 2 and self.category_key() and len(self.cart_ids()) >= len(self.items) and (not self.line_faults()):
                self.reorder_held = True
                self.trace.append({'kind': 'reorder_held', 'cart': self.cart_ids()})
                out.append((cid, 'Not run yet (no step used). The store refused the last checkout for a change it reported (a price or stock note), and the cart still holds a buyable line for every item inside the budget. Ending without a purchase earns nothing while a fitting cart exists: check out this cart again, unless a line now clearly breaks a requirement in force; then replace that line and check out.\nCart now: ' + self.cart_text()))
                continue
            back = self.put_back() if self.is_refuse(name, args) and self.refused_at >= 0 and not self.reorder_held and self.category_key() else []
            if back and self.left() >= len(back) + 2 and len({self.item_of(i) for i in self.cart_ids() + back} - {0}) >= len(self.items):
                self.reorder_held = True
                self.trace.append({'kind': 'reorder_held', 'cart': self.cart_ids(), 'back': back})
                out.append((cid, f"Not run yet (no step used). The store refused the last checkout for a change it reported, and you took out {', '.join(back)}, which nothing shows sold out and which is still buyable inside the budget. A refused checkout is an event, not a verdict: put {', '.join(back)} back in the cart at the requested quantity and check out again; end without a purchase only if a line clearly breaks a requirement in force.\nCart now: " + self.cart_text()))
                continue
            if self.is_refuse(name, args) and (not self.late_held) and self.left() > 5 and self.clock() >= WIND_DOWN:
                carted = self.cap_cart()
                if carted:
                    self.late_held = True
                    out.append((cid, 'Not run yet. ' + carted + '\nCart now: ' + self.cart_text()))
                    continue
            if self.is_refuse(name, args) and self.left() > 5:
                guarded = self.decline_guard()
                if guarded:
                    out.append((cid, 'Not run yet. ' + guarded + '\nCart now: ' + self.cart_text()))
                    continue
            if ending and self.left() > 2 and not self.okay_kept(name, args):
                if self.is_buy(name, args):
                    hunted = self.hunt_cheaper()
                    wider = self.wider_hold()
                    if wider:
                        out.append((cid, wider + '\nCart now: ' + self.cart_text()))
                        continue
                    reread = self.reread_offers()
                    if self.note_sold:
                        self.find_sold()
                    if self.cart_touched and self.cart_seen_at < self.cart_at and self.roles.get('cart_view') and (self.left() > 5) and not self.rushed():
                        faults = []
                        view_args = _shape({}, self.schemas.get(self.roles['cart_view']), 'args', faults)
                        view = self.act(self.roles['cart_view'], view_args) if not faults else None
                        if view is not None:
                            self.cart_view = view.get('observation')
                            self.cart_seen_at = self.step
                            change = self.observe(self.roles['cart_view'], self.cart_view)
                            if change:
                                self.queued = []
                                out.append((cid, 'Not run yet (no step used). Looking at the cart showed a change: ' + change + '\nCart now: ' + self.cart_text() + '\nApply the change, fix the cart if needed, then check out.'))
                                continue
                    swap = self.swap_hint()
                    held = [i for i in self.cart_ids() if i in self.gone] if self.held < 2 else []
                    if swap or held:
                        self.held += 0 if swap else 1
                        out.append((cid, 'Not run yet (no step used). ' + (swap or f"{', '.join(held)} in the cart is sold out: replace that line first.") + '\nCart now: ' + self.cart_text()))
                        continue
                    chain, hold = self.trail()
                    if hold:
                        out.append((cid, 'Not run yet (no step used). ' + chain + '\nCart now: ' + self.cart_text()))
                        continue
                    misfit = self.fit_faults() if self.fit_holds < 2 and self.left() > self.tail() + 3 else []
                    if misfit:
                        self.fit_holds += 1
                        self.trace.append({'kind': 'fit_hold', 'faults': misfit[:4]})
                        out.append((cid, 'Not run yet (no step used). A part in the cart does not work with the device in the cart: ' + '; '.join(misfit[:3]) + '. Swap the part (or the device), then check out.\nCart now: ' + self.cart_text()))
                        continue
                    if self.over_lines() and self.left() > self.tail() + 2:
                        swapped = self.price_swap()
                        if swapped:
                            out.append((cid, 'Not run yet. ' + swapped + ' Check out now.\nCart now: ' + self.cart_text()))
                            continue
                    faults = self.line_faults() if self.line_holds < 2 and self.left() > self.tail() + 2 else []
                    fixed = []
                    if faults and all((' is held at ' in f for f in faults)):
                        fixed = self.fix_counts(self.count_fixes())
                        faults = self.line_faults() if fixed else faults
                        if fixed and (not faults):
                            self.line_holds += 1
                            out.append((cid, "Not run yet (no step used). Cairn set the cart's quantities itself: " + '; '.join(fixed) + '. If the store refused any of these, fix those lines; then check out.\nCart now: ' + self.cart_text()))
                            continue
                    if faults:
                        self.line_holds += 1
                        self.trace.append({'kind': 'line_hold', 'faults': faults[:6]})
                        out.append((cid, 'Not run yet (no step used). The cart does not match the request yet: ' + '; '.join(faults[:6]) + ". Fix those lines (the cart tool's own way to add or take off units), then check out.\nCart now: " + self.cart_text()))
                        continue
                    lines = self.cart_ids()
                    read = self.fill_facts(lines, self.tail() + (1 if len(lines) >= 2 else 3))
                    self.read_sold = ''
                    read += self.line_pages(lines)  # (P1)
                    if self.read_sold and self.sold_holds < 2 and self.left() > self.tail() + 2:  # (N1) a page just read says a line is gone
                        self.read_sold = ''
                        if not any((self.sold_out(i) for i in lines)):
                            self.recheck_stock(lines)
                        gone = [i for i in self.cart_ids() if self.sold_out(i) or not self.buyable(i)]
                        self.trace.append({'kind': 'sold_hold', 'gone': gone})
                        if gone:
                            self.sold_holds += 1
                            seen = "Cairn read these listings' pages (one step each):\n" + '\n'.join(read) + '\n' if read else ''
                            out.append((cid, 'Not run yet. ' + seen + f"The store says {', '.join(gone)} is no longer available: take it out and put another listing of its item that fits in the cart at the requested quantity, then check out.\nCart now: " + self.cart_text()))
                            continue
                    self.name_needs()
                    keyed = self.key_hold()
                    if keyed:
                        seen = "Cairn read these listings' attributes (one step each):\n" + '\n'.join(read) + '\n' if read else ''
                        out.append((cid, 'Not run yet. ' + seen + keyed + '\nCart now: ' + self.cart_text()))
                        continue
                    moved = self.override_hint()
                    if moved:
                        seen = "Cairn read these listings' attributes (one step each):\n" + '\n'.join(read) + '\n' if read else ''
                        out.append((cid, 'Not run yet. ' + seen + moved + '\nCart now: ' + self.cart_text()))
                        continue
                    better = self.proven_swap_hint()
                    if better:
                        seen = "Cairn read these listings' attributes (one step each):\n" + '\n'.join(read) + '\n' if read else ''
                        out.append((cid, 'Not run yet. ' + seen + better + '\nCart now: ' + self.cart_text()))
                        continue
                    self.show_links(lines, self.tail() + 1)
                    read += self.cheaper_rows()
                    verdict = self.check_cart()
                    if verdict:
                        seen = "Cairn read these listings' attributes for the check (one step each):\n" + '\n'.join(read) + '\n' if read else ''
                        seen = (hunted + ' ' + self.below_cart() + '\n' if hunted else '') + seen
                        out.append((cid, 'Not run yet. ' + chain + seen + verdict + '\nCart now: ' + self.cart_text()))
                        continue
                    swapped = self.cheap_swap() or self.set_swap()  # (v900 g3; K8)
                    if self.swap_hold:  # (R5)
                        held, self.swap_hold = (self.swap_hold, '')
                        out.append((cid, 'Not run yet. ' + held + '\nCart now: ' + self.cart_text()))
                        continue
                    if swapped:
                        trimmed = '\n[Cairn changed the cart before this checkout ran] ' + swapped + trimmed
                    cheap = '' if swapped else self.cheaper_fit_hint()
                    if cheap:
                        out.append((cid, 'Not run yet (no step used). ' + cheap + '\nCart now: ' + self.cart_text()))
                        continue
                    if reread and self.cost > SPEND_SOFT and (not swapped):
                        out.append((cid, "Not run yet (no step used). Cairn re-read the cart's listings just now:\n" + reread + '\nCheck out again when every line still shows stock and a price inside the budget; otherwise replace that line first.'))
                        continue
                elif self.left() > 5:
                    pointed = self.refuse_trail()
                    if pointed:
                        out.append((cid, 'Not run yet (no step used). ' + pointed))
                        continue
                    self.hunt_fits()
                    review = self.audit()
                    if review:
                        out.append((cid, 'Not run yet (no step used). ' + review))
                        continue
                    if self.leads and self.left() > 4 and (self.refuse_blocks == 0):
                        self.refuse_blocks = 1
                        self.trace.append({'kind': 'refuse_blocked', 'leads': list(self.leads)})
                        out.append((cid, 'Not run yet (no step used). The review found listings that appear to fit: ' + ', '.join(self.leads) + '. Open them if needed, put the best fitting one in the cart (respecting the pick rule) and check out. End without a purchase only if each of them clearly fails a requirement; then say which one in your text and send the ending call again.'))
                        continue
                    if self.leads and self.left() > 4 and (self.refuse_blocks == 1):
                        self.refuse_blocks = 2
                        first = self.leads[0]
                        self.check_cart([first], self.spend_hard)
                        if self.verdicts.get(self.check_key([first])) and first in self.leads:
                            self.confirmed = first
                            self.trace.append({'kind': 'refuse_blocked', 'confirmed': first})
                            out.append((cid, f"Not run yet (no step used). An independent check of {first}'s records says it meets every requirement. Add it to the cart at the requested quantity and check out; end without a purchase only if its record clearly breaks a requirement."))
                            continue
            if self.is_refuse(name, args) and self.left() <= 5 and (not self.late_held):
                lines = [i for i in self.built if not self.sold_out(i) and self.price_fits(i)]
                fresh = self.cart_view is not None and self.cart_seen_at >= self.cart_at
                missing = [i for i in lines if i not in self.cart_ids() or (i in self.dropped and (not fresh))]
                if len(lines) >= len(self.items) and len(missing) + 2 <= self.left():
                    self.late_held = True
                    self.trace.append({'kind': 'late_decline_held', 'lines': lines, 'missing': missing})
                    redo = f"Put {', '.join(missing)} back in the cart at the requested quantities, then check out." if missing else 'Check out the cart as it is.'
                    out.append((cid, 'Not run yet (no step used). Ending without a purchase earns nothing when the store has a fitting listing, and running short of steps does not show that it has none. ' + redo + ' End without a purchase only if your search showed that some requested item has no listing that meets its requirements; then send the ending call again.'))
                    continue
                carted = self.cap_cart()
                if carted:
                    self.late_held = True
                    out.append((cid, 'Not run yet. ' + carted + '\nCart now: ' + self.cart_text()))
                    continue
            if self.is_refuse(name, args) and self.left() <= 5 and self.late_held:
                ordered = self.direct_order()
                if ordered:
                    out.append((cid, 'The decline was not sent. ' + ordered))
                    continue
            if self.is_refuse(name, args) and self.left() > 5:
                held = self.read_unread()
                if held:
                    out.append((cid, 'Not run yet. ' + held + '\nCart now: ' + self.cart_text()))
                    continue
            if self.is_refuse(name, args) and self.left() <= 5:
                guarded = self.decline_guard()
                if guarded:
                    out.append((cid, 'Not run yet. ' + guarded + '\nCart now: ' + self.cart_text()))
                    continue
            if self.is_refuse(name, args) and (not self.leads) and (not self.pushed or (self.pushes < DECLINE_PUSHES and self.left() > self.max_steps // 2)) and (self.left() > self.max_steps // 3):
                self.pushed = True
                self.pushes += 1
                lacking = [n for n in range(1, len(self.items) + 1) if not self.candidates(n)] if self.category_key() else []
                if lacking and self.pushes > 1:
                    self.trace.append({'kind': 'decline_pushed', 'round': self.pushes, 'lacking': lacking})
                    out.append((cid, f"Not run yet (no step used). {self.left()} of {self.max_steps} steps are still left. No opened listing yet meets every requirement of " + '; '.join((f'item {n} ({self.items[n - 1].name})' for n in lacking)) + ": search for each with other words (its values without property names, its plain one-word name, the store's category label), page through those results and open the rows that might fit. End without a purchase only when those searches show nothing more to read."))
                    continue
                out.append((cid, f"Not run yet (no step used). {self.left()} steps are still left, so search in ways you have not tried before ending: browse the category of each requested item and page through it with the token or offset the store returns, try single-word value queries and the property's other names, and open the listings that might fit. End without a purchase only after that."))
                continue
            if self.is_refuse(name, args):
                done = self.complete_cart()
                if done:
                    out.append((cid, done + (' [episode finished]' if self.finished else '')))
                    continue
                done = self.commit_order('decline')
                if done:
                    out.append((cid, done + (' [episode finished]' if self.finished else '')))
                    continue
                args = self.quiet(name, args)
            carries = any((isinstance(v, str) and v in self.rows or (isinstance(v, list) and any((isinstance(x, str) and x in self.rows for x in v))) for v in args.values()))  # (E2)
            if self.is_buy(name, args) and self.roles.get('cart') and not carries and not self.cart_ids() and not self.cart_lines and self.left() >= 3:
                done = self.commit_order('empty_checkout')
                if done:
                    out.append((cid, done + (' [episode finished]' if self.finished else '')))
                    continue
                if self.left() > 3:
                    filled = bool(self.cart_ids() or self.cart_lines)  # (R4) a commit carted lines and stopped
                    self.trace.append({'kind': 'empty_checkout_held', 'filled': filled})
                    said = 'Not run: Cairn put read listings of the items in the cart but stopped before checking out. Check each line against the requirements and the fit between the items, fix any line that breaks one, then check out.' if filled else 'Not run (no step used): the cart is empty, so this checkout would buy nothing. Put the chosen listing of every item in the cart at the requested quantity first, then check out.'
                    out.append((cid, said + '\nCart now: ' + self.cart_text()))
                    continue
            if self.is_buy(name, args):
                late = self.late_question()
                if late:
                    out.append((cid, 'Not run yet. ' + late + '\nCart now: ' + self.cart_text()))
                    continue
            if ending and self.left() >= 2:
                go, said = self.gate('order' if self.is_buy(name, args) else 'end')
                if not go:
                    out.append((cid, 'Not run yet. ' + said + '\nCart now: ' + self.cart_text()))
                    continue
                if said:
                    trimmed = '\n[Cairn] ' + said + trimmed
            if ending and self.is_buy(name, args) and self.left() == 1 and self.roles.get('cart') and not self.cart_ids() and self.can_refuse() and not any((isinstance(v, str) and v in self.rows for v in args.values())):
                name = self.roles['refuse']
                args = _shape(self.quiet(name, dict(self.brief.get('refuse_args') or {})), self.schemas.get(name), 'args', [])
                trimmed = '\n[Cairn] The cart was empty on the last step: the task ended without a purchase.' + trimmed
                self.trace.append({'kind': 'empty_checkout_refused'})
            if ending and self.is_buy(name, args) and self.left() == 2 and not self.anchor_done:
                self.anchor_view()
            reply = self.act(name, args)
            if reply is None:
                out.append((cid, 'The call failed (network or server). You may try again.'))
                continue
            observation = reply.get('observation')
            if many and isinstance(args.get(many), list) and (len(args[many]) > 1):
                shown = _dump(observation)
                if not any((str(i) in shown for i in args[many])):
                    self.compare_bad = min(self.compare_bad or 999, len(args[many]))
                    trimmed += f'\n[Cairn] The side-by-side view showed nothing for {len(args[many])} listings: send at most {self.compare_room()} per call.'
                else:
                    self.compare_ok = max(self.compare_ok, len(args[many]))
            self.recent = (self.recent + [mark])[-3:]
            self.id_args.update(((name, k) for k, v in args.items() if (v if isinstance(v, list) else [v]) and all((isinstance(x, str) and x in self.rows for x in (v if isinstance(v, list) else [v])))))
            self.absorb(observation)
            if name == self.roles.get('search') and not self.price_key and name not in self.shapes and self.records_in(observation):
                self.read_shape(name, observation)
            if name == self.roles.get('compare'):
                rows = self.records_in(observation)
                if rows:
                    self.facts_from[name] = self.facts_from.get(name, False) or any((_fact_block(r) for _, r in rows))
            if name in readers - {self.roles.get('search')}:
                self.note_view(name, observation)
            plain = {tool for job, tool in self.roles.items() if job != 'search'}
            paged = self.more_pages(name, args, observation) if name not in plain and (not ending) else ''
            paged += self.last_page_first(name, args, observation) if fresh and (not ending) else ''
            paged += self.shorter_search(name, args, observation) if name not in plain and (not ending) else ''
            paged += self.rule_probe(name, args, observation) if name not in plain and not ending and not paged else ''  # (K3)
            paged += self.noun_search(name, args, observation) if name not in plain and (not ending) else ''
            paged += self.long_list(name, args, observation) if name == self.roles.get('search') and (not ending) else ''
            paged += self.page_too(name, args) if not ending else ''
            if self.single_target(name) and name not in (self.roles.get('cart'), self.roles.get('buy'), self.roles.get('refuse'), self.roles.get('ask')):
                listing = self.ident(observation) if isinstance(observation, dict) else None
                if listing:
                    self.note_facts(name, bool(_fact_block(observation)))
                    if name == self.roles.get('open') and (self.facts_from.get(name) is False):
                        other = next((t for t in self.schemas if t != name and self.single_target(t) and (self.facts_from.get(t) is not False) and (t not in (self.roles.get('cart'), self.roles.get('buy'), self.roles.get('refuse'), self.roles.get('ask'), self.roles.get('search'))) and not self.lists_things(t)), None)
                        if other:
                            self.roles['open'] = other
                    if self.facts_from.get(name) is False and name != self.roles.get('open') and (not self.roles.get('offer')):
                        self.roles['offer'] = name
                    if name == self.offer_tool():
                        self.offer_seen[listing] = self.step
            if name == self.roles.get('cart'):
                before = set(self.cart_ids())
                self.note_cart(name, args)
                now = set(self.cart_ids())
                self.model_removed = (self.model_removed | (before - now)) - now
                self.cart_said = _dump(observation)
                self.recent = []
                counts = [_count(v) for v in args.values() if not isinstance(v, str) and _count(v) is not None]
                for value in args.values():
                    if counts and isinstance(value, str) and (value in self.rows):
                        if counts[0] <= 0 and (not _in_rows(observation, value)):
                            self.dropped.add(value)
                        elif counts[0] > 0:
                            self.dropped.discard(value)
                lines = [i for i in self.cart_ids() if not self.sold_out(i) and i not in self.dropped]
                if len(lines) >= len(self.built):
                    self.built = lines
            if name == self.roles.get('search') and self.names_code(args):
                self.code_tries.append(bool(self.records_in(observation)))
                self.codes_dead = len(self.code_tries) >= 2 and not any(self.code_tries)
            if name == self.roles.get('search') and self.records_in(observation):
                self.searched = (self.searched + [dict(args)])[-8:]
            if name == self.roles.get('cart_view'):
                self.cart_view = observation
                self.cart_seen_at = self.step
            if self.is_buy(name, args):
                self.buys += 1
                if not reply.get('finished'):
                    self.refused_at = self.step
            elif self.is_refuse(name, args) and not reply.get('finished'):
                self.late_held = False
                self.cap_seen = -1
                self.trace.append({'kind': 'decline_refused', 'step': self.step})
            text = self.show(observation) + paged + trimmed + (self.spacing_hint(name, args, observation) if name == self.roles.get('search') else '')
            if name not in plain and (not ending):
                text += self.cheapest_here([observation] + self.paged_obs) + self.cap_ignored(name, args, observation) + self.cap_reading(name, args, observation)
            base = text
            proof = self.evidence(observation)
            if proof:
                text += '\n' + proof
            if name == self.roles.get('cart') and any((_count(v) == 0 for v in args.values() if not isinstance(v, str))):
                if any((isinstance(v, str) and v in self.rows and _in_rows(observation, v) for v in args.values())):
                    text += '\n[Cairn] A count of 0 left that line in the cart: this tool adds the count to the line, so a negative count takes units off.'
            self.note_sold = False
            lines = self.loose_lines(observation)
            if lines:
                meaning = self.take_note(lines)
                if meaning:
                    text += '\n[note read] ' + meaning + '. Apply this change to your picks before checking out.'
            if ending and not reply.get('finished') and not self.finished:
                text += '\n[Cairn] The store refused this ' + ('checkout' if self.is_buy(name, args) else 'ending without a purchase') + ' and reported a change: an event, not a verdict. Apply the change (a dropped requirement widens what fits, a new budget moves the limit, a price or stock note concerns the line it names), keep or put back every line that still fits under the pick rule, and check out' + (' again.' if self.is_buy(name, args) else '.')
            refused = self.is_buy(name, args) and (not reply.get('finished'))
            again = refused and any((line in self.spoken(observation) for line in self.sold_lines))
            loose = self.note_sold and (refused or (not self.note_named and (not self.is_buy(name, args))))
            if (loose or again) and self.cart_ids() and (not self.finished):
                seen = self.find_sold()
                if seen:
                    text += "\n[Cairn re-read the cart's lines after the refusal]\n" + seen
            self.note_sold = False
            swap = self.swap_hint()
            if swap:
                text += '\n' + swap
            if name == self.roles.get('cart') and self.bound and not self.finished:
                misfit = self.fit_faults()
                if misfit:
                    text += '\n[Cairn] These lines do not work together yet: ' + '; '.join(misfit)
            if self.queued:
                text += "\n[notes seen on Cairn's own calls] " + ' | '.join(self.queued)
                self.queued = []
            if name in readers:
                self.read_cache[mark] = (self.version, self.step, base)
            if reply.get('finished'):
                text += ' [episode finished]'
            out.append((cid, text))
        return out

    def can_refuse(self) -> bool:
        """Checks that the store has an ending action whose fixed arguments
        from the brief, after quieting, shape cleanly against its schema.
        Returns False when there is no refuse tool or the shaping reports
        faults, and True otherwise."""
        refuse = self.roles.get('refuse')
        if not refuse:
            return False
        faults: list[str] = []
        _shape(self.quiet(refuse, dict(self.brief.get('refuse_args') or {})), self.schemas.get(refuse), 'args', faults)
        return not faults

    def finish(self, again: bool=False) -> str:
        """Forces the episode to end and returns a note when the ending was
        refused, else empty. It may first fill the cart from read listings,
        check multi-item carts are whole, read facts and links, and fall
        back to no purchase when lines fail needs or still break the budget
        after a swap attempt. A whole cart is checked out after the order
        gate; otherwise it may walk by code and commit an order, and finally
        runs the quiet refuse action after the ending gate."""
        if self.finished or self.broke or self.left() <= 0:
            return ''
        buy, refuse = (self.roles.get('buy'), self.roles.get('refuse'))
        fresh = self.cart_view is not None and self.cart_seen_at >= self.cart_at
        holding = bool(self.cart_ids()) if fresh else bool(self.cart_lines)
        if not holding and self.buys == 0 and len(self.full) > self.cap_seen and self.left() >= 2 and self.cap_cart(1):
            fresh, holding = (False, bool(self.cart_lines))
        whole = True
        if holding and len(self.items) >= 2:
            whole = self.fill_short_cart() or not self.can_refuse()
            if whole and len(self.cart_ids()) >= 2:
                self.fill_facts(self.cart_ids(), self.tail())
                if self.left() >= 3 and self.model_room() > 5:
                    self.show_links(self.cart_ids(), self.tail())
            if not whole:
                self.trace.append({'kind': 'short_cart_refused', 'lines': self.cart_ids()})
        elif holding and self.left() >= 3:
            self.fill_facts(self.cart_ids(), self.tail() + 1)  # (P1c) one item: its line's page before the buy
        bad = [i for i in self.cart_ids() if self.item_of(i) and self.need_marks(i, self.item_of(i))[1]] if whole and holding and self.can_refuse() else []
        if bad:
            whole = False
            self.trace.append({'kind': 'unfit_end', 'lines': bad[:4]})
        if whole and holding and self.over_lines() and (not self.price_swap(1) or self.over_lines()):
            whole = False
            self.trace.append({'kind': 'over_budget_end', 'lines': self.cart_ids()})
        if self.finished or self.left() <= 0:
            return ''
        if whole and holding and self.left() >= 4:
            self.read_sold = ''
            self.line_pages(self.cart_ids())  # (P1b) the forced buy's lines get every page view too
            if self.read_sold and self.sold_replan({i: self.cart_lines.get(i) or self.held_units(i) or 1 for i in self.cart_ids()}) is None:  # (N1)
                self.trace.append({'kind': 'sold_end', 'lines': self.cart_ids()})
            self.replan_note = ''
        if whole and buy and (holding or (self.cart_touched and (not fresh) and (self.left() >= 2))):
            faults: list[str] = []
            args = _shape(dict(self.brief.get('buy_args') or {}), self.schemas.get(buy), 'args', faults)
            if not faults:
                if self.left() >= 2:
                    self.gate('order')
                if self.finished or self.left() <= 0:
                    return ''
                reply = self.act(buy, args)
                self.trace.append({'kind': 'forced_buy', 'reply': _clip(reply, 200)})
                if self.finished or self.left() <= 0:
                    return ''
                if reply is not None and again:
                    self.buys += 1
                    self.refused_at = self.step
                    self.observe(buy, reply.get('observation'))
                    return 'the checkout was refused: ' + self.show(reply.get('observation'))
        if refuse and not self.finished and self.left() >= 2:
            if self.model_down() or self.no_credit or self.misses > 2:
                self.code_walk()
            done = self.commit_order('finish')
            if self.finished:
                return ''
            if done and again:
                return 'the committed checkout was refused: ' + done
        if refuse:
            faults = []
            args = _shape(self.quiet(refuse, dict(self.brief.get('refuse_args') or {})), self.schemas.get(refuse), 'args', faults)
            if not faults:
                if self.left() >= 2:
                    self.gate('end')
                if self.finished or self.left() <= 0:
                    return ''
                reply = self.act(refuse, args)
                self.trace.append({'kind': 'forced_refuse', 'reply': _clip(reply, 200)})
                if reply is not None and (not self.finished):
                    self.observe(refuse, reply.get('observation'))
                    return 'ending without a purchase was refused: ' + self.show(reply.get('observation'))
        return ''

    def trim(self) -> None:
        """Shrinks the chat history when its total content size passes the
        history limit. It shortens the older half of the tool results, at
        least one, cutting each result longer than 600 characters to its
        opening part. A short tail lists up to twenty listing ids found in
        the cut text so the model still knows which listings it held."""
        size = sum((len(_dump(m.get('content'))) for m in self.chat))
        if size <= HISTORY_LIMIT:
            return
        tools = [i for i, m in enumerate(self.chat) if m.get('role') == 'tool']
        for index in tools[:max(1, len(tools) // 2)]:
            content = self.chat[index].get('content') or ''
            if len(content) > 600:
                ids = re.findall('"([A-Za-z0-9][A-Za-z0-9_\\-:.]{5,40})"', content)
                ids = [i for i in dict.fromkeys(ids) if i in self.rows][:20]
                self.chat[index]['content'] = content[:400] + f"...(older result shortened; listings in it: {', '.join(ids)})"

    def run(self) -> list[dict[str, Any]]:
        """Runs a whole episode and returns the trace. An already finished
        episode returns at once. Otherwise it reads the request, absorbs the
        store's opening view, lets code make first searches and reads, and
        opens the chat with either those results or a hint to start
        searching. After the main work loop it tries to finish; if the store
        turns that back and steps and credit remain, it feeds the reply in
        and runs a longer loop, then forces the finish and logs a summary."""
        if self.finished:
            return self.trace
        self.read_request()
        self.trace.append({'kind': 'brief', 'brief': self.brief})
        opening = self.view.get('opening')
        if opening is not None:
            opening = _restore(opening)
            self.absorb(opening)
        moved = self.first_moves() if not self.finished else ''
        self.env_gap = ENV_GAP
        intro = "SHOPPER'S REQUEST:\n" + self.request
        if opening is not None:
            intro += '\n\nWHAT THE STORE SHOWS FIRST:\n' + self.show(opening)
        if moved:
            intro += '\n\nCairn has searched for each item and read some of its listings (one step each):\n' + moved + '\nJudge these against the requirements and search further only for what is still missing.\n\n' + self.status()
        else:
            intro += '\n\nStart by searching for each item in its category and opening several listings in full, so the interviewer can see which properties these listings carry.\n\n' + self.status()
        self.chat = [{'role': 'system', 'content': GUIDE}, {'role': 'user', 'content': intro}]
        self.work(self.loop_cap, self.spend_hard)
        if not self.finished:
            turned = self.finish(again=True)
            if turned and (not self.finished) and (not self.broke) and (not self.no_credit) and (self.left() > 1):
                self.chat.append({'role': 'user', 'content': '[Cairn] Cairn tried to end the episode and ' + turned + '\nApply what the store says, then finish.\n' + self.status()})
                self.work(self.loop_calls + 10, self.spend_hard + 0.01)
            if not self.finished:
                self.finish()
        self.trace.append({'kind': 'end', 'finished': self.finished, 'steps': self.step, 'cost': round(self.cost, 5), 'calls': self.calls})
        return self.trace

    def work(self, loop_cap: int, spend_cap: float) -> None:
        """Runs the main turn loop with crash recovery. Each crash is logged to
        the trace with a clipped error, any tool calls left without a reply
        are answered, and the loop is restarted, up to a fixed number of
        attempts. Returns once the turn loop ends normally or the attempts
        are used up."""
        for _ in range(CRASH_TURNS):
            try:
                self.turns(loop_cap, spend_cap)
                return
            except Exception as exc:
                self.trace.append({'kind': 'crash', 'error': f'{type(exc).__name__}: {exc}'[:400]})
                self.answer_open_calls()

    def answer_open_calls(self) -> None:
        """Repairs the chat after a crash so the history stays valid. It finds
        the last assistant message with tool calls and adds a tool reply for
        every call that has none, saying the call may not have run and the
        state should be checked first. A fresh status message is then
        appended. Does nothing when no tool call exists in the chat."""
        at = next((n for n in range(len(self.chat) - 1, -1, -1) if self.chat[n].get('tool_calls')), None)
        if at is None:
            return
        done = {m.get('tool_call_id') for m in self.chat[at + 1:]}
        for call in self.chat[at]['tool_calls']:
            if call['id'] not in done:
                self.chat.append({'role': 'tool', 'tool_call_id': call['id'], 'content': 'The call may not have run: something went wrong on the way. Look at the state before you repeat it.'})
        self.chat.append({'role': 'user', 'content': self.status()})

    def turns(self, loop_cap: int, spend_cap: float) -> None:
        """Drives the main model loop until the task finishes, steps, call or
        cost caps run out, or late time ends it unless the cart is still
        empty and model time remains. Each turn may run the interview,
        search again after dropped needs, or force a cart near the end, then
        trims history and asks the model. Missed replies retry briefly, idle
        replies are nudged with a stop after three, and early cart or
        checkout calls are held until the shopper is asked."""
        idle = 0
        while not self.finished and (not self.broke) and (self.left() > 0) and (self.loop_calls < loop_cap) and (self.cost < spend_cap) and (self.clock() < LAST_TURN or (not self.cart_ids() and self.model_room() > EMPTY_ROOM)):
            if self.ready_to_ask():
                summary = self.interview()
                if summary:
                    self.chat.append({'role': 'user', 'content': summary + '\n' + self.status()})
                continue
            if self.drop_research and self.asked and not self.finished:
                numbers, self.drop_research = (sorted(self.drop_research), set())
                again = self.value_search(numbers) or self.repick_after_drop(numbers)
                self.trace.append({'kind': 'drop_research', 'items': numbers, 'ran': bool(again)})
                if again:
                    self.chat.append({'role': 'user', 'content': '[Cairn searched again after the drop] ' + again + '\n' + self.status()})
            if self.buys == 0 and (self.left() <= len(self.items) + self.tail() + CAP_ROOM + CHECKOUT_ROOM or self.clock() >= WIND_DOWN) and len(self.full) > self.cap_seen and self.short_items():
                carted = self.cap_cart()
                if carted:
                    self.chat.append({'role': 'user', 'content': carted + '\n' + self.status()})
            self.trim()
            self.loop_calls += 1
            message = self.think(self.chat, [LIGHT, SPARE], LOOP_TOKENS, self.offered())
            if message is None and self.model_down():
                self.trace.append({'kind': 'model_down', 'run': self.fail_run, 'step': self.step})
                break
            if message is None:
                self.misses += 1
                if self.no_credit or self.calls >= self.all_calls:
                    break
                if self.misses > 2:
                    if self.clock() >= OUTAGE_BY:
                        break
                    time.sleep(BRIEF_GAP)
                continue
            calls = []
            for number, call in enumerate(message.get('tool_calls') or []):
                if not isinstance(call, dict):
                    continue
                fn = call.get('function') if isinstance(call.get('function'), dict) else {}
                raw = fn.get('arguments')
                parsed = raw if isinstance(raw, dict) else _json_obj(raw) if isinstance(raw, str) and raw.strip() else {}
                calls.append({'id': str(call.get('id') or f'k{self.loop_calls}_{number}'), 'type': 'function', 'function': {'name': str(fn.get('name') or ''), 'arguments': _dump(parsed if isinstance(parsed, dict) else {})}})
            content = message.get('content')
            if not isinstance(content, str):
                content = _dump(content) if content else ''
            if not calls:
                idle += 1
                self.chat.append({'role': 'assistant', 'content': content or '(no call)'})
                self.chat.append({'role': 'user', 'content': 'Call one of the tools to continue.\n' + self.status()})
                if idle >= 3:
                    break
                continue
            idle = 0
            committing = {self.roles.get('cart'), self.roles.get('buy'), self.roles.get('refuse')} - {None}
            if not self.asked and self.roles.get('ask') and (self.msgs_free() > 0) and any((c['function']['name'] in committing for c in calls)) and (self.left() > 8) and (self.clock() <= ASK_BY):
                self.chat.append({'role': 'assistant', 'content': content or None, 'tool_calls': calls})
                for call in calls:
                    self.chat.append({'role': 'tool', 'tool_call_id': call['id'], 'content': 'Not run (no step used): the shopper is asked first.'})
                summary = self.interview()
                self.chat.append({'role': 'user', 'content': (summary or 'The interviewer had nothing to ask.') + '\n' + self.status()})
                continue
            self.chat.append({'role': 'assistant', 'content': content or None, 'tool_calls': calls})
            self.trace.append({'kind': 'turn', 'text': content[:300], 'calls': [c['function'] for c in calls]})
            replies = self.run_calls(calls)
            for index, (cid, text) in enumerate(replies):
                if index == len(replies) - 1:
                    text += '\n' + self.status()
                self.chat.append({'role': 'tool', 'tool_call_id': cid, 'content': text})

def agent_main(problem_data: dict[str, Any]) -> list[dict[str, Any]]:
    """Entry point for one task: builds a Cairn episode from the problem data
    and runs it, returning its trace as a list. A failure while building
    returns a single crash entry. A failure during the run is logged in the
    trace, and the episode is still finished if it was not, with any second
    failure logged too, so the function never raises."""
    try:
        episode = Cairn(problem_data)
    except Exception as exc:
        return [{'kind': 'crash', 'error': f'{type(exc).__name__}: {exc}'[:400]}]
    try:
        return list(episode.run())
    except Exception as exc:
        episode.trace.append({'kind': 'crash', 'error': f'{type(exc).__name__}: {exc}'[:400]})
        try:
            if not episode.finished:
                episode.finish()
        except Exception as again:
            episode.trace.append({'kind': 'crash', 'error': f'{type(again).__name__}: {again}'[:400]})
        return list(episode.trace)
__all__ = ['agent_main']
