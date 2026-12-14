from __future__ import annotations
import json
import random
import re
import time
from typing import Any
from src.agent.proxy_client import ProxyClient
import threading
LIGHT = 'anthropic/claude-haiku-5.5'
HEAVY = 'anthropic/claude-sonnet-5.5'
SPARE = 'openai/gpt-6-luna'
LOOP_CALLS = 42
ALL_CALLS = 60
SPEND_SOFT = 0.055
SPEND_HARD = 0.078
RATES = {'anthropic/claude-haiku-5.5': (0.126, 0.011, 0.457), 'openai/gpt-6-luna': (0.125, 0.01, 0.5)}
HEAVY_RATE = (2.0, 0.2, 10.0)
AUDIT_ROUNDS = 3
AUDIT_ROOM = 0.01
WALK_PAGES = 8
WALK_RESERVE = 10
LIST_TOKEN_CHARS = 20
LIST_KEYS = 2
AHEAD_PAGES = 2
AHEAD_ROOM = 20
HEAVY_ROOM = 0.02
WAITS = (4, 10, 20, 35)
WAIT_TOTAL = 45
BRIEF_BY = 120.0
BRIEF_GAP = 10.0
OUTAGE_BY = 150.0
SHOW_CHARS = 450
LIST_CHARS = 200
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
SET_SHOWN = 2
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
MIX_LABELS = 3
TEXT_CHARS = 3000
OBS_LIMIT = 15000
HISTORY_LIMIT = 150000
GATE_ROUNDS = 3
AUTO_PAGES = 6
LONE_PROBE = 200
LONE_ROWS = 80
LONE_PAGES = 8
LONE_OPEN = 5
LONE_TOTAL = 30
CHEAPER_OPENS = 3
U1_OPENS, U1_SHOWN, U1_ROOM = 3, 6, 10
U2_OPENS = 2
TASK_SECONDS = 300.0
TIME_MARGIN = 20.0
CALL_FLOOR = 6.0
ASK_BY = 165.0
QUESTION_BY = 210.0
WIND_DOWN = 200.0
LAST_TURN = 255.0
LATE_STOP = 280.0
EMPTY_ROOM = 12.0
LATE_BY = 190.0
LATE_STEPS = 8
SCARCE_MESSAGES = 2
LIST_SIZE = 12
LIST_MIXED = 8
LIST_STEPS = (1, 3)
LIST_STEPS_PAIR = (3, 8)
LIST_STEPS_MIXED = (3, 3)
CAP_ARG = '(?:^|_)(?:cap|max|maximum|ceiling|under|up_?to|at_?most)(?:_|$)'
CAP_NOT = 'result|row|page|count|size|num|item|step'
CAP_PRICED = 'price|cost|budget|spend|money|amount'
CAP_LOW = '(?:^|_)(?:min|minimum|low|lowest|least|from|start|offset|floor)(?:_|$)'
EARLY_TRAILS = 6
CAP_CHANCE = 0.05
WALK_SEARCHES = 12
LINK_OPENS = 4
OTHER_VALUE = '\\b(?:not|differ\\w*|other than|unlike|anything but|something else)\\b'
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
GUIDE = 'You are Cairn, a careful buyer working for one shopper in an online store. You can act only by calling the store\'s tools. The episode is graded 1 or 0: it earns 1 only when the finish is exactly right. A purchase must contain every requested item at the requested quantity, each meeting every requirement in force when you check out, inside the budget; or, when the store truly has nothing that meets everything, the episode must end with the no-purchase tool in the way the request asks.\n\nHOW THE STORE WORKS\n- Every tool call is one step and steps are limited; thinking costs nothing. Tool names, argument names and result shapes are particular to this store: read each tool\'s description and schema and use the exact argument names and allowed values.\n- Search tools can be narrow: a category filter, a keyword mode that may only read the first words of the query, a page size of a few rows, a token or offset for the next page. Compare the reported total with the rows you have seen and page on (with the exact token or offset the store gives) when the answer depends on seeing all of them. Keyword queries work best short and value-first (the wanted value plus the product noun); a store\'s search can read attribute values and shop names as well as titles and may want every word, so a few required values plus the noun can list nearly the whole fitting set, and a model or part code may find nothing (one try tells). A filtered search that returns no rows usually means the filter value or the filter parameter is wrong: retry with the label exactly as result rows show it, or with another filter parameter.\n- Search rows are summaries. Stores split a listing\'s record differently: one view can show its attributes (properties), another only its offer and description, and a side-by-side view may carry either. The ledger names the tool that shows attributes once Cairn knows it. Judge every requirement on a property from those attributes, so read them for each listing you may buy; one call that shows several listings saves steps when it shows what you need. Never open a listing again when nothing has changed since you read it. Each reply costs about 15 seconds of the 300 the episode has, so put every store call you already know you need into the same reply (the searches for several items, every listing you mean to open), not one call per reply.\n- Questions to the shopper are handled for you by Cairn\'s interviewer, so you never message the shopper yourself. Its answers arrive in the conversation and are added to the ledger.\n- The request can also ask for steps along the way: an approval, a message, something to check or read first. The ledger lists them. Cairn carries out the ones due just before the order or the ending itself when you call the checkout or the ending tool, so never wait for those and never end without a purchase because of them; do any others with the store\'s tools (product questions go through Cairn\'s interviewer).\n\nWHAT COUNTS AS A FIT\n- The kind of product is decided by the listing\'s category label: only the label that matches the requested item as a whole counts, never a neighbouring one.\n- A requirement on a property is met when the listing\'s attribute for that property states the value. Key spelling does not matter (spaces, underscores, camel case, prefixes), but a base or boost clock or frequency (keys such as base clock, base frequency, boost clock) does not state a processor speed or clock speed requirement, and neither does a GHz figure in the title or description of a listing whose attributes give only such a base or boost value; and one element of a comma or slash list is enough. Values match by their words: case, singular or plural and plain synonyms are fine, and a value that contains the required value\'s words counts ("deep teal" meets teal, "extra roomy fit" meets roomy). A value with different words does not count (an abbreviation or code is not the word it stands for, and "teal green" is not "sea green"). Units are converted before comparing numbers, limits include the edge value, and a range must lie wholly inside a limit.\n- An attribute whose key names the requirement\'s property (under that name or a plain synonym) decides: if it says something else, the listing fails whatever other keys or the title say. A value under a key that adds the item\'s own name to the property (a bag\'s "bag shape") counts even when the bare key ("shape") says something else. A key for a different property, even a related one (a handle colour is not the body\'s colour), decides nothing about the requirement. Cairn adds [evidence] lines after opened listings with the keys whose names match a requirement.\n- When the listing has no attribute for that property, the wanted value stated under another attribute (for example a list of styles or features that includes it) or in the title or description counts. When the request ranks the listings (the cheapest, or the most or least of a measure), that ranking decides and a title naming the value still meets the requirement; otherwise take one whose attribute named for that property gives the wanted value, when such a listing has been read. A number of another kind does not (a weight is not a capacity), nor a bare figure whose text does not say what it measures.\n- When the category label itself states a requirement\'s value (a season or audience in the label), that requirement is met by the category. A listing under the requested label is that kind of product even when its title or description names something else, so judge it on the requirements, price and stock.\n- A requirement can point at another listing instead of giving a value ("the same X as the listing sold by <shop> with <property>", "within N of the X on the page of ..."). Resolve it first: find that listing (search its category, brand, shop or words), open its page in full with the single-item or side-by-side tool (a search row is not enough), and when that page refers you to a further listing for the property, find and open that one the same way; the last page gives the value; when the requirement asks for what goes with that listing\'s value (its partner, its counterpart) and the page names what its value pairs with, the requirement is that other value. The order counts only when every page of that chain was opened. When the wanted value is anything but that other listing\'s value, the rule excludes only listings sharing that exact value, and never end without a purchase because of it alone.\n- When a listing you are about to buy sends you to another page for more about it, look at that page before you buy.\n- When one requested item must fit another (an accessory for a device), choose the two together from the listings\' own words (a list of what it fits, a model or series code that both pages carry). When no accessory that meets its own requirements fits the device you picked, switch to another device that meets its requirements and that such an accessory fits; never end without a purchase while that switch is untried.\n- When several requested items must work with one another (one model or series code that each listing names), start with the item whose own requirements leave the fewest listings (usually the item carrying the longest list of requirements): find those listings, note the models they go with, and choose the device and the other items among listings that go with one of those models. Do not fix the device first and hope its partners exist.\n- Respect exclusions and closed lists. Wishes ("ideally", "would be nice") are tie-breakers only.\n- Never buy an item that the store shows as sold out; the total (price times quantity, summed over every line) may not exceed the budget; equal is fine.\n\nCHOOSING\n- When the request asks for the cheapest (lowest total, smallest price), the order must hold the lowest-priced listing among ALL listings that fit. Find the whole fitting set (page through it: result rows are often in no price order, and Cairn reads the next pages of a short result itself), check candidates in ascending price, and take the first that fully fits. When a search takes a maximum price, use it: list the category below the price of your current best pick, so only cheaper candidates are left to check.\n- When the request asks for the most or least of some measure, compare every fitting listing on that measure and take the extreme; a listing that does not state the measure cannot win.\n- Otherwise any listing that meets everything is right: do not waste steps hunting for something better.\n- Cart each item as soon as you have opened a listing that meets every requirement for it (with a cheapest, most or least pick: once you have compared the fitting set), then move on. Stores often sell out a carted line soon after it is added, and an early cart leaves steps to replace it.\n- A request for several different items needs one cart line per item, each at its requested quantity.\n\nCHANGES WHILE YOU WORK\n- The shopper or the store can change things: a new budget, a requirement added or dropped, a price change, a listing sold out. They appear inside tool results, often when you try to check out (a refusal); a note counts whichever tool\'s result shows it, and the ledger lists the requirements in force. The episode goes on after a refusal: apply every change, fix the cart and check out again.\n- Price and stock can change silently: Cairn re-reads the cart\'s lines and looks at the cart when you call the checkout, so do not spend a turn on either.\n\nFINISHING\n- Put exactly the chosen lines in the cart (remove anything else), then check out with a call on its own.\n- End without a purchase only after a real search finds no listing that meets everything. Running short of steps proves nothing of the kind: then check out the best cart you have. Follow the request\'s wording for that ending, and when a remark is needed, keep it short and name no listing.\n- Every reply must call at least one tool. Keep your text short: what you know, then the next move.'
BRIEF = 'You prepare a shopping task for an agent. Read the shopper\'s request and the store\'s tools and return ONE JSON object (compact, no indentation, nothing else) with these keys:\n\n"items": a list with one entry per distinct product the shopper wants bought, each {"name": the kind of product in the request\'s words, "shelf": the store\'s category label for it when a tool lists labels (copy it exactly), or the category the request itself names for it ("a coat in rainwear" gives "rainwear"), else "", "quantity": units of that one listing (integer, 1 when not stated; a pair or a set that is one listing counts as 1), "unit_cap": the highest price allowed for ONE unit of this product (a number in the request\'s own unit), when the request sets a price limit for this product by itself (a per-unit limit on it, whether or not the whole purchase has a limit too), else null, "musts": a list of firm requirements on that product, each "property: constraint" with the exact value, limit, exclusion or closed list. An exclusion is always written "property: not X" (several excluded values as "not X or Y"), however the request rules the value out; a value whose own name starts with "no" or "non" is a value, not an exclusion. Name the property with the request\'s own word for it ("meant for a lakeside occasion" gives "occasion: lakeside", "a 12-inch blade" gives "blade length: 12 inch"); do not swap it for a neighbouring property. A must whose value is read from another listing is ONE must holding the whole description of that listing ("rim colour: unlike the rim colour of the kettle Ovarno sells with a glass lid"): words that describe that other listing (its shop, its kind, "with <property> <value> and <property> <value>" after it) stay inside that one must and are never musts of this product; that must keeps the request\'s own words for how the two values relate, copied as written ("goes with", "pairs with", "unlike", "within"): never rewrite one relation as another, and write "same as" only where the request says the two values are equal; a value that must go with or pair with that listing\'s value is the partner the store names for it, never that value itself}. Never put price, budget, stock or quantity into musts. The story around the request (the person meant to use it, where it will stand, what went wrong before, the occasion behind it) is context, not a must, unless it states a property\'s value or limit outright; and never turn words that are part of what the product is called (a season or an audience named with the product) into musts: those belong to "name". A use or occasion the request makes a property of the product itself ("blazers for business wear", "a dress made for parties", "a bag, and it is for a wedding", "the occasion has to be party") IS a must on that property ("occasion: business"), unless the store\'s category label already names it; a particular person\'s event, a person or a setting the product is bought for ("to wear at his wedding", "for a colleague"), and how it should sit, feel or look in use, stay context. A product the request names in one phrase joined by "and" (one "I want ..." with one quantity, often the name of one store department) is ONE item; make separate items only when the request gives each product its own quantity or its own requirements. A product the request names only to describe another listing that a value is read from is not bought and is never an item.\n"budget": the most the shopper will pay in total as a number in the request\'s own unit, or null; it caps the whole purchase: a limit the request sets for one product by itself is that item\'s "unit_cap", not the budget.\n"budget_unit": that unit in words (for example "cents"), or null.\n"budget_scope": "total" when the limit covers the whole order, "each" when it is per item, null when there is no limit.\n"in_stock_only": true unless the request clearly accepts items that are not available.\n"pick": "cheapest" when the request asks for the lowest price or smallest total, "most" or "least" when it asks for the extreme of some measure, else "any". Remarks that money is tight are not a pick rule.\n"pick_measure": what is maximised or minimised for "most"/"least", else "".\n"messages": how many messages the shopper allows the agent to send (integer), or null when not stated.\n"steps": how many steps, moves or tool calls the request allows (integer), or null.\n"lookups": a list of the musts (copied exactly) whose value must first be read from another listing the request points at, else [].\n"linked_rules": a list with one entry for each requirement on one requested item that applies or not according to a property of the listing chosen for another requested item, each {"if_item": the item number the requirement depends on, "if_property": that item\'s property, "if_values": [the value or values the request names for it], "holds_when": "is" when the requirement applies if that property has one of those values, "is not" when the request names the values that switch the requirement off, "then_item": the item number the requirement is on, "then_property": its property, "then_value": the value it must then have}; [] when the request has no such requirement. Such a requirement is never a must of either item: leave both the dependent requirement and the value it depends on out of "musts".\n"rules": a list of every instruction the request gives about how to work or how to end, each in at most 12 words.\n"wishes": a list of things the shopper would merely like.\n"ask_first": a list of things the request explicitly says to check with the shopper before choosing (empty when none).\n"process": a list of the steps the request requires the agent to take besides finding and buying the right items (getting the shopper\'s approval, telling or showing the shopper something, checking something with them, reading something first, using a particular tool), each {"step": what must be done, in at most 15 words, "when": "choose" (before the products are chosen), "order" (right before checking out) or "end" (just before ending without a purchase), "messages": how many messages to the shopper it takes (0 when none), "reply": true when the agent may go on only after the shopper has answered or agreed, false when the step only tells or shows the shopper something}; [] when the request asks for no such step. Requirements on the items, the budget, stock, the limits on messages and steps, and how to end when nothing fits are not steps.\n"quiet_decline": true when the request says not to suggest or name alternatives when nothing fits, false when it asks for them, null when it says nothing.\n"fits": a list of {"item": item number, "with": item number} for each requested item that the request says must work with, fit or suit ANOTHER requested item (the one the agent picks); [] when none.\n"roles": an object naming the exact tool for each job, or null when no tool does it: "search", "open" (shows one listing\'s attributes or properties; when two single-listing tools exist, the one whose description promises attributes, properties or specifications), "offer" (shows one listing\'s current offer, such as its price and stock, when that is a different tool from "open"), "compare" (several listings in full), "ask" (sends a message to the shopper), "cart" (changes the cart), "cart_view" (shows the cart), "buy" (checks out), "refuse" (ends without a purchase).\n"search_words": {"tool": the tool that searches listings by free words (when one tool lists a category and another takes words, the one that takes words), "field": its parameter that takes the words, "args": the fixed arguments that make it search by words (for a tool with a mode argument, that mode), else {}}.\n"lister": {"tool": the tool that lists the listings of one category without search words (the "search_words" tool again when one tool does both), "category_field": its parameter that takes the category\'s name, "cap_field": its parameter that takes a highest price, or null when no parameter does that, "args": the fixed arguments that make it list a category (for a tool with a mode argument, that mode), else {}}; null when no tool lists a category.\n"buy_args": the fixed arguments that make the "buy" tool check out (for a tool with a mode argument, that mode), else {}.\n"refuse_args": the fixed arguments that make the "refuse" tool end without a purchase, else {}.\n'
PLAN = 'You choose the questions a shopping agent sends to a shopper. Shoppers hold a few firm preferences they did not write down, each about one property of one requested product. A question reveals a preference only when it names that exact property; a property the shopper has no view on gets "don\'t mind", and one the shopper does not think about at all gets a puzzled reply, so every property named spends part of a message.\n\nYou get the request, the items with what the request already settles for each, and a numbered list of attribute keys seen on opened listings of each item\'s category, with how many of those listings carry the key and example values. An unwritten preference may be on a property that no listed key names.\n\nChoose the properties in this order:\n0. What the request itself asks you to check with the shopper (listed under ASK FIRST when there is any), each named by the property it is about.\n1. Hinted properties. The request\'s story often points at an unwritten preference without giving its value: a sentence about something the shopper cannot judge or leaves to you, someone whose taste decides, the product\'s looks or the setting it belongs in, the person meant to use or wear it, or what is inside it. For each such sentence, name the one property it points at and the item it is about, in the order the story gives them.\nName a hinted property by a listed key of that item when one fits the hint (a hint about who will wear it: the key for gender or audience; about its looks: the listed key for colour, pattern or finish that most of its listings carry); a property no listing of the item carries comes after the item\'s three most carried keys.\n2. Then the listed keys, ranked: favour the properties a buyer of that kind of product chooses between first (often its type or style, its form or fit, its size, capacity or dimensions, its material, colour or pattern, whichever that kind of product is bought by) and keys carried by most of the item\'s listings; once five or more listings were read, avoid keys seen on only one or two of them.\nSkip a property the request already settles for that item (a requirement names that property; a key whose values only repeat a required value, such as a pattern key showing the required decoration, is NOT settled), a second name for a property already chosen, a key whose values each list several purchase options at once, identifiers, model names, warranty and other logistics. Pack sizes, counts and quantities per pack are properties like any other, and a key marked [not the stated ...] is another property than that requirement, whatever words its name shares with it. Rank every item on its own: its hinted properties first, then its listed keys.\n"label" is the property\'s plain name: for a listed key, all of the key\'s words in plain spelling ("lid colour" for lidColour, "rim finish" for rim_finish; never shortened to "colour" or "finish"); only the property\'s name, no example values, no brackets, no second property.\nChoose up to COUNT for each item, best first. Return ONE JSON object and nothing else: {"ask": [{"item": item number, "label": "...", "hint": "at most 8 of the story\'s words it comes from, or an empty string"}]}, each item\'s picks in rank order'
HEAR = 'A shopping agent asked a shopper some questions. Read each answer and return ONE JSON object and nothing else:\n{"needs": [{"item": item number, "need": "property: constraint", "points": true when the value is to be read from another listing, else false}], "drop": [{"item": item number, "property": "a requirement the shopper now gives up"}], "free": [{"item": item number, "property": "..."}], "crowded": [numbers of the questions whose answer complains that the message asked about too many things or wants them asked one at a time; not answers that only say they did not follow it or want it in simpler words], "budget": new total limit as a number or null}\n- "needs": every firm preference an answer states, with the exact value or limit and its unit ("at least 30 cm", "oval", "not wicker"). Name the need by the property the answer itself names, which may differ from the one asked about; several answers about one property make one need. Copy the value word for word as the answer says it, keeping its nouns and units ("at least 3 shelves", not "at least 3"); the value is only what a listing could state, from the wanted value or its limit word to its end, without the framing the answer puts around it ("oval" for "matching oval", "settled, with oval" or "oval and nothing else", "at least 30 cm" for "equal to at least 30 cm").\n- An answer can give the value by pointing at another listing (a value like, unlike or near the one on some shop\'s product, that product picked out by a few of its properties): that is ONE need on the property the answer names, with "points": true. Its value is the answer\'s own words copied exactly, from the comparison words to the end of that description, including what it says about a listing that page may name; never shorten or reword it. The properties describing the other product are not needs of this item.\n- "free": the property of each question the shopper said they do not mind about.\n- Folksy or roundabout wording that names a value still states that value. Wording that refuses to bargain over a value (it will not be traded, given up or changed) states that value as wanted; write \"not X\" only when the answer rejects X itself.'
NOTE = 'While a shopping agent works, the store showed this note (it may come from the shopper or the store). Return ONE JSON object and nothing else:\n{"kind": "change" when the note changes the task (budget, requirements, a price, availability, a refusal of the order), "error" when it only reports that a call was malformed or not accepted, "other" for anything else, "budget": the new total limit as a number in the request\'s unit, or null, "add": [{"item": item number, "need": "property: constraint"}], "drop": [{"item": item number, "need": "the requirement no longer wanted"}], "gone": [listing ids said to be unavailable], "sold_out": true when it says a chosen listing is gone, sold out or no longer available (even without naming it), "price_moved": true when it says a price changed, "summary": "one short sentence"}\nA replaced requirement is a drop of the old one plus an add of the new one. Report every change in the note.'
CHECK = 'You are the last check before a shopping agent checks out. Decide from the records shown whether this cart is exactly right.\nReading rules: a base or boost clock or frequency (keys such as base clock, base frequency, boost clock) does not state a processor speed or clock speed requirement, and neither does a GHz figure in the title or description of a listing whose attributes give only such a base or boost value; a requirement is met when the listing\'s attribute for that property states the value (any key spelling, one element of a list is enough, case, singular/plural and plain synonyms count, a value containing the required value\'s words counts, such as "deep teal" for teal, units converted, limits include the edge, a range must lie wholly inside); an attribute whose key names the same property as the requirement decides, and if it says something else the listing fails, though a value under a key that adds the item\'s own name to the property (a bag\'s "bag shape") counts even when the bare key ("shape") says something else; a key for a different property, even a related one (a handle colour is not the body\'s colour), decides nothing; when the listing has no attribute for that property, the wanted value stated under another attribute or in the title counts only when no listing of that kind read so far states that value in an attribute named for that property (the notes after the records say when one does), and stated only in the description it counts only when, in addition, no listing shown states that value in an attribute (a number of another kind does not: a weight is not a capacity; nor does a bare figure whose text does not say what it measures); a requirement the category label itself states is met by that category; the category label must match the requested item as a whole, and a listing under the requested label is that kind of product even when its title or description names something else, so judge it only on the requirements, price and stock; a rule of being unlike another listing\'s value counts as met unless the records show that same value; a requirement that rules a value out is broken only when the listing\'s attribute for that property states that value, and a listing lacking an attribute for that property does not break such a requirement; a rule that links one item\'s requirement to the listing chosen for another item (the ledger gives each such rule with its state, in force or not) is judged on the lines the cart holds at this moment. Each requested item must appear as a separate cart line at the requested quantity, nothing else may be in the cart, no line the store marks sold out, and the sum of price times quantity over all lines must stay within the budget; where the ledger gives a price limit for one unit of an item, each unit of that item\'s line must be priced at or below it. The newest record of a listing wins.\nWhen the pick rule is cheapest, most or least, also look at the other listings shown: if one of them clearly fits every requirement and beats the cart\'s choice on that rule, the cart is wrong.\nReturn ONE JSON object and nothing else: {"ok": true or false, "problems": ["short, concrete problem", ...], "better": [listing ids that should replace a cart line, best first]}. Use ok=false only for a problem the records clearly show or a requirement no record addresses.'
READING = 'a base or boost clock or frequency (keys such as base clock, base frequency, boost clock) does not state a processor speed or clock speed requirement, and neither does a GHz figure in the title or description of a listing whose attributes give only such a base or boost value; the listing\'s attribute for a property decides when its key names that same property (any key spelling, one element of a list is enough, synonyms and unit conversions count, a value containing the required value\'s words counts, such as "deep teal" for teal, limits include the edge); a value under a key that adds the item\'s own name to the property (a bag\'s "bag shape") counts even when the bare key ("shape") says something else; a key for a different property, even a related one (a handle colour is not the body\'s colour), decides nothing; when no attribute names that property, the wanted value stated under another attribute or in the title or description counts, though a listing among the records whose attribute named for that property gives the value and costs no more fits better and is named before it (a bare figure that does not say what it measures counts for nothing); a requirement the category label itself states is met by that category; the category label must match the item; a rule of being unlike another listing\'s value counts as met unless the records show that same value; a requirement that rules a value out is broken only when the listing\'s attribute for that property states that value, and a listing lacking an attribute for that property does not break such a requirement; out-of-stock listings and listings that break the budget do not fit.'
AUDIT = 'A shopping agent wants to end without buying because it thinks nothing fits. Check the listing records shown against the requirements, with these reading rules: ' + READING + '\nRecords marked ROW were seen only as a search result row: their page (the attributes) has not been read, so they can be neither passed nor failed on a property the row does not show.\nReturn ONE JSON object and nothing else: {"fits": {"item number": [listing ids that appear to meet every requirement, cheapest first, at most 4]}, "open": [ids of ROW listings of a requested kind, inside the budget, whose page could show that they fit, most promising first, at most 6], "reason": "one sentence"}'
UNMIX = 'A shopper\'s request was read into firm requirements on a product. Some requirements take their value from another listing the request points at, and the words that pick out that other listing (its kind, its shop, the properties named after it with "with ...") are sometimes read by mistake as requirements on the product being bought. Using the request\'s wording, say which of the OTHER REQUIREMENTS below only describe that other listing. Return ONE JSON object and nothing else: {"describe_other": [those requirements copied exactly; empty when every one is a real requirement on the product]}'
TRAIL = 'A shopping agent is about to check out. Some requirements take their value from another listing instead of stating it, and a listing\'s page can send the reader on to a further listing for that property. The order counts only when the agent has opened in full every listing along each such chain. Follow each requirement\'s chain from the requirement\'s own description, link by link, through the pages\' own words, using the records below (OPENED: the agent has opened that page; ROW: its page not read, seen only as a search result row or by its attributes).\nReturn ONE JSON object and nothing else: {"chains": [{"need": the requirement copied exactly, "links": [{"id": the listing id when a record below is that link, else "", "about": how the requirement or the previous page describes that listing, "shop": "the shop or brand name exactly as that description gives it, else \"\"", "kind": "the kind of product that description gives", "values": {"property": "value", one entry for each property value that description gives for that listing}, "find": "for a link not found: search words (its shop and the values the description gives)"}], "done": true when the last link is an OPENED page that states the property\'s value itself (also when the requirement asks for a value other than or unlike that one: the page\'s value is what it is measured against), else false, "value": the property\'s value as stated on that last page; when the requirement asks for what goes with that value and the page names what its value pairs with, that other value; or "", "page_value": the property\'s value exactly as that last page states it, or "", "relation": how the wanted value relates to what that last page states: "same" when it wants that very value, "other" when it wants any value except that one, "partner" when it wants the value the store pairs with that one, "bound" when it sets a limit or a distance measured from that one}]}\nA record is a link only when it matches the whole description of that link: the shop or brand, the kind of product AND every property value the description gives (for example "a 10 pieces multipack" rules out the same shop\'s listing with 10 capsules and no multipack); when no record matches all of it, that link is not found yet, even if the same shop sells other listings of that kind. Give "find" for such a link: the shop\'s name and the description\'s values, as a few search words.\nList each chain\'s links in order and stop at the first link whose page is not OPENED or not found, since its words are still unknown.'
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

def _no_decimals(text: str) -> str:
    out: list[str] = []
    skip = False
    for word in str(text or '').split():
        if re.fullmatch('[-+]?\\d+[.,]\\d+', word):
            skip = True
            continue
        if skip and re.fullmatch('[A-Za-z]{1,6}\\.?', word):
            skip = False
            continue
        skip = False
        out.append(word)
    return ' '.join(out)


def _codes(text: Any) -> list[str]:
    found = re.findall('\\b' + FIT_CODE + '\\b', str(text or ''))
    return [re.sub('[\\s-]+', ' ', c).strip().lower() for c in found if not re.fullmatch('[A-Z][a-z]+ (?:19|20)\\d\\d', c)]

def _code_hit(pattern: str, code: str) -> bool:
    wide, plain = (re.sub('[\\s-]+', '', pattern), re.sub('[\\s-]+', '', code))
    stem = wide.rstrip('x')
    if stem != wide and stem[-1:].isdigit():
        return plain.startswith(stem) and len(plain) == len(wide)
    return wide == plain

def _fit_marks(text: Any) -> dict[str, Any]:
    text = str(text or '')
    own = re.search('[\\[(]\\s*(?:part\\s+)?(' + PART_CODE + ')\\s*[\\])]', text, re.I)
    codes: list[str] = []
    for hit in re.finditer('\\bmodel\\s*(?:no\\.?|number|#)?\\s*[:.]?\\s*(?!(?:no|number)\\b)(' + FIT_CODE + ')\\b', text, re.I):
        codes += _codes(hit.group(1))
    for hit in re.finditer('\\b(?:also sold as|also known as|sold also as)\\s+([^.;]+)', text, re.I):
        codes += _codes(hit.group(1))
    works: list[str] = []
    bars: list[str] = []
    for hit in re.finditer('\\b(?<!not )(?<!never )(?:works with|compatible with|fits)\\s*:?\\s+([^.;]+)', text, re.I):
        if not re.search('\\bpart\\s+' + PART_CODE + '\\s+also\\s+$', text[max(0, hit.start() - 40):hit.start()], re.I):
            cut = re.split('(?i)\\b(?:except|excluding|but not)\\b', hit.group(1), maxsplit=1)
            works += _codes(cut[0])
            bars += _codes(cut[1]) if len(cut) > 1 else []
    also = [(hit.group(1).upper(), _codes(hit.group(2))) for hit in re.finditer('\\bpart\\s+(' + PART_CODE + ')\\s+also fits\\s*:?\\s*([^.;]+)', text, re.I)]
    more = re.search('\\b(?:more|details|see|read)\\s+(?:on|at|under|about)?\\s*(?:the\\s+)?part\\s+(' + PART_CODE + ')', text, re.I)
    fam, named = _series_marks(text)
    return {'own': own.group(1).upper() if own else '', 'codes': codes, 'works': works, 'bars': bars, 'also': also, 'more': more.group(1).upper() if more else '', 'fam': fam, 'named': named}

def _series_marks(text: str) -> tuple[list[str], list[str]]:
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
    if not isinstance(observation, dict) or not 0 < len(observation) <= 3:
        return False
    if any((value and re.search(FAIL_KEY, str(key), re.I) for key, value in observation.items())):
        return True
    only = next(iter(observation.values()))
    return len(observation) == 1 and isinstance(only, str) and 0 < len(only) <= 40 and ' ' not in only

def _plain(text: str) -> Any:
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
    found = _plain(text)
    return text.strip() if isinstance(found, bool) or (found is None and text.strip()) else found

def _pair(text: str, mark: str) -> tuple[str, str] | None:
    head, found, rest = text.partition(mark)
    if not found and text.endswith(mark.strip()):
        head, found, rest = (text[:-len(mark.strip())], mark, '')
    name = re.sub(LIST_BULLET, '', head).strip()
    if not found or not re.fullmatch(FIELD_NAME, name) or len(name.split()) > 5:
        return None
    return (name, rest.strip())

def _split_fields(text: str, between: str, mark: str) -> tuple[list[tuple[str, str]], int]:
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
    best: tuple[int, list[tuple[str, str]]] | None = None
    for between in FIELD_MARKS:
        if between not in text:
            continue
        pieces = len([p for p in text.split(between) if p.strip()])
        for mark in PAIR_MARKS:
            fields, named = _split_fields(text, between, mark)
            counted = pieces
            if RECORD_FIELDS <= named < FIELD_SHARE * pieces and between != ', ':
                parts = [p.strip() for p in text.split(between) if p.strip()]
                counted = _led_pieces(parts, [_pair(p, mark) for p in parts], ID_FIELD, RECORD_FIELDS)
            if named < RECORD_FIELDS or named < (PAIR_SHARE if between == ', ' else FIELD_SHARE) * counted:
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
    if len(text) < 5 or '=' not in text or not re.search('; | \\| |\\n', text):
        return text
    parts = [p for p in re.split(';\\s+|;$|\\s\\|\\s|\\n', text.strip()) if p.strip()]
    if len(parts) < 2 or not all((re.fullmatch('[^=:]{1,40}=[^=]{0,200}', p.strip()) for p in parts)):
        return text
    return _attr_block(text) or text

def _pairs_block(rows: list[Any], in_record: bool) -> dict[str, Any] | None:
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
    if not any((isinstance(v, str) and ' ' in v for v in record.values())):
        return record
    return {k: str(v) if isinstance(v, int) and not isinstance(v, bool) and re.search(ID_FIELD, k, re.I) and abs(v) >= 100 else v for k, v in record.items()}

def _keyed_rows(node: dict[str, Any]) -> list[dict[str, Any]] | None:
    rows = list(node.values())
    if len(rows) < 2 or not all((isinstance(r, dict) and len(r) >= RECORD_FIELDS for r in rows)) or not all((re.search('\\d', str(k)) and ' ' not in str(k) for k in node)):
        return None
    if len(set(rows[0]).intersection(*rows[1:])) < RECORD_FIELDS:
        return None
    return [r if any((re.search(ID_FIELD, str(x), re.I) for x in r)) else {'id': str(k), **r} for k, r in node.items()]

def _holds_id(node: dict[str, Any]) -> bool:
    return any((re.search(ID_FIELD, str(k), re.I) for k in node))

def _flat_block(node: dict[str, Any]) -> dict[str, Any]:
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
    found = _restore(value, depth + 1, carded, page)
    if isinstance(value, str) and isinstance(found, dict) and len(found) < NOTE_FIELDS and not _holds_id(found) and not any((_id_like(v) for v in found.values())):
        return value
    return found

def _restore(value: Any, depth: int=0, in_record: bool=False, page: bool=True) -> Any:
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
    if not match:
        return []
    number, unit = match.groups()
    out = [number + unit] if ' ' in low and unit.isalpha() and len(unit) <= GLUE_MAX and unit != 'in' else []
    if floor and len(number) >= 2:
        out.append(number)
    return out

def _fold_twins(node: Any, depth: int=0) -> Any:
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
    try:
        return json.dumps(value, ensure_ascii=False, separators=(',', ':'))
    except (TypeError, ValueError):
        return str(value)

def _clip(value: Any, limit: int, depth: int=0) -> Any:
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
    key = re.sub('([a-z0-9])([A-Z])', '\\1 \\2', str(key))
    return re.sub('[\\s_.\\-]+', ' ', key).strip().lower()

def _snake(key: str) -> str:
    return _words(key).replace(' ', '_')

def _unwrapped(observation: Any) -> Any:
    if not isinstance(observation, dict):
        return observation

    def holds_rows(node: Any) -> bool:
        return isinstance(node, dict) and any((isinstance(v, list) and len(v) >= 2 and all((isinstance(r, dict) for r in v)) for v in node.values()))
    if holds_rows(observation) or any((isinstance(v, (str, int, float)) and (not isinstance(v, bool)) for v in observation.values())):
        return observation
    inner = [v for v in observation.values() if holds_rows(v)]
    return inner[0] if len(inner) == 1 else observation

def _squeezed(text: str) -> str:
    return re.sub('[^a-z0-9]', '', str(text).lower())

def _bits(text: str) -> list[str]:
    return [w for w in (p.strip('.,;:!?()[]{}"\'&') for p in re.split('[\\s,;/|]+', _words(text))) if w]

TWIN_TRIES = 2
FACT_ROOM = 6


def _twin(a: str, b: str) -> bool:
    if a == b or min(len(a), len(b)) < 4 or abs(len(a) - len(b)) > 1 or a[0] != b[0] or (not (a.isalpha() and b.isalpha())):
        return False
    if re.sub('[aeiou]', '', a) != re.sub('[aeiou]', '', b):
        return False
    if len(a) == len(b):
        diff = [i for i in range(len(a)) if a[i] != b[i]]
        return len(diff) == 1 or (len(diff) == 2 and diff[1] == diff[0] + 1 and a[diff[0]] == b[diff[1]] and (a[diff[1]] == b[diff[0]]))
    short, longer = sorted((a, b), key=len)
    return any((longer[:i] + longer[i + 1:] == short for i in range(len(longer))))


def _stem(text: str) -> frozenset[str]:
    return frozenset((w[:-1] if len(w) > 3 and w.endswith('s') else w for w in _bits(text)))

def _roots(text: str) -> set[str]:
    out = set()
    for w in _bits(text):
        w = w[:-2] if re.search('(?:ch|sh|ss|x|z)es$', w) else w[:-1] if len(w) > 3 and w.endswith('s') and (not w.endswith('ss')) else w
        if len(w) >= 3 and w not in ('and', 'for', 'the', 'with'):
            out.add(w)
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

def _fits_kind(value: Any, kind: str) -> bool:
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

def _shape(value: Any, schema: Any, where: str, faults: list[str]) -> Any:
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
        limit = schema['maxLength']
        kept = ' '.join((w for w in value.split() if re.search('[A-Za-z0-9]', w))) or value
        if len(kept) > limit:
            head = kept[:limit]
            cut = head.rfind(' ') if kept[limit:limit + 1] not in ('', ' ') else len(head)
            kept = (head[:cut] if cut > 0 else head).rstrip()
        value = kept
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
    if depth > 5:
        return False
    if isinstance(node, list):
        return any((isinstance(v, dict) and ident in [str(x).strip() for x in v.values() if isinstance(x, str)] for v in node)) or any((_in_rows(v, ident, depth + 1) for v in node))
    if isinstance(node, dict):
        return any((_in_rows(v, ident, depth + 1) for v in node.values()))
    return False

def _llm_within(seconds: float) -> ProxyClient:
    if seconds >= 100:
        return _llm
    limit = max(5, int(seconds / 2) // 5 * 5)
    if limit not in _llm_short:
        _llm_short[limit] = ProxyClient(timeout=limit, max_retries=1, retry_delay=1)
    return _llm_short[limit]

def _holds_words(want: str, value: Any) -> bool:
    want = want.strip().lower()
    if not want or re.search(CHEAP_LIMIT, want, re.I):
        return False
    wanted = set(re.findall('[a-z0-9]+(?:-[a-z0-9]+)*', want))
    shown = set(re.findall('[a-z0-9]+(?:-[a-z0-9]+)*', str(value).lower()))
    return bool(wanted) and wanted <= shown and ' '.join(str(value).lower().split()) != ' '.join(want.split())


def _fact_block(node: Any) -> dict[str, Any] | None:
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

    def wrap(method: Any) -> Any:

        def guarded(self: Any, *args: Any, **kwargs: Any) -> Any:
            try:
                return method(self, *args, **kwargs)
            except Exception as exc:
                return fallback() if callable(fallback) else fallback
        return guarded
    return wrap

def _filler(spec: dict[str, Any]) -> Any:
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
    if isinstance(node, dict):
        return [s for v in node.values() for s in _strings(v)]
    if isinstance(node, list):
        return [s for v in node for s in _strings(v)]
    return [node] if isinstance(node, str) else []

def _says(node: Any, text: str) -> bool:
    if isinstance(node, dict):
        return any((_says(v, text) for v in node.values()))
    if isinstance(node, list):
        return any((_says(v, text) for v in node))
    return node == text

def _note_wrapped(observation: Any) -> bool:
    if not isinstance(observation, dict):
        return False
    if len(observation) != 2:
        return False
    first, second = list(observation.values())
    for lines, other in ((first, second), (second, first)):
        if isinstance(lines, list) and lines and all((isinstance(x, str) for x in lines)) and (not isinstance(other, str)):
            return True
    return False

def _next_values(observation: Any) -> set[str]:
    found: set[str] = set()
    if not isinstance(observation, dict):
        return found
    for node in [observation] + [v for v in observation.values() if isinstance(v, dict)]:
        rows = any((isinstance(v, list) and v and all((isinstance(r, dict) for r in v)) for v in node.values()))
        for key, value in node.items():
            if rows and isinstance(value, str) and re.fullmatch('(?=\\S*[A-Za-z])(?=\\S*\\d)\\S{1,64}', value.strip()):
                found.add(value.strip())
    return found

def _open_cut(args: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in args.items():
        if isinstance(value, str) and '(' in value:
            at = value.rfind('(')
            if ')' not in value[at:] and value[:at].strip():
                value = value[:at].rstrip()
        out[key] = value
    return out

def _wild_codes(args: dict[str, Any]) -> list[str]:
    return [c for v in args.values() if isinstance(v, str) for c in _codes(v) if re.search('\\dx+$', c)]

def _id_restart(ids: list[str]) -> int | None:
    drops = [k for k in range(1, len(ids)) if ids[k] < ids[k - 1]]
    return drops[0] if len(ids) >= 3 and len(drops) == 1 else None

def _mode_free(keep: dict[str, Any], field: str, worded: list[dict[str, Any]], props: dict[str, Any], required: list[str], state: dict[str, Any] | None=None) -> dict[str, Any]:
    dropped = sorted({k for a in worded for k, v in a.items() if k != field and k not in keep and isinstance(v, str) and v.strip()})
    if not dropped:
        return keep
    carried = lambda a: any((isinstance(a.get(d), str) and a[d].strip() for d in dropped))
    out = dict(keep)
    for key, value in keep.items():
        options = (props.get(key) or {}).get('enum')
        mine = [a for a in worded if key in a and _dump(a[key]) == _dump(value)]
        if not isinstance(options, list) or not mine or not all((carried(a) for a in mine)):
            continue
        bare = [a[key] for a in worded if key in a and (not carried(a))]
        reads = [o for o in options if isinstance(o, str) and re.search(QUERY_WORDS, o, re.I)]
        told = ((state or {}).get('brief') or {}).get('search_words') if isinstance((state or {}).get('brief'), dict) else None
        said = (told.get('args') or {}).get(key) if isinstance(told, dict) and isinstance(told.get('args'), dict) else None
        found = [shown for k, shown, _, free, rows in (state or {}).get('mode_log') or [] if k == key and free and rows]
        if bare:
            out[key] = max(bare, key=lambda o: sum((_dump(b) == _dump(o) for b in bare)))
        elif said in options:
            out[key] = said
        elif found:
            out[key] = next((o for o in options if _dump(o) == max(found, key=found.count)), value)
        elif key not in required:
            out.pop(key)
        elif len(reads) == 1:
            out[key] = reads[0]
        elif len(options) == 2 and value in options:
            out[key] = options[1 - options.index(value)]
    return out

def _hyphen_part(word: str, hits: dict[str, int]) -> str:
    parts = [p for p in re.split('-+', word) if len(p) >= 3 and p not in ('and', 'for', 'the', 'with') and hits.get(p) != 0]
    if '-' not in word or not parts or re.search('\\dx+(?:-|$)', word):
        return ''
    return min(parts, key=lambda p: (hits.get(p, LONE_ROWS), -len(p), parts.index(p)))

def _bracket_codes(text: str) -> set[str]:
    return {c for hit in re.findall('[\\[(]\\s*(?:part\\s+)?(' + PART_CODE + ')\\s*[\\])]', text, re.I) for c in _codes(hit)}

def _code_clauses(text: str) -> tuple[list[str], list[str]]:
    own = _bracket_codes(text)
    works: list[str] = []
    bars: list[str] = []
    for clause in re.split('[.;\\n]', text):
        cut = re.split('(?i)\\b(?:except|excluding|but not)\\b', clause, maxsplit=1)
        works += [c for c in _codes(cut[0]) if c not in own]
        bars += [c for c in _codes(cut[1]) if c not in own] if len(cut) > 1 else []
    return (works, bars)

def _tail_code(record: dict[str, Any]) -> str:
    for value in record.values():
        hit = re.search('\\S\\s+[-\u2013]\\s*(' + PART_CODE + ')\\s*$', value) if isinstance(value, str) and '\n' not in value and len(value.split()) >= 3 else None
        if hit:
            return hit.group(1).upper()
    return ''

def _mode_keys(schema: Any, args: dict[str, Any]) -> list[str]:
    props = (schema or {}).get('properties') or {}
    return [k for k in args if isinstance((props.get(k) or {}).get('enum'), list)]

def _mode_bare(args: dict[str, Any], key: str, roles: dict[str, Any] | None=None) -> bool:
    roles = roles or {}
    if roles.get('category'):
        return args.get(roles['category']) in (None, '', [], {}) or (isinstance(args[roles['category']], str) and (not args[roles['category']].strip()))
    return not any((k not in (key, roles.get('words'), roles.get('page')) and v not in (None, '', [], {}) and (not isinstance(v, (int, float))) and (not re.search(QUERY_WORDS, _snake(k), re.I)) for k, v in args.items()))

def _note_mode(state: dict[str, Any], schema: Any, args: dict[str, Any], found: bool) -> None:
    for key in _mode_keys(schema, args):
        state.setdefault('mode_log', []).append((key, _dump(args[key]), args[key], _mode_bare(args, key, _schema_roles(state, schema)), found))

def _mode_swap(log: list[tuple[str, str, Any, bool, bool]], schema: Any, args: dict[str, Any], roles: dict[str, Any] | None=None) -> dict[str, Any]:
    swap: dict[str, Any] = {}
    for key in _mode_keys(schema, args):
        if not _mode_bare(args, key, roles):
            continue
        now = _dump(args[key])
        tries = [found for k, shown, _, bare, found in log if k == key and shown == now and bare]
        better = [(shown, value) for k, shown, value, bare, found in log if k == key and shown != now and bare and found]
        if len(tries) >= 2 and (not any(tries)) and better:
            best = max({shown for shown, _ in better}, key=lambda x: sum((shown == x for shown, _ in better)))
            swap[key] = next((value for shown, value in better if shown == best))
    return swap

ASIDE = 'A shopper\'s request was read into a list of products the shopper wants. A request can also name a product only to describe another listing whose page a value is read from; that product is not bought. A request can also name a property of a wanted product and say what that property must be; that is a requirement of the wanted product and never a product of its own. Using the request\'s wording, name the PRODUCTS IN DOUBT (listed below) that the request names only in either of these ways. Return ONE JSON object and nothing else: {"not_bought": [those copied exactly; empty when the shopper wants all of them bought]}'

def _voiced(value: Any, text: Any) -> bool:
    wanted = _roots(str(value).lower())
    return bool(wanted) and (wanted <= _roots(str(text)) or wanted <= _roots(str(text).lower()))

def _barred(value: Any) -> list[str]:
    found = re.match('\\s*not\\s+(.+)$', str(value), re.I | re.S)
    if not found:
        return []
    options = [o.strip() for o in re.split('\\s*(?:,|;|/|\\bor\\b|\\bnor\\b)\\s*', found.group(1)) if o.strip()]
    return options if options and all((len(o.split()) <= 4 for o in options)) else []

def _cut_out(text: str, value: Any, width: int=120) -> str:
    low = text.lower()
    spots = [low.find(w) for w in sorted(_roots(str(value).lower()), key=len, reverse=True)]
    at = next((s for s in spots if s >= 0), 0)
    start = max(0, at - width // 2)
    piece = ' '.join(text[start:start + width].split())
    return ('...' if start else '') + piece + ('...' if start + width < len(text) else '')

ORDER_ASK = 'Is this basket fine with you?'
ORDER_SAY_BY = 290.0
KEY_FRESH_SECONDS, KEY_PING_SECONDS, KEY_PING_TOKENS, KEY_PING = 2.0, 5.0, 8, 'ping'
KIT_STEPS, MANY_MESSAGES = 60, 4
KIT_HEAVY_MANY, SPEND_SOFT_MANY, SPEND_OVER, SPEND_AGAIN = 0.03, 0.045, 0.014, 0.01
UNITS_KEY = '\\b(?:qty|quantity|count|units?)\\b'

def _figure(value: float) -> str:
    whole = round(value)
    return str(int(whole)) if abs(value - whole) < 0.005 else f'{value:.2f}'

def _figure_in(text: str, shown: str) -> bool:
    flat = re.sub('(?<=\\d),(?=\\d{3}(?!\\d))', '', str(text))
    forms = [shown] + ([shown + '.00', shown + '.0'] if '.' not in shown else [])
    return any((re.search('(?<![\\w.\\-])' + re.escape(form) + '(?!\\w|[.,]\\d)', flat) for form in forms))

def _basket_rows(node: Any) -> list[dict[str, Any]]:
    if _note_wrapped(node):
        node = next((v for v in node.values() if not (isinstance(v, list) and v and all((isinstance(x, str) for x in v)))), None)
    if isinstance(node, list):
        return [r for r in node if isinstance(r, dict)]
    if not isinstance(node, dict):
        return []
    return [r for v in node.values() if isinstance(v, list) for r in v if isinstance(r, dict)]

def _basket_sum(node: Any, ids: list[str]) -> float | None:
    if _note_wrapped(node):
        node = next((v for v in node.values() if isinstance(v, dict)), None)
    if not isinstance(node, dict) or not ids:
        return None
    rows = [v for v in node.values() if isinstance(v, list) and v and all((isinstance(r, dict) for r in v))]
    numbers = [v for k, v in node.items() if isinstance(v, (int, float)) and (not isinstance(v, bool)) and (not re.search(UNITS_KEY, _words(k)))]
    if len(rows) != 1 or len(numbers) != 1 or numbers[0] <= 0:
        return None
    named = {x.strip() for r in rows[0] for x in r.values() if isinstance(x, str)}
    if len(rows[0]) != len(ids) or not all((i in named for i in ids)):
        return None
    return float(numbers[0])

def _spend_room(agent: Any) -> tuple[float, float]:
    try:
        if agent.msg_limit >= MANY_MESSAGES:
            return (KIT_HEAVY_MANY if agent.max_steps >= KIT_STEPS or agent.bound else SPEND_SOFT_MANY, SPEND_HARD)
    except Exception:
        pass
    return (SPEND_SOFT, SPEND_HARD)

def _order_owes(agent: Any) -> bool:
    try:
        if not agent.roles.get('ask') or agent.msg_used >= agent.msg_limit or agent.no_credit:
            return False
        if not any((p['when'] == 'order' and p['messages'] > 0 for p in agent.process)):
            return False
        mark = _dump(sorted(agent.cart_lines.items()))
        return agent.__dict__.get('o1_told_mark') != mark and ('order', mark + f'#{agent.version}') not in agent.gate_ok
    except Exception:
        return False

def _steps_owed(agent: Any) -> int:
    return 2 if _order_owes(agent) else 1

def _key_spent(status: Any, text: Any) -> bool:
    low = str(text or '').lower()
    return status == 401 or (status in (402, 403) and any((words in low for words in KM_KEY_SPENT)))

def _key_alive(agent: Any) -> bool:
    try:
        if agent.no_credit:
            return False
        state = agent.__dict__
        if time.monotonic() - state.get('o4_paid_at', 0.0) <= KEY_FRESH_SECONDS:
            return True
        if agent.clock() > LATE_STOP or agent.model_room() <= 2 * KEY_PING_SECONDS:
            return True
        client = _llm_within(2 * KEY_PING_SECONDS)
        result = client.post_verbose('/inference/chat/completions', {'model': LIGHT, 'messages': [{'role': 'user', 'content': KEY_PING}], 'max_tokens': KEY_PING_TOKENS, 'temperature': 0})
        data, error = (result.data, result.error or {})
        if isinstance(data, dict) and data.get('choices'):
            cost = (data.get('usage') or {}).get('cost')
            if isinstance(cost, (int, float)) and (not isinstance(cost, bool)) and cost > 0:
                agent.cost += float(cost)
            state['o4_paid_at'] = time.monotonic()
            return True
        status, text = (error.get('status'), str(error.get('body') or ''))
        if isinstance(data, dict) and isinstance(data.get('error'), dict):
            status, text = (_count(data['error'].get('code')), str(data['error'].get('message') or ''))
        if _key_spent(status, text):
            agent.no_credit = True
            return False
        return True
    except Exception:
        return not getattr(agent, 'no_credit', False)

FIT_TOKEN = '\\b(?:' + FIT_CODE + '|' + PART_CODE + '|[A-Z]{1,5}\\d{1,3})\\b'
FIT_SERIES = '\\b[A-Z]{1,5}\\d{1,3}\\b'
FIT_BARS = '(?i)\\b(?:except|excluding|not|never)\\b'
FIT_SUPPORT = 3
FIT_FEW_ROWS = 20
FIT_OPENING = 1200
FIT_PIECES = 8
FIT_PIECE_WORDS = 30
FIT_CLOSING = '(?:[\\[(]\\s*(?:[A-Za-z]+\\s+)?|\\s[-\u2013]\\s*)(' + PART_CODE + ')\\s*[\\])]?\\s*$'
FIT_TAIL = 28

def _fit_flat(code: str) -> str:
    return re.sub('[\\s-]+', '', code).lower()

def _fit_shape(code: str) -> tuple[str, int]:
    flat = _fit_flat(code)
    stem = re.match('[a-z]*', flat).group(0)
    return (stem, len(flat) - len(stem))

def _clip_end(value: Any, limit: int, depth: int=0) -> Any:
    if depth > 7:
        return '...'
    if isinstance(value, str):
        if len(value) <= limit:
            return value
        if '\n' not in value and limit > 2 * FIT_TAIL and re.search(FIT_CLOSING, value[-2 * FIT_TAIL:]):
            return value[:limit - FIT_TAIL] + '...' + value[-FIT_TAIL:]
        return value[:limit] + '...'
    if isinstance(value, dict):
        return {k: _clip_end(v, limit, depth + 1) for k, v in value.items()}
    if isinstance(value, list):
        return [_clip_end(v, limit, depth + 1) for v in value]
    return value

def _fit_seen(shop: Any, record: dict[str, Any], marks: dict[str, Any]) -> dict[str, Any]:
    try:
        known = shop.fit_index()['marks'].get(record.get(shop.id_key)) if shop.id_key else None
        return known if known and 'told' in known else marks
    except Exception:
        return marks

def _ref_page(got: Any, need: str) -> str:
    try:
        raw = (got or {}).get('chains')
        chains = [c for c in (raw if isinstance(raw, list) else [raw]) if isinstance(c, dict)]
        said = lambda c: str(c.get('need') or '').strip()
        mine = [c for c in chains if said(c) == need or (said(c).endswith('...') and len(said(c)) > 20 and need.startswith(said(c)[:-3]))] or (chains if len(chains) == 1 else [])
        links = [l for l in (mine[0].get('links') if mine and isinstance(mine[0].get('links'), list) else []) if isinstance(l, dict)]
        return str(links[-1].get('id') or '').strip() if links else ''
    except Exception:
        return ''

def _own_code(record: dict[str, Any], title: Any, skip: tuple[Any, ...]) -> str:
    for value in ([record.get(title)] if title else []) + [v for k, v in record.items() if k != title and k not in skip]:
        if not isinstance(value, str) or '\n' in value or len(value.split()) < 2 or len(value) > 2 * TITLE_CHARS:
            continue
        hit = re.search(FIT_CLOSING, value)
        if hit:
            return hit.group(1).upper()
    return ''

def _fit_skeleton(text: str) -> str:
    return ' '.join(re.findall('[a-z#]+', re.sub('#(?:\\W+#)+', '#', re.sub(FIT_TOKEN, '#', text)).lower()))

def _fit_opening(value: str) -> list[tuple[str, str, str]]:
    out: list[tuple[str, str, str]] = []
    pieces = [s for s in re.split('(?<=[.;])\\s+|\\n+', value[:FIT_OPENING]) if s.strip()][:FIT_PIECES]
    n = 0
    while n < len(pieces):
        piece = pieces[n]
        if re.search(FIT_TOKEN, piece) and len(piece.split()) <= FIT_PIECE_WORDS:
            skeleton = _fit_skeleton(piece)
            stem = _fit_skeleton(re.split(FIT_BARS, piece, maxsplit=1)[0])
            out.append((piece, skeleton, stem if '#' in stem else skeleton))
        elif len(piece.split()) <= 3 and n + 1 < len(pieces) and re.search(FIT_TOKEN, pieces[n + 1][:24]):
            pieces[n + 1] = piece + ' ' + pieces[n + 1]
        else:
            break
        n += 1
    return out

def _fit_known(records: dict[str, dict[str, Any]], skip: tuple[Any, ...], title: Any, owns: dict[str, str]) -> dict[str, int]:
    names: dict[str, set[str]] = {}
    fills: dict[str, set[tuple[str, ...]]] = {}
    for ident, record in records.items():
        name = str(record.get(title) or '')[:60] if title else ''
        for key, value in record.items():
            if not isinstance(value, str) or key in skip or len(value.split()) < 2:
                continue
            for piece, skeleton, stem in _fit_opening(value):
                fill = tuple(sorted({_fit_flat(t) for t in re.findall(FIT_TOKEN, piece)} - {_fit_flat(owns.get(ident) or '')}))
                for form in {skeleton, stem}:
                    if name:
                        names.setdefault(form, set()).add(name)
                    if fill:
                        fills.setdefault(form, set()).add(fill)
    return {form: max(len(names.get(form, ())), len(fills.get(form, ()))) for form in set(names) | set(fills)}

def _fit_read(record: dict[str, Any], known: dict[str, int], least: int, skip: tuple[Any, ...], own: str, base: Any, others: Any=None) -> dict[str, Any]:
    head: list[str] = []
    bars: list[str] = []
    also: list[tuple[str, list[str]]] = []
    series: list[str] = []
    told: list[tuple[list[str], list[str]]] = []
    more = ''
    sure = False
    mine = _fit_flat(own)
    for key, value in record.items():
        if not isinstance(value, str) or key in skip or len(value.split()) < 2:
            continue
        for piece, skeleton, stem in _fit_opening(value):
            learned = max(known.get(skeleton, 0), known.get(stem, 0)) >= least
            if not learned and (not (others and others([c for c in _codes(piece) if _fit_flat(c) != mine]))):
                old = base(piece)
                if old['codes'] or old['works'] or old['bars'] or old['also'] or old['more']:
                    continue
                break
            hit = re.search('\\bpart\\s+(' + PART_CODE + ')\\s+also\\b[^:]*:?\\s*(.*)', piece, re.I)
            if hit and _fit_flat(hit.group(1)) != mine:
                also.append((hit.group(1).upper(), _codes(hit.group(2))))
                continue
            hit = re.search('\\b(' + FIT_CODE + ')\\b\\s+also\\b.*?((?:' + FIT_SERIES + '\\W*)+)$', piece)
            if hit:
                told.append((_codes(hit.group(1)), re.findall(FIT_SERIES, hit.group(2))))
                continue
            hit = re.search('\\bpart\\s+(' + PART_CODE + ')', piece, re.I)
            if hit and _fit_flat(hit.group(1)) != mine:
                more = more or hit.group(1).upper()
                piece = piece[:hit.start()]
            cut = re.split(FIT_BARS, piece, maxsplit=1)
            said = [c for c in _codes(cut[0]) if _fit_flat(c) != mine]
            out = [c for c in _codes(cut[1]) if _fit_flat(c) != mine] if len(cut) > 1 else []
            wild = [c for c in said if c.endswith('x')]
            out += [c for c in said if not c.endswith('x') and any((_code_hit(p, c) for p in wild))]
            head += [c for c in said if c not in out]
            bars += out
            sure = sure or (learned and bool(said or out))
            if not said and not out:
                series += re.findall(FIT_SERIES, re.sub('\\b[A-Za-z]{1,5}\\d{1,3}-\\d{2,7}\\b', ' ', piece))
    return {'head': head, 'bars': bars, 'also': also, 'more': more, 'series': series, 'told': told, 'sure': sure}

def _fit_learned(shop: Any, marks: dict[str, dict[str, Any]], notes: dict[str, set[str]]) -> tuple[dict[str, dict[str, Any]], dict[str, set[str]]]:
    try:
        title = shop.title_key()
        skip = (shop.id_key, shop.category_key())
        records = {i: shop.full.get(i) or shop.rows.get(i) or {} for i in marks}
        if title and 5 * sum((1 for r in records.values() if isinstance(r.get(title), str) and re.search('[.;](?:\\s|$)', r[title]))) > len(records):
            title = None
        owns = {i: _own_code(record, title, skip) for i, record in records.items()}
        skip = skip + ((title,) if title else ())
        who = {i: str(record.get(title) or '')[:60] if title else i for i, record in records.items()}
        known = _fit_known(records, skip, title, owns)
        least = FIT_SUPPORT if len(records) >= FIT_FEW_ROWS else FIT_SUPPORT - 1
        mine = {i: owns[i] or marks[i].get('tail') or marks[i].get('own') or '' for i in records}
        reads = {i: _fit_read(record, known, least, skip, mine[i], _fit_marks) for i, record in records.items()}
        named: dict[str, set[str]] = {}
        for ident, read in reads.items():
            for code in set(read['head']) | set(marks[ident]['codes']) | set(marks[ident]['works']):
                named.setdefault(code, set()).add(who[ident])
        wide = [c for c in named if c.endswith('x')]
        joined: dict[str, dict[str, Any]] = {}
        added: dict[str, set[str]] = {k: set(v) for k, v in notes.items()}
        for ident, record in records.items():
            old = marks[ident]
            others = lambda codes, me=who[ident]: any((named.get(c, set()) - {me} or any((_code_hit(w, c) and named[w] - {me} for w in wide)) for c in codes if not c.endswith('x')))
            read = _fit_read(record, known, least, skip, mine[ident], _fit_marks, others) if named else reads[ident]
            tag = re.fullmatch('([A-Z]{1,5}\\d{1,3})-\\d{2,7}', owns[ident])
            mark = dict(old)
            mark['codes'] = list(dict.fromkeys(list(old['codes']) + [c for c in read['head'] if not c.endswith('x')]))
            mark['works'] = list(dict.fromkeys(list(old['works']) + read['head']))
            mark['bars'] = list(dict.fromkeys(list(old['bars']) + read['bars']))
            mark['also'] = list(old['also']) + [pair for pair in read['also'] if pair not in old['also']]
            mark['more'] = old['more'] or read['more']
            mark['own'] = owns[ident] or old['own']
            mark['fam'] = [tag.group(1)] if tag else []
            mark['named'] = sorted(set(old['named']) | set(read['series']))
            mark['told'] = read['told']
            mark['sure'] = bool(old['works']) or read['sure']
            joined[ident] = mark
            for part, codes in read['also']:
                added.setdefault(part, set()).update(codes)
        return (joined, added)
    except Exception:
        return (marks, notes)

def _arg_roles(state: dict[str, Any], tool: str) -> dict[str, Any]:
    schema = (state.get('schemas') or {}).get(tool) or {}
    props = schema.get('properties') if isinstance(schema.get('properties'), dict) else {}
    texts = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and 'enum' not in v]
    modes = [k for k, v in props.items() if isinstance(v, dict) and isinstance(v.get('enum'), list) and len(v['enum']) >= 2]
    brief = state.get('brief') if isinstance(state.get('brief'), dict) else {}
    told = brief.get('search_words') if isinstance(brief.get('search_words'), dict) else {}
    browse = brief.get('lister') if isinstance(brief.get('lister'), dict) else {}
    told = told if told.get('tool') in (None, tool) else {}
    browse = browse if browse.get('tool') in (None, tool) else {}
    learned = (state.get('role_learned') or {}).get(tool) or {}
    shape = (state.get('shapes') or {}).get(tool) or {}
    page = shape.get('next_arg') if shape.get('next_arg') in props else (state.get('page_args') or {}).get(tool)
    named = [k for k in texts if k != page and re.search(QUERY_WORDS, _snake(k), re.I)]
    said = told.get('field') if told.get('field') in texts and told.get('field') != page else None
    words = named[0] if len(named) == 1 else said or (named[0] if named else None)
    shelves = [k for k in texts if k not in (page, words) and re.search(SHELF_ARG, _snake(k), re.I)]
    listed = browse.get('category_field') if browse.get('category_field') in texts and browse.get('category_field') not in (page, words) else None
    category = shelves[0] if len(shelves) == 1 else listed or learned.get('category')
    numbers = [k for k, v in props.items() if isinstance(v, dict) and {'integer', 'number'} & set(_kinds(v)) and k != page and (not re.search(CAP_NOT, k, re.I)) and (not re.search(CAP_LOW, _snake(k), re.I))]
    capped = [k for k in numbers if re.search(CAP_ARG, _snake(k), re.I) or re.search(CAP_PRICED, _snake(k), re.I)]
    cap = capped[0] if len(capped) == 1 else browse.get('cap_field') if browse.get('cap_field') in numbers else None
    own = tool in ((state.get('roles') or {}).get('search'), brief.get('lister', {}).get('tool') if isinstance(brief.get('lister'), dict) else None)
    guess = numbers[0] if len(numbers) == 1 and own else None

    def fixed(args: Any) -> dict[str, Any]:
        return {k: v for k, v in (args if isinstance(args, dict) else {}).items() if k in modes and v in props[k]['enum']}
    return {'words': words, 'category': category, 'cap': cap, 'cap_guess': guess, 'page': page, 'modes': modes, 'word_mode': fixed(told.get('args')), 'list_mode': fixed(browse.get('args'))}

def _schema_roles(state: dict[str, Any], schema: Any) -> dict[str, Any]:
    try:
        tool = next((t for t, s in (state.get('schemas') or {}).items() if s is schema), '')
        return _arg_roles(state, tool) if tool else {}
    except Exception:
        return {}

def _cap_plan(agent: Any) -> tuple[str, dict[str, Any], str, str] | None:
    state = agent.__dict__
    for tool, schema in agent.schemas.items():
        props = (schema or {}).get('properties') or {}
        roles = _arg_roles(state, tool)
        shelf, field = (roles['category'], roles['words'])
        caps = agent.cap_keys(tool) or [k for k in (roles['cap'], roles['cap_guess']) if k][:1]
        if not shelf or len(caps) != 1 or caps[0] == roles['page']:
            continue

        def worded(a: dict[str, Any]) -> bool:
            if field:
                return isinstance(a.get(field), str) and bool(a[field].strip())
            return any((isinstance(v, str) and v.strip() and re.search(QUERY_WORDS, _snake(k), re.I) for k, v in a.items() if k != shelf))
        learned = [(dict(mode), held) for (key, mode), held in agent.cap_modes(tool).items() if key == caps[0]]
        single = len(roles['modes']) == 1 and roles['modes'][0] in ((schema or {}).get('required') or [])
        base: dict[str, Any] = {}
        for key in roles['modes']:
            options = props[key]['enum']
            pick = next((mode[key] for mode, held in learned if held and key in mode), None)
            if pick is None:
                pick = next((a[key] for a in reversed(agent.searched) if key in a and str(a.get(shelf) or '').strip() and (not worded(a))), None)
            if pick is None:
                pick = roles['list_mode'].get(key)
            if pick is None:
                named = [o for o in options if isinstance(o, str) and re.search(LIST_MODE, o, re.I)]
                used = {_dump(a[key]) for a in agent.searched if key in a and worded(a)}
                unworded = [o for o in options if _dump(o) not in used]
                pick = named[0] if len(named) == 1 else unworded[0] if single and used and len(unworded) == 1 else None
            spoiled = {_dump(mode[key]) for mode, held in learned if not held and key in mode} if single else set()
            if spoiled and (pick is None or _dump(pick) in spoiled):
                rest = [o for o in options if _dump(o) not in spoiled]
                pick = rest[0] if len(rest) == 1 else None
            if pick is None:
                return None
            base[key] = pick
        return (tool, base, shelf, caps[0])
    return None

WIN_PROBES = 2
WIN_ROOM = 20
WIN_MAX = 5
WIN_RARE = 30
WIN_LEAST = 2

def _win(state: dict[str, Any]) -> dict[str, Any]:
    return state.setdefault('win', {'lo': 1, 'hi': None, 'proof': None, 'probes': 0, 'same': 0, 'raw': {}, 'sent': {}})

def _win_k(state: dict[str, Any]) -> int | None:
    hi = (state.get('win') or {}).get('hi')
    return hi if isinstance(hi, int) and hi >= 1 else None

def _win_typed(text: str) -> tuple[str, ...]:
    return tuple(re.findall('[a-z0-9]+', str(text).lower()))

def _win_plain(text: str, typed: tuple[str, ...]) -> bool:
    return len(set(typed)) == len(typed) == len(str(text).split())

def _win_learn(state: dict[str, Any], rest: str, typed: tuple[str, ...], count: int, text: str, version: Any, ids: list[str], call: dict[str, Any]) -> None:
    win = _win(state)
    log = win['raw'].setdefault(rest, [])
    top = max([entry[1] for entry in log] + [count])
    plain = _win_plain(text, typed)
    for other, hits, query, at, rows, _ in log:
        if at != version or other == typed:
            continue
        if plain and _win_plain(query, other) and set(other) == set(typed):
            split = [k for k in range(1, len(typed)) if set(other[:k]) != set(typed[:k])]
            if hits != count and split:
                if win['hi'] is None or max(split) < win['hi']:
                    win['hi'] = max(split)
                    win['proof'] = ((query, hits), (text, count))
            elif hits == count and 0 < count < top and rows and set(rows) == set(ids) and len(split) == len(typed) - 1:
                win['lo'] = max(win['lo'], len(typed))
        elif hits != count:
            same = 0
            while same < min(len(other), len(typed)) and other[same] == typed[same]:
                same += 1
            win['lo'] = max(win['lo'], same + 1)
    log.append((typed, count, text, version, tuple(ids), dict(call)))
    if win['hi'] is not None:
        win['lo'] = min(win['lo'], win['hi'])

def _win_revote(state: dict[str, Any]) -> None:
    k = _win_k(state)
    votes = {'any': 0, 'all': 0}
    pair = None
    proof = None
    fronts = plains = 0
    logs: dict[str, list[tuple[frozenset[str], int, str]]] = {}
    singles = state.get('word_hits')
    for rest, raw in _win(state)['raw'].items():
        log = logs.setdefault(rest, [])
        pages: list[tuple[str, ...]] = []
        seqs: list[tuple[str, ...]] = []
        for typed, count, text, _, ids, _ in raw:
            cut = bool(k) and len(typed) > k
            seq = tuple(dict.fromkeys(typed[:k])) if cut else tuple(dict.fromkeys((w for w in (w.strip('.,;:!?()[]"\'') for w in text.lower().split()) if w)))
            words = frozenset(seq)
            shown = ' '.join(typed[:k]) if cut else text
            for (other, hits, query), rows, order in zip(log, pages, seqs):
                lead = other != words and (other < words or words < other) and _win_lead(order, seq)
                if lead and hits != count:
                    wider = (len(words) > len(other)) == (count > hits)
                    votes['any' if wider else 'all'] += 1
                    if wider:
                        pair = ((query, hits), (shown, count)) if len(other) < len(words) else ((shown, count), (query, hits))
                elif lead:
                    extra = _id_extra(rows, ids) if len(other) < len(words) else _id_extra(ids, rows)
                    if extra:
                        votes['any'] += 1
                        proof = (query, shown, extra) if len(other) < len(words) else (shown, query, extra)
                if other != words and (other < words or words < other):
                    (few, short), (many, long_) = ((hits, rows), (count, ids)) if len(other) < len(words) else ((count, ids), (hits, rows))
                    if (many > few or (many == few and _id_extra(short, long_))) and len(long_) >= TIER_ROWS:
                        if any((i < max(long_) and i not in long_ for i in short)):
                            fronts += 1
                        elif all((a < b for a, b in zip(long_, long_[1:]))):
                            plains += 1
            log.append((words, count, shown))
            pages.append(ids)
            seqs.append(seq)
            if len(words) == 1 and isinstance(singles, dict):
                singles[next(iter(words))] = count
    state['word_log'], state['word_votes'], state['word_pair'], state['id_pair'], state['tier_fronts'], state['tier_plains'] = (logs, votes, pair, proof, fronts, plains)

def _win_said(state: dict[str, Any]) -> str:
    k = _win_k(state)
    win = state.get('win') or {}
    if not k or not win.get('proof'):
        return ''
    (first, few), (second, many) = win['proof']
    reach = 'only the' if win.get('lo', 0) >= k else 'no more than the'
    return f"reads {reach} first {k} word{'s' if k > 1 else ''} of a search ('{first}' matched {few} listings, the same words rearranged, '{second}', matched {many})"

def _win_line(state: dict[str, Any]) -> str:
    try:
        said = _win_said(state)
        k = _win_k(state)
        if not said or not k:
            return ''
        return (f"\n[search] This store {said}. Put the {'word that matters' if k == 1 else f'{k} words that matter'} most first, a required "
                "value's own word before the product noun, and omit the others: later words change nothing.")
    except Exception:
        return ''

def _win_lead(a: tuple[str, ...], b: tuple[str, ...]) -> bool:
    short, long_ = (a, b) if len(a) <= len(b) else (b, a)
    return bool(short) and (long_[:len(short)] == short or (len(short) <= WIN_LEAST and set(short) <= set(long_[:WIN_LEAST])))

def _listed(values: list[str]) -> bool:
    split = [[t.strip() for t in v.split(',') if t.strip()] for v in values]
    tokens = [t for parts in split for t in parts]
    if not tokens or sum((len(parts) >= 2 for parts in split)) * 2 < len(values):
        return False
    return sum((len(t) for t in tokens)) / len(tokens) <= LIST_TOKEN_CHARS and len(set(tokens)) < len(tokens)

def _win_text(agent: Any, text: str) -> str:
    try:
        k = _win_k(agent.__dict__)
        parts = [p for p in text.split() if _win_typed(p)]
        tokens = [_win_typed(p) for p in parts]
        if not k or sum((len(t) for t in tokens)) <= k:
            return text
        told: set[str] = set()
        stated: set[str] = set()
        nouns: set[str] = set()
        heads: set[str] = set()
        for item in agent.items:
            names = _win_typed(item.name)
            nouns |= set(names) | set(_win_typed(item.shelf))
            heads |= set(names[-1:])
            for must in item.musts:
                if ':' in must:
                    (told if must in item.told else stated).update(_win_typed(must.split(':', 1)[1]))
        group = [0 if set(t) & told else 1 if set(t) & stated else 3 if set(t) <= nouns else 2 for t in tokens]
        size = {p: len(t) for p, t in zip(parts, tokens)}
        hits = agent.__dict__.get('word_hits') or {}
        figure = [2 if re.search('\\d', p) else 1 if i > 0 and g != 3 and re.search('\\d', parts[i - 1]) else 0 for i, (p, g) in enumerate(zip(parts, group))]

        def rare(t: tuple[str, ...]) -> float:
            known = [hits[w] for w in t if isinstance(hits.get(w), int) and not isinstance(hits.get(w), bool)]
            return 1.0 if not known else 0.0 if min(known) <= WIN_RARE else 2.0 + min(known) / 1000000.0
        values = [parts[i] for i in sorted(range(len(parts)), key=lambda i: (figure[i], group[i], rare(tokens[i]), i)) if group[i] in (0, 1, 2)]
        named = [(p, t) for p, t, g in zip(parts, tokens, group) if g == 3]
        head = next((p for p, t in reversed(named) if set(t) & heads), named[-1][0] if named else None)
        pool = values if values else [p for p, _ in named if p != head]
        room = k - (size[head] if head and k >= 2 else 0)
        out: list[str] = []
        for part in pool:
            if size[part] > room:
                break
            out.append(part)
            room -= size[part]
        if values and not out:
            out = values[:1]
        elif head and k >= 2 or not values:
            out += [head] if head else []
        if not out or set(_win_typed(' '.join(out))[:k]) == set(_win_typed(text)[:k]):
            return text
        return ' '.join(out)
    except Exception:
        return text

def _win_tries(agent: Any, tries: list[str]) -> list[str]:
    return list(dict.fromkeys((_win_text(agent, t) for t in tries)))

TIER_ROWS = 4

def _tiers_on(state: dict[str, Any]) -> bool:
    return bool(state.get('tier_seen')) and state['word_votes']['any'] > state['word_votes']['all'] and state['order_votes']['id'] > state['order_votes']['other']

def _tier_end(agent: Any, observation: Any) -> bool:
    try:
        if not _tiers_on(agent.__dict__):
            return False
        ids = [i for i, _ in agent.records_in(observation)]
        return len(ids) >= TIER_ROWS and _id_restart(ids) is not None
    except Exception:
        return False

def _id_extra(short: tuple[str, ...], long_: tuple[str, ...]) -> str | None:
    rising = lambda ids: all((a < b for a, b in zip(ids, ids[1:])))
    if len(short) < TIER_ROWS or len(long_) < TIER_ROWS or not rising(short) or not rising(long_):
        return None
    return next((i for i in long_ if i <= short[-1] and i not in short), None)

def _lone_line(agent: Any) -> str:
    try:
        proof = agent.__dict__.get('id_pair')
        if agent.word_pair or not proof or not agent.lone_store():
            return ''
        short, long_, row = proof
        return (f"\n[search] This store's search takes ANY word of a query and lists the matches by listing id, not by relevance (the first page of '{long_}' holds {row}, "
                f"which the first page of '{short}' passed over, so a row needs only some of the words): every added word widens the result and buries what you want. Search one "
                "required value's most distinctive word alone, as listings write it (not the product noun); Cairn reads the further pages of a short one-word search itself.")
    except Exception:
        return ''

CHAIN_ROUNDS = 6
CHAIN_HOLDS = 3
SENT_CHECKS = 4
NOTE_CHARS = 600
NOTE_MIN = 25
RELATIONS = ('same', 'other', 'partner', 'bound')

def _relation(value: Any) -> str:
    text = str(value or '').strip().lower()
    return text if text in RELATIONS else ''

def _chain_state(state: dict[str, Any], need: str) -> tuple[str, str, str]:
    value = str((state.get('ref_values') or {}).get(need) or '').strip()
    relation = str((state.get('ref_relation') or {}).get(need) or '')
    page = str((state.get('ref_shown') or {}).get(need) or '').strip()
    return (relation, value, page)

def _chain_paired(state: dict[str, Any], need: str) -> bool:
    relation, value, page = _chain_state(state, need)
    return relation == 'partner' and bool(page) and bool(value) and page.lower() != value.lower()

def _chain_wanted(state: dict[str, Any], need: str) -> str:
    relation, value, _ = _chain_state(state, need)
    if not value or value.startswith('as stated on'):
        return ''
    return value if relation == 'same' or _chain_paired(state, need) else ''

def _chain_tail(state: dict[str, Any], need: str) -> str:
    relation, value, page = _chain_state(state, need)
    prop = need.partition(':')[0].strip()
    if not value or value.startswith('as stated on'):
        return ''
    if relation == 'other':
        return f'; this requirement excludes {value}: the listing\'s ' + prop + f' must be something other than {value}'
    if _chain_paired(state, need):
        return f'; {value} is the partner the store names for {page}, the value on that page: the pairing is done already, so {value} itself is the {prop} to look for on the listing'
    if relation == 'partner':
        return f'; the requirement wants the value the store pairs with {value}, not {value} itself'
    if relation == 'bound':
        return '; the limit or distance this requirement states is measured from that value'
    return ''

def _chain_head(state: dict[str, Any], need: str) -> str:
    try:
        _, value, page = _chain_state(state, need)
        if _chain_paired(state, need):
            return f' (wanted value: {value}, the partner the store names for {page}, which is what the page it points at gives; the pairing is done already, so do not pair {value} again)'
        return f' (the page it points at gives: {value})'
    except Exception:
        return f" (the page it points at gives: {(state.get('ref_values') or {}).get(need)})"

def _chain_rest(state: dict[str, Any], need: str) -> str:
    try:
        return '' if _chain_paired(state, need) else _chain_tail(state, need)
    except Exception:
        return ''

def _chain_note(state: dict[str, Any], need: str) -> str:
    return _chain_head(state, need) + _chain_rest(state, need)

def _chain_line(state: dict[str, Any], need: str) -> str:
    try:
        return f'{need} -> ' + _chain_state(state, need)[1] + _chain_tail(state, need)
    except Exception:
        return f"{need} -> {(state.get('ref_values') or {}).get(need)}"

def _chain_twin(state: dict[str, Any]) -> Any:
    twin = state.get('chain_twin_obj')
    if twin is None:
        twin = Cairn.__new__(Cairn)
        object.__setattr__(twin, '__dict__', state)
        state['chain_twin_obj'] = twin
    return twin

def _note_clip(record: Any, rows: Any, skip: tuple[Any, ...]) -> str:
    plain = _dump(_clip(record, 300))[:1400]
    if not isinstance(record, dict):
        return plain
    try:
        known = set(rows or ()) | set(skip)
        notes = [k for k, v in record.items() if isinstance(v, str) and len(v) >= NOTE_MIN and len(v.split()) >= 4 and k not in known][:2]
        if not notes:
            return plain
        kept = {k: _clip(record[k], NOTE_CHARS) for k in notes}
        room = 1400 + sum((len(kept[k]) - min(len(record[k]), 300) for k in notes))
        return _dump({**kept, **{k: _clip(v, 300) for k, v in record.items() if k not in kept}})[:room]
    except Exception:
        return plain

def _led_pieces(parts: list[str], pairs: list[Any], id_field: str, size: int) -> int:
    try:
        head = pairs[:size]
        if len(parts) <= size or not all(head) or len({name for name, _ in head}) < size:
            return len(parts)
        if not any((re.search(id_field, name, re.I) and len(value.split()) == 1 and 3 <= len(value) <= 64 for name, value in head)):
            return len(parts)
        return max((n for n, pair in enumerate(pairs) if pair)) + 1
    except Exception:
        return len(parts)

def _word_bits(text: Any) -> list[str]:
    return [w[:-1] if len(w) > 3 and w.endswith('s') else w for w in re.findall('[a-z0-9]+(?:\\.[0-9]+)?', str(text).lower())]

def _said_together(text: Any, value: Any, prop: Any='') -> bool:
    said = _word_bits(text)
    whole = _word_bits(value)
    noun = set(_word_bits(_words(str(prop))))
    core = [w for w in whole if w not in noun]
    if not said or not whole:
        return False
    line = ' ' + ' '.join(said) + ' '
    for want in [whole] + ([core] if core and core != whole else []):
        if ' ' + ' '.join(want) + ' ' in line:
            return True
        flat = ''.join(want)
        if any((''.join(said[i:i + k]) == flat for k in (1, 2, 3) for i in range(len(said)))):
            return True
    return False

class Item:

    def __init__(self, name: str, shelf: str, qty: int, musts: list[str]):
        self.name = name
        self.shelf = shelf
        self.qty = qty
        self.musts = musts
        self.told: list[str] = []
        self.dropped: list[str] = []
        self.free: list[str] = []
        self.cap: float | None = None

class Cairn:

    def __init__(self, problem: dict[str, Any]):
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
        self.walk_hit = False
        self.link_hit = ''
        self.trail_got: dict[str, Any] | None = None
        self.dialogue: list[dict[str, Any]] = []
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
        self.done_log: list[str] = []
        self.done_steps: list[int] = []
        self.asked = False
        self.rows: dict[str, dict[str, Any]] = {}
        self.full: dict[str, dict[str, Any]] = {}
        self.seen_order: list[str] = []
        self.heard: set[str] = set()
        self.notes: list[str] = []
        self.version = 0
        self.cart_touched = False
        self.cart_at = -1
        self.line_at: dict[str, int] = {}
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
        self.trail_room: int | None = None
        self.id_key: str | None = None
        self.facts_from: dict[str, bool] = {}
        self.queued: list[str] = []
        self.buys = 0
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
        self.word_log: dict[str, list[tuple[frozenset[str], int, str]]] = {}
        self.word_votes = {'any': 0, 'all': 0}
        self.order_votes = {'id': 0, 'other': 0}
        self.word_pair: tuple[tuple[str, int], tuple[str, int]] | None = None
        self.word_hits: dict[str, int] = {}
        self.lone_probed = False
        self.lone_pages = 0
        self.last_chances = 0
        self.early_done = False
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
        self.line_holds = 0
        self.bound: list[tuple[int, int]] = []
        self.fit_holds = 0
        self.cheap_holds = 0
        self.override_held: set[str] = set()
        self.cheap_marks: set[str] = set()
        self.searched: list[dict[str, Any]] = []
        self.link_searches = 0
        self.page_checks: dict[tuple[str, str], str] = {}
        self.start_checks: dict[tuple[str, str], str] = {}
        self.link_seen: dict[str, list[str]] = {}
        self.hunts = 0
        self.env_gap = ENV_GAP
        self.env_spent = 0.0
        self.env_count = 0
        self.read_calls: dict[str, Any] = {}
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
        self.walk_rows: list[str] = []
        self.known_said: set[str] = set()
        self.silent: dict[str, set[str]] = {}
        self.not_link: dict[str, str] = {}
        self.walk_searches = 0
        self.ledger_shown = ''
        self.slice_done = False
        self.no_listing: dict[str, int] = {}
        self.proof_done = False
        self.partner_checks: dict[tuple[str, str], str] = {}
        self.walked: dict[str, dict[str, Any]] = {}
        self.set_tries = 0
        self.sets_tried: set[tuple[str, ...]] = set()
        self.free_noted: set[str] = set()
        self.free_held: set[str] = set()
        self.hunt_mark = ''
        self.hunt_tried: dict[int, set[str]] = {}
        self.page_args: dict[str, str] = {}
        self.page_queries: dict[str, set[str]] = {}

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
        if name not in {self.roles.get(job) for job in ('open', 'offer', 'compare', 'cart')} or not self.rows:
            return args
        title = self.title_key()
        if not title:
            return args

        props = (self.schemas.get(name) or {}).get('properties') or {}

        def known(value: Any, key: str) -> Any:
            if not isinstance(value, str) or value.strip() in self.rows or not 3 <= len(value.strip()) <= 30 or not re.search('\\d', value) or 'enum' in (props.get(key) or {}):
                return value
            pattern = '(?<![a-z0-9])' + re.escape(value.strip().lower()) + '(?![a-z0-9])'
            hits = [i for i, row in self.rows.items() if re.search(pattern, str(row.get(title) or '').lower())]
            if len(hits) == 1:
                return hits[0]
            return value
        return {key: [known(v, key) for v in value] if isinstance(value, list) else known(value, key) for key, value in args.items()}

    def page_tools(self) -> set[str]:
        page = self.roles.get('offer') or self.roles.get('open')
        return {t for t in (page, self.roles.get('compare')) if t}

    def facts_tool(self) -> str | None:
        known = next((t for t, ok in self.facts_from.items() if ok and self.single_target(t)), None)
        if known:
            return known
        tool = self.roles.get('open')
        return tool if self.facts_from.get(tool or '') is not False and self.single_target(tool) else None

    def compare_facts(self) -> bool | None:
        return self.facts_from.get(self.roles.get('compare') or '')

    def compare_bare(self) -> bool:
        seen = self.compare_facts()
        return seen is False or (seen is None and (self.facts_from.get(self.facts_tool() or '') is True or bool(self.roles.get('offer'))))

    def gate_due(self, stage: str) -> bool:
        return any((p['when'] == stage for p in self.process)) and (stage, self.cart_mark() + f'#{self.version}') not in self.gate_ok

    def tail(self) -> int:
        talk = any((p['when'] == 'order' and p['messages'] > 0 for p in self.process))
        return (2 if talk and self.msg_used < self.msg_limit and self.gate_due('order') else 1) + len(self.unread_lines())

    def unread_lines(self) -> list[str]:
        if not self.cart_lines or not self.single_target(self.offer_tool()):
            return []
        return [i for i in self.cart_lines if self.offer_seen.get(i, -99) <= self.line_at.get(i, -1) and i not in self.gone]

    def judges(self, limit: float=SPEND_SOFT) -> list[str]:
        soft, hard = self.spend_room()
        top = soft if limit <= SPEND_SOFT else hard
        if self.cost <= top and self.cost + HEAVY_ROOM * hard / SPEND_HARD <= hard:
            return [HEAVY, LIGHT]
        return [LIGHT] if self.cost <= hard else []

    def think(self, messages: list[dict[str, Any]], models: list[str], max_tokens: int, tools: list[dict[str, Any]] | None=None) -> dict[str, Any] | None:
        hard = self.spend_room()[1]
        for model in models:
            if self.no_credit or self.calls >= ALL_CALLS or self.cost >= hard + SPEND_OVER:
                return None
            if model == HEAVY and self.cost + HEAVY_ROOM * hard / SPEND_HARD > hard:
                continue
            if self.model_room() < CALL_FLOOR:
                return None
            self.calls += 1
            tries = 0
            while True:
                message, status = self.call_model(model, messages, max_tokens, tools)
                if message is not None:
                    return message
                if self.no_credit:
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

    def call_model(self, model: str, messages: list[dict[str, Any]], max_tokens: int, tools: list[dict[str, Any]] | None) -> tuple[dict[str, Any] | None, Any]:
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
        if self.clock() > LATE_STOP:
            return (None, 0)
        client = _llm_within(self.model_room())
        started = time.monotonic()
        error: dict[str, Any] = {}
        try:
            result = client.post_verbose('/inference/chat/completions', body)
            data, error = (result.data, dict(result.error or {}))
        except Exception:
            data = client.post('/inference/chat/completions', json_data=body)
        if isinstance(data, dict) and data.get('choices'):
            self.cost += self.usage_cost(model, data.get('usage') or {})
            self.__dict__['o4_paid_at'] = time.monotonic()
            message = data['choices'][0].get('message') or {}
            if message.get('content') or message.get('tool_calls'):
                return (message, 200)
            return (None, 0)
        status: Any = 408 if time.monotonic() - started >= 0.9 * float(getattr(client, 'timeout', 50) or 50) else 502
        if isinstance(error.get('status'), int) and error['status'] != 200:
            status = error['status']
        if isinstance(data, dict) and isinstance(data.get('error'), dict):
            status = _count(data['error'].get('code'))
            error = {'body': data['error'].get('message')}
        if _key_spent(status, error.get('body')):
            self.no_credit = True
        return (None, status)

    def usage_cost(self, model: str, usage: dict[str, Any]) -> float:
        cost = usage.get('cost')
        if isinstance(cost, (int, float)) and (not isinstance(cost, bool)) and cost > 0:
            return float(cost)
        details = usage.get('prompt_tokens_details') if isinstance(usage.get('prompt_tokens_details'), dict) else {}
        cached = _count(details.get('cached_tokens')) or _count(usage.get('cache_read_input_tokens')) or 0
        prompt = _count(usage.get('prompt_tokens')) or ((_count(usage.get('input_tokens')) or 0) + cached if usage.get('input_tokens') is not None else 0)
        out = _count(usage.get('completion_tokens')) or _count(usage.get('output_tokens')) or 0
        fresh, cheap, written = RATES.get(model, HEAVY_RATE)
        return (max(prompt - cached, 0) * fresh + min(cached, prompt or cached) * cheap + out * written) / 1000000.0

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
        if name == self.roles.get('search'):
            args = _open_cut(args)
        if name not in {self.roles.get(k) for k in ('ask', 'buy', 'refuse')} and (self.roles.get('buy') or self.roles.get('refuse')) and self.left() <= _steps_owed(self):
            return None
        if self.clock() > LATE_STOP and name not in {self.roles.get(k) for k in ('cart', 'cart_view', 'buy', 'refuse')} and (not (name == self.roles.get('ask') and self.clock() <= ORDER_SAY_BY and _order_owes(self))):
            return None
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
                self.dialogue.append({'role': 'assistant', 'content': '', 'tool_call': {'name': name, 'arguments': _dump(args)}, 'environment_result': {'observation': data.get('observation'), 'finished': bool(data.get('finished')), 'step': data.get('step')}})
                self.step = data['step'] if isinstance(data.get('step'), int) else self.step + 1
                if data.get('finished'):
                    self.finished = True
                if _note_wrapped(data.get('observation')):
                    self.__dict__['change_seen'] = True
                    self.__dict__['o2_change_at'] = self.step
                if name == self.roles.get('search'):
                    self.__dict__.setdefault('page_tokens', set()).update(_next_values(data.get('observation')))
                if name != self.roles.get('ask'):
                    data['observation'] = self.unspelled(name, data.get('observation'))
                if name == self.roles.get('search') and _wild_codes(args):
                    self.__dict__.setdefault('wild_tries', []).append(bool(self.records_in(data.get('observation'))))
                if name == self.roles.get('search') and _mode_keys(self.schemas.get(name), args):
                    _note_mode(self.__dict__, self.schemas.get(name), args, bool(self.records_in(data.get('observation'))))
                seen = data.get('observation')
                if name == self.roles.get('cart'):
                    self.__dict__['o1_cart_reply'] = (self.step, seen)
                elif name not in self.roles.values():
                    self.__dict__['o1_odd_calls'] = True
                self.note_read(name, args, seen)
                if name == self.facts_tool() and isinstance(seen, dict) and not _failed(seen) and self.ident(seen) and not _fact_block(seen):
                    self.factless.add((name, self.ident(seen)))
                if name in self.page_tools() and (not (isinstance(seen, dict) and seen.get('error'))) and not _failed(seen):
                    shown = _dump(seen)
                    for value in args.values():
                        named = [v.strip() for v in (value if isinstance(value, list) else [value]) if isinstance(v, str) and (not isinstance(value, list) or v.strip() in shown)]
                        self.opened.update(named)
                        for ident in named:
                            self.views.setdefault(ident, set()).add(name)
                return data
            error = result.error or {}
            status = error.get('status')
            body = str(error.get('body') or '')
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
        views = {self.roles.get('open'), self.roles.get('offer'), self.roles.get('compare')}
        out = _fold_twins(_restore(observation, page=name in views or name != self.roles.get('search')))
        if name not in views:
            return out
        self.row_keys.update((k for ident, row in self.rows.items() if ident not in self.opened for k in row))
        known = self.row_keys
        if not known:
            return out

        def gathered(record: Any) -> Any:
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
        while not brief and not self.no_credit and self.calls < ALL_CALLS and self.clock() < BRIEF_BY:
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
            if not any((text in item.musts for item in self.items)):
                key = _words(text.split(':')[0])
                text = next((m for item in self.items for m in item.musts if _words(m.split(':')[0]) == key), text)
            number = next((n for n, item in enumerate(self.items, 1) if text in item.musts), 1)
            if text and (number, text) not in self.refs:
                self.refs.append((number, text))
        self.unmix()
        budget = brief.get('budget')
        if isinstance(budget, str) and re.fullmatch('\\s*\\d+(\\.\\d+)?\\s*', budget):
            budget = float(budget)
        if isinstance(budget, (int, float)) and (not isinstance(budget, bool)) and (budget > 0):
            self.budget = budget
        self.settle_reading(brief, became)
        limit = _count(brief.get('messages'))
        if limit is not None and limit >= 0:
            self.msg_limit = limit
        elif self.roles.get('ask'):
            self.msg_limit = 3
        steps = _count(brief.get('steps'))
        if steps is not None and 10 <= steps < self.max_steps:
            self.max_steps = steps
        for entry in _items(brief.get('process')):
            if isinstance(entry, dict) and str(entry.get('step') or '').strip():
                when = str(entry.get('when') or '').strip().lower()
                self.process.append({'step': str(entry['step']).strip(), 'when': when if when in ('choose', 'order', 'end') else 'order', 'messages': max(0, _count(entry.get('messages')) or 0)})
        if self.roles.get('ask'):
            talk = [p['messages'] for p in self.process if p['when'] in ('order', 'end') and p['messages']]
            self.reserve = min(max(talk), self.msg_limit) if talk else 0

    @staticmethod
    def shared_shelf(brief: dict[str, Any]) -> bool:
        shelves = [_words(str(e.get('shelf') or '')) for e in _items(brief.get('items')) if isinstance(e, dict)]
        shelves = [s for s in shelves if s]
        return len(shelves) != len(set(shelves))

    def unmix(self) -> None:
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

    def described(self, number: int, need: str) -> bool:
        if need in [m for _, m in self.refs] or need in [str(x) for x in _items(self.brief.get('lookups'))]:
            return False
        prop, _, value = need.partition(':')
        if not prop.strip() or len(re.findall('[a-z0-9]+', value.lower())) < 4:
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
        self.adopt_rows()
        parts = []
        many = len(self.items) > 1
        for number, item in enumerate(self.items, 1):
            live = [m for m in item.musts + item.told if m not in item.dropped]
            told = [m for m in live if self.described(number, m)]
            needs = [m + (_chain_head(self.__dict__, m) + self.other_than(m) if m in self.ref_values else '') for m in live if m not in told]
            needs += self.extra_needs(number)
            head = f'item {number}: {item.name}' if many else f'item: {item.name}'
            if item.shelf:
                head += f' (store label: {item.shelf})'
            head += f', quantity {item.qty}'
            text = head + '; requirements: ' + ('; '.join(needs) if needs else 'none beyond the kind of product')
            if item.dropped:
                text += '; dropped by the shopper during the episode, so they no longer count even where the request states them: ' + '; '.join(item.dropped)
            if told:
                text += "; described in the shopper's words, which no listing attribute states (decides nothing): " + '; '.join(told)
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
        if brief.get('quiet_decline') is True:
            parts.append('if nothing fits: end without naming or suggesting any listing')
        parts += self.sent_lines()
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
        left = self.left()
        text = f'[Cairn] step {self.step} of {self.max_steps} used, {left} left.'
        if left <= self.tail() + 1:
            text += ' FINAL STEPS: check out now when the cart holds a line for each item; end without a purchase only when your search showed that an item has no fitting listing (running out of steps does not show that).'
        elif left <= 6 or (left <= len(self.items) + 5 and self.buys == 0):
            text += ' Few steps left: set the cart to the chosen lines and check out now.'
        elif self.buys == 0 and left <= 12:
            text += ' Steps are running low: settle on your picks, fill the cart and check out within the next few steps.'
        elif self.buys == 0 and (not self.cart_touched) and (self.step >= self.max_steps // 2):
            text += " Half the steps are used and the cart is empty: cart each item's fitting listing now (the store may still sell one out)."
        if self.clock() >= WIND_DOWN and left > self.tail() + 1:
            text += ' TIME IS NEARLY UP: set the cart to the chosen lines and check out within the next two turns; an episode that runs out of time earns nothing.'
        text += _win_line(self.__dict__) + _lone_line(self)
        if self.lone_store() and self.word_pair:
            (short, few), (long_, many) = self.word_pair
            text += (f"\n[search] This store's search takes ANY word of a query and lists the matches in listing order, not by relevance ('{short}' "
                     f"matched {few} listings, '{long_}' {many}): every added word widens the result and buries what you want. Search one required "
                     "value's most distinctive word alone, as listings write it (not the product noun); Cairn reads the further pages of a short "
                     "one-word search itself.")
        if _tiers_on(self.__dict__):
            text += ("\n[search] Here a query's first rows carry every one of its words, sorted by listing id; after them the ids start "
                     "again from the lowest, with rows that carry only some of the words. Search two or three of one item's required values "
                     "together and read the rows before that restart; a single word alone reaches only the lowest ids.")
            query, cut, ident = self.__dict__.get('tier_last') or ('', 0, '')
            if query:
                text += f" Last such search: '{query}' carried every word in its first {cut} rows; the restart came at {ident}."
        live = {need for _, need in self.needs_now()}
        lookups = [need for _, need in self.refs if need in live and need not in self.ref_values]
        if lookups and self.buys == 0:
            text += '\n[resolve first: open the listing each of these points at, and every listing its page refers to; the last page gives the value] ' + ' | '.join(lookups[:3])
        if self.leads:
            text += '\n[review candidates] ' + ', '.join(self.leads)
        plan = self.fit_plan() if (self.bound or self.device_codes()) and self.buys == 0 else ''
        if plan:
            text += '\n' + plan
        if self.notes:
            text += '\n[changes so far] ' + ' | '.join(self.notes[-4:])
        ledger = self.ledger()
        if ledger == self.ledger_shown:
            text += '\n[ledger unchanged since the last status that showed it]'
        else:
            self.ledger_shown = ledger
            text += '\n[ledger]\n' + ledger
        return text

    def ident(self, node: Any, in_list: bool=False, depth: int=0) -> str | None:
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

        def walk(node: Any, depth: int, in_list: bool=False) -> None:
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
        found: set[str] = set()

        def walk(schema: Any, depth: int) -> None:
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
        cat_key = self.category_key()
        groups: dict[str, dict[str, Any]] = {}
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
            listy: list[tuple[str, dict[str, Any]]] = []
            for name, slot in sorted(group['keys'].items(), key=lambda kv: (-kv[1]['n'], len(kv[0]))):
                values = list(slot['plain'].values())
                if not values:
                    continue
                mean = sum((len(v) for v in values)) / len(values)
                if mean > 40 or sum((1 for v in values if ' / ' in v)) * 2 >= len(values):
                    if _listed(values):
                        listy.append((name, slot))
                    continue
                recur = sum((len(set(re.findall('[a-z]{3,}', v)) & set(re.findall('[a-z]{3,}', ' '.join((o for o in values if o is not v))))) > 0 for v in values))
                if len(values) >= 4 and len(set(values)) == len(values) and (mean > 12) and (recur * 2 < len(values)):
                    if _listed(values):
                        listy.append((name, slot))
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
            low = min((slot['n'] for _, slot in kept[:TABLE_KEYS]), default=0)
            for name, slot in listy[:LIST_KEYS]:
                table.append((label, name, max(1, min(slot['n'], low - 1)) if low else slot['n'], [v[:40] for v in slot['values'][:4]]))
        return table

    def not_stated(self, label: str, name: str, values: list[str]) -> str:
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
        a, b = (set(name.split()), set(other.split()))
        if not a or not b or (not a & b):
            return False

        def agree(x: str, y: str) -> bool:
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
        schema = self.schemas.get(tool or '') or {}
        props = schema.get('properties') or {}
        texts = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and ('enum' not in v)]
        target = next((k for k in schema.get('required') or [] if k in texts), None) or (texts[0] if len(texts) == 1 else None)
        if not tool or not target or any((k != target for k in schema.get('required') or [])):
            return None
        return target

    def price_of(self, ident: str) -> float | None:
        value = (self.rows.get(ident) or {}).get(self.price_key) if self.price_key else None
        if isinstance(value, dict):
            value = next((v for v in value.values() if isinstance(v, (int, float)) and (not isinstance(v, bool))), None)
        if isinstance(value, str):
            figure = re.fullmatch('\\s*[^\\d\\s]{0,3}\\s?(\\d[\\d,]*(?:\\.\\d+)?)\\s*[A-Za-z]{0,6}\\.?\\s*', value)
            value = float(figure.group(1).replace(',', '')) if figure else None
        return float(value) if isinstance(value, (int, float)) and (not isinstance(value, bool)) else None

    def buyable(self, ident: str) -> bool:
        if self.sold_out(ident):
            return False
        value = (self.rows.get(ident) or {}).get(self.stock_key) if self.stock_key else None
        if isinstance(value, str) and re.search(STOCK_OUT, value.strip(), re.I):
            return False
        return not (value is False or (isinstance(value, (int, float)) and (not isinstance(value, bool)) and (value <= 0)))

    def records_in(self, observation: Any) -> list[tuple[str, dict[str, Any]]]:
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
        for ident, record in self.records_in(observation):
            keys = set(record)
            self.tool_keys.setdefault(name, set()).update(keys)
            version, have = self.view_keys.get(ident, (-1, set()))
            self.view_keys[ident] = (self.version, (have if version == self.version else set()) | keys)

    def shown_already(self, name: str, ident: str) -> bool:
        version, have = self.view_keys.get(ident, (-1, set()))
        keys = self.tool_keys.get(name)
        return bool(keys) and version == self.version and (keys <= have) and (ident not in self.gone)

    def read_shape(self, name: str, observation: Any) -> dict[str, Any] | None:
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
            return key if isinstance(key, str) and key in where else None
        shape = {'rows': rows, 'count': named(got.get('count'), observation), 'next': named(got.get('next'), observation), 'next_arg': named(got.get('next_arg'), props), 'price': named(got.get('price'), first), 'stock': named(got.get('stock'), first)}
        if not shape['next_arg'] and shape['next'] and isinstance(observation.get(shape['next']), int) and not isinstance(observation.get(shape['next']), bool):
            whole = [k for k, v in props.items() if isinstance(v, dict) and 'integer' in _kinds(v)]
            if len(whole) == 1:
                shape['next_arg'] = whole[0]
        if shape['count'] and (isinstance(observation[shape['count']], bool) or not isinstance(observation[shape['count']], int)):
            shape['count'] = None
        self.shapes[name] = shape
        self.price_key = self.price_key or shape['price']
        self.stock_key = self.stock_key or shape['stock']
        return shape

    def paging(self, name: str, observation: Any) -> tuple[int, int, str, Any] | None:
        observation = _unwrapped(observation)
        shape = self.read_shape(name, observation)
        if not shape or not shape['count'] or (not shape['next']) or (not shape['next_arg']) or (not isinstance(observation, dict)):
            return None
        rows, count, value = (observation.get(shape['rows']), observation.get(shape['count']), observation.get(shape['next']))
        if not isinstance(rows, list) or not rows or isinstance(count, bool) or (not isinstance(count, int)):
            return None
        if value is not None and (isinstance(value, bool) or not isinstance(value, (str, int))):
            return None
        return (count, len(rows), shape['next_arg'], None if _tier_end(self, observation) else value)

    def price_sorted(self, observation: Any) -> bool:
        prices = [self.price_of(i) for i, _ in self.records_in(observation)]
        return len(prices) >= 3 and None not in prices and all((a <= b for a, b in zip(prices, prices[1:])))

    def page_ahead(self, name: str, args: dict[str, Any], observation: Any) -> str:
        if self.brief.get('pick') in ('cheapest', 'most', 'least'):
            return ''
        plan = self.paging(name, observation)
        if not plan:
            return ''
        count, shown, param, value = plan
        given = args.get(param)
        later = given not in (None, 0, 1) if isinstance(given, int) and (not isinstance(given, bool)) else bool(str(given or '').strip())
        if not later or value is None:
            return ''
        texts = []
        for _ in range(AHEAD_PAGES):
            if self.finished or self.left() - self.tail() < AHEAD_ROOM:
                break
            faults: list[str] = []
            call = _shape({**args, param: value}, self.schemas.get(name), 'args', faults)
            if faults:
                break
            reply = self.act(name, call)
            if reply is None or self.finished:
                break
            seen = reply.get('observation')
            self.observe(name, seen)
            shown_text = self.show(seen)
            self.read_cache[name + _dump(call)] = (self.version, self.step, shown_text)
            texts.append(f'{param}={_dump(value)}: {shown_text}')
            after = self.paging(name, seen)
            value = after[3] if after else None
            if value is None:
                break
        if not texts:
            return ''
        return '\n[Cairn read the next pages of this search too, one step a page, to save time]\n' + '\n'.join(texts)

    def more_pages(self, name: str, args: dict[str, Any], observation: Any) -> str:
        self.paged_obs = []
        if self.lone_store():
            return self.lone_more(name, args, observation)
        pick = self.brief.get('pick')
        plan = self.paging(name, observation) if pick in ('cheapest', 'most', 'least') else None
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
        if pages > 2 and self.pages_read + 2 <= AUTO_PAGES and (self.left() - self.tail() - 2 >= 12):
            pages = 2
        if pages > 2 or self.pages_read + pages > AUTO_PAGES or self.left() - self.tail() - pages < 12:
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
        rest = f"\n[Cairn] {count} listings matched and Cairn has read {shown * (len(texts) + 1)} rows of them; narrow the search with the requirement's value or page on to see the rest." if value is not None and texts else ''
        return '\n[Cairn read the next pages of this search itself, one step a page]\n' + '\n'.join(texts) + rest if texts else ''

    def cap_ignored(self, name: str, args: dict[str, Any], observation: Any) -> str:
        props = (self.schemas.get(name) or {}).get('properties') or {}

        def priced(key: str) -> bool:
            spec = props.get(key) if isinstance(props.get(key), dict) else {}
            return bool(re.search('price|cost|amount|budget|spend|money', key + ' ' + str(spec.get('description') or ''), re.I))
        limits = self.cap_keys(name) or [k for k in [self.arg_roles(name).get('cap')] if k]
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
        hint = self.cap_call(name, args, caps[0], observation, hint)
        return f'\n[Cairn] This search did not apply {caps[0]}={cap:g}: {len(over)} of its rows cost more{hint}.'

    def cheapest_here(self, observations: list[Any]) -> str:
        if self.brief.get('pick') != 'cheapest' or not self.price_key:
            return ''
        found = {i for seen in observations for i, _ in self.records_in(seen)}
        rows = [(self.price_of(i), i) for i in found if self.buyable(i) and self.price_of(i) is not None]
        if len(rows) < 2:
            return ''
        return '\n[Cairn] buyable rows here, cheapest first: ' + ', '.join((f'{i} ({p:g})' for p, i in sorted(rows)[:6]))

    def wider_hold(self) -> str:
        if self.wider_held or self.brief.get('pick') != 'cheapest' or self.left() < 14 + 2 * len(self.items):
            return ''
        self.wider_held = True
        lines = [f'{i} at {self.price_of(i):g}' for i in self.cart_ids() if self.price_of(i) is not None]
        return f"Not run yet (no step used). {self.left()} steps are left and the pick is the cheapest. Searches may read only part of a listing, so a requirement's value finds only some of the fitting listings, and rows come in no price order. Before checking out, run a few more searches for each item under other names for the product (its plain one-word name, synonyms, words from fitting titles you have seen) and look only at buyable rows priced below the cart's line" + (f" ({'; '.join(lines)})" if lines else '') + '; read the attributes of the cheapest such rows, swap in any that fits, then check out.'

    def note_facts(self, tool: str, shown: bool) -> None:
        if shown:
            self.facts_from[tool] = True
        elif self.facts_from.get(tool) is not True:
            self.bare_pages[tool] = self.bare_pages.get(tool, 0) + 1
            if self.bare_pages[tool] >= 2:
                self.facts_from[tool] = False

    def lists_things(self, tool: str) -> bool:
        target = self.single_target(tool) or ''
        return bool(re.search(SHELF_ARG, _snake(target), re.I) or re.search(QUERY_WORDS, _snake(target), re.I)) or tool in self.shapes

    def fill_facts(self, ids: list[str], keep: int) -> list[str]:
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
        return texts

    def show_links(self, ids: list[str], keep: int) -> None:
        plan = self.value_template()
        if not plan or (len(self.items) < 2 and len(ids) < 2):
            return
        tool, base, field = plan
        for ident in ids:
            marks = self.fit_index()['marks']
            code = (marks.get(ident) or {}).get('more')
            if not code or code in self.link_tried or any((code in (mark.get('own'), mark.get('tail')) for mark in marks.values())):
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
            marks = self.fit_index()['marks']
            self.fill_facts([i for i, mark in marks.items() if code in (mark.get('own'), mark.get('tail'))], max(keep, self.tail() + 6))

    def cap_template(self) -> tuple[str, dict[str, Any], str, str] | None:
        plan = self.cap_named()
        if plan:
            return plan
        try:
            return _cap_plan(self)
        except Exception:
            return None

    def cap_named(self) -> tuple[str, dict[str, Any], str, str] | None:
        for tool, schema in self.schemas.items():
            props = (schema or {}).get('properties') or {}
            caps = self.cap_keys(tool)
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

    def cap_keys(self, tool: str) -> list[str]:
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
                page = self.paging(tool, seen)
                if not rows or any(((self.price_of(i) or 0) > limit for i, _ in rows)) or not page or page[0] <= page[1] or self.price_sorted(seen):
                    break
                if page[0] <= 2 * page[1]:
                    call = _shape({**args, page[2]: page[3]}, self.schemas.get(tool), 'args', faults) if page[3] is not None else None
                    more = None if faults or call is None or self.left() <= self.tail() + 7 or self.rushed() else self.act(tool, call)
                    if more is not None:
                        self.observe(tool, more.get('observation'))
                    break
                low = min((p for i, _ in rows for p in [self.price_of(i)] if p is not None), default=None)
                if low is None:
                    break
                limit = int(low) - 1 if float(low).is_integer() else int(low)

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
        picks: list[str] = []
        room = self.compare_room() if self.compare_facts() is True else 0
        fitted = bool(self.bound) or bool(self.device_codes())
        turns: list[list[str]] = []
        for line in cart:
            price = self.price_of(line)
            kind = str((self.rows.get(line) or {}).get(cat_key) or '').strip().lower()
            if price is None or not kind:
                continue
            pool = [i for i in self.seen_order if i not in cart and i not in self.full and self.buyable(i) and (str((self.rows.get(i) or {}).get(cat_key) or '').strip().lower() == kind) and ((self.price_of(i) if self.price_of(i) is not None else float('inf')) < price)]
            if fitted:
                standing_of = {i: self.fit_standing(i, line, cart) for i in pool}
                pool = [i for i in pool if standing_of[i] < 2]
            pool.sort(key=lambda i: self.price_of(i) or 0.0)
            if fitted:
                pool.sort(key=lambda i: (standing_of[i], self.price_of(i) or 0.0))
            lowest = [i for i in pool if i in self.value_rows][:1]
            pool = lowest + [i for i in pool if i not in lowest]
            if fitted:
                turns.append(pool[:room or 2])
                continue
            picks += [i for i in pool[:room or 2] if i not in picks]
        for round_no in range(max((len(t) for t in turns), default=0)):
            picks += [t[round_no] for t in turns if round_no < len(t) and t[round_no] not in picks]
        return self.fill_facts(picks[:room * len(cart) if room else min(6, CHEAPER_OPENS * max(1, len(cart)))], self.tail() + 2)

    @_soft(1)
    def fit_standing(self, ident: str, line: str, cart: list[str]) -> int:
        cat_key = self.category_key()
        number = self.owner_of(str((self.rows.get(line) or self.full.get(line) or {}).get(cat_key) or '')) if cat_key else 0
        if number < 1:
            return 1
        index = self.fit_index()
        standing = 1
        code = self.device_codes().get(number)
        if code:
            got = self.owned_fit(ident, code, index)
            if got is False:
                return 2
            standing = 0 if got else 1
        for part, main in self.bound:
            held = [i for i in cart if i in self.item_ids(main)] if part == number else []
            if not held:
                continue
            if any((self.rescue_fits(m, ident, part, main, index) for m in held)):
                standing = min(standing, 0)
            elif self.fit_set(ident, index):
                return 2
        return standing

    @_soft('')
    def u1_repick(self) -> str:
        self.u1_due = False
        dropped = [d for d in self.__dict__.get('u1_dropped') or [] if d]
        touched = set(self.__dict__.get('u1_items') or set())
        stale = set(self.__dict__.get('u1_stale') or set())
        self.u1_dropped, self.u1_items, self.u1_stale = ([], set(), set())
        if self.brief.get('pick') != 'cheapest' or self.finished:
            return ''
        hint = ' Searches no longer need the dropped value' + ('s' if len(dropped) > 1 else '') + ': ' + '; '.join(dropped[:4]) + '.' if dropped else ''
        cat_key = self.category_key()
        cart = [i for i in self.cart_ids() if not self.sold_out(i)]
        lines = [i for i in cart if 0 in touched or self.owner_of(str((self.rows.get(i) or {}).get(cat_key) or '')) in touched | {0}] if cat_key else []
        was = self.__dict__.get('u1_was')
        self.u1_was = None
        if not lines and 0 in touched and isinstance(was, (int, float)) and isinstance(self.budget, (int, float)) and self.budget > was:
            return self.u2_new_budget(was) + hint
        moved = ''
        if self.__dict__.get('u1_price') and lines:
            self.u1_price = False
            if self.left() > self.tail() + 3 and (not self.rushed()):
                self.reread_offers()
            moved = ' Newest prices of the cart lines: ' + ', '.join((f'{i} now {self.price_of(i):g}' for i in lines if self.price_of(i) is not None)) + '.'
        mark = _dump([lines, [self.price_of(i) for i in lines], self.needs_now(), self.budget])
        if not lines or mark == self.__dict__.get('u1_mark'):
            return '\n[Cairn after the change]' + hint if hint and (not cart) else ''
        self.u1_mark = mark
        before = set(self.seen_order)
        scanned = False
        if self.left() > self.tail() + U1_ROOM and (not self.rushed()) and self.cap_template():
            self.capped -= stale
            first = self.step
            self.list_below(lines)
            scanned = self.step > first
        cap = self.budget if isinstance(self.budget, (int, float)) and (not isinstance(self.budget, bool)) else None
        each = self.brief.get('budget_scope') == 'each'
        shown: list[str] = []
        opened: list[str] = []
        known: list[str] = []
        listed: list[str] = []
        for line in lines:
            price = self.price_of(line)
            kind = str((self.rows.get(line) or {}).get(cat_key) or '').strip().lower()
            if price is None or not kind:
                continue
            units = max(1, self.held_units(line) or 1)
            pool = [i for i in self.seen_order if i not in cart and i not in self.gone and self.buyable(i) and self.price_of(i) is not None and (self.price_of(i) or 0.0) < price and str((self.rows.get(i) or {}).get(cat_key) or '').strip().lower() == kind and (cap is None or (self.price_of(i) or 0.0) * (1 if each else units) <= cap)]
            pool.sort(key=lambda i: self.price_of(i) or 0.0)
            unread = [i for i in pool if i not in self.full][:U1_OPENS]
            if unread and self.left() > self.tail() + 6:
                opened += self.fill_facts(unread, self.tail() + 5)
            top = pool[:U1_SHOWN]
            if top:
                shown.append(f'below {line} ({price:g}): ' + ', '.join((f'{i} at {self.price_of(i):g}' + ('' if i in self.full else ' (not opened)') for i in top)))
                known += [self.page_text(i, self.full[i]) for i in top if i in self.full and i not in unread]
                listed += [i for i in top if i in self.full]
        if not shown:
            return ("\n[Cairn after the change] Cairn listed this kind of product below the cart line's price: no cheaper listing in stock." + moved + hint) if scanned else ('\n[Cairn after the change]' + moved + hint if hint or moved else '')
        text = ("\n[Cairn after the change] With a requirement dropped, a new budget or a moved price, a cheaper listing can be the right pick now." + moved + " Cheaper listings of the cart line's kind, cheapest first: "
                + '; '.join(shown) + '. Check them against the requirements still in force (a dropped one no longer counts) and swap the cart line to the cheapest that meets them all.' + hint)
        if opened:
            text += "\nCairn read these listings' attributes (one step each):\n" + '\n'.join(opened)
        if known:
            text += '\nRead earlier: ' + ' | '.join(known)[:3000]
        proof = self.evidence([self.full[i] for i in listed])
        if proof:
            text += '\n' + proof
        return text

    @_soft('')
    def u2_new_budget(self, was: float) -> str:
        cat_key = self.category_key()
        each = self.brief.get('budget_scope') == 'each'
        units = {n: max(1, _count(item.qty) or 1) for n, item in enumerate(self.items, 1)}
        cart = set(self.cart_ids())

        def owner(i: str) -> int:
            return self.owner_of(str((self.rows.get(i) or self.full.get(i) or {}).get(cat_key) or '')) if cat_key else (1 if len(self.items) == 1 else 0)

        def total(i: str) -> float:
            return (self.price_of(i) or 0.0) * (1 if each else units.get(owner(i), 1))
        pool = [i for i in self.seen_order if i not in cart and i not in self.gone and self.buyable(i) and self.price_of(i) is not None and owner(i) > 0 and was < total(i) <= self.budget]
        pool.sort(key=lambda i: (i not in self.full, self.price_of(i) or 0.0))
        unread = sorted((i for i in pool if i not in self.full), key=lambda i: self.price_of(i) or 0.0)[:U2_OPENS]
        opened = self.fill_facts(unread, self.tail() + 5) if unread and self.left() > self.tail() + 6 else []
        shown = sorted((i for i in pool if i in self.full), key=lambda i: self.price_of(i) or 0.0)[:U1_SHOWN]
        if not shown:
            return ''
        text = (f'\n[Cairn after the change] The budget went from {was:g} to {self.budget:g}. Read listings of a requested kind that were over the old budget and fit the new one, cheapest first: '
                + ', '.join((f'{i} at {self.price_of(i):g}' for i in shown)) + '. Cart the cheapest one that meets every requirement now, then go on.')
        if opened:
            text += "\nCairn read these listings' attributes (one step each):\n" + '\n'.join(opened)
        proof = self.evidence([self.full[i] for i in shown])
        return text + ('\n' + proof if proof else '')

    @_soft('')
    def below_cart(self) -> str:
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

    def cheap_sizes(self, number: int) -> list[str]:
        cat_key, title = (self.category_key(), self.title_key())
        item = self.items[number - 1]
        rows = sorted(((self.price_of(i), i) for i in self.seen_order if self.buyable(i) and self.price_of(i) is not None and (not cat_key or self.owns(item, str((self.rows.get(i) or {}).get(cat_key) or '')))))[:3]
        sizes: list[str] = []
        for _, ident in rows:
            text = str((self.rows.get(ident) or self.full.get(ident) or {}).get(title) or '') if title else ''
            found = re.search('(?<![\\w.,])(\\d+) ?([A-Za-z]{1,6})\\b(?![.,]\\d)', text)
            if found and found.group(0) not in sizes:
                sizes.append(found.group(0))
        return sizes

    def rows_of_item(self, number: int) -> int:
        cat_key = self.category_key()
        item = self.items[number - 1]
        return sum((1 for row in self.rows.values() if not cat_key or self.owns(item, str(row.get(cat_key) or ''))))

    @_soft('')
    def hunt_cheaper(self, after_refusal: bool=False) -> str:
        mark = _dump([self.needs_now(), self.budget, sorted(self.gone)])
        if self.brief.get('pick') != 'cheapest' or self.hunts >= HUNT_ROUNDS + (1 if after_refusal else 0) or self.hunt_mark == mark:
            return ''
        plan = self.value_template()
        if not plan or not self.price_key or self.clock() > HUNT_BY + (HUNT_GRACE if after_refusal else 0):
            return ''
        tool, base, field = plan
        room = min(8, self.left() - self.tail() - 3 - len(self.items)) if after_refusal else min(HUNT_STEPS, self.left() - self.tail() - HUNT_KEEP - 2 * len(self.items))
        if room < 3:
            return ''
        self.hunts += 1
        self.hunt_mark = mark
        cart = self.cart_ids()
        numbers = list(range(1, len(self.items) + 1))
        spare = self.left() - self.tail() - HUNT_KEEP - 2 * len(self.items) - room
        paged = 0
        if spare >= 2 and not after_refusal:
            wanted = {number: {w for value, _ in self.value_words(number) for w in _value_tokens(value)} for number in numbers}
            paged = self.unread_pages(tool, {n: w for n, w in wanted.items() if w}, min(12, spare))
        share = max(3, room // max(1, len(numbers)))
        spent = 0
        fresh_total = 0
        for number in numbers:
            if spent >= room or self.finished:
                break
            used, gained = self.hunt_item(number, tool, base, field, min(share, room - spent))
            spent += used
            fresh_total += gained
        if spent:
            self.wider_held = True
        return (f'Cairn read {paged} more pages of earlier searches. ' if paged else '') + (f'Cairn ran {spent} more searches for the lowest price, one step each, and they showed {fresh_total} more rows.' if spent else '')

    def hunt_item(self, number: int, tool: str, base: dict[str, Any], field: str, room: int) -> tuple[int, int]:
        if self.shelf_listed(number):
            return (0, 0)
        tried = self.hunt_tried.setdefault(number, set())
        noun, _ = self.hunt_words(number)
        values = [value for value, _ in self.value_words(number)]
        deep = bool(self.__dict__.get('wide_hunt'))
        wide = [value for value, _ in self.wide_values(number)] if deep else []
        gone_roots = {w for need in self.items[number - 1].dropped for w in _roots(need.partition(':')[2])} if deep else set()
        forms = self.value_forms(number)
        spent = gained = idle = 0
        issued = refused = False

        def run(query: str, whole: bool=True, least_new: int=HUNT_PAGE_NEW) -> bool:
            nonlocal spent, gained, idle, issued, refused
            query = _win_text(self, query)
            tried.add(query.lower())
            faults: list[str] = []
            args = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
            refused = refused or bool(faults)
            if faults or spent >= room or self.finished:
                return False
            issued = True
            holds_values = whole and bool(values) and all((any((f.lower() in query.lower() for f in [v] + forms.get(v, []))) for v in values))
            holds_values = holds_values or (whole and bool(wide) and all((any((f.lower() in query.lower() for f in [v] + forms.get(v, []))) for v in wide)))
            found = False
            walked: set[str] = set()
            while not self.finished and self.clock() <= HUNT_BY + HUNT_GRACE:
                mark = self.call_mark(tool, args)
                if mark in walked:
                    return found
                walked.add(mark)
                if mark in self.read_calls:
                    seen = self.read_calls[mark]
                    new = HUNT_PAGE_NEW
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
                if not page or page[3] is None or (new < least_new and page[0] > HUNT_WHOLE) or (least_new == 0 and (len(walked) >= WALK_PAGES or self.price_sorted(seen))):
                    return found
                faults = []
                args = _shape({**args, page[2]: page[3]}, self.schemas.get(tool), 'args', faults)
                if faults:
                    return found
            return found
        if self.lone_store():
            for query in self.lone_words(number) + [w for w in [self.head_word(number)] if w]:
                if spent >= room or refused or self.finished:
                    break
                if query.lower() not in tried:
                    run(query)
            return (spent, gained)
        mark = (number, tuple(values))
        stem = self.hunt_stem.get(mark)
        kept_stem = stem is not None
        if stem is None:
            tries = ([' '.join((values + [noun])).strip(), ' '.join(values)] if values else []) + ([' '.join((values[:-1] + [noun])).strip()] if len(values) >= 2 else []) + ([noun] if noun else [])
            stem = ''
            for query in dict.fromkeys(tries):
                issued = False
                if run(query, True, 0 if deep else HUNT_PAGE_NEW):
                    stem = query
                    break
                if not issued:
                    return (spent, gained)
                if query == noun:
                    self.hunt_no_noun.add(number)
                    noun = ''
            self.hunt_stem[mark] = stem
            bare = ' '.join(values)
            if stem and len(values) >= 2 and stem != bare and bare.lower() not in tried and spent < room and not self.finished:
                run(bare, True, 1)
        if deep and kept_stem and stem and spent < room and not refused and not self.finished:
            run(stem, True, 0)
        tail, kept_idle = ([noun] if noun and (not stem or noun in stem.split()) else []), idle
        for query in [' '.join(values[:i] + [form] + values[i + 1:] + tail) for i, value in enumerate(values) for form in forms.get(value, [])][:HUNT_FORMS]:
            if spent >= room or refused or self.finished:
                break
            if query.lower() not in tried:
                run(query)
        rest = [v for v in values if v not in self.floor_values(number)]
        for query in dict.fromkeys([' '.join([(forms.get(v) or [v])[0] for v in rest] + tail), ' '.join(rest + tail)] if rest and len(rest) < len(values) else []):
            if spent >= room or refused or self.finished:
                break
            if query.lower() not in tried:
                run(query, False)
        idle = kept_idle
        while spent < room and idle < HUNT_IDLE and not refused and not self.finished and self.clock() <= HUNT_BY + HUNT_GRACE:
            sized = [f'{size} {stem}'.strip() for size in self.cheap_sizes(number) if f'{size} {stem}'.strip().lower() not in tried]
            if sized:
                run(sized[0])
                continue
            _, words = self.hunt_words(number)
            words = [w for w in words if f'{w} {stem}'.strip().lower() not in tried and w not in stem.lower().split()]
            words = [w for w in words if not _roots(w) & gone_roots]
            if not words:
                break
            run(f'{words[0]} {stem}'.strip())
        return (spent, gained)

    @_soft(list)
    def hunt_fits(self) -> list[str]:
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
        spent = self.value_walk(tool, base, field, numbers, room) if room >= 3 else 0
        for number in numbers if room >= 3 else []:
            item = self.items[number - 1]
            pairs = self.value_words(number)
            noun, words = self.hunt_words(number)
            tries = [f'{family} {value} {noun}'.strip() for family in self.series_for(number) for value in ([v for v, _ in pairs][:1] or [''])]
            tries += [f'{value} {noun}'.strip() for value, _ in pairs] + [value for value, _ in pairs if noun] + [f'{word} {noun}'.strip() for word in words[:HUNT_FIT_WORDS]] + ([noun] if noun else [])
            if self.lone_store():
                tries = self.lone_words(number) + [w for w in [self.head_word(number)] if w]
            share = max(2, room // max(1, len(numbers)))
            used = 0
            for query in _win_tries(self, tries):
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
            pool = [i for i in pool if (cap is None or (self.price_of(i) or 0) <= cap) and (not self.over_cap(i, number))]
            words = wanted.get(number) or set()
            pool.sort(key=lambda i: (-len(words & _text_words(_dump(self.rows.get(i) or {}))), self.price_of(i) if self.price_of(i) is not None else float('inf')))
            pool = self.fit_first(pool)
            picks += pool[:HUNT_FIT_OPENS]
        read: list[str] = []
        for start in range(0, len(picks), HUNT_FIT_OPENS):
            if self.clock() > HUNT_BY + HUNT_GRACE:
                break
            read += self.fill_facts(picks[start:start + HUNT_FIT_OPENS], keep)
        return read

    def department_arg(self, tool: str, number: int) -> dict[str, Any]:
        shelf = ' '.join(self.items[number - 1].shelf.lower().split())
        for key, spec in sorted(((self.schemas.get(tool) or {}).get('properties') or {}).items()):
            options = spec.get('enum') if isinstance(spec, dict) else None
            if shelf and isinstance(options, list):
                hit = next((o for o in options if isinstance(o, str) and ' '.join(o.lower().split()) == shelf), None)
                if hit is not None:
                    return {key: hit}
        return {}

    def value_walk(self, tool: str, base: dict[str, Any], field: str, numbers: list[int], room: int) -> int:
        spent = 0
        for place, number in enumerate(numbers):
            scope = self.department_arg(tool, number)
            values = sorted({v.strip() for v, _ in self.value_words(number) if re.search('[a-z]', v, re.I) and len(v.strip()) <= HUNT_VALUE_CHARS}, key=lambda v: (len(v.split()), v))
            share = max(2, (room - spent) // max(1, len(numbers) - place))
            used = 0
            for rank, value in enumerate(values):
                faults: list[str] = []
                args = _shape({**base, **scope, field: value}, self.schemas.get(tool), 'args', faults)
                if faults:
                    continue
                walked: set[str] = set()
                for _ in range(max(1, min(WALK_PAGES, share - (len(values) - 1))) if rank == 0 else 1):
                    mark = self.call_mark(tool, args)
                    if mark in walked or self.finished:
                        break
                    walked.add(mark)
                    if mark in self.read_calls:
                        seen = self.read_calls[mark]
                    else:
                        if spent >= room or used >= share:
                            break
                        reply = self.act(tool, args)
                        spent += 1
                        used += 1
                        if reply is None:
                            return spent
                        seen = reply.get('observation')
                        self.observe(tool, seen)
                    self.walk_rows += [i for i, _ in self.records_in(seen) if i not in self.walk_rows]
                    page = self.paging(tool, seen)
                    if not page or page[3] is None:
                        break
                    faults = []
                    args = _shape({**args, page[2]: page[3]}, self.schemas.get(tool), 'args', faults)
                    if faults:
                        break
        return spent

    def unread_pages(self, tool: str, wanted: dict[int, set[str]], room: int) -> int:
        spent = 0
        cat_key = self.category_key()
        share = max(1, room // max(1, len(wanted)))
        for limit in (share, room):
            for number, words in wanted.items():
                stop = min(room, spent + limit)
                for mark, (name, args) in list(self.read_args.items()):
                    text = ' '.join((v for v in args.values() if isinstance(v, str))).lower()
                    if name != tool or not words & _text_words(text) or (self.lone_store() and len(text.split()) >= 2):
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
        self.learn_words(name, args, seen)
        if name in self.page_tools() or name in {self.roles.get(r) for r in ('ask', 'cart', 'cart_view', 'buy', 'refuse')}:
            return
        self.query_is_new(name, args)
        if isinstance(seen, (dict, list)) and not _failed(seen):
            self.read_calls[self.call_mark(name, args)] = seen
            self.read_args[self.call_mark(name, args)] = (name, dict(args))

    def query_is_new(self, name: str, args: dict[str, Any]) -> bool:
        mark = _dump({k: v for k, v in args.items() if isinstance(v, bool) or not isinstance(v, int)})
        seen = self.page_queries.setdefault(name, set())
        fresh = mark not in seen
        seen.add(mark)
        return fresh

    @_soft('')
    def last_page_first(self, name: str, args: dict[str, Any], observation: Any) -> str:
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
        return f'\n[Cairn] {key} is the page number of this search: the call above showed its last page. Page {low} of the same search:\n' + self.show(seen)

    @_soft(False)
    def names_code(self, args: dict[str, Any]) -> bool:
        said = {c for v in args.values() if isinstance(v, str) for c in _codes(v)}
        if not said:
            return False
        known: set[str] = set()
        for mark in self.fit_index()['marks'].values():
            known.update(mark.get('codes') or [])
            known.update(mark.get('works') or [])
        return bool(said & known)

    def first_look(self, name: str, args: dict[str, Any], fresh: bool) -> dict[str, Any]:
        try:
            return self.first_look_any(name, args)
        except Exception:
            return self.first_look_numbered(name, args, fresh)

    def first_look_any(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        key = self.arg_roles(name).get('page') or self.page_args.get(name)
        value = args.get(key) if key else None
        if value is None or isinstance(value, bool) or not isinstance(value, (int, str)):
            return args
        spec = ((self.schemas.get(name) or {}).get('properties') or {}).get(key)
        low = spec.get('minimum') if isinstance(spec, dict) else None
        if (value in (0, 1) or value == low) if isinstance(value, int) else not value.strip():
            return args
        mine = self.call_mark(name, {k: v for k, v in args.items() if k != key})
        if any((tool == name and self.call_mark(name, {k: v for k, v in sent.items() if k != key}) == mine for tool, sent in self.read_args.values())):
            return args
        return self.first_page(name, args)

    def first_look_numbered(self, name: str, args: dict[str, Any], fresh: bool) -> dict[str, Any]:
        key = self.page_args.get(name)
        if not key or not fresh or not isinstance(args.get(key), int):
            return args
        props = (self.schemas.get(name) or {}).get('properties') or {}
        low = props.get(key, {}).get('minimum') if isinstance(props.get(key, {}).get('minimum'), int) else 1
        return {**args, key: low}

    @_soft('')
    def shorter_search(self, name: str, args: dict[str, Any], observation: Any) -> str:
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
        short = ' '.join([w for w in _no_decimals(text).split() if not _codes(w)][:2])
        if not short:
            return ''
        faults: list[str] = []
        call = _shape(self.retry_args(name, args, plan, short), self.schemas.get(name), 'args', faults)
        if faults:
            return ''
        reply = self.act(name, call)
        if reply is None:
            return ''
        seen = reply.get('observation')
        self.observe(name, seen)
        return f'\n[Cairn] Nothing has all those words; the same search with {short!r} shows:\n' + self.show(seen)

    @_soft('')
    @_soft('')
    def not_x_pass(self) -> str:
        if self.clock() > 100.0:
            return ''
        plan = self.value_template()
        if not plan:
            return ''
        tool, base, field = plan
        budget = max(0, self.max_steps // 10)
        targets = []
        for number, item in enumerate(self.items, 1):
            for need in item.musts:
                prop, _, value = need.partition(':')
                found = re.match('\\s*not\\s+(.+)$', value.strip(), re.I)
                if found and prop.strip() and len(found.group(1).split()) <= 3 and not re.search('[0-9]', found.group(1)):
                    targets.append((number, prop.strip(), found.group(1).strip().lower()))
                    break
        spent = 0
        lines: list[str] = []
        for number, prop, banned in targets[:2]:
            item = self.items[number - 1]
            counts: dict[str, int] = {}

            def other_values() -> None:
                for exact in (True, False):
                    for ident in self.item_ids(number):
                        for key, val in (_fact_block(self.full.get(ident) or {}) or {}).items():
                            same = _squeezed(key) == _squeezed(prop) if exact else _words(key).split()[-1:] == _words(prop).split()[-1:]
                            if same:
                                for part in re.split('[,/;]', str(val)):
                                    part = ' '.join(part.lower().split())
                                    if part and banned not in part and len(part.split()) <= 3:
                                        counts[part] = counts.get(part, 0) + 1
                    if counts:
                        return
            other_values()
            if not counts and spent + 5 <= budget:
                unread = [i for i in self.item_ids(number) if i not in self.full and self.buyable(i) and banned not in _dump(self.rows.get(i) or {}).lower()][:3]
                spent += len(self.fill_facts(unread, self.tail() + 4)) if unread else 0
                other_values()
            if not counts and spent + 6 <= budget:
                noun_only = ' '.join(re.split('\\s*(?:&|,| and )\\s*', item.name)[0].split()[-2:])
                faults0: list[str] = []
                args0 = _shape({**base, field: noun_only}, self.schemas.get(tool), 'args', faults0)
                reply0 = self.act(tool, args0) if not faults0 else None
                spent += 1 if reply0 is not None else 0
                if reply0 is not None:
                    self.observe(tool, reply0.get('observation'))
                    new_rows = [i for i, _ in self.records_in(reply0.get('observation')) if i not in self.full and banned not in _dump(self.rows.get(i) or {}).lower()][:3]
                    spent += len(self.fill_facts(new_rows, self.tail() + 4)) if new_rows else 0
                    other_values()
            if not counts:
                continue
            others = [n.partition(':')[2].strip() for n in item.musts if not n.lower().startswith(prop.lower()) and not re.search('[0-9]', n.partition(':')[2]) and not re.match('\\s*(?:not|no|without)\\b', n.partition(':')[2].strip(), re.I) and len(n.partition(':')[2].split()) <= 3]
            noun = ' '.join(re.split('\\s*(?:&|,| and )\\s*', item.name)[0].split()[-2:])
            for value in sorted(counts, key=lambda v: -counts[v])[:2]:
                query = _win_text(self, ' '.join([o for o in others[:1] if o] + [value, noun]).strip())
                faults: list[str] = []
                args = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
                fresh: list[str] = []
                for _ in range(3):
                    if faults or spent >= budget - 2 or self.finished:
                        break
                    reply = self.act(tool, args)
                    spent += 1
                    if reply is None:
                        break
                    seen = reply.get('observation')
                    self.observe(tool, seen)
                    fresh += [i for i, _ in self.records_in(seen) if i not in self.full and i not in fresh and value in _dump(self.rows.get(i) or {}).lower()]
                    page = self.paging(tool, seen)
                    if not page or page[3] is None or len(fresh) >= 2:
                        break
                    args = _shape({**args, page[2]: page[3]}, self.schemas.get(tool), 'args', faults)
                if fresh and spent < budget:
                    read = self.fill_facts(fresh[:2], self.tail() + 4)
                    spent += len(read)
                for ident in fresh:
                    block = _fact_block(self.full.get(ident) or {}) or {}
                    shows = [str(v) for k, v in block.items() if _squeezed(k) == _squeezed(prop) and banned not in str(v).lower()]
                    if shows:
                        lines.append(f'{ident}: {prop} {shows[0][:40]} (not {banned})')
                    elif ident not in self.full:
                        lines.append(f'{ident}: its row carries "{value}" (not read yet: open it to check {prop})')
        return ('[Cairn searched the other values of a "not" requirement] ' + '; '.join(lines)) if lines else ''

    @_soft(None)
    def learn_words(self, name: str, args: dict[str, Any], seen: Any) -> None:
        plan = self.value_template()
        if not plan or name != plan[0] or not isinstance(seen, dict) or _failed(seen):
            return
        field = plan[2]
        text = args.get(field)
        if not isinstance(text, str) or not text.strip():
            return
        ids = [i for i, _ in self.records_in(seen)]
        if len(ids) >= 3:
            self.order_votes['id' if all((a < b for a, b in zip(ids, ids[1:]))) else 'other'] += 1
        self.order_note(name, args, field, seen, ids)
        cut = _id_restart(ids) if len(text.split()) >= 2 else None
        if len(text.split()) >= 2 and len(ids) >= TIER_ROWS:
            drops = len([k for k in range(1, len(ids)) if ids[k] < ids[k - 1]])
            mark = 'tier_rows' if drops == 1 else 'tier_multi' if drops >= 2 else 'tier_flat'
            self.__dict__[mark] = self.__dict__.get(mark, 0) + 1
        if cut is not None:
            self.__dict__['tier_seen'] = self.__dict__.get('tier_seen', 0) + 1
            self.__dict__['tier_last'] = (' '.join(text.split()), cut, ids[cut])
        shape = self.read_shape(name, seen)
        paging = shape.get('next_arg') if shape else None
        if paging and args.get(paging) not in (None, 0, 1, ''):
            return
        count = seen.get(shape['count']) if shape and shape.get('count') else None
        if isinstance(count, bool) or not isinstance(count, int):
            return
        try:
            if self.learn_count(name, args, field, paging, text, count, ids):
                return
        except Exception:
            pass
        words = frozenset((w.strip('.,;:!?()[]"\'') for w in text.lower().split())) - {''}
        if not words:
            return
        rest = _dump({k: v for k, v in args.items() if k not in (field, paging) and not (isinstance(v, int) and not isinstance(v, bool) and v in (0, 1))})
        log = self.word_log.setdefault(rest, [])
        for other, hits, query in log:
            if other != words and (other < words or words < other) and hits != count:
                wider = (len(words) > len(other)) == (count > hits)
                self.word_votes['any' if wider else 'all'] += 1
                if wider:
                    self.word_pair = ((query, hits), (' '.join(text.split()), count)) if len(other) < len(words) else ((' '.join(text.split()), count), (query, hits))
        log.append((words, count, ' '.join(text.split())))
        if len(words) == 1:
            self.word_hits[next(iter(words))] = count

    def learn_count(self, name: str, args: dict[str, Any], field: str, paging: Any, text: str, count: int, ids: list[str]) -> bool:
        typed = _win_typed(text)
        if not typed:
            return False
        rest = _dump({k: v for k, v in args.items() if k not in (field, paging) and not (isinstance(v, int) and not isinstance(v, bool) and v in (0, 1))})
        _win_learn(self.__dict__, rest, typed, count, ' '.join(text.split()), self.win_at(), ids, args)
        _win_revote(self.__dict__)
        return True

    def win_at(self) -> tuple[int, int]:
        return (self.version, self.__dict__.get('cart_at') or 0)

    def win_send(self, name: str, args: dict[str, Any]) -> tuple[dict[str, Any], str]:
        try:
            plan = self.value_template()
            text = args.get(plan[2]) if plan and plan[0] == name else None
            k = _win_k(self.__dict__)
            if not isinstance(text, str) or not k:
                return (args, '')
            win = _win(self.__dict__)
            mark = ' '.join(text.lower().split())
            page = self.arg_roles(name).get('page') or self.page_args.get(name)
            value = args.get(page) if page else None
            later = value not in (None, '') and (not isinstance(value, bool)) and (self.first_page(name, args) != args)
            new = win['sent'].get(mark) if later else _win_text(self, text)
            if not new or new == text:
                if not later:
                    win['sent'].pop(mark, None)
                return (args, '')
            win['sent'][mark] = new
            return ({**args, plan[2]: new}, f"\n[Cairn] Searched '{new}' for '{' '.join(text.split())}': this store {_win_said(self.__dict__)}, so the words that matter most were put first and the words it would not read were left out.")
        except Exception:
            return (args, '')

    @_soft('')
    def win_probe(self, name: str) -> str:
        plan = self.value_template()
        win = _win(self.__dict__)
        if not plan or plan[0] != name or self.finished or win['probes'] >= WIN_PROBES or self.left() <= self.tail() + WIN_ROOM or self.rushed():
            return ''
        known = win['hi'] is not None
        low, high = (max(3, win['lo'] + 1), 3 if known else WIN_MAX)
        best = None
        for log in win['raw'].values():
            top = max((entry[1] for entry in log), default=0)
            done = {entry[0] for entry in log}
            for typed, count, text, at, _, call in log:
                size = len(typed)
                if at != self.win_at() or not low <= size <= high or (known and win['hi'] < 3) or (not known and win['same'] and size < WIN_MAX):
                    continue
                if not 0 < count < top or typed[::-1] in done or not _win_plain(text, typed):
                    continue
                if best is None or size >= len(best[0]):
                    best = (typed, count, text, call)
        if best is None:
            return ''
        typed, count, text, call = best
        turned = ' '.join(reversed(typed))
        faults: list[str] = []
        sent = _shape({**call, plan[2]: turned}, self.schemas.get(name), 'args', faults)
        if faults or sent.get(plan[2]) != turned:
            return ''
        win['probes'] += 1
        reply = self.act(name, sent)
        if reply is None:
            return ''
        seen = reply.get('observation')
        self.observe(name, seen)
        self.read_cache[name + _dump(sent)] = (self.version, self.step, self.show(seen))
        got = next((entry[1] for log in win['raw'].values() for entry in reversed(log) if entry[0] == typed[::-1]), None)
        if got is None:
            return f"\n[Cairn] Word-swap check (one step): '{turned}', the words of '{text}' reversed, came back without a count, so nothing was learned from it."
        k = _win_k(self.__dict__)
        if got != count and k:
            return (f"\n[Cairn] Word-swap check (one step): '{text}' matched {count} listings and the same words reversed, '{turned}', matched {got}, so this store reads "
                    f"{'only' if win['lo'] >= k else 'no more than'} the first {k} word{'s' if k > 1 else ''} of a search: put the words that matter most first and omit the others. "
                    f"Rows of '{turned}':\n" + self.show(seen))
        if got != count:
            return f"\n[Cairn] Word-swap check (one step): '{text}' matched {count} listings and the same words reversed, '{turned}', matched {got}."
        win['same'] += 1
        return f"\n[Cairn] Word-swap check (one step): '{text}' and the same words reversed both matched {count} listings, so this store's search seems to take in {len(typed)} words or more."

    def order_note(self, name: str, args: dict[str, Any], field: str, seen: Any, ids: list[str]) -> None:
        try:
            if len(ids) < 3:
                return
            shape = self.read_shape(name, seen)
            paging = shape.get('next_arg') if shape else None
            rest = {k: v for k, v in args.items() if k not in (field, paging) and not (isinstance(v, int) and not isinstance(v, bool) and v in (0, 1))}
            tally = self.__dict__.setdefault('seq_rest', {}).setdefault(_dump(rest), {'id': 0, 'other': 0, 'args': rest})
            tally['id' if all((a < b for a, b in zip(ids, ids[1:]))) else 'other'] += 1
        except Exception:
            pass

    def order_id(self) -> bool:
        try:
            plan = self.value_template()
            tallies = self.__dict__.get('seq_rest')
            if plan and isinstance(tallies, dict) and tallies:
                base = {k: _dump(v) for k, v in plan[1].items() if not (isinstance(v, int) and not isinstance(v, bool) and v in (0, 1))}
                mine = [t for t in tallies.values() if all((_dump(t['args'].get(k)) == v for k, v in base.items()))]
                return sum((t['id'] for t in mine)) > sum((t['other'] for t in mine))
        except Exception:
            pass
        return self.order_votes['id'] > self.order_votes['other']

    def front_test(self, seen: Any, probe: Any) -> None:
        try:
            many = [i for i, _ in self.records_in(seen)]
            one = [i for i, _ in self.records_in(probe)]
            if len(many) >= 3 and any((i < max(many) and i not in many for i in one)):
                self.__dict__['tier_front'] = True
        except Exception:
            pass

    @_soft('')
    def probe_here(self, name: str, args: dict[str, Any], observation: Any) -> str:
        plan = self.value_template()
        if not plan or plan[0] != name or self.finished or self.lone_probed or not self.items or self.left() <= self.tail() + WIN_ROOM or self.rushed():
            return ''
        if (len(self.items) >= OPEN_ITEMS and self.max_steps >= OPEN_MIN_STEPS) or _win_k(self.__dict__) or self.__dict__.get('tier_multi'):
            return ''
        text = args.get(plan[2])
        if not isinstance(text, str) or len(text.split()) < 2 or self.first_page(name, args) != args:
            return ''
        words = set(_win_typed(text))
        number = max(range(1, len(self.items) + 1), key=lambda n: len(words & set(_win_typed(self.items[n - 1].name + ' ' + self.items[n - 1].shelf))))
        before = self.step
        lines = self.lone_probe(plan[0], plan[1], plan[2], text, observation, number, self.step + 2)
        used = self.step - before
        if lines is None or not used:
            return ''
        return (f"\n[Cairn] One-word check ({used} step{'s' if used > 1 else ''}): this search counted many listings sorted by listing id, so Cairn searched one of its words alone to learn "
                "whether the store takes any word of a search.\n" + '\n'.join(lines))

    def note_shelf(self, name: str, args: dict[str, Any], observation: Any) -> None:
        try:
            shelf_arg = self.arg_roles(name).get('category')
            plan = self.value_template()
            label = args.get(shelf_arg) if shelf_arg else None
            if not isinstance(label, str) or not label.strip() or (plan and plan[0] == name and str(args.get(plan[2]) or '').strip()):
                return
            page = self.paging(name, observation)
            total = page[0] if page else None
            if not isinstance(total, int) or isinstance(total, bool) or total <= 0:
                return
            shelves = self.__dict__.setdefault('shelf_total', {})
            shelves[label.strip()] = max(shelves.get(label.strip(), 0), total)
        except Exception:
            pass

    def shelf_listed(self, number: int) -> bool:
        try:
            cat_key = self.category_key()
            shelves = self.__dict__.get('shelf_total') or {}
            if not cat_key or not shelves:
                return False
            for label, total in shelves.items():
                if self.owner_of(label) != number:
                    continue
                if sum((1 for row in self.rows.values() if _words(str(row.get(cat_key) or '')) == _words(label))) >= total:
                    return True
            return False
        except Exception:
            return False

    def win_mark(self, name: str, args: dict[str, Any]) -> tuple[str, str, tuple[str, ...], str] | None:
        try:
            plan = self.value_template()
            if not plan or plan[0] != name:
                return None
            text = args.get(plan[2])
            typed = _win_typed(text) if isinstance(text, str) else ()
            if not typed:
                return None
            page = self.arg_roles(name).get('page') or self.page_args.get(name)
            if page and args.get(page) not in (None, '') and self.first_page(name, args) != args:
                return None
            rest = _dump({key: v for key, v in args.items() if key not in (plan[2], page) and not (isinstance(v, int) and not isinstance(v, bool) and v in (0, 1))})
            return (name, rest, typed, ' '.join(text.split()))
        except Exception:
            return None

    def win_keep(self, name: str, args: dict[str, Any], shown: str) -> None:
        mark = self.win_mark(name, args)
        if mark is not None:
            self.__dict__.setdefault('win_reads', {})[mark[:3]] = (self.version, self.step, shown, mark[3])

    def win_again(self, name: str, args: dict[str, Any]) -> str:
        try:
            k = _win_k(self.__dict__)
            mark = self.win_mark(name, args) if k else None
            if mark is None:
                return ''
            tool, rest, typed, text = mark
            read = typed[:k]
            for (other_tool, other_rest, other), (version, step, shown, said) in reversed(list((self.__dict__.get('win_reads') or {}).items())):
                if other_tool != tool or other_rest != rest or version != self.version or other == typed:
                    continue
                before = other[:k]
                if before == read or (self.order_id() and len(before) == len(read) and set(before) == set(read)):
                    proof = _win_said(self.__dict__) or f"reads no further than word {k} of what it is sent"
                    return (f"Not run (no step used): this store {proof}, so '{text}' reads the same leading part as '{said}', sent at step {step}, and nothing has "
                            f"changed since. That call returned this. To see other listings, put a word you have not sent yet at or before word {k}:\n" + shown[:3000])
            return ''
        except Exception:
            return ''

    def twin_swap(self) -> str:
        try:
            cart, buy = (self.roles.get('cart'), self.roles.get('buy'))
            if self.__dict__.get('twin_done') or not cart or not buy or not self.category_key() or self.left() < 3:
                return ''
            now = self.cart_ids()
            sold = [i for i in now if self.sold_out(i)]
            if not sold:
                return ''
            owner = {i: next((n for n in range(1, len(self.items) + 1) if i in self.item_ids(n)), None) for i in now}
            lines = {i: self.cart_lines.get(i, self.items[owner[i] - 1].qty if owner[i] else 1) for i in now if i not in sold}
            swaps: dict[str, str] = {}
            for ident in sold:
                number = owner.get(ident)
                title, price = (self.title_of(ident), self.price_of(ident))
                if number is None or not title or price is None:
                    return ''
                pool = [i for i in self.item_ids(number) if i not in now and i not in lines and i in self.full and self.title_of(i) == title and self.buyable(i) and (not self.sold_out(i)) and i not in self.gone and self.price_of(i) is not None and self.price_of(i) <= price and self.screened(i, number) and self.proven(i) and (not self.over_cap(i, number))]
                if not pool:
                    return ''
                pick = min(pool, key=lambda i: (self.price_of(i), i))
                swaps[ident] = pick
                lines[pick] = self.cart_lines.get(ident, self.items[number - 1].qty)
            if isinstance(self.budget, (int, float)) and (not isinstance(self.budget, bool)) and self.budget > 0:
                each = self.brief.get('budget_scope') == 'each'
                costs = [(self.price_of(i) or 0.0) * (1 if each else n) for i, n in lines.items()]
                if (max(costs) if each else sum(costs)) > self.budget:
                    return ''
            self.__dict__['twin_done'] = True
            calls = self.cart_calls(lines, sold)
            if not calls or len(calls) + 1 > self.left():
                return ''
            shaped = []
            for args in calls:
                faults: list[str] = []
                shaped.append(_shape(args, self.schemas.get(cart), 'args', faults))
                if faults:
                    return ''
            faults = []
            buy_args = _shape(dict(self.brief.get('buy_args') or {}), self.schemas.get(buy), 'args', faults)
            if faults:
                return ''
            done = []
            for args in shaped:
                reply = self.act(cart, args)
                if reply is None or self.finished:
                    return ''
                self.note_cart(cart, args)
                self.observe(cart, reply.get('observation'))
                done.append(_dump(args))
            go, _ = self.gate('order')
            if not go or self.finished or self.left() < 1:
                return '\n[Cairn] ' + '; '.join((f'{old} sold out, so {new} (the same title at {self.price_of(new):g}, already read and checked) took its line' for old, new in swaps.items())) + '. Complete the purchase next.'
            reply = self.act(buy, buy_args)
            if reply is None:
                return ''
            self.buys += 1
            if not reply.get('finished'):
                self.refused_at = self.step
            self.observe(buy, reply.get('observation'))
            return ('\n[Cairn] ' + '; '.join((f'{old} sold out, so {new} (the same title at {self.price_of(new):g}, already read and checked) took its line' for old, new in swaps.items()))
                    + ' (' + '; '.join(done) + '), and Cairn checked out again. Store reply: ' + self.show(reply.get('observation')))
        except Exception:
            return ''

    def lone_store(self) -> bool:
        return self.word_votes['any'] > self.word_votes['all'] and self.order_id() and (not self.__dict__.get('tier_seen')) and (not self.__dict__.get('tier_multi')) and (not self.__dict__.get('tier_front')) and ((self.__dict__.get('tier_fronts') or 0) <= (self.__dict__.get('tier_plains') or 0))

    def head_word(self, number: int) -> str:
        words = [w.strip('.,;:!?()[]"\'') for w in self.items[number - 1].name.lower().split()]
        words = [w for w in words if len(w) >= 3]
        return words[-1] if words else ''

    def lone_words(self, number: int, told_only: bool=False) -> list[str]:
        item = self.items[number - 1]
        own = set(_words(item.name).split()) | set(_words(item.shelf).split())
        first: list[str] = []
        later: list[str] = []
        for value, told in self.value_words(number):
            if told_only and not told:
                continue
            words = [w.strip('.,;:!?()[]"\'') for w in value.lower().split()]
            words = sorted((w for w in words if w and w not in own and (len(w) >= 3 or re.search('[0-9]', w)) and not re.fullmatch('[0-9.,]+', w)), key=lambda w: (self.word_hits.get(w, LONE_ROWS), -len(w)))
            first += words[:1]
            later += words[1:]
        rank = lambda w: (self.word_hits.get(w, LONE_ROWS), -len(w))
        return [w for w in dict.fromkeys(sorted(first, key=rank) + sorted(later, key=rank)) if self.word_hits.get(w) != 0]

    def lone_line(self, ident: str) -> str:
        row = self.rows.get(ident) or {}
        title = ' '.join(str(row.get(self.title_key() or '') or '').split())[:90]
        price = self.price_of(ident)
        return f'{ident} {title}' + (f' ({price:g})' if price is not None else '') + ('' if self.buyable(ident) else ' [not buyable]')

    def lone_read(self, tool: str, base: dict[str, Any], field: str, word: str, number: int, room: int) -> tuple[list[str], int | None, int]:
        faults: list[str] = []
        args = _shape({**base, field: word}, self.schemas.get(tool), 'args', faults)
        if faults or room < 1 or self.finished:
            return ([], None, 0)
        mark = self.call_mark(tool, args)
        used = 0
        if mark in self.read_calls:
            seen = self.read_calls[mark]
        else:
            reply = self.act(tool, args)
            if reply is None:
                return ([], None, 0)
            seen = reply.get('observation')
            self.observe(tool, seen)
            used = 1
            self.read_cache[tool + _dump(args)] = (self.version, self.step, self.show(seen))
        found = [i for i, _ in self.records_in(seen)]
        shape = self.read_shape(tool, seen)
        count = seen.get(shape['count']) if isinstance(seen, dict) and shape and shape.get('count') else None
        count = count if isinstance(count, int) and not isinstance(count, bool) else len(found)
        page = self.paging(tool, seen)
        walked = {mark}
        while page and page[3] is not None and count <= LONE_ROWS and used < room and self.lone_pages < LONE_TOTAL and not self.finished and not self.rushed():
            call = _shape({**args, page[2]: page[3]}, self.schemas.get(tool), 'args', faults)
            now = self.call_mark(tool, call) if not faults else ''
            if faults or now in walked:
                break
            walked.add(now)
            if now in self.read_calls:
                seen = self.read_calls[now]
            else:
                reply = self.act(tool, call)
                if reply is None:
                    break
                seen = reply.get('observation')
                self.observe(tool, seen)
                used += 1
                self.lone_pages += 1
                self.read_cache[tool + _dump(call)] = (self.version, self.step, self.show(seen))
            found += [i for i, _ in self.records_in(seen)]
            page = self.paging(tool, seen)
        cat_key = self.category_key()
        item = self.items[number - 1]
        kind = [i for i in dict.fromkeys(found) if not cat_key or self.owns(item, str((self.rows.get(i) or {}).get(cat_key) or ''))]
        return (kind, count, used)

    def lone_open(self, tool: str, base: dict[str, Any], field: str, number: int, stop_at: int) -> list[str]:
        item = self.items[number - 1]
        words = self.lone_words(number)
        head = self.head_word(number)
        lines: list[str] = []
        for word in words[:2] + ([head] if head and head not in words else []):
            room = min(LONE_OPEN, stop_at - self.step)
            if room < 1 or self.finished:
                break
            rows, count, used = self.lone_read(tool, base, field, word, number, room)
            if count is None:
                break
            part = _hyphen_part(word, self.word_hits) if count > LONE_ROWS and room > used else ''
            if part:
                more, narrow, _ = self.lone_read(tool, base, field, part, number, room - used)
                if narrow is not None and narrow < count:
                    rows, count, word = (more, narrow, f'{part} (the store splits {word} at its hyphen)')
            if self.brief.get('pick') == 'cheapest':
                rows = sorted(rows, key=lambda i: self.price_of(i) if self.price_of(i) is not None else float('inf'))
            lines.append(f'{word} (one word alone; {count} listings carry it; {len(rows)} {item.name} rows on the pages read): ' + ('; '.join((self.lone_line(i) for i in rows[:12])) or 'none'))
            if rows and count <= LONE_ROWS:
                break
        return lines

    def lone_probe(self, tool: str, base: dict[str, Any], field: str, query: str, seen: Any, number: int, stop_at: int) -> list[str] | None:
        words = [w.strip('.,;:!?()[]"\'') for w in query.lower().split()]
        if self.lone_probed or self.word_votes['any'] or self.word_votes['all'] or len(words) < 2 or self.step >= stop_at - 1:
            return None
        page = self.paging(tool, seen)
        if not page or page[0] < LONE_PROBE or not self.order_id():
            return None
        self.lone_probed = True
        pick = next((w for w in self.lone_words(number) if w in words), None) or (self.head_word(number) if self.head_word(number) in words else max(words, key=len))
        faults: list[str] = []
        args = _shape({**base, field: pick}, self.schemas.get(tool), 'args', faults)
        if faults:
            return None
        reply = self.act(tool, args)
        if reply is None:
            return None
        probe = reply.get('observation')
        self.observe(tool, probe)
        self.front_test(seen, probe)
        if self.lone_store():
            return self.lone_open(tool, base, field, number, stop_at)
        return [f'{pick}: ' + self.show(probe)] if self.records_in(probe) else []

    def lone_more(self, name: str, args: dict[str, Any], observation: Any) -> str:
        plan = self.value_template()
        if not plan or name != plan[0]:
            return ''
        text = args.get(plan[2])
        page = self.paging(name, observation)
        if not isinstance(text, str) or not page:
            return ''
        count, shown, param, value = page
        given = args.get(param)
        later = given not in (None, 0, 1) if isinstance(given, int) and not isinstance(given, bool) else bool(str(given or '').strip())
        if len(text.split()) >= 2:
            if later or count <= 4 * shown:
                return ''
            return (f"\n[Cairn] This store's search takes ANY of a query's words and lists the matches in listing order, not by relevance: this "
                    f"query matched {count} listings, so its pages are a sample of all of them. Search one required value's most distinctive word "
                    "alone, as listings write it (not the product noun); Cairn reads the further pages of such a search itself.")
        if later or value is None or count <= shown:
            return ''
        if count > LONE_ROWS:
            return f"\n[Cairn] {count} listings carry '{text.strip()}': too many to read. Search a rarer word of the requirement's value alone."
        room = min(LONE_PAGES, self.left() - self.tail() - WALK_RESERVE, LONE_TOTAL - self.lone_pages)
        texts = []
        fresh = 0
        for _ in range(-(-(count - shown) // shown)):
            faults: list[str] = []
            call = _shape({**args, param: value}, self.schemas.get(name), 'args', faults)
            if faults:
                break
            now = self.call_mark(name, call)
            if now in self.read_calls:
                seen = self.read_calls[now]
            else:
                if fresh >= room:
                    break
                fresh += 1
                reply = self.act(name, call)
                if reply is None or self.finished:
                    break
                self.lone_pages += 1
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
        rest = f'\n[Cairn] Not read yet: the pages from {param}={_dump(value)} on.' if value is not None and texts else ''
        return ('\n[Cairn read the further pages of this one-word search itself, one step a page]\n' + '\n'.join(texts) + rest) if texts else ''

    def lone_values(self, numbers: list[int], plan: tuple[str, dict[str, Any], str]) -> str:
        tool, base, field = plan
        seen: list[str] = []
        budget = min(LONE_PAGES + 4, self.left() - self.tail() - VALUE_KEEP)
        for number in numbers:
            rows: list[str] = []
            for word in self.lone_words(number, True)[:2]:
                if budget <= 2 or self.finished:
                    break
                found, count, used = self.lone_read(tool, base, field, word, number, budget - 2)
                budget -= used
                if count is None:
                    break
                cap = self.budget if isinstance(self.budget, (int, float)) and not isinstance(self.budget, bool) else None
                rows = [i for i in found if self.buyable(i) and i not in self.full and (cap is None or (self.price_of(i) or 0) <= cap)]
                marks = set(self.lone_words(number))
                cheapest = self.brief.get('pick') == 'cheapest'
                rows.sort(key=lambda i: (-len(marks & _text_words(_dump(self.rows.get(i) or {}))), (self.price_of(i) or 0) if cheapest else 0))
                seen.append(f'{word} (one word alone, {count} listings): ' + ('; '.join((self.lone_line(i) for i in rows[:8])) or 'no buyable row of that kind on the pages read'))
                if rows:
                    break
            if rows and budget > 0:
                opened = self.fill_facts(rows[:min(3, budget)], self.tail() + VALUE_KEEP)
                budget -= len(opened)
                if opened:
                    seen.append('opened: ' + ' | '.join(opened)[:2400])
        if not seen:
            return ''
        return "[Cairn searched each told value's most distinctive word alone (this store's search takes any word) and read its pages] " + '\n'.join(seen)

    def first_moves(self) -> str:
        plan = self.value_template()
        if not plan or self.max_steps < OPEN_MIN_STEPS or len(self.items) < OPEN_ITEMS:
            return ''
        tool, base, field = plan
        self.env_gap = OPEN_GAP
        shown: list[str] = []
        stop_at = self.step + self.left() - self.tail() - self.msgs_free() - OPEN_LATER * len(self.items) - HUNT_KEEP // 2
        for number, item in enumerate(self.items, 1):
            if self.lone_store():
                shown += self.lone_open(tool, base, field, number, stop_at)
                continue
            wanted = [m.split(':', 1)[1].strip() for m in item.musts if ':' in m and m not in [need for _, need in self.refs]]
            wanted = [w for w in wanted if w and len(w.split()) <= 3 and not re.search(OPEN_NOT, w, re.I)]
            noun = item.name if len(item.name.split()) <= 3 else ' '.join(item.name.split()[-2:])
            limits = [re.search('(\\d[\\d.,]*)\\s*([a-z%"]{1,6})?', m.split(':', 1)[1].lower()) for m in item.musts if ':' in m and re.search(OPEN_NOT, m.split(':', 1)[1], re.I) and re.search('\\d', m.split(':', 1)[1])]
            figure = ' '.join((g for g in limits[0].groups() if g)) if limits and limits[0] else ''
            tries = _win_tries(self, ([' '.join(wanted[:2] + [noun])] if wanted else []) + ([f'{figure} {noun}'] if figure and not wanted else []) + [noun])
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
                    probed = self.lone_probe(tool, base, field, query, seen, number, stop_at) if query == tries[0] else None
                    if probed is not None:
                        shown += probed
                        if self.lone_store():
                            break
                    paged = self.more_pages(tool, args, seen) if wanted and query == tries[0] and self.step < stop_at else ''
                    if paged and self.paged_obs and self.brief.get('pick') == 'cheapest':
                        last, more = (self.paged_obs[-1], [])
                        while 1 + len(self.paged_obs) + len(more) < 4 and self.step < stop_at - 2 * len(self.items) and not self.finished:
                            page = self.paging(tool, last)
                            if not page or page[3] is None:
                                break
                            faults_p: list[str] = []
                            call = _shape({**args, page[2]: page[3]}, self.schemas.get(tool), 'args', faults_p)
                            reply_p = self.act(tool, call) if not faults_p else None
                            if reply_p is None:
                                break
                            last = reply_p.get('observation')
                            self.observe(tool, last)
                            more.append(last)
                        shown.append(paged.strip() + (f' [+{len(more)} more pages read]' if more else '') + self.cheapest_here([seen] + self.paged_obs + more))
                    elif paged and self.paged_obs:
                        shown.append(paged.strip() + self.cheapest_here([seen] + self.paged_obs))
                    else:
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
        shown += ['read in full: ' + self.page_text(ident, record) for ident, record in self.full.items()]
        proof = self.evidence(list(self.full.values()))
        return '\n'.join(shown + ([proof] if proof else []))

    def page_text(self, ident: str, record: dict[str, Any]) -> str:
        block = _fact_block(record) or {}
        rest = {k: v for k, v in record.items() if v is not block and not isinstance(v, (dict, list))}
        return f'{ident}: attributes ' + _dump(_clip(block, 120))[:PAGE_ATTR_CHARS] + ' | ' + _dump(_clip(rest, 200))[:PAGE_REST_CHARS]

    def more_rows_for_keys(self, tool: str, args: dict[str, Any], seen: Any, stop_at: int, number: int) -> list[str]:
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
        self.absorb(observation)
        lines = self.loose_lines(observation)
        if not lines:
            return ''
        meaning = self.take_note(lines)
        if meaning:
            self.queued.append(f'(seen on {name}) {meaning}')
        return meaning

    def widen(self) -> None:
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

    def item_for(self, phrase: str) -> int:
        def bare(text: str) -> set[str]:
            return {w[:-1] if len(w) > 3 and w.endswith('s') and (not w.endswith('ss')) else w for w in re.findall('[a-z0-9]+', text.lower())}
        said = bare(phrase)
        hits = []
        for number, item in enumerate(self.items, 1):
            name = bare(item.name)
            if name and said and (name <= said or said <= name):
                hits.append(number)
        return hits[0] if len(hits) == 1 else 0

    def stated_needs(self) -> None:
        for sentence in re.split('(?<=[.!?])\\s+', self.request):
            found = re.match('The ([a-z0-9][a-z0-9 /&\'-]{1,40}) of the ([a-z0-9][a-z0-9 ,/&\'-]{1,60}) (?:is|are) (.{1,300})\\.$', sentence.strip(), re.I)
            if not found:
                continue
            prop, phrase, value = (found.group(1).strip(), found.group(2).strip(), found.group(3).strip())
            number = self.item_for(phrase)
            if not number or len(value.split()) > 6:
                continue
            item = self.items[number - 1]
            wanted = _roots(value)
            cleaned = [re.sub('\\s*\\(not ' + re.escape(value) + '\\)', '', m, flags=re.I) for m in item.musts]
            if cleaned != item.musts:
                item.musts = cleaned
            held = any((_names(_stem(prop), _stem(m.partition(':')[0])) and wanted <= _roots(m.partition(':')[2]) for other in self.items for m in other.musts))
            if wanted and not held and not any((wanted <= _roots(m.partition(':')[2]) for m in item.musts)):
                item.musts.append(f'{prop}: {value}')

    def drop_condition_musts(self) -> None:
        def bare(text: str) -> set[str]:
            return {w[:-1] if len(w) > 3 and w.endswith('s') and (not w.endswith('ss')) else w for w in re.findall('[a-z0-9]+', text.lower())}
        sentences = [s for s in re.split('(?<=[.!?;])\\s+', self.request) if s.strip()]
        for item in self.items:
            name = bare(item.name)
            kept = []
            for must in item.musts:
                prop, _, value = must.partition(':')
                said = bare(value)
                gated = bool(said) and any((re.search('\\bif\\b', m, re.I) and said <= bare(m) and name & bare(m.split(':', 1)[-1]) for other in self.items if other is not item for m in other.musts))
                plain = [s for s in sentences if said and said <= bare(s) and (not re.search('\\bif\\b', s, re.I))]
                if gated and not plain:
                    continue
                kept.append(must)
            item.musts = kept

    def request_counts(self) -> None:
        for count, phrase in re.findall("(?<![\\w.])(\\d{1,2}) x ([a-z][a-z0-9 &'/-]{2,60}?)(?= where| with| that| whose| in |[;,.:]|$)", self.request, re.I | re.M):
            number = self.item_for(phrase)
            if number and int(count) > 0 and self.items[number - 1].qty != int(count):
                self.items[number - 1].qty = int(count)

    def stated_switch(self) -> None:
        if any((str(x).strip() for x in _items(self.brief.get('ask_first')))) or any((p.get('when') == 'choose' for p in self.process)):
            return
        for sentence in re.split('(?<=[.!?])\\s+', self.request):
            found = re.match('The ([a-z0-9][a-z0-9 /&\'-]{1,40}) of the ([a-z0-9][a-z0-9 ,/&\'-]{1,60}) (?:is|are) (.{1,300})\\.$', sentence.strip(), re.I)
            if found and self.item_for(found.group(2)):
                self.asked = True
                self.late_asked = True
                return

    def ready_to_ask(self) -> bool:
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

    def km_engine(self) -> 'KmAsk':
        engine = self.__dict__.get('km_engine_obj')
        if engine is None:
            spare = KmAsk.__new__(KmAsk)
            KmAsk.__init__(spare, {'environment': {'binding': self.binding, 'policy_view': self.view}})
            for key, value in spare.__dict__.items():
                if key not in self.__dict__:
                    self.__dict__[key] = value
            engine = KmAsk.__new__(KmAsk)
            object.__setattr__(engine, '__dict__', self.__dict__)
            self.__dict__['km_engine_obj'] = engine
        return engine

    def km_interview(self) -> str:
        summary = self.km_engine().interview()
        more = self.twin_search()
        summary = summary + ('\n' if summary and more else '') + more
        self.ref_partners()
        return summary

    def km_late_question(self) -> str:
        late = self.km_engine().late_question()
        more = self.twin_search() if late else ''
        return late + ('\n' if more else '') + more

    def interview(self) -> str:
        self.asked = True
        if self.msgs_free() <= 0:
            return ''
        self.widen()
        count = self.msg_limit - self.msg_used
        self.lanes = self.plan_lanes(max(count, self.list_cap()) if self.listing else count)
        self.lane_found = {n: 0 for n in self.lanes}
        self.lane_spent = {n: 0 for n in self.lanes}
        self.lane_used = {n: set() for n in self.lanes}
        self.follow_up = []
        sent: list[tuple[int, str, str]] = []
        told: list[str] = []
        groups = self.groups_for(self.msgs_free()) if self.listing else []
        while self.msgs_free() > 0 and (not self.finished) and (self.left() > 6) and (self.clock() < QUESTION_BY):
            batch = []
            while groups and self.listing and not batch:
                batch = self.ask_group(groups.pop(0), told)
            batch = batch or self.ask_next(told)
            if not batch:
                break
            sent += batch
        found_items = [n for n in self.lane_found if self.lane_found[n] > 0]
        chain = self.early_trail()
        searched = self.value_search(found_items) if found_items else ''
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
        if self.late_asked or not self.roles.get('ask') or self.msg_used >= self.msg_limit:
            return ''
        if any((p['when'] == 'order' and p['messages'] > 0 for p in self.process)):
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
            return ''
        if self.budget != budget:
            told.append(f'budget now {self.budget}')
        number, question, answer = batch[0]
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
                return (tool, _mode_free(keep, field, worded, props, schema.get('required') or [], self.__dict__), field)
        return None

    def wide_values(self, number: int) -> list[tuple[str, bool]]:
        state = self.__dict__
        refs = [m for _, m in self.refs]
        relation_of = state.get('ref_relation') or {}
        same_wanted = state.get('ref_wanted') or {}
        told_set = self.items[number - 1].told
        out: list[tuple[str, bool]] = []
        for n, need in self.needs_now():
            if n != number or ':' not in need:
                continue
            value = need.split(':', 1)[1].strip()
            if need in refs:
                got = str(self.ref_values.get(need) or '').strip()
                says_id = any((w.strip('.,;:()') in self.rows or w.strip('.,;:()') in self.full for w in got.split()))
                if got and len(got) <= HUNT_VALUE_CHARS and (relation_of.get(need) or '') in ('', 'partner') and same_wanted.get(need) is not False and not says_id:
                    out.append((got, True))
                continue
            if re.search(FLOOR, value, re.I) or re.match('\\s*(?:not|no|without)\\b', value, re.I) or re.search(OTHER_VALUE, value, re.I) or re.search('\\b(?:if|unless|when)\\b', value, re.I):
                continue
            amounts = re.findall(AMOUNT, value, re.I)
            if len(amounts) == 1 and amounts[0].strip().lower() != value.lower():
                out.append((amounts[0].strip(), need in told_set))
        kept: list[tuple[str, bool]] = []
        for value, said in out:
            if value.lower() not in [v.lower() for v, _ in kept]:
                kept.append((value, said))
        return kept

    def value_words(self, number: int) -> list[tuple[str, bool]]:
        out = self.wide_values(number) if self.__dict__.get('wide_hunt') else []
        told = self.items[number - 1].told
        for n, need in self.needs_now():
            if n != number or need in [m for _, m in self.refs] or ':' not in need:
                continue
            value = need.split(':', 1)[1].strip()
            edge = re.search(FLOOR, value, re.I)
            if edge:
                if need in told:
                    out.append((edge.group(1).strip(), True))
                continue
            if not value or re.search('\\b(?:not|no|other than|unlike|alongside|listing|page|shown|at most|at least|under|over|below|above|less|more|between|within|up to|or)\\b', value, re.I):
                continue
            out.append((value, need in told))
        return out

    def value_forms(self, number: int) -> dict[str, list[str]]:
        floors = set()
        for n, need in self.needs_now():
            edge = re.search(FLOOR, need.split(':', 1)[1].strip(), re.I) if n == number and ':' in need else None
            if edge:
                floors.add(edge.group(1).strip())
        return {value: _value_forms(value, value in floors) for value, _ in self.value_words(number)}

    def floor_values(self, number: int) -> set[str]:
        return {edge.group(1).strip() for n, need in self.needs_now() if n == number and ':' in need for edge in [re.search(FLOOR, need.split(':', 1)[1].strip(), re.I)] if edge}

    def value_template(self) -> tuple[str, dict[str, Any], str] | None:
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
        plan = self.value_template()
        if not plan or self.left() < self.tail() + VALUE_ROOM:
            return ''
        if self.lone_store():
            return self.lone_values(numbers, plan)
        tool, base, field = plan
        seen: list[str] = []
        budget = min(8, self.left() - self.tail() - VALUE_KEEP)
        for number in numbers:
            pairs = self.value_words(number)
            item = self.items[number - 1]
            values = [v for v, _ in pairs]
            fresh = [v for v, told in pairs if told]
            if not fresh or budget <= 2:
                continue
            lead = [v for v in fresh if len(v.split()) == 1 or re.fullmatch(AMOUNT, v, re.I)]
            values = lead + [v for v in values if v not in lead]
            stated = [i for i, v in enumerate(values) if v not in fresh]
            drop = stated[-1] if stated else 0
            tries = [values, values[:drop] + values[drop + 1:]] if len(values) > 1 else [[values[0], item.name], values] if lead else [values]
            for words in tries[:2]:
                if not words:
                    continue
                faults: list[str] = []
                args = _shape({**base, field: _win_text(self, ' '.join(words))}, self.schemas.get(tool), 'args', faults)
                if faults or self.finished:
                    break
                reply = self.act(tool, args)
                budget -= 1
                if reply is None:
                    break
                observation = reply.get('observation')
                self.observe(tool, observation)
                cat_key = self.category_key()
                found = [i for i, _ in self.records_in(observation)]
                cap = self.budget if isinstance(self.budget, (int, float)) else None
                prices = [self.price_of(i) for i in found]
                if cap is not None and prices and all((p is not None and p > 10 * cap for p in prices)):
                    cap = None
                rows = [i for i in found if self.buyable(i) and (not cat_key or self.owns(item, str((self.rows.get(i) or {}).get(cat_key) or ''))) and (cap is None or (self.price_of(i) or 0) <= cap)]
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
        if not seen:
            return ''
        return "[Cairn searched each such item's requirement values together and read the first fitting-kind rows] " + '\n'.join(seen)

    def home_label(self, number: int) -> str:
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

    def groups_for(self, free: int) -> list[list[int]]:
        return []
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
        share = max(1, self.list_now() // len(group)) if self.list_now() < self.list_cap() else max(MIX_LABELS, self.list_cap() // len(group))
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
        heard = self.hear([(0, text, batch[0][2])], (LIGHT, HEAVY), sum((len(labels) for _, labels in parts)))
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
            return batch
        if not answered:
            self.lane_used.setdefault(first, set()).add(_words(parts[0][1][0]))
        return batch

    def finish_ask(self, number: int, labels: list[str], shown: bool, batch: list[tuple[int, str, str]], told: list[str]) -> None:
        self.lane_spent[number] = self.lane_spent.get(number, 0) + 1
        self.list_asks += 1
        had = [len(item.told) for item in self.items]
        heard = self.hear(batch, (LIGHT, HEAVY), len(labels))
        if len(labels) > 1:
            heard.pop('free', None)
        self.take_heard(heard, told)
        new = [need for item, size in zip(self.items, had) for need in item.told[size:]]
        for n, (item, size) in enumerate(zip(self.items, had), 1):
            if len(item.told) > size:
                self.lane_found[n] = self.lane_found.get(n, 0) + 1
        crowded = any((_count(x) == 1 for x in _items(heard.get('crowded'))))
        self.settle(number, labels, shown, new, crowded)

    def list_cap(self) -> int:
        return LIST_SIZE if len(self.items) == 1 else LIST_MIXED

    def list_now(self) -> int:
        steps = LIST_STEPS if len(self.items) == 1 else LIST_STEPS_PAIR if len(self.items) == 2 else LIST_STEPS_MIXED
        return min(steps[self.list_asks], self.list_cap()) if self.list_asks < len(steps) else self.list_cap()

    def next_ask(self, lanes: dict[int, list[str]], found: dict[int, int], spent: dict[int, int], used: dict[int, set[str]]) -> tuple[int, list[str]]:
        first = {n: i for i, n in enumerate(self.plan_order)}
        scarce = self.msg_limit <= SCARCE_MESSAGES and (not self.listing)
        for number in sorted(lanes, key=lambda n: (found.get(n, 0) > 0, 0 if scarce else spent.get(n, 0), first.get(n, len(first) + n))):
            left = [label for label in lanes[number] if _words(label) not in used[number] and (not self.told_about(number, label))]
            if left:
                return (number, left[:self.list_now() if self.listing else 1])
        return (0, [])

    def told_about(self, number: int, label: str) -> bool:
        mine = _spelled(label)
        return any((_names(mine, _spelled(t.split(':', 1)[0])) for t in self.items[number - 1].told))

    def look_alikes(self, number: int, label: str) -> list[str]:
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
                common = seen.get(mine, set()) & values
                if shared or common:
                    scored.append((-(3 * len(shared) + min(len(common), 3)), order, name))
        return [name for _, _, name in sorted(scored)[:LOOK_ALIKES]]

    def ask_text(self, number: int, labels: list[str], shown: bool=False) -> str:
        if len(labels) >= 2:
            return f"What {', '.join(labels[:-1])} or {labels[-1]} would you like for the {self.item_said(number)}?"
        alike = self.apart.get(labels[0], {}).get(number)
        if alike:
            return f"Apart from the {' and the '.join(alike)}, which {labels[0]} would you like for the {self.item_said(number)}?"
        return self.question(number, labels[0], self.samples(number, labels[0]) if shown else None)

    def fit_ask(self, number: int, labels: list[str], shown: bool) -> tuple[list[str], str]:
        for size in range(len(labels), 0, -1):
            text = self.ask_text(number, labels[:size], shown)
            args = self.message_args(text)
            if args and _says(args, text):
                return (labels[:size], text)
        return ([], '')

    def ask_next(self, told: list[str], floor: int=6) -> list[tuple[int, str, str]]:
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
        else:
            return []
        labels = fitted
        batch = self.send([(number, labels[0], text)], floor)
        if not batch:
            return []
        self.finish_ask(number, labels, shown, batch, told)
        return batch

    def settle(self, number: int, labels: list[str], shown: bool, new: list[str], crowded: bool) -> None:
        used = self.lane_used.setdefault(number, set())
        if len(labels) == 1:
            used.add(_words(labels[0]))
            if crowded and self.listing:
                self.listing = False
            if new or not crowded:
                return
            if number not in self.one_product and self.name_parts(number):
                self.one_product.add(number)
                self.follow_up.insert(0, (number, labels, shown))
                return
            if not self.apart:
                alike = self.look_alikes(number, labels[0])
                if alike:
                    self.apart.setdefault(labels[0], {})[number] = alike
                    self.follow_up.insert(0, (number, labels, False))
            return
        if crowded and not new:
            self.listing = False
            self.follow_up.insert(0, (number, labels[:1], False))
            return
        hit = self.answered_label(labels, new) if new else -1
        ahead = labels[hit + 1:] if hit >= 0 else labels[:0:-1]
        used.update((_words(label) for label in labels[:max(hit, 0) + 1]))
        rest = [label for label in self.lanes.get(number) or [] if label not in labels]
        self.lane_misses[number] = 0 if hit >= 0 else self.lane_misses.get(number, 0) + 1
        if self.lane_misses[number] and self.lane_misses[number] % 2 == 0:
            ahead = [label for _, _, label in sorted((abs(i - (len(ahead) - 1) / 2), i, label) for i, label in enumerate(ahead))]
            self.lanes[number] = rest + ahead
        else:
            self.lanes[number] = ahead + rest

    def answered_label(self, labels: list[str], new: list[str]) -> int:
        seen: dict[str, set[str]] = {}
        for _, key, _, values in self.key_table():
            seen.setdefault(_words(key), set()).update((w for v in values for w in _roots(v)))
        hits = []
        for need in new:
            prop, _, value = need.partition(':')
            scores = [len(_spelled(label) & _spelled(prop)) for label in labels]
            if max(scores, default=0) == 0:
                scores = [len(seen.get(_words(label), set()) & _roots(value)) for label in labels]
            if max(scores, default=0) > 0:
                hits.append(scores.index(max(scores)))
        return min(hits) if hits else -1

    def lane_keys(self, number: int, table: list[tuple[str, str, int, list[str]]]) -> list[str]:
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
        cat_key = self.category_key()
        if len(self.items) < 2 or not cat_key:
            return
        self.part_shelves()
        labels = {str(record.get(cat_key) or '') for record in self.full.values()} - {''}
        strays = [label for label in labels if not self.owner_of(label)]
        orphans = [n for n in range(1, len(self.items) + 1) if not any((self.owner_of(label) == n and label not in self.adopted for label in labels))]
        if strays and len(orphans) == 1:
            self.adopted.update({label: orphans[0] for label in strays})

    def owner_of(self, label: str) -> int:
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
        squeezed = _squeezed(label)
        for number, item in enumerate(self.items, 1):
            if words == _words(item.shelf or '') or (squeezed and squeezed == _squeezed(item.shelf or '')):
                score = 3.0
            elif words == _words(item.name) or (squeezed and squeezed == _squeezed(item.name)):
                score = 2.0
            else:
                mine = _roots(item.shelf or '') | _roots(item.name)
                score = len(long & mine) / max(1, len(long | mine))
            if score > top:
                best, top = (number, score)
        self.owners_seen[(label, len(self.items))] = best
        return best

    def owns(self, item: Item, label: str) -> bool:
        return bool(label) and item in self.items and (self.owner_of(label) == self.items.index(item) + 1 or _words(label) == _words(item.shelf or '') or bool(_squeezed(label)) and _squeezed(label) == _squeezed(item.shelf or ''))

    def records_of_item(self, number: int) -> int:
        cat_key = self.category_key()
        item = self.items[number - 1]
        return sum((1 for record in self.full.values() if cat_key and self.owns(item, str(record.get(cat_key) or '')) and _fact_block(record)))

    def plan_lanes(self, count: int) -> dict[int, list[str]]:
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
            listing.append(f'  {index}. {name} (on {carried}): ' + ' | '.join(values) + self.not_stated(label, name, values) + (' [several features in one: ask last]' if re.search(CATCH_ALL, name) else ''))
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
                weak = next((i for i, other in enumerate(lane[:3]) if _words(other) not in hinted[number] and share_of(other) + GUARD_GAP <= own.get(key, 0.0)), None)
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
            lanes[number] = lane
            for key in keys:
                if all((_words(key) != _words(other) for other in lanes[number])):
                    lanes[number].append(key)
            lanes[number] = [x for x in lanes[number] if not re.search(CATCH_ALL, _words(x))] + [x for x in lanes[number] if re.search(CATCH_ALL, _words(x))]
        return lanes

    def name_parts(self, number: int) -> list[str]:
        name = self.items[number - 1].name
        if not re.search('\\band\\b', name, re.I):
            return []
        parts = [p.strip() for p in re.split('\\s*(?:,|\\band\\b)\\s*', name, flags=re.I) if p.strip()]
        return parts if len(parts) >= 2 and all((re.search('[a-z]{3}(?<![su])s$', p, re.I) for p in parts)) else []

    def item_said(self, number: int) -> str:
        item = self.items[number - 1]
        parts = self.name_parts(number)
        if not parts:
            return item.name
        if number not in self.one_product:
            return re.sub('\\band\\b', 'or', item.name, flags=re.I)
        cat_key = self.category_key()
        rows = [row for row in self.rows.values() if not cat_key or self.owns(item, str(row.get(cat_key) or ''))]
        named = [_roots(' '.join((str(v) for k, v in row.items() if k != cat_key and isinstance(v, str)))) for row in rows]
        hits = {p: sum((1 for words in named if _roots(p.split()[-1]) & words)) for p in parts}
        return max(parts, key=lambda p: (hits[p], -parts.index(p)))

    def question(self, number: int, label: str, samples: list[str] | None=None) -> str:
        text = f'What {label} would you like for the {self.item_said(number)}'
        return text + (f', for example {samples[0]} or {samples[1]}?' if samples else '?')

    def samples(self, number: int, label: str) -> list[str]:
        want = _words(label)
        settled = ' '.join(self.items[number - 1].musts).lower()
        for _, name, _, values in self.key_table():
            if name == want:
                return [v for v in values if v and v not in settled and (len(v) <= 30)][:2]
        return []

    def send(self, questions: list[tuple[int, str, str]], floor: int=6) -> list[tuple[int, str, str]]:
        tool = self.roles['ask']
        sent: list[tuple[int, str, str]] = []
        for number, _, text in questions:
            if self.finished or self.left() <= floor or self.msg_used >= self.msg_limit:
                break
            args = self.message_args(text)
            if not args:
                break
            if not _key_alive(self):
                break
            reply = self.act(tool, args)
            if reply is None:
                break
            if not (isinstance(reply.get('observation'), dict) and reply['observation'].get('error')):
                self.__dict__['o4_paid_at'] = time.monotonic()
            self.msg_used += 1
            answer = reply.get('observation')
            words = self.spoken(answer)
            sent.append((number, text, words))
            self.done_log.append(f'step {self.step}: message to the shopper {text!r} -> reply {words[:300]!r} (cart then: {self.cart_mark()})')
            self.done_steps.append(self.step)
            if isinstance(answer, dict) and answer.get('error'):
                break
        return sent

    def take_heard(self, heard: dict[str, Any], told: list[str]) -> None:
        many = len(self.items) > 1
        for entry in _items(heard.get('needs')):
            if not isinstance(entry, dict) or not str(entry.get('need') or '').strip():
                continue
            number = min(max(1, _count(entry.get('item')) or 1), len(self.items))
            need = str(entry['need']).strip()
            if need not in self.items[number - 1].told:
                self.items[number - 1].told.append(need)
                told.append(f'item {number}: {need}' if many else need)
            if entry.get('points') is True and (number, need) not in self.refs:
                self.refs.append((number, need))
        for entry in _items(heard.get('drop')):
            if isinstance(entry, dict) and str(entry.get('property') or '').strip():
                item = self.items[min(max(1, _count(entry.get('item')) or 1), len(self.items)) - 1]
                gone = _words(str(entry['property']).split(':')[0])
                hit = [m for m in item.musts + item.told if m not in item.dropped and _words(m.split(':')[0]) == gone]
                item.dropped.extend(hit)
                told.extend((f'dropped {m}' for m in hit))
        for entry in _items(heard.get('free')):
            if isinstance(entry, dict) and entry.get('property'):
                number = min(max(1, _count(entry.get('item')) or 1), len(self.items))
                self.items[number - 1].free.append(str(entry['property']))
        if isinstance(heard.get('budget'), (int, float)) and (not isinstance(heard.get('budget'), bool)) and (heard['budget'] > 0):
            self.budget = heard['budget']

    def hear(self, sent: list[tuple[int, str, str]], models: tuple[str, ...]=(HEAVY, LIGHT), named: int=1) -> dict[str, Any]:
        if named < 2 and self.quiet_reply(sent):
            return {}
        self.hear_reads += 1
        prompt = HEAR + '\n\nITEMS:\n' + '\n'.join((f'item {n}: {it.name}' for n, it in enumerate(self.items, 1)))
        prompt += '\n\nQUESTIONS AND ANSWERS:\n' + '\n'.join((f"{i}. ({f'about item {n}' if n else 'about several items'}) Q: {q}\nA: {a}" for i, (n, q, a) in enumerate(sent, 1)))
        return self.check_negatives(self.ask_json(prompt, list(models), 2500) or {}, sent)

    def check_negatives(self, got: dict[str, Any], sent: list[tuple[int, str, str]]) -> dict[str, Any]:
        talk = '\n'.join((f'Q: {q}\nA: {a}' for _, q, a in sent))

        def bare(text: str) -> set[str]:
            return {w[:-1] if len(w) > 3 and w.endswith('s') and (not w.endswith('ss')) else w for w in re.findall('[a-z0-9]+', str(text).lower())}
        heard = set().union(*(bare(a) for _, _, a in sent)) if sent else set()
        for entry in _items(got.get('needs')):
            if not isinstance(entry, dict):
                continue
            need = str(entry.get('need') or '')
            prop, _, value = need.partition(':')
            found = re.match('\\s*(?:without|not|no)\\s+(.+)$', value, re.I)
            stray = bool(heard) and (not entry.get('points')) and bool(bare(value) - heard)
            if not (found or stray) or not prop.strip():
                continue
            ask = ('A shopper answered a shopping agent. A first reading took the answer as "' + need.strip() + '". Read the answer again, double negatives included: which value of the property "' + prop.strip() + '" does the shopper want? Return ONE JSON object and nothing else: {"value": "<the wanted value in the answer\'s own words>"}, or {"value": null} when the answer only turns a value away without naming one it wants.\n\n' + talk)
            models = [HEAVY, LIGHT] if self.cost + HEAVY_ROOM <= SPEND_HARD else [LIGHT]
            verdict = self.ask_json(ask, models, 300) or {}
            value_now = verdict.get('value') if isinstance(verdict.get('value'), str) else ''
            if value_now.strip() and (not re.match('\\s*(?:without|not|no)\\b', value_now, re.I)) and (found or bare(value_now) <= heard):
                entry['need'] = prop.strip() + ': ' + value_now.strip()
        return got

    @_soft(False)
    def quiet_reply(self, sent: list[tuple[int, str, str]]) -> bool:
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
        if stage == 'order':
            short = self.basket_short()
            if short:
                return (False, short[0].upper() + short[1:] + ', so nothing gets bought yet. Give every requested item its line first; end without a purchase only if your search showed that an item has no fitting listing.')
        steps = [p for p in self.process if p['when'] == stage]
        if not steps or self.finished or (not self.gate_due(stage)):
            return (True, '')
        if stage == 'order':
            back = self.keep_told()
            if back:
                self.gate_ok.add((stage, self.cart_mark() + f'#{self.version}'))
                return (True, back)
        ending = {self.roles.get('buy'), self.roles.get('refuse'), self.roles.get('cart')} - {None}
        tools = [f"- {t['function']['name']}: {t['function'].get('description', '')} | parameters: {_dump(t['function'].get('parameters') or {})}" for t in self.tools if t['function']['name'] not in ending]
        said: list[str] = []
        nudged = False
        first = self.total_step(stage, steps)
        if first:
            said.append(first)
        for _ in range(GATE_ROUNDS):
            prompt = GATE.replace('STAGE', 'place the order' if stage == 'order' else 'end without a purchase') + '\n\nREQUEST:\n' + self.request + '\n\nSTEPS DUE NOW:\n' + '\n'.join((f"- {p['step']}" for p in steps)) + '\n\nLEDGER:\n' + self.ledger() + '\n\nCART NOW: ' + self.cart_text() + '\n\nRECORD (messages and step calls so far):\n' + ('\n'.join((f'{i}. {line}' for i, line in enumerate(self.done_log, 1))) or '(nothing yet)') + ('\n\nSTORE NOTES SEEN:\n' + '\n'.join(self.notes[-4:]) if self.notes else '') + f"\n\nMESSAGES LEFT: {max(0, self.msg_limit - self.msg_used)}   STEPS LEFT: {self.left()} (the {('order' if stage == 'order' else 'ending')} itself takes one)" + '\n\nTOOLS:\n' + '\n'.join(tools)
            got = self.ask_json(prompt, [LIGHT] + ([HEAVY] if HEAVY in self.judges() else []), 3500)
            if got is None:
                break
            told: list[str] = []
            hold = ''
            if said:
                self.take_heard({'needs': got.get('needs')}, told)
                hold = str(got.get('hold') or '').strip()
            call = got.get('call') if isinstance(got.get('call'), dict) else None
            if told or hold:
                self.version += 1
                self.__dict__['o1_told_lines'] = None
                return (False, ('Before going on, Cairn did the steps the request asks for:\n' + '\n'.join(said) + '\n' if said else '') + ("The shopper's reply changes the task: " + '; '.join(told + ([hold] if hold else [])) + '. Fix the cart for it, then check out again.'))
            name = str((call or {}).get('tool') or '')
            shown = [e for e in _items(got.get('steps')) if isinstance(e, dict)]
            talk = stage == 'order' and any((p['messages'] > 0 for p in steps))
            lines = range(1, len(self.done_log) + 1)
            proof = {i for i in lines if not talk or (i <= len(self.done_steps) and self.done_steps[i - 1] > self.cart_at)}
            unproven = [e for e in shown if e.get('done') is not True or not any(((_count(n) or 0) in proof for n in _items(e.get('lines'))))]
            if not call and unproven and (not said) and (not nudged) and self.roles.get('ask') and (self.msg_used < self.msg_limit) and (self.left() >= 2):
                nudged = True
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
                if stage == 'order':
                    text = self.total_said(text)
                batch = self.send([(1, '', text)], 1)
                if not batch:
                    break
                self.gate_msgs += 1
                if stage == 'order':
                    self.note_told()
                said.append(f'Q: {text}\nA: {batch[0][2]}')
                continue
            reply = self.act(name, args)
            if reply is None:
                break
            seen = reply.get('observation')
            if name == self.roles.get('cart_view'):
                self.cart_view = seen
                self.cart_seen_at = self.step
            self.absorb(seen)
            self.done_log.append(f'step {self.step}: {name} {_dump(args)} -> {self.show(seen)[:300]} (cart then: {self.cart_mark()})')
            self.done_steps.append(self.step)
            said.append(f'{name} {_dump(args)} -> {self.show(seen)[:400]}')
        built = self.total_step(stage, steps)
        if built:
            said.append(built)
        return (True, 'Before going on, Cairn did the steps the request asks for:\n' + '\n'.join(said) if said else '')

    def spoken(self, observation: Any) -> str:
        if isinstance(observation, str):
            return observation
        found: list[str] = []

        def walk(node: Any, depth: int) -> None:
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
            if self.__dict__.get('u1_was') is None:
                self.u1_was = self.budget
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
            changed.append(f'dropped {target}')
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
        if got.get('price_moved') is True:
            changed.append('a price changed')
            if self.brief.get('pick') == 'cheapest':
                self.u1_due = True
                self.u1_price = True
                self.u1_items = set(self.__dict__.get('u1_items') or set()) | {0}
                self.u1_stale = set(self.__dict__.get('u1_stale') or set()) | set(self.capped)
        summary = str(got.get('summary') or '').strip()
        if self.brief.get('pick') == 'cheapest' and (drops or gone or self.note_sold or any((c.startswith('budget now') for c in changed))):
            self.wider_held = False
            self.cheaper_marks = set()
            if drops or any((c.startswith('budget now') for c in changed)):
                if drops or (isinstance(self.__dict__.get('u1_was'), (int, float)) and isinstance(self.budget, (int, float)) and (not isinstance(self.budget, bool)) and self.budget > self.u1_was):
                    self.wide_hunt = True
                self.u1_due = True
                self.u1_stale = set(self.__dict__.get('u1_stale') or set()) | set(self.capped)
                self.u1_items = set(self.__dict__.get('u1_items') or set()) | ({0} if any((c.startswith('budget now') for c in changed)) else {min(max(1, _count(e.get('item')) or 1), len(self.items)) for e in drops})
                self.u1_dropped = list(self.__dict__.get('u1_dropped') or []) + [c[8:].split(' ("')[0] for c in changed if c.startswith('dropped ')]
        if changed or summary:
            self.version += 1
            self.recent = []
            self.notes.append(summary or '; '.join(changed))
        return (summary + (' (' + '; '.join(changed) + ')' if changed else '')).strip()

    def needs_now(self) -> list[tuple[int, str]]:
        out = []
        for number, item in enumerate(self.items, 1):
            for need in item.musts + item.told:
                if need not in item.dropped:
                    out.append((number, need))
        out += [extra for extra in self.rule_needs() if extra not in out]
        return out

    def evidence(self, observation: Any) -> str:
        ids: list[str] = []

        def walk(node: Any, depth: int) -> None:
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
        cat_key, title = (self.category_key(), self.title_key())
        mine = {ident: self.line_item(ident, cat_key) for ident in ids[:12]}
        lines = []
        for ident in ids[:12]:
            block = _fact_block(self.full.get(ident) or {}) or {}
            parts = []
            for number, need in needs[:8]:
                prop, _, want = need.partition(':')
                prop = prop.strip()
                exact = [k for k in block if _stem(k) == _stem(prop)]
                hits = [f'{k}={str(v)[:80]}' + (' (holds every word of the wanted value: met)' if _holds_words(want, v) and (k in exact or not exact) else '') for k, v in block.items() if _names(_stem(prop), _stem(k))]
                hits = self.sent_hits(ident, need, hits)
                tag = f'(item {number}) ' if many else ''
                if hits:
                    parts.append(f'{tag}{prop} -> ' + ', '.join(hits[:3]))
                elif number == mine.get(ident):
                    note = self.stand_note(ident, number, need, title)
                    if note:
                        parts.append(tag + note)
            if parts:
                lines.append(f'{ident}: ' + '; '.join(parts))
        if not lines:
            return ''
        return "[evidence: keys whose names contain a requirement's property; one naming a different property (another part or aspect) decides nothing, and a key with another name may still hold the same property] " + ' | '.join(lines)

    def cart_text(self) -> str:
        if self.cart_view is not None and self.cart_seen_at >= self.cart_at:
            return _dump(_clip(self.cart_view, 300))[:3000]
        return "lines by Cairn's record of the cart calls (listing: units): " + _dump(self.cart_lines)

    def held_units(self, ident: str) -> int:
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
        if self.cart_view is not None and self.cart_seen_at >= self.cart_at:
            text = _dump(self.cart_view)
            return [i for i in self.rows if i in text]
        return list(self.cart_lines)

    def record_of(self, ident: str) -> str:
        record = self.full.get(ident) or self.rows.get(ident)
        return _dump(_clip(record, 400))[:3000] if record else '(no record seen)'

    def others(self, skip: list[str], limit: int=30) -> str:
        lines = []
        order = list(reversed(self.seen_order))
        if self.brief.get('pick') == 'cheapest':
            order.sort(key=lambda i: (i not in self.full, self.price_of(i) if self.price_of(i) is not None else float('inf')))
        for ident in order:
            if ident in skip or self.sold_out(ident):
                continue
            record = self.full.get(ident) or self.rows.get(ident)
            lines.append(_dump(_clip_end(record, 160))[:900])
            if len(lines) >= limit:
                break
        return '\n'.join(lines)

    def fit_index(self) -> dict[str, Any]:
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
            marks[ident]['tail'] = _tail_code(record)
            for part, codes in marks[ident]['also']:
                notes.setdefault(part, set()).update(codes)
        marks, notes = _fit_learned(self, marks, notes)
        self.fit_cached = (state, {'marks': marks, 'notes': notes})
        return self.fit_cached[1]

    def fit_set(self, ident: str, index: dict[str, Any]) -> set[str]:
        mark = index['marks'].get(ident) or {}
        found = set(mark.get('works') or [])
        for own in {mark.get('own'), mark.get('tail')} - {None, ''}:
            found |= index['notes'].get(own, set())
        return found

    def item_ids(self, number: int) -> list[str]:
        cat_key = self.category_key()
        item = self.items[number - 1]
        return [i for i in self.seen_order if cat_key and self.owns(item, str((self.rows.get(i) or {}).get(cat_key) or ''))]

    def link_system(self, part: int, main: int, index: dict[str, Any]) -> tuple[int, int, set[str]] | None:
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
        own = set((index['marks'].get(carried) or {}).get('fam') or []) & families
        named = set((index['marks'].get(namer) or {}).get('named') or []) & families
        if own and named and (not own & named) and own & self.link_told(namer, index):
            return None
        return bool(own & named) if own and named else None

    def link_faults(self, part: int, main: int, device: str, lines: list[str], index: dict[str, Any]) -> list[str]:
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

    def pair_fits(self, device: str, part: str, part_no: int, main_no: int, index: dict[str, Any]) -> bool:
        system = self.link_system(part_no, main_no, index)
        if system:
            carrier, _, families = system
            carried, namer = (part, device) if carrier == part_no else (device, part)
            return self.link_holds(carried, namer, families, index) is True
        codes = set((index['marks'].get(device) or {}).get('codes') or [])
        if not codes:
            return False
        barred = set((index['marks'].get(part) or {}).get('bars') or [])
        return any((_code_hit(p, c) for p in self.fit_set(part, index) for c in codes)) and not any((_code_hit(p, c) for p in barred for c in codes))

    def screened(self, ident: str, number: int) -> bool:
        if self.owned_misfit(ident, number):
            return False
        record = self.full.get(ident) or self.rows.get(ident) or {}
        block = _fact_block(self.full.get(ident) or {}) or {}
        text = _roots(' '.join((str(v) for v in record.values() if isinstance(v, (str, int, float)))) + ' ' + ' '.join((str(v) for v in block.values())))
        refs = {n for _, n in self.refs}
        others = set()
        for n, it in enumerate(self.items, 1):
            if n != number:
                others |= _roots(it.name)
        for owner, need in self.needs_now():
            prop, _, value = need.partition(':')
            value = value.strip()
            if owner == number and self.excluded(ident, need):
                return False
            if owner != number or need in refs or not value or re.search(CHEAP_LIMIT, value.lower()) or re.match('\\s*(?:not|no|without)\\b', value, re.I) or re.search('\\b(?:if|unless|when)\\b', value, re.I) or (_roots(value) & others):
                continue
            wanted = _roots(value)
            if not wanted:
                continue
            wanted = self.sent_wanted(ident, need, wanted)
            if re.search('[0-9]', value) and block:
                keys = [k for k in block if _names(_stem(prop), _stem(k))]
                if keys and not any((wanted <= _roots(str(block[k])) for k in keys)):
                    return False
                if keys:
                    continue
            if not wanted <= text and (not self.own_twins(number, need, ident)):
                return False
        return True

    @_soft('')
    def cheaper_set(self) -> str:
        if self.brief.get('pick') != 'cheapest' or not self.bound or self.set_tries >= 2 or self.rushed():
            return ''
        index = self.fit_index()
        cart = self.cart_ids()
        for part_no, main_no in self.bound:
            parts_of = [p for p, m in self.bound if m == main_no]
            devices = [i for i in cart if i in self.item_ids(main_no)]
            lines = {p: [i for i in cart if i in self.item_ids(p)] for p in parts_of}
            if len(devices) != 1 or any((len(v) != 1 for v in lines.values())):
                continue
            qty = lambda n: self.items[n - 1].qty
            price = lambda i: self.price_of(i) or 0
            now = price(devices[0]) * qty(main_no) + sum((price(v[0]) * qty(p) for p, v in lines.items()))
            best = None
            ok_parts = {p: sorted((i for i in self.item_ids(p) if self.buyable(i) and self.price_of(i) is not None and self.screened(i, p)), key=price) for p in parts_of}
            for device in sorted((i for i in self.item_ids(main_no) if self.buyable(i) and self.price_of(i) is not None), key=price):
                if self.clock() > LATE_STOP - 30 or price(device) * qty(main_no) >= (best[0] if best else now):
                    break
                if not self.screened(device, main_no):
                    continue
                pick = {}
                for p in parts_of:
                    first = next((i for i in ok_parts[p] if self.pair_fits(device, i, p, main_no, index)), None)
                    if first is None:
                        break
                    pick[p] = first
                if len(pick) != len(parts_of):
                    continue
                total = price(device) * qty(main_no) + sum((price(i) * qty(p) for p, i in pick.items()))
                if best is None or total < best[0]:
                    best = (total, device, pick)
            if not best or best[0] >= now:
                continue
            total, device, pick = best
            mark = (device,) + tuple(sorted(pick.values()))
            if mark in self.sets_tried:
                continue
            self.sets_tried.add(mark)
            self.set_tries += 1
            rest = [i for i in cart if i not in devices and all((i not in v for v in lines.values()))]
            planned = [device] + list(pick.values()) + rest
            spend = sum((price(i) * self.cart_lines.get(i, 1) for i in rest)) + total
            if isinstance(self.budget, (int, float)) and self.budget and spend > self.budget:
                continue
            self.fill_facts([i for i in planned if i not in self.full], self.tail() + 4)
            if not self.screened(device, main_no) or not all((self.screened(i, p) for p, i in pick.items())):
                continue
            self.check_cart(planned, SPEND_HARD, others=False)
            if not self.verdicts.get(self.check_key(planned)):
                continue
            want = {device: qty(main_no), **{i: qty(p) for p, i in pick.items()}, **{i: self.cart_lines.get(i, 1) for i in rest}}
            drop = [i for i in cart if i not in want]
            calls = self.cart_calls(want, drop)
            if not calls or len(calls) + self.tail() + 2 > self.left():
                continue
            done = []
            for args in calls:
                faults: list[str] = []
                args = _shape(args, self.schemas.get(self.roles.get('cart')), 'args', faults)
                if faults:
                    break
                reply = self.act(self.roles['cart'], args)
                if reply is None or self.finished:
                    break
                self.note_cart(self.roles['cart'], args)
                self.observe(self.roles['cart'], reply.get('observation'))
                done.append(_dump(args)[:100])
            return f'Cairn replaced the {self.items[main_no - 1].name} set with a cheaper one that fits ({device} with ' + ', '.join(pick.values()) + f'; {total:g} against {now:g}), which the checkout judge passed.'
        return ''

    def fit_faults(self) -> list[str]:
        self.fit_pointers()
        faults = self.owned_faults()
        if not self.bound:
            return faults
        index = self.fit_index()
        cart = self.cart_ids()
        for part, main in self.bound:
            devices = [i for i in cart if i in self.item_ids(main)]
            parts = [i for i in cart if i in self.item_ids(part)]
            if len(devices) != 1 or not parts:
                continue
            linked = self.link_faults(part, main, devices[0], parts, index)
            if linked:
                faults += linked
                continue
            if self.link_system(part, main, index):
                continue
            codes = set(index['marks'].get(devices[0], {}).get('codes') or [])
            if not codes:
                continue
            barred = lambda i: set(index['marks'].get(i, {}).get('bars') or [])
            covers = lambda i: any((_code_hit(p, c) for p in self.fit_set(i, index) for c in codes)) and not any((_code_hit(p, c) for p in barred(i) for c in codes))
            for line in parts:
                fits = self.fit_set(line, index)
                if fits and (not covers(line)) and (index['marks'].get(line) or {}).get('sure', True):
                    good = [i for i in self.item_ids(part) if covers(i) and (not self.sold_out(i)) and (i not in cart)][:4]
                    faults.append(f"{line} ({self.items[part - 1].name}) works with {', '.join(sorted(fits)[:4])}, not with {devices[0]} ({', '.join(sorted(codes))})" + (f"; seen parts of that kind that work with it: {', '.join(good)}" if good else '; no seen part of that kind works with it, so look for one or switch the device: ' + self.fit_plan(short=True)))
        return faults

    def fit_plan(self, short: bool=False) -> str:
        owned = self.owned_plan()
        if not self.bound:
            return owned
        index = self.fit_index()
        lines = [owned] if owned else []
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
            sets = self.cheapest_sets(main, parts, index) if self.brief.get('pick') == 'cheapest' else self.kit_sets(main, parts, index)
            if sets:
                lines.append(sets)
        if not lines:
            return ''
        return ' | '.join(lines) if short else "[fit plan: a device fits a part when the part's text names the device's model code or another name it is sold as, or when the device's text names the series of the part's code; try one search of a code or series with the item's words, and if it finds nothing list the device's category and read the codes on its rows] " + ' | '.join(lines)

    @_soft('')
    def cheapest_sets(self, main: int, parts: list[int], index: dict[str, Any]) -> str:
        options = []
        systems = {part: self.link_system(part, main, index) for part in parts}
        shelves = {part: sorted(((self.price_of(i), i, self.fit_set(i, index), index['marks'].get(i, {}).get('bars') or []) for i in self.item_ids(part) if self.price_of(i) is not None and self.buyable(i)), key=lambda o: (o[0], o[1])) for part in parts}
        for device in self.item_ids(main):
            codes = index['marks'].get(device, {}).get('codes') or []
            price = self.price_of(device)
            if not (codes or (index['marks'].get(device, {}).get('named'))) or price is None or not self.buyable(device):
                continue
            total = price * self.items[main - 1].qty
            picks = [device]
            for part in parts:
                system = systems[part]
                fitting = next((i for _, i, fits, bars in shelves[part] if (any((_code_hit(p, c) for p in fits for c in codes)) and not any((_code_hit(p, c) for p in bars for c in codes))) or (system and system[0] == part and self.link_holds(i, device, system[2], index) is True)), None)
                if not fitting:
                    picks = []
                    break
                picks.append(fitting)
                total += (self.price_of(fitting) or 0.0) * self.items[part - 1].qty
            if picks:
                options.append((total, picks))
        options.sort(key=lambda o: o[0])
        if not options:
            return ''
        return 'lowest whole sets seen, requirements not yet checked: ' + '; '.join((f"{' + '.join(p)} = {t:g}" for t, p in options[:SET_SHOWN]))

    def missing_items(self) -> list[int]:
        cat_key = self.category_key()
        ids = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        if not cat_key or len(ids) >= len(self.items):
            return []
        labels = [str(r.get(cat_key) or '') for r in self.rows.values()]
        held = [str((self.rows.get(i) or {}).get(cat_key) or '') for i in ids]
        return [n for n, item in enumerate(self.items, 1) if any((self.owns(item, label) for label in labels)) and (not any((self.owns(item, label) for label in held)))]

    def states_needs(self, ident: str, number: int) -> bool:
        block = _fact_block(self.full.get(ident) or {}) or {}
        for owner, need in self.needs_now():
            if owner != number:
                continue
            prop, _, value = need.partition(':')
            split = lambda text: set(re.sub('[,/;|]', ' ', _words(text)).split())
            words = split(value)
            if not words:
                return False
            if not any((_names(_spelled(prop), _spelled(k)) and words <= split(str(v)) for k, v in block.items())):
                return False
        return True

    def fill_short_cart(self) -> bool:
        cart = self.roles.get('cart') or ''
        bound = {n for pair in self.bound for n in pair}
        for number in self.missing_items():
            item = self.items[number - 1]
            fits = [i for i in self.item_ids(number) if i in self.full and i not in self.cart_lines and self.buyable(i) and self.price_of(i) is not None and self.states_needs(i, number)]
            fits.sort(key=lambda i: self.price_of(i) or 0.0)
            fits = [i for i in fits if not self.over_cap(i, number)]
            pick = fits[0] if fits and number not in bound else None
            if pick and isinstance(self.budget, (int, float)):
                held = sum(((self.price_of(i) or 0.0) * (self.held_units(i) or 0) for i in self.cart_ids()))
                cost = (self.price_of(pick) or 0.0) * (1 if self.brief.get('budget_scope') == 'each' else item.qty)
                if cost + (0.0 if self.brief.get('budget_scope') == 'each' else held) > self.budget + 1e-09:
                    pick = None
            calls = self.cart_calls({**{i: self.cart_lines[i] for i in self.cart_ids() if i in self.cart_lines}, pick: item.qty}, []) if pick else None
            if not calls or len(calls) + 1 > self.left():
                return False
            for args in calls:
                faults: list[str] = []
                args = _shape(args, self.schemas.get(cart), 'args', faults)
                if faults or self.act(cart, args) is None:
                    return False
                self.note_cart(cart, args)
        return True

    def part_shelves(self) -> None:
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
                item.shelf = own[0]
                moved = True
        if moved:
            self.owners_seen = {}
            self.fit_cached = None

    def fuller_label(self, number: int, label: str) -> str:
        cat_key = self.category_key()
        mine = _roots(self.items[number - 1].name)
        if len(mine) < 2 or mine <= _roots(label) or not cat_key or (self.items[number - 1].shelf and _roots(label) == _roots(self.items[number - 1].shelf)):
            return ''
        return next((seen for seen in sorted({str(r.get(cat_key) or '') for r in self.rows.values()}) if seen and mine <= _roots(seen)), '')

    def named_label(self, number: int, label: str) -> str:
        item = self.items[number - 1]
        cat_key = self.category_key()
        wanted = _words(item.shelf or '')
        if not wanted or not cat_key or _words(label) == wanted:
            return ''
        here = next((str(r.get(cat_key)) for r in self.rows.values() if _words(str(r.get(cat_key) or '')) == wanted), '')
        return here

    @_soft(None)
    def settle_reading(self, brief: dict[str, Any], became: dict[int, int]) -> None:
        entries = [e for e in _items(brief.get('items')) if isinstance(e, dict)]
        for old, entry in enumerate(entries, 1):
            cap = entry.get('unit_cap')
            if isinstance(cap, str) and re.fullmatch('\\s*\\d+(\\.\\d+)?\\s*', cap):
                cap = float(cap)
            number = became.get(old) or 0
            if 1 <= number <= len(self.items) and isinstance(cap, (int, float)) and (not isinstance(cap, bool)) and (cap > 0):
                item = self.items[number - 1]
                item.cap = float(cap) if item.cap is None else min(item.cap, float(cap))
        for item in self.items:
            for at, must in enumerate(item.musts):
                prop, _, value = must.partition(':')
                barred = _barred(value)
                said = re.search('\\bno[n]?[\\s-]+' + re.escape(barred[0]) + '(?!\\w)', self.request, re.I) if len(barred) == 1 and (not any((must == need for _, need in self.refs))) else None
                if said:
                    item.musts[at] = f'{prop}: {said.group(0).lower()}'
        caps = {item.cap for item in self.items}
        if self.budget is None and len(caps) == 1 and None not in caps:
            self.budget = caps.pop()
            brief['budget_scope'] = 'each'
        rules: list[dict[str, Any]] = []
        for entry in _items(brief.get('linked_rules')):
            if not isinstance(entry, dict):
                continue
            first, then = (became.get(_count(entry.get('if_item')) or 0) or 0, became.get(_count(entry.get('then_item')) or 0) or 0)
            values = [part.strip() for v in _items(entry.get('if_values')) if isinstance(v, (str, int, float)) for part in re.split('\\s+or\\s+', str(v)) if part.strip()]
            prop, need, value = (str(entry.get('if_property') or '').strip(), str(entry.get('then_property') or '').strip(), str(entry.get('then_value') or '').strip())
            if not (1 <= first <= len(self.items) and 1 <= then <= len(self.items)) or first == then or not values or not prop or not need or not value:
                continue
            rules.append({'if_item': first, 'if_property': prop, 'if_values': values, 'negated': 'not' in str(entry.get('holds_when') or '').lower().split(), 'then_item': then, 'then_property': need, 'then_value': value})
        sentences = [s for s in re.split('(?<=[.!?;])\\s+', self.request) if s.strip()]
        gone: list[str] = []
        for rule in rules:
            giver, taker = (self.items[rule['if_item'] - 1], self.items[rule['then_item'] - 1])
            gone += [m for m in taker.musts if _same_prop(m.partition(':')[0], rule['then_property']) and _voiced(rule['then_value'], m.partition(':')[2])]
            for must in giver.musts:
                told = [v for v in rule['if_values'] if _same_prop(must.partition(':')[0], rule['if_property']) and _voiced(v, must.partition(':')[2])]
                if told and not any((_voiced(told[0], s) and (not _voiced(rule['then_value'], s)) for s in sentences)):
                    gone.append(must)
            giver.musts = [m for m in giver.musts if m not in gone]
            taker.musts = [m for m in taker.musts if m not in gone]
        self.refs = [(n, need) for n, need in self.refs if need not in gone]
        tied = {n for pair in self.bound for n in pair} | {n for rule in rules for n in (rule['if_item'], rule['then_item'])}
        doubt = [n for n, item in enumerate(self.items, 1) if n not in tied and item.cap is None and _roots(item.name) and (self.named_aside(n) or self.named_as_property(n))]
        drop: list[int] = []
        if doubt and len(self.items) > 1 and (not self.no_credit):
            prompt = ASIDE + '\n\nREQUEST:\n' + self.request + '\n\nPRODUCTS READ AS ITEMS:\n' + '\n'.join((item.name for item in self.items)) + '\n\nPRODUCTS IN DOUBT:\n' + '\n'.join((self.items[n - 1].name for n in doubt))
            got = self.ask_json(prompt, [LIGHT], 800) or {}
            named = {_words(str(x)) for x in _items(got.get('not_bought'))}
            drop = [n for n in doubt if _words(self.items[n - 1].name) in named]
        if drop and len(drop) < len(self.items):
            keep = [n for n in range(1, len(self.items) + 1) if n not in drop]
            moved = {old: new for new, old in enumerate(keep, 1)}
            heir = {n: max([k for k in keep if k < n] or keep[:1]) for n in drop}
            for n in drop:
                taker = self.items[heir[n] - 1]
                taker.musts += [m for m in self.items[n - 1].musts if m not in taker.musts]
            self.items = [self.items[n - 1] for n in keep]
            self.bound = [(moved[p], moved[m]) for p, m in self.bound if p in moved and m in moved]
            self.refs = [(moved[n] if n in moved else moved[heir[n]], need) for n, need in self.refs if n in moved or n in heir]
            rules = [{**rule, 'if_item': moved[rule['if_item']], 'then_item': moved[rule['then_item']]} for rule in rules if rule['if_item'] in moved and rule['then_item'] in moved]
            self.owners_seen = {}
        self.__dict__['linked_rules'] = rules

    @_soft(False)
    def named_aside(self, number: int) -> bool:
        item = self.items[number - 1]
        return not item.musts and any((m != number and _roots(item.name) <= _roots(need) for m, need in self.refs))

    @_soft(False)
    def named_as_property(self, number: int) -> bool:
        item = self.items[number - 1]
        name = _roots(item.name)
        asked = [_roots(need.partition(':')[0]) for _, need in self.refs]
        return any((prop and prop <= name for prop in asked)) and all((_roots(m.partition(':')[0]) <= name for m in item.musts))

    @_soft(None)
    def line_cap(self, number: int) -> float | None:
        item = self.items[number - 1] if 1 <= number <= len(self.items) else None
        if item is not None and item.cap is not None:
            return item.cap
        if self.brief.get('budget_scope') == 'each' and isinstance(self.budget, (int, float)) and (not isinstance(self.budget, bool)):
            return float(self.budget)
        return None

    @_soft(False)
    def over_cap(self, ident: str, number: int) -> bool:
        cap, price = (self.line_cap(number), self.price_of(ident))
        return cap is not None and price is not None and (cap + 1e-09 < price <= 10 * cap)

    @_soft(0)
    def line_item(self, ident: str, cat_key: str | None=None) -> int:
        cat_key = cat_key or self.category_key()
        if not cat_key:
            return 0
        return self.owner_of(str((self.rows.get(ident) or self.full.get(ident) or {}).get(cat_key) or ''))

    @_soft(list)
    def own_keys(self, ident: str, prop: str) -> list[str]:
        block = _fact_block(self.full.get(ident) or {}) or {}
        return [k for k in block if _names(_stem(prop), _stem(k))]

    @_soft(list)
    def carriers(self, ident: str, number: int, prop: str) -> list[str]:
        if not 1 <= number <= len(self.items):
            return []
        memo = self.__dict__.setdefault('carrier_memo', {})
        mark = (number, _stem(prop), len(self.full), len(self.seen_order), len(self.adopted), self.items[number - 1].shelf)
        if mark not in memo:
            memo[mark] = [i for i in self.item_ids(number) if i in self.full and self.own_keys(i, prop)]
        return [i for i in memo[mark] if i != ident]

    @_soft(list)
    def staters(self, ident: str, number: int, need: str) -> list[str]:
        prop, _, value = need.partition(':')
        return [i for i in self.carriers(ident, number, prop) if self.buyable(i) and any((_voiced(value, (_fact_block(self.full.get(i) or {}) or {}).get(k)) for k in self.own_keys(i, prop)))]

    @_soft(('', '', ''))
    def said_in(self, ident: str, need: str, title: str | None=None) -> tuple[str, str, str]:
        prop, _, value = need.partition(':')
        record = self.full.get(ident) or {}
        block = _fact_block(record) or {}
        title = title or self.title_key()
        name = _roots(prop)
        plain = [(k, v) for k, v in record.items() if k != title and isinstance(v, (str, int, float)) and (not isinstance(v, bool))]
        short = [(k, v) for k, v in plain if len(str(v)) <= 40]
        glued = _squeezed(prop)
        for key, text in list(block.items()) + short:
            if (name & _roots(key) or (glued and glued in _squeezed(key))) and _voiced(value, text):
                return ('own', _words(key), str(text)[:60])
        for key, text in short:
            if _voiced(value, text):
                return ('field', _words(key), str(text)[:60])
        for key, text in block.items():
            if _voiced(value, text):
                return ('attr', f'attribute "{_words(key)}"', str(text)[:60])
        if title and _voiced(value, record.get(title) or ''):
            return ('title', 'title', '')
        for key, text in plain:
            if len(str(text)) > 40 and _voiced(value, text):
                return ('text', _words(key), _cut_out(str(text), value))
        return ('', '', '')

    @_soft(('', ''))
    def plain_need(self, need: str) -> tuple[str, str]:
        prop, _, value = need.partition(':')
        prop, value = (prop.strip(), value.strip())
        if not prop or not value or any((need == n for _, n in self.refs)) or re.search(OPEN_NOT, value, re.I):
            return ('', '')
        return (prop, value)

    @_soft('')
    def stand_note(self, ident: str, number: int, need: str, title: str | None=None) -> str:
        prop, value = self.plain_need(need)
        if not prop or ident not in self.full or self.own_keys(ident, prop):
            return ''
        where, place, quote = self.said_in(ident, need, title)
        if where not in ('attr', 'title', 'text'):
            return ''
        others = self.ranked_out(ident, number, need, self.staters(ident, number, need))
        if others:
            return f"{prop}: no attribute of {ident} names it and '{value}' stands only in its {place}" + (f" ('{quote}')" if quote else '') + f", while {len(others)} other listing(s) of this kind read so far state it in an attribute named for it ({', '.join(others[:2])})"
        if where == 'text':
            return f"{prop}: no attribute of {ident} names it; its {place} says '{quote}'"
        return ''

    @_soft(list)
    def stand_notes(self, ids: list[str]) -> list[str]:
        cat_key, title = (self.category_key(), self.title_key())
        needs = self.needs_now()
        notes: list[str] = []
        for ident in ids:
            number = self.line_item(ident, cat_key) if ident in self.full else 0
            for n, need in needs if number else []:
                note = self.stand_note(ident, number, need, title) if n == number else ''
                if note:
                    notes.append(f'{ident}: {note}')
            if len(notes) >= 12:
                break
        return notes[:12]

    @_soft('')
    def stand_text(self, ids: list[str]) -> str:
        notes = self.stand_notes(ids)
        return '\n\nWHERE A VALUE STANDS OUTSIDE AN ATTRIBUTE NAMED FOR ITS PROPERTY (derived from every listing read so far):\n' + '\n'.join(notes) if notes else ''

    @_soft(None)
    def excluded(self, ident: str, need: str) -> bool | None:
        prop, _, value = need.partition(':')
        barred = _barred(value)
        if not barred or not prop.strip() or any((need == n for _, n in self.refs)):
            return None
        block = _fact_block(self.full.get(ident) or {}) or {}
        keys = self.own_keys(ident, prop)
        keys = [k for k in keys if _stem(k) == _stem(prop)] or keys
        if not keys:
            return None
        parts = [_stem(part) for k in keys for part in re.split('[,;/|]', str(block[k]))]
        return any((_stem(o) and _stem(o) == part for o in barred for part in parts))

    @_soft(list)
    def rule_lines(self, number: int) -> list[str]:
        cat_key = self.category_key()
        if not cat_key or not 1 <= number <= len(self.items):
            return []
        item = self.items[number - 1]
        return [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0 and (not self.sold_out(i)) and self.owns(item, str((self.rows.get(i) or {}).get(cat_key) or ''))]

    @_soft(list)
    def links_now(self) -> list[tuple[dict[str, Any], str, str]]:
        out: list[tuple[dict[str, Any], str, str]] = []
        for rule in self.__dict__.get('linked_rules') or []:
            if not (1 <= rule['if_item'] <= len(self.items) and 1 <= rule['then_item'] <= len(self.items)):
                continue
            lines = self.rule_lines(rule['if_item'])
            verdicts: list[bool | None] = []
            shown = f"item {rule['if_item']} ({self.items[rule['if_item'] - 1].name}) has no line in the cart yet"
            for line in lines:
                block = _fact_block(self.full.get(line) or {}) or {}
                keys = self.own_keys(line, rule['if_property'])
                keys = [k for k in keys if _stem(k) == _stem(rule['if_property'])] or keys
                if not keys:
                    verdicts.append(None)
                    shown = f"the cart line {line} shows no {rule['if_property']} attribute" + ('' if line in self.full else ' (its page is not read yet)')
                    continue
                parts = [part for k in keys for part in re.split('[,;/|]', str(block[k]))]
                hit = any((_voiced(v, part) for v in rule['if_values'] for part in parts))
                verdicts.append(hit != rule['negated'])
                shown = f'the cart line {line} states {_words(keys[0])}={str(block[keys[0]])[:60]}'
            state = 'open' if not verdicts or None in verdicts or len(set(verdicts)) != 1 else 'in force' if verdicts[0] else 'not in force'
            out.append((rule, state, shown))
        return out

    @_soft(list)
    def rule_needs(self) -> list[tuple[int, str]]:
        out = []
        for rule, state, _ in self.links_now():
            need = f"{rule['then_property']}: {rule['then_value']}"
            if state == 'in force' and need not in self.items[rule['then_item'] - 1].dropped:
                out.append((rule['then_item'], need))
        return out

    @_soft(list)
    def rule_text(self, number: int) -> list[str]:
        out = []
        for rule, state, shown in self.links_now():
            if rule['then_item'] != number:
                continue
            first = self.items[rule['if_item'] - 1]
            link = 'only while' if not rule['negated'] else 'unless'
            now = {'in force': 'IN FORCE now', 'not in force': 'NOT in force now', 'open': 'not decided yet'}[state]
            out.append(f"{rule['then_property']}: {rule['then_value']}, {link} the {rule['if_property']} of item {rule['if_item']} ({first.name}) is {' or '.join(rule['if_values'])} [{now}: {shown}; it is judged again whenever that line changes]")
        return out

    @_soft(list)
    def extra_needs(self, number: int) -> list[str]:
        item = self.items[number - 1]
        out = self.rule_text(number)
        if item.cap is not None:
            out.append(f"price of one unit: at most {item.cap:g} {self.brief.get('budget_unit') or ''}".strip())
        return out

    @_soft(list)
    def rule_faults(self) -> list[str]:
        faults = []
        for rule, state, shown in self.links_now():
            if state != 'in force' or re.search(OPEN_NOT, rule['then_value'], re.I):
                continue
            item = self.items[rule['then_item'] - 1]
            for line in self.rule_lines(rule['then_item']):
                block = _fact_block(self.full.get(line) or {}) or {}
                keys = self.own_keys(line, rule['then_property'])
                keys = [k for k in keys if _stem(k) == _stem(rule['then_property'])] or keys
                if keys and not any((_voiced(rule['then_value'], part) for k in keys for part in re.split('[,;/|]', str(block[k])))):
                    faults.append(f"{line} states {_words(keys[0])}={str(block[keys[0]])[:60]}, but the {rule['then_property']} of item {rule['then_item']} ({item.name}) must be {rule['then_value']} because {shown}: change either line so that the rule holds")
        return faults

    @_soft(list)
    def fact_faults(self, ids: list[str], owner: dict[str, list[int]]) -> list[str]:
        if self.left() <= self.tail() + 3:
            return []
        held = self.__dict__.setdefault('fact_held', set())
        title = self.title_key()
        needs = self.needs_now()
        faults = []
        costs = [self.price_of(i) for i in ids]
        whole = isinstance(self.budget, (int, float)) and (not isinstance(self.budget, bool)) and self.brief.get('budget_scope') != 'each' and all((p is not None for p in costs))
        spent = sum((p * (self.held_units(i) or 0) for i, p in zip(ids, costs))) if whole else 0.0
        for line in ids:
            if line in held or line in self.free_held or line not in self.full or len(owner.get(line) or []) != 1:
                continue
            number = owner[line][0]
            units = self.held_units(line) or 1
            room = self.budget - spent + (self.price_of(line) or 0.0) * units if whole else None
            for n, need in needs:
                prop, value = self.plain_need(need) if n == number else ('', '')
                if not prop or self.own_keys(line, prop):
                    continue
                where, place, _ = self.said_in(line, need, title)
                if where == 'own' and self.carriers(line, number, prop) and (not self.staters(line, number, need)) and self.fact_look(line, number, need):
                    where, place = ('attr', f'attribute "{place}"')
                others = self.carriers(line, number, prop) if where in ('attr', 'title', 'text') else []
                if not others:
                    continue
                stating = [i for i in self.ranked_out(line, number, need, self.staters(line, number, need)) if i not in ids and (not self.over_cap(i, number)) and (room is None or (self.price_of(i) or 0.0) * units <= room + 1e-09)]
                stating.sort(key=lambda i: (self.price_of(i) is None, self.price_of(i) or 0.0))
                if not stating and self.staters(line, number, need) and (not self.ranked_out(line, number, need, self.staters(line, number, need))):
                    continue
                if not stating and any((_voiced(value, text) for _, args in self.read_args.values() for text in args.values() if isinstance(text, str))):
                    if not self.fact_look(line, number, need):
                        continue
                    stating = [i for i in self.ranked_out(line, number, need, self.staters(line, number, need)) if i not in ids and (not self.over_cap(i, number)) and (room is None or (self.price_of(i) or 0.0) * units <= room + 1e-09)]
                    stating.sort(key=lambda i: (self.price_of(i) is None, self.price_of(i) or 0.0))
                    if not stating:
                        continue
                if not stating and self.brief.get('pick') in ('cheapest', 'most', 'least'):
                    continue
                held.add(line)
                advice = f"{', '.join(stating[:3])} (read, cheapest first) state it there: swap {line} for the first of them that meets every requirement" if stating else f"search that kind for '{value}' and take a listing whose {prop} attribute states it"
                faults.append(f"{line} says '{value}' only in its {place} and has no {prop} attribute, while other listings of that kind carry one: '{need}' is in doubt on that line; {advice}, and keep {line} only if no such listing meets everything")
                break
        return faults

    @_soft(list)
    def need_faults(self, ids: list[str], owner: dict[str, list[int]]) -> list[str]:
        faults: list[str] = []
        each = self.brief.get('budget_scope') == 'each' and isinstance(self.budget, (int, float))
        needs = self.needs_now()
        for line in ids:
            if len(owner.get(line) or []) != 1:
                continue
            number = owner[line][0]
            item = self.items[number - 1]
            price = self.price_of(line)
            if item.cap is not None and price is not None and (item.cap + 1e-09 < price <= 10 * item.cap) and (not (each and self.budget <= item.cap)):
                faults.append(f'{line} costs {price:g} a unit, over the {item.cap:g} limit for one unit of item {number} ({item.name})')
            for n, need in needs:
                if n == number and self.excluded(line, need):
                    key = ([k for k in self.own_keys(line, need.partition(':')[0]) if _stem(k) == _stem(need.partition(':')[0])] or self.own_keys(line, need.partition(':')[0]))[0]
                    faults.append(f"{line} states {_words(key)}={str((_fact_block(self.full.get(line) or {}) or {}).get(key))[:60]}, which the requirement '{need}' of item {number} ({item.name}) rules out: replace that line")
        return faults + self.rule_faults() + self.fact_faults(ids, owner)

    @_soft(None)
    def adopt_rows(self) -> None:
        if not self.read_args or all((item.shelf.strip() for item in self.items)):
            return
        cat_key = self.category_key()
        if not cat_key:
            return
        labels = {str(row.get(cat_key) or '') for row in self.rows.values()} - {''}
        nouns = {n: _roots(item.name if len(item.name.split()) <= 3 else ' '.join(item.name.split()[-2:])) for n, item in enumerate(self.items, 1)}
        picks: dict[int, str] = {}
        for number, item in enumerate(self.items, 1):
            if item.shelf.strip() or not nouns[number] or any((self.owns(item, label) for label in labels)):
                continue
            votes: dict[str, int] = {}
            for mark, (_, args) in self.read_args.items():
                asked = [_roots(v) for v in args.values() if isinstance(v, str)]
                if not any((nouns[number] <= words for words in asked)) or any((other != number and nouns[other] and nouns[other] <= words and (not nouns[other] <= nouns[number]) for other in nouns for words in asked)):
                    continue
                for _, row in self.records_in(self.read_calls.get(mark)):
                    label = str(row.get(cat_key) or '')
                    if label:
                        votes[label] = votes.get(label, 0) + 1
            best = max(votes, key=lambda label: votes[label], default='')
            if best and votes[best] >= 2 and votes[best] * 2 > sum(votes.values()) and (not self.owner_of(best)):
                picks[number] = best
        for number, best in picks.items():
            if list(picks.values()).count(best) == 1:
                self.adopted[best] = number
                self.fit_cached = None

    def line_faults(self) -> list[str]:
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
        groups: dict[str, list[str]] = {}
        for i in ids:
            if label[i]:
                groups.setdefault(label[i], []).append(i)
        for shelf, same in groups.items():
            single = len({tuple(owner[i]) for i in same}) == 1 and len(owner[same[0]]) == 1
            if len(same) > 1 and not single:
                faults.append(f"{', '.join(same)} are all from {shelf}; the request names one product there: keep one line at the count asked for")
        if len(known) == len(self.items):
            for i in ids:
                if not owner[i]:
                    faults.append(f"{i} ({label[i] or 'unknown kind'}) is not a kind the shopper asked for: take it out")
        faults += self.need_faults(ids, owner)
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
        name = self.roles.get('cart') or ''
        schema = self.schemas.get(name) or {}
        props = schema.get('properties') or {}
        texts = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and ('enum' not in v)]
        target = next((k for t, k in sorted(self.id_args) if t == name and k in texts), None) or next((k for k in schema.get('required') or [] if k in texts), None) or (texts[0] if len(texts) == 1 else None)
        count = next((k for k, v in props.items() if isinstance(v, dict) and 'integer' in _kinds(v)), None)
        mode = next((k for k, v in props.items() if isinstance(v, dict) and isinstance(v.get('enum'), list) and (len(v['enum']) >= 2)), None)
        if not name or not target or (not count):
            return []
        calls: list[dict[str, Any]] = []
        for ident, have, want in wrong:
            if self.cart_sets(name):
                calls.append({target: ident, **({mode: self.cart_option(props[mode]['enum'], False)} if mode else {}), count: want})
            elif mode:
                options = [str(o) for o in props[mode]['enum']]
                off = str(self.cart_option(props[mode]['enum'], True)) if self.__dict__.get('cart_modes') else next((o for o in options if re.search('remov|delet|drop|clear|take', o, re.I)), options[1])
                on = next((o for o in options if o != off), options[0])
                calls += [{target: ident, mode: off, count: have}, {target: ident, mode: on, count: want}]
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
        return done

    def check_key(self, ids: list[str]) -> str:
        return '|'.join(sorted(ids)) + f'#{self.version}'

    def check_cart(self, ids: list[str] | None=None, limit: float=SPEND_SOFT, others: bool=True) -> str:
        lead = ids is not None
        ids = ids if lead else self.cart_ids()
        key = self.check_key(ids)
        if key in self.checked or not self.judges(limit) or (not ids):
            return ''
        self.checked.add(key)
        prompt = CHECK + '\n\nREQUEST:\n' + self.request + '\n\nREQUIREMENTS IN FORCE:\n' + self.ledger()
        if lead:
            quantity = '; '.join((f'item {n}: quantity {it.qty}' for n, it in enumerate(self.items, 1)))
            prompt += '\n\nCART (planned, judge these listings as if they were carted at the requested quantities: ' + quantity + '):\n' + ', '.join(ids)
        else:
            prompt += '\n\nCART:\n' + self.cart_text()
        prompt += "\n\nRECORDS OF THE CART'S LISTINGS:\n" + '\n'.join((f'{i}: ' + ('SOLD OUT (the store says it can no longer be bought). ' if self.sold_out(i) else '') + self.record_of(i) for i in ids))
        prompt += self.stand_text(ids)
        prompt += self.fit_joined(ids)
        if others and self.brief.get('pick') in ('cheapest', 'most', 'least'):
            prompt += '\n\nOTHER LISTINGS SEEN (newest first):\n' + self.others(ids, 15)
        judges = self.judges(limit)
        got = None
        if len(judges) > 1 and not lead and not self.audited and self.brief.get('pick') not in ('cheapest', 'most', 'least'):
            got = self.ask_json(prompt, [LIGHT], 3000)
            if got:
                judges = [HEAVY] if got.get('ok') is False and HEAVY in self.judges(limit) else []
        if judges and not self.no_credit:
            got = self.ask_json(prompt, judges, 3000) or got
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
        live = {need for _, need in self.needs_now()}
        if self.refuse_trailed or self.left() < TRAIL_ROOM or self.clock() > HUNT_BY or not any((need in live and need not in self.ref_values for _, need in self.refs)):
            return ''
        self.refuse_trailed = True
        text, _ = self.trail(HUNT_BY)
        return text + 'Search for those values now and buy what fits; end without a purchase only if nothing does.' if text else ''

    def early_trail(self) -> str:
        live = {need for _, need in self.needs_now()}
        if self.left() < TRAIL_ROOM or self.clock() > HUNT_BY or not any((need in live and need not in self.ref_values for _, need in self.refs)):
            return ''
        self.early_done = True
        kept = (self.trails, self.trail_blocks)
        self.trails, self.trail_room = 0, EARLY_TRAILS
        try:
            text, _ = self.trail(HUNT_BY)
        finally:
            (self.trails, self.trail_blocks), self.trail_room = kept, None
        return text

    def page_read(self, ident: str) -> bool:
        page = self.roles.get('offer')
        return ident in self.opened and (not page or not self.single_target(page) or page in self.views.get(ident, ()))

    def trail(self, stop: float | None=None) -> tuple[str, bool]:
        live = {need for _, need in self.needs_now()}
        pending = [need for _, need in self.refs if need in live and need not in self.ref_values]
        tool = self.roles.get('offer') or self.roles.get('open')
        target = self.single_target(tool)
        seen: list[str] = []
        lost: list[str] = []
        pending += self.sent_refs(pending)
        ran = self.__dict__.get('trail_runs', 0)
        while pending and self.trails < self.trail_cap() and (self.cost < SPEND_HARD) and (stop is None or self.clock() <= stop):
            self.trails += 1
            self.__dict__['trail_runs'] = self.__dict__.get('trail_runs', 0) + 1
            self.__dict__['trail_extra'] = self.__dict__.get('trail_extra', 0) + (self.trails > self.trail_base())
            tool, target = self.chain_page(tool, target)
            records = []
            for ident in reversed(self.seen_order):
                record = self.full.get(ident) or self.rows.get(ident) if self.page_read(ident) else None
                if record and len(records) < 45:
                    silent = [n.partition(':')[0].strip() for n, ids_ in self.silent.items() if ident in ids_]
                    marks = (f'[gives no {silent[0]}: not the listing] ' if silent else '') + (f'[{self.not_link[ident]}: not the listing a chain describes] ' if ident in self.not_link else '')
                    records.append('OPENED ' + marks + _note_clip(record, self.row_keys, (self.id_key, self.title_key())))
            for ident in reversed(self.seen_order):
                if len(records) >= 60:
                    break
                if not self.page_read(ident) or not (self.full.get(ident) or self.rows.get(ident)):
                    records.append('ROW ' + (_dump(_clip(self.full[ident], 120))[:700] if ident in self.full else _dump(_clip(self.rows.get(ident), 80))[:300]))
            prompt = TRAIL + '\n\nREQUIREMENTS WITH A VALUE ON ANOTHER LISTING:\n' + '\n'.join(pending)
            prompt += '\n\nRECORDS (newest first):\n' + '\n'.join(records)
            got = self.ask_json(prompt, [LIGHT] + ([HEAVY] if self.cost + HEAVY_ROOM <= SPEND_HARD else []), 4500) or {}
            self.trail_got = _clip(got, 150)
            reach: list[str] = []
            lost = []
            gaps: list[tuple[str, str]] = []
            walks: list[dict[str, Any]] = []
            for chain in _items(got.get('chains')):
                if not isinstance(chain, dict):
                    continue
                need = next((p for p in pending if p == str(chain.get('need') or '').strip()), None) or (pending[0] if len(pending) == 1 else None)
                if not need:
                    continue
                links = [l for l in _items(chain.get('links')) if isinstance(l, dict)]
                if not links:
                    continue
                ids = [str(l.get('id') or '').strip() for l in links]
                start = ids[0] if ids and self.page_read(ids[0]) else ''
                wrong = self.start_mismatch(need, start) if start else ''
                if wrong:
                    about, _, words = wrong.partition(' || ')
                    lost.append(f'{need} -> find {about} ({start} does not match the description)' + (f' (search: {words})' if words else ''))
                    gaps.append((about, words))
                    walks.append({**links[0], 'not': start})
                    continue
                clash = next(((k, i, c) for k, (l, i) in enumerate(zip(links, ids)) if k >= 1 and i and self.page_read(i) for c in [self.link_clash(l, i)] if c), None)
                if clash:
                    k, wrong_id, why = clash
                    self.not_link[wrong_id] = why
                    about = str(links[k].get('about') or '').strip() or 'the listing the previous page names'
                    shop = str(links[k].get('shop') or '').strip()
                    words = ' '.join([shop] + list(self.link_values(links[k]).values())) if shop else str(links[k].get('find') or '').strip()
                    lost.append(f'{need} -> find {about} ({wrong_id} is not it: {why})' + (f' (search: {words})' if words else ''))
                    gaps.append((about, words))
                    walks.append({**links[k], 'not': wrong_id})
                    continue
                ended = links and all((self.page_read(i) for i in ids)) and (chain.get('done') is True and str(chain.get('value') or '').strip() or not str(links[-1].get('find') or '').strip())
                further = self.sends_further(need, ids[-1]) if ended else ''
                if further:
                    about, _, words = further.partition(' || ')
                    lost.append(f'{need} -> find {about} (named on {ids[-1]})' + (f' (search: {words})' if words else ''))
                    gaps.append((about, words))
                    continue
                if chain.get('done') is True and links and all((self.page_read(i) for i in ids)) and str(chain.get('value') or '').strip():
                    self.keep_chain(need, chain, ids[-1], str(chain['value']).strip())
                    self.version += 1
                    continue
                if links and all((self.page_read(i) for i in ids)) and (not str(links[-1].get('find') or '').strip()):
                    if not str(chain.get('value') or '').strip() and self.silent_page(need, ids[-1]):
                        about = str(links[-1].get('about') or '').strip() or need.partition(':')[2].strip()
                        lost.append(f'{need} -> find another listing like the one described ({ids[-1]} gives no ' + need.partition(':')[0].strip() + ')')
                        gaps.append((about, self.silent_search(ids[-1], about)))
                        walks.append({**links[-1], 'not': ids[-1]})
                        continue
                    read = str(chain.get('value') or '').strip()
                    self.keep_chain(need, chain, ids[-1], read)
                    self.version += 1
                    continue
                closed = [i for i in ids if i in self.rows and not self.page_read(i)]
                if closed:
                    reach += [i for i in closed if i not in reach]
                else:
                    gap = next((l for l, i in zip(links, ids) if i not in self.rows), {})
                    if gap is links[0] and not ids[0] and not str(gap.get('shop') or '').strip():
                        self.no_listing[need] = self.no_listing.get(need, 0) + 1
                        if self.no_listing[need] >= 2:
                            self.refs = [(n, r) for n, r in self.refs if r != need]
                            continue
                    about = str(gap.get('about') or '') or 'the listing it points at'
                    words = str(gap.get('find') or '').strip()
                    lost.append(f'{need} -> find {about}' + (f' (search: {words})' if words else ''))
                    gaps.append((about, words))
                    if gap:
                        walks.append(gap)
            pending = [p for p in pending if p not in self.ref_values]
            if not reach and walks and tool and target and self.walk_searches < WALK_SEARCHES and self.left() > self.chain_floor() + 1 and not self.finished:
                walked = self.walk_link(walks[0], tool, target)
                if walked is not None:
                    seen += walked
                    if self.walk_hit:
                        lost = lost[1:]
                    elif walked and not self.finished:
                        continue
                    break
            if not reach and gaps and tool and target and (self.left() > self.chain_floor() + 3) and (self.link_searches < 3):
                reach = [i for i in self.find_link(*gaps[0]) if not any((i in s for s in self.silent.values())) and i not in self.not_link]
                if self.link_hit:
                    seen.append(f"{self.link_hit}: an opened page of the shop this chain names that shows the values its description gives; read the value from it")
                    lost = lost[1:]
            if not reach or not tool or (not target) or (self.left() <= self.chain_floor() + 1) or self.finished:
                break
            for ident in reach[:3]:
                faults: list[str] = []
                args = _shape({target: ident}, self.schemas.get(tool), 'args', faults)
                if faults or self.rushed() or self.left() <= self.chain_floor() + 1:
                    break
                reply = self.act(tool, args)
                if reply is None or self.finished:
                    break
                self.observe(tool, reply.get('observation'))
                seen.append(f'{ident}: ' + self.show(reply.get('observation'))[:1500])
        tool, target = self.chain_page(tool, target)
        lost, unread = self.chain_rest(pending, lost, seen, tool, target, ran)
        text = ''
        if seen:
            text += '[Cairn opened the pages a requirement points at]\n' + '\n'.join(seen) + '\n'
        if self.ref_values:
            text += '[values read from the pages requirements point at] ' + '; '.join((_chain_line(self.__dict__, k) for k in self.ref_values)) + '\n'
        hold = self.chain_hold(lost, unread)
        if hold:
            self.trail_blocks += 1
            text += 'The order counts only after every page a requirement points at has been opened in full (a search row is not enough), following each page that refers to a further listing. Still to find and open: ' + ' | '.join(([', '.join(unread[:3]) + ' (found already, its page not opened: open it)'] if unread else []) + lost[:3]) + ". Search for it by its shop's name together with the values its description gives (the shop's other listings of that kind are not it), open the row of that shop whose page shows those values, apply the value its page gives, then check out."
        return (text, hold)

    def start_clash(self, need: str, sentence: str, record: dict[str, Any]) -> str:
        text = ' '.join(re.findall('[a-z0-9]+', sentence.lower()))
        own = ' '.join(re.findall('[a-z0-9]+', _words(need.partition(':')[0])))
        for key, value in (_fact_block(record) or {}).items():
            name = ' '.join(re.findall('[a-z0-9]+', _words(key)))
            if not name or name == own or len(name) < 3 or not isinstance(value, (str, int, float)):
                continue
            shown = set(re.findall('[a-z0-9]+', str(value).lower()))
            if shown and shown <= set(name.split()):
                continue
            for found in re.finditer('(?<![a-z0-9])' + re.escape(name) + '(?![a-z0-9])', text):
                if any((re.search('[0-9]', w) for w in text[:found.start()].split()[-3:])):
                    continue
                after = text[found.end():].split()
                described = after[0] if after else ''
                near = set(text[:found.start()].split()[-5:] + after[:5])
                if len(described) >= 3 and not re.search('[0-9]', described) and described not in shown and not (shown & near):
                    return f'{name}: page {value} vs described {described}'
        cat_key = self.category_key()
        label = str(record.get(cat_key) or '') if cat_key else ''
        if not label:
            return ''
        padded = f' {text} '
        for key, value in (_fact_block(record) or {}).items():
            name = ' '.join(re.findall('[a-z0-9]+', _words(key)))
            if not name or name == own or not isinstance(value, (str, int, float)):
                continue
            mine = ' '.join(re.findall('[a-z0-9]+', str(value).lower()))
            others = set()
            for other in self.full.values():
                if other is record or str(other.get(cat_key) or '') != label:
                    continue
                for k, v in (_fact_block(other) or {}).items():
                    if _squeezed(k) == _squeezed(key) and isinstance(v, (str, int, float)):
                        for part in re.split('[,/;]', str(v).lower()):
                            part = ' '.join(re.findall('[a-z0-9]+', part))
                            if len(part) >= 4 and not re.search('[0-9]', part):
                                others.add(part)
            for part in sorted(others, key=len, reverse=True):
                if f' {part} ' in padded and part not in mine and not any((f' {w} ' in padded for w in mine.split() if len(w) >= 4)):
                    return f'{name}: page {value} vs described {part}'
        return ''

    @_soft('')
    def start_mismatch(self, need: str, ident: str) -> str:
        if need in (self.__dict__.get('sent_needs') or {}):
            return ''
        key = (need, ident)
        if key in self.start_checks:
            return ''
        if len(self.start_checks) >= 3 or not (self.full.get(ident) or self.rows.get(ident)):
            return ''
        page = _dump(_clip(self.full.get(ident) or self.rows.get(ident), 600))[:3500]
        said = set(re.findall('[a-z0-9]{3,}', need.lower()))
        sentence = max(re.split('(?<=[.!?;])\\s+', self.request), key=lambda s: len(said & set(re.findall('[a-z0-9]{3,}', s.lower()))), default='')
        clash = self.start_clash(need, sentence, self.full.get(ident) or self.rows.get(ident) or {})
        if clash:
            found = need.partition(':')[2].strip()
            self.start_checks[key] = found
            return found
        ask = ('A requirement takes its value from another listing, which it describes:\n' + need + ('\nThe request says it in these words (they decide the described values): ' + sentence.strip() if sentence.strip() else '') + '\n\nA shopping agent took the page below as that described listing (the first page of the chain). Does this page match the description in every value the description gives for that listing (its shop, its kind of product, each property value)? Return ONE JSON object and nothing else: {"matches": true or false, "missing": "the described values this page does not show, else an empty string", "find": "when false, the description of the listing to look for, in the requirement\'s words, else an empty string", "search": "when false, a short store search for it: the shop name, one described value, then the product noun, else an empty string"}\n\nPAGE ' + ident + ':\n' + page)
        got = self.ask_json(ask, [LIGHT], 400) or {}
        found = ''
        own = _stem(need.partition(':')[0])
        parts = [str(p) for p in got.get('missing')] if isinstance(got.get('missing'), list) else [str(got.get('missing') or '')]
        first = re.split('[.;:(\\n]', parts[0])[0] if parts else ''
        rest = [] if own and first.strip() and own <= _stem(first) else [p for p in parts if p.strip()]
        got = {**got, 'missing': '; '.join((p.strip() for p in parts if p.strip()))}
        if got.get('matches') is False and str(got.get('missing') or '').strip() and not rest:
            got = {**got, 'matches': True}
        if got.get('matches') is False and str(got.get('missing') or '').strip():
            found = str(got.get('find') or '').strip() or need.partition(':')[2].strip()
            if str(got.get('search') or '').strip():
                found += ' || ' + str(got['search']).strip()
        self.start_checks[key] = found
        return found

    def silent_page(self, need: str, ident: str) -> bool:
        prop = _stem(need.partition(':')[0])
        record = self.full.get(ident) or self.rows.get(ident) or {}
        if not prop or not record or len(self.silent.get(need, set())) >= 2:
            return False
        if prop <= _stem(_dump(record)):
            return False
        self.silent.setdefault(need, set()).add(ident)
        self.known_said.add(ident)
        return True

    def short_fields(self, record: dict[str, Any]) -> dict[str, str]:
        out = {str(k): str(v) for k, v in record.items() if isinstance(v, (str, int, float)) and not isinstance(v, bool) and len(str(v)) <= 80}
        for k, v in (_fact_block(record) or {}).items():
            if len(str(v)) <= 120:
                out[str(k)] = str(v)
        return out

    @staticmethod
    def holds_value(text: str, value: str, prop: str='') -> bool:
        said = re.findall('[a-z0-9]+(?:\\.[0-9]+)?', str(text).lower())
        whole = re.findall('[a-z0-9]+(?:\\.[0-9]+)?', str(value).lower())
        noun = set(re.findall('[a-z0-9]+', _words(prop)))
        core = [w for w in whole if w not in noun]
        if not said:
            return False
        line = ' ' + ' '.join(said) + ' '
        have = set(said) | {w[:-1] for w in said if len(w) > 3 and w.endswith('s')}
        for want in [whole] + ([core] if core and core != whole else []):
            if not want:
                continue
            if ' ' + ' '.join(want) + ' ' in line:
                return True
            flat = ''.join(want)
            if any((''.join(said[i:i + k]) == flat for k in (1, 2, 3) for i in range(len(said)))):
                return True
            missing = [w for w in want if w not in have and not (len(w) > 3 and w.endswith('s') and w[:-1] in have)]
            if not missing or (len(want) >= 3 and len(missing) <= 1 and not missing[0][0].isdigit()):
                return True
        return False

    def page_shows(self, record: dict[str, Any], prop: str, value: str) -> bool:
        fields = self.short_fields(record)
        head = _roots(prop)
        last = (_words(prop).split() or [''])[-1]
        exact = [v for k, v in fields.items() if _stem(k) == _stem(prop)]
        named = exact or [v for k, v in fields.items() if _names(_stem(prop), _stem(k)) or (len(last) >= 5 and _words(k) == last) or (head and head <= _roots(k))]
        if named:
            return any((self.holds_value(v, value, prop) for v in named))
        return self.holds_value(' ; '.join(fields.values()), value, prop)

    def of_shop(self, record: dict[str, Any], shop: str) -> bool:
        not_names = (self.id_key, self.title_key())
        low = shop.lower().strip()
        return bool(low) and any((k not in not_names and isinstance(v, str) and len(v) <= 60 and re.search('(?<![a-z0-9])' + re.escape(low) + '(?![a-z0-9])', v.lower()) for k, v in record.items()))

    def link_values(self, link: dict[str, Any]) -> dict[str, str]:
        values = link.get('values')
        if not isinstance(values, dict):
            return {}
        return {str(k).strip(): str(v).strip() for k, v in values.items() if str(k).strip() and isinstance(v, (str, int, float)) and str(v).strip() and len(str(v)) <= 60}

    def other_than(self, need: str) -> str:
        return _chain_rest(self.__dict__, need)

    def link_clash(self, link: dict[str, Any], ident: str) -> str:
        record = self.full.get(ident) or {}
        fields = self.short_fields(record)
        for prop, value in self.link_values(link).items():
            if re.search('[0-9]', value) or not prop:
                continue
            exact = [(k, v) for k, v in fields.items() if _stem(k) == _stem(prop)]
            last = (_words(prop).split() or [''])[-1]
            named = exact or [(k, v) for k, v in fields.items() if _names(_stem(prop), _stem(k)) or (len(last) >= 5 and _words(k) == last)]
            if named and not any((self.holds_value(v, value, prop) for _, v in named)):
                return f'{named[0][0]}: {named[0][1]}'[:80]
        return ''

    def walk_link(self, link: dict[str, Any], tool: str, target: str) -> list[str] | None:
        try:
            return self.walk_chain(link, tool, target)
        except Exception:
            return self.walk_base(link, tool, target)

    @_soft(list)
    def own_lines(self, ident: str, record: Any, shop: str) -> list[str]:
        if not isinstance(record, dict) or not shop or not self.page_read(ident):
            return []
        skip = {self.id_key, self.title_key()}
        texts = [v for k, v in record.items() if k not in skip and isinstance(v, str) and len(v) >= NOTE_MIN and len(v.split()) >= 4]
        name = '(?<![a-z0-9])' + re.escape(shop.lower().strip()) + '(?![a-z0-9])'
        found = (next((s for s in re.split('(?<=[.!?])\\s+', text) if re.search(name, s.lower())), '') for text in texts)
        return [s for s in found if s]

    def kind_only(self, record: Any, prop: str, value: str) -> bool:
        try:
            key = self.category_key()
            label = set(_word_bits(record.get(key) or '')) if key and isinstance(record, dict) else set()
            noun = set(_word_bits(_words(str(prop))))
            want = [w for w in _word_bits(value) if w not in noun]
            return bool(want) and set(want) <= label
        except Exception:
            return False

    def note_holds(self, ident: str, record: Any, prop: str, value: str, shop: str) -> bool:
        return not self.kind_only(record, prop, value) and any((_said_together(line, value, prop) for line in self.own_lines(ident, record, shop)))

    def chain_page(self, tool: str | None, target: str | None) -> tuple[str | None, str | None]:
        try:
            page = self.roles.get('offer')
            aim = self.single_target(page) if page and page in self.schemas else None
            if aim and page != tool:
                return (page, aim)
        except Exception:
            pass
        return (tool, target)

    def facts_look(self, ident: str, tool: str, shop: str, floor: int, pairs: list[tuple[str, str]]) -> bool:
        try:
            facts = self.roles.get('open')
            if tool != self.roles.get('offer') or not facts or facts == tool or self.facts_from.get(facts) is not True:
                return False
            record = self.full.get(ident) or self.rows.get(ident) or {}
            if _fact_block(self.full.get(ident) or {}) or not self.of_shop(record, shop):
                return False
            if self.own_lines(ident, record, shop) and not any((self.kind_only(record, p, v) for p, v in pairs)):
                return False
            if self.left() <= floor + 1 or self.rushed() or self.finished:
                return False
            target = self.single_target(facts)
            faults: list[str] = []
            args = _shape({target: ident}, self.schemas.get(facts), 'args', faults) if target else {}
            if not target or faults:
                return False
            reply = self.act(facts, args)
            if reply is None or self.finished:
                return False
            self.observe(facts, reply.get('observation'))
            return True
        except Exception:
            return False

    def walk_chain(self, link: dict[str, Any], tool: str, target: str) -> list[str] | None:
        self.walk_hit = False
        tool, target = self.chain_page(tool, target)
        shop = str(link.get('shop') or '').strip()
        pairs = self.link_pairs(link)
        kind = str(link.get('kind') or '').strip()
        plan = self.value_template()
        if not shop or len(shop) > 40 or not pairs or not plan:
            return None
        skip = {str(link.get('not') or '')} | {i for ids in self.silent.values() for i in ids} | set(self.not_link) | {str(i) for i in link.get('passed') or ()}
        floor = self.chain_floor()

        def fits(ident: str) -> bool:
            record = self.full.get(ident) or self.rows.get(ident) or {}
            return ident not in skip and self.of_shop(record, shop) and all((self.page_shows(record, p, v) or (not _fact_block(record) and self.note_holds(ident, record, p, v, shop)) for p, v in pairs))

        def shown(ident: str) -> int:
            record = self.rows.get(ident) or {}
            return sum((self.page_shows(record, p, v) for p, v in pairs))
        for ident in sorted(self.opened):
            if self.page_read(ident) and fits(ident):
                if ident in self.known_said:
                    return None
                self.known_said.add(ident)
                self.walk_hit = True
                return [f'{ident}: an opened page of {shop} that shows every value the link gives ({", ".join((v for _, v in pairs))[:120]}); it is that link: read the chain on from it']
        key = shop.lower() + '|' + '|'.join(sorted((v.lower() for _, v in pairs)))
        state = self.walked.setdefault(key, {'done': [], 'next': {}})
        texts: list[str] = []
        opens = 0
        looks = 0
        found = [False]

        joiner, many, page = (self.roles.get('compare'), self.compare_target(), self.roles.get('offer'))
        paired = [bool(joiner and many and self.compare_facts() is not False and (not page or not self.single_target(page)))]

        def out() -> list[str] | None:
            tally = self.__dict__
            if found[0]:
                tally['trail_gain'] = tally.get('trail_gain', 0) + 1
                tally['walk_dry'] = 0
            elif opens:
                tally['walk_dry'] = tally.get('walk_dry', 0) + 1
            return texts if (texts or looks) else None

        def open_rows(ids: list[str]) -> bool:
            nonlocal opens
            ids = list(ids)
            while paired[0] and len(ids) >= 2:
                if opens >= LINK_OPENS or self.left() <= floor + 1 or self.rushed() or self.finished:
                    return False
                size = self.pair_size()
                group, ids = ids[:size], ids[size:]
                faults: list[str] = []
                args = _shape({many: group}, self.schemas.get(joiner), 'args', faults)
                if faults:
                    paired[0] = False
                    ids = group + ids
                    break
                reply = self.act(joiner, args)
                if reply is None or self.finished:
                    return False
                opens += 1
                observation = reply.get('observation')
                self.observe(joiner, observation)
                self.note_view(joiner, observation)
                if not any((self.page_read(i) for i in group)):
                    self.compare_bad = min(self.compare_bad or 999, len(group))
                    ids = group + ids
                    if len(group) <= 2:
                        paired[0] = False
                        break
                    continue
                self.compare_ok = max(self.compare_ok, len(group))
                texts.append(', '.join(group) + ': ' + self.show(observation)[:2400])
                facts = any((_fact_block(r) for _, r in self.records_in(observation)))
                self.note_facts(joiner, facts)
                hit = next((i for i in group if fits(i)), None)
                if hit:
                    found[0] = True
                    if not (self.tool_keys.get(tool) or set()) - (self.tool_keys.get(joiner) or set()):
                        return True
                    ids = [hit]
                    break
                if not facts and self.facts_from.get(tool) is True:
                    paired[0] = False
                    ids = group + ids
                    break
            for ident in ids:
                if opens >= LINK_OPENS or self.left() <= floor + 1 or self.rushed() or self.finished:
                    return found[0]
                faults: list[str] = []
                args = _shape({target: ident}, self.schemas.get(tool), 'args', faults)
                if faults:
                    return found[0]
                reply = self.act(tool, args)
                if reply is None or self.finished:
                    return found[0]
                opens += 1
                observation = reply.get('observation')
                self.observe(tool, observation)
                texts.append(f'{ident}: ' + self.show(observation)[:1500])
                if fits(ident) or (self.facts_look(ident, tool, shop, floor, pairs) and fits(ident)):
                    found[0] = True
                    return True
            return found[0]
        waiting = [i for i in state.get('pool') or [] if i not in skip and not self.page_read(i)]
        mine = sorted((i for i, row in self.rows.items() if i not in skip and not self.page_read(i) and self.of_shop(row, shop)), key=lambda i: -shown(i))
        full = [i for i in mine if shown(i) == len(pairs)]
        if full and (open_rows(full[:LINK_OPENS]) or opens >= LINK_OPENS):
            return out()
        if waiting and (open_rows(waiting) or opens >= LINK_OPENS):
            return out()
        tool_s, base, field = plan
        whole = ' '.join(' '.join([shop] + [v for _, v in pairs]).split())
        plain = _no_decimals(whole)
        singles = [' '.join(f'{shop} {v}'.split()) for _, v in self.rare_first(pairs)[:3]]
        valued = [whole] + ([plain] if plain != whole and len(plain.split()) > len(shop.split()) else []) + singles
        queries = (singles if self.__dict__.get('walk_short') else []) + valued + ([f'{shop} {kind.split()[-1]}'] if kind.split() else []) + [shop]
        queries = list(dict.fromkeys((' '.join(q.split()) for q in queries)))
        if self.lone_store() and not self.__dict__.get('walk_short'):
            queries = [max(shop.split(), key=len)]
        size = self.pair_size() if paired[0] else 1
        pool: tuple[str, list[str], Any] | None = None
        empty = 0
        while looks < 3 and self.walk_searches < WALK_SEARCHES and self.left() > floor + 3 and not self.rushed() and not self.finished and opens < LINK_OPENS:
            paged = next(((q, v) for q, v in state['next'].items() if v is not None), None)
            query = paged[0] if paged else next((q for q in queries if q not in state['done']), None)
            if query is None:
                break
            call = {**base, field: query}
            if paged:
                plan_pages = state['next'][query]
                call[plan_pages[0]] = plan_pages[1]
                state['next'][query] = None
            faults: list[str] = []
            args = _shape(call, self.schemas.get(tool_s), 'args', faults)
            if faults:
                state['done'].append(query)
                continue
            if not paged:
                state['done'].append(query)
            looks += 1
            self.walk_searches += 1
            reply = self.act(tool_s, args)
            if reply is None or self.finished:
                break
            observation = reply.get('observation')
            self.observe(tool_s, observation)
            rows = [i for i, _ in self.records_in(observation)]
            ours = sorted((i for i in rows if i not in skip and self.of_shop(self.rows.get(i) or {}, shop)), key=lambda i: -shown(i))
            fresh = [i for i in ours if not self.page_read(i)]
            if any((fits(i) for i in ours if self.page_read(i))):
                break
            more = self.paging(tool_s, observation)
            onward = (more[2], more[3]) if ours and more and more[3] is not None else None
            if query == whole and not paged:
                state['whole'] = (len(ours), len(rows))
            elif query in singles and not paged and ours and (more[0] if more else len(rows) if len(rows) < state.get('whole', (0, 0))[1] else 999) < state.get('whole', (0, 0))[0]:
                self.__dict__['walk_short'] = True
            empty = 0 if ours else empty + (query in valued)
            if empty >= 2:
                state['done'] += [q for q in valued if q not in state['done']]
            later = [q for q in singles if q not in state['done']]
            if fresh and later and len(fresh) > 2 * size and not any((shown(i) for i in fresh)):
                if pool is None or len(fresh) < len(pool[1]):
                    pool = (query, fresh, onward)
                continue
            if open_rows(fresh):
                return out()
            if onward:
                state['next'][query] = onward
        if pool and not found[0] and opens < LINK_OPENS:
            query, rest, onward = pool
            state['pool'] = rest
            if not open_rows([i for i in rest if not self.page_read(i)]) and onward and all((self.page_read(i) for i in rest)):
                state['next'][query] = onward
        elif not looks and not opens:
            open_rows([i for i in mine if not self.page_read(i)])
        return out()

    def walk_base(self, link: dict[str, Any], tool: str, target: str) -> list[str] | None:
        self.walk_hit = False
        shop = str(link.get('shop') or '').strip()
        values = self.link_values(link)
        kind = str(link.get('kind') or '').strip()
        plan = self.value_template()
        if not shop or len(shop) > 40 or not values or not plan:
            return None
        skip = {str(link.get('not') or '')} | {i for ids in self.silent.values() for i in ids} | set(self.not_link)

        def fits(ident: str) -> bool:
            record = self.full.get(ident) or self.rows.get(ident) or {}
            return ident not in skip and self.of_shop(record, shop) and all((self.page_shows(record, p, v) for p, v in values.items()))

        def shown(ident: str) -> int:
            record = self.rows.get(ident) or {}
            return sum((self.page_shows(record, p, v) for p, v in values.items()))
        for ident in sorted(self.opened):
            if self.page_read(ident) and fits(ident):
                if ident in self.known_said:
                    return None
                self.known_said.add(ident)
                self.walk_hit = True
                return [f'{ident}: an opened page of {shop} that shows every value the link gives ({", ".join(values.values())[:120]}); it is that link: read the chain on from it']
        key = shop.lower() + '|' + '|'.join(sorted((v.lower() for v in values.values())))
        state = self.walked.setdefault(key, {'done': [], 'next': {}})
        texts: list[str] = []
        opens = 0
        looks = 0

        joiner, many, page = (self.roles.get('compare'), self.compare_target(), self.roles.get('offer'))
        paired = [bool(joiner and many and not self.compare_bare() and (not page or not self.single_target(page)))]

        def open_rows(ids: list[str]) -> bool:
            nonlocal opens
            ids = list(ids)
            while paired[0] and len(ids) >= 2:
                if opens >= LINK_OPENS or self.left() < 6 or self.rushed() or self.finished:
                    return False
                group, ids = ids[:max(2, min(self.compare_room(), 4))], ids[max(2, min(self.compare_room(), 4)):]
                faults: list[str] = []
                args = _shape({many: group}, self.schemas.get(joiner), 'args', faults)
                if faults:
                    paired[0] = False
                    ids = group + ids
                    break
                reply = self.act(joiner, args)
                if reply is None or self.finished:
                    return False
                opens += 1
                observation = reply.get('observation')
                self.observe(joiner, observation)
                self.note_view(joiner, observation)
                texts.append(', '.join(group) + ': ' + self.show(observation)[:2400])
                if not any((self.page_read(i) for i in group)):
                    paired[0] = False
                    ids = [i for i in group if not self.page_read(i)] + ids
                    break
                hit = next((i for i in group if fits(i)), None)
                if hit:
                    return True
            for ident in ids:
                if opens >= LINK_OPENS or self.left() < 6 or self.rushed() or self.finished:
                    return False
                faults: list[str] = []
                args = _shape({target: ident}, self.schemas.get(tool), 'args', faults)
                if faults:
                    return False
                reply = self.act(tool, args)
                if reply is None or self.finished:
                    return False
                opens += 1
                observation = reply.get('observation')
                self.observe(tool, observation)
                texts.append(f'{ident}: ' + self.show(observation)[:1500])
                if fits(ident):
                    return True
            return False
        mine = sorted((i for i, row in self.rows.items() if i not in skip and not self.page_read(i) and self.of_shop(row, shop)), key=lambda i: -shown(i))
        full = [i for i in mine if values and shown(i) == len(values)]
        if full and (open_rows(full[:LINK_OPENS]) or opens >= LINK_OPENS):
            return texts
        tool_s, base, field = plan
        words = list(values.values())
        plain = _no_decimals(' '.join([shop] + words))
        queries = [' '.join([shop] + words)] + ([plain] if plain != ' '.join([shop] + words) and len(plain.split()) > len(shop.split()) else []) + [f'{shop} {w}' for w in words[:3]] + ([f'{shop} {kind.split()[-1]}'] if kind.split() else []) + [shop]
        queries = list(dict.fromkeys((' '.join(q.split()) for q in queries)))
        if self.lone_store():
            queries = [max(shop.split(), key=len)]
        while looks < 3 and self.walk_searches < WALK_SEARCHES and self.left() > 12 and not self.rushed() and not self.finished and opens < LINK_OPENS:
            paged = next(((q, v) for q, v in state['next'].items() if v is not None), None)
            query = paged[0] if paged else next((q for q in queries if q not in state['done']), None)
            if query is None:
                break
            call = {**base, field: query}
            if paged:
                plan_pages = state['next'][query]
                call[plan_pages[0]] = plan_pages[1]
                state['next'][query] = None
            faults: list[str] = []
            args = _shape(call, self.schemas.get(tool_s), 'args', faults)
            if faults:
                state['done'].append(query)
                continue
            if not paged:
                state['done'].append(query)
            looks += 1
            self.walk_searches += 1
            reply = self.act(tool_s, args)
            if reply is None or self.finished:
                break
            observation = reply.get('observation')
            self.observe(tool_s, observation)
            rows = [i for i, _ in self.records_in(observation)]
            ours = sorted((i for i in rows if i not in skip and self.of_shop(self.rows.get(i) or {}, shop)), key=lambda i: -shown(i))
            fresh = [i for i in ours if not self.page_read(i)]
            if any((fits(i) for i in ours if self.page_read(i))):
                break
            if open_rows(fresh):
                return texts
            more = self.paging(tool_s, observation)
            if ours and more and more[3] is not None:
                state['next'][query] = (more[2], more[3])
        return texts if (texts or looks) else None

    def link_pairs(self, link: dict[str, Any]) -> list[tuple[str, str]]:
        values = link.get('values')
        if isinstance(values, dict):
            return list(self.link_values(link).items())
        return [('', ' '.join(str(v).split())) for v in _items(values) if isinstance(v, (str, int, float)) and str(v).strip() and len(str(v)) <= 60]

    def rare_first(self, pairs: list[tuple[str, str]]) -> list[tuple[str, str]]:
        seen = {pair: sum((1 for record in self.full.values() if self.page_shows(record, *pair))) for pair in pairs}
        return sorted(pairs, key=lambda pair: (seen[pair], len(pair[1].split())))

    def pair_size(self) -> int:
        room = self.compare_room()
        return max(2, room if self.compare_bad else min(room, max(3, self.compare_ok)))

    def chain_floor(self) -> int:
        need = self.tail()
        try:
            held = set(self.cart_ids())
            missing = [n for n in range(1, len(self.items) + 1) if not held & set(self.item_ids(n))]
            need += len(missing) + (2 if any((not any((i in self.full for i in self.item_ids(n))) for n in missing)) else 0)
        except Exception:
            need += len(self.items)
        return need + (4 if self.__dict__.get('walk_dry', 0) >= 2 else 0)

    def trail_base(self) -> int:
        return min(6 if self.left() > 15 else 4, self.trail_room or 6)

    def trail_cap(self) -> int:
        state = self.__dict__
        base = self.trail_base()
        try:
            spare = max(0, CHAIN_ROUNDS - state.get('trail_extra', 0))
            return base + max(0, min(state.get('trail_gain', 0), spare + max(0, self.trails - base)))
        except Exception:
            return base

    def keep_chain(self, need: str, chain: dict[str, Any], ident: str, read: str) -> None:
        state = self.__dict__
        try:
            relation = _relation(chain.get('relation'))
            page = str(chain.get('page_value') or '').strip()
            value = read
            mapped = relation == 'partner' and bool(page) and page.lower() != read.lower()
            if need in (state.get('sent_needs') or {}):
                relation, page = ('', '')
            elif read and not mapped and relation not in ('other', 'bound'):
                other = self.partner_value(need, ident, read)
                if other:
                    relation, value, page = ('partner', other, read)
            self.ref_values[need] = value or f'as stated on {ident}'
            state.setdefault('ref_relation', {})[need] = relation if value else ''
            state.setdefault('ref_shown', {})[need] = page if value else ''
        except Exception:
            self.ref_values[need] = (self.partner_value(need, ident, read) if read else '') or read or f'as stated on {ident}'

    def chain_unread(self, pending: list[str]) -> list[str]:
        got = self.trail_got if isinstance(self.trail_got, dict) else {}
        out: list[str] = []
        for chain in _items(got.get('chains')):
            if not isinstance(chain, dict):
                continue
            named = str(chain.get('need') or '').strip().rstrip('.')
            if not pending or not (len(pending) == 1 or any((p.startswith(named[:120]) for p in pending))):
                continue
            for link in _items(chain.get('links')):
                ident = str(link.get('id') or '').strip() if isinstance(link, dict) else ''
                if ident in self.rows and not self.page_read(ident) and ident not in out and ident not in self.gone and ident not in self.not_link:
                    out.append(ident)
        return out

    def chain_rest(self, pending: list[str], lost: list[str], seen: list[str], tool: str | None, target: str | None, ran: int) -> tuple[list[str], list[str]]:
        state = self.__dict__
        unread: list[str] = []
        try:
            pending = [p for p in pending if p not in self.ref_values]
            if state.get('trail_runs', 0) != ran:
                state['trail_lost'] = list(lost)
            elif pending and not lost:
                lost = [l for l in state.get('trail_lost') or [] if any((l.startswith(p + ' -> ') for p in pending))]
            unread = self.chain_unread(pending)
            for ident in list(unread):
                if not tool or not target or self.left() <= self.chain_floor() + 1 or self.rushed() or self.finished:
                    break
                faults: list[str] = []
                args = _shape({target: ident}, self.schemas.get(tool), 'args', faults)
                if faults:
                    break
                reply = self.act(tool, args)
                if reply is None or self.finished:
                    break
                self.observe(tool, reply.get('observation'))
                seen.append(f'{ident}: ' + self.show(reply.get('observation'))[:1500])
                if self.page_read(ident):
                    unread.remove(ident)
                    if not lost:
                        lost = [f'{pending[0]} -> read on from {ident}: that page got read just now; the walk for this property goes on from its text']
        except Exception:
            pass
        return (lost, unread)

    def chain_hold(self, lost: list[str], unread: list[str]) -> bool:
        try:
            if not (lost or unread) or self.left() <= self.chain_floor() + 1:
                return False
            held = self.__dict__.setdefault('chain_held', {})
            fresh = [i for i in unread if held.get(i, 0) < CHAIN_HOLDS]
            for ident in fresh:
                held[ident] = held.get(ident, 0) + 1
            return bool(fresh) or (bool(lost) and self.trail_blocks < (3 if self.left() > 15 else 2))
        except Exception:
            return bool(lost) and self.trail_blocks < (3 if self.left() > 15 else 2) and (self.left() > 5)

    def note_names(self, ident: str, own: frozenset[str]) -> bool:
        record = self.rows.get(ident) or self.full.get(ident) or {}
        skip = set(self.row_keys) | {self.id_key, self.title_key()}
        block = _fact_block(self.full.get(ident) or record) or {}
        mine = [' '.join(part.lower().split()) for k, v in block.items() if _names(own, _stem(k)) for part in re.split('[,;/|]', str(v)) if part.strip()]
        stack = [v for k, v in record.items() if k not in skip]
        while stack:
            node = stack.pop()
            if isinstance(node, dict):
                stack += [v for k, v in node.items() if k not in skip]
            elif isinstance(node, list):
                stack += node
            elif isinstance(node, str) and len(node) >= NOTE_MIN and len(node.split()) >= 4:
                for part in re.split('(?<=[.!?])\\s+', node):
                    low = ' '.join(part.lower().split())
                    if own <= _stem(part) and not any((re.search('(?<![a-z0-9])' + re.escape(value) + '(?![a-z0-9])', low) for value in mine)):
                        return True
        return False

    @_soft('')
    def note_sends(self, ident: str, need: str) -> str:
        prop = need.partition(':')[0].strip()
        own = _stem(prop)
        if not own or ident not in self.rows:
            return ''
        state = self.__dict__
        checks = state.setdefault('sent_checks', {})
        key = (ident, ' '.join(sorted(own)))
        if key in checks:
            return checks[key]
        old = next((pointer for p, pointer in self.overrides(ident) if _same_prop(prop, p)), '')
        if old or ident not in self.opened or not self.note_names(ident, own):
            if old or ident in self.opened:
                checks[key] = old
            return old
        if state.get('sent_asked', 0) >= SENT_CHECKS or self.rushed() or self.cost >= SPEND_HARD or self.no_credit:
            return ''
        state['sent_asked'] = state.get('sent_asked', 0) + 1
        checks[key] = self.further_ask(f'{prop}: the {prop} of the listing on the page below', ident).partition(' || ')[0].strip()
        return checks[key]

    def sent_elsewhere(self, ident: str, need: str) -> bool:
        return bool(self.note_sends(ident, need))

    def sent_wanted(self, ident: str, need: str, wanted: set[str]) -> set[str]:
        return wanted | {'(read from another listing)'} if self.sent_elsewhere(ident, need) else wanted

    def sent_hits(self, ident: str, need: str, hits: list[str]) -> list[str]:
        if not hits or not self.sent_elsewhere(ident, need):
            return hits
        return ['this page hands the property over to some other listing, so its own ' + ' and '.join((h.partition(' (holds')[0] for h in hits[:2])) + ' does not count']

    @_soft(list)
    def sent_refs(self, pending: list[str]) -> list[str]:
        made = self.__dict__.setdefault('sent_needs', {})
        refs = {n for _, n in self.refs}
        cat_key = self.category_key()
        out: list[str] = []
        for line in self.cart_ids():
            if line not in self.opened or self.sold_out(line):
                continue
            number = self.owner_of(str((self.rows.get(line) or {}).get(cat_key) or '')) if cat_key else 0
            for n, need in self.needs_now():
                if (number and n != number) or need in refs:
                    continue
                pointer = self.note_sends(line, need)
                if not pointer:
                    continue
                prop = need.partition(':')[0].strip()
                temp = f'{prop}: the value given by the listing that the page of {line} names for this property (that page says: {pointer[:240]})'
                made.setdefault(temp, (line, need))
                if temp not in self.ref_values and temp not in pending and temp not in out and self.no_listing.get(temp, 0) < 2:
                    out.append(temp)
        return out[:2]

    @_soft('')
    def sent_value(self, line: str, need: str) -> str:
        for temp, (ident, wanted) in (self.__dict__.get('sent_needs') or {}).items():
            got = str(self.ref_values.get(temp) or '').strip()
            if ident == line and wanted == need and got and not got.startswith('as stated on'):
                return got
        return ''

    @_soft(list)
    def sent_lines(self) -> list[str]:
        made = self.__dict__.get('sent_needs') or {}
        if not made:
            return []
        cart = set(self.cart_ids())
        out = []
        for temp, (line, need) in made.items():
            got = self.sent_value(line, need)
            if got and line in cart:
                prop = need.partition(':')[0].strip()
                out.append(f"{line} takes its {prop} from another listing, as its own page says; that listing gives {got}: judge '{need}' for {line} on {got}, not on {line}'s own attributes")
        return out

    def cart_mode(self, name: str, args: dict[str, Any]) -> tuple[str, list[str]]:
        spec = self.schemas.get(name, {}).get('properties') or {}
        keys = [k for k in sorted(args) if isinstance((spec.get(k) or {}).get('enum'), list) and len(spec[k]['enum']) >= 2]
        if len(keys) == 1:
            return (_dump(args[keys[0]]), [_dump(o) for o in spec[keys[0]]['enum']])
        return (_dump([args[k] for k in keys]) if keys else '', [])

    def cart_kind(self, name: str, args: dict[str, Any]) -> str:
        spec = self.schemas.get(name, {}).get('properties') or {}
        removal = any((isinstance((spec.get(k) or {}).get('enum'), list) and v in spec[k]['enum'][1:] for k, v in args.items()))
        try:
            known = self.__dict__.get('cart_modes') or {}
            mode, options = self.cart_mode(name, args)
            got = known.get(mode)
            if got in ('exact', 'plus', 'less'):
                return got
            others = [known.get(o) for o in options if o != mode]
            if got == 'put' or 'less' in others:
                removal = False
            elif len(options) == 2 and mode in options and others[0] in ('put', 'exact', 'plus'):
                removal = True
        except Exception:
            pass
        if removal:
            return 'less'
        return 'exact' if self.cart_sets(name) else 'plus'

    def cart_option(self, options: list[Any], removal: bool) -> Any:
        guess = options[1] if removal else options[0]
        try:
            known = self.__dict__.get('cart_modes') or {}
            kinds = [known.get(_dump(o)) for o in options]
            hit = next((o for o, k in zip(options, kinds) if (k == 'less') == removal and k is not None), None)
            if hit is not None:
                return hit
            free = [o for o, k in zip(options, kinds) if k is None]
            return guess if guess in free or not free else free[0]
        except Exception:
            return guess

    @_soft(dict)
    def cart_reply(self, name: str, args: dict[str, Any], ids: list[str]) -> dict[str, int]:
        last = self.dialogue[-1] if self.dialogue else {}
        call = last.get('tool_call') or {}
        if call.get('name') != name or call.get('arguments') != _dump(args):
            return {}
        out: dict[str, int] = {}
        stack = [_restore((last.get('environment_result') or {}).get('observation'))]
        while stack:
            node = stack.pop()
            if isinstance(node, dict):
                texts = [v.strip() for v in node.values() if isinstance(v, str)]
                counts = [v for v in node.values() if isinstance(v, int) and not isinstance(v, bool)]
                for ident in ids:
                    if ident in texts and len(counts) == 1 and counts[0] >= 0:
                        out.setdefault(ident, counts[0])
                stack += [v for v in node.values() if isinstance(v, (dict, list))]
            elif isinstance(node, list):
                stack += [v for v in node if isinstance(v, (dict, list))]
        return out

    @_soft(False)
    def learn_cart(self, name: str, args: dict[str, Any], had: int, sent: int | None, said: int) -> bool:
        modes = self.__dict__.setdefault('cart_modes', {})
        mode, _ = self.cart_mode(name, args)
        unit = sent if sent is not None else 1
        every = [k for k, n in (('exact', unit), ('plus', had + unit), ('less', max(0, had - unit))) if n == said]
        fits = [k for k in every if k != 'less' or modes.get(mode) != 'put']
        if len(fits) == 1:
            modes[mode] = fits[0]
        elif fits == ['exact', 'plus'] and mode not in modes:
            modes[mode] = 'put'
        elif not every and said == 0 and had > 0 and unit > 0 and modes.get(mode) != 'put':
            modes[mode] = 'less'
        return bool(every) or said == 0

    def silent_search(self, ident: str, about: str) -> str:
        cat_key = self.category_key()
        not_names = self.not_maker_keys()
        row = self.rows.get(ident) or {}
        low = about.lower()
        shop = next((str(v).strip() for k, v in row.items() if k != cat_key and k not in not_names and isinstance(v, str) and 2 < len(v.strip()) <= 40 and v.strip().lower() not in NO_NAME and re.search('(?<![a-z0-9])' + re.escape(v.strip().lower()) + '(?![a-z0-9])', low)), '')
        label = str(row.get(cat_key) or '').strip() if cat_key else ''
        return ' '.join((x for x in (shop, label) if x)) if shop else ' '.join(about.split()[:4])

    @_soft('')
    def partner_value(self, need: str, ident: str, value: str) -> str:
        key = (need, ident)
        if key in self.partner_checks:
            return self.partner_checks[key]
        record = self.full.get(ident) or self.rows.get(ident)
        if not record or not value or len(self.partner_checks) >= 3:
            return ''
        page = _dump(_clip(record, 600))[:3500]
        said = set(re.findall('[a-z0-9]{3,}', need.lower()))
        sentence = max(re.split('(?<=[.!?;])\\s+', self.request), key=lambda s: len(said & set(re.findall('[a-z0-9]{3,}', s.lower()))), default='')
        ask = ('A shopping request takes a value from another listing:\n' + need + ('\nThe request says it in these words: ' + sentence.strip() if sentence.strip() else '') + f'\n\nThe last page of that chain is below. The value it states for that property is "{value}". Does the request ask for that value itself, or for a different value that this page names as going with it (the value it pairs with or goes together with)? Return ONE JSON object and nothing else: {{"asks_for": "same" or "partner", "partner": "when partner, that other value exactly as this page writes it, else an empty string"}}\n\nPAGE ' + ident + ':\n' + page)
        got = self.ask_json(ask, [LIGHT], 300) or {}
        other = str(got.get('partner') or '').strip() if got.get('asks_for') == 'partner' else ''
        if other and (other.lower() == value.lower() or other.lower() not in page.lower()):
            other = ''
        self.partner_checks[key] = other
        return other

    @_soft('')
    def sends_further(self, need: str, ident: str) -> str:
        key = (need, ident)
        if key in self.page_checks:
            return self.page_checks[key]
        if len(self.page_checks) >= 3 or not (self.full.get(ident) or self.rows.get(ident)):
            return ''
        self.page_checks[key] = self.further_ask(need, ident)
        return self.page_checks[key]

    def further_ask(self, need: str, ident: str) -> str:
        page = _dump(_clip(self.full.get(ident) or self.rows.get(ident), 600))[:3500]
        ask = ('A shopping agent follows a requirement whose value is to be read from another listing:\n' + need + '\n\nIt has opened the page below, the last one of that chain. Does this page itself say that the value for that requirement is to be read from yet another listing (it names a different listing for it)? Return ONE JSON object and nothing else: {"further": true or false, "find": "when true, the words of this page that describe that other listing (its shop, its kind, the values it gives), else an empty string", "search": "when true, a short store search for it: the shop name, one value this page gives for that listing, then the product noun, else an empty string", "property": "when true, the property whose value this page sends to that other listing, else an empty string"}\n\nPAGE ' + ident + ':\n' + page)
        got = self.ask_json(ask, [LIGHT], 400) or {}
        found = str(got.get('find') or '').strip() if got.get('further') is True else ''
        sent_prop = _stem(str(got.get('property') or ''))
        if found and not (sent_prop and _names(_stem(need.partition(':')[0]), sent_prop) or _names(sent_prop, _stem(need.partition(':')[0]))):
            found = ''
        if found and str(got.get('search') or '').strip():
            found += ' || ' + str(got['search']).strip()
        return found

    def not_maker_keys(self) -> tuple[Any, ...]:
        return (self.id_key, self.category_key(), self.title_key())

    def shop_rows(self, about: str, ids: list[str]) -> list[str]:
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
        not_names = self.not_maker_keys()
        low = about.lower()
        out = []
        for ident in sorted(self.opened):
            row = self.rows.get(ident) or {}
            names = [str(v).strip() for k, v in row.items() if isinstance(v, str) and 2 < len(v.strip()) <= 40 and k not in not_names and v.strip().lower() not in NO_NAME]
            if any((re.search('(?<![a-z0-9])' + re.escape(n.lower()) + '(?![a-z0-9])', low) for n in names)):
                out.append(ident)
        return out

    def store_kept(self, words: set[str]) -> set[str]:
        rows = [set(re.findall('[a-z0-9]+', _dump(row).lower())) for row in self.rows.values()]
        if not rows:
            return {w for w in words if w.isdigit()}
        kept = set()
        for word in words:
            if word.isdigit():
                kept.add(word)
                continue
            share = sum((word in row for row in rows))
            if share and (len(rows) < 4 or share * 2 < len(rows)):
                kept.add(word)
        return kept

    def find_link(self, about: str, words: str) -> list[str]:
        self.link_hit = ''
        not_names = self.not_maker_keys()
        known: list[str] = []
        named = {w for ident in self.shop_rows(about, list(self.rows)) + self.opened_shop(about) for k, v in (self.rows.get(ident) or {}).items() if isinstance(v, str) and len(v.strip()) <= 40 and k not in not_names and v.strip().lower() not in NO_NAME for w in re.findall('[a-z0-9]{3,}', v.lower())}
        kinds = {w for r in self.rows.values() for w in re.findall('[a-z0-9]+', str(r.get(self.category_key() or '') or '').lower())}
        values = self.store_kept({w for w in re.findall('[a-z0-9]+', (words or about).lower()) if len(w) >= 3 or w.isdigit()} - named - kinds)
        for ident in self.opened_shop(words.strip() or about):
            if ident in self.known_said:
                continue
            stack, leaves = ([self.full.get(ident) or self.rows.get(ident) or {}], [])
            while stack:
                node = stack.pop()
                if isinstance(node, (dict, list)):
                    stack += list(node.values()) if isinstance(node, dict) else node
                elif len(str(node)) <= 80:
                    leaves.append(str(node))
            text = ' '.join(leaves).lower()
            if values and all((re.search('(?<![a-z0-9])' + re.escape(v) + '(?![a-z0-9])', text) for v in values)):
                self.link_hit = ident
                self.known_said.add(ident)
                return []
        plan = self.value_template()
        memo = ' '.join(words.lower().split())
        if memo and memo in self.link_seen:
            known = self.shop_rows(about, self.link_seen[memo])
        elif plan and words:
            tool, base, field = plan
            for query in dict.fromkeys((words, ' '.join(words.split()[:2]))):
                faults: list[str] = []
                args = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
                if faults:
                    break
                self.link_searches += 1
                reply = self.act(tool, args)
                if reply is None:
                    break
                observation = reply.get('observation')
                self.observe(tool, observation)
                self.link_seen[memo] = [i for i, _ in self.records_in(observation)]
                known = self.shop_rows(about, self.link_seen[memo])
                if self.link_seen[memo]:
                    break
        kind = self.store_kept({w for w in re.findall('[a-z0-9]{3,}', (words or about).lower())} - named)

        def of_kind(ids: list[str]) -> list[str]:
            return [i for i in ids if not kind or kind & set(re.findall('[a-z0-9]{3,}', _dump(self.rows.get(i) or {}).lower()))]
        return (of_kind(known) or of_kind(self.shop_rows(about, list(reversed(self.seen_order)))) or known)[:2]

    def anchor_view(self) -> None:
        tool = self.offer_tool()
        target = self.single_target(tool)
        got = self.trail_got if isinstance(self.trail_got, dict) else {}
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

    def offer_tool(self) -> str | None:
        return self.roles.get('offer') or self.roles.get('open')

    def reread_offers(self, lean: bool=False) -> str:
        tool = self.offer_tool()
        target = self.single_target(tool)
        pages = bool(tool and target)
        since = max(self.step - 2, self.refused_at)
        unread = self.unread_lines()
        due = self.due_lines()
        stale = [i for i in self.cart_ids() if (self.offer_seen.get(i, -99) < since or i in unread or i in due) and i not in self.gone] if pages else []
        lines = []
        if lean or (not pages) or (stale and self.left() < len(stale) + 5):
            room = self.left() - self.steps_due()
            if due and room >= 1 and self.roles.get('cart_view') and ((not pages) or len(due) > room or self.change_unread(due)):
                lines += self.view_lines()
                room -= 1
                due = self.due_lines()
            stale = [i for i in stale if (i in unread and (not lean)) or i in due][:max(0, room)]
        if not stale:
            if lines:
                self.version += 1
            return '\n'.join(lines)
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
        if lines:
            self.version += 1
        return '\n'.join(lines)

    def sold_out(self, ident: str) -> bool:
        return ident in self.unavailable or ident in self.gone

    def overrides(self, ident: str) -> list[tuple[str, str]]:
        texts: list[str] = []

        def walk(node: Any, depth: int) -> None:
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
        if self.left() <= self.tail() + 2:
            return ''
        needs = self.needs_now()
        cat_key = self.category_key()
        lines = []
        read = 0
        for line in self.cart_ids():
            number = self.owner_of(str((self.rows.get(line) or {}).get(cat_key) or '')) if cat_key else 0
            for n, need in needs:
                prop = need.partition(':')[0].strip()
                mark = f'{line}|{_words(prop)}'
                if (number and n != number) or mark in self.override_held:
                    continue
                pointer = self.note_sends(line, need)
                if not pointer:
                    continue
                self.override_held.add(mark)
                got = self.sent_value(line, need)
                read += bool(got)
                lines.append(f"the page of {line} says its {prop} comes from another listing ({pointer[:160]})" + (f'; Cairn opened that listing and it gives {got}' if got else '') + f", so the requirement '{need}' is judged on " + (got if got else f"that listing's {prop}") + f", not on {line}'s own attributes or title")
        if not lines:
            return ''
        if read == len(lines):
            return '[Cairn] ' + '; '.join(lines[:3]) + '. Keep the cart line only if that value meets the requirement; otherwise replace the line with a listing whose own attributes meet it, then check out.'
        return '[Cairn] ' + '; '.join(lines[:3]) + '. Find that listing (search its maker, seller or kind), open its page, and keep the cart line only if that value meets the requirement; otherwise replace the line with a listing whose own attributes meet it, then check out.'

    def support(self, ident: str, need: str) -> str:
        prop, _, value = need.partition(':')
        prop, value = prop.strip(), value.strip()
        wanted = _roots(value)
        record = self.full.get(ident) or {}
        if not prop or not wanted or not record or self.sent_elsewhere(ident, need):
            return ''
        block = _fact_block(record) or {}
        named = [k for k in block if _names(_stem(prop), _stem(k))]
        if named:
            return 'attr' if any((wanted <= _roots(str(block[k])) for k in named)) else ''
        title = self.title_key()
        short = [str(v) for v in block.values()] + ([str(record.get(title))] if title and record.get(title) else [])
        if any((wanted <= _roots(t) for t in short)):
            return 'attr'
        long = [str(v) for k, v in record.items() if isinstance(v, str) and k != title and len(v) > 120]
        return 'text' if any((wanted <= _roots(t) for t in long)) else ''

    @_soft('')
    def proof_hold(self) -> str:
        if self.proof_done or self.left() < max(self.max_steps // 3, self.tail() + 9) or self.rushed() or self.clock() > HUNT_BY:
            return ''
        cat_key = self.category_key()
        refs = {n for _, n in self.refs}
        words = lambda text: set(re.findall('[a-z0-9]+', str(text).lower()))
        near = lambda a, b: any((x[:6] == y[:6] for x in a for y in b if len(x) >= 5 and len(y) >= 5))
        flagged = None
        for line in self.cart_ids():
            record = self.full.get(line) or {}
            block = _fact_block(record) or {}
            label = str((self.rows.get(line) or record).get(cat_key) or '') if cat_key else ''
            number = self.owner_of(label) if label else 0
            if not number or not block:
                continue
            item = self.items[number - 1]
            for owner, need in self.needs_now():
                prop, _, value = need.partition(':')
                head, _, rest = value.partition(',')
                value = head if len(rest.split()) > 4 else value
                prop, value = prop.strip(), value.split('(')[0].strip()
                if owner != number or need in refs or not prop or not value or len(value.split()) > 4 or ',' in value or re.search('[0-9]', value) or re.search(CHEAP_LIMIT, value.lower()) or re.match('\\s*(?:not|no|without)\\b', value, re.I):
                    continue
                wanted, own = words(value), words(_words(prop))
                exact = [k for k in block if words(_words(k)) in (own, own | words(item.name))]
                qualified = [k for k in block if k not in exact and (own < words(_words(k)) or (near(own, words(_words(k))) and len(words(_words(k))) > len(own)))]
                if not wanted or exact or not qualified or any((wanted <= words(block[k]) for k in qualified)):
                    continue
                if not wanted <= words(' '.join((str(v) for v in record.values() if isinstance(v, str)))):
                    continue
                flagged = (line, number, need, value, qualified[0], wanted, own)
                break
            if flagged:
                break
        if not flagged:
            return ''
        self.proof_done = True
        line, number, need, value, key, wanted, own = flagged
        plan = self.value_template()
        noun = self.hunt_words(number)[0]
        found: list[str] = []
        if plan:
            tool, base, field = plan
            call = {**base, field: f'{value} {noun}'.strip()}
            for _ in range(3):
                if self.left() < self.tail() + 8 or self.rushed() or self.finished:
                    break
                faults: list[str] = []
                args = _shape(call, self.schemas.get(tool), 'args', faults)
                if faults:
                    break
                reply = self.act(tool, args)
                if reply is None or self.finished:
                    break
                observation = reply.get('observation')
                self.observe(tool, observation)
                found += [i for i, _ in self.records_in(observation) if i not in found]
                more = self.paging(tool, observation)
                if not more or more[3] is None:
                    break
                call = {**call, more[2]: more[3]}
        item = self.items[number - 1]
        qty = self.cart_lines.get(line, 1) if isinstance(self.cart_lines.get(line), int) else 1
        total = sum(((self.price_of(i) or 0) * (q if isinstance(q, int) else 1) for i, q in self.cart_lines.items()))
        room = (self.budget - total + (self.price_of(line) or 0) * qty) if isinstance(self.budget, (int, float)) else None
        seen = [i for i in dict.fromkeys(found + self.item_ids(number)) if i != line and i not in self.cart_ids() and self.buyable(i) and wanted <= words(_dump(self.rows.get(i) or {})) and (room is None or (self.price_of(i) or 0) * qty <= room)]
        fresh = [i for i in seen if i in found] + [i for i in seen if i not in found]
        if fresh and self.left() >= self.tail() + 6:
            self.fill_facts(fresh[:6], 6)
        index = self.fit_index()
        devices = [i for p, m in self.bound if p == number for i in self.cart_ids() if i in self.item_ids(m)]
        codes = set(index['marks'].get(devices[0], {}).get('codes') or []) if len(devices) == 1 else set()
        proposals = []
        for i in fresh[:6]:
            block = _fact_block(self.full.get(i) or {}) or {}
            stated = [k for k, v in block.items() if wanted <= words(v) and (near(own, words(_words(k))) or own <= words(_words(k)))] or [k for k, v in block.items() if wanted <= words(v)]
            if not stated:
                continue
            fits = self.fit_set(i, index) if codes else set()
            note = (' (its fits list names the device in the cart)' if any((_code_hit(p, c) for p in fits for c in codes)) else ' (its fits list does not name the device in the cart)' if fits else '') if codes else ''
            proposals.append(f'{i} at {self.price_of(i)}: {stated[0]} = {block[stated[0]]}{note}')
        if not proposals:
            return ''
        return (f'{line} ({item.name}) states "{value}" only in its title or text, while its attribute "{key}" says "{(_fact_block(self.full.get(line) or {}) or {}).get(key)}": that line may not count for "{need.split(",")[0]}". '
                + 'Read listings of that kind whose attributes state it: ' + '; '.join(proposals[:4]) + '. Swap in the first one that meets every requirement in force (and works with the device in the cart), then check out; if none does, keep the cart and check out.')

    @_soft('')
    def slice_hold(self) -> str:
        pick = self.brief.get('pick')
        measure = str(self.brief.get('pick_measure') or '').strip()
        if self.slice_done or pick not in ('most', 'least') or not measure or self.clock() > HUNT_BY or self.left() < self.tail() + 11 or self.rushed():
            return ''
        self.slice_done = True
        plan = self.value_template()
        if not plan:
            return ''
        tool, base, field = plan
        cat_key, title = (self.category_key(), self.title_key())
        best = 'lowest' if pick == 'least' else 'highest'

        def measured(ident: str) -> tuple[float | None, str]:
            block = _fact_block(self.full.get(ident) or {}) or {}
            key = next((k for k in block if _names(_stem(measure), _stem(k))), None)
            figure = re.search('\\d+(?:\\.\\d+)?', str(block.get(key))) if key else None
            return (float(figure.group(0)) if figure else None, f'{key}: {block[key]}' if key else f'{measure} not stated')
        reports = []
        added = 0
        for number, item in enumerate(self.items, 1):
            limits = []
            for owner, need in self.needs_now():
                prop, _, value = need.partition(':')
                floor = re.search(FLOOR, value.strip().lower()) if owner == number else None
                figure = re.match('\\d+(?:\\.\\d+)?', floor.group(1)) if floor else None
                if not figure:
                    continue
                hits = 0
                for ident in self.item_ids(number):
                    block = _fact_block(self.full.get(ident) or {}) or {}
                    whole = next((m.group(0) for k, v in block.items() if _names(_stem(prop), _stem(k)) for m in [re.match('\\d+', str(v))] if m), None)
                    if whole and title and re.search('(?<![0-9.])' + whole + '(?![0-9])', str((self.full.get(ident) or {}).get(title) or '')):
                        hits += 1
                if hits >= 2:
                    limits.append((hits, float(figure.group(0)), prop.strip()))
            if not limits:
                continue
            _, limit, prop = max(limits)
            own = _roots(item.name) | _roots(item.shelf or '')
            word = next((w for a in reversed(self.searched) for v in a.values() if isinstance(v, str) for w in re.findall('[a-z]{4,}', v.lower()) if _roots(w) & own), '') or self.hunt_words(number)[0]
            if not word:
                continue
            kept: list[str] = []
            start = int(limit) + 1
            for n in range(start, start + 8):
                if self.left() < self.tail() + 8 or self.rushed() or self.finished or self.clock() > HUNT_BY:
                    break
                faults: list[str] = []
                args = _shape({**base, field: f'{word} {n}'}, self.schemas.get(tool), 'args', faults)
                if faults:
                    break
                reply = self.act(tool, args)
                if reply is None or self.finished:
                    break
                observation = reply.get('observation')
                self.observe(tool, observation)
                for ident, row in self.records_in(observation):
                    if ident in kept or ident in self.cart_ids() or not self.buyable(ident):
                        continue
                    if title and not re.search('(?<![0-9.])' + str(n) + '(?![0-9])', str(row.get(title) or '')):
                        continue
                    if cat_key and not self.owns(item, str(row.get(cat_key) or '')):
                        continue
                    if isinstance(self.budget, (int, float)) and (self.price_of(ident) or 0) > self.budget:
                        continue
                    kept.append(ident)
            if kept and self.left() >= self.tail() + 4:
                self.fill_facts([i for i in kept if i not in self.full][:12], 12)
            added += len(kept)
            pool = list(dict.fromkeys([i for i in self.cart_ids() if i in self.item_ids(number)] + [i for i in kept if i in self.full]))
            ranked = sorted(pool, key=lambda i: (measured(i)[0] is None, (measured(i)[0] or 0) * (1 if pick == 'least' else -1)))
            lines = []
            for ident in ranked[:10]:
                block = _fact_block(self.full.get(ident) or {}) or {}
                shows = '; '.join((f'{k}: {v}' for k, v in block.items() if any((o == number and _names(_stem(n.partition(':')[0]), _stem(k)) for o, n in self.needs_now()))))
                lines.append(f'{ident} at {self.price_of(ident)}: {measured(ident)[1]}' + (f' | {shows}' if shows else '') + (' (in the cart)' if ident in self.cart_ids() else ''))
            reports.append(f'{item.name}: Cairn searched "{word} N" for N = {start} to {start + 7} ({len(kept)} rows carrying that figure in the title, read). Ranked by {measure}, {best} first:\n' + '\n'.join(lines))
        if not reports or not added:
            return ''
        return f'The pick is the {best} {measure} among fitting listings, and the listings read so far may not cover the shelf. ' + '\n'.join(reports) + f'\nPut the listing that meets every requirement in force with the {best} {measure} in the cart (check its attributes; convert units before comparing), then check out.'

    def free_text_lines(self, flagged: set[str]) -> list[str]:
        if self.left() <= self.tail() + 3:
            return []
        cat_key = self.category_key()
        refs = {n for _, n in self.refs}
        notes = []
        for line in self.cart_ids():
            label = str((self.rows.get(line) or self.full.get(line) or {}).get(cat_key) or '') if cat_key else ''
            number = self.owner_of(label) if label else 0
            if not number or line in flagged:
                continue
            for owner, need in self.needs_now():
                got = str(self.ref_values.get(need) or '').strip()
                if need in refs and _chain_wanted(self.__dict__, need):
                    need = need.partition(':')[0].strip() + ': ' + got
                value = need.partition(':')[2].strip()
                if owner != number or need in refs or re.search('[0-9]', value) or re.search(CHEAP_LIMIT, value.lower()) or re.match('\\s*(?:not|no|without)\\b', value, re.I):
                    continue
                if self.support(line, need) != 'text':
                    continue
                better = [i for i in self.item_ids(number) if i != line and i in self.full and self.buyable(i) and self.support(i, need) == 'attr']
                if better:
                    flagged.add(line)
                    better.sort(key=lambda i: (self.price_of(i) is None, self.price_of(i) or 0))
                    notes.append(f'{line} does not show "{need}": only its description says it, while {", ".join(better[:3])} (read for the same item) state it in an attribute or the title. Take {line} out and cart the best of those that meets every requirement' + (' (the cheapest of them; a cheaper listing that says it only in its description does not count)' if self.brief.get('pick') == 'cheapest' else '') + '.')
                    break
        return notes

    def shows_need(self, ident: str, need: str) -> str:
        prop, _, value = need.partition(':')
        prop, value = prop.strip(), value.strip()
        if any((_same_prop(prop, p) for p, _ in self.overrides(ident))):
            return ''
        value = '' if self.sent_elsewhere(ident, need) else value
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
        if self.said_in(ident, need)[0] not in ('own', 'field') and self.ranked_out(ident, self.line_item(ident), need, self.staters(ident, self.line_item(ident), need)):
            return ''
        texts = [str(v) for v in record.values() if isinstance(v, str)] + [str(v) for v in block.values()]
        return f'"{value}" in its text' if any((wanted <= _roots(t) for t in texts)) else ''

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
                if cost is None or cost >= price or (best and cost >= best[1]) or self.over_cap(ident, number):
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
        parts = [f"{b[0]} at {b[1]:g} (opened; its record shows " + ('; '.join(b[2]) if b[2] else 'the item\'s category') + f") is cheaper than the cart line {line} at {price:g} in the same category" for line, price, _, b in found]
        swaps = '; '.join((f'take out {line} and add {b[0]} at {n} unit(s)' for line, _, n, b in found))
        return '[Cairn] The pick rule is the cheapest. ' + '. '.join(parts) + f'. Unless its record breaks a requirement in force, {swaps} (the cart tool\'s own way), then check out.'

    def swap_hint(self) -> str:
        lost = [i for i in self.cart_ids() if i not in self.gone and self.sold_out(i)]
        if not lost:
            return ''
        for ident in lost:
            self.gone[ident] = self.step
        self.leads = [i for i in self.leads if i not in lost]
        self.version += 1
        picks = self.replacements(lost)
        text = f"[Cairn] Sold out now: {', '.join(lost)} (the store shows it cannot be bought). It will not come back, so do not open it again."
        proven = [p for p in picks if self.proven(p)]
        if picks and not proven and self.left() > 6:
            return text + f" The listings read so far that look like replacements ({', '.join(picks[:3])}) do not state every requirement in their own attributes, so they are unproven. Read more listings of that kind (its category and the next pages of your searches) and take one whose attributes state each requirement; then take the sold-out line out and check out."
        picks = proven or picks
        if picks and self.left() <= 6:
            return text + f" Few steps are left: in this turn add {picks[0]} at the requested quantity and remove the sold-out line (two calls), then check out. Other listings already read that appear to fit: {', '.join(picks[1:]) or 'none'}."
        if picks and self.brief.get('pick') == 'cheapest':
            return text + f" Listings already read that appear to fit that item instead, cheapest first: {', '.join(picks)}. The pick rule is the cheapest, so unless you have already seen the whole fitting set, run one search under {picks[0]}'s price (the search's maximum price, if it has one) before you swap the sold-out line for the cheapest fitting listing."
        if picks:
            return text + f" Listings already read that appear to fit that item instead: {', '.join(picks)}. In this turn take the sold-out line out of the cart and add {picks[0]} at the requested quantity, then check out."
        return text + ' Remove that line from the cart and add the best other listing that fits; search for one if none you have read fits.'

    def proven(self, ident: str) -> bool:
        record = self.full.get(ident)
        cat_key = self.category_key()
        if not record:
            return False
        number = self.owner_of(str(record.get(cat_key) or '')) if cat_key else 0
        if not number:
            return True
        block = _fact_block(record) or {}
        refs = {n for _, n in self.refs}
        for owner, need in self.needs_now():
            prop = need.partition(':')[0].strip()
            if owner != number or need in refs or not prop or _barred(need.partition(':')[2]):
                continue
            carried = any((other != ident and any((_names(_stem(prop), _stem(k)) for k in (_fact_block(self.full.get(other) or {}) or {}))) for other in self.item_ids(number) if other in self.full))
            if carried and not any((_names(_stem(prop), _stem(k)) for k in block)):
                return False
        return True

    def find_sold(self) -> str:
        ids = [i for i in self.cart_ids() if i not in self.gone]
        if any((self.sold_out(i) for i in ids)):
            return ''
        if len(ids) == 1:
            self.unavailable.add(ids[0])
            return ''
        return self.reread_offers() if ids else ''

    def replacements(self, lost: list[str]) -> list[str]:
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
        return ranked[:4]

    def audit(self) -> str:
        if self.audited or not self.judges():
            return ''
        self.audited = True
        got = self.audit_call()
        named = self.audit_fits(got)
        tried: set[str] = set()
        rechecked = False
        for _ in range(AUDIT_ROUNDS):
            if len(named) >= len(self.items):
                break
            rows = [str(i) for i in _items((got or {}).get('open')) if str(i) in self.rows and str(i) not in self.opened and str(i) not in tried and (not self.sold_out(str(i)))]
            if not rows:
                break
            tried.update(rows)
            rows = self.fit_first(rows)
            if not self.open_rows(rows, 3, lean=True):
                break
            got = self.audit_call(light=True)
            named = self.audit_fits(got)
            rechecked = bool(named)
        if not named:
            return ''
        self.lead_items = named
        self.leads = [i for ids in named.values() for i in ids]
        said = 'A careful review thinks these listings may fit: ' + '; '.join((f"item {k}: {', '.join(v)}" for k, v in named.items())) + (f" ({got.get('reason')})" if got.get('reason') else '')
        opened = [i for i in self.leads if i in self.full][:3]
        if opened:
            said += '.\nAlready opened (no step needed to read them again):\n' + '\n'.join((f'{i}: ' + self.record_of(i)[:700] for i in opened))
        if rechecked and opened and len(named) >= len(self.items):
            picks = [ids[0] for ids in named.values() if ids]
            self.check_cart(picks, SPEND_HARD)
            if self.verdicts.get(self.check_key(picks)):
                self.confirmed = picks[0]
                return 'An independent check of these listings\' records says they meet every requirement: ' + ', '.join(picks) + '.\nAlready opened (no step needed to read them again):\n' + '\n'.join((f'{i}: ' + self.record_of(i)[:700] for i in picks if i in self.full)) + '\nPut them in the cart at the requested quantities and check out now; end without a purchase only if a record shown here clearly breaks a requirement.'
        return said + '\nOpen the ones not shown here and buy what truly fits; end without a purchase only if each one fails.'

    def audit_call(self, light: bool=False) -> dict[str, Any] | None:
        records = []
        walked = set(self.walk_rows)
        for ident in sorted(reversed(self.seen_order), key=lambda i: (i not in self.full, i not in walked)):
            if self.sold_out(ident):
                continue
            record = self.full.get(ident) if ident in self.full else None
            records.append('OPENED ' + _dump(_clip_end(record, 200))[:1200] if record else 'ROW ' + _dump(_clip_end(self.rows.get(ident), 120))[:500])
            if len(records) >= 30:
                break
        if not records:
            return None
        prompt = AUDIT + '\n\nREQUEST:\n' + self.request + '\n\nREQUIREMENTS IN FORCE:\n' + self.ledger()
        prompt += '\n\nLISTING RECORDS SEEN (newest first):\n' + '\n'.join(records)
        prompt += self.stand_text([i for i in reversed(self.seen_order) if i in self.full and (not self.sold_out(i))][:30])
        prompt += self.fit_joined([i for i in self.seen_order if not self.sold_out(i)])
        judges = self.judges()
        if light:
            got = self.ask_json(prompt, [LIGHT] if self.cost < SPEND_HARD + AUDIT_ROOM else [], 4000)
            return got
        got = self.ask_json(prompt, [LIGHT] if judges else [], 4000)
        if HEAVY in judges and not self.no_credit and not self.audit_fits(got):
            got = self.ask_json(prompt, [HEAVY], 4000) or got
        return got

    def audit_fits(self, got: dict[str, Any] | None) -> dict[str, list[str]]:
        fits = (got or {}).get('fits')
        if not isinstance(fits, dict):
            return {}
        named = {str(k): [str(i) for i in _items(v) if str(i) in self.rows and (not self.sold_out(str(i)))][:4] for k, v in fits.items()}
        return {k: v for k, v in named.items() if v}

    def open_rows(self, rows: list[str], most: int=2, lean: bool=False) -> bool:
        many, joiner = (self.compare_target(), self.roles.get('compare'))
        tool = self.facts_tool()
        target = self.single_target(tool)
        if many and joiner and (not self.compare_bare()):
            plan = [(joiner, {many: rows[:self.compare_room()]})]
        elif tool and target:
            plan = [(tool, {target: i}) for i in rows[:most]]
        else:
            return False
        cart_steps = len(self.cart_calls({f'#{n}': 1 for n, _ in enumerate(self.items)}, []) or self.items)
        if self.left() < len(plan) + (cart_steps + 1 if lean else max(5, self.tail() + cart_steps)):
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
        return len(self.full) > before

    def cart_calls(self, lines: dict[str, int], drop: list[str]) -> list[dict[str, Any]] | None:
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
        texts = [k for k, s in props.items() if isinstance(s, dict) and 'string' in _kinds(s) and ('enum' not in s)]
        target = next((k for t, k in sorted(self.id_args) if t == name and k in texts), None) or next((k for k in schema.get('required') or [] if k in texts), None) or (texts[0] if len(texts) == 1 else None)
        count = next((k for k, s in props.items() if isinstance(s, dict) and 'integer' in _kinds(s)), None)
        mode = next((k for k, s in props.items() if isinstance(s, dict) and isinstance(s.get('enum'), list) and (len(s['enum']) >= 2)), None)
        if not target:
            return None
        calls: list[dict[str, Any]] = []
        for ident in drop:
            have = self.cart_lines.get(ident, 1)
            if mode:
                calls.append({target: ident, mode: self.cart_option(props[mode]['enum'], True), **({count: have} if count else {})})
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
            calls.append({target: ident, **({mode: self.cart_option(props[mode]['enum'], False)} if mode else {}), **({count: want} if count else {})})
        return calls

    def complete_cart(self) -> str:
        cart, buy = (self.roles.get('cart'), self.roles.get('buy'))
        if self.completed or not self.confirmed or self.sold_out(self.confirmed) or (not cart) or (not buy):
            return ''
        self.completed = True
        cat_key = self.category_key()

        def kind(ident: str) -> str:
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
        self.check_cart(list(lines), SPEND_HARD)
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
                self.check_cart(list(lines), SPEND_HARD)
                if not self.verdicts.get(self.check_key(list(lines))) or self.left() < 1 or self.finished or any((self.sold_out(i) for i in lines)):
                    break
            go, said = self.gate('order')
            if said:
                replies.append(said)
            if not go:
                break
            reply = self.act(buy, args)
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
        if name != self.roles.get('buy'):
            return False
        fixed = self.brief.get('buy_args') if isinstance(self.brief.get('buy_args'), dict) else {}
        return all((args.get(k) == v for k, v in fixed.items()))

    def is_refuse(self, name: str, args: dict[str, Any]) -> bool:
        if name != self.roles.get('refuse'):
            return False
        fixed = self.brief.get('refuse_args') if isinstance(self.brief.get('refuse_args'), dict) else {}
        return all((args.get(k) == v for k, v in fixed.items()))

    def offered(self) -> list[dict[str, Any]]:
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
        if name not in {self.roles.get(r) for r in ('cart', 'open', 'offer', 'compare')} - {None} or not self.id_key:
            return (args, '')
        props = (self.schemas.get(name) or {}).get('properties') or {}
        free = [k for k, v in props.items() if isinstance(v, dict) and ('string' in _kinds(v) or 'array' in _kinds(v)) and ('enum' not in v)]
        if len(free) != 1 or (name != self.roles.get('cart') and (name, free[0]) not in self.id_args):
            return (args, '')

        def fix(value: Any) -> tuple[Any, str]:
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

    def cart_sets(self, name: str) -> bool:
        known = set((self.__dict__.get('cart_modes') or {}).values()) & {'exact', 'plus'}
        if known:
            return known == {'exact'}
        props = self.schemas.get(name, {}).get('properties') or {}
        if any((isinstance(s, dict) and isinstance(s.get('enum'), list) and (len(s['enum']) >= 2) for s in props.values())):
            return False
        return any((isinstance(s, dict) and 'integer' in _kinds(s) and (s.get('minimum') == 0) for s in props.values()))

    def whole_removal(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        spec = self.schemas.get(name, {}).get('properties') or {}
        count = next((k for k, v in spec.items() if isinstance(v, dict) and 'integer' in _kinds(v)), None)
        removal = self.cart_kind(name, args) == 'less'
        ident = next((v for v in args.values() if isinstance(v, str) and v in self.cart_lines), None)
        return {**args, count: min(self.cart_lines[ident], spec[count].get('maximum', self.cart_lines[ident]))} if count and removal and ident and count not in args else args

    def note_cart(self, name: str, args: dict[str, Any]) -> None:
        self.cart_touched = True
        self.cart_at = self.step
        spec = self.schemas.get(name, {}).get('properties') or {}
        removal = False
        for key, value in args.items():
            options = (spec.get(key) or {}).get('enum')
            if isinstance(options, list) and len(options) >= 2 and (value in options[1:]):
                removal = True
        if self.__dict__.get('cart_modes'):
            removal = self.cart_kind(name, args) == 'less'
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
        for ident, _ in lines:
            self.line_at[ident] = self.step
        if whole:
            self.cart_lines = {i: c for i, c in lines if c and c > 0}
            return
        sets = self.cart_sets(name)
        said = self.cart_reply(name, args, [i for i, _ in lines])
        for ident, count in lines:
            have = self.cart_lines.get(ident, 0)
            if ident in said and self.learn_cart(name, args, have, count, said[ident]):
                if said[ident] > 0:
                    self.cart_lines[ident] = said[ident]
                else:
                    self.cart_lines.pop(ident, None)
                continue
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
        rows = self.records_in(observation)
        text = _dump(_clip_end(observation, (LIST_CHARS if len(rows) >= 2 else SHOW_CHARS) if rows else TEXT_CHARS))
        if len(text) > OBS_LIMIT:
            text = text[:OBS_LIMIT] + '...(cut)'
        return text

    def compare_target(self) -> str | None:
        schema = self.schemas.get(self.roles.get('compare') or '') or {}
        props = schema.get('properties') or {}
        target = next((k for k, v in props.items() if isinstance(v, dict) and 'array' in _kinds(v)), None)
        if not target or any((k != target for k in schema.get('required') or [])):
            return None
        return target

    def compare_room(self) -> int:
        spec = ((self.schemas.get(self.roles.get('compare') or '') or {}).get('properties') or {}).get(self.compare_target() or '') or {}
        if isinstance(spec.get('maxItems'), int) and (not (self.compare_bad and self.compare_bad <= spec['maxItems'])):
            return spec['maxItems']
        if self.compare_bad:
            return max(2, min(self.compare_bad - 1, max(self.compare_ok, (self.compare_bad + 1) // 2)))
        return max(4, self.compare_ok)

    def side_hit(self, ids: list[Any], observation: Any) -> bool:
        shown = _dump(observation)
        named = any((str(i) in shown for i in ids))
        try:
            got = {str(i) for i, _ in self.records_in(observation)}
            if got:
                return any((str(i) in got for i in ids))
            body = _unwrapped(observation)
            inner = [v for v in body.values() if isinstance(v, dict)] if isinstance(body, dict) else []
            if len(inner) == 1 and all((isinstance(v, dict) or (isinstance(v, list) and all((isinstance(x, str) for x in v))) for v in body.values())):
                body = inner[0]
            if _failed(body) or (isinstance(body, dict) and (not any((isinstance(v, (list, dict)) and v for v in body.values())))):
                return False
            return named
        except Exception:
            return named

    def join_opens(self, calls: list[dict[str, Any]]) -> list[dict[str, Any]]:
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
        return out

    def run_calls(self, calls: list[dict[str, Any]]) -> list[tuple[str, str]]:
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
            if name == self.roles.get('cart'):
                args = self.whole_removal(name, args)
            trimmed = ''
            many = self.compare_target() if name == self.roles.get('compare') else None
            if many and isinstance(args.get(many), list) and (len(args[many]) > self.compare_room()) and self.compare_bad:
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
            if name == self.roles.get('search'):
                spent = self.code_spent(args)
                if spent:
                    out.append((cid, f'Not run (no step used): a search by {spent} alone came back empty here: the search of this store leaves such codes unread. Search by product words and values and read the codes on the rows.'))
                    continue
                probe = self.code_probe(args)
                if probe:
                    trimmed += f"\n[Cairn] Sent the code alone ({_dump(probe)}) to learn whether this store's search reads such codes; {_dump(args)} was the call you sent."
                    args = probe
            if name == self.roles.get('search') and self.codes_dead and self.names_code(args):
                out.append((cid, 'Not run (no step used): this store\'s search found nothing for a model or part code. Search by words and values, list the category, and read the codes on the rows.'))
                continue
            if name == self.roles.get('search') and self.wild_dead() and _wild_codes(args):
                out.append((cid, 'Not run (no step used): searches by a code with x for some digits found nothing twice in this store. Search by words and values, list the category, and read the codes on the rows.'))
                continue
            if name not in plain_jobs:
                fixed = self.mode_fix(name, args)
                if fixed and fixed[2]:
                    out.append((cid, 'Not run (no step used): ' + fixed[2]))
                    continue
                if fixed and fixed[0] != args:
                    trimmed += fixed[1]
                    args = fixed[0]
            if name == self.roles.get('search'):
                swap = _mode_swap(self.__dict__.get('mode_log') or [], self.schemas.get(name), args, self.arg_roles(name))
                if swap:
                    trimmed += f"\n[Cairn] Sent with {_dump(swap)} instead of {_dump({k: args[k] for k in swap})}: in this store that mode found nothing without its filter twice, while {_dump(swap)} found listings."
                    args = {**args, **swap}
            if name == self.roles.get('search') and self.lone_store():
                plan = self.value_template()
                word = args.get(plan[2]) if plan and plan[0] == name else None
                part = _hyphen_part(word.strip().lower(), self.word_hits) if isinstance(word, str) and len(word.split()) == 1 else ''
                if part:
                    trimmed += f"\n[Cairn] Searched '{part}' for '{word.strip()}': this store's search takes any word and splits a word at its hyphen, so '{word.strip()}' would bring every listing that carries either part."
                    args = {**args, plan[2]: part}
            if name not in plain_jobs:
                args, cut = self.win_send(name, args)
                trimmed += cut
            if name == self.roles.get('search'):
                junk = self.junk_words(args)
                if junk:
                    out.append((cid, 'Not run (no step used): ' + junk))
                    continue
            if name == self.roles.get('cart') and self.left() <= 2:
                bare = self.leaves_bare(name, args, calls[index + 1:])
                if bare:
                    out.append((cid, f'Not run (no step used): {self.left()} steps are left, and this call would leave {bare} without any line. Keep that line, or send the line standing in for it in this same batch of calls.'))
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
            repeat = self.win_again(name, args) if name == self.roles.get('search') and (not ending) else ''
            if repeat:
                out.append((cid, repeat))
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
            if self.is_buy(name, args):
                short = self.basket_short(True)
                if short:
                    out.append((cid, 'Not run: ' + short + ', and a purchase that lacks a line for any requested item cannot be right. Give every requested item its line first; end without a purchase only if your search showed that an item has no fitting listing.\nCart now: ' + self.cart_text()))
                    continue
            if ending and self.left() > 2:
                if self.is_buy(name, args) and self.told_kept():
                    kept = self.keep_hold()
                    if kept:
                        out.append((cid, 'Not run yet (no step used). ' + kept + '\nCart now: ' + self.cart_text()))
                        continue
                elif self.is_buy(name, args):
                    hunted = self.hunt_cheaper()
                    wider = self.wider_hold()
                    if wider:
                        out.append((cid, wider + '\nCart now: ' + self.cart_text()))
                        continue
                    reread = self.reread_offers()
                    if self.note_sold:
                        self.find_sold()
                    over = self.over_hold()
                    if over:
                        out.append((cid, 'Not run yet (no step used). ' + over + '\nCart now: ' + self.cart_text()))
                        continue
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
                    weak = self.free_text_lines(self.free_held)
                    if weak:
                        out.append((cid, 'Not run yet (no step used). ' + ' '.join(weak) + '\nCart now: ' + self.cart_text()))
                        continue
                    sliced = self.slice_hold()
                    if sliced:
                        out.append((cid, 'Not run yet (no step used). ' + sliced + '\nCart now: ' + self.cart_text()))
                        continue
                    proof = self.proof_hold()
                    if proof:
                        out.append((cid, 'Not run yet (no step used). ' + proof + '\nCart now: ' + self.cart_text()))
                        continue
                    misfit = self.fit_faults() if self.fit_holds < 2 and self.left() > self.tail() + 3 else []
                    if misfit:
                        self.fit_holds += 1
                        out.append((cid, 'Not run yet (no step used). A part in the cart does not work with the device in the cart: ' + '; '.join(misfit[:3]) + '. Swap the part (or the device), then check out.\nCart now: ' + self.cart_text()))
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
                        out.append((cid, 'Not run yet (no step used). The cart does not match the request yet: ' + '; '.join(faults[:6]) + ". Fix those lines (the cart tool's own way to add or take off units), then check out.\nCart now: " + self.cart_text()))
                        continue
                    lines = self.cart_ids()
                    read = self.fill_facts(lines, self.tail() + (1 if len(lines) >= 2 else 3))
                    moved = self.override_hint()
                    if moved:
                        seen = "Cairn read these listings' attributes (one step each):\n" + '\n'.join(read) + '\n' if read else ''
                        out.append((cid, 'Not run yet. ' + seen + moved + '\nCart now: ' + self.cart_text()))
                        continue
                    self.show_links(lines, self.tail() + 1)
                    read += self.cheaper_rows()
                    verdict = self.check_cart()
                    if verdict:
                        seen = "Cairn read these listings' attributes for the check (one step each):\n" + '\n'.join(read) + '\n' if read else ''
                        seen = (hunted + ' ' + self.below_cart() + '\n' if hunted else '') + seen
                        out.append((cid, 'Not run yet. ' + chain + seen + verdict + '\nCart now: ' + self.cart_text()))
                        continue
                    cheap = self.cheaper_fit_hint()
                    if cheap:
                        out.append((cid, 'Not run yet (no step used). ' + cheap + '\nCart now: ' + self.cart_text()))
                        continue
                    swapped = self.cheaper_set()
                    if swapped:
                        self.queued.append(swapped)
                    if reread and self.cost > self.spend_room()[0]:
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
                        out.append((cid, 'Not run yet (no step used). The review found listings that appear to fit: ' + ', '.join(self.leads) + '. Open them if needed, put the best fitting one in the cart (respecting the pick rule) and check out. End without a purchase only if each of them clearly fails a requirement; then say which one in your text and send the ending call again.'))
                        continue
                    if self.leads and self.left() > 4 and (self.refuse_blocks == 1):
                        self.refuse_blocks = 2
                        first = self.leads[0]
                        self.check_cart([first], SPEND_HARD)
                        if self.verdicts.get(self.check_key([first])) and first in self.leads:
                            self.confirmed = first
                            out.append((cid, f"Not run yet (no step used). An independent check of {first}'s records says it meets every requirement. Add it to the cart at the requested quantity and check out; end without a purchase only if its record clearly breaks a requirement."))
                            continue
            if self.is_refuse(name, args) and self.left() <= 5 and (not self.late_held):
                lines = [i for i in self.built if not self.sold_out(i)]
                fresh = self.cart_view is not None and self.cart_seen_at >= self.cart_at
                missing = [i for i in lines if i not in self.cart_ids() or (i in self.dropped and (not fresh))]
                if len(lines) >= len(self.items) and len(missing) + 1 <= self.left():
                    self.late_held = True
                    redo = f"Put {', '.join(missing)} back in the cart at the requested quantities, then check out." if missing else 'Check out the cart as it is.'
                    out.append((cid, 'Not run yet (no step used). Ending without a purchase earns nothing when the store has a fitting listing, and running short of steps does not show that it has none. ' + redo + ' End without a purchase only if your search showed that some requested item has no listing that meets its requirements; then send the ending call again.'))
                    continue
            if self.is_refuse(name, args) and (not self.leads) and (not self.pushed) and (self.left() > self.max_steps // 3):
                self.pushed = True
                out.append((cid, f"Not run yet (no step used). {self.left()} steps are still left, so search in ways you have not tried before ending: browse the category of each requested item and page through it with the token or offset the store returns, try single-word value queries and the property's other names, and open the listings that might fit. End without a purchase only after that."))
                continue
            if self.is_refuse(name, args):
                done = self.complete_cart()
                if done:
                    out.append((cid, done + (' [episode finished]' if self.finished else '')))
                    continue
                args = self.quiet(name, args)
            if self.is_buy(name, args):
                late = self.km_late_question()
                if late:
                    out.append((cid, 'Not run yet. ' + late + '\nCart now: ' + self.cart_text()))
                    continue
            if self.is_buy(name, args):
                if self.left() <= 2:
                    self.reread_offers(True)
                short = self.basket_short()
                if short:
                    out.append((cid, 'Not run: ' + short + ', and a purchase that lacks a line for any requested item cannot be right. Give every requested item its line first; end without a purchase only if your search showed that an item has no fitting listing.\nCart now: ' + self.cart_text()))
                    continue
            if ending and self.left() >= 2:
                go, said = self.gate('order' if self.is_buy(name, args) else 'end')
                if not go:
                    out.append((cid, 'Not run yet. ' + said + '\nCart now: ' + self.cart_text()))
                    continue
                if said:
                    trimmed = '\n[Cairn] ' + said + trimmed
            if ending and self.is_buy(name, args) and self.left() == 2 and not self.anchor_done:
                self.anchor_view()
            if self.is_refuse(name, args) and self.rescue_due():
                saved = self.rescue_order()
                if saved:
                    out.append((cid, saved + (' [episode finished]' if self.finished else '')))
                    continue
            reply = self.act(name, args)
            if reply is None:
                out.append((cid, 'The call failed (network or server). You may try again.'))
                continue
            observation = reply.get('observation')
            if many and isinstance(args.get(many), list) and (len(args[many]) > 1):
                if not self.side_hit(args[many], observation):
                    self.compare_bad = min(self.compare_bad or 999, len(args[many]))
                    trimmed += f'\n[Cairn] The side-by-side view showed nothing for {len(args[many])} listings: send at most {self.compare_room()} per call.'
                else:
                    self.compare_ok = max(self.compare_ok, len(args[many]))
            self.recent = (self.recent + [mark])[-3:]
            self.id_args.update(((name, k) for k, v in args.items() if (v if isinstance(v, list) else [v]) and all((isinstance(x, str) and x in self.rows for x in (v if isinstance(v, list) else [v])))))
            self.absorb(observation)
            if name == self.roles.get('compare'):
                rows = self.records_in(observation)
                if rows:
                    self.facts_from[name] = self.facts_from.get(name, False) or any((_fact_block(r) for _, r in rows))
            if name in readers - {self.roles.get('search')}:
                self.note_view(name, observation)
            plain = {tool for job, tool in self.roles.items() if job != 'search'}
            paged = self.more_pages(name, args, observation) if name not in plain and (not ending) else ''
            paged += self.page_ahead(name, args, observation) if name not in plain and (not ending) and (not paged) else ''
            paged += self.last_page_first(name, args, observation) if fresh and (not ending) else ''
            again = self.mode_resend(name, args, observation) if name == self.roles.get('search') and (not ending) else ''
            paged += again
            paged += self.shorter_search(name, args, observation) if name not in plain and (not ending) and (not again) else ''
            paged += self.win_probe(name) if name not in plain and (not ending) else ''
            paged += self.probe_here(name, args, observation) if name not in plain and (not ending) else ''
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
                self.note_cart(name, args)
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
            if name == self.roles.get('search'):
                self.code_seen(args, observation)
            if name not in plain:
                self.role_learn(name, args, observation)
                trimmed += self.label_note(name, args, observation)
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
            text = self.show(observation) + paged + trimmed
            if name not in plain and (not ending):
                text += self.cheapest_here([observation] + self.paged_obs) + self.cap_ignored(name, args, observation)
            base = text
            proof = self.evidence(observation)
            if proof:
                text += '\n' + proof
            if name == self.roles.get('cart') and any((_count(v) == 0 for v in args.values() if not isinstance(v, str))):
                if any((isinstance(v, str) and v in self.rows and _in_rows(observation, v) for v in args.values())):
                    text += '\n[Cairn] A count of 0 left that line in the cart: this tool adds the count to the line, so a negative count takes units off.'
            if name == self.roles.get('cart') and not self.finished:
                weak = self.free_text_lines(self.free_noted)
                if weak:
                    text += '\n[Cairn: evidence] ' + ' '.join(weak)
            self.note_sold = False
            lines = self.loose_lines(observation)
            if lines:
                meaning = self.take_note(lines)
                if meaning:
                    text += '\n[note read] ' + meaning + '. Apply this change to your picks before checking out.'
            refused = self.is_buy(name, args) and (not reply.get('finished'))
            again = refused and any((line in self.spoken(observation) for line in self.sold_lines))
            loose = self.note_sold and (refused or (not self.note_named and (not self.is_buy(name, args))))
            if (loose or again) and self.cart_ids() and (not self.finished):
                seen = self.find_sold()
                if seen:
                    text += "\n[Cairn re-read the cart's lines after the refusal]\n" + seen
            if refused and (not self.finished):
                text += self.twin_swap()
                if self.finished:
                    text += ' [episode finished]'
            if refused and (not self.finished):
                text += self.refusal_note()
            if refused and self.brief.get('pick') == 'cheapest' and (not self.finished) and (not self.told_kept()):
                hunted = self.hunt_cheaper(True)
                if hunted:
                    read = self.cheaper_rows()
                    text += '\n[Cairn searched again for the lowest price under the requirements now in force]\n' + hunted + ' ' + self.below_cart() + ('\n' + '\n'.join(read) if read else '')
            self.note_sold = False
            swap = self.swap_hint()
            if swap:
                text += '\n' + swap
            if name == self.roles.get('cart') and (self.bound or self.device_codes()) and not self.finished:
                misfit = self.fit_faults()
                if misfit:
                    text += '\n[Cairn] These lines do not work together yet: ' + '; '.join(misfit)
            if self.__dict__.get('u1_due') and (not self.finished) and (not self.told_kept()):
                text += self.u1_repick()
            if self.queued:
                text += "\n[notes seen on Cairn's own calls] " + ' | '.join(self.queued)
                self.queued = []
            if name in readers:
                self.read_cache[mark] = (self.version, self.step, base)
            if name == self.roles.get('search'):
                self.win_keep(name, args, base)
                self.note_shelf(name, args, observation)
            if reply.get('finished'):
                text += ' [episode finished]'
            out.append((cid, text))
        return out

    def can_refuse(self) -> bool:
        refuse = self.roles.get('refuse')
        if not refuse:
            return False
        faults: list[str] = []
        _shape(self.quiet(refuse, dict(self.brief.get('refuse_args') or {})), self.schemas.get(refuse), 'args', faults)
        return not faults

    def rescue_due(self) -> bool:
        if self.__dict__.get('rescue_tried') or not self.items or not self.roles.get('cart') or not self.roles.get('buy'):
            return False
        return bool(self.__dict__.get('change_seen')) or self.main_held() or self.owned_held() or self.whole_held()

    def whole_held(self) -> bool:
        if self.bound or self.device_codes() or not self.category_key() or not self.items:
            return False
        now = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        return bool(now) and all((any((i in now for i in self.item_ids(n))) for n in range(1, len(self.items) + 1)))

    def title_of(self, ident: str) -> str:
        key = self.title_key()
        return str((self.rows.get(ident) or {}).get(key) or '').strip().lower() if key else ''

    def rescue_plan(self) -> tuple[dict[str, int], list[str]] | None:
        if not self.category_key():
            return None
        pick = self.brief.get('pick')
        now = self.cart_ids()
        live = [i for i in now if not self.sold_out(i) and i not in self.gone]
        drop = [i for i in now if i not in live]
        mains = {m for _, m in self.bound}
        order = sorted(range(1, len(self.items) + 1), key=lambda n: (n not in mains, n))
        index = self.fit_index() if self.bound else None
        lines: dict[str, int] = {}
        chosen: dict[int, str] = {}
        for number in order:
            mine = self.item_ids(number)
            held = [i for i in live if i in mine]
            for ident in held:
                lines[ident] = self.cart_lines.get(ident, self.items[number - 1].qty)
            if held:
                chosen[number] = held[0]
        if self.bound:
            self.kit_swap(chosen, lines, drop, index)
        for number in order:
            if number in chosen:
                continue
            if pick not in (None, '', 'any', 'cheapest') and (not self.bound) and (not self.device_codes()):
                return None
            mine = self.item_ids(number)
            pool = [i for i in mine if i in self.full and i not in lines and self.buyable(i) and (not self.sold_out(i)) and (i not in self.gone) and self.screened(i, number) and self.proven(i) and (not self.over_cap(i, number))]
            for part, main in self.bound:
                if number == part and main in chosen:
                    pool = [i for i in pool if self.rescue_fits(chosen[main], i, part, main, index)]
                if number == main:
                    pool = [i for i in pool if all((self.rescue_fits(i, chosen[p], p, main, index) for p, m in self.bound if m == main and p in chosen))]
            if number in mains:
                pool = self.kit_mains(pool, number, chosen, lines, index)
            if not pool:
                return None
            lost = {self.title_of(i) for i in list(self.gone) + drop if i in mine} - {''}
            ranked = sorted(pool, key=lambda i: (self.title_of(i) not in lost, self.price_of(i) is None, self.price_of(i) or 0.0))
            chosen[number] = ranked[0]
            lines[ranked[0]] = self.items[number - 1].qty
        if not self.__dict__.get('change_seen') and any((self.owned_misfit(i, n) for n, i in chosen.items() if n in self.device_codes())):
            return None
        if not self.__dict__.get('change_seen') and (not all((p in chosen and m in chosen and self.rescue_fits(chosen[m], chosen[p], p, m, index) for p, m in self.bound))):
            return None
        if len(chosen) < len(self.items) or not lines:
            return None
        if isinstance(self.budget, (int, float)) and (not isinstance(self.budget, bool)) and self.budget > 0:
            each = self.brief.get('budget_scope') == 'each'
            costs = [(self.price_of(i) or 0.0) * (1 if each else n) for i, n in lines.items()]
            spend = max(costs) if each else sum(costs)
            if self.budget < spend <= 10 * self.budget:
                return None
        return (lines, drop)

    def rescue_order(self) -> str:
        self.__dict__['rescue_tried'] = True
        cart, buy = (self.roles.get('cart'), self.roles.get('buy'))
        plan = self.rescue_plan()
        if not plan or not cart or not buy:
            return ''
        lines, drop = plan
        now = self.cart_ids()
        calls = [] if not drop and len(lines) == len(now) and all((i in now for i in lines)) else self.cart_calls(lines, drop)
        if calls is None or len(calls) + 1 > self.left():
            return ''
        shaped = []
        for args in calls:
            faults: list[str] = []
            shaped.append(_shape(args, self.schemas.get(cart), 'args', faults))
            if faults:
                return ''
        faults = []
        buy_args = _shape(dict(self.brief.get('buy_args') or {}), self.schemas.get(buy), 'args', faults)
        if faults:
            return ''
        self.check_cart(list(lines), SPEND_HARD)
        if not self.verdicts.get(self.check_key(list(lines))):
            return ''
        done = []
        for args in shaped:
            reply = self.act(cart, args)
            if reply is None or self.finished:
                return ''
            self.note_cart(cart, args)
            self.observe(cart, reply.get('observation'))
            done.append(_dump(args))
        go, said = self.gate('order')
        if not go or self.finished or self.left() < 1:
            return ''
        reply = self.act(buy, buy_args)
        if reply is None:
            return ''
        self.buys += 1
        if not reply.get('finished'):
            self.refused_at = self.step
        self.observe(buy, reply.get('observation'))
        return 'Not run (Cairn acted instead): ' + ('the store changed during this task, and the listings already read still give' if self.__dict__.get('change_seen') else 'giving up now would leave the kit unbought, yet the listings already read give' if self.bound or self.device_codes() else 'ending now would waste a basket that, with the listings already read, gives') + ' every requested item a line the independent check approves, so Cairn set the cart (' + ('; '.join(done) or 'as it was') + ') and checked out. Store reply: ' + self.show(reply.get('observation'))

    def leaves_bare(self, name: str, args: dict[str, Any], rest: list[dict[str, Any]]) -> str:
        ident = next((v for v in args.values() if isinstance(v, str) and v in self.cart_lines), None)
        if not ident or self.sold_out(ident) or ident in self.gone:
            return ''
        spec = self.schemas.get(name, {}).get('properties') or {}
        count = next((v for k, v in args.items() if isinstance(v, int) and (not isinstance(v, bool)) and 'integer' in _kinds(spec.get(k) or {})), None)
        removal = self.cart_kind(name, args) == 'less'
        have = self.cart_lines.get(ident, 1)
        if removal:
            units_left = have - (count if count is not None else have)
        elif self.cart_sets(name) and count is not None:
            units_left = count
        elif count is not None and count < 0:
            units_left = have + count
        else:
            return ''
        if units_left > 0:
            return ''
        number = next((n for n in range(1, len(self.items) + 1) if ident in self.item_ids(n)), 0)
        if not number:
            return ''
        mine = self.item_ids(number)
        if any((i != ident and i in mine and (not self.sold_out(i)) for i in self.cart_ids())):
            return ''
        for later in rest:
            fn = later.get('function') or {}
            if fn.get('name') != name:
                continue
            raw = fn.get('arguments')
            more = raw if isinstance(raw, dict) else _json_obj(raw) or {}
            if any((isinstance(v, str) and v != ident and v in mine for v in more.values())):
                return ''
        return f'{self.items[number - 1].name} ({ident})'

    def arg_roles(self, tool: str) -> dict[str, Any]:
        try:
            return _arg_roles(self.__dict__, tool)
        except Exception:
            return {}

    @_soft(None)
    def role_learn(self, name: str, args: dict[str, Any], observation: Any) -> None:
        roles = _arg_roles(self.__dict__, name)
        cat_key = self.category_key()
        rows = self.records_in(observation)
        if not roles.get('words') or not cat_key or not rows:
            return
        labels = {_words(str(row.get(cat_key) or '')) for _, row in rows}
        props = (self.schemas.get(name) or {}).get('properties') or {}
        tally = self.__dict__.setdefault('role_tally', {}).setdefault(name, {})
        mode = _dump({k: args[k] for k in roles.get('modes') or [] if k in args})
        for key, value in args.items():
            spec = props.get(key) if isinstance(props.get(key), dict) else {}
            if key in (roles['words'], roles['page']) or 'string' not in _kinds(spec) or 'enum' in spec or not isinstance(value, str) or not value.strip():
                continue
            slot = tally.setdefault((mode, key), [0, 0])
            slot[0 if labels == {_words(value)} else 1] += 1
        good = sorted({key for (_, key), (yes, no) in tally.items() if yes and not no})
        learned = self.__dict__.setdefault('role_learned', {}).setdefault(name, {})
        if len(good) == 1:
            learned['category'] = good[0]
        else:
            learned.pop('category', None)

    def seen_labels(self) -> list[str]:
        cat_key = self.category_key()
        found = [str(row.get(cat_key) or '').strip() for row in self.rows.values()] if cat_key else []
        return sorted({label for label in found if label}, key=lambda label: -found.count(label))

    def item_label(self, rows: list[str] | None=None) -> str:
        cat_key = self.category_key()
        if not cat_key:
            return ''
        pool = [str((self.rows.get(i) or {}).get(cat_key) or '').strip() for i in (rows if rows is not None else list(self.rows))]
        owned = [label for label in pool if label and self.owner_of(label)]
        if rows is None and len({self.owner_of(label) for label in owned}) != 1:
            return ''
        pool = owned or ([label for label in pool if label] if rows is not None else [])
        return max(sorted(set(pool)), key=pool.count) if pool else ''

    def label_mark(self, args: dict[str, Any], roles: dict[str, Any]) -> tuple[str, str]:
        return (_dump({k: args[k] for k in roles.get('modes') or [] if k in args}), _words(str(args.get(roles.get('category')) or '')))

    @_soft('')
    def label_note(self, name: str, args: dict[str, Any], observation: Any) -> str:
        roles = _arg_roles(self.__dict__, name)
        category = roles.get('category')
        value = args.get(category) if category else None
        if not isinstance(value, str) or not value.strip():
            return ''
        rows = bool(self.records_in(observation))
        self.__dict__.setdefault('label_tries', {}).setdefault(self.label_mark(args, roles), []).append(rows)
        labels = self.seen_labels()
        want = _roots(value)
        if rows or not want or any((_words(label) == _words(value) for label in labels)):
            return ''
        near = [label for label in labels if _roots(label) == want] or [label for label in labels if want & _roots(label)]
        if not near:
            return ''
        return f"\n[Cairn] {category}={_dump(value)} is not a category label on the rows seen so far; labels seen that share a word with it: {', '.join(near[:3])}. Send the category as the rows show it."

    def first_page(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        schema = self.schemas.get(name) or {}
        key = self.arg_roles(name).get('page') or self.page_args.get(name)
        if not key or key not in args or isinstance(args[key], bool):
            return args
        spec = (schema.get('properties') or {}).get(key)
        spec = spec if isinstance(spec, dict) else {}
        low = next((spec[w] for w in ('minimum', 'default') if isinstance(spec.get(w), int) and not isinstance(spec.get(w), bool)), 1 if key == self.page_args.get(name) else None)
        if isinstance(args[key], int) and low is not None:
            return {**args, key: low}
        if key in (schema.get('required') or []):
            return args
        return {k: v for k, v in args.items() if k != key}

    @_soft(None)
    def mode_fix(self, name: str, args: dict[str, Any]) -> tuple[dict[str, Any], str, str] | None:
        roles = _arg_roles(self.__dict__, name)
        category, field = (roles.get('category'), roles.get('words'))
        note = ''
        value = args.get(category) if category else None
        tried = (self.__dict__.get('label_tries') or {}).get(self.label_mark(args, roles)) if isinstance(value, str) and value.strip() else None
        if tried and not any(tried):
            same = [label for label in self.seen_labels() if _roots(label) and _roots(label) == _roots(value)]
            if len(same) == 1 and _words(same[0]) != _words(value):
                note += f"\n[Cairn] Sent {category}={_dump(same[0])} for {_dump(value)}: that is how this store's rows write the category."
                args = {**args, category: same[0]}
        needs = self.__dict__.get('mode_needs') or {}
        plan = self.value_template()
        for key in _mode_keys(self.schemas.get(name), args):
            if (key, _dump(args[key])) not in needs or not _mode_bare(args, key, roles):
                continue
            shown = f'{key}={_dump(args[key])}'
            lack = f'a category in {category}' if category else 'its filter'
            words = plan[1].get(key) if plan and plan[0] == name else None
            text = args.get(field) if field else None
            if isinstance(text, str) and text.strip() and words is not None and _dump(words) != _dump(args[key]):
                faults: list[str] = []
                sent = _shape({**self.first_page(name, args), key: words}, self.schemas.get(name), 'args', faults)
                if not faults:
                    note += f'\n[Cairn] Sent with {key}={_dump(words)} instead: in this store {shown} found nothing without {lack}, and {key}={_dump(words)} is the mode that searches by words ({_dump(args)} was the call you sent).'
                    return (sent, note, '')
            label = self.item_label() if category else ''
            if label:
                note += f'\n[Cairn] Added {category}={_dump(label)}: in this store {shown} found nothing without {lack} ({_dump(args)} was the call you sent).'
                return ({**args, category: label}, note, '')
            ways = [f'{shown} with {category} set to a category label exactly as the rows show it'] if category else []
            ways += [f'{key}={_dump(words)} with words in {field}'] if words is not None and field and _dump(words) != _dump(args[key]) else []
            return (args, note, f"in this store {shown} found nothing without {lack}. Send " + ', or '.join(ways) + '.' if ways else '')
        return (args, note, '')

    @_soft('')
    def mode_resend(self, name: str, args: dict[str, Any], observation: Any) -> str:
        if self.finished or self.records_in(observation) or _failed(observation):
            return ''
        roles = _arg_roles(self.__dict__, name)
        plan = self.value_template()
        if not plan or plan[0] != name:
            return ''
        category = roles.get('category')
        for key in _mode_keys(self.schemas.get(name), args):
            words = plan[1].get(key)
            if words is None or _dump(words) == _dump(args[key]) or not _mode_bare(args, key, roles):
                continue
            mark = (key, _dump(args[key]))
            needs = self.__dict__.setdefault('mode_needs', {})
            shown = f'{key}={_dump(args[key])}'
            if category:
                needs[mark] = True
            text = args.get(plan[2])
            tries = self.__dict__.setdefault('mode_resent', {})
            if not isinstance(text, str) or not text.strip() or tries.get(mark, 0) >= 2 or self.left() <= self.tail() + SHORT_KEEP:
                labels = self.seen_labels()[:4] if category else []
                return f"\n[Cairn] In this store {shown} lists one category and found nothing without a category in {category}" + (f" (labels on the rows seen: {', '.join(labels)})" if labels else '') + '.' if category else ''
            tries[mark] = tries.get(mark, 0) + 1
            faults: list[str] = []
            call = _shape({**self.first_page(name, args), key: words}, self.schemas.get(name), 'args', faults)
            if faults:
                return ''
            reply = self.act(name, call)
            if reply is None:
                return ''
            seen = reply.get('observation')
            self.observe(name, seen)
            found = bool(self.records_in(seen))
            if found:
                needs[mark] = True
                self.searched = (self.searched + [dict(call)])[-8:]
            self.read_cache[name + _dump(call)] = (self.version, self.step, self.show(seen))
            lack = f'a category in {category}' if category else 'its filter'
            said = f'\n[Cairn] {shown} found nothing without {lack}; the same words sent with {key}={_dump(words)} (one more step) show:\n' + self.show(seen)
            return said + ('' if found else self.shorter_search(name, call, seen))
        return ''

    def retry_args(self, name: str, args: dict[str, Any], plan: tuple[str, dict[str, Any], str], short: str) -> dict[str, Any]:
        old = {k: v for k, v in {**args, plan[2]: short}.items() if isinstance(v, bool) or not isinstance(v, int)}
        try:
            page = _arg_roles(self.__dict__, name).get('page')
            return {**{k: v for k, v in old.items() if k != page}, **plan[1], plan[2]: short}
        except Exception:
            return old

    def cap_call(self, name: str, args: dict[str, Any], cap: str, observation: Any, old: str) -> str:
        try:
            category = _arg_roles(self.__dict__, name).get('category')
            if not category:
                return old + ' (name the category too, with its label as the rows show it)' if old else old
            given = args.get(category)
            label = given.strip() if isinstance(given, str) and given.strip() else self.item_label([i for i, _ in self.records_in(observation)])
            plan = self.cap_template()
            if plan and label:
                return f'; this call lists only the cheaper listings of that category: {plan[0]} ' + _dump({**plan[1], plan[2]: label, plan[3]: args[cap]})
            return old + f' and {category} set to the category label as the rows show it' + (f' ({_dump(label)})' if label else '') if old else old
        except Exception:
            return old

    def junk_words(self, args: dict[str, Any]) -> str:
        tokens = self.__dict__.get('page_tokens') or set()
        field = self.arg_roles(self.roles.get('search') or '').get('words')
        for key, value in args.items():
            if not isinstance(value, str) or (key != field and (not re.search(QUERY_WORDS, str(key), re.I) or re.search('page|offset|after|cursor|token|next|start|first', str(key), re.I))):
                continue
            text = value.strip()
            if not text:
                continue
            if text in self.rows:
                return f"'{text}' is a listing id, not words a listing carries: open it with {self.roles.get('open') or 'the page tool'}, or search by the request's own words."
            if text in tokens:
                return f"'{text}' is the next-page value the store gave for an earlier search: repeat that search with this value as its page argument."
            if '(no ' in text.lower():
                return f"'{text}' holds a placeholder, not words a listing carries: search the request's own words for that item."
        return ''
    def main_held(self) -> bool:
        if not self.bound or not self.category_key():
            return False
        now = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0 and (not self.sold_out(i)) and i not in self.gone]
        return any((i in now for main in {m for _, m in self.bound} for i in self.item_ids(main)))

    def code_names(self, args: dict[str, Any]) -> list[tuple[str, str, str]]:
        known: set[str] = set()
        try:
            for mark in self.fit_index()['marks'].values():
                known.update(mark.get('codes') or [])
                known.update(mark.get('works') or [])
        except Exception:
            known = set()
        asked = {c for c in _codes(self.request) if re.match('[a-z]{2,}', c)} & {re.sub('[\\s-]+', ' ', c).strip().lower() for c in re.findall('\\b[A-Z]{2,}[ -]?\\d[\\dxX]{2,5}\\b', self.request)}
        out = []
        for key, value in args.items():
            if not isinstance(value, str):
                continue
            for raw in re.findall('\\b' + FIT_CODE + '\\b', value):
                code = re.sub('[\\s-]+', ' ', raw).strip().lower()
                family = re.match('[a-z]+', code)
                if family and (code in known or code in asked):
                    out.append((key, raw, family.group(0)))
        return out

    def code_state(self) -> tuple[set[str], set[str]]:
        return (self.__dict__.setdefault('code_empty', set()), self.__dict__.setdefault('code_found', set()))

    def code_spent(self, args: dict[str, Any]) -> str:
        empty, found = self.code_state()
        named = self.code_names(args)
        dead = [raw for _, raw, family in named if family in empty and family not in found]
        if named and len(dead) == len(named):
            return dead[0]
        words = {w for v in args.values() if isinstance(v, str) for w in re.findall('[a-z]+', v.lower())}
        bare = [f for f in empty - found if f in words and len(f) >= 2 and f.upper() in self.request]
        if bare and not named:
            return bare[0].upper()
        tokens = {w for v in args.values() if isinstance(v, str) for w in re.findall('[a-z0-9]+', v.lower())}
        tails = [raw for tail, (raw, family) in (self.__dict__.get('code_tails') or {}).items() if tail in tokens and family in empty and family not in found]
        return tails[0] if tails and not named else ''

    def code_probe(self, args: dict[str, Any]) -> dict[str, Any]:
        empty, found = self.code_state()
        named = [(key, raw, family) for key, raw, family in self.code_names(args) if family not in empty and family not in found]
        if not named:
            return {}
        key, raw, _ = named[0]
        if _squeezed(args[key]) == _squeezed(raw):
            return {}
        return {**args, key: raw}

    def code_seen(self, args: dict[str, Any], observation: Any) -> None:
        empty, found = self.code_state()
        for key, raw, family in self.code_names(args):
            if _squeezed(args[key]) != _squeezed(raw):
                continue
            if self.records_in(observation):
                found.add(family)
            else:
                empty.add(family)
                tail = re.search('\\d[\\dx]{2,5}', raw.lower())
                if tail:
                    self.__dict__.setdefault('code_tails', {})[tail.group(0)] = (raw, family)

    @_soft('')
    def fit_joined(self, ids: list[str]) -> str:
        if not self.bound:
            return ''
        index = self.fit_index()
        lines: list[str] = []
        for part_no, main_no in self.bound:
            if self.link_system(part_no, main_no, index):
                continue
            devices = [i for i in ids if i in self.item_ids(main_no)]
            parts = [i for i in ids if i in self.item_ids(part_no)]
            for device in devices:
                codes = set((index['marks'].get(device) or {}).get('codes') or [])
                for line in parts if codes else []:
                    mark = index['marks'].get(line) or {}
                    own = {mark.get('own'), mark.get('tail')} - {None, ''}
                    if not own or any((_code_hit(p, c) for p in mark.get('works') or [] for c in codes)) or not self.pair_fits(device, line, part_no, main_no, index):
                        continue
                    for other, seen in index['marks'].items():
                        told = [(part, named) for part, named in seen.get('also') or [] if other != line and part in own and any((_code_hit(p, c) for p in named for c in codes))]
                        if told:
                            lines.append(f"{line} (part {told[0][0]}) fits {device} ({', '.join(sorted((c.upper() for c in codes)))}): the page of {other} gives that fit line for part {told[0][0]} ({', '.join((c.upper() for c in told[0][1][:4]))}), and a fit line counts for the part it names, on whichever page it stands")
                            break
        if not lines:
            return ''
        return "\n\nFIT LINES THAT STAND ON ANOTHER PART'S PAGE (derived by code from every listing read):\n" + '\n'.join(lines[:6])

    def lone_value(self, need: str) -> tuple[str, str]:
        prop, _, value = need.partition(':')
        prop, value = (prop.strip(), value.strip().lower())
        if not prop or not re.fullmatch('[a-z]{4,}', value) or any((need == n for _, n in self.refs)):
            return ('', '')
        return (prop, value)

    @_soft(list)
    def own_twins(self, number: int, need: str, only: str='') -> list[str]:
        prop, value = self.lone_value(need)
        if not prop:
            return []
        counts: dict[str, int] = {}
        for ident in [only] if only else self.item_ids(number):
            block = _fact_block(self.full.get(ident) or self.rows.get(ident) or {}) or {}
            for key in block:
                said = str(block[key]).strip().lower()
                if _twin(value, said) and _names(_stem(prop), _stem(key)):
                    counts[said] = counts.get(said, 0) + 1
        return sorted(counts, key=lambda w: (-counts[w], w))

    @_soft(list)
    def title_twins(self, number: int, need: str) -> list[str]:
        prop, value = self.lone_value(need)
        title = self.title_key()
        ids = self.item_ids(number) if prop and title else []
        if not ids or any((self.buyable(i) and self.screened(i, number) for i in ids)):
            return []
        counts: dict[str, int] = {}
        for ident in ids:
            for word in set(re.findall('[a-z]+', str((self.rows.get(ident) or self.full.get(ident) or {}).get(title) or '').lower())):
                if _twin(value, word):
                    counts[word] = counts.get(word, 0) + 1
        return sorted(counts, key=lambda w: (-counts[w], w))

    @_soft('')
    def twin_search(self) -> str:
        plan = self.value_template()
        done = self.__dict__.setdefault('twin_done', set())
        seen: list[str] = []
        for number, item in enumerate(self.items if plan else [], 1):
            needs = [need for n, need in self.needs_now() if n == number]
            for need in [n for n in needs if n in item.told] + [n for n in needs if n not in item.told]:
                if self.finished or len(done) >= TWIN_TRIES or self.left() < self.tail() + VALUE_ROOM:
                    break
                proven = self.own_twins(number, need)
                words = [w for w in proven or self.title_twins(number, need) if (number, w) not in done]
                if not words:
                    continue
                done.add((number, words[0]))
                tool, base, field = plan
                faults: list[str] = []
                args = _shape({**base, field: _win_text(self, words[0] if self.lone_store() else f'{words[0]} {item.name}')}, self.schemas.get(tool), 'args', faults)
                reply = None if faults else self.act(tool, args)
                if reply is None:
                    continue
                observation = reply.get('observation')
                self.observe(tool, observation)
                cat_key = self.category_key()
                rows = [i for i, _ in self.records_in(observation) if self.buyable(i) and (not cat_key or self.owns(item, str((self.rows.get(i) or {}).get(cat_key) or '')))]
                opened = self.fill_facts([i for i in rows if i not in self.full][:2 if proven else 1], self.tail() + VALUE_KEEP) if rows else []
                said = need.split(':', 1)[1].strip()
                seen.append(f"item {number}: listings of this kind also write '{words[0]}' where the requirement says '{said}' (one value, two spellings; a listing with either spelling states it). {_dump(args.get(field))}: " + (', '.join(rows[:6]) or 'no row of that kind') + (' | opened: ' + ' | '.join(opened)[:1600] if opened else ''))
        if not seen:
            return ''
        return "[Cairn searched the store's other spelling of a required value] " + '\n'.join(seen)

    @_soft(False)
    def fact_look(self, line: str, number: int, need: str) -> bool:
        plan = self.value_template()
        looked = self.__dict__.setdefault('fact_looked', set())
        prop, value = self.plain_need(need)
        if not plan or not prop or (number, need) in looked or len(looked) >= TWIN_TRIES or self.finished or (self.left() < self.tail() + FACT_ROOM):
            return False
        tool, base, field = plan
        item = self.items[number - 1]
        text = _win_text(self, value if self.lone_store() else f'{value} {item.name}')
        if any((_roots(sent) == _roots(text) for _, args in self.read_args.values() for sent in args.values() if isinstance(sent, str))):
            return False
        looked.add((number, need))
        faults: list[str] = []
        args = _shape({**base, field: text}, self.schemas.get(tool), 'args', faults)
        reply = None if faults else self.act(tool, args)
        if reply is None:
            return False
        observation = reply.get('observation')
        self.observe(tool, observation)
        cat_key = self.category_key()
        rows = [i for i, _ in self.records_in(observation) if i != line and self.buyable(i) and (not cat_key or self.owns(item, str((self.rows.get(i) or {}).get(cat_key) or '')))]
        self.fill_facts([i for i in rows if i not in self.full][:2], self.tail() + 3)
        return True

    @_soft(list)
    def ranked_out(self, ident: str, number: int, need: str, found: list[str]) -> list[str]:
        pick = self.brief.get('pick')
        if not found or pick not in ('cheapest', 'most', 'least'):
            return found
        cost = self.price_of(ident)
        if pick != 'cheapest' or cost is None:
            return []
        return [i for i in found if self.price_of(i) is not None and self.price_of(i) <= cost]

    def wild_dead(self) -> bool:
        tries = self.__dict__.get('wild_tries') or []
        return len(tries) >= 2 and (not any(tries))

    def total_said(self, text: str) -> str:
        total = self.basket_total()
        if total is None:
            return text
        shown = _figure(total)
        if _figure_in(text, shown):
            return text
        return (f'Sum of all lines: {shown}. ' + text.strip()).strip()
    def code_text(self, ident: str) -> str:
        record = self.full.get(ident) or self.rows.get(ident) or {}
        return '\n'.join((str(v) for v in record.values() if isinstance(v, (str, int, float)))) + '\n' + '\n'.join((f'{k}: {v}' for k, v in (_fact_block(self.full.get(ident) or {}) or {}).items()))

    def code_fits(self, device: str, part: str, index: dict[str, Any]) -> bool:
        if (index['marks'].get(device) or {}).get('codes') and self.fit_set(part, index):
            return False
        if self.lead_fits(device, part, index):
            return True
        if (index['marks'].get(device) or {}).get('codes') or self.fit_set(part, index):
            return False
        named = [c for c in _codes(self.code_text(device)) if not c.endswith('x') and c not in _bracket_codes(self.code_text(device))]
        works, bars = _code_clauses(self.code_text(part))
        return any((_code_hit(w, c) for w in works for c in named)) and (not any((_code_hit(b, c) for b in bars for c in named)))

    def rescue_fits(self, device: str, part: str, part_no: int, main_no: int, index: dict[str, Any]) -> bool:
        return self.pair_fits(device, part, part_no, main_no, index) or self.code_fits(device, part, index)
    def total_step(self, stage: str, steps: list[dict[str, Any]]) -> str:
        if stage != 'order' or self.finished or self.left() < 2 or (not _order_owes(self)):
            return ''
        if not any((p['messages'] > 0 for p in steps)) or self.basket_short():
            return ''
        text = self.order_text(steps)
        if not text:
            return ''
        batch = self.send([(1, '', text)], 1)
        if not batch:
            return ''
        self.gate_msgs += 1
        self.note_told()
        return f'Q: {text}\nA: {batch[0][2]}'

    def spend_room(self) -> tuple[float, float]:
        return _spend_room(self)

    def steps_due(self) -> int:
        return _steps_owed(self)

    def key_alive(self) -> bool:
        return _key_alive(self)

    def wants_reply(self, steps: list[dict[str, Any]]) -> bool:
        marked = {str(e.get('step') or '').strip() for e in _items(self.brief.get('process')) if isinstance(e, dict) and e.get('reply') is True}
        return any((p['step'] in marked for p in steps))

    def held_lines(self) -> list[str]:
        return [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]

    @_soft(None)
    def shown_total(self, ids: list[str]) -> float | None:
        seen = [self.cart_view] if self.cart_view is not None and self.cart_seen_at >= self.cart_at else []
        step, reply = self.__dict__.get('o1_cart_reply') or (-1, None)
        if step >= self.cart_at:
            seen.append(reply)
        for node in seen:
            total = _basket_sum(node, ids)
            if total is not None:
                return total
        return None

    @_soft(None)
    def basket_total(self) -> float | None:
        ids = self.held_lines()
        if not ids:
            return None
        prices = {i: self.price_of(i) for i in ids}
        if all((p is not None for p in prices.values())):
            return sum((prices[i] * self.held_units(i) for i in ids))
        known = sum((prices[i] * self.held_units(i) for i in ids if prices[i] is not None))
        shown = self.shown_total(ids)
        return shown if shown is not None and shown + 1e-09 >= known else None

    @_soft('')
    def order_text(self, steps: list[dict[str, Any]]) -> str:
        if not self.held_lines():
            return ''
        total = self.basket_total()
        shown = _figure(total) if total is not None else ''
        told = f'Sum of all lines: {shown}.' if shown else ''
        ask = ORDER_ASK if self.wants_reply(steps) else ''
        for text in (' '.join((t for t in (told, ask) if t)), told, ask, shown):
            args = self.message_args(text) if text else None
            sent = max(_strings(args), key=len, default='') if args else ''
            if sent and ' '.join(sent.split()) == ' '.join(text.split()):
                return text
        return ''

    def note_told(self) -> None:
        self.__dict__['o1_told_mark'] = self.cart_mark()
        self.__dict__['o1_told_lines'] = dict(self.cart_lines)
        self.__dict__['o1_told_needs'] = set(self.needs_now())

    @_soft('')
    def basket_short(self, look: bool=False) -> str:
        ids = self.held_lines()
        fresh = self.cart_view is not None and self.cart_seen_at >= self.cart_at
        if not ids and look and (not fresh) and self.roles.get('cart_view') and (self.left() - self.steps_due() >= 1):
            self.view_lines()
            ids = self.held_lines()
            fresh = self.cart_view is not None and self.cart_seen_at >= self.cart_at
        if not ids:
            if fresh:
                return '' if _basket_rows(self.cart_view) else 'the basket holds no line'
            return 'the basket holds no line' if self.line_at or not (self.cart_touched or self.__dict__.get('o1_odd_calls')) else ''
        return ''

    @_soft(False)
    def told_stands(self) -> bool:
        lines = self.__dict__.get('o1_told_lines')
        if not lines or (self.roles.get('ask') and self.msg_used < self.msg_limit and (not self.no_credit)):
            return False
        if any((self.sold_out(i) or i in self.gone or (not self.buyable(i)) for i in lines)):
            return False
        if set(self.needs_now()) - set(self.__dict__.get('o1_told_needs') or ()):
            return False
        prices = {i: self.price_of(i) for i in lines}
        if isinstance(self.budget, (int, float)) and (not isinstance(self.budget, bool)) and self.budget > 0 and all((p is not None for p in prices.values())):
            spend = max(prices.values()) if self.brief.get('budget_scope') == 'each' else sum((prices[i] * n for i, n in lines.items()))
            if self.budget + 1e-09 < spend <= 10 * self.budget:
                return False
        return True

    def told_kept(self) -> bool:
        return self.__dict__.get('o1_told_mark') == self.cart_mark() and self.told_stands()

    @_soft('')
    def keep_told(self) -> str:
        lines = dict(self.__dict__.get('o1_told_lines') or {})
        cart = self.roles.get('cart')
        if not lines or not cart or self.__dict__.get('o1_told_mark') == self.cart_mark() or (not self.told_stands()):
            return ''
        calls = self.cart_calls(lines, [i for i in self.cart_ids() if i not in lines])
        if not calls or len(calls) + 1 > self.left():
            return ''
        shaped = []
        for args in calls:
            faults: list[str] = []
            shaped.append(_shape(args, self.schemas.get(cart), 'args', faults))
            if faults:
                return ''
        for args in shaped:
            reply = self.act(cart, args)
            if reply is None or self.finished:
                return ''
            self.note_cart(cart, args)
            self.observe(cart, reply.get('observation'))
        return 'Cairn put the basket back to the lines the shopper was told about (' + ', '.join(lines) + '): no message is left to tell another basket, and each of these lines can still be bought inside the budget.'

    @_soft('')
    def keep_hold(self) -> str:
        self.reread_offers()
        if self.note_sold:
            self.find_sold()
        swap = self.swap_hint()
        return swap or self.over_hold()

    @_soft('')
    def refusal_note(self) -> str:
        if not self.told_kept():
            return ''
        return '\n[Cairn] This basket is what the shopper heard about, and no message is left to tell another one: keep these lines and check out again. Replace a line only if it is sold out, over the budget or breaks a requirement that applies now.'

    def read_at(self, ident: str) -> int:
        view = self.cart_seen_at if self.cart_view is not None and self.cart_seen_at > self.line_at.get(ident, -1) else -99
        return max(self.offer_seen.get(ident, -99), view)

    @_soft(list)
    def due_lines(self) -> list[str]:
        change = self.__dict__.get('o2_change_at', -1)
        return [i for i in self.cart_ids() if i not in self.gone and (self.read_at(i) <= self.line_at.get(i, -1) or self.read_at(i) < change)]

    @_soft(False)
    def change_unread(self, ids: list[str]) -> bool:
        change = self.__dict__.get('o2_change_at', -1)
        return any((self.read_at(i) < change for i in ids))

    @_soft(list)
    def view_lines(self) -> list[str]:
        name = self.roles.get('cart_view')
        faults: list[str] = []
        args = _shape({}, self.schemas.get(name), 'args', faults)
        if not name or faults or self.finished or self.rushed():
            return []
        ids = self.cart_ids()
        before = {i: dict(self.rows.get(i) or {}) for i in ids}
        reply = self.act(name, args)
        if reply is None:
            return []
        self.cart_view = reply.get('observation')
        self.cart_seen_at = self.step
        self.observe(name, self.cart_view)
        lines = []
        for ident in ids:
            after = self.rows.get(ident) or {}
            moved = [k for k, v in after.items() if k in before[ident] and before[ident][k] != v and (not isinstance(v, (dict, list)))]
            if moved:
                lines.append(f"{ident} changed in the cart ({', '.join(moved[:4])}): {_dump(_clip(after, 300))[:900]}")
        lost = [i for i in ids if i not in self.cart_ids()]
        if lost:
            lines.append('no longer in the cart: ' + ', '.join(lost))
        return lines

    @_soft('')
    def shown_over(self) -> str:
        ids = self.held_lines()
        if not ids or not isinstance(self.budget, (int, float)) or isinstance(self.budget, bool) or self.budget <= 0:
            return ''
        prices = {i: self.price_of(i) for i in ids}
        if self.brief.get('budget_scope') == 'each':
            return '; '.join((f'{i} costs {_figure(prices[i])}, over the {_figure(self.budget)} limit for each item' for i in ids if prices[i] is not None and self.budget < prices[i] <= 10 * self.budget))
        totals = [self.shown_total(ids)] + ([sum((prices[i] * self.held_units(i) for i in ids))] if all((p is not None for p in prices.values())) else [])
        worst = max((t for t in totals if t is not None), default=None)
        if worst is not None and self.budget + 1e-09 < worst <= 10 * self.budget:
            return f'the total is {_figure(worst)}, over the budget of {_figure(self.budget)}'
        return ''

    @_soft('')
    def over_hold(self) -> str:
        if self.line_holds >= 2 or self.left() - self.steps_due() < 2:
            return ''
        over = self.shown_over()
        if not over:
            return ''
        self.line_holds += 1
        return 'The cart view puts the lines over the budget now: ' + over + '. Replace or take off a line so that it fits, then check out.'

    @_soft(False)
    def lead_fits(self, device: str, part: str, index: dict[str, Any]) -> bool:
        marks = index['marks']
        skip = (self.id_key, self.category_key(), self.title_key())
        lead = lambda i: _fit_read(self.full.get(i) or self.rows.get(i) or {}, {}, 0, skip, (marks.get(i) or {}).get('own') or (marks.get(i) or {}).get('tail') or '', _fit_marks)
        mine, theirs = (lead(device), lead(part))
        named = set((marks.get(device) or {}).get('codes') or []) | {c for c in mine['head'] if not c.endswith('x')}
        works = self.fit_set(part, index) | set(theirs['head'])
        bars = set((marks.get(part) or {}).get('bars') or []) | set(theirs['bars'])
        return any((_code_hit(w, c) for w in works for c in named)) and (not any((_code_hit(b, c) for b in bars for c in named)))

    def link_told(self, namer: str, index: dict[str, Any]) -> set[str]:
        marks = index['marks']
        mark = marks.get(namer) or {}
        code = mark.get('more')
        if not code:
            return set()
        codes = set(mark.get('codes') or [])
        return {s for other in marks.values() if code in (other.get('own'), other.get('tail')) for models, series in other.get('told') or [] if codes & set(models) for s in series}

    @_soft(dict)
    def device_codes(self) -> dict[int, str]:
        needs = self.needs_now()
        state = (len(self.seen_order), len(self.full), tuple(needs), len(self.refs))
        kept = self.__dict__.get('owned_seen')
        if kept and kept[0] == state:
            return kept[1]
        refs = {n for _, n in self.refs}
        said: dict[int, list[str]] = {}
        for number, need in needs:
            value = need.partition(':')[2]
            if need in refs or re.match('\\s*(?:not|no|without)\\b', value, re.I) or re.search('\\b(?:if|unless|when)\\b', value, re.I):
                continue
            said.setdefault(number, [])
            said[number] += [c for c in _codes(value) if not c.endswith('x') and c not in said[number]]
        out: dict[int, str] = {}
        index = self.fit_index() if any(said.values()) else None
        for number, codes in said.items():
            shapes = {_fit_shape(p) for i in self.item_ids(number) for p in self.fit_set(i, index)} if codes else set()
            live = [c for c in codes if _fit_shape(c) in shapes]
            if len(live) == 1:
                out[number] = live[0]
        self.__dict__['owned_seen'] = (state, out)
        return out

    def owned_fit(self, ident: str, code: str, index: dict[str, Any]) -> bool | None:
        fits = self.fit_set(ident, index)
        if any((_code_hit(b, code) for b in (index['marks'].get(ident) or {}).get('bars') or [])):
            return False
        if any((_code_hit(p, code) for p in fits)):
            return True
        return False if fits else None

    @_soft(False)
    def owned_misfit(self, ident: str, number: int) -> bool:
        code = self.device_codes().get(number)
        return bool(code) and self.owned_fit(ident, code, self.fit_index()) is not True

    @_soft(False)
    def owned_held(self) -> bool:
        owned = self.device_codes()
        now = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0 and (not self.sold_out(i)) and (i not in self.gone)] if owned else []
        return any((i in now for number in owned for i in self.item_ids(number)))

    @_soft(list)
    def owned_faults(self) -> list[str]:
        owned = self.device_codes()
        if not owned:
            return []
        index = self.fit_index()
        cart = self.cart_ids()
        faults = []
        for number, code in sorted(owned.items()):
            mine = self.item_ids(number)
            for line in [i for i in cart if i in mine]:
                mark = index['marks'].get(line) or {}
                if self.owned_fit(line, code, index) is not False or not mark.get('sure', True):
                    continue
                barred = [b for b in mark.get('bars') or [] if _code_hit(b, code)]
                good = [i for i in mine if self.owned_fit(i, code, index) is True and (not self.sold_out(i)) and (i not in cart)][:4]
                faults.append(f"{line} ({self.items[number - 1].name}) works with {', '.join(sorted(self.fit_set(line, index))[:4])}" + (f" except {', '.join(barred)}" if barred else '') + f', not with {code}, the requested model' + (f"; seen listings of that kind that work with it: {', '.join(good)}" if good else '; no seen listing of that kind works with it, so search that kind again and read the codes on the rows'))
        return faults

    @_soft('')
    def owned_plan(self) -> str:
        owned = self.device_codes()
        if not owned:
            return ''
        index = self.fit_index()
        lines = []
        for number, code in sorted(owned.items()):
            mine = [i for i in self.item_ids(number) if not self.sold_out(i)]
            good = sorted((i for i in mine if self.owned_fit(i, code, index) is True), key=lambda i: (self.price_of(i) is None, self.price_of(i) or 0.0))
            other = sum((1 for i in mine if self.owned_fit(i, code, index) is False))
            lines.append(f'{self.items[number - 1].name} for {code}: ' + (', '.join(good[:6]) + (f' and {len(good) - 6} more' if len(good) > 6 else '') if good else 'nothing seen so far') + (f' ({other} seen listings name other models or except it)' if other else ''))
        return "[fit to the requested model: a listing fits when its text names that model code, or its series with x for the last digits, and does not except it; listings seen that fit, lowest price first] " + ' | '.join(lines)

    @_soft(None)
    def fit_pointers(self) -> None:
        if self.finished or self.rushed() or self.codes_dead:
            return
        index = self.fit_index()
        marks = index['marks']
        cart = self.cart_ids()
        due: list[str] = []
        for part, main in self.bound:
            devices = [i for i in cart if i in self.item_ids(main)]
            parts = [i for i in cart if i in self.item_ids(part)]
            if len(devices) != 1 or not parts:
                continue
            system = self.link_system(part, main, index)
            for line in parts:
                if system:
                    carried, namer = (line, devices[0]) if system[0] == part else (devices[0], line)
                    due += [namer] if self.link_holds(carried, namer, system[2], index) is False else []
                elif (marks.get(devices[0]) or {}).get('codes') and self.fit_set(line, index) and (not self.pair_fits(devices[0], line, part, main, index)):
                    due.append(line)
        for number, code in self.device_codes().items():
            due += [i for i in cart if i in self.item_ids(number) and self.owned_fit(i, code, index) is False]
        seen = {c for mark in marks.values() for c in (mark.get('own'), mark.get('tail')) if c}
        due = [i for i in dict.fromkeys(due) if (marks.get(i) or {}).get('more') and marks[i]['more'] not in self.link_tried and (marks[i]['more'] not in seen)]
        if due:
            self.show_links(due[:2] + due[:1], self.tail() + 3)

    def kit_pool(self, number: int, lines: dict[str, int]) -> list[str]:
        return [i for i in self.item_ids(number) if i in self.full and i not in lines and self.buyable(i) and (not self.sold_out(i)) and (i not in self.gone) and self.screened(i, number) and self.proven(i)]

    def kit_set(self, device: str, main: int, chosen: dict[int, str], lines: dict[str, int], index: dict[str, Any]) -> list[float] | None:
        each = self.brief.get('budget_scope') == 'each'
        costs = [(self.price_of(device) or 0.0) * (1 if each else self.items[main - 1].qty)]
        for part in sorted({p for p, m in self.bound if m == main and p not in chosen}):
            fitting = [self.price_of(i) or 0.0 for i in self.kit_pool(part, lines) if self.rescue_fits(device, i, part, main, index)]
            if not fitting:
                return None
            costs.append(min(fitting) * (1 if each else self.items[part - 1].qty))
        return costs

    def kit_inside(self, costs: list[float], lines: dict[str, int]) -> bool:
        if not isinstance(self.budget, (int, float)) or isinstance(self.budget, bool) or self.budget <= 0:
            return True
        each = self.brief.get('budget_scope') == 'each'
        costs = costs + [(self.price_of(i) or 0.0) * (1 if each else n) for i, n in lines.items()]
        spend = max(costs) if each else sum(costs)
        return not self.budget < spend <= 10 * self.budget

    def kit_mains(self, pool: list[str], main: int, chosen: dict[int, str], lines: dict[str, int], index: Any) -> list[str]:
        try:
            if not index or not any((m == main for _, m in self.bound)):
                return pool
            sets = {i: self.kit_set(i, main, chosen, lines, index) for i in pool}
            return [i for i in pool if sets[i] is not None and self.kit_inside(sets[i], lines)]
        except Exception:
            return pool

    @_soft(None)
    def kit_swap(self, chosen: dict[int, str], lines: dict[str, int], drop: list[str], index: dict[str, Any]) -> None:
        for main in sorted({m for _, m in self.bound}):
            held = chosen.get(main)
            if not held or self.kit_set(held, main, chosen, lines, index) is not None:
                continue
            mine = self.item_ids(main)
            rest = {i: n for i, n in lines.items() if i not in mine}
            parts = {p: chosen[p] for p, m in self.bound if m == main and p in chosen}
            pool = [i for i in self.kit_pool(main, lines) if all((self.rescue_fits(i, line, p, main, index) for p, line in parts.items()))]
            sets = {i: self.kit_set(i, main, chosen, rest, index) for i in pool}
            if not any((sets[i] is not None and self.kit_inside(sets[i], rest) for i in pool)):
                continue
            for ident in [i for i in list(lines) if i in mine]:
                lines.pop(ident)
                drop.append(ident)
            chosen.pop(main)

    @_soft('')
    def kit_sets(self, main: int, parts: list[int], index: dict[str, Any]) -> str:
        marks = index['marks']
        systems = {part: self.link_system(part, main, index) for part in parts}
        price = lambda i: self.price_of(i) or 0.0
        shelves = {part: sorted((i for i in self.item_ids(part) if self.price_of(i) is not None and self.buyable(i) and self.screened(i, part)), key=lambda i: (price(i), i)) for part in parts}
        each = self.brief.get('budget_scope') == 'each'
        cap = self.budget if isinstance(self.budget, (int, float)) and (not isinstance(self.budget, bool)) and self.budget > 0 else None

        def fits(device: str, part: str, number: int) -> bool:
            system = systems[number]
            if system:
                carried, namer = (part, device) if system[0] == number else (device, part)
                return self.link_holds(carried, namer, system[2], index) is True
            codes = (marks.get(device) or {}).get('codes') or []
            return any((_code_hit(p, c) for p in self.fit_set(part, index) for c in codes)) and (not any((_code_hit(b, c) for b in (marks.get(part) or {}).get('bars') or [] for c in codes)))
        options = []
        numbers = [main] + parts
        for device in self.item_ids(main):
            if self.price_of(device) is None or not self.buyable(device) or not self.screened(device, main):
                continue
            picks = [device]
            for part in parts:
                first = next((i for i in shelves[part] if fits(device, i, part)), None)
                if first is None:
                    picks = []
                    break
                picks.append(first)
            if not picks:
                continue
            costs = [price(i) * (1 if each else self.items[n - 1].qty) for n, i in zip(numbers, picks)]
            if cap is not None and (max(costs) if each else sum(costs)) > cap:
                continue
            options.append((sum((price(i) * self.items[n - 1].qty for n, i in zip(numbers, picks))), picks))
        options.sort(key=lambda o: o[0])
        if not options:
            return ''
        return 'whole sets seen whose parts work with the device and carry the stated requirements in their text, lowest total first (the rest of each requirement is not checked yet): ' + '; '.join((f"{' + '.join(p)} = {t:g}" for t, p in options[:SET_SHOWN]))

    def fit_first(self, ids: list[str]) -> list[str]:
        try:
            owned = self.device_codes()
            if not self.bound and not owned:
                return ids
            index = self.fit_index()
            marks = index['marks']
            cart = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0 and (not self.sold_out(i)) and (i not in self.gone)]
            said: dict[str, list[Any]] = {i: [] for i in ids}
            for number, code in owned.items():
                for i in set(ids) & set(self.item_ids(number)):
                    said[i].append(self.owned_fit(i, code, index))
            for part, main in self.bound:
                devices = [i for i in cart if i in self.item_ids(main)]
                mine = set(ids) & set(self.item_ids(part))
                if len(devices) != 1 or not mine:
                    continue
                system = self.link_system(part, main, index)
                codes = set((marks.get(devices[0]) or {}).get('codes') or [])
                for i in mine:
                    if system:
                        carried, namer = (i, devices[0]) if system[0] == part else (devices[0], i)
                        said[i].append(self.link_holds(carried, namer, system[2], index))
                    elif codes and self.fit_set(i, index):
                        said[i].append(any((_code_hit(p, c) for p in self.fit_set(i, index) for c in codes)) and (not any((_code_hit(b, c) for b in (marks.get(i) or {}).get('bars') or [] for c in codes))))
            return sorted(ids, key=lambda i: 2 if any((v is False for v in said[i])) else 0 if any((v is True for v in said[i])) else 1)
        except Exception:
            return ids

    @_soft(None)
    def ref_partners(self) -> None:
        pages = self.__dict__.get('ref_pages') or {}
        wanted = self.__dict__.get('ref_wanted') or {}
        live = {need for _, need in self.needs_now()}
        for need, page in list(pages.items()):
            value = str(self.ref_values.get(need) or '').strip()
            if not page or need not in live or wanted.get(need) is not False or not value or value.startswith('as stated on') or re.search(OTHER_VALUE, need, re.I):
                continue
            pages[need] = ''
            other = self.partner_value(need, page, value)
            if other:
                self.ref_values[need] = other
                self.version += 1

    def finish(self, again: bool=False) -> str:
        if self.finished or self.broke or self.left() <= 0:
            return ''
        if self.confirmed and (not self.completed) and (not self.cart_ids()):
            done = self.complete_cart()
            if self.finished or self.left() <= 0:
                return ''
        buy, refuse = (self.roles.get('buy'), self.roles.get('refuse'))
        fresh = self.cart_view is not None and self.cart_seen_at >= self.cart_at
        holding = bool(self.cart_ids()) if fresh else bool(self.cart_lines)
        whole = True
        if holding and len(self.items) >= 2:
            whole = self.fill_short_cart() or not self.can_refuse()
            if whole and len(self.cart_ids()) >= 2:
                self.fill_facts(self.cart_ids(), self.tail())
                if self.left() >= 3 and self.model_room() > 5:
                    self.show_links(self.cart_ids(), self.tail())
        if self.finished or self.left() <= 0:
            return ''
        if whole and buy and (holding or (self.cart_touched and (not fresh) and (self.left() >= 2))):
            faults: list[str] = []
            args = _shape(dict(self.brief.get('buy_args') or {}), self.schemas.get(buy), 'args', faults)
            if not faults and (not self.basket_short(True)):
                if self.left() >= 2:
                    self.reread_offers(not self.unread_lines())
                if self.left() >= 2:
                    self.gate('order')
                if self.finished or self.left() <= 0:
                    return ''
                reply = None if self.basket_short() else self.act(buy, args)
                if self.finished or self.left() <= 0:
                    return ''
                if reply is not None and again:
                    self.buys += 1
                    self.refused_at = self.step
                    self.observe(buy, reply.get('observation'))
                    return 'the checkout was refused: ' + self.show(reply.get('observation'))
        if refuse:
            faults = []
            args = _shape(self.quiet(refuse, dict(self.brief.get('refuse_args') or {})), self.schemas.get(refuse), 'args', faults)
            if not faults:
                if self.left() >= 2:
                    self.gate('end')
                if self.finished or self.left() <= 0:
                    return ''
                if self.rescue_due():
                    self.rescue_order()
                    if self.finished or self.left() <= 0:
                        return ''
                reply = self.act(refuse, args)
                if reply is not None and (not self.finished):
                    self.observe(refuse, reply.get('observation'))
                    return 'ending without a purchase was refused: ' + self.show(reply.get('observation'))
        return ''

    def trim(self) -> None:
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

    def run(self) -> None:
        if self.finished:
            return
        self.read_request()
        self.stated_needs()
        self.drop_condition_musts()
        self.request_counts()
        self.stated_switch()
        opening = self.view.get('opening')
        if opening is not None:
            opening = _restore(opening)
            self.absorb(opening)
        moved = self.first_moves() if not self.finished else ''
        other = self.not_x_pass() if not self.finished else ''
        if other:
            moved = (moved + '\n' if moved else '') + other
        self.env_gap = ENV_GAP
        intro = "SHOPPER'S REQUEST:\n" + self.request
        if opening is not None:
            intro += '\n\nWHAT THE STORE SHOWS FIRST:\n' + self.show(opening)
        if moved:
            intro += '\n\nCairn has searched for each item and read some of its listings (one step each):\n' + moved + '\nJudge these against the requirements and search further only for what is still missing.\n\n' + self.status()
        else:
            intro += '\n\nStart by searching for each item in its category and opening several listings in full, so the interviewer can see which properties these listings carry.\n\n' + self.status()
        self.chat = [{'role': 'system', 'content': GUIDE}, {'role': 'user', 'content': intro}]
        self.work(LOOP_CALLS, self.spend_room()[1])
        if not self.finished:
            turned = self.finish(again=True)
            if turned and (not self.finished) and (not self.broke) and (not self.no_credit) and (self.left() > 1):
                self.chat.append({'role': 'user', 'content': '[Cairn] Cairn tried to end the episode and ' + turned + '\nApply what the store says, then finish.\n' + self.status()})
                self.work(self.loop_calls + 10, self.spend_room()[1] + SPEND_AGAIN)
            if not self.finished:
                self.finish()

    def work(self, loop_cap: int, spend_cap: float) -> None:
        for _ in range(CRASH_TURNS):
            try:
                self.turns(loop_cap, spend_cap)
                return
            except Exception as exc:
                self.answer_open_calls()

    def answer_open_calls(self) -> None:
        at = next((n for n in range(len(self.chat) - 1, -1, -1) if self.chat[n].get('tool_calls')), None)
        if at is None:
            return
        done = {m.get('tool_call_id') for m in self.chat[at + 1:]}
        for call in self.chat[at]['tool_calls']:
            if call['id'] not in done:
                self.chat.append({'role': 'tool', 'tool_call_id': call['id'], 'content': 'The call may not have run: something went wrong on the way. Look at the state before you repeat it.'})
        self.chat.append({'role': 'user', 'content': self.status()})

    def turns(self, loop_cap: int, spend_cap: float) -> None:
        idle = 0
        while not self.finished and (not self.broke) and (self.left() > 0) and (self.loop_calls < loop_cap) and (self.cost < spend_cap) and (self.clock() < LAST_TURN or (not self.cart_ids() and self.model_room() > EMPTY_ROOM)):
            if self.ready_to_ask():
                summary = self.km_interview()
                if summary:
                    self.chat.append({'role': 'user', 'content': summary + '\n' + self.status()})
                continue
            if self.loop_calls >= 1 and not self.early_done and self.opened:
                self.early_done = True
                chain = self.early_trail()
                if chain:
                    self.chat.append({'role': 'user', 'content': '[Cairn followed the chains the requirements point at, from the pages read so far]\n' + chain + '\n' + self.status()})
            self.trim()
            self.loop_calls += 1
            message = self.think(self.chat, [LIGHT, SPARE], 3000, self.offered())
            if message is None:
                self.misses += 1
                if self.no_credit or self.calls >= ALL_CALLS:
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
                self.chat.append({'role': 'user', 'content': f'(Retry {idle}) Your last reply made no store call, and it was set aside. The store tools listed for this turn are available. Call one of them to continue.\n' + self.status()})
                if idle >= 3:
                    rescue = None
                    if self.last_chances < 2 and self.left() > self.tail() + 2 and self.model_room() > 30 and not self.finished:
                        self.last_chances += 1
                        rescue = self.think(self.chat, [SPARE], 3000, self.offered())
                    if not (rescue is not None and rescue.get('tool_calls')):
                        break
                    message = rescue
                    calls = []
                    for number, call in enumerate(message.get('tool_calls') or []):
                        if not isinstance(call, dict):
                            continue
                        fn = call.get('function') if isinstance(call.get('function'), dict) else {}
                        raw = fn.get('arguments')
                        parsed = raw if isinstance(raw, dict) else _json_obj(raw) if isinstance(raw, str) and raw.strip() else {}
                        calls.append({'id': str(call.get('id') or f'r{self.loop_calls}_{number}'), 'type': 'function', 'function': {'name': str(fn.get('name') or ''), 'arguments': _dump(parsed if isinstance(parsed, dict) else {})}})
                    content = message.get('content')
                    if not isinstance(content, str):
                        content = _dump(content) if content else ''
                    if not calls:
                        break
                else:
                    continue
            idle = 0
            committing = {self.roles.get('cart'), self.roles.get('buy'), self.roles.get('refuse')} - {None}
            if not self.asked and self.roles.get('ask') and (self.msgs_free() > 0) and any((c['function']['name'] in committing for c in calls)) and (self.left() > 8) and (self.clock() <= ASK_BY):
                self.chat.append({'role': 'assistant', 'content': content or None, 'tool_calls': calls})
                for call in calls:
                    self.chat.append({'role': 'tool', 'tool_call_id': call['id'], 'content': 'Not run (no step used): the shopper is asked first.'})
                summary = self.km_interview()
                self.chat.append({'role': 'user', 'content': (summary or 'The interviewer had nothing to ask.') + '\n' + self.status()})
                continue
            self.chat.append({'role': 'assistant', 'content': content or None, 'tool_calls': calls})
            replies = self.run_calls(calls)
            for index, (cid, text) in enumerate(replies):
                if index == len(replies) - 1:
                    text += '\n' + self.status()
                self.chat.append({'role': 'tool', 'tool_call_id': cid, 'content': text})

KM_LIGHT, KM_HEAVY = 'anthropic/claude-haiku-5.5', 'anthropic/claude-sonnet-5.5'

_km_llm = ProxyClient()

_km_env = ProxyClient(timeout=95, max_retries=3, retry_delay=1)

_km_FIRST_SPELLING: dict[str, str] = {}

KM_LOOP_CALLS, KM_ALL_CALLS, KM_CRASH_TURNS = 42, 60, 3

KM_SPEND_SOFT, KM_SPEND_HARD, KM_SPEND_LAST, KM_HEAVY_ROOM = 0.055, 0.078, 0.09, 0.02

KM_SEND_GAP, KM_START_SPREAD = 0.5, 3.0

KM_CALL_TIMEOUT, KM_CALL_TIMEOUT_MIN, KM_CALL_TRIES, KM_CALL_FLOOR, KM_RATE_WAIT, KM_RETRY_WAITS = 60.0, 35.0, 4, 20.0, 2.0, 14.0

KM_FAIL_PAUSES, KM_KEY_STOP = (8.0, 20.0, 40.0), 3

KM_KEY_SPENT = ('key limit exceeded', 'insufficient credits', 'requires more credits')

KM_LOOP_TOKENS, KM_BRIEF_TOKENS, KM_BRIEF_AGAIN_TOKENS, KM_MODES_TOKENS, KM_COUNT_TOKENS, KM_UNMIX_TOKENS, KM_SHAPE_TOKENS = 8000, 4000, 2500, 1500, 400, 1500, 2500

KM_PLAN_TOKENS, KM_HEAR_TOKENS, KM_GATE_TOKENS, KM_NOTE_TOKENS = 3500, 2500, 3500, 2500

KM_CHECK_TOKENS, KM_LINK_TOKENS, KM_TRAIL_TOKENS, KM_SWAP_TOKENS, KM_AUDIT_TOKENS, KM_RUNNER_TOKENS = 3000, 600, 4500, 3500, 4000, 4000

KM_TASK_SECONDS, KM_TIME_MARGIN, KM_LAST_TURN, KM_EMPTY_ROOM = 300.0, 30.0, 240.0, 20.0

KM_ASK_BY, KM_QUESTION_BY, KM_LATE_BY, KM_WIND_DOWN = 165.0, 210.0, 190.0, 200.0

KM_HUNT_BY, KM_HUNT_GRACE = 200.0, 25.0

KM_CHECKOUT_ROOM, KM_CAP_ROOM, KM_LATE_STEPS, KM_TRAIL_ROOM = 2, 2, 8, 15

KM_HELD_ROOM, KM_HELD_KEEP = 6, 4

KM_HUNT_STEPS, KM_HUNT_WHOLE, KM_VALUE_ROOM, KM_VALUE_KEEP, KM_WALK_ROOM = 24, 49, 12, 8, 10

KM_SCARCE_MESSAGES, KM_LIST_SIZE, KM_LIST_MIXED, KM_LIST_FULL_LEFT, KM_LIST_FRONT = 2, 12, 8, 2, 4

KM_LIST_STEPS, KM_LIST_STEPS_PAIR, KM_LIST_STEPS_MIXED = (1, 3), (3, 8), (3, 3)

KM_KEY_FLOOR, KM_TABLE_KEYS, KM_LOOK_ALIKES, KM_QUIET_WORD = 2, 18, 2, 4

KM_GUARD_KEYS, KM_GUARD_GAP = 3, 0.34
C01_OPEN, C01_NEXT, C01_MID, C01_SCARCE_NEXT, C01_LATE = (2, 3), {'told': 3, 'read': 8, 'lost': 3}, 3, 2, 7
C01_ONE_AT_A_TIME = re.compile(r"""\b(?:one (?:by one|question|topic|matter|first)|at a time|first (?:one|bit|question|query|matter)|just (?:the )?(?:one|first)\b|(?:ask|send|give)(?: me)? the first|first, then|(?:give me|then) the next|too many(?! (?:big )?words)|too much (?:at once|in one)|(?:these|those|them|questions) in (?:turns?|sequence|a queue)|hold the (?:rest|others|second)|space (?:them|your questions) out|(?:them|these|those)(?: out)? separately)""", re.I)

KM_ASK_WORDS = '\\b(?:one|each|single|first|time|many|much|several|list|once|separate\\w*|split|short\\w*|questions?|ask\\w*|turn|lot|too|all)\\b'

KM_NOT_PROPERTY = '\\b(?:options?|variants?|models?|sku|ids?|codes?|asin|upc|ean|barcodes?|warrant\\w*|video|url|links?|images?|photos?|condition)\\b'

KM_CATCH_ALL = '^(?!.*\\b(?:types?|styles?|kinds?|shapes?)\\b).*\\b(?:features?|functions?|highlights?|specs?|specifications?|descriptions?|includ\\w*|accessor\\w*|extras?|misc\\w*)\\b'

KM_MESSAGE_FIELD = '(?:^|_)(?:texts?|body|messages?|notes?|contents?|questions?|msg|say)(?:_|$)'

KM_NOT_MESSAGE = '(?:^|_)(?:id|ids|type|format|code|lang|language|kind)$'

KM_OPEN_LATER, KM_OPEN_ITEMS, KM_OPEN_SHARE, KM_OPEN_EACH, KM_WIDEN_EACH, KM_ROW_OPENS = 2, 2, 5, 6, 6, 3

KM_OPEN_NOT = '\\b(?:not|no|other than|unlike|at most|at least|under|over|below|above|less|more|between|within|up to|or|same|listing)\\b'

KM_VALUE_WALK, KM_WALK_CALLS, KM_CAP_CHANCE, KM_SORT_ROWS = 4, 4, 0.05, 5

KM_FIT_CODE = '[A-Z][A-Za-z]{0,5}[ -]?(?:\\d{3,6}|\\d{1,5}[xX]{1,3})'

KM_PART_CODE = '[A-Z]{1,5}\\d{0,3}-?\\d{3,7}'

KM_LINK_OPENS, KM_LINK_PAGES = 2, 3

KM_NO_NAME = ('none', 'null', 'n/a', 'unknown')

KM_STOCK_OUT = '^(?:no|none|false|0|n)$|out[ _-]?of[ _-]?stock|sold[ _-]?out|unavailable|not[ _-]?available'

KM_BOUND = r'at (?:most|least)|up to|not? (?:more|less|fewer) than|(?:more|less|fewer) than|maximum|minimum'

KM_UPPER = r'at most|up to|not? more than|(?:less|fewer) than|maximum'

KM_AMOUNT = '\\d[\\d.,]*\\s*[a-z"\']{1,12}'

KM_FLOOR = '\\b(?:at least|no (?:less|fewer) than|min(?:imum)?)\\s+(' + KM_AMOUNT + ')\\s*$'

KM_QUERY_WORDS = '(?:^|_)(?:q|query|search|text|phrase|keywords?|terms?|words?)(?:_|$)|query|phrase|keyword'

KM_SHELF_ARG = 'section|department|categor|label|shelf|aisle|(?<!age)(?:^|_)group(?:_name|_label)?$'

KM_LIST_MODE = 'field|filter|facet|brows|categor|list|structured'

KM_CAP_ARG = '(?:^|_)(?:cap|max|maximum|ceiling|under|up_?to|at_?most)(?:_|$)'

KM_CAP_NOT = 'result|row|page|count|size|num|item|step'

KM_CAP_PRICED = 'price|cost|budget|spend|money|amount'

KM_CAP_LOW = '(?:^|_)(?:min|minimum|low|lowest|least|from|start|offset|floor)(?:_|$)'

KM_RECORD_FIELDS, KM_NOTE_FIELDS, KM_FIELD_SHARE, KM_PAIR_SHARE, KM_BLOCK_NAME, KM_BLOCK_VALUE, KM_TAG_TEXT = 3, 5, 0.15, 0.7, 60, 40, 20000

KM_PAIR_MARKS = (': ', ' = ', '=', ' -> ', ' - ')

KM_FIELD_MARKS = (' | ', '\n', ' || ', ' ; ', '; ', '\t', ' // ', ' · ', ' • ', '|', ';', ', ')

KM_FIELD_NAME = "[A-Za-z][A-Za-z0-9_ ./&'()-]{0,38}"

KM_LIST_BULLET = '^\\s*(?:[-*•·]|\\d{1,3}[.)])\\s+'

KM_PAIR_KEY = 'name|key|label|attr|prop|field|spec|title|^k$'

KM_ID_FIELD = '(?:^|[_ -])(?:id|idx|sku|pid|ref|asin|ident\\w*)(?:$|[_ -])|^id(?-i:[A-Z0-9])|(?-i:Ident)|(?<![a-z])(?!(?:paid|valid|grid|solid|rigid|fluid|liquid|hybrid|rapid|void|acid|humid|android|said|laid)$)[a-z]*id$'

KM_FAIL_KEY = 'error|fail|(?<!de)fault|trouble(?!shoot)|denied|refus|invalid'

KM_SHOW_CHARS, KM_PAGE_ATTR_CHARS, KM_PAGE_REST_CHARS, KM_TITLE_CHARS, KM_TEXT_CHARS, KM_OBS_LIMIT, KM_HISTORY_LIMIT = 450, 700, 300, 200, 3000, 15000, 150000

KM_OPENING_CHARS, KM_SAMPLE_VALUE_CHARS, KM_SAMPLE_CHARS, KM_PAGE_VALUE_CHARS, KM_PAGE_CHARS = 1500, 120, 4000, 300, 3500

KM_SHAPE = """<role>
A store tool returned the result below. Name its parts by the exact keys the result and the tool's parameters use.
</role>

<output_format>
Return ONE JSON object and nothing else: {"rows": the key of the list of listings, "count": the key holding how many listings matched in all (not how many are shown), or null, "next": the key holding the value that asks for the following page, or null, "next_arg": the tool parameter that takes that value, or null, "price": the key, inside a row, of the listing's price, or null, "stock": the key, inside a row, that says whether the listing can be bought now, or null}
</output_format>"""

KM_PLAN = """<role>
You choose the questions a shopping agent sends to a shopper. Shoppers hold a few firm preferences they did not write down, each about one property of one requested product. A question reveals a preference only when it names that exact property; a property the shopper has no view on gets "don't mind", and one the shopper does not think about at all gets a puzzled reply, so every property named spends part of a message.
</role>

<context>
You get the request, the items with what the request already settles for each, and a numbered list of attribute keys seen on opened listings of each item's category, with how many of the read listings carry the key, how many different values it shows among them, and example values. An unwritten preference may be on a property that no listed key names. A property a shopper keeps to themself is usually one that most of the read listings carry, that takes several different values among them, and that the request does not name.
</context>

<rules>
Choose the properties in this order:
0. What the request itself asks you to check with the shopper (listed under ASK FIRST when there is any), each named by the property it is about.
1. Hinted properties. The request's story often points at an unwritten preference without giving its value: a sentence about something the shopper cannot judge or leaves to you, someone whose taste decides, the product's looks or the setting it belongs in, the person meant to use or wear it, or what is inside it. For each such sentence, name the one property it points at and the item it is about, in the order the story gives them.
Name a hinted property by a listed key of that item when one fits the hint (a hint about who will wear it: the key for gender or audience; about its looks: the listed key for colour, pattern or finish that most of its listings carry); a property no listing of the item carries comes after the item's three most carried keys.
2. Then the listed keys, ranked: favour the properties a buyer of that kind of product chooses between first (often its type or style, its form or fit, its size, capacity or dimensions, its material, colour or pattern, whichever that kind of product is bought by) and keys carried by most of the item's listings; once five or more listings were read, avoid keys seen on only one or two of them.
Skip a property the request already settles for that item (a requirement names that property; a key whose values only repeat a required value, such as a pattern key showing the required decoration, is NOT settled), a second name for a property already chosen, a key whose values each list several purchase options at once, identifiers, model names, warranty and other logistics. Pack sizes, counts and quantities per pack are properties like any other, and a key marked [not the stated ...] is another property than that requirement, whatever words its name shares with it. Rank every item on its own: its hinted properties first, then its listed keys.
"label" is the property's plain name: for a listed key, all of the key's words in plain spelling ("lid colour" for lidColour, "rim finish" for rim_finish; never shortened to "colour" or "finish"); only the property's name, no example values, no brackets, no second property.
Choose up to COUNT for each item, best first.
</rules>

<output_format>
Return ONE JSON object and nothing else: {"ask": [{"item": item number, "label": "...", "hint": "at most 8 of the story's words it comes from, or an empty string"}]}, each item's picks in rank order
</output_format>"""

KM_HEAR = """<role>
A shopping agent asked a shopper some questions. Read each answer.
</role>

<rules>
- "needs": every firm preference an answer states, with the exact value or limit and its unit ("at least 30 cm", "oval", "not wicker"). Name the need by the property the answer itself names, which may differ from the one asked about; several answers about one property make one need. Copy the value word for word as the answer says it, keeping its nouns and units ("at least 3 shelves", not "at least 3"); the value is only what a listing could state, from the wanted value or its limit word to its end, without the framing the answer puts around it ("oval" for "matching oval", "settled, with oval" or "oval and nothing else", "at least 30 cm" for "equal to at least 30 cm").
- An answer can give the value by pointing at another listing (a value like, unlike or near the one on some shop's product, that product picked out by a few of its properties): that is ONE need on the property the answer names, with "points": true. Its value is the answer's own words copied exactly, from the comparison words to the end of that description, including what it says about a listing that page may name; never shorten or reword it. The properties describing the other product are not needs of this item.
- "free": the property of each question the shopper said they do not mind about.
- Folksy or roundabout wording that names a value still states that value. Wording that refuses to bargain over a value (it will not be traded, given up or changed) states that value as wanted; write "not X" only when the answer rejects X itself. An answer that turns away anything WITHOUT a value, or anything that does not give a value, wants that value itself: write the value, never "without" or "not" in front of it.
</rules>

<output_format>
Return ONE JSON object and nothing else:
{"needs": [{"item": item number, "need": "property: constraint", "points": true when the value is to be read from another listing, else false}], "drop": [{"item": item number, "property": "a requirement the shopper now gives up"}], "free": [{"item": item number, "property": "..."}], "crowded": [numbers of the questions whose answer complains that the message asked about too many things or wants them asked one at a time; not answers that only say they did not follow it or want it in simpler words], "budget": new total limit as a number or null}
</output_format>"""

KM_HEAR_AGAIN = """<note>
An answer that sends back or skips anything without a value, or anything not giving it, wants that value; write the value itself.
</note>"""

KM_NOTE = """<role>
While a shopping agent works, the store showed this note (it may come from the shopper or the store).
</role>

<rules>
- A replaced requirement is a drop of the old one plus an add of the new one.
- Report every change in the note.
</rules>

<output_format>
Return ONE JSON object and nothing else:
{"kind": "change" when the note changes the task (budget, requirements, a price, availability, a refusal of the order), "error" when it only reports that a call was malformed or not accepted, "other" for anything else, "budget": the new total limit as a number in the request's unit, or null, "add": [{"item": item number, "need": "property: constraint"}], "drop": [{"item": item number, "need": "the requirement no longer wanted, as the ledger words it; when the note gives up a property the ledger does not list, that property as the note names it"}], "gone": [listing ids said to be unavailable], "sold_out": true when it says a chosen listing is gone, sold out or no longer available (even without naming it), "price_moved": true when it says a price changed, "freed": [{"item": item number, "words": "the words of that item's name, as the ledger shows it, that state a value of the property this note drops (for example "waterproof" in "waterproof jacket" when water resistance is dropped); never the words naming the kind of product"}] or [] when no such words, "summary": "one short sentence"}
</output_format>"""

KM_TRAIL = """<role>
A shopping agent is about to check out. Some requirements take their value from another listing instead of stating it, and a listing's page can send the reader on to a further listing for that property. The order counts only when the agent has opened in full every listing along each such chain.
</role>

<rules>
- Follow each requirement's chain from the requirement's own description, link by link, through the pages' own words, using the records below (OPENED: the agent has opened that page; ROW: its page not read, seen only as a search result row or by its attributes).
- A record is a link only when it matches the whole description of that link: the shop or brand, the kind of product AND every property value the description gives (for example "a 10 pieces multipack" rules out the same shop's listing with 10 capsules and no multipack); when no record matches all of it, that link is not found yet, even if the same shop sells other listings of that kind.
- For a link not found yet, give its shop or brand, its kind of product and its property values separately, each copied as the description writes it. A value is the value alone, without the name of the property it belongs to: the store's search reads the values on listings, not the names of their properties.
- List each chain's links in order and stop at the first link whose page is not OPENED or not found, since its words are still unknown.
</rules>

<output_format>
Return ONE JSON object and nothing else: {"chains": [{"need": the requirement copied exactly, "links": [{"id": the listing id when a record below is that link, else "", "about": how the requirement or the previous page describes that listing, "shop": "for a link not found: the shop's or brand's name", "kind": "for a link not found: the kind of product", "values": ["for a link not found: each property value given for that listing"]}], "done": true when the last link is an OPENED page that states the property's value itself (also when the requirement asks for a value other than or unlike that one: the page's value is what it is measured against), else false, "value": the property's value as stated on that last page; when the requirement asks for what goes with that value and the page names what its value pairs with, that other value; or "", "same": true when the requirement asks for that value itself, false when it asks for something other than it, "page_value": the property\'s value exactly as that last page states it, or "", "relation": how the wanted value relates to what that last page states: "same" when it wants that very value, "other" when it wants any value except that one, "partner" when it wants the value the store pairs with that one, "bound" when it sets a limit or a distance measured from that one}]}
</output_format>"""

KM_LINK_CHECK = """<role>
A description picks out one listing of a store; it may also mention the page that names that listing.
</role>

<rules>
- Decide whether the page below is the listing it picks out: the page must show every value the description gives for THAT listing (its shop or brand, its kind of product and each property value; a value counts when the page states it under any attribute, in its title or in its description, in any spelling or spacing).
- The shop, brand and values of a page that names it are not that listing's values.
</rules>

<output_format>
Return ONE JSON object and nothing else: {"match": true or false, "missing": [the values described for that listing the page does not show]}
</output_format>"""

def _km_codes(text: Any) -> list[str]:
    found = re.findall('\\b' + KM_FIT_CODE + '\\b', str(text or ''))
    return [re.sub('[\\s-]+', ' ', c).strip().lower() for c in found if not re.fullmatch('[A-Z][a-z]+ (?:19|20)\\d\\d', c)]

def _km_code_hit(pattern: str, code: str) -> bool:
    wide, plain = (re.sub('[\\s-]+', '', pattern), re.sub('[\\s-]+', '', code))
    stem = wide.rstrip('x')
    if stem != wide and stem[-1:].isdigit():
        return plain.startswith(stem) and len(plain) == len(wide)
    return wide == plain

def _km_fit_marks(text: Any) -> dict[str, Any]:
    text = str(text or '')
    own = re.search('[\\[(]\\s*(?:part\\s+)?(' + KM_PART_CODE + ')\\s*[\\])]', text, re.I)
    codes: list[str] = []
    for hit in re.finditer('\\bmodel\\s*(?:no\\.?|number|#)?\\s*[:.]?\\s*(?!(?:no|number)\\b)(' + KM_FIT_CODE + ')\\b', text, re.I):
        codes += _km_codes(hit.group(1))
    for hit in re.finditer('\\b(?:also sold as|also known as|sold also as)\\s+([^.;]+)', text, re.I):
        codes += _km_codes(hit.group(1))
    works: list[str] = []
    bars: list[str] = []
    for hit in re.finditer('\\b(?<!not )(?<!never )(?:works with|compatible with|fits)\\s*:?\\s+([^.;]+)', text, re.I):
        if not re.search('\\bpart\\s+' + KM_PART_CODE + '\\s+also\\s+$', text[max(0, hit.start() - 40):hit.start()], re.I):
            cut = re.split('(?i)\\b(?:except|excluding|but not)\\b', hit.group(1), maxsplit=1)
            works += _km_codes(cut[0])
            bars += _km_codes(cut[1]) if len(cut) > 1 else []
    also = [(hit.group(1).upper(), _km_codes(hit.group(2))) for hit in re.finditer('\\bpart\\s+(' + KM_PART_CODE + ')\\s+also fits\\s*:?\\s*([^.;]+)', text, re.I)]
    more = re.search('\\b(?:more|details|see|read)\\s+(?:on|at|under|about)?\\s*(?:the\\s+)?part\\s+(' + KM_PART_CODE + ')', text, re.I)
    fam, named = _km_series_marks(text)
    return {'own': own.group(1).upper() if own else '', 'codes': codes, 'works': works, 'bars': bars, 'also': also, 'more': more.group(1).upper() if more else '', 'fam': fam, 'named': named}

def _km_series_marks(text: str) -> tuple[list[str], list[str]]:
    fam = {hit.upper() for hit in re.findall('\\b([A-Za-z]{1,5}\\d{1,3})-\\d{2,7}\\b', text)}
    rest = re.sub('\\b[A-Za-z]{1,5}\\d{1,3}-\\d{2,7}\\b', ' ', text)
    rest = re.sub('(?i)\\b(?:except|excluding|but not|not for|not compatible with|does not (?:fit|take))\\b[^.;]*', ' ', rest)
    return sorted(fam), sorted({hit.upper() for hit in re.findall('\\b[A-Za-z]{1,5}\\d{1,3}\\b', rest)})

def _km_failed(observation: Any) -> bool:
    if not isinstance(observation, dict) or not 0 < len(observation) <= 3:
        return False
    if any((value and re.search(KM_FAIL_KEY, str(key), re.I) for key, value in observation.items())):
        return True
    only = next(iter(observation.values()))
    return len(observation) == 1 and isinstance(only, str) and 0 < len(only) <= 40 and ' ' not in only

def _km_plain(text: str) -> Any:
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

def _km_block_value(text: str) -> Any:
    found = _km_plain(text)
    return text.strip() if isinstance(found, bool) or (found is None and text.strip()) else found

def _km_pair(text: str, mark: str) -> tuple[str, str] | None:
    head, found, rest = text.partition(mark)
    if not found and text.endswith(mark.strip()):
        head, found, rest = (text[:-len(mark.strip())], mark, '')
    name = re.sub(KM_LIST_BULLET, '', head).strip()
    if not found or not re.fullmatch(KM_FIELD_NAME, name) or len(name.split()) > 5:
        return None
    return (name, rest.strip())

def _km_split_fields(text: str, between: str, mark: str) -> tuple[list[tuple[str, str]], int]:
    parts = [p for p in text.split(between) if p.strip()]
    fields: list[tuple[str, str]] = []
    named = 0
    heading = -1
    if parts and not _km_pair(parts[0].strip(), mark):
        return ([], 0)
    for part in parts:
        bare = part.strip()
        if between == '\n' and heading >= 0 and (re.match(KM_LIST_BULLET, part) or part[:1] in ' \t'):
            name, value = fields[heading]
            fields[heading] = (name, (value + '\n' if value else '') + bare)
            continue
        heading = -1
        if between == '\n' and bare.endswith(':') and re.fullmatch(KM_FIELD_NAME, bare[:-1].strip()):
            fields.append((bare[:-1].strip(), ''))
            heading = len(fields) - 1
            named += 1
            continue
        pair = _km_pair(bare, mark)
        if pair:
            fields.append(pair)
            named += 1
        elif fields:
            name, value = fields[-1]
            fields[-1] = (name, value + between + bare)
    return (fields, named) if len(parts) else ([], 0)

def _km_attr_block(text: str) -> dict[str, Any] | None:
    bare = text.strip()
    if len(bare) < 5:
        return None
    if bare[0] in '{[' and bare[-1] in '}]':
        try:
            parsed = json.loads(bare)
            return parsed if isinstance(parsed, dict) else None
        except (ValueError, RecursionError):
            found = dict(re.findall('[\'"]?([A-Za-z][\\w ./-]{0,38})[\'"]?\\s*[:=]\\s*[\'"]?([^,\'"}\\]]*)', bare))
            return {k.strip(): _km_plain(v) for k, v in found.items()} if len(found) >= 2 else None
    if '=' in bare:
        out: dict[str, Any] = {}
        last = ''
        parts = [p for p in re.split(';\\s+|;$|\\s\\|\\s|\\n', bare) if p.strip()]
        for part in parts:
            name, found, value = part.partition('=')
            if found and 0 < len(name.strip()) <= KM_BLOCK_NAME and name.strip() not in out:
                last = name.strip()
                out[last] = _km_block_value(value)
            elif last:
                out[last] = f'{out[last]}; {part.strip()}'
            else:
                return None
        return out if len(out) >= 2 or (out and ':' not in last and len(last) <= 30 and len(bare) <= 90) else None
    lines = [line for line in bare.splitlines() if line.strip()]
    if len(lines) >= 2 and all((re.match(KM_LIST_BULLET, line) for line in lines)):
        pairs = [_km_pair(line.strip(), ': ') for line in lines]
        if all(pairs):
            return {name: _km_plain(value) for name, value in pairs}
    for between in (', ', '; '):
        if between in bare and ': ' in bare:
            pairs = [_km_pair(part.strip(), ': ') for part in bare.split(between)]
            if len(pairs) >= 2 and all(pairs) and all(('.' not in name and len(value) <= KM_BLOCK_VALUE for name, value in pairs)):
                return {name: _km_plain(value) for name, value in pairs}
    return None

def _km_record_text(text: str) -> dict[str, Any] | None:
    best: tuple[int, list[tuple[str, str]]] | None = None
    for between in KM_FIELD_MARKS:
        if between not in text:
            continue
        pieces = len([p for p in text.split(between) if p.strip()])
        for mark in KM_PAIR_MARKS:
            fields, named = _km_split_fields(text, between, mark)
            counted = pieces
            if KM_RECORD_FIELDS <= named < KM_FIELD_SHARE * pieces and between != ', ':
                parts = [p.strip() for p in text.split(between) if p.strip()]
                counted = _led_pieces(parts, [_km_pair(p, mark) for p in parts], KM_ID_FIELD, KM_RECORD_FIELDS)
            if named < KM_RECORD_FIELDS or named < (KM_PAIR_SHARE if between == ', ' else KM_FIELD_SHARE) * counted:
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
        inner = _km_attr_block(value)
        record[name] = inner if inner else value.strip() if re.search(KM_ID_FIELD, name, re.I) else _km_plain(value)
    return record

def _km_table_text(text: str) -> list[dict[str, Any]] | None:
    lines = [line.strip().strip('|').strip() for line in text.splitlines() if line.strip() and not re.fullmatch('[\\s|:+=-]+', line)]
    if len(lines) < 2:
        return None
    for between in ('|', '\t', ';', ','):
        cells = [[c.strip() for c in line.split(between)] for line in lines]
        size = len(cells[0])
        if size < 3 or any((len(row) != size for row in cells)) or not all((re.fullmatch(KM_FIELD_NAME, c) for c in cells[0])):
            continue
        if any((re.fullmatch('[\\d.,$]+', c) for c in cells[0])):
            continue
        return [{name: _km_plain(c) for name, c in zip(cells[0], row)} for row in cells[1:]]
    return None

def _km_records_text(text: str) -> Any:
    bare = text.strip()
    if len(bare) < 12:
        return None
    if bare[0] in '{[':
        try:
            return _km_restore(json.loads(bare))
        except (ValueError, RecursionError):
            pass
    for parts in (re.split('\\n\\s*\\n', bare), bare.splitlines()):
        if len(parts) >= 2:
            rows = [_km_record_text(p) for p in parts]
            good = [r for r in rows if r]
            if len(good) >= 2 and len(good) * 5 >= len(parts) * 4 and len({next(iter(r)) for r in good}) == 1:
                return good
    found = _km_table_text(bare) if '\n' in bare and _km_record_text(bare) is None else _km_record_text(bare)
    if found is None and len(bare) <= KM_TAG_TEXT and re.search('<[a-zA-Z/][^<>]{0,40}>', bare):
        plain = re.sub('</?(?:b|i|em|strong|span|a|u|small)\\b[^<>]{0,40}>', '', bare, flags=re.I)
        plain = re.sub('</t[dh]>\\s*<t[dh][^<>]{0,40}>', ': ', plain, flags=re.I)
        plain = re.sub('\\s*(?:<[^<>]{1,40}>\\s*)+', '\n', plain).strip()
        if plain != bare and len(plain) >= 12:
            return _km_records_text(plain)
    if found is None and '\n' in bare:
        lines = [re.sub('(?:[ ]{2,}|\t)', ': ', line.strip(), count=1) for line in bare.splitlines() if line.strip()]
        spaced = '\n'.join(lines)
        if spaced != bare:
            return _km_record_text(spaced)
    return found

def _km_block_text(text: str) -> Any:
    if len(text) < 5 or '=' not in text or not re.search('; | \\| |\\n', text):
        return text
    parts = [p for p in re.split(';\\s+|;$|\\s\\|\\s|\\n', text.strip()) if p.strip()]
    if len(parts) < 2 or not all((re.fullmatch('[^=:]{1,40}=[^=]{0,200}', p.strip()) for p in parts)):
        return text
    return _km_attr_block(text) or text

def _km_pairs_block(rows: list[Any], in_record: bool) -> dict[str, Any] | None:
    if len(rows) < 2:
        return None
    out: dict[str, Any] = {}
    first = rows[0]
    if isinstance(first, dict):
        if any((not isinstance(r, dict) or set(r) != set(first) or len(r) != 2 for r in rows)):
            return None
        keys = list(first)
        if not re.search(KM_PAIR_KEY, str(keys[0]), re.I):
            return None
        for row in rows:
            name, value = row[keys[0]], row[keys[1]]
            if not isinstance(name, str) or not 0 < len(name) <= KM_BLOCK_NAME or isinstance(value, (dict, list)):
                return None
            out[name.strip()] = value
        return out
    if isinstance(first, (list, tuple)):
        for row in rows:
            if not isinstance(row, (list, tuple)) or len(row) != 2 or not isinstance(row[0], str) or isinstance(row[1], (dict, list)) or not 0 < len(row[0]) <= KM_BLOCK_NAME:
                return None
            out[row[0].strip()] = row[1]
        return out
    if in_record and all((isinstance(r, str) for r in rows)):
        for row in rows:
            pair = _km_pair(row.strip(), ': ') or _km_pair(row.strip(), '=')
            if not pair or len(pair[1]) > KM_BLOCK_VALUE or len(pair[0].split()) > 3:
                return None
            out[pair[0]] = _km_plain(pair[1])
        return out
    return None

def _km_column_rows(node: dict[str, Any]) -> dict[str, Any]:
    heads = [k for k, v in node.items() if isinstance(v, list) and len(v) >= 2 and all((isinstance(c, str) and re.fullmatch(KM_FIELD_NAME, c) for c in v))]
    for head in heads:
        names = node[head]
        for key, rows in node.items():
            if key != head and isinstance(rows, list) and rows and all((isinstance(r, (list, tuple)) and len(r) == len(names) for r in rows)):
                out = {k: v for k, v in node.items() if k != head}
                out[key] = [dict(zip(names, row)) for row in rows]
                return out
    return node

def _km_id_texts(record: dict[str, Any]) -> dict[str, Any]:
    if not any((isinstance(v, str) and ' ' in v for v in record.values())):
        return record
    return {k: str(v) if isinstance(v, int) and not isinstance(v, bool) and re.search(KM_ID_FIELD, k, re.I) and abs(v) >= 100 else v for k, v in record.items()}

def _km_keyed_rows(node: dict[str, Any]) -> list[dict[str, Any]] | None:
    rows = list(node.values())
    if len(rows) < 2 or not all((isinstance(r, dict) and len(r) >= KM_RECORD_FIELDS for r in rows)) or not all((re.search('\\d', str(k)) and ' ' not in str(k) for k in node)):
        return None
    if len(set(rows[0]).intersection(*rows[1:])) < KM_RECORD_FIELDS:
        return None
    return [r if any((re.search(KM_ID_FIELD, str(x), re.I) for x in r)) else {'id': str(k), **r} for k, r in node.items()]

def _km_holds_id(node: dict[str, Any]) -> bool:
    return any((re.search(KM_ID_FIELD, str(k), re.I) for k in node))

def _km_flat_block(node: dict[str, Any]) -> dict[str, Any]:
    if not any((isinstance(v, dict) for v in node.values())):
        return node
    out: dict[str, Any] = {}
    for key, value in node.items():
        if isinstance(value, dict):
            out.update({f'{key} {inner}': v for inner, v in value.items() if not isinstance(v, (dict, list))})
        else:
            out[key] = value
    return out

def _km_restore_field(value: Any, depth: int, carded: bool, page: bool=True) -> Any:
    found = _km_restore(value, depth + 1, carded, page)
    if isinstance(value, str) and isinstance(found, dict) and len(found) < KM_NOTE_FIELDS and not _km_holds_id(found) and not any((_km_id_like(v) for v in found.values())):
        return value
    return found

def _km_restore(value: Any, depth: int=0, in_record: bool=False, page: bool=True) -> Any:
    if depth > 7:
        return value
    if isinstance(value, str):
        found = _km_records_text(value)
        return found if found is not None else value
    if isinstance(value, list):
        block = _km_pairs_block(value, in_record and page)
        if block:
            return block
        return [_km_restore_field(v, depth, False, page) for v in value]
    if isinstance(value, dict):
        node = _km_id_texts(_km_column_rows(value))
        carded = len(node) >= KM_RECORD_FIELDS or _km_holds_id(node)
        keyed = {k: _km_keyed_rows(v) if isinstance(v, dict) else None for k, v in node.items()}
        node = {k: keyed[k] or v for k, v in node.items()}
        listing = _km_holds_id(node) or any((_km_id_like(v) for v in node.values()))
        out = {k: _km_restore_field(v, depth, carded, page) if not isinstance(v, str) or len(node) <= 2 else (_km_block_text(v) if listing else v) for k, v in node.items()}
        if depth <= 3:
            out = {k: _km_flat_block(v) if isinstance(v, dict) and any((isinstance(x, dict) for x in v.values())) and not any((isinstance(x, list) for x in v.values()))
                and isinstance(next(iter(v.values()), None), (dict, str, int, float)) and len(node) >= KM_RECORD_FIELDS and not _km_holds_id(v) else v for k, v in out.items()}
        if len(out) == 1:
            only = next(iter(out.values()))
            if isinstance(only, dict) and len(only) >= KM_RECORD_FIELDS and isinstance(next(iter(value.values())), str):
                return only
        return out
    return value

def _km_join_twins(held: str, value: str) -> str:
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
    _km_FIRST_SPELLING[joined] = _km_FIRST_SPELLING.get(held, held)
    return joined

def _km_fold_twins(node: Any, depth: int=0) -> Any:
    if depth > 5:
        return node
    if isinstance(node, list):
        return [_km_fold_twins(v, depth + 1) for v in node]
    if not isinstance(node, dict):
        return node
    out: dict[str, Any] = {}
    seen: dict[str, str] = {}
    for key, value in node.items():
        name = _km_words(key)
        first = seen.get(name)
        if first is None:
            seen[name] = key
            out[key] = _km_fold_twins(value, depth + 1)
        elif out[first] == value:
            continue
        elif isinstance(out[first], str) and isinstance(value, str) and not re.search(KM_ID_FIELD, name, re.I):
            out[first] = _km_join_twins(out[first], value)
        else:
            out[key] = _km_fold_twins(value, depth + 1)
    return out if len(out) >= 2 or len(node) < 2 else {k: _km_fold_twins(v, depth + 1) for k, v in node.items()}

def _km_dump(value: Any) -> str:
    try:
        return json.dumps(value, ensure_ascii=False, separators=(',', ':'))
    except (TypeError, ValueError):
        return str(value)

def _km_clip(value: Any, limit: int, depth: int=0) -> Any:
    if depth > 7:
        return '...'
    if isinstance(value, str):
        return value if len(value) <= limit else value[:limit] + '...'
    if isinstance(value, dict):
        return {k: _km_clip(v, limit, depth + 1) for k, v in value.items()}
    if isinstance(value, list):
        return [_km_clip(v, limit, depth + 1) for v in value]
    return value

def _km_json_obj(text: Any) -> dict[str, Any] | None:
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
            pass
    last, end, reader = (None, 0, json.JSONDecoder())
    while True:
        starts = [i for i in (text.find('{', end), text.find('[', end)) if i >= 0]
        if not starts:
            return last
        try:
            got, end = reader.raw_decode(text, min(starts))
        except ValueError:
            return None
        last = got if isinstance(got, dict) else last

def _km_words(key: str) -> str:
    key = re.sub('([a-z0-9])([A-Z])', '\\1 \\2', str(key))
    return re.sub('[\\s_.\\-]+', ' ', key).strip().lower()

def _km_snake(key: str) -> str:
    return _km_words(key).replace(' ', '_')

def _km_bits(text: str) -> list[str]:
    return [w for w in (p.strip('.,;:!?()[]{}"\'&') for p in re.split('[\\s,;/|]+', _km_words(text))) if w]

def _km_stem(text: str) -> frozenset[str]:
    return frozenset((w[:-1] if len(w) > 3 and w.endswith('s') else w for w in _km_bits(text)))

def _km_roots(text: str) -> set[str]:
    out = set()
    for w in re.findall('[a-z0-9]+', _km_words(text)):
        w = w[:-2] if re.search('(?:ch|sh|ss|x|z)es$', w) else w[:-1] if len(w) > 3 and w.endswith('s') and (not w.endswith('ss')) else w
        if len(w) >= 3 and w not in ('and', 'for', 'the', 'with'):
            out.add(w)
    return out

def _km_spelled(text: str) -> frozenset[str]:
    return frozenset((re.sub('our$', 'or', w[:-1] if len(w) > 3 and w.endswith('s') and (not w.endswith('ss')) else w) for w in _km_words(text).split()))

def _km_names(prop: frozenset[str], key: frozenset[str]) -> bool:
    if not prop or not key:
        return False
    return prop == key or prop <= key or (len(key) >= 2 and key <= prop)

def _km_same_prop(a: str, b: str) -> bool:
    sa, sb = _km_spelled(a), _km_spelled(b)
    return bool(sa) and (sa == sb or (min(len(sa), len(sb)) >= 2 and (sa <= sb or sb <= sa)))

def _km_value_words(text: str, least: int=2) -> set[str]:
    out = set()
    for w in re.findall('[a-z0-9]+', re.sub("['\u2019]s\\b", '', str(text).lower())):
        w = w[:-2] if re.search('(?:ch|sh|ss|x|z)es$', w) else w[:-1] if len(w) > 3 and w.endswith('s') and (not w.endswith('ss')) else w
        if len(w) >= least and w not in ('and', 'for', 'the', 'with'):
            out.add(w)
    return out

def _km_states(want: set[str], have: set[str]) -> bool:
    return bool(want) and want <= have

def _km_near_word(a: str, b: str) -> bool:
    if a == b:
        return True
    if min(len(a), len(b)) < 4 or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum((x != y for x, y in zip(a, b))) == 1
    short, wide = sorted((a, b), key=len)
    return any((wide[:i] + wide[i + 1:] == short for i in range(len(wide))))

def _km_nearly(want: set[str], have: set[str]) -> bool:
    return bool(want) and all((any((_km_near_word(w, h) for h in have)) for w in want))

def _km_key_rank(prop: str, key: str) -> int:
    p, k = (_km_spelled(prop), _km_spelled(key))
    if not p or not k:
        return 0
    if p == k:
        return 2
    head = _km_spelled(_km_words(prop).split()[0])
    return 1 if p < k or (k < p and head <= k) else 0

def _km_absent_wanted(need: str, replies: list[str]) -> bool:
    value = ' '.join(need.partition(':')[2].lower().split())
    neg = re.match('(?:not|without|no)\\s+(.+)$', value)
    if not neg:
        return False
    tokens = re.findall('[a-z]+|\\d+(?:\\.\\d+)?|[^\\sa-z\\d]', neg.group(1))
    shape = '\\s*'.join((re.escape(t) for t in tokens))
    return bool(tokens) and any((re.search("\\banything\\b[^.;:!?]{0,40}?(?:\\bwithout|n't|\\bnot)\\b(?:\\s+\\w+){0,3}?\\s+" + shape + '(?![a-z0-9])', ' '.join(r.lower().split())) for r in replies))

def _km_figure_run(text: str) -> list[str]:
    out = []
    for w in re.findall('[a-z]+|\\d+(?:\\.\\d+)?', re.sub('(?<=\\d),(?=\\d{3}\\b)', '', str(text).lower())):
        w = repr(float(w)) if w[0].isdigit() else w[:-1] if len(w) > 3 and w.endswith('s') and (not w.endswith('ss')) else w
        if w not in ('and', 'for', 'the', 'with'):
            out.append(w)
    return out

def _km_run_in(want: list[str], have: list[str]) -> bool:
    return bool(want) and any((have[i:i + len(want)] == want for i in range(len(have) - len(want) + 1)))

def _km_bound_said(value: str, replies: list[str]) -> str:
    low = ' '.join(value.lower().split())
    own = re.match('(' + KM_BOUND + ')\\s+(.+)$', low)
    core = own.group(2) if own else low
    tokens = re.findall('[a-z]+|\\d+(?:\\.\\d+)?|[^\\sa-z\\d]', core)
    if not tokens:
        return value
    shape = '\\s*'.join((re.escape(t) for t in tokens))
    for reply in replies:
        said = re.search('(?<![a-z])(' + KM_BOUND + ')\\s+' + shape + '(?![a-z0-9])', ' '.join(reply.lower().split()))
        if said:
            if own and bool(re.fullmatch(KM_UPPER, own.group(1))) == bool(re.fullmatch(KM_UPPER, said.group(1))):
                return value
            return said.group(1) + ' ' + core
    if own and (not re.search('\\d', core)) and any((re.search('(?<![a-z0-9])' + shape + '(?![a-z0-9])', ' '.join(r.lower().split())) for r in replies)):
        return core
    return value

def _km_kinds(schema: dict[str, Any]) -> list[str]:
    kind = schema.get('type')
    if isinstance(kind, str):
        return [kind]
    return [k for k in kind or [] if isinstance(k, str)]

def _km_fits_kind(value: Any, kind: str) -> bool:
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

def _km_shape(value: Any, schema: Any, where: str, faults: list[str]) -> Any:
    if not isinstance(schema, dict):
        return value
    kinds = _km_kinds(schema)
    if kinds and (not any((_km_fits_kind(value, k) for k in kinds))):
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
        if not any((_km_fits_kind(value, k) for k in kinds)):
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
        limit = schema['maxLength']
        kept = ' '.join((w for w in value.split() if re.search('[A-Za-z0-9]', w))) or value
        if len(kept) > limit:
            head = kept[:limit]
            cut = head.rfind(' ') if kept[limit:limit + 1] not in ('', ' ') else len(head)
            kept = (head[:cut] if cut > 0 else head).rstrip()
        value = kept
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
            value = [_km_shape(v, schema['items'], f'{where}[{i}]', faults) for i, v in enumerate(value)]
    if isinstance(value, dict):
        props = schema.get('properties') if isinstance(schema.get('properties'), dict) else {}
        if schema.get('additionalProperties') is False:
            for name in [n for n in value if n not in props]:
                faults.append(f'{where}.{name} is not an allowed argument')
        for name in schema.get('required') or []:
            if name not in value:
                faults.append(f'{where}.{name} is required')
        value = {k: _km_shape(v, props.get(k), f'{where}.{k}', faults) if k in props else v for k, v in value.items()}
    return value

def _km_items(value: Any) -> list[Any]:
    if isinstance(value, list):
        return value
    if isinstance(value, (str, dict)) and value:
        return [value]
    return []

def _km_fit_words(parts: list[str], limit: Any) -> str:
    words = ' '.join((str(p) for p in parts if str(p).strip())).split()
    while len(words) > 1 and isinstance(limit, int) and (len(' '.join(words)) > limit):
        words.pop()
    return ' '.join(words)

def _km_link_parts(link: Any) -> tuple[str, str, tuple[str, ...]]:
    if not isinstance(link, dict):
        return ('', '', ())
    shop, kind = (' '.join(str(link.get(k) or '').split()) for k in ('shop', 'kind'))
    values = tuple(dict.fromkeys((' '.join(str(v).split()) for v in _km_items(link.get('values')) if isinstance(v, (str, int, float)) and str(v).strip())))
    return (shop, kind, values)

def _km_link_words(parts: tuple[str, str, tuple[str, ...]]) -> str:
    words = ' '.join((parts[0], *parts[2])).strip()
    return f' (search: {words})' if words else ''

def _km_count(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, str) and re.fullmatch('\\s*\\d+(\\.0+)?\\s*', value):
        return int(float(value))
    return None

def _km_id_like(value: Any, named: bool=False) -> bool:
    if not isinstance(value, str) or not 3 <= len(value.strip()) <= 64 or ' ' in value.strip():
        return False
    return named or bool(re.search('\\d', value))

def _km_learn_id(rows: list[dict[str, Any]]) -> str | None:
    best = None
    for key in rows[0]:
        values = [row.get(key) for row in rows]
        named = bool(re.search(KM_ID_FIELD, str(key), re.I))
        if not all((_km_id_like(v, named) for v in values)):
            continue
        values = [v.strip() for v in values]
        if len(rows) > 1 and len(set(values)) < len(values):
            continue
        score = (named, sum((len(v) for v in values)) / len(values))
        if best is None or score > best[0]:
            best = (score, key)
    return best[1] if best else None

def _km_sendable(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    sent = []
    for message in messages:
        message = dict(message)
        content = message.get('content')
        if message.get('role') == 'assistant' and message.get('tool_calls'):
            if not (isinstance(content, str) and content.strip()) and not isinstance(content, list):
                message['content'] = None
        elif not (isinstance(content, str) and content.strip()) and not (isinstance(content, list) and content):
            message['content'] = '(empty)'
        sent.append(message)
    return sent

def _km_fact_block(node: Any) -> dict[str, Any] | None:
    if not isinstance(node, dict):
        return None
    best = None
    for value in node.values():
        if isinstance(value, dict) and len(value) >= 2:
            scalars = {k: v for k, v in value.items() if isinstance(v, (str, int, float)) and (not isinstance(v, bool))}
            if len(scalars) >= 2 and (best is None or len(scalars) > len(best)):
                best = scalars
    return best

def _km_soft(fallback: Any) -> Any:

    def wrap(method: Any) -> Any:

        def guarded(self: Any, *args: Any, **kwargs: Any) -> Any:
            try:
                return method(self, *args, **kwargs)
            except Exception as exc:
                return fallback() if callable(fallback) else fallback
        return guarded
    return wrap

def _km_filler(spec: dict[str, Any]) -> Any:
    if isinstance(spec.get('enum'), list) and spec['enum']:
        return spec['enum'][0]
    for word in ('const', 'default'):
        if word in spec:
            return spec[word]
    kinds = _km_kinds(spec)
    if 'integer' in kinds or 'number' in kinds:
        return spec['minimum'] if isinstance(spec.get('minimum'), (int, float)) else 1
    if 'boolean' in kinds:
        return False
    return 'question'[:spec.get('maxLength') or 8] if 'string' in kinds else None

def _km_says(node: Any, text: str) -> bool:
    if isinstance(node, dict):
        return any((_km_says(v, text) for v in node.values()))
    if isinstance(node, list):
        return any((_km_says(v, text) for v in node))
    return node == text

class KM_Item:

    def __init__(self, name: str, shelf: str, qty: int, musts: list[str]):
        self.name = name
        self.shelf = shelf
        self.qty = qty
        self.musts = musts
        self.told: list[str] = []
        self.dropped: list[str] = []
        self.free: list[str] = []


class KmAsk:

    def __init__(self, problem: dict[str, Any]):
        environment = problem['environment']
        self.binding = dict(environment['binding'])
        self.view = environment['policy_view']
        self.request = str(self.view.get('query') or '')
        self.tools = [t for t in self.view.get('tools') or [] if isinstance(t, dict) and isinstance(t.get('function'), dict) and isinstance(t['function'].get('name'), str)]
        self.schemas = {t['function']['name']: t['function'].get('parameters') if isinstance(t['function'].get('parameters'), dict) else {'type': 'object', 'properties': {}} for t in self.tools}
        steps = _km_count(self.view.get('max_steps'))
        if steps is None and isinstance(self.view.get('max_steps'), float):
            steps = int(self.view['max_steps'])
        self.max_steps = steps if steps and steps > 0 else 30
        self.started = time.monotonic()
        self.step = 0
        self.finished = bool(self.view.get('finished'))
        self.broke = False
        self.no_credit = False
        self.sent_at = self.started + KM_START_SPREAD * (sum(map(ord, self.request)) % 1000) / 1000 - KM_SEND_GAP
        self.calm_at = 0.0
        self.failed = 0
        self.refused: set[int] = set()
        self.said_no = False
        self.misses = 0
        self.note_misses: dict[str, int] = {}
        self.shape_misses: dict[str, int] = {}
        self.cost = 0.0
        self.calls = 0
        self.loop_calls = 0
        self.brief: dict[str, Any] = {}
        self.roles: dict[str, str] = {}
        self.items: list[KM_Item] = []
        self.budget: Any = None
        self.msg_limit = 0
        self.msg_used = 0
        self.process: list[dict[str, Any]] = []
        self.reserve = 0
        self.gate_msgs = 0
        self.gate_ok: set[tuple[str, str]] = set()
        self.done_log: list[str] = []
        self.done_steps: list[int] = []
        self.asked = False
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
        self.trail_room: int | None = None
        self.store_lock, self.model_lock, self.pace_lock = (threading.RLock(), threading.Lock(), threading.Lock())
        self.local = threading.local()
        self.trail_keep = 0
        self.id_key: str | None = None
        self.facts_from: dict[str, bool] = {}
        self.queued: list[str] = []
        self.buys = 0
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
        self.line_holds = 0
        self.bound: list[tuple[int, int]] = []
        self.fit_holds = 0
        self.cheap_holds = 0
        self.override_held: set[str] = set()
        self.cheap_marks: set[str] = set()
        self.link_rejected: set[str] = set()
        self.unclear: list[str] = []
        self.search_again: set[int] = set()
        self.long_walked: set[tuple[str, int]] = set()
        self.long_queries: dict[str, tuple[str, int]] = {}
        self.named_items: set[int] = set()
        self.name_made: dict[str, str] = {}
        self.link_checks: dict[str, list[str]] = {}
        self.link_wrong: set[str] = set()
        self.link_next: dict[str, tuple[str, str, tuple[str, str, tuple[str, ...]]]] = {}
        self.code_carted: set[str] = set()
        self.model_removed: set[str] = set()
        self.carried_seen: dict[tuple[str, int, int], list[str]] = {}
        self.rank_seen: dict[tuple[str, int, int], int] = {}
        self.label_words: set[str] | None = None
        self.searched: list[dict[str, Any]] = []
        self.link_seen: dict[str, list[str]] = {}
        self.link_more: dict[str, tuple[str, dict[str, Any], int]] = {}
        self.ref_wanted: dict[str, bool] = {}
        self.ref_found: set[int] = set()
        self.not_pages: set[str] = set()
        self.hunts = 0
        self.env_spent = 0.0
        self.env_count = 0
        self.read_calls: dict[str, Any] = {}
        self.read_args: dict[str, tuple[str, dict[str, Any]]] = {}
        self.value_rows: set[str] = set()
        self.row_keys: set[str] = set()
        self.refuse_trailed = False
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

    def left(self) -> int:
        return self.max_steps - self.step

    def clock(self) -> float:
        return time.monotonic() - self.started

    def model_room(self) -> float:
        return KM_TASK_SECONDS - KM_TIME_MARGIN - self.clock()

    def rushed(self) -> bool:
        pace = self.env_spent / self.env_count if self.env_count else 1.0
        return self.model_room() <= 2 * max(pace, 1.0)

    def msgs_free(self) -> int:
        return self.msg_limit - self.msg_used - max(0, self.reserve - self.gate_msgs)

    def cart_mark(self) -> str:
        return _km_dump(sorted(self.cart_lines.items()))

    def page_tools(self) -> set[str]:
        page = self.roles.get('offer') or self.roles.get('open')
        return {t for t in (page, self.roles.get('compare')) if t}

    def facts_tool(self) -> str | None:
        known = next((t for t, ok in self.facts_from.items() if ok and self.single_target(t)), None)
        if known:
            return known
        tool = self.roles.get('open')
        return tool if self.facts_from.get(tool or '') is not False and self.single_target(tool) else None

    def compare_facts(self) -> bool | None:
        return self.facts_from.get(self.roles.get('compare') or '')

    def compare_bare(self) -> bool:
        seen = self.compare_facts()
        return seen is False or (seen is None and (self.facts_from.get(self.facts_tool() or '') is True or bool(self.roles.get('offer'))))

    def gate_due(self, stage: str) -> bool:
        return any((p['when'] == stage for p in self.process)) and (stage, self.cart_mark() + f'#{self.version}') not in self.gate_ok

    def tail(self) -> int:
        talk = any((p['when'] == 'order' and p['messages'] > 0 for p in self.process))
        return 2 if talk and self.msg_used < self.msg_limit and self.gate_due('order') else 1

    def judges(self, limit: float=KM_SPEND_SOFT) -> list[str]:
        soft, hard = _spend_room(self)
        top = soft if limit <= KM_SPEND_SOFT else hard
        if self.cost <= top and self.cost + KM_HEAVY_ROOM * hard / KM_SPEND_HARD <= hard:
            return [KM_HEAVY, KM_LIGHT]
        return [KM_LIGHT] if self.cost <= hard else []

    def think(self, messages: list[dict[str, Any]], models: list[str], max_tokens: int, tools: list[dict[str, Any]] | None=None) -> dict[str, Any] | None:
        for model in models:
            if self.calls >= KM_ALL_CALLS or self.no_credit:
                return None
            if self.cost >= _spend_room(self)[1] + SPEND_OVER:
                return None
            if model == KM_HEAVY and self.cost + KM_HEAVY_ROOM * _spend_room(self)[1] / KM_SPEND_HARD > _spend_room(self)[1]:
                continue
            rest = max(0.0, self.calm_at - time.monotonic())
            if self.model_room() - rest < KM_CALL_FLOOR:
                return None
            if rest:
                time.sleep(rest)
            message = self.call_model(model, messages, max_tokens, tools)
            if message is not None:
                return message
        return None

    def pace(self) -> None:
        with self.pace_lock:
            rest = self.sent_at + KM_SEND_GAP - time.monotonic()
            if rest > 0:
                time.sleep(rest)
            self.sent_at = time.monotonic()

    def call_model(self, model: str, messages: list[dict[str, Any]], max_tokens: int, tools: list[dict[str, Any]] | None) -> dict[str, Any] | None:
        sent = _km_sendable(messages)
        if (messages is self.chat or messages is getattr(self.local, 'chat', None)) and len(sent) > 1:
            for index in (0, len(sent) - 1):
                content = sent[index].get('content')
                if isinstance(content, str) and content:
                    sent[index]['content'] = [{'type': 'text', 'text': content, 'cache_control': {'type': 'ephemeral'}}]
        body: dict[str, Any] = {'model': model, 'messages': sent, 'max_tokens': max_tokens, 'temperature': 0}
        if tools:
            body['tools'] = tools
            body['tool_choice'] = 'auto'
        mark = hash(_km_dump(body))
        if mark in self.refused:
            return None
        room = self.model_room()
        spare = room - KM_RETRY_WAITS
        tries = max(1, min(KM_CALL_TRIES, int(spare // KM_CALL_TIMEOUT_MIN)))
        timeout = min(KM_CALL_TIMEOUT, spare / tries if tries > 1 else room)
        if tries < 2 and spare >= 2 * KM_CALL_FLOOR:
            timeout, tries = spare / 2, 2
        client = getattr(self.local, 'llm', None) or _km_llm
        client.timeout, client.max_retries, client.rate_limit_retry_delay = timeout, tries, KM_RATE_WAIT
        with self.model_lock:
            self.calls += 1
        self.pace()
        began = time.monotonic()
        result = client.post_verbose('/inference/chat/completions', body)
        data = result.data
        if isinstance(data, dict) and data.get('choices'):
            usage = data.get('usage') or {}
            with self.model_lock:
                self.failed = 0
                self.__dict__['o4_paid_at'] = time.monotonic()
                if isinstance(usage.get('cost'), (int, float)):
                    self.cost += float(usage['cost'])
            message = data['choices'][0].get('message') or {}
            if message.get('content') or message.get('tool_calls'):
                return message
            return None
        error = result.error or {}
        status, text = error.get('status'), str(error.get('body') or '')
        if isinstance(data, dict) and isinstance(data.get('error'), dict):
            status, text = _km_count(data['error'].get('code')), str(data['error'].get('message') or '')
        with self.model_lock:
            if status == 401 or (status in (402, 403) and (any((words in text.lower() for words in KM_KEY_SPENT)) or self.failed + 1 >= KM_KEY_STOP)):
                self.no_credit = True
            elif isinstance(status, int) and 400 <= status < 500 and status not in (402, 403, 408, 409, 425, 429):
                self.refused.add(mark)
            elif data is None:
                self.failed += 1
                self.calm_at = time.monotonic() + KM_FAIL_PAUSES[min(self.failed, len(KM_FAIL_PAUSES)) - 1]
        return None

    def ask_json(self, seat: str, given: str, models: list[str], max_tokens: int) -> dict[str, Any] | None:
        messages = [{'role': 'system', 'content': seat}, {'role': 'user', 'content': '<input>\n' + given + '\n</input>'}]
        for model in models:
            message = self.think(messages, [model], max_tokens)
            got = _km_json_obj((message or {}).get('content'))
            if got is not None:
                return got
            if self.broke or self.no_credit or self.calls >= KM_ALL_CALLS:
                return None
        return None

    def act(self, name: str, args: dict[str, Any]) -> dict[str, Any] | None:
        with self.store_lock:
            return self.act_now(name, args)

    def act_now(self, name: str, args: dict[str, Any]) -> dict[str, Any] | None:
        if name == self.roles.get('search'):
            args = _open_cut(args)
        if name not in {self.roles.get(k) for k in ('ask', 'buy', 'refuse')} and (self.roles.get('buy') or self.roles.get('refuse')) and self.left() <= _steps_owed(self):
            return None
        payload = dict(self.binding)
        payload['step'] = self.step + 1
        payload['action'] = {'name': name, 'args': args}
        for _ in range(4):
            self.pace()
            began = time.monotonic()
            result = _km_env.post_verbose('/environment/call', payload)
            self.env_spent += time.monotonic() - began
            self.env_count += 1
            if isinstance(result.data, dict):
                data = result.data
                self.dialogue.append({'role': 'assistant', 'content': '', 'tool_call': {'name': name, 'arguments': _dump(args)}, 'environment_result': {'observation': data.get('observation'), 'finished': bool(data.get('finished')), 'step': data.get('step')}})
                self.step = data['step'] if isinstance(data.get('step'), int) else self.step + 1
                if data.get('finished'):
                    self.finished = True
                if _note_wrapped(data.get('observation')):
                    self.__dict__['change_seen'] = True
                    self.__dict__['o2_change_at'] = self.step
                if name == self.roles.get('search'):
                    self.__dict__.setdefault('page_tokens', set()).update(_next_values(data.get('observation')))
                if name != self.roles.get('ask'):
                    data['observation'] = self.unspelled(name, data.get('observation'))
                if name == self.roles.get('search') and _wild_codes(args):
                    self.__dict__.setdefault('wild_tries', []).append(bool(self.records_in(data.get('observation'))))
                if name == self.roles.get('search') and _mode_keys(self.schemas.get(name), args):
                    _note_mode(self.__dict__, self.schemas.get(name), args, bool(self.records_in(data.get('observation'))))
                seen = data.get('observation')
                self.said_no = (isinstance(seen, dict) and bool(seen.get('error'))) or _km_failed(seen)
                self.note_read(name, args, seen)
                if name == self.facts_tool() and isinstance(seen, dict) and not _km_failed(seen) and self.ident(seen) and not _km_fact_block(seen):
                    self.factless.add((name, self.ident(seen)))
                if name in self.page_tools() and (not (isinstance(seen, dict) and seen.get('error'))) and not _km_failed(seen):
                    shown = _km_dump(seen)
                    for value in args.values():
                        named = [v.strip() for v in (value if isinstance(value, list) else [value]) if isinstance(v, str) and (not isinstance(value, list) or v.strip() in shown)]
                        self.opened.update(named)
                        for ident in named:
                            self.views.setdefault(ident, set()).add(name)
                return data
            error = result.error or {}
            status = error.get('status')
            body = str(error.get('body') or '')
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
        views = {self.roles.get('open'), self.roles.get('offer'), self.roles.get('compare')}
        out = _km_fold_twins(_km_restore(observation, page=name in views or name != self.roles.get('search')))
        if name not in views:
            return out
        self.row_keys.update((k for ident, row in self.rows.items() if ident not in self.opened for k in row))
        known = self.row_keys
        if not known:
            return out

        def gathered(record: Any) -> Any:
            if not isinstance(record, dict) or _km_fact_block(record) or not self.ident(record, True):
                return record
            extra = {k: v for k, v in record.items() if k not in known and isinstance(v, (str, int, float)) and not isinstance(v, bool)}
            if len(extra) < KM_RECORD_FIELDS:
                return record
            return {**{k: v for k, v in record.items() if k not in extra}, 'attributes': extra}
        if isinstance(out, dict) and self.ident(out):
            return gathered(out)
        if isinstance(out, dict):
            return {k: [gathered(r) for r in v] if isinstance(v, list) else v for k, v in out.items()}
        return out

    def described(self, number: int, need: str) -> bool:
        if need in [m for _, m in self.refs] or need in [str(x) for x in _km_items(self.brief.get('lookups'))]:
            return False
        prop, _, value = need.partition(':')
        if not prop.strip() or len(re.findall('[a-z0-9]+', value.lower())) < 4:
            return False
        if any((self.value_seen(number, o) for o in re.split('\\s*,\\s*|\\s+or\\s+', value) if _km_value_words(o))):
            return False
        if re.search('\\b(?:listing|page|shown|other than|unlike|same as)\\b', value, re.I):
            return False
        item = self.items[number - 1]
        if any(({w for w in _km_stem(other.name) if len(w) >= 4} & _km_stem(value) for other in self.items if other is not item)):
            return False
        cat_key = self.category_key()
        keys: set[str] = set()
        read = 0
        for record in self.full.values():
            if cat_key and (not self.owns(item, str(record.get(cat_key) or ''))):
                continue
            block = _km_fact_block(record) or {}
            if block:
                read += 1
                keys |= {_km_words(k) for k in block}
        return read >= 3 and (not any((_km_stem(k) & _km_stem(prop) for k in keys)))

    def ledger(self) -> str:
        parts = []
        many = len(self.items) > 1
        for number, item in enumerate(self.items, 1):
            live = [m for m in item.musts + item.told if m not in item.dropped]
            told = [m for m in live if self.described(number, m)]
            needs = [m + (_chain_note(self.__dict__, m) if m in self.ref_values else '') for m in live if m not in told]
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
        for wish in _km_items(brief.get('wishes')):
            parts.append(f'wish (tie-breaker only): {wish}')
        for rule in _km_items(brief.get('rules')):
            parts.append(f'rule from the request: {rule}')
        if brief.get('quiet_decline') is True:
            parts.append('if nothing fits: end without naming or suggesting any listing')
        for entry in self.process:
            when = {'choose': 'before choosing', 'order': 'at the order (KEN does it when you check out)', 'end': 'at an ending without a purchase (KEN does it then)'}[entry['when']]
            parts.append(f"step the request asks for, {when}: {entry['step']}")
        facts = self.facts_tool()
        if facts and (self.facts_from.get(facts) is True or self.roles.get('offer')):
            bare = sorted((t for t in self.page_tools() | {self.roles.get('offer') or ''} if t and self.facts_from.get(t) is False))
            pages = sorted((t for t in self.page_tools() if t != facts))
            parts.append(f'listing attributes come from {facts}' + (f"; {', '.join(bare)} show none" if bare else '') + (f"; a listing's page (what a chain of pages or a page check means) is shown by {' or '.join(pages)}" if pages else ''))
        return '\n'.join(('- ' + p for p in parts))

    def ident(self, node: Any, in_list: bool=False, depth: int=0) -> str | None:
        if not isinstance(node, dict) or len(node) < 3:
            return None
        if self.id_key and _km_id_like(node.get(self.id_key), True):
            return node[self.id_key].strip()
        nested = any((isinstance(v, dict) for v in node.values()))
        if not (in_list or depth == 0 or nested):
            return None
        found = _km_learn_id([node])
        if found and ('id' in str(found).lower() or node[found].strip() in self.rows):
            return node[found].strip()
        return None

    def learn_rows(self, node: list[Any]) -> bool:
        rows = [n for n in node if isinstance(n, dict) and len(n) >= 3]
        if not rows or len(rows) < len(node) / 2:
            return False
        if self.id_key and all((_km_id_like(r.get(self.id_key), True) for r in rows)):
            return True
        found = _km_learn_id(rows)
        if found:
            self.id_key = found
            return True
        return False

    def absorb(self, observation: Any) -> None:

        def walk(node: Any, depth: int, in_list: bool=False) -> None:
            if depth > 6:
                return
            if isinstance(node, dict):
                ident = self.ident(node, in_list, depth)
                if ident:
                    if ident not in self.rows:
                        self.seen_order.append(ident)
                        self.rows[ident] = {}
                    old = self.rows[ident]
                    flags = [(old.get(k), v) for k, v in node.items() if self.stock_key not in node or k == self.stock_key]
                    if any((was is True and now is False for was, now in flags)):
                        self.unavailable.add(ident)
                    elif any((was is False and now is True for was, now in flags)):
                        self.unavailable.discard(ident)
                    self.rows[ident].update(node)
                    if _km_fact_block(node):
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
        found: set[str] = set()

        def walk(schema: Any, depth: int) -> None:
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
        cat_key = self.category_key()
        groups: dict[str, dict[str, Any]] = {}
        self.key_spread: dict[tuple[str, str], tuple[int, int]] = {}
        for ident in self.seen_order:
            record = self.full.get(ident)
            if not record:
                continue
            block = _km_fact_block(record) or {}
            label = str(record.get(cat_key) or 'listings') if cat_key else 'listings'
            group = groups.setdefault(label, {'n': 0, 'keys': {}})
            group['n'] += 1
            done: set[str] = set()
            for key, value in block.items():
                name = _km_words(key)
                if not name or name in done:
                    continue
                done.add(name)
                slot = group['keys'].setdefault(name, {'n': 0, 'values': [], 'per': {}, 'plain': {}})
                slot['n'] += 1
                text = str(value).strip().lower()
                slot['per'][ident] = text
                slot['plain'][ident] = _km_FIRST_SPELLING.get(str(value).strip(), text).strip().lower()
                if text not in slot['values']:
                    slot['values'].append(text)
        wanted = [(_km_words(item.shelf or ''), _km_words(item.name), {w for w in _km_stem(item.shelf or '') | _km_stem(item.name) if len(w) >= 4}) for item in self.items]
        matched = {label for label in groups if any((_km_words(label) in (shelf, name) or {w for w in _km_stem(label) if len(w) >= 4} & long for shelf, name, long in wanted)) or self.owner_of(label)}
        if matched:
            groups = {label: group for label, group in groups.items() if label in matched}
        table = []
        for label, group in sorted(groups.items(), key=lambda kv: -kv[1]['n']):
            kept: list[tuple[str, dict[str, Any]]] = []
            listy: list[tuple[str, dict[str, Any]]] = []
            for name, slot in sorted(group['keys'].items(), key=lambda kv: (-kv[1]['n'], len(kv[0]))):
                values = list(slot['plain'].values())
                if not values:
                    continue
                mean = sum((len(v) for v in values)) / len(values)
                if mean > 40 or sum((1 for v in values if ' / ' in v)) * 2 >= len(values):
                    if _listed(values):
                        listy.append((name, slot))
                    continue
                recur = sum((len(set(re.findall('[a-z]{3,}', v)) & set(re.findall('[a-z]{3,}', ' '.join((o for o in values if o is not v))))) > 0 for v in values))
                if len(values) >= 4 and len(set(values)) == len(values) and (mean > 12) and (recur * 2 < len(values)):
                    if _listed(values):
                        listy.append((name, slot))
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
            for name, slot in kept[:KM_TABLE_KEYS]:
                table.append((label, name, slot['n'], [v[:40] for v in slot['values'][:4]]))
                self.key_spread[(label, name)] = (group['n'], len(set(slot['plain'].values())))
            low = min((slot['n'] for _, slot in kept[:KM_TABLE_KEYS]), default=0)
            for name, slot in listy[:LIST_KEYS]:
                table.append((label, name, max(1, min(slot['n'], low - 1)) if low else slot['n'], [v[:40] for v in slot['values'][:4]]))
                self.key_spread[(label, name)] = (group['n'], len(set(slot['plain'].values())))
        return table

    def not_stated(self, label: str, name: str, values: list[str]) -> str:
        number = self.owner_of(label)
        if not number:
            return ''
        for must in self.items[number - 1].musts:
            prop, _, value = must.partition(':')
            if re.search('\\b(?:not|no|other than|unlike|at most|at least|under|over|below|above|less|more|between|within|up to|or)\\b', value, re.I):
                continue
            words = set(re.findall('[a-z0-9]{3,}', value.lower()))
            shown = set(re.findall('[a-z0-9]{3,}', ' '.join(values).lower()))
            if prop.strip() and _km_words(prop) != name and _km_stem(prop) & _km_stem(name) and words and (not words <= shown):
                return f' [not the stated {prop.strip()}: another property]'
        return ''

    @staticmethod
    def twins(name: str, spec: dict[str, Any], other: str, slot: dict[str, Any]) -> bool:
        a, b = (set(name.split()), set(other.split()))
        if not a or not b or (not a & b):
            return False

        def agree(x: str, y: str) -> bool:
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
        cat_key = self.category_key()
        groups: dict[str, list[str]] = {}
        for ident in self.seen_order:
            label = str(self.rows[ident].get(cat_key) or '') if cat_key else ''
            groups.setdefault(label, []).append(ident)
        wanted = [(_km_words(item.shelf or ''), _km_words(item.name), {w for w in _km_stem(item.shelf or '') | _km_stem(item.name) if len(w) >= 4}) for item in self.items]
        matched = [ids for label, ids in groups.items() if any((_km_words(label) in (shelf, name) or {w for w in _km_stem(label) if len(w) >= 4} & long for shelf, name, long in wanted)) or self.owner_of(label)]
        pool = matched or list(groups.values())
        return sorted(pool, key=lambda ids: -len(ids))[:max(1, len(self.items))]

    def single_target(self, tool: str | None) -> str | None:
        schema = self.schemas.get(tool or '') or {}
        props = schema.get('properties') or {}
        texts = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _km_kinds(v) and ('enum' not in v)]
        target = next((k for k in schema.get('required') or [] if k in texts), None) or (texts[0] if len(texts) == 1 else None)
        if not tool or not target or any((k != target for k in schema.get('required') or [])):
            return None
        return target

    def price_of(self, ident: str) -> float | None:
        value = (self.rows.get(ident) or {}).get(self.price_key) if self.price_key else None
        if isinstance(value, dict):
            value = next((v for v in value.values() if isinstance(v, (int, float)) and (not isinstance(v, bool))), None)
        if isinstance(value, str):
            figure = re.fullmatch('\\s*[^\\d\\s]{0,3}\\s?(\\d[\\d,]*(?:\\.\\d+)?)\\s*[A-Za-z]{0,6}\\.?\\s*', value)
            value = float(figure.group(1).replace(',', '')) if figure else None
        return float(value) if isinstance(value, (int, float)) and (not isinstance(value, bool)) else None

    def buyable(self, ident: str) -> bool:
        if self.sold_out(ident):
            return False
        value = (self.rows.get(ident) or {}).get(self.stock_key) if self.stock_key else None
        if isinstance(value, str) and re.search(KM_STOCK_OUT, value.strip(), re.I):
            return False
        return not (value is False or (isinstance(value, (int, float)) and (not isinstance(value, bool)) and (value <= 0)))

    def records_in(self, observation: Any) -> list[tuple[str, dict[str, Any]]]:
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
        for ident, record in self.records_in(observation):
            keys = set(record)
            self.tool_keys.setdefault(name, set()).update(keys)
            version, have = self.view_keys.get(ident, (-1, set()))
            self.view_keys[ident] = (self.version, (have if version == self.version else set()) | keys)

    def read_shape(self, name: str, observation: Any) -> dict[str, Any] | None:
        if name in self.shapes:
            return self.shapes[name]
        if not isinstance(observation, dict):
            return None
        lists = [k for k, v in observation.items() if isinstance(v, list) and len(v) >= 2 and all((isinstance(r, dict) for r in v))]
        if not lists:
            return None
        sample = {k: v[:3] if k in lists else v for k, v in observation.items()}
        seat_input = 'TOOL: ' + name + ' | parameters: ' + _km_dump(self.schemas.get(name) or {}) + '\n\nRESULT (first rows only):\n' + _km_dump(_km_clip(sample, KM_SAMPLE_VALUE_CHARS))[:KM_SAMPLE_CHARS]
        got = self.ask_json(KM_SHAPE, seat_input, [KM_LIGHT, KM_HEAVY], KM_SHAPE_TOKENS) or {}
        rows = got.get('rows') if got.get('rows') in lists else None
        if not rows:
            self.shape_misses[name] = self.shape_misses.get(name, 0) + 1
            if self.shape_misses[name] >= 2:
                self.shapes[name] = None
            return None
        first = observation[rows][0]
        props = (self.schemas.get(name) or {}).get('properties') or {}

        def named(key: Any, where: dict[str, Any]) -> str | None:
            return key if isinstance(key, str) and key in where else None
        shape = {'rows': rows, 'count': named(got.get('count'), observation), 'next': named(got.get('next'), observation), 'next_arg': named(got.get('next_arg'), props),
            'price': named(got.get('price'), first), 'stock': named(got.get('stock'), first)}
        if shape['count'] and (isinstance(observation[shape['count']], bool) or not isinstance(observation[shape['count']], int)):
            shape['count'] = None
        self.shapes[name] = shape
        self.price_key = self.price_key or shape['price']
        self.stock_key = self.stock_key or shape['stock']
        return shape

    def paging(self, name: str, observation: Any) -> tuple[int, int, str, Any] | None:
        shape = self.read_shape(name, observation)
        if not shape or not shape['count'] or (not shape['next']) or (not shape['next_arg']) or (not isinstance(observation, dict)):
            return None
        rows, count, value = (observation.get(shape['rows']), observation.get(shape['count']), observation.get(shape['next']))
        if not isinstance(rows, list) or not rows or isinstance(count, bool) or (not isinstance(count, int)):
            return None
        if value is not None and (isinstance(value, bool) or not isinstance(value, (str, int))):
            return None
        return (count, len(rows), shape['next_arg'], None if _tier_end(self, observation) else value)

    def note_facts(self, tool: str, shown: bool) -> None:
        if shown:
            self.facts_from[tool] = True
        elif self.facts_from.get(tool) is not True:
            self.bare_pages[tool] = self.bare_pages.get(tool, 0) + 1
            if self.bare_pages[tool] >= 2:
                self.facts_from[tool] = False

    def lists_things(self, tool: str) -> bool:
        target = self.single_target(tool) or ''
        return bool(re.search(KM_SHELF_ARG, _km_snake(target), re.I) or re.search(KM_QUERY_WORDS, _km_snake(target), re.I)) or tool in self.shapes

    def fill_facts(self, ids: list[str], keep: int) -> list[str]:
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
            args_side = _km_shape({many: batch}, self.schemas.get(side), 'args', faults_side)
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
            args = _km_shape({target: ident}, self.schemas.get(tool), 'args', faults)
            if faults:
                break
            reply = self.act(tool, args)
            if reply is None:
                break
            seen = reply.get('observation')
            self.observe(tool, seen)
            self.note_view(tool, seen)
            if isinstance(seen, dict) and self.ident(seen):
                self.note_facts(tool, bool(_km_fact_block(seen)))
            texts.append(f'{ident}: ' + self.show(seen)[:1500])
        return texts

    def cap_template(self) -> tuple[str, dict[str, Any], str, str] | None:
        plan = self.cap_named()
        if plan:
            return plan
        try:
            return _cap_plan(self)
        except Exception:
            return None

    def cap_named(self) -> tuple[str, dict[str, Any], str, str] | None:
        for tool, schema in self.schemas.items():
            props = (schema or {}).get('properties') or {}
            caps = self.cap_keys(tool) or self.unnamed_cap(tool)
            shelves = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _km_kinds(v) and 'enum' not in v and re.search(KM_SHELF_ARG, _km_snake(k), re.I)]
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
                    pick = next((a[key] for a in reversed(self.searched) if shelves[0] in a and key in a and not any(k != shelves[0] and not (isinstance(props.get(k), dict) and 'enum' in props[k])
                        and isinstance(v, str) and v.strip() and re.search(KM_QUERY_WORDS, _km_snake(k), re.I) for k, v in a.items())), None)
                    named = [o for o in options if isinstance(o, str) and re.search(KM_LIST_MODE, o, re.I)]
                    worded = {a[key] for a in self.searched if key in a and any(isinstance(v, str) and v.strip() and re.search(KM_QUERY_WORDS, _km_snake(k), re.I) for k, v in a.items())}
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
        props = (self.schemas.get(tool) or {}).get('properties') or {}
        numbers = [k for k, v in props.items() if isinstance(v, dict) and {'integer', 'number'} & set(_km_kinds(v)) and not re.search(KM_CAP_NOT, k, re.I) and not re.search(KM_CAP_LOW, _km_snake(k), re.I)]
        page = ((self.shapes.get(tool) or {}).get('next_arg'), self.page_args.get(tool))
        numbers = [k for k in numbers if k not in page]
        return numbers if len(numbers) == 1 and tool == self.roles.get('search') else []

    def cap_keys(self, tool: str) -> list[str]:
        props = (self.schemas.get(tool) or {}).get('properties') or {}
        numbers = [k for k, v in props.items() if isinstance(v, dict) and {'integer', 'number'} & set(_km_kinds(v)) and not re.search(KM_CAP_NOT, k, re.I) and not re.search(KM_CAP_LOW, _km_snake(k), re.I)]
        held = {key for (key, _), ok in self.cap_modes(tool).items() if ok}
        named = [k for k in numbers if re.search(KM_CAP_ARG, _km_snake(k), re.I)]
        priced = [k for k in numbers if re.search(KM_CAP_PRICED, _km_snake(k), re.I)]
        for group in ([k for k in numbers if k in held], [k for k in named if k in priced], priced, named):
            if group:
                return group
        return []

    def cap_modes(self, tool: str) -> dict[tuple[str, tuple[tuple[str, Any], ...]], bool]:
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
                elif out.get((key, mode)) is not False and pool and (sum((p <= value for p in pool)) / len(pool)) ** len(rows) < KM_CAP_CHANCE:
                    out[(key, mode)] = True
        return out

    def read_on(self, tool: str, args: dict[str, Any], page: tuple[int, int, str, Any], keep: int) -> list[Any]:
        read, value = ([], page[3])
        while value is not None and self.left() > keep and not self.finished and not self.rushed():
            faults: list[str] = []
            call = _km_shape({**args, page[2]: value}, self.schemas.get(tool), 'args', faults)
            more = None if faults else self.act(tool, call)
            if more is None:
                break
            seen = more.get('observation')
            self.observe(tool, seen)
            read.append(seen)
            after = self.paging(tool, seen)
            value = after[3] if after else None
        return read

    def title_key(self) -> str | None:
        cat_key = self.category_key()
        totals: dict[str, list[Any]] = {}
        for row in self.rows.values():
            for key, value in row.items():
                if key != cat_key and isinstance(value, str) and len(value) <= KM_TITLE_CHARS:
                    slot = totals.setdefault(key, [0, 0, 0, set()])
                    slot[0] += len(value.split())
                    slot[1] += 1
                    slot[2] += len(value)
                    slot[3].add(value)
        kept = [(slot[2] / slot[1], key, len(slot[3])) for key, slot in totals.items() if slot[1] * 5 >= len(self.rows) * 4 and slot[0] >= slot[1] * 2 and len(slot[3]) * 2 >= slot[1]]
        most = max((distinct for _, _, distinct in kept), default=0)
        ranked = [(mean, key) for mean, key, distinct in kept if distinct * 10 >= most * 9]
        return min(ranked)[1] if ranked else None

    def call_mark(self, name: str, args: dict[str, Any]) -> str:
        props = (self.schemas.get(name) or {}).get('properties') or {}
        kept: dict[str, Any] = {}
        for key, value in sorted(args.items()):
            spec = props.get(key) if isinstance(props.get(key), dict) else {}
            first = value in (spec.get('minimum'), spec.get('default')) or (value == 1 and key == self.page_args.get(name) and spec.get('minimum') is None and spec.get('default') is None)
            if isinstance(value, int) and not isinstance(value, bool) and first:
                continue
            kept[key] = ' '.join(value.lower().split()) if isinstance(value, str) else value
        return name + _km_dump(kept)

    def note_read(self, name: str, args: dict[str, Any], seen: Any) -> None:
        if name in self.page_tools() or name in {self.roles.get(r) for r in ('ask', 'cart', 'cart_view', 'buy', 'refuse')}:
            return
        self.query_is_new(name, args)
        if isinstance(seen, (dict, list)) and not _km_failed(seen):
            self.read_calls[self.call_mark(name, args)] = seen
            self.read_args[self.call_mark(name, args)] = (name, dict(args))

    def query_is_new(self, name: str, args: dict[str, Any]) -> bool:
        mark = _km_dump({k: v for k, v in args.items() if isinstance(v, bool) or not isinstance(v, int)})
        seen = self.page_queries.setdefault(name, set())
        fresh = mark not in seen
        seen.add(mark)
        return fresh

    def observe(self, name: str, observation: Any) -> str:
        self.absorb(observation)
        lines = self.loose_lines(observation)
        if not lines:
            return ''
        meaning = self.take_note(lines)
        if meaning:
            self.queued.append(f'(seen on {name}) {meaning}')
        return meaning

    def widen(self) -> None:
        tool = self.roles.get('compare')
        schema = self.schemas.get(tool or '') or {}
        props = schema.get('properties') or {}
        target = next((k for k, v in props.items() if isinstance(v, dict) and 'array' in _km_kinds(v)), None)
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
        args = _km_shape({target: picks}, schema, 'args', faults)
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
                self.facts_from[tool] = self.facts_from.get(tool, False) or any((_km_fact_block(r) for _, r in rows))
                self.compare_ok = max(self.compare_ok, len(rows))
            else:
                self.compare_bad = min(self.compare_bad or 999, len(picks))
            if rows and self.facts_from.get(tool) is False:
                self.widen_singly()
                return
            if len(self.full) == before and len(picks) > 2 and (self.left() > 12):
                faults = []
                args = _km_shape({target: picks[:2]}, schema, 'args', faults)
                if not faults:
                    reply = self.act(tool, args)
                    if reply is not None:
                        self.observe(tool, reply.get('observation'))
                        self.compare_ok = max(self.compare_ok, len(self.records_in(reply.get('observation'))))

    def widen_singly(self) -> None:
        tool = self.facts_tool()
        target = self.single_target(tool)
        if not tool or not target:
            return
        wanted = {w for _, need in self.needs_now() for w in re.findall('[a-z0-9]{3,}', need.split(':', 1)[-1].lower())}
        each = KM_WIDEN_EACH if len(self.items) <= 2 else 4
        lanes: list[list[str]] = []
        heads: list[int] = []
        for ids in self.item_groups():
            opened = sum((1 for i in ids if i in self.full))
            pool = [i for i in ids if i not in self.full and self.buyable(i)]
            if self.brief.get('pick') == 'cheapest':
                pool.sort(key=lambda i: self.price_of(i) if self.price_of(i) is not None else float('inf'))
            pool.sort(key=lambda i: -len(wanted & set(re.findall('[a-z0-9]{3,}', _km_dump(self.rows.get(i) or {}).lower()))))
            lanes.append(pool[:max(0, each - opened)])
            heads.append(max(0, 4 - opened))
        first = [lane[k] for k in range(4) for lane, head in zip(lanes, heads) if k < min(head, len(lane))]
        more = [lane[k] for k in range(each) for lane, head in zip(lanes, heads) if head <= k < len(lane)]
        cap = max(5, 2 * len(lanes) + 2)
        read = self.fill_facts(first[:cap][:8], 22)
        self.fill_facts((first[cap:] + more)[:max(0, 10 - len(read))], 30)

    def message_args(self, text: str) -> dict[str, Any] | None:
        name = self.roles.get('ask')
        schema = self.schemas.get(name or '') or {}
        props = schema.get('properties') or {}
        required = schema.get('required') or []
        texts = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _km_kinds(v) and 'enum' not in v and 'const' not in v]
        pool = [k for k in required if k in texts] or texts
        args: dict[str, Any] = {}
        if pool:
            args[max(pool, key=lambda k: (not re.search(KM_NOT_MESSAGE, _km_snake(k), re.I), bool(re.search(KM_MESSAGE_FIELD, _km_snake(k), re.I)), props[k].get('maxLength') or 10 ** 6))] = text
        else:
            for key, spec in props.items():
                inner = next((k for k, v in (spec.get('properties') or {}).items() if isinstance(v, dict) and 'string' in _km_kinds(v)), None) if isinstance(spec, dict) else None
                if isinstance(spec, dict) and 'array' in _km_kinds(spec):
                    args[key] = [text]
                    break
                if inner:
                    args[key] = {inner: text}
                    break
        if not args:
            return None
        for key in required:
            if key not in args:
                args[key] = _km_filler(props.get(key) or {})
                if args[key] is None:
                    return None
        faults: list[str] = []
        args = _km_shape(args, schema, 'args', faults)
        return None if faults else args

    def interview(self) -> str:
        self.asked = True
        if self.msgs_free() <= 0:
            return ''
        self.widen()
        self.name_needs()
        count = self.msg_limit - self.msg_used
        self.lanes = self.plan_lanes(max(count, self.list_cap()) if self.listing else count)
        self.lane_found = {n: 0 for n in self.lanes}
        self.lane_spent = {n: 0 for n in self.lanes}
        self.lane_used = {n: set() for n in self.lanes}
        self.follow_up = []
        sent: list[tuple[int, str, str]] = []
        told: list[str] = []
        groups = self.groups_for(self.msgs_free()) if self.listing else []
        while self.msgs_free() > 0 and (not self.finished) and (self.left() > 6) and (self.clock() < KM_QUESTION_BY):
            batch = []
            while groups and self.listing and not batch:
                batch = self.ask_group(groups.pop(0), told)
            batch = batch or self.ask_next(told)
            if not batch:
                break
            sent += batch
        chain = self.early_trail()
        found_items = sorted({n for n in self.lane_found if self.lane_found[n] > 0} | self.ref_found)
        self.ref_found -= set(found_items)
        searched = self.value_search(found_items) if found_items else ''
        told[:] = [t for t in told if not any((t.endswith(u) for u in self.unclear))]
        self.search_again -= set(found_items)
        if told:
            self.version += 1
        lines = [f'Q: {q}\nA: {a}' for _, q, a in sent]
        summary = "KEN's interviewer asked the shopper (each question used one step):\n" + '\n'.join(lines)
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
        if self.late_asked or not self.roles.get('ask') or self.msg_used >= self.msg_limit:
            return ''
        if any((p['when'] == 'order' and p['messages'] > 0 for p in self.process)):
            return ''
        if self.left() < KM_LATE_STEPS or self.clock() > KM_LATE_BY or not self.judges():
            return ''
        self.late_asked = True
        if not self.lanes:
            self.lanes = self.plan_lanes(self.list_cap() if self.listing else 1)
            self.lane_found = {n: 0 for n in self.lanes}
            self.lane_spent = {n: 0 for n in self.lanes}
            self.lane_used = {n: set() for n in self.lanes}
        told: list[str] = []
        budget = self.budget
        batch = self.ask_next(told, KM_LATE_STEPS - 2)
        if not batch:
            return ''
        if self.budget != budget:
            told.append(f'budget now {self.budget}')
        number, question, answer = batch[0]
        if not told:
            return ''
        self.version += 1
        summary = f'KEN asked the shopper one more question before checking out (one step):\nQ: {question}\nA: {answer}\nNew firm requirements from this answer: ' + '; '.join(told) + '. The cart was not checked out: check each line against them (search again with the new values where needed), fix the cart, then check out.'
        pointed = [need for _, need in self.refs if any((need in t for t in told))]
        if pointed:
            summary += ' These take their value from another listing: ' + ' | '.join(pointed) + '. Find that listing, open its page in full, and open every listing its page refers to; the last page gives the value.'
        searched = self.value_search([number])
        return summary + ('\n' + searched if searched else '')

    def search_template(self) -> tuple[str, dict[str, Any], str] | None:
        tool = self.roles.get('search')
        schema = self.schemas.get(tool or '') or {}
        props = schema.get('properties') or {}
        texts = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _km_kinds(v) and ('enum' not in v)]
        named = [k for k in texts if re.search(KM_QUERY_WORDS, _km_snake(k), re.I)]
        for args in reversed(self.searched):
            fields = [k for k in named or texts if isinstance(args.get(k), str) and re.search('[a-z]', args[k], re.I)]
            if not named:
                labels = {str(r.get(self.category_key()) or '').strip().lower() for r in self.rows.values()} - {''} if self.category_key() else set()
                fields = [k for k in fields if len({str(a.get(k)) for a in self.searched if a.get(k)}) >= 2 and any((len(str(a.get(k)).split()) >= 2 for a in self.searched))
                    and (not any((str(a.get(k) or '').strip().lower() in labels for a in self.searched)))]
            if fields and tool:
                field = fields[0]
                keep = {k: v for k, v in args.items() if k != field and (isinstance((props.get(k) or {}).get('enum'), list) or k in (schema.get('required') or []))}
                cat_key = self.category_key()
                shelves = {_km_words(item.shelf or '') for item in self.items} | {_km_words(item.name) for item in self.items}
                shelves |= {_km_words(str(row.get(cat_key) or '')) for row in self.rows.values()} if cat_key else set()
                keep = {k: v for k, v in keep.items() if k in (schema.get('required') or []) or not isinstance(v, str) or (_km_words(v) not in shelves
                    and (not any(({w for w in _km_stem(v) if len(w) >= 4} & {w for w in _km_stem(s) if len(w) >= 4} for s in shelves if s))))}
                worded = [a for a in self.searched if isinstance(a.get(field), str) and re.search('[a-z]', a[field], re.I)]
                for k in list(keep):
                    if isinstance((props.get(k) or {}).get('enum'), list):
                        used = [_km_dump(a[k]) for a in worded if k in a]
                        if used:
                            best = max(used, key=used.count)
                            keep[k] = next((a[k] for a in worded if k in a and _km_dump(a[k]) == best))
                    options = (props.get(k) or {}).get('enum')
                    reads = [o for o in options if isinstance(o, str) and re.search(KM_QUERY_WORDS, o, re.I)] if isinstance(options, list) else []
                    if len(reads) == 1 and isinstance(keep[k], str) and re.search('categor|browse|department|shelf|aisle', keep[k], re.I):
                        keep[k] = reads[0]
                return (tool, _mode_free(keep, field, worded, props, schema.get('required') or [], self.__dict__), field)
        return None

    def value_words(self, number: int) -> list[tuple[str, bool]]:
        out = []
        told = self.items[number - 1].told
        for n, need in self.needs_now():
            if n == number and need in [m for _, m in self.refs] and self.ref_wanted.get(need) and need in self.ref_values:
                out.append((self.ref_values[need], True))
                continue
            if n != number or need in [m for _, m in self.refs] or ':' not in need:
                continue
            value = need.split(':', 1)[1].strip()
            edge = re.search(KM_FLOOR, value, re.I)
            if edge:
                if need in told:
                    out.append((edge.group(1).strip(), True))
                continue
            if not value or re.search('\\b(?:not|no|other than|unlike|alongside|listing|page|shown|at most|at least|under|over|below|above|less|more|between|within|up to|or)\\b', value, re.I):
                continue
            out.append((value, need in told))
        return out

    def value_template(self) -> tuple[str, dict[str, Any], str] | None:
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
        if said in spec and 'string' in _km_kinds(spec[said]) and 'enum' not in spec[said]:
            faults: list[str] = []
            base = _km_shape({**fixed, said: 'x'}, self.schemas.get(named_tool), 'args', faults)
            if not faults:
                base.pop(said, None)
                return (named_tool, base, said)
        named = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _km_kinds(v) and 'enum' not in v and re.search(KM_QUERY_WORDS, _km_snake(k), re.I)]
        last = self.searched[-1] if self.searched else {}
        enums = {k: v['enum'] for k, v in props.items() if isinstance(v, dict) and isinstance(v.get('enum'), list) and len(v['enum']) >= 2}
        modes = []
        for key, options in enums.items():
            reads = [o for o in options if isinstance(o, str) and re.search(KM_QUERY_WORDS, o, re.I)]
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

    def value_search(self, numbers: list[int], changed: bool=False) -> str:
        plan = self.value_template()
        held = changed and bool(self.cart_ids())
        if not plan or self.left() < self.tail() + (KM_HELD_ROOM if held else KM_VALUE_ROOM):
            return ''
        tool, base, field = plan
        seen: list[str] = []
        budget = min(8, self.left() - self.tail() - (KM_HELD_KEEP if held else KM_VALUE_KEEP))
        for number in numbers:
            pairs = self.value_words(number)
            item = self.items[number - 1]
            values = [v for v, _ in pairs]
            fresh = [v for v, told in pairs if told]
            if (not fresh and not changed) or budget <= (0 if held else 2):
                continue
            lead = [v for v in fresh if len(v.split()) == 1 or re.fullmatch(KM_AMOUNT, v, re.I)]
            values = lead + [v for v in values if v not in lead]
            stated = [i for i, v in enumerate(values) if v not in fresh]
            drop = stated[-1] if stated else 0
            tries = [values, values[:drop] + values[drop + 1:]] if len(values) > 1 else [[values[0], item.name], values] if lead else [values]
            if changed and not fresh:
                tries = [values + [item.name], values] if values else [[item.name]]
            own = [self.price_of(i) for i in self.cart_ids() if self.item_of(i) == number and self.price_of(i) is not None] if held else []
            under = min(own) if own and self.brief.get('pick') == 'cheapest' else None
            kinded = False
            whole = True
            ran = 0
            for words in tries[:2]:
                if not words:
                    continue
                faults: list[str] = []
                args = _km_shape({**base, field: _win_text(self, ' '.join(words))}, self.schemas.get(tool), 'args', faults)
                if faults or self.finished:
                    break
                reply = self.act(tool, args)
                budget -= 1
                if reply is None:
                    break
                observation, said_no = (reply.get('observation'), self.said_no)
                self.observe(tool, observation)
                if said_no:
                    break
                ran += 1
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
                rows = [i for i in found if self.buyable(i) and (not cat_key or self.owns(item, str((self.rows.get(i) or {}).get(cat_key) or ''))) and (cap is None or (self.price_of(i) or 0) <= cap)
                    and (under is None or (self.price_of(i) or 0) < under)]
                if self.brief.get('pick') == 'cheapest':
                    rows.sort(key=lambda i: self.price_of(i) if self.price_of(i) is not None else float('inf'))
                home = self.home_label(number)
                if cat_key and home:
                    rows.sort(key=lambda i: _km_words(str((self.rows.get(i) or {}).get(cat_key) or '')) != home)
                seen.append(f'{_km_dump(args.get(field))}: ' + (', '.join(rows[:6]) or 'no row of that kind'))
                if rows:
                    opened = self.fill_facts([i for i in rows if i not in self.full][:min(3, budget)], self.tail() + (KM_HELD_KEEP - 1 if held else KM_VALUE_KEEP))
                    budget -= len(opened)
                    if opened:
                        seen.append('opened: ' + ' | '.join(opened)[:2400])
                    break
            if ran and not changed and not kinded and whole and len(fresh) == 1 and _km_value_words(fresh[0], 1) and not any((self.value_seen(number, w) for w in re.findall('[a-z0-9]+', fresh[0].lower()))):
                gone = [t for t in item.told if t.partition(':')[2].strip() == fresh[0]]
                if gone:
                    item.told = [t for t in item.told if t not in gone]
                    self.unclear += gone
                    seen.append(f'{fresh[0]!r}: no listing seen states it and its search found no listing of this kind, so the reply gave no usable value; it is not a requirement')
        if not seen:
            return ''
        return "[KEN searched each such item's requirement values together and read the first fitting-kind rows] " + '\n'.join(seen)

    def value_seen(self, number: int, value: str) -> bool:
        want = _km_value_words(value)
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
                    words |= _km_value_words(node)
        return _km_states(want, words)

    def long_list(self, name: str, args: dict[str, Any], observation: Any) -> str:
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
        mark = (_km_words(label), limit)
        self.long_queries[self.call_mark(name, {k: v for k, v in args.items() if k != param})] = (param, count)
        if mark in self.long_walked:
            return ''
        self.long_walked.add(mark)
        faults: list[str] = []
        call = _km_shape({**base, shelf: label, key: limit}, self.schemas.get(tool), 'args', faults)
        reply = None if faults else self.act(tool, call)
        if reply is None:
            return ''
        seen = reply.get('observation')
        self.observe(tool, seen)
        texts = [self.show(seen)]
        more = self.paging(tool, seen)
        for _ in range(2):
            if not more or more[0] <= KM_VALUE_WALK * more[1] or limit < 4 or self.left() <= self.tail() + 8 or self.finished:
                break
            limit //= 2
            call = _km_shape({**call, key: limit}, self.schemas.get(tool), 'args', faults)
            reply = None if faults else self.act(tool, call)
            if reply is None:
                break
            seen = reply.get('observation')
            self.observe(tool, seen)
            texts.append(self.show(seen))
            more = self.paging(tool, seen)
        if more and more[3] is not None and more[0] <= KM_VALUE_WALK * more[1]:
            texts += [self.show(page) for page in self.read_on(tool, call, more, self.tail() + 6)]
        why = 'the store lets a search page through' if reach is not None and count > reach else 'the steps left can read'
        return f"\n[KEN] That search matched {count} listings in no price order, more than {why}, so it cannot show the cheapest fit. KEN listed the item's category priced at or below {limit:g} instead (one step a page); open the rows here that may meet the requirements:\n" + '\n'.join(texts)

    def value_pages(self, tool: str, args: dict[str, Any], observation: Any, room: int) -> list[Any]:
        plan = self.paging(tool, observation)
        if not plan or room < 1:
            return []
        count, shown, param, value = plan
        pages = -(-(count - shown) // max(1, shown))
        if value is None or count <= shown or pages > min(room, KM_VALUE_WALK):
            return []
        out: list[Any] = []
        for _ in range(pages):
            faults: list[str] = []
            call = _km_shape({**args, param: value}, self.schemas.get(tool), 'args', faults)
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
        return out

    def home_label(self, number: int) -> str:
        cat_key = self.category_key()
        if not cat_key:
            return ''
        item = self.items[number - 1]
        for pool in (self.full, self.rows):
            counts: dict[str, int] = {}
            for record in pool.values():
                label = str(record.get(cat_key) or '')
                if label and self.owns(item, label):
                    counts[_km_words(label)] = counts.get(_km_words(label), 0) + 1
            for name in (item.shelf, item.name):
                if _km_words(name) in counts:
                    return _km_words(name)
            if counts:
                return max(counts, key=lambda label: counts[label])
        return ''

    def groups_for(self, free: int) -> list[list[int]]:
        numbers = [n for n in self.plan_order if n in self.lanes] + [n for n in self.lanes if n not in self.plan_order]
        numbers = [n for n in numbers if self.lanes.get(n)]
        if free <= 0 or len(numbers) <= free:
            return []
        return []
        out: list[list[int]] = []
        start = 0
        for slot in range(free):
            size = (len(numbers) - start + (free - slot) - 1) // (free - slot)
            out.append(numbers[start:start + size])
            start += size
        return out

    def ask_group(self, group: list[int], told: list[str], floor: int=6) -> list[tuple[int, str, str]]:
        share = self.list_now() if len(group) == 1 else 1
        parts: list[tuple[int, list[str]]] = []
        for number in group:
            left = [label for label in self.lanes.get(number) or [] if _km_words(label) not in self.lane_used.setdefault(number, set()) and (not self.told_about(number, label))]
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
                if args and _km_says(args, text):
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
        heard = self.hear([(0, text, batch[0][2])], (KM_LIGHT, KM_HEAVY), sum((len(labels) for _, labels in parts)), tuple((l for _, ls in parts for l in ls)))
        heard.pop('free', None)
        self.take_heard(heard, told)
        answered = False
        for number, labels in parts:
            new = self.items[number - 1].told[had[number - 1]:]
            if new:
                answered = True
                self.lane_found[number] = self.lane_found.get(number, 0) + 1
                self.settle(number, labels, False, list(new), False)
        crowded = any((_km_count(x) == 1 for x in _km_items(heard.get('crowded'))))
        if crowded and not answered:
            self.listing = False
            return batch
        if not answered:
            self.lane_used.setdefault(first, set()).add(_km_words(parts[0][1][0]))
        return batch

    def finish_ask(self, number: int, labels: list[str], shown: bool, batch: list[tuple[int, str, str]], told: list[str]) -> None:
        self.lane_spent[number] = self.lane_spent.get(number, 0) + 1
        self.list_asks += 1
        had = [len(item.told) for item in self.items]
        heard = self.hear(batch, (KM_LIGHT, KM_HEAVY), len(labels), tuple(labels))
        self.km_free_heard = {_km_count(e.get('item')) or number for e in _km_items(heard.get('free')) if isinstance(e, dict)}
        if len(labels) > 1 and (_km_items(heard.get('needs')) or self.km_free_heard):
            self.km_list_taken = True
        if len(labels) > 1:
            heard.pop('free', None)
        self.take_heard(heard, told)
        new = [need for item, size in zip(self.items, had) for need in item.told[size:]]
        for n, (item, size) in enumerate(zip(self.items, had), 1):
            if len(item.told) > size:
                self.lane_found[n] = self.lane_found.get(n, 0) + 1
        crowded = any((_km_count(x) == 1 for x in _km_items(heard.get('crowded')))) or (not new and len(labels) > 1 and self.c01_refused(batch))
        grew = [n for n, (item, size) in enumerate(zip(self.items, had), 1) if len(item.told) > size]
        self.km_kind_last = 'told' if grew else 'read' if heard else 'lost'
        self.km_item_last = number if number in grew or not grew else grew[0]
        self.settle(number, labels, shown, new, crowded)

    def list_cap(self) -> int:
        return KM_LIST_SIZE if len(self.items) == 1 else KM_LIST_MIXED

    def c01_refused(self, batch: list[tuple[int, str, str]]) -> bool:
        reply = batch[0][2] if batch and len(batch[0]) > 2 else ''
        return isinstance(reply, str) and bool(C01_ONE_AT_A_TIME.search(reply))

    def list_now(self, number: int=0) -> int:
        cap = self.list_cap()
        kind = self.__dict__.get('km_kind_last') or ''
        lone = len(self.items) == 1
        if not kind:
            return min(C01_OPEN[0 if lone else 1], cap)
        if kind == 'told' and number and number != self.__dict__.get('km_item_last') and not lone:
            kind = 'read'
        width = C01_NEXT.get(kind, 1)
        if lone and self.msg_limit <= KM_SCARCE_MESSAGES and kind != 'told':
            width = C01_SCARCE_NEXT
        return min(width if self.msgs_free() <= 1 else min(width, C01_MID), cap)

    def next_ask(self, lanes: dict[int, list[str]], found: dict[int, int], spent: dict[int, int], used: dict[int, set[str]]) -> tuple[int, list[str]]:
        first = {n: i for i, n in enumerate(self.plan_order)}
        scarce = self.msg_limit <= KM_SCARCE_MESSAGES and (not self.listing)
        for number in sorted(lanes, key=lambda n: (found.get(n, 0) > 0, 0 if scarce else spent.get(n, 0), first.get(n, len(first) + n))):
            left = [label for label in lanes[number] if _km_words(label) not in used[number] and (not self.told_about(number, label))]
            if left:
                return (number, left[:self.list_now(number) if self.listing else 1])
        return (0, [])

    def told_about(self, number: int, label: str) -> bool:
        mine = _km_spelled(label)
        return any((_km_names(mine, _km_spelled(t.split(':', 1)[0])) for t in self.items[number - 1].told))

    def look_alikes(self, number: int, label: str) -> list[str]:
        mine = _km_words(label)
        seen: dict[str, set[str]] = {}
        for ident in self.item_ids(number):
            for key, value in (_km_fact_block(self.full.get(ident) or {}) or {}).items():
                seen.setdefault(_km_words(key), set()).update((w for w in _km_roots(str(value)) if len(w) > 1))
        counts: dict[str, int] = {}
        for name in seen:
            for word in set(name.split()):
                counts[word] = counts.get(word, 0) + 1
        plain = {w for w in mine.split() if counts.get(w, 0) <= 2}
        scored = []
        for order, (name, values) in enumerate(seen.items()):
            if name != mine and name:
                shared = plain & set(name.split())
                common = seen.get(mine, set()) & values
                if shared or common:
                    scored.append((-(3 * len(shared) + min(len(common), 3)), order, name))
        return [name for _, _, name in sorted(scored)[:KM_LOOK_ALIKES]]

    def ask_text(self, number: int, labels: list[str], shown: bool=False) -> str:
        if len(labels) >= 2:
            return f"What {', '.join(labels[:-1])} or {labels[-1]} would you like for the {self.item_said(number)}?"
        alike = self.apart.get(labels[0], {}).get(number)
        if alike:
            return f"Apart from the {' and the '.join(alike)}, which {labels[0]} would you like for the {self.item_said(number)}?"
        return self.question(number, labels[0], self.samples(number, labels[0]) if shown else None)

    def fit_ask(self, number: int, labels: list[str], shown: bool) -> tuple[list[str], str]:
        for size in range(len(labels), 0, -1):
            text = self.ask_text(number, labels[:size], shown)
            args = self.message_args(text)
            if args and _km_says(args, text):
                return (labels[:size], text)
        return ([], '')

    def ask_next(self, told: list[str], floor: int=6) -> list[tuple[int, str, str]]:
        for _ in range(KM_LIST_SIZE):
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
            self.lane_used.setdefault(number, set()).add(_km_words(labels[0]))
        else:
            return []
        labels = fitted
        batch = self.send([(number, labels[0], text)], floor)
        if not batch:
            return []
        self.finish_ask(number, labels, shown, batch, told)
        return batch

    def settle(self, number: int, labels: list[str], shown: bool, new: list[str], crowded: bool) -> None:
        used = self.lane_used.setdefault(number, set())
        if len(labels) == 1:
            used.add(_km_words(labels[0]))
            if crowded and self.listing:
                self.listing = False
            if new or not crowded:
                return
            if number not in self.one_product and self.name_parts(number):
                self.one_product.add(number)
                self.follow_up.insert(0, (number, labels, shown))
                return
            if not self.apart:
                alike = self.look_alikes(number, labels[0])
                if alike:
                    self.apart.setdefault(labels[0], {})[number] = alike
                    self.follow_up.insert(0, (number, labels, False))
            return
        if crowded and not new:
            self.listing = False
            self.follow_up.insert(0, (number, labels[:1], False))
            return
        hit = self.answered_label(labels, new) if new else -1
        rest = [label for label in self.lanes.get(number) or [] if label not in labels]
        if hit >= 0:
            ahead = labels[hit + 1:]
            used.update((_km_words(label) for label in labels[:hit + 1]))
            self.lane_misses[number] = 0
        elif len(self.items) == 1 and self.__dict__.get('km_kind_last') == 'read' and C01_LATE >= 0:
            used.update((_km_words(label) for label in labels if label != labels[1]))
            self.lanes[number] = rest[:C01_LATE] + [labels[1]] + rest[C01_LATE:]
            return
        else:
            ahead = labels[1:][::-1]
            used.add(_km_words(labels[0]))
            self.lane_misses[number] = self.lane_misses.get(number, 0) + 1
        if self.lane_misses[number] and self.lane_misses[number] % 2 == 0:
            ahead = [label for _, _, label in sorted(((abs(i - (len(ahead) - 1) / 2), i, label) for i, label in enumerate(ahead)))]
            self.lanes[number] = rest + ahead
        else:
            self.lanes[number] = ahead + rest

    def answered_label(self, labels: list[str], new: list[str]) -> int:
        seen: dict[str, set[str]] = {}
        for _, key, _, values in self.key_table():
            seen.setdefault(_km_words(key), set()).update((w for v in values for w in _km_roots(v)))
        hits = []
        for need in new:
            prop, _, value = need.partition(':')
            scores = [len(_km_spelled(label) & _km_spelled(prop)) for label in labels]
            if max(scores, default=0) == 0:
                scores = [len(seen.get(_km_words(label), set()) & _km_roots(value)) for label in labels]
            if max(scores, default=0) > 0:
                hits.append(scores.index(max(scores)))
        return min(hits) if hits else -1

    def lane_keys(self, number: int, table: list[tuple[str, str, int, list[str]]]) -> list[str]:
        item = self.items[number - 1]
        settled = [_km_stem(m.split(':', 1)[0]) for m in item.musts]
        rows = [(label, key, carried, len(values)) for label, key, carried, values in table if self.owner_of(label) == number]
        measured = {key: sum((1 for v in values if re.match('^\\s*[\\d.,/x -]+\\s*[a-z]{0,6}\\s*$', v))) * 2 > len(values) for _, key, _, values in table}
        if len(self.items) == 1 and (not rows):
            rows = [(label, key, carried, len(values)) for label, key, carried, values in table]
        rows.sort(key=lambda r: (-r[2], measured.get(r[1], False), -r[3]))
        every = [key for _, key, _, _ in rows if not any((_km_names(prop, _km_stem(key)) for prop in settled))]
        keys = [key for key in every if not re.search(KM_NOT_PROPERTY, key) or re.search('\\w[ _]models?\\b', key)]
        return [key for key in keys if not re.search(KM_CATCH_ALL, key)] + [key for key in keys if re.search(KM_CATCH_ALL, key)] + [key for key in every if key not in keys]

    def adopt_labels(self) -> None:
        cat_key = self.category_key()
        if len(self.items) < 2 or not cat_key:
            return
        self.part_shelves()
        labels = {str(record.get(cat_key) or '') for record in self.full.values()} - {''}
        strays = [label for label in labels if not self.owner_of(label)]
        orphans = [n for n in range(1, len(self.items) + 1) if not any((self.owner_of(label) == n and label not in self.adopted for label in labels))]
        strays = [label for label in strays if len(orphans) == 1 and not self.foreign(_km_words(label), self.items[orphans[0] - 1])]
        if strays and len(orphans) == 1:
            self.adopted.update({label: orphans[0] for label in strays})

    def owner_of(self, label: str) -> int:
        if not label:
            return 0
        if label in self.adopted:
            return self.adopted[label]
        known = self.owners_seen.get((label, len(self.items)))
        if known is not None:
            return known
        words = _km_words(label)
        long = _km_roots(label)
        best, top = (0, 0.0)
        for number, item in enumerate(self.items, 1):
            if words == _km_words(item.shelf or ''):
                score = 3.0
            elif self.foreign(words, item):
                score = 0.0
            elif words == _km_words(item.name):
                score = 2.0
            else:
                mine = _km_roots(item.shelf or '') | _km_roots(item.name)
                score = len(long & mine) / max(1, len(long | mine))
            if score > top:
                best, top = (number, score)
        self.owners_seen[(label, len(self.items))] = best
        return best

    def owns(self, item: KM_Item, label: str) -> bool:
        return bool(label) and item in self.items and (self.owner_of(label) == self.items.index(item) + 1 or _km_words(label) == _km_words(item.shelf or ''))

    def records_of_item(self, number: int) -> int:
        cat_key = self.category_key()
        item = self.items[number - 1]
        return sum((1 for record in self.full.values() if cat_key and self.owns(item, str(record.get(cat_key) or '')) and _km_fact_block(record)))

    def plan_lanes(self, count: int) -> dict[int, list[str]]:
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
            listing.append(f'  {index}. {name} (carried by {carried} of {total} read listings; {kinds} different value' + ('s' if kinds != 1 else '') + '): ' + ' | '.join(values) + self.not_stated(label,
                name, values) + (' [several features in one: ask last]' if re.search(KM_CATCH_ALL, name) else ''))
        seat_input = 'REQUEST:\n' + self.request + '\n\nITEMS:\n' + '\n'.join(settled)
        first = [str(x) for x in _km_items(self.brief.get('ask_first')) if str(x).strip()]
        if first:
            seat_input += '\n\nASK FIRST (the request asks to be asked about these):\n' + '\n'.join(first)
        seat_input += '\n\nATTRIBUTE KEYS SEEN:\n' + ('\n'.join(listing) or '(no full listing records yet)')
        plan = self.ask_json(KM_PLAN.replace('COUNT', str(max(1, count))), seat_input, [KM_HEAVY, KM_LIGHT], KM_PLAN_TOKENS) or {}
        lanes: dict[int, list[str]] = {n: [] for n in range(1, len(self.items) + 1)}
        hinted: dict[int, set[str]] = {n: set() for n in lanes}
        for pick in _km_items(plan.get('ask')):
            if not isinstance(pick, dict):
                continue
            number = min(max(1, _km_count(pick.get('item') or 1) or 1), len(self.items))
            label = re.split('\\s+(?:and|or)\\s+|[/,;(]', str(pick.get('label') or ''))[0].strip().rstrip('?.')
            if not label or len(label.split()) > 5:
                continue
            if all((_km_words(label) != _km_words(other) for other in lanes[number])):
                lanes[number].append(label)
            if str(pick.get('hint') or '').strip():
                hinted[number].add(_km_words(label))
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
                plain = lambda text: re.sub('our\\b', 'or', re.sub('(?<=[a-z]{3})s\\b', '', _km_words(text)))
                return next((k for k in own if plain(k) == plain(label)), label)

            def share_of(label: str) -> float:
                if _km_words(label) in own:
                    return own[_km_words(label)]
                near = [s for k, s in own.items() if _km_names(_km_stem(label), _km_stem(k)) or _km_names(_km_stem(k), _km_stem(label))]
                return max(near) if near else 0.0
            hinted[number] = {_km_words(spelled(h)) for h in hinted[number]}
            lane = []
            for pick in lanes[number]:
                if all((_km_words(spelled(pick)) != _km_words(other) for other in lane)):
                    lane.append(spelled(pick))
            for key in [k for k in keys if not re.search(KM_CATCH_ALL, k)][:KM_GUARD_KEYS]:
                if any((_km_words(key) == _km_words(other) for other in lane[:3])):
                    continue
                weak = next((i for i, other in enumerate(lane[:3]) if _km_words(other) not in hinted[number] and share_of(other) + KM_GUARD_GAP <= own.get(key, 0.0)), None)
                if weak is None and len(lane) >= 3:
                    continue
                placed = [other for other in lane if _km_words(other) != _km_words(key)]
                if weak is not None and len(self.items) > 1:
                    moved = placed[weak]
                    placed[weak] = key
                    placed.insert(min(3, len(placed)), moved)
                else:
                    placed.insert(min(len(placed), weak if weak is not None else len(placed)), key)
                if any((_km_words(x) in hinted[number] and all((_km_words(x) != _km_words(y) for y in placed[:3])) for x in lane[:3])):
                    continue
                lane = placed
            lane = self.keys_first(number, lane, table, hinted[number])
            lanes[number] = lane
            for key in keys:
                if all((_km_words(key) != _km_words(other) for other in lanes[number])):
                    lanes[number].append(key)
            lanes[number] = [x for x in lanes[number] if not re.search(KM_CATCH_ALL, _km_words(x))] + [x for x in lanes[number] if re.search(KM_CATCH_ALL, _km_words(x))]
        return lanes

    def key_carriers(self, number: int, table: list[tuple[str, str, int, list[str]]]) -> tuple[dict[str, int], int]:
        rows = [(key, carried) for label, key, carried, _ in table if self.owner_of(label) == number]
        read = self.records_of_item(number)
        if not rows and len(self.items) == 1:
            rows = [(key, carried) for _, key, carried, _ in table]
            read = sum((1 for record in self.full.values() if _km_fact_block(record)))
        counts: dict[str, int] = {}
        for key, carried in rows:
            counts[key] = max(counts.get(key, 0), carried)
        return (counts, read)

    def keys_first(self, number: int, lane: list[str], table: list[tuple[str, str, int, list[str]]], hinted: set[str]) -> list[str]:
        counts, read = self.key_carriers(number, table)
        if not counts or read < 2:
            return lane
        floor = KM_KEY_FLOOR if read >= 5 else 1
        asked = _km_stem(' '.join((str(x) for x in _km_items(self.brief.get('ask_first')))))
        first = [x for x in lane if _km_stem(x) and _km_stem(x) <= asked]
        keyed = [x for x in lane if x not in first and max((c for k, c in counts.items() if _km_words(k) == _km_words(x) or _km_names(_km_stem(x), _km_stem(k))), default=0) >= floor]
        lead = [x for x in keyed if _km_words(x) in hinted]
        out = first + lead + [x for x in keyed if x not in lead] + [x for x in lane if x not in keyed and x not in first]
        return out

    def name_parts(self, number: int) -> list[str]:
        name = self.items[number - 1].name
        if not re.search('\\band\\b', name, re.I):
            return []
        parts = [p.strip() for p in re.split('\\s*(?:,|\\band\\b)\\s*', name, flags=re.I) if p.strip()]
        return parts if len(parts) >= 2 and all((re.search('[a-z]{3}(?<![su])s$', p, re.I) for p in parts)) else []

    def item_said(self, number: int) -> str:
        item = self.items[number - 1]
        parts = self.name_parts(number)
        if not parts:
            return item.name
        if number not in self.one_product:
            return re.sub('\\band\\b', 'or', item.name, flags=re.I)
        cat_key = self.category_key()
        rows = [row for row in self.rows.values() if not cat_key or self.owns(item, str(row.get(cat_key) or ''))]
        named = [_km_roots(' '.join((str(v) for k, v in row.items() if k != cat_key and isinstance(v, str)))) for row in rows]
        hits = {p: sum((1 for words in named if _km_roots(p.split()[-1]) & words)) for p in parts}
        return max(parts, key=lambda p: (hits[p], -parts.index(p)))

    def question(self, number: int, label: str, samples: list[str] | None=None) -> str:
        text = f'What {label} would you like for the {self.item_said(number)}'
        return text + (f', for example {samples[0]} or {samples[1]}?' if samples else '?')

    def samples(self, number: int, label: str) -> list[str]:
        want = _km_words(label)
        settled = ' '.join(self.items[number - 1].musts).lower()
        for _, name, _, values in self.key_table():
            if name == want:
                return [v for v in values if v and v not in settled and (len(v) <= 30)][:2]
        return []

    def send(self, questions: list[tuple[int, str, str]], floor: int=6) -> list[tuple[int, str, str]]:
        tool = self.roles['ask']
        sent: list[tuple[int, str, str]] = []
        for number, _, text in questions:
            if self.finished or self.left() <= floor or self.msg_used >= self.msg_limit:
                break
            args = self.message_args(text)
            if not args:
                break
            if not _key_alive(self):
                break
            reply = self.act(tool, args)
            if reply is None:
                break
            if not (isinstance(reply.get('observation'), dict) and reply['observation'].get('error')):
                self.__dict__['o4_paid_at'] = time.monotonic()
            self.msg_used += 1
            answer = reply.get('observation')
            words = self.spoken(answer)
            sent.append((number, text, words))
            self.done_log.append(f'step {self.step}: message to the shopper {text!r} -> reply {words[:300]!r} (cart then: {self.cart_mark()})')
            self.done_steps.append(self.step)
            if isinstance(answer, dict) and answer.get('error'):
                break
        return sent

    def take_heard(self, heard: dict[str, Any], told: list[str]) -> None:
        many = len(self.items) > 1
        for entry in _km_items(heard.get('needs')):
            if not isinstance(entry, dict) or not str(entry.get('need') or '').strip():
                continue
            number = min(max(1, _km_count(entry.get('item')) or 1), len(self.items))
            need = str(entry['need']).strip()
            if need not in self.items[number - 1].told:
                self.items[number - 1].told.append(need)
                told.append(f'item {number}: {need}' if many else need)
            if entry.get('points') is True and (number, need) not in self.refs:
                self.refs.append((number, need))
        for entry in _km_items(heard.get('drop')):
            if isinstance(entry, dict) and str(entry.get('property') or '').strip():
                item = self.items[min(max(1, _km_count(entry.get('item')) or 1), len(self.items)) - 1]
                gone = _km_words(str(entry['property']).split(':')[0])
                hit = [m for m in item.musts + item.told if m not in item.dropped and _km_words(m.split(':')[0]) == gone]
                item.dropped.extend(hit)
                told.extend((f'dropped {m}' for m in hit))
                if not hit:
                    told.append(f"dropped {str(entry['property']).strip()} (" + self.drop_folded(self.items.index(item) + 1, str(entry['property']).split(':')[0].strip()) + ')')
                    loose = self.dropped_by_value(self.items.index(item) + 1, str(entry['property']).split(':')[0].strip())
                    item.dropped.extend(loose)
                    told.extend((f'dropped {m}' for m in loose))
        for entry in _km_items(heard.get('free')):
            if isinstance(entry, dict) and entry.get('property'):
                number = min(max(1, _km_count(entry.get('item')) or 1), len(self.items))
                self.items[number - 1].free.append(str(entry['property']))
        if isinstance(heard.get('budget'), (int, float)) and (not isinstance(heard.get('budget'), bool)) and (heard['budget'] > 0):
            self.budget = heard['budget']

    def hear(self, sent: list[tuple[int, str, str]], models: tuple[str, ...]=(KM_HEAVY, KM_LIGHT), named: int=1, asked: tuple[str, ...]=()) -> dict[str, Any]:
        if named < 2 and self.quiet_reply(sent):
            return {}
        self.hear_reads += 1
        seat_input = 'ITEMS:\n' + '\n'.join((f'item {n}: {it.name}' for n, it in enumerate(self.items, 1)))
        seat_input += '\n\nQUESTIONS AND ANSWERS:\n' + '\n'.join((f"{i}. ({f'about item {n}' if n else 'about several items'}) Q: {q}\nA: {a}" for i, (n, q, a) in enumerate(sent, 1)))
        got = self.ask_json(KM_HEAR, seat_input, list(models), KM_HEAR_TOKENS) or {}
        replies = [a for _, _, a in sent]
        flipped = [e for e in _km_items(got.get('needs')) if isinstance(e, dict) and _km_absent_wanted(str(e.get('need') or ''), replies)]
        if flipped and len(models) > 1:
            again = self.ask_json(KM_HEAR + '\n\n' + KM_HEAR_AGAIN, seat_input, list(models)[1:] + list(models)[:1], KM_HEAR_TOKENS)
            got = again or got
        for entry in _km_items(got.get('needs')):
            if isinstance(entry, dict) and entry.get('points') is not True and ':' in str(entry.get('need') or ''):
                prop, _, value = str(entry['need']).partition(':')
                fixed = _km_bound_said(value.strip(), replies)
                if fixed != value.strip():
                    entry['need'] = f'{prop.strip()}: {fixed}'
                plain = self.plain_value(min(max(1, _km_count(entry.get('item')) or 1), len(self.items)), prop.strip(), str(entry['need']).partition(':')[2].strip())
                if plain:
                    entry['need'] = f'{prop.strip()}: {plain}'
        refused = {_km_count(x) for x in _km_items(got.get('crowded'))} & set(range(1, len(sent) + 1))
        if refused and _km_items(got.get('needs')):
            items = {sent[i - 1][0] for i in refused}
            kept = [e for e in _km_items(got.get('needs')) if isinstance(e, dict) and len(sent) > 1 and (_km_count(e.get('item')) or 1) not in items and 0 not in items]
            got['needs'] = kept
        needs = [e for e in _km_items(got.get('needs')) if isinstance(e, dict)]
        keyed = [e for e in needs if self.heard_key(str(e.get('need') or '').partition(':')[0].strip(), asked)]
        if len(keyed) < len(needs):
            got['needs'] = keyed
        return got

    def heard_key(self, prop: str, asked: tuple[str, ...]) -> bool:
        mine = _km_spelled(prop)
        if not mine:
            return False
        if any((_km_key_rank(prop, label) or _km_same_prop(prop, label) for label in asked if label)):
            return True
        ids = list(self.full)
        if not ids:
            return True
        carried: dict[frozenset[str], int] = {}
        for ident in ids:
            record = self.full.get(ident) or {}
            for key in {_km_spelled(k) for k in list(_km_fact_block(record) or {}) + list(record) if isinstance(k, str)} - {frozenset()}:
                carried[key] = carried.get(key, 0) + 1
        named = frozenset().union(*(_km_spelled(f'{it.name} {it.shelf or ""}') for it in self.items))
        bare = [w for w in _km_words(re.sub('\\b(?:of|the|for)\\b', ' ', prop, flags=re.I)).split() if not _km_spelled(w) <= named]
        mine = _km_spelled(' '.join(bare)) or mine
        head = _km_spelled(bare[0]) if bare else mine
        return any((key == mine or (n >= 2 and (_km_names(mine, key) or (key < mine and head <= key))) for key, n in carried.items()))

    def plain_value(self, number: int, prop: str, value: str) -> str:
        tokens = value.split()
        low = value.lower()
        if len(tokens) < 2 or re.match('(?:' + KM_BOUND + ')\\b', low) or re.match('(?:not|no|without)\\b', low):
            return ''
        plain = lambda text: ' '.join(re.findall('[a-z0-9]+', str(text).lower()))
        stated: set[str] = set()
        for ident in self.item_ids(number):
            for key, have in (_km_fact_block(self.full.get(ident) or {}) or {}).items():
                if _km_key_rank(prop, key):
                    stated |= {plain(have)} | {plain(x) for x in re.split('[,/;]', str(have))}
        stated.discard('')
        if not stated or plain(value) in stated:
            return ''
        for cut in (1, 2):
            rest = ' '.join(tokens[cut:])
            if rest and plain(rest) in stated and not any((self.value_seen(number, w) for w in re.findall('[a-z0-9]{2,}', ' '.join(tokens[:cut]).lower()))):
                return rest
        said = set().union(*(set(s.split()) for s in stated))
        for cut in (1, 2):
            rest, gone = (plain(' '.join(tokens[cut:])), set(plain(' '.join(tokens[:cut])).split()))
            if rest and not gone & said and any((set(rest.split()) <= set(s.split()) for s in stated)) and not any((self.value_seen(number, w) for w in re.findall('[a-z0-9]{2,}', ' '.join(tokens[:cut]).lower()))):
                return ' '.join(tokens[cut:])
        return ''

    @_km_soft(False)
    def quiet_reply(self, sent: list[tuple[int, str, str]]) -> bool:
        if self.hear_reads < 1:
            return False
        known: frozenset[str] = frozenset()
        for item in self.items:
            known |= _km_spelled(item.name) | _km_spelled(item.shelf or '')
            for need in item.musts + item.told:
                known |= _km_spelled(' '.join(re.findall('[A-Za-z0-9]+', need.split(':', 1)[0])))
        for label, name, _, _ in self.key_table():
            known |= _km_spelled(name) | _km_spelled(label)
        for record in self.full.values():
            for value in (_km_fact_block(record) or {}).values():
                known |= {w for w in _km_spelled(' '.join(re.findall('[A-Za-z0-9]+', str(value)))) if len(w) >= KM_QUIET_WORD}
        for _, question, answer in sent:
            asked = re.sub('\\b(?:what|which|would|you|like|for|the|please|tell|me|and|or)\\b', ' ', question, flags=re.I)
            mine = known | _km_spelled(' '.join(re.findall('[A-Za-z0-9]+', asked)))
            said = _km_spelled(' '.join(re.findall('[A-Za-z0-9]+', answer)))
            if re.search('\\d', answer) or said & mine or re.search(KM_ASK_WORDS, answer, re.I):
                return False
        return True

    def spoken(self, observation: Any) -> str:
        if isinstance(observation, str):
            return observation
        found: list[str] = []

        def walk(node: Any, depth: int) -> None:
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
        return ' '.join(found)[:800] if found else _km_dump(observation)[:400]

    def loose_lines(self, observation: Any) -> list[str]:
        lines: list[str] = []
        if isinstance(observation, dict) and (not self.ident(observation)):
            for value in observation.values():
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
        seat_input = 'ITEMS AND REQUIREMENTS NOW:\n' + self.ledger() + '\n\nTHE NOTE:\n' + '\n'.join(lines)
        got = self.ask_json(KM_NOTE, seat_input, [KM_LIGHT] + self.judges()[:1], KM_NOTE_TOKENS)
        note = '\n'.join(lines)
        if got is None and not (self.no_credit or self.broke) and self.note_misses.get(note, 0) < 2:
            self.note_misses[note] = self.note_misses.get(note, 0) + 1
            return ''
        self.heard.update(lines)
        got = got or {}
        gone = [str(g) for g in _km_items(got.get('gone')) if isinstance(g, (str, int))]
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
            lower = isinstance(self.budget, (int, float)) and budget < self.budget
            if self.__dict__.get('u1_was') is None:
                self.u1_was = self.budget
            self.budget = budget
            changed.append(f'budget now {budget}')
            if lower:
                self.search_again.update((n for n in (self.item_of(i) for i in self.over_lines()) if n))
        added: set[str] = set()
        drops = [e for e in _km_items(got.get('drop')) if isinstance(e, dict) and str(e.get('need') or '').strip()]
        adds = [e for e in _km_items(got.get('add')) if isinstance(e, dict) and str(e.get('need') or '').strip()]
        for entry in drops:
            item = self.items[min(max(1, _km_count(entry.get('item')) or 1), len(self.items)) - 1]
            target = str(entry['need']).strip()
            live = [m for m in item.musts + item.told if m not in item.dropped]
            hit = [m for m in live if m == target]
            if not hit:
                hit = [m for m in live if _km_words(m.split(':')[0]) == _km_words(target.split(':')[0])][:1]
            item.dropped.extend(hit or [target])
            number = self.items.index(item) + 1
            named = ' '.join((str(f.get('words') or '') for f in _km_items(got.get('freed')) if isinstance(f, dict) and (_km_count(f.get('item')) or 1) == number))
            folded = '' if hit else self.drop_folded(number, target.split(':')[0].strip(), named)
            loose = [] if hit else self.dropped_by_value(number, target.split(':')[0].strip())
            item.dropped.extend(loose)
            changed.extend((f'dropped {m}' for m in loose))
            if self.brief.get('pick') == 'cheapest':
                self.search_again.add(number)
            changed.append(f'dropped {target}' + (f' ({folded})' if folded else ''))
        for entry in adds:
            item = self.items[min(max(1, _km_count(entry.get('item')) or 1), len(self.items)) - 1]
            need = str(entry['need']).strip()
            if need in item.dropped:
                item.dropped.remove(need)
            if need not in item.musts + item.told:
                item.told.append(need)
            added.add(need)
            changed.append(f'added {need}')
        if gone:
            changed.append('unavailable: ' + ', '.join(gone))
        if got.get('price_moved') is True:
            changed.append('a price changed')
            if self.brief.get('pick') == 'cheapest':
                self.u1_due = True
                self.u1_price = True
                self.u1_items = set(self.__dict__.get('u1_items') or set()) | {0}
                self.u1_stale = set(self.__dict__.get('u1_stale') or set()) | set(self.capped)
        summary = str(got.get('summary') or '').strip()
        if self.brief.get('pick') == 'cheapest' and (drops or gone or self.note_sold or any((c.startswith('budget now') for c in changed))):
            self.wider_held = False
            self.cheaper_marks = set()
            if drops or any((c.startswith('budget now') for c in changed)):
                if drops or (isinstance(self.__dict__.get('u1_was'), (int, float)) and isinstance(self.budget, (int, float)) and (not isinstance(self.budget, bool)) and self.budget > self.u1_was):
                    self.wide_hunt = True
                self.u1_due = True
                self.u1_stale = set(self.__dict__.get('u1_stale') or set()) | set(self.capped)
                self.u1_items = set(self.__dict__.get('u1_items') or set()) | ({0} if any((c.startswith('budget now') for c in changed)) else {min(max(1, _km_count(e.get('item')) or 1), len(self.items)) for e in drops})
                self.u1_dropped = list(self.__dict__.get('u1_dropped') or []) + [c[8:].split(' ("')[0] for c in changed if c.startswith('dropped ')]
        if changed or summary:
            self.version += 1
            self.recent = []
            self.notes.append(summary or '; '.join(changed))
        return (summary + (' (' + '; '.join(changed) + ')' if changed else '')).strip()

    def name_needs(self) -> None:
        for number, item in enumerate(self.items, 1):
            if number in self.named_items or self.records_of_item(number) < 2:
                continue
            self.named_items.add(number)
            label = _km_value_words(self.home_label(number) or '')
            held: set[str] = set()
            for need in item.musts + item.told:
                held |= _km_value_words(need.partition(':')[2])
            if not label:
                continue
            for word in dict.fromkeys(re.findall('[a-z0-9]+', item.name.lower())):
                own = _km_value_words(word)
                if not own or own & label or own & held or len(word) < 3:
                    continue
                keys: dict[str, str] = {}
                for ident in self.item_ids(number):
                    for key, value in (_km_fact_block(self.full.get(ident) or {}) or {}).items():
                        if own <= _km_value_words(str(value)):
                            keys.setdefault(_km_words(key), _km_words(key))
                if len(keys) != 1:
                    continue
                need = f'{next(iter(keys))}: {word}'
                if need not in item.musts:
                    item.musts.append(need)
                    self.name_made[need] = word

    def dropped_by_value(self, number: int, prop: str) -> list[str]:
        item = self.items[number - 1]
        keys = {k for ident in self.item_ids(number) for k in (_km_fact_block(self.full.get(ident) or {}) or {})}
        values = set()
        for ident in self.item_ids(number):
            for key, have in (_km_fact_block(self.full.get(ident) or {}) or {}).items():
                if _km_same_prop(prop, key) or _km_key_rank(prop, key) == 2:
                    values |= {' '.join(re.findall('[a-z0-9]+', v)) for v in re.split('[,/;]', str(have).lower())}
        values |= {' '.join(re.findall('[a-z0-9]+', d.partition(':')[2].lower())) for d in item.dropped if _km_same_prop(d.partition(':')[0], prop)}
        values = {v for v in values if len(re.sub('[^a-z]', '', v)) >= 4}
        out = []
        for need in item.musts + item.told:
            prop_of, _, said = need.partition(':')
            if need in item.dropped or not said.strip() or any((_km_same_prop(prop_of, k) or _km_key_rank(prop_of, k) for k in keys)):
                continue
            plain = ' '.join(re.findall('[a-z0-9]+', said.lower()))
            if any((re.search('(?<![a-z0-9])' + re.escape(v) + '(?![a-z0-9])', plain) for v in values)):
                out.append(need)
        return out

    def scaled_same(self, missing: str, page: str) -> bool:
        mine = re.findall('(\\d[\\d.,]*)\\s*([a-z]+)', missing.lower())
        if len(mine) != 1:
            return False
        figure, unit = mine[0]
        digits = re.sub('[.,]', '', figure).strip('0')
        return bool(digits) and any((word != unit and other != figure and re.sub('[.,]', '', other).strip('0') == digits for other, word in re.findall('(\\d[\\d.,]*)\\s*([a-z]+)', page.lower())))

    def drop_folded(self, number: int, prop: str, named: str='') -> str:
        item = self.items[number - 1]
        label = _km_value_words(self.home_label(number) or '')
        stated: set[str] = set()
        for ident in self.item_ids(number):
            for key, value in (_km_fact_block(self.full.get(ident) or {}) or {}).items():
                if prop and _km_key_rank(prop, key) == 2:
                    stated |= {' '.join(re.findall('[a-z0-9]+', v.lower())) for v in re.split('[,/;]', str(value))}
        words = re.findall('[a-z0-9]+', item.name.lower())
        found = ''
        for size in (3, 2, 1):
            for start in range(len(words) - size + 1):
                phrase = ' '.join(words[start:start + size])
                if phrase in stated and not _km_value_words(phrase) & label:
                    found = phrase
                    break
            if found:
                break
        if not found and named:
            keep = [w for w in re.findall('[a-z0-9]+', named.lower()) if w in words and not _km_value_words(w) & label]
            found = ' '.join(keep) if keep and label and len(keep) < len(words) else ''
            if found and found not in ' '.join(words):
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
            return f'"{found}" in the item\'s name was its {prop}, and it is dropped too: any {prop} now fits (the item is now "{item.name}")'
        extra = [w for w in words if _km_value_words(w) and not _km_value_words(w) & label] if label else []
        shelf = _km_value_words(item.shelf or '')
        if label and shelf and label < shelf:
            item.shelf = self.home_label(number)
            self.owners_seen = {}
        return f'{prop} no longer limits the item' + (f'; the words "{" ".join(extra)}" of its name "{item.name}" go beyond its store label and do not bind it' if extra else '')

    def needs_now(self) -> list[tuple[int, str]]:
        out = []
        for number, item in enumerate(self.items, 1):
            for need in item.musts + item.told:
                if need not in item.dropped:
                    out.append((number, need))
        return out

    def held_units(self, ident: str) -> int:
        if self.cart_view is not None and self.cart_seen_at >= self.cart_at:
            stack: list[Any] = [self.cart_view]
            while stack:
                node = stack.pop()
                if isinstance(node, dict):
                    if ident in [v.strip() for v in node.values() if isinstance(v, str)]:
                        counts = [_km_count(v) for k, v in node.items() if not isinstance(v, str) and _km_count(v) is not None and re.search('\\b(?:qty|quantity|count|units?)\\b', _km_words(k))]
                        if len(counts) == 1:
                            return counts[0]
                    stack += [v for v in node.values() if isinstance(v, (dict, list))]
                elif isinstance(node, list):
                    stack += node
        return self.cart_lines.get(ident, 1)

    def cart_ids(self) -> list[str]:
        if self.cart_view is not None and self.cart_seen_at >= self.cart_at:
            text = _km_dump(self.cart_view)
            return [i for i in self.rows if i in text]
        return list(self.cart_lines)

    def fit_index(self) -> dict[str, Any]:
        state = (len(self.seen_order), len(self.full), sum((len(v) for v in self.views.values())))
        if self.fit_cached and self.fit_cached[0] == state:
            return self.fit_cached[1]
        marks: dict[str, dict[str, Any]] = {}
        notes: dict[str, set[str]] = {}
        for ident in self.seen_order:
            record = self.full.get(ident) or self.rows.get(ident) or {}
            text = ' '.join((str(v) for v in record.values() if isinstance(v, str)))
            text += ' ' + '. '.join((f'{k} {v}' for block in record.values() if isinstance(block, dict) for k, v in block.items() if isinstance(v, str)))
            marks[ident] = _km_fit_marks(text)
            marks[ident]['tail'] = _tail_code(record)
            for part, codes in marks[ident]['also']:
                notes.setdefault(part, set()).update(codes)
        marks, notes = _fit_learned(self, marks, notes)
        self.fit_cached = (state, {'marks': marks, 'notes': notes})
        return self.fit_cached[1]

    def item_ids(self, number: int) -> list[str]:
        cat_key = self.category_key()
        item = self.items[number - 1]
        return [i for i in self.seen_order if cat_key and self.owns(item, str((self.rows.get(i) or {}).get(cat_key) or ''))]

    def part_shelves(self) -> None:
        cat_key = self.category_key()
        labels = sorted({str(row.get(cat_key) or '').strip() for row in self.rows.values()} - {''}) if cat_key else []
        moved = False
        for item in self.items:
            name = _km_roots(item.name)
            if not name or not item.shelf.strip() or not any((other is not item and _km_words(other.shelf) == _km_words(item.shelf) for other in self.items)):
                continue
            if any((other is not item and _km_roots(other.name) == name for other in self.items)):
                continue
            own = [label for label in labels if _km_roots(label) == name and _km_words(label) != _km_words(item.shelf)]
            if len(own) == 1 and not any((_km_words(other.shelf) == _km_words(own[0]) for other in self.items)):
                item.shelf = own[0]
                moved = True
        if moved:
            self.owners_seen = {}
            self.fit_cached = None

    def early_trail(self) -> str:
        live = {need for _, need in self.needs_now()}
        if self.left() < KM_TRAIL_ROOM or self.clock() > KM_HUNT_BY or not any((need in live and need not in self.ref_values for _, need in self.refs)):
            return ''
        kept = (self.trails, self.trail_blocks)
        self.trails, self.trail_room, self.trail_keep = (0, max(1, self.left()), self.tail() + KM_VALUE_ROOM)
        try:
            text, _ = self.trail(KM_HUNT_BY)
        finally:
            (self.trails, self.trail_blocks), self.trail_room, self.trail_keep = (kept, None, 0)
        return text

    def link_mismatch(self, ident: str, about: str, chain: tuple[str, ...]=()) -> bool:
        if not about.strip() or not ident:
            return False
        mark = f'{ident}|{about}'
        if mark not in self.link_checks:
            record = self.full.get(ident) or self.rows.get(ident) or {}
            got = self.ask_json(KM_LINK_CHECK, 'DESCRIPTION: ' + about + '\n\nPAGE:\n' + _km_dump(_km_clip(record, KM_PAGE_VALUE_CHARS))[:KM_PAGE_CHARS], [KM_LIGHT, KM_HEAVY], KM_LINK_TOKENS)
            if not isinstance(got, dict):
                return False
            self.link_checks[mark] = [str(m).strip().lower() for m in _km_items(got.get('missing')) if str(m).strip()] if got.get('match') is False else []
        not_names = self.not_maker_keys()
        others = {str(v).strip().lower() for i in chain if i and i != ident for k, v in (self.rows.get(i) or {}).items() if isinstance(v, str) and 2 < len(v.strip()) <= 40 and k not in not_names and v.strip().lower() not in KM_NO_NAME}
        page = _km_dump(self.full.get(ident) or self.rows.get(ident) or {})
        return any((m not in others and (not any((re.search('(?<![a-z0-9])' + re.escape(o) + '(?![a-z0-9])', m) for o in others))) and not self.scaled_same(m, page) for m in self.link_checks[mark]))

    def names_property(self, ident: str, need: str) -> bool:
        stack, words = [self.full.get(ident) or self.rows.get(ident) or {}], set()
        while stack:
            node = stack.pop()
            if isinstance(node, dict):
                words |= _km_value_words(' '.join((str(k) for k in node)))
                stack += list(node.values())
            elif isinstance(node, list):
                stack += node
            elif isinstance(node, str):
                words |= _km_value_words(node)
        prop = _km_value_words(need.partition(':')[0])
        return bool(prop) and prop <= words

    def page_read(self, ident: str) -> bool:
        page = self.roles.get('offer')
        return ident in self.opened and (not page or not self.single_target(page) or page in self.views.get(ident, ()))

    def spare_view(self) -> str | None:
        if self.roles.get('offer'):
            return None
        held = {t for t in self.roles.values() if isinstance(t, str) and t}
        spare = [t for t in self.schemas if t not in held and self.single_target(t) and not self.lists_things(t)]
        return spare[0] if len(spare) == 1 and spare[0] not in self.not_pages else None

    def same_listing(self, ident: str, observation: Any) -> bool:
        record = next((r for i, r in self.records_in(observation) if i == ident), None)
        row = self.rows.get(ident) or {}
        if not isinstance(record, dict):
            return False
        return sum((1 for k, v in row.items() if isinstance(v, (str, int, float)) and str(v).strip() and k in record and str(record[k]).strip() == str(v).strip())) >= 3

    def link_read(self, ident: str) -> bool:
        spare = self.spare_view()
        return self.page_read(ident) and (not spare or self.facts_from.get(spare) is True or spare in self.views.get(ident, ()))

    def split_view(self) -> bool:
        page = self.roles.get('offer') or self.spare_view()
        return bool(page and self.roles.get('open') and page != self.roles.get('open'))

    def open_link(self, ident: str, table: bool=False) -> str | None:
        facts, spare = (self.roles.get('open'), self.spare_view())
        page = self.roles.get('offer') or spare or facts
        tools = [page] + ([facts] if facts and facts != page and (table or (spare and self.facts_from.get(facts) is not True)) else [])
        texts, bare = ([], None)
        for tool in tools:
            if not tool or (tool == page and tool in self.views.get(ident, ())) or (tool != page and _km_fact_block(self.full.get(ident) or {})):
                continue
            target = self.single_target(tool)
            faults: list[str] = []
            args = _km_shape({target: ident}, self.schemas.get(tool), 'args', faults) if target else {}
            if not target or faults or self.rushed():
                break
            reply = self.act(tool, args)
            if reply is None or self.finished:
                break
            seen = reply.get('observation')
            self.observe(tool, seen)
            texts.append(self.show(seen)[:1500])
            fine = isinstance(seen, dict) and not _km_failed(seen) and not seen.get('error') and bool(self.ident(seen))
            if tool == spare:
                if not (fine and self.same_listing(ident, seen)) or _km_fact_block(seen):
                    self.not_pages.add(tool)
                    continue
                self.views.setdefault(ident, set()).add(tool)
                bare = True
            if fine:
                self.note_facts(tool, bool(_km_fact_block(seen)))
        if spare and bare and self.facts_from.get(facts or '') is True and not self.roles.get('offer'):
            self.roles['offer'] = spare
            self.opened.add(ident)
        return ' | '.join(texts) if texts else None

    def trail(self, stop: float | None=None) -> tuple[str, bool]:
        live = {need for _, need in self.needs_now()}
        pending = [need for _, need in self.refs if need in live and need not in self.ref_values]
        tool = self.roles.get('offer') or self.roles.get('open')
        target = self.single_target(tool)
        seen: list[str] = []
        lost: list[str] = []
        moved = True
        while pending and moved and self.trails < (self.trail_room if self.trail_room is not None else 6 if self.left() > 15 else 4) and (self.cost < KM_SPEND_HARD) and (stop is None or self.clock() <= stop):
            self.trails += 1
            began, known = (self.step, len(self.ref_values))
            records = []
            for ident in reversed(self.seen_order):
                record = self.full.get(ident) or self.rows.get(ident) if self.link_read(ident) else None
                if record and len(records) < 45:
                    records.append('OPENED ' + _note_clip(record, self.row_keys, (self.id_key, self.title_key())))
            for ident in reversed(self.seen_order):
                if len(records) >= 60:
                    break
                if not self.link_read(ident) or not (self.full.get(ident) or self.rows.get(ident)):
                    records.append('ROW ' + (_km_dump(_km_clip(self.full[ident], 120))[:700] if ident in self.full else _km_dump(_km_clip(self.rows.get(ident), 80))[:300]))
            seat_input = 'REQUIREMENTS WITH A VALUE ON ANOTHER LISTING:\n' + '\n'.join(pending)
            seat_input += '\n\nRECORDS (newest first):\n' + '\n'.join(records)
            got = self.ask_json(KM_TRAIL, seat_input, [KM_LIGHT] + ([KM_HEAVY] if self.cost + KM_HEAVY_ROOM <= KM_SPEND_HARD else []), KM_TRAIL_TOKENS) or {}
            self.trail_got = _km_clip(got, 150)
            reach: list[str] = []
            lost = []
            gaps: list[tuple[str, tuple[str, str, tuple[str, ...]], tuple[str, ...]]] = []
            tables: list[str] = []
            for chain in _km_items(got.get('chains')):
                if not isinstance(chain, dict):
                    continue
                need = next((p for p in pending if p == str(chain.get('need') or '').strip()), None) or (pending[0] if len(pending) == 1 else None)
                if not need:
                    continue
                links = [l for l in _km_items(chain.get('links')) if isinstance(l, dict)]
                ids = [str(l.get('id') or '').strip() for l in links]
                self.__dict__['chain_now'] = (chain, ids)
                for k in range(len(links) - 1):
                    if ids[k] and self.link_read(ids[k]) and ids[k + 1] != ids[k]:
                        self.link_next[f'{need}|{ids[k]}'] = (ids[k + 1], str(links[k + 1].get('about') or ''), _km_link_parts(links[k + 1]))
                onward = self.link_next.get(f'{need}|{ids[-1]}') if links and ids[-1] else None
                if onward and all((self.link_read(i) for i in ids)):
                    nxt = onward[1] or 'the listing it points at'
                    if onward[0] in self.rows and not self.link_read(onward[0]):
                        reach += [onward[0]] if onward[0] not in reach else []
                    else:
                        gaps.append((nxt, onward[2], tuple((i for i in ids if i))))
                    lost.append(f'{need} -> find {nxt} (the page {ids[-1]} sends this property on to it)' + _km_link_words(onward[2]))
                    continue
                about = str(links[-1].get('about') or '') if links else ''
                if links and ids[-1] and all((self.link_read(i) for i in ids)) and (ids[-1] in self.link_wrong or (ids[-1] not in self.link_rejected and self.link_mismatch(ids[-1], about, tuple(ids[:-1])))):
                    if ids[-1] not in self.link_wrong and self.split_view() and not _km_fact_block(self.full.get(ids[-1]) or {}):
                        tables.append(ids[-1])
                        self.link_checks = {k: v for k, v in self.link_checks.items() if not k.startswith(ids[-1] + '|')}
                        continue
                    self.link_wrong.add(ids[-1])
                    self.link_rejected.add(ids[-1])
                    lost.append(f'{need} -> find {about} (not {ids[-1]}: its page lacks a value that description gives)')
                    gaps.append((about, _km_link_parts(links[-1]), tuple((i for i in ids if i))))
                    continue
                if chain.get('done') is True and links and all((self.link_read(i) for i in ids)) and str(chain.get('value') or '').strip():
                    self.keep_ref(need, str(chain['value']).strip(), chain.get('same') is True)
                    continue
                if links and all((self.link_read(i) for i in ids)) and (not _km_link_parts(links[-1])[0]):
                    value = str(chain.get('value') or '').strip()
                    if value or self.names_property(ids[-1], need) or ids[-1] in self.link_rejected:
                        self.keep_ref(need, value or f'as stated on {ids[-1]}', bool(value) and chain.get('same') is True)
                        continue
                    if self.split_view() and not _km_fact_block(self.full.get(ids[-1]) or {}):
                        tables.append(ids[-1])
                        continue
                    self.link_rejected.add(ids[-1])
                    about = str(links[-1].get('about') or '') or 'the listing it points at'
                    lost.append(f"{need} -> find {about} (not {ids[-1]}: its page names no {need.partition(':')[0].strip()})")
                    gaps.append((about, ('', '', ()), tuple((i for i in ids if i))))
                    continue
                closed = [i for i in ids if i in self.rows and not self.link_read(i)]
                if closed:
                    reach += [i for i in closed if i not in reach]
                else:
                    gap = next((l for l, i in zip(links, ids) if i not in self.rows), {})
                    about = str(gap.get('about') or '') or 'the listing it points at'
                    parts = _km_link_parts(gap)
                    lost.append(f'{need} -> find {about}' + _km_link_words(parts))
                    gaps.append((about, parts, tuple((i for i in ids if i))))
            pending = [p for p in pending if p not in self.ref_values]
            if tables and self.left() > len(tables) + max(4, self.trail_keep) and not self.finished:
                for ident in list(dict.fromkeys(tables))[:KM_LINK_OPENS]:
                    shown = self.open_link(ident, True)
                    if shown is None:
                        break
                    seen.append(f'{ident}: ' + shown)
                moved = self.step > began or len(self.ref_values) > known
                continue
            walked = self.chain_walk(gaps[0], tool, target) if not reach and gaps and tool and target else None
            if walked:
                seen += walked
                moved = True
                continue
            if not walked and not reach and gaps and tool and target and (self.left() > max(8, self.trail_keep)):
                reach = self.find_link(*gaps[0])
                if self.link_hit:
                    seen.append(f"{self.link_hit}: an opened page of the shop this chain names that shows the values its description gives; read the value from it")
                    lost = lost[1:]
            if not reach or not tool or (not target) or (self.left() < len(reach) + max(4, self.trail_keep)) or self.finished:
                break
            for ident in reach[:KM_LINK_OPENS]:
                shown = self.open_link(ident)
                if shown is None:
                    break
                seen.append(f'{ident}: ' + shown)
            moved = self.step > began or len(self.ref_values) > known
        text = ''
        if seen:
            text += '[KEN opened the pages a requirement points at]\n' + '\n'.join(seen) + '\n'
        if self.ref_values:
            text += '[values read from the pages requirements point at] ' + '; '.join((_chain_line(self.__dict__, k) for k in self.ref_values)) + '\n'
        hold = bool(lost) and self.trail_blocks < (3 if self.left() > 15 else 2) and (self.left() > 5)
        if hold:
            self.trail_blocks += 1
            text += 'The order counts only after every page a requirement points at has been opened in full (a search row is not enough), following each page that refers to a further listing. Still to find and open: ' + ' | '.join(lost[:3]) + ". Search for it by its shop's name together with the values its description gives (the shop's other listings of that kind are not it), open the row of that shop whose page shows those values, apply the value its page gives, then check out."
        return (text, hold)

    def chain_walk(self, gap: tuple[str, tuple[str, str, tuple[str, ...]], tuple[str, ...]], tool: str, target: str) -> list[str] | None:
        _, (shop, kind, values), chain = gap
        if not shop or not values or self.spare_view() or self.finished:
            return None
        if self.__dict__.get('walk_dry', 0) and self.left() <= max(8, self.trail_keep):
            return None
        try:
            link = {'shop': shop, 'kind': kind, 'values': list(values), 'passed': set(chain) | self.link_rejected | self.link_wrong}
            return _chain_twin(self.__dict__).walk_link(link, tool, target)
        except Exception:
            return None

    def chain_kept(self, need: str, value: str, same: bool) -> bool:
        state = self.__dict__
        given = same
        try:
            chain, ids = state.get('chain_now') or ({}, [])
            chain = chain if isinstance(chain, dict) and not value.startswith('as stated on') else {}
            relation = _relation(chain.get('relation'))
            page = str(chain.get('page_value') or '').strip()
            if relation == 'partner' and (not page or page.lower() == value.lower()) and ids:
                other = _chain_twin(state).partner_value(need, ids[-1], value)
                if other:
                    value, page = (other, value)
            if relation in ('other', 'bound'):
                same = False
                if need in (state.get('ref_pages') or {}):
                    state['ref_pages'][need] = ''
            elif relation == 'partner':
                page = page or value
                same = page.lower() != value.lower()
            elif relation == 'same' and not same:
                relation = ''
            state.setdefault('ref_relation', {})[need] = relation or ('same' if same else '')
            state.setdefault('ref_shown', {})[need] = page
            self.ref_values[need] = value
            self.ref_wanted[need] = same
            return same
        except Exception:
            return given

    def keep_ref(self, need: str, value: str, same: bool) -> None:
        self.ref_values[need] = value
        self.__dict__.setdefault('ref_pages', {})[need] = _ref_page(self.__dict__.get('trail_got'), need)
        self.ref_wanted[need] = same
        same = self.chain_kept(need, value, same)
        self.version += 1
        number = next((n for n, m in self.refs if m == need), None)
        if same and number:
            self.ref_found.add(number)

    def not_maker_keys(self) -> tuple[Any, ...]:
        return (self.id_key, self.category_key(), self.title_key())

    def shop_rows(self, about: str, ids: list[str]) -> list[str]:
        not_names = self.not_maker_keys()
        low = about.lower()
        out = []
        for ident in ids:
            row = self.rows.get(ident) or {}
            names = [str(v).strip() for k, v in row.items() if isinstance(v, str) and 2 < len(v.strip()) <= 40 and k not in not_names and v.strip().lower() not in KM_NO_NAME]
            if ident not in self.opened and any((re.search('(?<![a-z0-9])' + re.escape(n.lower()) + '(?![a-z0-9])', low) for n in names)):
                out.append(ident)
        return out

    def opened_shop(self, about: str) -> list[str]:
        not_names = self.not_maker_keys()
        low = about.lower()
        out = []
        for ident in sorted(self.opened):
            row = self.rows.get(ident) or {}
            names = [str(v).strip() for k, v in row.items() if isinstance(v, str) and 2 < len(v.strip()) <= 40 and k not in not_names and v.strip().lower() not in KM_NO_NAME]
            if any((re.search('(?<![a-z0-9])' + re.escape(n.lower()) + '(?![a-z0-9])', low) for n in names)):
                out.append(ident)
        return out

    def of_shop(self, ident: str, shop: str) -> bool:
        low = ' '.join(re.sub("'s\\b", '', shop.lower()).split())
        if len(low) < 2:
            return False
        not_names = self.not_maker_keys()
        for key, value in (self.rows.get(ident) or {}).items():
            if not isinstance(value, str) or key in not_names or not 2 <= len(value.strip()) <= 40 or value.strip().lower() in KM_NO_NAME:
                continue
            text = ' '.join(value.lower().split())
            if any((re.search('(?<![a-z0-9])' + re.escape(a) + '(?![a-z0-9])', b) for a, b in ((low, text), (text, low)))):
                return True
        return False

    def value_only(self, words: list[str]) -> list[str]:
        names: set[str] = set()
        said: set[str] = set()
        for record in list(self.full.values()) + list(self.rows.values()):
            block = _km_fact_block(record) or {}
            names |= {w for k in block for w in _km_words(k).split()}
            stack = list(block.values())
            while stack:
                node = stack.pop()
                if isinstance(node, dict):
                    stack += list(node.values())
                elif isinstance(node, list):
                    stack += node
                elif isinstance(node, str):
                    said |= set(re.findall('[a-z0-9.]+', node.lower()))
        return [w for w in words if w.lower().strip('.,;:') not in names or w.lower().strip('.,;:') in said]

    def link_search(self, tool: str, base: dict[str, Any], field: str, query: str) -> list[str] | None:
        faults: list[str] = []
        args = _km_shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
        if faults or self.finished:
            return None
        reply = self.act(tool, args)
        if reply is None:
            return None
        observation = reply.get('observation')
        self.observe(tool, observation)
        memo = query.lower()
        self.link_seen[memo] = [i for i, _ in self.records_in(observation)]
        plan = self.paging(tool, observation)
        if plan and plan[3] is not None and plan[0] > plan[1]:
            self.link_more[memo] = (tool, {**args, plan[2]: plan[3]}, 1)
        return self.link_seen[memo]

    def link_page(self, memo: str) -> bool:
        more = self.link_more.pop(memo, None)
        if not more or more[2] > KM_LINK_PAGES or self.left() <= max(8, self.trail_keep) or self.finished:
            return False
        tool, args, pages = more
        reply = self.act(tool, args)
        if reply is None:
            return False
        observation = reply.get('observation')
        self.observe(tool, observation)
        rows = self.link_seen.get(memo, [])
        self.link_seen[memo] = rows + [i for i, _ in self.records_in(observation) if i not in rows]
        plan = self.paging(tool, observation)
        if plan and plan[3] is not None:
            self.link_more[memo] = (tool, {**args, plan[2]: plan[3]}, pages + 1)
        return True

    def link_rows(self, ids: list[str], shop: str, kind: str, wanted: list[str], chain: tuple[str, ...]) -> list[str]:
        kinds = set(re.findall('[a-z0-9]{3,}', kind.lower()))

        def rank(ident: str) -> tuple[int, bool]:
            text = _km_dump(self.full.get(ident) or self.rows.get(ident) or {}).lower()
            shown = sum((1 for v in wanted if re.search('(?<![a-z0-9])' + re.escape(v) + '(?![a-z0-9])', text)))
            return (-shown, not kinds & set(re.findall('[a-z0-9]{3,}', text)))
        fresh = [i for i in dict.fromkeys(ids) if self.of_shop(i, shop) and i not in chain and i not in self.link_rejected and not self.link_read(i)]
        return sorted(fresh, key=rank)

    def find_link(self, about: str, parts: tuple[str, str, tuple[str, ...]], chain: tuple[str, ...]=()) -> list[str]:
        self.link_hit = ''
        shop, kind, values = parts
        not_names = self.not_maker_keys()
        named = {w for ident in self.shop_rows(about, list(self.rows)) + self.opened_shop(about) for k, v in (self.rows.get(ident) or {}).items() if isinstance(v, str) and len(v.strip()) <= 40
            and k not in not_names and v.strip().lower() not in KM_NO_NAME for w in re.findall('[a-z0-9]{3,}', v.lower())}
        wanted = [v.lower() for v in values] or sorted({w for w in re.findall('[a-z0-9]+', about.lower()) if len(w) >= 3 or w.isdigit()} - named - {'the', 'and', 'with', 'from', 'that', 'comes', 'listing', 'page', 'its', 'for', 'of'})
        shops = [i for i in sorted(self.opened) if self.of_shop(i, shop)] if shop else self.opened_shop(about)
        for ident in [i for i in shops if i not in self.link_rejected and i not in chain]:
            stack, leaves = ([self.full.get(ident) or self.rows.get(ident) or {}], [])
            while stack:
                node = stack.pop()
                if isinstance(node, (dict, list)):
                    stack += list(node.values()) if isinstance(node, dict) else node
                else:
                    leaves.append(str(node))
            text = ' '.join(leaves).lower()
            if wanted and all((re.search('(?<![a-z0-9])' + re.escape(v) + '(?![a-z0-9])', text) for v in wanted)):
                if self.link_mismatch(ident, about, chain):
                    self.link_rejected.add(ident)
                    continue
                self.link_hit = ident
                return []
        plan = self.value_template()
        if not plan or not shop:
            return self.link_rows(list(reversed(self.seen_order)), shop, kind, wanted, chain)[:KM_LINK_OPENS] if shop else []
        tool, base, field = plan
        limit = (((self.schemas.get(tool) or {}).get('properties') or {}).get(field) or {}).get('maxLength')
        words = ' '.join(values).split()
        narrow = list(dict.fromkeys((_km_fit_words([shop, *values], limit), _km_fit_words([shop, *self.value_only(words)], limit), _km_fit_words([shop, values[0]], limit)))) if values else []
        broad = list(dict.fromkeys((_km_fit_words([shop, kind], limit), _km_fit_words([shop], limit))))
        for query in narrow + [q for q in broad if q not in narrow]:
            memo = query.lower()
            if memo not in self.link_seen and (self.left() <= max(8, self.trail_keep) or self.link_search(tool, base, field, query) is None):
                break
            rows = self.link_rows(self.link_seen.get(memo, []), shop, kind, wanted, chain)
            while not rows and query in broad and any((self.of_shop(i, shop) for i in self.link_seen.get(memo, []))) and self.link_page(memo):
                rows = self.link_rows(self.link_seen.get(memo, []), shop, kind, wanted, chain)
            if rows:
                return rows[:KM_LINK_OPENS]
        return []

    def sold_out(self, ident: str) -> bool:
        return ident in self.unavailable or ident in self.gone

    def price_cap(self, ident: str, need: str) -> bool | None:
        prop, _, value = need.partition(':')
        figure = re.search('\\d[\\d,]*(?:\\.\\d+)?', value)
        if not figure or not re.search('\\b(?:' + KM_CAP_PRICED + ')\\b', prop.lower()) or re.search(KM_FLOOR, value.strip(), re.I) or self.price_of(ident) is None:
            return None
        plain = re.fullmatch('(?:(?:' + KM_UPPER + ')\\s+)?[^\\w\\s]{0,3}\\s?\\d[\\d,]*(?:\\.\\d+)?\\s*[a-z]{0,6}\\.?', ' '.join(value.lower().split()))
        if not plain or any((_km_key_rank(prop, k) for record in self.full.values() for k in _km_fact_block(record) or {})):
            return None
        return (self.price_of(ident) or 0.0) <= float(figure.group().replace(',', '')) + 1e-09

    def bound_verdict(self, ident: str, prop: str, value: str) -> tuple[bool | None, str]:
        found = re.fullmatch('(' + KM_BOUND + ')\\s+(\\d+(?:\\.\\d+)?)\\s*([a-z"]+)?', value)
        if not found or not found.group(3):
            return (None, '')
        side, limit, unit = (found.group(1), float(found.group(2)), found.group(3).rstrip('s'))
        block = _km_fact_block(self.full.get(ident) or {}) or {}
        ranks = {k: _km_key_rank(prop, k) for k in block if str(block[k]).strip()}
        top = max(ranks.values(), default=0)
        if top < self.store_rank(self.item_of(ident), prop):
            return (None, '')
        figures = [float(n) for k, r in ranks.items() if top and r == top for n, u in re.findall('(\\d+(?:\\.\\d+)?)\\s*([a-z"]+)?', str(block[k]).lower().replace(',', '')) if (u or '').rstrip('s') == unit]
        if not figures:
            return (None, '')
        upper = bool(re.fullmatch(KM_UPPER, side))
        strict = side in ('less than', 'fewer than', 'more than')
        held = [(n < limit if strict else n <= limit + 1e-09) if upper else (n > limit if strict else n >= limit - 1e-09) for n in figures]
        if all(held):
            return (True, '')
        return (False, f'its key states {figures[0]:g} {unit}, outside {value!r}') if not any(held) else (None, '')

    def item_of(self, ident: str) -> int:
        cat_key = self.category_key()
        if cat_key:
            return self.owner_of(str((self.rows.get(ident) or self.full.get(ident) or {}).get(cat_key) or ''))
        return 1 if len(self.items) == 1 else 0

    def figure_stated(self, ident: str, prop: str, value: str) -> bool:
        if not re.search('\\d', value) or re.search('\\b(?:' + KM_BOUND + ')\\b', value):
            return False
        block = _km_fact_block(self.full.get(ident) or {}) or {}
        ranks = {k: _km_key_rank(prop, k) for k in block if str(block[k]).strip()}
        top = max(ranks.values(), default=0)
        if top < self.store_rank(self.item_of(ident), prop):
            return False
        wants = [_km_figure_run(o) for o in re.split('\\s*(?:,(?!\\d)|(?<!\\d)/|/(?!\\d)|\\bor\\b)\\s*', value) if o.strip()]
        stated = [_km_figure_run(str(block[k])) for k, r in ranks.items() if top and r == top]
        return any((_km_run_in(w, have) for w in wants for have in stated))

    def store_rank(self, number: int, prop: str) -> int:
        mark = (_km_words(prop), number, len(self.full))
        if mark not in self.rank_seen:
            self.rank_seen[mark] = max((_km_key_rank(prop, k) for i in self.item_ids(number) for k, v in (_km_fact_block(self.full.get(i) or {}) or {}).items() if str(v).strip()), default=0) if number else 0
        return self.rank_seen[mark]

    def key_verdict(self, ident: str, need: str) -> tuple[bool | None, str]:
        prop, _, value = need.partition(':')
        prop, value = (prop.strip(), ' '.join(value.lower().split()))
        priced = self.price_cap(ident, need) if ident in self.full else None
        if priced is not None:
            return (priced, '' if priced else f'its price {self.price_of(ident):g} is over {value!r}')
        if ident not in self.full or not prop or not value or any((need == n for _, n in self.refs)) or max((len(o.split()) for o in re.split('\\s*(?:,|/|\\bor\\b)\\s*', value)),
            default=0) > 6 or re.search('\\b(?:if|unless|when)\\b', value):
            return (None, '')
        fit = self.code_fit({**(self.rows.get(ident) or {}), **(self.full.get(ident) or {})}, need)
        if fit is not None and (fit[0] is not False or not self.figure_stated(ident, prop, value)):
            return fit
        if re.search('\\b(?:' + KM_BOUND + ')\\b', value):
            return self.bound_verdict(ident, prop, value)
        if re.search('\\d', value):
            return (True, '') if self.figure_stated(ident, prop, value) else (None, '')
        negated = re.match('not\\s+(.+)$', value)
        core = negated.group(1) if negated else value
        options = [re.sub('^(?:either|else)\\s+', '', o.strip()) for o in re.split('\\s*(?:,|/|\\bor\\b)\\s*', core) if o.strip()]
        wants = [_km_value_words(o, 1) for o in options]
        if not wants or not all(wants) or any((re.search(KM_OPEN_NOT, o) or re.search('\\b(?:but|except\\w*|any\\w*)\\b', o) for o in options)):
            return (None, '')
        record = {**(self.rows.get(ident) or {}), **(self.full.get(ident) or {})}
        block = _km_fact_block(self.full.get(ident) or {}) or {}
        wanted = set().union(*wants)
        ranks = {k: _km_key_rank(prop, k) for k in block if str(block[k]).strip() and not wanted <= _km_value_words(_km_words(k), 1)}
        top = max(ranks.values(), default=0)
        best = self.store_rank(self.item_of(ident), prop)
        named = [(k, str(block[k])) for k, r in ranks.items() if top and r == top and top >= best]
        if named:
            hit = next(((k, v) for k, v in named if any((_km_states(w, _km_value_words(v, 1)) for w in wants))), None)
            near = not hit and any((_km_nearly(w, _km_value_words(v, 1)) for _, v in named for w in wants))
            if negated:
                return (None, '') if near else (False, f'its key {hit[0]} says {hit[1][:60]!r}') if hit else (True, '')
            if hit:
                return (True, '')
            if near:
                return (None, '')
            own = _km_value_words(prop, 1)
            if any(((_km_value_words(v, 1) & w) - own for _, v in named for w in wants)):
                return (None, '')
            return (False, f'its key {named[0][0]} says {named[0][1][:60]!r}')
        if negated:
            return (None, '')
        cat_key = self.category_key()
        text = _km_value_words(' '.join([str(v) for k, v in record.items() if isinstance(v, str) and k != cat_key] + [str(v) for k, v in block.items() if re.search(KM_NOT_PROPERTY, _km_words(k))]), 1)
        said = any((_km_states(w, text) for w in wants))
        if said and not best:
            return (True, '')
        if not said and any((_km_states(w, _km_value_words(str(v), 1)) for k, v in block.items() for w in wants)):
            return (None, '')
        number = self.item_of(ident)
        mark = (_km_words(prop), number, len(self.full))
        if mark not in self.carried_seen:
            self.carried_seen[mark] = [i for i in self.item_ids(number) if any((_km_key_rank(prop, k) for k in _km_fact_block(self.full.get(i) or {}) or {}))][:2] if number else []
        carrier = next((i for i in self.carried_seen[mark] if i != ident), None)
        if carrier and said:
            return (None, f'only its title or other text says {value!r}: it has no {prop} key, though listings of its kind such as {carrier} carry one')
        return (None, f'it has no {prop} key (listings of its kind such as {carrier} carry one) and its own words do not say {value!r}') if carrier else (None, '')

    def candidates(self, number: int) -> list[str]:
        needs = [need for n, need in self.needs_now() if n == number]
        out = []
        for ident in self.item_ids(number):
            if ident not in self.full or self.sold_out(ident) or not self.buyable(ident) or not self.price_fits(ident, number) or (ident in self.model_removed and ident in self.code_carted):
                continue
            verdicts = [self.key_verdict(ident, need)[0] for need in needs]
            if self.unfit(ident, number):
                continue
            out.append((-verdicts.count(True), self.price_of(ident) if self.price_of(ident) is not None else float('inf'), ident))
        return [i for _, _, i in sorted(out)]

    def price_fits(self, ident: str, number: int=0, rest: list[str] | None=None) -> bool:
        price = self.price_of(ident)
        if not isinstance(self.budget, (int, float)) or price is None:
            return True
        number = number or self.item_of(ident)
        each = self.brief.get('budget_scope') == 'each'
        units = 1 if each else (self.items[number - 1].qty if 1 <= number <= len(self.items) else self.held_units(ident) or 1)
        cost = price * units + (0.0 if each else sum(((self.price_of(i) or 0.0) * (self.held_units(i) or 0) for i in rest or [] if i != ident)))
        return cost <= self.budget + 1e-09 or self.other_unit()

    def other_unit(self) -> bool:
        if not isinstance(self.budget, (int, float)):
            return False
        prices = [p for p in (self.price_of(i) for i in self.rows) if p is not None]
        return len(prices) >= 3 and all((p > 10 * self.budget for p in prices))

    def over_lines(self) -> list[str]:
        lines = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        if not lines or not isinstance(self.budget, (int, float)) or any((self.price_of(i) is None for i in lines)):
            return []
        dear = sorted(lines, key=lambda i: (-(self.price_of(i) or 0.0), i))
        if self.brief.get('budget_scope') == 'each':
            return [i for i in dear if self.budget + 1e-09 < (self.price_of(i) or 0.0) and not self.other_unit()]
        total = sum(((self.price_of(i) or 0.0) * (self.held_units(i) or 0) for i in lines))
        return dear if self.budget + 1e-09 < total and not self.other_unit() else []

    def ref_need(self, need: str) -> str | None:
        if not any((need == n for _, n in self.refs)):
            return None
        value = self.ref_values.get(need)
        return f"{need.partition(':')[0].strip()}: {value}" if value else ''

    def unfit(self, ident: str, number: int=0) -> bool:
        number = number or self.item_of(ident)
        for n, need in self.needs_now():
            if n != number:
                continue
            pointed = self.ref_need(need)
            if pointed == '':
                return True
            need = pointed or need
            ok, why = self.key_verdict(ident, need)
            if ok is False or (ok is None and why.startswith('it has no')) or self.figure_conflict(ident, need):
                return True
        return False

    def figure_conflict(self, ident: str, need: str) -> bool:
        prop, _, value = need.partition(':')
        figures = set(re.findall('\\d+(?:\\.\\d+)?', value))
        if not figures or re.search('\\b(?:' + KM_BOUND + ')\\b', value.lower()) or re.search('\\bor\\b|,|/', value):
            return False
        block = _km_fact_block(self.full.get(ident) or {}) or {}
        ranks = {k: _km_key_rank(prop.strip(), k) for k in block if str(block[k]).strip()}
        top = max(ranks.values(), default=0)
        stated = [set(re.findall('\\d+(?:\\.\\d+)?', str(block[k]))) for k, r in ranks.items() if top and r == top]
        return bool(stated) and all((s and not figures <= s for s in stated))

    def code_fit(self, record: dict[str, Any], need: str) -> tuple[bool | None, str] | None:
        raw = need.partition(':')[2].strip()
        codes = _km_codes(raw)
        if len(codes) != 1 or len(raw.split()) > 3:
            return None
        text = ' '.join([str(v) for v in record.values() if isinstance(v, str)] + [str(v) for v in (_km_fact_block(record) or {}).values()])
        marks = _fit_seen(self, record, _km_fit_marks(text))
        if any((_km_code_hit(b, codes[0]) for b in marks['bars'])):
            return (False, f'its fits list excludes {raw}')
        if any((_km_code_hit(w, codes[0]) for w in marks['works'])):
            return (True, '')
        if marks['works']:
            return (False, f'its fits list does not name {raw}')
        if not any((_km_code_hit(w, codes[0]) for m in self.fit_index()['marks'].values() for w in m.get('works') or [])):
            return None
        return (None, f'it has no fits list naming {raw}')

    def foreign(self, words: str, item: KM_Item) -> bool:
        if self.label_words is None:
            self.label_words = {_km_words(x) for x in self.labels()}
        shelf = _km_words(item.shelf or '')
        return bool(shelf) and shelf != words and shelf in self.label_words and words in self.label_words

    def show(self, observation: Any) -> str:
        text = _km_dump(_km_clip(observation, KM_SHOW_CHARS if self.records_in(observation) else KM_TEXT_CHARS))
        if len(text) > KM_OBS_LIMIT:
            text = text[:KM_OBS_LIMIT] + '...(cut)'
        return text

    def compare_target(self) -> str | None:
        schema = self.schemas.get(self.roles.get('compare') or '') or {}
        props = schema.get('properties') or {}
        target = next((k for k, v in props.items() if isinstance(v, dict) and 'array' in _km_kinds(v)), None)
        if not target or any((k != target for k in schema.get('required') or [])):
            return None
        return target

    def compare_room(self) -> int:
        spec = ((self.schemas.get(self.roles.get('compare') or '') or {}).get('properties') or {}).get(self.compare_target() or '') or {}
        if isinstance(spec.get('maxItems'), int) and (not (self.compare_bad and self.compare_bad <= spec['maxItems'])):
            return spec['maxItems']
        if self.compare_bad:
            return max(2, min(self.compare_bad - 1, max(self.compare_ok, (self.compare_bad + 1) // 2)))
        return max(4, self.compare_ok)



def agent_main(problem_data: dict[str, Any]) -> list[dict[str, Any]]:
    quiet = [{'role': 'assistant', 'content': ''}]
    try:
        episode = Cairn(problem_data)
    except Exception:
        return quiet
    try:
        episode.run()
    except Exception:
        try:
            if not episode.finished:
                episode.finish()
        except Exception:
            pass
    return list(episode.dialogue) or quiet
__all__ = ['agent_main']
