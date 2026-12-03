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
LIST_STEPS = (6, 6)
LIST_STEPS_PAIR = (3, 8)
LIST_STEPS_MIXED = (6, 6)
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
GUIDE = 'You are Cairn, a careful buyer working for one shopper in an online store. You can act only by calling the store\'s tools. The episode is graded 1 or 0: it earns 1 only when the finish is exactly right. A purchase must contain every requested item at the requested quantity, each meeting every requirement in force when you check out, inside the budget; or, when the store truly has nothing that meets everything, the episode must end with the no-purchase tool in the way the request asks.\n\nHOW THE STORE WORKS\n- Every tool call is one step and steps are limited; thinking costs nothing. Tool names, argument names and result shapes are particular to this store: read each tool\'s description and schema and use the exact argument names and allowed values.\n- Search tools can be narrow: a category filter, a keyword mode that may only read the first words of the query, a page size of a few rows, a token or offset for the next page. Compare the reported total with the rows you have seen and page on (with the exact token or offset the store gives) when the answer depends on seeing all of them. Keyword queries work best short and value-first (the wanted value plus the product noun); a store\'s search can read attribute values and shop names as well as titles and may want every word, so a few required values plus the noun can list nearly the whole fitting set, and a model or part code may find nothing (one try tells). A filtered search that returns no rows usually means the filter value or the filter parameter is wrong: retry with the label exactly as result rows show it, or with another filter parameter.\n- Search rows are summaries. Stores split a listing\'s record differently: one view can show its attributes (properties), another only its offer and description, and a side-by-side view may carry either. The ledger names the tool that shows attributes once Cairn knows it. Judge every requirement on a property from those attributes, so read them for each listing you may buy; one call that shows several listings saves steps when it shows what you need. Never open a listing again when nothing has changed since you read it.\n- Questions to the shopper are handled for you by Cairn\'s interviewer, so you never message the shopper yourself. Its answers arrive in the conversation and are added to the ledger.\n- The request can also ask for steps along the way: an approval, a message, something to check or read first. The ledger lists them. Cairn carries out the ones due just before the order or the ending itself when you call the checkout or the ending tool, so never wait for those and never end without a purchase because of them; do any others with the store\'s tools (product questions go through Cairn\'s interviewer).\n\nWHAT COUNTS AS A FIT\n- The kind of product is decided by the listing\'s category label: only the label that matches the requested item as a whole counts, never a neighbouring one.\n- A requirement on a property is met when the listing\'s attribute for that property states the value. Key spelling does not matter (spaces, underscores, camel case, prefixes), but a base or boost clock or frequency (keys such as base clock, base frequency, boost clock) does not state a processor speed or clock speed requirement, and neither does a GHz figure in the title or description of a listing whose attributes give only such a base or boost value; and one element of a comma or slash list is enough. Values match by their words: case, singular or plural and plain synonyms are fine, and a value that contains the required value\'s words counts ("deep teal" meets teal, "extra roomy fit" meets roomy). A value with different words does not count (an abbreviation or code is not the word it stands for, and "teal green" is not "sea green"). Units are converted before comparing numbers, limits include the edge value, and a range must lie wholly inside a limit.\n- An attribute whose key names the requirement\'s property (under that name or a plain synonym) decides: if it says something else, the listing fails whatever other keys or the title say. A value under a key that adds the item\'s own name to the property (a bag\'s "bag shape") counts even when the bare key ("shape") says something else. A key for a different property, even a related one (a handle colour is not the body\'s colour), decides nothing about the requirement. Cairn adds [evidence] lines after opened listings with the keys whose names match a requirement.\n- When the listing has no attribute for that property, the wanted value stated under another attribute (for example a list of styles or features that includes it) or in the title or description counts. A number of another kind does not (a weight is not a capacity), nor a bare figure whose text does not say what it measures.\n- When the category label itself states a requirement\'s value (a season or audience in the label), that requirement is met by the category. A listing under the requested label is that kind of product even when its title or description names something else, so judge it on the requirements, price and stock.\n- A requirement can point at another listing instead of giving a value ("the same X as the listing sold by <shop> with <property>", "within N of the X on the page of ..."). Resolve it first: find that listing (search its category, brand, shop or words), open its page in full with the single-item or side-by-side tool (a search row is not enough), and when that page refers you to a further listing for the property, find and open that one the same way; the last page gives the value; when the requirement asks for what goes with that listing\'s value (its partner, its counterpart) and the page names what its value pairs with, the requirement is that other value. The order counts only when every page of that chain was opened. When the wanted value is anything but that other listing\'s value, the rule excludes only listings sharing that exact value, and never end without a purchase because of it alone.\n- When a listing you are about to buy sends you to another page for more about it, look at that page before you buy.\n- When one requested item must fit another (an accessory for a device), choose the two together from the listings\' own words (a list of what it fits, a model or series code that both pages carry). When no accessory that meets its own requirements fits the device you picked, switch to another device that meets its requirements and that such an accessory fits; never end without a purchase while that switch is untried.\n- Respect exclusions and closed lists. Wishes ("ideally", "would be nice") are tie-breakers only.\n- Never buy an item that the store shows as sold out; the total (price times quantity, summed over every line) may not exceed the budget; equal is fine.\n\nCHOOSING\n- When the request asks for the cheapest (lowest total, smallest price), the order must hold the lowest-priced listing among ALL listings that fit. Find the whole fitting set (page through it: result rows are often in no price order, and Cairn reads the next pages of a short result itself), check candidates in ascending price, and take the first that fully fits. When a search takes a maximum price, use it: list the category below the price of your current best pick, so only cheaper candidates are left to check.\n- When the request asks for the most or least of some measure, compare every fitting listing on that measure and take the extreme; a listing that does not state the measure cannot win.\n- Otherwise any listing that meets everything is right: do not waste steps hunting for something better.\n- Cart each item as soon as you have opened a listing that meets every requirement for it (with a cheapest, most or least pick: once you have compared the fitting set), then move on. Stores often sell out a carted line soon after it is added, and an early cart leaves steps to replace it.\n- A request for several different items needs one cart line per item, each at its requested quantity.\n\nCHANGES WHILE YOU WORK\n- The shopper or the store can change things: a new budget, a requirement added or dropped, a price change, a listing sold out. They appear inside tool results, often when you try to check out (a refusal); a note counts whichever tool\'s result shows it, and the ledger lists the requirements in force. The episode goes on after a refusal: apply every change, fix the cart and check out again.\n- Price and stock can change silently: Cairn re-reads the cart\'s lines and looks at the cart when you call the checkout, so do not spend a turn on either.\n\nFINISHING\n- Put exactly the chosen lines in the cart (remove anything else), then check out with a call on its own.\n- End without a purchase only after a real search finds no listing that meets everything. Running short of steps proves nothing of the kind: then check out the best cart you have. Follow the request\'s wording for that ending, and when a remark is needed, keep it short and name no listing.\n- Every reply must call at least one tool. Keep your text short: what you know, then the next move.'
BRIEF = 'You prepare a shopping task for an agent. Read the shopper\'s request and the store\'s tools and return ONE JSON object (compact, no indentation, nothing else) with these keys:\n\n"items": a list with one entry per distinct product the shopper wants bought, each {"name": the kind of product in the request\'s words, "shelf": the store\'s category label for it when a tool lists labels (copy it exactly), or the category the request itself names for it ("a coat in rainwear" gives "rainwear"), else "", "quantity": units of that one listing (integer, 1 when not stated; a pair or a set that is one listing counts as 1), "musts": a list of firm requirements on that product, each "property: constraint" with the exact value, limit, exclusion or closed list. Name the property with the request\'s own word for it ("meant for a lakeside occasion" gives "occasion: lakeside", "a 12-inch blade" gives "blade length: 12 inch"); do not swap it for a neighbouring property. A must whose value is read from another listing is ONE must holding the whole description of that listing ("rim colour: unlike the rim colour of the kettle Ovarno sells with a glass lid"): words that describe that other listing (its shop, its kind, "with <property> <value> and <property> <value>" after it) stay inside that one must and are never musts of this product}. Never put price, budget, stock or quantity into musts. The story around the request (the person meant to use it, where it will stand, what went wrong before, the occasion behind it) is context, not a must, unless it states a property\'s value or limit outright; and never turn words that are part of what the product is called (a season or an audience named with the product) into musts: those belong to "name". A use or occasion the request makes a property of the product itself ("blazers for business wear", "a dress made for parties", "a bag, and it is for a wedding", "the occasion has to be party") IS a must on that property ("occasion: business"), unless the store\'s category label already names it; a particular person\'s event, a person or a setting the product is bought for ("to wear at his wedding", "for a colleague"), and how it should sit, feel or look in use, stay context. A product the request names in one phrase joined by "and" (one "I want ..." with one quantity, often the name of one store department) is ONE item; make separate items only when the request gives each product its own quantity or its own requirements.\n"budget": the most the shopper will pay in total as a number in the request\'s own unit, or null.\n"budget_unit": that unit in words (for example "cents"), or null.\n"budget_scope": "total" when the limit covers the whole order, "each" when it is per item, null when there is no limit.\n"in_stock_only": true unless the request clearly accepts items that are not available.\n"pick": "cheapest" when the request asks for the lowest price or smallest total, "most" or "least" when it asks for the extreme of some measure, else "any". Remarks that money is tight are not a pick rule.\n"pick_measure": what is maximised or minimised for "most"/"least", else "".\n"messages": how many messages the shopper allows the agent to send (integer), or null when not stated.\n"steps": how many steps, moves or tool calls the request allows (integer), or null.\n"lookups": a list of the musts (copied exactly) whose value must first be read from another listing the request points at, else [].\n"rules": a list of every instruction the request gives about how to work or how to end, each in at most 12 words.\n"wishes": a list of things the shopper would merely like.\n"ask_first": a list of things the request explicitly says to check with the shopper before choosing (empty when none).\n"process": a list of the steps the request requires the agent to take besides finding and buying the right items (getting the shopper\'s approval, telling or showing the shopper something, checking something with them, reading something first, using a particular tool), each {"step": what must be done, in at most 15 words, "when": "choose" (before the products are chosen), "order" (right before checking out) or "end" (just before ending without a purchase), "messages": how many messages to the shopper it takes (0 when none)}; [] when the request asks for no such step. Requirements on the items, the budget, stock, the limits on messages and steps, and how to end when nothing fits are not steps.\n"quiet_decline": true when the request says not to suggest or name alternatives when nothing fits, false when it asks for them, null when it says nothing.\n"fits": a list of {"item": item number, "with": item number} for each requested item that the request says must work with, fit or suit ANOTHER requested item (the one the agent picks); [] when none.\n"roles": an object naming the exact tool for each job, or null when no tool does it: "search", "open" (shows one listing\'s attributes or properties; when two single-listing tools exist, the one whose description promises attributes, properties or specifications), "offer" (shows one listing\'s current offer, such as its price and stock, when that is a different tool from "open"), "compare" (several listings in full), "ask" (sends a message to the shopper), "cart" (changes the cart), "cart_view" (shows the cart), "buy" (checks out), "refuse" (ends without a purchase).\n"search_words": {"tool": the tool that searches listings by free words (when one tool lists a category and another takes words, the one that takes words), "field": its parameter that takes the words, "args": the fixed arguments that make it search by words (for a tool with a mode argument, that mode), else {}}.\n"buy_args": the fixed arguments that make the "buy" tool check out (for a tool with a mode argument, that mode), else {}.\n"refuse_args": the fixed arguments that make the "refuse" tool end without a purchase, else {}.\n'
PLAN = 'You choose the questions a shopping agent sends to a shopper. Shoppers hold a few firm preferences they did not write down, each about one property of one requested product. A question reveals a preference only when it names that exact property; a property the shopper has no view on gets "don\'t mind", and one the shopper does not think about at all gets a puzzled reply, so every property named spends part of a message.\n\nYou get the request, the items with what the request already settles for each, and a numbered list of attribute keys seen on opened listings of each item\'s category, with how many of those listings carry the key and example values. An unwritten preference may be on a property that no listed key names.\n\nChoose the properties in this order:\n0. What the request itself asks you to check with the shopper (listed under ASK FIRST when there is any), each named by the property it is about.\n1. Hinted properties. The request\'s story often points at an unwritten preference without giving its value: a sentence about something the shopper cannot judge or leaves to you, someone whose taste decides, the product\'s looks or the setting it belongs in, the person meant to use or wear it, or what is inside it. For each such sentence, name the one property it points at and the item it is about, in the order the story gives them.\nName a hinted property by a listed key of that item when one fits the hint (a hint about who will wear it: the key for gender or audience; about its looks: the listed key for colour, pattern or finish that most of its listings carry); a property no listing of the item carries comes after the item\'s three most carried keys.\n2. Then the listed keys, ranked: favour the properties a buyer of that kind of product chooses between first (often its type or style, its form or fit, its size, capacity or dimensions, its material, colour or pattern, whichever that kind of product is bought by) and keys carried by most of the item\'s listings; once five or more listings were read, avoid keys seen on only one or two of them.\nSkip a property the request already settles for that item (a requirement names that property; a key whose values only repeat a required value, such as a pattern key showing the required decoration, is NOT settled), a second name for a property already chosen, a key whose values each list several purchase options at once, identifiers, model names, warranty and other logistics. Pack sizes, counts and quantities per pack are properties like any other, and a key marked [not the stated ...] is another property than that requirement, whatever words its name shares with it. Rank every item on its own: its hinted properties first, then its listed keys.\n"label" is the property\'s plain name: for a listed key, all of the key\'s words in plain spelling ("lid colour" for lidColour, "rim finish" for rim_finish; never shortened to "colour" or "finish"); only the property\'s name, no example values, no brackets, no second property.\nChoose up to COUNT for each item, best first. Return ONE JSON object and nothing else: {"ask": [{"item": item number, "label": "...", "hint": "at most 8 of the story\'s words it comes from, or an empty string"}]}, each item\'s picks in rank order'
HEAR = 'A shopping agent asked a shopper some questions. Read each answer and return ONE JSON object and nothing else:\n{"needs": [{"item": item number, "need": "property: constraint", "points": true when the value is to be read from another listing, else false}], "drop": [{"item": item number, "property": "a requirement the shopper now gives up"}], "free": [{"item": item number, "property": "..."}], "crowded": [numbers of the questions whose answer complains that the message asked about too many things or wants them asked one at a time; not answers that only say they did not follow it or want it in simpler words], "budget": new total limit as a number or null}\n- "needs": every firm preference an answer states, with the exact value or limit and its unit ("at least 30 cm", "oval", "not wicker"). Name the need by the property the answer itself names, which may differ from the one asked about; several answers about one property make one need. Copy the value word for word as the answer says it, keeping its nouns and units ("at least 3 shelves", not "at least 3"); the value is only what a listing could state, from the wanted value or its limit word to its end, without the framing the answer puts around it ("oval" for "matching oval", "settled, with oval" or "oval and nothing else", "at least 30 cm" for "equal to at least 30 cm").\n- An answer can give the value by pointing at another listing (a value like, unlike or near the one on some shop\'s product, that product picked out by a few of its properties): that is ONE need on the property the answer names, with "points": true. Its value is the answer\'s own words copied exactly, from the comparison words to the end of that description, including what it says about a listing that page may name; never shorten or reword it. The properties describing the other product are not needs of this item.\n- "free": the property of each question the shopper said they do not mind about.\n- Folksy or roundabout wording that names a value still states that value. Wording that refuses to bargain over a value (it will not be traded, given up or changed) states that value as wanted; write \"not X\" only when the answer rejects X itself.'
NOTE = 'While a shopping agent works, the store showed this note (it may come from the shopper or the store). Return ONE JSON object and nothing else:\n{"kind": "change" when the note changes the task (budget, requirements, a price, availability, a refusal of the order), "error" when it only reports that a call was malformed or not accepted, "other" for anything else, "budget": the new total limit as a number in the request\'s unit, or null, "add": [{"item": item number, "need": "property: constraint"}], "drop": [{"item": item number, "need": "the requirement no longer wanted"}], "gone": [listing ids said to be unavailable], "sold_out": true when it says a chosen listing is gone, sold out or no longer available (even without naming it), "price_moved": true when it says a price changed, "summary": "one short sentence"}\nA replaced requirement is a drop of the old one plus an add of the new one. Report every change in the note.'
CHECK = 'You are the last check before a shopping agent checks out. Decide from the records shown whether this cart is exactly right.\nReading rules: a base or boost clock or frequency (keys such as base clock, base frequency, boost clock) does not state a processor speed or clock speed requirement, and neither does a GHz figure in the title or description of a listing whose attributes give only such a base or boost value; a requirement is met when the listing\'s attribute for that property states the value (any key spelling, one element of a list is enough, case, singular/plural and plain synonyms count, a value containing the required value\'s words counts, such as "deep teal" for teal, units converted, limits include the edge, a range must lie wholly inside); a key that lists the sizes, packs or other variants a listing is sold in (such as \"pack sizes: 4 pack, 5 pack\") does not state which of them the listing itself is; a key that names the property exactly outweighs a broader key (\"pack size\" over \"size\"); a figure is the dimension its key or label names (a width, length or depth is not a height); an attribute whose key names the same property as the requirement decides, and if it says something else the listing fails, though a value under a key that adds the item\'s own name to the property (a bag\'s "bag shape") counts even when the bare key ("shape") says something else; a key for a different property, even a related one (a handle colour is not the body\'s colour), decides nothing; when the listing has no attribute for that property, the wanted value stated under another attribute or in the title or description counts (a number of another kind does not: a weight is not a capacity; nor does a bare figure whose text does not say what it measures); a requirement the category label itself states is met by that category; the category label must match the requested item as a whole; a rule of being unlike another listing\'s value counts as met unless the records show that same value. Each requested item must appear as a separate cart line at the requested quantity, nothing else may be in the cart, nothing shown out of stock, and the total of price times quantity over all lines must be within the budget. The newest record of a listing wins.\nWhen the pick rule is cheapest, most or least, also look at the other listings shown: if one of them clearly fits every requirement and beats the cart\'s choice on that rule, the cart is wrong.\nReturn ONE JSON object and nothing else: {"ok": true or false, "problems": ["short, concrete problem", ...], "better": [listing ids that should replace a cart line, best first]}. Use ok=false only for a problem the records clearly show or a requirement no record addresses.'
READING = 'a base or boost clock or frequency (keys such as base clock, base frequency, boost clock) does not state a processor speed or clock speed requirement, and neither does a GHz figure in the title or description of a listing whose attributes give only such a base or boost value; the listing\'s attribute for a property decides when its key names that same property (any key spelling, one element of a list is enough, synonyms and unit conversions count, a value containing the required value\'s words counts, such as "deep teal" for teal, limits include the edge); a key that lists the sizes, packs or other variants a listing is sold in (such as \"pack sizes: 4 pack, 5 pack\") does not state which of them the listing itself is; a key that names the property exactly outweighs a broader key (\"pack size\" over \"size\"); a figure is the dimension its key or label names (a width, length or depth is not a height); a value under a key that adds the item\'s own name to the property (a bag\'s "bag shape") counts even when the bare key ("shape") says something else; a key for a different property, even a related one (a handle colour is not the body\'s colour), decides nothing; when no attribute names that property, the wanted value stated under another attribute or in the title or description counts (a bare figure that does not say what it measures counts for nothing); a requirement the category label itself states is met by that category; the category label must match the item; a rule of being unlike another listing\'s value counts as met unless the records show that same value; out-of-stock listings and listings that break the budget do not fit.'
AUDIT = 'A shopping agent wants to end without buying because it thinks nothing fits. Check the listing records shown against the requirements, with these reading rules: ' + READING + '\nRecords marked ROW were seen only as a search result row: their page (the attributes) has not been read, so they can be neither passed nor failed on a property the row does not show.\nReturn ONE JSON object and nothing else: {"fits": {"item number": [listing ids that appear to meet every requirement, cheapest first, at most 4]}, "open": [ids of ROW listings of a requested kind, inside the budget, whose page could show that they fit, most promising first, at most 6], "reason": "one sentence"}'
UNMIX = 'A shopper\'s request was read into firm requirements on a product. Some requirements take their value from another listing the request points at, and the words that pick out that other listing (its kind, its shop, the properties named after it with "with ...") are sometimes read by mistake as requirements on the product being bought. Using the request\'s wording, say which of the OTHER REQUIREMENTS below only describe that other listing. Return ONE JSON object and nothing else: {"describe_other": [those requirements copied exactly; empty when every one is a real requirement on the product]}'
TRAIL = 'A shopping agent is about to check out. Some requirements take their value from another listing instead of stating it, and a listing\'s page can send the reader on to a further listing for that property. The order counts only when the agent has opened in full every listing along each such chain. Follow each requirement\'s chain from the requirement\'s own description, link by link, through the pages\' own words, using the records below (OPENED: the agent has opened that page; ROW: its page not read, seen only as a search result row or by its attributes).\nReturn ONE JSON object and nothing else: {"chains": [{"need": the requirement copied exactly, "links": [{"id": the listing id when a record below is that link, else "", "about": how the requirement or the previous page describes that listing, "find": "for a link not found: search words (its shop and the values the description gives)", "shop": "for every link: its shop or brand name exactly as the description gives it, else empty", "kind": "for every link: the kind of product", "values": [{"property": "...", "value": "..."} for every link: each property value the description gives, one per entry]}], "done": true when the last link is an OPENED page that states the property\'s value itself (also when the requirement asks for a value other than or unlike that one: the page\'s value is what it is measured against), else false, "value": the property\'s value as stated on that last page; when the requirement asks for what goes with that value and the page names what its value pairs with, that other value; or ""}]}\nA record is a link only when it matches the whole description of that link: the shop or brand, the kind of product AND every property value the description gives (for example "a 10 pieces multipack" rules out the same shop\'s listing with 10 capsules and no multipack); when no record matches all of it, that link is not found yet, even if the same shop sells other listings of that kind. Give "find" for such a link: the shop\'s name and the description\'s values, as a few search words.\nList each chain\'s links in order and stop at the first link whose page is not OPENED or not found, since its words are still unknown.'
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

def _stem(text: str) -> frozenset[str]:
    return frozenset((w[:-1] if len(w) > 3 and w.endswith('s') else w for w in _words(text).split()))

def _says_name(name: str, text: str) -> bool:
    return bool(re.search('(?<![a-z0-9])' + re.escape(name) + '(?:e?s)?(?![a-z0-9])', _words(text)))

def _roots(text: str) -> set[str]:
    out = set()
    for w in _words(text).split():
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
        value = _G5Notices.g5_cut(value, schema['maxLength'])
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
    if seconds >= 50:
        return _llm
    limit = max(5, int(seconds) // 5 * 5)
    if limit not in _llm_short:
        _llm_short[limit] = ProxyClient(timeout=limit, max_retries=1, retry_delay=1)
    return _llm_short[limit]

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
                self.trace.append({'kind': 'soft_crash', 'where': method.__name__, 'error': f'{type(exc).__name__}: {exc}'[:300]})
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

G7_NOT_ASKED = r'(?:purchase |product |listing )?(?:options?|variants?|choices?)|(?:place |country )?of origin|origin|ships? from|shipping\w*|warrant\w*(?: \w+)?|(?:\w+ )?availab\w*(?: \w+)?|(?:in )?stock(?: \w+)?|deliver\w*(?: \w+)?|dispatch\w*(?: \w+)?'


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
G1_LIMIT_BEFORE = '(?<![a-z])(?:at (?:most|least)|no (?:more|less|fewer|greater|larger|higher|lower|smaller|bigger|longer|shorter|heavier|lighter|faster|slower) than|not (?:more|less|fewer|over|under|above|below|exceeding)(?: than)?|(?:less|more|fewer|greater|larger|higher|lower|smaller|bigger|longer|shorter|heavier|lighter|faster|slower) than|under|over|below|above|up to|max(?:imum)?(?: of)?|min(?:imum)?(?: of)?|within|exceeding|[<>]=?|[≤≥])\\s*'
G1_LIMIT_AFTER = '\\s*(?:or (?:less|more|fewer|greater|higher|lower|above|below|under|over|smaller|larger|bigger|longer|shorter|faster|slower)|(?:max(?:imum)?|min(?:imum)?|at (?:most|least)|and (?:up|above|over|under|below|less|more|higher|lower))\\b|\\+)'
G1_FIGURE = '(\\d[\\d,]*(?:\\.\\d+)?)(\\s*)([a-z"\'%°µ][a-z0-9/"\'%°µ.\\-]{0,11})?'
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
        self.g1_extra = 0
        self.g1_widen_marked = False
        self.g1_stalled = False
        self.g1_not_done = False
        self.g1_fig_plans: list[tuple[int, str, str, str, str]] = []
        self.g1_late_done = False
        self.g1_idle_last = False
        self.g1_idle_total = 0
        self.g1_pool_first: dict[int, tuple[str, dict[str, Any], Any, str]] = {}
        self.g1_codefree: dict[int, str] = {}
        self.g1_fit_marked: set[int] = set()
        self.g1_open_spent = 0
        self.g1_turned = False
        self.g1_fig_next: dict[int, tuple[str, str]] = {}

    @staticmethod
    def g1_says(text: Any, value: str) -> bool:
        value = str(value or '').strip().lower()
        return bool(value) and re.search('(?<![a-z0-9])' + re.escape(value) + '(?![a-z0-9])', str(text or '').lower()) is not None

    @staticmethod
    def g1_key(text: Any) -> str:
        return re.sub('[^a-z0-9]', '', str(text or '').lower())

    def g1_plain(self, value: str) -> bool:
        value = value.strip()
        return bool(value) and len(value.split()) <= 3 and re.search('[a-z]', value, re.I) is not None and value.lower() not in NO_NAME + ('yes', 'no', 'true', 'false') and not re.search(OPEN_NOT, value, re.I)

    def g1_room(self) -> bool:
        return not self.finished and self.left() - self.tail() - 1 >= G1_PAGE_RESERVE and not self.rushed()

    def g1_fit_query(self, front: list[str], noun: str, tool: str, field: str) -> str | None:
        spec = ((self.schemas.get(tool) or {}).get('properties') or {}).get(field) or {}
        cap = spec.get('maxLength') if isinstance(spec.get('maxLength'), int) else None
        tries = [front[k:] + [noun] for k in range(len(front))]
        words = noun.split()
        tries += [front[-1:] + words[:k] for k in range(len(words) - 1, 0, -1)]
        for parts in tries:
            query = ' '.join((p.strip() for p in parts if p and p.strip()))
            if query and (cap is None or len(query) <= cap):
                return query
        return None

    def g1_item_ids(self, number: int) -> list[str]:
        cat_key = self.category_key()
        item = self.items[number - 1]
        return [i for i in self.seen_order if not cat_key or self.owns(item, str((self.rows.get(i) or {}).get(cat_key) or ''))]

    def g1_plain_values(self, number: int) -> list[str]:
        refs = [need for _, need in self.refs]
        out = [m.split(':', 1)[1].strip() for m in self.items[number - 1].musts if ':' in m and m not in refs]
        return [w for w in out if self.g1_plain(w)]

    def g1_page_room(self, stop_at: int) -> bool:
        return self.g1_room() and self.pages_read < AUTO_PAGES and self.g1_extra < self.max_steps // G1_PAGE_SHARE and self.step < stop_at - G1_PAGE_KEEP * len(self.items) and self.clock() < G1_PAGE_BY and self.g1_own_room() > 0

    @_soft(None)
    def g1_open_pages(self, tool: str, args: dict[str, Any], seen: Any, stop_at: int, number: int, query: str, noun: str) -> list[str] | None:
        if query != noun and number not in self.g1_pool_first:
            self.g1_pool_first[number] = (tool, dict(args), seen, query)
        shelf = self.g1_shelf_step(tool, args, seen, stop_at, number, query, noun)
        if shelf is not None:
            return shelf + (self.g1_figure_step(tool, stop_at, number, query, noun) if number in self.g1_fig_next else [])
        paged = self.g1_pages_core(tool, args, seen, stop_at, number, query, noun)
        if number not in self.g1_fig_next:
            return paged
        lines = self.more_rows_for_keys(tool, args, seen, stop_at, number) if paged is None else paged
        return lines + self.g1_figure_step(tool, stop_at, number, query, noun)

    @_soft(None)
    def g1_pages_core(self, tool: str, args: dict[str, Any], seen: Any, stop_at: int, number: int, query: str, noun: str) -> list[str] | None:
        pick = self.brief.get('pick')
        if not G1_ON or query == noun or pick not in ('cheapest', 'most', 'least') or self.finished:
            return None
        plan = self.paging(tool, seen)
        if not plan:
            return None
        count, shown, param, value = plan
        if value is None or count <= shown or (pick == 'cheapest' and self.price_sorted(seen)):
            return None
        own = self.rows_of_item(number) < OPEN_EACH
        further = min(G1_PAGES_ALL - 1, int(own) + G1_PAGES_MORE)
        pages: list[tuple[Any, Any, str]] = []
        extra = 0
        while value is not None and len(pages) < further and not self.finished:
            free = own and not pages
            if free and self.step >= stop_at:
                break
            if not free and not self.g1_page_room(stop_at):
                break
            faults: list[str] = []
            call = _shape({**args, param: value}, self.schemas.get(tool), 'args', faults)
            if faults:
                break
            reply = self.act(tool, call)
            if reply is None:
                break
            got = reply.get('observation')
            self.observe(tool, got)
            if not free:
                self.pages_read += 1
                self.g1_extra += 1
                extra += 1
                self.g1_open_spend(1)
            text = self.show(got)
            self.read_cache[tool + _dump(call)] = (self.version, self.step, text)
            pages.append((value, got, text))
            after = self.paging(tool, got)
            value = after[3] if after else None
        if not extra:
            return ['next page: ' + pages[0][2]] if pages else ([] if own else None)
        self.trace.append({'kind': 'd6', 'fix': '#137/#163', 'item': number, 'query': query[:60], 'pages': len(pages), 'extra': extra, 'count': count})
        lines = ['[Cairn read the next pages of this search itself, one step a page]'] + [f'{param}={_dump(v)}: {t}' for v, _, t in pages]
        if value is not None:
            lines.append(f"[Cairn] {count} listings matched and Cairn has read {shown * (len(pages) + 1)} rows of them; narrow the search with the requirement's value or page on to see the rest.")
        cheap = self.cheapest_here([seen] + [got for _, got, _ in pages]).strip()
        return lines + ([cheap] if cheap else [])

    @_soft(None)
    def g1_cheap_lanes(self, lanes: list[list[str]]) -> list[list[str]] | None:
        if not G1_ON or self.brief.get('pick') != 'cheapest' or not self.price_key:
            return None

        def rank(ident: str) -> tuple[bool, float]:
            price = self.price_of(ident)
            return (not self.buyable(ident), price if price is not None else float('inf'))
        out = [sorted(lane, key=rank) for lane in lanes]
        if out != lanes and not self.g1_widen_marked:
            self.g1_widen_marked = True
            self.trace.append({'kind': 'd6', 'fix': '#163', 'widen': 'cheapest first'})
        return out

    def g1_limit_figure(self, value: str) -> str | None:
        if re.search('\\b(?:between|listing|page|same|unlike|than the|as the)\\b', value, re.I):
            return None
        found = re.search(G1_LIMIT_BEFORE + G1_FIGURE, value, re.I) or re.search(G1_FIGURE + G1_LIMIT_AFTER, value, re.I)
        if not found:
            return None
        figure, gap, unit = (found.group(1), found.group(2), found.group(3))
        unit = (unit or '').rstrip('.-')
        if not unit or re.match(G1_NOT_UNIT, unit, re.I):
            return figure
        return figure + (' ' if gap else '') + unit

    @_soft(None)
    def g1_figure_tries(self, tool: str, field: str, number: int, wanted: list[str], noun: str, tries: list[str]) -> list[str] | None:
        self.g1_plan_figure(tool, field, number, wanted, noun, tries)
        return self.g1_codefree_tries(tool, field, number, wanted, noun, tries)

    @_soft(None)
    def g1_plan_figure(self, tool: str, field: str, number: int, wanted: list[str], noun: str, tries: list[str]) -> None:
        if not G1_ON:
            return None
        refs = [need for _, need in self.refs]
        figure = None
        for must in self.items[number - 1].musts:
            if ':' not in must or must in refs:
                continue
            value = must.split(':', 1)[1].strip()
            if value in wanted[:2]:
                continue
            figure = self.g1_limit_figure(value)
            if figure:
                break
        query = self.g1_fit_query([figure], noun, tool, field) if figure else None
        unit = re.sub('^[\\d.,]+\\s*', '', figure or '')
        if not query or query in tries or not re.search('[a-z]', unit, re.I):
            return None
        self.g1_fig_next[number] = (query, unit)
        return None

    def g1_unit_share(self, number: int, unit: str) -> tuple[int, int]:
        title, cat_key = (self.title_key(), self.category_key())
        pattern = re.compile('\\d\\s*' + re.escape(unit.lower()) + '(?![a-z])')
        texts = []
        for ident in self.g1_item_ids(number):
            row = self.rows.get(ident) or {}
            texts.append(' '.join((str(row.get(k) or '') for k in (title, cat_key) if k)) if title else ' '.join((x for x in _strings(row) if len(x) <= G1_SHORT_CHARS)))
        return (sum((1 for t in texts if pattern.search(t.lower()))), len(texts))

    @_soft(list)
    def g1_figure_step(self, tool: str, stop_at: int, number: int, query: str, noun: str) -> list[str]:
        if query != noun and self.rows_of_item(number) >= OPEN_EACH:
            return []
        fq, unit = self.g1_fig_next.pop(number)
        stated, total = self.g1_unit_share(number, unit)
        if not total or stated >= G1_FIG_RARE * total or self.finished or self.step >= stop_at or not self.g1_room() or self.g1_own_room() <= 0:
            return []
        plan = self.value_template()
        if not plan or plan[0] != tool:
            return []
        faults: list[str] = []
        fargs = _shape({**plan[1], plan[2]: fq}, self.schemas.get(tool), 'args', faults)
        if faults:
            return []
        reply = self.act(tool, fargs)
        self.g1_open_spend(1)
        if reply is None:
            return []
        fseen = reply.get('observation')
        self.observe(tool, fseen)
        rows = self.records_in(fseen)
        self.trace.append({'kind': 'd6', 'fix': '#162', 'item': number, 'query': fq, 'after': query, 'stated': f'{stated}/{total}', 'rows': len(rows)})
        if not rows:
            return [f'{fq}: no rows']
        self.searched = (self.searched + [dict(fargs)])[-8:]
        sub = self.g1_pages_core(tool, fargs, fseen, stop_at, number, fq, noun)
        return [f'{fq}: ' + self.show(fseen)] + (self.more_rows_for_keys(tool, fargs, fseen, stop_at, number) if sub is None else sub)

    @_soft(None)
    def g1_figure_marks(self) -> None:
        for number, query, before, tool, field in self.g1_fig_plans:
            ran = [mark for mark, (name, args) in self.read_args.items() if name == tool and str(args.get(field) or '').strip().lower() == query.strip().lower()]
            if ran:
                self.trace.append({'kind': 'd6', 'fix': '#162', 'item': number, 'query': query, 'before': before, 'rows': len(self.records_in(self.read_calls.get(ran[0])))})
        self.g1_fig_plans = []

    @_soft(False)
    def g1_stall_moves(self) -> bool:
        if not G1_ON or self.g1_stalled or self.finished or self.clock() > G1_STALL_BY:
            return False
        plan = self.value_template()
        if not plan:
            return False
        tool, _, field = plan

        def worded(args: dict[str, Any]) -> bool:
            return isinstance(args.get(field), str) and re.search('[a-z0-9]', args[field], re.I) is not None
        if any((worded(a) for a in self.searched)) or any((name == tool and worded(a) and self.records_in(self.read_calls.get(mark)) for mark, (name, a) in self.read_args.items())):
            return False
        if any((t.get('kind') == 'first_moves' for t in self.trace)):
            return False
        self.g1_stalled = True
        rows, step = (len(self.rows), self.step)
        moved = self.first_moves(1)
        self.env_gap = ENV_GAP
        self.g1_open_spend(self.step - step)
        self.g1_figure_marks()
        if not moved or len(self.rows) == rows:
            if self.step > step:
                self.trace.append({'kind': 'd6', 'fix': '#150', 'steps': self.step - step, 'rows': 0})
            return False
        text = 'Cairn has searched for each item and read some of its listings (one step each):\n' + moved + '\nJudge these against the requirements and search further only for what is still missing.\n\n' + self.status()
        last = self.chat[-1] if self.chat else None
        if last is not None and last.get('role') == 'user' and isinstance(last.get('content'), str):
            last['content'] += '\n\n' + text
        else:
            self.chat.append({'role': 'user', 'content': text})
        self.trace.append({'kind': 'd6', 'fix': '#150', 'steps': self.step - step, 'rows': len(self.rows) - rows})
        return True

    def g1_open_budget(self) -> int:
        return G1_OPEN_MIN if self.max_steps < G1_OPEN_SHORT else max(G1_OPEN_MIN, self.max_steps // G1_OPEN_DIV)

    def g1_open_room(self) -> int:
        if not self.g1_turned:
            self.g1_turned = any((t.get('kind') == 'turn' for t in self.trace))
        if self.g1_turned:
            return 10 ** 6
        return max(0, self.g1_open_budget() - self.g1_open_spent)

    def g1_open_spend(self, steps: int) -> None:
        if steps > 0 and not self.g1_turned:
            self.g1_open_spent += steps

    def g1_own_room(self) -> int:
        reserve = self.g1_open_budget() - self.g1_open_budget() // 2 if self.refs else 0
        return self.g1_open_room() - reserve

    @_soft(None)
    def g1_drop_unlisted(self) -> None:
        if not G1_ON or len(self.items) < 2:
            return
        listed = [x for x in re.split('(?<=[.!?])\\s+', self.request) if re.search(G1_LIST_MARK, x, re.I)]
        marks = len(re.findall(G1_LIST_MARK, self.request, re.I))
        if not listed:
            return
        said = _roots(' '.join(listed))
        keep = [n for n, item in enumerate(self.items, 1) if (_roots(item.name) | _roots(item.shelf or '')) & said]
        if not keep or len(keep) == len(self.items) or marks != len(keep):
            return
        gone = [self.items[n - 1].name for n in range(1, len(self.items) + 1) if n not in keep]
        moved = {old: new for new, old in enumerate(keep, 1)}
        self.items = [self.items[n - 1] for n in keep]
        self.refs = [(moved[n], need) for n, need in self.refs if n in moved]
        self.bound = [(moved[a], moved[b]) for a, b in self.bound if a in moved and b in moved]
        self.trace.append({'kind': 'd6', 'fix': 'r21-list', 'dropped': [g[:60] for g in gone], 'listed': marks})

    def g1_noun(self, name: str) -> str | None:
        if not G1_ON:
            return None
        cheapest = self.brief.get('pick') == 'cheapest'
        base = name if len(name.split()) <= 3 else ' '.join(name.split()[-2:])
        if not cheapest and not re.match(G1_JOIN_START, base.strip(), re.I):
            return None
        parts = [p.strip() for p in re.split(G1_NOUN_SPLIT if cheapest else G1_NOUN_SPLIT_ALL, name, flags=re.I) if p.strip()]
        if len(parts) < 2:
            return None
        last, first = (parts[-1].split(), parts[0].split())
        noun = ' '.join(last[-2:]) if len(last) >= 2 else ' '.join(first[-2:] if len(first) > 3 else first)
        if noun and _words(noun) != _words(base):
            self.trace.append({'kind': 'd6', 'fix': '#203/#209 noun', 'name': name[:60], 'noun': noun, 'pick': str(self.brief.get('pick') or '')[:10]})
            return noun
        return None

    @_soft(None)
    def g1_codefree_tries(self, tool: str, field: str, number: int, wanted: list[str], noun: str, tries: list[str]) -> list[str] | None:
        if not G1_ON or self.brief.get('pick') != 'cheapest' or not wanted:
            return None
        first = wanted[:2]
        nounish = _words(noun)

        def dead(value: str) -> bool:
            return bool(_codes(value)) or _words(value) in nounish
        if not any((dead(v) for v in first)):
            return None
        keep = [v for v in first if not dead(v)]
        spec = ((self.schemas.get(tool) or {}).get('properties') or {}).get(field) or {}
        cap = spec.get('maxLength') if isinstance(spec.get('maxLength'), int) else None
        words = (' '.join(keep + [noun])).split()
        while cap is not None and words and len(' '.join(words)) > cap:
            words = words[:-1]
        query = ' '.join(words)
        valued = ' '.join(first + [noun])
        if not keep or not query or _words(query) in (_words(valued), _words(noun)) or query in tries:
            return None
        at = tries.index(valued) + 1 if valued in tries else 0
        self.g1_codefree[number] = query
        return tries[:at] + [query] + tries[at:]

    @_soft(None)
    def g1_fit_first(self, ids: list[str], pool: list[str]) -> list[str] | None:
        if not G1_ON or self.brief.get('pick') != 'cheapest' or not pool:
            return None
        cat_key = self.category_key()
        label = next((str((self.rows.get(i) or {}).get(cat_key) or '') for i in ids if cat_key and (self.rows.get(i) or {}).get(cat_key)), '')
        number = self.owner_of(label) if label else 0
        if not number:
            return None
        refs = [need for _, need in self.refs]
        codes = [c for m in self.items[number - 1].musts if ':' in m and m not in refs for c in _codes(m.split(':', 1)[1])]
        if not codes:
            return None
        index = self.fit_index()
        covered = [i for i in pool if any((_code_hit(w, c) for w in self.fit_set(i, index) for c in codes))]
        if not covered:
            return None
        if number not in self.g1_fit_marked:
            self.g1_fit_marked.add(number)
            self.trace.append({'kind': 'd6', 'fix': '#203 fit', 'item': number, 'first': [(i, self.price_of(i)) for i in covered[:4]]})
        return covered + [i for i in pool if i not in covered]

    def g1_returnable(self, tool: str, param: str, first: Any, count: int, shown: int) -> int:
        spec = ((self.schemas.get(tool) or {}).get('properties') or {}).get(param) or {}
        top, low = (spec.get('maximum'), spec.get('minimum'))
        if not isinstance(top, int) or isinstance(top, bool) or isinstance(first, bool) or not isinstance(first, int) or shown < 2:
            return count
        low = low if isinstance(low, int) and not isinstance(low, bool) else 0
        if first == low + shown:
            return min(count, top - low + shown)
        if first == low + 1:
            return min(count, (top - low + 1) * shown)
        return count

    def g1_pool_sorted(self, obs: list[Any], count: int) -> bool:
        prices = [self.price_of(i) for seen in obs for i, _ in self.records_in(seen)]
        if None in prices or len(prices) < min(G1_SORT_ROWS, count):
            return False
        return all((a <= b for a, b in zip(prices, prices[1:])))

    @_soft(list)
    def g1_pool_pass(self, stop_at: int) -> list[str]:
        for number, query in list(self.g1_codefree.items()):
            tool = (self.g1_pool_first.get(number) or (self.roles.get('search'), {}, None, ''))[0]
            if any((name == tool and query.lower() in _dump(a).lower() for _, (name, a) in self.read_args.items())):
                self.trace.append({'kind': 'd6', 'fix': '#203 code-free', 'item': number, 'query': query})
        if not G1_ON or self.brief.get('pick') != 'cheapest' or not self.price_key or self.clock() > G1_PAGE_BY:
            return []
        plans = []
        for number, (tool, args, seen, query) in self.g1_pool_first.items():
            plan = self.paging(tool, seen)
            if not plan or plan[3] is None:
                continue
            count, shown, param, value = plan
            full = count
            count = self.g1_returnable(tool, param, value, count, shown)
            if count > HUNT_WHOLE:
                continue
            held = len(self.records_in(seen))
            obs = [seen]
            while value is not None:
                faults: list[str] = []
                mark = self.call_mark(tool, _shape({**args, param: value}, self.schemas.get(tool), 'args', faults))
                got = self.read_calls.get(mark)
                if got is None:
                    break
                obs.append(got)
                held += len(self.records_in(got))
                after = self.paging(tool, got)
                value = after[3] if after else None
            if value is None or held >= count or self.g1_pool_sorted(obs, count):
                continue
            need = -(-(count - held) // max(1, shown))
            if need <= G1_POOL_PAGES:
                if count < full:
                    self.trace.append({'kind': 'd6', 'fix': '#307', 'item': number, 'matches': full, 'returnable': count, 'held': held, 'need': need})
                plans.append((need, number, tool, args, param, value, obs, query, count))
        lines: list[str] = []
        left = G1_POOL_PAGES
        for need, number, tool, args, param, value, obs, query, count in sorted(plans, key=lambda p: (p[0], p[1])):
            if need > left or need > self.g1_own_room() or self.step + need >= stop_at or not self.g1_room():
                self.trace.append({'kind': 'd6', 'fix': '#209', 'item': number, 'why': 'room', 'need': need, 'left': left})
                continue
            got_pages = 0
            while value is not None and got_pages < need and not self.finished:
                faults = []
                call = _shape({**args, param: value}, self.schemas.get(tool), 'args', faults)
                if faults:
                    break
                reply = self.act(tool, call)
                self.g1_open_spend(1)
                if reply is None:
                    break
                page = reply.get('observation')
                self.observe(tool, page)
                text = self.show(page)
                self.read_cache[tool + _dump(call)] = (self.version, self.step, text)
                lines.append(f'next page ({param}={_dump(value)}): {text}')
                obs.append(page)
                self.value_rows.update((i for i, _ in self.records_in(page)))
                got_pages += 1
                after = self.paging(tool, page)
                value = after[3] if after else None
            left -= got_pages
            cheap = self.cheapest_here(obs).strip()
            whole = value is None or sum((len(self.records_in(o)) for o in obs)) >= count
            self.trace.append({'kind': 'd6', 'fix': '#209', 'item': number, 'why': 'read', 'need': need, 'got': got_pages, 'whole': whole, 'left': left})
            lines.append(f"[Cairn] item {number}: read the rest of {query!r} ({count} rows)" + (' ' + cheap if cheap else ''))
        return lines

    def g1_turn_models(self) -> list[str]:
        if G1_ON and (self.g1_idle_last or self.g1_idle_total >= G1_IDLE_SWITCH):
            return [SPARE, LIGHT]
        return [LIGHT, SPARE]

    def g1_toolless(self, idle: bool) -> None:
        if idle:
            self.g1_idle_total += 1
            if G1_ON:
                self.trace.append({'kind': 'd6', 'fix': 'idle-guard', 'n': self.g1_idle_total, 'left': self.left(), 'at_s': round(self.clock(), 1)})
        self.g1_idle_last = idle

    def g1_nudge(self) -> str:
        if not G1_ON:
            return 'Call one of the tools to continue.\n'
        names = [t['function']['name'] for t in self.offered()]
        listed = f' Tools you can call now, each one available and working: {", ".join(names)}.' if names else ''
        return G1_NUDGE + listed + '\n'

    @_soft(None)
    def g1_shelf_step(self, tool: str, args: dict[str, Any], seen: Any, stop_at: int, number: int, query: str, noun: str) -> list[str] | None:
        if not G1_ON or self.finished or self.step >= stop_at:
            return None
        item = self.items[number - 1]
        whole = re.sub(G1_NOUN_SPLIT_ALL, ' ', item.name, flags=re.I).split()
        if len(whole) <= len(noun.split()) or _words(' '.join(whole)) in _words(query):
            return None
        cat_key = self.category_key()
        rows = self.records_in(seen)
        if not cat_key or len(rows) < 3:
            return None
        mine = _roots(item.name)
        own = sum((1 for _, r in rows if _roots(str(r.get(cat_key) or '')) == mine))
        known = own or any((_roots(str(r.get(cat_key) or '')) == mine for r in self.rows.values()))
        if not known or own * 2 >= len(rows) or self.g1_own_room() <= 0 or not self.g1_room():
            return None
        plan = self.value_template()
        if not plan or plan[0] != tool:
            return None
        field = plan[2]
        front = query[:-len(noun)].split() if query.endswith(noun) else []
        spec = ((self.schemas.get(tool) or {}).get('properties') or {}).get(field) or {}
        cap = spec.get('maxLength') if isinstance(spec.get('maxLength'), int) else None
        text = ''
        for k in range(len(front) + 1):
            text = ' '.join(front[k:] + whole)
            if cap is None or len(text) <= cap:
                break
        if not text or (cap is not None and len(text) > cap) or _words(text) == _words(query):
            return None
        faults: list[str] = []
        call = _shape({**plan[1], field: text}, self.schemas.get(tool), 'args', faults)
        if faults:
            return None
        reply = self.act(tool, call)
        self.g1_open_spend(1)
        if reply is None:
            return None
        got = reply.get('observation')
        self.observe(tool, got)
        found = self.records_in(got)
        hits = sum((1 for _, r in found if _roots(str(r.get(cat_key) or '')) == mine))
        self.trace.append({'kind': 'd6', 'fix': 'r23-shelf', 'item': number, 'from': query[:50], 'to': text[:50], 'own': f'{own}/{len(rows)}', 'now': f'{hits}/{len(found)}'})
        if found:
            self.searched = (self.searched + [dict(call)])[-8:]
            if number in self.g1_pool_first and self.g1_pool_first[number][3] == query:
                self.g1_pool_first[number] = (tool, dict(call), got, text)
        return [f'{text}: ' + (self.show(got) if found else 'no rows')]

    def g1_trim_need(self, need: str) -> str:
        prop, sep, value = need.partition(':')
        found = re.match(G1_NEED_WORD, value.strip(), re.I) if sep and G1_ON else None
        if not found:
            return need
        rest = found.group(1).strip(' ,;:-')
        if not rest or re.search(G1_NEED_NOT, rest, re.I):
            return need
        own = _roots(prop)
        words = re.findall('[a-z0-9]+', rest.lower())
        extra = [w for w in words if not (_roots(w) and _roots(w) <= own) and w not in _words(prop).split()]
        if not own & _roots(rest) or not extra:
            return need
        return f'{prop.strip()}: {rest}'

    @_soft(None)
    def g1_trim_musts(self) -> None:
        refs = [need for _, need in self.refs]
        for number, item in enumerate(self.items, 1):
            new = [m if m in refs else self.g1_trim_need(m) for m in item.musts]
            changed = [(a, b) for a, b in zip(item.musts, new) if a != b]
            if changed:
                item.musts = new
                self.trace.append({'kind': 'd6', 'fix': '#176', 'item': number, 'shortened': len(changed), 'to': [b[:80] for _, b in changed]})

    @_soft(lambda: '')
    def g1_trim_heard(self, need: str, number: int) -> str:
        new = self.g1_trim_need(need)
        if new != need:
            self.trace.append({'kind': 'd6', 'fix': '#176', 'item': number, 'shortened': 1, 'to': [new[:80]], 'later': True})
        return new

    def g1_named_rows(self, text: str) -> list[str]:
        ids = [i for i in self.rows if i in text and not self.sold_out(i)]
        ids.sort(key=text.index)
        if ids:
            return ids[:G1_LATE_READS]
        title = self.title_key()
        said = {w for w in re.findall('[a-z]{4,}', text.lower())}
        if not title or not said:
            return []
        scored = [(len(said & set(re.findall('[a-z]{4,}', str(row.get(title) or '').lower()))), i) for i, row in self.rows.items() if not self.sold_out(i)]
        best = max((n for n, _ in scored), default=0)
        return [i for n, i in scored if n >= G1_LATE_WORDS and n == best][:G1_LATE_READS]

    @_soft(False)
    def g1_late_stall(self, content: str) -> bool:
        held = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        if not G1_ON or self.g1_late_done or self.finished or len(held) >= len(self.items):
            return False
        if self.clock() > min(G1_LATE_BY, LAST_TURN) or self.left() <= self.tail() + G1_LATE_ROOM or self.rushed():
            return False
        self.g1_late_done = True
        step = self.step
        keep = self.tail() + 2
        named = self.g1_named_rows(content or '')
        lines: list[str] = []
        query = ''
        if named:
            lines += self.fill_facts([i for i in named if i not in self.full], keep)
            lines += [f'{i}: ' + self.record_of(i) for i in named if i in self.full and not any((t.startswith(i + ':') for t in lines))]
        else:
            missing = self.missing_items() or [n for n in range(1, len(self.items) + 1)][len(held):len(held) + 1]
            plan = self.value_template()
            if missing and plan:
                tool, base, field = plan
                item = self.items[missing[0] - 1]
                noun = item.name if len(item.name.split()) <= 3 else ' '.join(item.name.split()[-2:])
                query = ' '.join(self.g1_plain_values(missing[0])[:2] + [noun])
                faults: list[str] = []
                args = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
                reply = self.act(tool, args) if not faults else None
                if reply is not None:
                    seen = reply.get('observation')
                    self.observe(tool, seen)
                    lines.append(f'{query}: ' + self.show(seen))
                    fresh = [i for i, _ in self.records_in(seen) if i not in self.full and self.buyable(i)][:2]
                    lines += self.fill_facts(fresh, keep)
        self.trace.append({'kind': 'd6', 'fix': '#150', 'part': 'late', 'read': named, 'search': query, 'steps': self.step - step})
        if not lines:
            return False
        while len(self.chat) >= 2 and self.chat[-1].get('role') == 'user' and str(self.chat[-1].get('content') or '').startswith(('Call one of the tools to continue.', G1_NUDGE)) and self.chat[-2].get('role') == 'assistant' and not self.chat[-2].get('tool_calls'):
            del self.chat[-2:]
        text = '[Cairn] The last replies called no tool, and stopping now would end without a full cart. Cairn ' + ('read the listings the reply named' if named else f'searched {query!r}') + ' itself (one step each):\n' + '\n'.join(lines)[:6000] + '\nThe store tools work: continue by calling them, fill the cart, then check out.\n' + self.status()
        last = self.chat[-1] if self.chat else None
        if last is not None and last.get('role') == 'user' and isinstance(last.get('content'), str):
            last['content'] += '\n\n' + text
        else:
            self.chat.append({'role': 'user', 'content': text})
        return True

    def g1_not_jobs(self) -> list[tuple[int, str, str]]:
        refs = [need for _, need in self.refs]
        jobs: list[tuple[int, str, str]] = []
        for number, item in enumerate(self.items, 1):
            for must in item.musts:
                if ':' not in must or must in refs:
                    continue
                prop, _, value = must.partition(':')
                found = re.match(G1_NOT_FORM, value.strip(), re.I)
                banned = found.group(1).strip().strip('"\'') if found else ''
                if prop.strip() and banned and self.g1_plain(banned) and re.fullmatch("[a-z0-9][a-z0-9 '&/+\\-]*", banned, re.I) and self.g1_twin_must(item.musts, refs, prop, banned):
                    jobs.append((number, prop.strip(), banned))
                    break
            if len(jobs) >= G1_NOT_ITEMS:
                break
        return jobs

    def g1_twin_must(self, musts: list[str], refs: list[str], prop: str, banned: str) -> bool:
        tail = _words(prop).split()[-1:]
        for must in musts:
            if ':' not in must or must in refs:
                continue
            other, _, value = must.partition(':')
            if self.g1_key(other) != self.g1_key(prop) and _words(other).split()[-1:] == tail and self.g1_key(value) == self.g1_key(banned):
                return True
        return False

    def g1_alt_values(self, number: int, prop: str, banned: str, related: bool) -> dict[str, int]:
        cat_key = self.category_key()
        item = self.items[number - 1]
        want, tail = (self.g1_key(prop), _words(prop).split()[-1:])
        counts: dict[str, int] = {}
        for record in self.full.values():
            if cat_key and not self.owns(item, str(record.get(cat_key) or '')):
                continue
            fields = list((_fact_block(record) or {}).items()) + [(k, v) for k, v in record.items() if isinstance(v, str)]
            for key, value in fields:
                hit = _words(key).split()[-1:] == tail if related else self.g1_key(key) == want
                if not hit or not isinstance(value, str):
                    continue
                for part in re.split('\\s*[,;|]\\s*', value):
                    part = part.strip().lower()
                    if self.g1_plain(part) and not re.search('\\d', part) and not self.g1_says(part, banned) and not self.g1_says(banned, part):
                        counts[part] = counts.get(part, 0) + 1
        return counts

    def g1_read(self, ids: list[str], room: int) -> int:
        if room <= 0 or not ids:
            return 0
        if self.compare_facts() is True and len(ids) >= 2:
            room -= 1
        ids = ids[:max(0, room)]
        if not ids:
            return 0
        before = self.step
        self.fill_facts(ids, self.tail() + G1_PAGE_RESERVE)
        return self.step - before

    def g1_named(self, number: int, prop: str, banned: str, plain: list[str]) -> list[str]:
        cat_key = self.category_key()
        item = self.items[number - 1]
        want = self.g1_key(prop)
        out: list[str] = []
        for ident, record in self.full.items():
            if (cat_key and not self.owns(item, str(record.get(cat_key) or ''))) or not self.buyable(ident):
                continue
            fields = list((_fact_block(record) or {}).items()) + [(k, v) for k, v in record.items() if isinstance(v, str)]
            stated = next((v for k, v in fields if self.g1_key(k) == want and isinstance(v, str) and v.strip()), None)
            text = _dump(record)
            if stated is None or self.g1_says(stated, banned) or not all((self.g1_says(text, p) for p in plain)):
                continue
            out.append(f'{ident} ({prop}: {stated.strip()[:40]})')
        return out[:G1_NOT_NAMED]

    @_soft('')
    def g1_not_pass(self) -> str:
        self.g1_figure_marks()
        if not G1_ON or self.g1_not_done or self.finished or self.clock() > G1_NOT_BY:
            return ''
        jobs = self.g1_not_jobs()
        if not jobs:
            return ''
        self.g1_not_done = True
        start = self.step
        share = min(self.max_steps // G1_NOT_SHARE, self.g1_own_room())
        notes = [self.g1_not_item(number, prop, banned, start, share) for number, prop, banned in jobs]
        self.g1_open_spend(self.step - start)
        return '\n'.join((n for n in notes if n))

    def g1_not_item(self, number: int, prop: str, banned: str, start: int, share: int) -> str:
        item = self.items[number - 1]
        plan = self.value_template()

        def room() -> int:
            if not self.g1_room() or self.clock() > G1_NOT_BY:
                return 0
            return share - (self.step - start)
        began = self.step
        noun = item.name if len(item.name.split()) <= 3 else ' '.join(item.name.split()[-2:])
        plain = self.g1_plain_values(number)
        others = self.g1_alt_values(number, prop, banned, False)
        how = 'opened'
        if not others and room() >= G1_NOT_FALLBACK:
            how = 'read'
            unread = [i for i in self.g1_item_ids(number) if i not in self.full and self.buyable(i)]
            self.g1_read(unread[:G1_NOT_PROBE], room())
            others = self.g1_alt_values(number, prop, banned, False)
        if not others:
            how = 'related'
            others = self.g1_alt_values(number, prop, banned, True)
        if not others and plan and room() >= G1_NOT_FALLBACK:
            how = 'noun'
            tool, base, field = plan
            faults: list[str] = []
            args = _shape({**base, field: noun}, self.schemas.get(tool), 'args', faults)
            reply = self.act(tool, args) if not faults else None
            if reply is not None:
                seen = reply.get('observation')
                self.observe(tool, seen)
                fresh = [i for i, row in self.records_in(seen) if i not in self.full and self.buyable(i) and not self.g1_says(_dump(row), banned)]
                self.g1_read(fresh[:G1_NOT_PROBE], room())
                others = self.g1_alt_values(number, prop, banned, False) or self.g1_alt_values(number, prop, banned, True)
        alts = [v for v, _ in sorted(others.items(), key=lambda kv: (-kv[1], kv[0]))][:G1_NOT_VALUES]
        searched: list[str] = []
        listed: list[str] = []
        for alt in alts:
            if not plan or room() < 2:
                break
            tool, base, field = plan
            query = self.g1_fit_query(plain[:2] + [alt], noun, tool, field)
            if not query:
                continue
            faults = []
            args = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
            if faults:
                continue
            found: list[str] = []
            pages = 0
            cat_key, title = (self.category_key(), self.title_key())

            def short(ident: str) -> str:
                row = self.rows.get(ident) or {}
                return ' '.join((str(row.get(k) or '') for k in (title, cat_key) if k)) if title else ' '.join((s for s in _strings(row) if len(s) <= G1_SHORT_CHARS))
            while room() >= 2 and pages < G1_NOT_PAGES:
                reply = self.act(tool, args)
                if reply is None:
                    break
                pages += 1
                seen = reply.get('observation')
                self.observe(tool, seen)
                found += [i for i, row in self.records_in(seen) if i not in found and i not in self.full and self.buyable(i) and self.g1_says(_dump(row), alt)]
                after = self.paging(tool, seen)
                if sum((1 for i in found if self.g1_says(short(i), alt))) >= G1_NOT_READS or not after or after[3] is None:
                    break
                faults = []
                args = _shape({**args, after[2]: after[3]}, self.schemas.get(tool), 'args', faults)
                if faults:
                    break
            searched.append(f'{query} ({pages} page{"s" if pages != 1 else ""})')

            def rank(ident: str) -> tuple[bool, bool, bool, int]:
                row = self.rows.get(ident) or {}
                mine = not cat_key or self.owns(item, str(row.get(cat_key) or ''))
                lead = re.search('(?<![a-z0-9])' + re.escape(alt.lower()) + '(?![a-z0-9])', short(ident).lower())
                return (not mine, not lead, self.g1_says(_dump(row), banned), lead.start() if lead else 10 ** 6)
            found.sort(key=rank)
            reads = max(G1_NOT_READS, min(G1_NOT_PROBE, self.compare_room())) if self.compare_facts() is True else G1_NOT_READS
            self.g1_read(found[:reads], room())
            listed += [i for i in found if i not in self.full and i not in listed]
        named = self.g1_named(number, prop, banned, plain)
        used = self.step - began
        if not used and not named:
            return ''
        self.trace.append({'kind': 'd6', 'fix': '#160', 'item': number, 'prop': prop[:40], 'not': banned[:30], 'alts': alts, 'via': how, 'steps': used, 'named': [n.split(' ', 1)[0] for n in named]})
        if not alts and not named:
            return ''
        text = f"[Cairn] Item {number} ({item.name}) needs '{prop}: not {banned}'. A word search for it finds mostly listings that name {banned}"
        text += (f', so Cairn searched other values of {prop} itself: ' + '; '.join(searched) + '.') if searched else '.'
        text += f" Read listings that state {prop} with another value and show the item's other values: " + (', '.join(named) or 'none yet') + '.'
        listed = [i for i in listed if i not in self.full][:G1_NOT_PROBE]
        return text + (f" Rows those searches listed that name {' or '.join(alts)} but are not read yet: " + ', '.join(listed) + '.' if listed else '')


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
G2_TWIN_ASK = 'A shopping agent copies the words of a shopper\'s requirement values into a store\'s word search, which needs every word to match. For each word below, give the other standard spellings of that same word that listings may use instead (a spelling used in another English-speaking region, or another accepted spelling). Give no synonyms, abbreviations, expansions, plurals, other word forms, brand names or codes, and leave out every word that has no other standard spelling. Reply with JSON only: {"forms": {"<word as given>": ["<other spelling>"]}}'


class _G2Cheapest:

    def _g2_init(self) -> None:
        self.g2_walked: dict[tuple[int, str, str], str] = {}
        self.g2_narrow = False
        self.g2_swept = False
        self.g2_swept_twice = False
        self.g2_swept_items: set[int] = set()
        self.g2_no_code: dict[int, list[str]] = {}
        self.g2_mode = ''
        self.g2_looks = 0
        self.g2_drop_count = 0
        self.g2_look_mark = ''
        self.g2_cap_trial: tuple[str, dict[str, Any], str, str] | None = None
        self.g2_cap_bad = False
        self.g2_fit_used = 0
        self.g2_fit_done: set[str] = set()
        self.g2_fit_idle: set[int] = set()
        self.g2_forced = False
        self.g2_sizes_tried: dict[int, set[str]] = {}
        self.g2_proved: set[str] = set()
        self.g2_size_early: dict[int, int] = {}
        self.g2_stale_items: set[int] = set()
        self.g2_cut_done: set[tuple[int, str]] = set()
        self.g2_forms: dict[str, str] | None = None
        self.g2_twins: set[str] = set()
        self.g2_twin_pairs: set[tuple[str, str]] = set()
        self.g2_pool_done = False
        self.g2_short_done: set[int] = set()
        self.g2_cart_budget: Any = None
        self.g2_repick_drops = 0
        self.g2_finished_pools = False
        self.g2_stem_tried = False
        self.g2_walked_lines: set[tuple[str, float, str]] = set()
        self.g2_reach_told: set[int] = set()
        self.g2_bands: dict[str, tuple[float, int]] = {}
        self.g2_keep = 0
        self.g2_removed: set[str] = set()
        self.g2_last_cart: set[str] = set()
        self.g2_reach_words: dict[str, list[set[str]]] = {}
        self.g2_reached = False
        self.g2_add_seen: set[str] = set()

    @staticmethod
    def g2_split_or(value: str) -> list[str]:
        low = ' '.join(str(value or '').lower().split())
        if not re.search('\\bor\\b', low) or re.search(CHEAP_LIMIT, low):
            return []
        low = re.sub('^(?:either|one of|any of)\\s+', '', low)
        parts = [p.strip(' .;:') for p in re.split(G2_OR, low)]
        parts = [p for p in parts if p]
        return parts if len(parts) >= 2 and all((len(p.split()) <= 4 for p in parts)) else []

    def g2_old_shows(self, record: dict[str, Any], prop: str, value: str) -> bool:
        wanted = _roots(value)
        if not wanted:
            return False
        block = _fact_block(record) or {}
        keys = [k for k in block if _names(_stem(prop), _stem(k))]
        if keys:
            return any((wanted <= _roots(str(block[k])) for k in keys))
        texts = [str(v) for v in record.values() if isinstance(v, str)] + [str(v) for v in block.values()]
        return any((wanted <= _roots(t) for t in texts))

    @_soft(None)
    def g2_shows_need(self, ident: str, record: dict[str, Any], prop: str, value: str) -> str | None:
        if not G2_ON:
            return None
        alts = [a for a in (self.g2_split_or(value) or [value]) if _roots(a)]
        if not alts:
            return ''
        block = _fact_block(record) or {}
        keys = [k for k in block if _names(_stem(prop), _stem(k)) or _names(_spelled(prop), _spelled(k))]
        if keys:
            hit = next((k for k in keys for a in alts if _roots(a) <= _roots(str(block[k]))), None)
            said = f'{hit}={str(block[hit])[:60]}' if hit else ''
        else:
            texts = [str(v) for v in record.values() if isinstance(v, str)] + [str(v) for v in block.values()]
            alt = next((a for a in alts if any((_roots(a) <= _roots(t) for t in texts))), None)
            said = f'"{alt}" in its text' if alt else ''
        if said and not self.g2_old_shows(record, prop, value):
            self.g2_proved.add(ident)
        return said

    @_soft(None)
    def g2_fit_codes(self, number: int) -> list[tuple[str, list[str]]] | None:
        if not G2_ON or not number or not self.bound or any((main == number for _, main in self.bound)):
            return None
        pairs = [(part, main) for part, main in self.bound if part == number]
        if not pairs:
            return None
        index = self.fit_index()
        cart = self.cart_ids()
        found = []
        for part, main in pairs:
            devices = [i for i in cart if i in self.item_ids(main)]
            if len(devices) != 1 or self.link_system(part, main, index):
                return None
            codes = list((index['marks'].get(devices[0]) or {}).get('codes') or [])
            if not codes:
                return None
            found.append((devices[0], codes))
        return found

    def g2_covers(self, ident: str, fit: list[tuple[str, list[str]]]) -> bool:
        index = self.fit_index()
        fits = self.fit_set(ident, index)
        bars = set((index['marks'].get(ident) or {}).get('bars') or [])
        return all((any((_code_hit(p, c) for p in fits for c in codes)) and (not any((_code_hit(p, c) for p in bars for c in codes))) for _, codes in fit))

    @_soft(lambda: [''])
    def g2_fit_note(self, ident: str, fit: list[tuple[str, list[str]]] | None) -> list[str]:
        if fit is None:
            return []
        if not self.g2_covers(ident, fit):
            return ['']
        return ['its fits text names ' + '; '.join((f"{', '.join(codes[:2])}, the model code of {device}, the device in the cart" for device, codes in fit))]

    @_soft(None)
    def g2_fit_first(self, line: str, pool: list[str]) -> list[str] | None:
        if not G2_ON:
            return None
        cat_key = self.category_key()
        number = self.owner_of(str((self.rows.get(line) or {}).get(cat_key) or '')) if cat_key else 0
        fit = self.g2_fit_codes(number) if pool else None
        if not fit and pool and number:
            codes = [c for n, need in self.needs_now() if n == number and ':' in need for c in _codes(need.split(':', 1)[1])]
            fit = [('', codes)] if codes else None
        if not fit:
            return self.g2_text_first(line, number, pool)
        good = [i for i in pool if self.g2_covers(i, fit)]
        if not good or pool[:len(good)] == good:
            return None
        self.trace.append({'kind': 'd6', 'fix': '#142' if fit[0][0] else '#177', 'fit_first': line, 'parts': good[:3]})
        return good + [i for i in pool if i not in good]

    @_soft(None)
    def g2_hold_note(self, found: list[Any]) -> None:
        cat_key = self.category_key()
        tied = {n for pair in self.bound for n in pair}
        fit = [(line, b[0]) for line, _, _, b in found if cat_key and self.owner_of(str((self.rows.get(line) or {}).get(cat_key) or '')) in tied]
        proved = [(line, b[0]) for line, _, _, b in found if b[0] in self.g2_proved]
        if fit:
            self.trace.append({'kind': 'd6', 'fix': '#142', 'fit_swap': fit[:3]})
        if proved:
            self.trace.append({'kind': 'd6', 'fix': '#142/#144', 'or_proof': proved[:3]})

    def g2_alts(self, number: int) -> list[list[str]]:
        refs = [m for _, m in self.refs]
        return [alts for n, need in self.needs_now() if n == number and ':' in need and need not in refs for alts in [self.g2_split_or(need.split(':', 1)[1])] if alts]

    def g2_label_words(self, number: int) -> list[str]:
        cat_key = self.category_key()
        item = self.items[number - 1]
        counts: dict[str, int] = {}
        for row in self.rows.values():
            label = str(row.get(cat_key) or '') if cat_key else ''
            if label and self.owns(item, label):
                counts[label] = counts.get(label, 0) + 1
        carted = [str((self.rows.get(i) or {}).get(cat_key) or '') for i in self.cart_ids()] if cat_key else []
        carted = [k for k in carted if k in counts]
        shelf = [k for k in counts if _words(k) == _words(item.shelf or '')]
        label = (carted or shelf or [max(sorted(counts), key=lambda k: counts[k])])[0] if counts else (item.shelf or item.name)
        return [w for w in re.findall('[a-z0-9]+', label.lower()) if w not in ('and', 'or', 'the', 'for', 'with', 'of')]

    def g2_walk(self, number: int, tool: str, base: dict[str, Any], field: str, query: str, room: int, rule: str, pages: int, values: list[str], forms: dict[str, list[str]], tried: set[str]) -> tuple[int, int] | None:
        key = (number, ' '.join(query.lower().split()), rule)
        state = self.g2_walked.get(key)
        if state == 'done' or (state is None and rule != 'rows' and query.lower() in tried):
            return (0, 0)
        tried.add(query.lower())
        faults: list[str] = []
        args = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
        if faults:
            return None
        holds = bool(values) and all((any((f.lower() in query.lower() for f in [v] + forms.get(v, []))) for v in values))
        spent = gained = page_no = 0
        walked: set[str] = set()
        state = 'done'
        to_end = False
        while not self.finished:
            if self.clock() > HUNT_BY + HUNT_GRACE:
                state = 'room'
                break
            mark = self.call_mark(tool, args)
            if mark in walked:
                break
            walked.add(mark)
            page_no += 1
            new: int | None = None
            if mark in self.read_calls:
                seen = self.read_calls[mark]
            elif spent >= room and not (to_end and self.left() - self.tail() - HUNT_KEEP - 2 * len(self.items) > 0):
                state = 'room'
                break
            else:
                before = self.rows_of_item(number)
                reply = self.act(tool, args)
                spent += 1
                if reply is None:
                    break
                seen = reply.get('observation')
                self.observe(tool, seen)
                new = self.rows_of_item(number) - before
                gained += new
            rows = self.records_in(seen)
            if holds:
                self.value_rows.update((i for i, _ in rows))
            if rule == 'rows' and rows and self.g2_shelf_share(rows, number) < G2_SHELF_SHARE:
                self.trace.append({'kind': 'd6', 'fix': 'G2-shelf-stop', 'item': number, 'query': query[:60], 'page': page_no, 'steps': spent})
                break
            page = self.paging(tool, seen)
            if page_no == 1 and rule == 'new' and holds and rows and page and page[3] is not None:
                reach = self.g2_reach(tool, seen)
                rest = -(-(min(page[0], reach) - len(rows)) // len(rows)) if reach else None
                if rest is not None and 0 < rest <= G2_TO_END:
                    to_end, pages = (True, max(pages, rest + 1))
            if not page or page[3] is None or page_no >= pages:
                break
            if (rule == 'rows' and (not rows)) or (rule == 'new' and new is not None and new < 1 and not to_end) or (rule == 'plain' and new is not None and new < self.g2_page_new() and page[0] > HUNT_WHOLE):
                break
            faults = []
            args = _shape({**args, page[2]: page[3]}, self.schemas.get(tool), 'args', faults)
            if faults:
                break
        if to_end:
            self.trace.append({'kind': 'd6', 'fix': 'C-walk', 'item': number, 'query': query[:60], 'pages': page_no, 'steps': spent, 'new_rows': gained})
        self.g2_walked[key] = state
        return (spent, gained)

    @_soft((0, 0))
    def g2_hunt_more(self, number: int, tool: str, base: dict[str, Any], field: str, room: int, stem: str, values: list[str], forms: dict[str, list[str]], tried: set[str]) -> tuple[int, int]:
        if G2_ON and stem in self.g2_no_code.pop(number, []):
            self.trace.append({'kind': 'd6', 'fix': '#164', 'item': number, 'no_code_stem': stem})
        if not G2_ON or not stem or room <= 0:
            return (0, 0)
        spent = gained = 0
        cap = min(room, max(2, int(room * G2_ALT_SHARE)))
        label = self.g2_label_words(number)
        kept = [v for v in values if v.lower() in stem.lower()]
        ran = []
        for alt in [a for group in self.g2_alts(number) for a in group][:G2_ALT_SEARCHES]:
            if spent >= cap or self.finished:
                break
            words: list[str] = []
            for word in ' '.join(kept + [alt] + label).split():
                if word.lower() not in [w.lower() for w in words]:
                    words.append(word)
            got = self.g2_walk(number, tool, base, field, ' '.join(words), cap - spent, 'plain', G2_ALT_PAGES, values, forms, tried)
            if got is None:
                return (spent, gained)
            spent, gained = spent + got[0], gained + got[1]
            if got[0]:
                ran.append(' '.join(words))
        if ran:
            self.trace.append({'kind': 'd6', 'fix': '#142', 'item': number, 'or_searches': ran, 'steps': spent})
        plain = [v for v in values if not _codes(v)] if not all((v.lower() in stem.lower() for v in values)) else values
        alone = ' '.join(plain)
        if len(plain) >= 2 and alone.lower() != stem.lower() and spent < room and not self.finished:
            got = self.g2_walk(number, tool, base, field, alone, room - spent, 'new', G2_ALONE_PAGES, values, forms, tried)
            if got is None:
                return (spent, gained)
            if got[0]:
                self.trace.append({'kind': 'd6', 'fix': '#164', 'item': number, 'values_alone': alone, 'steps': got[0], 'new_rows': got[1]})
            spent, gained = spent + got[0], gained + got[1]
        if spent < room and not self.finished and self.g2_mode != 'after':
            got = self.g2_walk(number, tool, base, field, stem, room - spent, 'rows', G2_DEEP_PAGES, values, forms, tried)
            if got and got[0]:
                self.trace.append({'kind': 'd6', 'fix': '#153', 'item': number, 'deep': stem, 'steps': got[0], 'new_rows': got[1]})
                spent, gained = spent + got[0], gained + got[1]
        return (spent, gained)

    @staticmethod
    def g2_size_of(text: str, titles: list[str]) -> str:
        for hit in re.finditer(G2_SIZE, text):
            number, unit = hit.group(1), hit.group(3)
            if re.fullmatch(G2_NOT_UNIT, unit, re.I) or re.fullmatch('(?:19|20)\\d\\d', number):
                continue
            pattern = '(?<![\\w.,])(\\d+)\\s?' + re.escape(unit) + '\\b(?![.,]\\d)'
            numbers = {m.group(1) for t in titles for m in re.finditer(pattern, t, re.I)}
            if len(numbers) >= G2_UNIT_NUMBERS:
                return hit.group(0)
        return ''

    def g2_sizes(self, number: int) -> list[str]:
        title, cat_key = self.title_key(), self.category_key()
        if not title:
            return []
        item = self.items[number - 1]
        own = [i for i in self.seen_order if not cat_key or self.owns(item, str((self.rows.get(i) or {}).get(cat_key) or ''))]
        titles = sorted({str((self.rows.get(i) or {}).get(title) or '') for i in own})
        priced = sorted(((p, i) for i in own if self.buyable(i) for p in [self.price_of(i)] if p is not None))
        out: list[str] = []
        for _, ident in priced[:G2_SIZE_ROWS]:
            size = self.g2_size_of(str((self.rows.get(ident) or {}).get(title) or ''), titles)
            if size and size.lower().replace(' ', '') not in [o.lower().replace(' ', '') for o in out]:
                out.append(size)
        return out

    @_soft(list)
    def g2_sizes_next(self, number: int, stem: str, tried: set[str]) -> list[str]:
        if not G2_ON:
            return []
        done = self.g2_sizes_tried.setdefault(number, set())
        sizes = [s for s in self.g2_sizes(number) if s.lower().replace(' ', '') not in done and f'{s} {stem}'.strip().lower() not in tried and s.lower() not in stem.lower()]
        if sizes:
            done.add(sizes[0].lower().replace(' ', ''))
            self.trace.append({'kind': 'd6', 'fix': '#141', 'item': number, 'size_search': f'{sizes[0]} {stem}'.strip()})
        return sizes

    @_soft('')
    def g2_cart_sweep(self, later: list[dict[str, Any]]) -> str:
        self.g2_note_removed()
        self.g2_cart_budget = self.budget
        swapped = self.g2_add_swap(later)
        if swapped:
            return swapped + self.g2_cart_sweep(later)
        if not G2_ON or self.g2_swept_twice or self.brief.get('pick') != 'cheapest' or self.finished:
            return ''
        if self.buys or self.hunts or self.clock() > HUNT_BY or not self.price_key:
            return ''
        cart_tool = self.roles.get('cart')
        if any(((c.get('function') or {}).get('name') == cart_tool for c in later)):
            return ''
        cat_key = self.category_key()
        lines = [i for i in self.cart_ids() if not self.sold_out(i)]
        if not lines:
            return ''
        held = sorted({self.owner_of(str((self.rows.get(i) or {}).get(cat_key) or '')) for i in lines} - {0}) if cat_key else []
        whole = len(held) >= len(self.items) if cat_key else len(lines) >= len(self.items)
        if not whole and (self.clock() < G2_EARLY_PARTIAL or not held or self.g2_swept):
            return ''
        left_out = [n for n in range(1, len(self.items) + 1) if n not in self.g2_swept_items]
        if self.g2_swept and (not whole or not left_out):
            return ''
        plan = self.value_template()
        if not plan:
            return ''
        tool, base, field = plan
        room = min(HUNT_STEPS, self.left() - self.tail() - HUNT_KEEP - 2 * len(self.items))
        if room < 3:
            read = self.g2_pool_finish() if whole else 0
            return f'\n[Cairn read the remaining {read} pages of the searches that hold every requirement value of an item (one step a page); the cheapest rows of them are listed below the cart lines.]\n' + self.below_cart() if read else ''
        self.g2_swept_twice = self.g2_swept
        self.g2_swept = True
        bare = [n for n in range(1, len(self.items) + 1) if n not in held]
        numbers = left_out if whole else bare + held
        self.g2_swept_items.update(numbers if whole else held)
        if self.max_steps <= G2_SHORT_TASK and not self.finished:
            self.g2_list_cheaper(lines)
            room = min(room, self.left() - self.tail() - HUNT_KEEP - 2 * len(self.items))
            if room < 3:
                room = 0
        share = max(3, room // max(1, len(numbers)))
        spent = fresh = 0
        self.g2_narrow = True
        try:
            for number in numbers:
                if spent >= room or self.finished:
                    break
                used, gained = self.hunt_item(number, tool, base, field, min(share, room - spent))
                spent += used
                fresh += gained
        finally:
            self.g2_narrow = False
        marks, holds, offered = set(self.cheaper_marks), self.cheap_holds, set(self.cheap_marks)
        read = self.cheaper_rows() if not self.finished else []
        cheap = self.cheaper_fit_hint() if not self.finished else ''
        self.cheaper_marks, self.cheap_holds, self.cheap_marks = marks, holds, offered
        if not spent and not read and not cheap:
            return ''
        self.trace.append({'kind': 'd6', 'fix': '#144/#164', 'early_hunt': spent, 'new_rows': fresh, 'items': numbers, 'opened': len(read), 'proposal': bool(cheap)})
        text = f'\n[Cairn checked the lowest price right after this cart call: {spent} more searches, one step each, showed {fresh} more rows.]'
        if read:
            text += "\nCairn read these cheaper listings' attributes (one step each):\n" + '\n'.join(read)
        if cheap:
            text += '\n' + cheap
        unproven = self.g2_unproven([r.split(':', 1)[0].strip() for r in read])
        if unproven:
            text += '\n[Cairn] Not proposed as swaps, because their records do not show what the cart line\'s record shows: ' + '; '.join(unproven) + '.'
        below = self.below_cart()
        return text + ('\n' + below if below else '')

    @_soft('')
    def g2_add_swap(self, later: list[dict[str, Any]]) -> str:
        if not G2_ON or self.brief.get('pick') != 'cheapest' or self.finished or not self.price_key:
            return ''
        cart_tool, cat_key = self.roles.get('cart'), self.category_key()
        if not cart_tool or not cat_key or any(((c.get('function') or {}).get('name') == cart_tool for c in later)):
            return ''
        lines = self.cart_ids()
        fresh = [i for i in lines if i not in self.g2_add_seen]
        self.g2_add_seen.update(lines)
        if not fresh:
            return ''
        swaps = {line: new for line, new in self.g2_cheaper_swaps(False).items() if line in fresh and self.g2_firm(line, new)}
        if not swaps:
            return ''
        held = {self.owner_of(str((self.rows.get(i) or {}).get(cat_key) or '')) for i in lines} - {0}
        missing = len([n for n in range(1, len(self.items) + 1) if n not in held])
        before = {line: self.price_of(line) for line in swaps}
        if not self.g2_apply_swaps(swaps, 'G2-add-swap', G2_ADD_KEEP + 2 * missing):
            self.trace.append({'kind': 'd6', 'fix': 'G2-add-swap', 'held': list(swaps.items()), 'left': self.left(), 'missing': missing})
            return ''
        now = self.cart_ids()
        self.g2_add_seen.update(now)
        made = [f'{a} (at {before[a]:g}) -> {b} at {self.price_of(b):g}' for a, b in swaps.items() if b in now and a not in now]
        if not made:
            return ''
        self.trace.append({'kind': 'd6', 'fix': 'G2-add-swap', 'made': [(a, b) for a, b in swaps.items() if b in now], 'left': self.left()})
        return '\n[Cairn] The pick rule is the cheapest, so Cairn swapped the line just put in for a cheaper listing of the same category already read whose record shows every requirement in force (cart calls already made): ' + '; '.join(made) + '. Keep it unless its record breaks a requirement; the cart now: ' + self.cart_text()

    @_soft(False)
    def g2_firm(self, line: str, new: str) -> bool:
        cat_key = self.category_key()
        number = self.owner_of(str((self.rows.get(line) or {}).get(cat_key) or '')) if cat_key else 0
        mine = [need for n, need in self.needs_now() if n == number and not self.g2_stock_need(need)]
        if not number or not mine:
            return False

        def keys(ident: str, prop: str) -> list[tuple[str, str]]:
            block = _fact_block(self.full.get(ident) or {}) or {}
            return [(k, str(v)) for k, v in block.items() if _names(_stem(prop), _stem(k)) or _names(_spelled(prop), _spelled(k))]

        def holds(alt: str, text: str) -> bool:
            return self.g2_tokens(alt) <= self.g2_tokens(text)
        record = self.full.get(new) or {}
        texts = [str(v) for v in record.values() if isinstance(v, str)] + [str(v) for v in (_fact_block(record) or {}).values()]
        for need in mine:
            prop, _, value = need.partition(':')
            alts = [a for a in (self.g2_split_or(value.strip()) or [value.strip()]) if self.g2_tokens(a)]
            got = keys(new, prop.strip())
            if not alts or not self.shows_need(new, need) or (keys(line, prop.strip()) and not got):
                return False
            if got and not all((any((holds(a, v) for a in alts)) for _, v in got)):
                return False
            if not got and not any((holds(a, t) for a in alts for t in texts)):
                return False
        return True

    @_soft(None)
    def g2_note_removed(self) -> None:
        now = {i for i in self.cart_ids() if (self.held_units(i) or 0) > 0}
        self.g2_removed = (self.g2_removed | (self.g2_last_cart - now)) - now
        self.g2_last_cart = now

    @_soft(False)
    def g2_forced_swaps(self) -> bool:
        if not G2_ON or self.g2_forced or self.brief.get('pick') != 'cheapest' or self.finished:
            return False
        self.g2_forced = True
        self.g2_note_removed()
        return self.g2_apply_swaps(self.g2_cheaper_swaps(False), '#144', 0)

    def g2_cheaper_swaps(self, dropped: bool) -> dict[str, str]:
        cart_tool, cat_key = self.roles.get('cart'), self.category_key()
        cart = self.cart_ids()
        if not cart_tool or not cat_key or not cart or any((i not in self.cart_lines for i in cart)):
            return {}
        prices = {i: self.price_of(i) for i in cart}
        tied = {n for pair in self.bound for n in pair}
        needs = self.needs_now()
        swaps: dict[str, str] = {}
        for line in cart:
            label = str((self.rows.get(line) or {}).get(cat_key) or '')
            number, kind, price = self.owner_of(label), label.strip().lower(), prices[line]
            if price is None or not kind or not number or number in tied or self.sold_out(line):
                continue
            mine = [need for n, need in needs if n == number and not self.g2_stock_need(need)]
            pool = list(self.rows) if dropped and not mine else list(self.full)
            best: tuple[str, float] | None = None
            for ident in pool:
                if ident in cart or ident in swaps.values() or (ident in self.g2_removed and not dropped) or not self.buyable(ident) or str((self.rows.get(ident) or self.full.get(ident) or {}).get(cat_key) or '').strip().lower() != kind:
                    continue
                cost = self.price_of(ident)
                if cost is None or cost >= price or (best and cost >= best[1]):
                    continue
                if all((self.shows_need(ident, need) for need in mine)):
                    best = (ident, cost)
            if best:
                swaps[line] = best[0]
        return swaps

    def g2_apply_swaps(self, swaps: dict[str, str], fix: str, spare: int, reserve: int | None=None) -> bool:
        cart_tool = self.roles.get('cart')
        cart = self.cart_ids()
        if not swaps or not cart_tool:
            return False
        units = {i: self.cart_lines.get(i) or 1 for i in cart}
        prices = {i: self.price_of(i) for i in cart}
        after = {swaps.get(i, i): units[i] for i in cart}
        if isinstance(self.budget, (int, float)) and all((p is not None for p in prices.values())):
            costs = {i: self.price_of(i) or 0.0 for i in after}
            each = self.brief.get('budget_scope') == 'each'
            if (each and any((costs[i] > self.budget + 1e-09 for i in after))) or (not each and sum((costs[i] * n for i, n in after.items())) > self.budget + 1e-09):
                return False
        whole_calls = self.cart_calls(after, list(swaps))
        if not whole_calls:
            return False
        batches: list[tuple[list[tuple[str, str]], list[dict[str, Any]]]] = []
        array = len(whole_calls) == 1 and any((isinstance(v, list) for v in whole_calls[0].values()))
        if array:
            batches.append((list(swaps.items()), whole_calls))
        else:
            for line, new in swaps.items():
                add, drop = self.cart_calls({new: units[line]}, []), self.cart_calls({}, [line])
                if add and drop:
                    batches.append(([(line, new)], add + drop))
        made: list[tuple[str, str]] = []
        for pairs, calls in batches:
            if len(calls) + (self.tail() + spare if reserve is None else reserve) + (0 if array else 1) > self.left() or self.finished:
                break
            done = 0
            for args in calls:
                faults: list[str] = []
                args = _shape(args, self.schemas.get(cart_tool), 'args', faults)
                reply = None if faults else self.act(cart_tool, args)
                seen = reply.get('observation') if reply is not None else None
                if reply is None or _failed(seen):
                    break
                self.note_cart(cart_tool, args)
                self.observe(cart_tool, seen)
                done += 1
                if self.finished:
                    break
            if done == len(calls):
                made += pairs
                continue
            self.trace.append({'kind': 'd6', 'fix': fix, 'forced_swap_failed': pairs, 'calls_done': done})
            if done and not array and not self.finished:
                undo = self.cart_calls({}, [pairs[0][1]]) or []
                for args in undo[:1]:
                    faults = []
                    args = _shape(args, self.schemas.get(cart_tool), 'args', faults)
                    reply = None if faults or self.left() <= self.tail() else self.act(cart_tool, args)
                    if reply is not None:
                        self.note_cart(cart_tool, args)
                        self.observe(cart_tool, reply.get('observation'))
            break
        if made:
            self.trace.append({'kind': 'd6', 'fix': fix, 'forced_swaps': made, 'proved_by_or': [n for _, n in made if n in self.g2_proved]})
        return bool(made)

    @_soft(list)
    def g2_unproven(self, ids: list[str]) -> list[str]:
        cat_key = self.category_key()
        refs = [m for _, m in self.refs]
        owner = lambda i: self.owner_of(str((self.rows.get(i) or {}).get(cat_key) or '')) if cat_key else 0
        cart = self.cart_ids()
        out = []
        for ident in ids:
            number = owner(ident)
            if not number or ident not in self.full:
                continue
            lines = [i for i in cart if owner(i) == number]
            missing = [need for n, need in self.needs_now() if n == number and ':' in need and need not in refs and not re.search(CHEAP_LIMIT, need.split(':', 1)[1].lower()) and not self.shows_need(ident, need) and any((self.shows_need(i, need) for i in lines))]
            if missing:
                out.append(f"{ident} (no {', '.join(missing[:2])})")
        if out:
            self.trace.append({'kind': 'd6', 'fix': '#144/#164', 'unproven': out[:4]})
        return out[:4]

    @_soft(0)
    def g2_size_first(self, number: int, tool: str, base: dict[str, Any], field: str, query: str, values: list[str], forms: dict[str, list[str]], rows: list[Any], room: int, tried: set[str]) -> int:
        if not G2_ON or room <= 0 or (number, tuple(values)) in self.hunt_stem or self.clock() > HUNT_BY + HUNT_GRACE:
            return 0
        early = self.g2_size_early.setdefault(number, 0)
        title, cat_key = self.title_key(), self.category_key()
        if early >= G2_SIZE_ROWS or not title:
            return 0
        item = self.items[number - 1]
        own = [i for i in self.seen_order if not cat_key or self.owns(item, str((self.rows.get(i) or {}).get(cat_key) or ''))]
        priced = [(p, i) for i in own if self.buyable(i) for p in [self.price_of(i)] if p is not None]
        if not priced:
            return 0
        low = min(p for p, _ in priced)
        fresh = set(self.seen_order[-len(rows):]) if rows else set()
        here = [i for p, i in priced if p == low and i in {r for r, _ in rows} and i in fresh]
        if not here:
            return 0
        titles = sorted({str((self.rows.get(i) or {}).get(title) or '') for i in own})
        size = self.g2_size_of(str((self.rows.get(here[0]) or {}).get(title) or ''), titles)
        done = self.g2_sizes_tried.setdefault(number, set())
        text = f'{size} {query}'.strip()
        if not size or size.lower().replace(' ', '') in done or size.lower() in query.lower() or text.lower() in tried:
            return 0
        done.add(size.lower().replace(' ', ''))
        self.g2_size_early[number] = early + 1
        got = self.g2_walk(number, tool, base, field, text, room, 'plain', G2_SIZE_PAGES, values, forms, tried)
        used = got[0] if got else 0
        self.trace.append({'kind': 'd6', 'fix': '#141', 'item': number, 'size_search': text, 'during_first_query': True, 'steps': used})
        return used

    @_soft(None)
    def g2_tries(self, number: int, values: list[str], noun: str, tries: list[str]) -> list[str] | None:
        if not G2_ON or not values:
            return None
        whole = self.g2_shelf_stem(number, values, tries)
        if whole:
            tries = [whole] + [q for q in tries if q.lower() != whole.lower()]
        plain = [v for v in values if not _codes(v)]
        if not plain or len(plain) == len(values):
            return tries if whole else None
        extra = [q for q in dict.fromkeys([' '.join(plain + [noun]).strip(), ' '.join(plain)]) if q and q not in tries[:1]]
        self.g2_no_code[number] = extra
        return tries[:1] + extra + [q for q in tries[1:] if q not in extra]
    def g2_shelf_label(self, number: int) -> str:
        cat_key = self.category_key()
        if not cat_key or not number or number > len(self.items):
            return ''
        item = self.items[number - 1]
        carted = {label for i in self.cart_ids() for label in [str((self.rows.get(i) or {}).get(cat_key) or '').strip()] if label and self.owner_of(label) == number}
        if len(carted) == 1:
            return carted.pop()
        if carted:
            return ''
        names = [r for r in (_roots(item.name), _roots(item.shelf or '')) if r]
        exact = sorted({label for row in self.rows.values() for label in [str(row.get(cat_key) or '').strip()] if label and _roots(label) in names})
        return exact[0] if len(exact) == 1 else ''

    def g2_shelf_share(self, rows: list[tuple[str, dict[str, Any]]], number: int) -> float:
        cat_key, shelf = self.category_key(), self.g2_shelf_label(number)
        if not cat_key or not shelf or not rows:
            return 1.0
        mine = _roots(shelf)
        return sum((1 for _, r in rows if _roots(str(r.get(cat_key) or '')) == mine)) / len(rows)

    @_soft('')
    def g2_shelf_stem(self, number: int, values: list[str], tries: list[str]) -> str:
        plan = self.value_template()
        if not plan or not values or not tries or not tries[0] or not self.g2_shelf_label(number):
            return ''
        tool, _, field = plan
        forms = self.value_forms(number)
        first = self.g2_tokens(tries[0])
        reads: list[tuple[str, float]] = []
        for mark, (name, args) in list(self.read_args.items()):
            query = args.get(field)
            if name != tool or not isinstance(query, str) or not self.g2_first_page(name, args):
                continue
            rows = self.records_in(self.read_calls.get(mark))
            if len(rows) >= 3:
                reads.append((query, self.g2_shelf_share(rows, number)))
        low = [share for query, share in reads if share < G2_SHELF_SHARE and first <= self.g2_tokens(query)]
        if not low:
            return ''
        holds = lambda q: all((any((f.lower() in q.lower() for f in [v] + forms.get(v, []))) for v in values))
        good = [(share, query) for query, share in reads if share >= G2_SHELF_SHARE and share > max(low) and holds(query) and query.lower() != tries[0].lower()]
        if not good:
            return ''
        best = max(good, key=lambda g: g[0])
        self.trace.append({'kind': 'd6', 'fix': 'G2-shelf-stem', 'item': number, 'was': tries[0][:60], 'stem': best[1][:60], 'share': round(best[0], 2), 'low': round(max(low), 2)})
        return best[1]

    def g2_page_new(self) -> int:
        return 1 if self.g2_mode == 'after' else HUNT_PAGE_NEW

    @_soft(0)
    def g2_unread_first(self, tool: str, room: int) -> int:
        if not G2_ON or self.clock() > HUNT_BY:
            return 0
        spare = self.left() - self.tail() - HUNT_KEEP - 2 * len(self.items) - room
        if spare < G2_UNREAD_SPARE:
            return 0
        wanted = {n: {w for value, _ in self.value_words(n) for w in _value_tokens(value)} for n in range(1, len(self.items) + 1)}
        wanted = {n: w for n, w in wanted.items() if w}
        if not wanted:
            return 0
        before = len(self.rows)
        pages = self.unread_pages(tool, wanted, min(G2_UNREAD_PAGES, spare))
        if pages:
            self.trace.append({'kind': 'd6', 'fix': '#177', 'pages': pages, 'new_rows': len(self.rows) - before})
        return len(self.rows) - before

    @_soft(None)
    def g2_shows_limit(self, ident: str, record: dict[str, Any], prop: str, value: str, need: str) -> str | None:
        if not G2_ON or not prop or not value or any((need == n for _, n in self.refs)):
            return None
        neg = re.match(G2_NOT, ' '.join(value.lower().split()))
        codes = _codes(value)
        if not neg and not codes:
            return None
        block = _fact_block(record) or {}
        keys = [k for k in block if _names(_stem(prop), _stem(k)) or _names(_spelled(prop), _spelled(k))]
        if neg:
            rest = neg.group(1).strip(' .')
            if re.search(CHEAP_LIMIT, rest.lower()) or re.search('\\bthan\\b', rest.lower()):
                return None
            alts = [a for a in (self.g2_split_or(rest) or [rest]) if _roots(a)]
            held = [(k, str(block[k])) for k in keys if str(block[k]).strip() and str(block[k]).strip().lower() not in NO_NAME]
            if not alts or not held or any((_roots(a) <= _roots(v) for a in alts for _, v in held)):
                return '' if alts else None
            return f'{held[0][0]}={held[0][1][:60]} (not {rest[:30]})'
        index = self.fit_index()
        mark = index['marks'].get(ident) or {}
        fits = self.fit_set(ident, index) | set(_codes(' '.join((str(block[k]) for k in keys))))
        bars = mark.get('bars') or []
        if any((_code_hit(p, c) for p in bars for c in codes)) or not all((any((_code_hit(p, c) for p in fits)) for c in codes)):
            return ''
        return f"its own text covers {', '.join((c.upper() for c in codes))}"

    @_soft('')
    def g2_after_refusal(self) -> str:
        drops = sum((len(item.dropped) for item in self.items))
        text = ''
        total = sum(((self.price_of(i) or 0.0) * (self.cart_lines.get(i) or 1) for i in self.cart_ids()))
        over = isinstance(self.budget, (int, float)) and not isinstance(self.budget, bool) and self.brief.get('budget_scope') != 'each' and total > self.budget + 1e-09
        moved = drops > self.g2_repick_drops or (self.g2_cart_budget is not None and self.budget != self.g2_cart_budget and over)
        if G2_ON and moved and self.brief.get('pick') == 'cheapest' and not self.finished and self.cart_ids():
            looser = drops > self.g2_repick_drops
            self.g2_repick_drops, self.g2_cart_budget = (drops, self.budget)
            self.g2_note_removed()
            before = sorted(self.cart_ids())
            capped = self.g2_cap_plan() is not None
            looked = self.g2_fresh_look() if looser and not capped else 0
            looked += self.g2_open_cheaper() if not capped else 0
            swaps = self.g2_cheaper_swaps(True)
            keep = 1 + len([b for b in swaps.values() if b not in self.full])
            if self.g2_apply_swaps(swaps, '#173-repick', 0, keep):
                made = [f'{a} -> {b} at {self.price_of(b):g}' for a, b in swaps.items() if b in self.cart_ids()]
                text = '\n[Cairn] The store changed the request, so Cairn re-picked the cart itself (cart calls already made): ' + '; '.join(made) + ' is the cheapest seen listing that shows every requirement still in force, inside the budget now in force. Do not change the cart again for this; check out.'
            self.g2_note_removed()
            if sorted(self.cart_ids()) != before or looked:
                self.trace.append({'kind': 'd6', 'fix': '#173-repick', 'swaps': swaps, 'looked': looked, 'left': self.left()})
        return text + self.g2_after_refusal_hunt()

    def g2_open_cheaper(self) -> int:
        cat_key = self.category_key()
        if not cat_key:
            return 0
        picks: list[str] = []
        for line in self.cart_ids():
            label = str((self.rows.get(line) or {}).get(cat_key) or '').strip().lower()
            number, price = (self.owner_of(label), self.price_of(line))
            needs = [need for n, need in self.needs_now() if n == number and not self.g2_stock_need(need)]
            if not label or price is None or not needs:
                continue
            same = lambda i: str((self.rows.get(i) or {}).get(cat_key) or '').strip().lower() == label
            read = [self.price_of(i) for i in self.full if same(i) and self.price_of(i) is not None and i not in self.cart_ids()]
            top = min([price] + [p for p in read if p is not None])
            unread = sorted((i for i in self.seen_order if same(i) and i not in self.full and i not in self.cart_ids() and self.buyable(i) and self.price_of(i) is not None and self.price_of(i) < top), key=lambda i: (self.price_of(i) or 0.0, i))
            picks += unread[:1]
        picks = picks[:G2_FRESH_LOOKS]
        if not picks or self.left() - self.tail() - 2 - len(picks) < 0:
            return 0
        before = self.step
        self.fill_facts(picks, self.tail() + 2)
        return self.step - before

    def g2_fresh_look(self) -> int:
        plan = self.value_template()
        if not plan:
            return 0
        tool, base, field = plan
        spent = 0
        for number, item in enumerate(self.items, 1):
            if not item.dropped or spent >= G2_FRESH_LOOKS or self.finished or self.left() - self.tail() - 3 < 1:
                continue
            noun = item.name if len(item.name.split()) <= 3 else ' '.join(item.name.split()[-2:])
            values = [v for v, _ in self.value_words(number) if len(v.split()) <= 3]
            query = ' '.join(values + ([noun] if _roots(noun) - set().union(*(_roots(v) for v in values) or [set()]) else []))
            faults: list[str] = []
            call = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
            walked: set[str] = set()
            while not faults and self.call_mark(tool, call) in self.read_calls and self.call_mark(tool, call) not in walked:
                walked.add(self.call_mark(tool, call))
                page = self.paging(tool, self.read_calls[self.call_mark(tool, call)])
                if not page or page[3] is None:
                    faults.append('read whole')
                    break
                call = _shape({**call, page[2]: page[3]}, self.schemas.get(tool), 'args', faults)
            if faults or self.call_mark(tool, call) in walked:
                continue
            seen = self.g2_run(tool, call)
            spent += 1
            if seen is None:
                break
        return spent

    @_soft('')
    def g2_after_refusal_hunt(self) -> str:
        if not G2_ON or self.g2_looks >= G2_AFTER_LOOKS or self.brief.get('pick') != 'cheapest' or self.finished:
            return ''
        drops = sum((len(item.dropped) for item in self.items))
        walkable = drops > self.g2_drop_count and self.left() - self.tail() - G2_WALK_SWAP >= 2
        if (self.left() <= self.tail() + G2_AFTER_LEFT and not walkable) or self.clock() > HUNT_BY + HUNT_GRACE or not self.price_key:
            return ''
        cat_key = self.category_key()
        owner = lambda i: self.owner_of(str((self.rows.get(i) or {}).get(cat_key) or '')) if cat_key else 0
        cart = self.cart_ids()
        sold = [i for i in cart if self.sold_out(i)]
        why = (['dropped'] if drops > self.g2_drop_count else []) + (['sold out'] if sold else []) + ([] if cart else ['empty cart'])
        state = _dump([self.needs_now(), sorted(sold), sorted(cart)])
        if not why or state == self.g2_look_mark:
            return ''
        plan = self.value_template()
        room = min(G2_AFTER_STEPS, self.left() - self.tail() - G2_AFTER_KEEP - len(self.items))
        if not plan or (room < 2 and not (walkable and cart)):
            return ''
        tool, base, field = plan
        held = {owner(i) for i in cart if not self.sold_out(i)}
        numbers = [n for n, item in enumerate(self.items, 1) if (drops > self.g2_drop_count and item.dropped) or n in {owner(i) for i in sold} or n not in held]
        numbers = numbers or list(range(1, len(self.items) + 1))
        self.g2_looks += 1
        dropped_now = drops > self.g2_drop_count
        self.g2_drop_count = drops
        self.g2_look_mark = state
        spent = fresh = 0
        if dropped_now and cart:
            before, step = (len(self.rows), self.step)
            self.g2_keep = G2_WALK_SWAP
            try:
                self.g2_list_cheaper([i for i in cart if owner(i) in numbers and not self.sold_out(i)], walk=True)
            finally:
                self.g2_keep = 0
            spent, fresh = (self.step - step, len(self.rows) - before)
            room -= spent
        share = max(2, room // len(numbers))
        self.g2_mode = 'after'
        try:
            used_before = spent
            for number in numbers:
                if spent - used_before >= room or self.finished:
                    break
                used, gained = self.hunt_item(number, tool, base, field, min(share, room - (spent - used_before)))
                spent += used
                fresh += gained
        finally:
            self.g2_mode = ''
        marks = set(self.cheaper_marks)
        read = self.cheaper_rows() if not self.finished and cart else []
        self.cheaper_marks = marks
        maybe = [i for i in self.seen_order if owner(i) in numbers and (i in cart or self.buyable(i)) and self.price_of(i) is not None]
        maybe.sort(key=lambda i: self.price_of(i) or 0.0)
        kept = [i for i in cart if i in maybe and not any((owner(j) == owner(i) and (self.price_of(j) or 0.0) < (self.price_of(i) or 0.0) for j in maybe if j not in cart))]
        self.trace.append({'kind': 'd6', 'fix': '#173', 'look': self.g2_looks, 'why': why, 'items': numbers, 'steps': spent, 'new_rows': fresh, 'opened': len(read)})
        text = f'\n[Cairn searched again after this refusal, under the requirements now in force: {spent} searches, one step each, showed {fresh} more rows.]'
        if read:
            text += "\nCairn read these cheaper listings' attributes (one step each):\n" + '\n'.join(read)
        if maybe:
            text += '\n[Cairn] Seen listings of ' + ', '.join((self.items[n - 1].name for n in numbers)) + ' that may fit now, cheapest first, at current prices: ' + ', '.join((f"{i} at {self.price_of(i):g}" + (' (in the cart' + (': keep it' if i in kept else '') + ')' if i in cart else ' (read)' if i in self.full else '') for i in maybe[:G2_AFTER_LIST])) + '.'
        if kept and len(kept) >= len({owner(i) for i in cart if owner(i) in numbers}):
            return text + ' The cart already holds the cheapest of these: keep it and check out.'
        return text + " The requirements in force are the ledger's: pick again by the pick rule from every listing that now fits, then check out."
    @_soft(None)
    def g2_text_first(self, line: str, number: int, pool: list[str]) -> list[str] | None:
        values = [v for v, _ in self.value_words(number) if _roots(v)] if number else []
        if not values or not pool:
            return None
        def shows(ident: str) -> bool:
            have = _roots(' '.join((str(v) for v in (self.rows.get(ident) or {}).values() if isinstance(v, str))).replace('/', ' '))
            return all((_roots(v.replace('/', ' ')) <= have for v in values))
        good = [i for i in pool if shows(i)]
        tokens = {w for v in values for w in _value_tokens(v)}
        worded: set[str] = set()
        for mark, (name, args) in list(self.read_args.items()):
            said = _text_words(' '.join((v for v in args.values() if isinstance(v, str))))
            if tokens & said:
                worded.update((i for i, _ in self.records_in(self.read_calls.get(mark))))
        good += [i for i in pool if i in worded and i not in good]
        promoted = set(good)
        good = [i for i in pool if i in promoted]
        if not good or pool[:len(good)] == good:
            return None
        self.trace.append({'kind': 'd6', 'fix': 'r21-text-first', 'line': line, 'rows': good[:3]})
        return good + [i for i in pool if i not in good]

    def g2_cap_plan(self) -> tuple[str, dict[str, Any], str, str] | None:
        plan = self.cap_template()
        if plan is not None or self.g2_cap_bad:
            return plan
        if self.g2_cap_trial:
            return self.g2_cap_trial
        found = []
        for tool, schema in self.schemas.items():
            props = (schema or {}).get('properties') or {}
            shelves = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and 'enum' not in v and re.search(SHELF_ARG, _snake(k), re.I)]
            numbers = [k for k, v in props.items() if isinstance(v, dict) and {'integer', 'number'} & set(_kinds(v)) and not re.search(CAP_NOT, k, re.I) and not re.search(CAP_LOW, _snake(k), re.I)]
            if len(shelves) == 1 and len(numbers) == 1 and tool not in {self.roles.get(r) for r in ('cart', 'buy', 'refuse', 'ask')}:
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
        if not page or page[3] is None or isinstance(page[3], bool) or not isinstance(page[3], int):
            return None
        spec = ((self.schemas.get(tool) or {}).get('properties') or {}).get(page[2]) or {}
        top = spec.get('maximum')
        if not isinstance(top, (int, float)) or isinstance(top, bool):
            return None
        if page[3] == page[1]:
            return int(top) + page[1]
        if page[3] == 2:
            return int(top) * page[1]
        return None

    def g2_cut(self, tool: str, seen: Any) -> int | None:
        reach = self.g2_reach(tool, seen)
        page = self.paging(tool, seen) if reach else None
        return reach if reach and page and page[1] and reach <= G2_CUT_PAGES * page[1] else None

    def g2_cap_call(self, tool: str, base: dict[str, Any], shelf: str, label: str, cap: str, limit: float) -> tuple[dict[str, Any], Any] | None:
        spec = ((self.schemas.get(tool) or {}).get('properties') or {}).get(cap) or {}
        value: Any = int(limit) if 'integer' in _kinds(spec) or float(limit).is_integer() else limit
        faults: list[str] = []
        args = _shape({**base, shelf: label, cap: value}, self.schemas.get(tool), 'args', faults)
        if faults:
            return None
        reply = self.act(tool, args)
        if reply is None:
            return None
        seen = reply.get('observation')
        self.observe(tool, seen)
        return (args, seen)

    def g2_known_caps(self, tool: str, shelf: str, label: str, cap: str, limit: float) -> tuple[float, int, int] | None:
        best: tuple[float, int, int] | None = None
        for mark, (name, args) in list(self.read_args.items()):
            value = args.get(cap)
            if name != tool or str(args.get(shelf) or '').strip().lower() != label.strip().lower() or not isinstance(value, (int, float)) or isinstance(value, bool):
                continue
            seen = self.read_calls.get(mark)
            page = self.paging(tool, seen)
            reach = self.g2_cut(tool, seen) if page else None
            if page and reach is not None and page[0] > reach and (best is None or value < best[0]):
                best = (float(value), page[0], reach)
        return best

    def g2_band_pages(self, tool: str, args: dict[str, Any], seen: Any, tally: int, keep: int, into: list[Any] | None=None) -> int:
        read, shown = (0, len(self.records_in(seen)))
        while shown < tally and self.left() > keep and not self.finished:
            page = self.paging(tool, seen)
            if not page or page[3] is None:
                break
            faults: list[str] = []
            args = _shape({**args, page[2]: page[3]}, self.schemas.get(tool), 'args', faults)
            reply = None if faults else self.act(tool, args)
            if reply is None:
                break
            seen = reply.get('observation')
            self.observe(tool, seen)
            self.read_cache[tool + _dump(args)] = (self.version, self.step, self.show(seen))
            read += 1
            if into is not None:
                into.append(seen)
            if not self.records_in(seen):
                break
            shown += len(self.records_in(seen))
        return read

    def g2_shelf_prices(self, label: str, top: float) -> list[float]:
        cat_key = self.category_key()
        low = label.strip().lower()
        return sorted((p for i, r in self.rows.items() for p in [self.price_of(i)] if p is not None and 0 < p <= top and cat_key and str(r.get(cat_key) or '').strip().lower() == low))

    def g2_next_cap(self, label: str, hi: tuple[float, int], low: tuple[float, int] | None, reach: int) -> float:
        target = G2_WALK_FILL * reach
        if low is None:
            sample = self.g2_shelf_prices(label, hi[0] - 1e-09)
            if not sample:
                return hi[0] * target / max(1, hi[1])
            k = target * len(sample) / max(1, hi[1])
            if k >= 1:
                return sample[min(len(sample) - 1, int(round(k)) - 1)]
            return sample[0] - 1 if hi[1] > 4 * reach and sample[0] > 1 else sample[0]
        if low[1] == 0:
            above = [p for p in self.g2_shelf_prices(label, hi[0] - 1e-09) if p > low[0]]
            return above[0] if above else (max(low[0], 1.0) * hi[0]) ** 0.5
        return low[0] + (target - low[1]) * (hi[0] - low[0]) / max(1, hi[1] - low[1])

    def g2_walk_cap(self, tool: str, base: dict[str, Any], shelf: str, label: str, cap: str, limit: float, count: int, reach: int, keep: int, ceiling: float | None=None) -> tuple[dict[str, Any], Any, int, int]:
        hi, low = ((float(limit), count), None)
        best: tuple[dict[str, Any], Any, int] | None = None
        steps = 0
        tried: set[float] = set()
        for _ in range(G2_WALK_PROBES):
            if self.finished or self.left() <= keep:
                break
            nxt = self.g2_next_cap(label, hi, low, reach)
            nxt = min(nxt, ceiling) if ceiling is not None else nxt
            nxt = float(int(nxt)) if nxt >= 2 else nxt
            if nxt >= hi[0] or (low is not None and nxt <= low[0]) or nxt <= 0 or nxt in tried:
                break
            tried.add(nxt)
            got = self.g2_cap_call(tool, base, shelf, label, cap, nxt)
            if got is None:
                break
            steps += 1
            args, seen = got
            page = self.paging(tool, seen)
            tally = page[0] if page else len(self.records_in(seen))
            if tally >= hi[1] and nxt < hi[0]:
                break
            if tally > reach:
                hi = (nxt, tally)
                continue
            low = (nxt, tally)
            if tally and (best is None or tally > best[2]):
                best = (args, seen, tally)
            if tally * 2 >= reach:
                break
        return (best[0], best[1], best[2], steps) if best else ({}, None, 0, steps)

    def g2_aim(self, tool: str, reach: int) -> int:
        rows = [len(self.records_in(self.read_calls.get(m))) for m, (n, _) in list(self.read_args.items()) if n == tool]
        size = max(rows) if rows else 0
        return min(reach, size * (1 + G2_BAND_PAGES)) if size else reach

    def g2_band_room(self, pages: int, late: bool=False) -> bool:
        spare = self.left() - self.tail() - 1
        if late:
            return spare - pages >= G2_WALK_SWAP - 1
        return spare >= (pages + 4 if pages <= 2 else 12)

    @_soft('')
    def g2_ceiling(self, name: str, args: dict[str, Any], observation: Any, plan: tuple[int, int, str, Any]) -> str:
        cap_plan = self.g2_cap_plan()
        if not G2_ON or self.brief.get('pick') != 'cheapest' or not cap_plan or cap_plan[0] != name:
            return ''
        tool, base, shelf, cap = cap_plan
        if any((args.get(k) != v for k, v in base.items())):
            return ''
        value, label = (args.get(cap), args.get(shelf))
        reach = self.g2_cut(name, observation)
        if not isinstance(value, (int, float)) or isinstance(value, bool) or not isinstance(label, str) or not label.strip() or reach is None or plan[0] <= reach:
            return ''
        key = label.strip().lower()
        if key in self.g2_bands or self.left() - self.tail() - 1 < G2_CEIL_MIN or self.rushed():
            return ''
        def unordered(seen: Any) -> bool:
            prices = [self.price_of(i) for i, _ in self.records_in(seen)]
            return None not in prices and any((a > b for a, b in zip(prices, prices[1:])))
        if self.price_sorted(observation) and not any((unordered(self.read_calls.get(mark)) for mark, (n, _) in list(self.read_args.items()) if n == name)):
            return ''
        rest = {k: v for k, v in args.items() if k not in (shelf, cap, plan[2])}
        aim = min(reach, plan[1] * (1 + G2_BAND_PAGES))
        band, seen, tally, probes = self.g2_walk_cap(tool, rest, shelf, label, cap, float(value), plan[0], aim, self.tail() + 1 + G2_CEIL_KEEP)
        pages = 0
        if seen is not None:
            self.g2_bands[key] = (float(band.get(cap) or 0), tally)
            self.paged_obs.append(seen)
            need = -(-(tally - len(self.records_in(seen))) // max(1, len(self.records_in(seen)) or 1))
            if need > 0 and self.g2_band_room(need):
                pages = self.g2_band_pages(tool, band, seen, tally, self.tail() + 1, self.paged_obs)
        self.trace.append({'kind': 'd6', 'fix': '#308', 'tool': name, 'from': value, 'count': plan[0], 'reach': reach, 'aim': aim, 'probes': probes, 'ceiling': band.get(cap) if seen is not None else None, 'band': tally, 'pages': pages})
        if not probes:
            return ''
        if seen is None:
            return f"\n[Cairn lowered {cap} itself ({probes} steps), but no ceiling it tried lists a set of at most {aim} listings: the rows come in listing order, not by price. List under a lower {cap} to reach the cheapest."
        whole = len(self.records_in(seen)) * (pages + 1) >= tally
        rows = sorted(((self.price_of(i), i) for pg in self.paged_obs for i, _ in self.records_in(pg) if self.buyable(i) and self.price_of(i) is not None and self.price_of(i) <= self.g2_bands[key][0]))
        title = self.title_key()
        listed = '\n'.join((f'{i} ({p:g}) ' + str((self.rows.get(i) or {}).get(title) or '')[:80] for p, i in list(dict.fromkeys(rows))[:max(2 * CHEAPER_SHOWN, aim)]))
        return f"\n[Cairn lowered {cap} itself, one step a ceiling: at {cap}={_dump(band.get(cap))} the store lists {tally} listings" + (', all read here' if whole else f'; {cap}={_dump(band.get(cap))} with the next offsets shows the rest') + f". They are the cheapest this listing can show; check them in ascending price against every requirement.]\n" + listed

    @_soft(None)
    def g2_list_cheaper(self, cart: list[str], walk: bool=False) -> None:
        if not G2_ON or self.brief.get('pick') != 'cheapest' or self.finished:
            return
        plan = self.g2_cap_plan()
        cat_key = self.category_key()
        if not plan or not cat_key:
            return
        tool, base, shelf, cap = plan
        trial = plan is self.g2_cap_trial and self.cap_template() is None
        for line in cart:
            price = self.price_of(line)
            label = str((self.rows.get(line) or {}).get(cat_key) or '')
            done = (line, price) in self.capped and not (walk and (line, price, 'walk') not in self.g2_walked_lines)
            known_band = self.g2_bands.get(label.strip().lower())
            if price is None or price < 2 or not label or done or (known_band and known_band[0] < price and not walk):
                continue
            keep = self.tail() + (self.g2_keep or G2_PROBE_LEFT)
            if self.left() <= keep or self.rushed():
                return
            self.capped.add((line, price))
            if walk:
                self.g2_walked_lines.add((line, price, 'walk'))
            limit = int(price) - 1 if float(price).is_integer() else int(price)
            faults: list[str] = []
            args = _shape({**base, shelf: label, cap: limit}, self.schemas.get(tool), 'args', faults)
            pages = shown = probes = 0
            reach: int | None = None
            limit_pages = G2_LIST_PAGES
            known = self.g2_known_caps(tool, shelf, label, cap, limit) if walk else None
            if known and not faults:
                band, seen, tally, probes = self.g2_walk_cap(tool, base, shelf, label, cap, known[0], known[1], self.g2_aim(tool, known[2]), keep, limit)
                self.trace.append({'kind': 'd6', 'fix': 'r21-cap', 'tool': tool, 'arg': cap, 'line': line, 'limit': limit, 'from': known[0], 'count': known[1], 'reach': known[2], 'walk': probes, 'band': tally})
                if seen is not None:
                    self.g2_bands[label.strip().lower()] = (float(band.get(cap) or 0), tally)
                    self.g2_band_pages(tool, band, seen, tally, keep)
                continue
            while not faults and pages < limit_pages and self.left() > keep and not self.finished:
                reply = self.act(tool, args)
                if reply is None:
                    break
                pages += 1
                seen = reply.get('observation')
                self.observe(tool, seen)
                rows = self.records_in(seen)
                shown += len(rows)
                if trial and any(((self.price_of(i) or 0) > limit for i, _ in rows)):
                    self.g2_cap_bad = True
                    self.trace.append({'kind': 'd6', 'fix': 'r21-cap', 'tool': tool, 'arg': cap, 'line': line, 'cap': 'not a price cap'})
                    return
                page = self.paging(tool, seen)
                if pages == 1 and rows and page:
                    reach = self.g2_cut(tool, seen)
                    if reach is not None and page[0] > reach:
                        if not walk:
                            break
                        band, seen, tally, probes = self.g2_walk_cap(tool, base, shelf, label, cap, limit, page[0], min(reach, len(rows) * (1 + G2_BAND_PAGES)), keep)
                        if not seen:
                            break
                        self.g2_bands[label.strip().lower()] = (float(band.get(cap) or 0), tally)
                        args, rows, shown, page = (band, self.records_in(seen), len(self.records_in(seen)), self.paging(tool, seen))
                        limit_pages = pages + -(-tally // max(1, len(rows))) - 1
                    elif reach is not None and walk:
                        limit_pages = -(-page[0] // len(rows))
                if not rows or not page or page[3] is None or page[0] <= shown:
                    break
                args = _shape({**args, page[2]: page[3]}, self.schemas.get(tool), 'args', faults)
            self.trace.append({'kind': 'd6', 'fix': 'r21-cap', 'tool': tool, 'arg': cap, 'line': line, 'limit': limit, 'pages': pages, 'rows': shown, 'trial': trial, 'reach': reach, 'walk': probes if walk else None})

    def g2_fit_codes_of(self, number: int) -> list[str]:
        refs = {need for _, need in self.refs}
        index = self.fit_index()
        if not any((self.fit_set(i, index) for i in self.item_ids(number))):
            return []
        out: list[str] = []
        for owner, need in self.needs_now():
            if owner != number or need in refs or ':' not in need:
                continue
            out += [c for c in _codes(need.split(':', 1)[1]) if c not in out and not re.fullmatch('[a-z]+ (?:19|20)\\d\\d', c)]
        return out

    @_soft('')
    def g2_fit_pages(self, name: str, args: dict[str, Any], observation: Any) -> str:
        if not G2_ON or name != self.roles.get('search') or self.finished or self.clock() > HUNT_BY + HUNT_GRACE:
            return ''
        if self.brief.get('pick') in ('cheapest', 'most', 'least'):
            return ''
        plan = self.paging(name, observation)
        cat_key = self.category_key()
        if not plan or plan[3] is None or plan[0] <= plan[1] or not cat_key:
            return ''
        count, shown, param, _ = plan
        given = args.get(param)
        if (given not in (None, 0, 1)) if isinstance(given, int) and not isinstance(given, bool) else bool(str(given or '').strip()):
            return ''
        owner = lambda i: self.owner_of(str((self.rows.get(i) or {}).get(cat_key) or ''))
        rows = [i for i, _ in self.records_in(observation)]
        owners = [owner(i) for i in rows]
        number = max(set(owners), key=owners.count) if owners else 0
        if not number or number in self.g2_fit_idle or owners.count(number) * 2 < len(owners) or any((owner(i) == number for i in self.cart_ids())):
            return ''
        codes = self.g2_fit_codes_of(number)
        fit = [('', codes)]
        text = ' '.join((v for v in args.values() if isinstance(v, str)))
        plain = [v for v, _ in self.value_words(number) if not _codes(v) and _roots(v)]
        shows = lambda i: all((_roots(v) <= _roots(' '.join((str(x) for x in (self.full.get(i) or self.rows.get(i) or {}).values() if isinstance(x, (str, dict))))) for v in plain))
        if not codes or any((self.g2_covers(i, fit) for i, _ in self.records_in(observation))) or any((self.g2_covers(i, fit) and self.buyable(i) and shows(i) for i in self.item_ids(number))):
            return ''
        if not any((_roots(v) <= _roots(text) for v in plain)):
            return ''
        before = set(self.rows)
        mark = _dump({k: v for k, v in sorted(args.items()) if k != param})
        if mark in self.g2_fit_done:
            return ''
        need = min(G2_FIT_PAGES, -(-(count - shown) // max(1, shown)))
        if self.g2_fit_used >= G2_FIT_TOTAL or self.left() - self.tail() - min(need, 2) - G2_FIT_OPENS < G2_FIT_KEEP:
            self.trace.append({'kind': 'd6', 'fix': 'c8#239', 'skip': number, 'count': count, 'left': self.left(), 'used': self.g2_fit_used})
            return ''
        self.g2_fit_done.add(mark)
        faults: list[str] = []
        call = _shape({**args, param: plan[3]}, self.schemas.get(name), 'args', faults)
        walked = {self.call_mark(name, args)}
        pages = steps = 0
        while not faults and pages < need and self.g2_fit_used < G2_FIT_TOTAL and self.left() - self.tail() - G2_FIT_OPENS > G2_FIT_KEEP and not self.finished:
            key = self.call_mark(name, call)
            if key in walked:
                break
            walked.add(key)
            if key in self.read_calls:
                seen = self.read_calls[key]
            else:
                reply = self.act(name, call)
                if reply is None:
                    break
                steps += 1
                self.g2_fit_used += 1
                seen = reply.get('observation')
                self.observe(name, seen)
            pages += 1
            if len([i for i in self.item_ids(number) if i not in before and self.g2_covers(i, fit)]) >= G2_FIT_OPENS:
                break
            if not any((owner(i) == number for i, _ in self.records_in(seen))):
                break
            after = self.paging(name, seen)
            if not after or after[3] is None:
                break
            call = _shape({**call, param: after[3]}, self.schemas.get(name), 'args', faults)
        cap = self.budget if isinstance(self.budget, (int, float)) else None
        hits = [i for i in self.item_ids(number) if self.g2_covers(i, fit) and self.buyable(i) and (cap is None or (self.price_of(i) or 0) <= cap)]
        hits.sort(key=lambda i: (i in before, not shows(i), self.price_of(i) if self.price_of(i) is not None else float('inf')))
        opened = self.fill_facts([i for i in hits if i not in self.full][:G2_FIT_OPENS], self.tail() + len(self.items)) if hits else []
        if not [i for i in hits if i not in before]:
            self.g2_fit_idle.add(number)
        self.trace.append({'kind': 'd6', 'fix': 'c8#239', 'item': number, 'count': count, 'pages': pages, 'steps': steps, 'hits': hits[:4], 'opened': len(opened)})
        if not steps and not opened:
            return ''
        code = codes[0].upper()
        note = f"\n[Cairn] No row on this page states a fit for {code}; Cairn read {steps} more page(s) of this search (one step a page)."
        if hits:
            note += f"\n[Cairn] Rows of {self.items[number - 1].name} whose own text states a fit covering {code}: " + ', '.join((f'{i} at {self.price_of(i):g}' for i in hits[:4])) + '.'
        else:
            note += f'\n[Cairn] None of these rows states a fit covering {code}.'
        return note + ('\n' + '\n'.join(opened) if opened else '')

    def g2_stock_need(self, need: str) -> bool:
        label = need.split(':', 1)[0] if ':' in need else ''
        stock = _roots(_words(self.stock_key or '')) if self.stock_key else set()
        return bool(label) and bool(re.search(G2_STOCK_PROP, label, re.I) or (stock and stock & _roots(_words(label))))

    def g2_search_skip(self, need: str) -> bool:
        value = need.split(':', 1)[1] if ':' in need else ''
        return G2_ON and (self.g2_stock_need(need) or bool(re.search(G2_REACH_IF, value, re.I)))

    @_soft(0)
    def g2_pool_finish(self) -> int:
        if not G2_ON or self.g2_finished_pools or self.brief.get('pick') != 'cheapest' or self.finished or self.clock() > HUNT_BY + HUNT_GRACE:
            return 0
        if self.hunts or min(HUNT_STEPS, self.left() - self.tail() - HUNT_KEEP - 2 * len(self.items)) >= 3:
            return 0
        self.g2_finished_pools = True
        plan = self.value_template()
        if not plan:
            return 0
        tool = plan[0]
        todo: list[tuple[int, int, dict[str, Any], Any, int]] = []
        for number in range(1, len(self.items) + 1):
            plain = [v for v, _ in self.value_words(number)]
            wanted = set().union(*(_roots(v) for v in plain)) if plain else set()
            best = None
            for mark, (name, args) in list(self.read_args.items()):
                said = set().union(*(_roots(v) for v in args.values() if isinstance(v, str)))
                if name != tool or not wanted or not wanted <= said or not self.g2_first_page(name, args):
                    continue
                seen, call, read, walked = (self.read_calls.get(mark), dict(args), 0, {mark})
                while True:
                    page = self.paging(name, seen)
                    read += len(self.records_in(seen))
                    if not page or page[3] is None:
                        break
                    faults: list[str] = []
                    nxt = _shape({**call, page[2]: page[3]}, self.schemas.get(name), 'args', faults)
                    key = self.call_mark(name, nxt)
                    if faults or key in walked or key not in self.read_calls:
                        break
                    walked.add(key)
                    seen, call = (self.read_calls[key], nxt)
                first = self.paging(name, self.read_calls.get(mark))
                if not first or not page or page[3] is None:
                    continue
                reach = self.g2_reach(name, self.read_calls.get(mark))
                rest = -(-(min(first[0], reach or first[0]) - read) // max(1, first[1]))
                if rest > 0 and (best is None or rest < best[1]):
                    best = (number, rest, call, seen, read)
            if best:
                todo.append(best)
        spare = self.left() - self.tail() - 1 - 2 * len(self.items)
        spent = 0
        for number, rest, call, seen, read in sorted(todo, key=lambda t: t[1]):
            if rest > min(spare - spent, G2_FINISH_PAGES - spent):
                continue
            walked: set[str] = set()
            while not self.finished and spent < G2_FINISH_PAGES and spent < spare:
                page = self.paging(tool, seen)
                if not page or page[3] is None:
                    break
                faults = []
                call = _shape({**call, page[2]: page[3]}, self.schemas.get(tool), 'args', faults)
                key = self.call_mark(tool, call)
                if faults or key in walked:
                    break
                walked.add(key)
                reply = self.act(tool, call)
                if reply is None:
                    break
                spent += 1
                seen = reply.get('observation')
                self.observe(tool, seen)
                self.read_cache[tool + _dump(call)] = (self.version, self.step, self.show(seen))
            self.trace.append({'kind': 'd6', 'fix': 'r23-pool', 'item': number, 'rest': rest, 'spent': spent, 'left': self.left()})
        return spent

    def g2_first_page(self, name: str, args: dict[str, Any]) -> bool:
        keys = {(self.shapes.get(name) or {}).get('next_arg'), self.page_args.get(name)} - {None}
        for key in keys:
            given = args.get(key)
            if given not in (None, 0, 1) if isinstance(given, int) and (not isinstance(given, bool)) else bool(str(given or '').strip()):
                return False
        return True

    @staticmethod
    def g2_tokens(text: str) -> set[str]:
        return {w[:-1] if len(w) > 3 and w.endswith('s') and (not w.endswith('ss')) else w for w in re.findall('[a-z0-9]+', str(text or '').lower())}

    def g2_bare_args(self, name: str, args: dict[str, Any], ints: bool=False) -> dict[str, Any]:
        keys = {(self.shapes.get(name) or {}).get('next_arg'), self.page_args.get(name)} - {None}
        return {k: v for k, v in args.items() if k not in keys and (not (ints and isinstance(v, int) and (not isinstance(v, bool))))}

    def g2_run(self, name: str, call: dict[str, Any]) -> Any:
        mark = self.call_mark(name, call)
        if mark in self.read_calls:
            return self.read_calls[mark]
        reply = self.act(name, call)
        if reply is None:
            return None
        seen = reply.get('observation')
        self.observe(name, seen)
        self.read_cache[name + _dump(call)] = (self.version, self.step, self.show(seen))
        return seen

    @_soft('')
    def g2_after_search(self, name: str, args: dict[str, Any], observation: Any) -> str:
        plan = self.value_template()
        if not G2_ON or not plan or plan[0] != name or self.finished or not isinstance(observation, dict) or _failed(observation):
            return ''
        field = plan[2]
        if not isinstance(args.get(field), str) or not re.search('[a-z0-9]', args[field], re.I):
            return ''
        first = self.g2_first_page(name, args)
        text = self.g2_reach_note(name, observation) if first else ''
        text += self.g2_short_values(name, args, observation) if first else ''
        text += self.g2_stale(name, args, observation, field) if first else ''
        text += self.g2_lead_cut(name, args, observation, field) if first else ''
        return text + self.g2_twin(name, args, observation, field)

    @_soft('')
    def g2_reach_note(self, name: str, observation: Any) -> str:
        page = self.paging(name, observation)
        reach = self.g2_cut(name, observation)
        cat_key = self.category_key()
        if not page or reach is None or page[0] <= reach or not cat_key:
            return ''
        owners = {self.owner_of(str(r.get(cat_key) or '')) for _, r in self.records_in(observation)} - {0}
        if len(owners) != 1 or owners <= self.g2_reach_told:
            return ''
        self.g2_reach_told |= owners
        spec = ((self.schemas.get(name) or {}).get('properties') or {}).get(page[2]) or {}
        plan = self.g2_cap_plan() if self.brief.get('pick') == 'cheapest' else None
        fixed = ''.join((f'{k}={_dump(v)}, ' for k, v in plan[1].items())) if plan else ''
        lower = f", or list the shelf with {plan[0]} ({fixed}{plan[2]} = the shelf, {plan[3]} = a price; Cairn then lowers that price ceiling itself to the cheapest set the store can show)" if plan else ''
        self.trace.append({'kind': 'd6', 'fix': 'r22-reach', 'tool': name, 'count': page[0], 'reach': reach})
        return f"\n[Cairn] This search matched {page[0]} listings, but the store pages it only to {page[2]}={_dump(spec.get('maximum'))}, so only its first {reach} rows can be shown, in listing order, not by price. The others are out of reach of these words: search with narrower words (another requirement value, or the value with its property's words){lower}."

    @_soft('')
    def g2_short_values(self, name: str='', args: dict[str, Any] | None=None, observation: Any=None) -> str:
        plan = self.value_template()
        if not G2_ON or self.brief.get('pick') != 'cheapest' or not plan or self.finished:
            return ''
        tool, base, field = plan
        cat_key = self.category_key()
        texts = []
        for number in range(1, len(self.items) + 1):
            if number in self.g2_short_done:
                continue
            held = len([n for n in range(1, len(self.items) + 1) if not any((self.owner_of(str((self.rows.get(i) or {}).get(cat_key) or '')) == n for i in self.cart_ids()))]) if cat_key else len(self.items)
            if self.left() - self.tail() - 1 < G2_SHORT_FLOOR + 2 * held:
                return '\n'.join(texts)
            for n, need in self.needs_now():
                label, _, value = (part.strip() for part in need.partition(':'))
                if n != number or not label or not value or len(value) > G2_SHORT_CHARS or not re.search('[a-z0-9]', value, re.I) or need in [m for _, m in self.refs]:
                    continue
                words = [w for w in re.findall('[a-z0-9]+', label.lower())]
                calls = [(name, args or {}, observation)] if name else [(t, a, self.read_calls.get(m)) for m, (t, a) in list(self.read_args.items())]
                due = None
                for t, a, seen in calls:
                    said = _text_words(str(a.get(field) or '')) if t == tool else set()
                    page = self.paging(t, seen) if seen is not None else None
                    reach = self.g2_cut(t, seen) if page else None
                    if value.lower() in said and reach is not None and page[0] > reach and not set(words) <= said:
                        due = (t, a)
                        break
                if not due:
                    continue
                self.g2_short_done.add(number)
                tries = list(dict.fromkeys((f'{value} {label}', f'{value} {words[0]}' if words else '')))
                found = None
                spent = 0
                for query in [q for q in tries if q.strip()]:
                    faults: list[str] = []
                    call = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
                    if faults or self.call_mark(tool, call) in self.read_calls:
                        continue
                    seen = self.g2_run(tool, call)
                    spent += 1
                    if seen is not None and self.records_in(seen):
                        found = (query, call, seen)
                        break
                opened: list[str] = []
                if found:
                    self.searched = (self.searched + [dict(found[1])])[-8:]
                    key = self.category_key()
                    mine = lambda i: bool(key) and self.owner_of(str((self.rows.get(i) or {}).get(key) or '')) == number
                    fits = [self.price_of(i) for i in self.full if mine(i) and self.price_of(i) is not None and all((self.shows_need(i, m) for k, m in self.needs_now() if k == number))]
                    top = min(fits) if fits else float('inf')
                    new = sorted((i for i, _ in self.records_in(found[2]) if mine(i) and i not in self.full and self.buyable(i) and (self.price_of(i) or float('inf')) < top), key=lambda i: (self.price_of(i) or 0.0, i))
                    opened = self.fill_facts(new[:1], self.tail() + 1 + G2_SHORT_FLOOR) if new else []
                self.trace.append({'kind': 'd6', 'fix': '#303', 'item': number, 'value': value, 'query': found[0] if found else None, 'searches': spent, 'opened': len(opened)})
                if found:
                    texts.append(f"[Cairn] A requirement value as short as {value!r} stands in many unrelated listings, so Cairn searched {found[0]!r} (one step):\n" + self.show(found[2]) + ('\n' + '\n'.join(opened) if opened else ''))
                break
        return ('\n' + '\n'.join(texts)) if texts else ''

    @_soft('')
    def g2_stale(self, name: str, args: dict[str, Any], observation: Any, field: str) -> str:
        rows = [i for i, _ in self.records_in(observation)]
        cat_key = self.category_key()
        if not rows or not cat_key or self.left() <= self.tail() + SHORT_KEEP:
            return ''
        mark = self.call_mark(name, args)
        listed = {i for m, seen in self.read_calls.items() if m != mark for i, _ in self.records_in(seen)}
        owner = lambda i: self.owner_of(str((self.rows.get(i) or {}).get(cat_key) or ''))
        owners = {owner(i) for i in rows}
        if not set(rows) <= listed or len(owners) != 1 or 0 in owners:
            return ''
        number = owners.pop()
        if number in self.g2_stale_items or any((owner(i) == number and (self.held_units(i) or 0) > 0 for i in self.cart_ids())):
            return ''
        item = self.items[number - 1]
        noun = item.name if len(item.name.split()) <= 3 else ' '.join(item.name.split()[-2:])
        said = re.sub('[\\s-]+', '', args[field].lower())
        plain = [v for v, _ in self.value_words(number)]
        pointed = [need for _, need in self.refs]
        bare = self.g2_bare_args(name, args, True)
        for n, need in self.needs_now():
            if n != number or need in pointed or ':' not in need:
                continue
            label, value = (part.strip() for part in need.split(':', 1))
            edge = re.search(FLOOR, value, re.I)
            value = edge.group(1).strip() if edge else value if value in plain else ''
            if not label or not value or len(value.split()) > 3 or _codes(value) or re.sub('[\\s-]+', '', value.lower()) in said:
                continue
            if not self.g2_tokens(value) - self.g2_tokens(item.name) - self.g2_tokens(args[field]):
                continue
            extra = label if len(label.split()) <= 2 and _roots(label) - _roots(value) - _roots(item.name) else ''
            query = ' '.join((part for part in (value, extra, noun if _roots(noun) - _roots(value) else '') if part))
            faults: list[str] = []
            call = _shape({**bare, field: query}, self.schemas.get(name), 'args', faults)
            if faults or self.call_mark(name, call) in self.read_calls:
                continue
            self.g2_stale_items.add(number)
            seen = self.g2_run(name, call)
            if seen is None:
                return ''
            got = [i for i, _ in self.records_in(seen)]
            if got:
                self.searched = (self.searched + [dict(call)])[-8:]
            self.trace.append({'kind': 'd6', 'fix': '#192', 'item': number, 'query': query[:60], 'rows': len(got), 'new': len([i for i in got if i not in listed])})
            return f'\n[Cairn] This search listed only listings earlier searches showed. For item {number} Cairn searched {query!r} (one step):\n' + self.show(seen)
        return ''

    @_soft('')
    def g2_lead_cut(self, name: str, args: dict[str, Any], observation: Any, field: str) -> str:
        budget = self.budget
        if not isinstance(budget, (int, float)) or isinstance(budget, bool) or self.left() <= self.tail() + SHORT_KEEP:
            return ''
        pages = [observation] + list(getattr(self, 'paged_obs', None) or [])
        rows = [i for seen in pages for i, _ in self.records_in(seen)]
        if not rows or any((self.price_of(i) is None for i in rows)) or any((self.buyable(i) and self.price_of(i) <= budget for i in rows)):
            return ''
        text = args[field]
        said = set(re.findall('[a-z0-9]+', text.lower()))
        for number in range(1, len(self.items) + 1):
            for value, _ in self.value_words(number):
                parts = re.findall('[a-z0-9]+', value.lower())
                lead, end = (parts[:-2], parts[-2:])
                if len(parts) < G2_LEAD_WORDS or (number, value) in self.g2_cut_done or not re.search('\\d', ' '.join(end)):
                    continue
                if not all((w.isalpha() for w in lead)) or any((re.fullmatch(G2_NOT_UNIT, w) for w in end)) or not set(end) <= said or not set(lead) & said:
                    continue
                self.g2_cut_done.add((number, value))
                kept = [w for w in text.split() if re.sub('[^a-z0-9]', '', w.lower()) not in lead]
                if len(kept) < 2:
                    continue
                query = ' '.join(kept)
                faults: list[str] = []
                call = _shape({**self.g2_bare_args(name, args), field: query}, self.schemas.get(name), 'args', faults)
                seen = None if faults else self.g2_run(name, call)
                if seen is None:
                    return ''
                got, texts = ([seen], [f'{query}: ' + self.show(seen)])
                page = self.paging(name, seen)
                if page and page[3] is not None and page[0] <= 2 * page[1] and self.left() > self.tail() + SHORT_KEEP and (not self.finished):
                    more = _shape({**call, page[2]: page[3]}, self.schemas.get(name), 'args', faults)
                    after = None if faults else self.g2_run(name, more)
                    if after is not None:
                        got.append(after)
                        texts.append(f'{page[2]}={_dump(page[3])}: ' + self.show(after))
                self.paged_obs = list(getattr(self, 'paged_obs', None) or []) + got
                fits = [i for seen in got for i, _ in self.records_in(seen) if self.buyable(i) and self.price_of(i) is not None and self.price_of(i) <= budget]
                self.trace.append({'kind': 'd6', 'fix': '#200', 'item': number, 'from': text[:60], 'to': query[:60], 'pages': len(got), 'fits': fits[:4]})
                return f"\n[Cairn] Every row of this search costs more than the budget. Listings often write {value!r} without its first words, so Cairn ran the same search as {query!r} (one step a page); a row fits only if its record states the requirement:\n" + '\n'.join(texts)
        return ''

    @staticmethod
    def g2_edits(a: str, b: str) -> int:
        last = list(range(len(b) + 1))
        for i, x in enumerate(a, 1):
            row = [i]
            for j, y in enumerate(b, 1):
                row.append(min(last[j] + 1, row[j - 1] + 1, last[j - 1] + (x != y)))
            last = row
        return last[-1]

    def g2_spellings(self, said: set[str]) -> dict[str, str]:
        if self.g2_forms is not None:
            return self.g2_forms
        values = list(dict.fromkeys((v for n in range(1, len(self.items) + 1) for v, _ in self.value_words(n) if len(v.split()) <= 3)))[:G2_TWIN_VALUES]
        words = sorted({w for v in values for w in re.findall('[a-z0-9]+', v.lower()) if w.isalpha() and len(w) >= 3})
        if not words or not set(words) & said:
            return {}
        self.g2_forms = {}
        if self.cost > SPEND_HARD or self.clock() > HUNT_BY:
            return self.g2_forms
        got = self.ask_json(G2_TWIN_ASK + '\n\nREQUIREMENT VALUES: ' + _dump(values) + '\nWORDS: ' + _dump(words), [LIGHT], 600) or {}
        forms = got.get('forms') if isinstance(got.get('forms'), dict) else {}
        for word, others in forms.items():
            word = str(word).lower().strip()
            for other in others if isinstance(others, list) else [others]:
                other = str(other).lower().strip()
                if word not in words or not re.fullmatch('[a-z]{3,}', other) or other[0] != word[0] or other in (word + 's', word + 'es') or word in (other + 's', other + 'es'):
                    continue
                if 1 <= self.g2_edits(word, other) <= G2_TWIN_EDITS:
                    self.g2_forms.setdefault(word, other)
                    self.g2_forms.setdefault(other, word)
        self.trace.append({'kind': 'd6', 'fix': '#198-forms', 'words': len(words), 'forms': dict(list(self.g2_forms.items())[:8])})
        return self.g2_forms

    @_soft('')
    def g2_twin(self, name: str, args: dict[str, Any], observation: Any, field: str) -> str:
        if len(self.g2_twins) >= G2_TWIN_SEARCHES or self.max_steps <= G2_SHORT_TASK or self.left() <= self.tail() + SHORT_KEEP or self.clock() > HUNT_BY:
            return ''
        text = args[field]
        forms = self.g2_spellings(set(re.findall('[a-z0-9]+', text.lower())))
        pairs: list[tuple[str, str]] = []

        def swap(match: Any) -> str:
            word = match.group(0).lower()
            pair = tuple(sorted((word, forms.get(word) or word)))
            if word not in forms or pair in self.g2_twin_pairs:
                return match.group(0)
            pairs.append(pair)
            return forms[word]
        twin = ' '.join((w for w in re.sub('(?<![A-Za-z0-9])[A-Za-z]+(?![A-Za-z0-9])', swap, text).split() if not _codes(w)))
        if not pairs or not twin.strip():
            return ''
        self.g2_twin_pairs.update(pairs)
        faults: list[str] = []
        call = _shape({**self.g2_bare_args(name, args), field: twin}, self.schemas.get(name), 'args', faults)
        mark = '' if faults else self.call_mark(name, call)
        if not mark or mark in self.g2_twins:
            return ''
        self.g2_twins.add(mark)
        seen = self.g2_run(name, call)
        if seen is None:
            return ''
        shown = {i for page in [observation] + list(getattr(self, 'paged_obs', None) or []) for i, _ in self.records_in(page)}
        rows = [i for i, _ in self.records_in(seen)]
        new = [i for i in rows if i not in shown]
        self.trace.append({'kind': 'd6', 'fix': '#198', 'from': text[:60], 'to': twin[:60], 'rows': len(rows), 'new': new[:8]})
        if not new:
            return ''
        self.searched = (self.searched + [dict(call)])[-8:]
        return f'\n[Cairn] Listings may spell a word of this search the other common way; the same search as {twin!r} shows:\n' + self.show(seen)

    @_soft('')
    def g2_whole_pool(self, name: str, args: dict[str, Any], observation: Any, plan: tuple[int, int, str, Any], pages: int) -> str:
        if not G2_ON or self.g2_pool_done or self.brief.get('pick') != 'cheapest' or len(self.items) != 1 or pages <= 2:
            return ''
        needs = [need for n, need in self.needs_now() if n == 1 and not self.g2_stock_need(need)]
        plain = [v for v, _ in self.value_words(1)]
        pointed = [need for _, need in self.refs]
        if not needs or len(plain) != len(needs) or any((need in pointed or re.search(FLOOR, need.split(':', 1)[-1].strip(), re.I) for need in needs)):
            return ''
        wanted = set().union(*(_roots(v) for v in plain))
        said = set().union(*(_roots(v) for v in args.values() if isinstance(v, str)))
        reserve = self.tail() + self.msgs_free() + OPEN_LATER * len(self.items) + HUNT_KEEP // 2
        if not wanted or self.clock() > HUNT_BY + HUNT_GRACE:
            return ''
        stem = ''
        if not wanted <= said:
            template = self.value_template()
            item = self.items[0]
            noun = item.name if len(item.name.split()) <= 3 else ' '.join(item.name.split()[-2:])
            stem = ' '.join(plain + ([noun] if _roots(noun) - wanted else []))
            if not template or self.g2_stem_tried or self.left() - reserve < 2 or self.g2_reach(name, observation) is not None:
                return ''
            self.g2_stem_tried = True
            tool, base, field = template
            faults: list[str] = []
            call = _shape({**base, field: stem}, self.schemas.get(tool), 'args', faults)
            seen = None if faults else self.g2_run(tool, call)
            first = self.paging(tool, seen) if seen is not None else None
            self.trace.append({'kind': 'd6', 'fix': '#208', 'query': stem[:60], 'count': first[0] if first else len(self.records_in(seen)) if seen is not None else None})
            if seen is None or not self.records_in(seen):
                return ''
            self.searched = (self.searched + [dict(call)])[-8:]
            self.paged_obs.append(seen)
            if not first or first[3] is None or first[0] <= first[1] or self.price_sorted(seen) or self.g2_reach(tool, seen) is not None:
                return f"\n[Cairn searched {stem!r} (one step): every requirement value with the item's name. It lists:\n" + self.show(seen)
            name, args, observation, plan = (tool, call, seen, first)
            pages = -(-(plan[0] - plan[1]) // max(1, plan[1]))
        reach = self.g2_reach(name, observation)
        if reach is not None and reach < plan[0]:
            pages = min(pages, -(-(reach - plan[1]) // max(1, plan[1])))
        if pages <= 0 or pages > HUNT_STEPS or pages > self.left() - reserve:
            return f"\n[Cairn searched {stem!r} (one step): every requirement value with the item's name. It lists:\n" + self.show(observation) if stem else ''
        self.g2_pool_done = True
        count, shown, param, value = plan
        tokens: set[str] = set()
        read = 0
        while value is not None and read < pages and not self.finished and _dump(value) not in tokens:
            tokens.add(_dump(value))
            faults = []
            call = _shape({**args, param: value}, self.schemas.get(name), 'args', faults)
            reply = None if faults else self.act(name, call)
            seen = reply.get('observation') if reply is not None else None
            if seen is None or _failed(seen):
                break
            read += 1
            self.observe(name, seen)
            self.paged_obs.append(seen)
            self.read_cache[name + _dump(call)] = (self.version, self.step, self.show(seen))
            after = self.paging(name, seen)
            value = after[3] if after else None
        rows = {i for page in [observation] + self.paged_obs for i, _ in self.records_in(page)}
        cheap = sorted(((self.price_of(i), i) for i in rows if self.buyable(i) and self.price_of(i) is not None))[:2 * CHEAPER_SHOWN]
        title = self.title_key()
        self.trace.append({'kind': 'd6', 'fix': '#202', 'count': count, 'pages': pages, 'read': read, 'rest': value is not None, 'cheap': [i for _, i in cheap[:4]], 'left': self.left(), 'stem': bool(stem)})
        if not read:
            return ''
        told = 'every listing it matched is now read' if value is None and len(rows) >= count else f'{len(rows)} of its {count} rows are read' + ('; the store pages no further, so the rest are reachable only through narrower words' if value is None else '')
        lines = [f'{i} ({p:g}) ' + str((self.rows.get(i) or {}).get(title) or '')[:80] for p, i in cheap]
        head = f"\n[Cairn searched {stem!r} (one step): every requirement value with the item's name; page 1:\n" + self.show(observation) + '\n' if stem else '\n'
        return head + f'[Cairn read the further pages of this search itself, {read} pages, one step a page: {told}.]\nCheapest buyable rows of the whole search:\n' + '\n'.join(lines) + '\nRead the records of the cheapest of these before choosing.'
    def g2_checkable(self, number: int) -> bool:
        item = self.items[number - 1]
        pointed = [need for _, need in self.refs]
        for n, need in self.needs_now():
            value = need.split(':', 1)[-1]
            if n != number or need in pointed or re.search(G2_REACH_IF, value, re.I) or self.g3_link_need(number, value):
                continue
            if re.search(G2_REACH_NOT, value, re.I):
                return False
        words = lambda text: {w for w in self.g2_tokens(text) if w in _roots(w) or w.isdigit()}
        names = [r for r in (words(item.name), words(item.shelf or '')) if r]
        for rule in self.brief.get('rules') or []:
            text = str(rule)
            if any((r <= self.g2_tokens(text) for r in names)) and re.search('\\d', text) and re.search(G2_REACH_NOT, text, re.I):
                return False
        return True

    def g2_reach_pairs(self) -> list[tuple[int, int, set[str]]]:
        if not G2_ON or self.brief.get('pick') != 'cheapest' or not self.bound or not self.price_key or not hasattr(self, 'g3_screen'):
            return []
        index = self.fit_index()
        out = []
        for part, main in self.bound:
            system = self.link_system(part, main, index)
            if system and system[0] == part and self.g2_checkable(part) and self.g2_checkable(main):
                out.append((part, main, set(system[2])))
        whole = {m for _, m, _ in out if all((any((p == q and m == n for q, n, _ in out)) for p, n in self.bound if n == m))}
        return [pair for pair in out if pair[1] in whole]

    def g2_reach_screen(self, ident: str, number: int) -> bool:
        said = self.g2_reach_words.get(ident, []) if ident not in self.full else []
        skip = set()
        for n, need in self.needs_now():
            if n != number or ':' not in need:
                continue
            value = need.split(':', 1)[1].strip()
            if re.search(G2_REACH_IF, value, re.I) or any((self.g2_tokens(alt) <= words for alt in self.g3_alts(value) for words in said)):
                skip.add(need)
        return self.g3_screen(ident, number, skip)

    def g2_reach_sets(self, main: int, parts: list[int], index: dict[str, Any]) -> list[tuple[float, list[str]]]:
        systems = {p: self.link_system(p, main, index) for p in parts}
        shelves = {p: sorted((i for i in self.item_ids(p) if self.price_of(i) is not None and self.buyable(i) and self.g2_reach_screen(i, p)), key=lambda i: (self.price_of(i) or 0.0, i)) for p in parts}
        out: list[tuple[float, list[str]]] = []
        for device in self.item_ids(main):
            price = self.price_of(device)
            if price is None or not self.buyable(device) or not self.g2_reach_screen(device, main):
                continue
            total, picks = (price * self.items[main - 1].qty, [device])
            for p in parts:
                fit = next((i for i in shelves[p] if i not in picks and self.g3_part_fits(i, device, p, systems[p], index)), None)
                if not fit:
                    picks = []
                    break
                picks.append(fit)
                total += (self.price_of(fit) or 0.0) * self.items[p - 1].qty
            if picks:
                out.append((total, picks))
        out.sort(key=lambda o: (o[0], o[1]))
        return out

    @_soft('')
    def g2_screened_sets(self, main: int, parts: list[int], index: dict[str, Any]) -> str:
        scope = {(p, m) for p, m, _ in self.g2_reach_pairs()}
        if not parts or any(((p, main) not in scope for p in parts)):
            return ''
        sets = self.g2_reach_sets(main, parts, index)[:SET_SHOWN]
        if not sets:
            return ''
        return 'lowest whole sets seen that fit by series and show the plain requirements (conditions between items not yet checked): ' + '; '.join((f"{' + '.join(p)} = {t:g}" for t, p in sets))

    def g2_reach_page(self, tool: str, call: dict[str, Any], query: str) -> tuple[Any, int]:
        mark = self.call_mark(tool, call)
        spent = 0
        if mark in self.read_calls:
            seen = self.read_calls[mark]
        else:
            reply = self.act(tool, call)
            if reply is None:
                return (None, 0)
            spent = 1
            seen = reply.get('observation')
            self.observe(tool, seen)
        words = self.g2_tokens(query)
        for ident, _ in self.records_in(seen):
            self.g2_reach_words.setdefault(ident, []).append(words)
        return (seen, spent)

    def g2_reach_queries(self, number: int) -> list[str]:
        label = self.g2_label_words(number)
        plain = [v for v, _ in self.value_words(number) if len(v.split()) <= 3 and not re.search(G2_REACH_IF, v, re.I)]
        alts: list[str] = []
        for n, need in self.needs_now():
            parts = self.g3_alts(need.split(':', 1)[1]) if n == number and ':' in need and not re.search(G2_REACH_IF, need, re.I) else []
            if 2 <= len(parts) <= G2_REACH_ALTS and all((len(p.split()) <= 3 for p in parts)):
                alts = parts
                break
        heads = [' '.join(plain + [alt]) for alt in alts] or [' '.join(plain)]
        return list(dict.fromkeys((' '.join([h] + label).strip() for h in heads if h.strip() or label)))

    @_soft('')
    def g2_set_reach(self, moved: str) -> str:
        if not moved or self.g2_reached or self.finished:
            return ''
        pairs = self.g2_reach_pairs()
        plan = self.value_template()
        if not pairs or not plan:
            return ''
        self.g2_reached = True
        tool, base, field = plan
        room = min(G2_REACH_STEPS, self.left() - self.tail() - HUNT_KEEP - self.msgs_free() - OPEN_LATER * len(self.items))
        if room < G2_REACH_MIN:
            self.trace.append({'kind': 'd6', 'fix': '#249', 'room': room})
            return ''
        spent = 0
        self.env_gap = OPEN_GAP
        mains = sorted({m for _, m, _ in pairs})
        for main in mains:
            for query in self.g2_reach_queries(main):
                faults: list[str] = []
                call = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
                walked: set[str] = set()
                while not faults and spent < min(G2_REACH_DEVICE, room) and not self.finished and self.call_mark(tool, call) not in walked:
                    walked.add(self.call_mark(tool, call))
                    seen, cost = self.g2_reach_page(tool, call, query)
                    spent += cost
                    page = self.paging(tool, seen) if seen is not None else None
                    if not page or page[3] is None:
                        break
                    call = _shape({**call, page[2]: page[3]}, self.schemas.get(tool), 'args', faults)
        index = self.fit_index()
        cheapest: dict[tuple[int, str], float] = {}
        for part, main, families in pairs:
            stems = {self.g3_series_stem(f) for f in families if len(re.sub('[^a-z]', '', self.g3_series_stem(f).lower())) >= 2}
            for i in self.item_ids(main):
                price = self.price_of(i)
                if price is None or not self.buyable(i) or not self.g2_reach_screen(i, main):
                    continue
                named = set((index['marks'].get(i) or {}).get('named') or [])
                for family in {c for c in named if c in families or (self.g3_series_stem(c) in stems and c != self.g3_series_stem(c))}:
                    cheapest[part, family] = min(cheapest.get((part, family), price), price)
        low = min(cheapest.values()) if cheapest else 0.0
        kept = sorted((k for k in cheapest if cheapest[k] <= G2_REACH_SPREAD * low), key=lambda k: (cheapest[k], k))
        walks: list[tuple[str, dict[str, Any]] | None] = []
        for part, family in kept:
            query = ' '.join([family] + [v for v, _ in self.value_words(part) if len(v.split()) <= 3 and not re.search(G2_REACH_IF, v, re.I)] + self.g2_label_words(part))
            faults = []
            call = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
            walks.append(None if faults else (query, call))
        for _ in range(G2_REACH_PAGES):
            for n, walk in enumerate(walks):
                if walk is None or spent >= room or self.finished:
                    continue
                seen, cost = self.g2_reach_page(tool, walk[1], walk[0])
                spent += cost
                page = self.paging(tool, seen) if seen is not None else None
                faults = []
                nxt = _shape({**walk[1], page[2]: page[3]}, self.schemas.get(tool), 'args', faults) if page and page[3] is not None else None
                walks[n] = (walk[0], nxt) if nxt and not faults else None
        self.env_gap = ENV_GAP
        index = self.fit_index()
        lines: list[str] = []
        for main in mains:
            parts = [p for p, m, _ in pairs if m == main]
            sets = self.g2_reach_sets(main, parts, index)[:SET_SHOWN]
            if sets:
                lines.append(f"lowest whole sets of the {self.items[main - 1].name} and its parts that fit by series and show the plain requirements (conditions between items not yet checked): " + '; '.join((f"{' + '.join(p)} = {t:g}" for t, p in sets)))
            for n in [main] + parts:
                rows = sorted(((self.price_of(i), i) for i in self.item_ids(n) if self.buyable(i) and self.price_of(i) is not None and self.g2_reach_screen(i, n)))[:G2_REACH_ROWS]
                if rows:
                    lines.append(f'cheapest rows of the {self.items[n - 1].name} that show its plain requirements: ' + ', '.join((f'{i} ({p:g})' for p, i in rows)))
        self.trace.append({'kind': 'd6', 'fix': '#249', 'room': room, 'spent': spent, 'series': [f'{f}:{cheapest[p, f]:g}' for p, f in kept][:8], 'sets': lines[:1]})
        if not lines:
            return ''
        return f'\n[Cairn searched {spent} more pages (one step each) for whole sets: the pick counts the whole order and each part must be of the series its device takes, so compare whole sets, not single lines]\n' + '\n'.join(lines)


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
        self.g3_set_tries = 0
        self.g3_sets_tried: set[str] = set()
        self.g3_pin_seen: set[str] = set()
        self.g3_figure_held: set[str] = set()
        self.g3_car_swept: dict[int, int] = {}
        self.g3_ref_holds = 0
        self.g3_named_done: set[int] = set()
        self.g3_decline_read = False
        self.g3_car_held: set[str] = set()
        self.g3_car_seen: set[str] = set()
        self.g3_car_declined = False
        self.g3_car_opened: set[str] = set()
        self.g3_fit_read = False
        self.g3_hits_done: set[str] = set()
        self.g3_vpaged: set[tuple[int, str]] = set()
        self.g3_shelf_told: set[str] = set()
        self.g3_label_memo: tuple[int, set[frozenset[str]]] = (-1, set())
        self.g3_alien_memo: dict[str, tuple[int, bool]] = {}
        self.g3_in_shows = False
        self.g3_proofs_seen: set[str] = set()
        self.g3_kin_done = 0
        self.g3_variant_once: set[str] = set()
        self.g3_cart_noted: set[str] = set()
        self.g3_ovr_done: set[str] = set()
        self.g3_ovr_gaps: dict[str, list[str]] = {}
        self.g3_stated_hunted = False
        self.g3_text_swapped: dict[str, int] = {}
        self.g3_text_swaps = 0
        self.g3_text_keeps = 0
        self.g3_switch_done = False
        self.g3_kin_offered: set[str] = set()
        self.g3_fits_offered = False
        self.g3_gap_swaps = 0


    @staticmethod
    def g3_bare(text: Any) -> str:
        return re.sub('[^a-z0-9]', '', str(text or '').lower())

    def g3_owns(self, item: Any, label: str) -> bool:
        bare = self.g3_bare(label) if G3_ON else ''
        if bare:
            exact = [it for it in self.items if bare in (self.g3_bare(it.shelf), self.g3_bare(it.name))]
            if exact:
                return item in exact
        if self.g3_alien_label(label):
            return False
        return self.owns(item, label)

    def g3_line_item(self, ident: str) -> int:
        cat_key = self.category_key()
        label = str((self.rows.get(ident) or {}).get(cat_key) or '') if cat_key else ''
        owners = [n for n, item in enumerate(self.items, 1) if label and self.g3_owns(item, label)]
        if len(owners) == 1:
            return owners[0]
        return 1 if len(self.items) == 1 else 0

    @staticmethod
    def g3_word(word: str) -> str:
        if re.search('(?:ch|sh|ss|x|z)es$', word):
            return word[:-2]
        return word[:-1] if len(word) > 3 and word.endswith('s') and not word.endswith('ss') and word.isalpha() else word

    def g3_tokens(self, text: str, wanted: bool=False) -> tuple[set[float], set[str]]:
        low = re.sub('(?<=\\d),(?=\\d{3}\\b)', '', str(text or '').lower())
        numbers = {float(n) for n in re.findall('\\d+(?:\\.\\d+)?', low)}
        units = {m.group(1) for m in re.finditer('\\d\\s*-?\\s*([a-z]{1,3})(?![a-z])', low)} if wanted else set()
        words = {self.g3_word(w) for w in re.findall('[a-z][a-z0-9]*', low) if len(w) >= 2 and not re.match(G3_STOP, w) and w not in units}
        return numbers, words

    def g3_holds(self, value: str, text: str) -> bool:
        want_n, want_w = self.g3_tokens(value, True)
        if not want_n and not want_w:
            return False
        have_n, have_w = self.g3_tokens(text)
        return want_n <= have_n and want_w <= have_w

    @staticmethod
    def g3_alts(value: str) -> list[str]:
        parts = re.split('\\s+or\\s+|\\s*/\\s*' + ('|\\s*,\\s*' if re.search('\\bor\\b', value) else ''), value.strip())
        return [p.strip() for p in parts if p and p.strip()] or [value.strip()]

    @staticmethod
    def g3_key_names(prop: str, key: str) -> bool:
        return _names(_spelled(prop), _spelled(key)) or _names(_spelled(key), _spelled(prop))

    def g3_link_need(self, number: int, value: str) -> bool:
        return any(({w for w in _stem(other.name) if len(w) >= 4} | {w for w in _stem(other.shelf or '') if len(w) >= 4}) & _stem(value) for k, other in enumerate(self.items, 1) if k != number)

    @staticmethod
    def g3_texts(record: Any) -> list[str]:
        out: list[str] = []
        for key, value in (record or {}).items() if isinstance(record, dict) else []:
            if isinstance(value, str):
                out.append(value)
            elif isinstance(value, dict):
                out += [f'{_words(k)} {v}' for k, v in value.items() if isinstance(v, (str, int, float)) and not isinstance(v, bool)]
        return out

    def g3_cost(self, ident: str, units: int) -> float | None:
        price = self.price_of(ident)
        return None if price is None else price * units


    def g3_screen(self, ident: str, number: int, skip: Any=(), loose: bool=False) -> bool:
        record = self.full.get(ident) or self.rows.get(ident) or {}
        block = _fact_block(self.full.get(ident) or {}) or {}
        text = ' '.join(self.g3_texts(record))
        refs = {need for _, need in self.refs}
        for owner, need in self.needs_now():
            prop, _, value = need.partition(':')
            prop, value = prop.strip(), value.strip()
            if owner == number and need not in refs and value and ident in self.full and not self.g3_pf_shown(ident, need):
                return False
            if owner != number or need in refs or not value or re.search(G3_COMPARE, value.lower()) or self.g3_link_need(number, value):
                continue
            if need in skip or (loose and re.search(G3_COND, value.lower())):
                continue
            shown = False
            if ident not in self.full and self.g3_searched_for(ident, value):
                continue
            for alt in self.g3_alts(value):
                if re.search('\\d', alt) and block and not (loose and not re.match('\\d', alt)):
                    shown = any(self.g3_holds(alt, f'{_words(k)} {v}') for k, v in block.items() if self.g3_key_names(prop, k))
                else:
                    shown = self.g3_holds(alt, text)
                if shown:
                    break
            if not shown:
                return False
        return True

    def g3_part_fits(self, part_id: str, device: str, part: int, system: Any, index: dict[str, Any]) -> bool:
        marks = index['marks']
        codes = (marks.get(device) or {}).get('codes') or []
        bars = (marks.get(part_id) or {}).get('bars') or []
        if any(_code_hit(p, c) for p in self.fit_set(part_id, index) for c in codes) and not any(_code_hit(p, c) for p in bars for c in codes):
            return True
        if system:
            carried, namer = (part_id, device) if system[0] == part else (device, part_id)
            return self.link_holds(carried, namer, system[2], index) is True
        return False

    def g3_sets(self, main: int, parts: list[int], index: dict[str, Any]) -> list[tuple[float, list[str]]]:
        systems = {p: self.link_system(p, main, index) for p in parts}
        shelves = {p: sorted((i for i in self.item_ids(p) if self.price_of(i) is not None and self.buyable(i) and self.g3_screen(i, p)), key=lambda i: (self.price_of(i) or 0.0, i)) for p in parts}
        out: list[tuple[float, list[str]]] = []
        for device in self.item_ids(main):
            mark = index['marks'].get(device) or {}
            price = self.price_of(device)
            if not (mark.get('codes') or mark.get('named')) or price is None or not self.buyable(device) or not self.g3_screen(device, main):
                continue
            total = price * self.items[main - 1].qty
            picks = [device]
            for p in parts:
                fit = next((i for i in shelves[p] if i not in picks and self.g3_part_fits(i, device, p, systems[p], index)), None)
                if not fit:
                    picks = []
                    break
                picks.append(fit)
                total += (self.price_of(fit) or 0.0) * self.items[p - 1].qty
            if picks:
                out.append((total, picks))
        out.sort(key=lambda o: (o[0], o[1]))
        return out

    def g3_judge(self, planned: dict[str, int]) -> bool:
        judges = self.judges(SPEND_HARD)
        if not judges or self.no_credit:
            return False
        prompt = CHECK + '\n\nREQUEST:\n' + self.request + '\n\nREQUIREMENTS IN FORCE:\n' + self.ledger()
        prompt += '\n\nCART (planned, judge these listings as if they were carted at these quantities):\n' + ', '.join(f'{i} x {n}' for i, n in planned.items())
        prompt += "\n\nRECORDS OF THE CART'S LISTINGS:\n" + '\n'.join(f'{i}: ' + ('SOLD OUT (the store says it can no longer be bought). ' if self.sold_out(i) else '') + self.record_of(i) for i in planned)
        got = self.ask_json(prompt, judges, 3000)
        self.trace.append({'kind': 'd6', 'fix': '#139', 'judge': _clip(got, 120)})
        return bool(got) and got.get('ok') is True

    def g3_after_check(self, verdict: str, trimmed: str) -> tuple[str, str]:
        if not verdict:
            text, hold = self.g3_gap_swap()
            return (text, trimmed) if hold else (verdict, trimmed + text)
        if self.clock() > WIND_DOWN:
            return (verdict, trimmed)
        text, hold = self.g3_whole_set(True)
        if not text:
            return (verdict, trimmed)
        return (text, trimmed) if hold else ('', trimmed + text)

    @_soft(('', False))
    def g3_whole_set(self, rejected: bool=False) -> tuple[str, bool]:
        if not G3_ON or self.brief.get('pick') != 'cheapest' or not self.bound or self.g3_set_tries >= G3_SET_TRIES:
            return ('', False)
        cart_tool = self.roles.get('cart')
        if not cart_tool or self.clock() > G3_SET_BY or self.model_room() < G3_SET_MODEL or self.rushed() or not self.judges(SPEND_HARD) or self.left() <= self.tail() + G3_SET_ROOM + 1:
            return ('', False)
        index = self.fit_index()
        cart = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        units = {i: self.held_units(i) or 0 for i in cart}
        plan = None
        for main in sorted({m for _, m in self.bound}):
            parts = sorted({p for p, m in self.bound if m == main})
            lines = {n: [i for i in cart if i in self.item_ids(n)] for n in [main] + parts}
            held = [ids[0] for ids in lines.values() if len(ids) == 1]
            if len(held) != len(lines) or len(set(held)) != len(held):
                continue
            costs = [self.g3_cost(i, units[i]) for i in held]
            others = {i: units[i] for i in cart if i not in held}
            rest = [self.g3_cost(i, n) for i, n in others.items()]
            if None in costs or (isinstance(self.budget, (int, float)) and None in rest):
                continue
            now = sum(c for c in costs if c is not None)
            for total, picks in self.g3_sets(main, parts, index):
                key = '|'.join(picks)
                if total >= now - 1e-09:
                    break
                if key in self.g3_sets_tried or picks == held:
                    continue
                planned = {**others, **{i: self.items[n - 1].qty for i, n in zip(picks, [main] + parts)}}
                if isinstance(self.budget, (int, float)):
                    if self.brief.get('budget_scope') == 'each':
                        if any((self.price_of(i) or 0.0) > self.budget + 1e-09 for i in picks):
                            continue
                    elif sum(c for c in rest if c is not None) + total > self.budget + 1e-09:
                        continue
                plan = (main, parts, held, picks, total, now, planned, key)
                break
            if plan:
                break
        if not plan:
            return ('', False)
        main, parts, held, picks, total, now, planned, key = plan
        drop = [i for i in held if i not in picks]
        calls = self.cart_calls(planned, drop)
        if not calls:
            return ('', False)
        unread = [i for i in picks if i not in self.full]
        if rejected and unread:
            return ('', False)
        side = self.roles.get('compare') and self.compare_target() and self.compare_facts() is True and len(unread) >= 2
        opens = -(-len(unread) // min(G3_SET_OPENS, max(2, self.compare_room()))) if side else len(unread)
        if self.left() <= opens + len(calls) + self.tail() + G3_SET_ROOM:
            return ('', False)
        self.g3_set_tries += 1
        self.g3_sets_tried.add(key)
        self.trace.append({'kind': 'd6', 'fix': '#139', 'set': picks, 'was': held, 'cost': [round(total, 2), round(now, 2)], 'unread': unread, 'after_refusal': rejected})
        if unread:
            self.fill_facts(unread, len(calls) + self.tail() + G3_SET_ROOM)
            prices = [self.price_of(i) for i in picks]
            again = None if None in prices else sum((p or 0.0) * self.items[n - 1].qty for p, n in zip(prices, [main] + parts))
            if any(i not in self.full for i in unread) or not all(self.g3_screen(i, n) and self.buyable(i) for i, n in zip(picks, [main] + parts)) or again is None or again >= now - 1e-09 or (isinstance(self.budget, (int, float)) and self.brief.get('budget_scope') != 'each' and sum((self.price_of(i) or 0.0) * n for i, n in planned.items()) > self.budget + 1e-09):
                self.trace.append({'kind': 'd6', 'fix': '#139', 'screened_out': picks})
                return ('', False)
        if self.left() <= len(calls) + self.tail() + G3_SET_ROOM - 1 or not self.g3_judge(planned):
            return ('', False)
        calls = self.cart_calls(planned, drop) or []
        done: list[str] = []
        said: list[str] = []
        clean = bool(calls)
        last: Any = None
        replies: list[str] = []
        for args in calls:
            faults: list[str] = []
            args = _shape(args, self.schemas.get(cart_tool), 'args', faults)
            if faults:
                clean = False
                break
            reply = self.act(cart_tool, args)
            if reply is None or self.finished:
                clean = False
                break
            self.note_cart(cart_tool, args)
            last = reply.get('observation')
            self.cart_said = _dump(last)
            replies.append(self.cart_said)
            loose = self.loose_lines(last)
            note = self.observe(cart_tool, last)
            if note or loose or _failed(last):
                clean = False
            done.append(_dump(args))
            said.append(self.show(last)[:600])
        if not done:
            self.trace.append({'kind': 'd6', 'fix': '#139', 'swap_failed': picks})
            return ('', False)
        self.recent = []
        self.dropped.update(i for i in drop if i not in self.cart_lines)
        self.dropped.difference_update(picks)
        kept = [i for i in self.cart_ids() if not self.sold_out(i) and i not in self.dropped]
        if len(kept) >= len(self.built):
            self.built = kept
        shown = ' '.join(replies)
        faults = (self.fit_faults() + self.line_faults()) if clean else []
        go = clean and len(done) == len(calls) and all(i in shown for i in picks) and not faults
        self.trace.append({'kind': 'd6', 'fix': '#139', 'swapped': picks, 'calls': len(done), 'go': go})
        verb = 'swapped' if go else 'sent the cart calls that swap'
        text = f"Cairn {verb} the {self.items[main - 1].name} and its part line(s) for the cheapest fitting set it has seen: {', '.join(held)} ({now:g}) -> {', '.join(picks)} ({total:g}); an independent check of the planned cart said it meets every requirement. Cart calls: {'; '.join(done)}. Store reply: {' | '.join(said) or 'none'}"
        if go:
            return ('\n[Cairn] ' + text + '.', False)
        return (text + ('. Cart faults now: ' + '; '.join(faults[:4]) if faults else '') + '. Check the cart against the request, fix it if the store refused anything, then check out.', True)


    def g3_link_opened(self, about: str, words: str) -> list[str]:
        if not G3_ON or not str(words or '').strip():
            return self.opened_shop(about)
        try:
            own = self.opened_shop(words)
            skipped = [i for i in self.opened_shop(about) if i not in own]
        except Exception as exc:
            self.trace.append({'kind': 'soft_crash', 'where': 'g3_link_opened', 'error': f'{type(exc).__name__}: {exc}'[:300]})
            return self.opened_shop(about)
        if skipped:
            self.trace.append({'kind': 'd6', 'fix': '#146', 'link_skip': skipped[:3]})
        return own

    def g3_link_rows(self, rows: list[str], about: str, words: str) -> list[str]:
        first = rows[:2]
        if not G3_ON:
            return first
        try:
            numbers = self.g3_tokens(words)[0] or self.g3_tokens(about)[0]
            title = self.title_key()
            shows = lambda i, whole: numbers <= self.g3_tokens(' '.join(self.g3_texts(self.rows.get(i) or {})) if whole else str((self.rows.get(i) or {}).get(title) or ''))[0]
            if not numbers or any(shows(i, True) for i in first):
                return first
            extra = next((i for i in rows[2:] if title and shows(i, False)), None) or next((i for i in rows[2:] if shows(i, True)), None)
        except Exception as exc:
            self.trace.append({'kind': 'soft_crash', 'where': 'g3_link_rows', 'error': f'{type(exc).__name__}: {exc}'[:300]})
            return first
        if not extra:
            return first
        self.trace.append({'kind': 'd6', 'fix': '#146', 'link_row': extra})
        return first + [extra]


    def g3_states(self, ident: str, number: int) -> bool:
        block = _fact_block(self.full.get(ident) or {}) or {}
        if not block:
            return False
        refs = {need for _, need in self.refs}
        counted = 0
        for owner, need in self.needs_now():
            if owner != number:
                continue
            prop, _, value = need.partition(':')
            prop, value = prop.strip(), value.strip()
            if self.g3_link_need(number, value):
                continue
            if need in refs:
                got = str(self.ref_values.get(need) or '').strip()
                if not got or got.lower().startswith('as stated on') or re.search('\\b(?:unlike|other than|different|not)\\b', value.lower()):
                    return False
                value = got
            keys = [k for k in block if _names(_spelled(prop), _spelled(k))]
            bound = self.g3_bound(need) if need not in refs else None
            if bound and bound['dir']:
                figures = [[f for f in self.g3_figures(str(block[k]), bound['unit'])] for k in keys]
                if not any(f and all(self.g3_inside(x, bound) for x in f) for f in figures):
                    return False
                counted += 1
                continue
            if not prop or not value or re.search(G3_COMPARE, value.lower()):
                return False
            if not any(self.g3_holds(alt, f'{_words(k)} {block[k]}') for alt in self.g3_alts(value) for k in keys):
                return False
            counted += 1
        return counted > 0

    def g3_acc_codes(self, acc: str, part: int, system: Any, index: dict[str, Any]) -> list[str]:
        return sorted(self.fit_set(acc, index))

    def g3_contradicts(self, device: str, number: int) -> bool:
        block = _fact_block(self.full.get(device) or {}) or {}
        refs = {need for _, need in self.refs}
        for owner, need in self.needs_now() if block else []:
            prop, _, value = need.partition(':')
            prop, value = prop.strip(), value.strip()
            if owner != number or need in refs or not prop or not value or self.g3_link_need(number, value):
                continue
            keys = [k for k in block if self.g3_key_names(prop, k)]
            if not keys:
                continue
            bound = self.g3_bound(need)
            if bound:
                figures = [f for k in keys for f in self.g3_figures(str(block[k]), bound['unit'])]
                if figures and bound['dir'] and all(not self.g3_inside(f, bound) for f in figures):
                    return True
                continue
            if re.search(G3_COMPARE, value.lower()):
                continue
            if not any(self.g3_holds(alt, f'{_words(k)} {block[k]}') for alt in self.g3_alts(value) for k in keys):
                return True
        return False

    def g3_pins(self, main: int, index: dict[str, Any]) -> list[tuple[int, list[str], dict[str, list[str]], Any]]:
        out = []
        for part in sorted({p for p, m in self.bound if m == main}):
            system = self.link_system(part, main, index)
            pinned = [i for i in self.item_ids(part) if i in self.full and self.buyable(i) and self.g3_states(i, part)]
            codes = {i: self.g3_acc_codes(i, part, system, index) for i in pinned}
            if not pinned or not all(codes.values()):
                continue
            first = codes[pinned[0]]
            shared = [c for c in first if all(any(_code_hit(p, c) or _code_hit(c, p) for p in codes[o]) for o in pinned[1:])]
            if not shared:
                continue
            out.append((part, pinned, codes, system))
        return out

    @staticmethod
    def g3_pin_shared(pinned: list[str], codes: dict[str, list[str]]) -> bool:
        first = codes.get(pinned[0]) or []
        return any(all(any(_code_hit(p, c) or _code_hit(c, p) for p in codes.get(o) or []) for o in pinned[1:]) for c in first)

    def g3_pin_devices(self, main: int, pins: list[Any], index: dict[str, Any]) -> list[str]:
        cart = self.cart_ids()
        qty = self.items[main - 1].qty
        ranked = []
        for device in self.item_ids(main):
            price = self.price_of(device)
            if not self.buyable(device) or self.g3_contradicts(device, main):
                continue
            if isinstance(self.budget, (int, float)) and price is not None and price * (1 if self.brief.get('budget_scope') == 'each' else qty) > self.budget + 1e-09:
                continue
            lines = [any(self.g3_part_fits(acc, device, part, system, index) for acc in pinned) for part, pinned, _, system in pins]
            if not any(lines):
                continue
            ranked.append(((device not in cart, not all(lines), not self.g3_states(device, main), device not in self.full, price if price is not None else float('inf')), device))
        return [d for _, d in sorted(ranked)][:G3_PIN_SHOWN]

    @_soft(list)
    def g3_pin_lines(self, short: bool=False) -> list[str]:
        if not G3_ON or short or not self.bound or self.clock() > HUNT_BY:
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
                accs = '; '.join(f"{i} fits {', '.join(codes[i][:4])}" for i in pinned[:G3_PIN_ACCS]) + (f' (+{len(pinned) - G3_PIN_ACCS} more)' if len(pinned) > G3_PIN_ACCS else '')
                lead = 'the only ' + self.items[part - 1].name + ' read whose attributes state every requirement' if len(pinned) == 1 else f'the {self.items[part - 1].name} listings read whose attributes state every requirement'
                out.append(f'[fit hint] {lead}: {accs}. {name} listings these accessories fit are candidates (any {name} listing that meets its own requirements and fits the cart\'s accessories is fine)')
            if devices:
                cart = self.cart_ids()
                tags = [d + (' (in the cart)' if d in cart else '') + (' (states every requirement)' if self.g3_states(d, main) else '' if d in self.full else ' (not read yet)') for d in devices]
                out.append(f'candidate {name} listings seen that carry those codes, best first: ' + ', '.join(tags))
            else:
                out.append(f'no candidate {name} listing seen so far carries those codes without breaking one of its own requirements or the budget (only a hint: keep any {name} that meets its requirements and fits the cart)')
            mark = _dump([main, [(p, a) for p, a, _, _ in pins], devices])
            if mark not in self.g3_pin_seen:
                self.g3_pin_seen.add(mark)
                self.trace.append({'kind': 'd6', 'fix': '#146', 'pin': [[p, a[:3]] for p, a, _, _ in pins], 'devices': devices})
        return out

    @_soft(list)
    def g3_pin_faults(self, cart: list[str], index: dict[str, Any]) -> list[str]:
        if not G3_ON or self.clock() > HUNT_BY:
            return []
        faults = []
        for main in sorted({m for _, m in self.bound}):
            devices = [i for i in cart if i in self.item_ids(main)]
            if len(devices) != 1:
                continue
            device = devices[0]
            pins = self.g3_pins(main, index)
            pins = [pin for pin in pins if self.g3_pin_shared(pin[1], pin[2])]
            dead = [(part, pinned) for part, pinned, _, system in pins if not any(self.g3_part_fits(acc, device, part, system, index) for acc in pinned)]
            if not dead:
                continue
            better = [d for d in self.g3_pin_devices(main, pins, index) if d != device]
            name = self.items[main - 1].name
            for part, pinned in dead:
                faults.append(f"no {self.items[part - 1].name} read whose attributes state every requirement works with {device} (those that do: {', '.join(pinned[:G3_PIN_ACCS])})" + (f'; switch the {name} to {better[0]}' + (f" (or {', '.join(better[1:])})" if better[1:] else '') if better else f'; look for a {name} that carries the codes those accessories fit (read the model codes on the rows of its searches and their next pages)'))
            self.trace.append({'kind': 'd6', 'fix': '#146', 'pin_fault': device, 'parts': [p for p, _ in dead], 'to': better[:2]})
        return faults


    def g3_bound(self, need: str) -> dict[str, Any] | None:
        prop, _, value = need.partition(':')
        low = ' '.join(re.sub('(?<=\\d),(?=\\d{3}\\b)', '', value.lower()).split())
        hit = re.search('(\\d+(?:\\.\\d+)?)\\s*-?\\s*([a-z]+|["\'])', low)
        if not prop.strip() or not hit or re.fullmatch(G3_NOT_UNIT, hit.group(2)):
            return None
        lower, upper = re.search(G3_LOWER, low), re.search(G3_UPPER, low)
        if not (lower or upper or re.search(G3_OR_ER, low)):
            return None
        direction = 'min' if lower and not upper else 'max' if upper and not lower else None
        return {'prop': prop.strip(), 'number': float(hit.group(1)), 'unit': hit.group(2), 'dir': direction}

    def g3_synonym_figure(self, block: dict[str, Any], bound: dict[str, Any], skip: Any=()) -> bool:
        words = _spelled(bound['prop'])
        unit = _spelled(bound['unit'])
        for key, value in block.items():
            name = _spelled(key)
            if key in skip or not (name & words or (unit and name == unit)):
                continue
            if any(self.g3_inside(f, bound) for f in self.g3_figures(str(value), bound['unit'])):
                return True
        return False

    def g3_named_label(self, number: int, label: str) -> str:
        found = self.named_label(number, label)
        if not found or not G3_ON:
            return found
        shelf = _roots(self.items[number - 1].shelf or '')
        if shelf and shelf <= _roots(label):
            return found
        self.trace.append({'kind': 'd6', 'fix': 'r21-label', 'line_label': label[:40], 'kept': found[:40]})
        return ''

    @staticmethod
    def g3_part_named(key: str, prop: str) -> bool:
        a, b = _spelled(key), _spelled(prop)
        return bool(a) and bool(b) and (a <= b or b <= a)

    @staticmethod
    def g3_unit_like(token: str, unit: str) -> bool:
        if token == unit or token.rstrip('s') == unit.rstrip('s'):
            return True
        if not token.isalpha() or not unit.isalpha():
            return False
        return unit.startswith(token) or token.startswith(unit) or (len(token) <= 3 and token[0] == unit[0])

    def g3_figures(self, text: str, unit: str) -> list[float]:
        out = []
        for hit in re.finditer('(?<![a-z])(\\d+(?:\\.\\d+)?)\\s*-?\\s*([a-z]+|["\'])?', str(text or '').lower()):
            token = hit.group(2) or ''
            if not token or re.fullmatch(G3_NOT_UNIT, token) or self.g3_unit_like(token, unit):
                out.append(float(hit.group(1)))
        return out

    @staticmethod
    def g3_inside(figure: float, bound: dict[str, Any]) -> bool:
        if bound['dir'] == 'min':
            return figure >= bound['number'] - 1e-09
        if bound['dir'] == 'max':
            return figure <= bound['number'] + 1e-09
        return False

    def g3_unit_stated(self, text: str, unit: str) -> bool:
        for hit in re.finditer('\\d\\s*-?\\s*([a-z]+|["\'])', str(text or '').lower()):
            if self.g3_unit_like(hit.group(1), unit):
                return True
        return False

    @_soft('')
    def g3_figure_hold(self) -> str:
        if not G3_ON or self.left() <= self.tail() + G3_FIGURE_ROOM or self.clock() > WIND_DOWN:
            return ''
        cart = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        refs = {need for _, need in self.refs}
        found: dict[str, list[tuple[int, str, dict[str, Any], list[str], str]]] = {}
        for line in cart:
            number = self.g3_line_item(line)
            block = _fact_block(self.full.get(line) or {}) or {}
            if not number or not block:
                continue
            text = ' '.join(self.g3_texts(self.full.get(line) or {}))
            for owner, need in self.needs_now():
                if owner != number or need in refs or f'{line}|{need}' in self.g3_figure_held:
                    continue
                bound = self.g3_bound(need)
                if not bound:
                    if self.g3_variant(line, need):
                        found.setdefault(line, []).append((number, need, {'prop': need.partition(':')[0].strip()}, [], 'variant'))
                    elif self.g3_unkeyed(line, number, need, block):
                        found.setdefault(line, []).append((number, need, {'prop': need.partition(':')[0].strip()}, [], 'unkeyed'))
                    elif self.g3_alias_fault(line, number, need, block):
                        found.setdefault(line, []).append((number, need, {'prop': need.partition(':')[0].strip()}, [], 'alias'))
                    continue
                keys = [k for k in block if self.g3_part_named(k, bound['prop'])]
                if not keys:
                    if self.g3_unkeyed(line, number, need, block):
                        found.setdefault(line, []).append((number, need, {'prop': need.partition(':')[0].strip()}, [], 'unkeyed'))
                    elif self.g3_stated_gap(line, number, need, bound, block, cart):
                        found.setdefault(line, []).append((number, need, bound, [], 'stated'))
                    continue
                if any(re.search('\\d', str(block[k])) or re.search(G3_NUMBER_WORDS, str(block[k]).lower()) for k in keys):
                    if any(_spelled(bound['prop']) <= _spelled(k) for k in keys) or not any(self.g3_unit_stated(str(block[k]), bound['unit']) for k in keys) or (bound['dir'] and self.g3_synonym_figure(block, bound, keys)) or not self.g3_figure_alts(line, number, bound, cart, True):
                        continue
                    if self.g3_part_key_ok(line, number, bound, keys, block):
                        continue
                    found.setdefault(line, []).append((number, need, bound, keys, 'part_key'))
                    continue
                if self.g3_unit_stated(text, bound['unit']):
                    continue
                found.setdefault(line, []).append((number, need, bound, keys, 'no_figure'))
        if not found:
            return ''
        lines = list(found)[:G3_FIGURE_LINES]
        units = {i: self.held_units(i) or 0 for i in cart}
        parts = []
        for line in lines:
            block = _fact_block(self.full.get(line) or {}) or {}
            for number, need, bound, keys, kind in found[line]:
                mark = f'{line}|{need}'
                if kind == 'variant' and mark not in self.g3_variant_once:
                    self.g3_variant_once.add(mark)
                else:
                    self.g3_figure_held.add(mark)
                said = '; '.join(f'{k}="{str(block[k])[:60]}"' for k in keys[:2])
                part = kind == 'part_key'
                if kind == 'unkeyed':
                    parts.append(self.g3_unkeyed_text(line, number, need, cart, units))
                    continue
                if kind == 'stated':
                    parts.append(self.g3_stated_text(line, number, need, bound, cart, units))
                    continue
                if kind == 'alias':
                    parts.append(self.g3_alias_text(line, number, need, block, cart, units))
                    continue
                if kind == 'variant':
                    parts.append(self.g3_variant_text(line, number, need, cart))
                    continue
                if part:
                    text = f"{line}'s attribute {said} names only part of '{bound['prop']}', a related property that decides nothing about '{need}'; the requirement is met only by an attribute for {bound['prop']} itself stating a figure inside the limit"
                else:
                    text = f"{line}'s attribute {said} gives no figure for '{need}', and a number limit is met only by a figure the listing states inside it"
                alts = self.g3_figure_alts(line, number, bound, cart, True) or ([] if part else self.g3_figure_alts(line, number, bound, cart))
                if alts:
                    rest = sum((self.price_of(i) or 0.0) * units[i] for i in cart if i != line)
                    shown = []
                    for ident, key, value in alts:
                        cost = (self.price_of(ident) or 0.0) * self.items[number - 1].qty
                        note = f'{ident} ({key}={value}, {self.price_of(ident):g} each)'
                        if isinstance(self.budget, (int, float)) and self.brief.get('budget_scope') != 'each' and rest + cost > self.budget + 1e-09:
                            note += f'; with it the other lines may cost at most {self.budget - cost:g} together, and they cost {rest:g} now'
                        shown.append(note)
                    text += '. Listings of that item already read that state a figure inside the limit, cheapest first: ' + ' | '.join(shown)
                parts.append(text)
        self.trace.append({'kind': 'd6', 'fix': '#143', 'held': [[l, b['prop'], k] for l in lines for _, _, b, _, k in found[l]][:4]})
        return '[Cairn] ' + '. '.join(parts) + ". Replace that line with a listing whose own attribute for that property states the required value or a figure inside the limit (search for one if none above fits); if that breaks the budget, also replace another line with a cheaper listing that meets its own item's requirements; then check out."

    def g3_part_key_ok(self, line: str, number: int, bound: dict[str, Any], keys: list[str], block: dict[str, Any]) -> bool:
        whole = _spelled(bound['prop'])
        for ident in self.full:
            if ident == line or self.g3_line_item(ident) != number:
                continue
            other = _fact_block(self.full.get(ident) or {}) or {}
            for k in other:
                if _words(k) in {_words(x) for x in keys}:
                    if any(whole <= _spelled(k2) and self.g3_pf_tokens(other[k2]) == self.g3_pf_tokens(other[k]) for k2 in other if k2 != k):
                        return True
        for k in keys:
            got = self.g3_pf_qty(str(block[k]))
            if got and got[1] and self.g3_unit_like(got[1], bound['unit']) and bound['dir'] and self.g3_inside(got[0], bound):
                return True
        return False

    def g3_unkeyed(self, line: str, number: int, need: str, block: dict[str, Any]) -> bool:
        prop, _, value = need.partition(':')
        prop, value = prop.strip(), value.strip()
        low = value.lower()
        if not prop or not value or any(number in pair for pair in self.bound) or self.g3_link_need(number, value) or _codes(value):
            return False
        if any(_names(_spelled(prop), _spelled(k)) for k in block):
            return False
        if any(self.g3_part_named(k, prop) and any(self.g3_holds(a, str(v)) for a in self.g3_alts(value)) for k, v in block.items()):
            return False
        bound = self.g3_bound(need)
        if bound:
            if not G3_UNKEYED_LIMIT or not bound['dir'] or any(self.g3_part_named(k, prop) for k in block) or self.g3_synonym_figure(block, bound):
                return False
            others = [x.partition(':')[0].strip() for n, x in self.needs_now() if n == number and x != need]
            if any(self.g3_unit_paired(str(v), bound['unit']) for k, v in block.items() if not self.g3_store_field(k) and not any(self.g3_key_names(o, k) for o in others if o)):
                return False
        elif re.search('\\d', value):
            if re.search(G3_COMPARE, low) or not all(re.match('\\d', alt) for alt in self.g3_alts(value)):
                return False
        else:
            if not G3_UNKEYED_WORD or re.search(G3_COMPARE, low) or re.search(G3_COND, low):
                return False
            if not any(self.g3_holds(alt, str(v)) for alt in self.g3_alts(value) for v in block.values()):
                return False
        keyed = [i for i in self.full if i != line and self.g3_line_item(i) == number and any(_names(_spelled(prop), _spelled(k)) for k in (_fact_block(self.full.get(i) or {}) or {}))]
        return len(keyed) >= 2

    def g3_unkeyed_text(self, line: str, number: int, need: str, cart: list[str], units: dict[str, int]) -> str:
        prop, _, value = need.partition(':')
        prop, value = prop.strip(), value.strip()
        qty = self.items[number - 1].qty
        rest = sum((self.price_of(i) or 0.0) * units.get(i, 0) for i in cart if i != line)
        cat_key = self.category_key()
        label = str((self.rows.get(line) or {}).get(cat_key) or '') if cat_key else ''
        alts = []
        for ident in sorted(self.full, key=lambda i: (self.price_of(i) if self.price_of(i) is not None else float('inf'), i)):
            price = self.price_of(ident)
            if ident in cart or price is None or not self.buyable(ident) or self.g3_line_item(ident) != number or (label and str((self.rows.get(ident) or {}).get(cat_key) or '') != label):
                continue
            if isinstance(self.budget, (int, float)) and (price if self.brief.get('budget_scope') == 'each' else rest + price * qty) > self.budget + 1e-09:
                continue
            block = _fact_block(self.full.get(ident) or {}) or {}
            bound = self.g3_bound(need)
            if bound and bound['dir']:
                hit = next((k for k in block if _names(_spelled(prop), _spelled(k)) and self.g3_all_inside(str(block[k]), bound)), None)
            else:
                hit = next((k for k in block if _names(_spelled(prop), _spelled(k)) and not self.g3_variant_list(block[k]) and any(self.g3_holds(a, str(block[k])) for a in self.g3_alts(value))), None)
            if hit:
                alts.append(f'{ident} ({hit}={str(block[hit])[:40]}, {price:g} each)')
            if len(alts) >= G3_FIGURE_ALTS:
                break
        text = f"{line} has no attribute for {prop}, so '{need}' shows only outside its attributes (if at all), while other listings of that item read so far record {prop} as an attribute; a value the store records as an attribute for that kind of product counts only when the listing's own attribute states it"
        if alts:
            return text + '. Listings of that item already read whose ' + prop + ' attribute states it, cheapest first, inside the budget: ' + ' | '.join(alts)
        return text + f". None of the {label or self.items[number - 1].name} read so far states it there: search them with '{value}' and read the {prop} attribute of the rows before you pick one"

    def g3_figure_alts(self, line: str, number: int, bound: dict[str, Any], cart: list[str], whole: bool=False) -> list[tuple[str, str, str]]:
        if not bound['dir']:
            return []
        others = [b for b in (self.g3_bound(need) for n, need in self.needs_now() if n == number and need not in {x for _, x in self.refs}) if b and b['dir'] and not _same_prop(b['prop'], bound['prop'])]
        out = []
        for ident in sorted(self.full, key=lambda i: (self.price_of(i) if self.price_of(i) is not None else float('inf'), i)):
            if ident in cart or ident == line or not self.buyable(ident) or self.price_of(ident) is None or self.g3_line_item(ident) != number:
                continue
            block = _fact_block(self.full.get(ident) or {}) or {}
            keys = [k for k in block if (_spelled(bound['prop']) <= _spelled(k) if whole else self.g3_part_named(k, bound['prop']))]
            hit = next((k for k in keys if self.g3_all_inside(str(block[k]), bound)), None)
            if not hit:
                continue
            broken = False
            for other in others:
                figures = [f for k in block if self.g3_key_names(other['prop'], k) for f in self.g3_figures(str(block[k]), other['unit'])]
                if figures and not all(self.g3_inside(f, other) for f in figures):
                    broken = True
            if not broken:
                out.append((ident, hit, str(block[hit])[:40]))
            if len(out) >= G3_FIGURE_ALTS:
                break
        return out
    @_soft(None)
    def g3_fit_marks(self, mark: dict[str, Any], text: str) -> None:
        if not G3_ON:
            return
        for hit in re.finditer('\\bmodel\\s+ref(?:erence)?\\.?\\s*[:.]?\\s*(' + FIT_CODE + ')\\b', text, re.I):
            for code in _codes(hit.group(1)):
                if code not in mark['codes']:
                    mark['codes'].append(code)
        for hit in re.finditer('\\b(?:every|all|any)\\s+(' + FIT_CODE + ')\\s+models?\\b([^.;]*)', text, re.I):
            if re.search('\\b(?:not|never|no longer)\\b[^.;]*$', text[max(0, hit.start() - 40):hit.start()], re.I):
                continue
            for code in _codes(hit.group(1)):
                if code not in mark['works']:
                    mark['works'].append(code)
            cut = re.split('(?i)\\b(?:except|excluding|but not)\\b', hit.group(2), maxsplit=1)
            for code in _codes(cut[1]) if len(cut) > 1 else []:
                if code not in mark['bars']:
                    mark['bars'].append(code)
        if not self.g3_fit_read and (mark['codes'] or mark['works']) and re.search('\\bmodel\\s+ref|\\bevery\\s+[A-Z]', text, re.I):
            self.g3_fit_read = True
            self.trace.append({'kind': 'd6', 'fix': 'r21-fit', 'codes': mark['codes'][:2], 'works': mark['works'][:2]})


    def g3_car_needs(self, number: int) -> tuple[list[str], list[str]]:
        if any(number in pair for pair in self.bound):
            return ([], [])
        refs = {need for _, need in self.refs}
        needs: list[str] = []
        codes: list[str] = []
        item = self.items[number - 1]
        names = {w for w in _stem(item.name) | _stem(item.shelf or '') if len(w) >= 4}
        for owner, need in self.needs_now():
            if owner != number or need in refs or not re.search(G3_CAR_WORDS, need, re.I):
                continue
            found = _codes(need.partition(':')[2])
            grounded = [x for x in re.split('(?<=[.!?])\\s+', self.request) if names & _stem(x) and any(c.replace(' ', '') in re.sub('[\\s-]+', '', x.lower()) for c in found)]
            if found and not grounded:
                continue
            if found:
                needs.append(need)
                codes += [c for c in found if c not in codes]
        return (needs, codes)

    def g3_car_fit(self, ident: str, codes: list[str]) -> bool:
        index = self.fit_index()
        mark = index['marks'].get(ident) or {}
        if any(_code_hit(b, c) for b in mark.get('bars') or [] for c in codes):
            return False
        if any(_code_hit(p, c) for p in self.fit_set(ident, index) for c in codes):
            return True
        record = self.full.get(ident) or self.rows.get(ident) or {}
        text = re.sub('(?i)\\b(?:except|excluding|but not|not for|not compatible with|does not (?:fit|take))\\b[^.;]*', ' ', ' '.join(self.g3_texts(record)))
        for code in codes:
            head = re.match('([a-z]+)\\s?(.*)$', code)
            if head and re.search('(?<![a-z0-9])' + re.escape(head.group(1)) + '[\\s-]?' + re.escape(head.group(2)) + '(?![a-z0-9])', text.lower()):
                return True
        return False

    def g3_car_list(self, number: int, read: bool=False, strict: bool=True) -> list[str]:
        needs, codes = self.g3_car_needs(number)
        if not codes:
            return []
        qty = self.items[number - 1].qty
        out = []
        for ident in self.item_ids(number):
            price = self.price_of(ident)
            if price is None or not self.buyable(ident) or (read and ident not in self.full):
                continue
            if isinstance(self.budget, (int, float)) and price * (1 if self.brief.get('budget_scope') == 'each' else qty) > self.budget + 1e-09:
                continue
            if not self.g3_car_fit(ident, codes):
                continue
            if ident not in self.full or (self.g3_screen(ident, number, set(needs), True) and not self.g3_car_against(ident, number, needs, strict)):
                out.append(ident)
        if self.brief.get('pick') == 'cheapest':
            return sorted(out, key=lambda i: (self.price_of(i) or 0.0, i))
        return sorted(out, key=lambda i: (i not in self.full, self.price_of(i) or 0.0, i))

    def g3_car_against(self, ident: str, number: int, needs: list[str], strict: bool=False) -> bool:
        block = _fact_block(self.full.get(ident) or {}) or {}
        refs = {need for _, need in self.refs}
        values = ' | '.join(str(v).lower() for v in block.values())
        for owner, need in self.needs_now() if block else []:
            prop, _, value = need.partition(':')
            prop, value = prop.strip(), value.strip()
            low = value.lower()
            if owner != number or need in needs or need in refs or not value:
                continue
            main = re.sub('\\([^)]*\\)', ' ', low)
            negated = [p.strip() for p in re.findall('\\b(?:not|other than|anything but)\\s+([a-z0-9][a-z0-9 &/-]*?)\\s*(?=[(),;]|$|\\bor\\b|\\band\\b)', main) if p.strip()]
            if negated and not re.search('\\b(?:unlike|same as|listing|page)\\b', low):
                if any(re.search('(?<![a-z0-9])' + re.escape(p) + '(?![a-z0-9])', values) for p in negated):
                    return True
                continue
            if re.search(G3_COND, low):
                if not strict:
                    continue
                value = re.split('\\s*,?\\s*\\b(?:if|unless|when|whenever|only if)\\b', value, maxsplit=1)[0].strip(' ,(')
                if not value or re.search(G3_COMPARE, value.lower()):
                    continue
            elif re.search(G3_COMPARE, low):
                continue
            keys = [k for k in block if _spelled(k) == _spelled(prop)]
            if keys and not any(self.g3_holds(alt, str(block[k])) for alt in self.g3_alts(value) for k in keys):
                return True
        return False

    def g3_car_series(self, codes: list[str]) -> list[str]:
        index = self.fit_index()
        seen = sorted({p for mark in index['marks'].values() for p in (mark.get('works') or []) if p not in codes and any(_code_hit(p, c) for c in codes)})
        return [re.sub('^[a-z]+', lambda m: m.group(0).upper(), p.replace(' ', '')) for p in seen][:1]

    def g3_car_seeds(self, number: int, codes: list[str], needs: list[str]) -> list[str]:
        index = self.fit_index()
        family = {re.match('[a-z]+', c).group(0) for c in codes if re.match('[a-z]+', c)}
        out = []
        for ident in self.item_ids(number):
            works = self.fit_set(ident, index)
            if works and any(re.match('[a-z]+', w) and re.match('[a-z]+', w).group(0) in family for w in works) and not self.g3_car_fit(ident, codes) and self.g3_screen(ident, number, set(needs), True):
                out.append(ident)
        return sorted(out, key=lambda i: (i not in self.full, self.price_of(i) if self.price_of(i) is not None else float('inf')))

    def g3_car_query(self, ident: str) -> str:
        title = str((self.rows.get(ident) or {}).get(self.title_key()) or '')
        title = re.sub('\\((?:part|sku|ref)[^)]*\\)', ' ', title, flags=re.I)
        return ' '.join(re.sub('[|\\[\\]{}()#*]+', ' ', title).split()[:10])

    def g3_car_plain(self, number: int, needs: list[str]) -> list[str]:
        refs = {x for _, x in self.refs}
        out = []
        for n, need in self.needs_now():
            low = need.partition(':')[2].strip().lower()
            if n != number or need in needs or need in refs or not low or _codes(low) or re.search('\\d', low):
                continue
            if re.search(G3_COMPARE, low) or re.search(G3_COND, low) or re.search(G3_PF_REL, low):
                continue
            out.append(need)
        return out

    def g3_car_shows(self, ident: str, plain: list[str]) -> bool:
        if ident in self.full:
            return all(self.shows_need(ident, need) for need in plain)
        text = ' '.join(self.g3_texts(self.rows.get(ident) or {}))
        return all(any(self.g3_holds(a, text) for a in self.g3_alts(need.partition(':')[2].strip())) for need in plain)

    def g3_car_enough(self, number: int, plain: list[str]) -> bool:
        rows = [i for i in self.g3_car_list(number) if self.g3_car_shows(i, plain)]
        return any(i in self.full for i in rows) and len(rows) >= G3_CAR_QUOTA

    def g3_first_query(self, number: int, tool: str, base: dict[str, Any], field: str) -> dict[str, Any] | None:
        pager = self.page_args.get(tool)
        mine = set(self.item_ids(number))
        for mark, seen in list(self.read_calls.items()):
            if not mark.startswith(tool + '{'):
                continue
            try:
                args = json.loads(mark[len(tool):])
            except ValueError:
                continue
            if not isinstance(args, dict) or not isinstance(args.get(field), str) or (pager and pager in args):
                continue
            ids = [i for i, _ in self.records_in(seen)]
            if ids and 2 * sum(1 for i in ids if i in mine) > len(ids):
                return {**base, **args}
        return None

    @_soft(0)
    def g3_car_sweep(self, number: int, why: str, cap: int=G3_CAR_STEPS) -> int:
        needs, codes = self.g3_car_needs(number)
        plan = self.value_template()
        if not G3_ON or not codes or not plan or self.g3_car_swept.get(number, 0) >= G3_CAR_SWEEPS or self.clock() > HUNT_BY:
            return 0
        others = self.g3_car_plain(number, needs)
        if any(self.g3_car_shows(i, others) for i in self.g3_car_list(number, True)):
            return 0
        keep = self.tail() + G3_CAR_ROOM + len(self.items)
        if self.left() <= keep + 2:
            return 0
        self.g3_car_swept[number] = self.g3_car_swept.get(number, 0) + 1
        tool, base, field = plan
        noun, _ = self.hunt_words(number)
        noun = noun or (self.items[number - 1].shelf or self.items[number - 1].name)
        values = [v for v, _ in self.value_words(number)]
        plain = [v for v in values if not _codes(v)]
        code_text = ' '.join(c.upper().replace(' ', '') for c in codes[:1])
        spent = 0
        searched: list[str] = []

        def page_through(start: dict[str, Any], pages: int, use: str, deep: bool=False) -> int:
            nonlocal spent
            faults: list[str] = []
            args = _shape(dict(start), self.schemas.get(use), 'args', faults)
            walked: set[str] = set()
            idle = 0
            first = -1
            limit = min(cap, max(2, self.max_steps // G3_CAR_SHARE)) if deep else cap
            floor = max(keep, self.max_steps // 2) if deep else keep
            for _ in range(pages):
                if faults or spent >= limit or self.finished or self.left() <= floor or self.clock() > HUNT_BY + HUNT_GRACE:
                    return first
                mark = self.call_mark(use, args)
                if mark in walked:
                    return first
                walked.add(mark)
                if mark in self.read_calls:
                    seen = self.read_calls[mark]
                else:
                    before = len(self.rows)
                    had = set(self.item_ids(number)) if deep else set()
                    reply = self.act(use, args)
                    spent += 1
                    if reply is None:
                        return first
                    seen = reply.get('observation')
                    self.observe(use, seen)
                    grew = bool(set(self.item_ids(number)) - had) if deep else len(self.rows) > before
                    idle = 0 if grew else idle + 1
                if first < 0:
                    first = len(self.records_in(seen))
                found = read_found(deep)
                if (self.g3_car_enough(number, others) if deep else found) or idle >= (G3_CAR_DRY if deep else 2):
                    return first
                page = self.paging(use, seen)
                if not page or page[3] is None:
                    return first
                args = _shape({**args, page[2]: page[3]}, self.schemas.get(use), 'args', faults)
            return first

        def read_found(deep: bool=False) -> bool:
            nonlocal spent
            unread = [i for i in self.g3_car_list(number) if i not in self.full and i not in self.g3_car_opened]
            unread = sorted(unread, key=lambda i: not self.g3_car_shows(i, others))
            unread = [i for i in unread if not deep or self.g3_car_shows(i, others)][:2]
            self.g3_car_opened.update(unread)
            if unread and spent < cap and self.left() > keep + 1:
                before = self.step
                self.fill_facts(unread, keep)
                spent += max(0, self.step - before)
            return any(self.g3_car_shows(i, others) for i in self.g3_car_list(number, True))

        shelf = self.g3_shelf_plan(number)
        steps: list[tuple[str, str, dict[str, Any]]] = [('main', ' '.join(values + [noun]).strip(), {**base, field: ' '.join(values + [noun]).strip()})]
        if shelf:
            steps.append(('shelf', 'shelf ' + str(next(iter(shelf[1].values()), ''))[:40], shelf[1]))
        steps.append(('code', f'{noun} {code_text}'.strip(), {**base, field: f'{noun} {code_text}'.strip()}))
        steps += [('series', f'{noun} {x}', {**base, field: f'{noun} {x}'}) for x in self.g3_car_series(codes)]
        steps += [('plain', q, {**base, field: q}) for q in dict.fromkeys([' '.join(plain + [noun]).strip(), noun]) if q]
        first_q = self.g3_first_query(number, tool, base, field) if self.brief.get('pick') == 'cheapest' else None
        if first_q:
            steps.insert(0, ('first', str(first_q.get(field) or ''), first_q))
        dead = False
        done = read_found()
        for kind, label, args in steps:
            if done or spent >= cap or label in searched or (dead and kind == 'series'):
                continue
            searched.append(label)
            if kind == 'first':
                page_through(args, G3_CAR_DEEP, tool, True)
                done = read_found()
                continue
            shown = page_through(args, G3_CAR_PAGES, shelf[0] if kind == 'shelf' and shelf else tool)
            dead = dead or (kind == 'code' and shown == 0)
            done = read_found()
        for seed in self.g3_car_seeds(number, codes, needs)[:G3_CAR_SEEDS]:
            query = self.g3_car_query(seed)
            if done or spent >= cap or not query or query in searched:
                continue
            searched.append(query)
            page_through({**base, field: query}, 3, tool)
            done = read_found()
        found = self.g3_car_list(number)
        self.trace.append({'kind': 'd6', 'fix': '#154', 'part': 'car_fit', 'sweep': why, 'item': number, 'code': codes[:1], 'searched': [q[:50] for q in searched], 'steps': spent, 'found': found[:3], 'shows': [i for i in found if self.g3_car_shows(i, others)][:3], 'deep': bool(first_q)})
        return spent

    def g3_shelf_plan(self, number: int) -> tuple[str, dict[str, Any]] | None:
        tool = self.roles.get('search')
        schema = self.schemas.get(tool or '') or {}
        props = schema.get('properties') or {}
        shelf = [k for k, v in props.items() if isinstance(v, dict) and 'string' in _kinds(v) and re.search(SHELF_ARG, _snake(k), re.I)]
        cat_key = self.category_key()
        labels = [str((self.rows.get(i) or {}).get(cat_key) or '') for i in self.item_ids(number)] if cat_key else []
        labels = [x for x in labels if x]
        if not tool or len(shelf) != 1 or not labels:
            return None
        label = max(sorted(set(labels)), key=labels.count)
        named = (props[shelf[0]] or {}).get('enum')
        if isinstance(named, list):
            label = next((o for o in named if isinstance(o, str) and self.g3_bare(o) in (self.g3_bare(label), self.g3_bare(self.items[number - 1].shelf))), None)
            if label is None:
                return None
        args: dict[str, Any] = {shelf[0]: label}
        for key, spec in props.items():
            options = spec.get('enum') if isinstance(spec, dict) else None
            if key != shelf[0] and isinstance(options, list) and len(options) >= 2:
                pick = next((o for o in options if isinstance(o, str) and re.search(LIST_MODE, o, re.I)), None)
                if pick is None:
                    return None
                args[key] = pick
        faults: list[str] = []
        args = _shape(args, schema, 'args', faults)
        return None if faults else (tool, args)

    @_soft(lambda: '')
    def g3_car_text(self, number: int) -> str:
        needs, codes = self.g3_car_needs(number)
        if not codes:
            return ''
        code = codes[0].upper().replace(' ', '')
        found = self.g3_car_list(number)[:G3_CAR_SHOWN]
        found += [i for i in self.g3_car_list(number, False, False) if i not in found][:max(0, G3_CAR_SHOWN - len(found))]
        name = self.items[number - 1].name
        cheap = ' (not checked for price: the pick rule still wants the cheapest fitting listing)' if self.brief.get('pick') == 'cheapest' else ''
        if found:
            strict = set(self.g3_car_list(number))
            return f"listings of {name}{cheap} whose own text states a fit to {code} (the code itself, or a series such as {', '.join(self.g3_car_series(codes)) or code} that covers it): " + ', '.join(f"{i} ({self.price_of(i):g}{', read' if i in self.full else ', not read yet'}{'' if i in strict else ', meets a conditional requirement only when its condition lifts it'})" for i in found) + f"; a {name} listing whose text states no such fit does not meet '{needs[0]}'"
        return f"no {name} listing seen so far states a fit to {code} in its own text (the code itself, or a series that covers it) without breaking another of its requirements; a listing that states no such fit does not meet '{needs[0]}'"

    def g3_car_open(self, moved: str) -> str:
        if not G3_ON or self.finished:
            return moved
        notes = []
        room = max(G3_CAR_STEPS - 2, self.max_steps // 8)
        limit = getattr(self, 'g1_open_room', None)
        if callable(limit):
            try:
                room = min(room, int(limit()))
            except Exception as exc:
                self.trace.append({'kind': 'soft_crash', 'where': 'g3_car_open/g1_open_room', 'error': f'{type(exc).__name__}: {exc}'[:200]})
        if room <= 0:
            return moved
        try:
            for number in range(1, len(self.items) + 1):
                if room > 0 and self.g3_car_needs(number)[1]:
                    used = self.g3_car_sweep(number, 'opening', min(G3_CAR_STEPS, room))
                    room -= used
                    spend = getattr(self, 'g1_open_spend', None)
                    if used and callable(spend):
                        spend(used)
                    if used:
                        notes.append(self.g3_car_text(number))
        except Exception as exc:
            self.trace.append({'kind': 'soft_crash', 'where': 'g3_car_open', 'error': f'{type(exc).__name__}: {exc}'[:300]})
        if not notes:
            return moved
        return (moved + '\n' if moved else '') + '[car fit: Cairn searched for listings that state a fit to the shopper\'s code] ' + ' | '.join(n for n in notes if n)

    @_soft(lambda: '')
    def g3_car_note(self) -> str:
        if not G3_ON or self.buys:
            return ''
        cart = self.cart_ids()
        lines = []
        for number in range(1, len(self.items) + 1):
            needs, codes = self.g3_car_needs(number)
            if not codes or any(i in cart and self.g3_car_fit(i, codes) for i in self.item_ids(number)):
                continue
            text = self.g3_car_text(number)
            if text:
                lines.append(text)
        if not lines:
            return ''
        mark = _dump(lines)
        if mark not in self.g3_car_seen:
            self.g3_car_seen.add(mark)
            self.trace.append({'kind': 'd6', 'fix': '#154', 'part': 'car_fit', 'note': [l[:90] for l in lines]})
        return '\n[car fit] ' + ' | '.join(lines)

    @_soft(lambda: '')
    def g3_car_hold(self) -> str:
        if not G3_ON or self.left() <= self.tail() + G3_FIGURE_ROOM:
            return ''
        cart = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        parts = []
        for number in range(1, len(self.items) + 1):
            needs, codes = self.g3_car_needs(number)
            for line in [i for i in cart if codes and i in self.item_ids(number)]:
                if line in self.g3_car_held or self.g3_car_fit(line, codes):
                    continue
                self.g3_car_held.add(line)
                self.g3_car_sweep(number, 'checkout')
                found = [i for i in self.g3_car_list(number) if i != line][:G3_CAR_SHOWN]
                text = f"{line} ({self.items[number - 1].name}) states no fit to {codes[0].upper().replace(' ', '')} in its own text, so it does not meet '{needs[0]}'"
                text += ('; listings whose text states that fit: ' + ', '.join(f"{i} at {self.price_of(i):g}" + ('' if i in self.full else ' (not read yet)') for i in found)) if found else '; no listing seen so far states it: search the item with its other required values and page on, reading the fit line in each row\'s text'
                parts.append(text)
                self.trace.append({'kind': 'd6', 'fix': '#154', 'part': 'car_fit', 'hold': line, 'offer': found})
        if not parts:
            return ''
        return '[Cairn] ' + '. '.join(parts) + '. Replace that line with a listing that states the fit and meets its other requirements, then check out.'

    @_soft(lambda: '')
    def g3_car_decline(self) -> str:
        if not G3_ON or self.g3_car_declined:
            return ''
        cart = self.cart_ids()
        offers = []
        for number in range(1, len(self.items) + 1):
            needs, codes = self.g3_car_needs(number)
            if not codes or any(i in cart and self.g3_car_fit(i, codes) for i in self.item_ids(number)):
                continue
            self.g3_car_sweep(number, 'decline')
            found = [i for i in self.g3_car_list(number, True) if not self.g3_car_against(i, number, needs, True)][:G3_CAR_SHOWN]
            if found:
                offers.append(f"item {number} ({self.items[number - 1].name}): " + ', '.join(found))
                self.leads = self.leads + [i for i in found if i not in self.leads]
        if not offers:
            return ''
        self.g3_car_declined = True
        self.trace.append({'kind': 'd6', 'fix': '#154', 'part': 'car_fit', 'decline_leads': offers})
        return 'Listings whose own text states a fit to the shopper\'s code: ' + '; '.join(offers) + '. Open any not read yet, put the one that meets the other requirements in the cart at the requested quantity (with the pick rule) and check out; end without a purchase only if each of them fails a requirement.'

    def g3_car_picks(self, number: int) -> list[str]:
        if not G3_ON or not self.g3_car_needs(number)[1]:
            return []
        try:
            needs = self.g3_car_needs(number)[0]
            sound = lambda: [i for i in self.g3_car_list(number, True) if i not in self.cart_lines and not self.g3_car_against(i, number, needs, True)]
            picks = sound()
            rows = [i for i in self.g3_car_list(number) if i not in self.full and i not in self.cart_lines]
            if not picks and rows and self.left() >= self.tail() + 3 and self.model_room() > 5:
                self.fill_facts(rows[:1], self.tail() + 2)
                picks = sound()
            if picks:
                self.trace.append({'kind': 'd6', 'fix': '#154', 'part': 'car_fit', 'fill': picks[:2]})
            return picks
        except Exception as exc:
            self.trace.append({'kind': 'soft_crash', 'where': 'g3_car_picks', 'error': f'{type(exc).__name__}: {exc}'[:300]})
            return []
    def g3_variant_list(self, text: Any, unit: str | None=None) -> bool:
        low = re.sub('(?<=\\d),(?=\\d{3}\\b)', '', str(text or '').lower())
        parts = [p for p in re.split('\\s*(?:[,;/|]|\\bor\\b)\\s*', low) if p.strip()]
        figures = {tuple(self.g3_figures(p, unit) if unit else (float(n) for n in re.findall('\\d+(?:\\.\\d+)?', p))) for p in parts}
        return len(figures - {()}) >= 2

    def g3_all_inside(self, text: str, bound: dict[str, Any]) -> bool:
        figures = self.g3_figures(text, bound['unit'])
        return bool(figures) and not self.g3_variant_list(text, bound['unit']) and all(self.g3_inside(f, bound) for f in figures)

    @staticmethod
    def g3_main_value(value: str) -> str | None:
        parts = re.split('\\s*([,;(])\\s*', value.strip(), maxsplit=1)
        head, rest = parts[0], (parts[2] if len(parts) == 3 else '')
        if rest and not re.match(G3_COMPARE, rest.lower()):
            return None
        return head.strip()

    @_soft(None)
    def g3_alias_key(self, number: int, need: str) -> tuple[str, str, list[str]] | None:
        prop, _, value = need.partition(':')
        prop, value = prop.strip(), self.g3_main_value(value)
        if value is None:
            return None
        low = value.lower()
        if not prop or not value or re.search('\\d', value) or re.search(G3_COMPARE, low) or re.search(G3_COND, low) or len(self.g3_alts(value)) > 1 or _codes(value) or self.g3_link_need(number, value):
            return None
        want = self.g3_tokens(value, True)
        if not want[1]:
            return None
        hits: dict[str, set[str]] = {}
        kinds: dict[str, set[frozenset[str]]] = {}
        for ident in self.full:
            if self.g3_line_item(ident) != number:
                continue
            record = self.full.get(ident) or {}
            block = _fact_block(record) or {}
            if any(self.g3_part_named(k, prop) for k in list(block) + [k for k, v in record.items() if not isinstance(v, (dict, list))]):
                return None
            for k, v in block.items():
                kinds.setdefault(_words(k), set()).add(frozenset(self.g3_tokens(str(v))[1]))
                if self.g3_tokens(str(v)) == want:
                    hits.setdefault(_words(k), set()).add(ident)
        if len(hits) != 1:
            return None
        key, ids = next(iter(hits.items()))
        return (key, value, sorted(ids)) if len(ids) >= G3_ALIAS_READS and len(kinds.get(key, ())) >= G3_ALIAS_KINDS else None

    def g3_alias_fault(self, line: str, number: int, need: str, block: dict[str, Any]) -> tuple[list[str], str, list[str]] | None:
        found = self.g3_alias_key(number, need)
        if not found:
            return None
        key, value, ids = found
        keys = [k for k in block if _words(k) == key]
        if not keys or line in ids or any(self.g3_holds(value, str(block[k])) for k in keys):
            return None
        return keys, value, [i for i in ids if i != line]

    def g3_alias_text(self, line: str, number: int, need: str, block: dict[str, Any], cart: list[str], units: dict[str, int]) -> str:
        keys, value, seen = self.g3_alias_fault(line, number, need, block) or ([], need, [])
        if not keys:
            return ''
        key = keys[0]
        rest = sum((self.price_of(i) or 0.0) * units.get(i, 0) for i in cart if i != line)
        qty = self.items[number - 1].qty
        alts = []
        for ident in sorted(seen, key=lambda i: (self.price_of(i) if self.price_of(i) is not None else float('inf'), i)):
            price = self.price_of(ident)
            if ident in cart or price is None or not self.buyable(ident):
                continue
            if isinstance(self.budget, (int, float)) and (price if self.brief.get('budget_scope') == 'each' else rest + price * qty) > self.budget + 1e-09:
                continue
            alts.append(f'{ident} ({price:g} each)')
            if len(alts) >= G3_FIGURE_ALTS:
                break
        self.trace.append({'kind': 'd6', 'fix': 'r21-alias', 'line': line, 'need': need, 'key': key})
        text = f"{line} states {key}='{str(block[key])[:40]}', while the listings of that item read so far ({', '.join(seen[:3])}) record '{value}' under that same key, so the store records '{need}' as {key} and this line does not have it"
        if alts:
            return text + f". Listings read so far whose {key} is '{value}', cheapest first, inside the budget: " + ' | '.join(alts)
        return text + f". Search for listings with '{value}' and read their {key} before you pick one"

    @_soft('')
    def g3_alias_note(self, ids: list[str]) -> str:
        notes = []
        for line in ids:
            number = self.g3_line_item(line)
            block = _fact_block(self.full.get(line) or {}) or {}
            if not number or not block:
                continue
            for owner, need in self.needs_now():
                fault = owner == number and self.g3_alias_fault(line, number, need, block)
                if fault:
                    keys, value, seen = fault
                    notes.append(f"'{need}': read listings of that item record '{value}' under the key '{keys[0]}' ({', '.join(seen[:3])}); {line} states {keys[0]}='{str(block[keys[0]])[:40]}'")
        out = ''
        if notes:
            self.trace.append({'kind': 'd6', 'fix': 'r21-alias', 'check': notes[:3]})
            out = '\n\nSTORE KEYS FOR REQUIREMENTS WHOSE PROPERTY THE STORE NAMES OTHERWISE:\n' + '\n'.join(notes[:3])
        return out + self.g3_variant_note(ids) + self.g3_text_note(ids)

    def g3_variant_note(self, ids: list[str]) -> str:
        numbers = {self.g3_line_item(i) for i in ids} - {0}
        notes = []
        for ident in [i for i in ids if i in self.full] + [i for i in self.full if i not in ids and self.g3_line_item(i) in numbers]:
            number = self.g3_line_item(ident)
            for owner, need in self.needs_now():
                got = owner == number and self.g3_variant(ident, need)
                if got:
                    notes.append(f"{ident}: its {got[0]}='{got[1][:40]}' names which of the listed choices it is, so it does not meet '{need}'")
        if not notes:
            return ''
        self.trace.append({'kind': 'd6', 'fix': 'r22-variant', 'check': notes[:4]})
        return '\n\nLISTINGS THAT ARE ANOTHER OF THE CHOICES THEIR ATTRIBUTE LISTS (neither a cart line nor a better pick):\n' + '\n'.join(notes[:4])


    @staticmethod
    def g3_pf_fold(word: str) -> str:
        if len(word) > 4 and re.search('(?:ch|sh|x|ss)es$', word):
            word = word[:-2]
        elif len(word) > 3 and word.endswith('s') and not word.endswith('ss'):
            word = word[:-1]
        return re.sub('our$', 'or', word)

    def g3_pf_tokens(self, text: Any) -> list[str]:
        low = re.sub('\\([^)]*\\)', ' ', str(text or '').lower())
        out = []
        for tok in re.findall('\\d+(?:\\.\\d+)?|[a-z]+', low):
            if tok == 'the':
                continue
            out.append(self.g3_pf_fold(tok) if tok.isalpha() else tok)
        return out

    @staticmethod
    def g3_pf_items(value: str, slashes: bool=True, brackets: bool=True) -> list[str]:
        cut = '(?<!\\d),|,(?!\\d)|;|\\||\\bor\\b' + ('|(?<!\\d)/|/(?!\\d)' if slashes else '')
        parts = [part.strip() for part in re.split(cut, str(value)) if part and part.strip()]
        return parts + ([b.strip() for b in re.findall('\\(([^)]*)\\)', str(value)) if b.strip()] if brackets else [])

    def g3_pf_attrs(self, block: dict[str, Any], prop: str) -> tuple[str, list[str]]:
        keys = [k for k, v in block.items() if not re.match(G3_PF_EMPTY, str(v).strip().lower())]
        tier = [k for k in keys if _words(k) == _words(prop)]
        if tier:
            return 'a', tier
        tier = [k for k in keys if _spelled(k) == _spelled(prop)]
        if tier:
            return 'b', tier
        six = lambda t: frozenset(w[:6] for w in _words(t).split())
        tier = [k for k in keys if _names(six(prop), six(k)) and not (six(k) - six(prop) and len(self.g3_pf_items(block[k], brackets=False)) > 1)]
        if tier:
            return 'c', tier
        return '', []

    def g3_pf_value(self, value: Any) -> str | None:
        text = str(value)
        if text in _FIRST_SPELLING:
            parts = [p for p in re.split('(?<!\\d),|,(?!\\d)', text) if p.strip()]
            if len({tuple(self.g3_pf_tokens(p)) for p in parts}) > 1:
                return None
            return _FIRST_SPELLING[text]
        return text

    def g3_pf_qty(self, text: str) -> tuple[float, str] | None:
        m = re.fullmatch('\\s*(\\d+(?:,\\d{3})*(?:\\.\\d+)?)\\s*([a-z]*)\\.?\\s*', str(text).lower())
        if not m:
            return None
        return float(m.group(1).replace(',', '')), (self.g3_pf_fold(m.group(2)) if m.group(2) else '')

    def g3_pf_lead_qty(self, text: str) -> tuple[float, str] | None:
        low = str(text).lower()
        if re.search(G3_PF_RANGE, low):
            return None
        m = re.match('\\s*(\\d+(?:,\\d{3})*(?:\\.\\d+)?)\\s*([a-z]+)?', low)
        return self.g3_pf_qty(m.group(0)) if m else None

    def g3_pf_plain(self, prop: str, key: str, item: str, want: str) -> bool:
        a, b = self.g3_pf_tokens(item), self.g3_pf_tokens(want)
        if a and a == b:
            return True
        if b and any(t[0].isdigit() for t in b) and a[:len(b)] == b and len(a) > len(b) and all(t.isalpha() for t in a[len(b):]):
            return True
        if G3_SERIES_PREFIX and self.g3_series_prefix(item, want):
            return True
        drop = set(self.g3_pf_tokens(prop)) | set(self.g3_pf_tokens(_words(key)))
        a2, b2 = [t for t in a if t not in drop], [t for t in b if t not in drop]
        if a2 and a2 == b2:
            return True
        q = self.g3_pf_qty(want)
        if q and q[1]:
            for part in self.g3_pf_items(item, slashes=False):
                got = self.g3_pf_qty(part) or self.g3_pf_lead_qty(part)
                if got and got[1] == q[1] and abs(got[0] - q[0]) < 1e-09:
                    return True
        return False

    @staticmethod
    def g3_series_prefix(item: str, want: str) -> bool:
        raw = re.findall('[a-z0-9.]+', re.sub('\\([^)]*\\)', ' ', str(item).lower()))
        need = re.findall('[a-z0-9.]+', str(want).lower())
        if len(need) < 2 or not re.search('\\d', need[-1]) or not any(t.isalpha() and len(t) >= 2 for t in need):
            return False
        return raw[:len(need)] == need and len(raw) > len(need) and not raw[len(need)].replace('.', '').isdigit()

    def g3_pf_limit(self, value: str) -> tuple[str, str] | None:
        low = ' '.join(value.lower().split())
        for pattern, op in ((G3_PF_NOT_UP, 'le'), (G3_PF_NOT_DOWN, 'ge'), (G3_PF_GE, 'ge'), (G3_PF_GT, 'gt'), (G3_PF_LE, 'le'), (G3_PF_LT, 'lt')):
            m = re.match(pattern, low)
            if m:
                return op, low[m.end():].strip()
        for pattern, op in ((G3_PF_GE_END, 'ge'), (G3_PF_LE_END, 'le')):
            m = re.search(pattern, low)
            if m:
                return op, low[:m.start()].strip()
        return None

    @staticmethod
    def g3_pf_compare(op: str, want: tuple[float, str], got: tuple[float, str]) -> bool | None:
        (wn, wu), (gn, gu) = want, got
        if wu and gu and wu != gu:
            return None
        if op == 'ge':
            return gn >= wn - 1e-09
        if op == 'gt':
            return gn > wn
        if op == 'le':
            return gn <= wn + 1e-09
        return gn < wn

    @_soft('')
    def g3_need_proof(self, ident: str, need: str, veto: bool=True) -> str:
        prop, _, value = need.partition(':')
        prop, value = prop.strip(), value.strip()
        if not prop or not value or any(need == n for _, n in self.refs):
            return ''
        if veto and any(_same_prop(prop, p) for p, _ in self.overrides(ident)):
            return ''
        if self.g3_code_barred(ident, need):
            return ''
        record = self.full.get(ident) or self.rows.get(ident) or {}
        block = _fact_block(record) or {}
        tier, keys = self.g3_pf_attrs(block, prop)
        vals: dict[str, str] = {}
        for k in keys:
            v = self.g3_pf_value(block[k])
            if v is None:
                return ''
            vals[k] = v
        every = tier in ('a', 'b')
        low = ' '.join(value.lower().split())

        def plain(want: str) -> str:
            hits = [k for k in keys if any(self.g3_pf_plain(prop, k, part, want) for part in self.g3_pf_items(vals[k]))]
            if hits and (not every or len(hits) == len(keys)):
                return f'{hits[0]}={vals[hits[0]][:60]}'
            return ''
        if keys:
            said = plain(value)
            if said:
                return said
        limit = self.g3_pf_limit(low)
        if limit:
            op, rest = limit
            want = self.g3_pf_qty(rest)
            if not want or not keys:
                return ''
            for k in keys:
                got = self.g3_pf_qty(vals[k]) or (self.g3_pf_lead_qty(vals[k]) if want[1] else None)
                if not got or not self.g3_pf_compare(op, want, got):
                    return ''
            return f'{keys[0]}={vals[keys[0]][:60]}'
        neg = re.match(G3_PF_NOT, low)
        if neg and not re.search('[a-z]{3,}(?:ed|able|ible)$', low[neg.end():].strip()):
            gone = low[neg.end():].strip()
            if not keys or not gone or re.match('[a-z]+\\s+than\\b', gone):
                return ''
            bad = set(self.g3_pf_tokens(gone))
            for k in keys:
                have = self.g3_pf_tokens(vals[k])
                if have == self.g3_pf_tokens(gone) or (bad and bad <= set(have)):
                    return ''
            return f'{keys[0]}={vals[keys[0]][:60]}'
        if re.search(G3_PF_REL, low):
            return ''
        alts = [a.strip() for a in re.split('\\s*,\\s*|\\s+or\\s+', value) if a.strip()] if re.search('\\bor\\b', low) else [value]
        if keys:
            if len(alts) > 1:
                hits = [k for k in keys if any(self.g3_pf_plain(prop, k, part, a) for a in alts for part in self.g3_pf_items(vals[k]))]
                if hits and (not every or len(hits) == len(keys)):
                    return f'{hits[0]}={vals[hits[0]][:60]}'
            return ''
        cat_key = self.category_key()
        texts = [str(v) for k, v in record.items() if isinstance(v, str) and k != cat_key]
        for a in alts:
            want = self.g3_pf_tokens(a)
            if not any(t.isalpha() and len(t) >= 2 for t in want):
                continue
            for t in texts:
                have = self.g3_pf_tokens(t)
                if any(have[i:i + len(want)] == want for i in range(len(have) - len(want) + 1)):
                    return f'"{a}" in its text'
        return ''

    def g3_pf_unit_gap(self, ident: str, need: str) -> str:
        prop, _, value = need.partition(':')
        limit = self.g3_pf_limit(' '.join(value.strip().lower().split()))
        want = self.g3_pf_qty(limit[1]) if limit else None
        if not want or not want[1]:
            return ''
        block = _fact_block(self.full.get(ident) or {}) or {}
        for k in self.g3_pf_attrs(block, prop.strip())[1]:
            got = self.g3_pf_qty(str(block[k])) or self.g3_pf_lead_qty(str(block[k]))
            if got and got[1] and got[1] != want[1]:
                return f'{k}={str(block[k])[:40]}'
        return ''

    def g3_pf_shown(self, ident: str, need: str) -> bool:
        prop, _, value = need.partition(':')
        low = ' '.join(value.strip().lower().split())
        if not (self.g3_pf_limit(low) or re.match(G3_PF_NOT, low)):
            return True
        if not self.g3_pf_attrs(_fact_block(self.full.get(ident) or {}) or {}, prop.strip())[1]:
            return True
        return bool(self.g3_need_proof(ident, need, False)) or bool(self.g3_pf_unit_gap(ident, need))

    def g3_code_barred(self, ident: str, need: str) -> bool:
        codes = _codes(need.partition(':')[2])
        if not codes:
            return False
        mark = self.fit_index()['marks'].get(ident)
        if mark is None:
            record = self.full.get(ident) or self.rows.get(ident) or {}
            text = ' '.join(str(v) for v in record.values() if isinstance(v, str))
            text += ' ' + '. '.join(f'{k} {v}' for block in record.values() if isinstance(block, dict) for k, v in block.items() if isinstance(v, str))
            mark = _fit_marks(text)
            self.g3_fit_marks(mark, text)
        bars = set(mark.get('bars') or [])
        return any(_code_hit(bar, code) or _code_hit(code, bar) for bar in bars for code in codes)

    def g3_store_field(self, key: str) -> bool:
        name = _words(key)
        blocks = [(self.g3_line_item(i), _fact_block(r) or {}) for i, r in self.full.items()]
        blocks = [(n, b) for n, b in blocks if b]
        having = [n for n, b in blocks if any(_words(k) == name for k in b)]
        return len(blocks) >= 4 and 2 * len(having) >= len(blocks) and len(set(having)) >= min(2, len(self.items))

    def g3_variant_text(self, line: str, number: int, need: str, cart: list[str]) -> str:
        k2, v2 = self.g3_variant(line, need) or ('', '')
        prop = need.partition(':')[0].strip()
        others = [i for i in sorted(self.full, key=lambda i: (self.price_of(i) if self.price_of(i) is not None else float('inf'), i)) if i not in cart and self.g3_line_item(i) == number and self.buyable(i) and self.shows_need(i, need)][:G3_FIGURE_ALTS]
        text = f"{line}'s attribute for {prop} lists several choices, and its own {k2}='{v2[:40]}' says which one this listing is, so it does not meet '{need}'"
        return text + ('. Listings read so far that state it: ' + ', '.join(f'{i} ({self.price_of(i):g})' for i in others) if others else f". Search for a listing whose own record states {need.partition(':')[2].strip()}")

    @_soft('')
    def g3_cart_note(self, name: str) -> str:
        if not G3_ON or name != self.roles.get('cart') or self.finished:
            return ''
        cart = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        units = {i: self.held_units(i) or 0 for i in cart}
        refs = {x for _, x in self.refs}
        notes = []
        for line in cart:
            number = self.g3_line_item(line)
            block = _fact_block(self.full.get(line) or {}) or {}
            if not number or not block:
                continue
            for owner, need in self.needs_now():
                mark = f'{line}|{need}'
                if owner != number or need in refs or mark in self.g3_cart_noted:
                    continue
                if self.g3_variant(line, need):
                    text = self.g3_variant_text(line, number, need, cart)
                elif self.g3_bound(need) and self.g3_unkeyed(line, number, need, block):
                    text = self.g3_unkeyed_text(line, number, need, cart, units)
                else:
                    continue
                self.g3_cart_noted.add(mark)
                notes.append(text)
        if not notes:
            return ''
        self.trace.append({'kind': 'd6', 'fix': 'r22-cart-note', 'notes': [n[:80] for n in notes[:3]]})
        return '\n[Cairn] ' + '. '.join(notes[:3]) + '. The checkout will not pass that line: replace it now.'

    def g3_variant(self, ident: str, need: str) -> tuple[str, str] | None:
        prop, _, value = need.partition(':')
        low = ' '.join(value.strip().lower().split())
        if not prop.strip() or not low or re.search(G3_COMPARE, low) or re.search(G3_COND, low) or re.search('\\d', low):
            return None
        block = {k: v for k, v in (_fact_block(self.full.get(ident) or {}) or {}).items() if not re.match(G3_PF_EMPTY, str(v).strip().lower())}
        keys = [k for k in block if _spelled(k) == _spelled(prop.strip())] or self.g3_pf_attrs(block, prop.strip())[1]
        wants = [self.g3_pf_tokens(a) for a in self.g3_alts(low)]
        if any(self.g3_pf_tokens(v) in wants for k, v in block.items() if k not in keys):
            return None
        for k in keys:
            if str(block[k]) in _FIRST_SPELLING:
                continue
            items = [self.g3_pf_tokens(x) for x in self.g3_pf_items(block[k], slashes=False, brackets=False)]
            if len(items) < 3 or not any(w in items for w in wants):
                continue
            for k2, v2 in block.items():
                if k2 in keys or _spelled(k2) & (_spelled(prop) | _spelled(k)):
                    continue
                if not self.g3_store_field(k2):
                    continue
                own = self.g3_pf_tokens(v2)
                if own and own in items and own not in wants:
                    return k2, str(v2)
        return None

    def g3_shows(self, ident: str, need: str) -> str:
        if self.g3_code_barred(ident, need):
            return ''
        if self.g3_variant(ident, need):
            return ''
        self.g3_in_shows = True
        try:
            said = self.shows_need(ident, need)
        finally:
            self.g3_in_shows = False
        if said:
            return said
        proof = self.g3_need_proof(ident, need)
        if proof:
            self.g3_proof_log(ident, need, proof)
        return proof

    def g3_proof_log(self, ident: str, need: str, proof: str) -> None:
        mark = f'{ident}|{need}'
        if mark not in self.g3_proofs_seen:
            self.g3_proofs_seen.add(mark)
            if len(self.g3_proofs_seen) <= 12:
                self.trace.append({'kind': 'd6', 'fix': '#241', 'id': ident, 'need': need[:50], 'proof': proof[:60]})

    def g3_old_states(self, block: dict[str, Any], prop: str, value: str) -> bool:
        split = lambda text: set(re.sub('[,/;|]', ' ', _words(text)).split())
        words = split(value)
        if not words or re.search(G3_COMPARE, value.lower()):
            return False
        return any(_names(_spelled(prop), _spelled(k)) and words <= split(str(v)) for k, v in block.items())

    def g3_states_needs(self, ident: str, number: int) -> bool:
        block = _fact_block(self.full.get(ident) or {}) or {}
        for owner, need in self.needs_now():
            if owner != number:
                continue
            prop, _, value = need.partition(':')
            if not (self.g3_old_states(block, prop, value) or self.g3_need_proof(ident, need, False)):
                return False
        return True


    def g3_kin_words(self, record: Any) -> set[str]:
        cat_key = self.category_key()
        texts = [str(v) for k, v in (record or {}).items() if isinstance(v, str) and k != cat_key]
        longest = max(texts, key=len) if texts else ''
        return set(re.findall('[a-z0-9]+', longest.lower()))

    def g3_kin_miss(self, ident: str) -> tuple[int, str] | None:
        number = self.g3_line_item(ident)
        refs = {x for _, x in self.refs}
        needs = [need for n, need in self.needs_now() if n == number and need not in refs and ':' in need]
        if not number or len(needs) < 2:
            return None
        missed = [need for need in needs if not self.shows_need(ident, need)]
        if len(missed) != 1:
            return None
        prop, _, value = missed[0].partition(':')
        low = value.strip().lower()
        if re.search('\\d', low) or re.search(G3_COMPARE, low) or re.search(G3_COND, low) or re.search(G3_PF_REL, low) or re.search('\\bor\\b', low):
            return None
        block = {k: v for k, v in (_fact_block(self.full.get(ident) or {}) or {}).items() if not re.match(G3_PF_EMPTY, str(v).strip().lower())}
        tier, keys = self.g3_pf_attrs(block, prop.strip())
        if tier == 'a':
            keys = [k for k in block if _spelled(k) == _spelled(prop.strip())]
        if not keys:
            return None
        want = set(self.g3_pf_tokens(value))
        name = {t for t in self.g3_pf_tokens(prop) if len(t) > 2}
        for k in keys:
            have = set(self.g3_pf_tokens(block[k]))
            if (want and want <= have) or (name and name <= have):
                return None
        return number, missed[0]

    def g3_kin_fits_task(self) -> bool:
        steps = self.brief.get('steps')
        steps = steps if isinstance(steps, int) and not isinstance(steps, bool) and steps > 0 else self.max_steps
        return len(self.items) <= G3_KIN_ITEMS and steps < G3_KIN_STEPS

    def g3_kin_pick(self) -> tuple[str, str, list[str]] | None:
        refs = {x for _, x in self.refs}
        fitted: dict[int, bool] = {}
        for near in reversed(list(self.full)):
            got = self.g3_kin_miss(near)
            if not got:
                continue
            number, need = got
            if number not in fitted:
                needs = [x for n, x in self.needs_now() if n == number and x not in refs and ':' in x]
                shown = list(self.full) + [i for i in self.seen_order if i not in self.full]
                fitted[number] = any(self.g3_line_item(i) == number and self.buyable(i) and all(self.shows_need(i, x) or self.g3_need_proof(i, x) for x in needs) for i in shown)
            if fitted[number]:
                continue
            mine = self.g3_kin_words(self.full[near])
            if len(mine) < G3_KIN_WORDS:
                continue
            kin = []
            for ident in self.seen_order:
                if ident in self.full or ident in self.g3_kin_offered or not self.buyable(ident) or self.g3_line_item(ident) != number or not self.g3_in_budget(ident, number):
                    continue
                other = self.g3_kin_words(self.rows.get(ident) or {})
                if other and len(mine & other) >= G3_KIN_SHARE * len(mine | other):
                    kin.append(ident)
            if kin:
                return near, need, kin[:max(1, self.compare_room())]
        return None

    @_soft('')
    def g3_kin(self, reading: bool) -> str:
        if not G3_ON or not reading or self.finished or self.g3_kin_done >= G3_KIN_TIMES or self.clock() > HUNT_BY or self.rushed() or self.left() <= self.tail() + G3_KIN_KEEP:
            return ''
        if not self.g3_kin_fits_task():
            return ''
        got = self.g3_kin_pick()
        if got:
            near, need, kin = got
            self.g3_kin_offered.update(kin)
            texts = self.fill_facts(kin, self.tail() + G3_KIN_KEEP)
            if not texts:
                return ''
            self.g3_kin_done += 1
            self.trace.append({'kind': 'd6', 'fix': '#244', 'near': near, 'need': need[:50], 'kin': kin})
            prop = need.partition(':')[0].strip()
            return f"\n[Cairn] {near} meets every requirement but '{need}': its own {prop} says otherwise. These rows carry the same description, so they are the same product from other sellers, and Cairn read them: judge each one's {prop} against the request.\n" + '\n'.join(texts)
        return ''


    def g3_ovr_queries(self, number: int, resolved: str) -> list[str]:
        plain = [v for v, _ in self.value_words(number)]
        alts: list[str] = []
        refs = {x for _, x in self.refs}
        for n, need in self.needs_now():
            if n != number or need in refs or len(alts) >= G3_OVR_ALTS:
                continue
            value = need.partition(':')[2].strip()
            low = value.lower()
            if not re.search('\\bor\\b', low) or re.search(G3_COMPARE, low) or re.search(G3_PF_REL, low) or re.search('\\b(?:page|shown)\\b', low):
                continue
            for a in re.split('\\s*,\\s*|\\s+or\\s+', re.sub('^(?:either|one of|any of)\\s+', '', low)):
                if a.strip() and len(a.split()) <= G3_OVR_ALT_WORDS and len(alts) < G3_OVR_ALTS:
                    alts.append(a.strip())
        noun = self.hunt_words(number)[0]
        base = ' '.join([resolved] + plain[:2])
        return [' '.join(w for w in (base, a, noun) if w) for a in alts] or [' '.join(w for w in (base, noun) if w)]

    def g3_covers(self, part: str, device: str, index: dict[str, Any]) -> bool:
        codes = set(index['marks'].get(device, {}).get('codes') or [])
        bars = set(index['marks'].get(part, {}).get('bars') or [])
        return bool(codes) and any(_code_hit(p, c) for p in self.fit_set(part, index) for c in codes) and not any(_code_hit(p, c) for p in bars for c in codes)

    def g3_ovr_meets(self, ident: str, number: int, held: str, resolved: str) -> bool:
        refs = {x for _, x in self.refs}
        for n, need in self.needs_now():
            if n != number:
                continue
            if need in refs:
                value = resolved if need == held else self.ref_values.get(need)
                if not value or not self.shows_need(ident, need.partition(':')[0] + ': ' + str(value)):
                    return False
            elif not self.shows_need(ident, need):
                gap = self.g3_pf_unit_gap(ident, need)
                if not gap:
                    return False
                self.g3_ovr_gaps.setdefault(ident, []).append(f"{gap} for '{need}'")
        return True

    @_soft(None)
    def g3_ovr_swap(self) -> tuple[str, str] | None:
        if not G3_ON or self.clock() > HUNT_BY or not self.value_template():
            return None
        cat_key = self.category_key()
        refs = {x for _, x in self.refs}
        tried = 0
        for line in self.cart_ids():
            number = self.owner_of(str((self.rows.get(line) or {}).get(cat_key) or '')) if cat_key else 0
            if not number or tried >= G3_OVR_LINES:
                continue
            for prop, _ in self.overrides(line):
                held = next((need for n, need in self.needs_now() if n == number and need in refs and _same_prop(need.split(':', 1)[0], prop)), None)
                mark = f'{line}|{_words(prop)}'
                resolved = str(self.ref_values.get(held) or '').strip() if held else ''
                if not held or mark in self.g3_ovr_done or mark not in self.override_held or not resolved or len(resolved.split()) > G3_OVR_REF_WORDS or resolved.lower() in held.lower() or re.search(G3_PF_REL, resolved.lower()):
                    continue
                self.g3_ovr_done.add(mark)
                tried += 1
                got = self.g3_ovr_hunt(line, number, held, resolved)
                if got is not None:
                    return got
        return None

    def g3_ovr_hunt(self, line: str, number: int, held: str, resolved: str) -> tuple[str, str] | None:
        tool, base, field = self.value_template()
        pages, rows = 0, []
        for query in self.g3_ovr_queries(number, resolved):
            args: dict[str, Any] = {}
            for page in range(G3_OVR_PAGES):
                if self.finished or self.left() < HUNT_KEEP + self.tail() or self.clock() > HUNT_BY + HUNT_GRACE:
                    break
                if page == 0:
                    faults: list[str] = []
                    args = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
                    if faults:
                        break
                reply = self.act(tool, args)
                if reply is None:
                    break
                seen = reply.get('observation')
                self.observe(tool, seen)
                pages += 1
                rows += [i for i, _ in self.records_in(seen) if i not in rows]
                nxt = self.paging(tool, seen)
                if not nxt or nxt[3] is None or nxt[0] <= nxt[1] * (page + 1):
                    break
                faults = []
                args = _shape({**args, nxt[2]: nxt[3]}, self.schemas.get(tool), 'args', faults)
                if faults:
                    break
        if not pages:
            return None
        cart = self.cart_ids()
        qty = self.items[number - 1].qty
        index = self.fit_index() if self.bound else None
        parts = [p for p, m in self.bound if m == number]
        verified = [i for p in parts for i in self.item_ids(p) if i in self.full and self.buyable(i) and self.price_of(i) is not None and all(self.shows_need(i, need) for n, need in self.needs_now() if n == p and need not in {x for _, x in self.refs})]
        cands = [i for i in rows if self.g3_line_item(i) == number and i not in cart and self.buyable(i) and self.price_of(i) is not None and (not isinstance(self.budget, (int, float)) or self.price_of(i) * qty <= self.budget + 1e-09)]
        if verified and index is not None:
            cands = [i for i in cands if any(self.g3_covers(v, i, index) for v in verified)]
        cands.sort(key=lambda i: (self.price_of(i) or 0.0, i))
        room = 2 * self.compare_room() if self.compare_facts() is True else HUNT_FIT_OPENS
        texts = self.fill_facts([i for i in cands if i not in self.full][:room], self.tail() + 2)
        picks = [i for i in cands if i in self.full and self.buyable(i) and self.g3_ovr_meets(i, number, held, resolved)]
        swap = ''
        if picks and index is not None and parts:
            index = self.fit_index()
            held_parts = [i for i in cart if any(self.g3_line_item(i) == p for p in parts)]
            if not any(self.g3_covers(i, picks[0], index) for i in held_parts):
                good = sorted((v for v in verified if self.g3_covers(v, picks[0], index)), key=lambda i: (self.price_of(i) or 0.0, i))
                swap = good[0] if good else ''
        self.trace.append({'kind': 'd6', 'fix': '#237', 'line': line, 'item': number, 'pages': pages, 'rows': len(rows), 'opened': len(texts), 'picks': picks[:3], 'swap': swap, 'verified': verified[:3], 'left': self.left(), 'at': round(self.clock(), 1)})
        read = ('\n'.join(texts) + '\n') if texts else ''
        prop = held.split(':', 1)[0].strip()
        if not picks:
            return read, f" Cairn searched with the value that listing gives ({resolved}) and read the cheapest rows; none of them states every requirement, so follow the instruction above."
        pick = picks[0]
        said = f" Cairn searched with the value that listing gives ({resolved}): {pick} ({self.price_of(pick):g} each) states {prop} {resolved} and meets the item's other requirements in its own record"
        gaps = self.g3_ovr_gaps.get(pick) or []
        if gaps:
            said += ' (convert and check: ' + '; '.join(gaps[:2]) + ', given in another unit)'
        if swap:
            said += f"; with it, swap the fitting part line to {swap} ({self.price_of(swap):g} each), which fits it"
        now = (self.price_of(line) or 0.0) * qty
        new = (self.price_of(pick) or 0.0) * qty
        if self.brief.get('pick') == 'cheapest' and new < now - 1e-09:
            return read, said + f". It is cheaper than {line}, so {line}'s pointed-at listing need not be opened: replace {line} with {pick}" + (' and the part line as named' if swap else '') + ', then check out.'
        return read, said + f". Resolve the pointed-at listing first; replace {line} with {pick} only if that listing's {prop} fails the requirement."

    def g3_ovr_text(self, hold: str) -> str:
        got = self.g3_ovr_swap()
        if not got:
            return hold
        read, said = got
        return read + hold + said


    @staticmethod
    def g3_series_stem(code: str) -> str:
        return re.sub('\\d+$', '', str(code))

    def g3_kin_series(self, namer: str, families: set[str], index: dict[str, Any]) -> list[str]:
        stems = {self.g3_series_stem(f) for f in families if len(re.sub('[^a-z]', '', self.g3_series_stem(f).lower())) >= 2}
        named = list((index['marks'].get(namer) or {}).get('named') or [])
        if not stems or any(c in families for c in named):
            return []
        return [c for c in named if c not in families and self.g3_series_stem(c) in stems and c != self.g3_series_stem(c)]

    def g3_link_pairs(self, part: int, main: int, carried: str, namer: str, carrier: str, families: set[str], index: dict[str, Any]) -> str:
        if not G3_ON:
            return ''
        devices = [i for i in self.item_ids(main) if not self.sold_out(i)]
        parts = [i for i in self.item_ids(part) if not self.sold_out(i)]
        qty_d, qty_p = self.items[main - 1].qty, self.items[part - 1].qty
        cart = set(self.cart_ids())
        pairs = []
        for d in devices:
            best = None
            for q in parts:
                if (d in cart and q in cart) or self.price_of(d) is None or self.price_of(q) is None:
                    continue
                c, n = (q, d) if carrier == part else (d, q)
                if self.link_holds(c, n, families, index) is not True:
                    continue
                cost = self.price_of(d) * qty_d + self.price_of(q) * qty_p
                if isinstance(self.budget, (int, float)) and cost > self.budget + 1e-09:
                    continue
                rank = (d != namer and d != carried, q not in self.full, d not in self.full, cost)
                if best is None or rank < best[0]:
                    best = (rank, d, q, cost)
            if best:
                pairs.append(best)
        pairs.sort()
        if not pairs:
            return ''
        said = []
        for _, d, q, cost in pairs[:G3_KIN_PAIRS]:
            note = [x for x in (d, q) if x not in self.full]
            said.append(f'{d} with {q} ({cost:g} together' + (f"; open {', '.join(note)} to check" if note else '') + ')')
        self.trace.append({'kind': 'd6', 'fix': '#193', 'line': carried, 'device': namer, 'pairs': [[d, q] for _, d, q, _ in pairs[:G3_KIN_PAIRS]]})
        return '. No seen listing carries that series; seen pairs that share a series: ' + '; '.join(said)


    def g3_switch_flag(self, line: str, number: int) -> tuple[str, str, str] | None:
        record = self.full.get(line) or {}
        block = _fact_block(record) or {}
        refs = {x for _, x in self.refs}
        for owner, need in self.needs_now():
            prop, _, value = need.partition(':')
            low = value.strip().lower()
            if owner != number or need in refs or not low or re.search('\\d', low) or re.search(G3_COMPARE, low) or re.search(G3_COND, low) or re.search(G3_PF_REL, low) or re.search('\\bor\\b', low):
                continue
            if self.shows_need(line, need):
                continue
            tier, keys = self.g3_pf_attrs(block, prop.strip())
            if tier != 'c' or not keys or any(self.g3_holds(value.strip(), str(block[k])) for k in keys):
                continue
            others = ' '.join(self.g3_texts({k: v for k, v in record.items() if not isinstance(v, dict)})) + ' ' + ' '.join(f'{_words(k)} {v}' for k, v in block.items() if k not in keys)
            if self.g3_holds(value.strip(), others):
                return need, keys[0], str(block[keys[0]])
        return None

    def g3_switch_search(self, query: str, pages: int, kind: str = '') -> list[str]:
        plan = self.value_template()
        if not plan:
            return []
        tool, base, field = plan
        args: dict[str, Any] = {}
        rows: list[str] = []
        for page in range(pages):
            if self.finished or self.left() <= self.tail() + HUNT_KEEP or self.clock() > HUNT_BY:
                break
            faults: list[str] = []
            if page == 0:
                args = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
                if faults:
                    break
            reply = self.act(tool, args)
            if reply is None:
                break
            seen = reply.get('observation')
            self.observe(tool, seen)
            rows += [i for i, _ in self.records_in(seen) if i not in rows]
            nxt = self.paging(tool, seen)
            if not nxt or nxt[3] is None or nxt[0] <= len(rows):
                break
            args = _shape({**args, nxt[2]: nxt[3]}, self.schemas.get(tool), 'args', faults)
            if faults:
                break
        return rows

    def g3_item_cap(self, number: int) -> float | None:
        unit = str(self.brief.get('budget_unit') or '').strip().lower()
        name = {w for w in _stem(self.items[number - 1].name) if len(w) >= 3}
        if not unit or not name:
            return None
        for rule in _items(self.brief.get('rules')):
            low = str(rule).lower()
            m = re.search('(\\d[\\d,]*(?:\\.\\d+)?)\\s*' + re.escape(unit), low)
            if m and name <= _stem(low) and re.search('\\beach\\b|\\bper\\b', low):
                return float(m.group(1).replace(',', ''))
        return None

    def g3_waiver(self, part: int, main: int) -> str:
        name = {w for w in _stem(self.items[main - 1].name) if len(w) >= 4} | {w for w in _stem(self.items[main - 1].shelf or '') if len(w) >= 4}
        for n, need in self.needs_now():
            if n != part:
                continue
            m = re.search('\\b(?:unless|except)\\b(.*)$', need.partition(':')[2], re.I)
            if m and _stem(m.group(1)) & name:
                words = re.findall('[a-z0-9]+', m.group(1).lower())
                if words:
                    return words[-1]
        return ''

    @_soft('')
    def g3_switch_hold(self) -> str:
        if not G3_ON or self.g3_switch_done or not self.bound or self.clock() > HUNT_BY or self.left() <= self.tail() + HUNT_KEEP + G3_SWITCH_ROOM:
            return ''
        index = self.fit_index()
        cart = self.cart_ids()
        for part, main in self.bound:
            system = self.link_system(part, main, index)
            if not system or system[0] != part:
                continue
            families = system[2]
            devices = [i for i in cart if self.g3_line_item(i) == main]
            lines = [i for i in cart if self.g3_line_item(i) == part]
            if len(devices) != 1 or not lines:
                continue
            device = devices[0]
            own = set((index['marks'].get(device) or {}).get('named') or []) & families
            for line in lines:
                flag = self.g3_switch_flag(line, part)
                if not flag or not own:
                    continue
                self.g3_switch_done = True
                return self.g3_switch_run(part, main, device, line, flag, own, families)
        return ''

    def g3_switch_run(self, part: int, main: int, device: str, line: str, flag: tuple[str, str, str], own: set[str], families: set[str]) -> str:
        need, key, said = flag
        value = need.partition(':')[2].strip()
        texts: list[str] = []
        index = self.fit_index()
        series_of = lambda i: set((index['marks'].get(i) or {}).get('fam') or []) & families
        shows_value = lambda i: self.g3_holds(value, ' '.join(self.g3_texts(self.rows.get(i) or self.full.get(i) or {})))
        cap = self.g3_item_cap(part)
        capped = lambda i: cap is None or (self.price_of(i) is not None and self.price_of(i) <= cap + 1e-09)
        same = [i for i in self.item_ids(part) if i != line and series_of(i) & own and self.buyable(i) and capped(i)]
        good = [i for i in same if i in self.full and self.shows_need(i, need)]
        if not good:
            for s in sorted(own)[:1]:
                self.g3_switch_search(f'{s} {value}', G3_SWITCH_PAGES)
            index = self.fit_index()
            cand = sorted((i for i in self.item_ids(part) if i != line and i not in self.full and set((index['marks'].get(i) or {}).get('fam') or []) & own and self.buyable(i) and self.price_of(i) is not None and capped(i) and shows_value(i)), key=lambda i: (self.price_of(i), i))[:2]
            texts += self.fill_facts(cand, self.tail() + HUNT_KEEP)
            good = [i for i in cand if i in self.full and self.shows_need(i, need)]
        head = f"[Cairn] {line} fails '{need}': its own {key} says '{said[:40]}', and an attribute named for the property decides over the title or other keys."
        if good:
            self.trace.append({'kind': 'd6', 'fix': '#197', 'line': line, 'same_series': good[:2]})
            return ('\n'.join(texts) + '\n' if texts else '') + head + f" {good[0]} ({self.price_of(good[0]):g}) is of the same series and states it: put it in place of {line}, check its other requirements, then check out."
        waiver = self.g3_waiver(part, main)
        words = [v for v, _ in self.value_words(main)][:2] + ([waiver] if waiver else [])
        query = ' '.join(words) or self.hunt_words(main)[0]
        if query:
            self.g3_switch_search(query, 1)
        index = self.fit_index()
        qty = self.items[main - 1].qty
        devs = []
        for d in self.item_ids(main):
            named = (set((index['marks'].get(d) or {}).get('named') or []) & families) or set(self.g3_kin_series(d, families, index))
            if d == device or not named or named & own or not self.buyable(d) or self.price_of(d) is None:
                continue
            if isinstance(self.budget, (int, float)) and self.price_of(d) * qty > self.budget + 1e-09:
                continue
            if d in self.full and any(self.g3_contradicts_need(d, x) for n, x in self.needs_now() if n == main and not self.described(main, x)):
                continue
            text = ' '.join(self.g3_texts(self.rows.get(d) or self.full.get(d) or {})).lower()
            devs.append(((0 if waiver and waiver in text else 1), self.price_of(d), d, sorted(named)[0]))
        devs.sort()
        best: dict[str, tuple[Any, ...]] = {}
        for row in devs:
            best.setdefault(row[3], row)
        pairs, others = [], list(best)
        for series in others[:G3_SWITCH_SERIES]:
            if self.left() <= self.tail() + HUNT_KEEP + G3_SWITCH_ROOM or self.clock() > HUNT_BY:
                break
            d = best[series][2]
            self.g3_switch_search(f'{series} {value}', G3_SWITCH_PAGES)
            index = self.fit_index()
            cand = sorted((i for i in self.item_ids(part) if i != line and series in ((index['marks'].get(i) or {}).get('fam') or []) and self.buyable(i) and self.price_of(i) is not None and capped(i) and shows_value(i)), key=lambda i: (self.price_of(i), i))[:2]
            texts += self.fill_facts([x for x in [d] + cand if x not in self.full], self.tail() + HUNT_KEEP)
            got = [i for i in cand if i in self.full and self.shows_need(i, need)]
            if got:
                pairs.append((d, series, got[0]))
                break
        self.trace.append({'kind': 'd6', 'fix': '#197', 'line': line, 'device': device, 'own': sorted(own), 'other': others[:4], 'pairs': pairs, 'read': len(texts), 'left': self.left(), 'at': round(self.clock(), 1)})
        out = ('\n'.join(texts) + '\n' if texts else '') + head + f" No {self.items[part - 1].name} of {device}'s series ({', '.join(sorted(own))}) read states it, so do not check out with it: the {self.items[main - 1].name} must change with it."
        if pairs:
            d, series, q = pairs[0]
            return out + f" Pair found: {d} (series {series}, {self.price_of(d):g} each) with {q} ({self.price_of(q):g}). Check every requirement, condition and limit against the records, then put that pair in place of both lines."
        return out + f" Other series seen: {', '.join(others[:4]) or 'none'}. Search the {self.items[main - 1].name} with its requirement values" + (f' and {waiver}' if waiver else '') + f", and the {self.items[part - 1].name} with '{value}' and a series code, paging on; replace both lines with such a pair, and keep the cart only when none turns up."

    def g3_contradicts_need(self, ident: str, need: str) -> bool:
        prop, _, value = need.partition(':')
        low = value.strip().lower()
        if not low or re.search('\\d', low) or re.search(G3_COMPARE, low) or re.search(G3_COND, low) or re.search(G3_PF_REL, low):
            return False
        block = _fact_block(self.full.get(ident) or {}) or {}
        keys = self.g3_pf_attrs(block, prop.strip())[1]
        return bool(keys) and not any(self.g3_holds(a, str(block[k])) for k in keys for a in self.g3_alts(value.strip()))


    def g3_prop_words(self, prop: str) -> set[str]:
        return {w for w in _spelled(prop) if len(w) >= 2 and not re.match(G3_STOP, w) and not w.isdigit()}

    def g3_figure_named(self, ident: str, bound: dict[str, Any], prop: str) -> str:
        words = self.g3_prop_words(prop)
        if not words:
            return ''
        record = self.full.get(ident) or {}
        row = self.rows.get(ident) or {}
        texts = self.g3_texts(record) + self.g3_texts(row)
        for text in texts:
            low = str(text).lower()
            for m in re.finditer('(?<![a-z0-9.])(\\d+(?:\\.\\d+)?)\\s*-?\\s*([a-z]+|["\'])(?![a-z])', low):
                if not self.g3_unit_like(m.group(2), bound['unit']):
                    continue
                after = re.match('((?:\\s+[a-z0-9\\-]+){1,%d})' % (G3_STATED_GAP + 1), low[m.end():])
                if after and any(_spelled(w) & words for w in after.group(1).split()):
                    return (m.group(0) + after.group(1)).strip()
        return ''

    def g3_stated_gap(self, line: str, number: int, need: str, bound: dict[str, Any], block: dict[str, Any], cart: list[str]) -> bool:
        if not G3_ON or not G3_STATED_FIGURE or not bound.get('dir') or self.brief.get('pick') in ('cheapest', 'most', 'least'):
            return False
        prop = bound['prop']
        words = self.g3_prop_words(prop)
        if not words or any(_spelled(k) & words for k in block) or self.shows_need(line, need):
            return False
        if not self.g3_figure_named(line, bound, prop):
            return False
        peers = [i for i in self.full if i != line and self.g3_line_item(i) == number and any(self.g3_part_named(k, prop) and re.search('\\d', str(v)) for k, v in (_fact_block(self.full.get(i) or {}) or {}).items())]
        if len(peers) < 2:
            return False
        if not self.g3_stated_alts(line, number, need, bound, cart, True):
            self.g3_stated_hunt(number, bound, cart)
        if not self.g3_stated_alts(line, number, need, bound, cart):
            self.g3_figure_held.add(f'{line}|{need}')
            self.trace.append({'kind': 'd6', 'fix': '#276', 'gap': line, 'need': need[:40], 'peers': len(peers), 'alts': 0})
            return False
        return True

    def g3_stated_alts(self, line: str, number: int, need: str, bound: dict[str, Any], cart: list[str], proven_only: bool=False) -> list[str]:
        others = [b for b in (self.g3_bound(x) for n, x in self.needs_now() if n == number and x != need) if b and b['dir']]
        rest = sum((self.price_of(i) or 0.0) * (self.held_units(i) or 0) for i in cart if i != line)
        qty = self.items[number - 1].qty
        out = []
        for ident in sorted(self.full, key=lambda i: (self.price_of(i) if self.price_of(i) is not None else float('inf'), i)):
            price = self.price_of(ident)
            if ident in cart or price is None or not self.buyable(ident) or self.g3_line_item(ident) != number:
                continue
            if isinstance(self.budget, (int, float)) and (price if self.brief.get('budget_scope') == 'each' else rest + price * qty) > self.budget + 1e-09:
                continue
            block = _fact_block(self.full.get(ident) or {}) or {}
            if not any(self.g3_part_named(k, bound['prop']) and self.g3_all_inside(str(v), bound) for k, v in block.items()):
                continue
            broken, unsure = False, False
            for o in others:
                said = [str(block[k]) for k in block if self.g3_key_names(o['prop'], k) and re.search('\\d', str(block[k]))]
                figures = [f for v in said for f in self.g3_figures(v, o['unit'])]
                if figures and not any(self.g3_inside(f, o) for f in figures):
                    broken = True
                elif said and not figures:
                    unsure = True
            if not broken and (not proven_only or not unsure):
                out.append(ident)
        return out

    def g3_stated_hunt(self, number: int, bound: dict[str, Any], cart: list[str]) -> None:
        if self.g3_stated_hunted or self.finished or self.rushed() or self.clock() > HUNT_BY or self.left() <= self.tail() + 8:
            return
        self.g3_stated_hunted = True
        plan = self.value_template()
        if not plan:
            return
        tool, base, field = plan
        words = self.g3_prop_words(bound['prop'])
        noun = self.hunt_words(number)[0]
        wanted = {w for v, _ in self.value_words(number) for w in _value_tokens(v)} | ({noun} if noun else set())
        paged = self.unread_pages(tool, {number: wanted}, min(FIT_PAGES, self.left() - self.tail() - 7)) if wanted else 0
        pool = self.g3_stated_pool(number, words, cart)
        searched = False
        if not pool and self.left() > self.tail() + 8:
            query = ' '.join(sorted(words) + ([noun] if noun else []))
            faults: list[str] = []
            args = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
            if not faults and self.query_is_new(tool, args):
                reply = self.act(tool, args)
                if reply is not None:
                    self.observe(tool, reply.get('observation'))
                    searched = True
            pool = self.g3_stated_pool(number, words, cart)
        opened = self.fill_facts(pool[:HUNT_FIT_OPENS], self.tail() + 3) if pool else []
        self.trace.append({'kind': 'd6', 'fix': '#276', 'hunt': number, 'paged': paged, 'searched': searched, 'pool': pool[:HUNT_FIT_OPENS], 'opened': len(opened), 'left': self.left()})

    def g3_stated_pool(self, number: int, words: set[str], cart: list[str]) -> list[str]:
        out = []
        for ident in self.seen_order:
            if ident in self.full or ident in cart or not self.buyable(ident) or self.price_of(ident) is None or self.g3_line_item(ident) != number:
                continue
            text = ' '.join(self.g3_texts(self.rows.get(ident) or {}))
            if any(_spelled(w) & words for w in re.findall('[a-z0-9]+', text.lower())):
                out.append(ident)
        return out

    def g3_stated_text(self, line: str, number: int, need: str, bound: dict[str, Any], cart: list[str], units: dict[str, int]) -> str:
        prop = bound['prop']
        said = self.g3_figure_named(line, bound, prop)
        alts = self.g3_stated_alts(line, number, need, bound, cart)
        peers = len([i for i in self.full if i != line and self.g3_line_item(i) == number and any(self.g3_part_named(k, prop) for k in (_fact_block(self.full.get(i) or {}) or {}))])
        self.trace.append({'kind': 'd6', 'fix': '#276', 'held': line, 'need': need[:40], 'said': said[:30], 'peers': peers, 'alts': alts[:3]})
        text = f"{line}'s record has no attribute for {prop}; its title or text says '{said}', while {peers} other listings of that item read so far state {prop} as an attribute of their own, so '{need}' is not shown in an attribute of its own (a figure in a title, a description or under another property's key is weaker evidence)"
        others = [b for b in (self.g3_bound(x) for n, x in self.needs_now() if n == number and x != need) if b and b['dir']]
        def shown(i: str) -> str:
            block = _fact_block(self.full.get(i) or {}) or {}
            said = [f'{k} {str(block[k])[:20]}' for o in others for k in block if self.g3_key_names(o['prop'], k)]
            return f'{i} ({self.price_of(i):g} each' + (f"; {', '.join(said[:2])}" if said else '') + ')'
        return text + '. Listings read so far whose own ' + prop + ' attribute states it inside the limit, cheapest first (check the other limits, converting units): ' + ' | '.join(shown(i) for i in alts[:G3_FIGURE_ALTS])


    def g3_stated_musts(self) -> None:
        text = ' '.join(str(self.request or '').split())
        added = []
        for m in re.finditer("(?:^|(?<=[.!?])\\s+)The ([a-z][a-z /&\\-]*?) of the ([a-z][a-z /&,'\\-]*?) (?:is|are) ([^.!?]+?)[.!?](?=\\s|$)", text, re.I):
            prop, name, value = m.group(1).strip().lower(), m.group(2).strip().lower(), m.group(3).strip()
            low = value.lower()
            if not prop or not value or re.search(G3_COND, low) or re.search(G3_PF_REL, low) or re.search('\\b(?:listed|page|value)\\b', low):
                continue
            want = {w for w in _spelled(name) if len(w) >= 3}
            owners = [n for n, it in enumerate(self.items, 1) if want and (want <= ({w for w in _spelled(it.name)} | {w for w in _spelled(it.shelf or '')}) or {w for w in _spelled(it.name) if len(w) >= 3} <= want)]
            if len(owners) != 1:
                continue
            item = self.items[owners[0] - 1]
            if any(_spelled(mu.split(':')[0]) == _spelled(prop) or _spelled(mu.split(':')[0]) & _spelled(prop) or self.g3_holds(value, mu) for mu in item.musts):
                continue
            need = f'{prop}: {value}'
            item.musts.append(need)
            added.append([owners[0], need])
        for n, item in enumerate(self.items, 1):
            m = re.match('([a-z0-9]+)-([a-z]+)\\s+\\S', str(item.name or ''), re.I)
            if not m:
                continue
            value, prop = m.group(1).lower(), m.group(2).lower()
            if not re.search('\\bin (?:a|an|the) ' + re.escape(value) + '[ -]' + re.escape(prop) + '\\b', text, re.I):
                continue
            if any(_spelled(mu.split(':')[0]) & _spelled(prop) for mu in item.musts):
                continue
            need = f'{prop}: {value}'
            item.musts.append(need)
            added.append([n, need])
        for n, item in enumerate(self.items, 1):
            if not isinstance(item.qty, int) or item.qty <= 1:
                continue
            stems = lambda t: {w[:-1] if len(w) > 3 and w.endswith('s') else w for w in re.findall('[a-z0-9]+', str(t).lower())}
            words = {w for w in stems(item.name) | stems(item.shelf or '') if len(w) >= 3}
            said = any(stems(m.group(1)) & words for m in re.finditer('(?<![\\d.,])' + str(item.qty) + '(?![\\d.,]?\\d)\\s*(?:x\\s+)?((?:[a-z&,\\-]+\\s+){0,5}[a-z&\\-]+)', text, re.I))
            if words and not said:
                added.append([n, f'quantity {item.qty} -> 1'])
                item.qty = 1
        if added:
            self.trace.append({'kind': 'd6', 'fix': '#287', 'stated_musts': added})

    def g3_cond_items(self) -> set[int]:
        out: set[int] = set()
        for n, need in self.needs_now():
            if re.search(G3_COND, need.lower()):
                hit = [k for k, other in enumerate(self.items, 1) if k != n and {w for w in _stem(other.name) if len(w) >= 4} & _stem(need)]
                if hit:
                    out |= {n, *hit}
        return out

    def g3_text_fit(self, ident: str, number: int) -> int | None:
        record = self.full.get(ident) or {}
        block = _fact_block(record) or {}
        if not block:
            return None
        by_text = 0
        title = self.title_key()
        for owner, need in self.needs_now():
            if owner != number:
                continue
            prop, _, value = need.partition(':')
            prop, value = prop.strip(), value.strip()
            low = value.lower()
            if not prop or not low or re.search(G3_COMPARE, low) or re.search(G3_COND, low) or re.search(G3_PF_REL, low) or re.search('\\bor\\b|\\bany\\b', low):
                return None
            if self.g3_variant(ident, need):
                return None
            words = re.findall('[a-z0-9]+', low)
            keys = [k for k in block if _names(_spelled(prop), _spelled(k))]
            if keys:
                if not any(set(words) <= set(re.findall('[a-z0-9]+', part.lower())) for k in keys for part in self.g3_pf_items(str(block[k]))):
                    return None
                continue
            if re.search('\\d', low):
                return None
            near = [k for k in block if _spelled(k) & _spelled(prop)]
            if any(not set(words) <= set(re.findall('[a-z0-9]+', str(block[k]).lower())) for k in near):
                return None
            phrase = '(?<![a-z0-9])' + '[^a-z0-9]+'.join(re.escape(w) for w in words) + '(?![a-z0-9])'
            fields = [str(v) for k, v in record.items() if isinstance(v, str) and (k == title or len(str(v).split()) >= 6)]
            if not any(re.search(phrase, f.lower()) for f in fields):
                return None
            by_text += 1
        return by_text

    def g3_text_rivals(self, ids: list[str]) -> list[tuple[str, str]]:
        if self.brief.get('pick') != 'cheapest':
            return []
        cat_key = self.category_key()
        skip = self.g3_cond_items()
        cart = set(ids)
        pairs = []
        for line in ids:
            number = self.g3_line_item(line)
            price = self.price_of(line)
            if not number or number in skip or price is None or not cat_key:
                continue
            label = str((self.rows.get(line) or self.full.get(line) or {}).get(cat_key) or '').strip().lower()
            best = None
            for ident in self.full:
                p = self.price_of(ident)
                if ident in cart or p is None or p >= price - 1e-09 or not self.buyable(ident) or self.sold_out(ident):
                    continue
                if str((self.rows.get(ident) or self.full.get(ident) or {}).get(cat_key) or '').strip().lower() != label:
                    continue
                got = self.g3_text_fit(ident, number)
                if got and (best is None or (p, ident) < best[0]):
                    best = ((p, ident), ident)
            if best:
                pairs.append((line, best[1]))
        return pairs

    def g3_text_note(self, ids: list[str]) -> str:
        notes = []
        for line in ids:
            number = self.g3_line_item(line)
            if number and line in self.full and self.g3_text_fit(line, number):
                notes.append(f'{line}: no attribute names a requirement its title or description states word for word, so it is met')
        rivals = self.g3_text_rivals(ids)
        for line, ident in rivals:
            notes.append(f'{ident} ({self.price_of(ident):g}) is cheaper than {line} ({self.price_of(line):g}) and meets every requirement of that item, some by its title or description word for word with no attribute saying otherwise')
        if not notes:
            return ''
        self.trace.append({'kind': 'd6', 'fix': '#301', 'check': notes[:4]})
        return "\n\nREQUIREMENTS MET BY A LISTING'S OWN TITLE OR DESCRIPTION (Cairn matched these word for word; this does not rank other listings):\n" + '\n'.join(notes[:4])

    @_soft(('', False))
    def g3_text_swap(self) -> tuple[str, bool]:
        if not G3_ON or self.brief.get('pick') != 'cheapest' or self.g3_text_swaps >= G3_TEXT_SWAPS or not self.roles.get('cart'):
            return '', False
        cart = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        pairs = [(line, ident) for line, ident in self.g3_text_rivals(cart) if self.g3_text_fit(line, self.g3_line_item(line)) is not None]
        if not pairs:
            return '', False
        line, ident = pairs[0]
        units = self.held_units(line) or 1
        lines = {i: (self.held_units(i) or 1) for i in cart if i != line}
        lines[ident] = units
        if isinstance(self.budget, (int, float)):
            total = sum((self.price_of(i) or 0.0) * n for i, n in lines.items())
            if (self.brief.get('budget_scope') == 'each' and any((self.price_of(i) or 0.0) > self.budget + 1e-09 for i in lines)) or (self.brief.get('budget_scope') != 'each' and total > self.budget + 1e-09):
                return '', False
        adds = self.cart_calls(lines, [])
        drops = self.cart_calls({}, [line])
        if adds is None or drops is None:
            return '', False
        whole = any(isinstance(v, list) for call in adds for v in call.values())
        calls = adds if whole else drops + self.cart_calls({ident: units}, [])
        if len(calls) + self.tail() > self.left():
            return '', False
        self.g3_text_swaps += 1
        name = self.roles['cart']
        done = 0
        for call in calls:
            faults: list[str] = []
            args = _shape(call, self.schemas.get(name), 'args', faults)
            reply = self.act(name, args) if not faults else None
            if reply is None or _failed(reply.get('observation')):
                self.trace.append({'kind': 'd6', 'fix': '#287', 'swap': [line, ident], 'done': done, 'failed': True})
                return f'Cairn tried to put {ident} in place of {line} and a cart call failed: make the cart hold exactly one fitting line per item, then check out.', True
            self.note_cart(name, args)
            self.observe(name, reply.get('observation'))
            done += 1
        self.g3_text_swapped[ident] = self.g3_line_item(ident)
        self.trace.append({'kind': 'd6', 'fix': '#287', 'swap': [line, ident], 'prices': [self.price_of(line), self.price_of(ident)], 'done': done, 'left': self.left()})
        return f'\n[Cairn] Under the cheapest rule Cairn put {ident} ({self.price_of(ident):g}) in place of {line} ({self.price_of(line):g}): it meets every requirement, some by its title or description, which states the value word for word with no attribute saying otherwise. Keep this line; if the store refused the checkout, apply what it said and check out again.', False

    def g3_text_keep(self, name: str, args: dict[str, Any], calls: list[dict[str, Any]], index: int) -> str:
        if not G3_ON or not self.g3_text_swapped or self.g3_text_keeps >= G3_TEXT_KEEPS or self.finished:
            return ''
        before = dict(self.cart_lines)
        touched, at = self.cart_touched, self.cart_at
        try:
            self.note_cart(name, args)
            after = dict(self.cart_lines)
        finally:
            self.cart_lines, self.cart_touched, self.cart_at = before, touched, at
        for ident, number in self.g3_text_swapped.items():
            if ident not in before or self.sold_out(ident) or not self.buyable(ident) or self.g3_text_fit(ident, number) is None:
                continue
            removed = (after.get(ident) or 0) < (before.get(ident) or 0)
            added = [i for i in after if i not in before and self.g3_line_item(i) == number]
            if removed or added:
                self.g3_text_keeps += 1
                self.trace.append({'kind': 'd6', 'fix': '#287', 'keep': ident, 'removed': removed, 'added': added[:2]})
                return f'Not run (no step used): {ident} is the cheapest listing read that fits: no attribute names the requirement its title or description states word for word, and no attribute says otherwise, which counts as met. The store has not said it fails, and a refused checkout places no order. Leave the cart as it is and check out.'
        return ''


    def g3_searched_for(self, ident: str, value: str) -> bool:
        plan = self.value_template()
        low = value.lower()
        if not plan or re.search(G3_COMPARE, low) or re.search(G3_COND, low) or re.search(G3_PF_REL, low):
            return False
        tool, base, field = plan
        words_of = lambda v: [x for x in ({self.g3_word(w) for w in re.findall('[a-z0-9]+', a.lower()) if len(w) >= 3 or re.search('\\d', w)} for a in self.g3_alts(v)) if x]
        alts = words_of(value)
        if not alts:
            return False
        number = self.g3_line_item(ident)
        values = [words_of(x.partition(':')[2].strip()) for n, x in self.needs_now() if n == number and ':' in x]
        for mark, (name, args) in self.read_args.items():
            query = args.get(field)
            if name != tool or not isinstance(query, str) or any(args.get(k) != v for k, v in base.items()):
                continue
            seen = self.read_calls.get(mark)
            page = self.paging(tool, seen)
            if page is not None and not page[0]:
                continue
            if ident not in [i for i, _ in self.records_in(seen)]:
                continue
            have = {self.g3_word(w) for w in re.findall('[a-z0-9]+', query.lower())}
            if any(a <= have for a in alts) and sum(1 for v in values if any(a <= have for a in v)) >= 2:
                return True
        return False


    def g3_seen_labels(self) -> set[frozenset[str]]:
        cat_key = self.category_key()
        if not cat_key:
            return set()
        if self.g3_label_memo[0] != len(self.rows):
            self.g3_label_memo = (len(self.rows), {_spelled(str(r.get(cat_key) or '')) for r in self.rows.values()} - {frozenset()})
        return self.g3_label_memo[1]

    def g3_alien_label(self, label: str) -> bool:
        if not G3_ON or not label or self.refs or len(self.items) > 6:
            return False
        memo = self.g3_alien_memo.get(label)
        if memo and memo[0] == len(self.rows):
            return memo[1]
        alien = self.g3_alien_check(label)
        self.g3_alien_memo[label] = (len(self.rows), alien)
        return alien

    def g3_alien_check(self, label: str) -> bool:
        mine = _spelled(label)
        names = [{_spelled(it.name)} for it in self.items]
        if not mine or any(mine in n for n in names):
            return False
        seen = self.g3_seen_labels()
        if not all(n & seen for n in names):
            return False
        words = re.findall('[a-z0-9]+', label.lower())
        phrase = '\\b' + '\\W+'.join(re.escape(w[:-1] if len(w) > 3 and w.endswith('s') else w) + '(?:e?s)?' for w in words) + '\\b'
        return not re.search(phrase, self.request.lower())

    def g3_shelf_guard(self, name: str, args: dict[str, Any]) -> str:
        if name not in (self.roles.get('open'), self.roles.get('offer')):
            return ''
        cat_key = self.category_key()
        target = self.single_target(name)
        ident = str(args.get(target) or '') if target else ''
        label = str((self.rows.get(ident) or {}).get(cat_key) or '') if cat_key and ident in self.rows else ''
        if not label or ident in self.g3_shelf_told or ident in self.full or not self.g3_alien_label(label):
            return ''
        self.g3_shelf_told.add(ident)
        own = sorted({str(r.get(cat_key)) for r in self.rows.values() if _spelled(str(r.get(cat_key) or '')) in {_spelled(it.name) for it in self.items}})
        self.trace.append({'kind': 'd6', 'fix': 'r21-shelf', 'id': ident, 'label': label, 'own': own[:4]})
        return f"Not run (no step used): {ident} is on the store's {label!r} shelf, and the store has a shelf of its own for each requested item ({', '.join(own[:4])}); a listing from another shelf is not the requested item. Open listings from those shelves instead (send this call again only if the request itself asks for this listing)."

    def g3_query(self, name: str, args: dict[str, Any]) -> str:
        plan = self.value_template()
        field = plan[2] if plan and plan[0] == name else None
        text = args.get(field) if field else None
        return text if isinstance(text, str) else ''

    def g3_query_needs(self, query: str) -> list[tuple[int, str, str]]:
        have_n, have_w = self.g3_tokens(query)
        refs = {x for _, x in self.refs}
        out = []
        for number, need in self.needs_now():
            if need in refs or number > len(self.items):
                continue
            value = need.partition(':')[2].strip()
            main = self.g3_main_value(value) if re.search(G3_COMPARE, value.lower()) else value
            name_w = self.g3_tokens(self.items[number - 1].name)[1]
            for alt in self.g3_alts(main or value):
                want_n, want_w = self.g3_tokens(alt, True)
                if (want_n or want_w - name_w) and want_n <= have_n and want_w <= have_w and not re.search(G3_COMPARE, alt.lower()) and not re.search(G3_COND, alt.lower()):
                    out.append((number, need, alt))
                    break
        return out

    def g3_in_budget(self, ident: str, number: int) -> bool:
        price = self.price_of(ident)
        if price is None:
            return False
        if not isinstance(self.budget, (int, float)):
            return True
        units = 1 if self.brief.get('budget_scope') == 'each' else self.items[number - 1].qty
        return price * units <= self.budget + 1e-09

    def g3_hit_picks(self, name: str, args: dict[str, Any], observation: Any) -> list[str]:
        query = self.g3_query(name, args)
        rows = [i for i, _ in self.records_in(observation)]
        page = self.paging(name, observation)
        if not query or not rows or not page or page[0] > len(rows) or query.lower() in self.g3_hits_done:
            return []
        picks: list[str] = []
        needs = self.g3_query_needs(query)
        for number in sorted({n for n, _, _ in needs}):
            alts = [alt for n, _, alt in needs if n == number]
            if any(self.g3_line_item(i) == number and all(any(self.g3_holds(a, str(v)) for v in (_fact_block(self.full[i]) or {}).values()) for a in alts) for i in self.full):
                continue
            ids = [i for i in rows if i not in self.full and i not in picks and self.buyable(i) and self.g3_line_item(i) == number and self.g3_in_budget(i, number)]
            picks += sorted(ids, key=lambda i: (self.price_of(i) if self.price_of(i) is not None else float('inf'), i))[:G3_HIT_OPENS]
        return picks

    def g3_unstated(self, ident: str) -> list[str]:
        number = self.g3_line_item(ident)
        block = _fact_block(self.full.get(ident) or {}) or {}
        refs = {x for _, x in self.refs}
        out = []
        for owner, need in self.needs_now():
            if owner != number or need in refs or self.g3_bound(need) or re.search('\\d', need.partition(':')[2]):
                continue
            main = self.g3_main_value(need.partition(':')[2]) or ''
            if main and not re.search(G3_COMPARE, main.lower()) and not any(self.g3_holds(a, str(v)) for a in self.g3_alts(main) for v in block.values()):
                out.append(need.strip())
        return out[:4]

    def g3_page_value(self, name: str, args: dict[str, Any], observation: Any) -> tuple[int, str] | None:
        query = self.g3_query(name, args)
        page = self.paging(name, observation)
        title = self.title_key()
        if not query or not page or page[3] is None or page[0] <= page[1] or getattr(self, 'paged_obs', None) or not title:
            return None
        rows = self.records_in(observation)
        for number, need, alt in self.g3_query_needs(query):
            if self.g3_tokens(alt, True)[0] or (number, alt) in self.g3_vpaged:
                continue
            if any(self.g3_line_item(i) == number and self.g3_holds(alt, str(r.get(title) or '')) for i, r in rows):
                continue
            mine = [i for i in self.full if self.g3_line_item(i) == number]
            if len(mine) < G3_VALUE_READ or any(any(self.g3_holds(alt, str(v)) for v in (_fact_block(self.full[i]) or {}).values()) for i in mine):
                continue
            return number, alt
        return None

    @_soft('')
    def g3_value_search(self, name: str, args: dict[str, Any], observation: Any) -> str:
        if not G3_ON or name != self.roles.get('search') or self.finished or self.clock() > HUNT_BY or self.left() <= self.tail() + G3_HIT_ROOM:
            return ''
        query = self.g3_query(name, args)
        picks = self.g3_hit_picks(name, args, observation)
        if picks:
            self.g3_hits_done.add(query.lower())
            needs = self.g3_query_needs(query)
            values = sorted({alt for _, _, alt in needs})
            texts: list[str] = []
            opened: list[str] = []
            done: set[int] = set()
            for ident in picks:
                number = self.g3_line_item(ident)
                if number in done or self.finished:
                    continue
                got = self.fill_facts([ident], self.tail() + G3_HIT_ROOM - G3_HIT_OPENS)
                if not got:
                    break
                texts += got
                opened.append(ident)
                block = _fact_block(self.full.get(ident) or {}) or {}
                if all(any(self.g3_holds(alt, str(v)) for v in block.values()) for n, _, alt in needs if n == number):
                    done.add(number)
            self.trace.append({'kind': 'd6', 'fix': 'r21-hits', 'query': query[:60], 'opened': opened})
            if not texts:
                return ''
            gaps = [f'{i}: ' + '; '.join(miss) for i in opened for miss in [self.g3_unstated(i)] if miss]
            text = '\n[Cairn] This search returned all its matches on one page; Cairn read the unread ones inside the budget, cheapest first. A word in a title or text is not an attribute: a listing fits only if its own record states every requirement.\n' + '\n'.join(texts)
            if gaps:
                text += '\nRequirements these records state no value for: ' + ' | '.join(gaps)
            return text
        got = self.g3_page_value(name, args, observation)
        if not got:
            return ''
        number, alt = got
        self.g3_vpaged.add(got)
        count, shown, param, value = self.paging(name, observation)
        title = self.title_key()
        texts: list[str] = []
        found: list[str] = []
        for _ in range(G3_VALUE_PAGES):
            if value is None or self.finished or self.clock() > HUNT_BY or self.left() <= self.tail() + G3_HIT_ROOM - 2:
                break
            faults: list[str] = []
            call = _shape({**args, param: value}, self.schemas.get(name), 'args', faults)
            if faults:
                break
            reply = self.act(name, call)
            if reply is None:
                break
            seen = reply.get('observation')
            self.observe(name, seen)
            texts.append(f'{param}={_dump(value)}: ' + self.show(seen))
            found = [i for i, r in self.records_in(seen) if self.g3_line_item(i) == number and self.g3_holds(alt, str(r.get(title) or '')) and self.buyable(i) and self.g3_in_budget(i, number)]
            after = self.paging(name, seen)
            value = after[3] if after else None
            if found:
                break
        found.sort(key=lambda i: (self.price_of(i) if self.price_of(i) is not None else float('inf'), i))
        read = self.fill_facts([i for i in found if i not in self.full][:1], self.tail() + G3_HIT_ROOM - 3) if found else []
        self.trace.append({'kind': 'd6', 'fix': 'r21-pages', 'query': query[:60], 'value': alt, 'pages': len(texts), 'found': found[:3]})
        if not texts:
            return ''
        text = f"\n[Cairn] No row on that page shows {alt!r} in its title and no listing read states it, so Cairn read the next pages of this search itself, one step a page:\n" + '\n'.join(texts)
        if read:
            text += f"\nCairn read the cheapest row whose title shows {alt!r}:\n" + '\n'.join(read)
        return text


    def g3_pair_clash(self, part: int, main: int, device: str, line: str, index: dict[str, Any]) -> bool:
        system = self.link_system(part, main, index)
        if system:
            carried, namer = (line, device) if system[0] == part else (device, line)
            if self.link_holds(carried, namer, system[2], index) is False:
                return True
        codes = set((index['marks'].get(device) or {}).get('codes') or [])
        fits = self.fit_set(line, index)
        if not codes or not fits:
            return False
        bars = (index['marks'].get(line) or {}).get('bars') or []
        return not (any(_code_hit(p, c) for p in fits for c in codes) and not any(_code_hit(p, c) for p in bars for c in codes))

    def g3_breaks_fit(self, pick: str, ids: list[str]) -> bool:
        if not G3_ON or not self.bound or pick in ids:
            return False
        index = self.fit_index()
        for part, main in self.bound:
            in_main, in_part = self.item_ids(main), self.item_ids(part)
            if pick in in_main:
                pairs = [(pick, q) for q in ids if q in in_part]
            elif pick in in_part:
                devices = [d for d in ids if d in in_main]
                pairs = [(devices[0], pick)] if len(devices) == 1 else []
            else:
                continue
            if any(self.g3_pair_clash(part, main, d, q, index) for d, q in pairs):
                return True
        return False

    def g3_review_unpaired(self, better: list[str], ids: list[str]) -> tuple[list[str], str]:
        unpaired = [b for b in better if self.g3_breaks_fit(b, ids)]
        if not unpaired:
            return better, ''
        self.trace.append({'kind': 'd6', 'fix': 'unpaired', 'named': unpaired, 'cart': list(ids)})
        return [b for b in better if b not in unpaired], ('. But ' + ', '.join(unpaired) + ' would not work with the cart line it must fit (their part series or fit codes'
                                                          ' differ), so it is no stand-in on its own: keep the current line unless both change together')


    def g3_ref_value(self, need: str) -> str:
        value = str(self.ref_values.get(need) or '').strip()
        low = value.lower()
        if not value or low.startswith('as stated on') or len(value.split()) > G3_OVR_REF_WORDS or re.search(G3_PF_REL, low) or re.search('[()\\[\\];]', value):
            return ''
        prop = need.partition(':')[0].strip().lower()
        if re.search(G3_REF_NEG, need.partition(':')[2].lower()):
            return ''
        words = [w for w in re.findall('[a-z0-9]+', prop) if len(w) >= 2]
        for sentence in re.split('(?<=[.!?])\\s+', ' '.join(str(self.request or '').split()).lower()):
            if words and all(re.search('\\b' + re.escape(w), sentence) for w in words) and re.search(G3_REF_NEG, sentence):
                return ''
        return value

    def g3_ref_said(self, line: str, need: str, value: str) -> str:
        prop = need.partition(':')[0].strip()
        block = _fact_block(self.full.get(line) or {}) or {}
        keys = self.g3_pf_attrs(block, prop)[1] if block and prop else []
        if not keys:
            return ''
        alts = self.g3_alts(value)
        squeeze = lambda t: re.sub('[^a-z0-9]', '', str(t).lower())
        if any(self.g3_holds(a, str(v)) or (squeeze(a) and squeeze(a) in squeeze(v)) for a in alts for v in block.values()):
            return ''
        for a in alts:
            if re.search('\\d', a):
                hit = re.search('(\\d+(?:\\.\\d+)?)\\s*-?\\s*([a-z]+|["\'])', a.lower())
                if not hit or re.fullmatch(G3_NOT_UNIT, hit.group(2)) or not all(self.g3_unit_stated(str(block[k]), hit.group(2)) for k in keys):
                    return ''
            elif any(re.search('\\d', str(block[k])) for k in keys):
                return ''
            elif any(self.g3_tokens(a)[1] & self.g3_tokens(str(block[k]))[1] for k in keys):
                return ''
        if self.shows_need(line, f'{prop}: {value}'):
            return ''
        return f'{keys[0]}: {str(block[keys[0]])[:40]}'

    def g3_ref_offers(self, number: int, need: str, value: str, cart: list[str]) -> list[tuple[str, bool]]:
        prop = need.partition(':')[0].strip()
        alts = self.g3_alts(value)
        refs = {x for _, x in self.refs}
        rest = [x for n, x in self.needs_now() if n == number and x != need and x not in refs]
        qty = self.items[number - 1].qty
        out = []
        for i in self.item_ids(number):
            price = self.price_of(i)
            if i in cart or i not in self.full or price is None or not self.buyable(i):
                continue
            if isinstance(self.budget, (int, float)) and price * qty > self.budget + 1e-09:
                continue
            block = _fact_block(self.full[i]) or {}
            keys = self.g3_pf_attrs(block, prop)[1]
            if not keys or not any(self.g3_holds(a, str(block[k])) for a in alts for k in keys):
                continue
            meets = all(self.shows_need(i, x) for x in rest)
            out.append((0 if meets else 1, price, i, meets))
        out.sort()
        return [(i, meets) for _, _, i, meets in out[:G3_REF_SHOWN]]

    @_soft('')
    def g3_ref_rehold(self) -> str:
        if not G3_ON or not self.refs or self.g3_ref_holds >= G3_REF_HOLDS or self.left() <= self.tail() + G3_REF_ROOM:
            return ''
        live = {x for _, x in self.needs_now()}
        cart = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        for number, need in self.refs:
            value = self.g3_ref_value(need) if need in live else ''
            for line in [i for i in cart if value and i in self.item_ids(number)]:
                said = self.g3_ref_said(line, need, value)
                if not said:
                    continue
                self.g3_ref_holds += 1
                prop = need.partition(':')[0].strip()
                offers = self.g3_ref_offers(number, need, value, cart)
                self.trace.append({'kind': 'd6', 'fix': 'ref_rehold', 'line': line, 'need': need[:60], 'value': value, 'said': said, 'offers': [i for i, _ in offers], 'n': self.g3_ref_holds})
                text = f"[Cairn] {line} does not meet '{prop}': the value resolved from the page that requirement points at (any pairing rule on that page already applied, so do not pair it again) is {value}, while {line}'s own attribute says {said}."
                if offers:
                    text += f' Read listings that state {prop} {value}: ' + ', '.join(f'{i} ({self.price_of(i):g}' + ('' if meets else ', check its other requirements') + ')' for i, meets in offers) + f'. Put one in place of {line}, then check out.'
                else:
                    text += f" No read listing states {prop} {value} yet: search the item's words with '{value}', open what fits and put it in place of {line}, then check out."
                return text
        return ''


    @_soft(None)
    def g3_name_musts(self) -> None:
        if not G3_ON:
            return
        toks = lambda t: {w[:-1] if len(w) > 3 and w.endswith('s') else w for w in re.findall('[a-z0-9]+', str(t).lower())}
        for n, item in enumerate(self.items, 1):
            if n in self.g3_named_done or not item.shelf.strip():
                continue
            name = toks(item.name)
            if not name or name & toks(item.shelf) or any(name <= toks(m) for m in item.musts):
                self.g3_named_done.add(n)
                continue
            count: dict[str, int] = {}
            for ident in self.full:
                if self.g3_line_item(ident) != n:
                    continue
                for key, value in (_fact_block(self.full.get(ident) or {}) or {}).items():
                    if any(toks(x) == name for x in self.g3_pf_items(str(value), brackets=False)):
                        count[_words(key)] = count.get(_words(key), 0) + 1
            best = sorted(count.items(), key=lambda kv: (-kv[1], kv[0]))[:1]
            if best and best[0][1] >= G3_NAMED_READS:
                need = f'{best[0][0]}: {item.name.strip()}'
                item.musts.append(need)
                self.g3_named_done.add(n)
                self.version += 1
                self.trace.append({'kind': 'd6', 'fix': 'r23-name-must', 'item': n, 'need': need, 'reads': best[0][1]})


    @_soft(lambda: '')
    def g3_unkeyed_note(self) -> str:
        if not G3_ON or not G3_UNKEYED_LIMIT or self.buys:
            return ''
        cart = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        units = {i: self.held_units(i) or 0 for i in cart}
        refs = {x for _, x in self.refs}
        notes, marks = [], []
        for line in cart:
            number = self.g3_line_item(line)
            block = _fact_block(self.full.get(line) or {}) or {}
            for n, need in self.needs_now() if number and block else []:
                bound = self.g3_bound(need) if n == number and need not in refs else None
                if bound and bound['dir'] and self.g3_unkeyed(line, number, need, block):
                    notes.append(self.g3_unkeyed_text(line, number, need, cart, units))
                    marks.append(f'{line}|{need}')
                    break
            if len(notes) >= G3_FIGURE_LINES:
                break
        if not notes:
            return ''
        mark = _dump(marks)
        if mark not in self.g3_car_seen:
            self.g3_car_seen.add(mark)
            self.trace.append({'kind': 'd6', 'fix': 'r23-unkeyed-note', 'lines': marks[:3]})
        return '\n[cart check] ' + ' | '.join(notes)

    def g3_unit_paired(self, text: str, unit: str) -> bool:
        for hit in re.finditer('(?<![a-z0-9.])(\\d+(?:\\.\\d+)?)\\s*-?\\s*([a-z]+|["\'])', str(text or '').lower()):
            token = hit.group(2)
            if not (token.rstrip('s') == unit.rstrip('s') or (len(token) >= 2 and self.g3_unit_like(token, unit))):
                continue
            before = str(text)[:hit.start()].rstrip()
            if before.endswith('+') or str(text)[hit.end():].lstrip().startswith('+'):
                continue
            return True
        return False


    def g3_need_tokens(self, need: str) -> list[set[str]]:
        value = need.partition(':')[2].strip()
        low = value.lower()
        if not value or re.search(G3_COND, low) or re.search(G3_PF_REL, low):
            return []
        bound = self.g3_bound(need)
        if bound:
            figure = ('%g' % bound['number'])
            return [set(self.g3_pf_tokens(f"{figure} {bound['unit']}"))]
        if re.search(G3_COMPARE, low):
            return []
        return [set(t) for t in (self.g3_pf_tokens(a) for a in self.g3_alts(value)) if t]

    def g3_query_hits(self, ident: str, number: int) -> tuple[int, int]:
        tool = self.roles.get('search')
        plan = self.value_template()
        field = plan[2] if plan else None
        wants = [w for w in (self.g3_need_tokens(x) for n, x in self.needs_now() if n == number and x not in {y for _, y in self.refs}) if w]
        best, times = 0, 0
        for mark, (name, args) in list(self.read_args.items()):
            query = args.get(field) if field else None
            if name != tool or not isinstance(query, str):
                continue
            seen = self.read_calls.get(mark)
            ids = [i for i, _ in self.records_in(seen)]
            page = self.paging(tool, seen)
            total = page[0] if page and isinstance(page[0], int) and page[0] > 0 else len(ids)
            if ident not in ids or total > G3_DECLINE_COUNT:
                continue
            have = set(self.g3_pf_tokens(query))
            hits = sum(1 for alts in wants if any(a <= have for a in alts))
            best, times = max(best, hits), times + (hits >= 2)
        return best, times

    @_soft(lambda: '')
    def g3_decline_reads(self) -> str:
        if not G3_ON or self.g3_decline_read or self.left() <= self.tail() + G3_DECLINE_KEEP or self.clock() > WIND_DOWN:
            return ''
        self.g3_decline_read = True
        refs = {y for _, y in self.refs}
        offers = []
        for number in range(1, len(self.items) + 1):
            mine = [x for n, x in self.needs_now() if n == number and x not in refs]
            if not mine:
                continue
            fits = lambda i: i in self.full and self.buyable(i) and self.price_of(i) is not None and all(self.shows_need(i, x) for x in mine)
            if any(fits(i) for i in self.item_ids(number)):
                continue
            ranked = sorted(((self.g3_query_hits(i, number), i) for i in self.item_ids(number) if i not in self.full and self.buyable(i) and self.price_of(i) is not None), key=lambda t: (-t[0][0], -t[0][1], self.price_of(t[1]) or 0.0, t[1]))
            pick = [i for (hits, _), i in ranked if hits >= 2][:G3_DECLINE_READS]
            if not pick or self.left() <= self.tail() + G3_DECLINE_KEEP:
                continue
            for ident in pick:
                if self.left() <= self.tail() + G3_DECLINE_KEEP:
                    break
                self.fill_facts([ident], self.tail() + G3_DECLINE_KEEP)
                if fits(ident):
                    break
            good = [i for i in pick if fits(i)]
            self.trace.append({'kind': 'd6', 'fix': 'r23-decline-reads', 'item': number, 'picks': pick, 'fit': good, 'left': self.left()})
            if good:
                offers.append(f"item {number} ({self.items[number - 1].name}): " + ', '.join(f'{i} ({self.price_of(i):g})' for i in good))
                self.leads = self.leads + [i for i in good if i not in self.leads]
        if not offers:
            return ''
        return ("[Cairn] Before ending: listings read just now (rows a search with several of the item's required values returned) "
                "whose own attributes meet every requirement: " + '; '.join(offers) + '. Judge them by their attributes, not by the '
                'title; put such a listing in the cart at the requested quantity (with lines that fit it where the request ties '
                'items) and check out; end without a purchase only if each of them clearly fails a requirement.')


    def g3_full_fits(self, number: int, skip: Any=()) -> list[str]:
        mine = [x for n, x in self.needs_now() if n == number]
        refs = {y for _, y in self.refs}
        if not mine or any(x in refs for x in mine):
            return []
        ids = [i for i in self.item_ids(number) if i in self.full and i not in skip and self.buyable(i) and self.g3_in_budget(i, number) and all(self.g3_shows(i, x) for x in mine)]
        return sorted(ids, key=lambda i: (self.price_of(i) or 0.0, i))

    @_soft(lambda: '')
    def g3_decline_fits(self) -> str:
        if not G3_ON or self.g3_fits_offered or self.bound or self.clock() > WIND_DOWN or self.left() < len(self.items) + self.tail() + 1:
            return ''
        offers, leads, total = [], [], 0.0
        for number, item in enumerate(self.items, 1):
            fits = self.g3_full_fits(number)[:G3_FIT_OFFERS]
            if not fits:
                return ''
            total += (self.price_of(fits[0]) or 0.0) * (1 if self.brief.get('budget_scope') == 'each' else item.qty)
            shown = lambda i: '; '.join(dict.fromkeys(self.g3_shows(i, x) for n, x in self.needs_now() if n == number))
            offers.append(f'item {number} ({item.name}): ' + ', '.join(f'{i} at {self.price_of(i):g} (its record shows {shown(i)})' for i in fits))
            leads += [i for i in fits if i not in leads]
        if isinstance(self.budget, (int, float)) and self.brief.get('budget_scope') != 'each' and total > self.budget + 1e-09:
            return ''
        self.g3_fits_offered = True
        self.leads = leads + [i for i in self.leads if i not in leads]
        self.trace.append({'kind': 'd6', 'fix': 'G3-flip-decline', 'offers': [o[:160] for o in offers], 'left': self.left()})
        return ('[Cairn] Before ending: listings already read whose own records show every requirement in force, in stock '
                'and within the budget: ' + '; '.join(offers) + '. Judge them by their records, not by their titles. Put '
                'such a listing in the cart at the requested quantity (with the pick rule) and check out; end without a '
                'purchase only if its record clearly breaks a requirement.')

    def g3_never_said(self, ident: str, need: str) -> bool:
        prop, _, value = need.partition(':')
        low = ' '.join(value.strip().lower().split())
        record = self.full.get(ident) or {}
        if not low or not _fact_block(record) or re.search('\\d', low) or re.search(G3_COMPARE, low) or re.search(G3_COND, low) or re.search(G3_PF_REL, low) or any(need == n for _, n in self.refs):
            return False
        want = {t for t in self.g3_pf_tokens(low) if t.isalpha() and len(t) >= 3 and not re.match(G3_STOP, t)}
        return bool(want) and not want & set(self.g3_pf_tokens(_dump(record)))

    @_soft(('', False))
    def g3_gap_swap(self) -> tuple[str, bool]:
        pick = self.brief.get('pick')
        if not G3_ON or self.g3_gap_swaps >= G3_GAP_SWAPS or pick in ('cheapest', 'most', 'least') or self.bound or not self.roles.get('cart'):
            return '', False
        if self.rushed() or self.no_credit or self.model_room() < G3_GAP_MODEL or HEAVY not in self.judges(SPEND_HARD):
            return '', False
        cart = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        for line in cart:
            number = self.g3_line_item(line)
            if not number:
                continue
            gaps = [x for n, x in self.needs_now() if n == number and not self.g3_shows(line, x) and self.g3_never_said(line, x)]
            alts = self.g3_full_fits(number, cart) if gaps else []
            if not alts:
                continue
            alt, units = alts[0], self.held_units(line) or 1
            lines = {i: (self.held_units(i) or 1) for i in cart if i != line}
            lines[alt] = units
            if isinstance(self.budget, (int, float)):
                total = sum((self.price_of(i) or 0.0) * n for i, n in lines.items())
                if (self.brief.get('budget_scope') == 'each' and any((self.price_of(i) or 0.0) > self.budget + 1e-09 for i in lines)) or (self.brief.get('budget_scope') != 'each' and total > self.budget + 1e-09):
                    continue
            adds, drops = self.cart_calls(lines, []), self.cart_calls({}, [line])
            if adds is None or drops is None:
                continue
            whole = any(isinstance(v, list) for call in adds for v in call.values())
            calls = adds if whole else drops + (self.cart_calls({alt: units}, []) or [])
            if len(calls) < (1 if whole else 2) or len(calls) + self.tail() > self.left():
                continue
            self.g3_gap_swaps += 1
            planned = list(lines)
            self.check_cart(planned, SPEND_HARD)
            approved = bool(self.verdicts.get(self.check_key(planned)))
            self.trace.append({'kind': 'd6', 'fix': 'G3-flip-gap', 'line': line, 'gaps': [g[:50] for g in gaps], 'alt': alt, 'ok': approved, 'left': self.left()})
            if not approved:
                return '', False
            name, done = self.roles['cart'], 0
            for call in calls:
                faults: list[str] = []
                args = _shape(call, self.schemas.get(name), 'args', faults)
                reply = self.act(name, args) if not faults else None
                if reply is None or _failed(reply.get('observation')):
                    self.trace.append({'kind': 'd6', 'fix': 'G3-flip-gap', 'swap': [line, alt], 'done': done, 'failed': True})
                    return f'Cairn tried to put {alt} in place of {line} and a cart call failed: make the cart hold exactly one fitting line per item, then check out.', True
                self.note_cart(name, args)
                self.observe(name, reply.get('observation'))
                done += 1
            self.trace.append({'kind': 'd6', 'fix': 'G3-flip-gap', 'swap': [line, alt], 'done': done, 'left': self.left()})
            said = '; '.join(dict.fromkeys(self.g3_shows(alt, x) for n, x in self.needs_now() if n == number))
            prop, _, value = gaps[0].partition(':')
            return (f"\n[Cairn] Cairn put {alt} in place of {line}: no attribute, title or description of {line} names the required {prop.strip()} '{value.strip()}', "
                    f'while {alt} shows every requirement ({said}) and a review of the new cart approved it. Keep this line; if '
                    'the store refused the checkout, apply what it said and check out again.'), False
        return '', False

    @_soft(lambda: None)
    def g3_others(self, skip: list[str], limit: int) -> str | None:
        pick = self.brief.get('pick')
        if pick not in ('most', 'least'):
            return None
        if self.left() < self.tail() + G3_ROWS_ROOM:
            return None
        order = [i for i in reversed(self.seen_order) if i not in skip and not self.sold_out(i)]
        lines = [_dump(_clip(self.full.get(i), 160))[:900] for i in order if i in self.full][:limit]
        numbers = sorted({self.g3_line_item(i) for i in skip} - {0}) or list(range(1, len(self.items) + 1))
        shelves = {n: set(self.item_ids(n)) for n in numbers}
        plain = {self.category_key(), self.stock_key, self.price_key}
        rows = []
        for ident in order:
            number = next((n for n in numbers if ident in shelves[n]), 0)
            row = {k: v for k, v in (self.rows.get(ident) or {}).items() if k not in plain and v not in (None, '')}
            if ident in self.full or not number or not row or not self.buyable(ident) or not self.g3_in_budget(ident, number):
                continue
            rows.append(_dump(_clip(row, G3_ROW_CHARS))[:3 * G3_ROW_CHARS + 60])
            if len(rows) >= G3_ROWS_SHOWN:
                break
        if not rows:
            return None
        measure = str(self.brief.get('pick_measure') or 'measure').strip()
        self.trace.append({'kind': 'd6', 'fix': 'G3-flip-rows', 'rows': len(rows), 'read': len(lines), 'left': self.left()})
        return ('\n'.join(lines) + '\n\nROWS NOT OPENED YET (search rows of the requested items, in stock and within the '
                'budget; the search row only, newest first):\n' + '\n'.join(rows) + f'\nA row not opened yet shows only its search row, '
                f'so it never clearly fits. The pick rule is the {pick} {measure}: when such a row states that measure '
                f"clearly {'larger' if pick == 'most' else 'smaller'} than the cart line's own value and nothing in the row "
                'breaks a requirement, set ok to false, name the row and its figure in problems and put it first in better '
                '(it is opened and judged before any swap); a row that does not state the measure decides nothing.')


G4_ON = True
G4_EARLY_TRAILS = 6
G4_PAIR = r"\bgoes\s+(?:together\s+|well\s+)?with\b|\bgo(?:ing)?\s+(?:together|well)\s+with\b|\b(?:that|which)(?:['’]ll|\s+will|\s+would|\s+can|\s+must|\s+should)?\s+go\s+with\b|\b(?:to|must|should)\s+go\s+with\b|\bpair(?:s|ed|ing)?\s+(?:up\s+)?with\b|\b(?:partner|counterpart)(?:\s+value)?\s+(?:of|to)\b|\bwork(?:s|ing)?\s+well\s+with\b|\bmatch(?:es)?\s+up\s+with\b|\b(?:a\s+)?good\s+fit\s+(?:with|for)\b"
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

    def _g4_init(self) -> None:
        self.g4_shown: dict[str, str] = {}
        self.g4_partner: dict[str, bool] = {}
        self.g4_settled: set[str] = set()
        self.g4_conds: dict[str, bool] = {}
        self.g4_ids: dict[str, list[str]] = {}
        self.g4_checked: set[str] = set()
        self.g4_ruled: dict[str, tuple[str, str]] = {}
        self.g4_meta: dict[tuple[str, str], dict[str, Any]] = {}
        self.g4_live: dict[str, Any] | None = None
        self.g4_told: dict[str, str] = {}
        self.g4_tried: set[str] = set()
        self.g4_searches = 0
        self.g4_plains: set[str] = set()
        self.g4_opens_now = 0
        self.g4_found: list[str] = []
        self.g4_handed: dict[str, int] = {}
        self.g4_adopted = False
        self.g4_need_meta: dict[str, dict[str, Any]] = {}
        self.g4_gap_now: dict[str, Any] | None = None
        self.g4_declined = False
        self.g4_walk_reach = False
        self.g4_pair_text: dict[str, str] = {}
        self.g4_late: set[str] = set()
        self.g4_nested_done = False
        self.g4_said_cache: dict[str, str] = {}
        self.g4_early = False
        self.g4_early_stop = 0
        self.g4_g1_mark = 0
        self.g4_round_mark = -1
        self.g4_checkout = False
        self.g4_checkout_keep = G4_CHECKOUT_ROOM
        self.g4_extra_round = False
        self.g4_rules: list[dict[str, Any]] | None = None
        self.g4_swept: dict[int, list[tuple[str, float]]] = {}
        self.g4_round_t = 0.0
        self.g4_round_s = 0.0
        self.g4_call_key: Any = None
        self.g4_last_key: Any = None
        self.g4_call_first = False
        self.g4_link_props: set[str] = set()
        self.g4_gap_served: dict[str, int] = {}
        self.g4_narrowed: set[str] = set()
        self.g4_paired_said: set[str] = set()
        self.g4_view_done = False
        self.g4_spec_only: dict[str, bool] = {}
        self.g4_kept_chain: dict[str, dict[str, Any]] = {}
        self.g4_vals_before: dict[str, str] = {}
        self.g4_rank_tries: dict[str, int] = {}
        self.g4_rule_told: dict[int, str] = {}
        self.g4_links: dict[tuple[str, tuple[str, ...]], dict[str, Any]] = {}
        self.g4_dead: dict[str, tuple[str, str, str]] = {}
        self.g4_far: set[tuple[str, str]] = set()
        self.g4_late_walk_on = False
        self.g4_short_told: set[str] = set()

    @staticmethod
    def g4_sing(word: str) -> str:
        w = re.sub("['’]s$", '', word)
        if len(w) > 4 and w.endswith('ies'):
            return w[:-3] + 'y'
        if len(w) > 4 and re.search('(?:ch|sh|ss|x|z)es$', w):
            return w[:-2]
        if len(w) > 3 and w.endswith('s') and not w.endswith(('ss', 'us', 'is')):
            return w[:-1]
        return w

    def g4_toks(self, text: Any) -> list[str]:
        low = re.sub("['’]s\\b", '', str(text).lower())
        return [self.g4_sing(self.g4_figure(t)) for t in re.findall('\\d+(?:\\.\\d+)+[a-z]*|[a-z0-9]+', low)]

    @staticmethod
    def g4_figure(tok: str) -> str:
        hit = re.fullmatch('(\\d+)\\.(\\d+)([a-z]*)', tok)
        if not hit:
            return tok
        frac = hit.group(2).rstrip('0')
        return hit.group(1) + ('.' + frac if frac else '') + hit.group(3)

    def g4_wordset(self, text: Any) -> set[str]:
        low = str(text).lower()
        out = set(self.g4_toks(low)) | set(self.g4_toks(_glued(low))) | set(self.g4_toks(re.sub('(\\d)([a-z])', '\\1 \\2', low)))
        return out | {G4_NUMBERS[w] for w in out if w in G4_NUMBERS}

    @staticmethod
    def g4_bound(phrase: str) -> str:
        return '(?<![a-z0-9])' + re.escape(phrase) + '(?![a-z0-9])'

    def g4_leaves(self, node: Any, depth: int = 0, keys: bool = True) -> list[str]:
        if depth > 6:
            return []
        if isinstance(node, dict):
            out = [str(k) for k in node] if keys else []
            for value in node.values():
                out += self.g4_leaves(value, depth + 1, keys)
            return out
        if isinstance(node, list):
            return [s for value in node for s in self.g4_leaves(value, depth + 1, keys)]
        return [] if node is None or isinstance(node, bool) else [str(node)]

    def g4_names(self, ident: str, skip: Any = None) -> list[str]:
        row = self.rows.get(ident) or {}
        skip = skip if skip is not None else self.not_maker_keys()
        return [str(v).strip() for k, v in row.items() if isinstance(v, str) and 4 <= len(v.strip()) <= 40 and k not in skip and v.strip().lower() not in NO_NAME and re.search('[a-z]', v.lower())]

    def g4_named_in(self, text: str, ident: str) -> list[str]:
        low = text.lower()
        return [n for n in self.g4_names(ident) if re.search(self.g4_bound(n.lower()), low)]

    def g4_of_shop(self, ident: str, shop: str, title: Any = None) -> bool:
        row = self.rows.get(ident) or {}
        name = re.sub("['’]s$", '', shop.strip().lower())
        if len(name) < 3:
            return False
        skip = {self.id_key, title if title is not None else self.title_key()}
        fields = [v for k, v in row.items() if k not in skip and isinstance(v, str) and len(v) <= 40]
        fields += [v for v in (_fact_block(row) or {}).values() if isinstance(v, str) and len(v) <= 40]
        return any((re.search(self.g4_bound(name), v.lower()) for v in fields))

    def g4_gap_ok(self, gap: str) -> bool:
        return not re.search(G4_REL_STOP, gap) and len(re.findall(G4_COPULA, gap)) <= 1

    def g4_says_pair(self, value: str) -> bool:
        low = ' '.join(value.lower().split())
        found = re.search(G4_PAIR, low[:G4_AFTER_CHARS])
        return bool(found) and self.g4_gap_ok(low[:found.start()])

    def g4_clause_pairs(self, prop: str) -> bool:
        low = ' '.join(self.request.split()).lower()
        if not prop:
            return False
        for found in re.finditer(self.g4_prop_regex(prop), low):
            start, end = found.span()
            left = max([m.end() for m in re.finditer('[.!?;](?=\\s)', low[:start])], default=0)
            nxt = re.search('[.!?;](?=\\s|$)', low[end:])
            right = end + nxt.start() if nxt else len(low)
            head = max(left, start - G4_BEFORE_CHARS)
            if re.search(G4_NEGATED, low[head:start]):
                continue
            after = low[end:min(right, end + G4_AFTER_CHARS)]
            pair = re.search(G4_PAIR, after)
            if pair and self.g4_gap_ok(after[:pair.start()]):
                return True
            pairs = list(re.finditer(G4_PAIR, low[head:start]))
            if pairs and self.g4_gap_ok(low[head + pairs[-1].end():start]) and not re.search(G4_REL_STOP, low[left:head + pairs[-1].start()]):
                return True
        return False

    @_soft(False)
    def g4_is_partner(self, need: str) -> bool:
        if need not in self.g4_partner:
            prop, _, value = need.partition(':')
            self.g4_partner[need] = self.g4_says_pair(value) or self.g4_clause_pairs(' '.join(prop.lower().split()))
        return self.g4_partner[need]

    def g4_text(self, need: str) -> str:
        if not G4_ON:
            return need
        shown = need
        if need in [m for _, m in self.refs]:
            if need not in self.g4_shown:
                self.g4_shown[need] = self.g4_rewrite(need) or need
            shown = self.g4_shown[need]
        said = self.g4_line_said(need)
        shown = f'{shown} (as the request words it: "{said}")' if said else shown
        bound = self.g4_bound_said(need) if need in [r for _, r in self.refs] and not re.search(G4_EXCLUDE_LEAD, shown.partition(':')[2].lower()) else ''
        return f'{shown} (the request adds "{bound}" to the value the pages give)' if bound else shown

    @_soft('')
    def g4_bound_said(self, need: str) -> str:
        if need + '\0bound' in self.g4_said_cache:
            return self.g4_said_cache[need + '\0bound']
        found = self.g4_bound_tail(need.partition(':')[0].strip())
        found = found if found and not re.search(G4_BOUND_TAIL, need.lower()) else ''
        self.g4_said_cache[need + '\0bound'] = found
        return found

    def g4_bound_tail(self, prop: str) -> str:
        low = ' '.join(self.request.split()).lower()
        for hit in re.finditer(self.g4_prop_regex(prop), low) if prop else []:
            end = re.search('[.!?;](?=\\s|$)', low[hit.end():])
            clause = low[hit.end():hit.end() + (end.start() if end else len(low))]
            ptr = re.search('\\b(?:pages?|listings?|whatever|wherever)\\b', clause)
            tail = re.search(G4_BOUND_TAIL + '\\W*$', clause[ptr.end():]) if ptr else None
            if tail:
                return re.sub('\\W+$', '', tail.group(0))
        return ''

    @staticmethod
    def g4_rx(text: str) -> str:
        words = [w[:-2] if re.search('(?:ch|sh|ss|x|z)es$', w) else w[:-1] if len(w) > 3 and w.endswith('s') and not w.endswith('ss') else w for w in re.findall('[a-z0-9]+', str(text or '').lower())]
        return '(?<![a-z0-9])' + '[^a-z0-9]+'.join((re.escape(w) + '(?:e?s)?' for w in words)) + '(?![a-z0-9])' if words else ''

    @staticmethod
    def g4_line_words(text: str) -> set[str]:
        low = re.sub("(?<=[a-z])'s\\b", '', str(text or '').lower())
        low = re.sub("(?<=s)'", '', low)
        return _roots(' '.join(re.findall('[a-z0-9]+', low)))

    def g4_line_said(self, need: str, number: int = 0) -> str:
        if not G4_ON:
            return ''
        if need not in self.g4_said_cache:
            self.g4_said_cache[need] = self.g4_line_clause(need, number) or ''
        return self.g4_said_cache[need]

    @_soft('')
    def g4_line_clause(self, need: str, number: int = 0) -> str:
        text = need.split(' (that listing: ')[0]
        prop, mark, value = text.partition(':')
        if not mark or re.search(G4_COND, text, re.I) or re.search(G4_LINE_IF_SAID, text, re.I):
            return ''
        owner = number or next((n for n, item in enumerate(self.items, 1) if need in item.musts), 0)
        if not 1 <= owner <= len(self.items) or need not in self.items[owner - 1].musts:
            return ''
        prx, vrx = self.g4_rx(prop), self.g4_rx(value)
        if not prx or not vrx:
            return ''
        hits = [c.strip() for sentence in re.split('(?<=[.!?])\\s+|\\n+', self.request) for c in re.split('[;:]', sentence) if re.search(prx, c.lower()) and re.search(vrx, c.lower())]
        if not hits or not all((re.search(G4_LINE_SUBJECT, c, re.I) and not re.search(G4_OUTSIDE, c, re.I) for c in hits)):
            return ''
        for clause in hits:
            have = self.g4_line_words(clause)
            for other, item in enumerate(self.items, 1):
                if other != owner and any((self.g4_line_words(label) and self.g4_line_words(label) <= have for label in (item.name, item.shelf or ''))):
                    return clause
        return ''

    def g4_conditional(self, need: str) -> bool:
        return bool(self.g4_line_said(need)) or bool(self.g4_cond(need))

    def g4_kept_exclusion(self, need: str, prop: str) -> bool:
        tail = self.g4_bound_tail(prop)
        if tail:
            self.trace.append({'kind': 'd6', 'fix': '#138', 'act': 'exclusion_kept', 'need': need[:100], 'bound': tail})
        return bool(tail)

    def g4_unbacked_exclusion(self, prop: str, value: str) -> bool:
        if not re.search(G4_EXCLUDE_LEAD, value.lower()):
            return False
        low = ' '.join(self.request.split()).lower()
        pointed = []
        for found in re.finditer(self.g4_prop_regex(prop), low):
            left = max([mm.end() for mm in re.finditer('[.!?;](?=\\s)', low[:found.start()])], default=0)
            nxt = re.search('[.!?;](?=\\s|$)', low[found.end():])
            clause = low[left:found.end() + (nxt.start() if nxt else len(low))]
            if re.search('\\b(?:pages?|listings?|whatever|wherever)\\b', clause[found.end() - left:]):
                pointed.append(clause)
        return bool(pointed) and not any((re.search('\\b(?:not|never|no|unlike|other\\s+than|different|differ\\w*|except|anything\\s+but|but|avoid\\w*|instead|apart|aside|besides|rather\\s+than|else|opposite|contrary)\\b|n\'t\\b', c) for c in pointed))

    def g4_lost_exclusion(self, prop: str, value: str) -> bool:
        if re.search(G4_EXCLUDE_LEAD, value.lower()) or re.search(G4_LOST_EXCLUSION, value.lower()[:G4_BEFORE_CHARS]):
            return False
        low = ' '.join(self.request.split()).lower()
        for found in re.finditer(self.g4_prop_regex(prop), low):
            nxt = re.search('[.!?;](?=\\s|$)', low[found.end():])
            clause = low[found.end():found.end() + (nxt.start() if nxt else len(low))]
            ptr = re.search('\\b(?:pages?|listings?|whatever|wherever|whichever)\\b', clause)
            if ptr and re.search(G4_LOST_EXCLUSION, clause[:ptr.start()]) and not re.search(G4_PAIR, clause[:ptr.start()]):
                return True
        return False

    @_soft('')
    def g4_rewrite(self, need: str) -> str:
        prop, colon, value = need.partition(':')
        if colon and prop.strip() and value.strip() and not self.g4_cond(need) and not self.g4_says_pair(value) and self.g4_lost_exclusion(prop, value):
            rest = re.sub(G4_EQUAL_LEAD, '', value.strip(), count=1, flags=re.I).strip()
            if rest:
                self.trace.append({'kind': 'd6', 'fix': '#231', 'act': 'exclusion_text', 'need': need[:100]})
                return f'{prop.strip()}: anything other than ' + rest
        if colon and prop.strip() and value.strip() and not self.g4_cond(need) and self.g4_unbacked_exclusion(prop, value) and not self.g4_kept_exclusion(need, prop):
            rest = re.sub(G4_EXCLUDE_LEAD, '', value.strip(), count=1, flags=re.I).strip()
            if rest and self.g4_is_partner(need):
                self.trace.append({'kind': 'd6', 'fix': '#138', 'act': 'partner_text', 'need': need[:100], 'from': 'exclusion'})
                return f'{prop.strip()}: what goes with ' + rest
            if rest:
                self.trace.append({'kind': 'd6', 'fix': '#138', 'act': 'equal_text', 'need': need[:100]})
                return f'{prop.strip()}: the same as ' + rest
        if not colon or not prop.strip() or not value.strip() or self.g4_cond(need) or self.g4_says_pair(value):
            return ''
        if not self.g4_is_partner(need):
            return ''
        rest = re.sub(G4_EQUAL_LEAD, '', value.strip(), count=1, flags=re.I).strip()
        if not rest:
            return ''
        text = f'{prop.strip()}: what goes with ' + (rest if rest != value.strip() else 'the value given by ' + rest)
        self.trace.append({'kind': 'd6', 'fix': '#138', 'act': 'partner_text', 'need': need[:100]})
        return text

    def g4_texts(self, needs: list[str]) -> list[str]:
        return [self.g4_text(n) for n in needs]

    def g4_need(self, chain: dict[str, Any], pending: list[str]) -> str | None:
        if not G4_ON:
            return None
        said = ' '.join(str(chain.get('need') or '').split()).lower().rstrip('. ')
        if not said:
            return None

        def forms(p: str) -> set[str]:
            out = set()
            for text in (p, self.g4_text(p)):
                low = ' '.join(text.split()).lower()
                out |= {low, low.partition(':')[2].strip()}
            return out - {''}
        hits = [p for p in pending if said in forms(p)]
        if not hits and len(said) >= 40:
            hits = [p for p in pending if any((f.startswith(said.rstrip('.')) or said.startswith(f) for f in forms(p) if len(f) >= 40))]
        return hits[0] if len(hits) == 1 else None

    def g4_pair_value(self, need: str, ident: str) -> str:
        record = self.full.get(ident) or self.rows.get(ident) or {}
        prop = ' '.join(need.partition(':')[0].lower().split())
        if not prop or not record:
            return ''
        own = {' '.join(str(v).lower().split()) for k, v in (_fact_block(record) or {}).items() if _same_prop(str(k), prop)}
        named = self.g4_prop_regex(prop)
        found: list[str] = []
        for text in self.g4_leaves(record, keys=False):
            for sentence in re.split('(?<=[.!?;])\\s+', ' '.join(text.split())):
                low = sentence.lower()
                pairs = list(re.finditer(G4_PAIR_PAGE, low))
                if len(pairs) != 1 or not re.search(named, low[:pairs[0].start()]):
                    continue
                if len(re.findall('\\bwith\\b', low[pairs[0].end():])) >= 1:
                    continue
                tail = re.split('[,.;:()!?]', sentence[pairs[0].end():])[0]
                value = re.sub('^\\s*(?:the|a|an)\\s+', '', tail, flags=re.I).strip()
                value = re.sub('\\s+only$', '', value, flags=re.I).strip()
                if not value or len(value) > G4_VALUE_CHARS or not re.search('[a-z0-9]', value.lower()):
                    continue
                if re.search('\\b(?:and|or|it|this|that|these|those|them|which|listing|page|shop|store|sold)\\b', value.lower()) or re.search(named, value.lower()):
                    continue
                if ' '.join(value.lower().split()) in own:
                    continue
                found.append(value)
        found = list(dict.fromkeys(found))
        return found[0] if len(found) == 1 else ''

    @_soft(None)
    def g4_settle(self) -> None:
        if not G4_ON:
            return
        for need, value in list(self.ref_values.items()):
            if need in self.g4_settled:
                continue
            self.g4_settled.add(need)
            ids = self.g4_ids.get(need) or []
            last = ids[-1] if ids else ''
            if not last or not self.page_read(last):
                continue
            prop, _, relation = self.g4_text(need).partition(':')
            if re.search(G4_LOOSE_SKIP, relation.lower()[:G4_AFTER_CHARS]):
                continue
            partner = self.g4_is_partner(need)
            own, how = self.g4_own_value(last, prop)
            single = self.g4_pair_value(need, last)
            pair = single or (self.g4_table_value(last, prop, own) if own else '')
            if pair and not single and partner and own and _words(own) != _words(pair) and self.g4_any_pair(prop):
                pair = f'{pair} or {own} (the store rule on that page pairs {own} with {pair})'
            if pair and _words(pair) != _words(value):
                self.ref_values[need] = pair
                self.version += 1
                if not partner:
                    self.g4_shown[need] = f'{prop.strip()}: what goes with ' + (re.sub(G4_EQUAL_LEAD, '', relation.strip(), count=1, flags=re.I).strip() or relation.strip())
                self.trace.append({'kind': 'd6', 'fix': '#138', 'act': 'partner_value' if partner else 'page_pair', 'id': last, 'value': pair, 'own': own[:40], 'model': value[:60]})
            elif not pair and how == 'note' and own and _words(own) != _words(value) and (self.g4_other_key(last, prop, value) or self.g4_wider(own, value)):
                self.ref_values[need] = own
                self.version += 1
                self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'note_value', 'id': last, 'value': own, 'model': value[:60]})

    def g4_any_pair(self, prop: str) -> bool:
        low = ' '.join(self.request.split()).lower()
        for hit in re.finditer(self.g4_prop_regex(prop), low):
            tail = re.split('[.!?;](?=\\s|$)', low[hit.end():hit.end() + G4_AFTER_CHARS])[0]
            if re.search('\\b(?:anything|whatever)\\s+(?:that\\s+|which\\s+)?goes\\s+(?:together\\s+)?with\\b', tail):
                return True
        return False

    def g4_prop_regex(self, prop: str) -> str:
        words = ' '.join(prop.lower().split()).split(' ')
        words[-1] = self.g4_sing(words[-1])
        return '(?<![a-z0-9])' + '\\s+'.join((re.escape(w).replace('our', 'ou?r').replace('or', 'ou?r') if w.endswith(('our', 'or')) else re.escape(w) for w in words)) + '(?:s|es)?(?![a-z0-9])'

    def g4_own_value(self, ident: str, prop: str) -> tuple[str, str]:
        record = self.full.get(ident) or self.rows.get(ident) or {}
        block = _fact_block(record) or {}
        said = [' '.join(str(v).split()) for k, v in list(block.items()) + list(record.items()) if isinstance(v, (str, int, float)) and not isinstance(v, bool) and _same_prop(str(k), prop) and str(v).strip()]
        if said:
            return (said[0], 'attr')
        note = self.g4_note_value(record, prop)
        if note:
            return (note, 'note')
        named = self.g4_prop_regex(prop)
        lines = [hit.group(1).strip() for text in self.g4_leaves(record, keys=False) for hit in re.finditer('(?:^|\\n|\\s{2,})' + named[len('(?<![a-z0-9])'):] + '\\s*:\\s*([^\\n:]{1,40}?)\\s*(?=\\n|\\s{2,}|$)', text.lower())]
        lines = list(dict.fromkeys((l for l in lines if l)))
        return (lines[0], 'line') if len(lines) == 1 else ('', '')

    def g4_note_value(self, record: dict[str, Any], prop: str) -> str:
        if not prop.strip():
            return ''
        found: list[str] = []
        pattern = '\\b(?:for|with|a|an|its|in|has|have|and|offers?)\\s+([a-z0-9][\\w.\\-]*(?:\\s+[a-z0-9][\\w.\\-]*)?)\\s+' + self.g4_prop_regex(prop)[len('(?<![a-z0-9])'):]
        for text in self.g4_leaves(record, keys=False):
            if len(text) > 600:
                continue
            for sentence in re.split('(?<=[.!?;])\\s+', text.lower()):
                if re.search(G4_ONWARD_SAYS, sentence) or re.search(G4_PAIR_PAGE, sentence):
                    continue
                for hit in re.finditer(pattern, sentence):
                    value = re.sub('^(?:(?:the|a|an|its|uses?|made|comes?|features?|offers?|for|with|in|has|have|and)\\s+)+', '', hit.group(1)).strip()
                    if not value or re.search(G4_NOT_VALUE, value) or any((re.fullmatch(G4_POINTER, w) for w in value.split())):
                        continue
                    if value not in found:
                        found.append(value)
        return found[0] if len(found) == 1 else ''

    def g4_wider(self, stated: str, value: str) -> bool:
        said, model = set(self.g4_toks(stated)), set(self.g4_toks(value))
        return bool(said) and said <= model and len(model) > len(said)

    def g4_other_key(self, ident: str, prop: str, value: str) -> bool:
        record = self.full.get(ident) or self.rows.get(ident) or {}
        said = ' '.join(value.lower().split())
        return any((' '.join(str(v).lower().split()) == said and not _same_prop(str(k), prop) for k, v in (_fact_block(record) or {}).items()))

    def g4_table_value(self, ident: str, prop: str, own: str) -> str:
        record = self.full.get(ident) or self.rows.get(ident) or {}
        named = self.g4_prop_regex(prop)
        same = ' '.join(self.g4_toks(_glued(own)))
        found: list[str] = []
        for text in self.g4_leaves(record, keys=False):
            for sentence in re.split('(?<=[.!?;])\\s+', ' '.join(text.split())):
                low = sentence.lower().rstrip('.!? ')
                hit = re.search(named, low)
                if not hit or len(re.findall('\\bwith\\b', low)) < 2:
                    continue
                body = low.rsplit(':', 1)[1] if ':' in low else (re.split('\\bpairs?\\b', low, maxsplit=1)[1] if re.search('\\bpairs?\\b', low) else low[hit.end():])
                pairs = []
                for part in re.split(',\\s*(?:and\\s+)?|;\\s*|\\s+and\\s+', body):
                    m = re.fullmatch('\\s*(.+?)\\s+(?:goes\\s+(?:together\\s+)?with|go\\s+together\\s+with|pairs?\\s+with|with)\\s+(.+?)\\s*', part)
                    if m:
                        a = re.sub('^.*\\b(?:that|is|are|rule)\\s+', '', m.group(1)).strip()
                        pairs.append((a, m.group(2).strip()))
                if len(pairs) < 2:
                    continue
                key = lambda x: ' '.join(self.g4_toks(_glued(x)))
                hits = [b for a, b in pairs if key(a) == same] or [a for a, b in pairs if key(b) == same]
                for b in dict.fromkeys(hits):
                    if b not in found and len(b) <= G4_VALUE_CHARS:
                        found.append(b)
        return found[0] if len(found) == 1 else ''

    @_soft(False)
    def g4_cond(self, need: str) -> bool:
        if not G4_ON:
            return False
        if need in self.g4_conds:
            return self.g4_conds[need]
        number = next((n for n, m in self.refs if m == need), 0)
        value = need.partition(':')[2]
        hit = False
        said = '' if re.search(G4_COND, value, re.I) else self.g4_line_said(need, number)
        if said:
            self.g4_conds[need] = True
            self.trace.append({'kind': 'd6', 'fix': '#140', 'act': 'line_said', 'need': need[:100], 'said': said[:160]})
            return True
        cleaned = value
        for other, item in enumerate(self.items, 1):
            for label in sorted({item.name, item.shelf or ''} - {''}, key=len, reverse=True):
                if other != number and not re.search('\\b(?:from|by)\\s+[A-Z]', value):
                    cleaned = re.sub(re.escape(label) + "(?:['’]s)?\\s+(?:listing|page)s?\\b", label, cleaned, flags=re.I)
        relation = bool(re.search(G4_OWN_LINE, value, re.I)) and not re.search(G4_COND, value, re.I)
        if value.strip() and (re.search(G4_COND, value, re.I) or relation) and not re.search(G4_OUTSIDE, cleaned, re.I):
            low = value.lower()
            skip = self.not_maker_keys()
            shops = {n.lower() for i in self.rows for n in self.g4_names(i, skip)}
            if not any((re.search(self.g4_bound(n), low) for n in shops)):
                mine = {w for w in self.g4_toks(value) if len(w) >= 3}
                for other, item in enumerate(self.items, 1):
                    if other == number:
                        continue
                    for label in (item.name, item.shelf or ''):
                        words = {w for w in self.g4_toks(label) if len(w) >= 3}
                        if words and words <= mine:
                            hit = True
        self.g4_conds[need] = hit
        if hit:
            self.trace.append({'kind': 'd6', 'fix': '#140', 'act': 'line_relation' if relation else 'line_condition', 'need': need[:100]})
        return hit

    @_soft(False)
    def g4_plain(self, need: str) -> bool:
        if not G4_ON:
            return False
        value = need.partition(':')[2].strip()
        if self.g4_line_said(need):
            return False
        hit = bool(value) and len(value.split()) <= 4 and not re.search(G4_PLAIN_PTR, value.lower()) and not re.search('[A-Z]', value)
        if hit and need not in self.g4_plains:
            self.g4_plains.add(need)
            self.trace.append({'kind': 'd6', 'fix': '#140', 'act': 'plain_value', 'need': need[:100]})
        return hit

    @_soft(None)
    def g4_nested_refs(self) -> None:
        if not G4_ON or self.g4_nested_done:
            return
        self.g4_nested_done = True
        added = []
        for entry in _items(self.brief.get('items')):
            for lookup in (_items(entry.get('lookups')) if isinstance(entry, dict) else []):
                text = str(lookup).strip()
                key = _words(text.split(':')[0])
                owner = next((n for n, item in enumerate(self.items, 1) if text in item.musts), 0)
                if not owner:
                    hit = next(((n, m) for n, item in enumerate(self.items, 1) for m in item.musts if _words(m.split(':')[0]) == key), None)
                    owner, text = hit if hit else (0, text)
                if owner and text and (owner, text) not in self.refs and text not in [r for _, r in self.refs]:
                    self.refs.append((owner, text))
                    added.append(text[:80])
        if added:
            self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'nested_lookups', 'needs': added})

    @_soft(None)
    def g4_request_refs(self) -> None:
        if not self.items:
            return
        sentences = [x.strip() for x in re.split('(?<=[.!?])\\s+', ' '.join(self.request.split())) if x.strip()]
        for at, sentence in enumerate(sentences):
            low = sentence.lower()
            for hit in re.finditer(G4_REQ_SUBJECT, low):
                rest = low[hit.end():]
                prop = hit.group('prop').strip()
                if not re.search(G4_REQ_POINTS, rest) or re.search(G4_REQ_PAGE, prop):
                    continue
                said = set(self.g4_toks(hit.group('item')))
                scored = [(len(said & set(self.g4_toks(item.name))), n) for n, item in enumerate(self.items, 1)]
                best = max(scored)
                owner = best[1] if best[0] else (1 if len(self.items) == 1 else 0)
                if not owner:
                    continue
                item = self.items[owner - 1]
                if any((_same_prop(m.split(':')[0], prop) for m in item.musts)) or any((n == owner and _same_prop(r.split(':')[0], prop) for n, r in self.refs)):
                    continue
                if re.search(G4_REQ_PAGE, rest):
                    desc = re.sub('^\\s*(?:be\\s+)?', '', sentence[hit.end():]).rstrip('.!? ')
                elif re.search(G4_REQ_THERE, rest):
                    named = next((sentences[j] for j in range(at - 1, max(-1, at - 3), -1) if re.search('\\bthe\\s+(?:page|listing)\\b', sentences[j].lower())), '')
                    if not named:
                        continue
                    start = re.search('\\bthe\\s+(?:page|listing)\\b', named.lower()).start()
                    phrase = re.split(',?\\s+(?:and\\s+)?(?:then\\s+)?follow', named[start:], maxsplit=1, flags=re.I)[0].rstrip('.!?, ')
                    desc = f'only whatever you get to from {phrase}, following every listing it names'
                else:
                    continue
                text = f'{prop}: {desc}'
                item.musts.append(text)
                self.refs.append((owner, text))
                self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'request_lookup', 'item': owner, 'need': text[:160]})

    @_soft(None)
    def g4_unmix_words(self) -> None:
        low = ' '.join(self.request.split()).lower()
        for number, item in enumerate(self.items, 1):
            pointers = [need for n, need in self.refs if n == number and need in item.musts]
            moved = []
            for need in pointers:
                said = ' '.join(need.partition(':')[2].lower().split())
                for must in item.musts:
                    if must in pointers or must in moved:
                        continue
                    prop, _, value = must.partition(':')
                    prop, value = ' '.join(prop.lower().split()), ' '.join(value.lower().split())
                    if not prop or not value or not re.search(self.g4_prop_regex(prop) + '\\s+(?:of\\s+|is\\s+|=\\s*|:\\s*)?' + re.escape(value) + '(?![a-z0-9])', said):
                        continue
                    found = [m.start() for m in re.finditer(self.g4_prop_regex(prop), low)]
                    if found and all((self.g4_in_description(low, at) for at in found)):
                        moved.append(must)
            if moved:
                item.musts = [m for m in item.musts if m not in moved]
                self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'unmix_words', 'item': number, 'moved': moved})

    def g4_in_description(self, low: str, at: int) -> bool:
        start = max([m.end() for m in re.finditer('[.!?;](?=\\s)', low[:at])], default=0)
        head = low[start:at]
        page = [m.end() for m in re.finditer('\\bthe\\s+(?:page|listing)s?\\s+(?:of|from|for)\\b', head)]
        return bool(page) and bool(re.search('\\b(?:with|has|have|having)\\b', head[page[-1]:])) and not re.search('\\b(?:and|but)\\s+(?:the|my|your|its|it|i)\\b', head[page[-1]:])

    @_soft([])
    def g4_cond_rules(self) -> list[dict[str, Any]]:
        if self.g4_rules is not None:
            return self.g4_rules
        self.g4_rules = []
        for sentence in re.split('(?<=[.!?])\\s+(?=[A-Z])', ' '.join(self.request.split())):
            low = sentence.strip().lower()
            head = re.match(G4_RULE_HEAD, low)
            tail = re.match(G4_RULE_TAIL, head.group('rest')) if head else None
            if not tail:
                continue
            first, second = self.g4_item_named(head.group('ia')), self.g4_item_named(tail.group('ib'))
            if not first or not second or first == second:
                continue
            values = [v.strip() for v in re.split(',\\s*|\\s+or\\s+', head.group('va')) if v.strip()]
            self.g4_rules.append({'form': 'unless' if head.group('lead') == 'unless' else 'if', 'a': first, 'pa': head.group('pa').strip(), 'values': values,
                                  'b': second, 'pb': tail.group('pb').strip(), 'vb': tail.group('vb').strip(), 'sentence': sentence.strip()})
        if self.g4_rules:
            self.trace.append({'kind': 'd6', 'fix': '#206', 'act': 'cond_rules', 'rules': [(r['form'], r['a'], r['b'], len(r['values'])) for r in self.g4_rules]})
        return self.g4_rules

    def g4_item_named(self, phrase: str) -> int:
        said = _roots(phrase)
        scores = []
        for number, item in enumerate(self.items, 1):
            if _words(phrase) in (_words(item.name), _words(item.shelf or '')):
                return number
            scores.append((len(said & (_roots(item.name) | _roots(item.shelf or ''))), number))
        best = max(scores, default=(0, 0))
        return best[1] if best[0] and [s for s, _ in scores].count(best[0]) == 1 else 0

    @_soft(None)
    def g4_ref_scope(self) -> None:
        low = ' '.join(self.request.split())
        for number, need in list(self.refs):
            if not 1 <= number <= len(self.items) or self.g4_cond(need):
                continue
            item = self.items[number - 1]
            shop = next((w for w in re.findall('\\b[A-Z][a-z]+[a-z]\\b', need.partition(':')[2]) if re.search('\\b' + w + '\\b', low)), '')
            hit = re.search('\\b' + shop + '\\b', low) if shop else None
            intro = re.match("\\s*(?:'s\\s+[a-z &]+?\\s+)?(?:sells|has|offers|carries|stocks)?,?\\s*(?:[-\\u2013]\\s*)?(?:the\\s+ones?\\s+)?(?:with|that\\s+(?:has|have|comes\\s+with))\\b", low[hit.end():].lower()) if hit else None
            if not intro:
                continue
            start = hit.end() + intro.end()
            end = re.search('[.;!?(](?=\\s|$)|\\s[-\\u2013]\\s+and\\b|,?\\s*\\b(?:whether|following|and\\s+chase|points?\\s+to|or\\s+the\\s+listing|either)\\b', low[start:])
            stop = start + (end.start() if end else min(len(low) - start, 160))
            span, rest = low[start:stop].lower(), (low[:hit.start()] + ' ' + low[stop:]).lower()
            cut = []
            for must in list(item.musts):
                value = must.partition(':')[2].strip().lower()
                if must == need or len(value) < 2 or any((must == m for _, m in self.refs)):
                    continue
                rx = '(?<![a-z0-9])' + re.escape(value) + '(?![a-z0-9])'
                if value == shop.lower() or (re.search(rx, span) and not re.search(rx, rest)):
                    item.musts.remove(must)
                    cut.append(must)
            if not cut:
                continue
            new = need
            if not any((m.partition(':')[2].strip().lower() in need.lower() for m in cut if m.partition(':')[2].strip().lower() != shop.lower())):
                new = f"{need.rstrip(' ,.')}, with {span.strip(' ,-')}"
                item.musts[item.musts.index(need)] = new
                self.refs[self.refs.index((number, need))] = (number, new)
            self.trace.append({'kind': 'd6', 'fix': 'r23-ref', 'act': 'ref_scope', 'item': number, 'dropped': [m[:60] for m in cut], 'need': new[:120]})

    @_soft(None)
    def g4_fit_scope(self) -> None:
        if len(self.items) < 2:
            return
        sentences = [x for x in re.split('(?<=[.!?])\\s+', ' '.join(self.request.split())) if x.strip()]
        code = '(?<![A-Za-z0-9])(?=[A-Za-z0-9-]*[0-9])(?=[A-Za-z0-9-]*[A-Za-z])[A-Za-z0-9][A-Za-z0-9-]{3,}(?![A-Za-z0-9])'
        roots = [{w for w in _roots(item.name) | _roots(item.shelf or '') if len(w) >= 3} for item in self.items]
        for number, item in enumerate(self.items, 1):
            for must in list(item.musts):
                value = must.partition(':')[2].strip()
                found = re.findall(code, value)
                if not found or len(found) != 1 or re.sub(code, '', value).strip(' ()-,.'):
                    continue
                carry = [x for x in sentences if re.search('(?<![A-Za-z0-9])' + re.escape(found[0]) + '(?![A-Za-z0-9])', x, re.I)]
                if not carry or any((must == m for _, m in self.refs)):
                    continue
                named = [{n for n, r in enumerate(roots, 1) if r & _roots(x)} for x in carry]
                if all((others - {number} for others in named)) and not any((number in others for others in named)):
                    item.musts.remove(must)
                    self.trace.append({'kind': 'd6', 'fix': 'r19-fit', 'act': 'fit_scope', 'item': number, 'need': must[:80], 'sentences': len(carry)})

    @_soft(None)
    def g4_cond_cut(self) -> None:
        rules = self.g4_cond_rules()
        if not rules:
            return
        outside = ' '.join(self.request.split()).lower()
        for rule in rules:
            outside = outside.replace(rule['sentence'].lower(), ' ')
        for rule in rules:
            item = self.items[rule['a'] - 1]
            allowed = {w for v in rule['values'] for w in self.g4_toks(v)}
            cut = []
            for must in list(item.musts):
                prop, colon, value = must.partition(':')
                words = [w for w in self.g4_toks(value) if w != 'or']
                if not colon or not words or not (_same_prop(prop, rule['pa']) or _roots(prop) & _roots(rule['pa']) == _roots(rule['pa'])):
                    continue
                if set(words) <= allowed and not any((re.search(self.g4_bound(w), outside) for w in words)):
                    cut.append(must)
            if cut:
                item.musts = [m for m in item.musts if m not in cut]
                self.trace.append({'kind': 'd6', 'fix': '#187', 'act': 'cond_cut', 'item': rule['a'], 'cut': cut})

    def g4_code_need(self, item: Item) -> str:
        for must in item.musts:
            codes = _codes(must.partition(':')[2] if ':' in must else must)
            if codes:
                return codes[0]
        return ''

    def g4_sweep_noun(self, item: Item) -> str:
        parts = [p.strip() for p in re.split('\\s+(?:and|&)\\s+|\\s*[/,]\\s*', item.name) if p.strip()]
        if len(parts) >= 2:
            last = parts[-1].split()
            words = parts[0].split() if len(last) == 1 else last
            return ' '.join(words[-2:]) if len(words) > 3 or len(last) > 1 else ' '.join(words)
        return item.name if len(item.name.split()) <= 3 else ' '.join(item.name.split()[-2:])

    def g4_states_need(self, ident: str, prop: str, value: str) -> bool:
        record = self.full.get(ident) or {}
        words = set(self.g4_toks(value))
        keys = [(k, v) for k, v in (_fact_block(record) or {}).items() if _same_prop(str(k), prop)]
        if keys:
            return any((words <= self.g4_wordset(v) for _, v in keys))
        return words <= self.g4_wordset(' '.join(self.g4_leaves(record)))

    @_soft([])
    def g4_cond_sweep(self, stop_at: int) -> list[str]:
        plan = self.value_template()
        if not plan:
            return []
        tool, base, field = plan
        limit = ((self.schemas.get(tool) or {}).get('properties') or {}).get(field, {}).get('maxLength') or 80
        shown: list[str] = []
        for at, rule in enumerate(self.g4_cond_rules()):
            first, second = self.items[rule['a'] - 1], self.items[rule['b'] - 1]
            if rule['form'] != 'unless' or not self.g4_code_need(first):
                continue
            good = self.g4_sweep_item(rule['a'], rule['values'][:3], rule['pa'], tool, base, field, limit, stop_at)
            self.g4_swept[at] = good
            if good:
                shown.append(f"[Cairn read the whole result lists of item {rule['a']} ({first.name}) for the request's rule ({rule['sentence']}); listings that state a fit for the code, every requirement and a value that frees item {rule['b']}, cheapest first] " + '; '.join((f'{i} ({p:g})' for i, p in good)))
                if self.g4_code_need(second):
                    more = self.g4_sweep_item(rule['b'], [''], '', tool, base, field, limit, stop_at)
                    if more:
                        shown.append(f"[Cairn read the whole result lists of item {rule['b']} ({second.name}) the same way] " + '; '.join((f'{i} ({p:g})' for i, p in more)))
        return shown

    def g4_sweep_item(self, number: int, escapes: list[str], prop: str, tool: str, base: dict[str, Any], field: str, limit: int, stop_at: int) -> list[tuple[str, float]]:
        item = self.items[number - 1]
        code = self.g4_code_need(item)
        cat_key = self.category_key()
        plain = [m for m in item.musts if ':' in m and m not in [r for _, r in self.refs] and not _codes(m.partition(':')[2])]
        positive = [m for m in plain if not re.search(OPEN_NOT, m.partition(':')[2], re.I) and not re.search(G4_COND, m.partition(':')[2], re.I)]
        short = [m.partition(':')[2].strip() for m in positive if len(m.partition(':')[2].split()) <= 3][:2]
        steps0, pool, seen_pages = self.step, [], set()
        for escape in escapes:
            query = ''
            for part in [escape] + short + [self.g4_sweep_noun(item)]:
                if part and len((query + ' ' + part).strip()) <= limit:
                    query = (query + ' ' + part).strip()
            faults: list[str] = []
            args = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
            pages = 0
            while not faults and pages < G4_SWEEP_PAGES and self.step - steps0 < G4_SWEEP_STEPS and self.step < stop_at and self.clock() < G4_SWEEP_BY and not self.finished:
                reply = self.act(tool, args)
                if reply is None or self.finished:
                    break
                observation = reply.get('observation')
                self.observe(tool, observation)
                ids = [i for i, _ in self.records_in(observation)]
                mark = tuple(ids)
                if not ids or mark in seen_pages:
                    break
                seen_pages.add(mark)
                pool += [i for i in ids if i not in pool]
                pages += 1
                page = self.paging(tool, observation)
                if not page or page[3] is None or page[3] == args.get(page[2]):
                    break
                more: list[str] = []
                args = _shape({**args, page[2]: page[3]}, self.schemas.get(tool), 'args', more)
                if more:
                    break
        budget = self.budget if self.brief.get('budget_scope') != 'each' else None
        fitting = []
        for ident in pool:
            row = self.rows.get(ident) or {}
            if cat_key and not self.owns(item, str(row.get(cat_key) or '')):
                continue
            marks = _fit_marks(_dump(row))
            price = self.price_of(ident)
            if not self.buyable(ident) or not any((_code_hit(w, code) for w in marks['works'])) or any((_code_hit(b, code) for b in marks['bars'])):
                continue
            if price is not None and budget is not None and price * item.qty > budget:
                continue
            shows = sum((1 for m in positive if set(self.g4_toks(m.partition(':')[2])) <= self.g4_wordset(_dump(row))))
            fitting.append((-shows, price if price is not None else float('inf'), ident))
        good: list[tuple[str, float]] = []
        opened = 0
        for _, price, ident in sorted(fitting):
            if len(good) >= G4_SWEEP_GOOD or opened >= G4_SWEEP_OPENS or self.step >= stop_at or self.finished:
                break
            if ident not in self.full:
                self.fill_facts([ident], self.tail())
                opened += 1
            if ident not in self.full:
                continue
            needs = [(m.partition(':')[0], m.partition(':')[2]) for m in positive]
            frees = [e for e in escapes if e]
            if all((self.g4_states_need(ident, p.strip(), v.strip()) for p, v in needs if v.strip())) and (not frees or any((self.g4_states_need(ident, prop, e) for e in frees))):
                good.append((ident, price))
        self.trace.append({'kind': 'd6', 'fix': '#206', 'act': 'cond_sweep', 'item': number, 'pages': len(seen_pages), 'pool': len(pool), 'fitting': [i for _, _, i in sorted(fitting)][:6], 'opened': opened, 'good': [i for i, _ in good], 'steps': self.step - steps0})
        return sorted(good, key=lambda g: g[1])

    @_soft('')
    def g4_rule_note(self, name: str) -> str:
        if name != self.roles.get('cart'):
            return ''
        cat_key = self.category_key()
        notes = []
        for at, rule in enumerate(self.g4_cond_rules()):
            item = self.items[rule['a'] - 1]
            line = next((i for i in self.cart_ids() if i not in self.dropped and cat_key and self.owns(item, str((self.full.get(i) or self.rows.get(i) or {}).get(cat_key) or ''))), '')
            if not line or self.g4_rule_told.get(at) == line:
                continue
            record = self.full.get(line) or self.rows.get(line) or {}
            said = [' '.join(str(v).split()) for k, v in (_fact_block(record) or {}).items() if _same_prop(str(k), rule['pa']) and str(v).strip()]
            hit = any((set(self.g4_toks(v)) <= self.g4_wordset(text) for v in rule['values'] for text in said))
            self.g4_rule_told[at] = line
            applies = hit if rule['form'] == 'if' else not hit
            stated = f"its {rule['pa']} is {said[0]}" if said else f"its record states no {rule['pa']}"
            b = rule['b']
            if applies:
                other = (f"its {rule['pa']} is one of: {', '.join(rule['values'])}" if rule['form'] == 'unless' else f"its {rule['pa']} is none of: {', '.join(rule['values'])}")
                notes.append(f"[Cairn] The request's rule ({rule['sentence']}) applies to the cart: item {rule['a']}'s line {line} ({stated}), so item {b}'s {rule['pb']} has to be {rule['vb']}. If no item {b} listing that fits has it, switch item {rule['a']} to a listing whose record states that {other}; that lifts the rule.")
            else:
                notes.append(f"[Cairn] The request's rule ({rule['sentence']}) does not apply to the cart: item {rule['a']}'s line {line} ({stated}). Item {b}'s {rule['pb']} is free; any value fits, so pick item {b} by its other requirements. This holds while that line stays in the cart.")
            self.trace.append({'kind': 'd6', 'fix': '#206', 'act': 'rule_note', 'rule': at, 'line': line, 'applies': applies})
        return ('\n' + '\n'.join(notes)) if notes else ''

    @_soft([])
    def g4_cond_lines(self) -> list[str]:
        out = []
        for at, rule in enumerate(self.g4_cond_rules()):
            if at not in self.g4_swept:
                continue
            a, b = rule['a'], rule['b']
            one = (f"item {a}'s {rule['pa']} is one of: {', '.join(rule['values'])}" if rule['form'] == 'unless' else f"item {a}'s {rule['pa']} is none of: {', '.join(rule['values'])}")
            text = (f"the request's rule ({rule['sentence']}) can be met two ways: (1) {one} (its record states it), and then item {b}'s {rule['pb']} is free; "
                    f"or (2) item {b}'s {rule['pb']} is {rule['vb']}, and then item {a}'s {rule['pa']} is free")
            if rule['form'] == 'unless':
                text += f"; an item {a} listing that states no {rule['pa']} counts only for way 2"
            text += '. Choose both items together (on a cheapest pick, the cheaper whole order); when no listing meets one way, switch to the other; never end without a purchase while one way is untried'
            if self.g4_swept.get(at):
                text += f'. Listings found for way 1: ' + ', '.join((f'{i} ({p:g})' for i, p in self.g4_swept[at]))
            out.append(text)
        return out

    def g4_trace_marks(self) -> list[Any]:
        return [e for e in self.trace if isinstance(e, dict) and e.get('kind') in ('link_known',) or (isinstance(e, dict) and e.get('kind') == 'd6' and e.get('act') in ('onward', 'dead_end', 'reject_link', 'rank_short', 'known'))]

    def g4_pending(self, pending: list[str]) -> list[str]:
        self.g4_nested_refs()
        self.g4_opens_now = 0
        out = [p for p in pending if not self.g4_cond(p) and not self.g4_plain(p)]
        self.g4_call_key = (tuple(sorted(out)), frozenset(self.opened), len(self.rows), tuple(sorted(self.ref_values.items())), frozenset(self.g4_ruled), frozenset(self.g4_told), len(self.g4_trace_marks()))
        self.g4_call_first, self.g4_round_t, self.g4_round_s = True, 0.0, 0.0
        if out:
            self.g4_adopt_open()
        return out

    def g4_lookups(self, lookups: list[str]) -> list[str]:
        self.g4_nested_refs()
        out = [self.g4_text(n) for n in lookups if not self.g4_cond(n) and not self.g4_plain(n)]
        if out:
            self.g4_adopt_open()
        return out

    @_soft(None)
    def g4_adopt_open(self) -> None:
        if not G4_ON or self.g4_adopted or self.roles.get('open') or self.roles.get('offer'):
            return
        self.g4_adopted = True
        busy = {self.roles.get(r) for r in ('search', 'compare', 'ask', 'cart', 'cart_view', 'buy', 'refuse')} - {None}
        tools = [t for t in self.schemas if t not in busy and self.single_target(t) and not self.lists_things(t)]
        if len(tools) != 1:
            return
        tool = tools[0]
        target = self.single_target(tool) or ''
        self.roles['open'] = tool
        back = []
        for name, args in list(self.read_args.values()):
            ident = str(args.get(target) or '').strip()
            if name == tool and ident in self.full and ident not in self.opened:
                self.opened.add(ident)
                self.views.setdefault(ident, set()).add(tool)
                back.append(ident)
        self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'open_role', 'tool': tool, 'pages': back[:8]})

    def g4_key_words(self) -> set[str]:
        out: set[str] = set()
        for record in list(self.full.values()) + list(self.rows.values()):
            for key in list(record) + list(_fact_block(record) or {}):
                out |= set(self.g4_toks(_words(str(key))))
        return out

    def g4_missing(self, need: str, ident: str, shops: list[str]) -> list[str]:
        prop, _, desc = need.partition(':')
        desc = ','.join((part for part in desc.split(',') if not re.match('\\s*and\\b.*\\b(?:listings?|pages?)\\b', part.lower())))
        own = set(self.g4_toks(prop))
        keys = self.g4_key_words()
        shop_words = set(self.g4_toks(' '.join(shops)))
        page = self.g4_wordset(' '.join(self.g4_leaves(self.full.get(ident) or self.rows.get(ident) or {})))
        words: list[str] = []
        after_number = False
        ranks = {m.group(1) for m in re.finditer('\\bthe\\s+([a-z]+est)\\b', desc.lower())} | self.g4_link_props
        for raw in re.findall("[a-z0-9]+(?:['’][a-z]+)?", desc.lower()):
            tok = re.sub("['’][a-z]+$", '', raw)
            if tok in ranks or self.g4_sing(tok) in ranks:
                continue
            if re.match('\\d', tok):
                after_number = True
                continue
            unit, after_number = after_number, False
            word = self.g4_sing(tok)
            if unit or len(tok) < 4 or re.fullmatch(G4_POINTER, tok) or re.fullmatch(G4_POINTER, word):
                continue
            if word in own or word in keys or word in shop_words or tok in keys or word in page or tok in page:
                continue
            if word not in words:
                words.append(word)
        return words

    def g4_first_words(self, need: str, first: str) -> list[str]:
        shops = self.g4_named_in(need, first)
        if not shops:
            return []
        missing = self.g4_missing(need, first, shops)
        if not missing or self.left() <= self.g4_scale(G4_ROOM, G4_ROOM_MIN) or self.g4_early_room() < 2 or self.clock() > HUNT_BY or self.rushed():
            return []
        cat_key = self.category_key()
        label = str((self.rows.get(first) or {}).get(cat_key) or '') if cat_key else ''
        shop = shops[0]
        title = self.title_key()

        def fits(ids: list[str]) -> list[str]:
            out = [i for i in dict.fromkeys(ids) if i != first and i in self.rows and not self.page_read(i) and i not in self.g4_ruled and i not in self.gone and self.g4_of_shop(i, shop, title) and (not label or str((self.rows.get(i) or {}).get(cat_key) or '') == label)]
            return sorted(out, key=lambda i: -len(set(missing) & self.g4_wordset(' '.join(self.g4_leaves(self.rows.get(i) or {})))))
        plan = self.value_template()
        query = ''
        found: list[str] = []
        if plan:
            tool, base, field = plan
            room = ((self.schemas.get(tool) or {}).get('properties') or {}).get(field, {}).get('maxLength') or 80
            for word in [shop] + missing[:G4_MISSING_WORDS]:
                if len((query + ' ' + word).strip()) <= room:
                    query = (query + ' ' + word).strip()
            faults: list[str] = []
            args = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
            if not faults:
                reply = self.act(tool, args)
                if reply is not None and not self.finished:
                    observation = reply.get('observation')
                    self.observe(tool, observation)
                    found = fits([i for i, _ in self.records_in(observation)])
        picks = (found or fits(list(reversed(self.seen_order))))[:G4_FIRST_OPENS]
        self.trace.append({'kind': 'd6', 'fix': '#149', 'id': first, 'missing': missing[:G4_MISSING_WORDS], 'query': query[:80], 'open': picks})
        return picks

    def g4_said(self, low: str, phrase: str) -> str:
        found = re.search(self.g4_bound(phrase) + '\\s*(?:(?:of|is|=|:|being)\\s+)?', low)
        if not found or re.search('\\b(?:by|most|least|highest|lowest|largest|smallest|biggest|top)\\s*$', low[:found.start()]):
            return ''
        rest = re.split('[,;()]|\\.(?:\\s|$)', low[found.end():])[0]
        words: list[str] = []
        for tok in re.findall('[a-z0-9][a-z0-9\\-./]*', rest):
            if re.fullmatch(G4_VALUE_STOP, tok) or len(words) >= 4:
                break
            words.append(tok)
        return ' '.join(words)

    def g4_rule_out(self, need: str, first: str) -> tuple[str, str, str, str] | None:
        shops = self.g4_named_in(need, first)
        record = self.full.get(first) or {}
        block = _fact_block(record) or {}
        if not shops or not block:
            return None
        prop, _, desc = need.partition(':')
        low = ' '.join(re.sub("['’]s\\b", '', desc.lower()).replace('_', ' ').split())
        said_words = self.g4_wordset(low)
        phrases = {_words(str(k)) for r in self.full.values() for k in (_fact_block(r) or {})}
        longer = {p for p in phrases if p and re.search(self.g4_bound(p), low)}
        for key, value in block.items():
            phrase = _words(str(key))
            if not phrase or _same_prop(phrase, prop) or not re.search(self.g4_bound(phrase), low):
                continue
            if any((p != phrase and re.search(self.g4_bound(phrase), p) for p in longer)):
                continue
            text = ' '.join(str(value).split())
            if not text or len(text.split()) > G4_RULE_WORDS:
                continue
            said = self.g4_said(low, phrase)
            if not said or (re.search('\\d', said) and re.search('\\d', text)):
                continue
            if self.g4_wordset(text) & said_words:
                continue
            return (str(key), text, shops[0], said)
        return None

    def g4_note_gap(self, links: list[dict[str, Any]], ids: list[str]) -> None:
        if any((i in self.rows and not self.page_read(i) for i in ids)):
            return
        gap = next((l for l, i in zip(links, ids) if i not in self.rows), {})
        shop = str(gap.get('shop') or '').strip()
        if not gap or len(shop) < 3 or shop.lower() in NO_NAME:
            return
        about = str(gap.get('about') or '') or 'the listing it points at'
        words = str(gap.get('find') or '').strip()
        raw = gap.get('values')
        if isinstance(raw, dict):
            raw = [{'property': k, 'value': v} for k, v in raw.items()]
        values: list[tuple[str, str]] = []
        for entry in _items(raw):
            if isinstance(entry, dict):
                prop, value = str(entry.get('property') or '').strip(), str(entry.get('value') or '').strip()
            elif isinstance(entry, str) and ':' in entry:
                prop, _, value = entry.partition(':')
                prop, value = prop.strip(), value.strip()
            else:
                continue
            if value and value.lower() not in NO_NAME:
                values.append((prop, value))
            elif prop and not value and len(prop) <= G4_VALUE_CHARS:
                values.append(('', prop))
        self.g4_meta[(about, words)] = {'shop': shop, 'kind': str(gap.get('kind') or '').strip(), 'values': values[:6]}
        self.g4_gap_now = self.g4_meta[(about, words)]

    @_soft(False)
    def g4_vet(self, need: str, links: list[dict[str, Any]], ids: list[str], reach: list[str], lost: list[str], gaps: list[tuple[str, str]], chain: Any = None) -> bool:
        if not G4_ON:
            return False
        self.g4_page_view()
        self.g4_live = None
        self.g4_walk_reach = False
        self.g4_code_ids(links, ids)
        self.g4_keep_chain(need, links, ids, chain)
        self.g4_link_props = {w for l in links for p, _ in self.g4_link_values(l) for w in self.g4_toks(p)}
        self.g4_ids[need] = list(ids)
        self.g4_gap_now = None
        self.g4_note_gap(links, ids)
        if self.g4_gap_now:
            self.g4_gap_values(need, links, ids)
            self.g4_need_meta[need] = self.g4_gap_now
        if self.g4_onward(need, links, ids, lost, gaps):
            return True
        if self.g4_reject_link(need, links, ids, lost, gaps):
            return True
        if self.g4_dead_end(need, links, ids, chain, lost, gaps):
            return True
        if self.g4_rank_short(need, links, ids, chain, lost, gaps):
            return True
        first = ids[0] if ids else ''
        if not first or not self.page_read(first):
            return False
        ruled = self.g4_rule_out(need, first)
        if ruled:
            key, value, shop, said = ruled
            self.g4_ruled[first] = (key, value)
            cat_key = self.category_key()
            kind = str((self.rows.get(first) or {}).get(cat_key) or '') if cat_key else ''
            about = f'the listing the requirement describes ({first} is not it: its {key} is {value})'
            words = ' '.join((w for w in (shop, kind, said) if w))
            self.g4_meta[(about, words)] = {'shop': shop, 'kind': kind, 'values': [(key, said)]}
            self.trace.append({'kind': 'd6', 'fix': '#155', 'id': first, 'key': key, 'value': value[:40], 'said': said})
            lost.append(f'{need} -> find {about} (search: {words})')
            gaps.append((about, words))
            return True
        if need in self.g4_checked or self.trails >= min(6 if self.left() > 15 else 4, self.trail_room or 6) or self.cost >= SPEND_HARD:
            return False
        self.g4_checked.add(need)
        picks = self.g4_first_words(need, first)
        if not picks:
            return False
        reach += [i for i in picks if i not in reach]
        return True

    def g4_pointer(self, text: str) -> dict[str, Any] | None:
        shop = re.search('\\b(?:from|by)\\s+([A-Z][A-Za-z0-9]+)', text)
        if not shop:
            return self.g4_pointer_lead(text)
        head = re.search('^\\s*(?:the|a|an)?\\s*(.*?)\\s+(?:product|listing|item|one|page)?\\s*(?:sold\\s+)?(?:from|by)\\s+' + re.escape(shop.group(1)), text)
        kind = head.group(1).strip(' ,') if head else ''
        values: list[tuple[str, str]] = []
        lead = re.match('((?:[a-z][a-z0-9\\-]*,?\\s+)+)(?=[A-Z])', kind)
        if lead:
            values += [('', w) for w in re.findall('[a-z][a-z0-9\\-]*', lead.group(1))]
            kind = kind[lead.end():]
        keys = sorted({_words(str(k)) for r in self.full.values() for k in (_fact_block(r) or {})}, key=len, reverse=True)
        inner = re.search('\\(([^()]{3,120})\\)', text[shop.end():])
        listed = inner.group(1) if inner else ''
        if not inner:
            colon = re.search(':\\s*([^.;]{3,160})', text[shop.end():])
            listed = colon.group(1) if colon else ''
        for part in re.split(',\\s*|;\\s*|\\s+and\\s+', listed):
            part = part.strip(' :').lower()
            key = next((k for k in keys if k and (part.startswith(k + ' ') or part.startswith(k + ':') or part.endswith(' ' + k))), '') if part else ''
            if part:
                value = (part[:-len(key)] if key and part.endswith(' ' + key) else part[len(key):]).strip(' :') if key else part
                values.append((key, re.sub('^(?:a|an|the)\\s+', '', value)))
        return {'shop': shop.group(1), 'kind': kind, 'values': [(k, v) for k, v in values if v][:6]}

    def g4_pointer_lead(self, text: str) -> dict[str, Any] | None:
        first = re.match('^\\s*(?:a|an)\\s+(?:different|other|another|separate)\\s+([a-z][a-z0-9&\\- ]{1,40}?),\\s+(?=the\\s+[A-Z])', text)
        text = text[first.end():] if first else text
        hit = re.match('^\\s*(?:the|a|an)\\s+([A-Z][A-Za-z0-9]+)\\s+([a-z][a-z0-9&\\- ]{1,60}?)(?=\\s+(?:in|with|that|which)\\b|\\s*[,(]|\\s*$)', text)
        if not hit:
            return None
        rest = text[hit.end():]
        rest = re.split('(?i),?\\s+(?:not\\b|rather\\s+than|instead\\b)', rest)[0]
        rest = re.sub('^\\s*(?:in|with|that\\s+(?:has|is)|which\\s+(?:has|is))\\s+', '', rest).strip(' ,.()')
        keys = sorted({_words(str(k)) for r in self.full.values() for k in (_fact_block(r) or {})}, key=len, reverse=True)
        values: list[tuple[str, str]] = []
        for part in re.split(',\\s*|;\\s*|\\s+and\\s+', rest):
            part = part.strip(' :.').lower()
            if not part:
                continue
            key = next((k for k in keys if k and (part.endswith(' ' + k) or part.startswith(k + ' '))), '')
            value = (part[:-len(key)] if part.endswith(' ' + key) else part[len(key):]).strip(' :') if key else part
            value = re.sub('^(?:a|an|the)\\s+', '', value)
            value = re.sub('^[a-z]+s\\s+(?=\\d)', '', value) if first else value
            if value:
                values.append((key, value))
        kind = first.group(1).strip() if first else hit.group(2).strip()
        return {'shop': hit.group(1), 'kind': kind, 'values': values[:6]} if values else None

    def g4_onward(self, need: str, links: list[dict[str, Any]], ids: list[str], lost: list[str], gaps: list[tuple[str, str]]) -> bool:
        if not ids or not all(ids) or not all((self.page_read(i) for i in ids)) or str(links[-1].get('find') or '').strip():
            return False
        prop = need.partition(':')[0]
        pointer = next((text for p, text in self.overrides(ids[-1]) if _same_prop(p, prop) or (_spelled(prop) and _spelled(prop) <= _spelled(p))), '')
        meta = self.g4_pointer(pointer) if pointer else None
        if not meta:
            return False
        about = pointer.strip()[:200]
        words = ' '.join([meta['shop']] + [v for _, v in meta['values']][:3])
        self.g4_meta[(about, words)] = meta
        self.g4_need_meta[need] = meta
        lost.append(f'{need} -> find {about} (search: {words})')
        gaps.append((about, words))
        self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'onward', 'id': ids[-1], 'shop': meta['shop'], 'values': meta['values'][:3]})
        return True

    @_soft('')
    def g4_decline_open(self) -> str:
        if not G4_ON or self.g4_declined or self.finished or self.left() < 4 or self.model_room() < 25:
            return ''
        live = {need for _, need in self.needs_now()}
        tool = self.offer_tool()
        target = self.single_target(tool)
        search = self.roles.get('search')
        if not tool or not target:
            return ''
        for need, meta in self.g4_need_meta.items():
            done = self.ref_values.get(need, '')
            if need not in live or (done and not done.startswith('as stated on ')):
                continue
            shop, kind = meta['shop'], meta['kind']
            telling = self.g4_telling(shop, kind, meta['values'])
            said = {w for _, v in telling for w in self.g4_toks(v)}
            title = self.title_key()
            listed: list[str] = []
            for mark, (name, args) in list(self.read_args.items()):
                query = ' '.join((str(v) for v in args.values() if isinstance(v, str))).lower()
                if name == search and re.search(self.g4_bound(shop.lower()), query) and said & set(self.g4_toks(query)):
                    listed += [i for i, _ in self.records_in(self.read_calls.get(mark))]
            rows = [i for i in dict.fromkeys(listed) if i in self.rows and not self.page_read(i) and i not in self.g4_ruled and self.g4_of_shop(i, shop, title)]
            rows += [i for i in self.g4_shop_rows(shop, telling, '', list(reversed(self.seen_order))) if i not in rows and self.g4_row_score(i, telling, '')]
            if not rows:
                continue
            self.g4_declined = True
            seen = []
            for ident in rows[:2]:
                faults: list[str] = []
                args = _shape({target: ident}, self.schemas.get(tool), 'args', faults)
                if faults or self.left() < 3:
                    break
                reply = self.act(tool, args)
                if reply is None or self.finished:
                    break
                self.observe(tool, reply.get('observation'))
                seen.append(f'{ident}: ' + self.show(reply.get('observation'))[:1500])
            self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'decline_open', 'shop': shop, 'open': rows[:2]})
            if seen:
                return '[Cairn opened the listings of ' + shop + ' that a search for its link values listed but nobody opened]\n' + '\n'.join(seen) + '\nOne of these may be the listing the requirement "' + need + '" still points at: if its page shows the values the chain gives (' + ', '.join((v for _, v in telling)) + '), follow its page to the value, then buy what fits; end without a purchase only if nothing does.'
        return ''

    def g4_link_values(self, link: dict[str, Any]) -> list[tuple[str, str]]:
        raw = link.get('values')
        if isinstance(raw, dict):
            raw = [{'property': k, 'value': v} for k, v in raw.items()]
        out: list[tuple[str, str]] = []
        for entry in _items(raw):
            if isinstance(entry, dict):
                prop, value = str(entry.get('property') or '').strip(), str(entry.get('value') or '').strip()
                if value and value.lower() not in NO_NAME:
                    out.append((prop, value))
        return out[:6]

    def g4_contradicts(self, ident: str, prop: str, value: str) -> tuple[str, str] | None:
        block = _fact_block(self.full.get(ident) or {}) or {}
        said = [(str(k), ' '.join(str(v).split())) for k, v in block.items() if str(v).strip() and _same_prop(str(k), prop)]
        if not said or not prop.strip() or not value.strip():
            return None
        want = (self.g4_wordset(value) - set(self.g4_toks(prop))) or self.g4_wordset(value)
        restates = not (self.g4_wordset(value) - set(self.g4_toks(prop)))
        options = self.g4_options(prop)
        for key, text in said:
            if len(text.split()) > G4_RULE_WORDS:
                return None
            yes, no = re.fullmatch('(?:yes|true|y|1)', text.lower().strip()), re.fullmatch('(?:no|false|n|0|none)', text.lower().strip())
            if restates and (yes or no):
                return None if yes else (key, text)
            if not re.search('\\d', value) and not re.search('\\d', text):
                low = ' '.join(value.lower().split())
                if not any((low == o or re.search('(?<![a-z0-9])' + re.escape(low) + '(?![a-z0-9])', o) for o in options)):
                    return None
            if re.search('\\d', value) or re.search('\\d', text):
                if not (re.search('\\d', value) and re.search('\\d', text)):
                    return None
                if {float(f) for f in re.findall('\\d+(?:\\.\\d+)?', value)} & {float(f) for f in re.findall('\\d+(?:\\.\\d+)?', text)}:
                    return None
                units = set(re.findall('[a-z]+', value.lower())) - set(self.g4_toks(prop))
                if not units or not units & set(re.findall('[a-z]+', text.lower())):
                    return None
            elif want & self.g4_wordset(text):
                return None
        return said[0]

    def g4_states(self, ident: str, prop: str) -> bool:
        record = self.full.get(ident) or self.rows.get(ident) or {}
        if any((_same_prop(str(k), prop) for k in _fact_block(record) or {})):
            return True
        return bool(set(self.g4_toks(prop)) & self.g4_wordset(' '.join(self.g4_leaves(record))))

    @_soft(None)
    def g4_code_ids(self, links: list[dict[str, Any]], ids: list[str]) -> None:
        title = self.title_key()
        if not G4_ON or not title:
            return
        for k, ident in enumerate(ids):
            if not ident or ident in self.rows or not 3 <= len(ident) <= 30 or not re.search('\\d', ident):
                continue
            hits = [i for i, row in self.rows.items() if re.search(self.g4_bound(ident.lower()), str(row.get(title) or '').lower())]
            if len(hits) == 1:
                ids[k] = hits[0]
                if k < len(links):
                    links[k]['id'] = hits[0]
                self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'code_id', 'sent': ident, 'id': hits[0]})

    @_soft(False)
    def g4_rank_short(self, need: str, links: list[dict[str, Any]], ids: list[str], chain: Any, lost: list[str], gaps: list[tuple[str, str]]) -> bool:
        if not isinstance(chain, dict) or not str(chain.get('value') or '').strip() or not ids or not all(ids) or not all((self.page_read(i) for i in ids)):
            return False
        if self.g4_rank_tries.get(need, 0) >= 2:
            return False
        prop = need.partition(':')[0].strip()
        low = ' '.join(self.request.split()).lower()
        count, clause = 0, ''
        for hit in re.finditer(self.g4_prop_regex(prop), low):
            end = re.search('[.!?](?=\\s|$)', low[hit.end():])
            clause = low[hit.end():hit.end() + (end.start() if end else len(low))]
            count = self.g4_rank_count(clause)
            if count:
                break
        at = next((k for k, l in enumerate(links) if any((re.match(G4_RANK_VALUE, v.lower()) for _, v in self.g4_link_values(l)))), 0)
        said = self.g4_wordset(need)
        if count < 2:
            for k in range(1, len(ids)):
                texts = [t for p, t in self.overrides(ids[k - 1]) if _same_prop(p, prop) or (_spelled(prop) and _spelled(prop) <= _spelled(p))]
                found = next(((self.g4_rank_count(t.lower()), t) for t in texts if self.g4_rank_count(t.lower()) >= 2), None)
                if found:
                    (count, clause), at = found, k
                    said = self.g4_wordset(clause)
                    break
        if count < 2:
            return False
        clause = clause.lower() if not at else clause
        link = links[at]
        values = [(p, v) for p, v in self.g4_link_values(link) if not re.match(G4_RANK_VALUE, v.lower()) and set(self.g4_toks(v)) <= said]
        pointed = self.g4_pointer(clause) if at else None
        if pointed and not values:
            store = {w for r in self.full.values() for v in (_fact_block(r) or {}).values() for w in self.g4_toks(v)}
            values = [(p, v) for p, v in pointed['values'] if set(self.g4_toks(v)) and set(self.g4_toks(v)) <= store][:3]
        shop = str(link.get('shop') or '').strip() or (pointed or {}).get('shop') or next(iter(self.g4_names(ids[at])), '')
        if not shop or not values:
            return False
        title = self.title_key()
        read = [i for i in self.seen_order if self.page_read(i) and self.g4_of_shop(i, shop, title) and self.g4_shows(i, values, '')]
        if len(read) >= count:
            return False
        self.g4_rank_tries[need] = self.g4_rank_tries.get(need, 0) + 1
        about = f'the other listings of {shop} the requirement compares, out of the {count} that show {", ".join((v for _, v in values))} ({len(read)} read so far: {", ".join(read[:4])}{self.g4_rank_measures(clause, read)}); read them all, then pick by the rank the request gives'
        words = ' '.join([shop] + [v for _, v in values][:3])
        meta = {'shop': shop, 'kind': str(link.get('kind') or '').strip(), 'values': values, 'count': count}
        self.g4_meta[(about, words)] = meta
        self.g4_need_meta[need] = meta
        lost.append(f'{need} -> find {about} (search: {words})')
        gaps.append((about, words))
        self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'rank_short', 'need': need[:80], 'count': count, 'read': read[:4]})
        return True

    def g4_rank_count(self, text: str) -> int:
        said = re.search(G4_RANK_COUNT, text)
        word = said.group('n') if said else ''
        return int(word) if word.isdigit() else int(G4_NUMBERS.get(word, 0))

    def g4_rank_measures(self, clause: str, read: list[str]) -> str:
        hit = re.search(G4_RANK_MEASURE, clause)
        words = set(self.g4_toks(hit.group('m'))) if hit else set()
        out = []
        for ident in read:
            block = _fact_block(self.full.get(ident) or {}) or {}
            best = max(block.items(), key=lambda kv: len(words & set(self.g4_toks(str(kv[0])))), default=None) if words else None
            if best and words & set(self.g4_toks(str(best[0]))):
                out.append(f'{ident} {best[0]}={best[1]}')
        return ('; ' + ', '.join(out)) if out else ''

    @_soft(None)
    def g4_gap_values(self, need: str, links: list[dict[str, Any]], ids: list[str]) -> None:
        meta = self.g4_gap_now
        at = next((k for k, i in enumerate(ids) if not i), len(ids))
        if not meta or len(meta.get('values') or []) >= 2 or at == 0 or not ids[at - 1] or not self.page_read(ids[at - 1]):
            return
        prop = need.partition(':')[0].strip()
        texts = [t for p, t in self.overrides(ids[at - 1]) if _same_prop(p, prop) or (_spelled(prop) and _spelled(prop) <= _spelled(p))]
        said = self.g4_pointer(texts[0]) if texts else None
        if not said or said['shop'].lower() != str(meta.get('shop') or '').lower():
            return
        have = {' '.join(self.g4_toks(v)) for _, v in meta['values']}
        more = [(p, v) for p, v in said['values'] if ' '.join(self.g4_toks(v)) not in have and len(v) <= G4_VALUE_CHARS]
        if more:
            meta['values'] = (list(meta['values']) + more)[:6]
            self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'gap_values', 'shop': meta['shop'], 'added': [v for _, v in more][:4]})

    @_soft(None)
    def g4_keep_chain(self, need: str, links: list[dict[str, Any]], ids: list[str], chain: Any) -> None:
        found = [i for i in ids if i]
        kept = self.g4_kept_chain.get(need)
        settled = isinstance(chain, dict) and chain.get('done') is True and str(chain.get('value') or '').strip()
        prefix = kept and found == kept['found'][:len(found)]
        if kept and found and len(found) < len(kept['found']) and (prefix or not settled) and found[0] == kept['found'][0] and not any((i in self.g4_ruled for i in kept['found'])):
            links[:] = [dict(l) for l in kept['links']]
            ids[:] = list(kept['ids'])
            if isinstance(chain, dict):
                chain['done'], chain['value'] = kept['done'], kept['value']
            self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'kept_chain', 'from': len(found), 'to': len(kept['found'])})
            return
        if found and all((self.page_read(i) for i in found)) and (not kept or len(found) >= len(kept['found'])):
            self.g4_kept_chain[need] = {'links': [dict(l) for l in links], 'ids': list(ids), 'found': found,
                                        'done': chain.get('done') if isinstance(chain, dict) else False, 'value': chain.get('value') if isinstance(chain, dict) else ''}

    @_soft('')
    def g4_ref_hunt(self) -> str:
        if self.brief.get('pick') != 'cheapest' or self.finished:
            return ''
        plan = self.value_template()
        if not plan:
            return ''
        tool, base, field = plan
        limit = ((self.schemas.get(tool) or {}).get('properties') or {}).get(field, {}).get('maxLength') or 80
        cat_key = self.category_key()
        lines = []
        start = self.step
        try:
            self.g4_ref_hunt_items(tool, base, field, limit, cat_key, lines)
        finally:
            hook = getattr(self, 'g1_open_spend', None)
            if self.step > start and callable(hook):
                hook(self.step - start)
        if not lines:
            return ''
        return ("\n[Cairn searched the value a chain gave, with the item's noun, and read the cheapest rows of the item's kind; the pick "
                "is the cheapest listing that states that value: under the property's own attribute, or, when it has none for that "
                "property, anywhere else on its page] " + '\n'.join(lines))

    def g4_ref_hunt_items(self, tool: str, base: dict[str, Any], field: str, limit: int, cat_key: Any, lines: list[str]) -> None:
        for number, need in self.refs:
            value = ' '.join(str(self.ref_values.get(need) or '').split())
            if not value or self.g4_vals_before.get(need) == value or value.lower().startswith('as stated on'):
                continue
            if not re.search('[a-z]', value.lower()) or len(value.split()) > 3 or re.search('[,;/()\\[\\]]', value):
                continue
            relation = self.g4_text(need).partition(':')[2].lower()
            if re.search(G4_LOOSE_SKIP, relation) or self.g4_cond(need) or not 1 <= number <= len(self.items):
                continue
            keep = self.tail() + 2 * len(self.items) + 2
            if self.left() - keep < 2 or self.rushed():
                break
            item = self.items[number - 1]
            prop = need.partition(':')[0].strip()
            if any((cat_key and self.owns(item, str(r.get(cat_key) or '')) and self.buyable(i) and self.g4_states_need(i, prop, value) for i, r in self.full.items())):
                continue
            noun = self.hunt_words(number)[0] or (item.name.split() or [''])[-1]
            query = value if not noun or noun.lower() in value.lower().split() else f'{value} {noun}'
            query = query if len(query) <= limit else value
            faults: list[str] = []
            args = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
            if faults:
                continue
            rows: list[str] = []
            pages = 0
            while not self.finished and self.left() - keep >= 2:
                reply = self.act(tool, args)
                if reply is None:
                    break
                observation = reply.get('observation')
                self.observe(tool, observation)
                rows += [i for i, _ in self.records_in(observation) if i not in rows]
                pages += 1
                page = self.paging(tool, observation)
                if pages >= G4_REF_PAGES or not page or page[3] is None or page[0] > HUNT_WHOLE or page[0] <= page[1] * pages or page[3] == args.get(page[2]):
                    break
                more: list[str] = []
                args = _shape({**args, page[2]: page[3]}, self.schemas.get(tool), 'args', more)
                if more:
                    break
            self.value_rows.update(rows)
            each = self.brief.get('budget_scope') == 'each'
            kind = [i for i in rows if self.buyable(i) and (not cat_key or self.owns(item, str((self.rows.get(i) or {}).get(cat_key) or ''))) and self.price_of(i) is not None]
            kind = [i for i in kind if not isinstance(self.budget, (int, float)) or (self.price_of(i) or 0) * (1 if each else item.qty) <= self.budget]
            kind.sort(key=lambda i: self.price_of(i) or 0)
            opened = self.fill_facts([i for i in kind if i not in self.full][:G4_REF_OPENS], keep)
            self.trace.append({'kind': 'd6', 'fix': '#292', 'act': 'ref_hunt', 'item': number, 'query': query[:60], 'pages': pages, 'rows': len(rows), 'opened': len(opened), 'low': [self.price_of(i) for i in kind[:3]]})
            lines.append(f'"{query}" ({pages} page(s)): ' + (', '.join((f'{i} ({self.price_of(i):g})' for i in kind[:8])) or 'no row of that kind') + ('\n' + ' | '.join(opened)[:2400] if opened else ''))

    def g4_ref_note(self, need: str) -> str:
        out = ''
        if need in self.ref_values:
            value = self.ref_values[need]
            ids = [i for i in self.g4_ids.get(need) or [] if i]
            last = ids[-1] if ids and self.page_read(ids[-1]) and not str(value).startswith('as stated on') else ''
            out = f' (the page it points at{", " + last + "," if last else ""} gives: {value})'
            relation = self.g4_text(need).partition(':')[2].lower()
            if re.search(G4_EXCLUDE_LEAD, relation) or re.match('\\s*(?:just\\s+|only\\s+)?(?:anything|something)\\s+(?:other\\s+than|but|except)\\b', relation):
                out += f'; so {value} is ruled out for this item'
        return out + self.g4_cut_note(need)

    @_soft('')
    def g4_paired(self, need: str) -> str:
        if need not in self.ref_values or not self.g4_is_partner(need):
            return ''
        prop, _, relation = self.g4_text(need).partition(':')
        value = ' '.join(str(self.ref_values[need]).split())
        if not re.match('\\s*what\\s+goes\\s+with\\b', relation.lower()) or not value or value.startswith('as stated on') or '(' in value:
            return ''
        ids = [i for i in self.g4_ids.get(need) or [] if i]
        last = ids[-1] if ids and self.page_read(ids[-1]) else ''
        own = self.g4_own_loose(last, prop.strip()) if last else ''
        if last and not own:
            back = self.g4_table_value(last, prop.strip(), value)
            record = self.full.get(last) or self.rows.get(last) or {}
            leaves = {_words(str(v)) for v in list((_fact_block(record) or {}).values()) + list(record.values()) if isinstance(v, (str, int, float)) and not isinstance(v, bool)}
            own = back if back and _words(back) in leaves else ''
        if not own or _words(own) == _words(value):
            return ''
        pair = self.g4_pair_value(need, last) or self.g4_table_value(last, prop.strip(), own)
        if _words(pair) != _words(value):
            return ''
        if need not in self.g4_paired_said:
            self.g4_paired_said.add(need)
            self.trace.append({'kind': 'd6', 'fix': '#138', 'act': 'paired_shown', 'id': last, 'own': own[:40], 'value': value[:40]})
        return f'{prop.strip()}: {value} (already the paired value: the reference page {last} shows {own} and the store pairs it with {value}; do not pair again)'

    def g4_own_loose(self, ident: str, prop: str) -> str:
        own, _ = self.g4_own_value(ident, prop)
        if own:
            return own
        record = self.full.get(ident) or self.rows.get(ident) or {}
        words = _words(prop).split()

        def near(a: str, b: str) -> bool:
            n = 0
            while n < min(len(a), len(b)) and a[n] == b[n]:
                n += 1
            return a == b or (min(len(a), len(b)) >= 5 and n >= min(len(a), len(b)) - 3)
        said = [' '.join(str(v).split()) for k, v in list((_fact_block(record) or {}).items()) + list(record.items()) if isinstance(v, (str, int, float)) and not isinstance(v, bool) and str(v).strip() and len(_words(str(k)).split()) == len(words) and all((near(a, b) for a, b in zip(_words(str(k)).split(), words)))]
        return said[0] if len(set(said)) == 1 else ''

    def g4_cut_note(self, need: str) -> str:
        value = re.sub('[^A-Za-z0-9]+$', '', need.partition(':')[2].strip())
        if not value or not value[-1].isdigit() or len(re.findall('\\d+(?:\\.\\d+)?', value)) < 2:
            return ''
        if not re.search('\\d[^\\sA-Za-z0-9.,;:!?()/\\-]', value[:-1]):
            return ''
        text = ' '.join(self.request.split())
        for hit in re.finditer(re.escape(' '.join(value.split())), text, re.I):
            after = text[hit.end():]
            if re.match('\\.?\\d', after) or re.match('[^\\sA-Za-z0-9.,;:!?()/\\-]', after) or re.match('\\s*[A-Za-z]', after):
                continue
            return f' (the request writes this value cut short after its last number: a listing value that starts with "{value}" and completes that last number with its mark meets it)'
        return ''

    @_soft(None)
    def g4_order_gaps(self, gaps: list[tuple[str, str]]) -> None:
        if len(gaps) < 2:
            return

        def done(gap: tuple[str, str]) -> int:
            meta = self.g4_meta.get(gap)
            need = next((n for n, m in self.g4_need_meta.items() if m is meta), None) if meta else None
            return sum((1 for i in self.g4_ids.get(need) or [] if i and self.page_read(i))) if need else 0
        order = sorted(range(len(gaps)), key=lambda k: (done(gaps[k]), self.g4_gap_served.get(str((self.g4_meta.get(gaps[k]) or {}).get('shop') or gaps[k][1]).lower(), 0), k))
        if order != list(range(len(gaps))):
            gaps[:] = [gaps[k] for k in order]
            self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'gap_order', 'first': gaps[0][1][:60]})
        key = str((self.g4_meta.get(gaps[0]) or {}).get('shop') or gaps[0][1]).lower()
        self.g4_gap_served[key] = self.g4_gap_served.get(key, 0) + 1

    @_soft(False)
    def g4_dead_end(self, need: str, links: list[dict[str, Any]], ids: list[str], chain: Any, lost: list[str], gaps: list[tuple[str, str]]) -> bool:
        if not ids or not all(ids) or not all((self.page_read(i) for i in ids)) or str(links[-1].get('find') or '').strip():
            return False
        if not isinstance(chain, dict) or str(chain.get('value') or '').strip():
            return False
        ident, prop = ids[-1], need.partition(':')[0].strip()
        if self.g4_dead.get(ident, ('',))[0] == need:
            _, about, words = self.g4_dead[ident]
            lost.append(f'{need} -> find {about} (search: {words})')
            gaps.append((about, words))
            return True
        if not prop or ident in self.g4_ruled or self.g4_states(ident, prop):
            return False
        link = links[-1]
        values = self.g4_link_values(link)
        shop = str(link.get('shop') or '').strip() or next(iter(self.g4_names(ident)), '')
        if not shop or not values:
            return False
        self.g4_ruled[ident] = (prop, 'not stated')
        about = f'{str(link.get("about") or "the listing the chain names")[:160]} ({ident} is not it: its page never gives a {prop})'
        words = ' '.join([shop] + [v for _, v in values][:3]).strip()
        self.g4_meta[(about, words)] = {'shop': shop, 'kind': str(link.get('kind') or '').strip(), 'values': values}
        self.g4_need_meta[need] = self.g4_meta[(about, words)]
        self.g4_dead[ident] = (need, about, words)
        lost.append(f'{need} -> find {about} (search: {words})')
        gaps.append((about, words))
        self.trace.append({'kind': 'd6', 'fix': '#169', 'act': 'dead_end', 'id': ident, 'prop': prop, 'shop': shop, 'values': values[:3]})
        return True

    def g4_options(self, prop: str) -> set[str]:
        out: set[str] = set()
        for record in list(self.full.values()) + list(self.rows.values()):
            for k, v in (_fact_block(record) or {}).items():
                if _same_prop(str(k), prop) and str(v).strip():
                    out.add(' '.join(str(v).lower().split()))
        return out

    def g4_reject_link(self, need: str, links: list[dict[str, Any]], ids: list[str], lost: list[str], gaps: list[tuple[str, str]]) -> bool:
        for at, (link, ident) in enumerate(zip(links, ids)):
            if not ident or ident in self.g4_ruled or not self.page_read(ident):
                continue
            values = self.g4_link_values(link)
            told = self.g4_wordset(self.g4_text(need) if at == 0 else ' '.join(self.g4_leaves(self.full.get(ids[at - 1]) or self.rows.get(ids[at - 1]) or {})))
            for prop, value in values:
                if not set(self.g4_toks(value)) <= told:
                    continue
                bad = self.g4_contradicts(ident, prop, value)
                if not bad:
                    continue
                key, text = bad
                self.g4_ruled[ident] = (key, text)
                shop = str(link.get('shop') or '').strip() or next(iter(self.g4_names(ident)), '')
                about = f'{str(link.get("about") or "the listing the chain names")[:160]} ({ident} is not it: its {key} is {text})'
                words = ' '.join([shop] + [v for _, v in values][:3]).strip()
                if shop:
                    self.g4_meta[(about, words)] = {'shop': shop, 'kind': str(link.get('kind') or '').strip(), 'values': values}
                    self.g4_need_meta[need] = self.g4_meta[(about, words)]
                lost.append(f'{need} -> find {about} (search: {words})')
                gaps.append((about, words))
                self.trace.append({'kind': 'd6', 'fix': '#169', 'act': 'reject_link', 'at': at, 'id': ident, 'key': key, 'page': text[:40], 'link': value[:40]})
                return True
        return False

    def g4_late_open(self, name: str, args: dict[str, Any], observation: Any) -> str:
        if not G4_ON:
            return ''
        return self.g4_late_links(name, args, observation) + self.g4_narrow(name, args, observation)

    @_soft('')
    def g4_late_links(self, name: str, args: dict[str, Any], observation: Any) -> str:
        if not G4_ON or name != self.roles.get('search') or self.finished or self.left() <= self.tail() + 4 or self.rushed():
            return ''
        live = {need for _, need in self.needs_now()}
        found = [i for i, _ in self.records_in(observation)]
        for need, meta in self.g4_need_meta.items():
            done = self.ref_values.get(need, '')
            if need not in live or (done and not done.startswith('as stated on ')):
                continue
            telling = self.g4_telling(meta['shop'], meta['kind'], meta['values'])
            rows = [i for i in self.g4_shop_rows(meta['shop'], telling, '', found) if i not in self.g4_late and self.g4_row_score(i, telling, '')]
            if not rows:
                continue
            pair = self.g4_pair_tool()
            take = rows[:2] if pair else rows[:1]
            self.g4_late.update(take)
            texts: list[str] = []
            if pair and len(take) == 2:
                faults: list[str] = []
                call = _shape({pair[1]: take}, self.schemas.get(pair[0]), 'args', faults)
                reply = None if faults else self.act(pair[0], call)
                if reply is not None:
                    self.observe(pair[0], reply.get('observation'))
                    texts.append(self.show(reply.get('observation'))[:3000])
            else:
                tool = self.offer_tool()
                target = self.single_target(tool)
                faults = []
                call = _shape({target: take[0]}, self.schemas.get(tool), 'args', faults) if tool and target else {}
                reply = None if faults or not call else self.act(tool, call)
                if reply is not None:
                    self.observe(tool, reply.get('observation'))
                    texts.append(f'{take[0]}: ' + self.show(reply.get('observation'))[:1500])
            self.trace.append({'kind': 'd6', 'fix': '#169', 'act': 'late_open', 'shop': meta['shop'], 'ids': take})
            if texts:
                return '\n[Cairn opened the row(s) of ' + meta['shop'] + ' this search listed that hold a value of the link the requirement "' + need[:80] + '" still needs (one step)]\n' + '\n'.join(texts)
        return ''

    @_soft('')
    def g4_narrow(self, name: str, args: dict[str, Any], observation: Any) -> str:
        if name != self.roles.get('search') or self.finished or self.rushed() or self.g4_early:
            return ''
        if self.left() <= self.tail() + len(self.items) + G4_NARROW_ROOM:
            return ''
        live = {need for _, need in self.needs_now()}
        open_refs = [need for _, need in self.refs if need in live and not self.g4_cond(need) and (not self.ref_values.get(need) or str(self.ref_values[need]).startswith('as stated on '))]
        if not open_refs:
            return ''
        found = [i for i, _ in self.records_in(observation)]
        page = self.paging(name, observation)
        total = page[0] if page else len(found)
        if not found or len(found) > G4_NARROW_ROWS or total > G4_NARROW_ROWS:
            return ''
        take = [i for i in found if i in self.rows and i not in self.full and not self.sold_out(i) and i not in self.g4_narrowed and i not in self.g4_late][:G4_NARROW_ROWS]
        if not take:
            return ''
        self.g4_narrowed.update(take)
        texts = self.fill_facts(take, self.tail() + len(self.items) + G4_NARROW_ROOM)
        self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'narrow', 'ids': take, 'opened': len(texts), 'need': open_refs[0][:80]})
        if not texts:
            return ''
        return '\n[Cairn opened in full the listing(s) this search matched (a requirement still points at another listing; a full page can show a value its title does not)]\n' + '\n'.join(texts)

    @_soft(None)
    def g4_page_view(self) -> None:
        if not G4_ON or self.g4_view_done or self.roles.get('offer'):
            return
        opener, view = self.roles.get('open'), self.offer_tool()
        if not opener or not view or view == opener or not self.single_target(view):
            return
        only = self.g4_spec_only.get(opener)
        if only is None:
            return
        self.g4_view_done = True
        if only:
            self.roles['offer'] = view
            self.trace.append({'kind': 'd6', 'fix': 'r23-view', 'act': 'page_view', 'open': opener, 'view': view})

    @_soft(None)
    def g4_note_keys(self, name: str, seen: Any) -> None:
        if not self.single_target(name) or not isinstance(seen, dict) or _failed(seen):
            return
        title = self.title_key()
        for ident, record in self.records_in(seen):
            bare = bool(_fact_block(record)) and not any((k not in (self.id_key, title) and not isinstance(v, dict) and v is not None for k, v in record.items()))
            self.g4_spec_only[name] = self.g4_spec_only.get(name, True) and bare

    def g4_marker(self, ident: str) -> str:
        if not G4_ON:
            return ''
        if ident in self.g4_ruled:
            key, value = self.g4_ruled[ident]
            return f'NOT THE LISTING A REQUIREMENT DESCRIBES ({key}={value}) '
        if ident in self.g4_told:
            return f'SHOWS THE SHOP AND VALUES OF A LINK STILL TO FIND ({self.g4_told[ident]}) '
        return ''

    def g4_unmarked(self, ids: list[str]) -> list[str]:
        return [i for i in ids if i not in self.g4_ruled] if G4_ON else ids

    def g4_shows(self, ident: str, values: list[tuple[str, str]], kind: str) -> bool:
        record = self.full.get(ident) or self.rows.get(ident) or {}
        block = _fact_block(record) or {}
        short = [str(v) for k, v in record.items() if k != self.id_key and isinstance(v, (str, int, float)) and not isinstance(v, bool) and len(str(v)) <= G4_SHORT]
        short += [str(v) for v in block.values() if len(str(v)) <= G4_SHORT]
        checked = 0
        for prop, value in values:
            want = self.g4_wordset(value)
            want = (want - set(self.g4_toks(prop))) or want
            if not want:
                continue
            checked += 1
            figure = bool(re.search('\\d', value))
            under = [(_words(str(k)) + ' ' if figure else '') + str(v) for k, v in block.items() if _roots(str(k)) & _roots(prop)] if prop else []
            if not want <= self.g4_wordset(' '.join(under or short)):
                return False
            if figure and prop and not under and not self.g4_figure_near(ident, prop, value, short):
                return False
        if checked:
            return True
        cat_key = self.category_key()
        label = ' '.join((str(record.get(k) or '') for k in (cat_key, self.title_key()) if k))
        return bool(kind) and bool(_roots(kind) & _roots(label))

    def g4_short_value(self, need: str, value: str) -> bool:
        low = str(value).lower().strip()
        alts = [p for p in re.split('\\s+or\\s+|\\s*/\\s*' + ('|\\s*,\\s*' if re.search('\\bor\\b', low) else ''), low) if p.strip()]
        sizes = [len([w for w in re.findall("[a-z0-9]+(?:[-'’][a-z0-9]+)*", p) if not re.fullmatch(G4_JOINERS, w)]) for p in alts]
        parallel = len(alts) > 1 and not re.search(G4_NEGATED, low)
        short = (parallel and all((0 < n <= 2 for n in sizes))) or sum(sizes) < 4
        if short and need not in self.g4_short_told and len(re.findall('[a-z0-9]+', low)) >= 4:
            self.g4_short_told.add(need)
            self.trace.append({'kind': 'd6', 'fix': 'G4-short-value', 'need': need[:80]})
        return short

    def g4_figure_near(self, ident: str, prop: str, value: str, fields: list[str]) -> bool:
        split = lambda text: [G4_NUMBERS.get(t, t) for t in self.g4_toks(re.sub('(\\d)([a-z])', '\\1 \\2', str(text).lower()))]
        said = split(value)
        figures = {t for t in said if re.search('\\d', t)}
        words = {t for t in split(prop) if len(t) > 1 and not re.search('\\d', t)} | {t for t in said if not re.search('\\d', t)}
        if not figures or not words:
            return True
        for figure in figures:
            near = False
            for field in fields:
                toks = split(field)
                if any((t == figure and words & set(toks[max(0, at - 2):at] + toks[at + 1:at + 3]) for at, t in enumerate(toks))):
                    near = True
                    break
            if not near:
                if (ident, prop) not in self.g4_far:
                    self.g4_far.add((ident, prop))
                    self.trace.append({'kind': 'd6', 'fix': 'G4-figure-near', 'id': ident, 'prop': prop[:40], 'value': value[:40]})
                return False
        return True

    def g4_row_score(self, ident: str, values: list[tuple[str, str]], kind: str) -> int:
        text = self.g4_wordset(' '.join(self.g4_leaves(self.rows.get(ident) or {}, keys=False)))
        score = sum((1 for _, value in values if self.g4_wordset(value) and self.g4_wordset(value) <= text))
        return score + (1 if kind and _roots(kind) & {self.g4_sing(w) for w in text} else 0)

    def g4_shop_rows(self, shop: str, values: list[tuple[str, str]], kind: str, ids: list[str]) -> list[str]:
        title = self.title_key()
        out = [i for i in dict.fromkeys(ids) if i in self.rows and not self.page_read(i) and i not in self.g4_ruled and i not in self.gone and self.g4_handed.get(i, 0) < 2 and self.g4_of_shop(i, shop, title)]
        return sorted(out, key=lambda i: -self.g4_row_score(i, values, kind))

    def g4_room(self) -> int:
        calls = 10 ** 6 if self.g4_early else self.g4_scale(G4_CALL_OPENS, 4) - self.g4_opens_now
        return min(self.g4_scale(G4_WALK_OPENS, 2), self.left() - self.g4_open_floor(), calls, self.g4_early_room())

    def g4_hand(self, rows: list[str]) -> list[str]:
        for ident in rows:
            self.g4_handed[ident] = self.g4_handed.get(ident, 0) + 1
        self.g4_walk_reach = True
        return self.g4_pairs(rows)

    def g4_pair_tool(self) -> tuple[str, str] | None:
        tool, many = self.roles.get('compare'), self.compare_target()
        if not tool or not many or self.roles.get('offer') or self.compare_facts() is not True or self.compare_room() < 2:
            return None
        return tool, many

    def g4_pairs(self, rows: list[str]) -> list[str]:
        try:
            return self.g4_pairs_read(rows)
        except Exception as exc:
            self.trace.append({'kind': 'soft_crash', 'where': 'g4_pairs', 'error': f'{type(exc).__name__}: {exc}'[:300]})
            return rows

    def g4_pairs_read(self, rows: list[str]) -> list[str]:
        pair = self.g4_pair_tool() if G4_ON and len(rows) >= 2 else None
        if not pair:
            return rows
        tool, many = pair
        meta = self.g4_live
        done: list[str] = []
        for at in range(0, len(rows), 2):
            two = rows[at:at + 2]
            if len(two) < 2 or self.left() < self.g4_open_floor() or self.g4_early_room() < 1 or self.rushed() or self.finished:
                break
            faults: list[str] = []
            args = _shape({many: two}, self.schemas.get(tool), 'args', faults)
            if faults:
                break
            reply = self.act(tool, args)
            if reply is None or self.finished:
                break
            observation = reply.get('observation')
            self.observe(tool, observation)
            shown = {i: r for i, r in self.records_in(observation)}
            hit = False
            for ident in two:
                if ident in shown and self.page_read(ident):
                    self.g4_pair_text[ident] = f'{ident}: ' + self.show(shown[ident])[:1500]
                    self.g4_opens_now += 1
                    done.append(ident)
                    if meta and not meta.get('ranked') and self.g4_of_shop(ident, meta['shop']) and self.g4_shows(ident, meta['values'], meta['kind']):
                        hit = True
            self.trace.append({'kind': 'd6', 'fix': '#169', 'act': 'pair_read', 'ids': two, 'read': [i for i in two if i in done]})
            if hit:
                self.g4_live = None
                return done
        return done + [i for i in rows if i not in done and not self.page_read(i)]

    def g4_open_cap(self, seen: int) -> int:
        if G4_ON and self.g4_walk_reach:
            return max(0, min(self.g4_scale(G4_WALK_OPENS, 2), self.g4_scale(G4_CALL_OPENS, 4) - seen, self.g4_early_room()))
        return max(0, min(3, 6 - seen, self.g4_early_room() if G4_ON else 6))

    def g4_read_before(self, ident: str, seen: list[str]) -> bool:
        text = self.g4_pair_text.pop(ident, '') if G4_ON else ''
        if text:
            seen.append(text)
            return True
        return False

    def g4_telling(self, shop: str, kind: str, values: list[tuple[str, str]]) -> list[tuple[str, str]]:
        known = set(self.g4_toks(kind)) | set(self.g4_toks(shop))
        return [(p, v) for p, v in values if not set(self.g4_toks(v)) <= known] or list(values)

    def g4_queries(self, shop: str, kind: str, values: list[tuple[str, str]], room: int, words: str = '') -> list[str]:
        def fit(parts: list[str]) -> str:
            query = ''
            for part in parts:
                joined = (query + ' ' + ' '.join(re.findall('[A-Za-z0-9][A-Za-z0-9.\\-/]*', part))).strip()
                if len(joined) <= room:
                    query = joined
            return query
        said = [v for _, v in self.g4_telling(shop, kind, values)]
        kinds = re.findall('[A-Za-z0-9]+', kind) or ['']
        given = ' '.join(words.split()[:2]) if words.lower().startswith(shop.lower()) else ''
        whole = ' '.join([shop] + re.findall('[A-Za-z0-9][A-Za-z0-9.\\-/]*', kind)).strip()
        whole = whole if kind.strip() and len(whole) <= room else ''
        out = [fit([shop] + said)] + [fit([shop, v]) for v in said[:3]] + [fit([shop, kinds[-1]]), fit([given]) if given else '', fit([shop, kinds[0]]), whole, fit([shop])]
        return [q for q in dict.fromkeys(out) if q]

    @_soft('')
    def g4_search_note(self) -> str:
        plan = self.value_template()
        if not plan:
            return ''
        tool, base, field = plan
        limit = ((self.schemas.get(tool) or {}).get('properties') or {}).get(field, {}).get('maxLength') or 80
        live = {need for _, need in self.needs_now()}
        notes = []
        for need, meta in self.g4_need_meta.items():
            if need not in live or need in self.ref_values:
                continue
            shop = meta['shop']
            order = [str(e.get('query') or '').lower() for e in self.trace if isinstance(e, dict) and e.get('kind') == 'd6' and e.get('act') == 'search']
            sent = sorted((q for q in self.g4_tried if q.startswith(shop.lower())), key=lambda q: order.index(q) if q in order else len(order))
            if not sent or any((self.page_read(i) and self.g4_of_shop(i, shop) and self.g4_shows(i, meta['values'], meta['kind']) for i in self.seen_order)):
                continue
            todo = [q for q in self.g4_queries(shop, meta['kind'], meta['values'], limit) if q.lower() not in self.g4_tried and len(q.split()) > 1]
            kinded = [q for q in todo if set(re.findall('[a-z0-9]+', meta['kind'].lower())) & set(re.findall('[a-z0-9]+', q.lower()))]
            nxt = sorted(kinded, key=lambda q: -len(q))[:1] or todo[:1]
            notes.append(f"{shop}'s link: Cairn already searched " + ', '.join((f'"{q}"' for q in sent[:4])) + ' (its rows there are not it)' + ('; search ' + ' or '.join((f'"{q}"' for q in nxt)) + ' next' if nxt else ''))
        if notes:
            self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'search_note', 'notes': notes[:2]})
        return (' ' + '. '.join(notes[:2]) + '.') if notes else ''

    @_soft(None)
    def g4_walk(self, about: str, words: str) -> list[str] | None:
        meta = self.g4_meta.get((about, words)) if G4_ON else None
        if not meta:
            return [] if G4_ON and self.g4_early_room() < 2 else None
        shop, kind, values = meta['shop'], meta['kind'], meta['values']
        if self.clock() > HUNT_BY or self.rushed():
            return None
        state = self.g4_links.setdefault((shop.lower(), tuple(sorted({' '.join(v.lower().split()) for _, v in values}))), {})
        if state.get('searched'):
            meta['searched'] = True
        title = self.title_key()
        ranked = bool(re.search(G4_RANKED, (about + ' ' + ' '.join(n for n in self.g4_need_meta if self.g4_need_meta[n] is meta)).lower()))
        meta['ranked'] = ranked
        if ranked:
            fitting = [i for i in self.seen_order if self.page_read(i) and i not in self.g4_ruled and self.g4_of_shop(i, shop, title) and self.g4_shows(i, values, kind)]
            if len(fitting) >= max(2, int(meta.get('count') or 0)):
                self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'ranked', 'ids': fitting[:4]})
                return []
        passed = {i for need, ids in self.g4_ids.items() if self.g4_need_meta.get(need) is meta for i in ids}
        for ident in [i for i in reversed(self.seen_order) if self.page_read(i)] if not ranked else []:
            if ident not in passed and ident not in self.g4_ruled and ident not in self.g4_told and self.g4_of_shop(ident, shop, title) and self.g4_shows(ident, values, kind):
                self.g4_told[ident] = '; '.join([shop] + [f'{p}={v}' if p else v for p, v in values])[:120]
                self.g4_opens_now += 1
                self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'known', 'shop': shop, 'id': ident})
                self.trace.append({'kind': 'link_known', 'id': ident})
                return []
        room = self.g4_room()
        rows = self.g4_shop_rows(shop, values, kind, self.g4_found + list(reversed(self.seen_order))) if room > 0 else []
        telling = self.g4_telling(shop, kind, values)
        if rows and (meta.get('searched') or self.g4_row_score(rows[0], telling, '') >= len(telling)):
            self.g4_live = meta
            self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'rows', 'shop': shop, 'open': rows[:room]})
            return self.g4_hand(rows[:room])
        if state.get('more') and not rows:
            got = self.g4_page_on(meta, state, shop, values, kind)
            if got is not None:
                return got
        plan = self.value_template()
        if not plan:
            return None
        tool, base, field = plan
        limit = ((self.schemas.get(tool) or {}).get('properties') or {}).get(field, {}).get('maxLength') or 80
        sent = 0
        for query in self.g4_queries(shop, kind, values, limit, words):
            if query.lower() in self.g4_tried:
                continue
            if sent >= self.g4_scale(G4_LOOK_SEARCHES, 2) or self.g4_searches >= self.g4_scale(G4_WALK_SEARCHES, 4) or self.left() <= self.g4_floor() or self.rushed() or self.finished:
                break
            if self.g4_early_room() < 2:
                self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'early_held', 'query': query[:80], 'left': self.left()})
                break
            faults: list[str] = []
            args = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
            if faults:
                break
            self.g4_tried.add(query.lower())
            self.g4_searches += 1
            meta['searched'] = state['searched'] = True
            sent += 1
            reply = self.act(tool, args)
            if reply is None or self.finished:
                break
            observation = reply.get('observation')
            self.observe(tool, observation)
            found = [i for i, _ in self.records_in(observation)]
            self.g4_found = found
            mine = self.g4_shop_rows(shop, values, kind, found)
            listed = any((i in self.rows and self.g4_of_shop(i, shop, title) for i in found))
            pages = 0
            while (mine or listed) and pages < G4_WALK_PAGES and self.left() > self.g4_floor() + 2 and self.g4_early_room() >= 3 and not self.finished and not any((self.g4_row_score(i, values, kind) >= len(values) + (1 if kind else 0) for i in mine)) and not self.g4_defer(state, mine, pages, tool, args, observation):
                page = self.paging(tool, observation)
                if not page or page[3] is None or page[0] <= page[1] * (pages + 1) or page[3] == args.get(page[2]):
                    break
                more: list[str] = []
                call = _shape({**args, page[2]: page[3]}, self.schemas.get(tool), 'args', more)
                if more:
                    break
                reply = self.act(tool, call)
                if reply is None or self.finished:
                    break
                args = call
                pages += 1
                observation = reply.get('observation')
                self.observe(tool, observation)
                found += [i for i, _ in self.records_in(observation)]
                self.g4_found = found
                mine = self.g4_shop_rows(shop, values, kind, found)
            telling = self.g4_telling(shop, kind, values)
            bare = not (set(self.g4_toks(query)) - set(self.g4_toks(shop)))
            if mine and len(mine) > 2 and bare and not any((self.g4_row_score(i, telling, '') for i in mine)):
                mine = mine[:1]
            self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'search', 'query': query[:80], 'rows': mine[:4], 'pages': pages})
            if mine:
                room = self.g4_room()
                if room <= 0:
                    self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'listed', 'rows': mine[:6]})
                    return []
                self.g4_live = meta
                return self.g4_hand(mine[:room])
        return self.g4_rows_after(meta, shop, kind, values, title)

    def g4_defer(self, state: dict[str, Any], mine: list[str], pages: int, tool: str, args: dict[str, Any], observation: Any) -> bool:
        if pages or not mine or self.max_steps >= G4_FULL_STEPS:
            return False
        state['more'] = {'tool': tool, 'args': dict(args), 'obs': observation, 'pages': 0}
        self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'page_later', 'rows': mine[:4]})
        return True

    def g4_page_on(self, meta: dict[str, Any], state: dict[str, Any], shop: str, values: list[tuple[str, str]], kind: str) -> list[str] | None:
        more = state.pop('more', None) or {}
        tool, args, observation, pages = more.get('tool'), dict(more.get('args') or {}), more.get('obs'), int(more.get('pages') or 0)
        while tool and pages < G4_WALK_PAGES and self.left() > self.g4_floor() + 2 and self.g4_early_room() >= 3 and not self.finished and not self.rushed():
            page = self.paging(tool, observation)
            if not page or page[3] is None or page[0] <= page[1] * (pages + 1) or page[3] == args.get(page[2]):
                break
            faults: list[str] = []
            call = _shape({**args, page[2]: page[3]}, self.schemas.get(tool), 'args', faults)
            if faults:
                break
            reply = self.act(tool, call)
            if reply is None or self.finished:
                break
            args, pages = call, pages + 1
            observation = reply.get('observation')
            self.observe(tool, observation)
            found = [i for i, _ in self.records_in(observation)]
            self.g4_found = found
            mine = self.g4_shop_rows(shop, values, kind, found)
            if mine:
                room = self.g4_room()
                self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'page_on', 'pages': pages, 'rows': mine[:4]})
                if room <= 0:
                    return []
                self.g4_live = meta
                return self.g4_hand(mine[:room])
        self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'page_on', 'pages': pages, 'rows': []})
        return None

    def g4_rows_after(self, meta: dict[str, Any], shop: str, kind: str, values: list[tuple[str, str]], title: Any) -> list[str]:
        room = self.g4_room() if meta.get('searched') else 0
        rows = self.g4_shop_rows(shop, values, kind, list(reversed(self.seen_order))) if room > 0 else []
        if not rows:
            return []
        telling = self.g4_telling(shop, kind, values)
        take = rows[:room] if any((self.g4_row_score(i, telling, '') for i in rows)) else rows[:1]
        self.g4_live = meta
        self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'rows_after', 'shop': shop, 'open': take})
        return self.g4_hand(take)

    @_soft(False)
    def g4_stop(self, ident: str) -> bool:
        self.g4_opens_now += 1
        meta = self.g4_live if G4_ON else None
        if not meta or meta.get('ranked') or not self.g4_of_shop(ident, meta['shop']) or not self.g4_shows(ident, meta['values'], meta['kind']):
            return False
        self.g4_live = None
        self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'match', 'id': ident})
        if self.g4_early and self.trail_room and self.trails >= self.trail_room and not self.g4_extra_round:
            self.g4_extra_round = True
            self.trail_room += 1
        return True

    def g4_scale(self, full: int, low: int) -> int:
        steps = self.max_steps if isinstance(self.max_steps, int) and self.max_steps > 0 else G4_FULL_STEPS
        return max(low, min(full, -(-full * steps // G4_FULL_STEPS)))

    def g4_floor(self) -> int:
        if not G4_ON:
            return G4_ROOM
        floor = self.g4_scale(G4_ROOM, G4_ROOM_MIN)
        return min(floor, self.g4_checkout_keep + 1) if self.g4_checkout else floor

    def g4_open_floor(self) -> int:
        floor = self.g4_scale(G4_OPEN_ROOM, G4_OPEN_ROOM_MIN)
        return min(floor, self.g4_checkout_keep) if self.g4_checkout else floor

    def g4_tail(self) -> int:
        return self.g4_checkout_keep if G4_ON and self.g4_checkout else 4

    @_soft(None)
    def g4_chain_first(self) -> tuple[str, bool] | None:
        if not self.g4_open_chain():
            return None
        keep = G4_CHECKOUT_ROOM + len(self.cart_ids())
        if self.left() < keep + 2:
            return None
        self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'chain_first', 'left': self.left(), 'keep': keep})
        self.g4_checkout_keep = keep
        try:
            return self.g4_checkout_trail()
        finally:
            self.g4_checkout_keep = G4_CHECKOUT_ROOM

    def g4_open_chain(self) -> bool:
        live = {need for _, need in self.needs_now()}
        return any((need in live and need not in self.ref_values for _, need in self.refs))

    @_soft(('', False))
    def g4_checkout_after(self, first: tuple[str, bool] | None) -> tuple[str, bool]:
        if first is not None and not self.g4_open_chain():
            return first
        return self.g4_checkout_trail()

    @_soft(('', False))
    def g4_checkout_trail(self) -> tuple[str, bool]:
        self.g4_checkout = True
        try:
            return self.trail()
        finally:
            self.g4_checkout = False

    @_soft(G4_EARLY_TRAILS)
    def g4_early_begin(self) -> int:
        keep = G4_KEEP_BASE + G4_KEEP_PER_ITEM * max(1, len(self.items))
        if self.max_steps >= G4_FULL_STEPS:
            keep = max(keep, -(-self.max_steps * int(G4_KEEP_SHARE * 100) // 100))
        self.g4_early = True
        self.g4_early_from = self.g4_g1_mark = self.step
        self.g4_vals_before = dict(self.ref_values)
        self.g4_early_stop = self.step + max(0, self.left() - keep)
        self.g4_round_mark = -1
        self.g4_extra_round = False
        self.g4_late_walk_on = False
        rounds = G4_EARLY_TRAILS
        self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'early_budget', 'own': self.g4_early_stop - self.step, 'g1': self.g4_g1_room(), 'rounds': rounds})
        return rounds

    @_soft(None)
    def g4_early_end(self) -> None:
        if not self.g4_early:
            return
        self.g4_g1_sync()
        self.g4_early = False
        self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'early_spent', 'steps': self.step - self.g4_early_from, 'left': self.left()})

    def g4_g1_room(self) -> int | None:
        hook = getattr(self, 'g1_open_room', None)
        if not callable(hook):
            return None
        got = hook()
        return got if isinstance(got, int) and not isinstance(got, bool) else None

    def g4_g1_sync(self) -> None:
        spent, self.g4_g1_mark = self.step - self.g4_g1_mark, self.step
        hook = getattr(self, 'g1_open_spend', None)
        if spent > 0 and callable(hook):
            hook(spent)

    @_soft(10 ** 6)
    def g4_early_room(self) -> int:
        if not G4_ON or not self.g4_early:
            return 10 ** 6
        self.g4_g1_sync()
        room = self.g4_early_stop - self.step
        if self.max_steps >= G4_FULL_STEPS or not G4_USE_G1_ROOM:
            return room
        g1 = self.g4_g1_room()
        return room if g1 is None else min(room, g1)

    def g4_round_cap(self) -> int:
        return (self.trail_room or 6) if self.g4_early else (6 if self.left() > 15 else 4)

    @_soft(True)
    def g4_go_time(self) -> bool:
        now = self.clock()
        if self.g4_call_first:
            self.g4_call_first = False
            if not self.g4_early and self.g4_call_key == self.g4_last_key:
                self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'trail_same'})
                return False
            self.g4_last_key = self.g4_call_key
        elif self.g4_round_t:
            self.g4_round_s = now - self.g4_round_t
            late = now + self.g4_round_s > G4_EARLY_BY if self.g4_early else self.model_room() < self.g4_round_s + G4_TRAIL_KEEP_S
            late = late and not (self.g4_early and self.g4_late_walk())
            if late:
                self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'trail_time', 'at': round(now), 'round_s': round(self.g4_round_s)})
                return False
        self.g4_round_t = now
        return True

    @_soft(False)
    def g4_late_walk(self) -> bool:
        cap = min(self.g4_round_cap(), self.trail_room or G4_EARLY_TRAILS)
        if not self.g4_late_walk_on and self.trails * 2 >= cap:
            return False
        live = {need for _, need in self.needs_now()}
        held = {n for n in range(1, len(self.items) + 1) if set(self.item_ids(n)) & {i for i in self.cart_ids() if (self.held_units(i) or 0) > 0}}
        blocked = sorted({n for n, need in self.refs if need in live and need not in self.ref_values and n not in held})
        rest = self.model_room() - self.g4_round_s * max(1, cap - self.trails)
        keep = (TASK_SECONDS - TIME_MARGIN - G4_EARLY_BY) / 2
        if not blocked or rest < keep:
            return False
        self.g4_late_walk_on = True
        self.trace.append({'kind': 'd6', 'fix': 'G4-late-walk', 'rounds': self.trails, 'round_s': round(self.g4_round_s), 'rest': round(rest), 'items': blocked})
        return True

    @_soft(True)
    def g4_go(self) -> bool:
        if not G4_ON:
            return True
        if not self.g4_go_time():
            return False
        if not self.g4_early or self.g4_early_room() > 0:
            return True
        if self.step != self.g4_round_mark:
            self.g4_round_mark = self.step
            return True
        self.trace.append({'kind': 'd6', 'fix': '#165', 'act': 'early_stop', 'left': self.left()})
        return False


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

    def _g5_init(self) -> None:
        self.g5_ghosts: dict[tuple[Any, ...], bool] = {}
        self.g5_ghost_said: set[str] = set()
        self.g5_note_needs: set[str] = set()
        self.g5_price_note = False
        self.g5_paid: dict[str, float] = {}
        self.g5_twin_done: set[str] = set()
        self.g5_twin_looks = 0
        self.g5_shape_tried = False
        self.g5_swap_read: set[str] = set()
        self.g5_in_swap = False
        self.g5_last_good: list[str] = []
        self.g5_fresh: list[str] = []
        self.g5_swap_note = ''
        self.g5_wrapped: dict[str, int] = {}
        self.g5_sold_notes: set[str] = set()
        self.g5_cart_before: list[str] = []
        self.g5_cart_drops = 0
        self.g5_cap_known: dict[tuple[Any, ...], str] = {}
        self.g5_cap_free: set[tuple[Any, ...]] = set()
        self.g5_cap_tried: set[tuple[Any, ...]] = set()
        self.g5_cap_resends = 0
        self.g5_cap_said = ''
        self.g5_read_calls: list[tuple[str, str]] = []

    @staticmethod
    def g5_cut(value: str, limit: int) -> str:
        if limit <= 0 or len(value) <= limit:
            return value[:max(0, limit)]
        head = value[:limit]
        if value[limit].isspace() or head[-1:].isspace():
            return head.rstrip() or head
        cut = head.rsplit(None, 1)[0].rstrip() if re.search('\\s', head.strip()) else ''
        return cut or head

    @staticmethod
    def g5_roots(text: Any) -> set[str]:
        return _roots(re.sub('[^A-Za-z0-9]+', ' ', str(text or '')))

    def g5_record_roots(self, record: Any) -> set[str]:
        parts: list[str] = []

        def walk(node: Any, depth: int) -> None:
            if depth > 4:
                return
            if isinstance(node, dict):
                for key, value in node.items():
                    parts.append(str(key))
                    walk(value, depth + 1)
            elif isinstance(node, list):
                for value in node:
                    walk(value, depth + 1)
            elif isinstance(node, (str, int, float)) and not isinstance(node, bool):
                parts.append(str(node))
        walk(record, 0)
        return self.g5_roots(' '.join(parts))

    @_soft(None)
    def g5_unwrap(self, name: str, observation: Any) -> Any:
        if not G5_ON or not isinstance(observation, dict) or self.ident(observation):
            return None

        def listed(node: Any) -> bool:
            return isinstance(node, dict) and any((isinstance(v, list) and len(v) >= 2 and all((isinstance(r, dict) for r in v)) for v in node.values()))
        if listed(observation):
            return None
        inner = [v for v in observation.values() if listed(v)]
        if len(inner) != 1:
            return None
        self.g5_wrapped[name] = self.g5_wrapped.get(name, 0) + 1
        if self.g5_wrapped[name] == 1:
            self.trace.append({'kind': 'd6', 'fix': '#147', 'tool': name, 'keys': [str(k)[:30] for k in observation][:4]})
        return inner[0]

    @_soft(None)
    def g5_learn_price(self, name: str, observation: Any, ending: bool) -> None:
        if not G5_ON or ending or self.price_key or self.g5_shape_tried or name in self.shapes or self.rushed():
            return
        if name in {tool for job, tool in self.roles.items() if job != 'search'}:
            return
        inner = self.g5_unwrap(name, observation) or observation
        if not isinstance(inner, dict) or not any((isinstance(v, list) and len(v) >= 2 and all((isinstance(r, dict) for r in v)) for v in inner.values())):
            return
        if len(self.records_in(inner)) < 2:
            return
        self.g5_shape_tried = True
        shape = self.read_shape(name, inner) or {}
        self.trace.append({'kind': 'd6', 'fix': '#158', 'part': 1, 'tool': name, 'price': shape.get('price'), 'stock': shape.get('stock')})

    @_soft(False)
    def g5_ghost(self, number: int, need: str) -> bool:
        if not G5_ON:
            return False
        item = self.items[number - 1]
        if need not in item.told or need in item.musts or need in self.g5_note_needs:
            return False
        key = (number, need, len(self.rows), len(self.full), len(self.read_calls))
        if key not in self.g5_ghosts:
            self.g5_ghosts[key] = bool(self.g5_ghost_check(number, need))
            if self.g5_ghosts[key] and need not in self.g5_ghost_said:
                self.g5_ghost_said.add(need)
                self.trace.append({'kind': 'd6', 'fix': '#145', 'rule': 1, 'item': number, 'need': need[:80]})
        return self.g5_ghosts[key]

    @_soft(False)
    def g5_ghost_check(self, number: int, need: str) -> bool:
        if need in [m for _, m in self.refs] or need in [str(x) for x in _items(self.brief.get('lookups'))]:
            return False
        prop, _, value = need.partition(':')
        value = value.strip()
        words = re.findall('[a-z0-9]+', value.lower())
        if not prop.strip() or not words or len(words) > G5_GHOST_WORDS or re.search(CHEAP_LIMIT, value.lower()) or re.search(OPEN_NOT, value, re.I):
            return False
        wanted = self.g5_roots(value)
        if not wanted or self.records_of_item(number) < G5_GHOST_READ:
            return False
        item = self.items[number - 1]
        cat_key = self.category_key()
        own = self.g5_roots(item.name) | self.g5_roots(item.shelf or '')
        if cat_key:
            own |= {w for row in self.rows.values() for label in [str(row.get(cat_key) or '')] if label and self.owns(item, label) for w in self.g5_roots(label)}
        tools = {self.roles.get('search'), (self.value_template() or ('',))[0]} - {None, ''}
        empty = worked = False
        for mark, (name, args) in list(self.read_args.items()):
            if name not in tools:
                continue
            if self.records_in(self.read_calls.get(mark)):
                worked = True
                continue
            props = (self.schemas.get(name) or {}).get('properties') or {}
            said = self.g5_roots(' '.join((v for k, v in args.items() if isinstance(v, str) and 'enum' not in (props.get(k) or {}))))
            if said and wanted <= said and said - wanted <= own:
                empty = True
        if not (empty and worked):
            return False
        for record in list(self.rows.values()) + list(self.full.values()):
            if wanted <= self.g5_roots(' '.join(_strings(record))):
                return False
        return True

    @_soft('')
    def g5_ghost_tail(self, number: int, item: Any) -> str:
        ghosts = [m for m in item.told if m not in item.dropped and self.g5_ghost(number, m)]
        if not ghosts:
            return ''
        return '; said by the shopper, but no listing in this store carries it (a search for it alone found nothing), so it rules no listing out and only breaks ties: ' + '; '.join(ghosts)

    @_soft(None)
    def g5_note_seen(self, got: Any, lines: list[str] | None=None) -> None:
        if not isinstance(got, dict):
            return
        if got.get('sold_out') is True or _items(got.get('gone')):
            self.g5_sold_notes.update((line for line in lines or [] if isinstance(line, str)))
        for entry in _items(got.get('add')):
            if isinstance(entry, dict) and str(entry.get('need') or '').strip():
                self.g5_note_needs.add(str(entry['need']).strip())
        if got.get('price_moved') is True:
            self.g5_price_note = True

    @_soft('')
    def g5_cut_note(self, name: str, raw: Any, args: dict[str, Any]) -> str:
        sent = raw if isinstance(raw, dict) else _json_obj(raw) if isinstance(raw, str) else None
        props = (self.schemas.get(name) or {}).get('properties') or {}
        notes = []
        for key, value in (sent or {}).items():
            got = args.get(key)
            limit = (props.get(key) or {}).get('maxLength') if isinstance(props.get(key), dict) else None
            if isinstance(value, str) and isinstance(got, str) and isinstance(limit, int) and len(value) > limit and got != value and value.startswith(got):
                rest = value[len(got):].strip()
                notes.append(f'{key} takes at most {limit} characters here, so the store got {got!r} (left out: {rest!r})')
        if not notes:
            return ''
        self.trace.append({'kind': 'd6', 'fix': '#158', 'part': 3, 'tool': name, 'cut': notes[0][:160]})
        return '\n[Cairn] ' + '; '.join(notes[:2]) + '. Put the words that pick out the listing first.'

    @_soft('')
    def g5_cart_drop(self, name: str, args: dict[str, Any], observation: Any) -> str:
        if not G5_ON or name != self.roles.get('cart') or not self.g5_cart_before or len(self.items) < 2 or self.g5_cart_drops >= G5_CART_DROPS:
            return ''
        if not isinstance(observation, (dict, list)) or _failed(observation):
            return ''
        named = {v for v in _strings(args) if v in self.rows}
        if not any((isinstance(v, list) for v in args.values())) or not named or not all((_in_rows(observation, i) for i in named)):
            return ''
        lost = [i for i in self.g5_cart_before if i not in named and not _in_rows(observation, i) and not self.sold_out(i)]
        cat_key = self.category_key()
        if not lost or not named or not cat_key:
            return ''
        mine = {self.owner_of(str((self.rows.get(i) or {}).get(cat_key) or '')) for i in named} - {0}
        other = [i for i in lost if self.owner_of(str((self.rows.get(i) or {}).get(cat_key) or '')) not in mine | {0}]
        if not other:
            return ''
        self.g5_cart_drops += 1
        now = [i for i in self.rows if _in_rows(observation, i)]
        self.trace.append({'kind': 'd6', 'fix': 'G5-cart-drop', 'lost': other[:4], 'now': now[:4]})
        return f"\n[Cairn] This cart tool sets the whole cart: the call above did not list {', '.join(other)}, so the store took them out (the cart now holds {', '.join(now) or 'nothing else'}). To keep a line, send every line you want in the same call."

    @_soft(None)
    def g5_ask_notes(self, tool: str, answer: Any) -> None:
        if not G5_ON or not isinstance(answer, dict) or self.ident(answer):
            return
        replies = [v for v in answer.values() if isinstance(v, str) and v.strip()]
        lines = [t for v in answer.values() if isinstance(v, list) for t in v if isinstance(t, str) and len(t.split()) >= 5 and t not in self.heard]
        if not replies or not lines or not all((isinstance(v, (str, list)) for v in answer.values())):
            return
        meaning = self.take_note(lines)
        self.trace.append({'kind': 'd6', 'fix': 'G5-ask-note', 'note': lines[0][:120], 'meaning': meaning[:160]})
        if meaning:
            self.queued.append(f'(seen on {tool}) {meaning}')

    def g5_cap_arg(self, name: str, args: dict[str, Any]) -> tuple[str, Any] | None:
        if name in {tool for job, tool in self.roles.items() if job != 'search'}:
            return None
        props = (self.schemas.get(name) or {}).get('properties') or {}
        paging = {self.page_args.get(name), (self.shapes.get(name) or {}).get('next_arg')}
        found = [(k, v) for k, v in args.items() if isinstance(props.get(k), dict) and {'integer', 'number'} & set(_kinds(props[k])) and 'enum' not in props[k] and isinstance(v, (int, float)) and not isinstance(v, bool) and k not in paging and not re.search(CAP_NOT, k, re.I) and not re.search(CAP_LOW, _snake(k), re.I)]
        return found[0] if len(found) == 1 else None

    def g5_cap_mode(self, name: str, args: dict[str, Any]) -> tuple[Any, ...]:
        props = (self.schemas.get(name) or {}).get('properties') or {}
        return (name,) + tuple(sorted(((k, v) for k, v in args.items() if isinstance(props.get(k), dict) and isinstance(props[k].get('enum'), list) and isinstance(v, (str, int, float)))))

    def g5_cap_priced(self, name: str, key: str, value: Any, args: dict[str, Any] | None = None) -> bool:
        spec = ((self.schemas.get(name) or {}).get('properties') or {}).get(key) or {}
        if re.search(CAP_PRICED, _snake(key) + ' ' + str(spec.get('description') or ''), re.I):
            return True
        cat_key = self.category_key()
        owners = [n for n in (self.owner_of(v) for v in (args or {}).values() if isinstance(v, str) and v.strip()) if n] if cat_key else []
        ids = [i for i, r in self.rows.items() if self.owner_of(str(r.get(cat_key) or '')) == owners[0]] if owners else list(self.rows)
        prices = [p for p in (self.price_of(i) for i in ids) if p is not None and p > 0]
        return bool(prices) and value >= min(prices)

    def g5_cap_floor(self) -> float | None:
        budget = self.budget if isinstance(self.budget, (int, float)) and not isinstance(self.budget, bool) and self.budget > 0 else None
        if budget is not None:
            return G5_CAP_SHARE * budget / (1 if self.brief.get('budget_scope') == 'each' else max(1, len(self.items)))
        prices = [p for p in (self.price_of(i) for i in self.rows) if p is not None and p > 0]
        return 0.5 * min(prices) if prices else None

    def g5_cap_value(self, name: str, key: str) -> Any:
        budget = self.budget if isinstance(self.budget, (int, float)) and not isinstance(self.budget, bool) and self.budget > 0 else None
        if budget is None:
            return None
        spec = ((self.schemas.get(name) or {}).get('properties') or {}).get(key) or {}
        return int(-(-budget // 1)) if 'integer' in _kinds(spec) and 'number' not in _kinds(spec) else budget

    @_soft(None)
    def g5_cap_fix(self, name: str, args: dict[str, Any], ending: bool) -> dict[str, Any] | None:
        if not G5_ON or ending:
            return None
        found = self.g5_cap_arg(name, args)
        floor = self.g5_cap_floor()
        mode = self.g5_cap_mode(name, args)
        if not found or floor is None or self.g5_cap_known.get(mode) != found[0] or found[1] >= floor or self.g5_cap_priced(name, found[0], found[1], args):
            return None
        value = self.g5_cap_value(name, found[0])
        call = {k: v for k, v in args.items() if k != found[0]}
        if value is not None:
            call[found[0]] = value
        self.g5_cap_said += f"\n[Cairn] Sent {found[0]}={_dump(value) if value is not None else '(none)'} instead of {_dump(found[1])}: this store reads {found[0]} as a price cap in this search, so {_dump(found[1])} would hide every listing that costs more."
        self.trace.append({'kind': 'd6', 'fix': 'G5-cap-fix', 'tool': name, 'arg': found[0], 'sent': found[1], 'used': value})
        return call

    @_soft('')
    def g5_cap_misread(self, name: str, args: dict[str, Any], observation: Any, ending: bool) -> str:
        said, self.g5_cap_said = (self.g5_cap_said, '')
        if not G5_ON or ending or self.finished:
            return said
        found = self.g5_cap_arg(name, args)
        floor = self.g5_cap_floor()
        if not found or floor is None or not isinstance(observation, (dict, list)) or _failed(observation):
            return said
        key, value = found
        mode = self.g5_cap_mode(name, args)
        prices = [p for p in (self.price_of(i) for i, _ in self.records_in(observation)) if p is not None]
        if any((p > value for p in prices)):
            self.g5_cap_free.add(mode + (key,))
            return said
        if value >= floor or self.g5_cap_priced(name, key, value, args) or mode + (key,) in self.g5_cap_free or mode + (key,) in self.g5_cap_tried or (self.records_in(observation) and not prices):
            return said
        if self.g5_cap_resends >= G5_CAP_RESENDS or self.left() - self.tail() <= G5_CAP_KEEP or self.rushed():
            return said
        self.g5_cap_tried.add(mode + (key,))
        cap = self.g5_cap_value(name, key)
        call = {k: v for k, v in args.items() if k != key}
        if cap is not None:
            call[key] = cap
        faults: list[str] = []
        call = _shape(call, self.schemas.get(name), 'args', faults)
        if faults:
            return said
        mark = self.call_mark(name, call)
        if mark in self.read_calls:
            seen = self.read_calls[mark]
        else:
            reply = self.act(name, call)
            if reply is None:
                return said
            self.g5_cap_resends += 1
            seen = reply.get('observation')
            self.observe(name, seen)
            self.read_cache[name + _dump(call)] = (self.version, self.step, self.show(seen))
        rows = self.records_in(seen)
        if rows:
            self.g5_cap_known[mode] = key
            self.searched = (self.searched + [dict(call)])[-8:]
        self.trace.append({'kind': 'd6', 'fix': 'G5-cap-misread', 'tool': name, 'arg': key, 'sent': value, 'used': cap, 'rows': len(rows)})
        if not rows:
            return said
        return said + f"\n[Cairn] This store reads {key} as a price cap in this search (it leaves out every listing above it), not as a row count, so {key}={_dump(value)} hid the listings. Cairn ran the same search with {key}={_dump(cap) if cap is not None else '(none)'} (one step):\n" + self.show(seen)

    @_soft('')
    def g5_show(self, name: str, observation: Any) -> str:
        if not G5_ON or name not in self.page_tools() or not isinstance(observation, dict) or self.ident(observation):
            return ''
        records = [(k, v) for k, v in observation.items() if isinstance(v, dict) and self.ident(v, False, 1)]
        rest = [v for v in observation.values() if not (isinstance(v, dict) and self.ident(v, False, 1))]
        notes = [t for v in rest for t in (v if isinstance(v, list) else [v])]
        if len(records) != 1 or not notes or not all((isinstance(t, str) and t.strip() for t in notes)):
            return ''
        known = self.heard | self.sold_lines | self.g5_sold_notes
        if not all((t in known for t in notes)) or not all((t in self.sold_lines or t in self.g5_sold_notes for t in notes)):
            return ''
        ident = self.ident(records[0][1], False, 1) or ''
        sold = [i for i, _ in sorted(self.gone.items(), key=lambda kv: -kv[1]) if i != ident]
        if not sold or ident in self.gone or ident in self.unavailable:
            return ''
        record = records[0][1]
        value = record.get(self.stock_key) if self.stock_key else None
        stocked = value is True or (isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0) or (isinstance(value, str) and bool(value.strip()) and not re.search(STOCK_OUT, value.strip(), re.I))
        self.trace.append({'kind': 'd6', 'fix': 'G5-old-note', 'id': ident, 'sold': sold[:2], 'stocked': stocked})
        line = f"\n[Cairn] The store repeated its earlier sell-out note next to this listing; that note is about the sold-out line {', '.join(sold[:2])}, not about {ident}."
        if stocked:
            line += f" {ident}'s own record shows its stock as available ({self.stock_key}: {_dump(value)})."
        return self.show(record) + line

    def g5_twin_agrees(self, line: str, ident: str, number: int) -> bool:
        a = _fact_block(self.full.get(line) or {}) or {}
        b = _fact_block(self.full.get(ident) or {}) or {}
        if not a or not b:
            return True
        for owner, need in self.needs_now():
            if owner != number or ':' not in need:
                continue
            prop, _, value = need.partition(':')
            mine = sorted((' '.join(str(v).lower().split()) for k, v in a.items() if _names(_stem(prop), _stem(k))))
            other = sorted((' '.join(str(v).lower().split()) for k, v in b.items() if _names(_stem(prop), _stem(k))))
            if mine and other and mine != other and not (not re.search(CHEAP_LIMIT, value.lower()) and self.g5_literal(ident, prop.strip(), value.strip())):
                return False
        mine_all, other_all = (self.g5_attrs(line), self.g5_attrs(ident))
        shared = set(mine_all) & set(other_all)
        return sum((1 for k in shared if mine_all[k] != other_all[k])) * 2 <= len(shared)

    def g5_sold_twins(self, lost: list[str], number: int, label: str) -> list[str]:
        title = self.g5_title_key()
        if not title:
            return []
        cart = self.cart_ids()
        out: list[tuple[float, str]] = []
        for line in lost:
            name = ' '.join(str((self.rows.get(line) or {}).get(title) or '').lower().split())
            paid = self.price_of(line)
            if not name:
                continue
            for ident, row in self.rows.items():
                if ident in lost or ident in self.gone or ident in cart or ident in [i for _, i in out] or not self.buyable(ident):
                    continue
                if ' '.join(str(row.get(title) or '').lower().split()) != name or not self.g5_of_kind(ident, number, label):
                    continue
                price = self.price_of(ident)
                if self.brief.get('pick') == 'cheapest' and (price is None or paid is None or price > paid):
                    continue
                if not self.g5_twin_agrees(line, ident, number):
                    continue
                out.append((price if price is not None else float('inf'), ident))
        return [i for _, i in sorted(out)]

    def g5_swap_pool(self) -> list[str]:
        order = list(reversed(self.seen_order))
        if self.g5_in_swap and self.g5_fresh:
            first = [i for i in self.g5_fresh if i in self.rows]
            order = first + [i for i in order if i not in first]
        return order

    @_soft('')
    def g5_swap_said(self) -> str:
        note, self.g5_swap_note = (self.g5_swap_note, '')
        return note

    def g5_lost_kind(self, lost: list[str]) -> tuple[int, str]:
        cat_key = self.category_key()
        for ident in lost:
            label = str((self.rows.get(ident) or self.full.get(ident) or {}).get(cat_key) or '').strip() if cat_key else ''
            number = self.owner_of(label) if label else 0
            if not number and len(self.items) == 1:
                number = 1
            if number:
                return (number, label)
        return (0, '')

    def g5_of_kind(self, ident: str, number: int, label: str) -> bool:
        cat_key = self.category_key()
        if not cat_key:
            return True
        mine = str((self.rows.get(ident) or self.full.get(ident) or {}).get(cat_key) or '')
        return _words(mine) == _words(label) if label else self.owns(self.items[number - 1], mine)

    def g5_swap_reqs(self, number: int, label: str) -> list[dict[str, Any]]:
        pointers = [m for _, m in self.refs]
        same = [i for i in self.full if self.g5_of_kind(i, number, label)]
        out = []
        for owner, need in self.needs_now():
            if owner != number or need in pointers or self.described(number, need):
                continue
            prop, _, value = need.partition(':')
            prop, value = (prop.strip(), value.strip())
            if not prop or not value:
                continue
            word = not re.search(CHEAP_LIMIT, value.lower()) and not re.search(OPEN_NOT, value, re.I) and bool(self.g5_roots(value))
            holders = {i for i in same if any((_names(_stem(prop), _stem(k)) for k in _fact_block(self.full.get(i) or {}) or {}))}
            if word or holders:
                out.append({'need': need, 'prop': prop, 'value': value, 'word': word, 'holders': holders})
        return out

    def g5_literal(self, ident: str, prop: str, value: str) -> bool:
        record = self.full.get(ident)
        if not record or any((_same_prop(prop, p) for p, _ in self.overrides(ident))):
            return False
        wanted = self.g5_roots(value)
        block = _fact_block(record) or {}
        keys = [k for k in block if _names(_stem(prop), _stem(k))]
        if keys:
            return any((wanted <= self.g5_roots(block[k]) for k in keys))
        return bool(wanted) and wanted <= self.g5_roots(' '.join(_strings(record)))

    def g5_tiers(self, ranked: list[str], reqs: list[dict[str, Any]]) -> tuple[set[str], set[str], set[str]]:
        proven: set[str] = set()
        fair: set[str] = set()
        silent: set[str] = set()
        for ident in ranked:
            block = _fact_block(self.full.get(ident) or {}) or {}
            text = self.g5_record_roots(self.full.get(ident) or self.rows.get(ident) or {})
            whole, quiet = (True, False)
            for req in reqs:
                if req['word'] and not self.g5_literal(ident, req['prop'], req['value']):
                    whole = False
                if not req['holders'] - {ident} or any((_names(_stem(req['prop']), _stem(k)) for k in block)):
                    continue
                whole = False
                if not (self.g5_roots(req['prop']) <= text or (req['word'] and self.g5_roots(req['value']) <= text)):
                    quiet = True
            (silent if quiet else proven if whole else fair).add(ident)
        return (proven, fair, silent)

    def g5_order(self, ranked: list[str], proven: set[str], fair: set[str]) -> list[str]:
        if self.brief.get('pick') == 'cheapest':
            return [i for i in ranked if i in proven or i in fair]
        return [i for i in ranked if i in proven] + [i for i in ranked if i in fair and i not in proven]

    @_soft(None)
    def g5_swaps(self, lost: list[str], ranked: list[str]) -> list[str] | None:
        if not G5_ON:
            return None
        number, label = self.g5_lost_kind(lost)
        reqs = self.g5_swap_reqs(number, label) if number else []
        if not reqs:
            return None
        proven, fair, silent = self.g5_tiers(ranked, reqs)
        good = self.g5_order(ranked, proven, fair)
        if self.g5_in_swap:
            self.g5_last_good = good
            return good or ranked
        key = '|'.join(sorted(lost))
        read: dict[str, Any] = {}
        words = [r for r in reqs if r['word']]
        unsaid = bool(words) and not any((all((self.g5_literal(i, r['prop'], r['value']) for r in words)) for i in ranked))
        twins = self.g5_sold_twins(lost, number, label)
        unread = [i for i in twins if i not in self.full]
        if (not good or unsaid or unread) and key not in self.g5_swap_read:
            self.g5_swap_read.add(key)
            read = self.g5_read_more(lost, number, label, ranked, words if unsaid else [], not good, unread)
        picks = good or ranked
        if read.get('opened') and (not good or unsaid):
            self.g5_in_swap = True
            self.g5_last_good = []
            try:
                again = self.replacements(lost)
            finally:
                self.g5_in_swap = False
                self.g5_fresh = []
            picks = self.g5_last_good or good or again or ranked
        self.g5_fresh = []
        picks = self.g5_twins_first(lost, number, label, reqs, picks)
        same = [i for i in picks[:4] if i in twins]
        alike = f" {same[0]} is sold under the sold-out line's own title; its page: {self.page_text(same[0], self.full[same[0]])}." if same else ''
        if read:
            calls = '; '.join((label for label, _ in self.g5_read_calls[:4]))
            seen = ''.join((f'\n{label}: {shown}' for label, shown in self.g5_read_calls[:4])) if not picks else ''
            note = f" Cairn read more listings of that kind itself ({read['pages']} more page(s), {read['searches']} search(es) for the required values, {read['opened']} listing(s) opened" + (f': {calls}' if calls else '') + ')' + (' and kept the replacements whose own records state the requirements.' if picks else '; none of the listings it opened appears to fit. What those calls showed (no need to repeat them):' + seen + '\n') + alike
            proof = self.evidence([self.full[i] for i in picks[:4] if i in self.full])
            self.g5_swap_note = note + (' ' + proof if proof else '')
        if not read and picks[:4] != ranked[:4]:
            proof = self.evidence([self.full[i] for i in picks[:4] if i in self.full])
            self.g5_swap_note = ' Cairn put first the listings whose own records state the requirements.' + alike + (' ' + proof if proof else '')
        if read or picks[:4] != ranked[:4]:
            self.trace.append({'kind': 'd6', 'fix': '#151/#145', 'lost': lost, 'reqs': [r['need'][:40] for r in reqs][:4], 'silent': sorted(silent)[:4], 'twins': twins[:3], 'read': read, 'before': ranked[:4], 'after': picks[:4]})
        return picks

    def g5_twins_first(self, lost: list[str], number: int, label: str, reqs: list[dict[str, Any]], picks: list[str]) -> list[str]:
        twins = [i for i in self.g5_sold_twins(lost, number, label) if i in self.full]
        proven, fair, _ = self.g5_tiers(twins, reqs)
        first = [i for i in twins if i in proven or i in fair]
        if not first:
            return picks
        merged = first + [i for i in picks if i not in first]
        if self.brief.get('pick') == 'cheapest':
            merged.sort(key=lambda i: (self.price_of(i) if self.price_of(i) is not None else float('inf'), i not in first))
        return merged

    def g5_read_more(self, lost: list[str], number: int, label: str, ranked: list[str], words: list[dict[str, Any]], silent: bool, first: list[str] | None=None) -> dict[str, Any]:
        if self.left() - self.tail() <= G5_SWAP_ROOM or self.clock() > HUNT_BY or self.rushed() or self.finished or not self.judges():
            return {}
        before = set(self.full)
        self.g5_read_calls = []
        listed: list[str] = []
        searches = pages = 0
        if words:
            searches, listed = self.g5_value_hunt(number, label, words)
        if silent and not [i for i in listed if i not in self.full and self.g5_of_kind(i, number, label)]:
            pages, found = self.g5_lost_pages(lost)
            listed += found
        cap = HUNT_FIT_OPENS if self.compare_facts() is True and self.compare_target() else G5_SWAP_SINGLE
        pool = self.g5_open_pool(number, label, lost, ranked, listed, words) if words or silent else []
        picks = list(dict.fromkeys((first or []) + pool))[:cap]
        if picks and self.left() - self.tail() > G5_SWAP_KEEP and not self.finished:
            self.fill_facts(picks, self.tail() + G5_SWAP_KEEP)
        opened = [i for i in self.full if i not in before]
        self.g5_fresh = opened
        return {'pages': pages, 'searches': searches, 'opened': len(opened)} if opened or pages or searches else {}

    def g5_value_hunt(self, number: int, label: str, words: list[dict[str, Any]]) -> tuple[int, list[str]]:
        plan = self.value_template()
        if not plan:
            return (0, [])
        tool, base, field = plan
        noun, _ = self.hunt_words(number)
        values = [r['value'] for r in words]
        tries = [' '.join(values + [noun]).strip(), ' '.join(values)] if noun else [' '.join(values)]
        spent = 0
        listed: list[str] = []
        for query in dict.fromkeys(tries):
            if self.left() - self.tail() < VALUE_KEEP + 3 or self.finished or self.rushed():
                break
            faults: list[str] = []
            args = _shape({**base, field: query}, self.schemas.get(tool), 'args', faults)
            if faults:
                break
            mark = self.call_mark(tool, args)
            if mark in self.read_calls:
                seen = self.read_calls[mark]
            else:
                reply = self.act(tool, args)
                spent += 1
                if reply is None:
                    break
                seen = reply.get('observation')
                self.observe(tool, seen)
                shown = self.show(seen)
                self.read_cache[tool + _dump(args)] = (self.version, self.step, shown)
                self.g5_read_calls.append((f'{tool} {field}={_dump(query)}', shown))
            rows = [i for i, _ in self.records_in(seen)]
            listed += rows
            if [i for i in rows if self.g5_of_kind(i, number, label)]:
                break
        return (spent, listed)

    def g5_next_page(self, tool: str, seen: Any) -> tuple[str, Any] | None:
        inner = self.g5_unwrap(tool, seen) or seen
        if not isinstance(inner, dict):
            return None
        shape = self.read_shape(tool, inner)
        if not shape or not shape.get('next') or not isinstance(inner.get(shape.get('rows')), list):
            return None
        value = inner.get(shape['next'])
        if value is None or isinstance(value, bool) or not isinstance(value, (str, int)) or value == '':
            return None
        arg = shape.get('next_arg') or self.page_args.get(tool) or (self.g5_lone_int(tool) if isinstance(value, int) else None)
        return (arg, value) if arg else None

    def g5_lone_int(self, name: str) -> str | None:
        props = (self.schemas.get(name) or {}).get('properties') or {}
        whole = [k for k, spec in props.items() if isinstance(spec, dict) and 'integer' in _kinds(spec)]
        if len(whole) != 1 or any((re.search(mark, _snake(whole[0]), re.I) for mark in (CAP_ARG, CAP_PRICED, G5_NOT_PAGE))):
            return None
        return whole[0]

    @_soft(None)
    def g5_page_arg(self, name: str, observation: Any, shape: dict[str, Any]) -> str | None:
        if not G5_ON or not G5_PAGE_ARG or not shape.get('next') or not isinstance(observation, dict):
            return None
        value = observation.get(shape['next'])
        if isinstance(value, bool) or (isinstance(value, str) and not value.strip().isdigit()) or isinstance(value, (dict, list, float)):
            return None
        arg = self.page_args.get(name) or self.g5_lone_int(name)
        if arg:
            self.trace.append({'kind': 'd6', 'fix': 'G5-page-arg', 'tool': name, 'arg': arg})
        return arg

    def g5_lost_pages(self, lost: list[str]) -> tuple[int, list[str]]:
        spent = 0
        listed: list[str] = []
        for mark, (tool, args) in list(self.read_args.items()):
            if spent >= G5_SWAP_PAGES or self.finished:
                break
            seen = self.read_calls.get(mark)
            if not any((i in lost for i, _ in self.records_in(seen))):
                continue
            call, walked = (dict(args), {mark})
            while spent < G5_SWAP_PAGES and not self.finished:
                if self.left() - self.tail() <= G5_SWAP_ROOM or self.rushed():
                    return (spent, listed)
                step = self.g5_next_page(tool, seen)
                if not step:
                    break
                faults: list[str] = []
                call = _shape({**call, step[0]: step[1]}, self.schemas.get(tool), 'args', faults)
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
                    return (spent, listed)
                seen = reply.get('observation')
                self.observe(tool, seen)
                shown = self.show(seen)
                self.read_cache[tool + _dump(call)] = (self.version, self.step, shown)
                self.g5_read_calls.append((f'{tool} {step[0]}={_dump(step[1])}', shown))
                listed += [i for i, _ in self.records_in(seen)]
        return (spent, listed)

    def g5_open_pool(self, number: int, label: str, lost: list[str], ranked: list[str], listed: list[str], words: list[dict[str, Any]]) -> list[str]:
        cap = self.budget if isinstance(self.budget, (int, float)) and not isinstance(self.budget, bool) else None
        cart = self.cart_ids()

        def ok(i: str) -> bool:
            price = self.price_of(i)
            return i in self.rows and i not in self.full and i not in lost and i not in self.gone and i not in cart and self.buyable(i) and self.g5_of_kind(i, number, label) and (cap is None or price is None or price <= cap)
        wanted: set[str] = set()
        for req in words:
            wanted |= self.g5_roots(req['value'])
        cheapest = self.brief.get('pick') == 'cheapest'

        def score(i: str) -> tuple[int, float]:
            price = self.price_of(i)
            return (-len(wanted & self.g5_record_roots(self.rows.get(i) or {})), price if cheapest and price is not None else 0.0)
        named = [i for i in ranked if ok(i)]
        fresh = sorted([i for i in dict.fromkeys(listed) if ok(i) and i not in named], key=score)
        older = sorted([i for i in reversed(self.seen_order) if ok(i) and i not in named and i not in fresh], key=score)
        return list(dict.fromkeys(named + fresh + older))

    @_soft(None)
    def g5_snap(self, ending: bool, name: str = '') -> None:
        self.g5_cart_before = self.cart_ids() if name and name == self.roles.get('cart') else []
        if ending:
            self.g5_price_note = False
            self.g5_paid = {i: p for i in self.cart_ids() for p in [self.price_of(i)] if p is not None}

    def g5_title_key(self) -> str | None:
        found = self.title_key()
        if found:
            return found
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
        kept = [(slot[2] / slot[1], key) for key, slot in totals.items() if slot[1] * 5 >= len(self.rows) * 4 and slot[0] >= slot[1] * 2 and len(slot[3]) >= 2]
        return min(kept)[1] if kept else None

    def g5_attrs(self, ident: str) -> dict[str, str]:
        return {_words(k): ' '.join(str(v).lower().split()) for k, v in (_fact_block(self.full.get(ident) or {}) or {}).items()}

    def g5_twins(self, line: str, title: str, name: str, now: float) -> list[str]:
        cat_key = self.category_key()
        kind = str((self.rows.get(line) or {}).get(cat_key) or '').strip().lower() if cat_key else ''
        key = ' '.join(name.lower().split())
        mine = self.g5_attrs(line)
        cart = self.cart_ids()
        out: list[tuple[float, str]] = []
        for ident, row in self.rows.items():
            if ident == line or ident in cart or not self.buyable(ident) or ' '.join(str(row.get(title) or '').lower().split()) != key:
                continue
            if cat_key and str(row.get(cat_key) or '').strip().lower() != kind:
                continue
            price = self.price_of(ident)
            if price is None or price >= now:
                continue
            if mine and self.g5_attrs(ident) and not self.g5_twin_agrees(line, ident, self.g5_lost_kind([line])[0] or 1):
                continue
            out.append((price, ident))
        return [i for _, i in sorted(out)]

    @_soft('')
    def g5_twin_check(self, name: str, args: dict[str, Any], reply: Any) -> str:
        if not G5_ON or not self.g5_price_note or not isinstance(reply, dict) or reply.get('finished') or self.finished:
            return ''
        if not (self.is_buy(name, args) or self.is_refuse(name, args)):
            return ''
        self.g5_price_note = False
        tool = self.offer_tool()
        target = self.single_target(tool)
        title = self.g5_title_key()
        lines = [i for i in self.cart_ids() if not self.sold_out(i) and i not in self.g5_twin_done]
        if not lines or not self.price_key or not title or not tool or not target or self.g5_twin_looks >= G5_TWIN_LOOKS:
            return ''
        self.g5_twin_looks += 1
        found = []
        for line in lines:
            if self.left() <= self.tail() + G5_TWIN_KEEP or self.rushed() or self.finished:
                break
            self.g5_twin_done.add(line)
            note = self.g5_twin_line(line, title, tool, target)
            if note:
                found.append(note)
        if not found:
            return ''
        return '\n[Cairn] After the price note Cairn re-read the cart: ' + ' '.join(found) + " Swap a line for the cheapest of its other listings when that record meets every requirement (take the line out and add that listing at the requested quantity, the cart tool's own way), then check out."

    def g5_twin_line(self, line: str, title: str, tool: str, target: str) -> str:
        was = self.g5_paid.get(line)
        was = self.price_of(line) if was is None else was
        name = str((self.rows.get(line) or {}).get(title) or '').strip()
        if was is None or not name:
            return ''
        faults: list[str] = []
        call = _shape({target: line}, self.schemas.get(tool), 'args', faults)
        if faults:
            return ''
        reply = self.act(tool, call)
        if reply is None:
            return ''
        self.offer_seen[line] = self.step
        self.observe(tool, reply.get('observation'))
        now = self.price_of(line)
        info: dict[str, Any] = {'kind': 'd6', 'fix': '#156', 'line': line, 'was': was, 'now': now}
        if now is None or now <= was or self.sold_out(line):
            self.trace.append({**info, 'twins': 'no rise'})
            return ''
        self.version += 1
        twins = self.g5_twins(line, title, name, now)
        plan = self.value_template()
        if not twins and plan and self.left() > self.tail() + G5_TWIN_KEEP and not self.finished:
            stool, base, field = plan
            faults = []
            sargs = _shape({**base, field: ' '.join(name.split()[:G5_TWIN_WORDS])}, self.schemas.get(stool), 'args', faults)
            if not faults and self.call_mark(stool, sargs) not in self.read_calls:
                info['query'] = str(sargs.get(field))[:80]
                found = self.act(stool, sargs)
                if found is not None:
                    self.observe(stool, found.get('observation'))
                    twins = self.g5_twins(line, title, name, now)
        if twins and twins[0] not in self.full and self.left() > self.tail() + G5_TWIN_KEEP and not self.finished:
            self.fill_facts(twins[:1], self.tail() + G5_TWIN_KEEP)
            twins = self.g5_twins(line, title, name, now)
        self.trace.append({**info, 'twins': twins[:3]})
        if not twins:
            return ''
        listed = ', '.join((f'{i} at {self.price_of(i):g}' for i in twins[:3]))
        shown = f' Its record: {self.page_text(twins[0], self.full[twins[0]])}.' if twins[0] in self.full else ''
        return f'{line} now costs {now:g} (was {was:g}). The same product (same title' + (', same attributes' if twins[0] in self.full and self.g5_attrs(line) else '') + f') is also sold as {listed}.' + shown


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
G6_WORD_NOTE = ' A value that names the same thing in other words (another name, unit or spelling for it) meets a requirement: reject a listing named above only when its value is a different thing.'
G6_SECOND = 'A shopping agent\'s checkout check named another listing as a better pick for one line of the cart, and the agent kept its own pick. Judge only that listing\'s record against the requirements for the item it would fill, with these reading rules: ' + READING + '\nA value that names the same thing in other words (another name, unit, spelling or a standard equivalent of it) meets a requirement. The listing fails only when a value is a different thing, is missing where a requirement needs it, or is outside a limit. Judge by the own attribute of the record for each property: a word in the title or description does not meet a requirement when the attribute for that property states a different value. Return ONE JSON object and nothing else: {"fits": true or false, "reason": "at most 25 words"}'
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
G6_SWAP_HOLD = ("Not run (no step used): taking this off would leave a requested item without a cart line, and the {left} "
                "steps left cannot add another line and still check out. The cart stays as it is: send the checkout now.")
G6_EXTRA_HOLD = ("Not run (no step used): this would put a second line in the cart for an item that already has one, and "
                 "the {left} steps left cannot take the old line off and still check out. The cart stays as it is: send the checkout now.")
G6_SWAP_REST = ("Not run (no step used): the line this would replace was kept (see above), so the cart stays as it is; "
                "send the checkout now.")
G6_REACT = True
G6_REACT_STEPS = 60
G6_REACT_HOLD = ("Not run (no step used): the cart has a line for every item and {left} steps are left, so check out now. "
                 "The store may refuse a first checkout with a notice (a new price, a dropped or changed requirement); "
                 "the steps kept now let you change a line and check out again.")
G6_WASTE = True
G6_WASTE_GONE = ("Not run (no step used): {ident} is not in the cart, so there is nothing to take off (a cart change Cairn "
                 "made may have done it already).")
G6_WASTE_FULL = ("Not run (no step used): {ident} is already in the cart at {have} unit(s), the quantity the request asks "
                 "for; adding it again would order too many.")
G6_WASTE_ROOM = (" {left} steps are left: room for one search for a cheaper fit under the requirements now in force, "
                 "a line change and the checkout.")
G6_EXTRA = True
G6_KEEP_CHEAP = True
G6_DEARER = ("Not run (no step used): {ident} at {price:g} costs more than the cart's {line} at {have:g}, which shows every "
             "requirement now in force; the pick is the cheapest, so keep {line} (swap only for a cheaper listing, or when "
             "a requirement rules {line} out; then send the call again).")
G6_CODE_WORD = r'^\d{1,2}[a-z]{1,2}$'
G6_VALUE_KEY_MIN = 2
G6_REACT_GAP = True
G6_REACT_GAP_HOLD = ("Not run (no step used): {left} steps are left and this turn's cart call gives {missing} {its} first "
                     "cart line; reads now would leave no room to answer a refused first checkout. Check out right after the cart "
                     "change: the store may refuse a first checkout with a notice (a new price, a dropped or changed requirement), "
                     "and the steps kept now let you change a line and check out again.")
G6_QTY = True
G6_QTY_FIXES = 2
G6_QTY_HOLD = ("Not run (no step used): item {number} ({name}) is ordered at {want} unit(s) - the request never writes a "
               "larger count as a figure next to the item, so a count from its story is not the order - and this would leave "
               "{after} unit(s) of {ident} in the cart. {fix}")


class _G6Endgame:

    def _g6_init(self) -> None:
        self.g6_measured = False
        self.g6_rescued = False
        self.g6_cart_step: dict[str, int] = {}
        self.g6_page_at: dict[str, int] = {}
        self.g6_looked = False
        self.g6_key_marks: set[str] = set()
        self.g6_key_plans: dict[str, list[tuple[str, str, bool]]] = {}
        self.g6_key_swapped = False
        self.g6_hunt_read: list[str] = []
        self.g6_widened: set[str] = set()
        self.g6_lead_orders = 0
        self.g6_held_batch: Any = None
        self.g6_extra_held = False
        self.g6_dearer_marks: set[str] = set()
        self.g6_qty_fixed = 0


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
        found = re.search(G6_FLOOR_BEFORE, text) or re.search(G6_FLOOR_AFTER, text)
        return float(found.group(1)) if found else None

    @staticmethod
    def g6_key(block: dict[str, Any], prop: str) -> str | None:
        want = _spelled(prop)
        if not want or not block:
            return None
        exact = [k for k in block if _spelled(k) == want]
        if exact:
            return exact[0]
        near = [k for k in block if _same_prop(k, prop)]
        if len(near) == 1:
            return near[0]
        inside = [k for k in block if _spelled(k) and (_spelled(k) <= want or want <= _spelled(k))]
        return inside[0] if len(inside) == 1 else None

    def g6_label_of(self, number: int, ident: str, cat_key: str | None) -> bool:
        return not cat_key or self.owns(self.items[number - 1], str((self.rows.get(ident) or {}).get(cat_key) or ''))

    def g6_slice_limit(self, number: int, title: str) -> tuple[str, float, str] | None:
        cat_key = self.category_key()
        pointers = {m for _, m in self.refs}
        opened = [i for i in self.seen_order if i in self.full and self.g6_label_of(number, i, cat_key)]
        best: tuple[int, float, str, str] | None = None
        for n, need in self.needs_now():
            if n != number or ':' not in need or need in pointers:
                continue
            prop, _, value = need.partition(':')
            low = self.g6_floor(value)
            if low is None or not prop.strip():
                continue
            count = 0
            for ident in opened:
                block = _fact_block(self.full[ident]) or {}
                key = self.g6_key(block, prop)
                figure = self.g6_number(block[key]) if key else None
                if figure is not None and self.g6_titled(str((self.rows.get(ident) or {}).get(title) or ''), int(figure)):
                    count += 1
            if count >= G6_SLICE_TITLES and (best is None or (count, low) > (best[0], best[1])):
                best = (count, low, prop.strip(), need)
        return (best[2], best[1], best[3]) if best else None

    def g6_slice_word(self, number: int, field: str) -> str:
        item = self.items[number - 1]
        heads: set[str] = set()
        for text in (item.name, item.shelf or ''):
            if text.split():
                heads |= _roots(text.split()[-1])
        own = _roots(item.name) | _roots(item.shelf or '')
        for tier in (heads, own):
            for args in reversed(self.searched) if tier else []:
                text = args.get(field) if isinstance(args.get(field), str) else ''
                for word in re.findall("[A-Za-z][A-Za-z'-]+", text):
                    if _roots(word) & tier:
                        return word.lower()
        noun, _ = self.hunt_words(number)
        return noun

    def g6_slice_keeps(self, ident: str, number: int, whole: int, title: str, cat_key: str | None) -> bool:
        row = self.rows.get(ident) or {}
        if not self.g6_titled(str(row.get(title) or ''), whole) or not self.buyable(ident) or not self.g6_label_of(number, ident, cat_key):
            return False
        cap = self.budget if isinstance(self.budget, (int, float)) and not isinstance(self.budget, bool) else None
        price = self.price_of(ident)
        return cap is None or (price is not None and price <= cap)

    def g6_ranked(self, kept: dict[int, list[str]], cart: list[str], measure: str) -> list[str]:
        least = self.brief.get('pick') == 'least'
        cat_key = self.category_key()
        pointers = {m for _, m in self.refs}
        out: list[str] = []
        for number, ids in kept.items():
            props: list[str] = []
            for n, need in self.needs_now():
                prop = need.split(':', 1)[0].strip()
                if n == number and prop and prop not in props and need not in pointers:
                    props.append(prop)
            pool = [i for i in ids if i in self.full] + [i for i in cart if i not in ids and self.g6_label_of(number, i, cat_key)]
            scored = []
            for ident in pool:
                block = _fact_block(self.full.get(ident) or {}) or {}
                key = self.g6_key(block, measure)
                figure = self.g6_number(block[key]) if key else None
                scored.append((figure is None, (figure or 0.0) * (1 if least else -1), len(scored), ident, block, key))
            scored.sort(key=lambda s: (s[0], s[1], s[2]))
            lines = []
            for _, _, _, ident, block, key in scored[:G6_REPORT_ROWS]:
                price = self.price_of(ident)
                parts = ['price ' + (f'{price:g}' if price is not None else 'not shown'), measure + ': ' + (str(block[key]) if key else 'not shown')]
                for prop in props:
                    pk = self.g6_key(block, prop)
                    if pk is None or pk != key:
                        parts.append(prop + ': ' + (str(block[pk]) if pk else 'not shown'))
                lines.append(f'{len(lines) + 1}. {ident}' + (' (in the cart)' if ident in cart else '') + ': ' + '; '.join(parts))
            if lines:
                out.append(f'item {number}:\n' + '\n'.join(lines) if len(self.items) > 1 else '\n'.join(lines))
        return out

    @_soft('')
    def g6_measure_hold(self) -> str:
        if not G6_ON or self.g6_measured or self.brief.get('pick') not in ('most', 'least'):
            return ''
        measure = str(self.brief.get('pick_measure') or '').strip()
        if not measure or self.buys:
            return ''
        self.g6_measured = True
        plan = self.value_template()
        title = self.title_key()
        if not plan or not title or self.clock() > HUNT_BY or self.rushed() or self.left() - self.tail() - VALUE_KEEP < G6_SLICE_MIN:
            return ''
        tool, base, field = plan
        cat_key = self.category_key()
        jobs = []
        for number in range(1, len(self.items) + 1):
            limit = self.g6_slice_limit(number, title)
            word = self.g6_slice_word(number, field) if limit else ''
            if limit and word:
                jobs.append((number, limit, word))
        if not jobs:
            return ''
        cart = self.cart_ids()
        had = set(self.full)
        kept: dict[int, list[str]] = {}
        said: list[str] = []
        spent = cached = 0
        for number, (prop, low, need), word in jobs:
            notes = []
            for whole in range(int(low) + 1, int(low) + 1 + G6_SLICES):
                if self.finished or self.left() - self.tail() <= VALUE_KEEP or self.clock() > HUNT_BY + HUNT_GRACE or self.rushed():
                    break
                faults: list[str] = []
                args = _shape({**base, field: f'{word} {whole}'}, self.schemas.get(tool), 'args', faults)
                if faults:
                    break
                seen = self.read_calls.get(self.call_mark(tool, args))
                if seen is None:
                    reply = self.act(tool, args)
                    if reply is None:
                        break
                    spent += 1
                    seen = reply.get('observation')
                    self.observe(tool, seen)
                else:
                    cached += 1
                hits = [i for i, _ in self.records_in(seen) if i not in cart and self.g6_slice_keeps(i, number, whole, title, cat_key)]
                lane = kept.setdefault(number, [])
                lane += [i for i in hits if i not in lane]
                notes.append(f"'{word} {whole}' kept {len(hits)}")
            if notes:
                said.append(f'item {number}, above its {prop} limit ({need.split(":", 1)[1].strip()}): ' + ', '.join(notes))
        fresh = [i for number in kept for i in kept[number] if i not in had]
        read = self.fill_facts(fresh, self.tail() + G6_READ_KEEP) if fresh else []
        report = self.g6_ranked(kept, cart, measure) if any(i in self.full for i in fresh) else []
        self.trace.append({'kind': 'd6', 'fix': '#136', 'slices': [[n, lim[0], lim[1], w] for n, lim, w in jobs], 'searches': spent, 'cached': cached, 'kept': sum((len(v) for v in kept.values())), 'new': len(fresh), 'read': len(read), 'held': bool(report)})
        if not report:
            return ''
        best = 'least' if self.brief.get('pick') == 'least' else 'most'
        text = f'Not run yet. The pick is the {best} {measure}, and one search shows only part of a shelf. Before checking out, Cairn searched the product word with each whole number above a lower limit that the titles carry ({spent} steps; a row is kept when it is buyable, in the item\'s category, within the budget and carries that number in its title):\n' + '\n'.join(said)
        if read:
            text += f"\nCairn read the attributes of the {len(read)} kept listings it had not opened."
        text += f'\nListings ranked by {measure}, {best} first (values from their attributes):\n' + '\n'.join(report)
        return text + f'\nPut the listing that meets every requirement with the {best} {measure} in the cart (replace the current line if it is not that one), then check out.'


    def g6_walk_leads(self, first: str) -> str:
        return (self.g6_walk_checks() if G6_ON else '') or first

    @_soft('')
    def g6_walk_checks(self, skip: tuple[str, ...]=()) -> str:
        fresh: list[str] = []
        seen: list[str] = []
        covered = len([k for k, ids in self.lead_items.items() if any((not self.sold_out(i) for i in ids))])
        if len(self.items) >= 2:
            self.trace.append({'kind': 'd6', 'fix': '#148', 'part': 'walk_skip', 'covered': covered, 'items': len(self.items)})
            return ''
        for lead in list(self.leads):
            if lead in skip or self.sold_out(lead) or self.finished:
                continue
            key = self.check_key([lead])
            if key not in self.checked:
                if len(fresh) >= G6_LEAD_CHECKS or (fresh and (self.model_room() < G6_CHECK_ROOM or not self.judges(SPEND_HARD))):
                    break
                fresh.append(lead)
                self.check_cart([lead], SPEND_HARD)
            seen.append(lead)
            if self.verdicts.get(key) and lead in self.leads:
                if len(seen) > 1:
                    self.trace.append({'kind': 'd6', 'fix': '#148', 'part': 'walk', 'checked': seen, 'confirmed': lead})
                return lead
        if len(seen) > 1:
            self.trace.append({'kind': 'd6', 'fix': '#148', 'part': 'walk', 'checked': seen, 'confirmed': ''})
        return ''

    @_soft(None)
    def g6_lead_pick(self, ids: list[str]) -> str | None:
        first = next((i for i in ids if not self.sold_out(i)), None)
        if G6_ON and self.confirmed and self.confirmed in ids and not self.sold_out(self.confirmed):
            if self.confirmed != first:
                self.trace.append({'kind': 'd6', 'fix': '#148', 'part': 'cart_pick', 'first': first, 'pick': self.confirmed})
            return self.confirmed
        return first

    @_soft('')
    def g6_rescue(self, holding: bool, again: bool) -> str:
        if not G6_ON or self.g6_rescued or holding or self.cart_lines or self.finished or self.broke or self.no_credit:
            return ''
        if not all((self.roles.get(job) for job in ('cart', 'buy', 'refuse'))) or self.left() * 3 <= self.max_steps:
            return ''
        if self.clock() > HUNT_BY or not self.judges(SPEND_HARD):
            return ''
        self.g6_rescued = True
        start = self.step
        self.hunt_fits()
        if not self.asked and self.roles.get('ask') and self.msgs_free() > 0 and self.left() > 8 and self.clock() <= ASK_BY and not self.finished:
            self.interview()
        lead = ''
        if not self.finished and self.model_room() >= G6_CHECK_ROOM:
            self.audit()
            lead = self.g6_walk_checks() if self.leads and self.model_room() >= G6_CHECK_ROOM else ''
        self.trace.append({'kind': 'd6', 'fix': '#148', 'part': 'rescue', 'from': start, 'steps': self.step - start, 'leads': list(self.leads)[:6], 'confirmed': lead})
        if not lead or self.finished:
            return ''
        self.confirmed = lead
        done = self.complete_cart()
        if not self.finished and (self.sold_out(lead) or any((self.sold_out(i) for i in self.cart_ids()))):
            after = self.g6_walk_checks((lead,)) if self.sold_out(lead) else lead
            self.trace.append({'kind': 'd6', 'fix': '#148', 'part': 'rescue_again', 'sold': lead if self.sold_out(lead) else '', 'next': after})
            if after and self.left() >= 2 and not self.finished:
                self.confirmed = after
                self.completed = False
                done = self.complete_cart() or done
        if self.finished or not done or not again or any((self.sold_out(i) for i in self.cart_ids())):
            return ''
        return 'checked out the listing its independent check confirmed, and the store refused: ' + done[-1500:]


    @staticmethod
    def g6_seq(text: Any) -> list[str]:
        out = []
        for word in re.findall('[a-z0-9]+', str(text or '').lower()):
            word = word[:-1] if len(word) > 3 and word.endswith('s') and not word.endswith('ss') else word
            out.append(re.sub('our$', 'or', word))
        return out

    @staticmethod
    def g6_find(seq: list[str], sub: list[str]) -> list[int]:
        size = len(sub)
        return [at for at in range(len(seq) - size + 1) if size and seq[at:at + size] == sub]

    def g6_spans(self, seq: list[str], end: int) -> list[tuple[int, int, int]]:
        spans: list[tuple[int, int, int]] = []
        for number, item in enumerate(self.items, 1):
            for form in dict.fromkeys([item.name, item.shelf or '']):
                sub = self.g6_seq(form)
                while sub and sub[0] in ('a', 'an', 'the'):
                    sub = sub[1:]
                spans += [(at, at + len(sub), number) for at in self.g6_find(seq[:end], sub)]
        return [s for s in spans if not any((o[2] != s[2] and o[0] <= s[0] and s[1] <= o[1] and o[1] - o[0] > s[1] - s[0] for o in spans))]

    def g6_tag_heard(self, got: dict[str, Any], sent: list[tuple[int, str, str]]) -> dict[str, Any]:
        if G6_ON and isinstance(got, dict) and got:
            got['g6_sent'] = [(n, str(a or '')) for n, _, a in sent]
        return got

    def g6_sift_heard(self, heard: dict[str, Any]) -> dict[str, Any]:
        sifted = self.g6_sift(heard) if G6_ON else None
        return heard if sifted is None else sifted

    @_soft(None)
    def g6_sift(self, heard: dict[str, Any]) -> dict[str, Any] | None:
        sent = heard.get('g6_sent') if isinstance(heard, dict) else None
        needs = heard.get('needs') if isinstance(heard, dict) else None
        if not sent or not isinstance(needs, list) or not self.items:
            return None
        out: list[Any] = []
        changed = False
        for entry in needs:
            if not isinstance(entry, dict) or not str(entry.get('need') or '').strip():
                out.append(entry)
                continue
            number = min(max(1, _count(entry.get('item')) or 1), len(self.items))
            need = str(entry['need']).strip()
            owner = self.g6_restated(number, need, sent)
            if owner:
                self.trace.append({'kind': 'd6', 'fix': '#152', 'check': 'restated', 'item': number, 'owner': owner, 'need': need[:80]})
                changed = True
                continue
            moved = self.g6_moved(number, need, sent)
            if moved:
                self.trace.append({'kind': 'd6', 'fix': '#152', 'check': 'moved' if moved > 0 else 'moved_known', 'item': number, 'to': abs(moved), 'need': need[:80]})
                changed = True
                if moved > 0:
                    out.append({**entry, 'item': moved})
                continue
            if self.g6_filler(entry, need, sent):
                self.trace.append({'kind': 'd6', 'fix': '#152', 'check': 'filler', 'item': number, 'need': need[:80]})
                changed = True
                continue
            out.append(entry)
        return {**heard, 'needs': out} if changed else None

    def g6_restated(self, number: int, need: str, sent: list[tuple[int, str]]) -> int:
        mine = self.g6_seq(need.partition(':')[2])
        if len(self.items) < 2 or not mine:
            return 0
        for _, reply in sent:
            seq = self.g6_seq(reply)
            spans = self.g6_spans(seq, len(seq))
            named = {s[2] for s in spans}
            if len(named) != 1 or number in named:
                continue
            owner = spans[0][2]
            item = self.items[owner - 1]
            for held in item.musts + item.told:
                prop, _, value = held.partition(':')
                pseq, vseq = (self.g6_seq(prop), self.g6_seq(value))
                if held in item.dropped or not pseq or not vseq or not self.g6_find(seq, pseq) or not self.g6_find(mine, vseq):
                    continue
                if any((at >= s[1] for at in self.g6_find(seq, vseq) for s in spans)):
                    return owner
        return 0

    def g6_moved(self, number: int, need: str, sent: list[tuple[int, str]]) -> int:
        prop, _, value = need.partition(':')
        mine = self.g6_seq(value)
        if len(self.items) < 2 or not mine:
            return 0
        for asked, reply in sent:
            seq = self.g6_seq(reply)
            hits = self.g6_find(seq, mine)
            if not hits:
                continue
            named = {s[2] for s in self.g6_spans(seq, hits[0])}
            if len(named) != 1:
                continue
            owner = next(iter(named))
            if owner in (number, asked):
                continue
            item = self.items[owner - 1]
            for held in item.musts + item.told:
                hp, _, hv = held.partition(':')
                if held not in item.dropped and self.g6_seq(hv) == mine and _spelled(hp) & _spelled(prop):
                    return -owner
            return owner
        return 0

    def g6_filler(self, entry: dict[str, Any], need: str, sent: list[tuple[int, str]]) -> bool:
        prop, _, value = need.partition(':')
        if entry.get('points') is True or re.search('\\d', value) or re.search(G6_POINTING, value.lower()):
            return False
        words = {w for w in _spelled(' '.join(self.g6_seq(value))) if len(w) >= 3}
        if not words:
            return False
        known: set[str] = set()
        for record in self.full.values():
            for shown in (_fact_block(record) or {}).values():
                known |= _spelled(' '.join(self.g6_seq(shown)))
        if words <= known:
            return False
        named = {w for w in _spelled(' '.join(self.g6_seq(prop))) if len(w) >= 3}
        replies = [' '.join(re.findall('[a-z0-9]+', reply.lower())) for _, reply in sent]
        pool = [r for r in replies if words & _spelled(r)] or replies
        return bool(pool) and all((re.search(G6_OPEN_CHOICE, r) and not named & _spelled(r) for r in pool))


    @_soft(None)
    def g6_note_cart(self, args: dict[str, Any]) -> None:
        if G6_ON:
            for value in _strings(args):
                if value in self.rows:
                    self.g6_cart_step[value] = self.step

    @_soft(list)
    def g6_unread(self) -> list[str]:
        if not G6_ON or not self.g6_cart_step or not self.roles.get('buy') or not self.single_target(self.offer_tool()):
            return []
        return [i for i in self.cart_ids() if i in self.g6_cart_step and max(self.offer_seen.get(i, -99), self.g6_page_at.get(i, -99)) <= self.g6_cart_step[i] and not self.sold_out(i)]

    @_soft(None)
    def g6_note_view(self, name: str, observation: Any) -> None:
        ident = self.ident(observation) if G6_ON and name == self.offer_tool() and isinstance(observation, dict) else None
        if ident:
            self.g6_page_at[ident] = self.step

    def g6_tail_extra(self) -> int:
        return min(G6_TAIL_MAX, len(self.g6_unread()))

    def g6_reread_ids(self, stale: list[str]) -> list[str]:
        kept = stale if stale and self.left() >= len(stale) + 5 else []
        return kept + self.g6_unread_due(kept)

    @_soft(list)
    def g6_unread_due(self, kept: list[str]) -> list[str]:
        lines = [i for i in self.g6_unread() if i not in kept]
        room = self.left() - self.g6_end_reserve() - len(kept)
        due = lines[:max(0, room)]
        if due:
            self.trace.append({'kind': 'd6', 'fix': '#157', 'part': 'checkout', 'ids': due, 'left': self.left()})
        return due

    @_soft(0)
    def g6_view_unread(self) -> int:
        tool = self.offer_tool()
        target = self.single_target(tool)
        lines = self.g6_unread() if G6_ON and not self.finished and self.left() >= 2 else []
        if not tool or not target or not lines:
            return 0
        room = self.left() - self.g6_end_reserve()
        viewed = []
        for ident in lines[:max(0, room)]:
            if self.finished or self.left() < 2 or self.rushed():
                break
            faults: list[str] = []
            args = _shape({target: ident}, self.schemas.get(tool), 'args', faults)
            if faults:
                break
            reply = self.act(tool, args)
            if reply is None:
                break
            self.offer_seen[ident] = self.step
            self.observe(tool, reply.get('observation'))
            viewed.append(ident)
        if viewed:
            self.trace.append({'kind': 'd6', 'fix': '#157', 'part': 'finish', 'ids': viewed, 'left': self.left()})
        return len(viewed)

    def g6_cheaper_keep(self, picks: list[str]) -> int:
        keep = self.tail() + (G6_CHEAPER_KEEP + (0 if self.buys else 1) + self.g6_react_room() if G6_ON else 6)
        if G6_ON and picks and keep < self.left() <= self.tail() + 6:
            self.trace.append({'kind': 'd6', 'fix': '#157', 'part': 'cheaper_rows', 'rows': len(picks), 'left': self.left()})
        return keep

    def g6_last_check(self) -> dict[str, Any]:
        return next((e for e in reversed(self.trace) if e.get('kind') == 'check'), {})

    def g6_word_note(self, verdict: str) -> str:
        got = self.g6_last_check().get('got') if verdict and G6_ON else None
        if isinstance(got, dict) and got.get('ok') is False and _items(got.get('better')):
            self.trace.append({'kind': 'd6', 'fix': '#181', 'part': 'note'})
            return verdict + G6_WORD_NOTE
        return verdict

    @_soft('')
    def g6_second_look(self) -> str:
        pick = self.brief.get('pick')
        if not G6_ON or self.g6_looked or pick not in ('cheapest', 'most', 'least') or self.left() <= 4 or HEAVY not in self.judges(SPEND_HARD) or self.no_credit:
            return ''
        cart = self.cart_ids()
        key = self.check_key(cart)
        last = self.g6_last_check()
        got = last.get('got') if isinstance(last.get('got'), dict) else {}
        if not cart or key not in self.checked or self.verdicts.get(key) is not False or set(last.get('cart') or []) != set(cart) or got.get('ok') is not False:
            return ''
        cat_key = self.category_key()

        def kind(ident: str) -> str:
            return str((self.rows.get(ident) or {}).get(cat_key) or '').strip().lower() if cat_key else ''
        named = None
        for better in [str(b) for b in _items(got.get('better'))]:
            old = next((i for i in cart if kind(i) and kind(i) == kind(better)), None)
            if better in self.rows and better not in cart and self.buyable(better) and old:
                cheaper = (self.price_of(better) or 0.0) < (self.price_of(old) if self.price_of(old) is not None else float('inf'))
                if pick != 'cheapest' or cheaper:
                    named = (better, old)
                    break
        if not named:
            return ''
        self.g6_looked = True
        better, old = named
        if not _fact_block(self.full.get(better) or {}):
            if self.left() > self.tail() + 4 and not self.rushed():
                self.fill_facts([better], self.tail() + 3)
            if not _fact_block(self.full.get(better) or {}):
                self.trace.append({'kind': 'd6', 'fix': '#181', 'part': 'unread_skip', 'listing': better})
                return ''
        number = self.owner_of(str((self.rows.get(better) or {}).get(cat_key) or '')) or 1
        item = self.items[min(number, len(self.items)) - 1]
        planned = [i for i in cart if i != old] + [better]
        paired = any((number in pair for pair in self.bound))
        misfit = self.g6_planned_fit_faults(planned) if paired else []
        if misfit:
            self.trace.append({'kind': 'd6', 'fix': '#181', 'part': 'fit_blocked', 'listing': better, 'faults': [f[:120] for f in misfit[:2]]})
            return self.g6_series_swap(number, better, old, cart)
        prompt = G6_SECOND + '\n\nREQUEST:\n' + self.request + '\n\nREQUIREMENTS IN FORCE:\n' + self.ledger() + f'\n\nITEM IT WOULD FILL: item {number}: {item.name}, quantity {item.qty}\n\nLISTING:\n{better}: ' + self.record_of(better)
        seen = self.ask_json(prompt, [HEAVY], 1500) or {}
        fits = seen.get('fits') is True
        reason = str(seen.get('reason') or '')[:200]
        self.trace.append({'kind': 'd6', 'fix': '#181', 'part': 'second_look', 'line': old, 'listing': better, 'fits': fits, 'reason': reason[:120]})
        if not fits:
            return ''
        if paired:
            if self.model_room() > G6_CHECK_ROOM:
                self.check_cart(planned, SPEND_HARD)
            if not self.verdicts.get(self.check_key(planned)):
                self.trace.append({'kind': 'd6', 'fix': '#181', 'part': 'fit_unconfirmed', 'listing': better})
                return ''
        units = self.held_units(old) or self.cart_lines.get(old) or item.qty
        lines = {i: (self.held_units(i) or self.cart_lines.get(i, 1)) for i in cart if i != old}
        lines[better] = units
        calls = self.cart_calls(lines, [old])
        swapped = []
        if calls and len(calls) + 1 + self.g6_end_reserve() <= self.left() and self.roles.get('cart'):
            tool = self.roles['cart']
            for args in calls:
                faults: list[str] = []
                args = _shape(args, self.schemas.get(tool), 'args', faults)
                reply = self.act(tool, args) if not faults else None
                if reply is None or self.finished:
                    break
                self.note_cart(tool, args)
                self.observe(tool, reply.get('observation'))
                swapped.append(_dump(args))
        if swapped and len(swapped) == len(calls) and better in self.cart_ids() and old not in self.cart_ids():
            self.trace.append({'kind': 'd6', 'fix': '#181', 'part': 'swap', 'out': old, 'in': better, 'units': units})
            return ''
        if swapped:
            self.trace.append({'kind': 'd6', 'fix': '#181', 'part': 'swap_partial', 'calls': swapped})
        return f'A second, independent look at {better} says it meets every requirement for item {number} ({reason}). A value that names the same thing in other words meets a requirement. Put {better} in the cart in place of {old} at the same quantity ({units}), then check out.'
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
        close = lambda k: _spelled(k) == named or _same_prop(k, prop)
        if len(named) == 1 and not any((close(k) for node in [block] + others for k in node)):
            wider = {_words(k) for node in [block] + others for k in node if named <= _spelled(k)}
            close = (lambda k: named <= _spelled(k)) if len(wider) == 1 else close
        keys = lambda node: [k for k in node if close(k)]
        mine = [str(block[k]).strip().lower() for k in keys(block)]
        stated = [b for b in others if keys(b)]
        value = ' '.join(value.strip().lower().split())
        said = lambda t: _spelled(' '.join(self.g6_seq(t)))
        plain = self.g6_plain_choices(value) if G6_ON else []
        if plain and not any((close(k) for node in [block] + others for k in node)):
            by_value = self.g6_value_key(plain, others)
            key = by_value or self.g6_word_key(named, block, others)
            if key:
                return self.g6_value_fault(key, plain, block, others, text, G6_VALUE_KEY_MIN if by_value else 1)
        if re.match(G6_NEG, value):
            return f'states no {prop.strip()}' if not mine and len(stated) >= 2 else ''
        choices = self.g6_choices(value)
        if not choices:
            return ''
        if all((re.match(G6_BAND, c) for c in choices)):
            if not mine:
                return f'states no {prop.strip()}' if len(stated) >= 2 else ''
            vals = [re.sub(r'\s+', '', v) for m in mine for v in m.split(',')]
            return '' if any((re.sub(r'\s+', '', c) in vals for c in choices)) else f"states {prop.strip()} '{mine[0]}', not the band {' or '.join(choices)}"
        if not plain and (re.search(G6_LOOSE, value) or re.search(r'\d', value)):
            return ''
        choices = plain or choices
        if not mine:
            seen = said(text)
            if any((said(c) and all((self.g6_word_in(w, seen) for w in said(c))) for c in choices)):
                return ''
            return f'states no {prop.strip()}' if len(stated) >= 2 else ''
        return ''

    @staticmethod
    def g6_plain_choices(value: str) -> list[str]:
        out: list[str] = []
        for alt in re.split(r'\s*(?:\bor\b|/)\s*', ' '.join(str(value).strip().lower().split())):
            parts = [p.strip(' .') for p in re.split(r'\s*[,;]\s*', alt) if p.strip(' .')]
            kept = []
            for part in parts:
                if re.search(G6_LOOSE, part) or re.search(G6_EXCLUDES, part) or re.match(G6_NEG, part):
                    continue
                if any((re.search(r'\d', w) and not re.match(G6_CODE_WORD, w) for w in re.findall('[a-z0-9]+', part))):
                    return []
                kept.append(part)
            if parts and not kept:
                return []
            out += kept
        return out

    def g6_phrase_in(self, part: Any, whole: Any) -> bool:
        a, b = self.g6_seq(part), self.g6_seq(whole)
        if not a or len(a) > len(b):
            return False
        same = lambda x, y: x == y or (len(x) >= G6_NEAR_LEN and self.g6_word_in(x, [y]))
        return any((all((same(x, y) for x, y in zip(a, b[at:at + len(a)]))) for at in range(len(b) - len(a) + 1)))

    def g6_value_key(self, plain: list[str], others: list[dict[str, Any]]) -> str:
        hits: dict[str, int] = {}
        for node in others:
            for key in {_words(k) for k, v in node.items() if self.g6_worded(v) and any((self.g6_phrase_in(v, c) for c in plain))}:
                hits[key] = hits.get(key, 0) + 1
        if len(hits) != 1:
            return ''
        key, count = next(iter(hits.items()))
        return key if count >= G6_VALUE_KEY_MIN else ''

    @staticmethod
    def g6_worded(value: Any, least: int=3) -> bool:
        words = re.findall('[a-z0-9]+', str(value).lower())
        return bool(words) and len(''.join(words)) >= least and not any((re.search(r'\d', w) and not re.match(G6_CODE_WORD, w) for w in words))

    def g6_word_key(self, named: frozenset[str], block: dict[str, Any], others: list[dict[str, Any]]) -> str:
        if len(named) != 1:
            return ''
        values: dict[str, list[Any]] = {}
        for node in [block] + others:
            for k, v in node.items():
                if named <= _spelled(k) and str(v).strip():
                    values.setdefault(_words(k), []).append(v)
        worded = [k for k, vs in values.items() if all((self.g6_worded(v, 1) for v in vs))]
        return worded[0] if len(values) >= 2 and len(worded) == 1 else ''

    def g6_value_fault(self, key: str, plain: list[str], block: dict[str, Any], others: list[dict[str, Any]], text: str, least: int) -> str:
        mine = [str(v).strip().lower() for k, v in block.items() if _words(k) == key and str(v).strip()]
        if mine:
            if any((self.g6_phrase_in(m, c) or self.g6_phrase_in(c, m) for m in mine for c in plain)):
                return ''
            return f"states {key} '{mine[0][:40]}', not {' or '.join(plain)}"
        said = lambda t: _spelled(' '.join(self.g6_seq(t)))
        seen = said(text)
        if any((said(c) and all((self.g6_word_in(w, seen) for w in said(c))) for c in plain)):
            return ''
        stated = sum((1 for node in others if any((_words(k) == key for k in node))))
        return f'states no {key}' if stated >= least else ''

    @staticmethod
    def g6_word_in(word: str, seen: Any) -> bool:
        if word in seen:
            return True
        if len(word) < G6_NEAR_LEN:
            return False

        def near(a: str, b: str) -> bool:
            if abs(len(a) - len(b)) > 1 or len(b) < G6_NEAR_LEN:
                return False
            if len(a) == len(b):
                return sum((1 for x, y in zip(a, b) if x != y)) <= 1
            short, long = (a, b) if len(a) < len(b) else (b, a)
            return any((long[:k] + long[k + 1:] == short for k in range(len(long))))
        return any((near(word, w) for w in seen))

    @_soft('')
    def g6_key_hold(self) -> str:
        late = self.left() <= self.tail() + 2
        if not G6_ON or self.g6_key_holds_used() >= G6_KEY_HOLDS or (late and self.left() < 3):
            return ''
        cart = self.cart_ids()
        mark = self.cart_mark() + f'#{self.version}'
        cat_key = self.category_key()
        if not cart or not cat_key:
            return ''
        if mark in self.g6_key_marks:
            return self.g6_key_swap(mark, cart)
        pointers = {m for _, m in self.refs}
        plans: list[tuple[str, str, bool]] = []
        found: list[str] = []
        alternatives: list[str] = []
        for line in cart:
            record = self.full.get(line) or {}
            block = _fact_block(record)
            label = str((self.rows.get(line) or {}).get(cat_key) or '')
            number = self.owner_of(label)
            if not block or not number:
                continue
            peers = [i for i in self.seen_order if i != line and i in self.full and str((self.rows.get(i) or {}).get(cat_key) or '') == label]
            others = [_fact_block(self.full[i]) or {} for i in peers]
            failed = []
            needs = [need.partition(':') for n, need in self.needs_now() if n == number and need not in pointers and ':' in need]
            for prop, _, value in needs:
                need = prop + ':' + value
                fault = self.g6_key_fault(prop, value, block, others, _dump(record))
                if fault:
                    failed.append((prop, value))
                    found.append(f'{line} {fault} (the request: {need.strip()})')
            if failed:
                good = [i for i in peers if self.buyable(i) and all((self.g6_key_meets(p, v, i, others) for p, _, v in needs))]
                good = [i for i in good if self.g6_fit_keeps(cart, line, i)]
                good.sort(key=lambda i: self.price_of(i) if self.price_of(i) is not None else float('inf'))
                plain = all((not re.match(G6_NEG, ' '.join(v.lower().split())) and not re.search(G6_EXCLUDES, v.lower()) for _, v in failed))
                if good and plain and self.brief.get('pick') == 'cheapest' and self.price_of(line) is not None:
                    good = [i for i in good if self.price_of(i) is not None and self.price_of(i) <= self.price_of(line)]
                    if not good:
                        found = [f for f in found if not f.startswith(line + ' ')]
                        self.trace.append({'kind': 'd6', 'fix': 'G6-key', 'part': 'skipped', 'line': line, 'why': 'only dearer listings state it'})
                        continue
                if late and not good:
                    found = [f for f in found if not f.startswith(line + ' ')]
                    continue
                alternatives += [f'{i} ({self.price_of(i):g})' if self.price_of(i) is not None else i for i in good[:3]]
                plans.append((line, good[0] if good and self.price_of(good[0]) is not None and self.full.get(good[0]) else '', plain))
        if not found:
            return ''
        self.g6_key_marks.add(mark)
        self.g6_key_plans[mark] = plans
        self.trace.append({'kind': 'd6', 'fix': 'G6-key', 'faults': [f[:140] for f in found[:4]], 'seen': alternatives[:4]})
        text = "Cairn read the cart's records property by property, by the store's own keys: " + '; '.join(found[:4]) + '. A requirement is met by the listing\'s own value for that property: a figure in other units, a value under another property, or no value at all does not show it.'
        text += (' Seen listings whose records state it: ' + ', '.join(alternatives[:4]) + '.') if alternatives else ' Search for listings whose records state the required value.'
        return text + ' Replace those lines, then check out.'

    def g6_key_meets(self, prop: str, value: str, ident: str, others: list[dict[str, Any]]) -> bool:
        record = self.full.get(ident) or {}
        if self.g6_key_fault(prop, value, _fact_block(record) or {}, others, _dump(record)):
            return False
        value = ' '.join(value.strip().lower().split())
        if re.match(G6_NEG, value) or re.search(G6_LOOSE, value) or re.search(r'\d', value):
            return True
        said = lambda t: _spelled(' '.join(self.g6_seq(t)))
        return any((said(c) and said(c) <= said(_dump(record)) for c in self.g6_choices(value)))

    @_soft(True)
    def g6_fit_keeps(self, cart: list[str], line: str, alt: str) -> bool:
        if not G6_ON or not self.bound:
            return True
        return not any((alt in fault for fault in self.g6_planned_fit_faults([alt if i == line else i for i in cart])))

    def g6_key_holds_used(self) -> int:
        return len(self.g6_key_marks)

    @_soft('')
    def g6_key_swap(self, mark: str, cart: list[str]) -> str:
        plans = self.g6_key_plans.get(mark) or []
        if not G6_ON or self.g6_key_swapped or not plans or not all((alt and plain for _, alt, plain in plans)):
            return ''
        if self.rushed() or self.model_room() <= G6_CHECK_ROOM or not self.roles.get('cart') or not self.judges(SPEND_HARD):
            return ''
        self.g6_key_swapped = True
        units = {i: (self.held_units(i) or self.cart_lines.get(i, 1)) for i in cart}
        lines = {i: n for i, n in units.items() if i not in {line for line, _, _ in plans}}
        for line, alt, _ in plans:
            lines[alt] = units.get(line, 1)
        cap = self.budget if isinstance(self.budget, (int, float)) and not isinstance(self.budget, bool) else None
        costs = [(self.price_of(i) or 0.0) * n for i, n in lines.items()]
        if cap is not None and (any((c > cap for c in costs)) if self.brief.get('budget_scope') == 'each' else sum(costs) > cap):
            return ''
        planned = list(lines)
        if self.bound and self.g6_planned_fit_faults(planned):
            return ''
        self.check_cart(planned, SPEND_HARD)
        approved = bool(self.verdicts.get(self.check_key(planned)))
        self.trace.append({'kind': 'd6', 'fix': 'G6-key-swap', 'plan': [[line, alt] for line, alt, _ in plans], 'ok': approved})
        calls = self.cart_calls(lines, [line for line, _, _ in plans]) if approved else None
        if not calls or len(calls) + 1 + self.g6_end_reserve() > self.left():
            return ''
        tool = self.roles['cart']
        for args in calls:
            faults: list[str] = []
            args = _shape(args, self.schemas.get(tool), 'args', faults)
            reply = self.act(tool, args) if not faults else None
            if reply is None or self.finished:
                return ''
            self.note_cart(tool, args)
            self.observe(tool, reply.get('observation'))
        self.trace.append({'kind': 'd6', 'fix': 'G6-key-swap', 'swapped': [[line, alt] for line, alt, _ in plans]})
        return ''

    @_soft(list)
    def g6_drop_match(self, item: Any, prop: str) -> list[str]:
        want = _spelled(prop.split(':')[0])
        if not G6_ON or not want:
            return []

        def stem(w: str) -> str:
            cut = next((e for e in ('ages', 'age', 'ings', 'ing', 'ments', 'ment', 'ness', 'ions', 'ion', 'ities', 'ity', 'als', 'al', 'es', 'ed', 's', 'e') if w.endswith(e) and len(w) - len(e) >= 2), '')
            return w[:len(w) - len(cut)]

        def same(x: str, y: str) -> bool:
            return x == y or stem(x) == stem(y) or (min(len(x), len(y)) >= 4 and (x.startswith(y) or y.startswith(x)))

        def near(a: frozenset[str], b: frozenset[str]) -> bool:
            short, long = (a, b) if len(a) <= len(b) else (b, a)
            return bool(short) and all((any((same(x, y) for y in long)) for x in short))
        live = [m for m in item.musts + item.told if m not in item.dropped and ':' in m]
        hits = [m for m in live if near(want, _spelled(m.split(':')[0]))]
        if len({_words(m.split(':')[0]) for m in hits}) != 1:
            return []
        self.trace.append({'kind': 'd6', 'fix': 'G6-drop', 'said': prop[:40], 'dropped': [m[:80] for m in hits]})
        return hits

    @_soft(lambda: None)
    def g6_widen_core(self, keep: set[str]) -> set[str] | None:
        if not G6_ON or self.buys or self.left() <= self.tail() + 3:
            return None
        extra = {self.roles.get('open')}
        live = {need for _, need in self.needs_now()}
        pending = any((need in live and need not in self.ref_values for _, need in self.refs))
        if (self.missing_items() or pending) and self.left() > self.tail() + 4:
            extra.add(self.roles.get('search'))
        extra = {t for t in extra if t} - keep
        if not extra:
            return None
        tag = ','.join(sorted(extra))
        if tag not in self.g6_widened:
            self.g6_widened.add(tag)
            self.trace.append({'kind': 'd6', 'fix': 'G6-widen', 'kept': sorted(extra), 'left': self.left(), 'missing': bool(self.missing_items()), 'chain': pending})
        return keep | extra

    def g6_widen_keep(self, keep: set[str]) -> set[str]:
        wider = self.g6_widen_core(keep)
        return keep if wider is None else wider
    def g6_end_reserve(self) -> int:
        return self.tail() - self.g6_tail_extra() + (0 if self.buys else 1)

    @_soft('')
    def g6_lead_order(self, at_end: bool=False) -> str:
        if not G6_ON or self.g6_lead_orders >= 2 or self.finished or not self.roles.get('cart') or not self.roles.get('buy'):
            return ''
        if self.confirmed and not self.completed and not self.sold_out(self.confirmed):
            return ''
        if not self.audited and self.left() >= 3 and self.model_room() > 25 and self.judges():
            self.audit()
        plan: dict[int, str] = {}
        late = at_end and self.g6_late() and self.model_room() < CALL_FLOOR
        for key, ids in self.lead_items.items():
            found = re.search('\\d+', str(key))
            index = int(found.group()) if found else (1 if len(self.items) == 1 else 0)
            pool = sorted((i for i in ids if i in self.rows and self.buyable(i) and self.price_of(i) is not None and i not in plan.values() and self.verdicts.get(self.check_key([i])) is not False and (i in self.full or not late)), key=lambda i: self.price_of(i) or 0.0)
            if 1 <= index <= len(self.items) and index not in plan and pool:
                plan[index] = pool[0]
        if not self.items or len(plan) < len(self.items):
            return ''
        costs = {n: (self.price_of(i) or 0.0) * self.items[n - 1].qty for n, i in plan.items()}
        cap = self.budget if isinstance(self.budget, (int, float)) and not isinstance(self.budget, bool) else None
        each = self.brief.get('budget_scope') == 'each'
        if cap is not None and (any((c > cap for c in costs.values())) if each else sum(costs.values()) > cap):
            return ''
        self.g6_lead_orders += 1
        self.lead_items = {str(n): [plan[n]] for n in sorted(plan)}
        self.leads = [plan[n] for n in sorted(plan)]
        self.confirmed = self.leads[0]
        self.completed = False
        verdict = self.g6_trust_review(plan) if late else False
        done = self.complete_cart()
        self.trace.append({'kind': 'd6', 'fix': '#219', 'plan': [plan[n] for n in sorted(plan)], 'total': round(sum(costs.values()), 2), 'ordered': bool(done), 'late': late, 'review_verdict': verdict, 'finished': self.finished})
        return done

    @_soft(None)
    def g6_final_swap(self) -> None:
        if not G6_ON or self.finished or not self.lead_items or not self.roles.get('cart'):
            return
        cart = self.cart_ids()
        last = next((e for e in reversed(self.trace) if e.get('kind') == 'check' and set(e.get('cart') or []) == set(cart)), None)
        if not cart or not last or not isinstance(last.get('got'), dict) or last['got'].get('ok') is not False:
            return
        cat_key = self.category_key()
        label = lambda i: str((self.rows.get(i) or {}).get(cat_key) or '')
        lines = {i: (self.held_units(i) or self.cart_lines.get(i, 1)) for i in cart}
        drop: list[str] = []
        swaps = []
        for key, ids in self.lead_items.items():
            found = re.search('\\d+', str(key))
            index = int(found.group()) if found else (1 if len(self.items) == 1 else 0)
            if not 1 <= index <= len(self.items):
                continue
            item = self.items[index - 1]
            mine = [i for i in cart if self.owns(item, label(i))] if cat_key else (list(cart) if len(self.items) == 1 else [])
            pool = sorted((i for i in ids if i in self.rows and self.buyable(i) and self.price_of(i) is not None and i not in lines), key=lambda i: self.price_of(i) or 0.0)
            if any((i in ids for i in mine)) or not pool:
                continue
            for i in mine:
                lines.pop(i, None)
                drop.append(i)
            lines[pool[0]] = item.qty
            swaps.append([index, pool[0], mine])
        if not swaps:
            return
        cap = self.budget if isinstance(self.budget, (int, float)) and not isinstance(self.budget, bool) else None
        costs = [(self.price_of(i) or 0.0) * n for i, n in lines.items()]
        if cap is not None and (any((c > cap for c in costs)) if self.brief.get('budget_scope') == 'each' else sum(costs) > cap):
            return
        calls = self.cart_calls(lines, drop)
        if not calls or len(calls) + 1 > self.left():
            self.trace.append({'kind': 'd6', 'fix': 'G6-final-swap', 'skipped': 'no room', 'swaps': swaps})
            return
        tool = self.roles['cart']
        done = 0
        for args in calls:
            faults: list[str] = []
            args = _shape(args, self.schemas.get(tool), 'args', faults)
            reply = self.act(tool, args) if not faults else None
            if reply is None or self.finished:
                break
            self.note_cart(tool, args)
            self.observe(tool, reply.get('observation'))
            done += 1
        self.trace.append({'kind': 'd6', 'fix': 'G6-final-swap', 'swaps': swaps, 'calls': done})

    def g6_series_plan(self, number: int, better: str, old: str, cart: list[str]) -> tuple[str, list[str], float, float] | None:
        pairs = [(part, main) for part, main in self.bound if part == number]
        if len(pairs) != 1:
            return None
        part, main = pairs[0]
        if sum((1 for p, m in self.bound if main in (p, m))) != 1:
            return None
        index = self.fit_index()
        system = self.link_system(part, main, index)
        devices = [i for i in cart if i in self.item_ids(main)]
        if not system or len(devices) != 1:
            return None
        carrier, _, families = system
        device = devices[0]
        units = {i: (self.held_units(i) or self.cart_lines.get(i, 1)) for i in cart}
        price = lambda i: self.price_of(i)
        if any((price(i) is None for i in cart)) or price(better) is None:
            return None
        now = sum((price(i) * units[i] for i in cart))
        best = None
        for other in self.item_ids(main):
            if other in cart or not self.buyable(other) or price(other) is None:
                continue
            carried, namer = (better, other) if carrier == part else (other, better)
            if self.link_holds(carried, namer, families, index) is not True:
                continue
            total = now - price(old) * units[old] - price(device) * units[device] + price(better) * units[old] + price(other) * units[device]
            if total < now and (best is None or total < best[2]):
                best = (other, [i for i in cart if i not in (old, device)] + [better, other], total, now)
        cap = self.budget if isinstance(self.budget, (int, float)) and not isinstance(self.budget, bool) else None
        if best and cap is not None and self.brief.get('budget_scope') != 'each' and best[2] > cap:
            return None
        return best

    @_soft('')
    def g6_series_swap(self, number: int, better: str, old: str, cart: list[str]) -> str:
        plan = self.g6_series_plan(number, better, old, cart)
        if not plan or self.rushed() or self.left() <= self.tail() + 4:
            return ''
        device_new, planned, total, now = plan
        device_old = next((i for i in cart if i not in planned and i != old), None)
        if not _fact_block(self.full.get(device_new) or {}):
            self.fill_facts([device_new], self.tail() + 4)
        if not _fact_block(self.full.get(device_new) or {}) or self.g6_planned_fit_faults(planned) or self.model_room() <= G6_CHECK_ROOM:
            self.trace.append({'kind': 'd6', 'fix': '#249', 'part': 'series_skip', 'device': device_new, 'listing': better})
            return ''
        self.check_cart(planned, SPEND_HARD)
        approved = bool(self.verdicts.get(self.check_key(planned))) or self.g6_better_breaks_fit(planned)
        self.trace.append({'kind': 'd6', 'fix': '#249', 'part': 'series_check', 'device': device_new, 'listing': better, 'total': total, 'was': now, 'ok': approved})
        if not approved or not device_old:
            return ''
        units = {i: (self.held_units(i) or self.cart_lines.get(i, 1)) for i in cart}
        lines = {i: units[i] for i in planned if i in units}
        lines[better] = units[old]
        lines[device_new] = units[device_old]
        calls = self.cart_calls(lines, [old, device_old])
        if not calls or len(calls) + 1 + self.g6_end_reserve() > self.left() or not self.roles.get('cart'):
            return ''
        tool = self.roles['cart']
        for args in calls:
            faults: list[str] = []
            args = _shape(args, self.schemas.get(tool), 'args', faults)
            reply = self.act(tool, args) if not faults else None
            if reply is None or self.finished:
                return ''
            self.note_cart(tool, args)
            self.observe(tool, reply.get('observation'))
        self.trace.append({'kind': 'd6', 'fix': '#249', 'part': 'series_swap', 'out': [old, device_old], 'in': [better, device_new], 'total': total})
        return ''

    @_soft(None)
    def g6_trim_extra(self) -> None:
        cat_key = self.category_key()
        if not G6_ON or self.finished or not cat_key or not self.roles.get('cart'):
            return
        cart = self.cart_ids()
        label = lambda i: str((self.rows.get(i) or {}).get(cat_key) or '')
        last = next((e for e in reversed(self.trace) if e.get('kind') == 'check' and isinstance(e.get('got'), dict)), {})
        blamed = ' '.join((str(p) for p in _items((last.get('got') or {}).get('problems'))))
        pointers = {m for _, m in self.refs}
        drop: list[str] = []
        kept: list[str] = []
        for number, item in enumerate(self.items, 1):
            lines = [i for i in cart if self.owns(item, label(i))]
            if len(lines) < 2:
                continue
            others = [_fact_block(self.full[i]) or {} for i in self.seen_order if i in self.full and i not in lines and self.owns(item, label(i))]
            needs = [n.partition(':') for k, n in self.needs_now() if k == number and ':' in n and n not in pointers]
            score = lambda i: (sum((1 for p, _, v in needs if self.g6_key_meets(p, v, i, others))) - (1 if i in blamed else 0), self.g6_cart_step.get(i, -1), -(self.price_of(i) or 0.0))
            ranked = sorted(lines, key=score, reverse=True)
            kept.append(ranked[0])
            drop += ranked[1:]
        if not drop:
            return
        lines = {i: (self.held_units(i) or self.cart_lines.get(i, 1)) for i in cart if i not in drop}
        calls = self.cart_calls(lines, drop)
        if not calls or len(calls) + 1 > self.left():
            self.trace.append({'kind': 'd6', 'fix': 'G6-trim', 'skipped': 'no room', 'drop': drop[:4]})
            return
        tool = self.roles['cart']
        done = 0
        for args in calls:
            faults: list[str] = []
            args = _shape(args, self.schemas.get(tool), 'args', faults)
            reply = self.act(tool, args) if not faults else None
            if reply is None or self.finished:
                break
            self.note_cart(tool, args)
            self.observe(tool, reply.get('observation'))
            done += 1
        self.trace.append({'kind': 'd6', 'fix': 'G6-trim', 'kept': kept[:4], 'drop': drop[:4], 'calls': done})

    def g6_audit_order(self) -> list[str]:
        base = sorted(reversed(self.seen_order), key=lambda i: i not in self.full)
        mixed = self.g6_audit_mix(base) if G6_ON and len(self.items) >= 2 else None
        return base if mixed is None else mixed

    @_soft(None)
    def g6_audit_mix(self, base: list[str]) -> list[str] | None:
        cat_key = self.category_key()
        if not cat_key:
            return None
        live = [i for i in base if not self.sold_out(i)]
        window = set(live[:G6_AUDIT_SHARE])
        label = lambda i: str((self.rows.get(i) or {}).get(cat_key) or '')
        share = max(2, G6_AUDIT_SHARE // (len(self.items) + 1))
        pointers = {m for _, m in self.refs}
        cart = self.cart_ids()
        first = [i for i in cart if i in live]
        left_out = []
        for number, item in enumerate(self.items, 1):
            mine = [i for i in live if i in self.full and self.owns(item, label(i))]
            if not mine or any((i in window for i in mine)):
                continue
            needs = [n.partition(':') for k, n in self.needs_now() if k == number and ':' in n and n not in pointers]
            others = [_fact_block(self.full[i]) or {} for i in mine]
            met = lambda i: sum((1 for p, _, v in needs if self.g6_key_meets(p, v, i, others)))
            picks = sorted(mine, key=lambda i: -met(i))[:share]
            first += [i for i in picks if i not in first]
            left_out.append(number)
        if not left_out:
            return None
        self.trace.append({'kind': 'd6', 'fix': 'G6-audit-mix', 'items': left_out, 'added': len(first)})
        return first + [i for i in base if i not in first]

    def g6_floors(self, number: int) -> list[tuple[str, str]]:
        told = self.items[number - 1].told
        pointers = {m for _, m in self.refs}
        out = []
        for n, need in self.needs_now():
            if n != number or ':' not in need or need in told or need in pointers:
                continue
            prop, _, value = need.partition(':')
            edge = re.search(FLOOR, value.strip(), re.I)
            if edge:
                out.append((prop.strip(), ' '.join(edge.group(1).split())))
        return out

    @_soft(lambda: None)
    def g6_floor_core(self, number: int, tries: list[str], after: list[str]) -> list[str] | None:
        if not G6_ON:
            return None
        floors = self.g6_floors(number)
        if not floors:
            return None
        item = self.items[number - 1]
        words = item.name.split()
        name = item.name if len(words) <= G6_NAME_WORDS else ' '.join(words[-2:])
        added = []
        for prop, amount in floors:
            have = _roots(amount) | _roots(name)
            named = prop if prop and len(prop.split()) <= G6_PROP_WORDS and not _roots(prop) <= have else ''
            added.append(' '.join((x for x in (amount, named, name) if x)))
        at = max((k + 1 for k, t in enumerate(tries) if t in after), default=0)
        fresh = [q for q in added if q not in tries]
        if not fresh:
            return None
        self.trace.append({'kind': 'd6', 'fix': '#204', 'part': 'floor_search', 'item': number, 'queries': fresh[:3]})
        return tries[:at] + fresh + tries[at:]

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
        phrases = [self.g6_flat(v) for v, _ in self.value_words(number)] + [self.g6_flat(a) for _, a in self.g6_floors(number)]
        phrases = [x for x in dict.fromkeys(phrases) if x]
        if not phrases:
            return None
        hits = {i: sum((1 for x in phrases if x in self.g6_flat(_dump(self.rows.get(i) or {})))) for i in pool}
        ranked = sorted(pool, key=lambda i: -hits[i])
        return ranked if ranked != pool else None

    def g6_phrase_rank(self, number: int, pool: list[str]) -> list[str]:
        out = self.g6_phrase_core(number, pool)
        return pool if out is None else out

    def g6_fit_read(self, read: list[str]) -> list[str]:
        if G6_ON:
            self.g6_hunt_read = list(read)
        return read

    @_soft(lambda: None)
    def g6_review_core(self, review: str) -> str | None:
        if not G6_ON or not review or self.finished:
            return None
        if self.g6_late():
            done = self.g6_lead_order()
            if done:
                return 'Cairn ended the review itself: the clock leaves no room for another turn, so it ordered the listings the review found to fit. ' + done
        shown = [t for t in self.g6_hunt_read if any((t.startswith(lead + ':') for lead in self.leads))]
        self.g6_hunt_read = []
        if not shown:
            return None
        self.trace.append({'kind': 'd6', 'fix': '#204', 'part': 'show_read', 'ids': [t.split(':', 1)[0] for t in shown][:6]})
        return review + '\nCairn has already read these listings named above (one step each):\n' + '\n'.join(shown)

    def g6_review(self, review: str) -> str:
        out = self.g6_review_core(review)
        return review if out is None else out


    def g6_pace(self) -> float:
        turns = [e.get('at') for e in self.trace if e.get('kind') == 'turn' and isinstance(e.get('at'), (int, float))]
        return (turns[-1] - turns[0]) / (len(turns) - 1) if len(turns) >= 2 else CALL_FLOOR * 2

    def g6_late(self) -> bool:
        return G6_ON and LAST_TURN - self.clock() < G6_LATE_TURNS * self.g6_pace()

    @_soft(False)
    def g6_trust_review(self, plan: dict[int, str]) -> bool:
        cat_key = self.category_key()
        kind = lambda i: str((self.rows.get(i) or {}).get(cat_key) or '').strip().lower() if cat_key else i
        kinds = {kind(i) for i in plan.values()}
        lines = list(plan.values()) + [i for i in self.cart_ids() if i not in plan.values() and not self.sold_out(i) and kind(i) not in kinds]
        key = self.check_key(lines)
        if self.verdicts.get(key) is False or (self.bound and self.g6_planned_fit_faults(lines)):
            return False
        self.checked.add(key)
        self.verdicts[key] = True
        self.trace.append({'kind': 'd6', 'fix': '#310', 'part': 'review_verdict', 'lines': lines[:6], 'pace': round(self.g6_pace(), 1)})
        return True

    @_soft(False)
    def g6_better_breaks_fit(self, planned: list[str]) -> bool:
        last = next((e for e in reversed(self.trace) if e.get('kind') == 'check' and set(e.get('cart') or []) == set(planned)), None)
        got = last.get('got') if last else None
        better = [str(b) for b in _items((got or {}).get('better')) if str(b) in self.rows] if isinstance(got, dict) else []
        cat_key = self.category_key()
        if not better or not cat_key or not self.bound:
            return False
        label = lambda i: str((self.rows.get(i) or {}).get(cat_key) or '')
        for b in better:
            same = [i for i in planned if label(i) == label(b)]
            if len(same) != 1 or not self.g6_planned_fit_faults([b if i == same[0] else i for i in planned]):
                return False
        self.verdicts[self.check_key(planned)] = True
        self.trace.append({'kind': 'd6', 'fix': '#249', 'part': 'better_breaks_fit', 'better': better[:4]})
        return True


    @_soft(None)
    def g6_price_recheck(self) -> None:
        view, tool = self.roles.get('cart_view'), self.roles.get('cart')
        if not G6_ON or self.finished or self.brief.get('pick') != 'cheapest' or self.refused_at < 0 or not view or not tool:
            return
        cart = self.cart_ids()
        if not cart or self.left() < 3 or self.rushed():
            return
        before = {i: self.price_of(i) for i in cart}
        faults: list[str] = []
        args = _shape({}, self.schemas.get(view), 'args', faults)
        reply = self.act(view, args) if not faults else None
        if reply is None or self.finished:
            return
        self.cart_view = reply.get('observation')
        self.cart_seen_at = self.step
        self.observe(view, self.cart_view)
        cart = self.cart_ids()
        cat_key = self.category_key()
        label = lambda i: str((self.rows.get(i) or {}).get(cat_key) or '')
        pointers = {m for _, m in self.refs}
        units = {i: (self.held_units(i) or self.cart_lines.get(i, 1)) for i in cart}
        lines = dict(units)
        moved = []
        for line in cart:
            old, new = before.get(line), self.price_of(line)
            number = self.owner_of(label(line)) if cat_key else (1 if len(self.items) == 1 else 0)
            if old is None or new is None or new <= old or not number:
                continue
            item = self.items[number - 1]
            needs = [n.partition(':') for k, n in self.needs_now() if k == number and ':' in n and n not in pointers]
            pool = [i for i in self.seen_order if i in self.full and i not in lines and self.buyable(i) and self.price_of(i) is not None and self.price_of(i) < new and (not cat_key or self.owns(item, label(i)))]
            others = [_fact_block(self.full[i]) or {} for i in pool]
            fits = sorted((i for i in pool if all((self.g6_key_meets(p, v, i, others) for p, _, v in needs))), key=lambda i: self.price_of(i) or 0.0)
            if fits:
                lines.pop(line)
                lines[fits[0]] = units[line]
                moved.append((line, fits[0], old, new, self.price_of(fits[0])))
        if not moved:
            self.trace.append({'kind': 'd6', 'fix': 'G6-price', 'viewed': True, 'moved': []})
            return
        planned = list(lines)
        cap = self.budget if isinstance(self.budget, (int, float)) and not isinstance(self.budget, bool) else None
        costs = [(self.price_of(i) or 0.0) * n for i, n in lines.items()]
        if cap is not None and (any((c > cap for c in costs)) if self.brief.get('budget_scope') == 'each' else sum(costs) > cap):
            return
        if self.bound and self.g6_planned_fit_faults(planned):
            return
        if self.model_room() > G6_CHECK_ROOM and self.judges(SPEND_HARD):
            self.check_cart(planned, SPEND_HARD)
            if not self.verdicts.get(self.check_key(planned)):
                self.trace.append({'kind': 'd6', 'fix': 'G6-price', 'moved': [m[:2] for m in moved], 'check': False})
                return
        calls = self.cart_calls(lines, [m[0] for m in moved])
        if not calls or len(calls) + 1 > self.left():
            return
        for args in calls:
            faults = []
            args = _shape(args, self.schemas.get(tool), 'args', faults)
            reply = self.act(tool, args) if not faults else None
            if reply is None or self.finished:
                return
            self.note_cart(tool, args)
            self.observe(tool, reply.get('observation'))
        self.trace.append({'kind': 'd6', 'fix': 'G6-price', 'moved': [list(m) for m in moved]})

    def g6_covered(self, lines: list[str]) -> set[int]:
        cat_key = self.category_key()
        return {self.owner_of(str((self.rows.get(i) or {}).get(cat_key) or '')) for i in lines} - {0} if cat_key else set()

    @_soft('')
    def g6_last_removal(self, name: str, args: dict[str, Any], batch: Any) -> str:
        if not G6_ON or not self.items or name != self.roles.get('cart') or not self.roles.get('buy'):
            return ''
        if batch is self.g6_held_batch:
            return G6_SWAP_REST
        if self.left() - 1 - self.tail() >= 1:
            return ''
        before = {i: self.cart_lines.get(i) or self.held_units(i) or 1 for i in self.cart_ids()}
        saved = (self.cart_lines, self.cart_touched, self.cart_at, dict(self.g6_cart_step))
        try:
            self.cart_lines = dict(before)
            self.note_cart(name, args)
            after = sorted(i for i, c in self.cart_lines.items() if c and c > 0)
            tail = self.tail()
        finally:
            self.cart_lines, self.cart_touched, self.cart_at, self.g6_cart_step = saved
        if self.left() - 1 - tail >= 1:
            return ''
        had, has = self.g6_covered(list(before)), self.g6_covered(after)
        short = len(after) < len(before) and (len(after) < len(self.items) or bool(had - has))
        extra = len(after) > len(before) and len(after) > len(self.items) and not has - had
        if not short and not extra:
            return ''
        self.g6_held_batch = batch
        self.trace.append({'kind': 'd6', 'fix': 'G6-last-removal', 'left': self.left(), 'tail': tail, 'before': sorted(before), 'after': after, 'extra': extra})
        return (G6_SWAP_HOLD if short else G6_EXTRA_HOLD).format(left=self.left())

    @_soft(0)
    def g6_react_room(self, gap: Any=None) -> int:
        cart = self.roles.get('cart')
        if not (G6_ON and G6_REACT) or self.buys or self.refused_at >= 0 or not cart or not self.roles.get('buy') or self.max_steps > G6_REACT_STEPS:
            return 0
        lines = self.cart_ids()
        props = (self.schemas.get(cart) or {}).get('properties') or {}
        whole = any((isinstance(spec, dict) and 'array' in _kinds(spec) and isinstance(spec.get('items'), dict) and isinstance(spec['items'].get('properties'), dict) for spec in props.values()))
        swap = 1 if whole else 2
        if not lines or len(lines) < len(self.items) or self.missing_items():
            if not G6_REACT_GAP or not gap:
                return 0
            fresh = min(len(gap), max(0, G6_TAIL_MAX - self.g6_tail_extra())) if self.single_target(self.offer_tool()) else 0
            return (1 if whole else len(gap)) + fresh + swap
        return swap

    @_soft(list)
    def g6_batch_gap(self, batch: Any, index: int) -> list[int]:
        cart = self.roles.get('cart')
        cat_key = self.category_key()
        if not cart or not cat_key:
            return []
        lacking = sorted(set(range(1, len(self.items) + 1)) - self.g6_covered(self.cart_ids()))
        spec = (self.schemas.get(cart) or {}).get('properties') or {}
        carted: set[int] = set()
        for later in list(batch or [])[index + 1:]:
            fn = later.get('function') or {}
            raw = fn.get('arguments')
            args = raw if isinstance(raw, dict) else (_json_obj(raw) if (raw or '').strip() else {})
            if fn.get('name') != cart or not isinstance(args, dict):
                continue
            if any((isinstance((spec.get(k) or {}).get('enum'), list) and v in spec[k]['enum'][1:] for k, v in args.items())):
                continue
            for ident in (v for v in _strings(args) if v in self.rows):
                number = self.owner_of(str((self.rows.get(ident) or {}).get(cat_key) or ''))
                if number in lacking and self.g6_loose_fit(ident, number):
                    carted.add(number)
        return lacking if lacking and set(lacking) <= carted else []

    def g6_loose_fit(self, ident: str, number: int) -> bool:
        record = self.full.get(ident) or {}
        block = _fact_block(record) or {}
        price = self.price_of(ident)
        if not block or price is None or not self.buyable(ident):
            return False
        item = self.items[number - 1]
        if isinstance(self.budget, (int, float)) and not isinstance(self.budget, bool) and price * (1 if self.brief.get('budget_scope') == 'each' else item.qty) > self.budget + 1e-09:
            return False
        pointers = {m for _, m in self.refs}
        for owner, need in self.needs_now():
            if owner != number or need in pointers or ':' not in need:
                continue
            prop, _, value = need.partition(':')
            plain = self.g6_plain_choices(value)
            keys = [k for k in block if _names(_stem(prop), _stem(k))]
            if not plain or not keys:
                continue
            if not any((_roots(c) <= _roots(str(block[k])) or self.g6_phrase_in(str(block[k]), c) for c in plain for k in keys)):
                return False
        return True

    @_soft('')
    def g6_react_hold(self, name: str, batch: Any=None, index: int=0) -> str:
        if name == self.roles.get('cart') or self.left() > self.tail() + 3 + len(self.items) + G6_TAIL_MAX:
            return ''
        gap = self.g6_batch_gap(batch, index) if G6_REACT_GAP and len(self.g6_covered(self.cart_ids())) < len(self.items) else []
        room = self.g6_react_room(gap)
        if not room or self.left() > self.tail() + 1 + room:
            return ''
        self.trace.append({'kind': 'd6', 'fix': 'G6-react', 'tool': name, 'left': self.left(), 'room': room, 'gap': gap})
        if gap:
            names = [f'item {n} ({self.items[n - 1].name})' for n in gap]
            return G6_REACT_GAP_HOLD.format(left=self.left(), missing=', '.join(names), its='its' if len(names) == 1 else 'their')
        return G6_REACT_HOLD.format(left=self.left())

    @_soft('')
    def g6_cart_waste(self, name: str, args: dict[str, Any]) -> str:
        cart = self.roles.get('cart')
        if not (G6_ON and G6_WASTE) or name != cart or self.cart_sets(name):
            return ''
        props = (self.schemas.get(cart) or {}).get('properties') or {}
        if any((isinstance(spec, dict) and 'array' in _kinds(spec) for spec in props.values())):
            return ''
        ident = next((v for v in args.values() if isinstance(v, str) and v in self.rows), None)
        if not ident:
            return ''
        removal = any((isinstance((props.get(k) or {}).get('enum'), list) and v in props[k]['enum'][1:] for k, v in args.items())) or any(((_count(v) or 0) < 0 for v in args.values() if not isinstance(v, str)))
        view = _dump(self.cart_view) if self.cart_seen_at >= self.cart_at else ''
        shown = ident in view or ident in (self.cart_said or '')
        if removal and ident not in self.cart_lines and ident not in view:
            text = G6_WASTE_GONE.format(ident=ident)
        elif not removal and ident in self.cart_lines and shown:
            number = self.owner_of(str((self.rows.get(ident) or {}).get(self.category_key()) or '')) if self.category_key() else (1 if len(self.items) == 1 else 0)
            have = self.cart_lines.get(ident) or 0
            if not 1 <= number <= len(self.items) or have < self.items[number - 1].qty:
                return ''
            text = G6_WASTE_FULL.format(ident=ident, have=have)
        else:
            return ''
        if self.refused_at >= 0 and self.left() >= self.tail() + 4:
            text += G6_WASTE_ROOM.format(left=self.left())
        self.trace.append({'kind': 'd6', 'fix': 'G6-waste', 'id': ident, 'removal': removal, 'left': self.left()})
        return text

    def g6_set_qty(self) -> dict[int, int]:
        out: dict[int, int] = {}
        for entry in self.trace:
            if entry.get('kind') == 'd6' and entry.get('fix') == '#287' and isinstance(entry.get('stated_musts'), list):
                for pair in entry['stated_musts']:
                    found = re.match(r'quantity \d+ -> (\d+)$', str(pair[1])) if isinstance(pair, (list, tuple)) and len(pair) == 2 else None
                    number = pair[0] if found and isinstance(pair[0], int) else 0
                    if found and 1 <= number <= len(self.items) and self.items[number - 1].qty == int(found.group(1)):
                        out[number] = int(found.group(1))
        return out

    @_soft('')
    def g6_qty_hold(self, name: str, args: dict[str, Any], batch: Any, index: int) -> str:
        cart = self.roles.get('cart')
        cat_key = self.category_key()
        wants = self.g6_set_qty() if G6_ON and G6_QTY and name == cart and cat_key else {}
        ident = next((v for v in _strings(args) if v in self.rows), None) if wants else None
        number = self.owner_of(str((self.rows.get(ident) or {}).get(cat_key) or '')) if ident else 0
        if number not in wants:
            return ''
        before = self.cart_lines.get(ident, 0) if ident in self.cart_lines else 0
        saved = (self.cart_lines, self.cart_touched, self.cart_at, dict(self.g6_cart_step))
        try:
            self.cart_lines = dict(self.cart_lines)
            self.note_cart(name, args)
            for later in list(batch or [])[index + 1:]:
                fn = later.get('function') or {}
                raw = fn.get('arguments')
                more = raw if isinstance(raw, dict) else (_json_obj(raw) if (raw or '').strip() else {})
                if fn.get('name') == name and isinstance(more, dict) and ident in _strings(more):
                    self.note_cart(name, self.whole_removal(name, more))
            after = self.cart_lines.get(ident, 0)
        finally:
            self.cart_lines, self.cart_touched, self.cart_at, self.g6_cart_step = saved
        want = wants[number]
        if after <= want or after <= before:
            return ''
        self.trace.append({'kind': 'd6', 'fix': 'G6-qty', 'part': 'hold', 'id': ident, 'before': before, 'after': after, 'want': want, 'left': self.left()})
        fix = 'The cart stays as it is: check out.' if before == want else f'Set {ident} to {want} unit(s) with the cart tool, then check out.'
        return G6_QTY_HOLD.format(number=number, name=self.items[number - 1].name, want=want, after=after, ident=ident, fix=fix)

    @_soft(list)
    def g6_qty_fix(self) -> list[str]:
        wants = self.g6_set_qty() if G6_ON and G6_QTY and self.g6_qty_fixed < G6_QTY_FIXES else {}
        if not wants:
            return []
        cat_key = self.category_key()
        wrong = [(i, have, want) for i, have, want in self.count_fixes() if have > want and self.owner_of(str((self.rows.get(i) or {}).get(cat_key) or '')) in wants and want == wants[self.owner_of(str((self.rows.get(i) or {}).get(cat_key) or ''))]]
        if not wrong:
            return []
        done = self.fix_counts(wrong, 1)
        if done:
            self.g6_qty_fixed += 1
            self.trace.append({'kind': 'd6', 'fix': 'G6-qty', 'part': 'fixed', 'lines': [[i, have, want] for i, have, want in wrong], 'left': self.left()})
        return done

    @_soft('')
    def g6_keep_cheap(self, name: str, args: dict[str, Any]) -> str:
        cart = self.roles.get('cart')
        cat_key = self.category_key()
        if not (G6_ON and G6_KEEP_CHEAP) or name != cart or self.brief.get('pick') != 'cheapest' or not cat_key:
            return ''
        props = (self.schemas.get(cart) or {}).get('properties') or {}
        if any((isinstance((props.get(k) or {}).get('enum'), list) and v in props[k]['enum'][1:] for k, v in args.items())):
            return ''
        label = lambda i: str((self.rows.get(i) or {}).get(cat_key) or '')
        new = [v for v in _strings(args) if v in self.rows and v not in self.cart_ids()]
        for ident in new:
            number = self.owner_of(label(ident))
            price = self.price_of(ident)
            if not number or price is None:
                continue
            for line in self.cart_ids():
                have = self.price_of(line)
                if line in new or self.owner_of(label(line)) != number or have is None or have >= price:
                    continue
                if self.sold_out(line) or not self.buyable(line) or not self.states_needs(line, number):
                    continue
                last = next((e for e in reversed(self.trace) if e.get('kind') == 'check' and line in (e.get('cart') or [])), None)
                if last and isinstance(last.get('got'), dict) and last['got'].get('ok') is False:
                    continue
                mark = f'{ident}>{line}'
                if mark in self.g6_dearer_marks:
                    continue
                self.g6_dearer_marks.add(mark)
                self.trace.append({'kind': 'd6', 'fix': 'G6-keep-cheap', 'in': ident, 'line': line, 'price': price, 'have': have})
                return G6_DEARER.format(ident=ident, price=price, line=line, have=have)
        return ''

    def g6_extra_plans(self) -> list[tuple[int, Any, list[str], str]]:
        cat_key = self.category_key()
        ids = [i for i in self.cart_ids() if (self.held_units(i) or self.cart_lines.get(i) or 0) > 0]
        label = {i: str((self.rows.get(i) or {}).get(cat_key) or '') for i in ids}
        owner = {i: [n for n, it in enumerate(self.items, 1) if self.owns(it, label[i])] for i in ids}
        price = lambda i: self.price_of(i) if self.price_of(i) is not None else float('inf')
        plans = []
        for n, item in enumerate(self.items, 1):
            lines = [i for i in ids if owner[i] == [n]]
            if len(lines) <= item.qty:
                continue
            good = sorted((i for i in lines if self.buyable(i) and self.states_needs(i, n)), key=price)
            keep = good[0] if good else max(lines, key=lambda i: self.g6_cart_step.get(i, -1))
            plans.append((n, item, lines, keep))
        return plans

    @_soft('')
    def g6_buy_gate(self) -> str:
        cart = self.roles.get('cart')
        plans = self.g6_extra_plans() if G6_ON and G6_EXTRA and cart and self.category_key() and not self.finished else []
        if plans and not self.g6_extra_held and self.left() >= 3:
            self.g6_extra_held = True
            self.trace.append({'kind': 'd6', 'fix': 'G6-extra', 'part': 'hold', 'plans': [[n, lines, keep] for n, _, lines, keep in plans], 'left': self.left()})
            said = '; '.join((f"item {n} ({item.name}, quantity {item.qty}) has {len(lines)} lines: " + ', '.join((f'{i} at {self.price_of(i):g}' if self.price_of(i) is not None else i for i in lines)) + f'. Keep {keep}, the cheapest that meets the requirements in force' for n, item, lines, keep in plans))
            return 'Not run yet (no step used). ' + said + ". Take the other line off with the cart tool's own way to take off units, then check out."
        if plans and self.left() >= 2:
            drop = [i for _, _, lines, keep in plans for i in lines if i != keep]
            lines = {i: (self.held_units(i) or self.cart_lines.get(i, 1)) for i in self.cart_ids() if i not in drop}
            calls = self.cart_calls(lines, drop)
            if calls and len(calls) + 1 <= self.left():
                for call in calls:
                    faults: list[str] = []
                    call = _shape(call, self.schemas.get(cart), 'args', faults)
                    reply = self.act(cart, call) if not faults else None
                    if reply is None or self.finished:
                        break
                    self.note_cart(cart, call)
                    self.cart_said = _dump(reply.get('observation'))
                    self.observe(cart, reply.get('observation'))
                self.trace.append({'kind': 'd6', 'fix': 'G6-extra', 'part': 'trimmed', 'drop': drop, 'left': self.left()})
            else:
                self.trace.append({'kind': 'd6', 'fix': 'G6-extra', 'part': 'no_room', 'drop': drop, 'left': self.left()})
        self.g6_last_view()
        return ''

    @_soft(None)
    def g6_last_view(self) -> None:
        if G6_ON and self.buys and self.left() == 2 and not self.finished:
            if not self.anchor_done:
                self.anchor_view()
            if self.left() == 2:
                self.g6_view_unread()

    def g6_override_props(self, ident: str, number: int) -> list[str]:
        mine = [need.split(':', 1)[0] for n, need in self.needs_now() if n == number]
        return [prop for prop, _ in self.overrides(ident) if any((_same_prop(want, prop) for want in mine))]

    def g6_override_pick(self, line: str, number: int, props: list[str], lines: dict[str, int], pool: list[str]) -> str | None:
        cap = self.budget if isinstance(self.budget, (int, float)) and not isinstance(self.budget, bool) else None
        for cand in pool:
            if cand in lines or cand not in self.full or not self.buyable(cand) or self.price_of(cand) is None or not self.states_needs(cand, number):
                continue
            if self.owner_of(str((self.rows.get(cand) or {}).get(self.category_key()) or '')) != number or self.g6_override_props(cand, number):
                continue
            planned = {**{i: n for i, n in lines.items() if i != line}, cand: lines[line]}
            costs = [(self.price_of(i) or 0.0) * n for i, n in planned.items()]
            if cap is not None and (any((c > cap for c in costs)) if self.brief.get('budget_scope') == 'each' else sum(costs) > cap):
                continue
            if self.bound and self.g6_planned_fit_faults(list(planned)):
                continue
            return cand
        return None

    @_soft(None)
    def g6_override_finish(self) -> None:
        cat_key = self.category_key()
        if not G6_ON or self.finished or not self.roles.get('cart') or not cat_key or self.left() < 2:
            return
        lines = {i: (self.held_units(i) or self.cart_lines.get(i, 1)) for i in self.cart_ids()}
        flagged = []
        for line in lines:
            number = self.owner_of(str((self.rows.get(line) or {}).get(cat_key) or ''))
            props = self.g6_override_props(line, number) if number else []
            if props:
                flagged.append((line, number, props))
        if not flagged:
            return
        line, number, props = flagged[0]
        cheap = lambda ids: sorted(ids, key=lambda i: self.price_of(i) or 0.0)
        pick = self.g6_override_pick(line, number, props, lines, cheap(self.item_ids(number)))
        verdict = None
        if not pick and self.model_room() > CALL_FLOOR and self.judges(SPEND_HARD):
            said = self.check_cart(list(lines), SPEND_HARD)
            verdict = self.verdicts.get(self.check_key(list(lines)))
            last = next((e for e in reversed(self.trace) if e.get('kind') == 'check'), None) if said else None
            better = [str(b) for b in _items(((last or {}).get('got') or {}).get('better'))]
            pick = self.g6_override_pick(line, number, props, lines, [b for b in better if b in self.rows])
        mark = {'kind': 'd6', 'fix': 'G6-override', 'line': line, 'props': props, 'pick': pick, 'check': verdict}
        calls = self.cart_calls({**{i: n for i, n in lines.items() if i != line}, pick: lines[line]}, [line]) if pick else None
        if not calls or len(calls) + 1 > self.left():
            self.trace.append({**mark, 'swapped': False})
            return
        tool = self.roles['cart']
        for args in calls:
            faults: list[str] = []
            args = _shape(args, self.schemas.get(tool), 'args', faults)
            reply = self.act(tool, args) if not faults else None
            if reply is None or self.finished:
                break
            self.note_cart(tool, args)
            self.observe(tool, reply.get('observation'))
        self.trace.append({**mark, 'swapped': True})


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
        return plan if plan and plan[3] is not None and plan[1] < plan[0] <= G8_SPAN * plan[1] else None

    def g8_query(self, name: str, args: dict[str, Any]) -> str:
        plan = self.value_template()
        field = plan[2] if plan and plan[0] == name else None
        return str(args.get(field) or '').strip() if field else ''

    def g8_read_on(self, name: str, args: dict[str, Any], plan: tuple[int, int, str, Any], pages: int, stop_at: int | None=None) -> list[tuple[Any, Any, str]]:
        param, value = plan[2], plan[3]
        out: list[tuple[Any, Any, str]] = []
        while value is not None and len(out) < pages and self.g8_room(1) and (stop_at is None or self.step + 1 < stop_at):
            faults: list[str] = []
            call = _shape({**args, param: value}, self.schemas.get(name), 'args', faults)
            if faults:
                break
            reply = self.act(name, call)
            if reply is None:
                break
            seen = reply.get('observation')
            self.observe(name, seen)
            self.g8_spent += 1
            text = self.show(seen)
            self.read_cache[name + _dump(call)] = (self.version, self.step, text)
            out.append((value, seen, text))
            after = self.paging(name, seen)
            value = after[3] if after else None
        return out

    @_soft(None)
    def g8_value_pages(self, tool: str, args: dict[str, Any], seen: Any, stop_at: int, number: int) -> list[str] | None:
        if not self.g8_long() or self.clock() > G8_PAGE_BY:
            return None
        item = self.items[number - 1]
        noun = item.name if len(item.name.split()) <= 3 else ' '.join(item.name.split()[-2:])
        query = self.g8_query(tool, args)
        plan = self.g8_narrowed(tool, seen)
        if not query or _words(query) == _words(noun) or not plan:
            return None
        pages = self.g8_read_on(tool, args, plan, G8_OPEN_PAGES, stop_at - (len(self.items) - number))
        if not pages:
            return None
        self.trace.append({'kind': 'd6', 'fix': 'G8-pages', 'item': number, 'query': query[:60], 'pages': len(pages), 'count': plan[0]})
        return [f'next page ({plan[2]}={_dump(v)}): {t}' for v, _, t in pages]

    def g8_values(self, number: int) -> list[str]:
        refs = {need for _, need in self.refs}
        out: list[str] = []
        for owner, need in self.needs_now():
            if owner != number or need in refs or ':' not in need:
                continue
            value = need.split(':', 1)[1].strip().lower()
            if value and len(value.split()) <= 3 and not re.search(OPEN_NOT, value, re.I) and value not in out:
                out.append(value)
        return out

    def g8_picks(self, observations: list[Any]) -> tuple[int, list[str]]:
        cat_key = self.category_key()
        rows: list[str] = []
        for seen in observations:
            rows += [i for i, _ in self.records_in(seen) if i not in rows]
        owner: dict[str, int] = {}
        for ident in rows:
            label = str((self.rows.get(ident) or {}).get(cat_key) or '') if cat_key else ''
            owner[ident] = next((n for n, it in enumerate(self.items, 1) if label and self.owns(it, label)), 0)
        counts: dict[int, int] = {}
        for number in owner.values():
            if number:
                counts[number] = counts.get(number, 0) + 1
        target = max(counts, key=lambda n: (counts[n], -n)) if counts else 0
        cap = self.budget if isinstance(self.budget, (int, float)) and not isinstance(self.budget, bool) else None
        cart = set(self.cart_ids())
        pool = [i for i in rows if i not in self.full and i not in self.opened and i not in cart and self.buyable(i) and (not target or owner[i] == target) and (cap is None or self.price_of(i) is None or self.price_of(i) <= cap)]
        values = self.g8_values(target) if target else []

        def hits(ident: str) -> int:
            text = ' '.join((str(v) for v in (self.rows.get(ident) or {}).values() if isinstance(v, str))).lower()
            return sum((1 for v in values if re.search('(?<![a-z0-9])' + re.escape(v) + '(?![a-z0-9])', text)))
        cheapest = self.brief.get('pick') == 'cheapest'

        def price(ident: str) -> float:
            figure = self.price_of(ident)
            return figure if figure is not None and cheapest else 0.0
        fit = self.g8_fit_rank(target) if target else (lambda ident: 1)
        pool.sort(key=lambda i: (fit(i), -hits(i), price(i), rows.index(i)))
        return (target, pool[:G8_OPENS])

    @_soft('')
    def g8_burst(self, name: str, args: dict[str, Any], observation: Any) -> str:
        if not self.g8_long() or name != self.roles.get('search') or self.finished or self.clock() > G8_BY:
            return ''
        plan = self.paging(name, observation)
        mark = name + _dump(args)
        if not plan or plan[0] <= plan[1] or mark in self.g8_marks or self.left() - self.tail() <= self.max_steps // G8_LATE:
            return ''
        param = plan[2]
        given = args.get(param)
        later = given not in (None, 0, 1) if isinstance(given, int) and not isinstance(given, bool) else bool(str(given or '').strip())
        opens_ok = self.g8_room(G8_OPENS)
        run_ok = later and plan[3] is not None and self.g8_run_spent < self.max_steps // G8_RUN_SHARE
        if not opens_ok and not run_ok:
            return ''
        self.g8_marks.add(mark)
        if not isinstance(getattr(self, 'paged_obs', None), list):
            self.paged_obs = []
        pages: list[tuple[Any, Any, str]] = []
        run: list[tuple[Any, Any, str]] = []
        narrowed = self.g8_narrowed(name, observation)
        if narrowed and not later and not self.paged_obs and self.brief.get('pick') not in ('cheapest', 'most', 'least') and self.g8_room(G8_TURN_PAGES + G8_OPENS):
            pages = self.g8_read_on(name, args, narrowed, G8_TURN_PAGES)
            self.paged_obs += [seen for _, seen, _ in pages]
        elif run_ok:
            run, _ = self.g8_run(name, args, observation)
            self.paged_obs += [seen for _, seen, _ in run]
        target, picks = self.g8_picks([observation] + list(self.paged_obs)) if opens_ok else (0, [])
        before = self.step
        read = self.fill_facts(picks, self.tail() + G8_KEEP) if picks else []
        self.g8_spent += max(0, self.step - before)
        opened = [i for i in picks if i in self.full]
        if pages or opened or run:
            self.trace.append({'kind': 'd6', 'fix': 'G8-burst', 'query': (self.g8_query(name, args) or _dump(args))[:60], 'item': target, 'pages': len(pages), 'run': len(run), 'opened': opened, 'spent': self.g8_spent, 'run_spent': self.g8_run_spent})
        text = ''
        if pages:
            text += '\n[Cairn read the next page of this search itself, one step]\n' + '\n'.join((f'{param}={_dump(v)}: {t}' for v, _, t in pages))
        if run:
            served = target or next((n for n in range(1, len(self.items) + 1) if any(i in self.item_ids(n) for _, seen, _ in run for i, _ in self.records_in(seen))), 0)
            rank = self.g8_fit_rank(served) if served else (lambda ident: 1)
            lines = [self.g8_row_line(i, rank) for _, seen, _ in run for i, _ in self.records_in(seen)]
            last = self.paging(name, run[-1][1])
            text += f'\n[Cairn read the next {len(run)} page' + ('s' if len(run) > 1 else '') + f' of this search itself ({param}=' + ', '.join((_dump(v) for v, _, _ in run)) + '), one step a page; their rows in short:]\n' + '\n'.join(lines)
            if last and last[3] is not None:
                text += f'\n[Cairn] more rows follow with {param}={_dump(last[3])}.'
        if read:
            text += "\n[Cairn opened the best unread rows of this search itself, one step each. A word in a title or text is not an attribute: a listing fits only if its own record states every requirement]\n" + '\n'.join(read)
        return text

    def g8_devices(self, part: int, main: int) -> list[str]:
        cart = [i for i in self.cart_ids() if i in self.item_ids(main)]
        if cart:
            return cart
        values = self.g8_values(main)
        if not values:
            return []
        cap = self.budget if isinstance(self.budget, (int, float)) and not isinstance(self.budget, bool) else None
        out = []
        for ident in self.item_ids(main):
            record = self.full.get(ident)
            if not record or not self.buyable(ident) or (cap is not None and (self.price_of(ident) or 0) > cap):
                continue
            text = _dump(record).lower()
            if all(re.search('(?<![a-z0-9])' + re.escape(v) + '(?![a-z0-9])', text) for v in values):
                out.append(ident)
        return out[:G8_DEVICES] if len(out) <= G8_DEVICES else []

    def g8_fit_rank(self, number: int) -> Any:
        index = self.fit_index()
        marks = index['marks']
        anchors: list[tuple[str, str]] = []
        for part, main in self.bound:
            if number == part:
                anchors += [('part', d) for d in self.g8_devices(part, main)]
            elif number == main:
                anchors += [('device', i) for i in self.cart_ids() if i in self.item_ids(part)]
        if not anchors:
            return lambda ident: 1

        def works(piece: str, device: str) -> int:
            codes = set((marks.get(device) or {}).get('codes') or [])
            fits = self.fit_set(piece, index)
            if not codes or not fits:
                return 1
            if any(_code_hit(p, c) for p in (marks.get(piece) or {}).get('bars') or [] for c in codes):
                return 2
            return 0 if any(_code_hit(p, c) for p in fits for c in codes) else 2

        def rank(ident: str) -> int:
            got = [works(ident, other) if role == 'part' else works(other, ident) for role, other in anchors]
            return 0 if 0 in got else 2 if got and all(g == 2 for g in got) else 1
        return rank

    def g8_row_line(self, ident: str, rank: Any) -> str:
        row = self.rows.get(ident) or {}
        title = self.title_key()
        cat_key = self.category_key()
        price = self.price_of(ident)
        parts = [str(row.get(title) or '')[:G8_RUN_TITLE] if title else '', f'price {price:g}' if price is not None else '', str(row.get(cat_key) or '') if cat_key else '', 'in stock' if self.buyable(ident) else 'NOT BUYABLE']
        fits = sorted(self.fit_set(ident, self.fit_index()))
        if fits:
            parts.append('says it fits ' + ', '.join(fits[:3]) + (' (fits the device it must go with)' if rank(ident) == 0 else ''))
        return f'{ident}: ' + ' | '.join((p for p in parts if p))

    def g8_run(self, name: str, args: dict[str, Any], observation: Any) -> tuple[list[tuple[Any, Any, str]], int]:
        cat_key = self.category_key()
        rows = [i for i, _ in self.records_in(observation)]
        owners = [next((n for n, it in enumerate(self.items, 1) if cat_key and self.owns(it, str((self.rows.get(i) or {}).get(cat_key) or ''))), 0) for i in rows]
        counts = {n: owners.count(n) for n in owners if n}
        target = max(counts, key=lambda n: (counts[n], -n)) if counts else 0
        rank = self.g8_fit_rank(target) if target else (lambda ident: 1)
        plan = self.paging(name, observation)
        param, value = plan[2], plan[3]
        out: list[tuple[Any, Any, str]] = []
        while value is not None and len(out) < G8_RUN_PAGES and not self.finished:
            if self.g8_run_spent + 1 > self.max_steps // G8_RUN_SHARE or self.left() - self.tail() - 1 < G8_KEEP or self.rushed() or self.clock() > G8_BY:
                break
            faults: list[str] = []
            call = _shape({**args, param: value}, self.schemas.get(name), 'args', faults)
            if faults:
                break
            reply = self.act(name, call)
            if reply is None:
                break
            seen = reply.get('observation')
            self.observe(name, seen)
            self.g8_run_spent += 1
            self.read_cache[name + _dump(call)] = (self.version, self.step, self.show(seen))
            out.append((value, seen, ''))
            after = self.paging(name, seen)
            value = after[3] if after else None
            found = [i for i, _ in self.records_in(seen) if target and i in self.item_ids(target) and self.buyable(i) and rank(i) == 0]
            if found:
                break
        return out, target


class Cairn(_G1Opening, _G2Cheapest, _G3Fit, _G4Chains, _G5Notices, _G6Endgame, _G8Burst):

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
        self.line_holds = 0
        self.bound: list[tuple[int, int]] = []
        self.fit_holds = 0
        self.cheap_holds = 0
        self.override_held: set[str] = set()
        self.cheap_marks: set[str] = set()
        self.searched: list[dict[str, Any]] = []
        self.link_searches = 0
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
        self.hunt_mark = ''
        self.hunt_tried: dict[int, set[str]] = {}
        self.page_args: dict[str, str] = {}
        self.page_queries: dict[str, set[str]] = {}
        self._g1_init()
        self._g2_init()
        self._g3_init()
        self._g4_init()
        self._g5_init()
        self._g6_init()
        self._g8_init()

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
                self.trace.append({'kind': 'row_id', 'sent': value, 'id': hits[0]})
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
        return (2 if talk and self.msg_used < self.msg_limit and self.gate_due('order') else 1) + self.g6_tail_extra()

    def judges(self, limit: float=SPEND_SOFT) -> list[str]:
        if self.cost <= limit and self.cost + HEAVY_ROOM <= SPEND_HARD:
            return [HEAVY, LIGHT]
        return [LIGHT] if self.cost <= SPEND_HARD else []

    def think(self, messages: list[dict[str, Any]], models: list[str], max_tokens: int, tools: list[dict[str, Any]] | None=None) -> dict[str, Any] | None:
        for model in models:
            if self.calls >= ALL_CALLS:
                return None
            if self.model_room() < CALL_FLOOR:
                self.trace.append({'kind': 'late_call_skipped', 'at': round(self.clock(), 1)})
                return None
            self.calls += 1
            tries = 0
            while True:
                message, status = self.call_model(model, messages, max_tokens, tools)
                if message is not None:
                    return message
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
        for model in models:
            message = self.think([{'role': 'user', 'content': prompt}], [model], max_tokens)
            got = _json_obj((message or {}).get('content'))
            if got is not None:
                return got
            if self.broke or self.no_credit or self.calls >= ALL_CALLS:
                return None
        return None

    def act(self, name: str, args: dict[str, Any]) -> dict[str, Any] | None:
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
                self.g4_note_keys(name, data.get('observation')) if G4_ON else None
                seen = data.get('observation')
                self.note_read(name, args, seen)
                self.g9_note(name, args, seen)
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
            if not any((text in item.musts for item in self.items)):
                key = _words(text.split(':')[0])
                text = next((m for item in self.items for m in item.musts if _words(m.split(':')[0]) == key), text)
            number = next((n for n, item in enumerate(self.items, 1) if text in item.musts), 1)
            if text and (number, text) not in self.refs:
                self.refs.append((number, text))
        if G4_ON:
            self.g4_request_refs()
            self.g4_cond_cut()
            self.g4_fit_scope()
            self.g4_ref_scope()
        self.unmix()
        if G4_ON:
            self.g4_unmix_words()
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
        if G3_ON:
            self.g3_stated_musts()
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
            self.trace.append({'kind': 'unmix', 'item': number, 'moved': moved})

    def described(self, number: int, need: str) -> bool:
        if need in [m for _, m in self.refs] or need in [str(x) for x in _items(self.brief.get('lookups'))]:
            return False
        prop, _, value = need.partition(':')
        if not prop.strip() or (self.g4_short_value(need, value) if G4_ON else len(re.findall('[a-z0-9]+', value.lower())) < 4):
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
        parts = []
        many = len(self.items) > 1
        for number, item in enumerate(self.items, 1):
            live = [m for m in item.musts + item.told if m not in item.dropped and not self.g5_ghost(number, m)]
            told = [m for m in live if self.described(number, m)]
            needs = [(self.g4_paired(m) or self.g4_text(m) + self.g4_ref_note(m)) if G4_ON else self.g4_text(m) + (f' (the page it points at gives: {self.ref_values[m]})' if m in self.ref_values else '') for m in live if m not in told]
            head = f'item {number}: {item.name}' if many else f'item: {item.name}'
            if item.shelf:
                head += f' (store label: {item.shelf})'
            head += f', quantity {item.qty}'
            text = head + '; requirements: ' + ('; '.join(needs) if needs else 'none beyond the kind of product')
            if told:
                text += "; described in the shopper's words, which no listing attribute states (decides nothing): " + '; '.join(told)
            text += self.g5_ghost_tail(number, item)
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
        parts += self.g4_cond_lines() if G4_ON else []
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
        live = {need for _, need in self.needs_now()}
        lookups = self.g4_lookups([need for _, need in self.refs if need in live and need not in self.ref_values])
        if lookups and self.buys == 0:
            text += '\n[resolve first: open the listing each of these points at, and every listing its page refers to; the last page gives the value] ' + ' | '.join(lookups[:3])
        if self.leads:
            text += '\n[review candidates] ' + ', '.join(self.leads)
        plan = self.fit_plan() if self.bound and self.buys == 0 else ''
        if plan:
            text += '\n' + plan
        text += self.g3_car_note()
        text += self.g3_unkeyed_note()
        self.g3_name_musts()
        if self.notes:
            text += '\n[changes so far] ' + ' | '.join(self.notes[-4:])
        text += '\n[ledger]\n' + self.ledger()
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
        self.g6_note_view(name, observation)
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
        if shape['count'] and (isinstance(observation[shape['count']], bool) or not isinstance(observation[shape['count']], int)):
            shape['count'] = None
        shape['next_arg'] = shape['next_arg'] or self.g5_page_arg(name, observation, shape)
        self.shapes[name] = shape
        self.price_key = self.price_key or shape['price']
        self.stock_key = self.stock_key or shape['stock']
        self.trace.append({'kind': 'shape', 'tool': name, 'shape': shape})
        return shape

    def paging(self, name: str, observation: Any) -> tuple[int, int, str, Any] | None:
        observation = self.g5_unwrap(name, observation) or observation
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
        prices = [self.price_of(i) for i, _ in self.records_in(observation)]
        return len(prices) >= 3 and None not in prices and all((a <= b for a, b in zip(prices, prices[1:])))

    def more_pages(self, name: str, args: dict[str, Any], observation: Any) -> str:
        self.paged_obs = []
        pick = self.brief.get('pick')
        plan = self.paging(name, observation) if pick in ('cheapest', 'most', 'least') else None
        if not plan:
            return ''
        count, shown, param, value = plan
        given = args.get(param)
        later = given not in (None, 0, 1) if isinstance(given, int) and (not isinstance(given, bool)) else bool(str(given or '').strip())
        if value is None or later or count <= shown:
            return ''
        ceiling = self.g2_ceiling(name, args, observation, plan)
        if ceiling:
            return ceiling
        if pick == 'cheapest' and self.price_sorted(observation):
            return ''
        pages = -(-(count - shown) // shown)
        whole = self.g2_whole_pool(name, args, observation, plan, pages)
        if whole:
            return whole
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
        self.trace.append({'kind': 'pages', 'tool': name, 'read': len(texts)})
        rest = f"\n[Cairn] {count} listings matched and Cairn has read {shown * (len(texts) + 1)} rows of them; narrow the search with the requirement's value or page on to see the rest." if value is not None and texts else ''
        return '\n[Cairn read the next pages of this search itself, one step a page]\n' + '\n'.join(texts) + rest if texts else ''

    def cap_ignored(self, name: str, args: dict[str, Any], observation: Any) -> str:
        props = (self.schemas.get(name) or {}).get('properties') or {}

        def priced(key: str) -> bool:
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

    def cheapest_here(self, observations: list[Any]) -> str:
        if self.brief.get('pick') != 'cheapest' or not self.price_key:
            return ''
        found = {i for seen in observations for i, _ in self.records_in(seen)}
        rows = [(self.price_of(i), i) for i in found if self.buyable(i) and self.price_of(i) is not None]
        if len(rows) < 2:
            return ''
        return '\n[Cairn] buyable rows here, cheapest first: ' + ', '.join((f'{i} ({p:g})' for p, i in sorted(rows)[:6]))

    def wider_hold(self) -> str:
        if self.wider_held or self.brief.get('pick') != 'cheapest' or self.left() < (G2_WIDER_LEFT if self.g2_swept else 14) + 2 * len(self.items):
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
        if texts:
            self.trace.append({'kind': 'fill_facts', 'n': len(texts)})
        return texts

    def show_links(self, ids: list[str], keep: int) -> None:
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
                self.trace.append({'kind': 'list_below', 'line': line, 'price': price, 'limit': limit, 'rows': len(rows)})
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
        self.g2_list_cheaper(cart)
        self.list_below(cart)
        picks: list[str] = []
        room = self.compare_room() if self.compare_facts() is True else 0
        for line in cart:
            price = self.price_of(line)
            kind = str((self.rows.get(line) or {}).get(cat_key) or '').strip().lower()
            if price is None or not kind:
                continue
            pool = [i for i in self.seen_order if i not in cart and i not in self.full and self.buyable(i) and (str((self.rows.get(i) or {}).get(cat_key) or '').strip().lower() == kind) and ((self.price_of(i) if self.price_of(i) is not None else float('inf')) < price)]
            pool.sort(key=lambda i: self.price_of(i) or 0.0)
            lowest = [i for i in pool if i in self.value_rows][:1]
            pool = lowest + [i for i in pool if i not in lowest]
            pool = self.g2_fit_first(line, pool) or pool
            picks += [i for i in pool[:room or 2] if i not in picks]
        return self.fill_facts(picks[:room * len(cart) if room else min(6, CHEAPER_OPENS * max(1, len(cart)))], self.g6_cheaper_keep(picks))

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

    def rows_of_item(self, number: int) -> int:
        cat_key = self.category_key()
        item = self.items[number - 1]
        return sum((1 for row in self.rows.values() if not cat_key or self.owns(item, str(row.get(cat_key) or ''))))

    @_soft('')
    def hunt_cheaper(self) -> str:
        self.g2_pool_finish()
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
        fresh_total += self.g2_unread_first(tool, room)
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
        tried = self.hunt_tried.setdefault(number, set())
        noun, _ = self.hunt_words(number)
        values = [value for value, _ in self.value_words(number)]
        forms = self.value_forms(number)
        spent = gained = idle = 0
        issued = refused = False

        def run(query: str, whole: bool=True) -> bool:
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
                spent += self.g2_size_first(number, tool, base, field, query, values, forms, rows, room - spent, tried)
                page = self.paging(tool, seen)
                if not page or page[3] is None or (new < self.g2_page_new() and page[0] > HUNT_WHOLE):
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
            tries = self.g2_tries(number, values, noun, tries) or tries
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
        used, more = self.g2_hunt_more(number, tool, base, field, room - spent, stem, values, forms, tried) if stem and not refused else (0, 0)
        spent, gained = spent + used, gained + more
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
            _, words = self.hunt_words(number)
            words = [w for w in words if f'{w} {stem}'.strip().lower() not in tried and w not in stem.lower().split()]
            words = self.g2_sizes_next(number, stem, tried) + ([] if self.g2_narrow else words)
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
        spent = 0
        for number in numbers if room >= 3 else []:
            item = self.items[number - 1]
            pairs = self.value_words(number)
            noun, words = self.hunt_words(number)
            tries = [f'{family} {value} {noun}'.strip() for family in self.series_for(number) for value in ([v for v, _ in pairs][:1] or [''])]
            tries += [f'{value} {noun}'.strip() for value, _ in pairs] + [value for value, _ in pairs if noun] + [f'{word} {noun}'.strip() for word in words[:HUNT_FIT_WORDS]] + ([noun] if noun else [])
            tries = self.g6_floor_tries(number, tries, [f'{value} {noun}'.strip() for value, _ in pairs])
            share = max(2, room // max(1, len(numbers)))
            used = 0
            for query in dict.fromkeys(tries):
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
            pool = self.g6_phrase_rank(number, pool)
            picks += pool[:HUNT_FIT_OPENS]
        read: list[str] = []
        for start in range(0, len(picks), HUNT_FIT_OPENS):
            if self.clock() > HUNT_BY + HUNT_GRACE:
                break
            read += self.fill_facts(picks[start:start + HUNT_FIT_OPENS], keep)
        self.trace.append({'kind': 'hunt_fits', 'pages': paged, 'searches': spent, 'opened': len(read)})
        return self.g6_fit_read(read)

    def unread_pages(self, tool: str, wanted: dict[int, set[str]], room: int) -> int:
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
        self.trace.append({'kind': 'page_arg', 'tool': name, 'arg': key})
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
        key = self.page_args.get(name)
        if not key or not fresh or not isinstance(args.get(key), int):
            return args
        props = (self.schemas.get(name) or {}).get('properties') or {}
        low = props.get(key, {}).get('minimum') if isinstance(props.get(key, {}).get('minimum'), int) else 1
        return {**args, key: low}

    @_soft('')
    def shorter_search(self, name: str, args: dict[str, Any], observation: Any) -> str:
        return self.shorter_rows(name, args, observation) + self.g8_burst(name, args, observation)

    def shorter_rows(self, name: str, args: dict[str, Any], observation: Any) -> str:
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
        short = ' '.join([w for w in text.split() if not _codes(w)][:2])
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
    def first_moves(self, least: int=OPEN_ITEMS) -> str:
        plan = self.value_template()
        if not plan or self.max_steps < OPEN_MIN_STEPS or len(self.items) < least:
            return ''
        tool, base, field = plan
        self.env_gap = OPEN_GAP
        shown: list[str] = []
        stop_at = self.step + self.left() - self.tail() - self.msgs_free() - OPEN_LATER * len(self.items) - HUNT_KEEP // 2
        for number, item in enumerate(self.items, 1):
            wanted = [m.split(':', 1)[1].strip() for m in item.musts if ':' in m and m not in [need for _, need in self.refs] and not self.g2_search_skip(m)]
            wanted = [w for w in wanted if w and len(w.split()) <= 3 and not re.search(OPEN_NOT, w, re.I)]
            noun = item.name if len(item.name.split()) <= 3 else ' '.join(item.name.split()[-2:])
            noun = self.g1_noun(item.name) or noun
            tries = list(dict.fromkeys(([' '.join(wanted[:2] + [noun])] if wanted else []) + [noun]))
            tries = self.g1_figure_tries(tool, field, number, wanted, noun, tries) or tries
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
                    paged = self.g1_open_pages(tool, args, seen, stop_at, number, query, noun)
                    shown += self.more_rows_for_keys(tool, args, seen, stop_at, number) if paged is None else paged
                    if self.rows_of_item(number) >= OPEN_EACH:
                        break
                else:
                    shown.append(f"{query}: {'the store refused the call: ' + self.show(seen) if _failed(seen) else 'no rows'}")
        shown += self.g1_pool_pass(stop_at)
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
        shown += self.g4_cond_sweep(stop_at) if G4_ON else []
        self.env_gap = ENV_GAP
        self.trace.append({'kind': 'first_moves', 'rows': len(self.rows), 'opened': len(self.full)})
        shown += ['read in full: ' + self.page_text(ident, record) for ident, record in self.full.items()]
        proof = self.evidence(list(self.full.values()))
        return '\n'.join(shown + ([proof] if proof else []))

    def page_text(self, ident: str, record: dict[str, Any]) -> str:
        block = _fact_block(record) or {}
        rest = {k: v for k, v in record.items() if v is not block and not isinstance(v, (dict, list))}
        return f'{ident}: attributes ' + _dump(_clip(block, 120))[:PAGE_ATTR_CHARS] + ' | ' + _dump(_clip(rest, 200))[:PAGE_REST_CHARS]

    def more_rows_for_keys(self, tool: str, args: dict[str, Any], seen: Any, stop_at: int, number: int) -> list[str]:
        burst = self.g8_value_pages(tool, args, seen, stop_at, number)
        if burst is not None:
            return burst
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
        lanes = self.g1_cheap_lanes(lanes) or lanes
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
            pool = self.g1_fit_first(ids, pool) or pool
            lanes.append(pool[:max(0, each - opened)])
            heads.append(max(0, 4 - opened))
        first = [lane[k] for k in range(4) for lane, head in zip(lanes, heads) if k < min(head, len(lane))]
        more = [lane[k] for k in range(each) for lane, head in zip(lanes, heads) if head <= k < len(lane)]
        cap = max(5, 2 * len(lanes) + 2)
        read = self.fill_facts(first[:cap][:8], 22)
        self.fill_facts((first[cap:] + more)[:max(0, 10 - len(read))], 30)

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
        mixing = bool(groups)
        while self.msgs_free() > 0 and (not self.finished) and (self.left() > 6) and (self.clock() < QUESTION_BY):
            batch = []
            if mixing and self.msgs_free() == 1 and self.listing and self.list_asks > 0:
                last = self.last_group()
                if len(last) > 1:
                    groups = []
                    self.trace.append({'kind': 'd6', 'fix': 'G7-last', 'items': last})
                    batch = self.ask_group(last, told, full=True)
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
                return (tool, keep, field)
        return None

    def value_words(self, number: int) -> list[tuple[str, bool]]:
        out = []
        told = self.items[number - 1].told
        for n, need in self.needs_now():
            if n != number or need in [m for _, m in self.refs] or ':' not in need or self.g2_search_skip(need):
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
                args = _shape({**base, field: ' '.join(words)}, self.schemas.get(tool), 'args', faults)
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
        self.trace.append({'kind': 'value_search', 'seen': [s[:200] for s in seen]})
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
        numbers = [n for n in self.plan_order if n in self.lanes] + [n for n in self.lanes if n not in self.plan_order]
        numbers = [n for n in numbers if self.lanes.get(n)]
        if free <= 0 or len(numbers) <= free:
            return []
        return [numbers[slot::free] for slot in range(free)]

    def last_group(self) -> list[int]:
        order = [n for n in self.plan_order if n in self.lanes] + [n for n in self.lanes if n not in self.plan_order]
        left = [n for n in order if any((_words(label) not in self.lane_used.get(n, set()) and (not self.told_about(n, label)) for label in self.lanes.get(n) or []))]
        return sorted(left, key=lambda n: (self.lane_found.get(n, 0) > 0, self.lane_spent.get(n, 0) > 0))

    def sentences_naming(self, item: Item) -> int:
        parts = [s for s in re.split('(?<=[.!?;])\\s+', self.request) if s.strip()]
        whole = _words(item.name)
        head = _stem(item.name.split()[-1]) if item.name.split() else set()
        found = sum((1 for s in parts if whole and _says_name(whole, s)))
        if found:
            return found
        return sum((1 for s in parts if head and head & _stem(s)))

    def ask_group(self, group: list[int], told: list[str], floor: int=6, full: bool=False) -> list[tuple[int, str, str]]:
        share = max(1, self.list_now() // len(group)) if self.list_now() < self.list_cap() and (not full) else max(MIX_LABELS, self.list_cap() // len(group))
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
            self.trace.append({'kind': 'lists_off', 'item': first})
            return batch
        if not answered:
            self.lane_used.setdefault(first, set()).add(_words(parts[0][1][0]))
        self.trace.append({'kind': 'mixed_ask', 'parts': parts, 'answered': answered})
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
        steps = LIST_STEPS if len(self.items) == 1 else LIST_STEPS_MIXED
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

    @staticmethod
    def g7_ends(labels: list[str]) -> list[str]:
        return [labels[0]] + labels[2:] + [labels[1]] if len(labels) >= 3 else list(labels)

    def ask_text(self, number: int, labels: list[str], shown: bool=False) -> str:
        if len(labels) >= 2:
            said = self.g7_ends(labels)
            return f"What {', '.join(said[:-1])} or {said[-1]} would you like for the {self.item_said(number)}?"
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
        used = self.lane_used.setdefault(number, set())
        if len(labels) == 1:
            used.add(_words(labels[0]))
            if crowded and self.listing:
                self.listing = False
                self.trace.append({'kind': 'lists_off', 'item': number})
            if new or not crowded:
                return
            if number not in self.one_product and self.name_parts(number):
                self.one_product.add(number)
                self.trace.append({'kind': 'one_product', 'item': number, 'said': self.item_said(number)})
                self.follow_up.insert(0, (number, labels, shown))
                return
            if not self.apart:
                alike = self.look_alikes(number, labels[0])
                if alike:
                    self.apart.setdefault(labels[0], {})[number] = alike
                    self.trace.append({'kind': 'apart', 'item': number, 'label': labels[0], 'from': alike})
                    self.follow_up.insert(0, (number, labels, False))
            return
        if crowded and not new:
            self.listing = False
            self.trace.append({'kind': 'lists_off', 'item': number})
            self.follow_up.insert(0, (number, labels[:1], False))
            return
        hit = self.answered_label(labels, new) if new else -1
        rest = [label for label in self.lanes.get(number) or [] if label not in labels]
        self.lane_misses[number] = 0 if hit >= 0 else self.lane_misses.get(number, 0) + 1
        if hit >= 0:
            done = [labels[0], labels[hit]] if hit else labels[:1]
            ahead = [label for label in labels if label not in done]
        else:
            done = labels[:1]
            ahead = labels[3:] + labels[2:3] + labels[1:2]
        used.update((_words(label) for label in done))
        self.lanes[number] = ahead + rest
        self.trace.append({'kind': 'list_settled', 'item': number, 'done': done, 'next': ahead[:4], 'd6': 'G7-ends'})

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
            self.trace.append({'kind': 'adopted', 'item': orphans[0], 'labels': strays})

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
        for number, item in enumerate(self.items, 1):
            if words == _words(item.shelf or ''):
                score = 3.0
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
        return bool(label) and item in self.items and (self.owner_of(label) == self.items.index(item) + 1 or _words(label) == _words(item.shelf or ''))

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
        if len(self.items) > 1:
            hinted_items = [n for n in self.plan_order]
            named = {n: self.sentences_naming(item) for n, item in enumerate(self.items, 1)}
            self.plan_order = sorted(range(1, len(self.items) + 1), key=lambda n: (named[n] > 1, n not in hinted_items, -self.items[n - 1].qty, n))
            self.trace.append({'kind': 'd6', 'fix': 'G7-order', 'order': self.plan_order, 'named': named})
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
            lanes[number] = [x for x in lanes[number] if not re.fullmatch(G7_NOT_ASKED, _words(x))]
        self.trace.append({'kind': 'plan', 'ask': _clip(plan.get('ask'), 120), 'lanes': {n: v[:8] for n, v in lanes.items()}})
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
            reply = self.act(tool, args)
            if reply is None:
                break
            self.msg_used += 1
            answer = reply.get('observation')
            self.g5_ask_notes(tool, answer)
            words = self.spoken(answer)
            sent.append((number, text, words))
            self.done_log.append(f'step {self.step}: message to the shopper {text!r} -> reply {words[:300]!r} (cart then: {self.cart_mark()})')
            self.done_steps.append(self.step)
            self.trace.append({'kind': 'ask', 'q': text, 'a': words[:300]})
            if isinstance(answer, dict) and answer.get('error'):
                break
        return sent

    def take_heard(self, heard: dict[str, Any], told: list[str]) -> None:
        heard = self.g6_sift_heard(heard)
        many = len(self.items) > 1
        for entry in _items(heard.get('needs')):
            if not isinstance(entry, dict) or not str(entry.get('need') or '').strip():
                continue
            number = min(max(1, _count(entry.get('item')) or 1), len(self.items))
            need = str(entry['need']).strip()
            need = self.g1_trim_heard(need, number) or need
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
                hit = hit or self.g6_drop_match(item, str(entry['property']))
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
            self.trace.append({'kind': 'quiet_reply', 'a': sent[0][2][:80]})
            return {}
        self.hear_reads += 1
        prompt = HEAR + '\n\nITEMS:\n' + '\n'.join((f'item {n}: {it.name}' for n, it in enumerate(self.items, 1)))
        prompt += '\n\nQUESTIONS AND ANSWERS:\n' + '\n'.join((f"{i}. ({f'about item {n}' if n else 'about several items'}) Q: {q}\nA: {a}" for i, (n, q, a) in enumerate(sent, 1)))
        return self.g6_tag_heard(self.ask_json(prompt, list(models), 2500) or {}, sent)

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
        steps = [p for p in self.process if p['when'] == stage]
        if not steps or self.finished or (not self.gate_due(stage)):
            return (True, '')
        ending = {self.roles.get('buy'), self.roles.get('refuse')} - {None}
        tools = [f"- {t['function']['name']}: {t['function'].get('description', '')} | parameters: {_dump(t['function'].get('parameters') or {})}" for t in self.tools if t['function']['name'] not in ending]
        said: list[str] = []
        nudged = False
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
        self.g5_note_seen(got, lines)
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
            changed.append(f'dropped {target}')
        for entry in adds:
            item = self.items[min(max(1, _count(entry.get('item')) or 1), len(self.items)) - 1]
            need = str(entry['need']).strip()
            need = self.g1_trim_heard(need, self.items.index(item) + 1) or need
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
        summary = str(got.get('summary') or '').strip()
        if self.brief.get('pick') == 'cheapest' and (drops or gone or self.note_sold or any((c.startswith('budget now') for c in changed))):
            self.wider_held = False
            self.cheaper_marks = set()
        if changed or summary:
            self.version += 1
            self.recent = []
            self.notes.append(summary or '; '.join(changed))
        return (summary + (' (' + '; '.join(changed) + ')' if changed else '')).strip()

    def needs_now(self) -> list[tuple[int, str]]:
        out = []
        for number, item in enumerate(self.items, 1):
            for need in item.musts + item.told:
                if need not in item.dropped and not self.g5_ghost(number, need):
                    out.append((number, need))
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
        listed = self.g3_others(skip, limit) if G3_ON else None
        if listed is not None:
            return listed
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
            self.g3_fit_marks(marks[ident], text)
            for part, codes in marks[ident]['also']:
                notes.setdefault(part, set()).update(codes)
        self.fit_cached = (state, {'marks': marks, 'notes': notes})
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
        return [i for i in self.seen_order if cat_key and self.g3_owns(item, str((self.rows.get(i) or {}).get(cat_key) or ''))]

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
        if G3_ON and own and not named and self.g3_kin_series(namer, families, index):
            return False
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
            wanted = (set(marks[namer].get('named') or []) & families) or set(self.g3_kin_series(namer, families, index))
            good = [i for i in self.item_ids(carrier) if set(marks[i].get('fam') or []) & wanted and not self.sold_out(i) and i != carried][:4]
            faults.append(f"{carried} is of series {', '.join(sorted(set(marks[carried].get('fam') or []) & families))}, while {namer} takes {', '.join(sorted(wanted))}" + (f"; seen listings of that series: {', '.join(good)}" if good else f"; search that series with the item's words, or take another {self.items[main - 1].name} whose series the wanted lines carry"))
            faults[-1] += '' if good else self.g3_link_pairs(part, main, carried, namer, carrier, families, index)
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

    def fit_faults(self) -> list[str]:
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
            linked = self.link_faults(part, main, devices[0], parts, index)
            if linked:
                faults += linked
                continue
            codes = set(index['marks'].get(devices[0], {}).get('codes') or [])
            if not codes:
                continue
            barred = lambda i: set(index['marks'].get(i, {}).get('bars') or [])
            covers = lambda i: any((_code_hit(p, c) for p in self.fit_set(i, index) for c in codes)) and not any((_code_hit(p, c) for p in barred(i) for c in codes))
            for line in parts:
                fits = self.fit_set(line, index)
                if fits and (not covers(line)):
                    good = [i for i in self.item_ids(part) if covers(i) and (not self.sold_out(i)) and (i not in cart)][:4]
                    faults.append(f"{line} ({self.items[part - 1].name}) works with {', '.join(sorted(fits)[:4])}, not with {devices[0]} ({', '.join(sorted(codes))})" + (f"; seen parts of that kind that work with it: {', '.join(good)}" if good else '; no seen part of that kind works with it, so look for one or switch the device: ' + self.fit_plan(short=True)))
        faults += self.g3_pin_faults(cart, index)
        return faults

    def fit_plan(self, short: bool=False) -> str:
        if not self.bound:
            return ''
        index = self.fit_index()
        lines = self.g3_pin_lines(short)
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
        screened = self.g2_screened_sets(main, parts, index)
        if screened:
            return screened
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
        return [n for n, item in enumerate(self.items, 1) if any((self.g3_owns(item, label) for label in labels)) and (not any((self.g3_owns(item, label) for label in held)))]

    def states_needs(self, ident: str, number: int) -> bool:
        if G3_ON:
            return self.g3_states_needs(ident, number)
        block = _fact_block(self.full.get(ident) or {}) or {}
        for owner, need in self.needs_now():
            if owner != number:
                continue
            prop, _, value = need.partition(':')
            split = lambda text: set(re.sub('[,/;|]', ' ', _words(text)).split())
            words = split(value)
            if not words or words & {'not', 'no', 'least', 'most', 'under', 'over', 'unlike', 'different', 'min', 'max', 'minimum', 'maximum'}:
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
            fits = fits or self.g3_car_picks(number)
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
            self.trace.append({'kind': 'filled_line', 'item': number, 'line': pick})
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
                self.trace.append({'kind': 'shelf_parted', 'item': item.name, 'from': item.shelf, 'to': own[0]})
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

    def line_faults(self) -> list[str]:
        self.adopt_labels()
        cat_key = self.category_key()
        ids = [i for i in self.cart_ids() if (self.held_units(i) or 0) > 0]
        if not ids or not cat_key:
            return []
        label = {i: str((self.rows.get(i) or {}).get(cat_key) or '') for i in ids}
        known = {n for n, item in enumerate(self.items, 1) if any((self.g3_owns(item, str(r.get(cat_key) or '')) for r in self.rows.values()))}
        owner = {i: [n for n, item in enumerate(self.items, 1) if self.g3_owns(item, label[i])] for i in ids}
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
                fuller = self.fuller_label(n, label[i]) or self.g3_named_label(n, label[i])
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
        cat_key = self.category_key()
        if not cat_key:
            return []
        out = []
        for ident in self.cart_ids():
            have = self.held_units(ident) or 0
            owners = [n for n, item in enumerate(self.items, 1) if self.g3_owns(item, str((self.rows.get(ident) or {}).get(cat_key) or ''))]
            mine = [i for i in self.cart_ids() if (self.cart_lines.get(i, 1) or 0) > 0 and len(owners) == 1 and self.g3_owns(self.items[owners[0] - 1], str((self.rows.get(i) or {}).get(cat_key) or ''))]
            if have > 0 and len(owners) == 1 and (len(mine) == 1) and (have != self.items[owners[0] - 1].qty) and (not self.sold_out(ident)):
                out.append((ident, have, self.items[owners[0] - 1].qty))
        return out

    def fix_counts(self, wrong: list[tuple[str, int, int]], reserve: int=3) -> list[str]:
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
                calls.append({target: ident, count: want})
            elif mode:
                options = [str(o) for o in props[mode]['enum']]
                off = next((o for o in options if re.search('remov|delet|drop|clear|take', o, re.I)), options[1])
                on = next((o for o in options if o != off), options[0])
                calls += [{target: ident, mode: off, count: have}, {target: ident, mode: on, count: want}]
            else:
                return []
        if len(calls) + reserve > self.left():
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
        return '|'.join(sorted(ids)) + f'#{self.version}'

    def check_cart(self, ids: list[str] | None=None, limit: float=SPEND_SOFT) -> str:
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
        prompt += self.g3_alias_note(ids)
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
        better, unpaired = self.g3_review_unpaired(better, ids)
        text = 'A careful review says this cart is not right yet: ' + '; '.join(problems or ['see the requirements'])
        if better:
            text += '. Listings that look better: ' + ', '.join(better)
        text += unpaired
        return text + '. Fix the cart (or show the review is wrong by re-reading the records), then check out.'

    def refuse_trail(self) -> str:
        opened = self.g4_decline_open()
        if opened:
            return opened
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
        kept = (self.trails, self.trail_blocks)
        self.trails, self.trail_room = 0, self.g4_early_begin() if G4_ON else EARLY_TRAILS
        try:
            text, _ = self.trail(HUNT_BY)
        finally:
            (self.trails, self.trail_blocks), self.trail_room = kept, None
            self.g4_early_end()
        text += self.g4_ref_hunt() if G4_ON else ''
        self.trace.append({'kind': 'early_trail', 'left': self.left(), 'values': list(self.ref_values.values())[:3]})
        return text

    def page_read(self, ident: str) -> bool:
        page = self.roles.get('offer')
        return ident in self.opened and (not page or not self.single_target(page) or page in self.views.get(ident, ()))

    def trail(self, stop: float | None=None) -> tuple[str, bool]:
        live = {need for _, need in self.needs_now()}
        pending = self.g4_pending([need for _, need in self.refs if need in live and need not in self.ref_values])
        tool = self.roles.get('offer') or self.roles.get('open')
        target = self.single_target(tool)
        seen: list[str] = []
        lost: list[str] = []
        while pending and self.trails < min(self.g4_round_cap() if G4_ON else 6 if self.left() > 15 else 4, self.trail_room or 6) and (self.cost < SPEND_HARD) and (stop is None or self.clock() <= stop) and self.g4_go():
            self.trails += 1
            records = []
            for ident in reversed(self.seen_order):
                record = self.full.get(ident) or self.rows.get(ident) if self.page_read(ident) else None
                if record and len(records) < 45:
                    records.append(self.g4_marker(ident) + 'OPENED ' + _dump(_clip(record, 300))[:1400])
            for ident in reversed(self.seen_order):
                if len(records) >= 60:
                    break
                if not self.page_read(ident) or not (self.full.get(ident) or self.rows.get(ident)):
                    records.append('ROW ' + (_dump(_clip(self.full[ident], 120))[:700] if ident in self.full else _dump(_clip(self.rows.get(ident), 80))[:300]))
            prompt = TRAIL + '\n\nREQUIREMENTS WITH A VALUE ON ANOTHER LISTING:\n' + '\n'.join(self.g4_texts(pending))
            prompt += '\n\nRECORDS (newest first):\n' + '\n'.join(records)
            got = self.ask_json(prompt, [LIGHT] + ([HEAVY] if self.cost + HEAVY_ROOM <= SPEND_HARD else []), 4500) or {}
            self.trace.append({'kind': 'trail', 'pending': pending, 'got': _clip(got, 150)})
            reach: list[str] = []
            lost = []
            gaps: list[tuple[str, str]] = []
            for chain in _items(got.get('chains')):
                if not isinstance(chain, dict):
                    continue
                need = next((p for p in pending if p == str(chain.get('need') or '').strip()), None) or (pending[0] if len(pending) == 1 else None)
                need = need or self.g4_need(chain, pending)
                if not need:
                    continue
                links = [l for l in _items(chain.get('links')) if isinstance(l, dict)]
                ids = [str(l.get('id') or '').strip() for l in links]
                if self.g4_vet(need, links, ids, reach, lost, gaps, chain):
                    continue
                if chain.get('done') is True and links and all((self.page_read(i) for i in ids)) and str(chain.get('value') or '').strip():
                    self.ref_values[need] = str(chain['value']).strip()
                    self.version += 1
                    continue
                if links and all((self.page_read(i) for i in ids)) and (not str(links[-1].get('find') or '').strip()):
                    self.ref_values[need] = str(chain.get('value') or '').strip() or f'as stated on {ids[-1]}'
                    self.version += 1
                    continue
                closed = [i for i in ids if i in self.rows and not self.page_read(i)]
                if closed:
                    reach += [i for i in closed if i not in reach]
                else:
                    gap = next((l for l, i in zip(links, ids) if i not in self.rows), {})
                    about = str(gap.get('about') or '') or 'the listing it points at'
                    words = str(gap.get('find') or '').strip()
                    lost.append(f'{need} -> find {about}' + (f' (search: {words})' if words else ''))
                    gaps.append((about, words))
            self.g4_settle()
            self.g4_order_gaps(gaps) if G4_ON else None
            pending = [p for p in pending if p not in self.ref_values]
            if not reach and gaps and tool and target and (self.left() > self.g4_floor()) and (self.link_searches < 3):
                reach = self.find_link(*gaps[0])
                if self.trace and self.trace[-1].get('kind') == 'link_known':
                    seen.append(f"{self.trace[-1]['id']}: an opened page of the shop this chain names that shows the values its description gives; read the value from it")
                    lost = lost[1:]
            if not reach or not tool or (not target) or (self.left() < len(reach) + self.g4_tail()) or self.finished:
                break
            for ident in reach[:self.g4_open_cap(len(seen))]:
                if self.g4_read_before(ident, seen):
                    continue
                faults: list[str] = []
                args = _shape({target: ident}, self.schemas.get(tool), 'args', faults)
                if faults or self.rushed():
                    break
                reply = self.act(tool, args)
                if reply is None or self.finished:
                    break
                self.observe(tool, reply.get('observation'))
                seen.append(f'{ident}: ' + self.show(reply.get('observation'))[:1500])
                if self.g4_stop(ident):
                    break
        text = ''
        if seen:
            text += '[Cairn opened the pages a requirement points at]\n' + '\n'.join(seen) + '\n'
        if self.ref_values:
            text += '[values read from the pages requirements point at] ' + '; '.join((self.g4_paired(k) or f'{self.g4_text(k)} -> {v}' for k, v in self.ref_values.items())) + '\n'
        hold = bool(lost) and self.trail_blocks < (3 if self.left() > 15 else 2) and (self.left() > 5)
        if hold:
            self.trail_blocks += 1
            text += 'The order counts only after every page a requirement points at has been opened in full (a search row is not enough), following each page that refers to a further listing. Still to find and open: ' + ' | '.join(lost[:3]) + ". Search for it by its shop's name together with the values its description gives (the shop's other listings of that kind are not it), open the row of that shop whose page shows those values, apply the value its page gives, then check out." + (self.g4_search_note() if G4_ON else '')
        return (text, hold)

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

    def find_link(self, about: str, words: str) -> list[str]:
        walked = self.g4_walk(about, words)
        if walked is not None:
            return walked
        not_names = self.not_maker_keys()
        known: list[str] = []
        named = {w for ident in self.shop_rows(about, list(self.rows)) + self.opened_shop(about) for k, v in (self.rows.get(ident) or {}).items() if isinstance(v, str) and len(v.strip()) <= 40 and k not in not_names and v.strip().lower() not in NO_NAME for w in re.findall('[a-z0-9]{3,}', v.lower())}
        values = {w for w in re.findall('[a-z0-9]+', (words or about).lower()) if len(w) >= 3 or w.isdigit()} - named - {'the', 'and', 'with', 'from', 'that', 'comes', 'listing', 'page', 'its', 'for', 'of'}
        for ident in self.g4_unmarked(self.g3_link_opened(about, words)):
            stack, leaves = ([self.full.get(ident) or self.rows.get(ident) or {}], [])
            while stack:
                node = stack.pop()
                if isinstance(node, (dict, list)):
                    stack += list(node.values()) if isinstance(node, dict) else node
                else:
                    leaves.append(str(node))
            text = ' '.join(leaves).lower()
            if values and all((re.search('(?<![a-z0-9])' + re.escape(v) + '(?![a-z0-9])', text) for v in values)):
                self.trace.append({'kind': 'link_known', 'id': ident})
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
                self.trace.append({'kind': 'link_search', 'words': query[:80], 'rows': known[:4]})
                if self.link_seen[memo]:
                    break
        kind = {w for w in re.findall('[a-z0-9]{3,}', (words or about).lower())} - named - {'the', 'and', 'with', 'from', 'that', 'comes', 'listing', 'page', 'its', 'for'}

        def of_kind(ids: list[str]) -> list[str]:
            return [i for i in ids if not kind or kind & set(re.findall('[a-z0-9]{3,}', _dump(self.rows.get(i) or {}).lower()))]
        return self.g3_link_rows(of_kind(known) or of_kind(self.shop_rows(about, list(reversed(self.seen_order)))), about, words)

    def anchor_view(self) -> None:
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

    def offer_tool(self) -> str | None:
        return self.roles.get('offer') or self.roles.get('open')

    def reread_offers(self) -> str:
        tool = self.offer_tool()
        target = self.single_target(tool)
        if not tool or not target:
            return ''
        since = max(self.step - 2, self.refused_at)
        stale = [i for i in self.cart_ids() if self.offer_seen.get(i, -99) < since and i not in self.gone]
        stale = self.g6_reread_ids(stale)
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
        return self.g3_ovr_text('[Cairn] ' + '; '.join(lines[:3]) + '. Find that listing (search its maker, seller or kind), open its page, and keep the cart line only if that value meets the requirement; otherwise replace the line with a listing whose own attributes meet it, then check out.')

    def shows_need(self, ident: str, need: str) -> str:
        if G3_ON and not self.g3_in_shows:
            return self.g3_shows(ident, need)
        prop, _, value = need.partition(':')
        prop, value = prop.strip(), value.strip()
        if any((_same_prop(prop, p) for p, _ in self.overrides(ident))):
            return ''
        record = self.full.get(ident) or {}
        limited = self.g2_shows_limit(ident, record, prop, value, need)
        if limited is not None:
            return limited
        if not prop or not value or re.search(CHEAP_LIMIT, value.lower()) or any((need == n for _, n in self.refs)):
            return ''
        mine = self.g2_shows_need(ident, record, prop, value)
        if mine is not None:
            return mine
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
            fit = self.g2_fit_codes(number)
            if any((number in pair for pair in self.bound)) and fit is None:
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
                shown = [self.shows_need(ident, need) for need in mine] + self.g2_fit_note(ident, fit)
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
        self.g2_hold_note(found)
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
        text = f"[Cairn] Sold out now: {', '.join(lost)} (the store shows it cannot be bought). It will not come back, so do not open it again." + self.g5_swap_said()
        if picks and self.left() <= 6:
            return text + f" Few steps are left: in this turn add {picks[0]} at the requested quantity and remove the sold-out line (two calls), then check out. Other listings already read that appear to fit: {', '.join(picks[1:]) or 'none'}."
        if picks and self.brief.get('pick') == 'cheapest':
            return text + f" Listings already read that appear to fit that item instead, cheapest first: {', '.join(picks)}. The pick rule is the cheapest, so unless you have already seen the whole fitting set, run one search under {picks[0]}'s price (the search's maximum price, if it has one) before you swap the sold-out line for the cheapest fitting listing."
        if picks:
            return text + f" Listings already read that appear to fit that item instead: {', '.join(picks)}. In this turn take the sold-out line out of the cart and add {picks[0]} at the requested quantity, then check out."
        return text + ' Remove that line from the cart and add the best other listing that fits; search for one if none you have read fits.'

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
        for ident in self.g5_swap_pool():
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
        self.trace.append({'kind': 'swap', 'lost': lost, 'fits': fits})
        return (self.g5_swaps(lost, ranked) or ranked)[:4]

    def audit(self) -> str:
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
        records = []
        for ident in self.g6_audit_order():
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
        fits = (got or {}).get('fits')
        if not isinstance(fits, dict):
            return {}
        named = {str(k): [str(i) for i in _items(v) if str(i) in self.rows and (not self.sold_out(str(i)))][:4] for k, v in fits.items()}
        return {k: v for k, v in named.items() if v}

    def open_rows(self, rows: list[str]) -> bool:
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
                calls.append({target: ident, mode: props[mode]['enum'][1], **({count: have} if count else {})})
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
            calls.append({target: ident, **({mode: props[mode]['enum'][0]} if mode else {}), **({count: want} if count else {})})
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
            pick = self.g6_lead_pick(ids)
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
        if calls is None or len(calls) + 1 > self.left():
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
            keep = self.g6_widen_keep(keep)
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
        props = self.schemas.get(name, {}).get('properties') or {}
        if any((isinstance(s, dict) and isinstance(s.get('enum'), list) and (len(s['enum']) >= 2) for s in props.values())):
            return False
        return any((isinstance(s, dict) and 'integer' in _kinds(s) and (s.get('minimum') == 0) for s in props.values()))

    def whole_removal(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        spec = self.schemas.get(name, {}).get('properties') or {}
        count = next((k for k, v in spec.items() if isinstance(v, dict) and 'integer' in _kinds(v)), None)
        removal = any((isinstance((spec.get(k) or {}).get('enum'), list) and v in spec[k]['enum'][1:] for k, v in args.items()))
        ident = next((v for v in args.values() if isinstance(v, str) and v in self.cart_lines), None)
        return {**args, count: min(self.cart_lines[ident], spec[count].get('maximum', self.cart_lines[ident]))} if count and removal and ident and count not in args else args

    def note_cart(self, name: str, args: dict[str, Any]) -> None:
        self.g6_note_cart(args)
        self.cart_touched = True
        self.cart_at = self.step
        spec = self.schemas.get(name, {}).get('properties') or {}
        removal = False
        for key, value in args.items():
            options = (spec.get(key) or {}).get('enum')
            if isinstance(options, list) and len(options) >= 2 and (value in options[1:]):
                removal = True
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
        text = _dump(_clip(observation, SHOW_CHARS if self.records_in(observation) else TEXT_CHARS))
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
        if isinstance(spec.get('maxItems'), int):
            return spec['maxItems']
        if self.compare_bad:
            return max(2, min(self.compare_bad - 1, max(self.compare_ok, 2)))
        return max(4, self.compare_ok)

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
        self.trace.append({'kind': 'joined', 'ids': [i for _, i in picks]})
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
                kept = self.g3_text_keep(name, args, calls, index)
                if kept:
                    out.append((cid, kept))
                    continue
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
            shelf_note = self.g3_shelf_guard(name, args) if target else ''
            if shelf_note:
                out.append((cid, shelf_note))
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
            held = '' if ending else self.g6_cart_waste(name, args) or self.g6_qty_hold(name, args, calls, index) or self.g6_keep_cheap(name, args) or self.g6_last_removal(name, args, calls) or self.g6_react_hold(name, calls, index)
            if held:
                out.append((cid, held + '\nCart now: ' + self.cart_text()))
                continue
            fresh = name not in plain_jobs and self.query_is_new(name, args)
            asked_for = args
            args = self.first_look(name, args, fresh)
            if args != asked_for:
                trimmed += f"\n[Cairn] This is a new search, so Cairn asked for its first page ({_dump(asked_for)} was the call you sent)."
            args, trimmed = self.g9_gap(name, args, trimmed) or (args, trimmed)
            args = self.row_ids(name, args)
            if name == self.roles.get('search') and self.codes_dead and self.names_code(args):
                out.append((cid, 'Not run (no step used): this store\'s search found nothing for a model or part code. Search by words and values, list the category, and read the codes on the rows.'))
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
            if ending and self.left() > 2:
                if self.is_buy(name, args):
                    first = self.g4_chain_first() if G4_ON else None
                    if first and first[1]:
                        out.append((cid, 'Not run yet (no step used). ' + first[0] + '\nCart now: ' + self.cart_text()))
                        continue
                    hunted = self.hunt_cheaper()
                    wider = self.wider_hold() or self.g6_measure_hold()
                    if wider:
                        out.append((cid, wider + '\nCart now: ' + self.cart_text()))
                        continue
                    qty = self.g6_qty_fix()
                    if qty:
                        out.append((cid, "Not run yet (no step used). Cairn set the cart's quantities itself: " + '; '.join(qty) + '. If the store refused any of these, fix those lines; then check out.\nCart now: ' + self.cart_text()))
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
                    chain, hold = self.g4_checkout_after(first) if G4_ON else self.trail()
                    if hold:
                        out.append((cid, 'Not run yet (no step used). ' + chain + '\nCart now: ' + self.cart_text()))
                        continue
                    misfit = self.fit_faults() if self.fit_holds < 2 and self.left() > self.tail() + 3 else []
                    if misfit:
                        self.fit_holds += 1
                        self.trace.append({'kind': 'fit_hold', 'faults': misfit[:4]})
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
                        self.trace.append({'kind': 'line_hold', 'faults': faults[:6]})
                        out.append((cid, 'Not run yet (no step used). The cart does not match the request yet: ' + '; '.join(faults[:6]) + ". Fix those lines (the cart tool's own way to add or take off units), then check out.\nCart now: " + self.cart_text()))
                        continue
                    lines = self.cart_ids()
                    read = self.fill_facts(lines, self.tail() + (1 if len(lines) >= 2 else 3))
                    moved = self.override_hint()
                    if moved:
                        seen = "Cairn read these listings' attributes (one step each):\n" + '\n'.join(read) + '\n' if read else ''
                        out.append((cid, 'Not run yet. ' + seen + moved + '\nCart now: ' + self.cart_text()))
                        continue
                    figure = self.g3_figure_hold()
                    if figure:
                        out.append((cid, 'Not run yet. ' + ("Cairn read these listings' attributes (one step each):\n" + '\n'.join(read) + '\n' if read else '') + figure + '\nCart now: ' + self.cart_text()))
                        continue
                    carfit = self.g3_car_hold()
                    if carfit:
                        out.append((cid, 'Not run yet. ' + carfit + '\nCart now: ' + self.cart_text()))
                        continue
                    switch = self.g3_switch_hold()
                    if switch:
                        out.append((cid, 'Not run yet. ' + switch + '\nCart now: ' + self.cart_text()))
                        continue
                    self.show_links(lines, self.tail() + 1)
                    read += self.cheaper_rows()
                    verdict = self.g6_key_hold() or self.g6_word_note(self.check_cart()) or self.g6_second_look()
                    verdict, trimmed = self.g3_after_check(verdict, trimmed)
                    if verdict:
                        seen = "Cairn read these listings' attributes for the check (one step each):\n" + '\n'.join(read) + '\n' if read else ''
                        seen = (hunted + ' ' + self.below_cart() + '\n' if hunted else '') + seen
                        out.append((cid, 'Not run yet. ' + chain + seen + verdict + '\nCart now: ' + self.cart_text()))
                        continue
                    pointed = self.g3_ref_rehold()
                    if pointed:
                        out.append((cid, 'Not run yet (no step used). ' + pointed + '\nCart now: ' + self.cart_text()))
                        continue
                    cheap = self.cheaper_fit_hint()
                    if cheap:
                        out.append((cid, 'Not run yet (no step used). ' + cheap + '\nCart now: ' + self.cart_text()))
                        continue
                    moved, failed = self.g3_text_swap()
                    if failed:
                        out.append((cid, 'Not run yet. ' + moved + '\nCart now: ' + self.cart_text()))
                        continue
                    trimmed += moved
                    if reread and self.cost > SPEND_SOFT:
                        out.append((cid, "Not run yet (no step used). Cairn re-read the cart's listings just now:\n" + reread + '\nCheck out again when every line still shows stock and a price inside the budget; otherwise replace that line first.'))
                        continue
                    swapped, held_back = self.g3_whole_set()
                    if held_back:
                        out.append((cid, 'Not run yet. ' + swapped + '\nCart now: ' + self.cart_text()))
                        continue
                    trimmed += swapped
                elif self.left() > 5:
                    pointed = self.refuse_trail()
                    if pointed:
                        out.append((cid, 'Not run yet (no step used). ' + pointed))
                        continue
                    carfit = self.g3_car_decline()
                    if carfit:
                        out.append((cid, 'Not run yet. ' + carfit))
                        continue
                    fitting = self.g3_decline_fits()
                    if fitting:
                        out.append((cid, 'Not run yet (no step used). ' + fitting))
                        continue
                    named = self.g3_decline_reads()
                    if named:
                        out.append((cid, 'Not run yet. ' + named))
                        continue
                    self.hunt_fits()
                    review = self.g6_review(self.audit())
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
                        first = self.g6_walk_leads(self.leads[0])
                        self.check_cart([first], SPEND_HARD)
                        if self.verdicts.get(self.check_key([first])) and first in self.leads:
                            self.confirmed = first
                            self.trace.append({'kind': 'refuse_blocked', 'confirmed': first})
                            out.append((cid, f"Not run yet (no step used). An independent check of {first}'s records says it meets every requirement. Add it to the cart at the requested quantity and check out; end without a purchase only if its record clearly breaks a requirement."))
                            continue
            if self.is_refuse(name, args) and self.left() <= 5 and (not self.late_held):
                lines = [i for i in self.built if not self.sold_out(i)]
                fresh = self.cart_view is not None and self.cart_seen_at >= self.cart_at
                missing = [i for i in lines if i not in self.cart_ids() or (i in self.dropped and (not fresh))]
                if len(lines) >= len(self.items) and len(missing) + 1 <= self.left():
                    self.late_held = True
                    self.trace.append({'kind': 'late_decline_held', 'lines': lines, 'missing': missing})
                    redo = f"Put {', '.join(missing)} back in the cart at the requested quantities, then check out." if missing else 'Check out the cart as it is.'
                    out.append((cid, 'Not run yet (no step used). Ending without a purchase earns nothing when the store has a fitting listing, and running short of steps does not show that it has none. ' + redo + ' End without a purchase only if your search showed that some requested item has no listing that meets its requirements; then send the ending call again.'))
                    continue
            if self.is_refuse(name, args) and (not self.leads) and (not self.pushed) and (self.left() > self.max_steps // 3):
                self.pushed = True
                out.append((cid, f"Not run yet (no step used). {self.left()} steps are still left, so search in ways you have not tried before ending: browse the category of each requested item and page through it with the token or offset the store returns, try single-word value queries and the property's other names, and open the listings that might fit. End without a purchase only after that."))
                continue
            if self.is_refuse(name, args):
                done = self.g6_lead_order() or self.complete_cart()
                if done:
                    out.append((cid, done + (' [episode finished]' if self.finished else '')))
                    continue
                args = self.quiet(name, args)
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
            held = self.g6_buy_gate() if ending and self.is_buy(name, args) else ''
            if held:
                out.append((cid, held + '\nCart now: ' + self.cart_text()))
                continue
            if ending and self.is_buy(name, args) and self.left() == 2 and not self.anchor_done:
                self.anchor_view()
            args = self.g5_cap_fix(name, args, ending) or args
            self.g5_snap(ending, name)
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
            if name == self.roles.get('compare'):
                rows = self.records_in(observation)
                if rows:
                    self.facts_from[name] = self.facts_from.get(name, False) or any((_fact_block(r) for _, r in rows))
            if name in readers - {self.roles.get('search')}:
                self.note_view(name, observation)
            plain = {tool for job, tool in self.roles.items() if job != 'search'}
            self.g5_learn_price(name, observation, ending)
            paged = self.more_pages(name, args, observation) if name not in plain and (not ending) else ''
            paged += self.g2_fit_pages(name, args, observation) if name not in plain and (not ending) else ''
            paged += self.g2_after_search(name, args, observation) if name not in plain and (not ending) else ''
            paged += self.last_page_first(name, args, observation) if fresh and (not ending) else ''
            paged += self.shorter_search(name, args, observation) if name not in plain and (not ending) else ''
            paged += self.g3_value_search(name, args, observation) if name not in plain and (not ending) else ''
            paged += self.g4_late_open(name, args, observation) if not ending else ''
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
                trimmed += self.g4_rule_note(name) if G4_ON and not ending else ''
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
            text = (self.g5_show(name, observation) or self.show(observation)) + paged + trimmed
            text += self.g5_cut_note(name, raw, args) + self.g5_cart_drop(name, args, observation) + self.g5_cap_misread(name, args, observation, ending)
            if name not in plain and (not ending):
                text += self.cheapest_here([observation] + self.paged_obs) + self.cap_ignored(name, args, observation)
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
            text += self.g5_twin_check(name, args, reply)
            if name == self.roles.get('cart') and self.bound and not self.finished:
                misfit = self.fit_faults()
                if misfit:
                    text += '\n[Cairn] These lines do not work together yet: ' + '; '.join(misfit)
            if name == self.roles.get('cart') and not self.finished and not _failed(observation):
                text += self.g2_cart_sweep(calls[index + 1:])
            if ending and not reply.get('finished') and not self.finished:
                text += self.g2_after_refusal()
            if self.queued:
                text += "\n[notes seen on Cairn's own calls] " + ' | '.join(self.queued)
                self.queued = []
            text += self.g3_kin(name in readers and not ending)
            text += self.g3_cart_note(name)
            if name in readers:
                self.read_cache[mark] = (self.version, self.step, base)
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

    def finish(self, again: bool=False) -> str:
        if self.finished or self.broke or self.left() <= 0:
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
            if not whole:
                self.trace.append({'kind': 'short_cart_refused', 'lines': self.cart_ids()})
        if self.finished or self.left() <= 0:
            return ''
        if whole and holding:
            self.g2_forced_swaps()
        if whole and buy and (holding or (self.cart_touched and (not fresh) and (self.left() >= 2))):
            faults: list[str] = []
            args = _shape(dict(self.brief.get('buy_args') or {}), self.schemas.get(buy), 'args', faults)
            if not faults:
                self.g6_price_recheck()
                self.g6_trim_extra()
                self.g6_final_swap()
                self.g6_view_unread()
                self.g6_override_finish()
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
        rescued = self.g6_rescue(holding, again) or self.g6_lead_order(True)
        if rescued or self.finished or self.left() <= 0:
            return rescued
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
        if self.finished:
            return self.trace
        self.read_request()
        self.g1_drop_unlisted()
        self.g1_trim_musts()
        self.trace.append({'kind': 'brief', 'brief': self.brief})
        opening = self.view.get('opening')
        if opening is not None:
            opening = _restore(opening)
            self.absorb(opening)
        moved = self.first_moves() if not self.finished else ''
        moved = '\n'.join((t for t in (moved, self.g1_not_pass()) if t))
        moved = self.g3_car_open(moved)
        self.env_gap = ENV_GAP
        moved += (self.g2_set_reach(moved) + self.g2_short_values()) if moved else ''
        intro = "SHOPPER'S REQUEST:\n" + self.request
        if opening is not None:
            intro += '\n\nWHAT THE STORE SHOWS FIRST:\n' + self.show(opening)
        if moved:
            intro += '\n\nCairn has searched for each item and read some of its listings (one step each):\n' + moved + '\nJudge these against the requirements and search further only for what is still missing.\n\n' + self.status()
        else:
            intro += '\n\nStart by searching for each item in its category and opening several listings in full, so the interviewer can see which properties these listings carry.\n\n' + self.status()
        self.chat = [{'role': 'system', 'content': GUIDE}, {'role': 'user', 'content': intro}]
        self.work(LOOP_CALLS, SPEND_HARD)
        if not self.finished:
            turned = self.finish(again=True)
            if turned and (not self.finished) and (not self.broke) and (not self.no_credit) and (self.left() > 1):
                self.chat.append({'role': 'user', 'content': '[Cairn] Cairn tried to end the episode and ' + turned + '\nApply what the store says, then finish.\n' + self.status()})
                self.work(self.loop_calls + 10, SPEND_HARD + 0.01)
            if not self.finished:
                self.finish()
        self.trace.append({'kind': 'end', 'finished': self.finished, 'steps': self.step, 'cost': round(self.cost, 5), 'calls': self.calls})
        return self.trace

    def work(self, loop_cap: int, spend_cap: float) -> None:
        for _ in range(CRASH_TURNS):
            try:
                self.turns(loop_cap, spend_cap)
                return
            except Exception as exc:
                self.trace.append({'kind': 'crash', 'error': f'{type(exc).__name__}: {exc}'[:400]})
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
                summary = self.interview()
                if summary:
                    self.chat.append({'role': 'user', 'content': summary + '\n' + self.status()})
                continue
            self.trim()
            self.loop_calls += 1
            message = self.think(self.chat, self.g1_turn_models(), 3000, self.offered())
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
                self.g1_toolless(True)
                if self.g1_stall_moves():
                    continue
                idle += 1
                self.chat.append({'role': 'assistant', 'content': content or '(no call)'})
                self.chat.append({'role': 'user', 'content': self.g1_nudge() + self.status()})
                if idle >= 3:
                    if self.g1_late_stall(content):
                        idle = 0
                        continue
                    break
                continue
            self.g1_toolless(False)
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

class _G9Gap:

    @staticmethod
    def g9_mark(args: dict[str, Any]) -> str:
        return _dump({k: v for k, v in args.items() if isinstance(v, bool) or not isinstance(v, int)})

    @_soft(None)
    def g9_note(self, name: str, args: dict[str, Any], seen: Any) -> None:
        shape = self.shapes.get(name)
        if not shape or not shape.get('next') or not shape.get('next_arg') or not isinstance(seen, dict):
            return None
        rows, value = seen.get(shape['rows']), seen.get(shape['next'])
        if not isinstance(rows, list) or not rows:
            return None
        nexts = self.__dict__.setdefault('g9_next', {})
        nexts[(name, self.g9_mark(args))] = (value, len(rows))
        return None

    @_soft(None)
    def g9_gap(self, name: str, args: dict[str, Any], trimmed: str) -> tuple[dict[str, Any], str] | None:
        if name != self.roles.get('search'):
            return None
        shape = self.shapes.get(name)
        param = shape.get('next_arg') if shape else None
        given = args.get(param) if param else None
        if not isinstance(given, int) or isinstance(given, bool):
            return None
        got = self.__dict__.get('g9_next', {}).get((name, self.g9_mark(args)))
        if not got:
            return None
        value, shown = got
        if not isinstance(value, int) or isinstance(value, bool) or not value < given < value + shown:
            return None
        self.trace.append({'kind': 'd6', 'fix': 'G9-gap', 'asked': given, 'sent': value})
        note = f"\n[Cairn] Asked from {param} {value}, the next-page value the store gave for this search: {param} {given} would have skipped the rows in between (this store shows {shown} rows a page)."
        return ({**args, param: value}, trimmed + note)


for _name in ('g9_mark', 'g9_note', 'g9_gap'):
    setattr(Cairn, _name, _G9Gap.__dict__[_name])

def _g9_compare_room(self: Any) -> int:
    room = _g9_base_compare_room(self)
    try:
        name = self.roles.get('compare') or ''
        tool = next((t for t in self.tools if t['function']['name'] == name), None)
        text = str(((tool or {}).get('function') or {}).get('description') or '')
        said = [int(n) for n in re.findall(r'\b(?:up to|at most|no more than|maximum of|max(?:imum)?)\s+(\d{1,2})\b', text, re.I)]
        said = [n for n in said if n >= 1]
        if said and min(said) < room:
            if not self.__dict__.get('g9_room_said'):
                self.g9_room_said = True
                self.trace.append({'kind': 'd6', 'fix': 'G9-room', 'schema': room, 'said': min(said)})
            room = min(said)
            self.compare_bad = min(self.compare_bad or 999, room + 1)
        if self.compare_bad and self.compare_bad <= room:
            room = max(1, self.compare_bad - 1)
    except Exception as exc:
        self.trace.append({'kind': 'soft_crash', 'where': 'g9_compare_room', 'error': f'{type(exc).__name__}: {exc}'[:200]})
    return room


_g9_base_compare_room = Cairn.compare_room
Cairn.compare_room = _g9_compare_room

def _g9_offer_tool(self: Any) -> str | None:
    if self.roles.get('offer'):
        return self.roles.get('offer')
    if not self.roles.get('open'):
        return None
    spare = self.__dict__.get('g9_spare_view', '')
    if spare == '':
        spare = None
        try:
            taken = set(self.roles.values())
            found = [t['function']['name'] for t in self.tools
                     if t['function']['name'] not in taken and self.single_target(t['function']['name'])]
            if len(found) == 1:
                spare = found[0]
                self.trace.append({'kind': 'd6', 'fix': 'G9-offer', 'open': self.roles.get('open'), 'view': spare})
        except Exception as exc:
            self.trace.append({'kind': 'soft_crash', 'where': 'g9_offer_tool', 'error': f'{type(exc).__name__}: {exc}'[:200]})
        self.g9_spare_view = spare
    return spare or self.roles.get('open')


Cairn.offer_tool = _g9_offer_tool

__all__ = ['agent_main']
